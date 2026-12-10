"""The `docs_commit` cases of the steps' seam recording, each mapped: the pure ones replayed on the step's rules, the
refused, returned and called ones on `DocsCommitService` over the real files and scratch of a wired program and
`FakeGitPort`, the case folder `case` under the sandbox."""

import re
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from tests.fakes.edges import SANDBOX
from tests.modules.workflow.application.services.docs_commit_answers import (
    PLAN,
    SCRATCH,
    SPEC,
    STAGED_BOTH,
    Scratched,
    add,
    commit,
    drafted,
    ignore,
    on_main,
    rebuilt_raws,
    staged,
    tracked,
)
from tests.modules.workflow.application.wired import Wired, wired
from tests.modules.workflow.steps_recording import CASES, Case, cases, expand
from unlit.modules.workflow.application.logic.docs_commit import plan_hash, with_trailer
from unlit.modules.workflow.application.services.docs_backfill_service import DocsBackfillService
from unlit.modules.workflow.application.services.docs_commit_service import DocsCommitService

FOLDER = SANDBOX / "case"
REPO = f"{FOLDER}/repo"
NOW = datetime(2026, 12, 3, 2, 7, 7, tzinfo=timezone.utc)
RECORDED_SCRATCH = "<tmp>/scratch/agent-manager-docs-commit-<scratch>/commit"
SHA = re.compile(r"<sha:(\d+)>")
PURE = frozenset({
    "docs_commit.plan_hash_is_the_first_eight_hex_of_the_sha256",
    "docs_commit.plan_hash_has_the_shape_the_reducer_accepts",
    "docs_commit.plan_hash_changes_when_one_byte_of_the_plan_changes",
    "docs_commit.trailer_rule_subject_only",
    "docs_commit.trailer_rule_subject_and_body",
    "docs_commit.trailer_rule_co_authored_block",
    "docs_commit.trailer_rule_extra_trailing_newlines",
    "docs_commit.trailer_rule_prose_with_a_colon",
    "docs_commit.trailer_rule_subject_that_looks_like_a_trailer",
})
REFUSED = frozenset({
    "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides0",
    "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides1",
    "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides2",
    "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides3",
    "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides4",
    "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides5",
    "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides6",
    "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides7",
    "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides8",
    "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides9",
    "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides10",
    "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides11",
    "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides12",
    "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides13",
    "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides14",
    "docs_commit.a_document_path_resolving_outside_the_worktree_is_refused",
})
RETURNED = frozenset({"docs_commit.the_returned_hash_is_the_hash_of_the_plan_file_on_disk"})
CALLED = frozenset({
    "docs_commit.the_step_runs_no_forbidden_git_verb_documents_only",
    "docs_commit.the_step_runs_no_forbidden_git_verb_unstamped_drafts",
    "docs_commit.the_backfill_moves_the_ref_once_and_records_it_in_the_reflog",
    "docs_commit.ignored_documents_run_no_add_and_no_commit",
})
REAL = frozenset({
    "docs_commit.the_step_makes_one_commit_whose_subject_and_trailer_are_exact",
    "docs_commit.only_the_two_declared_documents_are_committed",
    "docs_commit.an_unrelated_already_staged_file_is_not_swept_into_the_docs_commit",
    "docs_commit.a_second_call_commits_nothing_and_returns_the_same_hash",
    "docs_commit.a_plan_edited_between_runs_gets_its_own_commit_with_the_new_hash",
    "docs_commit.documents_committed_without_a_trailer_raise_instead_of_lying",
    "docs_commit.a_worktree_reached_through_a_symlink_still_works",
    "docs_commit.ignored_documents_are_hashed_but_not_committed_gitignore",
    "docs_commit.ignored_documents_are_hashed_but_not_committed_exclude",
    "docs_commit.ignored_documents_with_no_tagged_commit_do_not_raise",
    "docs_commit.ignored_documents_track_a_plan_edited_between_runs",
    "docs_commit.only_one_ignored_document_raises_before_any_add_spec",
    "docs_commit.only_one_ignored_document_raises_before_any_add_plan",
    "docs_commit.a_task_worktree_commits_the_documents_only_when_git_tracks_them_ignored",
    "docs_commit.a_task_worktree_commits_the_documents_only_when_git_tracks_them_tracked",
    "docs_commit.unstamped_drafts_gain_the_current_hash_and_the_stamped_one_is_untouched",
    "docs_commit.a_branch_with_nothing_unstamped_is_left_exactly_as_it_was",
    "docs_commit.commits_below_the_first_unstamped_keep_their_shas",
    "docs_commit.drafts_that_already_hold_the_documents_are_stamped_instead_of_raising",
    "docs_commit.the_backfill_leaves_index_and_worktree_as_they_were",
    "docs_commit.a_second_call_after_a_backfill_is_a_no_op",
    "docs_commit.a_malformed_plan_hash_does_not_count_as_stamped",
    "docs_commit.a_branch_moved_meanwhile_makes_the_update_ref_refuse",
    "docs_commit.a_merge_commit_in_range_leaves_the_branch_untouched",
    "docs_commit.a_root_commit_in_range_leaves_the_branch_untouched",
    "docs_commit.an_unresolvable_base_leaves_the_branch_untouched",
    "docs_commit.a_detached_head_leaves_the_branch_untouched",
    "docs_commit.commits_reachable_from_origin_base_are_never_rewritten",
    "docs_commit.a_signed_commit_is_rewritten_unsigned",
    "docs_commit.ignored_documents_still_get_their_drafts_backfilled",
})
PURE_CALLS = {"plan_hash": plan_hash, "with_trailer": with_trailer}
REPOSITORY_STEPS = frozenset({"git", "env", "capture"})


