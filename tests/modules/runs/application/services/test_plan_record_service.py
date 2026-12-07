from pathlib import Path

import pytest

from tests.fakes.fake_run_records import FakeRunRecords
from tests.modules.runs.builders import a_plan_story, a_plan_subtask
from unlit.modules.runs.application.logic.plan_levels import plan_levels
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.services.plan_record_service import PlanRecordService
from unlit.modules.runs.domain.census import StoryPlan, SubtaskPlan
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun

ROOT = Path("/repo")
PREFIX = "m3"


def branch_of(subtask: SubtaskPlan) -> str:
    return subtask_branch(PREFIX, subtask)


def a_pending_row(subtask: SubtaskPlan, base_branch: str) -> SubtaskRun:
    return SubtaskRun(
        card_id=subtask.id, branch=branch_of(subtask), base_branch=base_branch, status="pending",
        worktree_path=worktree_for(ROOT, branch_of(subtask)),
    )


def a_pending_story(story: StoryPlan, level: int, tip: SubtaskPlan) -> StoryRun:
    return StoryRun(card_id=story.id, title=story.title, level=level, status="pending", tip_branch=branch_of(tip))


def test_the_plan_is_recorded_pending_story_then_its_remaining_subtasks():
    a1, a2, b1 = a_plan_subtask(11), a_plan_subtask(12), a_plan_subtask(21)
    a = a_plan_story(1, [a1, a2])
    b = a_plan_story(2, [b1], blocked_by=[a.id])
    records = FakeRunRecords(caller_holds=True)
    levels = plan_levels([a, b], branch_prefix=PREFIX, base_branch="main")

    rows = PlanRecordService(records).record_plan(levels, root=ROOT, branch_prefix=PREFIX)

    journal = records.journal
    assert journal == [
        ("record_story", a_pending_story(a, 0, a2)),
        ("record_subtask", a.id, a_pending_row(a1, "main")),
        ("record_subtask", a.id, a_pending_row(a2, branch_of(a1))),
        ("record_story", a_pending_story(b, 1, b1)),
        ("record_subtask", b.id, a_pending_row(b1, branch_of(a2))),
    ]
    assert (list(rows), list(rows[a.id][1]), list(rows[b.id][1])) == ([a.id, b.id], [a1.id, a2.id], [b1.id])
    assert (
        rows[a.id][0] is journal[0][1], rows[a.id][1][a1.id] is journal[1][2], rows[a.id][1][a2.id] is journal[2][2],
        rows[b.id][0] is journal[3][1], rows[b.id][1][b1.id] is journal[4][2],
    ) == (True, True, True, True, True)


def test_a_done_subtask_is_not_recorded_but_still_anchors_the_next():
    a1, a2 = a_plan_subtask(11, "done"), a_plan_subtask(12)
    a = a_plan_story(1, [a1, a2])
    records = FakeRunRecords(caller_holds=True)

    rows = PlanRecordService(records).record_plan(
        plan_levels([a], branch_prefix=PREFIX, base_branch="main"), root=ROOT, branch_prefix=PREFIX,
    )

    assert (records.journal, list(rows[a.id][1])) == (
        [("record_story", a_pending_story(a, 0, a2)), ("record_subtask", a.id, a_pending_row(a2, branch_of(a1)))],
        [a2.id],
    )


def test_a_relative_root_records_nothing():
    a = a_plan_story(1, [a_plan_subtask(11)])
    records = FakeRunRecords(caller_holds=True)

    with pytest.raises(ValueError, match="absolute root") as raised:
        PlanRecordService(records).record_plan(
            plan_levels([a], branch_prefix=PREFIX, base_branch="main"), root=Path("repo"), branch_prefix=PREFIX,
        )

    assert (str(raised.value), records.journal) == ("record_plan needs an absolute root, got PosixPath('repo')", [])
