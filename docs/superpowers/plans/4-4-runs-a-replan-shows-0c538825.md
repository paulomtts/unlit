# 4.4 runs: a replan shows in the event stream — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Each replan writes exactly one `warning` event `board_replan` that names the cards that joined and left the
plan. The write goes through a `waited` call, so cancelling the task never cuts it.

**Architecture:** `ReplanService` gets the program's `RunRecords` as its third constructor argument. `replan` gets a
required keyword `waited: Waited`. After the resume preflight, `replan` computes `plan_changes(pre.plan, new.plan,
watch.taken)` and writes the notice through `await waited(partial(records.record_notice, "warning", payload))`. Only
then does it call `watch.replanned`. The test rig `wired.py` gets a public `to_completion` that has the `Waited`
contract and builds `ReplanService` with the records.

**Tech Stack:** Python 3.12+ (PEP 695 generics), asyncio, pytest, the real run store (sqlite) and the board, real
`git` in the sandbox repository, all through `tests/modules/runs/application/wired.py`.

**Spec:** `docs/superpowers/specs/4-4-runs-a-replan-shows-0c538825.md` (copied in full below).

## The card (the spec of this plan)

## 4.4 runs: a replan shows in the event stream

Card `0c538825`, plan key `live-board-3/replan-notice`. Kind: behavior. Budget: about 170 changed lines, code and
tests together; the hard limit is 300 (`git diff -M --numstat`).

### Goal

`unlit watch` shows one `warning` for each replan the run makes. The warning names the cards that joined the plan and
the cards that left it. A cancellation of the task that makes the replan never cuts that write.

### Inherited constraints

- Design section 7, line 743: notices are `warning` events with `code` and `text`; no new event kind. Line 747: code
  `board_replan`, extra keys `added` and `removed`, written when the run planned again, **no comment**.
- Design section 6.2, lines 563-565: `ReplanService` holds no state of any run; one instance serves every run;
  `watches` is handed in (a service never builds another service).
- Design section 6.2, lines 572-576: `waited` runs a call on a worker thread with the context copied and awaits it to
  its end even when the awaiting task is cancelled; **every write** of the replan goes through it; the reads use
  `asyncio.to_thread`.
- Design section 6.2, lines 584-585: step 6 writes the notice `board_replan` (with `plan_changes`) through `waited`,
  then calls `watch.replanned(...)`, then answers.
- Design requirements `R-ADD` (line 209), `R-CONTROL` (line 224), `R-REPORT` (line 226).
- Plan card 4.4 (`## Card 4.4`) and the plan's `## Rules for every card` (line 45 on). Where they differ from the card,
  the card text wins. This card's numbers: the claim swap is 4.8, the comment 4.6, the preparation 4.13, the engine's
  `_to_completion` hand-over is 4.9.
- `CLAUDE.md`: no `#` comments in `unlit/` or `tests/`; docstrings state the contract only; tests write temporary
  files only through `tempfile` or `tmp_path`; never loosen a guard, gate, profile or existing test.

### Observable behavior

#### B1. The constructor

`ReplanService(preflight, board, records, watches)`, where `records: RunRecords`
(`unlit/modules/runs/application/ports/run_records.py`). Construction reads and writes nothing.

#### B2. The named type `Waited`

`replan_service.py` defines, at module level and with a docstring, the type

```python
Waited = Callable[[Callable[[], Any]], Awaitable[Any]]
```

Contract, as the docstring states it: it is given a call with no arguments; it runs the call on a worker thread with
the caller's context copied; it awaits the call to its end even when the awaiting task is cancelled; after the call
ends, the cancellation propagates. Its result is the call's result; an exception of the call propagates.

#### B3. `replan` signature

`async replan(pre, watch, *, accepted, waited, commands, allow_no_verification)`. `waited: Waited` is required and has
no default.

#### B4. The notice

- When the answer is `pre` itself (the pick answered `True`), nothing is recorded and `waited` is not called.
- Otherwise, after the resume preflight returns, and **before** `watch.replanned` is called, exactly one notice is
  written, through `waited`, by `records.record_notice("warning", payload)` with no story id and no card id. The
  payload is exactly:

  ```python
  {"code": "board_replan", "text": <one plain sentence>, "added": [...], "removed": [...]}
  ```

  `added` and `removed` are the two lists of `plan_changes(pre.plan, new.plan, watch.taken)`
  (`unlit/modules/runs/application/logic/pending_work.py:42`), read before `watch.replanned` changes `taken`'s meaning.
  Both lists are sorted ascending and may be empty.
- `text` is one plain English sentence, ending in a full stop, saying that the board changed and the run planned
  again, and naming how many cards joined and how many left, for example
  `The board changed while the run was driven, so it planned again: 1 card joined, 1 card left.` The exact wording is
  the implementer's; the tests assert only that it is a non-empty string.
- No comment is queued for a replan.
- The notice is recorded in the run that the calling context holds (`w.engine().recorded(pre)` in the tests), and in no
  other run. A write goes into the hold of the calling context; that is why `waited` copies the context.
- When the preflight raises (for example `CardShapeError`), no notice is written and `watch.replanned` is not called
  (the existing behavior, unchanged).
- When `record_notice` raises (`LeaseLostError`, `ValueError`), the exception propagates from `replan` and
  `watch.replanned` is not called. A store refusal is already swallowed by `record_notice` (its contract): the replan
  then goes on to `watch.replanned` and its answer.

