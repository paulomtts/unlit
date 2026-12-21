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
    ignored. A blocker that is stale (`stale_story_anchors`: not closed, no remaining subtask, a done subtask) counts as
    `done`. A blocker neither finished, out of play nor stale, in any case, is open: `StoryBlockedError` names every
    open one, in that order. Else the answer is, in that order, the branch of the last subtask of each blocker that has
    subtasks and whose status is `done` in any case, or that is stale and not out of play; a `merged`, an out-of-play or
    a subtask-less blocker gives none.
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
    """A story run's stories: the done blockers `selected` stacks on, each with no `blocked_by`, then `selected` with
    `blocked_by` their ids, in `stories`' order.

    A `selected` with no remaining subtask is `[selected]` with no `blocked_by`. Otherwise a blocker is kept when
    `blocker_tips` would name its tip and that tip is in `local_tips`. Refuses nothing: run `blocker_tips` first. The
    inputs are not changed.
    """
    if not remaining_subtasks(selected):
        return [replace(selected, blocked_by=[])]
    kept = [blocker for blocker in _stacked_on(_blockers(stories, selected)) if _tip(blocker, branch_prefix) in local_tips]
    return [*(replace(blocker, blocked_by=[]) for blocker in kept), replace(selected, blocked_by=[blocker.id for blocker in kept])]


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
