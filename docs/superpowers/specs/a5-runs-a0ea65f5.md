# A5: runs: `LiveBoardService`, join, drop, end

Card `a0ea65f5`, plan task A5 (Milestone 1, Story A, the board loop). Parent design:
`docs/superpowers/specs/2026-12-26-live-board-design.md` on branch `docs/live-board-spec` (cited below as "design",
by section and line), and its plan `docs/superpowers/plans/2026-12-26-live-board.md` (cited as "plan", by line). Read
both with `git show docs/live-board-spec:<path>`; they are not in the working tree.

## 1. Goal

A new service, `LiveBoardService`, runs a board of milestones as a loop that re-reads the board at every scheduling
pick. A milestone added while another runs joins and runs. A milestone canceled before it started is never run. The
loop ends when nothing runs and nothing can start. It never interrupts a milestone that started.

This card builds the loop alone. Nothing calls it yet: A8 wires it into `BoardRunService.engine` (plan l.163-173).

## 2. Inherited constraints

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

## 3. What exists and is used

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

## 4. Behavior

### 4.1 Construction

`LiveBoardService(preflight: BoardPreflightService, milestones: BoardMilestoneService, pause: Pause)`. Construction
does nothing: no read, no task, no call.

### 4.2 `async run(pre, given, *, branch_prefix_of) -> dict[str, Any]`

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

### 4.3 The end and the answer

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

### 4.4 Errors

- A `BaseException` that is not an `Exception` (for example a milestone run raising `Killed`, a
  `KeyboardInterrupt`, or the `run` coroutine itself being cancelled): every running task and the pending pause task
  are cancelled, awaited to their end (`asyncio.gather(..., return_exceptions=True)`), and the original exception
  propagates unchanged. No answer is returned.
- An `Exception` from a milestone run never reaches the loop: `dispatch` makes it an `escalated` entry.
- An `Exception` raised by `reread` (`BoardError`, `DependencyCycleError`) is handled as in the first bullet in this
  card: running tasks are cancelled and it propagates. A7 replaces this with the frozen rule (design §3, l.50-51).
  No test of this card pins it.

## 5. Tests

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

## 6. Out of scope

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

## 7. Files

- Create `unlit/modules/runs/application/services/live_board_service.py` (about 110 lines).
- Create `tests/modules/runs/application/services/test_live_board_service.py` (about 170 lines).

## 8. Review focus (for the planner)

1. A milestone added *and* blocked by a milestone that is running: it must wait until that one has a `done` entry,
   not start at the pick that first sees it. Cover with a row or assertion in the join test.
2. Two runs ending in the same wake: both entries are recorded before the next pick.
3. A started milestone dropped from the board while it runs: its entry is still recorded and it stays in `order`.
4. The pause task left pending when a run ends first must be cancelled, so no stray pause runs after `run` returns.
5. A blocker set aside by `reread` still holds its dependent (it is open), so the dependent is blocked, not run.
6. A blocker that is running but whose card already left the board's open set (closed by its own roll-up) still holds
   its dependent until its entry exists and is `done`.
