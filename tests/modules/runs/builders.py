from unlit.modules.runs.domain.census import StoryPlan, SubtaskPlan
from unlit.modules.runs.domain.published import CardNode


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


def a_subtask_plan(id: str, status: str = "todo", title: str | None = None) -> SubtaskPlan:
    return SubtaskPlan(id=id, title=f"subtask {id}" if title is None else title, status=status)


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