def sha(number: int) -> str:
    return f"{number:040d}"


RECORDED_DRAFTS = {"base": sha(1), "a": sha(19), "b": sha(21), "c": sha(20), "a2": sha(23), "b2": sha(24), "c2": sha(22)}
COMMITTING = {**tracked(REPO), add(REPO): "", staged(REPO): STAGED_BOTH, commit(worktree=REPO): ""}
REBUILT = [rebuilt_raws(RECORDED_DRAFTS)[key].encode("utf-8") for key in "abc"]
WRITTEN = {
    "docs_commit.the_step_runs_no_forbidden_git_verb_unstamped_drafts": REBUILT,
    "docs_commit.the_backfill_moves_the_ref_once_and_records_it_in_the_reflog": REBUILT,
}
SCRIPTS = {
    "docs_commit.the_step_runs_no_forbidden_git_verb_documents_only": {**COMMITTING, **on_main(sha(1), REPO)},
    "docs_commit.the_step_runs_no_forbidden_git_verb_unstamped_drafts": {**COMMITTING, **drafted(REPO, RECORDED_DRAFTS)},
    "docs_commit.the_backfill_moves_the_ref_once_and_records_it_in_the_reflog": {**COMMITTING, **drafted(REPO, RECORDED_DRAFTS)},
    "docs_commit.ignored_documents_run_no_add_and_no_commit": {ignore(SPEC, REPO): "", ignore(PLAN, REPO): "",
                                                               **on_main(sha(62), REPO)},
}


def test_every_recorded_docs_commit_case_is_mapped():
    recorded = [case for case in CASES if case.call == "docs_commit"]
    ids = {case.id for case in recorded}

    assert (len(recorded), len(ids)) == (60, 60)
    assert [len(group) for group in (PURE, REFUSED, RETURNED, CALLED, REAL)] == [9, 16, 1, 4, 30]
    assert ids == PURE | REFUSED | RETURNED | CALLED | REAL
    assert {step["call"] for case in recorded if case.id in PURE for step in case.given["do"]} == set(PURE_CALLS)
    assert all(case.observed["all_git_calls"] == [] for case in recorded if case.id in REFUSED)
    assert all(case.observed["all_git_calls"] for case in recorded if case.id in CALLED)
    assert set(SCRIPTS) == CALLED


