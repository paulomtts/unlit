from pathlib import Path

from unlit.modules.runs.application.logic.integrated_payload import integrated_payload
from unlit.modules.runs.domain.integration import IntegrateSuccess

WORKTREE = Path("/w/repo/.claude/worktrees/m3-integrate")


def test_the_keys_come_in_order_with_the_worktree_as_a_string():
    payload = integrated_payload(IntegrateSuccess("m3-integrate", WORKTREE, ("s1", "s2"), ("s2",)))

    assert list(payload.items()) == [
        ("branch", "m3-integrate"),
        ("worktree", "/w/repo/.claude/worktrees/m3-integrate"),
        ("merged", ["s1", "s2"]),
        ("resolved", ["s2"]),
    ]
    assert type(payload["worktree"]) is str


def test_merged_and_resolved_are_new_lists_in_the_order_given():
    outcome = IntegrateSuccess("m3-integrate", WORKTREE, ("s3", "s1", "s2"), ())

    first, second = integrated_payload(outcome), integrated_payload(outcome)

    assert (first["merged"], first["resolved"], first["merged"] is second["merged"]) == (["s3", "s1", "s2"], [], False)
