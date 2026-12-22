STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# 8.3 workflow: an agent launch holds an agent slot — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Each attempt of an agent phase holds one governor slot of the class `agent` around its launch, and only
then: while the slot is withheld the phase says so on the run and waits, a stop ends that wait and parks the phase,
the slot is always given back, and a usage-limit wait holds no slot.

**Architecture:** `AgentRunnerService` gains a required keyword `slots: SlotWaitService` (card 8.2's service) and wraps
only its `self._launcher.launch(...)` call in `self._slots.holding("agent", Seat(...), ceiling=settings.agents_max,
stop=self._stop, waiting=<records the phase started>)`. `RunnerSettings` gains `agents_max: int | None = None`.
`bootstrap/app.py` builds one `SlotWaitService(ports.slots, ports.journal, sleeper)` in `_workflow` and passes it to
every runner. The test helpers `wired()` / `walk_service()` / `a_wired_rig()` pass `slots=` and can build a governed
app over a calm host.

**Tech Stack:** Python 3.13, `contextlib` context managers, pytest (integration tier for `application/services`),
`ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/8-3-workflow-an-agent-60b328ce.md` (prepended in full below, then the plan).

---

## The spec

### 8.3 workflow: an agent launch holds an agent slot — design spec

Card `60b328ce`, milestone M08 (re-cut). Parent design spec:
`docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` on branch `docs/m08-recut-spec`
(read with `git show docs/m08-recut-spec:<path>`). Parent plan:
`docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md` on the same branch, Global Constraints (lines 20-42)
and Task 8.3 (lines 871-895).

#### 1. Step limit rule (read first)

In every step of this card (spec, plan, implement, review) never run the whole suite (no `uv run pytest -q -n 4`) and
never a whole folder such as `tests/` or `tests/modules`. A step has a 30-minute limit, and the whole suite, with the
run's temp folder on disk, does not fit in it. Steps of two earlier milestones were stopped for this. Run only:

- `uv run pytest -q tests/modules/workflow/application/services/test_agent_runner.py`
- `uv run pytest -q tests/modules/workflow/application/services/test_slot_wait.py tests/modules/workflow/application/services/test_walk_service.py tests/modules/workflow/application/test_wired.py`
  (the other users of the helpers in `tests/modules/workflow/application/wired.py`, which this card changes)
- `uv run ruff check`
- `uv run xarch check --strict`

The run's own verify step runs the full gate after review. The reviewer does not run the suite either. The plan must
open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

Implement and review obey that line even where a methodology text says to run the project's whole suite.

#### 2. Goal

Each attempt of an agent phase holds one governor slot of the class `agent` while its launch runs, and only then.
While the slot is withheld the phase says so on the run and waits; a stop ends that wait and parks the phase; the slot
is always given back when the launch ends, normally or by an error. A usage-limit wait, which runs between attempts,
holds no slot.

#### 3. Inherited constraints

- Parent spec 8.1 (lines 190-199): the class `agent` is held by one attempt of an agent step (`explore`, `spec`,
  `plan`, `implement`, `review`, `resolve`, `fix`, an own agent step), **for the launch**.
- Parent spec 7 (lines 182-183): "The wait holds no slot of the governor: a slot is held around one launch (section
  9.1)." So the usage-limit wait (`AgentRunnerService._wait_out`) runs outside any hold.
- Parent spec 9.1 (lines 387-410): a slot is a held `flock` on a file; the number running is the number of files held;
  a claim grants when `running < limit`, the admission check passes and this process holds fewer than the project's
  ceiling. This card adds the per-process ceiling `RunnerSettings.agents_max`; `None` leaves only the machine's limit.
- Parent spec 9.2 (lines 412-419): a withheld step's phase is written `started` with the detail
  `waiting for a <class> slot: <running> running, limit <limit> (<reason>)`; it asks again every 5 s through the
  sleeper, asking the stop before each sleep; a pause or a cancel ends the wait as it ends a usage-limit wait: the phase
  is recorded `started` with `slot wait interrupted by a stop request`, and the walk parks before that phase; when the
  slot is granted the detail is cleared. All of this is done by `SlotWaitService.holding` (card 8.2); this card only
  supplies the `waiting` callback that records the phase.
- Parent plan Global Constraints (lines 20-42): tests fake only the edges (the `claude` CLI and other processes, git,
  the clock, sleeping, ids); `/proc` and `/sys` are files under `Settings.host_root` written by the test; no new
  `Fake*` class; no edit of `architecture/unlit/unlit.yaml`, the guards or `tests/architecture/`; nothing under
  `tests/scenario/`; no workflow digest change; `SCHEMA_VERSION` stays 1; temporary files only through `tempfile`,
  `tmp_path` or the sandbox of `tests/fakes/edges.py`; no test asserts on the wall clock; at most about 300 changed
  lines of code and tests.
- Project rules (`CLAUDE.md`): no `#` comments in `unlit/` or `tests/`; docstrings state the contract only; each touched
  docstring is updated to the new contract.

#### 4. Behavior

##### 4.1 `RunnerSettings.agents_max` — `unlit/modules/workflow/domain/dispatch.py`

`RunnerSettings` (frozen dataclass, lines 83-104) gains a last field `agents_max: int | None = None`: the most agent
slots this runner's process may hold at once; `None` leaves the limit to the machine's governor. The class docstring
names the field. Nothing in this card sets it to anything but the default outside the tests (card 8.8 sets it from the
profile).

##### 4.2 `AgentRunnerService` — `unlit/modules/workflow/application/services/agent_runner.py`

- The constructor takes a new required keyword `slots: SlotWaitService`. It has no default: a caller that does not wire
  it fails at construction, not at run time.
- In each attempt, **only** the call `self._launcher.launch(dispatch, mode=..., stdout_path=...)` runs inside

  ```
  self._slots.holding(
      "agent",
      Seat(story_id=settings.story_id, card_id=settings.card_id, phase=phase.name, attempt=n),
      ceiling=settings.agents_max,
      stop=self._stop,
      waiting=<records the phase `started`, with the phase's own `started_at`, no end, and the detail given>,
  )
  ```

  `n` is the attempt's number as `open_attempt` gave it. The attempt folder, the prompt file and the attempt's
  `started` record are made before the claim; the classification, the gates, the attempt's end record and the
  near-limit flag run after the slot is given back.
- `started_at` in the `waiting` record is the same `started_at` the phase's first `started` record carries (read once
  in `run`, passed down); the clock is not read again for it.
- Observable order for a withheld launch: phase `started` (no detail) → attempt `started` → phase `started` with the
  waiting detail (once per distinct detail) → phase `started` with no detail (on the grant) → the launch → attempt end
  → phase `done`/`failed`.
- A free slot: nothing extra is recorded, nothing is slept; the stop is not asked (a stop already asked does not keep a
  free launch from running).
- **Stop during the slot wait.** `holding` records, through `waiting`, the detail `slot wait interrupted by a stop
  request` and raises `SlotWaitInterrupted(phase.name)`, a `LimitWaitInterrupted`. `run` lets it propagate as it lets
  `LimitWaitInterrupted` propagate today (`except (JournalBusy, LimitWaitInterrupted): raise`): the phase is not
  recorded `failed`, nothing is launched, and the attempt's last record stays `started` (no end record is written for
  it). The walk parks before the phase as it does after a usage-limit wait was interrupted.
- **Cancellation.** The `waiting` callback records through `_record_phase`, which checks `cancelled` first; once
  cancelled, a callback raises `WalkCancelled`, which propagates out of `holding` with nothing held.
- **A failed launch.** Any exception out of `launch` (for example `LaunchFailed`) propagates out of `holding` after the
  slot is given back; `run` then handles it as today (the phase recorded `failed` with `"<class>: <text>"`).
- **A claim error.** `SlotsRefused` (an undecidable claim, e.g. a broken machine file) propagates out of the attempt
  with nothing launched; `run` records the phase `failed` with `"SlotsRefused: <text>"` as for any other `Exception`.
- **Usage-limit wait.** `_wait_out` runs in `run`, between attempts, after the previous attempt's slot was given back,
  so it holds no slot; the next attempt claims again.
- The `run` docstring states this contract: each launch holds an `agent` slot under `settings.agents_max`; while it is
  withheld the phase is recorded `started` with the waiting detail, then with no detail on the grant; a stop during that
  wait records the interrupted detail and raises `SlotWaitInterrupted`, which propagates as `LimitWaitInterrupted`
  does; the slot is given back when the launch ends or fails; a usage-limit wait holds none.

##### 4.3 Wiring — `unlit/bootstrap/app.py`

In `_workflow`, a `SlotWaitService(ports.slots, ports.journal, sleeper)` is built once (next to `sleeper =
edges.sleeper`) and passed as `slots=` to every `AgentRunnerService` the `agent_runner` factory builds. The settings'
`agents_max` stays `None` here. With the governor off (`Settings.resources` false), `ports.slots` grants a hold of `0`
at once and nothing changes for a run.

##### 4.4 Test helpers

- `tests/modules/workflow/application/wired.py`: `walk_service(w)`'s `agent_runner` passes
  `slots=SlotWaitService(ports.slots, ports.journal, fakes.sleeper)`. `wired()` gains an optional keyword
  `governed: str | None = None`: when given, it is written as the machine file over a calm host by
  `tests/modules/workflow/application/services/governed_host.write_machine` (or the same files written by `wired.py`
  if the `xarch` test-import rules forbid that import), and the app is built with `wired_app(fakes, governed=True)`.
  The docstring names the keyword. Without it nothing changes.
- `tests/modules/workflow/application/services/test_agent_runner.py`: `a_wired_rig` passes `slots=` built the same
  way and gains `governed: str | None = None`, passed through to `wired()`.

#### 5. Tests

All five are in `tests/modules/workflow/application/services/test_agent_runner.py`: the use-case tier (`xarch where`
places `application/services` tests there), over the real wired app with the real `resources` module and the real
journal; only the edges are fakes (`ScriptedAgent` through `FakeProcessLauncher`, the fake clock and sleeper). A busy
slot is held by a claim the test makes itself through a second governed app over the same fakes
(`wired_app(w.fakes, governed=True).ports.workflow.slots.claim("agent", None)`), as `busy_gate` in
`test_slot_wait.py` does for a gate — never by a stand-in. Agents running are counted with
`App.resources.show(ShowResources()).view["running"]["agent"]`. A stop is a `StopSignal` already triggered.

