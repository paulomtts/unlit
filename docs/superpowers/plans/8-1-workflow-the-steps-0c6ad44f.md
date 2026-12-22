STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# 8.1 workflow: the steps' port to the governor — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The workflow module gets the values (`Seat`, `SlotAnswer`, `StepCaps`), the two errors
(`SlotWaitInterrupted`, `SlotsRefused`), the port `StepSlots` through which a step claims and releases a governor
slot, and the adapter `ResourcesStepSlots` that serves the port with the `resources` module's `ClaimSlot` /
`ReleaseSlot` contract. Nothing calls the port yet (8.2 is the first caller).

**Architecture:** Three frozen dataclasses in `workflow/domain/slots.py`; two error classes appended to
`workflow/domain/errors.py`; a `Protocol` in `workflow/application/ports/step_slots.py` in the style of
`ports/sleeper.py`; an adapter in `workflow/adapters/resources_step_slots.py` that declares a private `_Resources`
Protocol (as `_Board` is in `adapters/board_module_board.py`), sends exactly one command per call and maps each
contract result to a `SlotAnswer`, a `SlotsRefused`, or `None`. No wiring in `bootstrap/`.

**Tech Stack:** Python 3.13, frozen dataclasses, `typing.Protocol` ports, pytest (unit tier), `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/8-1-workflow-the-steps-0c6ad44f.md` (prepended in full below, then the plan).

---

## The spec

### 8.1 workflow: the steps' port to the governor — design

Card `0c6ad44f-9597-4fc5-9b78-c55f4731e928`, story M08 (`e2295d35`). Parent design:
`docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` (branch `docs/m08-recut-spec`), cited below
as "design §N, line L". Parent plan: `docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`, Task 8.1
(plan lines 807-832).

#### 0. Step limit (read first)

In EVERY step of this card (plan, implement, review) never run the whole suite (no `uv run pytest -q -n 4`) and never
a whole folder such as `tests/` or `tests/modules`: a step has a 30-minute limit and the whole suite with the run's
temp folder on disk does not fit in it. Run only the test files this spec names (section 6), plus
`uv run ruff check` and `uv run xarch check --strict`. The run's own verify step runs the full gate after review.
The reviewer does not run the suite either.

The plan written from this spec must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

Implement and review obey that line even where a methodology text says to run the project's whole suite.

#### 1. What it delivers

The workflow module gets the vocabulary and the single port through which a step (an agent launch, a suite) will
claim and release a governor slot, plus the adapter that serves that port with the `resources` module's contract
(`ClaimSlot`, `ReleaseSlot`, built in 7.2). Nothing calls the port yet: the first caller is `SlotWaitService` (8.2).

Inherited placement (design §9.5 "the steps' side", lines 474-476): the port is
`workflow/application/ports/step_slots.py`, the adapter `workflow/adapters/resources_step_slots.py`. The value types
live in `workflow/domain/slots.py` and the two errors in `workflow/domain/errors.py` (plan Task 8.1, lines 810-814).
`uv run xarch where` accepts every path: domain and adapter are unit-tier, as are both named tests.

#### 2. Observable behavior

##### 2.1 Values (`unlit/modules/workflow/domain/slots.py`)

All three are frozen (immutable, hashable when their fields are; equal by value). Exact signatures from plan Task 8.1,
lines 819-822.

