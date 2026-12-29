# 4.5 runs: a board that cannot be planned is waited for, then given up — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `ReplanService.replan` waits for a misshapen board (a pause of 60 s between reads), gives up with
`PlanRefused(<text>)` after 30 reads with one refusal or 240 refused reads in all, and answers `None` once a stop is
requested.

**Architecture:** A new frozen value `PlanRefused` in `unlit/modules/runs/domain/preflight.py`. `ReplanService` gains a
`pause: Pause` constructor argument and wraps today's one read (pick, preflight) in a loop that counts refused reads
in two local counters; the notice and `watch.replanned` stay as today, made only after a sound read. The test rig
`Wired.replans` gains an optional `pause` whose default fails the test instead of sleeping.

**Tech Stack:** Python 3, asyncio, pytest (`-n 4` with xdist in the gate), ruff, `xarch`.

**Spec:** `docs/superpowers/specs/4-5-runs-a-board-that-d532f322.md` (copied in full below under "The card").

**Size, measured:** this plan was applied to `4302660c` in a scratch worktree and its tests, `ruff check` and
`xarch check --strict` passed there. `git diff -M --numstat` then gave about 375 counted lines after Task 2 and 457
(403 added, 54 deleted) with Task 3, against the card's estimate of 250. The card says that past 300 the implementer
stops and says so. So the tasks follow the card's split, and Task 2 Step 6 stops the card after Task 2's commit;
Task 3 runs only when the owner or the run's manager lifts that stop.

## The card (the spec of this plan)

## 4.5 runs: a board that cannot be planned is waited for, then given up

Card `d532f322`, plan key `live-board-3/replan-wait`, after 4.4. About 250 counted lines, code and tests together.

Parent design: `docs/superpowers/specs/2026-12-28-live-board-3-design.md` on the branch `docs/live-board-3-spec`
(read it with `git show docs/live-board-3-spec:docs/superpowers/specs/2026-12-28-live-board-3-design.md`). Line
numbers below are of that file.

Where this card differs from the plan or the design, the card is right (card text, "This card stands alone").

### Goal

A misshapen board holds the replan of a running milestone for at most 30 reads with one refusal, and for at most 240
refused reads in all, one pause of `BLOCKER_POLL_SECONDS` (60 s) apart. A stop requested on the run's `StopSignal`
(a pause or a cancel) ends the wait with no plan.

Why wait at all: adding a card and chaining it are two commands, so in every ordinary edit the board is misshapen
for a moment (design D4, lines 360-378: "end the run at once (adding a card and chaining it are two commands)" is
rejected).

### Inherited constraints

| Constraint | Source |
|---|---|
| `BLOCKER_POLL_SECONDS` between reads; `BOARD_WAIT_POLLS = 30` reads with the same refusal; the count starts again when the refusal changes; `BOARD_WAIT_LIMIT = 240` refused reads in one wait whatever the texts | design D4, lines 362-365; `R-WAIT`, line 223 |
| The text of a refusal is `<error type name>: <message>` | design D4, line 366 |
| A pause or a cancel wins over a replan | `R-CONTROL`, line 224 |
| `stop.stop_requested()` before a read answers `None` | design 6.2, line 577 (step 1) |
| The wait is seen by a pause or cancel "after the pause in flight, at most 60 s later" | design 6.3, line 706 |
| `PlanRefused(detail)` is a new frozen value in `domain/preflight.py` | design 6.2, lines 569-571 |
| `ReplanService` is handed `pause` (the design also lists `clock`; this card does not add it) | design 6.2, line 563; card |
| Only these six errors are refused reads: `CensusOrderError`, `DependencyCycleError`, `CardShapeError`, `StoryBlockedError`, `ClaimedError`, `NotResumableError`. The design's further ones (`BoardError`, `WorkflowStepError`, `RecordsRefusedError`, `BoardLockError`) and the `ClaimedError` text without pid, host and heartbeat age belong to 4.6 | card (it is right over design D4, lines 366-371) |

### Behaviour

#### `PlanRefused`

`PlanRefused(detail: str)` is a frozen dataclass in `unlit/modules/runs/domain/preflight.py`, in the shape of the
other values there (`MilestonePreflight`, `BoardReread`): a contract docstring, equal by value, assigning a field
raises `FrozenInstanceError`. Contract: the board could not be planned, and `detail` is why: the text
`<error type name>: <message>` of the last refused read.

#### `ReplanService`

- Constructor: `ReplanService(preflight, board, records, pause: Pause, watches)`. `Pause` and `BLOCKER_POLL_SECONDS`
  (60.0) are imported from `unlit/modules/runs/application/services/board_milestone_service.py` (that file is not
  edited). Construction still reads and writes nothing.
- Module constants of `replan_service.py`, each with a docstring after the assignment (the module's style for
  `WatchFactory` and `Waited`):
  - `BOARD_WAIT_POLLS = 30`: the refused reads with one text after which a replan gives up;
  - `BOARD_WAIT_LIMIT = 240`: the refused reads of one replan, whatever their texts, after which it gives up.
- `async replan(pre, watch, stop: StopSignal, *, accepted, waited, commands, allow_no_verification) ->
  MilestonePreflight | PlanRefused | None`. `StopSignal` is `unlit.kernel.stop.StopSignal`; `stop` is positional,
  after `watch`.

`replan` is a loop of reads:

1. `stop.stop_requested()` is asked before every read, the first included. When it answers `True` the answer is
   `None`: nothing more is read, written, or paused.
2. One read is exactly what `replan` does today (4.3, 4.4): when `watch.asked` is false, `watch.pick(None)` on a
   worker thread, and `True` answers `pre`; otherwise the resume preflight on a worker thread, then the one
   `board_replan` notice through `waited`, then `watch.replanned(...)`, then the new `MilestonePreflight`. A read that
   succeeds ends the loop with that answer.
3. A refused read is a read whose pick or preflight raises `CensusOrderError`, `DependencyCycleError`,
   `CardShapeError`, `StoryBlockedError`, `ClaimedError` or `NotResumableError` (all of
   `unlit/modules/runs/domain/errors.py`). Its text is `f"{type(error).__name__}: {error}"`. A refused read writes no
   notice and does not call `watch.replanned`; the watch stays asked, so the next read goes straight to the preflight.
4. Two counts, local variables of the call (a second call starts from zero; the service keeps no state): the refused
   reads of the call, and the refused reads in a row with the current text. The second starts again at one when the
   text differs from the text of the refused read before it (a changed refusal means a person is at work on the
   board).
