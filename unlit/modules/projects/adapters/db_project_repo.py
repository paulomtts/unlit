import sqlite3
from collections.abc import Sequence

from unlit.infra.sql.client import SqliteClient
from unlit.modules.projects.domain.errors import ProjectNotFound, ProjectRootTaken
from unlit.modules.projects.domain.published import Project

_COLUMNS = "id, name, root_path, created_at"


class DbProjectRepo:
    def __init__(self, client: SqliteClient) -> None:
        self._client = client

    def register(self, project: Project) -> Project:
        with self._client.connect() as connection:
            try:
                connection.execute(
                    f"INSERT INTO projects ({_COLUMNS}) VALUES (?, ?, ?, ?) "
                    "ON CONFLICT(root_path) DO UPDATE SET name = excluded.name",
                    (project.id, project.name, project.root_path, project.created_at),
                )
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
            row = connection.execute(f"SELECT {_COLUMNS} FROM projects WHERE root_path = ?", (project.root_path,)).fetchone()
        return _project(row)

    def all(self) -> list[Project]:
        with self._client.connect() as connection:
            rows = connection.execute(f"SELECT {_COLUMNS} FROM projects ORDER BY created_at").fetchall()
        return [_project(row) for row in rows]

    def relink(self, ref: str, old_root: str | None, root_path: str, name: str | None) -> Project:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                target = _moved(connection, ref, old_root, root_path, name)
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
            row = connection.execute(f"SELECT {_COLUMNS} FROM projects WHERE id = ?", (target,)).fetchone()
        return _project(row)

    def by_id(self, project_id: str) -> Project | None:
        with self._client.connect() as connection:
            row = connection.execute(f"SELECT {_COLUMNS} FROM projects WHERE id = ?", (project_id,)).fetchone()
        return None if row is None else _project(row)

    def deepest(self, root_paths: Sequence[str]) -> Project | None:
        if not root_paths:
            return None
        marks = ", ".join("?" for _ in root_paths)
        with self._client.connect() as connection:
            row = connection.execute(
                f"SELECT {_COLUMNS} FROM projects WHERE root_path IN ({marks}) ORDER BY length(root_path) DESC LIMIT 1",
                tuple(root_paths),
            ).fetchone()
        return None if row is None else _project(row)

    def forget(self, project_id: str) -> tuple[str, ...]:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                rows = connection.execute(
                    "SELECT id FROM entities WHERE project_id = ? AND kind = 'document'", (project_id,)
                ).fetchall()
                connection.execute("DELETE FROM projects WHERE id = ?", (project_id,))
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
        return tuple(row["id"] for row in rows)


def _moved(connection: sqlite3.Connection, ref: str, old_root: str | None, root_path: str, name: str | None) -> str:
    row = connection.execute("SELECT id FROM projects WHERE id = ?", (ref,)).fetchone()
    if row is None and old_root is not None:
        row = connection.execute("SELECT id FROM projects WHERE root_path = ?", (old_root,)).fetchone()
    if row is None:
        raise ProjectNotFound(ref)
    try:
        connection.execute("UPDATE projects SET root_path = ?, name = COALESCE(?, name) WHERE id = ?", (root_path, name, row["id"]))
    except sqlite3.IntegrityError:
        other = connection.execute(f"SELECT {_COLUMNS} FROM projects WHERE root_path = ?", (root_path,)).fetchone()
        if other is None:
            raise
        raise ProjectRootTaken(root_path, _project(other)) from None
    return row["id"]


def _project(row) -> Project:
    return Project(id=row["id"], name=row["name"], root_path=row["root_path"], created_at=row["created_at"])
