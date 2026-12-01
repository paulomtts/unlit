# Test map: `am` `tests/test_dag.py`

Source: `am` at `74cc2a0`, `tests/test_dag.py`, which tests `src/agent_manager/dag.py`. Card `1608463b`.

## Findings

- `am`'s `DependencyCycleError` docstring (`am:dag.py:135-141`) says a command turns it into an `ok: false` envelope
  through `cli.HANDLED`. No `am` test proves that (`am:tests/test_dag.py:289` asserts only that it is a `ValueError`),
  and no command is added in this milestone, so no `unlit` test proves it either. Milestone 5 (the `run` command,
  design l. 175) must prove the envelope.

## Where each name went

| `am` name (`am:dag.py` line) | `unlit` place | Why |
|---|---|---|
| `DependencyCycleError` (135) | `unlit/modules/runs/domain/errors.py`, after `CensusOrderError` | the errors the module's rules raise, each named for the module's thing; a direct `ValueError` subclass, as in `am` |
| `RootPlan` (304) | `unlit/modules/runs/domain/stack.py` | a value the module's rules return; a frozen stdlib `dataclass` with a `Literal` kind, as in `am`; not published |
| `_HEX32`, `short_id` (42-52) | `unlit/modules/runs/application/logic/short_id.py` | one file per rule; `_HEX32` stays private |
| `_NON_SLUG`, `slugify` (55-68) | `unlit/modules/runs/application/logic/slugify.py` | one file per rule; not `kernel/logic/`: no other module needs it yet |
| `_field`, `task_stem`, `task_branch` (71-87) | `unlit/modules/runs/application/logic/task_branch.py` | one rule, a card's task name; `_field` stays private there |
| `is_subtask_done`, `is_story_closed`, `remaining_subtasks` (95-126) | `unlit/modules/runs/application/logic/story_doneness.py` | one rule, what is left of a story |
| `topological_levels`, `compute_levels`, `compute_integrate_levels` (144-196) | `unlit/modules/runs/application/logic/story_levels.py` | one rule, the stories' dependency levels; the two entry points share the engine |
| `_has_open_descendant`, `milestone_is_open` (199-224) | `unlit/modules/runs/application/logic/milestone_is_open.py` | one rule; `_has_open_descendant` stays private there |
| `board_levels` (227-256) | `unlit/modules/runs/application/logic/board_levels.py` | one rule; keeps its own levelling loop, as in `am`: its record type and message differ from `topological_levels` |
| `assert_no_blocker_cycles` (263-295) | `unlit/modules/runs/application/logic/assert_no_blocker_cycles.py` | one rule; its inner `walk` stays a nested function |
| `subtask_branch`, `base_branch_name`, `story_tip`, `story_root`, `stack_bases` (322-418) | `unlit/modules/runs/application/logic/stack_geometry.py` | one rule, the stack geometry; `story_tip` and `story_root` call each other |

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_short_id_is_first_eight_hex_chars_dashes_ignored:33` | moved | `tests/modules/runs/application/logic/test_short_id.py::test_short_id_is_first_eight_hex_chars_dashes_ignored` |  |
| `test_short_id_lowercases_an_uppercase_uuid:37` | moved | `tests/modules/runs/application/logic/test_short_id.py::test_short_id_lowercases_an_uppercase_uuid` |  |
| `test_short_id_rejects_anything_that_is_not_a_card_id:54` | moved | `tests/modules/runs/application/logic/test_short_id.py::test_short_id_rejects_anything_that_is_not_a_card_id` | `am`'s table; each of its 8 rows is now a `pytest.param` with an id |
| `test_slugify_lowercases_and_collapses_punctuation_to_single_dashes:59` | moved | `tests/modules/runs/application/logic/test_slugify.py::test_slugify_lowercases_and_collapses_punctuation_to_single_dashes` |  |
| `test_slugify_trims_surrounding_whitespace_and_inner_runs:63` | moved | `tests/modules/runs/application/logic/test_slugify.py::test_slugify_trims_surrounding_whitespace_and_inner_runs` |  |
| `test_slugify_truncates_at_a_word_boundary_without_a_trailing_dash:67` | moved | `tests/modules/runs/application/logic/test_slugify.py::test_slugify_truncates_at_a_word_boundary_without_a_trailing_dash` |  |
| `test_slugify_keeps_a_slug_exactly_max_long_whole:71` | moved | `tests/modules/runs/application/logic/test_slugify.py::test_slugify_keeps_a_slug_exactly_max_long_whole` |  |
| `test_slugify_defaults_to_a_max_of_twenty_four:75` | moved | `tests/modules/runs/application/logic/test_slugify.py::test_slugify_defaults_to_a_max_of_twenty_four` |  |
| `test_slugify_hard_cuts_a_single_long_word_with_no_dash_to_fall_back_to:79` | moved | `tests/modules/runs/application/logic/test_slugify.py::test_slugify_hard_cuts_a_single_long_word_with_no_dash_to_fall_back_to` |  |
| `test_slugify_strips_non_ascii_to_dashes_leaving_a_branch_safe_slug:83` | moved | `tests/modules/runs/application/logic/test_slugify.py::test_slugify_strips_non_ascii_to_dashes_leaving_a_branch_safe_slug` |  |
| `test_slugify_treats_none_as_the_empty_string_not_the_word_none:89` | moved | `tests/modules/runs/application/logic/test_slugify.py::test_slugify_treats_none_as_the_empty_string_not_the_word_none` |  |
| `test_slugify_never_exceeds_max_and_never_ends_in_a_dash:93` | moved | `tests/modules/runs/application/logic/test_slugify.py::test_slugify_never_exceeds_max_and_never_ends_in_a_dash` | its two loops became a table over `(title, limit)`, 9 rows |
| `test_task_stem_is_slug_then_short_id_so_the_id_is_a_stable_suffix:101` | moved | `tests/modules/runs/application/logic/test_task_branch.py::test_task_stem_is_slug_then_short_id_so_the_id_is_a_stable_suffix` |  |
| `test_task_stem_of_an_unslugifiable_title_is_the_bare_short_id:105` | moved | `tests/modules/runs/application/logic/test_task_branch.py::test_task_stem_of_an_unslugifiable_title_is_the_bare_short_id` |  |
| `test_task_branch_prefixes_the_stem:109` | moved | `tests/modules/runs/application/logic/test_task_branch.py::test_task_branch_prefixes_the_stem` |  |
| `test_task_stem_accepts_an_attribute_bearing_card_as_well_as_a_mapping:121` | moved | `tests/modules/runs/application/logic/test_task_branch.py::test_task_stem_accepts_an_attribute_bearing_card_as_well_as_a_mapping` |  |
| `test_task_stem_of_a_card_with_no_title_field_at_all_is_the_bare_short_id:127` | moved | `tests/modules/runs/application/logic/test_task_branch.py::test_task_stem_of_a_card_with_no_title_field_at_all_is_the_bare_short_id` |  |
| `test_task_stem_propagates_the_short_id_error_for_a_missing_or_bad_id:132` | moved | `tests/modules/runs/application/logic/test_task_branch.py::test_task_stem_propagates_the_short_id_error_for_a_missing_or_bad_id` |  |
| `test_doneness_is_case_insensitive_for_subtasks_and_stories:166` | moved | `tests/modules/runs/application/logic/test_story_doneness.py::test_doneness_is_case_insensitive_for_subtasks_and_stories` | `am`'s table; each of its 5 rows is now a `pytest.param` with an id |
| `test_doneness_treats_a_missing_status_as_not_done:171` | moved | `tests/modules/runs/application/logic/test_story_doneness.py::test_doneness_treats_a_missing_status_as_not_done` |  |
| `test_a_closed_story_has_no_remaining_subtasks_even_if_they_are_todo:177` | moved | `tests/modules/runs/application/logic/test_story_doneness.py::test_a_closed_story_has_no_remaining_subtasks_even_if_they_are_todo` |  |
| `test_an_open_story_keeps_its_not_done_subtasks_in_order:182` | moved | `tests/modules/runs/application/logic/test_story_doneness.py::test_an_open_story_keeps_its_not_done_subtasks_in_order` |  |
| `test_linear_chain_is_one_story_per_level:201` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_linear_chain_is_one_story_per_level` |  |
| `test_diamond_groups_the_two_middle_stories_in_input_order:206` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_diamond_groups_the_two_middle_stories_in_input_order` |  |
| `test_diamond_keeps_census_order_not_id_order_in_a_shared_level:210` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_diamond_keeps_census_order_not_id_order_in_a_shared_level` |  |
| `test_independent_roots_share_level_zero_in_input_order:215` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_independent_roots_share_level_zero_in_input_order` |  |
| `test_a_done_story_is_dropped_from_dispatch_but_kept_for_integrate:219` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_a_done_story_is_dropped_from_dispatch_but_kept_for_integrate` |  |
| `test_an_open_story_whose_subtasks_are_all_done_is_dropped_from_dispatch:225` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_an_open_story_whose_subtasks_are_all_done_is_dropped_from_dispatch` |  |
| `test_an_open_story_with_no_subtasks_is_dropped_from_dispatch:234` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_an_open_story_with_no_subtasks_is_dropped_from_dispatch` |  |
| `test_blocked_by_a_finished_story_and_an_external_id_lands_in_level_zero:239` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_blocked_by_a_finished_story_and_an_external_id_lands_in_level_zero` |  |
| `test_an_external_blocker_is_ignored_by_the_level_engine:244` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_an_external_blocker_is_ignored_by_the_level_engine` |  |
| `test_levels_return_the_same_objects_and_leave_the_input_list_alone:249` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_levels_return_the_same_objects_and_leave_the_input_list_alone` |  |
| `test_empty_input_has_no_levels:257` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_empty_input_has_no_levels` |  |
| `test_a_two_story_cycle_stops_the_level_engine_naming_both:263` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_a_two_story_cycle_stops_the_level_engine_naming_both` |  |
| `test_the_level_engine_lists_a_cycle_in_input_order_not_id_order:269` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_the_level_engine_lists_a_cycle_in_input_order_not_id_order` |  |
| `test_the_level_engine_names_only_the_unplaced_stories_of_a_cycle:275` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_the_level_engine_names_only_the_unplaced_stories_of_a_cycle` |  |
| `test_a_self_blocking_story_stops_the_level_engine:284` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_a_self_blocking_story_stops_the_level_engine` |  |
| `test_a_dependency_cycle_error_is_a_value_error:289` | moved | `tests/modules/runs/domain/test_errors.py::test_a_dependency_cycle_error_is_a_value_error` | in the domain errors file, away from its `am` neighbours |
| `test_a_two_story_cycle_is_reported_as_a_trail_from_the_first_story_walked:293` | moved | `tests/modules/runs/application/logic/test_assert_no_blocker_cycles.py::test_a_two_story_cycle_is_reported_as_a_trail_from_the_first_story_walked` |  |
| `test_the_cycle_trail_follows_input_order_for_where_it_starts:300` | moved | `tests/modules/runs/application/logic/test_assert_no_blocker_cycles.py::test_the_cycle_trail_follows_input_order_for_where_it_starts` |  |
| `test_the_cycle_trail_omits_a_non_cyclic_story_that_led_into_it:306` | moved | `tests/modules/runs/application/logic/test_assert_no_blocker_cycles.py::test_the_cycle_trail_omits_a_non_cyclic_story_that_led_into_it` |  |
| `test_a_self_blocking_story_is_a_one_story_cycle:315` | moved | `tests/modules/runs/application/logic/test_assert_no_blocker_cycles.py::test_a_self_blocking_story_is_a_one_story_cycle` |  |
| `test_a_cycle_between_finished_stories_is_still_caught:320` | moved | `tests/modules/runs/application/logic/test_assert_no_blocker_cycles.py::test_a_cycle_between_finished_stories_is_still_caught` |  |
| `test_an_external_blocker_does_not_trip_the_cycle_check:326` | moved | `tests/modules/runs/application/logic/test_assert_no_blocker_cycles.py::test_an_external_blocker_does_not_trip_the_cycle_check` |  |
| `test_an_acyclic_milestone_passes_the_cycle_check:331` | moved | `tests/modules/runs/application/logic/test_assert_no_blocker_cycles.py::test_an_acyclic_milestone_passes_the_cycle_check` |  |
| `test_base_branch_name_is_the_prefix_then_base_then_the_short_id:364` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_base_branch_name_is_the_prefix_then_base_then_the_short_id` |  |
| `test_base_branch_name_refuses_a_story_whose_id_is_not_a_card_id:370` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_base_branch_name_refuses_a_story_whose_id_is_not_a_card_id` |  |
| `test_a_root_plan_is_frozen_and_compares_by_value:375` | moved | `tests/modules/runs/domain/test_stack.py::test_a_root_plan_is_frozen_and_compares_by_value` | in the domain stack file, away from its `am` neighbours |
| `test_subtask_branch_is_task_branch_so_names_have_one_source:382` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_subtask_branch_is_task_branch_so_names_have_one_source` |  |
| `test_subtask_branch_passes_task_branchs_bad_id_error_through:387` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_subtask_branch_passes_task_branchs_bad_id_error_through` |  |
| `test_a_story_with_no_blockers_roots_on_the_base_branch:392` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_a_story_with_no_blockers_roots_on_the_base_branch` |  |
| `test_a_story_blocked_only_outside_the_milestone_roots_on_the_base_branch:397` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_a_story_blocked_only_outside_the_milestone_roots_on_the_base_branch` |  |
| `test_a_missing_blocked_by_is_read_as_no_blockers:402` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_a_missing_blocked_by_is_read_as_no_blockers` |  |
| `test_a_story_tip_is_the_branch_of_its_last_subtask:409` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_a_story_tip_is_the_branch_of_its_last_subtask` |  |
| `test_one_in_milestone_blocker_roots_on_that_blockers_last_subtask:414` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_one_in_milestone_blocker_roots_on_that_blockers_last_subtask` |  |
| `test_external_blockers_beside_one_in_milestone_blocker_are_ignored:422` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_external_blockers_beside_one_in_milestone_blocker_are_ignored` |  |
| `test_a_done_blocker_still_yields_its_tip_because_done_is_not_landed:430` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_a_done_blocker_still_yields_its_tip_because_done_is_not_landed` |  |
| `test_a_subtask_less_blocker_falls_through_to_its_own_root:441` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_a_subtask_less_blocker_falls_through_to_its_own_root` |  |
| `test_a_subtask_less_story_with_no_blockers_has_the_base_as_its_tip:452` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_a_subtask_less_story_with_no_blockers_has_the_base_as_its_tip` |  |
| `test_the_seen_guard_stops_a_cycle_between_subtask_less_stories:457` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_the_seen_guard_stops_a_cycle_between_subtask_less_stories` |  |
| `test_a_pre_populated_seen_containing_the_story_raises:467` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_a_pre_populated_seen_containing_the_story_raises` |  |
| `test_repeated_top_level_calls_each_get_a_fresh_seen:473` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_repeated_top_level_calls_each_get_a_fresh_seen` | the `for _ in range(2)` loop was unrolled: each assertion written twice in sequence |
| `test_two_in_milestone_blockers_root_on_a_merged_base_in_blocked_by_order:483` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_two_in_milestone_blockers_root_on_a_merged_base_in_blocked_by_order` |  |
| `test_two_blockers_give_a_merged_root:493` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_two_blockers_give_a_merged_root` |  |
| `test_a_duplicated_blocker_in_a_merged_root_is_listed_once:502` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_a_duplicated_blocker_in_a_merged_root_is_listed_once` |  |
| `test_three_blockers_one_done_all_count_toward_the_merged_root:509` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_three_blockers_one_done_all_count_toward_the_merged_root` |  |
| `test_a_blocker_listed_twice_counts_once:520` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_a_blocker_listed_twice_counts_once` |  |
| `test_stack_bases_anchor_on_the_full_list_even_past_a_done_first_subtask:528` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_stack_bases_anchor_on_the_full_list_even_past_a_done_first_subtask` |  |
| `test_stack_bases_of_a_closed_story_still_maps_every_subtask:542` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_stack_bases_of_a_closed_story_still_maps_every_subtask` |  |
| `test_stack_bases_of_a_story_with_no_subtasks_is_empty:552` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_stack_bases_of_a_story_with_no_subtasks_is_empty` |  |
| `test_a_subtask_less_story_on_two_blockers_has_no_bases_and_its_merged_base_as_tip:557` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_a_subtask_less_story_on_two_blockers_has_no_bases_and_its_merged_base_as_tip` |  |
| `test_stack_bases_of_a_two_blocker_story_root_its_first_subtask_on_the_merged_base:567` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_stack_bases_of_a_two_blocker_story_root_its_first_subtask_on_the_merged_base` |  |
| `test_stack_bases_surfaces_a_malformed_subtask_id:578` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_stack_bases_surfaces_a_malformed_subtask_id` |  |
| `test_the_milestone_two_board_stacks_each_story_on_the_previous_ones_tip:587` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_the_milestone_two_board_stacks_each_story_on_the_previous_ones_tip` | also calls `assert_no_blocker_cycles` |
| `test_independent_milestones_share_level_zero_in_input_order:637` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_independent_milestones_share_level_zero_in_input_order` |  |
| `test_a_milestone_chain_is_one_milestone_per_level:641` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_a_milestone_chain_is_one_milestone_per_level` |  |
| `test_board_levels_keeps_input_order_not_id_order_in_a_shared_level:646` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_board_levels_keeps_input_order_not_id_order_in_a_shared_level` |  |
| `test_an_external_blocker_is_ignored_by_board_levels:651` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_an_external_blocker_is_ignored_by_board_levels` |  |
| `test_a_duplicated_blocker_does_not_hold_a_milestone_back:656` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_a_duplicated_blocker_does_not_hold_a_milestone_back` |  |
| `test_board_levels_returns_the_same_objects_and_leaves_the_input_alone:661` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_board_levels_returns_the_same_objects_and_leaves_the_input_alone` |  |
| `test_board_levels_of_no_roots_is_empty:669` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_board_levels_of_no_roots_is_empty` |  |
| `test_a_two_milestone_cycle_stops_board_levels_naming_both:673` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_a_two_milestone_cycle_stops_board_levels_naming_both` |  |
| `test_board_levels_names_only_the_unplaced_milestones_of_a_cycle:679` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_board_levels_names_only_the_unplaced_milestones_of_a_cycle` |  |
| `test_a_self_blocking_milestone_stops_board_levels:688` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_a_self_blocking_milestone_stops_board_levels` |  |
| `test_a_done_milestone_is_dropped_and_what_it_blocked_moves_to_level_zero:697` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_a_done_milestone_is_dropped_and_what_it_blocked_moves_to_level_zero` |  |
| `test_an_open_milestone_with_only_done_descendants_is_dropped:702` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_an_open_milestone_with_only_done_descendants_is_dropped` |  |
| `test_an_open_milestone_with_no_children_is_dropped:710` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_an_open_milestone_with_no_children_is_dropped` |  |
| `test_board_levels_keeps_a_root_whose_only_open_work_is_a_grandchild:715` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_board_levels_keeps_a_root_whose_only_open_work_is_a_grandchild` |  |
| `test_board_levels_reads_done_case_insensitively:720` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_board_levels_reads_done_case_insensitively` |  |
| `test_board_levels_of_only_finished_milestones_is_empty:729` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_board_levels_of_only_finished_milestones_is_empty` |  |
| `test_a_cycle_through_a_done_milestone_does_not_stop_board_levels:734` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_a_cycle_through_a_done_milestone_does_not_stop_board_levels` |  |
| `test_finished_statuses_are_done_for_subtasks_and_stories:746` | moved | `tests/modules/runs/application/logic/test_story_doneness.py::test_finished_statuses_are_done_for_subtasks_and_stories` | the `FINISHED` list became 4 rows; in the doneness file, away from its `am` neighbours |
| `test_out_of_play_subtasks_are_not_remaining_work:753` | moved | `tests/modules/runs/application/logic/test_story_doneness.py::test_out_of_play_subtasks_are_not_remaining_work` | the `OUT_OF_PLAY` list became 4 rows; in the doneness file, away from its `am` neighbours; also asserts `compute_levels([only]) == []` |
| `test_an_out_of_play_story_is_never_dispatched:762` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_an_out_of_play_story_is_never_dispatched` | the `OUT_OF_PLAY` list became 4 rows |
| `test_a_story_blocked_by_a_finished_story_lands_in_level_zero:768` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_a_story_blocked_by_a_finished_story_lands_in_level_zero` | the `FINISHED` list became 4 rows |
| `test_a_blocker_on_an_out_of_play_story_is_ignored:774` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_a_blocker_on_an_out_of_play_story_is_ignored` | the `OUT_OF_PLAY` list became 4 rows |
| `test_board_levels_drops_a_finished_root_and_a_finished_tree:780` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_board_levels_drops_a_finished_root_and_a_finished_tree` | the `FINISHED` list became 4 rows |
| `test_board_levels_ignores_out_of_play_cards:789` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_board_levels_ignores_out_of_play_cards` | the `OUT_OF_PLAY` list became 4 rows |
| `test_board_levels_blocker_released_by_a_finished_milestone:801` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_board_levels_blocker_released_by_a_finished_milestone` | the `FINISHED` list became 4 rows |
| `test_milestone_is_open:837` | moved | `tests/modules/runs/application/logic/test_milestone_is_open.py::test_milestone_is_open` | `am`'s 11 rows, each id rewritten as a sentence; in its own file, away from its `am` neighbours |
| `test_board_levels_keeps_exactly_the_milestones_milestone_is_open_keeps:841` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_board_levels_keeps_exactly_the_milestones_milestone_is_open_keeps` | also imports `milestone_is_open` |
| — | added | `tests/modules/runs/application/logic/test_short_id.py::test_short_id_of_a_dashless_uuid_is_its_first_eight_hex_chars` | a card id stored without dashes gives the same short id |
| — | added | `tests/modules/runs/application/logic/test_short_id.py::test_short_id_names_the_refused_value_in_its_message` | a table: the refused value's `repr` is in the exact message |
| — | added | `tests/modules/runs/application/logic/test_story_levels.py::test_a_duplicated_blocker_does_not_hold_a_story_back` | a story listing the same blocker twice is not held back a level |
| — | added | `tests/modules/runs/application/logic/test_story_levels.py::test_a_level_cycle_message_is_exact` | pins the whole message, `dag: ` prefix included |
| — | added | `tests/modules/runs/application/logic/test_assert_no_blocker_cycles.py::test_a_three_story_cycle_is_reported_as_its_full_trail` | pins the whole message, em dash included, for a three-story trail |
| — | added | `tests/modules/runs/application/logic/test_board_levels.py::test_a_milestone_cycle_message_is_exact` | pins the whole message, `dag: ` prefix included |
| — | added | `tests/modules/runs/application/logic/test_stack_geometry.py::test_the_stack_root_cycle_message_is_exact` | pins the whole message, `dag: ` prefix included |
| — | added | `tests/modules/runs/application/logic/test_stack_geometry.py::test_a_story_blocked_by_a_subtask_less_merged_story_roots_on_that_merged_base` | a dependant of a subtask-less two-blocker story roots on that story's merged base |
