STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

## The spec

Copied verbatim from `docs/superpowers/specs/11-1-runs-which-marks-5cc90a44.md` (headings one level down).

## 11.1 runs: which marks the board missed, and their repair — design spec

Card `5cc90a44-196c-47c0-8020-4021b08c4ab9`, story 11 (missed marks) of M08 (`72c6f7ce`).
Parent design: `git show docs/m08-recut-spec:docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md`
(cited below as "design"). Parent plan: `git show docs/m08-recut-spec:docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`
(cited as "plan").

### 0. Step limit rule (read first)

In every step of this card (spec, plan, implement, review) **never run the whole suite** (no `uv run pytest -q -n 4`)
and never a whole folder such as `tests/` or `tests/modules/`. A step has a 30-minute limit, and the whole suite with the
run's temp folder on disk does not fit in it; steps of two earlier milestones were killed for this. Run only the two
test files this spec names, plus `uv run ruff check` and `uv run xarch check --strict`. The run's own verify step runs
the full gate after review. The reviewer does not run the suite either.

The plan must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

### 1. What this card delivers

When `mark_done` fails (the board's database locked past its busy timeout, say), the walk goes on: the run record says
a subtask is `done`, the board says `in_progress`, and the next run does the subtask again (design §11, lines 510-512).
This card builds the repair, not its call site:

1. a pure rule, `missing_marks`, that compares the run record's subtask statuses with the board's and answers the marks
   that should be written;
2. a new port method, `RunRecords.record_notice`, and its implementation over `runstore`'s `RecordNotice` (built in 1.1);
3. `MarkRepairService.repair`, which reads the run record and the board, writes each missing mark through
   `WorkflowSteps.set_card_status` (rolled up), records a `warning` notice per mark, and answers one warning line per
   mark.

### 2. The rule: `missing_marks`

File: `unlit/modules/runs/application/logic/missing_marks.py` (pure: no I/O, no clock).

```
Mark(card_id: str, status: str, was: str)          # frozen dataclass
missing_marks(rows: Sequence[tuple[str, str]], board: Mapping[str, str]) -> list[Mark]
```

`rows` is `(card id, run status)` in order; `board` maps each card id to its board status. For each row, in order
(design §11 table, lines 514-520):

| run status (lower case) | board status (lower case) | Mark |
|---|---|---|
| `done` | not `done`, and not a status only a person sets (`merged`, `canceled`, `archived`) | `Mark(card, "done", was)` |
| `started`, `escalated` or `stopped` | `todo` | `Mark(card, "in_progress", was)` |
| anything else | anything | none |

- A row whose card id is not a key of `board` gives no mark.
- Statuses compare in lower case; `was` is the board's status exactly as given (not lowered).
- The answer keeps the order of `rows`; `[]` when nothing is missing.
- "A status only a person sets" is `is_landed` of `unlit/modules/runs/application/logic/card_status.py`
  (`LANDED_STATUSES` = `merged`, `canceled`, `archived`), the same set `RollupService` never writes
  (`unlit/modules/workflow/application/services/rollup.py`, `is_human_terminal`).
- A derived board status such as `blocked` is "not done" and gets `done` when the run says `done`.

#### Boundary (owner decision, not this card)

A lost roll-up (every subtask `done` on the board, the story card not closed) is **not** repaired here:
`missing_marks` writes nothing for "done and done". It stays the job of `reroll_stale_stories` at the start of the next
run whose plan holds that story (`milestone_engine_service.py:211`), and a story run blocked by such a story stacks on
its last subtask's branch (`story_blockers.py`, `blocker_tips`, `unlanded_stale_blockers`; `engine-deviations.md`,
"A story run stacks on a blocker left open with every subtask done"). No story-card row is added to `missing_marks`.

### 3. The port: `RunRecords.record_notice`

File: `unlit/modules/runs/application/ports/run_records.py`.

```
def record_notice(self, kind: str, payload: Mapping[str, object], *, story_id: str | None = None,
                  card_id: str | None = None) -> None
```

Contract (plan Task 11.1 "Produces"; design §12, lines 539-541): records one notice event of `kind` with `payload` and
the given coordinates in the run this process holds. A refusal of the store (`RecordRefused`: the store gave up after
its retries, `StoreBusyError`, or no run is held, `NoRunOpenError`) is ignored: nothing is raised, nothing is written.
Any other exception propagates unchanged: `LeaseLostError`, and `ValueError` for a `kind` that is not a notice
(`warning`, `governor_limit`, `step_cost`).

Implementation in `unlit/bootstrap/runstore_run_records.py`: `_Runstore` gains
`record_notice(self, cmd: RecordNotice) -> RecordRowResult`; `RunstoreRunRecords.record_notice` sends
`RecordNotice(kind, dict(payload), story_id, card_id)` and drops a `RecordRefused` result. It must **not** use
`_written` (which raises `RecordsRefusedError`). No other implementation of `RunRecords` exists (no fake), so nothing
else changes. The dead-code guard is satisfied because `MarkRepairService` names the method in the same card.

### 4. The service: `MarkRepairService`

File: `unlit/modules/runs/application/services/mark_repair_service.py`.

```
MarkRepairService(records: RunRecords, board: RunsBoard, steps: WorkflowSteps)
repair(story_id: str, subtask_ids: Sequence[str], root: Path, *, run_id: str) -> list[str]
```

