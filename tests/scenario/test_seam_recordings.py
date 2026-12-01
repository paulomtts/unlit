"""Every committed seam recording, read without `am`: well formed, canonical, of a registered seam, masked, and passing."""

import re

import pytest

from tests.scenario.recording import RECORDINGS_DIR, dump, load
from tests.scenario.seam_recorder import SEAMS, launcher_failures
from tests.scenario.seam_recording import SEAMS_DIR, problems
from tests.scenario.steps_cases import steps_failures

SEAM_RECORDINGS = sorted(SEAMS_DIR.glob("*.json"))
"""The committed seam recordings, by file name."""

NOT_RECORDED = RECORDINGS_DIR.parent / "NOT_RECORDED.md"
"""The list of what cannot be recorded, with the reason for each."""

LAUNCHER_NOT_RECORDED = [
    "test_kill_tree_is_public_and_the_old_name_is_an_alias",
    "test_only_the_grandchild_kill_launcher_test_is_soak",
    "test_every_launcher_literal_member_is_accounted_for",
    "test_the_isolating_launchers_hand_run_direct_the_wrapped_argv",
    "test_the_isolating_launchers_receive_the_bridge_spawn_hook",
    "test_an_empty_argv_never_reaches_run_direct",
    "test_probe_without_a_runner_uses_the_default_runner",
]
"""Every `## launcher: <name>` heading `NOT_RECORDED.md` may hold: the pin tests the driver cannot reproduce from outside."""

STEPS_NOT_RECORDED = [
    "test_every_spelling_of_one_repository_shares_one_lock",
    "test_different_repositories_get_different_locks",
    "test_concurrent_first_lookups_all_get_the_same_lock",
    "test_the_repository_lock_is_reentrant",
    "test_git_lock_is_keyed_by_the_resolved_repository",
    "test_worktree_add_waits_for_the_git_lock_of_another_process",
    "test_a_git_lock_timeout_propagates_and_no_worktree_is_added",
    "test_run_suite_takes_explore_by_name_before_the_keyword_only_runner",
    "test_the_marker_is_the_exact_literal_validate_writes",
    "test_an_already_short_lowercase_id_passes_straight_through",
    "test_a_card_mapping_or_object_resolves_via_its_id_field",
    "test_the_plans_dir_defaults_under_the_repo_and_an_explicit_one_wins",
    "test_concurrent_rollups_reach_done",
    "test_a_rollup_waits_for_another_process_holding_the_board_lock",
    "test_a_board_lock_timeout_propagates_before_any_brd_call",
    "test_a_failed_rollup_releases_the_board_flock",
    "test_the_board_lock_is_one_per_resolved_repository_and_defaults_to_the_cwd",
    "test_set_status_never_overwrites_a_terminal_card[MERGED]",
]
"""Every `## steps: <name>` heading `NOT_RECORDED.md` may hold: the pin tests the steps driver does not record."""

STEPS_IN_PART = {
    "test_a_missing_git_executable_becomes_a_git_error": "worktree.a_missing_git_executable_becomes_a_git_error",
    "test_a_different_repository_is_never_blocked_by_this_ones_lock": "worktree.a_different_repository_is_never_blocked_by_this_ones_lock",
    "test_an_existing_worktree_takes_no_lock": "worktree.an_existing_worktree_takes_no_lock",
    "test_a_failed_add_releases_the_repository_lock": "worktree.a_failed_add_releases_the_repository_lock",
    "test_a_same_branch_at_a_different_path_surfaces_gits_error_and_frees_the_lock": (
        "worktree.a_same_branch_at_a_different_path_surfaces_gits_error_and_frees_the_lock"
    ),
    "test_a_stale_path_now_occupied_by_a_file_surfaces_gits_error_and_frees_the_lock": (
        "worktree.a_stale_path_now_occupied_by_a_file_surfaces_gits_error_and_frees_the_lock"
    ),
    "test_a_stale_path_never_forces_a_branch_already_live_at_another_path": (
        "worktree.a_stale_path_never_forces_a_branch_already_live_at_another_path"
    ),
    "test_a_branch_holding_only_an_older_plans_commits_is_preserved_and_recreated": (
        "stale_base.a_branch_holding_only_an_older_plans_commits_is_preserved_and_recreated"
    ),
    "test_a_stale_branch_is_recreated_on_the_fetched_base": "stale_base.a_stale_branch_is_recreated_on_the_fetched_base",
    "test_a_command_string_is_split_into_argv_and_never_handed_to_a_shell": (
        "verify.a_command_string_is_split_into_argv_and_never_handed_to_a_shell"
    ),
    "test_a_real_command_that_merely_starts_with_none_letters_still_runs": (
        "verify.a_real_command_that_merely_starts_with_none_letters_still_runs"
    ),
    "test_an_unlaunchable_typecheck_raises_verify_error": "verify.an_unlaunchable_typecheck_raises_verify_error",
    "test_the_engine_binds_the_real_explore_dump_into_the_run": "verify.the_engine_binds_the_real_explore_dump_into_the_run",
    "test_the_engine_binds_no_explore_when_the_workflow_has_no_explore_phase": (
        "verify.the_engine_binds_no_explore_when_the_workflow_has_no_explore_phase"
    ),
    "test_both_ids_reach_every_planned_command_including_explore_extras": (
        "verify.both_ids_reach_every_planned_command_including_explore_extras"
    ),
    "test_a_full_uuid_resolves_through_dag_short_id": "plan_check.a_full_uuid_resolves_through_dag_short_id",
    "test_an_uppercase_or_malformed_card_id_raises_rather_than_matching_nothing": (
        "plan_check.an_uppercase_or_malformed_card_id_raises_rather_than_matching_nothing"
    ),
    "test_neither_plans_dir_nor_repo_dir_is_a_caller_bug_not_a_first_run": (
        "plan_check.neither_plans_dir_nor_repo_dir_is_a_caller_bug_not_a_first_run"
    ),
    "test_a_bad_argument_raises_value_error_before_any_git_runs": (
        "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides6"
    ),
    "test_the_whole_rollup_walk_runs_under_the_board_lock": "rollup.the_whole_rollup_walk_runs_under_the_board_lock",
    "test_the_card_write_and_whole_walk_are_one_critical_section": "rollup.the_card_write_and_whole_walk_are_one_critical_section",
    "test_a_failed_rollup_releases_the_board_lock": "rollup.a_failed_rollup_releases_the_board_lock",
    "test_rollup_reenters_a_board_lock_its_own_thread_already_holds": "rollup.rollup_reenters_a_board_lock_its_own_thread_already_holds",
    "test_a_nested_rollup_walk_runs_every_brd_call_under_one_flock": "rollup.a_nested_rollup_walk_runs_every_brd_call_under_one_flock",
}
"""Every `## steps, in part: <name>` heading `NOT_RECORDED.md` may hold, with the recorded case that carries the rest."""

