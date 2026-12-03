# Test map: `am` `tests/test_integrate_workflow.py`

Source: `am` at `74cc2a0`, `tests/test_integrate_workflow.py`, which runs `src/agent_manager/workflow/integrate.py`'s
`INTEGRATE` end to end through `runtime.engine.run_subtask`, over a real git conflict. Card `6eaf7a21`.

## Findings

1. **The integrate workflow end to end is not proved**: a resolver that finishes the merge, leftover markers retried
   once with the gate's feedback, a resolved claim without a finished merge, a schema failure twice, a red suite after
   resolve, and an extra context without `merge_tip` each need a whole walk of `integrate` against a fake launcher and
   the real `pygents`. Closed by card `6215a331` (03.4.6.8).

## Where each class went

The file declares no class of the app. The workflow it runs is `DeclaredWorkflowsService.integrate` in
`unlit/modules/workflow/application/services/declared_workflows_service.py` ([test_integrate.md](test_integrate.md)).

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_a_resolver_that_finishes_the_merge_ends_done_and_verify_runs_in_the_worktree:334` | left | — | a whole walk of `integrate`: card 03.4.6.8 (Finding 1) |
| `test_leftover_markers_are_retried_once_with_the_gates_feedback_then_escalate:364` | left | — | a whole walk of `integrate`: card 03.4.6.8 (Finding 1) |
| `test_a_resolved_flag_without_a_finished_merge_is_rejected_by_git:388` | left | — | a whole walk of `integrate`: card 03.4.6.8 (Finding 1) |
| `test_a_result_that_fails_the_schema_twice_escalates_at_resolve:409` | left | — | a whole walk of `integrate`: card 03.4.6.8 (Finding 1) |
| `test_a_clean_resolve_followed_by_a_red_suite_escalates_at_verify:423` | left | — | a whole walk of `integrate`: card 03.4.6.8 (Finding 1) |
| `test_an_extra_context_without_merge_tip_fails_before_any_dispatch:436` | left | — | a whole walk of `integrate`: card 03.4.6.8 (Finding 1) |
