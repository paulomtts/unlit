# Test map: `am` `tests/runtime/test_cancellation.py`

Source: `am` at `74cc2a0`, `tests/runtime/test_cancellation.py`, which tests the engine's cancel path
(`src/agent_manager/runtime/engine.py`, through `run_subtask_async`, the store and real `pygents` agents). Card
`da7f6748` maps the whole file; card `6215a331` proves its rows, a cancel reshaped to a walk killed by a
`BaseException`, which leaves the same resumable turn.

## Findings

1. There is no async entry to the walk (deviation "The walk is the workflow controller's `WalkSubtask`"), so the cancel
   and the resumable turn are proved apart: through the real composition, Ctrl-C on a card run and on a story run kills
   the agent's process before the run's lease is released (`tests/scenario/test_interrupted_run.py::test_ctrl_c_kills_the_agent_and_then_releases_the_run`); a killed walk's resumable turn is proved by `WR`.
   `unlit cancel`, a `StopSignal.request("cancel")` that parks, is the run commands'. Closed by the deviation
   [An interrupted run kills its agents](../engine-deviations.md#an-interrupted-run-kills-its-agents-and-keeps-its-lease-until-its-threads-return).

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `runtime/bridge.py` (the bridge part of the cancel path) | `ThreadBridge` in `unlit/modules/workflow/adapters/thread_bridge.py` ([test_bridge.md](test_bridge.md)) |
| `runtime/engine.py`: `run_subtask_async`, `_run` (the rest of the cancel path) | `PygentsEngine.walk` and `PygentsEngine._run` in `unlit/modules/workflow/adapters/pygents_engine.py`, through `WorkflowController.walk_subtask` |

## Tests

`H` is `tests/modules/workflow/adapters/test_harness_launcher.py`; `T` is
`tests/modules/workflow/adapters/test_pygents_engine.py`; `WR` is
`tests/modules/workflow/application/test_walk_resume.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_cancelling_mid_agent_phase_kills_the_process_and_leaves_a_resumable_turn:215` | reshaped | `WR::test_a_killed_walk_resumes_at_the_phase_it_died_in`, `H::test_cancelling_a_bridge_call_kills_the_process_its_launch_started`, `tests/scenario/test_interrupted_run.py::test_ctrl_c_kills_the_agent_and_then_releases_the_run` | a walk killed mid-dispatch stands in for the cancel (Finding 1) |
| `test_cancelling_mid_step_phase_leaves_a_resumable_turn:303` | reshaped | `WR::test_a_walk_killed_in_a_step_resumes_at_that_step` | |
| `test_a_resumed_run_cancelled_again_resumes_from_its_own_turn:330` | reshaped | `WR::test_a_walk_killed_twice_resumes_each_time_from_its_own_turn` | |
| `test_a_cancel_unregisters_the_agent_from_the_stop_signal:377` | reshaped | `T::test_every_exit_unregisters_the_agent_from_the_stop` | row `a base exception unregisters the agent` |
| `test_cancelling_one_subtask_leaves_a_concurrent_one_running:399` | reshaped | `T::test_a_crashed_walk_leaves_a_concurrent_one_running` | |
| `test_a_fresh_engine_built_agent_has_no_instance_hooks:469` | moved | `T::test_an_agent_the_engine_builds_has_no_instance_hooks` | |
| `test_an_agent_rebuilt_on_resume_has_no_instance_hooks:482` | moved | `T::test_an_agent_rebuilt_from_a_saved_state_has_no_instance_hooks` | |
