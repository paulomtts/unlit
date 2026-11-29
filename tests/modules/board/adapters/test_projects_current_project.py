from pathlib import Path

import pytest

from unlit.modules.board.adapters.projects_current_project import ProjectsCurrentProject
from unlit.modules.board.domain.published import Owner, ProjectRecord
from unlit.modules.projects.contract import (
    FindCurrentProject,
    FindCurrentProjectResult,
    Found,
    Listed,
    ListProjects,
    ListProjectsResult,
    NothingAbove,
    Project,
)

HOME = Project(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", name="home", root_path="/r/home", created_at="2026-01-02T03:04:05+00:00")
AWAY = Project(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away", root_path="/r/away/../away", created_at="2026-01-02T03:04:05+00:00")


class _Answering:
    def __init__(self, result: FindCurrentProjectResult, listed: tuple[Project, ...] = ()) -> None:
        self.result = result
        self.listed = listed
        self.asked: list[FindCurrentProject] = []

    def find_current(self, cmd: FindCurrentProject) -> FindCurrentProjectResult:
        self.asked.append(cmd)
        return self.result

    def list_projects(self, cmd: ListProjects) -> ListProjectsResult:
        return Listed(self.listed)


@pytest.mark.parametrize("result, owner", [
    pytest.param(Found(HOME), Owner(id=HOME.id, name="home"), id="a project found is its id and name"),
    pytest.param(NothingAbove("/x"), None, id="nothing above is no project"),
])
def test_the_current_project_is_what_projects_finds(result, owner):
    assert ProjectsCurrentProject(_Answering(result)).at(Path("/x")) == owner


def test_projects_is_asked_about_the_folder_given():
    projects = _Answering(Found(HOME))
    ProjectsCurrentProject(projects).at(Path("/r/home/sub"))
    assert projects.asked == [FindCurrentProject(Path("/r/home/sub"))]


@pytest.mark.parametrize("project_id, root", [
    pytest.param(HOME.id, Path("/r/home"), id="the stored root of that project"),
    pytest.param(AWAY.id, Path("/r/away/../away"), id="as stored, not made real"),
])
def test_the_root_is_the_stored_root_of_that_registered_project(project_id, root):
    assert ProjectsCurrentProject(_Answering(NothingAbove("/x"), (HOME, AWAY))).root(project_id) == root


def test_the_root_of_an_id_no_registered_project_has_raises_lookup_error():
    with pytest.raises(LookupError):
        ProjectsCurrentProject(_Answering(NothingAbove("/x"), (HOME,))).root(AWAY.id)


def test_registered_is_every_project_in_the_order_listed_with_its_four_fields_as_stored():
    assert ProjectsCurrentProject(_Answering(NothingAbove("/x"), (HOME, AWAY))).registered() == (
        ProjectRecord(id=HOME.id, name="home", root_path="/r/home", created_at="2026-01-02T03:04:05+00:00"),
        ProjectRecord(id=AWAY.id, name="away", root_path="/r/away/../away", created_at="2026-01-02T03:04:05+00:00"),
    )


def test_registered_with_an_empty_registry_is_empty():
    assert ProjectsCurrentProject(_Answering(NothingAbove("/x"))).registered() == ()
