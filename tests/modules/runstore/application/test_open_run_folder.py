"""Use case: make a run's folder in the run tree."""
from pathlib import Path
from unittest.mock import Mock, call

import pytest

from tests.modules.runstore.application.helpers import controller
from unlit.modules.runstore.application.ports.store_folders import StoreFolders
from unlit.modules.runstore.contract import FolderOpened, FolderRefused, OpenRunFolder

RUN_FOLDER = Path("/d/unlit/runs/R")


@pytest.mark.parametrize("given, when, then, calls", [
    pytest.param(None, OpenRunFolder("R"), FolderOpened(RUN_FOLDER), [call(RUN_FOLDER)], id="opened"),
    pytest.param(
        FileExistsError("file in the way"), OpenRunFolder("R"), FolderRefused("FileExistsError", "file in the way"),
        [call(RUN_FOLDER)], id="refused",
    ),
])
def test_open_run_folder_result(given, when, then, calls):
    store_folders = Mock(spec=StoreFolders)
    store_folders.make.side_effect = given
    result = controller(store_folders=store_folders).open_run_folder(when)
    assert (result, store_folders.make.call_args_list) == (then, calls)
