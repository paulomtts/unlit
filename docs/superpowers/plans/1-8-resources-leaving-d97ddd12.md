# 1.8 resources: leaving the line; ceilings and limits — design spec

Card `d97ddd12` (plan card 8 of milestone `ca745332`, the slot line). Plan-Key `slot-line/leave`.

Parent design: `docs/superpowers/specs/2026-12-29-slot-line-design.md` on the branch `docs/slot-line-spec`
(read it with `git show docs/slot-line-spec:docs/superpowers/specs/2026-12-29-slot-line-design.md`). Line numbers
below are of that file at that branch. Where this spec and the parent differ, the card is right, and this spec
follows the card.

## 1. Goal

1. A wait that ends without a grant can give up its place in the line, through `ResourcesController.leave`
   (the use case `LeaveLine`).
2. The line is proved, through the real controllers, in the cases where two waiting asks differ in their project
   ceiling or in their limit, inside one run, and around a busy gate lock.

## 2. Inherited constraints

| What | Where in the parent design |
|---|---|
| L1 order: no step refused after a waiting step starts before it, unless L4 applies | table of guarantees, line 27 |
| L4 bounded in asks: at most `min(2 x places ahead, 12)` `line` refusals in a row without the line moving | line 30 |
| L7 one place per wait, given up on every way the wait ends; `LeaveLine` is the way for a wait that ends without a grant | line 33; D6, lines 84-89 |
| L10 with `UNLIT_RESOURCES=off` nothing of the line is read or written | line 36 |
| D5 a capped waiter keeps its place; another run's step behind it yields 2 asks per such place; inside one run order holds | lines 78-82 |
| D6 a place is taken at the first refusal that is not `busy`, kept with the same number, given up by a grant, by `LeaveLine`, by process death | lines 84-89 |
| D7 a place is a number of the process, never used twice; leaving twice, or a place never given, harms nobody | lines 90-96 |
| 4.5 `busy`: nothing decided, the place and its count as they were; a first ask keeps `NEW_PLACE` | lines 259-301 (line 296) |
| 4.6 the contract: `LeaveLine(place: int)`, `LineLeft` ("The place is given up, or there was none."), `LeaveLineResult = LineLeft`, `ResourcesController.leave(cmd: LeaveLine) -> LeaveLineResult`; `SlotGranted`, `ReleaseSlot`, `ShowResources` unchanged | lines 303-336 |
| 4.8 wiring: one `LineService(ports.line)` handed to the governor and to the controller | section 4.8 |
| Section 5 scenarios 7, 11, 12, 13, 15, 21, 22, 27 | lines 372-404 |

## 3. Observable behavior

### 3.1 The contract (`unlit.modules.resources.contract`)

- `LeaveLine`: a frozen dataclass in `contract/commands.py`, one field `place: int`. Its docstring states the
  contract: give up the place a `SlotWithheld` of this process answered.
- `LineLeft`: a frozen dataclass without fields in `contract/results.py`, docstring exactly
  `"""The place is given up, or there was none."""`.
- `LeaveLineResult = LineLeft`, at the end of `contract/results.py` beside `ReleaseSlotResult`.
- `contract/__init__.py` imports and lists in `__all__` all three: `LeaveLine`, `LineLeft`, `LeaveLineResult`.
- Nothing else in the contract changes. `ReleaseSlot`, `SlotReleased`, `SlotUnknown`, `ReleaseSlotResult`,
  `ClaimSlot`, `SlotGranted`, `SlotWithheld` stay as they are.

### 3.2 The controller

- `ResourcesController.__init__(self, service: MachineService, governor: GovernorService, line: LineService)`.
  `LineService` is `unlit/modules/resources/application/services/line_service.py`.
- `ResourcesController.leave(self, cmd: LeaveLine) -> LeaveLineResult`: asks the line service to leave `cmd.place`
  and answers `LineLeft()` whatever that call answered. Two statements (the call, then `return LineLeft()`), so the
  `xarch` guard `pass-through` does not list it.
- `leave` always answers `LineLeft()`, and raises nothing:
  - for a place this process holds: the place is forgotten and its ticket dropped, so it no longer stands ahead of
    any ask, of this process or of another;
  - for a place never given, a place already left, `NEW_PLACE`, or a number another process holds: nothing changes;
  - with the governor off (`UNLIT_RESOURCES=off`): nothing changes and no file or folder of the governor is made
    (L10);
  - no machine file is read: a missing or broken machine file does not change the answer.
  The line service already behaves this way (`LineService.leave`, `line_service.py:101`, swallows every error and
  ignores numbers it does not hold); the controller adds no error handling.
- `show`, `claim` and `release` do not change. `GovernorService` does not change.

### 3.3 The wiring (`unlit/bootstrap/app.py`)

- In the function `_resources` (find it by name; the file was changed after the parent design was written), the
  controller is built as `ResourcesController(machine_service, governor_service, line_service)`, with the same
  `line_service` object the governor gets. No other place builds a `ResourcesController` (checked: only
  `_resources`).
- That the two share one object is observable: a place given by a claim is left by `leave` on the same controller
  (test `test_a_place_left_no_longer_holds_back_the_next_asker`). With two different `LineService` objects, `leave`
  would find no place, and the next asker would read `line`.

### 3.4 The line with different ceilings and limits (already built by cards 1.6 and 1.7; proved here)

All in `fixed` mode, `gate` class, each controller its own app (one process each), `ceiling` the project ceiling of
the ask.

1. **A first in line at its project ceiling** (D5, scenario 11). Limit 2. A holds one slot and asks with
   `ceiling=1`: refused `project ceiling`, place 1. B (another process) asks with a slot free: `line` twice, then
   granted. A's capped place holds B back exactly 2 asks (L4 with one place ahead), not forever.
