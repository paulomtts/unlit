# Test map: `am` `tests/runtime/test_stop_bridge.py`

Source: `am` at `74cc2a0`, `tests/runtime/test_stop_bridge.py`, which tests the engine's use of `StopSignal`
(`src/agent_manager/runtime/engine.py`, `src/agent_manager/runtime/state.py`). Card `da7f6748` maps the whole file.
The rows still `left` say which card brings the code they drive.

## Findings

1. A stop triggered from another subtask parks a running one, and every exit of a run unregisters its agent: no
   `unlit` test proves it, because the engine that registers the agent is not built. Closed by card `6215a331`
   (03.4.6.8).

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `StopSignal` | `unlit/kernel/stop.py` (already in `unlit`; see [test_stop.md](test_stop.md)) |
| `runtime/state.py`: `RunDeps` | `unlit/modules/workflow/domain/run_state.py` |
| `runtime/engine.py`: `run_subtask`, `run_subtask_async`, `_run` | `WorkflowController.walk_subtask` (`WalkSubtask.stop`), `WalkService.walk`, `PygentsEngine.walk`, which registers the agent with the stop for the run (cards 03.4.6.7 and 03.4.6.8) |

## Tests

`R` is `tests/modules/workflow/domain/test_run_state.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_the_walk_takes_a_stop_signal_and_no_other_stop:103` | reshaped | `tests/modules/workflow/contract/test_commands.py::test_walk_subtask_takes_a_stop_signal_and_no_other_stop` | the command's fields, not `run_subtask`'s signature |
| `test_run_deps_binds_the_stop_signal_seventh:108` | moved | `R::test_run_deps_binds_the_stop_signal_seventh` | |
| `test_a_trigger_from_one_subtask_parks_another_mid_phase:137` | left | — | card 03.4.6.8 (the engine's `_run` registers the agent and parks it) |
| `test_a_stop_triggered_before_the_run_parks_before_the_first_phase:194` | left | — | card 03.4.6.8 (the engine's `_run` parks the agent) |
| `test_a_stop_triggered_in_the_last_phase_still_ends_done:224` | left | — | card 03.4.6.8 (the engine's `_run` parks the agent) |
| `test_a_done_run_unregisters_its_agent:301` | left | — | card 03.4.6.8 (the engine's `_run` unregisters the agent) |
| `test_an_escalated_run_unregisters_its_agent:308` | left | — | card 03.4.6.8 (the engine's `_run` unregisters the agent) |
| `test_an_engine_error_unregisters_its_agent:315` | left | — | card 03.4.6.8 (the engine's `_run` unregisters the agent) |
| `test_a_crash_unregisters_its_agent:323` | left | — | card 03.4.6.8 (the engine's `_run` unregisters the agent) |
| `test_a_refused_resume_never_registers:330` | left | — | card 03.4.6.8 (the engine's `_run` registers the agent) |
