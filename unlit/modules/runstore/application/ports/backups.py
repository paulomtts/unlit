from datetime import datetime
from pathlib import Path
from typing import Protocol

from unlit.modules.runstore.domain.backup_copy import BackupCopy


class Backups(Protocol):
    def take(self, out: Path | None, now: datetime) -> BackupCopy:
        """Copy the run database to the new file `out`, or with `out` `None` to the default backup file stamped from
        `now`; the copy as written, its path made absolute against the current folder with no symlink followed.

        Refused as `BackupRefusedError`, in this order: `no_database` when there is no run database, before any folder
        is created; `target_exists` when anything is at the target, a dangling symlink or the run database itself
        included, or when something appears there while the copy runs; `no_target_dir` when the target's folder is
        missing or is no folder, and nothing is created. Only the default target's `backups` folder is created, after the
        first check. An existing file is never written, and nothing but the new file is left behind. Any other failure
        raises as it is.
        """
        ...
