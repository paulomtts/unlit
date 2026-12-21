"""The `integrate` cases of the steps' seam recording, each mapped: the refused ones replayed on `IntegrateService` over
an empty `FakeGitPort`, and the one recorded call of each called case replayed on `IntegrateService` or
`MergeGateService` over `FakeGitPort` and the real files and repository lock of a wired program, git's answers scripted
by hand, the case folder `case` under the sandbox."""

from pathlib import Path
from typing import Any

import pytest

from tests.fakes.edges import SANDBOX
from tests.modules.workflow.application.services.integrate_answers import (
    CONFLICT_MESSAGE,
    MARKED,
    MERGED,
    PLAIN,
    TIP,
    TIP_B,
    absent,
    ancestry,
    finished,
    in_progress,
    merge,
    nul,
    registered,
    unmerged,
    unregistered,
)
from tests.modules.workflow.application.wired import Wired, no_wait_lock, wired
from tests.modules.workflow.steps_recording import CASES, Case, cases, expand
from unlit.modules.workflow.application.services.integrate_service import IntegrateService
from unlit.modules.workflow.application.services.merge_gate_service import MergeGateService
from unlit.modules.workflow.application.services.stale_base_service import StaleBaseService
from unlit.modules.workflow.application.services.worktree_service import WorktreeService
from unlit.modules.workflow.domain.errors import GitError

