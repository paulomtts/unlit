# Test map: `am` `tests/test_cli.py`

Source: `am` at `74cc2a0`, `tests/test_cli.py`. Cards `67137ec6`, `301fb10c`, `957604eb`, `d47a4cd8`, `81e48b56`, `7cccc24d`, `ad21bc77`, `0a562e16`, `bfe79a91`, `f809f3cb`, `2dbf639c`, `625b4209`, `37e1719b`, `6770729a`, `76c49443`.

## Findings

1. Both refusal texts that named `agent-manager runs` now name `unlit runs` (`ER::test_unknown_run_and_repo_dir_messages`
   rows `scoped`, `machine-wide`). None, by design.
2. The `Run` records belong to `runs`, so `DbStatusReader` hands the application `run.model_dump()`, and `L` works over
   hand-written dicts. That the reader's dict equals `status_payload`'s input is proved by
   `R::test_a_run_reads_as_its_dumped_tree_at_the_events_head`. None, by design.
3. `now` is taken once, before the snapshot, not after the lease read; under an injected clock this is the same
   instant. None, by design.
4. Liveness reaches the adapter as a predicate (`is_live`), so the adapter still reads no claims and no events for a
   live lease (`R::test_the_lease_requests_and_claims_are_read_as_stored`,
   `R::test_the_events_are_checked_unless_the_lease_is_live` row `live`). None, by design.
5. The adapter catches `ValueError` where `am` caught `pydantic.ValidationError` (pydantic is not allowed in
   `adapters/`); every `ValueError` the replay raises is a `ValidationError`. None, by design.
6. `MigrationRequiredError` rows are `left`: no legacy database exists in `unlit`. None, by design.
7. No acceptance test shows a recorded run through the real wiring: no command writes `runs.db` until milestone 5, and
   an acceptance test may import only `bootstrap/`. The wiring is proved by `X::test_status` row `newer-runs-db`, the
   success path by `R` and `I`. Milestone 2, the maintainer's call: story S6's outside proof closes it.
8. `am`'s "never opens a journal" (`:15446`, `:15467`) is "no file under the data folder is read or created" here
   (`R::test_reading_writes_nothing`): `unlit`'s store has no journal-file reader on this path. None, by design.
9. `render`, `ok_envelope`, `error_envelope` and `resolve_repo_dir` come over with this card, so their unit tests
   (`:82`, `:88`, `:94`, `:98`, `:106`, `:132`, `:141`) are mapped here, beside the 40 status rows the card names.
   None, by design.
10. The folder port's method is `locate`, not `resolve`: the profile bans a call to `.resolve()` by name in a test of
    `adapters/`, so `LocalRepoFolders.resolve` could not be tested. `RepoFolders.locate` has `resolve_repo_dir`'s behaviour.
    Milestone 2, the maintainer's call.
11. `--before`'s scoped refusal names `unlit runs` where `am` named `agent-manager runs` (design §5)
    (`RR::test_a_before_that_is_no_run_of_the_scope_is_unknown` row `another-projects-run`). None, by design.
12. `runs` takes `now` once in `RunsService`, before the snapshot, where `am` took it inside the snapshot after the
    cursor. Under an injected clock this is the same instant, and one `now` still judges the whole listing
    (`IR::test_one_now_judges_the_whole_listing`). None, by design.
13. `CliError` is defined in `runstore/domain/errors.py` and keeps `am`'s name, because the envelope's `type` is the class
    name (`ER::test_cli_error_and_the_cursor_message`). Milestone 2, the maintainer's call.
14. No acceptance test lists a recorded run through the real wiring, because no command writes `runs.db` until
    milestone 5. `XR::test_runs` proves the wiring on the empty and refusal paths, and `RR` and `IR` prove the listing.
    Milestone 2, the maintainer's call: story S6's outside proof closes it, as it closes Finding 7.
15. `events`' unknown-run text names `unlit runs --all-projects` where `am` named `agent-manager runs --all-projects`
    (design §5) (`RE::test_an_unknown_run_is_refused`). None, by design.
16. `--project`'s `~` is expanded and the path resolved by `RepoFolders.locate` in `EventsService`, where `am` expanded it
    in `escalations_for` and resolved it in `lookup`; `lookup` resolves again, which changes nothing. A missing path or a
    file is never refused (`IE::test_events` rows `escalations-project-resolved`, `escalations-project-not-a-folder`).
    None, by design.
17. All of `events`' checks run in `EventsService`, before any port is called, in `am`'s order (`check_events_request`);
    `am` ran the value and form checks in the command and the combination checks in `events_for`, with no read between
    them, so the order seen is the same (`LE::test_check_events_request_refuses_in_am_s_order`). None, by design.
18. No acceptance test lists a recorded event through the real wiring, because no command writes `runs.db` until
    milestone 5. `XE::test_events` proves the wiring on the empty and refusal paths, and `RE` and `IE` prove the
    listing. Milestone 2, the maintainer's call: story S6's outside proof closes it, as it closes Findings 7 and 14.
19. `logs`' texts name `unlit status`/`unlit runs`, and its stderr prefix is `unlit logs:`, where `am` named
    `agent-manager` and `am` (design §5) (`IL::test_logs` rows `unknown-run`, `unknown-card`; `TL::test_stream_fail`).
    None, by design.
20. A `LogsSelection` with neither an attempt row nor a step folder cannot be built (its `attempt` is always an `int`), so
    `am`'s two `CliError`s for it (`cli.py:2954`, `:3145`) are gone with the tests that built one by hand (`:7360`,
    `:8235` row `no-attempt-key`). Milestone 2, the maintainer's call.
21. The poll bound is the `Polls` port (`SleepingPolls(max_polls=…)`) instead of the module attributes
    `WATCH_MAX_POLLS`/`_watch_sleep`; `POLL_SECONDS` is still 0.25 (`PL::test_sleeping_polls`). None, by design.
22. A closed pipe is proved by the lines iterator raising `BrokenPipeError` (`CL::test_logs_streams` rows
    `closed-pipe-after-hello`, `closed-pipe-on-end`), not by the write raising it, since no product function may be
    patched; both reach the same `except`. None, by design.
23. No acceptance test shows a recorded attempt or a stream through the real wiring, because no command writes `runs.db`
    until milestone 5. `XL::test_logs` proves the wiring on refusal paths; `RL`, `FL`, `IL`, `CL` prove the rest. Milestone
    2, the maintainer's call: story S6's outside proof closes it, as it closes Findings 7, 14 and 18.
24. `step_end_status`'s two tests were marked `milestone 5`; the function comes over with this card, so they are mapped
    (`LL::test_step_end_status`, `LL::test_step_end_status_refuses_an_attempt_no_longer_on_disk`). None, by design.
25. `watch`'s "exactly one" text names `unlit watch`, and its stderr prefix is `unlit watch:`, where `am` named `am`
    (design §5) (`LW::test_check_watch_request_refuses_in_am_s_order` row `nothing`, `CW::test_watch_streams` row
    `broken`). None, by design.