2. **Inside one run** (D5, scenario 12). Limit 2. One controller holds one slot and has two places waiting under
   `ceiling=1` (both refused `project ceiling`, places 1 and 2). The slot is released. The later place (2) asks:
   `line`. Once the earlier place (1) was granted, the later one reads `project ceiling`.
3. **A first in line with a lower limit** (scenario 13). A's process read a machine file of `gates_max = 1` and
   keeps it (the machine file is read once per process, at its first claim); B's process read `gates_max = 2`. A
   holds the one slot of its own limit and waits for `limit`. B asks: `line` twice, then granted.
4. **A busy gate lock** (4.5 line 296, scenario 15). An ask while another descriptor holds
   `slots/gate/gate.lock` answers `busy`, `running` -1, and the place it named. It counts nothing: after one `line`
   and one `busy`, the next ask still reads `line`, and the one after it is granted. A first ask that is `busy`
   answers `NEW_PLACE` and takes no place: its next ask is refused with the place 1, this process's first number.
5. **A place this process never had** (D7, scenario 21). An ask that names a number this process never gave is a
   new place, at the back: with another place waiting and a slot free, it reads `line` with this process's place 1.

## 4. Error paths

- `leave` has no error path: `LineLeft()` is the only answer, also for every bad input (a never given number, a
  number left twice, a number of another process, `NEW_PLACE`, the governor off, a broken machine file).
- A `busy` claim is not an error; its answer is in 3.4 (4).
- Nothing in `runs.db`, no event kind, no command line option, no exit code changes.

## 5. Tests

Tier: **integration**, the use-case tier of `tests/modules/resources/application/` (`uv run xarch where` on
`test_leave_line.py`: "test, integration tier ... one `Result` variant per path, driven through the controller").
Why: every case is one use case driven through the real `ResourcesController`, as `bootstrap/` wires it
(`tests/modules/resources/application/wired.py`), over the real flock adapters in the sandbox; only the edges are
faked. No unit test: the controller method has no logic of its own, and `LineService.leave` is already covered by
its own unit tests (`tests/modules/resources/application/services/test_line_service.py`).

Shared rules for both files:
- Each table row is a `pytest.param(..., id=...)`; `given` is `{"config": <machine file or None>, "seed": <fn>}`,
  `when` is `(name of the controller, command)`, `then` the `Result`. The `conftest.py` there empties the sandbox
  before each test.
- Seeds assert the answers they rely on, as the seeds of `test_claim_slot_line.py` do.
- Helpers come from `tests/modules/resources/application/wired.py` (`controller`) and `host_files.py` (`fixed`,
  `write_config`, `BROKEN`), and from `tests/fakes/edges.py` (`DATA`). No test module imports another test
  module: `test_leave_line.py` defines its own `GOVERNOR`, `gate()` and seeds.
- No fake or stand-in for the line, nothing added to `tests/fakes/`, no sleeps, no wall clock, no `#` comments.

### 5.1 `tests/modules/resources/application/test_leave_line.py` (new)

Module docstring: `"""Use case: give up the place of a wait in the slot line of its class."""`

Table `test_leave_line(given, when, then)`; the test writes `given["config"]`, runs the seed, sends
`apps[who].leave(cmd)` and asserts it equals `then`. Every row's `then` is `LineLeft()`.

| id | config | seed | when |
|---|---|---|---|
| `a place held is left` | `fixed(2, 1)` | X holds the one `gate` slot; A asked `gate(NEW_PLACE)`: `SlotWithheld(1, 1, "limit", (), 1)` | `("A", LeaveLine(1))` |
| `a place never given` | `fixed(2, 1)` | A, a governed controller that asked nothing | `("A", LeaveLine(3))` |
| `a place left twice` | `fixed(2, 1)` | as the first row, then `A.leave(LeaveLine(1)) == LineLeft()` | `("A", LeaveLine(1))` |
| `the governor off` | `None` | A, a controller with `governed=False` | `("A", LeaveLine(1))` |
| `a broken machine file` | `BROKEN` | A, a governed controller that asked nothing | `("A", LeaveLine(1))` |

The fifth row is not in the card's list; it pins "no machine file read" (Review Focus 1).

