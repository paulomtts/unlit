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

**Goal:** `StepSlots` and `ResourcesStepSlots` name a place when they claim, answer the place given, and leave a place.

**Architecture:** A new defaulted field on the domain value `SlotAnswer`, a widened port, and an adapter that maps
`place` both ways to the resources contract and sends `LeaveLine`.

**Tech Stack:** Python 3, dataclasses, `typing.Protocol`, pytest.

**Spec:** `docs/superpowers/specs/2-1-workflow-a-claim-541b9770.md` (this file, above).

## Global Constraints

- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only.
- Do not change `slot_wait.py`, any existing test or row, or anything outside the five files of the card.
- No test sleeps or reads the wall clock; nothing added to `tests/fakes/`.
- In a step run only: `uv run pytest -q tests/modules/workflow/domain/test_slots.py tests/modules/workflow/adapters/test_resources_step_slots.py`, `uv run ruff check`, `uv run xarch check --strict`.
- No at sign before a name in any text.

## Review Focus

1. A grant after a named place must answer `place=None`, never echo the claim's place: pinned by the row
   `a grant answers no place` (claim place 7).
2. A withheld answer with `place=None` (the line gave the place up) must not fall back to the claim's place: pinned by
   the row `a reason with a line fault is passed verbatim` (claim place `NEW_PLACE`, answer `None`).
3. A claim with no place must still send a command equal to `ClaimSlot(kind, ceiling)`: pinned by the existing table.
4. `leave` must send exactly one command and return `None`, not the `LineLeft`: pinned by
   `test_a_leave_sends_one_command_and_answers_nothing`.
5. `SlotWaitService` must keep working with no change: run by the gate's full suite in the verify step.

### Task 1: the domain value

**Files:**
- Modify: `unlit/modules/workflow/domain/slots.py`
- Test: `tests/modules/workflow/domain/test_slots.py`

**Interfaces:**
- Produces: `NEW_PLACE: int = 0`; `SlotAnswer(..., place: int | None = None)`.

- [ ] **Step 1: Write the failing test** (append; change the import to
  `from unlit.modules.workflow.domain.slots import NEW_PLACE, Seat, SlotAnswer, StepCaps`)

```python
def test_an_answer_has_no_place_unless_given():
    assert SlotAnswer(hold=None, changes=(), limit=1, running=1, reason="line").place is None
    assert SlotAnswer(hold=None, changes=(), limit=1, running=1, reason="line", place=4).place == 4
    assert NEW_PLACE == 0
```

- [ ] **Step 2: Run it, expect an ImportError for `NEW_PLACE`.**
- [ ] **Step 3: Implement** in `slots.py`, after the imports:

```python
NEW_PLACE = 0
"""The place a claim names when it has none yet and wants one if it is refused."""
```

and in `SlotAnswer`, after `reason: str`, add `place: int | None = None`, with this sentence appended to the class
docstring: "`place` is the place in the line to name at the next ask, `None` for a grant and for a claim that holds
no place."

- [ ] **Step 4: Run the two test files; expect all to pass.**

### Task 2: the port and the adapter

**Files:**
- Modify: `unlit/modules/workflow/application/ports/step_slots.py`
- Modify: `unlit/modules/workflow/adapters/resources_step_slots.py`
- Test: `tests/modules/workflow/adapters/test_resources_step_slots.py`

**Interfaces:**
- Consumes: `NEW_PLACE`, `SlotAnswer.place` (Task 1); `LeaveLine`, `LeaveLineResult`, `LineLeft`, `NEW_PLACE` from
  `unlit.modules.resources.contract`.
- Produces: `StepSlots.claim(kind: str, ceiling: int | None, place: int | None = None) -> SlotAnswer`,
  `StepSlots.leave(place: int) -> None`, the same on `ResourcesStepSlots`.

- [ ] **Step 1: Write the failing tests.** Add `LeaveLine`, `LineLeft`, `NEW_PLACE` to the contract import. Add to
  `StubResources` (docstring: "The resources controller's four calls: ..."):

```python
    def leave(self, cmd: LeaveLine) -> object:
        self.received.append(cmd)
        return self.answer
```

Append:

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
    pytest.param(SlotWithheld(limit=1, running=1, reason=FAULT), NEW_PLACE,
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

- [ ] **Step 2: Run the adapter test file; expect the new tests to fail (TypeError on the third argument,
  AttributeError on `leave`).**
- [ ] **Step 3: Implement the port.** In `step_slots.py`:

```python
class StepSlots(Protocol):
    """Where a step claims a governor slot before it starts and gives it back when it ends, gives up its place in the
    line of a slot class, and learns the machine's niceness for verification commands."""

    def claim(self, kind: str, ceiling: int | None, place: int | None = None) -> SlotAnswer:
        """Ask for one slot of the class `kind` (`"agent"` or `"gate"`); `ceiling` is the most slots of that class this
        process may hold, `None` for no ceiling. `place` is the claim's place in the line of its class: `None` for
        none, `NEW_PLACE` for a first ask that wants a place if it is refused, or the `place` of an earlier answer;
        the answer's `place` is the one to name at the next ask. Never waits for a slot: a withheld claim answers at
        once with `granted` `False`. Raises `SlotsRefused` when the claim cannot be decided, and `ValueError` for any
        other `kind`."""
        ...

    def leave(self, place: int) -> None:
        """Give up `place` in the line; nothing happens and nothing is raised for a place that is unknown or already
        left."""
        ...
```

(`release` and `gate_nice` unchanged.)

- [ ] **Step 4: Implement the adapter.** In `resources_step_slots.py` import `LeaveLine` and `LeaveLineResult`; add
  `def leave(self, cmd: LeaveLine) -> LeaveLineResult: ...` to `_Resources`; then:

```python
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

- [ ] **Step 5: Run the two test files, `uv run ruff check`, `uv run xarch check --strict`; expect all green.**
