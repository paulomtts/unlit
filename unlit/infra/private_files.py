import contextlib
import os
import tempfile
from pathlib import Path


def open_private(path: Path, mode: int, *, exclusive: bool) -> None:
    """Make sure the file at `path` exists at exactly `mode`, whatever the umask.

    A missing file is created empty; an existing one keeps its content and gets `mode`, unless `exclusive`, when it is
    refused with `FileExistsError` (its `filename` is `path`) and left exactly as it was. The folder is not created.
    Any `OSError` raises as it is.
    """
    flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND | (os.O_EXCL if exclusive else 0)
    handle = os.open(path, flags, mode)
    try:
        os.fchmod(handle, mode)
    finally:
        os.close(handle)


def replace_private(path: Path, text: str, mode: int, prefix: str) -> None:
    """Replace the file at `path` with `text`, UTF-8, at exactly `mode`, in one step.

    The text goes to a temp file `<prefix>*.tmp` in `path`'s folder, which is flushed, synced, set to `mode` and then
    moved over `path`: a reader sees no file or a whole one. On any failure the temp file is removed and the error
    raised; an earlier file at `path` is then kept. The folder is not created.
    """
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=prefix, suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temporary, mode)
        os.replace(temporary, path)
    except BaseException:
        with contextlib.suppress(FileNotFoundError):
            os.unlink(temporary)
        raise
