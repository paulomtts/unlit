"""The `stale_base` cases of the steps' seam recording, each mapped: none is replayed, since each builds real
repositories and records their final state, not the git calls."""

from tests.modules.workflow.steps_recording import CASES

ENSURE = frozenset({
    "stale_base.a_stale_checked_out_base_is_fast_forwarded_and_the_worktree_matches",
    "stale_base.a_base_that_is_not_checked_out_is_moved_by_update_ref",
    "stale_base.a_base_with_local_only_commits_is_never_touched",
    "stale_base.a_dirty_checked_out_base_is_left_alone",
    "stale_base.without_the_flag_the_base_never_moves",
})
COMMIT_DOCUMENTS = frozenset({
    "stale_base.a_branch_holding_only_an_older_plans_commits_is_preserved_and_recreated",
    "stale_base.a_branch_with_some_commits_of_this_plan_resumes_untouched",
    "stale_base.a_dirty_worktree_keeps_a_stale_branch_as_it_is",
    "stale_base.a_stale_branch_is_recreated_on_the_fetched_base",
})
FAST_FORWARDED = frozenset({
    "stale_base.a_stale_checked_out_base_is_fast_forwarded_and_the_worktree_matches",
    "stale_base.a_base_that_is_not_checked_out_is_moved_by_update_ref",
})


def test_every_recorded_stale_base_case_is_mapped():
    recorded = [case for case in CASES if case.call == "stale_base"]
    last_call = {case.id: [step["call"] for step in case.given["do"] if "call" in step][-1] for case in recorded}
    forwarded = {case.id for case in recorded if case.id in ENSURE
                 and any("base_fast_forwarded" in answer.get("returned", {}) for answer in case.returned)}

    assert (len(recorded), len(last_call)) == (9, 9)
    assert {name for name, call in last_call.items() if call == "ensure"} == ENSURE
    assert {name for name, call in last_call.items() if call == "commit_documents"} == COMMIT_DOCUMENTS
    assert forwarded == FAST_FORWARDED
