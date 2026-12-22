STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# 8.5 workflow: a heavy step holds a gate slot — design spec

Card `a7b7d436`, milestone M08 (re-cut). Parent design spec:
`docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` on branch `docs/m08-recut-spec`
(read with `git show docs/m08-recut-spec:<path>`). Parent plan:
`docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md` on the same branch: Global Constraints (lines 20-42),
Review Focus item 4 (line 52-53) and Task 8.5 (lines 918-945).

## 1. Step limit rule (read first)

In every step of this card (spec, plan, implement, review) never run the whole suite (no `uv run pytest -q -n 4`) and
never a whole folder such as `tests/` or `tests/modules`. A step has a 30-minute limit, and the whole suite, with the
run's temp folder on disk, does not fit in it. Steps of two earlier milestones were stopped for this. Run only:

- `uv run pytest -q tests/modules/workflow/application/services/test_step_runner.py`
- `uv run pytest -q tests/modules/workflow/adapters/test_workflow_compiler.py`
- `uv run pytest -q tests/modules/workflow/application/test_walk_task.py`
- `uv run pytest -q tests/modules/workflow/application/test_walk_resume.py tests/modules/workflow/application/services/test_walk_service.py tests/modules/workflow/application/test_wired.py`
  (other users of `tests/modules/workflow/application/wired.py::walk_service`, whose `steps` factory this card changes)
- `uv run ruff check`
- `uv run xarch check --strict`

The run's own verify step runs the full gate after review. The reviewer does not run the suite either. The plan must
open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

Implement and review obey that line even where a methodology text says to run the project's whole suite.

## 2. Goal

A deterministic step marked `heavy` (today `run_suite` and `run_commands`, card 8.4) holds one governor slot of the
class `gate` while its step function runs, and only then. A light step takes no slot. While the slot is withheld the
phase says so on the run and waits; a pause or cancel ends that wait, the walk parks before that step, and the resume
runs the step again. The slot is always given back when the step ends, normally or by an error.

## 3. Inherited constraints

- Parent spec 8.1 (lines 190-199): the class `gate` is held by one suite: the steps `run_suite` and `run_commands`
  (and the verifications outside a walk, card 8.6, out of scope here).
- Parent spec 9.1 (lines 387-410): a slot is a held `flock` on `<data dir>/governor/slots/<class>/<n>.lock`, `n` from
  1; the number running is the number of files held; a claim grants when `running < limit`, the admission check passes
  and this process holds fewer than the project's ceiling. This card adds that ceiling for gates as
  `StepSettings.gates_max`; `None` leaves only the machine's limit.
- Parent spec 9.2 (lines 412-419): a withheld step's phase is written `started` with the detail
  `waiting for a <class> slot: <running> running, limit <limit> (<reason>)`; it asks again every 5 s through the
  sleeper, asking the stop before each sleep; a pause or cancel records `started` with
  `slot wait interrupted by a stop request`, and the walk parks before that phase; on the grant the detail is cleared.
  All of this is `SlotWaitService.holding` (card 8.2); this card supplies the seat, the ceiling, the stop and the
  `waiting` callback.
- Parent plan Task 8.5 (lines 918-945): the interface of section 4 and the tests of section 5.
- Parent plan Global Constraints (lines 20-42): tests fake only the edges (the `claude` CLI and other processes, git,
  the clock, sleeping, ids); `/proc` and `/sys` are files under `Settings.host_root` written by the test; no new
  `Fake*` class; no edit of `architecture/unlit/unlit.yaml`, the guards or `tests/architecture/`; nothing under
  `tests/scenario/`; no workflow digest change; `SCHEMA_VERSION` stays 1; temporary files only through `tempfile`,
  `tmp_path` or the sandbox of `tests/fakes/edges.py`; no test asserts on the wall clock; at most about 300 changed
  lines of code and tests (split rather than exceed 500).
- Project rules (`CLAUDE.md`): no `#` comments in `unlit/` or `tests/`; docstrings state the contract only; each
  touched docstring is updated to the new contract.

## 4. Behavior

### 4.1 `StepSettings.gates_max` — `unlit/modules/workflow/domain/step_run.py`

`StepSettings` (frozen dataclass) gains a last field `gates_max: int | None = None`: the most gate slots this step
runner's process may hold at once; `None` leaves the limit to the machine's governor. The class docstring names it.
Nothing in this card sets it to anything but the default outside the tests (card 8.8 does).

### 4.2 `StepRunnerService` — `unlit/modules/workflow/application/services/step_runner.py`

- The constructor takes a new required keyword `slots: SlotWaitService` (no default: a caller that does not wire it
  fails at construction) and an optional keyword `stop: StopCheck | None = None`.
- For a phase with `phase.heavy` true, **only** the call `phase.run(**kwargs)` runs inside

  ```
  self._slots.holding(
      "gate",
      Seat(story_id=settings.story_id, card_id=settings.subtask.card_id, phase=phase.name),
      ceiling=settings.gates_max,
      stop=self._stop,
      waiting=<records the phase `started`, with the phase's own `started_at`, no end, and the detail given>,
  )
  ```

  The argument binding and the attempt folder (`log_dir`) are made before the claim; the result check, the gates and
  the `when` predicate run after the slot is given back. `started_at` is the one `run` read for the first `started`
  record; the clock is not read again for it.
- A phase with `phase.heavy` false calls `phase.run(**kwargs)` directly: no claim, no slot file, no folder
  `governor/slots/gate` is made.
- Observable order for a withheld heavy step: phase `started` (no detail) → `started` with the waiting detail (once per
  distinct detail) → `started` with no detail (on the grant) → the step function runs → `done` or `failed`.
- A free slot: nothing extra recorded, nothing slept, the stop not asked.
- **Stop during the wait.** `holding` records, through `waiting`, `SLOT_INTERRUPTED_DETAIL` and raises
  `SlotWaitInterrupted(phase.name)`. `run` lets it propagate (as it lets `JournalBusy` propagate today): the phase is
  not recorded `failed`, the step function is not called, no outcome is returned, nothing more is recorded.
- **Cancellation.** `waiting` records through `_record`, which checks `cancelled` first; once cancelled, the callback
  raises `WalkCancelled`, which propagates out of `holding` with nothing held.
- **A failing step.** Any exception out of the step function propagates out of `holding` after the slot is given back;
  `run` records `failed` with `"<class>: <text>"` as today.
- **A claim error.** `SlotsRefused` (an undecidable claim, e.g. a broken machine file) propagates out of `holding` with
  the step not called; `run` records `failed` with `"SlotsRefused: <text>"` as for any other `Exception`.
- The `run` docstring states this contract (heavy step holds a `gate` slot under `settings.gates_max`; the waiting
  records; the interrupted wait raises `SlotWaitInterrupted` with nothing more recorded; light steps take none).

### 4.3 `WalkService` — `unlit/modules/workflow/application/services/walk_service.py`

