from collections.abc import Mapping
from pathlib import Path

from unlit.modules.profile.domain.errors import ProfileExists, ProfileUnreadable, ProfileUnwritable


class FakeProfileFile:
    def __init__(self, files: Mapping[Path, Mapping[str, object] | str] | None = None) -> None:
        self.files = dict(files or {})
        self.created: dict[Path, str] = {}

    def read(self, path: Path) -> Mapping[str, object] | None:
        content = self.files.get(path)
        if isinstance(content, str):
            raise ProfileUnreadable(content)
        return content

    def create(self, path: Path, text: str) -> None:
        if path in self.files or path in self.created:
            raise ProfileExists(path)
        if path.parent.name == "missing":
            raise ProfileUnwritable("no such folder")
        self.created[path] = text
