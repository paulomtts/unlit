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
