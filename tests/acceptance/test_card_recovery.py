import json
import os
import re
import shlex
import sqlite3
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest
from typer.testing import CliRunner

from unlit.bootstrap.app import App, build_app
from unlit.bootstrap.settings import Settings

STAND_IN = Path(__file__).parents[1] / "scenario" / "fake_claude.py"
"""The scripted stand-in for `claude`, copied onto `PATH`."""

PREFIX = "t"


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


@dataclass
class Trial:
    app: App
    repo: Path
    ids: dict[str, str]
    branches: dict[str, str]
    gate: Path

    def invoke(self, *args: str) -> tuple[int, dict]:
        result = CliRunner().invoke(self.app.cli, list(args), obj=self.app)
        return result.exit_code, json.loads(result.stdout)

    def run_card(self, name: str, base: str = "main") -> tuple[int, dict]:
        return self.invoke(
            "run", "--card", self.ids[name], "--branch-prefix", PREFIX, "--base-branch", base, "--isolation", "none",
            "--verify", f"test -f {shlex.quote(str(self.gate))}", "--repo-dir", str(self.repo),
        )

    def resume(self, run_id: str) -> tuple[int, dict]:
        return self.invoke("resume", run_id, "--repo-dir", str(self.repo))

    def comments(self, name: str) -> list[str]:
        return [each["body"] for each in self.invoke("show", self.ids[name])[1]["data"]["comments"]]

    def refs(self) -> str:
        return git(self.repo, "for-each-ref", "--format=%(refname) %(objectname)")

    def tip(self, name: str) -> str:
        return git(self.repo, "rev-parse", self.branches[name])

    def holds(self, branch: str, commit: str) -> bool:
        return subprocess.run(["git", "-C", str(self.repo), "merge-base", "--is-ancestor", commit, branch]).returncode == 0


