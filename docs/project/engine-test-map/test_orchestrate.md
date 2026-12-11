# Test map: `am` `tests/test_orchestrate.py`

Source: `am` at `74cc2a0`, `tests/test_orchestrate.py`, which tests `src/agent_manager/orchestrate.py`. Cards
`74a873fc`, `736d7362`, `75120e02`, `87bdacd7`,
`bfe79a91`, `625b4209`, `6770729a`.

Abbreviations: `LN` is `tests/modules/runs/domain/test_lane.py`, `SP` is `tests/modules/runs/domain/test_supervisor_plan.py`,
`LR` is `tests/modules/runs/application/logic/test_lane_rows.py`, `CP` is
`tests/modules/runs/application/logic/test_controlled_payload.py`, `EP` is
`tests/modules/runs/application/logic/test_escalated_payload.py`, `BP` is
`tests/modules/runs/application/logic/test_bases_payload.py`, `PL` is
`tests/modules/runs/application/logic/test_plan_levels.py`, `ST` is
`tests/modules/runs/application/logic/test_story_tips.py`, `SV` is
`tests/modules/runs/application/logic/test_supervisor_plan.py`, `CO` is
`tests/modules/runs/application/logic/test_collect_outcomes.py`, `DR` is `tests/modules/runs/domain/test_resume.py`,
`DE` is `tests/modules/runs/domain/test_errors.py`, `RU` is
`tests/modules/runs/application/logic/test_resumable_run.py`, `FR` is
`tests/modules/runs/application/logic/test_find_run_milestone.py`, `OC` is
`tests/modules/runs/application/logic/test_open_cards.py`, `CD` is
`tests/modules/runs/application/logic/test_checkpoint_digest.py`, `SA` is
`tests/modules/runs/application/logic/test_stale_story_anchors.py`, `RP` is
`tests/modules/runs/application/ports/test_run_records.py`, `WS` is
`tests/modules/runs/application/ports/test_workflow_steps.py`, `MR` is
`tests/modules/runs/application/services/test_milestone_resume_service.py`, `PR` is
`tests/modules/runs/application/services/test_plan_record_service.py`, `US` is
`tests/modules/runs/application/services/test_repository_upkeep_service.py`, `RR` is
`tests/modules/workflow/application/test_refresh_repository.py`, `SC` is
`tests/modules/workflow/application/test_set_card_status.py`, `CK` is
`tests/modules/runs/application/logic/test_claim_keys.py`, `MC` is
`tests/modules/runs/application/logic/test_milestone_card_ids.py`, `SB` is
`tests/modules/runs/application/logic/test_story_blockers.py`, `PF` is
`tests/modules/runs/application/services/test_milestone_preflight_service.py`, `SN` is
`tests/modules/runs/application/services/test_story_census_service.py`, `RB` is
`tests/modules/runs/application/ports/test_runs_board.py`, `SY` is
`tests/modules/runs/application/services/test_story_preflight_service.py`, `BX` is
`tests/modules/runs/application/logic/test_board_prefixes.py`, `MB` is
`tests/modules/runs/application/logic/test_milestone_bases.py`, `BC` is
`tests/modules/runs/application/logic/test_board_claims.py`, `MS` is
`tests/modules/runs/application/logic/test_milestone_status.py`, `BF` is
`tests/modules/runs/application/services/test_board_preflight_service.py`, `DP` is
`tests/modules/runs/domain/test_preflight.py`, `SR` is
`tests/modules/runs/application/services/test_story_recorder_service.py`, `BA` is
`tests/modules/runs/application/logic/test_builds_a_base_alone.py`, `BO` is
`tests/modules/runs/application/services/test_base_only_lane_service.py`, `LS` is
`tests/modules/runs/application/services/test_lane_service.py`, `SD` is
`tests/modules/runs/application/ports/test_subtask_driver.py`, `GR` is
`tests/modules/runs/application/ports/test_graph_runner.py`, `GG` is
`tests/modules/runs/adapters/test_grafo_graph_runner.py`, `SU` is
`tests/modules/runs/application/services/test_supervise_service.py`, `TS` is
`tests/modules/runs/application/logic/test_lane_slot.py`, `KD` is
`tests/modules/runs/application/services/test_subtask_drive_service.py`, `YR` is
`tests/modules/runs/application/services/test_story_run_service.py`, `ME` is
`tests/modules/runs/application/services/test_milestone_engine_service.py`, `DN` is
`tests/modules/runs/application/logic/test_done_payload.py`, `IP` is
`tests/modules/runs/application/logic/test_integrated_payload.py`, `IE` is
`tests/modules/runs/application/logic/test_integrate_escalated_payload.py`, `RC` is
`tests/modules/runs/application/services/test_run_comment_service.py`, `RT` is
`tests/modules/runs/application/logic/test_resume_report.py`, `MN` is
`tests/modules/runs/application/services/test_milestone_run_service.py`, `BR` is
`tests/modules/runs/application/services/test_board_run_service.py`, `RN` is
`tests/modules/runs/application/test_run.py`, `KR` is
`tests/modules/runs/application/services/test_card_run_service.py`, `HO` is
`tests/modules/runs/application/services/test_hand_off_service.py`, `DX` is
`tests/modules/runs/application/services/test_detach_run_service.py`, `DB` is
`tests/modules/runs/application/services/test_detach_board_service.py`, `BS` is
`tests/modules/runs/application/logic/test_board_stem.py`, `TX` is
`tests/modules/runs/application/logic/test_report_text.py`, `RE` is
`tests/modules/runs/application/logic/test_reported_errors.py`, `AF` is
`tests/modules/runs/application/logic/test_assert_fresh_milestone_run.py`, `DT` is
`tests/modules/runs/domain/test_detach.py`, `ZS` is `tests/modules/runs/application/services/test_reset_service.py`, `ZK`
is `tests/modules/runstore/adapters/test_db_checkpoints.py`.

## Findings

1. `integrated_payload` and `integrate_escalated_payload` are built, each a pure rule over `IntegrateSuccess` or
   `IntegrateEscalation` (`IP`, `IE`; rows `t:748`, `t:764`, `t:782`). Closed by card `75120e02`.
2. `post_comment` is `RunCommentService.post`, one poster per run bound to the run id and the lease token: it queues the
   comment, then flushes its card's pending rows, a board refusal a warning (`RC`). There is no async twin: the lanes
   call it on their worker thread. Closed by card `75120e02`.
3. `Driver` is `SubtaskDriver` (`runs/application/ports/subtask_driver.py`), a port of `runs` answering `runs`' own
   `SubtaskDrive`: the store, the run id and the runner are the driver's binding, not parameters, and `commands` is a
   tuple. Closed by card `008d8ced`.
4. `escalated_payload` with `primary_story=None` no longer picks an escalation tied to no story over a lane's
   (`EP::test_an_unnamed_primary_is_never_the_escalation_tied_to_no_story`). Closed by `2f62ae6`: see
   [engine-deviations.md](../engine-deviations.md).
5. `collect_outcomes` takes the ids of the nodes that produced an output, not the `grafo` nodes; the adapter answers
   exactly those (`GG::test_a_node_answering_none_is_not_succeeded`). Closed by card `2fe248df`.
6. `t:732` is proved here only for the payload; the board status is `milestone_status`'s
   (`MS::test_either_cancel_key_reads_as_canceled`), and the run-end comment (`compose_run_end`) is another card's.
   Closed by card `321468e4`.
7. `RunRecords` and the two new `WorkflowSteps` methods have a fake and no adapter: `runstore`'s contract has no story
   or attempt write, no run load and no checkpoint read yet, and `workflow`'s `RefreshRepository` and `SetCardStatus`
   are not yet wired to `runs`. That a run of another repository's project is absent from `load_run` (`t:4633`) is the
   adapter's to prove. Closed by card `67fd98f3`:
   `tests/modules/runstore/adapters/test_db_run_reads.py::test_load_run_answers_the_projects_run_as_json` and
   `::test_load_run_of_another_projects_run_is_none` prove the read; `RunstoreRunRecords` and `WorkflowControllerSteps`
   are in `unlit/bootstrap/` (its tests lie in no tier), and through the real wiring a resume reads the run in
   `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[resume_killed_milestone]`, a milestone
   run refreshes git in
   `tests/scenario/test_bootstrap_milestone_run.py::test_a_milestone_run_resolves_a_merged_base_and_an_integration_conflict_through_the_real_wiring`,
   and a relaunch sets a stale story's card status in
   `tests/scenario/test_bootstrap_milestone_run.py::test_a_relaunch_rolls_a_stale_story_up_through_the_real_wiring`.
8. The milestone engine takes the workflows' digests by name (`digests`, which must name `task` and `integrate`;
   `ME::test_construction_refuses_digests_missing_a_workflow`), as `resume_checkpoints` does. Reading them from
   `workflow` needs a use case of its contract that answers a declared workflow's digest; its only caller is the
   composition root, whose adapter is blocked by the import cycle of `test_runs.md` Finding 4. Closed by card
   `67fd98f3`: `DescribeWorkflows` answers each declared workflow's digest
   (`tests/modules/workflow/application/test_describe_workflows.py`) and `_runs` hands them to the engine and the task
   resume.
