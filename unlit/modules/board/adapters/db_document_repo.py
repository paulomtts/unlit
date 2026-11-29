from unlit.modules.board.domain.published import Document
from unlit.platform.sql.client import SqliteClient

_COLUMNS = "id, title, source_path, stem, content_hash, created_at, updated_at"
_UNLINK = (
    "DELETE FROM blocked_by WHERE blocks_on_id = ?",
    "DELETE FROM refs WHERE dst_id = ?",
    "DELETE FROM entities WHERE id = ? AND kind = 'document'",
)


class DbDocumentRepo:
    def __init__(self, client: SqliteClient) -> None:
        self._client = client

    def add(self, project_id: str, document: Document) -> None:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                connection.execute("INSERT INTO entities (id, kind, project_id) VALUES (?, 'document', ?)", (document.id, project_id))
                connection.execute(
                    f"INSERT INTO documents (project_id, {_COLUMNS}) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (project_id, document.id, document.title, document.source_path, document.stem, document.content_hash,
                     document.created_at, document.updated_at),
                )
                connection.commit()
            except BaseException:
                connection.rollback()
                raise

    def in_project(self, project_id: str) -> tuple[Document, ...]:
        return self._documents("project_id = ? ORDER BY created_at, source_path", project_id)

    def at_path(self, project_id: str, source_path: str) -> Document | None:
        return next(iter(self._documents("project_id = ? AND source_path = ?", project_id, source_path)), None)

    def named(self, project_id: str, stem: str) -> Document | None:
        return next(iter(self._documents("project_id = ? AND stem = ?", project_id, stem)), None)

    def revise(self, document_id: str, content_hash: str, updated_at: str) -> None:
        with self._client.connect() as connection:
            try:
                connection.execute("UPDATE documents SET content_hash = ?, updated_at = ? WHERE id = ?",
                                   (content_hash, updated_at, document_id))
                connection.commit()
            except BaseException:
                connection.rollback()
                raise

    def amend(self, document: Document) -> None:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                connection.execute("UPDATE documents SET title = ?, source_path = ?, stem = ?, updated_at = ? WHERE id = ?",
                                   (document.title, document.source_path, document.stem, document.updated_at, document.id))
                connection.commit()
            except BaseException:
                connection.rollback()
                raise

    def get(self, document_id: str) -> Document | None:
        return next(iter(self._documents("id = ?", document_id)), None)

    def delete(self, document_id: str) -> None:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                if connection.execute("SELECT 1 FROM documents WHERE id = ?", (document_id,)).fetchone() is not None:
                    for statement in _UNLINK:
                        connection.execute(statement, (document_id,))
                connection.commit()
            except BaseException:
                connection.rollback()
                raise

    def _documents(self, where: str, *parameters: str) -> tuple[Document, ...]:
        with self._client.connect() as connection:
            rows = connection.execute(f"SELECT {_COLUMNS} FROM documents WHERE {where}", parameters).fetchall()
        return tuple(_document(row) for row in rows)


def _document(row) -> Document:
    return Document(
        id=row["id"],
        title=row["title"],
        source_path=row["source_path"],
        stem=row["stem"],
        content_hash=row["content_hash"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )
