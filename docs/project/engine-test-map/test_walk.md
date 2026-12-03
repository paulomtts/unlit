# Test map: `am` `tests/runtime/test_walk.py`

Source: `am` at `74cc2a0`, `tests/runtime/test_walk.py`, which tests `src/agent_manager/runtime/walk.py`. Card
`c4d3cf88`; the rows of `run_one_step` are card `ce03275f`'s (03.4.6.4).

No seam case exists for this card: the launcher's `steps.json` has no `walk` call, so there is no `steps_seam_*.md`
for it.

## Findings

1. `run_one_step` and its attempt directory, `log_dir` and `run_id` binding are proved by no `unlit` test: the code is
   the second half of `walk.py`. Closed by card `ce03275f` (03.4.6.4).
2. "Importing the module loads no `pygents`" is held by `xarch check --strict`, whose `pygents-only-in-workflow` check
   refuses a `pygents` import outside `workflow/adapters/`, not by a test. None, by design.
3. `am`'s private alias `_gate_values` is not carried: no `unlit` code or test names a private name. None, by design.
4. `subtask_context` takes a `SubtaskFacts` Protocol, not `runs`' `SubtaskRun`: `application/logic/` may import no
   other module. That `SubtaskRun` satisfies it is proved by no test, since no `workflow` test may import `runs`.
   Milestone 5 (the `runs` caller passes its record).

## Where each name went

| `am` name (`am:runtime/walk.py`) | `unlit` place |
|---|---|
| `RESERVED_CONTEXT_KEYS`, `GateVerdict` | `unlit/modules/workflow/domain/gate_verdict.py` |
| `bind_arguments`, `gate_values` | `unlit/modules/workflow/application/logic/binding.py` |
| `subtask_context` | `unlit/modules/workflow/application/logic/subtask_context.py`; its `models.SubtaskRun` parameter is the `SubtaskFacts` Protocol, `unlit/modules/workflow/domain/subtask.py` |
| `_DOCUMENT_INPUTS`, `_document_paths`, `_writing_phase` | `unlit/modules/workflow/application/logic/document_paths.py`, public as `document_paths` |
| `SubtaskSummary` | `unlit/modules/workflow/domain/subtask_summary.py` |
| `evaluate_gates` | `GateEvaluationService.evaluate`, `unlit/modules/workflow/application/services/gate_evaluation.py` |
| `_gate_values` | not carried (Finding 3) |
| `_utcnow`, `Clock`, `AgentPhaseRunner`, `_Outcome`, `_GateFailed`, `_label`, `_skip_target`, `_with_log_dir`, `_with_run_id`, `run_one_step`, `_render_error`, `_record_phase`, `_record_subtask_status`, `_escalate`, `_stop` | card `ce03275f` (03.4.6.4), which replaces this row |

## Tests

`G` is `tests/modules/workflow/application/services/test_gate_evaluation.py`; `B` is
`tests/modules/workflow/application/logic/test_binding.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_importing_the_module_loads_no_pygents:41` | `left` | — | held by `xarch check --strict` (`pygents-only-in-workflow`), not a test (Finding 2) |
| `test_run_one_step_records_a_raising_gate_as_failed_with_the_error_text:107` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_run_one_step_lets_a_busy_store_error_from_the_step_propagate:128` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_run_one_step_records_a_non_mapping_gate_as_failed_engine_error:141` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_run_one_step_keeps_earlier_warnings_when_a_later_gate_breaks:159` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_gate_values_is_public_and_the_private_name_still_resolves:185` | reshaped | `B::test_gate_values[the result is under result and the phase name]` | the private alias is not carried (Finding 3) |
| `test_evaluate_gates_passes_when_every_gate_returns_none:194` | reshaped | `G::test_evaluate_gates[a gate returning None passes]`, `G::test_every_gate_runs_in_order_and_earlier_warnings_stay` | |
| `test_evaluate_gates_warns_and_keeps_going_after_a_warning_gate:214` | reshaped | `G::test_evaluate_gates[a warning is appended once and warns]`, `G::test_every_gate_runs_in_order_and_earlier_warnings_stay` | |
| `test_evaluate_gates_fails_at_the_first_failing_mapping_and_stops:235` | reshaped | `G::test_evaluate_gates[a failing mapping fails with its sorted message]`, `G::test_evaluate_gates[a failure stops the later gates]` | driven through an `AgentPhase` in both |
| `test_evaluate_gates_reports_a_raising_gate_as_broken:258` | reshaped | `G::test_evaluate_gates[a raising gate is broken]`, `G::test_a_broken_verdict_carries_the_gates_own_exception` | |
| `test_evaluate_gates_reports_a_non_mapping_gate_as_broken:277` | reshaped | `G::test_evaluate_gates[a str is broken as not a mapping]`, `G::test_evaluate_gates[an empty list is broken as not a mapping]` | a `str` and a `list` instead of an `int`; the whole message is compared |
| `test_evaluate_gates_lets_a_binding_failure_propagate:301` | moved | `G::test_an_unbindable_gate_propagates` | |
| `test_evaluate_gates_fails_an_empty_mapping:315` | reshaped | `G::test_evaluate_gates[an empty mapping fails with an empty message]` | |
| `test_evaluate_gates_lets_warn_win_over_other_keys:327` | reshaped | `G::test_evaluate_gates[a warn key wins over the other keys]` | |
| `test_evaluate_gates_does_not_swallow_a_base_exception:341` | moved | `G::test_a_control_flow_signal_is_not_caught` | |
| `test_run_one_step_records_a_fail_verdict_with_its_message:354` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_run_one_step_sends_a_broken_verdict_through_the_catch_all:371` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_a_reserved_key_is_not_overwritten_by_a_same_named_phase:390` | reshaped | `B::test_gate_values[a reserved phase name keeps the context's value]`, `tests/modules/workflow/application/logic/test_subtask_context.py::test_every_key_the_engine_sets_is_reserved` | |
| `test_a_callable_gate_without_a_name_is_named_by_its_repr:402` | reshaped | `G::test_evaluate_gates[a gate with no name is named by its repr]` | an instance with `__call__` instead of a `functools.partial` |
| `test_run_one_step_hands_a_declaring_step_a_fresh_attempt_dir_each_call:436` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_run_one_step_creates_no_attempt_dir_for_a_step_that_does_not_declare_log_dir:449` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_the_engines_log_dir_overrides_document_args_and_the_binding_table:458` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_run_one_step_never_overwrites_an_earlier_attempt_directory:467` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_a_store_with_no_run_id_leaves_the_steps_default:489` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_a_red_verify_through_run_one_step_leaves_its_logs_under_the_run_dir:506` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_run_one_step_hands_a_declaring_step_the_stores_run_id:548` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_the_engines_run_id_overrides_document_args_and_the_binding_table:558` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_a_store_with_no_run_id_leaves_the_steps_run_id_default:570` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_a_step_that_does_not_declare_run_id_is_called_without_it:587` | `left` | — | card `ce03275f` (03.4.6.4) |
| `test_the_real_verify_step_hands_its_runner_the_walks_run_and_card_ids:608` | `left` | — | card `ce03275f` (03.4.6.4) |

## Added

`S` is `tests/modules/workflow/application/logic/test_subtask_context.py`; `D` is
`tests/modules/workflow/application/logic/test_document_paths.py`; `U` is
`tests/modules/workflow/domain/test_subtask_summary.py`.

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
