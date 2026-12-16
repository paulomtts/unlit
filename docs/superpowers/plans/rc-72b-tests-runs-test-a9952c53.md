# RC.72b tests(runs): test_run.py (the rest) runs the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** every test of `tests/modules/runs/application/test_run.py` from `test_a_base_exception_propagates_from_run` to the
end runs the real code over `wired(...)`, all 119 ids of the file kept, and what that leaves with no user is deleted.

**Architecture:** the tests reuse what RC.72a made (`a_board`, `one_open_milestone`, `held_by`, `asked`, the table `RUN`) and
call `Wired.runs.run(...)`, the controller `bootstrap/` builds. An assertion on a fake's journal becomes one on the run the
store recorded, on a snapshot of everything a run could leave behind, or on what an edge fake recorded. `helpers.py`, the
rig builders only it used and three fakes of `unlit`'s own code then have no user and go.

**Tech Stack:** Python 3.13, pytest, `uv`, real `git`, SQLite in the sandbox, `xarch`.

**Spec:** this flow has no spec file. The card (`a9952c53`, summarized below) is the spec. It binds the milestone's spec and
plan, which are not in this tree: `git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` and
`git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md`.

Every code block below was run in this worktree before the plan was written: the file's 119 tests pass; with the assertions
negated all 75 rows of the second half fail; with the whole change in place `uv run pytest -q` answered 16028 passed in
315 s, and `ruff` and `xarch check --strict` were green.

---

## The card (the spec of this plan)

Card RC.72b, subtask of story "SG Runs onto real code", milestone M09 Real-code tests. Plan: Story G, Task 72, the second card
of its split.

**Deliverable:** every test function from `test_a_base_exception_propagates_from_run` to the end of the file runs the real
code over `wired(...)`, with its ids kept or named under `Dropped:`. A fake or helper with no user left is deleted with its
port test and its `LEGACY_RUNS` entry, as is any old builder whose last user this card moves. Green on its own.

**Story G rules for each batch:**
- An assertion on a fake's calls or journal becomes an assertion on what the store recorded, what the board holds, what the
  repository holds, or what an edge recorded (`agent.launches`, `fakes.detacher.spawns`, `fakes.commands.calls`).
- A scripted exception of a fake of own code becomes the condition that makes the real code raise it; where no edge reaches
  it, the case is `fake-only`.
- A test over 1 s is reported with where the time goes; a file whose tests average over 150 ms is reported too.

**The migration recipe:** (1) record the ids; (2) read the file; (3) swap the wiring to `wired`, paths under `SANDBOX`;
(4) see each test fail for the right reason; (5) move the assertions off own-code fakes; (6) inject failures at the edge or
as a real condition, else drop the case by name; (7) delete what nothing names; (8) check times, ids and
`tests/architecture`; (9) gates and commit.

**Out of scope:** the other Story G batches (`test_milestone_run_service.py` and `test_milestone_engine_service.py` stay on
the rig); other modules' tests; `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py`, `tests/fakes/fake_board_port.py`;
`tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`; any change of `unlit/`.

## Global Constraints

- Tests run real code and fake only the edges (`FakeClock`, `FakeIdSource`, `FakeSleeper`, `FakePolls`, `FakeGitPort`,
  `FakeCommandRunner`, `FakeProcessLauncher`, `FakeProbeRunner`, `FakeDetacher`, `FakeProcesses`, `Mock(spec=Reexec)`);
  disk and SQLite are real, in the sandbox. No fake of `unlit`'s own code is added.
- A test keeps its path, function name and row ids; an id that goes is in the commit body as `Dropped: <id>: ...`.
- No `#` comments in `tests/` (tool directives stay). Docstrings state the contract only.
- `tests/scenario/`, `tests/soak/`, `architecture/unlit/unlit.yaml`, `tests/architecture/test_rules.py` are not edited; no
  guard, gate or existing test is loosened; `guards.dead-code.known` is not extended.
- A row of `docs/project/engine-test-map/` that names a removed test is updated in this card.
- No test reads or asserts on the wall clock.
- The repository is public: no private name or personal path in code, tests or docs.
- Where the card and the code disagree, the code wins (said in the commit message).
- A card starts no run, never calls `unlit run` or `unlit resume` against the real board, and pushes nothing.
- Gates, all green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Never `pkill`, `killall` or `kill` by pattern; stop a stuck test with `timeout`.

## Review Focus

1. A detach the system refuses: the run's lease and its claim on the card are free again, so the next run is not blocked.
   Pinned by `test_a_refused_detach_propagates_from_run`, which takes both again.
2. A dry run beside a live run of the same milestone: it is previewed, and nothing is written. Pinned by
   `test_a_dry_run_of_a_claimed_milestone_is_previewed`.
3. A second detached board run in the same second: refused, the first one's log left as it was. Pinned by
   `test_an_existing_board_log_is_a_refused_run_naming_its_class`.
4. A run killed while it verifies: the exception leaves the controller as it is, not turned into a report. Pinned by
   `test_a_base_exception_propagates_from_run`.
5. A setting that reaches the record of a run that then ended badly, so the test passes for the wrong reason: each such test
   also pins the recorded status, `done` in the foreground and `started` when detached. Pinned by the six
   `test_the_*_reaches_*` and `test_the_task_edits_reach_*` tests.

## What the old givens and assertions become

| Old (rig) | New (real) |
|---|---|
| `rig.driver.drives[A1] = killed` | the command runner raises `killed` when the walk runs the suite `true` |
| `rig.driver.drives[S1] = SubtaskDrive("escalated", "review", ...)` | the agent's `review` answers `{"ok": False}` |
| `rig.detacher.taken.add(stem)` | a log file already at the board's path |
| `rig.detacher.refusals["detach"]` | `w.fakes.detacher.refusal`, a `BlockingIOError`, which the real adapter makes a `DetachRefusedError` with the same kind and message |
| `RIGGED_REFUSALS` | the rows of `RUN` with the same ids |
| no `open_run_log`, `open_board_log` or `detach` in the journal | no file under the runs and boards folders, no spawn |
| no `hold`, `record_run` or `refresh_repository` in the journal | `left_behind` the same before and after, and no git lock file, which a refresh makes |
| `rig.journal`, `outbox.calls`, `board.writes` empty, `clock.reads == 0` | `left_behind` the same before and after, no new clock read |
| `("release_handed_off", ...)` last in the journal | the lease and the claim can be held again |
| `rig.runs()[0].config` | the config of the run the store recorded, read by its id |

`left_behind` was checked to be live: a detached and a foreground milestone run between them change every part of it, make
the git lock file and read the clock.

## File structure

- Modify: `tests/modules/runs/application/test_run.py` (the old half goes; the second half runs over `wired`)
- Delete: `tests/modules/runs/application/helpers.py` (its one user was this file)
- Modify: `tests/modules/runs/application/services/story_rig.py` (the builders only `helpers.py` used go)
- Modify: `tests/modules/runs/application/services/board_seeds.py` (the four seeds only this file used go)
- Delete: `tests/fakes/fake_run_detacher.py`, `tests/fakes/fake_run_settings.py`, `tests/fakes/fake_isolation_probe.py`, and
  `test_run_detacher.py`, `test_run_settings.py`, `test_isolation_probe.py` of `tests/modules/runs/application/ports/`
- Modify: `tests/architecture/test_fakes_are_edges.py` (three `LEGACY_RUNS` entries go)
- Modify: `docs/project/engine-test-map/test_orchestrate.md`, `test_cli.md`, `README.md` (seven rows of the deleted port
  tests, two findings, three counts)

`wired.py` needs nothing new. The other seven runs fakes keep a user (`story_rig.py`) until Tasks 73 to 76.

---

### Task 1: The second half of `test_run.py` runs the real code

**Files:**
- Modify: `tests/modules/runs/application/test_run.py`

**Interfaces:**
- Consumes, already in the file: `a_board(*seeds, now=NOW) -> Wired`, `one_open_milestone() -> Wired`,
  `held_by(run_id, *claims) -> Callable[[], Wired]`, `asked(target, **changes) -> StartRun`, the targets `CARD`, `STORY`,
  `WHOLE`, the run ids `CARD_RUN`, `STORY_RUN`, `WHOLE_RUN`, `RUN_901`, the previews `MILESTONE_PLAN`, `STORY_PLAN`, the table
  `RUN`, `GIT_LOCK`. From `tests/modules/runs/application/wired.py`: `Wired.run(run_id) -> Run | None`, `.statuses()`,
  `.posts()`, `.agent`, `.fakes`, `.app`, and `git(repository, *args) -> str`. From `tests/fakes/`:
  `a_result(stdout="", returncode=0) -> CommandResult`, `Answers(fields)`.
- Produces: no user of `helpers.py`, of `seed_board_milestone`, `seed_misshapen_story`, `seed_misshapen_board_milestone` and
  `shape_problem` of `board_seeds.py`, for Task 2 to delete.

- [ ] **Step 1: Record the ids**

```bash
mkdir -p /tmp/rc72b-tmp && export TMPDIR=/tmp/rc72b-tmp
uv run pytest --collect-only -q tests/modules/runs/application/test_run.py | grep :: > /tmp/rc72b-before.txt
wc -l < /tmp/rc72b-before.txt
```

Expected: `119`. (`/tmp` is in RAM; on a disk the file is several times slower.)

