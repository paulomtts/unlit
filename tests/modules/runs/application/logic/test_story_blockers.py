from copy import deepcopy
from dataclasses import replace

import pytest

from tests.modules.runs.builders import a_plan_id, a_plan_story, a_plan_subtask
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.story_blockers import (
    blocker_tips,
    restricted_stories,
    unlanded_stale_blockers,
)
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.errors import StoryBlockedError

PREFIX = "m3"
BLOCKER = a_plan_id(1)
SELECTED = a_plan_id(2)


def tip_of(story: StoryPlan) -> str:
    return subtask_branch(PREFIX, story.subtasks[-1])


def edges(stories: list[StoryPlan]) -> list[tuple[str, list[str]]]:
    return [(story.id, story.blocked_by) for story in stories]


@pytest.mark.parametrize("status", ["blocked", "todo", "in_progress", "started"])
def test_an_open_blocker_refuses_naming_every_open_blocker_in_census_order(status):
    first = a_plan_story(1, [a_plan_subtask(11)], status=status)
    done = a_plan_story(2, [a_plan_subtask(21, "done")], status="done")
    second = a_plan_story(3, [a_plan_subtask(31)])
    selected = a_plan_story(4, [a_plan_subtask(41)], blocked_by=[second.id, done.id, first.id])

    with pytest.raises(StoryBlockedError) as raised:
        blocker_tips([first, done, second, selected], selected, branch_prefix=PREFIX)

    assert (raised.value.story_id, raised.value.blockers) == (selected.id, (first.id, second.id))


@pytest.mark.parametrize("status", ["todo", "in_progress", "started"])
def test_a_blocker_whose_every_subtask_is_done_is_not_open_and_gives_its_tip(status):
    stale = a_plan_story(1, [a_plan_subtask(11, "done"), a_plan_subtask(12, "Done")], status=status)
    selected = a_plan_story(2, [a_plan_subtask(21)], blocked_by=[stale.id])
    stories = [stale, selected]

    tips = blocker_tips(stories, selected, branch_prefix=PREFIX)

    assert (tips, edges(restricted_stories(stories, selected, branch_prefix=PREFIX, local_tips=set(tips)))) == (
        [tip_of(stale)], [(stale.id, []), (selected.id, [stale.id])],
    )


def test_a_canceled_blocker_whose_every_subtask_is_done_gives_no_tip():
    canceled = a_plan_story(1, [a_plan_subtask(11, "done")], status="canceled")
    selected = a_plan_story(2, [a_plan_subtask(21)], blocked_by=[canceled.id])

    assert blocker_tips([canceled, selected], selected, branch_prefix=PREFIX) == []


def test_a_stale_blocker_whose_tip_is_not_local_is_refused_naming_its_branch_and_a_done_one_is_not():
    stale = a_plan_story(1, [a_plan_subtask(11, "done")], status="in_progress")
    done = a_plan_story(2, [a_plan_subtask(21, "done")], status="done")
    local = a_plan_story(3, [a_plan_subtask(31, "done")], status="in_progress")
    selected = a_plan_story(4, [a_plan_subtask(41)], blocked_by=[stale.id, done.id, local.id])

    with pytest.raises(StoryBlockedError) as raised:
        unlanded_stale_blockers(
            [stale, done, local, selected], selected, branch_prefix=PREFIX, local_tips={tip_of(local)},
        )

    assert (raised.value.story_id, raised.value.blockers, str(raised.value).split(" — ")[1]) == (
        selected.id, (stale.id,),
        f"every subtask of it is done but its card is not, and its last subtask's branch {tip_of(stale)} is not a "
        "local branch; set the card done by hand or restore the branch",
    )


def test_several_stale_blockers_whose_tips_are_not_local_are_named_together_in_the_plural():
    first = a_plan_story(1, [a_plan_subtask(11, "done")], status="in_progress")
    second = a_plan_story(2, [a_plan_subtask(21, "done")], status="todo")
    selected = a_plan_story(3, [a_plan_subtask(31)], blocked_by=[second.id, first.id])

    with pytest.raises(StoryBlockedError) as raised:
        unlanded_stale_blockers([first, second, selected], selected, branch_prefix=PREFIX, local_tips=set())

    assert (raised.value.blockers, str(raised.value).split(" — ")[1]) == (
        (first.id, second.id),
        f"every subtask of each is done but their cards are not, and their last subtasks' branches {tip_of(first)}, "
        f"{tip_of(second)} are not local branches; set the cards done by hand or restore the branches",
    )


@pytest.mark.parametrize("status", ["canceled", "archived", "merged"])
def test_a_blocker_out_of_play_or_merged_whose_branch_is_gone_is_not_refused(status):
    blocker = a_plan_story(1, [a_plan_subtask(11, "done")], status=status)
    selected = a_plan_story(2, [a_plan_subtask(21)], blocked_by=[blocker.id])

    assert unlanded_stale_blockers([blocker, selected], selected, branch_prefix=PREFIX, local_tips=set()) is None


