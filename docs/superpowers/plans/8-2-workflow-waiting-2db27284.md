STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# 8.2 workflow: waiting for a slot — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `SlotWaitService.holding(...)` lets a step run its block only while it holds a governor slot of its class:
while the slot is withheld it polls every 5 s through the sleeper and says what it waits for, a stop ends the wait,
every limit change a claim sees is recorded on the run as `governor_limit`, and the slot is always given back. The
app's `WorkflowPorts` gains `slots`, a `ResourcesStepSlots` over the real `ResourcesController`. No step uses the
service yet.

**Architecture:** Pure constants and the detail text in `workflow/application/logic/slot_wait.py` (unit tier); the
service in `workflow/application/services/slot_wait.py` (integration tier), a `@contextmanager` method over the ports
`StepSlots`, `Notices` and `Sleeper`, with no thread and no queue; `bootstrap/app.py` builds the resources module
before the workflow module and hands its controller to `_workflow`, which wires `ResourcesStepSlots(resources)` into
the new field `WorkflowPorts.slots` (`bootstrap/ports.py`). The integration tests run the real `resources` module
through `wired_app(fakes, governed=True)` with host files and a machine file written in the sandbox.

**Tech Stack:** Python 3.13, `typing.Protocol` ports, `contextlib.contextmanager`, pytest (unit and integration
tiers), `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/8-2-workflow-waiting-2db27284.md` (prepended in full below, then the plan).

---

## The spec

### 8.2 workflow: waiting for a slot — design spec

Card `2db27284`, milestone M08 (re-cut). Parent design spec:
`docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` on branch `docs/m08-recut-spec`
(read with `git show docs/m08-recut-spec:<path>`). Parent plan:
`docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md` on the same branch, Task 8.2 (lines 834-869) and
"How a wait is tested without a thread" (lines 1260-1263).

#### 1. Step limit rule (read first)

In every step of this card (spec, plan, implement, review) never run the whole suite (no `uv run pytest -q -n 4`) and
never a whole folder such as `tests/` or `tests/modules`. A step has a 30-minute limit and the whole suite, with the
run's temp folder on disk, does not fit in it. Run only:

- `uv run pytest -q tests/modules/workflow/application/logic/test_slot_wait.py`
- `uv run pytest -q tests/modules/workflow/application/services/test_slot_wait.py`
- `uv run pytest -q tests/modules/workflow/adapters/test_resources_step_slots.py tests/acceptance/test_edges.py`
  (the touch points of the wiring change)
- `uv run ruff check`
- `uv run xarch check --strict`

The run's own verify step runs the full gate after review. The plan must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

Implement and review obey that line even where a methodology text says to run the project's whole suite.

#### 2. Goal

A step that must hold a governor slot can wrap its work in `SlotWaitService.holding(...)`: the block runs only while a
slot of its class is held; while the slot is withheld the step waits, polling every 5 s through the sleeper, saying
what it waits for; a stop ends the wait; every limit change the claims see is recorded on the run; the slot is always
given back. No step uses it yet (that is 8.3, 8.5, 8.6).

#### 3. Inherited constraints

- Parent spec 9.2 (lines 412-419): a withheld step's detail is
  `waiting for a <class> slot: <running> running, limit <limit> (<reason>)`; it asks again every 5 s through the
  sleeper, asking the stop before each sleep; a stop ends the wait with the detail
  `slot wait interrupted by a stop request`; when the slot is granted the detail is cleared.
- Parent spec 9.2 (lines 421-422): the two verifications outside a walk wait the same way but do not watch the stop.
  Here: `stop=None` means the stop is never asked.
- Parent spec 9.3 (lines 424-442): every change of a limit is the event `governor_limit` on the run of the step that
  met it, at a claim or a poll; payload keys `class`, `old` (`null` for a first limit, reason `start`), `new`,
  `reason`, `inputs`. The governor (task 7.3, `GovernorService._news`) already reports each change once per process;
  this card records every change each answer carries, in order, and does not deduplicate again.
- Parent plan Global Constraints (lines 20-42): `SLOT_POLL = 5.0`; tests fake only the edges (clock, sleeping, ids,
  processes, git); `/proc` and `/sys` are files under `Settings.host_root` written by the test; no new `Fake*` class;
  no edit of `architecture/unlit/unlit.yaml`, the guards or `tests/architecture/`; nothing under `tests/scenario/`;
  no workflow digest change; `SCHEMA_VERSION` stays 1; temporary files only through `tempfile`, `tmp_path` or the
  sandbox of `tests/fakes/edges.py`; no test asserts on the wall clock; at most about 300 changed lines.
- Project rules (`CLAUDE.md`): no `#` comments in `unlit/` or `tests/`; docstrings state the contract only; each
  touched docstring is updated to the new contract; `uv run xarch where <path>` before creating a file.

#### 4. Behavior

##### 4.1 Logic: `unlit/modules/workflow/application/logic/slot_wait.py`

Pure text and constants (`xarch where`: `application/logic`, unit tier), module docstring in the style of
`application/logic/limit_wait.py`.

- `SLOT_POLL = 5.0` — seconds between two claims of a withheld step.
- `SLOT_INTERRUPTED_DETAIL = "slot wait interrupted by a stop request"`.
- `slot_waiting_detail(kind: str, answer: SlotAnswer) -> str` returns exactly
  `f"waiting for a {kind} slot: {answer.running} running, limit {answer.limit} ({answer.reason})"`.
  It prints the numbers as given, `running` `-1` (slots not counted, reason `busy`) included.

##### 4.2 Service: `unlit/modules/workflow/application/services/slot_wait.py`

`SlotWaitService(slots: StepSlots, notices: Notices, sleeper: Sleeper)` (`xarch where`: `application/services`,
integration tier). One public method:

```
holding(kind: str, seat: Seat, *, ceiling: int | None, stop: StopCheck | None,
        waiting: Callable[[str | None], None]) -> ContextManager[None]
```

Observable contract, in order:

1. **Claim.** Calls `slots.claim(kind, ceiling)`.
2. **Record.** For every mapping in `answer.changes`, in order, calls
   `notices.record_notice("governor_limit", change, story_id=seat.story_id, card_id=seat.card_id,
   phase=seat.phase, attempt=seat.attempt)`. This happens for every answer, withheld or granted, before anything else
   is done with it.
