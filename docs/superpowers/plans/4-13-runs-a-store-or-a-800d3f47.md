# 4.13 runs: a store or a board that refuses while a round is prepared is waited for

Card `800d3f47`, milestone live-board-3, plan key `live-board-3/replan-prepare`. Plan card 4.12 of
`docs/superpowers/plans/2026-12-28-live-board-3.md` (branch `docs/live-board-3-spec`, l.726-760). It comes after card
4.12 `4b185122` (merged at `44c0f3e8`/`5a855189`), whose steps it moves.

Parent design: `docs/superpowers/specs/2026-12-28-live-board-3-design.md` on branch `docs/live-board-3-spec` (read
with `git show docs/live-board-3-spec:<path>`). Line numbers below are of that file.

## Goal

A store or a board lock that is busy for a moment between two rounds of a milestone run that plans again is waited
for like a board that cannot be planned: told, counted, paused on and read again. It never ends the run with no
report.

## Inherited constraints

| Constraint | Source |
|---|---|
| `R-CLAIMS`: when a replan is accepted the run's claims become those of the new plan and of the cards it took, in one step under its lease. | design l.222 |
| `R-WAIT`: while the board cannot be planned no new card starts; the reason is recorded and commented once per distinct refusal; read again every `BLOCKER_POLL_SECONDS`; after `BOARD_WAIT_POLLS` reads with one refusal or `BOARD_WAIT_LIMIT` in all the replan gives up. | design l.223 |
| `R-CONTROL`: the lease, the heartbeat and the control window are never interrupted by a replan; the run row stays `started` from start to end. | design l.224 |
| A refused read raises `BoardError`, `CensusOrderError`, `DependencyCycleError`, `CardShapeError`, `StoryBlockedError`, `ClaimedError`, `NotResumableError`, `WorkflowStepError`, `RecordsRefusedError` or `BoardLockError` of `runs`. Any other exception propagates. | design D4 l.367-370 |
| The read covers the steps that prepare the next round (marks, stories opened again, plan rows, re-roll); one of those errors raised there is a refused read and the next read plans, swaps and prepares again. Every step writes what it would write a second time. | design D4 l.372-374 |
| `replan(pre, watch, stop, poster, *, accepted, prepare, waited, commands, allow_no_verification)` is the final signature; `prepare` is the engine's and makes the board and rows ready for the plan it is given. | design §6.2 l.569-572; plan rules l.75-76 |
| Step 5: `prepare(new)` inside `board.write_lock(pre.root)`, the lock taken and the call made in one `waited` call, so on one thread. Step 6: the notice `board_replan`, then `watch.replanned`, then the answer. A refused read from any of steps 2 to 5 makes every step again at the next read. | design §6.2 l.582-586 |
| The engine's `prepare` does `_board_caught_up(new)`, `record_plan`, `reroll_stale_stories`; the warnings of each step are kept as the step returns them; each text of `new.warnings` the run has not met is one `board_fault_known` notice, kept once. Rows in force: earlier rows with the new rows over them; levels in force: `carried_levels`. | design §6.2 l.600-605 |
| Without the outer lock a refused lock reaches the engine as `workflow`'s own error, which `runs` cannot name. A newer plan swaps the claims to it; rows of a replaced plan are `pending` rows of cards not started. | design §6.3 l.655-663 |

Where the design or the plan differs from the card, the card is right.

## Behavior

### B1. `ReplanService.replan` takes `prepare` and calls it under the board's write lock

File: `unlit/modules/runs/application/services/replan_service.py`.

- Signature, final: `replan(pre, watch, stop, poster, *, accepted, prepare, waited, commands, allow_no_verification)`
  with `prepare: Callable[[MilestonePreflight], None]`, placed between `accepted` and `waited`.
- One read that plans again (the pick did not answer `True`, the preflight answered, the swap succeeded) then does,
  in this order:
  1. builds the answer: `dataclasses.replace(pre, milestone_card=…, plan=…, levels=…, tips=…, warnings=…` of the new
     preflight`, keys=<swapped keys>)`, exactly the object today's `_adopt` returns;
  2. in exactly one `waited` call, enters `board.write_lock(pre.root)` and, inside it, calls `prepare(answer)`; so the
     lock is taken and every write of `prepare` is made on one worker thread;
  3. only when that call returned: the `board_replan` notice through `waited`, then `watch.replanned(...)`, then the
     answer is returned. The object returned is the very object `prepare` was handed (`is`).
- `prepare` is never called for a read that answers `pre` (nothing to plan), for a refused pick, preflight or swap, or
  after a stop was requested.
- `BoardLockError` of `runs` (`unlit/modules/runs/domain/errors.py:61`) joins the refused errors. A `BoardLockError`,
  `BoardError`, `RecordsRefusedError` or `WorkflowStepError` (or a subclass) raised by `write_lock` on entry or by
  `prepare` is a refused read like any other:
  - its text is `refusal_text(error)`; for a `BoardLockError` that is `BoardLockError: <the lock's message>`;
  - it is told (one `board_change_refused` notice and one `compose_board_refused` comment, in one `waited` call) when
    its text is not yet told in this call; counted toward `BOARD_WAIT_POLLS` and `BOARD_WAIT_LIMIT`; then
    `pause(BLOCKER_POLL_SECONDS)`, or `PlanRefused(text)` at the limit;
  - no `board_replan` notice is written and `watch.replanned` is not called for it; `watch.asked` stays true, so the
    next read makes the preflight, the swap and the preparation again;
  - the claims swapped by that read stay swapped; the next read swaps again to its own plan's keys.
- Any other exception of `prepare` (for example `LeaseLostError`, `ValueError`, `workflow`'s own `BoardLockError`
  raised by a lock lost in the middle) propagates unchanged and ends the call, with no notice and no
  `watch.replanned`. `asyncio.CancelledError` is never caught; a cancellation while `prepare` runs waits for the
  `waited` call to end, then propagates.
- When the board changed between two reads, each read plans from the board as it is then: the plan swapped, prepared
  and answered is the newer one. Rows an older, refused preparation wrote stay in the store as `pending` rows; nothing
  deletes them.
- Docstrings: the class docstring names the preparation among its writes (made by `prepare`, under the board's write
  lock, through `waited`); the `replan` docstring states `prepare`, steps 1-3 above, `BoardLockError` in the refused
  list, and that a refused preparation is read, swapped and prepared again at the next read.

### B2. The engine hands its preparation as `prepare`

File: `unlit/modules/runs/application/services/milestone_engine_service.py`, `_supervised` (l.329-383 today).

- The engine passes to `replans.replan(...)` a `prepare` that, given the answer preflight `new`, runs on the thread it
  is called on (already the worker thread, under the lock), in this order, each result taken into the engine's state as
  that step returns:
  1. `self._board_caught_up(new)`: its warnings appended to the round's `warnings`;
  2. `self._plans.record_plan(new.levels, root=new.root, branch_prefix=new.branch_prefix)`: its rows kept as the rows
     of the latest preparation (replacing any rows an earlier, refused preparation of this replan kept);
  3. `self._upkeep.reroll_stale_stories(new.plan.stories, new.root)`: its warnings appended;
  4. the faults: each text of `dict.fromkeys(new.warnings)` not in `known`, recorded by `_tell_known`, then added to
     `known` and appended to `warnings`.
