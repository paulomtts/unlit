from collections.abc import Mapping, Sequence

from unlit.infra.sql.client import SqliteClient
from unlit.modules.board.domain.published import Reference, StoredRef

_ADD = "INSERT OR IGNORE INTO refs (src_id, dst_id, origin) VALUES (?, ?, 'explicit')"
_REMOVE = "DELETE FROM refs WHERE src_id = ? AND dst_id = ? AND origin = 'explicit'"
_UNLINK = "DELETE FROM refs WHERE src_id = ? AND origin = 'link'"
_LINK = "INSERT INTO refs (src_id, dst_id, origin) VALUES (?, ?, 'link')"
_MENTIONING = (
    "SELECT cards.id AS id FROM cards JOIN entities ON entities.id = cards.id "
    "WHERE entities.project_id = ? AND cards.description LIKE ? ESCAPE '\\' "
    "UNION SELECT issues.id FROM issues JOIN entities ON entities.id = issues.id "
    "WHERE entities.project_id = ? AND issues.body LIKE ? ESCAPE '\\' "
    "UNION SELECT comments.entity_id FROM comments JOIN entities ON entities.id = comments.entity_id "
    "WHERE entities.project_id = ? AND comments.body LIKE ? ESCAPE '\\' ORDER BY id"
)
_ENDS = (
    "SELECT refs.{end} AS id, entities.kind AS kind, COALESCE(cards.title, issues.title, documents.title) AS title, "
    "refs.origin AS origin FROM refs LEFT JOIN entities ON entities.id = refs.{end} "
    "LEFT JOIN cards ON cards.id = refs.{end} LEFT JOIN issues ON issues.id = refs.{end} "
    "LEFT JOIN documents ON documents.id = refs.{end} WHERE refs.{start} = ? ORDER BY refs.origin, refs.{end}"
)
_OUTGOING = _ENDS.format(start="src_id", end="dst_id")
_INCOMING = _ENDS.format(start="dst_id", end="src_id")
_PROJECT_ENDS = (
    "SELECT refs.{start} AS listed, refs.{end} AS id, other.kind AS kind, "
    "COALESCE(cards.title, issues.title, documents.title) AS title, refs.origin AS origin FROM refs "
    "JOIN entities AS mine ON mine.id = refs.{start} AND mine.project_id = ? "
    "LEFT JOIN entities AS other ON other.id = refs.{end} LEFT JOIN cards ON cards.id = refs.{end} "
    "LEFT JOIN issues ON issues.id = refs.{end} LEFT JOIN documents ON documents.id = refs.{end} "
    "ORDER BY refs.{start}, refs.origin, refs.{end}"
)
_OUTGOING_IN = _PROJECT_ENDS.format(start="src_id", end="dst_id")
_INCOMING_IN = _PROJECT_ENDS.format(start="dst_id", end="src_id")
_EXPLICIT_FROM = (
    "SELECT refs.src_id AS src_id, refs.dst_id AS dst_id, refs.origin AS origin FROM refs "
    "JOIN entities ON entities.id = refs.src_id AND entities.project_id = ? "
    "WHERE refs.origin = 'explicit' ORDER BY refs.src_id, refs.dst_id"
)


class DbRefRepo:
    def __init__(self, client: SqliteClient) -> None:
        self._client = client

    def add(self, src_id: str, dst_id: str) -> None:
        self._write((_ADD, [(src_id, dst_id)]))

    def remove(self, src_id: str, dst_id: str) -> None:
        self._write((_REMOVE, [(src_id, dst_id)]))

    def relink(self, src_id: str, dst_ids: Sequence[str]) -> None:
        self._write((_UNLINK, [(src_id,)]), (_LINK, [(src_id, dst_id) for dst_id in dst_ids]))

    def mentioning(self, project_id: str, stem: str) -> tuple[str, ...]:
        pattern = "%" + stem.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        with self._client.connect() as connection:
            rows = connection.execute(_MENTIONING, (project_id, pattern) * 3).fetchall()
        return tuple(row["id"] for row in rows)

    def outgoing(self, entity_id: str) -> tuple[Reference, ...]:
        return self._ends(_OUTGOING, entity_id)

    def incoming(self, entity_id: str) -> tuple[Reference, ...]:
        return self._ends(_INCOMING, entity_id)

    def outgoing_in(self, project_id: str) -> Mapping[str, tuple[Reference, ...]]:
        return self._grouped(_OUTGOING_IN, project_id)

    def incoming_in(self, project_id: str) -> Mapping[str, tuple[Reference, ...]]:
        return self._grouped(_INCOMING_IN, project_id)

    def explicit_from(self, project_id: str) -> tuple[StoredRef, ...]:
        with self._client.connect() as connection:
            rows = connection.execute(_EXPLICIT_FROM, (project_id,)).fetchall()
        return tuple(StoredRef(src_id=row["src_id"], dst_id=row["dst_id"], origin=row["origin"]) for row in rows)

    def _ends(self, sql: str, entity_id: str) -> tuple[Reference, ...]:
        with self._client.connect() as connection:
            rows = connection.execute(sql, (entity_id,)).fetchall()
        return tuple(Reference(id=row["id"], kind=row["kind"], title=row["title"], origin=row["origin"]) for row in rows)

    def _grouped(self, sql: str, project_id: str) -> Mapping[str, tuple[Reference, ...]]:
        with self._client.connect() as connection:
            rows = connection.execute(sql, (project_id,)).fetchall()
        grouped: dict[str, list[Reference]] = {}
        for row in rows:
            grouped.setdefault(row["listed"], []).append(Reference(id=row["id"], kind=row["kind"], title=row["title"],
                                                                   origin=row["origin"]))
        return {entity_id: tuple(references) for entity_id, references in grouped.items()}

    def _write(self, *steps: tuple[str, Sequence[tuple[str, ...]]]) -> None:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                for statement, rows in steps:
                    connection.executemany(statement, rows)
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
