from collections.abc import Sequence

from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.domain.bases import BASES_STORY_ID
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.integration import INTEGRATE_STORY_ID
from unlit.modules.runs.domain.lane import LaneOutcome
from unlit.modules.runs.domain.models import Run


def left_started(run: Run, outcomes: Sequence[LaneOutcome], stories: Sequence[StoryPlan]) -> list[tuple[str, str]]:
    """One pair `(story id, status)` for each story row of `run` whose status is `started`, in the order of
    `run.stories`; the rows of the stories `integrate` and `bases` never give a pair.

    The status is `done` when the first outcome of `outcomes` whose `story` is the row's story has kind `done`, or when
    no outcome has that story and `stories` holds a story of that id with no remaining subtask; else `stopped`. An
    outcome with no story matches no row. Nothing given is changed and nothing is raised.
    """
    kinds: dict[str, str] = {}
    for outcome in outcomes:
        if outcome.story is not None:
            kinds.setdefault(outcome.story, outcome.kind)
    planned = {story.id: story for story in stories}
    return [
        (row.card_id, _closed(kinds.get(row.card_id), planned.get(row.card_id)))
        for row in run.stories
        if row.status == "started" and row.card_id not in (INTEGRATE_STORY_ID, BASES_STORY_ID)
    ]


def _closed(kind: str | None, story: StoryPlan | None) -> str:
    if kind is not None:
        return "done" if kind == "done" else "stopped"
    return "done" if story is not None and not remaining_subtasks(story) else "stopped"
