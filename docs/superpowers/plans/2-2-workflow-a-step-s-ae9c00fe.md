# 2.2 workflow: a step's wait holds one place (plan card 11)

Card `ae9c00fe`. Parent design: `docs/superpowers/specs/2026-12-29-slot-line-design.md` on the branch
`docs/slot-line-spec` (read with `git show docs/slot-line-spec:<path>`). Line numbers below are of that file. Plan:
`docs/superpowers/plans/2026-12-29-slot-line.md` on the same branch, "Card 11".

## Goal

The line is live. Every wait for a governor slot through `SlotWaitService.holding` names one place in the line of its
class from its first refusal, keeps the same place at every later ask, and gives it up on every way the wait ends.
The suite verdict, which already waits through `holding`, waits in the same line with no code of its own.

## Inherited constraints

- **L1** (design line 27): while a step waits in line, no step refused after it starts before it (unless L4).
- **L7** (design line 33): one place per wait, given up on every way the wait can end: a grant, a stop, an error, the
  death of the process.
- **L11** (design line 37): nothing in `runs.db` changes shape; no new command, option, event kind or exit code. New
  and visible only: the reason `line`, the suffix `; line fault: <error>` in the existing waiting text, and the folder
  `<data dir>/governor/line/`.
- **L13** (design line 39): the verification of a merged base and of the integrated branch waits in the same line.
  Design line 360 and line 511: `SuiteVerdictService.judge` already waits through `holding`, so L13 needs no code,
  one test.
- **L14** (design line 40): a line that cannot be used is not silent: a waiting step shows the error in its waiting
  text.
- **D6** (design line 84): a place is taken at the first ask refused for any reason but `busy`, kept with the same
  number at every later ask, given up by the governor right after a grant, by the wait (`LeaveLine`) when it ends any
  other way, by the kernel when the process dies.
- **D7** (design lines 90-96): an ask names `None` (no place), `NEW_PLACE` (0) or the place a withheld answer gave. A
  place is a process counter never used twice, so leaving a place twice or an unknown place harms nothing.
- **D10** (design line 105): fairness is per step: each wait is a new place.
- **Section 4.7** (design lines 338-361): `_claim` names `NEW_PLACE` first and the answered place after, and leaves the
  place in a `finally` when it is neither `None` nor `NEW_PLACE`. The waiting text's format is unchanged.
- **Section 5** (design lines 372-404): scenarios 1, 2, 3, 6, 7, 8, 15, 17 are the ones this card's code path decides.

Where the card and the design differ, the card is right. They do not differ here.

## What exists already (no change)

- `unlit/modules/workflow/domain/slots.py:4`: `NEW_PLACE = 0`; `SlotAnswer.place` (the place to name next; `None` for a
  grant).
- `StepSlots.claim(kind, ceiling, place=None)` and `StepSlots.leave(place)`; `ResourcesStepSlots` passes the place both
  ways and sends one `LeaveLine`.
- The governor (`GovernorService._take`, `_in_process`): a grant leaves `cmd.place` itself; a `busy` answer gives back
  `cmd.place` unchanged (so a first `busy` answers `NEW_PLACE`, design scenario 15); a withheld answer whose ask named
  a place carries `"; line fault: <error>"` while the class's line has a fault. With the governor off, a claim is
  granted with no slot and nothing of the line is read.
- `slot_waiting_detail` prints the reason verbatim, so the fault suffix and the reason `line` reach the waiting text
  with no change.
- The line folder of a wired test app is `DATA / "unlit" / "governor" / "line"`, a class folder `.../line/gate`, a
  ticket `<n>.lock` numbered one above the highest there (the first ticket in an empty sandbox is `1.lock`). A ticket's
  file stays after its place is left; it is removed later by an ask that counts it and finds it dead.

## Observable behavior

### `unlit/modules/workflow/application/services/slot_wait.py`

1. `SlotWaitService._claim` keeps its signature. Its first claim is `self._slots.claim(kind, ceiling, NEW_PLACE)`;
   every later claim of the same wait names the `place` the previous answer gave. `place` is updated right after each
   claim returns, before any notice is recorded.
2. The whole loop sits in `try` / `finally`; the `finally` calls `self._slots.leave(place)` exactly once when `place` is
   truthy, i.e. never for `None` (after a grant, or a withheld answer holding no place) and never for `NEW_PLACE` (no
   place taken yet, e.g. a first ask answered `busy`).
3. The body of the loop is unchanged: the `governor_limit` notices, the give-back of a hold when a notice or
   `waiting(None)` raises, `waiting(None)` after a wait, the return on a grant, the waiting text shown only when it
   changes, the stop check and `SLOT_INTERRUPTED_DETAIL`, `SlotWaitInterrupted(seat.phase)`, `sleep(SLOT_POLL)`.
4. Consequences a caller can rely on:
   - a wait granted at the first ask takes no place and makes no line folder (scenario 1);
   - a withheld wait holds exactly one place (one ticket) for its whole duration (scenario 2);
   - a granted wait holds no place while its block runs (scenario 6);
   - a wait ended by a stop, by `waiting` raising, by the sleeper raising (also `KeyboardInterrupt`), by a limit
     notice of a withheld claim raising, or by a later claim raising `SlotsRefused`, gives its place up before the
     exception leaves `holding` (scenarios 7, 8); the exception propagates unchanged;
   - a claim that raises keeps the previous answer's place, so it is still left;
   - a line that cannot be used never fails the wait: the step shows `...(limit; line fault: <error>)` and still starts
     once a slot is free (scenario 17, L14).
5. The docstring of `holding` gains, without dropping any existing promise: a withheld step keeps one place in the line
   of its class from its first refusal, and gives it up when the wait ends, by a grant, a stop or any error.

### `unlit/modules/workflow/application/services/suite_verdict_service.py`

