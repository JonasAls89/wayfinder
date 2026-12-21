"""Private plugin entrypoint. Resolve the bundle independently of the target project."""

from __future__ import annotations

import argparse
import shlex
import sys
from pathlib import Path

BUNDLE = Path(__file__).resolve().parents[1]
SOURCES = BUNDLE / "src"
if not (SOURCES / "wayfinder/__init__.py").is_file():
    raise SystemExit(f"Missing bundled runtime sources: {SOURCES}")
# The Git-distributed plugin, not a cached/global editable install, owns its runtime.
sys.path.insert(0, str(SOURCES))

import wayfinder  # noqa: E402
from wayfinder import guardrails, runner, worktrees  # noqa: E402
from wayfinder.config import Config  # noqa: E402
from wayfinder.execution import (  # noqa: E402
    ApprovedItem,
    approve,
    git_root,
    load_plan,
    mutation_lock,
    read_approval,
    require_approval,
    require_committed,
    state_path,
)
from wayfinder.scaffold import scaffold  # noqa: E402

if wayfinder.__file__ is None or not Path(wayfinder.__file__).resolve().is_relative_to(SOURCES):
    raise SystemExit("Loaded runtime does not belong to this plugin bundle")


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description=__doc__)
    commands = result.add_subparsers(dest="action", required=True)
    for action in ("init", "context", "worktrees", "run", "status"):
        command = commands.add_parser(action)
        command.add_argument("--path", type=Path, default=Path.cwd())
        if action == "init":
            command.add_argument("--name")
            command.add_argument("--force", action="store_true")
            command.add_argument("--dry-run", action="store_true")
        elif action == "context":
            command.add_argument("--check", action="store_true")
        elif action == "worktrees":
            command.add_argument("--approve", action="store_true")
            command.add_argument("--create", action="store_true")
            command.add_argument("--yes", action="store_true")
        elif action == "run":
            command.add_argument("--dry-run", action="store_true")
            command.add_argument("--yes", action="store_true")
            command.add_argument("--only", action="append")
            command.add_argument("--max-concurrency", type=int, default=3)
            command.add_argument("--runner-command", default=Config().runner_command)
    return result


def validate(root: Path, cfg: Config) -> None:
    if (root / "docs/CONTEXT.md").exists():
        guardrails.index_parts(root)
    problems = guardrails.check(root, cfg)
    if problems:
        raise ValueError("\n".join(problems))


def confirmed(yes: bool, question: str) -> bool:
    return yes or input(f"{question} [y/N] ").strip().lower() in {"y", "yes"}


def show_proposals(props: list[worktrees.Proposal]) -> None:
    for prop in props:
        print(f"{prop.item.id}: {prop.item.title}\n  {shlex.join(prop.command)}")
        print(f"  verify: {prop.item.verify_command}; prerequisites: {prop.item.depends_on}")


def show_progress(state: runner.RunState, total: int) -> None:
    verified = sum(run.status == runner.DONE for run in state.items.values())
    print(f"{verified} of {total} verified", flush=True)


def show_review(item: ApprovedItem, run: runner.ItemRun) -> None:
    print(f"\nHow to test {item.id}: {item.title}")
    print(f"  Worktree: {run.path}")
    if item.verify_command:
        print(f"  Automated verification passed: {item.verify_command}")
    else:
        print("  Automated verification passed; command unavailable in this approval record.")
    if item.manual_check:
        print("  Manual check (not run by Wayfinder):")
        for number, step in enumerate(item.manual_check.steps, 1):
            print(f"    {number}. {step}")
        print(f"    Expected: {item.manual_check.expected}")
    else:
        print("  No manual check recorded in the approved handoff.")
    print("  Next: review the changes and commit them if you approve.", flush=True)


