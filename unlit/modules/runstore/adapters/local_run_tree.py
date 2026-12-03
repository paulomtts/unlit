from datetime import datetime
from pathlib import Path

from unlit.infra.files import LocalFiles
from unlit.modules.runstore.domain.store_layout import StoreLayout


class LocalRunTree:
    """The run tree and the backups folder on disk, always under the layout's data folder, never under the current one.

    A method that creates a folder creates every missing parent, the data folder included, and raises the `OSError` of
    `Path.mkdir` when a plain file is in the way.
    """

    def __init__(self, layout: StoreLayout, files: LocalFiles) -> None:
        self._layout = layout
        self._files = files

    def run_dir(self, run_id: str) -> Path:
        """The folder of the run `run_id`, created when missing; what is inside is kept."""
        path = self._layout.run_path(run_id)
        path.mkdir(parents=True, exist_ok=True)
        return path

    def make(self, path: Path) -> None:
        """The folder at `path` and every missing parent exist afterwards; what is inside an existing folder is kept."""
        path.mkdir(parents=True, exist_ok=True)

    def attempt_dir(self, run_id: str, card: str, phase: str, attempt: int) -> Path:
        """The folder of one attempt, as the layout names it, created when missing."""
        path = self._layout.attempt_path(run_id, card, phase, attempt)
        path.mkdir(parents=True, exist_ok=True)
        return path

    def highest_attempt(self, run_id: str, card: str, phase: str) -> int:
        """How many of `<phase>.1`, `<phase>.2`, ... exist in a row in the card's folder; a plain file is not an attempt and
        stops the count; `0` when the first is missing. Creates nothing."""
        return len(self.recorded_attempts(run_id, card, phase))

    def recorded_attempts(self, run_id: str, card: str, phase: str) -> list[int]:
        """`[1, ..., k]` for the `<phase>.N` folders in a row in the card's folder; a plain file is not an attempt and
        stops the scan. Creates nothing."""
        numbers: list[int] = []
        while self._files.is_folder(self._layout.attempt_path(run_id, card, phase, len(numbers) + 1)):
            numbers.append(len(numbers) + 1)
        return numbers

    def list_run_ids(self) -> list[str]:
        """The sorted names of the folders in the run tree, plain files skipped; `[]` when the run tree is no folder.
        Creates nothing."""
        runs = self._layout.runs_path
        if not self._files.is_folder(runs):
            return []
        return sorted(entry.name for entry in runs.iterdir() if entry.is_dir())

    def default_backup_path(self, now: datetime) -> Path:
        """The layout's backup path for `now`, its `backups` folder created when missing; the file is not created."""
        path = self._layout.backup_path(now)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path
