# Test map: `am` `tests/runtime/test_bridge.py`

Source: `am` at `74cc2a0`, `tests/runtime/test_bridge.py`, which tests `src/agent_manager/runtime/bridge.py`:
`call_agent`, `call_step`, `current_spawn_hook`. Card `da7f6748`.

No seam case exists for this card: the launcher's `steps.json` has no bridge call, so there is no `steps_seam_*.md`
for it.

## Findings

None.

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `runtime/bridge.py`: `call_agent`, `call_step` | `ThreadBridge.call_agent`, `ThreadBridge.call_step` in `unlit/modules/workflow/adapters/thread_bridge.py` |
| `runtime/bridge.py`: `current_spawn_hook` | `ThreadBridge.current_handle` (same file) |
| `runtime/bridge.py`: `_Call` | `LaunchHandle` of `harness`'s contract (`unlit/modules/harness/domain/published.py`) |
| `runtime/bridge.py`: `SpawnHook`, `last_spawned_for_tests` | not carried ([engine-deviations.md](../engine-deviations.md), "The bridge kills through the call's `LaunchHandle`") |

## Tests

`B` is `tests/modules/workflow/adapters/test_thread_bridge.py`; `H` is
`tests/modules/workflow/adapters/test_harness_launcher.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_cancelling_a_call_kills_its_process:21` | reshaped | `B::test_cancelling_a_call_kills_its_process` | a stub process the runner attaches, no real child; the deviation "The bridge kills through the call's `LaunchHandle`" |
| `test_cancelling_one_call_leaves_another_calls_process_alone:46` | reshaped | `B::test_cancelling_one_call_leaves_another_calls_process_alone` | stub processes; the other call is released and returns |
| `test_a_process_spawned_after_the_call_was_cancelled_is_killed_at_once:81` | reshaped | `B::test_a_process_attached_after_the_call_was_cancelled_is_killed_at_once` | an event replaces the 0.1 s sleep |
| `test_a_call_returns_the_runners_result_and_binds_a_hook_only_inside_it:108` | reshaped | `B::test_a_call_returns_the_runners_result_and_binds_a_handle_only_inside_it` | a handle, not a hook; two calls see two handles, neither killed |
| `test_a_runner_exception_propagates_unchanged:123` | moved | `B::test_a_runner_exception_propagates_unchanged` | also: the handle is not killed and is unbound afterwards |
| `test_call_step_runs_the_function_off_the_event_loop:134` | moved | `B::test_call_step_runs_the_function_off_the_event_loop` | also: no handle is bound inside a step in `am`; `unlit` binds one (a deviation) |

That a killed handle ends a real process group is `harness`'s, proved by
`tests/modules/harness/adapters/test_direct_launcher.py` and the `LaunchHandle` tests of
`tests/modules/harness/domain/test_published.py`.

## Added

- `B::test_a_call_step_exception_propagates_unchanged`: a step's exception is the same object; untested in `am`.
- `H::test_a_launch_inside_a_bridge_call_carries_the_calls_handle`: every launch of one bridge call carries that
  call's handle, unkilled after a normal return.
- `H::test_cancelling_a_bridge_call_kills_the_process_its_launch_started`: a cancelled bridge call reaches the process
  its `HarnessLauncher` launch attached.
