from pathlib import Path

from unlit.modules.runstore.adapters.local_run_tree import LocalRunTree
from unlit.modules.runstore.domain.store_layout import StoreLayout


class LocalAttemptFiles:
    """An attempt's files on this machine, read-only: no method creates a file or a folder, the run's included."""

    def __init__(self, tree: LocalRunTree, layout: StoreLayout) -> None:
        self._tree = tree
        self._layout = layout

    def read_text(self, path: Path) -> str | None:
        """`path`'s text as UTF-8 with invalid bytes replaced; `None` for no regular file (missing, a folder, a dead
        link) or an `OSError` while reading."""
        if not path.is_file():
            return None
        try:
            return path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return None

    def read_bytes(self, path: Path, offset: int) -> bytes:
        """`path`'s bytes from `offset` to its current end; `b""` on any `OSError` (missing, a folder, unreadable)."""
        try:
            with path.open("rb") as handle:
                handle.seek(offset)
                return handle.read()
        except OSError:
            return b""

    def step_attempts(self, run_id: str, card: str, phase: str) -> dict[int, Path]:
        """`{N: <phase>.N folder}` for the numbers `LocalRunTree.recorded_attempts` finds, ascending."""
        return {n: self._layout.attempt_path(run_id, card, phase, n) for n in self._tree.recorded_attempts(run_id, card, phase)}
