# Test map: `am` `tests/test_integration.py`

Source: `am` at `74cc2a0`, `tests/test_integration.py` (13 tests), which tests `src/agent_manager/integration.py`. Card
`da5cbc72`.

Abbreviations: `IS` is `tests/modules/runs/application/services/test_integration_service.py`, `MI` is
`tests/modules/runs/application/logic/test_milestone_integration.py`, `DI` is `tests/modules/runs/domain/test_integration.py`,
`IO` is `tests/modules/runs/application/logic/test_integration_order.py`, `VS` is
`tests/modules/workflow/application/test_verify_suite.py`.

## Findings

1. `WorkflowSteps`, `SubtaskWalker` and `RunRecords` reach `workflow`'s and `runstore`'s controllers through
   `WorkflowControllerSteps`, `WorkflowSubtaskWalker` and `RunstoreRunRecords`, in `unlit/bootstrap/`
   ([test_bases.md](test_bases.md#findings) Finding 1). Closed by card `67fd98f3`:
   `tests/scenario/test_bootstrap_milestone_run.py::test_a_milestone_run_resolves_a_merged_base_and_an_integration_conflict_through_the_real_wiring`
   integrates a milestone, resolver included, through them.
2. Integrate over real git (the merge commits' order, the base and story branches untouched, `MERGE_HEAD` left in
   place, a person's commit kept on relaunch, the suite run in the integration worktree) is proved here over real `git`
   in a sandbox repository: `IS::test_integrate` reads the merge commits and the `MERGE_HEAD` git holds, and
   `IS::test_the_integrate_story_and_its_subtasks_are_stored_whole_and_the_merged_branches_are_untouched` the base and
   the story branches. That git answers as scripted is proved by `workflow`'s `test_merge_tip` table and the `git`-tier
   `test_git_cli_integrate.py::test_what_each_integrate_command_does_to_a_repository`. End to
   end, `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[integrate_clean]` compares the
   integration branch's merges and the untouched base,
   `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[integrate_red_suite]` the suite run in
   the integration worktree, and
   `tests/scenario/test_bootstrap_resolver_paths.py::test_an_unfinished_integration_merge_is_left_for_a_person_whose_commit_a_relaunch_keeps`
   the `MERGE_HEAD` a resolver that does not finish leaves and the person's commit a relaunch keeps. None, by design
   (the paths are driven end to end).
3. That the Integrate story, its subtasks and the resolver's phases land in a real store, with a `done` checkpoint, is
   proved by
   `tests/scenario/test_bootstrap_milestone_run.py::test_a_milestone_run_resolves_a_merged_base_and_an_integration_conflict_through_the_real_wiring`
   and `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[integrate_conflict_resolved]`. That a
   run holding them rebuilds from its events (`am` checked `rebuild_from_events`) is proved by `unlit status`'s
   comparison of the events with the stored run, clean for a finished and for an escalated resolver:
   `tests/scenario/test_bootstrap_resolver_paths.py::test_two_merged_bases_of_one_run_share_one_bases_story_and_the_run_replays_from_its_events`
   and
   `tests/scenario/test_bootstrap_resolver_paths.py::test_an_unfinished_integration_merge_is_left_for_a_person_whose_commit_a_relaunch_keeps`.
   None, by design (the comparison replays the run from its events).
4. A story whose tip did not exist surfaced as the workflow's `WorkflowStepError` from its merge, after earlier tips
   were merged, where bases refuses up front with `ref_exists`; carried from `am` (spec D3). `integrate` now looks
   every tip up first and escalates, naming each missing tip, with nothing merged
   (`tests/modules/runs/application/services/test_integration_service.py::test_integrate`). Closed by the deviation in
   [engine-deviations.md](../engine-deviations.md#a-missing-story-tip-escalates-before-anything-is-merged).
5. `integrate` takes no `store`, `run_id` or `runner_factory`: the walker and the records are bound to their run. None,
   by design.
6. `integration_branch` and `merge_order` were brought over earlier ([test_runs.md](test_runs.md#findings) Finding 8);
   their behaviour in this file's tests maps to `IO`. None, by design.

## Where each name went

| `am` name (`am:integration.py` line) | `unlit` place | Why |
|---|---|---|
| `PHASE` (38), `INTEGRATE_STORY_ID` (41), `INTEGRATE_STORY_TITLE` (44), `IntegrateSuccess` (48), `IntegrateEscalation` (60) | `unlit/modules/runs/domain/integration.py` (`PHASE` as `INTEGRATE_PHASE`) | values of the integration; the lists are tuples |
| `IntegrateOutcome` (70) | the return annotation of `IntegrationService.integrate` | no caller needs the alias |
| `integration_branch` (73), `merge_order` (78) | `unlit/modules/runs/application/logic/integration_order.py` | brought over earlier (Finding 6) |
| `_final_verification` (100) | `workflow`'s `VerifySuite` (the judgment, reached by `WorkflowSteps.verify_suite`) and `unlit/modules/runs/application/logic/milestone_integration.py` `final_verification_failure` (the text) | the suite runs in `workflow` |
| `_resolver_detail` (173) | `milestone_integration.integrate_resolver_detail` | every sentence is a rule |
| the story and subtask rows of `integrate_milestone` and `_resolve_conflict` | `milestone_integration.integrate_story`, `milestone_integration.integrate_subtask` | pure rows |
| `_resolve_conflict` (123), `integrate_milestone` (184) | `IntegrationService.integrate` (`unlit/modules/runs/application/services/integration_service.py`) over `WorkflowSteps.merge_tip`/`verify_suite`, `SubtaskWalker.walk_integrate`, `RunRecords` | the walk is `workflow`'s, the records `runstore`'s, each behind a port (Finding 1); no `run_id` (Finding 5) |
| the test file's `Repo`, `FakeResolver`, `FakeFactory`, `_FakeAdapter`, `_RecordingStore`, `_stub_walk`, `_cli_imports` | not brought over | the real code of a wired program (`tests/modules/runs/application/wired.py`) over the edge fakes of `tests/fakes/` stands for them |

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_clean_tips_merge_in_level_then_census_order_and_dispatch_no_agent:375` | reshaped | `IS::test_integrate`, `IO::test_merge_order_pairs_each_story_with_subtasks_with_its_tip_in_integrate_order` | row `clean tips merge in level then census order and walk nothing` (Finding 2) |
| `test_a_failing_final_verification_escalates_after_the_merges:404` | reshaped | `IS::test_integrate`, `MI::test_final_verification_failure` | row `a failing final verification escalates after the merges` |
| `test_empty_commands_without_the_opt_out_escalate_after_merging:425` | reshaped | `IS::test_integrate`, `MI::test_final_verification_failure`, `VS::test_verify_suite` | row `empty commands without the opt-out escalate after merging`; the text is `VerifySuite`'s |
| `test_empty_commands_with_the_opt_out_skip_the_final_check:443` | reshaped | `IS::test_integrate` | row `empty commands with the opt-out skip the final check` |
| `test_an_already_integrated_milestone_is_a_no_op:459` | reshaped | `IS::test_integrate` | row `an already integrated milestone is a no-op` (Finding 2) |
| `test_a_missing_story_tip_propagates_the_git_error:483` | reshaped | `IS::test_integrate` | rows `a missing story tip escalates before anything is merged` and `a failing merge propagates the workflow's error` (Finding 4) |
| `test_a_merge_already_in_progress_escalates_without_dispatching:511` | reshaped | `IS::test_integrate` | row `a merge already in progress escalates without walking` (Finding 2) |
| `test_a_conflict_resolves_the_same_way_on_the_pygents_engine:551` | reshaped | `IS::test_integrate` | row `a conflict is resolved under the integrate story`; the engine angle is `workflow`'s (Finding 3) |
| `test_resolve_conflict_walks_integrate_with_the_same_arguments:633` | reshaped | `IS::test_integrate`, `IS::test_the_resolver_is_given_the_tip_its_conflict_files_the_callers_suite_and_opt_out`, `IS::test_the_integrate_story_and_its_subtasks_are_stored_whole_and_the_merged_branches_are_untouched`, `MI::test_the_integrate_subtask_is_the_conflicting_story_on_the_integration_branch`, `MI::test_the_integrate_story_is_level_0_on_the_integration_branch` | row `a conflict is resolved under the integrate story`; the binding keys are read from the stopped resolver's checkpoint, the story and the subtask from the store |
| `test_a_refusing_resolver_escalates_and_leaves_merge_head_in_place:683` | reshaped | `IS::test_integrate`, `MI::test_the_integrate_resolver_detail_is_whole` | rows `a resolver that does not finish escalates and leaves the merge for a person`, `a stopped resolver walk escalates the same way` (Finding 2) |
| `test_two_conflicting_tips_dispatch_once_each_under_one_integrate_story:714` | reshaped | `IS::test_integrate` | row `two conflicting tips walk once each under one integrate story` |
| `test_a_relaunch_after_a_human_finished_the_merge_succeeds_without_dispatch:747` | reshaped | `IS::test_integrate` | row `a relaunch after a person finished the merge succeeds without walking` (Finding 2) |
| `test_integration_source_never_imports_cli:806` | left | — | `runs/application/` may not import `cli/`, held by `xarch check --strict` |

## Added

| `unlit` test | what it adds |
|---|---|
| `IS::test_integrate` | row `a failing final verification after a resolved conflict re-records the integrate story escalated` |
| `IS::test_integrate` | row `a relative repository is refused before any port` |
| `IS::test_integrate` | row `no story with a tip still verifies once and succeeds` |
| `IS::test_integrate` | row `a checkpoint mismatch propagates` |
| `IS::test_integrate` | row `a one-shot iterator of stories is read once` |
| `IS::test_integrate` | row `a refused final verification propagates after the merges` |
| `IS::test_a_second_integrate_on_the_same_service_records_the_integrate_story_again` | "recorded in this call" is per call |
| `MI::test_the_integrate_resolver_detail_is_whole` | the resolver's text whole, for an escalated, a stopped and an empty end |
| `DI::test_the_integrate_story_and_phase_are_named_integrate` | the story's id and title and the escalation's phase |
| `DI::test_each_outcome_keeps_its_fields_in_order_and_is_frozen` | `IntegrateSuccess`, `IntegrateEscalation` |
