import tomllib
from collections.abc import Mapping
from pathlib import Path

from unlit.modules.profile.domain.errors import ProfileExists, ProfileUnreadable, ProfileUnwritable
from unlit.platform.files import LocalFiles


class TomlProfileFile:
    def __init__(self, files: LocalFiles) -> None:
        self._files = files

    def read(self, path: Path) -> Mapping[str, object] | None:
        try:
            text = self._files.read_text(path)
            if text is None:
                return None
            return tomllib.loads(text)
        except (tomllib.TOMLDecodeError, UnicodeDecodeError, OSError) as error:
            raise ProfileUnreadable(str(error)) from error

    def create(self, path: Path, text: str) -> None:
        try:
            created = self._files.create_text(path, text)
        except (OSError, UnicodeEncodeError) as error:
            raise ProfileUnwritable(str(error)) from error
        if not created:
            raise ProfileExists(path)