The expected first failure, once the rig passes `slots=`, is
`TypeError: AgentRunnerService.__init__() got an unexpected keyword argument 'slots'`.

1. `test_a_launch_holds_an_agent_slot_and_gives_it_back` — governed `fixed(2, 1)`; the play is `Acts(effect,
   Garbles(VALID))` whose `effect` reads `running["agent"]` through `ShowResources` into a list. The phase returns its
   result; during the launch 1 agent ran; after `run` returns, 0 run; nothing was slept. *Why this tier:* the hold is
   only visible through the real slot files the real governor counts.
2. `test_a_withheld_launch_waits_and_the_phase_says_so` — governed `adaptive()`, the only agent slot held by the test's
   second app. The phase records, in order: `started` (no detail), `started` with the detail
   `"waiting for a agent slot: 1 running, limit 1 (limit)"` (exactly what 8.2's `slot_waiting_detail` prints; the
   grammar is 8.2's and is not changed here), `started` (no detail), `done`. The sleeper slept `[5.0] * 9` (the limit rises to 2 on
   the fourth sample, as in `test_slot_wait.py`), and one launch happened, after the sleeps. *Why:* the wait, the
   journal records and the adaptive raise are real code end to end.
3. `test_a_stop_during_the_slot_wait_parks_the_phase` — governed `fixed(1, 1)`, the only agent slot held by the second
   app, a stop already asked. `run` raises `LimitWaitInterrupted` (the raised object is a `SlotWaitInterrupted` with
   `phase == "explore"`); no launch (`launches_in(rig) == 0`); nothing slept; the last phase record is `started` with
   `SLOT_INTERRUPTED_DETAIL`; no phase record is `failed`; the attempts are `[(1, "started")]`.
4. `test_a_usage_limit_wait_holds_no_slot` — governed `fixed(1, 1)` and `settings=replace(WAITING, agents_max=1)`;
   plays `(limited(SESSION_LINE), Garbles(VALID))`. The phase returns its result after two launches; the phase records
   are exactly those of `test_the_limit_wait_is_recorded_on_the_phase` (the limit's waiting detail, never a detail
   starting `waiting for a agent slot`); after `run`, 0 agents run. Had the first attempt kept its slot, the second
   claim would be withheld (ceiling 1) and a slot-waiting detail recorded.
5. `test_a_failed_launch_gives_the_slot_back` — governed `fixed(1, 1)`, `agents_max=1`; the play is
   `cannot_start(OSError("the run directory went away"))`, the helper the existing failing-launch cases of this file
   use, so the launcher raises `LaunchFailed`. `run` raises it; the phase
   is recorded `failed`; afterwards 0 agents run and a claim of an agent slot through the test's second app is granted.

No existing test is renamed or removed, so no row of `docs/project/engine-test-map/` changes. Existing tests of the
file keep passing unchanged: the default rig is ungoverned, where every claim is a hold of `0` at once.

#### 6. Out of scope

- Setting `RunnerSettings.agents_max` from the profile or project (card 8.8).
- Gate slots for `run_suite`, `run_commands` and the verifications (cards 8.4-8.6).
- Recording the step's cost (card 9.3).
- Any change to `SlotWaitService`, the `resources` module, the events or `unlit status`.
- Moving the slot claim before the attempt folder or the attempt's `started` record; the parent plan wraps only the
  launch.

---

# The plan

## Global Constraints

- STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and
  xarch; the verify step runs the gate. The only commands to run are:
  - `uv run pytest -q tests/modules/workflow/application/services/test_agent_runner.py`
  - `uv run pytest -q tests/modules/workflow/application/services/test_slot_wait.py tests/modules/workflow/application/services/test_walk_service.py tests/modules/workflow/application/test_wired.py`
  - `uv run ruff check`
  - `uv run xarch check --strict`
- Tests fake only the edges (the `claude` CLI and other processes, git, the clock, sleeping, ids); `/proc` and `/sys`
  are files under `Settings.host_root` written by the test; no new `Fake*` class.
- No edit of `architecture/unlit/unlit.yaml`, the guards or `tests/architecture/`; nothing under `tests/scenario/`; no
  workflow digest change; `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`. No test asserts on the
  wall clock.
- At most about 300 changed lines of code and tests (this plan: about 185, measured on a prototype that was then
  reverted; all 141 tests of `test_agent_runner.py`, the sibling tests, `ruff` and `xarch` passed on it).
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only; each touched
  docstring is updated to the new contract.
- No existing test is renamed or removed, so no row of `docs/project/engine-test-map/` changes. Existing tests keep
  passing unchanged.