9. Card `b97774ca` (not in this card's base) also creates `run_records.py`, `fake_run_records.py`,
   `test_run_records.py`, `WorkflowStepError`, and extends `WorkflowSteps`, `FakeWorkflowSteps` and the
   `WorkflowController` constructor; both sides are written to merge as a union (same names, signatures, docstrings,
   journal tuples). `open_cards` writes the resolver's id `base-<story id>` itself, the rule of that card's
   `resolver_card_id`; the first card whose base holds both points `open_cards` at `resolver_card_id`. Closed by card
   `06229e10`.
10. The milestone run's preflight calls `refresh_git` once, after its read-only refusals and before any record, so a
    failed fetch leaves no run: `PF::test_a_fresh_run_refreshes_git_once_after_every_refusal_then_builds_its_record`
    and `PF::test_a_failed_refresh_propagates_with_no_clock_read_and_no_record`. The whole fresh runs of `t:2129`,
    `t:2142` and `t:2180` are that refresh plus
    `ME::test_a_clean_milestone_run_drives_closes_the_window_integrates_then_records_done_and_releases_last`; a resume
    refreshes under its lease (`t:9618`):
    `ME::test_a_resume_reads_checkpoints_then_holds_then_refreshes_then_records_and_reopens` and
    `ME::test_a_failed_refresh_on_resume_propagates_with_nothing_recorded_and_the_hold_released`. Closed by card
    `75120e02`.
11. The plan recorded before the first drive and the stale-story re-roll, a refused re-roll ending as a warning in a
    `done` result, are proved for a story run by
    `ME::test_recorded_holds_the_lease_then_records_the_run_started_and_the_plan_pending`,
    `ME::test_a_clean_run_flushes_rerolls_and_drives_before_it_records_and_comments` and
    `ME::test_a_stale_story_is_rerolled_and_its_warning_reported`, and for a milestone run (`t:1599`'s snapshot) by
    `ME::test_a_clean_milestone_run_drives_closes_the_window_integrates_then_records_done_and_releases_last`; the
    re-roll (`t:2270`, `t:2290`) takes the same path for a milestone preflight. Closed by card `75120e02`.
12. `RunCheckpoint` holds what a resume reads; what the walker needs besides to continue it (its saved time and turn
    floor) is added with the walker's adapter. Closed by card `67fd98f3`: `RunCheckpoint` carries `saved_at` and
    `floor`
    (`tests/modules/runs/domain/test_resume.py::test_a_checkpoint_names_no_saved_time_and_no_floor_unless_given`), and
    `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[milestone_card_killed_in_plan]`
    resumes a recorded checkpoint through the walker.
13. The unknown-run refusal names `` `unlit runs` `` (`MR::test_a_run_the_records_do_not_hold_is_an_unknown_run`).
    Closed by `adace35`: see [engine-deviations.md](../engine-deviations.md).
14. `MilestonePreflight` carries no drive and the preflight takes no `driver`: the engine builds the lanes' supervisor,
    and with it the driver, from the recorded run row through `SuperviseFactory`, so the lanes drive with the run's
    launcher, harness timeouts and limit wait
    (`YR::test_the_supervisor_is_built_once_from_the_recorded_started_run_row`). Closed by card `736d7362`.
15. `RunRecords.live_claim` has a fake and no adapter: `runstore`'s contract has no read-only claim query, and the
    liveness judgement (`LeaseRow.is_live` at the read's own now, the host, the pid) is the adapter's, as for Finding
    7. Closed by card `67fd98f3`: runstore's `FindLiveClaim` judges liveness
    (`tests/modules/runstore/adapters/test_db_run_reads.py::test_a_live_claim_is_the_first_held_key_of_another_run`,
    `tests/modules/runstore/application/test_find_live_claim.py`).
16. `RunsBoard`'s `roots` and `tree` have a fake and no adapter (the shape is `workflow`'s `BoardModuleBoard`). Closed
    by card `67fd98f3`: `BoardModuleRunsBoard` wraps the workflow module's board adapter
    (`tests/modules/workflow/adapters/test_board_module_board.py`) and is in `unlit/bootstrap/` (its tests lie in no
    tier); a milestone run reads both through it in
    `tests/scenario/test_bootstrap_milestone_run.py::test_a_milestone_run_resolves_a_merged_base_and_an_integration_conflict_through_the_real_wiring`.
17. Card `bf93cdf1` (not in this card's base) also creates `runs_board.py`, `fake_runs_board.py`,
    `test_runs_board.py` and `BoardError`, and card `b97774ca` adds `WorkflowSteps.ref_exists` and the fake's
    `refs`; both sides are written to merge as a union (same names, signatures, docstrings, constructor and
    attributes), the class docstring of `RunsBoard` being widened to name both reads and comments. Closed by card
    `53aec9f1`.
18. `--repo-dir` is located by `Settle` (`tests/modules/runs/application/test_settle.py::test_settle` row `repo-dir`), not by the preflight: the service takes an
    absolute root (`ValueError` for a relative one). Closed by card `76c49443`.
19. A resume reports `took_over` from `RunRecords.took_over`, read once under the hold
    (`ME::test_a_resume_reports_resumed_and_took_over_on_every_shape`); taking over a dead holder's lease and claims
    is `runstore`'s (`tests/modules/runstore/adapters/test_db_leases.py::test_a_dead_claim_is_taken_over_within_its_project_only`),
    and the adapter that reports it is Finding 43's. Closed by card `75120e02`.
20. A fresh preflight refuses a missing milestone, base or prefix before anything runs
    (`PF::test_a_fresh_run_missing_an_input_or_with_a_relative_root_is_refused_before_anything`). Closed by
    `3a82cb2`: see [engine-deviations.md](../engine-deviations.md).
21. `preflight_story`'s `driver` argument and the preflight's `drive` are not built: as in Finding 14, the story run's
    lanes get their driver from the engine's `SuperviseFactory`
    (`YR::test_the_supervisor_is_built_once_from_the_recorded_started_run_row`). Closed by card `736d7362`.
22. The story preflight takes an absolute root and refuses a relative one
    (`SY::test_a_relative_root_is_refused_before_the_board_is_asked`), as the milestone preflight does; resolving
    `--repo-dir` is `Settle`'s (`tests/modules/runs/application/test_settle.py::test_settle` row `repo-dir`). Closed by card `76c49443`.
23. `_local_branch_exists` is not built: the board preflight's lookup is `WorkflowSteps.ref_exists(root,
    "refs/heads/<branch>")`, whose adapter is proved over a scripted git
    (`tests/modules/workflow/application/test_check_ref.py`); that a real git answers exit 1 (`False`) for a same-named
    tag or remote-tracking ref and fails with exit 128 outside a repository is proved on that lookup by
    `tests/git/modules/workflow/adapters/test_git_cli.py::test_the_local_branch_lookup_answers_for_local_branches_only`.
    Closed by card `5ca8f66f`.
24. The board preflight takes an absolute root and refuses a relative one
    (`BF::test_bad_arguments_are_refused_before_the_board_is_read`), as the milestone and story preflights do;
    `Settle` locates `--repo-dir` (`tests/modules/runs/application/test_settle.py::test_settle` row `repo-dir`). Closed by card `76c49443`.
25. `board_prefix_of` (how `run --board` derives each milestone's prefix from `--branch-prefix` and the card) is not
    built in the preflight, which takes the derivation as `branch_prefix_of`; the controller derives it from
    `RunBoard.branch_prefix` (`tests/modules/runs/application/test_run.py::test_run` row
    `a-board-prefix-is-derived-per-milestone`). Closed by card `76c49443`.
26. What a board run dispatches after its preflight (each milestone run, its `base_branch`, the order, nothing dispatched
    after a refusal) is the board run's: `BR::test_a_preflight_refusal_starts_no_milestone` and
    `BR::test_every_run_argument_reaches_each_milestone`. Closed by card `87bdacd7`.
27. `logic/` takes no callback (the `no-callbacks` guard), so the two rules that call one each come in two steps, the
    caller asking in between, as `blocker_tips` and `restricted_stories` do: `prefix_cards` lists the cards whose prefix
    is derived and `board_prefixes` checks the `(card id, prefix)` pairs; `bases_lookups` lists the integrate branches
    to look up and `milestone_bases` takes the local ones. Through `BoardPreflightService` the cards derived, the
    branches looked up, the answer and every refusal are the same; only the order differs where a call fails: every
    prefix is derived before any is checked, so a derivation that raises wins over an earlier card's blank or shared
    prefix; and every needed branch is looked up before any milestone's blockers are judged, so a lookup's
    `WorkflowStepError` wins over an earlier milestone's `MilestoneBlockersError`, and a branch two milestones need is
    looked up once, not once per milestone (`MB::test_a_branch_two_milestones_need_is_looked_up_once`,
    `BF::test_a_branch_two_milestones_need_is_looked_up_once`). Closed by the deviation
    [A board preflight derives every prefix and looks up every branch before it judges any](../engine-deviations.md#a-board-preflight-derives-every-prefix-and-looks-up-every-branch-before-it-judges-any).
28. No `am` test names `StoryRecorder`; its writes, outcomes and `KeyError` refusals are proved by the `SR` tests, and
    that each lane makes the right calls in the right order (the rows a lane's run leaves behind) by the lane rows of
    `test_orchestrate.md`. A `subtask_row` given with no subtask id raises `KeyError` instead of failing an `assert`;
    no lane makes that call. None, by design.
29. That the merged-base lane and the base-only lane write their rows and build their outcomes through the recorder
    (`base_only_lane` on `StoryRecorderService.without_rows`) is the lanes' to prove. Closed by card `06229e10`.
30. That `lane` writes a story's rows through the recorder (started on the first subtask, done, stopped, escalated with
    the started or the planned row) is the lane's to prove. Closed by card `008d8ced`.
31. `build_merged_base` is not built: it only forwarded to `bases.build`. Its runner factory is the `SubtaskWalker`
    `BasesService` is built with, and `resume_from` defaults to `None` there, so the lanes call `BasesService.build`
    directly. Wiring production's walker into the `BasesService` the lanes get is the composition root's. Closed by
    card `67fd98f3`: `_runs` builds `BasesService` with the run's walker, in `unlit/bootstrap/` (its tests lie in no
    tier), and that walker resolves a merged base's conflict through the real wiring in
    `tests/scenario/test_bootstrap_milestone_run.py::test_a_milestone_run_resolves_a_merged_base_and_an_integration_conflict_through_the_real_wiring`.
32. Both lanes post their comments through the run's `RunCommentService`, after the outcome each reports is recorded:
    a done comment on each finished subtask, an escalation comment on the escalated one (keyed by the lease token), a
    base-failed comment on a story whose merged base failed; a board refusal is one more warning on the outcome
    (`LS::test_a_clean_lane_posts_one_done_comment_per_subtask_and_none_on_its_story`,
    `LS::test_a_comment_the_board_refuses_is_a_warning_on_the_outcome`,
    `BO::test_a_failed_base_posts_a_base_failed_comment_on_the_story`,
    `ME::test_a_clean_run_leaves_a_done_comment_per_subtask_and_a_run_end_comment`). Closed by card `75120e02`.
33. The lane and the base-only lane are synchronous and take no slot; `SuperviseService` takes one around every lane
    that drives subtasks or builds a base alone, for the whole call, and runs it on a worker thread; a story with
    nothing left answers its tip on the loop with no slot (`SU::test_a_story_with_nothing_left_takes_no_slot`). Every
    stop check made after taking the slot is made on entry. On slots handed in (a board run's) a stop that fires ends
    the wait and the lane records `stopped` without a slot
    (`SU::test_a_lane_queued_on_a_slot_another_run_holds_ends_stopped_without_it`). Closed by card `2fe248df`.
34. What a whole run of merged-root stories shows (a base built only after both blockers returned, a dependent started
    only after it, no lane started behind a failed blocker, the run's `bases` and statuses) is proved here only for the
    lane; the order and the gate are the graph's:
    `SU::test_a_failed_blocker_leaves_the_stories_behind_it_pending_and_builds_no_base`,
    `SU::test_a_merged_story_runs_after_every_blocker_and_its_dependent_after_it`,
    `SU::test_a_done_merged_storys_dependent_waits_for_its_blockers`. Closed by card `2fe248df`.
35. The drive is `SubtaskDriveService` over `SubtaskWalker.walk_task` (`KD`); the walker's adapter over `workflow`'s
    `walk_subtask`, mapping `SubtaskSummary` onto `SubtaskDrive`, is blocked by the import cycle of `test_runs.md`
    Finding 4. Closed by card `67fd98f3`: `WorkflowSubtaskWalker` maps `SubtaskSummary` onto `SubtaskDrive`, in
    `unlit/bootstrap/` (its tests lie in no tier), run through the real wiring by
    `tests/scenario/test_bootstrap_card_run.py::test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring`.
36. `RunRecords.latest_open_checkpoint` has a fake and no adapter: the closed-card rule (newest row `done` or in a
    canceled run) and the across-runs read are `runstore`'s (`test_checkpoints.md`) and the adapter's. Closed by card
    `67fd98f3`: `tests/modules/runstore/application/test_show_open_checkpoint.py` and
    `tests/modules/runstore/adapters/test_db_run_reads.py::test_checkpoint_reads_answer_the_saved_rows` prove the
    closed-card rule over real rows.
37. A real agent finishing its phase and parking before the next on a pause (`t:5724`) is the walk's, and is proved end
    to end only by the replay. Closed by card `4bde458b`:
    `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[live_pause_resume]`.
38. A lane runs on a worker thread, which cannot be cancelled. When the graph's run is killed (a lane's
    `KeyboardInterrupt` or other `BaseException`) or cancelled, `supervise` aborts the run's stop, which kills what each
    lane's agent started, and ends only once every lane's thread has returned, so the hold is released after them
    (`SU::test_a_cancelled_supervise_stops_its_lanes_agents_and_ends_only_after_their_threads`,
    `SU::test_a_base_exception_in_one_lane_stops_the_others_agents_and_waits_for_its_thread`). Closed by the deviation
    [An interrupted run kills its agents](../engine-deviations.md#an-interrupted-run-kills-its-agents-and-keeps-its-lease-until-its-threads-return).
39. The two refusals of `MilestoneEngineService` are lifted: `recorded` runs the resume half
    (`ME::test_a_resume_reads_checkpoints_then_holds_then_refreshes_then_records_and_reopens`), and `run` integrates a
    milestone run (`ME::test_a_clean_milestone_run_drives_closes_the_window_integrates_then_records_done_and_releases_last`)
    and never builds Integrate for a story run (`ME::test_a_story_run_never_builds_integrate`). Closed by card
    `75120e02`.
40. A cancelled story run's subtask comment and the run-end comment's next command named `unlit run --milestone
    <milestone id>`, as `am` names `am run --milestone`. Both now name `unlit run --story <story id>`
    (`tests/modules/runs/application/services/test_milestone_engine_service.py::test_a_story_run_ends`). Closed by the
    deviation in [engine-deviations.md](../engine-deviations.md#a-run-that-cannot-be-resumed-is-told-its-own-relaunch).
41. The `RunRecords.controlled_async` adapter (over `runstore`'s `LiveControl.controlled`, the poll interval `am`'s
    `control_interval`) is not built, for `test_runs.md` Finding 4's import cycle; its fake is proved by
    `RP::test_controlled_async_applies_its_controls_in_order_then_awaits_the_work`. Closed by card `67fd98f3`:
    `tests/modules/runstore/adapters/test_db_run_holds.py::test_controlled_applies_a_pending_request_and_answers_the_work`
    and `::test_controlled_async_applies_a_pending_request_and_answers_the_work` prove it, over `LiveControl`
    (`tests/modules/runstore/adapters/test_live_control.py`).
42. Integrate runs on a worker thread, as its resolver runs an agent; a cancellation of the engine that arrives while
    the thread runs is held until the thread returns, then re-raised, so the hold is released only after it
    (`ME::test_a_cancel_during_integrate_waits_for_its_thread_before_the_hold_is_released`). `am`'s row `t:2779` named
    `_run_milestone_async`; the wait is the engine's, and the `Run` use case above it is
    `RN::test_run`'s. None, by design.
43. The adapter of `RunRecords.took_over` (over `runstore`'s `Lease.displaced`) and the production wiring of
    `PosterFactory` (`RunCommentService` over the run's outbox and clock) and `IntegrationFactory` (the run's walker
    over `workflow`, with the run's launcher and timeouts) are not built; the engine is proved over `FakeRunRecords`
    and `IntegrationService` on `FakeSubtaskWalker`. Closed by card `67fd98f3`:
    `tests/modules/runstore/adapters/test_db_run_holds.py::test_a_free_lease_was_taken_over_from_nobody` proves the
    takeover; `_runs` builds the poster and the integration factories, in `unlit/bootstrap/` (its tests lie in no
    tier), and a milestone run posts its comments and resolves an Integrate conflict through them in
    `tests/scenario/test_bootstrap_milestone_run.py::test_a_milestone_run_resolves_a_merged_base_and_an_integration_conflict_through_the_real_wiring`
    (also `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[integrate_conflict_resolved]`).
44. The `Run` use case takes resolved values only and starts a fresh run only (`RN::test_run`): its `detach` is card
    `bfe79a91`'s (`RN::test_a_refusal_is_the_same_with_or_without_detach`) and its `dry_run` is card `f809f3cb`'s
    (`RN::test_run` rows `a milestone is previewed`, `a story is previewed`, `a board is previewed`, `a detached dry
    run is refused`, `a card dry run is refused`); the `run` command's `--detach` and `--dry-run` flags and their usage
    errors are `Settle`'s and the command's
    (`tests/cli/commands/test_run.py::test_a_flag_refusal_is_a_usage_error_and_run_is_not_called`). Closed by card
    `76c49443`.
45. The `RunResult` variants (`RN::test_run`, one row per variant) are rendered as the envelope's `type` and exit code
    by the `run` command's refusal table
    (`tests/cli/commands/test_run.py::test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning`) and the exit
    code by `tests/cli/commands/test_run.py::test_an_ok_answer_is_printed_unchanged_and_exits_by_its_target`. Closed
    by card `76c49443`.
46. `RunRecords.hand_off`, `adopt`, `set_holder` and `release_handed_off` have a fake and no adapter (`RP`);
    `runstore`'s contract has no use case for them, and its `Lease` already adopts and sets a holder. Closed by card
    `67fd98f3`: `tests/modules/runstore/adapters/test_db_run_holds.py::test_an_adopted_lease_writes_under_its_token`,
    `::test_set_holder_records_the_pid_on_the_handed_off_lease` and
    `::test_a_handed_off_hold_releases_nothing_until_release_handed_off`.
47. The child's report renders the envelope as `am`'s `render` did, with `type` the raised error's class name (`TX`);
    the `run` command's foreground envelope names the same refusal the same
    (`tests/modules/runs/application/logic/test_report_text.py::test_an_error_report_names_the_errors_own_class_and_its_text`
    rows `a-store-refusal-is-its-kind`, `a-busy-repository-is-a-lock-timeout`;
    `tests/cli/commands/test_run.py::test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning`). Closed by card
    `76c49443`.
48. The real fork, the real `run.log` and `report.json` at mode 0600, a lease row naming the child's pid and this host,
    and a child that adopts the lease over its own store are proved together only end to end (`detached_*`,
    `story_detached_*`, `detached_board*`). Closed by card `4b324ec4`:
    `tests/scenario/test_replay_runs.py::test_a_scenario_whose_form_is_left_still_passes_its_checks[detached_milestone]`
    (the files' modes, the lease's pid and the report) and
    `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[story_detached_pause_resume]`.
49. The adapter `HarnessRunDetacher`, which would carry `RunDetacher` to `harness`'s `OpenRunLog`, `OpenBoardLog`,
    `WriteReport` and `Detach` (`LogOpened` as `RunFiles`, `BoardLogTaken` as `BoardLogExistsError`, `DetachRefused`
    as `DetachRefusedError`, `Detached` as `Child`), is not built: its import of `unlit.modules.harness.contract`
    closes the import cycle `runs → harness → runstore → runs` of [test_runs.md, Finding 4](test_runs.md#findings),
    which `xarch check --strict` refuses. `RunDetacher` is now proved over the real adapter, by every service that
    detaches (`HO`, `DX`, `DB`). Closed by card `67fd98f3`:
    `tests/acceptance/test_composition.py::test_a_detached_runs_log_lands_in_runstores_run_folder` proves the log
    lands in runstore's run folder; `HarnessRunDetacher` is built in `unlit/bootstrap/`, and the replay of story S9
    drives its detached runs (Finding 48).

50. The detached board child's error report for a `REPORTED_ERRORS` error of the engine is not driven over real code:
    `BoardRunService.engine` catches every `Exception` of a milestone as that milestone's `escalated` entry, so only
    `GrafoGraphRunner` raising could reach the report, and no edge makes it raise. The child's other two endings are
    driven (`DB::test_the_board_child_writes_the_envelope_a_foreground_board_run_answers`,
    `DB::test_an_unreported_board_engine_error_writes_no_report`), and the report's text is `error_report`'s
    (`tests/modules/runs/application/logic/test_report_text.py`). None, by design.

## Where each name went

| `am` name (`orchestrate.py` line) | What it is | `unlit` place |
|---|---|---|
| `LaneKind` (109), `LaneOutcome` (118) | how one story's lane ended, and what it did | `runs/domain/lane.py` |
| `LaneEscalated` (140), `LaneStopped` (150) | the exceptions a lane raises so its dependents never start, each carrying its outcome | `runs/domain/lane.py` |
| `stopped_row` (158), `escalation_row` (167) | the row shapes every payload lists a stopped or escalated lane in | `runs/application/logic/lane_rows.py` |
| `controlled_payload` (178) | the result of a run a `pause` or `cancel` ended | `runs/application/logic/controlled_payload.py` |
| `escalated_payload` (213) | the result of a run a lane escalated | `runs/application/logic/escalated_payload.py` |
| `bases_payload` (313), `with_bases` (331) | the `bases` key every result carries when a merged base was built | `runs/application/logic/bases_payload.py` |
| `PlannedStory` (406) | one pending story with its level, stack bases and tip; its `remaining` property is `remaining_subtasks(planned.story)` | `runs/domain/supervisor_plan.py` |
| `plan_levels` (428) | the pending stories' waves, each story planned | `runs/application/logic/plan_levels.py` |
| `story_tips` (466) | every story with subtasks and the branch its stack ends on | `runs/application/logic/story_tips.py` |
| `SupervisorPlan` (490) | what the supervisor schedules; `checkpoints` is `Mapping[str, Any]` | `runs/domain/supervisor_plan.py` |
| `supervisor_plan` (522) | a `SupervisorPlan` from the census, the waves and the store rows | `runs/application/logic/supervisor_plan.py` |
| `collect_outcomes` (553) | one outcome per lane after the graph ran; takes the ids of the nodes with an output | `runs/application/logic/collect_outcomes.py` |
| `REOPENED_STATUSES` (593), `MILESTONE_WORKFLOW` | the row statuses a resume records `started` again; the milestone workflow's name | `runs/domain/resume.py` |
| (the store's `Checkpoint` row, the `(card, Workflow)` pair) | what a resume reads of one checkpoint; one card a resume may continue | `runs/domain/resume.py`: `RunCheckpoint`, `OpenCard` |
| `resumable_milestone_run` (598) | the refusal order; the load | `runs/application/logic/resumable_run.py` (rule); `MilestoneResumeService.resumable_milestone_run` (load) |
| `find_run_milestone` (637) | the root card a resumed run drives | `runs/application/logic/find_run_milestone.py` |
| `open_cards` (674) | every card a resume may continue, with its workflow | `runs/application/logic/open_cards.py` |
| `_refuse_changed_workflow` (695) | the digest check and its message | `runs/application/logic/checkpoint_digest.py`: `refuse_changed_workflow` |
| `resume_point` (713), `resume_checkpoints` (735), `reopen_rows` (752) | the checkpoint reads and the reopening writes | `runs/application/services/milestone_resume_service.py` |
| `stale_story_anchors` (779) | each stale story and its anchor subtask | `runs/application/logic/stale_story_anchors.py` |
| `refresh_git` (571), `reroll_stale_stories` (805) | fetch and prune; the stale stories' rollup | `runs/application/services/repository_upkeep_service.py` |
| `record_plan` (826) | the pending plan written before the walk | `runs/application/services/plan_record_service.py` |
| `StoryRecorder` (907), `without_rows` (965) | every row one story's lane writes and every outcome it builds; a row-less one for a story with no subtasks | `runs/application/services/story_recorder_service.py`: `StoryRecorderService` |
| `build_merged_base` (849) | one story's base handed to `bases.build` with its resolver checkpoint | not built: the lanes call `BasesService.build` with `story_id` and `plan.checkpoints.get(resolver_card_id(story))` (Finding 31) |
| `builds_a_base_alone` (892) | whether a subtask-less story must still build its merged base | `runs/application/logic/builds_a_base_alone.py` |
| `base_only_lane` (1051) | a subtask-less story's lane: build its base, answer its tip | `runs/application/services/base_only_lane_service.py`: `BaseOnlyLaneService.run` (Findings 32, 33) |
| `Driver` (371) | one subtask's drive, the seam a lane calls | `runs/application/ports/subtask_driver.py`: `SubtaskDriver`; its answer `runs/domain/steps.py`: `SubtaskDrive` (Finding 35) |
| `lane` (1125) | one story's lane | `runs/application/services/lane_service.py`: `LaneService.run`; its recorder is built through the `recorders` factory the service is given (Findings 32, 33) |
| `runs.continuable_checkpoint` | a relaunch's checkpoint choice | `RunRecords.latest_open_checkpoint` then `is_continuable`, inside `LaneService.run` (Finding 36) |
| `control.card_claim`, `control.branch_claim` | the two claim key shapes | `runs/application/logic/claim_keys.py`: `card_claim`, `branch_claim` |
| `milestone_claims` (1541), `story_claims` (1561) | the keys a milestone run and a story run claim | `runs/application/logic/claim_keys.py` |
| `milestone_card_ids` (1585) | the cards a run's start flush covers | `runs/application/logic/milestone_card_ids.py` |
| `MilestonePreflight` (1601) | what stage 1 read and decided; no `drive` (Finding 14) | `runs/domain/preflight.py` |
| `preflight_milestone` (1625) | the sequence: reads, refusals, `refresh_git`, the record | `runs/application/services/milestone_preflight_service.py`: `MilestonePreflightService.preflight` |
| `preflight_story` (1889) | the sequence of a fresh story run: reads, refusals, `refresh_git`, the record; no `drive` (Finding 21) | `runs/application/services/story_preflight_service.py`: `StoryPreflightService.preflight` |
| `cli.refuse_claimed`, `cli.ClaimedError`, `cli._claimed_error` | the read-only claim refusal | `RunRecords.live_claim` (read); `runs/domain/errors.py`: `ClaimedError` (refusal and message); `runs/domain/claims.py`: `ClaimHolder` |
| `_restricted_stories` (1786) | a story run's stories: the done blockers it stacks on, then itself | `runs/application/logic/story_blockers.py`: `blocker_tips` (the refusal and the lookups to make), `restricted_stories` (the cut) |
| `_local_branch_exists` (2885), the lookup only | is a done blocker's tip, or a blocker's integrate branch, a local branch | `WorkflowSteps.ref_exists(root, "refs/heads/<branch>")`, asked by `StoryCensusService` and by `BoardPreflightService` |
| `story_census` (1832), `_story_plan` (1856) | a story run's census and its `(plan, levels, tips, keys)` | `runs/application/services/story_census_service.py`: `StoryCensusService.story_census`, `.story_plan` |
| `BoardStatus` (2710) | how one milestone of a board run ended | `runs/domain/models.py` |
| `board_prefixes` (2715) | each open milestone's branch prefix, then its direct blocker roots' | `runs/application/logic/board_prefixes.py`: `prefix_cards` (the cards to derive), `board_prefixes` (the derived pairs checked) (Finding 27) |
| `MilestoneBlockersError` (2766) | a milestone that would stack on two branches | `runs/domain/errors.py` |
| `milestone_bases` (2792), `_blocker_branch` (2776) | the branch each open milestone stacks on; a needed blocker's `<prefix>-integrate`, private to it | `runs/application/logic/milestone_bases.py`: `bases_lookups` (the branches to look up), `milestone_bases` (the bases, given the local ones) (Finding 27) |
| `board_claims` (2848) | every open milestone's claim keys, deduplicated | `runs/application/logic/board_claims.py` |
| `milestone_status` (2864) | a milestone run's payload read as a board status | `runs/application/logic/milestone_status.py` |
| `BoardPreflight` (2918) | what stage 1 of a board run read and decided | `runs/domain/preflight.py` |
| `preflight_board` (2941) | stage 1 of a board run: the argument checks, the board read, the refusals, the claim check | `runs/application/services/board_preflight_service.py`: `BoardPreflightService.preflight` |
| `GRAFO_LOGGER` (99) | the logger silenced for a graph's run | inside `runs/adapters/grafo_graph_runner.py`: `GrafoGraphRunner.run` |
| `run_until_killed` (1366), `build_dag_tree` (1398) | the graph's wait and its nodes and edges | inside `runs/adapters/grafo_graph_runner.py`: `GrafoGraphRunner.run`, behind `runs/application/ports/graph_runner.py`: `GraphRunner` |
| `supervise` (1439) | every lane as a graph node under the slots; the outcomes | `runs/application/services/supervise_service.py`: `SuperviseService.supervise`; the slot rule `runs/application/logic/lane_slot.py`: `takes_a_slot` (Findings 5, 33, 38) |
| `RecordedMilestoneRun` (1975) | a milestone run past its recorded stage: its id, lease token, plan rows and checkpoints; the store is the records' binding | `runs/domain/preflight.py` |
| `recorded_milestone_run` (1991), `run_milestone_engine` (2035) | stage 2 and stage 3 of a milestone run | `runs/application/services/milestone_engine_service.py`: `MilestoneEngineService.recorded`, `.run`; the lanes' supervisor from `SuperviseFactory` with the run's poster, Integrate from `IntegrationFactory` (Findings 14, 21, 43) |
| `integrated_payload` (264) | the `integrated` value of a clean milestone report | `runs/application/logic/integrated_payload.py` |
| `integrate_escalated_payload` (275) | the report of a run whose Integrate escalated | `runs/application/logic/integrate_escalated_payload.py` |
| `post_comment` (328), `post_comment_async` (342) | queue one comment and flush its card | `runs/application/services/run_comment_service.py`: `RunCommentService.post`; the lanes call it on their worker thread, there is no async twin (Finding 2) |
| `_in_thread_to_completion` (2376) | await work on a worker thread, holding a cancel until it returns | private to `MilestoneEngineService.run` (Finding 42) |
| `control.controlled` | the live control around the lanes | `RunRecords.controlled_async` (Finding 41) |
| `run_story` (2471), `_run_story_async` (2523) | one story through the milestone engine, no Integrate | `runs/application/services/story_run_service.py`: `StoryRunService.run` (async; the synchronous form is `RunsController.run` with a `RunStory` target) |
| `run_milestone` (2243), `_run_milestone_async` (2399) | one milestone run, fresh or resumed: the argument checks and its one event loop; the body in the caller's loop | `runs/application/services/milestone_run_service.py`: `MilestoneRunService.run`, `.run_async` |
| `run_board_engine` (2984), `run_board` (3039) | a board run of an approved preflight; the preflight then that run | `runs/application/services/board_run_service.py`: `BoardRunService.engine`, `.run` |
| `_run_board_async` (3217) | every open milestone as one graph node on one shared semaphore | inside `BoardRunService.engine`, over `GraphRunner`; each milestone through the `MilestoneRun` it is given |
| (none: `am`'s entries were functions) | the `Run` use case: one fresh run of a card, a story, a milestone or the board, answered as a result | `runs/application/controller.py`: `RunsController.run`; command `StartRun`, result `RunResult` (`runs/contract/`) |
| `_detach_recorded` (2566), `detach_milestone` (2608), `detach_story` (2658) | a fresh story or milestone run recorded here, its engine in a detached child | `runs/application/services/detach_run_service.py`: `DetachRunService.story`, `.milestone` and its private recorded hand-off; the fresh run's checks in `runs/application/logic/assert_fresh_milestone_run.py`; the child in `HandOffService` |
| `BoardLogExistsError` (3120) | a board log that already exists | `runs/domain/errors.py` |
| `detach_board` (3130) | a board run whose engine runs in a detached child | `runs/application/services/detach_board_service.py`: `DetachBoardService.run`; the stem in `runs/application/logic/board_stem.py` |

Not built here:

- `_utcnow` (340): the poster reads `Clock.now()`.
- `build_merged_base` (849): never built; the lanes call `BasesService.build` (Finding 31).

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_plan_levels_stacks_on_the_full_list_and_roots_on_a_done_blockers_tip:103` | reshaped | `PL::test_a_done_first_subtask_anchors_the_second_and_a_done_blocker_gives_its_tip` | `PlannedStory.remaining` is asked as `remaining_subtasks(planned.story)`: the domain may not import logic |
| `test_plan_levels_roots_a_two_blocker_story_on_its_merged_base:125` | moved | `PL::test_a_two_blocker_story_roots_on_its_merged_base` |  |
| `test_plan_levels_refuses_a_blocker_cycle_before_any_geometry:144` | moved | `PL::test_a_blocker_cycle_is_refused_before_any_geometry` |  |
| `test_plan_levels_roots_a_story_behind_a_subtask_less_two_blocker_story_on_that_base:152` | moved | `PL::test_a_story_behind_a_subtask_less_two_blocker_story_stacks_on_that_base` | the stories given as a tuple |
| `test_a_milestone_with_nothing_pending_plans_no_levels:169` | moved | `PL::test_a_milestone_with_nothing_pending_plans_no_levels` |  |
| `test_build_dag_tree_single_blocker_wires_edge:217` | reshaped | `GG::test_a_blocker_forwards_its_answer_to_its_dependent`, `GG::test_every_node_is_built_with_no_time_limit_and_its_id` | the edge and roots by behaviour, not `grafo`'s private fields |
| `test_build_dag_tree_multi_blocker_gets_an_edge_from_every_parent:238` | reshaped | `GG::test_a_join_runs_once_after_every_blocker_with_each_answer` |  |
| `test_build_dag_tree_no_forward_connects_without_kwarg:260` | reshaped | `GG::test_a_blocker_with_no_forward_name_forwards_nothing` | `forward` is each node's `forward_as` |
| `test_build_dag_tree_forward_returning_none_connects_without_kwarg:277` | reshaped | `GG::test_a_blocker_with_no_forward_name_forwards_nothing` |  |
| `test_build_dag_tree_roots_follow_items_order:298` | reshaped | `GG::test_every_root_starts_at_once_in_nodes_order` |  |
| `test_build_dag_tree_merged_item_still_forwards_to_its_dependent:313` | reshaped | `GG::test_a_join_runs_once_after_every_blocker_with_each_answer` |  |
| `test_build_dag_tree_empty_items:331` | reshaped | `GG::test_an_empty_graph_builds_no_executor` |  |
| `test_build_dag_tree_never_runs_an_item_whose_blocker_raised:335` | reshaped | `GG::test_a_node_whose_blocker_raised_never_runs` |  |
| `test_build_dag_tree_four_node_shape_completes:370` | reshaped | `GG::test_the_four_node_shape_completes` | the wall-clock gap is an event and loop turns |
| `test_story_tips_name_every_story_with_subtasks_in_census_order:418` | moved | `ST::test_story_tips_name_every_story_with_subtasks_in_census_order` |  |
| `test_milestone_claims_lists_milestone_remaining_subtasks_then_integration_branch:431` | moved | `CK::test_milestone_claims_lists_the_milestone_the_remaining_subtasks_then_the_integration_branch` |  |
| `test_milestone_claims_has_no_duplicates:451` | moved | `CK::test_milestone_claims_has_no_duplicates` |  |
| `test_story_claims_lists_milestone_story_remaining_subtasks_then_their_branches:467` | moved | `CK::test_story_claims_lists_the_milestone_the_story_the_remaining_subtasks_then_their_branches` |  |
| `test_story_claims_of_a_closed_story_are_the_milestone_and_story_cards_only:495` | moved | `CK::test_story_claims_of_a_closed_or_finished_story_are_the_milestone_and_story_cards_only` |  |
| `test_story_claims_has_no_duplicates:509` | moved | `CK::test_story_claims_has_no_duplicates` |  |
| `test_milestone_card_ids_cover_the_milestone_every_story_and_every_subtask:526` | moved | `MC::test_milestone_card_ids_cover_the_milestone_every_story_and_every_subtask` |  |
| `test_the_escalated_payload_names_the_primary_and_lists_the_rest_in_census_order:548` | moved | `EP::test_the_primary_is_named_and_the_rest_are_listed_in_census_order` | also the key order and the `warnings` object |
| `test_a_lone_escalation_payload_is_exactly_the_sequential_one:597` | moved | `EP::test_a_lone_escalation_has_no_also_escalated_stopped_or_completed_key` |  |
| `test_an_unnamed_primary_falls_back_to_the_first_escalation_in_census_order:619` | moved | `EP::test_an_unnamed_primary_falls_back_to_the_first_escalation_in_census_order` |  |
| `test_controlled_payload_on_pause_lists_stopped_completed_pending_and_the_resume_hint:635` | reshaped | `CP::test_a_pause_lists_stopped_completed_pending_and_the_resume_hint` | the hint reads `unlit resume run-1` |
| `test_controlled_payload_on_cancel_has_no_resume_and_lists_escalations_primary_first:671` | reshaped | `CP::test_a_cancel_lists_escalations_primary_first_and_has_no_resume_hint`, `CP::test_an_unmarked_cancel_leads_with_the_first_escalation` | split in two: the marked and the unmarked primary |
| `test_controlled_payload_on_cancel_without_escalations_omits_escalations_and_never_has_escalated:712` | reshaped | `CP::test_a_control_payload` | a table, one row per set of absent keys |
| `test_a_controlled_cancel_payload_reads_as_canceled_on_board_and_comment:732` | reshaped | `CP::test_a_cancel_payload_leads_with_the_canceled_status`, `MS::test_either_cancel_key_reads_as_canceled` | the payload is `CP`'s, the canceled board status `MS`'s; the run-end comment is card 03.5.2.1's `compose_run_end` (Finding 6) |
| `test_the_integrated_payload_is_plain_json_with_the_worktree_as_a_string:748` | reshaped | `IP::test_the_keys_come_in_order_with_the_worktree_as_a_string`, `IP::test_merged_and_resolved_are_new_lists_in_the_order_given` | `worktree` a `str`; Finding 1 |
| `test_the_integrate_escalation_payload_names_the_phase_story_and_files:764` | reshaped | `IE::test_a_conflict_names_the_phase_the_story_and_its_files`, `IE::test_warnings_is_the_list_given_and_there_is_no_failed_phase` | no `failed_phase` key; Finding 1 |
| `test_a_final_verification_escalation_payload_has_no_story:782` | reshaped | `IE::test_a_final_verification_escalation_names_no_story_and_no_files` | Finding 1 |
| `test_the_bases_payload_lists_every_built_base_in_outcome_order:790` | moved | `BP::test_the_bases_payload_lists_every_built_base_in_outcome_order` |  |
| `test_the_bases_key_is_added_only_when_a_base_was_built:812` | moved | `BP::test_the_bases_key_is_added_only_when_a_base_was_built` |  |
| `test_a_lane_outcome_has_no_base_by_default:819` | moved | `LN::test_a_lane_outcome_has_no_base_by_default` | also the other defaults |
| `test_lane_errors_carry_their_outcome:830` | moved | `LN::test_lane_errors_carry_their_outcome` |  |
| `test_the_supervisor_plan_roots_and_tips_every_census_story_done_ones_included:845` | moved | `SV::test_every_census_story_is_rooted_and_tipped_done_ones_included` |  |
| `test_outcomes_follow_t6_in_wave_order:864` | reshaped | `CO::test_outcomes_follow_the_lanes_in_wave_order` | the ids of the nodes with an output in place of the `grafo` nodes (Finding 5) |
| `test_an_error_that_is_no_lane_error_is_escalated_with_its_type_and_message:908` | reshaped | `CO::test_an_error_that_is_no_lane_error_is_escalated_with_its_type_and_message`, `EP::test_a_foreign_escalation_alone_is_the_primary` | the outcome half and the payload half; node ids (Finding 5) |
| `test_only_an_open_subtask_less_story_on_a_merged_root_builds_a_base_alone:932` | reshaped | `BA::test_builds_a_base_alone` | rows `an open subtask-less story on a merged root`, `a done one`, `one with a subtask`, `one on a tip root` |
| `test_a_base_only_lanes_outcome_follows_the_waves_in_census_order:942` | reshaped | `CO::test_a_base_only_lanes_outcome_follows_the_waves_in_census_order` | node ids in place of the `grafo` nodes (Finding 5) |
| `test_subtasks_run_in_order_each_stacked_on_the_one_before:1517` | reshaped | `MN::test_a_clean_milestone_run_drives_in_order_integrates_and_reports` | each drive's base is the subtask before it; Integrate before the `done` row |
| `test_the_whole_plan_is_recorded_pending_before_the_first_subtask_is_driven:1599` | reshaped | `PR::test_the_plan_is_recorded_pending_story_then_its_remaining_subtasks`, `ME::test_a_clean_milestone_run_drives_closes_the_window_integrates_then_records_done_and_releases_last` | the rows recorded; the snapshot is the rows the store holds when the first agent starts (Finding 11) |
| `test_a_done_subtask_is_skipped_but_still_anchors_the_next_base:1626` | reshaped | `MN::test_a_done_subtask_is_skipped_but_anchors_the_next_and_a_done_story_roots_its_dependent` | with `t:1644` in one test |
| `test_a_story_blocked_by_a_done_story_roots_on_that_storys_tip:1644` | reshaped | `MN::test_a_done_subtask_is_skipped_but_anchors_the_next_and_a_done_story_roots_its_dependent` | with `t:1626` in one test |
| `test_every_drivers_warnings_reach_the_result_in_order:1665` | reshaped | `MN::test_every_drives_warnings_reach_the_report_in_census_order` | the second story finishes first: the first agent of the first story waits until `b1` is done |
| `test_no_driver_resolves_to_cli_drive_subtask_async_at_call_time:1676` | reshaped | `tests/scenario/test_bootstrap_milestone_run.py::test_a_milestone_run_resolves_a_merged_base_and_an_integration_conflict_through_the_real_wiring` | the drivers are `_runs`' `SuperviseFactory`, built from the run's walker, never read at call time; its lanes drive every subtask (Finding 43) |
| `test_the_driver_protocol_mirrors_drive_subtask_async:1693` | reshaped | `SD::test_a_drive_is_journalled_and_answers_the_scripted_drive`, `KD::test_the_drive_walks_task_with_the_gate_parameters` | the port is `runs`' own; `SubtaskDriveService` is the drive that fits it (Finding 35) |
| `test_no_runner_factory_gives_integrate_cli_default_runner_factory_at_call_time:1703` | reshaped | `tests/scenario/test_bootstrap_milestone_run.py::test_a_milestone_run_resolves_a_merged_base_and_an_integration_conflict_through_the_real_wiring`, `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[integrate_conflict_resolved]` | Integrate's walker is `_runs`' `IntegrationFactory`, built from the run's walker (Finding 43) |
| `test_the_engine_selecting_modules_never_import_pygents:1735` | left | — | held by `xarch check --strict`: `pygents-only-in-workflow` (`architecture/unlit/unlit.yaml:393`), run by `tests/architecture/test_rules.py`; no `runs` file imports pygents |
| `test_an_integrate_escalation_is_recorded_and_reported_with_its_story_and_files:1747` | reshaped | `MN::test_an_integrate_escalation_is_recorded_reported_and_commented`, `ME::test_an_integrate_escalation_records_escalated_and_reports_its_payload` | row `conflict` |
| `test_an_integrate_that_raises_propagates_and_the_run_is_never_recorded_done:1782` | moved | `MN::test_an_integrate_that_raises_propagates_and_the_run_is_never_done` |  |
| `test_a_clean_milestone_is_integrated_before_the_run_is_recorded_done:1799` | reshaped | `MN::test_a_clean_milestone_run_drives_in_order_integrates_and_reports` | the store's events: the story `integrate` ends `done`, then the run row does; the last suite ran in the integration worktree |
| `test_an_integrate_escalation_records_the_run_escalated_and_leaves_the_branch:1837` | reshaped | `MN::test_an_integrate_escalation_is_recorded_reported_and_commented` | the run row ends `escalated`; the integration branch keeps the merges made before the escalation |
| `test_an_all_done_milestone_runs_no_lane_and_still_integrates:1887` | moved | `MN::test_a_milestone_with_nothing_left_records_done_and_still_integrates` |  |
| `test_a_relaunch_after_an_integrate_escalation_retries_integrate:1925` | moved | `MN::test_a_relaunch_after_an_integrate_escalation_retries_integrate` |  |
| `test_relaunching_a_finished_integrated_milestone_leaves_the_integration_tip:1973` | reshaped | `MN::test_relaunching_an_integrated_milestone_integrates_again_from_its_tip` | the integration branch ends on the same commit after both runs; the second only verifies it |
| `test_a_milestone_with_nothing_pending_still_records_a_done_run:2007` | moved | `MN::test_a_milestone_with_nothing_left_records_done_and_still_integrates` |  |
| `test_an_escalation_stops_the_run_before_the_next_story:2035` | reshaped | `MN::test_an_escalation_stops_the_run_and_reports_its_level` | row `first-level` |
| `test_an_escalation_in_a_later_level_reports_that_level:2073` | reshaped | `MN::test_an_escalation_stops_the_run_and_reports_its_level` | row `later-level` |
| `test_a_driver_that_raises_is_recorded_as_an_escalation:2093` | reshaped | `LS::test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message` | row `the driver raises`; B never started is the graph's (Finding 34) |
| `test_a_keyboard_interrupt_from_the_driver_is_not_swallowed:2117` | reshaped | `LS::test_a_keyboard_interrupt_from_the_driver_is_not_swallowed` | the interrupt propagates as it is, the stop untouched |
| `test_a_repo_with_no_origin_prunes_worktrees_and_never_fetches:2129` | reshaped | `RR::test_refresh_repository`, `US::test_refresh_git_refreshes_the_repository_once` | row `a repository with no remote is only pruned`; the run calls it: Finding 10 |
| `test_an_origin_remote_is_fetched_exactly_once_before_the_prune:2142` | reshaped | `RR::test_refresh_repository`, `US::test_refresh_git_refreshes_the_repository_once` | row `a repository with origin is fetched and pruned under one lock hold` |
| `test_a_remote_that_is_not_literally_origin_is_not_fetched:2164` | reshaped | `RR::test_refresh_repository` | row `remotes that are not exactly origin are never fetched` |
| `test_a_failed_fetch_propagates_and_leaves_no_run_behind:2180` | reshaped | `RR::test_refresh_repository`, `US::test_a_failed_or_busy_refresh_propagates` | row `a failing fetch is reported with no prune and the lock released`; no run left: Finding 10 |
| `test_refresh_git_prunes_under_the_git_lock:2214` | reshaped | `RR::test_refresh_repository` | row `a repository with origin is fetched and pruned under one lock hold` (lock, three commands, unlock) |
| `test_a_git_lock_timeout_in_refresh_git_propagates_before_any_git_call:2236` | reshaped | `RR::test_refresh_repository` | row `a busy lock is reported and no git runs` |
| `test_only_a_stale_story_is_anchored_and_on_its_last_done_subtask:2253` | moved | `SA::test_only_a_stale_story_is_anchored_and_on_its_last_done_subtask` |  |
| `test_a_stale_story_is_rolled_up_to_done_and_so_is_the_milestone:2270` | reshaped | `US::test_a_stale_story_is_rerolled_done_through_its_anchor`, `SC::test_set_card_status` | row `a status is written and rolled up to the milestone`; the run's result: Finding 11 |
| `test_a_failed_stale_rollup_is_a_warning_and_the_run_goes_on:2290` | reshaped | `US::test_a_failed_reroll_is_a_warning_naming_the_story_and_its_anchor_and_the_next_story_is_rerolled` | the run going on: Finding 11 |
| `test_a_board_read_that_fails_inside_a_lane_is_an_escalation_of_that_subtask:2316` | reshaped | `LS::test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message` | rows `the subtasks board read fails`, `the storys board read fails` |
| `test_a_bound_below_one_is_refused_before_anything_is_written:2360` | reshaped | `MN::test_a_fresh_run_with_bad_arguments_is_refused_before_anything` | rows `bound-zero`, `bound-negative` |
| `test_the_bound_is_recorded_in_the_run_config:2374` | reshaped | `MN::test_every_run_input_reaches_the_recorded_run`, `MN::test_the_lanes_share_the_callers_slots` | row `bound`; the bound is recorded when `slots` is given too |
| `test_a_fresh_run_records_its_milestones_full_id:2384` | reshaped | `MN::test_a_clean_milestone_run_drives_in_order_integrates_and_reports` | both run rows carry the milestone's full id |
| `test_every_story_of_a_level_runs_at_once_and_each_keeps_its_subtask_order:2394` | reshaped | `SU::test_every_ready_story_runs_at_once_and_each_keeps_its_subtask_order` |  |
| `test_at_most_max_concurrent_lanes_run:2434` | reshaped | `SU::test_no_more_than_max_concurrent_lanes_run` | the window is a barrier at each subtask's first agent launch; a subtask counts until its review ends |
| `test_two_supervise_calls_sharing_one_semaphore_never_exceed_it_combined:2534` | reshaped | `SU::test_two_calls_sharing_one_semaphore_never_exceed_it_combined` |  |
| `test_an_escalation_in_one_sharing_call_leaves_the_other_its_slots:2598` | reshaped | `SU::test_an_escalation_in_one_sharing_call_leaves_the_other_its_slots` |  |
| `test_the_async_core_takes_run_milestones_parameters_plus_slots:2658` | reshaped | `MN::test_the_lanes_share_the_callers_slots` | `run_async` takes `run`'s parameters plus `slots` |
| `test_run_milestone_refuses_bad_arguments_before_starting_an_event_loop:2675` | moved | `MN::test_bad_arguments_are_refused_inside_a_running_loop_without_starting_one` |  |
| `test_the_async_core_awaited_in_a_running_loop_is_bounded_by_the_callers_semaphore:2701` | reshaped | `MN::test_the_lanes_share_the_callers_slots` | the first agent of each subtask sees the caller's semaphore held |
| `test_cancelling_the_async_core_mid_integrate_waits_for_integrate_before_closing_the_store:2779` | reshaped | `ME::test_a_cancel_during_integrate_waits_for_its_thread_before_the_hold_is_released` | the store closing is the hold's release; the wait is the engine's (Finding 42) |
| `test_an_escalation_parks_the_other_lane_and_its_dependent_stays_pending:2837` | reshaped | `SU::test_an_escalation_parks_the_running_lane_and_its_dependent_stays_pending` |  |
| `test_a_lane_between_subtasks_sees_the_stop_and_never_drives_the_next:2882` | reshaped | `LS::test_a_lane_between_subtasks_sees_the_stop_and_never_drives_the_next` | the other lane's escalation is a stop triggered while the done comment of the first subtask is queued |
| `test_two_escalations_in_one_tick_give_one_primary:2913` | moved | `MN::test_two_escalations_in_one_tick_give_one_primary` | the two reviews, each leaving a blocker, meet on a `threading.Barrier(2)` |
| `test_a_lane_that_raises_escalates_and_parks_its_sibling:2967` | reshaped | `LS::test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message`, `LS::test_a_lane_between_subtasks_sees_the_stop_and_never_drives_the_next` | the stop triggered, and a lane seeing it; two lanes side by side is the graph's (Finding 34) |
| `test_stop_while_waiting_for_a_slot_ends_stopped:3002` | reshaped | `SU::test_a_lane_waiting_for_a_slot_when_the_stop_fires_ends_stopped` | row `an escalation` |
| `test_a_keyboard_interrupt_in_one_lane_cancels_the_other_and_propagates:3037` | reshaped | `GG::test_a_base_exception_ends_the_run_at_once_and_cancels_the_other_nodes`, `SU::test_a_base_exception_in_one_lane_stops_the_others_agents_and_waits_for_its_thread` | the other lane's agents are killed and its thread waited for (Finding 38) |
| `test_a_plain_base_exception_in_one_lane_cancels_the_other_and_propagates:3123` | reshaped | `GG::test_a_base_exception_ends_the_run_at_once_and_cancels_the_other_nodes`, `SU::test_a_base_exception_in_one_lane_stops_the_others_agents_and_waits_for_its_thread` | Integrate never running is the engine's: `ME::test_the_lanes_raising_leaves_no_final_row_and_no_comment`, `MN::test_a_lane_crash_after_a_pause_propagates_releases_and_records_neither` |
| `test_cancelling_run_until_killed_cancels_the_work_it_awaits:3166` | reshaped | `GG::test_cancelling_the_run_cancels_every_running_node` |  |
| `test_warnings_and_completed_follow_census_order_not_finish_order:3195` | reshaped | `MN::test_every_drives_warnings_reach_the_report_in_census_order` | `completed` too |
| `test_a_story_starts_when_its_blocker_finishes_not_its_level:3223` | reshaped | `GG::test_a_dependent_starts_when_its_blocker_answers_while_another_root_still_runs`, `SU::test_a_story_starts_when_its_blocker_finishes_not_after_its_wave` |  |
| `test_a_chain_finishes_with_one_slot:3255` | moved | `SU::test_a_chain_finishes_with_one_slot` |  |
| `test_a_story_behind_a_subtask_less_story_waits_for_the_blocker_beneath:3279` | reshaped | `SU::test_a_story_behind_a_subtask_less_story_waits_for_the_blocker_beneath` | the subtask-less story is a closed one: the preflight refuses an open one |
| `test_a_milestone_with_no_stories_finishes_without_a_tree:3301` | reshaped | `SU::test_a_milestone_with_no_stories_has_nothing_to_run`, `GG::test_an_empty_graph_builds_no_executor` | the clean `done` that integrates is the engine's: `MN::test_a_milestone_with_nothing_left_records_done_and_still_integrates` |
| `test_a_lane_bug_becomes_escalated_with_type_and_message:3317` | reshaped | `LS::test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message` | row `the second subtasks driver raises` |
| `test_every_node_has_no_timeout:3344` | reshaped | `GG::test_every_node_is_built_with_no_time_limit_and_its_id` |  |
| `test_each_blocker_forwards_its_tip_to_its_dependent:3371` | reshaped | `SU::test_each_story_is_a_node_forwarding_its_tip_to_its_dependents` | read from the repository: each branch holds the work of the tips it is stacked on |
| `test_a_lane_outlives_the_default_node_timeout:3420` | reshaped | `GG::test_every_node_is_built_with_no_time_limit_and_its_id` | no wall clock: a node built with `timeout=None` is never timed out by `grafo` |
| `test_report_keeps_levels_as_waves:3442` | reshaped | `MN::test_a_clean_milestone_run_drives_in_order_integrates_and_reports` | `levels` in the whole report |
| `test_only_orchestrate_imports_grafo:3460` | left | — | held by `xarch check --strict`: `grafo-only-in-runs` (`architecture/unlit/unlit.yaml:405`) and `adapters/`' libraries (l. 112); the service and the port are `libraries: none` |
| `test_a_lane_bug_keeps_stdout_one_json_line:3479` | reshaped | `GG::test_the_run_logs_nothing_and_restores_the_grafo_logger_level` | stdout through the command line is the replay's |
| `test_an_escalation_parks_running_lanes_and_blocks_new_ones:3559` | reshaped | `SU::test_an_escalation_parks_the_running_lane_and_its_dependent_stays_pending`, `GG::test_after_an_error_no_node_that_has_not_started_starts` | the parked lane's agent is held at its first launch until the stop pauses a registered stand-in; real pygents agents are the replay's |
| `test_a_pygents_relaunch_continues_a_matching_open_checkpoint_and_starts_the_rest_fresh:3710` | reshaped | `LS::test_a_relaunch_continues_a_matching_open_checkpoint_and_starts_the_rest_fresh` | the closed-card rule (`done` newest) is `latest_open_checkpoint`'s adapter's (Finding 36) |
| `test_a_checkpoint_lookup_that_fails_escalates_that_subtask:3740` | reshaped | `LS::test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message` | row `the checkpoint read fails` |
| `test_a_relaunch_after_am_reset_starts_the_card_fresh_at_worktree:3799` | reshaped | `ZS::test_each_checkpointed_pair_is_reported_with_the_run_a_relaunch_would_continue`, `LS::test_a_relaunch_continues_a_matching_open_checkpoint_and_starts_the_rest_fresh` | row `none-open`; both worktree rows and both reasons: after the reset `latest_open_checkpoint` answers `None` (Finding 36), so the lane starts the card fresh |
| `test_a_relaunch_after_am_reset_does_not_fall_back_to_an_older_runs_open_row:3839` | reshaped | `ZS::test_each_checkpointed_pair_is_reported_with_the_run_a_relaunch_would_continue`, `ZK::test_latest_open_checkpoint_is_none_when_the_newest_row_is_in_a_canceled_run` | row `none-open`; the newest-row rule is `runstore`'s |
| `test_a_relaunch_after_am_reset_continues_the_run_open_in_names:3861` | reshaped | `ZS::test_each_checkpointed_pair_is_reported_with_the_run_a_relaunch_would_continue`, `LS::test_a_relaunch_continues_a_matching_open_checkpoint_and_starts_the_rest_fresh` | row `another-run`; row `a turn under the task digest` |
| `test_a_merged_root_story_builds_its_base_after_both_blockers_and_runs_on_it:3964` | reshaped | `LS::test_a_merged_story_builds_its_base_from_the_blockers_tips_before_its_first_subtask`, `BO::test_a_built_base_answers_the_storys_tip_and_finishes_done_with_its_base` | the base before the first subtask; after both blockers is the graph's (Finding 34). The base-only half is the `BO` test |
| `test_a_merged_root_story_with_one_escalated_blocker_is_never_driven:4014` | reshaped | `SU::test_a_failed_blocker_leaves_the_stories_behind_it_pending_and_builds_no_base` | row `a merged story` |
| `test_a_merged_root_story_behind_an_edge_child_completes_instead_of_hanging:4047` | reshaped | `SU::test_a_merged_story_runs_after_every_blocker_and_its_dependent_after_it`, `GG::test_the_four_node_shape_completes` |  |
| `test_a_given_runner_factory_reaches_the_base_builder:4085` | reshaped | `BO::test_a_conflicting_tip_is_resolved_through_the_walker_the_bases_were_built_with` | the factory is the walker `BasesService` holds (Finding 31) |
| `test_a_done_blockers_existing_tip_goes_into_the_base:4096` | reshaped | `LS::test_a_merged_story_builds_its_base_from_the_blockers_tips_before_its_first_subtask` | the tips read from `plan.tips` in blocker order |
| `test_a_run_with_no_merged_root_builds_no_base_and_reports_no_bases:4120` | reshaped | `BA::test_builds_a_base_alone`, `ME::test_a_clean_milestone_run_drives_closes_the_window_integrates_then_records_done_and_releases_last` | rows `one on a tip root`, `one on a base root`; the absent `bases` key is `bases_payload`'s (`BP`) and the clean milestone report's, compared whole |
| `test_a_lane_that_escalates_after_building_its_base_still_lists_it:4133` | moved | `MN::test_a_lane_that_escalates_after_building_its_base_still_lists_it` |  |
| `test_an_integrate_escalation_still_lists_the_bases_built:4150` | reshaped | `MN::test_an_integrate_escalation_is_recorded_reported_and_commented` | both rows keep `bases` |
| `test_a_failed_base_escalates_the_story_at_base_and_parks_a_running_sibling:4168` | reshaped | `LS::test_a_failed_base_escalates_the_story_at_base`, `BO::test_a_failed_base_escalates_at_base_and_triggers_the_stop` | parking the sibling is the graph's (Finding 34). The base-only half is the `BO` test |
| `test_a_base_whose_resolver_was_stopped_ends_stopped_not_escalated:4226` | reshaped | `LS::test_a_base_whose_resolver_was_stopped_ends_stopped_not_escalated`, `BO::test_a_parked_resolver_stops_the_lane_without_triggering_the_stop` | the base-only half is the `BO` test |
| `test_a_merged_lane_that_finds_the_stop_fired_never_builds_its_base:4281` | reshaped | `LS::test_a_merged_lane_that_finds_the_stop_fired_never_builds_its_base`, `BO::test_a_lane_that_finds_the_stop_fired_builds_nothing` | the slot order is the graph's (Finding 33). The base-only half is the `BO` test |
| `test_any_other_error_from_the_base_is_a_lane_escalation_with_no_subtask:4309` | reshaped | `LS::test_any_other_error_from_the_base_is_a_lane_escalation_with_no_subtask` | no subtask row; the stop triggered for the story |
| `test_a_failed_blocker_leaves_the_merged_story_pending_and_builds_no_base:4334` | reshaped | `SU::test_a_failed_blocker_leaves_the_stories_behind_it_pending_and_builds_no_base` | row `a merged story` |
| `test_a_subtask_less_story_on_two_blockers_builds_its_base_and_its_dependent_stacks_on_it:4356` | reshaped | `BO::test_a_built_base_answers_the_storys_tip_and_finishes_done_with_its_base`, `PL::test_a_story_behind_a_subtask_less_two_blocker_story_stacks_on_that_base` | the build and the tip answered; the dependent's geometry is `plan_levels`'; started only after the base is the graph's (Finding 34) |
| `test_a_subtask_less_storys_failed_base_escalates_the_run_and_its_dependent_stays_pending:4393` | reshaped | `BO::test_a_failed_base_escalates_at_base_and_triggers_the_stop` | the escalation (`level` None, subtask None, `base`) and the stop; the run's payload and the dependent left `pending` are the graph's and the engine's (Finding 34) |
| `test_a_closed_subtask_less_story_builds_no_base:4437` | reshaped | `BA::test_builds_a_base_alone`, `LS::test_a_story_with_nothing_left_answers_its_tip_and_does_nothing` | rows `a done one`, `a Done one, any case`, `a merged one`; and the `LS` row `a closed subtask-less story on a merged root` |
| `test_a_merged_storys_dependent_stays_pending_when_a_blocker_failed:4455` | reshaped | `SU::test_a_failed_blocker_leaves_the_stories_behind_it_pending_and_builds_no_base` | row `a merged story`: `E` |
| `test_a_subtask_less_merged_storys_dependent_stays_pending_when_a_blocker_failed:4480` | reshaped | `SU::test_a_failed_blocker_leaves_the_stories_behind_it_pending_and_builds_no_base` | row `a subtask-less merged story`; the story is opened in the plan, since the preflight refuses an open one |
| `test_a_done_merged_storys_dependent_waits_for_its_blockers:4506` | reshaped | `SU::test_a_done_merged_storys_dependent_waits_for_its_blockers` |  |
| `test_a_resumable_milestone_run_is_the_recorded_run:4600` | reshaped | `MR::test_a_resumable_milestone_run_is_the_recorded_run`, `RU::test_a_resumable_milestone_run_is_the_run_given` |  |
| `test_a_finished_milestone_run_is_refused_with_the_relaunch_remedy:4611` | reshaped | `RU::test_resumable_run` | row `a finished run is refused with the relaunch remedy`; `unlit run --milestone` |
| `test_a_task_run_and_an_unknown_run_are_not_milestone_resumes:4623` | reshaped | `RU::test_resumable_run`, `MR::test_a_run_the_records_do_not_hold_is_an_unknown_run` |  |
| `test_a_milestone_run_of_another_repo_is_an_unknown_run:4633` | reshaped | `MR::test_a_run_the_records_do_not_hold_is_an_unknown_run` | the project scoping is the adapter's: Finding 7 |
| `test_resume_refuses_run_canceled_in_either_spelling:4651` | reshaped | `RU::test_resumable_run` | rows `a canceled run…`, `a cancelled run…`, `a canceled task run…` |
| `test_a_resumed_run_names_its_milestone_by_the_short_id_in_its_run_id:4684` | moved | `FR::test_a_resumed_run_names_its_milestone_by_the_short_id_in_its_run_id` |  |
| `test_two_milestones_whose_short_ids_collide_each_resume_by_their_recorded_id:4703` | moved | `FR::test_two_milestones_whose_short_ids_collide_each_resume_by_their_recorded_id` |  |
| `test_a_recorded_milestone_id_no_root_carries_is_refused_without_the_short_id_fallback:4727` | moved | `FR::test_a_recorded_milestone_id_no_root_carries_is_refused_without_the_short_id_fallback` |  |
| `test_the_open_cards_are_the_remaining_subtasks_and_every_open_merged_roots_resolver:4754` | reshaped | `OC::test_the_open_cards_are_the_remaining_subtasks_and_every_open_merged_roots_resolver` | `OpenCard`s with a workflow name |
| `test_each_open_card_resumes_from_its_newest_row_or_the_turn_it_failed_in:4766` | reshaped | `MR::test_each_open_card_resumes_from_its_newest_row_or_the_turn_it_failed_in` | digests given by name: Finding 8 |
| `test_a_subtask_saved_under_another_task_refuses_naming_the_card_and_both_digests:4795` | reshaped | `MR::test_a_subtask_saved_under_another_task_digest_refuses_naming_the_card_and_both_digests`, `CD::test_a_checkpoint_under_another_digest_is_refused_naming_seq_card_run_and_both_digests` |  |
| `test_a_resolver_is_judged_against_integrate_not_task:4816` | reshaped | `MR::test_a_resolver_is_judged_against_the_integrate_digest_not_the_task_digest` |  |
| `test_an_escalation_with_no_turn_row_left_starts_the_card_fresh:4833` | moved | `MR::test_an_escalation_with_no_turn_row_left_starts_the_card_fresh` |  |
| `test_reopening_marks_orphans_harness_error_and_open_rows_started:4860` | reshaped | `MR::test_reopening_marks_orphans_harness_error_and_open_rows_started` | the reloaded run's subtask statuses and the store's `attempts` row; the order of the writes is no longer read |
| `test_a_resume_reuses_the_recorded_settings_and_hands_each_open_checkpoint_on:4982` | moved | `MN::test_a_resume_reuses_the_recorded_settings_and_hands_each_open_checkpoint_on` |  |
| `test_a_resume_hands_a_subtask_less_storys_resolver_checkpoint_to_its_base:5031` | reshaped | `BO::test_the_plans_resolver_checkpoint_of_the_story_resumes_its_base` | the checkpoint comes from `plan.checkpoints`; the resume that fills them is card 03.5.8.3 |
| `test_a_stale_resolver_checkpoint_refuses_the_whole_resume_and_writes_nothing:5061` | reshaped | `ME::test_a_stale_checkpoint_refuses_the_resume_before_the_hold` | row `integrate-resolver`; nothing written is no new event in the store, the run's lease held by another all the while |
| `test_a_merged_base_from_the_interrupted_run_is_reused_and_not_merged_again:5101` | reshaped | `MN::test_a_resume_reuses_the_interrupted_runs_merged_base` | the merged base ends on the same commit after both runs; the resume drives only `c1`, on it |
| `test_a_card_finished_by_hand_since_the_interrupt_is_neither_checked_nor_driven:5134` | reshaped | `MN::test_a_card_finished_by_hand_since_the_interrupt_is_neither_checked_nor_driven` | the card is set `done` with `unlit update`; its checkpoint, saved under another digest, refuses the resume until then |
| `test_a_resume_after_an_integrate_escalation_retries_integrate:5154` | moved | `MN::test_a_resume_after_an_integrate_escalation_retries_integrate` | the first run's walk marked the cards `done`; the resume only integrates |
| `test_an_escalated_resume_still_says_it_resumed:5177` | reshaped | `MN::test_every_resumed_report_says_resumed` | row `escalated` |
| `test_a_fresh_run_without_a_prefix_is_refused_before_anything:5190` | reshaped | `MN::test_a_fresh_run_with_bad_arguments_is_refused_before_anything` | row `no-prefix` |
| `test_a_run_with_no_control_integrates_as_before:5256` | reshaped | `MN::test_a_clean_milestone_run_drives_in_order_integrates_and_reports` | a run with no control request is the clean run |
| `test_the_lease_is_released_and_its_window_closed_when_run_milestone_returns:5272` | reshaped | `ME::test_a_clean_milestone_run_drives_closes_the_window_integrates_then_records_done_and_releases_last` | the lease row takes control requests while the lanes drive and none from the first merge on; no lease row is left after the run-end comment |
| `test_a_crash_after_a_pause_propagates_releases_the_lease_and_records_neither:5299` | moved | `MN::test_a_lane_crash_after_a_pause_propagates_releases_and_records_neither` |  |
| `test_a_refused_resume_never_takes_a_lease:5324` | reshaped | `ME::test_a_stale_checkpoint_refuses_the_resume_before_the_hold` | no lease is no new event in the store; the run's lease is another's, and the refusal is still the checkpoint's |
| `test_resuming_a_run_recorded_before_milestone_id_stamps_it:5345` | moved | `MN::test_resuming_a_run_recorded_before_milestone_id_stamps_it` |  |
| `test_a_request_left_under_an_earlier_lease_never_reaches_the_resumed_run:5368` | reshaped | `tests/modules/runstore/adapters/test_live_control.py::test_a_request_under_an_old_lease_token_is_never_applied` | the token filter is `LiveControl`'s (Finding 41) |
| `test_an_integrate_that_raises_still_releases_the_lease:5386` | reshaped | `ME::test_an_integrate_that_raises_propagates_with_no_final_row_or_comment_and_releases` | rows `factory`, `integrate` |
| `test_a_paused_milestone_parks_records_stopped_and_skips_integrate:5399` | reshaped | `MN::test_a_pause_or_cancel_ends_the_run_before_integrate` | row `pause` |
| `test_a_pause_applied_after_the_last_lane_already_finished_still_skips_integrate:5436` | reshaped | `MN::test_a_pause_or_cancel_ends_the_run_before_integrate` | row `pause-after-last-lane` |
| `test_a_lane_waiting_for_a_slot_ends_stopped_on_a_pause:5473` | reshaped | `SU::test_a_lane_waiting_for_a_slot_when_the_stop_fires_ends_stopped` | row `a pause` |
| `test_a_cancelled_milestone_records_cancelled_and_skips_integrate:5512` | reshaped | `MN::test_a_pause_or_cancel_ends_the_run_before_integrate` | row `cancel` |
| `test_milestone_cancel_journals_canceled:5559` | reshaped | `MN::test_a_pause_or_cancel_ends_the_run_before_integrate` | row `cancel`: the run rows are exactly `started`, `canceled` |
| `test_cancel_after_pause_wins_and_records_cancelled:5577` | reshaped | `MN::test_a_pause_or_cancel_ends_the_run_before_integrate` | row `cancel-after-pause` |
| `test_an_escalation_under_pause_stays_escalated_and_carries_control_pause:5603` | reshaped | `MN::test_a_pause_or_cancel_ends_the_run_before_integrate` | row `escalation-under-pause` |
| `test_a_cancel_with_an_escalated_lane_records_cancelled_and_lists_escalations:5648` | reshaped | `MN::test_a_pause_or_cancel_ends_the_run_before_integrate`, `MN::test_a_cancel_with_an_escalated_lane_lists_its_escalation` | row `cancel-with-an-escalated-lane` |
| `test_a_resumed_paused_run_reports_resumed_and_bases_through_report:5698` | reshaped | `MN::test_every_resumed_report_says_resumed` | row `paused`, with `bases` last |
| `test_a_pause_lets_the_running_phase_finish_and_parks_before_the_next:5724` | left | — | the replay: a real agent parking on a pause (`signals_*`, `live_*`); the lane's half is `LS::test_a_stopped_drive_parks_the_lane_without_triggering_the_stop` (Finding 37) |
| `test_a_milestone_run_is_refused_while_a_live_run_claims_one_of_its_cards:5912` | reshaped | `PF::test_a_live_claim_refuses_before_git_naming_its_holder` | rows `a live claim on the milestone card`, `a live claim on a remaining subtask`: a live lease in the real store stands for the planted one; "nothing made" is no `git` in git's own trace, and the store's events, the cards and the refs the same before and after |
| `test_a_milestone_run_is_refused_while_a_live_run_claims_its_integration_branch:5947` | reshaped | `PF::test_a_live_claim_refuses_before_git_naming_its_holder` | row `a live claim on the integration branch` |
| `test_a_dead_claim_does_not_refuse_a_milestone_run:5979` | moved | `tests/modules/runstore/adapters/test_db_leases.py::test_a_dead_claim_is_taken_over_within_its_project_only`, `ME::test_a_resume_reports_resumed_and_took_over_on_every_shape` | the take-over is `runstore`'s lease; its report is `RunRecords.took_over`, whose adapter is Finding 43's |
| `test_a_milestone_run_holds_its_claims_while_driving:6002` | reshaped | `ME::test_a_clean_milestone_run_drives_closes_the_window_integrates_then_records_done_and_releases_last`, `PF::test_a_fresh_run_refreshes_git_once_after_every_refusal_then_builds_its_record` | the lease row is there from the first drive to the run-end comment, around the lanes and Integrate; the keys it takes are `ME::test_recorded_holds_the_lease_then_records_the_run_started_and_the_plan_pending`'s |
| `test_a_milestone_run_releases_its_claims_on_every_exit:6032` | reshaped | `ME::test_the_hold_is_released_on_every_exit` | the claims are released with the lease (`RunRecords.hold`'s contract) |
| `test_a_milestone_resume_is_refused_before_the_store_opens_while_a_live_run_claims_its_card:6071` | reshaped | `PF::test_a_resume_is_refused_by_another_live_runs_claim` | "before the store opens" is the store's events and its run, the same before and after |
| `test_refresh_git_and_first_write_run_inside_the_lease_on_resume:6103` | reshaped | `ME::test_a_resume_reads_checkpoints_then_holds_then_refreshes_then_records_and_reopens` | each `git` call starts with the lease held and no row written yet; then the order of the store's events |
| `test_a_milestone_resume_excludes_its_own_claims_and_reports_took_over:6151` | reshaped | `ME::test_a_resume_reports_resumed_and_took_over_on_every_shape`, `PF::test_a_resume_is_not_refused_by_its_own_claims` | the dead lease's take-over is the adapter's (Findings 19, 43) |
| `test_a_still_live_milestone_run_refuses_its_resume_before_touching_git:6185` | reshaped | `ME::test_a_resume_of_a_live_run_is_refused_before_git` | the run starts no `git`, and the store takes one `claim_conflict` event |
| `test_a_clean_run_leaves_one_done_comment_on_each_subtask_and_none_on_a_story:6245` | reshaped | `LS::test_a_clean_lane_posts_one_done_comment_per_subtask_and_none_on_its_story`, `ME::test_a_clean_run_leaves_a_done_comment_per_subtask_and_a_run_end_comment` | Finding 32 |
| `test_a_clean_run_leaves_one_done_run_end_comment_on_the_milestone:6274` | reshaped | `MN::test_a_clean_milestone_run_drives_in_order_integrates_and_reports` | one run-end comment on the milestone |
| `test_an_integrate_escalation_leaves_an_integrate_failed_run_end_comment:6296` | reshaped | `MN::test_an_integrate_escalation_is_recorded_reported_and_commented`, `ME::test_an_integrate_escalation_records_escalated_and_reports_its_payload` | the `integrate failed at` line is `ME`'s |
| `test_a_lane_escalation_leaves_an_escalated_run_end_comment_naming_the_parked:6323` | moved | `MN::test_a_lane_escalation_comments_its_subtask_and_the_run_end_names_the_parked` |  |
| `test_an_escalation_comments_only_the_escalated_subtask_and_the_milestone:6367` | reshaped | `LS::test_an_escalated_drive_posts_one_escalation_comment_on_that_subtask_only`, `ME::test_an_escalated_lane_comments_only_its_subtask_and_the_milestone` | row `posted`; Finding 32 |
| `test_a_second_life_escalating_at_the_same_phase_adds_a_second_escalation_comment:6407` | reshaped | `LS::test_a_second_lease_escalating_at_the_same_phase_posts_a_second_comment` | one run held twice, so under two tokens: one comment per token, none more for a second escalation under the first |
| `test_a_resume_after_the_fix_keeps_the_escalation_and_adds_done_resumed_at_review:6431` | reshaped | `LS::test_a_done_drive_resumed_at_a_phase_names_it_and_one_that_declined_its_checkpoint_does_not` | row `resumed-at-review`; a run killed at its review and resumed |
| `test_a_lane_whose_walk_declined_its_checkpoint_posts_done_without_resumed_at:6462` | reshaped | `LS::test_a_done_drive_resumed_at_a_phase_names_it_and_one_that_declined_its_checkpoint_does_not` | row `declined` |
| `test_a_failed_merged_base_comments_on_its_story:6486` | reshaped | `LS::test_a_failed_merged_base_posts_a_base_failed_comment_on_its_story` | Finding 32 |
| `test_a_subtask_less_storys_failed_base_comments_on_that_story:6510` | reshaped | `BO::test_a_failed_base_posts_a_base_failed_comment_on_the_story` | Finding 32 |
| `test_a_base_whose_resolver_was_stopped_gets_no_base_failed_comment:6535` | reshaped | `LS::test_a_base_whose_resolver_a_stop_parked_posts_no_comment`, `BO::test_a_stopped_resolver_posts_no_comment` | nothing queued, nothing posted |
| `test_a_board_that_is_down_changes_only_warnings_and_a_relaunch_posts_the_rows:6581` | moved | `MN::test_a_board_that_is_down_changes_only_warnings_and_a_relaunch_posts_the_rows` |  |
| `test_a_start_flush_that_fails_reports_its_warnings_and_the_run_goes_on:6619` | reshaped | `ME::test_a_start_flush_the_board_refuses_is_a_warning_and_the_run_goes_on` | the start flush is the engine's |
| `test_an_escalation_comment_the_board_refuses_is_a_warning_on_the_run:6643` | reshaped | `LS::test_a_comment_the_board_refuses_is_a_warning_on_the_outcome`, `ME::test_an_escalated_lane_comments_only_its_subtask_and_the_milestone` | row `escalation`; on the run's report, row `refused` |
| `test_a_failed_base_comment_the_board_refuses_is_a_warning_on_the_run:6662` | reshaped | `LS::test_a_comment_the_board_refuses_is_a_warning_on_the_outcome` | row `base-failed`; the outcome's warnings reach the report in wave order (`ME::test_the_warnings_are_one_list_start_flush_lanes_then_comments`) |
| `test_a_subtask_less_storys_refused_base_comment_is_a_warning_on_the_run:6682` | reshaped | `BO::test_a_refused_base_failed_comment_is_a_warning_on_the_outcome` | the outcome's warnings reach the report as `t:6662`'s |
| `test_a_cancel_comments_each_parked_subtask_and_the_milestone:6709` | reshaped | `MN::test_a_cancel_comments_each_parked_subtask_and_the_milestone` | rows `parked`, `waiting-for-a-slot` |
| `test_a_cancel_with_an_escalated_lane_comments_only_the_parked_subtask_as_cancelled:6758` | reshaped | `MN::test_a_cancel_comments_each_parked_subtask_and_the_milestone` | row `beside-an-escalated-lane` |
| `test_a_cancel_on_a_lane_waiting_for_a_slot_comments_its_subtask_without_a_phase:6796` | reshaped | `MN::test_a_cancel_comments_each_parked_subtask_and_the_milestone` | row `waiting-for-a-slot` |
| `test_a_cancel_while_a_base_builds_comments_no_story_and_still_ends_the_run:6831` | reshaped | `LS::test_a_base_whose_resolver_a_stop_parked_posts_no_comment`, `BO::test_a_stopped_resolver_posts_no_comment`, `MN::test_a_cancel_comments_each_parked_subtask_and_the_milestone` | a cancel reaching a base parks its resolver with no story comment; the run then ends as any cancel does (row `parked`) |
| `test_a_cancel_whose_comments_the_board_refuses_is_still_cancelled_with_warnings:6862` | moved | `MN::test_a_cancel_whose_comments_the_board_refuses_is_still_canceled_with_warnings` |  |
| `test_a_pause_leaves_exactly_one_paused_run_end_on_the_milestone:6890` | reshaped | `MN::test_a_pause_or_cancel_ends_the_run_before_integrate` | row `pause`: exactly one run-end comment |
| `test_a_paused_then_resumed_run_leaves_a_paused_then_a_done_run_end:6920` | reshaped | `MN::test_a_paused_then_resumed_run_leaves_a_paused_then_a_done_run_end` | each run-end is keyed by the token of its own lease |
| `test_board_prefixes_maps_each_milestone_to_its_callers_prefix_in_order:6980` | reshaped | `BX::test_each_milestone_maps_to_its_callers_prefix_in_order` | `board_prefixes(milestones, prefix_of, roots=...)` is `prefix_cards`, the derivation, then `board_prefixes` (Finding 27) |
| `test_board_prefixes_refuses_a_blank_prefix:6989` | reshaped | `BX::test_a_blank_prefix_is_refused` | `board_prefixes(milestones, prefix_of, roots=...)` is `prefix_cards`, the derivation, then `board_prefixes` (Finding 27) |
| `test_board_prefixes_refuses_two_milestones_on_one_prefix:6994` | reshaped | `BX::test_two_milestones_on_one_prefix_are_refused` | `board_prefixes(milestones, prefix_of, roots=...)` is `prefix_cards`, the derivation, then `board_prefixes` (Finding 27) |
| `test_board_prefixes_keys_a_done_blocker_root_after_the_given_milestones:7015` | reshaped | `BX::test_a_done_blocker_root_is_keyed_after_the_given_milestones` | `board_prefixes(milestones, prefix_of, roots=...)` is `prefix_cards`, the derivation, then `board_prefixes` (Finding 27) |
| `test_board_prefixes_keys_a_blocker_root_of_any_non_open_status:7034` | reshaped | `BX::test_a_blocker_root_of_any_non_open_status_is_keyed` | `board_prefixes(milestones, prefix_of, roots=...)` is `prefix_cards`, the derivation, then `board_prefixes` (Finding 27) |
| `test_board_prefixes_never_derives_a_root_nobody_blocks_on:7045` | reshaped | `BX::test_a_root_nobody_blocks_on_is_never_derived` | `board_prefixes(milestones, prefix_of, roots=...)` is `prefix_cards`, the derivation, then `board_prefixes` (Finding 27) |
| `test_board_prefixes_keys_only_direct_blockers_of_the_given_milestones:7066` | reshaped | `BX::test_only_direct_blockers_are_keyed` | `board_prefixes(milestones, prefix_of, roots=...)` is `prefix_cards`, the derivation, then `board_prefixes` (Finding 27) |
| `test_board_prefixes_ignores_a_blocker_id_that_is_not_a_root:7077` | reshaped | `BX::test_a_blocker_id_that_is_not_a_root_is_ignored` | `board_prefixes(milestones, prefix_of, roots=...)` is `prefix_cards`, the derivation, then `board_prefixes` (Finding 27) |
| `test_board_prefixes_keys_a_blocker_named_twice_once:7087` | reshaped | `BX::test_a_blocker_named_twice_is_keyed_once` | `board_prefixes(milestones, prefix_of, roots=...)` is `prefix_cards`, the derivation, then `board_prefixes` (Finding 27) |
| `test_board_prefixes_refuses_a_blank_prefix_for_a_blocker_root:7107` | reshaped | `BX::test_a_blank_prefix_for_a_blocker_root_is_refused` | `board_prefixes(milestones, prefix_of, roots=...)` is `prefix_cards`, the derivation, then `board_prefixes` (Finding 27) |
| `test_board_prefixes_refuses_a_blocker_root_sharing_an_open_milestones_prefix:7118` | reshaped | `BX::test_a_blocker_root_sharing_an_open_milestones_prefix_is_refused` | `board_prefixes(milestones, prefix_of, roots=...)` is `prefix_cards`, the derivation, then `board_prefixes` (Finding 27) |
| `test_board_prefixes_with_roots_but_no_non_open_blocker_is_todays_result:7138` | reshaped | `BX::test_roots_without_a_non_open_blocker_change_nothing` | `board_prefixes(milestones, prefix_of, roots=...)` is `prefix_cards`, the derivation, then `board_prefixes` (Finding 27) |
| `test_a_blocker_keeps_its_prefix_once_done_and_milestone_bases_stacks_on_it:7153` | reshaped | `MB::test_a_blocker_keeps_its_prefix_once_done_and_its_dependent_stacks_on_it` | `cli.board_prefix_of(None)` is a prefix function that reads only the title and the id (Finding 25); the two rules are taken in their two steps (Finding 27) |
| `test_board_claims_unions_each_milestones_claims_first_occurrence_first:7170` | moved | `BC::test_each_milestones_claims_are_unioned_first_occurrence_first` |  |
| `test_board_claims_takes_each_milestones_keys_from_milestone_claims:7186` | moved | `BC::test_one_milestones_keys_are_its_milestone_claims` |  |
| `test_milestone_status_reads_a_run_milestone_payload:7206` | reshaped | `MS::test_a_milestone_payload_reads_as_its_board_status` | the paused payload's resume text is `unlit resume r` |
| `test_milestone_status_reads_either_cancel_key:7223` | moved | `MS::test_either_cancel_key_reads_as_canceled` |  |
| `test_milestone_status_never_returns_the_legacy_spelling:7227` | moved | `MS::test_the_legacy_spelling_is_never_returned` |  |
| `test_milestone_bases_puts_unblocked_open_milestones_on_the_base_branch_in_input_order:7252` | reshaped | `MB::test_unblocked_open_milestones_stack_on_the_base_in_input_order` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_of_no_open_milestones_is_empty:7263` | reshaped | `MB::test_no_open_milestones_give_no_bases` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_ignores_a_landed_blocker_without_checking_its_branch:7278` | reshaped | `MB::test_a_landed_blocker_is_ignored_without_a_lookup` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_stacks_on_one_open_blocker_without_checking_its_branch:7293` | reshaped | `MB::test_one_open_blocker_is_stacked_on_without_a_lookup` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_stacks_on_a_done_blocker_whose_integrate_branch_exists:7304` | reshaped | `MB::test_a_done_blocker_whose_integrate_branch_exists_is_stacked_on` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_treats_a_done_blocker_without_its_branch_as_landed:7316` | reshaped | `MB::test_a_done_blocker_without_its_branch_counts_as_landed` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_refuses_a_milestone_with_two_open_blockers:7328` | reshaped | `MB::test_two_open_blockers_are_refused` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_refuses_an_open_blocker_plus_a_done_blocker_with_its_branch:7345` | reshaped | `MB::test_an_open_blocker_and_a_done_one_with_its_branch_are_refused` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_stacks_on_the_one_open_blocker_when_the_others_are_satisfied:7364` | reshaped | `MB::test_the_one_open_blocker_is_stacked_on_when_the_others_are_satisfied` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_stacks_a_chain_of_open_milestones:7380` | reshaped | `MB::test_an_open_chain_stacks_each_on_the_one_before` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_stacks_a_chain_whose_head_is_done_with_its_branch:7396` | reshaped | `MB::test_a_chain_whose_head_is_done_with_its_branch_stacks_on_it` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_ignores_a_blocker_that_is_not_a_milestone:7408` | reshaped | `MB::test_a_blocker_that_is_not_a_milestone_is_ignored` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_counts_a_duplicated_blocker_once:7419` | reshaped | `MB::test_a_duplicated_blocker_counts_once` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_reads_blocker_statuses_in_any_case:7429` | reshaped | `MB::test_blocker_statuses_are_read_in_any_case` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_gives_non_open_milestones_no_key:7447` | reshaped | `MB::test_non_open_milestones_get_no_key` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_refuses_a_needed_blocker_with_no_prefix:7471` | reshaped | `MB::test_a_needed_blocker_with_no_prefix_is_a_value_error` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_refuses_a_blank_prefix_for_a_needed_blocker:7486` | reshaped | `MB::test_a_blank_prefix_for_a_needed_blocker_is_a_value_error` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_needs_no_prefix_for_a_landed_blocker:7498` | reshaped | `MB::test_a_landed_blocker_needs_no_prefix` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_treats_a_todo_blocker_with_nothing_open_like_done:7513` | reshaped | `MB::test_a_todo_blocker_with_nothing_open_counts_as_done` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_a_repeated_milestone_checks_its_blocker_branch_once:7525` | reshaped | `MB::test_a_repeated_milestone_looks_its_blocker_up_once` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_does_not_depend_on_input_order_for_classification:7539` | reshaped | `MB::test_classification_does_not_depend_on_input_order` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_refuses_the_first_offending_milestone_naming_blockers_in_blocked_by_order:7555` | reshaped | `MB::test_the_first_offending_milestone_is_refused_naming_its_blockers_in_blocked_by_order` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_leaves_its_inputs_alone:7573` | reshaped | `MB::test_the_inputs_are_left_alone` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_run_board_refuses_bad_arguments_before_it_reads_the_board:7669` | reshaped | `BF::test_bad_arguments_are_refused_before_the_board_is_read` | rows `a zero max_concurrent`, `no base branch`, `an empty base branch`; the board unread is a board never made, whose read would be `BoardError`; nothing dispatched is the board run's (Finding 26) |
| `test_run_board_refuses_a_blank_or_shared_branch_prefix_before_any_claim_check:7687` | reshaped | `BF::test_each_board_problem_is_refused_before_the_claim_check` | rows `an empty prefix`, `a blank prefix`, `no prefix`, `a shared prefix`; `board_seams.claims == []` → a holder on every card and the earlier refusal still raised; nothing dispatched is Finding 26 |
| `test_run_board_lets_a_milestone_cycle_propagate_before_any_claim_check:7699` | reshaped | `BF::test_each_board_problem_is_refused_before_the_claim_check` | row `a cycle`; `board_seams.claims == []` → a holder on every card and the cycle still raised; nothing dispatched is Finding 26 |
| `test_run_board_on_a_board_with_nothing_open_is_ok_and_runs_nothing:7712` | moved | `BR::test_a_board_with_nothing_open_is_ok_and_runs_nothing` |  |
| `test_run_board_checks_every_open_milestones_claims_once_in_level_order:7722` | reshaped | `BF::test_the_claim_keys_are_asked_in_level_order` | `cli.refuse_claimed` recording its keys → a live lease in the real store on both milestone cards, the level-order one named; the dispatch is Finding 26 |
| `test_run_board_starts_no_milestone_when_the_upfront_claim_check_refuses:7745` | reshaped | `BF::test_a_live_claim_is_refused_with_one_clock_read` | `cli.refuse_claimed` raising → a live lease in the real store; no milestone started is Finding 26 |
| `test_run_board_runs_every_milestone_on_one_shared_semaphore:7761` | reshaped | `BR::test_every_milestone_runs_on_one_shared_semaphore` | a recording `MilestoneRun` notes each call's `slots` |
| `test_run_board_forwards_every_run_shaping_argument_to_each_milestone:7788` | reshaped | `BR::test_every_run_argument_reaches_each_milestone` | a recording `MilestoneRun` |
| `test_run_board_isolates_a_milestone_that_raises_and_blocks_only_its_dependents:7817` | reshaped | `BR::test_a_milestone_that_raises_is_escalated_and_blocks_only_its_dependents` | the fake board's `failing` fails the milestone's own `tree` read |
| `test_run_board_blocks_the_dependent_of_a_milestone_that_did_not_finish_done:7850` | moved | `BR::test_a_milestone_that_does_not_finish_done_blocks_its_dependent` |  |
| `test_run_board_async_runs_a_two_blocker_milestone_only_after_both_finish_done:7889` | reshaped | `BR::test_a_two_blocker_milestone` | row `both-done`; the preflight refuses two open blockers, so `engine` gets a hand-built `BoardPreflight`, as `am` called `_run_board_async` |
| `test_run_board_async_blocks_a_two_blocker_milestone_on_only_its_unclean_blocker:7901` | reshaped | `BR::test_a_two_blocker_milestone` | row `one-unclean` |
| `test_run_board_treats_an_already_done_blocker_as_satisfied:7918` | moved | `BR::test_an_already_done_blocker_is_satisfied` |  |
| `test_run_board_payload_has_one_run_per_milestone_and_no_board_level_run:7931` | moved | `BR::test_the_payload_has_one_entry_per_milestone_in_level_order_and_no_board_run` |  |
| `test_run_board_ends_on_a_base_exception_instead_of_hanging:7970` | reshaped | `BR::test_a_base_exception_from_one_milestone_ends_the_board_and_propagates` | no time budget: the other milestone waits on an event never set and the port cancels it |
| `test_run_board_stacks_a_blocked_milestone_on_its_open_blockers_integrate_branch:7993` | reshaped | `BF::test_an_open_blockers_branch_is_stacked_on_without_a_lookup` | each milestone's `base_branch` is read from `bases`; what is dispatched with it is Finding 26 |
| `test_run_board_stacks_a_three_milestone_chain_each_on_the_one_before:8012` | reshaped | `BF::test_a_chain_listed_backwards_stacks_each_on_the_one_before` | the order is `milestones`' level order; the dispatch order is Finding 26 |
| `test_run_board_refuses_a_two_open_blocker_milestone_before_any_claim_check:8029` | reshaped | `BF::test_each_board_problem_is_refused_before_the_claim_check` | row `two open blockers`; a holder on every card and the refusal still raised; nothing dispatched is Finding 26 |
| `test_run_board_stacks_on_an_unlanded_done_blockers_integrate_branch_only_when_it_exists:8048` | reshaped | `BF::test_an_unlanded_done_blockers_branch_is_used_only_when_present` | `runs.resolve_repo_dir(root)` → the absolute `REPO` (Finding 24); the lookup is `refs/heads/<branch>`; the dispatch is Finding 26 |
| `test_run_board_never_asks_git_about_a_landed_blocker:8070` | reshaped | `BF::test_a_landed_blocker_is_never_looked_up` | `board_seams.branches` → the branch made in the repository, and git's own trace names no lookup; the dispatch is Finding 26 |
| `test_run_board_refuses_an_open_and_an_unlanded_blocker_with_its_branch:8083` | reshaped | `BF::test_each_board_problem_is_refused_before_the_claim_check` | row `an open and an unlanded blocker with its branch`; nothing dispatched is Finding 26 |
| `test_run_board_refuses_a_cycle_before_two_blockers:8101` | reshaped | `BF::test_a_cycle_is_refused_before_two_blockers` | `board_seams.claims == []` → a holder on every card; nothing dispatched is Finding 26 |
| `test_run_board_refuses_a_shared_prefix_before_two_blockers:8116` | reshaped | `BF::test_a_shared_prefix_is_refused_before_two_blockers` | `board_seams.claims == []` → a holder on every card; nothing dispatched is Finding 26 |
| `test_run_board_refuses_two_blockers_before_the_claims_check:8130` | reshaped | `BF::test_two_blockers_are_refused_before_the_claim_check` | `cli.refuse_claimed` raising → a holder on every card; nothing dispatched is Finding 26 |
| `test_run_board_checks_a_non_open_blocker_roots_prefix_before_any_claim_check:8147` | reshaped | `BF::test_each_board_problem_is_refused_before_the_claim_check` | row `an empty prefix for a done blocker root`; nothing dispatched is Finding 26 |
| `test_preflight_board_returns_the_state_the_engine_runs_on:8186` | reshaped | `BF::test_the_preflight_returns_the_state_the_engine_runs_on` | `runs.resolve_repo_dir(root)` → the absolute `REPO` (Finding 24); `board_seams.claims` → no holder and the preflight answered |
| `test_preflight_board_refuses_bad_arguments_before_it_reads_the_board:8217` | reshaped | `BF::test_bad_arguments_are_refused_before_the_board_is_read` | rows `a zero max_concurrent`, `no base branch`, `an empty base branch`; `board.roots` failing the test → a board never made, whose read would be `BoardError` |
| `test_preflight_board_refuses_each_board_problem_before_the_claim_check:8262` | reshaped | `BF::test_each_board_problem_is_refused_before_the_claim_check` | rows `a cycle`, `a shared prefix`, `two open blockers`; `board_seams.claims == []` → a holder on every card and the earlier refusal still raised |
| `test_preflight_board_lets_a_claim_conflict_propagate_with_nothing_started:8274` | reshaped | `BF::test_a_live_claim_is_refused_with_one_clock_read` | `cli.refuse_claimed` raising → a live lease in the real store; nothing started is nothing written, no refresh and one clock read beside the store's own |
| `test_preflight_board_lets_a_git_failure_from_the_branch_check_propagate:8291` | reshaped | `BF::test_a_lookup_failure_propagates_unchanged` | `GitError(exit_code=128)` → a repository whose `.git` is gone, the `WorkflowStepError` text the lookup itself gives |
| `test_preflight_board_on_a_board_with_nothing_open_skips_the_claim_check:8318` | reshaped | `BF::test_a_board_with_nothing_open_skips_the_claim_check` | the skip is a holder on every card and no `ClaimedError` |
| `test_preflight_board_never_starts_an_event_loop:8332` | reshaped | `BF::test_a_preflight_writes_nothing_and_starts_nothing` | no event loop to patch: nothing written, no refresh, the clock read by the store's claim check alone, only the lookup in git's own trace |
| `test_run_board_engine_runs_a_preflight_without_reading_the_board_again:8347` | reshaped | `BR::test_engine_reads_nothing_from_the_board_again` | the fake board's `calls` are unchanged by `engine` |
| `test_run_board_engine_gives_the_same_payload_run_board_gives:8377` | moved | `BR::test_engine_gives_the_payload_run_gives` |  |
| `test_run_board_engine_uses_the_preflights_lane_bound_and_forwards_run_arguments:8398` | reshaped | `BR::test_every_run_argument_reaches_each_milestone`, `BR::test_every_milestone_runs_on_one_shared_semaphore` | the bound is the preflight's |
| `test_run_board_engine_on_an_empty_preflight_starts_no_event_loop:8437` | moved | `BR::test_an_empty_preflight_answers_inside_a_running_loop_without_starting_one` |  |
| `test_local_branch_exists_answers_only_for_local_branches:8478` | reshaped | `BF::test_an_unlanded_done_blockers_branch_is_used_only_when_present`, `tests/modules/workflow/application/test_check_ref.py::test_check_ref` | the lookup asked is `refs/heads/<branch>`; row `a ref git answers exit 1 for does not exist`; a real git's tag and remote-tracking refs are `tests/git/modules/workflow/adapters/test_git_cli.py::test_the_local_branch_lookup_answers_for_local_branches_only` (Finding 23) |
| `test_local_branch_exists_propagates_a_git_error_that_is_not_an_answer:8489` | reshaped | `BF::test_a_lookup_failure_propagates_unchanged`, `tests/modules/workflow/application/test_check_ref.py::test_check_ref` | row `a broken repository is a git failure never read as absent`; a real git's exit 128 is the same test's row `outside a repository is a failure and no answer` (Finding 23) |
| `test_preflight_milestone_refuses_a_blocker_cycle_before_refreshing_git:8528` | reshaped | `PF::test_a_refusal_leaves_nothing_behind` | row `a sibling cycle`: through the board a sibling cycle is `CensusOrderError` from the census, as `am`'s docstring says; `DependencyCycleError` of `plan_levels` is `PL`'s |
| `test_preflight_milestone_refuses_an_ambiguous_needle_before_refreshing_git:8551` | moved | `PF::test_a_refusal_leaves_nothing_behind` | row `an ambiguous needle` |
| `test_preflight_milestone_refuses_a_claimed_key_before_refreshing_git:8565` | reshaped | `PF::test_a_live_claim_refuses_before_git_naming_its_holder` | row `a live claim on the milestone card` |
| `test_a_fresh_milestone_preflight_refreshes_git_once_after_every_refusal:8589` | reshaped | `PF::test_a_fresh_run_refreshes_git_once_after_every_refusal_then_builds_its_record` | no `drive` (Finding 14) |
| `test_preflight_milestone_records_the_suite_and_the_opt_out:8624` | moved | `PF::test_a_fresh_run_records_the_suite_and_the_opt_out` |  |
| `test_preflight_story_selects_a_story_by_exact_id_under_its_milestone:8715` | reshaped | `SY::test_a_story_selected_by_its_exact_id_is_planned_as_a_one_story_milestone_run` | no `drive` (Finding 21) |
| `test_preflight_story_records_the_suite_and_the_opt_out:8747` | moved | `SY::test_a_story_run_records_the_suite_and_the_opt_out` |  |
| `test_every_fresh_milestone_story_and_board_entry_hands_the_suite_to_its_preflight:8771` | reshaped | `MN::test_every_run_input_reaches_the_recorded_run`, `YR::test_commands_given_as_a_list_reach_the_lanes_as_a_tuple_and_the_run_row_as_a_list`, `BR::test_every_run_argument_reaches_each_milestone` | one test per entry; row `suite` |
| `test_preflight_milestone_records_the_launcher_and_its_warning:8823` | moved | `PF::test_a_fresh_run_records_the_launcher_and_its_warning` |  |
| `test_a_resumed_milestone_preflight_applies_a_passed_launcher_and_keeps_the_record_otherwise:8846` | moved | `PF::test_a_resume_applies_a_passed_launcher_and_keeps_the_record_otherwise` |  |
| `test_preflight_story_records_the_launcher_and_its_warning:8873` | moved | `SY::test_a_story_run_records_the_launcher_and_its_warning` |  |
| `test_every_fresh_entry_hands_the_launcher_and_its_warning_to_its_preflight:8895` | reshaped | `MN::test_every_run_input_reaches_the_recorded_run`, `YR::test_the_supervisor_is_built_once_from_the_recorded_started_run_row`, `BR::test_every_run_argument_reaches_each_milestone` | one test per entry; row `launcher` |
| `test_a_resumed_run_milestone_hands_the_launcher_to_its_preflight:8941` | moved | `MN::test_a_resume_hands_its_launcher_and_warning_to_the_preflight` |  |
| `test_preflight_story_selects_a_story_by_title_piece_with_the_default_driver:8967` | reshaped | `SY::test_a_story_selected_by_its_title_is_the_same_story` | row `a piece of the title`; no default driver (Finding 21) |
| `test_preflight_story_refuses_a_needle_that_is_not_one_story_before_refreshing_git:8991` | reshaped | `SY::test_a_needle_that_is_not_one_story_is_refused_leaving_nothing_behind` | rows `an ambiguous needle`, `a milestone id`, `a subtask id`; "before refreshing git" is no `git` in git's own trace |
| `test_preflight_story_refuses_a_blocker_cycle_elsewhere_in_the_milestone_before_refreshing_git:9007` | reshaped | `SY::test_a_blocker_cycle_elsewhere_in_the_milestone_is_refused_leaving_nothing_behind` | through the board a sibling cycle is `CensusOrderError` from the census, as for `PF` |
| `test_preflight_story_restricts_the_plan_levels_and_tips_to_the_selected_story:9034` | moved | `SY::test_the_plan_levels_and_tips_are_cut_to_the_selected_story` |  |
| `test_preflight_story_roots_a_story_with_no_blockers_on_the_base_branch:9053` | moved | `SY::test_a_story_with_no_blockers_roots_its_first_subtask_on_the_base_branch` | the root read with `story_root` and the `bases` of `levels` |
| `test_preflight_story_returns_nothing_to_run_for_a_finished_story:9072` | moved | `SY::test_a_finished_story_has_nothing_to_run_and_claims_only_its_cards` | rows `done/done`, `merged/merged`, `todo/done` |
| `test_preflight_story_returns_an_empty_plan_for_an_out_of_play_story:9093` | moved | `SY::test_an_out_of_play_story_plans_nothing_and_still_records_its_story` |  |
| `test_preflight_story_claims_are_story_claims_and_never_the_integration_branch:9113` | moved | `SY::test_the_keys_are_the_story_claims_and_never_the_integration_branch` |  |
| `test_preflight_story_is_refused_while_a_live_run_claims_one_of_its_keys:9136` | reshaped | `SY::test_a_live_claim_on_one_of_its_keys_refuses_before_git_naming_its_holder` | `_plant_lease` is a live lease in the real store; `_claim_rows` unchanged is the store's events, the same before and after; liveness is the adapter's (Finding 15) |
| `test_a_story_preflight_refreshes_git_once_after_every_refusal:9169` | reshaped | `SY::test_a_story_run_refreshes_git_once_after_every_refusal_then_builds_its_record`, `SY::test_a_live_claim_on_one_of_its_keys_refuses_before_git_naming_its_holder` | the spied `refuse_claimed` and `refresh_git` are git's own trace and `clock.reads` |
| `test_preflight_story_roots_on_a_done_blockers_tip_when_its_branch_exists:9193` | reshaped | `SY::test_a_done_blockers_local_tip_roots_the_story_and_only_the_direct_blocker_is_asked` | `_branches` monkeypatching is a branch made in the repository; the lookups are read from git's own trace |
| `test_preflight_story_roots_on_a_merged_base_for_two_done_blockers_with_tips:9224` | reshaped | `SY::test_two_done_blockers_with_local_tips_root_the_story_on_its_merged_base` | `_branches` is two branches made in the repository |
| `test_preflight_story_drops_a_done_blocker_whose_tip_branch_is_absent:9245` | reshaped | `SY::test_a_done_blocker_whose_tip_is_absent_is_dropped` | `_branches` is a repository without the branch |
| `test_preflight_story_drops_a_merged_blocker_without_a_branch_lookup:9263` | reshaped | `SY::test_a_merged_blocker_is_dropped_without_a_lookup` | no lookup is none in git's own trace |
| `test_preflight_story_counts_only_kept_blockers_toward_a_merged_base:9280` | reshaped | `SY::test_only_kept_blockers_count_toward_a_merged_base` | `_branches` is one branch made in the repository and one not |
| `test_preflight_story_ignores_an_out_of_play_blocker:9300` | reshaped | `SY::test_an_out_of_play_blocker_is_ignored_without_a_lookup` | rows `canceled`, `archived` |
| `test_preflight_story_refuses_a_story_with_an_open_blocker_before_anything_is_written:9316` | reshaped | `SY::test_an_open_blocker_refuses_before_any_lookup_or_claim_leaving_nothing_behind` | rows `todo`, `started`; `_run_dirs() == []` is the store's events, the same before and after; no claim read is a holder on every key still giving `StoryBlockedError` |
| `test_preflight_story_refuses_a_blocker_brd_reports_as_blocked:9343` | reshaped | `SY::test_a_blocker_the_board_derives_as_blocked_is_open_and_only_the_direct_one_is_named` | `unlit`'s own board derives the status |
| `test_preflight_story_names_every_open_blocker_and_looks_up_no_branch:9363` | reshaped | `SY::test_every_open_blocker_is_named_in_census_order_and_a_done_one_beside_them_is_not_asked` | git's own trace names no lookup |
| `test_preflight_story_ignores_a_blocker_outside_the_milestone:9388` | reshaped | `SY::test_a_blocker_outside_the_milestone_is_ignored_without_a_lookup` | no lookup is none in git's own trace |
| `test_preflight_story_with_nothing_to_run_is_not_refused_for_an_open_blocker:9409` | reshaped | `SY::test_a_story_with_nothing_to_run_is_not_refused_for_an_open_blocker` | rows `done/done`, `todo/done` |
| `test_preflight_story_counts_a_blocker_listed_twice_once:9432` | reshaped | `SB::test_a_blocker_named_twice_gives_its_tip_once` | `unlit`'s board keeps one edge per pair, so the stories are given to `blocker_tips` |
| `test_preflight_story_reads_blocker_statuses_case_insensitively:9450` | reshaped | `SB::test_only_a_done_blocker_with_subtasks_gives_a_tip` | row `a done blocker in any case gives its last subtask's branch`; `unlit`'s board stores a status in lower case only, so the stories are given to `blocker_tips` |
| `test_preflight_story_drops_a_done_blocker_with_no_subtasks_without_a_lookup:9473` | reshaped | `SY::test_a_done_blocker_with_no_subtasks_is_dropped_without_a_lookup` | no lookup is none in git's own trace |
| `test_preflight_story_propagates_a_git_error_from_the_done_rule_lookup:9490` | reshaped | `SY::test_a_failed_tip_lookup_propagates_leaving_nothing_behind` | `_local_branch_exists` raising `GitError` is a repository whose `.git` is gone, the `WorkflowStepError` text the lookup itself gives |
| `test_preflight_story_judges_only_direct_blockers:9516` | reshaped | `SY::test_only_direct_blockers_are_judged` | `_branches` is a branch made in the repository |
| `test_inside_recorded_milestone_run_the_plan_is_recorded_and_leased_but_nothing_driven:9571` | reshaped | `ME::test_recorded_holds_the_lease_then_records_the_run_started_and_the_plan_pending` | proved for a story preflight; a milestone preflight takes the same path through `recorded` |
| `test_leaving_recorded_milestone_run_on_an_error_releases_claims_and_lease_before_closing:9599` | reshaped | `ME::test_an_exception_inside_recorded_propagates_and_releases_the_hold` | rows `runtime-error`, `keyboard-interrupt`; closing is the hold's release |
| `test_a_resumed_milestone_preflight_leaves_refresh_git_to_the_recorded_stage:9618` | reshaped | `PF::test_a_resume_refreshes_no_git_and_takes_its_base_prefix_and_bound_from_the_record`, `ME::test_a_resume_reads_checkpoints_then_holds_then_refreshes_then_records_and_reopens` | the preflight runs no git; the recorded stage refreshes under the lease (Finding 10) |
| `test_a_resumed_milestone_keeps_its_recorded_stacked_base:9648` | moved | `PF::test_a_resume_keeps_its_recorded_stacked_base_and_ignores_the_passed_inputs` |  |
| `test_a_resumed_milestone_preflight_writes_the_passed_suite_into_the_record:9668` | moved | `PF::test_a_resume_writes_the_passed_suite_into_the_record` |  |
| `test_a_resume_checkpoint_under_another_digest_is_refused_before_the_lease:9690` | reshaped | `ME::test_a_stale_checkpoint_refuses_the_resume_before_the_hold` | row `task` |
| `test_the_milestone_engine_drives_a_recorded_run_under_its_lease:9717` | reshaped | `ME::test_a_clean_milestone_run_drives_closes_the_window_integrates_then_records_done_and_releases_last` | the window and the lease on the lease row of the store |
| `test_a_crashing_milestone_engine_still_releases_its_lease_before_closing:9765` | reshaped | `ME::test_the_lanes_raising_leaves_no_final_row_and_no_comment`, `ME::test_the_hold_is_released_on_every_exit` | row `lanes-raise`; proved for a story preflight too |
| `test_run_milestone_hands_the_engine_the_lease_of_the_recorded_stage:9784` | reshaped | `MN::test_the_engine_runs_under_the_recorded_stages_token` | the poster's token is the one the store's lease row holds while each subtask walks; its control window is open then and closed by Integrate |
| `test_an_ambiguous_milestone_is_refused_the_same_with_or_without_detach:9875` | reshaped | `RN::test_a_refusal_is_the_same_with_or_without_detach`, `DX::test_a_refused_detached_milestone_run_forks_nothing` | `RN` row `an unknown milestone`, `DX` row `unknown`: the same variant and text with `detach`, nothing opened or detached |
| `test_a_blocker_cycle_is_refused_the_same_with_or_without_detach:9897` | reshaped | `RN::test_a_refusal_is_the_same_with_or_without_detach`, `DX::test_a_refused_detached_milestone_run_forks_nothing` | `RN` row `stories that block each other`, `DX` row `sibling-cycle` |
| `test_a_detached_milestone_run_records_and_leases_the_plan_and_drives_nothing_here:9923` | reshaped | `DX::test_a_detached_milestone_run_records_and_leases_the_plan_and_drives_nothing_here` | the lease's pid is `set_holder`'s journal entry; the log's mode is `harness`'s (`test_detach.md`), the real lease row the replay's (Finding 48) |
| `test_the_detached_milestone_child_drives_the_recorded_plan_and_reports_it:9963` | reshaped | `DX::test_the_detached_milestone_child_drives_the_recorded_plan_and_reports_it` | the child's body is run in the test; a real fork is the replay's (Finding 48) |
| `test_detach_board_refuses_in_the_foreground_and_forks_nothing:10090` | reshaped | `DB::test_a_board_preflight_refusal_detaches_nothing` | rows `cycle`, `two-open-blockers`, `claim-conflict`, `max-concurrent-0` |
| `test_detach_board_hands_the_board_to_a_child_and_reports_where_its_files_go:10112` | reshaped | `DB::test_the_board_is_handed_to_a_child_that_has_not_run` | the stem is `BS`'s; the files' folder and mode are `harness`'s (`test_detach.md`) |
| `test_the_detached_board_child_writes_the_envelope_a_foreground_board_run_prints:10144` | reshaped | `DB::test_the_board_child_writes_the_envelope_a_foreground_board_run_answers` | the report's text is `TX`'s; the file on disk is `harness`'s |
| `test_the_detached_board_child_forwards_the_run_arguments:10169` | reshaped | `DB::test_the_board_child_forwards_every_run_argument_to_each_milestone` | the bound too |
| `test_the_detached_board_child_reports_an_escalated_milestone_inside_an_ok_envelope:10210` | reshaped | `DB::test_the_board_child_reports_an_escalated_milestone_inside_an_ok_envelope` | rows `milestone-raises`, `late-claim` |
| `test_the_detached_board_child_reports_a_handled_engine_error_as_an_error_envelope:10232` | left | | the board engine catches every `Exception` of a milestone, so only its graph runner can raise a `REPORTED_ERRORS` error, and no edge makes it raise (Finding 50) |
| `test_the_detached_board_child_writes_no_report_for_an_unhandled_engine_error:10254` | reshaped | `DB::test_an_unreported_board_engine_error_writes_no_report` | the traceback in the log is the replay's (Finding 48) |
| `test_detach_board_on_a_board_with_nothing_open_still_hands_off:10273` | reshaped | `DB::test_a_board_with_nothing_open_still_hands_off` | |
| `test_detach_board_refuses_a_log_that_already_exists_and_forks_nothing:10292` | reshaped | `DB::test_an_existing_board_log_is_refused_and_nothing_is_detached` | the exclusive create is `harness`'s |
| `test_run_story_propagates_a_preflight_refusal_with_nothing_written:10327` | reshaped | `YR::test_a_preflight_refusal_propagates_with_nothing_held_or_driven` | no run row in the store, no lease, no comment and no agent launch is nothing held, recorded, built or driven |
| `test_run_story_drives_only_the_selected_storys_subtasks_in_order:10349` | reshaped | `YR::test_only_the_selected_storys_subtasks_are_driven_in_order_each_on_the_one_before` | the stored run holds only the selected story's rows, and every agent launch ran in its subtasks' worktrees, the first's before the second's |
| `test_a_story_run_never_calls_integrate:10367` | reshaped | `YR::test_a_clean_story_run_reports_and_records_a_milestone_run_without_integrate`, `ME::test_a_story_run_never_builds_integrate` | no `integrated` key; the integrations factory never called; no integration branch is row `10379`'s |
| `test_a_story_run_with_the_real_integrate_leaves_no_integration_branch:10379` | reshaped | `YR::test_a_clean_story_run_reports_and_records_a_milestone_run_without_integrate` | after a clean story run real `git` lists no `<prefix>-integrate` branch in the repository |
| `test_a_story_runs_report_and_record_are_a_milestone_runs_without_integrate:10401` | reshaped | `YR::test_a_clean_story_run_reports_and_records_a_milestone_run_without_integrate` | the lease released is `live_lease` answering `None` after the run, read from the store |
| `test_a_finished_story_runs_nothing_and_is_recorded_done:10427` | reshaped | `YR::test_a_story_with_nothing_to_run_drives_nothing_and_is_recorded_done` | row `finished` |
| `test_an_out_of_play_story_runs_nothing_and_is_recorded_done:10445` | reshaped | `YR::test_a_story_with_nothing_to_run_drives_nothing_and_is_recorded_done` | row `out-of-play` |
| `test_a_story_run_on_a_done_blocker_names_only_its_own_story_in_levels_and_tips:10464` | reshaped | `YR::test_behind_a_done_blocker_the_report_names_only_its_own_story_and_roots_on_the_blockers_tip` | the blocker's tip is a local branch made with real `git` |
| `test_a_cancelled_story_run_records_cancelled_skips_integrate_and_is_not_resumable:10490` | reshaped | `YR::test_a_cancel_during_the_first_subtask_records_canceled_and_comments_the_parked_subtask`, `RU::test_resumable_run` | the cancel is a real `unlit cancel` request sent once the recorded stage holds the lease and before the engine runs, applied on the live control's first tick, so the first subtask parks before `worktree`; not resumable is `RU`'s row `a canceled run is refused` |
| `test_a_resumed_story_run_cuts_its_plan_to_the_recorded_story:10561` | reshaped | `PF::test_a_resumed_story_run_cuts_its_plan_to_the_recorded_story` | `_branches` is a branch made in the repository; the one lookup is read from git's own trace |
| `test_a_resumed_story_preflight_writes_the_passed_suite_and_keeps_its_story:10596` | reshaped | `PF::test_a_resumed_story_run_writes_the_passed_suite_and_keeps_its_story` | the story has no blocker, so no branch stands for `_branches` |
| `test_a_resumed_story_run_roots_on_the_base_when_its_blockers_tip_is_gone:10619` | reshaped | `PF::test_a_resumed_story_run_roots_on_the_base_when_its_blockers_tip_is_gone` | `_branches` is a repository without the branch; the one lookup is read from git's own trace |
| `test_a_resumed_milestone_run_without_a_story_keeps_the_whole_milestone_plan:10638` | reshaped | `PF::test_a_resumed_run_without_a_story_keeps_the_whole_milestone_plan` | "the story path is not taken" is that git's own trace names no lookup and `keys` are `milestone_claims` |
| `test_a_resumed_story_run_whose_story_left_the_milestone_is_not_resumable:10660` | moved | `PF::test_a_resumed_story_run_whose_story_left_the_milestone_is_not_resumable` | rows `deleted`, `reparented` |
| `test_a_resumed_story_run_whose_blocker_was_reopened_is_refused_before_git:10682` | moved | `PF::test_a_resumed_story_run_whose_blocker_was_reopened_is_refused_before_git` | "before git" is no `git` in git's own trace |
| `test_am_resume_of_an_escalated_story_run_finishes_only_that_story:10702` | reshaped | `MN::test_resuming_a_story_run_finishes_only_that_story` | row `escalated` |
| `test_a_paused_story_run_parks_and_its_resume_finishes_only_that_story:10728` | reshaped | `MN::test_resuming_a_story_run_finishes_only_that_story` | row `paused` |
| `test_resuming_a_story_run_whose_escalated_subtask_was_finished_by_hand_is_a_no_op:10762` | reshaped | `MN::test_resuming_a_story_run_finishes_only_that_story` | row `finished-by-hand` |
| `test_story_census_is_the_preflight_storys_plan_on_a_done_blockers_tip:10798` | reshaped | `SN::test_a_done_blocker_whose_tip_is_local_is_kept_with_no_edges_and_the_story_stacks_on_it`, `SY::test_the_plan_is_the_story_census_on_a_done_blockers_tip` | the equality with the story preflight's plan is `SY`'s |
| `test_story_census_of_an_out_of_play_story_is_empty_as_the_preflights_plan:10824` | reshaped | `SN::test_an_out_of_play_story_gives_no_stories_and_asks_no_git`, `SY::test_the_plan_of_an_out_of_play_story_is_its_story_census` | the equality with the story preflight's plan is `SY`'s |
| `test_the_detached_story_child_drives_only_the_story_and_reports_no_integrate:10842` | reshaped | `DX::test_the_detached_story_child_drives_only_the_story_and_reports_no_integrate` | the child's body is run in the test; a real fork is the replay's (Finding 48) |
| `test_detach_story_refuses_an_open_blocker_before_any_fork_or_write:10901` | reshaped | `DX::test_a_refused_detached_story_run_forks_nothing` | row `blocked` |
| `test_a_detached_story_run_records_and_leases_the_plan_and_drives_nothing_here:10943` | reshaped | `DX::test_a_detached_story_run_records_the_plan_and_drives_nothing_here` | the launcher `bwrap` is settled by `Settle` (`tests/modules/runs/application/test_settle.py::test_settle` rows `isolation-named`, `isolation-auto-falls-back`) |
| `test_a_refused_detached_story_run_forks_nothing:10995` | reshaped | `DX::test_a_refused_detached_story_run_forks_nothing`, `RN::test_a_refusal_is_the_same_with_or_without_detach` | `DX` rows `blocked`, `unknown`; `RN` rows `a story behind an open blocker`, `an unknown story` |
| `test_a_board_run_hands_the_launcher_and_its_warning_to_every_milestone:11017` | reshaped | `BR::test_every_run_argument_reaches_each_milestone`, `DB::test_the_board_child_forwards_every_run_argument_to_each_milestone` | the board half is `BR`'s, the `detach_board` half `DB`'s |
| `test_preflight_milestone_records_the_harness_timeouts:11043` | moved | `PF::test_a_fresh_run_records_its_harness_timeouts_and_ignores_an_override` |  |
| `test_preflight_story_records_the_harness_timeouts:11064` | moved | `SY::test_a_story_run_records_its_harness_timeouts` |  |
| `test_milestone_and_story_entry_points_forward_harness_timeouts_to_their_preflight:11104` | reshaped | `MN::test_every_run_input_reaches_the_recorded_run`, `YR::test_the_supervisor_is_built_once_from_the_recorded_started_run_row` | both rows `harness-timeouts` |
| `test_run_board_forwards_harness_timeouts_to_each_milestone:11126` | reshaped | `BR::test_every_run_argument_reaches_each_milestone` |  |
| `test_run_board_without_harness_timeouts_forwards_none:11139` | moved | `BR::test_a_board_run_without_harness_timeouts_hands_none_to_each_milestone` |  |
| `test_the_detached_board_child_forwards_harness_timeouts_to_each_milestone:11149` | reshaped | `DB::test_the_board_child_forwards_every_run_argument_to_each_milestone` |  |
| `test_a_resumed_milestone_preflight_keeps_or_replaces_the_harness_timeouts:11208` | reshaped | `PF::test_a_resume_keeps_or_replaces_the_recorded_harness_timeouts`, `PF::test_a_resume_with_a_harness_override_replaces_both_timeouts_and_leaves_the_loaded_run_unchanged` | rows `milestone-kept`, `milestone-replaced` |
| `test_a_resumed_story_preflight_keeps_or_replaces_the_harness_timeouts:11233` | reshaped | `PF::test_a_resume_keeps_or_replaces_the_recorded_harness_timeouts` | rows `story-kept`, `story-replaced`: a story run is resumed by the milestone preflight with `story_id` set |
| `test_a_fresh_milestone_preflight_ignores_harness_override:11251` | moved | `PF::test_a_fresh_run_records_its_harness_timeouts_and_ignores_an_override` |  |
| `test_run_milestone_forwards_harness_override_to_preflight:11269` | reshaped | `tests/modules/runs/application/services/test_resume_service.py::test_a_harness_override_replaces_both_recorded_timeouts` | row `milestone` |
| `test_the_milestone_engine_hands_on_no_factory_when_no_timeout_is_recorded:11319` | reshaped | `ME::test_the_supervisor_factory_gets_the_run_row_and_a_poster_bound_to_the_run_and_token` | the run row carries the recorded timeouts; binding them is `WorkflowSubtaskWalker`'s, in `unlit/bootstrap/`, which no tier holds a unit test of, and is milestone 5's replay (story S9), as `test_cli.md`'s `KR` rows say |
| `test_the_milestone_engine_binds_the_recorded_timeouts_for_lanes_and_integrate:11330` | reshaped | `ME::test_the_supervisor_factory_gets_the_run_row_and_a_poster_bound_to_the_run_and_token` | the run row carries the recorded timeouts; binding them is `WorkflowSubtaskWalker`'s, in `unlit/bootstrap/`, which no tier holds a unit test of, and is milestone 5's replay (story S9), as `test_cli.md`'s `KR` rows say |
| `test_the_milestone_engine_hands_an_injected_factory_on_unchanged:11349` | left | — | no injectable runner factory; none, by design (as `test_cli.md`'s `test_run_card_engine_hands_an_injected_factory_on_unchanged:18159`) |

## Added

| `unlit` test | what it adds |
|---|---|
| `LN::test_a_lane_error_message_names_the_story_and_the_subtask` | the messages of `LaneEscalated` and `LaneStopped` |
| `SP::test_planned_is_every_pending_story_by_id_in_wave_order` | `planned` is keyed by story id in wave order |
| `SP::test_a_supervisor_plan_has_no_checkpoints_and_is_not_resuming_by_default` | the defaults, a new mapping per plan |
| `LR::test_stopped_row_lists_the_story_the_subtask_and_the_phase_it_parked_before` | the stopped row's keys and order; `kind` is not read |
| `LR::test_escalation_row_lists_level_story_subtask_failed_phase_and_detail` | the escalation row's keys and order; `kind` is not read |
| `CP::test_a_pause_never_lists_escalations` | a pause with an escalated lane has no `escalations` |
| `EP::test_completed_lists_only_the_stopped_lanes_work` | a `done` lane's work is not in `completed` |
| `EP::test_an_unnamed_primary_is_never_the_escalation_tied_to_no_story` | the fix (Finding 4) |
| `EP::test_a_foreign_escalation_alone_is_the_primary` | the payload half of `t:908` |
| `EP::test_a_primary_story_that_did_not_escalate_falls_back_to_the_first_escalation` | a `primary_story` that is stopped, not escalated |
| `SV::test_checkpoints_given_mark_the_plan_resuming_even_when_empty` | `resuming` and the copy of `checkpoints` |
| `CO::test_a_finished_outcome_without_a_node_output_is_not_done` | a finished outcome counts only with a node output |
| `CO::test_the_primary_mark_does_not_change_the_raised_outcome` | the primary is a copy |
| `CO::test_a_story_escalated_twice_keeps_its_first_outcome` | the first escalation per story counts |
| `CO::test_a_story_stopped_twice_keeps_its_first_outcome` | the first stop per story counts |
| `CO::test_a_base_only_lanes_finished_outcome_counts_without_a_node_output` | a base-only lane needs no node output |
| `DR::test_reopened_statuses_are_stopped_escalated_and_started` | the statuses a resume records `started` again |
| `DR::test_a_checkpoint_and_an_open_card_are_equal_by_value` | `RunCheckpoint` and `OpenCard` compare by value |
| `DE::test_an_unknown_run_names_the_run_the_repository_and_unlit_runs` | the message names `` `unlit runs` `` (Finding 13); `run_id` and `root` kept |
| `DE::test_a_busy_repository_is_a_workflow_step_error_keeping_its_repo` | `RepositoryBusyError` is a `WorkflowStepError` and keeps its repo |
| `DE::test_a_step_failure_carries_its_message_and_is_a_runtime_error` | `WorkflowStepError` and `CardStatusError` keep their message |
| `RU::test_resumable_run` | row `a finished task run is refused as a task run`: the workflow refusal wins over `done` |
| `OC::test_a_closed_merged_story_has_no_resolver_and_a_single_blocker_story_none` | a closed merged story and a one-blocker story list no resolver |
| `OC::test_an_open_merged_story_with_no_subtasks_still_lists_its_resolver` | a subtask-less open story on a merged root still has its resolver |
| `CD::test_a_checkpoint_under_the_current_digest_passes` | a matching digest is not refused |
| `SA::test_a_stale_story_whose_subtasks_are_all_out_of_play_has_no_anchor` | only canceled and archived subtasks: no anchor |
| `SA::test_an_out_of_play_last_subtask_leaves_the_anchor_on_the_last_done_one` | a canceled last subtask is never the anchor |
| `RP::test_both_writes_are_journalled_in_order_into_a_shared_journal` | the fake's story and subtask writes into a shared journal |
| `RP::test_an_attempt_write_is_journalled_with_its_story_subtask_and_phase` | the fake's attempt write |
| `RP::test_a_run_is_loaded_by_id_and_an_unknown_id_is_none` | the fake's `load_run` |
| `RP::test_the_latest_checkpoint_is_the_highest_seq_and_the_latest_turn_the_highest_turn` | the fake's checkpoint reads, by `seq` and not by order given |
| `WS::test_a_refresh_is_journalled_and_answers_whether_origin_was_fetched` | the fake's `refresh_repository` |
| `WS::test_a_scripted_refresh_failure_is_raised` | a scripted refresh failure is the very exception |
| `WS::test_a_status_write_is_journalled_and_a_scripted_card_failure_is_raised` | the fake's `set_card_status` |
| `MR::test_a_rewound_turn_under_another_digest_is_refused` | the rewound `turn` row is judged against the digest too |
| `MR::test_a_workflow_with_no_digest_is_refused_before_any_read` | a missing digest is refused before any checkpoint is read |
| `PR::test_a_done_subtask_is_not_recorded_but_still_anchors_the_next` | a done subtask gets no row but is the next one's base |
| `PR::test_a_relative_root_records_nothing` | a relative root records nothing |
| `US::test_a_relative_root_asks_nothing` | a relative root asks the workflow nothing |
| `SC::test_set_card_status` | rows `an unknown card is a board failure`, `a relative repo is refused before the board` |
| `SC::test_a_lock_not_taken_propagates` | the board's write lock not taken propagates, nothing written |
| `DE::test_a_claimed_key_names_its_holder_its_heartbeat_age_and_unlit_pause` | the claim refusal's message: `unlit pause`, the age in whole seconds, a key with no `:`; `key` and `run_id` kept |
| `DE::test_a_board_error_keeps_the_boards_message_and_kind` | `BoardError` keeps `message` and `error_type` |
| `tests/modules/runs/domain/test_preflight.py::test_a_preflight_is_frozen_and_equal_by_value` | `MilestonePreflight` is frozen and equal by value |
| `CK::test_the_claim_keys_are_card_and_branch_texts` | the key texts the store's claim rows hold |
| `SB::test_an_open_blocker_refuses_naming_every_open_blocker_in_census_order` | every open status refuses, naming every open blocker in census order |
| `SB::test_a_story_with_nothing_to_run_is_carried_alone_and_never_refused` | a story with nothing to run is carried alone, even with an open blocker |
| `SB::test_only_a_done_blocker_with_subtasks_gives_a_tip` | `merged`, `canceled`, `archived` and subtask-less blockers give no tip; `Done` in any case does |
| `SB::test_a_blocker_outside_the_stories_is_ignored` | a blocker id outside the milestone is ignored |
| `SB::test_a_blocker_named_twice_gives_its_tip_once` | a blocker named twice is looked up once |
| `SB::test_restricted_stories_keeps_a_done_blocker_only_when_its_tip_is_local` | only a local tip keeps its blocker; the inputs are unchanged |
| `SB::test_kept_blockers_follow_census_order_not_the_blocked_by_order` | kept blockers in census order |
| `RB::test_roots_and_tree_answer_runs_card_nodes_with_their_children` | the fake's reads answer `runs`' nested `CardNode`s |
| `RB::test_a_missing_card_is_runs_board_error` | the board's error re-raised as `runs`' with its kind |
| `RB::test_a_down_or_failing_board_reaches_nothing` | a scripted failure is raised before the board is called |
| `RP::test_live_claim_answers_the_first_held_key_in_the_order_asked` | the fake's `live_claim`, in the order asked |
| `RP::test_live_claim_skips_the_excluded_runs_holders_and_is_none_with_no_claims` | the fake's `live_claim` skips the excluded run |
| `WS::test_a_ref_lookup_is_journalled_and_answers_its_script` | the fake's `ref_exists` |
| `WS::test_a_scripted_ref_failure_is_raised_after_its_lookup_is_journalled` | a scripted ref failure is raised |
| `WS::test_an_unscripted_ref_lookup_is_a_bug_of_the_test` | an unscripted ref is a `LookupError` |
| `SN::test_a_done_blocker_whose_tip_is_gone_is_dropped_and_the_story_has_no_blocker` | a gone tip drops its blocker |
| `SN::test_an_open_blocker_refuses_before_any_ref_lookup` | an open blocker refuses before any git |
| `SN::test_a_cycle_elsewhere_in_the_milestone_refuses_before_any_git` | a cycle the story is not part of refuses, before any git |
| `SN::test_a_ref_lookup_failure_propagates` | a git failure of the lookup is never read as absent |
| `SN::test_story_plan_names_only_its_story_in_tips_and_claims_no_integration_branch` | `story_plan`'s tips and keys |
| `SN::test_story_plan_of_an_out_of_play_story_claims_its_milestone_and_story_cards_only` | an out-of-play story plans nothing and claims two cards |
| `PF::test_a_refusal_leaves_nothing_behind` | rows `an unknown milestone`, `the board down`, `a resume of an unknown run`, `a resume of a finished run`, `a resume whose milestone left the board` |
| `PF::test_a_fresh_run_missing_an_input_or_with_a_relative_root_is_refused_before_anything` | the fix (Finding 20), and a relative root (Finding 18) |
| `PF::test_a_failed_refresh_propagates_with_no_clock_read_and_no_record` | a failed refresh leaves no clock read and no record |
| `PF::test_a_fresh_run_records_its_harness_timeouts_and_ignores_an_override` | a fresh run records its timeouts and never reads an override |
| `PF::test_a_resume_with_a_harness_override_replaces_both_timeouts_and_leaves_the_loaded_run_unchanged` | a resume's override replaces both timeouts; `resumed` is the loaded run |
| `PF::test_a_resume_stamps_the_milestone_on_a_run_recorded_without_one` | a run recorded with no `milestone_id` gets its milestone stamped |
| `PF::test_a_resume_is_not_refused_by_its_own_claims` | a resume's own claims never refuse it |
| `PF::test_a_live_claim_on_a_done_subtask_does_not_refuse_a_fresh_run` | a claim on a done subtask is not one of the run's keys |
| `PF::test_a_fresh_run_of_an_empty_milestone_plans_nothing_and_claims_the_milestone_and_its_integration_branch` | a milestone with no story still claims its card and integration branch |
| `PF::test_a_resumed_story_run_whose_story_was_canceled_plans_nothing_and_claims_only_its_cards` | a resumed story run whose story was canceled plans nothing |
| `SY::test_a_failed_refresh_propagates_with_no_clock_read_and_no_record` | a failed refresh of a story run leaves no clock read and no record |
| `SY::test_a_board_that_is_down_is_refused_leaving_nothing_behind` | a board failure refuses a story run before anything |
| `SY::test_a_relative_root_is_refused_before_the_board_is_asked` | a relative root is refused before the board is asked (Finding 22) |
| `SY::test_a_needle_that_is_not_one_story_is_refused_leaving_nothing_behind` | row `no story at all` |
| `SY::test_a_story_selected_by_its_title_is_the_same_story` | rows `a piece in another case with spaces around it`, `the whole title in another case` |
| `SY::test_a_live_claim_on_a_sibling_storys_cards_does_not_refuse_the_story` | a sibling story's claims and the integration branch's are not the story run's keys |
| `DE::test_a_milestone_blockers_refusal_is_a_value_error_carrying_its_message` | `MilestoneBlockersError` is a `ValueError` carrying its message |
| `DP::test_a_board_preflight_is_frozen_and_equal_by_value` | `BoardPreflight` is frozen and equal by value |
| `MB::test_the_refusal_message_is_exact` | both forms of the two-blocker refusal byte for byte, the form a board scenario recorded |
| `BX::test_prefix_cards_lists_the_milestones_then_their_direct_blocker_roots_each_once` | `prefix_cards` alone: direct blocker roots once, an unknown id ignored, the inputs unchanged (Finding 27) |
| `BX::test_the_first_bad_pair_in_order_is_refused` | `board_prefixes` refuses the first bad pair in order (Finding 27) |
| `MB::test_a_branch_two_milestones_need_is_looked_up_once` | a branch two milestones need is one lookup (Finding 27) |
| `BF::test_the_prefix_function_is_asked_only_for_the_open_milestones_and_their_direct_blocker_roots` | the derivation is asked for the open milestones in level order, then their direct blocker roots, never an unrelated root |
| `BF::test_a_failing_prefix_derivation_propagates_before_any_lookup_or_claim` | a blocker root's failing derivation propagates unchanged, before any lookup or claim |
| `BF::test_a_branch_two_milestones_need_is_looked_up_once` | one lookup for a branch two milestones need, through the service (Finding 27) |
| `BF::test_a_board_that_is_down_is_refused_leaving_nothing_behind` | a board failure refuses a board run before anything |
| `BF::test_bad_arguments_are_refused_before_the_board_is_read` | rows `a negative max_concurrent`, `a relative root` (Finding 24), `max_concurrent before the base branch`, `the base branch before the root` |
| `BF::test_a_blocker_that_is_a_story_card_is_ignored` | a `blocked_by` id naming a story card stacks on the base with no lookup |
| `SR::test_the_first_started_subtask_records_the_subtask_then_the_story_started` | the subtask row then the story row, `started`; the answer is the written row; the planned rows stay `pending` |
| `SR::test_a_later_started_subtask_records_only_the_subtask` | no story row after the first subtask; `first=True` twice writes the story `started` twice |
| `SR::test_a_done_subtask_is_recorded_done_from_its_started_row_and_counted_in_order` | each `done` subtask row; `completed` in call order; `tip` written nowhere |
| `SR::test_done_records_the_story_done_and_answers_its_outcome` | the story `done` row and the whole `done` outcome |
| `SR::test_a_stop_before_any_subtask_records_only_the_story` | a stop with no subtask row writes the story alone |
| `SR::test_a_stop_of_a_started_subtask_records_it_stopped_then_the_story` | the started subtask `stopped`, then the story |
| `SR::test_an_escalation_records_the_named_subtask_row_then_the_story` | rows `the started row`, `the planned row of a subtask never started`, `the planned row of a started subtask`, `no subtask row`; a started row changed after `started` tells the two sources apart |
| `SR::test_an_outcome_keeps_what_was_true_when_it_was_built` | an outcome already returned keeps its `completed`, `warnings` and `base` |
| `SR::test_warnings_are_kept_in_arrival_order_across_calls` | warnings in arrival order across calls |
| `SR::test_a_recorder_without_rows_writes_nothing_and_its_outcomes_have_no_level` | `without_rows` writes nothing; every outcome has `level=None` |
| `SR::test_a_recorder_without_rows_refuses_every_subtask_write` | every subtask write of a row-less recorder is a `KeyError`, nothing written |
| `SR::test_a_subtask_it_cannot_find_raises_and_writes_nothing` | a missing subtask is a `KeyError` with nothing written and nothing counted (Finding 28) |
| `BO::test_a_lane_that_finds_the_stop_fired_builds_nothing` | a stop already triggered builds nothing, writes nothing and leaves `primary` the first escalation's |
| `BO::test_any_other_error_escalates_with_its_type_and_message_and_no_phase` | rows `a workflow step failure`, `no tips`: an escalation with no phase, `<type>: <message>`, chained, the stop triggered |
| `BO::test_a_keyboard_interrupt_is_not_swallowed` | a `KeyboardInterrupt` propagates as it is, the stop untouched, `finished` unchanged |
| `LS::test_a_clean_lane_drives_each_subtask_in_order_and_answers_its_tip` | each subtask's row `started`, its agents launched, the suite run in its worktree, then `done`, in order; the second branch stacked on the first; the story `started` once and `done`; `finished` written under the story alone |
| `LS::test_the_warnings_of_every_drive_ride_on_the_outcome_in_order` | every drive's warnings, in arrival order, on the `done` outcome and on a later escalation's |
| `LS::test_an_escalated_drive_triggers_the_stop_and_escalates_at_its_phase` | a review that leaves a blocker: the subtask's and the story's rows `escalated`, the stop triggered for the story, no agent of a later subtask launched |
| `LS::test_a_lane_that_finds_the_stop_fired_drives_nothing` | a stop already fired: only the story `stopped`, no agent launched, `primary` kept; no board read, since the first subtask's card is gone and nothing fails |
| `LS::test_a_resume_hands_on_the_plans_checkpoint_and_never_reads_the_open_one` | on a resume the plan's checkpoint is handed on; a newer open one of the same subtask and an open one of the next are not continued |
| `LS::test_a_merged_story_builds_its_base_from_the_blockers_tips_before_its_first_subtask` | rows `the storys resolver checkpoint`, `only another cards resolver checkpoint`: the resolver continues from the story's own checkpoint only |
| `LS::test_an_escalation_after_the_base_keeps_the_base_on_its_outcome` | an escalation after the base was built carries the base |
| `LS::test_an_open_subtask_less_merged_story_runs_the_base_only_lane` | an open subtask-less story on a merged root runs the base-only lane: its answer and its escalation |
| `LS::test_a_plan_missing_the_storys_entry_raises_key_error_before_anything_is_written` | a story missing from the plan's roots or rows, or a blocker from its tips, is the caller's bug: `KeyError`, nothing written, the stop untouched |
| `SD::test_a_scripted_exception_is_raised` | the fake driver raises a scripted `Exception` or `KeyboardInterrupt` as it is, journalled first |
| `SD::test_a_trigger_fires_the_stop_during_the_drive` | the fake driver's trigger fires the stop for the named story before it answers |
| `RP::test_the_open_checkpoint_is_answered_per_card_and_workflow` | the fake's `latest_open_checkpoint`, by card and workflow, a scripted failure raised |
| `RB::test_each_show_is_journalled_into_a_shared_journal_before_it_is_answered_or_refused` | the fake board's `show` journalled into a shared journal, a refused one too |
| `TS::test_takes_a_slot` | which story's lane takes a slot: a planned story and a base-only story do, a story with nothing left does not |
| `TS::test_a_story_missing_from_the_roots_raises_key_error` | a story with no pending entry and no root is the caller's bug |
| `GG::test_a_node_answering_none_is_not_succeeded` | a node answering `None` still unblocks its dependent but is not in `succeeded` (Finding 5) |
| `GG::test_a_blocker_that_names_no_node_raises_key_error_before_any_work` | a bad graph raises before any work |
| `GG::test_a_killed_run_has_cancelled_every_other_running_node_when_it_raises` | a kill cancels the other running nodes before `run` raises, not only when the loop closes |
| `GR::test_the_graph_forwards_answers_and_joins` | the fake: forwarding, a join, a blocker forwarding nothing, the graph journalled |
| `GR::test_an_error_stops_new_starts_and_gates_dependents` | the fake: an error gates its dependents and stops new starts |
| `GR::test_a_base_exception_ends_the_run_at_once` | the fake: a kill propagates as the very object, the other node cancelled |
| `GR::test_a_killed_run_has_cancelled_every_other_running_node_when_it_raises` | the fake: the other nodes are cancelled before `run` raises |
| `GR::test_an_empty_graph_and_a_bad_blocker` | the fake: an empty graph answers empty; a bad blocker raises `KeyError` with no work, the graph still journalled |
| `GR::test_errors_keep_the_order_they_were_raised_in` | errors in the order raised, not the order of the nodes |
| `SU::test_a_story_with_nothing_left_takes_no_slot` | only lanes that drive subtasks or build a base alone take a slot (Finding 33) |
| `SU::test_a_story_missing_from_the_plans_roots_raises_before_any_lane` | a story missing from the plan's roots: `KeyError` before the graph runs, nothing launched and every row still `pending` |
| `SU::test_a_blocker_that_is_no_story_raises_before_any_lane` | a blocker naming no census story: `KeyError` from the graph before any lane, nothing launched and every row still `pending` |
| `SD::test_a_callable_answer_is_called_with_the_stop_after_the_journal_entry` | the fake driver's callable answer: called with the drive's stop after the journal entry and the trigger, a `KeyboardInterrupt` it raises propagated |
| `DN::test_the_keys_come_in_order_and_each_wave_is_numbered_from_zero` | the clean report's keys and order; each wave numbered by its place, not its planned level |
| `DN::test_no_wave_gives_no_levels` | no wave, `levels` `[]` |
| `DN::test_the_three_lists_are_the_very_objects_given` | `completed`, `tips`, `warnings` kept as the objects given |
| `DN::test_there_is_no_integrated_key` | a clean report has no `integrated` key |
| `DP::test_a_recorded_milestone_run_is_frozen_and_equal_by_value` | `RecordedMilestoneRun` is frozen and equal by value |
| `RP::test_controlled_async_applies_its_controls_in_order_then_awaits_the_work` | the fake's `controlled_async`: controls in order, then the work, journalled `controlled` then `closed` |
| `RP::test_controlled_async_lets_an_exception_of_the_work_through` | the fake's `controlled_async`: an exception of the work through, no `closed` |
| `ME::test_recorded_holds_the_lease_then_records_the_run_started_and_the_plan_pending` | the recorded stage's order and its yielded value |
| `ME::test_recorded_refuses_on_entry_with_nothing_written` | a held lease, a taken claim: refused on entry, nothing written |
| `ME::test_an_exception_inside_recorded_propagates_and_releases_the_hold` | an exception or a `KeyboardInterrupt` in the block: the hold released, the run row `started` |
| `ME::test_a_clean_run_flushes_rerolls_and_drives_before_it_records_and_comments` | the engine's order: start flush, re-roll, supervisor, lanes, final row, run-end comment, release |
| `ME::test_a_story_run_ends` | the outcome precedence, one row per end: report, final status and comments |
| `ME::test_the_cancel_comment_names_the_branch_of_the_recorded_row` | the cancel comment's branch is the recorded row's |
| `ME::test_a_stale_story_is_rerolled_and_its_warning_reported` | a refused re-roll is a warning of a `done` report |
| `ME::test_a_start_flush_the_board_refuses_is_a_warning_and_the_run_goes_on` | a refused start flush is the first warning; the run goes on |
| `ME::test_a_refused_run_end_comment_is_one_more_warning` | a refused run-end comment is one more warning, nothing else changed |
| `ME::test_the_warnings_are_one_list_start_flush_lanes_then_comments` | the report's warnings in order: start flush, lanes, comments |
| `ME::test_the_lanes_raising_leaves_no_final_row_and_no_comment` | the factory's exception or a lane's `BaseException`: propagated, no final row, no comment, the hold released |
| `ME::test_slots_given_are_the_supervisors_slots` | the slots given are the lanes' slots |
| `YR::test_the_supervisor_is_built_once_from_the_recorded_started_run_row` | the stored `started` row's config, the one every lane's supervisor is built from, is the run's given knobs (Findings 14, 21) |
| `YR::test_commands_given_as_a_list_reach_the_lanes_as_a_tuple_and_the_run_row_as_a_list` | `commands` a tuple for the lanes, a list in `RunConfig.verify` |
| `IP::test_merged_and_resolved_are_new_lists_in_the_order_given` | each call answers new lists, merge order kept |
| `RC::test_the_poster_keeps_its_run_and_token_and_construction_touches_nothing` | the poster's run and token; construction touches nothing |
| `RC::test_post_queues_under_the_run_at_the_clocks_now_then_flushes_only_its_card` | queued under the run at the clock's now; only its card flushed |
| `RC::test_a_board_refusal_is_one_warning_and_the_comment_stays_pending` | a board refusal is one warning, the row pending |
| `RC::test_a_leftover_row_of_an_earlier_run_on_the_same_card_is_posted_by_the_same_call` | an earlier run's row on the card goes out with it |
| `LS::test_the_outcome_is_recorded_before_its_comment_is_posted` | the outcome rows are in the store when the comment is queued |
| `LS::test_a_comment_flush_failing_other_than_on_the_board_escalates_the_lane_with_no_phase` | a non-board flush failure is the lane's no-phase escalation, the comment queued |
| `RP::test_took_over_answers_the_displaced_holder_and_journals_nothing` | the fake's `took_over` |
| `DP::test_a_recorded_milestone_run_took_over_nothing_by_default` | `RecordedMilestoneRun.took_over` defaults to `None` |
| `RT::test_a_fresh_run_leaves_the_payload_as_it_is` | a fresh run's report gets neither key |
| `RT::test_a_resume_adds_resumed_and_the_lease_it_took_over_after_the_payloads_keys` | `resumed`, then `took_over` with `heartbeat_at` as `isoformat()` |
| `ME::test_construction_refuses_digests_missing_a_workflow` | `task` and `integrate` digests required (Finding 8) |
| `ME::test_a_milestone_run_with_nothing_left_still_integrates_once` | Integrate runs once with nothing to drive |
| `ME::test_an_integrate_escalation_records_escalated_and_reports_its_payload` | rows `conflict`, `final-verification`: the run `escalated`, the payload, the run-end comment's integrate failure |
| `ME::test_integrate_is_never_reached_by_a_cancel_a_pause_or_an_escalated_lane` | no Integrate after a cancel, a pause or a lane escalation |
| `ME::test_a_failed_refresh_on_resume_propagates_with_nothing_recorded_and_the_hold_released` | a failed resume refresh records nothing, the hold released |
| `ME::test_a_resumed_lane_is_handed_the_validated_checkpoint` | the checkpoint read before the hold reaches the driver |
| `ME::test_the_supervisor_factory_gets_the_run_row_and_a_poster_bound_to_the_run_and_token` | the factory's arguments (Finding 14) |
| `ME::test_a_fresh_run_takes_over_nothing_and_reports_no_resume_even_over_a_displaced_lease` | a fresh run never reads `took_over`: `None` on the recorded run, neither `resumed` nor `took_over` in the report |
| `tests/modules/runs/contract/test_commands.py::test_start_run_defaults_and_field_order` | `StartRun`'s field order and defaults, a new `harness_timeouts` per command |
| `tests/modules/runs/contract/test_commands.py::test_the_bounded_targets_default_to_one_lane_and_the_board_to_no_prefix` | `RunMilestone` and `RunBoard` default to one lane |
| `tests/modules/runs/contract/test_commands.py::test_a_command_compares_by_value` | the run commands compare by value |
| `tests/modules/runs/contract/test_commands.py::test_commands_differ_by_any_field` | a run command differs by any field |
| `tests/modules/runs/contract/test_results.py::test_run_result_variants_compare_by_value` | every `RunResult` variant compares by value |
| `tests/modules/runs/contract/test_results.py::test_run_results_differ_by_any_field` | a `RunResult` variant differs by any field |
| `RN::test_run` | the `Run` use case: one row per `RunResult` variant, through the controller |
| `RN::test_a_base_exception_propagates_from_run` | a `BaseException` leaves the controller unchanged |
| `RN::test_a_board_run_with_a_failed_milestone_is_still_reported` | a board run with `ok` false is `RunReported` |
| `BR::test_a_preflight_refusal_starts_no_milestone` | a board preflight refusal starts no milestone (Finding 26) |
| `BS::test_the_stem_is_the_run_id_time_a_dash_and_the_roots_project_digest` | the board's stem |
| `BS::test_two_roots_or_two_seconds_give_two_stems` | the stem tells repositories and seconds apart |
| `TX::test_an_ok_report_is_one_line_of_sorted_json_with_a_path_as_its_text` | the ok report's rendering |
| `TX::test_an_error_report_names_the_errors_own_class_and_its_text` | rows `a-builtin-error`, `a-runs-error` |
| `RE::test_reported_errors` | the errors a child reports, one row per error the controller maps, and three it does not |
| `AF::test_a_bad_fresh_milestone_run_is_refused` | the fresh milestone run's checks, moved out of `MilestoneRunService.run` |
| `AF::test_good_arguments_pass` | good arguments pass the checks |
| `DT::test_a_detach_value_is_equal_by_value_and_frozen` | `RunFiles` and `Child` |
| `DT::test_detach_values_differ_by_any_field` | `RunFiles` and `Child` differ by any field |
| `DE::test_an_existing_board_log_is_a_value_error_naming_the_log` | `BoardLogExistsError` |
| `DE::test_a_refused_detach_keeps_its_kind_and_message` | `DetachRefusedError` |
| `RP::test_a_handed_off_hold_closes_on_exit_and_releases_nothing` | the fake's `hand_off` |
| `RP::test_an_adopted_lease_is_released_on_every_exit` | the fake's `adopt`, rows `clean`, `exception` |
| `RP::test_a_refused_adopt_raises_and_releases_nothing` | the fake's refused `adopt` |
| `RP::test_set_holder_is_journalled_and_raises_its_refusal` | the fake's `set_holder` |
| `RP::test_release_handed_off_is_journalled` | the fake's `release_handed_off` |
| `KR::test_recorded_holds_then_records_started_and_yields_the_token` | `CardRunService.recorded` |
| `KR::test_engine_inside_recorded_answers_what_run_answers` | `recorded` then `engine` is `run` |
| `HO::test_the_detached_body_is_the_child_of_this_run` | the body handed to `detach` runs `child` for this run |
| `HO::test_a_refused_adopt_runs_no_engine_and_writes_no_report` | a refused adopt |
| `HO::test_a_refused_report_write_propagates_and_still_releases` | a refused report write |
| `DB::test_a_refused_board_detach_raises_and_lets_nothing_go` | a refused board detach |
| `RN::test_an_existing_board_log_is_a_refused_run_naming_its_class` | `BoardLogExistsError` is `RunRefused` through `Run` |
| `RN::test_a_refused_detach_propagates_from_run` | `DetachRefusedError` leaves the controller, the lease released |
| `tests/modules/runs/contract/test_results.py::test_a_detached_run_is_a_run_result` | `RunDetached` is a `RunResult` |