Standalone tests:
- `test_a_place_left_no_longer_holds_back_the_next_asker`: `fixed(2, 1)`. X holds the slot (`SlotGranted(1)`); A
  asks `gate(NEW_PLACE)`: `SlotWithheld(1, 1, "limit", (), 1)`; X releases hold 1: `SlotReleased()`. When:
  `A.leave(LeaveLine(1))`. Then: it answers `LineLeft()`, and a new controller B's `gate(NEW_PLACE)` is
  `SlotGranted(1)` (without the leave it would read `line`, as the existing row "a newcomer with a slot free stands
  behind the one who waits" shows). This is also the test of the wiring in 3.3.
- `test_the_governor_off_leaves_without_a_governor_folder`: `controller(governed=False).leave(LeaveLine(1))` is
  `LineLeft()` and `GOVERNOR` (`DATA / "unlit" / "governor"`) does not exist afterwards (L10, scenario 27).
- `test_a_place_another_process_holds_by_the_same_number_is_not_left` (Review Focus 2): `fixed(2, 1)`. X holds the
  slot, A waits with place 1, X releases. When: B (a new controller that asked nothing) sends `LeaveLine(1)`:
  `LineLeft()`. Then: B's `gate(NEW_PLACE)` still reads `SlotWithheld(1, 0, "line", (), 1)` — A's place 1 is still
  ahead.

### 5.2 Rows added to `test_claim_slot_in_line` in `tests/modules/resources/application/test_claim_slot_line.py`

Only rows and new seed functions are added; the test function, its existing rows, the other tests and the existing
helpers are not edited. The rows use the file's own `gate`, `controller`, `fixed`, `write_config`,
`gate_lock_held_elsewhere` and the existing seeds `a_waits_and_x_releases` and `a_and_b_wait_and_x_releases`.
Hold numbers: each controller counts its own holds from 1, so B's first grant is hold 1 whatever slot file it gets, and X's second grant is hold 2.

| id | config | seed (new seeds named here) | when | then |
|---|---|---|---|---|
| `a first in line at its project ceiling: another run's step yields after two asks` | `fixed(2, 2)` | `a_capped_ahead_and_b_refused_twice`: A `gate()` → `SlotGranted(1)`; A `gate(NEW_PLACE, ceiling=1)` → `SlotWithheld(2, 1, "project ceiling", (), 1)`; B (new) `gate(NEW_PLACE)` → `SlotWithheld(2, 1, "line", (), 1)`; B `gate(1)` → `SlotWithheld(2, 1, "line", (), 1)` | `("B", gate(1))` | `SlotGranted(1)` |
| `inside one run the earlier step gets the run's free slot` | `fixed(2, 2)` | `one_run_waits_twice_and_releases`: X `gate()` → `SlotGranted(1)`; X `gate(NEW_PLACE, ceiling=1)` → `SlotWithheld(2, 1, "project ceiling", (), 1)`; X `gate(NEW_PLACE, ceiling=1)` → `SlotWithheld(2, 1, "project ceiling", (), 2)`; X releases hold 1 → `SlotReleased()` | `("X", gate(2, ceiling=1))` | `SlotWithheld(2, 0, "line", (), 2)` |
| `inside one run the later step reads the project ceiling once the earlier holds the slot` | `fixed(2, 2)` | `one_run_waits_twice_and_the_earlier_is_granted`: the seed above, then X `gate(1, ceiling=1)` → `SlotGranted(2)` | `("X", gate(2, ceiling=1))` | `SlotWithheld(2, 1, "project ceiling", (), 2)` |
| `a first in line with a lower limit: the step behind yields after two asks` | `fixed(2, 1)` | `a_lower_limit_ahead_and_b_refused_twice`: A `gate()` → `SlotGranted(1)` (A now keeps `gates_max = 1`); `write_config(fixed(2, 2))`; A `gate(NEW_PLACE)` → `SlotWithheld(1, 1, "limit", (), 1)`; B (new, built after the rewrite) `gate(NEW_PLACE)` → `SlotWithheld(2, 1, "line", (), 1)`; B `gate(1)` → `SlotWithheld(2, 1, "line", (), 1)` | `("B", gate(1))` | `SlotGranted(1)` |
| `a busy gate lock keeps the place and counts nothing` | `fixed(2, 1)` | `b_refused_for_the_line_then_busy`: `a_and_b_wait_and_x_releases()`; B `gate(1)` → `SlotWithheld(1, 0, "line", (), 1)`; under `gate_lock_held_elsewhere()`: B `gate(1)` → `SlotWithheld(1, -1, "busy", (), 1)` | `("B", gate(1))` | `SlotWithheld(1, 0, "line", (), 1)` |
| `after a busy ask the line still yields after two line refusals` | `fixed(2, 1)` | `b_refused_for_the_line_busy_and_the_line`: the seed above, then B `gate(1)` → `SlotWithheld(1, 0, "line", (), 1)` | `("B", gate(1))` | `SlotGranted(1)` |
| `a busy first ask takes no place` | `fixed(2, 1)` | `a_waits_and_b_asks_first_while_busy`: `a_waits_and_x_releases()`; under `gate_lock_held_elsewhere()`: B `gate(NEW_PLACE)` → `SlotWithheld(1, -1, "busy", (), NEW_PLACE)` | `("B", gate(NEW_PLACE))` | `SlotWithheld(1, 0, "line", (), 1)` |
| `a place this process never had is a new place` | `fixed(2, 1)` | `a_waits_and_x_releases` | `("B", gate(5))` | `SlotWithheld(1, 0, "line", (), 1)` |

Why these values:
- Rows 1 and 4: B has one place ahead, so L4 lets it be refused `line` at most 2 asks in a row; its first ask,
  `NEW_PLACE` refused `line`, counts as the first (`LineService.refused` adds one for `line` on a new place too).
- Row 2: the released slot leaves X holding 0 against `ceiling=1`, so the ceiling no longer refuses; place 1 is
  ahead, so place 2 reads `line` (L1 inside one run). Row 3: place 1's grant gives its place up; place 2 is first,
  but X now holds 1 slot against `ceiling=1`.
- Rows 5 and 6: if `busy` counted as a `line` refusal, row 5 would be granted; row 6 shows the count is two `line`
  refusals, as without the busy ask.
- Row 7: the busy ask took no number, so the next refusal gives B its first number, 1, at the back behind A.
- Row 8: differs from the existing row "a place this process never gave is answered with a new one" in that a
  place is already waiting: the unknown number goes to the back (`line`), it does not take A's turn.

The lock is held only inside the seed, through the file's own `gate_lock_held_elsewhere` (already defined in
`test_claim_slot_line.py`), and released before the seed returns; the `when` runs with it free.

### 5.3 Tests that must stay green unchanged

`test_release_slot.py`, `test_show_resources.py`, `test_claim_slot.py`, `test_claim_slot_adaptive.py`, every
existing row and test of `test_claim_slot_line.py`, and the workflow tests that build the app. An existing test that
fails is a finding: stop and report it.

## 6. Out of scope

- `adaptive` mode and the line (card 1.9).
- The workflow side: `StepSlots.leave`, `ResourcesStepSlots`, `SlotWaitService` naming and leaving a place (cards 2.1,
  2.2). Until card 2.2, no caller of the program sends `LeaveLine`.
- `ReleaseSlot` and `ResourcesController.release`; `GovernorService` (all of it); `LineService`; the adapters
  `flock_slot_files.py` and `flock_slot_line.py`; `control_law.py`, `ceilings.py`, `sampler_service.py`,
  `machine_service.py`; the limits, the memory check, the "swapping" cut.