def show_status(root: Path) -> None:
    approval = read_approval(root)
    state = runner.saved_state(approval, state_path(root, f"{approval.digest}/run.json"))
    print(f"{approval.goal}\nsnapshot: {approval.digest}\nbase: {approval.base}")
    show_progress(state, len(approval.items))
    reviews: list[tuple[ApprovedItem, runner.ItemRun]] = []
    for item in approval.items:
        run = state.items.get(item.id)
        status = run.status if run else runner.PENDING
        if run and status == runner.DONE:
            action = "review card below"
            reviews.append((item, run))
        elif run and run.detail:
            action = run.detail
        elif status == runner.RUNNING:
            action = "verification pending"
        elif item.depends_on:
            action = f"prerequisites: {', '.join(item.depends_on)}"
        else:
            action = "ready for a confirmed run"
        print(f"{item.id} [{status}]: {item.title} | {action}")
        if run and run.log and status == runner.FAILED:
            print(f"  log: {run.log}")
    for item, run in reviews:
        show_review(item, run)


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    root = args.path.resolve()
    cfg = Config()
    try:
        if args.action == "init":
            guardrails.index_parts(root)
            actions = scaffold(
                root,
                args.name or root.name,
                BUNDLE / "skills/wayfinder-init/assets",
                cfg,
                force=args.force,
                dry_run=args.dry_run,
            )
            for action in actions:
                print(f"{action.status:>15}  {action.path}")
            if not args.dry_run:
                guardrails.update_index(root)
                validate(root, cfg)
            print(
                "Setup: tailor pre-commit hooks and Dependabot ecosystems "
                "to the language/framework."
            )
            print("Next: /wayfinder-intent, then /mattpocock-skills:grill-with-docs")
            return 0
        if args.action == "context":
            if not args.check:
                changed = guardrails.update_index(root)
                print("updated docs/CONTEXT.md" if changed else "context index already up to date")
            validate(root, cfg)
            print("context guardrails passed")
            return 0
        root = git_root(root)
        if args.action == "status":
            show_status(root)
            return 0
        if args.action == "run":
            cfg = Config(runner_command=args.runner_command, max_concurrency=args.max_concurrency)
        validate(root, cfg)
        plan = load_plan(root, cfg)
        props = worktrees.propose(plan, root)
        print(f"snapshot: {plan.digest}\nbase: {plan.base}")
        if args.action == "worktrees":
            show_proposals(props)
            if args.approve and args.create:
                raise ValueError("Approval and worktree creation are separate confirmed operations")
            if args.approve:
                if confirmed(args.yes, "Approve this exact committed execution snapshot?"):
                    require_committed(root, plan)
                    with mutation_lock(root):
                        validate(root, cfg)
                        approve(root, plan)
                    print("execution snapshot approved; creation still requires confirmation")
                else:
                    print("approval declined; no worktrees created")
            elif args.create:
                require_approval(root, plan)
                if confirmed(args.yes, "Create these worktrees?"):
                    with mutation_lock(root):
                        validate(root, cfg)
                        for path in worktrees.create(plan, props, root):
                            print(f"created {path}")
            else:
                print("preview only; no approval or worktree creation")
            return 0
        require_approval(root, plan)
        run_path = plan.runtime_path(root, "run.json")
        only = (
            [part.strip() for group in args.only for part in group.split(",")]
            if args.only
            else None
        )
        prepared = runner.prepare_run(plan, run_path, only=only)
        show_proposals([prop for prop in props if prop.item.id in prepared.selected])
        for number, wave in enumerate(prepared.waves, 1):
            print(f"wave {number}: {', '.join(wave)}")
        print(f"agent: {shlex.join(runner.agent_command(cfg))}; concurrency: {cfg.max_concurrency}")
        if not prepared.selected:
            print("nothing to run: selected work items are already complete")
            return 0
        if args.dry_run:
            return 0
        if not confirmed(args.yes, "Launch unattended agents, leaving commits to you?"):
            print("execution declined")
            return 0
        with mutation_lock(root):
            validate(root, cfg)
            require_approval(root, plan)
            state = runner.saved_state(plan, run_path)
            prepared = runner.prepare_run(plan, run_path, only=only)
            items = {item.id: item for item in plan.items}

            def on_update(item_id: str, run: runner.ItemRun) -> None:
                print(f"{item_id} [{run.status}]: {run.detail}", flush=True)
                if run.status == runner.DONE:
                    show_progress(state, len(items))
                    show_review(items[item_id], run)

            state = runner.run_plan(
                plan,
                props,
                root,
                cfg,
                state,
                run_path,
                on_update=on_update,
                only=prepared.selected,
            )
        for item_id, run in state.items.items():
            print(f"{item_id} [{run.status}] {run.branch}: {run.detail}")
            if run.status in (runner.FAILED, runner.BLOCKED):
                print(f"  log: {run.log or 'agent not launched'}")
        return int(
            any(
                state.items[item_id].status in (runner.FAILED, runner.BLOCKED)
                for item_id in prepared.selected
            )
        )
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
