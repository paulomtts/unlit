# Test map: `am` `tests/test_fake_board.py`

Source: `am` at `74cc2a0`, `tests/test_fake_board.py` (33 test functions). Card `6cd37fc7`.

`am`'s `FakeBoard` sat under the real `board.py` in place of the `brd` command: it answered an argv with a
`CompletedProcess` holding `brd`'s JSON envelope. No fake stands in for `BoardPort`: its cases run on the real board,
through `BoardModuleBoard` in a wired program (`A`), which answers the records `Card`, `CardNode` and `BoardComment`.
It has no argv, no envelope and no payload keys, and the tests of those are `left`.

## Findings

1. The cases run on the real board itself, over the wired adapter (`A`; [test_board.md](test_board.md), `## The contract
   on the real board`): no port test proves the fake any more, and what only a fake could show is dropped. Closed by
   card `f910f5f1`.
2. The fake stored any status but `blocked` and answered `blocked_by` in insertion order, where the board refuses a
   status outside `todo`, `in_progress`, `done`, `merged`, `canceled` and `archived` (matched exactly) and answers
   `blocked_by` ascending by id. The fake is gone, and the board's own rule is pinned by
   `A::test_the_real_board_refuses[set_status to a status outside the board's vocabulary]` and
   `A::test_the_real_board[blocked_by lists the ids ascending]`. Closed by card `3f7d3404`.

## Tests

Abbreviations: `A` is `tests/acceptance/test_workflow_board.py`; `BR` is
`tests/modules/board/adapters/test_db_card_repo.py`; `RS` is
`tests/modules/workflow/application/services/test_rollup.py`; `D` is `tests/modules/workflow/domain/test_board.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_the_fixture_installs_the_fake_as_board_run_brd:17` | left | | the fake is handed to the code that uses it, never installed under a command |
| `test_fake_board_answers_a_real_completed_process:21` | left | | no argv and no `CompletedProcess`: the fake answers records |
| `test_show_through_fake_board_returns_the_seeded_card:35` | reshaped | `A::test_the_real_board[show returns the seeded card]` | the whole `Card` is compared |
| `test_show_answers_brds_card_detail_shape:55` | left | | `brd`'s card-detail payload keys; the record is `Card`, proved by `D::test_a_card_with_only_its_id_title_and_status_takes_the_defaults` |
| `test_tree_through_fake_board_nests_children_in_creation_order:83` | reshaped | `A::test_the_real_board[tree nests children in creation order]` | |
| `test_tree_nodes_carry_brds_node_keys_and_no_parent_id:98` | reshaped | `A::test_the_real_board[a tree node carries no parent id]`, `D::test_a_node_ignores_a_parent_id_and_validates_its_children` | the node's keys are the record's |
| `test_roots_through_fake_board_lists_every_top_level_card:111` | reshaped | `A::test_the_real_board[roots lists every top-level card with its children]` | |
| `test_roots_of_an_empty_fake_board_is_an_empty_list:123` | reshaped | `A::test_the_real_board[roots of an empty board is empty]` | |
| `test_children_are_ordered_by_created_at_not_insertion:127` | reshaped | `BR::test_children_come_back_oldest_first_and_a_grandchild_is_not_a_child` | the board's own order, proved where the rows' dates are chosen |
| `test_blocked_status_is_derived_like_brd:141` | reshaped | `A::test_the_real_board[a card behind an unfinished blocker reads blocked]`, `A::test_the_real_board[a card under a blocked parent reads blocked]`, `A::test_the_real_board[a card behind a finished blocker reads todo]`, `A::test_the_real_board[show keeps the blocked_by ids]`, `A::test_the_real_board[the tree shows the derived status]` | |
| `test_show_of_an_unknown_card_raises_brds_card_not_found:156` | reshaped | `A::test_the_real_board_refuses[show of an unknown card]` | no `exit_code` and no `argv` |
| `test_tree_of_an_unknown_card_raises_brds_card_not_found:165` | reshaped | `A::test_the_real_board_refuses[tree of an unknown card]` | |
| `test_an_unrecognised_argv_fails_loudly:186` | left | | no argv: the fake is called through the port's methods |
| `test_seeding_under_an_unknown_parent_fails_loudly:191` | reshaped | `tests/modules/workflow/application/test_wired.py::test_a_card_the_board_cannot_hold_is_refused[a parent given later]` | `wired` refuses what it cannot put on the real board |
| `test_seeding_a_description_with_a_link_fails_loudly:196` | left | | the records carry no refs, so a seeded link cannot be misread |
| `test_set_status_is_recorded_and_visible_to_a_later_show:202` | reshaped | `A::test_the_real_board_records_writes[set_status is recorded and seen by a later show]` | |
| `test_set_status_answers_brds_card_detail_and_moves_updated_at:213` | reshaped | `A::test_the_real_board_records_writes[set_status answers the card as it is after the write]` | the contract's record has no `updated_at`, so nothing moves |
| `test_set_status_twice_succeeds_and_records_both:229` | reshaped | `A::test_the_real_board_records_writes[set_status to the same value twice succeeds twice and is recorded twice]` | |
| `test_comment_add_is_recorded_and_listed_oldest_first:240` | reshaped | `A::test_comment_add_returns_a_new_id_and_lists_after_seeded_comments` | the default author is `unlit` |
| `test_comment_add_answers_brds_comment_object:258` | reshaped | `A::test_comment_add_returns_a_new_id_and_lists_after_seeded_comments` | the port answers the new id, a `str`; `brd`'s comment object is not in the contract |
| `test_writes_are_recorded_in_call_order_across_kinds:268` | reshaped | `A::test_writes_are_kept_in_call_order_across_kinds` | |
| `test_a_comment_added_after_seeded_comments_lists_last:283` | reshaped | `A::test_comment_add_returns_a_new_id_and_lists_after_seeded_comments` | |
| `test_a_comment_body_reaches_the_fake_byte_for_byte:295` | reshaped | `A::test_a_comment_body_reaches_the_real_board_byte_for_byte` | |
| `test_comment_list_of_a_card_with_no_comments_is_empty:304` | reshaped | `A::test_the_real_board[comment_list of a card with no comments is empty]` | |
| `test_an_unknown_card_raises_board_error_with_brds_error_type:324` | reshaped | `A::test_the_real_board_refuses[set_status of an unknown card]`, `A::test_the_real_board_refuses[comment_add on an unknown card]`, `A::test_the_real_board_refuses[comment_list of an unknown card]` | no `exit_code` |
| `test_an_empty_comment_body_is_rejected_and_not_recorded:336` | reshaped | `A::test_the_real_board_refuses[an empty comment body]`, `A::test_the_real_board_refuses[a whitespace-only comment body]`, `A::test_a_refused_write_changes_nothing` | |
| `test_set_status_blocked_is_refused_like_brd:349` | reshaped | `A::test_the_real_board_refuses[set_status to blocked]`, `A::test_a_refused_write_changes_nothing` | the whole message is asserted |
| `test_a_comment_body_with_a_link_is_recorded_without_indexing:361` | reshaped | `A::test_a_comment_body_reaches_the_real_board_byte_for_byte` | the body carries a `[[link]]` |
| `test_a_write_argv_board_py_never_builds_fails_loudly:387` | left | | no argv |
| `test_seeding_a_stored_blocked_status_fails_loudly:392` | reshaped | `tests/modules/workflow/application/test_wired.py::test_a_card_the_board_cannot_hold_is_refused[a blocked status]` | |
| `test_seeding_a_duplicate_card_id_fails_loudly:399` | reshaped | `tests/modules/workflow/application/test_wired.py::test_a_card_the_board_cannot_hold_is_refused[an id given twice]` | |
| `test_seeding_an_invalid_comment_fails_loudly:415` | reshaped | `A::test_the_real_board_refuses[comment_add on an unknown card]`, `A::test_the_real_board_refuses[a whitespace-only comment body]` | a comment is seeded by the board's own `comment_add`; its `link` row is left, as `:196` |
| `test_a_parent_blocked_by_its_own_child_resolves_like_brd:422` | reshaped | `A::test_the_real_board[a parent blocked by its own child reads blocked]`, `A::test_the_real_board[a child under a parent blocked by it reads blocked]` | |