- [ ] **Step 2: Replace the top of the file**

Keep the module docstring. Replace everything from `import asyncio` down to, not including, `def card(n: int) -> str:` with
this block and two empty lines. It takes away every import, builder, constant and table over `Rig`, `RIGGED_REFUSALS`
included.

```python
import asyncio
import dataclasses
import os
import sqlite3
from collections.abc import Callable, Sequence
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from tests.fakes.edges import DATA, HERE, REPO, SANDBOX
from tests.fakes.fake_command_runner import a_result
from tests.fakes.scripted_agent import Answers
from tests.modules.runs.application.services.board_seeds import MILESTONE_TITLE, PREFIX, shape_refusal
from tests.modules.runs.application.wired import (
    SPREAD_UUIDS,
    TASK_PHASES,
    CardSeed,
    Wired,
    blocked_into_a_cycle,
    git,
    wired,
)
from tests.modules.runs.graph_works import Killed
from unlit.kernel.logic.project_digest import project_digest
from unlit.modules.runs.application.logic.board_prefix_of import board_prefix_of
from unlit.modules.runs.application.logic.board_stem import board_stem
from unlit.modules.runs.application.logic.claim_keys import card_claim
from unlit.modules.runs.application.logic.integration_order import integration_branch
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.contract import (
    BlockerCycle,
    BoardFailed,
    CardNode,
    CheckConfig,
    CheckpointMismatched,
    Claimed,
    MilestoneBlockers,
    MilestoneNotFound,
    ParentlessCard,
    RecordsRefused,
    RepositoryBusy,
    RunBoard,
    RunCard,
    RunDetached,
    RunIsLive,
    RunMilestone,
    RunPreviewed,
    RunRefused,
    RunReported,
    RunResult,
    RunStory,
    SiblingsUnordered,
    StartRun,
    StoryBlocked,
    StoryNotFound,
    WalkFailed,
    WorkflowStepFailed,
)
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.errors import BoardLogExistsError, DetachRefusedError
from unlit.modules.runs.domain.models import Run

NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
OTHER_RUN = "20260930T075900Z-0000beef"
BEAT = NOW - timedelta(seconds=12.9)
WEAK = "isolation: none (bwrap and unshare are unavailable): agents can signal the engine"
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
EDITS = {"name": "task", "remove": ["validate_plan"]}
```

Then, under the line `STORE = DATA / "unlit" / "runs.db"`, add:

```python
RUNS, BOARDS = DATA / "unlit" / "runs", DATA / "unlit" / "boards"
```

- [ ] **Step 3: Replace the second half**

Keep `test_run` and everything above it. Replace everything from `def test_a_base_exception_propagates_from_run():` to the
end of the file with:

```python
CARD_TARGET = pytest.param(a_board, CARD, CARD_RUN, id="card")
STORY_TARGET = pytest.param(a_board, STORY, STORY_RUN, id="story")
MILESTONE_TARGET = pytest.param(a_board, WHOLE, WHOLE_RUN, id="milestone")
BOARD_TARGET = pytest.param(one_open_milestone, RunBoard(), RUN_901, id="board")
EVERY_TARGET = [CARD_TARGET, STORY_TARGET, MILESTONE_TARGET, BOARD_TARGET]
"""Each target of a run with the board it runs on and the id of the run it records."""
ONE_RUN_TARGETS = [CARD_TARGET, STORY_TARGET, MILESTONE_TARGET]
"""The targets whose detached run is recorded before the child starts."""


def refused_row(row: str) -> tuple[Callable[[], Wired], StartRun, RunResult]:
    """The values of the row `row` of `RUN`."""
    return next(each.values for each in RUN if each.id == row)


def stored(w: Wired) -> list[str]:
    """Every row and table of `w`'s run store, as SQL."""
    with w.app.run_store.connect() as connection:
        return list(connection.iterdump())


def left_behind(w: Wired) -> tuple[object, ...]:
    """What a run could leave: the run store's rows, the board's statuses and comments, the agent's launches, the
    detached children, the branches of `REPO`, and the files of the runs and boards folders."""
    return (
        stored(w), w.statuses(), w.posts(), list(w.agent.launches), list(w.fakes.detacher.spawns),
        git(REPO, "for-each-ref"), opened(),
    )


def opened() -> list[str]:
    """The files under the runs and the boards folders."""
    return sorted(str(path) for folder in (RUNS, BOARDS) for path in folder.rglob("*"))


def recorded(w: Wired, run_id: str) -> Run:
    run = w.run(run_id)
    assert run is not None
    return run


def checking(w: Wired) -> Wired:
    """`w` with `CHECK`'s command printing a findings document with no finding."""
    w.fakes.commands.answers.append((["uv", "run", "pytest", "-q"], a_result('{"findings": []}')))
    return w


def test_a_base_exception_propagates_from_run():
    w = a_board()
    killed = Killed()
    w.fakes.commands.answers.append((["true"], killed))

    with pytest.raises(Killed) as caught:
        w.runs.run(asked(WHOLE))

    assert caught.value is killed


def test_a_board_run_with_a_failed_milestone_is_still_reported():
    w = one_open_milestone()
    w.agent.plays["review"] = [Answers({"ok": False})]

    answer = w.runs.run(asked(RunBoard()))

    assert (type(answer), answer.report["ok"], answer.report["milestones"][0]["status"]) == (
        RunReported, False, "escalated",
    )


REFUSED_BEFORE_THE_HAND_OFF = [
    "an unknown story",
    "a story behind an open blocker",
    "an unknown milestone",
    "stories that block each other",
    "milestones that block each other",
    "a milestone behind two open milestones",
    "milestone-bound-zero",
    "board-blank-base",
    "relative-root",
    "a card with no parent",
    "a card run of a story",
    "a card run of a card below a subtask",
    "a card another run claims",
    "a milestone another run claims",
    "a run another live process holds",
    "a board that is down",
    "a busy repository",
    "a failed fetch",
    "a misshapen story",
    "a misshapen milestone",
    "a misshapen board milestone",
]
"""The ids of the `RUN` rows whose refusal comes before anything is opened or detached."""


@pytest.mark.parametrize("row", REFUSED_BEFORE_THE_HAND_OFF)
def test_a_refusal_is_the_same_with_or_without_detach(row):
    given, when, then = refused_row(row)
    w = given()

    answer = w.runs.run(dataclasses.replace(when, detach=True))

    assert (answer, opened(), w.fakes.detacher.spawns) == (then, [], [])


def test_an_existing_board_log_is_a_refused_run_naming_its_class():
    w = one_open_milestone()
    log = BOARDS / f"{board_stem(NOW, REPO)}.log"
    log.parent.mkdir(parents=True)
    log.write_text("an earlier board\n", encoding="utf-8")

    answer = w.runs.run(asked(RunBoard(), detach=True))

    assert (answer, log.read_text(encoding="utf-8"), w.fakes.detacher.spawns) == (
        RunRefused(str(BoardLogExistsError(log)), "BoardLogExistsError"), "an earlier board\n", [],
    )


def test_a_refused_detach_propagates_from_run():
    w = a_board()
    w.fakes.detacher.refusal = BlockingIOError(11, "Resource temporarily unavailable")

    with pytest.raises(DetachRefusedError) as caught:
        w.runs.run(asked(CARD, detach=True))

    with w.app.ports.runs.records.hold(CARD_RUN, (card_claim(STORY_1_FIRST),)):
        assert (caught.value.kind, caught.value.message, w.fakes.detacher.signals) == (
            "BlockingIOError", "[Errno 11] Resource temporarily unavailable", [],
        )


REFUSED_ALIKE_BY_A_DRY_RUN = [
    "an unknown story",
    "a story behind an open blocker",
    "an unknown milestone",
    "stories that block each other",
    "milestones that block each other",
    "a milestone behind two open milestones",
    "milestone-bound-zero",
    "board-blank-base",
    "a board that is down",
    "a misshapen story",
    "a misshapen board milestone",
]
"""The ids of the `RUN` rows whose refusal a preview of the same target gives too."""


@pytest.mark.parametrize("row", REFUSED_ALIKE_BY_A_DRY_RUN)
def test_a_refusal_is_the_same_with_or_without_dry_run(row):
    given, when, then = refused_row(row)
    w = given()
    before = left_behind(w)

    answer = w.runs.run(dataclasses.replace(when, dry_run=True))

    assert (answer, left_behind(w), GIT_LOCK.exists()) == (then, before, False)


@pytest.mark.parametrize("row", [
    pytest.param("a misshapen milestone", id="a misshapen milestone run records nothing and launches nothing"),
    pytest.param("a misshapen story", id="a misshapen story run records nothing and launches nothing"),
    pytest.param("a misshapen board milestone", id="a misshapen board run records nothing and launches nothing"),
])
def test_a_misshapen_run_records_nothing_and_launches_nothing(row):
    given, when, then = refused_row(row)
    w = given()
    before, reads = left_behind(w), w.fakes.clock.reads

    answer = w.runs.run(when)

    assert (answer, left_behind(w), w.fakes.clock.reads) == (then, before, reads)


@pytest.mark.parametrize("branch_prefix, prefix", [
    pytest.param(None, "milestone-901-00000003", id="the-stem-alone"),
    pytest.param("sprint9", "sprint9-milestone-901-00000003", id="the-prefix-then-the-stem"),
])
def test_a_board_milestone_runs_on_its_stem_or_the_given_prefix_then_its_stem(branch_prefix, prefix):
    answer = one_open_milestone().runs.run(asked(RunBoard(branch_prefix), dry_run=True))

    assert answer.preview["levels"][0]["milestones"][0]["branch_prefix"] == prefix


@pytest.mark.parametrize("given, target, run_id", EVERY_TARGET)
def test_the_limit_wait_reaches_the_recorded_run(given, target, run_id):
    w = given()

    w.runs.run(asked(target, max_limit_wait_hours=6.0))

    run = recorded(w, run_id)
    assert (run.status, run.config.max_limit_wait_hours) == ("done", 6.0)


@pytest.mark.parametrize("given, target, run_id", ONE_RUN_TARGETS)
def test_the_limit_wait_reaches_a_detached_run_s_record(given, target, run_id):
    w = given()

    w.runs.run(asked(target, max_limit_wait_hours=6.0, detach=True))

    run = recorded(w, run_id)
    assert (run.status, run.config.max_limit_wait_hours) == ("started", 6.0)


@pytest.mark.parametrize("given, target, run_id", EVERY_TARGET)
def test_the_checker_reaches_the_recorded_run(given, target, run_id):
    w = checking(given())

    w.runs.run(asked(target, checks=CHECK))

    run = recorded(w, run_id)
    assert (run.status, run.config.check) == ("done", CHECK)


@pytest.mark.parametrize("given, target, run_id", ONE_RUN_TARGETS)
def test_the_checker_reaches_a_detached_run_s_record(given, target, run_id):
    w = given()

    w.runs.run(asked(target, checks=CHECK, detach=True))

    run = recorded(w, run_id)
    assert (run.status, run.config.check) == ("started", CHECK)


@pytest.mark.parametrize("given, target, run_id", EVERY_TARGET)
def test_a_run_without_a_checker_records_no_check_key(given, target, run_id):
    w = given()

    w.runs.run(asked(target))

    config = recorded(w, run_id).config
    assert (config.check, "check" in config.model_dump(mode="json")) == (None, False)


@pytest.mark.parametrize("given, target, run_id", EVERY_TARGET)
def test_the_task_edits_reach_the_recorded_run(given, target, run_id):
    w = given()

    w.runs.run(asked(target, task_edits=EDITS))

    run = recorded(w, run_id)
    assert (run.status, run.config.task_edits) == ("done", EDITS)


@pytest.mark.parametrize("given, target, run_id", ONE_RUN_TARGETS)
def test_the_task_edits_reach_a_detached_run_s_record(given, target, run_id):
    w = given()

    w.runs.run(asked(target, task_edits=EDITS, detach=True))

    run = recorded(w, run_id)
    assert (run.status, run.config.task_edits) == ("started", EDITS)


@pytest.mark.parametrize("given, target, run_id", EVERY_TARGET)
def test_a_run_without_task_edits_records_no_task_edits_key(given, target, run_id):
    w = given()

    w.runs.run(asked(target))

    config = recorded(w, run_id).config
    assert (config.task_edits, "task_edits" in config.model_dump(mode="json")) == (None, False)


RUN_ONLY = {
    "commands": ("pytest",),
    "allow_no_verification": True,
    "launcher": "bwrap",
    "isolation_warning": "weak",
    "harness_timeout": 60.0,
    "harness_timeouts": {"review": 90.0},
    "checks": CHECK,
    "task_edits": EDITS,
}


@pytest.mark.parametrize("given, target", [
    pytest.param(a_board, WHOLE, id="milestone"),
    pytest.param(a_board, STORY, id="story"),
    pytest.param(one_open_milestone, RunBoard(), id="board"),
])
def test_a_dry_run_reads_no_run_only_value(given, target):
    w = given()
    plain = w.runs.run(asked(target, commands=(), dry_run=True))

    loaded = w.runs.run(asked(target, dry_run=True, **RUN_ONLY))

    assert (type(plain), loaded) == (RunPreviewed, plain)


def test_a_dry_run_of_a_claimed_milestone_is_previewed():
    w = held_by(OTHER_RUN, MILESTONE_CARD)()
    before, reads = left_behind(w), w.fakes.clock.reads

    answer = w.runs.run(asked(WHOLE, dry_run=True))

    assert (answer, left_behind(w), w.fakes.clock.reads) == (RunPreviewed(MILESTONE_PLAN), before, reads)


def test_a_story_dry_run_starts_no_event_loop():
    w = a_board()

    async def inside_a_loop() -> RunResult:
        return w.runs.run(asked(STORY, dry_run=True))

    assert asyncio.run(inside_a_loop()) == RunPreviewed(STORY_PLAN)
```