#### B5. Cancellation

When the task that awaits `replan` is cancelled while the notice is being written, the task stays not done until the
write has ended; the notice is then in the store, `watch.replanned` is not called, and the task ends with
`asyncio.CancelledError`.

#### B6. Reads stay off the loop and unchanged

The pick and the preflight are reads: they stay on `asyncio.to_thread`, not on `waited`. Their existing behavior and
tests do not change.

#### B7. Docstrings

The class docstring no longer says nothing is written to the store: it says the only write is the one notice of
B4, made through the `waited` given. The `replan` docstring states B3 to B5: the notice, its payload, its order before
`watch.replanned`, that no comment is written, that nothing is written when the answer is `pre`, and the cancellation
contract.

#### B8. The rig: `tests/modules/runs/application/wired.py`

- `Wired.replans()` builds `ReplanService(self.milestone_preflights(), ports.board, ports.records, PlanWatchService)`,
  `ports = self.app.ports.runs`; its docstring names the program's records.
- A public module-level coroutine function `to_completion(work)` with the contract of `Waited`, with a docstring that
  states it. It is written in `wired.py` itself: `_to_completion` of
  `unlit/modules/runs/application/services/milestone_engine_service.py:353` is private to that file; do not import
  it and do not make it public. Behavior to copy: `run_in_executor(None, copy_context().run, work)`; await it under
  `asyncio.shield`; on `CancelledError`, wait on the future until it is done (ignoring further cancellations), retrieve
  its exception so none is left unobserved, then re-raise the cancellation. It takes no `stop` argument.

### Tests

All tests sit in `tests/modules/runs/application/services/test_replan_service.py`: the tier mirrors the service
(`unlit/modules/runs/application/services/replan_service.py`), runs real code wired as `bootstrap/` wires it through
`Wired`, with real `git` in the sandbox repository and only edges faked. They need the real store (to see the event
and its run id), the real board (to make the changes) and the real preflight (to make `new.plan`), so no lower tier
fits and no higher tier is needed. No test sleeps or asserts on the wall clock; the cancellation test holds the write
with `Held` (`tests/modules/runs/application/services/milestone_program.py:87`).

Helpers available: `written(w, *kinds)` (payloads of events of `kinds`, `milestone_program.py:219`), `events(w)`
(`(run_id, kind)` of every event, `wired.py:507`), `run_id(w)`, `branch(w, title)`, `finished(w, *titles)`,
`added`, `marked`, `moved`, `rechained`, and the `w = replace(w, ids={**w.ids, **added(...)})` pattern
(`test_plan_watch_service.py:404`) so that `branch(w, title)` and `finished` know a card added later.

#### New tests

1. `test_a_replan_is_one_notice_that_names_only_cards_the_new_plan_will_build`
   Inside the held run, before the replan, one board change does all of:
   - a subtask added open under a story (it is in `added`);
   - a subtask added already `done`, with its branch cut by `finished` (it is not in `added`; without its branch the
     plan refuses it);
   - a subtask of the plan, never taken, marked `canceled` (it is in `removed`);
   - a subtask of the plan moved to another story, its `blocked_by` rechained so the story stays one chain (it is in
     neither list).
   Asserts: the store holds exactly one new `warning` event, and its run id is `run_id(w)` (stop condition below);
   its payload has exactly the keys `code`, `text`, `added`, `removed`; `code == "board_replan"`; `text` is a non-empty
   string; `added == [<id of the open card>]`; `removed == [<id of the canceled card>]`. No `comment` event (or queued
   comment) was written by the replan. A board that cannot hold all four changes at once (the preflight refuses it)
   may be split into two boards in one test, each with its own replan, asserting the same notice shape; say so in the
   report.

2. `test_a_change_that_moves_no_card_still_gives_one_notice_with_two_empty_lists`
   Two cards of the plan swapped in order (their `blocked_by` rechained), so the plan changes and no card joins or
   leaves. Asserts: the answer is not `pre`; exactly one new `warning` event of `run_id(w)` with
   `code == "board_replan"`, `added == []`, `removed == []`.

3. `test_a_cancellation_during_the_notice_is_held_until_the_notice_is_written`
   `w.app.ports.runs.records.record_notice` monkeypatched to `hold.before(<the real one>)`, `hold = Held(...)` that
   holds the call whose payload has `code == "board_replan"`. Inside `w.engine().recorded(pre)` after `with_a3`, an
   `asyncio.run` of a coroutine that: starts `service.replan(..., waited=to_completion, ...)` as a task; awaits
   `hold.entered` on `asyncio.to_thread(hold.entered.wait, HANG_GUARD)`; cancels the task; yields to the loop
   (`await asyncio.sleep(0)` a few times: a yield, not a wait on time) and reads `task.done()`; sets `hold.go`;
   awaits the task and catches `asyncio.CancelledError`. Asserts: entered is `True`; `task.done()` was `False` while
   held; the task ended cancelled; `hold.released == [True]`; the `board_replan` notice is in the store under
   `run_id(w)`; `watch.asked` is still `True` (`watch.replanned` was not called).

#### Existing tests: unavoidable edits

