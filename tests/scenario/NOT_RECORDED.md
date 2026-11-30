# Not recorded

## wiring_pygents_walk

Re-expresses `tests/e2e/test_production_wiring.py::test_the_run_went_through_the_pygents_walk`, which counts the rows
`am` wrote to its checkpoints table for the run. That table is private to `am`: no command prints a checkpoint, so only
`am`'s own tables could answer it. The walk's order it stands for is proved by `wiring_card_run` (the stand-in's
launches and the phase statuses).

## resume_stale_checkpoint

Re-expresses `tests/e2e/test_milestone_resume.py::test_a_checkpoint_saved_under_another_task_refuses_the_resume_and_writes_nothing`.
That test plants a newest `turn` checkpoint, saved under a digest no workflow has, in `am`'s checkpoints table
(`store_writer.Store.save_checkpoint`, resume l. 367-385). It then checks that `am resume` refuses with
`CheckpointMismatchError` and writes nothing, the table's rows included. The table is private to `am`: no command
writes or prints a checkpoint. So the case cannot be set up from the command line, and part of what it checks can only
be read from `am`'s own tables.

## parallel_lanes_await_async

Re-expresses `tests/e2e/test_parallel_milestone.py::test_the_lanes_await_drive_subtask_async_on_the_runs_loop`, which
replaces `am`'s private functions `cli.drive_subtask_async` with a spy and `cli.drive_subtask` with one that fails, to
prove every lane awaits the first on the run's one event loop. Which of `am`'s functions ran is not shown by any
command, so only `am`'s internals could answer it. What a command can show, that every subtask is driven and the run
finishes, is proved by `parallel_two_lanes`.

## exactly_once_adopt_implement

Re-expresses `tests/e2e/test_exactly_once.py::test_resume_after_implement_returns_adopts_it`. `am`'s test kills the
manager in-process, by replacing `am`'s private `bridge.call_agent`, after implement's attempt is recorded `ok` and
before the next `turn` checkpoint is saved. That window holds only store writes (pin `dispatch.py` near l. 498,
`runtime/checkpoint.py` l. 98): no subprocess or file a command can hold or kill at lies in it, so a timed kill would
be a race. Killing earlier re-dispatches implement, which `milestone_card_killed_in_plan` already proves. Its checks
(the checkpoint rows, the attempts) also read `am`'s private tables.
