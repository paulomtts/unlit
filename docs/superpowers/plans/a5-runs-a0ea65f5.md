STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# A5 runs: `LiveBoardService`, join, drop, end: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A new service, `LiveBoardService`, runs a board of milestones as a loop that re-reads the board at every
scheduling pick, so a milestone added meanwhile joins, one canceled before it started never runs, and the loop ends
when nothing runs and nothing can start.

**Architecture:** One new service file `unlit/modules/runs/application/services/live_board_service.py`. Its
`async run` keeps the per-call state (`plan`, `started`, `entries`, `changes`, one semaphore, the running tasks), and
loops: pick (re-read on a worker thread with `asyncio.to_thread(preflight.reread, ...)`, diff with
`board_plan_diff`, start every startable milestone through `BoardMilestoneService.dispatch`), then, while something
runs, wait with `asyncio.wait(FIRST_COMPLETED)` over the running tasks and one pause task. Two private module
functions decide which blockers are open and which of them a card still waits on. Nothing calls the service yet (A8
wires it).

**Tech Stack:** Python 3.13, asyncio, pytest (integration tier, real code wired by
`tests/modules/runs/application/wired.py`), ruff, xarch.

**Spec:** `docs/superpowers/specs/a5-runs-a0ea65f5.md` (copied verbatim below).

---

## The spec (verbatim)

### A5: runs: `LiveBoardService`, join, drop, end

Card `a0ea65f5`, plan task A5 (Milestone 1, Story A, the board loop). Parent design:
`docs/superpowers/specs/2026-12-26-live-board-design.md` on branch `docs/live-board-spec` (cited below as "design",
by section and line), and its plan `docs/superpowers/plans/2026-12-26-live-board.md` (cited as "plan", by line). Read
both with `git show docs/live-board-spec:<path>`; they are not in the working tree.

#### 1. Goal

A new service, `LiveBoardService`, runs a board of milestones as a loop that re-reads the board at every scheduling
pick. A milestone added while another runs joins and runs. A milestone canceled before it started is never run. The
loop ends when nothing runs and nothing can start. It never interrupts a milestone that started.

This card builds the loop alone. Nothing calls it yet: A8 wires it into `BoardRunService.engine` (plan l.163-173).

#### 2. Inherited constraints

| Constraint | Source |
| --- | --- |
| A re-read is `BoardPreflightService.reread`, run on a worker thread with `asyncio.to_thread`, because other milestones' engines share the event loop. | design §2, l.21-22 |
| Picks: at launch; right after a milestone run ends; every `BLOCKER_POLL_SECONDS` (the injected pause) while a milestone runs. | design §2, l.23-25 |
| Each pick re-reads, takes the answer as the plan, then starts every milestone that is open, not started, and whose open blockers are met. | design §3, l.34-35 |
| A milestone canceled, archived or no longer open, not started, drops out. | design §3, l.40 |
| A started milestone is not changed by any board change; it keeps the prefix and base it started with. | design §3, l.43; `reread` contract (A2) |
| End rule: the loop waits only while a milestone runs. With nothing running it makes one re-read; if nothing can start, it ends. Each milestone not started is `blocked` with `blocked_by`. It never waits forever with nothing running. | design §3, l.59-61 |
| Records: `changes` is a list of `{"change", "milestone_id", "detail"}`; `milestones` keeps launch order, joined milestones after. | design §3, l.63-66 |
| The id goes into `started` before the dispatch. | design §3, l.55-56; plan l.116 |
| Contract: `LiveBoardService(preflight, milestones: BoardMilestoneService, pause)`; `async run(pre, given, *, branch_prefix_of)` answers `{"entries", "order", "changes", "plan"}`. A `BaseException` that is not an `Exception` cancels every running milestone and propagates. | plan l.110-125 |
| Gates green after the card; at most about 300 lines and 10 files; `xarch where` before creating a file; no `#` comments; docstrings state the contract only; tests run real code wired by `bootstrap/` and fake only the edges; no wall-clock wait, the pause is scripted; temp files only through `tmp_path`/`tempfile`. | plan "Global constraints", l.19-37; repository `CLAUDE.md` |

#### 3. What exists and is used

- `BoardMilestoneService` (`unlit/modules/runs/application/services/board_milestone_service.py`):
  `dispatch(pre, card, given, slots) -> entry` runs one milestone and answers its entry; an `Exception` becomes an
  `escalated` entry, a `BaseException` that is not an `Exception` propagates. The module also exports `Pause` and
  `BLOCKER_POLL_SECONDS` (60.0). `LiveBoardService` imports both from there.
- `BoardPreflightService.reread(pre, *, branch_prefix_of, started) -> BoardReread` (synchronous). `BoardReread` has
  `plan: BoardPreflight` and `set_aside: dict[str, str]`.
- `board_plan_diff(old, new, started) -> list[dict[str, str]]` (`application/logic/board_plan_diff.py`, pure).
- `BoardPreflight` (`unlit/modules/runs/domain/preflight.py`): `root`, `base_branch`, `max_concurrent`, `levels`,
  `milestones` (level order), `prefixes`, `bases`, `levels_payload`, `adopted`.

The plan (l.102) says `BoardMilestoneService` holds a class `Running`. It does not: the running counter is still the
private `_Running` of `board_run_service.py`. `LiveBoardService` must not import a private name of another service
file. It waits with `asyncio.wait(..., return_when=FIRST_COMPLETED)` over its own running tasks and one pause task.

#### 4. Behavior

##### 4.1 Construction

`LiveBoardService(preflight: BoardPreflightService, milestones: BoardMilestoneService, pause: Pause)`. Construction
does nothing: no read, no task, no call.

##### 4.2 `async run(pre, given, *, branch_prefix_of) -> dict[str, Any]`

Inputs: `pre` is the launch plan (a `BoardPreflight`), `given` is the dict of run keyword arguments that
`dispatch` hands to each milestone run, and `branch_prefix_of` is passed to every `reread` unchanged.

State for one call: `plan` (starts as `pre`), `started` (ids, in start order), `entries` (id to entry), `changes`
(list), one `asyncio.Semaphore(pre.max_concurrent)` made once per call and passed to every `dispatch`, and the
running tasks.

**A pick** is, in this order:

1. `reread = await asyncio.to_thread(preflight.reread, plan, branch_prefix_of=branch_prefix_of, started=<started>)`.
   The re-read never runs on the event loop's thread.
