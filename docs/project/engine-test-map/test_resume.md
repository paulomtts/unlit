# Test map: `am` `tests/runtime/test_resume.py`

Source: `am` at `74cc2a0`, `tests/runtime/test_resume.py`, which tests `src/agent_manager/runtime/engine.py`'s resume
through `run_subtask` over a store and real `pygents` agents. Card `6215a331`.

## Findings

1. `am`'s five-step and loop workflows are not built: every resume row walks the declared `task` workflow, whose own
   steps and agent phases stand in for them. None, by design.
2. A fresh process (registries and the compile cache empty) is not simulated: no test clears a `pygents` registry; a
   newly built controller over the same compiled `task` stands in for it. None, by design.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `run_subtask(..., resume_from=)` | `WalkSubtask.resume_from` (a `SavedCheckpoint`), walked by `WorkflowController.walk_subtask` |
| `store.latest_checkpoint` | `saved()` in `tests/modules/workflow/application/task_walk.py`, the card's latest checkpoint read through the run records of the real run store (`WX`); `Walked.latest()` in `tests/modules/workflow/walk_rig.py` for the files still on the rig, which keeps each checkpoint as the store does, its agent through `json.dumps` and `json.loads`; milestone 5 reads it from `runstore` |
| `store_checkpoints.TurnFloor` | `Adoption` on `CheckpointRecord.floor` (`unlit/modules/workflow/domain/adoption.py`) |
| `dispatch.AgentRunner.adopt` | `AgentRunnerService.adopt` |
| `RunDeps.take_adoption` | `RunDeps.take_adoption` (`unlit/modules/workflow/domain/run_state.py`) |
| `pending_phase` | `NextTurn.of` (`unlit/modules/workflow/domain/checkpoint.py`) |
| `kept_commands` | `SavedCheckpoint.kept_commands` |

## Tests

