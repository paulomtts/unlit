"""Use case: find the project the working directory belongs to."""
from pathlib import Path

import pytest

from tests.modules.projects.application.helpers import controller
from tests.modules.projects.builders import a_project
from unlit.modules.projects.contract import FindCurrentProject, Found, NothingAbove

A = a_project("/r/repo", name="repo", id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
B = a_project("/r/repo/inner", name="inner", id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", created_at="2026-03-04T05:06:07+00:00")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"projects": (A,)}, FindCurrentProject(Path("/r/repo")), Found(A), id="at its root the project is found"),
    pytest.param({"projects": (A,)}, FindCurrentProject(Path("/r/repo/sub/deeper")), Found(A),
                 id="from a subfolder the project above is found"),
    pytest.param({"projects": (A, B)}, FindCurrentProject(Path("/r/repo/inner/x")), Found(B),
                 id="inside a nested project the inner one wins"),
    pytest.param({"projects": (A,)}, FindCurrentProject(Path("/r/repo2")), NothingAbove("/r/repo2"),
                 id="a sibling with a common prefix is not inside"),
    pytest.param({}, FindCurrentProject(Path("/r/repo")), NothingAbove("/r/repo"), id="with nothing registered there is nothing above"),
])
def test_find_current_project(given, when, then):
    assert controller(**given).find_current(when) == then
