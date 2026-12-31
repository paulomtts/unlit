# 2.1 workflow: a claim carries a place (plan card 10)

Card `541b9770`. Parent design: `docs/superpowers/specs/2026-12-29-slot-line-design.md` on the branch
`docs/slot-line-spec` (read with `git show docs/slot-line-spec:<path>`). Line numbers below are of that file.

## Goal

The step's slot port (`StepSlots`) and its adapter (`ResourcesStepSlots`) can name a place in the line when they
claim, hand back the place the governor answered, and give a place up. Nothing calls the new abilities yet:
`SlotWaitService` keeps claiming without a place and never leaves (that is card 2.2).

## Inherited constraints

- **L7** (design line 33): one place per wait, given up on every way the wait ends. This card only provides the
  means to give a place up (`leave`); using it is card 2.2.
- **L11** (design line 37): nothing in `runs.db` changes shape; no new command, option, event kind or exit code. The
  reason `line` and the suffix `; line fault: <error>` are new visible text, carried verbatim.
- **D6** (design line 84): a place is given up by the wait with `LeaveLine` when the wait ends other than by a grant.
- **D7** (design lines 90-96): `ClaimSlot.place` is `None` (no place, decided as today), `NEW_PLACE` (`0`: give me a
  place when you refuse me) or the place a `SlotWithheld` answered. A place is never used twice, so leaving a place
  twice or leaving an unknown place harms nothing.
- **Section 4.6** (design lines 303-336): the contract. `ClaimSlot(kind, ceiling=None, place=None)`,
  `SlotWithheld.place: int | None = None`, `LeaveLine(place)`, `LineLeft`, `LeaveLineResult = LineLeft`,
  `ResourcesController.leave(cmd: LeaveLine) -> LeaveLineResult`. All exist in `unlit.modules.resources.contract`
  today (`commands.py`, `results.py`).
- **Section 4.7** (design lines 338-361): `workflow/domain/slots.py` gets `NEW_PLACE = 0` and
  `SlotAnswer.place: int | None = None` (the place to name at the next ask; `None` for a grant);
  `StepSlots.claim(kind, ceiling, place: int | None = None) -> SlotAnswer` and `StepSlots.leave(place: int) -> None`;
  `ResourcesStepSlots` passes the place through both ways and sends one `LeaveLine`.

Where the card and the design differ, the card is right. They do not differ here.

## Observable behavior

### `unlit/modules/workflow/domain/slots.py`

1. A module constant `NEW_PLACE = 0` with a docstring that states its contract: the place an ask names when it has
   none yet and wants one if it is refused. The workflow domain imports no other module's contract, so it holds its
   own constant; its value equals `unlit.modules.resources.contract.NEW_PLACE`.
2. `SlotAnswer` gains `place: int | None = None` as its last field. It stays frozen, keyword-only and equal by value.
   An answer built without `place` has `place is None`; one built with `place=4` has `place == 4`. Every existing
   construction (all keyword, no `place`) keeps working and keeps its equality.
3. The `SlotAnswer` docstring gains one sentence: `place` is the place to name at the next ask, `None` for a grant
   (and for a withheld claim that holds no place).

### `unlit/modules/workflow/application/ports/step_slots.py`

4. `StepSlots.claim(self, kind: str, ceiling: int | None, place: int | None = None) -> SlotAnswer`. Its docstring
   states the meaning of `place` (`None`: no place, the claim is decided without the line; `NEW_PLACE`: a first ask
   that wants a place if refused; otherwise the place an earlier answer gave) and that the answer's `place` is the
   one to name next. The other claim promises (never waits, `SlotsRefused`, `ValueError`) are unchanged.
5. New `StepSlots.leave(self, place: int) -> None`: give the place up; nothing happens and nothing is raised for a
   place that is unknown or already left.
6. The class docstring mentions that a step also gives up its place in the line.

### `unlit/modules/workflow/adapters/resources_step_slots.py`

7. The private `_Resources` protocol gains `def leave(self, cmd: LeaveLine) -> LeaveLineResult: ...`. The real
   `ResourcesController` already satisfies it, so `bootstrap/` wiring is unchanged.
