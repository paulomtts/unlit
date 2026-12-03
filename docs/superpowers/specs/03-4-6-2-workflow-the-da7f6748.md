# 03.4.6.2 workflow: the thread bridge and the stop signal

Card `da7f6748`, story S6 (the runtime) of phase 03 milestone 4. The second of the story's eight cards; it follows
`efdcbfa8` (state and context codec).

Parent designs, read first:

- `docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md` (the **milestone design**). Sections 3
  to 7 (l. 50-136) bind this card. In particular: §2, l. 35 (`runtime/... bridge ...` is brought over); §3, l. 69-72
  (`pygents` only in `workflow/adapters/`; "the thread bridge" is on the `adapters/` side of the line); §3, l. 74-75 (a
  port lands in the card whose code first uses it); §5, l. 101-106 (the `on_spawn` callback becomes a handle the caller
  can `kill`, carried in the `Launch` command); §6, l. 113-124 (the runtime rules: no test waits on the wall clock,
  cancellation tests wait on events; a defect is fixed and recorded); §7, l. 126-136 (how the tests come over).
- `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (the **phase design**), sections 5 to 7; §5 (the
  engine speaks as `unlit`), §7 (how `am`'s tests come over; the test map).
- `CLAUDE.md`, `AGENTS.md`, `docs/project/testing.md`, `docs/project/engine-test-map/README.md`,
  `docs/project/engine-deviations.md` (the section style, and the section "A launch carries a handle, not an `on_spawn`
  hook", l. 393-403, which defers to this card).

The `am` source is the pinned checkout `/home/mtts/Code/agent-manager-pin` (commit `74cc2a0`):
`src/agent_manager/runtime/bridge.py` (91 lines) and the tests `tests/runtime/test_bridge.py` (6 test functions),
`tests/runtime/test_stop_bridge.py` (10) and `tests/runtime/test_cancellation.py` (7). Read them; never edit them,
never import them.

## 1. What this card delivers

1. The thread bridge, `unlit/modules/workflow/adapters/thread_bridge.py`: `call_agent`, `call_step` and
   `current_handle`. A `call_agent` runs a blocking runner off the event loop, and when the awaiting task is cancelled
   it kills every process the runner's launches started, including one started after the cancel.
2. `HarnessLauncher` hands the running bridge call's handle to every `Launch` it makes inside that call, so a cancelled
   agent phase kills its harness process. Outside a bridge call it keeps handing a new handle per launch.
3. One pin for the stop signal's place in `RunDeps` (positional seventh field).
4. The reshaped `am` tests (§6), three new test maps (§7), one new deviation section and the amendment of an existing
   one (§5).

"The stop signal" of the card title is already in `unlit` (`unlit/kernel/stop.py`, milestone 1, map
`docs/project/engine-test-map/test_stop.md`): nothing of it is brought over here. What `am`'s `test_stop_bridge.py`
and `test_cancellation.py` prove is the engine's use of the bridge and the stop signal; that engine is not built yet
(§2), so those rows are `left` to the cards that build it.

## 2. Out of scope

- **The engine and everything that calls the bridge.** The walk (`c4d3cf88`, 03.4.6.3; `ce03275f`, 03.4.6.4), the
  checkpoint hooks (`3a6bd80f`, 03.4.6.5), compile (`5334e07d`, 03.4.6.6; the only `am` caller of `call_agent` and
  `call_step`, `runtime/compile.py:199,211,250`), the engine's entry (`e12a99f9`, 03.4.6.7: `run_subtask`,
  `run_subtask_async`) and its loop (`6215a331`, 03.4.6.8: `_run`, which registers the agent with the `StopSignal` and
  unregisters it on every exit). After this card, `call_agent` and `call_step` have no caller outside tests; only
  `current_handle` has one (`HarnessLauncher`).
- **The stop signal** (`unlit/kernel/stop.py`): unchanged.
- **`LaunchHandle`** (`unlit/modules/harness/domain/published.py:41-80`, exported by `harness`'s `contract/`) is the
  per-call record of started processes and the kill; it is reused, not re-implemented. `Spawned`
  (`published.py:28-38`), the detacher's handle, which the card text names by mistake, is unrelated and not used.
- **No port, no fake, no service.** No Protocol is added to `application/ports/` (the bridge has no application-side
  user yet; milestone design l. 74-75). `AgentRunnerService`, `AgentLauncher` and the controller and `contract/` of
  `workflow` are untouched; bootstrap wiring is untouched.
- **No change to `harness`.** Its contract already carries `Launch.handle` and its launcher already attaches every
  process it starts to the handle before any wait (`harness/adapters/local_process_launcher.py:37-43`).
- **Milestone 4's section of the map README** is story S7's (`b71967cd`); the three new maps are not added to any
  README table.
- **No step seam replay**: the bridge brings no step (`steps.json` has no bridge call), so there is no
  `steps_seam_*.md`.

## 3. Inherited constraints

- Placement by the profile; `uv run xarch where <path>` before creating any file (milestone design l. 52-53).
  Checked on this card's base: `unlit/modules/workflow/adapters/thread_bridge.py` is `adapters/` of `workflow` (may
  import its own `adapters/`, `application/ports/`, `domain/`, `kernel/`, `infra/`, any module's `contract/`; libraries
  `sqlmodel`, `pygents`, `grafo`); `tests/modules/workflow/adapters/test_thread_bridge.py` is the **unit** tier.
- A file of `workflow/adapters/` must import an outside package, `infra/` or a `contract/`
  (`parts.adapters.imports.must`, see `docs/project/engine-test-map/test_state.md` Finding 2): `thread_bridge.py`
  imports `LaunchHandle` from `unlit.modules.harness.contract`, which meets it. It imports no `pygents`.
- `HarnessLauncher` may import `thread_bridge` (an adapter importing its own module's adapter).
- The unit tier touches nothing: no I/O, no clock, no fakes (`docs/project/testing.md` §1, l. 37). So the bridge's
  tests start **no real process**: a runner attaches stub `Killable`s (any object with `kill()`, the Protocol of
  `published.py:41-46`) to the call's handle. Threads are allowed (the bridge exists to use them).
- No wall clock (milestone design l. 116-120; `tests/architecture/test_no_wall_clock.py`): no `time.sleep`, no
  `asyncio.sleep` to order events, no assertion on a duration. Every ordering is made by a `threading.Event` the test
  waits on. A wait on an event that a bug could leave unset carries the repository's hang guard,
  `HANG_GUARD = 30.0` declared in the test file (as `tests/acceptance/test_workflow_board.py:15` and
  `tests/modules/harness/adapters/lock_children.py:13` do), written `assert event.wait(HANG_GUARD)` or
  `assert await asyncio.to_thread(event.wait, HANG_GUARD)`: the guard turns a deadlock into a failure, it is never the
  thing measured.
- The repository has no `pytest-asyncio` (`pyproject.toml:28-30`): every async test is a plain `def test_...` that
  runs an `async def` scenario with `asyncio.run(...)`, as `tests/modules/workflow/adapters/test_pool_codec.py` does.
  `asyncio.run` waits for the default executor's threads at shutdown, so every scenario leaves no worker thread
  blocked when it returns (each runner ends once its stub is killed or its release event is set).
- Code is brought over as it is: the layout changes, never what it does, except as §5 records (milestone design
  l. 122-124; `CLAUDE.md`).
- The bridge carries no text a person or agent sees; nothing to rename to `unlit`.
- Tests reshaped to `docs/project/testing.md`: in their folder's tier, no private names (no `_local`, no
  `_Call`), nothing skipped or `xfail`.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only (no `am`, no history, no card ids).
- Gates: `timeout 600 uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green.

