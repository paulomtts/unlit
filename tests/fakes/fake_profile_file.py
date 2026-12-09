from collections.abc import Mapping
from pathlib import Path

from unlit.modules.profile.domain.errors import ProfileExists, ProfileUnreadable, ProfileUnwritable, PromptUnreadable

PROMPT_BYTES = 32768


class FakeProfileFile:
    def __init__(
        self,
        files: Mapping[Path, Mapping[str, object] | str] | None = None,
        prompts: Mapping[Path, str] | None = None,
    ) -> None:
        self.files = dict(files or {})
        self.prompts = dict(prompts or {})
        self.created: dict[Path, str] = {}
        self.prompts_read: list[tuple[Path, str]] = []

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

    def read_prompt(self, root: Path, relative: str) -> str:
        self.prompts_read.append((root, relative))
        text = self.prompts.get(root / relative)
        if text is None:
            raise PromptUnreadable(f"names no file: {relative}")
        size = len(text.encode("utf-8"))
        if size > PROMPT_BYTES:
            raise PromptUnreadable(f"is {size} bytes; a prompt is at most {PROMPT_BYTES}")
        if not text.strip():
            raise PromptUnreadable(f"is empty: {relative}")
        return text
