# Not recorded

What cannot be recorded against `am`, one entry each, with the reason. A scenario's heading is `## <scenario name>`,
never the name of a scenario that is also recorded. A launcher entry's heading is
`## launcher: <pin test>`, naming the test of `am`'s `tests/harness/test_launcher.py` (at `74cc2a0`) that the launcher
driver cannot reproduce from outside `am`. A steps entry's heading is `## steps: <pin test>` for a test of `am`'s
`tests/steps/` (at `74cc2a0`, `test_reducers.py` aside) that the steps driver does not record at all, or
`## steps, in part: <pin test>` for one it records with a part left out or changed; the entry names the pin file, what
is left out or changed, and the case that records the rest.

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

## launcher: test_kill_tree_is_public_and_the_old_name_is_an_alias

It asserts the private alias `_kill_tree`. The public `kill_tree` is recorded by `kill_tree_spares_the_own_group`.

## launcher: test_only_the_grandchild_kill_launcher_test_is_soak

It checks `am`'s own test marks, not launcher behaviour.

## launcher: test_every_launcher_literal_member_is_accounted_for

It compares two of `am`'s own definitions, a type's members and a map. The map is recorded by `launchers_map`.

## launcher: test_the_isolating_launchers_hand_run_direct_the_wrapped_argv

It needs `run_direct` monkeypatched. The wrapped `Outcome.argv` is recorded by the real
`bwrap_exit_zero_captures_stdout` and `unshare_exit_zero_captures_stdout`.

## launcher: test_the_isolating_launchers_receive_the_bridge_spawn_hook

It needs `run_direct` monkeypatched to see what it is handed.

## launcher: test_an_empty_argv_never_reaches_run_direct

Its "never reaches" half needs a monkeypatch. The refusal is recorded by `bwrap_empty_argv_is_refused` and
`unshare_empty_argv_is_refused`.

## launcher: test_probe_without_a_runner_uses_the_default_runner

It needs a monkeypatch, and the default runner's answer depends on the host.

## steps: test_every_spelling_of_one_repository_shares_one_lock

Not recorded: `tests/steps/test_worktree.py` compares the identity of the private `worktree._repo_lock` objects for several spellings of one repository, which no public call returns.

## steps: test_different_repositories_get_different_locks

Not recorded: `tests/steps/test_worktree.py` compares the identity of the private `worktree._repo_lock` objects of two folders, which no public call returns.

## steps: test_concurrent_first_lookups_all_get_the_same_lock

Not recorded: `tests/steps/test_worktree.py` checks that eight threads looking up the private `worktree._repo_lock` at once get one and the same object, an identity no public call returns.

## steps: test_the_repository_lock_is_reentrant

Not recorded: `tests/steps/test_worktree.py` acquires the private `worktree._repo_lock` twice in one thread without blocking, which no public call can do.

## steps: test_git_lock_is_keyed_by_the_resolved_repository

Not recorded: `tests/steps/test_worktree.py` compares the identity of `worktree.git_lock` objects, `locks.project_lock`, the lock's `path` and its private `_local`; object identity and private attributes are not plain data the driver can answer.

## steps: test_worktree_add_waits_for_the_git_lock_of_another_process

Not recorded: `tests/steps/test_worktree.py` holds the git lock in another process and observes the wait through the monkeypatched private `locks._backoff`, which the driver never patches.

## steps: test_a_git_lock_timeout_propagates_and_no_worktree_is_added

Not recorded: `tests/steps/test_worktree.py` sets the lock's private `_timeout` to 0 by monkeypatching and holds the lock from another process, which the driver never does.

## steps, in part: test_a_missing_git_executable_becomes_a_git_error

Adapted: `tests/steps/test_worktree.py` monkeypatches `worktree.GIT` to a missing file; the case `worktree.a_missing_git_executable_becomes_a_git_error` instead runs `run_git` with `PATH` set to an empty folder for that call, so git is not found by name.

## steps, in part: test_a_different_repository_is_never_blocked_by_this_ones_lock

