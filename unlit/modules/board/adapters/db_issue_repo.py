from collections.abc import Mapping, Sequence

from unlit.modules.board.domain.published import BlockedCard, Issue
from unlit.platform.sql.client import SqliteClient

_COLUMNS = "id, title, body, status, close_reason, created_at, updated_at"
_QUALIFIED = ", ".join(f"issues.{column}" for column in _COLUMNS.split(", "))
_WRITABLE = ("title", "body", "status", "close_reason", "updated_at")


class DbIssueRepo:
    def __init__(self, client: SqliteClient) -> None:
        self._client = client

    def open(self, project_id: str, issue: Issue, blocks: Sequence[str] = (), refs: Sequence[str] = ()) -> None:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                connection.execute("INSERT INTO entities (id, kind, project_id) VALUES (?, 'issue', ?)", (issue.id, project_id))
                connection.execute(
                    f"INSERT INTO issues ({_COLUMNS}) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (issue.id, issue.title, issue.body, issue.status, issue.close_reason, issue.created_at, issue.updated_at),
                )
                connection.executemany(
                    "INSERT INTO refs (src_id, dst_id, origin) VALUES (?, ?, 'explicit')", [(issue.id, ref_id) for ref_id in refs]
                )
                connection.executemany(
                    "INSERT INTO blocked_by (card_id, blocks_on_id) VALUES (?, ?)", [(card_id, issue.id) for card_id in blocks]
                )
                connection.commit()
            except BaseException:
                connection.rollback()
                raise

    def get(self, issue_id: str) -> Issue | None:
        with self._client.connect() as connection:
            row = connection.execute(f"SELECT {_COLUMNS} FROM issues WHERE id = ?", (issue_id,)).fetchone()
        return None if row is None else _issue(row)

    def in_project(self, project_id: str, status: str | None) -> tuple[Issue, ...]:
        sql = f"SELECT {_QUALIFIED} FROM issues JOIN entities ON entities.id = issues.id WHERE entities.project_id = ?"
        parameters = [project_id]
        if status is not None:
            sql += " AND issues.status = ?"
            parameters.append(status)
        with self._client.connect() as connection:
            rows = connection.execute(f"{sql} ORDER BY issues.created_at, issues.rowid", parameters).fetchall()
        return tuple(_issue(row) for row in rows)

    def update(self, issue_id: str, changes: Mapping[str, str | None]) -> None:
        columns = [column for column in _WRITABLE if column in changes]
        if len(columns) < len(changes):
            raise ValueError(f"not a writable issue column: {', '.join(sorted(set(changes) - set(_WRITABLE)))}")
        assignments = ", ".join(f"{column} = ?" for column in columns)
        with self._client.connect() as connection:
            try:
                connection.execute(f"UPDATE issues SET {assignments} WHERE id = ?", (*(changes[c] for c in columns), issue_id))
                connection.commit()
            except BaseException:
                connection.rollback()
                raise

    def delete(self, issue_id: str) -> None:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                if connection.execute("SELECT 1 FROM entities WHERE id = ? AND kind = 'issue'", (issue_id,)).fetchone() is not None:
                    connection.execute("DELETE FROM blocked_by WHERE blocks_on_id = ?", (issue_id,))
                    connection.execute("DELETE FROM refs WHERE dst_id = ?", (issue_id,))
                    connection.execute("DELETE FROM entities WHERE id = ? AND kind = 'issue'", (issue_id,))
                connection.commit()
            except BaseException:
                connection.rollback()
                raise

    def blocks(self, issue_id: str) -> tuple[BlockedCard, ...]:
        with self._client.connect() as connection:
            rows = connection.execute(
                "SELECT cards.id, cards.title FROM blocked_by JOIN cards ON cards.id = blocked_by.card_id "
                "WHERE blocked_by.blocks_on_id = ? ORDER BY cards.id",
                (issue_id,),
            ).fetchall()
        return tuple(BlockedCard(id=row["id"], title=row["title"]) for row in rows)


def _issue(row) -> Issue:
    return Issue(
        id=row["id"],
        title=row["title"],
        body=row["body"],
        status=row["status"],
        close_reason=row["close_reason"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )
