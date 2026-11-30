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
