"""Use case: delete every project's data."""
import pytest

from tests.fakes.fake_data_folder import FakeDataFolder
from tests.modules.projects.application.helpers import controller
from unlit.modules.projects.contract import Counted, CountProjects, Purged, PurgeData


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"folder": FakeDataFolder(2)}, PurgeData(), Purged(2),
                 id="a purge answers how many were registered (brd test_master.py:171)"),
    pytest.param({"folder": FakeDataFolder(0)}, PurgeData(), Purged(0),
                 id="a purge of an empty store answers none (brd test_master.py:187)"),
    pytest.param({"folder": FakeDataFolder(None)}, PurgeData(), Purged(0), id="a purge with no readable store answers none"),
])
def test_purge_data(given, when, then):
    assert controller(**given).purge(when) == then


def test_after_a_purge_nothing_is_counted():
    projects = controller(folder=FakeDataFolder(2))
    projects.purge(PurgeData())
    assert projects.count_projects(CountProjects()) == Counted(0)