def test_stale_blockers_whose_tips_are_local_and_a_story_with_nothing_to_run_are_not_refused():
    stale = a_plan_story(1, [a_plan_subtask(11, "done")], status="in_progress")
    selected = a_plan_story(2, [a_plan_subtask(21)], blocked_by=[stale.id])
    finished = a_plan_story(3, [a_plan_subtask(31, "done")], blocked_by=[stale.id])
    stories = [stale, selected, finished]

    assert (
        unlanded_stale_blockers(stories, selected, branch_prefix=PREFIX, local_tips={tip_of(stale)}),
        unlanded_stale_blockers(stories, finished, branch_prefix=PREFIX, local_tips=set()),
    ) == (None, None)


def test_a_story_with_nothing_to_run_is_carried_alone_and_never_refused():
    open_blocker = a_plan_story(1, [a_plan_subtask(11)])
    selected = a_plan_story(2, [a_plan_subtask(21, "done")], blocked_by=[open_blocker.id])
    stories = [open_blocker, selected]

    assert (
        blocker_tips(stories, selected, branch_prefix=PREFIX),
        restricted_stories(stories, selected, branch_prefix=PREFIX, local_tips=set()),
    ) == ([], [replace(selected, blocked_by=[])])


@pytest.mark.parametrize("status, subtasks, tips, cut", [
    pytest.param("merged", [a_plan_subtask(11, "merged")], [], [(SELECTED, [])], id="a merged blocker gives no tip"),
    pytest.param("canceled", [a_plan_subtask(11)], [], [(SELECTED, [])], id="a canceled blocker gives no tip"),
    pytest.param("archived", [a_plan_subtask(11)], [], [(SELECTED, [])], id="an archived blocker gives no tip"),
    pytest.param("Done", [a_plan_subtask(11, "done"), a_plan_subtask(12, "done")], [subtask_branch(PREFIX, a_plan_subtask(12))],
                 [(BLOCKER, []), (SELECTED, [BLOCKER])], id="a done blocker in any case gives its last subtask's branch"),
    pytest.param("done", [], [], [(SELECTED, [])], id="a subtask-less done blocker gives no tip"),
])
def test_only_a_done_blocker_with_subtasks_gives_a_tip(status, subtasks, tips, cut):
    stories = [a_plan_story(1, subtasks, status=status), a_plan_story(2, [a_plan_subtask(21)], blocked_by=[BLOCKER])]

    found = blocker_tips(stories, stories[1], branch_prefix=PREFIX)

    assert (found, edges(restricted_stories(stories, stories[1], branch_prefix=PREFIX, local_tips=set(found)))) == (tips, cut)


def test_a_blocker_outside_the_stories_is_ignored():
    done = a_plan_story(1, [a_plan_subtask(11, "done")], status="done")
    selected = a_plan_story(2, [a_plan_subtask(21)], blocked_by=[a_plan_id(99), done.id])
    stories = [done, selected]

    tips = blocker_tips(stories, selected, branch_prefix=PREFIX)

    assert (tips, restricted_stories(stories, selected, branch_prefix=PREFIX, local_tips=set(tips))) == (
        [tip_of(done)],
        [replace(done, blocked_by=[]), replace(selected, blocked_by=[done.id])],
    )


def test_a_blocker_named_twice_gives_its_tip_once():
    done = a_plan_story(1, [a_plan_subtask(11, "done")], status="done")
    selected = a_plan_story(2, [a_plan_subtask(21)], blocked_by=[done.id, done.id])
    stories = [done, selected]

    tips = blocker_tips(stories, selected, branch_prefix=PREFIX)

    assert (tips, edges(restricted_stories(stories, selected, branch_prefix=PREFIX, local_tips=set(tips)))) == (
        [tip_of(done)], [(done.id, []), (selected.id, [done.id])],
    )


def test_restricted_stories_keeps_a_done_blocker_only_when_its_tip_is_local():
    gone = a_plan_story(1, [a_plan_subtask(11, "done")], status="done")
    kept = a_plan_story(2, [a_plan_subtask(21, "done"), a_plan_subtask(22, "done")], status="done", blocked_by=[gone.id])
    selected = a_plan_story(3, [a_plan_subtask(31)], blocked_by=[kept.id, gone.id])
    stories = [gone, kept, selected]
    before = deepcopy(stories)

    cut = restricted_stories(stories, selected, branch_prefix=PREFIX, local_tips={tip_of(kept)})

    assert (cut, stories) == ([replace(kept, blocked_by=[]), replace(selected, blocked_by=[kept.id])], before)


def test_kept_blockers_follow_census_order_not_the_blocked_by_order():
    first = a_plan_story(1, [a_plan_subtask(11, "done")], status="done")
    second = a_plan_story(2, [a_plan_subtask(21, "done")], status="done")
    selected = a_plan_story(3, [a_plan_subtask(31)], blocked_by=[second.id, first.id])

    cut = restricted_stories([first, second, selected], selected, branch_prefix=PREFIX, local_tips={tip_of(first), tip_of(second)})

    assert edges(cut) == [(first.id, []), (second.id, []), (selected.id, [first.id, second.id])]