- `tests/fakes/`, `tests/recordings/`, `architecture/`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`,
  `uv.lock`.
- The stored format: nothing in `runs.db`, no new event kind, command, option or exit code.

## 7. Stop conditions

- `uv run xarch check --strict` lists `ResourcesController.leave` under `pass-through`: stop and say so.
- An `xarch` fix asks for a change outside the card's files: stop and say so.
- The change passes 350 lines by `git diff -M --numstat` (plans and specs not counted): stop, say so, and say where
  it would split (the natural split: the contract, controller and wiring with `test_leave_line.py`; then the rows
  of `test_claim_slot_line.py`). Estimate: about 25 lines of code, about 160 of tests.
- An existing test fails: stop and report it.

## 8. For the planner

Files (all from the card):
- `unlit/modules/resources/contract/commands.py` — add `LeaveLine` after `ReleaseSlot`.
- `unlit/modules/resources/contract/results.py` — add `LineLeft` after `SlotUnknown`, `LeaveLineResult = LineLeft`
  after `ReleaseSlotResult`.
- `unlit/modules/resources/contract/__init__.py` — import and export the three.
- `unlit/modules/resources/application/controller.py` — the `line` parameter and `leave`.
- `unlit/bootstrap/app.py` — `_resources` passes `line_service` to the controller.
- `tests/modules/resources/application/test_leave_line.py` — new (run `uv run xarch where` on it first: done, it is
  the integration tier mirroring `application/controller.py`).
- `tests/modules/resources/application/test_claim_slot_line.py` — the rows and seeds of 5.2.

Suggested tasks: (1) contract + controller + wiring with `test_leave_line.py` (TDD: the table fails on the missing
import, then passes); (2) the rows of 5.2 (they exercise code of cards 1.6/1.7 and should pass when written; a row
that fails is a finding about that code, to be reported, not adapted).

Commands a step may run (the card's step rule):
- `uv run pytest -q tests/modules/resources/application/test_leave_line.py tests/modules/resources/application/test_claim_slot_line.py tests/modules/resources/application/test_release_slot.py tests/modules/resources/application/test_show_resources.py`
- `uv run ruff check`
- `uv run xarch check --strict`

Never in a step: the whole suite, a whole folder, `uv run pytest -q -n 4`, or a long command in the background.

## 9. Review Focus (inputs the card's list does not pin)

1. `leave` with a broken machine file must still answer `LineLeft()` and read nothing: row `a broken machine file`.
2. `leave` of a number that another process holds must not drop that process's ticket (D7): test
   `test_a_place_another_process_holds_by_the_same_number_is_not_left`.
3. The controller and the governor must share one `LineService`: proved by
   `test_a_place_left_no_longer_holds_back_the_next_asker`.
4. A busy first ask must not consume a place number: row `a busy first ask takes no place`.
5. `leave` after the place was granted (the governor already gave it up) must be a no-op: covered by `LineService`
   unit tests and by D7; the row `a place left twice` pins the same path (a number no longer held).

---

# 1.8 resources: leaving the line; ceilings and limits — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A wait that ends without a grant gives up its place in the slot line through `ResourcesController.leave(LeaveLine)`, and the line is proved through the real controllers for differing project ceilings, differing limits, one run, and a busy gate lock.

**Architecture:** Three contract names (`LeaveLine`, `LineLeft`, `LeaveLineResult`), a `line: LineService` parameter on `ResourcesController` and a two-statement `leave` method that delegates to the existing `LineService.leave`; `bootstrap/app.py::_resources` hands the governor's own `LineService` object to the controller. Everything else is tests: a new integration-tier table `test_leave_line.py`, and new rows and seeds in `test_claim_slot_line.py` for behaviour cards 1.6/1.7 already built.

**Tech Stack:** Python 3, pytest (parametrized tables of `pytest.param(given, when, then)`), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/1-8-resources-leaving-d97ddd12.md` (copied in full at the top of this file, before the plan).

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay). The `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- `LineLeft`'s docstring is exactly `"""The place is given up, or there was none."""`.
- `leave` is two statements (the call, then `return LineLeft()`), so the `xarch` guard `pass-through` does not list it.
- The controller adds no error handling; `LineService.leave` already swallows every error.
- `show`, `claim`, `release`, `GovernorService`, `LineService`, the adapters, `tests/fakes/`, `tests/recordings/`, `architecture/`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `uv.lock` do not change.
- No fake or stand-in for the line, nothing added to `tests/fakes/`, no sleeps, no wall clock. No test module imports another test module.
- Tests write files only through the sandbox helpers (`tests/fakes/edges.py`), never by name under `/tmp`.
- Step rule: never run the whole suite, a whole folder, `uv run pytest -q -n 4`, or a long command in the background. Allowed commands:
  - `uv run pytest -q tests/modules/resources/application/test_leave_line.py tests/modules/resources/application/test_claim_slot_line.py tests/modules/resources/application/test_release_slot.py tests/modules/resources/application/test_show_resources.py` (or a single file / single test id from these)
  - `uv run ruff check`
  - `uv run xarch check --strict`
- Stop conditions: `xarch check --strict` lists `ResourcesController.leave` under `pass-through`; an `xarch` fix asks for a change outside the card's files; the change passes 350 lines by `git diff -M --numstat` (plans/specs not counted); an existing test fails. In each case stop and report, do not adapt.
- Hand commits on a card branch carry the `Plan-Hash` trailer that the run gives; if the run gave you one, add it to each commit message.

## Review Focus

1. `leave` with a broken machine file must still answer `LineLeft()` and read nothing — row `a broken machine file` in Task 1.
2. `leave` of a number that another process holds must not drop that process's ticket (D7) — `test_a_place_another_process_holds_by_the_same_number_is_not_left` in Task 1.
3. The controller and the governor must share one `LineService` object — `test_a_place_left_no_longer_holds_back_the_next_asker` in Task 1.
4. A busy first ask must not consume a place number — row `a busy first ask takes no place` in Task 2.
5. `leave` of a number no longer held (already left, or given up by a grant) is a no-op — row `a place left twice` in Task 1 (the grant path is covered by `LineService`'s unit tests).

---

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/resources/contract/commands.py` | modify | add `LeaveLine` after `ReleaseSlot` |
| `unlit/modules/resources/contract/results.py` | modify | add `LineLeft` after `SlotUnknown`; `LeaveLineResult` after `ReleaseSlotResult` |
| `unlit/modules/resources/contract/__init__.py` | modify | import and export the three names |
| `unlit/modules/resources/application/controller.py` | modify | `line: LineService` parameter; `leave` |
| `unlit/bootstrap/app.py` | modify (line 378) | pass `line_service` to the controller |
| `tests/modules/resources/application/test_leave_line.py` | create | the `LeaveLine` use case table and three standalone tests |
| `tests/modules/resources/application/test_claim_slot_line.py` | modify | eight rows and seven seeds added |