- These steps run nowhere else: after `replan` answers a new preflight the engine no longer calls them, and no longer
  wraps each in `_to_completion`. It then only sets `rows = _rows_over(rows, <rows of the latest preparation>)`,
  `carried = carried_levels(carried, new.levels)` and `pre = new`.
- A preparation refused at a later step and made again keeps the warnings of the earlier steps of the refused attempt;
  the repeat of a step already done writes the same thing and answers no new warning (a mark already written is not
  written again, so `re-applied the mark …` is in the report once).
- The rows in force after a replan are the earlier rounds' rows with the rows of the answered plan's preparation over
  them. Rows of a refused attempt for an older plan are not in force.
- Answers `pre`, `None` and `PlanRefused` end the loop as today, with nothing more written.
- The `run` docstring (l.204-263) is updated: the steps of a new preflight run inside the replan, on one worker thread
  under the board's write lock; a `BoardLockError`, `BoardError`, `RecordsRefusedError` or `WorkflowStepError` of any
  of them is a refused read waited for, and the newer plan is the one prepared and answered; the warnings order is
  unchanged. The sentence on exceptions that propagate no longer lists those four refusals for the preparation steps.

### B3. What does not change

- `MilestoneEngineService.recorded` (the first preparation, at the start) is not changed: a refusal there propagates
  as today (`test_a_board_lock_refused_at_the_story_write_propagates_with_the_run_row_kept_and_no_plan_rows` stays
  green).
- No new field, table, event kind, run status, command, option or exit code. `ReplanService.__init__` and
  `tests/modules/runs/application/wired.py`'s `w.replans(pause)` keep their arguments. Nothing in `bootstrap/`.
- The preparation takes no other `ProcessLock` (no git refresh, no repository lock): `MarkRepairService.repair`,
  `RepositoryUpkeepService.reopen_stories`/`reroll_stale_stories` and `PlanRecordService.record_plan` take only the
  board's lock, re-entrantly, through `steps.set_card_status`, and the store.

## Tests

All in the two named files; tier: `tests/modules/runs/application/services/` (application tier: real services wired
as `bootstrap/` wires them, real store, real board, real git in the sandbox; only the agent, clock and pause are
faked). Each refusal is made by a real condition: the store busy because a `sqlite3` connection of the test's own
(`isolation_level=None`) holds `BEGIN IMMEDIATE` on `w.app.settings.data_dir / "runs.db"`, as
`test_a_refusal_the_store_could_not_take_is_told_at_the_next_read` does (l.802); the board's lock refused by
`board_lock_refused(w)` of `milestone_program.py` (l.304), lifted by `board_lock().rmdir()`.

Existing callers of `replan` (`replan_of` l.139 and the direct calls at l.374, l.481, l.563 of
`test_replan_service.py`) pass a `prepare`; `replan_of` gains `prepare: Callable[[MilestonePreflight], None] =
lambda _new: None`. No existing assertion is edited.

### In `test_milestone_engine_service.py` (whole-run behaviour of the engine's own `prepare`)

The wait between reads is a scripted coroutine given to `w.replans(pause)`: it appends the seconds asked and calls
the lift for that pause number, never sleeping.

1. `test_a_busy_store_while_the_plan_is_recorded_is_waited_for_and_the_run_goes_on`. Board `a_story("A", "a1",
   "a2")` plus a second story; while `a1` is implemented a card joins (`joined`). The store is made busy at the first
   `records.record_story` of the replan's preparation only: the program's `records.reclaim` (called only by the replan's
   swap) is wrapped once, and after the real call it arms a one-shot wrapper of `records.record_story` that takes the
   store's lock, calls the real method, and lets the lock go when that call has raised. Do not arm it from the agent's
   effect: the lanes still write story rows after the effect. Asserts: the run ends `done`
   (`run_rows(w)[-1] == "done"`); the added card's phases appear once each (`phases(w)`); exactly one
   `board_change_refused` notice and one `board_replan` notice; one pause of `60.0`.
