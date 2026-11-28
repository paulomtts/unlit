from unlit.modules.projects.domain.published import Project
from unlit.platform.sql.client import SqliteClient

_COLUMNS = "id, name, root_path, created_at"


class DbProjectRepo:
    def __init__(self, client: SqliteClient) -> None:
        self._client = client

    def register(self, project: Project) -> Project:
        with self._client.connect() as connection:
            connection.execute(
                f"INSERT INTO projects ({_COLUMNS}) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(root_path) DO UPDATE SET name = excluded.name",
                (project.id, project.name, project.root_path, project.created_at),
            )
            connection.commit()
            row = connection.execute(f"SELECT {_COLUMNS} FROM projects WHERE root_path = ?", (project.root_path,)).fetchone()
        return _project(row)

    def all(self) -> list[Project]:
        with self._client.connect() as connection:
            rows = connection.execute(f"SELECT {_COLUMNS} FROM projects ORDER BY created_at").fetchall()
        return [_project(row) for row in rows]


def _project(row) -> Project:
    return Project(id=row["id"], name=row["name"], root_path=row["root_path"], created_at=row["created_at"])
