# 06.3.5 acceptance: the integrated branch's check through the real wiring

Card `4795adfc-0b61-452b-bcc2-b7f7567b5434`, story S3 (`49f241f5`). Test-only.

Parent spec: `git show m06-spec:docs/superpowers/specs/2026-12-08-phase-06-checker-loop-design.md` ("the M06 spec").
Parent plan: `git show m06-spec:docs/superpowers/plans/2026-12-08-phase-06-checker-loop.md`, part "06.3.3 acceptance:
the loop through the real wiring" (plan lines 267-289). The plan numbers this part 06.3.3; the board numbers the card
06.3.5. The test this card adds is the last of the five that part names (plan lines 284-288).

## 1. What this card proves

A milestone run, driven through `bootstrap/` (`build_app` and the `unlit` CLI), over a repository whose `unlit.toml`
names a checker, checks the integrated branch after the last tip is merged and before the final verification; when the
check finds something that no single story has, the `repair` workflow fixes it, and the run ends `done`.

Inherited constraints, each cited:

- After the last tip is merged and **before** the final verification, the integrated worktree is checked (M06 spec,
  section 8, lines 289-292).
- `clean` records nothing (section 8, line 296). `findings` records the story `integrate` as `started` if it was not,
  records the subtask `check` (card id `check`, the integration branch, the base branch, the worktree), and walks
  `repair` with the report, never resumed; a walk that ends `done` goes on to the final verification, unchanged
  (section 8, lines 299-304).
- "So the suite runs after the loop here too." (section 8, line 306).
- A checked run adds, after Integrate, a subtask `check` under the story `integrate`; the envelope, exit codes, event
  line and its ten kinds are untouched (section 9, lines 328-329).
- The acceptance row: "a milestone run fixes a finding that only the integrated branch has" (section 10, line 354).
- No scenario test and no recording (section 10, line 356); nothing under `tests/scenario/` is edited (section 9,
  line 330).
- A run with no checker behaves exactly as today (section 9, lines 325-327); this card keeps the existing four tests
  of `tests/acceptance/test_checker_loop.py` green, including `test_a_repository_with_no_checker_runs_the_fourteen_phases`.

## 2. Observable behavior the test pins

The scene:

- One repository, seeded as the existing `bench` fixture seeds it (`main`, `.gitignore` holding `.claude/`, a git
  identity, the stand-in `claude` on `PATH`, fixer mode `mark`), with an `unlit.toml` whose `[check]` table has one
  command and `max_fixes = 2`.
- The checker command names two files, `story-a.txt` and `story-b.txt`. The checker reports exactly one finding and
  exits 1 **only while both files exist in its working folder and `checked-ok` does not**; otherwise it prints
  `{"findings": []}` and exits 0.
- A milestone with two stories, A and B, independent of each other, one card each.
- The implement phase of A's card writes `story-a.txt`; that of B's card writes `story-b.txt`. Both also write the
  same `IMPLEMENTATION.md` content, so the two tips merge without a conflict. This is not the stand-in's default: on
  its own `fake_claude.py` writes `IMPLEMENTATION.md` naming the card's own plan path, so the tips would conflict
  (add/add). Each branch's edits entry must therefore override `IMPLEMENTATION.md` (see section 4).
- The suite (`--verify`) is the one command `test ! -e story-a.txt -o ! -e story-b.txt -o -e checked-ok`. It passes in
  each card's worktree (only one story file there) and in the integrated worktree only once the marker is present. A
  final verification run before the fix would fail the run; so a `done` run proves the fix came first.

Run: `run --milestone <id> --branch-prefix t --base-branch main --isolation none --verify <suite> --repo-dir <repo>`.

Expected, all through the CLI's parsed envelopes:

1. The run command exits 0 and its `data.done` is `true`.
2. `data.integrated.resolved` is `[]` (no resolve walk; the only subtask under `integrate` is `check`).
3. `status <run_id> --repo-dir <repo>`: the story whose `card_id` is `integrate` holds exactly one subtask, card id
   `check`, whose phase names are `["fix", "recheck"]` (in that order, as the `repair` workflow names them).
4. Each of the two cards' subtasks walked `check` and walked neither `fix` nor `recheck` (each story's own check was
   clean).
5. `t-integrate` holds `checked-ok`, `story-a.txt` and `story-b.txt` (`git cat-file -e t-integrate:<path>` succeeds for
   each).

