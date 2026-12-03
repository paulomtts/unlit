from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from unlit.infra.files import LocalFiles
from unlit.modules.workflow.application.ports.scratch import Scratch

FOLDER_PREFIX = "unlit-docs-commit-"
"""How the name of every folder a holding makes starts."""


class TempScratch(Scratch):
    """`Scratch` on the local file system: each holding is a new folder named `unlit-docs-commit-...` under `parent`, else
    under the system's temporary folder, holding one file named `commit`."""

    def __init__(self, parent: Path | None = None, files: LocalFiles | None = None) -> None:
        self._parent = parent
        self._files = files if files is not None else LocalFiles()

    @contextmanager
    def holding(self, content: bytes) -> Iterator[Path]:
        """The path of `<new folder>/commit` holding exactly `content`; the folder is removed on leaving, an exception
        of the block included, and that exception propagates."""
        folder = self._files.temporary_folder(FOLDER_PREFIX, self._parent)
        try:
            path = folder / "commit"
            self._files.write_bytes(path, content)
            yield path
        finally:
            self._files.delete_tree(folder)