8. `ResourcesStepSlots.claim(kind, ceiling, place=None)` sends exactly one
   `ClaimSlot(kind=slot_kind, ceiling=ceiling, place=place)`.
   - A claim with no place sends a command equal to `ClaimSlot(kind, ceiling)`; existing behavior and tests hold.
   - `SlotWithheld(..., place=p)` maps to `SlotAnswer(hold=None, ..., place=p)`, with `reason` verbatim, including
     the reason `line` and any `; line fault: <error>` suffix.
   - `SlotGranted` maps to an answer with `place is None`, whatever place the claim named.
   - `SlotRefused` still raises `SlotsRefused(message)`; an unknown `kind` still raises `ValueError` before any
     command is sent.
9. New `ResourcesStepSlots.leave(place)`: sends exactly one `LeaveLine(place=place)` whatever the place, and returns
   `None` (it does not inspect the `LineLeft` answer). It raises nothing of its own.
10. Docstrings of `claim` and `leave` state the above contract only.

### Must not change

- `unlit/modules/workflow/application/services/slot_wait.py` (its call `self._slots.claim(kind, ceiling)` keeps
  working through the default).
- Every existing test and every existing row in `tests/modules/workflow/domain/test_slots.py` and
  `tests/modules/workflow/adapters/test_resources_step_slots.py`.
- Anything in `unlit/modules/resources/`, `bootstrap/`, `tests/fakes/`, `architecture/`, `tests/architecture/`,
  `ruff.toml`, `pyproject.toml`, `uv.lock`.

## Error paths

- Leaving a place that is unknown or already left: the adapter sends the `LeaveLine` and returns `None`; the
  controller answers `LineLeft()` either way (D7). No exception.
- A withheld claim whose line has a fault: the reason, e.g. `"limit; line fault: [Errno 28] No space left on device"`,
  reaches `SlotAnswer.reason` unchanged.
- A withheld claim whose line gave the place up (`SlotWithheld.place is None`): the answer's `place` is `None`.
- Refusal and bad `kind` paths: unchanged from today.

## Tests

All tests are unit tier: they run the real domain value and the real adapter. The only stand-in is `StubResources`,
which stands for the resources module's controller, the far side of the module boundary that the adapter
translates to; it is the existing stub of the adapter test, not a fake of the line or of `StepSlots`. Nothing is
added to `tests/fakes/`. No sleeps, no wall clock, no file system.

`tests/modules/workflow/domain/test_slots.py` (unit, a pure value):

- `test_an_answer_has_no_place_unless_given`: `SlotAnswer(hold=None, changes=(), limit=1, running=1, reason="line")`
  has `place is None`; with `place=4` it has `place == 4`; `NEW_PLACE == 0`.

`tests/modules/workflow/adapters/test_resources_step_slots.py` (unit, the adapter against a stub controller):

- `StubResources` gains `def leave(self, cmd: LeaveLine) -> object`, recording the command and answering `answer`,
  in the style of its other three methods. Its docstring says four calls.
- `test_a_claim_names_its_place_and_maps_the_place_answered`, a Given / When / Then table, columns
  `answer, place, expected`; each row asserts `result == expected` and `received == [ClaimSlot("gate", 1, place)]`:
  - `a first ask names the new place`: `SlotWithheld(1, 1, "busy", place=NEW_PLACE)`, place `NEW_PLACE`, expected
    withheld answer with `place=NEW_PLACE`.
  - `a later ask names its place`: `SlotWithheld(1, 1, "line", place=7)`, place `7`, expected `place=7`.
  - `a withheld claim answers its place`: `SlotWithheld(1, 1, "line", place=3)`, place `NEW_PLACE`, expected
    `place=3`.
  - `a grant answers no place`: `SlotGranted(hold=4)`, place `7`, expected `granted(4)` (place `None`).
  - `a reason with a line fault is passed verbatim`: `SlotWithheld(1, 1, "limit; line fault: [Errno 28] No space
    left on device", place=None)`, place `NEW_PLACE`, expected that reason unchanged and `place=None`.
- `test_a_leave_sends_one_command_and_answers_nothing`: `StubResources(LineLeft())`; `leave(3)` returns `None`;
  `received == [LeaveLine(place=3)]`.

## Out of scope

- The step's wait using the place: `SlotWaitService._claim` naming `NEW_PLACE`, carrying the answered place and
  leaving it in a `finally` (design 4.7, lines 344-358) is card 2.2 (plan card 11).
- Everything in `resources` (the line itself, `LeaveLine` handling): story S1, cards 1.1 to 1.10, already done.
- Wiring (design 4.8) and real-process tests (card 3.1, plan card 13).