6. Only the docstring of `judge` changes: it says the suite waits in the same line of `gate` slots as every step (one
   place from its first refusal, given up when the wait ends). No code changes.

### Error paths

- The leave in the `finally` raises nothing for a place unknown or already left (port contract); it is the last thing
  the wait does, so the original exception or the hold is what the caller sees.
- `SlotsRefused` or `ValueError` from the first claim: `place` is still `NEW_PLACE`, nothing is left, the error
  propagates, nothing held (as today).

## Must not change

The waiting text's format and when it is recorded; `SLOT_POLL`; `SlotWaitInterrupted`; `agent_runner.py`,
`step_runner.py`; every existing assertion of `test_slot_wait.py`, `test_agent_runner.py`, `test_step_runner.py`,
`test_walk_task.py` and `test_verify_suite.py`, their texts and their counts of sleeps (each has one waiter and a
working line, so it reads `limit`, `project ceiling` or `busy` with no suffix). No file outside the four of the card.
Nothing in `tests/fakes/`, no fake of the line, no change to `runs.db`, events, commands, options or exit codes.

**Stop and report** if an existing test of those five files fails. Do not edit it.

## Tests

Tier for all of them: the application (use-case) tier under `tests/modules/workflow/application/`. Why: the behavior
is the wait's use of the real governor and the real line files, wired as `bootstrap/` wires them (`wired_app(...,
governed=True)` over `fake_edges()`); only edges (host files, sleeper, clock, journal store under the sandbox) are
faked. A unit test with a fake `StepSlots` would prove nothing about the line, and the card forbids a fake of it.
Each process-level property (kernel freeing a ticket on death) belongs to card 1.10, not here.

Conventions for all new tests: added to the end of the files, no existing test or helper edited; no `#` comments; no
sleeps and no wall clock; files only under the sandbox; a parametrised test has every row a `pytest.param` with an
`id`. "Gives the place up" is always proved the same way: once the slot is free, another app's
`slots.claim("gate", None, NEW_PLACE)` is granted (`hold is not None`), never answered `line`; its hold is released
after.

### Helpers added to `test_slot_wait.py`

- `LINE = DATA / "unlit" / "governor" / "line"` (the line folder of the wired app).
- `class ActingSleeper(FakeSleeper)`: records every sleep as `FakeSleeper` does, then runs `actions[n]` at its n-th
  sleep (0-based) when `actions` has one. `fake_edges(sleeper=...)` replaces the default sleeper, and
  `service(app, fakes)` sleeps on `fakes.sleeper`; since `governed(config)` builds its own fakes, the test either
  builds `write_machine(config)`, `fake_edges(sleeper=ActingSleeper())` and `wired_app(fakes, governed=True)` itself,
  or a new helper does it; the actions are set once the apps exist. An action may raise; the exception leaves
  `sleep`.
- `def free_ask(app) -> str | None`: through `app`'s port, `claim("gate", None, NEW_PLACE)`; on a grant release the
  hold and answer `None`; on a refusal leave the answered place (when truthy) and answer the reason. Used to prove
  "granted, never `line`".

### `tests/modules/workflow/application/services/test_slot_wait.py`

1. `test_a_waiting_step_keeps_one_place_until_it_is_granted`: `fixed(2, 1)`, a busy gate in another app; a sleeper
   that at each of its first three sleeps records `sorted(os.listdir(LINE / "gate"))` and at the third releases the
   holder. Then: every recorded listing is `["1.lock"]`, sleeps are `[5.0] * 3`, `told == [WITHHELD, None]`, the
   block ran once.
2. `test_a_later_step_does_not_take_the_slot_the_waiting_step_is_first_for`: `fixed(2, 1)`, busy gate; at the first
   sleep the holder releases and asks with `NEW_PLACE`: its answer is withheld with reason `line` (recorded; its place
   left after). Then the wait is granted at its next ask: sleeps `[5.0]`, `told == [WITHHELD, None]`, block ran.
   (Design scenario 3, L1.)
3. `test_a_granted_step_holds_no_place_while_it_runs`: `fixed(2, 2)`, two busy gates in two other apps; at the first
   sleep the first holder releases; the wait is granted. Inside the block the second holder releases and
   `free_ask(...)` answers `None` (granted, not `line`). (Scenario 6.)
4. `test_a_stop_gives_the_place_up`: `fixed(2, 1)`, busy gate, `stop=asked()`: `SlotWaitInterrupted` is raised, the
   block not run; then the holder releases and `free_ask(other)` is `None`. (Scenario 7.)
5. `test_an_error_while_waiting_gives_the_place_up`, parametrised, each row raising a distinct exception that
   `pytest.raises` catches with `raised.value is failure`; afterwards the holder releases and `free_ask(other)` is
   `None`; the block never ran:
   - id `the waiting callback raises`: `fixed(2, 1)`; `waiting` raises `RuntimeError` at `WITHHELD`;
   - id `the sleeper raises an interrupt`: `fixed(2, 1)`; the sleeper raises `KeyboardInterrupt` at its first sleep;
   - id `a limit notice of a withheld claim raises`: `adaptive()` (fixed mode gives no limit changes); `monkeypatch`
     of `app.ports.workflow.journal.record_notice` to raise `RuntimeError` (as
     `test_a_limit_notice_raising_after_a_grant_gives_the_slot_back_once` does);
   - id `a later claim is refused`: `fixed(2, 1)`; `monkeypatch` of `app.ports.workflow.slots.claim` with a wrapper
     that calls the real `claim` on its first call and raises `SlotsRefused("...")` on its second.
   (Scenario 8.) The row's setup may be a small callable taking `(app, fakes, monkeypatch)` and returning the
   `waiting` callback and the expected exception; one test function, one table.