- Every `service.replan(...)` call gets `waited=to_completion` (`replan_of`, `test_a_replan_reads_the_board_off_the_loop`,
  `test_a_replan_makes_the_preflight_off_the_loop`). Every hand-built `ReplanService(...)` gets
  `w.app.ports.runs.records` third (`test_a_resumed_run_whose_mark_was_repaired_has_nothing_to_plan`,
  `test_a_replan_makes_the_preflight_off_the_loop`). These are call-site edits, not assertion edits.
- **Conflict with the rule "edit no existing assertion":**
  `test_a_card_added_gives_a_plan_that_holds_it_and_keeps_the_runs_own_record` ends with
  `assert result.after == result.before`. B4 makes that replan write one event, so the assertion cannot stay as it is.
  The card's behavior is required by the card and by design section 7; the edit is made, and made **stricter, never
  looser**: the expected value becomes the events before plus exactly `(run_id(w), "warning")`, the statuses equal:
  `assert result.after == ([*result.before[0], (run_id(w), "warning")], result.before[1])`. The report names this edit.
  `test_a_settled_board_answers_the_very_preflight_and_records_nothing` and
  `test_a_resumed_run_whose_mark_was_repaired_has_nothing_to_plan` answer `pre` and stay unchanged and green; they now
  also pin "nothing recorded when the answer is `pre`". Any other existing test that fails is a stop: report it.

### Error paths

| Condition | Behavior |
|---|---|
| pick answers `True` | answer `pre`; no notice; `waited` not called |
| preflight raises | exception propagates; no notice; `watch.replanned` not called |
| `record_notice` raises `LeaseLostError`/`ValueError` | propagates through `waited`; `watch.replanned` not called |
| store refuses the notice (busy, no run held) | swallowed by `record_notice`; replan goes on and answers |
| task cancelled during the notice | the write ends; then `CancelledError`; `watch.replanned` not called |

### Out of scope

- The engine handing its own `_to_completion` as `waited`, and any engine call of `replan` (card 4.9).
- The comment of a refused board and `board_change_refused` (card 4.6, and 4.5 for the wait).
- The claim swap `records.reclaim` (card 4.8) and the preparation `prepare` (card 4.13).
- `stop`, `poster`, `pause`, `clock` and `prepare` parameters of design 6.2 line 569: not added by this card.
- `board_fault_known` notices (engine, later card).
- Any change to `RunRecords`, `plan_changes`, `PlanWatchService`, the runstore, event kinds, stored shapes, commands,
  options or exit codes. Nothing in `tests/fakes/`, `architecture/`, `tests/architecture/`, `ruff.toml`,
  `tests/recordings/`, `pyproject.toml` or `uv.lock`.

### Stop conditions

- The notice reaches another run's events (an event of `board_replan` whose run id is not `run_id(w)`): stop and say so.
- The change passes 300 changed lines: stop; the split would be the rig (`wired.py`, `to_completion` and `replans`)
  plus the signature edits first, then the notice and its three tests.
- An existing test other than the one named above fails: stop and report it.
- Anything that seems to need a new field, event kind, table or command: stop.

### Files

- Modify: `unlit/modules/runs/application/services/replan_service.py` (constructor, `Waited`, `replan`, docstrings;
  imports `Any`, `Awaitable`, `functools.partial`, `RunRecords`, `plan_changes`).
- Modify: `tests/modules/runs/application/wired.py` (`replans`, `to_completion`; import `copy_context`).
- Modify: `tests/modules/runs/application/services/test_replan_service.py` (call sites, the one assertion, three new
  tests).

No new file, so no `xarch where` is needed. Guards to mind: `dead-code.untested` (`Waited` and `to_completion` are
reached by the tests), `no-duplicates` (do not copy four equal statements between the three new tests: use a helper),
`private-imports` (never import `_to_completion`).

### Checks a step may run

- `uv run pytest -q tests/modules/runs/application/services/test_replan_service.py`
- `uv run ruff check`
- `uv run xarch check --strict`

The verify step runs the gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.

## Global Constraints

- About 170 changed lines, code and tests together. The hard limit is 300 (`git diff -M --numstat`). Above 300: stop.
- No `#` comments in `unlit/` or `tests/`. Tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay.
- Docstrings state the contract only: what a caller can rely on. No history, no implementation, no comparison with `am`.
- Tests write temporary files only through `tempfile` or `tmp_path`. Never set `TMPDIR` to `/tmp` or `/dev/shm`.
- Never loosen a guard, a gate, the profile or an existing test. The one assertion edit (in
  `test_a_card_added_gives_a_plan_that_holds_it_and_keeps_the_runs_own_record`) makes the test stricter.
- No change to `RunRecords`, `plan_changes`, `PlanWatchService`, the runstore, event kinds, stored shapes, commands,
  options or exit codes. Nothing in `tests/fakes/`, `architecture/`, `tests/architecture/`, `ruff.toml`,
  `tests/recordings/`, `pyproject.toml` or `uv.lock`.
- Never import `_to_completion` from `milestone_engine_service.py`, and do not make it public (guard
  `private-imports`).
- `unlit/modules/runs/` must not import `unlit/modules/runstore/`. Because of this, the tests use `ValueError`, not
  `LeaseLostError`.
- STEP LIMIT: never run the whole suite or whole folders. Run only the commands listed in the steps. The verify step
  runs the gates (`uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`).
- Never run `git stash` without a tag. Never use `pkill`/`killall`. Stop a stuck test with `timeout`.

## Review Focus

These conditions follow from the spec, but none of the three tests it names covers them. Each one has a test in the
task that owns its code:

1. `record_notice` raises (`ValueError`, which is in its contract): the error must come out of `replan` unchanged,
   no notice may be in the store, and `watch.replanned` must not be called (`watch.asked` stays `True`). Test
   `test_a_notice_the_records_refuse_propagates_and_the_watch_still_asks` (Task 1).
2. The preflight refuses the new board (`CardShapeError`): no notice may be written. Today's test checks only the
   error and `watch.asked`. Test `test_a_refused_replan_writes_no_notice` (Task 1).
3. The notice goes into the run of the calling context and into no other run (the stop condition). Every notice test
   reads `replan_notices(w)`. That helper returns each `board_replan` warning of every run with its run id, and the
   tests assert it is exactly `[(run_id(w), ...)]` (Tasks 1 and 2).
4. A cancellation while `record_notice` runs: the write must finish, and the task must end cancelled without calling
   `watch.replanned`. Test `test_a_cancellation_during_the_notice_is_held_until_the_notice_is_written` (Task 2).
5. A replan that answers `pre` (nothing drifted) must write nothing. The existing tests
   `test_a_settled_board_answers_the_very_preflight_and_records_nothing` and
   `test_a_resumed_run_whose_mark_was_repaired_has_nothing_to_plan` already pin this through `result.after ==
   result.before`. They stay unchanged and must stay green.

---

## File map

| File | What changes |
|---|---|
| `unlit/modules/runs/application/services/replan_service.py` | constructor takes `records: RunRecords`; module-level `Waited` with a docstring; `replan(..., waited: Waited, ...)` writes the notice before `watch.replanned`; helpers `_notice` and `_cards`; class and `replan` docstrings |
| `tests/modules/runs/application/wired.py` | `from contextvars import copy_context`; `Wired.replans()` passes `ports.records`; new module-level `async def to_completion` |
| `tests/modules/runs/application/services/test_replan_service.py` | call sites get `waited=to_completion` and the records; one assertion becomes stricter; helpers `replan_notices`, `noticed`, `four_changes`, `swapped`; five new tests |

---

### Task 1: The replan writes one `board_replan` notice through `waited`

**Files:**
- Modify: `unlit/modules/runs/application/services/replan_service.py` (whole file, 85 lines today)
- Modify: `tests/modules/runs/application/wired.py:1-20` (imports), `:271-273` (`replans`), and add `to_completion`
  directly above `def events` (line 507 today)
- Test: `tests/modules/runs/application/services/test_replan_service.py`

**Interfaces:**
- Consumes: `RunRecords.record_notice(kind: str, payload: Mapping[str, object], *, story_id: str | None = None,
  card_id: str | None = None) -> None` (`unlit/modules/runs/application/ports/run_records.py:103`);
  `plan_changes(before: Census, after: Census, taken: Collection[str]) -> dict[str, list[str]]`
  (`unlit/modules/runs/application/logic/pending_work.py:42`); `PlanWatchService.taken -> frozenset[str]`,
  `.asked -> bool`, `.replanned(...)`.
- Produces:
  - `Waited = Callable[[Callable[[], Any]], Awaitable[Any]]` in `replan_service.py`.
  - `ReplanService(preflight: MilestonePreflightService, board: RunsBoard, records: RunRecords, watches: WatchFactory)`.
  - `async ReplanService.replan(pre, watch, *, accepted: CardNode | None, waited: Waited, commands: Sequence[str],
    allow_no_verification: bool) -> MilestonePreflight`.
  - `async def to_completion[T](work: Callable[[], T]) -> T` in `tests/modules/runs/application/wired.py`.
  - Test helpers in `test_replan_service.py`: `replan_notices(w) -> list[tuple[str, dict[str, Any]]]`,
    `noticed(w, pre, change) -> tuple[Replanned, list[tuple[str, str]]]`.

- [ ] **Step 1: Give the rig `to_completion` and the records**

In `tests/modules/runs/application/wired.py`, add the import in the standard-library block, between
`from collections.abc import ...` and `from dataclasses import ...`:

```python
from contextvars import copy_context
```

Replace `Wired.replans` (lines 271-273):

```python
    def replans(self) -> ReplanService:
        """A replan over `milestone_preflights()`, the program's board, the program's records and the real watch, as
        `bootstrap/` builds it."""
        ports = self.app.ports.runs
        return ReplanService(self.milestone_preflights(), ports.board, ports.records, PlanWatchService)
```

Add this module-level function directly above `def events(w: Wired) -> list[tuple[str, str]]:`, with two blank lines
before and after it:

```python
async def to_completion[T](work: Callable[[], T]) -> T:
    """The result of `work`, a call with no arguments, run on a worker thread with the caller's context copied; an
    exception of `work` propagates. It is awaited to its end even when the awaiting task is cancelled; once `work` has
    ended, the cancellation propagates."""
    future = asyncio.get_running_loop().run_in_executor(None, copy_context().run, work)
    try:
        return await asyncio.shield(future)
    except asyncio.CancelledError:
        while not future.done():
            try:
                await asyncio.wait({future})
            except asyncio.CancelledError:
                continue
        if not future.cancelled():
            future.exception()
        raise
```

`asyncio` and `Callable` are already imported in `wired.py`. Do not import anything from
`milestone_engine_service.py` for this.

- [ ] **Step 2: Update the existing call sites and the one assertion**

In `tests/modules/runs/application/services/test_replan_service.py`:

