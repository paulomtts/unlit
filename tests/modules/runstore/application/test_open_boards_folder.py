"""Use case: make the boards folder in the data folder."""
import pytest

from tests.modules.runstore.application.wired import UNLIT, controller
from unlit.modules.runstore.contract import FolderOpened, FolderRefused, OpenBoardsFolder

BOARDS = UNLIT / "boards"


def _in_the_way(path):
    if path is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("")


@pytest.mark.parametrize("given, when, then, made", [
    pytest.param(None, OpenBoardsFolder(), FolderOpened(BOARDS), True, id="opened"),
    pytest.param(
        UNLIT, OpenBoardsFolder(), FolderRefused("NotADirectoryError", f"[Errno 20] Not a directory: '{BOARDS}'"), False,
        id="refused",
    ),
])
def test_open_boards_folder_result(given, when, then, made):
    runstore = controller()
    _in_the_way(given)
    assert (runstore.open_boards_folder(when), BOARDS.is_dir()) == (then, made)
