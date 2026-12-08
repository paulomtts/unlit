# Test map: `am` `tests/workflow/test_integrate.py`

Source: `am` at `74cc2a0`, `tests/workflow/test_integrate.py`, which tests `src/agent_manager/workflow/integrate.py`.
Cards `a7d41c09`, `6eaf7a21`, `b71967cd`. `am`'s `tests/steps/test_integrate.py` is mapped in
[test_integrate_step.md](test_integrate_step.md).

## Findings

1. **Binding is proved through the walk** (rows 84, 153, 162, 195). A whole `integrate` walk on the real engine
   binds every step and gate from the table the engine builds:
   `tests/modules/workflow/application/test_walk_integrate.py::test_walk_integrate[a resolver that finishes the merge ends done and verify runs in the worktree]`
   ends `done`, so every gate bound its parameters and the extra context's `merge_tip` and `conflict_files` are no
   reserved key (`tests/modules/workflow/application/test_walk_subtask.py::test_walk_subtask[a reserved extra key is refused]` shows a reserved one is
   refused); `tests/modules/workflow/application/test_walk_integrate.py::test_walk_integrate[a resolved claim without a finished merge is refused by the gate]`
   answers the merge gate's git questions in the integration worktree only, so the gate binds that worktree; and
   `tests/modules/workflow/application/test_walk_integrate.py::test_the_integrate_verify_runs_only_the_cards_commands_as_the_walked_card` proves `verify` runs
   as the walked card. Rows 84, 153 and 162 stay `left`: the walk proves them in part, not key by key or gate by
   gate. Closed by card `b71967cd`.

## Where each class went

`workflow/integrate.py`'s `INTEGRATE` is `DeclaredWorkflowsService.integrate` in
`unlit/modules/workflow/application/services/declared_workflows_service.py`; its timeout is the one
`agent_timeout` of `unlit/modules/workflow/application/logic/agent_timeout.py` ([test_declared.md](test_declared.md)).

## Tests

`I` is `tests/modules/workflow/application/services/test_integrate_declared.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_integrate_is_resolve_then_verify_with_no_worktree_phase:47` | moved | `I::test_integrate_is_resolve_then_verify_with_no_worktree_phase` | |
| `test_resolve_is_the_resolver_judged_by_the_merge_gate_with_two_attempts:60` | moved | `I::test_resolve_is_the_resolver_judged_by_the_merge_gate_with_two_attempts` | the gate is the bound `merge_completed_gate` of the service's `MergeGateService`; no table of result models is left to look `ResolveResult` up in ([test_results.md](test_results.md), Finding 3) |
| `test_verify_is_shaped_exactly_like_the_task_workflows_verify:72` | moved | `I::test_verify_is_shaped_exactly_like_the_task_workflows_verify` | |
| `test_no_resolve_input_is_produced_by_another_phase_or_reserved:84` | left | `I::test_no_resolve_input_is_produced_by_another_phase` | the producer half is proved; the reserved-key half is proved through the walk, not key by key (Finding 1) |
| `test_the_workflow_still_holds_exactly_the_gates_this_suite_covers:137` | moved | `I::test_the_workflow_still_holds_exactly_the_gates_this_suite_covers` | |
| `test_every_gate_binds_every_required_parameter_against_real_results:153` | left | `tests/modules/workflow/application/test_walk_integrate.py::test_walk_integrate[a resolver that finishes the merge ends done and verify runs in the worktree]` | proved through a whole walk, not gate by gate (Finding 1) |
| `test_the_merge_gate_binds_the_integration_worktree_and_never_the_git_runner:162` | left | `tests/modules/workflow/application/test_walk_integrate.py::test_walk_integrate[a resolved claim without a finished merge is refused by the gate]` | proved through a whole walk whose git answers only in the integration worktree; there is no `git_runner` parameter to bind (Finding 1) |
| `test_the_verification_gate_passes_a_green_suite_on_the_verify_phase:172` | reshaped | `I::test_the_verification_gate_passes_a_green_suite_on_the_verify_phase` | bound from the test's own table, not the runtime's (Finding 1) |
| `test_every_resolve_input_renders_through_the_shipped_table:180` | reshaped | `I::test_every_resolve_input_renders_through_the_shipped_table` | the context is written by hand, not built by `subtask_context` (Finding 1) |
| `test_integrates_verify_binds_the_synthetic_subtasks_card_id:195` | reshaped | `tests/modules/workflow/application/test_walk_integrate.py::test_the_integrate_verify_runs_only_the_cards_commands_as_the_walked_card` | through a whole `integrate` walk: `verify` runs with the walked card's id and the run's id (Finding 1) |