- [ ] **Step 4: Run the file**

```bash
uv run ruff check && uv run pytest -q --durations=10 tests/modules/runs/application/test_run.py
```

Expected: `119 passed`, none over 1 s (measured: 16 to 17 s in all, the slowest 0.58 s, a whole milestone run).

- [ ] **Step 5: See each test fail for the right reason**

This card changes no production code, so a test is proved able to fail by negating what it expects.

```bash
cp tests/modules/runs/application/test_run.py /tmp/rc72b-good.py
cat > /tmp/rc72b-flip.py <<'EOF'
from pathlib import Path

path = Path("tests/modules/runs/application/test_run.py")
text = path.read_text()
at = text.index("def test_a_base_exception_propagates_from_run")
lines, inside = [], False
for line in text[at:].replace("assert caught.value is killed", "assert caught.value is not killed").split("\n"):
    inside = inside or line.strip().startswith("assert ")
    if inside and " == " in line:
        line, inside = line.replace(" == ", " != ", 1), False
    lines.append(line)
path.write_text(text[:at] + "\n".join(lines))
EOF
python3 /tmp/rc72b-flip.py
uv run pytest -q tests/modules/runs/application/test_run.py | tail -1
cp /tmp/rc72b-good.py tests/modules/runs/application/test_run.py
```