The constructor's `steps` becomes `Callable[[StepSettings, StopCheck | None], StepRunnerService]`. The walk builds its
step runner with `self._steps(StepSettings(cmd.story_id, cmd.subtask, cmd.run), cmd.stop)`: the walk's own stop, so a
pause or cancel of the walk ends a step's slot wait. A walk with no stop passes `None` (the wait is then never
interrupted by a stop). The touched docstrings name this.

### 4.4 `step_phase` — `unlit/modules/workflow/adapters/workflow_compiler.py`

`step_phase` catches `LimitWaitInterrupted` (which covers `SlotWaitInterrupted`, its subclass) around the
`ThreadBridge.call_step(deps.steps.run, ...)` call and yields `compiled.turn_for(phase, loop, deps.turn_allowance)`,
then returns: the same turn is queued again, no warnings are added, nothing escalates, as `agent_phase` does today.
The engine then parks the walk before that phase because the stop is set, and a resume starts with that turn. The
`step_phase` docstring states it. Any other exception keeps today's behavior.

### 4.5 Wiring — `unlit/bootstrap/app.py`

The `steps` factory in `_workflow` becomes `steps(settings, stop)` and passes `slots=slot_wait` (the
`SlotWaitService` already built there) and `stop=stop` to `StepRunnerService`. `gates_max` stays `None`. With the
governor off, `ports.slots` grants a hold of `0` at once and a run behaves as before.

### 4.6 Test helpers

- `tests/modules/workflow/application/wired.py::walk_service`: its `steps` factory takes `(settings, stop)` and passes
  `slots=slot_wait, stop=stop`; the docstring says its step runners hold gate slots through the same
  `SlotWaitService`.
- `tests/modules/workflow/application/services/test_step_runner.py::a_rig` passes
  `slots=SlotWaitService(ports.slots, ports.journal, w.fakes.sleeper)` and gains keywords `governed: str | None = None`
  (passed to `wired()`), `stop: StopCheck | None = None` and `settings` overrides as needed (`gates_max`). A heavy
  variant of `verify_step` builds `Step("verify", suite.run_suite, gates=(verification_passed_gate,), heavy=True)`.
- A busy gate is held by a second governed app over the same fakes, as `busy_gate` in `test_slot_wait.py` does
  (`wired_app(w.fakes, governed=True).ports.workflow.slots.claim("gate", None)`), released with
  `.slots.release(hold)`. No stand-in for the governor.

## 5. Tests

The first failure, once the rig passes `slots=`, is
`TypeError: StepRunnerService.__init__() got an unexpected keyword argument 'slots'`.

In `tests/modules/workflow/application/services/test_step_runner.py` — use-case tier (`xarch where` places
`application/services` tests there): the real step runner over the real wired app, the real `resources` module, the
real slot files and journal; only edges are faked (command runner, clock, sleeper). *Why this tier:* the hold is only
visible through the real slot files the real governor counts, and the records through the real run journal.

1. `test_a_heavy_step_takes_a_gate_slot_and_gives_it_back` — governed `fixed(2, 1)`, the heavy verify step over green
   commands. The outcome is `ok`; afterwards the file `governor/slots/gate/1.lock` exists under the sandbox's data
   folder and `App.resources.show(ShowResources()).view["running"]["gate"] == 0`; nothing slept; phase rows are
   `started`, `done` with no detail.
2. `test_a_light_step_takes_none` — governed `fixed(2, 1)`, a light step (`heavy=False`, e.g. the existing verify step
   or `logging_step`). The outcome is `ok`; no folder `governor/slots/gate` exists under the data folder.
3. `test_a_withheld_suite_waits_and_the_phase_says_so` — governed `adaptive()`, the only gate slot held by the test's
   second app. Phase rows in order: `("verify", "started", None)`, `("verify", "started",
   "waiting for a gate slot: 1 running, limit 1 (limit)")`, `("verify", "started", None)`, `("verify", "done", None)`.
   The sleeper slept `[5.0] * 9` (the adaptive limit rises to 2, as in `test_slot_wait.py`), and the suite's command
   ran once, after the sleeps (no command recorded by the command fake before the last sleep).
4. `test_a_stop_during_the_wait_records_the_interruption_and_raises` — governed `fixed(1, 1)`, the only gate slot held
   by the second app, a `StopSignal` already triggered. `run` raises `SlotWaitInterrupted` with `phase == "verify"`;
   the command fake ran nothing; nothing slept; phase rows are `started` (no detail), `started` with
   `SLOT_INTERRUPTED_DETAIL`, and no `failed` or `done` row.

In `tests/modules/workflow/adapters/test_workflow_compiler.py` — adapter tier: the compiled workflow on the real
engine with `StubSteps`, the existing stub of this file (not a new `Fake*`). *Why:* the re-queue is the compiler's
own logic, which needs no governor.

5. `test_a_step_whose_slot_wait_was_interrupted_is_queued_again` — a workflow whose step `a` answers
   `[SlotWaitInterrupted("a"), StepOutcome(ok=True, result={...})]`, modeled on the agent test with
   `LimitWaitInterrupted` (around line 824). The step is called twice with the same loop, the walk does not escalate,
   no warning is added, and the second run's result is pooled and the walk goes on.

In `tests/modules/workflow/application/test_walk_task.py` — use-case tier over the real controller, real declared
`task` workflow (whose `verify` is `run_suite`, heavy), real governor. *Why:* only the full walk shows park-then-resume
through the checkpoint.

6. `test_a_pause_while_verify_waits_for_a_slot_parks_before_verify_and_the_resume_runs_it` — `tasking(governed=
   fixed(4, 1), sleeper=StoppingSleeper(stop))`, the only gate slot held by a second governed app over `w.fakes`. The
   walk ends `stopped` with `before_phase == "verify"` and detail `stopped before verify`; the checkpoint reason is
   `parked` and its turn phase `verify`; the suite's commands did not run. Then the test releases the held slot and
   walks again with `resume_from=saved(w)` and no stop: the walk ends `done`, `resumed_at == "verify"`, and the suite
   ran. The card calls this a "row"; it is its own test function because the parametrized `test_walk_task_stops` has no
   resume step. If the plan finds it fits as a row plus a resume assertion without changing the other rows' meaning,
   the row id is exactly `a pause while verify waits for a slot parks before verify, and the resume runs it`.

No existing test is renamed or removed, so no row of `docs/project/engine-test-map/` changes. Existing tests keep
passing unchanged: the default rigs are ungoverned, where every claim is a hold of `0` at once.

## 6. Review focus for the planner

1. Parent Review Focus 4 (a pause while a suite waits): proven by test 6; the plan must not let `run`'s
   `except Exception` swallow `SlotWaitInterrupted` into a `failed` record (test 4 pins it).
2. A step that raises after the slot was granted: the slot must be given back (the next claim granted); add a case in
   the plan to test 1's file if lines allow (`run_commands` with a command fake that raises).
3. `stop=None` in a walk without a stop: the wait never ends by a stop; no `AttributeError` on `None`.
4. Light steps between heavy ones (`worktree`, `docs_commit`) never touch the governor (test 2).
5. A cancelled walk during the wait raises `WalkCancelled` from `waiting`, not a `failed` record.