---

### Task 1: `LeaveLine` through the controller, wired to the governor's line

**Files:**
- Create: `tests/modules/resources/application/test_leave_line.py`
- Modify: `unlit/modules/resources/contract/commands.py` (append after `ReleaseSlot`, end of file)
- Modify: `unlit/modules/resources/contract/results.py` (after `SlotUnknown`, and the last line)
- Modify: `unlit/modules/resources/contract/__init__.py`
- Modify: `unlit/modules/resources/application/controller.py`
- Modify: `unlit/bootstrap/app.py:378`

**Interfaces:**
- Consumes: `LineService.leave(self, place: int | None) -> bool` (`unlit/modules/resources/application/services/line_service.py`, never raises; ignores numbers it does not hold); `controller(*, governed: bool = False) -> ResourcesController` from `tests/modules/resources/application/wired.py`; `fixed(agents, gates) -> str`, `write_config(text | None)`, `BROKEN` from `tests/modules/resources/application/host_files.py`; `DATA` from `tests/fakes/edges.py`.
- Produces: `LeaveLine(place: int)`, `LineLeft()`, `LeaveLineResult = LineLeft` exported from `unlit.modules.resources.contract`; `ResourcesController.__init__(self, service: MachineService, governor: GovernorService, line: LineService)`; `ResourcesController.leave(self, cmd: LeaveLine) -> LeaveLineResult`.

- [ ] **Step 1: Write the failing test file**

Create `tests/modules/resources/application/test_leave_line.py` with exactly:

```python
"""Use case: give up the place of a wait in the slot line of its class."""
import pytest

from tests.fakes.edges import DATA
from tests.modules.resources.application.host_files import BROKEN, fixed, write_config
from tests.modules.resources.application.wired import controller
from unlit.modules.resources.application.controller import ResourcesController
from unlit.modules.resources.contract import (
    NEW_PLACE,
    ClaimSlot,
    LeaveLine,
    LineLeft,
    ReleaseSlot,
    SlotGranted,
    SlotReleased,
    SlotWithheld,
)

GOVERNOR = DATA / "unlit" / "governor"
"""The governor's folder under the data folder of `wired_app()`."""

Apps = dict[str, ResourcesController]
"""The resources controllers of a test by name, each of its own app: one process each, on one machine."""


def gate(place: int | None = None) -> ClaimSlot:
    """A claim of a `gate` slot naming `place`."""
    return ClaimSlot("gate", None, place)


def a_waits() -> Apps:
    """X holds the one `gate` slot; A asked for a new place and was refused for the limit with its place 1."""
    x, a = controller(governed=True), controller(governed=True)
    assert x.claim(gate()) == SlotGranted(1)
    assert a.claim(gate(NEW_PLACE)) == SlotWithheld(1, 1, "limit", (), 1)
    return {"X": x, "A": a}


def a_asked_nothing() -> Apps:
    """A is a governed controller that asked nothing."""
    return {"A": controller(governed=True)}


def a_waited_and_left() -> Apps:
    """A waited with its place 1 behind X and gave the place up."""
    apps = a_waits()
    assert apps["A"].leave(LeaveLine(1)) == LineLeft()
    return apps


def a_off() -> Apps:
    """A is a controller of the governor off."""
    return {"A": controller(governed=False)}


def a_waits_and_x_releases() -> Apps:
    """A waits with its place 1 and X gave its slot back, so the slot is free."""
    apps = a_waits()
    assert apps["X"].release(ReleaseSlot(1)) == SlotReleased()
    return apps


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"config": fixed(2, 1), "seed": a_waits}, ("A", LeaveLine(1)), LineLeft(),
                 id="a place held is left"),
    pytest.param({"config": fixed(2, 1), "seed": a_asked_nothing}, ("A", LeaveLine(3)), LineLeft(),
                 id="a place never given"),
    pytest.param({"config": fixed(2, 1), "seed": a_waited_and_left}, ("A", LeaveLine(1)), LineLeft(),
                 id="a place left twice"),
    pytest.param({"config": None, "seed": a_off}, ("A", LeaveLine(1)), LineLeft(),
                 id="the governor off"),
    pytest.param({"config": BROKEN, "seed": a_asked_nothing}, ("A", LeaveLine(1)), LineLeft(),
                 id="a broken machine file"),
])
def test_leave_line(given, when, then):
    write_config(given["config"])
    apps = given["seed"]()
    who, cmd = when

    left = apps[who].leave(cmd)

    assert left == then


def test_a_place_left_no_longer_holds_back_the_next_asker():
    write_config(fixed(2, 1))
    apps = a_waits_and_x_releases()

    left = apps["A"].leave(LeaveLine(1))
    after = controller(governed=True).claim(gate(NEW_PLACE))

    assert left == LineLeft()
    assert after == SlotGranted(1)


def test_the_governor_off_leaves_without_a_governor_folder():
    left = controller(governed=False).leave(LeaveLine(1))

    assert left == LineLeft()
    assert not GOVERNOR.exists()


def test_a_place_another_process_holds_by_the_same_number_is_not_left():
    write_config(fixed(2, 1))
    a_waits_and_x_releases()
    b = controller(governed=True)

    left = b.leave(LeaveLine(1))
    after = b.claim(gate(NEW_PLACE))

    assert left == LineLeft()
    assert after == SlotWithheld(1, 0, "line", (), 1)
```

