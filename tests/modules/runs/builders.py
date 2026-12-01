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