def selected(group: frozenset[str]) -> list[pytest.ParameterSet]:
    return [param for param in cases("docs_commit") if param.values[0].id in group]


def value(argument: Any) -> Any:
    if isinstance(argument, dict) and set(argument) == {"$bytes"}:
        return argument["$bytes"].encode("utf-8")
    if isinstance(argument, dict) and set(argument) == {"$object"}:
        return SimpleNamespace(**argument["$object"])
    return expand(argument, FOLDER)


def substituted(recorded: Any) -> Any:
    if isinstance(recorded, str):
        return SHA.sub(lambda found: sha(int(found[1])), recorded.replace(RECORDED_SCRATCH, SCRATCH))
    if isinstance(recorded, list):
        return [substituted(each) for each in recorded]
    if isinstance(recorded, dict):
        return {substituted(key): substituted(each) for key, each in recorded.items()}
    return recorded


@pytest.mark.parametrize("case", selected(PURE))
def test_a_pure_case_answers_what_am_recorded(case: Case):
    answers = [{"returned": PURE_CALLS[step["call"]](**{key: value(each) for key, each in step["args"].items()})}
               for step in case.given["do"]]

    assert answers == case.returned


def arranged(case: Case, git: dict[tuple[str, ...], object] | None = None) -> tuple[Wired, dict[str, Any]]:
    """The program wired over the git answers `git`, with the case's repository folder made and its files written, and
    the arguments of its `commit_documents` step."""
    folders: list[Path] = []
    files: dict[Path, bytes | str] = {}
    call: dict[str, Any] = {}
    for step in case.given["do"]:
        if "repo" in step:
            folders.append(Path(expand(step["repo"], FOLDER)))
        elif "write" in step:
            files[Path(expand(step["write"]["path"], FOLDER))] = step["write"]["text"]
        elif set(step) & REPOSITORY_STEPS:
            continue
        else:
            assert step["call"] == "commit_documents"
            call = step
    return wired(git=git, files=files, folders=folders, now=NOW), {key: value(each) for key, each in call["args"].items()}


def answered(w: Wired, args: dict[str, Any]) -> tuple[dict[str, Any], Scratched]:
    git = Scratched(w.fakes.git)
    ports = w.app.ports.workflow
    service = DocsCommitService(git, ports.files, DocsBackfillService(git, ports.scratch, w.fakes.clock))
    try:
        return {"returned": service.commit_documents(**args)}, git
    except ValueError as error:
        return {"raised": {"attributes": {}, "message": str(error), "type": type(error).__name__}}, git


@pytest.mark.parametrize("case", selected(REFUSED))
def test_a_refused_case_answers_what_am_recorded(case: Case):
    w, args = arranged(case)
    answer, _ = answered(w, args)

    assert [answer] == expand(case.returned, FOLDER)
    assert w.fakes.git.calls == case.observed["all_git_calls"]


@pytest.mark.parametrize("case", selected(RETURNED))
def test_a_returned_case_answers_what_am_recorded(case: Case):
    w, args = arranged(case, {**COMMITTING, **on_main(sha(1), REPO)})
    answer, _ = answered(w, args)

    assert [answer] == expand(case.returned, FOLDER)


@pytest.mark.parametrize("case", selected(CALLED))
def test_a_called_case_runs_the_calls_am_recorded(case: Case):
    w, args = arranged(case, SCRIPTS[case.id])
    answer, git = answered(w, args)

    assert [answer] == expand(substituted(case.returned), FOLDER)
    assert w.fakes.git.calls == expand(substituted(case.observed["all_git_calls"]), FOLDER)
    assert git.written == WRITTEN.get(case.id, [])
    assert [(path.name, path.parent.name.startswith("unlit-docs-commit-"), path.exists()) for path in git.held] == [
        ("commit", True, False)
    ] * len(git.written)
