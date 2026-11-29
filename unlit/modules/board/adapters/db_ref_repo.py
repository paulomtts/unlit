from unlit.modules.board.domain.published import Reference
from unlit.platform.sql.client import SqliteClient

_ADD = "INSERT OR IGNORE INTO refs (src_id, dst_id, origin) VALUES (?, ?, 'explicit')"
_REMOVE = "DELETE FROM refs WHERE src_id = ? AND dst_id = ? AND origin = 'explicit'"
_ENDS = (
    "SELECT refs.{end} AS id, entities.kind AS kind, COALESCE(cards.title, issues.title, documents.title) AS title, "
    "refs.origin AS origin FROM refs LEFT JOIN entities ON entities.id = refs.{end} "
    "LEFT JOIN cards ON cards.id = refs.{end} LEFT JOIN issues ON issues.id = refs.{end} "
    "LEFT JOIN documents ON documents.id = refs.{end} WHERE refs.{start} = ? ORDER BY refs.origin, refs.{end}"
)
_OUTGOING = _ENDS.format(start="src_id", end="dst_id")
_INCOMING = _ENDS.format(start="dst_id", end="src_id")


class DbRefRepo:
    def __init__(self, client: SqliteClient) -> None:
        self._client = client

    def add(self, src_id: str, dst_id: str) -> None:
        self._write(_ADD, src_id, dst_id)

    def remove(self, src_id: str, dst_id: str) -> None:
        self._write(_REMOVE, src_id, dst_id)

    def outgoing(self, entity_id: str) -> tuple[Reference, ...]:
        return self._ends(_OUTGOING, entity_id)

    def incoming(self, entity_id: str) -> tuple[Reference, ...]:
        return self._ends(_INCOMING, entity_id)

    def _ends(self, sql: str, entity_id: str) -> tuple[Reference, ...]:
        with self._client.connect() as connection:
            rows = connection.execute(sql, (entity_id,)).fetchall()
        return tuple(Reference(id=row["id"], kind=row["kind"], title=row["title"], origin=row["origin"]) for row in rows)

    def _write(self, statement: str, src_id: str, dst_id: str) -> None:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                connection.execute(statement, (src_id, dst_id))
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
