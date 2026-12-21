# Test map: `am` `tests/runtime/test_walk.py`

Source: `am` at `74cc2a0`, `tests/runtime/test_walk.py`, which tests `src/agent_manager/runtime/walk.py`. Card
`c4d3cf88`; the rows of `run_one_step` are card `ce03275f`'s (03.4.6.4).

No seam case exists for this card: the launcher's `steps.json` has no `walk` call, so there is no `steps_seam_*.md`
for it.

## Findings

1. "Importing the module loads no `pygents`" is held by `xarch check --strict`, whose `pygents-only-in-workflow` check
   refuses a `pygents` import outside `workflow/adapters/`, not by a test. None, by design.
2. `am`'s private alias `_gate_values` is not carried: no `unlit` code or test names a private name. None, by design.
3. `subtask_context` takes a `SubtaskFacts` Protocol, not `runs`' `SubtaskRun`: `application/logic/` may import no
   other module. That `SubtaskRun` satisfies it is proved by no test, since no `workflow` test may import `runs`.
   Milestone 5 (the `runs` caller passes its record).
4. The real recording path (`RunstoreJournal` → `RunstoreController` → `JournalService` → `StoreRunJournal` →
   `DbRunStore`) is proved link by link, not end to end: nothing composes a leased store yet. Milestone 5.

## Where each name went

| `am` name (`am:runtime/walk.py`) | `unlit` place |
|---|---|
| `RESERVED_CONTEXT_KEYS`, `GateVerdict` | `unlit/modules/workflow/domain/gate_verdict.py` |
| `bind_arguments`, `gate_values` | `unlit/modules/workflow/application/logic/binding.py` |
| `subtask_context` | `unlit/modules/workflow/application/logic/subtask_context.py`; its `models.SubtaskRun` parameter is the `SubtaskFacts` Protocol, `unlit/modules/workflow/domain/subtask.py` |
| `_DOCUMENT_INPUTS`, `_document_paths`, `_writing_phase` | `unlit/modules/workflow/application/logic/document_paths.py`, public as `document_paths` |
| `SubtaskSummary` | `unlit/modules/workflow/domain/subtask_summary.py` |
| `evaluate_gates` | `GateEvaluationService.evaluate`, `unlit/modules/workflow/application/services/gate_evaluation.py` |
| `_gate_values` | not carried (Finding 2) |
| `_utcnow`, `Clock` | `unlit.kernel.time.Clock`, injected |
| `AgentPhaseRunner` | not carried: `AgentRunnerService.run` is the call; the engine-entry card names what it hands the tools |
| `_Outcome` | `StepOutcome`, `unlit/modules/workflow/domain/step_run.py` |
| `_GateFailed`, `_render_error`, `_label`, `_skip_target`, `_record_phase` | inside `StepRunnerService.run`, `unlit/modules/workflow/application/services/step_runner.py` |
| `LOG_DIR_PARAMETER`, `RUN_ID_PARAMETER` | `unlit/modules/workflow/domain/step_run.py` |
| `_with_log_dir`, `_with_run_id` | `with_engine_value`, `unlit/modules/workflow/application/logic/engine_arguments.py`, with the folder from `AttemptService.open_attempt` |
| `run_one_step` | `StepRunnerService.run` |
| `_record_subtask_status`, `_escalate`, `_stop` | `StepRunnerService.record_status`, `.escalate`, `.stop` |
| the `Store` | the `StepJournal` port, `unlit/modules/workflow/application/ports/step_journal.py`, with the `RunstoreJournal` adapter over `runstore`'s `RecordPhase`/`RecordSubtask` |

## Tests

`G` is `tests/modules/workflow/application/services/test_gate_evaluation.py`; `B` is
`tests/modules/workflow/application/logic/test_binding.py`; `R` is
`tests/modules/workflow/application/services/test_step_runner.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_importing_the_module_loads_no_pygents:41` | left | — | held by `xarch check --strict` (`pygents-only-in-workflow`), not a test (Finding 1) |
| `test_run_one_step_records_a_raising_gate_as_failed_with_the_error_text:107` | moved | `R::test_a_raising_gate_is_recorded_failed_with_its_error_text` | |
| `test_run_one_step_lets_a_busy_store_error_from_the_step_propagate:128` | reshaped | `R::test_a_busy_journal_error_from_the_step_propagates` | `StoreBusyError` is the port's `JournalBusy` |
| `test_run_one_step_records_a_non_mapping_gate_as_failed_engine_error:141` | moved | `R::test_a_non_mapping_gate_is_recorded_failed_as_an_engine_error` | |
| `test_run_one_step_keeps_earlier_warnings_when_a_later_gate_breaks:159` | moved | `R::test_earlier_warnings_stay_when_a_later_gate_breaks` | |
| `test_gate_values_is_public_and_the_private_name_still_resolves:185` | reshaped | `B::test_gate_values[the result is under result and the phase name]` | the private alias is not carried (Finding 2) |
| `test_evaluate_gates_passes_when_every_gate_returns_none:194` | reshaped | `G::test_evaluate_gates[a gate returning None passes]`, `G::test_every_gate_runs_in_order_and_earlier_warnings_stay` | |
| `test_evaluate_gates_warns_and_keeps_going_after_a_warning_gate:214` | reshaped | `G::test_evaluate_gates[a warning is appended once and warns]`, `G::test_every_gate_runs_in_order_and_earlier_warnings_stay` | |
| `test_evaluate_gates_fails_at_the_first_failing_mapping_and_stops:235` | reshaped | `G::test_evaluate_gates[a failing mapping fails with its sorted message]`, `G::test_evaluate_gates[a failure stops the later gates]` | driven through an `AgentPhase` in both |
| `test_evaluate_gates_reports_a_raising_gate_as_broken:258` | reshaped | `G::test_evaluate_gates[a raising gate is broken]`, `G::test_a_broken_verdict_carries_the_gates_own_exception` | |
| `test_evaluate_gates_reports_a_non_mapping_gate_as_broken:277` | reshaped | `G::test_evaluate_gates[a str is broken as not a mapping]`, `G::test_evaluate_gates[an empty list is broken as not a mapping]` | a `str` and a `list` instead of an `int`; the whole message is compared |
| `test_evaluate_gates_lets_a_binding_failure_propagate:301` | moved | `G::test_an_unbindable_gate_propagates` | |
| `test_evaluate_gates_fails_an_empty_mapping:315` | reshaped | `G::test_evaluate_gates[an empty mapping fails with an empty message]` | |
| `test_evaluate_gates_lets_warn_win_over_other_keys:327` | reshaped | `G::test_evaluate_gates[a warn key wins over the other keys]` | |
| `test_evaluate_gates_does_not_swallow_a_base_exception:341` | moved | `G::test_a_control_flow_signal_is_not_caught` | |
| `test_run_one_step_records_a_fail_verdict_with_its_message:354` | reshaped | `R::test_a_fail_verdict_is_recorded_with_its_message` | a real failing gate instead of a patched evaluator |
| `test_run_one_step_sends_a_broken_verdict_through_the_catch_all:371` | reshaped | `R::test_a_broken_verdict_goes_through_the_catch_all` | a real raising gate instead of a patched evaluator |
| `test_a_reserved_key_is_not_overwritten_by_a_same_named_phase:390` | reshaped | `B::test_gate_values[a reserved phase name keeps the context's value]`, `tests/modules/workflow/application/logic/test_subtask_context.py::test_every_key_the_engine_sets_is_reserved` | |
| `test_a_callable_gate_without_a_name_is_named_by_its_repr:402` | reshaped | `G::test_evaluate_gates[a gate with no name is named by its repr]` | an instance with `__call__` instead of a `functools.partial` |
| `test_run_one_step_hands_a_declaring_step_a_fresh_attempt_dir_each_call:436` | reshaped | `R::test_a_declaring_step_gets_a_fresh_attempt_folder_each_call` | real folders in the held run's folder |
| `test_run_one_step_creates_no_attempt_dir_for_a_step_that_does_not_declare_log_dir:449` | reshaped | `R::test_no_attempt_folder_is_made_for_a_step_that_does_not_declare_log_dir` | with and without a run |
| `test_the_engines_log_dir_overrides_document_args_and_the_binding_table:458` | moved | `R::test_the_engines_log_dir_wins_over_args_and_the_table` | |
| `test_run_one_step_never_overwrites_an_earlier_attempt_directory:467` | reshaped | `R::test_an_earlier_attempt_folder_is_never_reused` | real folders in the held run's folder |
| `test_a_store_with_no_run_id_leaves_the_steps_default:489` | reshaped | `R::test_with_no_run_the_step_keeps_its_log_dir_default` | no run is `StepSettings.run = None` |
| `test_a_red_verify_through_run_one_step_leaves_its_logs_under_the_run_dir:506` | reshaped | `R::test_a_red_verify_leaves_its_logs_in_the_attempt_folder` | `FakeCommandRunner` and the real suite logs; the real process is `VerifyService`'s and its adapters' tests' |
| `test_run_one_step_hands_a_declaring_step_the_stores_run_id:548` | moved | `R::test_a_declaring_step_gets_the_runs_id` | |
| `test_the_engines_run_id_overrides_document_args_and_the_binding_table:558` | moved | `R::test_the_engines_run_id_wins_over_args_and_the_table` | |
| `test_a_store_with_no_run_id_leaves_the_steps_run_id_default:570` | reshaped | `R::test_with_no_run_the_step_keeps_its_run_id_default` | no run is `StepSettings.run = None` |
| `test_a_step_that_does_not_declare_run_id_is_called_without_it:587` | moved | `R::test_a_step_that_does_not_declare_run_id_is_called_without_it` | |
| `test_the_real_verify_step_hands_its_runner_the_walks_run_and_card_ids:608` | reshaped | `R::test_the_verify_step_hands_its_runner_the_run_and_card_ids` | `UNLIT_RUN_ID`/`UNLIT_CARD_ID`; a fake runner |

## Added

`S` is `tests/modules/workflow/application/logic/test_subtask_context.py`; `D` is
`tests/modules/workflow/application/logic/test_document_paths.py`; `U` is
`tests/modules/workflow/domain/test_subtask_summary.py`; `E` is
`tests/modules/workflow/application/logic/test_engine_arguments.py`; `P` is
`tests/modules/workflow/domain/test_step_run.py`; `J` is `tests/modules/workflow/adapters/test_runstore_journal.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| — | added | `S::test_subtask_context_renames_the_record_fields_the_steps_ask_for` | the whole nine-key table, keys in order |
| — | added | `S::test_the_cards_land_under_the_details_keys_and_leave_the_id_string_alone` | `card` stays the id string; the cards are the same objects |
| — | added | `S::test_the_base_branch_alias_is_the_same_string_the_steps_bind_as_base` | |
| — | added | `S::test_a_subtask_with_no_worktree_yet_binds_none` | |
| — | added | `S::test_commands_default_to_an_empty_list_of_the_tables_own` | a new list per call; the caller's sequence is untouched |
| — | added | `S::test_a_step_binds_only_its_own_parameters_out_of_the_context` | `bind_arguments` over the real context |
| — | added | `D::test_document_paths_are_expanded_from_the_writes_templates` | the stem is `task_stem(card)` |
| — | added | `D::test_only_the_declared_document_inputs_are_computed` | a table: one input, none (with and without a card), declared by a phase with no `writes:` |
| — | added | `D::test_document_paths_refuses` | a table: the missing writing phase, a step, no `writes:`, no card; sorted order; the order of checks |
| — | added | `D::test_an_expand_writes_refusal_propagates` | |
| — | added | `D::test_a_card_whose_id_is_not_a_card_id_raises_value_error` | |
| — | added | `U::test_a_new_summary_is_a_clean_done` | |
| — | added | `U::test_each_summary_has_its_own_lists` | |
| — | added | `U::test_a_subtask_summary_may_report_stopped` | the three statuses, read from the type |
| — | added | `U::test_summaries_compare_by_value` | |
| — | added | `R::test_a_clean_step_is_recorded_started_then_done` | the two records whole; the clock read twice |
| — | added | `R::test_a_busy_journal_error_from_a_gate_or_the_predicate_propagates` | |
| — | added | `R::test_warnings_before_a_failing_gate_stay_on_the_outcome` | |
| — | added | `R::test_a_warning_gate_passes_with_its_warning` | |
| — | added | `R::test_a_step_returning_a_non_mapping_fails_with_the_engine_error` | the whole text |
| — | added | `R::test_an_unbindable_step_fails_before_it_is_called` | no folder made |
| — | added | `R::test_a_callable_with_no_name_is_labelled_by_its_repr` | a `functools.partial` |
| — | added | `R::test_skip_to` | a table: true, false, no `skip_to`, no `when` |
| — | added | `R::test_a_raising_predicate_is_recorded_failed` | |
| — | added | `R::test_a_failed_outcome_carries_no_result_and_no_skip` | |
| — | added | `R::test_with_no_run_a_declaring_step_touches_no_files` | |
| — | added | `R::test_an_attempt_folder_that_cannot_be_made_fails_the_phase` | a deviation (engine-deviations.md) |
| — | added | `R::test_a_base_exception_from_the_step_propagates_unrecorded` | |
| — | added | `R::test_a_refused_started_write_stops_before_the_step` | the journal's real refusal (no run held); busy is `test_runstore_journal.py::test_a_busy_refusal_is_journal_busy` |
| — | added | `R::test_a_failing_done_write_propagates` | |
| — | added | `R::test_escalate_marks_the_summary_and_records_the_subtask` | |
| — | added | `R::test_stop_marks_the_summary_and_leaves_failed_phase_alone` | |
| — | added | `R::test_record_status_records_the_subtask` | |
| — | added | `R::test_a_refused_subtask_write_propagates_after_the_summary_changed` | the journal's real refusal (no run held); busy is `test_runstore_journal.py::test_a_busy_refusal_is_journal_busy` |
| — | added | `E::test_with_engine_value` | a table; the input is unchanged and the step never called |
| — | added | `P::test_a_run_place_refuses_an_empty_run_id` | |
| — | added | `P::test_a_run_place_keeps_its_id_and_folder` | |
| — | added | `P::test_a_step_outcome_defaults` | |
| — | added | `P::test_each_outcome_has_its_own_warnings` | |
| — | added | `P::test_the_engine_parameter_names` | |
| — | added | `J::test_record_phase_sends_the_phase` | |
| — | added | `J::test_record_subtask_sends_the_subtask_with_its_status` | with and without a worktree |
| — | added | `J::test_a_recorded_write_returns_nothing` | both writes |
| — | added | `J::test_a_busy_refusal_is_journal_busy` | both writes |
| — | added | `J::test_any_other_refusal_is_an_engine_error` | both writes |
