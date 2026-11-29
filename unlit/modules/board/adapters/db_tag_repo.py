from collections.abc import Sequence

from unlit.modules.board.domain.published import EntityTag, TagCount
from unlit.platform.sql.client import SqliteClient

_ADD = "INSERT OR IGNORE INTO tags (entity_id, tag) VALUES (?, ?)"
_REMOVE = "DELETE FROM tags WHERE entity_id = ? AND tag = ?"
_COUNTS = ("SELECT tags.tag AS tag, COUNT(*) AS count FROM tags "
           "JOIN entities ON entities.id = tags.entity_id AND entities.project_id = ? GROUP BY tags.tag ORDER BY tags.tag")
_IN_PROJECT = ("SELECT tags.entity_id AS entity_id, tags.tag AS tag FROM tags "
               "JOIN entities ON entities.id = tags.entity_id AND entities.project_id = ? ORDER BY tags.entity_id, tags.tag")


class DbTagRepo:
    def __init__(self, client: SqliteClient) -> None:
        self._client = client

    def on(self, entity_id: str) -> tuple[str, ...]:
        with self._client.connect() as connection:
            rows = connection.execute("SELECT tag FROM tags WHERE entity_id = ? ORDER BY tag", (entity_id,)).fetchall()
        return tuple(row["tag"] for row in rows)

    def add(self, entity_id: str, tags: Sequence[str]) -> None:
        self._write(_ADD, entity_id, tags)

    def remove(self, entity_id: str, tags: Sequence[str]) -> None:
        self._write(_REMOVE, entity_id, tags)

    def counts(self, project_id: str) -> tuple[TagCount, ...]:
        with self._client.connect() as connection:
            rows = connection.execute(_COUNTS, (project_id,)).fetchall()
        return tuple(TagCount(tag=row["tag"], count=row["count"]) for row in rows)

    def in_project(self, project_id: str) -> tuple[EntityTag, ...]:
        with self._client.connect() as connection:
            rows = connection.execute(_IN_PROJECT, (project_id,)).fetchall()
        return tuple(EntityTag(entity_id=row["entity_id"], tag=row["tag"]) for row in rows)

    def _write(self, statement: str, entity_id: str, tags: Sequence[str]) -> None:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                connection.executemany(statement, [(entity_id, tag) for tag in tags])
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