`T` is `tests/modules/workflow/adapters/test_pygents_engine.py`; `U` is
`tests/modules/workflow/application/test_walk_subtask.py`; `W` is `tests/modules/workflow/application/test_walk_task.py`;
`WR` is `tests/modules/workflow/application/test_walk_resume.py`; `WX` is
`tests/modules/workflow/application/test_walk_exactly_once.py`; `CK` is
`tests/modules/workflow/domain/test_checkpoint.py`. A crash is a `BaseException` raised by the launcher, the board or a
journal write (`Crash` in the rig).

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_a_crash_resumes_at_the_phase_it_died_in:201` | reshaped | `WR::test_a_killed_walk_resumes_at_the_phase_it_died_in` | the planner's launch dies |
| `test_loop_count_survives_a_resume:243` | reshaped | `WR::test_a_loop_count_survives_a_resume` | |
| `test_a_parked_subtask_resumes:288` | reshaped | `WR::test_a_parked_walk_resumes_to_done` | |
| `test_resuming_twice_in_one_process:306` | reshaped | `WR::test_a_walk_killed_twice_resumes_each_time_from_its_own_turn` | |
| `test_a_resume_in_a_fresh_process_uses_the_rebuilt_workflow:337` | reshaped | `WR::test_a_resume_by_a_newly_built_controller_walks_its_own_services` | a newly built controller stands in for a fresh process (Finding 2) |
| `test_resuming_a_done_checkpoint_dispatches_nothing:358` | reshaped | `WR::test_resuming_a_done_checkpoint_launches_nothing` | |
| `test_a_resume_with_the_stop_still_set_parks_again:375` | reshaped | `WR::test_a_parked_walk_resumed_under_a_fired_stop_parks_again`, `T::test_a_parked_agent_resumed_under_a_fired_stop_parks_again_at_the_same_phase` | |
| `test_a_changed_workflow_is_refused:397` | reshaped | `U::test_walk_subtask`, `WR::test_a_refused_resume_leaves_the_card_walkable_and_never_registers` | row `a checkpoint of another digest is refused`: a changed workflow is another digest |
| `test_a_refused_resume_leaves_the_card_runnable:416` | reshaped | `WR::test_a_refused_resume_leaves_the_card_walkable_and_never_registers` | |
| `test_a_stale_registry_entry_does_not_block_a_resume:436` | reshaped | `T::test_a_stale_registration_of_the_saved_name_is_freed` | |
| `test_pending_phase_reads_the_turn_a_crashed_checkpoint_would_run_next:459` | reshaped | `CK::test_next_turn_of_a_state`, `WR::test_a_killed_walk_resumes_at_the_phase_it_died_in` | |
| `test_pending_phase_reads_a_parked_checkpoint:467` | reshaped | `CK::test_next_turn_of_a_state`, `WR::test_a_parked_walk_resumes_to_done` | |
| `test_pending_phase_prefers_the_turn_in_flight_over_the_queue:475` | reshaped | `CK::test_next_turn_of_a_state` | row `the turn in flight, even with a queue` |
| `test_a_done_checkpoint_has_no_pending_phase:493` | reshaped | `CK::test_next_turn_of_a_state` | row `neither is none` |
| `test_kept_commands_reads_the_seeds_commands_in_stored_order:518` | reshaped | `CK::test_kept_commands` | row `a seed with commands gives them` |
| `test_kept_commands_is_none_when_the_seed_does_not_say:559` | reshaped | `CK::test_kept_commands` | row `a seed with no commands gives none` |
| `test_kept_commands_is_empty_for_an_opted_out_seed:564` | reshaped | `CK::test_kept_commands` | row `an opted-out seed gives an empty list` |
| `test_kept_commands_reads_a_real_checkpoints_seed:573` | reshaped | `WR::test_a_crashed_checkpoint_keeps_the_walks_commands` | |
| `test_a_phase_escalation_leaves_an_escalated_row_with_no_pending_phase:586` | reshaped | `W::test_walk_task_escalates` | row `a blocked coder escalates at implement and review never runs` |
| `test_a_subtask_parked_by_the_stop_signal_resumes:619` | reshaped | `WR::test_a_walk_parked_before_it_began_resumes_to_done` | |
| `test_a_stop_signal_parked_subtask_resumed_under_a_triggered_stop_parks_again:634` | reshaped | `WR::test_a_parked_walk_resumed_under_a_fired_stop_parks_again` | |
| `test_a_row_parked_without_a_pause_still_resumes:653` | reshaped | `T::test_a_parked_state_saved_without_a_pause_still_resumes` | |
| `test_a_carried_floor_survives_a_resume:724` | reshaped | `WX::test_a_second_crash_before_the_adopted_phase_finishes_still_adopts` | |
| `test_a_floorless_row_resumes_with_a_fresh_floor:762` | reshaped | `WX::test_a_floorless_record_is_saved_again_with_a_fresh_floor` | |
| `test_a_fresh_walk_reports_no_resume_point:825` | reshaped | `U::test_walk_subtask` | row `a fresh walk returns the engine's summary` |
| `test_an_intact_worktree_resumes_without_touching_git:832` | reshaped | `U::test_walk_subtask` | row `a kept resume continues at its pending phase` |
| `test_a_subtask_with_no_worktree_path_resumes_unchanged:846` | reshaped | `U::test_walk_subtask` | row `a resume with no worktree path is kept` |
| `test_resumed_at_is_reported_when_the_resumed_walk_parks_again:861` | reshaped | `WR::test_a_parked_walk_resumed_under_a_fired_stop_parks_again` | |
| `test_a_deleted_worktree_whose_branch_survives_is_re_added_and_resumed:910` | reshaped | `U::test_walk_subtask` | row `a missing worktree on a surviving branch is re-added` |
| `test_a_deleted_worktree_whose_branch_is_gone_starts_over:940` | reshaped | `U::test_walk_subtask` | row `a missing worktree on a gone branch starts over` |
| `test_a_failed_re_add_starts_over_and_phase_0_escalates:970` | reshaped | `U::test_walk_subtask` | row `an ensure that fails starts over`; the first phase escalating is the started-over walk's own, unchanged by a resume |
| `test_the_digest_check_runs_before_the_worktree_re_check:1004` | reshaped | `U::test_walk_subtask` | row `a checkpoint of another digest is refused`: git is not asked |
| `test_a_checkpoint_parked_before_the_worktree_existed_walks_from_the_start:1017` | reshaped | `U::test_walk_subtask` | row `a missing worktree on a gone branch starts over` |
| `test_any_error_from_the_reensure_declines_and_never_escapes:1036` | reshaped | `U::test_walk_subtask` | row `an ensure that fails starts over` |
| `test_a_stale_registry_entry_does_not_block_a_declined_resume:1052` | reshaped | `T::test_a_stale_registration_of_the_saved_name_is_freed`, `U::test_a_declined_resume_still_frees_the_saved_name` | |
| `test_a_file_where_the_worktree_should_be_is_not_the_fast_path:1067` | reshaped | `U::test_walk_subtask` | row `a worktree path that is a file is ensured and its refusal starts over` |

