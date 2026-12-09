from collections.abc import Mapping
from pathlib import Path
from typing import Protocol


class ProfileFile(Protocol):
    def read(self, path: Path) -> Mapping[str, object] | None: ...

    def create(self, path: Path, text: str) -> None: ...

    def read_prompt(self, root: Path, relative: str) -> str:
        """The text of the file `relative` names under the folder `root`, its bytes decoded as UTF-8 and nothing else
        changed. Raises `PromptUnreadable`, its message naming `relative` as written, with the first that applies:
        `names no file` when no regular file is there or it cannot be looked at or read, `resolves outside the
        repository` when its real path is not inside the real path of `root` (the file is then not read), `is <n>
        bytes; a prompt is at most 32768`, `is not valid UTF-8`, `is empty` when the text is only whitespace."""
        ...
