"""Use case: point a registered project at the working directory."""
from dataclasses import replace
from pathlib import Path

import pytest

from tests.modules.projects.application.helpers import controller
from tests.modules.projects.builders import a_project
from unlit.modules.projects.contract import Listed, ListProjects, NotFound, Relinked, RelinkProject, RootTaken

NEW = Path("/r/new")
P = a_project("/r/old", name="old")
MOVED = replace(P, root_path="/r/new")
UNKNOWN = "0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d"
A_ID = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
B_ID = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
Q_ID = "cccccccc-cccc-4ccc-8ccc-cccccccccccc"
OUTER_ID = "dddddddd-dddd-4ddd-8ddd-dddddddddddd"


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"projects": (P,)}, RelinkProject(NEW, "/r/old", None), Relinked(MOVED),
                 id="by old root (brd test_master.py:548)"),
    pytest.param({"projects": (P,)}, RelinkProject(NEW, P.id, None), Relinked(MOVED), id="by id (brd test_master.py:563)"),
    pytest.param({"projects": (P,)}, RelinkProject(NEW, "/r/old/", None), Relinked(MOVED),
                 id="old root with a trailing slash (brd test_master.py:575)"),
    pytest.param({"projects": (P,)}, RelinkProject(NEW, "/r/old/../old", None), Relinked(MOVED),
                 id="old root with a parent segment"),
    pytest.param({"projects": (P,)}, RelinkProject(NEW, "/r/old/./", None), Relinked(MOVED), id="old root with a dot segment"),
    pytest.param({"projects": (P,)}, RelinkProject(NEW, "../old", None), Relinked(MOVED),
                 id="relative old root (brd test_master.py:583)"),
    pytest.param({"projects": (P,)}, RelinkProject(NEW, "/r/old", None), Relinked(replace(MOVED, name="old")),
                 id="the name stays unless one is given (brd test_master.py:591)"),
    pytest.param({"projects": (P,)}, RelinkProject(NEW, P.id, "renamed"), Relinked(replace(MOVED, name="renamed")),
                 id="a name renames"),
    pytest.param({"projects": (P,)}, RelinkProject(NEW, P.id, ""), Relinked(MOVED), id="an empty name keeps the name"),
    pytest.param({"projects": (P,)}, RelinkProject(Path("/r/old"), P.id, None), Relinked(P),
                 id="already at the working directory changes nothing (brd test_master.py:602)"),
    pytest.param({"projects": (P,)}, RelinkProject(NEW, UNKNOWN, None), NotFound(UNKNOWN),
                 id="an unknown id is not found (brd test_master.py:611)"),
    pytest.param({"projects": (P,)}, RelinkProject(NEW, "/never/registered", None), NotFound("/never/registered"),
                 id="an unknown path is not found"),
    pytest.param({"projects": (P,)}, RelinkProject(Path("/r/old"), "", None), NotFound(""),
                 id="an empty reference is not found even at a registered root (brd test_master.py:622)"),
    pytest.param({"projects": (a_project("/r/a", id=A_ID), a_project("/r/b", name="b", id=B_ID))}, RelinkProject(Path("/r/b"), A_ID, None),
                 RootTaken("/r/b", a_project("/r/b", name="b", id=B_ID)),
                 id="a root held by another project is refused (brd test_master.py:632)"),
    pytest.param({"projects": (P, a_project(f"/r/new/{P.id}", name="q", id=Q_ID))}, RelinkProject(NEW, P.id, None), Relinked(MOVED),
                 id="an id wins over an old root (brd master.py:126-128)"),
    pytest.param({"projects": (P, a_project("/r/outer", id=OUTER_ID))}, RelinkProject(Path("/r/outer/inner"), "/r/old", None),
                 Relinked(replace(P, root_path="/r/outer/inner")),
                 id="a root inside another project nests it (brd test_master.py:673)"),
])
def test_relink_project(given, when, then):
    assert controller(**given).relink(when) == then


def test_a_reference_not_found_changes_no_project():
    projects = controller(projects=(P,))
    projects.relink(RelinkProject(NEW, UNKNOWN, "renamed"))
    assert projects.list_projects(ListProjects()) == Listed((P,))


def test_a_root_held_by_another_project_changes_no_project():
    a, b = a_project("/r/a", name="a", id=A_ID), a_project("/r/b", name="b", id=B_ID, created_at="2026-03-04T05:06:07+00:00")
    projects = controller(projects=(a, b))
    projects.relink(RelinkProject(Path("/r/b"), A_ID, "renamed"))
    assert projects.list_projects(ListProjects()) == Listed((a, b))