2. `test_a_board_lock_held_while_a_round_is_prepared_is_waited_for_and_the_mark_is_written`. While `b1` is
   implemented `a1` is set back to `in_progress` and `b2` joins; `board_lock_refused(w)` is called after the swap of
   the replan (the program's `records.reclaim` wrapped once, calling it after the real call), the first pause lifts
   it. Asserts: the `board_change_refused` notice's text is `BoardLockError: ` followed by the lock's message
   (`[Errno 21] Is a directory: '<board_lock()>'`); the run ends `done` and no `RuntimeError` leaves `drive`;
   `w.statuses()["a1"] == "done"`; `b2` is launched once.
3. `test_a_mark_repaired_before_the_plan_rows_were_refused_is_warned_of_once`. As 2, but the board stays free and
   the store is busy at the first `record_story` after the mark repair wrote `done` on `a1` (armed by wrapping the
   program's `steps.set_card_status` after the real call for `a1`). Asserts: the report's `warnings` hold
   `re-applied the mark 'done' on <a1>: the board said 'in_progress'` exactly once; one `board_change_refused` notice;
   the run ends `done`.

### In `test_replan_service.py` (the service's contract with a `prepare` of the test's own)

4. `test_after_a_refused_preparation_the_claims_are_those_of_the_plan_that_was_answered`. Inside
   `w.engine().recorded(pre)`: a card joins (`with_a3`); the `prepare` records the plan through a real
   `PlanRecordService(w.app.ports.runs.records)` and appends the preflight it was handed; at the first call the store
   is held busy for its first `record_story` only. The first pause deletes the joined card and adds another
   (`deleted`, `added`). Asserts: the answer is a `MilestonePreflight` whose plan holds the second card and not the
   first; `prepare` was handed two preflights and the last `is` the answer; the run's claim keys in `claims(w)` equal
   `set(answer.keys)`, the deleted card's claim key is absent and the new card's present; one `board_change_refused`
   and one `board_replan` notice.
5. `test_a_preparation_never_possible_answers_refused_after_thirty_reads`. Inside `w.engine().recorded(pre)`: a card
   joins, then `board_lock_refused(w)`; `replan_of(w, pre, pause=Pauses(), prepare=<appends to a list>)`; the lock is
   lifted before the block ends. Asserts: the answer is `PlanRefused(text)` with `text` starting `BoardLockError: `;
   29 pauses of `60.0`; `prepare` never called (refused on entry); one `board_change_refused` notice; no
   `board_replan` notice.

## Review Focus (for the planner)

- A `WorkflowStepError` or `BoardError` raised inside `prepare` (not only on entry) is a refused read: pin with a
  `test_replan_service.py` test whose `prepare` raises the real error of a refused board write, or fold into test 4's
  assertions.
- A refused preparation followed by a stop request during the pause answers `None` and calls `prepare` no more.
- A `prepare` that raises an error outside the refused list (e.g. `ValueError`) propagates, with no notice and
  `watch.replanned` not called.
- Faults (`board_fault_known`) are told once even when the preparation that told them is followed by a refusal of a
  later attempt (faults are the last step; keep `known` updated as `_tell_known` returns).
- `recorded` keeps propagating refusals at the start (existing test, l.1471).

## Out of scope

- The report and run row of a run whose replan gave up (`PlanRefused` → `escalated`): card 4.14.
- Wiring `ReplanService` into `bootstrap/`: card 4.17.
- Any change to `milestone_preflight_service.py`, `models.py`, `runstore/domain/` or the files the card forbids.

## Stop conditions

Stop and say so if a preparation step is found that does not write the same thing a second time, or one that takes
another `ProcessLock` (`LockOrderError`); or if `git diff -M --numstat` (plans and specs not counted) passes 400 lines.
A natural split: B1 with tests 4 and 5, then B2 with tests 1-3.

---

# 4.13 runs: a refused preparation is waited for — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A store or a board lock that refuses while the next round of a replanning milestone run is prepared is a refused read the replan waits for (told, counted, paused on, read again), never an exception that ends the run with no report.

**Architecture:** `ReplanService.replan` gains `prepare: Callable[[MilestonePreflight], None]`. After a read's swap it builds the answer, then in one `waited` call enters `board.write_lock(pre.root)` and calls `prepare(answer)` inside it; the four refusals of that call join the refused-read path. `MilestoneEngineService._supervised` moves its four preparation steps (marks and reopened stories, plan rows, re-roll, fault notices) into a closure it hands as `prepare`, and after the answer only merges rows and levels.

**Tech Stack:** Python 3.13, asyncio, sqlite3 (run store), pytest (application tier: real services, real store, real board, real git in the sandbox).

**Spec:** `docs/superpowers/specs/4-13-runs-a-store-or-a-800d3f47.md` (prepended above).

## Global Constraints

- Final signature: `replan(pre, watch, stop, poster, *, accepted, prepare, waited, commands, allow_no_verification)`, `prepare: Callable[[MilestonePreflight], None]` between `accepted` and `waited`.
- Refused errors of the preparation: `BoardLockError`, `BoardError`, `RecordsRefusedError`, `WorkflowStepError` of `runs` (or a subclass). Any other exception propagates; `asyncio.CancelledError` is never caught.
- No new field, table, event kind, run status, command, option or exit code. `ReplanService.__init__` and `w.replans(pause)` keep their arguments. Nothing in `bootstrap/`.
- `MilestoneEngineService.recorded` is not changed.
- No `#` comments in `unlit/` or `tests/`. Docstrings state the contract only.
- Never loosen a guard, a gate or an existing test; no existing assertion is edited.
- Tests write temporary files only through `tempfile`/`tmp_path` (the sandbox fixtures already do this).
- Stop if `git diff -M --numstat` (plans and specs not counted) passes 400 lines, or a preparation step turns out not to write the same thing a second time, or takes another `ProcessLock` (`LockOrderError`).

## Review Focus

1. A `BoardError` raised inside `prepare` (not by the lock on entry) is a refused read, and the next read prepares again — pinned by `test_a_board_error_inside_the_preparation_is_a_refused_read_and_the_next_read_prepares_again` (Task 1).
2. A refused preparation followed by a stop requested during the pause answers `None` and calls `prepare` no more — pinned by `test_a_stop_requested_while_a_refused_preparation_waits_answers_none_and_prepares_no_more` (Task 1).
3. A `prepare` raising an error outside the refused list (`ValueError`) propagates with no notice and `watch.replanned` not called — pinned by `test_an_error_of_the_preparation_outside_the_refusals_propagates_with_no_notice` (Task 1).
4. A fault text (`board_fault_known`) is told once even when the first preparation of that replan was refused before it reached the faults — pinned by `test_a_fault_told_by_a_preparation_after_a_refused_one_is_one_notice_and_one_warning` (Task 2).
5. `recorded` keeps propagating a refusal at the start of the run — pinned by the existing `test_a_board_lock_refused_at_the_story_write_propagates_with_the_run_row_kept_and_no_plan_rows` (`tests/modules/runs/application/services/test_milestone_engine_service.py:1471`), run again in Task 2 Step 4.

Also pinned, beyond the spec's numbered tests: a read with nothing to plan never prepares (`test_a_settled_board_is_never_prepared`), and the preparation runs inside the board's write lock on the thread that took it (`test_the_preparation_is_made_inside_the_boards_write_lock_on_the_thread_that_took_it`), both Task 1.

## File Structure

- Modify `unlit/modules/runs/application/services/replan_service.py` — `replan` takes `prepare`, calls it under the board's write lock through `waited`, and treats its refusals as refused reads (Task 1).
- Modify `unlit/modules/runs/application/services/milestone_engine_service.py` — Task 1: passes a `prepare` that does nothing (keeps the engine green); Task 2: the four preparation steps move into the `prepare` it hands, and the `run` docstring says so.
- Modify `tests/modules/runs/application/services/test_replan_service.py` — callers pass `prepare`; spec tests 4, 5 and Review Focus 1-3 (Task 1).
- Modify `tests/modules/runs/application/services/test_milestone_engine_service.py` — spec tests 1-3 and Review Focus 4 (Task 2).

---

### Task 1: `ReplanService.replan` prepares the answer under the board's write lock

**Files:**
- Modify: `unlit/modules/runs/application/services/replan_service.py:22-33` (imports), `:52-55` (`_REFUSED`), `:58-67` (class docstring), `:86-176` (`replan`), `:220-236` (`_adopt`), module functions at the end
- Modify: `unlit/modules/runs/application/services/milestone_engine_service.py:365-368` (the `replans.replan(...)` call)
- Test: `tests/modules/runs/application/services/test_replan_service.py`

**Interfaces:**
- Consumes: `RunsBoard.write_lock(repo_dir: Path | None) -> AbstractContextManager[None]` (`unlit/modules/runs/application/ports/runs_board.py:39`), raising `BoardLockError` (`unlit/modules/runs/domain/errors.py:61`) on entry.
- Produces: `ReplanService.replan(pre, watch, stop, poster, *, accepted: CardNode | None, prepare: Callable[[MilestonePreflight], None], waited: Waited, commands: Sequence[str], allow_no_verification: bool) -> MilestonePreflight | PlanRefused | None`. The returned `MilestonePreflight`, when it is not `pre`, is the very object the last `prepare` call was handed. Test helper `replan_of(..., prepare: Callable[[MilestonePreflight], None] = lambda _new: None)`.

- [ ] **Step 1: Make every existing caller in `test_replan_service.py` pass `prepare`**

In `tests/modules/runs/application/services/test_replan_service.py`, replace `replan_of` (l.139-154) with:

```python
def replan_of(
    w: Wired, pre: MilestonePreflight, watch: PlanWatchService | None = None, *, accepted: CardNode | None = None,
    pause: Pause | None = None, stop: StopSignal | None = None, service: ReplanService | None = None,
    poster: RunCommentService | None = None, prepare: Callable[[MilestonePreflight], None] = lambda _new: None,
) -> MilestonePreflight | PlanRefused | None:
    """What one replan of the run of `pre` answers by `service` (`w.replans(pause)` when none is given) over `watch`
    (the service's `watch(pre)` when none is given), with the suite `true`, `stop` (a fresh `StopSignal` when none
    is given), `poster` (`poster_of(w, pre)` when none is given) and `prepare` (one that writes nothing when none is
    given)."""
    replans = w.replans(pause) if service is None else service
    watched = replans.watch(pre) if watch is None else watch
    return asyncio.run(
        replans.replan(
            pre, watched, StopSignal() if stop is None else stop, poster_of(w, pre) if poster is None else poster,
            accepted=accepted, prepare=prepare, waited=to_completion, commands=["true"], allow_no_verification=False,
        ),
    )
```

In each of the three direct calls of `service.replan(` (in `test_a_replan_reads_the_board_off_the_loop` l.374-377, `test_a_replan_makes_the_preflight_off_the_loop` l.481-484, `test_a_cancellation_during_the_notice_is_held_until_the_notice_is_written` l.563-566), replace the line

```python
                allow_no_verification=False,
```

that closes the call with

```python
                prepare=lambda _new: None, allow_no_verification=False,
```

No assertion changes.

- [ ] **Step 2: Add the imports and helpers the new tests use**

In the imports of `test_replan_service.py`:

- add `import threading` after `import sqlite3`;
- in the `from tests.modules.runs.application.services.milestone_program import (...)` block add `board_lock,` and `board_lock_refused,` after `a_story,` (before `branch,`);
- add `from unlit.modules.runs.application.services.plan_record_service import PlanRecordService` right before the line `from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService`.

Append to the end of the file:

```python
def busy_at_the_next_story_write(w: Wired, monkeypatch: pytest.MonkeyPatch) -> None:
    """The next `record_story` of the program's records is made while a connection of the test's own holds the store
    for writing, so the store refuses it; the store is let go once that call has raised, and every later call goes
    straight to the store."""
    records = w.app.ports.runs.records
    real = records.record_story

    def busy(story: StoryRun) -> None:
        monkeypatch.setattr(records, "record_story", real)
        with contextlib.closing(sqlite3.connect(w.app.settings.data_dir / "runs.db", isolation_level=None)) as lock:
            lock.execute("BEGIN IMMEDIATE")
            real(story)

    monkeypatch.setattr(records, "record_story", busy)


def board_refused_at(w: Wired, handed: list[MilestonePreflight], *numbers: int) -> Callable[[MilestonePreflight], None]:
    """A `prepare` that adds each preflight it is handed to `handed` and, at each call whose number, from 1, is in
    `numbers`, reads from the board a card it does not have, so the board's `BoardError` propagates."""

    def prepare(new: MilestonePreflight) -> None:
        handed.append(new)
        if len(handed) in numbers:
            w.app.ports.runs.board.show("no-such-card", repo_dir=REPO)

    return prepare
```

- [ ] **Step 3: Write the failing tests**

Append to the end of `test_replan_service.py`:

```python
def test_after_a_refused_preparation_the_claims_are_those_of_the_plan_that_was_answered(
    monkeypatch: pytest.MonkeyPatch,
):
    w = two_stories()
    pre = fresh(w)
    plans = PlanRecordService(w.app.ports.runs.records)
    handed: list[MilestonePreflight] = []

    def prepare(new: MilestonePreflight) -> None:
        if not handed:
            busy_at_the_next_story_write(w, monkeypatch)
        handed.append(new)
        plans.record_plan(new.levels, root=new.root, branch_prefix=new.branch_prefix)

    with w.engine().recorded(pre):
        ids = dict(with_a3(w))

        def grown() -> Wired:
            return replace(w, ids={**w.ids, **ids})

        def a4_for_a3() -> None:
            deleted(grown(), "a3")
            ids.update(added(grown(), [CardSeed("a4", parent="A", blocked_by=["a2"])]))

        answer = replan_of(w, pre, pause=Pauses({1: a4_for_a3}), prepare=prepare)
        after = claims(w)

    assert isinstance(answer, MilestonePreflight)
    own = {key for key, (owner, _token, _at) in after.items() if owner == pre.run_id}
    assert (ids["a3"] in subtask_ids(handed[0], w.ids["A"]), subtask_ids(answer, w.ids["A"])) == (
        True, [w.ids["a1"], w.ids["a2"], ids["a4"]],
    )
    assert (len(handed), handed[-1] is answer, own == set(answer.keys)) == (2, True, True)
    assert (card_claim(ids["a3"]) in after, card_claim(ids["a4"]) in own) == (False, True)
    assert (len(refusal_notices(w)), len(replan_notices(w))) == (1, 1)


def test_a_preparation_never_possible_answers_refused_after_thirty_reads():
    w = two_stories()
    pre = fresh(w)
    pauses = Pauses()
    handed: list[MilestonePreflight] = []

    with w.engine().recorded(pre):
        with_a3(w)
        board_lock_refused(w)
        try:
            answer = replan_of(w, pre, pause=pauses, prepare=handed.append)
        finally:
            board_lock().rmdir()

    assert isinstance(answer, PlanRefused)
    assert (answer.detail.startswith("BoardLockError: "), pauses.seconds, handed) == (True, [60.0] * 29, [])
    assert (told(w), replan_notices(w)) == ([answer.detail], [])


def test_a_settled_board_is_never_prepared():
    w = two_stories()
    pre = fresh(w)
    handed: list[MilestonePreflight] = []

    with w.engine().recorded(pre):
        answer = replan_of(w, pre, prepare=handed.append)

    assert (answer is pre, handed) == (True, [])


def test_the_preparation_is_made_inside_the_boards_write_lock_on_the_thread_that_took_it(
    monkeypatch: pytest.MonkeyPatch,
):
    w = two_stories()
    pre = fresh(w)
    board = w.app.ports.runs.board
    real = board.write_lock
    seen: list[tuple[str, object, int]] = []

    @contextlib.contextmanager
    def watched_lock(repo_dir: Path | None) -> Iterator[None]:
        with real(repo_dir):
            seen.append(("taken", repo_dir, threading.get_ident()))
            yield
            seen.append(("left", repo_dir, threading.get_ident()))

    def prepare(new: MilestonePreflight) -> None:
        seen.append(("prepared", new, threading.get_ident()))

    with w.engine().recorded(pre):
        with_a3(w)
        monkeypatch.setattr(board, "write_lock", watched_lock)
        answer = replan_of(w, pre, prepare=prepare)

    (taken, at, first), (prepared, handed, second), (left, _at, third) = seen
    assert (taken, at, prepared, handed is answer, left) == ("taken", REPO, "prepared", True, "left")
    assert (first == second == third, first != threading.get_ident(), len(replan_notices(w))) == (True, True, 1)


def test_a_board_error_inside_the_preparation_is_a_refused_read_and_the_next_read_prepares_again():
    w = two_stories()
    pre = fresh(w)
    pauses = Pauses()
    handed: list[MilestonePreflight] = []

    with w.engine().recorded(pre):
        with_a3(w)
        with pytest.raises(BoardError) as direct:
            w.app.ports.runs.board.show("no-such-card", repo_dir=REPO)
        answer = replan_of(w, pre, pause=pauses, prepare=board_refused_at(w, handed, 1))

    assert isinstance(answer, MilestonePreflight)
    assert (told(w), pauses.seconds, len(handed), handed[-1] is answer, len(replan_notices(w))) == (
        [refusal_text(direct.value)], [60.0], 2, True, 1,
    )


def test_a_stop_requested_while_a_refused_preparation_waits_answers_none_and_prepares_no_more():
    w = two_stories()
    pre = fresh(w)
    stop = StopSignal()
    pauses = Pauses({1: lambda: stop.request("pause")})
    handed: list[MilestonePreflight] = []

    with w.engine().recorded(pre):
        with_a3(w)
        answer = replan_of(w, pre, pause=pauses, stop=stop, prepare=board_refused_at(w, handed, 1))

    assert (answer, pauses.seconds, len(handed), replan_notices(w), len(told(w))) == (None, [60.0], 1, [], 1)


def test_an_error_of_the_preparation_outside_the_refusals_propagates_with_no_notice():
    w = two_stories()
    pre = fresh(w)
    watch = w.replans().watch(pre)

    def prepare(_new: MilestonePreflight) -> None:
        raise ValueError("not prepared")

    with w.engine().recorded(pre):
        with_a3(w)
        with pytest.raises(ValueError, match="not prepared"):
            replan_of(w, pre, watch, prepare=prepare)

    assert (watch.asked, replan_notices(w), told(w)) == (True, [], [])
```

- [ ] **Step 4: Run the tests to verify they fail**

Run: `timeout 600 uv run pytest -q -n 4 tests/modules/runs/application/services/test_replan_service.py`
Expected: FAIL — every test that calls `replan_of` or `service.replan(...)` fails with `TypeError: ReplanService.replan() got an unexpected keyword argument 'prepare'`.

- [ ] **Step 5: Implement `prepare` in `ReplanService`**

In `unlit/modules/runs/application/services/replan_service.py`:

(a) Add `BoardLockError,` to the `from unlit.modules.runs.domain.errors import (...)` block, after `BoardError,`.

(b) Replace `_REFUSED` (l.52-55) with:

```python
_REFUSED = (
    CensusOrderError, DependencyCycleError, CardShapeError, StoryBlockedError, ClaimedError, NotResumableError,
    BoardError, WorkflowStepError, RecordsRefusedError, BoardLockError,
)
```

(c) Replace the class docstring (l.59-67) with:

```python
    """Answers, for a milestone run that is being driven, whether its plan still stands or what the new plan is.

    Holds no state of any run: every call takes all it needs from its arguments, so calls for different runs, on one
    event loop or on several threads, never see each other. Construction reads and writes nothing. Its writes are the
    one claim swap, the preparation and the one `board_replan` notice of each replan that plans again, and the
    `board_change_refused` notice and the milestone card's comment of each told refusal, all made by the `waited`
    given: the swap and the notices through `records`, the preparation by the `prepare` given, under the board's write
    lock, and the comment through the poster's outbox. Besides the preparation, nothing is written to the board, and
    nothing to git. Time is read from `clock`.
    """
```

(d) Replace the whole `replan` method (l.86-176) with:

```python
    async def replan(
        self,
        pre: MilestonePreflight,
        watch: PlanWatchService,
        stop: StopSignal,
        poster: RunCommentService,
        *,
        accepted: CardNode | None,
        prepare: Callable[[MilestonePreflight], None],
        waited: Waited,
        commands: Sequence[str],
        allow_no_verification: bool,
    ) -> MilestonePreflight | PlanRefused | None:
        """The preflight in force for the held run of `pre` once the board is read again, `watch` being that run's
        watch; `PlanRefused` when the board stays misshapen; `None` when a stop was requested on `stop`. `poster` posts
        the run's comments, and its `token` is the token of the run's hold. `prepare` makes the board and the run's
        rows ready for the plan it is handed.

        Before every read, the first included, `stop.stop_requested()` is asked; when it answers true the answer is
        `None` and nothing more is read, written, prepared or paused.

        One read: when `watch.asked` is false, `watch.pick(None)` is made on a worker thread; when it answers `True`
        the answer is `pre` itself, nothing is swapped, prepared or recorded and `waited` is not called. Otherwise,
        with no pick when `watch.asked` is true, the resume preflight of the run `pre.run_id` at `pre.root` is made on
        a worker thread with `accepted`, `commands` and `allow_no_verification`, as `unlit resume` makes it. Then the
        run's claims are swapped in one `waited` call, `records.reclaim(poster.token, keys)`: `keys` are the new
        preflight's `keys` in their order, then `card_claim` of each id of `watch.taken`, read after the preflight
        answered, in sorted order, each key once, a key already listed keeping its first place; so a card the run took
        keeps its claim when it is finished. Then the answer is built: `pre` with `milestone_card`, `plan`, `levels`,
        `tips` and `warnings` of the new preflight, `keys` the swapped `keys`, every other field `pre`'s. Then, in
        exactly one `waited` call, `board.write_lock(pre.root)` is entered and `prepare(answer)` is called inside it,
        so the lock is taken and every write of `prepare` is made on one worker thread. Only once that call returned
        is exactly one notice recorded through `waited`, by `record_notice("warning", payload)` with no story id and no
        card id, in the run the calling context holds: the payload is exactly `code` `board_replan`, `text` (one plain
        sentence naming how many cards joined and how many left), and `added` and `removed`, the two sorted lists of
        `plan_changes(pre.plan, new plan, watch.taken)`. No comment is written. Only after the notice is
        `watch.replanned` given the new milestone node, the subtask ids of its `missed_marks` and the id of every
        remaining subtask of the new plan, in census order; and the answer, the very object `prepare` was handed, is
        returned.

        A read is refused when its pick or its preflight raises `CensusOrderError`, `DependencyCycleError`,
        `CardShapeError`, `StoryBlockedError`, `ClaimedError`, `NotResumableError`, `BoardError` (the board refused a
        read), `WorkflowStepError` or any of its subclasses (git failed in a lookup of finished cards),
        `RecordsRefusedError` (the store refused a read) or `BoardLockError` (the board's write lock was not taken);
        when its swap raises `RecordsRefusedError` (the store refused the swap, a token no open hold has included) or
        `ClaimHeldError` (another run's live lease took a key since the preflight), which is raised as
        `ClaimedError(error.holder, clock.now())`, the clock read once; or when its preparation is refused: the board's
        write lock raises `BoardLockError` on entry, or `prepare` raises `BoardLockError`, `BoardError`,
        `RecordsRefusedError` or `WorkflowStepError`, or a subclass of one of them. Its text is `refusal_text(error)`,
        that is `<error type name>: <message>`, and for a `ClaimedError` the message without the holder's pid, host
        and heartbeat age. A refused swap changes no claim and records no `board_replan` notice. A refused preparation
        records no `board_replan` notice and does not call `watch.replanned`; the claims its read swapped stay swapped
        until the next read swaps them to its own plan's keys, and the rows `prepare` wrote stay. A refused preflight,
        swap or preparation leaves `watch` asked, so the next read makes the preflight, the swap and the preparation
        again from the board as it is then. A refused pick leaves `watch` not asked, so the next read makes the pick
        again, and when that pick answers `True` the answer is `pre` itself with nothing more recorded. A refused read
        whose text is not yet told in this call tells it first, in one `waited` call: `record_notice("warning",
        payload)` with no story id and no card id, the payload exactly `code` `board_change_refused` and `text`, then
        `poster.post` of `compose_board_refused` for `pre.run_id`, `poster.token`, the id of `pre.milestone_card`, the
        text, `BOARD_WAIT_POLLS` and `BLOCKER_POLL_SECONDS`, at `pre.root`. The text is told once `post` returned; the
        warnings `post` answers are dropped, so a comment the board refused stays queued in the outbox and is not tried
        again by this call. When `post` raises `RecordsRefusedError` (the store did not queue the comment) the text
        stays untold, the read stays a refused read and the wait goes on, and the next read with that text tells it
        again, notice included; a notice alone never makes a text told. A told text that comes back after another text
        is not told again in this call. Then, when it is the `BOARD_WAIT_POLLS`-th refused read in a row with one text,
        or the `BOARD_WAIT_LIMIT`-th refused read of this call whatever the texts, the answer is `PlanRefused` of its
        text, with no pause after it; otherwise `pause(BLOCKER_POLL_SECONDS)` is awaited and the next read is made. The
        counts and the told texts belong to the call: a second call starts from zero and tells again.

        Any other exception, of the pick, the preflight, `reclaim` (`LeaseLostError`), `prepare` (`LeaseLostError`,
        `ValueError`, a lock lost in the middle), `record_notice` (`LeaseLostError`, `ValueError`), `post`
        (`LeaseLostError`, any error of the flush that is not a board refusal), `watch.replanned` or the pause,
        propagates unchanged and ends the call, with no notice written and `watch.replanned` not called when it came
        before them; a store refusal `record_notice` swallows lets the replan go on. `asyncio.CancelledError` is never
        caught. When the awaiting task is cancelled while `prepare` runs or a notice or a comment is written, the
        `waited` call ends first, then the cancellation propagates and `watch.replanned` is not called. The event loop
        stays free during both reads, the preparation and the writes.
        """
        refused, in_a_row, last = 0, 0, ""
        told: set[str] = set()
        while not stop.stop_requested():
            try:
                read = await self._reread(
                    pre, watch, poster.token, waited=waited, accepted=accepted, commands=commands,
                    allow_no_verification=allow_no_verification,
                )
                if read is None:
                    return pre
                answer = _answer(pre, *read)
                await waited(partial(self._prepared, pre.root, prepare, answer))
            except _REFUSED as error:
                text = refusal_text(error)
            else:
                return await self._adopt(pre, watch, answer, waited)
            if text not in told and await self._tell(pre, poster, text, waited):
                told.add(text)
            refused += 1
            in_a_row = in_a_row + 1 if text == last else 1
            last = text
            if in_a_row >= BOARD_WAIT_POLLS or refused >= BOARD_WAIT_LIMIT:
                return PlanRefused(text)
            await self._pause(BLOCKER_POLL_SECONDS)
        return None
```

(e) Add this method right after `_reread` (before `_tell`):

```python
    def _prepared(
        self, root: Path, prepare: Callable[[MilestonePreflight], None], answer: MilestonePreflight,
    ) -> None:
        with self._board.write_lock(root):
            prepare(answer)
```

(f) Replace `_adopt` (l.220-236) with:

```python
    async def _adopt(
        self, pre: MilestonePreflight, watch: PlanWatchService, answer: MilestonePreflight, waited: Waited,
    ) -> MilestonePreflight:
        changes = plan_changes(pre.plan, answer.plan, watch.taken)
        await waited(partial(self._records.record_notice, "warning", _notice(changes)))
        remaining = [subtask.id for story in answer.plan.stories for subtask in remaining_subtasks(story)]
        watch.replanned(answer.milestone_card, _built(answer), remaining)
        return answer
```

(g) Add this module function right before `def _built(`:

```python
def _answer(pre: MilestonePreflight, new: MilestonePreflight, keys: list[str]) -> MilestonePreflight:
    return dataclasses.replace(
        pre, milestone_card=new.milestone_card, plan=new.plan, levels=new.levels, tips=new.tips, keys=keys,
        warnings=new.warnings,
    )
```

- [ ] **Step 6: Keep the engine calling `replan` with a `prepare`**

In `unlit/modules/runs/application/services/milestone_engine_service.py`, `_supervised`, replace

```python
            new = await replans.replan(
                pre, watch, stop, poster, accepted=accepted, waited=_to_completion, commands=commands,
                allow_no_verification=allow_no_verification,
            )
```

with

```python
            new = await replans.replan(
                pre, watch, stop, poster, accepted=accepted, prepare=lambda _new: None, waited=_to_completion,
                commands=commands, allow_no_verification=allow_no_verification,
            )
```

(Task 2 replaces this `prepare` with the engine's own.)

- [ ] **Step 7: Run the tests to verify they pass**

Run: `timeout 600 uv run pytest -q -n 4 tests/modules/runs/application/services/test_replan_service.py`
Expected: PASS (all tests, the seven new ones included).

Run: `timeout 900 uv run pytest -q -n 4 tests/modules/runs/application/services/test_milestone_engine_service.py -k "replan or added or joined or fault or resum or story_added or canceled_before or inserted"`
Expected: PASS.

Run: `uv run ruff check unlit/modules/runs tests/modules/runs && uv run xarch check --strict`
Expected: no findings.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runs/application/services/replan_service.py \
  unlit/modules/runs/application/services/milestone_engine_service.py \
  tests/modules/runs/application/services/test_replan_service.py
git commit -m "feat(runs): a replan prepares the new plan under the board's write lock and waits out a refused preparation"
```

---

### Task 2: The engine's preparation runs inside the replan

**Files:**
- Modify: `unlit/modules/runs/application/services/milestone_engine_service.py:204-263` (`run` docstring), `:329-383` (`_supervised`)
- Test: `tests/modules/runs/application/services/test_milestone_engine_service.py`

**Interfaces:**
- Consumes: `ReplanService.replan(..., prepare: Callable[[MilestonePreflight], None], ...)` from Task 1, which calls `prepare(answer)` on one worker thread inside `board.write_lock(pre.root)` and returns that same `answer`; a `BoardLockError`, `BoardError`, `RecordsRefusedError` or `WorkflowStepError` of it is a refused read and the next read calls `prepare` again with a newer answer.
- Produces: nothing new for other tasks; `MilestoneEngineService` keeps its constructor and `run` signature.

- [ ] **Step 1: Write the failing tests**

In the imports of `tests/modules/runs/application/services/test_milestone_engine_service.py`:

- add `import sqlite3` after `import os`;
- add `from unlit.modules.runs.application.services.board_milestone_service import Pause` right before the line `from unlit.modules.runs.application.services.integration_service import IntegrationService`.

Append to the end of the file:

```python
def lifting(seconds: list[float], lifts: Mapping[int, Call] | None = None) -> Pause:
    """A replan's pause that never sleeps: it adds each `seconds` it is handed to `seconds`, then makes the call `lifts`
    holds for that pause's number, from 1, when there is one."""
    steps = dict(lifts or {})

    async def pause(given: float) -> None:
        seconds.append(given)
        steps.get(len(seconds), lambda: None)()

    return pause


def after_the_swap(w: Wired, monkeypatch: pytest.MonkeyPatch, then: Call) -> None:
    """The program's next `records.reclaim`, which only a replan's swap makes, calls `then` once it has swapped; every
    later call goes straight to the store."""
    records = w.app.ports.runs.records
    real = records.reclaim

    def swapped(*args: Any, **kwargs: Any) -> Any:
        monkeypatch.setattr(records, "reclaim", real)
        answer = real(*args, **kwargs)
        then()
        return answer

    monkeypatch.setattr(records, "reclaim", swapped)


def busy_at_the_next_story_write(w: Wired, monkeypatch: pytest.MonkeyPatch) -> None:
    """The next `record_story` of the program's records is made while a connection of the test's own holds the store
    for writing, so the store refuses it; the store is let go once that call has raised, and every later call goes
    straight to the store."""
    records = w.app.ports.runs.records
    real = records.record_story

    def busy(story: StoryRun) -> None:
        monkeypatch.setattr(records, "record_story", real)
        with contextlib.closing(sqlite3.connect(w.app.settings.data_dir / "runs.db", isolation_level=None)) as lock:
            lock.execute("BEGIN IMMEDIATE")
            real(story)

    monkeypatch.setattr(records, "record_story", busy)


def busy_after_the_mark_of(w: Wired, monkeypatch: pytest.MonkeyPatch, title: str) -> None:
    """The program's next `steps.set_card_status` of the card `title` makes the next `record_story` meet a busy store
    (`busy_at_the_next_story_write`) once it has written; every later status write goes straight to the board."""
    steps = w.app.ports.runs.steps
    real = steps.set_card_status

    def marked_then_busy(repo: Any, card_id: str, status: str) -> None:
        real(repo, card_id, status)
        if card_id == w.ids[title]:
            monkeypatch.setattr(steps, "set_card_status", real)
            busy_at_the_next_story_write(w, monkeypatch)

    monkeypatch.setattr(steps, "set_card_status", marked_then_busy)


def undoing_a1_and_adding_b2(w: Wired, then: Call = lambda: None) -> None:
    """While `b1` is implemented, `a1` is set back to `in_progress` and `b2` joins `B`, blocked by `b1`, then `then` is
    called: the run plans again and its preparation writes the mark of `a1` again."""

    def undo_and_add() -> None:
        marked(w, "a1", "in_progress")
        joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))
        then()

    playing(w, calls={("b1", "implement"): undo_and_add})


def notices(w: Wired, code: str) -> list[dict[str, Any]]:
    """The payload of each `warning` notice with `code` the store holds, of every run, oldest first."""
    return [payload for payload in written(w, "warning") if payload.get("code") == code]


def test_a_busy_store_while_the_plan_is_recorded_is_waited_for_and_the_run_goes_on(monkeypatch: pytest.MonkeyPatch):
    w = two_stories()
    joining_a3(w)
    after_the_swap(w, monkeypatch, partial(busy_at_the_next_story_write, w, monkeypatch))
    seconds: list[float] = []

    drive(w, of_m(w), replans=w.replans(lifting(seconds)))

    assert [phase for title, phase in phases(w) if title == "a3"] == list(TASK_PHASES)
    assert (run_rows(w)[-1], len(notices(w, "board_change_refused")), len(notices(w, "board_replan")), seconds) == (
        "done", 1, 1, [60.0],
    )


def test_a_board_lock_held_while_a_round_is_prepared_is_waited_for_and_the_mark_is_written(
    monkeypatch: pytest.MonkeyPatch,
):
    w = a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))
    undoing_a1_and_adding_b2(w)
    after_the_swap(w, monkeypatch, partial(board_lock_refused, w))
    seconds: list[float] = []

    drive(w, of_m(w), replans=w.replans(lifting(seconds, {1: lambda: board_lock().rmdir()})))

    [notice] = notices(w, "board_change_refused")
    assert notice["text"] == f"BoardLockError: [Errno 21] Is a directory: '{board_lock()}'"
    assert (run_rows(w)[-1], w.statuses()["a1"], phases(w).count(("b2", "implement")), seconds) == (
        "done", "done", 1, [60.0],
    )


