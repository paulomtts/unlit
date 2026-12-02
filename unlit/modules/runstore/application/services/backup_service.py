from pathlib import Path

from unlit.kernel.time import Clock
from unlit.modules.runstore.application.ports.backups import Backups


class BackupService:
    def __init__(self, backups: Backups, clock: Clock) -> None:
        self._backups = backups
        self._clock = clock

    def backup(self, out: Path | None) -> dict[str, object]:
        """The `backup` payload, `{"path": ..., "size_bytes": ...}`: the copy's absolute path as text and its size.

        The clock is read once, whether or not `out` is given, and `out` is handed to `Backups.take` as typed. Its
        `BackupRefusedError`, and any other error, raises as it is.
        """
        copy = self._backups.take(out, self._clock.now())
        return {"path": str(copy.path), "size_bytes": copy.size_bytes}
