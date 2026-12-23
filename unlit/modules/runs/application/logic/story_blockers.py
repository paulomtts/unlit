from collections.abc import Collection, Sequence
from dataclasses import replace

from unlit.modules.runs.application.logic.card_status import is_finished, is_out_of_play
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.stale_story_anchors import stale_story_anchors
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.errors import StoryBlockedError


def blocker_tips(stories: Sequence[StoryPlan], selected: StoryPlan, *, branch_prefix: str) -> list[str]:
    """The branches whose existence decides a story run's cut of `stories` to `selected`, or the refusal of an open
    blocker.

    A `selected` with no remaining subtask gives `[]`, its blockers unjudged. Otherwise its blockers are the stories of
    `stories` whose id `selected.blocked_by` names, in `stories`' order, each once; an id naming none of them is
    ignored. A blocker neither finished, out of play nor stale (`stale_story_anchors`: not closed, no remaining subtask,
    a done subtask), in any case, is open: `StoryBlockedError` names every open one, in that order. Else the answer is,
    in that order, the branch of the last subtask of each blocker that has subtasks and whose status is `done` in any
    case, or that is stale and not out of play; a `merged`, an out-of-play or a subtask-less blocker gives none.
    """
    if not remaining_subtasks(selected):
        return []
    blockers = _blockers(stories, selected)
    stale = _stale(blockers)
    open_blockers = [
        blocker for blocker in blockers
        if not is_finished(blocker.status) and not is_out_of_play(blocker.status) and blocker.id not in stale
    ]
    if open_blockers:
        raise StoryBlockedError(selected.id, selected.title, [(blocker.id, blocker.title) for blocker in open_blockers])
    return [_tip(blocker, branch_prefix) for blocker in _stacked_on(blockers)]


def restricted_stories(
    stories: Sequence[StoryPlan], selected: StoryPlan, *, branch_prefix: str, local_tips: Collection[str],
) -> list[StoryPlan]:
    """A story run's stories: the blockers `selected` stacks on (`done`, or stale and in play), each with no
    `blocked_by`, then `selected` with `blocked_by` their ids, in `stories`' order.

    A `selected` with no remaining subtask is `[selected]` with no `blocked_by`. Otherwise a blocker is kept when
    `blocker_tips` would name its tip and that tip is in `local_tips`. Refuses nothing: run `blocker_tips` and
    `unlanded_stale_blockers` first. The inputs are not changed.
    """
    if not remaining_subtasks(selected):
        return [replace(selected, blocked_by=[])]
    kept = [blocker for blocker in _stacked_on(_blockers(stories, selected)) if _tip(blocker, branch_prefix) in local_tips]
    return [*(replace(blocker, blocked_by=[]) for blocker in kept), replace(selected, blocked_by=[blocker.id for blocker in kept])]


def unlanded_stale_blockers(
    stories: Sequence[StoryPlan], selected: StoryPlan, *, branch_prefix: str, local_tips: Collection[str],
) -> None:
    """Refuse the stale, in-play blockers of `selected` whose tip `blocker_tips` names but `local_tips` does not hold.

    A stale blocker's card is not `done`, so a missing tip does not mean its work has landed: `StoryBlockedError` names
    every such blocker, in `stories`' order, and its message names each missing branch and says it is not local. A
    `selected` with no remaining subtask, a `done`, `merged` or out-of-play blocker and a blocker whose tip is local are
    never refused. The inputs are not changed.
    """
    if not remaining_subtasks(selected):
        return
    blockers = _blockers(stories, selected)
    stale = _stale(blockers)
    unlanded = [
        blocker for blocker in _stacked_on(blockers)
        if blocker.id in stale and _tip(blocker, branch_prefix) not in local_tips
    ]
    if unlanded:
        raise StoryBlockedError(
            selected.id, selected.title, [(blocker.id, blocker.title) for blocker in unlanded],
            advice=_unlanded_advice([_tip(blocker, branch_prefix) for blocker in unlanded]),
        )


def _unlanded_advice(branches: list[str]) -> str:
    named = ", ".join(branches)
    if len(branches) == 1:
        return (
            f"every subtask of it is done but its card is not, and its last subtask's branch {named} is not a local "
            "branch; set the card done by hand or restore the branch"
        )
    return (
        f"every subtask of each is done but their cards are not, and their last subtasks' branches {named} are not "
        "local branches; set the cards done by hand or restore the branches"
    )


def _blockers(stories: Sequence[StoryPlan], selected: StoryPlan) -> list[StoryPlan]:
    wanted = set(selected.blocked_by)
    return [story for story in stories if story.id in wanted]


def _stale(blockers: list[StoryPlan]) -> set[str]:
    return {story.id for story, _ in stale_story_anchors(blockers)}


def _stacked_on(blockers: list[StoryPlan]) -> list[StoryPlan]:
    stale = _stale(blockers)
    return [
        blocker for blocker in blockers
        if blocker.subtasks
        and (blocker.status.lower() == "done" or (blocker.id in stale and not is_out_of_play(blocker.status)))
    ]


def _tip(blocker: StoryPlan, branch_prefix: str) -> str:
    return subtask_branch(branch_prefix, blocker.subtasks[-1])
