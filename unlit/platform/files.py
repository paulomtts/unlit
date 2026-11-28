import shutil
from pathlib import Path


class LocalFiles:
    def read_text(self, path: Path) -> str | None:
        try:
            return path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return None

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