Replace the import block at the top (lines 1-30) with:

```python
import asyncio
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.edges import NOW, REPO
from tests.modules.runs.application.services.milestone_program import (
    HANG_GUARD,
    PREFIX,
    Held,
    a_board,
    a_story,
    branch,
    finished,
    run_id,
    two_stories,
    written,
)
from tests.modules.runs.application.wired import (
    CardSeed,
    Wired,
    added,
    events,
    marked,
    moved,
    rechained,
    to_completion,
)
from unlit.modules.runs.application.logic.built_tree import missed_marks
from unlit.modules.runs.application.logic.claim_keys import card_claim
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
from unlit.modules.runs.application.services.replan_service import ReplanService, WatchFactory
from unlit.modules.runs.domain.errors import CardShapeError
from unlit.modules.runs.domain.models import Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runs.domain.preflight import MilestonePreflight
from unlit.modules.runs.domain.published import CardNode
from unlit.modules.runs.domain.resume import MILESTONE_WORKFLOW
```

In `replan_of` (line 81-83), the `asyncio.run(...)` becomes:

```python
    return asyncio.run(
        service.replan(
            pre, watched, accepted=accepted, waited=to_completion, commands=["true"], allow_no_verification=False,
        ),
    )
```

In `test_a_card_added_gives_a_plan_that_holds_it_and_keeps_the_runs_own_record`, replace the last line
`assert result.after == result.before` with this stricter assertion (the events before, plus exactly one `warning` of
this run; the statuses equal):

```python
    assert result.after == ([*result.before[0], (run_id(w), "warning")], result.before[1])
```

In `test_a_resumed_run_whose_mark_was_repaired_has_nothing_to_plan` (line 177):

```python
    watch = ReplanService(
        w.milestone_preflights(), w.app.ports.runs.board, w.app.ports.runs.records, keeping(handed),
    ).watch(pre)
```

In `test_a_replan_reads_the_board_off_the_loop` (lines 199-201) and in `test_a_replan_makes_the_preflight_off_the_loop`
(lines 298-300), the task becomes:

```python
        replan = asyncio.create_task(
            service.replan(
                pre, watch, accepted=None, waited=to_completion, commands=["true"], allow_no_verification=False,
            ),
        )
```

In `test_a_replan_makes_the_preflight_off_the_loop` (line 291):

```python
    service = ReplanService(preflights, w.app.ports.runs.board, w.app.ports.runs.records, PlanWatchService)
```

These are call-site edits. No other assertion changes.

- [ ] **Step 3: Write the helpers and the four failing notice tests**

Add these helpers to `test_replan_service.py` directly after `def remaining_ids(...)` (line 119 today). They are
shared by every notice test, so no test repeats the same statements (guard `no-duplicates`):

```python
def replan_notices(w: Wired) -> list[tuple[str, dict[str, Any]]]:
    """Each `board_replan` warning the store holds, of every run, oldest first, as `(run_id, payload)`."""
    warnings = [run for run, kind in events(w) if kind == "warning"]
    return [
        (run, payload) for run, payload in zip(warnings, written(w, "warning"), strict=True)
        if payload.get("code") == "board_replan"
    ]


def noticed(w: Wired, pre: MilestonePreflight, change: Change) -> tuple[Replanned, list[tuple[str, str]]]:
    """One replan of the run of `pre` after `change`, as `replanned` makes it, with the events the replan added to the
    store, `(run_id, kind)` oldest first; it asserts that the replan queued no comment."""
    outbox = w.app.ports.runs.outbox
    seen: list[tuple[list[tuple[str, str]], Sequence[object]]] = []

    def changed(w: Wired) -> Mapping[str, str]:
        ids = change(w)
        seen.append((events(w), outbox.pending_comments(None, None)))
        return ids

    result = replanned(w, pre, changed)
    [(before, queued)] = seen
    assert outbox.pending_comments(None, None) == queued
    return result, events(w)[len(before):]


def four_changes(w: Wired) -> Mapping[str, str]:
    """`d0`, `done`, then `n1` added under `B`, `d0`'s branch cut; `a2` canceled; `b1` moved under `A`, blocked by `a1`."""
    ids = added(w, [CardSeed("d0", parent="B", status="done"), CardSeed("n1", parent="B", blocked_by=["d0"])])
    finished(replace(w, ids={**w.ids, **ids}), "d0")
    marked(w, "a2", "canceled")
    moved(w, "b1", "A")
    rechained(w, "b1", "a1")
    return ids


def swapped(w: Wired) -> Mapping[str, str]:
    """`a2` before `a1` in `A`: `a2` blocked by nothing, `a1` blocked by `a2`."""
    rechained(w, "a2")
    rechained(w, "a1", "a2")
    return {}
```

Why this board is accepted (`two_stories` is `A`: `a1`, then `a2`; `B`: `b1`). After `four_changes`, `A` holds `a1`
then `b1` (blocked by `a1`) and the canceled `a2`. Only live siblings count as links, so `A` is one chain. `B` holds
`d0` (`done`, with its branch cut from `main` by `finished`) then `n1`. The finished card comes first, so no open card
stands before a finished one. `b1` has only a `pending` row and was never built, so the built-work check passes. The
expected lists are `added == [n1]` (`d0` is finished, so it is not remaining) and `removed == [a2]`. `b1` is remaining
in both plans, so it is in neither list.

Add these four tests at the end of the file:

```python
def test_a_replan_is_one_notice_that_names_only_cards_the_new_plan_will_build():
    w = two_stories()
    pre = fresh(w)

    result, new = noticed(w, pre, four_changes)

    ids = result.ids
    [(run, notice)] = replan_notices(w)
    assert (new, run, sorted(notice), notice["code"], notice["added"], notice["removed"]) == (
        [(run_id(w), "warning")], run_id(w), ["added", "code", "removed", "text"], "board_replan", [ids["n1"]],
        [ids["a2"]],
    )
    assert isinstance(notice["text"], str) and notice["text"]


def test_a_change_that_moves_no_card_still_gives_one_notice_with_two_empty_lists():
    w = two_stories()
    pre = fresh(w)

    result, new = noticed(w, pre, swapped)

    [(run, notice)] = replan_notices(w)
    assert (result.answer is pre, new, run, notice["code"], notice["added"], notice["removed"]) == (
        False, [(run_id(w), "warning")], run_id(w), "board_replan", [], [],
    )


def test_a_notice_the_records_refuse_propagates_and_the_watch_still_asks(monkeypatch: pytest.MonkeyPatch):
    w = two_stories()
    pre = fresh(w)
    records = w.app.ports.runs.records
    watch = w.replans().watch(pre)

    def refused(*_: object, **__: object) -> None:
        raise ValueError("refused")

    with w.engine().recorded(pre):
        with_a3(w)
        monkeypatch.setattr(records, "record_notice", refused)
        with pytest.raises(ValueError, match="refused"):
            replan_of(w, pre, watch)

    assert (watch.asked, replan_notices(w)) == (True, [])


def test_a_refused_replan_writes_no_notice():
    w = an_open_card_before_a_finished_one()
    pre = fresh(w)

    with pytest.raises(CardShapeError):
        replanned(w, pre, with_b3, accepted=pre.milestone_card)

    assert replan_notices(w) == []
```

Note: `test_a_refused_replan_writes_no_notice` already passes before Step 5, because a refused preflight never
reached any write. It pins Review Focus line 2. The other three new tests must fail in Step 4.

If the preflight refuses the `four_changes` board (a `CardShapeError` from `noticed` in the first test), the spec
allows two boards in one test. Split `four_changes` into `joined_and_finished` (the `d0`/`n1` lines) on one
`two_stories()` and `canceled_and_moved` (the `a2`/`b1` lines) on a second `two_stories()`. Each gets its own
`noticed` call and the same notice-shape assertion. Expect `added == [n1], removed == []` on the first board and
`added == [], removed == [a2]` on the second. Say so in the report.

- [ ] **Step 4: Run the file to see the new tests fail**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_replan_service.py`
Expected: FAIL. Every test that calls `replan` fails with `TypeError: ReplanService.__init__() takes 4 positional
arguments but 5 were given` (from `w.replans()` or the hand-built services) or `TypeError: ... got an unexpected
keyword argument 'waited'`. Only tests that never build a `ReplanService` may pass.

- [ ] **Step 5: Implement the notice in the service**

Replace the whole of `unlit/modules/runs/application/services/replan_service.py` with:

```python
import asyncio
import dataclasses
from collections.abc import Awaitable, Callable, Collection, Sequence
from functools import partial
from pathlib import Path
from typing import Any

from unlit.modules.runs.application.logic.built_tree import missed_marks
from unlit.modules.runs.application.logic.pending_work import plan_changes
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.services.milestone_preflight_service import MilestonePreflightService
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
from unlit.modules.runs.domain.preflight import MilestonePreflight
from unlit.modules.runs.domain.published import CardNode

WatchFactory = Callable[[RunsBoard, Path, CardNode, Collection[str]], PlanWatchService]
"""Builds the watch of one run over the board given, at the repository root given, holding the milestone node given as
its measure and the card ids given as built, from `(board, root, milestone, built)`; `PlanWatchService` itself is one."""

Waited = Callable[[Callable[[], Any]], Awaitable[Any]]
"""Given a call with no arguments, runs it on a worker thread with the caller's context copied and awaits it to its end,
even when the awaiting task is cancelled; after the call has ended, the cancellation propagates. Its result is the
call's result; an exception of the call propagates."""


