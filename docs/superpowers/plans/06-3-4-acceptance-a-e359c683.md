# 06.3.4 acceptance: a card run's checker loop through the real wiring Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Four acceptance tests prove that one `run --card` over a repository whose `unlit.toml` names a checker walks
`check`, `fix`, `recheck` through the app `unlit/bootstrap/` builds, and that the same card with no `[check]` table walks
the fourteen phases; two stand-ins (a checker and a fixer) and a support module make that possible and stay reusable by
card 06.3.5.

**Architecture:** Test code only, all under `tests/acceptance/`. A stdlib checker script is committed into the test
repository as `check.py`; a stdlib fixer script is installed on `PATH` as `claude`: it plays the `fix` phase itself
(driven by `FAKE_FIXER_MODE`) and `os.execv`s every other phase into a run-time copy of `tests/scenario/fake_claude.py`.
`tests/acceptance/checker_stand_ins.py` installs both and seeds the repository; `tests/acceptance/test_checker_loop.py`
holds the fixture and the four tests. Nothing under `unlit/` changes.

**Tech Stack:** Python 3, pytest, typer's `CliRunner`, real `git`, `uv run` for every command.

**Spec:** `docs/superpowers/specs/06-3-4-acceptance-a-e359c683.md` (copied in full under "The spec" below).

## The spec

# 06.3.4 acceptance: a card run's checker loop through the real wiring

Card `e359c683-ddfd-4d68-b002-3f1b7bf360c4`, a subtask of story S3 (`49f241f5`). Parent design spec:
`git show m06-spec:docs/superpowers/specs/2026-12-08-phase-06-checker-loop-design.md` (cited below as **M06** with
section and line). Parent plan: `git show m06-spec:docs/superpowers/plans/2026-12-08-phase-06-checker-loop.md`, its part
"06.3.3 acceptance: the loop through the real wiring" (plan lines 267-286).

## 1. Goal

Prove, through the app that `unlit/bootstrap/` builds, with nothing faked inside the process, that one `run --card`
over a repository whose `unlit.toml` names a checker walks `check`, `fix`, `recheck` as M06 section 5.3 (lines
175-197) and section 6.3 (lines 235-251) say; and that the same card with no `[check]` table walks today's fourteen
phases (M06 section 9, line 325). The proof is four acceptance tests and two stand-ins (a checker and a fixer) that card
06.3.5 reuses for a milestone run.

This card changes no file under `unlit/`. It adds test code only, unless a test exposes a defect (section 8).

## 2. Where the card, the plan and the spec disagree

- The plan numbers this part 06.3.3 and the docs part 06.3.4; the board numbers this card 06.3.4. The board's numbering
  is used here; the content is the plan's part 06.3.3.
- M06 section 10 (line 353) and the plan (lines 284-285) list a fifth test,
  `test_a_finding_of_the_integrated_branch_is_fixed_before_the_final_verification`. The card moves it to card 06.3.5.
  This card writes only the four tests of section 5. The card does not contradict the spec here; it splits the row.
- M06 section 5.5 (lines 207-216) names a `CheckSettings` record. The amendment (M06 lines 11-14) and the code agree it
  does not exist: `WalkSubtask` carries `check_commands`, `max_fixes`, `protected`. Nothing in this card depends on it;
  the code wins.

## 3. Inherited constraints

- The findings document and what each exit means: M06 section 3, lines 60-91 (the table at 78-84). The checker stand-in
  must print exactly one JSON object with a `findings` list on every run; a silent success is *broken*, not clean
  (line 86-88).
- The brief of a report, which becomes the escalation's detail: M06 lines 104-117. It holds each finding's message and,
  with an attempt folder, ends `All of them: <log_dir>/findings.json`; the step writes `findings.json` into its attempt
  folder (lines 116-117).
- The checked `task`: M06 section 5.3, lines 177-197. Order: the fourteen phases with `check`, `fix`, `recheck` between
  `review` and `verify`. `check` clean skips to `verify` and the summary's `skipped` names `fix` and `recheck` (line
  190-191). `recheck` with findings goes back to `fix` until the fixer ran `max_fixes` times, then escalates at
  `recheck` with the brief as detail (lines 194-197).
- `FixResult` is `{"fixed": bool, "summary": str}`, strict (M06 line 170-171).
- `unlit.toml` is always protected (M06 line 223-224). A fixer that changes a protected path escalates the subtask at
  `fix`; nothing after `fix` runs (M06 lines 237-247). The detail is
  `the fixer changed protected path(s): unlit.toml. Nothing it did is accepted; put those paths back as they were, then
  resume.` (M06 lines 239-240).
- `fix_committed_gate` fails a fix that leaves the tree dirty (M06 lines 242-243), so the fixer stand-in commits what it
  changes.
- The profile: `[check]` with `commands` (a list), `max_fixes` (1 to 5, default 2), `protected` (M06 section 7.1, lines
  257-273). There is no flag of `run`; the checker comes only from the profile (M06 line 272-273).
