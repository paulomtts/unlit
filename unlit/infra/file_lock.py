import fcntl
import os
from pathlib import Path


class FlockFiles:
    """Exclusive `flock` locks on files, held through descriptors a child process does not inherit."""

    def open(self, path: Path) -> int:
        """A descriptor of the file at `path`, opened read-write, created at mode 0644 (before the umask) when missing,
        not inherited by a child process. The folder is not created: a missing one raises `FileNotFoundError`; any
        other failure raises its `OSError`."""
        fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
        os.set_inheritable(fd, False)
        return fd

    def try_lock(self, fd: int) -> bool:
        """Take an exclusive `flock` on `fd` without waiting: `True` when taken, `False` when another descriptor holds
        it; any other `OSError` is raised."""
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return False
        return True

    def unlock(self, fd: int) -> None:
        """Release the `flock` on `fd` and close it; the descriptor is closed even when the unlock raises."""
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)

    def close(self, fd: int) -> None:
        """Close `fd`, which drops any `flock` it holds."""
        os.close(fd)