- `Seat(story_id: str | None, card_id: str | None, phase: str | None, attempt: int | None = None)` — where a step
  sits in a run: the place at which 8.2 records a wait and the `governor_limit` events (design §9.3, line 426: "on
  the run of the step that met it"). `attempt` defaults to `None`.
- `SlotAnswer(hold: int | None, limit: int, running: int, reason: str, changes: tuple[Mapping[str, object], ...])`
  — the step's view of one claim. Property `granted: bool` is `True` exactly when `hold is not None`. A hold of `0`
  is granted (the governor answered "start, no slot taken"; `SlotGranted` docstring,
  `unlit/modules/resources/contract/results.py:32-33`).
- `StepCaps(agents_max: int | None = None, gates_max: int | None = None, gate_nice: int | None = None)` — a
  project's ceilings and nice for its steps; every field defaults to `None` (no ceiling set). Only the type is
  delivered here; reading it from a profile is 8.7/8.8.

##### 2.2 Errors (`unlit/modules/workflow/domain/errors.py`)

- `SlotWaitInterrupted(LimitWaitInterrupted)`: constructed with `phase: str`; carries `.phase`; is an instance of
  `LimitWaitInterrupted` (so every existing handler of a usage-limit stop — `adapters/workflow_compiler.py:187,214`,
  `application/services/agent_runner.py:170,225` — parks the walk for it unchanged, as design §9.2, lines 416-418,
  requires: "A pause or a cancel ends the wait as it ends a usage-limit wait"). Its message names the phase and says
  the slot wait was interrupted by a stop: `phase '<phase>': the slot wait was interrupted by a stop`. Raised by
  nothing in this card (8.2 raises it).
- `SlotsRefused(EngineError)`: constructed with the refusal's reason as `EngineError`'s `reason`, with no phase,
  function or parameter. So `str(error) == error.reason == <the refusal's message>`. A caller that has the phase may
  pass `phase=` (inherited from `EngineError`) and gets the usual `phase '<p>': ` prefix.

Each docstring states the contract only.

##### 2.3 Port (`unlit/modules/workflow/application/ports/step_slots.py`)

`StepSlots`, a `Protocol` in the style of `ports/sleeper.py` (plan lines 823-824):

- `claim(kind: str, ceiling: int | None) -> SlotAnswer` — ask for one slot of the class `kind` (`"agent"` or
  `"gate"`, design §8.1), with `ceiling` the most slots of that class this process may hold, `None` for no ceiling.
  Never blocks waiting for a slot: a withheld claim returns at once with `granted == False`. Raises `SlotsRefused`
  when the claim cannot be decided.
- `release(hold: int) -> None` — give back the slot of a granted answer's `hold`. Returns nothing and raises nothing
  for a hold that is unknown or already released.

##### 2.4 Adapter (`unlit/modules/workflow/adapters/resources_step_slots.py`)

`ResourcesStepSlots(resources)` implements `StepSlots`. `resources` is anything with
`claim(ClaimSlot) -> ClaimSlotResult` and `release(ReleaseSlot) -> ReleaseSlotResult` (the shape of
`ResourcesController`, `unlit/modules/resources/application/controller.py:31,37`), declared as a private Protocol in
the file the way `_Board` is in `adapters/board_module_board.py`. It imports only `unlit.modules.resources.contract`
and its own module's port and domain.

`claim(kind, ceiling)` sends exactly one `ClaimSlot(kind=kind, ceiling=ceiling)` and maps the answer:

| Controller answers | `claim` returns / raises |
|---|---|
| `SlotGranted(hold=h, changes=c)` | `SlotAnswer(hold=h, limit=0, running=0, reason="", changes=payloads(c))`; `granted` is `True`, also for `h == 0` |
| `SlotWithheld(limit=l, running=r, reason=s, changes=c)` | `SlotAnswer(hold=None, limit=l, running=r, reason=s, changes=payloads(c))`, numbers and reason verbatim, including `running == -1` |
| `SlotRefused(kind=k, message=m)` | raises `SlotsRefused(m)`; `str(error) == m` |

`SlotGranted` carries no limit, running count or reason, so a granted answer fills them with `0`, `0`, `""`;
callers must not read them from a granted answer (8.2 reads them only while withheld).

`payloads(c)` is a tuple, in the controller's order, of one mapping per `LimitChanged`, exactly the `governor_limit`
payload of design §9.3, lines 426-433:
`{"class": change.kind, "old": change.old, "new": change.new, "reason": change.reason, "inputs": change.inputs}` — five
keys, no others; `old` stays `None` for a first limit (`reason == "start"`, design §9.3, line 435). No changes give
`()`.

A refusal already names the machine file and the key: the controller builds `SlotRefused.message` as
`"<path>: <key>: <message>"` (`controller.py:35`, `resources/domain/errors.py:12-16`). The adapter passes it through
unchanged, so the step fails "naming the file and the key, not run ungoverned" (plan Review Focus 2, lines 47-48).

`kind` other than `"agent"` or `"gate"`: `claim` raises `ValueError` naming the kind and sends nothing to the
controller (the contract's `SlotKind` is the `Literal["agent", "gate"]`, `resources/contract/commands.py:4`; the
port takes `str`, so the adapter narrows it).

`release(hold)` sends exactly one `ReleaseSlot(hold=hold)`, for any hold including `0` (the controller answers
`SlotReleased` for `0`, `controller.py:38-39`), and returns `None` whatever the answer — `SlotReleased` or
`SlotUnknown` alike.

##### 2.5 Wiring

None required. With the port and the adapter in place and nothing else referring to them, `uv run xarch check
--strict` reports no violations (checked while writing this spec with stub files: the adapter's import of the port
satisfies the dead-code guard, and no port integration test is demanded). If at implement time the guard does flag
either file, the only allowed fix is: add a field `step_slots: StepSlots` to `WorkflowPorts`
(`unlit/bootstrap/ports.py:140-155`) built as `ResourcesStepSlots(resources)` in `_workflow`
(`unlit/bootstrap/app.py:635`), which means building `_resources(...)` before `_workflow(...)` in `app.py:266-273`
(it depends only on `settings`, `files`, `runstore`, `clock`). Nothing more.

#### 3. Constraints inherited

From the card and plan Global Constraints (plan lines 20-42):

- At most about 300 changed lines of code and tests; the card is green on its own.
- Before creating a file: `uv run xarch where <path>`. No new module.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- Tests run real code and fake only the edges. No new `Fake*` class; a local stub of the resources controller inside
  the test file is a test double of a contract, allowed by the card. Do not edit `architecture/unlit/unlit.yaml`,
  the guards or `tests/architecture/`.
- Never edit `tests/scenario/`. No workflow digest changes. `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile` or `tmp_path` (none are needed here).
- No test is renamed or removed, so no row of `docs/project/engine-test-map/` changes.
- No test asserts on the wall clock.
- Commit message: `feat(workflow): a port through which a step claims a slot`, with the branch's trailers
  (`Plan-Hash` is added by the workflow's commit step for the docs; the implement commit carries
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`).

#### 4. Error paths, summarized

| Condition | Behavior |
|---|---|
| Controller refuses (`SlotRefused`, e.g. a broken machine file) | `SlotsRefused` raised, message is the controller's verbatim |
| `kind` not `agent`/`gate` | `ValueError` naming the kind; controller not called |
| Withheld with `running == -1` (could not count) | returned as is, `granted == False` |
| Release of an unknown or already-released hold | returns `None`, no exception |
| Release of hold `0` | passed on to the controller, returns `None` |

#### 5. Out of scope

- Waiting, polling, the `waiting …` detail, recording `governor_limit` notices, raising `SlotWaitInterrupted`: 8.2
  (`SlotWaitService`).
- Any step holding a slot: 8.3 (agent launch), 8.5 (heavy step), 8.6 (verifications outside a walk).
- Reading `StepCaps` from the profile and carrying them on a walk: 8.7, 8.8.
- `gate_nice` applied to a command: 9.2.
- Any change to the `resources` module or its contract.

#### 6. Tests

All are unit tier: they exercise pure values and an adapter over an in-file stub of a contract, with no I/O, clock,
process or sleep (that is what `xarch where` names for both new files). Run only these:

```
uv run pytest -q tests/modules/workflow/adapters/test_resources_step_slots.py tests/modules/workflow/domain/test_slots.py tests/modules/workflow/domain/test_errors.py
```

Expected first failure: `ModuleNotFoundError: ...resources_step_slots` (and `...domain.slots`).

##### 6.1 `tests/modules/workflow/adapters/test_resources_step_slots.py` (unit)

A local stub controller records every command it receives and answers a preset result. A table
(`pytest.mark.parametrize` with ids) over the claim cases from the card, plus the release case:

- `a grant` — stub answers `SlotGranted(hold=3)`; `claim("agent", 2)` returns `SlotAnswer(3, 0, 0, "", ())`,
  `granted` is `True`; the stub received exactly `[ClaimSlot("agent", 2)]`.
- `a withheld claim keeps its numbers and reason` — stub answers `SlotWithheld(limit=2, running=2, reason="memory
  pressure")`; `claim("gate", None)` returns hold `None`, limit 2, running 2, reason `"memory pressure"`,
  `granted` is `False`; the stub received `[ClaimSlot("gate", None)]`.
- `the changes become payloads` — stub answers `SlotWithheld` (or `SlotGranted`) with two `LimitChanged`, the first
  `("gate", None, 1, "start", {...})`, the second `("gate", 1, 2, "calm", {...})`; `answer.changes` equals the two
  five-key dicts in that order, `"class"` carrying the kind and `"old"` `None` for the first.
- `a refusal is raised with the file and the key` — stub answers
  `SlotRefused("MachineConfigError", "/cfg/machine.toml: resources.gates_max: must be an integer")`; `claim` raises
  `SlotsRefused` whose `str()` is that message exactly, and is an `EngineError`.
- `a release is passed on` — `release(3)` returns `None` and the stub received exactly `[ReleaseSlot(3)]`; repeated
  with the stub answering `SlotUnknown(3)`: still `None`, no exception.

Plus, outside the table:

- a grant of hold `0` is granted (`answer.granted is True`, `answer.hold == 0`);
- a kind other than `agent`/`gate` raises `ValueError` and the stub received nothing.

##### 6.2 `tests/modules/workflow/domain/test_slots.py` (unit)

- `granted` is `True` for hold `3` and for hold `0`, `False` for `None`;
- `Seat("s", "c", "implement")` has `attempt is None`;
- `StepCaps()` has all three fields `None`;
- the three values are frozen (assigning a field raises `dataclasses.FrozenInstanceError`, or pydantic's error if the
  implementer uses a frozen pydantic model — the test asserts on whichever the plan fixes).

##### 6.3 `tests/modules/workflow/domain/test_errors.py` (unit, existing file, cases added)

- `SlotWaitInterrupted("implement")` is a `LimitWaitInterrupted`, has `.phase == "implement"`, and its message is
  `phase 'implement': the slot wait was interrupted by a stop`;
- `SlotsRefused("x: y: z")` is an `EngineError` with `.reason == "x: y: z"`, `.phase is None` and `str()` `"x: y: z"`.

#### 7. For the planner

One task is enough (about 150-200 lines in all): values and errors, port, adapter, tests, in the five-step shape of
plan "How every task runs" (plan lines 88-98). Review focus candidates, none exercised by the parent plan's 8.1 tests
and each pinned by a test above: a hold of `0` read as not granted; a withheld `running == -1`; a refusal message
re-worded or prefixed; changes reordered or carrying the field name `kind` instead of `class`; an unknown hold on
release raising.

---

# The plan

## Global Constraints

- STEP LIMIT: never run `uv run pytest -q -n 4`, `tests/` or any whole folder in implement or review; run only the
  three test files named below, plus `uv run ruff check` and `uv run xarch check --strict`.
- At most about 300 changed lines of code and tests; the card is green on its own.
- Before creating a file: `uv run xarch where <path>`. No new module.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay). Docstrings state the contract only.
- Tests run real code and fake only the edges. No new `Fake*` class; the local stub of the resources controller inside
  the adapter's test file is allowed. Do not edit `architecture/unlit/unlit.yaml`, the guards or `tests/architecture/`.
- Never edit `tests/scenario/` or `tests/recordings/`. No workflow digest changes. `SCHEMA_VERSION` stays 1.
- No test is renamed or removed (no row of `docs/project/engine-test-map/` changes). No test asserts on the wall clock.
- No change to the `resources` module or its contract. No wiring in `bootstrap/` unless `xarch check --strict` demands
  it (see Task 1, Step 9).
- Commit message: `feat(workflow): a port through which a step claims a slot`, ending with
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Where the code wins over the spec (say so in the commit body)

The spec's positional signatures for `Seat` and `SlotAnswer` (spec 2.1) cannot pass `uv run xarch check --strict`.
Its guard `no-twins` (`architecture/unlit/unlit.yaml`: `min_fields: 3, min_renamed: 3, min_subset: 3`) reports, when
the two are written in the spec's field order (checked while writing this plan, on a throwaway copy of the branch):

- `SlotWithheld` (`resources/contract/results.py:40`) "declares 4 of the 5 fields of SlotAnswer ... in the same order
  (limit, running, reason, changes)";
- `RecordPhase`, `RecordAttempt` and `RecordNotice` (`runstore/contract/commands.py:97,241,252`) each as a copy, a
  renamed copy or a superset of `Seat` (story_id, card_id, phase[, attempt]).

The guard's exemption for a type an adapter translates (`translated`) is not set in the profile, and the profile is the
maintainer's; this card must not loosen it. So the plan keeps every field name, type, default, the `granted` property
and every attribute a caller reads, and changes only how the two are constructed:

- `Seat` and `SlotAnswer` are `@dataclass(frozen=True, kw_only=True)`: callers construct them by keyword only, so the
  declared order is no part of their contract.
- `Seat` declares its fields innermost first: `attempt: int | None = None`, `phase`, `card_id`, `story_id`.
- `SlotAnswer` declares first what every answer has, then what only a withheld one means: `hold`, `changes`, `limit`,
  `running`, `reason`.
- `StepCaps` is not flagged and stays exactly as the spec writes it.

With these, `uv run xarch check --strict` prints `OK: no violations` (checked the same way). The spec's tests that
construct a `Seat` or a `SlotAnswer` positionally are written here with keywords; their assertions are unchanged.
Commit body line: `Seat and SlotAnswer are keyword-only, in an order no-twins accepts (the spec wrote them positional).`

## Review Focus

- A grant of hold `0` ("start, no slot taken") must read as granted; a check written `if answer.hold:` would wrongly
  read it as withheld. Pinned by `test_a_grant_of_hold_zero_is_granted` and the `granted` table in `test_slots.py`.
- A withheld answer whose `running == -1` (the governor could not count) must come back verbatim, not clamped or read
  as an error. Pinned by the `withheld and uncounted` row of the claim table.
- A refusal message must reach the caller unchanged (it already names the machine file and the key); a re-worded or
  prefixed message hides where to fix it. Pinned by `test_a_refusal_is_raised_with_the_file_and_the_key`.
- Limit changes must keep the controller's order and use the key `"class"` (not `"kind"`), exactly five keys, `old`
  `None` for a first limit. Pinned by the `the changes become payloads` row (equality on whole dicts).
- Releasing a hold the governor does not know (or `0`) must return `None` and raise nothing, or a step's cleanup
  would mask its own result. Pinned by the release table (`released`, `unknown`, `hold zero`).

---

### Task 1: The values, the errors, the port and the adapter

**Files:**
- Create: `unlit/modules/workflow/domain/slots.py`
- Modify: `unlit/modules/workflow/domain/errors.py` (insert two classes after `EngineError`, which ends at the line
  `super().__init__(f"{prefix}: {reason}" if prefix else reason)`, before `class AnswerMissing`)
- Create: `unlit/modules/workflow/application/ports/step_slots.py`
- Create: `unlit/modules/workflow/adapters/resources_step_slots.py`
- Test (create): `tests/modules/workflow/domain/test_slots.py`
- Test (modify): `tests/modules/workflow/domain/test_errors.py` (import list at the top; two tests after
  `test_an_engine_error_keeps_its_reason_and_coordinates`)
- Test (create): `tests/modules/workflow/adapters/test_resources_step_slots.py`

**Interfaces:**
- Consumes (from `unlit.modules.resources.contract`, unchanged): `ClaimSlot(kind: SlotKind, ceiling: int | None = None)`,
  `ReleaseSlot(hold: int)`, `SlotKind = Literal["agent", "gate"]`, `LimitChanged(kind: str, old: int | None, new: int,
  reason: str, inputs: dict[str, object])`, `SlotGranted(hold: int, changes: tuple[LimitChanged, ...] = ())`,
  `SlotWithheld(limit: int, running: int, reason: str, changes: tuple[LimitChanged, ...] = ())`,
  `SlotRefused(kind: str, message: str)`, `SlotReleased()`, `SlotUnknown(hold: int)`,
  `ClaimSlotResult = SlotGranted | SlotWithheld | SlotRefused`, `ReleaseSlotResult = SlotReleased | SlotUnknown`.
- Consumes (from `unlit.modules.workflow.domain.errors`, unchanged): `LimitWaitInterrupted(phase: str)`,
  `EngineError(reason: str, *, phase=None, function=None, parameter=None)`.
- Produces (what 8.2 and later cards rely on):
  - `unlit.modules.workflow.domain.slots.Seat(*, attempt: int | None = None, phase: str | None, card_id: str | None,
    story_id: str | None)` — frozen, keyword-only dataclass (construct as
    `Seat(story_id=..., card_id=..., phase=..., attempt=...)`).
  - `unlit.modules.workflow.domain.slots.SlotAnswer(*, hold: int | None, changes: tuple[Mapping[str, object], ...],
    limit: int, running: int, reason: str)` — frozen, keyword-only dataclass; property `granted: bool`
    (`hold is not None`).
  - `unlit.modules.workflow.domain.slots.StepCaps(agents_max: int | None = None, gates_max: int | None = None,
    gate_nice: int | None = None)` — frozen dataclass.
  - `unlit.modules.workflow.domain.errors.SlotWaitInterrupted(phase: str)` — subclass of `LimitWaitInterrupted`.
  - `unlit.modules.workflow.domain.errors.SlotsRefused(reason: str, *, phase=None, function=None, parameter=None)` —
    subclass of `EngineError`, no constructor of its own.
  - `unlit.modules.workflow.application.ports.step_slots.StepSlots` — `Protocol` with
    `claim(self, kind: str, ceiling: int | None) -> SlotAnswer` and `release(self, hold: int) -> None`.
  - `unlit.modules.workflow.adapters.resources_step_slots.ResourcesStepSlots(resources)` — implements `StepSlots`;
    `resources` has `claim(ClaimSlot) -> ClaimSlotResult` and `release(ReleaseSlot) -> ReleaseSlotResult`.

- [ ] **Step 1: Confirm the placements**

Run:

```bash
uv run xarch where unlit/modules/workflow/domain/slots.py
uv run xarch where unlit/modules/workflow/application/ports/step_slots.py
uv run xarch where unlit/modules/workflow/adapters/resources_step_slots.py
```

Expected: `domain/ in module 'workflow'` (tested by unit tier `tests/modules/workflow/domain/test_slots.py`),
`application/ports/ in module 'workflow'`, and `adapters/ in module 'workflow'` (tested by unit tier
`tests/modules/workflow/adapters/test_resources_step_slots.py`). The port's line names an integration test
`tests/modules/workflow/application/ports/test_step_slots.py`; do NOT create it (spec 2.5: no port test is demanded
by the check; a Protocol has no behavior to test).

- [ ] **Step 2: Write the failing value tests**

Create `tests/modules/workflow/domain/test_slots.py`:

```python
from dataclasses import FrozenInstanceError

import pytest

from unlit.modules.workflow.domain.slots import Seat, SlotAnswer, StepCaps


@pytest.mark.parametrize("hold, granted", [
    pytest.param(3, True, id="a hold is granted"),
    pytest.param(0, True, id="a hold of zero is granted"),
    pytest.param(None, False, id="no hold is withheld"),
])
def test_an_answer_is_granted_exactly_when_it_has_a_hold(hold, granted):
    assert SlotAnswer(hold=hold, limit=2, running=2, reason="memory pressure", changes=()).granted is granted


def test_a_seat_has_no_attempt_unless_given():
    assert Seat(story_id="s", card_id="c", phase="implement").attempt is None
    assert Seat(story_id="s", card_id="c", phase="implement", attempt=2).attempt == 2
    assert Seat(story_id=None, card_id=None, phase=None) == Seat(story_id=None, card_id=None, phase=None)


@pytest.mark.parametrize("build", [
    pytest.param(lambda: Seat("s", "c", "implement"), id="a seat"),
    pytest.param(lambda: SlotAnswer(3, (), 0, 0, ""), id="an answer"),
])
def test_a_seat_and_an_answer_are_built_by_keyword_only(build):
    with pytest.raises(TypeError):
        build()


def test_step_caps_set_no_ceiling_by_default():
    caps = StepCaps()

    assert (caps.agents_max, caps.gates_max, caps.gate_nice) == (None, None, None)


@pytest.mark.parametrize("value, field", [
    pytest.param(Seat(story_id="s", card_id="c", phase="implement"), "phase", id="a seat"),
    pytest.param(SlotAnswer(hold=3, changes=(), limit=0, running=0, reason=""), "hold", id="an answer"),
    pytest.param(StepCaps(), "agents_max", id="step caps"),
])
def test_the_values_are_frozen(value, field):
    with pytest.raises(FrozenInstanceError):
        setattr(value, field, 1)
```

- [ ] **Step 3: Write the failing error tests**

In `tests/modules/workflow/domain/test_errors.py`, extend the import list from `unlit.modules.workflow.domain.errors`
so it reads (alphabetical, as now):

```python
from unlit.modules.workflow.domain.errors import (
    AgentPhaseFailed,
    BoardError,
    BoardLockError,
    CheckError,
    CheckpointMismatch,
    EngineError,
    Escalated,
    GitError,
    JournalBusy,
    LaunchFailed,
    LimitWaitInterrupted,
    MergeInProgressError,
    Parked,
    PartlyIgnoredDocumentsError,
    RecordedRunUnreadable,
    RepositoryLockTimeoutError,
    RoleBundleError,
    SlotsRefused,
    SlotWaitInterrupted,
    UntaggedDocumentsError,
    VerifyError,
    WorkflowDeclarationError,
    WorkflowError,
)
```

(If `ruff check` orders `SlotWaitInterrupted` before `SlotsRefused`, take ruff's order: run `uv run ruff check --fix
tests/modules/workflow/domain/test_errors.py`.)

Then, right after `test_an_engine_error_keeps_its_reason_and_coordinates`, add:

```python
def test_an_interrupted_slot_wait_is_an_interrupted_limit_wait_that_names_its_phase():
    error = SlotWaitInterrupted("implement")

    assert error.phase == "implement"
    assert str(error) == "phase 'implement': the slot wait was interrupted by a stop"
    assert isinstance(error, LimitWaitInterrupted)


@pytest.mark.parametrize("coordinates, message", [
    pytest.param({}, "x: y: z", id="the refusal alone"),
    pytest.param({"phase": "implement"}, "phase 'implement': x: y: z", id="with the phase"),
])
def test_refused_slots_are_an_engine_error_whose_text_is_the_refusal(coordinates, message):
    error = SlotsRefused("x: y: z", **coordinates)

    assert isinstance(error, EngineError)
    assert error.reason == "x: y: z"
    assert error.phase == coordinates.get("phase")
    assert str(error) == message
```

- [ ] **Step 4: Write the failing adapter tests**

Create `tests/modules/workflow/adapters/test_resources_step_slots.py`:

```python
from dataclasses import dataclass, field

import pytest

from unlit.modules.resources.contract import (
    ClaimSlot,
    LimitChanged,
    ReleaseSlot,
    SlotGranted,
    SlotRefused,
    SlotReleased,
    SlotUnknown,
    SlotWithheld,
)
from unlit.modules.workflow.adapters.resources_step_slots import ResourcesStepSlots
from unlit.modules.workflow.domain.errors import EngineError, SlotsRefused
from unlit.modules.workflow.domain.slots import SlotAnswer

FIRST = LimitChanged("gate", None, 1, "start", {"memory_available": 0.5})
SECOND = LimitChanged("gate", 1, 2, "calm", {"memory_available": 0.7, "load": 0.2})
REFUSAL = "/cfg/machine.toml: resources.gates_max: must be an integer"


@dataclass
class StubResources:
    """The resources controller's two calls: each records the command it is given and answers `answer`."""

    answer: object
    received: list[object] = field(default_factory=list)

    def claim(self, cmd: ClaimSlot) -> object:
        self.received.append(cmd)
        return self.answer

    def release(self, cmd: ReleaseSlot) -> object:
        self.received.append(cmd)
        return self.answer


FIRST_PAYLOAD = {"class": "gate", "old": None, "new": 1, "reason": "start", "inputs": {"memory_available": 0.5}}
SECOND_PAYLOAD = {"class": "gate", "old": 1, "new": 2, "reason": "calm", "inputs": {"memory_available": 0.7, "load": 0.2}}


def granted(hold: int, *changes: dict[str, object]) -> SlotAnswer:
    """The answer a grant of `hold` maps to: no limit, no running count, no reason."""
    return SlotAnswer(hold=hold, changes=changes, limit=0, running=0, reason="")


def withheld(limit: int, running: int, reason: str, *changes: dict[str, object]) -> SlotAnswer:
    """The answer a withheld claim maps to: no hold, its numbers and reason as given."""
    return SlotAnswer(hold=None, changes=changes, limit=limit, running=running, reason=reason)


@pytest.mark.parametrize("answer, kind, ceiling, expected", [
    pytest.param(SlotGranted(hold=3), "agent", 2, granted(3), id="a grant"),
    pytest.param(SlotWithheld(limit=2, running=2, reason="memory pressure"), "gate", None,
                 withheld(2, 2, "memory pressure"), id="a withheld claim keeps its numbers and reason"),
    pytest.param(SlotWithheld(limit=1, running=-1, reason="the slots could not be counted"), "gate", 4,
                 withheld(1, -1, "the slots could not be counted"), id="withheld and uncounted"),
    pytest.param(SlotWithheld(limit=2, running=2, reason="memory pressure", changes=(FIRST, SECOND)), "gate", None,
                 withheld(2, 2, "memory pressure", FIRST_PAYLOAD, SECOND_PAYLOAD), id="the changes become payloads"),
    pytest.param(SlotGranted(hold=5, changes=(FIRST,)), "gate", 1, granted(5, FIRST_PAYLOAD),
                 id="a grant carries its changes too"),
])
def test_a_claim_sends_one_command_and_maps_the_answer(answer, kind, ceiling, expected):
    resources = StubResources(answer)

    result = ResourcesStepSlots(resources).claim(kind, ceiling)

    assert result == expected
    assert result.granted is (expected.hold is not None)
    assert resources.received == [ClaimSlot(kind, ceiling)]


def test_a_grant_of_hold_zero_is_granted():
    answer = ResourcesStepSlots(StubResources(SlotGranted(hold=0))).claim("agent", None)

    assert (answer.granted, answer.hold) == (True, 0)


def test_a_refusal_is_raised_with_the_file_and_the_key():
    resources = StubResources(SlotRefused("MachineConfigError", REFUSAL))

    with pytest.raises(SlotsRefused) as raised:
        ResourcesStepSlots(resources).claim("gate", 2)

    assert str(raised.value) == REFUSAL
    assert raised.value.reason == REFUSAL
    assert isinstance(raised.value, EngineError)
    assert resources.received == [ClaimSlot("gate", 2)]


def test_a_kind_that_is_no_slot_class_is_refused_before_the_controller_is_asked():
    resources = StubResources(SlotGranted(hold=3))

    with pytest.raises(ValueError, match="'heavy'"):
        ResourcesStepSlots(resources).claim("heavy", 1)

    assert resources.received == []


@pytest.mark.parametrize("answer, hold", [
    pytest.param(SlotReleased(), 3, id="released"),
    pytest.param(SlotUnknown(3), 3, id="unknown"),
    pytest.param(SlotReleased(), 0, id="hold zero"),
])
def test_a_release_is_passed_on_and_answers_nothing(answer, hold):
    resources = StubResources(answer)

    assert ResourcesStepSlots(resources).release(hold) is None
    assert resources.received == [ReleaseSlot(hold)]
```

- [ ] **Step 5: Run the tests to verify they fail**

Run:

```bash
uv run pytest -q tests/modules/workflow/adapters/test_resources_step_slots.py tests/modules/workflow/domain/test_slots.py tests/modules/workflow/domain/test_errors.py
```

Expected: collection errors — `ModuleNotFoundError: No module named 'unlit.modules.workflow.adapters.resources_step_slots'`,
`ModuleNotFoundError: No module named 'unlit.modules.workflow.domain.slots'`, and
`ImportError: cannot import name 'SlotsRefused'` for `test_errors.py`.

- [ ] **Step 6: Write the values and the errors**

Create `unlit/modules/workflow/domain/slots.py`:

```python
from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True, kw_only=True)
class Seat:
    """Where a step sits in a run: its `attempt`, `None` unless given, and its phase, card and story, each `None` when
    it has none. Built by keyword only; equal by value and immutable."""

    attempt: int | None = None
    phase: str | None
    card_id: str | None
    story_id: str | None


@dataclass(frozen=True, kw_only=True)
class SlotAnswer:
    """A step's view of one claim for a slot. Built by keyword only; equal by value and immutable.

    `hold` is what a granted claim gives back on release, `0` meaning granted with no slot taken, and `None` when the
    claim was withheld. `limit`, `running` (`-1` when the slots could not be counted) and `reason` say why a claim was
    withheld; a granted answer holds `0`, `0` and `""` there, which mean nothing. `changes` are the limit changes the
    claim saw, oldest first, each a mapping of `class`, `old` (`None` for a first limit), `new`, `reason` and `inputs`.
    """

    hold: int | None
    changes: tuple[Mapping[str, object], ...]
    limit: int
    running: int
    reason: str

    @property
    def granted(self) -> bool:
        """`True` exactly when the claim has a hold, a hold of `0` included: the step may start."""
        return self.hold is not None


@dataclass(frozen=True)
class StepCaps:
    """A project's ceilings and nice for its steps: the most agent steps and gate steps it may run at once, and the
    nice of a gate command; each is `None` when not set. Equal by value and immutable."""

    agents_max: int | None = None
    gates_max: int | None = None
    gate_nice: int | None = None
```

In `unlit/modules/workflow/domain/errors.py`, insert between the end of `class EngineError` and `class AnswerMissing`:

```python
class SlotWaitInterrupted(LimitWaitInterrupted):
    """A stop was requested while a step waited for a governor slot: the phase `phase` is neither failed nor done. The
    text is `phase '<phase>': the slot wait was interrupted by a stop`."""

    def __init__(self, phase: str) -> None:
        self.phase = phase
        RuntimeError.__init__(self, f"phase {phase!r}: the slot wait was interrupted by a stop")


class SlotsRefused(EngineError):
    """The governor could not decide a step's claim for a slot, so the step must fail rather than run ungoverned.
    `reason` is the governor's message, which names the machine file and the key at fault; `phase`, `function`,
    `parameter` and the text are an `EngineError`'s, so with no coordinate the text is exactly `reason`."""
```

(`RuntimeError.__init__` is called directly so the base's usage-limit wording is not used; `isinstance(error,
LimitWaitInterrupted)` still holds, which is the point: every existing handler of a usage-limit stop parks the walk
for it unchanged.)

- [ ] **Step 7: Write the port and the adapter**

Create `unlit/modules/workflow/application/ports/step_slots.py`:

```python
from typing import Protocol

from unlit.modules.workflow.domain.slots import SlotAnswer


class StepSlots(Protocol):
    """Where a step claims a governor slot before it starts and gives it back when it ends."""

    def claim(self, kind: str, ceiling: int | None) -> SlotAnswer:
        """Ask for one slot of the class `kind` (`"agent"` or `"gate"`); `ceiling` is the most slots of that class this
        process may hold, `None` for no ceiling. Never waits for a slot: a withheld claim answers at once with
        `granted` `False`. Raises `SlotsRefused` when the claim cannot be decided, and `ValueError` for any other
        `kind`."""
        ...

    def release(self, hold: int) -> None:
        """Give back the slot of a granted answer's `hold`; nothing happens and nothing is raised for a hold that is
        `0`, unknown or already released."""
        ...
```

Create `unlit/modules/workflow/adapters/resources_step_slots.py`:

```python
from collections.abc import Mapping
from typing import Protocol

from unlit.modules.resources.contract import (
    ClaimSlot,
    ClaimSlotResult,
    LimitChanged,
    ReleaseSlot,
    ReleaseSlotResult,
    SlotGranted,
    SlotKind,
    SlotRefused,
    SlotWithheld,
)
from unlit.modules.workflow.application.ports.step_slots import StepSlots
from unlit.modules.workflow.domain.errors import SlotsRefused
from unlit.modules.workflow.domain.slots import SlotAnswer

_KINDS: dict[str, SlotKind] = {"agent": "agent", "gate": "gate"}


class _Resources(Protocol):
    def claim(self, cmd: ClaimSlot) -> ClaimSlotResult: ...

    def release(self, cmd: ReleaseSlot) -> ReleaseSlotResult: ...


def _payloads(changes: tuple[LimitChanged, ...]) -> tuple[Mapping[str, object], ...]:
    return tuple(
        {"class": change.kind, "old": change.old, "new": change.new, "reason": change.reason, "inputs": change.inputs}
        for change in changes
    )


class ResourcesStepSlots(StepSlots):
    """Claims and releases slots through the resources module's controller, one command per call."""

    def __init__(self, resources: _Resources) -> None:
        self._resources = resources

    def claim(self, kind: str, ceiling: int | None) -> SlotAnswer:
        """Send one `ClaimSlot(kind, ceiling)`: a grant answers its hold with limit `0`, running `0` and reason `""`, a
        withheld claim answers no hold with its limit, running count and reason verbatim, both with their limit changes
        as payloads in order; a refusal raises `SlotsRefused` with its message verbatim. A `kind` other than `"agent"`
        or `"gate"` raises `ValueError` naming it, and nothing is sent."""
        slot_kind = _KINDS.get(kind)
        if slot_kind is None:
            raise ValueError(f"no slot class {kind!r}: a step claims an 'agent' or a 'gate' slot")
        match self._resources.claim(ClaimSlot(kind=slot_kind, ceiling=ceiling)):
            case SlotGranted(hold=hold, changes=changes):
                return SlotAnswer(hold=hold, limit=0, running=0, reason="", changes=_payloads(changes))
            case SlotWithheld(limit=limit, running=running, reason=reason, changes=changes):
                return SlotAnswer(hold=None, limit=limit, running=running, reason=reason, changes=_payloads(changes))
            case SlotRefused(message=message):
                raise SlotsRefused(message)

    def release(self, hold: int) -> None:
        """Send one `ReleaseSlot(hold)`, whatever the hold, and answer nothing whether it was released or unknown."""
        self._resources.release(ReleaseSlot(hold=hold))
```

The `match` covers all three members of `ClaimSlotResult`; `ruff check` accepts it as written.

- [ ] **Step 8: Run the tests to verify they pass**

Run:

```bash
uv run pytest -q tests/modules/workflow/adapters/test_resources_step_slots.py tests/modules/workflow/domain/test_slots.py tests/modules/workflow/domain/test_errors.py
```

Expected: all pass (`test_errors.py`'s existing tests included), no errors.

- [ ] **Step 9: Run ruff and xarch**

Run:

```bash
uv run ruff check
uv run xarch check --strict
```

Expected: `ruff check` prints `All checks passed!` and `xarch check --strict` prints `OK: no violations`. If it
reports `no-twins` for `Seat` or `SlotAnswer`, the field order or `kw_only=True` of Step 6 was not copied exactly: fix
the declaration to match Step 6, never the guard. If `xarch check --strict` flags `step_slots.py` or `resources_step_slots.py` (dead code or no
test reaching it), the only allowed fix (spec 2.5) is the wiring:

1. In `unlit/bootstrap/ports.py`, add to `WorkflowPorts` (the dataclass at lines 140-155) the field
   `step_slots: StepSlots`, importing `from unlit.modules.workflow.application.ports.step_slots import StepSlots`.
2. In `unlit/bootstrap/app.py`, move the `_resources(...)` call above the `_workflow(...)` call (lines 266-273; it
   depends only on `settings`, `files`, `runstore`, `clock`), pass its controller to `_workflow`, and in `_workflow`
   (line 635) build `step_slots=ResourcesStepSlots(resources)`, importing
   `from unlit.modules.workflow.adapters.resources_step_slots import ResourcesStepSlots`.

Read both files before editing them, change nothing else, and re-run Step 8 and Step 9. Never loosen a guard or the
profile to get green.

- [ ] **Step 10: Commit**

```bash
git add unlit/modules/workflow/domain/slots.py unlit/modules/workflow/domain/errors.py \
  unlit/modules/workflow/application/ports/step_slots.py unlit/modules/workflow/adapters/resources_step_slots.py \
  tests/modules/workflow/domain/test_slots.py tests/modules/workflow/domain/test_errors.py \
  tests/modules/workflow/adapters/test_resources_step_slots.py
git commit -m "$(cat <<'EOF'
feat(workflow): a port through which a step claims a slot

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
)"
```

(Add `unlit/bootstrap/ports.py` and `unlit/bootstrap/app.py` only if Step 9 required the wiring.)

---

## Self-review against the spec

- 2.1 values: `Seat`, `SlotAnswer` (+ `granted`), `StepCaps` — Step 6; tested in `test_slots.py` (granted for `3`,
  `0`, `None`; `attempt` default; caps default; frozen via `dataclasses.FrozenInstanceError`, the plan fixes
  dataclasses). Deviation: `Seat` and `SlotAnswer` are keyword-only in a non-spec field order, forced by the
  `no-twins` guard; names, types, defaults and `granted` unchanged ("Where the code wins over the spec").
- 2.2 errors: `SlotWaitInterrupted` (subclass, `.phase`, exact text) and `SlotsRefused` (`reason`, `phase is None`,
  `str() == reason`, optional `phase=` prefix) — Step 6; tested in Step 3.
- 2.3 port: `StepSlots.claim` / `release` — Step 7; a Protocol, exercised through the adapter.
- 2.4 adapter: one `ClaimSlot` per claim; grant → `(h, 0, 0, "", payloads)` also for `h == 0`; withheld verbatim incl.
  `running == -1`; refusal → `SlotsRefused(m)` with `str() == m`; five-key payloads in order with `"class"`, `old`
  `None` for `start`, `()` for none; unknown kind → `ValueError` naming it, nothing sent; release → one `ReleaseSlot`
  for any hold incl. `0`, `None` for `SlotReleased` and `SlotUnknown` — Step 7; each pinned by a row or test in Step 4.
- 2.5 wiring: none, with the one allowed fallback spelled out in Step 9.
- 3 constraints: in Global Constraints; about 285 changed lines (measured on a throwaway copy).
- 4 error paths: every row has a test (refusal, bad kind, `running == -1`, unknown hold, hold `0`).
- 5 out of scope: nothing waits, polls, records notices or raises `SlotWaitInterrupted`.
- 6 tests: the three files and the command from 6 are Steps 2-5 and 8.
- Placeholder scan: none. Names consistent: `Seat`, `SlotAnswer`, `StepCaps`, `SlotWaitInterrupted`, `SlotsRefused`,
  `StepSlots`, `ResourcesStepSlots`, `_Resources`, `_payloads`, `_KINDS` used identically in every step.
<!-- task-pipeline: validated -->
