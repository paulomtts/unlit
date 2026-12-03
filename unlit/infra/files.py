import json
import os
import shutil
import tempfile
from pathlib import Path


class LocalFiles:
    def read_text(self, path: Path) -> str | None:
        try:
            return path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return None

    def read_json(self, path: Path) -> object:
        """The JSON value in the file at `path`, read as UTF-8; an `OSError`, a `UnicodeDecodeError` or a
        `json.JSONDecodeError` raises as it is."""
        return json.loads(path.read_text(encoding="utf-8"))

    def create_text(self, path: Path, text: str) -> bool:
        try:
            handle = path.open("x", encoding="utf-8")
        except FileExistsError:
            return False
        try:
            with handle:
                handle.write(text)
        except BaseException:
            path.unlink(missing_ok=True)
            raise
        return True

    def delete(self, path: Path) -> None:
        """Remove the file at `path`; a file already missing is not an error."""
        path.unlink(missing_ok=True)

    def delete_tree(self, path: Path) -> None:
        """Remove the folder at `path` and everything in it; a folder already missing is not an error."""
        try:
            shutil.rmtree(path)
        except FileNotFoundError:
            pass

    def temporary_folder(self, prefix: str, parent: Path | None = None) -> Path:
        """A new, empty folder whose name starts with `prefix`, made under `parent`, else under the system's temporary
        folder; no two calls return the same folder. An `OSError` making it raises as it is."""
        return Path(tempfile.mkdtemp(prefix=prefix, dir=parent))

    def read_bytes(self, path: Path) -> bytes | None:
        """The bytes of the regular file at `path`, symlinks followed; `None` when there is none or it is no regular
        file."""
        if not path.is_file():
            return None
        try:
            return path.read_bytes()
        except FileNotFoundError:
            return None

    def read_end(self, path: Path, size: int) -> bytes | None:
        """The last `size` bytes of the file at `path`, the whole file when it is shorter; `None` on any `OSError` while
        opening, seeking or reading it (missing, a folder, unreadable). Opens it read-only."""
        try:
            with path.open("rb") as handle:
                handle.seek(0, os.SEEK_END)
                handle.seek(max(0, handle.tell() - size))
                return handle.read()
        except OSError:
            return None

    def folder_entries(self, path: Path) -> list[Path]:
        """The entries of the folder at `path`, in no promised order; an `OSError` raises as it is."""
        return list(path.iterdir())

    def append_bytes(self, path: Path, data: bytes) -> None:
        """Append `data` to the file at `path`, created when missing; an `OSError` raises as it is."""
        with path.open("ab") as handle:
            handle.write(data)

    def is_folder(self, path: Path) -> bool:
        """Whether a folder exists at `path`, symlinks followed."""
        return path.is_dir()

    def is_file(self, path: Path) -> bool:
        """Whether a regular file exists at `path`, symlinks followed; `False` for a missing path or a folder."""
        return path.is_file()

    def write_text(self, path: Path, text: str) -> None:
        """Replace what the file at `path` holds with `text`, written as UTF-8 with unencodable characters replaced; its
        folder is not created, so a missing one raises `FileNotFoundError`."""
        path.write_text(text, encoding="utf-8", errors="replace")

    def append_text(self, path: Path, text: str) -> None:
        """Append `text` to the file at `path`, created when missing, as UTF-8 with unencodable characters replaced, and
        close it before returning; its folder is not created, so a missing one raises `FileNotFoundError`."""
        with path.open("a", encoding="utf-8", errors="replace") as handle:
            handle.write(text)

    def write_atomic(self, path: Path, data: bytes) -> None:
        """Replace the file at `path` with `data` in one step, its folder created when missing: the bytes go to a new
        `.tmp` file in that folder, which then replaces `path`; on any failure the `.tmp` file is removed and the error
        raised."""
        path.parent.mkdir(parents=True, exist_ok=True)
        handle, temporary = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
        try:
            with os.fdopen(handle, "wb") as stream:
                stream.write(data)
            os.replace(temporary, path)
        except BaseException:
            Path(temporary).unlink(missing_ok=True)
            raise

    def write_bytes(self, path: Path, data: bytes) -> None:
        """Write `data` to the file at `path` in place, its missing folders created: an existing file keeps its mode, a
        symlink there is followed and its target written; any failure raises."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def real_path(self, path: Path) -> Path:
        """`path` made absolute, its symlinks followed and its `..` collapsed; a tail that does not exist is kept."""
        return path.resolve()

    def expand_user(self, path: Path) -> Path:
        """`path` with a leading `~` or `~user` replaced by that user's home folder; any other path as it is."""
        return path.expanduser()

    def absolute(self, path: Path) -> Path:
        """`path` made absolute against the current folder, its symlinks not followed and its `..` kept; an absolute
        path is returned as it is. Nothing is read or created."""
        return path.absolute()