6. `test_a_wait_that_was_never_refused_makes_no_line_folder`: `fixed(2, 1)`, no holder; the block runs with no sleep,
   and `LINE` does not exist afterwards. (Scenario 1.)
7. `test_a_line_fault_shows_in_the_waiting_text`: `fixed(2, 1)`; before the wait, `LINE.parent` is made and a regular
   file is written at `LINE`; busy gate; the sleeper releases the holder at its first sleep. Then: `told` has two
   entries, the first starting with `"waiting for a gate slot: 1 running, limit 1 (limit; line fault: "` and ending
   with `")"`, the second `None`; the block ran; sleeps `[5.0]`. (The error text after the prefix is the OS's and is
   not pinned.) (Scenario 17, L14.)

### `tests/modules/workflow/application/test_verify_suite.py`

8. `test_a_suite_waits_in_line_behind_a_step_that_asked_first`: `wired(commands=[(["pytest"], GREEN)], folders=[WT],
   governed=fixed(2, 1), sleeper=ReleasingSleeper())`; a holder app holds the gate; a step app asks
   `claim("gate", None, NEW_PLACE)` first and is withheld with a place. The `ReleasingSleeper`'s first action releases
   the holder and sets the next action (its `release` is replaced before it runs, so an action can set the next one);
   that next action, at the second sleep, is the step asking again with its place and being granted, recording
   `ran(w)` at that moment, then the third releases the step's hold. Then: the step's grant came with `ran(w) == []`
   (the suite had not run), the suite's verdict is `SuiteVerified()`, the suite ran once, sleeps `[5.0] * 3`, and the
   gate slots are free afterwards (`gates_free(w)`). (L13, scenario 3.) If a cleaner order of actions gives the same
   proof with fewer sleeps, the planner may use it; the asserted facts are: the step asked first, the slot freed while
   both waited, the step started before the suite.

## Out of scope

- The README (card 3.1); the place in `unlit status`; a shorter poll.
- Real processes in line, kernel freeing a ticket, frozen waiters (card 1.10, plan card 12).
- Anything in `unlit/modules/resources/`, the port, the adapter or the domain (cards 1.x and 2.1, done).
- `agent_runner.py`, `step_runner.py`, the waiting text's logic.

## Size

About 170 changed lines by `git diff -M --numstat` (code about 15, tests about 155). Stop and report at 350; the split
would be: code plus `test_slot_wait.py` tests 1-4 and 6 in one card, tests 5, 7 and the suite test in the next.

## Handoff to the planner

One task is natural (the code change is ~15 lines and every test exercises it); a planner may split it into two
tasks where a reviewer could reject one alone:

- **Task 1:** `slot_wait.py` (`_claim`, `holding` docstring) with tests 1, 2, 3, 4, 6, 7 and the `ActingSleeper` /
  `free_ask` / `LINE` helpers in `test_slot_wait.py`. Before the code, tests 1, 2, 4 and 6 fail or pass as follows:
  1 fails (no `1.lock`), 2 fails (the other's ask is granted, not `line`), 3 and 4 and 6 pass already (nothing holds a
  place yet), 7 fails (no suffix). The planner states this so the red step is honest.
- **Task 2:** the parametrised error test (5), the suite docstring and the suite test (8). Test 5 passes already
  before the code for the same reason as 4; it pins the `finally`. Test 8 fails before the code: a suite that names
  no place is decided without the line, so it takes the freed slot at its next ask and the step's later ask reads
  `limit`.

Step rule: inside a step run only
`uv run pytest -q tests/modules/workflow/application/services/test_slot_wait.py tests/modules/workflow/application/test_verify_suite.py tests/modules/workflow/application/test_walk_task.py tests/modules/workflow/application/services/test_step_runner.py tests/modules/workflow/application/services/test_agent_runner.py`,
`uv run ruff check` and `uv run xarch check --strict`. Never the whole suite; the verify step runs the gates.

## Review focus (inputs the tests above do not cover)

1. A first ask answered `busy` (gate lock held): the answer's place is `NEW_PLACE`, the next ask names `NEW_PLACE`
   again, nothing is left. Covered by `if place:`; no test forces `busy` here.
2. A wait whose claim raises after the line gave a new place inside the governor: the governor gives that place up
   itself and the wait leaves the old one; no double leave harms anything (D7).
3. An agent step tried again: a new `holding` call, a new place at the back (D10, scenario 25).
4. The governor off: `NEW_PLACE` is sent, the grant answers no place, nothing is left, no folder made (existing test
   `test_with_the_governor_off_nothing_is_claimed_or_slept`).
5. A place without a ticket (full disk, scenario 18): the wait shows the fault and its `finally` leaves the place with
   no file touched.

---

# 2.2 a step's wait holds one place Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `SlotWaitService.holding` names one place in the line of its class from its first refusal, keeps it at every later ask, and gives it up on every way the wait ends; the suite verdict waits in the same line with no code of its own.

**Architecture:** Only `SlotWaitService._claim` changes: it sends `NEW_PLACE` first, then the `place` each answer gave, and wraps its loop in `try`/`finally` that calls `StepSlots.leave(place)` when `place` is truthy. Everything below the port (governor, line, adapter) exists already (cards 1.x and 2.1). The tests drive the real governor and the real line files through `wired_app(..., governed=True)`; only edges (host files, sleeper, clock) are faked.

