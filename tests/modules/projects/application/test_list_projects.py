"""Use case: list the registered projects."""
import pytest

from tests.modules.projects.application.helpers import controller
from tests.modules.projects.builders import a_project
from unlit.modules.projects.contract import Listed, ListProjects

EARLIER = a_project("/r/a", "a")
LATER = a_project("/r/b", "b", id="5b6c7d8e-9f0a-4b1c-8d2e-3f4a5b6c7d8e", created_at="2026-03-04T05:06:07+00:00")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, ListProjects(), Listed(()), id="nothing registered lists nothing"),
    pytest.param({"projects": (LATER, EARLIER)}, ListProjects(), Listed((EARLIER, LATER)),
                 id="projects are listed oldest first (brd test_master.py:120)"),
])
def test_list_projects(given, when, then):
    assert controller(**given).list_projects(when) == then
