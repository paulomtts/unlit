from datetime import datetime
from pathlib import Path

from unlit.modules.runstore.domain.backup_copy import BackupCopy


class FakeBackups:
    """`Backups`: every `take` call's `(out, now)` is kept in `calls`; then it raises `raises` when one is set, else
    answers `copy`. A call with neither raises `AssertionError`."""

    def __init__(self, copy: BackupCopy | None = None, raises: BaseException | None = None) -> None:
        self.copy = copy
        self.raises = raises
        self.calls: list[tuple[Path | None, datetime]] = []

    def take(self, out: Path | None, now: datetime) -> BackupCopy:
        self.calls.append((out, now))
        if self.raises is not None:
            raise self.raises
        if self.copy is None:
            raise AssertionError("FakeBackups was given no copy to answer")
        return self.copy