## Stop conditions

- A guard asks for a fake of `StepSlots`: stop and say so (it is no edge).
- The change would pass 350 lines by `git diff -M --numstat` (expected about 100): stop and say where it splits.
- An existing test fails: stop and report it; do not adapt the test.

---


# 2.1 a claim carries a place Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `StepSlots` and `ResourcesStepSlots` can name a place in the line when they claim, answer the place the
governor gave, and give a place up; nothing calls the new abilities yet.

**Architecture:** The workflow domain value `SlotAnswer` gains a defaulted `place` field and the domain gets its own
`NEW_PLACE = 0`. The port `StepSlots` widens `claim` with a defaulted `place` and gains `leave`. The adapter
`ResourcesStepSlots` passes `place` into `ClaimSlot`, maps `SlotWithheld.place` back (a grant answers no place), and
sends one `LeaveLine` per `leave`.

**Tech Stack:** Python 3.12+, frozen keyword-only dataclasses, `typing.Protocol`, `match`, pytest parametrize tables.

**Spec:** `docs/superpowers/specs/2-1-workflow-a-claim-541b9770.md` (prepended above).

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` excepted); guard `no-comments`.
- Docstrings state the contract only: no history, no implementation, no comparison with `am`.
- Must not change: `unlit/modules/workflow/application/services/slot_wait.py`; any existing test or row in
  `tests/modules/workflow/domain/test_slots.py` and `tests/modules/workflow/adapters/test_resources_step_slots.py`;
  anything in `unlit/modules/resources/`, `unlit/bootstrap/`, `tests/fakes/`, `architecture/`, `tests/architecture/`,
  `ruff.toml`, `pyproject.toml`, `uv.lock`.
- L11: nothing in `runs.db` changes shape; no new command, option, event kind or exit code. The reason `line` and the
  suffix `; line fault: <error>` are carried verbatim.
- The workflow domain imports no other module's contract: `NEW_PLACE` in `workflow/domain/slots.py` is its own
  constant, value `0`.
- No sleeps, no wall clock, no file system in the tests; nothing added to `tests/fakes/`; never a fake of `StepSlots`.
- Stop if the change passes 350 lines by `git diff -M --numstat` (expected about 100), or if an existing test fails
  (report it; never adapt it).
- In a step, run only the two test files named below, `uv run ruff check` and `uv run xarch check --strict`; the
  verify step runs the full gate (`uv run pytest -q -n 4`).

## Review Focus

1. A grant after a claim that named a place must answer `place is None`, never echo the claim's place: pinned in
   Task 2 by the row `a grant answers no place` (claim place `7`).
2. A withheld answer whose line gave the place up (`SlotWithheld.place is None`) must answer `place is None`, not
   fall back to the claim's place, and keep a `; line fault: ...` reason verbatim: pinned in Task 2 by the row
   `a reason with a line fault is passed verbatim` (claim place `NEW_PLACE`).
3. A withheld answer with a place different from the claim's must answer the governor's place, not the claim's: pinned
   in Task 2 by the row `a withheld claim answers its place` (claim `NEW_PLACE`, answer `3`).
4. A claim with no place must still send a command equal to `ClaimSlot(kind, ceiling)`, so `SlotWaitService`'s
   two-argument call keeps its behavior: pinned by the existing table
   `test_a_claim_sends_one_command_and_maps_the_answer` (unchanged) and by the full suite in the verify step.
5. `leave` must send exactly one command and return `None`, not the `LineLeft`: pinned in Task 2 by
   `test_a_leave_sends_one_command_and_answers_nothing`.

---

### Task 1: the domain value carries a place

**Files:**
- Modify: `unlit/modules/workflow/domain/slots.py` (add `NEW_PLACE` after the imports; `SlotAnswer` lines 16-36)
- Test: `tests/modules/workflow/domain/test_slots.py`

**Interfaces:**
- Consumes: nothing new.
- Produces: `unlit.modules.workflow.domain.slots.NEW_PLACE: int` (value `0`);
  `SlotAnswer(*, hold: int | None, changes: tuple[Mapping[str, object], ...], limit: int, running: int, reason: str,
  place: int | None = None)`.

- [ ] **Step 1: Write the failing test**

In `tests/modules/workflow/domain/test_slots.py`, change the import line

```python
from unlit.modules.workflow.domain.slots import Seat, SlotAnswer, StepCaps
```

to

```python
from unlit.modules.workflow.domain.slots import NEW_PLACE, Seat, SlotAnswer, StepCaps
```

and insert this test right after `test_an_answer_is_granted_exactly_when_it_has_a_hold` (leave every other test as it
is):

```python
def test_an_answer_has_no_place_unless_given():
    assert SlotAnswer(hold=None, changes=(), limit=1, running=1, reason="line").place is None
    assert SlotAnswer(hold=None, changes=(), limit=1, running=1, reason="line", place=4).place == 4
    assert NEW_PLACE == 0
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `uv run pytest -q tests/modules/workflow/domain/test_slots.py`
Expected: collection ERROR, `ImportError: cannot import name 'NEW_PLACE' from 'unlit.modules.workflow.domain.slots'`.