## 7. Out of scope

- Verifications outside a walk (merged base, integrated branch): card 8.6.
- Setting `gates_max` (or `agents_max`) from the profile or repository: cards 8.7, 8.8.
- Running commands under `nice` and step cost: cards 9.1-9.3.
- `check.commands` (parent spec question 12).
- Any change to `SlotWaitService`, the `resources` module, events or `unlit status`.
- `JournalBusy` handling in `step_phase` (none today; left as is).

## 8. Size

About 300 changed lines (code ~60, tests ~240). If the tests push past that, the plan moves test 6 to a follow-up card
rather than exceed 500, as the card allows.

---

# 8.5 workflow: a heavy step holds a gate slot Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A deterministic step marked `heavy` calls its step function only while it holds a governor `gate` slot; a pause or cancel ends the wait, the walk parks before that step and the resume runs it.

**Architecture:** `StepRunnerService` gets the `SlotWaitService` (card 8.2) and the walk's stop, and wraps only `phase.run(**kwargs)` of a heavy phase in `SlotWaitService.holding("gate", ...)`. `step_phase` in the compiler re-queues the same turn on `LimitWaitInterrupted`, as `agent_phase` already does. `WalkService` builds each step runner with `cmd.stop`; `bootstrap/app.py` and the test helper `wired.py::walk_service` wire both.

**Tech Stack:** Python 3.13, pytest, the project's `pygents` engine, the `resources` governor's real slot files (`flock`), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/8-5-workflow-a-heavy-a7b7d436.md` (reproduced above).

## Global Constraints

- STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
- Run only: `uv run pytest -q tests/modules/workflow/application/services/test_step_runner.py`, `uv run pytest -q tests/modules/workflow/adapters/test_workflow_compiler.py`, `uv run pytest -q tests/modules/workflow/application/test_walk_task.py`, `uv run pytest -q tests/modules/workflow/application/test_walk_resume.py tests/modules/workflow/application/services/test_walk_service.py tests/modules/workflow/application/test_wired.py`, `uv run ruff check`, `uv run xarch check --strict`.
- A card changes at most about 300 lines of code and tests; split it rather than exceed 500.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only; each touched docstring is updated to the new contract.
- Tests run real code and fake only the edges: the `claude` CLI and other processes, `git`, the clock, sleeping, ids. `/proc` and `/sys` are files under `Settings.host_root`, written by the test into its sandbox. No `Fake*` class is added.
- `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/` are not edited. Nothing under `tests/scenario/` is edited. No workflow digest changes. `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile` or `tmp_path` / the sandbox of `tests/fakes/edges.py`.
- No test asserts on the wall clock; only `wait_until` (`tests/modules/runstore/wait.py`) waits on a deadline.
- No existing test is renamed or removed, so no row of `docs/project/engine-test-map/` changes.
- `SLOT_POLL = 5.0` (unchanged; owned by `unlit/modules/workflow/application/logic/slot_wait.py`).
- Line length is 140 (`ruff.toml`).
- Never run `git stash` bare; never `pkill`/`killall`; stop a stuck test with `timeout`.

**Deviation from the spec, decided by the planner:** the spec's test 1 reads `App.resources.show(ShowResources()).view["running"]["gate"]`. `uv run xarch where tests/modules/workflow/application/services/test_step_runner.py` says this file may import only the workflow module's own layers, `kernel/` and `bootstrap/`, not `unlit.modules.resources.contract`. The plan proves "the slot was given back" the way `test_slot_wait.py` does: a gate claim through the same app's `ports.workflow.slots` is granted under a gate limit of 1 (`gates_free(rig)`).

## Review Focus

1. **A pause while a suite waits for a slot** (parent Review Focus 4): the walk must park before `verify` and the resume must run it; `run`'s `except Exception` must not turn `SlotWaitInterrupted` into a `failed` record. Pinned by Task 1 `test_a_stop_during_the_wait_records_the_interruption_and_raises` and Task 3 `test_a_pause_while_verify_waits_for_a_slot_parks_before_verify_and_the_resume_runs_it`.
2. **A heavy step that raises after the slot was granted**: the slot must be given back, so the next claim is granted, and the phase recorded `failed`. Pinned by Task 1 `test_a_heavy_step_that_raises_gives_its_slot_back_and_is_recorded_failed`.
3. **A cancelled walk during the wait**: `waiting` raises `WalkCancelled`, which must propagate with nothing more recorded and no step call, not a `failed` record. Pinned by Task 1 `test_a_cancel_during_the_wait_raises_and_records_nothing_more`.
4. **A broken machine file** (`gates_max = "two"`): the heavy step must fail with `SlotsRefused: ...` naming the key, and not run ungoverned. Pinned by Task 1 `test_a_heavy_step_whose_claim_cannot_be_decided_fails_unrun`.
5. **The step runner's own ceiling** (`StepSettings.gates_max`): a claim the machine would grant must be withheld once this process holds `gates_max` gate slots. Pinned by the `the step runner's gates_max` row of Task 1 `test_a_stop_during_the_wait_records_the_interruption_and_raises`.

Light steps between heavy ones (`worktree`, `docs_commit`) never touching the governor is pinned by Task 1 `test_a_light_step_takes_none`; a walk without a stop (`stop=None`) is exercised by every existing walk test and by Task 3's resume, which runs with no stop.

---

### Task 1: a heavy step holds a gate slot in `StepRunnerService`

**Files:**
- Modify: `unlit/modules/workflow/domain/step_run.py` (class `StepSettings`, lines 28-36)
- Modify: `unlit/modules/workflow/application/services/step_runner.py` (imports lines 1-17, `__init__` lines 23-38, `run` lines 40-75, `_judge` lines 100-120)
- Modify: `unlit/bootstrap/app.py` (the `steps` factory, lines 697-701)
- Modify: `tests/modules/workflow/application/wired.py` (`walk_service`, lines 252-281)
- Test: `tests/modules/workflow/application/services/test_step_runner.py`

**Interfaces:**
- Consumes: `SlotWaitService.holding(kind: str, seat: Seat, *, ceiling: int | None, stop: StopCheck | None, waiting: Callable[[str | None], None])` (context manager, `unlit/modules/workflow/application/services/slot_wait.py`); `Seat(*, attempt=None, phase, card_id, story_id)` (`unlit/modules/workflow/domain/slots.py`); `SlotWaitInterrupted(phase)` and `SlotsRefused` (`unlit/modules/workflow/domain/errors.py`); `Step.heavy: bool` (card 8.4).
- Produces: `StepSettings(story_id, subtask, run, gates_max: int | None = None)`; `StepRunnerService(*, journal, attempts, gates, clock, settings, slots: SlotWaitService, cancelled: Callable[[], bool] | None = None, stop: StopCheck | None = None)`. `StepRunnerService.run` raises `SlotWaitInterrupted` (a `LimitWaitInterrupted`) when a stop ends a heavy step's slot wait. Task 2 and Task 3 rely on these names.

