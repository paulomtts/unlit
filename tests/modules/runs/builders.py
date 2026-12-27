from pathlib import Path

from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.domain.census import StoryPlan, SubtaskPlan
from unlit.modules.runs.domain.lane import LaneKind, LaneOutcome
from unlit.modules.runs.domain.models import Attempt, Dispatch, PhaseRun, Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runs.domain.published import CardNode
from unlit.modules.runs.domain.resume import RunCheckpoint


def an_id(n: int) -> str:
    return f"{n}0000000-0000-4000-8000-000000000000"[:36]


def a_card_node(n: int, title: str, **extra: object) -> CardNode:
    fields: dict[str, object] = {
        "id": an_id(n),
        "title": title,
        "status": "todo",
        "blocked_by": [],
        "created_at": f"2026-01-0{n}T00:00:00Z",
        "children": [],
    }
    fields.update(extra)
    return CardNode(**fields)


def a_milestone_tree() -> CardNode:
    return a_card_node(
        1,
        "Milestone 12: CSV export",
        children=[
            a_card_node(
                2,
                "Story: CSV writer",
                children=[
                    a_card_node(4, "feat: write rows"),
                    a_card_node(5, "feat: quoting", blocked_by=[an_id(4)]),
                ],
            ),
            a_card_node(
                3,
                "Story: Document it",
                blocked_by=[an_id(2)],
                status="blocked",
                children=[a_card_node(6, "docs: usage", status="blocked")],
            ),
        ],
    )


def a_card_uuid(hex8: str) -> str:
    return f"{hex8}-0000-4000-8000-000000000000"


def a_subtask_plan(id: str, status: str = "todo", title: str | None = None, branch: str | None = None) -> SubtaskPlan:
    return SubtaskPlan(id=id, title=f"subtask {id}" if title is None else title, status=status, branch=branch)


def a_story_plan(
    id: str,
    blocked_by: list[str] | None = None,
    status: str = "todo",
    subtasks: list[SubtaskPlan] | None = None,
) -> StoryPlan:
    return StoryPlan(
        id=id,
        title=f"story {id}",
        status=status,
        blocked_by=list(blocked_by or []),
        subtasks=[a_subtask_plan(f"{id}1")] if subtasks is None else subtasks,
    )


def a_diamond() -> list[StoryPlan]:
    return [a_story_plan("a"), a_story_plan("b", ["a"]), a_story_plan("c", ["a"]), a_story_plan("d", ["b", "c"])]


def a_milestone_root(
    id: str,
    blocked_by: list[str] | None = None,
    status: str = "todo",
    children: list[CardNode] | None = None,
) -> CardNode:
    return CardNode(
        id=id,
        title=f"milestone {id}",
        status=status,
        blocked_by=list(blocked_by or []),
        children=[CardNode(id=f"{id}-story", title="story", status="todo")] if children is None else children,
    )


def a_card(id: str, status: str = "todo", children: list[CardNode] | None = None) -> CardNode:
    return CardNode(id=id, title=f"card {id}", status=status, children=list(children or []))


def an_attempt(n: int, status: str = "ok") -> Attempt:
    return Attempt(
        n=n,
        status=status,
        dispatch=Dispatch(
            harness="claude", model="m", role="r", cwd=Path("/w"), prompt_path=Path("/w/p"), result_path=Path("/w/r"),
        ),
    )


def a_phase_run(name: str, status: str = "done", attempts: list[Attempt] | None = None) -> PhaseRun:
    return PhaseRun(name=name, kind="agent", status=status, attempts=list(attempts or []))


def a_subtask_run(card_id: str, status: str = "started", phases: list[PhaseRun] | None = None) -> SubtaskRun:
    return SubtaskRun(
        card_id=card_id, branch=f"m1/task-{card_id}", base_branch="main", status=status, phases=list(phases or []),
    )


def a_story_run(card_id: str, subtasks: list[SubtaskRun]) -> StoryRun:
    return StoryRun(card_id=card_id, title=f"story {card_id}", level=0, subtasks=subtasks)


def a_run(stories: list[StoryRun] | None = None, config: RunConfig | None = None) -> Run:
    return Run(
        id="20261006T120000Z-eee43099",
        workflow="task",
        repo_dir=Path("/repo"),
        base_branch="main",
        branch_prefix="m1",
        status="escalated",
        config=RunConfig() if config is None else config,
        stories=list(stories or []),
    )


def a_lane_outcome(kind: LaneKind, story: str | None, level: int | None = 0, **fields: object) -> LaneOutcome:
    return LaneOutcome(kind=kind, story=story, level=level, **fields)


def a_plan_id(n: int) -> str:
    return a_card_uuid(f"{n:08x}")


def a_plan_subtask(n: int, status: str = "todo") -> SubtaskPlan:
    return a_subtask_plan(a_plan_id(n), status, f"subtask {n}")


def a_plan_story(n: int, subtasks: list[SubtaskPlan], status: str = "todo", blocked_by: list[str] | None = None) -> StoryPlan:
    return a_story_plan(a_plan_id(n), blocked_by, status, subtasks)


def a_checkpoint(
    card_id: str,
    seq: int,
    reason: str,
    *,
    phase: str | None = None,
    workflow: str = "task",
    digest: str = "task-digest",
    run_id: str = "r1",
) -> RunCheckpoint:
    agent = {"current_turn": None if phase is None else {"kwargs": {"phase": phase, "loop": 0}}, "queue": []}
    return RunCheckpoint(
        run_id=run_id, card_id=card_id, seq=seq, workflow=workflow, digest=digest, reason=reason, agent=agent,
    )


def a_milestone_run(
    run_id: str, milestone_id: str | None = None, status: str = "escalated", workflow: str = "milestone",
) -> Run:
    return Run(
        id=run_id,
        workflow=workflow,
        repo_dir=Path("/repo"),
        base_branch="main",
        branch_prefix="m3",
        status=status,
        milestone_id=milestone_id,
    )


def a_resume_census() -> list[StoryPlan]:
    a = a_plan_story(1, [a_plan_subtask(11, "done"), a_plan_subtask(12), a_plan_subtask(13)])
    b = a_plan_story(2, [a_plan_subtask(21)])
    c = a_plan_story(3, [a_plan_subtask(31)], blocked_by=[a.id, b.id])
    d = a_plan_story(4, [a_plan_subtask(41, "done")], status="done", blocked_by=[a.id, b.id])
    return [a, b, c, d]


def a_board_milestone(
    n: int,
    *,
    blocked_by: tuple[int, ...] = (),
    status: str = "todo",
    done_children: bool = False,
) -> CardNode:
    child_status = "done" if done_children else "todo"
    subtask = CardNode(id=a_plan_id(n * 100 + 2), title=f"subtask of milestone {n}", status=child_status)
    story = CardNode(id=a_plan_id(n * 100 + 1), title=f"story of milestone {n}", status=child_status, children=[subtask])
    return CardNode(
        id=a_plan_id(n),
        title=f"milestone {n}",
        status=status,
        blocked_by=[a_plan_id(blocker) for blocker in blocked_by],
        children=[story],
    )


def a_board_prefix(card: CardNode) -> str:
    return f"p{short_id(card.id)}"
