# Test map: `am` `tests/test_engine.py`

Source: `am` at `74cc2a0`, `tests/test_engine.py`, which tests `src/agent_manager/runtime/engine.py` and, through it,
`runtime/walk.py` and `runtime/compile.py`. Card `e12a99f9`; the whole walks, the clock rows, the stop matrix and the
busy-store matrix are card `6215a331`'s.

## Findings

1. The walk's real composition (`RunstoreJournal`, `SystemClock`, `HarnessLauncher`, the git adapter) was not built.
   `_workflow` in `unlit/bootstrap/app.py` builds `WalkService` over them, and no fake of `unlit`'s own code stands in
   for them. Closed by card `67fd98f3`:
   `tests/acceptance/test_composition.py::test_a_walk_reads_the_repositorys_documents_through_the_reader` walks through
   that composition.
2. `SavedCheckpoint.kept_commands` has no caller outside tests: the resume report reads the kept suite with `runs`'
   `kept_suite` (same rule over `RunCheckpoint.agent`,
   `tests/modules/runs/application/logic/test_kept_suite.py::test_kept_suite`), because `runs` may not import
   `workflow`'s domain; `SavedCheckpoint.kept_commands` stays `workflow`'s. None, by design.
3. `am`'s default clock is not brought over: the walk is always given its `Clock`. `build_app` makes one `SystemClock`
   and `_workflow` gives it to the walk. Closed by card `67fd98f3`:
   `tests/acceptance/test_composition.py::test_a_walk_reads_the_repositorys_documents_through_the_reader`.
4. The controller's `JournalBusy` to `WalkBusy` clause (`unlit/modules/workflow/application/controller.py`) has no
   workflow-tier test since `U::test_walk_subtask[a busy journal is busy]` went with the fake engine: the real journal
   answers `JournalBusy` only after `BusyRetry`'s real sleeps, which a workflow test may not spend. The clause is reached
   end to end through the real composition, where a foreign writer holds the store's lock and the walker answers
   `RecordsRefusedError` with the store's `StoreBusyError`
   (`tests/acceptance/test_composition.py::test_a_busy_journal_crosses_the_walker_as_the_stores_refusal`), and a busy
   journal is proved below the controller by `T::test_a_busy_journal_triggers_the_stop_and_propagates` and
   `tests/modules/workflow/adapters/test_runstore_journal.py::test_a_busy_refusal_is_journal_busy`. None, by design.

## Where each name went

| `am` name (`am:runtime/engine.py`) | `unlit` place |
|---|---|
| `CheckpointMismatch` | `unlit/modules/workflow/domain/errors.py` |
| `pending_phase` | `NextTurn.of` (`unlit/modules/workflow/domain/checkpoint.py`) |
| `kept_commands` | `SavedCheckpoint.kept_commands` (`unlit/modules/workflow/domain/checkpoint.py`) |
| `store.checkpoints.Checkpoint` | `SavedCheckpoint` |
| `run_subtask`, `run_subtask_async` | `WorkflowController.walk_subtask` (`unlit/modules/workflow/application/controller.py`), through `WalkService.walk` (`unlit/modules/workflow/application/services/walk_service.py`) and `PygentsEngine.walk` (`unlit/modules/workflow/adapters/pygents_engine.py`) |
| `_worktree_kept` | `WalkService`, with the texts of `unlit/modules/workflow/application/logic/resume.py` |
| `_run`, `_collect` | `PygentsEngine` |
| `_forget` | `PygentsEngine.forget` |
| `worktree.ensure` (the injected `ensure_worktree`) | `WorktreeService.ensure` |
| `store_db.StoreBusyError` | `JournalBusy` |
| `walk._render_error` | the inline `"<class>: <text>"` |
| `context.SUBTASK`, `context.SKIPPED` | `unlit/modules/workflow/domain/context_codec.py` |

## Tests

