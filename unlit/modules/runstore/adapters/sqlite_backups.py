import os
from datetime import datetime
from pathlib import Path

from unlit.infra.files import LocalFiles
from unlit.infra.sql.backup import copy_database
from unlit.modules.runstore.adapters.local_run_tree import LocalRunTree
from unlit.modules.runstore.adapters.runs_database import RunsDatabase
from unlit.modules.runstore.domain.backup_copy import BackupCopy
from unlit.modules.runstore.domain.errors import BackupRefusedError
from unlit.modules.runstore.domain.store_layout import StoreLayout


class SqliteBackups:
    """`Backups` over the layout's `runs.db`, copied page by page through `RunsDatabase.open_reader`: a live snapshot
    that holds no write lock, never opened through `open_db`, so a database of any schema is copied as it is."""

    def __init__(self, database: RunsDatabase, layout: StoreLayout, tree: LocalRunTree, files: LocalFiles) -> None:
        self._database = database
        self._layout = layout
        self._tree = tree
        self._files = files

    def take(self, out: Path | None, now: datetime) -> BackupCopy:
        source = self._layout.db_path
        if not source.exists():
            raise BackupRefusedError("no_database", source)
        target = self._files.absolute(out if out is not None else self._tree.default_backup_path(now))
        if os.path.lexists(target):
            raise BackupRefusedError("target_exists", target)
        if not target.parent.is_dir():
            raise BackupRefusedError("no_target_dir", target)
        try:
            copy_database(self._database.open_reader, target)
        except FileExistsError:
            raise BackupRefusedError("target_exists", target) from None
        return BackupCopy(target, target.stat().st_size)