## Added

| verdict | `unlit` test | note |
|---|---|---|
| added | `A::test_the_real_board[a stored status other than todo is kept behind an unfinished blocker]` | |
| added | `A::test_the_real_board_refuses[show of an empty card id]` | the message ends in `id ` |
| added | `A::test_the_real_board_refuses[set_status of an unknown card to blocked is refused for the card first]` | |
| added | `A::test_the_real_board_refuses[comment_add of an empty body on an unknown card is refused for the card first]` | |
| added | `A::test_the_real_board_records_writes[set_status stores a status of the board's vocabulary]` | |
| added | `A::test_the_real_board_records_writes[set_status to todo behind an unfinished blocker answers blocked]` | |
| added | `A::test_the_default_comment_author_is_unlit` | |
| added | `A::test_the_write_lock_is_reentrant_and_set_status_inside_it_does_not_wait_on_itself` | |
| added | `A::test_the_lock_is_free_after_a_board_error_inside_it` | |
| added | `RS::test_the_lock_is_taken_for_the_repo_dir_given` | |
| added | `RS::test_a_lock_error_propagates_before_any_board_call` | |
| added | `A::test_the_real_board[blocked_by lists the ids ascending]` | Finding 2 |
| added | `A::test_the_real_board_refuses[set_status to a status outside the board's vocabulary]` | Finding 2 |
| added | `A::test_the_real_board_refuses[set_status to a status of the vocabulary in another case]` | Finding 2; `MERGED` |
