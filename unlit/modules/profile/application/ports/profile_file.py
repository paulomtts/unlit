from collections.abc import Mapping
from pathlib import Path
from typing import Protocol


class ProfileFile(Protocol):
    def read(self, path: Path) -> Mapping[str, object] | None: ...

    def create(self, path: Path, text: str) -> None: ...
