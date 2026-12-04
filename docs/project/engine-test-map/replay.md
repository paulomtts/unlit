# Replay map: the scenario recordings

Source: card `77cfa7d5`, the recordings of milestone 0 (`tests/scenario/recordings/`), milestone 5 design §7.

A row is proved by `replay` (`tests/scenario/replay_subject.py`): the scenario's own function runs unchanged against
`unlit`, where it ran `am`, its own check passes over the result renamed back to `am`'s names, and the masked result
equals `expected_form` (`tests/scenario/replay_expected.py`): the recording after `as_unlit`, with each decided
difference of `docs/project/engine-deviations.md` applied. Run one row with
`uv run pytest tests/scenario -k <scenario> -q`. A row is `replayed` when the replay equals the recording renamed,
`deviation` when it equals it only with the linked deviations applied, and `left` when no card has replayed it yet, with
the card that will.

## Findings

None of the replays of cards `77cfa7d5`, `39a191fc` and `7cdbb736` shows a difference that a mask hid.

1. `contract_resume`'s form is left: its run L of s3 finds K's validated plan in the reused worktree and skips `spec`
   to `mark_validated` (the [plan check](../engine-deviations.md#the-plan-check-looks-in-the-worktree-the-plan-phase-writes-to)
   deviation), so its events, heads and done comment differ from the recording in ways no rewrite expresses; its own
   checks still run against `unlit`. Milestone 5, the maintainer's call.
2. `contract_backup`'s form is left: the recording holds the backup's size unmasked (`contract_backup.json:244,293,311`,
   `258048`), and `unlit`'s `runs.db` records absolute paths, so its size follows the length of the replay's temporary
   folder (`253952`, `262144` and `270336` bytes in three folders); a value that differs by folder cannot be compared.
   Its own checks still run against `unlit`. Milestone 5, the maintainer's call.

## Scenarios

| scenario | verdict | `unlit` test | note |
|---|---|---|---|
| `one_card_run` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[one_card_run]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [repo docs root](../engine-deviations.md#the-walk-seeds-repo_documents-through-the-reader), [result schemas](../engine-deviations.md#a-result-schemas-descriptions-state-the-contract) |
| `wiring_card_run` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[wiring_card_run]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [repo docs root](../engine-deviations.md#the-walk-seeds-repo_documents-through-the-reader), [result schemas](../engine-deviations.md#a-result-schemas-descriptions-state-the-contract) |
| `wiring_critic_spec_once` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[wiring_critic_spec_once]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [repo docs root](../engine-deviations.md#the-walk-seeds-repo_documents-through-the-reader), [result schemas](../engine-deviations.md#a-result-schemas-descriptions-state-the-contract) |
| `wiring_critic_plan_once` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[wiring_critic_plan_once]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [repo docs root](../engine-deviations.md#the-walk-seeds-repo_documents-through-the-reader), [result schemas](../engine-deviations.md#a-result-schemas-descriptions-state-the-contract) |
| `wiring_critic_spec_twice` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[wiring_critic_spec_twice]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [repo docs root](../engine-deviations.md#the-walk-seeds-repo_documents-through-the-reader), [result schemas](../engine-deviations.md#a-result-schemas-descriptions-state-the-contract) |
| `wiring_critic_both_once` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[wiring_critic_both_once]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [repo docs root](../engine-deviations.md#the-walk-seeds-repo_documents-through-the-reader), [result schemas](../engine-deviations.md#a-result-schemas-descriptions-state-the-contract) |
| `wiring_ignored_documents` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[wiring_ignored_documents]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [repo docs root](../engine-deviations.md#the-walk-seeds-repo_documents-through-the-reader), [result schemas](../engine-deviations.md#a-result-schemas-descriptions-state-the-contract) |
| `wiring_usage_limit_far` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[wiring_usage_limit_far]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [repo docs root](../engine-deviations.md#the-walk-seeds-repo_documents-through-the-reader), [result schemas](../engine-deviations.md#a-result-schemas-descriptions-state-the-contract) |
| `wiring_usage_limit_waited` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[wiring_usage_limit_waited]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [repo docs root](../engine-deviations.md#the-walk-seeds-repo_documents-through-the-reader), [result schemas](../engine-deviations.md#a-result-schemas-descriptions-state-the-contract) |
| `story_blocked_refused` | left | | card 03.5.9.4, milestone, story and parallel |
| `story_two_in_sequence` | left | | card 03.5.9.4, milestone, story and parallel |
| `story_detached_pause_resume` | left | | card 03.5.9.6, live, detached and signals |
| `feed_snapshot_race` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[feed_snapshot_race]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [hello version](../engine-deviations.md#the-followers-hello-carries-unlits-version-under-the-key-am) |
| `feed_cursor_above_head` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[feed_cursor_above_head]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [hello version](../engine-deviations.md#the-followers-hello-carries-unlits-version-under-the-key-am) |
| `feed_cursor_at_head` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[feed_cursor_at_head]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [hello version](../engine-deviations.md#the-followers-hello-carries-unlits-version-under-the-key-am) |
| `feed_replaced_larger` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[feed_replaced_larger]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [hello version](../engine-deviations.md#the-followers-hello-carries-unlits-version-under-the-key-am), [runs.db](../engine-deviations.md#the-run-database-is-runsdb) |
| `feed_replaced_smaller` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[feed_replaced_smaller]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [hello version](../engine-deviations.md#the-followers-hello-carries-unlits-version-under-the-key-am), [runs.db](../engine-deviations.md#the-run-database-is-runsdb) |
| `feed_from_now` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[feed_from_now]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [hello version](../engine-deviations.md#the-followers-hello-carries-unlits-version-under-the-key-am) |
| `feed_refusals` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[feed_refusals]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t) |
| `feed_since_seq_resume` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[feed_since_seq_resume]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [hello version](../engine-deviations.md#the-followers-hello-carries-unlits-version-under-the-key-am) |
| `milestone_review_fail_relaunch` | left | | card 03.5.9.4, milestone, story and parallel |
| `milestone_card_killed_in_plan` | left | | card 03.5.9.4, milestone, story and parallel |
| `milestone_parked_continues` | left | | card 03.5.9.4, milestone, story and parallel |
| `resume_killed_milestone` | left | | card 03.5.9.4, milestone, story and parallel |
| `parallel_two_lanes` | left | | card 03.5.9.4, milestone, story and parallel |
| `parallel_one_lane` | left | | card 03.5.9.4, milestone, story and parallel |
| `parallel_relaunch_after_escalation` | left | | card 03.5.9.4, milestone, story and parallel |
| `board_two_independent` | left | | card 03.5.9.5, board |
| `board_blocked_pair` | left | | card 03.5.9.5, board |
| `board_escalated_blocks_dependent` | left | | card 03.5.9.5, board |
| `board_one_slot` | left | | card 03.5.9.5, board |
| `board_claim_refused` | left | | card 03.5.9.5, board |
| `board_two_blockers_refused` | left | | card 03.5.9.5, board |
| `board_stacks_on_blocker` | left | | card 03.5.9.5, board |
| `board_three_chain` | left | | card 03.5.9.5, board |
| `board_relaunch_stacks` | left | | card 03.5.9.5, board |
| `board_down_comments` | left | | card 03.5.9.5, board |
| `integrate_clean` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[integrate_clean]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t) |
| `integrate_conflict_resolved` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[integrate_conflict_resolved]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t) |
| `integrate_red_suite` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[integrate_red_suite]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t) |
| `detached_milestone` | left | | card 03.5.9.6, live, detached and signals |
| `detached_board` | left | | card 03.5.9.5, board |
| `detached_milestone_pause_resume` | left | | card 03.5.9.6, live, detached and signals |
| `detached_board_pause_resume` | left | | card 03.5.9.5, board |
| `live_pause_resume` | left | | card 03.5.9.6, live, detached and signals |
| `live_cancel_relaunch` | left | | card 03.5.9.6, live, detached and signals |
| `live_reset_relaunch` | left | | card 03.5.9.6, live, detached and signals |
| `signals_unisolated_detached` | left | | card 03.5.9.6, live, detached and signals |
| `signals_bwrap_foreground` | left | | card 03.5.9.6, live, detached and signals |
| `signals_bwrap_detached` | left | | card 03.5.9.6, live, detached and signals |
| `timeout_killed_and_resumed` | left | | card 03.5.9.6, live, detached and signals |
| `multi_repo_dir_refused` | left | | card 03.5.9.7, multi-process and store |
| `multi_claimed_card_refused` | left | | card 03.5.9.7, multi-process and store |
| `multi_two_prefixes` | left | | card 03.5.9.7, multi-process and store |
| `multi_prefix_in_use_refused` | left | | card 03.5.9.7, multi-process and store |
| `multi_resume_takes_over` | left | | card 03.5.9.7, multi-process and store |
| `store_two_processes_in_order` | left | | card 03.5.9.7, multi-process and store |
| `store_busy_exit_3` | left | | card 03.5.9.7, multi-process and store |
| `contract_am` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[contract_am]` | [help text](../engine-deviations.md#help-and-usage-text-is-unlits-own) |
| `contract_run` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[contract_run]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [refusals name unlit](../engine-deviations.md#every-refusal-names-the-unlit-command), [board error argv](../engine-deviations.md#boarderror-carries-no-argv-and-no-exit_code), [board init](../engine-deviations.md#the-boards-no-project-refusal-names-unlit-init), [help text](../engine-deviations.md#help-and-usage-text-is-unlits-own), [usage width](../engine-deviations.md#help-and-usage-text-is-unlits-own); `unlit` fix: `--isolation`'s usage error names its choices without `Value error, ` |
| `contract_status` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[contract_status]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [refusals name unlit](../engine-deviations.md#every-refusal-names-the-unlit-command), [help text](../engine-deviations.md#help-and-usage-text-is-unlits-own); `unlit` fix: the usage line shows `[RUN_ID]` once |
| `contract_runs` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[contract_runs]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [refusals name unlit](../engine-deviations.md#every-refusal-names-the-unlit-command), [help text](../engine-deviations.md#help-and-usage-text-is-unlits-own) |
| `contract_events` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[contract_events]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [refusals name unlit](../engine-deviations.md#every-refusal-names-the-unlit-command), [help text](../engine-deviations.md#help-and-usage-text-is-unlits-own) |
| `contract_logs` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[contract_logs]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [refusals name unlit](../engine-deviations.md#every-refusal-names-the-unlit-command), [help text](../engine-deviations.md#help-and-usage-text-is-unlits-own) |
| `contract_watch` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[contract_watch]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [refusals name unlit](../engine-deviations.md#every-refusal-names-the-unlit-command), [help text](../engine-deviations.md#help-and-usage-text-is-unlits-own); `unlit` fixes: `--since-seq abc` is `'abc' is not a valid int.`, and the usage line shows `[RUN_ID]` once |
| `contract_backup` | left | | card 03.5.9.2, the recording holds the backup's size unmasked, and `unlit`'s differs with the length of the replay's temporary folder, so `test_a_scenario_whose_form_is_left_still_passes_its_checks[contract_backup]` runs its own checks against `unlit` |
| `contract_resume` | left | | card 03.5.9.2, run L reuses K's validated plan and skips spec to mark_validated, as the [plan check](../engine-deviations.md#the-plan-check-looks-in-the-worktree-the-plan-phase-writes-to) deviation decides; no rewrite of the recording expresses that run, so `test_a_scenario_whose_form_is_left_still_passes_its_checks[contract_resume]` runs its own checks against `unlit` (with the `--isolation` fix) |
| `contract_pause` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[contract_pause]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [refusals name unlit](../engine-deviations.md#every-refusal-names-the-unlit-command), [help text](../engine-deviations.md#help-and-usage-text-is-unlits-own) |
| `contract_cancel` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[contract_cancel]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [refusals name unlit](../engine-deviations.md#every-refusal-names-the-unlit-command), [help text](../engine-deviations.md#help-and-usage-text-is-unlits-own) |
| `contract_reset` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[contract_reset]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [refusals name unlit](../engine-deviations.md#every-refusal-names-the-unlit-command), [help text](../engine-deviations.md#help-and-usage-text-is-unlits-own) |
