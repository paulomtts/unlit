from pathlib import Path

import pytest

from unlit.modules.board.adapters.projects_current_project import ProjectsCurrentProject
from unlit.modules.board.domain.published import Owner
from unlit.modules.projects.contract import FindCurrentProject, FindCurrentProjectResult, Found, NothingAbove, Project

HOME = Project(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", name="home", root_path="/r/home", created_at="2026-01-02T03:04:05+00:00")


class _Answering:
    def __init__(self, result: FindCurrentProjectResult) -> None:
        self.result = result
        self.asked: list[FindCurrentProject] = []

    def find_current(self, cmd: FindCurrentProject) -> FindCurrentProjectResult:
        self.asked.append(cmd)
        return self.result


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
