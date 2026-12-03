"""Use case: make the boards folder in the data folder."""
from pathlib import Path
from unittest.mock import Mock, call

import pytest

from tests.modules.runstore.application.helpers import controller
from unlit.modules.runstore.application.ports.store_folders import StoreFolders
from unlit.modules.runstore.contract import FolderOpened, FolderRefused, OpenBoardsFolder

BOARDS = Path("/d/unlit/boards")


@pytest.mark.parametrize("given, when, then, calls", [
    pytest.param(None, OpenBoardsFolder(), FolderOpened(BOARDS), [call(BOARDS)], id="opened"),
    pytest.param(
        NotADirectoryError("a file is in the way"), OpenBoardsFolder(), FolderRefused("NotADirectoryError", "a file is in the way"),
        [call(BOARDS)], id="refused",
    ),
])
def test_open_boards_folder_result(given, when, then, calls):
    store_folders = Mock(spec=StoreFolders)
    store_folders.make.side_effect = given
    result = controller(store_folders=store_folders).open_boards_folder(when)
    assert (result, store_folders.make.call_args_list) == (then, calls)