FOLDER = SANDBOX / "case"
REPO = f"{FOLDER}/repo"
WT = f"{FOLDER}/integrate-wt"
REFUSED = frozenset({
    "integrate.bad_arguments_raise_before_any_git_invocation_empty_tip",
    "integrate.bad_arguments_raise_before_any_git_invocation_blank_tip",
    "integrate.bad_arguments_raise_before_any_git_invocation_none_tip",
    "integrate.bad_arguments_raise_before_any_git_invocation_empty_integration_branch",
    "integrate.bad_arguments_raise_before_any_git_invocation_none_integration_branch",
    "integrate.bad_arguments_raise_before_any_git_invocation_blank_base_branch",
    "integrate.bad_arguments_raise_before_any_git_invocation_relative_worktree",
    "integrate.bad_arguments_raise_before_any_git_invocation_relative_repo_dir",
})
CALLED = frozenset({
    "integrate.an_existing_branch_and_worktree_are_reused",
    "integrate.a_removed_worktree_is_re_added_on_the_existing_branch_without_b",
    "integrate.an_already_merged_tip_never_reaches_git_merge",
    "integrate.a_conflict_is_reported_and_left_in_progress",
    "integrate.a_worktree_not_yet_registered_skips_the_probe",
    "integrate.measure_merge_reports_a_merge_left_in_progress",
    "integrate.measure_merge_reports_a_finished_merge",
    "integrate.the_gate_passes_a_finished_merge",
    "integrate.the_gate_fails_a_merge_still_in_progress",
    "integrate.the_gate_fails_a_finished_merge_with_a_dirty_tree_untracked",
    "integrate.the_gate_fails_a_finished_merge_with_a_dirty_tree_modified",
    "integrate.the_gate_fails_a_committed_resolution_that_kept_the_markers",
    "integrate.the_gate_passes_a_touched_file_with_only_an_underline",
    "integrate.a_resolver_claiming_resolved_does_not_pass_an_unfinished_merge",
    "integrate.the_gate_ignores_markers_in_a_file_the_merge_did_not_touch",
})
REAL = frozenset({
    "integrate.a_fresh_branch_is_cut_from_the_local_base_when_there_is_no_origin",
    "integrate.a_fresh_branch_is_cut_from_origin_base_when_origin_resolves",
    "integrate.a_clean_merge_reports_what_was_merged",
    "integrate.a_tip_given_as_a_commit_sha_is_merged_and_reported_as_given",
    "integrate.an_already_merged_tip_is_a_stable_no_op",
    "integrate.git_saying_already_up_to_date_is_also_the_no_op",
    "integrate.a_conflict_across_several_files_lists_them_all",
    "integrate.a_bad_tip_ref_raises_rather_than_reporting_a_conflict",
    "integrate.local_edits_the_merge_would_overwrite_raise_and_survive",
    "integrate.a_merge_left_in_progress_refuses_the_next_call",
    "integrate.a_differently_spelled_worktree_path_is_still_refused_mid_merge",
    "integrate.a_merge_head_probe_that_fails_otherwise_is_re_raised",
    "integrate.a_conflict_a_human_resolved_and_committed_is_merged_on_relaunch",
    "integrate.no_forbidden_git_operation_runs_on_any_path",
    "integrate.a_touched_file_is_marked_only_with_both_marker_lines_both_markers",
    "integrate.a_touched_file_is_marked_only_with_both_marker_lines_both_markers_crlf",
    "integrate.a_touched_file_is_marked_only_with_both_marker_lines_markdown_underline_only",
    "integrate.a_touched_file_is_marked_only_with_both_marker_lines_opening_only",
    "integrate.a_touched_file_is_marked_only_with_both_marker_lines_closing_only",
    "integrate.a_touched_file_is_marked_only_with_both_marker_lines_markers_mid_line",
    "integrate.a_touched_file_is_marked_only_with_both_marker_lines_markers_without_the_space",
    "integrate.markers_in_a_file_the_merge_did_not_touch_are_ignored",
    "integrate.a_touched_file_with_an_unusual_name_is_read_by_its_real_name_my_notes_md",
    "integrate.a_touched_file_with_an_unusual_name_is_read_by_its_real_name_cafe_md",
    "integrate.a_touched_file_with_an_unusual_name_is_read_by_its_real_name_say_hi_md",
    "integrate.a_touched_binary_file_is_scanned_as_bytes",
    "integrate.a_touched_file_that_was_deleted_is_skipped",
    "integrate.a_head_with_no_parent_has_nothing_touched",
    "integrate.the_gate_names_every_failure_in_order",
    "integrate.a_merge_head_probe_failing_otherwise_propagates_from_the_gate",
    "integrate.any_other_git_failure_propagates_from_the_gate_status_exit_1",
    "integrate.any_other_git_failure_propagates_from_the_gate_diff_exit_1",
    "integrate.any_other_git_failure_propagates_from_the_gate_first_parent_probe_exit_128",
    "integrate.the_gate_raises_for_a_worktree_that_is_not_a_repository",
})
CONFLICT = GitError(CONFLICT_MESSAGE, argv=list(merge(TIP_B, WT)), exit_code=1)
LIVE = [REPO, WT]
GONE = [REPO]
SCRIPTS: dict[str, tuple[dict[tuple[str, ...], object], dict[str, str], list[str]]] = {
    "integrate.an_existing_branch_and_worktree_are_reused": (
        {**registered(REPO, WT), ancestry(TIP_B, WT): absent(ancestry(TIP_B, WT)), merge(TIP_B, WT): MERGED}, {}, LIVE),
    "integrate.a_removed_worktree_is_re_added_on_the_existing_branch_without_b": (
        {**unregistered(REPO, WT, branch_existed=True), ancestry(TIP_B, WT): absent(ancestry(TIP_B, WT)), merge(TIP_B, WT): MERGED},
        {}, GONE),
    "integrate.an_already_merged_tip_never_reaches_git_merge": ({**registered(REPO, WT), ancestry(TIP, WT): ""}, {}, LIVE),
    "integrate.a_conflict_is_reported_and_left_in_progress": (
        {**registered(REPO, WT), ancestry(TIP_B, WT): absent(ancestry(TIP_B, WT)), merge(TIP_B, WT): CONFLICT,
         unmerged(WT): "a.js\n"}, {}, LIVE),
    "integrate.a_worktree_not_yet_registered_skips_the_probe": (
        {**unregistered(REPO, WT), ancestry(TIP, WT): absent(ancestry(TIP, WT)), merge(TIP, WT): MERGED}, {}, GONE),
    "integrate.measure_merge_reports_a_merge_left_in_progress": (in_progress(WT), {"a.js": MARKED}, [WT]),
    "integrate.measure_merge_reports_a_finished_merge": (finished(WT), {"a.js": PLAIN}, [WT]),
    "integrate.the_gate_passes_a_finished_merge": (finished(WT), {"a.js": PLAIN}, [WT]),
    "integrate.the_gate_fails_a_merge_still_in_progress": (in_progress(WT), {"a.js": MARKED}, [WT]),
    "integrate.the_gate_fails_a_finished_merge_with_a_dirty_tree_untracked": (
        finished(WT, printed="?? scratch.txt\n"), {"a.js": PLAIN, "scratch.txt": "left behind by the resolver\n"}, [WT]),
    "integrate.the_gate_fails_a_finished_merge_with_a_dirty_tree_modified": (
        finished(WT, printed=" M b.js\n"), {"a.js": PLAIN, "b.js": "left behind by the resolver\n"}, [WT]),
    "integrate.the_gate_fails_a_committed_resolution_that_kept_the_markers": (finished(WT), {"a.js": MARKED}, [WT]),
    "integrate.the_gate_passes_a_touched_file_with_only_an_underline": (
        finished(WT, diffed=nul("README.md")), {"README.md": "Title\n=======\n\nBody.\n"}, [WT]),
    "integrate.a_resolver_claiming_resolved_does_not_pass_an_unfinished_merge": (in_progress(WT), {"a.js": MARKED}, [WT]),
    "integrate.the_gate_ignores_markers_in_a_file_the_merge_did_not_touch": (
        finished(WT), {"a.js": PLAIN, "legacy.md": "<<<<<<< ours\nkept\n=======\ntheirs\n>>>>>>> m5/story-b\n"}, [WT]),
}