5. When the same-text count reaches `BOARD_WAIT_POLLS` (30) or the call's count reaches `BOARD_WAIT_LIMIT` (240), the
   answer is `PlanRefused(<the text of that last refused read>)`, with no pause after it. Before that,
   `await pause(BLOCKER_POLL_SECONDS)`, then back to 1.
6. Any other exception, of the pick, the preflight, the notice, `watch.replanned` or the pause, propagates unchanged
   and ends the call. `asyncio.CancelledError` is never caught.

Consequences a caller can rely on:

- A board never fixed: 30 reads, 29 pauses, `PlanRefused` of the refusal's text.
- Two refusals in turn: the same-text count never passes 1, so 240 reads, 239 pauses, `PlanRefused` of the 240th text.
- A board fixed during the k-th pause: k + 1 reads, k pauses, then the answer of a sound read (`pre` or a new plan).
- A stop requested during a pause: no read after that pause; the answer is `None`.
- The `seconds` handed to every pause are `60.0`.

The `replan` docstring is rewritten to this contract (return type, `stop`, the wait, `PlanRefused`, `None`, the
pause), keeping every sentence of the read that still holds (worker threads, the one notice through `waited`,
cancellation during the notice). The class docstring stays true: the only write is still the one `board_replan`
notice.

#### `Wired.replans`

`tests/modules/runs/application/wired.py`: `Wired.replans(self, pause: Pause | None = None) -> ReplanService` hands
`pause` to `ReplanService` after `ports.records`. With none given, it hands a coroutine function that, when awaited,
**raises** `AssertionError` whose message names the `text` of the last event of the store, of any run and any kind,
whose payload has `code` `board_change_refused`, or says that there is no `board_change_refused` notice yet (4.6
writes them; today there is never one). A run that waits for its board in a test that did not script the wait is a
defect: it must fail the test, not hang the suite. `endless` is not used. The docstring of `replans` says this.

`Pause` is already imported in `wired.py` (from `board_run_service`); reading the events follows `events(w)` in the
same file (the `events` table, oldest first by `seq`; no rows while there is no table).

### The two existing tests that this contract replaces

Two tests of `tests/modules/runs/application/services/test_replan_service.py` assert the old contract, that a refused
preflight propagates out of `replan`:

- `test_a_refused_replan_propagates_and_the_watch_still_asks` (`pytest.raises(CardShapeError)`);
- `test_a_refused_replan_writes_no_notice` (`pytest.raises(CardShapeError)`).

Under this card a refusal is waited for, so both would fail (with the default pause, by `AssertionError`). The card
changes exactly this contract, so these two tests are rewritten to the new one, keeping every fact they pinned and
making them stricter, not looser:

- `test_a_refused_replan_answers_refused_and_the_watch_still_asks`: same board and change (`with_b3` on
  `an_open_card_before_a_finished_one`, `accepted=pre.milestone_card`), a scripted pause; the answer is
  `PlanRefused("CardShapeError: " + str(<the error of resume_of(w, pre, accepted=pre.milestone_card)>))`, its
  message starts with `"CardShapeError: stack: "`, and `watch.asked` is still `True`.
- `test_a_refused_replan_writes_no_notice`: the same refused replan with a scripted pause; `replan_notices(w) == []`.

Every other existing test changes only by handing `stop` (a fresh `StopSignal()`) to `replan` and, for the two
direct constructions of `ReplanService`, a `pause`; their assertions are not edited. The helpers `replan_of` and
`replanned` gain an optional `pause` (and `stop`) passed through. If any other existing test fails, stop and report.

### Tests

All in `tests/modules/runs/application/services/test_replan_service.py` unless named otherwise. Tier: application
service tests, because the contract is `ReplanService.replan`'s and the card's rule is real code wired as
`bootstrap/` wires it (`Wired`), with the real board, store and git in the sandbox; only the pause (an edge: the
sleep) is scripted. Each runs inside `with w.engine().recorded(pre):` as the existing ones do. No test sleeps or
reads the clock; the scripted pause is an `async def` that appends its `seconds` to a list and may change the board
or request the stop, so no test needs real seconds.

| Test | Board and pause | Expected |
|---|---|---|
| `test_an_unsound_board_is_read_again_after_each_pause_until_it_is_sound` | `two_stories`; inside the held run, a card `a3` added under `A` with no blocker (refused); the 2nd pause chains it (`rechained(w, "a3", "a2")`) | seconds `[60.0, 60.0]`; the answer is a `MilestonePreflight` whose story `A` holds `a1`, `a2`, `a3` |
| `test_a_board_never_fixed_answers_refused_after_thirty_reads` | the refused board of the test above, never fixed | 29 pauses, each `60.0`; the answer `== PlanRefused(<"CardShapeError: " + message of the direct resume preflight>)` |
| `test_a_refusal_that_changed_is_counted_from_one_again` | the refused board; at one chosen pause (say the 10th) the refusal changes to another refused shape (for example a second unchained card, or a cycle with `blocked_into_a_cycle`), then never changes again | 10 + 29 = 39 pauses; the detail is the second text, which differs from the first |
| `test_refusals_that_keep_changing_end_at_the_limit` | two refused texts in turn, one per read | 239 pauses; the detail is the 240th read's text |
| `test_a_stop_requested_during_the_wait_ends_it_with_no_plan` | the refused board; the 1st pause calls `stop.request("pause")` | answer `None`; seconds `[60.0]`; exactly one preflight read was made (count the reads by wrapping the preflight, as `Held` does) |
| `test_an_unexpected_error_propagates` | the board's `tree` (or the preflight) raises `RuntimeError("boom")` | `pytest.raises(RuntimeError, match="boom")`; no pause made |
| `test_a_wait_the_test_did_not_script_fails_it` | the refused board, `w.replans()` with no pause | `pytest.raises(AssertionError)` whose message says there is no `board_change_refused` notice yet |
| `test_a_refused_replan_answers_refused_and_the_watch_still_asks` | rewritten, above | above |
| `test_a_refused_replan_writes_no_notice` | rewritten, above | above |

In `tests/modules/runs/domain/test_preflight.py` (domain tier, a pure value): `test_a_plan_refused_is_frozen_and_equal_by_value`,
in the shape of `test_a_board_preflight_is_frozen_and_equal_by_value`: assigning `detail` raises
`FrozenInstanceError`; two values with one detail are equal; `detail` reads back.