Adapted: `tests/steps/test_worktree.py` holds the private `worktree._repo_lock`; the case `worktree.a_different_repository_is_never_blocked_by_this_ones_lock` holds the public `worktree.git_lock` (both its layers) instead.

## steps, in part: test_an_existing_worktree_takes_no_lock

Adapted: `tests/steps/test_worktree.py` holds the private `worktree._repo_lock`; the case `worktree.an_existing_worktree_takes_no_lock` holds the public `worktree.git_lock` (both its layers) instead.

## steps, in part: test_a_failed_add_releases_the_repository_lock

`tests/steps/test_worktree.py` also checks that the private in-process `worktree._repo_lock` is free and that another
process can take the repository's flock; the case `worktree.a_failed_add_releases_the_repository_lock` checks instead that a fresh thread
takes and releases the public `worktree.git_lock` of the repository, which holds both layers.

## steps, in part: test_a_same_branch_at_a_different_path_surfaces_gits_error_and_frees_the_lock

`tests/steps/test_worktree.py` also checks that the private in-process `worktree._repo_lock` is free and that another
process can take the repository's flock; the case `worktree.a_same_branch_at_a_different_path_surfaces_gits_error_and_frees_the_lock` checks instead that a fresh thread
takes and releases the public `worktree.git_lock` of the repository, which holds both layers.

## steps, in part: test_a_stale_path_now_occupied_by_a_file_surfaces_gits_error_and_frees_the_lock

`tests/steps/test_worktree.py` also checks that the private in-process `worktree._repo_lock` is free and that another
process can take the repository's flock; the case `worktree.a_stale_path_now_occupied_by_a_file_surfaces_gits_error_and_frees_the_lock` checks instead that a fresh thread
takes and releases the public `worktree.git_lock` of the repository, which holds both layers.

## steps, in part: test_a_stale_path_never_forces_a_branch_already_live_at_another_path

`tests/steps/test_worktree.py` also checks that the private in-process `worktree._repo_lock` is free and that another
process can take the repository's flock; the case `worktree.a_stale_path_never_forces_a_branch_already_live_at_another_path` checks instead that a fresh thread
takes and releases the public `worktree.git_lock` of the repository, which holds both layers.

## steps, in part: test_a_branch_holding_only_an_older_plans_commits_is_preserved_and_recreated

`stale_base.a_branch_holding_only_an_older_plans_commits_is_preserved_and_recreated` records the rest of
`tests/steps/test_stale_base.py`'s test. It leaves out the last assertion, `reducers.stale_branch_gate(result)["warn"].count(ref) == 1`. The reducer is not a step function and belongs to milestone 1. The `<old tip[:8]>-` prefix is checked as `named_by_sha`, and the trailer is checked against the hash of `plan`, not `result['plan_hash']`.

## steps, in part: test_a_stale_branch_is_recreated_on_the_fetched_base

`stale_base.a_stale_branch_is_recreated_on_the_fetched_base` records both assertions of `tests/steps/test_stale_base.py`'s test.
The `clone` fixture is built with setup actions. The case is listed `in part` together with 139 because the
preserved ref it makes feeds `reducers.stale_branch_gate`, which belongs to milestone 1 and is not recorded here.

## steps: test_run_suite_takes_explore_by_name_before_the_keyword_only_runner

`tests/steps/test_verify.py` reads `inspect.signature(verify.run_suite)` (the parameter names, their kinds and
defaults). That is a fact about the code's shape, not behaviour a call can show, so the steps driver cannot record it.

## steps, in part: test_a_command_string_is_split_into_argv_and_never_handed_to_a_shell

The command string in `tests/steps/test_verify.py` redirects to `/tmp/out`. The recorded case
`verify.a_command_string_is_split_into_argv_and_never_handed_to_a_shell` uses `/var/out` instead, because a masked
recording never holds `/tmp/`. The split argv it checks is otherwise the test's.

## steps, in part: test_a_real_command_that_merely_starts_with_none_letters_still_runs

