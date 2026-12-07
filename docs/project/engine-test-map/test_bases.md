# Test map: `am` `tests/test_bases.py`

Source: `am` at `74cc2a0`, `tests/test_bases.py` (38 tests), which tests `src/agent_manager/bases.py`. Card `b97774ca`.

Abbreviations: `BS` is `tests/modules/runs/application/services/test_bases_service.py`, `MB` is
`tests/modules/runs/application/logic/test_merged_base.py`, `DB` is `tests/modules/runs/domain/test_bases.py`, `DS` is
`tests/modules/runs/domain/test_steps.py`, `DE` is `tests/modules/runs/domain/test_errors.py`, `WS` is
`tests/modules/runs/application/ports/test_workflow_steps.py`, `SW` is
`tests/modules/runs/application/ports/test_subtask_walker.py`, `RR` is
`tests/modules/runs/application/ports/test_run_records.py`, `VS` is
`tests/modules/workflow/application/test_verify_suite.py`.

## Findings

1. `WorkflowSteps`, `SubtaskWalker` and `RunRecords` reach `workflow`'s and `runstore`'s controllers through
   `WorkflowControllerSteps`, `WorkflowSubtaskWalker` and `RunstoreRunRecords`, in `unlit/bootstrap/` (where importing
   both sides closes no import cycle, [test_runs.md](test_runs.md#findings) Finding 4; its tests lie in no tier), and
   `runstore`'s contract has `RecordStory`. Closed by card `67fd98f3`:
   `tests/scenario/test_bootstrap_milestone_run.py::test_a_milestone_run_resolves_a_merged_base_and_an_integration_conflict_through_the_real_wiring`
   builds a merged base, resolver included, through them.
2. `bases` over real git (two tips merged, a relaunch re-merging nothing, a removed or `rm -rf`'d worktree re-added, a
   sha tip, a conflict left in progress then resolved, a resumed resolver) is proved here as the calls `bases` makes
   and the answers it reads. That git answers as scripted is proved by `workflow`'s `test_ensure_worktree`,
   `test_merge_tip`, `test_check_ref` and `test_run_git` tables and by the `git`-tier
   `test_git_cli.py::test_what_each_ensure_command_does_to_a_repository` and
   `test_git_cli_integrate.py::test_what_each_integrate_command_does_to_a_repository`. End to end,
   `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[resume_killed_milestone]` builds a clean
   merged base and
   `tests/scenario/test_bootstrap_milestone_run.py::test_a_milestone_run_resolves_a_merged_base_and_an_integration_conflict_through_the_real_wiring`
   a conflicting one that the resolver finishes. A conflict left in progress and then continued by a resumed resolver
   is
   `tests/scenario/test_bootstrap_resolver_paths.py::test_a_base_whose_resolver_does_not_finish_is_left_mid_merge_and_a_resume_continues_it`;
   a relaunch that re-merges nothing after a person finished the merge, and adds back the removed worktree, is
   `tests/scenario/test_bootstrap_resolver_paths.py::test_a_relaunch_keeps_the_base_a_person_merged_and_adds_back_its_removed_worktree`.
   A tip given as a sha stays proved here alone. None, by design (a run hands `bases` the branches it names itself,
   never a sha).
3. That the resolver's story, subtask and phases land in a real store in the order story, subtask, phase, with a `done`
   checkpoint, is proved by
   `tests/scenario/test_bootstrap_milestone_run.py::test_a_milestone_run_resolves_a_merged_base_and_an_integration_conflict_through_the_real_wiring`.
   An `escalated` resolver checkpoint is proved by
   `tests/scenario/test_bootstrap_resolver_paths.py::test_a_base_whose_resolver_does_not_finish_is_left_mid_merge_and_a_resume_continues_it`,
   a `parked` one, resumed at `verify`, by
   `tests/scenario/test_bootstrap_resolver_paths.py::test_a_resolver_paused_after_its_merge_is_parked_and_a_resume_continues_at_verify`,
   and two bases in one run leaving one `bases` story by
   `tests/scenario/test_bootstrap_resolver_paths.py::test_two_merged_bases_of_one_run_share_one_bases_story_and_the_run_replays_from_its_events`.
   None, by design (the paths are driven end to end).
4. `build` is synchronous; running it off the event loop, and the two `am` tests that check every git and verify call
   runs off the loop thread, are the merged-base lane's. Closed by card `06229e10`.
5. `build` takes no `run_id` and has no fallback to the store's id: the walker is bound to its run. None, by design.
6. The resume refusal kept `am`'s words "needs a store, a story id and a runner factory", though `unlit` has no runner
   factory. It now says no resolver is available
   (`tests/modules/runs/application/logic/test_merged_base.py::test_each_text_is_whole`). Closed by the deviation in
   [engine-deviations.md](../engine-deviations.md#a-resolver-that-cannot-be-continued-is-refused-in-unlits-words).

## Where each name went

| `am` name (`am:bases.py` line) | `unlit` place | Why |
|---|---|---|
| `BASES_STORY_ID` (46), `BASES_STORY_TITLE` (49), `BaseResult` (72) | `unlit/modules/runs/domain/bases.py` | values of the merged base; the lists are tuples |
| `BaseFailed` (86) | `unlit/modules/runs/domain/errors.py` | the merged base's failure, still an exception |
| `resolver_card_id` (52), `_bases_story` (61), `_resolver_detail` (213), `_stopped_detail` (225), `_resolver_failure` (236), the texts of `_missing_tips` and `build` (289, 302, 341, 347), `_verify`'s texts (144, 151) | `unlit/modules/runs/application/logic/merged_base.py` (`resolver_card_id`, `bases_story`, `resolver_detail`, `stopped_detail`, `walk_failure`, `missing_tips_detail`, `no_resume_resolver_detail`, `unfinished_merge_detail`, `no_resolver_detail`, `verdict_failure`) | every sentence and pure decision is a rule |
| `_missing_tips` (99) | `BasesService.build` over `WorkflowSteps.ref_exists` | git runs only through `workflow` (`CheckRef`) |
| `_in_progress_tip` (108) | `BasesService` over `WorkflowSteps.resolve_ref` | git runs only through `workflow` (`RunGit`); the worktree is not checked first (spec D4) |
| `_resolve_conflict` (156) | `BasesService` over `RunRecords.record_subtask` and `SubtaskWalker.walk_integrate`; its context is `resolver_context`, its subtask `resolver_subtask` | the walk is `workflow`'s, the records `runstore`'s, each behind a port (Finding 1) |
| `build` (247) | `BasesService.build` (`unlit/modules/runs/application/services/bases_service.py`) | synchronous (Finding 4), no `run_id` (Finding 5) |
| `_verify` (132), its judgment | `workflow`'s `VerifySuite` over `SuiteVerdictService.judge`, reached by `WorkflowSteps.verify_suite` | the suite runs in `workflow` |

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_the_result_and_failure_shapes_are_the_plans:177` | reshaped | `DB::test_a_base_result_keeps_its_fields_in_order_and_is_frozen`, `DE::test_a_failed_base_keeps_its_detail_and_whether_it_was_stopped` | the lists are tuples |
| `test_build_is_a_plain_coroutine_that_does_not_import_grafo:193` | left | — | `build` is synchronous; `grafo` is held out of `application/` by `xarch check --strict` (Finding 4) |
| `test_two_clean_tips_merge_into_the_base:220` | reshaped | `BS::test_build` | row `two clean tips merge into the base` (Finding 2) |
| `test_building_twice_merges_nothing_the_second_time:239` | reshaped | `BS::test_build` | row `a tip the base already holds is already merged` |
| `test_a_tip_already_inside_the_other_is_already_merged:256` | reshaped | `BS::test_build` | row `a later tip inside the first is already merged` |
| `test_a_removed_base_worktree_is_re_added_and_nothing_is_re_merged:273` | reshaped | `BS::test_build` | row `a tip the base already holds is already merged` (ensure asked every build); the re-add is `workflow`'s ensure rows (Finding 2) |
| `test_an_rm_rf_base_worktree_is_re_added_and_nothing_is_re_merged:291` | reshaped | `BS::test_build` | same (Finding 2) |
| `test_a_tip_given_as_a_sha_is_merged_and_reported_as_given:317` | reshaped | `BS::test_build` | row `a tip given as a sha is reported as given` |
| `test_a_missing_tip_fails_naming_the_ref:512` | reshaped | `BS::test_build` | rows `a missing later tip fails before anything is cut`, `a missing first tip fails before anything is cut`, `two missing tips are both named` |
| `test_no_tips_is_refused_before_any_git:531` | reshaped | `BS::test_build` | row `no tips is refused before any port` |
| `test_a_conflict_is_resolved_by_the_integrate_resolver:543` | reshaped | `BS::test_build` | row `a conflict is resolved by the integrate resolver` (Finding 2) |
| `test_the_resolver_walk_is_journalled_under_the_bases_story:565` | reshaped | `BS::test_build`, `MB::test_the_bases_story_is_recorded_started_at_level_0`, `MB::test_the_resolver_subtask_is_started_on_the_base_in_its_worktree` | rows `a conflict is resolved by the integrate resolver`, `two conflicts are each resolved under one card` (Finding 3) |
| `test_a_clean_build_records_no_bases_story:595` | reshaped | `BS::test_build` | row `a clean build records and walks nothing` |
| `test_two_bases_in_one_run_share_one_bases_story:609` | reshaped | `BS::test_two_bases_in_one_run_record_the_same_bases_story` | the upsert is the store's (Finding 3) |
| `test_a_conflict_without_a_resolver_fails_for_a_human:632` | reshaped | `BS::test_build` | row `a conflict without a walker fails for a human` |
| `test_a_conflict_with_no_store_fails_for_a_human:654` | reshaped | `BS::test_build` | row `a conflict without records fails for a human` |
| `test_a_conflict_with_no_story_id_fails_for_a_human:668` | reshaped | `BS::test_build` | row `a conflict without a story id fails for a human` |
| `test_two_conflicts_in_one_base_are_each_resolved:688` | reshaped | `BS::test_build` | row `two conflicts are each resolved under one card` |
| `test_a_relaunch_after_a_resolved_conflict_dispatches_nothing:713` | reshaped | `BS::test_build` | row `a tip the base already holds is already merged` |
| `test_a_missing_run_id_falls_back_to_the_stores:733` | left | — | no `run_id` (Finding 5) |
| `test_a_resolver_that_gives_up_fails_the_base:750` | reshaped | `BS::test_build`, `MB::test_walk_failure` | row `an escalated resolver fails the base` |
| `test_a_stop_during_the_resolver_parks_it:782` | reshaped | `BS::test_build`, `MB::test_walk_failure` | row `a stopped resolver parks the base`; the stop inside the walk is `workflow`'s walk tests |
| `test_a_relaunch_after_an_escalation_does_not_re_dispatch:824` | reshaped | `BS::test_build` | row `an unfinished merge fails for a human` |
| `test_a_red_suite_after_a_resolved_conflict_fails_the_base:848` | reshaped | `BS::test_build` | row `an escalation at the resolver's verify fails the base` |
| `test_a_merge_in_progress_fails_for_a_human:873` | reshaped | `BS::test_build`, `BS::test_an_unfinished_merge_is_chained_to_the_failure` | row `an unfinished merge fails for a human` |
| `test_the_resolver_card_is_base_and_the_story_id:899` | moved | `MB::test_the_resolver_card_is_base_and_the_story_id` | |
| `test_a_resumed_resolver_parked_after_its_merge_continues_at_verify:904` | reshaped | `BS::test_build` | row `a resume parked after its merge counts the tip already merged` (Finding 2) |
| `test_a_resumed_resolver_rewound_to_its_failed_turn_finishes_the_merge:955` | reshaped | `BS::test_build` | row `a resume mid-merge counts the tip merged and resolved` (Finding 2) |
| `test_a_resumed_resolver_with_no_runner_factory_fails_for_a_human:989` | reshaped | `BS::test_build` | row `a resume without a resolver fails for a human` (Finding 6) |
| `test_a_failing_verify_fails_the_base:1014` | reshaped | `BS::test_build` | row `a failing suite fails the base naming the worktree` |
| `test_an_empty_suite_is_judged_before_running:1029` | reshaped | `BS::test_build`, `VS::test_verify_suite` | rows `a missing suite fails the base`, `an empty suite allowed to skip builds the base`; `VS` rows `an empty suite not allowed is missing and runs nothing`, `an empty suite allowed is verified and runs nothing` |
| `test_verification_runs_in_the_base_worktree:1047` | reshaped | `BS::test_build`, `VS::test_verify_suite` | row `two clean tips merge into the base`'s journal names the worktree; `VS` runs each command in the given folder |
| `test_every_git_and_verify_call_runs_off_the_event_loop_thread:1064` | reshaped | `tests/modules/runs/application/services/test_supervise_service.py::test_a_merged_bases_git_and_verify_calls_run_off_the_event_loop_thread` | `build` is synchronous; the merged-base lane runs it on a worker thread (Finding 4) |
| `test_git_and_verify_around_a_resolved_conflict_run_off_the_loop_thread:1098` | reshaped | `tests/modules/runs/application/services/test_supervise_service.py::test_a_merged_bases_git_and_verify_calls_run_off_the_event_loop_thread[a conflict resolved by the integrate walk]` | the resolver's walk runs off the loop thread too (Finding 4) |
| `test_cli_imports_catches_every_spelling_of_importing_cli:1180` | left | — | a test of the test's helper; layering is held by `xarch check --strict` |
| `test_cli_imports_ignores_imports_that_are_not_cli:1194` | left | — | same |
| `test_bases_source_never_imports_cli:1198` | left | — | `runs/application/` may not import `cli/`, held by `xarch check --strict` |
| `test_importing_bases_first_loads_no_cli_and_leaves_cli_and_orchestrate_importable:1205` | left | — | no import cycle to guard; layering is held by `xarch check --strict` |

## Added

| `unlit` test | what it adds |
|---|---|
| `BS::test_build` | row `a relative repository is refused before any port` |
| `BS::test_build` | row `a workflow step error propagates` |
| `BS::test_build` | row `a subtask walk error propagates` |
| `BS::test_build` | row `a checkpoint mismatch propagates` |
| `BS::test_build` | row `a resume naming no tip walks under the generic label` |
| `BS::test_build` | row `a resumed tip that names no commit is a workflow step error` |
| `BS::test_build` | row `a conflict after a resume records the story once` |
| `BS::test_build` | row `a failed ensure propagates and merges nothing` |
| `BS::test_build` | row `a stopped resumed resolver parks the base under the generic label` |
| `BS::test_build` | row `a refused verification propagates after the merges` |
| `MB::test_the_resolver_context_names_the_tip_and_files_then_the_gate` | the resolver's binding keys and their order |
| `MB::test_the_refs_a_resume_reads` | `MERGE_HEAD`, `<tip>^{commit}` and the generic label |
| `MB::test_each_text_is_whole` | every text of the merged base, whole |
| `MB::test_verdict_failure` | the three verdicts of the suite |
| `MB::test_is_already_merged` | when a tip is reported already merged |
| `DS::test_each_step_value_is_frozen_and_compares_by_value` | `TipMerge`, `SuiteVerdict`, `WalkEnd` |
| `DS::test_the_defaults` | `SuiteVerdict`'s and `WalkEnd`'s defaults |
| `DB::test_the_bases_story_is_named_bases_and_titled_merged_bases` | the story's id and title |
| `DE::test_an_unfinished_merge_keeps_its_worktree_and_message` | `UnfinishedMergeError` |
| `DE::test_a_workflow_failure_carries_the_workflow_s_message` | `WorkflowStepError`, `SubtaskWalkError` |
| `WS::test_each_step_answers_its_script_and_journals_its_call` | the fake honours the five new steps |
| `WS::test_an_unscripted_verdict_is_verified` | the fake's default verdict |
| `WS::test_a_scripted_exception_is_raised_after_the_call_is_journalled` | the fake raises what is scripted |
| `WS::test_an_unscripted_ref_or_tip_is_a_bug_of_the_test` | an unscripted step is a `LookupError` |
| `SW::test_ends_are_answered_in_order_and_each_walk_is_journalled` | the fake honours the port |
| `SW::test_a_scripted_exception_is_raised` | the fake raises what is scripted |
| `SW::test_a_walk_past_the_last_end_is_a_bug_of_the_test` | an unscripted walk is a `LookupError` |
| `RR::test_both_writes_are_journalled_in_order_into_a_shared_journal` | the fake honours the port |
| `VS::test_verify_suite` | rows `a green suite is verified`, `a red command fails with the suite's detail`, `an opt-out does not skip a given suite`, `an empty suite not allowed is missing and runs nothing`, `an empty suite allowed is verified and runs nothing`, `a command that cannot start is unrunnable naming it`, `a worktree that does not exist is refused`, `a relative worktree is refused` |
