"""Unit: what one reading of git tells of the cards' builds."""

from pathlib import Path

import pytest

from unlit.modules.runs.application.logic.build_history import (
    build_history,
    current_branch,
    is_card_branch,
    set_aside_detail,
)
from unlit.modules.runs.domain.build_history import Build, BuildHistory
from unlit.modules.runs.domain.published import CardNode

A, B, C, D = (f"m1/task-0000000{each}" for each in "abcd")


@pytest.mark.parametrize("name, is_one", [
    pytest.param("m.1/task-a-title-0123abcd", True, id="a title and a short id"),
    pytest.param("m.1/task-0123abcd", True, id="a short id alone"),
    pytest.param("m.1/task-hotfix-readme", False, id="no short id"),
    pytest.param("m.1/task-hotfix-0123abcdef", False, id="more hex digits"),
    pytest.param("mx1/task-a-0123abcd", False, id="another prefix"),
])
def test_is_card_branch(name, is_one):
    assert is_card_branch(name, "m.1") is is_one


def test_a_history_reads_the_builds_that_refs_merges_and_plans_name_and_no_others():
    refs = {
        f"refs/heads/{A}": "a", f"refs/heads/{D}": "m2", "refs/heads/m1/base-0000000e": "m2", "refs/heads/m1/task-hotfix": "h",
        f"refs/unlit/stale/{C}/c-20260101T000000Z": "c",
    }
    log = (
        f"m3 m2 h\tMerge branch 'm1/task-hotfix' into i\nm2 m1 b\tMerge branch '{B}' into m1/base-0000000e\n"
        "m1 base side\tMerge branch 'side'\nside base\tby hand\na base\tone\ttwo\nb base\tb\nh base\th\nc\troot\n"
    )

    plans = (
        f"\ta\n\ndocs/superpowers/plans/one-{A[-8:]}.md\n\tb\n\ndocs/superpowers/plans/{A[-8:]}.md\n"
        f"docs/superpowers/plans/old/{A[-8:]}.md\n\tc\n\ndocs/superpowers/plans/{A[-8:]}.md\ndocs/superpowers/plans/{B[-8:]}.md\n\tside\n\n"
        f"docs/superpowers/plans/no-card-0000000f.md\ndocs/{A[-8:]}.md\n"
    )

    history = build_history(refs, log, plans, "m1")

    assert (dict(history.heads), history.stale, history.found) == (
        {A: "a"}, (Build(C, "c"),), (("m2", Build(B, "b")), ("a", Build(A, "a")), ("b", Build(A, "b"))),
    )
    assert (history.commits["m2"], history.commits["c"]) == (("m1", "b"), ())


HISTORY = BuildHistory(
    heads={A: "a2", B: "b"}, stale=(Build(A, "a1"), Build(A, "other")), found=(("m", Build(A, "a1")), ("n", Build(C, "c"))),
    commits={"a1": ("base",), "a2": ("a1",), "b": ("a2",), "other": (), "c": (), "m": ("b", "a1"), "n": ("c",)},
)


def test_reach_goes_down_to_the_base():
    assert (HISTORY.reach(["b"]), HISTORY.reach(["base"])) == ({"b", "a2", "a1"}, set())


@pytest.mark.parametrize("tips, builds", [
    pytest.param(["b"], [Build(A, "a2"), Build(B, "b")], id="a build another of the card stands on is left out"),
    pytest.param(["a1", "other"], [Build(A, "a1"), Build(A, "other")], id="two builds apart"),
    pytest.param(["c"], [], id="a merge that is not held is no evidence"),
    pytest.param(["n"], [Build(C, "c")], id="a merge that is held"),
])
def test_builds_in(tips, builds):
    assert HISTORY.builds_in(HISTORY.reach(tips)) == builds


@pytest.mark.parametrize("heads, planned, expected", [
    pytest.param(("m1/task-x-0000000a", "m1/task-now-0000000a"), ("m1/task-x-0000000a",), "m1/task-x-0000000a", id="the plan's"),
    pytest.param(("m1/task-x-0000000a", "m1/task-now-0000000a"), (), "m1/task-now-0000000a", id="the title's"),
    pytest.param(("m1/task-y-0000000a", "m1/task-x-0000000a"), (B,), "m1/task-y-0000000a", id="the newest"),
    pytest.param((B,), (), None, id="none"),
])
def test_current_branch(heads, planned, expected):
    card = CardNode(id="0000000a-0000-0000-0000-000000000000", title="now", status="done")

    assert current_branch(card, BuildHistory(dict.fromkeys(heads, "s"), (), (), {}), planned, "m1") == expected


def test_the_steps_quote_the_paths_and_end_with_what_resumes():
    detail = set_aside_detail(Path("/a b"), "i", "of the result", ["x", "y"], "i-old", "To drop it", "`unlit resume r1`")

    assert detail == (
        "Nothing is lost, and nothing was changed on i. The run stopped because i, the branch of the result, still holds x and y,"
        " so the result would hold it too. To drop it, do these steps in order. 1. If the folder '/a b/.claude/worktrees/i'"
        " exists: `git -C '/a b' worktree move '/a b/.claude/worktrees/i' '/a b/.claude/worktrees/i-old'`. 2. `git -C '/a b'"
        " branch -m i i-old`. 3. `unlit resume r1`, or run the milestone again. What was done by hand on the old branch stays on"
        " i-old."
    )