Expected: `75 failed, 44 passed`; the 44 are the rows of `test_run`, which are not flipped. The last line puts the file back.

- [ ] **Step 6: Check the ids and the guards**

```bash
uv run pytest --collect-only -q tests/modules/runs/application/test_run.py | grep :: > /tmp/rc72b-after.txt
diff /tmp/rc72b-before.txt /tmp/rc72b-after.txt && echo same ids
uv run pytest -q tests/architecture && uv run ruff check && uv run xarch check --strict > /dev/null && echo green
```

Expected: `same ids`, then `green`.

- [ ] **Step 7: Commit** (add the `Plan-Hash` trailer when your brief gives one)

```bash
git add tests/modules/runs/application/test_run.py
git commit -m "tests(runs): the rest of test_run runs the real code" -m "The second half of the file runs the controller bootstrap/ builds over a_board, one_open_milestone and held_by. The refused rows are read from RUN again, so RIGGED_REFUSALS goes. What a run leaves is read from the store, the board, the repository and the edges. Each test of a setting that reaches the record also pins how the run ended.

Every id is kept.

Time: the file's 119 tests in about 17 s with temporary files in RAM, 0.14 s on average, none over 1 s (slowest 0.58 s, a whole milestone run)."
```

### Task 2: What nothing names goes

**Files:**
- Delete: `tests/modules/runs/application/helpers.py`
- Delete: `tests/fakes/fake_run_detacher.py`, `tests/fakes/fake_run_settings.py`, `tests/fakes/fake_isolation_probe.py`
- Delete: `tests/modules/runs/application/ports/test_run_detacher.py`, `test_run_settings.py`, `test_isolation_probe.py`
- Modify: `tests/modules/runs/application/services/story_rig.py`, `tests/modules/runs/application/services/board_seeds.py`
- Modify: `tests/architecture/test_fakes_are_edges.py`
- Modify: `docs/project/engine-test-map/test_orchestrate.md`, `test_cli.md`, `README.md`

**Interfaces:**
- Consumes: Task 1 (no user of `helpers.py` is left).
- Produces, for RC.73 to RC.76: `Rig` with what `test_milestone_run_service.py` and `test_milestone_engine_service.py` use,
  unchanged; `board_seeds.py` with `PREFIX`, `MILESTONE`, `MILESTONE_TITLE`, `seed_milestone`, `seed_story`, `branch_of`,
  `shape_refusal`.

- [ ] **Step 1: See that the helper has no user**

```bash
grep -rn "runs.application.helpers" tests
```

Expected: nothing.

- [ ] **Step 2: Delete the files**

```bash
git rm -q tests/modules/runs/application/helpers.py \
  tests/fakes/fake_run_detacher.py tests/fakes/fake_run_settings.py tests/fakes/fake_isolation_probe.py \
  tests/modules/runs/application/ports/test_run_detacher.py \
  tests/modules/runs/application/ports/test_run_settings.py \
  tests/modules/runs/application/ports/test_isolation_probe.py
```

- [ ] **Step 3: See the guard fail**

Run: `uv run pytest -q tests/architecture/test_fakes_are_edges.py tests/architecture/test_map_rows_name_real_tests.py`
Expected: FAIL: `test_every_fake_is_an_edge_or_is_listed_as_still_to_remove` (three names listed and gone) and
`test_every_map_row_names_a_test_that_exists` (the rows of `RD` and `VQ`).

- [ ] **Step 4: Take the dead builders, seeds and guard entries away**

