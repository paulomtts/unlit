# 8.1 workflow: the steps' port to the governor — design

Card `0c6ad44f-9597-4fc5-9b78-c55f4731e928`, story M08 (`e2295d35`). Parent design:
`docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` (branch `docs/m08-recut-spec`), cited below
as "design §N, line L". Parent plan: `docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`, Task 8.1
(plan lines 807-832).

## 0. Step limit (read first)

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

## 1. What it delivers

The workflow module gets the vocabulary and the single port through which a step (an agent launch, a suite) will
claim and release a governor slot, plus the adapter that serves that port with the `resources` module's contract
(`ClaimSlot`, `ReleaseSlot`, built in 7.2). Nothing calls the port yet: the first caller is `SlotWaitService` (8.2).

Inherited placement (design §9.5 "the steps' side", lines 474-476): the port is
`workflow/application/ports/step_slots.py`, the adapter `workflow/adapters/resources_step_slots.py`. The value types
live in `workflow/domain/slots.py` and the two errors in `workflow/domain/errors.py` (plan Task 8.1, lines 810-814).
`uv run xarch where` accepts every path: domain and adapter are unit-tier, as are both named tests.

## 2. Observable behavior

### 2.1 Values (`unlit/modules/workflow/domain/slots.py`)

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

### 2.2 Errors (`unlit/modules/workflow/domain/errors.py`)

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

### 2.3 Port (`unlit/modules/workflow/application/ports/step_slots.py`)

`StepSlots`, a `Protocol` in the style of `ports/sleeper.py` (plan lines 823-824):

- `claim(kind: str, ceiling: int | None) -> SlotAnswer` — ask for one slot of the class `kind` (`"agent"` or
  `"gate"`, design §8.1), with `ceiling` the most slots of that class this process may hold, `None` for no ceiling.
  Never blocks waiting for a slot: a withheld claim returns at once with `granted == False`. Raises `SlotsRefused`
  when the claim cannot be decided.
- `release(hold: int) -> None` — give back the slot of a granted answer's `hold`. Returns nothing and raises nothing
  for a hold that is unknown or already released.

### 2.4 Adapter (`unlit/modules/workflow/adapters/resources_step_slots.py`)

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

### 2.5 Wiring

None required. With the port and the adapter in place and nothing else referring to them, `uv run xarch check
--strict` reports no violations (checked while writing this spec with stub files: the adapter's import of the port
satisfies the dead-code guard, and no port integration test is demanded). If at implement time the guard does flag
either file, the only allowed fix is: add a field `step_slots: StepSlots` to `WorkflowPorts`
(`unlit/bootstrap/ports.py:140-155`) built as `ResourcesStepSlots(resources)` in `_workflow`
(`unlit/bootstrap/app.py:635`), which means building `_resources(...)` before `_workflow(...)` in `app.py:266-273`
(it depends only on `settings`, `files`, `runstore`, `clock`). Nothing more.

## 3. Constraints inherited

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

## 4. Error paths, summarized

| Condition | Behavior |
|---|---|
| Controller refuses (`SlotRefused`, e.g. a broken machine file) | `SlotsRefused` raised, message is the controller's verbatim |
| `kind` not `agent`/`gate` | `ValueError` naming the kind; controller not called |
| Withheld with `running == -1` (could not count) | returned as is, `granted == False` |
| Release of an unknown or already-released hold | returns `None`, no exception |
| Release of hold `0` | passed on to the controller, returns `None` |

## 5. Out of scope

- Waiting, polling, the `waiting …` detail, recording `governor_limit` notices, raising `SlotWaitInterrupted`: 8.2
  (`SlotWaitService`).
- Any step holding a slot: 8.3 (agent launch), 8.5 (heavy step), 8.6 (verifications outside a walk).
- Reading `StepCaps` from the profile and carrying them on a walk: 8.7, 8.8.
- `gate_nice` applied to a command: 9.2.
- Any change to the `resources` module or its contract.

## 6. Tests

All are unit tier: they exercise pure values and an adapter over an in-file stub of a contract, with no I/O, clock,
process or sleep (that is what `xarch where` names for both new files). Run only these:

```
uv run pytest -q tests/modules/workflow/adapters/test_resources_step_slots.py tests/modules/workflow/domain/test_slots.py tests/modules/workflow/domain/test_errors.py
```

Expected first failure: `ModuleNotFoundError: ...resources_step_slots` (and `...domain.slots`).

### 6.1 `tests/modules/workflow/adapters/test_resources_step_slots.py` (unit)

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

### 6.2 `tests/modules/workflow/domain/test_slots.py` (unit)

- `granted` is `True` for hold `3` and for hold `0`, `False` for `None`;
- `Seat("s", "c", "implement")` has `attempt is None`;
- `StepCaps()` has all three fields `None`;
- the three values are frozen (assigning a field raises `dataclasses.FrozenInstanceError`, or pydantic's error if the
  implementer uses a frozen pydantic model — the test asserts on whichever the plan fixes).

### 6.3 `tests/modules/workflow/domain/test_errors.py` (unit, existing file, cases added)

- `SlotWaitInterrupted("implement")` is a `LimitWaitInterrupted`, has `.phase == "implement"`, and its message is
  `phase 'implement': the slot wait was interrupted by a stop`;
- `SlotsRefused("x: y: z")` is an `EngineError` with `.reason == "x: y: z"`, `.phase is None` and `str()` `"x: y: z"`.

## 7. For the planner

One task is enough (about 150-200 lines in all): values and errors, port, adapter, tests, in the five-step shape of
plan "How every task runs" (plan lines 88-98). Review focus candidates, none exercised by the parent plan's 8.1 tests
and each pinned by a test above: a hold of `0` read as not granted; a withheld `running == -1`; a refusal message
re-worded or prefixed; changes reordered or carrying the field name `kind` instead of `class`; an unknown hold on
release raising.