- [ ] **Step 2: Run it to verify it fails**

Run: `uv run pytest -q tests/modules/resources/application/test_leave_line.py`
Expected: collection ERROR, `ImportError: cannot import name 'LeaveLine' from 'unlit.modules.resources.contract'`.

- [ ] **Step 3: Add `LeaveLine` to the contract commands**

Append to the end of `unlit/modules/resources/contract/commands.py` (after the `ReleaseSlot` class, two blank lines before it):

```python


@dataclass(frozen=True)
class LeaveLine:
    """Give up `place`, the place a `SlotWithheld` of this process answered, in the line of its class."""

    place: int
```

- [ ] **Step 4: Add `LineLeft` and `LeaveLineResult` to the contract results**

In `unlit/modules/resources/contract/results.py`, replace:

```python
@dataclass(frozen=True)
class SlotUnknown:
    """The hold was not given by this process, or is already released; nothing changed."""

    hold: int


ClaimSlotResult = SlotGranted | SlotWithheld | SlotRefused

ReleaseSlotResult = SlotReleased | SlotUnknown
```

with:

```python
@dataclass(frozen=True)
class SlotUnknown:
    """The hold was not given by this process, or is already released; nothing changed."""

    hold: int


@dataclass(frozen=True)
class LineLeft:
    """The place is given up, or there was none."""


ClaimSlotResult = SlotGranted | SlotWithheld | SlotRefused

ReleaseSlotResult = SlotReleased | SlotUnknown

LeaveLineResult = LineLeft
```

- [ ] **Step 5: Export the three names**

Replace the whole of `unlit/modules/resources/contract/__init__.py` with:

```python
from unlit.modules.resources.contract.commands import NEW_PLACE, ClaimSlot, LeaveLine, ReleaseSlot, ShowResources, SlotKind
from unlit.modules.resources.contract.results import (
    ClaimSlotResult,
    LeaveLineResult,
    LimitChanged,
    LineLeft,
    ReleaseSlotResult,
    ResourcesRefused,
    ResourcesShown,
    ShowResourcesResult,
    SlotGranted,
    SlotRefused,
    SlotReleased,
    SlotUnknown,
    SlotWithheld,
)

__all__ = [
    "ShowResources",
    "ResourcesShown",
    "ResourcesRefused",
    "ShowResourcesResult",
    "SlotKind",
    "ClaimSlot",
    "NEW_PLACE",
    "ReleaseSlot",
    "LeaveLine",
    "LimitChanged",
    "SlotGranted",
    "SlotWithheld",
    "SlotRefused",
    "SlotReleased",
    "SlotUnknown",
    "LineLeft",
    "ClaimSlotResult",
    "ReleaseSlotResult",
    "LeaveLineResult",
]
```

(If `uv run ruff check` reports the import layout, run `uv run ruff check --fix unlit/modules/resources/contract/__init__.py`; the names are what matter.)

- [ ] **Step 6: Give the controller the line and `leave`**

Replace the whole of `unlit/modules/resources/application/controller.py` with:

```python
from unlit.modules.resources.application.services.governor_service import NO_SLOT, GovernorService
from unlit.modules.resources.application.services.line_service import LineService
from unlit.modules.resources.application.services.machine_service import MachineService
from unlit.modules.resources.contract import (
    ClaimSlot,
    ClaimSlotResult,
    LeaveLine,
    LeaveLineResult,
    LineLeft,
    ReleaseSlot,
    ReleaseSlotResult,
    ResourcesRefused,
    ResourcesShown,
    ShowResources,
    ShowResourcesResult,
    SlotRefused,
    SlotReleased,
)
from unlit.modules.resources.domain.errors import MachineConfigError, SlotLocksUnavailable


class ResourcesController:
    def __init__(self, service: MachineService, governor: GovernorService, line: LineService) -> None:
        self._service = service
        self._governor = governor
        self._line = line

    def show(self, cmd: ShowResources) -> ShowResourcesResult:
        try:
            return ResourcesShown(self._governor.view())
        except MachineConfigError as error:
            return ResourcesRefused("MachineConfigError", error.at(self._service.config_path))
        except SlotLocksUnavailable as error:
            return ResourcesRefused("SlotLocksUnavailable", error.text)

    def claim(self, cmd: ClaimSlot) -> ClaimSlotResult:
        try:
            return self._governor.claim(cmd)
        except MachineConfigError as error:
            return SlotRefused("MachineConfigError", error.at(self._service.config_path))

    def release(self, cmd: ReleaseSlot) -> ReleaseSlotResult:
        if cmd.hold == NO_SLOT:
            return SlotReleased()
        return self._governor.release(cmd)

    def leave(self, cmd: LeaveLine) -> LeaveLineResult:
        self._line.leave(cmd.place)
        return LineLeft()
```

- [ ] **Step 7: Wire the governor's line into the controller**

In `unlit/bootstrap/app.py`, function `_resources` (line 378), replace:

```python
    return ports, ResourcesController(machine_service, governor_service)
```

with:

```python
    return ports, ResourcesController(machine_service, governor_service, line_service)
```

`line_service` is the `LineService(ports.line)` already built a few lines above and passed to `GovernorService(..., line=line_service)`; do not build a second one. No other file builds a `ResourcesController` (checked with `grep -rn "ResourcesController(" unlit tests`).