Save as `/tmp/rc72b-clean.py`, run `python3 /tmp/rc72b-clean.py`, then `uv run ruff check --fix`, which removes the 22
imports left unused. Each `assert` stops the script when the file is not as this plan read it.

```python
import re
from pathlib import Path
R = Path("tests/modules/runs/application/services/story_rig.py")
s = R.read_text()
def method(name):
    global s
    s, n = re.subn(rf"    def {name}\(.*?(?=\n    def |\n\n\n)", "", s, count=1, flags=re.S)
    assert n == 1, name
    s = s.replace("\n\n\n    def ", "\n\n    def ")
for name in ["board_preflights", "dry_runs", "board_runs", "drivers", "card_runs", "task_resumes", "resumes", "flags",
             "detach_boards", "hand_offs", "detach_runs", "statuses"]:
    method(name)
def function(name):
    global s
    s, n = re.subn(rf"def {name}\(.*?\n\n\n", "", s, count=1, flags=re.S)
    assert n == 1, name
for name in ["fitting_branches", "card_run_service", "a_silent_profile"]:
    function(name)
for line in [
    "    detacher: FakeRunDetacher = field(default_factory=FakeRunDetacher)\n",
    "    isolation: FakeIsolationProbe = field(default_factory=FakeIsolationProbe)\n",
    "    profiles: FakeRunSettings = field(default_factory=a_silent_profile)\n",
    "    phases: AgentPhases = PHASES\n",
    "        detacher=FakeRunDetacher(journal),\n",
    'TASK_PHASES = ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review")\n',
    'PHASES = AgentPhases(task=TASK_PHASES, milestone=(*TASK_PHASES, "resolve"))\n',
]:
    assert s.count(line) == 1, line
    s = s.replace(line, "")
R.write_text(s)
s = R.read_text().replace('"release"})\n\n\n\nWorkflowDigests', '"release"})\n\nWorkflowDigests')
R.write_text(s)
B = Path("tests/modules/runs/application/services/board_seeds.py")
s = B.read_text()
for name in ["seed_board_milestone", "shape_problem", "seed_misshapen_story"]:
    function(name)
i = s.index("def seed_misshapen_board_milestone"); s = s[:i].rstrip("\n") + "\n"
B.write_text(s)
G = Path("tests/architecture/test_fakes_are_edges.py")
s = G.read_text()
for fake in ["FakeRunSettings", "FakeRunDetacher", "FakeIsolationProbe"]:
    assert s.count(f'    "{fake}",\n') == 1
    s = s.replace(f'    "{fake}",\n', "")
G.write_text(s)
```

- [ ] **Step 5: Update the test map**

Save as `/tmp/rc72b-docs.py` and run `python3 /tmp/rc72b-docs.py`. The `Added` counts of `README.md` had drifted from the
maps (219 for 218 rows, 111 for 108), so the new ones are the rows the maps hold once this card's are gone: 212 and 107.

```python
import re
from pathlib import Path

MAPS = Path("docs/project/engine-test-map")


def edit(name: str, pairs: list[tuple[str, str]]) -> None:
    path = MAPS / name
    text = path.read_text()
    for old, new in pairs:
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    path.write_text(text)


rows = re.findall(r"^\| `RD::.*\n", (MAPS / "test_orchestrate.md").read_text(), re.M)
assert len(rows) == 6
edit("test_orchestrate.md", [
    ("`tests/modules/runs/application/services/test_detach_board_service.py`, `RD` is\n"
     "`tests/modules/runs/application/ports/test_run_detacher.py`, `BS` is\n",
     "`tests/modules/runs/application/services/test_detach_board_service.py`, `BS` is\n"),
    ("`RunDetacher` is proved over `FakeRunDetacher` (`RD`), and every service\n    over it. Closed",
     "`RunDetacher` is now proved over the real adapter, by every service that\n    detaches (`HO`, `DX`, `DB`). Closed"),
    *[(row, "") for row in rows],
])
edit("test_cli.md", [
    ("`IsolationProbe` and `FakeIsolationProbe` exist and `ResumeService` is proved over the fake (`VQ`, `VS`). The\n",
     "`IsolationProbe` exists, and `ResumeService` is now proved over its real adapter (`VS`). The\n"),
    (" `VQ` is `tests/modules/runs/application/ports/test_isolation_probe.py`;\n", "\n"),
    ("| `VQ::test_the_fake_answers_records_and_raises` | `FakeIsolationProbe` answers, records each request and raises |\n",
     ""),
])
edit("README.md", [
    ("| 376 | 371 | 5 | 219 |", "| 376 | 371 | 5 | 212 |"),
    ("| 415 | 394 | 21 | 111 |", "| 415 | 394 | 21 | 107 |"),
    ("(the 21 above and 2 of milestone 2's own), with 111 `## Added`",
     "(the 21 above and 2 of milestone 2's own), with 107 `## Added`"),
])
```

- [ ] **Step 6: See that nothing names what went**

```bash
grep -rnE "FakeRunDetacher|FakeRunSettings|FakeIsolationProbe|seed_board_milestone|seed_misshapen" tests docs/project
uv run pytest -q tests/architecture tests/modules/runs
```

Expected: the `grep` prints nothing; every test passes.

- [ ] **Step 7: The gates**

```bash
uv run ruff check && uv run xarch check --strict > /dev/null && timeout 590 uv run pytest -q | tail -1
```

Expected: `All checks passed!`, then `16028 passed` (22 fewer than before: the rows of the three deleted port tests).

- [ ] **Step 8: Commit** (add the `Plan-Hash` trailer when your brief gives one)

```bash
cat > /tmp/rc72b-message.txt <<'EOF'
tests(runs): the rig's controller and the three fakes only it used go

