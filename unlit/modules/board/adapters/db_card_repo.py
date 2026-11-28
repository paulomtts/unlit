from unlit.modules.board.domain.published import Card, Owner
from unlit.platform.sql.client import SqliteClient

_COLUMNS = "id, title, description, status, parent_id, created_at, updated_at"
_QUALIFIED = ", ".join(f"cards.{column}" for column in _COLUMNS.split(", "))


class DbCardRepo:
    def __init__(self, client: SqliteClient) -> None:
        self._client = client

    def add(self, project_id: str, card: Card) -> None:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                connection.execute("INSERT INTO entities (id, kind, project_id) VALUES (?, 'card', ?)", (card.id, project_id))
                connection.execute(
                    f"INSERT INTO cards ({_COLUMNS}) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (card.id, card.title, card.description, card.status, card.parent_id, card.created_at, card.updated_at),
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
            rows = connection.execute("SELECT id FROM cards WHERE parent_id = ? ORDER BY created_at", (card_id,)).fetchall()
        return tuple(row["id"] for row in rows)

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