@pytest.fixture
def trial(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Trial:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    claude = bin_dir / "claude"
    claude.write_text(f"#!{sys.executable}\n" + STAND_IN.read_text(encoding="utf-8"), encoding="utf-8")
    claude.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.email", "test@example.com")
    git(repo, "config", "user.name", "Test")
    (repo / ".gitignore").write_text(".claude/\n", encoding="utf-8")
    (repo / "README.md").write_text("base\n", encoding="utf-8")
    git(repo, "add", ".")
    git(repo, "commit", "-m", "base")
    monkeypatch.chdir(repo)
    app = build_app(Settings.from_env({"XDG_DATA_HOME": str(tmp_path / "data")}))
    trial = Trial(app, repo, {}, {}, tmp_path / "gate-ok")
    assert CliRunner().invoke(app.cli, ["init"], obj=app).exit_code == 0
    rows = (("Milestone", None), ("Story", "Milestone"), ("A", "Story"), ("B", "Story"), ("C", "Story"))
    for name, parent in rows:
        args = ["add", "--title", name] + ([] if parent is None else ["--parent", trial.ids[parent]])
        trial.ids[name] = trial.invoke(*args)[1]["data"]["id"]
    for blocker, dependent in (("A", "B"), ("B", "C")):
        assert trial.invoke("block", trial.ids[dependent], "--by", trial.ids[blocker])[0] == 0
    for name in "ABC":
        trial.branches[name] = f"{PREFIX}/task-{name.lower()}-{trial.ids[name][:8]}"
    return trial


def stacked(trial: Trial) -> None:
    """A and B done, B on A, and C's branch cut from B's tip with nothing of its own, as a milestone run leaves it."""
    trial.gate.touch()
    assert trial.run_card("A")[0] == 0
    assert trial.run_card("B", trial.branches["A"])[0] == 0
    git(trial.repo, "branch", trial.branches["C"], trial.branches["B"])


def test_a_stacked_card_run_on_another_base_is_refused_and_discards_nothing(trial: Trial) -> None:
    stacked(trial)
    before = trial.refs()

    code, envelope = trial.run_card("C")

    assert (code, envelope["error"]["type"], trial.refs()) == (3, "CardBranchError", before), envelope
    assert f"--base-branch {trial.branches['B']}" in envelope["error"]["message"]

    code, envelope = trial.run_card("C", trial.branches["B"])

    assert (code, envelope["data"]["status"]) == (0, "done"), envelope
    assert trial.holds(trial.branches["C"], trial.tip("B"))


def test_an_existing_branch_that_lacks_the_stacked_base_is_refused(trial: Trial) -> None:
    trial.gate.touch()
    assert trial.run_card("A")[0] == 0
    git(trial.repo, "branch", trial.branches["B"], "main")
    before = trial.refs()

    code, envelope = trial.run_card("B", trial.branches["A"])

    assert (code, envelope["error"]["type"], trial.refs()) == (3, "CardBranchError", before), envelope
    assert trial.branches["A"] in envelope["error"]["message"]


def test_a_card_is_run_again_after_its_base_moved_on(trial: Trial) -> None:
    assert trial.run_card("A")[0] == 1
    trial.gate.touch()
    (trial.repo / "later.txt").write_text("later\n", encoding="utf-8")
    git(trial.repo, "add", "later.txt")
    git(trial.repo, "commit", "-m", "later")

    code, envelope = trial.run_card("A")

    assert (code, envelope["data"]["status"]) == (0, "done"), envelope


def test_an_escalated_card_run_is_resumed_by_the_command_its_comment_names(trial: Trial) -> None:
    code, envelope = trial.run_card("A")
    run_id = envelope["data"]["run_id"]
    assert (code, envelope["data"]["status"]) == (1, "escalated"), envelope
    assert f"next: `unlit resume {run_id}`" in trial.comments("A")[-1]
    trial.gate.touch()

    code, envelope = trial.resume(run_id)

    assert code == 0, envelope
    assert (envelope["data"]["status"], envelope["data"]["run_id"]) == ("done", run_id), envelope


def test_a_card_run_with_no_suite_is_told_a_command_that_works(trial: Trial) -> None:
    trial.gate.touch()
    code, envelope = trial.invoke(
        "run", "--card", trial.ids["A"], "--branch-prefix", PREFIX, "--base-branch", "main", "--isolation", "none",
        "--repo-dir", str(trial.repo),
    )
    run_id = envelope["data"]["run_id"]
    relaunch = f"unlit run --card {trial.ids['A']} --branch-prefix {PREFIX} --base-branch main --verify <command>"
    assert (code, f"next: `{relaunch}`" in trial.comments("A")[-1]) == (1, True), envelope

    for flags in ((), ("--verify", "git rev-parse --verify HEAD")):
        code, envelope = trial.invoke("resume", run_id, *flags, "--repo-dir", str(trial.repo))
        assert (code, envelope["error"]["type"], f"`{relaunch}`" in envelope["error"]["message"]) == (
            3, "NotResumableError", True,
        ), envelope

    assert trial.run_card("A")[1]["data"]["status"] == "done"


def test_a_card_run_given_a_checker_refuses_to_resume_from_a_checkpoint_saved_with_none(trial: Trial) -> None:
    code, envelope = trial.run_card("A")
    run_id = envelope["data"]["run_id"]
    assert (code, envelope["data"]["status"]) == (1, "escalated"), envelope
    with sqlite3.connect(trial.app.settings.data_dir / "runs.db") as db:
        db.execute(
            "UPDATE runs SET config = json_set(config, '$.check', json(?)) WHERE id = ?",
            (json.dumps({"commands": ["c"], "max_fixes": 3, "protected": []}), run_id),
        )
    trial.gate.touch()

    code, envelope = trial.resume(run_id)

    assert (code, envelope["error"]["type"]) == (3, "CheckpointMismatchError"), envelope
    saved, current = re.findall(r"digest ([0-9a-f]{64})", envelope["error"]["message"])
    assert envelope["error"]["message"].startswith("workflow changed since checkpoint: "), envelope
    assert saved != current, envelope
