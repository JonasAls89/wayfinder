import json
import os
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import yaml

from scripts.helper import BUNDLE, main
from wayfinder.config import Config
from wayfinder.execution import git, state_path
from wayfinder.guardrails import _links, check


def test_exactly_five_consistent_plugin_skills_and_resolvable_resources():
    manifest = json.loads((BUNDLE / ".claude-plugin/plugin.json").read_text())
    assert manifest["name"] == "wayfinder"
    assert manifest["repository"] == "https://github.com/JonasAls89/wayfinder"
    names = {f"wayfinder-{name}" for name in ("init", "context", "intent", "worktrees", "run")}
    assert set(manifest["skills"]) == {f"./skills/{name}" for name in names}
    assert {path.name for path in (BUNDLE / "skills").iterdir() if path.is_dir()} == names
    readme = (BUNDLE / "README.md").read_text()
    for name in names:
        path = BUNDLE / "skills" / name / "SKILL.md"
        text = path.read_text()
        frontmatter = yaml.safe_load(text.split("---", 2)[1])
        assert frontmatter["name"] == name
        assert frontmatter["disable-model-invocation"] is True
        assert f"[/{name}]" in readme
        assert "/wayfinder:" not in text
        for link in _links(text):
            if link.startswith("https://"):
                continue
            assert (path.parent / link).resolve().is_relative_to(BUNDLE)
            assert (path.parent / link).exists()
    project = tomllib.loads((BUNDLE / "pyproject.toml").read_text())
    assert project["project"]["name"] == manifest["name"]
    assert (BUNDLE / "src/wayfinder/__init__.py").is_file()
    assert "scripts" not in project["project"]
    assert check(BUNDLE, Config()) == []


