"""Use case: make a run's folder in the run tree."""
import pytest

from tests.modules.runstore.application.wired import UNLIT, controller
from unlit.modules.runstore.contract import FolderOpened, FolderRefused, OpenRunFolder

RUN_FOLDER = UNLIT / "runs" / "R"


def _in_the_way(path):
    if path is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("")


@pytest.mark.parametrize("given, when, then, made", [
    pytest.param(None, OpenRunFolder("R"), FolderOpened(RUN_FOLDER), True, id="opened"),
    pytest.param(
        RUN_FOLDER, OpenRunFolder("R"), FolderRefused("FileExistsError", f"[Errno 17] File exists: '{RUN_FOLDER}'"), False,
        id="refused",
    ),
])
def test_open_run_folder_result(given, when, then, made):
    runstore = controller()
    _in_the_way(given)
    assert (runstore.open_run_folder(when), RUN_FOLDER.is_dir()) == (then, made)