#### Deviation from the card's signature: `run_id`

The card gives `repair(story_id, subtask_ids, root)`. The run record can only be read with a run id
(`RunRecords.load_run(run_id)`); `RunRecords` has no read of "the held run's rows", and 11.2 builds
`MarkRepairService` once in `unlit/bootstrap/app.py`, not per run, so a constructor argument cannot carry it. `repair`
therefore takes a required keyword `run_id`. The lane of 11.2 has it as `self._comments.run_id`
(`lane_service.py`, used at lines 195, 231, 237) and calls
`marks.repair(story.id, ids, repo_dir, run_id=self._comments.run_id)`. The note of the result names this deviation so
11.2 is cut against it.

#### Behavior

1. `records.load_run(run_id)`. When the run is `None`, or has no story whose `card_id == story_id`: answer `[]`, read
   no card, write nothing. The records must already be located (`records.locate`), as the lane's are; a
   `RecordsRefusedError` of `load_run` propagates.
2. The rows: for each id of `subtask_ids`, in that order, the story's `SubtaskRun` with that `card_id`, as
   `(card_id, status)`. An id with no row in the record is skipped (no board read for it). A subtask row of the story
   not named in `subtask_ids` is ignored.
3. The board: each row's card read with `board.show(card_id, repo_dir=root)`. A `BoardError` whose `error_type` is
   `"CardNotFoundError"` leaves that card out of the board mapping (so it gets no mark); any other `BoardError`
   propagates.
4. `missing_marks(rows, board)`; for each mark, in order:
   - `steps.set_card_status(root, mark.card_id, mark.status)` (it rolls up the ancestors);
   - on success, the warning `re-applied the mark '<status>' on <card_id>: the board said '<was>'` and
     `records.record_notice("warning", {"code": "mark_repaired", "text": <warning>}, story_id=story_id,
     card_id=mark.card_id)`;
   - on `CardStatusError`, the warning `could not re-apply the mark '<status>' on <card_id>: <str(error)>` and the
     notice with code `mark_not_repaired`; the next mark is still tried;
   - any other exception (`ValueError` for a relative `root`, `BoardLockError`, `LeaseLostError`) propagates; marks
     written before it stay.
5. Answers the warnings in mark order; `[]` when nothing was missing. Safe to repeat: a second call after a successful
   one reads the same board, finds nothing, writes nothing and records nothing.

Texts are exact (design §11, lines 524-528). Payload shape is `{"code", "text"}` (design §12, line 541).

### 5. Inherited constraints

From plan "Global Constraints" (plan lines 20-42) and the card:

- At most about 300 changed lines of code and tests; the card is green on its own.
- `uv run xarch where <path>` before creating each new file (explore: logic file is pure logic with a unit test, the
  service file has an integration test).
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only; the touched
  docstrings (`RunRecords`, `RunstoreRunRecords`) are updated to the new contract.
- Tests run real code and fake only the edges. No new `Fake*` class; `architecture/unlit/unlit.yaml`, the guards and
  `tests/architecture/` are not edited. Nothing under `tests/scenario/`. No workflow digest change. `SCHEMA_VERSION`
  stays 1.
- Temporary files only through `tmp_path` or the sandbox of `tests/fakes/edges.py`.
- No test asserts on the wall clock.
- Commit: `feat(runs): the marks the board missed, found from the run record and applied again`.

### 6. Tests

Fails first with: `ModuleNotFoundError: ...missing_marks`.

#### 6.1 `tests/modules/runs/application/logic/test_missing_marks.py` — unit tier

Why unit: `missing_marks` is pure logic (no I/O); a parametrized table pins the whole decision table cheaply.

One parametrized test, `test_missing_marks`, ids and cases (card `c` unless noted):

| id | rows | board | answer |
|---|---|---|---|
| `done in the run and in_progress on the board` | `[(c, done)]` | `{c: in_progress}` | `[Mark(c, done, in_progress)]` |
| `done and todo` | `[(c, done)]` | `{c: todo}` | `[Mark(c, done, todo)]` |
| `done and done` | `[(c, done)]` | `{c: done}` | `[]` |
| `done and merged is left` | `[(c, done)]` | `{c: merged}` | `[]` |
| `started and todo` | `[(c, started)]` | `{c: todo}` | `[Mark(c, in_progress, todo)]` |
| `started and in_progress` | `[(c, started)]` | `{c: in_progress}` | `[]` |
| `pending and todo` | `[(c, pending)]` | `{c: todo}` | `[]` |
| `a card the board lacks` | `[(c, done)]` | `{}` | `[]` |
| `escalated and stopped with todo keep their order` | `[(a, stopped), (b, escalated)]` | `{a: todo, b: todo}` | `[Mark(a, in_progress, todo), Mark(b, in_progress, todo)]` |
| `statuses compare in lower case` | `[(c, done)]` | `{c: "TODO"}` | `[Mark(c, done, "TODO")]` |

#### 6.2 `tests/modules/runs/application/services/test_mark_repair_service.py` — integration tier