2. `changes.extend(board_plan_diff(plan, reread.plan, <started>))`, then `plan = reread.plan`.
3. **Start.** For each card of `plan.milestones`, in order, that is startable: add its id to `started`, and only then
   create the task that awaits `milestones.dispatch(plan, card, given, slots)`. A card is startable when:
   - its id is not in `started`;
   - its id is not a key of `plan.adopted` (the adopted wait is A7; this card never dispatches an adopted milestone);
   - every one of its open blockers has an entry whose `status` is `done`.

   A blocker is **open** when its id is in `plan.milestones`, is a key of `reread.set_aside` (a milestone set
   aside stays a blocker, `reread` contract from A3), or is in `started` with no entry yet (it is running: its card
   may already read `done` on the board, so it has left `plan.milestones`, while its run has not returned). A blocker
   in none of these is not open and does not hold the card. A blocker id given twice counts once.

**The loop:**

1. Pick (pick 1, at launch).
2. If no task runs: end (§4.3).
3. Otherwise create one pause task, `pause(BLOCKER_POLL_SECONDS)`, and wait for the first of: any running task ends,
   or the pause task ends.
4. Every running task that has ended gives its entry: `entries[id] = task.result()`, and leaves the running set. A
   pause task still pending is cancelled. A task that raised a `BaseException` raises it here (§4.4).
5. Pick (pick 2 when a run ended, pick 3 when the pause ended), then go to 2.

So with nothing running the loop makes exactly one re-read, the pick right after the last run ended (or the launch
pick), and ends when that pick started nothing.

A started milestone is dispatched exactly once in the call, whatever the number of picks. A started milestone that
the board drops while it runs (canceled on the board) is not interrupted; its entry is kept when its run ends.

##### 4.3 The end and the answer

When the loop ends, each card of the last `plan.milestones` whose id is not in `started` gets, in plan order,
`entries[id] = {"milestone_id": id, "status": "blocked", "blocked_by": [open blockers without a done entry, in
blocked_by order, each once]}`. The answer is:

```python
{
    "entries": entries,
    "order": started + [the blocked ids, in plan order],
    "changes": changes,
    "plan": plan,
}
```

`order` lists the launch milestones first (they start at pick 1), then each joined milestone in the order it started,
then the blocked ones. A milestone set aside or frozen gets no entry in this card (A7 adds it with `"reason"`).

An empty board (`pre.milestones` empty and nothing added) answers `{"entries": {}, "order": [], "changes": [],
"plan": <the re-read plan>}` after one re-read.

##### 4.4 Errors

- A `BaseException` that is not an `Exception` (for example a milestone run raising `Killed`, a
  `KeyboardInterrupt`, or the `run` coroutine itself being cancelled): every running task and the pending pause task
  are cancelled, awaited to their end (`asyncio.gather(..., return_exceptions=True)`), and the original exception
  propagates unchanged. No answer is returned.
- An `Exception` from a milestone run never reaches the loop: `dispatch` makes it an `escalated` entry.
- An `Exception` raised by `reread` (`BoardError`, `DependencyCycleError`) is handled as in the first bullet in this
  card: running tasks are cancelled and it propagates. A7 replaces this with the frozen rule (design §3, l.50-51).
  No test of this card pins it.

#### 5. Tests

File: `tests/modules/runs/application/services/test_live_board_service.py`. Tier: **integration**, as
`xarch where` reports for that path (it mirrors `application/services/`). Each test builds the program with `wired`
(from `tests/modules/runs/application/wired.py`), so the board, the preflight and `reread` are the real code over the
real adapters; it edits the board with the program's own `added` and `marked`. Only edges are faked:

- the milestone run: a test `MilestoneRun` (the shape `recording()` uses in `test_board_run_service.py`) that logs
  `("run", id)` and its thread, may await an `asyncio.Event` gate per id, and answers a report such as
  `{"done": True}` (so the entry is `done`) or `{"escalated": True}`; or raises `Killed` from
  `tests/modules/runs/graph_works.py`. No agent runs;
- the pause: a scripted async function that yields to the loop (`for _ in range(YIELDS): await asyncio.sleep(0)`)
  until a condition holds, then optionally edits the board, and returns; or `endless` from `wired.py`. No wall clock.

The service is built directly:
`LiveBoardService(w.board_preflights(), BoardMilestoneService(fake_run, w.app.ports.runs.statuses, pause), pause)`,
and `pre` is `w.board_preflights().preflight(root=REPO, base_branch="main", branch_prefix_of=a_board_prefix)`.
The test may import `a_milestone`, `YIELDS` and `HANG_GUARD` from `test_board_run_service.py` (allowed: test code may
import from `tests/modules/runs/`), or copy them.

| Test | What it proves | Why this tier |
| --- | --- | --- |
| `test_a_milestone_added_while_another_runs_joins_and_runs` | Board has M1. M1 is gated. The scripted pause waits until M1 is in the log, adds M2 with `added`, and returns; a later pause opens M1's gate. The answer has `order == [M1, M2]`, both entries `done`, and `changes` holds `{"change": "joined", "milestone_id": M2, "detail": ""}`. | The join depends on the real `reread` seeing a card the real CLI added. |
| `test_a_not_started_milestone_canceled_meanwhile_is_never_run` | Board has M1 and M2 blocked by M1. M1 is gated. The pause cancels M2 with `marked(w, "Milestone 2", "canceled")` and returns; then M1 is released. M2 is never in the run log, has no entry, is not in `order`, and `changes` holds `{"change": "dropped", "milestone_id": M2, "detail": ""}`. | The drop depends on the real board status read back by the real `reread`. |
| `test_the_reread_runs_off_the_loop_while_a_milestone_runs` | `preflight` is a thin subclass of the real `BoardPreflightService` whose `reread` notes `threading.get_ident()` and delegates. While M1 is gated the pause wakes once. Every noted thread differs from the loop's thread, and at least one re-read happened while M1 was running (noted between M1's start and its end). | Thread identity is observable only with the real loop and real `to_thread`. |
| `test_a_started_milestone_is_dispatched_once` | M1 is gated; the pause returns several times (three wakes) before it opens the gate. The run log holds `("run", M1)` exactly once, and the re-read count is the wakes plus the launch pick plus the pick after M1 ended. | Proves `started` is set before dispatch across real re-reads that still list M1 as open. |
| `test_with_nothing_running_and_nothing_to_start_the_loop_ends_blocked` | Table, one `id` per row. Row `blocker_not_done`: M1 answers `{"escalated": True}`, M2 blocked by M1, pause `endless`; the call returns (no hang, guarded by `HANG_GUARD` through `asyncio.wait_for` only as a test guard, never asserted on) with `entries[M2] == {"milestone_id": M2, "status": "blocked", "blocked_by": [M1]}` and `order == [M1, M2]`. Row `empty_board`: no milestone; answer `entries == {}`, `order == []`, `changes == []`. | The end rule over a real board plan; the table follows the use-case-test shape. |
| `test_a_base_exception_ends_the_loop_and_propagates` | M1 and M2 independent. M2 is gated and never released; M1 raises `Killed`. `pytest.raises(Killed)` catches the same instance, and M2's run was cancelled (its fake run observed `asyncio.CancelledError`). | The cancel-and-propagate path needs real tasks on a real loop. |