`T` is `tests/modules/workflow/adapters/test_pygents_engine.py`; `U` is
`tests/modules/workflow/application/test_walk_subtask.py`; `C` is
`tests/modules/workflow/adapters/test_workflow_compiler.py`; `R` is
`tests/modules/workflow/application/services/test_step_runner.py`; `G` is
`tests/modules/workflow/application/services/test_gate_evaluation.py`; `B` is
`tests/modules/workflow/application/logic/test_binding.py`; `SC` is
`tests/modules/workflow/application/logic/test_subtask_context.py`; `DP` is
`tests/modules/workflow/application/logic/test_document_paths.py`; `P` is
`tests/modules/workflow/application/logic/test_prompt.py`; `RL` is
`tests/modules/workflow/application/logic/test_resume.py`; `PC` is `tests/modules/workflow/adapters/test_pool_codec.py`;
`SS` is `tests/modules/workflow/domain/test_subtask_summary.py`; `W` is
`tests/modules/workflow/application/test_walk_task.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_subtask_context_renames_the_model_fields_the_steps_ask_for:73` | moved | `SC::test_subtask_context_renames_the_record_fields_the_steps_ask_for` | |
| `test_the_cards_land_under_the_details_keys_and_leave_the_id_string_alone:89` | moved | `SC::test_the_cards_land_under_the_details_keys_and_leave_the_id_string_alone` | |
| `test_the_new_context_keys_are_reserved_against_a_same_named_phase:103` | reshaped | `SC::test_every_key_the_engine_sets_is_reserved`, `B::test_gate_values` | the reserved phase name keeps the context's value |
| `test_the_base_branch_alias_is_the_same_string_the_steps_bind_as_base:114` | moved | `SC::test_the_base_branch_alias_is_the_same_string_the_steps_bind_as_base` | |
| `test_bind_arguments_passes_only_the_parameters_the_callable_declares:122` | reshaped | `B::test_bind_arguments` | row `only declared parameters are bound` |
| `test_bind_arguments_lets_declared_args_override_the_context:136` | reshaped | `B::test_bind_arguments` | row `args overlay values` |
| `test_bind_arguments_skips_optional_parameters_nothing_supplies:151` | reshaped | `B::test_bind_arguments` | row `a default fills a missing value` |
| `test_bind_arguments_names_phase_function_and_parameter_for_a_missing_required:162` | reshaped | `B::test_bind_arguments_refuses` | row `a required parameter with no value` |
| `test_bind_arguments_refuses_an_args_key_the_callable_does_not_declare:184` | reshaped | `B::test_bind_arguments_refuses` | row `an args key the function does not take` |
| `test_bind_arguments_refuses_a_positional_only_parameter:201` | reshaped | `B::test_bind_arguments_refuses` | row `a positional-only parameter` |
| `test_bind_arguments_binds_the_merge_completed_gate_from_a_gate_table:214` | reshaped | `B::test_gate_values`, `B::test_bind_arguments` | a gate is bound from `gate_values` by name |
| `test_the_engine_can_bind_mark_validated_out_of_the_subtask_context:235` | reshaped | `SC::test_a_step_binds_only_its_own_parameters_out_of_the_context` | |
| `test_the_engine_can_bind_the_docs_commit_step_out_of_the_subtask_context:260` | reshaped | `SC::test_a_step_binds_only_its_own_parameters_out_of_the_context` | |
| `test_the_engine_can_bind_the_workflows_args_to_the_rollup_step:296` | reshaped | `B::test_bind_arguments`, `SC::test_a_step_binds_only_its_own_parameters_out_of_the_context` | |
| `test_binding_rejects_an_args_key_the_rollup_step_does_not_take:317` | reshaped | `B::test_bind_arguments_refuses` | |
| `test_phases_run_in_document_order:401` | reshaped | `C::test_linear_flow_stores_every_result`, `T::test_a_clean_walk_ends_done_with_every_result` | |
| `test_a_phase_result_is_bound_into_a_later_phase:430` | reshaped | `C::test_an_agent_result_is_pooled_and_bound_into_the_next_step` | |
| `test_declared_args_reach_the_step_as_a_keyword:454` | reshaped | `B::test_bind_arguments` | row `args overlay values` |
| `test_a_step_is_called_with_only_the_parameters_it_declares:475` | reshaped | `SC::test_a_step_binds_only_its_own_parameters_out_of_the_context`, `B::test_bind_arguments` | |
| `test_every_state_edge_is_journalled_before_the_row_is_written:499` | reshaped | `R::test_a_clean_step_is_recorded_started_then_done` | the journal is the `StepJournal` port |
| `test_no_attempt_row_is_written_for_a_deterministic_phase:521` | reshaped | `R::test_a_clean_step_is_recorded_started_then_done` | the step runner records phases only |
| `test_a_phase_named_like_a_context_key_runs_but_never_clobbers_it:536` | reshaped | `PC::test_a_pooled_result_under_a_reserved_key_never_replaces_the_seed`, `B::test_gate_values` | |
| `test_a_raising_step_escalates_and_the_exception_does_not_propagate:577` | reshaped | `R::test_a_broken_verdict_goes_through_the_catch_all`, `C::test_a_failed_step_escalates_with_its_detail` | |
| `test_a_binding_failure_escalates_without_calling_the_step:605` | reshaped | `R::test_an_unbindable_step_fails_before_it_is_called`, `C::test_a_failed_step_escalates_with_its_detail` | |
| `test_a_non_mapping_step_result_escalates:625` | reshaped | `R::test_a_step_returning_a_non_mapping_fails_with_the_engine_error` | |
| `test_a_failed_phase_result_is_not_offered_to_later_phases:642` | reshaped | `R::test_a_failed_outcome_carries_no_result_and_no_skip`, `C::test_best_effort_failure_is_a_warning` | |
| `test_a_passing_gate_lets_the_walk_continue:663` | reshaped | `G::test_evaluate_gates`, `R::test_a_clean_step_is_recorded_started_then_done` | |
| `test_a_warning_gate_continues_and_surfaces_the_warning:690` | reshaped | `R::test_a_warning_gate_passes_with_its_warning`, `C::test_a_gate_warning_lands_in_the_run_warnings` | |
| `test_a_failing_gate_escalates_and_stops_the_walk:715` | reshaped | `R::test_a_fail_verdict_is_recorded_with_its_message`, `C::test_step_gate_verdict_escalates` | |
| `test_a_warning_before_a_failing_gate_survives_into_the_summary:746` | reshaped | `R::test_warnings_before_a_failing_gate_stay_on_the_outcome`, `T::test_a_failed_step_escalates_keeping_earlier_results_and_warnings` | |
| `test_a_gate_returning_neither_none_nor_a_mapping_escalates:784` | reshaped | `R::test_a_non_mapping_gate_is_recorded_failed_as_an_engine_error` | |
| `test_a_gate_binds_the_phase_result_under_the_phase_name_too:806` | reshaped | `B::test_gate_values` | row `the result is under result and the phase name` |
| `test_a_truthy_when_jumps_to_skip_to:863` | reshaped | `R::test_skip_to`, `C::test_skip_to_records_skipped_phases` | |
| `test_a_falsy_when_continues_to_the_next_phase:882` | reshaped | `R::test_skip_to` | row `a false when falls through` |
| `test_a_raising_when_fails_its_phase_rather_than_not_skipping:899` | reshaped | `R::test_a_raising_predicate_is_recorded_failed` | |
| `test_a_best_effort_failure_warns_and_does_not_sink_the_subtask:937` | reshaped | `C::test_best_effort_failure_is_a_warning` | |
| `test_a_best_effort_phase_with_a_failing_gate_only_warns:983` | reshaped | `C::test_a_failed_best_effort_steps_gate_warnings_come_first` | |
| `test_a_best_effort_binding_failure_only_warns:1016` | reshaped | `C::test_best_effort_failure_is_a_warning`, `R::test_an_unbindable_step_fails_before_it_is_called` | |
| `test_a_failed_best_effort_phase_contributes_no_result:1047` | reshaped | `C::test_best_effort_failure_is_a_warning` | |
| `test_an_agent_phase_goes_to_the_injected_runner:1084` | reshaped | `C::test_an_agent_result_is_pooled_and_bound_into_the_next_step` | |
| `test_an_agent_phase_with_no_runner_is_a_named_engine_error:1113` | reshaped | `C::test_an_agent_phase_with_no_runner_injected_raises_an_engine_error`, `T::test_an_engine_error_propagates_and_writes_no_after_run_row` | |
| `test_the_builtin_task_document_walks_against_a_fake_registry:1128` | reshaped | `W::test_a_task_walk_runs_every_phase_in_order_and_ends_done` | the declared `task` over a scripted launcher, not a fake registry |
| `test_a_raising_step_writes_why_it_failed_into_the_journal:1251` | reshaped | `R::test_a_broken_verdict_goes_through_the_catch_all` | |
| `test_a_failing_gate_writes_its_verdict_into_the_journal:1275` | reshaped | `R::test_a_fail_verdict_is_recorded_with_its_message` | |
| `test_a_best_effort_failure_is_journalled_with_its_reason_too:1300` | reshaped | `R::test_a_fail_verdict_is_recorded_with_its_message` | the step runner records a failure whatever `best_effort` is |
| `test_a_phase_that_succeeds_journals_no_failure_detail:1335` | reshaped | `R::test_a_clean_step_is_recorded_started_then_done` | |
| `test_a_gate_on_a_phase_named_like_a_context_key_still_sees_the_real_value:1352` | reshaped | `B::test_gate_values` | row `a reserved phase name keeps the context's value` |
| `test_a_phase_is_timed_with_the_injected_clock:1408` | reshaped | `W::test_every_step_is_stamped_by_the_walks_clock` | |
| `test_the_default_clock_stamps_an_aware_utc_time:1451` | left |  | the replay of `one_card_run` that proved it left with the scenario tier (milestone M11, owner decision 12-09); the recording stays in `tests/recordings`; it was `reshaped`: no default clock: the walk is always given its `Clock`, and `build_app` gives it the `SystemClock` (Finding 3) |
| `test_document_paths_are_bound_from_the_writes_templates:1481` | reshaped | `DP::test_document_paths_are_expanded_from_the_writes_templates`, `U::test_the_plan_carries_the_binding_extra_context_and_document_paths` | |
| `test_a_document_path_input_with_no_writing_phase_is_a_named_error:1503` | reshaped | `DP::test_document_paths_refuses` | |
| `test_a_document_path_input_with_no_card_is_a_named_error:1527` | reshaped | `DP::test_document_paths_refuses`, `U::test_walk_subtask` | row `a document path input without a card is refused` |
| `test_a_document_with_no_path_inputs_needs_no_card:1544` | reshaped | `DP::test_only_the_declared_document_inputs_are_computed`, `U::test_the_integrate_workflow_is_walked_by_name` | |
| `test_every_document_path_input_renders_the_expanded_writes_template:1696` | reshaped | `P::test_spec_path_and_plan_path_render_as_the_path_alone` | |
| `test_implement_gets_both_paths_even_when_plan_check_skipped_spec_and_plan:1707` | reshaped | `DP::test_document_paths_are_expanded_from_the_writes_templates` | the paths are computed once for the whole subtask |
| `test_each_agent_phase_receives_exactly_the_inputs_it_declares:1727` | reshaped | `P::test_sections_follow_the_declared_inputs_order_under_a_header_each` | |
| `test_the_explore_prompt_reads_the_cards_not_the_reserved_card_key:1744` | reshaped | `P::test_card_inlines_the_full_card_as_json` | |
| `test_an_unresolvable_input_raises_out_of_the_walk_before_the_runner:1757` | reshaped | `P::test_a_context_that_cannot_supply_a_declared_input_is_refused`, `C::test_a_render_error_propagates_and_nothing_is_dispatched` | |
| `test_a_phase_named_spec_path_never_clobbers_the_document_path:1790` | reshaped | `PC::test_a_pooled_result_under_a_reserved_key_never_replaces_the_seed` | |
| `test_a_phase_named_card_details_never_clobbers_the_cards_the_prompt_renders:1835` | reshaped | `PC::test_a_pooled_result_under_a_reserved_key_never_replaces_the_seed` | |
| `test_a_failed_agent_phase_escalates_the_subtask_and_stops:1866` | reshaped | `C::test_agent_phase_failure_escalates`, `T::test_an_agent_failures_own_result_reaches_summary_results` | |
| `test_a_gate_failure_s_result_reaches_summary_results_for_the_failed_phase:1907` | reshaped | `T::test_an_agent_failures_own_result_reaches_summary_results` | |
| `test_an_unexpected_error_from_the_agent_runner_escalates_rather_than_crashing:1941` | reshaped | `C::test_an_unexpected_runner_error_escalates_with_the_rendered_error` | |
| `test_a_successful_agent_phase_still_advances_the_walk:1967` | reshaped | `C::test_an_agent_result_is_pooled_and_bound_into_the_next_step` | |
| `test_an_escalation_keeps_the_results_and_warnings_gathered_before_it:1987` | reshaped | `T::test_a_failed_step_escalates_keeping_earlier_results_and_warnings` | |
| `test_a_run_that_raised_leaves_its_agent_name_free_for_the_next_run:2016` | reshaped | `T::test_a_base_exception_propagates_and_writes_nothing_after`, `T::test_an_escalated_run_frees_its_agent_name` | |
| `test_a_base_exception_propagates_and_records_no_outcome:2046` | reshaped | `T::test_a_base_exception_propagates_and_writes_nothing_after` | |
| `test_extra_context_reaches_a_deterministic_phase_binding:2077` | reshaped | `U::test_the_plan_carries_the_binding_extra_context_and_document_paths` | the binding is read off the plan the engine is handed |
| `test_extra_context_may_not_redefine_a_reserved_key:2104` | reshaped | `RL::test_reserved_keys_error`, `U::test_walk_subtask` | row `a reserved extra key is refused` |
| `test_extra_context_may_not_redefine_the_base_branch_alias:2124` | reshaped | `RL::test_reserved_keys_error` | row `the base-branch alias is reserved` |
| `test_a_blocked_coder_escalates_the_subtask_at_implement_and_review_never_runs:2196` | reshaped | `W::test_walk_task_escalates` | row `a blocked coder escalates at implement and review never runs` |
| `test_a_reviewer_reporting_a_blocker_escalates_at_review_and_verify_never_runs:2268` | reshaped | `W::test_walk_task_escalates` | row `a reviewer blocker escalates at review and verify never runs` |
| `test_a_subtask_summary_may_report_stopped:2327` | moved | `SS::test_a_subtask_summary_may_report_stopped` | |
| `test_a_stop_requested_during_phase_three_stops_before_phase_four:2389` | reshaped | `W::test_walk_task_stops`, `T::test_a_stop_from_inside_a_step_stops_before_the_next_phase` | row `a stop during explore's dispatch parks before mark_in_progress` |
| `test_a_stop_already_requested_runs_no_phase_at_all:2436` | reshaped | `T::test_a_stop_already_requested_runs_no_phase`, `W::test_walk_task_stops` | row `a stop already triggered runs no phase` |
| `test_a_stop_before_a_deterministic_phase_leaves_it_unstarted:2469` | reshaped | `W::test_walk_task_stops` | row `a stop during explore's dispatch parks before mark_in_progress`: no `mark_in_progress` row |
| `test_a_stop_before_an_agent_phase_leaves_the_runner_uncalled:2506` | moved | `T::test_a_stop_before_an_agent_phase_leaves_the_runner_uncalled` | |
| `test_a_stop_before_an_agent_phase_wins_over_a_missing_runner:2537` | moved | `T::test_a_stop_before_an_agent_phase_wins_over_a_missing_runner` | |
| `test_a_stop_signal_that_never_fires_changes_nothing:2567` | moved | `T::test_a_stop_that_never_fires_changes_nothing` | |
| `test_an_escalation_during_the_stop_request_wins_over_the_stop:2615` | moved | `T::test_an_escalation_while_a_stop_is_requested_wins_over_the_stop` | |
| `test_run_one_step_calls_a_phase_models_callables_directly:2659` | reshaped | `R::test_a_clean_step_is_recorded_started_then_done` | |
| `test_run_one_step_names_a_callable_gate_by_its_function_name:2689` | reshaped | `G::test_evaluate_gates`, `R::test_a_callable_with_no_name_is_labelled_by_its_repr` | |
| `test_an_error_no_phase_handles_escalates_at_the_phase_that_was_running:2705` | reshaped | `T::test_an_error_after_a_phase_ran_escalates_at_the_running_phase` | |
| `test_a_stop_during_a_usage_limit_wait_parks_before_the_same_phase:2745` | reshaped | `W::test_walk_task_stops` | row `a stop during a usage-limit wait parks before the same phase` |
| `test_an_agent_turn_timeout_grows_by_the_runners_limit_wait_allowance:2781` | reshaped | `C::test_the_turn_allowance_grows_every_agent_turn`, `U::test_the_turn_allowance_comes_from_the_agent_settings` | |
| `test_a_busy_store_error_from_an_agent_phase_stops_the_walk_without_writing:2814` | reshaped | `T::test_a_busy_journal_triggers_the_stop_and_propagates`, `T::test_a_busy_journal_with_no_stop_propagates`, `C::test_a_journal_busy_from_the_runner_propagates` | a busy agent phase record propagates out of the runner and triggers the stop; no edge fake reaches the real journal's busy answer, so there is no walk-level row |
| `test_a_busy_store_error_from_a_critic_never_loops_back:2862` | reshaped | `C::test_a_journal_busy_from_the_runner_propagates` | a busy `review` whose on-fail is a `Goto` propagates and never loops back |
| `test_a_busy_done_record_of_a_step_stops_the_walk_without_writing:2903` | reshaped | `C::test_a_journal_busy_from_the_step_runner_propagates` | |
| `test_a_busy_turn_checkpoint_stops_the_walk_without_writing:2944` | reshaped | `T::test_a_busy_escalated_checkpoint_triggers_the_stop_and_records_no_escalation`, `tests/modules/workflow/adapters/test_runstore_journal.py::test_a_busy_refusal_is_journal_busy` | a busy checkpoint write is `JournalBusy` and triggers the stop |
| `test_a_busy_parked_checkpoint_stops_the_walk_without_writing:2986` | reshaped | `T::test_a_busy_done_checkpoint_triggers_the_stop_and_records_no_status`, `tests/modules/workflow/adapters/test_runstore_journal.py::test_a_busy_refusal_is_journal_busy` | a busy checkpoint write is `JournalBusy` and triggers the stop |
| `test_an_ordinary_step_error_still_escalates_and_never_triggers_the_stop:3026` | reshaped | `W::test_walk_task_escalates` | row `an ordinary step error escalates and never triggers the stop` |