The phase list matches the code: `DeclaredWorkflowsService.repair(max_fixes)` in
`unlit/modules/workflow/application/services/declared_workflows_service.py` (line 172) declares exactly `fix` then
`recheck`.

## 3. Error paths

None is exercised by this card. The `broken` checker and the walk that does not end `done` after Integrate are
pinned in the `runs` integration tier by card 06.3.2 (M06 spec, section 10, the `tests/modules/runs/` row). If the test
turns red for a reason inside `unlit/`, the defect is fixed with a test of its own in the tier that owns the code and
named in the report (card description).

## 4. The stand-ins: what changes and what must not

All under `tests/acceptance/`; `uv run xarch where` places them in the acceptance tier.

- `fake_checker.py`: takes optional file names as arguments. With none, its behavior is today's exactly (a finding
  while `checked-ok` is missing). With names, it reports the same finding only while every named file exists and
  `checked-ok` does not. Its output document, message `the marker checked-ok is missing`, and exit codes are unchanged.
  Standard library only; docstring updated to state both contracts.
- `checker_stand_ins.py`: `seed_repository` gains a keyword argument, defaulting to no names, whose names are appended
  (shell-quoted) to the checker command. Its docstring and the module docstring state the new contract. `FINDING` and
  `MARKER` keep their values.
- `fake_fixer.py`: unchanged. Mode `mark` commits `checked-ok` in its working folder, which in the `repair` walk is the
  integrated worktree.
- `test_checker_loop.py`: the `Bench` and its fixture grow only as far as this test needs (a milestone id, a second
  story and card, a milestone run, the dry-run branches). The four existing tests keep their names, bodies and
  assertions. The module docstring states that a milestone run's integrated branch is checked too.
- Each story's file is given through `fake_claude.py`'s existing hook: a JSON file `<repo>/.git/fake-claude-implement-edits`
  mapping a subtask's branch to `{path: content}`. Each entry holds two paths: the story's own file, and
  `IMPLEMENTATION.md` with one constant content shared by both entries (the edits are written after the stand-in's own
  `IMPLEMENTATION.md`, so they replace it). The branches come from `run --milestone ... --dry-run`
  (`data.levels[].stories[].subtasks[]`, keys `id` and `branch`), as `tests/scenario/test_bootstrap_milestone_run.py`
  lines 71-87 do. That technique is copied; nothing is imported from `tests/scenario/` (acceptance code imports only
  from `tests/acceptance/`, `unlit/` and third parties), and the file name is written as a constant in
  `tests/acceptance/`.

## 5. Tests

| Test | Tier | Why this tier |
|---|---|---|
| `tests/acceptance/test_checker_loop.py::test_a_finding_of_the_integrated_branch_is_fixed_before_the_final_verification` (new) | acceptance | The claim is about the real wiring: `bootstrap/` builds the app, `unlit run --milestone` reads the profile, the engine passes `config.check` to Integrate, `WorkflowControllerSteps.check` and `WorkflowSubtaskWalker.walk_repair` run real processes. Only the acceptance tier builds the app with `bootstrap/` and asserts on parsed output and exit codes (M06 spec, section 10, acceptance row). |
| The four existing tests of `tests/acceptance/test_checker_loop.py` | acceptance | Re-run unchanged; they prove the stand-ins' default behavior did not move. |

No unit or integration test is added unless a defect is found (section 3). No test asserts on the wall clock, none is
skipped or marked xfail, none reaches a private name, and no `#` comment is written.

Keep the run small: two stories, one card each, one suite command.

## 6. Out of scope

