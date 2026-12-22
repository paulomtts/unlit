import tomllib
from collections.abc import Mapping
from pathlib import Path

from unlit.infra.files import LocalFiles
from unlit.modules.resources.domain.errors import MachineConfigError

FILE_NAME = "config.toml"
"""The name of the machine file in the config folder."""


class TomlMachineFile:
    """The machine file `folder / "config.toml"`; `path` is that path as text, `""` when `folder` is `None`."""

    def __init__(self, files: LocalFiles, folder: Path | None) -> None:
        self._files = files
        self._file = None if folder is None else folder / FILE_NAME
        self.path = "" if self._file is None else str(self._file)

    def document(self) -> Mapping[str, object] | None:
        """The file read as UTF-8 TOML; `None` when there is no folder or no file. Raises `MachineConfigError` with one
        problem whose key is `""`: `"is not TOML: <text>"` for bad syntax or bytes that are not UTF-8,
        `"cannot be read: <text>"` for any `OSError`, a folder in the file's place included."""
        if self._file is None:
            return None
        try:
            text = self._files.read_text(self._file)
            return None if text is None else tomllib.loads(text)
        except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
            raise MachineConfigError((("", f"is not TOML: {error}"),)) from error
        except OSError as error:
            raise MachineConfigError((("", f"cannot be read: {error}"),)) from error