Why integration: the service's worth is the real round trip: the run record read back from the real `runstore`, the
real board read and written through `WorkflowSteps` with its roll-up, and the notice landing in the real `events`
table. Rig: `tests/modules/runs/application/wired.py` (`wired`, `CardSeed`, `RunSeed`, `events`), builders
`a_run`, `a_story_run`, `a_subtask_run` of `tests/modules/runs/builders.py`, the service built over
`w.app.ports.runs.records`, `.board`, `.steps`, with `records.locate(w.repository)` first. Model:
`tests/modules/runs/application/services/test_repository_upkeep_service.py`.

- `test_a_missed_done_mark_is_written_rolled_up_and_recorded`: board story `1` (`in_progress`) with subtasks `11`
  (`done`) and `12` (`in_progress`); the run recorded (`RunSeed`) with story `1`, subtask `11` `done`, `12` `started`;
  inside `records.hold(run_id, ())`, `records.record_subtask` writes `12` as `done` (the row is fresh in the same hold,
  as the lane's would be), then `repair(story 1, [11, 12], REPO, run_id=...)`. Answers
  `[f"re-applied the mark 'done' on {id12}: the board said 'in_progress'"]`; the board says `done` for `1`, `11`, `12`
  (the story rolled up); the store holds exactly one `warning` event of the run, whose payload code is
  `mark_repaired` (read from `events` through `w.app.run_store.connect()`).
- `test_a_second_repair_writes_nothing`: as above, `repair` twice in the hold; the second answers `[]`, the board is
  unchanged, and the store still holds one `warning` event.
- `test_a_board_that_refuses_again_is_a_warning`: a real board refusal, no fake: a chain of 17 ancestor cards
  (`MAX_ANCESTRY_DEPTH = 16`, `workflow/application/logic/rollup.py:6`) above subtask `S` (`in_progress`), its story
  the nearest ancestor; the run says `S` `done`. `repair` answers
  `[f"could not re-apply the mark 'done' on {idS}: exceeded maximum ancestry depth"]` and the store holds one `warning`
  event with code `mark_not_repaired`. (The card's own write stays, by `set_card_status`'s contract.) The planner checks
  in its first step that the board accepts such a chain through `CardSeed`; if it refuses, the plan names the real-edge
  refusal it uses instead, never a fake.
- Review focus tests (section 7): `test_a_repair_with_no_run_held_still_writes_and_warns`,
  `test_a_card_gone_from_the_board_is_left_out`, `test_a_story_the_record_lacks_reads_and_writes_nothing`.

### 7. Review focus (for the planner)

1. **No run held** (repair called outside a `hold`): the marks are still written and the warnings answered; the notice
   is refused by the store and ignored, no exception, no event.
2. **A subtask card deleted from the board** mid-run: `CardNotFoundError` leaves it out; the other subtasks are still
   repaired; no exception.
3. **A run or story the record does not hold** (wrong `run_id`, or a story with no row yet): `[]`, no card read, no
   write.
4. **A board status in another case** (`TODO`, `Done`): compared in lower case; `was` printed as the board gave it.
5. **A row written moments earlier in the same hold**: `load_run` sees it (covered by the first service test).

### 8. Out of scope

- Calling the repair from the lane, and joining its warnings to the lane outcome (Task 11.2, `lane_service.py`,
  `bootstrap/app.py`); wiring `MarkRepairService` in bootstrap.
- The proof at the real edge with a locked board database (Task 11.3).
- `RepositoryUpkeepService.reroll_stale_stories` is not changed; no story-card row in `missing_marks` (section 2).
- `RecordNotice`, the `warning` event kind and its storage (Task 1.1, already built).
- The deviations list and the test map (Task 12.1); the `run_id` keyword is a deviation from the plan's interface,
  not from `am`, so it is noted in the result, not in `engine-deviations.md`.

---

# 11.1 runs: the marks the board missed, found from the run record and applied again: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A pure rule `missing_marks`, a port method `RunRecords.record_notice` over `runstore`'s `RecordNotice`, and
`MarkRepairService.repair`, which writes again (rolled up) each subtask mark the board missed and records a `warning`
notice for it.

**Architecture:** `missing_marks` (in `runs/application/logic/`) decides from `(card id, run status)` rows and the
board's statuses which marks are missing. `MarkRepairService` (in `runs/application/services/`) loads the run record
through `RunRecords.load_run`, reads each card with `RunsBoard.show`, writes each mark with
`WorkflowSteps.set_card_status`, and records each warning with the new `RunRecords.record_notice`, which
`RunstoreRunRecords` (in `unlit/bootstrap/`) sends as `RecordNotice` and whose store refusal it drops. Nothing calls the
service yet: 11.2 wires it into the lane.

**Tech Stack:** Python 3.13, pytest, the real board and the real SQLite run store in the test sandbox, `uv`, `ruff`,
`xarch`.

**Spec:** `docs/superpowers/specs/11-1-runs-which-marks-5cc90a44.md` (copied above).

## Global Constraints

- STEP LIMIT: never run `uv run pytest -q -n 4`, `tests/` or any whole folder. Run only
  `tests/modules/runs/application/logic/test_missing_marks.py`,
  `tests/modules/runs/application/services/test_mark_repair_service.py`, `uv run ruff check` and
  `uv run xarch check --strict`. Wrap each pytest call in `timeout 300`.
- At most about 300 changed lines of code and tests; the card is green on its own. (This plan is about 275.)
- `uv run xarch where <path>` before creating each new file (already run by the planner; the answers are in Task 1 and
  Task 2: logic file is pure, unit tier test; service file, integration tier test).
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- Tests run real code and fake only the edges. No new `Fake*` class. Do not edit `architecture/unlit/unlit.yaml`, the
  guards, `tests/architecture/`, `tests/recordings/` or anything under `tests/scenario/`. No workflow digest change.
  `SCHEMA_VERSION` stays 1.
- Temporary files only through `tmp_path` or the sandbox of `tests/fakes/edges.py` (the `wired` rig uses it).
- No test asserts on the wall clock.
- Never loosen a profile, guard, gate or existing test.
- One commit for the card, message exactly:
  `feat(runs): the marks the board missed, found from the run record and applied again`
  (body: one line naming the `run_id` keyword deviation; trailer `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`).

## Facts the planner checked by running the code on this branch

The planner built the whole card in the worktree, ran it, and reverted it. On this branch:

1. A chain of 17 ancestor cards seeded with `CardSeed` (`A0` .. `A16`, each the parent of the next) above subtask `S`
   is accepted by the board; `steps.set_card_status(REPO, S, "done")` writes `S` `done` and then raises
   `CardStatusError('exceeded maximum ancestry depth')`. So the spec's real-edge refusal works; no fallback is needed.
2. `board.show(<unknown uuid>, repo_dir=REPO)` raises `BoardError` with `error_type == "CardNotFoundError"` and the
   message `no card, issue, or document with id <id>`.
3. `RecordNotice` is exported by `unlit.modules.runstore.contract`; `RunstoreController.record_notice(cmd)` answers
   `Recorded()` or `RecordRefused` (`StoreBusyError`, `NoRunOpenError`); outside a `hold` it answers `RecordRefused`
   with kind `NoRunOpenError`. `RecordRowResult = Recorded | RecordRefused`, so dropping the result is the whole
   refusal handling.
4. The `events` table stores `payload` as JSON text and a `card_id` column; `w.app.run_store.connect()` reads it.
5. Card ids are minted by `unlit add` at seed time, so a `RunSeed` cannot name them before `wired(cards=...)` returns.
   The service test therefore records the run right after seeding, through the same real port calls `wired`'s own
   `_recorded` makes (`records.hold`, `record_run`, `record_story`, `record_subtask`): helper `a_board` below. This is
   the spec's `RunSeed` intent with the real store, not a fake.
6. With every file of this plan in place: the 19 tests of the two files pass in about 3.3 s, `uv run ruff check` says
   `All checks passed!`, `uv run xarch check --strict` says `OK: no violations`. ruff refuses a tuple as the first
   argument of `pytest.mark.parametrize` (PT006): use the string `"rows, board, expected"`.

## Review Focus

1. **No run held** (repair called outside a `hold`): marks still written and warnings answered; the store refuses the
   notice (`NoRunOpenError`), it is dropped, no exception, no event. Test:
   `test_a_repair_with_no_run_held_still_writes_and_warns` (Task 2).
2. **A subtask card gone from the board**: `CardNotFoundError` leaves it out, the other subtasks are still repaired, no
   exception. Test: `test_a_card_gone_from_the_board_is_left_out` (Task 2).
3. **A run or story the record does not hold** (wrong `run_id`, or a story id with no story row): `[]`, no write, no
   event. Test: `test_a_story_the_record_lacks_reads_and_writes_nothing` (Task 2).
4. **A board status in another case** (`TODO`, `Done`, `Canceled`): compared in lower case; `was` printed as given.
   Tests: the ids `statuses compare in lower case`, `a done board status in another case is done`,
   `a status only a person sets in any case is left` of `test_missing_marks` (Task 1).
5. **A derived `blocked` board status with the run `done`**: it is not done, so it gets `done`. Test: the id
   `blocked is not done` of `test_missing_marks` (Task 1). (A row written moments earlier in the same hold is covered
   by `test_a_missed_done_mark_is_written_rolled_up_and_recorded`.)

---

### Task 1: The rule `missing_marks`

**Files:**
- Create: `unlit/modules/runs/application/logic/missing_marks.py`
- Test: `tests/modules/runs/application/logic/test_missing_marks.py` (unit tier: may import only `runs`'
  `application/logic/` and `domain/`, `kernel/`; no fakes, no I/O)

**Interfaces:**
- Consumes: `is_landed(status: str | None) -> bool` of `unlit/modules/runs/application/logic/card_status.py` (true for
  `merged`, `canceled`, `archived` in any case).
- Produces:
  - `Mark(card_id: str, status: str, was: str)`, a frozen dataclass, equality by value;
  - `missing_marks(rows: Sequence[tuple[str, str]], board: Mapping[str, str]) -> list[Mark]`.

- [ ] **Step 1: Write the failing test**

Create `tests/modules/runs/application/logic/test_missing_marks.py`:

```python
import pytest

from unlit.modules.runs.application.logic.missing_marks import Mark, missing_marks


@pytest.mark.parametrize("rows, board, expected", [
    pytest.param([("c", "done")], {"c": "in_progress"}, [Mark("c", "done", "in_progress")],
                 id="done in the run and in_progress on the board"),
    pytest.param([("c", "done")], {"c": "todo"}, [Mark("c", "done", "todo")], id="done and todo"),
    pytest.param([("c", "done")], {"c": "done"}, [], id="done and done"),
    pytest.param([("c", "done")], {"c": "merged"}, [], id="done and merged is left"),
    pytest.param([("c", "started")], {"c": "todo"}, [Mark("c", "in_progress", "todo")], id="started and todo"),
    pytest.param([("c", "started")], {"c": "in_progress"}, [], id="started and in_progress"),
    pytest.param([("c", "pending")], {"c": "todo"}, [], id="pending and todo"),
    pytest.param([("c", "done")], {}, [], id="a card the board lacks"),
    pytest.param(
        [("a", "stopped"), ("b", "escalated")], {"a": "todo", "b": "todo"},
        [Mark("a", "in_progress", "todo"), Mark("b", "in_progress", "todo")],
        id="escalated and stopped with todo keep their order",
    ),
    pytest.param([("c", "done")], {"c": "TODO"}, [Mark("c", "done", "TODO")], id="statuses compare in lower case"),
    pytest.param([("c", "DONE")], {"c": "Done"}, [], id="a done board status in another case is done"),
    pytest.param([("c", "done")], {"c": "blocked"}, [Mark("c", "done", "blocked")], id="blocked is not done"),
    pytest.param([("c", "done")], {"c": "Canceled"}, [], id="a status only a person sets in any case is left"),
])
def test_missing_marks(rows, board, expected):
    assert missing_marks(rows, board) == expected
```

The first ten ids are the spec's table (§6.1); the last three pin Review Focus 4 and 5.

- [ ] **Step 2: Run it to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_missing_marks.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.missing_marks'`.

- [ ] **Step 3: Write the rule**

Create `unlit/modules/runs/application/logic/missing_marks.py`:

```python
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from unlit.modules.runs.application.logic.card_status import is_landed

_UNDER_WAY = frozenset({"started", "escalated", "stopped"})


@dataclass(frozen=True)
class Mark:
    """A status the board should carry for `card_id`, and `was`, the status the board carries now, as it gave it."""

    card_id: str
    status: str
    was: str


def missing_marks(rows: Sequence[tuple[str, str]], board: Mapping[str, str]) -> list[Mark]:
    """The marks the board missed, one per `(card id, run status)` row of `rows` that needs one, in the order of `rows`.

    `board` maps a card id to its board status. A row run `done` whose board status is neither `done` nor one only a
    person sets (`merged`, `canceled`, `archived`) gets `done`; a row run `started`, `escalated` or `stopped` whose
    board status is `todo` gets `in_progress`; any other row, and a row whose card `board` lacks, gets none. Statuses
    compare in lower case; `was` is the board status exactly as given. `[]` when nothing is missing.
    """
    marks: list[Mark] = []
    for card_id, run_status in rows:
        if card_id not in board:
            continue
        was = board[card_id]
        ran, shown = run_status.lower(), was.lower()
        if ran == "done" and shown != "done" and not is_landed(shown):
            marks.append(Mark(card_id, "done", was))
        elif ran in _UNDER_WAY and shown == "todo":
            marks.append(Mark(card_id, "in_progress", was))
    return marks
```

- [ ] **Step 4: Run it to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_missing_marks.py`
Expected: `13 passed`.

Do not commit yet: the card has one commit, at the end of Task 2 (Global Constraints). Task 2 is in the same card.

### Task 2: `RunRecords.record_notice` and `MarkRepairService`

**Files:**
- Modify: `unlit/modules/runs/application/ports/run_records.py` (import line 1; class docstring lines 14-15; new method
  before `load_run`, line 91)
- Modify: `unlit/bootstrap/runstore_run_records.py` (import line 1; contract import list near line 42; `_Runstore`
  near line 100; class docstring lines 119-121; new method before `load_run`, near line 207)
- Create: `unlit/modules/runs/application/services/mark_repair_service.py`
- Test: `tests/modules/runs/application/services/test_mark_repair_service.py` (integration tier: may import `runs`'
  services, logic, domain, ports, contract, `bootstrap/`, and `tests/fakes/`; model:
  `tests/modules/runs/application/services/test_repository_upkeep_service.py`)

**Interfaces:**
- Consumes: `Mark`, `missing_marks` (Task 1); `RunRecords.locate(repo_dir) -> Path`, `RunRecords.hold(run_id, claims)`,
  `RunRecords.load_run(run_id) -> Run | None`, `RunRecords.record_subtask(story_id, subtask)`;
  `RunsBoard.show(card_id, *, repo_dir) -> Card` (`.status: str`), raising `BoardError` (`.error_type`);
  `WorkflowSteps.set_card_status(repo, card_id, status) -> None`, raising `CardStatusError`; `RecordNotice(kind,
  payload, story_id=None, card_id=None, phase=None, attempt=None)` of `unlit.modules.runstore.contract`.
  Test rig: `wired`, `CardSeed`, `Wired` of `tests/modules/runs/application/wired.py`; `REPO` of
  `tests/fakes/edges.py`; `a_card_uuid`, `a_run` (run id `20261006T120000Z-eee43099`), `a_story_run`, `a_subtask_run`
  of `tests/modules/runs/builders.py`.
- Produces (11.2 relies on these exact names):
  - `RunRecords.record_notice(self, kind: str, payload: Mapping[str, object], *, story_id: str | None = None,
    card_id: str | None = None) -> None`;
  - `MarkRepairService(records: RunRecords, board: RunsBoard, steps: WorkflowSteps)`;
  - `MarkRepairService.repair(self, story_id: str, subtask_ids: Sequence[str], root: Path, *, run_id: str) -> list[str]`.

- [ ] **Step 1: Write the failing service test**

Create `tests/modules/runs/application/services/test_mark_repair_service.py`:

```python
import json
from collections.abc import Callable

from tests.fakes.edges import REPO
from tests.modules.runs.application.wired import CardSeed, Wired, wired
from tests.modules.runs.builders import a_card_uuid, a_run, a_story_run, a_subtask_run
from unlit.modules.runs.application.services.mark_repair_service import MarkRepairService
from unlit.modules.runs.domain.models import Run

GONE = a_card_uuid("ffffffff")
BOARD = [
    CardSeed("1", status="in_progress"),
    CardSeed("11", parent="1", status="done"),
    CardSeed("12", parent="1", status="in_progress"),
]
CHAIN = [
    CardSeed("A0"),
    *[CardSeed(f"A{n}", parent=f"A{n - 1}") for n in range(1, 17)],
    CardSeed("S", parent="A16", status="in_progress"),
]


def a_repair(w: Wired) -> MarkRepairService:
    ports = w.app.ports.runs
    ports.records.locate(w.repository)
    return MarkRepairService(ports.records, ports.board, ports.steps)


def the_run(w: Wired, last: str = "started") -> Run:
    return a_run([a_story_run(w.ids["1"], [a_subtask_run(w.ids["11"], "done"), a_subtask_run(w.ids["12"], last)])])


def warnings_of(w: Wired) -> list[tuple[str, str | None, str]]:
    with w.app.run_store.connect() as connection:
        rows = connection.execute(
            "SELECT card_id, payload FROM events WHERE kind = 'warning' ORDER BY seq",
        ).fetchall()
    return [(json.loads(row["payload"])["code"], row["card_id"], json.loads(row["payload"])["text"]) for row in rows]


def a_board(cards: list[CardSeed], run_of: Callable[[Wired], Run]) -> Wired:
    w = wired(cards=cards)
    run = run_of(w)
    records = w.app.ports.runs.records
    records.locate(w.repository)
    with records.hold(run.id, ()):
        records.record_run(run)
        for story in run.stories:
            records.record_story(story)
            for subtask in story.subtasks:
                records.record_subtask(story.card_id, subtask)
    return w


def test_a_missed_done_mark_is_written_rolled_up_and_recorded():
    w = a_board(BOARD, the_run)
    run_id = a_run().id
    repair = a_repair(w)

    with w.app.ports.runs.records.hold(run_id, ()):
        w.app.ports.runs.records.record_subtask(w.ids["1"], a_subtask_run(w.ids["12"], "done"))
        answered = repair.repair(w.ids["1"], [w.ids["11"], w.ids["12"]], REPO, run_id=run_id)

    warning = f"re-applied the mark 'done' on {w.ids['12']}: the board said 'in_progress'"
    assert (answered, w.statuses(), warnings_of(w)) == (
        [warning], {"1": "done", "11": "done", "12": "done"}, [("mark_repaired", w.ids["12"], warning)],
    )


def test_a_second_repair_writes_nothing():
    w = a_board(BOARD, lambda w: the_run(w, "done"))
    run_id = a_run().id
    repair = a_repair(w)

    with w.app.ports.runs.records.hold(run_id, ()):
        first = repair.repair(w.ids["1"], [w.ids["11"], w.ids["12"]], REPO, run_id=run_id)
        second = repair.repair(w.ids["1"], [w.ids["11"], w.ids["12"]], REPO, run_id=run_id)

    assert (len(first), second, w.statuses(), [code for code, _, _ in warnings_of(w)]) == (
        1, [], {"1": "done", "11": "done", "12": "done"}, ["mark_repaired"],
    )


def test_a_board_that_refuses_again_is_a_warning():
    w = a_board(CHAIN, lambda w: a_run([a_story_run(w.ids["A16"], [a_subtask_run(w.ids["S"], "done")])]))
    run_id = a_run().id
    repair = a_repair(w)

    with w.app.ports.runs.records.hold(run_id, ()):
        answered = repair.repair(w.ids["A16"], [w.ids["S"]], REPO, run_id=run_id)

    warning = f"could not re-apply the mark 'done' on {w.ids['S']}: exceeded maximum ancestry depth"
    assert (answered, warnings_of(w)) == ([warning], [("mark_not_repaired", w.ids["S"], warning)])


def test_a_repair_with_no_run_held_still_writes_and_warns():
    w = a_board(BOARD, lambda w: the_run(w, "done"))

    answered = a_repair(w).repair(w.ids["1"], [w.ids["11"], w.ids["12"]], REPO, run_id=a_run().id)

    assert (answered, w.statuses()["12"], warnings_of(w)) == (
        [f"re-applied the mark 'done' on {w.ids['12']}: the board said 'in_progress'"], "done", [],
    )


def test_a_card_gone_from_the_board_is_left_out():
    w = a_board(BOARD, lambda w: a_run([a_story_run(w.ids["1"], [
        a_subtask_run(GONE, "done"), a_subtask_run(w.ids["12"], "done"),
    ])]))
    run_id = a_run().id

    with w.app.ports.runs.records.hold(run_id, ()):
        answered = a_repair(w).repair(w.ids["1"], [GONE, w.ids["12"]], REPO, run_id=run_id)

    assert (answered, w.statuses()["12"]) == (
        [f"re-applied the mark 'done' on {w.ids['12']}: the board said 'in_progress'"], "done",
    )


def test_a_story_the_record_lacks_reads_and_writes_nothing():
    w = a_board(BOARD, lambda w: the_run(w, "done"))
    repair = a_repair(w)

    answered = (
        repair.repair(w.ids["1"], [w.ids["12"]], REPO, run_id="20261006T120000Z-00000000"),
        repair.repair(w.ids["12"], [w.ids["12"]], REPO, run_id=a_run().id),
    )

    assert (answered, w.statuses()["12"], warnings_of(w)) == (([], []), "in_progress", [])
```

Notes for the engineer:
- `a_board` seeds the cards, then records the run through the real port (Fact 5). The hold it opens is released before
  the test opens its own hold of the same run id.
- In the first test, subtask `12` is recorded `started` at seed time and rewritten `done` inside the test's hold just
  before `repair`: `load_run` must see that fresh row (Review Focus, spec §7.5).
- In the refusal test the story of `S` is its nearest ancestor `A16`; `S` itself stays `done` on the board by
  `set_card_status`'s contract, and only the roll-up past 16 ancestors is refused.
- `test_a_story_the_record_lacks_reads_and_writes_nothing` asks once with a run id the store lacks and once with a
  story id (`12`, a subtask) that has no story row; `12` stays `in_progress` and no event is recorded.

- [ ] **Step 2: Run it to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_mark_repair_service.py`
Expected: collection error, `ModuleNotFoundError: No module named
'unlit.modules.runs.application.services.mark_repair_service'`.

- [ ] **Step 3: Add `record_notice` to the port**

In `unlit/modules/runs/application/ports/run_records.py`:

Line 1 becomes:

```python
from collections.abc import Awaitable, Callable, Mapping, Sequence
```

The class docstring (lines 14-15) becomes:

```python
    """The writes `runs` makes to the records of the run it is driving (its rows, its notices, its lease and the control
    requests it applies), a control request to a run another process drives, and the reads a resume and a reset make
    of them."""
```

Insert right before `    def load_run(self, run_id: str) -> Run | None:`:

```python
    def record_notice(
        self, kind: str, payload: Mapping[str, object], *, story_id: str | None = None, card_id: str | None = None,
    ) -> None:
        """Record one notice event of `kind` (`warning`, `governor_limit` or `step_cost`) with `payload` and the given
        coordinates in the run this process holds. A refusal of the store (it gave up after its retries, or no run is
        held) is ignored: nothing is raised and nothing is written. Any other error propagates unchanged:
        `LeaseLostError`, and `ValueError` for a `kind` that is not a notice."""
        ...

```

- [ ] **Step 4: Implement it in `RunstoreRunRecords`**

In `unlit/bootstrap/runstore_run_records.py`:

Line 1 becomes:

```python
from collections.abc import Awaitable, Callable, Iterator, Mapping, Sequence
```

In the `from unlit.modules.runstore.contract import (...)` list, add `RecordNotice,` between `RecordAttempt,` and
`RecordRefused,`:

```python
    RecordAttempt,
    RecordNotice,
    RecordRefused,
```

In `class _Runstore(Protocol)`, after `def record_attempt(self, cmd: RecordAttempt) -> RecordRowResult: ...`, add:

```python

    def record_notice(self, cmd: RecordNotice) -> RecordRowResult: ...
```

The `RunstoreRunRecords` class docstring becomes:

```python
    """`RunRecords` over the `runstore` module's controller, called in-process. The records are those of the repository
    the last `locate` answered; a call that needs a repository before any `locate` raises
    `RecordsRefusedError("RepoDirError", ...)` with nothing sent. A store refusal of `record_notice` is dropped; every
    other write's raises `RecordsRefusedError`. `LeaseLostError` crosses unchanged."""
```

Insert right before `    def load_run(self, run_id: str) -> Run | None:` of `RunstoreRunRecords`:

```python
    def record_notice(
        self, kind: str, payload: Mapping[str, object], *, story_id: str | None = None, card_id: str | None = None,
    ) -> None:
        self._runstore.record_notice(RecordNotice(kind, dict(payload), story_id, card_id))

```

Do not route it through `_written`: that raises `RecordsRefusedError` on `RecordRefused`. The result
(`Recorded | RecordRefused`) is dropped on purpose; `LeaseLostError` and the `ValueError` of a wrong kind are raised by
the controller and cross unchanged.

- [ ] **Step 5: Write the service**

Create `unlit/modules/runs/application/services/mark_repair_service.py`:

```python
from collections.abc import Sequence
from pathlib import Path

from unlit.modules.runs.application.logic.missing_marks import missing_marks
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.domain.errors import BoardError, CardStatusError


class MarkRepairService:
    """Writes again the marks the board missed for a story's subtasks, found from the run record."""

    def __init__(self, records: RunRecords, board: RunsBoard, steps: WorkflowSteps) -> None:
        self._records = records
        self._board = board
        self._steps = steps

    def repair(self, story_id: str, subtask_ids: Sequence[str], root: Path, *, run_id: str) -> list[str]:
        """Write each mark the board of the repository at `root` missed for the subtasks `subtask_ids` of the story
        `story_id`, as the run `run_id` recorded them, and answer one warning per mark, in the order of `subtask_ids`.

        The records must already be located. A run the records lack, or one with no story `story_id`, answers `[]` with
        no card read. An id with no subtask row in the story, and a card the board no longer has, get no mark. Each mark
        is written with `set_card_status` (rolled up) and answers `re-applied the mark '<status>' on <card>: the board
        said '<was>'`; a board refusal of the write (`CardStatusError`) answers `could not re-apply the mark '<status>'
        on <card>: <error>` and the next mark is still tried. Each warning is also recorded as a `warning` notice of
        the held run, `{"code": "mark_repaired" | "mark_not_repaired", "text": <warning>}`, at the story and the card;
        a notice the store refuses is dropped. Any other error propagates, marks written before it staying. Safe to
        repeat: once the marks are written, a second call writes and records nothing and answers `[]`.
        """
        run = self._records.load_run(run_id)
        story = None if run is None else next((each for each in run.stories if each.card_id == story_id), None)
        if story is None:
            return []
        recorded = {subtask.card_id: subtask.status for subtask in story.subtasks}
        rows = [(card_id, recorded[card_id]) for card_id in subtask_ids if card_id in recorded]
        board = {card_id: status for card_id, _ in rows if (status := self._status(card_id, root)) is not None}
        warnings: list[str] = []
        for mark in missing_marks(rows, board):
            try:
                self._steps.set_card_status(root, mark.card_id, mark.status)
            except CardStatusError as error:
                code = "mark_not_repaired"
                warning = f"could not re-apply the mark '{mark.status}' on {mark.card_id}: {error}"
            else:
                code = "mark_repaired"
                warning = f"re-applied the mark '{mark.status}' on {mark.card_id}: the board said '{mark.was}'"
            self._records.record_notice(
                "warning", {"code": code, "text": warning}, story_id=story_id, card_id=mark.card_id,
            )
            warnings.append(warning)
        return warnings

    def _status(self, card_id: str, root: Path) -> str | None:
        try:
            return self._board.show(card_id, repo_dir=root).status
        except BoardError as error:
            if error.error_type == "CardNotFoundError":
                return None
            raise
```

- [ ] **Step 6: Run both test files to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_missing_marks.py tests/modules/runs/application/services/test_mark_repair_service.py`
Expected: `19 passed`.

- [ ] **Step 7: Run ruff and xarch**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `timeout 600 uv run xarch check --strict`
Expected: `OK: no violations`. If it reports anything, fix it by its `fix:` line; never loosen the profile.

Do NOT run `uv run pytest -q -n 4` or any folder (STEP LIMIT).

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runs/application/logic/missing_marks.py \
        tests/modules/runs/application/logic/test_missing_marks.py \
        unlit/modules/runs/application/ports/run_records.py \
        unlit/bootstrap/runstore_run_records.py \
        unlit/modules/runs/application/services/mark_repair_service.py \
        tests/modules/runs/application/services/test_mark_repair_service.py
git commit -F - <<'EOF'
feat(runs): the marks the board missed, found from the run record and applied again

repair takes a required keyword run_id: the run record is read with load_run(run_id), and 11.2 builds the service once.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
```

The plan and spec files are committed by the workflow's `docs_commit` step, not here; leave them out of `git add`.

---

## Self-review against the spec

1. **Spec coverage.** §2 rule and its table, the `is_landed` set, `blocked` as not done, order kept, missing key
   skipped: Task 1 (Step 3 code; Step 1 ids). §3 port and implementation, refusal dropped, not through `_written`,
   docstrings updated: Task 2 Steps 3-4. §4 service: `load_run` with `None` run or missing story answers `[]` with no
   card read (Step 5, `story is None` returns before any `show`); rows in `subtask_ids` order, ids with no row skipped,
   other rows ignored (`rows` comprehension); `CardNotFoundError` left out, other `BoardError` propagates (`_status`);
   per mark `set_card_status`, exact texts, notice payload `{"code", "text"}` with `story_id` and `card_id`,
   `CardStatusError` a warning and the next mark tried, other errors propagate (`try/except CardStatusError/else`);
   safe to repeat (`test_a_second_repair_writes_nothing`). `run_id` deviation: in the Interfaces, the commit body,
   and the result note. §5 constraints: Global Constraints. §6 tests: every named test is in Task 1 or Task 2, with
   the spec's ids; the 17-ancestor refusal is checked to work (Fact 1). §7 review focus: each in Review Focus with its
   test. §8 out of scope: nothing in `lane_service.py`, `bootstrap/app.py`, the deviations list or the test map.
2. **Placeholder scan.** No TBD, TODO or "similar to"; every code step carries the code.
3. **Type consistency.** `Mark(card_id, status, was)` and `missing_marks(rows, board)` are the same in both tasks;
   `record_notice(kind, payload, *, story_id, card_id)` matches between port, adapter and service call;
   `repair(story_id, subtask_ids, root, *, run_id)` matches the tests.
4. **Review Focus.** Five lines, each with its test in the owning task.
<!-- task-pipeline: validated -->
