STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

## The spec

Copied verbatim from `docs/superpowers/specs/11-2-runs-every-lane-c88714d4.md` (headings one level down).

## 11.2 runs: every lane ends with the repair — design spec

Card `c88714d4-445f-416b-9276-6d1cafe74346`, story 11 (missed marks) of M08 (`72c6f7ce`).
Parent design: `git show docs/m08-recut-spec:docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md`
(cited below as "design"). Parent plan: `git show docs/m08-recut-spec:docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`
(cited as "plan"). Sibling spec: `docs/superpowers/specs/11-1-runs-which-marks-5cc90a44.md` (cited as "11.1").

### 0. Step limit rule (read first)

In every step of this card (spec, plan, implement, review) **never run the whole suite** (no `uv run pytest -q -n 4`)
and never a whole folder such as `tests/` or `tests/modules/`. A step has a 30-minute limit, and the whole suite with the
run's temp folder on disk does not fit in it; steps of two earlier milestones were killed for this. Run only the test
files this spec names (section 7), plus `uv run ruff check` and `uv run xarch check --strict`. The run's own verify step
runs the full gate after review. The reviewer does not run the suite either.

The plan must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

### 1. What this card delivers

11.1 built `MarkRepairService.repair` but nothing calls it. This card calls it: every lane that has a pending entry in
the plan ends by re-applying the marks its board missed, whichever way it ends (`done`, `escalated`, `stopped`), and
the repair's warnings reach the lane's outcome (design §11 "The repair", lines 514-528; plan Task 11.2, line 1169).

Out of scope:

- `BaseOnlyLaneService`: it drives no subtask (card, "Out of scope").
- The proof at the real edge (a locked board database, second run plans nothing): Task 11.3, `test_missed_marks.py`
  (plan, Task 11.3).
- Which marks are missing and how they are written, the notice codes and warning texts: built by 11.1, unchanged here.
- A lost roll-up of the story card: not repaired (11.1 §2 "Boundary").

### 2. Construction

`LaneService.__init__` takes one more keyword-capable parameter, last: `marks: MarkRepairService`
(plan Task 11.2 "Produces"). Construction still does nothing.

Every place that builds a `LaneService` passes it, built as `MarkRepairService(ports.records, ports.board, ports.steps)`
over the same `ports` the lane uses:

- `unlit/bootstrap/app.py`, `supervisors()` (around line 716);
- `tests/modules/runs/application/wired.py`, `Wired.lanes` (around line 230). This file is not in the card's file list
  but must change, or every lane test fails to build its lane; it is test scaffolding, not a new fake.

Before the card's code, `LaneService(..., marks=...)` fails with
`TypeError: LaneService.__init__() got an unexpected keyword argument 'marks'` (card, "Fails with").

### 3. When the repair runs

The real signature (11.1, `mark_repair_service.py`) is
`repair(story_id, subtask_ids, root, *, run_id) -> list[str]`; the card's three-argument form omits the keyword-only
`run_id`. The lane passes `run_id=` the poster's run id (`RunCommentService.run_id`).

The lane calls `marks.repair(story.id, ids, repo_dir, run_id=<run id>)` **exactly once** on every exit of a lane that has
a pending entry (`plan.planned[story.id]` exists), where `ids` is the id of **every** subtask of the planned story
(`planned.story.subtasks`, in order), not only the remaining ones (card, "Produces").

| The lane ends | The repair runs | Its warnings go |
|---|---|---|
| `done` (every remaining subtask driven) | after the last subtask's done comment is posted, before `recorder.done()` | into the recorder (`add_warnings`), so `recorder.done()`'s outcome, and `finished[story.id]`, carry them after every earlier warning |
| `LaneEscalated` from a drive, a failed base, or the generic error path | after the escalated rows are recorded and the escalation comment (if any) is posted | appended to the raised exception's outcome, after its existing warnings |
| `LaneStopped` (stop seen before the base or a subtask, a stopped drive, a parked base) | after the stopped rows are recorded | appended to the raised exception's outcome |

Rules:

- The repair reads the run record after the lane's own final rows are written, so a subtask the lane just recorded
  `done` (or `escalated`/`stopped`) is compared as such (design §11, line 522: the run record is the source of truth).
- A raised lane exception keeps its kind, its story, subtask, phase and detail, its message, and its `__cause__`
  (chained from the original error when it was); only its outcome's `warnings` grow. Whether the outcome object is
  replaced on the same exception or a new exception of the same kind is raised `from` the old one's cause is the
  implementer's choice, as long as these hold and `exc.outcome.warnings` is the old tuple plus the repair's.
- A story with no pending entry (it answers its tip, or `base_only` runs it) never calls the repair (card, "A lane with
  no pending entry does not call it").
- A `BaseException` that is not an `Exception` (`KeyboardInterrupt`) propagates untouched, the repair not run: nothing
  more is written (the existing contract of `LaneService.run`, and
  `test_a_keyboard_interrupt_from_the_driver_is_not_swallowed` stays green).
- When nothing is missing the repair writes nothing, records nothing and answers `[]`, so every outcome of every
  existing lane test is unchanged.

#### A repair that raises

`repair` lets errors other than `CardStatusError` and a not-found card propagate (11.1). Such an error never changes
how the lane ends and never runs the repair a second time:

- the lane's ending is kept (a `done` lane still records `done`, writes `finished[story.id]` and answers its tip; a
  raised `LaneEscalated`/`LaneStopped` is still raised, of the same kind);
