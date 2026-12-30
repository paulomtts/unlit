"""Unit: what one reading of git tells of the cards' builds."""

from pathlib import Path

import pytest

from unlit.modules.runs.application.logic.build_history import (
    build_history,
    current_branch,
    is_card_branch,
    set_aside_detail,
    set_aside_steps,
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
        f"m3 m2 h\tt 1\tMerge branch 'm1/task-hotfix' into i\nm2 m1 b\tt 1\tMerge branch '{B}' into m1/base-0000000e\n"
        "m1 base side\tt 1\tMerge branch 'side'\nside base\tt 1\tby hand\n"
        "a base\tt 1\tone\ttwo\nb base\tt 1\tb\nh base\tt 1\th\nc\tt 1\troot\n"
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


def test_a_subject_with_line_breaks_that_are_none_for_git_is_one_line():
    log = "a base\ttree 1\tone\x0c\x0ctwo\u2028\u2028three\x85\x85four\n\nb a\ttree 2\tnext\n"

    assert dict(build_history({}, log, "", "m1").commits) == {"a": ("base",), "b": ("a",)}


def told_by_plans(refs: dict[str, str], log: str, *commits: str) -> list[str]:
    """The commits a history takes for builds of the card of `A` when each of `commits` adds a file with its short id."""
    plans = "".join(f"\t{sha}\n\ndocs/superpowers/plans/part2-{A[-8:]}.md\n" for sha in commits)
    return [build.sha for sha, build in build_history(refs, log, plans, "m1").found if build.name == A]


@pytest.mark.parametrize("refs, told", [
    pytest.param({f"refs/heads/{A}": "a2", f"refs/heads/{B}": "b"}, ["a1"], id="its own first commit and not one of a card on top"),
    pytest.param({f"refs/unlit/stale/{A}/x": "a2", f"refs/heads/{B}": "b"}, ["a1"], id="the same with a retired build"),
    pytest.param({f"refs/heads/{A}": "c", f"refs/heads/{B}": "b"}, ["a1"], id="a first build under another card, its branch cut again"),
    pytest.param({f"refs/heads/{A}": "c"}, ["a1"], id="the first of two that no branch holds"),
])
def test_a_plan_written_again_in_the_build_of_another_card_is_no_build(refs, told):
    log = "b a2\tt4 1\tb\na2 a1\tt2 1\ta\na1 base\tt1 1\ta\nc base\tt3 1\tc\n"

    assert told_by_plans(refs, log, "a1", "b") == told


def test_a_plan_written_between_the_plan_and_the_end_of_another_card_is_part_of_that_card():
    refs = {f"refs/heads/{A}": "c", f"refs/heads/{B}": "b3"}
    log = "b3 b2\tt3 1\tb\nb2 b1\tt2 1\tb\nb1 base\tt1 1\tb\nc base\tt4 1\tc\n"
    plans = f"\tb2\n\ndocs/superpowers/plans/part2-{A[-8:]}.md\n\tb1\n\ndocs/superpowers/plans/b-{B[-8:]}.md\n"

    assert build_history(refs, log, plans, "m1").found == (("b1", Build(B, "b1")),)


def test_an_empty_commit_on_top_is_not_the_commit_below_it():
    log = "b a\tt1 1\tagain\na base\tt1 1\tfirst\n"

    history = build_history({}, log, "", "m1")

    assert (history.covered(["a"]), history.covered(["b"])) == ({"a"}, {"a", "b"})


def test_lines_git_says_beside_a_commit_are_no_commits():
    log = "Good \"git\" signature for a@b with ED25519 key\na base\tt 1\tone\nNo principal matched.\n"

    assert dict(build_history({}, log, "", "m1").commits) == {"a": ("base",)}


HISTORY = BuildHistory(
    heads={A: "a2", B: "b"}, stale=(Build(A, "a1"), Build(A, "other")), found=(("m", Build(A, "a1")), ("n", Build(C, "c"))),
    commits={"a1": ("base",), "a2": ("a1",), "b": ("a2",), "other": (), "c": (), "m": ("b", "a1"), "n": ("c",)},
)


def test_a_commit_written_anew_with_the_same_files_and_date_is_covered():
    history = BuildHistory(
        heads={}, stale=(), found=(), commits={"old": (), "new": (), "top": ("new",), "other": ()},
        content={"old": "t 1", "new": "t 1", "top": "u 2", "other": "t 9"},
    )

    assert (history.covered(["top"]), history.covered(["old"])) == ({"old", "new", "top"}, {"old", "new"})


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


def test_the_steps_quote_each_path_of_the_repository():
    assert set_aside_steps(Path("/my repo"), "p-integrate", "p-integrate-old", "`unlit run --milestone m`") == (
        "do these steps in order. 1. If the folder '/my repo/.claude/worktrees/p-integrate' exists: `git -C '/my repo' worktree"
        " move '/my repo/.claude/worktrees/p-integrate' '/my repo/.claude/worktrees/p-integrate-old'`. 2. `git -C '/my repo'"
        " branch -m p-integrate p-integrate-old`. 3. `unlit run --milestone m`. What was done by hand on the old branch stays"
        " on p-integrate-old"
    )


def test_the_detail_says_first_that_nothing_is_lost_and_when_to_stop():
    assert set_aside_detail("i", "of the result", ["x", "y"], "To drop it", "STEPS") == (
        "Nothing is lost, and nothing was changed on i. The run stopped because i, the branch of the result, still holds x and y,"
        " so the result would hold it too. When git refuses step 1 below, for a locked worktree or one with a submodule, do not"
        " do step 2: read \"When git does not move the worktree\" in the README. To drop it, STEPS."
    )