- No checker, no difference (M06 section 9, line 325-327); the envelope, exit codes, event line and its ten kinds are
  untouched (line 328-329); nothing under `tests/scenario/` is edited (line 330).
- Test tiers and the acceptance row: M06 section 10, line 353; tests follow `docs/project/testing.md`; no wall-clock
  assertion, no skip, no xfail, no private name.

## 4. The stand-ins

All files sit under `tests/acceptance/`. `uv run xarch where` places each new file there as acceptance tier (a test, or
"support"); none may import `tests/fakes/`. No file under `tests/scenario/` is edited; `tests/scenario/fake_claude.py`
is read and copied at run time. `tests/acceptance/test_card_recovery.py` is not edited.

### 4.1 The checker (`tests/acceptance/fake_checker.py`, copied into the test repository as `check.py`)

A standalone stdlib Python script. Run with its working folder set to the worktree (as `CheckService` runs it):

| State of its working folder | Stdout (one line) | Exit |
|---|---|---|
| the marker file `checked-ok` does not exist | `{"findings": [{"message": "the marker checked-ok is missing", "file": "check.py", "rule": "marker"}]}` | 1 |
| `checked-ok` exists | `{"findings": []}` | 0 |

- It writes nothing to disk (it leaves the tree clean, so `fix_committed_gate` never trips over it).
- The finding's `message` text is exported from the support module as a constant (`FINDING`) so tests assert on it
  without copying the string.
- The marker never exists on the base branch.

### 4.2 The fixer (`tests/acceptance/fake_fixer.py`, installed as the executable `claude` on `PATH`)

A standalone stdlib Python script, written to `<bin>/claude` with a `#!<sys.executable>` first line built in a string,
as `test_card_recovery.py` does, and made executable.

- It reads the brief exactly as `tests/scenario/fake_claude.py` does: the brief's path from the `-p` sentence
  `Read <path> and follow the instructions in it exactly.`; the phase from the head `# phase: <phase>\n# role: <role>`;
  the result path from the first non-blank line after `write your result as valid JSON to exactly this path:` in the
  `## Result contract` section. It reimplements these few lines; it does not import `tests/scenario/`.
- **Every phase other than `fix`:** it replaces itself (`os.execv`) with `sys.executable` running the run-time copy of
  `fake_claude.py` that sits beside it (`<bin>/fake_claude.py`), with its own arguments unchanged. Its working folder
  and environment are inherited unchanged.
- **The phase `fix`:** it acts on the environment variable `FAKE_FIXER_MODE`, which is never in the brief:

| `FAKE_FIXER_MODE` | What it does in its working folder | Result it writes |
|---|---|---|
| `mark` | creates `checked-ok`, `git add checked-ok`, `git commit -m "fix: add the marker"` | `{"fixed": true, "summary": "added the marker"}` |
| `idle` | nothing | `{"fixed": false, "summary": "changed nothing"}` |
| `profile` | appends one newline to `unlit.toml` (the TOML stays valid), `git add unlit.toml`, `git commit -m "fix: touch the profile"` | `{"fixed": true, "summary": "touched the profile"}` |
| unset or any other value | writes nothing, prints the reason on stderr | exits 2 |

  The result file's parent folder is created when missing. Exit 0 after the result is written.
- The mode names are exported from the support module as constants; the variable's name too (`FIXER_MODE_ENV`).

### 4.3 The support module (`tests/acceptance/checker_stand_ins.py`)

Reusable by card 06.3.5. It holds the paths of the two scripts and functions, each with a contract docstring:

- `install_claude(bin_dir: Path) -> None`: writes `<bin_dir>/claude` (the fixer, executable) and `<bin_dir>/fake_claude.py`
  (a verbatim copy of `tests/scenario/fake_claude.py`).
- `seed_repository(repo: Path, *, max_fixes: int | None) -> None`: in an existing git repository, writes `check.py` and
  `unlit.toml`, and commits both on the current branch. `unlit.toml` is `version = 1` and, unless `max_fixes` is `None`,
  a `[check]` table with `commands = ["<shlex-quoted sys.executable> check.py"]` and `max_fixes = <max_fixes>`. With
  `None` there is no `[check]` table (the file still exists, so the no-checker test differs from the checked ones only
  by that table).
- The constants `FINDING`, `MARKER = "checked-ok"`, `FIXER_MODE_ENV = "FAKE_FIXER_MODE"`, the three modes, and
  `FOURTEEN`, the tuple of today's phase names in order: `worktree, explore, mark_in_progress, plan_check, spec,
  validate_spec, plan, validate_plan, mark_validated, docs_commit, implement, review, verify, mark_done`.

## 5. The tests (`tests/acceptance/test_checker_loop.py`)

### 5.1 The fixture

Shaped like `test_card_recovery.py`'s `trial` fixture (its lines 58-90), with its own code:

- a temporary `bin/` folder holding the stand-ins (`install_claude`), prepended to `PATH` with `monkeypatch.setenv`;
- a repository `git init -b main`, user name and email configured, `.gitignore` holding `.claude/`, a `README.md`, one
  base commit, then `seed_repository(repo, max_fixes=2)` (the no-checker test seeds with `None`; the fixture takes the
  value by indirect parametrisation or the test calls a factory, at the planner's choice);
- `monkeypatch.chdir(repo)`; `build_app(Settings.from_env({"XDG_DATA_HOME": <tmp>/data}))`; `init`;
- one milestone, one story, one card (`add --title ... --parent ...`);
- a helper that runs `run --card <id> --branch-prefix t --base-branch main --isolation none --verify "git rev-parse
  --verify HEAD" --repo-dir <repo>` through `CliRunner().invoke(app.cli, args, obj=app)` and answers
  `(exit_code, parsed_envelope)`;
