import sqlite3
from collections.abc import Collection, Sequence

from unlit.modules.board.domain.errors import SnapshotInconsistent
from unlit.modules.board.domain.incoming import IncomingEntry, PlacedEntry
from unlit.platform.sql.client import SqliteClient

_PROJECT = "INSERT INTO projects (id, name, root_path, created_at) VALUES (?, ?, ?, ?)"
_WIPE = "DELETE FROM entities WHERE project_id = ?"
_ENTITY = "INSERT INTO entities (id, kind, project_id) VALUES (?, ?, ?)"
_CARD = "INSERT INTO cards (id, title, description, status, parent_id, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)"
_ISSUE = "INSERT INTO issues (id, title, body, status, close_reason, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)"
_DOCUMENT = ("INSERT INTO documents (id, project_id, title, source_path, stem, content_hash, created_at, updated_at) "
             "VALUES (?, ?, ?, ?, ?, ?, ?, ?)")
_BLOCKED_BY = "INSERT INTO blocked_by (card_id, blocks_on_id) VALUES (?, ?)"
_COMMENT = "INSERT INTO comments (id, entity_id, author, body, created_at) VALUES (?, ?, ?, ?, ?)"
_TAG = "INSERT INTO tags (entity_id, tag) VALUES (?, ?)"
_REF = "INSERT INTO refs (src_id, dst_id, origin) VALUES (?, ?, 'explicit')"


class DbBoardLoader:
    def __init__(self, client: SqliteClient) -> None:
        self._client = client

    def load(self, placed: Sequence[PlacedEntry], replaced: Collection[str]) -> None:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                _write(connection, placed, replaced)
                connection.commit()
            except sqlite3.IntegrityError as error:
                connection.rollback()
                raise SnapshotInconsistent(str(error)) from error
            except BaseException:
                connection.rollback()
                raise


def _write(connection: sqlite3.Connection, placed: Sequence[PlacedEntry], replaced: Collection[str]) -> None:
    connection.executemany(_PROJECT, [(item.target.id, item.target.name, item.target.root_path, item.target.created_at)
                                      for item in placed if item.registered])
    for project_id in replaced:
        connection.execute(_WIPE, (project_id,))
    for item in placed:
        _entities(connection, item.target.id, item.entry)
    for item in placed:
        _links(connection, item.entry)


def _entities(connection: sqlite3.Connection, project_id: str, entry: IncomingEntry) -> None:
    for item in entry.cards:
        card = item.card
        connection.execute(_ENTITY, (card.id, "card", project_id))
        connection.execute(_CARD, (card.id, card.title, card.description, card.status, card.parent_id, card.created_at, card.updated_at))
    for issue in entry.issues:
        connection.execute(_ENTITY, (issue.id, "issue", project_id))
        connection.execute(_ISSUE, (issue.id, issue.title, issue.body, issue.status, issue.close_reason, issue.created_at,
                                    issue.updated_at))
    for item in entry.documents:
        document = item.document
        connection.execute(_ENTITY, (document.id, "document", project_id))
        connection.execute(_DOCUMENT, (document.id, project_id, document.title, document.source_path, document.stem,
                                       document.content_hash, document.created_at, document.updated_at))


def _links(connection: sqlite3.Connection, entry: IncomingEntry) -> None:
    connection.executemany(_BLOCKED_BY, [(item.card.id, blocker_id) for item in entry.cards for blocker_id in item.blocked_by])
    connection.executemany(_COMMENT, [(comment.id, comment.entity_id, comment.author, comment.body, comment.created_at)
                                      for comment in entry.comments])
    connection.executemany(_TAG, [(tag.entity_id, tag.tag) for tag in entry.tags])
    connection.executemany(_REF, [(ref.src_id, ref.dst_id) for ref in entry.refs])
