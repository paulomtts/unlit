# Test map: `am` `tests/runtime/test_compile.py`

Source: `am` at `74cc2a0`, `tests/runtime/test_compile.py`, which tests `src/agent_manager/runtime/compile.py`. Card
`5334e07d`.

## Findings

1. The G2 property (every derived agent turn outlives the run's launcher timeout) is proved over a workflow of the
   `task` workflow's shape built in the test, not over the real `task` workflow, which an adapter test cannot build
   (`DeclaredWorkflowsService` is `application/`); the real `task` through a derived compilation needs the adapter and
   the service together, which card 03.4.6.8's whole-subtask walk does. Closed by card `6215a331` (03.4.6.8).
2. `RunDeps.store`, `story_id` and `clock` are read by no tool. `WalkService` sets `story_id`, sets `clock` to its
   clock's `now` and `store` to `None`; the field stays for the positional order
   `tests/modules/workflow/domain/test_run_state.py::test_run_deps_binds_the_stop_signal_seventh` pins. None, by design.
3. `clear_cache` is not brought over: no test needs it (each test compiles under a workflow name of its own), and a
   cleared cache with the tools still registered would refuse to compile again. None, by design.
4. The exact prompt text of a looped-back phase, which `am`'s `test_blockers_loop_back_once_then_pass` asserts, is
   `render_prompt`'s, proved by the `feedback` rows of `tests/modules/workflow/application/logic/test_prompt.py`; here
   the renderer is a stub and the test pins the feedback it is handed. None, by design.

## Where each name went

| `am` name (`am:runtime/compile.py`) | `unlit` place |
|---|---|
| `Escalated` | `unlit/modules/workflow/domain/errors.py` |
| `Compiled`, `STEP_TIMEOUT` | `unlit/modules/workflow/adapters/workflow_compiler.py` |
| `compile_workflow`, `_build`, `_rename`, `_CACHE`, `_LOCK`, the tools `agent_phase` and `step_phase` | `unlit/modules/workflow/adapters/workflow_compiler.py::WorkflowCompiler` (`compile_workflow`, `_build`, `_rename`, `_compiled`, `_lock`) |
| `_fresh_loop_after` | `Workflow.fresh_loop_after` (`unlit/modules/workflow/domain/phases.py`) |
| `turn_allowance(runner)` | `RunDeps.turn_allowance` (`unlit/modules/workflow/domain/run_state.py`), set by `WalkService` from `turn_allowance(settings)` |
| `clear_cache` | not brought over (Finding 3) |
| `bridge.call_agent`, `bridge.call_step` | `ThreadBridge.call_agent`, `ThreadBridge.call_step` |
| `context.binding_table`, `context.encode` | `PoolCodec.binding_table`, `ContextCodec.encode` |
| `prompt.render_prompt` | `RunDeps.render` |
| `walk.run_one_step` | `RunDeps.steps.run` (`StepRunnerService.run`) |
| `walk._render_error` | the inline `"<class>: <text>"` |
| `store_db.StoreBusyError` | `JournalBusy` |
| `tests/runtime/conftest.py`'s `fresh_pygents` | a workflow name of each test's own (no fixture) |

## Tests

`T` is `tests/modules/workflow/adapters/test_workflow_compiler.py`. The phase rows `am` asserted (`started`, `done`,
`failed`) are `StepRunnerService`'s and `AgentRunnerService`'s, already pinned by
`tests/modules/workflow/application/services/test_step_runner.py` and
`tests/modules/workflow/application/services/test_agent_runner.py`; here the runners are stubs that record what they
are handed.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_linear_flow_stores_every_result:111` | reshaped | `T::test_linear_flow_stores_every_result` | the steps' results come from the stub; the phase rows are the step runner's |
| `test_an_agent_result_is_pooled_and_bound_into_the_next_step:131` | moved | `T::test_an_agent_result_is_pooled_and_bound_into_the_next_step` | |
| `test_skip_to_records_skipped_phases:151` | moved | `T::test_skip_to_records_skipped_phases` | the stub answers the `skip_to` |
| `test_best_effort_failure_is_a_warning:168` | reshaped | `T::test_best_effort_failure_is_a_warning` | the failure is the stub's outcome; the `failed` row is the step runner's |
| `test_a_gate_warning_lands_in_the_run_warnings:188` | reshaped | `T::test_a_gate_warning_lands_in_the_run_warnings` | the warning text is the step runner's; here it is carried into the run's warnings |
| `test_step_gate_verdict_escalates:200` | reshaped | `T::test_step_gate_verdict_escalates` | the verdict is the stub's outcome |
| `test_a_raising_step_escalates_with_the_rendered_error:216` | reshaped | `T::test_a_failed_step_escalates_with_its_detail` | the step runner renders a raising step into the outcome's detail |
| `test_turns_carry_the_phase_the_loop_and_a_timeout:230` | moved | `T::test_turns_carry_the_phase_the_loop_and_a_timeout` | |
| `test_launcher_timeout_derives_the_agent_turn_timeout:268` | moved | `T::test_launcher_timeout_derives_the_agent_turn_timeout` | the same 4 rows |
| `test_launcher_timeout_is_resolved_per_phase:284` | moved | `T::test_launcher_timeout_is_resolved_per_phase` | |
| `test_launcher_timeout_and_limit_wait_allowance_combine_in_the_turn_timeout:296` | moved | `T::test_launcher_timeout_and_limit_wait_allowance_combine_in_the_turn_timeout` | |
| `test_without_a_launcher_timeout_the_declared_timeout_is_kept_as_is:311` | moved | `T::test_without_a_launcher_timeout_the_declared_timeout_is_kept_as_is` | |
| `test_derived_turns_keep_g2_for_every_task_phase:322` | reshaped | `T::test_derived_turns_keep_g2_for_every_task_phase` | over a workflow of `task`'s shape (Finding 1) |
| `test_the_declared_timeouts_alone_do_not_carry_g2_for_a_raised_launcher:341` | reshaped | `T::test_the_declared_timeouts_alone_do_not_carry_g2_for_a_raised_launcher` | over a workflow of `task`'s shape (Finding 1) |
| `test_a_launcher_timeout_leaves_the_digest_and_tool_names_alone:349` | reshaped | `T::test_a_launcher_timeout_leaves_the_digest_and_tool_names_alone` | over a workflow of `task`'s shape; also pins that the cached compilation keeps no launcher timeout |
| `test_two_launcher_timeouts_never_leak_into_each_other:365` | moved | `T::test_two_launcher_timeouts_never_leak_into_each_other` | |
| `test_the_tools_are_registered_under_digest_suffixed_names:381` | moved | `T::test_the_tools_are_registered_under_digest_suffixed_names` | |
| `test_two_versions_of_one_workflow_compile_side_by_side:393` | moved | `T::test_two_versions_of_one_workflow_compile_side_by_side` | |
| `test_a_run_calls_its_own_workflows_callables_when_the_compilation_is_shared:404` | reshaped | `T::test_a_run_calls_its_own_workflows_phases_when_the_compilation_is_shared` | the step runner is handed the running workflow's own phase object |
| `test_two_threads_compiling_at_once_share_one_compilation:426` | reshaped | `T::test_two_threads_compiling_at_once_share_one_compilation` | the threads are released together by one `threading.Barrier` |
| `test_agent_phase_failure_escalates:449` | moved | `T::test_agent_phase_failure_escalates` | |
| `test_agent_phase_failure_s_result_reaches_escalated:463` | moved | `T::test_agent_phase_failure_s_result_reaches_escalated` | |
| `test_an_unexpected_runner_error_escalates_with_the_rendered_error:484` | moved | `T::test_an_unexpected_runner_error_escalates_with_the_rendered_error` | |
| `test_on_fail_loops_back_with_feedback_then_escalates_when_loops_run_out:499` | moved | `T::test_on_fail_loops_back_with_feedback_then_escalates_when_loops_run_out` | |
| `test_an_agent_phase_with_no_runner_injected_raises_the_old_engines_error:528` | reshaped | `T::test_an_agent_phase_with_no_runner_injected_raises_an_engine_error` | also pins that nothing is rendered and no adoption is taken |
| `test_blockers_loop_back_once_then_pass:574` | reshaped | `T::test_blockers_loop_back_once_then_pass` | the renderer is a stub: the feedback it is handed is pinned, not the prompt text (Finding 4) |
| `test_second_failure_escalates_validation:595` | moved | `T::test_second_failure_escalates_validation` | |
| `test_loop_count_is_in_the_queued_turn:619` | reshaped | `T::test_a_looped_turn_carries_its_loop_count` | read off the agent's running turn when the runner is called, with no thread events and no waiting |
| `test_each_critic_gets_its_own_loop:681` | moved | `T::test_each_critic_gets_its_own_loop` | |
| `test_a_later_critic_still_escalates_on_its_second_failure:693` | moved | `T::test_a_later_critic_still_escalates_on_its_second_failure` | |
| `test_a_critic_looping_back_past_an_earlier_critic_shares_its_loop:708` | moved | `T::test_a_critic_looping_back_past_an_earlier_critic_shares_its_loop` | |
| `test_after_and_goto_turns_carry_the_derived_timeout:771` | moved | `T::test_after_and_goto_turns_carry_the_derived_timeout` | |
| `test_a_skip_to_turn_carries_the_derived_timeout:785` | moved | `T::test_a_skip_to_turn_carries_the_derived_timeout` | |
| `test_tools_without_a_run_compilation_keep_the_declared_timeout:801` | moved | `T::test_tools_without_a_run_compilation_keep_the_declared_timeout` | |

## Added

- `T::test_a_step_phase_with_no_step_runner_raises_an_engine_error`,
  `T::test_an_agent_phase_with_no_renderer_raises_an_engine_error`: a run with no step runner or no renderer is refused
  with an `EngineError` naming the phase, and no adoption is taken.
- `T::test_a_render_error_propagates_and_nothing_is_dispatched`: a renderer's error reaches the caller as is.
- `T::test_a_journal_busy_from_the_runner_propagates`, `T::test_a_journal_busy_from_the_step_runner_propagates`: a
  busy journal is neither escalated nor looped back.
- `T::test_an_interrupted_limit_wait_runs_the_same_turn_again`: a stop during a usage-limit wait queues the same turn.
- `T::test_an_adopted_result_is_pooled_without_dispatching`, `T::test_an_adoption_the_runner_declines_dispatches`,
  `T::test_an_adopt_error_escalates`, `T::test_a_runner_without_adopt_dispatches_and_drops_the_adoption`,
  `T::test_a_step_turn_drops_the_carried_adoption`, `T::test_an_adoption_for_another_loop_is_dropped`: adoption.
- `T::test_the_running_phase_is_recorded`, `T::test_the_turn_allowance_grows_every_agent_turn`,
  `T::test_a_turn_for_an_unknown_phase_is_a_workflow_error`,
  `T::test_a_failed_best_effort_steps_gate_warnings_come_first`.
- `tests/modules/workflow/domain/test_errors.py::test_escalated_names_the_phase_and_the_detail`.
- `tests/modules/workflow/domain/test_phases.py::test_fresh_loop_after`,
  `tests/modules/workflow/domain/test_phases.py::test_fresh_loop_after_refuses_a_later_goto_to_no_phase`: the G4 rule.
- `tests/modules/workflow/domain/test_run_state.py::test_run_deps_start_with_no_adoption` also pins `steps is None`,
  `render is None` and `turn_allowance == 0.0`.
