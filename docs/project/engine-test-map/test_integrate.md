# Test map: `am` `tests/workflow/test_integrate.py`

Source: `am` at `74cc2a0`, `tests/workflow/test_integrate.py`, which tests `src/agent_manager/workflow/integrate.py`.
Cards `a7d41c09`, `6eaf7a21`. `am`'s `tests/steps/test_integrate.py` is mapped in
[test_integrate_step.md](test_integrate_step.md).

## Findings

1. **Binding is not proved** (rows 84, 153, 162, 195): that `resolve`'s inputs are no context key the engine reserves,
   that every gate binds every required parameter, that the merge gate binds the integration worktree, and that
   `verify` binds the synthetic subtask's `card` need the runtime's `RESERVED_CONTEXT_KEYS`, `bind_arguments`,
   `gate_values` and `subtask_context`. Milestone 4, cards `c4d3cf88` (03.4.6.3) and `ce03275f` (03.4.6.4).

## Where each class went

`workflow/integrate.py`'s `INTEGRATE` is `DeclaredWorkflowsService.integrate` in
`unlit/modules/workflow/application/services/declared_workflows_service.py`; its timeout is the one
`agent_timeout` of `unlit/modules/workflow/application/logic/agent_timeout.py` ([test_declared.md](test_declared.md)).

## Tests

`I` is `tests/modules/workflow/application/services/test_integrate_declared.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_integrate_is_resolve_then_verify_with_no_worktree_phase:47` | moved | `I::test_integrate_is_resolve_then_verify_with_no_worktree_phase` | |
| `test_resolve_is_the_resolver_judged_by_the_merge_gate_with_two_attempts:60` | moved | `I::test_resolve_is_the_resolver_judged_by_the_merge_gate_with_two_attempts` | the gate is the bound `merge_completed_gate` of the service's `MergeGateService` |
| `test_verify_is_shaped_exactly_like_the_task_workflows_verify:72` | moved | `I::test_verify_is_shaped_exactly_like_the_task_workflows_verify` | |
| `test_no_resolve_input_is_produced_by_another_phase_or_reserved:84` | left | `I::test_no_resolve_input_is_produced_by_another_phase` | the producer half is proved; the reserved-key half needs the runtime (Finding 1) |
| `test_the_workflow_still_holds_exactly_the_gates_this_suite_covers:137` | moved | `I::test_the_workflow_still_holds_exactly_the_gates_this_suite_covers` | |
| `test_every_gate_binds_every_required_parameter_against_real_results:153` | left | — | needs the runtime's binding (Finding 1) |
| `test_the_merge_gate_binds_the_integration_worktree_and_never_the_git_runner:162` | left | — | needs the runtime's binding (Finding 1) |
| `test_the_verification_gate_passes_a_green_suite_on_the_verify_phase:172` | reshaped | `I::test_the_verification_gate_passes_a_green_suite_on_the_verify_phase` | bound from the test's own table, not the runtime's (Finding 1) |
| `test_every_resolve_input_renders_through_the_shipped_table:180` | reshaped | `I::test_every_resolve_input_renders_through_the_shipped_table` | the context is written by hand, not built by `subtask_context` (Finding 1) |
| `test_integrates_verify_binds_the_synthetic_subtasks_card_id:195` | left | — | needs the runtime's binding (Finding 1) |