## Added

- `T::test_the_seed_is_the_binding_and_the_first_turn_carries_the_allowance`,
  `T::test_the_run_compilation_is_set_on_deps`, `T::test_an_error_outside_any_phase_escalates_at_question_mark`: the
  seed, the run's own compilation, and an error before any phase ran.
- `T::test_a_saved_agent_continues_where_it_was_saved`, `T::test_a_parked_agent_is_resumed_not_parked_again`,
  `T::test_a_parked_agent_resumed_under_a_fired_stop_parks_again_at_the_same_phase`,
  `T::test_a_saved_agent_with_no_turn_ends_done_at_once`, `T::test_a_resumed_agent_keeps_its_saved_name_and_frees_it`,
  `T::test_a_stale_registration_of_the_saved_name_is_freed`: a walk continued from a saved agent.
- `T::test_reading_the_answer_of_a_step_that_left_none_escalates_with_a_checkpoint`,
  `T::test_a_repair_fix_reading_a_step_the_repair_walk_never_ran_escalates_with_a_checkpoint`: a blocking agent phase
  whose input reads a step's answer the walk has not pooled (`AnswerMissing`) escalates at that phase, with the
  escalated checkpoint saved.
- `U::test_walk_subtask` (one row per result and per resume outcome), `U::test_the_plan_names_the_agent_after_the_run_and_the_card`,
  `U::test_the_deps_carry_the_runs_runners_and_its_one_stop`, `U::test_with_no_stop_the_agent_runner_gets_one_never_triggered`,
  `U::test_the_launcher_timeout_is_the_runs_per_phase_seconds`, `U::test_a_kept_resume_hands_the_saved_agent_and_its_floor`,
  `U::test_a_declined_resume_still_frees_the_saved_name`, `U::test_a_resume_names_the_new_agent_and_frees_the_saved_name`.