3. **Granted** (`answer.granted`, a hold of `0` included): if this call ever waited (step 4 ran at least once), calls
   `waiting(None)` once; then runs the block.
4. **Withheld.** Computes `detail = slot_waiting_detail(kind, answer)`; calls `waiting(detail)` only when `detail`
   differs from the last detail this call passed (so the first withheld answer always calls it, and a repeat with the
   same numbers and reason does not). Then, when `stop` is given and `stop.stop_requested()` is true: calls
   `waiting(SLOT_INTERRUPTED_DETAIL)` and raises `SlotWaitInterrupted(seat.phase)`; nothing is slept and nothing is
   released. Otherwise calls `sleeper.sleep(SLOT_POLL)` and goes back to step 1.
5. **Release.** After the block ends — normally or by any exception, which propagates unchanged — calls
   `slots.release(hold)` once, unless the hold is `0`, which is never released.

Error paths:

- `slots.claim` raising (`SlotsRefused` for an undecidable claim, `ValueError` for a kind other than `agent`/`gate`)
  propagates; nothing is held, nothing released, `waiting` gets nothing more.
- A stop raises `SlotWaitInterrupted(seat.phase)`; its text is
  `phase '<phase>': the slot wait was interrupted by a stop` (already defined in `domain/errors.py:62`).
- `notices.record_notice` ignores a store refusal (no run held), so a wait outside a held run still works.
- `stop=None`: the stop is never asked; the wait ends only on a grant.

The service starts no thread and no queue.

##### 4.3 Wiring: `unlit/bootstrap/app.py` and `unlit/bootstrap/ports.py`

- `WorkflowPorts` gains the field `slots: StepSlots`, holding `ResourcesStepSlots(resources)` over the app's real
  `ResourcesController`; its docstring names the new field.
- `build_app` builds the resources module before the workflow module and passes the controller to `_workflow`
  (today `_workflow` runs first, `app.py:268`, and `_resources` after, `app.py:273`). Nothing else changes in
  behavior.
- The `dead-code` guard checks ports only; `StepSlots` is already named by its adapter. `SlotWaitService` is not
  built in `app.py` in this card (8.3 builds it for the agent runner); the service test builds it from
  `app.ports.workflow.slots`, `app.ports.workflow.journal` and the fake sleeper, as the helpers in
  `tests/modules/workflow/application/wired.py` build other services. If `xarch check --strict` nonetheless flags the
  service, the plan builds it in `_workflow` in the smallest form ruff and xarch accept and says why.

#### 5. Tests

Tier per `xarch where`. All service tests run the real `resources` module through the governed wiring
(`tests.fakes.edges.wired_app(fakes, governed=True)`), with host files and the machine file written under the sandbox
by the helpers of `tests/modules/resources/application/host_files.py` (`HOST`, `write_host`, `write_config`,
`fixed`); the calm host files and the adaptive machine file are copied from or imported out of
`tests/modules/resources/application/test_claim_slot_adaptive.py` (`CALM`, `adaptive()`), whichever the
`xarch` test-import rules allow — a copy goes into a small helper module, not a `Fake*` class.

**A busy slot.** A slot is made busy by a claim the test itself makes through `App.resources` (`ClaimSlot("gate")`),
never by a stand-in. Where the test also checks the recorded limit changes, that claim goes through a second `App`
wired over the same fakes (another controller on the same machine): the governor reports each change once per
process (`GovernorService._news`), so the service's app must not be the one that saw the `start` change first. The
slot files are `flock`ed per open file, so the second app's slot counts as held by another. Counting uses
`App.resources.show(ShowResources())`.

**The wait without a thread** (parent plan lines 1260-1263): with calm host files each fake sleep moves the fake clock
5 s; a sample is written every 15 s (`SAMPLE_SECONDS`); after four samples the start limit 1 rises to 2. A wait that
must be interrupted uses a stop already asked (`kernel.stop.StopSignal` triggered, or a private class with
`stop_requested` not named `Fake*`).

##### 5.1 Unit — `tests/modules/workflow/application/logic/test_slot_wait.py`

Pure functions and constants: unit tier.

- `test_the_poll_is_five_seconds` — `SLOT_POLL == 5.0`.
- `test_the_interrupted_detail_is_fixed` — `SLOT_INTERRUPTED_DETAIL == "slot wait interrupted by a stop request"`.
- `test_the_waiting_detail_names_class_running_limit_and_reason` — `slot_waiting_detail("gate",
  SlotAnswer(hold=None, changes=(), limit=1, running=1, reason="limit"))` is
  `"waiting for a gate slot: 1 running, limit 1 (limit)"`; with `running=-1, reason="busy"` for `"agent"` it is
  `"waiting for a agent slot: -1 running, limit 2 (busy)"` (text verbatim from the parent spec; no article fix).

##### 5.2 Integration — `tests/modules/workflow/application/services/test_slot_wait.py`

A service over real adapters and the real governor, edges faked: integration tier.

1. `test_a_free_slot_is_held_for_the_block_and_given_back` — fixed mode; inside the block `ShowResources` counts 1
   gate running, after it 0; `waiting` got nothing; nothing slept.
2. `test_a_withheld_step_polls_every_five_seconds_until_the_limit_rises` — adaptive machine file, calm host files, the
   only gate slot held by the test's claim: the fake sleeper's `sleeps` are nine times `5.0`; the block then runs;
   `waiting` got `["waiting for a gate slot: 1 running, limit 1 (limit)", None]`.
3. `test_each_limit_change_is_recorded_on_the_run` — the same scenario inside a held run: `wired()` of `wired.py` builds an ungoverned app, so the test makes `REPO`
   (`REPO.mkdir(parents=True, exist_ok=True)`) and holds the run on the governed service app with
   `running(Wired(app.workflow, app, fakes, ScriptedAgent(None)))` (`running` reads only `w.app.ports.runs.records`); the run's `governor_limit` events for class `gate` are `old None -> new 1` reason `start`, then
   `1 -> 2` reason `calm`, each with the seat's `story_id`, `card_id`, `phase` and `attempt`. Events are read with
   `app.ports.runstore.events_reader.read_run(...)` as `tests/modules/workflow/application/task_walk.py:261` does.