- [ ] **Step 8: Run the new tests and the neighbours**

Run: `uv run pytest -q tests/modules/resources/application/test_leave_line.py tests/modules/resources/application/test_claim_slot_line.py tests/modules/resources/application/test_release_slot.py tests/modules/resources/application/test_show_resources.py`
Expected: all PASS (8 tests in `test_leave_line.py`). If an existing test in the other three files fails, stop and report it.

- [ ] **Step 9: Run the linters**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no violations, and `ResourcesController.leave` not listed under `pass-through` in the `weak` section. If it is listed, stop and report (stop condition). If `xarch` asks for a change outside this card's files, stop and report.

- [ ] **Step 10: Commit**

```bash
git add unlit/modules/resources/contract/commands.py unlit/modules/resources/contract/results.py \
  unlit/modules/resources/contract/__init__.py unlit/modules/resources/application/controller.py \
  unlit/bootstrap/app.py tests/modules/resources/application/test_leave_line.py
git commit -m "feat(resources): a wait that ends without a grant leaves its place in the slot line"
```

---

### Task 2: the line with different ceilings, limits, one run and a busy gate lock

These rows exercise code that cards 1.6 and 1.7 already built; they are expected to pass as soon as they are written. A row that fails is a finding about that code: stop and report it with the failing output. Do not change the expected value, the seed, or any `unlit/` file to make it pass.

**Files:**
- Modify: `tests/modules/resources/application/test_claim_slot_line.py` (new seed functions after `b_refused_for_the_line_the_limit_and_the_line`, before the `@pytest.mark.parametrize` of `test_claim_slot_in_line`; new rows at the end of that table, after the row `id="the project ceiling is named before the line"`)

**Interfaces:**
- Consumes (all already in `test_claim_slot_line.py`): `Apps`, `gate(place=None, ceiling=None) -> ClaimSlot`, `gate_lock_held_elsewhere()` (context manager), `a_waits_and_x_releases() -> Apps` (keys X, A, B), `a_and_b_wait_and_x_releases() -> Apps` (keys X, A, B); `controller`, `fixed`, `write_config`, `NEW_PLACE`, `ReleaseSlot`, `SlotGranted`, `SlotReleased`, `SlotWithheld` already imported there.
- Produces: nothing other tasks use.

Do not edit the test function, its existing rows, the other tests or the existing helpers. Only add.

- [ ] **Step 1: Add the seed functions**

Insert directly after the function `b_refused_for_the_line_the_limit_and_the_line` (and before `@pytest.mark.parametrize("given, when, then", [`):

```python
def a_capped_ahead_and_b_refused_twice() -> Apps:
    """With a limit of 2, A holds one `gate` slot and waits with its place 1, refused for its project ceiling of 1; B
    asked for a new place and once more with its place 1, refused for the line both times."""
    a = controller(governed=True)
    assert a.claim(gate()) == SlotGranted(1)
    assert a.claim(gate(NEW_PLACE, ceiling=1)) == SlotWithheld(2, 1, "project ceiling", (), 1)
    b = controller(governed=True)
    assert b.claim(gate(NEW_PLACE)) == SlotWithheld(2, 1, "line", (), 1)
    assert b.claim(gate(1)) == SlotWithheld(2, 1, "line", (), 1)
    return {"A": a, "B": b}


def one_run_waits_twice_and_releases() -> Apps:
    """With a limit of 2, X holds one `gate` slot and two of its asks wait under its project ceiling of 1, with its
    places 1 and 2; then X gave the slot back."""
    x = controller(governed=True)
    assert x.claim(gate()) == SlotGranted(1)
    assert x.claim(gate(NEW_PLACE, ceiling=1)) == SlotWithheld(2, 1, "project ceiling", (), 1)
    assert x.claim(gate(NEW_PLACE, ceiling=1)) == SlotWithheld(2, 1, "project ceiling", (), 2)
    assert x.release(ReleaseSlot(1)) == SlotReleased()
    return {"X": x}


def one_run_waits_twice_and_the_earlier_is_granted() -> Apps:
    """X's two asks waited under its project ceiling of 1 and X gave its slot back; then its place 1 took the slot."""
    apps = one_run_waits_twice_and_releases()
    assert apps["X"].claim(gate(1, ceiling=1)) == SlotGranted(2)
    return apps


def a_lower_limit_ahead_and_b_refused_twice() -> Apps:
    """A read a machine file of one `gate` slot and holds it; the machine file then says 2. A waits with its place 1,
    refused for its limit of 1; B, which read the limit of 2, asked for a new place and once more with its place 1,
    refused for the line both times."""
    a = controller(governed=True)
    assert a.claim(gate()) == SlotGranted(1)
    write_config(fixed(2, 2))
    assert a.claim(gate(NEW_PLACE)) == SlotWithheld(1, 1, "limit", (), 1)
    b = controller(governed=True)
    assert b.claim(gate(NEW_PLACE)) == SlotWithheld(2, 1, "line", (), 1)
    assert b.claim(gate(1)) == SlotWithheld(2, 1, "line", (), 1)
    return {"A": a, "B": b}


def b_refused_for_the_line_then_busy() -> Apps:
    """A and B waited behind X, X gave the slot back; B was refused for the line, then answered busy while the gate
    lock was held elsewhere."""
    apps = a_and_b_wait_and_x_releases()
    assert apps["B"].claim(gate(1)) == SlotWithheld(1, 0, "line", (), 1)
    with gate_lock_held_elsewhere():
        assert apps["B"].claim(gate(1)) == SlotWithheld(1, -1, "busy", (), 1)
    return apps


def b_refused_for_the_line_busy_and_the_line() -> Apps:
    """B was refused for the line, answered busy, and refused for the line again."""
    apps = b_refused_for_the_line_then_busy()
    assert apps["B"].claim(gate(1)) == SlotWithheld(1, 0, "line", (), 1)
    return apps


def a_waits_and_b_asks_first_while_busy() -> Apps:
    """A waits with its place 1 and the slot is free; B's first ask, for a new place, was answered busy while the gate
    lock was held elsewhere."""
    apps = a_waits_and_x_releases()
    with gate_lock_held_elsewhere():
        assert apps["B"].claim(gate(NEW_PLACE)) == SlotWithheld(1, -1, "busy", (), NEW_PLACE)
    return apps
```

