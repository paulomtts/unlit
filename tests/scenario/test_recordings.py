"""Every committed recording, read without `am`: well formed, in canonical text, of a registered scenario, and passing."""

import copy
import re

import pytest

from tests.scenario.recorder import CHECKS, SCENARIOS, one_card_run_failures
from tests.scenario.recording import RECORDINGS_DIR, dump, load, problems

RECORDINGS = sorted(RECORDINGS_DIR.glob("*.json"))
"""The committed recordings, by file name."""

NOT_RECORDED = RECORDINGS_DIR.parent / "NOT_RECORDED.md"
"""The list of scenarios that cannot be recorded, with the reason for each; absent when there is none."""

TEST_MAP = RECORDINGS_DIR.parent / "TEST_MAP.md"
"""Each `am` test against the scenario that proves it, or `not recorded` with the reason."""

AM_TESTS = {
    "tests/e2e/test_production_wiring.py": [
        "test_run_card_drives_every_phase_under_a_fake_claude_and_the_board_says_done",
        "test_every_agent_ran_in_the_subtask_worktree",
        "test_the_worktree_is_clean_after_the_run",
        "test_the_brief_carries_the_result_path_and_the_schema",
        "test_the_spec_and_plan_documents_exist_where_the_phases_declared_them",
        "test_the_implement_commit_carries_a_plan_hash_trailer_review_agrees_with",
        "test_the_engine_authored_the_docs_commit_before_the_coder_ran",
        "test_the_run_went_through_the_pygents_walk",
        "test_a_critic_that_blocks_once_loops_back_and_the_run_finishes_done",
        "test_a_critic_that_blocks_twice_escalates_validation_at_the_critic",
        "test_both_critics_blocking_once_each_both_loop",
        "test_with_no_critic_block_no_brief_carries_a_feedback_section",
        "test_a_repo_that_ignores_the_documents_finishes_done_without_committing_them",
        "test_a_usage_limit_far_away_escalates_naming_the_reset_time",
        "test_a_usage_limit_hit_is_waited_out_and_the_same_phase_dispatches_again",
    ],
    "tests/e2e/test_story_run.py": [
        "test_a_story_with_an_open_blocker_is_refused_before_anything_is_written",
        "test_a_story_run_walks_only_its_story_and_the_next_story_roots_on_its_tip",
        "test_a_detached_story_run_reports_its_run_id_pauses_and_resumes_to_its_story",
    ],
    "tests/e2e/test_feed_contract.py": [
        "test_snapshot_then_follow_from_as_of_seq_has_no_gap_and_no_repeat",
        "test_cursor_above_head_resets_to_head",
        "test_cursor_at_head_is_not_a_reset",
        "test_replaced_database_has_a_new_store_id",
        "test_replaced_smaller_database_resets_and_has_a_new_store_id",
        "test_from_now_starts_at_head",
        "test_from_now_refusals",
        "test_since_seq_resumes_without_repeat",
    ],
    "tests/e2e/test_milestone_run.py": [
        "test_a_review_failure_stops_the_milestone_and_a_relaunch_finishes_it",
        "test_a_pygents_run_killed_in_plan_resumes_without_redispatching_explore_or_spec",
        "test_a_pygents_relaunch_continues_the_parked_card_from_its_checkpoint",
    ],
    "tests/e2e/test_milestone_resume.py": [
        "test_a_killed_milestone_resumes_where_it_stopped",
        "test_a_checkpoint_saved_under_another_task_refuses_the_resume_and_writes_nothing",
        "test_no_kill_switch_is_left_armed_for_later_tests",
    ],
    "tests/e2e/test_parallel_milestone.py": [
        "test_two_lanes_overlap_in_implement_and_the_milestone_finishes",
        "test_one_lane_runs_the_level_s_stories_one_after_the_other",
        "test_the_journal_of_a_two_lane_run_is_strictly_increasing_and_rebuilds_the_projection",
        "test_a_relaunch_after_the_escalation_finishes_and_skips_done_subtasks",
        "test_the_lanes_await_drive_subtask_async_on_the_runs_loop",
        "test_no_rendezvous_is_left_armed_for_later_tests",
    ],
    "tests/e2e/test_run_board.py": [
        "test_this_module_runs_in_the_default_suite_unmarked",
        "test_two_independent_milestones_both_finish",
        "test_a_blocked_by_pair_runs_in_order",
        "test_an_escalated_milestone_blocks_its_dependent_and_not_its_sibling",
        "test_one_shared_slot_runs_two_independent_milestones_one_after_the_other",
        "test_two_shared_slots_let_two_milestones_meet_inside_implement",
        "test_a_claim_on_a_later_milestone_refuses_the_whole_board_up_front",
        "test_a_two_open_blocker_milestone_refuses_the_whole_board_up_front",
        "test_a_blocked_milestone_stacks_on_its_blockers_integrate_branch",
        "test_a_three_milestone_chain_stacks_each_link_on_the_one_before",
        "test_a_relaunch_stacks_a_new_milestone_on_a_done_blockers_integrate_branch",
        "test_no_rendezvous_is_left_armed_for_later_tests",
    ],
    "tests/e2e/test_board_comments.py": [
        "test_the_brd_shim_fails_only_comment_calls_while_down",
        "test_board_down_run_ends_done_with_warnings_and_next_life_flushes",
        "test_no_brd_shim_is_left_armed_for_later_tests",
    ],
    "tests/e2e/test_integrate.py": [
        "test_stories_that_touch_different_files_integrate_with_no_resolver",
        "test_a_same_line_conflict_is_resolved_verified_and_left_on_the_integration_branch",
        "test_a_clean_merge_that_breaks_the_suite_escalates_at_integrate",
    ],
    "tests/e2e/test_detached_run.py": [
        "test_a_detached_milestone_run_outlives_its_parent_and_leaves_its_report",
        "test_a_detached_board_run_outlives_its_parent_and_leaves_its_report",
    ],
    "tests/e2e/test_detached_pause_resume.py": [
        "test_a_detached_milestone_run_is_watched_paused_and_resumed_to_done",
    ],
    "tests/e2e/test_detached_board_pause_resume.py": [
        "test_a_detached_board_is_watched_with_all_and_one_milestone_is_paused_and_resumed",
    ],
    "tests/e2e/test_live_control.py": [
        "test_a_paused_milestone_resumes_with_nothing_dispatched_twice",
        "test_a_cancelled_milestone_is_refused_by_resume_and_relaunched_from_scratch",
        "test_a_reset_of_a_paused_milestone_whose_worktree_was_removed_relaunches_it_from_worktree",
    ],
    "tests/e2e/test_agent_signals.py": [
        "test_without_isolation_the_agents_pkill_kills_a_matching_process_but_not_the_engine",
        "test_under_bwrap_an_agents_pkill_reaches_neither_the_engine_nor_the_stand_in",
        "test_under_bwrap_a_detached_engine_survives_its_agents_pkill",
    ],
    "tests/e2e/test_harness_timeout.py": [
        "test_a_harness_past_its_timeout_is_killed_and_a_resume_keeps_the_timeout",
    ],
    "tests/e2e/test_multi_process.py": [
        "test_am_returns_the_exit_code_and_the_parsed_envelope",
        "test_a_console_spawn_runs_am_through_a_script_calling_cli_entry",
        "test_a_console_spawned_run_with_verify_survives_the_argv_guard_reexec",
        "test_a_child_that_prints_no_envelope_fails_with_its_output",
        "test_the_child_env_inherits_the_tests_and_overlays_the_given_one",
        "test_wait_for_file_fails_fast_with_the_output_of_a_child_that_exited",
        "test_wait_for_file_fails_at_its_deadline_while_the_child_lives",
        "test_wait_for_file_returns_the_path_once_it_exists",
        "test_closing_kills_and_reaps_every_live_child",
        "test_the_hold_names_its_markers_by_the_fakes_short_id",
        "test_release_all_releases_every_held_card",
        "test_a_card_a_live_milestone_claims_is_refused_to_every_other_process",
        "test_two_milestones_with_different_prefixes_run_at_once_and_stay_apart",
        "test_a_second_milestone_on_a_prefix_in_use_is_refused_by_its_integration_branch",
        "test_resume_takes_over_a_killed_milestone_and_finishes_it",
    ],
    "tests/e2e/test_exactly_once.py": [
        "test_resume_after_implement_returns_adopts_it",
        "test_no_kill_switch_is_left_armed_for_later_tests",
    ],
    "tests/e2e/test_store_contention.py": [
        "test_am_run_blocked_past_the_retry_budget_is_a_store_busy_envelope_at_exit_3",
        "test_two_am_processes_on_different_runs_keep_every_event_in_order",
    ],
    "tests/test_cli_read_only.py": [
        "test_runs_on_an_unknown_repo_is_empty_and_creates_nothing",
        "test_status_of_a_run_on_an_unknown_repo_refuses_and_creates_nothing",
        "test_status_without_a_run_id_on_an_unknown_repo_refuses_and_creates_nothing",
        "test_runs_and_status_on_a_database_without_a_store_id_report_null_and_write_nothing",
        "test_logs_on_an_unknown_repo_refuses_and_creates_nothing",
        "test_watch_of_an_unknown_run_refuses_and_creates_nothing",
        "test_watch_all_creates_nothing",
        "test_a_milestone_dry_run_on_an_unknown_repo_creates_nothing",
        "test_readers_see_a_run_while_a_writer_holds_a_write_transaction",
        "test_a_writer_still_creates_the_projection",
        "test_project_run_hides_a_run_another_project_recorded_in_the_same_file",
        "test_runs_and_status_of_one_repo_never_show_another_repos_run",
        "test_a_run_of_another_repo_is_an_unknown_run_and_nothing_is_written",
        "test_runs_all_projects_lists_every_repos_runs_and_writes_nothing",
        "test_runs_all_projects_ignores_a_repo_dir_that_does_not_exist",
        "test_runs_before_another_repos_run_is_unknown_unless_all_projects",
        "test_runs_all_projects_with_no_database_is_empty_and_creates_nothing",
        "test_runs_on_a_newer_machine_database_is_a_store_schema_error",
        "test_every_store_command_refuses_an_unmigrated_machine_and_writes_nothing",
        "test_export_refuses_an_unmigrated_machine_and_writes_nothing",
        "test_export_of_an_unknown_run_creates_nothing",
        "test_status_of_another_repos_run_without_repo_dir_reports_it_and_writes_nothing",
        "test_status_run_without_repo_dir_from_a_cwd_with_no_project_reports_it",
        "test_status_of_an_unknown_run_without_repo_dir_refuses_and_creates_nothing",
        "test_events_of_a_run_on_an_unknown_repo_refuses_and_creates_nothing",
        "test_events_escalations_on_an_unknown_repo_is_empty_and_creates_nothing",
        "test_status_run_without_repo_dir_refuses_an_unmigrated_machine",
        "test_status_without_run_id_or_repo_dir_reports_the_cwd_repos_latest",
        "test_status_run_with_a_relative_or_home_repo_dir_stays_scoped",
        "test_status_run_with_a_repo_dir_that_is_not_a_directory_is_a_repo_dir_error",
        "test_status_run_without_repo_dir_reports_a_run_whose_project_row_is_missing",
        "test_status_of_an_unknown_run_without_repo_dir_honours_pretty",
    ],
    "tests/test_cli_backup.py": [
        "test_backup_prints_path_and_size_envelope",
        "test_backup_without_out_writes_the_stamped_default",
        "test_backup_over_an_existing_file_is_a_refusal_envelope_at_exit_3",
        "test_backup_without_a_database_is_a_refusal_envelope_at_exit_3",
        "test_backup_pretty_indents_the_envelope",
    ],
}
"""The test functions of the `am` files cards 03.0.2.1 to 03.0.2.7 re-express, by
file, in each file's order."""

