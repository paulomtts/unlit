from pathlib import Path

from tests.fakes.fake_run_records import FakeRunRecords
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun

STORY = StoryRun(card_id="bases", title="Merged bases", level=0, status="started")
SUBTASK = SubtaskRun(card_id="base-s9", branch="m7/base", base_branch="m7/a", status="started", worktree_path=Path("/w/wt"))


def test_both_writes_are_journalled_in_order_into_a_shared_journal():
    journal: list[tuple] = [("before",)]
    port: RunRecords = FakeRunRecords(journal)
    port.record_story(STORY)
    port.record_subtask("bases", SUBTASK)
    port.record_subtask("bases", SUBTASK)
    assert journal == [("before",), ("record_story", STORY), ("record_subtask", "bases", SUBTASK),
                       ("record_subtask", "bases", SUBTASK)]