- [ ] **Step 3: Write the minimal implementation**

In `unlit/modules/workflow/domain/slots.py`, after the two import lines and before `class Seat`, insert:

```python
NEW_PLACE = 0
"""The place an ask names when it has none yet and wants one if it is refused."""
```

(keep two blank lines before `@dataclass(frozen=True, kw_only=True)` of `Seat`). Then replace the whole `SlotAnswer`
class with:

```python
@dataclass(frozen=True, kw_only=True)
class SlotAnswer:
    """A step's view of one claim for a slot. Built by keyword only; equal by value and immutable.

    `hold` is what a granted claim gives back on release, `0` meaning granted with no slot taken, and `None` when the
    claim was withheld. `limit`, `running` (`-1` when the slots could not be counted) and `reason` say why a claim was
    withheld; a granted answer holds `0`, `0` and `""` there, which mean nothing. `changes` are the limit changes the
    claim saw, oldest first, each a mapping of `class`, `old` (`None` for a first limit), `new`, `reason` and `inputs`.
    `place` is the place in the line to name at the next ask, `None` for a grant and for a withheld claim that holds
    no place.
    """

    hold: int | None
    changes: tuple[Mapping[str, object], ...]
    limit: int
    running: int
    reason: str
    place: int | None = None

    @property
    def granted(self) -> bool:
        """`True` exactly when the claim has a hold, a hold of `0` included: the step may start."""
        return self.hold is not None
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/workflow/domain/test_slots.py tests/modules/workflow/adapters/test_resources_step_slots.py`
Expected: all PASS (the existing keyword-only and frozen rows still pass; the adapter tests are untouched and green).

Run: `uv run ruff check` and `uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/workflow/domain/slots.py tests/modules/workflow/domain/test_slots.py
git commit -m "feat(workflow): a slot answer carries the place to name next"
```

---

### Task 2: the port and the adapter name, answer and leave a place

**Files:**
- Modify: `unlit/modules/workflow/application/ports/step_slots.py` (class docstring and `claim`, lines 6-15; add `leave`)
- Modify: `unlit/modules/workflow/adapters/resources_step_slots.py` (imports lines 4-17, `_Resources` lines 25-30,
  `claim` lines 48-61; add `leave`)
- Test: `tests/modules/workflow/adapters/test_resources_step_slots.py`

**Interfaces:**
- Consumes: `SlotAnswer(..., place=...)` from Task 1; from `unlit.modules.resources.contract` (all exported today):
  `NEW_PLACE` (`0`), `ClaimSlot(kind, ceiling=None, place=None)`, `SlotWithheld(limit, running, reason, changes=(),
  place=None)`, `LeaveLine(place: int)`, `LineLeft()`, `LeaveLineResult` (`= LineLeft`).
