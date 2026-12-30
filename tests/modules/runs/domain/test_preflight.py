from dataclasses import FrozenInstanceError, replace
from pathlib import Path

import pytest

from tests.modules.runs.builders import a_card_node, a_milestone_run
from unlit.modules.runs.domain.census import Census
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.preflight import (
    BoardPreflight,
    CardPreflight,
    MilestonePreflight,
    PlanRefused,
    RecordedMilestoneRun,
)
from unlit.modules.runs.domain.published import Card

RUN_ID = "20260924T120000Z-10000000"
CARD_BRANCH = "m3/task-subtask-20000000"


def a_preflight() -> MilestonePreflight:
    return MilestonePreflight(
        root=Path("/repo"),
        resumed=None,
        milestone_card=a_card_node(1, "Milestone 3: orchestration"),
        plan=Census("Milestone 3: orchestration", []),
        levels=[],
        tips=[],
        keys=["card:m"],
        base_branch="main",
        branch_prefix="m3",
        max_concurrent=1,
        run_id=RUN_ID,
        run_record=a_milestone_run(RUN_ID),
    )


def a_card_preflight() -> CardPreflight:
    return CardPreflight(
        root=Path("/repo"),
        card=Card(id="c2", title="subtask", status="todo", parent_id="c1"),
        parent=Card(id="c1", title="story", status="todo"),
        branch=CARD_BRANCH,
        worktree=Path("/repo/.claude/worktrees/m3/task-subtask-20000000"),
        base_branch="main",
        claims=["card:c2"],
        run_id=RUN_ID,
        run_record=a_milestone_run(RUN_ID, workflow="task"),
        story=StoryRun(card_id="c1", title="story", level=0, status="started", tip_branch=CARD_BRANCH),
        subtask=SubtaskRun(card_id="c2", branch=CARD_BRANCH, base_branch="main", status="started"),
    )


def test_a_preflight_is_frozen_and_equal_by_value():
    preflight = a_preflight()

    with pytest.raises(FrozenInstanceError):
        preflight.run_id = "other"  # type: ignore[misc]

    assert (preflight == a_preflight(), preflight.run_id) == (True, RUN_ID)


def test_a_preflight_answers_no_warnings_unless_given():
    warned = replace(a_preflight(), warnings=("w",))

    assert (a_preflight().warnings, warned.warnings, warned == a_preflight()) == ((), ("w",), False)


def test_a_card_preflight_is_frozen_and_equal_by_value():
    preflight = a_card_preflight()

    with pytest.raises(FrozenInstanceError):
        preflight.branch = "other"  # type: ignore[misc]

    assert (preflight == a_card_preflight(), preflight.branch) == (True, CARD_BRANCH)


def a_board_preflight() -> BoardPreflight:
    milestone = a_card_node(1, "Milestone 3: orchestration")
    return BoardPreflight(
        root=Path("/repo"),
        base_branch="main",
        max_concurrent=2,
        levels=[[milestone]],
        milestones=[milestone],
        prefixes={milestone.id: "m3"},
        bases={milestone.id: "main"},
        levels_payload=[{"level": 0, "milestones": [milestone.id]}],
    )


def test_a_board_preflight_is_frozen_and_equal_by_value():
    preflight = a_board_preflight()

    with pytest.raises(FrozenInstanceError):
        preflight.base_branch = "other"  # type: ignore[misc]

    assert (preflight == a_board_preflight(), preflight.base_branch) == (True, "main")


def a_recorded_run() -> RecordedMilestoneRun:
    story = StoryRun(card_id="c1", title="story", level=0, status="pending", tip_branch=CARD_BRANCH)
    subtask = SubtaskRun(card_id="c2", branch=CARD_BRANCH, base_branch="main", status="pending")
    return RecordedMilestoneRun(run_id=RUN_ID, token="lease-token", rows={"c1": (story, {"c2": subtask})}, checkpoints=None)


def test_a_recorded_milestone_run_is_frozen_and_equal_by_value():
    recorded = a_recorded_run()

    with pytest.raises(FrozenInstanceError):
        recorded.token = "other"  # type: ignore[misc]

    assert (recorded == a_recorded_run(), recorded.token, recorded.checkpoints) == (True, "lease-token", None)


def test_a_recorded_milestone_run_took_over_nothing_by_default():
    assert a_recorded_run().took_over is None


def test_a_plan_refused_is_frozen_and_equal_by_value():
    detail = "CardShapeError: card shape: a story is not one chain"
    refused = PlanRefused(detail)

    with pytest.raises(FrozenInstanceError):
        refused.detail = "other"  # type: ignore[misc]

    assert (refused == PlanRefused(detail), refused.detail) == (True, detail)
