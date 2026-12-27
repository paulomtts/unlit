from collections import Counter

from unlit.modules.runs.domain.census import RecordedWork
from unlit.modules.runs.domain.integration import INTEGRATE_STORY_ID
from unlit.modules.runs.domain.models import Run


def recorded_work(run: Run) -> RecordedWork:
    """What `run` built, read from its rows; `run` is not changed.

    The story `integrate` and its subtasks appear in none of the three fields. `stories` holds the id of every other
    story row, whatever its status. `branches` maps every subtask of those stories whose row is `done` to that row's
    branch. `kept` holds the ids of `branches` whose row's base branch no other `done` row of the same story records; a
    base shared with a row of another story, or with a row of any status but `done`, does not count. A run with no story
    rows gives three empty fields."""
    stories = [story for story in run.stories if story.card_id != INTEGRATE_STORY_ID]
    branches: dict[str, str] = {}
    kept: set[str] = set()
    for story in stories:
        done = [subtask for subtask in story.subtasks if subtask.status == "done"]
        bases = Counter(subtask.base_branch for subtask in done)
        branches.update({subtask.card_id: subtask.branch for subtask in done})
        kept.update(subtask.card_id for subtask in done if bases[subtask.base_branch] == 1)
    return RecordedWork(branches=branches, kept=frozenset(kept), stories=frozenset(story.card_id for story in stories))
