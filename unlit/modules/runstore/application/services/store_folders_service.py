from pathlib import Path

from unlit.modules.runstore.application.ports.store_folders import StoreFolders
from unlit.modules.runstore.domain.store_layout import StoreLayout


class StoreFoldersService:
    def __init__(self, layout: StoreLayout, folders: StoreFolders) -> None:
        self._layout = layout
        self._folders = folders

    def run_folder(self, run_id: str) -> Path:
        """The folder of the run `run_id`, as the layout names it, made with its missing parents; what is inside is
        kept. An `OSError` from `StoreFolders.make` raises as it is."""
        path = self._layout.run_path(run_id)
        self._folders.make(path)
        return path

    def boards_folder(self) -> Path:
        """The boards folder, as the layout names it, made with its missing parents; what is inside is kept. An
        `OSError` from `StoreFolders.make` raises as it is."""
        path = self._layout.boards_path
        self._folders.make(path)
        return path