- [ ] **Step 1: Update the rig and its imports in `tests/modules/workflow/application/services/test_step_runner.py`**

Replace the import block (lines 3-25) with:

```python
from collections.abc import Iterator
from contextlib import ExitStack
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from functools import partial
from pathlib import Path

import pytest

from tests.fakes.edges import DATA, wired_app
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_sleeper import FakeSleeper
from tests.modules.workflow.application.services.governed_host import BROKEN, adaptive, fixed
from tests.modules.workflow.application.wired import WT, Wired, running, wired
from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.application.logic.gates import verification_passed_gate
from unlit.modules.workflow.application.logic.slot_wait import SLOT_INTERRUPTED_DETAIL
from unlit.modules.workflow.application.services.attempt_service import AttemptService
from unlit.modules.workflow.application.services.gate_evaluation import GateEvaluationService
from unlit.modules.workflow.application.services.slot_wait import SlotWaitService
from unlit.modules.workflow.application.services.step_runner import StepRunnerService
from unlit.modules.workflow.application.services.verify import VerifyService
from unlit.modules.workflow.domain.command_result import CommandResult
from unlit.modules.workflow.domain.errors import EngineError, JournalBusy, SlotWaitInterrupted, WalkCancelled
from unlit.modules.workflow.domain.journal import PhaseRecord
from unlit.modules.workflow.domain.phases import Step
from unlit.modules.workflow.domain.step_run import RunPlace, StepSettings
from unlit.modules.workflow.domain.subtask_summary import SubtaskSummary
```

Replace `a_rig` (lines 72-84) with:

```python
def a_rig(stack, *, run=True, folders=(), files=None, cancelled=None, commands=(), governed=None, stop=None,
          gates_max=None, sleeper=None):
    w = wired(now=FIXED, folders=[WT], commands=commands, governed=governed, sleeper=sleeper)
    place = stack.enter_context(running(w, RUN_ID))
    for each in folders:
        (place.folder / each).mkdir(parents=True)
    for each, data in (files or {}).items():
        (place.folder / each).parent.mkdir(parents=True, exist_ok=True)
        (place.folder / each).write_bytes(data)
    ports = w.app.ports.workflow
    clock = FakeClock(FIXED)
    runner = StepRunnerService(journal=ports.journal, attempts=AttemptService(ports.dispatch_files),
                               gates=GateEvaluationService(), clock=clock,
                               settings=StepSettings(STORY_ID, SUBTASK, place if run else None, gates_max),
                               slots=SlotWaitService(ports.slots, ports.journal, w.fakes.sleeper),
                               cancelled=cancelled, stop=stop)
    return Rig(runner, w, clock, place)
```

(`wired(sleeper=None)` keeps the edges' own sleeper, bound to the edges' clock; `wired(governed=None)` leaves the governor off, so every existing test keeps its behavior: each claim is a hold of `0` at once.)

- [ ] **Step 2: Run the file to see the first failure**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_step_runner.py -x`
Expected: FAIL in the first test with `TypeError: StepRunnerService.__init__() got an unexpected keyword argument 'slots'` (or `StepSettings.__init__() takes 4 positional arguments but 5 were given` first; either is the expected RED).

- [ ] **Step 3: Add `gates_max` to `StepSettings`**

In `unlit/modules/workflow/domain/step_run.py`, replace the class `StepSettings` with:

```python
@dataclass(frozen=True)
class StepSettings:
    """What a step runner is bound to: the story, the subtask, the run, `None` when the walk has no run (then a step
    gets neither an attempt folder nor a run id), and `gates_max`, the most `gate` slots the step runner's process may
    hold at once, `None` leaving the limit to the machine's governor."""

    story_id: str
    subtask: SubtaskFacts
    run: RunPlace | None
    gates_max: int | None = None
```

- [ ] **Step 4: Give `StepRunnerService` the slot wait and the stop, and hold a gate slot around a heavy step**

In `unlit/modules/workflow/application/services/step_runner.py`:

Replace the imports from the project (the block starting `from unlit.kernel.time import Clock`) with:

```python
from unlit.kernel.time import Clock
from unlit.modules.workflow.application.logic.binding import bind_arguments, gate_values
from unlit.modules.workflow.application.logic.engine_arguments import with_engine_value
from unlit.modules.workflow.application.ports.step_journal import StepJournal
from unlit.modules.workflow.application.ports.stop_check import StopCheck
from unlit.modules.workflow.application.services.attempt_service import AttemptService
from unlit.modules.workflow.application.services.gate_evaluation import GateEvaluationService
from unlit.modules.workflow.application.services.slot_wait import SlotWaitService
from unlit.modules.workflow.domain.errors import EngineError, JournalBusy, SlotWaitInterrupted, WalkCancelled
from unlit.modules.workflow.domain.journal import PhaseRecord, PhaseStatus
from unlit.modules.workflow.domain.phases import Step
from unlit.modules.workflow.domain.slots import Seat
from unlit.modules.workflow.domain.step_run import LOG_DIR_PARAMETER, RUN_ID_PARAMETER, StepOutcome, StepSettings
from unlit.modules.workflow.domain.subtask_summary import SubtaskStatus, SubtaskSummary
```

Replace `__init__` with:

```python
    def __init__(
        self,
        *,
        journal: StepJournal,
        attempts: AttemptService,
        gates: GateEvaluationService,
        clock: Clock,
        settings: StepSettings,
        slots: SlotWaitService,
        cancelled: Callable[[], bool] | None = None,
        stop: StopCheck | None = None,
    ) -> None:
        self._journal = journal
        self._attempts = attempts
        self._gates = gates
        self._clock = clock
        self._settings = settings
        self._slots = slots
        self._cancelled = cancelled
        self._stop = stop
