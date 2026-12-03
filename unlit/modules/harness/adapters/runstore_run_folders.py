from pathlib import Path
from typing import Protocol

from unlit.modules.harness.domain.errors import RunFolderUnavailableError
from unlit.modules.runstore.contract import (
    FolderOpened,
    FolderRefused,
    OpenBoardsFolder,
    OpenBoardsFolderResult,
    OpenRunFolder,
    OpenRunFolderResult,
)


class _Runstore(Protocol):
    def open_run_folder(self, cmd: OpenRunFolder) -> OpenRunFolderResult: ...

    def open_boards_folder(self, cmd: OpenBoardsFolder) -> OpenBoardsFolderResult: ...


class RunstoreRunFolders:
    def __init__(self, runstore: _Runstore) -> None:
        self._runstore = runstore

    def run_folder(self, run_id: str) -> Path:
        """The run's folder, made by `runstore`; its refusal raises `RunFolderUnavailableError(kind, message)`."""
        return _folder(self._runstore.open_run_folder(OpenRunFolder(run_id)))

    def boards_folder(self) -> Path:
        """The boards folder, made by `runstore`; its refusal raises `RunFolderUnavailableError(kind, message)`."""
        return _folder(self._runstore.open_boards_folder(OpenBoardsFolder()))


def _folder(result: FolderOpened | FolderRefused) -> Path:
    match result:
        case FolderOpened(path):
            return path
        case FolderRefused(kind, message):
            raise RunFolderUnavailableError(kind, message)
