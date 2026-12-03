# Test map: `am` `tests/test_fake_board.py`

Source: `am` at `74cc2a0`, `tests/test_fake_board.py` (33 test functions). Card `6cd37fc7`.

`am`'s `FakeBoard` sat under the real `board.py` in place of the `brd` command: it answered an argv with a
`CompletedProcess` holding `brd`'s JSON envelope. `FakeBoardPort` (`tests/fakes/fake_board_port.py`) stands in for
`BoardPort` itself and answers the records `Card`, `CardNode` and `BoardComment`: it has no argv, no envelope and no
payload keys, and the tests of those are `left`.

## Findings

1. The fake is held to the real board case by case: every case of `P`'s tables that the real board can be seeded for
   runs again under the same id over the wired adapter in `tests/acceptance/test_workflow_board.py`, and the cases
   that run on one board only say why ([test_board.md](test_board.md), `## One contract, two boards`). Closed by card
   `3f7d3404`.
2. The fake stored any status but `blocked` and answered `blocked_by` in insertion order, where the board refuses a
   status outside `todo`, `in_progress`, `done`, `merged`, `canceled` and `archived` (matched exactly) and answers
   `blocked_by` ascending by id. The fake now does both, pinned by
   `P::test_the_fake_refuses[set_status to a status outside the board's vocabulary]` and
   `P::test_the_fake[blocked_by lists the ids ascending]`. Closed by card `3f7d3404`.

## Tests

Abbreviations: `P` is `tests/modules/workflow/application/ports/test_board.py`; `D` is
`tests/modules/workflow/domain/test_board.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_the_fixture_installs_the_fake_as_board_run_brd:17` | left | | the fake is handed to the code that uses it, never installed under a command |
| `test_fake_board_answers_a_real_completed_process:21` | left | | no argv and no `CompletedProcess`: the fake answers records |
| `test_show_through_fake_board_returns_the_seeded_card:35` | reshaped | `P::test_the_fake[show returns the seeded card]` | the whole `Card` is compared |
| `test_show_answers_brds_card_detail_shape:55` | left | | `brd`'s card-detail payload keys; the record is `Card`, proved by `D::test_a_card_with_only_its_id_title_and_status_takes_the_defaults` |
| `test_tree_through_fake_board_nests_children_in_creation_order:83` | reshaped | `P::test_the_fake[tree nests children in creation order]` | |
| `test_tree_nodes_carry_brds_node_keys_and_no_parent_id:98` | reshaped | `P::test_the_fake[a tree node carries no parent id]`, `D::test_a_node_ignores_a_parent_id_and_validates_its_children` | the node's keys are the record's |
| `test_roots_through_fake_board_lists_every_top_level_card:111` | reshaped | `P::test_the_fake[roots lists every top-level card with its children]` | |
| `test_roots_of_an_empty_fake_board_is_an_empty_list:123` | reshaped | `P::test_the_fake[roots of an empty board is empty]` | |
| `test_children_are_ordered_by_created_at_not_insertion:127` | reshaped | `P::test_the_fake[children are ordered by created_at, not insertion]` | |
| `test_blocked_status_is_derived_like_brd:141` | reshaped | `P::test_the_fake[a card behind an unfinished blocker reads blocked]`, `P::test_the_fake[a card under a blocked parent reads blocked]`, `P::test_the_fake[a card behind a finished blocker reads todo]`, `P::test_the_fake[show keeps the blocked_by ids]`, `P::test_the_fake[the tree shows the derived status]` | |
| `test_show_of_an_unknown_card_raises_brds_card_not_found:156` | reshaped | `P::test_the_fake_refuses[show of an unknown card]` | no `exit_code` and no `argv` |
| `test_tree_of_an_unknown_card_raises_brds_card_not_found:165` | reshaped | `P::test_the_fake_refuses[tree of an unknown card]` | |
| `test_an_unrecognised_argv_fails_loudly:186` | left | | no argv: the fake is called through the port's methods |
| `test_seeding_under_an_unknown_parent_fails_loudly:191` | reshaped | `P::test_seeding_refuses[a card under an unknown parent]` | |
| `test_seeding_a_description_with_a_link_fails_loudly:196` | left | | the records carry no refs, so a seeded link cannot be misread |
| `test_set_status_is_recorded_and_visible_to_a_later_show:202` | reshaped | `P::test_the_fake_records_writes[set_status is recorded and seen by a later show]` | |
| `test_set_status_answers_brds_card_detail_and_moves_updated_at:213` | reshaped | `P::test_the_fake_records_writes[set_status answers the card as it is after the write]` | the contract's record has no `updated_at`, so nothing moves; `created_at` is kept |
| `test_set_status_twice_succeeds_and_records_both:229` | reshaped | `P::test_the_fake_records_writes[set_status to the same value twice succeeds twice and is recorded twice]` | |
| `test_comment_add_is_recorded_and_listed_oldest_first:240` | reshaped | `P::test_comment_add_returns_a_new_id_and_lists_after_seeded_comments` | the default author is `unlit` |
| `test_comment_add_answers_brds_comment_object:258` | reshaped | `P::test_comment_add_returns_a_new_id_and_lists_after_seeded_comments` | the port answers the new id, a `str`; `brd`'s comment object is not in the contract |
| `test_writes_are_recorded_in_call_order_across_kinds:268` | reshaped | `P::test_writes_are_kept_in_call_order_across_kinds` | |
| `test_a_comment_added_after_seeded_comments_lists_last:283` | reshaped | `P::test_comment_add_returns_a_new_id_and_lists_after_seeded_comments` | the seeded comment is dated after the fake's clock |
| `test_a_comment_body_reaches_the_fake_byte_for_byte:295` | reshaped | `P::test_a_comment_body_reaches_the_fake_byte_for_byte` | |
| `test_comment_list_of_a_card_with_no_comments_is_empty:304` | reshaped | `P::test_the_fake[comment_list of a card with no comments is empty]` | |
| `test_an_unknown_card_raises_board_error_with_brds_error_type:324` | reshaped | `P::test_the_fake_refuses[set_status of an unknown card]`, `P::test_the_fake_refuses[comment_add on an unknown card]`, `P::test_the_fake_refuses[comment_list of an unknown card]` | no `exit_code` |
| `test_an_empty_comment_body_is_rejected_and_not_recorded:336` | reshaped | `P::test_the_fake_refuses[an empty comment body]`, `P::test_the_fake_refuses[a whitespace-only comment body]`, `P::test_a_refused_write_changes_nothing` | |
| `test_set_status_blocked_is_refused_like_brd:349` | reshaped | `P::test_the_fake_refuses[set_status to blocked]`, `P::test_a_refused_write_changes_nothing` | the whole message is asserted |
| `test_a_comment_body_with_a_link_is_recorded_without_indexing:361` | reshaped | `P::test_a_comment_body_reaches_the_fake_byte_for_byte` | the body carries a `[[link]]` |
| `test_a_write_argv_board_py_never_builds_fails_loudly:387` | left | | no argv |
| `test_seeding_a_stored_blocked_status_fails_loudly:392` | reshaped | `P::test_seeding_refuses[a stored blocked status]` | |
| `test_seeding_a_duplicate_card_id_fails_loudly:399` | reshaped | `P::test_seeding_refuses[a duplicate card id]` | the first card is kept |
| `test_seeding_an_invalid_comment_fails_loudly:415` | reshaped | `P::test_seeding_refuses[a comment on an unknown card]`, `P::test_seeding_refuses[a blank comment body]` | its `link` row is left, as `:196` |
| `test_a_parent_blocked_by_its_own_child_resolves_like_brd:422` | reshaped | `P::test_the_fake[a parent blocked by its own child reads blocked]`, `P::test_the_fake[a child under a parent blocked by it reads blocked]` | seeded with `FakeBoardPort.block` |

