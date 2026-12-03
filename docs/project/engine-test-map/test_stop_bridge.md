# Test map: `am` `tests/runtime/test_stop_bridge.py`

Source: `am` at `74cc2a0`, `tests/runtime/test_stop_bridge.py`, which tests the engine's use of `StopSignal`
(`src/agent_manager/runtime/engine.py`, `src/agent_manager/runtime/state.py`). Card `da7f6748` maps the whole file;
card `6215a331` proves the rows the engine drives.

## Findings

None. Every `am` test of this file has an `unlit` test that proves the same thing.

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `StopSignal` | `unlit/kernel/stop.py` (already in `unlit`; see [test_stop.md](test_stop.md)) |
| `runtime/state.py`: `RunDeps` | `unlit/modules/workflow/domain/run_state.py` |
| `runtime/engine.py`: `run_subtask`, `run_subtask_async`, `_run` | `WorkflowController.walk_subtask` (`WalkSubtask.stop`), `WalkService.walk`, `PygentsEngine.walk`, which registers the agent with the stop for the run |

## Tests

`R` is `tests/modules/workflow/domain/test_run_state.py`; `T` is `tests/modules/workflow/adapters/test_pygents_engine.py`;
`W` is `tests/modules/workflow/application/test_walk_task.py`; `WR` is
`tests/modules/workflow/application/test_walk_resume.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_the_walk_takes_a_stop_signal_and_no_other_stop:103` | reshaped | `tests/modules/workflow/contract/test_commands.py::test_walk_subtask_takes_a_stop_signal_and_no_other_stop` | the command's fields, not `run_subtask`'s signature |
| `test_run_deps_binds_the_stop_signal_seventh:108` | moved | `R::test_run_deps_binds_the_stop_signal_seventh` | |
| `test_a_trigger_from_one_subtask_parks_another_mid_phase:137` | reshaped | `T::test_a_trigger_from_one_walk_parks_another_mid_phase` | two walks on two threads share one `StopSignal` |
| `test_a_stop_triggered_before_the_run_parks_before_the_first_phase:194` | reshaped | `T::test_a_stop_already_requested_runs_no_phase`, `W::test_walk_task_stops` | row `a stop already triggered runs no phase` |
| `test_a_stop_triggered_in_the_last_phase_still_ends_done:224` | moved | `T::test_a_stop_in_the_last_phase_still_ends_done` | |
| `test_a_done_run_unregisters_its_agent:301` | reshaped | `T::test_every_exit_unregisters_the_agent_from_the_stop` | row `a done walk unregisters its agent` |
| `test_an_escalated_run_unregisters_its_agent:308` | reshaped | `T::test_every_exit_unregisters_the_agent_from_the_stop` | row `an escalated walk unregisters its agent` |
| `test_an_engine_error_unregisters_its_agent:315` | reshaped | `T::test_every_exit_unregisters_the_agent_from_the_stop` | row `an engine error unregisters the agent` |
| `test_a_crash_unregisters_its_agent:323` | reshaped | `T::test_every_exit_unregisters_the_agent_from_the_stop` | row `a base exception unregisters the agent` |
| `test_a_refused_resume_never_registers:330` | reshaped | `WR::test_a_refused_resume_leaves_the_card_walkable_and_never_registers` | |
