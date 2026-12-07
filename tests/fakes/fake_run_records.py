from unlit.modules.runs.domain.models import StoryRun, SubtaskRun


class FakeRunRecords:
    """`RunRecords` in memory: each write appends `("record_story", story)` or `("record_subtask", story_id, subtask)` to
    `journal`, the list given, kept as that very object, else a new list."""

    def __init__(self, journal: list[tuple] | None = None) -> None:
        self.journal: list[tuple] = journal if journal is not None else []

    def record_story(self, story: StoryRun) -> None:
        self.journal.append(("record_story", story))

    def record_subtask(self, story_id: str, subtask: SubtaskRun) -> None:
        self.journal.append(("record_subtask", story_id, subtask))
