# 8.3 workflow: an agent launch holds an agent slot — design spec

Card `60b328ce`, milestone M08 (re-cut). Parent design spec:
`docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` on branch `docs/m08-recut-spec`
(read with `git show docs/m08-recut-spec:<path>`). Parent plan:
`docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md` on the same branch, Global Constraints (lines 20-42)
and Task 8.3 (lines 871-895).

## 1. Step limit rule (read first)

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

## 2. Goal

Each attempt of an agent phase holds one governor slot of the class `agent` while its launch runs, and only then.
While the slot is withheld the phase says so on the run and waits; a stop ends that wait and parks the phase; the slot
is always given back when the launch ends, normally or by an error. A usage-limit wait, which runs between attempts,
holds no slot.

## 3. Inherited constraints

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

## 4. Behavior

### 4.1 `RunnerSettings.agents_max` — `unlit/modules/workflow/domain/dispatch.py`

`RunnerSettings` (frozen dataclass, lines 83-104) gains a last field `agents_max: int | None = None`: the most agent
slots this runner's process may hold at once; `None` leaves the limit to the machine's governor. The class docstring
names the field. Nothing in this card sets it to anything but the default outside the tests (card 8.8 sets it from the
profile).

### 4.2 `AgentRunnerService` — `unlit/modules/workflow/application/services/agent_runner.py`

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

### 4.3 Wiring — `unlit/bootstrap/app.py`

In `_workflow`, a `SlotWaitService(ports.slots, ports.journal, sleeper)` is built once (next to `sleeper =
edges.sleeper`) and passed as `slots=` to every `AgentRunnerService` the `agent_runner` factory builds. The settings'
`agents_max` stays `None` here. With the governor off (`Settings.resources` false), `ports.slots` grants a hold of `0`
at once and nothing changes for a run.

### 4.4 Test helpers

- `tests/modules/workflow/application/wired.py`: `walk_service(w)`'s `agent_runner` passes
  `slots=SlotWaitService(ports.slots, ports.journal, fakes.sleeper)`. `wired()` gains an optional keyword
  `governed: str | None = None`: when given, it is written as the machine file over a calm host by
  `tests/modules/workflow/application/services/governed_host.write_machine` (or the same files written by `wired.py`
  if the `xarch` test-import rules forbid that import), and the app is built with `wired_app(fakes, governed=True)`.
  The docstring names the keyword. Without it nothing changes.
- `tests/modules/workflow/application/services/test_agent_runner.py`: `a_wired_rig` passes `slots=` built the same
  way and gains `governed: str | None = None`, passed through to `wired()`.

## 5. Tests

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

## 6. Out of scope

- Setting `RunnerSettings.agents_max` from the profile or project (card 8.8).
- Gate slots for `run_suite`, `run_commands` and the verifications (cards 8.4-8.6).
- Recording the step's cost (card 9.3).
- Any change to `SlotWaitService`, the `resources` module, the events or `unlit status`.
- Moving the slot claim before the attempt folder or the attempt's `started` record; the parent plan wraps only the
  launch.
