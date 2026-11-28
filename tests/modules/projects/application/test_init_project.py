"""Use case: register a folder as a project."""
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.modules.projects.application.helpers import controller
from tests.modules.projects.builders import a_new_project, a_project
from unlit.modules.projects.contract import InitProject, Registered

ROOT = Path("/r/myrepo")
ON_THE_SECOND = datetime(2026, 11, 28, 20, 10, 15, tzinfo=UTC)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, InitProject(ROOT, None), Registered(a_new_project("/r/myrepo", "myrepo")),
                 id="a new root is registered under its folder name with a new id and the clock's time"),
    pytest.param({}, InitProject(ROOT, "custom-name"), Registered(a_new_project("/r/myrepo", "custom-name")),
                 id="a name overrides the folder name (brd test_cli.py:93)"),
    pytest.param({}, InitProject(ROOT, ""), Registered(a_new_project("/r/myrepo", "myrepo")),
                 id="an empty name falls back to the folder name"),
    pytest.param({"projects": (a_project("/r/myrepo", "first-name"),)}, InitProject(ROOT, "second-name"),
                 Registered(a_project("/r/myrepo", "second-name")),
                 id="a registered root keeps its id and created_at and takes the new name (brd test_master.py:107,246)"),
    pytest.param({"projects": (a_project("/r/myrepo", "custom"),)}, InitProject(ROOT, None),
                 Registered(a_project("/r/myrepo", "myrepo")),
                 id="a registered root rerun without a name takes its folder name back"),
    pytest.param({"projects": (a_project("/r", "r"),)}, InitProject(Path("/r/sub"), None),
                 Registered(a_new_project("/r/sub", "sub")),
                 id="a root inside a registered root is a project of its own (brd test_master.py:501)"),
    pytest.param({"projects": (a_project("/r/repo1", "repo1"),)}, InitProject(Path("/r/repo2"), None),
                 Registered(a_new_project("/r/repo2", "repo2")),
                 id="a second root gets its own id (brd test_master.py:263)"),
    pytest.param({}, InitProject(Path("/"), None), Registered(a_new_project("/", "")),
                 id="the filesystem root is registered with an empty name"),
    pytest.param({"now": ON_THE_SECOND}, InitProject(ROOT, None),
                 Registered(a_new_project("/r/myrepo", "myrepo", "2026-11-28T20:10:15+00:00")),
                 id="a time on the whole second is written without a fraction"),
])
def test_init_project(given, when, then):
    assert controller(**given).init(when) == then