26. The hello keeps the key `am`. Its value is `unlit`'s installed version, handed to `WatchService` by `bootstrap/`
    (`LW::test_watch_hello_is_schema_2`, `IW::test_watch_follows` rows `hello-*`). The key is part of the frozen stream
    shape (`tests/scenario/feed_contract.py:41`), and design §5 renames only text. The replay expects `unlit`'s installed version where the recordings hold `am`'s `0.2.0`. Closed by
    [the hello's version](../engine-deviations.md#the-followers-hello-carries-unlits-version-under-the-key-am).
27. The polls are counted through `Polls` (`FakePolls`/`SleepingPolls`), and the reads `am` spied on
    (`store_events.read` `after_seq`, `store_events.head` count) are `FakeWatchReader`'s recorded calls
    (`IW::test_watch_follows`). None, by design.
28. No acceptance test shows a recorded event or a stream through the real wiring, because no command writes `runs.db`
    until milestone 5, and an unbounded `--follow` never ends under `CliRunner`. `XW::test_watch` proves the wiring on
    the empty, refusal and start-failure paths; `RW`, `IW` and `CW` prove the rest. Milestone 2, the maintainer's
    call: story S6's outside proof closes it, as it closes Findings 7, 14, 18 and 23.
29. `--project` is located by `RepoFolders.locate` in `WatchService` once, before the stream, where `am` expanded `~`
    once and let `lookup` resolve on every poll. The working folder does not change during a stream, so it is the same
    folder (`IW::test_watch` rows `project-located`, `project-not-a-folder-still-read`). None, by design.
30. `RunstoreController._REFUSED` caught every `ValueError`, so a programming error read as a refusal. It now catches
    the module's own `RefusedValueError`, which carries the class name and text of the error first raised and is raised
    where a value is refused: reading the database, replaying or rendering its events, taking or adopting a lease,
    recording a control and checking its command. Every refusal keeps its `type` and message; any other `ValueError`
    propagates (`tests/modules/runstore/application/test_runs.py::test_a_value_error_that_is_no_refusal_propagates`).
    Closed by the deviation in [engine-deviations.md](../engine-deviations.md#only-a-refused-value-is-a-refusal).
31. The envelope printed a datetime with `str()` (space separator, `2026-10-07 05:48:08+00:00`) while the lease and
    control fields printed `.isoformat()` (`T`); milestone 0's recordings hold the space form for `status` tree
    `started_at` and `ended_at` and `runs` `started_at` (3,593 values). Proved by
    `test_runs_prints_a_started_at_in_iso_8601_with_a_t` and
    `test_status_prints_a_tree_datetime_in_iso_8601_with_a_t`, a deliberate deviation from `am`. Closed by `265c5ed`:
    every datetime prints `.isoformat()`; see
    [engine-deviations.md](../engine-deviations.md).
32. `refuse_claimed` is not a function: its read is `RunRecords.live_claim`, whose fake counts every holder live; the
    liveness judgement, the exclusion of the run's own rows over real rows, and creating no project row are the
    adapter's. Closed by card `67fd98f3`: runstore's `FindLiveClaim` judges liveness and excludes the run's own rows
    over real rows
    (`tests/modules/runstore/adapters/test_db_run_reads.py::test_a_live_claim_is_the_first_held_key_of_another_run`,
    `::test_reads_of_a_missing_database_create_nothing`), and `RunstoreRunRecords`, in `unlit/bootstrap/` (its tests
    lie in no tier), run through the real wiring by
    `tests/scenario/test_bootstrap_card_run.py::test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring`.
33. `run_lease` is not a function: `RunRecords.hold` refuses on entry with `LeaseHeldError` or `ClaimHeldError`, and
    `CardRunService` turns them into `RunIsLiveError`, its text naming `unlit status`, and `ClaimedError`
    (`KR::test_a_refused_hold_is_translated_with_nothing_written`,
    `DE::test_a_run_still_live_names_its_holder_its_heartbeat_age_and_unlit_status`). That the adapter releases the
    claims, then the lease, then closes the records, and judges liveness over real rows, is the `RunRecords`
    adapter's. Closed by card `67fd98f3`:
    `tests/modules/runstore/adapters/test_db_run_holds.py::test_a_live_lease_refuses_a_second_hold_with_nothing_taken`,
    `::test_a_live_claim_refuses_another_runs_hold` and `::test_release_frees_the_claims_then_the_lease` prove the
    refusals and the release order over real rows; `RunstoreRunRecords` is in `unlit/bootstrap/` (its tests lie in no
    tier), run through the real wiring by
    `tests/scenario/test_bootstrap_card_run.py::test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring`.
34. `card_outcome_comment` is built in `unlit/modules/runs/application/logic/card_outcome_comment.py`, chosen by the
    walk's status first, its relaunch text `unlit run --card <id> --branch-prefix <prefix> --base-branch <base>`
    ([a relaunch comment carries the flags](../engine-deviations.md#a-relaunch-comment-carries-the-branch-prefix-and-the-base))
    (`KC::test_the_outcome_comment_is_chosen_by_the_walk_s_status_first`, `KR::test_a_card_run_ends`). Closed by card
    `0a562e16`.
35. `RunsBoard.show` has a fake and no adapter; card `bf93cdf1`'s `runs_board.py`, `fake_runs_board.py` and
    `test_runs_board.py` merge with this card's `show` as a union (`test_orchestrate.md` Finding 17). Closed by card
    `67fd98f3`: `BoardModuleRunsBoard` wraps the workflow module's board adapter
    (`tests/modules/workflow/adapters/test_board_module_board.py`) and is in `unlit/bootstrap/` (its tests lie in no
    tier), run through the real wiring by
    `tests/scenario/test_bootstrap_card_run.py::test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring`.
36. A preview's refusals of `detach`, of a card target, of a bound below 1 and of a relative root are the use case's
    (`RN::test_run`), where `am` made the first three usage errors of the command; the `run` command keeps the usage
    errors `Settle` gives (`CN::test_a_flag_refusal_is_a_usage_error_and_run_is_not_called` row
    `detach-with-dry-run`). Closed by card `76c49443`.
37. A git failure of a board or story preview's branch lookup is `WorkflowStepFailed`
    (`DY::test_a_board_preview_lets_a_failed_lookup_propagate`, `RN`), and the command renders it as the envelope
    `WorkflowStepError` at exit 3 (`CN::test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning` row
    `workflow-step-failed`), where `am` let `GitError` crash the command with no envelope (`t:4130`). Closed by card
    `76c49443`.
38. `board_prefix_of` is called by the controller for a board run, a detached board and a board preview, from
    `RunBoard.branch_prefix` (`RN::test_run` row `a-board-prefix-is-derived-per-milestone`, `BX`). Closed by card
    `76c49443`.
39. The default bound (`max_concurrent` 4 when no flag and no profile) is `Settle`'s
    (`FS::test_with_a_silent_profile_the_defaults_apply`), and the command hands the settled bound to `RunMilestone`
    and `RunBoard` (`CN::test_the_settled_values_reach_run` row `milestone-default-bound`). Closed by card `76c49443`.
40. `request_control` is `runstore`'s use case `RequestControl`, and `runs` reaches it through
    `RunRecords.request_control`, which `QP::test_pause` and `QC::test_cancel` drive over the real store. The
    adapter that calls `RunstoreController.request_control` is the `RunRecords` adapter's. It turns
    `ControlRecorded(record)` and the command it asked for into `ControlRequest`, and `ControlRequestRefused(kind,
    message)` into `ControlRefusedError(kind, message)`. Closed by card `67fd98f3`:
    `tests/modules/runstore/application/test_request_control.py` proves the use case,
    `tests/acceptance/test_engine_commands.py::test_a_pause_of_a_run_nobody_holds_is_refused_as_the_store_says` the
    refusal envelope, and
    `tests/scenario/test_bootstrap_card_run.py::test_a_cancelled_run_launches_nothing_after_the_cancel` a recorded and
    applied request, through `RunstoreRunRecords` (in `unlit/bootstrap/` (its tests lie in no tier), run through the
    real wiring by those tests).
41. No acceptance test runs `unlit pause` or `unlit cancel` through the real wiring: `bootstrap` builds no
    `RunsController` yet, so the commands are registered in the rendering tests' `client` only. The composition root
    registers them in `_cli()` and adds `tests/acceptance/test_pause.py` and `test_cancel.py` (rows: unknown run, not
    started, dead run, a recorded request, `--pretty`, `--repo-dir` missing). Closed by card `67fd98f3`: `_cli()`
    registers the five commands
    (`tests/acceptance/test_composition.py::test_the_app_holds_the_workflow_and_runs_controllers_and_registers_the_engine_commands`)
    and `tests/acceptance/test_engine_commands.py::test_an_unknown_run_is_refused_with_its_envelope` and
    `::test_a_pause_of_a_run_nobody_holds_is_refused_as_the_store_says` drive `pause` and `cancel` through the real
    wiring; the recorded-request case is
    `tests/scenario/test_bootstrap_card_run.py::test_a_cancelled_run_launches_nothing_after_the_cancel`.
42. The control refusals name `unlit status`, `unlit resume`, `unlit reset` and `unlit runs` where `am` named `am` and
    `agent-manager runs` (design §5) (`ER::test_a_control_refusal_names_the_run_and_what_to_run_instead`). None, by
    design.
43. Three shapes differ from the card's design because guards require it; no behaviour differs.
    `ControlRecorded` carries `runstore`'s `ControlRecord` (the row reported, `already`, `effective`), not the
    payload's four fields, because the `no-twins` guard refuses a copy of `runs`' `ControlRequest` in `runstore`'s
    contract. The adapter judges the lease's liveness once and hands the answer to the domain rule as `live`, because
    the `no-callbacks` guard refuses a callable called in `domain/`; `is_live` is still asked at most once and never
    without a lease (`QA::test_is_live_is_asked_once_about_the_lease_and_never_without_one`). `runs`' results are
    `PauseResult` and `CancelResult` (`scenario-coverage` asks for `test_pause.py` and `test_cancel.py`). None, by
    design.
44. `RunRecords.locate`, `live_lease` and `checkpoint_cards` have a fake and no adapter. Locating `--repo-dir` and its
    `RepoDirError`, judging a lease live over real rows (stale heartbeat, a dead pid on this host, another host
    whatever its pid), the pairs' order over real rows, and binding the records a reset reads and writes through to
    the repository `locate` answered are the `RunRecords` adapter's. Closed by card `67fd98f3`:
    `tests/modules/runstore/application/test_locate_repo.py` and
    `tests/acceptance/test_engine_commands.py::test_a_run_in_a_folder_that_is_no_repository_is_refused` prove `locate`
    and its `RepoDirError`;
    `tests/modules/runstore/adapters/test_db_run_reads.py::test_a_live_lease_is_answered_only_while_live` and
    `tests/modules/runstore/application/test_list_checkpoint_cards.py` prove the lease judgement and the pairs over
    real rows.
45. No acceptance test runs `unlit reset` through the real wiring: `bootstrap` builds no `RunsController`, so the
    command is registered in the rendering tests' `client` only. The composition root registers it in `_cli()` and
    adds `tests/acceptance/test_reset.py` (rows: unknown run, done, a reset, already canceled, `--pretty`,
    `--repo-dir` missing). Closed by card `67fd98f3`:
    `tests/acceptance/test_engine_commands.py::test_an_unknown_run_is_refused_with_its_envelope` and
    `::test_a_reset_of_a_live_run_is_refused` drive `reset` through the real wiring; the done, reset and
    already-canceled rows are the replay's,
    `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[contract_reset]`.
46. What a reset leaves in the store (exactly one `run_upsert` event carrying `canceled`, its `seq` after the lease's
    own event, no checkpoint row changed, the lease row gone after the release, the status rebuilt from the events
    `canceled`, and a relaunch reading the card closed once the run is canceled) is `record_run`'s, `hold`'s and
    `latest_open_checkpoint`'s over real rows; `ZS` proves the calls and their order. Closed by card `67fd98f3`:
    `tests/modules/runstore/application/test_record_row.py` and `test_hold_run.py` prove the run row write and the
    lease over real rows, and
    `tests/modules/runstore/adapters/test_db_run_holds.py::test_release_frees_the_claims_then_the_lease` the release;
    the exact events a reset leaves are compared with the recording by
    `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[contract_reset]`.
47. The read-only check's liveness is judged by the records at the time of their read, and the heartbeat age in the
    refusal by the service's clock, where `am` used one `now` for both; under an injected clock they agree. None, by
    design.
48. The reset texts name `unlit cancel`, `unlit reset`, `unlit resume`, `unlit run` and `unlit runs` where `am` named
    `am` and `agent-manager runs` (design §5) (`DE`, `ZL`). None, by design.
49. Every reset refusal is one variant, `ResetRefused(kind, message)`, as pause and cancel's `ControlRefused`; both live
    wordings are kind `RunIsLiveError`, the recorded `type` (`ZC::test_reset` row `live`). A live holder that takes
    the lease between reset's liveness check and its hold, a run that turns `done` or vanishes under the hold, and a
    store that stays busy entering the hold or reading the cards are races or retries inside one call that no edge can
    time, so no test drives them over the real store. None, by design.
50. What a resume leaves in the store over real rows (the orphan `attempt_upsert` events before the `run_upsert`, the
    lease taken and released around a checkpoint refusal with no event, nothing written for a refusal before the hold,
    the located `RepoDirError` text) is the `RunRecords` adapter's; `VT` and `VS` prove the calls and their order.
    Closed by card `67fd98f3`:
    `tests/modules/runstore/adapters/test_db_run_holds.py::test_an_adopted_lease_writes_under_its_token` and
    `tests/modules/runstore/application/test_adopt_run.py` prove the lease and the writes over real rows,
    `tests/modules/runstore/application/test_locate_repo.py` the located `RepoDirError`; the orphan-attempt events of
    a resume are compared with the recording by
    `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[resume_killed_milestone]`.
51. No acceptance test runs `unlit resume` through the real wiring, and `bootstrap` builds no `RunsController`, so the
    command is registered in the rendering tests' `client` only. Closed by card `67fd98f3`:
    `tests/acceptance/test_composition.py::test_the_app_holds_the_workflow_and_runs_controllers_and_registers_the_engine_commands`
    registers `resume` through `_cli()`, and
    `tests/acceptance/test_engine_commands.py::test_an_unknown_run_is_refused_with_its_envelope` drives it through the
    real wiring.
52. A resumed `task` walk's worktree re-check, its continue-at-the-pending-phase and its declined checkpoint are
    `workflow`'s walk (`WS::test_walk_subtask`); `runs` hands the checkpoint on and reports `resumed_at` and the walk's
    warnings. None, by design.
53. `resume --harness-timeout` and `--verify-from-env`, and the usage error for a per-phase timeout the loaded run cannot
    dispatch, are not in this card: `ResumeRun.harness_override` is applied as given. Closed by card `6770729a`.
54. The argv warning ends a resume payload's `warnings`, after the isolation and the replaced-suite warnings
    (`CV::test_the_argv_warning_ends_a_resume_payloads_warnings`). Closed by card `76c49443`.
55. A refusal's envelope `type` is fixed per result variant in the `run` command: the refusing `runs` error's class
    name, `LockTimeoutError` for a busy repository, and the store's own kind for `RecordsRefused`
    (`CN::test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning`); the two names `am` had no envelope for are
    Finding 69's. Closed by card `76c49443`, checked by the replay.
56. The resume reads the record as `Run`/`RunConfig`, the settings a run records today; `resumed_run_settings` (over
    `RecordedSettings`, which no run stores) has no caller. `Resume` reaches no `RunSettings`, so the profile is never
    read; this holds by construction (`ResumeService` takes no `RunSettings`, and `controller(rig)` gives `Resume`
    none), not by a test of a call never made. The milestone design's §4 says the settings a run resolved are recorded
    with it, but the profile's `docs.specs` and `docs.plans` (`specs_dir`, `plans_dir`) are neither recorded in
    `RunConfig` nor applied to a walk: the declared workflows write under `docs/superpowers/`. So the function is not
    dead by the design's measure and stays. Whether a run should record `RecordedSettings` is open. Milestone 5, the
    maintainer's call.
57. A canceled run was refused with `unlit run --milestone` whatever its workflow, as `am` and five recordings word it.
    The refusal now names the run's own relaunch (`relaunch_command`): `unlit run --card` for a `task` run, `unlit run
    --story` for a story run, whose finished and changed-workflow refusals name it too; the replay expects the `task`
    form (`tests/modules/runs/application/logic/test_relaunch_command.py::test_relaunch_command`). Closed by the
    deviation in [engine-deviations.md](../engine-deviations.md#a-run-that-cannot-be-resumed-is-told-its-own-relaunch).
58. A resumed `task` run posted no outcome comment on its card, as in `am`. `TaskResumeService.resume` now queues and
    posts the same comment a fresh card run does (`card_outcome_comment`) while it holds the run
    (`tests/modules/runs/application/services/test_task_resume_service.py::test_the_outcome_comment_is_posted_after_the_walk`).
    Closed by the deviation in
    [engine-deviations.md](../engine-deviations.md#a-resumed-card-run-leaves-its-outcome-comment).
59. The resume texts name `unlit run --card`, `unlit run --milestone` and `unlit status` where `am` named `am` and
    `agent-manager` (design §5) (`VP`, `VF`). None, by design.
60. Every resume refusal is one variant, `ResumeRefused(kind, message)`, as reset's (`VC::test_resume`). The trailing
    warnings are the pure rule `with_trailing_warnings`, since every report `unlit` builds already has a `warnings`
    key. None, by design.
61. `HarnessIsolation`, the adapter of `IsolationProbe` over `harness`'s `ResolveIsolation`, is not built: an adapter
    of `runs` importing `harness`'s `contract/` closes a cycle (`harness` imports `runstore`, `runstore` imports
    `runs`), which `xarch check --strict` refuses (`cycles`), and a unit test of an adapter may not call `.resolve()`.
    `IsolationProbe` and `FakeIsolationProbe` exist and `ResumeService` is proved over the fake (`VQ`, `VS`). The
    composition root cannot build `ResumeService` without a real `IsolationProbe`, so the card that builds
    `RunsController` supplies one over `harness`'s `ResolveIsolation` where no cycle forms. Closed by card `67fd98f3`:
    `HarnessIsolationProbe` is built in `unlit/bootstrap/`, where `harness` and `runstore` meeting `runs` forms no
    cycle, and `RunsController` is built with it by `_runs`
    (`tests/scenario/test_bootstrap_card_run.py::test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring`
    resolves the launcher through it).
62. `runs` does not ask `workflow` for the agent phase names (an adapter over `workflow`'s controller closes an import
    cycle, [test_runs.md](test_runs.md) Finding 4); `ResumeService` and `RunFlagsService` receive `AgentPhases`, and
    `AN` pins the declared names. The composition root builds `AgentPhases` with `agent_phase_names` over the declared
    `task` and `integrate` workflows. Closed by card `67fd98f3`: `DescribeWorkflows` answers the declared workflows'
    agent phase names (`tests/modules/workflow/application/test_describe_workflows.py`) and `_runs` builds
    `AgentPhases` from them.
63. `UNLIT_VERIFY_JSON` is read once when the program starts and removed from its environment for every command
    (`BS::test_forget_verify_json_removes_only_the_variable`), where `am` popped it inside `run` and `resume`; no process
    either starts inherits it. None, by design.
64. An empty suite from `--verify-from-env` (`[]`) is "not given", so a run takes the profile's `verify.commands`
    (`SE::test_settle` row `from-env-empty-list`); `am` had no profile and ran with no suite. The argv guard never
    writes an empty list. None, by design.
65. The `run` command hands `--verify-from-env` and the `--harness-timeout` values to `Settle` as typed, renders
    `RunFlagRefused` as exit 2, and hands the settled values to every target, a dry run's included
    (`CN::test_the_flags_reach_settle_as_typed`, `CN::test_the_settled_values_reach_run`,
    `CN::test_the_help_shows_the_targets_and_the_examples_and_hides_verify_from_env`). Closed by card `76c49443`.
66. Usage errors are the result variant `RunFlagRefused(option, message)`, which the command raises as Typer's
    `BadParameter` with `am`'s hint and text (`CV::test_a_flag_refusal_is_a_usage_error_naming_the_option`), where `am`
    raised `BadParameter` from its helpers. None, by design.
67. `Settle` locates the repository and reads the profile before it probes the isolation and resolves the base
    branch, where `am` probed first and located the repository inside `resolve_base_branch`
    (`SE::test_settle` row `repo-dir-before-base`); only when two refusals coincide (a bad `--repo-dir` and a named
    mode this host cannot start) does the envelope differ. Closed by the deviation
    [`--repo-dir` is located before the isolation is probed](../engine-deviations.md#--repo-dir-is-located-before-the-isolation-is-probed).
68. `unlit run` is registered in `tests/cli/conftest.py`'s `client` only; `_cli()` registers it with the five write
    commands and `tests/acceptance/test_run.py` drives it through the real wiring. Closed by card `67fd98f3`: `_cli()`
    registers `run`
    (`tests/acceptance/test_composition.py::test_the_app_holds_the_workflow_and_runs_controllers_and_registers_the_engine_commands`),
    `tests/acceptance/test_engine_commands.py::test_a_dry_run_of_a_story_previews_it_and_writes_no_run` and
    `::test_a_run_in_a_folder_that_is_no_repository_is_refused` drive it through the real wiring, and
    `tests/scenario/test_bootstrap_card_run.py::test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring`
    runs a whole card.
69. `WorkflowStepFailed` renders as `WorkflowStepError` and `WalkFailed` as `SubtaskWalkError`, `unlit`'s names, where
    `am` crashed on a `GitError` and named a refused walk `EngineError`
    (`CN::test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning` rows `workflow-step-failed`, `walk-failed`;
    [engine-deviations.md](../engine-deviations.md#a-runs-git-or-walk-failure-is-an-envelope)). None, by design.
70. A `LeaseLostError` or a busy store met mid-walk reaches the command only if the `RunRecords` adapter lets the first
    through untranslated and turns the second into `RecordsRefusedError("StoreBusyError", ...)`; `CN` renders both
    (`CN::test_a_lost_lease_is_an_envelope_at_exit_3`, row `records-refused-store-busy`).
    `tests/modules/runstore/application/test_held_run.py` and
    `tests/modules/runstore/adapters/test_db_run_holds.py::test_adopting_a_lease_no_longer_held_raises_lease_lost`
    prove the store raises the lost lease and refuses a busy write. The busy store is driven end to end by the replay
    (`tests/scenario/test_replay_runs.py::test_a_scenario_whose_form_is_left_still_passes_its_checks[store_busy_exit_3]`).
    The lost lease is proved in halves only,
    `tests/acceptance/test_composition.py::test_a_lost_lease_crosses_the_records_adapter_untouched` and the render
    above: no recording holds one, since it is reachable only by a race (`tests/scenario/NOT_RECORDED.md`,
    `contract_in_process_fault`), and no test drives `unlit run` to it. Closed by card `67fd98f3`.
71. `--isolation`, `--max-concurrent`, `--base-branch` and `--max-limit-wait` default to "not given", so the profile
    decides before the built-in default (`CN::test_the_flags_reach_settle_as_typed` row `defaults-not-given`); `am`'s
    typer defaults were `auto`, 4 (applied by the command), the derived branch and 0. None, by design.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `status_rows`, `status_payload`, `RUN_IDENTITY`, `control_view` | `unlit/modules/runstore/application/logic/status.py` |
| `_lease_fields` | `lease_fields` (public) in `application/logic/status.py` |
| `integrity_view` | split: the reading in `DbStatusReader` (`EventCheck`), the sentences in `integrity_view` |
| `status_for`, `_project_run` | `StatusService.status` + `DbStatusReader.read` |
| `resolve_repo_dir` | `StatusService` + `LocalRepoFolders.locate` (+ `LocalFiles.expand_user`) |
| `UnknownRunError`, `RepoDirError` | `unlit/modules/runstore/domain/errors.py` |
| `render`, `ok_envelope`, `error_envelope`, `EXIT_ERROR` | `engine_show`, `engine_fail`, `EXIT_ERROR` in `unlit/cli/terminal.py` |
| `HANDLED` (for `status`) | `RunstoreController.status`'s refused errors |
| `status` (the command) | `unlit/cli/commands/status.py` |
| `runs_for` | `RunsService.runs` + `DbRunsReader.read` + `runs_payload` (`application/logic/runs.py`) |
| `_runs_before` | `DbRunsReader` (the cursor: a run id of the scope, then `datetime.fromisoformat`) |
| `HANDLED` (for `runs`) | `RunstoreController.runs`'s refused errors (`CliError` added) |
| `runs` (the command) | `unlit/cli/commands/runs.py` |
| `CliError` | `unlit/modules/runstore/domain/errors.py` |
| `_event_line` | `event_line` in `application/logic/events.py` |
| `_check_event_values`, `_check_events_form`, `events_for`'s combination checks | `check_events_request` in `application/logic/events.py` |
| `events_for`, `escalations_for`, `_refuse_unknown_run` | `EventsService.events` + `DbEventsReader.read_run` / `read_escalations` + `events_payload` |
| `unknown_run` | `UnknownRunError(run_id, None)` (existing) |
| `HANDLED` (for `events`) | `RunstoreController.events`'s refused errors |
| `events` (the command) | `unlit/cli/commands/events.py` |
| `find_subtask`, `select_attempt`, `select_step_attempt`, `step_end_status`, `logs_payload`, `step_logs_payload`, `read_artifact`'s shaping | `unlit/modules/runstore/application/logic/logs.py` (`logs_payload` serves both; `artifact_paths` names the four artifacts) |
| `read_artifact`'s reading, `_read_log_bytes`, `paths.recorded_attempts`/`attempt_path` (for `logs`) | `LocalAttemptFiles` (`read_text`, `read_bytes`, `step_attempts`) |
| `LogsSelection` | `unlit/modules/runstore/domain/logs_selection.py`; `followed_path` is its `stdout_path` |
| `select_logs`, `logs_for`, `logs_follow_for`, `logs_end_status`, `_follow_logs` | `LogsService` (`show`, `follow`, its stream) + `DbLogsReader.run_tree` (`_project_run` for `logs`) + `attempt_end_status` |
| `_utf8_complete_length`, `_logs_hello` | `utf8_complete_length`, `logs_hello` (and `log_chunk`) in `application/logic/logs.py` |
| `WATCH_POLL_SECONDS`, `WATCH_MAX_POLLS`, `_watch_sleep` | `SleepingPolls`, `POLL_SECONDS` (`adapters/sleeping_polls.py`) behind the `Polls` port |
| `_emit_stream_line`, `_silence_stdout`, `_stream_logs`'s stderr line | `stream_line`, `silence_stdout`, `stream_fail` in `unlit/cli/terminal.py` |
| `_stream_logs` | the `logs` command's follow branch (`unlit/cli/commands/logs.py`) |
| `UnknownCardError`, `UnknownPhaseError`, `UnknownAttemptError` | `unlit/modules/runstore/domain/errors.py` |
| `verify_step.STDOUT_LOG`, `STDERR_LOG` | `STDOUT_LOG`, `STDERR_LOG` in `unlit/modules/runstore/domain/store_layout.py` |
| `HANDLED` (for `logs`) | `RunstoreController.logs`'s refused errors, before the stream and as its `LogsBroken` |
| `logs` (the command) | `unlit/cli/commands/logs.py` |
| `_check_watch_form`, `watch_for`'s value and `--from-now` checks | `check_watch_request` in `application/logic/watch.py` |
| `_watch_hello` | `watch_hello` in `application/logic/watch.py` |
| `_stream_watch`'s start choice | `start_cursor` in `application/logic/watch.py` |
| `_poll_watch`'s filter and `_event_line` | `watch_lines` in `application/logic/watch.py` |
| `_WatchCursor`, `_follow_watch`, `_stream_watch` | `WatchService.follow` and its stream |
| `watch_for` | `WatchService.show` |
| `_watch_start`, `_poll_watch`'s read, `_refuse_unknown_run` (for `watch`) | `DbWatchReader` (`start`, `poll`, `read`, `check_run`), behind `WatchReader` |
| `HANDLED` (for `watch`) | `RunstoreController.watch`'s refused errors, before the stream and as its `WatchBroken` |
| `watch` (the command) | `unlit/cli/commands/watch.py` |
| `_stream_watch`'s stderr line | `stream_fail("watch", …)` |
| `preflight_card` | `CardPreflightService.preflight` in `unlit/modules/runs/application/services/card_preflight_service.py` |
| `CardPreflight` | `unlit/modules/runs/domain/preflight.py` |
| `ParentlessCardError` | `unlit/modules/runs/domain/errors.py`, a `RuntimeError`; the envelope's `type` is still its class name |
| `WORKFLOW_NAME` (for a card run) | `CARD_WORKFLOW` in `unlit/modules/runs/domain/resume.py` |
| `refuse_claimed`, `_claimed_error` | `RunRecords.live_claim` (the read) and `ClaimedError` in `unlit/modules/runs/domain/errors.py` (the refusal and its text) (Finding 32) |
| `board.show` (as `preflight_card` calls it) | `RunsBoard.show` (Finding 35) |
| `run_lease`, `_run_is_live_error`, `RunIsLiveError` | `RunRecords.hold` (the lease and claims, refused with `LeaseHeldError` / `ClaimHeldError`), translated by `CardRunService.run` into `RunIsLiveError` / `ClaimedError` in `unlit/modules/runs/domain/errors.py` (Finding 33) |
| `card_outcome_comment` | `unlit/modules/runs/application/logic/card_outcome_comment.py` (Finding 34) |
| `card_run_status` | `unlit/modules/runs/application/logic/card_run_status.py` |
| `release_handed_off` | `RunRecords.release_handed_off`, called by `HandOffService.hand_off` (`test_orchestrate.md` Finding 46) |
| `run_detached_child` | `HandOffService.child` in `unlit/modules/runs/application/services/hand_off_service.py` |
| `hand_off_to_child` | `HandOffService.hand_off` |
| `detach_card` | `DetachRunService.card` in `unlit/modules/runs/application/services/detach_run_service.py`, over `CardRunService.recorded` and `.engine` |
| `run_card`, `recorded_card_run`, `run_card_engine`, `RecordedRun` | `CardRunService.run` in `unlit/modules/runs/application/services/card_run_service.py` (the recorded stage is the hold, its token what `RecordedRun` carried) |
| `drive_subtask`, `drive_subtask_async` | `SubtaskDriveService.drive` over `SubtaskWalker.walk_task`, synchronous (`test_orchestrate.md` Finding 33) |
| `RunnerFactory`, `runner_factory_for`, `default_runner_factory` | `DriverFactory` in `card_run_service.py`, given the recorded run row (`test_runs.md` Finding 5) |
| `already_done_entries` | `unlit/modules/runs/application/logic/already_done_entries.py` |
| `dry_run_payload` | `unlit/modules/runs/application/logic/dry_run_payload.py` |
| `board_prefix_of` | `unlit/modules/runs/application/logic/board_prefix_of.py` (Finding 38) |
| `dry_run_milestone`, `dry_run_story`, `dry_run_board` | `DryRunService.milestone`, `.story`, `.board` in `unlit/modules/runs/application/services/dry_run_service.py`, answered as `RunPreviewed` by `RunsController.run` |
| `orchestrate._local_branch_exists` (for the previews) | `WorkflowSteps.ref_exists(root, "refs/heads/<branch>")` |
| `request_control` | `RunstoreController.request_control` over `ControlService.request` and `DbControlRequests.request`, answered to `runs` through `RunRecords.request_control` (Finding 40) |
| `_controllable_lease`, `CONTROL_SUBSUMES`, `_record_control`'s rule, `_effective_command` | `ControlTarget.lease_for`, `CONTROL_SUBSUMES`, `ControlLife.covering`, `ControlLife.effective` in `unlit/modules/runstore/domain/control_request.py` |
| `_heartbeat_age` | `DeadRunError`'s text |
| `NotRunningError`, `DeadRunError`, `NotAcceptingError` | `unlit/modules/runstore/domain/errors.py` |
| `_control_message` and the payload | `control_payload` in `unlit/modules/runs/application/logic/control_payload.py` |
| `_control`, `pause`, `cancel` (the commands) | `unlit/cli/commands/pause.py`, `cancel.py` over `RunsController.pause` / `.cancel` |
| `reset_run` | `ResetService.reset` in `unlit/modules/runs/application/services/reset_service.py`, answered by `RunsController.reset` |
| `NotResettableError`, `_not_resettable_error` | `NotResettableError` in `unlit/modules/runs/domain/errors.py` |
| `_reset_live_error` | `ResetOfLiveRunError` in `unlit/modules/runs/domain/errors.py`, reported as `RunIsLiveError` |
| `_reset_message` and the payload | `reset_payload` in `unlit/modules/runs/application/logic/reset_payload.py` |
| `resolve_repo_dir` (for `reset`) | `RunRecords.locate` (Finding 44) |
| `store_leases.read_lease` + `control.lease_is_live` (for `reset`) | `RunRecords.live_lease` (Finding 44) |
| `Store.checkpoint_cards` | `RunRecords.checkpoint_cards` (Finding 44) |
| `run_lease` (for `reset`) | `RunRecords.hold(run_id, ())` |
| `HANDLED` (for `reset`) | `RunsController.reset`'s mapping |
| `reset` (the command) | `unlit/cli/commands/reset.py` |
| `checkpoint_resume_phase` | `unlit/modules/runs/application/logic/checkpoint_resume_phase.py` (the digest injected as `task_digest`) |
| `runtime_engine.kept_commands` (for the resume report) | `kept_suite` in `unlit/modules/runs/application/logic/kept_suite.py` |
| `kept from checkpoint` and `replaced in run record` (the warnings), and their `setdefault` | `kept_suite_warnings`, `replaced_suite_warning`, `with_trailing_warnings` in `unlit/modules/runs/application/logic/suite_warnings.py` |
| `resume_run`'s config copy | `resumed_run` in `unlit/modules/runs/application/logic/resumed_run.py` |
| `resume_run`'s canceled and workflow refusals | `refuse_canceled`, `refuse_unresumable_workflow` in `unlit/modules/runs/application/logic/resume_refusals.py` |
| `resume_run` | `ResumeService.resume` in `unlit/modules/runs/application/services/resume_service.py`, answered by `RunsController.resume` |
| `_resume_from_checkpoint` | `TaskResumeService.resume` in `unlit/modules/runs/application/services/task_resume_service.py` |
| `_resume_from_checkpoint`'s payload | `task_resume_payload` in `unlit/modules/runs/application/logic/task_resume_payload.py` |
| `launcher.resolve_isolation` (for `resume`) | `IsolationProbe.resolve`; its adapter over `harness`'s `ResolveIsolation` is not built (Finding 61) |
| `IsolationUnavailableError` (for `resume`) | `unlit/modules/runs/domain/errors.py` |
| `EXIT_ESCALATED` and the escalated exit | `EXIT_ESCALATED`, `engine_report` in `unlit/cli/terminal.py` |
| `resume` (the command) | `unlit/cli/commands/resume.py` |
| `HANDLED` (for `resume`) | `RunsController.resume`'s mapping |
| `verify_commands`, `AM_VERIFY_JSON` | `verify_commands`, `VERIFY_VARIABLE` (`UNLIT_VERIFY_JSON`) in `unlit/modules/runs/application/logic/verify_commands.py`; the variable is read by `Settings.from_env` and removed by `forget_verify_json` in `unlit/bootstrap/settings.py` |
| `parse_harness_timeouts`, `_harness_seconds`, `HARNESS_TIMEOUT_MIN`, `HARNESS_TIMEOUT_MAX` | `unlit/modules/runs/application/logic/harness_timeouts.py` |
| `_check_run_targets` | `check_run_targets` in `unlit/modules/runs/application/logic/run_targets.py` |
| `run_agent_phases`, `refuse_undispatchable_harness_phases` | `unlit/modules/runs/application/logic/run_agent_phases.py`, over an injected `AgentPhases` |
| `agent_phase_names` | `unlit/modules/workflow/application/logic/agent_phase_names.py` |
| `TASK_AGENT_PHASES`, `MILESTONE_AGENT_PHASES` | `AgentPhases.task`, `AgentPhases.milestone` in `unlit/modules/runs/domain/settings.py`, built by the composition root (Finding 62) |
| `typer.BadParameter` from the helpers | `RunFlagError` in `unlit/modules/runs/domain/errors.py`, answered as `RunFlagRefused` (Finding 66) |
| `run`'s flag checks before `HANDLED`, and its settings | `RunFlagsService.settle`, answered by `RunsController.settle` (`SettleRun` → `SettleResult`) |
| `RUN_EXAMPLES`, `run` (the command) | `unlit/cli/commands/run.py` |
| `HANDLED` (for `run`) | the refusal arms of `_render` in `unlit/cli/commands/run.py`; `LeaseLostError` caught by `run` and `resume` |
| `error_envelope` (a detached child's report) | `error_report` in `unlit/modules/runs/application/logic/report_text.py` |
| `add_argv_warnings` | `with_warnings` in `unlit/cli/terminal.py`, given `App.argv_warnings` |
| `main`, `entry` | `unlit/bootstrap/main.py`'s `main` (the argv guard through `harness`'s `ReexecNeutral`) |
| `resolve_base_branch` (for `run`) | `RunFlagsService.settle`, through `BaseBranchService` |
| `max_limit_wait_default` | `StartRun.max_limit_wait_hours`, threaded into each preflight's `RunConfig` |

## Tests

Abbreviations: `L` is `tests/modules/runstore/application/logic/test_status.py`;
`R` is `tests/modules/runstore/adapters/test_db_status_reader.py`; `I` is `tests/modules/runstore/application/test_status.py`;
`C` is `tests/cli/commands/test_status.py`; `T` is `tests/cli/test_terminal.py`; `X` is `tests/acceptance/test_status.py`;
`F` is `tests/modules/runstore/adapters/test_local_repo_folders.py`; `ER` is `tests/modules/runstore/domain/test_errors.py`;
`D` is `tests/modules/runstore/adapters/test_runs_database.py`. For `runs`: `LR` is
`tests/modules/runstore/application/logic/test_runs.py`; `RR` is `tests/modules/runstore/adapters/test_db_runs_reader.py`;
`IR` is `tests/modules/runstore/application/test_runs.py`; `CR` is `tests/cli/commands/test_runs.py`; `XR` is
`tests/acceptance/test_runs.py`.
For `events`: `LE` is `tests/modules/runstore/application/logic/test_events.py`; `RE` is
`tests/modules/runstore/adapters/test_db_events_reader.py`; `IE` is `tests/modules/runstore/application/test_events.py`;
`CE` is `tests/cli/commands/test_events.py`; `XE` is `tests/acceptance/test_events.py`.
For `logs`: `DL` is `tests/modules/runstore/domain/test_errors.py`; `LL` is
`tests/modules/runstore/application/logic/test_logs.py`; `RL` is `tests/modules/runstore/adapters/test_db_logs_reader.py`;
`FL` is `tests/modules/runstore/adapters/test_local_attempt_files.py`; `PL` is
`tests/modules/runstore/adapters/test_sleeping_polls.py`; `IL` is `tests/modules/runstore/application/test_logs.py`;
`TL` is `tests/cli/test_terminal.py`; `CL` is `tests/cli/commands/test_logs.py`; `XL` is `tests/acceptance/test_logs.py`.

For `watch`: `LW` is `tests/modules/runstore/application/logic/test_watch.py`; `RW` is
`tests/modules/runstore/adapters/test_db_watch_reader.py`; `IW` is `tests/modules/runstore/application/test_watch.py`;
`CW` is `tests/cli/commands/test_watch.py`; `XW` is `tests/acceptance/test_watch.py`.
For `resume`: `SR` is `tests/modules/runs/application/logic/test_resume_selection.py`.
For the card preflight: `CF` is `tests/modules/runs/application/services/test_card_preflight_service.py`; `RB` is
`tests/modules/runs/application/ports/test_runs_board.py`; `DE` is `tests/modules/runs/domain/test_errors.py`; `DP` is
`tests/modules/runs/domain/test_preflight.py`.

For the card run: `KR` is `tests/modules/runs/application/services/test_card_run_service.py`; `KD` is
`tests/modules/runs/application/services/test_subtask_drive_service.py`; `KS` is
`tests/modules/runs/application/logic/test_card_run_status.py`; `KC` is
`tests/modules/runs/application/logic/test_card_outcome_comment.py`; `DC` is `tests/modules/runs/domain/test_claims.py`;
`DS` is `tests/modules/runs/domain/test_steps.py`; `PR` is `tests/modules/runs/application/ports/test_run_records.py`;
`PW` is `tests/modules/runs/application/ports/test_subtask_walker.py`.

For the detached runs: `HO` is `tests/modules/runs/application/services/test_hand_off_service.py`; `DX` is
`tests/modules/runs/application/services/test_detach_run_service.py`; `RN` is
`tests/modules/runs/application/test_run.py`.

For the dry runs: `AD` is `tests/modules/runs/application/logic/test_already_done_entries.py`; `PY` is
`tests/modules/runs/application/logic/test_dry_run_payload.py`; `BX` is
`tests/modules/runs/application/logic/test_board_prefix_of.py`; `PD` is
`tests/modules/runs/application/logic/test_dry_run_plan.py`; `BF` is
`tests/modules/runs/application/services/test_board_preflight_service.py`; `DY` is
`tests/modules/runs/application/services/test_dry_run_service.py`.

For pause and cancel: `QD` is `tests/modules/runstore/domain/test_control_request.py`; `QA` is
`tests/modules/runstore/adapters/test_db_control_requests.py`; `QI` is
`tests/modules/runstore/application/test_request_control.py`; `QL` is
`tests/modules/runs/application/logic/test_control_payload.py`; `QP` is `tests/modules/runs/application/test_pause.py`;
`QC` is `tests/modules/runs/application/test_cancel.py`; `CP` is `tests/cli/commands/test_pause.py`; `CC` is
`tests/cli/commands/test_cancel.py`.

For reset: `ZL` is `tests/modules/runs/application/logic/test_reset_payload.py`; `ZS` is
`tests/modules/runs/application/services/test_reset_service.py`; `ZC` is `tests/modules/runs/application/test_reset.py`;
`CZ` is `tests/cli/commands/test_reset.py`; `ZK` is `tests/modules/runstore/adapters/test_db_checkpoints.py`; `ZE` is
`tests/modules/runstore/domain/test_lease_row.py`.

For resume: `VP` is `tests/modules/runs/application/logic/test_checkpoint_resume_phase.py`; `VK` is
`tests/modules/runs/application/logic/test_kept_suite.py`; `VW` is `tests/modules/runs/application/logic/test_suite_warnings.py`;
`VR` is `tests/modules/runs/application/logic/test_resumed_run.py`; `VF` is
`tests/modules/runs/application/logic/test_resume_refusals.py`; `VY` is
`tests/modules/runs/application/logic/test_task_resume_payload.py`; `VQ` is `tests/modules/runs/application/ports/test_isolation_probe.py`;
`VT` is `tests/modules/runs/application/services/test_task_resume_service.py`; `VS` is
`tests/modules/runs/application/services/test_resume_service.py`; `VC` is `tests/modules/runs/application/test_resume.py`;
`CV` is `tests/cli/commands/test_resume.py`; `MN` is `tests/modules/runs/application/services/test_milestone_run_service.py`;
`MP` is `tests/modules/runs/application/services/test_milestone_preflight_service.py`; `WS` is
`tests/modules/workflow/application/test_walk_subtask.py`.

For run's flags and settings: `HT` is `tests/modules/runs/application/logic/test_harness_timeouts.py`; `VE` is
`tests/modules/runs/application/logic/test_verify_commands.py`; `TG` is
`tests/modules/runs/application/logic/test_run_targets.py`; `AP` is
`tests/modules/runs/application/logic/test_run_agent_phases.py`; `AN` is
`tests/modules/workflow/application/logic/test_agent_phase_names.py`; `FS` is
`tests/modules/runs/application/services/test_run_flags_service.py`; `SE` is
`tests/modules/runs/application/test_settle.py`; `BS` is `tests/acceptance/test_settings.py`.
For the `run` command: `CN` is `tests/cli/commands/test_run.py`; `XA` is `tests/acceptance/test_app.py`; `RT` is
`tests/modules/runs/application/logic/test_report_text.py`; `PB` is `tests/modules/runstore/domain/test_published.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_render_is_one_line_of_json_by_default:82` | reshaped | `T::test_engine_show_prints_am_s_envelope` | row `compact`; `render` is `engine_show` |
| `test_render_indents_under_pretty:88` | reshaped | `T::test_engine_show_prints_am_s_envelope` | row `indented` |
| `test_ok_envelope_matches_brds_shape:94` | reshaped | `T::test_engine_show_prints_am_s_envelope` | `{"ok": true, "data"}` as `engine_show` prints it |
| `test_error_envelope_carries_the_exception_class_name_and_message:98` | reshaped | `T::test_engine_fail_prints_the_error_envelope_and_exits_with_3`, `I::test_status` | the class name is `StatusRefused.kind` (rows `store-schema`, `store-busy`, `corrupt-journal`, `validation`) |
| `test_render_survives_a_path_in_the_payload:106` | reshaped | `T::test_engine_show_prints_am_s_envelope` | a `Path` and a `datetime` as `str()` |
| `test_mint_run_id_is_the_timestamp_and_the_cards_short_id:113` | reshaped | `tests/modules/runs/application/logic/test_run_id.py::test_mint_run_id_is_the_utc_timestamp_dash_the_short_id` | `mint_run_id` is `runs`' logic (card `7cccc24d`) |
| `test_mint_run_id_refuses_something_that_is_not_a_card_id:121` | reshaped | `tests/modules/runs/application/logic/test_run_id.py::test_mint_run_id_refuses_what_is_not_a_card_id` | the exact message |
| `test_worktree_for_is_absolute_and_under_dot_claude_worktrees:126` | reshaped | `tests/modules/runs/application/logic/test_worktree_path.py::test_worktree_for_splits_the_branch_into_path_segments` | rows `nested`, `flat`, `deep`, each asserting `is_absolute()` |
| `test_resolve_repo_dir_returns_an_absolute_path:132` | reshaped | `F::test_locate_names_the_real_folder_and_whether_it_is_one` | rows `absolute`, `relative`, `home`, `dotdot`, `symlink` |
| `test_resolve_repo_dir_refuses_a_path_that_is_not_a_directory:141` | reshaped | `F::test_locate_names_the_real_folder_and_whether_it_is_one`, `ER::test_unknown_run_and_repo_dir_messages`, `I::test_status` | rows `missing`, `file`; row `repo-dir`; rows `repo-dir-missing`, `repo-dir-is-a-file` |
| `test_status_rows_are_one_row_per_attempt_in_tree_order:173` | reshaped | `L::test_status_rows_follow_the_tree` | row `one-per-attempt-in-tree-order`; a hand-written tree dict for the `Run` |
| `test_status_rows_show_a_phase_that_has_no_attempts_yet:257` | reshaped | `L::test_status_rows_follow_the_tree` | row `phase-without-attempts` |
| `test_status_rows_of_a_run_with_no_stories_are_empty:296` | reshaped | `L::test_status_rows_follow_the_tree` | row `no-stories` |
| `test_the_status_payload_survives_render_with_its_paths:300` | reshaped | `L::test_the_payload_has_eight_keys_and_survives_json_with_its_paths` | `json.dumps(..., default=str)` for `render` |
| `test_the_status_header_is_the_runs_identity_plus_story_id_and_not_its_config:350` | reshaped | `L::test_the_header_is_the_runs_identity_plus_story_id` | row `card-run` |
| `test_the_status_header_of_a_story_run_carries_its_story_id_through_render:365` | reshaped | `L::test_the_header_is_the_runs_identity_plus_story_id`, `I::test_status` | row `story-run`; row `story-run` |
| `test_the_status_payload_shows_a_recorded_isolation_warning_at_the_top_level:383` | reshaped | `L::test_warnings_list_a_recorded_isolation_warning_or_are_empty` | row `recorded` |
| `test_the_status_payload_of_a_run_without_a_warning_has_empty_warnings:396` | reshaped | `L::test_warnings_list_a_recorded_isolation_warning_or_are_empty` | row `none` |
| `test_find_subtask_looks_past_the_first_story:420` | reshaped | `LL::test_find_subtask` | row `owning-story`; brought over with `logs` (milestone 2), not `resume` |
| `test_find_subtask_returns_none_for_a_card_that_is_not_in_the_tree:439` | reshaped | `LL::test_find_subtask` | row `absent`; brought over with `logs` (milestone 2), not `resume` |
| `test_find_subtask_takes_the_first_match_when_a_card_id_is_duplicated:445` | reshaped | `LL::test_find_subtask` | row `first-match`; brought over with `logs` (milestone 2), not `resume` |
| `test_not_resumable_is_a_cli_error_and_rides_the_handled_tuple:461` | reshaped | `CV::test_resume_renders_the_controllers_answer` | row `refused`: the envelope type is the refusal's class name, `NotResumableError` |
| `test_select_resumable_returns_the_single_started_subtask:468` | reshaped | `SR::test_select_resumable_returns_the_one_subtask_in_flight` | row `started-after-a-done-story` |
| `test_select_resumable_refuses_a_run_with_nothing_in_flight:479` | reshaped | `SR::test_select_resumable_refuses_a_run_with_nothing_in_flight` | row `done`; `unlit status` (`test_runs.md` Finding 9) |
| `test_select_resumable_refuses_an_escalated_subtask_by_name:493` | reshaped | `SR::test_select_resumable_refuses_a_run_with_nothing_in_flight` | row `escalated`; the refusal holds only for a run with neither a suite nor the opt-out ([deviation](../engine-deviations.md#an-escalated-card-run-is-resumed)) |
| `test_select_resumable_refuses_more_than_one_subtask_in_flight:506` | reshaped | `SR::test_select_resumable_refuses_more_than_one_subtask_in_flight` | row `two-started-in-one-story` |
| `test_orphan_attempts_are_exactly_the_ones_recorded_started:539` | reshaped | `SR::test_orphan_attempts_are_exactly_the_attempts_recorded_started` | row `am-shape` |
| `test_select_attempt_defaults_to_the_last_phase_with_attempts_and_its_highest_n:572` | reshaped | `LL::test_select_attempt` | row `latest-of-last-phase-with-attempts`; brought over with `logs` (milestone 2), not `resume` |
| `test_select_attempt_skips_a_trailing_phase_that_has_no_attempts:594` | reshaped | `LL::test_select_attempt` | row `latest-of-last-phase-with-attempts` (its trailing `review` has none); brought over with `logs` |
| `test_an_explicit_phase_wins_over_a_later_phase_that_also_has_attempts:630` | reshaped | `LL::test_select_attempt` | row `explicit-phase-over-a-later-one`; brought over with `logs` |
| `test_an_explicit_attempt_selects_that_n_and_not_the_highest:637` | reshaped | `LL::test_select_attempt` | row `phase-and-attempt`; brought over with `logs` |
| `test_an_unknown_phase_name_is_refused_and_names_the_phases_that_exist:645` | reshaped | `LL::test_select_attempt` | row `unknown-phase`; brought over with `logs` |
| `test_an_unknown_attempt_number_is_refused_and_names_the_attempts_that_exist:655` | reshaped | `LL::test_select_attempt` | row `unknown-attempt`; brought over with `logs` |
| `test_an_empty_list_in_a_refusal_reads_as_none_rather_than_a_dangling_colon:665` | reshaped | `LL::test_select_attempt` | rows `unknown-phase-no-phases`, `unknown-attempt-none-recorded`; brought over with `logs` |
| `test_an_explicit_phase_with_no_attempts_is_the_attempt_refusal:683` | reshaped | `LL::test_select_attempt` | row `phase-without-attempts`; brought over with `logs` |
| `test_the_default_attempt_is_the_highest_n_not_the_last_recorded:706` | reshaped | `LL::test_select_attempt` | row `default-is-the-highest-n`; brought over with `logs` |
| `test_a_card_with_no_attempts_at_all_is_the_attempt_refusal:727` | reshaped | `LL::test_select_attempt` | row `no-attempt-at-all`; brought over with `logs` |
| `test_a_non_positive_attempt_number_is_refused_rather_than_defaulting:747` | reshaped | `LL::test_select_attempt` | rows `attempt-zero`, `attempt-negative`; brought over with `logs` |
| `test_the_payload_names_the_story_that_actually_owns_the_card:780` | reshaped | `LL::test_find_subtask`, `LL::test_logs_payload` | row `owning-story`; `story_id` comes from the selection |
| `test_the_payload_reads_the_three_artifacts_off_disk:798` | reshaped | `LL::test_logs_payload`, `FL::test_read_text` | row `agent`; row `present` |
| `test_a_missing_file_and_a_null_path_are_both_absent_not_a_refusal:821` | reshaped | `LL::test_logs_payload`, `FL::test_read_text` | rows `agent-stdout-absent`, `null-path-is-absent`; row `missing` |
| `test_an_empty_artifact_is_present_with_empty_text:838` | reshaped | `LL::test_logs_payload`, `FL::test_read_text` | row `empty-text-is-present`; row `empty` |
| `test_a_recorded_path_that_names_a_directory_reads_as_absent:853` | reshaped | `FL::test_read_text` | row `a-folder` |
| `test_an_unreadable_artifact_reads_as_absent_rather_than_raising:867` | reshaped | `FL::test_read_text` | row `unreadable` (mode `000`, as `am` makes it); row `a-dead-link` |
| `test_a_result_json_that_is_not_valid_json_comes_back_as_raw_text:881` | reshaped | `FL::test_read_text` | row `bad-json-is-raw` |
| `test_undecodable_bytes_in_an_artifact_are_replaced_not_raised:892` | reshaped | `FL::test_read_text` | row `bad-utf8-replaced` |
| `test_the_logs_payload_survives_render_with_its_paths_and_newlines:905` | reshaped | `LL::test_the_logs_payload_survives_the_engine_text`, `CL::test_logs_renders_the_controllers_answer` | row `shown` |
| `test_the_dry_run_payload_lists_remaining_subtasks_on_full_list_bases:955` | moved | `PY::test_the_payload_lists_remaining_subtasks_on_full_list_bases` | |
| `test_the_dry_run_payload_keeps_census_order_across_and_within_levels:1018` | moved | `PY::test_the_payload_keeps_census_order_across_and_within_levels` | |
| `test_the_dry_run_checks_for_blocker_cycles_before_any_geometry:1035` | moved | `PY::test_a_blocker_cycle_is_refused_before_any_geometry` | |
| `test_the_dry_run_roots_a_story_with_two_in_milestone_blockers_on_a_merged_base:1047` | moved | `PY::test_a_story_with_two_in_milestone_blockers_roots_on_a_merged_base` | `cli.render` round trip → `json` round trip |
| `test_a_milestone_with_nothing_left_has_no_levels_and_lists_every_story_as_done:1079` | moved | `PY::test_a_milestone_with_nothing_left_has_no_levels_and_lists_every_story_as_done` | |
| `test_the_dry_run_payload_plans_integrate_over_every_story_in_integrate_order:1113` | moved | `PY::test_integrate_covers_every_story_in_integrate_order` | |
| `test_the_dry_run_payload_reports_the_bound_and_each_levels_concurrency:1150` | moved | `PY::test_the_payload_reports_the_bound_and_each_levels_concurrency` | |
| `test_the_dry_run_payload_defaults_to_four_lanes:1168` | moved | `PY::test_the_payload_defaults_to_four_lanes` | |
| `test_the_dry_run_payload_keeps_every_key_order:1175` | moved | `PY::test_the_payload_keeps_every_key_order` | |
| `test_the_dry_run_payload_accepts_a_one_shot_iterator:1209` | moved | `PY::test_the_payload_accepts_a_one_shot_iterator` | |
| `test_an_empty_census_gives_an_empty_dry_run_payload:1229` | moved | `PY::test_an_empty_census_gives_an_empty_payload` | |
| `test_a_blocker_outside_the_milestone_roots_the_story_on_the_base_branch:1245` | moved | `PY::test_a_blocker_outside_the_milestone_roots_the_story_on_the_base_branch` | |
| `test_run_card_drives_the_task_workflow_to_done:1378` | reshaped | `KR::test_a_card_run_ends` | row `done`: the run, story and subtask rows end `done` and the payload says so; the walk itself is `WorkflowSubtaskWalker`'s, run end to end by `tests/scenario/test_bootstrap_card_run.py::test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring` |
| `test_run_card_really_moves_the_card_on_the_board:1395` | left | | the card's board status is written by the walk's steps in `workflow`; end to end it is the replay's, `one_card_run` |
| `test_run_card_derives_its_branch_and_worktree_from_dag:1415` | reshaped | `KR::test_a_card_run_ends`, `CF::test_a_card_run_returns_the_run_it_would_record_and_writes_nothing` | row `done`: the payload's branch and worktree are the ones the preflight derived |
| `test_a_relative_repo_dir_still_produces_an_absolute_worktree:1435` | left | | the `run` command resolves `--repo-dir` (story S8); the service takes an absolute root, `CF::test_a_relative_root_is_refused_before_the_board_is_asked` |
| `test_run_card_hands_the_engine_the_gate_parameters_task_yaml_binds:1451` | reshaped | `KD::test_the_drive_walks_task_with_the_gate_parameters` | rows `with-suite`, `opted-out` |
| `test_drive_subtask_drives_two_subtasks_under_one_store_and_run:1472` | reshaped | `KD::test_two_subtasks_each_walk_their_own_row_and_card` | one service over one walker bound to one run |
| `test_drive_subtask_async_hands_a_triggered_stop_to_the_engine:1552` | reshaped | `KD::test_the_stop_handed_to_the_walk_is_the_one_given` | row `triggered` |
| `test_drive_subtask_walks_task_with_the_same_arguments:1678` | reshaped | `KD::test_the_drive_walks_task_with_the_gate_parameters` | the keyword arguments of the `task` walk, the whole journal entry |
| `test_the_drivers_take_a_stop_signal_and_no_other_stop:1738` | reshaped | `KD::test_the_stop_handed_to_the_walk_is_the_one_given` | the walk's only stop is the `StopSignal` given, the same object |
| `test_drive_subtask_async_runs_inside_a_running_loop:1756` | left | | there is no async drive and no `asyncio.run` form: the drive is synchronous and lanes run it on worker threads (`test_orchestrate.md` Finding 33); none, by design |
| `test_drive_subtask_async_hands_stop_to_the_engine:1807` | reshaped | `KD::test_the_stop_handed_to_the_walk_is_the_one_given` | row `untriggered` |
| `test_drive_subtask_async_hands_stop_and_resume_from_together:1857` | reshaped | `KD::test_a_checkpoint_reaches_the_walk_beside_the_stop` | row `checkpoint` |
| `test_two_async_drives_on_one_loop_each_hand_their_own_stop:1881` | reshaped | `KD::test_two_drives_each_hand_their_own_stop` | two synchronous drives, no event loop |
| `test_drive_subtask_async_lets_an_engine_error_out:1909` | reshaped | `KD::test_a_walk_failure_propagates_as_the_same_object` | rows `checkpoint-mismatch`, `walk-refused`: the real walker's errors come out of the drive; an arbitrary engine exception has no edge that raises it through the real walker |
| `test_drive_subtask_inside_a_running_loop_still_raises:1931` | left | | there is no async drive and no `asyncio.run` form: the drive is synchronous and lanes run it on worker threads (`test_orchestrate.md` Finding 33); none, by design |
| `test_the_command_prints_an_ok_envelope_and_exits_zero:1981` | reshaped | `CN::test_an_ok_answer_is_printed_unchanged_and_exits_by_its_target` | row `card-done` |
| `test_an_escalated_subtask_is_ok_true_and_exit_one:1993` | reshaped | `CN::test_an_ok_answer_is_printed_unchanged_and_exits_by_its_target` | row `card-escalated` |
| `test_a_failed_best_effort_board_phase_shows_up_in_warnings:2015` | reshaped | `KR::test_the_warnings_are_a_new_list_the_drive_s_first`, `CN::test_an_ok_answer_is_printed_unchanged_and_exits_by_its_target` | the warnings are the report's own; the command prints the payload unchanged |
| `test_the_runners_own_warnings_join_the_summarys_in_the_payload:2036` | reshaped | `KR::test_the_warnings_are_a_new_list_the_drive_s_first`, `CN::test_an_ok_answer_is_printed_unchanged_and_exits_by_its_target` | the warnings are the report's own; the command prints the payload unchanged |
| `test_the_run_id_is_minted_from_the_clock_the_caller_injected:2069` | reshaped | `KR::test_a_done_run_is_held_recorded_driven_and_released_in_order`, `RN::test_run` | row `a clean card run is reported`: the run id is minted from the clock |
| `test_the_run_story_and_subtask_rows_land_in_the_machine_db:2092` | reshaped | `KR::test_a_done_run_is_held_recorded_driven_and_released_in_order`, `KR::test_recorded_holds_then_records_started_and_yields_the_token`, `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[one_card_run]` | the rows are written through `RunRecords` over `FakeRunRecords`; the replay compares them over the real store |
| `test_no_run_artifact_is_written_inside_the_repository:2123` | left |  | a run's rows live in the run store and nowhere in the repository: no `unlit` code writes a run artifact there, and no test lists the repository's files after a run |
| `test_the_events_open_with_the_run_story_and_subtask_lines:2147` | reshaped | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[one_card_run]` | the recording's events open `lease_acquired`, `run_upsert`, `story_upsert`, `subtask_upsert`, and the replay compares them |
| `test_the_rows_exist_even_when_the_first_agent_phase_blows_up:2165` | reshaped | `KR::test_a_drive_that_raises_releases_the_hold_and_writes_no_outcome`, `KR::test_recorded_holds_then_records_started_and_yields_the_token` | the run, story and subtask rows are recorded before the drive starts |
| `test_an_unknown_card_is_an_envelope_with_brds_own_message:2198` | reshaped | `CF::test_a_board_refusal_leaves_nothing_behind`, `CN::test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning` | row `board-failed`: an unknown card is the board's refusal, rendered as the envelope |
| `test_a_parentless_card_is_refused_before_a_run_exists:2211` | reshaped | `RN::test_run`, `CN::test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning` | row `a card with no parent` of `RN`; row `parentless-card` of `CN` |
| `test_a_failing_parent_lookup_is_an_envelope_and_leaves_no_run_directory:2223` | reshaped | `RN::test_run`, `CN::test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning` | row `a board that is down` of `RN`; row `board-failed` of `CN` |
| `test_a_repo_dir_that_is_not_a_directory_is_an_envelope:2245` | reshaped | `SE::test_settle`, `CN::test_a_settle_refusal_is_an_envelope_at_exit_3_and_run_is_not_called` | rows `repo-dir` and `repo-dir` |
| `test_a_card_id_that_is_not_a_uuid_is_an_envelope_not_a_traceback:2267` | reshaped | `CF::test_a_board_refusal_leaves_nothing_behind`, `CN::test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning` | an id the board does not know is the board's refusal, rendered as the envelope, never a traceback; row `board-failed` |
| `test_an_engine_error_escaping_the_walk_reaches_the_operator:2292` | reshaped | `RN::test_run`, `CN::test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning` | row `a card walk whose task edits do not resolve` of `RN`; row `walk-failed` of `CN` |
| `test_no_harness_is_ever_launched:2311` | left |  | no harness runs under `CN`, which drives a mock controller; a launch is `workflow`'s |
| `test_allow_no_verification_flips_the_gate_the_cli_supplies_arguments_for:2333` | reshaped | `CN::test_the_settled_values_reach_run`, `KD::test_the_drive_walks_task_with_the_gate_parameters` | row `opt-out` |
| `test_repeated_verify_options_reach_run_card_in_command_line_order:2403` | reshaped | `CN::test_the_flags_reach_settle_as_typed` | row `verify-repeated-in-order` |
| `test_no_verify_option_means_an_empty_command_list_not_none:2428` | reshaped | `CN::test_the_flags_reach_settle_as_typed` | row `defaults-not-given`: no `--verify` is an empty tuple |
| `test_a_verify_value_is_passed_through_verbatim_including_spaces_and_empties:2446` | reshaped | `CN::test_the_flags_reach_settle_as_typed` | row `verify-verbatim-and-empty` |
| `test_verify_values_reach_the_gate_context_through_the_real_run_card:2474` | reshaped | `KD::test_the_drive_walks_task_with_the_gate_parameters`, `SE::test_settle` | row `from-env-hostile`: the values reach the gate verbatim |
| `test_run_without_branch_prefix_is_a_usage_error_not_an_envelope:2503` | reshaped | `CN::test_a_flag_refusal_is_a_usage_error_and_run_is_not_called`, `TG::test_a_bad_combination_of_targets_is_refused` | row `missing-prefix` |
| `test_the_branch_prefix_the_operator_gave_lands_in_the_payloads_branch:2532` | reshaped | `CN::test_the_settled_values_reach_run`, `CF::test_a_card_run_returns_the_run_it_would_record_and_writes_nothing` | row `card`: the prefix reaches `RunCard` |
| `test_the_run_success_envelope_keys_are_frozen:2562` | reshaped | `CN::test_an_ok_answer_is_printed_unchanged_and_exits_by_its_target`, `KR::test_a_card_run_ends` | the payload's frozen keys are printed unchanged |
| `test_the_milestone_dry_run_stacks_each_story_on_the_previous_ones_tip:2728` | reshaped | `DY::test_a_milestone_preview_stacks_each_story_on_the_previous_ones_tip`, `RN::test_run` | CLI and real `brd`/git → the service over the wired program; "writes nothing" → every row of the databases and the refs the same before and after, no `git` run; row `a milestone is previewed` |
| `test_done_work_is_already_done_and_still_anchors_the_stack:2776` | reshaped | `DY::test_done_work_is_already_done_and_still_anchors_the_stack` | CLI and real `brd`/git → the service over the wired program; "writes nothing" → every row of the databases and the refs the same before and after, no `git` run |
| `test_the_milestone_dry_run_shows_the_integrate_plan_and_writes_nothing:2821` | reshaped | `DY::test_a_milestone_preview_shows_the_integrate_plan_over_every_story` | CLI and real `brd`/git → the service over the wired program; "writes nothing" → every row of the databases and the refs the same before and after, no `git` run |
| `test_a_title_substring_names_the_same_milestone_as_its_id:2855` | reshaped | `DY::test_a_title_piece_names_the_same_milestone_as_its_id` | CLI and real `brd`/git → the service over the wired program |
| `test_the_milestone_dry_run_echoes_the_lane_bound_and_writes_nothing:2870` | reshaped | `DY::test_a_milestone_preview_echoes_its_bound` | row `4`; the default 4 is the profile's (card 03.5.8.4) |
| `test_a_milestone_dry_run_passes_the_lane_bound_to_the_preview:2891` | reshaped | `DY::test_a_milestone_preview_echoes_its_bound` | row `3`; the default 4 is the profile's (card 03.5.8.4) |
| `test_a_story_cycle_from_the_board_is_an_envelope_naming_both_stories:2934` | reshaped | `DY::test_a_milestone_preview_refusal_reads_and_writes_nothing` | row `sibling-cycle` |
| `test_a_story_cycle_in_the_census_is_named_as_a_trail_by_the_dag_check:2980` | reshaped | `PY::test_a_blocker_cycle_is_refused_before_any_geometry`, `RN::test_run` | row `stories that block each other`; through the board a sibling cycle is `CensusOrderError`, the trail is the payload's |
| `test_a_story_blocked_by_two_stories_dry_runs_on_a_merged_base:3005` | reshaped | `DY::test_a_story_blocked_by_two_stories_previews_on_a_merged_base` | CLI and real `brd`/git → the service over the wired program; "writes nothing" → every row of the databases and the refs the same before and after, no `git` run |
| `test_an_unknown_milestone_is_an_envelope:3041` | reshaped | `DY::test_a_milestone_preview_refusal_reads_and_writes_nothing` | row `unknown-milestone` |
| `test_a_milestone_dry_run_with_a_missing_repo_dir_is_an_envelope:3050` | reshaped | `SE::test_settle`, `CN::test_a_settle_refusal_is_an_envelope_at_exit_3_and_run_is_not_called` | row `repo-dir`: a `SettleRefused` never calls `Run`, so nothing is opened |
| `test_a_milestone_dry_run_outside_a_brd_project_is_a_board_error:3061` | reshaped | `CN::test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning`, `CN::test_a_settle_refusal_is_an_envelope_at_exit_3_and_run_is_not_called` | rows `board-failed` and `profile` |
| `test_bad_run_targets_are_usage_errors_that_start_nothing:3093` | reshaped | `CN::test_a_flag_refusal_is_a_usage_error_and_run_is_not_called`, `TG::test_a_bad_combination_of_targets_is_refused` | rows `no-target`, `two-targets`, `detach-with-dry-run` |
| `test_a_milestone_run_calls_run_milestone_once_with_the_run_options:3195` | reshaped | `CN::test_the_settled_values_reach_run` | rows `milestone-default-bound`, `every-settled-value` |
| `test_an_explicit_max_concurrent_reaches_run_milestone:3234` | reshaped | `CN::test_the_flags_reach_settle_as_typed`, `CN::test_the_settled_values_reach_run` | row `max-concurrent`; row `every-settled-value` |
| `test_the_cli_default_lane_count_is_the_models_default:3249` | reshaped | `CN::test_the_settled_values_reach_run`, `FS::test_with_a_silent_profile_the_defaults_apply` | row `milestone-default-bound` |
| `test_a_milestone_run_without_verify_passes_an_empty_list_and_no_opt_out:3256` | reshaped | `CN::test_the_settled_values_reach_run` | row `milestone-default-bound`: an empty suite and no opt-out |
| `test_an_escalated_milestone_exits_one_with_an_ok_envelope:3272` | reshaped | `CN::test_an_ok_answer_is_printed_unchanged_and_exits_by_its_target` | row `milestone-escalated` |
| `test_an_integrate_escalation_exits_one_with_an_ok_envelope:3284` | reshaped | `CN::test_an_ok_answer_is_printed_unchanged_and_exits_by_its_target` | row `milestone-escalated`: an integrate escalation is the report's `escalated` |
| `test_a_handled_error_from_a_milestone_run_is_an_envelope:3310` | reshaped | `CN::test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning` | the refusal rows |
| `test_an_unhandled_error_from_a_milestone_run_crashes_loudly:3321` | reshaped | `CN::test_a_runtime_error_from_run_is_not_caught` |  |
| `test_board_prefix_of_without_a_prefix_is_the_milestones_own_stem:3336` | moved | `BX::test_without_a_prefix_it_is_the_milestones_own_stem` | |
| `test_board_prefix_of_with_a_prefix_joins_it_to_the_stem_and_never_reuses_it_verbatim:3344` | moved | `BX::test_a_given_prefix_is_joined_to_the_stem_and_never_used_verbatim` | |
| `test_board_prefix_of_ignores_status_so_a_finished_milestone_keeps_its_prefix:3354` | moved | `BX::test_status_is_ignored_so_a_finished_milestone_keeps_its_prefix` | |
| `test_check_run_targets_words_each_board_refusal_like_the_card_milestone_conflict:3430` | moved | `TG::test_a_bad_combination_of_targets_is_refused` | rows `board-and-card`, `board-and-milestone`, `no-target`, `no-prefix-milestone`, `no-prefix-card`, `empty-board-prefix`, `blank-board-prefix`, `max-concurrent-with-card`, `max-concurrent-zero-board`; the hint is `RunFlagError.option` |
| `test_check_run_targets_accepts_board_with_or_without_a_prefix_and_with_dry_run:3450` | moved | `TG::test_an_accepted_combination_passes` | rows `board`, `board-with-prefix-and-bound`, `board-dry-run` |
| `test_bad_board_targets_are_usage_errors_that_start_nothing:3482` | reshaped | `CN::test_a_flag_refusal_is_a_usage_error_and_run_is_not_called`, `TG::test_a_bad_combination_of_targets_is_refused` | rows `no-target`, `two-targets` |
| `test_the_board_dry_run_previews_every_open_milestone_by_level_and_writes_nothing:3575` | reshaped | `DY::test_a_board_preview_shows_every_open_milestone_by_level` | CLI and real `brd`/git → the service over the wired program; "writes nothing" → every row of the databases and the refs the same before and after, no `git` run |
| `test_the_board_dry_run_derives_prefixes_from_a_given_prefix_and_drops_done_milestones:3681` | reshaped | `DY::test_a_board_preview_derives_prefixes_from_a_given_prefix_and_drops_done_milestones` | CLI and real `brd`/git → the service over the wired program; "writes nothing" → every row of the databases and the refs the same before and after, no `git` run but the lookup of the done blocker's integrate branch |
| `test_an_empty_board_dry_runs_to_no_levels_and_exits_zero:3735` | reshaped | `DY::test_an_empty_board_previews_no_levels` | the exit code is the `run` command's |
| `test_the_board_dry_run_data_has_exactly_its_keys_and_no_ok_or_run_id:3750` | reshaped | `DY::test_a_board_preview_shows_every_open_milestone_by_level` | the key lists and `keys_anywhere` |
| `test_the_board_dry_run_puts_independent_milestones_on_the_base_branch:3788` | reshaped | `DY::test_independent_milestones_preview_on_the_base_branch` | CLI and real `brd`/git → the service over the wired program; "writes nothing" → every row of the databases and the refs the same before and after, no `git` run |
| `test_the_board_dry_run_stacks_a_milestone_on_its_open_blockers_integrate_branch:3826` | reshaped | `DY::test_a_milestone_previews_on_its_open_blockers_integrate_branch` | rows `derived-prefix`, `given-prefix` |
| `test_the_board_dry_run_stacks_on_a_done_blockers_branch_only_while_it_exists_locally:3891` | reshaped | `DY::test_a_milestone_previews_on_a_done_blockers_branch_only_while_it_exists_locally` | rows `branch-kept`, `branch-gone` |
| `test_the_board_dry_run_never_stacks_on_or_asks_git_about_a_landed_blocker:3932` | reshaped | `DY::test_a_landed_blocker_is_never_looked_up` | rows `merged`, `canceled`, `archived` |
| `test_the_board_dry_run_stacks_on_the_one_open_blocker_among_landed_and_unknown_ones:3970` | reshaped | `DY::test_the_one_open_blocker_among_landed_and_unknown_ones_is_the_base` | CLI and real `brd`/git → the service over the wired program; "writes nothing" → every row of the databases and the refs the same before and after, no `git` run; the unknown blocker is a card that is no milestone |
| `test_a_board_dry_run_refusal_is_an_envelope_and_writes_nothing:4051` | reshaped | `DY::test_a_board_preview_refusal_writes_nothing` | the envelope's `type` and exit code are the `run` command's |
| `test_the_board_dry_run_asks_real_git_for_a_done_blockers_local_integrate_branch:4086` | reshaped | `DY::test_a_milestone_previews_on_a_done_blockers_branch_only_while_it_exists_locally`, `tests/git/modules/workflow/adapters/test_git_cli.py::test_the_local_branch_lookup_answers_for_local_branches_only` | the lookup is `refs/heads/<branch>`, so a tag does not count, as real git shows (row `a tag is no branch`) |
| `test_the_board_dry_run_lets_a_git_error_from_a_non_repository_propagate:4130` | reshaped | `DY::test_a_board_preview_lets_a_failed_lookup_propagate` | the repository's `.git` is gone; a git failure is `WorkflowStepError`, answered `WorkflowStepFailed` (Finding 37) |
| `test_a_board_run_calls_run_board_once_with_the_run_options:4203` | reshaped | `CN::test_the_settled_values_reach_run` | rows `board-without-a-prefix`, `every-settled-value` |
| `test_a_board_run_with_a_prefix_hands_run_board_prefix_dash_stem:4235` | reshaped | `CN::test_the_settled_values_reach_run`, `RN::test_run`, `BX::test_a_given_prefix_is_joined_to_the_stem_and_never_used_verbatim` | row `board-with-a-prefix`; row `a-board-prefix-is-derived-per-milestone` |
| `test_an_explicit_max_concurrent_reaches_run_board:4249` | reshaped | `CN::test_the_settled_values_reach_run`, `CN::test_the_flags_reach_settle_as_typed` | row `every-settled-value`; row `max-concurrent` |
| `test_a_board_run_without_verify_passes_an_empty_list_and_no_opt_out:4261` | reshaped | `CN::test_the_settled_values_reach_run` | row `board-without-a-prefix` |
| `test_a_board_run_prints_run_boards_payload_in_the_ok_envelope:4273` | reshaped | `CN::test_an_ok_answer_is_printed_unchanged_and_exits_by_its_target` | rows `board-one-escalated`, `board-done-blocked-stopped` |
| `test_a_board_run_envelope_wraps_run_boards_keys_unchanged:4290` | reshaped | `CN::test_an_ok_answer_is_printed_unchanged_and_exits_by_its_target`, `RN::test_run` | row `a board run with one milestone done is reported` of `RN` |
| `test_a_board_run_exits_escalated_only_when_some_milestone_escalated:4345` | reshaped | `CN::test_an_ok_answer_is_printed_unchanged_and_exits_by_its_target` | rows `board-one-escalated`, `board-done-blocked-stopped`, `board-without-milestones` |
| `test_a_handled_error_from_a_board_run_is_an_envelope:4375` | reshaped | `CN::test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning` | the refusal rows |
| `test_an_unhandled_error_from_a_board_run_crashes_loudly:4386` | reshaped | `CN::test_a_runtime_error_from_run_is_not_caught` |  |
| `test_the_run_examples_and_help_show_the_board_mode:4397` | reshaped | `CN::test_the_help_shows_the_targets_and_the_examples_and_hides_verify_from_env`, `CN::test_the_examples_are_unlit_s` |  |
| `test_cli_and_orchestrate_import_cleanly_in_either_order:4410` | left |  | `unlit` has no import-time cycle to guard; `xarch check --strict` refuses any import cycle (`cycles`) |
| `test_status_prints_a_row_for_every_recorded_attempt:4538` | reshaped | `R::test_a_run_reads_as_its_dumped_tree_at_the_events_head`, `I::test_status` | row `by-id-in-project` |
| `test_status_with_no_run_id_renders_the_most_recent_run:4562` | reshaped | `R::test_the_default_run_is_the_projects_most_recent`, `I::test_status` | row `latest-of-project` |
| `test_status_for_an_unknown_run_id_is_an_envelope:4582` | reshaped | `I::test_status`, `X::test_status` | rows `unknown-in-project` |
| `test_status_with_no_run_id_against_a_project_with_no_runs_is_an_envelope:4599` | reshaped | `I::test_status`, `X::test_status` | rows `no-run-in-project` |
| `test_status_as_of_seq_is_the_events_head:4654` | reshaped | `R::test_a_run_reads_as_its_dumped_tree_at_the_events_head` | the key set: `L::test_the_payload_has_eight_keys_and_survives_json_with_its_paths` |
| `test_status_store_id_is_the_meta_store_id:4681` | reshaped | `R::test_a_run_reads_as_its_dumped_tree_at_the_events_head` | 32 hex, the `meta` value |
| `test_status_store_id_is_stable:4699` | reshaped | `R::test_store_id_is_stable_in_one_file_and_differs_across_files` | |
| `test_status_store_id_differs_across_databases:4716` | reshaped | `R::test_store_id_is_stable_in_one_file_and_differs_across_files` | |
| `test_status_reads_store_id_inside_the_snapshot:4729` | reshaped | `R::test_one_connection_is_opened_and_store_id_is_read_inside_its_transaction` | a `RunsDatabase` subclass for the spy |
| `test_status_never_shows_state_ahead_of_as_of_seq:4756` | reshaped | `R::test_nothing_committed_after_the_head_is_seen` | a `DbEvents` subclass commits after `head` |
| `test_status_default_run_is_chosen_inside_the_snapshot:4805` | reshaped | `R::test_the_default_run_is_chosen_inside_the_snapshot` | |
| `test_status_error_paths_are_unchanged_and_close_the_snapshot:4840` | reshaped | `R::test_the_connection_is_closed_on_every_path`, `X::test_status` | every error output is `{"ok", "error"}` only |
| `test_status_of_a_run_that_died_before_its_first_phase_is_ok_with_no_rows:4874` | reshaped | `L::test_status_rows_follow_the_tree`, `I::test_status` | row `no-phases`; row `died-before-first-phase` |
| `test_pretty_renders_through_the_cli:4906` | reshaped | `X::test_status`, `C::test_status_renders_the_controllers_answer` | row `pretty`; row `shown-pretty` |
| `test_runs_lists_the_projects_history_newest_first:4927` | reshaped | `RR::test_a_projects_runs_newest_first_with_progress_and_project`, `IR::test_runs` | the order and the stored fields; row `project-listing` |
| `test_runs_entries_carry_the_project_id_and_its_repo_dir:4956` | reshaped | `RR::test_a_projects_runs_newest_first_with_progress_and_project` | `project` is `RunProject(id, repo_dir)` beside the run's own `repo_dir` |
| `test_runs_on_a_project_that_has_never_been_run_is_ok_and_empty:4972` | reshaped | `IR::test_runs`, `XR::test_runs`, `RR::test_a_folder_lists_only_its_projects_runs` | row `empty-project`; row `empty-project`; row `stranger-folder` |
| `test_runs_agrees_with_status_about_the_most_recent_run:4982` | reshaped | `R::test_the_default_run_is_the_projects_most_recent`, `IR::test_the_first_run_listed_is_the_one_status_defaults_to` | the status half; the `runs` half: the first entry is the run `status` defaults to, through one controller |
| `test_runs_shows_a_card_runs_card_id_and_a_null_milestone_id:5031` | reshaped | `LR::test_entries_have_exactly_their_keys` | row `card-run` |
| `test_runs_shows_a_milestone_runs_milestone_id_and_a_null_card_id:5043` | reshaped | `LR::test_entries_have_exactly_their_keys` | row `milestone-run` |
| `test_runs_shows_a_story_runs_story_id_its_milestone_id_and_no_card_id:5067` | reshaped | `LR::test_entries_have_exactly_their_keys` | row `story-run` |
| `test_status_on_a_story_run_shows_its_story_id_and_no_config:5089` | reshaped | `L::test_the_header_is_the_runs_identity_plus_story_id`, `I::test_status` | rows `story-run` |
| `test_am_status_shows_a_recorded_isolation_warning:5109` | reshaped | `L::test_warnings_list_a_recorded_isolation_warning_or_are_empty`, `I::test_status` | row `recorded`; row `isolation-warning` |
| `test_runs_entries_have_exactly_the_old_keys_plus_milestone_id_card_id_story_id_lease_and_progress:5124` | reshaped | `LR::test_entries_have_exactly_their_keys` | the 13 keys, in order |
| `test_runs_never_shows_state_ahead_of_as_of_seq:5184` | reshaped | `RR::test_nothing_committed_after_the_head_is_seen` | a `DbEvents` subclass commits once after `head` |
| `test_runs_reads_every_lease_inside_the_snapshot:5211` | reshaped | `RR::test_every_lease_is_read_inside_the_snapshot` | a `RunQueries` subclass commits once after `list_runs` |
| `test_runs_pages_by_last_run_id_through_equal_start_times:5276` | reshaped | `RR::test_paging` | row `by-last-run-id-through-equal-start-times` |
| `test_runs_limit_beyond_the_listing_returns_it_all_and_the_next_page_is_empty:5291` | reshaped | `RR::test_paging` | rows `limit-beyond-the-listing`, `the-page-after-the-last-run-is-empty` |
| `test_runs_before_without_limit_is_refused_before_the_database_is_opened:5305` | reshaped | `IR::test_runs`, `XR::test_runs` | rows `before-without-limit`: the reader is never asked; nothing is created |
| `test_runs_limit_below_one_is_refused:5328` | reshaped | `IR::test_runs`, `XR::test_runs` | rows `limit-zero`, `limit-negative`; row `limit-zero` |
| `test_runs_before_neither_a_run_id_nor_a_timestamp_is_an_unknown_run:5346` | reshaped | `RR::test_a_before_that_is_no_run_of_the_scope_is_unknown`, `IR::test_runs`, `XR::test_runs` | rows `neither-id-nor-timestamp`, `empty-string`; row `unknown-cursor`; row `before-not-a-cursor` |
| `test_runs_before_a_timestamp_lists_runs_started_strictly_before_it:5370` | reshaped | `RR::test_paging` | rows `timestamp-z`, `timestamp-offset`, `timestamp-naive`, `timestamp-date` |
| `test_runs_reads_the_before_cursor_inside_the_snapshot:5383` | reshaped | `RR::test_the_before_cursor_is_read_inside_the_snapshot` | |
| `test_runs_before_a_run_on_a_repo_with_no_project_is_unknown:5415` | reshaped | `RR::test_a_before_that_is_no_run_of_the_scope_is_unknown` | row `folder-with-no-project` |
| `test_runs_store_id_is_the_meta_store_id:5434` | reshaped | `RR::test_store_id` | row `is-the-meta-value` |
| `test_runs_store_id_is_stable:5452` | reshaped | `RR::test_store_id` | row `stable` |
| `test_runs_store_id_differs_across_databases:5469` | reshaped | `RR::test_store_id` | row `differs-across-files` |
| `test_runs_reads_store_id_inside_the_snapshot:5482` | reshaped | `RR::test_store_id_is_read_inside_the_transaction_of_the_one_connection` | |
| `test_runs_store_id_on_an_empty_listing:5509` | reshaped | `RR::test_store_id` | row `on-an-empty-listing` |
| `test_runs_shows_a_live_lease:5548` | reshaped | `IR::test_runs` | rows `live-lease-fresh-here`, `live-lease-boundary-30s`, `live-lease-other-host-unprobed`, `live-lease-not-accepting` |
| `test_runs_shows_a_dead_lease_with_its_fields_still_filled:5586` | reshaped | `IR::test_runs`, `LR::test_an_entry_is_the_summary_with_its_lease`, `RR::test_each_run_gets_its_own_lease_and_is_live_is_asked_once_per_lease` | rows `dead-lease-stale`, `dead-lease-dead-pid-here`; row `dead-lease-fields-still-filled`; the predicate's answer is shown |
| `test_runs_shows_a_null_lease_for_a_run_with_no_lease_row:5608` | reshaped | `LR::test_an_entry_is_the_summary_with_its_lease`, `RR::test_each_run_gets_its_own_lease_and_is_live_is_asked_once_per_lease` | row `no-lease`; a run with no lease row, never asked about |
| `test_runs_lease_is_status_control_lease_without_acquired_at:5623` | reshaped | `L::test_lease_fields_are_the_lease_without_acquired_at`, `LR::test_an_entry_is_the_summary_with_its_lease` | the status half; the `runs` half: rows `live-lease`, `dead-lease-fields-still-filled` |
| `test_runs_lease_has_exactly_the_five_keys_plain_and_pretty:5646` | reshaped | `LR::test_entries_have_exactly_their_keys`, `XR::test_runs` | the five keys; `--pretty` is the same JSON indented (row `pretty`) |
| `test_runs_attaches_each_runs_own_lease_and_reads_the_clock_once:5669` | reshaped | `RR::test_each_run_gets_its_own_lease_and_is_live_is_asked_once_per_lease`, `IR::test_one_now_judges_the_whole_listing`, `IR::test_runs` | each run its own lease; the clock read once; row `one-now-for-the-listing` |
| `test_runs_progress_has_exactly_its_keys_plain_and_pretty:5750` | reshaped | `LR::test_entries_have_exactly_their_keys`, `XR::test_runs` | `progress`' keys and `int` counts; row `pretty` |
| `test_runs_shows_a_fixture_runs_progress:5785` | reshaped | `RR::test_a_projects_runs_newest_first_with_progress_and_project` | in flight, finished, bare |
| `test_a_missing_repo_dir_is_an_envelope_for_both_read_commands:5826` | reshaped | `I::test_status`, `X::test_status`, `IR::test_runs`, `XR::test_runs` | rows `repo-dir-missing` in each |
| `test_a_repo_dir_that_is_a_file_is_an_envelope_for_both_commands:5839` | reshaped | `I::test_status`, `X::test_status`, `IR::test_runs`, `XR::test_runs` | rows `repo-dir-is-a-file` in each |
| `test_events_returns_the_runs_lines_in_gseq_order_with_head:5934` | reshaped | `RE::test_a_runs_lines_in_gseq_order_with_head` | only the run's rows, ascending; `head` the machine-wide last `seq` (another run's) |
| `test_events_line_is_the_journal_line_plus_gseq:5965` | reshaped | `LE::test_an_event_line_is_the_journal_line_plus_gseq` | rows `node-with-coordinates`, `lease-without-coordinates`; without a database |
| `test_events_includes_every_event_kind:5984` | reshaped | `RE::test_a_runs_lines_in_gseq_order_with_head` | the ten kinds planted, every one listed |
| `test_events_after_seq_and_limit_page_forward_without_gap_or_repeat:5993` | reshaped | `RE::test_the_forward_window` | rows `pages-without-gap-or-repeat`, `after-seq-mid`, `limit` |
| `test_events_after_seq_beyond_head_is_an_empty_page:6018` | reshaped | `RE::test_the_forward_window` | rows `after-seq-at-head`, `after-seq-beyond-head` |
| `test_events_of_a_known_run_without_events_is_an_empty_page:6030` | reshaped | `RE::test_a_known_run_without_events_is_an_empty_page` | row `forward` |
| `test_events_of_a_run_known_only_by_events_is_listed:6051` | moved | `RE::test_a_run_known_only_by_events_is_listed` | |
| `test_events_unknown_run_refuses:6062` | reshaped | `RE::test_an_unknown_run_is_refused`, `IE::test_events` | row `forward` (the text names `unlit`, Finding 15); row `unknown-run` |
| `test_events_rejects_limit_below_one_before_opening_the_db:6079` | reshaped | `LE::test_check_events_request_refuses_in_am_s_order`, `IE::test_events`, `XE::test_events` | rows `limit-zero`, `limit-negative`; row `cli-error-before-reading` (the fake reader records no call: `am`'s `_refuse_to_open_the_db`); row `cli-error-value` |
| `test_events_rejects_negative_after_seq_before_opening_the_db:6091` | reshaped | `LE::test_check_events_request_refuses_in_am_s_order`, `IE::test_events` | row `after-seq-negative`; row `cli-error-before-reading` |
| `test_events_never_shows_an_event_after_head:6111` | reshaped | `RE::test_nothing_committed_after_the_head_is_seen` | row `forward`; `am`'s monkeypatched spy is a `DbEvents` subclass handed to the reader |
| `test_events_unknown_run_check_is_inside_the_snapshot:6147` | reshaped | `RE::test_the_run_check_is_inside_the_snapshot`, `RE::test_one_connection_and_every_read_inside_its_transaction` | the spy is a `DbEvents` subclass; `run_known` shares the snapshot's connection |
| `test_events_ignores_the_working_directory:6181` | reshaped | `XE::test_events`, `XE::test_events_usage_errors` | row `ignores-the-working-folder`; row `repo-dir-is-no-option` |
| `test_events_pretty_indents_the_same_envelope:6203` | reshaped | `XE::test_events`, `CE::test_events_renders_the_controllers_answer` | row `pretty`; rows `shown-pretty`, `refused-pretty` |
| `test_events_tail_is_the_runs_last_lines_ascending:6234` | reshaped | `RE::test_the_tail_window` | row `last-n-ascending` |
| `test_events_tail_larger_than_the_run_is_all_of_it_and_one_is_the_last:6250` | reshaped | `RE::test_the_tail_window` | rows `larger-than-the-run`, `one-is-the-last` |
| `test_events_before_seq_is_every_earlier_line_strictly:6259` | reshaped | `RE::test_the_backward_window` | row `every-earlier-strictly` |
| `test_events_before_seq_with_limit_is_the_nearest_k_before_it:6270` | reshaped | `RE::test_the_backward_window` | row `nearest-k` |
| `test_events_before_seq_at_another_runs_gseq_is_a_boundary_like_any_other:6282` | reshaped | `RE::test_the_backward_window` | row `at-another-runs-gseq` |
| `test_events_tail_then_before_seq_pages_backwards_without_gap_or_repeat:6294` | reshaped | `RE::test_the_backward_window` | row `tail-then-before-pages-back` |
| `test_events_before_seq_one_is_empty_and_above_head_is_everything:6318` | reshaped | `RE::test_the_backward_window` | rows `before-seq-one-is-empty`, `above-head-is-everything` |
| `test_events_tail_and_before_seq_of_an_unknown_run_refuse:6335` | reshaped | `RE::test_an_unknown_run_is_refused`, `XE::test_events` | rows `tail`, `before-seq`; row `unknown-run-tail-no-database` |
| `test_events_tail_and_before_seq_of_a_run_without_events_are_empty_pages:6345` | reshaped | `RE::test_a_known_run_without_events_is_an_empty_page` | rows `tail`, `before-seq` |
| `test_events_tail_never_shows_an_event_after_head:6366` | reshaped | `RE::test_nothing_committed_after_the_head_is_seen` | row `tail` |
| `test_events_tail_and_before_seq_help_texts:6403` | reshaped | `XE::test_events_help_is_am_s` | read from `unlit events --help`: both help texts, the docstring's `--before-seq` and `--tail N`; `after_seq`'s `None` default by `CE::test_events_renders_the_controllers_answer` row `shown` |
| `test_events_rejects_tail_and_before_seq_below_one_before_opening_the_db:6429` | reshaped | `LE::test_check_events_request_refuses_in_am_s_order`, `IE::test_events` | rows `tail-zero`, `tail-negative`, `before-seq-zero`, `before-seq-negative`; row `cli-error-before-reading` |
| `test_events_rejects_conflicting_paging_flags_before_opening_the_db:6462` | reshaped | `LE::test_check_events_request_refuses_in_am_s_order`, `IE::test_events`, `XE::test_events` | rows `tail-after-seq`, `tail-after-seq-zero`, `tail-before-seq`, `tail-limit`, `before-after`, `before-after-zero`, `all-four`; row `cli-error-before-reading`; row `cli-error-combination` |
| `test_events_value_checks_come_before_combination_checks:6484` | reshaped | `LE::test_check_events_request_refuses_in_am_s_order` | rows `order-tail-zero-with-limit`, `order-before-zero-with-after`, `order-limit-zero-with-tail`, `order-after-negative-with-tail-zero` |
| `test_events_before_seq_with_limit_alone_is_accepted:6496` | reshaped | `LE::test_check_events_request_accepts`, `RE::test_the_backward_window` | rows `before-seq-with-limit`, `after-seq-zero-alone`; row `with-limit-alone` |
| `test_escalations_for_lists_every_runs_escalations_in_gseq_order:6559` | reshaped | `RE::test_escalations_of_every_run_in_gseq_order` | only escalated `run_upsert`s, of both projects, ascending, with the machine-wide `head` |
| `test_escalations_for_pages_forward_by_gseq:6586` | reshaped | `RE::test_escalations_page_forward` | row `by-last-gseq` |
| `test_escalations_for_project_narrows_and_head_stays_machine_wide:6611` | reshaped | `RE::test_escalations_of_one_project` | rows `narrows-head-machine-wide`, `the-other-project` |
| `test_escalations_for_project_matches_every_spelling_of_the_directory:6624` | reshaped | `RE::test_escalations_of_one_project`, `IE::test_events` | rows `dotdot-spelling`, `symlink-spelling`; row `escalations-project-resolved` (the `~` spelling, located in the service: Finding 16) |
| `test_escalations_for_an_unrecorded_project_is_an_empty_page:6645` | reshaped | `RE::test_escalations_of_one_project`, `IE::test_events` | rows `unrecorded-is-empty`, `missing-is-empty`, `a-file-is-empty`; row `escalations-project-not-a-folder` |
| `test_escalations_for_without_escalations_is_an_empty_page:6662` | reshaped | `RE::test_escalations_page_forward` | row `none-escalated-is-empty` |
| `test_escalations_for_after_head_is_an_empty_page:6673` | reshaped | `RE::test_escalations_page_forward` | row `after-head-is-empty` |
| `test_escalations_for_never_shows_an_escalation_after_head:6688` | reshaped | `RE::test_no_escalation_committed_after_the_head_is_seen` | the spy is a `DbEvents` subclass |
| `test_escalations_for_rejects_bad_values_before_opening_the_db:6733` | reshaped | `LE::test_check_events_request_refuses_in_am_s_order`, `IE::test_events` | rows `esc-limit-zero`, `esc-limit-negative`, `esc-after-seq-negative`, `esc-limit-zero-after-seq-negative`; row `cli-error-before-reading` |
| `test_events_escalations_through_the_cli_lists_every_runs_escalations:6745` | reshaped | `RE::test_escalations_of_every_run_in_gseq_order`, `IE::test_events`, `CE::test_events_renders_the_controllers_answer`, `XE::test_events` | the page; row `escalations` (the flags reach the reader); row `escalations-and-project-reach-the-controller`; row `escalations-no-database` (the wiring, empty: Finding 18) |
| `test_events_escalations_through_the_cli_pages_forward:6759` | reshaped | `RE::test_escalations_page_forward`, `IE::test_events`, `XE::test_events` | rows `by-last-gseq`, `after-head-is-empty`; row `escalations`; row `ignores-the-working-folder` (an explicit `--after-seq 0`) |
| `test_events_escalations_project_through_the_cli:6780` | reshaped | `RE::test_escalations_of_one_project`, `IE::test_events`, `XE::test_events` | rows `narrows-head-machine-wide`, `unrecorded-is-empty`; row `escalations-project-resolved` (`~`); rows `escalations-project-no-database`, `escalations-missing-project` |
| `test_events_refuses_a_bad_form_before_opening_the_db:6825` | reshaped | `LE::test_check_events_request_refuses_in_am_s_order`, `XE::test_events` | the fourteen `form-*` rows; row `cli-error-form` |
| `test_events_escalations_help_texts:6835` | reshaped | `XE::test_events_help_is_am_s`, `CE::test_events_renders_the_controllers_answer` | the `--escalations` and `--project` help texts and the docstring, from `--help`; `RUN`'s `None` default by row `escalations-and-project-reach-the-controller` |
| `test_logs_with_no_flags_reports_the_latest_attempt_of_the_latest_phase:6960` | reshaped | `IL::test_logs`, `LL::test_select_attempt` | row `latest`; row `latest-of-last-phase-with-attempts` |
| `test_logs_phase_and_attempt_together_select_an_earlier_attempt:6983` | reshaped | `IL::test_logs`, `LL::test_select_attempt` | row `earlier-attempt`; row `phase-and-attempt` |
| `test_logs_reports_an_attempt_whose_stdout_was_never_written:7010` | reshaped | `IL::test_logs`, `LL::test_logs_payload` | row `stdout-never-written`; row `agent-stdout-absent` |
| `test_logs_for_an_unknown_run_is_an_envelope:7029` | reshaped | `IL::test_logs` | rows `unknown-run`, `follow-unknown-run` (the text names `unlit runs`, Finding 19) |
| `test_logs_for_a_card_that_is_not_in_the_run_is_an_envelope:7043` | reshaped | `IL::test_logs` | rows `unknown-card`, `follow-unknown-card` |
| `test_logs_for_an_unknown_phase_or_attempt_is_an_envelope:7058` | reshaped | `IL::test_logs`, `LL::test_select_attempt` | rows `unknown-phase`, `unknown-attempt`; rows `unknown-phase`, `unknown-attempt` |
| `test_logs_with_a_repo_dir_that_is_not_a_directory_is_an_envelope:7076` | reshaped | `IL::test_logs`, `XL::test_logs` | row `repo-dir-not-a-folder` (the reader never asked); row `repo-dir-not-a-folder` |
| `test_logs_writes_nothing:7114` | reshaped | `RL::test_reading_writes_nothing`, `FL::test_read_text`, `FL::test_read_bytes`, `FL::test_step_attempts`, `XL::test_logs` | tables and files unchanged with a lease planted; nothing created on any row |
| `test_logs_for_a_deterministic_phase_reads_its_highest_attempt_off_disk:7154` | reshaped | `IL::test_logs`, `LL::test_select_step_attempt`, `FL::test_step_attempts` | rows `deterministic-highest`, `deterministic-earlier`; row `highest`; row `contiguous` |
| `test_logs_for_a_deterministic_phase_reports_a_missing_log_file_as_absent:7197` | reshaped | `IL::test_logs`, `LL::test_logs_payload` | row `deterministic-missing-stderr`; row `step-stderr-absent` |
| `test_logs_for_a_deterministic_phase_with_no_attempt_on_disk_is_an_envelope:7219` | reshaped | `IL::test_logs`, `LL::test_select_step_attempt` | row `deterministic-nothing-on-disk`; row `none-recorded` |
| `test_logs_for_a_deterministic_phase_names_the_attempts_it_has:7241` | reshaped | `IL::test_logs`, `LL::test_select_step_attempt` | row `deterministic-unknown-attempt`; rows `not-recorded-7`, `not-recorded-0` |
| `test_logs_for_a_deterministic_phase_with_no_runs_directory_creates_nothing:7259` | reshaped | `IL::test_logs`, `LL::test_select_step_attempt`, `FL::test_step_attempts` | row `deterministic-nothing-on-disk`; row `numbered-none`; row `no-runs-folder` (`runs/` still absent) |
| `test_logs_with_no_flags_still_skips_a_deterministic_phase_with_logs_on_disk:7283` | reshaped | `IL::test_logs` | row `no-flags-skips-deterministic` |
| `test_logs_for_a_deterministic_phase_writes_nothing:7300` | reshaped | `RL::test_reading_writes_nothing`, `FL::test_step_attempts` | nothing created on any row |
| `test_logs_without_follow_unchanged:7321` | reshaped | `IL::test_logs` | row `latest` |
| `test_select_logs_names_the_file_a_follow_reads:7339` | reshaped | `LL::test_a_selection`, `IL::test_logs_follows` | the followed file is `stdout_path`; rows `hello-and-backlog`, `deterministic-follows-stdout-log` |
| `test_logs_selection_without_attempt_or_step_names_nothing:7360` | left | | the selection it builds cannot be built (Finding 20) |
| `test_utf8_complete_length_holds_back_only_a_truncated_tail:7392` | moved | `LL::test_utf8_complete_length` | every `am` row |
| `test_utf8_complete_length_never_holds_back_invalid_bytes:7400` | moved | `LL::test_utf8_complete_length` | rows `invalid-ff`, `invalid-c0`, `stray-continuations`, `one-stray-continuation` |
| `test_read_log_bytes_reads_from_the_offset:7406` | reshaped | `FL::test_read_bytes` | rows `from-0`, `from-4`, `at-the-end`, `past-the-end` |
| `test_read_log_bytes_is_empty_for_anything_unreadable:7416` | reshaped | `FL::test_read_bytes` | rows `missing`, `a-folder`; nothing created; a `None` path never reaches the port (B2) |
| `test_logs_follow_hello_shape:7466` | reshaped | `IL::test_logs_follows`, `CL::test_logs_streams` | row `hello-and-backlog`; rows `hello-chunks-end`, `pretty-changes-no-stream-byte` |
| `test_logs_follow_streams_backlog_with_offsets:7487` | reshaped | `IL::test_logs_follows` | row `hello-and-backlog` |
| `test_logs_follow_multibyte_not_split:7503` | reshaped | `IL::test_logs_follows` | row `multibyte-not-split` |
| `test_logs_follow_since_offset_resumes:7528` | reshaped | `IL::test_logs_follows` | row `since-offset-resumes` |
| `test_logs_follow_picks_up_appended_data:7541` | reshaped | `IL::test_logs_follows`, `PL::test_sleeping_polls` | `logs` half: row `picks-up-appended` (two waits, no repeat, no `end`); no `watch` half: the test drives `logs` only |
| `test_logs_follow_waits_for_missing_file:7565` | reshaped | `IL::test_logs_follows` | row `waits-for-missing-file` |
| `test_logs_follow_deterministic_phase_follows_stdout_log:7591` | reshaped | `IL::test_logs_follows` | row `deterministic-follows-stdout-log` |
| `test_logs_follow_writes_nothing:7605` | reshaped | `RL::test_reading_writes_nothing`, `FL::test_read_bytes`, `FL::test_step_attempts` | `logs` half: nothing created; no `watch` half: the test drives `logs` only |
| `test_logs_follow_since_offset_beyond_end_waits:7647` | reshaped | `IL::test_logs_follows` | row `since-offset-beyond-end-waits` |
| `test_logs_follow_truncated_file_emits_nothing_new:7675` | reshaped | `IL::test_logs_follows` | row `truncated-emits-nothing-new` |
| `test_logs_follow_invalid_bytes_keep_byte_offsets:7700` | reshaped | `IL::test_logs_follows` | row `invalid-bytes-keep-offsets` |
| `test_logs_follow_refusals:7783` | reshaped | `IL::test_logs`, `XL::test_logs` | rows `since-offset-without-follow-0`, `since-offset-without-follow-negative`, `follow-since-offset-negative`, `follow-deterministic-none`, `follow-no-stdout-path`; rows `since-offset-without-follow`, `since-offset-negative` |
| `test_logs_follow_ctrl_c_exits_zero:7808` | reshaped | `CL::test_logs_streams`, `IL::test_logs_follows` | row `ctrl-c`; row `ctrl-c-in-a-wait` |
| `test_logs_follow_closed_pipe_exits_zero_quietly:7824` | reshaped | `CL::test_logs_streams` | `logs` half: row `closed-pipe-after-hello` (Finding 22); no `watch` half: the test drives `logs` only |
| `test_logs_follow_mid_stream_error_goes_to_stderr:7845` | reshaped | `CL::test_logs_streams`, `IL::test_logs_follows` | row `broken`; row `read-raises` |
| `test_step_end_status:7903` | moved | `LL::test_step_end_status` | the nine rows and ids (Finding 24) |
| `test_step_end_status_refuses_an_attempt_no_longer_on_disk:7912` | moved | `LL::test_step_end_status_refuses_an_attempt_no_longer_on_disk` | both rows (Finding 24) |
| `test_logs_follow_ends_on_terminal_status:7980` | reshaped | `IL::test_logs_follows` | `logs` half: rows `ends-on-ok`, `ends-on-schema_invalid`, `ends-on-gate_failed`, `ends-on-harness_error`; no `watch` half: the test drives `logs` only |
| `test_logs_follow_checks_status_before_the_read_it_applies_to:8008` | reshaped | `IL::test_logs_follows` | `logs` half: row `status-before-read`; no `watch` half: the test drives `logs` only |
| `test_logs_follow_already_complete_file_ends_without_waiting:8050` | reshaped | `IL::test_logs_follows`, `CL::test_logs_streams` | row `complete-file-ends-without-waiting` (zero waits); row `pretty-changes-no-stream-byte` |
| `test_logs_follow_started_attempt_never_ends_on_poll_bound:8072` | reshaped | `IL::test_logs_follows` | `logs` half: row `started-never-ends-on-poll-bound`; no `watch` half: the test drives `logs` only |
| `test_logs_follow_terminal_missing_file_ends:8090` | reshaped | `IL::test_logs_follows` | row `terminal-missing-file-ends` |
| `test_logs_follow_terminal_flushes_partial_utf8_tail:8104` | reshaped | `IL::test_logs_follows` | row `terminal-flushes-partial-utf8` |
| `test_logs_follow_since_offset_at_eof_on_terminal_attempt:8123` | reshaped | `IL::test_logs_follows` | rows `since-offset-at-eof`, `since-offset-past-eof` |
| `test_logs_follow_deterministic_phase_end_status:8152` | reshaped | `IL::test_logs_follows` | `logs` half: rows `deterministic-latest-done`, `deterministic-latest-failed`, `deterministic-superseded`, `deterministic-latest-pending`, `deterministic-latest-started`; no `watch` half: the test drives `logs` only |
| `test_logs_follow_relookup_lost_attempt_errors:8180` | reshaped | `IL::test_logs_follows` | `logs` half: row `run-gone`; no `watch` half: the test drives `logs` only |
| `test_logs_end_status_refuses_what_it_can_no_longer_find:8235` | reshaped | `IL::test_logs_follows`, `LL::test_attempt_end_status` | rows `run-gone`, `card-gone`, `phase-gone`, `attempt-gone`, `step-folder-gone`, `repo-dir-gone`; row `gone`; row `no-attempt-key` cannot be built (Finding 20) |
| `test_logs_follow_ends_with_the_followed_attempts_own_status:8258` | reshaped | `IL::test_logs_follows`, `LL::test_attempt_end_status` | rows `followed-older-attempt`, `followed-latest-attempt`; row `keyed-by-n-not-latest` |
| `test_logs_follow_closed_pipe_on_end_exits_zero_quietly:8276` | reshaped | `CL::test_logs_streams` | `logs` half: row `closed-pipe-on-end` (Finding 22); no `watch` half: the test drives `logs` only |
| `test_logs_follow_ctrl_c_during_drain_exits_zero:8298` | reshaped | `CL::test_logs_streams`, `IL::test_logs_follows` | row `ctrl-c`; row `ctrl-c-during-drain` |
| `test_resume_of_an_unknown_run_is_an_envelope:8418` | reshaped | `VS::test_a_refused_resume_reads_no_more_and_writes_nothing`, `VC::test_resume` | row `unknown-run`; row `unknown-run` |
| `test_resume_of_a_run_with_nothing_in_flight_is_an_envelope:8431` | reshaped | `VT::test_a_refusal_before_the_hold_holds_and_writes_nothing`, `SR::test_select_resumable_refuses_a_run_with_nothing_in_flight` | rows `nothing-in-flight-done`, `nothing-in-flight-escalated`; row `done`; the refusal holds only for a run with neither a suite nor the opt-out ([deviation](../engine-deviations.md#an-escalated-card-run-is-resumed)) |
| `test_resume_with_a_repo_dir_that_is_not_a_directory_is_an_envelope:8447` | reshaped | `VS::test_a_refused_resume_reads_no_more_and_writes_nothing`, `VC::test_resume` | row `repo-dir`; row `repo-dir`; the located text is the adapter's (Finding 50) |
| `test_resume_writes_nothing_when_it_refuses:8462` | reshaped | `VS::test_a_refused_resume_reads_no_more_and_writes_nothing` | every row: journal `[]`, the probe not asked |
| `test_status_rows_and_header_show_a_stopped_run_verbatim:8479` | reshaped | `L::test_status_rows_follow_the_tree`, `L::test_the_header_is_the_runs_identity_plus_story_id` | row `stopped-run-verbatim`; row `stopped` |
| `test_a_stopped_card_run_is_ok_true_and_exit_zero:8514` | reshaped | `CN::test_an_ok_answer_is_printed_unchanged_and_exits_by_its_target` | row `card-stopped` |
| `test_a_resumed_walk_that_stops_is_ok_true_and_exit_zero:8528` | reshaped | `CV::test_resume_renders_the_controllers_answer`, `TL::test_engine_report_prints_and_exits_by_the_report` | row `stopped`; row `stopped` |
| `test_select_resumable_on_pygents_returns_a_lone_stopped_subtask:8546` | reshaped | `SR::test_select_resumable_returns_the_one_subtask_in_flight` | row `stopped-after-a-done-story` |
| `test_select_resumable_on_pygents_still_returns_a_lone_started_subtask:8557` | reshaped | `SR::test_select_resumable_returns_the_one_subtask_in_flight` | row `a-lone-started` |
| `test_select_resumable_on_pygents_refuses_nothing_in_flight_without_the_relaunch_remedy:8567` | reshaped | `SR::test_select_resumable_refuses_a_run_with_nothing_in_flight` | row `done-and-escalated` (no `run --milestone`); the refusal holds only for a run with neither a suite nor the opt-out ([deviation](../engine-deviations.md#an-escalated-card-run-is-resumed)) |
| `test_select_resumable_on_pygents_refuses_a_lone_escalated_subtask:8582` | reshaped | `SR::test_select_resumable_refuses_a_run_with_nothing_in_flight` | row `escalated`; the refusal holds only for a run with neither a suite nor the opt-out ([deviation](../engine-deviations.md#an-escalated-card-run-is-resumed)) |
| `test_select_resumable_on_pygents_refuses_a_started_and_a_stopped_subtask_together:8592` | reshaped | `SR::test_select_resumable_refuses_more_than_one_subtask_in_flight` | row `started-and-stopped-across-stories` |
| `test_drive_subtask_hands_resume_from_to_the_pygents_walk:8630` | reshaped | `KD::test_a_checkpoint_reaches_the_walk_beside_the_stop` | row `checkpoint`: the checkpoint reaches the walk as `resume_from` |
| `test_checkpoint_resume_phase_is_the_queue_head_of_a_parked_row:8651` | moved | `VP::test_checkpoint_resume_phase` | row `parked-queue-head` |
| `test_checkpoint_resume_phase_prefers_the_turn_in_flight:8661` | moved | `VP::test_checkpoint_resume_phase` | row `turn-in-flight-wins` |
| `test_checkpoint_resume_phase_refuses_a_card_with_no_checkpoint:8671` | moved | `VP::test_checkpoint_resume_phase` | row `no-checkpoint`; `unlit run --card` (Finding 59) |
| `test_checkpoint_resume_phase_refuses_a_done_row_before_judging_its_digest:8680` | moved | `VP::test_checkpoint_resume_phase` | row `done-before-digest` |
| `test_checkpoint_resume_phase_refuses_a_changed_workflow_as_a_checkpoint_mismatch:8692` | moved | `VP::test_checkpoint_resume_phase` | row `changed-workflow`; the digest is injected (`task_digest`) |
| `test_checkpoint_resume_phase_refuses_an_escalated_row_with_no_turn_left:8708` | moved | `VP::test_checkpoint_resume_phase` | row `escalated-no-turn` |
| `test_checkpoint_resume_phase_continues_an_escalated_row_that_still_holds_a_turn:8719` | moved | `VP::test_checkpoint_resume_phase` | row `escalated-with-a-turn` |
| `test_continuable_checkpoint_is_the_open_matching_row_or_none:8751` | reshaped | `tests/modules/runs/application/services/test_lane_service.py::test_a_relaunch_continues_a_matching_open_checkpoint_and_starts_the_rest_fresh`, `tests/modules/runstore/adapters/test_db_run_store.py::test_latest_open_checkpoint_across_runs`, `tests/modules/runs/application/logic/test_continuable_checkpoint.py::test_a_checkpoint_is_continuable_only_under_the_task_digest_with_a_turn_left` | the lane's rows (a turn under the digest, another digest, no turn left); the read's rows (a closed card, an unsaved card); the judgment |
| `test_a_pygents_run_killed_in_plan_resumes_at_plan_from_its_checkpoint:8980` | reshaped | `VT::test_a_resume_holds_flushes_marks_records_and_drives_from_the_checkpoint`, `WS::test_walk_subtask` | the walk goes on from the saved turn, its orphan marked before; row `a kept resume continues at its pending phase`; the `run` half is the setup |
| `test_a_pygents_resume_with_its_worktree_deleted_re_adds_it_and_resumes_at_implement:9023` | reshaped | `VT::test_the_payload_s_warnings_are_the_flush_s_then_the_kept_suite_s_then_the_drive_s`, `WS::test_walk_subtask` | row `all-three` (the walk's warnings reach the payload); row `a missing worktree on a surviving branch is re-added` (Finding 52) |
| `test_a_pygents_resume_with_worktree_and_branch_gone_declines_the_checkpoint:9047` | reshaped | `VY::test_the_payload_reports_the_resume`, `WS::test_walk_subtask` | row `declined`; row `a missing worktree on a gone branch starts over` (Finding 52) |
| `test_a_pygents_resume_marks_the_orphan_attempt_harness_error:9075` | reshaped | `VT::test_an_orphan_attempt_is_discarded_and_reported` | recorded `harness_error` before the run row |
| `test_a_task_resume_posts_its_runs_pending_comments_before_the_walk_goes_on:9088` | reshaped | `VT::test_a_resume_holds_flushes_marks_records_and_drives_from_the_checkpoint` | the leftover comment is on the board before the walk goes on |
| `test_a_task_resume_whose_start_flush_fails_warns_and_still_walks:9129` | reshaped | `VT::test_the_payload_s_warnings_are_the_flush_s_then_the_kept_suite_s_then_the_drive_s` | row `flush-fails` |
| `test_a_task_resume_with_a_different_verify_announces_the_kept_suite:9173` | reshaped | `VW::test_kept_suite_warnings`, `VT::test_the_payload_s_warnings_are_the_flush_s_then_the_kept_suite_s_then_the_drive_s` | row `differs`; row `all-three` |
| `test_a_task_resume_with_the_same_verify_says_nothing_of_the_suite:9190` | reshaped | `VW::test_kept_suite_warnings`, `VT::test_the_payload_s_warnings_are_the_flush_s_then_the_kept_suite_s_then_the_drive_s` | row `same`; row `same-verify` |
| `test_a_task_resume_with_no_verify_says_nothing_of_the_suite:9203` | reshaped | `VW::test_kept_suite_warnings`, `VT::test_the_payload_s_warnings_are_the_flush_s_then_the_kept_suite_s_then_the_drive_s` | row `no-verify`; row `no-verify` |
| `test_a_task_resume_with_a_reordered_or_respaced_verify_announces_the_kept_suite:9222` | reshaped | `VW::test_kept_suite_warnings` | rows `reordered`, `respaced` |
| `test_an_opted_out_task_resume_with_a_verify_announces_an_empty_kept_suite:9239` | reshaped | `VW::test_kept_suite_warnings`, `VK::test_kept_suite` | row `opted-out-kept-empty`; row `opted-out` |
| `test_the_kept_suite_warning_follows_the_flush_warnings:9257` | reshaped | `VT::test_the_payload_s_warnings_are_the_flush_s_then_the_kept_suite_s_then_the_drive_s` | row `all-three` |
| `test_a_refused_task_resume_with_a_differing_verify_says_nothing_of_the_suite:9298` | reshaped | `VT::test_a_refused_resume_with_a_differing_verify_answers_no_payload` | |
| `test_a_task_resume_with_a_different_verify_writes_it_back_to_the_record:9334` | reshaped | `VS::test_the_recorded_suite_and_opt_out_are_used_and_a_passed_one_replaces_them` | row `task-differs` |
| `test_a_task_resume_without_verify_after_a_replacement_says_nothing_of_the_suite:9354` | reshaped | `VW::test_kept_suite_warnings`, `VS::test_the_recorded_suite_and_opt_out_are_used_and_a_passed_one_replaces_them` | row `no-verify`; row `task-no-verify` |
| `test_a_refused_resume_with_a_differing_verify_leaves_the_record_unchanged:9370` | reshaped | `VS::test_a_refused_resume_reads_no_more_and_writes_nothing` | row `canceled-with-differing-verify` |
| `test_a_task_resume_without_verify_hands_the_walk_the_recorded_suite:9391` | reshaped | `VT::test_the_walk_gets_the_recorded_suite_and_the_run_s_opt_out` | row `recorded-suite` |
| `test_a_card_runs_first_run_upsert_records_its_suite:9418` | reshaped | `CF::test_a_card_run_records_the_suite_and_the_opt_out` | the suite the first upsert records |
| `test_a_card_runs_first_run_upsert_records_its_opt_out:9428` | reshaped | `CF::test_a_card_run_records_the_suite_and_the_opt_out` | the opt-out the first upsert records |
| `test_a_parked_milestone_subtask_resumes_on_pygents_instead_of_being_refused:9438` | reshaped | `VS::test_a_task_run_goes_to_the_task_resume_and_a_milestone_run_to_the_milestone_run`, `MN::test_a_resume_reuses_the_recorded_settings_and_hands_each_open_checkpoint_on` | row `milestone`; the open checkpoint handed on; the `run` half is the setup |
| `test_a_pygents_resume_of_a_done_checkpoint_writes_nothing:9462` | reshaped | `VT::test_a_refused_checkpoint_writes_nothing_under_the_released_hold` | row `done` |
| `test_a_pygents_resume_refuses_a_phase_escalation_and_writes_nothing:9487` | reshaped | `VT::test_a_started_card_whose_walk_ended_escalated_is_continued_from_its_newest_turn`, `VT::test_a_refused_checkpoint_writes_nothing_under_the_released_hold` | continued from the newest turn instead ([deviation](../engine-deviations.md#an-escalated-card-run-is-resumed)); row `escalated-no-turn` refuses only when no turn was saved |
| `test_a_pygents_resume_across_a_workflow_change_writes_nothing:9515` | reshaped | `VT::test_a_refused_checkpoint_writes_nothing_under_the_released_hold` | row `changed-digest` |
| `test_a_pygents_resume_across_a_workflow_change_is_an_envelope_at_exit_three:9537` | reshaped | `VC::test_resume`, `CV::test_resume_renders_the_controllers_answer` | row `checkpoint-mismatch`; row `workflow-changed` |
| `test_the_resume_command_prints_an_ok_envelope_and_exits_zero:9559` | reshaped | `CV::test_resume_renders_the_controllers_answer`, `TL::test_engine_report_prints_and_exits_by_the_report` | row `done`; row `done` |
| `test_a_resumed_walk_that_escalates_is_ok_true_and_exit_one:9578` | reshaped | `CV::test_resume_renders_the_controllers_answer`, `TL::test_engine_report_prints_and_exits_by_the_report` | row `escalated-status`; row `escalated` |
| `test_resume_launches_no_harness:9597` | left | | the walk is a port of `runs` (`SubtaskDriver`); no harness is reachable from these tests. None, by design |
| `test_the_removed_engine_flag_is_a_usage_error_that_starts_nothing:9615` | reshaped | `CV::test_a_usage_error_calls_nothing` | row `engine-flag` |
| `test_the_help_offers_no_engine_flag:9637` | reshaped | `CN::test_the_help_shows_the_targets_and_the_examples_and_hides_verify_from_env` | `--engine` is in no help (`CN::test_a_typer_usage_error_calls_nothing` row `engine-flag` refuses it) |
| `test_resume_help_says_the_recorded_suite_is_used:9644` | reshaped | `CV::test_resume_help_says_the_recorded_settings_are_used` | |
| `test_a_milestone_that_escalated_resumes_under_its_own_run_id:9802` | reshaped | `VS::test_a_task_run_goes_to_the_task_resume_and_a_milestone_run_to_the_milestone_run`, `MN::test_a_resume_reuses_the_recorded_settings_and_hands_each_open_checkpoint_on` | row `milestone` |
| `test_a_milestone_resume_marks_an_orphan_attempt_harness_error:9841` | reshaped | `tests/modules/runs/application/services/test_milestone_resume_service.py::test_reopening_marks_orphans_harness_error_and_open_rows_started` | |
| `test_a_milestone_resume_across_a_workflow_change_is_exit_three_and_writes_nothing:9859` | reshaped | `tests/modules/runs/application/services/test_milestone_engine_service.py::test_a_stale_checkpoint_refuses_the_resume_before_the_hold`, `VC::test_resume` | row `checkpoint-mismatch` of `VC` |
| `test_resuming_a_finished_milestone_run_is_exit_three_and_writes_nothing:9888` | reshaped | `MP::test_a_refusal_leaves_nothing_behind` | row `a resume of a finished run` |
| `test_resume_routes_a_task_run_to_the_single_subtask_path:9909` | reshaped | `VS::test_a_task_run_goes_to_the_task_resume_and_a_milestone_run_to_the_milestone_run` | row `task` |
| `test_resume_routes_a_milestone_run_to_run_milestone_under_its_own_id:9939` | reshaped | `VS::test_a_task_run_goes_to_the_task_resume_and_a_milestone_run_to_the_milestone_run` | row `milestone` |
| `test_a_task_resume_without_verify_drives_the_recorded_suite:10022` | reshaped | `VS::test_the_recorded_suite_and_opt_out_are_used_and_a_passed_one_replaces_them`, `VT::test_the_walk_gets_the_recorded_suite_and_the_run_s_opt_out` | row `task-no-verify`; row `recorded-suite` |
| `test_a_milestone_resume_without_verify_passes_the_recorded_suite:10044` | reshaped | `VS::test_the_recorded_suite_and_opt_out_are_used_and_a_passed_one_replaces_them` | row `milestone-no-verify` |
| `test_a_milestone_resume_with_a_different_verify_passes_it_and_warns_last:10064` | reshaped | `VS::test_the_recorded_suite_and_opt_out_are_used_and_a_passed_one_replaces_them`, `VS::test_the_trailing_warnings_follow_a_milestone_report_s_own` | row `milestone-differs` |
| `test_a_resume_with_the_recorded_verify_does_not_warn:10084` | reshaped | `VS::test_the_recorded_suite_and_opt_out_are_used_and_a_passed_one_replaces_them`, `VW::test_replaced_suite_warning` | rows `task-same-verify`, `milestone-same-verify`; row `same` |
| `test_a_resume_of_a_run_recorded_without_verify_behaves_as_before:10100` | reshaped | `VS::test_the_recorded_suite_and_opt_out_are_used_and_a_passed_one_replaces_them`, `VR::test_resumed_run` | rows `task-recorded-none`, `milestone-recorded-none`; row `no-flags` |
| `test_the_opt_out_flag_widens_a_recorded_false:10118` | reshaped | `VS::test_the_recorded_suite_and_opt_out_are_used_and_a_passed_one_replaces_them`, `VR::test_resumed_run` | rows `task-opt-out-widens`, `milestone-opt-out-widens`, `task-opt-out-kept`, `milestone-opt-out-kept`; rows `opt-out-widens`, `opt-out-never-narrows` |
| `test_an_empty_string_verify_replaces_the_record_verbatim:10131` | reshaped | `VS::test_the_recorded_suite_and_opt_out_are_used_and_a_passed_one_replaces_them`, `VW::test_replaced_suite_warning` | rows `task-empty-string`, `milestone-empty-string`; row `empty-string` |
| `test_a_refused_resume_with_a_differing_verify_keeps_the_record:10144` | reshaped | `VS::test_a_refused_resume_reads_no_more_and_writes_nothing` | row `canceled-with-differing-verify` |
| `test_the_replacement_warning_creates_a_missing_warnings_key:10156` | reshaped | `VW::test_with_trailing_warnings`, `VS::test_the_trailing_warnings_follow_a_milestone_report_s_own` | rows `missing-key-created`, `no-key-nothing-to-add`; every report `unlit` builds has `warnings`, so the missing key is the rule's |
| `test_resume_refuses_a_run_of_a_workflow_it_does_not_know:10170` | reshaped | `VF::test_refuse_unresumable_workflow`, `VS::test_a_refused_resume_reads_no_more_and_writes_nothing` | row `integrate`; row `other-workflow` |
| `test_the_resume_command_reads_a_milestone_payloads_escalated_flag:10188` | reshaped | `CV::test_resume_renders_the_controllers_answer`, `TL::test_engine_report_prints_and_exits_by_the_report` | rows `milestone-done`, `milestone-escalated`; rows `escalated-flag`, `escalated-false`, `escalated-truthy-string` |
| `test_a_request_to_an_unknown_run_is_refused:10362` | reshaped | `QA::test_a_refused_request_writes_nothing`, `ER::test_a_control_refusal_names_the_run_and_what_to_run_instead`, `QP::test_pause`, `QC::test_cancel`, `CP::test_pause_renders_the_controllers_answer`, `CC::test_cancel_renders_the_controllers_answer` | rows `unknown-run`, `unknown-run-control`; `refused`; no run folder is made: the adapter touches only the database (`QA::test_a_missing_database_is_created_and_the_request_refused_as_unknown`) |
| `test_a_request_to_a_run_that_is_not_started_is_refused_and_names_its_status:10378` | reshaped | `QD::test_the_controllable_lease_is_judged_in_c8_order`, `QA::test_a_refused_request_writes_nothing`, `ER::test_a_control_refusal_names_the_run_and_what_to_run_instead` | rows `stopped`, `escalated`, `done`, `canceled`, each with a live accepting lease; `not-started-*` (a stored `cancelled` reads `canceled`); `not-running` |
| `test_a_request_to_a_started_run_with_no_live_lease_is_refused:10409` | reshaped | `QA::test_a_refused_request_writes_nothing`, `QI::test_liveness_is_judged_on_this_host`, `ER::test_a_control_refusal_names_the_run_and_what_to_run_instead` | rows `no-lease`, `dead-lease`; `fresh-here-dead-pid`, `stale-31s`; `dead-no-lease`, `dead-lease`, `stale-heartbeat-age-truncates` (pid, host and age in the text) |
| `test_a_request_to_a_run_whose_window_has_closed_is_refused:10430` | reshaped | `QD::test_the_controllable_lease_is_judged_in_c8_order`, `QA::test_a_refused_request_writes_nothing` | rows `closed-window` |
| `test_a_dead_lease_is_refused_as_dead_even_when_its_window_has_closed:10448` | reshaped | `QD::test_the_controllable_lease_is_judged_in_c8_order`, `QA::test_a_refused_request_writes_nothing` | rows `dead-lease-with-closed-window`, `dead-lease-closed-window` |
| `test_a_request_to_a_live_accepting_run_is_recorded_under_its_lease:10475` | reshaped | `QA::test_an_accepted_request_is_recorded_under_its_lease`, `QI::test_request_control`, `QI::test_liveness_is_judged_on_this_host`, `QL::test_the_payload_names_the_request_and_says_what_happens_next`, `QP::test_pause`, `QC::test_cancel`, `CP::test_pause_renders_the_controllers_answer`, `CC::test_cancel_renders_the_controllers_answer` | rows `pause`, `cancel`; `recorded`; `heartbeat-on-the-boundary`, `fresh-other-host-dead-pid`; `new-pause`, `new-cancel`; `requested` (compact JSON) |
| `test_request_control_stamps_the_row_with_the_injected_clock:10503` | reshaped | `QI::test_one_now_judges_liveness_and_stamps_the_request`, `QA::test_an_accepted_request_is_recorded_under_its_lease` | one clock read per request reaches the store; the row's `requested_at` is that `now` |
| `test_request_control_refuses_a_command_it_does_not_know_and_records_nothing:10515` | reshaped | `QI::test_request_control`, `QI::test_nothing_is_asked_before_the_command_and_the_folder_are_checked` | row `unknown-command`: `ValueError`, the store never asked |
| `test_request_control_writes_the_projects_id:10531` | reshaped | `QA::test_an_accepted_request_is_recorded_under_its_lease` | the row carries the run's `project_id`; no `projects` row is added |
| `test_a_refused_request_control_creates_no_project_row:10556` | reshaped | `QA::test_a_refused_request_writes_nothing`, `QA::test_a_missing_database_is_created_and_the_request_refused_as_unknown` | row `unseen-repository` |
| `test_a_repeated_pause_is_a_no_op_that_reports_the_first_request:10571` | moved | `QA::test_a_repeated_pause_is_a_no_op_that_reports_the_first_request` | |
| `test_a_pause_after_a_cancel_is_a_no_op_and_the_cancel_stays_effective:10589` | moved | `QA::test_a_pause_after_a_cancel_is_a_no_op_and_the_cancel_stays_effective` | |
| `test_a_cancel_after_a_pause_upgrades_it_and_a_repeated_cancel_is_a_no_op:10608` | moved | `QA::test_a_cancel_after_a_pause_upgrades_it_and_a_repeated_cancel_is_a_no_op` | |
| `test_requests_sent_to_an_earlier_life_do_not_make_a_new_pause_a_no_op:10638` | moved | `QA::test_requests_sent_to_an_earlier_life_do_not_make_a_new_pause_a_no_op` | |
| `test_a_recorded_pause_and_cancel_each_insert_one_control_requested_event:10691` | reshaped | `QA::test_each_recorded_request_inserts_one_control_requested_event` | |
| `test_a_no_op_request_inserts_no_control_requested_event:10727` | reshaped | `QA::test_a_no_op_request_inserts_no_event` | |
| `test_a_refused_request_inserts_no_control_requested_event:10769` | reshaped | `QA::test_a_refused_request_writes_nothing`, `QI::test_nothing_is_asked_before_the_command_and_the_folder_are_checked` | `events` unchanged by every refusal; row `unknown-command` in `QI` |
| `test_a_failed_control_requested_insert_rolls_the_request_back:10781` | reshaped | `QA::test_a_failed_event_insert_rolls_the_request_back` | |
| `test_the_status_payload_defaults_to_an_empty_control:10799` | reshaped | `L::test_control_view_shapes_the_lease_requests_and_claims` | row `no-lease` |
| `test_status_of_a_run_with_no_lease_shows_an_empty_control:10807` | reshaped | `R::test_the_lease_requests_and_claims_are_read_as_stored`, `I::test_status` | row `no-lease`; row `latest-of-project` |
| `test_status_shows_the_lease_and_every_lifes_requests_in_seq_order:10831` | reshaped | `L::test_control_view_shapes_the_lease_requests_and_claims`, `R::test_the_lease_requests_and_claims_are_read_as_stored`, `I::test_status` | rows `live`, `stale`; requests of every lease in `seq` order; row `live-local-lease` |
| `test_resume_refuses_run_canceled_in_either_spelling:10898` | reshaped | `VF::test_refuse_canceled`, `VS::test_a_refused_resume_reads_no_more_and_writes_nothing` | rows `canceled`, `cancelled`; rows `canceled`, `cancelled` |
| `test_resume_refuses_a_run_whose_lease_is_live_and_writes_nothing:10926` | reshaped | `VS::test_a_refused_resume_reads_no_more_and_writes_nothing` | row `live`; liveness over real rows: Finding 44 |
| `test_resume_is_not_blocked_by_a_dead_lease:10952` | reshaped | `VS::test_a_dead_lease_does_not_block_a_resume` | |
| `test_card_run_status_follows_c6_precedence:10990` | reshaped | `KS::test_a_cancel_closes_the_run_and_nothing_else_changes_the_walk_s_status` | the walk's status is `SubtaskDrive.status`; plus row `triggered-with-no-request` |
| `test_a_paused_card_run_parks_after_the_running_phase:11116` | reshaped | `KR::test_a_card_run_ends` | the run parks as the controls say |
| `test_a_paused_card_run_resumes_from_the_parked_phase_to_done:11146` | reshaped | `VT::test_the_run_ends_as_the_walk_and_the_stop_say` | row `parked-checkpoint-to-done`; the `run` half is the setup |
| `test_a_cancelled_card_run_closes_the_run_and_resume_refuses_it:11172` | reshaped | `VS::test_a_refused_resume_reads_no_more_and_writes_nothing` | row `canceled`; the cancel half is `KR`'s (card run) |
| `test_card_cancel_journals_canceled:11210` | reshaped | `KR::test_a_card_run_ends` | a cancel closes the run as the controls say |
| `test_a_cancel_that_meets_an_escalation_closes_the_run_but_keeps_the_rows:11227` | reshaped | `KR::test_a_card_run_ends` | a cancel that meets an escalation keeps the rows |
| `test_a_control_and_an_escalation_follow_c6_at_the_command:11257` | reshaped | `KR::test_a_card_run_ends`, `CN::test_an_ok_answer_is_printed_unchanged_and_exits_by_its_target` | the controls and the escalation follow the card's outcome; the exit by status is `CN`'s |
| `test_an_uncontrolled_card_run_holds_its_lease_then_releases_it:11285` | reshaped | `KR::test_a_done_run_is_held_recorded_driven_and_released_in_order` | the lease is held, then released |
| `test_a_card_walk_that_raises_releases_its_lease:11324` | reshaped | `KR::test_a_drive_that_raises_releases_the_hold_and_writes_no_outcome` | a walk that raises releases the hold |
| `test_a_resumed_card_run_paused_mid_phase_parks_and_releases_its_lease:11368` | reshaped | `VT::test_the_run_ends_as_the_walk_and_the_stop_say` | row `paused`; labelled `run`, but the subject is the resume |
| `test_a_resumed_card_run_cancelled_mid_phase_is_closed_for_good:11402` | reshaped | `VT::test_the_run_ends_as_the_walk_and_the_stop_say` | row `canceled` |
| `test_a_resumed_card_walk_that_raises_releases_its_lease:11428` | reshaped | `VT::test_a_drive_that_raises_releases_the_hold_and_leaves_the_started_rows` | labelled `run`, but the subject is the resume |
| `test_refuse_claimed_names_the_kind_and_the_live_holder:11460` | reshaped | `DE::test_a_claimed_key_names_its_holder_its_heartbeat_age_and_unlit_pause`, `CF::test_a_card_another_live_run_claims_is_refused_leaving_nothing_written` | the liveness of the holder is the adapter's (Finding 32) |
| `test_refuse_claimed_passes_the_runs_own_claims_unclaimed_keys_and_dead_ones:11481` | reshaped | `tests/modules/runstore/adapters/test_db_run_reads.py::test_a_live_claim_is_the_first_held_key_of_another_run` | liveness and own-run exclusion over real rows are runstore's `FindLiveClaim` (Finding 32) |
| `test_refuse_claimed_for_an_unseen_project_creates_no_project_row:11495` | reshaped | `tests/modules/runstore/adapters/test_db_run_reads.py::test_reads_of_a_missing_database_create_nothing` | no project row is created by a read (Finding 32) |
| `test_run_lease_turns_a_held_claim_into_claimed_error_and_takes_nothing:11529` | reshaped | `KR::test_a_refused_hold_is_translated_with_nothing_written` | row `claim-taken-after-preflight`; that a refused hold takes nothing is `tests/modules/runstore/adapters/test_db_run_holds.py::test_a_live_lease_refuses_a_second_hold_with_nothing_taken` (Finding 33) |
| `test_run_lease_turns_a_held_lease_into_c10s_run_is_live_error:11558` | reshaped | `KR::test_a_refused_hold_is_translated_with_nothing_written`, `DE::test_a_run_still_live_names_its_holder_its_heartbeat_age_and_unlit_status` | row `lease-held`; the text names `unlit status` |
| `test_run_lease_releases_its_claims_and_lease_when_the_body_raises:11578` | reshaped | `KR::test_a_drive_that_raises_releases_the_hold_and_writes_no_outcome`, `PR::test_hold_releases_on_an_exception_and_lets_it_through` | claims, then lease, is the adapter's order (Finding 33) |
| `test_a_card_run_is_refused_while_another_live_run_claims_the_card:11620` | reshaped | `CF::test_a_card_another_live_run_claims_is_refused_leaving_nothing_written`, `RN::test_run` | row `a card another run claims` of `RN` |
| `test_a_claim_taken_after_the_preflight_is_refused_leaving_no_run_dir:11662` | reshaped | `KR::test_a_refused_hold_is_translated_with_nothing_written` | row `claim-taken-after-preflight` |
| `test_a_dead_claim_does_not_refuse:11692` | reshaped | `tests/modules/runstore/adapters/test_db_run_reads.py::test_a_live_claim_is_the_first_held_key_of_another_run`, `tests/modules/runstore/application/test_find_live_claim.py::test_liveness_is_judged_at_the_clocks_now_on_this_host`, `tests/modules/runstore/domain/test_lease_row.py::test_is_live`, `PR::test_live_claim_skips_the_excluded_runs_holders_and_is_none_with_no_claims` | proved in links: a claim under a lease judged dead is skipped over real rows, and the judgement is the lease row's |
| `test_the_lease_is_bound_before_the_first_journal_line:11718` | reshaped | `KR::test_recorded_holds_then_records_started_and_yields_the_token` | the lease is bound before the run row is written |
| `test_a_card_run_releases_its_claims_on_every_exit:11753` | reshaped | `KR::test_a_done_run_is_held_recorded_driven_and_released_in_order`, `KR::test_a_drive_that_raises_releases_the_hold_and_writes_no_outcome` | the claims are released on every exit |
| `test_a_lease_lost_mid_walk_is_an_envelope_at_exit_3:11797` | reshaped | `CN::test_a_lost_lease_is_an_envelope_at_exit_3` | the raise from real rows is Finding 70's |
| `test_a_busy_store_mid_walk_is_a_store_busy_envelope_at_exit_3:11858` | reshaped | `CN::test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning` | row `records-refused-store-busy`; the raise from real rows is Finding 70's |
| `test_resume_takes_over_a_dead_lease_and_says_so:11919` | reshaped | `VT::test_a_displaced_dead_holder_is_reported_under_took_over`, `VS::test_a_dead_lease_does_not_block_a_resume` | |
| `test_a_resume_refuses_a_card_another_live_run_claims_and_writes_nothing:11946` | reshaped | `VT::test_a_refusal_before_the_hold_holds_and_writes_nothing` | row `claimed` |
| `test_a_resume_refuses_a_claimed_card_before_opening_the_store:11981` | reshaped | `VT::test_a_refusal_before_the_hold_holds_and_writes_nothing` | row `claimed`: no lease event is recorded |
| `test_a_resume_that_loses_the_lease_race_is_run_is_live_and_writes_nothing:12007` | reshaped | `VT::test_a_live_holder_or_claim_met_on_entry_is_refused_with_nothing_written` | row `lease` |
| `test_status_lists_the_claims_of_the_live_lease:12044` | reshaped | `R::test_the_lease_requests_and_claims_are_read_as_stored`, `I::test_status` | rows `live`, `stale`; rows `live-local-lease`, `stale-lease-claims-hidden` |
| `test_readers_never_take_a_lease_or_a_lock:12064` | reshaped | `R::test_reading_writes_nothing`, `RR::test_reading_writes_nothing`, `RL::test_reading_writes_nothing`, `RN::test_a_refusal_is_the_same_with_or_without_dry_run`, `DY::test_a_board_preview_checks_no_claim` | the status and `runs` halves; `logs` half: `RL::test_reading_writes_nothing`; the dry run half: under another run's live claim the board previews, every row of the databases the same before and after |
| `test_a_done_card_run_leaves_one_done_comment_on_the_card_only:12137` | reshaped | `KR::test_a_card_run_ends`, `KC::test_the_outcome_comment_is_chosen_by_the_walk_s_status_first` | rows `done`: one comment, on the card only |
| `test_an_escalated_card_run_leaves_one_escalation_comment_with_the_phase:12156` | reshaped | `KR::test_a_card_run_ends`, `KC::test_the_outcome_comment_is_chosen_by_the_walk_s_status_first` | rows `escalated`: keyed by the hold's token |
| `test_a_cancelled_card_run_leaves_one_cancelled_comment_naming_run_card:12175` | reshaped | `KR::test_a_card_run_ends`, `KC::test_a_cancel_comment_relaunches_with_unlit_run_card` | row `canceled`: `unlit run --card <id>` with the run's branch prefix and base ([deviation](../engine-deviations.md#a-relaunch-comment-carries-the-branch-prefix-and-the-base)); the `cancel` command itself is story S8's |
| `test_a_paused_card_run_leaves_no_comment:12199` | reshaped | `KR::test_a_card_run_ends`, `KC::test_the_outcome_comment_is_chosen_by_the_walk_s_status_first` | rows `paused`, `stopped-by-a-pause`; the `pause` command itself is story S8's |
| `test_a_card_cancel_that_meets_an_escalation_comments_the_escalation:12214` | reshaped | `KR::test_a_card_run_ends`, `KC::test_the_outcome_comment_is_chosen_by_the_walk_s_status_first` | rows `cancel-meets-escalation`, `escalated-under-a-cancel` |
| `test_a_card_comment_the_board_refuses_is_a_warning_and_changes_nothing_else:12233` | reshaped | `KR::test_a_card_run_ends` | row `board-refuses-comment`: one warning after the drive's; status, rows and the other keys unchanged |
| `test_watch_single_run_lines_are_journal_lines_plus_gseq:12327` | reshaped | `RW::test_read`, `LW::test_watch_lines`, `IW::test_watch`, `CW::test_watch_renders_the_controllers_answer` | row `one-run`; row `since-zero-keeps-every-row`, `LW::test_a_lines_keys_are_the_journal_lines_then_gseq`; row `run`; row `shown-pretty` |
| `test_watch_since_filters_each_runs_own_seq:12358` | reshaped | `LW::test_watch_lines`, `IW::test_watch` | row `since-filters-each-runs-own-seq`; row `since` |
| `test_watch_refuses_a_negative_since:12386` | reshaped | `LW::test_check_watch_request_refuses_in_am_s_order`, `IW::test_watch` | row `since-negative`; rows `since-negative`, `since-negative-follow` |
| `test_watch_unknown_run_refuses_and_creates_nothing:12395` | reshaped | `RW::test_check_run`, `RW::test_with_no_database_nothing_is_created`, `IW::test_watch`, `XW::test_watch` | row `unknown`; rows `check-run`, `read-run`; row `unknown-run`; row `unknown-run` |
| `test_watch_known_run_with_no_events_is_empty:12407` | reshaped | `RW::test_check_run`, `IW::test_watch` | row `known-by-runs-row-only`; row `empty` |
| `test_watch_run_known_only_by_lease_events_is_listed:12423` | reshaped | `RW::test_check_run` | row `known-by-lease-events` |
| `test_events_watch_and_export_serve_a_run_with_no_journal_file:12434` | left | `RE::test_a_run_with_no_journal_file_is_served_from_the_database`, `RW::test_a_run_with_no_journal_file_is_served_from_the_database` | the `events` half: `RE::test_a_run_with_no_journal_file_is_served_from_the_database`; `export`: not brought over; `watch` half: `RW::test_a_run_with_no_journal_file_is_served_from_the_database` |
| `test_watch_path_like_run_ids_are_unknown_runs:12459` | reshaped | `RW::test_check_run`, `XW::test_watch` | rows `dotdot-escape`, `slash`, `dot`, `dotdot`, `empty` (a bad journal above `runs/` is never read); row `path-like-run` |
| `test_watch_all_and_all_projects_read_every_project_in_gseq_order:12472` | reshaped | `RW::test_read`, `IW::test_watch`, `CW::test_watch_renders_the_controllers_answer` | row `every-project-in-gseq-order`; row `all`; rows `arguments-all`, `arguments-all-projects`, `arguments-both` |
| `test_watch_project_reads_only_that_projects_runs:12497` | reshaped | `RW::test_read`, `IW::test_watch` | rows `one-project`, `project-unknown`; row `project-located` |
| `test_watch_project_matches_relative_and_symlinked_spellings:12519` | reshaped | `RW::test_read`, `IW::test_watch`, `XW::test_watch` | rows `one-project-dotdot-spelling`, `project-missing`; rows `project-located`, `project-not-a-folder-still-read` (Finding 29); row `project-missing` |
| `test_watch_all_with_no_database_returns_empty_and_creates_nothing:12541` | reshaped | `RW::test_with_no_database_nothing_is_created`, `XW::test_watch` | rows `read-all`, `read-project`, `poll-all`, `poll-project`; rows `all-empty`, `all-projects-empty`, `project-empty` |
| `test_watch_reads_past_a_writer_holding_a_write_transaction:12551` | reshaped | `RW::test_reads_past_a_writer_holding_a_write_transaction` | rows `read`, `poll` |
| `test_watch_selector_refusals:12590` | moved | `LW::test_check_watch_request_refuses_in_am_s_order`, `IW::test_watch` | the 11 rows, `run-project` to `since-alone`; the refused rows `project-with-run`, `project-with-all`, `exactly-one-*` and their `-follow` rows |
| `test_watch_hello_is_schema_2:12657` | reshaped | `LW::test_watch_hello_is_schema_2`, `IW::test_watch_follows` | rows `recorded`, `no-database-keeps-store-id-none`; rows `hello-*` |
| `test_logs_hello_stays_schema_1:12701` | moved | `LL::test_logs_hello_stays_schema_1` | |
| `test_watch_schema_2_replays_legacy_cancelled_unchanged:12707` | reshaped | `LW::test_watch_lines`, `IW::test_watch_follows` | row `legacy-cancelled-unchanged`; row `legacy-cancelled-unchanged` |
| `test_watch_follow_hello_line_shape:12726` | reshaped | `IW::test_watch_follows`, `CW::test_watch_streams` | rows `hello-run`, `hello-all`, `hello-project`; rows `hello-then-lines`, `pretty-changes-no-stream-byte` |
| `test_watch_follow_refusal_prints_envelope_and_no_stream:12755` | reshaped | `IW::test_watch`, `CW::test_watch_renders_the_controllers_answer`, `XW::test_watch` | the `-follow` refused rows; row `refused-pretty`; rows `unknown-run-follow`, `since-negative-follow` |
| `test_watch_follow_observes_an_event_inserted_after_start:12812` | reshaped | `IW::test_watch_follows` | row `backlog-then-new` (Finding 27) |
| `test_watch_follow_one_cursor_across_runs:12838` | reshaped | `IW::test_watch_follows` | row `one-cursor-across-runs` |
| `test_watch_follow_since_filtered_rows_advance_the_cursor:12872` | reshaped | `IW::test_watch_follows` | rows `filtered-rows-advance-cursor`, `filtered-quiet`: the polls' `after_seq` are the reader's recorded calls (Finding 27) |
| `test_watch_follow_all_picks_up_a_database_created_later:12927` | reshaped | `IW::test_watch_follows`, `RW::test_poll_reads_a_database_created_later` | row `database-created-later` |
| `test_watch_follow_project_picks_up_a_project_that_appears_later:12954` | reshaped | `IW::test_watch_follows`, `RW::test_poll` | row `project-appears-later`; rows `project-not-yet-recorded`, `project-found`, `project-id-kept` |
| `test_watch_follow_mid_stream_error_ends_with_stderr_line:12989` | reshaped | `IW::test_watch_follows`, `CW::test_watch_streams`, `RW::test_an_undecodable_row_raises` | rows `mid-stream-error`, `validation-mid-poll`, `busy-mid-stream`; row `broken`; rows `read`, `poll` |
| `test_watch_follow_ctrl_c_exits_zero_quietly:13018` | reshaped | `IW::test_watch_follows`, `CW::test_watch_streams` | row `ctrl-c-in-a-wait`; row `ctrl-c` |
| `test_watch_follow_closed_pipe_exits_zero_quietly:13036` | reshaped | `CW::test_watch_streams` | row `closed-pipe-after-hello` (Finding 22) |
| `test_watch_follow_closed_pipe_points_stdout_at_devnull:13056` | reshaped | `TL::test_silence_stdout` | row `a-pipe` (landed with card `d47a4cd8`; no new test) |
| `test_watch_follow_hello_on_an_empty_machine:13071` | reshaped | `IW::test_watch_follows`, `RW::test_start_reads_head_and_store_id`, `LW::test_start_cursor` | row `empty-machine`; row `no-database`; row `no-since-seq` |
| `test_watch_follow_from_now_hello_head_is_where_the_stream_starts:13088` | reshaped | `IW::test_watch_follows`, `LW::test_start_cursor` | row `from-now-starts-at-head` (`start` asked once, no backlog poll); row `from-now` |
| `test_watch_follow_start_read_failure_is_an_envelope:13130` | reshaped | `RW::test_a_newer_schema_is_refused_and_left_alone`, `IW::test_watch`, `XW::test_watch` | rows `check-run`, `read`, `start`, `poll`; rows `store-schema`, `store-schema-on-start`, `store-schema-on-start-all`; rows `newer-runs-db`, `newer-runs-db-follow` |
| `test_watch_one_shot_has_no_hello_fields:13158` | reshaped | `IW::test_watch` | row `no-hello-fields` |
| `test_watch_follow_silence_stdout_leaves_a_descriptorless_stdout_alone:13167` | reshaped | `TL::test_silence_stdout` | row `no-descriptor` (landed with card `d47a4cd8`; no new test) |
| `test_watch_from_now_refused_with_since:13235` | reshaped | `LW::test_check_watch_request_refuses_in_am_s_order`, `IW::test_watch`, `CW::test_watch_renders_the_controllers_answer` | rows `from-now-since-0`, `from-now-since-2`, `from-now-since-and-no-follow`; rows `from-now-with-since`, `from-now-with-since-follow`; row `refused-pretty` |
| `test_watch_from_now_refused_without_follow:13262` | reshaped | `LW::test_check_watch_request_refuses_in_am_s_order`, `IW::test_watch`, `XW::test_watch` | rows `from-now-without-follow`, `-all`, `-project`; row `from-now-without-follow`; row `from-now-without-follow` |
| `test_watch_from_now_keeps_existing_refusals_and_since_zero:13274` | reshaped | `LW::test_check_watch_request_accepts`, `IW::test_watch` | row `since-zero-without-from-now`; rows `unknown-run-follow-from-now`, `exactly-one-run-and-all`, `project-with-run`, `since-zero` |
| `test_watch_follow_from_now_skips_backlog:13312` | reshaped | `IW::test_watch_follows` | row `from-now-skips-backlog` |
| `test_watch_follow_all_from_now_emits_runs_created_later_in_full:13361` | reshaped | `IW::test_watch_follows` | row `all-from-now-runs-created-later` |
| `test_watch_follow_from_now_on_an_empty_machine_emits_every_later_event:13399` | reshaped | `IW::test_watch_follows`, `LW::test_start_cursor` | row `from-now-empty-machine`; row `empty-machine-from-now` |
| `test_watch_since_seq_one_shot_resumes_after_gseq:13435` | reshaped | `RW::test_read`, `IW::test_watch` | rows `after-seq`, `after-seq-at-head`, `after-seq-above-head`; rows `since-seq`, `since-seq-zero`, `unknown-run-follow` |
| `test_watch_from_now_refused_with_since_seq:13481` | reshaped | `LW::test_check_watch_request_refuses_in_am_s_order`, `IW::test_watch` | rows `from-now-since-seq-0`, `from-now-since-seq-2`; rows `from-now-with-since-seq`, `from-now-with-since-seq-follow` |
| `test_watch_since_seq_negative_refused:13507` | reshaped | `LW::test_check_watch_request_refuses_in_am_s_order`, `IW::test_watch`, `CW::test_a_usage_error_never_reaches_the_controller`, `XW::test_watch_usage_errors` | row `since-seq-negative`; rows `since-seq-negative`, `since-seq-negative-follow`; row `since-seq-not-an-integer`; row `since-seq-not-an-integer` |
| `test_watch_since_seq_refusal_order:13523` | reshaped | `LW::test_check_watch_request_refuses_in_am_s_order` | rows `since-before-since-seq`, `since-seq-before-from-now`, `from-now-since-before-since-seq`, `from-now-since-seq-before-no-follow`, `form-first` |
| `test_watch_follow_since_seq_resumes_then_follows_without_repeat:13555` | reshaped | `IW::test_watch_follows` | rows `since-seq-resumes-run`, `since-seq-resumes-all`, `since-seq-resumes-project` |
| `test_watch_follow_since_seq_above_head_resets_the_cursor:13606` | reshaped | `IW::test_watch_follows`, `LW::test_start_cursor` | rows `since-seq-at-head-no-reset`, `since-seq-above-head-resets`; rows `since-seq-at-head`, `since-seq-above-head` |
| `test_watch_follow_since_seq_reset_respects_selector_and_since:13652` | reshaped | `IW::test_watch_follows` | rows `reset-keeps-filters`, `reset-keeps-project` |
| `test_watch_follow_hello_store_id_tells_a_replaced_database:13696` | reshaped | `IW::test_watch_follows` | row `store-id-tells-replaced-database` |
| `test_watch_since_seq_and_since_both_filter:13729` | reshaped | `IW::test_watch_follows`, `IW::test_watch` | row `since-and-since-seq-both-filter`; row `since-and-since-seq` |
| `test_watch_follow_since_seq_project_created_later:13769` | reshaped | `IW::test_watch_follows` | row `since-seq-project-created-later` |
| `test_preflight_card_refuses_a_parentless_card_and_creates_no_run_directory:13845` | reshaped | `CF::test_a_parentless_card_is_refused_before_its_parent_or_the_clock_is_read` | row `a root card`; "no run directory" is `records.journal == []` |
| `test_preflight_card_refuses_a_card_another_live_run_claims:13857` | reshaped | `CF::test_a_card_another_live_run_claims_is_refused_leaving_nothing_written` | row `another run`; `_plant_lease` is `FakeRunRecords(claims=...)`; `_claim_rows` unchanged is the fake keeping its holders |
| `test_preflight_card_returns_the_run_it_would_record_and_writes_nothing:13879` | reshaped | `CF::test_a_card_run_returns_the_run_it_would_record_and_writes_nothing` | `fake_board.writes == []` is `board.board.writes == []`; no run directory, recorded run or claim row is `records.journal == []` |
| `test_preflight_card_records_the_suite_and_the_opt_out:13916` | moved | `CF::test_a_card_run_records_the_suite_and_the_opt_out` |  |
| `test_preflight_card_records_the_launcher_and_its_warning:13937` | moved | `CF::test_a_card_run_records_the_launcher_and_its_warning` |  |
| `test_run_card_and_its_detach_path_hand_the_suite_to_the_preflight:13966` | reshaped | `KR::test_a_card_run_ends`, `KR::test_commands_given_as_a_list_reach_the_driver_as_a_tuple_and_the_run_row_as_a_list`, `DX::test_every_run_argument_reaches_the_card_preflight` | the `run_card` half: `KR` (the service hands every flag to the preflight); the detach half: `DX` |
| `test_run_card_and_detach_card_hand_the_launcher_and_its_warning_to_preflight_card:13993` | reshaped | `KR::test_the_driver_is_built_once_from_the_recorded_started_run`, `DX::test_every_run_argument_reaches_the_card_preflight` | the `run_card` half: `KR` row `launcher-and-warning`; the detach half: `DX` |
| `test_inside_recorded_card_run_the_run_is_recorded_and_leased_but_not_driven:14051` | reshaped | `KR::test_a_done_run_is_held_recorded_driven_and_released_in_order` | the `started` rows are written under the hold before the driver is built |
| `test_leaving_recorded_card_run_on_an_error_releases_the_claim_and_lease_before_closing:14075` | reshaped | `KR::test_a_drive_that_raises_releases_the_hold_and_writes_no_outcome`, `PR::test_hold_releases_on_an_exception_and_lets_it_through` | claims, then lease, then the records closed is the adapter's (Finding 33) |
| `test_a_claim_taken_after_card_preflight_is_refused_on_entry_with_nothing_recorded:14094` | reshaped | `KR::test_a_refused_hold_is_translated_with_nothing_written` | row `claim-taken-after-preflight` |
| `test_run_card_hands_the_engine_the_lease_of_the_recorded_stage:14133` | reshaped | `KR::test_a_done_run_is_held_recorded_driven_and_released_in_order` | `controlled` runs the drive under the hold's token; the comment is posted before the release |
| `test_a_crashing_card_engine_still_releases_the_claim_and_lease_before_closing:14185` | reshaped | `KR::test_a_drive_that_raises_releases_the_hold_and_writes_no_outcome` | rows `runtime-error`, `keyboard-interrupt` |
| `test_check_run_targets_refuses_detach_with_dry_run:14288` | moved | `TG::test_a_bad_combination_of_targets_is_refused` | rows `detach-and-dry-run-milestone`, `detach-and-dry-run-card`, `detach-and-dry-run-board`; the use case refuses too: `RN::test_run` row `a detached dry run is refused` |
| `test_check_run_targets_accepts_detach_with_board:14304` | moved | `TG::test_an_accepted_combination_passes` | rows `board-detach`, `board-detach-with-prefix` |
| `test_check_run_targets_accepts_detach_with_card_or_milestone:14321` | moved | `TG::test_an_accepted_combination_passes` | rows `card-detach`, `milestone-detach` |
| `test_detach_with_dry_run_is_a_usage_error_that_detaches_nothing:14334` | reshaped | `CN::test_a_flag_refusal_is_a_usage_error_and_run_is_not_called`, `RN::test_run` | row `detach-with-dry-run`; row `a detached dry run is refused` of `RN` |
| `test_a_board_detach_preflight_refusal_is_an_envelope_that_forks_nothing:14398` | reshaped | `RN::test_a_refusal_is_the_same_with_or_without_detach`, `CN::test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning` | a refusal before the hand-off forks nothing |
| `test_a_board_detach_calls_detach_board_once_with_the_run_options:14420` | reshaped | `RN::test_run`, `CN::test_the_settled_values_reach_run` | row `a detached board run is handed off` of `RN`; row `detach` |
| `test_a_board_detach_exits_0_even_when_its_payload_reads_as_escalated:14458` | reshaped | `CN::test_an_ok_answer_is_printed_unchanged_and_exits_by_its_target` | row `detached-that-looks-escalated` |
| `test_run_help_and_examples_document_the_board_detach:14473` | reshaped | `CN::test_the_option_help_texts`, `CN::test_the_help_shows_the_targets_and_the_examples_and_hides_verify_from_env` | the `--detach` help names both logs and reports; the examples show the board's |
| `test_the_detached_child_adopts_the_lease_reports_then_releases_before_closing:14498` | reshaped | `HO::test_the_child_adopts_runs_the_engine_reports_then_releases` | the records closed after the release are `RunRecords.adopt`'s contract; the adoption over real rows is `tests/modules/runstore/adapters/test_db_run_holds.py::test_an_adopted_lease_writes_under_its_token` (`test_orchestrate.md` Finding 46) |
| `test_the_detached_child_reports_a_handled_error_and_releases:14537` | reshaped | `HO::test_the_child_reports_a_reported_error_under_the_lease_and_returns` | `am`'s `UnknownCardError` is not a `runs` error: rows `a-value-error`, `a-claim`, `a-refused-store` stand for `HANDLED` |
| `test_a_crashing_detached_child_writes_no_report_and_still_releases:14559` | reshaped | `HO::test_a_crashing_child_writes_no_report_and_still_releases` | |
| `test_release_handed_off_releases_the_claims_and_lease_and_closes:14580` | reshaped | `HO::test_a_refused_detach_releases_the_handed_off_lease_and_raises`, `PR::test_release_handed_off_is_journalled` | claims, then lease, then the records closed is the adapter's (`test_orchestrate.md` Finding 46) |
| `test_reset_records_a_stopped_run_canceled_through_one_journal_line:14660` | reshaped | `ZS::test_a_reset_holds_the_run_records_it_canceled_releases_then_reads_its_cards`, `ZC::test_reset` | row `reset`; both worktree rows: reset has no worktree port, so it cannot touch one; the one `run_upsert`, its `seq`, the lease row gone and the rebuilt status are the adapter's (Finding 46) |
| `test_reset_closes_a_run_that_never_saved_a_checkpoint:14711` | reshaped | `ZC::test_reset` | row `no-checkpoint` |
| `test_reset_journals_canceled:14725` | reshaped | `ZS::test_a_reset_holds_the_run_records_it_canceled_releases_then_reads_its_cards` | `record_run` gets `canceled`; the raw line is the adapter's (Finding 46) |
| `test_reset_closes_every_resettable_status_of_either_workflow:14745` | reshaped | `ZS::test_every_resettable_status_of_either_workflow_is_closed` | six rows |
| `test_reset_pretty_prints_an_indented_envelope:14762` | reshaped | `CZ::test_reset_renders_the_controllers_answer` | row `reset-pretty` |
| `test_reset_refuses_an_unknown_run_and_creates_no_run_directory:14781` | reshaped | `ZS::test_a_refused_reset_holds_and_writes_nothing`, `ZC::test_reset` | row `unknown-run`; no hold is "no run directory" |
| `test_reset_refuses_a_run_whose_lease_is_live_and_points_at_am_cancel:14811` | reshaped | `ZS::test_a_refused_reset_holds_and_writes_nothing`, `DE::test_a_reset_of_a_live_run_names_its_holder_its_heartbeat_age_and_unlit_cancel`, `ZE::test_is_live` | rows `live-this-host`, `live-another-host`; the liveness over real rows is the adapter's (Finding 44) |
| `test_reset_refuses_a_finished_run_and_writes_nothing:14840` | reshaped | `ZS::test_a_refused_reset_holds_and_writes_nothing` | rows `done-task`, `done-milestone` |
| `test_not_resettable_error_is_a_handled_cli_error:14864` | reshaped | `ZC::test_reset`, `DE::test_a_finished_run_is_not_resettable_and_points_at_unlit_run` | row `done`: handled is the controller's mapping |
| `test_reset_takes_over_a_dead_lease_and_names_its_holder:14874` | reshaped | `ZS::test_a_displaced_dead_holder_is_reported_under_took_over`, `ZC::test_reset` | row `took-over`; which lease is dead is the adapter's (Finding 44) |
| `test_reset_reports_already_for_either_spelling:14904` | reshaped | `ZS::test_an_already_canceled_run_is_held_and_released_with_nothing_written` | rows `canceled`, `cancelled` |
| `test_two_resets_of_one_run_leave_exactly_one_run_upsert:14928` | reshaped | `ZS::test_a_reset_holds_the_run_records_it_canceled_releases_then_reads_its_cards`, `ZS::test_an_already_canceled_run_is_held_and_released_with_nothing_written` | the second reset is the already-canceled row |
| `test_a_repeated_reset_reports_the_same_cards_and_writes_nothing:14954` | reshaped | `ZS::test_an_already_canceled_run_is_held_and_released_with_nothing_written` | the cards are still reported |
| `test_reset_lists_every_pair_it_checkpointed_in_order_a_done_card_included:14978` | reshaped | `ZS::test_each_checkpointed_pair_is_reported_with_the_run_a_relaunch_would_continue`, `ZK::test_checkpoint_cards_lists_each_card_and_workflow_once_in_order` | rows `done-card-included`, `ordered` |
| `test_reset_reports_open_in_null_when_its_own_row_is_the_newest:15000` | reshaped | `ZL::test_the_payload_reports_the_reset_and_what_a_relaunch_continues`, `ZS::test_each_checkpointed_pair_is_reported_with_the_run_a_relaunch_would_continue`, `ZK::test_latest_open_checkpoint_is_none_when_the_newest_row_is_in_a_canceled_run` | rows `own-row-is-open`, `none-open`; the newest-row rule is `runstore`'s: the run is recorded canceled before its cards are read, so its own row is never answered open |
| `test_reset_names_the_run_a_newer_bases_row_keeps_the_card_open_in:15031` | reshaped | `ZL::test_the_payload_reports_the_reset_and_what_a_relaunch_continues`, `ZS::test_each_checkpointed_pair_is_reported_with_the_run_a_relaunch_would_continue` | rows `another-run-keeps-it-open`, `another-run`, `only-its-own-pairs` |
| `test_reset_is_refused_at_take_lease_when_a_live_holder_slips_past_the_check:15074` | left | | a holder taking the lease between the check and the hold is a race inside one call that no edge can time (Finding 49) |
| `test_reset_rereads_the_status_under_the_lease_and_never_overwrites_done:15114` | left | | a run turning `done` between two reads of one call is a race no edge can time (Finding 49) |
| `test_reset_of_a_run_whose_journal_is_torn_mid_file_succeeds_and_leaves_the_file:15145` | left | | no journal file exists in `unlit`: the events are rows of `runs.db` (Finding 8) |
| `test_handled_takes_a_corrupt_journal_but_not_every_journal_error:15170` | left |  | `unlit` has no journal file; the members of `status`'s refusals are `I::test_status` rows `corrupt-journal` and `store-busy`, and `HANDLED` is the `run` command's table |
| `test_handled_takes_store_busy_error:15178` | reshaped | `CN::test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning`, `I::test_status` | row `records-refused-store-busy` of `CN`; row `store-busy` of `I` |
| `test_a_cancel_of_a_dead_run_points_at_am_resume_and_am_reset:15189` | reshaped | `ER::test_a_control_refusal_names_the_run_and_what_to_run_instead`, `QA::test_a_refused_request_writes_nothing`, `QC::test_cancel` | rows `dead-no-lease`, `dead-lease`; rows `no-lease`, `dead-lease`; row `dead-run` |
| `test_resume_refuses_a_reset_run_as_cancelled_and_writes_nothing:15219` | reshaped | `ZS::test_an_already_canceled_run_is_held_and_released_with_nothing_written`, `VS::test_a_refused_resume_reads_no_more_and_writes_nothing` | the reset half; row `reset-run` |
| `test_status_of_a_clean_run_is_checked_and_otherwise_unchanged:15380` | reshaped | `R::test_the_events_are_checked_unless_the_lease_is_live`, `I::test_status` | row `clean`; row `by-id-in-project` |
| `test_status_reports_a_run_hand_edited_to_cancelled_as_one_foreign_mismatch:15410` | reshaped | `R::test_the_events_are_checked_unless_the_lease_is_live` | row `hand-edited-cancelled` |
| `test_the_integrity_check_writes_no_row_and_no_file:15429` | reshaped | `R::test_reading_writes_nothing` | |
| `test_status_of_a_run_with_no_events_says_so_and_never_opens_a_journal:15446` | reshaped | `R::test_the_events_are_checked_unless_the_lease_is_live` | row `no-events`; Finding 8 |
| `test_status_of_a_clean_run_with_its_journal_file_gone_is_still_checked_clean:15467` | reshaped | `R::test_the_events_are_checked_unless_the_lease_is_live` | row `clean`: no journal file exists; Finding 8 |
| `test_an_event_payload_that_is_not_json_makes_the_events_unreadable:15480` | reshaped | `R::test_unreadable_events_say_why` | row `payload-not-json` |
| `test_events_without_a_run_upsert_are_unreadable_not_a_traceback:15498` | reshaped | `R::test_the_events_are_checked_unless_the_lease_is_live` | row `no-run-upsert`, `am`'s exact text |
| `test_an_event_payload_that_fails_validation_is_unreadable:15521` | reshaped | `R::test_unreadable_events_say_why` | row `validation-error` |
| `test_an_event_of_another_kind_is_skipped_by_the_check:15537` | reshaped | `R::test_the_events_are_checked_unless_the_lease_is_live` | row `other-kind-skipped` |
| `test_a_live_lease_is_not_checked_and_a_stale_one_is:15562` | reshaped | `R::test_the_events_are_checked_unless_the_lease_is_live`, `I::test_status` | rows `live`, `stale`; rows `live-local-lease`, `stale-lease-claims-hidden` |
| `test_a_live_lease_never_reads_the_events:15577` | reshaped | `R::test_the_events_are_checked_unless_the_lease_is_live` | row `live`: a `DbEvents` subclass whose `run_lines` raises is never reached |
| `test_a_detached_card_run_prints_one_envelope_and_leaves_the_lease_to_the_child:15597` | left |  | the listing it reads is `RR::test_a_projects_runs_newest_first_with_progress_and_project`'s; the lease a detached child keeps is the child's and is proved at the hand-off (`HO`) |
| `test_detach_honours_pretty:15636` | reshaped | `CN::test_an_ok_answer_is_indented_with_pretty` | the detach envelope is `engine_show`'s, indented with `--pretty` |
| `test_the_detached_card_child_reports_the_foreground_payload_then_releases:15651` | reshaped | `DX::test_the_detached_card_child_reports_the_foreground_payload_then_releases` | the report is `ok_report` of the payload a foreground run of the same board answers |
| `test_a_parentless_card_is_refused_the_same_with_or_without_detach:15691` | reshaped | `RN::test_a_refusal_is_the_same_with_or_without_detach`, `DX::test_a_card_preflight_refusal_opens_and_detaches_nothing` | `RN` row `a card with no parent`, `DX` row `parentless` |
| `test_a_claimed_card_is_refused_the_same_with_or_without_detach:15709` | reshaped | `RN::test_a_refusal_is_the_same_with_or_without_detach`, `DX::test_a_card_preflight_refusal_opens_and_detaches_nothing` | `RN` row `a card another run claims`, `DX` row `claimed` |
| `test_a_failed_detach_releases_the_claim_and_lease_and_prints_no_detached_envelope:15741` | reshaped | `DX::test_a_failed_detach_releases_the_claims_and_lease`, `HO::test_a_refused_detach_releases_the_handed_off_lease_and_raises` | the error is `DetachRefusedError`, not an `OSError` ([engine-deviations.md](../engine-deviations.md#a-refused-detach-raises-detachrefusederror)); no envelope: `RN::test_a_refused_detach_propagates_from_run`, and `CN::test_a_runtime_error_from_run_is_not_caught` (the command catches no error outside its refusals) |
| `test_a_run_log_that_cannot_be_created_releases_through_the_recorded_stage:15761` | reshaped | `DX::test_a_run_log_that_cannot_be_opened_releases_through_the_recorded_stage` | the error is `DetachRefusedError`, not an `OSError` ([engine-deviations.md](../engine-deviations.md#a-refused-detach-raises-detachrefusederror)) |
| `test_a_failed_lease_pid_update_aborts_the_child_and_releases:15788` | left | — | `set_holder` fails only on a busy or broken store; the store's busy retry sleeps on the real clock and a broken store fails `release_handed_off` the same way, so no edge reaches it |
| `test_a_card_run_without_detach_still_prints_its_full_payload:15812` | reshaped | `CN::test_an_ok_answer_is_printed_unchanged_and_exits_by_its_target` | row `card-done`: the full payload is printed unchanged |
| `test_run_help_and_examples_document_detach:15833` | reshaped | `CN::test_the_option_help_texts` | the `--detach` help |
| `test_already_done_lists_finished_stories_and_subtasks:15843` | reshaped | `AD::test_a_finished_story_is_one_story_entry_and_its_subtasks_are_not_listed` |  |
| `test_already_done_omits_out_of_play_cards_and_they_never_run:15853` | reshaped | `AD::test_an_out_of_play_story_is_not_listed` |  |
| `test_already_done_omits_an_out_of_play_story_even_with_finished_subtasks:15865` | reshaped | `AD::test_an_out_of_play_story_is_not_listed` |  |
| `test_check_run_targets_refuses_story_with_another_target:15885` | moved | `TG::test_a_bad_combination_of_targets_is_refused` | rows `story-and-board`, `story-and-card`, `story-and-milestone` |
| `test_check_run_targets_refuses_a_blank_story:15902` | moved | `TG::test_a_bad_combination_of_targets_is_refused` | rows `empty-story`, `blank-story` |
| `test_check_run_targets_refuses_story_without_branch_prefix:15914` | moved | `TG::test_a_bad_combination_of_targets_is_refused` | row `no-prefix-story` |
| `test_check_run_targets_refuses_max_concurrent_with_story:15930` | moved | `TG::test_a_bad_combination_of_targets_is_refused` | rows `max-concurrent-one-with-story`, `max-concurrent-four-with-story`, `max-concurrent-zero-with-story` |
| `test_check_run_targets_accepts_story_with_dry_run_or_detach:15953` | moved | `TG::test_an_accepted_combination_passes` | rows `story`, `story-dry-run`, `story-detach` |
| `test_check_run_targets_refuses_story_dry_run_with_detach:15962` | moved | `TG::test_a_bad_combination_of_targets_is_refused` | row `detach-and-dry-run-story`; the use case refuses too: `RN::test_run` row `a detached dry run is refused` |
| `test_check_run_targets_names_story_when_no_target_is_given:15977` | moved | `TG::test_a_bad_combination_of_targets_is_refused` | row `no-target` |
| `test_dry_run_story_previews_only_that_story_with_no_integrate:16060` | reshaped | `DY::test_a_story_preview_shows_only_that_story_with_no_integrate` | CLI and real `brd`/git → the service over the wired program; "writes nothing" → every row of the databases and the refs the same before and after, no `git` run |
| `test_dry_run_story_roots_the_story_where_the_real_run_would:16120` | reshaped | `DY::test_a_story_preview_roots_the_story_where_the_real_run_would` | rows `done-tip-local`, `done-tip-gone`, `canceled-blocker` |
| `test_dry_run_story_roots_on_a_merged_base_for_two_done_blockers:16168` | reshaped | `DY::test_a_story_preview_roots_on_a_merged_base_for_two_done_blockers` | CLI and real `brd`/git → the service over the wired program; "writes nothing" → every row of the databases and the refs the same before and after, no `git` run but the lookup of each blocker's tip |
| `test_dry_run_story_with_nothing_to_run_has_no_level:16202` | reshaped | `DY::test_a_story_with_nothing_to_run_previews_no_level` | rows `todo-done`, `done-done`, `canceled-todo` |
| `test_dry_run_story_refuses_an_open_blocker_before_any_lookup:16225` | reshaped | `DY::test_a_story_preview_refuses_an_open_blocker_before_any_lookup` | CLI and real `brd`/git → the service over the wired program; "writes nothing" → every row of the databases and the refs the same before and after, no `git` run |
| `test_dry_run_story_refuses_a_needle_that_is_not_one_story:16245` | reshaped | `DY::test_a_story_preview_refuses_a_needle_that_is_not_one_story` | rows `none`, `several`, `milestone`, `milestone title`, `subtask` |
| `test_dry_run_story_refuses_a_blocker_cycle_anywhere_in_the_milestone:16266` | reshaped | `DY::test_a_story_preview_refuses_a_cycle_anywhere_in_the_milestone` | two stories block each other on the board, so the census refuses with `CensusOrderError`; `am` patched the census |
| `test_story_usage_errors_exit_2_and_dispatch_nothing:16412` | reshaped | `CN::test_a_flag_refusal_is_a_usage_error_and_run_is_not_called`, `TG::test_a_bad_combination_of_targets_is_refused` | rows `no-target`, `two-targets`, `missing-prefix` |
| `test_a_story_run_calls_run_story_once_with_the_run_options:16431` | reshaped | `CN::test_the_settled_values_reach_run` | row `story` |
| `test_an_escalated_story_run_exits_escalated:16465` | reshaped | `CN::test_an_ok_answer_is_printed_unchanged_and_exits_by_its_target` | row `story-escalated` |
| `test_a_stopped_or_nothing_to_run_story_exits_0:16478` | reshaped | `CN::test_an_ok_answer_is_printed_unchanged_and_exits_by_its_target` | rows `milestone-stopped`, `milestone-done`, `milestone-nothing-to-run`: a story and a milestone share the rule |
| `test_story_refusals_are_the_error_envelope_with_exit_3:16500` | reshaped | `CN::test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning` | rows `story-not-found`, `story-blocked` |
| `test_a_story_dry_run_prints_its_preview_and_writes_nothing:16539` | reshaped | `CN::test_an_ok_answer_is_printed_unchanged_and_exits_by_its_target`, `CN::test_the_settled_values_reach_run`, `RN::test_run` | row `preview`; row `dry-run-keeps-the-settled-values`; row `a story is previewed` of `RN` |
| `test_a_story_dry_run_refusal_is_an_envelope_with_exit_3:16562` | reshaped | `CN::test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning`, `RN::test_run` | rows `story-not-found`, `story-blocked`; row `an unknown story` of `RN` |
| `test_story_detach_dispatches_detach_story_with_the_run_options:16582` | reshaped | `RN::test_run`, `CN::test_the_settled_values_reach_run` | row `a detached story run is handed off` of `RN`; row `detach` |
| `test_run_help_and_examples_document_the_story_option:16620` | reshaped | `CN::test_the_help_shows_the_targets_and_the_examples_and_hides_verify_from_env` | the `--story` option and the example |
| `test_verify_from_env_reaches_run_card:16667` | reshaped | `SE::test_settle`, `VE::test_with_the_flag_the_suite_is_the_variable_s_list` | `SE` row `from-env-suite`; the command's rendering is Finding 65 |
| `test_verify_from_env_round_trips_hostile_values_to_run_card:16679` | reshaped | `SE::test_settle`, `VE::test_with_the_flag_the_suite_is_the_variable_s_list` | `SE` row `from-env-hostile`; `VE` row `hostile-values-round-trip` |
| `test_verify_from_env_accepts_an_empty_list:16695` | reshaped | `SE::test_settle`, `VE::test_with_the_flag_the_suite_is_the_variable_s_list` | `SE` row `from-env-empty-list` (Finding 64); `VE` row `empty-list` |
| `test_resume_verify_from_env_reaches_resume_run:16707` | reshaped | `CV::test_the_flag_options_reach_the_command`, `VC::test_resume`, `VC::test_a_suite_from_the_environment_reaches_the_resumed_run` | `CV` row `verify-from-env-before-run-id`; `VC` row `from-env-suite` |
| `test_verify_from_env_with_the_variable_unset_is_a_usage_error:16731` | reshaped | `SE::test_settle`, `VE::test_a_bad_from_env_is_refused_and_never_echoes_the_value` | `SE` row `from-env-unset`; `VE` row `unset` |
| `test_verify_from_env_with_a_bad_value_is_a_usage_error_that_never_echoes_it:16746` | reshaped | `SE::test_settle`, `VE::test_a_bad_from_env_is_refused_and_never_echoes_the_value` | `SE` row `from-env-bad-value` |
| `test_resume_verify_from_env_with_a_bad_value_is_a_usage_error:16760` | reshaped | `VE::test_a_bad_from_env_is_refused_and_never_echoes_the_value`, `CV::test_a_flag_refusal_is_a_usage_error_naming_the_option` | `CV` row `from-env`: exit 2, the value not printed |
| `test_verify_from_env_and_verify_together_are_a_usage_error:16774` | reshaped | `SE::test_settle`, `VE::test_a_bad_from_env_is_refused_and_never_echoes_the_value` | `SE` row `from-env-with-verify`; `VE` row `with-verify` |
| `test_am_verify_json_is_popped_before_run_card_runs:16785` | reshaped | `BS::test_forget_verify_json_removes_only_the_variable` | `main` removes `UNLIT_VERIFY_JSON` for every command (Finding 63) |
| `test_a_stray_am_verify_json_is_popped_and_ignored_without_the_flag:16797` | reshaped | `BS::test_forget_verify_json_removes_only_the_variable`, `VE::test_without_the_flag_the_suite_is_verify` | `VE` rows `a-stray-raw-is-not-read`, `a-stray-bad-raw-is-not-refused` |
| `test_verify_from_env_is_hidden_from_help:16811` | reshaped | `CV::test_the_harness_timeout_help_and_the_hidden_verify_from_env` | the `run` half is Finding 65 |
| `test_the_argv_warning_ends_a_card_payloads_warnings:16841` | reshaped | `CN::test_the_argv_warning_ends_every_ok_payload` | row `after-the-isolation-warning` |
| `test_the_argv_warning_reaches_a_detached_hand_off_payload:16858` | reshaped | `CN::test_the_argv_warning_ends_every_ok_payload` | row `detached-key-created` |
| `test_the_argv_warning_ends_a_resume_payloads_warnings:16879` | reshaped | `CV::test_the_argv_warning_ends_a_resume_payloads_warnings` |  |
| `test_without_an_obj_payloads_are_unchanged:16891` | reshaped | `CN::test_no_argv_warning_leaves_the_payload_unchanged`, `T::test_with_warnings_appends_to_a_copy` | no warning leaves the payload unchanged |
| `test_argv_warnings_never_reach_an_error_envelope:16907` | reshaped | `CN::test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning`, `CV::test_a_resume_refusal_carries_no_argv_warning` | a refusal carries no argv warning |
| `test_entry_runs_the_guard_first_and_hands_its_warning_to_the_command:16924` | reshaped | `XA::test_a_failed_reexec_leaves_the_argv_warning_on_the_app`, `XA::test_a_command_with_no_verify_is_never_reexecuted` | the guard runs before the command and its warning reaches the app |
| `test_the_am_script_targets_entry:16949` | left |  | the console script is `unlit` (`pyproject.toml`), its entry `unlit.bootstrap.main:main`, proved by `XA::test_a_command_with_no_verify_is_never_reexecuted` |
| `test_verify_from_env_reaches_every_run_branch:16970` | reshaped | `CN::test_the_flags_reach_settle_as_typed`, `SE::test_settle` | row `verify-from-env`; row `from-env-suite` |
| `test_the_production_runner_factory_launches_through_the_recorded_mode:17008` | reshaped | `KR::test_the_driver_is_built_once_from_the_recorded_started_run`, `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[signals_bwrap_foreground]` | the run row reaches the driver; `WorkflowSubtaskWalker`, in `unlit/bootstrap/`, hands its launcher to the harness |
| `test_the_production_runner_factory_refuses_a_run_with_no_row:17041` | left | | by construction: the driver is built from the run row the card run recorded, so no run without a row reaches it; none, by design |
| `test_cli_imports_the_launcher_module_and_not_run_direct:17054` | left |  | `run` reaches isolation only through `Settle`: it imports no launcher module |
| `test_run_refuses_an_unknown_isolation_mode_as_a_usage_error:17073` | reshaped | `CN::test_a_typer_usage_error_calls_nothing` | row `isolation-bogus` |
| `test_run_hands_the_isolation_request_to_resolve_isolation:17097` | reshaped | `FS::test_the_isolation_asked_is_the_settled_one`, `SE::test_settle` | the request handed on is the settled one |
| `test_an_isolation_mode_this_host_cannot_start_is_refused_before_anything_is_written:17125` | reshaped | `SE::test_settle`, `FS::test_an_unavailable_isolation_runs_no_git`, `CN::test_a_settle_refusal_is_an_envelope_at_exit_3_and_run_is_not_called` | row `isolation-unavailable`; row `isolation` |
| `test_a_dry_run_accepts_isolation_and_probes_nothing:17163` | reshaped | `SE::test_settle`, `FS::test_the_isolation_asked_is_the_settled_one`, `RN::test_a_dry_run_reads_no_run_only_value` | row `dry-run-probes-nothing` |
| `test_a_card_run_records_the_resolved_mode_and_warning:17190` | reshaped | `CN::test_the_settled_values_reach_run`, `KR::test_the_driver_is_built_once_from_the_recorded_started_run` | row `every-settled-value`; row `launcher-and-warning` |
| `test_the_fallback_warning_reaches_every_run_envelope_once:17234` | reshaped | `RN::test_run` | rows `an-isolation-warning-ends-a-reported-run`, `a-board-run-s-warning-is-top-level-only` |
| `test_run_hands_the_resolved_mode_and_warning_to_every_run_branch:17269` | reshaped | `CN::test_the_settled_values_reach_run`, `RN::test_run` | row `every-settled-value`; rows `an-isolation-warning-ends-a-reported-run`, `an-isolation-warning-ends-a-detached-hand-off` |
| `test_a_task_resume_re_probes_the_recorded_mode_and_keeps_it:17327` | reshaped | `VS::test_the_isolation_is_decided_before_anything_is_written` | row `task-bwrap-re-probed`; the adapter's own translation is Finding 61 |
| `test_a_milestone_resume_re_probes_the_recorded_mode_and_hands_it_on:17343` | reshaped | `VS::test_the_isolation_is_decided_before_anything_is_written` | row `milestone-unshare-re-probed` |
| `test_a_resume_whose_recorded_mode_cannot_start_is_refused_and_writes_nothing:17361` | reshaped | `VS::test_an_isolation_this_host_cannot_start_is_refused_before_anything_is_written`, `DE::test_an_unavailable_isolation_names_the_probe_and_the_way_out`, `VC::test_resume` | rows `task`, `milestone`; row `isolation-unavailable` |
| `test_resume_isolation_none_runs_an_isolated_task_run_direct_without_probing:17400` | reshaped | `VS::test_the_isolation_is_decided_before_anything_is_written` | row `task-none-skips-the-probe` |
| `test_resume_isolation_none_hands_direct_to_a_milestone_resume:17417` | reshaped | `VS::test_the_isolation_is_decided_before_anything_is_written` | row `milestone-none-skips-the-probe` |
| `test_resume_isolation_none_clears_a_recorded_fallback_warning:17442` | reshaped | `VS::test_the_isolation_is_decided_before_anything_is_written` | row `task-none-clears-a-fallback-warning` |
| `test_a_resume_of_an_auto_fallback_run_keeps_its_warning_before_the_replaced_suite:17461` | reshaped | `VS::test_the_isolation_is_decided_before_anything_is_written`, `VW::test_with_trailing_warnings` | row `milestone-direct-keeps-its-fallback-warning`; row `appended-in-order` |
| `test_resume_isolation_accepts_only_none:17485` | reshaped | `CV::test_a_usage_error_calls_nothing` | rows `isolation-bwrap`, `isolation-unshare`, `isolation-auto`, `isolation-bogus` |
| `test_resume_without_isolation_hands_none_to_resume_run:17498` | reshaped | `CV::test_the_options_reach_the_command` | row `no-isolation` |
| `test_the_agent_phase_sets_are_the_declared_workflows_agent_phases:17527` | reshaped | `AN::test_agent_phase_names_are_the_agent_phases_in_declared_order_each_once`, `tests/modules/workflow/application/services/test_declared_workflows_service.py::test_the_agent_phase_names_are_the_declared_workflows_agent_phases` | `runs` receives the sets injected as `AgentPhases` (Finding 62) |
| `test_harness_timeout_parse_no_flag_is_none_and_empty:17545` | moved | `HT::test_no_value_gives_no_default_and_no_phase` | |
| `test_harness_timeout_parse_bare:17552` | moved | `HT::test_a_bare_value_is_the_run_default` | |
| `test_harness_timeout_parse_per_phase:17556` | moved | `HT::test_a_phase_value_sets_that_phase` | |
| `test_harness_timeout_parse_repeated_mixes_bare_and_phases:17560` | moved | `HT::test_bare_and_phase_values_mix` | |
| `test_harness_timeout_parse_is_order_independent:17567` | moved | `HT::test_the_order_does_not_matter` | |
| `test_harness_timeout_parse_accepts_the_bounds:17572` | moved | `HT::test_the_bounds_are_accepted` | |
| `test_harness_timeout_parse_accepts_resolve_only_with_the_milestone_phases:17577` | moved | `HT::test_resolve_is_accepted_only_with_the_milestone_phases` | |
| `test_harness_timeout_parse_refuses_each_bad_value:17624` | moved | `HT::test_each_bad_value_is_refused_naming_the_option` | the hint is `RunFlagError.option` |
| `test_harness_timeout_parse_lists_the_milestone_phases_in_declared_order:17632` | moved | `HT::test_an_unknown_phase_lists_the_milestone_phases_in_declared_order` | |
| `test_preflight_card_records_the_harness_timeouts:17646` | moved | `CF::test_a_card_run_records_its_harness_timeouts` |  |
| `test_card_entry_points_forward_harness_timeouts_to_preflight_card:17678` | reshaped | `KR::test_the_driver_is_built_once_from_the_recorded_started_run`, `DX::test_every_run_argument_reaches_the_card_preflight` | the `run_card` half: `KR` rows `default-and-per-phase`, `per-phase-alone`; the detach half: `DX` |
| `test_run_passes_harness_timeouts_through:17769` | reshaped | `SE::test_settle` | row `harness-timeouts`; handing them to every branch is Finding 65 |
| `test_run_without_harness_timeout_passes_no_new_keys:17783` | reshaped | `SE::test_settle` | row `no-harness-timeout` |
| `test_run_refuses_a_bad_harness_timeout_with_exit_2_and_calls_nothing:17820` | reshaped | `SE::test_settle`, `FS::test_a_flag_refusal_locates_nothing_and_reads_no_profile` | `SE` row `flag-refused-timeout`; `FS` row `timeout`; the exit 2 is Finding 65 |
| `test_run_refuses_an_unknown_phase_and_lists_the_agent_phases:17841` | reshaped | `SE::test_settle` | rows `card-refuses-resolve`, `story-refuses-resolve` |
| `test_milestone_and_board_runs_accept_resolve:17859` | reshaped | `SE::test_settle` | rows `milestone-accepts-resolve`, `board-accepts-resolve` |
| `test_a_milestone_run_lists_resolve_among_the_agent_phases:17872` | reshaped | `SE::test_settle` | row `milestone-lists-resolve` |
| `test_run_dry_run_ignores_a_valid_harness_timeout:17892` | reshaped | `RN::test_a_dry_run_reads_no_run_only_value`, `CN::test_the_settled_values_reach_run` | row `dry-run-keeps-the-settled-values` |
| `test_run_dry_run_still_refuses_a_malformed_harness_timeout:17916` | reshaped | `SE::test_settle` | row `dry-run-refuses-a-malformed-timeout`; the command's half is Finding 65 |
| `test_a_bad_run_target_is_refused_before_the_harness_timeout:17928` | reshaped | `SE::test_settle`, `FS::test_a_flag_refusal_locates_nothing_and_reads_no_profile` | `SE` row `flag-refused-target`; `FS` row `target-before-timeout` |
| `test_resume_accepts_and_validates_harness_timeout:17941` | reshaped | `CV::test_the_flag_options_reach_the_command`, `FS::test_resume_flags_parse_the_timeouts_against_the_milestone_phases_and_read_nothing` | `CV` row `harness-timeouts-in-order` |
| `test_resume_refuses_a_bad_harness_timeout_with_exit_2_and_loads_nothing:17976` | reshaped | `VC::test_resume`, `VC::test_a_flag_refusal_locates_nothing`, `CV::test_a_flag_refusal_is_a_usage_error_naming_the_option` | `VC` row `flag-refused-timeout`; `CV` row `timeout` |
| `test_the_harness_timeout_help_texts:18001` | reshaped | `CV::test_the_harness_timeout_help_and_the_hidden_verify_from_env` | the `run` half is Finding 65 |
| `test_runner_factory_for_returns_an_injected_factory_unchanged:18044` | left | | no injectable runner factory and no call-time lookup: `drivers` is always given; none, by design |
| `test_runner_factory_for_is_none_when_the_config_sets_no_timeout:18054` | reshaped | `KR::test_the_driver_is_built_once_from_the_recorded_started_run` | row `no-timeout` |
| `test_runner_factory_for_binds_the_recorded_timeouts:18058` | reshaped | `KR::test_the_driver_is_built_once_from_the_recorded_started_run` | row `default-and-per-phase` |
| `test_runner_factory_for_binds_a_per_phase_map_alone:18071` | reshaped | `KR::test_the_driver_is_built_once_from_the_recorded_started_run` | row `per-phase-alone` |
| `test_runner_factory_for_reads_default_runner_factory_at_call_time:18081` | left | | no injectable runner factory and no call-time lookup: `drivers` is always given; none, by design |
| `test_default_runner_factory_without_timeouts_keeps_the_default:18104` | reshaped | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[one_card_run]` | the recording holds each dispatch's timeout, 1800, for a run that set none |
| `test_run_card_engine_hands_on_no_factory_when_no_timeout_is_recorded:18137` | reshaped | `KR::test_the_driver_is_built_once_from_the_recorded_started_run` | row `no-timeout`: the run row carries no timeout |
| `test_run_card_engine_binds_the_recorded_harness_timeouts:18146` | reshaped | `KR::test_the_driver_is_built_once_from_the_recorded_started_run` | row `default-and-per-phase` |
| `test_run_card_engine_hands_an_injected_factory_on_unchanged:18159` | left | | no injectable runner factory and no call-time lookup: `drivers` is always given; none, by design |
| `test_a_resumed_task_run_keeps_its_recorded_harness_timeout:18217` | reshaped | `VT::test_the_driver_is_built_from_the_started_record` | row `recorded-timeouts` |
| `test_a_resumed_task_run_without_a_timeout_hands_on_no_factory:18239` | reshaped | `VT::test_the_driver_is_built_from_the_started_record` | row `no-timeout`; the driver is always built from the record (no `None` factory, as `KR`'s rows) |
| `test_a_task_resume_override_replaces_both_values_and_is_recorded:18261` | reshaped | `VT::test_the_driver_is_built_from_the_started_record`, `VS::test_a_harness_override_replaces_both_recorded_timeouts` | row `overridden`; row `task` |
| `test_resume_run_hands_a_harness_override_to_the_task_path:18296` | reshaped | `VS::test_a_harness_override_replaces_both_recorded_timeouts` | row `task` |
| `test_resume_run_hands_a_harness_override_to_the_milestone_path:18314` | reshaped | `VS::test_a_harness_override_replaces_both_recorded_timeouts` | row `milestone` |
| `test_resume_run_refuses_a_phase_the_run_cannot_dispatch:18335` | reshaped | `VS::test_a_phase_the_run_cannot_dispatch_is_refused_before_anything_is_probed_or_written`, `AP::test_a_phase_the_run_cannot_dispatch_is_refused_naming_the_run_and_its_phases` | rows `task`, `story` |
| `test_resume_run_accepts_resolve_on_a_milestone_run:18365` | reshaped | `VS::test_a_milestone_run_accepts_a_resolve_timeout`, `AP::test_a_dispatchable_or_empty_map_is_never_refused` | `AP` row `milestone-resolve` |
| `test_resume_run_refuses_an_unknown_or_canceled_run_before_judging_the_override:18379` | reshaped | `VS::test_an_unknown_canceled_or_live_run_is_refused_before_the_override_is_judged` | |
| `test_am_resume_of_a_task_run_refuses_resolve_with_exit_2_and_writes_nothing:18394` | reshaped | `VC::test_resume`, `CV::test_a_flag_refusal_is_a_usage_error_naming_the_option` | `VC` row `undispatchable-phase`; `CV` row `undispatchable`: exit 2 |
| `test_run_agent_phases_follow_the_run_shape:18422` | moved | `AP::test_the_phases_follow_the_run_shape` | |
| `test_journal_check_with_any_arguments_is_no_such_command:18442` | left |  | `journal-check` is no command of `unlit`; `CN`'s help test lists none |
| `test_journal_check_is_no_longer_a_command:18454` | left |  | `journal-check` is no command of `unlit`; `CN`'s help test lists none |
| `test_help_lists_no_journal_check:18459` | left |  | `journal-check` is no command of `unlit`; `CN`'s help test lists none |

## Added

| `unlit` test | what it adds |
|---|---|
| `DE::test_a_parentless_card_refusal_is_a_runtime_error_carrying_its_message` | `ParentlessCardError` is a `RuntimeError` carrying the caller's message |
| `DP::test_a_card_preflight_is_frozen_and_equal_by_value` | `CardPreflight` is frozen and equal by value |
| `RB::test_show_answers_one_runs_card_with_its_parent_status_and_blockers` | the fake's `show` answers `runs`' `Card` with its parent, derived status and blockers |
| `RB::test_a_missing_card_shown_is_runs_board_error` | an unknown card's `show` is `runs`' `BoardError` with the board's message and kind |
| `RB::test_a_down_or_failing_board_reaches_nothing` | rows `a down board refuses a show`, `a failing card refuses its show` |
| `CF::test_a_parentless_card_is_refused_before_its_parent_or_the_clock_is_read` | row `a card whose parent id is empty` |
| `CF::test_a_card_another_live_run_claims_is_refused_leaving_nothing_written` | row `a run with the id this run would mint`: a card run excludes no run's claims |
| `CF::test_a_board_refusal_leaves_nothing_behind` | an unknown card, a parent the board does not know and a board that is down |
| `CF::test_a_relative_root_is_refused_before_the_board_is_asked` | a relative root is refused before the board is asked |
| `CF::test_an_omitted_base_branch_is_master_on_the_record_the_subtask_and_the_preflight` | the default base branch |
| `CF::test_a_story_is_refused_before_a_third_card_or_the_clock_is_read` | a story-level card run is refused before a third card or the clock is read |
| `CF::test_a_card_whose_title_gives_no_slug_runs_on_its_short_id_branch` | a title with no slug gives `<prefix>/task-<short id>` |
| `DC::test_a_lease_holder_is_frozen_and_equal_by_value` | `LeaseHolder` is frozen and equal by value |
| `DE::test_a_held_lease_or_claim_keeps_its_holder` | `LeaseHeldError` and `ClaimHeldError` keep their holder and name it |
| `DS::test_a_drive_s_skipped_phases_default_to_empty_and_take_part_in_equality` | `SubtaskDrive.skipped`: its default, its equality, and last so positional constructions keep their meaning |
| `PR::test_a_run_write_is_journalled` | the fake journals `record_run` |
| `PR::test_hold_yields_the_token_and_releases_it_on_leaving` | the fake's `hold` yields its token and journals `hold` then `release` |
| `PR::test_hold_releases_on_an_exception_and_lets_it_through` | rows `runtime-error`, `keyboard-interrupt` |
| `PR::test_a_refused_hold_raises_before_yielding_and_releases_nothing` | rows `lease-held`, `claim-held` |
| `PR::test_controlled_applies_its_controls_in_order_then_runs_the_work` | the fake's controls reach the stop before the work, in order |
| `PR::test_controlled_lets_an_exception_of_the_work_through` | no `closed` after a failing work |
| `PW::test_task_walks_answer_their_drives_in_order_and_are_journalled` | the fake's `walk_task` journals every argument |
| `PW::test_a_scripted_task_walk_exception_is_raised` | a refused walk and a checkpoint of another digest |
| `PW::test_a_task_walk_past_the_last_drive_is_a_bug_of_the_test` | a `LookupError` past the last scripted drive |
| `PW::test_task_walks_leave_the_integrate_ends_alone` | `drives` and `ends` are consumed apart |
| `KD::test_the_walk_s_drive_comes_back_unchanged` | every field of the walk's drive, `warnings` and `skipped` included |
| `KD::test_a_walk_failure_propagates_as_the_same_object` | rows `checkpoint-mismatch`, `walk-refused` |
| `KS::test_a_cancel_closes_the_run_and_nothing_else_changes_the_walk_s_status` | row `cancel-done`: a cancel that reaches a done walk closes the run `canceled`, the walk's rows stay `done` (the card run's late-cancel row moved here: no edge sits between the walk's end and the final control sweep) |
| `KR::test_a_drive_that_raises_releases_the_hold_and_writes_no_outcome` | row `keyboard-interrupt` |
| `KR::test_an_error_inside_the_hold_is_never_translated` | only entering the hold is translated |
| `KR::test_commands_given_as_a_list_reach_the_driver_as_a_tuple_and_the_run_row_as_a_list` | a list of commands |
| `KR::test_the_warnings_are_a_new_list_the_drive_s_first` | the payload's `warnings` is a new list, the drive's first |
| `KR::test_a_preflight_refusal_holds_nothing` | a preflight refusal takes no hold |
| `tests/modules/runs/application/services/test_comment_outbox_service.py::test_a_lost_lease_while_marking_propagates_and_counts_no_failure` | a flush failure that is not a board refusal propagates (the card run's flush-failure test moved here: no edge sits between the outcome rows and the outbox's mark) |
| `QD::test_a_pause_is_covered_by_a_pause_or_a_cancel_and_a_cancel_only_by_a_cancel` | `CONTROL_SUBSUMES` alone, with the first covering row reported |
| `QD::test_cancel_beats_pause_in_the_effective_command` | the effective command of a lease's life |
| `QA::test_is_live_is_asked_once_about_the_lease_and_never_without_one` | rows `lease`, `no-lease` |
| `QI::test_the_store_is_asked_as_the_located_repository_not_as_the_path_typed` | the store gets the resolved repository folder, not `--repo-dir` as typed |
| `PR::test_a_control_request_answers_its_script_and_is_journalled` | rows `answered`, `refused`, `unscripted` |
| `DE::test_a_control_refusal_keeps_its_kind_and_reads_as_its_message` | `ControlRefusedError` reads as its message, unlike `RecordsRefusedError` |
| `QP::test_a_pause_asks_the_records_once_with_the_run_and_the_folder_as_given` | nothing but the one request is asked |
| `QC::test_a_cancel_asks_the_records_once_with_the_run_and_the_folder_as_given` | nothing but the one request is asked |
| `CP::test_pause_help_names_its_argument_and_options` | the help's summary, `RUN_ID`, `--repo-dir`, `--pretty` |
| `CC::test_cancel_help_names_its_argument_and_options` | the help's summary, `RUN_ID`, `--repo-dir`, `--pretty` |
| `CP::test_pause_without_a_run_id_is_a_usage_error` | exit 2, the controller never asked |
| `CC::test_cancel_without_a_run_id_is_a_usage_error` | exit 2, the controller never asked |
| `tests/modules/runs/contract/test_commands.py::test_the_control_commands_are_frozen_and_compare_by_value` | `PauseRun`, `CancelRun` |
| `tests/modules/runs/contract/test_results.py::test_the_control_results_are_frozen_and_compare_by_value` | `ControlRequested`, `ControlRefused` |
| `tests/modules/runs/contract/test_results.py::test_a_pause_or_a_cancel_is_requested_or_refused` | the members of `PauseResult` and `CancelResult` |
| `PR::test_locate_answers_the_located_folder_or_raises_its_refusal` | the fake's `locate`: rows `located`, `refused`; `located_from` keeps the folder as typed |
| `PR::test_live_lease_answers_the_runs_holder_and_none_for_another_run` | the fake's `live_lease`: rows `held`, `another-run`, `none` |
| `PR::test_checkpoint_cards_lists_the_runs_pairs_once_in_order_and_is_journalled` | the fake's `checkpoint_cards`: the run's sorted distinct pairs, journalled |
| `PR::test_load_run_answers_the_held_run_inside_a_hold` | the fake's `held_runs`: outside, inside and after the hold |
| `PR::test_a_hold_refusal_is_raised_on_entry_after_the_hold_is_journalled` | the fake's `hold_refusal`: raised on entry, nothing released |
| `ZC::test_a_reset_locates_the_folder_as_given` | `--repo-dir` reaches `locate` as typed |
| `CZ::test_reset_without_a_run_id_is_a_usage_error` | exit 2, the controller never asked |
| `CZ::test_reset_help_names_its_argument_and_options` | the help's two sentences, `RUN_ID`, `--repo-dir`, `--pretty` |
| `tests/modules/runs/contract/test_commands.py::test_the_reset_command_is_frozen_and_compares_by_value` | `ResetRun` |
| `tests/modules/runs/contract/test_results.py::test_the_reset_results_are_frozen_and_compare_by_value` | `RunReset`, `ResetRefused` |
| `tests/modules/runs/contract/test_results.py::test_a_reset_is_done_or_refused` | the members of `ResetResult` |
| `DE::test_an_unavailable_isolation_names_the_probe_and_the_way_out` | `IsolationUnavailableError`'s text, `mode`, `detail`; a `ValueError` |
| `VK::test_the_kept_suite_is_a_new_list` | the kept suite is a copy |
| `VW::test_the_payload_is_not_changed` | `with_trailing_warnings` copies the report and its list |
| `VR::test_the_loaded_run_is_not_changed` | `resumed_run` leaves the loaded run as it was |
| `VY::test_the_payload_s_lists_are_new` | the payload's `warnings` and `skipped` are copies |
| `VQ::test_the_fake_answers_records_and_raises` | `FakeIsolationProbe` answers, records each request and raises |
| `VT::test_the_outcome_comment_is_posted_after_the_walk` | a resumed task run posts its outcome comment (Finding 58) |
| `VC::test_a_resume_locates_the_folder_as_given` | `--repo-dir` reaches `locate` as typed |
| `tests/modules/runs/contract/test_commands.py::test_the_resume_command_is_frozen_and_compares_by_value` | `ResumeRun` and its defaults |
| `tests/modules/runs/contract/test_results.py::test_the_resume_results_are_frozen_and_compare_by_value` | `RunResumed`, `ResumeRefused` |
| `tests/modules/runs/contract/test_results.py::test_a_resume_is_resumed_or_refused` | the members of `ResumeResult` |
| `HT::test_the_bounds_and_the_option` | the bounds 60 and 86400 and the option hint |
| `VE::test_the_variable_and_the_option` | `UNLIT_VERIFY_JSON` and the option hint |
| `DE::test_a_run_flag_error_keeps_its_option_and_message` | `RunFlagError` is a `ValueError` keeping its option and message |
| `tests/modules/runs/domain/test_settings.py::test_agent_phases_keep_their_tuples_and_are_frozen` | `AgentPhases` |
| `tests/modules/runs/domain/test_published.py::test_published_hands_out_the_recorded_settings_and_the_isolation_request` | the published settings record and literal are the domain's own |
| `tests/modules/runs/contract/test_commands.py::test_the_settle_command_defaults_and_field_order` | `SettleRun` and its defaults |
| `tests/modules/runs/contract/test_commands.py::test_the_verify_json_never_shows_in_the_settle_command_s_repr` | `SettleRun.verify_json` is not in its `repr` |
| `tests/modules/runs/contract/test_commands.py::test_the_verify_json_never_shows_in_the_resume_command_s_repr` | `ResumeRun.verify_json` is not in its `repr` |
| `tests/modules/runs/contract/test_results.py::test_the_settle_results_are_frozen_and_compare_by_value` | `RunSettled`, `RunFlagRefused`, `SettleRefused` |
| `tests/modules/runs/contract/test_results.py::test_a_settle_is_settled_or_refused` | the members of `SettleResult` |
| `VS::test_a_bare_default_is_never_refused` | a bare `--harness-timeout` is never an undispatchable phase |
| `FS::test_resume_flags_take_the_suite_from_the_environment` | `resume_flags` reads the suite from `UNLIT_VERIFY_JSON` |
| `FS::test_resume_flags_refuse_a_bad_flag` | the suite is checked before the timeouts; nothing is read |
| `FS::test_a_refused_locate_reads_no_profile_probes_nothing_and_runs_no_git` | a `--repo-dir` that names no folder reads no profile, probes no isolation and runs no git |
| `FS::test_the_profile_is_read_once_at_the_located_root` | one profile read, at the located root |
| `FS::test_the_timeouts_are_checked_against_the_target_s_agent_phases` | card and story: task phases; milestone and board: milestone phases |
| `FS::test_a_flag_beats_the_profile_and_the_profile_beats_the_default` | flag over profile over default for suite, timeouts, bound, isolation, base branch, limit wait |
| `FS::test_with_a_silent_profile_the_defaults_apply` | the built-in defaults |
| `FS::test_a_profile_refusal_propagates` | `InvalidProfileError`, `UnreadableProfileError` |
| `FS::test_a_flag_that_breaks_a_settings_rule_is_a_value_error_after_the_read` | a value out of a settings bound is a `ValueError` after the read |
| `SE::test_settle` | rows `settled`, `settled-from-profile`, `flags-over-profile`, `repo-dir`, `invalid-profile`, `unreadable-profile` |
| `BS::test_the_verify_json_is_read_as_given_and_nothing_is_changed` | `Settings.verify_json` as given; `from_env` changes nothing |
| `BS::test_the_app_hands_on_the_verify_json` | `App.verify_json` |
| `PB::test_the_lost_lease_error_is_the_domain_s_own_class` | `runstore` hands out `LeaseLostError` from its domain |
| `tests/modules/runstore/contract/test_lease_lost.py::test_the_contract_hands_out_the_domain_s_lost_lease_error` | the contract re-exports it |
| `RT::test_an_error_report_names_the_errors_own_class_and_its_text` | rows `a-store-refusal-is-its-kind`, `a-busy-repository-is-a-lock-timeout`, `a-step-failure-keeps-its-class`, `a-walk-failure-keeps-its-class` |
| `XA::test_a_built_app_has_no_argv_warning` | a built app carries no argv warning |
| `CN::test_a_settle_refusal_is_an_envelope_at_exit_3_and_run_is_not_called` | a `SettleRefused` never calls `Run` |
| `CN::test_a_flag_refusal_is_a_usage_error_and_run_is_not_called` | a `RunFlagRefused` from `Settle` is a usage error and `Run` is not called |
| `CN::test_a_typer_usage_error_calls_nothing` | Typer's own refusals call nothing |
| `CN::test_a_lost_lease_is_an_envelope_at_exit_3` | a `LeaseLostError` is the envelope `LeaseLostError` |
| `CV::test_a_lost_lease_in_resume_is_an_envelope_at_exit_3` | `resume` renders a lost lease as an envelope |
| `CV::test_an_escalated_resume_with_the_argv_warning_still_exits_1` | the argv warning does not change the exit code |
| `T::test_with_warnings_makes_a_new_list` | `with_warnings` never shares the input's list |
| `FS::test_a_missing_base_branch_is_refused_after_the_probe` | the base branch is asked after the isolation probe |
| `FS::test_the_base_asked_is_the_settled_one_at_the_located_root` | the base asked is the settled one, at the located root |
| `CF::test_a_card_run_records_its_limit_wait` | the card run records `max_limit_wait_hours` |