```

Replace the whole `run` method with:

```python
    def run(self, phase: Step, table: Mapping[str, Any]) -> StepOutcome:
        """Run `phase` once with arguments bound from `table`, judge it, record it and return the verdict.

        The phase is recorded `started` first (an error of that write propagates and the step is not called). The
        step's arguments are bound by name from `table` overlaid by `phase.args`; a step that declares `log_dir` gets a
        new attempt folder `<run folder>/<card>/<phase>.<n>` when there is a run, and a step that declares `run_id` gets
        the run's id; these win over `table` and `args`, and with no run the key is dropped so the step's default
        applies. No folder is made for a step that does not declare `log_dir`. A callable is named by its `__name__`,
        or its `repr` when it has none.

        A phase marked `heavy` calls its step only while it holds a `gate` slot through the constructor's `slots`, at
        most `settings.gates_max` of them in this process (`None`: the machine's limit alone); its arguments and its
        attempt folder are made before the claim, and the result check, the gates and `when` run after the slot is
        given back, which it is however the step ends. While the slot is withheld the phase is recorded `started` again,
        with its first `started_at`, no end and the wait's detail, once per new detail, then with no detail on the
        grant; a free slot records nothing more, sleeps not and asks no stop. When the constructor's `stop` is asked
        during that wait, the phase is recorded `started` with `SLOT_INTERRUPTED_DETAIL` and `SlotWaitInterrupted`
        propagates: the step is not called and nothing more is recorded. With no `stop` the wait is never ended by one.
        A phase not marked `heavy` claims no slot.

        The step must return a mapping; its gates are then run over `table` with the result under `result` and the
        phase's name. When the gates pass and both `when` and `skip_to` are set, `when` is bound the same way and called:
        a truthy answer gives `skip_to`. A passing phase is recorded `done` and returns `ok` with the result, the gate
        warnings and `skip_to`. A failing gate records `failed` with its message, and its outcome alone has `gate_failed`
        set. Any other `Exception` (a binding error, a non-mapping result, an attempt folder that cannot be made, a
        slot claim the governor cannot decide (`SlotsRefused`), the step's own error, a broken gate's error, the
        predicate's error) records `failed` with `"<class>: <text>"`. A failed outcome carries `detail` and the warnings
        gathered before the failure. A `JournalBusy` raised by the step, a gate or the predicate, and a `BaseException`
        that is not an `Exception`, propagate with nothing more recorded; so does an error of the `done` or `failed`
        write. When `cancelled` (the constructor's) answers `True`, `WalkCancelled` is raised instead of any write, a
        wait's record included, so a step abandoned by its caller records nothing more. The clock is read when the phase
        starts and when it ends. Whether a failure stops the walk is the caller's to decide.
        """
        started_at = self._clock.now()
        self._record(phase, "started", started_at, None, None)
        warnings: list[str] = []
        try:
            result, failure, skip_to = self._judge(phase, table, warnings, started_at)
        except (JournalBusy, SlotWaitInterrupted):
            raise
        except Exception as error:
            detail = f"{type(error).__name__}: {error}"
            self._record(phase, "failed", started_at, self._clock.now(), detail)
            return StepOutcome(ok=False, detail=detail, warnings=warnings)
        if failure is not None:
            self._record(phase, "failed", started_at, self._clock.now(), failure)
            return StepOutcome(ok=False, detail=failure, warnings=warnings, gate_failed=True)
        self._record(phase, "done", started_at, self._clock.now(), None)
        return StepOutcome(ok=True, result=result, warnings=warnings, skip_to=skip_to)
```

Replace `_judge` and add `_call` right after it:

```python
    def _judge(
        self, phase: Step, table: Mapping[str, Any], warnings: list[str], started_at: datetime
    ) -> tuple[Any, str | None, str | None]:
        label = _label(phase.run)
        kwargs = bind_arguments(phase.run, table, phase.args, phase=phase.name, function=label)
        kwargs = with_engine_value(phase.run, kwargs, LOG_DIR_PARAMETER, self._attempt_folder(phase))
        run = self._settings.run
        kwargs = with_engine_value(phase.run, kwargs, RUN_ID_PARAMETER, None if run is None else run.run_id)
        result = self._call(phase, kwargs, started_at)
        if not isinstance(result, Mapping):
            raise EngineError(
                f"returned {type(result).__name__}, but a deterministic phase must return a mapping: a gate or a later "
                "`when` would read anything else as closed and the run would branch wrongly",
                phase=phase.name,
                function=label,
            )
        values = gate_values(table, phase.name, result)
        verdict = self._gates.evaluate(phase, values, warnings)
        if verdict.kind == "fail":
            return result, verdict.detail["message"], None
        if verdict.kind == "broken":
            raise verdict.detail["error"]
        return result, None, _skip_target(phase, values)

    def _call(self, phase: Step, kwargs: Mapping[str, Any], started_at: datetime) -> Any:
        if not phase.heavy:
            return phase.run(**kwargs)
        settings = self._settings
        seat = Seat(story_id=settings.story_id, card_id=settings.subtask.card_id, phase=phase.name)

        def waiting(detail: str | None) -> None:
            self._record(phase, "started", started_at, None, detail)

        with self._slots.holding("gate", seat, ceiling=settings.gates_max, stop=self._stop, waiting=waiting):
            return phase.run(**kwargs)
```

- [ ] **Step 5: Wire the slot wait in `bootstrap/app.py` and in the test helper**

In `unlit/bootstrap/app.py`, replace the `steps` factory inside `_workflow` (lines 697-701) with:

```python
    def steps(settings: StepSettings) -> StepRunnerService:
        return StepRunnerService(
            journal=ports.journal, attempts=attempts, gates=gates, clock=clock, settings=settings,
            slots=slot_wait, cancelled=ThreadBridge.cancelled,
        )
```

In `tests/modules/workflow/application/wired.py`, in `walk_service`, replace the docstring's last sentence and the `steps` factory so the function reads:

```python
def walk_service(w: Wired) -> WalkService:
    """The walk service as `bootstrap/` builds it, over `w`'s workflow ports, its edge fakes and `declared_parts(w)`:
    it walks a subtask in a run held by `running(w)` as `w.workflow` does, but raises what the controller turns into
    results. Its agent and step runners are given no cancellation check, so a walk it runs is never cancelled;
    its agent runners and its step runners hold their slots through one `SlotWaitService` over `w`'s slots port,
    journal and sleeper."""
    ports, fakes = w.app.ports.workflow, w.fakes
    parts = declared_parts(w)
    attempts = AttemptService(ports.dispatch_files)
    gates = GateEvaluationService()
    slot_wait = SlotWaitService(ports.slots, ports.journal, fakes.sleeper)

    def agent_runner(settings: RunnerSettings, stop: StopSignal) -> AgentRunnerService:
        return AgentRunnerService(
            roles=ports.roles, launcher=ports.launcher, journal=ports.journal, attempts=attempts, gates=gates,
            clock=fakes.clock, settings=settings, sleeper=fakes.sleeper, stop=stop, recorded=ports.recorded,
            notices=ports.journal, slots=slot_wait,
        )

    def checkpoints(run: RunPlace) -> CheckpointService:
        return CheckpointService(
            journal=ports.journal, attempts=attempts, wall_clock=fakes.clock, run=run, recorded=ports.recorded
        )

    def steps(settings: StepSettings) -> StepRunnerService:
        return StepRunnerService(
            journal=ports.journal, attempts=attempts, gates=gates, clock=fakes.clock, settings=settings, slots=slot_wait
        )

    return WalkService(
        engine=ports.engine, workflows=parts.service, worktree=parts.worktree, files=ports.files,
        repo_docs=ports.repo_docs, agent_runner=agent_runner, checkpoints=checkpoints, steps=steps, clock=fakes.clock,
    )
```

- [ ] **Step 6: Run the existing tests; all pass again**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_step_runner.py`
Expected: PASS (every existing test; the rig is ungoverned and no existing step is heavy).

- [ ] **Step 7: Write the new tests (they pin the behavior of Step 4; Step 4 came first only because the rig cannot build without it)**

Add these helpers after `run_id_step` (before `test_a_clean_step_is_recorded_started_then_done`) in `tests/modules/workflow/application/services/test_step_runner.py`:

```python
GATE_SLOTS = DATA / "unlit" / "governor" / "slots" / "gate"
WITHHELD = "waiting for a gate slot: 1 running, limit 1 (limit)"
GREEN = [(["uv"], CommandResult(0, "1 passed\n", ""))]
SUITE = {"commands": ["uv run pytest"], "worktree": str(WT)}


class CountingSleeper(FakeSleeper):
    """A sleeper that notes, at each pause, how many calls `commands` had received; the test sets `clock` and
    `commands` once the rig is built."""

    def __init__(self) -> None:
        super().__init__()
        self.commands = FakeCommandRunner()
        self.ran: list[int] = []

    def sleep(self, seconds: float) -> None:
        super().sleep(seconds)
        self.ran.append(len(self.commands.calls))


def heavy_verify_step(rig):
    suite = VerifyService(rig.w.fakes.commands, rig.w.app.ports.workflow.logs)
    return Step("verify", suite.run_suite, gates=(verification_passed_gate,), heavy=True)


def gate_held_elsewhere(rig):
    """A second governed app over the rig's fakes (another controller on the same machine) holding one gate slot, and
    the hold it was granted."""
    other = wired_app(rig.w.fakes, governed=True)
    answer = other.ports.workflow.slots.claim("gate", None)
    assert answer.hold is not None
    return other, answer.hold


def gates_free(rig) -> bool:
    """Whether a gate claim through the rig's own app is granted now; a granted slot is given back at once."""
    slots = rig.w.app.ports.workflow.slots
    answer = slots.claim("gate", None)
    if answer.hold is None:
        return False
    slots.release(answer.hold)
    return True


def asked() -> StopSignal:
    stop = StopSignal()
    stop.trigger(STORY_ID)
    return stop
```

Add these tests at the end of the file:

```python
def test_a_heavy_step_takes_a_gate_slot_and_gives_it_back(stack):
    rig = a_rig(stack, governed=fixed(2, 1), commands=GREEN, stop=asked())

    outcome = rig.runner.run(heavy_verify_step(rig), SUITE)

    assert (outcome.ok, (GATE_SLOTS / "1.lock").exists(), gates_free(rig)) == (True, True, True)
    assert (phase_rows(rig), rig.w.fakes.sleeper.sleeps) == ([("verify", "started", None), ("verify", "done", None)], [])


def test_a_light_step_takes_none(stack):
    rig = a_rig(stack, governed=fixed(2, 1), commands=GREEN)

    outcome = rig.runner.run(verify_step(rig), SUITE)

    assert (outcome.ok, GATE_SLOTS.exists()) == (True, False)


def test_a_withheld_suite_waits_and_the_phase_says_so(stack):
    sleeper = CountingSleeper()
    rig = a_rig(stack, governed=adaptive(), commands=GREEN, sleeper=sleeper)
    sleeper.clock, sleeper.commands = rig.w.fakes.clock, rig.w.fakes.commands
    other, hold = gate_held_elsewhere(rig)

    outcome = rig.runner.run(heavy_verify_step(rig), SUITE)

    other.ports.workflow.slots.release(hold)
    assert outcome.ok is True
    assert phase_rows(rig) == [
        ("verify", "started", None), ("verify", "started", WITHHELD), ("verify", "started", None), ("verify", "done", None)]
    assert [record.started_at for record in phase_records(rig)] == [FIXED] * 4
    assert (sleeper.sleeps, sleeper.ran, len(rig.w.fakes.commands.calls)) == ([5.0] * 9, [0] * 9, 1)


@pytest.mark.parametrize("config, gates_max, elsewhere, detail", [
    pytest.param(fixed(1, 1), None, True, WITHHELD, id="the machine's limit"),
    pytest.param(fixed(2, 2), 1, False, "waiting for a gate slot: 1 running, limit 2 (project ceiling)",
                 id="the step runner's gates_max"),
])
def test_a_stop_during_the_wait_records_the_interruption_and_raises(stack, config, gates_max, elsewhere, detail):
    rig = a_rig(stack, governed=config, commands=GREEN, stop=asked(), gates_max=gates_max)
    holder = wired_app(rig.w.fakes, governed=True) if elsewhere else rig.w.app
    hold = holder.ports.workflow.slots.claim("gate", None).hold
    assert hold is not None

    with pytest.raises(SlotWaitInterrupted) as raised:
        rig.runner.run(heavy_verify_step(rig), SUITE)

    holder.ports.workflow.slots.release(hold)
    assert (raised.value.phase, rig.w.fakes.commands.calls, rig.w.fakes.sleeper.sleeps) == ("verify", [], [])
    assert phase_rows(rig) == [
        ("verify", "started", None), ("verify", "started", detail), ("verify", "started", SLOT_INTERRUPTED_DETAIL)]


def test_a_cancel_during_the_wait_raises_and_records_nothing_more(stack):
    answers = iter([False])
    rig = a_rig(stack, governed=fixed(2, 1), commands=GREEN, cancelled=lambda: next(answers, True))
    other, hold = gate_held_elsewhere(rig)

    with pytest.raises(WalkCancelled):
        rig.runner.run(heavy_verify_step(rig), SUITE)

    other.ports.workflow.slots.release(hold)
    assert (phase_rows(rig), rig.w.fakes.commands.calls, rig.w.fakes.sleeper.sleeps) == ([("verify", "started", None)], [], [])


def test_a_heavy_step_that_raises_gives_its_slot_back_and_is_recorded_failed(stack):
    rig = a_rig(stack, governed=fixed(2, 1))

    outcome = rig.runner.run(Step("verify", raising_step, heavy=True), {})

    assert (outcome.ok, outcome.detail, (GATE_SLOTS / "1.lock").exists(), gates_free(rig)) == (
        False, "RuntimeError: boom", True, True)
    assert phase_rows(rig) == [("verify", "started", None), ("verify", "failed", "RuntimeError: boom")]


def test_a_heavy_step_whose_claim_cannot_be_decided_fails_unrun(stack):
    called = []
    rig = a_rig(stack, governed=BROKEN)

    outcome = rig.runner.run(Step("verify", lambda: called.append(1) or {}, heavy=True), {})

    assert (outcome.ok, outcome.detail.startswith("SlotsRefused: "), "gates_max" in outcome.detail, called) == (
        False, True, True, [])
    assert phase_rows(rig)[-1][:2] == ("verify", "failed")
```

Notes for the implementer:
- `raising_step` is the module-level function already defined further down the file (`raise RuntimeError("boom")`); it is looked up when the test runs.
- `gates_free(rig)` itself writes `1.lock` when it claims, so `(GATE_SLOTS / "1.lock").exists()` must stay **before** `gates_free(rig)` inside the asserted tuple (tuples evaluate left to right).
- `[5.0] * 9` is the adaptive law's count from `test_slot_wait.py::test_a_withheld_step_polls_every_five_seconds_until_the_limit_rises` (the gate limit rises from 1 to 2 after nine polls). `CountingSleeper` must advance the edges' clock (`sleeper.clock = rig.w.fakes.clock`) or the adaptive limit never rises and the test loops: run it under `timeout`.
- In the `gates_max` row the holder is the rig's own app (same governor service, so "this process" holds one), which makes the machine grant but the step runner's ceiling of 1 withhold.