- Produces: `StepSlots.claim(self, kind: str, ceiling: int | None, place: int | None = None) -> SlotAnswer`;
  `StepSlots.leave(self, place: int) -> None`; the same two on `ResourcesStepSlots`. Card 2.2 calls them from
  `SlotWaitService`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/workflow/adapters/test_resources_step_slots.py`, replace the contract import block with:

```python
from unlit.modules.resources.contract import (
    NEW_PLACE,
    ClaimSlot,
    LeaveLine,
    LimitChanged,
    LineLeft,
    ReleaseSlot,
    ResourcesRefused,
    ResourcesShown,
    ShowResources,
    SlotGranted,
    SlotRefused,
    SlotReleased,
    SlotUnknown,
    SlotWithheld,
)
```

Replace the `StubResources` class with (docstring now says four calls; the three existing methods unchanged):

```python
@dataclass
class StubResources:
    """The resources controller's four calls: each records the command it is given and answers `answer`."""

    answer: object
    received: list[object] = field(default_factory=list)

    def claim(self, cmd: ClaimSlot) -> object:
        self.received.append(cmd)
        return self.answer

    def release(self, cmd: ReleaseSlot) -> object:
        self.received.append(cmd)
        return self.answer

    def show(self, cmd: ShowResources) -> object:
        self.received.append(cmd)
        return self.answer

    def leave(self, cmd: LeaveLine) -> object:
        self.received.append(cmd)
        return self.answer
```

Insert after `test_a_kind_that_is_no_slot_class_is_refused_before_the_controller_is_asked` (no existing test or row
changes):

```python
FAULT = "limit; line fault: [Errno 28] No space left on device"


@pytest.mark.parametrize("answer, place, expected", [
    pytest.param(SlotWithheld(limit=1, running=1, reason="busy", place=NEW_PLACE), NEW_PLACE,
                 SlotAnswer(hold=None, changes=(), limit=1, running=1, reason="busy", place=NEW_PLACE),
                 id="a first ask names the new place"),
    pytest.param(SlotWithheld(limit=1, running=1, reason="line", place=7), 7,
                 SlotAnswer(hold=None, changes=(), limit=1, running=1, reason="line", place=7),
                 id="a later ask names its place"),
    pytest.param(SlotWithheld(limit=1, running=1, reason="line", place=3), NEW_PLACE,
                 SlotAnswer(hold=None, changes=(), limit=1, running=1, reason="line", place=3),
                 id="a withheld claim answers its place"),
    pytest.param(SlotGranted(hold=4), 7, granted(4), id="a grant answers no place"),
    pytest.param(SlotWithheld(limit=1, running=1, reason=FAULT, place=None), NEW_PLACE,
                 SlotAnswer(hold=None, changes=(), limit=1, running=1, reason=FAULT, place=None),
                 id="a reason with a line fault is passed verbatim"),
])
def test_a_claim_names_its_place_and_maps_the_place_answered(answer, place, expected):
    resources = StubResources(answer)

    result = ResourcesStepSlots(resources).claim("gate", 1, place)

    assert result == expected
    assert resources.received == [ClaimSlot("gate", 1, place)]


def test_a_leave_sends_one_command_and_answers_nothing():
    resources = StubResources(LineLeft())

    assert ResourcesStepSlots(resources).leave(3) is None
    assert resources.received == [LeaveLine(place=3)]
```

Note: `granted(4)` builds `SlotAnswer` without `place`, so its `place` is `None`; the row fails if the adapter echoes
the claim's `7`.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/workflow/adapters/test_resources_step_slots.py`
Expected: the five `test_a_claim_names_its_place_and_maps_the_place_answered` rows FAIL with
`TypeError: ResourcesStepSlots.claim() takes 3 positional arguments but 4 were given`;
`test_a_leave_sends_one_command_and_answers_nothing` FAILS with
`AttributeError: 'ResourcesStepSlots' object has no attribute 'leave'`. Every existing test PASSES.

- [ ] **Step 3: Widen the port**

Replace the whole of `unlit/modules/workflow/application/ports/step_slots.py` with:

```python
from typing import Protocol

from unlit.modules.workflow.domain.slots import SlotAnswer


class StepSlots(Protocol):
    """Where a step claims a governor slot before it starts and gives it back when it ends, gives up its place in the
    line of a slot class, and learns the machine's niceness for verification commands."""

    def claim(self, kind: str, ceiling: int | None, place: int | None = None) -> SlotAnswer:
        """Ask for one slot of the class `kind` (`"agent"` or `"gate"`); `ceiling` is the most slots of that class this
        process may hold, `None` for no ceiling. `place` is the claim's place in the line of its class: `None` for no
        place (the claim is decided without the line), `NEW_PLACE` for a first ask that wants a place if it is refused,
        or the `place` an earlier answer gave; the answer's `place` is the one to name at the next ask. Never waits for
        a slot: a withheld claim answers at once with `granted` `False`. Raises `SlotsRefused` when the claim cannot be
        decided, and `ValueError` for any other `kind`."""
        ...

    def leave(self, place: int) -> None:
        """Give up `place` in the line; nothing happens and nothing is raised for a place that is unknown or already
        left."""
        ...

    def release(self, hold: int) -> None:
        """Give back the slot of a granted answer's `hold`; nothing happens and nothing is raised for a hold that is
        `0`, unknown or already released."""
        ...

    def gate_nice(self) -> int | None:
        """The niceness the machine sets for verification commands, `None` when it sets none or cannot say (the
        governor off, a machine file that cannot be read). Never raises for either."""
        ...
```