- the error becomes one more warning on that outcome, after every other:
  `could not repair the marks of story <story id>: <type name>: <message>`;
- the stop is not triggered for it.

This is a deviation-free extension: the design (§11, line 527) keeps the lane's outcome unchanged when a mark is
refused; this applies the same to a repair that cannot read the board at all. The implement step records nothing in
`docs/project/engine-deviations.md` for it (there is no `am` counterpart).

### 4. Docstrings

The `LaneService` class docstring and `LaneService.run`'s docstring state the new contract (section 3) in the same style
as today: the repair runs once at the end of every lane with a pending entry, over every subtask id of the story, its
warnings last on the outcome; a repair error is a warning. No history, no comparison with `am`.

### 5. Error paths summary

| Condition | Observable result |
|---|---|
| a subtask the record says `done`, board `in_progress`, lane ends `done` | board says `done`; outcome warnings end with `re-applied the mark 'done' on <id>: the board said 'in_progress'`; one `warning` event `mark_repaired` |
| same, lane escalates at a later subtask | board says `done`; `LaneEscalated.outcome.warnings` ends with that warning; the stop is as the escalation left it |
| same, lane stops before a later subtask | board says `done`; `LaneStopped.outcome.warnings` ends with that warning; the stop not triggered by the repair |
| the board refuses the write (`CardStatusError`) | warning `could not re-apply the mark ...` (11.1); lane ending unchanged |
| the repair raises any other `Exception` | warning `could not repair the marks of story <id>: <type>: <message>`; lane ending unchanged; repair not retried |
| nothing missed | no board write, no `warning` event, outcome identical to before this card |
| no pending entry | repair never called |

### 6. Tests

All in `tests/modules/runs/application/services/test_lane_service.py` — **application tier**: the lane is an
application service, and the tests run it through `Wired` (real SQLite store, real board, real git) with fakes only at
the edges (`ScriptedAgent` / `CallingAgent`, `FakeClock`, the fake verify command), as every other test of this file
does. No new `Fake*` class.

How to make a mark missing at the real edge: a `CallingAgent` call that runs before a launch of a later subtask moves an
earlier, already-`done` subtask's board card back to `in_progress` through the real board (for example the file's
`unlit(w, ...)` CLI helper), so the run record says `done` and the board does not.

1. `test_a_done_lane_re_applies_a_missed_done_mark_and_warns` — a two-subtask lane; before subtask 2's first launch,
   subtask 1's card is moved back to `in_progress`. The lane answers its tip; the board says `done` for subtask 1;
   `finished[story]`'s warnings end with `re-applied the mark 'done' on <s1 id>: the board said 'in_progress'`; the
   run holds exactly one `warning` event, code `mark_repaired`, at the story and subtask 1.
2. `test_an_escalated_lane_re_applies_marks_and_its_outcome_carries_the_warnings` — same move, then subtask 2's drive
   escalates (an agent play that escalates, as the existing escalation test does). `LaneEscalated` is raised at
   subtask 2 with its phase and detail as before; its outcome's warnings end with the re-applied warning (after the
   escalation comment's warnings, if any); board says `done` for subtask 1.
3. `test_a_stopped_lane_re_applies_marks` — same move, then the lane stops before subtask 2 (the stop triggered by the
   call, or a stopped drive). `LaneStopped` is raised; its outcome's warnings end with the re-applied warning; board
   says `done` for subtask 1; `stop.triggered`/`stop.primary` are as the stop left them, not changed by the repair.
4. `test_a_lane_with_nothing_missed_writes_nothing_and_warns_nothing` — a clean lane: no `warning` events in the run,
   the outcome's warnings empty, `lane.written()` exactly as the clean-lane test expects (the repair adds no row).
5. `test_a_story_with_nothing_left_runs_no_repair` — a story with no pending entry answers its tip with no repair. The
   test must fail if the lane did call the repair: arrange a state the repair would act on for that story (a run
   record row that disagrees with its board card) and assert the board card is unchanged and no `warning` event was
   recorded.
6. `test_a_repair_that_cannot_read_the_board_keeps_the_lane_done_with_a_warning` — the Review Focus test for section 3
   "A repair that raises": make `board.show` fail with an error that is not `CardNotFoundError` only after the last
   subtask's done comment (for example, a `CallingClock` or call that breaks the board's database once the lane is past
   its last drive). The lane still answers its tip and writes `finished[story]` as `done`; its warnings end with
   `could not repair the marks of story <id>: ...`; the stop is not triggered. If no edge can produce this without a
   stand-in for `unlit`'s own code, the plan says so and drops this test; the behavior of section 3 stays required.

No test is renamed or removed, so no row of `docs/project/engine-test-map/` changes.

### 7. What the plan's steps run

- `uv run pytest -q tests/modules/runs/application/services/test_lane_service.py`
- `uv run pytest -q tests/modules/runs/application/services/test_mark_repair_service.py`
- `uv run pytest -q tests/modules/runs/application/test_wired.py`
- `uv run ruff check`, `uv run xarch check --strict`
- Before editing a non-test file: `uv run xarch where <path>` (no new file is planned).

### 8. Constraints inherited (plan "Global Constraints", lines 20-40; card "Constraints")

- At most about 300 changed lines of code and tests; the card is green on its own.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only; each touched
  docstring is updated to the new contract.
- Tests run real code and fake only the edges; no `Fake*` class is added; `architecture/unlit/unlit.yaml`, the guards
  and `tests/architecture/` are not edited. Nothing under `tests/scenario/` is edited. No workflow digest changes.
  `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`; never `/tmp` or
  `/dev/shm` by name.
