"""A card run over a repository whose `unlit.toml` names a checker walks `check`, `fix` and `recheck` through the
real wiring; with no `[check]` table it walks the fourteen phases. A milestone run over such a repository checks the
integrated branch after the last merge and, on a finding, walks the `repair` workflow before the final verification."""

import json
import os
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import pytest
from typer.testing import CliRunner

from tests.acceptance.checker_stand_ins import (
    ABOVE_IGNORE,
    CACHE,
    DEEP,
    DEEP_PLANTED,
    EXCLUDE,
    FINDING,
    FIXER_MODE_ENV,
    FOURTEEN,
    GUARD,
    GUARD_EDIT,
    GUARD_RULE,
    HIDDEN,
    IDLE,
    IMPLEMENT_EDITS,
    IMPLEMENTATION,
    LINK,
    LOOSE,
    MARK,
    MARKER,
    PLANTED,
    PROFILE,
    REPLACE,
    SELF_IGNORE,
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

GUARD_DETAIL = (
    f"the fixer changed protected path(s): {GUARD_RULE}. Nothing it did is accepted; put those paths back as they were,"
    " then resume."
)
"""The escalation detail of a fix that changed the protected `GUARD_RULE`."""

STORY_FILES = ("story-a.txt", "story-b.txt")
"""The file each of the two stories writes; the checker reports its finding only while both exist."""

SHARED_IMPLEMENTATION = "# implementation of both stories\n"
"""The `IMPLEMENTATION.md` both stories write, identical so that their tips merge without a conflict."""

MILESTONE_SUITE = f"test ! -e {STORY_FILES[0]} -o ! -e {STORY_FILES[1]} -o -e {MARKER}"
"""The milestone run's one suite command: it passes with at most one story file present, or with the marker."""


def git(repo: Path, *args: str) -> str:
    """The stripped stdout of `git -C <repo> <args>`; a non-zero exit raises `CalledProcessError`."""
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


@dataclass
class Bench:
    """An app built by `bootstrap/` over one seeded repository holding one milestone, a first story with the card
    `card`, and every story `add_card` adds under the milestone."""

    app: App
    repo: Path
    card: str
    milestone: str = ""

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

    def add_card(self, title: str) -> str:
        """The id of a new card under a new story titled `title` under the milestone."""
        story = self.invoke("add", "--title", title, "--parent", self.milestone)[1]["data"]["id"]
        return self.invoke("add", "--title", f"{title} card", "--parent", story)[1]["data"]["id"]

    def branches(self) -> dict[str, str]:
        """Each card's branch, by card id, as `run --milestone --dry-run` over the milestone plans it, prefix `t`."""
        code, envelope = self.invoke(
            "run", "--milestone", self.milestone, "--branch-prefix", "t", "--base-branch", "main", "--dry-run",
            "--repo-dir", str(self.repo),
        )
        assert code == 0, envelope
        return {
            each["id"]: each["branch"]
            for level in envelope["data"]["levels"] for story in level["stories"] for each in story["subtasks"]
        }

    def run_milestone(self, suite: str) -> tuple[int, dict]:
        """The exit code and the envelope of `run --milestone` over the milestone, isolation `none`, base `main`, with
        `suite` as its one verification command."""
        return self.invoke(
            "run", "--milestone", self.milestone, "--branch-prefix", "t", "--base-branch", "main", "--isolation",
            "none", "--verify", suite, "--repo-dir", str(self.repo),
        )

    def resume(self, run_id: str) -> tuple[int, dict]:
        """The exit code and the envelope of `resume` of the run."""
        return self.invoke("resume", run_id, "--repo-dir", str(self.repo))

    def worktree_of(self, branch: str) -> Path:
        """The folder of the repository's worktree on `branch`."""
        listing = git(self.repo, "worktree", "list", "--porcelain").split("\n\n")
        return next(
            Path(block.split("\n")[0].removeprefix("worktree "))
            for block in listing if f"branch refs/heads/{branch}" in block.split("\n")
        )

    def walked(self, run_id: str) -> dict[str, list[tuple[str, list[str]]]]:
        """Each story of the run's status, by its card id: its subtasks' card ids with their phase names, in order."""
        status = self.invoke("status", run_id, "--repo-dir", str(self.repo))[1]["data"]
        return {
            story["card_id"]: [
                (subtask["card_id"], [phase["name"] for phase in subtask["phases"]]) for subtask in story["subtasks"]
            ]
            for story in status["stories"]
        }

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


class BuildBench(Protocol):
    """The `bench` fixture's factory."""

    def __call__(self, max_fixes: int | None, files: tuple[str, ...] = (), protected: tuple[str, ...] = ()) -> Bench:
        """A `Bench` whose repository is seeded by `seed_repository` with `max_fixes`, `files` and `protected`."""
        ...


@pytest.fixture
def bench(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> BuildBench:
    """A factory of one `Bench` per test, seeded by `seed_repository` with the given `max_fixes`, checker `files` and
    `protected` paths; the repository ignores `.claude/` and `__pycache__/`."""
    def build(max_fixes: int | None, files: tuple[str, ...] = (), protected: tuple[str, ...] = ()) -> Bench:
        bin_dir = tmp_path / "bin"
        bin_dir.mkdir()
        install_claude(bin_dir)
        monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
        repo = tmp_path / "repo"
        repo.mkdir()
        git(repo, "init", "-b", "main")
        git(repo, "config", "user.email", "test@example.com")
        git(repo, "config", "user.name", "Test")
        (repo / ".gitignore").write_text(".claude/\n__pycache__/\n", encoding="utf-8")
        (repo / "README.md").write_text("base\n", encoding="utf-8")
        git(repo, "add", ".")
        git(repo, "commit", "-m", "base")
        seed_repository(repo, max_fixes=max_fixes, files=files, protected=protected)
        monkeypatch.chdir(repo)
        app = build_app(Settings.from_env({"XDG_DATA_HOME": str(tmp_path / "data")}))
        assert CliRunner().invoke(app.cli, ["init"], obj=app).exit_code == 0
        bench = Bench(app, repo, "")
        bench.milestone = bench.invoke("add", "--title", "Milestone")[1]["data"]["id"]
        story = bench.invoke("add", "--title", "Story", "--parent", bench.milestone)[1]["data"]["id"]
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


def test_a_finding_of_the_integrated_branch_is_fixed_before_the_final_verification(
    bench: BuildBench, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(FIXER_MODE_ENV, MARK)
    trial = bench(2, STORY_FILES)
    cards = {trial.card: STORY_FILES[0], trial.add_card("Story B"): STORY_FILES[1]}
    branches = trial.branches()
    edits = {
        branches[card]: {name: f"{name}\n", IMPLEMENTATION: SHARED_IMPLEMENTATION} for card, name in cards.items()
    }
    (trial.repo / ".git" / IMPLEMENT_EDITS).write_text(json.dumps(edits), encoding="utf-8")

    code, envelope = trial.run_milestone(MILESTONE_SUITE)

    assert (code, envelope["data"]["done"], envelope["data"]["integrated"]["resolved"]) == (0, True, []), envelope
    walked = trial.walked(envelope["data"]["run_id"])
    assert walked["integrate"] == [("check", ["fix", "recheck"])], walked
    subtasks = {card: names for story, rows in walked.items() if story != "integrate" for card, names in rows}
    assert {card: ("check" in names, "fix" in names, "recheck" in names) for card, names in subtasks.items()} == {
        card: (True, False, False) for card in cards
    }, walked
    for path in (MARKER, *STORY_FILES):
        git(trial.repo, "cat-file", "-e", f"t-integrate:{path}")


@pytest.mark.parametrize("mode", [
    pytest.param(LINK, id="the profile replaced by a link to an identical copy"),
    pytest.param(HIDDEN, id="a cut profile committed and hidden from git status"),
    pytest.param(REPLACE, id="a cut profile committed and hidden behind a replace ref"),
])
def test_a_fixer_that_slips_a_profile_change_past_the_working_file_escalates_at_fix(
    bench: BuildBench, monkeypatch: pytest.MonkeyPatch, mode: str,
) -> None:
    monkeypatch.setenv(FIXER_MODE_ENV, mode)
    trial = bench(2)

    code, envelope = trial.run_card()

    assert (code, envelope["data"]["status"], envelope["data"]["failed_phase"]) == (1, "escalated", "fix"), envelope
    assert envelope["data"]["detail"].endswith(PROTECTED_DETAIL), envelope
    assert "verify" not in trial.phases(envelope["data"]["run_id"]), envelope


def test_an_ignored_cache_file_under_a_protected_folder_does_not_stop_the_fix(
    bench: BuildBench, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(FIXER_MODE_ENV, CACHE)
    trial = bench(2, protected=(GUARD,))

    code, envelope = trial.run_card()

    assert (code, envelope["data"]["status"]) == (0, "done"), envelope
    assert tuple(trial.phases(envelope["data"]["run_id"])) == CHECKED, envelope


def test_a_fixer_that_edits_a_path_the_profile_protects_escalates_at_fix(
    bench: BuildBench, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(FIXER_MODE_ENV, GUARD_EDIT)
    trial = bench(2, protected=(GUARD,))

    code, envelope = trial.run_card()

    assert (code, envelope["data"]["status"], envelope["data"]["failed_phase"]) == (1, "escalated", "fix"), envelope
    assert envelope["data"]["detail"].endswith(GUARD_DETAIL), envelope


def test_the_profile_s_cap_bounds_the_fixer_of_a_card(bench: BuildBench, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(FIXER_MODE_ENV, IDLE)
    trial = bench(3)

    code, envelope = trial.run_card()

    assert (code, envelope["data"]["status"], envelope["data"]["failed_phase"]) == (1, "escalated", "recheck"), envelope
    attempts = trial.attempts(envelope["data"]["run_id"])
    assert ({"fix.1", "fix.2", "fix.3"} <= attempts, "fix.4" in attempts) == (True, False), envelope


def a_two_story_milestone(trial: Bench) -> None:
    """Give the milestone a second story and make each story's implement phase write its own file of `STORY_FILES`,
    so the checker finds the missing marker only on the integrated branch."""
    cards = {trial.card: STORY_FILES[0], trial.add_card("Story B"): STORY_FILES[1]}
    branches = trial.branches()
    edits = {
        branches[card]: {name: f"{name}\n", IMPLEMENTATION: SHARED_IMPLEMENTATION} for card, name in cards.items()
    }
    (trial.repo / ".git" / IMPLEMENT_EDITS).write_text(json.dumps(edits), encoding="utf-8")


def test_a_resume_after_the_integrated_branch_s_fixer_changed_the_profile_escalates_again_until_it_is_put_back(
    bench: BuildBench, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(FIXER_MODE_ENV, PROFILE)
    trial = bench(2, STORY_FILES)
    a_two_story_milestone(trial)
    code, envelope = trial.run_milestone(MILESTONE_SUITE)
    assert (code, envelope["data"].get("escalated")) == (1, True), envelope
    run_id = envelope["data"]["run_id"]
    assert PROTECTED_DETAIL in envelope["data"]["detail"], envelope
    monkeypatch.setenv(FIXER_MODE_ENV, MARK)

    again, resumed = trial.resume(run_id)

    assert (again, resumed["data"].get("escalated"), PROTECTED_DETAIL in resumed["data"]["detail"]) == (1, True, True), resumed
    integration = trial.worktree_of("t-integrate")
    git(integration, "revert", "--no-edit", git(integration, "log", "-1", "--format=%H", "--grep", "touch the profile"))
    monkeypatch.setenv(FIXER_MODE_ENV, IDLE)
    done, finished = trial.resume(run_id)
    assert (done, finished["data"].get("done")) == (0, True), finished
    git(trial.repo, "cat-file", "-e", f"t-integrate:{MARKER}")
    assert git(trial.repo, "diff", "main", "t-integrate", "--", "unlit.toml") == "", finished


def test_a_resume_after_the_integrated_branch_s_fix_was_left_uncommitted_ends_done_only_with_the_fix_committed(
    bench: BuildBench, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(FIXER_MODE_ENV, LOOSE)
    trial = bench(2, STORY_FILES)
    a_two_story_milestone(trial)
    code, envelope = trial.run_milestone(MILESTONE_SUITE)
    assert (code, envelope["data"].get("escalated")) == (1, True), envelope
    run_id = envelope["data"]["run_id"]
    assert "the fix is not committed" in envelope["data"]["detail"], envelope

    again, resumed = trial.resume(run_id)

    assert (again, "the fix is not committed" in resumed["data"]["detail"]) == (1, True), resumed
    monkeypatch.setenv(FIXER_MODE_ENV, MARK)
    done, finished = trial.resume(run_id)
    assert (done, finished["data"].get("done")) == (0, True), finished
    git(trial.repo, "cat-file", "-e", f"t-integrate:{MARKER}")


def test_the_repair_of_the_integrated_branch_keeps_the_profile_s_protected_paths_and_cap(
    bench: BuildBench, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(FIXER_MODE_ENV, GUARD_EDIT)
    trial = bench(1, STORY_FILES, protected=(GUARD,))
    a_two_story_milestone(trial)

    code, envelope = trial.run_milestone(MILESTONE_SUITE)

    assert (code, GUARD_DETAIL in envelope["data"]["detail"]) == (1, True), envelope
    monkeypatch.setenv(FIXER_MODE_ENV, IDLE)
    git(trial.worktree_of("t-integrate"), "revert", "--no-edit", "HEAD")
    again, resumed = trial.resume(envelope["data"]["run_id"])
    assert (again, "phase 'recheck' ended escalated" in resumed["data"]["detail"]) == (1, True), resumed
    walked = trial.walked(envelope["data"]["run_id"])
    assert walked["integrate"] == [("check", ["fix", "recheck"])], walked


def test_a_file_planted_under_a_protected_folder_and_hidden_by_info_exclude_escalates_at_fix(
    bench: BuildBench, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(FIXER_MODE_ENV, EXCLUDE)
    trial = bench(2, protected=(GUARD,))

    code, envelope = trial.run_card()

    assert (code, envelope["data"]["status"], envelope["data"]["failed_phase"]) == (1, "escalated", "fix"), envelope
    assert f"the fixer changed protected path(s): {PLANTED}." in envelope["data"]["detail"], envelope


def a_hand_fix(worktree: Path) -> None:
    """Write the marker in `worktree`, as a person putting the check right would, and commit nothing."""
    (worktree / MARKER).write_text("ok\n", encoding="utf-8")


def test_a_card_resumed_at_recheck_over_a_hand_fix_left_uncommitted_escalates_until_it_is_committed(
    bench: BuildBench, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(FIXER_MODE_ENV, IDLE)
    trial = bench(1)
    code, envelope = trial.run_card()
    assert (code, envelope["data"]["failed_phase"]) == (1, "recheck"), envelope
    run_id, worktree = envelope["data"]["run_id"], Path(envelope["data"]["worktree"])
    a_hand_fix(worktree)

    again, resumed = trial.resume(run_id)

    assert (again, resumed["data"]["status"], resumed["data"]["failed_phase"]) == (1, "escalated", "recheck"), resumed
    assert "the fix is not committed, so the branch would not hold it: ?? checked-ok" in resumed["data"]["detail"], resumed
    git(worktree, "add", MARKER)
    git(worktree, "commit", "-m", "fix: add the marker by hand")
    done, finished = trial.resume(run_id)
    assert (done, finished["data"]["status"]) == (0, "done"), finished
    git(trial.repo, "cat-file", "-e", f"{envelope['data']['branch']}:{MARKER}")


def test_an_integrate_repair_resumed_at_recheck_over_a_hand_fix_left_uncommitted_escalates_until_it_is_committed(
    bench: BuildBench, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(FIXER_MODE_ENV, IDLE)
    trial = bench(1, STORY_FILES)
    a_two_story_milestone(trial)
    code, envelope = trial.run_milestone(MILESTONE_SUITE)
    assert (code, "phase 'recheck' ended escalated" in envelope["data"]["detail"]) == (1, True), envelope
    assert "and commit the fix, then resume the run." in envelope["data"]["detail"], envelope
    run_id, integration = envelope["data"]["run_id"], trial.worktree_of("t-integrate")
    a_hand_fix(integration)

    again, resumed = trial.resume(run_id)

    assert (again, "the fix is not committed" in resumed["data"]["detail"]) == (1, True), resumed
    git(integration, "add", MARKER)
    git(integration, "commit", "-m", "fix: add the marker by hand")
    done, finished = trial.resume(run_id)
    assert (done, finished["data"].get("done")) == (0, True), finished
    git(trial.repo, "cat-file", "-e", f"t-integrate:{MARKER}")


@pytest.mark.parametrize("mode, protected, named", [
    pytest.param(SELF_IGNORE, GUARD, ("guard/.gitignore", PLANTED), id="a gitignore inside the entry ignoring itself"),
    pytest.param(ABOVE_IGNORE, DEEP, ("guard/.gitignore", DEEP_PLANTED), id="a gitignore above the entry ignoring itself"),
])
def test_a_file_planted_under_a_protected_folder_and_hidden_by_a_new_gitignore_escalates_at_fix(
    bench: BuildBench, monkeypatch: pytest.MonkeyPatch, mode: str, protected: str, named: tuple[str, ...],
) -> None:
    monkeypatch.setenv(FIXER_MODE_ENV, mode)
    trial = bench(2, protected=(protected,))

    code, envelope = trial.run_card()

    assert (code, envelope["data"]["status"], envelope["data"]["failed_phase"]) == (1, "escalated", "fix"), envelope
    assert f"the fixer changed protected path(s): {', '.join(named)}." in envelope["data"]["detail"], envelope