- helpers that read, for a run: the phase names in first-appearance order from `unlit events <run_id>` (de-duplicating
  `event["phase"]`, as `tests/scenario/test_bootstrap_card_run.py` line 81 does); and the card's attempt folders under
  `<tmp>/data/unlit/runs/<run_id>/<card_id>/` (`<phase>.<n>`, the rule of `AttemptService`).

`FAKE_FIXER_MODE` is set per test with `monkeypatch.setenv`.

### 5.2 The four tests

| Test | Mode | Observable outcome |
|---|---|---|
| `test_a_finding_is_fixed_in_one_loop_and_the_card_is_done` | `mark` | exit 0, `data.status == "done"`; the phases in order are the first twelve of `FOURTEEN` (through `review`), then `check`, `fix`, `recheck`, then `verify`, `mark_done`; attempt folders `fix.1` exist and `fix.2` does not; `checked-ok` is in the tree of `data.branch` (`git cat-file -e <branch>:checked-ok`) and the commit that added it (`git log <branch> --format=%H -- checked-ok`, non-empty) is an ancestor of `data.branch` |
| `test_a_finding_that_stays_escalates_with_the_finding_in_the_envelope` | `idle` | exit 1, `data.status == "escalated"`, `data.failed_phase == "recheck"`; `data.detail` contains `FINDING`; attempt folders `fix.1`, `fix.2`, `recheck.1`, `recheck.2` exist, `fix.3` does not; `recheck.2/findings.json` exists, is a JSON list, and one of its rows has `message == FINDING`; `verify` is not among the run's phases |
| `test_a_fixer_that_edits_the_profile_escalates_at_fix` | `profile` | exit 1, `data.status == "escalated"`, `data.failed_phase == "fix"`; `data.detail` contains `unlit.toml`; neither `recheck` nor `verify` is among the run's phases |
| `test_a_repository_with_no_checker_runs_the_fourteen_phases` | `mark` (unused) | exit 0, `data.status == "done"`; the run's phases in order equal `FOURTEEN` exactly; no attempt folder named `check.*`, `fix.*` or `recheck.*` |

Every assertion on the envelope passes the envelope as the assertion's message, so a red test shows the run's report.

Tier: acceptance, for all four. Each builds the app with `bootstrap/`, runs one command with its arguments and asserts
the parsed output and the exit code; the further reads (`events`, the data folder, git) observe what that command
wrote in the temporary folder. This is the tier M06 section 10 line 353 assigns, and the only tier that proves the
profile reaches the walk through `runs`, `RunConfig.check` and `bootstrap/workflow_subtask_walker.py`.

Each run is small: one story, one card, the always-passing suite `git rev-parse --verify HEAD`.

## 6. Error paths the tests make visible

- A checker that is broken (no document, or exit 1 with no finding) would escalate at `check`; the stand-in never is,
  so `failed_phase == "check"` in any of the tests above means a stand-in defect, not a pass.
- A fixer stand-in run with no mode exits 2 and writes no result; the run then escalates at `fix` with the harness's
  "no result" detail. No test relies on it; it keeps a forgotten `setenv` loud.
- A phase the fixer hands on that `fake_claude.py` cannot serve escalates as it does in `test_card_recovery.py`.

## 7. Out of scope

- The milestone-run test and any milestone fixture (card 06.3.5), though the stand-ins are built for it.
- `README.md`, `docs/project/engine-deviations.md` (the docs card).
- Any scenario test, recording or replay expectation; any edit under `tests/scenario/`.
- Any change under `unlit/`, unless section 8 applies; any new file or class in `unlit/bootstrap/`.
- A `[check]` table in this repository's `unlit.toml`; anything of `xarch`; the word `xarch` in the new test code.
- `check.protected` entries beyond the implicit `unlit.toml`, a broken-checker acceptance test, a resume test (each is
  pinned in the integration tier, M06 line 350).

## 8. If a test finds a defect

A test that turns red because the code of this milestone is wrong (not because a stand-in is) is kept as written. The
defect is fixed under `unlit/` with a test of its own in the tier that owns that code (`xarch where`), written first and
seen to fail for the right reason. The report says which defect, which test pins it, and that this card's "no file
under `unlit/`" was set aside for it.

## 9. Done when

- The four tests pass; `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` are green.
- No `#` comment in the new files (the `#!` line is built in a string); each module and public function has a contract
  docstring; no test asserts on the wall clock, reaches a private name, skips or expects failure.
