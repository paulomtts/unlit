# Test map

Each test of `am`'s own suite (the pin, `tests/` at `74cc2a0`) against the scenario whose recording proves the same
thing from the command line, or `not recorded` with the reason. One section per `am` file; one row per test function,
and one row per case where the `am` test is a table. A later card adds its files as new sections in the same shape.

Paths in the third column are into the scenario's recording, `recordings/<scenario>.json`. The paid harness,
`tests/e2e/test_real_harness*.py`, is left out by the design.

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