- No test asserts on the wall clock; only `wait_until` waits on a deadline.
- Commit message: `feat(runs): a lane ends by re-applying the marks its board missed`, with the run's `Plan-Hash` and
  `Co-Authored-By` trailers.

### 9. Review Focus candidates for the planner

1. A repair error on the `done` path must not fall into the generic `except Exception` branch and run the repair a
   second time or escalate a finished story (section 3, test 6).
2. A lane that escalates at a failed merged base (no subtask driven): the repair still runs, over every subtask id,
   and finds nothing to write for subtasks still `planned`.
3. A lane that sees the stop before its first subtask: the repair runs once, the stop is not triggered again.
4. A resumed lane whose earlier run left a subtask `done` in the record and `in_progress` on the board, and which only
   drives later subtasks: the repair passes every subtask id, so the earlier one is re-applied.
5. The generic error path (a driver raising `RuntimeError`): the repair runs after the subtask's row is written
   `escalated`, so a `todo` card of that subtask gets `in_progress`.

---

# 11.2 runs: every lane ends with the repair Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every lane with a pending entry ends, whichever way it ends, by calling `MarkRepairService.repair` once over
every subtask id of its story, its warnings last on the lane's outcome.

**Architecture:** `LaneService` takes one more constructor parameter, `marks: MarkRepairService` (built in
`unlit/bootstrap/app.py` and in the test rig `Wired.lanes`). `LaneService.run` wraps its existing body in an outer
`try` whose `except (LaneEscalated, LaneStopped)` handler appends the repair's warnings to the raised exception's
outcome and re-raises it unchanged otherwise; the `done` path runs the repair itself just before `recorder.done()`
and sets a flag so the outer handler never repairs twice. A private `_repair` turns any `Exception` from the repair
into one warning.

**Tech Stack:** Python 3.13, pytest (+ xdist), the real SQLite run store, the real board, real git, via the test rig
`tests/modules/runs/application/wired.py`.

**Spec:** `docs/superpowers/specs/11-2-runs-every-lane-c88714d4.md` (copied above).

## Global Constraints

- STEP LIMIT: never run the whole suite (`uv run pytest -q -n 4`) or a whole folder (`tests/`, `tests/modules/`). Run
  only the three test files of spec section 7, `uv run ruff check` and `uv run xarch check --strict`.
- At most about 300 changed lines of code and tests; the card is green on its own. (This plan: about 270.)
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only; each touched
  docstring is updated to the new contract.
- Tests run real code and fake only the edges; no `Fake*` class is added; `architecture/unlit/unlit.yaml`, the guards
  and `tests/architecture/` are not edited. Nothing under `tests/scenario/` is edited. No workflow digest changes.
  `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`; never `/tmp` or
  `/dev/shm` by name.
- No test asserts on the wall clock; only `wait_until` waits on a deadline.
- No new file. No row of `docs/project/engine-test-map/` changes (no test renamed or removed). Nothing is added to
  `docs/project/engine-deviations.md`.
- Commit message: `feat(runs): a lane ends by re-applying the marks its board missed`, with the run's `Plan-Hash` and
  `Co-Authored-By` trailers.

## Facts the planner checked by running the code on this branch

The planner applied exactly the code of this plan in a scratch copy, ran the three test files, `ruff` and `xarch`
(83 passed, all clean), then reverted it. What that showed:

1. Four parameters of the existing `test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message`
   change their outcome's warnings once the repair runs on the generic error path:
   - `the driver raises`, `the checkpoint read fails`, `the second subtasks driver raises`: the store's checkpoints
     table is unusable, so the repair's `records.load_run` raises `RecordsRefusedError`; the lane keeps escalating and
     its warnings are `(could not repair the marks of story <S>: RecordsRefusedError: <the store's message>,)`. The
     test builds the exact message by reading the run back itself (`w.run(lane.run_id)` raises the same error).
   - `the storys board read fails`: `s1` is recorded `escalated` while its card is still `todo`, so the repair writes
     `in_progress` (Review Focus 5): `(re-applied the mark 'in_progress' on <s1>: the board said 'todo',)`.
   - `the subtasks board read fails`: `s1` is deleted from the board, so no mark: `()`.
   The test gains a `repaired` column; its assertion becomes stricter, never looser.
2. The `done` parameter of the existing `test_a_comment_the_board_refuses_is_a_warning_on_the_outcome` gains one last
   warning: the board's lock is refused, `s2`'s own walk could not mark it, so the board says `todo` while the record
   says `done`; the repair's `set_card_status` raises `BoardLockError` (the workflow controller lets the lock's error
   through, it is not a `CardStatusError`), and the lane stays `done` with
   `could not repair the marks of story <S>: BoardLockError: <lock refusal>` last.
3. That same edge is the real way to make the repair raise (spec test 6). Making `board.show` itself fail is not
   possible without breaking the done comment's flush first, so test 6 uses the refused lock and is named
   `test_a_repair_the_board_refuses_keeps_the_lane_done_with_a_warning` (the spec's name says "cannot read the board",
   which would not be true of this edge). The behavior it pins is the spec's section 3 "A repair that raises".
4. `unlit update <id> --status in_progress` through the file's `unlit(w, ...)` helper moves a `done` card back; the
   task walk checks no blocker's status, so `s2` still runs after `s1` is moved back.