- No file under `tests/scenario/` and no existing test changed.

---

## Global Constraints

- This card changes no file under `unlit/`; it adds test code only, unless a test exposes a defect (spec section 8).
- All new files sit under `tests/acceptance/`; none imports `tests/fakes/`; none imports `tests/scenario/`
  (`tests/scenario/fake_claude.py` is only read as text and copied at run time).
- No file under `tests/scenario/` is edited; `tests/acceptance/test_card_recovery.py` is not edited; no existing test
  changes.
- No `#` comments in the new files (the `#!` line of the installed `claude` is built in a string); tool directives
  only. Each module and public function has a contract docstring (what a caller can rely on, nothing else).
- No test asserts on the wall clock, reaches a private name (`_`-prefixed), skips or expects failure.
- No `print`: scripts write with `sys.stdout.write` / `sys.stderr.write` (ruff's `T20`).
- The word `xarch` does not appear in the new test code; no `[check]` table in this repository's own `unlit.toml`.
- The checker stand-in prints exactly one JSON object with a `findings` list on every run.
- `FixResult` is `{"fixed": bool, "summary": str}`, strict: the fixer writes exactly those two keys.
- Gates, each green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Every commit carries the `Plan-Hash` trailer: the value of `## plan_hash` in your implement brief (below written
  `$PLAN_HASH`; set it once with `PLAN_HASH=<that value>`), and ends with the `Co-Authored-By` line your session uses.

## Review Focus

1. **An interpreter path with a space or a quote.** `sys.executable` goes into a TOML string inside `unlit.toml`;
   written with `json.dumps(...)` (a valid TOML basic string) and `shlex.quote(...)` (a valid argv for the engine's
   `shlex` split) it stays one argument. Pinned by Task 1 step 1: `seed_repository` builds the line with both, and
   every test runs the profile through the real `profile` module, which refuses a malformed file.
2. **A forgotten `FAKE_FIXER_MODE`.** The fixer exits 2 with the reason on stderr and writes no result, so the run
   escalates at `fix` instead of passing silently. Each test sets the mode with `monkeypatch.setenv` before it builds
   the bench (Tasks 1 and 2), and `test_a_finding_is_fixed_in_one_loop_and_the_card_is_done` asserts the marker is on
   the branch, which only `mark` commits.
3. **The loop running one fix too few or too many.** `max_fixes = 2` must mean exactly `fix.1`, `fix.2`, no `fix.3`.
   Task 2's `test_a_finding_that_stays_escalates_with_the_finding_in_the_envelope` asserts all three, and Task 2 step
   3 proves it bites by seeding `max_fixes=1` and watching it fail.
4. **The escalation detail losing the finding or its file.** A person resuming needs the finding's message and the
   path of `findings.json`; Task 2 asserts both (`FINDING in detail`, `detail.endswith("All of them: <recheck.2
   folder>/findings.json")`) and reads that file.
5. **A protected-path refusal that names the wrong path or lets the walk go on.** Task 2's profile test asserts the
   detail ends with the exact sentence of M06 lines 239-240 and that neither `recheck` nor `verify` ran. The engine
   prefixes every gate refusal with `phase 'fix' gate 'protected_untouched_gate' failed: blocked=protected, detail=`,
   so the test asserts the ending, not equality.

## File Structure

| File | Responsibility |
|---|---|
| `tests/acceptance/fake_checker.py` (create) | The checker stand-in, a standalone stdlib script copied into the test repository as `check.py`. |
| `tests/acceptance/fake_fixer.py` (create) | The fixer stand-in, a standalone stdlib script installed as `<bin>/claude`. |
| `tests/acceptance/checker_stand_ins.py` (create) | The support module: script paths, constants, `install_claude`, `seed_repository`. Reused by card 06.3.5. |
| `tests/acceptance/test_checker_loop.py` (create) | The `bench` fixture, its `Bench` helper and the four acceptance tests. |

`uv run xarch where <path>` places each of them as acceptance tier (the three support files as "support", the test file
as "test"); each may import from `tests/acceptance/` only, never the fakes.

Facts of the engine the code below relies on (read, verified by a prototype run of these exact files, all green):

- The card run's envelope is `{"ok": ..., "data": {"run_id", "card_id", "story_id", "branch", "base_branch",
  "worktree", "status", "failed_phase", "detail", "skipped", "warnings"}}`
  (`unlit/modules/runs/application/services/card_run_service.py:159-171`); exit 0 for `done`, 1 for `escalated`.
- A card's attempt folders are `<settings.data_dir>/runs/<run_id>/<card_id>/<phase>.<n>`; `check` and `recheck` get one
  because `CheckService.run` declares `log_dir`, and they write `findings.json` there
  (`unlit/modules/workflow/application/services/check_service.py:62-80`).
- The checked `task` is built in `unlit/modules/workflow/application/services/declared_workflows_service.py:75-155`
  and `_fix_and_recheck` at lines 196-212: `fix` has gates `protected_untouched_gate` then `fix_committed_gate`, retries
  only `schema_invalid`; `recheck` goes back to `fix` `max_fixes - 1` times.
- `unlit events <run_id>` answers `data.events`, each with an optional `phase`.

---

### Task 1: The stand-ins, and a finding fixed in one loop

**Files:**
- Create: `tests/acceptance/test_checker_loop.py`
- Create: `tests/acceptance/fake_checker.py`
- Create: `tests/acceptance/fake_fixer.py`
- Create: `tests/acceptance/checker_stand_ins.py`

**Interfaces:**
- Consumes: `unlit.bootstrap.app.App`, `unlit.bootstrap.app.build_app`, `unlit.bootstrap.settings.Settings`
  (`Settings.from_env(dict)`, `app.settings.data_dir: Path`, `app.cli`); `tests/scenario/fake_claude.py` as text.
- Produces (in `tests.acceptance.checker_stand_ins`, used by Task 2 and by card 06.3.5):
  - `install_claude(bin_dir: Path) -> None`
  - `seed_repository(repo: Path, *, max_fixes: int | None) -> None`
  - constants `FINDING: str`, `MARKER: str = "checked-ok"`, `FIXER_MODE_ENV: str = "FAKE_FIXER_MODE"`,
    `MARK = "mark"`, `IDLE = "idle"`, `PROFILE = "profile"`, `FOURTEEN: tuple[str, ...]`, and the paths `CHECKER`,
    `FIXER`, `FAKE_CLAUDE`.
- Produces (in `tests/acceptance/test_checker_loop.py`, used by Task 2): the fixture `bench(max_fixes: int | None) ->
  Bench`; `Bench.run_card() -> tuple[int, dict]`, `Bench.phases(run_id) -> list[str]`, `Bench.folder(run_id) -> Path`,
  `Bench.attempts(run_id) -> set[str]`, `Bench.findings(run_id, attempt) -> list[dict]`; module helper
  `git(repo, *args) -> str`; constant `CHECKED`.

- [ ] **Step 1: Write the failing test**

Create `tests/acceptance/test_checker_loop.py` with exactly this content:

```python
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
    FIXER_MODE_ENV,
    FOURTEEN,
    MARK,
    MARKER,
    install_claude,
    seed_repository,
)
from unlit.bootstrap.app import App, build_app
from unlit.bootstrap.settings import Settings