For the 239-pause test, 240 real preflights over the sandbox board are the honest way; if they make the test slow,
the planner may wrap the service's preflight (as existing tests already wrap it with `monkeypatch.setattr(preflights,
"preflight", ...)`) so that every other read raises a second refused error (for example a `DependencyCycleError`) and
the rest call through to the real, refused preflight. The test must not depend on time in either case.

Before the tests are written, the planner checks that a subtask added with no blocker beside a chained one is refused
by the resume preflight with `CardShapeError` (it is the `stack:` / chain check of `milestone_preflight_service.py`
and `assert_card_shape.py`); if it is not, use the refused change of `test_a_refused_replan_...` (`with_b3` on
`an_open_card_before_a_finished_one`) and fix it by a later pause instead.

### Error paths

- Refused read: counted, paused, read again; `PlanRefused` at a limit.
- Any other exception: propagates at once, no pause after it, no `PlanRefused`.
- An exception of the pause propagates (this is how the default `Wired` pause fails an unscripted test).
- `asyncio.CancelledError` during the pause or a read propagates; the notice write keeps today's `waited` behaviour.

### Out of scope

- Telling a person: the `board_change_refused` notice and the `compose_board_refused` comment, once per distinct
  text; `BoardError`, `WorkflowStepError`, `RecordsRefusedError`, `BoardLockError` as refused reads; the board, git or
  store that cannot be read; the `ClaimedError` text without pid, host and age (4.6).
- The text of a held card (4.7).
- The engine's use of `replan` and of `PlanRefused` (the run row `escalated`, the report), the reclaim and `prepare`
  steps, and the wiring in `bootstrap/` (later cards; today nothing in `unlit/` calls `ReplanService`).
- No new field, table, column, migration, event kind, run status, command, option or exit code. No edit of
  `board_milestone_service.py`, `models.py`, or the other files the card lists as not to be edited.

### Size

About 40 lines of code (`PlanRefused`, two constants, the loop, the docstring), about 20 in `wired.py`, about 150 in
tests (seven new tests, two rewritten, `stop`/`pause` handed in the helpers). Under 300. If `git diff -M --numstat`
passes 300, stop and say so; the split is `PlanRefused` and the loop with the domain test and the two rewritten tests
first, the five count and stop tests second.

### Checks of a step

- `uv run pytest -q tests/modules/runs/domain/test_preflight.py tests/modules/runs/application/services/test_replan_service.py`
- `uv run ruff check`
- `uv run xarch check --strict`

The verify step runs the gate (`uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`).

## Global Constraints

- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay (guard `no-comments`).
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- No test asserts on the wall clock or sleeps; only `wait_until` in `tests/modules/runs/runstore/wait.py` waits on a deadline. The scripted pause never sleeps.
- `BLOCKER_POLL_SECONDS` (60.0) and `Pause` are imported from `unlit/modules/runs/application/services/board_milestone_service.py`; that file is not edited.
- `BOARD_WAIT_POLLS = 30`, `BOARD_WAIT_LIMIT = 240`, each with a docstring after the assignment.
- The refusal text is exactly `f"{type(error).__name__}: {error}"`.
- Only `CensusOrderError`, `DependencyCycleError`, `CardShapeError`, `StoryBlockedError`, `ClaimedError`, `NotResumableError` are refused reads; `asyncio.CancelledError` is never caught.
- No new field, table, column, migration, event kind, run status, command, option or exit code. No edit of `board_milestone_service.py` or `models.py`. Nothing in `bootstrap/` changes.
- The `am` recordings in `tests/recordings/` are never edited. Never loosen a guard, a gate or an existing test.
- Temporary files only through `tempfile` or `tmp_path`.
- About 300 counted lines at most (`git diff -M --numstat`, plans not counted); if the card passes 300, stop and say so.
- Never run the whole suite or whole folders in a step; run the named test files. The verify step runs the gate.

## Review Focus

1. **A stop already requested before the replan starts** (a pause or cancel came in while the engine was between
   reads): a person expects nothing read, written or paused, and `None`. Pinned by
   `test_a_stop_requested_before_the_replan_reads_nothing` (Task 2).
2. **A second replan of the same service after one gave up** (the engine asks again on its next round): its counts
   must start from zero, since the service keeps no state, so it waits its full 30 reads again. Pinned by the second
   call in `test_a_board_never_fixed_answers_refused_after_thirty_reads` (Task 3).
3. **A cancellation that arrives during the pause** (the engine task is torn down): `asyncio.CancelledError` must
   propagate, never be swallowed as a refusal or turned into `None`. Pinned by
   `test_a_cancellation_during_the_pause_propagates` (Task 2).
4. **Each of the six refused errors, not only `CardShapeError`** (a claim held by another run, a cycle, a run no
   longer resumable): each must be waited for, and a sound read after them must give the new plan. Pinned by
   `test_each_refusal_of_the_board_is_waited_for` (Task 2).
5. **A board fixed during the wait writes exactly one `board_replan` notice**, not one per read: refused reads write
   nothing. Pinned by the `len(replan_notices(w)) == 1` assertion of
   `test_an_unsound_board_is_read_again_after_each_pause_until_it_is_sound` (Task 3).

---

## File map

| File | Change |
|---|---|
| `unlit/modules/runs/domain/preflight.py` | Add `PlanRefused` (Task 1) |
| `tests/modules/runs/domain/test_preflight.py` | Add `test_a_plan_refused_is_frozen_and_equal_by_value` (Task 1) |
| `unlit/modules/runs/application/services/replan_service.py` | `pause` argument, two constants, the wait loop, rewritten `replan` docstring (Task 2) |
| `tests/modules/runs/application/wired.py` | `Wired.replans(pause=None)`, new `unscripted(w)` (Task 2) |
| `tests/modules/runs/application/services/test_replan_service.py` | Helpers, five new tests, two rewritten, `stop`/`pause` handed in (Task 2); five count and stop tests (Task 3) |

Checked before writing: a subtask added under `A` of `two_stories()` with no blocker (`CardSeed("a3", parent="A")`)
is refused by the resume preflight with `CardShapeError` whose text starts `card shape: ` (`assert_card_shape` →
`unchained_subtasks`, called from `MilestonePreflightService._plan` on every resumed milestone run), and
`rechained(w, "a3", "a2")` makes `A` one chain again, so the refused board of the new tests is this one. A second
unchained subtask `a4` under `A` changes the problem count in that text, so it is a second, different refusal text.

---

### Task 1: The value `PlanRefused`

**Files:**
- Modify: `unlit/modules/runs/domain/preflight.py` (append after `BoardReread`, end of file)
- Test: `tests/modules/runs/domain/test_preflight.py`

**Interfaces:**
- Consumes: nothing.
- Produces: `PlanRefused(detail: str)`, a frozen dataclass in `unlit.modules.runs.domain.preflight`, equal by value.

- [ ] **Step 1: Write the failing test**

In `tests/modules/runs/domain/test_preflight.py`, change the import line

```python
from unlit.modules.runs.domain.preflight import BoardPreflight, CardPreflight, MilestonePreflight, RecordedMilestoneRun
```

to

```python
from unlit.modules.runs.domain.preflight import (
    BoardPreflight,
    CardPreflight,
    MilestonePreflight,
    PlanRefused,
    RecordedMilestoneRun,
)
```

and append at the end of the file:

```python
def test_a_plan_refused_is_frozen_and_equal_by_value():
    detail = "CardShapeError: card shape: a story is not one chain"
    refused = PlanRefused(detail)

    with pytest.raises(FrozenInstanceError):
        refused.detail = "other"  # type: ignore[misc]

    assert (refused == PlanRefused(detail), refused.detail) == (True, detail)
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/runs/domain/test_preflight.py`
Expected: collection error, `ImportError: cannot import name 'PlanRefused'`.

- [ ] **Step 3: Write the value**

Append to `unlit/modules/runs/domain/preflight.py`:

```python


