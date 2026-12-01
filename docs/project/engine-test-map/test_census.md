# Test map: `am` `tests/test_census.py`

Source: `am` at `74cc2a0`, `tests/test_census.py`, which tests `src/agent_manager/census.py`. Card `18f9fc75`.

## Findings

- `am` asserted that `MilestoneNotFoundError`, `CensusOrderError`, `StoryNotFoundError` and `StoryBlockedError` are in
  `cli.HANDLED`, so a command turns them into an `ok: false` envelope (`am:tests/test_census.py:159, 294, 708, 713`).
  No command is added in this milestone, so no `unlit` test proves it; `unlit` proves only that each is a
  `ValueError`. Milestone 5 (the `run` command, design l. 175) must prove the envelope.

## Where each name went

| `am` name (`am:census.py` line) | `unlit` place | Why |
|---|---|---|
| `MilestoneNotFoundError` (100), `CensusOrderError` (205) | `unlit/modules/runs/domain/errors.py`, beside `StoryNotFoundError` | the errors the module's rules raise, each named for the module's thing; both stay direct `ValueError` subclasses |
| `StoryMatch` (140), `SubtaskPlan` (264), `StoryPlan` (273), `Census` (284) | `unlit/modules/runs/domain/census.py` | values the module's rules return; frozen stdlib `dataclass`es, as in `am`; not published |
| `FINISHED_STATUSES`, `OUT_OF_PLAY_STATUSES`, `LANDED_STATUSES`, `is_finished`, `is_out_of_play`, `is_landed` (44-74) | `unlit/modules/runs/application/logic/card_status.py` | a pure rule over a card's status string; not `kernel/logic/canceled.py`, which is the run's cancel status |
| `_NUMERIC`, `_is_digit`, `_substring_hit` (40, 77-97) | `unlit/modules/runs/application/logic/title_match.py`, as the public `title_match(title, wanted)` with a private `_is_digit` and `_NUMERIC` | both `find_milestone` and `find_story` use it, and a file may not import another file's private name; no answer changes |
| `find_milestone` (104) | `unlit/modules/runs/application/logic/find_milestone.py` | one file per rule |
| `find_story`, `_has_id` (148, 156) | `unlit/modules/runs/application/logic/find_story.py` | one file per rule |
| `order_siblings` (209) | `unlit/modules/runs/application/logic/order_siblings.py` | one file per rule |
| `flatten_milestone`, `_stored_status` (293, 297) | `unlit/modules/runs/application/logic/flatten_milestone.py` | one file per rule |

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_matches_a_root_card_by_exact_id:79` | moved | `tests/modules/runs/application/logic/test_find_milestone.py::test_matches_a_root_card_by_exact_id` |  |
| `test_matches_by_case_insensitive_title_substring:83` | moved | `tests/modules/runs/application/logic/test_find_milestone.py::test_matches_by_case_insensitive_title_substring` |  |
| `test_fails_loudly_when_nothing_matches:87` | moved | `tests/modules/runs/application/logic/test_find_milestone.py::test_fails_loudly_when_nothing_matches` |  |
| `test_fails_loudly_on_ambiguity_rather_than_guessing:92` | moved | `tests/modules/runs/application/logic/test_find_milestone.py::test_fails_loudly_on_ambiguity_rather_than_guessing` |  |
| `test_exact_title_match_wins_outright_over_a_longer_title_containing_it:98` | moved | `tests/modules/runs/application/logic/test_find_milestone.py::test_exact_title_match_wins_outright_over_a_longer_title_containing_it` |  |
| `test_zero_match_message_lists_every_root_title:108` | moved | `tests/modules/runs/application/logic/test_find_milestone.py::test_zero_match_message_lists_every_root_title` |  |
| `test_zero_match_message_says_none_when_there_are_no_roots:118` | moved | `tests/modules/runs/application/logic/test_find_milestone.py::test_zero_match_message_says_none_when_there_are_no_roots` |  |
| `test_two_match_message_lists_both_matching_titles:126` | moved | `tests/modules/runs/application/logic/test_find_milestone.py::test_two_match_message_lists_both_matching_titles` |  |
| `test_needle_is_stripped_before_matching:139` | moved | `tests/modules/runs/application/logic/test_find_milestone.py::test_needle_is_stripped_before_matching` |  |
| `test_none_roots_is_treated_as_empty:144` | moved | `tests/modules/runs/application/logic/test_find_milestone.py::test_none_roots_is_treated_as_empty` |  |
| `test_exact_title_returns_first_of_duplicate_titles:150` | moved | `tests/modules/runs/application/logic/test_find_milestone.py::test_exact_title_returns_first_of_duplicate_titles` |  |
| `test_milestone_not_found_error_is_a_value_error:159` | moved | `tests/modules/runs/domain/test_errors.py::test_a_census_refusal_is_a_value_error` | the `MilestoneNotFoundError` row; the `cli.HANDLED` half is the finding |
| `test_census_imports_neither_cli_nor_subprocess:165` | left | — | its rule is now `xarch check --strict`'s: `application/logic/` may import only `runs`' `application/logic/` and `domain/` and `kernel/`, and its `uses.never` list forbids `subprocess`; the guard test `tests/architecture/test_rules.py` runs that check |
| `test_numeric_needle_does_not_resolve_via_a_longer_digit_run:185` | moved | `tests/modules/runs/application/logic/test_find_milestone.py::test_numeric_needle_does_not_resolve_via_a_longer_digit_run` | both the `int` and the `str` needle |
| `test_numeric_needle_resolves_a_card_whose_whole_digit_run_equals_it:194` | moved | `tests/modules/runs/application/logic/test_find_milestone.py::test_numeric_needle_resolves_a_card_whose_whole_digit_run_equals_it` |  |
| `test_two_does_not_resolve_milestone_twelve:200` | moved | `tests/modules/runs/application/logic/test_find_milestone.py::test_two_does_not_resolve_milestone_twelve` |  |
| `test_numeric_needle_rejects_run_extending_right:209` | moved | `tests/modules/runs/application/logic/test_find_milestone.py::test_numeric_needle_rejects_run_extending_right` |  |
| `test_numeric_guard_inspects_only_the_first_hit:215` | moved | `tests/modules/runs/application/logic/test_find_milestone.py::test_numeric_guard_inspects_only_the_first_hit` |  |
| `test_numeric_needle_still_picks_the_single_standalone_run:223` | moved | `tests/modules/runs/application/logic/test_find_milestone.py::test_numeric_needle_still_picks_the_single_standalone_run` |  |
| `test_non_numeric_needle_skips_the_digit_run_guard:229` | moved | `tests/modules/runs/application/logic/test_find_milestone.py::test_non_numeric_needle_skips_the_digit_run_guard` |  |
| `test_digit_run_guard_widens_over_ascii_digits_only:235` | moved | `tests/modules/runs/application/logic/test_find_milestone.py::test_digit_run_guard_widens_over_ascii_digits_only` |  |
| `test_chain_runs_in_dependency_order_not_creation_order:249` | moved | `tests/modules/runs/application/logic/test_order_siblings.py::test_chain_runs_in_dependency_order_not_creation_order` |  |
| `test_independent_siblings_keep_creation_order:256` | moved | `tests/modules/runs/application/logic/test_order_siblings.py::test_independent_siblings_keep_creation_order` |  |
| `test_three_card_chain_resolves_fully:262` | moved | `tests/modules/runs/application/logic/test_order_siblings.py::test_three_card_chain_resolves_fully` |  |
| `test_edge_outside_sibling_set_does_not_order_siblings:269` | moved | `tests/modules/runs/application/logic/test_order_siblings.py::test_edge_outside_sibling_set_does_not_order_siblings` |  |
| `test_empty_and_none_give_empty_list:276` | moved | `tests/modules/runs/application/logic/test_order_siblings.py::test_empty_and_none_give_empty_list` | a table: rows `[]` and `None` |
| `test_cycle_raises_could_not_be_ordered:281` | moved | `tests/modules/runs/application/logic/test_order_siblings.py::test_cycle_raises_could_not_be_ordered` |  |
| `test_census_order_error_is_a_value_error:294` | moved | `tests/modules/runs/domain/test_errors.py::test_a_census_refusal_is_a_value_error` | the `CensusOrderError` row |
| `test_returns_the_same_card_objects_and_leaves_the_input_alone:299` | moved | `tests/modules/runs/application/logic/test_order_siblings.py::test_returns_the_same_card_objects_and_leaves_the_input_alone` |  |
| `test_ready_queue_is_re_sorted_after_every_pop:310` | moved | `tests/modules/runs/application/logic/test_order_siblings.py::test_ready_queue_is_re_sorted_after_every_pop` |  |
| `test_missing_created_at_sorts_first_and_ties_break_on_id:319` | moved | `tests/modules/runs/application/logic/test_order_siblings.py::test_missing_created_at_sorts_first_and_ties_break_on_id` |  |
| `test_self_block_is_a_cycle:330` | moved | `tests/modules/runs/application/logic/test_order_siblings.py::test_self_block_is_a_cycle` |  |
| `test_duplicate_blocker_id_still_orders:340` | moved | `tests/modules/runs/application/logic/test_order_siblings.py::test_duplicate_blocker_id_still_orders` |  |
| `test_cycle_message_names_only_stuck_ids_in_input_order:346` | moved | `tests/modules/runs/application/logic/test_order_siblings.py::test_cycle_message_names_only_stuck_ids_in_input_order` |  |
| `test_flatten_produces_stories_with_ordered_subtasks:361` | moved | `tests/modules/runs/application/logic/test_flatten_milestone.py::test_flatten_produces_stories_with_ordered_subtasks` |  |
| `test_story_blocked_by_carries_ids_through:374` | moved | `tests/modules/runs/application/logic/test_flatten_milestone.py::test_story_blocked_by_carries_ids_through` |  |
| `test_derived_blocked_reads_as_todo:378` | moved | `tests/modules/runs/application/logic/test_flatten_milestone.py::test_derived_blocked_reads_as_todo` |  |
| `test_in_progress_and_done_pass_through:386` | moved | `tests/modules/runs/application/logic/test_flatten_milestone.py::test_in_progress_and_done_pass_through` |  |
| `test_flatten_builds_exactly_the_frozen_census_shape:402` | moved | `tests/modules/runs/application/logic/test_flatten_milestone.py::test_flatten_builds_exactly_the_frozen_census_shape` |  |
| `test_census_values_are_frozen:429` | moved | `tests/modules/runs/domain/test_census.py::test_census_values_are_frozen` | built directly, not through `flatten_milestone`; a table: rows `Census.milestone_title`, `StoryPlan.status`, `SubtaskPlan.title` |
| `test_stories_are_ordered_by_blocked_by_not_by_tree_order:439` | moved | `tests/modules/runs/application/logic/test_flatten_milestone.py::test_stories_are_ordered_by_blocked_by_not_by_tree_order` |  |
| `test_story_blocked_by_keeps_ids_outside_the_milestone:448` | moved | `tests/modules/runs/application/logic/test_flatten_milestone.py::test_story_blocked_by_keeps_ids_outside_the_milestone` |  |
| `test_story_blocked_by_is_a_copy_not_the_nodes_list:454` | moved | `tests/modules/runs/application/logic/test_flatten_milestone.py::test_story_blocked_by_is_a_copy_not_the_nodes_list` |  |
| `test_other_statuses_pass_through_unchanged:461` | moved | `tests/modules/runs/application/logic/test_flatten_milestone.py::test_other_statuses_pass_through_unchanged` |  |
| `test_milestone_with_no_stories_is_an_empty_census:466` | moved | `tests/modules/runs/application/logic/test_flatten_milestone.py::test_milestone_with_no_stories_is_an_empty_census` |  |
| `test_subtask_cycle_propagates_from_flatten_milestone:471` | moved | `tests/modules/runs/application/logic/test_flatten_milestone.py::test_subtask_cycle_propagates_from_flatten_milestone` |  |
| `test_story_cycle_propagates_from_flatten_milestone:491` | moved | `tests/modules/runs/application/logic/test_flatten_milestone.py::test_story_cycle_propagates_from_flatten_milestone` |  |
| `test_flatten_drops_out_of_play_stories_subtasks_and_edges_to_them:508` | moved | `tests/modules/runs/application/logic/test_flatten_milestone.py::test_flatten_drops_out_of_play_stories_subtasks_and_edges_to_them` | its 4 rows, each with an id |
| `test_flatten_keeps_a_merged_card_with_its_status:531` | moved | `tests/modules/runs/application/logic/test_flatten_milestone.py::test_flatten_keeps_a_merged_card_with_its_status` |  |
| `test_status_sets_live_in_one_place:538` | moved | `tests/modules/runs/application/logic/test_card_status.py::test_the_status_sets` and `tests/modules/runs/application/logic/test_card_status.py::test_is_finished_and_is_out_of_play` | the loops became a table |
| `test_is_landed_means_merged_or_out_of_play_in_any_case:564` | moved | `tests/modules/runs/application/logic/test_card_status.py::test_is_landed_means_merged_or_out_of_play_in_any_case` | each of its 10 rows now has an id |
| `test_landed_statuses_are_finished_but_not_plain_done_or_out_of_play:568` | moved | `tests/modules/runs/application/logic/test_card_status.py::test_the_status_sets` | merged |
| `test_find_story_by_exact_id_returns_the_story_and_its_milestone:589` | moved | `tests/modules/runs/application/logic/test_find_story.py::test_find_story_by_exact_id_returns_the_story_and_its_milestone` | the `is` assertions against one built tree |
| `test_find_story_strips_the_id:598` | moved | `tests/modules/runs/application/logic/test_find_story.py::test_find_story_strips_the_id` |  |
| `test_find_story_by_unique_title_piece:602` | moved | `tests/modules/runs/application/logic/test_find_story.py::test_find_story_by_unique_title_piece` |  |
| `test_find_story_matches_pieces_and_exact_titles_case_insensitively:606` | moved | `tests/modules/runs/application/logic/test_find_story.py::test_find_story_matches_pieces_and_exact_titles_case_insensitively` |  |
| `test_find_story_under_the_second_root_returns_that_root:611` | moved | `tests/modules/runs/application/logic/test_find_story.py::test_find_story_under_the_second_root_returns_that_root` |  |
| `test_find_story_ambiguous_piece_lists_the_matches:617` | moved | `tests/modules/runs/application/logic/test_find_story.py::test_find_story_ambiguous_piece_lists_the_matches` |  |
| `test_find_story_ambiguity_spans_milestones_in_board_order:623` | moved | `tests/modules/runs/application/logic/test_find_story.py::test_find_story_ambiguity_spans_milestones_in_board_order` |  |
| `test_find_story_exact_title_wins_over_a_longer_title_containing_it:629` | moved | `tests/modules/runs/application/logic/test_find_story.py::test_find_story_exact_title_wins_over_a_longer_title_containing_it` |  |
| `test_find_story_duplicate_exact_titles_are_ambiguous:640` | moved | `tests/modules/runs/application/logic/test_find_story.py::test_find_story_duplicate_exact_titles_are_ambiguous` |  |
| `test_find_story_no_match_lists_every_story:648` | moved | `tests/modules/runs/application/logic/test_find_story.py::test_find_story_no_match_lists_every_story` |  |
| `test_find_story_piece_matching_only_a_milestone_title_is_no_match:654` | moved | `tests/modules/runs/application/logic/test_find_story.py::test_find_story_piece_matching_only_a_milestone_title_is_no_match` |  |
| `test_find_story_piece_matching_only_a_subtask_title_is_no_match:660` | moved | `tests/modules/runs/application/logic/test_find_story.py::test_find_story_piece_matching_only_a_subtask_title_is_no_match` |  |
| `test_find_story_refuses_a_milestone_id:666` | moved | `tests/modules/runs/application/logic/test_find_story.py::test_find_story_refuses_a_milestone_id` |  |
| `test_find_story_refuses_a_subtask_id:672` | moved | `tests/modules/runs/application/logic/test_find_story.py::test_find_story_refuses_a_subtask_id` |  |
| `test_find_story_with_no_roots_lists_none:678` | moved | `tests/modules/runs/application/logic/test_find_story.py::test_find_story_with_no_roots_lists_none` | a table: rows `[]` and `None` |
| `test_find_story_milestone_without_stories_lists_none:684` | moved | `tests/modules/runs/application/logic/test_find_story.py::test_find_story_milestone_without_stories_lists_none` |  |
| `test_find_story_numeric_needle_does_not_resolve_via_a_longer_digit_run:690` | moved | `tests/modules/runs/application/logic/test_find_story.py::test_find_story_numeric_needle_does_not_resolve_via_a_longer_digit_run` |  |
| `test_find_story_int_needle_behaves_as_its_string:699` | moved | `tests/modules/runs/application/logic/test_find_story.py::test_find_story_int_needle_behaves_as_its_string` |  |
| `test_story_not_found_error_is_handled_by_the_cli:708` | left | — | the `ValueError` half is already proved by `tests/modules/runs/domain/test_errors.py::test_a_story_not_found_is_a_value_error_with_its_message` (card `2ce44800`); the `cli.HANDLED` half is the finding |
| `test_story_blocked_error_is_handled_by_the_cli_and_names_its_blockers:713` | left | — | the `ValueError` base, `story_id`, `blockers` and the exact message are already proved by `tests/modules/runs/domain/test_errors.py::test_a_blocked_story_names_each_blocker_and_keeps_their_ids` (the "two blockers in order" row is the same message shape); the `cli.HANDLED` half is the finding |
| `test_find_story_blank_needle_resolves_one_story_and_is_ambiguous_for_two:731` | moved | `tests/modules/runs/application/logic/test_find_story.py::test_find_story_blank_needle_resolves_one_story_and_is_ambiguous_for_two` |  |
| `test_find_story_refuses_a_subtask_id_at_any_depth:737` | moved | `tests/modules/runs/application/logic/test_find_story.py::test_find_story_refuses_a_subtask_id_at_any_depth` |  |
| `test_find_story_ignores_card_status:752` | moved | `tests/modules/runs/application/logic/test_find_story.py::test_find_story_ignores_card_status` |  |
| `test_find_story_does_not_resolve_an_id_prefix:770` | moved | `tests/modules/runs/application/logic/test_find_story.py::test_find_story_does_not_resolve_an_id_prefix` |  |
| `test_find_story_resolves_a_story_even_when_the_needle_is_a_milestone_title:777` | moved | `tests/modules/runs/application/logic/test_find_story.py::test_find_story_resolves_a_story_even_when_the_needle_is_a_milestone_title` |  |
| — | added | `tests/modules/runs/domain/test_census.py::test_a_story_match_is_frozen` | `am` never tested `StoryMatch`'s frozenness |
| — | added | `tests/modules/runs/application/logic/test_flatten_milestone.py::test_a_milestone_whose_every_story_is_out_of_play_is_an_empty_census` | a milestone whose stories are all `canceled` or `Archived` flattens to an empty census, not a failure |
| — | added | `tests/modules/runs/application/logic/test_flatten_milestone.py::test_a_story_edge_to_an_out_of_play_subtask_of_another_story_is_dropped` | an edge to a canceled subtask of another story is dropped, so the story does not wait forever |
| — | added | `tests/modules/runs/application/logic/test_flatten_milestone.py::test_a_subtask_status_blocked_reads_as_todo_but_other_statuses_pass_through` | a table: `blocked` reads `todo`, `Blocked` and `review` pass through |
