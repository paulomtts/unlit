"""Use case: count the registered projects before a purge."""
import pytest

from tests.fakes.fake_data_folder import FakeDataFolder
from tests.modules.projects.application.helpers import controller
from unlit.modules.projects.contract import Counted, CountProjects


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"folder": FakeDataFolder(2)}, CountProjects(), Counted(2), id="the registered roots are counted"),
    pytest.param({"folder": FakeDataFolder(0)}, CountProjects(), Counted(0), id="a store with no project counts none"),
    pytest.param({"folder": FakeDataFolder(None)}, CountProjects(), Counted(0),
                 id="no store, one behind the newest version or one unreadable counts none (brd master.py:225-237)"),
])
def test_count_projects(given, when, then):
    assert controller(**given).count_projects(when) == then