@dataclass(frozen=True)
class PlanRefused:
    """The board could not be planned: `detail` is why, the text `<error type name>: <message>` of the last refused
    read. Equal by value."""

    detail: str
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/runs/domain/test_preflight.py`
Expected: all pass.

Run: `uv run ruff check unlit/modules/runs/domain/preflight.py tests/modules/runs/domain/test_preflight.py`
Expected: `All checks passed!` (if ruff's isort rule wants the import on one line or wrapped differently, run
`uv run ruff check --fix` on the test file and keep its result).

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/domain/preflight.py tests/modules/runs/domain/test_preflight.py
git commit -m "feat(runs): PlanRefused says why a board could not be planned"
```

---

### Task 2: A replan waits for a misshapen board, then gives up

**Files:**
- Modify: `unlit/modules/runs/application/services/replan_service.py` (whole file shown below)
- Modify: `tests/modules/runs/application/wired.py:272-276` (`Wired.replans`) and after `events` (`:528-535`), new `unscripted`
- Test: `tests/modules/runs/application/services/test_replan_service.py`

**Interfaces:**
- Consumes: `PlanRefused(detail: str)` from Task 1 (`unlit.modules.runs.domain.preflight`).
- Produces:
  - `ReplanService(preflight: MilestonePreflightService, board: RunsBoard, records: RunRecords, pause: Pause, watches: WatchFactory)`.
  - `async ReplanService.replan(pre, watch, stop: StopSignal, *, accepted, waited, commands, allow_no_verification) -> MilestonePreflight | PlanRefused | None`.
  - `BOARD_WAIT_POLLS: int = 30`, `BOARD_WAIT_LIMIT: int = 240` in `replan_service.py`.
  - In `tests/modules/runs/application/wired.py`: `Wired.replans(self, pause: Pause | None = None) -> ReplanService`
    and `unscripted(w: Wired) -> Pause`.

#### Step 1: Write the failing tests

- [ ] **1a. Imports of `test_replan_service.py`.** Replace the import block of the file (lines 1-42) with:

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
    unscripted,
)
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.built_tree import missed_marks
from unlit.modules.runs.application.logic.claim_keys import card_claim
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.services.board_milestone_service import Pause
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
from unlit.modules.runs.application.services.replan_service import ReplanService, WatchFactory
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.errors import (
    CardShapeError,
    CensusOrderError,
    ClaimedError,
    DependencyCycleError,
    NotResumableError,
    StoryBlockedError,
)
from unlit.modules.runs.domain.models import Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runs.domain.preflight import MilestonePreflight, PlanRefused
from unlit.modules.runs.domain.published import CardNode
from unlit.modules.runs.domain.resume import MILESTONE_WORKFLOW
```

- [ ] **1b. `Replanned.answer`.** In the dataclass `Replanned`, change

```python
    answer: MilestonePreflight
```

to

```python
    answer: MilestonePreflight | PlanRefused | None
```

- [ ] **1c. `replan_of` and `replanned`.** Replace the two functions (today lines 86-109) with:

```python
def replan_of(
    w: Wired, pre: MilestonePreflight, watch: PlanWatchService | None = None, *, accepted: CardNode | None = None,
    pause: Pause | None = None, stop: StopSignal | None = None, service: ReplanService | None = None,
) -> MilestonePreflight | PlanRefused | None:
    """What one replan of the run of `pre` answers by `service` (`w.replans(pause)` when none is given) over `watch`
    (the service's `watch(pre)` when none is given), with the suite `true` and `stop` (a fresh `StopSignal` when none
    is given)."""
    replans = w.replans(pause) if service is None else service
    watched = replans.watch(pre) if watch is None else watch
    return asyncio.run(
        replans.replan(
            pre, watched, StopSignal() if stop is None else stop, accepted=accepted, waited=to_completion,
            commands=["true"], allow_no_verification=False,
        ),
    )


def replanned(
    w: Wired, pre: MilestonePreflight, change: Change = unchanged, *, accepted: CardNode | None = None,
    watch: PlanWatchService | None = None, pause: Pause | None = None,
) -> Replanned:
    """One replan of the run of `pre` while the run is held by the recorded stage, made after `change`, pausing with
    `pause` (`unscripted(w)` when none is given)."""
    with w.engine().recorded(pre):
        ids = {**w.ids, **change(w)}
        before = trail(w)
        answer = replan_of(w, pre, watch, accepted=accepted, pause=pause)
        return Replanned(answer, ids, before, trail(w))
```

- [ ] **1d. New helpers.** Insert right after `replanned` (before `keeping`):

```python
class Pauses:
    """A scripted pause that never sleeps: each `seconds` it is handed is added to `seconds`, then the n-th pause, from
    1, calls the step `steps` holds for n, when there is one."""

    def __init__(self, steps: Mapping[int, Callable[[], object]] | None = None) -> None:
        self.steps = dict(steps or {})
        self.seconds: list[float] = []

    async def __call__(self, seconds: float) -> None:
        self.seconds.append(seconds)
        step = self.steps.get(len(self.seconds))
        if step is not None:
            step()


def with_unchained_a3(w: Wired) -> Mapping[str, str]:
    """A subtask `a3` added under `A` with no blocker, so `A` is not one chain and the resume preflight refuses it."""
    return added(w, [CardSeed("a3", parent="A")])


def raising_at(error: Exception, *numbers: int) -> Callable[[int], None]:
    """A `read` for `reading` that raises `error` at each read whose number, from 1, is in `numbers`."""

    def read(number: int) -> None:
        if number in numbers:
            raise error

    return read


def reading(
    w: Wired, monkeypatch: pytest.MonkeyPatch, pause: Pause, read: Callable[[int], None] = lambda _number: None,
) -> tuple[ReplanService, list[int]]:
    """A replan as `w.replans(pause)` builds it, whose preflight first adds the number of that read, from 1, to the list
    answered and calls `read` with it, then makes the real preflight."""
    preflights = w.milestone_preflights()
    real = preflights.preflight
    reads: list[int] = []

    def counted(*args: Any, **kwargs: Any) -> MilestonePreflight:
        reads.append(len(reads) + 1)
        read(reads[-1])
        return real(*args, **kwargs)

    monkeypatch.setattr(preflights, "preflight", counted)
    ports = w.app.ports.runs
    return ReplanService(preflights, ports.board, ports.records, pause, PlanWatchService), reads
```

- [ ] **1e. Existing direct uses of the service.** Every existing assertion stays as it is. Only these edits:

In `test_a_resumed_run_whose_mark_was_repaired_has_nothing_to_plan`, change

```python
    watch = ReplanService(
        w.milestone_preflights(), w.app.ports.runs.board, w.app.ports.runs.records, keeping(handed),
    ).watch(pre)
```

to

```python
    watch = ReplanService(
        w.milestone_preflights(), w.app.ports.runs.board, w.app.ports.runs.records, unscripted(w), keeping(handed),
    ).watch(pre)
```

In `test_a_replan_makes_the_preflight_off_the_loop`, change

```python
    service = ReplanService(preflights, w.app.ports.runs.board, w.app.ports.runs.records, PlanWatchService)
```

to

```python
    service = ReplanService(
        preflights, w.app.ports.runs.board, w.app.ports.runs.records, unscripted(w), PlanWatchService,
    )
```

In each of `test_a_replan_reads_the_board_off_the_loop`, `test_a_replan_makes_the_preflight_off_the_loop` and
`test_a_cancellation_during_the_notice_is_held_until_the_notice_is_written`, change

```python
            service.replan(
                pre, watch, accepted=None, waited=to_completion, commands=["true"], allow_no_verification=False,
            ),
```

to

```python
            service.replan(
                pre, watch, StopSignal(), accepted=None, waited=to_completion, commands=["true"],
                allow_no_verification=False,
            ),
```

- [ ] **1f. Rewrite the two tests of the old contract.** Replace `test_a_refused_replan_propagates_and_the_watch_still_asks`
  (whole function) with:

```python
def test_a_refused_replan_answers_refused_and_the_watch_still_asks():
    w = an_open_card_before_a_finished_one()
    pre = fresh(w)
    watch = w.replans().watch(pre)
    pauses = Pauses()

    answer = replanned(w, pre, with_b3, accepted=pre.milestone_card, watch=watch, pause=pauses).answer

    with pytest.raises(CardShapeError) as direct:
        resume_of(w, pre, accepted=pre.milestone_card)
    assert isinstance(answer, PlanRefused)
    assert (answer, answer.detail.startswith("CardShapeError: stack: "), watch.asked, pauses.seconds) == (
        PlanRefused(f"CardShapeError: {direct.value}"), True, True, [60.0] * 29,
    )
```

and replace `test_a_refused_replan_writes_no_notice` (whole function) with:

```python
def test_a_refused_replan_writes_no_notice():
    w = an_open_card_before_a_finished_one()
    pre = fresh(w)

    answer = replanned(w, pre, with_b3, accepted=pre.milestone_card, pause=Pauses()).answer

    assert (isinstance(answer, PlanRefused), replan_notices(w)) == (True, [])
```

- [ ] **1g. The new tests of this task.** Append at the end of `test_replan_service.py`:

```python
def test_a_stop_requested_before_the_replan_reads_nothing(monkeypatch: pytest.MonkeyPatch):
    w = two_stories()
    pre = fresh(w)
    stop = StopSignal()
    stop.request("cancel")
    pauses = Pauses()
    service, reads = reading(w, monkeypatch, pauses)

    with w.engine().recorded(pre):
        with_a3(w)
        watch = service.watch(pre)
        before = trail(w)
        answer = replan_of(w, pre, watch, service=service, stop=stop)
        after = trail(w)

    assert (answer, pauses.seconds, reads, watch.asked, after) == (None, [], [], False, before)


def test_an_unexpected_error_propagates(monkeypatch: pytest.MonkeyPatch):
    w = two_stories()
    pre = fresh(w)
    pauses = Pauses()
    service, reads = reading(w, monkeypatch, pauses, raising_at(RuntimeError("boom"), 1))

    with w.engine().recorded(pre):
        with_a3(w)
        with pytest.raises(RuntimeError, match="boom"):
            replan_of(w, pre, service=service)

    assert (reads, pauses.seconds) == ([1], [])


def test_a_cancellation_during_the_pause_propagates():
    w = two_stories()
    pre = fresh(w)

    async def cancelled(_seconds: float) -> None:
        raise asyncio.CancelledError

    with w.engine().recorded(pre):
        with_unchained_a3(w)
        with pytest.raises(asyncio.CancelledError):
            replan_of(w, pre, pause=cancelled)


def test_each_refusal_of_the_board_is_waited_for(monkeypatch: pytest.MonkeyPatch):
    w = two_stories()
    pre = fresh(w)
    pauses = Pauses()
    errors = [
        CensusOrderError("siblings in a cycle"), DependencyCycleError("stories in a cycle"),
        CardShapeError("card shape: not one chain"), StoryBlockedError("s1", "S", [("x1", "X")]),
        ClaimedError(ClaimHolder("card:c1", "other-run", 1, "host", NOW), NOW), NotResumableError("nothing to resume"),
    ]

    def refused(number: int) -> None:
        if number <= len(errors):
            raise errors[number - 1]

    service, reads = reading(w, monkeypatch, pauses, refused)

    with w.engine().recorded(pre):
        ids = with_a3(w)
        answer = replan_of(w, pre, service=service)

    assert isinstance(answer, MilestonePreflight)
    assert (len(reads), pauses.seconds, ids["a3"] in remaining_ids(answer)) == (7, [60.0] * 6, True)


def test_a_wait_the_test_did_not_script_fails_it():
    w = two_stories()
    pre = fresh(w)

    with w.engine().recorded(pre):
        with_unchained_a3(w)
        with pytest.raises(AssertionError, match="there is no board_change_refused notice yet"):
            replan_of(w, pre)