- [ ] **Step 8: Prove the new tests bite, then run them green**

Temporarily change `_call` to `if True: return phase.run(**kwargs)` as its first line and run:
`timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_step_runner.py -k "heavy or withheld or stop_during or cancel_during"`
Expected: FAIL in `test_a_heavy_step_takes_a_gate_slot_and_gives_it_back`, `test_a_withheld_suite_waits_and_the_phase_says_so`, both rows of `test_a_stop_during_the_wait_records_the_interruption_and_raises`, `test_a_cancel_during_the_wait_raises_and_records_nothing_more`, `test_a_heavy_step_that_raises_gives_its_slot_back_and_is_recorded_failed` and `test_a_heavy_step_whose_claim_cannot_be_decided_fails_unrun`. Revert the temporary line, then also try replacing `except (JournalBusy, SlotWaitInterrupted):` with `except JournalBusy:`: both rows of the stop test FAIL (a `failed` record, no raise). Revert.

Run: `timeout 600 uv run pytest -q tests/modules/workflow/application/services/test_step_runner.py`
Expected: PASS (all tests).

- [ ] **Step 9: Run the other users of `wired.py::walk_service`, ruff and xarch**

Run: `uv run pytest -q tests/modules/workflow/application/test_walk_resume.py tests/modules/workflow/application/services/test_walk_service.py tests/modules/workflow/application/test_wired.py`
Expected: PASS.
Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 10: Commit**

```bash
git add unlit/modules/workflow/domain/step_run.py unlit/modules/workflow/application/services/step_runner.py \
  unlit/bootstrap/app.py tests/modules/workflow/application/wired.py \
  tests/modules/workflow/application/services/test_step_runner.py
git commit -m "feat(workflow): a heavy step holds a gate slot while it runs"
```

---

### Task 2: `step_phase` queues a step whose slot wait was interrupted again

**Files:**
- Modify: `unlit/modules/workflow/adapters/workflow_compiler.py` (`step_phase`, lines 224-238)
- Test: `tests/modules/workflow/adapters/test_workflow_compiler.py`

**Interfaces:**
- Consumes: `SlotWaitInterrupted(phase)` (a `LimitWaitInterrupted`), raised by `StepRunnerService.run` (Task 1); `compiled.turn_for(phase, loop, allowance)`.
- Produces: a step turn interrupted by a stop is queued again with the same loop; Task 3's walk test relies on it to park before `verify`.

- [ ] **Step 1: Write the failing test**

In `tests/modules/workflow/adapters/test_workflow_compiler.py`, add `SlotWaitInterrupted,` to the import from `unlit.modules.workflow.domain.errors` (after `LimitWaitInterrupted,`), so it reads:

```python
from unlit.modules.workflow.domain.errors import (
    AgentPhaseFailed,
    EngineError,
    Escalated,
    JournalBusy,
    LimitWaitInterrupted,
    SlotWaitInterrupted,
    WorkflowError,
)
```

Add right after `test_an_interrupted_limit_wait_runs_the_same_turn_again`:

```python
def test_a_step_whose_slot_wait_was_interrupted_is_queued_again():
    workflow = Workflow(a_name(), (Step("a", noop, heavy=True), Step("b", noop)))
    steps = StubSteps(answers={"a": [SlotWaitInterrupted("a"), StepOutcome(ok=True, result={"a": 1})]})
    deps = a_run(workflow, steps=steps)

    agent = walk(deps)

    assert loops(steps) == [("a", 0), ("a", 0), ("b", 0)]
    assert (agent.context_pool.get("a").content, deps.warnings) == ({"a": 1}, [])
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest -q tests/modules/workflow/adapters/test_workflow_compiler.py -k slot_wait_was_interrupted`
Expected: FAIL: `SlotWaitInterrupted: phase 'a': the slot wait was interrupted by a stop` propagates out of `walk` (or the engine wraps it; either way not a pass).

- [ ] **Step 3: Catch it in `step_phase`**

In `unlit/modules/workflow/adapters/workflow_compiler.py`, inside `step_phase`, replace the docstring and the line `outcome = await ThreadBridge.call_step(deps.steps.run, {"phase": p, "table": table})` so the start of the function reads:

```python
        async def step_phase(phase: str, loop: int, pool: ContextPool):
            """Run the step `phase` through the run's step runner; pool its result and queue the next turn.

            A gate failure with a loop left goes back to the step's `on_fail` with feedback; any other failure escalates,
            or warns when the step is best effort. The turn after a passing step that is in `fresh_loop_after` starts at
            loop 0. A step whose slot wait a stop interrupted (`LimitWaitInterrupted`) queues the same turn again, with
            the same loop, adding no warning and no context, so a stopped walk parks before it and a resume runs it.
            """
            deps = WorkflowCompiler._enter(phase)
            compiled = deps.compiled or own["compiled"]
            if deps.steps is None:
                raise EngineError("is a deterministic phase, but no step runner was injected", phase=phase)
            deps.take_adoption(phase, loop)
            p = deps.workflow.phase(phase)
            table = PoolCodec.binding_table(pool, ContextQueue(limit=1), phase)
            try:
                outcome = await ThreadBridge.call_step(deps.steps.run, {"phase": p, "table": table})
            except LimitWaitInterrupted:
                yield compiled.turn_for(phase, loop, deps.turn_allowance)
                return
            deps.warnings.extend(outcome.warnings)
```

(The rest of `step_phase`, from `next_loop = loop` on, is unchanged. `LimitWaitInterrupted` is already imported in this file.)

- [ ] **Step 4: Run the compiler tests**

