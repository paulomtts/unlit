"""Unit: which builds an integration branch holds, and which of them a person took out of the milestone."""

from pathlib import Path

import pytest

from tests.modules.runs.builders import a_card, a_plan_id
from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.application.logic.taken_out import current_builds, joined_builds, taken_out, taken_out_detail
from unlit.modules.runs.domain.integration import JoinedBuild
from unlit.modules.runs.domain.published import CardNode


def on(n: int) -> str:
    return f"m1/task-{short_id(a_plan_id(n))}"


def a_root(story: str, **cards: str) -> CardNode:
    children = [a_card(a_plan_id(int(n[1:])), status) for n, status in cards.items()]
    return a_card("m", "in_progress", [a_card(a_plan_id(1), story, children)])


def test_joined_builds_reads_refs_and_the_merges_of_cards_that_the_log_holds():
    refs = {f"refs/heads/{on(11)}": "a", f"refs/heads/{on(12)}": "gone", f"refs/unlit/stale/{on(13)}/c-20260101T000000Z": "c"}
    log = f"m2 m1 b\tMerge branch '{on(14)}' into m1-integrate\nm1 base side\tMerge branch 'side'\na base\tone\ttwo\nb base\tb\nc\troot\n"

    assert joined_builds(refs, log, "m1") == [
        JoinedBuild(on(11), "a", "branch"), JoinedBuild(on(13), "c", "stale"), JoinedBuild(on(14), "b", "merge"),
    ]


@pytest.mark.parametrize("root, source, current, foreign, text", [
    pytest.param(a_root("done", c11="Canceled"), "branch", (), (), f"the work of card {a_plan_id(11)} (it is canceled, branch {on(11)})",
                 id="a canceled card"),
    pytest.param(a_root("archived", c11="done"), "merge", (), (),
                 f"the work of card {a_plan_id(11)} (its story {a_plan_id(1)} is archived, branch {on(11)})",
                 id="a card of an archived story"),
    pytest.param(a_root("done", c12="done"), "branch", (), (),
                 f"the work of card {short_id(a_plan_id(11))} (it is no longer on the milestone, branch {on(11)})",
                 id="a card that is gone"),
    pytest.param(a_root("done", c12="done"), "branch", (), (11,), None, id="a card of another milestone"),
    pytest.param(a_root("done", c11="done"), "stale", (), (), f"an earlier build of card {a_plan_id(11)} (commit 01234567)",
                 id="a build kept under a stale ref"),
    pytest.param(a_root("done", c11="done"), "merge", (f"refs/heads/{on(11)}",), (),
                 f"an earlier build of card {a_plan_id(11)} (commit 01234567)", id="a merged build its branch does not hold"),
    pytest.param(a_root("done", c11="done"), "merge", (), (), None, id="the build of a card whose branch is gone"),
    pytest.param(a_root("done", c11="todo"), "branch", (), (), None, id="the branch of an open card"),
])
def test_taken_out(root, source, current, foreign, text):
    told = taken_out(root, [JoinedBuild(on(11), "0123456789", source)] * 2, current, {short_id(a_plan_id(n)) for n in foreign})

    assert told == ([] if text is None else [text])


def test_current_builds_are_the_branches_of_finished_cards_in_play():
    refs = {f"refs/heads/{on(n)}": "x" for n in (11, 12, 13)} | {f"refs/unlit/stale/{on(11)}/x-1": "x"}

    assert current_builds(a_root("done", c11="done", c12="canceled", c13="todo"), refs) == [f"refs/heads/{on(11)}"]


def test_the_commands_quote_the_paths_and_take_a_free_name():
    detail = taken_out_detail(Path("/a b"), "m1-integrate", ["x"], {"refs/heads/m1-integrate-old"}, "r1")

    assert "`git -C '/a b' branch -m m1-integrate m1-integrate-old-2`" in detail
    assert "`git -C '/a b' worktree move '/a b/.claude/worktrees/m1-integrate' '/a b/.claude/worktrees/m1-integrate-old-2'`" in detail