## 4. Behaviour

### 4.1 `thread_bridge.py` (`unlit/modules/workflow/adapters/thread_bridge.py`)

The module docstring states the contract: the one door between the event loop and blocking engine code; a worker
thread cannot be stopped, so a cancelled `call_agent` kills what its runner launched.

**`current_handle() -> LaunchHandle | None`**

- Inside the runner of a `call_agent` (on the worker thread that runs it, for the whole runner, including code the
  runner calls synchronously), returns that call's `LaunchHandle`.
- Everywhere else returns `None`: on the event loop's thread, in another `call_agent`'s runner (which sees its own
  handle), inside a `call_step` function, on a worker thread after the runner returned or raised, and on any thread
  that never ran a runner.
- Implementation is free (a `threading.local` cleared in a `finally`, or a `ContextVar` set inside the worker; note
  `asyncio.to_thread` copies the caller's context), provided the binding is undone when the runner ends, so a reused
  pool thread never sees a stale handle.

**`async call_agent(runner, phase, context, rendered) -> Any`**

`runner` is a `Callable[[Any, Any, Any], Any]`.

1. Makes one new `LaunchHandle` for this call, before the worker starts.
2. Runs `runner(phase, context, rendered)` on a worker thread (`asyncio.to_thread`), with `current_handle()` bound to
   the call's handle for the runner's whole run.
3. Returns the runner's return value as it is.
4. An exception the runner raises propagates unchanged (the same object); the handle is not killed.
5. When the awaiting task is cancelled (`asyncio.CancelledError` while awaiting the worker): calls `handle.kill()`,
   which asks every process attached so far to die, once each, then re-raises the `CancelledError`. The worker thread
   is not waited for. A process the runner attaches to the handle after the cancel is asked to die the moment it is
   attached (`LaunchHandle.attach` on a killed handle).
6. Two concurrent calls have two different handles: cancelling one kills nothing of the other.

**`async call_step(fn, kwargs) -> Any`**

`fn` is a `Callable[..., Any]`, `kwargs` a `Mapping[str, Any]`. Runs `fn(**kwargs)` on a worker thread and returns its
value; an exception propagates unchanged. It binds no handle (`current_handle()` is `None` inside `fn`) and a cancel
kills nothing.

Not carried: `am`'s `SpawnHook`, `_Call`, `current_spawn_hook` and `last_spawned_for_tests` (§5, D1).

### 4.2 `HarnessLauncher.launch` (`unlit/modules/workflow/adapters/harness_launcher.py`)

The only change: the `Launch` it sends carries `current_handle()` when that is not `None`, else a new `LaunchHandle()`.
So:

- inside a bridge call, every launch of that call (a retry included) carries the same handle, the call's; the adapter
  still never kills it;
- outside a bridge call, every launch gets a new, unkilled handle, as today
  (`test_every_launch_gets_a_fresh_unkilled_handle` stays as it is and passes).

The class and method docstrings change from "a new handle" to this rule. Errors, the build, and the result mapping
are unchanged.

### 4.3 What a cancel looks like end to end (for the reader; proved in §6.2)

The engine (later cards) calls `call_agent(agent_runner, ...)`; the runner's `AgentRunnerService` calls
`AgentLauncher.launch` on the same worker thread; `HarnessLauncher` puts the call's handle into `Launch`; `harness`'s
launcher attaches the started process (`GroupKill`, which kills the process group) before it waits. Cancelling the task
kills the handle, which kills the group, and the launcher's wait returns with the kill's outcome.

## 5. Deviations

Each in `docs/project/engine-deviations.md`, in that file's style: **`am`**, **`unlit`**, **Differs from**,
**Commit** (the implementer's commit), **Milestone 5**.

- **D1. New section: "The bridge kills through the call's `LaunchHandle`".**
  - `am`: each `call_agent` keeps its own `_Call` list of `Popen`s, filled through a per-thread `on_spawn` hook
    (`current_spawn_hook()`) that the launcher calls, and kills each with `launcher.kill_tree`; a module global,
    `last_spawned_for_tests()`, exposes the last process any call spawned, for tests.
  - `unlit`: each `call_agent` makes one `LaunchHandle` (`harness` contract) and binds it for its runner;
    `current_handle()` reads it; the cancel is `handle.kill()`; the launcher attaches what it starts to the handle. The
    observable behaviour is the same (killed on cancel, killed at once when started after the cancel, another call
    untouched). No test-only global exists: tests record the processes they attach.
  - Differs from: `am` `runtime/bridge.py:28-91`; `am` tests `tests/runtime/test_bridge.py:21,46,81` (which read
    `last_spawned_for_tests` and spawn real sleepers). The `unlit` pins are §6.1's three cancel tests.
  - Milestone 5: the replay need expect nothing (no recording sees the hook or the handle).
- **D2. Amend the existing section "A launch carries a handle, not an `on_spawn` hook"** (l. 393-403): its `unlit`
  paragraph now says `HarnessLauncher` hands each `Launch` the running bridge call's handle (`current_handle()`), so
  every launch of one call shares it, or a new `LaunchHandle` outside a bridge call; it is never killed by the adapter.
  Replace the sentence "Reaching the handle to cancel a running attempt is the bridge's (card `da7f6748`)." with the
  pin `tests/modules/workflow/adapters/test_harness_launcher.py::test_a_launch_inside_a_bridge_call_carries_the_calls_handle`
  next to the existing one, and add this card's commit to its **Commit** line.

Nothing else changes. In particular, like `am`, only `asyncio.CancelledError` kills the handle; any other exception
leaves it alone.

## 6. Tests

All unit tier. Names are suggestions; the meaning is fixed. Each test runs its scenario with `asyncio.run`.

A shared stub in `test_thread_bridge.py` (and an equivalent one in `test_harness_launcher.py`, since a test file
imports no other test file's names unless a helper module is placed where `xarch where` allows; a small duplicate is
fine): `Process`, with `kill()` that counts its calls (`kills: int`) and sets a `threading.Event` (`killed`). A runner
that "runs a process" attaches a `Process` to `current_handle()` and then waits `process.killed.wait(HANG_GUARD)`, so it
ends as soon as it is killed.

### 6.1 `tests/modules/workflow/adapters/test_thread_bridge.py` (unit: the adapter's own behaviour)

- `test_cancelling_a_call_kills_its_process` (reshaped from `am`): the runner attaches a `Process`, sets `started`,
  waits to be killed, then sets `finished`. The scenario starts `call_agent` as a task, awaits `started`, cancels the
  task, and `await task` raises `CancelledError`; then `finished` is set (awaited) and `process.kills == 1`.
- `test_cancelling_one_call_leaves_another_calls_process_alone` (reshaped): two calls `a` and `b`, each attaching its
  own `Process`; both `started` events awaited; `a` cancelled and raises `CancelledError`; `a`'s process
  `kills == 1`, `b`'s `kills == 0` and `b` is still running (not done). Then `b`'s runner is released (its `release`
  event set; it returns `"b-done"`), and `await b == "b-done"` with `b`'s process `kills == 0`.
- `test_a_process_attached_after_the_call_was_cancelled_is_killed_at_once` (reshaped; `am`'s `asyncio.sleep(0.1)`
  replaced by an event): the runner sets `entered`, waits `go`, attaches a `Process`, records `process.kills` right
  after `attach` returns into a list, and sets `finished`. The scenario awaits `entered`, cancels, sees
  `CancelledError`, sets `go`, awaits `finished`: the recorded count is `[1]` (killed inside `attach`, before the
  runner went on).
- `test_a_call_returns_the_runners_result_and_binds_a_handle_only_inside_it` (reshaped from `am`'s
  `..._binds_a_hook_only_inside_it`): `call_agent(runner, "explore", {"k": 1}, "brief")` returns
  `{"phase": "explore", "context": {"k": 1}, "rendered": "brief"}`; inside, `current_handle()` was a `LaunchHandle`
  with `killed` `False`; after it, `current_handle()` is `None` on the loop's thread and in a fresh
  `asyncio.to_thread(current_handle)`. Two sequential calls saw two different handles (`is not`), and neither is
  killed after a normal return.
- `test_a_runner_exception_propagates_unchanged` (moved): the runner raises an
  `AgentPhaseFailed("review", outcome="gate_failed", detail="blocked")`
  (`unlit/modules/workflow/domain/errors.py:6`); `pytest.raises` catches that very object (`is`); the handle the
  runner saw is not killed, and `current_handle()` is `None` in a following `asyncio.to_thread(current_handle)`.
- `test_call_step_runs_the_function_off_the_event_loop` (moved, with an added assertion): `call_step(fn, {"x": 1})`
  returns `(1, <thread id>)` with the thread id different from the loop's; inside `fn`, `current_handle()` is `None`.
- `test_a_call_step_exception_propagates_unchanged` (added): `fn` raises a `ValueError`; `call_step` raises the same
  object.

### 6.2 `tests/modules/workflow/adapters/test_harness_launcher.py` (unit: the adapter's translation, stub harness)

The existing four tests stay unchanged. Added:

- `test_a_launch_inside_a_bridge_call_carries_the_calls_handle`: inside a `call_agent` runner, `HarnessLauncher` with
  the file's `Answering` stub launches `DISPATCH` twice; both sent `Launch.handle`s are the same object as the
  `current_handle()` the runner read, and it is not killed after the call returns.
- `test_cancelling_a_bridge_call_kills_the_process_its_launch_started`: a stub harness whose `launch(cmd)` attaches a
  `Process` to `cmd.handle`, sets `started`, waits for the process to be killed (`HANG_GUARD`) and answers `EXITED`.
  The runner calls `HarnessLauncher(stub).launch(DISPATCH, mode="direct", stdout_path=LOG)`. The scenario awaits
  `started`, cancels the task (`CancelledError`), awaits the runner's `finished` event: the process's `kills == 1`.
  This is the end-to-end proof that a cancelled agent phase reaches its harness process (§4.3).

### 6.3 `tests/modules/workflow/domain/test_run_state.py` (unit: a value)

Added:

- `test_run_deps_binds_the_stop_signal_seventh` (moved from `am` `test_stop_bridge.py:108`): `RunDeps("workflow",
  "store", "story", "subtask", None, clock, stop)` built positionally has `deps.stop is stop` (a `StopSignal()` from
  `unlit/kernel/stop.py`; `clock = lambda: None`).

`am`'s bridge tests that spawn real `sys.executable -c` sleepers and read `Popen.poll()` are not reproduced with real
processes: that a killed handle ends a real process group is `harness`'s, proved by its launcher tests
(`tests/modules/harness/adapters/test_direct_launcher.py` and the `LaunchHandle` tests of
`tests/modules/harness/domain/test_published.py`).

## 7. Test maps and findings

Three new files in `docs/project/engine-test-map/`, in the style of `test_state.md` (a `Source:` line naming the `am`
path at `74cc2a0`, the source it tests, and card `da7f6748`; `## Findings`; `## Where each class went`; `## Tests` with
columns `am test | verdict | unlit test | note`, the `am` test written `name:line`, aliases declared as
`` `X` is `tests/...py` ``; `## Added` for added tests). Every non-`left` row names a test that exists; every finding
ends with its closing (`Closed by card ...`, `Milestone 5`, `the maintainer's call`, `None, by design`). This card is
the only one naming these three `am` files, so it writes every row; a `left` row's note names the card that brings the
code, written `card 03.4.6.7` or `card 03.4.6.8`, which replaces the row.

**`test_bridge.md`** (6 rows, none `left`). Where each class went: `call_agent`, `call_step` →
`unlit/modules/workflow/adapters/thread_bridge.py`; `current_spawn_hook` → `current_handle` (same file); `_Call` →
`LaunchHandle` of `harness`'s contract (`unlit/modules/harness/domain/published.py`); `SpawnHook`,
`last_spawned_for_tests` → not carried (D1). Aliases: `B` is `tests/modules/workflow/adapters/test_thread_bridge.py`; `H` is
`tests/modules/workflow/adapters/test_harness_launcher.py`. Rows:

| `am` test | verdict | `unlit` test |
|---|---|---|
| `test_cancelling_a_call_kills_its_process:21` | reshaped | `B::test_cancelling_a_call_kills_its_process` (stub process, no real child; D1) |
| `test_cancelling_one_call_leaves_another_calls_process_alone:46` | reshaped | `B::test_cancelling_one_call_leaves_another_calls_process_alone` |
| `test_a_process_spawned_after_the_call_was_cancelled_is_killed_at_once:81` | reshaped | `B::test_a_process_attached_after_the_call_was_cancelled_is_killed_at_once` (an event replaces the 0.1 s sleep) |
| `test_a_call_returns_the_runners_result_and_binds_a_hook_only_inside_it:108` | reshaped | `B::test_a_call_returns_the_runners_result_and_binds_a_handle_only_inside_it` |
| `test_a_runner_exception_propagates_unchanged:123` | moved | `B::test_a_runner_exception_propagates_unchanged` |
| `test_call_step_runs_the_function_off_the_event_loop:134` | moved | `B::test_call_step_runs_the_function_off_the_event_loop` |

`## Added`: `B::test_a_call_step_exception_propagates_unchanged`,
`H::test_a_launch_inside_a_bridge_call_carries_the_calls_handle`,
`H::test_cancelling_a_bridge_call_kills_the_process_its_launch_started`. Findings: none (write "None." as the other
maps do).

**`test_stop_bridge.md`** (10 rows). Where each class went: the file tests the engine's use of `StopSignal`
(`unlit/kernel/stop.py`, already in `unlit`) and `RunDeps` (`unlit/modules/workflow/domain/run_state.py`). Rows:

- `test_the_walk_takes_a_stop_signal_and_no_other_stop:103`: `left`, card 03.4.6.7 (`run_subtask`,
  `run_subtask_async`).
- `test_run_deps_binds_the_stop_signal_seventh:108`: `moved`, `R::test_run_deps_binds_the_stop_signal_seventh`
  (`R` is `tests/modules/workflow/domain/test_run_state.py`).
- `test_a_trigger_from_one_subtask_parks_another_mid_phase:137`, `test_a_stop_triggered_before_the_run_parks_before_the_first_phase:194`,
  `test_a_stop_triggered_in_the_last_phase_still_ends_done:224`, `test_a_done_run_unregisters_its_agent:301`,
  `test_an_escalated_run_unregisters_its_agent:308`, `test_an_engine_error_unregisters_its_agent:315`,
  `test_a_crash_unregisters_its_agent:323`, `test_a_refused_resume_never_registers:330`: `left`, card 03.4.6.8 (the
  engine's `_run` registers and unregisters the agent and parks it).

Findings:

1. A stop triggered from another subtask parks a running one, and every exit of a run unregisters its agent: no
   `unlit` test proves it, because the engine that registers the agent is not built. Closed by card 03.4.6.8.

**`test_cancellation.md`** (7 rows), all `left`, card 03.4.6.8 (they drive `run_subtask_async`, the store and real
`pygents` agents): `test_cancelling_mid_agent_phase_kills_the_process_and_leaves_a_resumable_turn:215` (note: the
kill half is proved at the bridge level by `H::test_cancelling_a_bridge_call_kills_the_process_its_launch_started`; the
resumable turn is the engine's), `test_cancelling_mid_step_phase_leaves_a_resumable_turn:303`,
`test_a_resumed_run_cancelled_again_resumes_from_its_own_turn:330`,
`test_a_cancel_unregisters_the_agent_from_the_stop_signal:377`,
`test_cancelling_one_subtask_leaves_a_concurrent_one_running:399`,
`test_a_fresh_engine_built_agent_has_no_instance_hooks:469`,
`test_an_agent_rebuilt_on_resume_has_no_instance_hooks:482`. Where each class went: the file tests the engine's
cancel path; the bridge part is `thread_bridge.py`. Findings:

1. A cancelled subtask leaves a resumable turn, and a resumed run cancelled again resumes from its own turn: no
   `unlit` test proves it yet. Closed by card 03.4.6.8.
2. An agent built or rebuilt by the engine carries no instance hooks (the checkpoint hooks are class-level). Closed by
   card 03.4.6.8.

## 8. Review focus (inputs the spec implies that are easy to get wrong)

1. A reused pool thread must not keep a stale handle after a runner ends, normally or by an exception (§6.1, the
   `current_handle()` is `None` checks after a return and after a raise).
2. A cancel that lands before the runner attaches anything still kills what it attaches later (§6.1, the third test):
   the handle must exist before the worker starts, not be created inside it.
3. Two concurrent calls must not share a handle (§6.1, the second test).
4. Every test leaves no worker thread blocked when `asyncio.run` returns; otherwise the suite hangs at executor
   shutdown. Each blocking runner ends on its stub's `killed` or a `release` event.
5. `test_every_launch_gets_a_fresh_unkilled_handle` must still pass unchanged.

## 9. For the planner

Two tasks, each with its own test cycle:

1. The bridge (§4.1) with `test_thread_bridge.py` (§6.1), and the `RunDeps` seventh-field pin (§6.3).
2. `HarnessLauncher` reads `current_handle()` (§4.2) with the two added tests of §6.2; the deviation section D1 and the
   amendment D2 (§5); the three maps (§7).

Each task runs `uv run xarch where <path>` before it creates a file and ends with the three gates green.

## 10. Done when

- `thread_bridge.py` behaves as §4.1 and `HarnessLauncher` as §4.2; the tests of §6 exist and pass; the existing tests
  of `test_harness_launcher.py` and `test_run_state.py` are unchanged.
- `test_bridge.md`, `test_stop_bridge.md` and `test_cancellation.md` exist as §7 says; D1 is a section of
  `docs/project/engine-deviations.md` and D2 amends the existing one.
- `timeout 600 uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` are green.
