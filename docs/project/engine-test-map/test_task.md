# Test map: `am` `tests/workflow/test_task.py`

Source: `am` at `74cc2a0`, `tests/workflow/test_task.py`, which tests `src/agent_manager/workflow/task.py`. Card
`a7d41c09`.

## Findings

None yet. Every test here is left for milestone 4, which writes its own findings.

## Where each class went

`workflow/task.py` is left for milestone 4.

## Tests

Every row is `left`: `workflow/task.py` and `workflow/integrate.py`, the declared workflows, import the steps and the
dispatcher, and so land with them in milestone 4 (`workflow`).

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_task_has_the_fourteen_phases_in_spec_order:59` | left | — | milestone 4 |
| `test_the_worktree_phase_is_the_real_worktree_step:64` | left | — | milestone 4 |
| `test_no_agent_phase_precedes_the_worktree_phase:71` | left | — | milestone 4 |
| `test_plan_check_skips_forward_to_docs_commit_when_a_plan_exists:88` | left | — | milestone 4 |
| `test_docs_commit_sits_between_the_marker_and_the_coder:96` | left | — | milestone 4 |
| `test_mark_validated_stamps_the_plan_between_validation_and_implement:120` | left | — | milestone 4 |
| `test_the_rollup_phases_are_best_effort_with_their_status:146` | left | — | milestone 4 |
| `test_verify_runs_the_suite_and_gates_on_it_passing:156` | left | — | milestone 4 |
| `test_explore_carries_both_gates_and_its_retry_policy:165` | left | — | milestone 4 |
| `test_spec_declares_the_spec_result_and_still_writes_the_specs_document:175` | left | — | milestone 4 |
| `test_plan_declares_the_plan_result_and_writes_the_plans_document:191` | left | — | milestone 4 |
| `test_every_agent_phase_declares_a_result:201` | left | — | milestone 4 |
| `test_review_carries_its_three_gates_blockers_first:210` | left | — | milestone 4 |
| `test_the_plan_hash_gate_is_the_adapter_not_the_bare_reducer:225` | left | — | milestone 4 |
| `test_implement_is_handed_the_plan_hash_last_after_the_documents:235` | left | — | milestone 4 |
| `test_no_phase_declares_plan_hash_before_docs_commit_runs:256` | left | — | milestone 4 |
| `test_every_declared_result_model_is_in_the_shipped_table:272` | left | — | milestone 4 |
| `test_both_validation_phases_declare_the_same_critic_model:287` | left | — | milestone 4 |
| `test_each_critic_brief_names_only_its_phases_inputs:295` | left | — | milestone 4 |
| `test_the_workflow_still_holds_exactly_the_gates_this_suite_covers:449` | left | — | milestone 4 |
| `test_every_gate_binds_every_parameter_against_real_results:467` | left | — | milestone 4 |
| `test_every_gate_passes_on_a_healthy_run:479` | left | — | milestone 4 |
| `test_review_gate_reads_a_real_dumped_zero_commit_count_and_blocks:486` | left | — | milestone 4 |
| `test_review_gate_reads_a_real_dumped_untagged_count_and_blocks:498` | left | — | milestone 4 |
| `test_the_plan_hash_gate_compares_the_recorded_hash_to_the_review_hash:508` | left | — | milestone 4 |
| `test_exploration_output_gate_matches_a_caller_provided_suite:530` | left | — | milestone 4 |
| `test_exploration_output_gate_still_catches_an_implausible_dumped_suite:543` | left | — | milestone 4 |
| `test_critic_blockers_gate_fires_on_both_validation_phases:553` | left | — | milestone 4 |
| `test_verification_passed_gate_blocks_a_red_suite_on_the_verify_phase:566` | left | — | milestone 4 |
| `test_implement_blocked_gate_reads_a_real_dumped_blocked_result_and_blocks:575` | left | — | milestone 4 |