4. `test_a_stop_ends_the_wait` — `mode = "fixed"`, gates 1, ceiling 1, the one gate slot held by the test, a stop
   already asked: `waiting` got `[<detail>, SLOT_INTERRUPTED_DETAIL]`; `SlotWaitInterrupted` is raised with the seat's
   phase; the block did not run; nothing slept.
5. `test_the_block_raising_still_gives_the_slot_back` — fixed mode; the block raises an error; the same error
   reaches the test; `ShowResources` counts 0 gate running afterwards.
6. `test_with_the_governor_off_nothing_is_claimed_or_slept` — `wired_app(governed=False)`: the block runs, nothing is
   slept, `waiting` got nothing, and no slot file is taken (the hold is `0` and is not released).

The integration file fails first with `ModuleNotFoundError: ...services.slot_wait`.

#### 6. Out of scope

- A thread or a queue for waiting.
- The steps that use the service: the agent launch (8.3), the suites (8.5), the verifications outside a walk (8.6);
  so `SlotWaitService` is not passed to any runner or step in this card.
- Writing the phase `started` with the detail into the phase journal: the caller does that through `waiting` (8.3,
  8.5, 8.6).
- Any change to the governor, the ring, the control law or the slot files (stories 5 to 7).
- `unlit status` showing the wait (spec 9.4, task 7.4 / later cards).

#### 7. Done when

- The two test files exist and pass; the touch-point tests of section 1 pass; `uv run ruff check` and
  `uv run xarch check --strict` are green.
- About 300 changed lines or fewer; no test renamed or removed, so no row of `docs/project/engine-test-map/` changes.
- Commit message: `feat(workflow): a step waits for its slot, says so and ends the wait on a stop`.

# The plan

## Global Constraints

- STEP LIMIT (spec §1): never run `uv run pytest -q -n 4`, `tests/` or any whole folder. Run only
  `uv run pytest -q tests/modules/workflow/application/logic/test_slot_wait.py`,
  `uv run pytest -q tests/modules/workflow/application/services/test_slot_wait.py`,
  `uv run pytest -q tests/modules/workflow/adapters/test_resources_step_slots.py tests/acceptance/test_edges.py`,
  `uv run ruff check`, `uv run xarch check --strict`. Wrap a pytest call in `timeout 600` if it may hang.
- `SLOT_POLL = 5.0`.
- Detail texts verbatim: `waiting for a <class> slot: <running> running, limit <limit> (<reason>)` and
  `slot wait interrupted by a stop request`; no article fix (`a agent` stays).
- Notice kind `governor_limit`, payload the change mapping as `StepSlots` gives it (`class`, `old`, `new`, `reason`,
  `inputs`), coordinates `story_id`, `card_id`, `phase`, `attempt` from the `Seat`. No deduplication.
- Tests fake only the edges (clock, sleeping, ids, processes, git); `/proc` and `/sys` are files under
  `Settings.host_root` (`SANDBOX / "host"`) written by the test; no new `Fake*` class.
- No edit of `architecture/unlit/unlit.yaml`, the guards or `tests/architecture/`; nothing under `tests/scenario/`;
  no workflow digest change; `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`; no test asserts on
  the wall clock.
- At most about 300 changed lines; no test renamed or removed, so no row of `docs/project/engine-test-map/` changes.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only; each touched docstring states the new
  contract.
- The service starts no thread and no queue.
- Line length 140 (`architecture/unlit/lint.toml`); ruff rules `E F I TID252 ANN20x PT T20 DTZ RUF100`.

## Where the code wins over the spec (say so in the commit body)

Both were checked by running `uv run xarch check --strict` on a probe file while planning. The whole plan was also
dry-run in the worktree while planning and then removed: the 13 tests of both files passed, the touch-point tests
passed, `ruff` and `xarch check --strict` were green, and the change came to 327 added and 3 removed lines (about 300;
the extra lines are the Review Focus rows).

1. **A workflow integration test may not import the resources module.** `xarch` reports, for
   `tests/modules/workflow/application/services/test_slot_wait.py`:
   `a test of services/ (integration tier) may not import contract/ of modules/resources (unlit.modules.resources.contract)`
   and `a test may import test code only from its own folder tests/modules/workflow/`. So the tests do not build
   `ClaimSlot("gate")` or `ShowResources()`, and do not import `tests/modules/resources/application/host_files.py` or
   `test_claim_slot_adaptive.py`:
   - the busy slot is taken through a second app's `app.ports.workflow.slots.claim("gate", None)`: that is the real
     `ResourcesStepSlots`, which sends `ClaimSlot("gate")` to that app's real `App.resources` controller, so it is
     still a claim the test makes through `App.resources`, by a second controller on the same machine, never a
     stand-in;
   - counting uses the same port: under a gate limit of 1, a claim that is withheld reports the running count, and
     a claim that is granted means 0 are running (the test gives that hold back at once);
   - the calm host files, `BROKEN`, `fixed` and `adaptive` are copied into the small helper module
     `tests/modules/workflow/application/services/governed_host.py` (a support file; `xarch where` gives it the
     integration tier), with one writer `write_machine(config)` for the host files and the machine file. No `Fake*`
     class.
2. **`SlotWaitService` is not built in `app.py`.** A probe service used only by a test passed
   `xarch check --strict` (`OK: no violations`), so the spec's fallback of building it in `_workflow` is not needed.

Extra tests beyond the spec's list come from the Review Focus below; each is named there.

## Review Focus

1. **Ctrl-C while the block runs** (a `KeyboardInterrupt`, not an `Exception`): the slot must still be given back and
   the interrupt must reach the caller unchanged. Pinned by the `an interrupt` row of
   `test_the_block_raising_still_gives_the_slot_back` (Task 2).
2. **A stop already asked while a slot is free:** the step must start at once; the stop is asked only while the slot
   is withheld. Pinned by the `a stop already asked` row of `test_a_free_slot_is_held_for_the_block_and_given_back`
   (Task 2).