**Tech Stack:** Python 3, pytest (+ `pytest-xdist`), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/2-2-workflow-a-step-s-ae9c00fe.md` (copied in full above).

## Global Constraints

- No file outside these four: `unlit/modules/workflow/application/services/slot_wait.py`, `unlit/modules/workflow/application/services/suite_verdict_service.py`, `tests/modules/workflow/application/services/test_slot_wait.py`, `tests/modules/workflow/application/test_verify_suite.py`.
- No `#` comments in `unlit/` or `tests/` (tool directives like `# noqa` stay). The `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only (what a caller can rely on), not history or implementation.
- New tests are added at the end of their files; no existing test or helper is edited (adding names to the import block at the top is allowed and needed).
- No sleeps, no wall clock, files only under the sandbox (`tests.fakes.edges.SANDBOX`, which `DATA` is under).
- A parametrised test has every row a `pytest.param` with an `id`.
- Nothing in `tests/fakes/`, no fake of the line, no change to `runs.db`, events, commands, options or exit codes.
- The waiting text's format, `SLOT_POLL`, `SlotWaitInterrupted`, `agent_runner.py`, `step_runner.py` do not change.
- "Gives the place up" is proved one way only: once the slot is free, another app's `claim("gate", None, NEW_PLACE)` is granted (`free_ask(other) is None`), never answered `line`.
- **Stop and report** if an existing test of `test_slot_wait.py`, `test_agent_runner.py`, `test_step_runner.py`, `test_walk_task.py` or `test_verify_suite.py` fails. Do not edit it.
- Size: stop and report when `git diff -M --numstat` passes 350 changed lines.
- Inside a step run only these commands (never the whole suite, never a long command in the background):
  - `uv run pytest -q tests/modules/workflow/application/services/test_slot_wait.py tests/modules/workflow/application/test_verify_suite.py tests/modules/workflow/application/test_walk_task.py tests/modules/workflow/application/services/test_step_runner.py tests/modules/workflow/application/services/test_agent_runner.py` (called **THE FIVE** below), optionally narrowed with `-k`;
  - `uv run ruff check`;
  - `uv run xarch check --strict`.

## Facts the engineer needs (read once)

- The governor answers a withheld claim that named `NEW_PLACE` or a held place with `SlotAnswer.place` = the place to name next (a positive int); a grant answers `place=None` and the governor has already left the place itself; a `busy` answer (gate lock held elsewhere) gives back the place the ask named unchanged, so a first `busy` answers `NEW_PLACE` (`0`).
- A place gets a ticket file `<DATA>/unlit/governor/line/gate/<n>.lock`, `n` one above the highest name there (`1.lock` in an empty sandbox). The ticket is an exclusive `flock` held by the app's own descriptor; leaving a place closes the descriptor but the file stays until a later count finds it dead and unlinks it.
- Another app (`wired_app(fakes, governed=True)` again) is another `LineService` and another descriptor, so in one test process it sees the first app's ticket as live, exactly as another process would.
- The line holds a newcomer back with reason `line` while a live ticket is ahead of it (for at most `2 * ahead` asks in a row), so a step that already waits is granted the freed slot first.
- When `<DATA>/unlit/governor/line` is a regular file the line cannot be used: the claim is decided as without the line and a withheld answer whose ask named a place has the reason `"<reason>; line fault: <OS error>"`.
- `slot_waiting_detail(kind, answer)` is `f"waiting for a {kind} slot: {answer.running} running, limit {answer.limit} ({answer.reason})"`.
- The gate lock of the `gate` class is `<DATA>/unlit/governor/slots/gate/gate.lock`; an exclusive `flock` on it through a descriptor of the test's own makes every claim answer `busy` (running `-1`).

## Review Focus

1. A first ask answered `busy` (gate lock held): the answer's place is `NEW_PLACE`, the next ask names `NEW_PLACE` again and takes a place when refused; nothing is left for `NEW_PLACE`. Covered by `if place:`; the spec adds no test that forces `busy`, and none is added here.
2. A claim that raises after the wait already holds a place: the wait leaves the place the previous answer gave (a double leave harms nothing, D7). Pinned by Task 2 row `a later claim is refused`.
3. The governor off: `NEW_PLACE` is sent, the grant answers no place, nothing is left and no folder is made. Already pinned by the existing `test_with_the_governor_off_nothing_is_claimed_or_slept` (asserts no `governor` folder); it must stay green.
4. A place without a ticket (the line cannot be used): the wait shows the fault in its waiting text and still starts once the slot is free; the governor leaves the ticketless place at the grant. Pinned by Task 1 test `test_a_line_fault_shows_in_the_waiting_text`.
5. An agent step tried again: each `holding` call is a new wait with `place` a local starting at `NEW_PLACE`, so a retry asks for a new place at the back (D10). No new test: `place` is a local of `_claim`, and Task 1/2 tests prove every ended wait leaves its place, so a retry cannot inherit one.

---

### Task 1: the wait names, keeps and leaves its place

**Files:**
- Modify: `unlit/modules/workflow/application/services/slot_wait.py` (imports lines 1-11; `holding` docstring lines 38-49; `_claim` lines 56-85)
- Test: `tests/modules/workflow/application/services/test_slot_wait.py` (import block lines 1-15; new helpers and tests appended at the end)

