from pathlib import Path

from tests.fakes.fake_run_records import FakeRunRecords
from unlit.modules.runs.application.services.story_recorder_service import StoryRecorderService
from unlit.modules.runs.domain.lane import LaneOutcome
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun

STORY = "s1"
LEVEL = 2
FIRST, SECOND, UNPLANNED = "t1", "t2", "t9"


def a_planned_story() -> StoryRun:
    return StoryRun(card_id=STORY, title="story s1", level=LEVEL, status="pending", tip_branch="m3/t2")


def a_planned_subtask(card_id: str, base_branch: str) -> SubtaskRun:
    return SubtaskRun(
        card_id=card_id, branch=f"m3/{card_id}", base_branch=base_branch, status="pending",
        worktree_path=Path(f"/repo/.worktrees/m3-{card_id}"),
    )


def a_recorder() -> tuple[StoryRecorderService, FakeRunRecords, StoryRun, dict[str, SubtaskRun]]:
    records = FakeRunRecords()
    story = a_planned_story()
    subtasks = {FIRST: a_planned_subtask(FIRST, "main"), SECOND: a_planned_subtask(SECOND, "m3/t1")}
    return StoryRecorderService(records, STORY, LEVEL, story, subtasks), records, story, subtasks


def with_status(row, status: str):
    return row.model_copy(update={"status": status})


def test_the_first_started_subtask_records_the_subtask_then_the_story_started():
    recorder, records, story, subtasks = a_recorder()

    row = recorder.started(subtask_id=FIRST, first=True)

    assert records.journal == [
        ("record_subtask", STORY, with_status(subtasks[FIRST], "started")),
        ("record_story", with_status(story, "started")),
    ]
    assert (
        row is records.journal[0][2], row == with_status(subtasks[FIRST], "started"), row is subtasks[FIRST],
        records.journal[1][1] is story, subtasks[FIRST].status, story.status,
    ) == (True, True, False, False, "pending", "pending")


def test_a_later_started_subtask_records_only_the_subtask():
    recorder, records, story, subtasks = a_recorder()

    recorder.started(subtask_id=SECOND, first=False)

    assert records.journal == [("record_subtask", STORY, with_status(subtasks[SECOND], "started"))]

    recorder.started(subtask_id=FIRST, first=True)
    recorder.started(subtask_id=FIRST, first=True)

    assert records.journal[1:] == [
        ("record_subtask", STORY, with_status(subtasks[FIRST], "started")),
        ("record_story", with_status(story, "started")),
        ("record_subtask", STORY, with_status(subtasks[FIRST], "started")),
        ("record_story", with_status(story, "started")),
    ]


def test_a_done_subtask_is_recorded_done_from_its_started_row_and_counted_in_order():
    recorder, records, story, subtasks = a_recorder()
    recorder.started(subtask_id=FIRST, first=True)
    recorder.started(subtask_id=SECOND, first=False)
    del records.journal[:]

    recorder.subtask_done(SECOND, "tip-of-second")
    recorder.subtask_done(FIRST, "tip-of-first")
    outcome = recorder.done()

    assert records.journal == [
        ("record_subtask", STORY, with_status(subtasks[SECOND], "done")),
        ("record_subtask", STORY, with_status(subtasks[FIRST], "done")),
        ("record_story", with_status(story, "done")),
    ]
    assert (outcome.completed, "tip-of" in repr(records.journal)) == ((SECOND, FIRST), False)


def test_done_records_the_story_done_and_answers_its_outcome():
    recorder, records, story, _ = a_recorder()
    recorder.started(subtask_id=FIRST, first=True)
    recorder.subtask_done(FIRST, "m3/t1")
    recorder.add_warnings(["slow gate"])
    del records.journal[:]

    outcome = recorder.done()

    assert (records.journal, outcome) == (
        [("record_story", with_status(story, "done"))],
        LaneOutcome(
            kind="done", story=STORY, level=LEVEL, subtask=None, completed=(FIRST,), warnings=("slow gate",),
            base=None, primary=False,
        ),
    )


def test_warnings_are_kept_in_arrival_order_across_calls():
    recorder, records, _, _ = a_recorder()

    recorder.add_warnings(["a", "b"])
    recorder.add_warnings(["c"])

    assert (recorder.done().warnings, len(records.journal)) == (("a", "b", "c"), 1)
