"""Use case: delete every project's data."""
import pytest

from tests.fakes.edges import DATA
from tests.modules.projects.application.wired import controller
from tests.modules.projects.builders import a_project
from unlit.modules.projects.contract import Counted, CountProjects, Purged, PurgeData

A = a_project("/r/a", name="a", id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
B = a_project("/r/b", name="b", id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", created_at="2026-03-04T05:06:07+00:00")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"projects": (A, B)}, PurgeData(), Purged(2),
                 id="a purge answers how many were registered (brd test_master.py:171)"),
    pytest.param({"store": True}, PurgeData(), Purged(0),
                 id="a purge of an empty store answers none (brd test_master.py:187)"),
    pytest.param({}, PurgeData(), Purged(0), id="a purge with no readable store answers none"),
])
def test_purge_data(given, when, then):
    assert controller(**given).purge(when) == then


def test_after_a_purge_nothing_is_counted():
    projects = controller(projects=(A, B))
    projects.purge(PurgeData())
    assert projects.count_projects(CountProjects()) == Counted(0)
    assert not (DATA / "unlit").exists()