RAW_VALUES = [
    ("a /tmp/ path", re.compile(r"/tmp/")),
    ("a virtual environment's path", re.compile(r"/\.venv/")),
    ("the pass folder's name", re.compile(r"unlit-seam-")),
    ("a uuid", re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")),
    ("a 40-hex run", re.compile(r"(?<![0-9a-f])[0-9a-f]{40}(?![0-9a-f])")),
    ("a timed-out command's seconds", re.compile(r"timed out after \d+\.\d+ seconds")),
    ("a stale ref's time stamp", re.compile(r"/[0-9a-f]{8}-\d{8}T\d{6}Z")),
    ("docs_commit's scratch folder", re.compile(r"/agent-manager-docs-commit-(?!<scratch>)")),
]
"""What a masked seam recording never holds, outside `am`, each with the words a failure names it by."""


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


def _durations(value, path):
    if isinstance(value, dict):
        for key, item in value.items():
            if key == "duration":
                yield f"{path}.{key}", item
            yield from _durations(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from _durations(item, f"{path}[{index}]")


def _raw_values(value):
    body = {key: item for key, item in value.items() if key != "am"}
    for path, text in _texts(body, "recording"):
        for words, pattern in RAW_VALUES:
            found = pattern.search(text)
            if found:
                yield f"{path} holds {words}: {found.group(0)!r}"
    for path, item in _durations(body, "recording"):
        if item not in ("<duration>", None):
            yield f"{path} is {item!r}, not <duration>"


def _listed(prefix):
    lines = NOT_RECORDED.read_text(encoding="utf-8").splitlines() if NOT_RECORDED.exists() else []
    return [line.removeprefix(prefix) for line in lines if line.startswith(prefix)]


def test_at_least_one_seam_recording_is_committed():
    assert SEAM_RECORDINGS != []


@pytest.mark.parametrize("path", [pytest.param(path, id=path.name) for path in SEAM_RECORDINGS])
def test_each_seam_recording_is_well_formed(path):
    found = problems(load(path), path.stem)

    assert found == [], "\n".join([f"{path.name}:", *found])


@pytest.mark.parametrize("path", [pytest.param(path, id=path.name) for path in SEAM_RECORDINGS])
def test_each_seam_recording_is_in_canonical_text(path):
    assert path.read_text(encoding="utf-8") == dump(load(path)), f"{path.name} is not in dump's canonical text"


def test_each_seam_recording_names_a_registered_seam():
    assert [path.stem for path in SEAM_RECORDINGS if path.stem not in SEAMS] == []


@pytest.mark.parametrize("path", [pytest.param(path, id=path.name) for path in SEAM_RECORDINGS])
def test_each_seam_recording_holds_no_raw_varying_value(path):
    found = next(_raw_values(load(path)), None)

    assert found is None, f"{path.name}: {found}"


def test_the_launcher_recording_passes_its_checks():
    assert launcher_failures(load(SEAMS_DIR / "launcher.json")) == []


def test_the_launcher_recording_shows_its_placeholders():
    text = (SEAMS_DIR / "launcher.json").read_text(encoding="utf-8")

    assert [placeholder for placeholder in ("<duration>", "<seconds>", "<tmp>/work/", "<python>") if placeholder not in text] == []


def test_no_launcher_case_is_both_recorded_and_listed():
    recorded = {case["id"] for case in load(SEAMS_DIR / "launcher.json")["cases"]}
    listed = _listed("## launcher: ")

    assert [name for name in listed if name in recorded] == []
    assert [name for name in listed if name not in LAUNCHER_NOT_RECORDED] == []
    assert sorted(listed) == sorted(LAUNCHER_NOT_RECORDED)


def test_the_steps_recording_passes_its_checks():
    assert steps_failures(load(SEAMS_DIR / "steps.json")) == []


def test_the_steps_recording_shows_its_placeholders():
    text = (SEAMS_DIR / "steps.json").read_text(encoding="utf-8")

    assert [placeholder for placeholder in ("<case>/", "<sha:", "<stamp>", "<card:", "<scratch>") if placeholder not in text] == []


def test_no_steps_case_is_both_recorded_and_listed():
    recorded = {case["id"] for case in load(SEAMS_DIR / "steps.json")["cases"]}
    not_recorded = _listed("## steps: ")
    in_part = _listed("## steps, in part: ")

    assert [name for name in not_recorded if name in recorded] == []
    assert sorted(not_recorded) == sorted(STEPS_NOT_RECORDED)
    assert sorted(in_part) == sorted(STEPS_IN_PART)
    assert [case_id for case_id in STEPS_IN_PART.values() if case_id not in recorded] == []
