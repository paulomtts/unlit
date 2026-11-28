"""Use case: forget a registered project."""
from pathlib import Path
from unittest.mock import Mock

import pytest

from tests.modules.projects.application.helpers import controller
from tests.modules.projects.builders import a_project
from unlit.modules.projects.application.ports.document_backups import DocumentBackups
from unlit.modules.projects.contract import (
    ForgetProject,
    Forgotten,
    Listed,
    ListProjects,
    NotFound,
    NothingAbove,
    NotRegisteredAt,
)

A_ID = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
B_ID = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
C_ID = "cccccccc-cccc-4ccc-8ccc-cccccccccccc"
T_ID = "dddddddd-dddd-4ddd-8ddd-dddddddddddd"
UNKNOWN = "0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d"
A = a_project("/r/repo", name="repo", id=A_ID)
B = a_project("/r/repo/inner", name="inner", id=B_ID, created_at="2026-03-04T05:06:07+00:00")
C = a_project("/r/other", name="other", id=C_ID, created_at="2026-05-06T07:08:09+00:00")
TOP = a_project("/", name="", id=T_ID)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"projects": (A,)}, ForgetProject(Path("/r/repo"), None, None), Forgotten(A),
                 id="the current project at its root (brd test_cli.py:210)"),
    pytest.param({"projects": (A,)}, ForgetProject(Path("/r/repo/sub/deeper"), None, None), Forgotten(A),
                 id="the current project from a subfolder (brd test_master.py:849)"),
    pytest.param({"projects": (A, B)}, ForgetProject(Path("/r/repo/inner/x"), None, None), Forgotten(B),
                 id="inside a nested project only it is forgotten (brd test_master.py:861)"),
    pytest.param({"projects": (B, A)}, ForgetProject(Path("/r/repo/inner"), None, None), Forgotten(B),
                 id="the deepest wins whichever was registered first"),
    pytest.param({"projects": (A,)}, ForgetProject(Path("/r/repo2"), None, None), NothingAbove("/r/repo2"),
                 id="a sibling with a common prefix is not inside (brd test_master.py:388)"),
    pytest.param({"projects": (TOP,)}, ForgetProject(Path("/r/x"), None, None), Forgotten(TOP),
                 id="a project at the filesystem root is reached (brd test_master.py:465)"),
    pytest.param({"projects": (A,)}, ForgetProject(Path("/elsewhere"), None, None), NothingAbove("/elsewhere"),
                 id="nothing registered above (brd test_master.py:873)"),
    pytest.param({"projects": (A, C)}, ForgetProject(Path("/elsewhere"), Path("/r/repo"), None), Forgotten(A),
                 id="by exact path, from elsewhere (brd test_cli.py:225)"),
    pytest.param({"projects": (A,)}, ForgetProject(Path("/r"), Path("/r/repo/sub"), None), NotRegisteredAt("/r/repo/sub"),
                 id="a path names a root, not a folder inside it"),
    pytest.param({"projects": (A,)}, ForgetProject(Path("/r/repo"), Path("."), None), NotRegisteredAt("."),
                 id="a path is not resolved: a dot is not the working directory"),
    pytest.param({"projects": (A,)}, ForgetProject(Path("/r"), Path("/r/repo/"), None), Forgotten(A),
                 id="a trailing slash is folded by Path"),
    pytest.param({"projects": (A,)}, ForgetProject(Path("/r"), Path("/r/none"), None), NotRegisteredAt("/r/none"),
                 id="an unregistered path (brd test_master.py:149)"),
    pytest.param({"projects": (A, C)}, ForgetProject(Path("/elsewhere"), None, A_ID), Forgotten(A),
                 id="by id, from anywhere (brd test_master.py:705,737)"),
    pytest.param({"projects": (A,)}, ForgetProject(Path("/r/repo"), None, UNKNOWN), NotFound(UNKNOWN),
                 id="an unknown id (brd test_master.py:752)"),
    pytest.param({"projects": (A,)}, ForgetProject(Path("/r"), None, "/r/repo"), NotFound("/r/repo"),
                 id="a root path is not an id (brd test_master.py:764)"),
    pytest.param({"projects": (A,)}, ForgetProject(Path("/r/repo"), None, ""), NotFound(""),
                 id="an empty id is not found even at a registered root"),
    pytest.param({"projects": (A, C)}, ForgetProject(Path("/r"), Path("/r/other"), A_ID), Forgotten(A),
                 id="an id wins over a path when both reach the controller"),
])
def test_forget_project(given, when, then):
    assert controller(**given).forget(when) == then


def test_a_forgotten_project_is_no_longer_listed():
    projects = controller(projects=(A, C))
    projects.forget(ForgetProject(Path("/r/repo"), None, None))
    assert projects.list_projects(ListProjects()) == Listed((C,))


def test_a_forgotten_nested_project_hands_its_folder_back_to_the_outer_one():
    projects = controller(projects=(A, B))
    inside = ForgetProject(Path("/r/repo/inner/x"), None, None)
    assert (projects.forget(inside), projects.forget(inside)) == (Forgotten(B), Forgotten(A))


@pytest.mark.parametrize("when", [
    pytest.param(ForgetProject(Path("/r"), None, UNKNOWN), id="an unknown id"),
    pytest.param(ForgetProject(Path("/r"), Path("/r/none"), None), id="an unregistered path"),
    pytest.param(ForgetProject(Path("/elsewhere"), None, None), id="nothing above"),
])
def test_a_refusal_forgets_nothing_and_discards_no_backup(when):
    backups = Mock(spec=DocumentBackups)
    projects = controller(projects=(A, C), documents={A_ID: ("d1", "d2")}, backups=backups)
    projects.forget(when)
    assert projects.list_projects(ListProjects()) == Listed((A, C))
    backups.discard.assert_not_called()


def test_forgetting_discards_the_backups_of_the_projects_documents_once():
    backups = Mock(spec=DocumentBackups)
    controller(projects=(A, C), documents={A_ID: ("d1", "d2"), C_ID: ("d3",)}, backups=backups).forget(
        ForgetProject(Path("/r/repo"), None, None))
    backups.discard.assert_called_once_with(("d1", "d2"))