**Interfaces:**
- Consumes (exist already): `NEW_PLACE: int = 0` and `SlotAnswer.place: int | None` from `unlit.modules.workflow.domain.slots`; `StepSlots.claim(kind: str, ceiling: int | None, place: int | None = None) -> SlotAnswer`; `StepSlots.leave(place: int) -> None`; `StepSlots.release(hold: int) -> None`.
- Produces (test helpers in `test_slot_wait.py`, used by Task 2's test 5 in the same file):
  - `LINE: Path = DATA / "unlit" / "governor" / "line"`
  - `class ActingSleeper(FakeSleeper)` with `actions: dict[int, Callable[[], None]]`
  - `def acting(config: str) -> tuple[FakeEdges, App, ActingSleeper]`
  - `def free_ask(app: App) -> str | None`
  - Production: `SlotWaitService._claim` keeps its signature `(kind, seat, ceiling, stop, waiting) -> int`.

Red/green honesty before the code change: tests 1 (`keeps_one_place`), 2 (`later_step_does_not_take`), and 7 (`line_fault`) FAIL; tests 3 (`granted_step_holds_no_place`), 4 (`stop_gives_the_place_up`) and 6 (`never_refused_makes_no_line_folder`) PASS already, because today no wait holds a place at all. They pin the new code once it exists.

- [ ] **Step 1: Extend the import block of `test_slot_wait.py`**

Replace lines 1-15 (the docstring and imports) with exactly:

```python
"""Use case: a step waits for its governor slot, says what it waits for, ends the wait on a stop and gives the slot
back."""
import os
from collections.abc import Callable

import pytest

from tests.fakes.edges import DATA, REPO, FakeEdges, fake_edges, wired_app
from tests.fakes.fake_sleeper import FakeSleeper
from tests.fakes.scripted_agent import ScriptedAgent
from tests.modules.workflow.application.services.governed_host import BROKEN, adaptive, fixed, write_machine
from tests.modules.workflow.application.wired import Wired, running
from unlit.bootstrap.app import App
from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.application.logic.slot_wait import SLOT_INTERRUPTED_DETAIL
from unlit.modules.workflow.application.services.slot_wait import SlotWaitService
from unlit.modules.workflow.domain.errors import SlotsRefused, SlotWaitInterrupted
from unlit.modules.workflow.domain.slots import NEW_PLACE, Seat
```

(`SlotsRefused` is already imported and is used again by Task 2.)

- [ ] **Step 2: Append the helpers to the end of `test_slot_wait.py`**

```python


LINE = DATA / "unlit" / "governor" / "line"


class ActingSleeper(FakeSleeper):
    """A `FakeSleeper` that, once it has recorded its n-th sleep (counted from 0), runs `actions[n]` when there is one;
    what an action raises leaves `sleep`."""

    def __init__(self) -> None:
        super().__init__()
        self.actions: dict[int, Callable[[], None]] = {}

    def sleep(self, seconds: float) -> None:
        super().sleep(seconds)
        action = self.actions.get(len(self.sleeps) - 1)
        if action is not None:
            action()


def acting(config: str) -> tuple[FakeEdges, App, ActingSleeper]:
    """New edge fakes sleeping on a new `ActingSleeper`, the governed app over them on a calm machine with the machine
    file `config`, and that sleeper; the test sets its actions once the apps exist."""
    write_machine(config)
    sleeper = ActingSleeper()
    fakes = fake_edges(sleeper=sleeper)
    return fakes, wired_app(fakes, governed=True), sleeper


def free_ask(app: App) -> str | None:
    """One gate claim through `app`'s port asking for a new place: `None` when granted, its hold given back at once;
    otherwise the reason it was withheld, its answered place given up."""
    slots = app.ports.workflow.slots
    answer = slots.claim("gate", None, NEW_PLACE)
    if answer.hold is not None:
        slots.release(answer.hold)
        return None
    if answer.place:
        slots.leave(answer.place)
    return answer.reason
```

- [ ] **Step 3: Append the tests of this task to the end of `test_slot_wait.py`**

```python


def test_a_waiting_step_keeps_one_place_until_it_is_granted():
    fakes, app, sleeper = acting(fixed(2, 1))
    other, hold = busy_gate(fakes)
    listings: list[list[str]] = []

    def look() -> None:
        listings.append(sorted(os.listdir(LINE / "gate")))

    def look_and_free() -> None:
        look()
        other.ports.workflow.slots.release(hold)

    sleeper.actions.update({0: look, 1: look, 2: look_and_free})
    told: list[str | None] = []
    ran: list[bool] = []

    with service(app, fakes).holding("gate", SEAT, ceiling=None, stop=None, waiting=told.append):
        ran.append(True)

    assert listings == [["1.lock"]] * 3
    assert (sleeper.sleeps, told, ran) == ([5.0] * 3, [WITHHELD, None], [True])


def test_a_later_step_does_not_take_the_slot_the_waiting_step_is_first_for():
    fakes, app, sleeper = acting(fixed(2, 1))
    other, hold = busy_gate(fakes)
    answers: list[str | None] = []

    def free_and_ask() -> None:
        other.ports.workflow.slots.release(hold)
        answers.append(free_ask(other))

    sleeper.actions[0] = free_and_ask
    told: list[str | None] = []
    ran: list[bool] = []

    with service(app, fakes).holding("gate", SEAT, ceiling=None, stop=None, waiting=told.append):
        ran.append(True)

    assert answers == ["line"]
    assert (sleeper.sleeps, told, ran) == ([5.0], [WITHHELD, None], [True])


def test_a_granted_step_holds_no_place_while_it_runs():
    fakes, app, sleeper = acting(fixed(2, 2))
    first, first_hold = busy_gate(fakes)
    second, second_hold = busy_gate(fakes)
    sleeper.actions[0] = lambda: first.ports.workflow.slots.release(first_hold)
    inside: list[str | None] = []

    with service(app, fakes).holding("gate", SEAT, ceiling=None, stop=None, waiting=lambda detail: None):
        second.ports.workflow.slots.release(second_hold)
        inside.append(free_ask(second))

    assert (inside, sleeper.sleeps) == ([None], [5.0])


def test_a_stop_gives_the_place_up():
    fakes, app, _ = acting(fixed(2, 1))
    other, hold = busy_gate(fakes)
    ran: list[bool] = []

    with (
        pytest.raises(SlotWaitInterrupted),
        service(app, fakes).holding("gate", SEAT, ceiling=None, stop=asked(), waiting=lambda detail: None),
    ):
        ran.append(True)

    other.ports.workflow.slots.release(hold)
    assert (ran, free_ask(other)) == ([], None)


def test_a_wait_that_was_never_refused_makes_no_line_folder():
    fakes, app, sleeper = acting(fixed(2, 1))
    ran: list[bool] = []

    with service(app, fakes).holding("gate", SEAT, ceiling=None, stop=None, waiting=lambda detail: None):
        ran.append(True)

    assert (ran, sleeper.sleeps, LINE.exists()) == ([True], [], False)


def test_a_line_fault_shows_in_the_waiting_text():
    fakes, app, sleeper = acting(fixed(2, 1))
    LINE.parent.mkdir(parents=True, exist_ok=True)
    LINE.write_text("not a folder\n", encoding="utf-8")
    other, hold = busy_gate(fakes)
    sleeper.actions[0] = lambda: other.ports.workflow.slots.release(hold)
    told: list[str | None] = []
    ran: list[bool] = []

    with service(app, fakes).holding("gate", SEAT, ceiling=None, stop=None, waiting=told.append):
        ran.append(True)

    assert len(told) == 2
    assert told[0] is not None
    assert told[0].startswith("waiting for a gate slot: 1 running, limit 1 (limit; line fault: ")
    assert told[0].endswith(")")
    assert (told[1], ran, sleeper.sleeps) == (None, [True], [5.0])

```

- [ ] **Step 4: Run the new tests and watch the right ones fail**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_slot_wait.py -k "keeps_one_place or later_step_does_not_take or granted_step_holds_no_place or stop_gives_the_place_up or never_refused_makes_no_line_folder or line_fault_shows"`

Expected: 3 failed, 3 passed.
- FAIL `test_a_waiting_step_keeps_one_place_until_it_is_granted`: `FileNotFoundError` from `os.listdir(LINE / "gate")` (no wait takes a place, so no ticket folder exists).
- FAIL `test_a_later_step_does_not_take_the_slot_the_waiting_step_is_first_for`: `answers == [None]`, not `["line"]` (the other app's ask is granted).
- FAIL `test_a_line_fault_shows_in_the_waiting_text`: `told[0]` is `"waiting for a gate slot: 1 running, limit 1 (limit)"`, no `line fault` suffix.
- PASS `granted_step_holds_no_place`, `stop_gives_the_place_up`, `never_refused_makes_no_line_folder` (nothing holds a place yet; they pin the code of Step 5).

If any other outcome appears, stop and report.

- [ ] **Step 5: Change `SlotWaitService` in `slot_wait.py`**

5a. Change the import on line 11 from

```python
from unlit.modules.workflow.domain.slots import Seat
```

to

```python
from unlit.modules.workflow.domain.slots import NEW_PLACE, Seat
```

5b. Replace the whole `holding` docstring (lines 38-49) with exactly this (every existing promise kept, one sentence added after the `stop=None` sentence):

```python
        """Run the block only while a slot of class `kind` is held, at most `ceiling` of them in this process.

        Each claim's limit changes are recorded, in order, as `governor_limit` notices at `seat`, granted or withheld.
        While the slot is withheld, `waiting` is given `slot_waiting_detail(kind, answer)` whenever that text differs
        from the last one it was given; then, when `stop` is given and asked, `waiting` is given
        `SLOT_INTERRUPTED_DETAIL` and `SlotWaitInterrupted(seat.phase)` is raised, nothing slept and nothing held;
        otherwise the wait sleeps `SLOT_POLL` seconds and claims again. `stop=None` is never asked. A withheld wait
        keeps one place in the line of class `kind` from its first refusal, naming the same place at every later ask,
        and gives it up when the wait ends, by a grant, a stop or any error. When a claim is granted after a wait,
        `waiting` is given `None` once before the block runs. The slot is given back once when the block ends, by any
        exception too, which propagates unchanged; a hold of `0` is never given back. An exception raised between the
        grant and the block (a notice record of the granted claim, or `waiting(None)`) gives the slot back once and
        propagates unchanged, the block not run. An error of the claim (`SlotsRefused`, or `ValueError` for a class
        other than `agent` and `gate`) propagates, nothing held.
        """
```

5c. Replace the whole `_claim` method (lines 53-85, from `def _claim(` to `self._sleeper.sleep(SLOT_POLL)`) with exactly:

```python
    def _claim(
        self, kind: str, seat: Seat, ceiling: int | None, stop: StopCheck | None, waiting: Callable[[str | None], None]
    ) -> int:
        shown: str | None = None
        waited = False
        place: int | None = NEW_PLACE
        try:
            while True:
                answer = self._slots.claim(kind, ceiling, place)
                place = answer.place
                try:
                    for change in answer.changes:
                        self._notices.record_notice(
                            "governor_limit", change, story_id=seat.story_id, card_id=seat.card_id, phase=seat.phase,
                            attempt=seat.attempt,
                        )
                    if answer.hold is not None and waited:
                        waiting(None)
                except BaseException:
                    self._give_back(answer.hold)
                    raise
                if answer.hold is not None:
                    return answer.hold
                waited = True
                detail = slot_waiting_detail(kind, answer)
                if detail != shown:
                    waiting(detail)
                    shown = detail
                if stop is not None and stop.stop_requested():
                    waiting(SLOT_INTERRUPTED_DETAIL)
                    raise SlotWaitInterrupted(seat.phase)
                self._sleeper.sleep(SLOT_POLL)
        finally:
            if place:
                self._slots.leave(place)
```

Why each line matters (do not "simplify"): `place = answer.place` comes right after the claim and before any notice, so an exception from a notice, from `waiting`, from the stop or from the sleeper leaves the place this answer gave; a claim that raises never reaches the assignment, so the previous answer's place is the one left. `if place:` skips `None` (a grant: the governor already left it; a withheld answer holding no place) and `NEW_PLACE` (`0`: no place taken yet, e.g. a first `busy`). `_give_back` is unchanged.

- [ ] **Step 6: Run THE FIVE**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_slot_wait.py tests/modules/workflow/application/test_verify_suite.py tests/modules/workflow/application/test_walk_task.py tests/modules/workflow/application/services/test_step_runner.py tests/modules/workflow/application/services/test_agent_runner.py`

Expected: all pass. If an existing test fails, stop and report; do not edit it.

- [ ] **Step 7: Run ruff and xarch**

Run: `uv run ruff check` then `uv run xarch check --strict`
Expected: both clean (no `#` comments were added).

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/workflow/application/services/slot_wait.py tests/modules/workflow/application/services/test_slot_wait.py
git commit -m "feat(workflow): a step's wait holds one place in the line and gives it up when it ends"
```

---

### Task 2: every way a wait ends gives the place up, and the suite waits in the same line

**Files:**
- Modify: `unlit/modules/workflow/application/services/suite_verdict_service.py` (the `judge` docstring, lines 24-40; no code)
- Test: `tests/modules/workflow/application/services/test_slot_wait.py` (append at the end)
- Test: `tests/modules/workflow/application/test_verify_suite.py` (import block lines 1-25; append one test at the end)

**Interfaces:**
- Consumes from Task 1 (in `test_slot_wait.py`): `ActingSleeper` (`actions: dict[int, Callable[[], None]]`), `acting(config: str) -> tuple[FakeEdges, App, ActingSleeper]`, `free_ask(app: App) -> str | None`, plus the file's existing `busy_gate(fakes) -> tuple[App, int]`, `service(app, fakes) -> SlotWaitService`, `SEAT`, `WITHHELD`. In `test_verify_suite.py`: the existing `ReleasingSleeper` (its `release` is swapped for a no-op before it runs, so an action may set the next one), `wired(...)`, `ran(w)`, `gates_free(w)`, `GREEN`, `WT`, `CWD`.
- Produces: nothing later tasks use.

Red honesty: Task 1 already landed the code, so both tests of this task pass on their first run. Step 3 and Step 9 prove each can fail by undoing one line of Task 1 for the length of one run and restoring it.

- [ ] **Step 1: Append the parametrised error test to the end of `test_slot_wait.py`**

```python


Outcome = tuple[Callable[[str | None], None], BaseException]
Setup = Callable[[App, ActingSleeper, pytest.MonkeyPatch], Outcome]


def raising(failure: BaseException) -> Callable[..., None]:
    """A callable that raises `failure` whatever it is given."""

    def act(*args: object, **kwargs: object) -> None:
        raise failure

    return act


def ignore(detail: str | None) -> None:
    """A `waiting` callback that records nothing."""


def waiting_raises(app: App, sleeper: ActingSleeper, monkeypatch: pytest.MonkeyPatch) -> Outcome:
    failure = RuntimeError("the run lost its lease")

    def waiting(detail: str | None) -> None:
        if detail == WITHHELD:
            raise failure

    return waiting, failure


def sleeper_interrupts(app: App, sleeper: ActingSleeper, monkeypatch: pytest.MonkeyPatch) -> Outcome:
    failure = KeyboardInterrupt()
    sleeper.actions[0] = raising(failure)
    return ignore, failure


def notice_raises(app: App, sleeper: ActingSleeper, monkeypatch: pytest.MonkeyPatch) -> Outcome:
    failure = RuntimeError("the journal lost its lease")
    monkeypatch.setattr(app.ports.workflow.journal, "record_notice", raising(failure))
    return ignore, failure


def later_claim_refused(app: App, sleeper: ActingSleeper, monkeypatch: pytest.MonkeyPatch) -> Outcome:
    failure = SlotsRefused("the machine file broke a rule")
    slots = app.ports.workflow.slots
    claim = slots.claim
    calls: list[int | None] = []

    def claimed(kind: str, ceiling: int | None, place: int | None = None):
        calls.append(place)
        if len(calls) > 1:
            raise failure
        return claim(kind, ceiling, place)

    monkeypatch.setattr(slots, "claim", claimed)
    return ignore, failure


@pytest.mark.parametrize("config, setup", [
    pytest.param(fixed(2, 1), waiting_raises, id="the waiting callback raises"),
    pytest.param(fixed(2, 1), sleeper_interrupts, id="the sleeper raises an interrupt"),
    pytest.param(adaptive(), notice_raises, id="a limit notice of a withheld claim raises"),
    pytest.param(fixed(2, 1), later_claim_refused, id="a later claim is refused"),
])
def test_an_error_while_waiting_gives_the_place_up(config: str, setup: Setup, monkeypatch: pytest.MonkeyPatch):
    fakes, app, sleeper = acting(config)
    other, hold = busy_gate(fakes)
    waiting, failure = setup(app, sleeper, monkeypatch)
    ran: list[bool] = []

    with (
        pytest.raises(type(failure)) as raised,
        service(app, fakes).holding("gate", SEAT, ceiling=None, stop=None, waiting=waiting),
    ):
        ran.append(True)

    assert raised.value is failure
    other.ports.workflow.slots.release(hold)
    assert (ran, free_ask(other)) == ([], None)
```

Notes for the engineer: `adaptive()` is used for the notice row because `fixed` mode reports no limit changes; its first claim (with the other app holding the only gate slot of the starting limit 1) is withheld and carries the `start` change, so `record_notice` is called on a withheld claim that already took a place. `monkeypatch` of `app`'s own `slots` object does not touch `other`'s, which is a separate app.

- [ ] **Step 2: Run it**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_slot_wait.py -k an_error_while_waiting_gives_the_place_up`
Expected: 4 passed (the `finally` of Task 1 already leaves the place).

- [ ] **Step 3: Prove the test can fail, then restore**

Temporarily, in `unlit/modules/workflow/application/services/slot_wait.py`, change the last line of `_claim` from `                self._slots.leave(place)` to `                pass`.
Run: `uv run pytest -q tests/modules/workflow/application/services/test_slot_wait.py -k an_error_while_waiting_gives_the_place_up`
Expected: 4 failed, each on `free_ask(other)` answering `'line'` instead of `None`.
Then restore the line to `                self._slots.leave(place)` and run `git diff --stat -- unlit/modules/workflow/application/services/slot_wait.py`: Expected: no output (the file equals Task 1's commit).

- [ ] **Step 4: Add the import to `test_verify_suite.py`**

After the line `from unlit.modules.workflow.domain.errors import SlotsRefused` (line 25), add:

```python
from unlit.modules.workflow.domain.slots import NEW_PLACE
```

- [ ] **Step 5: Append the suite test to the end of `test_verify_suite.py`**

```python


def test_a_suite_waits_in_line_behind_a_step_that_asked_first():
    sleeper = ReleasingSleeper()
    w = wired(commands=[(["pytest"], GREEN)], folders=[WT], governed=fixed(2, 1), sleeper=sleeper)
    holder = wired_app(w.fakes, governed=True).ports.workflow.slots
    held = holder.claim("gate", None).hold
    assert held is not None
    step = wired_app(w.fakes, governed=True).ports.workflow.slots
    first = step.claim("gate", None, NEW_PLACE)
    assert (first.hold, first.reason, bool(first.place)) == (None, "limit", True)
    starts: list[tuple[bool, list[tuple[list[str], str]]]] = []

    def step_starts() -> None:
        answer = step.claim("gate", None, first.place)
        starts.append((answer.hold is not None, ran(w)))
        if answer.hold is not None:
            hold = answer.hold
            sleeper.release = lambda: step.release(hold)

    def holder_leaves() -> None:
        holder.release(held)
        sleeper.release = step_starts

    sleeper.release = holder_leaves

    result = w.workflow.verify_suite(VerifySuite(WT, ("pytest",), False))

    assert starts == [(True, [])]
    assert (result, ran(w), sleeper.sleeps) == (SuiteVerified(), [(["pytest"], CWD)], [5.0] * 3)
    assert gates_free(w)
```

What happens, so the engineer can check the expected numbers: the step asks first and is withheld for the limit with place 1 (ticket `1.lock`). The suite's first ask is withheld for the limit with its own place (ticket `2.lock`); sleep 1 frees the holder's slot. The suite's second ask has a live ticket ahead and is withheld for `line`; at sleep 2 the step asks with its place and is granted while the suite has run nothing (`ran(w) == []`). The suite's third ask is withheld for the limit (the step holds the slot); sleep 3 releases the step's slot. The suite's fourth ask is granted, the suite runs once, the slot is given back.


- [ ] **Step 6: Change the `judge` docstring in `suite_verdict_service.py`**

Replace the whole `judge` docstring (lines 24-40) with exactly (the sentence about the line is new; every other promise is kept word for word):

```python
        """The suite's verdict.

        An empty suite is judged by the verification gate, with the caller-provided wording, before anything runs and
        with no slot claimed and no profile read: `SuiteMissing` with the gate's detail unless
        `allow_no_verification`, else `SuiteVerified`. Otherwise the suite runs only while one `gate` slot is held,
        this process holding at most the `gates_max` of the profile of `worktree` (no project ceiling when it sets
        none or cannot be read; the profile is read once per worktree and process): while the slots are full it
        claims again every `SLOT_POLL` seconds, recording nothing for the wait and asking `stop` before each sleep:
        once a stop was requested, `SlotWaitInterrupted` is raised with nothing run or slept and no slot held
        (`stop=None` is never asked); the slot is given back when the suite ends, by an error too, before the verdict
        is computed. While it waits, the suite stands in the same line of `gate` slots as every step: one place from
        its first refusal, given up when the wait ends. The commands run in
        `worktree` in order, stopping at the first that fails: `SuiteVerified` when all pass, else `SuiteFailed` with
        the suite's detail. A `worktree` that is not an existing absolute folder, or malformed commands, raise
        `ValueError` before any command runs; a command that cannot start raises `VerifyError`. A claim the governor
        cannot decide raises `SlotsRefused`, with nothing run and no slot held.
        """
```

No code line of `suite_verdict_service.py` changes.

- [ ] **Step 7: Run the suite test**

Run: `uv run pytest -q tests/modules/workflow/application/test_verify_suite.py -k suite_waits_in_line`
Expected: 1 passed.

- [ ] **Step 8: Prove the suite test can fail, then restore**

Temporarily, in `unlit/modules/workflow/application/services/slot_wait.py`, change `        place: int | None = NEW_PLACE` to `        place: int | None = None`.
Run: `uv run pytest -q tests/modules/workflow/application/test_verify_suite.py -k suite_waits_in_line`
Expected: FAIL on `assert starts == [(True, [])]` with `starts == []` (the suite names no place, takes the freed slot at its second ask and runs before the step asks again; one sleep only).
Then restore the line to `        place: int | None = NEW_PLACE` and run `git diff --stat -- unlit/modules/workflow/application/services/slot_wait.py`: Expected: no output.

- [ ] **Step 9: Run THE FIVE, ruff and xarch**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_slot_wait.py tests/modules/workflow/application/test_verify_suite.py tests/modules/workflow/application/test_walk_task.py tests/modules/workflow/application/services/test_step_runner.py tests/modules/workflow/application/services/test_agent_runner.py`
Expected: all pass.
Run: `uv run ruff check` then `uv run xarch check --strict`
Expected: both clean.
Run: `git diff -M --numstat -- unlit tests`: the added plus deleted lines summed over the four files; about 330 is expected (the re-indented loop in `_claim` counts); stop and report only if it passes 350.

- [ ] **Step 10: Commit**

```bash
git add unlit/modules/workflow/application/services/suite_verdict_service.py tests/modules/workflow/application/services/test_slot_wait.py tests/modules/workflow/application/test_verify_suite.py
git commit -m "test(workflow): every end of a wait gives its place up and the suite waits in the same line"
```
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text fa0fde89 -->
