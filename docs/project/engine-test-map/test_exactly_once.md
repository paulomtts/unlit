# Test map: `am` `tests/runtime/test_exactly_once.py`

Source: `am` at `74cc2a0`, `tests/runtime/test_exactly_once.py`, which tests the exactly-once adoption of
`src/agent_manager/runtime/engine.py` through `run_subtask` over a store and real `pygents` agents. Card `6215a331`.

## Findings

1. Orphaned `started` attempts are marked `harness_error` on resume: a `task` resume marks each before the run row
   (`tests/modules/runs/application/services/test_task_resume_service.py::test_an_orphan_attempt_is_discarded_and_reported`);
   a milestone resume does so in `reopen_rows`
   (`tests/modules/runs/application/services/test_milestone_resume_service.py::test_reopening_marks_orphans_harness_error_and_open_rows_started`).
   Here a `started` attempt is proved never adopted (`WX::test_a_crash_mid_dispatch_dispatches_again`). Closed by card
   `37e1719b`.
2. The source run is read through the `RecordedRuns` port over the real run store, whose replay needs the run's head:
   `WX` records it (`headed` in `tests/modules/workflow/application/task_walk.py`) as the `runs` module does before a
   walk; whether the journal file or the events are read is the adapter's
   ([test_dispatch.md](test_dispatch.md), Finding 6). None, by design.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `run_subtask(..., resume_from=)` | `WalkSubtask.resume_from` (a `SavedCheckpoint`), walked by `WorkflowController.walk_subtask` |
| `store.latest_checkpoint` | `saved()` in `tests/modules/workflow/application/task_walk.py`, the card's latest checkpoint read through the run records of the real run store (`WX`); `Walked.latest()` in `tests/modules/workflow/walk_rig.py` for the files still on the rig, which keeps each checkpoint as the store does, its agent through `json.dumps` and `json.loads`; milestone 5 reads it from `runstore` |
| `store_checkpoints.TurnFloor` | `Adoption` on `CheckpointRecord.floor` (`unlit/modules/workflow/domain/adoption.py`) |
| `dispatch.AgentRunner.adopt` | `AgentRunnerService.adopt` |
| `RunDeps.take_adoption` | `RunDeps.take_adoption` (`unlit/modules/workflow/domain/run_state.py`) |
| `runner.warnings`, appended to the summary's by `cli.drive_subtask` | `SubtaskSummary.warnings`, appended by `WalkService.walk` (deviation "The walk's summary carries the agent runner's warnings") |

## Tests

`WX` is `tests/modules/workflow/application/test_walk_exactly_once.py`; `U` is
`tests/modules/workflow/application/test_walk_subtask.py`. `am`'s `a` is `spec` (role `spec_author`), its `b`
`validate_spec` (`Goto("spec")`), its `w` the step `plan_check` (here the window is `verify`'s: no step before `spec`
calls an edge that can die); a crash is a `BaseException` raised at a launch (`Acts(crash)`) or by the command runner in
`verify`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_w2_a_crash_after_the_dispatch_returned_adopts_on_resume:466` | reshaped | `WX::test_a_crash_after_the_dispatch_returned_adopts_on_resume` | |
| `test_w1_a_crash_after_the_done_row_does_not_dispatch_again:491` | reshaped | `WX::test_a_crash_after_the_done_row_does_not_dispatch_again` | |
| `test_w2_at_the_last_agent_phase_adopts_and_the_subtask_completes:512` | reshaped | `WX::test_a_crash_after_the_last_agent_phase_adopts_and_the_walk_completes` | |
| `test_a_second_crash_before_the_adopted_phase_finishes_still_adopts:539` | reshaped | `WX::test_a_second_crash_before_the_adopted_phase_finishes_still_adopts` | |
| `test_a_relaunch_adopts_once_from_the_earlier_run:568` | reshaped | `WX::test_a_relaunch_adopts_once_from_the_earlier_run` | |
| `test_an_adopt_that_raises_escalates_like_a_dispatch_error:597` | reshaped | `tests/modules/workflow/adapters/test_workflow_compiler.py::test_an_adopt_error_escalates` | an adoption that raises escalates at its phase; the real journal's `done` write cannot be made to raise from an edge, so there is no walk-level row |
| `test_a_damaged_result_is_declined_and_dispatched_again:618` | reshaped | `WX::test_a_damaged_result_is_declined_and_dispatched_again` | |
| `test_a_step_caught_in_the_window_runs_again:643` | reshaped | `WX::test_a_step_caught_in_the_window_runs_again` | |
| `test_a_carried_adoption_does_not_outlive_a_step_head:665` | reshaped | `WX::test_a_carried_adoption_does_not_outlive_a_step_head` | |
| `test_w0_a_crash_mid_dispatch_dispatches_again:697` | reshaped | `WX::test_a_crash_mid_dispatch_dispatches_again` | the `started` attempt is never adopted; marking it `harness_error` is Finding 1's |
| `test_a_goto_looped_phase_dispatches_every_iteration_and_is_never_adopted:721` | reshaped | `WX::test_a_looped_phase_dispatches_every_iteration_and_is_never_adopted` | |
| `test_a_checkpoint_with_no_floor_row_dispatches_again:748` | reshaped | `WX::test_a_checkpoint_with_no_floor_dispatches_again` | |
| `test_a_parked_subtask_dispatches_the_next_phase_once:769` | reshaped | `WX::test_a_parked_walk_dispatches_the_next_phase_once` | |
| `test_a_mismatched_adoption_is_discarded:806` | reshaped | `WX::test_a_mismatched_adoption_is_discarded` | |
| `test_a_relaunch_whose_source_journal_file_is_gone_still_adopts_from_its_events:826` | reshaped | `WX::test_a_relaunch_adopts_once_from_the_earlier_run` | the source run is read through `RecordedRuns` (Finding 2) |

## Added

- `U::test_the_summary_carries_the_agent_runners_warnings_after_the_walks`: the runner's reuse and decline warnings
  reach the summary (deviation "The walk's summary carries the agent runner's warnings").
- `WX::test_a_phase_finished_in_the_relaunch_is_adopted_from_it_not_dispatched_again`: a relaunch that finishes a phase
  its source run only began is the next resume's source, not the earlier run (deviation "A phase finished in a
  relaunch is adopted from it").