Run: `uv run pytest -q tests/modules/workflow/adapters/test_workflow_compiler.py`
Expected: PASS (all, the new one included).
Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/workflow/adapters/workflow_compiler.py tests/modules/workflow/adapters/test_workflow_compiler.py
git commit -m "feat(workflow): a step whose slot wait a stop ended is queued again"
```

---

### Task 3: the walk's stop ends a step's slot wait; park before `verify`, resume runs it

**Files:**
- Modify: `unlit/modules/workflow/application/services/walk_service.py` (`__init__` `steps` parameter line 64, `walk` docstring line 93, `_deps` line 218)
- Modify: `unlit/bootstrap/app.py` (the `steps` factory, as left by Task 1)
- Modify: `tests/modules/workflow/application/wired.py` (the `steps` factory in `walk_service`, as left by Task 1)
- Test: `tests/modules/workflow/application/test_walk_task.py`

**Interfaces:**
- Consumes: `StepRunnerService(..., slots=..., stop: StopCheck | None)` (Task 1); `step_phase`'s re-queue (Task 2); `WalkSubtask.stop: StopSignal | None`.
- Produces: `WalkService(..., steps: Callable[[StepSettings, StopSignal | None], StepRunnerService], ...)`.

- [ ] **Step 1: Write the failing test**

In `tests/modules/workflow/application/test_walk_task.py`, add to the imports:

```python
from tests.fakes.edges import NOW, wired_app
from tests.modules.workflow.application.services.governed_host import fixed
```

(replacing the existing `from tests.fakes.edges import NOW`; keep the imports sorted as ruff wants: `governed_host` goes right before `tests.modules.workflow.application.services.integrate_answers`).

Add at the end of the file:

```python
def test_a_pause_while_verify_waits_for_a_slot_parks_before_verify_and_the_resume_runs_it():
    stop = StopSignal()
    w = tasking(governed=fixed(4, 1), sleeper=StoppingSleeper(stop))
    other = wired_app(w.fakes, governed=True)
    hold = other.ports.workflow.slots.claim("gate", None).hold
    assert hold is not None

    result, _ = walk(w, stop=stop)

    found = summary(result)
    assert (found.status, found.before_phase, found.detail) == ("stopped", "verify", "stopped before verify")
    assert (saved(w).checkpoint.reason, turn_phase(saved(w)), w.fakes.commands.calls, w.fakes.sleeper.sleeps) == (
        "parked", "verify", [], [5.0])

    other.ports.workflow.slots.release(hold)
    result, _ = walk(w, resume_from=saved(w))

    found = summary(result)
    assert (found.status, found.resumed_at, [argv for argv, _, _ in w.fakes.commands.calls]) == (
        "done", "verify", [["uv", "run", "pytest", "-q"]])
```

Why this shape: the walk's first claim at `verify` is withheld (the other app holds the only gate slot), the wait records its detail, the stop is not yet asked, `StoppingSleeper` sleeps 5 s and triggers the stop, the next claim is withheld again and the stop ends the wait; Task 2 re-queues `verify`, and the engine parks before it. The resume runs with no stop (`stop=None` reaches the step runner) and a free slot.

- [ ] **Step 2: Run it to see it fail**

Run: `timeout 120 uv run pytest -q tests/modules/workflow/application/test_walk_task.py -k pause_while_verify_waits`
Expected: the run is killed by `timeout` (exit code 124) or FAILS: the step runner is built without the walk's stop, so the wait is never interrupted and polls on forever. Either outcome is the expected RED.

- [ ] **Step 3: Pass the walk's stop to the step runner in `WalkService`**

In `unlit/modules/workflow/application/services/walk_service.py` (`StopSignal` is already imported there, from
`unlit.kernel.stop`; the `agent_runner` factory is typed with it the same way):

In `__init__`, replace `steps: Callable[[StepSettings], StepRunnerService],` with:

```python
        steps: Callable[[StepSettings, StopSignal | None], StepRunnerService],
```

In `_deps`, replace `steps=self._steps(StepSettings(cmd.story_id, cmd.subtask, cmd.run)),` with:

```python
            steps=self._steps(StepSettings(cmd.story_id, cmd.subtask, cmd.run), cmd.stop),
```

In the `walk` docstring, replace the line

```
        `harness_timeout`, else the default. Either way the saved agent's name is freed before the walk. The summary's
```

with

```
        `harness_timeout`, else the default. The walk's step runner is given `cmd.stop`, so a stop ends a heavy step's
        wait for a `gate` slot and the walk parks before that step; with no stop that wait is never ended by one. The
        saved agent's name is freed before the walk. The summary's
```

(The spec writes the factory's stop as `StopCheck | None`; the plan types it `StopSignal | None`, as the neighboring
`agent_runner` factory is typed, so `bootstrap/app.py` and `wired.py` need no new import. `StopSignal` has
`stop_requested()`, so it is a `StopCheck` for `StepRunnerService`.)

- [ ] **Step 4: Update both factories**

In `unlit/bootstrap/app.py` (`StopSignal` is already imported), replace the `steps` factory with:

```python
    def steps(settings: StepSettings, stop: StopSignal | None) -> StepRunnerService:
        return StepRunnerService(
            journal=ports.journal, attempts=attempts, gates=gates, clock=clock, settings=settings,
            slots=slot_wait, cancelled=ThreadBridge.cancelled, stop=stop,
        )
```

In `tests/modules/workflow/application/wired.py` (`StopSignal` is already imported), replace the `steps` factory in
`walk_service` with:

```python
    def steps(settings: StepSettings, stop: StopSignal | None) -> StepRunnerService:
        return StepRunnerService(
            journal=ports.journal, attempts=attempts, gates=gates, clock=fakes.clock, settings=settings, slots=slot_wait,
            stop=stop,
        )
```

and change the docstring's last sentence to:

```
    its agent runners and its step runners hold their slots through one `SlotWaitService` over `w`'s slots port,
    journal and sleeper, and its step runners are given the walk's stop."""
```

- [ ] **Step 5: Run the walk tests, the other users of `walk_service`, ruff and xarch**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/application/test_walk_task.py`
Expected: PASS (all, the new one included).
Run: `uv run pytest -q tests/modules/workflow/application/test_walk_resume.py tests/modules/workflow/application/services/test_walk_service.py tests/modules/workflow/application/test_wired.py`
Expected: PASS.
Run: `uv run pytest -q tests/modules/workflow/application/services/test_step_runner.py tests/modules/workflow/adapters/test_workflow_compiler.py`
Expected: PASS.
Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/application/services/walk_service.py unlit/bootstrap/app.py \
  tests/modules/workflow/application/wired.py tests/modules/workflow/application/test_walk_task.py
git commit -m "feat(workflow): a pause ends a step's slot wait and the walk parks before it"
```

---

## Self-review

- **Spec coverage:** 4.1 `gates_max` → Task 1 Step 3. 4.2 constructor, heavy-only hold, order of records, free slot, stop, cancel, failing step, claim error, docstring → Task 1 Steps 4 and 7 (tests 1-4 of section 5, plus the cancel, raise and broken cases). 4.3 walk passes `cmd.stop` → Task 3 Step 3. 4.4 `step_phase` re-queue → Task 2. 4.5 wiring (`slots=slot_wait`, then `stop=stop`, `gates_max` stays `None`) → Task 1 Step 5 and Task 3 Step 4. 4.6 helpers (`wired.py::walk_service`, `a_rig` with `governed`, `stop`, `gates_max`, heavy verify step, a second governed app as the holder) → Task 1 Steps 1, 5, 7. Section 5 tests 1-6 → Task 1 Step 7, Task 2 Step 1, Task 3 Step 1 (test 6 as its own function). Two deviations are stated where they apply: test 1 proves the release by a granted claim instead of `resources.show` (Global Constraints, the `xarch where` reason), and the walk's step factory types its stop `StopSignal | None` like `agent_runner` (Task 3 Step 3).
- **Placeholders:** none; every code step carries its code.
- **Types:** `StepSettings(story_id, subtask, run, gates_max)`, `StepRunnerService(..., slots, cancelled, stop)`, `steps(settings, stop)` and `SlotWaitInterrupted` are named the same in all three tasks.
- **Size:** code about 60 lines, tests about 170 lines.
<!-- task-pipeline: validated -->
