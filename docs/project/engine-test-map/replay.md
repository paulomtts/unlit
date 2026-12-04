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

None: the replays of this card show no difference that a mask hid.

## Scenarios

| scenario | verdict | `unlit` test | note |
|---|---|---|---|
| `one_card_run` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[one_card_run]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [repo docs root](../engine-deviations.md#the-walk-seeds-repo_documents-through-the-reader), [result schemas](../engine-deviations.md#a-result-schemas-descriptions-state-the-contract) |
| `wiring_card_run` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[wiring_card_run]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [repo docs root](../engine-deviations.md#the-walk-seeds-repo_documents-through-the-reader), [result schemas](../engine-deviations.md#a-result-schemas-descriptions-state-the-contract) |
| `wiring_critic_spec_once` | left | | card 03.5.9.3, one-card, wiring and integrate |
| `wiring_critic_plan_once` | left | | card 03.5.9.3, one-card, wiring and integrate |
| `wiring_critic_spec_twice` | left | | card 03.5.9.3, one-card, wiring and integrate |
| `wiring_critic_both_once` | left | | card 03.5.9.3, one-card, wiring and integrate |
| `wiring_ignored_documents` | left | | card 03.5.9.3, one-card, wiring and integrate |
| `wiring_usage_limit_far` | left | | card 03.5.9.3, one-card, wiring and integrate |
| `wiring_usage_limit_waited` | left | | card 03.5.9.3, one-card, wiring and integrate |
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
| `integrate_clean` | left | | card 03.5.9.3, one-card, wiring and integrate |
| `integrate_conflict_resolved` | left | | card 03.5.9.3, one-card, wiring and integrate |
| `integrate_red_suite` | left | | card 03.5.9.3, one-card, wiring and integrate |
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
| `contract_am` | left | | card 03.5.9.2, contract and feed |
| `contract_run` | left | | card 03.5.9.2, contract and feed |
| `contract_status` | left | | card 03.5.9.2, contract and feed |
| `contract_runs` | left | | card 03.5.9.2, contract and feed |
| `contract_events` | left | | card 03.5.9.2, contract and feed |
| `contract_logs` | left | | card 03.5.9.2, contract and feed |
| `contract_watch` | left | | card 03.5.9.2, contract and feed |
| `contract_backup` | left | | card 03.5.9.2, contract and feed |
| `contract_resume` | left | | card 03.5.9.2, contract and feed |
| `contract_pause` | left | | card 03.5.9.2, contract and feed |
| `contract_cancel` | left | | card 03.5.9.2, contract and feed |
| `contract_reset` | left | | card 03.5.9.2, contract and feed |
