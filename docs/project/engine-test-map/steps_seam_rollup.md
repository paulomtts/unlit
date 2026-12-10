# Seam map: the `rollup` cases of the steps recording

Source: card `6cd37fc7`; the steps' seam recording, `tests/scenario/recordings/seams/steps.json`, made by `am` at
`74cc2a0` (format 1, seam `steps`). This page has no `am` test rows: one row per `rollup` case, in the recording's
order.

The 13 cases whose `do` list holds only `stored_status` and `rollup_status` calls are replayed against the pure rule:
each call with its recorded `args` (`{"$iter": [...]}` handed over as an iterator), each answer the recorded one. The
24 cases that open a board are replayed against `RollupService` over the real board of a new wired program, their `do`
list in order: `board` registers a project at `<sandbox>/replay/<case id>/b` with `unlit init`; `card` adds a card under
its named parent and blockers with `unlit add`; `brd update --status` sets a status before the call with `unlit update`; `call` runs `set_status` and keeps
its outcome, going on after an error; `holding` runs its inner list inside the board's write lock on the same thread.
Every outcome equals the recorded one with `<card:X>` as the id of the card named `X`. A raised case compares the
type, `attributes.message` and `attributes.error_type`, and `str(error)` equals `attributes.message` (the deviation
`BoardError` carries no `argv` and no `exit_code`, see [engine-deviations.md](../engine-deviations.md)); `argv` and
`exit_code` are not compared. `observed.board` compares each named card's status as `show` answers it, `blocked`
derived; `observed.locks_free` holds when the real project lock `board` of that folder is free after the list; `observed.finished` holds one `true`
per `holding` block that completed.

## Findings

1. The recorded lock was a real `flock` taken by `brd`'s caller; the replay runs against the real board's project lock
   in this process, so it proves the walk holds the board's lock, makes every call under it and releases it. That the wired
   board's lock keeps another process out is proved on the adapter over the real board module by the lock tests of
   `tests/acceptance/test_workflow_board.py` ([test_board.md](test_board.md)). Closed by card `3f7d3404`.

## Tests

Abbreviations: `L` is `tests/modules/workflow/application/logic/test_rollup_replay.py`; `S` is
`tests/modules/workflow/application/services/test_rollup_replay.py`.

`S::test_every_recorded_case_is_replayed` fails the gate when the recording's cases change: 37 `rollup` cases, 37
unique ids, 13 pure and 24 with a board.

