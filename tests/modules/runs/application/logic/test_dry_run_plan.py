from collections.abc import Iterable
from pathlib import Path

import pytest

from tests.modules.runs.builders import a_card_uuid, a_story_plan, a_subtask_plan
from unlit.modules.runs.application.logic.dry_run_plan import compute_dry_run_plan
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.domain.census import StoryPlan, SubtaskPlan
from unlit.modules.runs.domain.dry_run import DryRunPlan
from unlit.modules.runs.domain.errors import DependencyCycleError

PLAN_REPO = Path("/repo")


def plan_id(n: int) -> str:
    return a_card_uuid(f"{n:08x}")


def plan_subtask(n: int, status: str = "todo") -> SubtaskPlan:
    return a_subtask_plan(plan_id(n), status, title=f"subtask {n}")


def plan_story(n: int, subtasks: list[SubtaskPlan], blocked_by: list[str] | None = None, status: str = "todo") -> StoryPlan:
    return a_story_plan(plan_id(n), blocked_by, status, subtasks)


def plan(stories: Iterable[StoryPlan], max_concurrent: int = 4, repo_dir: Path = PLAN_REPO) -> DryRunPlan:
    return compute_dry_run_plan(stories, repo_dir=repo_dir, branch_prefix="m3", base_branch="main", max_concurrent=max_concurrent)


def branch(subtask: SubtaskPlan) -> str:
    return subtask_branch("m3", subtask)


def test_compute_dry_run_plan_computes_levels_bases_roots_and_the_integrate_plan():
    a = plan_story(1, [plan_subtask(11, "done"), plan_subtask(12)])
    b = plan_story(2, [plan_subtask(21)], blocked_by=[plan_id(1)])
    assert plan([a, b]) == DryRunPlan(
        levels=[
            {
                "level": 0,
                "concurrent": 1,
                "stories": [
                    {
                        "story": a.id,
                        "title": a.title,
                        "root": "main",
                        "subtasks": [
                            {
                                "id": plan_id(12),
                                "title": "subtask 12",
                                "status": "todo",
                                "branch": branch(a.subtasks[1]),
                                "base": branch(a.subtasks[0]),
                            },
                        ],
                    },
                ],
            },
            {
                "level": 1,
                "concurrent": 1,
                "stories": [
                    {
                        "story": b.id,
                        "title": b.title,
                        "root": branch(a.subtasks[-1]),
                        "subtasks": [
                            {
                                "id": plan_id(21),
                                "title": "subtask 21",
                                "status": "todo",
                                "branch": branch(b.subtasks[0]),
                                "base": branch(a.subtasks[-1]),
                            },
                        ],
                    },
                ],
            },
        ],
        integrate={
            "branch": "m3-integrate",
            "worktree": "/repo/.claude/worktrees/m3-integrate",
            "order": [
                {"story": a.id, "tip": branch(a.subtasks[-1])},
                {"story": b.id, "tip": branch(b.subtasks[-1])},
            ],
        },
    )


@pytest.mark.parametrize("bound, concurrent", [
    pytest.param(1, [1, 1], id="bound-1"),
    pytest.param(2, [2, 1], id="bound-2"),
    pytest.param(10, [3, 1], id="bound-10"),
])
def test_compute_dry_run_plan_bounds_each_level_by_max_concurrent(bound, concurrent):
    stories = [
        plan_story(1, [plan_subtask(11)]),
        plan_story(2, [plan_subtask(21)]),
        plan_story(3, [plan_subtask(31)]),
        plan_story(4, [plan_subtask(41)], blocked_by=[plan_id(1)]),
    ]
    assert [level["concurrent"] for level in plan(stories, max_concurrent=bound).levels] == concurrent


def test_compute_dry_run_plan_checks_for_blocker_cycles_first():
    a = plan_story(1, [plan_subtask(11)], blocked_by=[plan_id(2)])
    b = plan_story(2, [plan_subtask(21)], blocked_by=[plan_id(1)])
    with pytest.raises(DependencyCycleError) as caught:
        plan([a, b])
    assert f"#{a.id} -> #{b.id} -> #{a.id}" in str(caught.value)


def test_compute_dry_run_plan_marks_only_merged_roots_with_merged_from():
    a = plan_story(1, [plan_subtask(11)])
    b = plan_story(2, [plan_subtask(21)])
    c = plan_story(3, [plan_subtask(31)], blocked_by=[b.id, "outside", a.id])
    rows = {row["story"]: row for level in plan([a, b, c]).levels for row in level["stories"]}
    assert (rows[c.id]["root"], rows[c.id]["merged_from"], list(rows[c.id])) == (
        "m3/base-00000003", [b.id, a.id], ["story", "title", "root", "subtasks", "merged_from"],
    )
    assert ("merged_from" in rows[a.id], "merged_from" in rows[b.id]) == (False, False)


def test_compute_dry_run_plan_accepts_a_one_shot_iterator():
    a = plan_story(1, [plan_subtask(11)])
    b = plan_story(2, [plan_subtask(21)], blocked_by=[plan_id(1)])
    assert plan(iter([a, b])) == plan([a, b])


def test_compute_dry_run_plan_over_an_empty_census():
    assert plan([]) == DryRunPlan(
        levels=[],
        integrate={"branch": "m3-integrate", "worktree": "/repo/.claude/worktrees/m3-integrate", "order": []},
    )


def test_a_story_blocked_by_a_finished_story_roots_on_its_tip():
    a = plan_story(1, [plan_subtask(11, "done")], status="done")
    b = plan_story(2, [plan_subtask(21)], blocked_by=[a.id])
    result = plan([a, b])
    level = result.levels[0]
    row = level["stories"][0]
    assert (len(result.levels), level["level"], [each["story"] for each in level["stories"]]) == (1, 0, [b.id])
    assert (row["root"], row["subtasks"][0]["base"]) == (branch(a.subtasks[0]), branch(a.subtasks[0]))
    assert [entry["story"] for entry in result.integrate["order"]] == [a.id, b.id]


def test_compute_dry_run_plan_refuses_a_relative_repo_dir():
    with pytest.raises(ValueError, match="needs an absolute repo_dir"):
        plan([], repo_dir=Path("repo"))