3. **A machine file that breaks a rule:** the claim raises `SlotsRefused` naming the key, nothing is waited, slept or
   held, the block does not run. Pinned by the `a machine file that breaks a rule` row of
   `test_a_claim_that_cannot_be_decided_fails_before_any_wait` (Task 2).
4. **A misspelled slot class** (`"heavy"`): `ValueError` naming it before any wait; the block does not run. Pinned by
   the `a kind that is no slot class` row of `test_a_claim_that_cannot_be_decided_fails_before_any_wait` (Task 2).
5. **A wait outside any held run** (the verifications outside a walk, 8.6): the limit changes the claims carry must
   not fail the wait when no run is held to record them. Pinned by
   `test_a_withheld_step_polls_every_five_seconds_until_the_limit_rises` (Task 2), which holds no run while its
   answers carry the `start` and `calm` changes.

---

### Task 1: The poll and the texts of a slot wait

**Files:**
- Create: `unlit/modules/workflow/application/logic/slot_wait.py`
- Test: `tests/modules/workflow/application/logic/test_slot_wait.py`

**Interfaces:**
- Consumes: `SlotAnswer` from `unlit/modules/workflow/domain/slots.py` (keyword-only, fields `hold: int | None`,
  `changes: tuple[Mapping[str, object], ...]`, `limit: int`, `running: int`, `reason: str`; property `granted`).
- Produces:
  - `SLOT_POLL: float = 5.0`
  - `SLOT_INTERRUPTED_DETAIL: str = "slot wait interrupted by a stop request"`
  - `slot_waiting_detail(kind: str, answer: SlotAnswer) -> str`

- [ ] **Step 1: Check the place of each new file**

Run: `uv run xarch where unlit/modules/workflow/application/logic/slot_wait.py`
Expected: `part: application/logic/ in module 'workflow'`, `tested by: unit tier: tests/modules/workflow/application/logic/test_slot_wait.py`.

Run: `uv run xarch where tests/modules/workflow/application/logic/test_slot_wait.py`
Expected: `kind: test, unit tier`; it may import `application/logic/` and `domain/` of `workflow`.

- [ ] **Step 2: Write the failing test**

Create `tests/modules/workflow/application/logic/test_slot_wait.py`:

```python
from unlit.modules.workflow.application.logic.slot_wait import SLOT_INTERRUPTED_DETAIL, SLOT_POLL, slot_waiting_detail
from unlit.modules.workflow.domain.slots import SlotAnswer


def test_the_poll_is_five_seconds():
    assert SLOT_POLL == 5.0


def test_the_interrupted_detail_is_fixed():
    assert SLOT_INTERRUPTED_DETAIL == "slot wait interrupted by a stop request"


def test_the_waiting_detail_names_class_running_limit_and_reason():
    full = SlotAnswer(hold=None, changes=(), limit=1, running=1, reason="limit")
    uncounted = SlotAnswer(hold=None, changes=(), limit=2, running=-1, reason="busy")

    assert slot_waiting_detail("gate", full) == "waiting for a gate slot: 1 running, limit 1 (limit)"
    assert slot_waiting_detail("agent", uncounted) == "waiting for a agent slot: -1 running, limit 2 (busy)"
```

- [ ] **Step 3: Run the test to verify it fails**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_slot_wait.py`
Expected: FAIL, collection error `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.logic.slot_wait'`.

- [ ] **Step 4: Write the implementation**

Create `unlit/modules/workflow/application/logic/slot_wait.py`:

```python
"""How often a step whose governor slot is withheld asks again, and the texts its wait records."""

from unlit.modules.workflow.domain.slots import SlotAnswer

SLOT_POLL = 5.0
"""The seconds between two claims of a step whose slot is withheld."""

SLOT_INTERRUPTED_DETAIL = "slot wait interrupted by a stop request"
"""The detail of a phase whose slot wait a stop interrupted."""


def slot_waiting_detail(kind: str, answer: SlotAnswer) -> str:
    """The detail of a step waiting for a slot of class `kind` that `answer` withheld:
    `waiting for a <kind> slot: <running> running, limit <limit> (<reason>)`, the numbers printed as given, a running
    count of `-1` included."""
    return f"waiting for a {kind} slot: {answer.running} running, limit {answer.limit} ({answer.reason})"
```

- [ ] **Step 5: Run the test to verify it passes**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_slot_wait.py`
Expected: `3 passed`.

- [ ] **Step 6: Lint and architecture**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: `OK: no violations`, and no finding under `enforcement` beyond the profile lines it printed before.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/workflow/application/logic/slot_wait.py tests/modules/workflow/application/logic/test_slot_wait.py
git commit -m "feat(workflow): the poll and the texts of a slot wait"
```

---

### Task 2: The slot wait service and the `slots` port in the app

**Files:**
- Create: `tests/modules/workflow/application/services/governed_host.py` (support, integration tier)
- Create: `tests/modules/workflow/application/services/test_slot_wait.py`
- Create: `unlit/modules/workflow/application/services/slot_wait.py`
- Modify: `unlit/bootstrap/ports.py` (import block at lines 51-62; `WorkflowPorts` at lines 139-155)
- Modify: `unlit/bootstrap/app.py` (imports near line 189-201; `build_app` lines 267-273; `_workflow` lines 635-653)

**Interfaces:**
- Consumes (Task 1): `SLOT_POLL`, `SLOT_INTERRUPTED_DETAIL`, `slot_waiting_detail(kind: str, answer: SlotAnswer) -> str`
  from `unlit.modules.workflow.application.logic.slot_wait`.
