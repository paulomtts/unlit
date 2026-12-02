"""Unit: `RunstoreRunFolders` asks `runstore` for a folder and turns its refusal into `RunFolderUnavailableError`."""
from collections.abc import Callable
from pathlib import Path

import pytest

from unlit.modules.harness.adapters.runstore_run_folders import RunstoreRunFolders
from unlit.modules.harness.domain.errors import RunFolderUnavailableError
from unlit.modules.runstore.contract import (
    FolderOpened,
    FolderRefused,
    OpenBoardsFolder,
    OpenBoardsFolderResult,
    OpenRunFolder,
    OpenRunFolderResult,
)


class _Answering:
    def __init__(self, result: FolderOpened | FolderRefused) -> None:
        self.result = result
        self.asked: list[OpenRunFolder | OpenBoardsFolder] = []

    def open_run_folder(self, cmd: OpenRunFolder) -> OpenRunFolderResult:
        self.asked.append(cmd)
        return self.result

    def open_boards_folder(self, cmd: OpenBoardsFolder) -> OpenBoardsFolderResult:
        self.asked.append(cmd)
        return self.result


def test_an_opened_folder_is_the_path():
    runs, boards = _Answering(FolderOpened(Path("/d/runs/R"))), _Answering(FolderOpened(Path("/d/boards")))
    found = (RunstoreRunFolders(runs).run_folder("R"), RunstoreRunFolders(boards).boards_folder())
    assert (found, runs.asked, boards.asked) == ((Path("/d/runs/R"), Path("/d/boards")), [OpenRunFolder("R")], [OpenBoardsFolder()])


@pytest.mark.parametrize("ask", [
    pytest.param(lambda folders: folders.run_folder("R"), id="a refused run folder"),
    pytest.param(lambda folders: folders.boards_folder(), id="a refused boards folder"),
])
def test_a_refused_folder_raises_run_folder_unavailable(ask: Callable[[RunstoreRunFolders], Path]):
    folders = RunstoreRunFolders(_Answering(FolderRefused("FileExistsError", "x")))
    with pytest.raises(RunFolderUnavailableError) as raised:
        ask(folders)
    assert (raised.value.kind, raised.value.message, str(raised.value)) == ("FileExistsError", "x", "FileExistsError: x")