CONTRACT_TESTS = {
    "tests/test_cli.py": [
        "test_error_envelope_carries_the_exception_class_name_and_message",
        "test_an_unknown_card_is_an_envelope_with_brds_own_message",
        "test_a_parentless_card_is_refused_before_a_run_exists",
        "test_a_failing_parent_lookup_is_an_envelope_and_leaves_no_run_directory",
        "test_a_repo_dir_that_is_not_a_directory_is_an_envelope",
        "test_a_card_id_that_is_not_a_uuid_is_an_envelope_not_a_traceback",
        "test_an_engine_error_escaping_the_walk_reaches_the_operator",
        "test_run_without_branch_prefix_is_a_usage_error_not_an_envelope",
        "test_a_story_cycle_from_the_board_is_an_envelope_naming_both_stories",
        "test_a_story_cycle_in_the_census_is_named_as_a_trail_by_the_dag_check",
        "test_an_unknown_milestone_is_an_envelope",
        "test_a_milestone_dry_run_with_a_missing_repo_dir_is_an_envelope",
        "test_a_milestone_dry_run_outside_a_brd_project_is_a_board_error",
        "test_bad_run_targets_are_usage_errors_that_start_nothing",
        "test_bad_board_targets_are_usage_errors_that_start_nothing",
        "test_the_run_examples_and_help_show_the_board_mode",
        "test_status_for_an_unknown_run_id_is_an_envelope",
        "test_status_with_no_run_id_against_a_project_with_no_runs_is_an_envelope",
        "test_status_error_paths_are_unchanged_and_close_the_snapshot",
        "test_runs_before_without_limit_is_refused_before_the_database_is_opened",
        "test_runs_limit_below_one_is_refused",
        "test_runs_before_neither_a_run_id_nor_a_timestamp_is_an_unknown_run",
        "test_runs_before_a_run_on_a_repo_with_no_project_is_unknown",
        "test_a_missing_repo_dir_is_an_envelope_for_both_read_commands",
        "test_a_repo_dir_that_is_a_file_is_an_envelope_for_both_commands",
        "test_events_unknown_run_refuses",
        "test_events_rejects_limit_below_one_before_opening_the_db",
        "test_events_rejects_negative_after_seq_before_opening_the_db",
        "test_events_ignores_the_working_directory",
        "test_events_tail_and_before_seq_of_an_unknown_run_refuse",
        "test_events_rejects_tail_and_before_seq_below_one_before_opening_the_db",
        "test_events_rejects_conflicting_paging_flags_before_opening_the_db",
        "test_events_value_checks_come_before_combination_checks",
        "test_events_refuses_a_bad_form_before_opening_the_db",
        "test_logs_for_an_unknown_run_is_an_envelope",
        "test_logs_for_a_card_that_is_not_in_the_run_is_an_envelope",
        "test_logs_for_an_unknown_phase_or_attempt_is_an_envelope",
        "test_logs_with_a_repo_dir_that_is_not_a_directory_is_an_envelope",
        "test_logs_for_a_deterministic_phase_with_no_attempt_on_disk_is_an_envelope",
        "test_logs_for_a_deterministic_phase_names_the_attempts_it_has",
        "test_resume_of_an_unknown_run_is_an_envelope",
        "test_resume_of_a_run_with_nothing_in_flight_is_an_envelope",
        "test_resume_with_a_repo_dir_that_is_not_a_directory_is_an_envelope",
        "test_a_refused_task_resume_with_a_differing_verify_says_nothing_of_the_suite",
        "test_a_refused_resume_with_a_differing_verify_leaves_the_record_unchanged",
        "test_a_pygents_resume_across_a_workflow_change_is_an_envelope_at_exit_three",
        "test_the_removed_engine_flag_is_a_usage_error_that_starts_nothing",
        "test_the_help_offers_no_engine_flag",
        "test_resume_help_says_the_recorded_suite_is_used",
        "test_a_milestone_resume_across_a_workflow_change_is_exit_three_and_writes_nothing",
        "test_resuming_a_finished_milestone_run_is_exit_three_and_writes_nothing",
        "test_a_request_to_an_unknown_run_is_refused",
        "test_a_request_to_a_run_that_is_not_started_is_refused_and_names_its_status",
        "test_a_request_to_a_started_run_with_no_live_lease_is_refused",
        "test_a_request_to_a_run_whose_window_has_closed_is_refused",
        "test_a_dead_lease_is_refused_as_dead_even_when_its_window_has_closed",
        "test_resume_refuses_run_canceled_in_either_spelling",
        "test_resume_refuses_a_run_whose_lease_is_live_and_writes_nothing",
        "test_a_cancelled_card_run_closes_the_run_and_resume_refuses_it",
        "test_a_resumed_card_run_cancelled_mid_phase_is_closed_for_good",
        "test_a_card_run_is_refused_while_another_live_run_claims_the_card",
        "test_a_claim_taken_after_the_preflight_is_refused_leaving_no_run_dir",
        "test_a_lease_lost_mid_walk_is_an_envelope_at_exit_3",
        "test_a_busy_store_mid_walk_is_a_store_busy_envelope_at_exit_3",
        "test_a_resume_refuses_a_card_another_live_run_claims_and_writes_nothing",
        "test_watch_refuses_a_negative_since",
        "test_watch_unknown_run_refuses_and_creates_nothing",
        "test_watch_path_like_run_ids_are_unknown_runs",
        "test_watch_selector_refusals",
        "test_watch_follow_refusal_prints_envelope_and_no_stream",
        "test_watch_follow_start_read_failure_is_an_envelope",
        "test_watch_from_now_refused_with_since",
        "test_watch_from_now_keeps_existing_refusals_and_since_zero",
        "test_watch_since_seq_one_shot_resumes_after_gseq",
        "test_watch_from_now_refused_with_since_seq",
        "test_watch_since_seq_negative_refused",
        "test_detach_with_dry_run_is_a_usage_error_that_detaches_nothing",
        "test_the_detached_child_reports_a_handled_error_and_releases",
        "test_reset_refuses_an_unknown_run_and_creates_no_run_directory",
        "test_reset_refuses_a_run_whose_lease_is_live_and_points_at_am_cancel",
        "test_reset_refuses_a_finished_run_and_writes_nothing",
        "test_reset_is_refused_at_take_lease_when_a_live_holder_slips_past_the_check",
        "test_reset_rereads_the_status_under_the_lease_and_never_overwrites_done",
        "test_a_cancel_of_a_dead_run_points_at_am_resume_and_am_reset",
        "test_resume_refuses_a_reset_run_as_cancelled_and_writes_nothing",
        "test_a_parentless_card_is_refused_the_same_with_or_without_detach",
        "test_a_claimed_card_is_refused_the_same_with_or_without_detach",
        "test_run_help_and_examples_document_detach",
        "test_story_usage_errors_exit_2_and_dispatch_nothing",
        "test_run_help_and_examples_document_the_story_option",
        "test_verify_from_env_with_the_variable_unset_is_a_usage_error",
        "test_verify_from_env_with_a_bad_value_is_a_usage_error_that_never_echoes_it",
        "test_resume_verify_from_env_with_a_bad_value_is_a_usage_error",
        "test_verify_from_env_and_verify_together_are_a_usage_error",
        "test_verify_from_env_is_hidden_from_help",
        "test_run_refuses_an_unknown_isolation_mode_as_a_usage_error",
        "test_an_isolation_mode_this_host_cannot_start_is_refused_before_anything_is_written",
        "test_a_resume_whose_recorded_mode_cannot_start_is_refused_and_writes_nothing",
        "test_resume_isolation_accepts_only_none",
        "test_run_refuses_a_bad_harness_timeout_with_exit_2_and_calls_nothing",
        "test_run_refuses_an_unknown_phase_and_lists_the_agent_phases",
        "test_a_milestone_run_lists_resolve_among_the_agent_phases",
        "test_run_dry_run_still_refuses_a_malformed_harness_timeout",
        "test_a_bad_run_target_is_refused_before_the_harness_timeout",
        "test_resume_refuses_a_bad_harness_timeout_with_exit_2_and_loads_nothing",
        "test_am_resume_of_a_task_run_refuses_resolve_with_exit_2_and_writes_nothing",
        "test_journal_check_with_any_arguments_is_no_such_command",
        "test_help_lists_no_journal_check",
    ],
}
"""The command-contract subset of the pinned `am`'s `tests/test_cli.py`, in file order: the tests that assert a
`--help` text, an exit 2 or a refusal envelope by its error type. The file's other tests drive `am` in-process and are
mapped by the engine milestones that carry the code they test."""