- Consumes (already in the tree):
  - `StepSlots` (`unlit/modules/workflow/application/ports/step_slots.py`): `claim(kind: str, ceiling: int | None) -> SlotAnswer`
    (raises `SlotsRefused`, or `ValueError` for a kind other than `"agent"`/`"gate"`), `release(hold: int) -> None`.
  - `ResourcesStepSlots(resources)` (`unlit/modules/workflow/adapters/resources_step_slots.py`), a `StepSlots` over
    an object with `claim(ClaimSlot)` and `release(ReleaseSlot)`: the `ResourcesController`.
  - `Notices` (`application/ports/notices.py`): `record_notice(kind, payload, *, story_id=None, card_id=None,
    phase=None, attempt=None) -> None`, ignores a store refusal (no run held).
  - `Sleeper` (`application/ports/sleeper.py`): `sleep(seconds: float) -> None`.
  - `StopCheck` (`application/ports/stop_check.py`): `stop_requested() -> bool`; `unlit.kernel.stop.StopSignal`
    serves it (`trigger(story_id)` makes `stop_requested()` true).
  - `Seat` (`domain/slots.py`): keyword-only `attempt: int | None = None`, `phase`, `card_id`, `story_id`.
  - `SlotWaitInterrupted(phase: str)` and `SlotsRefused` (`domain/errors.py`).
  - Test side: `wired_app(fakes, *, governed=False)`, `fake_edges()`, `DATA`, `REPO`, `SANDBOX`, `FakeEdges` from
    `tests/fakes/edges.py` (`fakes.sleeper` is a `FakeSleeper` over `fakes.clock`: every sleep is recorded in
    `sleeps` and moves the clock); `Wired(workflow, app, fakes, agent)` and `running(w, run_id="run-1")` from
    `tests/modules/workflow/application/wired.py`; `ScriptedAgent(None)` from `tests/fakes/scripted_agent.py`.
- Produces:
  - `SlotWaitService(slots: StepSlots, notices: Notices, sleeper: Sleeper)` with
    `holding(kind: str, seat: Seat, *, ceiling: int | None, stop: StopCheck | None, waiting: Callable[[str | None], None]) -> ContextManager[None]`
    (8.3, 8.5 and 8.6 build and call it).
  - `WorkflowPorts.slots: StepSlots`, in the app a `ResourcesStepSlots` over `app.resources`.