def test_every_recorded_integrate_case_is_mapped():
    recorded = [case for case in CASES if case.call == "integrate"]
    ids = {case.id for case in recorded}

    assert (len(recorded), len(ids)) == (57, 57)
    assert [len(group) for group in (REFUSED, CALLED, REAL)] == [8, 15, 34]
    assert ids == REFUSED | CALLED | REAL
    assert all(case.observed["all_git_calls"] == [] for case in recorded if case.id in REFUSED)
    assert all(len(case.observed["git_calls"]) == 1 for case in recorded if case.id in CALLED)
    assert set(SCRIPTS) == CALLED


def selected(group: frozenset[str]) -> list[pytest.ParameterSet]:
    return [param for param in cases("integrate") if param.values[0].id in group]


def value(argument: Any) -> Any:
    if isinstance(argument, dict) and set(argument) == {"$path"}:
        return Path(expand(argument["$path"], FOLDER))
    return expand(argument, FOLDER)


def answered(w: Wired, step: dict[str, Any]) -> dict[str, Any]:
    git, files, lock = w.fakes.git, w.app.ports.workflow.files, no_wait_lock(w)
    gate = MergeGateService(git, files)
    targets = {
        "merge_tip": IntegrateService(git, WorktreeService(git, files, lock, StaleBaseService(git, lock))).merge_tip,
        "measure_merge": gate.measure_merge,
        "merge_completed_gate": gate.merge_completed_gate,
    }
    arguments = {name: value(each) for name, each in step["args"].items()}
    try:
        return {"returned": targets[step["call"]](**arguments)}
    except ValueError as error:
        return {"raised": {"attributes": {}, "message": str(error), "type": type(error).__name__}}


@pytest.mark.parametrize("case", selected(REFUSED))
def test_a_refused_case_answers_what_am_recorded(case: Case):
    w = wired()
    (step,) = case.given["do"]

    assert [answered(w, step)] == case.returned
    assert w.fakes.git.calls == []


@pytest.mark.parametrize("case", selected(CALLED))
def test_a_called_case_runs_the_calls_am_recorded(case: Case):
    ((index, calls),) = case.observed["git_calls"].items()
    step = [each for each in case.given["do"] if "call" in each][int(index)]
    answers, held, folders = SCRIPTS[case.id]
    w = wired(git=answers, files={Path(WT) / name: body for name, body in held.items()}, folders=[Path(each) for each in folders])

    assert answered(w, step) == expand(case.returned[int(index)], FOLDER)
    assert w.fakes.git.calls == expand(calls, FOLDER)
