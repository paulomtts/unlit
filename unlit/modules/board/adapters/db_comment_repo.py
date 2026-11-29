from unlit.modules.board.domain.published import Comment
from unlit.platform.sql.client import SqliteClient

_COLUMNS = "id, entity_id, author, body, created_at"


class DbCommentRepo:
    def __init__(self, client: SqliteClient) -> None:
        self._client = client

    def add(self, comment: Comment) -> None:
        with self._client.connect() as connection:
            try:
                connection.execute(
                    f"INSERT INTO comments ({_COLUMNS}) VALUES (?, ?, ?, ?, ?)",
                    (comment.id, comment.entity_id, comment.author, comment.body, comment.created_at),
                )
                connection.commit()
            except BaseException:
                connection.rollback()
                raise

    def on(self, entity_id: str) -> tuple[Comment, ...]:
        with self._client.connect() as connection:
            rows = connection.execute(
                f"SELECT {_COLUMNS} FROM comments WHERE entity_id = ? ORDER BY created_at, rowid", (entity_id,)
            ).fetchall()
        return tuple(_comment(row) for row in rows)


def _comment(row) -> Comment:
    return Comment(id=row["id"], entity_id=row["entity_id"], author=row["author"], body=row["body"], created_at=row["created_at"])
