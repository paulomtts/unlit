from pathlib import Path

import pytest

from tests.fakes.edges import REPO
from tests.modules.runs.application.wired import RunSeed, Wired, a_repository, wired
from tests.modules.runs.builders import a_plan_story, a_plan_subtask, a_run
from unlit.modules.runs.application.logic.plan_levels import plan_levels
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.services.plan_record_service import PlanRecordService
from unlit.modules.runs.domain.census import StoryPlan, SubtaskPlan
from unlit.modules.runs.domain.models import Run, StoryRun, SubtaskRun

PREFIX = "m3"


def branch_of(subtask: SubtaskPlan) -> str:
    return subtask_branch(PREFIX, subtask)


def a_pending_row(subtask: SubtaskPlan, base_branch: str) -> SubtaskRun:
    return SubtaskRun(
        card_id=subtask.id, branch=branch_of(subtask), base_branch=base_branch, status="pending",
        worktree_path=worktree_for(REPO, branch_of(subtask)),
    )


def a_pending_story(story: StoryPlan, level: int, tip: SubtaskPlan, subtasks: list[SubtaskRun]) -> StoryRun:
    return StoryRun(
        card_id=story.id, title=story.title, level=level, status="pending", tip_branch=branch_of(tip),
        subtasks=subtasks,
    )


def a_recorded_run() -> tuple[Wired, Run]:
    a_repository()
    run = a_run([]).model_copy(update={"repo_dir": REPO})
    w = wired(recorded=[RunSeed(run)])
    w.app.ports.runs.records.locate(REPO)
    return w, run


def recorded_plan(
    w: Wired, run: Run, stories: list[StoryPlan], root: Path = REPO,
) -> dict[str, tuple[StoryRun, dict[str, SubtaskRun]]]:
    records = w.app.ports.runs.records
    with records.hold(run.id, ()):
        return PlanRecordService(records).record_plan(
            plan_levels(stories, branch_prefix=PREFIX, base_branch="main"), root=root, branch_prefix=PREFIX,
        )


def stored(w: Wired, run: Run) -> list[StoryRun]:
    loaded = w.run(run.id)
    assert loaded is not None
    return loaded.stories


def test_the_plan_is_recorded_pending_story_then_its_remaining_subtasks():
    a1, a2, b1 = a_plan_subtask(11), a_plan_subtask(12), a_plan_subtask(21)
    a = a_plan_story(1, [a1, a2])
    b = a_plan_story(2, [b1], blocked_by=[a.id])
    w, run = a_recorded_run()

    rows = recorded_plan(w, run, [a, b])

    assert stored(w, run) == [
        a_pending_story(a, 0, a2, [a_pending_row(a1, "main"), a_pending_row(a2, branch_of(a1))]),
        a_pending_story(b, 1, b1, [a_pending_row(b1, branch_of(a2))]),
    ]
    assert (list(rows), list(rows[a.id][1]), list(rows[b.id][1])) == ([a.id, b.id], [a1.id, a2.id], [b1.id])
    assert [(story, list(subtasks.values())) for story, subtasks in rows.values()] == [
        (story.model_copy(update={"subtasks": []}), story.subtasks) for story in stored(w, run)
    ]


def test_a_done_subtask_is_not_recorded_but_still_anchors_the_next():
    a1, a2 = a_plan_subtask(11, "done"), a_plan_subtask(12)
    a = a_plan_story(1, [a1, a2])
    w, run = a_recorded_run()

    rows = recorded_plan(w, run, [a])

    assert (stored(w, run), list(rows[a.id][1])) == (
        [a_pending_story(a, 0, a2, [a_pending_row(a2, branch_of(a1))])], [a2.id],
    )


def test_a_relative_root_records_nothing():
    a = a_plan_story(1, [a_plan_subtask(11)])
    w, run = a_recorded_run()

    with pytest.raises(ValueError, match="absolute root") as raised:
        recorded_plan(w, run, [a], root=Path("repo"))

    assert (str(raised.value), stored(w, run)) == ("record_plan needs an absolute root, got PosixPath('repo')", [])
