from collections.abc import Collection, Set
from dataclasses import dataclass

from unlit.modules.runs.application.logic.card_status import is_finished
from unlit.modules.runs.domain.census import Census, RecordedWork, StoryPlan
from unlit.modules.runs.domain.published import CardNode


@dataclass(frozen=True)
class JudgedStories:
    """The stories of the board now that an edit touched, and those that gained an open card.

    Both sets hold only ids of stories of the board now; `gained` need not be a subset of `touched`.
    """

    touched: frozenset[str]
    gained: frozenset[str]


def judged_stories(accepted: Census, now: Census, recorded: RecordedWork) -> JudgedStories:
    """Which stories of `now` an edit touched since `accepted`, and which of them gained an open card.

    `accepted` and `now` are raw censuses of the milestone when the run first planned and now. A subtask is recorded when
    its id is a key of `recorded.branches` or `recorded.begun`; finished means `done` or `merged`, in any case.

    A story absent from `accepted` is touched, and gained when one of its subtasks is not finished. A story present in
    both is touched when its subtask ids, in order, differ from those of `accepted`, or when they are equal and some
    subtask that is not recorded is finished on one side and not on the other. It gained when one of its subtasks is not
    finished and either was not an unfinished subtask of that story in `accepted`, or is recorded. Titles, story
    statuses, story `blocked_by`, the order of the stories, subtask branches and changes between unfinished statuses
    touch nothing. A story only `accepted` holds is in neither set. No argument is changed.
    """
    marked = {*recorded.branches, *recorded.begun}
    before = {story.id: story for story in accepted.stories}
    return JudgedStories(
        touched=frozenset(story.id for story in now.stories if _touched(story, before.get(story.id), marked)),
        gained=frozenset(story.id for story in now.stories if _gained(story, before.get(story.id), marked)),
    )


def closed_again(planned: CardNode, tree: CardNode, accepted: CardNode, gained: Collection[str]) -> CardNode:
    """A new copy of `planned` in which each story `tree` and `accepted` both show `done` and not in `gained` reads `done`.

    The three are milestone trees: the root's `children` are the stories, theirs the subtasks. `done` is compared in any
    case and set as exactly `done`; `merged` does not count. Every other story keeps its status in `planned`, as do the
    root, every subtask and every other field; nodes keep their order. No argument is changed, and the answer shares no
    node or list with `planned`.
    """
    closed = _done_story_ids(tree) & _done_story_ids(accepted)
    stories = [
        story.model_copy(deep=True, update={"status": "done"} if story.id in closed and story.id not in gained else None)
        for story in planned.children
    ]
    return planned.model_copy(update={"children": stories, "blocked_by": list(planned.blocked_by)})


def _touched(story: StoryPlan, start: StoryPlan | None, marked: Set[str]) -> bool:
    if start is None or [each.id for each in story.subtasks] != [each.id for each in start.subtasks]:
        return True
    return any(
        each.id not in marked and is_finished(each.status) != is_finished(then.status)
        for each, then in zip(story.subtasks, start.subtasks, strict=True)
    )


def _gained(story: StoryPlan, start: StoryPlan | None, marked: Set[str]) -> bool:
    open_before = set() if start is None else {each.id for each in start.subtasks if not is_finished(each.status)}
    return any(
        not is_finished(each.status) and (each.id not in open_before or each.id in marked) for each in story.subtasks
    )



def _done_story_ids(root: CardNode) -> set[str]:
    return {story.id for story in root.children if story.status.lower() == "done"}