- `SLOT_POLL = 5.0` (8.2's constant, used through `SlotWaitService`, not repeated here).

## Where the code wins over the spec (say so in the commit body of Task 2)

1. **Counting the agents running.** The spec counts them with
   `App.resources.show(ShowResources()).view["running"]["agent"]`. `xarch check --strict` forbids it: a test under
   `tests/modules/workflow/application/services/` may not import `unlit.modules.resources.contract` (checked while
   planning: `fix: import here only what services/ may; test contract/ of modules/resources from the folder that
   mirrors it`). Card 8.2 met the same rule and counted gates with a probe claim (`gates_running` in
   `test_slot_wait.py`). This plan does the same for agents: `agents_running(app)` claims an `agent` slot through a
   second governed app's slots port; a withheld claim's `running` is the count, a granted one means 0 (its slot is
   given back at once). This count is exact only under an agent limit of 1, so:
2. **Test 1 runs under `fixed(1, 1)`, not `fixed(2, 1)`.** Under a limit of 2 the probe is granted with one agent
   running and cannot tell 1 from 0. The behaviour pinned is the same: 1 agent ran during the launch, 0 after.
3. **Test 1 is parametrized** over no stop and a stop already asked (spec 4.2: "a stop already asked does not keep a
   free launch from running").

## Review Focus

The input classes the spec implies that its five tests do not exercise, most likely to bite first; each has a test in
Task 2:

1. **A retry or the free redispatch under `agents_max=1`** — each attempt must give its slot back before the next
   claims, or the second attempt waits for itself forever. Test: `test_each_attempt_claims_its_own_slot`.
2. **A walk cancelled while the launch waits for its slot** — the `waiting` callback raises `WalkCancelled`; it must
   propagate with nothing launched and nothing held. Test: `test_a_call_cancelled_during_the_slot_wait_holds_nothing`.
3. **A machine file the governor cannot read** — the claim raises `SlotsRefused`; the phase must be recorded `failed`
   with `"SlotsRefused: <text>"` and nothing launched, never run ungoverned. Test:
   `test_a_claim_the_governor_cannot_decide_fails_the_phase`.
4. **The waiting records reuse the phase's own `started_at`** while the fake clock moves on during the 45 s of sleeps —
   a fresh clock read would shift `started_at`. Pinned by the full `PhaseRecord` list of
   `test_a_withheld_launch_waits_and_the_phase_says_so`.
5. **A stop already asked with a free slot** — the launch must still run. Pinned by the `a stop already asked` case
   of `test_a_launch_holds_an_agent_slot_and_gives_it_back`.

---

### Task 1: `AgentRunnerService` takes the slot wait service, and every builder passes it

The constructor gains the required keyword `slots`; the app and the test helpers pass it. Nothing uses it yet, so
every existing test stays green.

**Files:**
- Modify: `unlit/modules/workflow/application/services/agent_runner.py` (imports at lines 39-40; `__init__` at lines
  64-92)
- Modify: `unlit/bootstrap/app.py` (imports near line 216; `_workflow` at lines 665-690)
- Modify: `tests/modules/workflow/application/wired.py` (imports near line 41; `walk_service` at lines 245-272)
- Modify: `tests/modules/workflow/application/services/test_agent_runner.py` (imports at lines 31-33; `a_wired_rig` at
  lines 294-318)

**Interfaces:**
- Consumes: `SlotWaitService(slots: StepSlots, notices: Notices, sleeper: Sleeper)` from
  `unlit/modules/workflow/application/services/slot_wait.py` (card 8.2); `WorkflowPorts.slots` (`StepSlots`) and
  `WorkflowPorts.journal` (also a `Notices`).
- Produces: `AgentRunnerService.__init__(..., notices: Notices, slots: SlotWaitService, cancelled: Callable[[], bool] |
  None = None)`, stored as `self._slots`. Task 2 uses `self._slots`.

- [ ] **Step 1: Make the rig pass `slots=` (the failing test)**

In `tests/modules/workflow/application/services/test_agent_runner.py`, add the import after the
`gate_evaluation` import (line 33):

```python
from unlit.modules.workflow.application.services.slot_wait import SlotWaitService
```

and in `a_wired_rig`, replace the `AgentRunnerService(...)` construction (lines 313-317) with:

```python
    agent = AgentRunnerService(roles=ports.roles, launcher=ports.launcher, journal=ports.journal,
                               attempts=AttemptService(touched), gates=GateEvaluationService(), clock=clock,
                               settings=settings, sleeper=w.fakes.sleeper, stop=StopSignal() if stop is None else stop,
                               recorded=ports.recorded, cancelled=cancelled,
                               notices=ports.journal if notices is None else notices,
                               slots=SlotWaitService(ports.slots, ports.journal, w.fakes.sleeper))
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_agent_runner.py -x`
Expected: FAIL with `TypeError: AgentRunnerService.__init__() got an unexpected keyword argument 'slots'`.

- [ ] **Step 3: Add the keyword to the constructor**

In `unlit/modules/workflow/application/services/agent_runner.py`, add the import after the `gate_evaluation` import
(line 40):

```python
from unlit.modules.workflow.application.services.slot_wait import SlotWaitService
```

Change `__init__` so its keyword list ends:

```python
        recorded: RecordedRuns,
        notices: Notices,
        slots: SlotWaitService,
        cancelled: Callable[[], bool] | None = None,
    ) -> None:
```

and add, after `self._notices = notices`:

```python
        self._slots = slots
```

- [ ] **Step 4: Wire it in the app**

In `unlit/bootstrap/app.py`, add the import after `from unlit.modules.workflow.application.services.rollup import
RollupService`:

```python
from unlit.modules.workflow.application.services.slot_wait import SlotWaitService
```

In `_workflow`, right after `sleeper = edges.sleeper`, add:

```python
    slot_wait = SlotWaitService(ports.slots, ports.journal, sleeper)
```

and replace the `agent_runner` factory with:

```python
    def agent_runner(settings: RunnerSettings, stop: StopSignal) -> AgentRunnerService:
        return AgentRunnerService(
            roles=ports.roles, launcher=ports.launcher, journal=ports.journal, attempts=attempts, gates=gates, clock=clock,
            settings=settings, sleeper=sleeper, stop=stop, recorded=ports.recorded, notices=ports.journal,
            slots=slot_wait, cancelled=ThreadBridge.cancelled,
        )
```

- [ ] **Step 5: Wire it in `walk_service`**

In `tests/modules/workflow/application/wired.py`, add the import after the `rollup` import (line 41):

```python
from unlit.modules.workflow.application.services.slot_wait import SlotWaitService
```

In `walk_service`, after `gates = GateEvaluationService()`, add:

```python
    slot_wait = SlotWaitService(ports.slots, ports.journal, fakes.sleeper)
```

and replace the `agent_runner` factory with:

```python
    def agent_runner(settings: RunnerSettings, stop: StopSignal) -> AgentRunnerService:
        return AgentRunnerService(
            roles=ports.roles, launcher=ports.launcher, journal=ports.journal, attempts=attempts, gates=gates,
            clock=fakes.clock, settings=settings, sleeper=fakes.sleeper, stop=stop, recorded=ports.recorded,
            notices=ports.journal, slots=slot_wait,
        )
```

Extend the `walk_service` docstring's last sentence to: `Its agent and step runners are given no cancellation check,
so a walk it runs is never cancelled; its agent runners hold their slots through a SlotWaitService over w's slots
port, journal and sleeper.` (with the names in backticks as the file does).

- [ ] **Step 6: Run the tests and the checks**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_agent_runner.py`
Expected: PASS (all existing tests; the rig is ungoverned, where nothing waits).

Run: `uv run pytest -q tests/modules/workflow/application/services/test_slot_wait.py tests/modules/workflow/application/services/test_walk_service.py tests/modules/workflow/application/test_wired.py`
Expected: PASS.

Run: `uv run ruff check` and `uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/workflow/application/services/agent_runner.py unlit/bootstrap/app.py \
  tests/modules/workflow/application/wired.py tests/modules/workflow/application/services/test_agent_runner.py
git commit -m "feat(workflow): the agent runner takes the slot wait service"
```

---

### Task 2: Each launch holds an agent slot

**Files:**
- Modify: `unlit/modules/workflow/domain/dispatch.py:83-104` (`RunnerSettings`)
- Modify: `unlit/modules/workflow/application/services/agent_runner.py` (imports; `run` docstring and the `_attempt`
  call in `run`; `_attempt`)
- Modify: `tests/modules/workflow/application/wired.py` (imports; `wired()` at lines 87-141)
- Modify: `tests/modules/workflow/application/services/test_agent_runner.py` (imports; `a_wired_rig`; new tests at the
  end of the file)

**Interfaces:**
- Consumes: `self._slots: SlotWaitService` (Task 1); `SlotWaitService.holding(kind: str, seat: Seat, *, ceiling: int |
  None, stop: StopCheck | None, waiting: Callable[[str | None], None])`, a context manager; `Seat(*, attempt, phase,
  card_id, story_id)` from `unlit/modules/workflow/domain/slots.py`; `SlotWaitInterrupted(LimitWaitInterrupted)` and
  `SlotsRefused(EngineError)` from `unlit/modules/workflow/domain/errors.py`; `SLOT_INTERRUPTED_DETAIL` from
  `unlit/modules/workflow/application/logic/slot_wait.py`; `write_machine(config: str) -> None`, `fixed(agents: int,
  gates: int) -> str`, `adaptive() -> str`, `BROKEN: str` from
  `tests/modules/workflow/application/services/governed_host.py`; `wired_app(fakes, *, governed: bool)` from
  `tests/fakes/edges.py`.
- Produces: `RunnerSettings.agents_max: int | None = None` (card 8.8 sets it from the profile);
  `wired(..., governed: str | None = None)`; `a_wired_rig(..., governed: str | None = None)`.

- [ ] **Step 1: Let `wired()` build a governed app**

In `tests/modules/workflow/application/wired.py`, add the import after `from tests.fakes.scripted_agent import Play,
ScriptedAgent` (checked while planning: `xarch` allows it):

```python
from tests.modules.workflow.application.services.governed_host import write_machine
```

Add the last keyword to `wired()`:

```python
    busy: Iterable[Path | str] = (),
    governed: str | None = None,
) -> Wired:
```

Add to its docstring, after the sentence about `busy` (before `Given cards are put ...`):
`` With `governed`, the host files of a calm machine and `governed` as its machine file are written by
`write_machine` and the resource governor is on; without it the governor is off. ``

Replace `app = wired_app(fakes)` with:

```python
    if governed is not None:
        write_machine(governed)
    app = wired_app(fakes, governed=governed is not None)
```

In `tests/modules/workflow/application/services/test_agent_runner.py`, give `a_wired_rig` the last keyword
`governed: str | None = None` (after `notices: Notices | None = None`) and change its first line to:

```python
    w = wired(now=NOW, plays={"explore": plays}, sleeper=sleeper, governed=governed)
```

- [ ] **Step 2: Write the failing tests**

In `tests/modules/workflow/application/services/test_agent_runner.py`:

Change the import `from tests.fakes.edges import DATA` to:

```python
from tests.fakes.edges import DATA, wired_app
```

Add after `from tests.fakes.scripted_agent import Acts, Exits, Garbles, Play, TimesOut` (before the `wired` import, as
`ruff`'s import order wants):

```python
from tests.modules.workflow.application.services.governed_host import BROKEN, adaptive, fixed
```

Add after `from unlit.bootstrap.runstore_run_records import Run, StoryRun, SubtaskRun`:

```python
from unlit.bootstrap.app import App
```

Add after the `limit_wait` import:

```python
from unlit.modules.workflow.application.logic.slot_wait import SLOT_INTERRUPTED_DETAIL
```

Extend the `errors` import to:

```python
from unlit.modules.workflow.domain.errors import (
    AgentPhaseFailed,
    EngineError,
    JournalBusy,
    LaunchFailed,
    LimitWaitInterrupted,
    RoleBundleError,
    SlotsRefused,
    SlotWaitInterrupted,
    WalkCancelled,
)
```

Append at the end of the file:

```python
SLOT_WITHHELD = "waiting for a agent slot: 1 running, limit 1 (limit)"
ONE_AGENT = replace(SETTINGS_AT, agents_max=1)


def busy_agent(rig: WiredRig) -> tuple[App, int]:
    """A second governed app over the rig's fakes (another controller on the same machine) holding one agent slot, with
    the hold it was granted."""
    other = wired_app(rig.w.fakes, governed=True)
    answer = other.ports.workflow.slots.claim("agent", None)
    assert answer.hold is not None
    return other, answer.hold


def agents_running(app: App) -> int:
    """The agent slots running as a claim through `app` counts them under an agent limit of 1: the withheld claim's
    count, or 0 when the claim is granted, whose slot is given back at once."""
    answer = app.ports.workflow.slots.claim("agent", None)
    if answer.hold is not None:
        app.ports.workflow.slots.release(answer.hold)
        return 0
    return answer.running


def asked() -> StopSignal:
    """A stop already asked."""
    stop = StopSignal()
    stop.trigger(STORY)
    return stop


@pytest.mark.parametrize("stop", [pytest.param(None, id="no stop"), pytest.param(asked(), id="a stop already asked")])
def test_a_launch_holds_an_agent_slot_and_gives_it_back(stack, stop):
    during: list[int] = []
    rig = a_wired_rig(stack, (Acts(lambda: during.append(agents_running(probe)), Garbles(VALID)),),
                      governed=fixed(1, 1), stop=stop)
    probe = wired_app(rig.w.fakes, governed=True)

    result = rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    assert (result, during, agents_running(probe), rig.w.fakes.sleeper.sleeps, phases_in(rig)) == (
        PRODUCED, [1], 0, [], [("explore", S), ("explore", "done")])


def test_a_withheld_launch_waits_and_the_phase_says_so(stack):
    slept_at_launch: list[int] = []
    rig = a_wired_rig(stack, (Acts(lambda: slept_at_launch.append(len(rig.w.fakes.sleeper.sleeps)), Garbles(VALID)),),
                      governed=adaptive())
    other, hold = busy_agent(rig)

    result = rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    other.ports.workflow.slots.release(hold)
    assert phase_records_in(rig) == [
        PhaseRecord("explore", "agent", "started", NOW, None, None),
        PhaseRecord("explore", "agent", "started", NOW, None, SLOT_WITHHELD),
        PhaseRecord("explore", "agent", "started", NOW, None, None),
        PhaseRecord("explore", "agent", "done", NOW, NOW + timedelta(seconds=45), None),
    ]
    assert (result, rig.w.fakes.sleeper.sleeps, slept_at_launch, attempts_in(rig)) == (
        PRODUCED, [5.0] * 9, [9], [(1, S), (1, OK)])


def test_a_stop_during_the_slot_wait_parks_the_phase(stack):
    rig = a_wired_rig(stack, governed=fixed(1, 1), stop=asked())
    other, hold = busy_agent(rig)

    with pytest.raises(LimitWaitInterrupted) as caught:
        rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    other.ports.workflow.slots.release(hold)
    assert (type(caught.value), caught.value.phase, launches_in(rig), rig.w.fakes.sleeper.sleeps) == (
        SlotWaitInterrupted, "explore", 0, [])
    assert ([(record.status, record.detail) for record in phase_records_in(rig)], attempts_in(rig)) == (
        [(S, None), (S, SLOT_WITHHELD), (S, SLOT_INTERRUPTED_DETAIL)], [(1, S)])


def test_a_usage_limit_wait_holds_no_slot(stack):
    rig = a_wired_rig(stack, (limited(SESSION_LINE), Garbles(VALID)), settings=replace(WAITING, agents_max=1),
                      governed=fixed(1, 1))

    result = rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    assert (result, launches_in(rig), agents_running(wired_app(rig.w.fakes, governed=True))) == (PRODUCED, 2, 0)
    assert phase_records_in(rig) == [
        PhaseRecord("explore", "agent", "started", NOW, None, None),
        PhaseRecord("explore", "agent", "started", NOW, None, waiting_detail(UNTIL, "session")),
        PhaseRecord("explore", "agent", "started", NOW, None, None),
        PhaseRecord("explore", "agent", "done", NOW, UNTIL, None),
    ]


def test_a_failed_launch_gives_the_slot_back(stack):
    rig = a_wired_rig(stack, (cannot_start(OSError("the run directory went away")),), settings=ONE_AGENT,
                      governed=fixed(1, 1))

    with pytest.raises(LaunchFailed):
        rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    assert (phases_in(rig), last_detail_in(rig), agents_running(wired_app(rig.w.fakes, governed=True))) == (
        [("explore", S), ("explore", "failed")], "LaunchFailed: OSError: the run directory went away", 0)


@pytest.mark.parametrize("plays", [
    pytest.param((Garbles(INVALID), Garbles(VALID)), id="a schema retry"),
    pytest.param((EXITS_3, Garbles(VALID)), id="the free redispatch of a harness error"),
])
def test_each_attempt_claims_its_own_slot(stack, plays):
    rig = a_wired_rig(stack, plays, settings=ONE_AGENT, governed=fixed(1, 1))

    result = rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    assert (result, launches_in(rig), rig.w.fakes.sleeper.sleeps, [r.detail for r in phase_records_in(rig)]) == (
        PRODUCED, 2, [], [None, None])


def test_a_call_cancelled_during_the_slot_wait_holds_nothing(stack):
    rig = a_wired_rig(stack, governed=fixed(1, 1), cancelled=lambda: bool(attempts_in(rig)))
    other, hold = busy_agent(rig)

    with pytest.raises(WalkCancelled):
        rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    other.ports.workflow.slots.release(hold)
    assert (phases_in(rig), attempts_in(rig), launches_in(rig), rig.w.fakes.sleeper.sleeps, agents_running(other)) == (
        [("explore", S)], [(1, S)], 0, [], 0)


def test_a_claim_the_governor_cannot_decide_fails_the_phase(stack):
    rig = a_wired_rig(stack, governed=BROKEN)

    with pytest.raises(SlotsRefused) as caught:
        rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    assert (phases_in(rig), attempts_in(rig), launches_in(rig), last_detail_in(rig)) == (
        [("explore", S), ("explore", "failed")], [(1, S)], 0, f"SlotsRefused: {caught.value}")
    assert "gates_max" in str(caught.value)
```

Notes for the engineer:
- The lambdas refer to `probe` and `rig` before those names are assigned on the next line; Python looks a closure's
  name up when the lambda runs (during `run`), so this is correct.
- `busy_agent` is called after `a_wired_rig`, because `wired(governed=...)` writes the machine file the second app
  reads.
- The cancellation test: `cancelled` answers `False` until the attempt's `started` record exists; the next check is
  in the `waiting` callback's `_record_phase`, which raises `WalkCancelled` inside `holding` before any sleep.
- `[5.0] * 9` and the launch after the ninth sleep are the adaptive raise of `test_slot_wait.py`
  (`test_a_withheld_step_polls_every_five_seconds_until_the_limit_rises`) for the class `agent`; the launch does not
  move the fake clock, so the `done` record ends at `NOW + 45 s`. If these numbers differ when the tests run, find out
  why before changing an expected value; never loosen an assertion.

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_agent_runner.py -k "slot or holds or each_attempt or cancelled_during or cannot_decide or usage_limit_wait"`
Expected: FAIL — `TypeError: RunnerSettings.__init__() got an unexpected keyword argument 'agents_max'` at import
(from `ONE_AGENT`); once Step 4 is done, the tests fail on their assertions (for example `during == [0]`, no
waiting detail, a launch while the slot is withheld).

- [ ] **Step 4: Add `RunnerSettings.agents_max`**

In `unlit/modules/workflow/domain/dispatch.py`, add the last field of `RunnerSettings`, after
`poll_interval: float = LIMIT_POLL`:

```python
    agents_max: int | None = None
```

and end the class docstring with the sentence: `` `agents_max` is the most agent slots this runner's process may
hold at once; `None` leaves the limit to the machine's governor. `` (rewrap at 120 columns).

Run: `uv run pytest -q tests/modules/workflow/application/services/test_agent_runner.py -k "slot or holds or each_attempt or cancelled_during or cannot_decide or usage_limit_wait"`
Expected: FAIL on assertions (no slot is held yet).

- [ ] **Step 5: Hold the slot around the launch**

In `unlit/modules/workflow/application/services/agent_runner.py`, add the import after the
`from unlit.modules.workflow.domain.roles import RoleBundle` line:

```python
from unlit.modules.workflow.domain.slots import Seat
```

In `run`, change the attempt call to pass `started_at`:

```python
                n, verdict = self._attempt(phase, context, rendered, tuple(feedback), target, role, cwd, started_at)
```

Give `_attempt` the last parameter `started_at: datetime`:

```python
    def _attempt(
        self,
        phase: AgentPhase,
        context: Mapping[str, Any],
        rendered: RenderedPrompt,
        feedback: Sequence[str],
        target: Target,
        role: RoleBundle,
        cwd: Path,
        started_at: datetime,
    ) -> tuple[int, Verdict]:
```

and replace the single line
`end = self._launcher.launch(dispatch, mode=self._settings.launcher_mode, stdout_path=stdout_path)` with:

```python
        seat = Seat(story_id=self._settings.story_id, card_id=self._settings.card_id, phase=phase.name, attempt=n)
        with self._slots.holding(
            "agent",
            seat,
            ceiling=self._settings.agents_max,
            stop=self._stop,
            waiting=lambda detail: self._record_phase(phase.name, "started", started_at, None, detail),
        ):
            end = self._launcher.launch(dispatch, mode=self._settings.launcher_mode, stdout_path=stdout_path)
```

Nothing else in `_attempt` moves: the folder, the prompt and the attempt's `started` record stay before the `with`;
the classification, the gates, the end record and `_flag_near_limit` stay after it. `run`'s
`except (JournalBusy, LimitWaitInterrupted): raise` already lets `SlotWaitInterrupted` through; do not change it.

- [ ] **Step 6: State the contract in the `run` docstring**

In the `run` docstring, insert this paragraph after the paragraph that ends `... the detail and any result the
attempt made.`:

```
        Each launch holds a governor slot of the class `agent` through the constructor's `slots`, at most
        `settings.agents_max` of them in this process (`None` leaves the limit to the machine): the attempt's folder,
        prompt and `started` record are made before the claim, its classification, gates, end record and near-limit
        flag after the slot is given back. While the slot is withheld the phase is recorded `started` with the waiting
        detail `slot_waiting_detail` gives, once per distinct text, and again with no detail when it is granted; a free
        slot records nothing more, sleeps nothing and asks no stop. A stop asked for during that wait records the phase
        `started` with `SLOT_INTERRUPTED_DETAIL` and raises `SlotWaitInterrupted`, a `LimitWaitInterrupted`, with
        nothing launched and the attempt's last record `started`. The slot is given back when the launch ends or
        raises. A usage-limit wait runs between attempts and holds no slot.
```

and change the sentence `any other Exception records the phase failed ...` paragraph so it begins:

```
        After `started`: `JournalBusy` and `LimitWaitInterrupted` (`SlotWaitInterrupted` included) propagate with
        nothing more recorded; any other `Exception` (`SlotsRefused` from a claim the governor cannot decide included,
        with nothing launched) records the phase `failed` with `"<class>: <text>"` and propagates unchanged, never
        redispatched; a `BaseException` that is not an `Exception` propagates with nothing more recorded.
```

- [ ] **Step 7: Run the tests and the checks**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_agent_runner.py`
Expected: PASS (the new tests and every existing one).

Run: `uv run pytest -q tests/modules/workflow/application/services/test_slot_wait.py tests/modules/workflow/application/services/test_walk_service.py tests/modules/workflow/application/test_wired.py`
Expected: PASS.

Run: `uv run ruff check` and `uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/workflow/domain/dispatch.py unlit/modules/workflow/application/services/agent_runner.py \
  tests/modules/workflow/application/wired.py tests/modules/workflow/application/services/test_agent_runner.py
git commit -m "feat(workflow): each agent launch holds an agent slot" -m "The workflow tests may not import the resources contract (xarch), so agents are counted by a probe claim through a second governed app under an agent limit of 1; the first test therefore runs under fixed(1, 1), not fixed(2, 1), and also with a stop already asked. Beyond the spec's five tests: each retry claims its own slot, a cancel during the slot wait holds nothing, and a claim the governor cannot decide fails the phase."
```

---

## Self-review against the spec

- 4.1 `RunnerSettings.agents_max` → Task 2 Step 4.
- 4.2 required `slots` keyword → Task 1 Step 3; only the launch inside `holding` with the given `Seat`, `ceiling`,
  `stop`, `waiting` → Task 2 Step 5; `started_at` passed down, not re-read → Task 2 Step 5, pinned by test 2; observable
  order → test 2; free slot records/sleeps nothing, stop not asked → test 1 (both cases); stop during the wait →
  test 3; cancellation → `test_a_call_cancelled_during_the_slot_wait_holds_nothing`; failed launch → test 5; claim
  error → `test_a_claim_the_governor_cannot_decide_fails_the_phase`; usage-limit wait holds no slot → test 4; `run`
  docstring → Task 2 Step 6.
- 4.3 wiring in `_workflow`, one `SlotWaitService` next to `sleeper` → Task 1 Step 4.
- 4.4 `walk_service` → Task 1 Step 5; `wired(governed=...)` through `governed_host.write_machine` (import checked
  with `xarch`) → Task 2 Step 1; `a_wired_rig` `slots=` → Task 1 Step 1, `governed=` → Task 2 Step 1.
- 5 tests 1-5 → Task 2 Step 2, with the counting deviation stated above. Expected first failure → Task 1 Step 2.
- 6 out of scope: nothing sets `agents_max` outside tests; no change to `SlotWaitService`, `resources`, events,
  `unlit status`; the claim stays after the attempt's `started` record.
- Names: `SlotWaitService`, `Seat`, `SlotWaitInterrupted`, `SlotsRefused`, `SLOT_INTERRUPTED_DETAIL`, `write_machine`,
  `fixed`, `adaptive`, `BROKEN`, `wired_app`, `cannot_start`, `limited`, `SESSION_LINE`, `WAITING`, `UNTIL`,
  `waiting_detail`, `phase_records_in`, `phases_in`, `attempts_in`, `launches_in`, `last_detail_in`, `INVALID`,
  `EXITS_3`, `PRODUCED` all exist in the files read while planning.
<!-- task-pipeline: validated -->
