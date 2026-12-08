"""A card run over a repository whose `unlit.toml` names a checker walks `check`, `fix` and `recheck` through the
real wiring; with no `[check]` table it walks the fourteen phases."""

import json
import os
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import pytest
from typer.testing import CliRunner

from tests.acceptance.checker_stand_ins import (
    FINDING,
    FIXER_MODE_ENV,
    FOURTEEN,
    IDLE,
    MARK,
    MARKER,
    PROFILE,
    install_claude,
    seed_repository,
)
from unlit.bootstrap.app import App, build_app
from unlit.bootstrap.settings import Settings

CHECKED = (*FOURTEEN[:12], "check", "fix", "recheck", "verify", "mark_done")
"""The phases of a checked card whose first check finds something and whose first fix clears it."""

PROTECTED_DETAIL = (
    "the fixer changed protected path(s): unlit.toml. Nothing it did is accepted; put those paths back as they were,"
    " then resume."
)
"""The escalation detail of a fix that changed the profile."""


def git(repo: Path, *args: str) -> str:
    """The stripped stdout of `git -C <repo> <args>`; a non-zero exit raises `CalledProcessError`."""
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


@dataclass
class Bench:
    """An app built by `bootstrap/` over one seeded repository holding one milestone, one story and one card."""

    app: App
    repo: Path
    card: str

    def invoke(self, *args: str) -> tuple[int, dict]:
        """The exit code and the parsed envelope of the command `args`."""
        result = CliRunner().invoke(self.app.cli, list(args), obj=self.app)
        return result.exit_code, json.loads(result.stdout)

    def run_card(self) -> tuple[int, dict]:
        """The exit code and the envelope of `run --card` over the card, isolation `none`, base `main`."""
        return self.invoke(
            "run", "--card", self.card, "--branch-prefix", "t", "--base-branch", "main", "--isolation", "none",
            "--verify", "git rev-parse --verify HEAD", "--repo-dir", str(self.repo),
        )

    def phases(self, run_id: str) -> list[str]:
        """The phase names of the run's events, in the order each first appears."""
        events = self.invoke("events", run_id)[1]["data"]["events"]
        return list(dict.fromkeys(event["phase"] for event in events if event.get("phase")))

    def folder(self, run_id: str) -> Path:
        """The folder that holds the card's attempt folders for the run."""
        return self.app.settings.data_dir / "runs" / run_id / self.card

    def attempts(self, run_id: str) -> set[str]:
        """The names (`<phase>.<n>`) of the card's attempt folders for the run."""
        return {entry.name for entry in self.folder(run_id).iterdir() if entry.is_dir()}

    def findings(self, run_id: str, attempt: str) -> list[dict]:
        """The parsed `findings.json` of one attempt folder."""
        return json.loads((self.folder(run_id) / attempt / "findings.json").read_text(encoding="utf-8"))


@pytest.fixture
def bench(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Callable[[int | None], Bench]:
    """A factory of one `Bench` per test, seeded by `seed_repository` with the given `max_fixes`."""
    def build(max_fixes: int | None) -> Bench:
        bin_dir = tmp_path / "bin"
        bin_dir.mkdir()
        install_claude(bin_dir)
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
        seed_repository(repo, max_fixes=max_fixes)
        monkeypatch.chdir(repo)
        app = build_app(Settings.from_env({"XDG_DATA_HOME": str(tmp_path / "data")}))
        assert CliRunner().invoke(app.cli, ["init"], obj=app).exit_code == 0
        bench = Bench(app, repo, "")
        milestone = bench.invoke("add", "--title", "Milestone")[1]["data"]["id"]
        story = bench.invoke("add", "--title", "Story", "--parent", milestone)[1]["data"]["id"]
        bench.card = bench.invoke("add", "--title", "Card", "--parent", story)[1]["data"]["id"]
        return bench
    return build


def test_a_finding_is_fixed_in_one_loop_and_the_card_is_done(
    bench: Callable[[int | None], Bench], monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(FIXER_MODE_ENV, MARK)
    trial = bench(2)

    code, envelope = trial.run_card()

    assert (code, envelope["data"]["status"]) == (0, "done"), envelope
    run_id, branch = envelope["data"]["run_id"], envelope["data"]["branch"]
    assert tuple(trial.phases(run_id)) == CHECKED, envelope
    assert ("fix.1" in trial.attempts(run_id), "fix.2" in trial.attempts(run_id)) == (True, False), envelope
    git(trial.repo, "cat-file", "-e", f"{branch}:{MARKER}")
    added = git(trial.repo, "log", branch, "--format=%s", "--", MARKER)
    assert added.splitlines() == ["fix: add the marker"], envelope


def test_a_finding_that_stays_escalates_with_the_finding_in_the_envelope(
    bench: Callable[[int | None], Bench], monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(FIXER_MODE_ENV, IDLE)
    trial = bench(2)

    code, envelope = trial.run_card()

    assert (code, envelope["data"]["status"], envelope["data"]["failed_phase"]) == (1, "escalated", "recheck"), envelope
    run_id = envelope["data"]["run_id"]
    assert FINDING in envelope["data"]["detail"], envelope
    assert envelope["data"]["detail"].endswith(f"All of them: {trial.folder(run_id) / 'recheck.2'}/findings.json"), envelope
    attempts = trial.attempts(run_id)
    assert {"fix.1", "fix.2", "recheck.1", "recheck.2"} <= attempts, envelope
    assert "fix.3" not in attempts, envelope
    rows = trial.findings(run_id, "recheck.2")
    assert isinstance(rows, list), rows
    assert FINDING in [row["message"] for row in rows], envelope
    assert "verify" not in trial.phases(run_id), envelope


def test_a_fixer_that_edits_the_profile_escalates_at_fix(
    bench: Callable[[int | None], Bench], monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(FIXER_MODE_ENV, PROFILE)
    trial = bench(2)

    code, envelope = trial.run_card()

    assert (code, envelope["data"]["status"], envelope["data"]["failed_phase"]) == (1, "escalated", "fix"), envelope
    assert envelope["data"]["detail"].endswith(PROTECTED_DETAIL), envelope
    phases = trial.phases(envelope["data"]["run_id"])
    assert ("recheck" in phases, "verify" in phases) == (False, False), envelope


def test_a_repository_with_no_checker_runs_the_fourteen_phases(
    bench: Callable[[int | None], Bench], monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(FIXER_MODE_ENV, MARK)
    trial = bench(None)

    code, envelope = trial.run_card()

    assert (code, envelope["data"]["status"]) == (0, "done"), envelope
    run_id = envelope["data"]["run_id"]
    assert tuple(trial.phases(run_id)) == FOURTEEN, envelope
    checked = {name for name in trial.attempts(run_id) if name.split(".")[0] in ("check", "fix", "recheck")}
    assert checked == set(), envelope
