"""Use case: count the registered projects before a purge."""
import pytest

from tests.modules.projects.application.wired import controller
from tests.modules.projects.builders import a_project
from unlit.modules.projects.contract import Counted, CountProjects

A = a_project("/r/a", name="a", id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
B = a_project("/r/b", name="b", id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", created_at="2026-03-04T05:06:07+00:00")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"projects": (A, B)}, CountProjects(), Counted(2), id="the registered roots are counted"),
    pytest.param({"store": True}, CountProjects(), Counted(0), id="a store with no project counts none"),
    pytest.param({}, CountProjects(), Counted(0),
                 id="no store, one behind the newest version or one unreadable counts none (brd master.py:225-237)"),
])
def test_count_projects(given, when, then):
    assert controller(**given).count_projects(when) == then