How the tests drive the governor without a thread: the sandbox is emptied before each test by the autouse fixture of
`tests/modules/workflow/application/conftest.py`. With the calm host files and the adaptive machine file, the first
claim samples the machine (sample 1 at t=0) and the gate limit starts at 1; a sample is written at most every 15 s
(`SAMPLE_SECONDS`); each `FakeSleeper` sleep of 5 s moves the fake clock 5 s, so claims come at t=0, 5, ..., 45 and
the fourth sample (t=45) raises the full gate class from 1 to 2 for reason `calm`: the tenth claim is granted after
nine sleeps. The busy slot is held by a second app over the same fakes (another controller on the same machine,
whose governor already reported the `start` change, so the service's own app reports it again at its first claim);
the slot files are `flock`ed per open file, so that slot counts as held by another. Each test that takes the busy slot
gives it back at its end, which also keeps the second app alive (and its lock held) until then.

- [ ] **Step 1: Check the place of each new file**

Run: `uv run xarch where unlit/modules/workflow/application/services/slot_wait.py`
Expected: `part: application/services/ in module 'workflow'`, `tested by: integration tier: tests/modules/workflow/application/services/test_slot_wait.py`.

Run: `uv run xarch where tests/modules/workflow/application/services/test_slot_wait.py`
Expected: `kind: test, integration tier`; may import `bootstrap/`; `fakes: may import tests/fakes/`; test code only from `tests/modules/workflow/`.

Run: `uv run xarch where tests/modules/workflow/application/services/governed_host.py`
Expected: `kind: support, integration tier`.

- [ ] **Step 2: Write the host helper**

Create `tests/modules/workflow/application/services/governed_host.py`:

```python
"""The host files and the machine file of a governed `wired_app()`, written under its host root and config folder."""
from tests.fakes.edges import SANDBOX

BROKEN = 'version = 1\n[resources]\ngates_max = "two"\n'
"""A machine file whose `resources.gates_max` breaks a rule."""

_PSI = "some avg10=0.00 avg60=0.00 avg300=0.00 total=0\nfull avg10=0.00 avg60=0.00 avg300=0.00 total=0\n"
_CALM = {
    "sys/devices/system/cpu/online": "0-3\n",
    "proc/meminfo": "MemTotal: 16777216 kB\nMemAvailable: 8388608 kB\nSwapTotal: 4194304 kB\nSwapFree: 4194304 kB\n",
    "proc/loadavg": "0.50 0.40 0.30 1/200 300\n",
    "proc/pressure/cpu": _PSI,
    "proc/pressure/memory": _PSI,
    "proc/pressure/io": _PSI,
}


def write_machine(config: str) -> None:
    """Write the host files of a calm machine of four CPUs (half its memory free, a low load, no pressure) under
    `SANDBOX / "host"`, and `config` as the machine file `SANDBOX / "config" / "config.toml"`, making the folders."""
    files = {SANDBOX / "host" / relative: text for relative, text in _CALM.items()}
    for path, text in (files | {SANDBOX / "config" / "config.toml": config}).items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def fixed(agents: int, gates: int) -> str:
    """A machine file of `fixed` mode whose ceilings are `agents` agents and `gates` gates."""
    return f'version = 1\n[resources]\nmode = "fixed"\nagents_max = {agents}\ngates_max = {gates}\n'


def adaptive() -> str:
    """A machine file of `adaptive` mode whose ceilings are 4 agents and 4 gates."""
    return 'version = 1\n[resources]\nmode = "adaptive"\nagents_max = 4\ngates_max = 4\n'
```

- [ ] **Step 3: Write the failing tests**

Create `tests/modules/workflow/application/services/test_slot_wait.py`:

```python
"""Use case: a step waits for its governor slot, says what it waits for, ends the wait on a stop and gives the slot
back."""
import pytest

from tests.fakes.edges import DATA, REPO, FakeEdges, fake_edges, wired_app
from tests.fakes.scripted_agent import ScriptedAgent
from tests.modules.workflow.application.services.governed_host import BROKEN, adaptive, fixed, write_machine
from tests.modules.workflow.application.wired import Wired, running
from unlit.bootstrap.app import App
from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.application.logic.slot_wait import SLOT_INTERRUPTED_DETAIL
from unlit.modules.workflow.application.services.slot_wait import SlotWaitService
from unlit.modules.workflow.domain.errors import SlotsRefused, SlotWaitInterrupted
from unlit.modules.workflow.domain.slots import Seat

SEAT = Seat(attempt=2, phase="implement", card_id="card-1", story_id="story-1")
WITHHELD = "waiting for a gate slot: 1 running, limit 1 (limit)"


def governed(config: str) -> tuple[FakeEdges, App]:
    """New edge fakes and the governed app over them, on a calm machine with the machine file `config`."""
    write_machine(config)
    fakes = fake_edges()
    return fakes, wired_app(fakes, governed=True)


def service(app: App, fakes: FakeEdges) -> SlotWaitService:
    """The slot wait over the app's own slots port and journal, sleeping on the fake sleeper."""
    return SlotWaitService(app.ports.workflow.slots, app.ports.workflow.journal, fakes.sleeper)


def busy_gate(fakes: FakeEdges) -> tuple[App, int]:
    """A second governed app over the same fakes (another controller on the same machine) holding one gate slot, with
    the hold it was granted."""
    other = wired_app(fakes, governed=True)
    answer = other.ports.workflow.slots.claim("gate", None)
    assert answer.hold is not None
    return other, answer.hold


def gates_running(app: App) -> int:
    """The gate slots running as a claim through `app` counts them under a gate limit of 1: the withheld claim's count,
    or 0 when the claim is granted, whose slot is given back at once."""
    answer = app.ports.workflow.slots.claim("gate", None)
    if answer.hold is not None:
        app.ports.workflow.slots.release(answer.hold)
        return 0
    return answer.running


def asked() -> StopSignal:
    """A stop already asked."""
    stop = StopSignal()
    stop.trigger("story-1")
    return stop


@pytest.mark.parametrize("stop", [pytest.param(None, id="no stop"), pytest.param(asked(), id="a stop already asked")])
def test_a_free_slot_is_held_for_the_block_and_given_back(stop):
    fakes, app = governed(fixed(2, 1))
    told: list[str | None] = []

    with service(app, fakes).holding("gate", SEAT, ceiling=1, stop=stop, waiting=told.append):
        inside = gates_running(app)

    assert (inside, gates_running(app)) == (1, 0)
    assert (told, fakes.sleeper.sleeps) == ([], [])


def test_a_withheld_step_polls_every_five_seconds_until_the_limit_rises():
    fakes, app = governed(adaptive())
    other, hold = busy_gate(fakes)
    told: list[str | None] = []
    ran: list[bool] = []

    with service(app, fakes).holding("gate", SEAT, ceiling=None, stop=None, waiting=told.append):
        ran.append(True)

    assert fakes.sleeper.sleeps == [5.0] * 9
    assert ran == [True]
    assert told == [WITHHELD, None]
    other.ports.workflow.slots.release(hold)


def test_each_limit_change_is_recorded_on_the_run():
    fakes, app = governed(adaptive())
    other, hold = busy_gate(fakes)
    REPO.mkdir(parents=True, exist_ok=True)

    with (
        running(Wired(app.workflow, app, fakes, ScriptedAgent(None))),
        service(app, fakes).holding("gate", SEAT, ceiling=None, stop=None, waiting=lambda detail: None),
    ):
        pass

    other.ports.workflow.slots.release(hold)
    rows = app.ports.runstore.events_reader.read_run("run-1", None, None, None, None).rows
    limits = [
        (row.payload["old"], row.payload["new"], row.payload["reason"], row.story_id, row.card_id, row.phase, row.attempt)
        for row in rows
        if row.kind == "governor_limit" and row.payload["class"] == "gate"
    ]
    assert limits == [
        (None, 1, "start", "story-1", "card-1", "implement", 2),
        (1, 2, "calm", "story-1", "card-1", "implement", 2),
    ]


def test_a_stop_ends_the_wait():
    fakes, app = governed(fixed(2, 1))
    other, hold = busy_gate(fakes)
    told: list[str | None] = []
    ran: list[bool] = []

    with (
        pytest.raises(SlotWaitInterrupted) as raised,
        service(app, fakes).holding("gate", SEAT, ceiling=1, stop=asked(), waiting=told.append),
    ):
        ran.append(True)

    assert told == [WITHHELD, SLOT_INTERRUPTED_DETAIL]
    assert (raised.value.phase, str(raised.value)) == ("implement", "phase 'implement': the slot wait was interrupted by a stop")
    assert (ran, fakes.sleeper.sleeps) == ([], [])
    assert gates_running(app) == 1
    other.ports.workflow.slots.release(hold)


@pytest.mark.parametrize("failure", [
    pytest.param(RuntimeError("the gate command crashed"), id="an error"),
    pytest.param(KeyboardInterrupt(), id="an interrupt"),
])
def test_the_block_raising_still_gives_the_slot_back(failure):
    fakes, app = governed(fixed(2, 1))

    with (
        pytest.raises(type(failure)) as raised,
        service(app, fakes).holding("gate", SEAT, ceiling=None, stop=None, waiting=lambda detail: None),
    ):
        raise failure

    assert raised.value is failure
    assert gates_running(app) == 0


def test_with_the_governor_off_nothing_is_claimed_or_slept():
    fakes = fake_edges()
    app = wired_app(fakes)
    told: list[str | None] = []
    ran: list[bool] = []

    with service(app, fakes).holding("gate", SEAT, ceiling=1, stop=None, waiting=told.append):
        ran.append(True)

    assert (ran, told, fakes.sleeper.sleeps) == ([True], [], [])
    assert not (DATA / "unlit" / "governor").exists()


@pytest.mark.parametrize("config, kind, error, match", [
    pytest.param(BROKEN, "gate", SlotsRefused, "gates_max", id="a machine file that breaks a rule"),
    pytest.param(fixed(2, 1), "heavy", ValueError, "'heavy'", id="a kind that is no slot class"),
])
def test_a_claim_that_cannot_be_decided_fails_before_any_wait(config, kind, error, match):
    fakes, app = governed(config)
    told: list[str | None] = []
    ran: list[bool] = []

    with pytest.raises(error, match=match), service(app, fakes).holding(kind, SEAT, ceiling=None, stop=None, waiting=told.append):
        ran.append(True)

    assert (ran, told, fakes.sleeper.sleeps) == ([], [], [])
```

Notes for the engineer:
- A `with` that lists `pytest.raises(...)` first and `holding(...)` second catches an error raised while entering
  `holding` (a stop, a refusal, a bad kind) as well as one raised by the block.
- `governed(BROKEN)` writes the calm host files too; the claim fails on the machine file before any host file is read.
- `asked()` builds a `StopSignal` already triggered: its `stop_requested()` answers `True`.
- In `test_each_limit_change_is_recorded_on_the_run` the events are read after the run's hold is released.

- [ ] **Step 4: Run the tests to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/application/services/test_slot_wait.py`
Expected: FAIL, collection error `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.services.slot_wait'`.

- [ ] **Step 5: Write the service**

Create `unlit/modules/workflow/application/services/slot_wait.py`:

```python
"""A step's wait for a governor slot of its class: the step runs only while it holds the slot."""
from collections.abc import Callable, Iterator
from contextlib import contextmanager

from unlit.modules.workflow.application.logic.slot_wait import SLOT_INTERRUPTED_DETAIL, SLOT_POLL, slot_waiting_detail
from unlit.modules.workflow.application.ports.notices import Notices
from unlit.modules.workflow.application.ports.sleeper import Sleeper
from unlit.modules.workflow.application.ports.step_slots import StepSlots
from unlit.modules.workflow.application.ports.stop_check import StopCheck
from unlit.modules.workflow.domain.errors import SlotWaitInterrupted
from unlit.modules.workflow.domain.slots import Seat


class SlotWaitService:
    """Holds a governor slot around a step's work, waiting for it while it is withheld; starts no thread."""

    def __init__(self, slots: StepSlots, notices: Notices, sleeper: Sleeper) -> None:
        self._slots = slots
        self._notices = notices
        self._sleeper = sleeper

    @contextmanager
    def holding(
        self,
        kind: str,
        seat: Seat,
        *,
        ceiling: int | None,
        stop: StopCheck | None,
        waiting: Callable[[str | None], None],
    ) -> Iterator[None]:
        """Run the block only while a slot of class `kind` is held, at most `ceiling` of them in this process.

        Each claim's limit changes are recorded, in order, as `governor_limit` notices at `seat`, granted or withheld.
        While the slot is withheld, `waiting` is given `slot_waiting_detail(kind, answer)` whenever that text differs
        from the last one it was given; then, when `stop` is given and asked, `waiting` is given
        `SLOT_INTERRUPTED_DETAIL` and `SlotWaitInterrupted(seat.phase)` is raised, nothing slept and nothing held;
        otherwise the wait sleeps `SLOT_POLL` seconds and claims again. `stop=None` is never asked. When a claim is
        granted after a wait, `waiting` is given `None` once before the block runs. The slot is given back once when the
        block ends, by any exception too, which propagates unchanged; a hold of `0` is never given back. An error of
        the claim (`SlotsRefused`, or `ValueError` for a class other than `agent` and `gate`) propagates, nothing held.
        """
        hold = self._claim(kind, seat, ceiling, stop, waiting)
        try:
            yield
        finally:
            if hold != 0:
                self._slots.release(hold)

    def _claim(
        self, kind: str, seat: Seat, ceiling: int | None, stop: StopCheck | None, waiting: Callable[[str | None], None]
    ) -> int:
        shown: str | None = None
        waited = False
        while True:
            answer = self._slots.claim(kind, ceiling)
            for change in answer.changes:
                self._notices.record_notice(
                    "governor_limit", change, story_id=seat.story_id, card_id=seat.card_id, phase=seat.phase,
                    attempt=seat.attempt,
                )
            if answer.hold is not None:
                if waited:
                    waiting(None)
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
```

`SlotWaitInterrupted.__init__` is annotated `phase: str` while `Seat.phase` is `str | None`; the spec fixes the call
as `SlotWaitInterrupted(seat.phase)` and no type checker is among the gates, so pass it as it is.

- [ ] **Step 6: Run the tests to verify they fail on the missing port**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/application/services/test_slot_wait.py`
Expected: FAIL; every test errors with `AttributeError: 'WorkflowPorts' object has no attribute 'slots'`.

- [ ] **Step 7: Add the `slots` field to `WorkflowPorts`**

In `unlit/bootstrap/ports.py`, add the import in sorted position, after the `scratch` import (line 60):

```python
from unlit.modules.workflow.application.ports.scratch import Scratch
from unlit.modules.workflow.application.ports.step_slots import StepSlots
from unlit.modules.workflow.application.ports.subtask_engine import SubtaskEngine
```

Replace the `WorkflowPorts` class statement and body (lines 140-155; the `@dataclass(frozen=True)` on line 139 above
it stays) with:

```python
class WorkflowPorts:
    """The adapters the workflow module's services run on, one object each: the very objects they hold. `journal` is
    the one object that serves as the phase, step and checkpoint journal and as `Notices`; `slots` claims and releases
    a step's governor slot through the app's resources controller."""

    files: Files
    lock: RepositoryLock
    journal: RunstoreJournal
    recorded: RecordedRuns
    roles: RoleFiles
    dispatch_files: DispatchFiles
    launcher: AgentLauncher
    logs: SuiteLogs
    board: BoardPort
    repo_docs: RepoDocReader
    scratch: Scratch
    engine: SubtaskEngine
    slots: StepSlots
```

- [ ] **Step 8: Build resources first and wire the port in `app.py`**

In `unlit/bootstrap/app.py`, add the adapter import in sorted position, after `PygentsEngine` (line 197):

```python
from unlit.modules.workflow.adapters.pygents_engine import PygentsEngine
from unlit.modules.workflow.adapters.resources_step_slots import ResourcesStepSlots
from unlit.modules.workflow.adapters.runstore_journal import RunstoreJournal
```

In `build_app`, replace lines 267-273:

```python
    workflow_board = BoardModuleBoard(board, harness, files)
    workflow_ports, workflow = _workflow(files=files, edges=edges, harness=harness, runstore=runstore, board=workflow_board)
    runs_ports, runs = _runs(
        settings=settings, clock=clock, runstore=runstore, harness=harness, workflow=workflow, board=workflow_board,
        profile=profile,
    )
    resources_ports, resources = _resources(settings=settings, files=files, runstore=runstore, clock=clock)
```

with:

```python
    workflow_board = BoardModuleBoard(board, harness, files)
    resources_ports, resources = _resources(settings=settings, files=files, runstore=runstore, clock=clock)
    workflow_ports, workflow = _workflow(
        files=files, edges=edges, harness=harness, runstore=runstore, board=workflow_board, resources=resources,
    )
    runs_ports, runs = _runs(
        settings=settings, clock=clock, runstore=runstore, harness=harness, workflow=workflow, board=workflow_board,
        profile=profile,
    )
```

Replace the head of `_workflow` (lines 635-653) with:

```python
def _workflow(
    *,
    files: LocalFiles,
    edges: Edges,
    harness: HarnessController,
    runstore: RunstoreController,
    board: BoardModuleBoard,
    resources: ResourcesController,
) -> tuple[WorkflowPorts, WorkflowController]:
    clock = edges.clock
    git = edges.git
    ports = WorkflowPorts(
        files=DiskFiles(files),
        lock=HarnessRepositoryLock(harness),
        journal=RunstoreJournal(runstore),
        recorded=RunstoreRecordedRuns(runstore),
        roles=PackagedRoleFiles(files),
        dispatch_files=LocalDispatchFiles(files),
        launcher=HarnessLauncher(harness),
        logs=LocalSuiteLogs(files),
        board=board,
        repo_docs=LocalRepoDocReader(files),
        scratch=TempScratch(),
        engine=PygentsEngine(),
        slots=ResourcesStepSlots(resources),
    )
```

Everything after `ports = WorkflowPorts(...)` in `_workflow` stays as it is. `ResourcesController` is already
imported (line 105). `_resources` reads only `settings`, `files`, `runstore` and `clock`, so building it earlier
changes no behavior.

- [ ] **Step 9: Run the service tests to verify they pass**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/application/services/test_slot_wait.py`
Expected: `10 passed` (seven test functions; three of them have two rows).

If `test_a_withheld_step_polls_every_five_seconds_until_the_limit_rises` sees a different count of sleeps, do not
change the expected `[5.0] * 9` to match: read `SamplerService` (`unlit/modules/resources/application/services/sampler_service.py`)
and the control law and find which of the timeline facts in this task's preamble is wrong, then report it.

- [ ] **Step 10: Run the touch-point tests**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/application/logic/test_slot_wait.py tests/modules/workflow/adapters/test_resources_step_slots.py tests/acceptance/test_edges.py`
Expected: all pass.

- [ ] **Step 11: Lint and architecture**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: `OK: no violations`, and no new finding under `enforcement`. If ruff reports `I001` (import order) on a
new file, run `uv run ruff check --fix <that file>` and check again. If `xarch` names `SlotWaitService` under
`dead-code` (the probe while planning said it does not), report the finding and stop: do not invent a caller.

- [ ] **Step 12: Stage, check the size, commit**

```bash
git add tests/modules/workflow/application/services/governed_host.py \
        tests/modules/workflow/application/services/test_slot_wait.py \
        unlit/modules/workflow/application/services/slot_wait.py \
        unlit/bootstrap/ports.py unlit/bootstrap/app.py
git diff --cached --stat HEAD~1 -- unlit tests
```

Expected: the total over both tasks (`HEAD~1` is the commit before Task 1) is about 330 lines (327 added and 3 removed
in the dry run while planning).

```bash
git commit -m "feat(workflow): a step waits for its slot, says so and ends the wait on a stop" -m "The workflow tests may not import the resources contract or its test helpers (xarch), so the busy slot is a second app's claim through its slots port, counting reads a withheld claim's running count, and the host files are copied into governed_host.py. Beyond the spec's list: a free slot with a stop already asked, an interrupt in the block, and a claim that cannot be decided (a broken machine file, an unknown class)."
```

---

## Self-review against the spec

**1. Spec coverage.**

| Spec | Where |
|---|---|
| §1 step limit, first line | line 1 of this plan; Global Constraints; every run step names only the allowed tests |
| §4.1 `SLOT_POLL`, `SLOT_INTERRUPTED_DETAIL`, `slot_waiting_detail` | Task 1 |
| §4.2 claim, record every change in order at the seat | Task 2 service `_claim`; `test_each_limit_change_is_recorded_on_the_run` |
| §4.2 granted (hold 0 included), `waiting(None)` once after a wait | `_claim`; `test_a_withheld_step_...` (`[WITHHELD, None]`), `test_with_the_governor_off_...` (hold 0, nothing said) |
| §4.2 withheld: detail only when changed, stop asked before the sleep, sleep `SLOT_POLL` | `_claim`; `test_a_withheld_step_...` (nine sleeps, one detail), `test_a_stop_ends_the_wait` |
| §4.2 release once after the block, by any exception; hold 0 never released | `holding`'s `finally`; `test_the_block_raising_still_gives_the_slot_back`, `test_with_the_governor_off_...` |
| §4.2 errors: claim errors propagate, stop raises `SlotWaitInterrupted`, notices refusal ignored, `stop=None` never asked | `test_a_claim_that_cannot_be_decided_fails_before_any_wait`, `test_a_stop_ends_the_wait`, `test_a_withheld_step_...` (no run held), all `stop=None` tests |
| §4.2 no thread, no queue | the service has none |
| §4.3 `WorkflowPorts.slots`, docstring, resources built before workflow | Task 2 Steps 7-8 |
| §4.3 service not built in `app.py` | Task 2; probe result under "Where the code wins" |
| §5.1 the three unit tests | Task 1 Step 2 |
| §5.2 tests 1-6 | Task 2 Step 3, same names; counting and the busy claim adapted as "Where the code wins" item 1 says; test 1 gains a row with a stop already asked |
| §5.2 first failure `ModuleNotFoundError: ...services.slot_wait` | Task 2 Step 4 |
| §7 commit message | Task 2 Step 12 |

No gap.

**2. Placeholder scan.** No "TBD", "similar to", or step without its code.

**3. Type consistency.** `slot_waiting_detail(kind, answer)`, `SLOT_POLL`, `SLOT_INTERRUPTED_DETAIL` match between
Task 1 and Task 2; `SlotWaitService(slots, notices, sleeper)` and `holding(kind, seat, *, ceiling, stop, waiting)`
match the spec and every test call; `WorkflowPorts.slots` is read by `service()` in the test.

**4. Review Focus.** Five lines, each with its test in Task 2.
<!-- task-pipeline: validated -->