- `tests/modules/workflow/application/services/test_walk_service.py::test_the_service_raises_what_the_controller_turns_into_results`,
  `tests/modules/workflow/application/services/test_walk_service.py::test_a_walk_returns_the_engines_summary_with_where_it_resumed`.
- `RL::test_mismatch_message`, `RL::test_checkpoint_label`, `RL::test_worktree_warnings`: the texts of a resume.
- `tests/modules/workflow/domain/test_checkpoint.py::test_kept_commands`,
  `tests/modules/workflow/domain/test_checkpoint.py::test_kept_commands_are_a_new_list_each_call`,
  `tests/modules/workflow/domain/test_checkpoint.py::test_a_saved_checkpoint_is_frozen`,
  `tests/modules/workflow/domain/test_errors.py::test_checkpoint_mismatch_carries_its_message`,
  `tests/modules/workflow/domain/test_walk_plan.py::test_a_walk_plan_holds_what_it_was_given`,
  `tests/modules/workflow/domain/test_published.py::test_published_names_are_the_domain_values`.
- `tests/modules/workflow/contract/test_commands.py::test_walk_subtask_defaults`,
  `tests/modules/workflow/contract/test_results.py::test_walk_subtask_result_variants`,
  `tests/modules/workflow/contract/test_results.py::test_results_differ_by_any_field`.
- `T::test_a_busy_done_checkpoint_triggers_the_stop_and_records_no_status`,
  `T::test_a_busy_escalated_checkpoint_triggers_the_stop_and_records_no_escalation`,
  `T::test_a_busy_status_record_triggers_the_stop` and
  `T::test_a_busy_stopped_status_propagates_and_keeps_the_first_primary`: a busy write after the agent's run
  (deviation "A busy journal after the agent's run still triggers the stop").
- `W::test_every_agent_turn_outlives_the_launcher_timeout`: every saved agent turn of the real `task` outlives the
  run's launcher timeout ([test_compile.md](test_compile.md)).