- Any file under `unlit/` (unless a defect is found, section 3).
- Anything under `tests/scenario/` (read and copied at run time only).
- The README and `docs/project/engine-deviations.md` (card "06.3.4 docs" in the plan, the board's docs card).
- A scenario recording or replay expectation.
- The `broken` and not-`done` outcomes after Integrate (card 06.3.2, `runs` integration tier).
- A conflict at Integrate combined with a check (the resolve walk); the test avoids it on purpose.
- This repository's `unlit.toml` `[check]` table, `xarch`, a `--check` flag, and everything else listed in M06 spec
  sections 12 and 13.

## 7. Hand-off to the planner

One task: extend the two stand-ins with defaulted arguments, extend the bench, write the test, run it, then run the
three gates (`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`). The test is new behavior of the
system already built by earlier cards, so it is expected to pass once written; if it fails, the failure is read before
anything changes (section 3). Review focus for the planner to carry: the add/add conflict on `IMPLEMENTATION.md` (both
edits must carry identical content), the per-card suite that must pass with one story file, the stand-in checker's
no-argument default (the four existing tests rely on it), and `--isolation none` (the default `auto` is not wanted
here).

---

# 06.3.5 Acceptance: the Integrated Branch's Check Through the Real Wiring — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add one acceptance test proving that a milestone run over a repository whose `unlit.toml` names a checker checks the integrated branch after the last merge, fixes a finding only that branch has through the `repair` workflow, and ends `done` after the final verification.

**Architecture:** Test-only. The stand-in checker learns optional file-name arguments (a finding only while every named file exists and `checked-ok` does not); `seed_repository` passes them; the `Bench` of `tests/acceptance/test_checker_loop.py` grows a milestone id, a second story/card, a dry-run branch map, a milestone run and a status reader. The scripted `claude` stand-in's existing implement-edits hook writes one file per story and a shared `IMPLEMENTATION.md`.

**Tech Stack:** Python 3, pytest, `typer.testing.CliRunner`, git, `uv`.

**Spec:** `docs/superpowers/specs/06-3-5-acceptance-the-4795adfc.md` (prepended above).

## Global Constraints

- Gates, all green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` excepted).
- Docstrings state the contract only (what a caller can rely on), not history or implementation.
- `tests/scenario/` is frozen: never edit anything under it; acceptance code imports nothing from it.
- No test asserts on the wall clock; none is skipped or xfail; none reaches a private name.
- Never loosen the profile, a guard, a gate or an existing test. The four existing tests of `tests/acceptance/test_checker_loop.py` keep their names, bodies and assertions.
- No file under `unlit/` changes unless a defect is found; then the defect is fixed with a test in the tier that owns the code and named in the report.
- Run shape: `run --milestone <id> --branch-prefix t --base-branch main --isolation none --verify <suite> --repo-dir <repo>`.
- Checker profile: one command, `max_fixes = 2`. Fixer mode `mark`.

## Review Focus

1. `IMPLEMENTATION.md` add/add conflict: both implement-edits entries must carry byte-identical `IMPLEMENTATION.md` content, or Integrate walks a resolver and `integrated.resolved` is not `[]` — pinned by the `resolved == []` assertion in Task 1.
2. The per-card suite runs in each card's worktree with only one story file: the suite must pass there (`test ! -e a -o ! -e b -o -e checked-ok`), else a card escalates at `verify` — pinned by `done == True` and by each card walking `check` with no `fix`/`recheck`.
3. The checker with no file arguments must behave exactly as before (finding while `checked-ok` is missing): the four existing tests rely on it and are re-run unchanged in Task 1 Step 5.
4. `--isolation none` must be passed to the real run (the default `auto` is not wanted): `Bench.run_milestone` hard-codes it.
5. A final verification that ran before the fix would fail the run: the suite fails in the integrated worktree until `checked-ok` exists, so `done == True` together with `t-integrate:checked-ok` proves the order.

---

### Task 1: A milestone run fixes a finding only the integrated branch has

**Files:**
- Modify: `tests/acceptance/fake_checker.py` (whole file, 26 lines)
- Modify: `tests/acceptance/checker_stand_ins.py:1-6` (module docstring), `:27-31` (new constants after `MARKER`), `:62-75` (`seed_repository`)
- Modify: `tests/acceptance/test_checker_loop.py` (module docstring, imports, constants, `Bench`, `bench` fixture, new test at the end)

**Interfaces:**
- Consumes: `tests/scenario/fake_claude.py`'s implement-edits hook (read at run time only): a JSON object at `<repo>/.git/fake-claude-implement-edits` mapping a subtask branch to `{relative path: content}`, written after the stand-in's own `IMPLEMENTATION.md`.
- Consumes: CLI envelopes: `run --milestone ... --dry-run` → `data.levels[].stories[].subtasks[]` with keys `id`, `branch`; `run --milestone ...` → `data.done`, `data.integrated.resolved`, `data.run_id`; `status <run_id> --repo-dir <repo>` → `data.stories[]` with `card_id` and `subtasks[]` with `card_id` and `phases[]` with `name`.
- Produces: `fake_checker.main(names: list[str]) -> int`; `seed_repository(repo: Path, *, max_fixes: int | None, files: tuple[str, ...] = ()) -> None`; constants `IMPLEMENT_EDITS = "fake-claude-implement-edits"`, `IMPLEMENTATION = "IMPLEMENTATION.md"` in `checker_stand_ins.py`; `BuildBench` protocol, `Bench.milestone`, `Bench.add_card`, `Bench.branches`, `Bench.run_milestone`, `Bench.walked` in `test_checker_loop.py`.

- [ ] **Step 1: Write the failing test (and the bench it needs)**

In `tests/acceptance/test_checker_loop.py`:

Replace the module docstring (lines 1-2) with:

```python
"""A card run over a repository whose `unlit.toml` names a checker walks `check`, `fix` and `recheck` through the
real wiring; with no `[check]` table it walks the fourteen phases. A milestone run over such a repository checks the
integrated branch after the last merge and, on a finding, walks the `repair` workflow before the final verification."""
```

Replace the imports block (lines 4-28) with:

```python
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
    FINDING,
    FIXER_MODE_ENV,
    FOURTEEN,
    IDLE,
    IMPLEMENT_EDITS,
    IMPLEMENTATION,
    MARK,
    MARKER,
    PROFILE,
    install_claude,
    seed_repository,
)
from unlit.bootstrap.app import App, build_app
from unlit.bootstrap.settings import Settings
```

After the `PROTECTED_DETAIL` constant and its docstring, add:

```python
STORY_FILES = ("story-a.txt", "story-b.txt")
"""The file each of the two stories writes; the checker reports its finding only while both exist."""

