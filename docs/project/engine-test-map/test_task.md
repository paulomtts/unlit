# Test map: `am` `tests/workflow/test_task.py`

Source: `am` at `74cc2a0`, `tests/workflow/test_task.py`, which tests `src/agent_manager/workflow/task.py`. Cards
`a7d41c09`, `6eaf7a21`.

## Findings

1. **Binding is proved through the walk.** The verdict rows (479 to 575) call each gate with the arguments a table
   the test writes out holds, by parameter name; row 467 is left. That the table the engine builds (`subtask_context`,
   the caller's extra context and the phase results, through `gate_values` and `bind_arguments`) holds every parameter
   `task()`'s gates take is proved by a whole walk:
   `tests/modules/workflow/application/test_walk_task.py::test_a_task_walk_runs_every_phase_in_order_and_ends_done` runs every gate of `task()` on the real
   engine, and a gate parameter the table lacks would end the walk short of `done`. Closed by card `c4d3cf88`, with
   card `ce03275f`.
2. **The critic-brief check is split in two tests, one per tier** (row 295): the phase's inputs are pinned by
   `T::test_each_critic_phase_declares_the_inputs_its_brief_may_name` and the brief's sections by
   `C::test_each_critic_brief_names_only_its_phases_inputs`, both against the same two tuples, because a test may not
   import a service and an adapter. None, by design.

## Where each class went

`workflow/task.py`'s `TASK` is `DeclaredWorkflowsService.task` in
`unlit/modules/workflow/application/services/declared_workflows_service.py`, and its timeout rule is
`unlit/modules/workflow/application/logic/agent_timeout.py` ([test_declared.md](test_declared.md)).

## Tests

`T` is `tests/modules/workflow/application/services/test_task_declared.py`; `C` is
`tests/modules/workflow/adapters/test_critic_briefs.py`. Each step is the bound method of the service the test built
the workflow over, so `is` becomes `==` for a step's `run`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_task_has_the_fourteen_phases_in_spec_order:59` | moved | `T::test_task_has_the_fourteen_phases_in_order` | |
| `test_the_worktree_phase_is_the_real_worktree_step:64` | moved | `T::test_the_worktree_phase_is_the_real_worktree_step` | |
| `test_no_agent_phase_precedes_the_worktree_phase:71` | moved | `T::test_no_agent_phase_precedes_the_worktree_phase` | |
| `test_plan_check_skips_forward_to_docs_commit_when_a_plan_exists:88` | moved | `T::test_plan_check_skips_forward_to_docs_commit_when_a_plan_exists` | |
| `test_docs_commit_sits_between_the_marker_and_the_coder:96` | moved | `T::test_docs_commit_sits_between_the_marker_and_the_coder` | |
| `test_mark_validated_stamps_the_plan_between_validation_and_implement:120` | moved | `T::test_mark_validated_stamps_the_plan_between_validation_and_implement` | |
| `test_the_rollup_phases_are_best_effort_with_their_status:146` | moved | `T::test_the_rollup_phases_are_best_effort_with_their_status[mark_in_progress sets in_progress at best effort, mark_done sets done at best effort]` | |
| `test_verify_runs_the_suite_and_gates_on_it_passing:156` | moved | `T::test_verify_runs_the_suite_and_gates_on_it_passing` | |
| `test_explore_carries_both_gates_and_its_retry_policy:165` | moved | `T::test_explore_carries_both_gates_and_its_retry_policy` | |
| `test_spec_declares_the_spec_result_and_still_writes_the_specs_document:175` | moved | `T::test_spec_declares_the_spec_result_and_still_writes_the_specs_document` | |
| `test_plan_declares_the_plan_result_and_writes_the_plans_document:191` | moved | `T::test_plan_declares_the_plan_result_and_writes_the_plans_document` | |
| `test_every_agent_phase_declares_a_result:201` | moved | `T::test_every_agent_phase_declares_a_result` | |
| `test_review_carries_its_three_gates_blockers_first:210` | moved | `T::test_review_carries_its_three_gates_blockers_first` | |
| `test_the_plan_hash_gate_is_the_adapter_not_the_bare_reducer:225` | moved | `T::test_the_plan_hash_gate_is_the_adapter_not_the_bare_gate` | renamed: the gates live in `application/logic/gates.py` |
| `test_implement_is_handed_the_plan_hash_last_after_the_documents:235` | moved | `T::test_implement_is_handed_the_plan_hash_last_after_the_documents` | |
| `test_no_phase_declares_plan_hash_before_docs_commit_runs:256` | moved | `T::test_no_phase_declares_plan_hash_before_docs_commit_runs` | |
| `test_every_declared_result_model_is_in_the_shipped_table:272` | left | `T::test_every_declared_result_model_is_a_shipped_result_model` | no table of result models is left ([test_results.md](test_results.md), Finding 3); the test proves the seven declared models are shipped result classes |
| `test_both_validation_phases_declare_the_same_critic_model:287` | moved | `T::test_both_validation_phases_declare_the_same_critic_model` | |
| `test_each_critic_brief_names_only_its_phases_inputs:295` | reshaped | `T::test_each_critic_phase_declares_the_inputs_its_brief_may_name[validate_spec reads the card and the spec, validate_plan reads the spec and the plan]` and `C::test_each_critic_brief_names_only_its_phases_inputs[the spec_critic brief names only the card and the spec, the plan_critic brief names only the spec and the plan]` | split by tier (Finding 2) |
| `test_the_workflow_still_holds_exactly_the_gates_this_suite_covers:449` | moved | `T::test_the_workflow_still_holds_exactly_the_gates_this_suite_covers` | |
| `test_every_gate_binds_every_parameter_against_real_results:467` | left | `tests/modules/workflow/application/test_walk_task.py::test_a_task_walk_runs_every_phase_in_order_and_ends_done` | proved through a whole walk, not gate by gate (Finding 1) |
| `test_every_gate_passes_on_a_healthy_run:479` | reshaped | `T::test_every_gate_passes_on_a_healthy_run` (10 rows, one per gate and phase) | bound from the test's table (Finding 1) |
| `test_review_gate_reads_a_real_dumped_zero_commit_count_and_blocks:486` | reshaped | `T::test_review_gate_reads_a_real_dumped_zero_commit_count_and_blocks` | bound from the test's table (Finding 1) |
| `test_review_gate_reads_a_real_dumped_untagged_count_and_blocks:498` | reshaped | `T::test_review_gate_reads_a_real_dumped_untagged_count_and_blocks` | bound from the test's table (Finding 1) |
| `test_the_plan_hash_gate_compares_the_recorded_hash_to_the_review_hash:508` | reshaped | `T::test_the_plan_hash_gate_compares_the_recorded_hash_to_the_review_hash` | bound from the test's table (Finding 1) |
| `test_exploration_output_gate_matches_a_caller_provided_suite:530` | reshaped | `T::test_exploration_output_gate_matches_a_caller_provided_suite` | bound from the test's table (Finding 1) |
| `test_exploration_output_gate_still_catches_an_implausible_dumped_suite:543` | reshaped | `T::test_exploration_output_gate_still_catches_an_implausible_dumped_suite` | bound from the test's table (Finding 1) |
| `test_critic_blockers_gate_fires_on_both_validation_phases:553` | reshaped | `T::test_critic_blockers_gate_fires_on_both_validation_phases[critic_blockers_gate blocks on validate_spec, critic_blockers_gate blocks on validate_plan]` | bound from the test's table (Finding 1) |
| `test_verification_passed_gate_blocks_a_red_suite_on_the_verify_phase:566` | reshaped | `T::test_verification_passed_gate_blocks_a_red_suite_on_the_verify_phase` | bound from the test's table (Finding 1) |
| `test_implement_blocked_gate_reads_a_real_dumped_blocked_result_and_blocks:575` | reshaped | `T::test_implement_blocked_gate_reads_a_real_dumped_blocked_result_and_blocks` | bound from the test's table (Finding 1) |