```

Notes for the engineer:
- `with_a3` is the sound change (`a3` chained after `a2`); `with_unchained_a3` the refused one.
- In `test_a_stop_requested_before_the_replan_reads_nothing`, `watch.asked` stays `False` because no pick is made.
- In `test_each_refusal_of_the_board_is_waited_for`, reads 1 to 6 raise the six refused errors in turn (six texts),
  read 7 is the real, sound preflight of the board with `a3` chained.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_replan_service.py`
Expected: collection error, `ImportError: cannot import name 'unscripted' from 'tests.modules.runs.application.wired'`.

- [ ] **Step 3: The rig, `tests/modules/runs/application/wired.py`**

Replace `Wired.replans` (today lines 272-276):

```python
    def replans(self) -> ReplanService:
        """A replan over `milestone_preflights()`, the program's board, the program's records and the real watch, as
        `bootstrap/` builds it."""
        ports = self.app.ports.runs
        return ReplanService(self.milestone_preflights(), ports.board, ports.records, PlanWatchService)
```

with:

```python
    def replans(self, pause: Pause | None = None) -> ReplanService:
        """A replan over `milestone_preflights()`, the program's board, the program's records, `pause` and the real
        watch, as `bootstrap/` builds it. With no `pause` it pauses with `unscripted(self)`, so a replan that waits for
        its board in a test that scripted no wait fails that test instead of hanging the suite."""
        ports = self.app.ports.runs
        return ReplanService(
            self.milestone_preflights(), ports.board, ports.records, unscripted(self) if pause is None else pause,
            PlanWatchService,
        )
```

Insert right after the function `events` (after its `return` line):

```python


def unscripted(w: Wired) -> Pause:
    """A replan's pause for a test that scripted none: awaited, it raises `AssertionError` whose message names the
    `text` of the last event of `w`'s store, of any run and any kind, whose payload has `code` `board_change_refused`,
    or says that there is no `board_change_refused` notice yet."""

    async def pause(_seconds: float) -> None:
        texts = [payload.get("text") for payload in _payloads(w) if payload.get("code") == "board_change_refused"]
        seen = (
            f"the last board_change_refused notice says {texts[-1]!r}" if texts
            else "there is no board_change_refused notice yet"
        )
        raise AssertionError(f"a replan waited for its board and the test scripted no pause: {seen}")

    return pause


def _payloads(w: Wired) -> list[dict[str, Any]]:
    with w.app.run_store.connect() as connection:
        if connection.execute("SELECT 1 FROM sqlite_master WHERE name = 'events'").fetchone() is None:
            return []
        rows = connection.execute("SELECT payload FROM events ORDER BY seq").fetchall()
    return [payload for payload in (json.loads(row["payload"]) for row in rows) if isinstance(payload, dict)]
```

`Pause`, `json` and `Any` are already imported in `wired.py`; add nothing.

- [ ] **Step 4: The service, `unlit/modules/runs/application/services/replan_service.py`**

Replace the whole file with:

```python
import asyncio
import dataclasses
from collections.abc import Awaitable, Callable, Collection, Sequence
from functools import partial
from pathlib import Path
from typing import Any

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.built_tree import missed_marks
from unlit.modules.runs.application.logic.pending_work import plan_changes
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.services.board_milestone_service import BLOCKER_POLL_SECONDS, Pause
from unlit.modules.runs.application.services.milestone_preflight_service import MilestonePreflightService
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
from unlit.modules.runs.domain.errors import (
    CardShapeError,
    CensusOrderError,
    ClaimedError,
    DependencyCycleError,
    NotResumableError,
    StoryBlockedError,
)
from unlit.modules.runs.domain.preflight import MilestonePreflight, PlanRefused
from unlit.modules.runs.domain.published import CardNode

WatchFactory = Callable[[RunsBoard, Path, CardNode, Collection[str]], PlanWatchService]
"""Builds the watch of one run over the board given, at the repository root given, holding the milestone node given as
its measure and the card ids given as built, from `(board, root, milestone, built)`; `PlanWatchService` itself is one."""

Waited = Callable[[Callable[[], Any]], Awaitable[Any]]
"""Given a call with no arguments, runs it on a worker thread with the caller's context copied and awaits it to its end,
even when the awaiting task is cancelled; after the call has ended, the cancellation propagates. Its result is the
call's result; an exception of the call propagates."""

BOARD_WAIT_POLLS = 30
"""The refused reads in a row with one text after which a replan gives up."""

BOARD_WAIT_LIMIT = 240
"""The refused reads of one replan, whatever their texts, after which it gives up."""

_REFUSED = (
    CensusOrderError, DependencyCycleError, CardShapeError, StoryBlockedError, ClaimedError, NotResumableError,
)


class ReplanService:
    """Answers, for a milestone run that is being driven, whether its plan still stands or what the new plan is.

    Holds no state of any run: every call takes all it needs from its arguments, so calls for different runs, on one
    event loop or on several threads, never see each other. Construction reads and writes nothing. Its only write is
    the one `board_replan` notice of each replan that plans again, made through `records` by the `waited` given;
    nothing it does writes to the board or git.
    """

    def __init__(
        self, preflight: MilestonePreflightService, board: RunsBoard, records: RunRecords, pause: Pause,
        watches: WatchFactory,
    ) -> None:
        self._preflight = preflight
        self._board = board
        self._records = records
        self._pause = pause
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
        stop: StopSignal,
        *,
        accepted: CardNode | None,
        waited: Waited,
        commands: Sequence[str],
        allow_no_verification: bool,
    ) -> MilestonePreflight | PlanRefused | None:
        """The preflight in force for the held run of `pre` once the board is read again, `watch` being that run's
        watch; `PlanRefused` when the board stays misshapen; `None` when a stop was requested on `stop`.

        Before every read, the first included, `stop.stop_requested()` is asked; when it answers true the answer is
        `None` and nothing more is read, written or paused.

        One read: when `watch.asked` is false, `watch.pick(None)` is made on a worker thread; when it answers `True`
        the answer is `pre` itself, nothing is recorded and `waited` is not called. Otherwise, with no pick when
        `watch.asked` is true, the resume preflight of the run `pre.run_id` at `pre.root` is made on a worker thread
        with `accepted`, `commands` and `allow_no_verification`, as `unlit resume` makes it. Then exactly one notice is
        recorded through `waited`, by `record_notice("warning", payload)` with no story id and no card id, in the run
        the calling context holds: the payload is exactly `code` `board_replan`, `text` (one plain sentence naming how
        many cards joined and how many left), and `added` and `removed`, the two sorted lists of `plan_changes(pre.plan,
        new plan, watch.taken)`. No comment is written. Only after the notice is `watch.replanned` given the new
        milestone node, the subtask ids of its `missed_marks` and the id of every remaining subtask of the new plan, in
        census order; and the answer is `pre` with `milestone_card`, `plan`, `levels`, `tips`, `keys` and `warnings` of
        the new preflight, every other field `pre`'s.

        A read is refused when its pick or its preflight raises `CensusOrderError`, `DependencyCycleError`,
        `CardShapeError`, `StoryBlockedError`, `ClaimedError` or `NotResumableError`; its text is `<error type name>:
        <message>`. A refused read writes no notice and leaves `watch` asked. When it is the `BOARD_WAIT_POLLS`-th
        refused read in a row with one text, or the `BOARD_WAIT_LIMIT`-th refused read of this call whatever the
        texts, the answer is `PlanRefused` of its text, with no pause after it; otherwise `pause(BLOCKER_POLL_SECONDS)`
        is awaited and the next read is made. The counts belong to the call: a second call starts from zero.

        Any other exception, of the pick, the preflight, `record_notice` (`LeaseLostError`, `ValueError`),
        `watch.replanned` or the pause, propagates unchanged and ends the call, with no notice written and
        `watch.replanned` not called when it came before them; a store refusal `record_notice` swallows lets the replan
        go on. `asyncio.CancelledError` is never caught. When the awaiting task is cancelled while the notice is
        written, the write ends first, then the cancellation propagates and `watch.replanned` is not called. The event
        loop stays free during both reads.
        """
        refused, in_a_row, last = 0, 0, ""
        while not stop.stop_requested():
            try:
                new = await self._reread(
                    pre, watch, accepted=accepted, commands=commands, allow_no_verification=allow_no_verification,
                )
            except _REFUSED as error:
                text = f"{type(error).__name__}: {error}"
            else:
                return pre if new is None else await self._adopt(pre, watch, new, waited)
            refused += 1
            in_a_row = in_a_row + 1 if text == last else 1
            last = text
            if in_a_row >= BOARD_WAIT_POLLS or refused >= BOARD_WAIT_LIMIT:
                return PlanRefused(text)
            await self._pause(BLOCKER_POLL_SECONDS)
        return None

    async def _reread(
        self, pre: MilestonePreflight, watch: PlanWatchService, *, accepted: CardNode | None,
        commands: Sequence[str], allow_no_verification: bool,
    ) -> MilestonePreflight | None:
        if not watch.asked and await asyncio.to_thread(watch.pick, None):
            return None
        return await asyncio.to_thread(
            self._preflight.preflight,
            None,
            root=pre.root,
            resume_run_id=pre.run_id,
            accepted=accepted,
            commands=commands,
            allow_no_verification=allow_no_verification,
        )

    async def _adopt(
        self, pre: MilestonePreflight, watch: PlanWatchService, new: MilestonePreflight, waited: Waited,
    ) -> MilestonePreflight:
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

Why the `try` holds only `_reread`: a refused read is one whose pick or preflight raises one of the six; an error of
the notice or of `watch.replanned` must propagate even if it happened to be of one of those types.

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 600 uv run pytest -q tests/modules/runs/domain/test_preflight.py tests/modules/runs/application/services/test_replan_service.py`
Expected: all pass: the 15 tests of the file before this card (two of them rewritten) and the 5 new ones; plus the
domain file.
If an existing test other than the two rewritten fails, stop and report it; do not edit its assertions.

- [ ] **Step 6: Lint, architecture and size**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: passes. If it flags `replan_service.py` importing `board_milestone_service.py`, note that services in this
module already import other services (`replan_service.py` imports `MilestonePreflightService`), and report the exact
rule text rather than moving `Pause`.

Run: `git diff -M --numstat 4302660c -- unlit tests`
Expected: the sum of both columns is about 375 (measured by applying Tasks 1 and 2 of this plan to `4302660c` in a
scratch worktree: 182+25 test file, 32+4 `wired.py`, 17+1 domain test, 85+24 service, 8+0 domain). The card says: "If
`git diff -M --numstat` passes 300, stop and say so; the split is `PlanRefused` and the loop with the domain test and
the two rewritten tests first, the five count and stop tests second." So after Step 7 (the commit of this task),
**stop**: do not start Task 3, and report the measured sum and that Task 3 is the second part of the card's split.
Only if the owner or the run's manager has raised the limit for this card, go on to Task 3.

Run: `grep -rn "replans()\|ReplanService(" unlit tests | grep -v "test_replan_service.py\|wired.py"`
Expected: no output (nothing else builds the service; `bootstrap/` does not wire it yet).

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/services/replan_service.py tests/modules/runs/application/wired.py tests/modules/runs/application/services/test_replan_service.py
git commit -m "feat(runs): a replan waits for a misshapen board, then answers PlanRefused"
```

---

### Task 3: The count and stop tests of the wait (the second part of the card's split)

Do this task only when the owner or the run's manager has lifted the 300-line stop of Task 2 Step 6 for this card.
With it, the card measures about 457 counted lines (403 added, 54 deleted).

**Files:**
- Test: `tests/modules/runs/application/services/test_replan_service.py`

**Interfaces:**
- Consumes: from Task 2, `ReplanService.replan(pre, watch, stop, *, ...) -> MilestonePreflight | PlanRefused | None`,
  and the test helpers `replan_of(w, pre, watch=None, *, accepted=None, pause=None, stop=None, service=None)`,
  `Pauses(steps: Mapping[int, Callable[[], object]] | None = None)` with `.seconds: list[float]`,
  `with_unchained_a3(w) -> Mapping[str, str]`, `raising_at(error, *numbers) -> Callable[[int], None]`,
  `reading(w, monkeypatch, pause, read=...) -> tuple[ReplanService, list[int]]`, and the existing `fresh`,
  `resume_of`, `subtask_ids`, `replan_notices`, `added`, `rechained`, `CardSeed`.
- Produces: nothing other tasks use.

These tests pin rules Task 2 already implemented, so they pass when written; each was checked against the plan's
loop in a scratch worktree. If one fails, the loop of Task 2 breaks the card's contract: fix the loop, never the test.

- [ ] **Step 1: Add the helper `refusal`.** Insert it right after `with_unchained_a3`:

```python
def refusal(w: Wired, pre: MilestonePreflight) -> str:
    """The text `CardShapeError: <message>` of the refusal the resume preflight of the run of `pre` makes now."""
    with pytest.raises(CardShapeError) as direct:
        resume_of(w, pre)
    return f"CardShapeError: {direct.value}"
```

- [ ] **Step 2: Write the tests.** Append at the end of `test_replan_service.py`:

```python
def test_an_unsound_board_is_read_again_after_each_pause_until_it_is_sound():
    w = two_stories()
    pre = fresh(w)

    with w.engine().recorded(pre):
        ids = with_unchained_a3(w)
        pauses = Pauses({2: lambda: rechained(replace(w, ids={**w.ids, **ids}), "a3", "a2")})
        answer = replan_of(w, pre, pause=pauses)

    assert isinstance(answer, MilestonePreflight)
    assert (pauses.seconds, subtask_ids(answer, w.ids["A"]), len(replan_notices(w))) == (
        [60.0, 60.0], [w.ids["a1"], w.ids["a2"], ids["a3"]], 1,
    )


def test_a_board_never_fixed_answers_refused_after_thirty_reads():
    w = two_stories()
    pre = fresh(w)
    pauses = Pauses()

    with w.engine().recorded(pre):
        with_unchained_a3(w)
        text = refusal(w, pre)
        answer = replan_of(w, pre, pause=pauses)
        waited = list(pauses.seconds)
        again = replan_of(w, pre, pause=pauses)

    assert (answer, waited, text.startswith("CardShapeError: card shape: ")) == (
        PlanRefused(text), [60.0] * 29, True,
    )
    assert (again, len(pauses.seconds)) == (PlanRefused(text), 58)


def test_a_refusal_that_changed_is_counted_from_one_again():
    w = two_stories()
    pre = fresh(w)
    pauses = Pauses({10: lambda: added(w, [CardSeed("a4", parent="A")])})

    with w.engine().recorded(pre):
        with_unchained_a3(w)
        first = refusal(w, pre)
        answer = replan_of(w, pre, pause=pauses)
        second = refusal(w, pre)

    assert (answer, len(pauses.seconds), set(pauses.seconds), first != second) == (
        PlanRefused(second), 39, {60.0}, True,
    )


def test_refusals_that_keep_changing_end_at_the_limit(monkeypatch: pytest.MonkeyPatch):
    w = two_stories()
    pre = fresh(w)
    pauses = Pauses()
    cycle = DependencyCycleError("a cycle the test made")
    service, reads = reading(w, monkeypatch, pauses, raising_at(cycle, *range(2, 241, 2)))

    with w.engine().recorded(pre):
        with_unchained_a3(w)
        answer = replan_of(w, pre, service=service)

    assert (answer, len(reads), len(pauses.seconds), set(pauses.seconds)) == (
        PlanRefused("DependencyCycleError: a cycle the test made"), 240, 239, {60.0},
    )


def test_a_stop_requested_during_the_wait_ends_it_with_no_plan(monkeypatch: pytest.MonkeyPatch):
    w = two_stories()
    pre = fresh(w)
    stop = StopSignal()
    pauses = Pauses({1: lambda: stop.request("pause")})
    service, reads = reading(w, monkeypatch, pauses)

    with w.engine().recorded(pre):
        with_unchained_a3(w)
        answer = replan_of(w, pre, service=service, stop=stop)

    assert (answer, pauses.seconds, reads) == (None, [60.0], [1])
```

Notes for the engineer:
- In `test_an_unsound_board_...` the step needs `a3`'s id, which `added` returns but does not put in `w.ids` (`Wired`
  is frozen), so the step calls `rechained` on `replace(w, ids={**w.ids, **ids})`.
- `test_a_board_never_fixed_...` calls the replan twice with one `Pauses`: the second call starts its counts from
  zero (the service keeps no state), so it makes 29 more pauses, 58 in all.
- In `test_a_refusal_that_changed_...`, the 10th pause adds a second unchained subtask `a4`, which changes the problem
  count in the `card shape:` text: 10 reads of the first text, then 30 of the second, 39 pauses.
- `test_refusals_that_keep_changing_end_at_the_limit` makes 120 real preflights (the odd reads) and 120 scripted
  `DependencyCycleError`s (the even reads), so the same-text count never passes 1; it runs in about 1 s.

- [ ] **Step 3: Run the tests**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_replan_service.py`
Expected: all pass (25 tests).

- [ ] **Step 4: Lint and architecture**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: passes.

- [ ] **Step 5: Commit**

```bash
git add tests/modules/runs/application/services/test_replan_service.py
git commit -m "test(runs): a replan's wait counts refusals, gives up at its limits and ends on a stop"
```

---

## Self-review against the card

- `PlanRefused` frozen, equal by value, `detail`: Task 1.
- Constructor `(preflight, board, records, pause, watches)`, `Pause`/`BLOCKER_POLL_SECONDS` imported, construction
  reads nothing: Task 2 Step 4.
- `BOARD_WAIT_POLLS`/`BOARD_WAIT_LIMIT` with docstrings: Task 2 Step 4.
- `replan(pre, watch, stop, *, ...)`, return type, loop rules 1-6: Task 2 Step 4. Rule 1 (stop before a read):
  `test_a_stop_requested_before_the_replan_reads_nothing` (Task 2), `test_a_stop_requested_during_the_wait_...`
  (Task 3). Rules 3-5 (refused reads, two counts, limits): the six-errors test (Task 2) and the four count tests
  (Task 3). Rule 6 (other errors, the pause's own error, `CancelledError`): `test_an_unexpected_error_propagates`,
  `test_a_cancellation_during_the_pause_propagates`, `test_a_wait_the_test_did_not_script_fails_it` (Task 2).
- Docstring rewritten keeping worker threads, the one notice through `waited`, cancellation during the notice: Task 2
  Step 4. The class docstring is unchanged and still true.
- `Wired.replans(pause=None)`, default raises `AssertionError` naming the last `board_change_refused` text or saying
  there is none; `endless` not used: Task 2 Step 3.
- The two old-contract tests rewritten stricter (they now also pin `[60.0] * 29`): Task 2 Step 1f. Every other
  existing test changes only by `stop`/`pause`: Task 2 Step 1e.
- Domain test: Task 1. The card's table of seven new tests: two in Task 2 (`unexpected_error`, `did_not_script`)
  and five in Task 3 (`unsound_board`, `never_fixed`, `changed`, `keep_changing`, `stop_requested_during`); the
  three more of Task 2 are the Review Focus tests.
- Size: the card's 300-line stop triggers (measured about 375 after Task 2, about 457 with Task 3); Task 2 Step 6
  stops there, as the card says.
- No placeholders; names checked: `replan_of(..., service=...)`, `reading`, `raising_at`, `Pauses`, `unscripted`,
  `with_unchained_a3`, `refusal` are each defined in the task that first uses them.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 395979b0 -->
