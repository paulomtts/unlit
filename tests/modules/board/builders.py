from datetime import UTC, datetime
from uuid import UUID

from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Card, Owner

NOW = datetime(2026, 11, 28, 20, 10, 15, 123456, tzinfo=UTC)
AN_ID = UUID("7c9e6679-7425-40de-944b-e07fc1f90ae7")
OLD = "2026-01-02T03:04:05.000006+00:00"
LATER = "2026-02-03T04:05:06.000007+00:00"
HOME = Owner(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", name="home")
AWAY = Owner(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away")
C1_ID = "c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1"
C2_ID = "c2c2c2c2-c2c2-4c2c-8c2c-c2c2c2c2c2c2"
P1_ID = "d1d1d1d1-d1d1-4d1d-8d1d-d1d1d1d1d1d1"
F1_ID = "e1e1e1e1-e1e1-4e1e-8e1e-e1e1e1e1e1e1"
K1_ID = "f1f1f1f1-f1f1-4f1f-8f1f-f1f1f1f1f1f1"
K2_ID = "f2f2f2f2-f2f2-4f2f-8f2f-f2f2f2f2f2f2"
G1_ID = "a7a7a7a7-a7a7-4a7a-8a7a-a7a7a7a7a7a7"
UNKNOWN = "0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d"


def a_card(
    id: str = C1_ID,
    title: str = "t",
    description: str | None = None,
    status: str = "todo",
    parent_id: str | None = None,
    created_at: str = OLD,
) -> Card:
    return Card(id=id, title=title, description=description, status=status, parent_id=parent_id, created_at=created_at,
                updated_at=created_at)


def a_node(status: str = "todo", parent_id: str | None = None, blocked_by: tuple[str, ...] = (), owner: Owner = HOME,
           title: str = "t") -> Node:
    return Node(kind="card", title=title, owner=owner, status=status, parent_id=parent_id, blocked_by=blocked_by)


def an_issue(status: str, title: str = "t", owner: Owner = HOME) -> Node:
    return Node(kind="issue", title=title, owner=owner, status=status)


def a_document(title: str = "t", owner: Owner = HOME) -> Node:
    return Node(kind="document", title=title, owner=owner, status=None)