Run in steps: `uv run pytest -q tests/modules/runs/application/services/test_live_board_service.py`, plus
`uv run ruff check` and `uv run xarch check --strict`. The verify step runs the full gate.

No existing test changes in this card: no existing contract changes (CARRY RULE: none applies).

#### 6. Out of scope

- **A6:** the landed re-read of a blocker that did not end `done`, edges added or removed meanwhile, the base of a
  dependent of a merged blocker, and the test that every milestone shares one semaphore. (This card already passes
  one semaphore per call and the current plan to `dispatch`; A6 pins those with tests.)
- **A7:** `set_aside` and `frozen` changes and their comments, `"reason"` on blocked entries, the adopted wait (launch
  or re-read), the dispatch race (`ClaimedError` by the milestone's own run), and the handling of an `Exception`
  from `reread`.
- **A8:** wiring into `BoardRunService.engine`, `DetachBoardService`, `unlit/bootstrap/app.py` and
  `tests/modules/runs/application/wired.py`; the payload shape `{"ok", "board", "levels", "milestones", "changes"}`.
- **Phase 2:** any change inside a started milestone (design §8).
- No change to `board_run_service.py`, `board_milestone_service.py`, `board_preflight_service.py` or any existing test.

#### 7. Files

- Create `unlit/modules/runs/application/services/live_board_service.py` (about 110 lines).
- Create `tests/modules/runs/application/services/test_live_board_service.py` (about 170 lines).

#### 8. Review focus (for the planner)

1. A milestone added *and* blocked by a milestone that is running: it must wait until that one has a `done` entry,
   not start at the pick that first sees it. Cover with a row or assertion in the join test.
2. Two runs ending in the same wake: both entries are recorded before the next pick.
3. A started milestone dropped from the board while it runs: its entry is still recorded and it stays in `order`.
4. The pause task left pending when a run ends first must be cancelled, so no stray pause runs after `run` returns.
5. A blocker set aside by `reread` still holds its dependent (it is open), so the dependent is blocked, not run.
6. A blocker that is running but whose card already left the board's open set (closed by its own roll-up) still holds
   its dependent until its entry exists and is `done`.

---

## Global Constraints

- Gates, all green after every task: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`. In
  implement and review steps run only the named test file, ruff and xarch (STEP LIMIT above); the verify step runs
  the gate.
- A card changes at most about 300 lines of code and tests and about 10 files (`unlit plan check`, rule SIZE).
- Run `uv run xarch where <path>` before creating a file (both paths of this plan were checked: the service is
  `application/services/` of module `runs`, the test is the integration tier mirroring it).
- No `#` comments in `unlit/` or `tests/` (tool directives like `# noqa` stay). Docstrings state the contract only.
- Tests run real code wired by `bootstrap/` (`wired`, `added`, `marked` in `tests/modules/runs/application/wired.py`);
  only edges are faked: the milestone run and the pause. No wall-clock wait: the pause is scripted;
  `HANG_GUARD` with `asyncio.wait_for` is a test guard only, never asserted on.
- Temporary files only through `tmp_path` or `tempfile`. The recordings in `tests/recordings/` are never edited.
- No change to `board_run_service.py`, `board_milestone_service.py`, `board_preflight_service.py` or any existing test.
- `LiveBoardService` imports `Pause` and `BLOCKER_POLL_SECONDS` from `board_milestone_service`, and no private name of
  another service file.
- A test file never imports another test file (`xarch check --strict` refuses it): helpers of
  `test_board_run_service.py` are copied, not imported.
- Never use `pkill`, `killall` or `kill` with a pattern. Stop a stuck test with `timeout` (every test command below
  carries `timeout 600`).

## Review Focus

The spec's §8 names six inputs no table row of its §5 exercises; each has a test in the task that owns the code:

1. A milestone added *and* blocked by a milestone that is running waits for that one's `done` entry, not the pick that
   first sees it: row `blocked_by_the_running_one` of `test_a_milestone_added_while_another_runs_joins_and_runs`
   (Task 1).
2. Two runs ending in the same wake are both recorded before the next pick:
   `test_two_runs_ending_in_one_wake_are_both_recorded_before_the_next_pick` (Task 2).
3. A started milestone dropped from the board while it runs keeps its entry and its place in `order`:
   `test_a_started_milestone_canceled_on_the_board_keeps_its_entry` (Task 1).
4. The pause task left pending when a run ends first is cancelled and awaited before the next pick:
   `test_a_pause_left_pending_when_a_run_ends_is_cancelled_before_the_next_pick` (Task 2).
5. A blocker set aside by `reread` still holds its dependent, which ends `blocked`:
   `test_a_blocker_set_aside_by_the_reread_holds_its_dependent` (Task 1).
6. A running blocker whose card already left the open set (marked `done` on the board) still holds its dependent until
   its entry is `done`: `test_a_running_blocker_closed_on_the_board_holds_its_dependent_until_its_run_ends_done`
   (Task 1).

## File Structure

- Create `unlit/modules/runs/application/services/live_board_service.py`: `LiveBoardService` (the loop), the
  private functions `_held` (the open blockers of a pick) and `_waits_on` (the open blockers a card still waits on).
  About 105 lines.
- Create `tests/modules/runs/application/services/test_live_board_service.py`: the edge fakes (`Runs`, the milestone
  run; `acting`, the scripted pause; `Noting`, the real preflight that notes each re-read), the builders `live` and
  `ran`, the copied board helpers, and 11 tests (13 cases). About 330 lines.

Total about 440 lines in two files (checked by a dry run of this plan's code: 112 + 328). The spec estimated 280 for
its six tests; the five more come from its §8, and about 30 from helpers copied because a test may not import another
test file.

## Background the engineer needs

- `BoardMilestoneService.dispatch(pre, card, given, slots)` awaits the milestone run with `card.id`,
  `root=pre.root`, `base_branch=pre.bases[card.id]`, `branch_prefix=pre.prefixes[card.id]`, `slots=slots` and every key
  of `given`, and answers `{"milestone_id": card.id, "status": milestone_status(report), **report}`. A report
  `{"done": True}` gives status `done`; `{"escalated": True}` gives `escalated`. An `Exception` becomes an `escalated`
  entry; a `BaseException` that is not an `Exception` propagates.
- `BoardPreflightService.reread(pre, *, branch_prefix_of, started) -> BoardReread` is synchronous and reads the real
  board. `BoardReread.plan` is a `BoardPreflight`; `BoardReread.set_aside` maps refused fresh milestones to a reason.
  A milestone in `started` and in `pre.prefixes` is "kept": it is never judged again. A milestone whose card is no
  longer open (marked `done`, `canceled`, ...) is out of `plan.milestones`, kept or not. A dependent of a milestone set
  aside for its card shape keeps its edge and stays in the plan.
- `board_plan_diff(old, new, started)` answers `joined` / `edges` / `base` / `dropped` dicts and ignores ids in
  `started`.
- The fake milestone run never touches the board: a milestone whose fake run ended `done` is still open on the board,
  so later re-reads still list it (as kept). That is why a started id must never be started again.
- Every code block of this plan was run once as written (dry run, then removed): Task 1 gives `8 passed`, Task 2's
  tests before Step 5 give exactly the one failure named there, and after Step 5 `13 passed`, stable over repeated
  `-n 4` runs; ruff and `xarch check --strict` were clean.
- `asyncio.run` runs the loop on the calling thread, so the test's own `threading.get_ident()` is the loop's thread.
- A task that raises `Killed` (a `BaseException`, neither `KeyboardInterrupt` nor `SystemExit`) stores it as the task's
  exception; `task.result()` raises it again.

---

### Task 1: `LiveBoardService`: picks, join, drop, end

**Files:**
- Create: `unlit/modules/runs/application/services/live_board_service.py`
- Test: `tests/modules/runs/application/services/test_live_board_service.py` (create)

**Interfaces:**
- Consumes: `BoardPreflightService.reread(pre: BoardPreflight, *, branch_prefix_of: Callable[[CardNode], str],
  started: Collection[str]) -> BoardReread`; `BoardMilestoneService.dispatch(pre: BoardPreflight, card: CardNode,
  given: dict[str, Any], slots: asyncio.Semaphore) -> dict[str, Any]`; `board_plan_diff(old: BoardPreflight, new:
  BoardPreflight, started: Collection[str]) -> list[dict[str, str]]`; `Pause`, `BLOCKER_POLL_SECONDS` from
  `board_milestone_service`. From the tests: `SPREAD_UUIDS`, `CardSeed`, `Wired`, `added`, `endless`, `marked`, `wired`
  from `tests/modules/runs/application/wired.py`; `REPO` from `tests/fakes/edges.py`; `a_board_prefix` from
  `tests/modules/runs/builders.py`. `a_milestone`, `a_board`, `milestone`, `preflight`, `HANG_GUARD` and `YIELDS` are
  *copied* (trimmed) from `test_board_run_service.py`, because `xarch check --strict` refuses a test file that imports
  another test file.
- Produces: `LiveBoardService(preflight: BoardPreflightService, milestones: BoardMilestoneService, pause: Pause)` with
  `async run(pre: BoardPreflight, given: dict[str, Any], *, branch_prefix_of: Callable[[CardNode], str]) ->
  dict[str, Any]` answering `{"entries", "order", "changes", "plan"}`; private `_wake(running)`; module functions
  `_held(plan, set_aside, started, entries) -> set[str]` and `_waits_on(card, held, entries) -> list[str]`. In the
  test file: `a_milestone`, `a_board`, `milestone`, `preflight`, `Runs`, `acting`, `live`, `ran`, `done`, `GIVEN`,
  `Log`, `HANG_GUARD`, `YIELDS`, which Task 2 reuses.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/runs/application/services/test_live_board_service.py` with exactly this content:

```python
import asyncio
from collections.abc import Callable, Mapping, Sequence
from typing import Any

import pytest

from tests.fakes.edges import REPO
from tests.modules.runs.application.wired import SPREAD_UUIDS, CardSeed, Wired, added, endless, marked, wired
from tests.modules.runs.builders import a_board_prefix
from unlit.modules.runs.application.services.board_milestone_service import BoardMilestoneService, Pause
from unlit.modules.runs.application.services.board_preflight_service import BoardPreflightService
from unlit.modules.runs.application.services.live_board_service import LiveBoardService
from unlit.modules.runs.domain.preflight import BoardPreflight

HANG_GUARD = 30.0
"""Seconds after which a test that hangs fails; a guard only, never asserted on."""

YIELDS = 100_000
"""How often a scripted pause yields to the event loop, at most, while it waits for a milestone run to start."""

GIVEN: dict[str, Any] = {"commands": ["true"]}
"""The run keyword arguments every test hands to `run`."""

Log = list[tuple[str, str]]


def a_milestone(n: int, blocked_by: Sequence[int] = ()) -> list[CardSeed]:
    """`Milestone <n>`, blocked by `Milestone <each>` of `blocked_by`, with `Story <n>` and its one subtask."""
    return [
        CardSeed(f"Milestone {n}", blocked_by=[f"Milestone {each}" for each in blocked_by]),
        CardSeed(f"Story {n}", parent=f"Milestone {n}"),
        CardSeed(f"Story {n} subtask 1", parent=f"Story {n}"),
    ]


def a_board(*milestones: tuple[int, tuple[int, ...]]) -> Wired:
    """The program over `REPO` with `milestones` on its board, every card with its own short id; `REPO` is located."""
    w = wired(cards=[seed for n, blocked_by in milestones for seed in a_milestone(n, blocked_by)], uuids=SPREAD_UUIDS, initialized=True)
    w.app.ports.runs.records.locate(REPO)
    return w


def milestone(w: Wired, n: int) -> str:
    return w.ids[f"Milestone {n}"]


def preflight(w: Wired) -> BoardPreflight:
    """The real launch plan of `w`'s board."""
    return w.board_preflights().preflight(root=REPO, base_branch="main", branch_prefix_of=a_board_prefix)


class Runs:
    """The milestone-run edge. Each call notes `("run", id)` in `log`, awaits the id's gate when the id is one of
    `gated`, then raises the id's exception of `raises`, or notes `("end", id)` and answers the id's report of
    `reports` (`{"done": True}` by default). A call cancelled at its gate notes `("cancelled", id)` and re-raises."""

    def __init__(
        self,
        gated: Sequence[str] = (),
        reports: Mapping[str, dict[str, Any]] | None = None,
        raises: Mapping[str, BaseException] | None = None,
    ) -> None:
        self.log: Log = []
        self.gates = {card_id: asyncio.Event() for card_id in gated}
        self.reports = dict(reports or {})
        self.raises = dict(raises or {})

    async def __call__(self, card_id: str, **given: Any) -> dict[str, Any]:
        self.log.append(("run", card_id))
        if card_id in self.gates:
            try:
                await self.gates[card_id].wait()
            except asyncio.CancelledError:
                self.log.append(("cancelled", card_id))
                raise
        if card_id in self.raises:
            raise self.raises[card_id]
        self.log.append(("end", card_id))
        return self.reports.get(card_id, {"done": True})


def acting(runs: Runs, *actions: Callable[[], object]) -> Pause:
    """A pause whose `n`th call, for each of `actions`, yields to the loop until every gated id of `runs` has started
    (at most `YIELDS` times), runs `actions[n]` and returns; every later call opens every gate of `runs` and never ends
    on its own."""
    calls: list[float] = []

    async def pause(seconds: float) -> None:
        calls.append(seconds)
        n = len(calls) - 1
        if n >= len(actions):
            for gate in runs.gates.values():
                gate.set()
            await endless(seconds)
            return
        for _ in range(YIELDS):
            if all(("run", card_id) in runs.log for card_id in runs.gates):
                break
            await asyncio.sleep(0)
        actions[n]()

    return pause


def live(w: Wired, runs: Runs, pause: Pause, preflights: BoardPreflightService | None = None) -> LiveBoardService:
    """A `LiveBoardService` over `preflights` (`w.board_preflights()` when `None`) and a `BoardMilestoneService` running
    each milestone through `runs`, both pausing with `pause`."""
    reads = preflights if preflights is not None else w.board_preflights()
    return LiveBoardService(reads, BoardMilestoneService(runs, w.app.ports.runs.statuses, pause), pause)


def ran(service: LiveBoardService, pre: BoardPreflight) -> dict[str, Any]:
    """The answer of `service.run(pre, GIVEN, branch_prefix_of=a_board_prefix)` on a new event loop."""

    async def guarded() -> dict[str, Any]:
        return await asyncio.wait_for(service.run(pre, GIVEN, branch_prefix_of=a_board_prefix), HANG_GUARD)

    return asyncio.run(guarded())


def done(card_id: str) -> dict[str, Any]:
    """The entry `dispatch` gives a milestone whose run answered `{"done": True}`."""
    return {"milestone_id": card_id, "status": "done", "done": True}


@pytest.mark.parametrize("blocked_by, expected_log", [
    pytest.param((), lambda m1, m2: [("run", m1), ("run", m2), ("end", m2), ("end", m1)], id="independent"),
    pytest.param(
        (1,), lambda m1, m2: [("run", m1), ("end", m1), ("run", m2), ("end", m2)], id="blocked_by_the_running_one",
    ),
])
def test_a_milestone_added_while_another_runs_joins_and_runs(blocked_by, expected_log):
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    runs = Runs(gated=[m1])
    joined: dict[str, str] = {}
    pause = acting(runs, lambda: joined.update(added(w, a_milestone(2, blocked_by))))

    answer = ran(live(w, runs, pause), preflight(w))

    m2 = joined["Milestone 2"]
    assert (answer["order"], answer["entries"], answer["changes"], runs.log) == (
        [m1, m2], {m1: done(m1), m2: done(m2)}, [{"change": "joined", "milestone_id": m2, "detail": ""}],
        expected_log(m1, m2),
    )


def test_a_not_started_milestone_canceled_meanwhile_is_never_run():
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    runs = Runs(gated=[m1])

    answer = ran(live(w, runs, acting(runs, lambda: marked(w, "Milestone 2", "canceled"))), preflight(w))

    assert (runs.log, answer["entries"], answer["order"], answer["changes"]) == (
        [("run", m1), ("end", m1)], {m1: done(m1)}, [m1], [{"change": "dropped", "milestone_id": m2, "detail": ""}],
    )


def test_a_started_milestone_canceled_on_the_board_keeps_its_entry():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    runs = Runs(gated=[m1])

    answer = ran(live(w, runs, acting(runs, lambda: marked(w, "Milestone 1", "canceled"))), preflight(w))

    assert (runs.log, answer["order"], answer["entries"], answer["changes"], answer["plan"].milestones) == (
        [("run", m1), ("end", m1)], [m1], {m1: done(m1)}, [], [],
    )


def test_a_blocker_set_aside_by_the_reread_holds_its_dependent():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    runs = Runs(gated=[m1])
    joined: dict[str, str] = {}
    seeds = [*a_milestone(2), CardSeed("Story 2 deep card", parent="Story 2 subtask 1"), *a_milestone(3, (2,))]

    answer = ran(live(w, runs, acting(runs, lambda: joined.update(added(w, seeds)))), preflight(w))

    m2, m3 = joined["Milestone 2"], joined["Milestone 3"]
    assert (runs.log, answer["order"], answer["entries"]) == (
        [("run", m1), ("end", m1)], [m1, m3],
        {m1: done(m1), m3: {"milestone_id": m3, "status": "blocked", "blocked_by": [m2]}},
    )


def test_a_running_blocker_closed_on_the_board_holds_its_dependent_until_its_run_ends_done():
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    runs = Runs(gated=[m1])

    answer = ran(live(w, runs, acting(runs, lambda: marked(w, "Milestone 1", "done"))), preflight(w))

    assert (runs.log, answer["order"], answer["entries"]) == (
        [("run", m1), ("end", m1), ("run", m2), ("end", m2)], [m1, m2], {m1: done(m1), m2: done(m2)},
    )


@pytest.mark.parametrize("milestones, reports, expected", [
    pytest.param(
        ((1, ()), (2, (1,))), {1: {"escalated": True}},
        lambda m: (
            {
                m(1): {"milestone_id": m(1), "status": "escalated", "escalated": True},
                m(2): {"milestone_id": m(2), "status": "blocked", "blocked_by": [m(1)]},
            },
            [m(1), m(2)],
        ),
        id="blocker_not_done",
    ),
    pytest.param((), {}, lambda m: ({}, []), id="empty_board"),
])
def test_with_nothing_running_and_nothing_to_start_the_loop_ends_blocked(milestones, reports, expected):
    w = a_board(*milestones)
    runs = Runs(reports={milestone(w, n): report for n, report in reports.items()})

    answer = ran(live(w, runs, endless), preflight(w))

    assert (answer["entries"], answer["order"], answer["changes"]) == (
        *expected(lambda n: milestone(w, n)), [],
    )
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_live_board_service.py`
Expected: collection error, `ModuleNotFoundError: No module named
'unlit.modules.runs.application.services.live_board_service'`.

- [ ] **Step 3: Write the service**

Create `unlit/modules/runs/application/services/live_board_service.py` with exactly this content:

```python
import asyncio
from collections.abc import Callable, Collection, Mapping
from typing import Any

from unlit.modules.runs.application.logic.board_plan_diff import board_plan_diff
from unlit.modules.runs.application.services.board_milestone_service import (
    BLOCKER_POLL_SECONDS,
    BoardMilestoneService,
    Pause,
)
from unlit.modules.runs.application.services.board_preflight_service import BoardPreflightService
from unlit.modules.runs.domain.preflight import BoardPreflight
from unlit.modules.runs.domain.published import CardNode

Entries = dict[str, dict[str, Any]]
"""Each milestone's entry, keyed by milestone id."""


class LiveBoardService:
    """A board run as a loop that reads the board again at every pick: a milestone added meanwhile joins, one that left
    the board before it started is never run, and a started one runs to its end whatever the board says. The board is
    read only through `preflight.reread`, on a worker thread; each milestone runs through `milestones.dispatch`; every
    wait is `pause`. Construction does nothing."""

    def __init__(self, preflight: BoardPreflightService, milestones: BoardMilestoneService, pause: Pause) -> None:
        self._preflight = preflight
        self._milestones = milestones
        self._pause = pause

    async def run(
        self, pre: BoardPreflight, given: dict[str, Any], *, branch_prefix_of: Callable[[CardNode], str],
    ) -> dict[str, Any]:
        """Run the board `pre` plans, reading it again at every pick, and answer `{"entries", "order", "changes",
        "plan"}`.

        A pick re-reads the board with `preflight.reread` on a worker thread, given the current plan (`pre` at first),
        `branch_prefix_of` and the ids started so far; it appends `board_plan_diff` of the current and the new plan to
        `changes` and takes the new plan. Then it starts, in plan order, each milestone of the plan that is not started,
        not a key of `plan.adopted`, and whose every open blocker has a `done` entry; a blocker is open when it is in the
        plan, set aside by the re-read, or started with no entry yet, and an id given twice counts once. A milestone's id
        is noted as started before its dispatch, so each one is dispatched at most once per call, with the plan of its
        pick, `given` and the one semaphore of `pre.max_concurrent` made for the call. The first pick is at launch.
        While a milestone runs, the next pick comes when a run ends or `pause(BLOCKER_POLL_SECONDS)` ends, whichever
        comes first: every run that ended gives its entry and a pause still pending is cancelled and awaited before it.
        The loop ends at the first pick after which nothing runs. A started milestone the board drops is not
        interrupted.

        `entries` maps each started milestone to its dispatch entry and each milestone of the last plan not started to
        `{"milestone_id", "status": "blocked", "blocked_by"}`, its open blockers without a `done` entry, in `blocked_by`
        order, each once. `order` is the started ids in start order, then the blocked ids in plan order. `changes` holds
        every pick's changes in pick order and `plan` is the last plan.
        """
        slots = asyncio.Semaphore(pre.max_concurrent)
        plan = pre
        set_aside: Mapping[str, str] = {}
        started: list[str] = []
        entries: Entries = {}
        changes: list[dict[str, str]] = []
        running: dict[asyncio.Task[dict[str, Any]], str] = {}
        while True:
            reread = await asyncio.to_thread(
                self._preflight.reread, plan, branch_prefix_of=branch_prefix_of, started=tuple(started),
            )
            changes.extend(board_plan_diff(plan, reread.plan, started))
            plan, set_aside = reread.plan, reread.set_aside
            held = _held(plan, set_aside, started, entries)
            for card in plan.milestones:
                if card.id in started or card.id in plan.adopted or _waits_on(card, held, entries):
                    continue
                started.append(card.id)
                running[asyncio.create_task(self._milestones.dispatch(plan, card, given, slots))] = card.id
            if not running:
                break
            await self._wake(running)
            for task in [task for task in running if task.done()]:
                entries[running[task]] = task.result()
                del running[task]
        held = _held(plan, set_aside, started, entries)
        blocked = [card for card in plan.milestones if card.id not in started]
        for card in blocked:
            entries[card.id] = {"milestone_id": card.id, "status": "blocked", "blocked_by": _waits_on(card, held, entries)}
        return {"entries": entries, "order": [*started, *(card.id for card in blocked)], "changes": changes, "plan": plan}

    async def _wake(self, running: Collection[asyncio.Task[dict[str, Any]]]) -> None:
        pause = asyncio.ensure_future(self._pause(BLOCKER_POLL_SECONDS))
        try:
            await asyncio.wait({*running, pause}, return_when=asyncio.FIRST_COMPLETED)
        finally:
            pause.cancel()
            await asyncio.gather(pause, return_exceptions=True)


def _held(plan: BoardPreflight, set_aside: Mapping[str, str], started: Collection[str], entries: Entries) -> set[str]:
    return {card.id for card in plan.milestones} | set(set_aside) | {card_id for card_id in started if card_id not in entries}


def _waits_on(card: CardNode, held: Collection[str], entries: Entries) -> list[str]:
    return [
        blocker
        for blocker in dict.fromkeys(card.blocked_by)
        if blocker in held and entries.get(blocker, {}).get("status") != "done"
    ]
```

Notes for the engineer:
- `entries[running[task]] = task.result()` evaluates `task.result()` first; a task that raised leaves `running`
  unchanged (Task 2 relies on this to cancel the rest).
- `asyncio.ensure_future` (not `create_task`) because `Pause` is typed as returning an `Awaitable`, not a coroutine.
- The pause is cancelled *and awaited* in `_wake`, so no pause runs during the next pick or after `run` returns.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_live_board_service.py`
Expected: `8 passed` (the join test has two rows, the end-rule test two rows).

If `test_a_blocker_set_aside_by_the_reread_holds_its_dependent` fails because `Milestone 3` is missing from `order`,
check with a one-off print of the re-read inside a scratch test (not committed) whether the real `reread` set aside
`Milestone 2` with `CardShapeError`; the seed `CardSeed("Story 2 deep card", parent="Story 2 subtask 1")` is the
"deep card" shape that `test_board_preflight_service.py::test_a_dependent_of_a_milestone_set_aside_keeps_its_edge`
uses. Do not change the service to make it pass.

- [ ] **Step 5: Run ruff and xarch**

Run: `uv run ruff check unlit/modules/runs/application/services/live_board_service.py tests/modules/runs/application/services/test_live_board_service.py && uv run xarch check --strict`
Expected: `All checks passed!` from ruff and no finding from xarch. Fix what xarch reports by its `fix:` line.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/services/live_board_service.py tests/modules/runs/application/services/test_live_board_service.py
git commit -m "feat(runs): LiveBoardService re-reads the board at every pick

A milestone added meanwhile joins, one dropped before it started never
runs, and the loop ends blocked when nothing runs and nothing can start."
```

Add the same `Plan-Hash:` trailer the plan's `docs:` commit carries when the repository's hand commits carry one
(see `git log -3`).

---

### Task 2: the loop's concurrency: off-loop re-read, one dispatch, one wake, cancel and propagate

**Files:**
- Modify: `unlit/modules/runs/application/services/live_board_service.py` (the method `run`)
- Test: `tests/modules/runs/application/services/test_live_board_service.py` (imports, append `Noting`, `nothing` and
  five tests)

**Interfaces:**
- Consumes: everything Task 1 produced: `LiveBoardService`, and in the test file `Runs` (with `log`, `gates`),
  `acting(runs, *actions)`, `live(w, runs, pause, preflights=None)`, `ran(service, pre)`, `done(card_id)`, `GIVEN`,
  `Log`; `Killed` from `tests/modules/runs/graph_works.py`.
- Produces: the final `run`: an exception escaping a pick or a run cancels every running milestone, awaits them and
  propagates unchanged.

- [ ] **Step 1: Update the test file's imports**

Replace the import block at the top of `tests/modules/runs/application/services/test_live_board_service.py` (from
`import asyncio` down to `from unlit.modules.runs.domain.preflight import BoardPreflight`, just before
`HANG_GUARD = 30.0`) with:

```python
import asyncio
import threading
from collections.abc import Callable, Collection, Mapping, Sequence
from typing import Any

import pytest

from tests.fakes.edges import REPO
from tests.modules.runs.application.wired import SPREAD_UUIDS, CardSeed, Wired, added, endless, marked, wired
from tests.modules.runs.builders import a_board_prefix
from tests.modules.runs.graph_works import Killed
from unlit.modules.runs.application.services.board_milestone_service import BoardMilestoneService, Pause
from unlit.modules.runs.application.services.board_preflight_service import BoardPreflightService
from unlit.modules.runs.application.services.live_board_service import LiveBoardService
from unlit.modules.runs.domain.preflight import BoardPreflight, BoardReread
from unlit.modules.runs.domain.published import CardNode
```

- [ ] **Step 2: Add `Noting` and `nothing` after `done`**

Insert right after the function `done` (before the first test):

```python
class Noting(BoardPreflightService):
    """The real `BoardPreflightService` of `w`, whose `reread` notes its thread in `threads` and `("reread", "")` in
    `log`, then answers what the real `reread` answers."""

    def __init__(self, w: Wired, log: Log) -> None:
        ports = w.app.ports.runs
        super().__init__(ports.records, ports.board, ports.steps, w.fakes.clock)
        self.log = log
        self.threads: list[int] = []

    def reread(
        self, pre: BoardPreflight, *, branch_prefix_of: Callable[[CardNode], str], started: Collection[str],
    ) -> BoardReread:
        self.threads.append(threading.get_ident())
        self.log.append(("reread", ""))
        return super().reread(pre, branch_prefix_of=branch_prefix_of, started=started)


def nothing() -> None:
    """A pause action that changes nothing."""
```

- [ ] **Step 3: Append the five tests at the end of the file**

```python
def test_the_reread_runs_off_the_loop_while_a_milestone_runs():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    runs = Runs(gated=[m1])
    noting = Noting(w, runs.log)

    ran(live(w, runs, acting(runs, nothing), noting), preflight(w))

    loop = threading.get_ident()
    during = runs.log[runs.log.index(("run", m1)):runs.log.index(("end", m1))]
    assert (loop in noting.threads, len(noting.threads), ("reread", "") in during) == (False, 3, True)


def test_a_started_milestone_is_dispatched_once():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    runs = Runs(gated=[m1])
    noting = Noting(w, runs.log)

    answer = ran(live(w, runs, acting(runs, nothing, nothing, nothing), noting), preflight(w))

    assert (runs.log.count(("run", m1)), len(noting.threads), answer["order"], answer["entries"]) == (
        1, 3 + 1 + 1, [m1], {m1: done(m1)},
    )


def test_two_runs_ending_in_one_wake_are_both_recorded_before_the_next_pick():
    w = a_board((1, ()), (2, ()), (3, (2,)))
    m1, m2, m3 = (milestone(w, n) for n in (1, 2, 3))
    runs = Runs(gated=[m1, m2])
    noting = Noting(w, runs.log)

    answer = ran(live(w, runs, acting(runs), noting), preflight(w))

    assert (runs.log, answer["order"], answer["entries"]) == (
        [
            ("reread", ""), ("run", m1), ("run", m2), ("end", m1), ("end", m2),
            ("reread", ""), ("run", m3), ("end", m3), ("reread", ""),
        ],
        [m1, m2, m3], {m1: done(m1), m2: done(m2), m3: done(m3)},
    )


def test_a_pause_left_pending_when_a_run_ends_is_cancelled_before_the_next_pick():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    runs = Runs()
    noting = Noting(w, runs.log)

    async def pause(seconds: float) -> None:
        runs.log.append(("pause", "start"))
        try:
            await endless(seconds)
        except asyncio.CancelledError:
            runs.log.append(("pause", "cancelled"))
            raise

    answer = ran(live(w, runs, pause, noting), preflight(w))

    assert (runs.log, answer["order"]) == (
        [("reread", ""), ("run", m1), ("end", m1), ("pause", "start"), ("pause", "cancelled"), ("reread", "")], [m1],
    )


def test_a_base_exception_ends_the_loop_and_propagates():
    w = a_board((1, ()), (2, ()))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    killed = Killed()
    runs = Runs(gated=[m2], raises={m1: killed})
    service, pre = live(w, runs, endless), preflight(w)

    async def guarded() -> tuple[BaseException, Log]:
        with pytest.raises(Killed) as caught:
            await asyncio.wait_for(service.run(pre, GIVEN, branch_prefix_of=a_board_prefix), HANG_GUARD)
        return caught.value, list(runs.log)

    raised, log = asyncio.run(guarded())

    assert (raised is killed, log) == (True, [("run", m1), ("run", m2), ("cancelled", m2)])
```

Why each one discriminates:
- the thread test: `asyncio.run` runs the loop on the test's thread; three re-reads (launch, after the first pause,
  after M1 ended), the second noted between M1's start and end;
- the once test: the fake run never closes M1's card, so every re-read lists M1 again; a service that noted `started`
  only after the run would dispatch M1 at each of the five picks;
- the one-wake test: a service that took one ended run per wake would make four re-reads, the second before M2's entry,
  and M3 would wait one more pick;
- the pause test: the pause's cancellation lands before the next re-read only because `_wake` awaits it;
- the base-exception test: the log is read inside the loop right after the raise, before `asyncio.run`'s own shutdown
  cancels what is left, so `("cancelled", m2)` is there only if `run` cancelled M2 itself.

- [ ] **Step 4: Run the tests to verify the new base-exception test fails**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_live_board_service.py`
Expected: `1 failed, 12 passed`. The failure is `test_a_base_exception_ends_the_loop_and_propagates`: the log is
`[("run", m1), ("run", m2)]`, without `("cancelled", m2)`. The four other new tests pass already: they pin what Task 1
built (if one of them fails, fix the service per its docstring, not the test).

- [ ] **Step 5: Make `run` cancel the running milestones on any escaping exception**

In `unlit/modules/runs/application/services/live_board_service.py`, replace the whole method `run` (from
`    async def run(` down to its `return {...}` line) with:

```python
    async def run(
        self, pre: BoardPreflight, given: dict[str, Any], *, branch_prefix_of: Callable[[CardNode], str],
    ) -> dict[str, Any]:
        """Run the board `pre` plans, reading it again at every pick, and answer `{"entries", "order", "changes",
        "plan"}`.

        A pick re-reads the board with `preflight.reread` on a worker thread, given the current plan (`pre` at first),
        `branch_prefix_of` and the ids started so far; it appends `board_plan_diff` of the current and the new plan to
        `changes` and takes the new plan. Then it starts, in plan order, each milestone of the plan that is not started,
        not a key of `plan.adopted`, and whose every open blocker has a `done` entry; a blocker is open when it is in the
        plan, set aside by the re-read, or started with no entry yet, and an id given twice counts once. A milestone's id
        is noted as started before its dispatch, so each one is dispatched at most once per call, with the plan of its
        pick, `given` and the one semaphore of `pre.max_concurrent` made for the call. The first pick is at launch.
        While a milestone runs, the next pick comes when a run ends or `pause(BLOCKER_POLL_SECONDS)` ends, whichever
        comes first: every run that ended gives its entry and a pause still pending is cancelled and awaited before it.
        The loop ends at the first pick after which nothing runs. A started milestone the board drops is not
        interrupted.

        `entries` maps each started milestone to its dispatch entry and each milestone of the last plan not started to
        `{"milestone_id", "status": "blocked", "blocked_by"}`, its open blockers without a `done` entry, in `blocked_by`
        order, each once. `order` is the started ids in start order, then the blocked ids in plan order. `changes` holds
        every pick's changes in pick order and `plan` is the last plan.

        An exception that escapes a pick or a run (a `BaseException` that is not an `Exception` from a milestone run,
        the call itself being cancelled, or a refusal `reread` raises) cancels every running milestone and the pending
        pause, awaits their end and propagates unchanged; nothing is answered.
        """
        slots = asyncio.Semaphore(pre.max_concurrent)
        plan = pre
        set_aside: Mapping[str, str] = {}
        started: list[str] = []
        entries: Entries = {}
        changes: list[dict[str, str]] = []
        running: dict[asyncio.Task[dict[str, Any]], str] = {}
        try:
            while True:
                reread = await asyncio.to_thread(
                    self._preflight.reread, plan, branch_prefix_of=branch_prefix_of, started=tuple(started),
                )
                changes.extend(board_plan_diff(plan, reread.plan, started))
                plan, set_aside = reread.plan, reread.set_aside
                held = _held(plan, set_aside, started, entries)
                for card in plan.milestones:
                    if card.id in started or card.id in plan.adopted or _waits_on(card, held, entries):
                        continue
                    started.append(card.id)
                    running[asyncio.create_task(self._milestones.dispatch(plan, card, given, slots))] = card.id
                if not running:
                    break
                await self._wake(running)
                for task in [task for task in running if task.done()]:
                    entries[running[task]] = task.result()
                    del running[task]
        except BaseException:
            for task in running:
                task.cancel()
            await asyncio.gather(*running, return_exceptions=True)
            raise
        held = _held(plan, set_aside, started, entries)
        blocked = [card for card in plan.milestones if card.id not in started]
        for card in blocked:
            entries[card.id] = {"milestone_id": card.id, "status": "blocked", "blocked_by": _waits_on(card, held, entries)}
        return {"entries": entries, "order": [*started, *(card.id for card in blocked)], "changes": changes, "plan": plan}
```

`_wake` and the two module functions stay as Task 1 wrote them. The pending pause is covered by `_wake`'s `finally`,
which runs when the exception leaves `asyncio.wait` (a cancellation of `run`) before this `except` does.

- [ ] **Step 6: Run the tests to verify they all pass**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_live_board_service.py`
Expected: `13 passed`.

- [ ] **Step 7: Run ruff and xarch**

Run: `uv run ruff check unlit/modules/runs/application/services/live_board_service.py tests/modules/runs/application/services/test_live_board_service.py && uv run xarch check --strict`
Expected: `All checks passed!` from ruff and no finding from xarch.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runs/application/services/live_board_service.py tests/modules/runs/application/services/test_live_board_service.py
git commit -m "feat(runs): LiveBoardService cancels its running milestones on a BaseException

Pins too that the re-read runs off the loop, a started milestone is
dispatched once, two runs ending in one wake are both recorded, and a
pending pause is cancelled before the next pick."
```

Add the same `Plan-Hash:` trailer the plan's `docs:` commit carries when the repository's hand commits carry one.

---

## Self-review against the spec

- §4.1 construction does nothing: `__init__` only stores its three arguments (Task 1, Step 3).
- §4.2 pick order (to_thread re-read, diff then plan, start with `started` before dispatch, startable rule with
  adopted excluded and the three kinds of open blocker, a blocker id given twice once via `dict.fromkeys`): Task 1
  Step 3; pinned by the join (both rows), cancel, set-aside, closed-blocker tests and Task 2's thread and once tests.
- §4.2 loop (pause task per wait, every ended task gives its entry, pending pause cancelled, pick, end when nothing
  runs): `_wake` and the loop in Task 1; pinned by the one-wake and pause tests in Task 2.
- §4.2 a started milestone dropped while running is not interrupted and keeps its entry:
  `test_a_started_milestone_canceled_on_the_board_keeps_its_entry`.
- §4.3 blocked entries, `order`, `changes`, `plan`, the empty board: the end-rule table (rows `blocker_not_done`,
  `empty_board`) and the set-aside test.
- §4.4 `BaseException` cancels and propagates: Task 2 Step 5, `test_a_base_exception_ends_the_loop_and_propagates`.
  The `reread` refusal takes the same path and has no test (spec: "No test of this card pins it"). An `Exception` from
  a run never reaches the loop because `dispatch` makes it an entry (unchanged code).
- §5 six named tests: all present with the spec's names; the end-rule test is a table with ids `blocker_not_done` and
  `empty_board`. The service is built directly as §5 says (`live`), `pre` comes from the real preflight.
- §6 out of scope: no change to existing services, tests, `wired.py` or `bootstrap/`; no `set_aside`/`frozen`
  changes, no `"reason"`, no adopted wait (adopted milestones are only never dispatched).
- §8 review focus: each of the six items has a test (see Review Focus above).
- Placeholders: none; every code step carries the full code.
- Names: `Runs`, `acting`, `live`, `ran`, `done`, `Noting`, `nothing`, `GIVEN`, `Log`, `_held`, `_waits_on`, `_wake`
  are used with the same signatures in both tasks.
- Size: about 440 lines in two files, over the spec's estimate of 280 and over the about-300 card rule, because of the
  five §8 tests and the copied helpers; under `MAX_FILES`. If the reviewer holds the card to 300, Task 2 is the split
  point: it is green on its own after Task 1.
<!-- task-pipeline: validated -->
