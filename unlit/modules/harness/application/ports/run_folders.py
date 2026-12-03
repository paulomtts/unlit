from pathlib import Path
from typing import Protocol


class RunFolders(Protocol):
    def run_folder(self, run_id: str) -> Path:
        """The folder of the run `run_id`, existing, its content kept. Raises `RunFolderUnavailableError` when it cannot
        be had."""
        ...

    def boards_folder(self) -> Path:
        """The boards folder, existing, its content kept. Raises `RunFolderUnavailableError` when it cannot be had."""
        ...