CHECKED = (*FOURTEEN[:12], "check", "fix", "recheck", "verify", "mark_done")
"""The phases of a checked card whose first check finds something and whose first fix clears it."""


def git(repo: Path, *args: str) -> str:
    """The stripped stdout of `git -C <repo> <args>`; a non-zero exit raises `CalledProcessError`."""
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


@dataclass
class Bench:
    app: App
    repo: Path
    card: str

    def invoke(self, *args: str) -> tuple[int, dict]:
        result = CliRunner().invoke(self.app.cli, list(args), obj=self.app)
        return result.exit_code, json.loads(result.stdout)

    def run_card(self) -> tuple[int, dict]:
        return self.invoke(
            "run", "--card", self.card, "--branch-prefix", "t", "--base-branch", "main", "--isolation", "none",
            "--verify", "git rev-parse --verify HEAD", "--repo-dir", str(self.repo),
        )

    def phases(self, run_id: str) -> list[str]:
        events = self.invoke("events", run_id)[1]["data"]["events"]
        return list(dict.fromkeys(event["phase"] for event in events if event.get("phase")))

    def folder(self, run_id: str) -> Path:
        return self.app.settings.data_dir / "runs" / run_id / self.card

    def attempts(self, run_id: str) -> set[str]:
        return {entry.name for entry in self.folder(run_id).iterdir() if entry.is_dir()}

    def findings(self, run_id: str, attempt: str) -> list[dict]:
        return json.loads((self.folder(run_id) / attempt / "findings.json").read_text(encoding="utf-8"))


