from collections.abc import Mapping
from typing import Protocol


class MachineFile(Protocol):
    """The machine file; `path` is its path as text, `""` when there is no config folder."""

    path: str

    def document(self) -> Mapping[str, object] | None:
        """The file read as a TOML document; `None` when there is no config folder or no file. Raises
        `MachineConfigError` with one problem whose key is `""` when the file is not TOML or cannot be read."""
        ...
