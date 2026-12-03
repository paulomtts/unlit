# Test map: `am` `tests/test_integrate_workflow.py`

Source: `am` at `74cc2a0`, `tests/test_integrate_workflow.py`, which runs `src/agent_manager/workflow/integrate.py`'s
`INTEGRATE` end to end through `runtime.engine.run_subtask`, over a real git conflict. Card `6eaf7a21`; card
`6215a331` proves its rows.

## Findings

1. The conflict is not made by a real git: the whole walk reads the scripted answers of `integrate_answers.py` (a
   committed merge, a merge in progress), the shapes the merge gate's own tests pin. None, by design.

## Where each class went

The file declares no class of the app. The workflow it runs is `DeclaredWorkflowsService.integrate` in
`unlit/modules/workflow/application/services/declared_workflows_service.py` ([test_integrate.md](test_integrate.md)).

## Tests

`WI` is `tests/modules/workflow/application/test_walk_integrate.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_a_resolver_that_finishes_the_merge_ends_done_and_verify_runs_in_the_worktree:334` | reshaped | `WI::test_walk_integrate`, `WI::test_a_clean_integration_runs_its_suite_in_the_worktree` | row `a resolver that finishes the merge ends done and verify runs in the worktree` |
| `test_leftover_markers_are_retried_once_with_the_gates_feedback_then_escalate:364` | reshaped | `WI::test_walk_integrate`, `WI::test_a_retried_resolve_is_briefed_with_the_gates_feedback` | row `leftover markers are retried once with the gate's feedback then escalate` |
| `test_a_resolved_flag_without_a_finished_merge_is_rejected_by_git:388` | reshaped | `WI::test_walk_integrate` | row `a resolved claim without a finished merge is refused by the gate` |
| `test_a_result_that_fails_the_schema_twice_escalates_at_resolve:409` | reshaped | `WI::test_walk_integrate` | row `a result that fails the schema twice escalates at resolve` |
| `test_a_clean_resolve_followed_by_a_red_suite_escalates_at_verify:423` | reshaped | `WI::test_walk_integrate` | row `a clean resolve followed by a red suite escalates at verify` |
| `test_an_extra_context_without_merge_tip_fails_before_any_dispatch:436` | reshaped | `WI::test_walk_integrate` | row `an extra context without merge_tip is refused before any dispatch` |