`tests/steps/test_verify.py` monkeypatches `shutil.which`. The recorded case
`verify.a_real_command_that_merely_starts_with_none_letters_still_runs` instead puts a real executable
`nonexistent-checker` on a prepended `PATH`, which gives `am` the same input.

## steps, in part: test_an_unlaunchable_typecheck_raises_verify_error

`tests/steps/test_verify.py` monkeypatches `shutil.which`. The recorded case
`verify.an_unlaunchable_typecheck_raises_verify_error` instead puts a real executable `definitely-not-mypy` on a
prepended `PATH`, and the scripted runner still raises `FileNotFoundError` for it.

## steps, in part: test_the_engine_binds_the_real_explore_dump_into_the_run

In `tests/steps/test_verify.py`, the binding by `walk.bind_arguments` belongs to the runtime, and the driver cannot
call it. The recorded case `verify.the_engine_binds_the_real_explore_dump_into_the_run` passes the
`ExploreResult.model_dump(mode="json")` dump to `run_suite` as a literal `explore` and checks the run.

## steps, in part: test_the_engine_binds_no_explore_when_the_workflow_has_no_explore_phase

In `tests/steps/test_verify.py`, the binding by `walk.bind_arguments` belongs to the runtime. The recorded case
`verify.the_engine_binds_no_explore_when_the_workflow_has_no_explore_phase` calls `run_suite` with no `explore`
(what that binding hands over) and checks the exact result.

## steps, in part: test_both_ids_reach_every_planned_command_including_explore_extras

`tests/steps/test_verify.py` monkeypatches `shutil.which`. The recorded case
`verify.both_ids_reach_every_planned_command_including_explore_extras` instead puts real executables `mypy` and `ruff`
on a prepended `PATH`, which gives `am` the same input.

## steps: test_the_marker_is_the_exact_literal_validate_writes

`tests/steps/test_plan_check.py` only compares the constant `VALIDATED_MARKER` with a literal and calls nothing, so it has no behaviour for the seam to record.

## steps: test_an_already_short_lowercase_id_passes_straight_through

`tests/steps/test_plan_check.py` calls the private `plan_check._card_short_id`, which the driver does not reach; only public functions are called.

## steps: test_a_card_mapping_or_object_resolves_via_its_id_field

`tests/steps/test_plan_check.py` calls the private `plan_check._card_short_id`, which the driver does not reach; only public functions are called.

## steps: test_the_plans_dir_defaults_under_the_repo_and_an_explicit_one_wins

`tests/steps/test_plan_check.py` calls the private `plan_check._plans_dir`, which the driver does not reach; only public functions are called.

## steps, in part: test_a_full_uuid_resolves_through_dag_short_id

`tests/steps/test_plan_check.py` asserts the private `_card_short_id` of the full uuid, its no-dash form and its uppercase form; the case `plan_check.a_full_uuid_resolves_through_dag_short_id` passes each form to the public `find_validated_plan` instead, with a plan for `a32af745` on disk, and checks that each finds it (the uuid is built at call time with `$join`, so no literal uuid is recorded).

## steps, in part: test_an_uppercase_or_malformed_card_id_raises_rather_than_matching_nothing

`tests/steps/test_plan_check.py` passes each bad id to the private `_card_short_id`; the case `plan_check.an_uppercase_or_malformed_card_id_raises_rather_than_matching_nothing` passes each one (and the mapping with no id) to the public `find_validated_plan` instead and expects `ValueError` from each.

## steps, in part: test_neither_plans_dir_nor_repo_dir_is_a_caller_bug_not_a_first_run

`tests/steps/test_plan_check.py` calls the private `_plans_dir(None, None)`; the case `plan_check.neither_plans_dir_nor_repo_dir_is_a_caller_bug_not_a_first_run` calls the public `find_validated_plan("a32af745")` with neither folder instead and checks the `ValueError` names `plans_dir`.

## steps, in part: test_a_bad_argument_raises_value_error_before_any_git_runs