5. Every other existing test of `test_lane_service.py` and all of `test_mark_repair_service.py` and `test_wired.py`
   stay green unchanged.
6. Two mutation checks were run: calling the repair for a story with no pending entry makes test 5 fail; passing only
   the remaining subtask ids makes the resume test (Review Focus 4) fail.

## Review Focus

1. A repair that raises on the `done` path (a board whose lock is refused): the lane must stay `done`, write
   `finished[story]`, answer its tip and not trigger the stop; the repair must not run a second time through the
   generic `except Exception` branch. Pinned by `test_a_repair_the_board_refuses_keeps_the_lane_done_with_a_warning`
   and the `done` parameter of `test_a_comment_the_board_refuses_is_a_warning_on_the_outcome` (Task 1).
2. A lane that escalates at a failed merged base, no subtask driven: the repair still runs over every subtask id and
   writes nothing for subtasks still `planned`. Pinned by the existing `test_a_failed_base_escalates_the_story_at_base`,
   whose full outcome equality (warnings `()`) stays green with the repair running (Task 1, Step 6 runs it).
3. A lane that sees the stop before its first subtask: the repair runs once and the stop is not triggered again.
   Pinned by the existing `test_a_lane_that_finds_the_stop_fired_drives_nothing` (full outcome equality, `stop.primary`
   still `OTHER_STORY`) and by the new `test_a_stopped_lane_re_applies_marks` (Task 1).
4. A resumed lane whose earlier run left a subtask `done` in the record and `in_progress` on the board, and which
   drives only later subtasks: the repair passes every subtask id, so the earlier one is re-applied. Pinned by the new
   `test_a_resumed_lane_re_applies_the_mark_of_a_subtask_an_earlier_run_finished` (Task 1).
5. The generic error path: the repair runs after the subtask's row is written `escalated`, so a `todo` card of that
   subtask gets `in_progress`. Pinned by the `the storys board read fails` parameter of the existing
   `test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message`, whose expected warnings become
   that re-applied mark (Task 1).

---

### Task 1: Every lane ends with the repair

**Files:**
- Modify: `unlit/modules/runs/application/services/lane_service.py` (imports; class docstring lines 37-46;
  `__init__` lines 48-64; `run` docstring lines 78-117 and body lines 131-161; a new private method before
  `_build_base` at line 163)
- Modify: `unlit/bootstrap/app.py:716-722` (`supervisors()`) and its imports (around line 116)
- Modify: `tests/modules/runs/application/wired.py:230-236` (`Wired.lanes`) and its imports (around line 43)
- Test: `tests/modules/runs/application/services/test_lane_service.py`