| case | verdict | `unlit` test | note |
|---|---|---|---|
| `rollup.set_status_really_changes_the_card_on_the_board` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.set_status_really_changes_the_card_on_the_board]` | |
| `rollup.a_second_identical_call_is_a_harmless_no_op` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.a_second_identical_call_is_a_harmless_no_op]` | |
| `rollup.a_later_call_with_a_different_status_overwrites` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.a_later_call_with_a_different_status_overwrites]` | |
| `rollup.a_nonexistent_card_raises_board_error` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.a_nonexistent_card_raises_board_error]` | deviation: `str(error)` is the bare message |
| `rollup.an_empty_card_id_raises_board_error` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.an_empty_card_id_raises_board_error]` | deviation: `str(error)` is the bare message |
| `rollup.the_first_subtask_going_in_progress_starts_story_and_milestone` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.the_first_subtask_going_in_progress_starts_story_and_milestone]` | |
| `rollup.the_last_subtask_going_done_marks_story_and_milestone_done` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.the_last_subtask_going_done_marks_story_and_milestone_done]` | |
| `rollup.a_stale_grandparent_is_repaired_past_a_correct_parent` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.a_stale_grandparent_is_repaired_past_a_correct_parent]` | |
| `rollup.a_card_with_no_parent_rolls_nothing_up` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.a_card_with_no_parent_rolls_nothing_up]` | |
| `rollup.a_blocked_sibling_counts_as_todo_when_rolling_up` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.a_blocked_sibling_counts_as_todo_when_rolling_up]` | |
| `rollup.a_parent_reported_blocked_is_not_rewritten_to_todo` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.a_parent_reported_blocked_is_not_rewritten_to_todo]` | |
| `rollup.the_walk_is_capped_at_sixteen_ancestors` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.the_walk_is_capped_at_sixteen_ancestors]` | deviation: the depth error carries no `argv` |
| `rollup.the_whole_rollup_walk_runs_under_the_board_lock` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.the_whole_rollup_walk_runs_under_the_board_lock]` | against the real board's lock in this process (Finding 1) |
| `rollup.the_card_write_and_whole_walk_are_one_critical_section` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.the_card_write_and_whole_walk_are_one_critical_section]` | against the real board's lock in this process (Finding 1) |
| `rollup.a_failed_rollup_releases_the_board_lock` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.a_failed_rollup_releases_the_board_lock]` | against the real board's lock in this process (Finding 1); deviation: both errors' `str` is the bare message |
| `rollup.rollup_reenters_a_board_lock_its_own_thread_already_holds` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.rollup_reenters_a_board_lock_its_own_thread_already_holds]` | against the real board's lock in this process (Finding 1) |
| `rollup.a_nested_rollup_walk_runs_every_brd_call_under_one_flock` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.a_nested_rollup_walk_runs_every_brd_call_under_one_flock]` | against the real board's lock in this process (Finding 1) |
| `rollup.stored_status_flattens_blocked_to_todo` | replayed | `L::test_each_pure_rollup_call_answers_what_am_recorded[rollup.stored_status_flattens_blocked_to_todo]` | |
| `rollup.rollup_status_is_none_without_children` | replayed | `L::test_each_pure_rollup_call_answers_what_am_recorded[rollup.rollup_status_is_none_without_children]` | |
| `rollup.rollup_status_is_todo_when_every_child_is_todo` | replayed | `L::test_each_pure_rollup_call_answers_what_am_recorded[rollup.rollup_status_is_todo_when_every_child_is_todo]` | |
| `rollup.rollup_status_counts_blocked_children_as_todo` | replayed | `L::test_each_pure_rollup_call_answers_what_am_recorded[rollup.rollup_status_counts_blocked_children_as_todo]` | |
| `rollup.rollup_status_is_done_when_every_child_is_done` | replayed | `L::test_each_pure_rollup_call_answers_what_am_recorded[rollup.rollup_status_is_done_when_every_child_is_done]` | |
| `rollup.rollup_status_is_in_progress_by_progress_not_least_advanced` | replayed | `L::test_each_pure_rollup_call_answers_what_am_recorded[rollup.rollup_status_is_in_progress_by_progress_not_least_advanced]` | |
| `rollup.rollup_status_accepts_a_generator` | replayed | `L::test_each_pure_rollup_call_answers_what_am_recorded[rollup.rollup_status_accepts_a_generator]` | `{"$iter": [...]}` is handed over as an iterator |
| `rollup.rollup_status_counts_merged_children_as_done` | replayed | `L::test_each_pure_rollup_call_answers_what_am_recorded[rollup.rollup_status_counts_merged_children_as_done]` | |
| `rollup.rollup_status_ignores_out_of_play_children_canceled` | replayed | `L::test_each_pure_rollup_call_answers_what_am_recorded[rollup.rollup_status_ignores_out_of_play_children_canceled]` | |
| `rollup.rollup_status_ignores_out_of_play_children_archived` | replayed | `L::test_each_pure_rollup_call_answers_what_am_recorded[rollup.rollup_status_ignores_out_of_play_children_archived]` | |
| `rollup.rollup_status_ignores_out_of_play_children_CANCELED` | replayed | `L::test_each_pure_rollup_call_answers_what_am_recorded[rollup.rollup_status_ignores_out_of_play_children_CANCELED]` | |
| `rollup.rollup_status_writes_nothing_when_every_child_is_out_of_play_canceled` | replayed | `L::test_each_pure_rollup_call_answers_what_am_recorded[rollup.rollup_status_writes_nothing_when_every_child_is_out_of_play_canceled]` | |
| `rollup.rollup_status_writes_nothing_when_every_child_is_out_of_play_archived` | replayed | `L::test_each_pure_rollup_call_answers_what_am_recorded[rollup.rollup_status_writes_nothing_when_every_child_is_out_of_play_archived]` | |
| `rollup.set_status_never_overwrites_a_terminal_card_merged` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.set_status_never_overwrites_a_terminal_card_merged]` | |
| `rollup.set_status_never_overwrites_a_terminal_card_canceled` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.set_status_never_overwrites_a_terminal_card_canceled]` | |
| `rollup.set_status_never_overwrites_a_terminal_card_archived` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.set_status_never_overwrites_a_terminal_card_archived]` | |
| `rollup.rollup_never_overwrites_a_terminal_parent_merged` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.rollup_never_overwrites_a_terminal_parent_merged]` | |
| `rollup.rollup_never_overwrites_a_terminal_parent_canceled` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.rollup_never_overwrites_a_terminal_parent_canceled]` | |
| `rollup.rollup_never_overwrites_a_terminal_parent_archived` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.rollup_never_overwrites_a_terminal_parent_archived]` | |
| `rollup.rollup_skips_canceled_siblings_and_treats_merged_as_done` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.rollup_skips_canceled_siblings_and_treats_merged_as_done]` | |