def test_a_mark_repaired_before_the_plan_rows_were_refused_is_warned_of_once(monkeypatch: pytest.MonkeyPatch):
    w = a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))
    undoing_a1_and_adding_b2(w, lambda: busy_after_the_mark_of(w, monkeypatch, "a1"))
    seconds: list[float] = []

    report = drive(w, of_m(w), replans=w.replans(lifting(seconds)))

    mark = f"re-applied the mark 'done' on {w.ids['a1']}: the board said 'in_progress'"
    assert (report["warnings"].count(mark), len(notices(w, "board_change_refused")), run_rows(w)[-1], seconds) == (
        1, 1, "done", [60.0],
    )


def test_a_fault_told_by_a_preparation_after_a_refused_one_is_one_notice_and_one_warning(
    monkeypatch: pytest.MonkeyPatch,
):
    w = a_board(a_story("A", "a1"), a_story("C", "c1", "c2", done=["C", "c1"]))
    finished(w, "c2")
    joining_a2_then_a3(w)
    after_the_swap(w, monkeypatch, partial(busy_at_the_next_story_write, w, monkeypatch))
    seconds: list[float] = []

    report = drive(w, of_m(w), replans=w.replans(lifting(seconds)))

    [told] = notices(w, "board_fault_known")
    assert (report["warnings"].count(told["text"]), len(notices(w, "board_change_refused")), seconds) == (
        1, 1, [60.0],
    )
    assert report["completed"] == [w.ids["a1"], w.ids["a2"], w.ids["a3"]]
