# Test map: `am` `tests/test_models.py`

Source: `am` at `74cc2a0`, `tests/test_models.py`, which tests `src/agent_manager/models.py`. Card `bf3ca092`.

## Findings

- A new `RunConfig` no longer picks up the CLI's `--max-limit-wait` by itself: the `max_limit_wait_default` context
  variable (`am:models.py:185`) is not brought over, and a `RunConfig` built without a value records
  `DEFAULT_MAX_LIMIT_WAIT_HOURS`, five hours since M08 (see
  [engine-deviations.md](../engine-deviations.md#a-usage-limit-is-waited-out-by-default-for-up-to-five-hours)). The default
  and the precedence are now proved (card `579575a7`): a new run's limit wait is `new_run_settings`'s, the flag when
  given, else `DEFAULT_MAX_LIMIT_WAIT_HOURS`, by `tests/modules/runs/application/logic/test_new_run_settings.py`. The
  flag reaches `Settle` (`tests/cli/commands/test_run.py::test_the_flags_reach_settle_as_typed` row `max-limit-wait`),
  the settled value reaches `StartRun` (`tests/cli/commands/test_run.py::test_the_settled_values_reach_run` row
  `every-settled-value`), and every new run records it
  (`tests/modules/runs/application/test_run.py::test_the_limit_wait_reaches_the_recorded_run`). Closed by card
  `76c49443`.

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `models.py`: `CANCELED`, `LEGACY_CANCELED`, `CANCELED_STATUSES`, `is_canceled`, `canonical_status` | `unlit/kernel/logic/canceled.py`: top-level functions two modules need (`runs` and `runstore`), which a `domain/` may not hold; the constants travel with the functions that read them |
| `models.py`: `Status`, `PhaseKind`, `AttemptStatus`, `Launcher`, `HarnessSeconds`, `_Model`, `Dispatch`, `Attempt`, `PhaseRun`, `SubtaskRun`, `StoryRun`, `HarnessAssignment`, `RunConfig`, `Run` | `unlit/modules/runs/domain/models.py`: validation invariants of the run's records; a run record is not a `kernel/` primitive with no business meaning |
| `models.py`: `Card`, `CardNode` | `unlit/modules/runs/domain/published.py`: the board's card, handed to other modules as it is |
| `Attempt`, `Dispatch`, `HarnessAssignment`, `Launcher`, `PhaseRun`, `Run`, `RunConfig`, `Status`, `StoryRun`, `SubtaskRun` | re-exported, not redefined, by `unlit/modules/runs/domain/published.py`, and with `Card` and `CardNode` by `unlit/modules/runs/contract/__init__.py` |
| `models.py`: `DEFAULT_MAX_LIMIT_WAIT_HOURS`, `max_limit_wait_default`, `_default_max_limit_wait` | `DEFAULT_MAX_LIMIT_WAIT_HOURS` → `unlit/modules/runs/domain/models.py` (card `579575a7`); the context variable and its getter are not brought over: a new run's limit wait is `new_run_settings`'s (the flag, else the default) |

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_dispatch_carries_the_six_launch_coordinates:39` | moved | `tests/modules/runs/domain/test_models.py::test_dispatch_carries_the_six_launch_coordinates` |  |
| `test_dispatch_requires_harness_and_role:49` | moved | `tests/modules/runs/domain/test_models.py::test_dispatch_requires_harness_and_role` |  |
| `test_dispatch_carries_an_explicit_timeout:62` | moved | `tests/modules/runs/domain/test_models.py::test_dispatch_carries_an_explicit_timeout` |  |
| `test_dispatch_defaults_its_timeout_so_older_journal_lines_still_load:78` | moved | `tests/modules/runs/domain/test_models.py::test_dispatch_defaults_its_timeout_so_older_journal_lines_still_load` |  |
| `test_dispatch_rejects_a_useless_timeout:88` | moved | `tests/modules/runs/domain/test_models.py::test_dispatch_rejects_a_useless_timeout` | the loop is a table: rows `0`, `-1.0`, `inf`, `nan` |
| `test_attempt_in_flight_has_no_terminal_fields:105` | moved | `tests/modules/runs/domain/test_models.py::test_attempt_in_flight_has_no_terminal_fields` |  |
| `test_attempt_records_a_finished_outcome:115` | moved | `tests/modules/runs/domain/test_models.py::test_attempt_records_a_finished_outcome` |  |
| `test_attempt_requires_n_and_dispatch:131` | moved | `tests/modules/runs/domain/test_models.py::test_attempt_requires_n_and_dispatch` |  |
| `test_attempt_rejects_a_non_numeric_n:139` | moved | `tests/modules/runs/domain/test_models.py::test_attempt_rejects_a_non_numeric_n` |  |
| `test_attempt_rejects_a_bool_n:145` | moved | `tests/modules/runs/domain/test_models.py::test_attempt_rejects_a_bool_n` |  |
| `test_attempt_numbers_start_at_one:152` | moved | `tests/modules/runs/domain/test_models.py::test_attempt_numbers_start_at_one` | the loop is a table: rows `0`, `-1` |
| `test_attempt_rejects_a_negative_duration:158` | moved | `tests/modules/runs/domain/test_models.py::test_attempt_rejects_a_negative_duration` |  |
| `test_attempt_rejects_a_nan_or_infinite_duration:164` | moved | `tests/modules/runs/domain/test_models.py::test_attempt_rejects_a_nan_or_infinite_duration` | the loop is a table: rows `nan`, `inf` |
| `test_attempt_keeps_a_signal_exit_code:172` | moved | `tests/modules/runs/domain/test_models.py::test_attempt_keeps_a_signal_exit_code` |  |
| `test_attempt_rejects_an_unknown_status_naming_the_allowed_set:180` | moved | `tests/modules/runs/domain/test_models.py::test_attempt_rejects_an_unknown_status_naming_the_allowed_set` |  |
| `test_attempt_carries_exactly_eight_fields_and_no_usage:188` | moved | `tests/modules/runs/domain/test_models.py::test_attempt_carries_exactly_eight_fields_and_no_usage` |  |
| `test_attempt_itself_still_forbids_a_retired_usage_key:204` | moved | `tests/modules/runs/domain/test_models.py::test_attempt_itself_still_forbids_a_retired_usage_key` |  |
| `test_phase_in_flight_has_no_end_time:216` | moved | `tests/modules/runs/domain/test_models.py::test_phase_in_flight_has_no_end_time` |  |
| `test_phase_defaults_to_pending_with_no_attempts:229` | moved | `tests/modules/runs/domain/test_models.py::test_phase_defaults_to_pending_with_no_attempts` |  |
| `test_phase_rejects_an_unknown_status_naming_the_allowed_set:237` | moved | `tests/modules/runs/domain/test_models.py::test_phase_rejects_an_unknown_status_naming_the_allowed_set` |  |
| `test_phase_rejects_an_unknown_kind:245` | moved | `tests/modules/runs/domain/test_models.py::test_phase_rejects_an_unknown_kind` |  |
| `test_phase_requires_a_name:253` | moved | `tests/modules/runs/domain/test_models.py::test_phase_requires_a_name` |  |
| `test_subtask_holds_its_phases_in_order:259` | moved | `tests/modules/runs/domain/test_models.py::test_subtask_holds_its_phases_in_order` |  |
| `test_subtask_defaults_to_pending_with_no_worktree_yet:280` | moved | `tests/modules/runs/domain/test_models.py::test_subtask_defaults_to_pending_with_no_worktree_yet` |  |
| `test_subtask_requires_a_card_id:291` | moved | `tests/modules/runs/domain/test_models.py::test_subtask_requires_a_card_id` |  |
| `test_subtask_rejects_an_empty_card_id:297` | moved | `tests/modules/runs/domain/test_models.py::test_subtask_rejects_an_empty_card_id` |  |
| `test_minimal_run_needs_only_its_identity_fields:305` | moved | `tests/modules/runs/domain/test_models.py::test_minimal_run_needs_only_its_identity_fields` |  |
| `test_a_run_without_a_milestone_id_defaults_to_none_and_a_given_one_round_trips:325` | moved | `tests/modules/runs/domain/test_models.py::test_a_run_without_a_milestone_id_defaults_to_none_and_a_given_one_round_trips` |  |
| `test_run_requires_an_id:348` | moved | `tests/modules/runs/domain/test_models.py::test_run_requires_an_id` |  |
| `test_run_rejects_an_empty_id:360` | moved | `tests/modules/runs/domain/test_models.py::test_run_rejects_an_empty_id` |  |
| `test_run_rejects_a_non_list_stories:373` | moved | `tests/modules/runs/domain/test_models.py::test_run_rejects_a_non_list_stories` |  |
| `test_run_config_accepts_a_populated_harness_map:386` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_accepts_a_populated_harness_map` |  |
| `test_run_config_rejects_zero_concurrency:403` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_rejects_zero_concurrency` |  |
| `test_run_config_rejects_an_unknown_launcher:409` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_rejects_an_unknown_launcher` |  |
| `test_run_config_accepts_and_round_trips_the_unshare_launcher:417` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_accepts_and_round_trips_the_unshare_launcher` |  |
| `test_run_config_rejects_a_harness_map_entry_missing_its_model:425` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_rejects_a_harness_map_entry_missing_its_model` |  |
| `test_run_config_story_id_defaults_to_none:431` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_story_id_defaults_to_none` |  |
| `test_run_config_accepts_a_story_id:443` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_accepts_a_story_id` |  |
| `test_run_config_rejects_a_non_string_story_id:451` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_rejects_a_non_string_story_id` |  |
| `test_run_config_verify_defaults_to_an_empty_list_and_the_opt_out_to_false:457` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_verify_defaults_to_an_empty_list_and_the_opt_out_to_false` |  |
| `test_run_config_keeps_a_verify_list_verbatim:466` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_keeps_a_verify_list_verbatim` |  |
| `test_run_config_rejects_a_non_list_verify:476` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_rejects_a_non_list_verify` |  |
| `test_run_config_accepts_allow_no_verification_true:482` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_accepts_allow_no_verification_true` |  |
| `test_run_config_isolation_warning_defaults_to_none_and_round_trips:494` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_isolation_warning_defaults_to_none_and_round_trips` |  |
| `test_story_rejects_a_negative_level:507` | moved | `tests/modules/runs/domain/test_models.py::test_story_rejects_a_negative_level` |  |
| `test_empty_identity_strings_are_rejected_everywhere:558` | moved | `tests/modules/runs/domain/test_models.py::test_empty_identity_strings_are_rejected_everywhere` | 14 rows; the table holds the record class itself, not a name looked up on the module |
| `test_full_tree_preserves_nesting_and_subtask_order:650` | moved | `tests/modules/runs/domain/test_models.py::test_full_tree_preserves_nesting_and_subtask_order` |  |
| `test_full_run_round_trips_through_json:662` | moved | `tests/modules/runs/domain/test_models.py::test_full_run_round_trips_through_json` |  |
| `test_round_trip_survives_a_naive_started_at:669` | moved | `tests/modules/runs/domain/test_models.py::test_round_trip_survives_a_naive_started_at` | the naive datetime is built with `datetime.fromisoformat`, which ruff's `DTZ` rules allow |
| `test_round_trip_keeps_an_in_flight_attempt_in_flight:679` | moved | `tests/modules/runs/domain/test_models.py::test_round_trip_keeps_an_in_flight_attempt_in_flight` |  |
| `test_journal_coordinates_are_reachable_from_the_tree:688` | moved | `tests/modules/runs/domain/test_models.py::test_journal_coordinates_are_reachable_from_the_tree` |  |
| `test_unknown_fields_are_rejected_at_every_level:704` | moved | `tests/modules/runs/domain/test_models.py::test_unknown_fields_are_rejected_at_every_level` |  |
| `test_nested_collection_defaults_are_per_instance:725` | moved | `tests/modules/runs/domain/test_models.py::test_nested_collection_defaults_are_per_instance` |  |
| `test_importing_models_needs_no_environment_and_no_disk:751` | left | — | its rule (no environment, no disk at import) is now the `uses.never` list that `xarch check --strict` holds `domain/` and `kernel/logic/` to (no `os.environ`, no `os.getenv`, no `open`), and the guard test `tests/architecture/test_rules.py` runs that check; the test patches `os.environ` and juggles `sys.modules`, which a unit test may not do |
| `test_card_parses_a_brd_show_payload_and_ignores_unknown_fields:767` | moved | `tests/modules/runs/domain/test_published.py::test_card_parses_a_show_payload_and_ignores_unknown_fields` | renamed: `brd` becomes `board` or is dropped from the name; literals say `unlit` |
| `test_card_status_is_an_open_string_not_the_run_lifecycle_literal:791` | moved | `tests/modules/runs/domain/test_published.py::test_card_status_is_an_open_string_not_the_run_lifecycle_literal` | the loop is a table of 5 rows |
| `test_card_defaults_a_top_level_card_to_no_parent:801` | moved | `tests/modules/runs/domain/test_published.py::test_card_defaults_a_top_level_card_to_no_parent` |  |
| `test_card_requires_id_title_and_status:807` | moved | `tests/modules/runs/domain/test_published.py::test_card_requires_id_title_and_status` |  |
| `test_card_rejects_empty_id_and_status:817` | moved | `tests/modules/runs/domain/test_published.py::test_card_rejects_empty_id_and_status` | the two blocks are a table: rows `id`, `status` |
| `test_card_node_nests_milestone_story_subtask_depth:827` | moved | `tests/modules/runs/domain/test_published.py::test_card_node_nests_milestone_story_subtask_depth` |  |
| `test_card_node_has_no_parent_id_field:864` | moved | `tests/modules/runs/domain/test_published.py::test_card_node_has_no_parent_id_field` |  |
| `test_card_node_children_default_is_per_instance:871` | moved | `tests/modules/runs/domain/test_published.py::test_card_node_children_default_is_per_instance` |  |
| `test_phase_carries_the_reason_it_failed:878` | moved | `tests/modules/runs/domain/test_models.py::test_phase_carries_the_reason_it_failed` |  |
| `test_brd_models_default_blocked_by_to_empty_and_created_at_to_none:891` | moved | `tests/modules/runs/domain/test_published.py::test_board_card_models_default_blocked_by_to_empty_and_created_at_to_none` | renamed: `brd` becomes `board` or is dropped from the name; literals say `unlit` |
| `test_brd_models_blocked_by_default_is_per_instance:899` | moved | `tests/modules/runs/domain/test_published.py::test_board_card_models_blocked_by_default_is_per_instance` | renamed: `brd` becomes `board` or is dropped from the name; literals say `unlit` |
| `test_card_parses_blocked_by_and_created_at_from_a_brd_show_payload:906` | moved | `tests/modules/runs/domain/test_published.py::test_card_parses_blocked_by_and_created_at_from_a_show_payload` | renamed: `brd` becomes `board` or is dropped from the name; literals say `unlit` |
| `test_card_node_parses_blocked_by_and_created_at_at_every_depth:925` | moved | `tests/modules/runs/domain/test_published.py::test_card_node_parses_blocked_by_and_created_at_at_every_depth` |  |
| `test_brd_models_still_ignore_unknown_keys_alongside_the_new_fields:965` | moved | `tests/modules/runs/domain/test_published.py::test_board_card_models_still_ignore_unknown_keys_alongside_the_new_fields` | renamed: `brd` becomes `board` or is dropped from the name; literals say `unlit` |
| `test_every_status_carrying_model_accepts_stopped:984` | moved | `tests/modules/runs/domain/test_models.py::test_every_status_carrying_model_accepts_stopped` |  |
| `test_status_literal_is_canonical:1020` | moved | `tests/modules/runs/domain/test_models.py::test_status_literal_is_canonical` |  |
| `test_attempt_status_does_not_pick_up_stopped:1033` | moved | `tests/modules/runs/domain/test_models.py::test_attempt_status_does_not_pick_up_stopped` |  |
| `test_canceled_constants:1038` | moved | `tests/kernel/logic/test_canceled.py::test_canceled_constants` |  |
| `test_is_canceled_true:1048` | moved | `tests/kernel/logic/test_canceled.py::test_is_canceled` | merged with `test_is_canceled_false` into one table; its 2 rows |
| `test_is_canceled_false:1069` | moved | `tests/kernel/logic/test_canceled.py::test_is_canceled` | merged with `test_is_canceled_true` into one table; its 12 rows |
| `test_status_normalises_legacy_cancelled:1074` | moved | `tests/modules/runs/domain/test_models.py::test_status_normalises_legacy_cancelled` | rows hold the values of `CANCELED` and `LEGACY_CANCELED` from `unlit.kernel.logic.canceled` |
| `test_status_normalises_legacy_cancelled_from_a_raw_payload:1110` | moved | `tests/modules/runs/domain/test_models.py::test_status_normalises_legacy_cancelled_from_a_raw_payload` |  |
| `test_status_does_not_normalise_near_misses:1128` | moved | `tests/modules/runs/domain/test_models.py::test_status_does_not_normalise_near_misses` |  |
| `test_canonical_status_maps_only_the_legacy_spelling:1135` | moved | `tests/kernel/logic/test_canceled.py::test_canonical_status_maps_the_legacy_spelling` and `tests/kernel/logic/test_canceled.py::test_canonical_status_returns_any_other_value_itself` | split in two; the second is a table, one row per value, asserting `is` |
| `test_attempt_status_does_not_pick_up_cancelled:1146` | moved | `tests/modules/runs/domain/test_models.py::test_attempt_status_does_not_pick_up_cancelled` |  |
| `test_run_config_harness_timeouts_default_to_none_and_empty:1173` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_harness_timeouts_default_to_none_and_empty` |  |
| `test_run_config_accepts_a_harness_timeout_and_per_phase_map:1188` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_accepts_a_harness_timeout_and_per_phase_map` |  |
| `test_run_config_accepts_a_harness_timeout_below_the_cli_floor:1202` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_accepts_a_harness_timeout_below_the_cli_floor` |  |
| `test_run_config_rejects_a_non_finite_or_non_positive_harness_timeout:1212` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_rejects_a_non_finite_or_non_positive_harness_timeout` |  |
| `test_run_config_rejects_an_empty_phase_key:1222` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_rejects_an_empty_phase_key` |  |
| `test_run_config_loads_a_payload_written_before_harness_timeouts:1228` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_loads_a_payload_written_before_harness_timeouts` |  |
| `test_run_config_max_limit_wait_defaults_to_never_waiting_and_is_bounded_below:1253` | deviation | `tests/modules/runs/domain/test_models.py::test_run_config_max_limit_wait_defaults_to_five_hours_and_is_bounded_below` | the default is five hours, not `0.0`; a table: the `-1` row, plus added rows `nan` and `inf`; see [engine-deviations.md](../engine-deviations.md#a-usage-limit-is-waited-out-by-default-for-up-to-five-hours) |
| `test_a_new_run_config_records_the_cli_default_but_a_recorded_one_keeps_its_own:1260` | reshaped | `tests/modules/runs/application/test_run.py::test_the_limit_wait_reaches_the_recorded_run`, `tests/modules/runs/domain/test_models.py::test_a_recorded_run_config_keeps_its_own_max_limit_wait` | the flag reaches a new run's `RunConfig` through `StartRun`; the "flag, else default" half is `tests/modules/runs/application/logic/test_new_run_settings.py::test_a_given_flag_wins_even_when_it_equals_the_default` |
| — | added | `tests/modules/runs/domain/test_models.py::test_a_recorded_run_config_keeps_its_own_max_limit_wait` | the recorded-value half of `am`'s l. 1260 test |
| — | added | `tests/modules/runs/domain/test_models.py::test_a_run_config_payload_without_a_key_loads_its_default` | one row per `RunConfig` field; `am` proves this only for `isolation_warning` and the two timeout keys |
| — | added | `tests/modules/runs/domain/test_published.py::test_published_hands_out_the_run_records_themselves` | `published.__all__` is the twelve names, and each run record it re-exports is the object `models` defines |
| — | added | `tests/modules/runs/application/logic/test_new_run_settings.py::test_a_given_flag_wins_even_when_it_equals_the_default` | the "flag, else default" half of `am`'s l. 1260 test: a given limit wait, `0.0` included, is recorded (card `579575a7`) |
| — | added | `tests/modules/runs/application/logic/test_new_run_settings.py::test_each_value_falls_to_the_built_in_default_when_neither_sets_it` | no flag and a silent profile record `DEFAULT_MAX_LIMIT_WAIT_HOURS` and every other built-in default (card `579575a7`) |