## Added

| verdict | `unlit` test | note |
|---|---|---|
| added | `P::test_the_fake[a blocker not on the board holds the card back]` | the board's rule: an unknown blocker blocks |
| added | `P::test_the_fake[a stored status other than todo is kept behind an unfinished blocker]` | |
| added | `P::test_the_fake_refuses[show of an empty card id]` | the message ends in `id ` |
| added | `P::test_the_fake_refuses[set_status of an unknown card to blocked is refused for the card first]` | |
| added | `P::test_the_fake_refuses[comment_add of an empty body on an unknown card is refused for the card first]` | |
| added | `P::test_the_fake_records_writes[set_status stores a status of the board's vocabulary]` | |
| added | `P::test_the_fake_records_writes[set_status to todo behind an unfinished blocker answers blocked]` | |
| added | `P::test_the_default_comment_author_is_unlit` | |
| added | `P::test_seeding_is_not_recorded` | |
| added | `P::test_the_write_lock_is_reentrant_and_entered_once` | |
| added | `P::test_the_write_lock_is_free_after_an_error_inside_it` | |
| added | `P::test_the_write_lock_records_each_repo_dir` | |
| added | `P::test_a_lock_error_raises_on_entry_and_holds_nothing` | |
| added | `P::test_calls_say_whether_the_calling_thread_held_the_lock` | |
| added | `P::test_call_dirs_hold_the_repo_dir_of_every_operation` | |
| added | `P::test_the_fake[blocked_by lists the ids ascending]` | Finding 2 |
| added | `P::test_the_fake_refuses[set_status to a status outside the board's vocabulary]` | Finding 2 |
| added | `P::test_the_fake_refuses[set_status to a status of the vocabulary in another case]` | Finding 2; `MERGED` |
