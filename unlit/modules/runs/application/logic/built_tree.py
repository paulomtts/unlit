from collections.abc import Mapping

from unlit.modules.runs.application.logic.card_status import is_finished, is_out_of_play
from unlit.modules.runs.domain.census import Census, RecordedWork
from unlit.modules.runs.domain.published import CardNode


def built_tree(root: CardNode, recorded: RecordedWork) -> CardNode:
    """The tree a run with `recorded` rows plans from: a new copy of `root` in which only these statuses differ.

    `root.children` are the stories and their `children` the subtasks. A subtask in `recorded.kept` whose status is
    `canceled` or `archived` reads `done`; a subtask that is a key of `recorded.branches` and whose status is
    `in_progress`, and one in `recorded.unmarked`, reads `done`. Then a story whose status is `done` and that has a
    subtask neither finished nor out of play reads `in_progress`. Statuses are compared in any case. The root, a `merged`
    story and every node below a
    subtask keep their status; nodes keep their order and every other field. `root` and `recorded` are not changed,
    and the answer shares no node or list with `root`.
    """
    stories = [_built_story(story, recorded) for story in root.children]
    return root.model_copy(update={"children": stories, "blocked_by": list(root.blocked_by)})


def reopened_stories(root: CardNode, plan: Census) -> list[str]:
    """Ids of the stories of `root` whose status is `done` and whose story in `plan` has status `in_progress`.

    Both statuses are compared in any case; the ids come in the order of `root.children`. A story absent from `plan` is
    not named. Neither argument is changed.
    """
    planned = {story.id: story.status.lower() for story in plan.stories}
    return [
        story.id
        for story in root.children
        if story.status.lower() == "done" and planned.get(story.id) == "in_progress"
    ]


def missed_marks(root: CardNode, plan: Census) -> list[tuple[str, list[str]]]:
    """The subtasks `plan` holds `done` that `root` shows neither finished nor out of play, as `(story id, subtask ids)`.

    Both statuses are compared in any case; stories come in the order of `root.children`, subtasks in their story's, and
    a story with none is left out. Neither argument is changed.
    """
    done = {subtask.id for story in plan.stories for subtask in story.subtasks if subtask.status.lower() == "done"}
    found = [
        (story.id, [each.id for each in story.children if _is_open(each.status) and each.id in done])
        for story in root.children
    ]
    return [(story_id, cards) for story_id, cards in found if cards]


def planned_branches(root: CardNode, recorded: RecordedWork, known: Mapping[str, str]) -> dict[str, str]:
    """The recorded branch of every subtask of `recorded.branches`, and of every subtask of `recorded.begun` that `root`
    does not show finished or that is in `recorded.completed`; any other finished one was finished outside the run, on the
    branch `known` gives it, the one an earlier plan of the run found it on, else on the branch its title gives. `known`
    is read for no other subtask."""
    finished = {each.id for story in root.children for each in story.children if is_finished(each.status)}
    outside = finished - recorded.completed
    begun = {card: branch for card, branch in recorded.begun.items() if card not in outside}
    found = {card: branch for card, branch in known.items() if card in outside}
    return {**found, **begun, **recorded.branches}


def _built_story(story: CardNode, recorded: RecordedWork) -> CardNode:
    subtasks = [_built_subtask(subtask, recorded) for subtask in story.children]
    reopened = story.status.lower() == "done" and any(_is_open(subtask.status) for subtask in subtasks)
    return story.model_copy(
        update={
            "status": "in_progress" if reopened else story.status,
            "children": subtasks,
            "blocked_by": list(story.blocked_by),
        },
    )


def _built_subtask(subtask: CardNode, recorded: RecordedWork) -> CardNode:
    kept = subtask.id in recorded.kept and is_out_of_play(subtask.status)
    missed = subtask.id in recorded.unmarked or (
        subtask.id in recorded.branches and subtask.status.lower() == "in_progress"
    )
    return subtask.model_copy(deep=True, update={"status": "done"} if kept or missed else None)


def _is_open(status: str) -> bool:
    return not is_finished(status) and not is_out_of_play(status)
