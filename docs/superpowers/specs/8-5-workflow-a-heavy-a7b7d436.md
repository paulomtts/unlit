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
