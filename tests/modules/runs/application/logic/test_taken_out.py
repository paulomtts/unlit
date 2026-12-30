"""Unit: which builds an integration branch holds, and which of them a person took out of the milestone."""

from pathlib import Path

import pytest

from tests.modules.runs.builders import a_card, a_plan_id
from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.taken_out import (
    current_builds,
    is_card_branch,
    joined_builds,
    kept_again,
    taken_out,
    taken_out_detail,
)
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.integration import JoinedBuild
from unlit.modules.runs.domain.published import CardNode


def on(n: int) -> str:
    return f"m1/task-{short_id(a_plan_id(n))}"


def a_root(story: str, **cards: str) -> CardNode:
    children = [a_card(a_plan_id(int(n[1:])), status) for n, status in cards.items()]
    return a_card("m", "in_progress", [a_card(a_plan_id(1), story, children)])


def test_joined_builds_reads_refs_and_the_merges_of_cards_that_the_log_holds():
    refs = {f"refs/heads/{on(11)}": "a", f"refs/heads/{on(12)}": "gone", f"refs/unlit/stale/{on(13)}/c-20260101T000000Z": "c"}
    log = (
        f"m3 m2 h\tMerge branch 'm1/task-hotfix' into m1-integrate\nm2 m1 b\tMerge branch '{on(14)}' into m1-integrate\n"
        "m1 base side\tMerge branch 'side'\nside base\tby hand\na base\tone\ttwo\nb base\tb\nh base\th\nc\troot\n"
    )

    assert joined_builds(refs, log, "m1") == [
        JoinedBuild(on(11), "a"), JoinedBuild(on(13), "c", stale=True), JoinedBuild(on(14), "b"),
    ]


@pytest.mark.parametrize("name, is_one", [
    pytest.param("m.1/task-a-title-0123abcd", True, id="a title and a short id"),
    pytest.param("m.1/task-0123abcd", True, id="a short id alone"),
    pytest.param("m.1/task-hotfix-readme", False, id="no short id"),
    pytest.param("m.1/task-hotfix-0123abcdef", False, id="more hex digits"),
    pytest.param("mx1/task-a-0123abcd", False, id="another prefix"),
])
def test_is_card_branch(name, is_one):
    assert is_card_branch(name, "m.1") is is_one


@pytest.mark.parametrize("root, stale, current, foreign, text", [
    pytest.param(a_root("done", c11="Canceled"), False, (), (), f"the work of card {a_plan_id(11)} (it is canceled, branch {on(11)})",
                 id="a canceled card"),
    pytest.param(a_root("archived", c11="done"), False, (), (),
                 f"the work of card {a_plan_id(11)} (its story {a_plan_id(1)} is archived, branch {on(11)})",
                 id="a card of an archived story"),
    pytest.param(a_root("done", c12="done"), False, (), (),
                 f"the work of card {short_id(a_plan_id(11))} (it is no longer on the milestone, branch {on(11)})",
                 id="a card that is gone"),
    pytest.param(a_root("done", c12="done"), False, (), (11,), None, id="a card of another milestone"),
    pytest.param(a_root("done", c11="done"), True, (), (), f"another build of card {a_plan_id(11)} (commit 01234567)",
                 id="a build kept under a stale ref"),
    pytest.param(a_root("done", c11="done"), False, (f"refs/heads/{on(11)}",), (),
                 f"another build of card {a_plan_id(11)} (commit 01234567)", id="a build the current one does not hold"),
    pytest.param(a_root("done", c11="done"), False, (), (), None, id="the build of a card whose branch is gone"),
])
def test_taken_out(root, stale, current, foreign, text):
    told = taken_out(root, [JoinedBuild(on(11), "0123456789", stale)] * 2, current, {short_id(a_plan_id(n)) for n in foreign})

    assert told == ([] if text is None else [text])


def test_the_current_build_is_the_branch_of_the_plan_or_every_branch_of_a_card_only_renamed():
    new, renamed = (on(n).replace("task-", "task-new-") for n in (11, 12))
    heads = [f"refs/heads/{name}" for name in (on(11), new, on(12), renamed, on(13))]
    refs = dict.fromkeys([*heads, f"refs/unlit/stale/{on(11)}/x-1"], "x")

    found = current_builds(a_root("done", c11="done", c12="done", c13="canceled"), refs, {new, "m1/task-newest-0000000c", on(13)})

    assert found == [heads[1], heads[2], heads[3]]


def a_kept_root(story: str, **cards: tuple[str, int | None]) -> CardNode:
    """A milestone with one story, each card `c<n>` with its status and the number of the card that blocks it."""
    children = [
        CardNode(id=a_plan_id(int(n[1:])), title="", status=status, blocked_by=[] if before is None else [a_plan_id(before)])
        for n, (status, before) in cards.items()
    ]
    return a_card("m", "in_progress", [a_card(a_plan_id(1), story, children)])


def the_branch(root: CardNode, n: int) -> str:
    [card] = [each for each in root.children[0].children if each.id == a_plan_id(n)]
    return subtask_branch("m1", SubtaskPlan(card.id, card.title, card.status))


@pytest.mark.parametrize("root, joined, shas, keep", [
    pytest.param(a_kept_root("done", c11=("done", None), c12=("canceled", 11)), [12], {12: "s12"}, f"card {a_plan_id(12)}",
                 id="the last card"),
    pytest.param(a_kept_root("done", c11=("done", None), c12=("canceled", 11), c13=("done", 11)), [12], {12: "s12"}, None,
                 id="a card another took the place of"),
    pytest.param(a_kept_root("canceled", c11=("done", None), c12=("done", 11)), [11, 12], {11: "s11", 12: "s12"},
                 f"story {a_plan_id(1)}", id="a whole story"),
    pytest.param(a_kept_root("canceled", c11=("done", None), c12=("todo", 11)), [11], {11: "s11"}, None,
                 id="a story with an open card"),
    pytest.param(a_kept_root("done", c11=("canceled", None), c12=("canceled", 11)), [11, 12], {11: "s11", 12: "s12"}, None,
                 id="two canceled cards"),
    pytest.param(a_kept_root("done", c12=("canceled", None)), [12], {}, None, id="a card whose branch is gone"),
    pytest.param(a_kept_root("done", c12=("canceled", None)), [12], {12: "later"}, None, id="a card built once more since"),
    pytest.param(a_kept_root("done", c12=("canceled", None)), [12, 13], {12: "s12"}, None, id="a card that is gone too"),
])
def test_kept_again(root, joined, shas, keep):
    builds = [JoinedBuild(on(n), f"s{n}") for n in joined]
    refs = {f"refs/heads/{the_branch(root, n)}": sha for n, sha in shas.items()}

    assert kept_again(root, builds, refs, "m1") == keep


def test_the_commands_quote_the_paths_and_the_way_to_keep_comes_last():
    detail = taken_out_detail(Path("/a b"), "m1-integrate", ["x"], "m1-integrate-old-2", "r1", "card c")

    assert "`git -C '/a b' branch -m m1-integrate m1-integrate-old-2`" in detail
    assert "`git -C '/a b' worktree move '/a b/.claude/worktrees/m1-integrate' '/a b/.claude/worktrees/m1-integrate-old-2'`" in detail
    assert detail.endswith("To keep that work instead, skip steps 1 and 2, set card c to `done` again and do step 3.")