**Interfaces:**
- Consumes (from 11.1, unchanged):
  `MarkRepairService(records: RunRecords, board: RunsBoard, steps: WorkflowSteps)` in
  `unlit/modules/runs/application/services/mark_repair_service.py`, and its
  `repair(self, story_id: str, subtask_ids: Sequence[str], root: Path, *, run_id: str) -> list[str]`.
  `RunCommentService.run_id -> str` (the poster's run id).
- Produces: `LaneService.__init__(self, records, board, bases, base_only, driver, recorders, comments, marks:
  MarkRepairService) -> None`. `LaneService.run` keeps its signature.

Before you edit a non-test file, run `uv run xarch where <path>` for it and read what it may import (the lane service
may import its own module's `application/services/`, so importing `MarkRepairService` is allowed).

- [ ] **Step 1: Pass the repair in the test rig**

In `tests/modules/runs/application/wired.py`, add the import right after the `LaneService` import (line 43):

```python
from unlit.modules.runs.application.services.lane_service import LaneService
from unlit.modules.runs.application.services.mark_repair_service import MarkRepairService
```

and replace `Wired.lanes` (lines 230-236):

```python
    def lanes(self, run: Run, poster: RunCommentService) -> LaneService:
        ports = self.app.ports.runs
        bases = BasesService(ports.steps, ports.walker(run), ports.records)
        return LaneService(
            ports.records, ports.board, bases, BaseOnlyLaneService(bases, ports.records, poster), self.drivers(run),
            StoryRecorderService, poster, MarkRepairService(ports.records, ports.board, ports.steps),
        )
```

- [ ] **Step 2: Write the failing tests**

In `tests/modules/runs/application/services/test_lane_service.py`:

(a) Add the builders import right after the `wired` import (line 18):

```python
from tests.modules.runs.application.wired import SPREAD_UUIDS, TASK_PHASES, CardSeed, Wired, git, wired
from tests.modules.runs.builders import a_story_run, a_subtask_run
```

(b) Replace the parametrize decorator, signature and outcome assertion of
`test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message` (lines 431-455). The three helpers go
right above the decorator, after `NO_CARD = ...`. The whole block becomes:

```python
def unrepaired(w: Wired, lane: HeldLane) -> tuple[str, ...]:
    """The warning of a repair that could not read the run of `lane` back, the store's checkpoints unusable."""
    with pytest.raises(RecordsRefusedError) as refused:
        w.run(lane.run_id)
    return (f"could not repair the marks of story {w.ids[S]}: RecordsRefusedError: {refused.value}",)


def s1_marked_started(w: Wired, lane: HeldLane) -> tuple[str, ...]:
    """The warning of the repair that wrote `in_progress` on `s1`, still `todo` on the board when it escalated."""
    return (f"re-applied the mark 'in_progress' on {w.ids['s1']}: the board said 'todo'",)


def nothing_repaired(w: Wired, lane: HeldLane) -> tuple[str, ...]:
    return ()


@pytest.mark.parametrize("arrange, error, message, before, subtask, completed, repaired", [
    pytest.param(losing_checkpoints_at("s1"), sqlite3.OperationalError, UNSAVED, STARTED, "s1", (), unrepaired,
                 id="the driver raises"),
    pytest.param(without_the_subtask, BoardError, f"{NO_CARD} {{s1}}", [], "s1", (), nothing_repaired,
                 id="the subtasks board read fails"),
    pytest.param(without_the_story, BoardError, f"{NO_CARD} {{S}}", [], "s1", (), s1_marked_started,
                 id="the storys board read fails"),
    pytest.param(without_checkpoints, RecordsRefusedError, UNREAD, STARTED, "s1", (), unrepaired,
                 id="the checkpoint read fails"),
    pytest.param(losing_checkpoints_at("s2"), sqlite3.OperationalError, UNSAVED,
                 [*STARTED, *walked("s1", "done"), ("s2", "started")], "s2", ("s1",), unrepaired,
                 id="the second subtasks driver raises"),
])
def test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message(
    arrange, error, message, before, subtask, completed, repaired,
):
    w = a_board()
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane:
        arrange(w)
        with pytest.raises(LaneEscalated) as caught:
            lane.run(stop, finished)

    cause = caught.value.__cause__
    assert type(cause) is error
    assert message.format_map(w.ids) in str(cause)
    assert caught.value.outcome == outcome(
        w, "escalated", subtask, completed, detail=f"{error.__name__}: {cause}", warnings=repaired(w, lane),
    )
    assert caught.value.outcome.failed_phase is None
    assert lane.written() == [*before, (subtask, "escalated"), (S, "escalated")]
    assert (stop.triggered, stop.primary) == (True, w.ids[S])
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}
```

(c) In the parametrize of `test_a_comment_the_board_refuses_is_a_warning_on_the_outcome` (around line 1052), the
`done` parameter becomes:

```python
    pytest.param([], S, lambda lane: (
        DIED, not_posted(lane, "s1", "done"), not_marked("mark_in_progress"), not_marked("mark_done"),
        not_posted(lane, "s2", "done"), repair_refused(lane),
    ), id="done"),
```

(the `escalation` and `base-failed` parameters stay as they are).

(d) Append at the end of the file (after
`test_a_story_row_failing_after_the_last_subtask_leaves_every_subtask_done`):

```python


def s1_moved_back(w: Wired) -> None:
    """The card `s1` moved back to `in_progress` on the board, as a person beside the run does."""
    unlit(w, "update", w.ids["s1"], "--status", "in_progress")


def s1_repaired(w: Wired) -> str:
    """The warning of the repair that wrote `done` again on `s1`, which the board said was `in_progress`."""
    return f"re-applied the mark 'done' on {w.ids['s1']}: the board said 'in_progress'"


def warning_events(lane: HeldLane) -> list[tuple[str, str | None, str | None]]:
    """The code, the story and the card of each `warning` event of the run of `lane`, in order."""
    with lane.w.app.run_store.connect() as connection:
        rows = connection.execute(
            "SELECT story_id, card_id, payload FROM events WHERE run_id = ? AND kind = 'warning' ORDER BY seq",
            (lane.run_id,),
        ).fetchall()
    return [(json.loads(row["payload"])["code"], row["story_id"], row["card_id"]) for row in rows]


def test_a_done_lane_re_applies_a_missed_done_mark_and_warns():
    w = a_board()
    playing(w, calls={launch_at("s2", "explore"): partial(s1_moved_back, w)})
    stop = StopSignal()
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as lane:
        tip = lane.run(stop, finished)

    assert tip == lane.tip(S)
    assert finished == {w.ids[S]: outcome(w, "done", completed=["s1", "s2"], warnings=(s1_repaired(w),))}
    assert w.statuses()["s1"] == "done"
    assert warning_events(lane) == [("mark_repaired", w.ids[S], w.ids["s1"])]
    assert (stop.triggered, stop.primary) == (False, None)


def test_an_escalated_lane_re_applies_marks_and_its_outcome_carries_the_warnings():
    w = a_board()
    playing(w, {"review": [Answers({}), BLOCKED]}, calls={launch_at("s2", "explore"): partial(s1_moved_back, w)})
    stop = StopSignal()
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as lane, pytest.raises(LaneEscalated) as caught:
        lane.run(stop, finished)

    assert caught.value.outcome == outcome(
        w, "escalated", "s2", completed=["s1"], failed_phase="review", detail=BLOCKED_DETAIL,
        warnings=(s1_repaired(w),),
    )
    assert str(caught.value) == f"story {w.ids[S]} escalated at {w.ids['s2']}: {BLOCKED_DETAIL}"
    assert w.statuses()["s1"] == "done"
    assert warning_events(lane) == [("mark_repaired", w.ids[S], w.ids["s1"])]
    assert (stop.triggered, stop.primary, finished) == (False, None, {})


def test_a_stopped_lane_re_applies_marks():
    w = a_board()
    agent = playing(w)
    stop = StopSignal()

    def between_the_subtasks() -> None:
        s1_moved_back(w)
        stop.trigger(OTHER_STORY)

    with held_lane(w, clock=CallingClock(between_the_subtasks)) as lane, pytest.raises(LaneStopped) as caught:
        lane.run(stop, {})

    assert caught.value.outcome == outcome(w, "stopped", "s2", completed=["s1"], warnings=(s1_repaired(w),))
    assert launched(w, agent) == phases("s1")
    assert w.statuses()["s1"] == "done"
    assert warning_events(lane) == [("mark_repaired", w.ids[S], w.ids["s1"])]
    assert (stop.triggered, stop.primary) == (True, OTHER_STORY)


def test_a_lane_with_nothing_missed_writes_nothing_and_warns_nothing():
    w = a_board()
    playing(w)
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as lane:
        lane.run(StopSignal(), finished)

    assert finished[w.ids[S]].warnings == ()
    assert lane.written() == [
        *STARTED, *walked("s1", "done"), ("s2", "started"), *walked("s2", "done"), (S, "done"),
    ]
    assert warning_events(lane) == []
    assert w.statuses() == {"M": "done", S: "done", "s1": "done", "s2": "done"}


def test_a_story_with_nothing_left_runs_no_repair():
    w = a_merged_board()
    agent = playing(w)
    records = w.app.ports.runs.records

    with held_lane(w) as lane:
        unlit(w, "update", w.ids["d1"], "--status", "in_progress")
        records.record_story(a_story_run(w.ids[DONE_STORY], [a_subtask_run(w.ids["d1"], "done")]))
        records.record_subtask(w.ids[DONE_STORY], a_subtask_run(w.ids["d1"], "done"))
        answer = lane.run(StopSignal(), {}, DONE_STORY)

    assert (answer, launched(w, agent)) == (lane.tip(DONE_STORY), [])
    assert w.statuses()["d1"] == "in_progress"
    assert warning_events(lane) == []


def repair_refused(lane: HeldLane) -> str:
    """The warning of a repair of the story `S` whose write the board's refused lock stopped."""
    return f"could not repair the marks of story {lane.w.ids[S]}: BoardLockError: {lock_refusal()}"


def test_a_repair_the_board_refuses_keeps_the_lane_done_with_a_warning():
    w = a_board()
    playing(w)
    stop = StopSignal()
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w, clock=CallingClock(partial(board_lock_refused, w))) as lane:
        tip = lane.run(stop, finished)

    assert tip == lane.tip(S)
    assert finished == {w.ids[S]: outcome(w, "done", completed=["s1", "s2"], warnings=(
        not_posted(lane, "s1", "done"), not_marked("mark_in_progress"), not_marked("mark_done"),
        not_posted(lane, "s2", "done"), repair_refused(lane),
    ))}
    assert lane.stored() == {S: "done", "s1": "done", "s2": "done"}
    assert w.statuses()["s2"] == "todo"
    assert warning_events(lane) == []
    assert (stop.triggered, stop.primary) == (False, None)


def test_a_resumed_lane_re_applies_the_mark_of_a_subtask_an_earlier_run_finished():
    w = a_board()
    run_id = killed_at(w, launch_at("s2", "explore"))
    agent = playing(w)
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w, resume=run_id) as lane:
        s1_moved_back(w)
        lane.run(StopSignal(), finished)

    assert launched(w, agent) == phases("s2")
    assert finished == {w.ids[S]: outcome(w, "done", completed=["s2"], warnings=(s1_repaired(w),))}
    assert w.statuses()["s1"] == "done"
    assert warning_events(lane) == [("mark_repaired", w.ids[S], w.ids["s1"])]
```

Why each arrangement works (so you do not change it):
- `launch_at("s2", "explore")` is the number of launches before `s2`'s first agent; `CallingAgent` runs the call just
  before that launch, so `s1` is already recorded `done` (record) and moved back to `in_progress` (board).
- In the stopped test, the poster's `CallingClock` is read once, when `s1`'s done comment is queued; that read moves
  `s1` back and fires the stop, so the lane stops before `s2` (as in
  `test_a_lane_between_subtasks_sees_the_stop_and_never_drives_the_next`).
- In the no-pending-entry test, `D` is done on the board and planned with no pending entry; the test writes a run row
  for `D` whose `d1` is `done` while the board now says `in_progress`, so a lane that wrongly repaired `D` would write
  `done` and record a `warning` event.
- In the refused-board test, the poster's clock breaks the board's lock at `s1`'s done comment; `s2`'s walk cannot mark
  `s2`, so the repair finds `s2` `todo` while the record says `done`, and its write raises `BoardLockError`.
- In the resume test, the first run is killed (`KeyboardInterrupt`) as `s2`'s first agent starts, leaving `s1` `done`
  in the record and on the board; the resumed plan holds only `s2` as remaining; then `s1` is moved back on the board.

- [ ] **Step 3: Run the lane tests to verify they fail**

Run: `timeout 900 uv run pytest -q -n 4 tests/modules/runs/application/services/test_lane_service.py`
Expected: every test that builds a lane FAILS (errors) with
`TypeError: LaneService.__init__() takes 8 positional arguments but 9 were given`, because `Wired.lanes` now passes
the repair. (The few tests that raise before building a lane may pass; what matters is that the seven new tests fail.)

- [ ] **Step 4: Implement the repair in `LaneService`**

In `unlit/modules/runs/application/services/lane_service.py`:

(a) Add the import after the `BasesService` import (line 20):

```python
from unlit.modules.runs.application.services.bases_service import BasesService
from unlit.modules.runs.application.services.mark_repair_service import MarkRepairService
```

(b) Replace the class docstring and `__init__` (lines 37-64) with:

```python
class LaneService:
    """One story's lane: it drives the story's remaining subtasks in order through `driver`, building the story's merged
    base through `bases` first when its root is `merged`, and answers the story's tip.

    A story the plan holds no pending entry for runs no lane of its own: it answers its tip, or, when it must still
    build its merged base alone, is handed to `base_only`. Every row the lane writes and every outcome it builds go
    through one recorder per call, built by `recorders` over `records`. Every comment the lane leaves goes through
    `comments`, the run's poster, after the outcome it reports is recorded. A lane with a pending entry ends, however it
    ends, by writing again through `marks` the marks its board missed for every subtask of its story, their warnings
    last on its outcome. The lane is synchronous and takes no concurrency slot: the caller holds one around `run` when
    the lane runs work. Construction does nothing.
    """

    def __init__(
        self,
        records: RunRecords,
        board: RunsBoard,
        bases: BasesService,
        base_only: BaseOnlyLaneService,
        driver: SubtaskDriver,
        recorders: RecorderFactory,
        comments: RunCommentService,
        marks: MarkRepairService,
    ) -> None:
        self._records = records
        self._board = board
        self._bases = bases
        self._base_only = base_only
        self._driver = driver
        self._recorders = recorders
        self._comments = comments
        self._marks = marks
```

(c) In the `run` docstring, replace its last paragraph, lines 108-116 (from `Any other \`Exception\`, a comment's
flush failing` to `every other key of \`finished\` is left as it was.`), with these three paragraphs. The first is
the old text with `no repair run` added; the second is new; the third is the old last two sentences, now a paragraph
of their own:

```python
        Any other `Exception`, a comment's flush failing other than on the board included, triggers the stop for the
        story, then raises `LaneEscalated` with no phase and the detail `<type name>: <message>`, writing the planned
        row of the subtask in hand `escalated` when there is one; no comment is posted for it. A subtask is in hand until
        it is recorded `done`: after that its row is never rewritten. A `LaneEscalated` or
        `LaneStopped` is never wrapped; a `BaseException` that is not an `Exception` propagates untouched, nothing more
        written or posted, no repair run and the stop left as it was. Every lane exception raised for an error is
        chained from it.

        A lane with a pending entry ends with exactly one repair through `marks` of every subtask of the planned story,
        remaining or not, in order, under the poster's run id, once every subtask row the lane writes is written and its
        last comment posted. A lane that drove every remaining subtask runs it before the story is recorded `done`, its
        warnings kept after every other. A raised `LaneEscalated` or `LaneStopped` runs it before it leaves, after its
        rows and its comment, and only its outcome changes: its `warnings` grow by the repair's, its kind, message and
        cause kept. A repair that raises an `Exception` is one more warning, `could not repair the marks of story
        <story id>: <type name>: <message>`, the lane ending as it would have, the stop not triggered and the repair not
        run again.

        Every outcome carries the subtasks completed and the warnings kept before it, in order, and the story's planned
        level. Only a lane that drove every remaining subtask writes `finished[story.id]`, the `done` outcome, and
        answers the planned tip; every other key of `finished` is left as it was.
```

(d) Replace the body from `remaining = remaining_subtasks(planned.story)` through `return planned.tip` (lines 131-161)
with:

```python
        remaining = remaining_subtasks(planned.story)
        ids = [subtask.id for subtask in planned.story.subtasks]
        current: SubtaskPlan | None = None
        repaired = False
        try:
            try:
                if root_plan.kind == "merged":
                    self._build_base(
                        recorder, story.id, root_plan, tips, remaining, plan=plan, repo_dir=repo_dir, commands=suite,
                        allow_no_verification=allow_no_verification, stop=stop,
                    )
                for position, subtask in enumerate(remaining):
                    current = subtask
                    done = self._run_subtask(
                        recorder, story.id, subtask, position == 0, plan=plan, repo_dir=repo_dir, commands=suite,
                        allow_no_verification=allow_no_verification, task_digest=task_digest, stop=stop,
                    )
                    current = None
                    recorder.add_warnings(self._comments.post(done, repo_dir))
                repaired = True
                recorder.add_warnings(self._repair(story.id, ids, repo_dir))
                outcome = recorder.done()
            except (LaneEscalated, LaneStopped):
                raise
            except Exception as error:
                stop.trigger(story.id)
                raise LaneEscalated(
                    recorder.escalated(
                        None if current is None else current.id,
                        None,
                        f"{type(error).__name__}: {error}",
                        subtask_row=None if current is None else "planned",
                    )
                ) from error
        except (LaneEscalated, LaneStopped) as ended:
            if not repaired:
                ended.outcome = _warned(ended.outcome, self._repair(story.id, ids, repo_dir))
            raise
        finished[story.id] = outcome
        return planned.tip
```

Notes for this step:
- `ids` is every subtask of the planned story (`planned.story.subtasks`), not `remaining`: a resumed lane must repair
  a subtask an earlier run finished.
- The bare `raise` re-raises the same exception object, so its kind, message, `__cause__` and traceback stay; only
  `outcome` is replaced (`LaneEscalated.outcome` and `LaneStopped.outcome` are plain attributes).
- `repaired = True` is set before the `done`-path repair, so if `recorder.done()` then raises and the generic branch
  escalates, the outer handler does not repair again (the repair's warnings are already in the recorder, so the
  escalated outcome carries them).
- A `KeyboardInterrupt` is not caught by either handler, so no repair runs.

(e) Add this method right before `def _build_base(` (line 163):

```python
    def _repair(self, story_id: str, subtask_ids: Sequence[str], repo_dir: Path) -> list[str]:
        try:
            return self._marks.repair(story_id, subtask_ids, repo_dir, run_id=self._comments.run_id)
        except Exception as error:
            return [f"could not repair the marks of story {story_id}: {type(error).__name__}: {error}"]
```

- [ ] **Step 5: Pass the repair where the app builds its lanes**

In `unlit/bootstrap/app.py`, add the import after the `LaneService` import (line 116):

```python
from unlit.modules.runs.application.services.lane_service import LaneService
from unlit.modules.runs.application.services.mark_repair_service import MarkRepairService
```

(keep the imports sorted; if `ruff check` reports `I001`, run `uv run ruff check --fix unlit/bootstrap/app.py` and
check that only the import order changed) and replace `supervisors` inside the wiring function (lines 716-722):

```python
    def supervisors(run: Run, poster: RunCommentService) -> SuperviseService:
        bases = BasesService(ports.steps, ports.walker(run), ports.records)
        lane = LaneService(
            ports.records, ports.board, bases, BaseOnlyLaneService(bases, ports.records, poster), drivers(run),
            StoryRecorderService, poster, MarkRepairService(ports.records, ports.board, ports.steps),
        )
        return SuperviseService(ports.graph, lane)
```

- [ ] **Step 6: Run the named tests to verify they pass**

Run:
```bash
timeout 900 uv run pytest -q -n 4 tests/modules/runs/application/services/test_lane_service.py
timeout 600 uv run pytest -q tests/modules/runs/application/services/test_mark_repair_service.py
timeout 600 uv run pytest -q tests/modules/runs/application/test_wired.py
```
Expected: all PASS (the planner's run: 57 lane tests, 83 across the three files). In particular
`test_a_failed_base_escalates_the_story_at_base` and `test_a_lane_that_finds_the_stop_fired_drives_nothing` pass
unchanged (Review Focus 2 and 3), and `test_a_keyboard_interrupt_from_the_driver_is_not_swallowed` passes.

- [ ] **Step 7: Run ruff and xarch**

Run:
```bash
uv run ruff check
uv run xarch check --strict
```
Expected: `All checks passed!` and exit code 0 from `xarch`. Check that no `#` comment was added:
`git diff -U0 -- unlit tests | grep -E '^\+.*#' ` must print nothing except lines inside string literals.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runs/application/services/lane_service.py unlit/bootstrap/app.py \
  tests/modules/runs/application/wired.py tests/modules/runs/application/services/test_lane_service.py
git commit -m "feat(runs): a lane ends by re-applying the marks its board missed" \
  -m "Plan-Hash: <the run's Plan-Hash>" \
  -m "Co-Authored-By: <the run's Co-Authored-By>"
```

Use the `Plan-Hash` value the run's `docs_commit` recorded for this spec and plan (read it with
`git log -1 --format='%(trailers:key=Plan-Hash,valueonly)' -- docs/superpowers/plans/11-2-runs-every-lane-c88714d4.md`)
and the `Co-Authored-By` line of your model.

---

## Self-review against the spec

1. **Spec coverage.**
   - §0 step limit: first line of this file; Global Constraints; Steps 3 and 6 run only the named files.
   - §2 construction: Step 1 (`Wired.lanes`), Step 4b (`__init__`, last parameter `marks`), Step 5 (`app.py`). The
     card's "fails with `TypeError ... unexpected keyword argument 'marks'`" is for a keyword call; the rig passes it
     positionally, so Step 3's message names the positional count instead. Same cause, same fix.
   - §3 when the repair runs: Step 4d (`done` before `recorder.done()`, raised lane exceptions in the outer handler
     after their rows and comment); `run_id=self._comments.run_id` (Step 4e); every subtask id (Step 4d,
     resume test); no pending entry never repairs (code path returns before the `try`; test 5); `KeyboardInterrupt`
     propagates (existing test, Step 6); nothing missed leaves outcomes unchanged (test 4, and every unchanged
     existing test).
   - §3 a repair that raises: Step 4e; test 6 and the `done` parameter of the board-refuses test; the
     `RecordsRefusedError` parameters of the generic-error test show it on the escalated path.
   - §4 docstrings: Step 4b and 4c.
   - §5 error paths: done (test 1), escalated (test 2), stopped (test 3), `CardStatusError` (11.1's tests, unchanged
     service, run in Step 6), other `Exception` (test 6), nothing missed (test 4), no pending entry (test 5).
   - §6 tests 1-5 by the spec's names; test 6 renamed with the reason in "Facts" item 3; one extra test for Review
     Focus 4.
   - §7 commands: Steps 3, 6, 7; `xarch where` before editing non-test files (Task 1 preamble).
   - §8 constraints: Global Constraints; no new file, no `Fake*`, no comments, no schema change.
2. **Placeholder scan.** No TBD/TODO; every code step has the full code. The commit trailers are values only the run
   knows; Step 8 says where to read them.
3. **Type consistency.** `marks: MarkRepairService`, `_repair(story_id, subtask_ids, repo_dir) -> list[str]`,
   `repair(..., run_id=...)` match 11.1's signature; test helpers `s1_moved_back`, `s1_repaired`, `warning_events`,
   `repair_refused`, `unrepaired`, `s1_marked_started`, `nothing_repaired` are each defined once and used with the
   same arguments.
4. **Review Focus.** All five lines name a test: three new, two existing whose full-outcome assertions pin the
   behavior once the repair runs.
<!-- task-pipeline: validated -->
