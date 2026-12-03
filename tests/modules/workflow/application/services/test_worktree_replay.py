"""The `worktree` cases of the steps' seam recording that need no real repository, replayed against the step's pure rules
and `WorktreeService` over `FakeGitPort` and `FakeFiles`."""

from collections.abc import Callable
from typing import Any

import pytest

from tests.fakes.fake_files import FakeFiles
from tests.fakes.fake_git import FakeGitPort
from tests.modules.workflow.steps_recording import CASES, Case, cases
from unlit.modules.workflow.application.logic.worktree import branch_exists, worktree_paths
from unlit.modules.workflow.application.services.worktree_service import WorktreeService

BAD_ARGUMENTS = frozenset({
    "worktree.bad_arguments_empty_branch", "worktree.bad_arguments_blank_branch", "worktree.bad_arguments_empty_base",
    "worktree.bad_arguments_blank_base", "worktree.bad_arguments_relative_worktree", "worktree.bad_arguments_empty_worktree",
    "worktree.bad_arguments_relative_repo_dir", "worktree.bad_arguments_empty_repo_dir", "worktree.bad_arguments_none_branch",
    "worktree.bad_arguments_none_base", "worktree.bad_arguments_none_worktree", "worktree.bad_arguments_non_path_repo_dir",
})
REPLAYED = BAD_ARGUMENTS | {
    "worktree.worktree_paths_takes_only_the_worktree_lines", "worktree.worktree_paths_of_empty_output_is_empty",
    "worktree.branch_exists_matches_a_whole_line_never_a_prefix", "worktree.branch_exists_ignores_blank_and_padded_lines",
}
REPLAYED_ON_GIT = frozenset({
    "worktree.run_git_returns_stdout", "worktree.run_git_raises_git_error_carrying_argv_and_exit_code",
    "worktree.a_missing_git_executable_becomes_a_git_error",
})
LEFT = frozenset({
    "worktree.a_fresh_branch_and_missing_worktree_is_created",
    "worktree.a_directory_that_is_not_a_registered_worktree_propagates_gits_failure",
    "worktree.an_exact_branch_match_is_required_before_checking_out", "worktree.a_second_identical_call_is_a_no_op",
    "worktree.an_existing_worktree_add_is_never_attempted_a_second_time", "worktree.uncommitted_local_changes_survive_untouched",
    "worktree.a_non_normalized_worktree_path_still_counts_as_existing",
    "worktree.a_sibling_worktree_at_another_path_does_not_count_as_this_one",
    "worktree.an_existing_branchs_commits_survive_the_checkout_path",
    "worktree.commit_count_counts_only_the_commits_on_top_of_the_base",
    "worktree.an_unparseable_commit_count_is_zero_rather_than_a_crash",
    "worktree.a_non_numeric_commit_count_is_zero_rather_than_a_crash", "worktree.a_base_with_no_origin_falls_back_to_the_local_ref",
    "worktree.origin_is_preferred_over_the_local_ref_when_it_resolves",
    "worktree.the_origin_probe_is_recorded_and_its_failure_is_not_an_error", "worktree.no_forbidden_git_operation_runs_on_any_path",
    "worktree.eight_distinct_lanes_in_parallel_all_succeed", "worktree.two_threads_ensuring_the_same_worktree_both_succeed",
    "worktree.a_failed_add_releases_the_repository_lock",
    "worktree.a_same_branch_at_a_different_path_surfaces_gits_error_and_frees_the_lock",
    "worktree.a_different_repository_is_never_blocked_by_this_ones_lock", "worktree.an_existing_worktree_takes_no_lock",
    "worktree.a_cleanly_removed_worktree_and_branch_take_the_plain_add",
    "worktree.an_rm_rf_worktree_whose_branch_survives_is_re_added_with_its_commits",
    "worktree.an_rm_rf_worktree_whose_branch_is_also_gone_is_re_cut_from_base",
    "worktree.two_threads_recovering_the_same_rm_rf_worktree_both_succeed",
    "worktree.a_stale_path_now_occupied_by_a_file_surfaces_gits_error_and_frees_the_lock",
    "worktree.recovering_a_stale_worktree_leaves_every_other_worktree_registered",
    "worktree.a_stale_path_never_forces_a_branch_already_live_at_another_path",
})


def test_every_recorded_worktree_case_is_mapped():
    recorded = [case for case in CASES if case.call == "worktree"]
    calls = {step["call"] for case in recorded if case.id in REPLAYED for step in case.given["do"]}

    assert (len(recorded), len({case.id for case in recorded})) == (48, 48)
    assert (len(REPLAYED), len(REPLAYED_ON_GIT), len(LEFT)) == (16, 3, 29)
    assert REPLAYED | REPLAYED_ON_GIT | LEFT == {case.id for case in recorded}
    assert calls == {"worktree_paths", "branch_exists", "ensure"}


def argument(value: Any) -> Any:
    if isinstance(value, dict) and set(value) == {"$join"}:
        return "".join(value["$join"])
    return value


def outcome(act: Callable[[], Any]) -> dict[str, Any]:
    try:
        return {"returned": act()}
    except ValueError as error:
        return {"raised": {"attributes": {}, "message": str(error), "type": type(error).__name__}}


@pytest.mark.parametrize("case", [param for param in cases("worktree") if param.values[0].id in REPLAYED])
def test_a_worktree_case_answers_what_am_recorded(case: Case):
    git = FakeGitPort()
    files = FakeFiles()
    service = WorktreeService(git, files)
    targets: dict[str, Callable[..., Any]] = {
        "worktree_paths": worktree_paths, "branch_exists": branch_exists, "ensure": service.ensure,
    }
    answers = []
    for step in case.given["do"]:
        arguments = {name: argument(value) for name, value in step["args"].items()}
        answers.append(outcome(lambda: targets[step["call"]](**arguments)))

    assert answers == case.returned
    if "git_calls" in case.observed:
        assert {"all_git_calls": git.calls, "git_calls": {"0": git.calls}} == case.observed
        assert files.asked == []
