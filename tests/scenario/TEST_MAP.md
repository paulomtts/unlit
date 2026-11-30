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