class ReplanService:
    """Answers, for a milestone run that is being driven, whether its plan still stands or what the new plan is.

    Holds no state of any run: every call takes all it needs from its arguments, so calls for different runs, on one
    event loop or on several threads, never see each other. Construction reads and writes nothing. Its only write is
    the one `board_replan` notice of each replan that plans again, made through `records` by the `waited` given;
    nothing it does writes to the board or git.
    """

    def __init__(
        self, preflight: MilestonePreflightService, board: RunsBoard, records: RunRecords, watches: WatchFactory,
    ) -> None:
        self._preflight = preflight
        self._board = board
        self._records = records
        self._watches = watches

    def watch(self, pre: MilestonePreflight) -> PlanWatchService:
        """A new watch of the run of `pre`, built by `watches` over the board at `pre.root`, holding
        `pre.milestone_card`, with built every subtask id of `missed_marks(pre.milestone_card, pre.plan)` in the order
        it gives. Reads and writes nothing and raises nothing of its own."""
        return self._watches(self._board, pre.root, pre.milestone_card, _built(pre))

    async def replan(
        self,
        pre: MilestonePreflight,
        watch: PlanWatchService,
        *,
        accepted: CardNode | None,
        waited: Waited,
        commands: Sequence[str],
        allow_no_verification: bool,
    ) -> MilestonePreflight:
        """The preflight in force for the held run of `pre` once the board is read again, `watch` being that run's watch.

        When `watch.asked` is false, `watch.pick(None)` is made on a worker thread; when it answers `True` the answer is
        `pre` itself, nothing is recorded and `waited` is not called. Otherwise, with no pick when `watch.asked` is
        true, the resume preflight of the run `pre.run_id` at `pre.root` is made on a worker thread with `accepted`,
        `commands` and `allow_no_verification`, as `unlit resume` makes it. Then exactly one notice is recorded through
        `waited`, by `record_notice("warning", payload)` with no story id and no card id, in the run the calling context
        holds: the payload is exactly `code` `board_replan`, `text` (one plain sentence naming how many cards joined and
        how many left), and `added` and `removed`, the two sorted lists of `plan_changes(pre.plan, new plan,
        watch.taken)`. No comment is written. Only after the notice is `watch.replanned` given the new milestone node,
        the subtask ids of its `missed_marks` and the id of every remaining subtask of the new plan, in census order;
        and the answer is `pre` with `milestone_card`, `plan`, `levels`, `tips`, `keys` and `warnings` of the new
        preflight, every other field `pre`'s.

        An exception of the pick or of the preflight propagates unchanged, with no notice written and `watch.replanned`
        not called. An exception of `record_notice` (`LeaseLostError`, `ValueError`) propagates through `waited` and
        `watch.replanned` is not called; a store refusal it swallows lets the replan go on. When the awaiting task is
        cancelled while the notice is written, the write ends first, then the cancellation propagates and
        `watch.replanned` is not called. The event loop stays free during both reads.
        """
        if not watch.asked and await asyncio.to_thread(watch.pick, None):
            return pre
        new = await asyncio.to_thread(
            self._preflight.preflight,
            None,
            root=pre.root,
            resume_run_id=pre.run_id,
            accepted=accepted,
            commands=commands,
            allow_no_verification=allow_no_verification,
        )
        changes = plan_changes(pre.plan, new.plan, watch.taken)
        await waited(partial(self._records.record_notice, "warning", _notice(changes)))
        remaining = [subtask.id for story in new.plan.stories for subtask in remaining_subtasks(story)]
        watch.replanned(new.milestone_card, _built(new), remaining)
        return dataclasses.replace(
            pre,
            milestone_card=new.milestone_card,
            plan=new.plan,
            levels=new.levels,
            tips=new.tips,
            keys=new.keys,
            warnings=new.warnings,
        )


def _built(pre: MilestonePreflight) -> list[str]:
    return [card for _story, cards in missed_marks(pre.milestone_card, pre.plan) for card in cards]


def _notice(changes: dict[str, list[str]]) -> dict[str, object]:
    joined, left = changes["added"], changes["removed"]
    text = (
        "The board changed while the run was driven, so it planned again: "
        f"{_cards(len(joined))} joined, {_cards(len(left))} left."
    )
    return {"code": "board_replan", "text": text, "added": joined, "removed": left}


def _cards(count: int) -> str:
    return "1 card" if count == 1 else f"{count} cards"
```

`plan_changes` must be read before `watch.replanned`, which this order guarantees. The pick and the preflight stay on
`asyncio.to_thread` (B6). Only the write goes through `waited`.

- [ ] **Step 6: Run the file to see it pass**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_replan_service.py`
Expected: PASS, every test. If an existing test other than the edited assertion fails, stop and report it (stop
condition). If a `board_replan` event has a run id other than `run_id(w)`, stop and report it.

- [ ] **Step 7: Lint and architecture check**

Run: `uv run ruff check` then `uv run xarch check --strict`
Expected: both clean (ruff rule PT012 refuses more than one statement inside `pytest.raises`: keep `monkeypatch.setattr` outside it). If `xarch` reports `Waited` under `dead-code.untested`, import `Waited` in
`test_replan_service.py` (add it to the `replan_service` import line) and annotate the helper `replan_of`'s call
with a local `waited: Waited = to_completion` passed as `waited=waited`. Do not change the profile or any guard. If
`no-duplicates` reports `to_completion` against `_to_completion`, stop and report it. Do not import the private
function.

- [ ] **Step 8: Check the size**

