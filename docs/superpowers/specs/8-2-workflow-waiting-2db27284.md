# 8.2 workflow: waiting for a slot — design spec

Card `2db27284`, milestone M08 (re-cut). Parent design spec:
`docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` on branch `docs/m08-recut-spec`
(read with `git show docs/m08-recut-spec:<path>`). Parent plan:
`docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md` on the same branch, Task 8.2 (lines 834-869) and
"How a wait is tested without a thread" (lines 1260-1263).

## 1. Step limit rule (read first)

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

## 2. Goal

A step that must hold a governor slot can wrap its work in `SlotWaitService.holding(...)`: the block runs only while a
slot of its class is held; while the slot is withheld the step waits, polling every 5 s through the sleeper, saying
what it waits for; a stop ends the wait; every limit change the claims see is recorded on the run; the slot is always
given back. No step uses it yet (that is 8.3, 8.5, 8.6).

## 3. Inherited constraints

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

## 4. Behavior

### 4.1 Logic: `unlit/modules/workflow/application/logic/slot_wait.py`

Pure text and constants (`xarch where`: `application/logic`, unit tier), module docstring in the style of
`application/logic/limit_wait.py`.

- `SLOT_POLL = 5.0` — seconds between two claims of a withheld step.
- `SLOT_INTERRUPTED_DETAIL = "slot wait interrupted by a stop request"`.
- `slot_waiting_detail(kind: str, answer: SlotAnswer) -> str` returns exactly
  `f"waiting for a {kind} slot: {answer.running} running, limit {answer.limit} ({answer.reason})"`.
  It prints the numbers as given, `running` `-1` (slots not counted, reason `busy`) included.

### 4.2 Service: `unlit/modules/workflow/application/services/slot_wait.py`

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

### 4.3 Wiring: `unlit/bootstrap/app.py` and `unlit/bootstrap/ports.py`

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

## 5. Tests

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

### 5.1 Unit — `tests/modules/workflow/application/logic/test_slot_wait.py`

Pure functions and constants: unit tier.

- `test_the_poll_is_five_seconds` — `SLOT_POLL == 5.0`.
- `test_the_interrupted_detail_is_fixed` — `SLOT_INTERRUPTED_DETAIL == "slot wait interrupted by a stop request"`.
- `test_the_waiting_detail_names_class_running_limit_and_reason` — `slot_waiting_detail("gate",
  SlotAnswer(hold=None, changes=(), limit=1, running=1, reason="limit"))` is
  `"waiting for a gate slot: 1 running, limit 1 (limit)"`; with `running=-1, reason="busy"` for `"agent"` it is
  `"waiting for a agent slot: -1 running, limit 2 (busy)"` (text verbatim from the parent spec; no article fix).

### 5.2 Integration — `tests/modules/workflow/application/services/test_slot_wait.py`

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

## 6. Out of scope

- A thread or a queue for waiting.
- The steps that use the service: the agent launch (8.3), the suites (8.5), the verifications outside a walk (8.6);
  so `SlotWaitService` is not passed to any runner or step in this card.
- Writing the phase `started` with the detail into the phase journal: the caller does that through `waiting` (8.3,
  8.5, 8.6).
- Any change to the governor, the ring, the control law or the slot files (stories 5 to 7).
- `unlit status` showing the wait (spec 9.4, task 7.4 / later cards).

## 7. Done when

- The two test files exist and pass; the touch-point tests of section 1 pass; `uv run ruff check` and
  `uv run xarch check --strict` are green.
- About 300 changed lines or fewer; no test renamed or removed, so no row of `docs/project/engine-test-map/` changes.
- Commit message: `feat(workflow): a step waits for its slot, says so and ends the wait on a stop`.
