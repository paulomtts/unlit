import tomllib
from collections.abc import Mapping
from pathlib import Path

from unlit.infra.files import LocalFiles
from unlit.modules.profile.domain.errors import (
    ProfileExists,
    ProfileUnreadable,
    ProfileUnwritable,
    PromptUnreadable,
)
from unlit.modules.profile.domain.settings import PROMPT_BYTES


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

    def read_prompt(self, root: Path, relative: str) -> str:
        path = root / relative
        try:
            if not self._files.is_file(path):
                raise PromptUnreadable(f"names no file: {relative}")
            if not self._files.real_path(path).is_relative_to(self._files.real_path(root)):
                raise PromptUnreadable(f"resolves outside the repository: {relative}")
            data = self._files.read_bytes(path)
        except OSError as error:
            raise PromptUnreadable(f"names no file: {relative}") from error
        if data is None:
            raise PromptUnreadable(f"names no file: {relative}")
        return _prompt_text(data, relative)


def _prompt_text(data: bytes, relative: str) -> str:
    if len(data) > PROMPT_BYTES:
        raise PromptUnreadable(f"is {len(data)} bytes; a prompt is at most {PROMPT_BYTES}")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise PromptUnreadable(f"is not valid UTF-8: {relative}") from error
    if not text.strip():
        raise PromptUnreadable(f"is empty: {relative}")
    return text
