from pathlib import Path

from unlit.modules.profile.application.logic.lookup import keys_named
from unlit.modules.profile.application.logic.read_profile import read_profile
from unlit.modules.profile.application.logic.starter import starter_text
from unlit.modules.profile.application.ports.profile_file import ProfileFile
from unlit.modules.profile.domain.errors import UnknownKey
from unlit.modules.profile.domain.published import KEYS, Key, Profile


class ProfileService:
    def __init__(self, file: ProfileFile) -> None:
        self._file = file

    def check(self, path: Path) -> tuple[Profile, bool]:
        document = self._file.read(path)
        return read_profile(document or {}), document is not None

    def explain(self, key: str | None) -> tuple[Key, ...]:
        if key is None:
            return KEYS
        found = keys_named(KEYS, key)
        if not found:
            raise UnknownKey(key)
        return found

    def new(self, path: Path) -> Path:
        self._file.create(path, starter_text())
        return path