Run: `git diff -M --numstat`
Expected: the three files total under 300 changed lines (about 250 with both tasks' tests, measured).

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/runs/application/services/replan_service.py tests/modules/runs/application/wired.py \
  tests/modules/runs/application/services/test_replan_service.py
git commit -m "feat(runs): a replan writes one board_replan notice of the cards that joined and left

The one existing assertion that changed, in
test_a_card_added_gives_a_plan_that_holds_it_and_keeps_the_runs_own_record, is now stricter: the events
after are the events before plus exactly one warning of the run."
```

(The executor adds the repository's `Plan-Hash` and `Co-Authored-By` trailers as its workflow requires.)

---

### Task 2: A cancellation during the notice waits for the write

**Files:**
- Test: `tests/modules/runs/application/services/test_replan_service.py` (one new test at the end)

**Interfaces:**
- Consumes: `ReplanService.replan(..., waited=...)`, `to_completion`, `replan_notices(w)` from Task 1; `Held`
  (`tests/modules/runs/application/services/milestone_program.py:87`; `Held(when)` holds the first call for which
  `when(*args)` is true until `go` is set, sets `entered` when it starts holding, and appends to `released` whether `go`
  came within `HANG_GUARD`); `HANG_GUARD`.
- Produces: nothing used later.

- [ ] **Step 1: Write the cancellation test**

Add at the end of `test_replan_service.py`:

```python
def test_a_cancellation_during_the_notice_is_held_until_the_notice_is_written(monkeypatch: pytest.MonkeyPatch):
    w = two_stories()
    pre = fresh(w)
    records = w.app.ports.runs.records
    hold = Held(lambda *args: args[1].get("code") == "board_replan")
    service = w.replans()
    watch = service.watch(pre)

    async def cancelled() -> tuple[bool, bool, bool]:
        replan = asyncio.create_task(
            service.replan(
                pre, watch, accepted=None, waited=to_completion, commands=["true"], allow_no_verification=False,
            ),
        )
        entered = await asyncio.to_thread(hold.entered.wait, HANG_GUARD)
        replan.cancel()
        for _ in range(5):
            await asyncio.sleep(0)
        held = replan.done()
        hold.go.set()
        try:
            await replan
        except asyncio.CancelledError:
            return entered, held, True
        return entered, held, False

    with w.engine().recorded(pre):
        with_a3(w)
        monkeypatch.setattr(records, "record_notice", hold.before(records.record_notice))
        entered, held, ended_cancelled = asyncio.run(cancelled())

    notices = [run for run, _payload in replan_notices(w)]
    assert (entered, held, ended_cancelled, hold.released, notices, watch.asked) == (
        True, False, True, [True], [run_id(w)], True,
    )
```

How it works: `with_a3` makes the board drift, so `watch.pick(None)` answers `False` and `watch.asked` becomes `True`.
The preflight runs, then `record_notice("warning", payload)` is held on its worker thread. `await asyncio.sleep(0)` is
a yield to the loop, not a wait on time. It lets the cancellation reach the task while the write is held. `held` must
be `False`: `to_completion` keeps the task alive until the write ends. After `go`, the write lands in the store under
the run that `recorded(pre)` holds (the context was copied to the worker). The task then ends with `CancelledError`
before `watch.replanned`, so `watch.asked` is still `True`. No test asserts on the wall clock. `HANG_GUARD` only
bounds a hang.

- [ ] **Step 2: Run it**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_replan_service.py -k cancellation`
Expected: PASS. Task 1's `waited`/`to_completion` already supplies this behavior, so this test pins the contract.
To confirm that it can fail, change `waited=to_completion` in the test to `waited=asyncio.to_thread` for one run. It
must then FAIL (`held` is `True` or the notice order breaks). Put `to_completion` back before you go on.

- [ ] **Step 3: Run the whole file, lint and architecture check**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_replan_service.py`
Then: `uv run ruff check` and `uv run xarch check --strict`
Expected: all PASS / clean.

- [ ] **Step 4: Check the size**

Run: `git diff -M --numstat HEAD~1` (Task 1's commit plus this change against the base)
Expected: total under 300 changed lines.

- [ ] **Step 5: Commit**

```bash
git add tests/modules/runs/application/services/test_replan_service.py
git commit -m "test(runs): a cancellation during the replan notice waits for the write"
```

---

## Self-review against the card

- B1 constructor `ReplanService(preflight, board, records, watches)`, construction touches nothing: Task 1 Step 5.
- B2 `Waited` at module level with its contract docstring: Task 1 Step 5.
- B3 `waited: Waited` required, no default, keyword-only, between `accepted` and `commands`: Task 1 Step 5.
- B4 notice: one `record_notice("warning", payload)` through `waited`, no story or card id, exact keys, `plan_changes`
  read before `watch.replanned`, sorted lists, sentence ending in a full stop, no comment, the right run only: Task 1
  Step 5. Tests 1 and 2 cover keys, lists, the run and no comment. The `pre` answer writes nothing (existing tests
  unchanged). Preflight raises means no notice (new `test_a_refused_replan_writes_no_notice`, plus the existing test).
  `record_notice` raises means it propagates and `watch.replanned` is not called (new test with `ValueError`). A store
  refusal swallowed by `record_notice` follows its own contract; this service adds no code for it.
- B5 cancellation: Task 2.
- B6 reads stay on `asyncio.to_thread`: unchanged code. The existing off-the-loop tests keep passing with
  `waited=to_completion`.
- B7 docstrings: class and `replan` docstrings in Task 1 Step 5.
- B8 rig: `Wired.replans()` with `ports.records` and a docstring that names the records; `to_completion` written in
  `wired.py`, with no `stop` argument and without importing `_to_completion`: Task 1 Step 1.
- Existing-test edits: call sites (Step 2) and the one stricter assertion (Step 2). The commit body names it.
- Stop conditions: the run-id check (Task 1 Step 6, every test through `replan_notices`), the size check (Task 1
  Step 8, Task 2 Step 4), other failing tests (Task 1 Step 6), and no new field, kind, table or command (none is
  added).
- Type consistency: `to_completion`, `replan_notices`, `noticed`, `four_changes`, `swapped`, `with_a3`, `with_b3`,
  `an_open_card_before_a_finished_one`, `replanned`, `replan_of`, `fresh` and `Replanned` all have the same names in
  every task, and all exist in the file or are added in Task 1.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text a446e686 -->
