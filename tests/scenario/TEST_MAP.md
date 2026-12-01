# Test map

Each test of `am`'s own suite (the pin, `tests/` at `74cc2a0`) against what in this repository proves the same thing,
or why nothing does. One section per `am` file, its rows in the file's order; one row per test function, and one row
per case where the `am` test is a table and its cases are proved apart. The second column is one of:

- `` `<scenario>` ``: the scenario's recording, `recordings/<scenario>.json`; paths in the third column are into it.
- `` `launcher:<id>` `` or `` `steps:<id>` ``, several joined by `, `: these cases of the seam recording
  `recordings/seams/<seam>.json`; an id ending `_*` names every case whose id starts with the text before the `*`.
- `carried`: a test carried into this repository, named in the third column as `tests/scenario/<file>.py::<function>`.
- `left`: left by the design, not a gap; the third column says why (the paid harness, milestone 1, `am`'s own tier
  machinery).
- `not recorded`: it could not be recorded; the third column cites its `NOT_RECORDED.md` entry, or none for a hygiene
  test of `am`'s own process.

There are four kinds of section: the scenarios' (`tests/e2e/` and the three `tests/test_cli*.py` files), the
stand-in's and the paid harness's (`tests/e2e/test_fake_claude.py`, `tests/e2e/test_real_harness*.py`), the launcher
seam's (`tests/harness/test_launcher.py`) and the steps seam's (`tests/steps/`). `Findings` comes first; `Recordings
with no am test` comes last and lists each recording or seam case no row names.

`grep -c 'def test_'` over the pin's `tests/e2e/*.py` counts 197, but 7 of those lines are text inside string literals
(3 in `test_integrate.py`, 1 in `test_real_harness_integrate.py`, 1 in `test_real_harness_milestone.py`, 2 in
`test_real_harness_parallel.py`). `tests/e2e/` holds 190 test functions: 86 in the 18 scenario files, 99 in
`test_fake_claude.py` and 5 in the paid harness's four files. Every one of them has a row; the 7 strings have none.

The `tests/test_cli.py` section lists only that file's command-contract subset: the 108 tests that assert a `--help`
text, an exit 2 or a refusal envelope by its error type. The file's other 540 tests drive `am` in-process (factories
replaced, store rows planted, clocks injected) and are mapped by the engine milestone that carries the code they test.
`tests/test_cli_read_only.py` and `tests/test_cli_backup.py` are mapped in full. In these three sections a label such
as `unknown-card` names a command of the scenario by its entry in `observed.labels`; a label ending `-*` names the
commands `<label>-1`, `<label>-2`, ... one per row of the `am` test's table, in its order.

## Findings

What `am` does that no recording and no seam case here records. Each is a fact about `am`, with the pin tests that
show it and the entry or row that says why it is not recorded.

- The checkpoint walk and its count:
  `tests/e2e/test_production_wiring.py::test_the_run_went_through_the_pygents_walk` (`wiring_pygents_walk`), and the
  `Not recorded:` parts of the `test_a_killed_milestone_resumes_where_it_stopped` row
  (`tests/e2e/test_milestone_resume.py`) and the `test_two_lanes_overlap_in_implement_and_the_milestone_finishes` row
  (`tests/e2e/test_parallel_milestone.py`).
- `CheckpointMismatchError` when a resume meets a changed workflow digest or verify suite:
  `tests/e2e/test_milestone_resume.py::test_a_checkpoint_saved_under_another_task_refuses_the_resume_and_writes_nothing`
  (`resume_stale_checkpoint`) and, in `tests/test_cli.py`,
  `test_a_refused_task_resume_with_a_differing_verify_says_nothing_of_the_suite`,
  `test_a_refused_resume_with_a_differing_verify_leaves_the_record_unchanged`,
  `test_a_pygents_resume_across_a_workflow_change_is_an_envelope_at_exit_three` and
  `test_a_milestone_resume_across_a_workflow_change_is_exit_three_and_writes_nothing`
  (`contract_checkpoint_mismatch`).
- Exactly-once adoption of an implement attempt on resume:
  `tests/e2e/test_exactly_once.py::test_resume_after_implement_returns_adopts_it`; `exactly_once_adopt_implement`.
- `NotAcceptingError`, the finishing window in which a control request is refused:
  `tests/test_cli.py::test_a_request_to_a_run_whose_window_has_closed_is_refused` and
  `test_a_dead_lease_is_refused_as_dead_even_when_its_window_has_closed`; `contract_finishing_window`.
- The in-process fault paths, in `tests/test_cli.py`, all `contract_in_process_fault`: a failing parent lookup
  (`test_a_failing_parent_lookup_is_an_envelope_and_leaves_no_run_directory`), an `EngineError` escaping the walk
  (`test_an_engine_error_escaping_the_walk_reaches_the_operator`), a refused `status` closing its read connection
  (`test_status_error_paths_are_unchanged_and_close_the_snapshot`), a claim taken after the preflight
  (`test_a_claim_taken_after_the_preflight_is_refused_leaving_no_run_dir`), a lease lost mid-walk
  (`test_a_lease_lost_mid_walk_is_an_envelope_at_exit_3`), a `watch --follow` start-read failure
  (`test_watch_follow_start_read_failure_is_an_envelope`), a detached child's handled error
  (`test_the_detached_child_reports_a_handled_error_and_releases`), and a reset racing a live holder or a finishing
  run (`test_reset_is_refused_at_take_lease_when_a_live_holder_slips_past_the_check`,
  `test_reset_rereads_the_status_under_the_lease_and_never_overwrites_done`).
- The store schema, in `tests/test_cli_read_only.py`: a newer schema, `StoreSchemaError`
  (`test_runs_on_a_newer_machine_database_is_a_store_schema_error`), a null `store_id`
  (`test_runs_and_status_on_a_database_without_a_store_id_report_null_and_write_nothing`) and a missing project row
  (`test_status_run_without_repo_dir_reports_a_run_whose_project_row_is_missing`), all `contract_private_schema`; the
  refusal of an unmigrated machine (`test_every_store_command_refuses_an_unmigrated_machine_and_writes_nothing`,
  `test_status_run_without_repo_dir_refuses_an_unmigrated_machine`), `contract_legacy_store`.
- The refusal, at the command, of an isolation mode the host cannot start:
  `tests/test_cli.py::test_an_isolation_mode_this_host_cannot_start_is_refused_before_anything_is_written` and
  `test_a_resume_whose_recorded_mode_cannot_start_is_refused_and_writes_nothing`; `contract_isolation_host`. The
  launcher seam records `resolve_isolation` only.
- A card id that is not a UUID:
  `tests/test_cli.py::test_a_card_id_that_is_not_a_uuid_is_an_envelope_not_a_traceback`; `contract_non_uuid_card`.
- A story cycle: `tests/test_cli.py::test_a_story_cycle_from_the_board_is_an_envelope_naming_both_stories` and
  `test_a_story_cycle_in_the_census_is_named_as_a_trail_by_the_dag_check`; `contract_story_cycle`.
- A `~` in `--repo-dir`: the `~/a` case of
  `tests/test_cli_read_only.py::test_status_run_with_a_relative_or_home_repo_dir_stays_scoped`;
  `contract_home_repo_dir`.
- The legacy `cancelled` spelling of a run's status, refused by resume:
  `tests/test_cli.py::test_resume_refuses_run_canceled_in_either_spelling`; its row records the `canceled` spelling
  only.
- The seconds `am` sleeps in a usage-limit wait: the `Not recorded:` part of the
  `tests/e2e/test_production_wiring.py::test_a_usage_limit_hit_is_waited_out_and_the_same_phase_dispatches_again` row.
- That rebuilding a run from its events equals the stored projection, and that a replayed load equals a direct one:
  the `Not recorded:` part of the
  `tests/e2e/test_parallel_milestone.py::test_the_journal_of_a_two_lane_run_is_strictly_increasing_and_rebuilds_the_projection`
  row, and the "no command-level counterpart" part of the
  `tests/e2e/test_store_contention.py::test_two_am_processes_on_different_runs_keep_every_event_in_order` row.
- That every lane awaits one function on the run's one event loop:
  `tests/e2e/test_parallel_milestone.py::test_the_lanes_await_drive_subtask_async_on_the_runs_loop`;
  `parallel_lanes_await_async`.
- Waiting for, re-entering and timing out on the cross-process git and board locks, and the identity of those locks:
  in `tests/steps/test_worktree.py`, such as `test_worktree_add_waits_for_the_git_lock_of_another_process`,
  `test_a_git_lock_timeout_propagates_and_no_worktree_is_added` and `test_the_repository_lock_is_reentrant`; in
  `tests/steps/test_rollup.py`, such as `test_a_rollup_waits_for_another_process_holding_the_board_lock` and
  `test_a_board_lock_timeout_propagates_before_any_brd_call`. Their `steps:` and `steps, in part:` entries.
- The answers of concurrent rollups, which depend on scheduling:
  `tests/steps/test_rollup.py::test_concurrent_rollups_reach_done`; `steps: test_concurrent_rollups_reach_done`.
- The uppercase `MERGED` status, which the real `brd` refuses:
  `tests/steps/test_rollup.py::test_set_status_never_overwrites_a_terminal_card`;
  `steps: test_set_status_never_overwrites_a_terminal_card[MERGED]`.
- What else the `steps:` and `steps, in part:` entries leave out: private helpers and constants
  (`tests/steps/test_plan_check.py`, such as `test_the_marker_is_the_exact_literal_validate_writes`), a function's
  signature (`tests/steps/test_verify.py::test_run_suite_takes_explore_by_name_before_the_keyword_only_runner`), the
  runtime's argument binding (`test_the_engine_binds_the_real_explore_dump_into_the_run`), and each adaptation an
  `in part` entry names.
- What the `launcher:` entries leave out, in `tests/harness/test_launcher.py`: what the isolating launchers hand
  `run_direct` (`test_the_isolating_launchers_hand_run_direct_the_wrapped_argv`,
  `test_the_isolating_launchers_receive_the_bridge_spawn_hook`, `test_an_empty_argv_never_reaches_run_direct`), a probe
  with the default runner (`test_probe_without_a_runner_uses_the_default_runner`), a private alias
  (`test_kill_tree_is_public_and_the_old_name_is_an_alias`), and `am`'s own definitions and test marks
  (`test_every_launcher_literal_member_is_accounted_for`, `test_only_the_grandchild_kill_launcher_test_is_soak`).
- `am export`, which is not carried (design l. 44-45), so by design, not a gap: the two `tests/test_cli_read_only.py`
  rows citing `contract_not_carried`.
- The pure gates of `tests/steps/test_reducers.py`, all 100 tests: left to milestone 1, which carries and reshapes
  them (design l. 171). This is by design, not a gap.

## tests/e2e/test_production_wiring.py

| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_run_card_drives_every_phase_under_a_fake_claude_and_the_board_says_done` | `wiring_card_run` | `commands[0]` exits 0 with `data.status` `done`; the subtask is `done` in `board.after`; in `runs[0].final_status` each of the seven agent phases is `done` with one `ok` attempt |
| `test_every_agent_ran_in_the_subtask_worktree` | `wiring_card_run` | `observed.launches` (the stand-in's own log) holds the seven phases once each, every `cwd` equal to `observed.worktree.path` |
| `test_the_worktree_is_clean_after_the_run` | `wiring_card_run` | `observed.worktree.status` is empty and `observed.worktree.stray` (any `result.json`, `prompt.txt`, `stdout.log` inside it) is `[]` |
| `test_the_brief_carries_the_result_path_and_the_schema` | `wiring_card_run` | each agent attempt's `prompt` artifact in `runs[0].reads.logs` holds `## Result contract`, the path of that attempt's `result` artifact, and a fenced JSON schema with `properties`. `am`'s test compares the schema with its result model's `model_json_schema()`, which no command prints; the recording keeps the schema text itself for the replay |
| `test_the_spec_and_plan_documents_exist_where_the_phases_declared_them` | `wiring_card_run` | `observed.documents`: the paths the spec and plan results declare, each a file in the worktree (`*_exists`), and both in `observed.worktree.files`. The paths come from the phases' results, not from `am`'s `expand_writes`, which no command exposes |
| `test_the_implement_commit_carries_a_plan_hash_trailer_review_agrees_with` | `wiring_card_run` | every `observed.worktree.commits[].body` has `Plan-Hash:`; implement's and review's `result` artifacts carry `observed.documents.plan_hash` (the sha256 of the plan file, computed by the recorder); review's `porcelain` is empty and its counts equal the commits; implement's brief has the `## plan_hash` section |
| `test_the_engine_authored_the_docs_commit_before_the_coder_ran` | `wiring_card_run` | `observed.worktree.commits[0]` (oldest first) is `docs: add spec and plan for Subtask`, touches exactly the spec and the plan, and ends with `Plan-Hash: <plan_hash>` |
| `test_the_run_went_through_the_pygents_walk` | not recorded | it counts rows of `am`'s private checkpoints table; no command shows checkpoints (`NOT_RECORDED.md`, `wiring_pygents_walk`). The walk's order is proved by `wiring_card_run`'s launches and phase statuses |
| `test_a_critic_that_blocks_once_loops_back_and_the_run_finishes_done[validate_spec]` | `wiring_critic_spec_once` | done on the board; `observed.budget` is `{"validate_spec": 0}`; `observed.launches` walks spec twice, in `spec.1` and `spec.2`; `spec` attempt 2's brief has the feedback section (`Feedback from review`, `- validate_spec: `, the block reason) and no other brief has one |
| `test_a_critic_that_blocks_once_loops_back_and_the_run_finishes_done[validate_plan]` | `wiring_critic_plan_once` | the same for `plan` and `validate_plan` |
| `test_a_critic_that_blocks_twice_escalates_validation_at_the_critic` | `wiring_critic_spec_twice` | exit 1, `escalated` at `validate_spec`, `detail` with `blocked=validation` and the block reason; budget spent; five launches; the subtask not `done` |
| `test_both_critics_blocking_once_each_both_loop` | `wiring_critic_both_once` | done; both budgets spent; the eleven launches in order |
| `test_with_no_critic_block_no_brief_carries_a_feedback_section` | `wiring_card_run` | no `prompt` artifact in `runs[0].reads.logs` holds a `## feedback` section |
| `test_a_repo_that_ignores_the_documents_finishes_done_without_committing_them` | `wiring_ignored_documents` | done on the board; `observed.documents` on disk; nothing under `docs/superpowers/` in `observed.worktree.files`; status clean; every commit tagged and none a docs commit |
| `test_a_usage_limit_far_away_escalates_naming_the_reset_time` | `wiring_usage_limit_far` | exit 1, `escalated` at `explore`, `detail` naming `usage limit hit (weekly`, `observed.limit.reset` and `--max-limit-wait 6h`; `observed.limit.table` spent; `observed.launches` empty; `max_limit_wait_hours` 6 read from the `run_upsert` payload in `runs[0].reads.events` instead of `am`'s store |
| `test_a_usage_limit_hit_is_waited_out_and_the_same_phase_dispatches_again` | `wiring_usage_limit_waited` | done; the hit spent; the only explore launch is `explore.2`; explore attempt 1's `stdout` artifact holds the limit line. Not recorded: `am`'s test injects a clock and a sleeper and checks the seconds slept (`3600 + LIMIT_MARGIN`); by command the wait is real (the next minute plus `am`'s 60 s margin) and its length is not observable |

## tests/e2e/test_story_run.py

| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_a_story_with_an_open_blocker_is_refused_before_anything_is_written` | `story_blocked_refused` | `commands[0]` exits 3 with `StoryBlockedError` naming stories A and B; `runs` and the listing are empty; `observed.runs_dir` is `[]`; `git` has `main` alone, unmoved; `board.changes` is empty |
| `test_a_story_run_walks_only_its_story_and_the_next_story_roots_on_its_tip` | `story_two_in_sequence` | both runs done with `completed` {a1, a2} then {b1}, neither `integrated` nor `escalated`; `git.after.contains` puts a1 in a2 and a2 in b1; `observed.between.branches` equals A's tips after B; no c1 or `m3-integrate` branch; `observed.between.statuses` and `board.after`; the listing's two rows with their own `story_id`, the milestone, `done`, no lease; `observed.launches` each phase once per own subtask |
| `test_a_detached_story_run_reports_its_run_id_pauses_and_resumes_to_its_story` | `story_detached_pause_resume` | `commands`: detach (`run_id`, `pid`, `log`, `detached`), the held listing (one row, story A, live lease of `pid`), the held status (`started`, story A), pause (`effective` `pause`), the handled status (one handled pause), the parked listing (no lease), the stopped status, resume (done, resumed, same run, a1 and a2 only); `observed.report` (paused, `am resume <run>`); final status done of story A; board and branches; `observed.launches` a1 and a2 only |

## tests/e2e/test_feed_contract.py

| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_snapshot_then_follow_from_as_of_seq_has_no_gap_and_no_repeat` | `feed_snapshot_race` | `observed.properties`, for a snapshot taken while a write runs and one after it: every property of `feed_contract.RACE_PROPERTIES` true (see the README, "Order between processes") |
| `test_cursor_above_head_resets_to_head` | `feed_cursor_above_head` | `streams[0]`'s hello: `cursor_reset` true at the snapshot's head and store; its event lines start at head + 1 and equal the one-shot `--since-seq <head>`; the one-shot above the new head + 5 is empty |
| `test_cursor_at_head_is_not_a_reset` | `feed_cursor_at_head` | the hello: `cursor_reset` false at head; the lines are exactly the next write's events |
| `test_replaced_database_has_a_new_store_id` | `feed_replaced_larger` | the two snapshots: a higher head and a new `store_id`; `am status` of a new run shows it; the hello: `cursor_reset` false at the new head and store; the lines are the new events above the old cursor |
| `test_replaced_smaller_database_resets_and_has_a_new_store_id` | `feed_replaced_smaller` | the hello: `cursor_reset` true at a head below the old cursor, and a new `store_id` |
| `test_from_now_starts_at_head` | `feed_from_now` | the hello at the snapshot's head and store, `cursor_reset` false; the lines are exactly the two later writes' events |
| `test_from_now_refusals[from-now-without-follow]` | `feed_refusals` | `am watch --all --from-now` exits 3 with one `CliError` envelope; the head is unchanged |
| `test_from_now_refusals[from-now-with-since-seq]` | `feed_refusals` | the same for `--follow --from-now --since-seq 0` |
| `test_from_now_refusals[from-now-with-since]` | `feed_refusals` | the same for `--follow --from-now --since 0` |
| `test_from_now_refusals[since-seq-below-0]` | `feed_refusals` | the same for `--follow --since-seq -1` |
| `test_since_seq_resumes_without_repeat` | `feed_since_seq_resume` | `streams[0]` holds exactly writes 3 to 6's events, `streams[1]` exactly write 7's, both hellos `cursor_reset` false, and together they equal the one-shot `--since-seq` after write 2 |

## tests/e2e/test_milestone_run.py

| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_a_review_failure_stops_the_milestone_and_a_relaunch_finishes_it` | `milestone_review_fail_relaunch` | the three commands: `commands[0]` exits 1 escalated at b1's `review` in story B, its detail naming `review_blockers_gate` and the review-fail marker, neither `integrated` nor `phase`; `commands[1]` done under a new run id with `completed` [b1, c1] and `integrated.merged` [A, B, C]; `commands[2]` done with nothing completed and the same `integrated`. `observed.between` (no `m3-integrate`, no c1 branch, b1's worktree clean, c1 `todo` or `blocked` as before the run); `runs[0].final_status`, in place of `am`'s `_load_run` (b1 `escalated`, c1 `pending` with no phases); `observed.launches` (none for c1 in run 1, none for a1 or a2 in run 2, none in run 3); every card `done` in `board.after`; `git.after.contains` puts a2 in b1 and b1 in c1 |
| `test_a_pygents_run_killed_in_plan_resumes_without_redispatching_explore_or_spec` | `milestone_card_killed_in_plan` | the kill is a real `SIGKILL` of `am` (`commands[1]`, exit -9), sent while the stand-in is held in a1's `plan`. The run is started with `--isolation none`, so the orphan finishes its plan once released (README, Order between processes). `observed.between.launches`: explore, spec, validate_spec, plan once each. The resume envelope `commands[3]`: `done`, `resumed_from` `plan`, `discarded_attempts` plan 1, `took_over.pid` the held lease's pid. `observed.launches`: plan attempts 1 and 2, every other phase once. a1 is `done` in `board.after` |
| `test_a_pygents_relaunch_continues_the_parked_card_from_its_checkpoint` | `milestone_parked_continues` | `commands[1]`'s `stopped`: b1 of story B before `validate_plan`. b1's launches in both runs (`observed.launches`): explore to plan in b1's worktree, then validate_plan, implement and review; a1's second run starts at explore. The lanes are held as `am`'s test holds them: a1's review until b1 is in plan, b1's plan until a1 is escalated (`commands[0]`). `observed.properties` are all true; the recording is in the lane form |

## tests/e2e/test_milestone_resume.py

| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_a_killed_milestone_resumes_where_it_stopped` | `resume_killed_milestone` | The kill is a real `SIGKILL` of `am` (`commands[1]`, exit -9), sent while the stand-in holds c1 in `plan` and d3 in `implement`. The run is started with `--isolation none`, so both orphans finish once released. After the kill: the status is `started` (`commands[2]`), there is no `m3-integrate`, and C's base exists with one merge commit over `main` (`observed.between`); every agent phase was launched once for a1, b1, d1 and d2, d3's up to implement, c1's up to plan. The resume (`commands[3]`): done under the same run id, `resumed`, `took_over.pid` the held lease's pid, `completed` {c1, d3}, `bases` C from A and B, `integrated.merged` {A, B, C, D}. After it: every phase once, c1's plan and d3's implement twice (`observed.launches`); the base tip unmoved and still one merge; the base in c1's `contains`; one implement commit in d2..d3; c1's and d3's worktrees clean (`observed.worktrees`); every card `done`; `main` unmoved; no remote (`observed.remotes`). The second resume (`commands[4]`): exit 3 `NotResumableError` saying finished, with the launches unchanged. `listing` holds the one run, `done`; the `run_upsert` in `runs[0].reads.events` holds prefix `m3`, base `main` and `max_concurrent_stories` 3; `observed.properties` are all true. Not recorded: `checkpoint_rows(root, run_id) > 0`, a count of `am`'s private checkpoints table that no command prints |
| `test_a_checkpoint_saved_under_another_task_refuses_the_resume_and_writes_nothing` | not recorded | it plants a row with a foreign digest in `am`'s private checkpoints table (resume l. 367-385); no command writes a checkpoint (`resume_stale_checkpoint`) |
| `test_no_kill_switch_is_left_armed_for_later_tests` | not recorded | hygiene of `am`'s in-process monkeypatch; a scenario gives every switch per command in a fresh sandbox, so nothing stays armed. No scenario to record |

## tests/e2e/test_parallel_milestone.py

| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_two_lanes_overlap_in_implement_and_the_milestone_finishes` | `parallel_two_lanes` | `commands[0]`: done, not escalated, `levels` [A, B] then [C], `completed` [a1, a2, b1, b2, c1], `integrated` on `m3-integrate` in the worktree `git` shows for it, A, B, C merged and nothing resolved. `git.after.contains`: a2, b2 and c1 in `m3-integrate`; a1 in a2, b1 in b2, `main` in b1, a1 not in b1, a2 in c1, b2 not in c1. `observed.rendezvous` 5; every card `done`; `main` unmoved; `observed.properties` all true, `implement_overlap` among them (a1's and b1's implement intervals intersect). Not recorded: the `checkpoint_rows > 0` count of `am`'s private checkpoints table |
| `test_one_lane_runs_the_level_s_stories_one_after_the_other` | `parallel_one_lane` | `commands[0]` done; `observed.rendezvous` 5; `observed.properties[0].a_before_b`, computed from `am status`'s raw times (in place of `_load_run`): story A's last phase ends no later than story B's first starts |
| `test_the_journal_of_a_two_lane_run_is_strictly_increasing_and_rebuilds_the_projection` | `parallel_two_lanes` | `observed.properties[0]`: `no_journal_file`, `events_strictly_increasing` (in `am events`' own order) and `phase_lines_interleave` (story B's first `phase_upsert` before story A's last). Not recorded: `rebuild_from_events` equal to the projection, which only `am`'s store writer can answer |
| `test_a_relaunch_after_the_escalation_finishes_and_skips_done_subtasks` | `parallel_relaunch_after_escalation` | Where lane B parks is pinned by two holds: a1's review waits until b1 is done and b2 is inside explore, and b2's explore waits until a1 is escalated (`commands[0]`). `commands[1]` exits 1; `observed.done_first` is [b1]; `stopped` has b2 before `mark_in_progress` (the step after explore). `commands[2]`: done under a new run id, `levels` [A, B] then [C], `completed` every subtask of A, B and C not in `done_first`, computed as `am`'s test computes it, `integrated.merged` [A, B, C]. `observed.launches[1]`: none for b1, some for c1. Every card `done`; a1 in a2, b1 in b2, a2 in c1; `main` unmoved; `observed.properties` all true |
| `test_the_lanes_await_drive_subtask_async_on_the_runs_loop` | not recorded | it spies on `am`'s private functions `cli.drive_subtask_async` and `cli.drive_subtask`; no command shows which function ran. That every subtask is driven and the run finishes is proved by `parallel_two_lanes` (`parallel_lanes_await_async`) |
| `test_no_rendezvous_is_left_armed_for_later_tests` | not recorded | hygiene of `am`'s in-process environment; a scenario sets the rendezvous per command in a fresh sandbox. No scenario to record |

## tests/e2e/test_run_board.py

| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_this_module_runs_in_the_default_suite_unmarked` | not recorded | hygiene of `am`'s pytest markers: no `am` behaviour to record; the board scenarios run in the scenario recordings instead |
| `test_two_independent_milestones_both_finish` | `board_two_independent` | `commands[0]`: exit 0, `data.ok`, `data.board`, one level holding X and Y, entries for exactly X and Y, each `done` into its own integrate branch, two different `run_id`s. `listing` (in place of `_load_run`): each run's `milestone_id` is its milestone. Each run's `am events` without the lease and control kinds (in place of `eventlines.run_lines`): first a `run_upsert` naming its milestone, every line of that run, every `run_upsert` naming it, no `story_upsert` naming a milestone, its own story among its real stories (`integrate` and `bases` left out), the two runs' real stories disjoint. x1 and y1 `done` in `board.after`; `main` unmoved; `observed.properties` all true; the recording is in the board form. The prefixes are `am`'s default per-milestone stems, not the test's chosen ones |
| `test_a_blocked_by_pair_runs_in_order` | `board_blocked_pair` | `commands[0]`: exit 0, `data.ok`, `levels` [A] then [B], the entries' `milestone_id`s A then B, both `done`. `observed.properties[1].blocker_before_dependent`, from each run's `am status` (in place of `_load_run`): A's story ends no later than B's starts. The prefixes are `am`'s default per-milestone stems, not the test's chosen ones; a1's and b1's branches in `git.after` are the planned ones |
| `test_an_escalated_milestone_blocks_its_dependent_and_not_its_sibling` | `board_escalated_blocks_dependent` | A review-fail marker names A's planned subtask branch; two slots; the board form. `commands[0]`: exit 1, `data.ok` false, `levels` [A, C] then [B]; A's entry `escalated` at a1's `review` in A's story; C's `done`; B's exactly `blocked` by A. `listing` and `observed.run_dirs` hold exactly A's and C's runs, none of B's (in place of `_run_ids` and `_run_dirs`); `git.after` has no branch and no worktree for b1; b1's board status equals `observed.b1_before`; a1's branch is the one the marker named |
| `test_one_shared_slot_runs_two_independent_milestones_one_after_the_other` | `board_one_slot` | One slot, two independent milestones, the board form. `commands[0]` done, both entries `done`; `observed.properties[1].spans_disjoint`, from each run's `am status` (in place of `_load_run`): X's and Y's story spans do not overlap, in either order |
| `test_two_shared_slots_let_two_milestones_meet_inside_implement` | `board_two_independent` | `commands[0]` done; `observed.rendezvous` is 2, so each implement waited for the other; `observed.properties[1].implements_meet`: x1's and y1's `implement` intervals intersect, from each run's `am status` |
| `test_a_claim_on_a_later_milestone_refuses_the_whole_board_up_front` | `board_claim_refused` | The claim is a live `am run --card` of b1 (prefix `hold`) held by the stand-in in `explore`, not a planted private row. `commands[0]`, the board on one slot: exit 3, `ClaimedError`, the message names b1 and the card run, its holder masked by `claim-holder`; `observed.holder_is_the_lease`: the raw pid in the message is the card run's lease pid in `am runs`. `observed.between`: the run ids, run folders, branches and board statuses read just before and just after the refused board are equal, and before it only the card run exists. `commands[1]`: the card run, released, exits 0 `done` |
| `test_a_two_open_blocker_milestone_refuses_the_whole_board_up_front` | `board_two_blockers_refused` | `commands[0]`: exit 3, `MilestoneBlockersError`, the message names C and says `chain them`. `listing` holds no run and `observed.run_dirs` is empty (in place of `_run_ids` and `_run_dirs`); `git.after.branches` is only `main`; every card's status in `board.after` equals `board.before`; `runs` is empty, so no stand-in launched. B is redrawn until A's id sorts first, so C's `blocked_by` and the message are in one order |
| `test_a_blocked_milestone_stacks_on_its_blockers_integrate_branch` | `board_stacks_on_blocker` | `commands[0]`: done, `levels` [A] then [B], B's `integrated.branch` its own integrate branch. Each run's `am status` (in place of `_load_run`): A's run on `main`, B's run and every subtask of B's story on A's integrate branch. `git.after.contains` (in place of `_is_ancestor`): a1's branch and A's integrate branch in b1's, A's integrate in B's, b1's not in A's integrate, `main` in b1's, neither a1's nor A's integrate in `main`. `observed.b_worktree`: no worktree left, or one whose `HEAD` holds A's last `IMPLEMENTATION.md` commit. `main` unmoved; `observed.properties` all true. `_is_ancestor`'s own refusal of an unknown ref is a helper check of `am`'s test, with no `am` behaviour; the prefixes are `am`'s default stems |
| `test_a_three_milestone_chain_stacks_each_link_on_the_one_before` | `board_three_chain` | `commands[0]`: done, `levels` [A], [B], [C], all three `done`. Run bases from `am status`: `main`, A's integrate branch, B's integrate branch. `git.after.contains`: a1's, b1's, A's and B's integrate branches in c1's; B's integrate in C's; A's integrate in B's; `main` in c1's; c1's not in b1's; b1's not in a1's. `main` unmoved; `observed.properties` all true, `a_before_b` and `b_before_c` among them |
| `test_a_relaunch_stacks_a_new_milestone_on_a_done_blockers_integrate_branch` | `board_relaunch_stacks` | `commands[0]` (A alone): done. `observed.between`: A's integrate branch made, A's board status after the first run not `merged` (set `done` when it was not, `set_done`), and the tips of A's integrate branch and a1's branch. `commands[1]`: done, `levels` [B] only, B's entry alone and `done`; B's run on A's integrate branch (`am status`); `listing` holds exactly one run of A (in place of `_run_ids`); a1's branch and A's integrate in b1's, A's integrate in B's; both A tips in `git.after` equal `between`'s; `main` unmoved |
| `test_no_rendezvous_is_left_armed_for_later_tests` | not recorded | hygiene of `am`'s in-process environment; a scenario sets the rendezvous per command in a fresh sandbox. No scenario to record |

## tests/e2e/test_board_comments.py

| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_the_brd_shim_fails_only_comment_calls_while_down` | `board_down_comments` | Run 1's comment warnings (`commands[0]`) with every card still set `done` and no comment posted (`observed.between`), and run 2's comments posted once the shim is up (`observed.after_second`). The shim itself is tested by `test_board_comments.py`'s `test_the_brd_shim_fails_only_comment_calls_while_down`: while down, `brd comment list` and `brd comment add` exit 1 with the shim's message and nothing posted, `brd show` and `brd update --status` pass; once up, comments work |
| `test_board_down_run_ends_done_with_warnings_and_next_life_flushes` | `board_down_comments` | `commands[0]`, with `brd comment` down: exit 0, done, not escalated, `completed` a1, a2, b1, c1; the run `done` in `runs[0].final_status`; exactly five comment warnings, one per subtask's `<r1>/<card>/done` key and one for the milestone's `<r1>/<milestone>/run-end:<token>` key, each `(attempt 1 of 3)`, `will retry`, ending with the shim's message. `observed.between`: every card `done`, none commented. `commands[1]`: done, nothing completed, a new run id, no comment warning. `observed.after_second`: each subtask one comment by `am`, first line `am · done · run <r1>`, its branch, keyed `<r1>/<card>/done`, at most 1500 characters; no story commented; the milestone's run-end comments of run 1 (keyed as warned) and run 2. `commands[2]`: done, no comment warning; every subtask's and story's comments in `board.after` unchanged, the milestone's first two unchanged and a third of run 3; every `am-key` once. `am`'s test reads the outbox, a private table, for the keys, states and attempt counts; the warnings name each key with its attempt and the board shows what was posted; `am`'s test compares comment ids, which `board_state` does not keep |
| `test_no_brd_shim_is_left_armed_for_later_tests` | not recorded | hygiene of `am`'s in-process `monkeypatch`; the shim lives in a fresh sandbox per case. No scenario to record |

## tests/e2e/test_integrate.py

| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_stories_that_touch_different_files_integrate_with_no_resolver` | `integrate_clean` | In the lane form, two lanes at once under the default four slots. `commands[0]` exits 0, done, not escalated, with `data.integrated` `{"branch": "m3-integrate", "worktree": <the integration worktree>, "merged": [A, B], "resolved": []}`; `observed.files` holds `a.txt` and `b.txt` as each story wrote them on `m3-integrate`; `observed.launches` (the stand-in's log, for `read_fake_log`) is non-empty with no `resolve` launch; `am status` stands in for `_load_run`: `runs[0].final_status.run` is `done`, no story has card id `integrate`, no story of the status read is titled `Integrate`, and no phase is named `resolve`; a1's and b1's branches are in `git.after.contains["m3-integrate"]`; `observed.merge_in_progress` false; `main` unmoved, the root worktree on `main`, `observed.remotes` and `observed.remote_refs` empty; `observed.properties` all true |
| `test_a_same_line_conflict_is_resolved_verified_and_left_on_the_integration_branch` | `integrate_conflict_resolved` | In the lane form. `commands[0]` exits 0, done, with `data.integrated.resolved` [B] and `merged` [A, B]; `observed.shared` holds A's line then B's, with no markers, both in the integration worktree and on `m3-integrate`; `observed.merge_in_progress` false and `observed.worktree_status` empty; `git.after.contains` puts a1's and b1's branches in `m3-integrate`, for `_is_ancestor`; exactly one `resolve` launch in `observed.launches`, its `cwd` the integration worktree; `am status` for `_load_run`: the run `done`, one story with card id `integrate`, titled `Integrate`, `done`, whose one row is B's with phases `resolve` then `verify`, each `done`; the base untouched as above; `stories_after_blockers` is given the `integrate` story as blocked by A and B, so it keeps that the Integrate story starts only after both lanes end |
| `test_a_clean_merge_that_breaks_the_suite_escalates_at_integrate` | `integrate_red_suite` | In the lane form. The verify command is `python3 -B check.py`, not `am`'s `shlex.join([sys.executable, ...])`, so no machine path reaches the recording. `observed.base_suite` exits 0 on the seeded `main`; `commands[0]` exits 1 with `data.escalated` true, `phase` `integrate`, `story` null, `files` [], no `integrated`, and a `detail` naming `check.py` and `test_calc_extra.py`; `observed.merge_in_progress` false; a1's and b1's branches in `m3-integrate`; `observed.suites.a1` and `observed.suites.b1` exit 0 (green alone), `observed.suites.integrate` exits non-zero with `test_calc_extra.py` in its last stderr line; no `resolve` launch; `runs[0].final_status.run` is `escalated`; the base untouched as above |

## tests/e2e/test_detached_run.py

| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_a_detached_milestone_run_outlives_its_parent_and_leaves_its_report` | `detached_milestone` | `commands[0]` exits 0 with exactly `run_id`, `pid`, `log` and `detached` true, `log` being `observed.run_dir` + `/run.log`; `observed.log_mode` and `observed.report_mode` are `0o600`; `observed.held`: the child's pid alive and a session leader while a1 is held after the parent exited; `commands[1]` (`am runs` while held) lists one row, the run, its lease held by `data.pid` and live; `observed.report` is ok, done, of the run; the final `listing` shows the run with no lease (in place of `_lease`, read by command, not from `am`'s lease table); `runs[0].final_status.run` is `done` |
| `test_a_detached_board_run_outlives_its_parent_and_leaves_its_report` | `detached_board` | `commands[0]` exits 0 with exactly `board`, `detached`, `pid`, `log`, `report` and `levels` (one level of the milestone); `log` and `report` are `<boards>/<stem>.log` and `<boards>/<stem>.report.json` with one stem, which the `board-file` mask keeps as one `<board:N>`; `observed.digest_matches`: the stem's digest is the sha256 of the resolved root, computed at record time; both files `0o600`; `observed.held`: alive, a session leader, and no report before the release; `commands[1]` lists one row whose lease is `data.pid`'s and live; `observed.report`: ok, the board ok, one `done` entry of the milestone run by the listed run; the final `listing` shows no lease |

## tests/e2e/test_detached_pause_resume.py

| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_a_detached_milestone_run_is_watched_paused_and_resumed_to_done` | `detached_milestone_pause_resume` | `commands[0]` detaches; `streams[0]` (`am watch RUN --follow`) starts with the hello, no `ok`, `event` `watch`, `schema` 2, an `am` key, `runs_dir` equal to `observed.runs_dir`. The follower starts once a1 is held, not right after the detach as in `am`'s test: the journal is then still, so the hello's `head` is the same on every pass, and a detached live run is still what it is not refused for. `commands[1]`: `started` with a live lease; `commands[2]` (pause): the run, `pause` requested and effective, not already requested; `commands[3]`: one handled pause, polled by `am status` (`control_handled`); `observed.report` paused, the run, `am resume <run>`, no escalation keys, a1 not completed, stopped exactly before a1's `review`; `commands[4]` `stopped`; `commands[5]` (resume, with `--verify`): done, resumed, the same run, a1 completed, A, B and C merged; `runs[0].final_status.run` `done`, no lease in `listing` (for `_lease`); the stream's event lines equal `commands[6]` (`am watch RUN`)'s events, `seq` strictly increasing from 1, and the run's statuses hold started, stopped, started, done in order; `observed.interrupt` is exit 0 with no stderr after `SIGINT` |

## tests/e2e/test_detached_board_pause_resume.py

| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_a_detached_board_is_watched_with_all_and_one_milestone_is_paused_and_resumed` | `detached_board_pause_resume` | In the lane, board and watch form (`lanes.watch_form`): the two milestones' runs go at once. `commands[0]` detaches with `levels` `[{"level": 0, "milestones": [first, second]}]`; the runs are named by their `am status` stories (`observed.run_of`), not by their first `run_upsert`. Story B and second's run finish before the pause, a deliberate difference from `am`'s test (where b1 may park anywhere and `stopped` is checked with `in`): it fixes what parks. `streams[0]` (`am watch --all --follow`, started at that still point) has the hello as in `detached_milestone_pause_resume`; `commands[1]` first's run `started`, lease live; `commands[2]` pauses first's run, and no command addresses second's; `observed.report`: ok, `board` true, `ok` false, the detach's levels, entries first then second, first `stopped`, paused, its run, `am resume <first>`, no escalation keys, a1 not completed, stopped exactly before a1's `review`; second `done`, its run, C and D merged; `commands[3]`/`[4]` first `stopped`, second `done`; `commands[5]` (resume, with `--verify`) done, resumed, first's run, a1 completed, A and B merged; first's final status `done` and both leases null in `listing` (for `_lease`); `observed.report_unchanged`; each run's stream lines equal its lines in `commands[6]` (`am watch --all`) once formed, first's statuses hold started, stopped, started, done, second's end `done` and never hold `stopped`; `observed.interrupt` exit 0, no stderr. The raw-stream assertions of `am`'s test (equal per run, `seq` strictly increasing), which the forming renumbers, are kept as `stream_equals_read` and `stream_seqs_increase` in `observed.properties`, computed before forming |

## tests/e2e/test_live_control.py

| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_a_paused_milestone_resumes_with_nothing_dispatched_twice` | `live_pause_resume` | In the lane form. `am`'s in-process hold of a1's `plan` and its `apply_pending` wrapper are, here, the stand-in's targeted hold and `am status` polled until the pause is handled (`control_handled`); `am` runs in the foreground as a command and the run id is read from `am runs`. Story B (b1) is done before the pause, a difference from `am`'s test, where b1 may park anywhere. `commands[0]` (pause): the run, `pause` requested and effective, not already requested; `commands[1]` exits 0, `paused`, its run id, `am resume <run>`, no `canceled`, `cancelled` or escalation keys; `commands[2]` `stopped`; `observed.branches_paused` has no `m3-integrate`; `observed.launches_paused` (the stand-in's log, for `read_fake_log`) holds a1's explore to plan once each; `commands[3]` (resume, with `--verify`) done, resumed, the same run, a1 completed, A and B merged; `commands[4]` `done` and `m3-integrate` in `observed.branches`; `observed.launches` holds every agent phase once for a1 and b1 and nothing counted before the resume grew; `observed.properties` all true |
| `test_a_cancelled_milestone_is_refused_by_resume_and_relaunched_from_scratch` | `live_cancel_relaunch` | In the lane form, held and controlled as above, story B done first. `commands[0]` (cancel) `cancel` requested and effective; `commands[1]` exits 0, `canceled`, no `cancelled`, `resume`, `paused` or escalation keys; `commands[2]` `canceled`; no `m3-integrate`; a1's explore to plan once in `observed.launches_canceled`; `commands[3]` (resume) exits 3 refused with `NotResumableError` naming `canceled`, `observed.launches_refused` equal to the launches before it, and `commands[4]` still `canceled`; `commands[5]` (the relaunch) exits 0, done, not escalated, a new run id, a1 completed, A and B merged, and `observed.launches_relaunch` holds every agent phase of a1 once, `explore` included; `commands[6]` the canceled run still `canceled`; properties for both runs |
| `test_a_reset_of_a_paused_milestone_whose_worktree_was_removed_relaunches_it_from_worktree` | `live_reset_relaunch` | In the lane form, held and paused as above, story B done first; b1 is drawn again until its id sorts after a1's, so `am reset`'s `cards` are in one order. `commands[1]` paused, `commands[2]` `stopped`, a1's explore to plan once; `observed.worktree_before`, `worktree_removed` (by `shutil.rmtree`) and `branch_kept`; `commands[3]` (reset) exactly `run_id`, `previous_status` `stopped`, `status` `canceled`, `already_canceled` false, a1's row `{"card_id", "workflow": "task", "open_in": null}`, every `open_in` null, and `am`'s message word for word; `commands[4]` (resume) exits 3 with exactly `am`'s `NotResumableError`, nothing launched; `commands[5]` (the relaunch) done with a new run id, A and B merged; `commands[7]` (`am status` of the new run, in place of `_subtask_of`): a1 `done`, its first phase `worktree` `done`; `observed.worktree_after`: the worktree exists again and its `HEAD` is a1's branch; a1's agent phases once each in the relaunch, `explore` included; `commands[6]` the reset run still `canceled` |

## tests/e2e/test_agent_signals.py

| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_without_isolation_the_agents_pkill_kills_a_matching_process_but_not_the_engine` | `signals_unisolated_detached` | Detached, where `am`'s test runs in the foreground: the recorder's `am` is `uv run --project <pin> am ... --verify V`, and `uv` keeps `V` in its own command line for as long as a foreground run lives (`argv_guard` strips only `am`'s), so the agent's `pkill -f V` would signal `uv`, a process `am`'s test does not have. Detached, `uv` has exited before a1 is released and the engine is the only `am` process left. `bwrap` missing fails recording instead of `bwrap_ready`'s skip. `commands[0]` detaches; `observed.engine`, read from the lease pid's `/proc/<pid>/cmdline` while a1 is held (`_assert_neutral`): the hidden flag present, no `--verify`, no `--verify=`, neither `V` nor its last word; `observed.held`: alive, a session leader, the lease pid the envelope's; `observed.stand_in`: the sleeper alive while held, then exit -15; `observed.pkills` (the stand-in's raw log): a1's `pkill -f V` returned 0, a2's 1; the first `run_upsert` of `runs[0].reads.events` has `config.launcher` `direct` (for `_recorded_launcher`); `observed.report` ok and done; the run `done`, no lease |
| `test_under_bwrap_an_agents_pkill_reaches_neither_the_engine_nor_the_stand_in` | `signals_bwrap_foreground` | `commands[0]` (foreground, `--isolation bwrap`) exits 0, not -15 or -9, ok, done; the engine's pid is the lease pid in `am runs` (the foreground child is `uv`), its command line neutral and alive while held; the sleeper alive while held and still alive at the end (`exit` null); launcher `bwrap`; each of the two implements logged `pkill -f V` returning 1 and `pkill -f ''` returning 0 |
| `test_under_bwrap_a_detached_engine_survives_its_agents_pkill` | `signals_bwrap_detached` | `commands[0]` detaches; while held the lease pid equals the envelope's `pid`, leads its session, and its command line is neutral; the sleeper alive throughout; the two implements' pkills as in the foreground case; launcher `bwrap`; `observed.report` ok and done |

## tests/e2e/test_harness_timeout.py

| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_a_harness_past_its_timeout_is_killed_and_a_resume_keeps_the_timeout` | `timeout_killed_and_resumed` | The timeout is 60 s by the CLI, where `am`'s test passes 2 s through the Python API, below the CLI's floor; a1's `explore` is held by a targeted 120 s hold that nothing releases, and the resume is given the same hold. `commands[0]` exits 1, escalated, `subtask` a1, `failed_phase` `explore`; `observed.held_first`: the hold file existed; `commands[1]` (`am status` after the first run, for the first life's `(attempt,) = phase.attempts`): a1's `explore` has one attempt; `commands[2]` (resume, with `--verify`, no `--harness-timeout`) exits 1, escalated and resumed; `runs[0].reads.status` (in place of `_load_run`): a1's `explore` `failed`, attempts 1 and 2, each `harness_error` with no exit status and `dispatch.timeout` 60.0; `observed.killed`: each attempt's raw duration from 60 s to below the hold's 120 s give-up (in place of `duration < GIVE_UP`); the phase's `detail` says `timed out` (its seconds masked by `harness-killed`); every `run_upsert` in `runs[0].reads.events` carries `config.harness_timeout` 60.0, before and after the resume (for `run.config.harness_timeout`); the run `escalated` |

## tests/e2e/test_multi_process.py

| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_am_returns_the_exit_code_and_the_parsed_envelope` | `multi_repo_dir_refused` | `commands[0]` (`am runs --repo-dir <sandbox>/no-such-repo`) exits 3 with a failed envelope whose `error.type` is `RepoDirError`; `listing` lists no run and `runs`, `board.changes` and `git.changes` hold nothing |
| `test_a_console_spawn_runs_am_through_a_script_calling_cli_entry` | `multi_repo_dir_refused` | `commands[0]`, through the console script `uv run --project <pin> am` starts, the entry `am`'s `spawn_am_console` imitates: exit 3, `RepoDirError`. The assertions on the script's path and text are about `am`'s test fixture and have no command-level counterpart |
| `test_a_console_spawned_run_with_verify_survives_the_argv_guard_reexec` | `multi_repo_dir_refused` | `commands[1]` (`am run --card 0123abcd-4567-89ef-0123-456789abcdef --repo-dir <missing> --branch-prefix m1 --verify "test -n am-a6-console-seam" --isolation none`) exits 3 with an envelope, not a traceback, whose `error.type` is `RepoDirError`: the argv guard's re-exec reached the repository check |
| `test_a_child_that_prints_no_envelope_fails_with_its_output` | not recorded | hygiene of `am`'s own test fixtures (`am_processes`, `finish_am`); no `am` behaviour to record. No scenario to record |
| `test_the_child_env_inherits_the_tests_and_overlays_the_given_one` | not recorded | hygiene of `am`'s own test fixtures (the child environment of `spawn_am`); no `am` behaviour to record. No scenario to record |
| `test_wait_for_file_fails_fast_with_the_output_of_a_child_that_exited` | not recorded | hygiene of `am`'s own test fixtures (`wait_for_file`); no `am` behaviour to record. No scenario to record |
| `test_wait_for_file_fails_at_its_deadline_while_the_child_lives` | not recorded | hygiene of `am`'s own test fixtures (`wait_for_file`); no `am` behaviour to record. No scenario to record |
| `test_wait_for_file_returns_the_path_once_it_exists` | not recorded | hygiene of `am`'s own test fixtures (`wait_for_file`); no `am` behaviour to record. No scenario to record |
| `test_closing_kills_and_reaps_every_live_child` | not recorded | hygiene of `am`'s own test fixtures (`am_processes`); no `am` behaviour to record. No scenario to record |
| `test_the_hold_names_its_markers_by_the_fakes_short_id` | not recorded | hygiene of `am`'s own test fixtures (the `hold` fixture); no `am` behaviour to record. No scenario to record |
| `test_release_all_releases_every_held_card` | not recorded | hygiene of `am`'s own test fixtures (the `hold` fixture); no `am` behaviour to record. No scenario to record |
| `test_a_card_a_live_milestone_claims_is_refused_to_every_other_process` | `multi_claimed_card_refused` | `am`'s "hold all, release the others" is a targeted hold of a1's `implement`. `commands[1]` (`am run --card a2`, prefix `m10`) exits 3 refused as `ClaimedError`, its message holding `card <a2> is` and the run id; `listing` lists only that run; no name in `observed.between.branches` and no path in `observed.between.worktrees` ends in a2's short id (for `worktree_for(...).exists()`); `commands[2]` (`am resume`) exits 3 refused as `RunIsLiveError` (its holder masked by `run-is-live`); `commands[3]` (`am status` while held): `started`, the lease live, `card:<a2>` among the claims; `observed.lease_in_group`: the lease pid is in the process group of the `uv` child the recorder started, in place of `lease.pid == milestone.pid` (the recorder's child is `uv`, not `am`); `commands[0]` exits 0, done, the same run, integrated on `m10-integrate`; `commands[4]` `done` with no claims; every card `done`, `main` unmoved |
| `test_two_milestones_with_different_prefixes_run_at_once_and_stay_apart` | `multi_two_prefixes` | In the lane and board form: two `am` processes at once, prefixes `m10a` and `m10b`, one slot each, so the count-2 implement rendezvous is met only by the two processes overlapping. Both commands exit 0, ok, done, with two run ids; first completed a1, b1 and merged A, B on `m10a-integrate`, second c1, d1 and C, D on `m10b-integrate`; `git.after.contains` (for `_is_ancestor`) holds a1's and b1's branches in `m10a-integrate` and not in `m10b-integrate`, and c1's and d1's the reverse; both integration branches in `git.after.branches`; `observed.arrived` is 4; every card of the board `done` (for `_assert_rolled_up`: every parent's roll-up is `done`); `observed.properties` all true, with `implements_meet` (a1's and c1's implements intersect, from the raw statuses) in first's set |
| `test_a_second_milestone_on_a_prefix_in_use_is_refused_by_its_integration_branch` | `multi_prefix_in_use_refused` | first's milestone (prefix `m10`) held in a1's `implement`; `commands[1]` (second's milestone, prefix `m10`) exits 3 refused as `ClaimedError`, its message holding `branch m10-integrate is` and first's run id; `listing` lists only first's run; no branch in `observed.between` (read right after the refusal) or in `git.after.branches` ends in c1's or d1's short id; `commands[0]` exits 0, done, on `m10-integrate`; first, A, B, a1 and b1 `done`, second, C, D, c1 and d1 not; `main` unmoved |
| `test_resume_takes_over_a_killed_milestone_and_finishes_it` | `multi_resume_takes_over` | a1 held in `implement`; `commands[1]` (`am status` while held) `started` with a live lease; `observed.stand_in_apart`: the held stand-in is not in the `uv` child's process group (for `fake_pid != milestone.pid`); `commands[0]` is that child killed, exit -9 and no envelope; the orphaned stand-in is killed by the pid it wrote, as `am`'s `_kill_orphaned_fake` does; `commands[2]` (`am resume`) exits 0, done, resumed, the same run, `took_over.pid` the held lease's pid (one `<pid:N>`); `commands[3]` `done` with no claims; every card `done`, `main` unmoved |

## tests/e2e/test_exactly_once.py

| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_resume_after_implement_returns_adopts_it` | not recorded | `am`'s test kills the manager in-process after implement's attempt is recorded `ok` and before the next checkpoint is saved, a window of store writes only; see `exactly_once_adopt_implement` |
| `test_no_kill_switch_is_left_armed_for_later_tests` | not recorded | hygiene of `am`'s in-process `monkeypatch` of `bridge.call_agent`. No scenario to record |

## tests/e2e/test_store_contention.py

| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_am_run_blocked_past_the_retry_budget_is_a_store_busy_envelope_at_exit_3` | `store_busy_exit_3` | `am run --card a1` (prefix `m10`) held in a1's `implement`; then a child process holds `am.db`'s write lock (`BEGIN IMMEDIATE`, reading no table) and a1 is released. `am` runs with its default retry budget (a 30 s busy timeout, 5 attempts within 10 s), not `BUSY_ENTRY`'s shortened one, which no flag or variable sets. `commands[0]` exits 3, a failed envelope, `StoreBusyError`, its message starting `record_` and holding `stayed busy or locked` (its seconds masked by `store-busy-elapsed`); `commands[1]` and `commands[2]` (`am events` under the lock, before the release and after `am` exited) are equal, for `held_head == head`; `listing` lists one run; `runs[0].reads.status`'s `integrity` is checked with no mismatch, for `store_replay.diverging(...) == []`; the run not `done`, a1 not `done` |
| `test_two_am_processes_on_different_runs_keep_every_event_in_order` | `store_two_processes_in_order` | In the lane and board form, as `multi_two_prefixes` but with `am`'s test's argv (no `--isolation`). `observed.store`, computed from the two runs' raw `am events` before the board form renumbers `gseq`: `seqs_from_one` (each run's `seq` is 1..n, for `run_seq`), `gseqs_increase`, `gseqs_disjoint` and `gseqs_interleave` (each run committed before and after the other), all true; each run's `am status` `integrity` checked with no mismatch, for `diverging(...) == []`; `observed.arrived` 4; every card `done`; `observed.properties` all true. `replayed == loaded` compares two private in-memory loads of one run, which no command prints: it has no command-level counterpart |

## tests/test_cli.py

| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_error_envelope_carries_the_exception_class_name_and_message` | `contract_run` | In `contract_run`, `unknown-card`: a refusal's envelope carries the exception's class name and its message: exit 3, `{"ok": false, "error": {"type": "BoardError", "message": ...}}`, the class name `am` raised and `brd`'s message naming the id |
| `test_an_unknown_card_is_an_envelope_with_brds_own_message` | `contract_run` | In `contract_run`, `unknown-card`: exit 3, `BoardError`, the unknown id in the message |
| `test_a_parentless_card_is_refused_before_a_run_exists` | `contract_run` | In `contract_run`, `parentless`: exit 3, `ParentlessCardError` naming the loose card |
| `test_a_failing_parent_lookup_is_an_envelope_and_leaves_no_run_directory` | not recorded | The `am` test replaces one of `am`'s functions to put a fault inside `am`'s process; no command reaches that state but by a race; see `contract_in_process_fault` |
| `test_a_repo_dir_that_is_not_a_directory_is_an_envelope` | `contract_run` | In `contract_run`, `repo-dir-missing`: exit 3, `RepoDirError` naming `missing` |
| `test_a_card_id_that_is_not_a_uuid_is_an_envelope_not_a_traceback` | not recorded | The `am` test makes the board answer with an id that is not a UUID; `brd` only mints UUIDs, and `--card nope` is recorded as `contract_run`'s `non-uuid-card`; see `contract_non_uuid_card` |
| `test_an_engine_error_escaping_the_walk_reaches_the_operator` | not recorded | The `am` test replaces one of `am`'s functions to put a fault inside `am`'s process; no command reaches that state but by a race; see `contract_in_process_fault` |
| `test_run_without_branch_prefix_is_a_usage_error_not_an_envelope` | `contract_run` | In `contract_run`, `no-prefix`: exit 2, `--branch-prefix` on stderr, no envelope |
| `test_a_story_cycle_from_the_board_is_an_envelope_naming_both_stories` | not recorded | The `am` test serves a cyclic tree or census in-process; `brd block` refuses to store a cycle; see `contract_story_cycle` |
| `test_a_story_cycle_in_the_census_is_named_as_a_trail_by_the_dag_check` | not recorded | The `am` test serves a cyclic tree or census in-process; `brd block` refuses to store a cycle; see `contract_story_cycle` |
| `test_an_unknown_milestone_is_an_envelope` | `contract_run` | In `contract_run`, `unknown-milestone`: exit 3, `MilestoneNotFoundError` naming `Milestone 404` |
| `test_a_milestone_dry_run_with_a_missing_repo_dir_is_an_envelope` | `contract_run` | In `contract_run`, `dry-run-missing-repo`: exit 3, `RepoDirError` naming `missing`; `observed.created` holds `[]` for it |
| `test_a_milestone_dry_run_outside_a_brd_project_is_a_board_error` | `contract_run` | In `contract_run`, `dry-run-no-board`: exit 3, `BoardError` for a git repository that is not a board |
| `test_bad_run_targets_are_usage_errors_that_start_nothing` | `contract_run` | In `contract_run`, the `run-target-*` commands, one per argv of the test's table: each exit 2 with no envelope and the table's word on stderr |
| `test_bad_board_targets_are_usage_errors_that_start_nothing` | `contract_run` | In `contract_run`, the `board-target-*` commands, one per argv of the test's table: each exit 2 with no envelope and the table's word on stderr |
| `test_the_run_examples_and_help_show_the_board_mode` | `contract_run` | In `contract_run`, `help`: the board mode in the options and examples: exit 0, the help mentions `--board` |
| `test_status_for_an_unknown_run_id_is_an_envelope` | `contract_status` | In `contract_status`, `unknown-run`: exit 3, `UnknownRunError` naming `no-such-run` |
| `test_status_with_no_run_id_against_a_project_with_no_runs_is_an_envelope` | `contract_status` | In `contract_status`, `no-runs-latest`: exit 3, `UnknownRunError` saying there is no most recent run |
| `test_status_error_paths_are_unchanged_and_close_the_snapshot` | not recorded | The `am` test replaces one of `am`'s functions to put a fault inside `am`'s process; no command reaches that state but by a race; see `contract_in_process_fault` |
| `test_runs_before_without_limit_is_refused_before_the_database_is_opened` | `contract_runs` | In `contract_runs`, `before-without-limit`: exit 3, `CliError` `--before requires --limit` |
| `test_runs_limit_below_one_is_refused` | `contract_runs` | In `contract_runs`, `limit-zero`: exit 3, `CliError` `--limit must be at least 1, got 0` |
| `test_runs_before_neither_a_run_id_nor_a_timestamp_is_an_unknown_run` | `contract_runs` | In `contract_runs`, `before-neither`: exit 3, `UnknownRunError`, neither a run id nor an ISO 8601 timestamp |
| `test_runs_before_a_run_on_a_repo_with_no_project_is_unknown` | `contract_runs` | In `contract_runs`, `before-no-project`: exit 3, `UnknownRunError`, R is not in the projection for the empty folder |
| `test_a_missing_repo_dir_is_an_envelope_for_both_read_commands` | `contract_status` | In `contract_status`, `missing-repo-status` and `missing-repo-runs`: both exit 3, `RepoDirError` naming `missing` |
| `test_a_repo_dir_that_is_a_file_is_an_envelope_for_both_commands` | `contract_status` | In `contract_status`, `file-repo-status` and `file-repo-runs`: both exit 3, `RepoDirError` for a path that is a file |
| `test_events_unknown_run_refuses` | `contract_events` | In `contract_events`, `unknown-run`: exit 3, `UnknownRunError` with `am`'s machine-wide message |
| `test_events_rejects_limit_below_one_before_opening_the_db` | `contract_events` | In `contract_events`, `limit-zero`: exit 3, `CliError` with `am`'s message for each value |
| `test_events_rejects_negative_after_seq_before_opening_the_db` | `contract_events` | In `contract_events`, `after-seq-negative`: exit 3, `CliError` with `am`'s message for each value |
| `test_events_ignores_the_working_directory` | `contract_events` | In `contract_events`, `here`, `there` (another working directory, same stdout) and `repo-dir` (exit 2): `here` and `there` exit 0 with the same envelope; `repo-dir` exits 2 |
| `test_events_tail_and_before_seq_of_an_unknown_run_refuse` | `contract_events` | In `contract_events`, `tail-unknown` and `before-seq-unknown`: exit 3, `UnknownRunError` with `am`'s machine-wide message |
| `test_events_rejects_tail_and_before_seq_below_one_before_opening_the_db` | `contract_events` | In `contract_events`, `tail-zero` and `before-seq-zero`: exit 3, `CliError` with `am`'s message for each value |
| `test_events_rejects_conflicting_paging_flags_before_opening_the_db` | `contract_events` | In `contract_events`, the `paging-*` commands, one per pair of the test's table: exit 3, `CliError` with the message of each row |
| `test_events_value_checks_come_before_combination_checks` | `contract_events` | In `contract_events`, `value-before-combination`: exit 3, `CliError` with the value message, not the combination one |
| `test_events_refuses_a_bad_form_before_opening_the_db` | `contract_events` | In `contract_events`, the `form-*` commands, one per form of the test's table: exit 3, `CliError` with the message of each row |
| `test_logs_for_an_unknown_run_is_an_envelope` | `contract_logs` | In `contract_logs`, `unknown-run`: exit 3, `UnknownRunError` naming `no-such-run` |
| `test_logs_for_a_card_that_is_not_in_the_run_is_an_envelope` | `contract_logs` | In `contract_logs`, `unknown-card`: exit 3, `UnknownCardError` naming the card and the run |
| `test_logs_for_an_unknown_phase_or_attempt_is_an_envelope` | `contract_logs` | In `contract_logs`, `unknown-phase` and `unknown-attempt`: exit 3, `UnknownPhaseError` naming `reveiw` and `implement`; `UnknownAttemptError` naming `9` |
| `test_logs_with_a_repo_dir_that_is_not_a_directory_is_an_envelope` | `contract_logs` | In `contract_logs`, `repo-dir-missing`: exit 3, `RepoDirError` naming `missing` |
| `test_logs_for_a_deterministic_phase_with_no_attempt_on_disk_is_an_envelope` | `contract_logs` | In `contract_logs`, `step-no-attempt`: exit 3, `UnknownAttemptError`, `has no recorded attempt yet` |
| `test_logs_for_a_deterministic_phase_names_the_attempts_it_has` | `contract_logs` | In `contract_logs`, `step-names-attempts`: exit 3, `UnknownAttemptError`, `recorded attempts: 1`, for `--attempt 7` and `--attempt 0` |
| `test_resume_of_an_unknown_run_is_an_envelope` | `contract_resume` | In `contract_resume`, `unknown-run`: exit 3, `UnknownRunError` naming `no-such-run` |
| `test_resume_of_a_run_with_nothing_in_flight_is_an_envelope` | `contract_resume` | In `contract_resume`, `done-card-run`: exit 3, `NotResumableError`, no work in flight, naming `done` |
| `test_resume_with_a_repo_dir_that_is_not_a_directory_is_an_envelope` | `contract_resume` | In `contract_resume`, `repo-dir-missing`: exit 3, `RepoDirError` naming `missing` |
| `test_a_refused_task_resume_with_a_differing_verify_says_nothing_of_the_suite` | not recorded | The `am` test plants a changed workflow digest in `am`'s private checkpoint rows, and no command changes `am`'s workflow at the pinned commit; see `contract_checkpoint_mismatch` |
| `test_a_refused_resume_with_a_differing_verify_leaves_the_record_unchanged` | not recorded | The `am` test plants a changed workflow digest in `am`'s private checkpoint rows, and no command changes `am`'s workflow at the pinned commit; see `contract_checkpoint_mismatch` |
| `test_a_pygents_resume_across_a_workflow_change_is_an_envelope_at_exit_three` | not recorded | The `am` test plants a changed workflow digest in `am`'s private checkpoint rows, and no command changes `am`'s workflow at the pinned commit; see `contract_checkpoint_mismatch` |
| `test_the_removed_engine_flag_is_a_usage_error_that_starts_nothing` | `contract_run` | In `contract_run`, the `engine-flag-*` commands, on `run` and on `resume`: each exit 2 with no envelope and `--engine` on stderr |
| `test_the_help_offers_no_engine_flag` | `contract_run` | In `contract_run`, `help`: no `--engine`; also `contract_resume`'s `help`: exit 0 and no `--engine` in the help |
| `test_resume_help_says_the_recorded_suite_is_used` | `contract_resume` | In `contract_resume`, `help`: the recorded suite is used: exit 0 and `recorded suite is used` in the flattened help |
| `test_a_milestone_resume_across_a_workflow_change_is_exit_three_and_writes_nothing` | not recorded | The `am` test plants a changed workflow digest in `am`'s private checkpoint rows, and no command changes `am`'s workflow at the pinned commit; see `contract_checkpoint_mismatch` |
| `test_resuming_a_finished_milestone_run_is_exit_three_and_writes_nothing` | `contract_resume` | In `contract_resume`, `done-milestone-run`: exit 3, `NotResumableError`, `finished; start new work with am run --milestone`; `observed.created` holds `[]` for it |
| `test_a_request_to_an_unknown_run_is_refused` | `contract_pause` | In `contract_pause`, `unknown-run`: exit 3, `UnknownRunError` naming `no-such-run`; `contract_cancel`'s `unknown-run` is the same for `cancel` |
| `test_a_request_to_a_run_that_is_not_started_is_refused_and_names_its_status` | `contract_pause` | In `contract_pause`, `done-run`: `NotRunningError` naming `done`: exit 3, `NotRunningError`, `run <D> is done, not started`; `contract_cancel`'s `done-run` is the same for `cancel`. The other planted statuses are not made by command |
| `test_a_request_to_a_started_run_with_no_live_lease_is_refused` | `contract_pause` | In `contract_pause`, `dead-run`: a dead holder refused as `DeadRunError` naming its pid, host and heartbeat age; the planted no-lease row is not made by any command: exit 3, `DeadRunError` holding `held by pid <pid> on <host>, last heartbeat <age>s ago` (masked by `dead-lease`) |
| `test_a_request_to_a_run_whose_window_has_closed_is_refused` | not recorded | `NotAcceptingError` needs a request inside the few statements a closing run takes; by command that is a race; see `contract_finishing_window` |
| `test_a_dead_lease_is_refused_as_dead_even_when_its_window_has_closed` | not recorded | `NotAcceptingError` needs a request inside the few statements a closing run takes; by command that is a race; see `contract_finishing_window` |
| `test_resume_refuses_run_canceled_in_either_spelling` | `contract_resume` | In `contract_resume`, `canceled-run`, the `canceled` spelling; the legacy `cancelled` spelling exists only as a row the `am` test plants, which no command writes: exit 3, `NotResumableError`, `was canceled` |
| `test_resume_refuses_a_run_whose_lease_is_live_and_writes_nothing` | `multi_claimed_card_refused` | In `multi_claimed_card_refused`, `commands[2]`, `RunIsLiveError`, as card 03.0.2.6 recorded it: exit 3, `RunIsLiveError` |
| `test_a_cancelled_card_run_closes_the_run_and_resume_refuses_it` | `contract_cancel` | In `contract_cancel`, `canceled-pause` (`NotRunningError`) and `canceled-resume` (`NotResumableError`): `NotRunningError` naming `canceled`, and `NotResumableError` |
| `test_a_resumed_card_run_cancelled_mid_phase_is_closed_for_good` | `contract_cancel` | In `contract_cancel`, `resumed-canceled-resume`: a run resumed after a kill, canceled mid-phase, then refused: exit 3, `NotResumableError` |
| `test_a_card_run_is_refused_while_another_live_run_claims_the_card` | `multi_claimed_card_refused` | In `multi_claimed_card_refused`, `commands[1]`, `ClaimedError`, as card 03.0.2.6 recorded it: exit 3, `ClaimedError` |
| `test_a_claim_taken_after_the_preflight_is_refused_leaving_no_run_dir` | not recorded | The `am` test replaces one of `am`'s functions to put a fault inside `am`'s process; no command reaches that state but by a race; see `contract_in_process_fault` |
| `test_a_lease_lost_mid_walk_is_an_envelope_at_exit_3` | not recorded | The `am` test replaces one of `am`'s functions to put a fault inside `am`'s process; no command reaches that state but by a race; see `contract_in_process_fault` |
| `test_a_busy_store_mid_walk_is_a_store_busy_envelope_at_exit_3` | `store_busy_exit_3` | In `store_busy_exit_3`, `commands[0]`, `StoreBusyError` at exit 3, as card 03.0.2.6 recorded it, from a foreign lock rather than an injected one: exit 3, `StoreBusyError` |
| `test_a_resume_refuses_a_card_another_live_run_claims_and_writes_nothing` | `contract_resume` | In `contract_resume`, `claimed-by-live`: exit 3, `ClaimedError` naming s3 and run L |
| `test_watch_refuses_a_negative_since` | `contract_watch` | In `contract_watch`, `since-negative`: exit 3, `CliError` `--since must be 0 or more, got -1` |
| `test_watch_unknown_run_refuses_and_creates_nothing` | `contract_watch` | In `contract_watch`, `unknown-run`, and `observed.created` is `[]`: exit 3, `UnknownRunError` with `am`'s machine-wide message |
| `test_watch_path_like_run_ids_are_unknown_runs` | `contract_watch` | In `contract_watch`, the `path-like-*` commands: each exit 3, `UnknownRunError`, `run '<id>' is not in the projection` |
| `test_watch_selector_refusals` | `contract_watch` | In `contract_watch`, the `selector-*` commands, one per argv of the test's table: each exit 3, `CliError` with the row's message |
| `test_watch_follow_refusal_prints_envelope_and_no_stream` | `contract_watch` | In `contract_watch`, `follow-unknown` and `follow-refused-*`: an envelope at exit 3 and no stream line: each exit 3 with one JSON envelope on stdout (no stream line) and the row's error type |
| `test_watch_follow_start_read_failure_is_an_envelope` | not recorded | The `am` test replaces one of `am`'s functions to put a fault inside `am`'s process; no command reaches that state but by a race; see `contract_in_process_fault` |
| `test_watch_from_now_refused_with_since` | `contract_watch` | In `contract_watch`, `from-now-since`: each exit 3, `CliError` naming `--from-now`, `--since` and `exclusive`, with `--follow` |
| `test_watch_from_now_keeps_existing_refusals_and_since_zero` | `contract_watch` | In `contract_watch`, the `from-now-kept-*` commands, `since-zero` and `since-negative`: each exit 3 with one envelope and the row's type, with `--follow`; `since-zero` exit 0; `since-negative` exit 3 `CliError` |
| `test_watch_since_seq_one_shot_resumes_after_gseq` | `feed_since_seq_resume` | In `feed_since_seq_resume`, as card 03.0.2.2 recorded it: as recorded there |
| `test_watch_from_now_refused_with_since_seq` | `contract_watch` | In `contract_watch`, `from-now-since-seq`: each exit 3, `CliError` with `am`'s exclusive message, with `--follow` |
| `test_watch_since_seq_negative_refused` | `contract_watch` | In `contract_watch`, the `since-seq-negative-*` commands (exit 3) and `since-seq-not-int` (exit 2): each exit 3, `CliError` `--since-seq must be 0 or more, got -1`; `since-seq-not-int` exit 2 with no envelope |
| `test_detach_with_dry_run_is_a_usage_error_that_detaches_nothing` | `contract_run` | In `contract_run`, `detach-dry-run`: each exit 2 with no envelope and `detached` on stderr |
| `test_the_detached_child_reports_a_handled_error_and_releases` | not recorded | The `am` test replaces one of `am`'s functions to put a fault inside `am`'s process; no command reaches that state but by a race; see `contract_in_process_fault` |
| `test_reset_refuses_an_unknown_run_and_creates_no_run_directory` | `contract_reset` | In `contract_reset`, `unknown-run`, and `observed.created` is `[]`: exit 3, `UnknownRunError` naming `no-such-run` |
| `test_reset_refuses_a_run_whose_lease_is_live_and_points_at_am_cancel` | `contract_reset` | In `contract_reset`, `live-run`: `RunIsLiveError` naming `am cancel`: exit 3, `RunIsLiveError` pointing at `` `am cancel <L>` `` (its holder masked by `run-is-live`) |
| `test_reset_refuses_a_finished_run_and_writes_nothing` | `contract_reset` | In `contract_reset`, `done-run`: exit 3, `NotResettableError`, `finished (done), so there is nothing to close` |
| `test_reset_is_refused_at_take_lease_when_a_live_holder_slips_past_the_check` | not recorded | The `am` test replaces one of `am`'s functions to put a fault inside `am`'s process; no command reaches that state but by a race; see `contract_in_process_fault` |
| `test_reset_rereads_the_status_under_the_lease_and_never_overwrites_done` | not recorded | The `am` test replaces one of `am`'s functions to put a fault inside `am`'s process; no command reaches that state but by a race; see `contract_in_process_fault` |
| `test_a_cancel_of_a_dead_run_points_at_am_resume_and_am_reset` | `contract_cancel` | In `contract_cancel`, `dead-run`: `DeadRunError` naming `am resume` and `am reset`: exit 3, `DeadRunError` ending `` `am resume <K>` picks it up, or `am reset <K>` closes it `` |
| `test_resume_refuses_a_reset_run_as_cancelled_and_writes_nothing` | `contract_reset` | In `contract_reset`, `reset-then-resume`: `reset-dead` and `reset-again` exit 0, `already_canceled` false then true; the resume exit 3, `NotResumableError`, `was canceled` |
| `test_a_parentless_card_is_refused_the_same_with_or_without_detach` | `contract_run` | In `contract_run`, `parentless` and `parentless-detach`: both exit 3, `ParentlessCardError`, the same envelope |
| `test_a_claimed_card_is_refused_the_same_with_or_without_detach` | `contract_run` | In `contract_run`, `claimed` and `claimed-detach`: both exit 3, `ClaimedError`, the same envelope but for the heartbeat age |
| `test_run_help_and_examples_document_detach` | `contract_run` | In `contract_run`, `help`: `--detach` documented: exit 0, the help mentions `--detach` |
| `test_story_usage_errors_exit_2_and_dispatch_nothing` | `contract_run` | In `contract_run`, the `story-usage-*` commands, one per argv of the test's table: each exit 2 with no envelope, the table's word, and no `No such option` |
| `test_run_help_and_examples_document_the_story_option` | `contract_run` | In `contract_run`, `help`: `--story` documented: exit 0, the help mentions `--story` |
| `test_verify_from_env_with_the_variable_unset_is_a_usage_error` | `contract_run` | In `contract_run`, `verify-env-unset`: exit 2 with no envelope and `unset` on stderr |
| `test_verify_from_env_with_a_bad_value_is_a_usage_error_that_never_echoes_it` | `contract_run` | In `contract_run`, `verify-env-bad`: exit 2 and the value never in stdout or stderr: each exit 2 with no envelope, and `SECRET` in neither stdout nor stderr |
| `test_resume_verify_from_env_with_a_bad_value_is_a_usage_error` | `contract_resume` | In `contract_resume`, `verify-env-bad`: exit 2 with no envelope, and `SECRET` in neither stdout nor stderr |
| `test_verify_from_env_and_verify_together_are_a_usage_error` | `contract_run` | In `contract_run`, `verify-env-and-verify`: exit 2 with no envelope and `exclusive` on stderr |
| `test_verify_from_env_is_hidden_from_help` | `contract_run` | In `contract_run`, `help`: no `--verify-from-env`; also `contract_resume`'s `help`: exit 0, `--verify` in the help and `verify-from-env` not |
| `test_run_refuses_an_unknown_isolation_mode_as_a_usage_error` | `contract_run` | In `contract_run`, `isolation-unknown`: exit 2 with no envelope |
| `test_an_isolation_mode_this_host_cannot_start_is_refused_before_anything_is_written` | not recorded | Whether `bwrap` or `unshare` can start depends on the host, so it would record differently on another machine; see `contract_isolation_host` |
| `test_a_resume_whose_recorded_mode_cannot_start_is_refused_and_writes_nothing` | not recorded | Whether `bwrap` or `unshare` can start depends on the host, so it would record differently on another machine; see `contract_isolation_host` |
| `test_resume_isolation_accepts_only_none` | `contract_resume` | In `contract_resume`, the `isolation-*` commands: each exit 2 with no envelope |
| `test_run_refuses_a_bad_harness_timeout_with_exit_2_and_calls_nothing` | `contract_run` | In `contract_run`, the `timeout-bad-*` commands: each exit 2 with no envelope and `--harness-timeout` on stderr |
| `test_run_refuses_an_unknown_phase_and_lists_the_agent_phases` | `contract_run` | In `contract_run`, `timeout-unknown-phase`: exit 2 with no envelope, `--harness-timeout` and the seven task agent phases on stderr |
| `test_a_milestone_run_lists_resolve_among_the_agent_phases` | `contract_run` | In `contract_run`, `timeout-milestone-resolve`: exit 2 with no envelope and the eight milestone agent phases, `resolve` among them, on stderr |
| `test_run_dry_run_still_refuses_a_malformed_harness_timeout` | `contract_run` | In `contract_run`, `timeout-dry-run`: each exit 2 with no envelope and `--harness-timeout` on stderr |
| `test_a_bad_run_target_is_refused_before_the_harness_timeout` | `contract_run` | In `contract_run`, `timeout-after-target`: exit 2 with no envelope and `both` on stderr: the bad target is reported first |
| `test_resume_refuses_a_bad_harness_timeout_with_exit_2_and_loads_nothing` | `contract_resume` | In `contract_resume`, the `timeout-bad-*` commands: each exit 2 with no envelope and `--harness-timeout`; `bogus=600` lists the milestone agent phases |
| `test_am_resume_of_a_task_run_refuses_resolve_with_exit_2_and_writes_nothing` | `contract_resume` | In `contract_resume`, `timeout-resolve-task-run`: exit 2 with no envelope, `--harness-timeout` and the task agent phases, before D's status is judged |
| `test_journal_check_with_any_arguments_is_no_such_command` | `contract_am` | In `contract_am`, the `journal-check-*` commands: each exit 2 with no envelope and `No such command 'journal-check'` on stderr |
| `test_help_lists_no_journal_check` | `contract_am` | In `contract_am`, `help`: no `journal-check`: exit 0 and no `journal-check` in the help |

## tests/test_cli_read_only.py

| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_runs_on_an_unknown_repo_is_empty_and_creates_nothing` | `contract_runs` | In `contract_runs`, `empty-unknown`: exit 0, `data.runs` `[]`; `observed.created` holds `[]` for it |
| `test_status_of_a_run_on_an_unknown_repo_refuses_and_creates_nothing` | `contract_status` | In `contract_status`, `unknown-repo-run`: exit 3, `UnknownRunError`, `is not in the projection for`; `observed.created` `[]` |
| `test_status_without_a_run_id_on_an_unknown_repo_refuses_and_creates_nothing` | `contract_status` | In `contract_status`, `unknown-repo-latest`: exit 3, `UnknownRunError`, `no run has been recorded for`; `observed.created` `[]` |
| `test_runs_and_status_on_a_database_without_a_store_id_report_null_and_write_nothing` | not recorded | The state is a hand-written `am.db`: writing it is writing `am`'s private schema; see `contract_private_schema` |
| `test_logs_on_an_unknown_repo_refuses_and_creates_nothing` | `contract_logs` | In `contract_logs`, the three `unknown-repo-*`: each exit 3, `UnknownRunError`, `run 'nope' is not in the projection`; `observed.created` `[]` for each |
| `test_watch_of_an_unknown_run_refuses_and_creates_nothing` | `contract_watch` | In `contract_watch`, `unknown-run`: exit 3, `UnknownRunError`; `observed.created` `[]` |
| `test_watch_all_creates_nothing` | `contract_watch` | In `contract_watch`, `all-before`: exit 0, ok, before any store exists; `observed.created` `[]` |
| `test_a_milestone_dry_run_on_an_unknown_repo_creates_nothing` | `contract_run` | In `contract_run`, `dry-run-creates-nothing`: exit 0, ok; `observed.created` `[]` |
| `test_readers_see_a_run_while_a_writer_holds_a_write_transaction` | `contract_status` | In `contract_status`, `under-lock` and `under-lock-runs`: both exit 0 while another process holds `am.db`'s write lock (`BEGIN IMMEDIATE`, reading no table), listing and showing R |
| `test_a_writer_still_creates_the_projection` | `contract_status` | In `contract_status`, `observed.store_created`: true: `agent-manager/am.db` is in `data_tree` after the first run and was not before it |
| `test_project_run_hides_a_run_another_project_recorded_in_the_same_file` | `contract_status` | In `contract_status`, `other-repo-status` (the in-process `project_run` is private; its effect is this refusal): exit 3, `UnknownRunError`, `run '<B>' is not in the projection` for B, recorded by the second repository in the same store |
| `test_runs_and_status_of_one_repo_never_show_another_repos_run` | `contract_status` | In `contract_status`, `scoped-runs`, `scoped-status`, `dotted-runs`: each exit 0, listing or showing only R, never B; `dotted-runs` names the root as `<root>/../<name>` |
| `test_a_run_of_another_repo_is_an_unknown_run_and_nothing_is_written[status]` | `contract_status` | In `contract_status`, `other-repo-status`: exit 3, `UnknownRunError`, `run '<B>' is not in the projection`; `observed.created` `[]` |
| `test_a_run_of_another_repo_is_an_unknown_run_and_nothing_is_written[logs]` | `contract_status` | In `contract_status`, `other-repo-logs`: exit 3, `UnknownRunError`, `run '<B>' is not in the projection`; `observed.created` `[]` |
| `test_a_run_of_another_repo_is_an_unknown_run_and_nothing_is_written[resume]` | `contract_status` | In `contract_status`, `other-repo-resume`: exit 3, `UnknownRunError`, `run '<B>' is not in the projection`; `observed.created` `[]` |
| `test_a_run_of_another_repo_is_an_unknown_run_and_nothing_is_written[reset]` | `contract_status` | In `contract_status`, `other-repo-reset`: exit 3, `UnknownRunError`, `run '<B>' is not in the projection`; `observed.created` `[]` |
| `test_a_run_of_another_repo_is_an_unknown_run_and_nothing_is_written[cancel]` | `contract_status` | In `contract_status`, `other-repo-cancel`: exit 3, `UnknownRunError`, `run '<B>' is not in the projection`; `observed.created` `[]` |
| `test_a_run_of_another_repo_is_an_unknown_run_and_nothing_is_written[pause]` | `contract_status` | In `contract_status`, `other-repo-pause`: exit 3, `UnknownRunError`, `run '<B>' is not in the projection`; `observed.created` `[]` |
| `test_runs_all_projects_lists_every_repos_runs_and_writes_nothing` | `contract_runs` | In `contract_runs`, `all-projects`: exit 0, B then R with their `project.repo_dir`; `observed.created` `[]` |
| `test_runs_all_projects_ignores_a_repo_dir_that_does_not_exist` | `contract_runs` | In `contract_runs`, `all-projects-missing`: exit 0, B then R, the missing `--repo-dir` ignored |
| `test_runs_before_another_repos_run_is_unknown_unless_all_projects` | `contract_runs` | In `contract_runs`, `before-other`, `before-other-all`: `before-other` exit 3, `UnknownRunError` for B; `before-other-all` exit 0 listing R |
| `test_runs_all_projects_with_no_database_is_empty_and_creates_nothing` | `contract_runs` | In `contract_runs`, `all-projects-no-db`: exit 0, `data.runs` `[]`, before any store; `observed.created` `[]` |
| `test_runs_on_a_newer_machine_database_is_a_store_schema_error` | not recorded | The state is a hand-written `am.db`: writing it is writing `am`'s private schema; see `contract_private_schema` |
| `test_every_store_command_refuses_an_unmigrated_machine_and_writes_nothing` | not recorded | An unmigrated machine is a planted legacy layout; legacy import and `am migrate` are not carried; see `contract_legacy_store` |
| `test_export_refuses_an_unmigrated_machine_and_writes_nothing` | not recorded | `am export` is not carried; see `contract_not_carried` |
| `test_export_of_an_unknown_run_creates_nothing` | not recorded | `am export` is not carried; see `contract_not_carried` |
| `test_status_of_another_repos_run_without_repo_dir_reports_it_and_writes_nothing` | `contract_status` | In `contract_status`, `machine-wide`: exit 0, run B with its `repo_dir`, asked with no `--repo-dir` from the first repository |
| `test_status_run_without_repo_dir_from_a_cwd_with_no_project_reports_it` | `contract_status` | In `contract_status`, `machine-wide-plain`: exit 0, run R, asked from an empty folder |
| `test_status_of_an_unknown_run_without_repo_dir_refuses_and_creates_nothing` | `contract_status` | In `contract_status`, `machine-wide-unknown`: exit 3, `UnknownRunError` with `am`'s machine-wide message |
| `test_events_of_a_run_on_an_unknown_repo_refuses_and_creates_nothing` | `contract_events` | In `contract_events`, `unknown-run`: exit 3, `UnknownRunError` with `am`'s machine-wide message; `observed.created` `[]` |
| `test_events_escalations_on_an_unknown_repo_is_empty_and_creates_nothing` | `contract_events` | In `contract_events`, the two `escalations-empty-*`: each exit 0 with no events, before any run; `observed.created` `[]` for each |
| `test_status_run_without_repo_dir_refuses_an_unmigrated_machine` | not recorded | An unmigrated machine is a planted legacy layout; legacy import and `am migrate` are not carried; see `contract_legacy_store` |
| `test_status_without_run_id_or_repo_dir_reports_the_cwd_repos_latest` | `contract_status` | In `contract_status`, `cwd-latest`: exit 0, run R, from the repository's folder with no id and no `--repo-dir` |
| `test_status_run_with_a_relative_or_home_repo_dir_stays_scoped[a]` | `contract_status` | In `contract_status`, `relative-repo` and `relative-repo-other`: `relative-repo` exit 0 with R; `relative-repo-other` exit 3, `UnknownRunError` for B |
| `test_status_run_with_a_relative_or_home_repo_dir_stays_scoped[~/a]` | not recorded | A `~/a` `--repo-dir` needs `am`'s `HOME` to hold the repository, and the recorder never changes `HOME`; see `contract_home_repo_dir` |
| `test_status_run_with_a_repo_dir_that_is_not_a_directory_is_a_repo_dir_error` | `contract_status` | In `contract_status`, `missing-repo-run`: exit 3, `RepoDirError`; `observed.created` `[]` |
| `test_status_run_without_repo_dir_reports_a_run_whose_project_row_is_missing` | not recorded | The state is a hand-written `am.db`: writing it is writing `am`'s private schema; see `contract_private_schema` |
| `test_status_of_an_unknown_run_without_repo_dir_honours_pretty` | `contract_status` | In `contract_status`, `machine-wide-pretty`: the same envelope as `machine-wide-unknown`, and `observed.pretty` true: stdout is the envelope indented by two with sorted keys |

## tests/test_cli_backup.py

| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_backup_prints_path_and_size_envelope` | `contract_backup` | In `contract_backup`, `explicit`: exit 0, `data.path` the `--out` given and `data.size_bytes` the file's size (`observed.size_matches`) |
| `test_backup_without_out_writes_the_stamped_default` | `contract_backup` | In `contract_backup`, `default`: exit 0, `data.path` under `agent-manager/backups` as `am-<stamp>.db` (masked by `backup-stamp`), the raw stamp taken while the command ran (`observed.default_stamp_near`) |
| `test_backup_over_an_existing_file_is_a_refusal_envelope_at_exit_3` | `contract_backup` | In `contract_backup`, `exists`: exit 3, `BackupRefusedError`, `target_exists` |
| `test_backup_without_a_database_is_a_refusal_envelope_at_exit_3` | `contract_backup` | In `contract_backup`, `no-database`: exit 3, `BackupRefusedError`, `no_database`, before any store; `observed.created` `[]`, so not even the data folder was made |
| `test_backup_pretty_indents_the_envelope` | `contract_backup` | In `contract_backup`, `pretty`: exit 0, and `observed.pretty` true: stdout is the envelope indented by two with sorted keys |

## tests/e2e/test_fake_claude.py

| `am` test | Proof | Why |
|---|---|---|
| `test_the_tier_set_here_is_the_root_conftests_tier_markers` | left | it checks `am`'s marker-based test tiers; here a test's tier is its folder, checked by `xarch`'s `tiers` guard |
| `test_each_test_here_carries_exactly_the_tier_its_helpers_touch` | left | it checks `am`'s marker-based test tiers; here a test's tier is its folder, checked by `xarch`'s `tiers` guard |
| `test_the_prompt_path_is_parsed_out_of_the_adapters_p_sentence` | carried | `tests/scenario/test_fake_claude.py::test_the_prompt_path_is_parsed_out_of_the_adapters_p_sentence`, the same test with no `agent_manager` call and no tier mark |
| `test_an_unrecognised_p_sentence_is_refused_rather_than_guessed` | carried | `tests/scenario/test_fake_claude.py::test_an_unrecognised_p_sentence_is_refused_rather_than_guessed`, the same test with no `agent_manager` call and no tier mark |
| `test_argv_without_a_p_flag_is_refused` | carried | `tests/scenario/test_fake_claude.py::test_argv_without_a_p_flag_is_refused`, the same test with no `agent_manager` call and no tier mark |
| `test_the_phase_is_read_from_the_rendered_prompt_header` | carried | `tests/scenario/test_fake_claude.py::test_the_phase_is_read_from_the_rendered_prompt_header`, the same test with no `agent_manager` call and no tier mark |
| `test_the_result_path_comes_out_of_the_contract_section` | carried | `tests/scenario/test_fake_claude.py::test_the_result_path_comes_out_of_the_contract_section`, the same test with no `agent_manager` call and no tier mark |
| `test_the_schema_is_the_fence_inside_the_contract_not_an_earlier_one` | carried | `tests/scenario/test_fake_claude.py::test_the_schema_is_the_fence_inside_the_contract_not_an_earlier_one`, the same test with no `agent_manager` call and no tier mark |
| `test_a_brief_with_no_result_contract_is_refused` | carried | `tests/scenario/test_fake_claude.py::test_a_brief_with_no_result_contract_is_refused`, the same test with no `agent_manager` call and no tier mark |
| `test_sections_are_read_case_sensitively_from_below_the_phase_header` | carried | `tests/scenario/test_fake_claude.py::test_sections_are_read_case_sensitively_from_below_the_phase_header`, the same test with no `agent_manager` call and no tier mark |
| `test_a_payload_is_generated_from_the_schema_alone` | carried | `tests/scenario/test_fake_claude.py::test_a_payload_is_generated_from_the_schema_alone`, the same test with no `agent_manager` call and no tier mark |
| `test_a_schema_node_with_no_default_is_refused_rather_than_nulled` | carried | `tests/scenario/test_fake_claude.py::test_a_schema_node_with_no_default_is_refused_rather_than_nulled`, the same test with no `agent_manager` call and no tier mark |
| `test_overriding_a_field_the_schema_does_not_have_is_refused` | carried | `tests/scenario/test_fake_claude.py::test_overriding_a_field_the_schema_does_not_have_is_refused`, the same test with no `agent_manager` call and no tier mark |
| `test_the_fake_writes_a_gate_passing_critic_result_where_the_brief_says` | carried | `tests/scenario/test_fake_claude.py::test_the_fake_writes_a_gate_passing_critic_result_where_the_brief_says`, the same test with no `agent_manager` call and no tier mark |
| `test_the_fake_logs_its_phase_and_cwd_beside_the_run_directory` | carried | `tests/scenario/test_fake_claude.py::test_the_fake_logs_its_phase_and_cwd_beside_the_run_directory`, the same test with no `agent_manager` call and no tier mark |
| `test_a_brief_without_a_result_contract_makes_the_fake_exit_non_zero` | carried | `tests/scenario/test_fake_claude.py::test_a_brief_without_a_result_contract_makes_the_fake_exit_non_zero`, the same test with no `agent_manager` call and no tier mark |
| `test_a_feedback_block_after_the_contract_does_not_hide_the_contract` | carried | `tests/scenario/test_fake_claude.py::test_a_feedback_block_after_the_contract_does_not_hide_the_contract`, the same test with no `agent_manager` call and no tier mark |
| `test_the_fake_coder_takes_its_trailer_hash_from_the_brief_not_the_plan_file` | carried | `tests/scenario/test_fake_claude.py::test_the_fake_coder_takes_its_trailer_hash_from_the_brief_not_the_plan_file`, the same test with no `agent_manager` call and no tier mark |
| `test_an_implement_brief_with_no_plan_hash_section_stops_the_fake` | carried | `tests/scenario/test_fake_claude.py::test_an_implement_brief_with_no_plan_hash_section_stops_the_fake`, the same test with no `agent_manager` call and no tier mark |
| `test_a_padded_plan_hash_section_still_produces_a_single_line_trailer` | carried | `tests/scenario/test_fake_claude.py::test_a_padded_plan_hash_section_still_produces_a_single_line_trailer`, the same test with no `agent_manager` call and no tier mark |
| `test_a_stacked_subtask_with_its_own_plan_commits_its_own_implementation` | carried | `tests/scenario/test_fake_claude.py::test_a_stacked_subtask_with_its_own_plan_commits_its_own_implementation`, the same test with no `agent_manager` call and no tier mark |
| `test_a_second_implement_on_the_same_plan_resumes_instead_of_failing` | carried | `tests/scenario/test_fake_claude.py::test_a_second_implement_on_the_same_plan_resumes_instead_of_failing`, the same test with no `agent_manager` call and no tier mark |
| `test_the_review_fail_marker_name_is_the_one_the_e2e_fixtures_write` | carried | `tests/scenario/test_fake_claude.py::test_the_review_fail_marker_name_is_the_one_the_e2e_fixtures_write`, the same test with no `agent_manager` call and no tier mark |
| `test_without_a_marker_the_review_passes_the_real_review_gate` | carried | `tests/scenario/test_fake_claude.py::test_without_a_marker_the_review_reports_a_clean_fully_tagged_branch`, renamed: `am`'s `review_gate` is replaced by the facts it checks (empty porcelain, `commit_count > 0`, every commit tagged) |
| `test_a_marker_naming_the_briefs_branch_makes_a_review_the_real_gate_blocks` | carried | `tests/scenario/test_fake_claude.py::test_a_marker_naming_the_briefs_branch_makes_the_review_report_a_dirty_tree`, renamed: `am`'s `review_gate` is replaced by the fact it blocks on (a non-empty porcelain) |
| `test_a_marker_naming_only_other_branches_does_not_fail_this_review` | carried | `tests/scenario/test_fake_claude.py::test_a_marker_naming_only_other_branches_does_not_fail_this_review`, the same test with no `agent_manager` call and no tier mark |
| `test_the_rendezvous_env_var_names_are_the_ones_the_e2e_fixtures_set` | carried | `tests/scenario/test_fake_claude.py::test_the_rendezvous_env_var_names_are_the_ones_the_e2e_fixtures_set`, the same test with no `agent_manager` call and no tier mark |
| `test_a_rendezvous_marker_name_is_stable_per_cwd_and_filesystem_safe` | carried | `tests/scenario/test_fake_claude.py::test_a_rendezvous_marker_name_is_stable_per_cwd_and_filesystem_safe`, the same test with no `agent_manager` call and no tier mark |
| `test_without_a_rendezvous_dir_implement_neither_waits_nor_writes_a_marker` | carried | `tests/scenario/test_fake_claude.py::test_without_a_rendezvous_dir_implement_neither_waits_nor_writes_a_marker`, the same test with no `agent_manager` call and no tier mark |
| `test_a_met_rendezvous_writes_a_marker_named_for_the_cwd_and_implements` | carried | `tests/scenario/test_fake_claude.py::test_a_met_rendezvous_writes_a_marker_named_for_the_cwd_and_implements`, the same test with no `agent_manager` call and no tier mark |
| `test_a_rendezvous_counts_markers_other_lanes_left` | carried | `tests/scenario/test_fake_claude.py::test_a_rendezvous_counts_markers_other_lanes_left`, the same test with no `agent_manager` call and no tier mark |
| `test_an_unmet_rendezvous_fails_the_fake_before_it_commits` | carried | `tests/scenario/test_fake_claude.py::test_an_unmet_rendezvous_fails_the_fake_before_it_commits`, the same test with no `agent_manager` call and no tier mark |
| `test_the_same_cwd_arriving_twice_counts_once` | carried | `tests/scenario/test_fake_claude.py::test_the_same_cwd_arriving_twice_counts_once`, the same test with no `agent_manager` call and no tier mark |
| `test_a_missing_or_bad_rendezvous_count_is_refused` | carried | `tests/scenario/test_fake_claude.py::test_a_missing_or_bad_rendezvous_count_is_refused`, the same test with no `agent_manager` call and no tier mark |
| `test_a_rendezvous_failure_makes_the_fake_process_exit_1` | carried | `tests/scenario/test_fake_claude.py::test_a_rendezvous_failure_makes_the_fake_process_exit_1`, the same test with no `agent_manager` call and no tier mark |
| `test_the_hold_names_are_pinned_and_are_the_conftest_twins` | carried | `tests/scenario/test_fake_claude.py::test_the_hold_names_are_pinned`, renamed: the comparison with `am`'s `tests/e2e/conftest.py` goes, the literal pins stay |
| `test_the_fakes_short_id_is_dags` | carried | `tests/scenario/test_fake_claude.py::test_the_fakes_short_id_is_the_first_eight_hex`, renamed: `am`'s `dag.short_id` is replaced by the eight-hex rule it applies |
| `test_a_result_path_that_names_no_card_is_refused_by_the_hold` | carried | `tests/scenario/test_fake_claude.py::test_a_result_path_that_names_no_card_is_refused_by_the_hold`, the same test with no `agent_manager` call and no tier mark |
| `test_without_a_hold_dir_nothing_is_held` | carried | `tests/scenario/test_fake_claude.py::test_without_a_hold_dir_nothing_is_held`, the same test with no `agent_manager` call and no tier mark |
| `test_a_hold_for_another_phase_passes_straight_through` | carried | `tests/scenario/test_fake_claude.py::test_a_hold_for_another_phase_passes_straight_through`, the same test with no `agent_manager` call and no tier mark |
| `test_an_unknown_hold_phase_is_refused_on_any_phase` | carried | `tests/scenario/test_fake_claude.py::test_an_unknown_hold_phase_is_refused_on_any_phase`, the same test with no `agent_manager` call and no tier mark |
| `test_a_released_hold_writes_its_pid_marker_and_returns` | carried | `tests/scenario/test_fake_claude.py::test_a_released_hold_writes_its_pid_marker_and_returns`, the same test with no `agent_manager` call and no tier mark |
| `test_a_hold_waits_until_its_release_appears` | carried | `tests/scenario/test_fake_claude.py::test_a_hold_waits_until_its_release_appears`, the same test with no `agent_manager` call and no tier mark |
| `test_a_named_hold_phase_holds_that_phase` | carried | `tests/scenario/test_fake_claude.py::test_a_named_hold_phase_holds_that_phase`, the same test with no `agent_manager` call and no tier mark |
| `test_an_unreleased_hold_times_out_naming_the_release_file` | carried | `tests/scenario/test_fake_claude.py::test_an_unreleased_hold_times_out_naming_the_release_file`, the same test with no `agent_manager` call and no tier mark |
| `test_the_fake_process_holds_before_it_implements` | carried | `tests/scenario/test_fake_claude.py::test_the_fake_process_holds_before_it_implements`, the same test with no `agent_manager` call and no tier mark |
| `test_the_implement_edits_marker_name_is_the_conftest_twin` | carried | `tests/scenario/test_fake_claude.py::test_the_implement_edits_marker_name_is_pinned`, renamed: the comparison with `am`'s `tests/e2e/conftest.py` goes, the literal pin stays |
| `test_the_marker_entry_for_the_briefs_branch_is_written_and_committed` | carried | `tests/scenario/test_fake_claude.py::test_the_marker_entry_for_the_briefs_branch_is_written_and_committed`, the same test with no `agent_manager` call and no tier mark |
| `test_a_marker_entry_for_another_branch_writes_nothing_extra` | carried | `tests/scenario/test_fake_claude.py::test_a_marker_entry_for_another_branch_writes_nothing_extra`, the same test with no `agent_manager` call and no tier mark |
| `test_a_marker_with_no_branch_section_in_the_brief_stops_the_fake` | carried | `tests/scenario/test_fake_claude.py::test_a_marker_with_no_branch_section_in_the_brief_stops_the_fake`, the same test with no `agent_manager` call and no tier mark |
| `test_a_marker_path_outside_the_worktree_is_refused_before_any_write` | carried | `tests/scenario/test_fake_claude.py::test_a_marker_path_outside_the_worktree_is_refused_before_any_write`, the same test with no `agent_manager` call and no tier mark |
| `test_a_marker_that_is_not_json_is_refused` | carried | `tests/scenario/test_fake_claude.py::test_a_marker_that_is_not_json_is_refused`, the same test with no `agent_manager` call and no tier mark |
| `test_a_marker_that_is_not_an_object_of_branches_is_refused` | carried | `tests/scenario/test_fake_claude.py::test_a_marker_that_is_not_an_object_of_branches_is_refused`, the same test with no `agent_manager` call and no tier mark |
| `test_a_marker_entry_that_is_not_path_to_content_strings_is_refused` | carried | `tests/scenario/test_fake_claude.py::test_a_marker_entry_that_is_not_path_to_content_strings_is_refused`, the same test with no `agent_manager` call and no tier mark |
| `test_both_sides_of_a_hunk_are_kept_ours_then_theirs` | carried | `tests/scenario/test_fake_claude.py::test_both_sides_of_a_hunk_are_kept_ours_then_theirs`, the same test with no `agent_manager` call and no tier mark |
| `test_a_diff3_base_section_is_dropped` | carried | `tests/scenario/test_fake_claude.py::test_a_diff3_base_section_is_dropped`, the same test with no `agent_manager` call and no tier mark |
| `test_every_hunk_in_a_file_is_rewritten` | carried | `tests/scenario/test_fake_claude.py::test_every_hunk_in_a_file_is_rewritten`, the same test with no `agent_manager` call and no tier mark |
| `test_an_underline_outside_a_hunk_is_kept` | carried | `tests/scenario/test_fake_claude.py::test_an_underline_outside_a_hunk_is_kept`, the same test with no `agent_manager` call and no tier mark |
| `test_crlf_lines_keep_their_endings` | carried | `tests/scenario/test_fake_claude.py::test_crlf_lines_keep_their_endings`, the same test with no `agent_manager` call and no tier mark |
| `test_a_file_with_no_hunk_is_unchanged` | carried | `tests/scenario/test_fake_claude.py::test_a_file_with_no_hunk_is_unchanged`, the same test with no `agent_manager` call and no tier mark |
| `test_an_unclosed_hunk_is_refused_rather_than_truncated` | carried | `tests/scenario/test_fake_claude.py::test_an_unclosed_hunk_is_refused_rather_than_truncated`, the same test with no `agent_manager` call and no tier mark |
| `test_the_resolver_env_var_name_is_pinned` | carried | `tests/scenario/test_fake_claude.py::test_the_resolver_env_var_name_is_pinned`, the same test with no `agent_manager` call and no tier mark |
| `test_the_resolver_keeps_both_sides_commits_and_the_real_gate_passes` | carried | `tests/scenario/test_fake_claude.py::test_the_resolver_keeps_both_sides_and_commits_a_finished_merge`, renamed: `am`'s `merge_completed_gate` is replaced by the facts it checks (no `MERGE_HEAD`, clean porcelain, no conflict markers) |
| `test_an_empty_resolver_env_value_means_resolve` | carried | `tests/scenario/test_fake_claude.py::test_an_empty_resolver_env_value_means_resolve`, the same test with no `agent_manager` call and no tier mark |
| `test_a_refusing_resolver_claims_resolved_but_git_still_says_no` | carried | `tests/scenario/test_fake_claude.py::test_a_refusing_resolver_claims_resolved_but_git_still_says_no`, the same test with no `agent_manager` call and no tier mark |
| `test_an_unknown_resolver_env_value_fails_the_fake_and_touches_nothing` | carried | `tests/scenario/test_fake_claude.py::test_an_unknown_resolver_env_value_fails_the_fake_and_touches_nothing`, the same test with no `agent_manager` call and no tier mark |
| `test_a_resolve_brief_missing_a_section_fails_the_fake` | carried | `tests/scenario/test_fake_claude.py::test_a_resolve_brief_missing_a_section_fails_the_fake`, the same test with no `agent_manager` call and no tier mark |
| `test_a_malformed_conflict_files_section_fails_the_fake` | carried | `tests/scenario/test_fake_claude.py::test_a_malformed_conflict_files_section_fails_the_fake`, the same test with no `agent_manager` call and no tier mark |
| `test_a_merge_tip_that_is_not_merge_head_fails_the_fake` | carried | `tests/scenario/test_fake_claude.py::test_a_merge_tip_that_is_not_merge_head_fails_the_fake`, the same test with no `agent_manager` call and no tier mark |
| `test_a_resolve_with_no_merge_in_progress_fails_the_fake` | carried | `tests/scenario/test_fake_claude.py::test_a_resolve_with_no_merge_in_progress_fails_the_fake`, the same test with no `agent_manager` call and no tier mark |
| `test_a_listed_conflict_file_that_is_not_there_fails_before_any_write` | carried | `tests/scenario/test_fake_claude.py::test_a_listed_conflict_file_that_is_not_there_fails_before_any_write`, the same test with no `agent_manager` call and no tier mark |
| `test_the_resolver_env_var_is_the_conftest_twin` | carried | `tests/scenario/test_fake_claude.py::test_the_resolver_env_var_is_pinned_with_its_mode`, renamed: its only assert was the comparison with `am`'s `tests/e2e/conftest.py`; it now pins `FAKE_CLAUDE_RESOLVER=refuse` to `resolver_mode()` |
| `test_the_critic_blocks_names_are_pinned` | carried | `tests/scenario/test_fake_claude.py::test_the_critic_blocks_names_are_pinned`, the same test with no `agent_manager` call and no tier mark |
| `test_without_a_critic_blocks_budget_every_critic_passes` | carried | `tests/scenario/test_fake_claude.py::test_without_a_critic_blocks_budget_every_critic_passes`, the same test with no `agent_manager` call and no tier mark |
| `test_a_budget_of_one_blocks_once_with_the_fixed_reason_then_passes` | carried | `tests/scenario/test_fake_claude.py::test_a_budget_of_one_blocks_once_with_the_fixed_reason_then_passes`, the same test with no `agent_manager` call and no tier mark |
| `test_a_budget_of_two_blocks_twice_then_passes` | carried | `tests/scenario/test_fake_claude.py::test_a_budget_of_two_blocks_twice_then_passes`, the same test with no `agent_manager` call and no tier mark |
| `test_a_budget_for_one_critic_leaves_the_other_passing_and_the_file_untouched` | carried | `tests/scenario/test_fake_claude.py::test_a_budget_for_one_critic_leaves_the_other_passing_and_the_file_untouched`, the same test with no `agent_manager` call and no tier mark |
| `test_a_malformed_critic_blocks_budget_stops_the_fake` | carried | `tests/scenario/test_fake_claude.py::test_a_malformed_critic_blocks_budget_stops_the_fake`, the same test with no `agent_manager` call and no tier mark |
| `test_a_critic_blocks_env_naming_a_missing_file_stops_the_fake` | carried | `tests/scenario/test_fake_claude.py::test_a_critic_blocks_env_naming_a_missing_file_stops_the_fake`, the same test with no `agent_manager` call and no tier mark |
| `test_a_bad_critic_blocks_budget_makes_the_fake_process_exit_1` | carried | `tests/scenario/test_fake_claude.py::test_a_bad_critic_blocks_budget_makes_the_fake_process_exit_1`, the same test with no `agent_manager` call and no tier mark |
| `test_a_blocking_critic_process_writes_the_blocked_result` | carried | `tests/scenario/test_fake_claude.py::test_a_blocking_critic_process_writes_the_blocked_result`, the same test with no `agent_manager` call and no tier mark |
| `test_the_pkill_marker_name_is_the_conftest_twin` | carried | `tests/scenario/test_fake_claude.py::test_the_pkill_marker_name_is_pinned`, renamed: the comparison with `am`'s `tests/e2e/conftest.py` goes, the literal pin stays |
| `test_a_pkill_marker_is_a_json_list_of_patterns_the_empty_one_included` | carried | `tests/scenario/test_fake_claude.py::test_a_pkill_marker_is_a_json_list_of_patterns_the_empty_one_included`, the same test with no `agent_manager` call and no tier mark |
| `test_a_malformed_pkill_marker_is_refused_naming_its_path` | carried | `tests/scenario/test_fake_claude.py::test_a_malformed_pkill_marker_is_refused_naming_its_path`, the same test with no `agent_manager` call and no tier mark |
| `test_the_pkill_runner_runs_each_pattern_in_order_and_records_its_exit` | carried | `tests/scenario/test_fake_claude.py::test_the_pkill_runner_runs_each_pattern_in_order_and_records_its_exit`, the same test with no `agent_manager` call and no tier mark |
| `test_sigterm_is_ignored_while_the_pkills_run_and_restored_after` | carried | `tests/scenario/test_fake_claude.py::test_sigterm_is_ignored_while_the_pkills_run_and_restored_after`, the same test with no `agent_manager` call and no tier mark |
| `test_sigterm_is_restored_even_when_a_pkill_raises` | carried | `tests/scenario/test_fake_claude.py::test_sigterm_is_restored_even_when_a_pkill_raises`, the same test with no `agent_manager` call and no tier mark |
| `test_an_empty_pattern_outside_bwrap_is_refused_before_any_pkill_runs` | carried | `tests/scenario/test_fake_claude.py::test_an_empty_pattern_outside_bwrap_is_refused_before_any_pkill_runs`, the same test with no `agent_manager` call and no tier mark |
| `test_bwrap_is_judged_by_proc_1s_first_argument_basename` | carried | `tests/scenario/test_fake_claude.py::test_bwrap_is_judged_by_proc_1s_first_argument_basename`, the same test with no `agent_manager` call and no tier mark |
| `test_an_unreadable_proc_1_reads_as_no_argv` | carried | `tests/scenario/test_fake_claude.py::test_an_unreadable_proc_1_reads_as_no_argv`, the same test with no `agent_manager` call and no tier mark |
| `test_init_argv_splits_a_cmdline_file_on_nul` | carried | `tests/scenario/test_fake_claude.py::test_init_argv_splits_a_cmdline_file_on_nul`, the same test with no `agent_manager` call and no tier mark |
| `test_an_empty_marker_list_runs_nothing_and_reads_no_proc` | carried | `tests/scenario/test_fake_claude.py::test_an_empty_marker_list_runs_nothing_and_reads_no_proc`, the same test with no `agent_manager` call and no tier mark |
| `test_without_a_pkill_marker_there_are_no_patterns` | carried | `tests/scenario/test_fake_claude.py::test_without_a_pkill_marker_there_are_no_patterns`, the same test with no `agent_manager` call and no tier mark |
| `test_a_cwd_outside_any_repo_has_no_pkill_patterns` | carried | `tests/scenario/test_fake_claude.py::test_a_cwd_outside_any_repo_has_no_pkill_patterns`, the same test with no `agent_manager` call and no tier mark |
| `test_a_pkill_marker_in_the_git_common_dir_is_found_from_the_repo` | carried | `tests/scenario/test_fake_claude.py::test_a_pkill_marker_in_the_git_common_dir_is_found_from_the_repo`, the same test with no `agent_manager` call and no tier mark |
| `test_without_a_pkill_marker_an_implement_logs_no_pkill_key` | carried | `tests/scenario/test_fake_claude.py::test_without_a_pkill_marker_an_implement_logs_no_pkill_key`, the same test with no `agent_manager` call and no tier mark |
| `test_an_empty_pattern_outside_bwrap_stops_main_before_any_pkill_or_write` | carried | `tests/scenario/test_fake_claude.py::test_an_empty_pattern_outside_bwrap_stops_main_before_any_pkill_or_write`, the same test with no `agent_manager` call and no tier mark |
| `test_a_malformed_pkill_marker_stops_main_before_anything_is_written` | carried | `tests/scenario/test_fake_claude.py::test_a_malformed_pkill_marker_stops_main_before_anything_is_written`, the same test with no `agent_manager` call and no tier mark |
| `test_the_fake_process_runs_the_pkill_marker_and_logs_each_result` | carried | `tests/scenario/test_fake_claude.py::test_the_fake_process_runs_the_pkill_marker_and_logs_each_result`, the same test with no `agent_manager` call and no tier mark |

## tests/e2e/test_real_harness.py

| `am` test | Proof | Why |
|---|---|---|
| `test_the_real_claude_drives_the_toy_card_to_done_on_one_tagged_branch` | left | the paid harness, left by the design (section 8) |
| `test_the_run_went_through_the_pygents_walk` | left | the paid harness, left by the design (section 8) |

## tests/e2e/test_real_harness_integrate.py

| `am` test | Proof | Why |
|---|---|---|
| `test_the_real_claude_resolves_a_real_merge_conflict_at_integrate` | left | the paid harness, left by the design (section 8) |

## tests/e2e/test_real_harness_milestone.py

| `am` test | Proof | Why |
|---|---|---|
| `test_the_real_claude_drives_a_two_story_milestone_to_done` | left | the paid harness, left by the design (section 8) |

## tests/e2e/test_real_harness_parallel.py

| `am` test | Proof | Why |
|---|---|---|
| `test_the_real_claude_drives_two_independent_stories_in_parallel` | left | the paid harness, left by the design (section 8) |

## tests/harness/test_launcher.py

| `am` test | Proof | Why |
|---|---|---|
| `test_a_successful_command_reports_exit_zero_and_captures_stdout` | `launcher:direct_exit_zero_captures_stdout` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_stderr_is_merged_into_the_same_log` | `launcher:direct_stderr_is_merged_into_the_log` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_a_non_zero_exit_is_a_value_not_an_exception` | `launcher:direct_non_zero_exit_is_a_value` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_a_timeout_kills_the_child_and_returns_a_value` | `launcher:direct_timeout_keeps_the_partial_log` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_a_timeout_kills_the_processes_the_child_started` | `launcher:direct_timeout_kills_the_tree` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_the_timeout_kill_never_signals_the_managers_own_process_group` | `launcher:kill_tree_spares_the_own_group` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_the_child_runs_in_the_cwd_it_was_given` | `launcher:direct_runs_in_its_cwd` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_duration_is_positive_and_finite` | `launcher:direct_exit_zero_captures_stdout` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_a_missing_or_non_directory_cwd_is_refused` | `launcher:direct_missing_cwd_is_refused`, `launcher:direct_file_cwd_is_refused` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_a_useless_timeout_is_refused` | `launcher:direct_zero_timeout_is_refused`, `launcher:direct_negative_timeout_is_refused`, `launcher:direct_nan_timeout_is_refused` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_an_empty_argv_is_refused` | `launcher:direct_empty_argv_is_refused` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_a_missing_executable_propagates_rather_than_looking_like_an_exit` | `launcher:direct_missing_executable_raises` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_a_child_that_reads_stdin_gets_eof_instead_of_hanging` | `launcher:direct_stdin_is_at_eof` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_an_existing_log_from_a_previous_attempt_is_truncated` | `launcher:direct_old_log_is_truncated` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_get_launcher_direct_returns_the_direct_launcher` | `launcher:get_launcher_direct` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_the_unimplemented_modes_are_named_and_refuse` | `launcher:get_launcher_container_is_refused` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_an_unknown_launcher_name_raises_the_same_error_type` | `launcher:get_launcher_unknown_is_refused` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_every_launcher_literal_member_is_accounted_for` | not recorded | `launcher: test_every_launcher_literal_member_is_accounted_for`: It compares two of `am`'s own definitions, a type's members and a map. The map is recorded by `launchers_map`. |
| `test_on_spawn_is_called_once_with_the_live_process` | `launcher:direct_on_spawn_sees_the_live_process` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_passing_no_on_spawn_behaves_as_before` | `launcher:direct_no_on_spawn_is_plain` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_an_on_spawn_that_raises_kills_the_child_and_propagates` | `launcher:direct_raising_on_spawn_kills_the_child` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_kill_tree_is_public_and_the_old_name_is_an_alias` | not recorded | `launcher: test_kill_tree_is_public_and_the_old_name_is_an_alias`: It asserts the private alias `_kill_tree`. The public `kill_tree` is recorded by `kill_tree_spares_the_own_group`. |
| `test_only_the_grandchild_kill_launcher_test_is_soak` | not recorded | `launcher: test_only_the_grandchild_kill_launcher_test_is_soak`: It checks `am`'s own test marks, not launcher behaviour. |
| `test_wrap_argv_bwrap_is_the_design_form_then_the_argv` | `launcher:wrap_bwrap` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_wrap_argv_unshare_is_the_design_form_then_the_argv` | `launcher:wrap_unshare` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_wrap_argv_direct_is_an_equal_new_list` | `launcher:wrap_direct` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_wrap_argv_does_not_mutate_its_input` | `launcher:wrap_bwrap`, `launcher:wrap_unshare`, `launcher:wrap_direct` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_wrap_argv_passes_awkward_elements_through_one_for_one` | `launcher:wrap_awkward_*` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_wrap_argv_neither_uses_nor_validates_cwd` | `launcher:wrap_bwrap`, `launcher:wrap_unshare`, `launcher:wrap_direct` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_wrap_argv_refuses_an_empty_argv_for_every_mode` | `launcher:wrap_empty_argv_*` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_wrap_argv_refuses_container_as_the_seam_it_is` | `launcher:wrap_container_is_refused` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_wrap_argv_refuses_an_unknown_mode_naming_all_four` | `launcher:wrap_unknown_is_refused` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_the_isolating_launchers_hand_run_direct_the_wrapped_argv` | not recorded | `launcher: test_the_isolating_launchers_hand_run_direct_the_wrapped_argv`: It needs `run_direct` monkeypatched. The wrapped `Outcome.argv` is recorded by the real `bwrap_exit_zero_captures_stdout` and `unshare_exit_zero_captures_stdout`. |
| `test_the_outcome_argv_is_the_wrapped_argv` | `launcher:bwrap_exit_zero_captures_stdout`, `launcher:unshare_exit_zero_captures_stdout` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_the_isolating_launchers_receive_the_bridge_spawn_hook` | not recorded | `launcher: test_the_isolating_launchers_receive_the_bridge_spawn_hook`: It needs `run_direct` monkeypatched to see what it is handed. |
| `test_get_launcher_returns_each_implemented_mode` | `launcher:get_launcher_direct`, `launcher:get_launcher_bwrap`, `launcher:get_launcher_unshare` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_the_launchers_map_is_exactly_the_four_modes` | `launcher:launchers_map` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_an_empty_argv_never_reaches_run_direct` | `launcher:bwrap_empty_argv_is_refused`, `launcher:unshare_empty_argv_is_refused` | the refusal is recorded; the rest is `launcher: test_an_empty_argv_never_reaches_run_direct`: Its "never reaches" half needs a monkeypatch. The refusal is recorded by `bwrap_empty_argv_is_refused` and `unshare_empty_argv_is_refused`. |
| `test_a_probe_that_exits_zero_means_available` | `launcher:probe_available_*` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_a_probe_that_exits_non_zero_names_the_argv_and_the_code` | `launcher:probe_non_zero_names_argv_and_code` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_a_probe_that_cannot_start_is_a_reason_not_an_exception` | `launcher:probe_missing_binary_is_a_reason`, `launcher:probe_permission_denied_is_a_reason` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_a_probe_that_times_out_is_a_reason` | `launcher:probe_timeout_is_a_reason` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_any_other_runner_error_propagates_and_is_not_cached` | `launcher:probe_other_error_propagates_uncached` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_a_probe_result_is_cached_per_process_including_a_failure` | `launcher:probe_caches_a_failure` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_only_the_isolating_modes_can_be_probed` | `launcher:probe_refuses_*` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_probe_without_a_runner_uses_the_default_runner` | not recorded | `launcher: test_probe_without_a_runner_uses_the_default_runner`: It needs a monkeypatch, and the default runner's answer depends on the host. |
| `test_the_default_runner_returns_the_exit_code` | `launcher:default_runner_returns_the_exit_code` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_the_default_runner_lets_a_missing_binary_raise` | `launcher:default_runner_missing_binary_raises` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_auto_takes_bwrap_without_probing_unshare` | `launcher:auto_takes_bwrap` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_auto_falls_back_to_unshare_without_a_warning` | `launcher:auto_falls_back_to_unshare` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_auto_lands_on_direct_with_the_design_warning` | `launcher:auto_lands_on_direct_with_a_warning` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_none_is_direct_and_probes_nothing` | `launcher:none_probes_nothing` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_an_explicit_mode_that_cannot_start_raises_and_never_falls_back` | `launcher:explicit_bwrap_unavailable_raises`, `launcher:explicit_unshare_unavailable_raises` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_an_explicit_mode_that_starts_is_used_and_probes_only_itself` | `launcher:explicit_bwrap_available` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_an_unknown_isolation_request_is_refused` | `launcher:unknown_request_*` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_resolving_twice_probes_each_mode_once_in_total` | `launcher:resolve_twice_probes_once` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_a_probe_killed_by_a_signal_is_unavailable` | `launcher:probe_killed_by_a_signal` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_a_runner_that_mutates_its_argv_does_not_change_the_reason` | `launcher:probe_runner_mutating_argv` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_the_default_runner_runs_in_root_with_stdin_at_eof` | `launcher:default_runner_root_and_stdin_eof` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_the_default_runner_gives_up_on_a_hung_probe` | `launcher:default_runner_gives_up_on_a_hung_probe` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |
| `test_the_default_runner_puts_the_probe_in_a_session_of_its_own` | `launcher:default_runner_own_session` | each case's `returned`, `raised` and `observed` hold what the test asserts of the same call |

## tests/steps/test_docs_commit.py

| `am` test | Proof | Why |
|---|---|---|
| `test_plan_hash_is_the_first_eight_hex_of_the_sha256` | `steps:docs_commit.plan_hash_is_the_first_eight_hex_of_the_sha256` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_plan_hash_has_the_shape_the_reducer_accepts` | `steps:docs_commit.plan_hash_has_the_shape_the_reducer_accepts` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_plan_hash_changes_when_one_byte_of_the_plan_changes` | `steps:docs_commit.plan_hash_changes_when_one_byte_of_the_plan_changes` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_trailer_rule` | `steps:docs_commit.trailer_rule_*` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_the_step_makes_one_commit_whose_subject_and_trailer_are_exact` | `steps:docs_commit.the_step_makes_one_commit_whose_subject_and_trailer_are_exact` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_the_returned_hash_is_the_hash_of_the_plan_file_on_disk` | `steps:docs_commit.the_returned_hash_is_the_hash_of_the_plan_file_on_disk` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_only_the_two_declared_documents_are_committed` | `steps:docs_commit.only_the_two_declared_documents_are_committed` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_an_unrelated_already_staged_file_is_not_swept_into_the_docs_commit` | `steps:docs_commit.an_unrelated_already_staged_file_is_not_swept_into_the_docs_commit` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_the_step_runs_no_forbidden_git_verb` | `steps:docs_commit.the_step_runs_no_forbidden_git_verb_*` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_second_call_commits_nothing_and_returns_the_same_hash` | `steps:docs_commit.a_second_call_commits_nothing_and_returns_the_same_hash` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_plan_edited_between_runs_gets_its_own_commit_with_the_new_hash` | `steps:docs_commit.a_plan_edited_between_runs_gets_its_own_commit_with_the_new_hash` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_documents_committed_without_a_trailer_raise_instead_of_lying` | `steps:docs_commit.documents_committed_without_a_trailer_raise_instead_of_lying` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_bad_argument_raises_value_error_before_any_git_runs` | `steps:docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_*` | recorded in part, `steps, in part: test_a_bad_argument_raises_value_error_before_any_git_runs`: Of `tests/steps/test_docs_commit.py`, the row `overrides6` passes `plan_path="/var/absolute-plan.md"` instead of the pin's `/tmp/absolute-plan.md`, since a masked recording never holds a `/tmp/` path; the guard and its needle (`needs a worktree-relative plan_path`) are the same. The case `docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides6` carries it, the other fourteen rows `..._overrides0` to `..._overrides14` carry the rest unchanged. |
| `test_a_document_path_resolving_outside_the_worktree_is_refused` | `steps:docs_commit.a_document_path_resolving_outside_the_worktree_is_refused` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_worktree_reached_through_a_symlink_still_works` | `steps:docs_commit.a_worktree_reached_through_a_symlink_still_works` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_unstamped_drafts_gain_the_current_hash_and_the_stamped_one_is_untouched` | `steps:docs_commit.unstamped_drafts_gain_the_current_hash_and_the_stamped_one_is_untouched` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_branch_with_nothing_unstamped_is_left_exactly_as_it_was` | `steps:docs_commit.a_branch_with_nothing_unstamped_is_left_exactly_as_it_was` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_commits_below_the_first_unstamped_keep_their_shas` | `steps:docs_commit.commits_below_the_first_unstamped_keep_their_shas` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_drafts_that_already_hold_the_documents_are_stamped_instead_of_raising` | `steps:docs_commit.drafts_that_already_hold_the_documents_are_stamped_instead_of_raising` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_the_backfill_leaves_index_and_worktree_as_they_were` | `steps:docs_commit.the_backfill_leaves_index_and_worktree_as_they_were` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_second_call_after_a_backfill_is_a_no_op` | `steps:docs_commit.a_second_call_after_a_backfill_is_a_no_op` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_the_backfill_moves_the_ref_once_and_records_it_in_the_reflog` | `steps:docs_commit.the_backfill_moves_the_ref_once_and_records_it_in_the_reflog` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_malformed_plan_hash_does_not_count_as_stamped` | `steps:docs_commit.a_malformed_plan_hash_does_not_count_as_stamped` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_branch_moved_meanwhile_makes_the_update_ref_refuse` | `steps:docs_commit.a_branch_moved_meanwhile_makes_the_update_ref_refuse` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_merge_commit_in_range_leaves_the_branch_untouched` | `steps:docs_commit.a_merge_commit_in_range_leaves_the_branch_untouched` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_root_commit_in_range_leaves_the_branch_untouched` | `steps:docs_commit.a_root_commit_in_range_leaves_the_branch_untouched` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_an_unresolvable_base_leaves_the_branch_untouched` | `steps:docs_commit.an_unresolvable_base_leaves_the_branch_untouched` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_detached_head_leaves_the_branch_untouched` | `steps:docs_commit.a_detached_head_leaves_the_branch_untouched` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_commits_reachable_from_origin_base_are_never_rewritten` | `steps:docs_commit.commits_reachable_from_origin_base_are_never_rewritten` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_signed_commit_is_rewritten_unsigned` | `steps:docs_commit.a_signed_commit_is_rewritten_unsigned` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_ignored_documents_are_hashed_but_not_committed` | `steps:docs_commit.ignored_documents_are_hashed_but_not_committed_*` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_ignored_documents_run_no_add_and_no_commit` | `steps:docs_commit.ignored_documents_run_no_add_and_no_commit` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_ignored_documents_still_get_their_drafts_backfilled` | `steps:docs_commit.ignored_documents_still_get_their_drafts_backfilled` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_ignored_documents_with_no_tagged_commit_do_not_raise` | `steps:docs_commit.ignored_documents_with_no_tagged_commit_do_not_raise` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_ignored_documents_track_a_plan_edited_between_runs` | `steps:docs_commit.ignored_documents_track_a_plan_edited_between_runs` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_only_one_ignored_document_raises_before_any_add` | `steps:docs_commit.only_one_ignored_document_raises_before_any_add_*` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_task_worktree_commits_the_documents_only_when_git_tracks_them` | `steps:docs_commit.a_task_worktree_commits_the_documents_only_when_git_tracks_them_*` | each case's `returned` entries and `observed` hold what the test asserts |

## tests/steps/test_integrate.py

| `am` test | Proof | Why |
|---|---|---|
| `test_bad_arguments_raise_before_any_git_invocation` | `steps:integrate.bad_arguments_raise_before_any_git_invocation_*` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_fresh_branch_is_cut_from_the_local_base_when_there_is_no_origin` | `steps:integrate.a_fresh_branch_is_cut_from_the_local_base_when_there_is_no_origin` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_fresh_branch_is_cut_from_origin_base_when_origin_resolves` | `steps:integrate.a_fresh_branch_is_cut_from_origin_base_when_origin_resolves` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_clean_merge_reports_what_was_merged` | `steps:integrate.a_clean_merge_reports_what_was_merged` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_an_existing_branch_and_worktree_are_reused` | `steps:integrate.an_existing_branch_and_worktree_are_reused` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_removed_worktree_is_re_added_on_the_existing_branch_without_b` | `steps:integrate.a_removed_worktree_is_re_added_on_the_existing_branch_without_b` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_tip_given_as_a_commit_sha_is_merged_and_reported_as_given` | `steps:integrate.a_tip_given_as_a_commit_sha_is_merged_and_reported_as_given` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_an_already_merged_tip_is_a_stable_no_op` | `steps:integrate.an_already_merged_tip_is_a_stable_no_op` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_an_already_merged_tip_never_reaches_git_merge` | `steps:integrate.an_already_merged_tip_never_reaches_git_merge` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_git_saying_already_up_to_date_is_also_the_no_op` | `steps:integrate.git_saying_already_up_to_date_is_also_the_no_op` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_conflict_is_reported_and_left_in_progress` | `steps:integrate.a_conflict_is_reported_and_left_in_progress` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_conflict_across_several_files_lists_them_all` | `steps:integrate.a_conflict_across_several_files_lists_them_all` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_bad_tip_ref_raises_rather_than_reporting_a_conflict` | `steps:integrate.a_bad_tip_ref_raises_rather_than_reporting_a_conflict` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_local_edits_the_merge_would_overwrite_raise_and_survive` | `steps:integrate.local_edits_the_merge_would_overwrite_raise_and_survive` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_merge_left_in_progress_refuses_the_next_call` | `steps:integrate.a_merge_left_in_progress_refuses_the_next_call` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_differently_spelled_worktree_path_is_still_refused_mid_merge` | `steps:integrate.a_differently_spelled_worktree_path_is_still_refused_mid_merge` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_merge_head_probe_that_fails_otherwise_is_re_raised` | `steps:integrate.a_merge_head_probe_that_fails_otherwise_is_re_raised` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_worktree_not_yet_registered_skips_the_probe` | `steps:integrate.a_worktree_not_yet_registered_skips_the_probe` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_conflict_a_human_resolved_and_committed_is_merged_on_relaunch` | `steps:integrate.a_conflict_a_human_resolved_and_committed_is_merged_on_relaunch` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_no_forbidden_git_operation_runs_on_any_path` | `steps:integrate.no_forbidden_git_operation_runs_on_any_path` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_measure_merge_reports_a_merge_left_in_progress` | `steps:integrate.measure_merge_reports_a_merge_left_in_progress` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_measure_merge_reports_a_finished_merge` | `steps:integrate.measure_merge_reports_a_finished_merge` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_touched_file_is_marked_only_with_both_marker_lines` | `steps:integrate.a_touched_file_is_marked_only_with_both_marker_lines_*` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_markers_in_a_file_the_merge_did_not_touch_are_ignored` | `steps:integrate.markers_in_a_file_the_merge_did_not_touch_are_ignored` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_touched_file_with_an_unusual_name_is_read_by_its_real_name` | `steps:integrate.a_touched_file_with_an_unusual_name_is_read_by_its_real_name_*` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_touched_binary_file_is_scanned_as_bytes` | `steps:integrate.a_touched_binary_file_is_scanned_as_bytes` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_touched_file_that_was_deleted_is_skipped` | `steps:integrate.a_touched_file_that_was_deleted_is_skipped` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_head_with_no_parent_has_nothing_touched` | `steps:integrate.a_head_with_no_parent_has_nothing_touched` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_the_gate_passes_a_finished_merge` | `steps:integrate.the_gate_passes_a_finished_merge` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_the_gate_fails_a_merge_still_in_progress` | `steps:integrate.the_gate_fails_a_merge_still_in_progress` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_the_gate_fails_a_finished_merge_with_a_dirty_tree` | `steps:integrate.the_gate_fails_a_finished_merge_with_a_dirty_tree_*` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_the_gate_fails_a_committed_resolution_that_kept_the_markers` | `steps:integrate.the_gate_fails_a_committed_resolution_that_kept_the_markers` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_the_gate_passes_a_touched_file_with_only_an_underline` | `steps:integrate.the_gate_passes_a_touched_file_with_only_an_underline` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_resolver_claiming_resolved_does_not_pass_an_unfinished_merge` | `steps:integrate.a_resolver_claiming_resolved_does_not_pass_an_unfinished_merge` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_the_gate_ignores_markers_in_a_file_the_merge_did_not_touch` | `steps:integrate.the_gate_ignores_markers_in_a_file_the_merge_did_not_touch` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_the_gate_names_every_failure_in_order` | `steps:integrate.the_gate_names_every_failure_in_order` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_merge_head_probe_failing_otherwise_propagates_from_the_gate` | `steps:integrate.a_merge_head_probe_failing_otherwise_propagates_from_the_gate` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_any_other_git_failure_propagates_from_the_gate` | `steps:integrate.any_other_git_failure_propagates_from_the_gate_*` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_the_gate_raises_for_a_worktree_that_is_not_a_repository` | `steps:integrate.the_gate_raises_for_a_worktree_that_is_not_a_repository` | each case's `returned` entries and `observed` hold what the test asserts |

## tests/steps/test_plan_check.py

| `am` test | Proof | Why |
|---|---|---|
| `test_the_marker_is_the_exact_literal_validate_writes` | not recorded | `steps: test_the_marker_is_the_exact_literal_validate_writes`: `tests/steps/test_plan_check.py` only compares the constant `VALIDATED_MARKER` with a literal and calls nothing, so it has no behaviour for the seam to record. |
| `test_a_plan_matches_when_the_short_id_is_its_final_segment` | `steps:plan_check.a_plan_matches_when_the_short_id_is_its_final_segment` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_one_cards_plan_never_answers_for_another` | `steps:plan_check.one_cards_plan_never_answers_for_another` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_only_md_files_match` | `steps:plan_check.only_md_files_match` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_missing_or_non_string_filename_matches_nothing` | `steps:plan_check.a_missing_or_non_string_filename_matches_nothing` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_the_newest_matching_plan_wins` | `steps:plan_check.the_newest_matching_plan_wins` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_pick_plan_is_none_when_nothing_matches` | `steps:plan_check.pick_plan_is_none_when_nothing_matches` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_an_already_short_lowercase_id_passes_straight_through` | not recorded | `steps: test_an_already_short_lowercase_id_passes_straight_through`: `tests/steps/test_plan_check.py` calls the private `plan_check._card_short_id`, which the driver does not reach; only public functions are called. |
| `test_a_full_uuid_resolves_through_dag_short_id` | `steps:plan_check.a_full_uuid_resolves_through_dag_short_id` | recorded in part, `steps, in part: test_a_full_uuid_resolves_through_dag_short_id`: `tests/steps/test_plan_check.py` asserts the private `_card_short_id` of the full uuid, its no-dash form and its uppercase form; the case `plan_check.a_full_uuid_resolves_through_dag_short_id` passes each form to the public `find_validated_plan` instead, with a plan for `a32af745` on disk, and checks that each finds it (the uuid is built at call time with `$join`, so no literal uuid is recorded). |
| `test_a_card_mapping_or_object_resolves_via_its_id_field` | not recorded | `steps: test_a_card_mapping_or_object_resolves_via_its_id_field`: `tests/steps/test_plan_check.py` calls the private `plan_check._card_short_id`, which the driver does not reach; only public functions are called. |
| `test_an_uppercase_or_malformed_card_id_raises_rather_than_matching_nothing` | `steps:plan_check.an_uppercase_or_malformed_card_id_raises_rather_than_matching_nothing` | recorded in part, `steps, in part: test_an_uppercase_or_malformed_card_id_raises_rather_than_matching_nothing`: `tests/steps/test_plan_check.py` passes each bad id to the private `_card_short_id`; the case `plan_check.an_uppercase_or_malformed_card_id_raises_rather_than_matching_nothing` passes each one (and the mapping with no id) to the public `find_validated_plan` instead and expects `ValueError` from each. |
| `test_the_plans_dir_defaults_under_the_repo_and_an_explicit_one_wins` | not recorded | `steps: test_the_plans_dir_defaults_under_the_repo_and_an_explicit_one_wins`: `tests/steps/test_plan_check.py` calls the private `plan_check._plans_dir`, which the driver does not reach; only public functions are called. |
| `test_neither_plans_dir_nor_repo_dir_is_a_caller_bug_not_a_first_run` | `steps:plan_check.neither_plans_dir_nor_repo_dir_is_a_caller_bug_not_a_first_run` | recorded in part, `steps, in part: test_neither_plans_dir_nor_repo_dir_is_a_caller_bug_not_a_first_run`: `tests/steps/test_plan_check.py` calls the private `_plans_dir(None, None)`; the case `plan_check.neither_plans_dir_nor_repo_dir_is_a_caller_bug_not_a_first_run` calls the public `find_validated_plan("a32af745")` with neither folder instead and checks the `ValueError` names `plans_dir`. |
| `test_a_missing_plans_directory_is_a_normal_answer_not_a_failure` | `steps:plan_check.a_missing_plans_directory_is_a_normal_answer_not_a_failure` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_listable_directory_with_no_matching_plan_finds_nothing` | `steps:plan_check.a_listable_directory_with_no_matching_plan_finds_nothing` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_validated_only_when_the_marker_is_literally_present` | `steps:plan_check.validated_only_when_the_marker_is_literally_present` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_plan_that_merely_discusses_the_marker_still_counts` | `steps:plan_check.a_plan_that_merely_discusses_the_marker_still_counts` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_near_miss_marker_is_not_validated` | `steps:plan_check.a_near_miss_marker_is_not_validated` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_the_newest_plan_on_disk_decides` | `steps:plan_check.the_newest_plan_on_disk_decides` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_the_card_may_arrive_as_a_uuid_or_a_mapping` | `steps:plan_check.the_card_may_arrive_as_a_uuid_or_a_mapping` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_the_repo_dir_default_finds_the_plans_under_dot_claude` | `steps:plan_check.the_repo_dir_default_finds_the_plans_under_dot_claude` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_an_unreadable_plan_is_found_but_not_validated_and_says_why` | `steps:plan_check.an_unreadable_plan_is_found_but_not_validated_and_says_why` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_plan_that_is_not_valid_utf8_is_unreadable_not_a_crash` | `steps:plan_check.a_plan_that_is_not_valid_utf8_is_unreadable_not_a_crash` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_directory_named_like_a_plan_is_unreadable_not_a_crash` | `steps:plan_check.a_directory_named_like_a_plan_is_unreadable_not_a_crash` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_plans_dir_that_is_a_file_reports_no_plan` | `steps:plan_check.a_plans_dir_that_is_a_file_reports_no_plan` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_successful_read_carries_no_error_key` | `steps:plan_check.a_successful_read_carries_no_error_key` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_the_gate_wants_both_found_and_validated` | `steps:plan_check.the_gate_wants_both_found_and_validated` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_the_gate_is_closed_for_an_unreadable_plan` | `steps:plan_check.the_gate_is_closed_for_an_unreadable_plan` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_the_gate_is_closed_for_anything_that_is_not_a_result_dict` | `steps:plan_check.the_gate_is_closed_for_anything_that_is_not_a_result_dict` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_marking_an_unmarked_plan_appends_the_marker_as_its_own_last_line` | `steps:plan_check.marking_an_unmarked_plan_appends_the_marker_as_its_own_last_line` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_marking_a_plan_twice_leaves_the_bytes_identical` | `steps:plan_check.marking_a_plan_twice_leaves_the_bytes_identical` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_plan_with_no_trailing_newline_gains_one_before_the_marker` | `steps:plan_check.a_plan_with_no_trailing_newline_gains_one_before_the_marker` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_marked_plan_reads_back_as_validated_through_find_validated_plan` | `steps:plan_check.a_marked_plan_reads_back_as_validated_through_find_validated_plan` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_relative_plan_path_is_rooted_at_the_worktree` | `steps:plan_check.a_relative_plan_path_is_rooted_at_the_worktree` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_relative_plan_path_without_a_worktree_is_a_caller_bug` | `steps:plan_check.a_relative_plan_path_without_a_worktree_is_a_caller_bug_*` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_missing_plan_file_is_not_swallowed` | `steps:plan_check.a_missing_plan_file_is_not_swallowed` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_plan_whose_prose_mentions_the_marker_is_left_untouched` | `steps:plan_check.a_plan_whose_prose_mentions_the_marker_is_left_untouched` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_an_empty_plan_becomes_exactly_the_marker_line` | `steps:plan_check.an_empty_plan_becomes_exactly_the_marker_line` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_plan_that_is_not_utf8_fails_loudly_and_is_left_untouched` | `steps:plan_check.a_plan_that_is_not_utf8_fails_loudly_and_is_left_untouched` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_an_absolute_plan_path_ignores_the_worktree` | `steps:plan_check.an_absolute_plan_path_ignores_the_worktree` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_an_empty_plan_path_is_a_caller_bug` | `steps:plan_check.an_empty_plan_path_is_a_caller_bug_*` | each case's `returned` entries and `observed` hold what the test asserts |

## tests/steps/test_rollup.py

| `am` test | Proof | Why |
|---|---|---|
| `test_set_status_really_changes_the_card_on_the_board` | `steps:rollup.set_status_really_changes_the_card_on_the_board` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_second_identical_call_is_a_harmless_no_op` | `steps:rollup.a_second_identical_call_is_a_harmless_no_op` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_later_call_with_a_different_status_overwrites` | `steps:rollup.a_later_call_with_a_different_status_overwrites` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_nonexistent_card_raises_board_error` | `steps:rollup.a_nonexistent_card_raises_board_error` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_an_empty_card_id_raises_board_error` | `steps:rollup.an_empty_card_id_raises_board_error` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_the_first_subtask_going_in_progress_starts_story_and_milestone` | `steps:rollup.the_first_subtask_going_in_progress_starts_story_and_milestone` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_the_last_subtask_going_done_marks_story_and_milestone_done` | `steps:rollup.the_last_subtask_going_done_marks_story_and_milestone_done` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_stale_grandparent_is_repaired_past_a_correct_parent` | `steps:rollup.a_stale_grandparent_is_repaired_past_a_correct_parent` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_card_with_no_parent_rolls_nothing_up` | `steps:rollup.a_card_with_no_parent_rolls_nothing_up` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_blocked_sibling_counts_as_todo_when_rolling_up` | `steps:rollup.a_blocked_sibling_counts_as_todo_when_rolling_up` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_parent_reported_blocked_is_not_rewritten_to_todo` | `steps:rollup.a_parent_reported_blocked_is_not_rewritten_to_todo` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_the_walk_is_capped_at_sixteen_ancestors` | `steps:rollup.the_walk_is_capped_at_sixteen_ancestors` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_the_whole_rollup_walk_runs_under_the_board_lock` | `steps:rollup.the_whole_rollup_walk_runs_under_the_board_lock` | recorded in part, `steps, in part: test_the_whole_rollup_walk_runs_under_the_board_lock`: In `tests/steps/test_rollup.py` the spies on `board.show` and `board.tree` that record whether `board.WRITE_LOCK` is held are monkeypatches and are left out; `rollup.the_whole_rollup_walk_runs_under_the_board_lock` records the result's card and that the public `board.write_lock` of the board folder is free afterwards. |
| `test_the_card_write_and_whole_walk_are_one_critical_section` | `steps:rollup.the_card_write_and_whole_walk_are_one_critical_section` | recorded in part, `steps, in part: test_the_card_write_and_whole_walk_are_one_critical_section`: In `tests/steps/test_rollup.py` the counting `board.WRITE_LOCK` is a monkeypatch and its acquisition count is left out; `rollup.the_card_write_and_whole_walk_are_one_critical_section` records the `rolled_up` list. |
| `test_a_failed_rollup_releases_the_board_lock` | `steps:rollup.a_failed_rollup_releases_the_board_lock` | recorded in part, `steps, in part: test_a_failed_rollup_releases_the_board_lock`: In `tests/steps/test_rollup.py` the probe of the private in-process `board.WRITE_LOCK` after each failure is replaced by one probe of the public `board.write_lock` of the board folder after both failures; `rollup.a_failed_rollup_releases_the_board_lock` records both `BoardError`s and the depth message. |
| `test_rollup_reenters_a_board_lock_its_own_thread_already_holds` | `steps:rollup.rollup_reenters_a_board_lock_its_own_thread_already_holds` | recorded in part, `steps, in part: test_rollup_reenters_a_board_lock_its_own_thread_already_holds`: In `tests/steps/test_rollup.py` the worker holds `board.WRITE_LOCK`; `rollup.rollup_reenters_a_board_lock_its_own_thread_already_holds` holds the public `board.write_lock` of the board folder in the calling thread instead, and records that the call finished and its result. |
| `test_concurrent_rollups_reach_done` | not recorded | `steps: test_concurrent_rollups_reach_done`: Not recorded: in `tests/steps/test_rollup.py` this soak test races eight sibling and cousin subtasks, and which thread's call rolls each story and the milestone up depends on scheduling, so the answers differ from pass to pass. |
| `test_a_rollup_waits_for_another_process_holding_the_board_lock` | not recorded | `steps: test_a_rollup_waits_for_another_process_holding_the_board_lock`: Not recorded: in `tests/steps/test_rollup.py` it needs a fake `brd` that logs each call, a child process holding the board flock, and the monkeypatched `locks._backoff` to know when the worker is waiting; none of these can be driven through the public functions. |
| `test_a_nested_rollup_walk_runs_every_brd_call_under_one_flock` | `steps:rollup.a_nested_rollup_walk_runs_every_brd_call_under_one_flock` | recorded in part, `steps, in part: test_a_nested_rollup_walk_runs_every_brd_call_under_one_flock`: In `tests/steps/test_rollup.py` this runs against a fake `brd`; `rollup.a_nested_rollup_walk_runs_every_brd_call_under_one_flock` builds the same four cards on the real `brd` and records the result and that the board lock is free afterwards, leaving out the fake's call log, its flock probe and the empty-project check. |
| `test_a_board_lock_timeout_propagates_before_any_brd_call` | not recorded | `steps: test_a_board_lock_timeout_propagates_before_any_brd_call`: Not recorded: in `tests/steps/test_rollup.py` it monkeypatches the board lock's private `_timeout` and reads a fake `brd`'s call log. |
| `test_a_failed_rollup_releases_the_board_flock` | not recorded | `steps: test_a_failed_rollup_releases_the_board_flock`: Not recorded: in `tests/steps/test_rollup.py` it uses a fake `brd` and the private flock probe of `lockhelpers`; the release of the public board lock after a failed rollup is recorded by `rollup.a_failed_rollup_releases_the_board_lock`. |
| `test_the_board_lock_is_one_per_resolved_repository_and_defaults_to_the_cwd` | not recorded | `steps: test_the_board_lock_is_one_per_resolved_repository_and_defaults_to_the_cwd`: Not recorded: in `tests/steps/test_rollup.py` it asserts lock-object identity, the private `_local` attribute and the lock path, and changes the working directory; none of it is an answer a public call returns. |
| `test_stored_status_flattens_blocked_to_todo` | `steps:rollup.stored_status_flattens_blocked_to_todo` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_rollup_status_is_none_without_children` | `steps:rollup.rollup_status_is_none_without_children` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_rollup_status_is_todo_when_every_child_is_todo` | `steps:rollup.rollup_status_is_todo_when_every_child_is_todo` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_rollup_status_counts_blocked_children_as_todo` | `steps:rollup.rollup_status_counts_blocked_children_as_todo` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_rollup_status_is_done_when_every_child_is_done` | `steps:rollup.rollup_status_is_done_when_every_child_is_done` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_rollup_status_is_in_progress_by_progress_not_least_advanced` | `steps:rollup.rollup_status_is_in_progress_by_progress_not_least_advanced` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_rollup_status_accepts_a_generator` | `steps:rollup.rollup_status_accepts_a_generator` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_rollup_status_counts_merged_children_as_done` | `steps:rollup.rollup_status_counts_merged_children_as_done` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_rollup_status_ignores_out_of_play_children` | `steps:rollup.rollup_status_ignores_out_of_play_children_*` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_rollup_status_writes_nothing_when_every_child_is_out_of_play` | `steps:rollup.rollup_status_writes_nothing_when_every_child_is_out_of_play_*` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_set_status_never_overwrites_a_terminal_card[merged]` | `steps:rollup.set_status_never_overwrites_a_terminal_card_merged` | the case's `returned` entries and `observed` hold what the test asserts |
| `test_set_status_never_overwrites_a_terminal_card[canceled]` | `steps:rollup.set_status_never_overwrites_a_terminal_card_canceled` | the case's `returned` entries and `observed` hold what the test asserts |
| `test_set_status_never_overwrites_a_terminal_card[archived]` | `steps:rollup.set_status_never_overwrites_a_terminal_card_archived` | the case's `returned` entries and `observed` hold what the test asserts |
| `test_set_status_never_overwrites_a_terminal_card[MERGED]` | not recorded | `steps: test_set_status_never_overwrites_a_terminal_card[MERGED]`: Not recorded: in `tests/steps/test_rollup.py` this row puts the uppercase status `MERGED` on an in-memory board; the real `brd` refuses an uppercase status (`InvalidStatusError`), so the card cannot be set up. The lowercase rows are recorded as `rollup.set_status_never_overwrites_a_terminal_card_<merged/canceled/archived>`. |
| `test_rollup_never_overwrites_a_terminal_parent` | `steps:rollup.rollup_never_overwrites_a_terminal_parent_*` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_rollup_skips_canceled_siblings_and_treats_merged_as_done` | `steps:rollup.rollup_skips_canceled_siblings_and_treats_merged_as_done` | each case's `returned` entries and `observed` hold what the test asserts |

## tests/steps/test_stale_base.py

| `am` test | Proof | Why |
|---|---|---|
| `test_a_stale_checked_out_base_is_fast_forwarded_and_the_worktree_matches` | `steps:stale_base.a_stale_checked_out_base_is_fast_forwarded_and_the_worktree_matches` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_base_that_is_not_checked_out_is_moved_by_update_ref` | `steps:stale_base.a_base_that_is_not_checked_out_is_moved_by_update_ref` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_base_with_local_only_commits_is_never_touched` | `steps:stale_base.a_base_with_local_only_commits_is_never_touched` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_dirty_checked_out_base_is_left_alone` | `steps:stale_base.a_dirty_checked_out_base_is_left_alone` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_without_the_flag_the_base_never_moves` | `steps:stale_base.without_the_flag_the_base_never_moves` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_branch_holding_only_an_older_plans_commits_is_preserved_and_recreated` | `steps:stale_base.a_branch_holding_only_an_older_plans_commits_is_preserved_and_recreated` | recorded in part, `steps, in part: test_a_branch_holding_only_an_older_plans_commits_is_preserved_and_recreated`: `stale_base.a_branch_holding_only_an_older_plans_commits_is_preserved_and_recreated` records the rest of `tests/steps/test_stale_base.py`'s test. It leaves out the last assertion, `reducers.stale_branch_gate(result)["warn"].count(ref) == 1`. The reducer is not a step function and belongs to milestone 1. The `<old tip[:8]>-` prefix is checked as `named_by_sha`, and the trailer is checked against the hash of `plan`, not `result['plan_hash']`. |
| `test_a_branch_with_some_commits_of_this_plan_resumes_untouched` | `steps:stale_base.a_branch_with_some_commits_of_this_plan_resumes_untouched` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_dirty_worktree_keeps_a_stale_branch_as_it_is` | `steps:stale_base.a_dirty_worktree_keeps_a_stale_branch_as_it_is` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_stale_branch_is_recreated_on_the_fetched_base` | `steps:stale_base.a_stale_branch_is_recreated_on_the_fetched_base` | recorded in part, `steps, in part: test_a_stale_branch_is_recreated_on_the_fetched_base`: `stale_base.a_stale_branch_is_recreated_on_the_fetched_base` records both assertions of `tests/steps/test_stale_base.py`'s test. The `clone` fixture is built with setup actions. The case is listed `in part` together with 139 because the preserved ref it makes feeds `reducers.stale_branch_gate`, which belongs to milestone 1 and is not recorded here. |

## tests/steps/test_verify.py

| `am` test | Proof | Why |
|---|---|---|
| `test_last_line_is_the_last_non_empty_trimmed_line` | `steps:verify.last_line_is_the_last_non_empty_trimmed_line` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_last_line_is_empty_for_empty_whitespace_and_none` | `steps:verify.last_line_is_empty_for_empty_whitespace_and_none` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_last_line_drops_the_carriage_return_of_crlf_output` | `steps:verify.last_line_drops_the_carriage_return_of_crlf_output` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_plain_text_strips_ansi_sequences_and_control_characters` | `steps:verify.plain_text_strips_ansi_sequences_and_control_characters` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_plain_text_truncates_past_the_cap_with_one_ellipsis` | `steps:verify.plain_text_truncates_past_the_cap_with_one_ellipsis` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_plain_text_is_the_empty_string_for_none` | `steps:verify.plain_text_is_the_empty_string_for_none` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_command_diagnostic_prefers_the_last_stderr_line` | `steps:verify.command_diagnostic_prefers_the_last_stderr_line` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_command_diagnostic_falls_back_to_stdout_when_stderr_is_blank` | `steps:verify.command_diagnostic_falls_back_to_stdout_when_stderr_is_blank` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_command_diagnostic_falls_back_to_the_bare_message_when_both_are_blank` | `steps:verify.command_diagnostic_falls_back_to_the_bare_message_when_both_are_blank` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_command_diagnostic_never_returns_an_empty_string` | `steps:verify.command_diagnostic_never_returns_an_empty_string` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_exit_label_formats_codes_verbatim` | `steps:verify.exit_label_formats_codes_verbatim_*` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_exit_label_names_the_signal_of_a_negative_code` | `steps:verify.exit_label_names_the_signal_of_a_negative_code_*` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_exit_label_falls_back_to_the_bare_number_for_an_unknown_signal` | `steps:verify.exit_label_falls_back_to_the_bare_number_for_an_unknown_signal` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_single_green_command_passes_with_its_last_stdout_line` | `steps:verify.a_single_green_command_passes_with_its_last_stdout_line` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_every_green_command_runs_in_order` | `steps:verify.every_green_command_runs_in_order` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_commands_run_with_cwd_set_to_the_worktree` | `steps:verify.commands_run_with_cwd_set_to_the_worktree` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_an_empty_command_list_passes_with_nothing_verified` | `steps:verify.an_empty_command_list_passes_with_nothing_verified` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_run_suite_leaves_the_worktree_and_the_repo_untouched` | `steps:verify.run_suite_leaves_the_worktree_and_the_repo_untouched` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_red_command_reports_its_stderr_line` | `steps:verify.a_red_command_reports_its_stderr_line` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_red_command_with_a_stdout_only_diagnostic_reports_that_stdout_line` | `steps:verify.a_red_command_with_a_stdout_only_diagnostic_reports_that_stdout_line` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_red_command_stops_the_commands_after_it` | `steps:verify.a_red_command_stops_the_commands_after_it` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_silent_red_command_still_carries_a_tail_and_a_detail` | `steps:verify.a_silent_red_command_still_carries_a_tail_and_a_detail` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_undecodable_output_is_replaced_rather_than_crashing_the_step` | `steps:verify.undecodable_output_is_replaced_rather_than_crashing_the_step` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_huge_real_output_is_capped_at_three_hundred_characters` | `steps:verify.a_huge_real_output_is_capped_at_three_hundred_characters` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_ansi_colour_and_over_long_lines_are_flattened_in_the_result` | `steps:verify.ansi_colour_and_over_long_lines_are_flattened_in_the_result` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_red_command_with_a_green_looking_last_line_names_its_exit_code` | `steps:verify.a_red_command_with_a_green_looking_last_line_names_its_exit_code` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_command_killed_by_a_signal_is_reported_as_that_signal` | `steps:verify.a_command_killed_by_a_signal_is_reported_as_that_signal` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_signal_style_code_from_the_runner_is_labelled_with_its_name` | `steps:verify.a_signal_style_code_from_the_runner_is_labelled_with_its_name` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_an_unknown_negative_code_falls_back_to_the_bare_number` | `steps:verify.an_unknown_negative_code_falls_back_to_the_bare_number` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_the_exit_code_survives_over_long_and_ansi_stream_content` | `steps:verify.the_exit_code_survives_over_long_and_ansi_stream_content` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_green_stdout_under_an_unrelated_stderr_line_still_leads_with_the_code` | `steps:verify.a_green_stdout_under_an_unrelated_stderr_line_still_leads_with_the_code` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_crlf_diagnostic_leaves_no_carriage_return_in_the_tail` | `steps:verify.a_crlf_diagnostic_leaves_no_carriage_return_in_the_tail` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_an_out_of_range_positive_code_is_reported_verbatim` | `steps:verify.an_out_of_range_positive_code_is_reported_verbatim` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_red_argv_command_keeps_its_sequence_and_shows_its_joined_argv` | `steps:verify.a_red_argv_command_keeps_its_sequence_and_shows_its_joined_argv` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_only_the_red_row_after_green_rows_gains_an_exit_code` | `steps:verify.only_the_red_row_after_green_rows_gains_an_exit_code` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_command_that_cannot_be_launched_raises_verify_error` | `steps:verify.a_command_that_cannot_be_launched_raises_verify_error` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_an_unrunnable_command_raises_verify_error_too` | `steps:verify.an_unrunnable_command_raises_verify_error_too` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_blank_and_empty_command_entries_are_skipped` | `steps:verify.blank_and_empty_command_entries_are_skipped` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_command_of_the_wrong_type_raises_before_anything_runs` | `steps:verify.a_command_of_the_wrong_type_raises_before_anything_runs` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_commands_that_are_not_iterable_raise_value_error` | `steps:verify.commands_that_are_not_iterable_raise_value_error` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_missing_relative_or_non_directory_worktree_raises` | `steps:verify.a_missing_relative_or_non_directory_worktree_raises` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_command_string_is_split_into_argv_and_never_handed_to_a_shell` | `steps:verify.a_command_string_is_split_into_argv_and_never_handed_to_a_shell` | recorded in part, `steps, in part: test_a_command_string_is_split_into_argv_and_never_handed_to_a_shell`: The command string in `tests/steps/test_verify.py` redirects to `/tmp/out`. The recorded case `verify.a_command_string_is_split_into_argv_and_never_handed_to_a_shell` uses `/var/out` instead, because a masked recording never holds `/tmp/`. The split argv it checks is otherwise the test's. |
| `test_shell_metacharacters_are_not_interpreted_by_a_real_process` | `steps:verify.shell_metacharacters_are_not_interpreted_by_a_real_process` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_argv_sequences_and_a_path_worktree_are_accepted` | `steps:verify.argv_sequences_and_a_path_worktree_are_accepted` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_run_suite_takes_explore_by_name_before_the_keyword_only_runner` | not recorded | `steps: test_run_suite_takes_explore_by_name_before_the_keyword_only_runner`: `tests/steps/test_verify.py` reads `inspect.signature(verify.run_suite)` (the parameter names, their kinds and defaults). That is a fact about the code's shape, not behaviour a call can show, so the steps driver cannot record it. |
| `test_typecheck_and_lint_run_after_the_suite_in_order` | `steps:verify.typecheck_and_lint_run_after_the_suite_in_order` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_every_lint_command_runs_in_list_order` | `steps:verify.every_lint_command_runs_in_list_order` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_the_snake_case_dump_the_engine_binds_is_read_and_full_suite_is_ignored` | `steps:verify.the_snake_case_dump_the_engine_binds_is_read_and_full_suite_is_ignored` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_no_explore_means_only_the_suite` | `steps:verify.no_explore_means_only_the_suite` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_an_empty_typecheck_and_empty_lint_run_only_the_suite` | `steps:verify.an_empty_typecheck_and_empty_lint_run_only_the_suite` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_blank_typecheck_and_blank_lint_entries_are_skipped` | `steps:verify.a_blank_typecheck_and_blank_lint_entries_are_skipped` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_none_like_typecheck_or_lint_entry_is_skipped_not_run` | `steps:verify.a_none_like_typecheck_or_lint_entry_is_skipped_not_run_*` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_real_command_that_merely_starts_with_none_letters_still_runs` | `steps:verify.a_real_command_that_merely_starts_with_none_letters_still_runs` | recorded in part, `steps, in part: test_a_real_command_that_merely_starts_with_none_letters_still_runs`: `tests/steps/test_verify.py` monkeypatches `shutil.which`. The recorded case `verify.a_real_command_that_merely_starts_with_none_letters_still_runs` instead puts a real executable `nonexistent-checker` on a prepended `PATH`, which gives `am` the same input. |
| `test_a_none_like_verify_command_from_the_cli_is_still_run` | `steps:verify.a_none_like_verify_command_from_the_cli_is_still_run` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_malformed_or_absent_verification_runs_only_the_suite` | `steps:verify.a_malformed_or_absent_verification_runs_only_the_suite_*` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_wrong_type_explore_entry_raises_before_anything_runs` | `steps:verify.a_wrong_type_explore_entry_raises_before_anything_runs_*` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_failing_typecheck_fails_the_suite_and_stops_lint` | `steps:verify.a_failing_typecheck_fails_the_suite_and_stops_lint` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_silent_failing_typecheck_still_carries_a_tail_and_a_detail` | `steps:verify.a_silent_failing_typecheck_still_carries_a_tail_and_a_detail` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_failing_lint_after_a_green_typecheck_names_the_lint_command` | `steps:verify.a_failing_lint_after_a_green_typecheck_names_the_lint_command` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_red_suite_command_stops_before_typecheck_runs` | `steps:verify.a_red_suite_command_stops_before_typecheck_runs` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_an_unlaunchable_typecheck_raises_verify_error` | `steps:verify.an_unlaunchable_typecheck_raises_verify_error` | recorded in part, `steps, in part: test_an_unlaunchable_typecheck_raises_verify_error`: `tests/steps/test_verify.py` monkeypatches `shutil.which`. The recorded case `verify.an_unlaunchable_typecheck_raises_verify_error` instead puts a real executable `definitely-not-mypy` on a prepended `PATH`, and the scripted runner still raises `FileNotFoundError` for it. |
| `test_the_engine_binds_the_real_explore_dump_into_the_run` | `steps:verify.the_engine_binds_the_real_explore_dump_into_the_run` | recorded in part, `steps, in part: test_the_engine_binds_the_real_explore_dump_into_the_run`: In `tests/steps/test_verify.py`, the binding by `walk.bind_arguments` belongs to the runtime, and the driver cannot call it. The recorded case `verify.the_engine_binds_the_real_explore_dump_into_the_run` passes the `ExploreResult.model_dump(mode="json")` dump to `run_suite` as a literal `explore` and checks the run. |
| `test_the_engine_binds_no_explore_when_the_workflow_has_no_explore_phase` | `steps:verify.the_engine_binds_no_explore_when_the_workflow_has_no_explore_phase` | recorded in part, `steps, in part: test_the_engine_binds_no_explore_when_the_workflow_has_no_explore_phase`: In `tests/steps/test_verify.py`, the binding by `walk.bind_arguments` belongs to the runtime. The recorded case `verify.the_engine_binds_no_explore_when_the_workflow_has_no_explore_phase` calls `run_suite` with no `explore` (what that binding hands over) and checks the exact result. |
| `test_a_red_commands_full_streams_are_logged_verbatim_under_its_header` | `steps:verify.a_red_commands_full_streams_are_logged_verbatim_under_its_header` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_clean_suite_keeps_both_logs_with_one_section_per_command_in_order` | `steps:verify.a_clean_suite_keeps_both_logs_with_one_section_per_command_in_order` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_command_after_a_red_one_never_runs_and_gets_no_section` | `steps:verify.a_command_after_a_red_one_never_runs_and_gets_no_section` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_no_log_dir_writes_nothing_and_returns_the_same_result` | `steps:verify.no_log_dir_writes_nothing_and_returns_the_same_result` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_stream_without_a_trailing_newline_still_ends_its_section_on_a_line_of_its_own` | `steps:verify.a_stream_without_a_trailing_newline_still_ends_its_section_on_a_line_of_its_own` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_an_unlaunchable_command_keeps_the_sections_of_the_commands_before_it` | `steps:verify.an_unlaunchable_command_keeps_the_sections_of_the_commands_before_it` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_an_unlaunchable_first_command_leaves_both_logs_present_and_empty` | `steps:verify.an_unlaunchable_first_command_leaves_both_logs_present_and_empty` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_explore_typecheck_and_lint_get_sections_after_the_suite` | `steps:verify.explore_typecheck_and_lint_get_sections_after_the_suite` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_huge_output_is_logged_in_full` | `steps:verify.a_huge_output_is_logged_in_full` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_undecodable_output_is_logged_with_replacement_characters` | `steps:verify.undecodable_output_is_logged_with_replacement_characters` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_an_unwritable_log_dir_raises_before_any_command_runs` | `steps:verify.an_unwritable_log_dir_raises_before_any_command_runs` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_run_command_overlays_both_ids_on_the_inherited_environment` | `steps:verify.run_command_overlays_both_ids_on_the_inherited_environment` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_run_command_overlay_replaces_a_stale_inherited_id` | `steps:verify.run_command_overlay_replaces_a_stale_inherited_id` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_run_command_without_env_never_leaks_an_inherited_id` | `steps:verify.run_command_without_env_never_leaks_an_inherited_id` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_run_command_overlay_with_one_id_still_drops_the_other_inherited_one` | `steps:verify.run_command_overlay_with_one_id_still_drops_the_other_inherited_one` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_run_command_does_not_change_the_parents_environment` | `steps:verify.run_command_does_not_change_the_parents_environment` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_both_ids_reach_every_planned_command_including_explore_extras` | `steps:verify.both_ids_reach_every_planned_command_including_explore_extras` | recorded in part, `steps, in part: test_both_ids_reach_every_planned_command_including_explore_extras`: `tests/steps/test_verify.py` monkeypatches `shutil.which`. The recorded case `verify.both_ids_reach_every_planned_command_including_explore_extras` instead puts real executables `mypy` and `ruff` on a prepended `PATH`, which gives `am` the same input. |
| `test_no_ids_call_a_strict_two_parameter_runner_exactly_as_before` | `steps:verify.no_ids_call_a_strict_two_parameter_runner_exactly_as_before` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_the_overlay_holds_only_the_present_ids` | `steps:verify.the_overlay_holds_only_the_present_ids_*` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_blank_ids_count_as_absent` | `steps:verify.blank_ids_count_as_absent_*` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_non_string_id_raises_before_anything_runs` | `steps:verify.a_non_string_id_raises_before_anything_runs_*` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_non_string_id_raises_before_the_logs_are_started` | `steps:verify.a_non_string_id_raises_before_the_logs_are_started` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_ids_do_not_change_the_result_or_the_logs` | `steps:verify.ids_do_not_change_the_result_or_the_logs` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_the_default_runner_exports_both_ids_to_a_real_command` | `steps:verify.the_default_runner_exports_both_ids_to_a_real_command` | each case's `returned` entries and `observed` hold what the test asserts |

## tests/steps/test_worktree.py

| `am` test | Proof | Why |
|---|---|---|
| `test_worktree_paths_takes_only_the_worktree_lines` | `steps:worktree.worktree_paths_takes_only_the_worktree_lines` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_worktree_paths_of_empty_output_is_empty` | `steps:worktree.worktree_paths_of_empty_output_is_empty` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_branch_exists_matches_a_whole_line_never_a_prefix` | `steps:worktree.branch_exists_matches_a_whole_line_never_a_prefix` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_branch_exists_ignores_blank_and_padded_lines` | `steps:worktree.branch_exists_ignores_blank_and_padded_lines` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_run_git_returns_stdout` | `steps:worktree.run_git_returns_stdout` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_run_git_raises_git_error_carrying_argv_and_exit_code` | `steps:worktree.run_git_raises_git_error_carrying_argv_and_exit_code` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_missing_git_executable_becomes_a_git_error` | `steps:worktree.a_missing_git_executable_becomes_a_git_error` | recorded in part, `steps, in part: test_a_missing_git_executable_becomes_a_git_error`: Adapted: `tests/steps/test_worktree.py` monkeypatches `worktree.GIT` to a missing file; the case `worktree.a_missing_git_executable_becomes_a_git_error` instead runs `run_git` with `PATH` set to an empty folder for that call, so git is not found by name. |
| `test_bad_arguments_raise_before_any_git_invocation` | `steps:worktree.bad_arguments_*` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_fresh_branch_and_missing_worktree_is_created` | `steps:worktree.a_fresh_branch_and_missing_worktree_is_created` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_directory_that_is_not_a_registered_worktree_propagates_gits_failure` | `steps:worktree.a_directory_that_is_not_a_registered_worktree_propagates_gits_failure` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_an_exact_branch_match_is_required_before_checking_out` | `steps:worktree.an_exact_branch_match_is_required_before_checking_out` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_second_identical_call_is_a_no_op` | `steps:worktree.a_second_identical_call_is_a_no_op` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_an_existing_worktree_add_is_never_attempted_a_second_time` | `steps:worktree.an_existing_worktree_add_is_never_attempted_a_second_time` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_uncommitted_local_changes_survive_untouched` | `steps:worktree.uncommitted_local_changes_survive_untouched` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_non_normalized_worktree_path_still_counts_as_existing` | `steps:worktree.a_non_normalized_worktree_path_still_counts_as_existing` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_sibling_worktree_at_another_path_does_not_count_as_this_one` | `steps:worktree.a_sibling_worktree_at_another_path_does_not_count_as_this_one` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_an_existing_branchs_commits_survive_the_checkout_path` | `steps:worktree.an_existing_branchs_commits_survive_the_checkout_path` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_commit_count_counts_only_the_commits_on_top_of_the_base` | `steps:worktree.commit_count_counts_only_the_commits_on_top_of_the_base` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_an_unparseable_commit_count_is_zero_rather_than_a_crash` | `steps:worktree.an_unparseable_commit_count_is_zero_rather_than_a_crash` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_non_numeric_commit_count_is_zero_rather_than_a_crash` | `steps:worktree.a_non_numeric_commit_count_is_zero_rather_than_a_crash` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_base_with_no_origin_falls_back_to_the_local_ref` | `steps:worktree.a_base_with_no_origin_falls_back_to_the_local_ref` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_origin_is_preferred_over_the_local_ref_when_it_resolves` | `steps:worktree.origin_is_preferred_over_the_local_ref_when_it_resolves` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_the_origin_probe_is_recorded_and_its_failure_is_not_an_error` | `steps:worktree.the_origin_probe_is_recorded_and_its_failure_is_not_an_error` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_no_forbidden_git_operation_runs_on_any_path` | `steps:worktree.no_forbidden_git_operation_runs_on_any_path` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_every_spelling_of_one_repository_shares_one_lock` | not recorded | `steps: test_every_spelling_of_one_repository_shares_one_lock`: Not recorded: `tests/steps/test_worktree.py` compares the identity of the private `worktree._repo_lock` objects for several spellings of one repository, which no public call returns. |
| `test_different_repositories_get_different_locks` | not recorded | `steps: test_different_repositories_get_different_locks`: Not recorded: `tests/steps/test_worktree.py` compares the identity of the private `worktree._repo_lock` objects of two folders, which no public call returns. |
| `test_concurrent_first_lookups_all_get_the_same_lock` | not recorded | `steps: test_concurrent_first_lookups_all_get_the_same_lock`: Not recorded: `tests/steps/test_worktree.py` checks that eight threads looking up the private `worktree._repo_lock` at once get one and the same object, an identity no public call returns. |
| `test_eight_distinct_lanes_in_parallel_all_succeed` | `steps:worktree.eight_distinct_lanes_in_parallel_all_succeed` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_two_threads_ensuring_the_same_worktree_both_succeed` | `steps:worktree.two_threads_ensuring_the_same_worktree_both_succeed` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_failed_add_releases_the_repository_lock` | `steps:worktree.a_failed_add_releases_the_repository_lock` | recorded in part, `steps, in part: test_a_failed_add_releases_the_repository_lock`: `tests/steps/test_worktree.py` also checks that the private in-process `worktree._repo_lock` is free and that another process can take the repository's flock; the case `worktree.a_failed_add_releases_the_repository_lock` checks instead that a fresh thread takes and releases the public `worktree.git_lock` of the repository, which holds both layers. |
| `test_a_same_branch_at_a_different_path_surfaces_gits_error_and_frees_the_lock` | `steps:worktree.a_same_branch_at_a_different_path_surfaces_gits_error_and_frees_the_lock` | recorded in part, `steps, in part: test_a_same_branch_at_a_different_path_surfaces_gits_error_and_frees_the_lock`: `tests/steps/test_worktree.py` also checks that the private in-process `worktree._repo_lock` is free and that another process can take the repository's flock; the case `worktree.a_same_branch_at_a_different_path_surfaces_gits_error_and_frees_the_lock` checks instead that a fresh thread takes and releases the public `worktree.git_lock` of the repository, which holds both layers. |
| `test_a_different_repository_is_never_blocked_by_this_ones_lock` | `steps:worktree.a_different_repository_is_never_blocked_by_this_ones_lock` | recorded in part, `steps, in part: test_a_different_repository_is_never_blocked_by_this_ones_lock`: Adapted: `tests/steps/test_worktree.py` holds the private `worktree._repo_lock`; the case `worktree.a_different_repository_is_never_blocked_by_this_ones_lock` holds the public `worktree.git_lock` (both its layers) instead. |
| `test_an_existing_worktree_takes_no_lock` | `steps:worktree.an_existing_worktree_takes_no_lock` | recorded in part, `steps, in part: test_an_existing_worktree_takes_no_lock`: Adapted: `tests/steps/test_worktree.py` holds the private `worktree._repo_lock`; the case `worktree.an_existing_worktree_takes_no_lock` holds the public `worktree.git_lock` (both its layers) instead. |
| `test_the_repository_lock_is_reentrant` | not recorded | `steps: test_the_repository_lock_is_reentrant`: Not recorded: `tests/steps/test_worktree.py` acquires the private `worktree._repo_lock` twice in one thread without blocking, which no public call can do. |
| `test_git_lock_is_keyed_by_the_resolved_repository` | not recorded | `steps: test_git_lock_is_keyed_by_the_resolved_repository`: Not recorded: `tests/steps/test_worktree.py` compares the identity of `worktree.git_lock` objects, `locks.project_lock`, the lock's `path` and its private `_local`; object identity and private attributes are not plain data the driver can answer. |
| `test_worktree_add_waits_for_the_git_lock_of_another_process` | not recorded | `steps: test_worktree_add_waits_for_the_git_lock_of_another_process`: Not recorded: `tests/steps/test_worktree.py` holds the git lock in another process and observes the wait through the monkeypatched private `locks._backoff`, which the driver never patches. |
| `test_a_git_lock_timeout_propagates_and_no_worktree_is_added` | not recorded | `steps: test_a_git_lock_timeout_propagates_and_no_worktree_is_added`: Not recorded: `tests/steps/test_worktree.py` sets the lock's private `_timeout` to 0 by monkeypatching and holds the lock from another process, which the driver never does. |
| `test_a_cleanly_removed_worktree_and_branch_take_the_plain_add` | `steps:worktree.a_cleanly_removed_worktree_and_branch_take_the_plain_add` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_an_rm_rf_worktree_whose_branch_survives_is_re_added_with_its_commits` | `steps:worktree.an_rm_rf_worktree_whose_branch_survives_is_re_added_with_its_commits` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_an_rm_rf_worktree_whose_branch_is_also_gone_is_re_cut_from_base` | `steps:worktree.an_rm_rf_worktree_whose_branch_is_also_gone_is_re_cut_from_base` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_two_threads_recovering_the_same_rm_rf_worktree_both_succeed` | `steps:worktree.two_threads_recovering_the_same_rm_rf_worktree_both_succeed` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_stale_path_now_occupied_by_a_file_surfaces_gits_error_and_frees_the_lock` | `steps:worktree.a_stale_path_now_occupied_by_a_file_surfaces_gits_error_and_frees_the_lock` | recorded in part, `steps, in part: test_a_stale_path_now_occupied_by_a_file_surfaces_gits_error_and_frees_the_lock`: `tests/steps/test_worktree.py` also checks that the private in-process `worktree._repo_lock` is free and that another process can take the repository's flock; the case `worktree.a_stale_path_now_occupied_by_a_file_surfaces_gits_error_and_frees_the_lock` checks instead that a fresh thread takes and releases the public `worktree.git_lock` of the repository, which holds both layers. |
| `test_recovering_a_stale_worktree_leaves_every_other_worktree_registered` | `steps:worktree.recovering_a_stale_worktree_leaves_every_other_worktree_registered` | each case's `returned` entries and `observed` hold what the test asserts |
| `test_a_stale_path_never_forces_a_branch_already_live_at_another_path` | `steps:worktree.a_stale_path_never_forces_a_branch_already_live_at_another_path` | recorded in part, `steps, in part: test_a_stale_path_never_forces_a_branch_already_live_at_another_path`: `tests/steps/test_worktree.py` also checks that the private in-process `worktree._repo_lock` is free and that another process can take the repository's flock; the case `worktree.a_stale_path_never_forces_a_branch_already_live_at_another_path` checks instead that a fresh thread takes and releases the public `worktree.git_lock` of the repository, which holds both layers. |

## tests/steps/test_reducers.py

| `am` test | Proof | Why |
|---|---|---|
| `test_a_discovered_suite_proceeds` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_an_empty_suite_is_a_hard_stop_not_a_warning` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_the_empty_suite_stop_names_the_caller_when_the_caller_supplied_the_empty_list` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_allow_no_verification_true_is_the_only_way_past_an_empty_suite` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_truthy_stand_in_does_not_open_the_gate` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_discovered_suite_proceeds_whatever_the_other_two_arguments_say` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_the_blocked_detail_always_offers_the_three_remedies` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_real_summary_and_plausible_verification_pass_the_gate` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_the_1296_placeholder_output_is_caught_as_a_short_summary` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_summary_that_is_exactly_a_placeholder_word_is_caught` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_the_placeholder_set_is_what_rejects_a_placeholder_once_the_floor_is_lowered` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_the_summary_floor_is_exactly_sixty_characters` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_padded_placeholder_word_is_stripped_before_the_lookup` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_long_whitespace_only_summary_is_short_once_stripped` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_missing_or_non_string_summary_returns_a_verdict_instead_of_raising` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_verification_mapping_without_full_suite_is_caught_not_raised` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_caller_provided_verification_must_come_back_exactly_unchanged` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_any_deviation_from_caller_provided_verification_fails` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_an_implausible_but_exactly_matching_full_suite_passes` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_caller_provided_mapping_without_full_suite_expects_an_empty_list` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_python_equal_but_json_different_list_is_still_a_deviation` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_an_explore_with_no_verification_key_at_all_is_caught_not_raised` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_non_array_full_suite_is_caught` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_single_letter_full_suite_command_is_caught` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_non_string_or_too_short_entry_is_caught_not_raised` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_an_entry_json_cannot_serialise_still_produces_a_verdict` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_an_empty_full_suite_is_not_an_implausible_command` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_an_empty_caller_provided_mapping_takes_the_plausibility_branch` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_real_number_is_returned_as_is` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_numeric_string_is_parsed` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_numeric_string_parses_to_its_value` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_an_unusable_value_is_not_a_number_and_not_zero` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_bool_is_not_a_count` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_python_only_numeric_spelling_is_unusable` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_is_integer_matches_number_is_integer` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_js_text_renders_values_the_way_a_template_literal_does` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_clean_tree_with_tagged_commits_proceeds_to_ship` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_dirty_worktree_stops_the_run_before_anything_is_pushed` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_whitespace_only_porcelain_is_a_clean_tree` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_the_dirty_tree_check_runs_before_the_commit_counts` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_non_string_porcelain_is_coerced_not_raised_on` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_zero_commits_stops_the_run_as_an_implement_failure` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_an_untagged_commit_stops_the_run_because_a_later_run_would_hard_reset_it` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_more_trailers_than_commits_is_not_a_failure` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_unusable_counts_warn_and_skip_rather_than_blocking_or_passing` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_the_warn_names_both_raw_reported_values_js_style` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_missing_or_non_mapping_review_warns_instead_of_raising` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_numeric_string_count_is_still_usable` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_numeric_string_counts_are_rendered_without_a_python_float_tail` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_zero_count_from_a_numeric_string_still_blocks_as_implement` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_plan_hash_is_exactly_eight_lowercase_hex_characters` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_anything_else_is_not_a_plan_hash` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_trailing_newline_does_not_sneak_a_hash_through` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_matching_hashes_report_no_drift` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_reported_hash_that_differs_from_the_recorded_one_is_a_warning_text` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_drift_is_not_claimed_when_either_hash_is_unusable` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_the_wrapper_returns_none_or_a_warn_verdict` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_verification_passed_gate_passes_a_green_suite` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_verification_passed_gate_blocks_a_red_suite_and_carries_its_detail` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_verification_passed_gate_blocks_a_truthy_stand_in_for_passed` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_verification_passed_gate_blocks_anything_that_is_not_a_result_mapping` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_critic_that_found_no_blockers_lets_the_run_continue` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_blockers_stop_the_run_at_validation_and_carry_the_critics_reason` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_blockers_with_no_usable_reason_fall_back_to_the_js_wording` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_result_with_no_reason_key_at_all_still_blocks` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_dead_validator_is_itself_a_block` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_non_mapping_result_is_the_dead_validator_verdict` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_any_truthy_blockers_value_blocks_without_raising` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_any_falsy_blockers_value_passes` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_missing_blockers_key_passes_rather_than_blocking` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_non_string_reason_is_rendered_js_style_not_as_a_python_repr` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_boolean_reason_renders_as_json_not_as_python` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_review_gate_reads_the_snake_case_counts_a_dumped_result_carries` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_snake_case_zero_commit_count_blocks_instead_of_warning` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_snake_case_untagged_commits_still_block` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_review_that_reports_neither_spelling_still_warns` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_exploration_output_gate_accepts_the_snake_case_suite_a_model_dumps` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_snake_case_suite_that_is_not_a_list_still_returns_the_array_verdict` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_an_implausible_snake_case_command_is_still_caught` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_implement_blocked_gate_passes_a_coder_that_was_not_blocked` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_implement_blocked_gate_blocks_at_implement_with_the_coders_reason` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_implement_blocked_gate_strips_the_reason_it_carries` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_implement_blocked_gate_still_blocks_when_the_coder_gave_no_reason` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_implement_blocked_gate_still_blocks_when_the_reason_key_is_absent` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_implement_blocked_gate_passes_a_truthy_stand_in_for_blocked` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_implement_blocked_gate_ignores_a_reason_when_not_blocked` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_implement_blocked_gate_blocks_anything_that_is_not_a_result_mapping` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_plan_hash_gate_adapter_compares_the_recorded_hash_to_the_review_result` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_review_hash_that_differs_from_the_recorded_one_warns_and_never_blocks` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_the_plan_hash_adapter_passes_when_either_result_is_missing` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_the_plan_hash_adapter_binds_with_no_arguments_at_all` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a4_regression_trailers_counted_by_the_recorded_hash_proceed_though_the_live_file_changed` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a4_numbers_with_a_live_file_hash_reported_still_proceed_with_a_warning` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_no_unresolved_blockers_passes` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_unresolved_blockers_block_review` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_dead_reviewer_blocks` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_any_non_mapping_review_result_is_the_dead_reviewer_verdict` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_review_with_no_blockers_key_or_a_null_one_passes` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_a_single_blocker_is_counted_and_named` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |
| `test_non_string_blockers_are_rendered_not_raised_on` | left | the pure gates; carried and reshaped by milestone 1 (design l. 171) |

## Recordings with no am test

| Recording | Why it is kept |
|---|---|
| `one_card_run` | the format-1 sample: `test_masking.py` and `test_recordings.py` read it for every mask and for the format, and it re-expresses no single `am` test |
| `launcher:bwrap_timeout_kills_the_tree` | traced to the design (l. 266), not to a pin test: a timeout under `bwrap` kills the whole process tree |
| `launcher:unshare_timeout_kills_the_tree` | traced to the design (l. 266), not to a pin test: a timeout under `unshare` kills the whole process tree |
