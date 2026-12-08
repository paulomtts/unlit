import os
import shutil
import stat
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from pathlib import Path

from unlit.infra.file_lock import FlockFiles

_LOCK = ".lock"


@dataclass(frozen=True)
class HeldFolder:
    """A folder and the descriptor that holds it: the folder counts as held while any process has `lock_fd` open."""

    path: Path
    lock_fd: int


class HeldFolders:
    """Private folders under `root`, each with a name of 8 characters, that live no longer than whoever holds them.

    Next to the folder `<name>` lies its lock file `<name>.lock`. Nothing under `root` without a lock file is touched.
    """

    def __init__(self, root: Path, flocks: FlockFiles) -> None:
        self._root = root
        self._flocks = flocks

    @contextmanager
    def hold(self) -> Iterator[HeldFolder]:
        """A new, empty folder, held for the block and removed with all it holds when the block ends, however it ends.

        Before it is made, every folder under `root` that no process holds is removed. A process given `lock_fd` holds
        the folder for as long as it lives, so it keeps the folder when this process dies first. A symlink in a folder
        is removed, never followed. A folder that cannot be removed raises nothing and stays, for a later `hold` to
        remove. An `OSError` making the folder raises as it is.
        """
        self._root.mkdir(mode=0o700, parents=True, exist_ok=True)
        self._remove_unheld()
        folder = self._make()
        try:
            yield folder
        finally:
            try:
                self._discard(folder.path)
            finally:
                self._flocks.close(folder.lock_fd)

    def _make(self) -> HeldFolder:
        fd, unnamed = tempfile.mkstemp(dir=self._root, prefix="", suffix=".new")
        path = Path(unnamed).with_suffix("")
        lock = _lock_of(path)
        try:
            self._flocks.try_lock(fd)
            os.replace(unnamed, lock)
            path.mkdir(mode=0o700)
        except BaseException:
            self._flocks.close(fd)
            for leftover in (Path(unnamed), lock):
                with suppress(OSError):
                    leftover.unlink()
            raise
        return HeldFolder(path, fd)

    def _remove_unheld(self) -> None:
        with suppress(OSError):
            for lock in list(self._root.glob(f"*{_LOCK}")):
                with suppress(OSError):
                    fd = self._flocks.open(lock)
                    try:
                        if self._flocks.try_lock(fd):
                            self._discard(lock.with_suffix(""))
                    finally:
                        self._flocks.close(fd)

    def _discard(self, path: Path) -> None:
        with suppress(OSError, RecursionError):
            _remove_tree(path)
            _lock_of(path).unlink(missing_ok=True)


def _lock_of(path: Path) -> Path:
    return path.with_name(path.name + _LOCK)


def _remove_tree(path: Path) -> None:
    if path.is_symlink():
        path.unlink()
        return
    try:
        shutil.rmtree(path)
    except FileNotFoundError:
        return
    except PermissionError:
        _open_up(path)
        shutil.rmtree(path)


def _open_up(path: Path) -> None:
    _let_owner_in(path)
    for parent, folders, _ in os.walk(path):
        for name in folders:
            _let_owner_in(Path(parent) / name)


def _let_owner_in(folder: Path) -> None:
    with suppress(OSError):
        if not folder.is_symlink():
            folder.chmod(stat.S_IMODE(folder.lstat().st_mode) | stat.S_IRWXU)