```

Notes for the engineer: `joining_a3`, `joining_a2_then_a3`, `drive`, `of_m`, `TASK_PHASES`, `marked`, `joined`, `playing`, `finished`, `board_lock`, `board_lock_refused`, `phases`, `run_rows`, `written`, `two_stories`, `a_board`, `a_story`, `CardSeed`, `StoryRun`, `Call`, `partial`, `Any`, `Mapping`, `contextlib` are already defined in or imported by this file. `after_the_swap` is armed before `drive`, because `records.reclaim` is called only by a replan's swap; `busy_after_the_mark_of` is armed from the agent's effect, after the `a1` lane is over, because the lanes write `a1`'s status too. `board_lock()` after the run is the same path the refused lock had: the lock file is made again under the same name.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 900 uv run pytest -q -n 4 tests/modules/runs/application/services/test_milestone_engine_service.py -k "busy_store_while or board_lock_held_while or mark_repaired_before or fault_told_by"`
Expected: FAIL — the busy-store tests end with `RecordsRefusedError` raised out of `drive` (the engine's `record_plan` after the replan), the lock test with a `RuntimeError` naming `Is a directory` (the `workflow` lock error of the mark repair).

- [ ] **Step 3: Move the preparation into the engine's `prepare`**

In `unlit/modules/runs/application/services/milestone_engine_service.py`, `_supervised`, replace everything from the line
`        known: set[str] = set()` to the end of the method (the line `            pre = new`) with the block below:


```python
        known: set[str] = set()
        prepared: list[_Rows] = []

        def prepare(new: MilestonePreflight) -> None:
            warnings.extend(self._board_caught_up(new))
            prepared[:] = [self._plans.record_plan(new.levels, root=new.root, branch_prefix=new.branch_prefix)]
            warnings.extend(self._upkeep.reroll_stale_stories(new.plan.stories, new.root))
            faults = [text for text in dict.fromkeys(new.warnings) if text not in known]
            _tell_known(self._records, faults)
            known.update(faults)
            warnings.extend(faults)

        carried: Sequence[Sequence[PlannedStory]] = pre.levels
        while True:
            plan = supervisor_plan(
                pre.plan.stories, pre.levels, rows, branch_prefix=pre.branch_prefix,
                base_branch=pre.base_branch, checkpoints=_unspent(recorded_checkpoints, watch, outcomes),
            )
            latest = await supervise.supervise(
                plan, repo_dir=pre.root, commands=commands, allow_no_verification=allow_no_verification,
                task_digest=task_digest, max_concurrent=pre.max_concurrent, stop=stop, slots=slots, **watched,
            )
            outcomes = carried_outcomes(outcomes, latest, pre.plan.stories)
            if replans is None or watch is None or stop.requested is not None:
                return outcomes, pre, rows, warnings, carried
            if any(outcome.kind == "escalated" for outcome in outcomes):
                return outcomes, pre, rows, warnings, carried
            new = await replans.replan(
                pre, watch, stop, poster, accepted=accepted, prepare=prepare, waited=_to_completion,
                commands=commands, allow_no_verification=allow_no_verification,
            )
            if not isinstance(new, MilestonePreflight) or new is pre:
                return outcomes, pre, rows, warnings, carried
            rows = _rows_over(rows, prepared[-1])
            carried = carried_levels(carried, new.levels)
            pre = new
```

(The `plan = supervisor_plan(...)` through the escalation check is unchanged; it is repeated so the block is exact.) `prepared` holds the rows of the latest preparation only: a refused attempt's rows are replaced by the next attempt's, and the answered plan's preparation is always the last one, since `replan` answers only after `prepare` returned.

- [ ] **Step 4: Update the `run` docstring**

In the `run` docstring, replace

```
        replan. A new preflight first has, in this order and each on a worker thread: the marks the board missed written
        and the stories that gained an open card written `in_progress`, as `recorded` writes them on a resume; its plan
        recorded (story and subtask rows only); its stale stories re-rolled; and each text of its `warnings` the run has
        not met before recorded as one `warning` notice `{"code": "board_fault_known", "text": <text>}` with no story id
        and no card id, so each text is one notice and one warning per run however many replans meet it. Then it is in
        force for the next round. The rows in force are then the earlier rows with the recorded ones over them: a story
```

with

```
        replan. A new preflight is prepared inside the replan, by the preparation the engine hands it, on one worker
        thread under the board's write lock, in this order: the marks the board missed written and the stories that
        gained an open card written `in_progress`, as `recorded` writes them on a resume; its plan recorded (story and
        subtask rows only); its stale stories re-rolled; and each text of its `warnings` the run has not met before
        recorded as one `warning` notice `{"code": "board_fault_known", "text": <text>}` with no story id and no card
        id, so each text is one notice and one warning per run however many replans meet it. A `BoardLockError`,
        `BoardError`, `RecordsRefusedError` or `WorkflowStepError` of taking the lock or of any of these steps is a
        refused read the replan waits for, and the plan it then prepares and answers is the newest the board gives; a
        step made again writes what it wrote before and answers no new warning, and the warnings of the steps a refused
        attempt finished stay. Then it is in force for the next round. The rows in force are then the earlier rows
        with the rows of the answered plan's preparation over them: a story
```

and replace

```
        Integrate's, then the engine's comments'. An exception of the supervisor, the lanes, a replan, a watch, a
        replan's mark, story write, re-roll or notice, a plan's record, the integration factory or Integrate propagates
        unchanged, with no final run row and no run-end comment; one of a record or of a flush that is not a board
```

with

```
        Integrate's, then the engine's comments'. An exception of the supervisor, the lanes, a replan, a watch, a
        replan's mark, story write, re-roll, plan record or notice other than the four refusals the replan waits for,
        the integration factory or Integrate propagates unchanged, with no final run row and no run-end comment; one
        of a record or of a flush that is not a board
```

Then reflow only the line that now follows (`refusal propagates unchanged. A cancellation ...`) if it leaves a ragged short line: join it so no docstring line passes 120 characters and none is needlessly short. Do not change any other wording; the warnings-order sentence stays as it is.

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 900 uv run pytest -q -n 4 tests/modules/runs/application/services/test_milestone_engine_service.py`
Expected: PASS — the four new tests and every existing one, `test_a_board_lock_refused_at_the_story_write_propagates_with_the_run_row_kept_and_no_plan_rows` (Review Focus 5), `test_a_built_card_the_board_shows_in_progress_is_marked_before_the_next_round_and_not_driven`, `test_a_fault_from_the_start_is_one_notice_and_one_warning_over_two_replans`, `test_two_faults_from_the_start_are_one_notice_each_in_the_order_met` and `test_a_cancel_after_a_replan_reports_the_replans_warnings` included.

Run: `timeout 600 uv run pytest -q -n 4 tests/modules/runs/application/services/test_replan_service.py`
Expected: PASS.

- [ ] **Step 6: Run the gates**

Run: `uv run pytest -q -n 4`
Expected: PASS.

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no findings.

Run: `git diff -M --numstat main...HEAD -- unlit tests` and add the numbers of the working tree's changes (`git diff -M --numstat -- unlit tests`).
Expected: under 400 lines in all; stop and report otherwise.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/services/milestone_engine_service.py \
  tests/modules/runs/application/services/test_milestone_engine_service.py
git commit -m "feat(runs): the engine prepares a new plan inside the replan, so a busy store or board lock is waited for"
```

---

## Self-Review

- **Spec coverage.** B1 signature, steps 1-3, `is` identity, never-prepared cases, `BoardLockError` in `_REFUSED`, refused-preparation behaviour (told, counted, paused, no notice, watch asked, claims swapped again), propagation of other errors, cancellation (through `waited`), newer plan answered, docstrings: Task 1 Step 5. B2 closure order, steps run nowhere else, rows/levels merge, `run` docstring: Task 2 Steps 3-4. B3: nothing in `recorded`, `__init__`, `wired.py` or `bootstrap/` changes; Review Focus 5 runs the start-refusal test. Spec tests 1-3: Task 2; tests 4-5: Task 1; existing callers pass `prepare`: Task 1 Step 1.
- **Placeholders.** None; every code step carries its code.
- **Type consistency.** `prepare: Callable[[MilestonePreflight], None]` in `replan`, `_prepared`, `replan_of`, `board_refused_at` and the engine closure; `_answer(pre, new, keys) -> MilestonePreflight`; `_adopt(pre, watch, answer, waited)`; `prepared: list[_Rows]`.
- **Review Focus.** Five lines, each with its test in the owning task.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text de834fda -->