helpers.py had one user, test_run.py, which runs the real code now. With it go the rig's builders of the card, board,
detached, dry, resume and flags services, four board seeds, and FakeRunDetacher, FakeRunSettings and FakeIsolationProbe
with their port tests and their LEGACY_RUNS entries. The test map loses the seven rows that described two of the fakes,
and the Added counts of its README are the rows the two maps hold.

Dropped: tests/modules/runs/application/ports/test_run_detacher.py::test_a_run_log_is_named_in_the_runs_folder: fake-only
Dropped: tests/modules/runs/application/ports/test_run_detacher.py::test_a_board_log_is_named_in_the_boards_folder: fake-only
Dropped: tests/modules/runs/application/ports/test_run_detacher.py::test_a_taken_stem_raises_board_log_exists_naming_the_existing_log: fake-only
Dropped: tests/modules/runs/application/ports/test_run_detacher.py::test_a_report_is_kept_by_its_path: fake-only
Dropped: tests/modules/runs/application/ports/test_run_detacher.py::test_a_detached_child_keeps_its_body_and_journals_go_and_abort_with_its_pid: fake-only
Dropped: tests/modules/runs/application/ports/test_run_detacher.py::test_a_refusal_is_raised_after_its_entry_is_appended[open_run_log]: fake-only
Dropped: tests/modules/runs/application/ports/test_run_detacher.py::test_a_refusal_is_raised_after_its_entry_is_appended[open_board_log]: fake-only
Dropped: tests/modules/runs/application/ports/test_run_detacher.py::test_a_refusal_is_raised_after_its_entry_is_appended[write_report]: fake-only
Dropped: tests/modules/runs/application/ports/test_run_detacher.py::test_a_refusal_is_raised_after_its_entry_is_appended[detach]: fake-only
Dropped: tests/modules/runs/application/ports/test_run_settings.py::test_a_scripted_profile_is_returned_for_its_repository: fake-only
Dropped: tests/modules/runs/application/ports/test_run_settings.py::test_a_scripted_refusal_is_raised[invalid]: fake-only
Dropped: tests/modules/runs/application/ports/test_run_settings.py::test_a_scripted_refusal_is_raised[unreadable]: fake-only
Dropped: tests/modules/runs/application/ports/test_run_settings.py::test_every_call_is_recorded_in_order: fake-only
Dropped: tests/modules/runs/application/ports/test_run_settings.py::test_an_unscripted_repository_is_a_bug_of_the_test: fake-only
Dropped: tests/modules/runs/application/ports/test_run_settings.py::test_a_relative_repository_is_refused: fake-only
Dropped: tests/modules/runs/application/ports/test_isolation_probe.py::test_the_fake_answers_records_and_raises[scripted]: fake-only
Dropped: tests/modules/runs/application/ports/test_isolation_probe.py::test_the_fake_answers_records_and_raises[unscripted]: fake-only
Dropped: tests/modules/runs/application/ports/test_isolation_probe.py::test_the_fake_answers_records_and_raises[unscripted-bwrap]: fake-only
Dropped: tests/modules/runs/application/ports/test_isolation_probe.py::test_the_fake_answers_records_and_raises[unscripted-auto-is-bwrap]: fake-only
Dropped: tests/modules/runs/application/ports/test_isolation_probe.py::test_the_fake_answers_records_and_raises[unscripted-none-is-direct]: fake-only
Dropped: tests/modules/runs/application/ports/test_isolation_probe.py::test_the_fake_answers_records_and_raises[unscripted-direct]: fake-only
Dropped: tests/modules/runs/application/ports/test_isolation_probe.py::test_the_fake_answers_records_and_raises[unavailable]: fake-only
EOF
git add -A tests docs/project/engine-test-map
git commit -F /tmp/rc72b-message.txt
```