- [ ] **Step 4: Pass the place through the adapter**

In `unlit/modules/workflow/adapters/resources_step_slots.py`, replace the contract import block with:

```python
from unlit.modules.resources.contract import (
    ClaimSlot,
    ClaimSlotResult,
    LeaveLine,
    LeaveLineResult,
    LimitChanged,
    ReleaseSlot,
    ReleaseSlotResult,
    ResourcesShown,
    ShowResources,
    ShowResourcesResult,
    SlotGranted,
    SlotKind,
    SlotRefused,
    SlotWithheld,
)
```

Replace `_Resources` with:

```python
class _Resources(Protocol):
    def claim(self, cmd: ClaimSlot) -> ClaimSlotResult: ...

    def release(self, cmd: ReleaseSlot) -> ReleaseSlotResult: ...

    def show(self, cmd: ShowResources) -> ShowResourcesResult: ...

    def leave(self, cmd: LeaveLine) -> LeaveLineResult: ...
```

Replace the `ResourcesStepSlots` class docstring and its `claim` method with the following, and add `leave` right
after `claim` (`__init__`, `release` and `gate_nice` stay as they are):

```python
class ResourcesStepSlots(StepSlots):
    """Claims and releases slots, gives up places in the line, and reads the machine's niceness for verification
    commands, through the resources module's controller, one command per call."""

    def __init__(self, resources: _Resources) -> None:
        self._resources = resources

    def claim(self, kind: str, ceiling: int | None, place: int | None = None) -> SlotAnswer:
        """Send one `ClaimSlot(kind, ceiling, place)`: a grant answers its hold with limit `0`, running `0`, reason
        `""` and no place; a withheld claim answers no hold with its limit, running count, reason and place verbatim;
        both with their limit changes as payloads in order. A refusal raises `SlotsRefused` with its message verbatim.
        A `kind` other than `"agent"` or `"gate"` raises `ValueError` naming it, and nothing is sent."""
        slot_kind = _KINDS.get(kind)
        if slot_kind is None:
            raise ValueError(f"no slot class {kind!r}: a step claims an 'agent' or a 'gate' slot")
        match self._resources.claim(ClaimSlot(kind=slot_kind, ceiling=ceiling, place=place)):
            case SlotGranted(hold=hold, changes=changes):
                return SlotAnswer(hold=hold, limit=0, running=0, reason="", changes=_payloads(changes))
            case SlotWithheld(limit=limit, running=running, reason=reason, changes=changes, place=answered):
                return SlotAnswer(
                    hold=None, limit=limit, running=running, reason=reason, changes=_payloads(changes), place=answered
                )
            case SlotRefused(message=message):
                raise SlotsRefused(message)

    def leave(self, place: int) -> None:
        """Send one `LeaveLine(place)`, whatever the place, and answer nothing whether it was given up or unknown."""
        self._resources.leave(LeaveLine(place=place))
```

(The real `ResourcesController.leave(cmd: LeaveLine) -> LeaveLineResult` in
`unlit/modules/resources/application/controller.py` already satisfies `_Resources`; `unlit/bootstrap/` is unchanged.)

- [ ] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/workflow/domain/test_slots.py tests/modules/workflow/adapters/test_resources_step_slots.py`
Expected: all PASS, the existing rows included.

Run: `uv run ruff check` and `uv run xarch check --strict`
Expected: both clean. If `xarch` asks for a fake of `StepSlots`, stop and report it (spec stop condition).

Run: `git diff -M --numstat HEAD~1`
Expected: well under 350 lines across the card (about 100).

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/application/ports/step_slots.py unlit/modules/workflow/adapters/resources_step_slots.py tests/modules/workflow/adapters/test_resources_step_slots.py
git commit -m "feat(workflow): a step's slot claim names a place and a step can leave the line"
```
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 7883406b -->