- [ ] **Step 2: Add the rows**

In the table of `test_claim_slot_in_line`, after the last existing row:

```python
    pytest.param({"config": fixed(2, 1), "seed": a_waits_and_x_releases}, ("B", gate(NEW_PLACE, ceiling=0)),
                 SlotWithheld(1, 0, "project ceiling", (), 1),
                 id="the project ceiling is named before the line"),
```

and before the closing `])`, insert:

```python
    pytest.param({"config": fixed(2, 2), "seed": a_capped_ahead_and_b_refused_twice}, ("B", gate(1)), SlotGranted(1),
                 id="a first in line at its project ceiling: another run's step yields after two asks"),
    pytest.param({"config": fixed(2, 2), "seed": one_run_waits_twice_and_releases}, ("X", gate(2, ceiling=1)),
                 SlotWithheld(2, 0, "line", (), 2),
                 id="inside one run the earlier step gets the run's free slot"),
    pytest.param({"config": fixed(2, 2), "seed": one_run_waits_twice_and_the_earlier_is_granted},
                 ("X", gate(2, ceiling=1)), SlotWithheld(2, 1, "project ceiling", (), 2),
                 id="inside one run the later step reads the project ceiling once the earlier holds the slot"),
    pytest.param({"config": fixed(2, 1), "seed": a_lower_limit_ahead_and_b_refused_twice}, ("B", gate(1)),
                 SlotGranted(1),
                 id="a first in line with a lower limit: the step behind yields after two asks"),
    pytest.param({"config": fixed(2, 1), "seed": b_refused_for_the_line_then_busy}, ("B", gate(1)),
                 SlotWithheld(1, 0, "line", (), 1),
                 id="a busy gate lock keeps the place and counts nothing"),
    pytest.param({"config": fixed(2, 1), "seed": b_refused_for_the_line_busy_and_the_line}, ("B", gate(1)),
                 SlotGranted(1),
                 id="after a busy ask the line still yields after two line refusals"),
    pytest.param({"config": fixed(2, 1), "seed": a_waits_and_b_asks_first_while_busy}, ("B", gate(NEW_PLACE)),
                 SlotWithheld(1, 0, "line", (), 1),
                 id="a busy first ask takes no place"),
    pytest.param({"config": fixed(2, 1), "seed": a_waits_and_x_releases}, ("B", gate(5)),
                 SlotWithheld(1, 0, "line", (), 1),
                 id="a place this process never had is a new place"),
```

Why these values (from the spec, 5.2): in rows 1 and 4 B has one place ahead, so L4 lets it be refused `line` at most `min(2 x 1, 12) = 2` asks in a row, and its first ask (`NEW_PLACE` refused `line`) counts as the first; B's first grant is its hold 1 (holds are counted per controller). Row 2: the release leaves X holding 0 against `ceiling=1`, place 1 is ahead, so place 2 reads `line`. Row 3: place 1's grant gave its place up, place 2 is first, but X now holds 1 against `ceiling=1`. Rows 5–6: B's first refusal in `a_and_b_wait_and_x_releases` was `limit` (count 0); `line` makes 1, `busy` changes nothing, `line` makes 2, so the next ask is granted. Row 7: the busy ask took no number, so B's next refusal gives it its first number, 1. Row 8: an unknown number goes to the back (`line`) behind A.

- [ ] **Step 3: Run the line tests**

Run: `uv run pytest -q tests/modules/resources/application/test_claim_slot_line.py`
Expected: all PASS (the 11 existing rows, 8 new rows, and the existing standalone tests). A new row that fails is a finding about cards 1.6/1.7: stop and report it with the output; do not adapt it. An existing test that fails: stop and report.

- [ ] **Step 4: Run the card's whole test set and the linters**

Run: `uv run pytest -q tests/modules/resources/application/test_leave_line.py tests/modules/resources/application/test_claim_slot_line.py tests/modules/resources/application/test_release_slot.py tests/modules/resources/application/test_show_resources.py`
Expected: all PASS.

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no violations.

Run: `git diff -M --numstat dev...HEAD -- unlit tests` plus the uncommitted diff (`git diff -M --numstat -- unlit tests`)
Expected: well under 350 changed lines in total (estimate: about 25 of code, about 260 of tests). Over 350: stop and report (split point: Task 1 alone, then Task 2).

- [ ] **Step 5: Commit**

```bash
git add tests/modules/resources/application/test_claim_slot_line.py
git commit -m "test(resources): the slot line with different ceilings, limits, one run and a busy gate lock"
```

---

## Self-review (done by the planner)

- Spec 3.1 contract → Task 1 Steps 3–5. 3.2 controller → Step 6. 3.3 wiring → Step 7, proved by `test_a_place_left_no_longer_holds_back_the_next_asker`. 3.4 (1)–(5) → Task 2 rows 1, 2–3, 4, 5–7, 8. 5.1 table and standalone tests → Task 1 Step 1. 5.2 → Task 2. 5.3 → Task 1 Step 8, Task 2 Steps 3–4. Section 7 stop conditions → Global Constraints and the steps that run the checks.
- Names: `LeaveLine`, `LineLeft`, `LeaveLineResult`, `ResourcesController.leave`, `line_service` used the same in every step.
- No placeholders; every code step carries its code.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text e772f71f -->