SHARED_IMPLEMENTATION = "# implementation of both stories\n"
"""The `IMPLEMENTATION.md` both stories write, identical so that their tips merge without a conflict."""

MILESTONE_SUITE = f"test ! -e {STORY_FILES[0]} -o ! -e {STORY_FILES[1]} -o -e {MARKER}"
"""The milestone run's one suite command: it passes with at most one story file present, or with the marker."""
```

Replace the whole `Bench` dataclass with:

```python
@dataclass
class Bench:
    """An app built by `bootstrap/` over one seeded repository holding one milestone, one story and one card."""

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

    def __call__(self, max_fixes: int | None, files: tuple[str, ...] = ()) -> Bench:
        """A `Bench` whose repository is seeded by `seed_repository` with `max_fixes` and `files`."""
        ...
```

Replace the whole `bench` fixture with:

```python
@pytest.fixture
def bench(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> BuildBench:
    """A factory of one `Bench` per test, seeded by `seed_repository` with the given `max_fixes` and checker `files`."""
    def build(max_fixes: int | None, files: tuple[str, ...] = ()) -> Bench:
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
        seed_repository(repo, max_fixes=max_fixes, files=files)
        monkeypatch.chdir(repo)
        app = build_app(Settings.from_env({"XDG_DATA_HOME": str(tmp_path / "data")}))
        assert CliRunner().invoke(app.cli, ["init"], obj=app).exit_code == 0
        bench = Bench(app, repo, "")
        bench.milestone = bench.invoke("add", "--title", "Milestone")[1]["data"]["id"]
        story = bench.invoke("add", "--title", "Story", "--parent", bench.milestone)[1]["data"]["id"]
        bench.card = bench.invoke("add", "--title", "Card", "--parent", story)[1]["data"]["id"]
        return bench
    return build
```

Leave the four existing tests exactly as they are (their `Callable[[int | None], Bench]` annotations stay; `BuildBench` is callable that way). Append at the end of the file:

```python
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
```

- [ ] **Step 2: Run the new test to verify it fails**

Run: `timeout 600 uv run pytest -q tests/acceptance/test_checker_loop.py::test_a_finding_of_the_integrated_branch_is_fixed_before_the_final_verification`
Expected: FAIL at collection/import with `ImportError: cannot import name 'IMPLEMENT_EDITS' from 'tests.acceptance.checker_stand_ins'` (the stand-ins do not take file names yet).

- [ ] **Step 3: Give the checker its file names**

Replace the whole of `tests/acceptance/fake_checker.py` with:

```python
"""A stand-in checker, run as `<python> check.py [name ...]` with its working folder set to the worktree it checks.

It prints exactly one findings document on one line and exits. It reports one finding, whose message is
`the marker checked-ok is missing`, and exits 1 while the file `checked-ok` is missing from its working folder and
every file the arguments name exists there; with no arguments that is whenever `checked-ok` is missing. Otherwise it
reports no finding and exits 0. It writes nothing to disk. Standard library only.
"""

import json
import sys
from pathlib import Path


def main(names: list[str]) -> int:
    """Print the findings document for the working folder and the file `names`, and answer the exit code: 1 with a
    finding, 0 without."""
    if Path("checked-ok").exists() or not all(Path(name).exists() for name in names):
        sys.stdout.write(json.dumps({"findings": []}) + "\n")
        return 0
    finding = {"message": "the marker checked-ok is missing", "file": "check.py", "rule": "marker"}
    sys.stdout.write(json.dumps({"findings": [finding]}) + "\n")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

- [ ] **Step 4: Let `seed_repository` name the files, and add the implement-edits constants**

In `tests/acceptance/checker_stand_ins.py`, replace the module docstring (lines 1-5) with:

```python
"""The stand-ins of a run whose repository names a checker: the checker, the fixer, and the files that install them.

`install_claude` puts the fixer on a `bin` folder as `claude`, beside the scripted stand-in it hands every phase but
`fix` to; `seed_repository` commits the checker and a profile naming it, with the file names the checker needs. The
fixer reads its mode from the variable `FIXER_MODE_ENV`; the checker reports `FINDING` until the file `MARKER` exists
in the worktree it checks, and, when given file names, only while every one of them exists there. A test gives a
card's implement phase extra files through the JSON object `<repo>/.git/<IMPLEMENT_EDITS>`, keyed by branch.
"""
```

After the `MARKER` constant and its docstring, add:

```python
IMPLEMENT_EDITS = "fake-claude-implement-edits"
"""The file, in the repository's git folder, whose JSON object maps a branch to the `{path: content}` the scripted
stand-in writes in that branch's implement phase, after and over its own `IMPLEMENTATION`."""

IMPLEMENTATION = "IMPLEMENTATION.md"
"""The file the scripted stand-in writes in every implement phase, naming the card's own plan."""
```

Replace `seed_repository` with:

```python
def seed_repository(repo: Path, *, max_fixes: int | None, files: tuple[str, ...] = ()) -> None:
    """Write `check.py` (the checker) and `unlit.toml` into the git repository `repo` and commit both on its current
    branch. The profile is `version = 1` and, unless `max_fixes` is `None`, a `[check]` table whose one command runs
    `check.py` with this interpreter, followed by each of `files` shell-quoted, and whose `max_fixes` is
    `max_fixes`."""
    (repo / "check.py").write_text(CHECKER.read_text(encoding="utf-8"), encoding="utf-8")
    profile = "version = 1\n"
    if max_fixes is not None:
        command = " ".join([shlex.quote(sys.executable), "check.py", *(shlex.quote(name) for name in files)])
        profile += f"\n[check]\ncommands = [{json.dumps(command)}]\nmax_fixes = {max_fixes}\n"
    (repo / "unlit.toml").write_text(profile, encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "check.py", "unlit.toml"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-m", "seed the checker"], check=True, capture_output=True)
```

With `files` empty the command string is exactly `"<quoted python> check.py"`, as before.

- [ ] **Step 5: Run the whole checker-loop module**

Run: `timeout 900 uv run pytest -q tests/acceptance/test_checker_loop.py`
Expected: `5 passed`. The four existing tests prove the no-argument default did not move; the new one proves the integrated branch's check.

If the new test fails, read the failure before changing anything (spec section 3): print `envelope` (the assertion messages already carry it), and the run's `status`/`events`. A defect inside `unlit/` is fixed with its own test in the tier that owns the code and named in the report; the stand-ins and this test are not bent to hide it.

- [ ] **Step 6: Run the three gates**

Run: `timeout 1800 uv run pytest -q`
Expected: all pass (no failures, no errors).

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: exit 0, no violations (in particular `no-comments`, and the new files placed in the acceptance tier by `uv run xarch where tests/acceptance/test_checker_loop.py`).

- [ ] **Step 7: Commit**

```bash
git add tests/acceptance/fake_checker.py tests/acceptance/checker_stand_ins.py tests/acceptance/test_checker_loop.py
git commit -m "tests: a milestone run fixes a finding only the integrated branch has, before the final verification"
```

When this runs inside an `unlit` implement phase, end the message with the `Plan-Hash: <plan_hash>` trailer the implement brief gives (a blank line before it), as every commit on a card branch must carry.
<!-- task-pipeline: validated -->
