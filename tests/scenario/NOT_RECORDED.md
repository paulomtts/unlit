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

## contract_in_process_fault

Re-expresses the `tests/test_cli.py` tests that inject a fault into `am`'s process by replacing one of `am`'s
functions: a `brd` that fails on its second call, an `EngineError` from inside the walk, a lease lost or a claim taken
between two statements, a reset racing a holder, a failing read at a follow's start, a detached child's error, and a
status whose error paths close the snapshot. No command reaches those states but by a race. A busy store is the
exception: a foreign lock reaches it, and `store_busy_exit_3` records it.

## contract_checkpoint_mismatch

Re-expresses the `tests/test_cli.py` tests that plant a changed workflow digest in `am`'s private checkpoint rows
before a resume. No command changes `am`'s workflow at the pinned commit, and no command writes a checkpoint (see
also `resume_stale_checkpoint`).

## contract_non_uuid_card

Re-expresses `tests/test_cli.py::test_a_card_id_that_is_not_a_uuid_is_an_envelope_not_a_traceback`, which makes the
board answer with a card id that is not a UUID. `brd` only mints UUIDs, and `am run --card nope` is refused by `brd`
first: `contract_run` records that as `non-uuid-card` (`BoardError`).

## contract_story_cycle

Re-expresses the two `tests/test_cli.py` story-cycle tests, which serve a cyclic tree or census in-process. `brd block`
refuses to store a cycle (`CycleError`), so no board a command can build holds one.

## contract_home_repo_dir

Re-expresses the `~/a` case of `tests/test_cli_read_only.py::test_status_run_with_a_relative_or_home_repo_dir_stays_scoped`.
A `~/...` `--repo-dir` needs `am`'s `HOME` to hold the repository. The recorder never changes `HOME` (`uv`'s cache
lives under it), and the sandbox is outside it. The relative case is recorded by `contract_status`.

## contract_finishing_window

Re-expresses the two `tests/test_cli.py` tests of `NotAcceptingError`, which needs a pause or cancel to arrive in the
few statements between a run closing its window and recording its end (pin `cli.py` l. 4243-4247). By command that is
a timing race.

## contract_private_schema

Re-expresses the `tests/test_cli_read_only.py` tests whose state is a hand-written `am.db`: a newer `user_version`, no
`store_id`, a missing project row. Writing it is writing `am`'s private schema.

## contract_legacy_store

Re-expresses the `tests/test_cli_read_only.py` tests of an unmigrated machine, a planted legacy layout. Legacy import
and `am migrate` are not carried (design l. 44-46).

## contract_not_carried

Re-expresses the `tests/test_cli_read_only.py` tests of `am export`, which is not carried (design l. 44-45).

## contract_isolation_host

Re-expresses the two `tests/test_cli.py` tests of an isolation mode the host cannot start. Whether `bwrap` or
`unshare` can start depends on the host, so the same scenario would record differently on another machine; it is not
a contract of `am`.