UNRECORDED = {
    ("tests/e2e/test_production_wiring.py", "test_the_run_went_through_the_pygents_walk"): "wiring_pygents_walk",
    (
        "tests/e2e/test_milestone_resume.py",
        "test_a_checkpoint_saved_under_another_task_refuses_the_resume_and_writes_nothing",
    ): "resume_stale_checkpoint",
    ("tests/e2e/test_milestone_resume.py", "test_no_kill_switch_is_left_armed_for_later_tests"): None,
    ("tests/e2e/test_parallel_milestone.py", "test_the_lanes_await_drive_subtask_async_on_the_runs_loop"): "parallel_lanes_await_async",
    ("tests/e2e/test_parallel_milestone.py", "test_no_rendezvous_is_left_armed_for_later_tests"): None,
    ("tests/e2e/test_run_board.py", "test_this_module_runs_in_the_default_suite_unmarked"): None,
    ("tests/e2e/test_run_board.py", "test_no_rendezvous_is_left_armed_for_later_tests"): None,
    ("tests/e2e/test_board_comments.py", "test_no_brd_shim_is_left_armed_for_later_tests"): None,
    ("tests/e2e/test_multi_process.py", "test_a_child_that_prints_no_envelope_fails_with_its_output"): None,
    ("tests/e2e/test_multi_process.py", "test_the_child_env_inherits_the_tests_and_overlays_the_given_one"): None,
    ("tests/e2e/test_multi_process.py", "test_wait_for_file_fails_fast_with_the_output_of_a_child_that_exited"): None,
    ("tests/e2e/test_multi_process.py", "test_wait_for_file_fails_at_its_deadline_while_the_child_lives"): None,
    ("tests/e2e/test_multi_process.py", "test_wait_for_file_returns_the_path_once_it_exists"): None,
    ("tests/e2e/test_multi_process.py", "test_closing_kills_and_reaps_every_live_child"): None,
    ("tests/e2e/test_multi_process.py", "test_the_hold_names_its_markers_by_the_fakes_short_id"): None,
    ("tests/e2e/test_multi_process.py", "test_release_all_releases_every_held_card"): None,
    ("tests/e2e/test_exactly_once.py", "test_resume_after_implement_returns_adopts_it"): "exactly_once_adopt_implement",
    ("tests/e2e/test_exactly_once.py", "test_no_kill_switch_is_left_armed_for_later_tests"): None,
    ("tests/test_cli.py", "test_a_failing_parent_lookup_is_an_envelope_and_leaves_no_run_directory"): "contract_in_process_fault",
    ("tests/test_cli.py", "test_a_card_id_that_is_not_a_uuid_is_an_envelope_not_a_traceback"): "contract_non_uuid_card",
    ("tests/test_cli.py", "test_an_engine_error_escaping_the_walk_reaches_the_operator"): "contract_in_process_fault",
    ("tests/test_cli.py", "test_a_story_cycle_from_the_board_is_an_envelope_naming_both_stories"): "contract_story_cycle",
    ("tests/test_cli.py", "test_a_story_cycle_in_the_census_is_named_as_a_trail_by_the_dag_check"): "contract_story_cycle",
    ("tests/test_cli.py", "test_status_error_paths_are_unchanged_and_close_the_snapshot"): "contract_in_process_fault",
    ("tests/test_cli.py", "test_a_refused_task_resume_with_a_differing_verify_says_nothing_of_the_suite"): "contract_checkpoint_mismatch",
    ("tests/test_cli.py", "test_a_refused_resume_with_a_differing_verify_leaves_the_record_unchanged"): "contract_checkpoint_mismatch",
    ("tests/test_cli.py", "test_a_pygents_resume_across_a_workflow_change_is_an_envelope_at_exit_three"): "contract_checkpoint_mismatch",
    (
        "tests/test_cli.py",
        "test_a_milestone_resume_across_a_workflow_change_is_exit_three_and_writes_nothing",
    ): "contract_checkpoint_mismatch",
    ("tests/test_cli.py", "test_a_request_to_a_run_whose_window_has_closed_is_refused"): "contract_finishing_window",
    ("tests/test_cli.py", "test_a_dead_lease_is_refused_as_dead_even_when_its_window_has_closed"): "contract_finishing_window",
    ("tests/test_cli.py", "test_a_claim_taken_after_the_preflight_is_refused_leaving_no_run_dir"): "contract_in_process_fault",
    ("tests/test_cli.py", "test_a_lease_lost_mid_walk_is_an_envelope_at_exit_3"): "contract_in_process_fault",
    ("tests/test_cli.py", "test_watch_follow_start_read_failure_is_an_envelope"): "contract_in_process_fault",
    ("tests/test_cli.py", "test_the_detached_child_reports_a_handled_error_and_releases"): "contract_in_process_fault",
    ("tests/test_cli.py", "test_reset_is_refused_at_take_lease_when_a_live_holder_slips_past_the_check"): "contract_in_process_fault",
    ("tests/test_cli.py", "test_reset_rereads_the_status_under_the_lease_and_never_overwrites_done"): "contract_in_process_fault",
    ("tests/test_cli.py", "test_an_isolation_mode_this_host_cannot_start_is_refused_before_anything_is_written"): "contract_isolation_host",
    ("tests/test_cli.py", "test_a_resume_whose_recorded_mode_cannot_start_is_refused_and_writes_nothing"): "contract_isolation_host",
    (
        "tests/test_cli_read_only.py",
        "test_runs_and_status_on_a_database_without_a_store_id_report_null_and_write_nothing",
    ): "contract_private_schema",
    ("tests/test_cli_read_only.py", "test_runs_on_a_newer_machine_database_is_a_store_schema_error"): "contract_private_schema",
    ("tests/test_cli_read_only.py", "test_every_store_command_refuses_an_unmigrated_machine_and_writes_nothing"): "contract_legacy_store",
    ("tests/test_cli_read_only.py", "test_export_refuses_an_unmigrated_machine_and_writes_nothing"): "contract_not_carried",
    ("tests/test_cli_read_only.py", "test_export_of_an_unknown_run_creates_nothing"): "contract_not_carried",
    ("tests/test_cli_read_only.py", "test_status_run_without_repo_dir_refuses_an_unmigrated_machine"): "contract_legacy_store",
    ("tests/test_cli_read_only.py", "test_status_run_with_a_relative_or_home_repo_dir_stays_scoped"): "contract_home_repo_dir",
    (
        "tests/test_cli_read_only.py",
        "test_status_run_without_repo_dir_reports_a_run_whose_project_row_is_missing",
    ): "contract_private_schema",
}
"""Each `am` test the map leaves `not recorded`, by `(file, test)`, in map order, with the `NOT_RECORDED.md` entry its row
cites; None for a hygiene test of `am`'s own process, which has no scenario and so no entry."""