def test_helper_context_check_starts_outside_bundle(tmp_path):
    result = subprocess.run(
        [
            sys.executable,
            str(BUNDLE / "scripts/helper.py"),
            "context",
            "--path",
            str(tmp_path),
            "--check",
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout == "context guardrails passed\n"
    assert list(tmp_path.iterdir()) == []


def test_installed_bundle_uses_own_environment_and_assets(tmp_path, repo_factory, commit, worker):
    bundle = tmp_path / "installed plugin"
    bundle.mkdir()
    for name in ("pyproject.toml", "uv.lock", "README.md"):
        shutil.copy2(BUNDLE / name, bundle / name)
    for name in ("src", "scripts", "skills", ".claude-plugin"):
        shutil.copytree(BUNDLE / name, bundle / name, ignore=shutil.ignore_patterns("__pycache__"))
    target = tmp_path / "unrelated target"
    target.mkdir()
    manifest = (
        b'[project]\nname = "target"\nversion = "0.0.1"\n'
        b'dependencies = ["never-install-this-target"]\n'
    )
    (target / "pyproject.toml").write_bytes(manifest)
    (target / "uv.lock").write_bytes(b"user lock")
    shadow = target / "shadow/wayfinder"
    shadow.mkdir(parents=True)
    (shadow / "__init__.py").write_text("raise RuntimeError('foreign runtime was imported')\n")
    environment = {**os.environ, "PYTHONPATH": str(shadow.parent)}
    result = subprocess.run(
        [
            "uv",
            "run",
            "--project",
            str(bundle),
            "--locked",
            "python",
            str(bundle / "scripts/helper.py"),
            "init",
            "--path",
            str(target),
        ],
        cwd=target,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert (target / "AGENTS.md").exists()
    assert (target / ".github/dependabot.yml").is_file()
    assert yaml.safe_load((target / ".github/zizmor.yml").read_text()) == {"rules": {}}
    hooks = yaml.safe_load((target / ".pre-commit-config.yaml").read_text())["repos"]
    assert any(hook["id"] == "zizmor" for repo in hooks for hook in repo["hooks"])
    assert (target / "pyproject.toml").read_bytes() == manifest
    assert (target / "uv.lock").read_bytes() == b"user lock"
    assert not (target / ".venv").exists()
    assert not (target / ".github/skills").exists()
    assert not (target / "INTENT.md").exists()
    repository = repo_factory([[], ["wi-01"]])

    def invoke(*arguments, checkout=repository):
        outcome = subprocess.run(
            [
                "uv",
                "run",
                "--project",
                str(bundle),
                "--locked",
                "python",
                str(bundle / "scripts/helper.py"),
                *arguments,
                "--path",
                str(checkout),
            ],
            cwd=target,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )
        assert outcome.returncode == 0, outcome.stdout + outcome.stderr
        return outcome.stdout

    linked = tmp_path / "linked status checkout"
    result = git(["worktree", "add", "--detach", str(linked)], repository)
    assert result.returncode == 0, result.stderr
    (linked / "docs/work/_index.md").unlink()
    item = repository / "docs/work/wi-01.md"
    item.write_text(
        item.read_text()
        .replace("Add item wi-01", "Latest approved title")
        .replace(
            "\n```\n",
            '\nmanual_check = { steps = ["Open wi-01.txt"], '
            'expected = "The file contains x" }\n```\n',
            1,
        )
    )
    invoke("init")
    commit(repository, ".")
    legacy = repository / ".wayfinder/execution/approval.json"
    legacy.parent.mkdir(parents=True)
    legacy.write_text("untouched legacy approval")
    invoke("worktrees", "--approve", "--yes")
    assert legacy.read_text() == "untouched legacy approval"
    before = invoke("status", checkout=linked)
    assert "0 of 2 verified" in before
    assert "wi-01 [pending]: Latest approved title" in before
    assert "wi-02 [pending]" in before
    assert "prerequisites: wi-01" in before
    assert not list(state_path(repository, "approval.json").parent.glob("*/run.json"))
    invoke("worktrees", "--create", "--yes")
    invoke("run", "--dry-run", "--runner-command", worker)
    output = invoke("run", "--yes", "--runner-command", worker)
    assert "waiting for manual commits" in output
    assert "1 of 2 verified" in output
    assert "How to test wi-01: Latest approved title" in output
    assert "How to test wi-02" not in output
    state_file = next(state_path(repository, "approval.json").parent.glob("*/run.json"))
    state_bytes = state_file.read_bytes()
    status = invoke("status", checkout=linked)
    assert status == invoke("status")
    assert "wi-01 [done]: Latest approved title" in status
    assert "waiting for manual commits in prerequisites: wi-01" in status
    assert state_file.read_bytes() == state_bytes
    state = json.loads(state_bytes)
    assert state["items"]["wi-01"]["status"] == "done"
    assert state["items"]["wi-02"]["status"] == "pending"
    first = Path(state["items"]["wi-01"]["path"])
    verify = tomllib.loads(item.read_text().split("```")[1].removeprefix("toml"))["verify_command"]
    for text in (output, status):
        assert f"Worktree: {first}" in text
        assert f"Automated verification passed: {verify}" in text
        assert "Manual check (not run by Wayfinder):" in text
        assert "1. Open wi-01.txt" in text
        assert "Expected: The file contains x" in text
    commit(first, "wi-01.txt")
    resumed = invoke("run", "--yes", "--runner-command", worker)
    assert "2 of 2 verified" in resumed
    assert "How to test wi-02" in resumed
    assert "No manual check recorded" in resumed
    assert "How to test wi-01" not in resumed
    state = json.loads(state_file.read_text())
    second = Path(state["items"]["wi-02"]["path"])
    assert state["items"]["wi-02"]["status"] == "done"
    assert (second / "wi-01.txt").is_file()
    assert not (repository / "wi-01.txt").exists()
    assert not (repository / ".venv").exists()

    completed = state_file.read_bytes()
    item.write_text(item.read_text().replace("Latest approved title", "Revised title"))
    commit(repository, "docs/work/wi-01.md")
    assert "wi-01 [done]: Latest approved title" in invoke("status", checkout=linked)
    invoke("worktrees", "--approve", "--yes")
    assert "wi-01 [pending]: Revised title" in invoke("status", checkout=linked)
    assert state_file.read_bytes() == completed


def test_status_does_not_share_state_with_a_separate_clone(repo_factory, tmp_path, capsys):
    root = repo_factory()
    assert main(["worktrees", "--approve", "--yes", "--path", str(root)]) == 0
    capsys.readouterr()
    clone = tmp_path / "separate clone"
    result = git(["clone", "--local", str(root), str(clone)], tmp_path)
    assert result.returncode == 0, result.stderr
    assert main(["status", "--path", str(clone)]) == 1
    assert "No reviewed execution approval" in capsys.readouterr().err
    assert not state_path(clone, "approval.json").parent.exists()


def test_status_can_review_completed_work_from_an_older_approval(repo_factory, worker, capsys):
    root = repo_factory()
    args = ["--path", str(root)]
    assert main(["worktrees", "--approve", "--yes", *args]) == 0
    path = state_path(root, "approval.json")
    approval = json.loads(path.read_text())
    del approval["items"][0]["verify_command"]
    del approval["items"][0]["manual_check"]
    path.write_text(json.dumps(approval))
    assert main(["run", "--yes", "--runner-command", worker, *args]) == 0
    capsys.readouterr()

    assert main(["status", *args]) == 0
    output = capsys.readouterr().out
    assert "1 of 1 verified" in output
    assert "How to test wi-01" in output
    assert "command unavailable in this approval record" in output


def test_private_helper_confirmation_and_error_paths(repo_factory, worker, monkeypatch, capsys):
    root = repo_factory()
    assert main(["worktrees", "--path", str(root)]) == 0
    assert "preview only" in capsys.readouterr().out
    monkeypatch.setattr("builtins.input", lambda _: "n")
    assert main(["worktrees", "--path", str(root), "--approve"]) == 0
    assert "declined" in capsys.readouterr().out
    assert main(["worktrees", "--path", str(root), "--approve", "--create", "--yes"]) == 1
    assert "separate" in capsys.readouterr().err
    monkeypatch.setattr("builtins.input", lambda _: "yes")
    assert main(["worktrees", "--path", str(root), "--approve"]) == 0
    monkeypatch.setattr("builtins.input", lambda _: "n")
    assert main(["worktrees", "--path", str(root), "--create"]) == 0
    assert main(["run", "--path", str(root), "--runner-command", worker]) == 0
    assert "execution declined" in capsys.readouterr().out
    assert main(["run", "--path", str(root), "--max-concurrency", "0"]) == 1
    assert "max_concurrency" in capsys.readouterr().err
