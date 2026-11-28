from datetime import UTC, datetime
from uuid import UUID

from unlit.modules.projects.domain.published import Project

NOW = datetime(2026, 11, 28, 20, 10, 15, 123456, tzinfo=UTC)
AN_ID = UUID("3f2b8c1e-5d4a-4e6f-9a7b-0c1d2e3f4a5b")
OLD_ID = "9d8c7b6a-5f4e-4d3c-8b2a-1f0e9d8c7b6a"
OLD = "2026-01-02T03:04:05.000006+00:00"


def a_project(root: str = "/r/myrepo", name: str = "myrepo", id: str = OLD_ID, created_at: str = OLD) -> Project:
    return Project(id=id, name=name, root_path=root, created_at=created_at)


def a_new_project(root: str = "/r/myrepo", name: str = "myrepo", created_at: str = NOW.isoformat()) -> Project:
    return Project(id=str(AN_ID), name=name, root_path=root, created_at=created_at)
