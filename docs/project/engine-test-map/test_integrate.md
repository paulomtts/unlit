# Test map: `am` `tests/workflow/test_integrate.py`

Source: `am` at `74cc2a0`, `tests/workflow/test_integrate.py`, which tests `src/agent_manager/workflow/integrate.py`.
Card `a7d41c09`. `am`'s `tests/steps/test_integrate.py` is mapped in
[test_integrate_step.md](test_integrate_step.md).

## Findings

None yet. Every test here is left for milestone 4, which writes its own findings.

## Where each class went

`workflow/integrate.py` is left for milestone 4.

## Tests

Every row is `left`: `workflow/task.py` and `workflow/integrate.py`, the declared workflows, import the steps and the
dispatcher, and so land with them in milestone 4 (`workflow`).

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_integrate_is_resolve_then_verify_with_no_worktree_phase:47` | left | — | milestone 4 |
| `test_resolve_is_the_resolver_judged_by_the_merge_gate_with_two_attempts:60` | left | — | milestone 4 |
| `test_verify_is_shaped_exactly_like_the_task_workflows_verify:72` | left | — | milestone 4 |
| `test_no_resolve_input_is_produced_by_another_phase_or_reserved:84` | left | — | milestone 4 |
| `test_the_workflow_still_holds_exactly_the_gates_this_suite_covers:137` | left | — | milestone 4 |
| `test_every_gate_binds_every_required_parameter_against_real_results:153` | left | — | milestone 4 |
| `test_the_merge_gate_binds_the_integration_worktree_and_never_the_git_runner:162` | left | — | milestone 4 |
| `test_the_verification_gate_passes_a_green_suite_on_the_verify_phase:172` | left | — | milestone 4 |
| `test_every_resolve_input_renders_through_the_shipped_table:180` | left | — | milestone 4 |
| `test_integrates_verify_binds_the_synthetic_subtasks_card_id:195` | left | — | milestone 4 |
