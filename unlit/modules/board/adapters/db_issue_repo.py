from collections.abc import Sequence

from unlit.modules.board.domain.published import BlockedCard, Issue
from unlit.platform.sql.client import SqliteClient

_COLUMNS = "id, title, body, status, close_reason, created_at, updated_at"
_QUALIFIED = ", ".join(f"issues.{column}" for column in _COLUMNS.split(", "))


class DbIssueRepo:
    def __init__(self, client: SqliteClient) -> None:
        self._client = client

    def open(self, project_id: str, issue: Issue, blocks: Sequence[str] = ()) -> None:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                connection.execute("INSERT INTO entities (id, kind, project_id) VALUES (?, 'issue', ?)", (issue.id, project_id))
                connection.execute(
                    f"INSERT INTO issues ({_COLUMNS}) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (issue.id, issue.title, issue.body, issue.status, issue.close_reason, issue.created_at, issue.updated_at),
                )
                connection.executemany(
                    "INSERT INTO blocked_by (card_id, blocks_on_id) VALUES (?, ?)", [(card_id, issue.id) for card_id in blocks]
                )
                connection.commit()
            except BaseException:
                connection.rollback()
                raise

    def in_project(self, project_id: str, status: str | None) -> tuple[Issue, ...]:
        sql = f"SELECT {_QUALIFIED} FROM issues JOIN entities ON entities.id = issues.id WHERE entities.project_id = ?"
        parameters = [project_id]
        if status is not None:
            sql += " AND issues.status = ?"
            parameters.append(status)
        with self._client.connect() as connection:
            rows = connection.execute(f"{sql} ORDER BY issues.created_at, issues.rowid", parameters).fetchall()
        return tuple(_issue(row) for row in rows)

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