MAP_ROW = re.compile(r"^\| `(?P<test>test_\w+)(?:\[[^\]]+\])?` \| (?P<scenario>`\w+`|not recorded) \| (?P<proof>.+) \|$")
"""One row of a test map table: the `am` test, its scenario or `not recorded`, and what proves it."""

RAW_VALUES = [
    ("a uuid", re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")),
    ("a run id", re.compile(r"\d{8}T\d{6}Z-[0-9a-f]{8}")),
    ("a time", re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(\.\d{1,6})?(Z|[+-]\d{2}:\d{2})?")),
    ("a sha", re.compile(r"(?<![A-Za-z0-9])[0-9a-f]{40}(?![A-Za-z0-9])")),
    ("a 32-hex token", re.compile(r"(?<![A-Za-z0-9])[0-9a-f]{32}(?![A-Za-z0-9])")),
    ("a /tmp/ path", re.compile(r"/tmp/")),
    ("a live run's raw pid", re.compile(r"in pid \d+ on ")),
    ("a dead lease's raw pid", re.compile(r"held by pid \d+ on ")),
]
"""What a masked recording never holds, outside `am.commit`, each with the words a failure names it by."""

FIELD_PLACEHOLDERS = {"pid": re.compile(r"<pid:\d+>"), "host": re.compile(r"<host>"), "duration": re.compile(r"<duration>")}
"""The only string each masked field may hold; null is kept too."""

MASK_PLACEHOLDERS = ["<tmp>", "<run:1>", "<uuid:3>", "<uuid8:3>", "<time:1:", "<sha:1>", "<hex32:1>", "<pid:1>", "<host>", "<duration>"]
"""One placeholder of each mask `one_card_run` meets, all of which its masked recording holds; it meets no `timeout-seconds`,
no `stale-stamp` and no `docs-scratch`."""


def _texts(value, path):
    if isinstance(value, str):
        yield path, value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield f"{path}.{key} (the key)", key
            yield from _texts(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from _texts(item, f"{path}[{index}]")


def _masked_fields(value, path):
    if isinstance(value, dict):
        for key, item in value.items():
            if key in FIELD_PLACEHOLDERS:
                yield f"{path}.{key}", key, item
            yield from _masked_fields(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from _masked_fields(item, f"{path}[{index}]")


def _raw_values(value, stem):
    body = {key: item for key, item in value.items() if key != "am"}
    patterns = [*RAW_VALUES, ("the sandbox's folder name", re.compile(re.escape(f"unlit-{stem}-")))]
    for path, text in _texts(body, "recording"):
        for words, pattern in patterns:
            found = pattern.search(text)
            if found:
                yield f"{path} holds {words}: {found.group(0)!r}"
    for path, key, item in _masked_fields(body, "recording"):
        if item is not None and not (isinstance(item, str) and FIELD_PLACEHOLDERS[key].fullmatch(item)):
            yield f"{path} is {item!r}, not a placeholder"


def test_at_least_one_recording_is_committed():
    assert RECORDINGS != []


@pytest.mark.parametrize("path", [pytest.param(path, id=path.name) for path in RECORDINGS])
def test_each_recording_is_well_formed(path):
    found = problems(load(path), path.stem)

    assert found == [], "\n".join([f"{path.name}:", *found])


@pytest.mark.parametrize("path", [pytest.param(path, id=path.name) for path in RECORDINGS])
def test_each_recording_is_in_canonical_text(path):
    assert path.read_text(encoding="utf-8") == dump(load(path)), f"{path.name} is not in dump's canonical text"


@pytest.mark.parametrize("path", [pytest.param(path, id=path.name) for path in RECORDINGS])
def test_each_recording_holds_no_raw_varying_value(path):
    found = next(_raw_values(load(path), path.stem), None)

    assert found is None, f"{path.name}: {found}"


def test_the_one_card_recording_shows_each_mask():
    text = (RECORDINGS_DIR / "one_card_run.json").read_text(encoding="utf-8")

    assert [placeholder for placeholder in MASK_PLACEHOLDERS if placeholder not in text] == []


def test_each_recording_names_a_registered_scenario():
    assert [path.stem for path in RECORDINGS if path.stem not in SCENARIOS] == []


def test_the_one_card_recording_shows_a_passing_run():
    assert one_card_run_failures(load(RECORDINGS_DIR / "one_card_run.json")) == []


def test_a_one_card_recording_with_an_escalated_run_fails_its_checks():
    escalated = copy.deepcopy(load(RECORDINGS_DIR / "one_card_run.json"))
    escalated["commands"][0]["envelope"]["data"]["status"] = "escalated"

    assert one_card_run_failures(escalated) == ["run: data.status is 'escalated', expected 'done'"]


def test_no_scenario_is_both_recorded_and_listed_as_not_recorded():
    listed = NOT_RECORDED.read_text(encoding="utf-8").splitlines() if NOT_RECORDED.exists() else []

    assert [path.stem for path in RECORDINGS if f"## {path.stem}" in listed] == []


def test_a_one_card_recording_whose_agent_log_read_was_refused_fails_its_checks():
    refused = copy.deepcopy(load(RECORDINGS_DIR / "one_card_run.json"))
    read = next(entry for entry in refused["reads"]["logs"] if "--attempt" in entry["argv"])
    read["exit_code"] = 3
    read["envelope"] = {"ok": False, "error": {"type": "UnknownAttemptError", "message": "no attempt"}}

    failures = one_card_run_failures(refused)

    assert len(failures) == 1
    assert failures[0].startswith(f"am {' '.join(read['argv'])}: exit 3")
    assert failures[0].endswith("expected ok")


def _phase(value, kind):
    return next(phase for phase in value["final_status"]["stories"][0]["subtasks"][0]["phases"] if phase["kind"] == kind)


def _refuse(entry, error_type):
    entry["exit_code"] = 3
    entry["envelope"] = {"ok": False, "error": {"type": error_type, "message": "refused"}}


def _branch(value):
    return value["commands"][0]["envelope"]["data"]["branch"]


def _subtask_change(value):
    subtask = value["cards"]["subtask"]
    return next(change for change in value["board"]["changes"] if change["id"] == subtask)


@pytest.mark.parametrize(
    "change, start",
    [
        pytest.param(
            lambda r: r["commands"][0]["envelope"]["data"].update(failed_phase="verify"),
            "run: data.failed_phase",
            id="a run with a failed phase fails",
        ),
        pytest.param(lambda r: r["commands"][0].update(exit_code=1), "run: exit 1", id="a run that exits 1 fails"),
        pytest.param(lambda r: _refuse(r["reads"]["status"], "E"), "status: exit 3", id="a refused status read fails"),
        pytest.param(lambda r: _refuse(r["reads"]["runs"], "E"), "runs: exit 3", id="a refused runs read fails"),
        pytest.param(lambda r: _refuse(r["reads"]["events"], "E"), "events: exit 3", id="a refused events read fails"),
        pytest.param(lambda r: r["final_status"].update(run="failed"), "final_status.run", id="a run not done fails"),
        pytest.param(
            lambda r: r["final_status"]["stories"][0]["subtasks"].append({"card_id": "x", "status": "done", "phases": []}),
            "final_status: [2] subtasks",
            id="a second subtask fails",
        ),
        pytest.param(
            lambda r: r["final_status"]["stories"][0].update(status="escalated"), "story ", id="a story not done fails"
        ),
        pytest.param(
            lambda r: r["final_status"]["stories"][0]["subtasks"][0].update(status="escalated"),
            "subtask ",
            id="a subtask not done fails",
        ),
        pytest.param(lambda r: _phase(r, "agent").update(status="failed"), "phase ", id="a phase not done fails"),
        pytest.param(
            lambda r: _phase(r, "agent")["attempts"][0].update(exit_code=1),
            "phase ",
            id="an attempt that exits 1 fails",
        ),
        pytest.param(lambda r: r["events"][1].update(seq=5), "events: seq", id="an event seq that skips fails"),
        pytest.param(
            lambda r: r["events"][1].update(gseq=r["events"][0]["gseq"]),
            "events: gseq",
            id="a gseq that does not increase fails",
        ),
        pytest.param(lambda r: r["events"][0].update(event="nope"), "events: unknown kinds", id="an unknown event kind fails"),
        pytest.param(lambda r: r["board"]["after"][0].update(status="todo"), "board.after", id="a card not done fails"),
        pytest.param(
            lambda r: _subtask_change(r).update(comments_added=[]),
            "board: the subtask gained",
            id="a subtask without am's comment fails",
        ),
        pytest.param(
            lambda r: _subtask_change(r)["comments_added"][0].update(author="someone"),
            "board: the subtask gained",
            id="a comment by another author fails",
        ),
        pytest.param(
            lambda r: _subtask_change(r)["comments_added"][0].update(body="no key"),
            "board: the subtask gained",
            id="a comment without the am key fails",
        ),
        pytest.param(
            lambda r: r["git"]["changes"]["created"].append("stray"),
            "git.changes.created",
            id="a branch created besides the run's fails",
        ),
        pytest.param(
            lambda r: r["git"]["after"]["branches"].update(main="0" * 40), "git: main moved", id="a moved main fails"
        ),
        pytest.param(
            lambda r: r["git"]["after"]["contains"].update({_branch(r): []}),
            "git.after.contains",
            id="a run branch that does not hold main fails",
        ),
        pytest.param(
            lambda r: _refuse(next(e for e in r["reads"]["logs"] if "--attempt" not in e["argv"] and e["exit_code"] == 3), "E"),
            "am logs",
            id="a deterministic log read refused with another error fails",
        ),
    ],
)
def test_each_pass_check_of_one_card_run_names_its_failure(change, start):
    value = copy.deepcopy(load(RECORDINGS_DIR / "one_card_run.json"))
    change(value)

    failures = one_card_run_failures(value)

    assert len(failures) == 1, failures
    assert failures[0].startswith(start), failures


@pytest.mark.parametrize("path", [pytest.param(path, id=path.name) for path in RECORDINGS])
def test_each_recording_passes_its_check(path):
    assert CHECKS[path.stem](load(path)) == []


def _map_sections():
    sections, current = {}, None
    for line in TEST_MAP.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            current = sections.setdefault(line[3:].strip(), [])
        elif current is not None and MAP_ROW.match(line):
            current.append(MAP_ROW.match(line).groupdict())
    return sections


def test_the_map_has_a_row_for_every_am_test_in_its_order():
    sections = _map_sections()

    for file, tests in {**AM_TESTS, **CONTRACT_TESTS}.items():
        assert list(dict.fromkeys(row["test"] for row in sections[file])) == tests, file


def test_every_scenario_the_map_names_is_recorded_and_every_recording_is_mapped():
    named = {row["scenario"].strip("`") for rows in _map_sections().values() for row in rows if row["scenario"] != "not recorded"}
    recorded = {path.stem for path in RECORDINGS}

    assert sorted(named - recorded) == []
    assert sorted(recorded - named - {"one_card_run"}) == []


SEAM_ENTRY_PREFIXES = ("launcher: ", "steps: ", "steps, in part: ")
"""The headings of `NOT_RECORDED.md` that list a seam case, not a scenario (see `test_seam_recordings.py`)."""


def test_every_test_left_unrecorded_has_a_reason_and_an_entry():
    rows = [(section, row) for section, found in _map_sections().items() for row in found if row["scenario"] == "not recorded"]
    headings = [line[3:] for line in NOT_RECORDED.read_text(encoding="utf-8").splitlines() if line.startswith("## ")]
    listed = [name for name in headings if not name.startswith(SEAM_ENTRY_PREFIXES)]

    assert [(section, row["test"]) for section, row in rows] == list(UNRECORDED)
    for section, row in rows:
        cited = [name for name in listed if f"`{name}`" in row["proof"]]
        assert cited == [name for name in [UNRECORDED[(section, row["test"])]] if name is not None], row["test"]
    assert sorted(listed) == sorted({name for name in UNRECORDED.values() if name is not None})
    assert [name for name in listed if name in SCENARIOS] == []


LANE_RECORDINGS = (
    "milestone_parked_continues",
    "resume_killed_milestone",
    "parallel_two_lanes",
    "parallel_relaunch_after_escalation",
    "board_two_independent",
    "board_escalated_blocks_dependent",
    "board_one_slot",
    "integrate_clean",
    "integrate_conflict_resolved",
    "integrate_red_suite",
    "detached_board_pause_resume",
    "live_pause_resume",
    "live_cancel_relaunch",
    "live_reset_relaunch",
    "multi_two_prefixes",
    "store_two_processes_in_order",
)
"""The recordings made in the lane form or the board form: their lanes or runs ran at once."""


@pytest.mark.parametrize("name", LANE_RECORDINGS)
def test_the_lane_recordings_hold_their_properties(name):
    path = RECORDINGS_DIR / f"{name}.json"
    value = load(path)

    assert value["observed"]["order"] == "lanes"
    assert "<time:" not in path.read_text(encoding="utf-8")
    assert [held for properties in value["observed"]["properties"] for held in properties.values() if held is not True] == []


def test_the_one_lane_recording_has_story_a_before_story_b():
    value = load(RECORDINGS_DIR / "parallel_one_lane.json")

    assert value["observed"]["properties"][0]["a_before_b"] is True


def test_not_recorded_names_each_entry_once():
    listed = [line[3:] for line in NOT_RECORDED.read_text(encoding="utf-8").splitlines() if line.startswith("## ")]

    assert sorted({name for name in listed if listed.count(name) > 1}) == []
