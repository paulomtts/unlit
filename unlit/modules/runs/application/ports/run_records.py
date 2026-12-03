from typing import Protocol

from unlit.modules.runs.domain.models import StoryRun, SubtaskRun


class RunRecords(Protocol):
    """The writes `runs` makes to the records of the run it is driving."""

    def record_story(self, story: StoryRun) -> None:
        """Insert or update the row of `story` in the run."""
        ...

    def record_subtask(self, story_id: str, subtask: SubtaskRun) -> None:
        """Insert or update the row of `subtask` under the story `story_id`."""
        ...