@pytest.fixture
def bench(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Callable[[int | None], Bench]:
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
    added = git(trial.repo, "log", branch, "--format=%H", "--", MARKER)
    assert added != "", envelope
    git(trial.repo, "merge-base", "--is-ancestor", added.splitlines()[-1], branch)
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `uv run pytest tests/acceptance/test_checker_loop.py -v`
Expected: a collection ERROR, `ModuleNotFoundError: No module named 'tests.acceptance.checker_stand_ins'`.

- [ ] **Step 3: Write the checker stand-in**

Create `tests/acceptance/fake_checker.py` with exactly this content. It is a standalone script: it never imports
anything of this repository, because it runs as `check.py` inside the test repository's worktree.

```python
"""A stand-in checker, run as `<python> check.py` with its working folder set to the worktree it checks.

It prints exactly one findings document on one line and exits: with no file `checked-ok` in its working folder, one
finding whose message is `the marker checked-ok is missing` and exit 1; with that file, no finding and exit 0. It
writes nothing to disk. Standard library only.
"""

import json
import sys
from pathlib import Path


def main() -> int:
    """Print the findings document for the working folder and answer the exit code: 1 with a finding, 0 without."""
    if Path("checked-ok").exists():
        sys.stdout.write(json.dumps({"findings": []}) + "\n")
        return 0
    finding = {"message": "the marker checked-ok is missing", "file": "check.py", "rule": "marker"}
    sys.stdout.write(json.dumps({"findings": [finding]}) + "\n")
    return 1


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 4: Write the fixer stand-in**

Create `tests/acceptance/fake_fixer.py` with exactly this content. It is installed as `<bin>/claude`, so
`Path(__file__)` is `<bin>/claude` and `with_name("fake_claude.py")` is the copy `install_claude` puts beside it. The
brief-reading lines reimplement what `tests/scenario/fake_claude.py` does (`PROMPT_SENTENCE`, `PHASE_HEADER`,
`RESULT_PATH_LEAD`); do not import that file.

```python
"""A stand-in for the `claude` executable that plays the fixer and hands every other phase on.

Installed as `<bin>/claude` beside a copy of the scripted stand-in, `<bin>/fake_claude.py`. It reads the brief named by
the `-p` sentence `Read <path> and follow the instructions in it exactly.`, its phase from the head `# phase: <phase>`
and its result path from the line after `write your result as valid JSON to exactly this path:`. For any phase but
`fix` it replaces itself with `<python> <bin>/fake_claude.py`, its arguments, working folder and environment unchanged.
For `fix` it acts on the variable `FAKE_FIXER_MODE`, which no brief carries: `mark` commits the file `checked-ok`,
`idle` changes nothing, `profile` commits one more newline at the end of `unlit.toml`; each writes its `FixResult` and
exits 0. Any other value, or none, writes nothing and exits 2. Standard library only.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

PROMPT_SENTENCE = re.compile(r"^Read (?P<path>.+?) and follow the instructions in it exactly\.")
"""The sentence the `-p` argument carries; its `path` group is the brief's path."""

PHASE_HEADER = re.compile(r"^# phase: (?P<phase>\S+)\n# role: (?P<role>\S+)$", re.M)
"""The brief's two-line head, naming the phase and the role."""

RESULT_PATH_LEAD = "write your result as valid JSON to exactly this path:"
"""The sentence that comes immediately before the result path in the brief's result contract."""


def brief_of(argv: list[str]) -> str:
    """The text of the brief the `-p` sentence of `argv` names; a `SystemExit` with code 2 when there is none."""
    if "-p" not in argv:
        raise SystemExit(f"fake fixer: no -p argument in {argv!r}")
    found = PROMPT_SENTENCE.match(argv[argv.index("-p") + 1])
    if found is None:
        raise SystemExit(f"fake fixer: the -p text is not the instruction sentence: {argv!r}")
    return Path(found.group("path")).read_text(encoding="utf-8")


def phase_of(text: str) -> str:
    """The phase the brief's head names; a `SystemExit` when it has no head."""
    found = PHASE_HEADER.search(text)
    if found is None:
        raise SystemExit("fake fixer: the brief carries no `# phase:`/`# role:` head")
    return found.group("phase")


def result_path_of(text: str) -> Path:
    """The first non-blank line after the result contract's lead sentence, as a path; a `SystemExit` when missing."""
    lead = text.find(RESULT_PATH_LEAD)
    if lead >= 0:
        for line in text[lead + len(RESULT_PATH_LEAD):].splitlines():
            if line.strip():
                return Path(line.strip())
    raise SystemExit("fake fixer: the brief names no result path")


def git(*args: str) -> None:
    """Run `git` with `args` in the working folder; a failure raises `CalledProcessError`."""
    subprocess.run(["git", *args], check=True, capture_output=True, text=True)


def fix(mode: str | None) -> dict[str, object] | None:
    """Do what `mode` says in the working folder and answer the `FixResult`, or `None` for an unknown mode."""
    if mode == "mark":
        Path("checked-ok").write_text("ok\n", encoding="utf-8")
        git("add", "checked-ok")
        git("commit", "-m", "fix: add the marker")
        return {"fixed": True, "summary": "added the marker"}
    if mode == "idle":
        return {"fixed": False, "summary": "changed nothing"}
    if mode == "profile":
        with Path("unlit.toml").open("a", encoding="utf-8") as handle:
            handle.write("\n")
        git("add", "unlit.toml")
        git("commit", "-m", "fix: touch the profile")
        return {"fixed": True, "summary": "touched the profile"}
    return None


def main(argv: list[str]) -> int:
    """Hand a phase other than `fix` to `fake_claude.py`; play `fix` by the mode. 0 once a result is written, else 2."""
    text = brief_of(argv)
    if phase_of(text) != "fix":
        script = Path(__file__).with_name("fake_claude.py")
        os.execv(sys.executable, [sys.executable, str(script), *argv])
    mode = os.environ.get("FAKE_FIXER_MODE")
    result = fix(mode)
    if result is None:
        sys.stderr.write(f"fake fixer: FAKE_FIXER_MODE is {mode!r}, not one of mark, idle, profile\n")
        return 2
    path = result_path_of(text)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

- [ ] **Step 5: Write the support module**

Create `tests/acceptance/checker_stand_ins.py` with exactly this content. The `#!` line is built in an f-string, so the
file holds no `#` comment. The command is quoted twice on purpose: `shlex.quote` keeps the interpreter path one argv
entry for the engine's split, and `json.dumps` makes the whole command a valid TOML basic string.

```python
"""The stand-ins of a run whose repository names a checker: the checker, the fixer, and the files that install them.

`install_claude` puts the fixer on a `bin` folder as `claude`, beside the scripted stand-in it hands every phase but
`fix` to; `seed_repository` commits the checker and a profile naming it. The fixer reads its mode from the variable
`FIXER_MODE_ENV`; the checker reports `FINDING` until the file `MARKER` exists in the worktree it checks.
"""

import json
import shlex
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
"""The folder of this module and of the two stand-in scripts."""

CHECKER = HERE / "fake_checker.py"
"""The checker stand-in, copied into a repository as `check.py`."""

FIXER = HERE / "fake_fixer.py"
"""The fixer stand-in, installed as the executable `claude`."""

FAKE_CLAUDE = HERE.parent / "scenario" / "fake_claude.py"
"""The scripted stand-in for `claude` the fixer hands every phase but `fix` to; read, never edited."""

FINDING = "the marker checked-ok is missing"
"""The message of the one finding the checker reports while the marker is missing."""

MARKER = "checked-ok"
"""The file whose presence in the worktree makes the checker report no finding."""

FIXER_MODE_ENV = "FAKE_FIXER_MODE"
"""The environment variable that says what the fixer does in the `fix` phase."""

MARK = "mark"
"""The fixer mode that commits `MARKER`."""

IDLE = "idle"
"""The fixer mode that changes nothing and says so."""

PROFILE = "profile"
"""The fixer mode that commits a change to `unlit.toml`, a protected path."""

FOURTEEN = (
    "worktree", "explore", "mark_in_progress", "plan_check", "spec", "validate_spec", "plan", "validate_plan",
    "mark_validated", "docs_commit", "implement", "review", "verify", "mark_done",
)
"""The phases of the `task` workflow with no checker, in order."""


def install_claude(bin_dir: Path) -> None:
    """Write the fixer as the executable `<bin_dir>/claude`, run by this interpreter, and a verbatim copy of the
    scripted stand-in as `<bin_dir>/fake_claude.py`. `bin_dir` must exist; existing files are replaced."""
    claude = bin_dir / "claude"
    claude.write_text(f"#!{sys.executable}\n" + FIXER.read_text(encoding="utf-8"), encoding="utf-8")
    claude.chmod(0o755)
    (bin_dir / "fake_claude.py").write_text(FAKE_CLAUDE.read_text(encoding="utf-8"), encoding="utf-8")


def seed_repository(repo: Path, *, max_fixes: int | None) -> None:
    """Write `check.py` (the checker) and `unlit.toml` into the git repository `repo` and commit both on its current
    branch. The profile is `version = 1` and, unless `max_fixes` is `None`, a `[check]` table whose one command runs
    `check.py` with this interpreter and whose `max_fixes` is `max_fixes`."""
    (repo / "check.py").write_text(CHECKER.read_text(encoding="utf-8"), encoding="utf-8")
    profile = "version = 1\n"
    if max_fixes is not None:
        command = f"{shlex.quote(sys.executable)} check.py"
        profile += f"\n[check]\ncommands = [{json.dumps(command)}]\nmax_fixes = {max_fixes}\n"
    (repo / "unlit.toml").write_text(profile, encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "check.py", "unlit.toml"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-m", "seed the checker"], check=True, capture_output=True)
```

- [ ] **Step 6: Run the test to verify it passes**

Run: `uv run pytest tests/acceptance/test_checker_loop.py -v`
Expected: `test_a_finding_is_fixed_in_one_loop_and_the_card_is_done PASSED` (a few seconds).

If it fails with `failed_phase == "check"`, the checker stand-in is broken (it must print one findings document on
every run); with `failed_phase == "fix"` and a "no result" detail, `FAKE_FIXER_MODE` was not set or the fixer could
not read the brief. Fix the stand-in, never the assertion.

- [ ] **Step 7: Run the linters on the new files**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations` (the enforcement section lists only the profile lines it lists
on `dev` today; no new `weak`, `strict:` or `no-comments` finding).

- [ ] **Step 8: Commit**

```bash
git add tests/acceptance/fake_checker.py tests/acceptance/fake_fixer.py tests/acceptance/checker_stand_ins.py tests/acceptance/test_checker_loop.py
git commit -m "tests: a card run fixes a checker's finding in one loop through the real wiring" -m "Plan-Hash: $PLAN_HASH"
```

---

### Task 2: A finding that stays, a fixer that edits the profile, and no checker

**Files:**
- Modify: `tests/acceptance/test_checker_loop.py` (the import block, one new constant after `CHECKED`, three tests
  appended at the end)

**Interfaces:**
- Consumes: from Task 1, `bench`, `Bench` (`run_card`, `phases`, `folder`, `attempts`, `findings`), `CHECKED`, and from
  `tests.acceptance.checker_stand_ins` the names `FINDING`, `FIXER_MODE_ENV`, `FOURTEEN`, `IDLE`, `MARK`, `MARKER`,
  `PROFILE`, `install_claude`, `seed_repository`.
- Produces: nothing new for later tasks.

The behaviour these tests pin was delivered by earlier cards (06.2.x, 06.3.1-06.3.3), so written against the real
engine they pass at once; step 3 shows each can fail by breaking its input on purpose.

- [ ] **Step 1: Write the three tests**

In `tests/acceptance/test_checker_loop.py`, replace the import block

```python
from tests.acceptance.checker_stand_ins import (
    FIXER_MODE_ENV,
    FOURTEEN,
    MARK,
    MARKER,
    install_claude,
    seed_repository,
)
```

with

```python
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
```

Right after the docstring of `CHECKED` (the line `"""The phases of a checked card whose first check finds something
and whose first fix clears it."""`), add a blank line and:

```python
PROTECTED_DETAIL = (
    "the fixer changed protected path(s): unlit.toml. Nothing it did is accepted; put those paths back as they were,"
    " then resume."
)
"""The escalation detail of a fix that changed the profile."""
```

Append, after `test_a_finding_is_fixed_in_one_loop_and_the_card_is_done`, two blank lines and:

```python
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
```

- [ ] **Step 2: Run the tests to verify they pass**

Run: `uv run pytest tests/acceptance/test_checker_loop.py -v`
Expected: 4 passed.

If one is red because the engine is wrong (not a stand-in), follow spec section 8: keep the test as written, write a
failing test in the tier `uv run xarch where <the file under unlit/>` names, fix the code under `unlit/`, and say in the
report which defect, which test pins it, and that "no file under `unlit/`" was set aside for it.

- [ ] **Step 3: Prove the tests can fail (then undo)**

Temporarily change `trial = bench(2)` to `trial = bench(1)` in
`test_a_finding_that_stays_escalates_with_the_finding_in_the_envelope` only, and run:

Run: `uv run pytest tests/acceptance/test_checker_loop.py -k stays -v`
Expected: FAIL on the `detail.endswith(... 'recheck.2' ...)` assertion (with one fix allowed the detail names
`recheck.1/findings.json`; there is no `fix.2` or `recheck.2`).

Then temporarily change `monkeypatch.setenv(FIXER_MODE_ENV, PROFILE)` to `monkeypatch.setenv(FIXER_MODE_ENV, IDLE)` in
`test_a_fixer_that_edits_the_profile_escalates_at_fix`, and run:

Run: `uv run pytest tests/acceptance/test_checker_loop.py -k profile -v`
Expected: FAIL (`failed_phase` is `recheck`, not `fix`).

Undo both edits, then confirm `git diff tests/acceptance/test_checker_loop.py` shows neither `bench(1)` nor the
swapped mode, and rerun `uv run pytest tests/acceptance/test_checker_loop.py -v`: 4 passed.

- [ ] **Step 4: Run every gate**

Run: `uv run pytest -q`
Expected: all pass (about 13,600 tests, a little over two minutes), no skip or xfail added.

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: `OK: no violations`.

Run: `git status --short tests/scenario tests/acceptance/test_card_recovery.py unlit`
Expected: no output (nothing under `tests/scenario/`, `test_card_recovery.py` or `unlit/` changed).

- [ ] **Step 5: Commit**

```bash
git add tests/acceptance/test_checker_loop.py
git commit -m "tests: a checked card run escalates a finding that stays and a fix that edits the profile; no checker, fourteen phases" -m "Plan-Hash: $PLAN_HASH"
```

---

## Self-review against the spec

- Section 4.1 (checker): Task 1 step 3; stdout one line, exits 1/0, writes nothing, `FINDING` exported (step 5).
- Section 4.2 (fixer): Task 1 step 4; `-p` sentence, phase head and result path read as `fake_claude.py` reads them;
  `os.execv` into `<bin>/fake_claude.py` for every phase but `fix`; modes `mark`/`idle`/`profile`, exit 2 otherwise;
  result parent created; exit 0 after writing.
- Section 4.3 (support): Task 1 step 5; `install_claude`, `seed_repository(repo, *, max_fixes)`, every named constant
  and `FOURTEEN` in order.
- Section 5.1 (fixture): Task 1 step 1; the factory form (`bench(max_fixes)`), `PATH` and mode via `monkeypatch`, the
  base commit then the seed, `chdir`, `build_app`, `init`, milestone/story/card, `run --card` with the exact flags,
  phases de-duplicated in first-appearance order, attempt folders under `data_dir/runs/<run_id>/<card_id>/`.
- Section 5.2 (four tests): Task 1 (mark), Task 2 (idle, profile, no checker); every envelope assertion passes the
  envelope as its message.
- Section 6 (error paths): stated in Task 1 step 6 and the Review Focus; no test relies on them.
- Sections 7-9: Global Constraints and Task 2 step 4.

<!-- task-pipeline: validated -->
