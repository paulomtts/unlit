from collections.abc import Mapping, Sequence

from unlit.infra.sql.client import SqliteClient
from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Card, Owner

_COLUMNS = "id, title, description, status, parent_id, created_at, updated_at"
_WRITABLE = ("title", "description", "status", "parent_id", "updated_at")
_QUALIFIED = ", ".join(f"cards.{column}" for column in _COLUMNS.split(", "))
_GRAPH = (
    "SELECT entities.id, entities.kind, projects.id AS project_id, projects.name AS project_name, "
    "COALESCE(cards.title, issues.title, documents.title) AS title, COALESCE(cards.status, issues.status) AS status, "
    "cards.parent_id FROM entities JOIN projects ON projects.id = entities.project_id "
    "LEFT JOIN cards ON cards.id = entities.id LEFT JOIN issues ON issues.id = entities.id "
    "LEFT JOIN documents ON documents.id = entities.id"
)


class DbCardRepo:
    def __init__(self, client: SqliteClient) -> None:
        self._client = client

    def add(self, project_id: str, card: Card, blocked_by: Sequence[str] = ()) -> None:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                connection.execute("INSERT INTO entities (id, kind, project_id) VALUES (?, 'card', ?)", (card.id, project_id))
                connection.execute(
                    f"INSERT INTO cards ({_COLUMNS}) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (card.id, card.title, card.description, card.status, card.parent_id, card.created_at, card.updated_at),
                )
                connection.executemany(
                    "INSERT INTO blocked_by (card_id, blocks_on_id) VALUES (?, ?)", [(card.id, blocker_id) for blocker_id in blocked_by]
                )
                connection.commit()
            except BaseException:
                connection.rollback()
                raise

    def get(self, card_id: str) -> Card | None:
        with self._client.connect() as connection:
            row = connection.execute(f"SELECT {_COLUMNS} FROM cards WHERE id = ?", (card_id,)).fetchone()
        return None if row is None else _card(row)

    def owner(self, entity_id: str) -> Owner | None:
        with self._client.connect() as connection:
            row = connection.execute(
                "SELECT projects.id, projects.name FROM entities JOIN projects ON projects.id = entities.project_id "
                "WHERE entities.id = ?",
                (entity_id,),
            ).fetchone()
        return None if row is None else Owner(id=row["id"], name=row["name"])

    def children(self, card_id: str) -> tuple[str, ...]:
        with self._client.connect() as connection:
            rows = connection.execute("SELECT id FROM cards WHERE parent_id = ? ORDER BY created_at, id", (card_id,)).fetchall()
        return tuple(row["id"] for row in rows)

    def children_in(self, project_id: str) -> Mapping[str, tuple[str, ...]]:
        with self._client.connect() as connection:
            rows = connection.execute(
                "SELECT cards.id, cards.parent_id FROM cards JOIN entities ON entities.id = cards.id "
                "WHERE entities.project_id = ? AND cards.parent_id IS NOT NULL ORDER BY cards.created_at, cards.id",
                (project_id,),
            ).fetchall()
        grouped: dict[str, list[str]] = {}
        for row in rows:
            grouped.setdefault(row["parent_id"], []).append(row["id"])
        return {parent_id: tuple(child_ids) for parent_id, child_ids in grouped.items()}

    def in_project(self, project_id: str, status: str | None, parent_id: str | None) -> tuple[Card, ...]:
        sql = f"SELECT {_QUALIFIED} FROM cards JOIN entities ON entities.id = cards.id WHERE entities.project_id = ?"
        parameters = [project_id]
        if status is not None:
            sql += " AND cards.status = ?"
            parameters.append(status)
        if parent_id is not None:
            sql += " AND cards.parent_id = ?"
            parameters.append(parent_id)
        with self._client.connect() as connection:
            rows = connection.execute(f"{sql} ORDER BY cards.created_at", parameters).fetchall()
        return tuple(_card(row) for row in rows)

    def parents(self, project_id: str) -> Mapping[str, str | None]:
        with self._client.connect() as connection:
            rows = connection.execute(
                "SELECT cards.id, cards.parent_id FROM cards JOIN entities ON entities.id = cards.id WHERE entities.project_id = ?",
                (project_id,),
            ).fetchall()
        return {row["id"]: row["parent_id"] for row in rows}

    def update(self, card_id: str, changes: Mapping[str, str | None]) -> None:
        unknown = sorted(set(changes) - set(_WRITABLE))
        if unknown:
            raise ValueError(f"not a writable card column: {', '.join(unknown)}")
        columns = [column for column in _WRITABLE if column in changes]
        assignments = ", ".join(f"{column} = ?" for column in columns)
        with self._client.connect() as connection:
            try:
                connection.execute(f"UPDATE cards SET {assignments} WHERE id = ?", (*(changes[c] for c in columns), card_id))
                connection.commit()
            except BaseException:
                connection.rollback()
                raise

    def delete(self, card_ids: Sequence[str]) -> None:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                for card_id in card_ids:
                    if connection.execute("SELECT 1 FROM cards WHERE id = ?", (card_id,)).fetchone() is None:
                        continue
                    connection.execute("DELETE FROM blocked_by WHERE blocks_on_id = ?", (card_id,))
                    connection.execute("DELETE FROM refs WHERE dst_id = ?", (card_id,))
                    connection.execute("DELETE FROM entities WHERE id = ? AND kind = 'card'", (card_id,))
                connection.commit()
            except BaseException:
                connection.rollback()
                raise

    def graph(self) -> Mapping[str, Node]:
        with self._client.connect() as connection:
            rows = connection.execute(_GRAPH).fetchall()
            edges = connection.execute("SELECT card_id, blocks_on_id FROM blocked_by ORDER BY card_id, blocks_on_id").fetchall()
        blocked_by: dict[str, list[str]] = {}
        for edge in edges:
            blocked_by.setdefault(edge["card_id"], []).append(edge["blocks_on_id"])
        return {row["id"]: _node(row, tuple(blocked_by.get(row["id"], ()))) for row in rows}

    def block(self, card_id: str, blocker_id: str) -> None:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                connection.execute("INSERT INTO blocked_by (card_id, blocks_on_id) VALUES (?, ?)", (card_id, blocker_id))
                connection.commit()
            except BaseException:
                connection.rollback()
                raise

    def unblock(self, card_id: str, blocker_id: str) -> None:
        with self._client.connect() as connection:
            try:
                connection.execute("DELETE FROM blocked_by WHERE card_id = ? AND blocks_on_id = ?", (card_id, blocker_id))
                connection.commit()
            except BaseException:
                connection.rollback()
                raise


def _card(row) -> Card:
    return Card(
        id=row["id"],
        title=row["title"],
        description=row["description"],
        status=row["status"],
        parent_id=row["parent_id"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def _node(row, blocked_by: tuple[str, ...]) -> Node:
    owner = Owner(id=row["project_id"], name=row["project_name"])
    if row["kind"] != "card":
        return Node(kind=row["kind"], title=row["title"], owner=owner, status=row["status"])
    return Node(kind="card", title=row["title"], owner=owner, status=row["status"], parent_id=row["parent_id"],
                blocked_by=blocked_by)
