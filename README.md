# Wayfinder

From intent to verified work.

Five Copilot skills connecting intent, external planning and verified worktree
execution, plus docs/security setup. No standalone Wayfinder CLI.

## Install

Install this repository as an agent plugin from its Git URL or a local checkout.
In VS Code, use **Chat: Install Plugin from Source** with
`https://github.com/JonasAls89/wayfinder`, or the local repository path.
See [VS Code's plugin documentation](https://code.visualstudio.com/docs/agent-customization/agent-plugins)
for harness and policy requirements.

For Copilot CLI, install the plugin from a terminal:

```sh
gh copilot -- plugin install JonasAls89/wayfinder
gh copilot -- plugin list
```

For local development without a persistent installation, start a session with:

```sh
gh copilot -- --plugin-dir /absolute/path/to/wayfinder
```

In a fresh session, use `/skills list` and `/skills info wayfinder-context` to
verify discovery. The five skills below should have plugin source locations.
Install the complete bundle, not individual skill folders: it contains the
[plugin manifest](.claude-plugin/plugin.json), [skills](skills/), assets and
[private helpers](scripts/helper.py). The `wayfinder-` prefix is part of each
skill's actual name and directory, not an automatically supplied plugin namespace.
Copilot CLI discovers those literal names; do not assume colon-style aliases.
For explicit invocation, submit a normal prompt:

```text
Use the /wayfinder-context skill to refresh and validate this repository.
```

In VS Code, select the discovered skill in the slash-command picker.
The bare `/context` and `/init` names can collide with client commands.
See [Copilot CLI's skill invocation documentation](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills#using-agent-skills).

After updating an existing installation, start a fresh session and check the
source with `/skills info wayfinder-context`. Separately installed personal
copies of the old unprefixed skills are not complete plugin bundles. Use
`/skills info context` to locate them, then review and move aside only those
obsolete Wayfinder copies; the plugin never removes personal skills automatically.
Missing repository-instructions and Connectors-login notices are separate from
plugin discovery.

The public plugin and private Python package both use `wayfinder`. Runtime
data lives under `.wayfinder/`, and managed context markers use
`wayfinder:context`. Refresh outdated plugin installations in the client where
they were installed. Existing repository guidance needs reviewed edits, and
execution needs a fresh approved snapshot; previous runtime state is not
automatically imported or deleted
([complete rename](docs/adr/0021-complete-wayfinder-rename.md)).

Execution requires uv, Python 3.12+ and Git. Running agents additionally requires
Copilot CLI. Thorough planning uses your separately installed Matt Pocock plugin,
whose planning skill is `/grill-with-docs`; verify its discovery with `/skills list`.
Wayfinder does not install or vendor it.

## Workflows

| Skill | What it does |
|---|---|
| [/wayfinder-init](skills/wayfinder-init/SKILL.md) | Docs, GitHub configs, guided pre-commit setup and optional Gherkin and mutation testing. |
| [/wayfinder-context](skills/wayfinder-context/SKILL.md) | Refreshes the managed context index and validates active document size and relative links. |
| [/wayfinder-intent](skills/wayfinder-intent/SKILL.md) | Captures high-level project purpose, users, outcomes, scope and constraints in root `INTENT.md`. |
| [/wayfinder-worktrees](skills/wayfinder-worktrees/SKILL.md) | Proposes bounded work from approved design, then offers approval and creation separately. |
| [/wayfinder-run](skills/wayfinder-run/SKILL.md) | Previews/runs committed approved work with Copilot CLI, verification and dependencies. |

These are user-invoked workflows. Installing the plugin or capturing intent does
not start planning, create branches or launch agents.

### Intent to execution

1. Apply the [documentation/setup assets](skills/wayfinder-init/assets/), including
   `.github/dependabot.yml`, `.github/zizmor.yml` and `.pre-commit-config.yaml`.
   Pinned zizmor checks and weekly Actions updates with a 7-day cooldown are included.
   Init proposes stack-specific hooks and package updates from actual manifests,
   and can guide opt-in [Gherkin and mutation testing setup](skills/wayfinder-init/references/testing.md).
   No application/CI/dependency scaffolding; Git-hook installation and execution
   require confirmation.
2. Capture intent with `/wayfinder-intent`. Confirm its proposed edits;
   intent approval is not design approval.
3. Invoke `/grill-with-docs` yourself, supplying intent and
   relevant repository context. Preserve the approved design in repository
   documents; an ADR collection alone does not prove planning is complete.
4. Use `/wayfinder-worktrees`. Review the deliverables, acceptance criteria,
   exact allowed files, estimates, blocking edges and verification evidence.
   Unresolved design questions go back to external planning.
5. Review and commit the handoff and its inputs yourself. Approve the exact
   preview, then separately confirm worktree creation.
6. Preview `/wayfinder-run`, then confirm unattended execution. Review and
   manually commit prerequisite work before resuming dependent items.

### Markdown handoff

The [index template](skills/wayfinder-worktrees/assets/_index.md) becomes
`docs/work/_index.md`; the [work-item template](skills/wayfinder-worktrees/assets/work-item.md)
becomes one Markdown file per stable ID. Fill every placeholder. Metadata uses
one fenced TOML block:

- Index: `schema_version = 1`, goal, repository-relative sources, work-item paths,
  and an explicit blockers list (empty only once design blockers are resolved).
- Work item: ID/title, dependencies, individual allowed file paths, changed-line
  estimate, observable acceptance criteria, verification command and evidence paths.
- The exact verification command must occur in a declared evidence document.
  Unknown checks must be documented and committed before execution.
- Keep each context document below 8,000 bytes. Default sizing allows about
  40,000 estimated context tokens and 400 changed lines; oversized work needs a
  reviewed split ([validation](src/wayfinder/execution.py)).

The helper fingerprints intent, the index, briefs, selected design inputs,
existing agent/context guidance, verification evidence and the base commit.
All inputs must be committed. Editing a Markdown "approved" label cannot grant
approval. Changed contents or base commits require a new reviewed snapshot.
Human review, not validation, judges semantic completeness.
Worktrees inherit the recorded committed base, not uncommitted application
sources in the main checkout. Commit intended source inputs or deliberately
exclude those local changes when reviewing the execution handoff.

### Execution and human control

The [runner](src/wayfinder/runner.py) executes ready work items in waves, with
default concurrency 3. `--only` on the private launcher supports stable IDs and
includes unfinished prerequisites. Repeating the same approved snapshot resumes
unfinished work without rerunning completed agents.

Agents leave implementation and formatter fixes uncommitted and preserve staging.
They must pass documented verification and approved scope/changed-line checks.
No-change exits, failed checks and binary changes requiring human review fail
explicitly. Failed prerequisites block dependents; independent siblings continue.

Dependent work pauses until prerequisites are clean and contain genuinely
committed changes. The confirmed orchestrator integrates those prerequisite
branches; implementation agents never commit, push or merge. Guardrails are
best-effort, not a sandbox: unattended Copilot CLI has shell access.

State, approvals, worktree ownership and logs live under `wayfinder/execution/`
in [Git's common directory](src/wayfinder/execution.py). Linked worktrees of one
clone share this state without a symlink; separate clones do not. Each worktree
still has its own untracked `.wayfinder/BRIEF.md`. Branches retain categorized
intent-based names with a snapshot suffix, and worktree paths are based on the
main checkout. Existing unowned branches/paths are collisions, not opportunities
for reset, deletion or automatic adoption ([worktree helpers](src/wayfinder/worktrees.py)).
Concurrent mutations share a lock; check for active helpers/workers before
explicitly removing an abandoned lock. A failed or interrupted worker is retried
only after another confirmed run; logs and existing changes remain available.

To see the latest approved backlog and its recorded item status from any
checkout, use the [read-only helper](scripts/helper.py). Replace the placeholder
with the absolute path to the installed plugin bundle:

```sh
uv run --project "<plugin-root>" --locked python "<plugin-root>/scripts/helper.py" status
```

The view shows the approved snapshot, not drafts on the calling branch. It does
not approve, create or run anything.

As each item passes verification, the [helper](scripts/helper.py) prints a
**How to test** card: the worktree, the passing command, and any approved
manual smoke-test steps with their expected result. Wayfinder does not run the
manual steps. The status view shows the verified count, item states and next
actions, and retains the cards for review later. Older approval records without
the command still work; reapprove the same snapshot to populate the full card.

### Existing repositories

Init skips existing files; a skip is not an upgrade. The skill proposes confirmed
edits for outdated sections, including adding managed context markers when absent.
Reviewed plans and work items live under `docs/work/`, not `.wayfinder/plan/`.
Execution requires that current reviewed handoff. Switching to shared state
requires fresh approval; old checkout-local records stay untouched. If an
existing worktree or branch collides, resolve it explicitly before creating
worktrees for that snapshot.

The current-only support policy is in
[ADR 0018](docs/adr/0018-current-workflow-only.md); the setup scope is in
[ADR 0019](docs/adr/0019-repository-security-setup.md).

For npm/JavaScript/TypeScript repositories, see the
[project tooling and worktree setup guide](skills/wayfinder-run/references/npm-projects.md).

### Why not Cookiecutter?

Cookiecutter generates skeletons, not this recurring workflow. The plugin's
single asset set serves new and existing repositories. Cookiecutter is deferred,
not a dependency or parallel template product.

## Development

The private Python runtime uses bundled sources and uv dependencies, not global
installs or target-project dependencies. Skills pass the target path explicitly:

```sh
uv run --project "/absolute/plugin-root" --locked python "/absolute/plugin-root/scripts/helper.py" context --path "/absolute/target-repository"
```

From this checkout:

```sh
uv run python scripts/helper.py context
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run bandit -c pyproject.toml -r .
uv run prek run --all-files
```

Tests use temporary repositories and fake workers, not real agents.
Helper/launcher coverage must remain at least 90%. npm/TypeScript tests require
Node.js and npm (CI uses Node 22), plus npm registry access for the initial
compiler download; dependencies and caches stay in temporary test directories.

## License

Wayfinder is licensed under the [MIT License](LICENSE).