Of `tests/steps/test_docs_commit.py`, the row `overrides6` passes `plan_path="/var/absolute-plan.md"` instead of the
pin's `/tmp/absolute-plan.md`, since a masked recording never holds a `/tmp/` path; the guard and its needle
(`needs a worktree-relative plan_path`) are the same. The case `docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides6`
carries it, the other fourteen rows `..._overrides0` to `..._overrides14` carry the rest unchanged.

## steps: test_concurrent_rollups_reach_done

Not recorded: in `tests/steps/test_rollup.py` this soak test races eight sibling and cousin subtasks, and which thread's call rolls each story and the milestone up depends on scheduling, so the answers differ from pass to pass.

## steps: test_a_rollup_waits_for_another_process_holding_the_board_lock

Not recorded: in `tests/steps/test_rollup.py` it needs a fake `brd` that logs each call, a child process holding the board flock, and the monkeypatched `locks._backoff` to know when the worker is waiting; none of these can be driven through the public functions.

## steps: test_a_board_lock_timeout_propagates_before_any_brd_call

Not recorded: in `tests/steps/test_rollup.py` it monkeypatches the board lock's private `_timeout` and reads a fake `brd`'s call log.

## steps: test_a_failed_rollup_releases_the_board_flock

Not recorded: in `tests/steps/test_rollup.py` it uses a fake `brd` and the private flock probe of `lockhelpers`; the release of the public board lock after a failed rollup is recorded by `rollup.a_failed_rollup_releases_the_board_lock`.

## steps: test_the_board_lock_is_one_per_resolved_repository_and_defaults_to_the_cwd

Not recorded: in `tests/steps/test_rollup.py` it asserts lock-object identity, the private `_local` attribute and the lock path, and changes the working directory; none of it is an answer a public call returns.

## steps: test_set_status_never_overwrites_a_terminal_card[MERGED]

Not recorded: in `tests/steps/test_rollup.py` this row puts the uppercase status `MERGED` on an in-memory board; the real `brd` refuses an uppercase status (`InvalidStatusError`), so the card cannot be set up. The lowercase rows are recorded as `rollup.set_status_never_overwrites_a_terminal_card_<merged/canceled/archived>`.

## steps, in part: test_the_whole_rollup_walk_runs_under_the_board_lock

In `tests/steps/test_rollup.py` the spies on `board.show` and `board.tree` that record whether `board.WRITE_LOCK` is held are monkeypatches and are left out; `rollup.the_whole_rollup_walk_runs_under_the_board_lock` records the result's card and that the public `board.write_lock` of the board folder is free afterwards.

## steps, in part: test_the_card_write_and_whole_walk_are_one_critical_section

In `tests/steps/test_rollup.py` the counting `board.WRITE_LOCK` is a monkeypatch and its acquisition count is left out; `rollup.the_card_write_and_whole_walk_are_one_critical_section` records the `rolled_up` list.

## steps, in part: test_a_failed_rollup_releases_the_board_lock

In `tests/steps/test_rollup.py` the probe of the private in-process `board.WRITE_LOCK` after each failure is replaced by one probe of the public `board.write_lock` of the board folder after both failures; `rollup.a_failed_rollup_releases_the_board_lock` records both `BoardError`s and the depth message.

## steps, in part: test_rollup_reenters_a_board_lock_its_own_thread_already_holds

In `tests/steps/test_rollup.py` the worker holds `board.WRITE_LOCK`; `rollup.rollup_reenters_a_board_lock_its_own_thread_already_holds` holds the public `board.write_lock` of the board folder in the calling thread instead, and records that the call finished and its result.

## steps, in part: test_a_nested_rollup_walk_runs_every_brd_call_under_one_flock

In `tests/steps/test_rollup.py` this runs against a fake `brd`; `rollup.a_nested_rollup_walk_runs_every_brd_call_under_one_flock` builds the same four cards on the real `brd` and records the result and that the board lock is free afterwards, leaving out the fake's call log, its flock probe and the empty-project check.
