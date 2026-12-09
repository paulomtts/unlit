from dataclasses import replace
from pathlib import Path

from unlit.modules.profile.application.logic.lookup import keys_named
from unlit.modules.profile.application.logic.prompt_paths import prompt_keys, with_prompt_texts
from unlit.modules.profile.application.logic.read_profile import read_profile
from unlit.modules.profile.application.logic.starter import starter_text
from unlit.modules.profile.application.ports.profile_file import ProfileFile
from unlit.modules.profile.domain.errors import ProfileInvalid, PromptUnreadable, UnknownKey
from unlit.modules.profile.domain.published import KEYS, Key, Problem, Profile


class ProfileService:
    def __init__(self, file: ProfileFile) -> None:
        self._file = file

    def check(self, path: Path) -> tuple[Profile, bool]:
        document = self._file.read(path)
        profile = read_profile(document or {})
        texts = self._prompt_texts(path.parent, prompt_keys(document or {}))
        return replace(profile, flows=with_prompt_texts(profile.flows, texts)), document is not None

    def _prompt_texts(self, root: Path, keys: tuple[tuple[str, str, str], ...]) -> dict[str, str]:
        texts: dict[str, str] = {}
        problems: list[Problem] = []
        for _, key, relative in keys:
            try:
                texts[key] = self._file.read_prompt(root, relative)
            except PromptUnreadable as error:
                problems.append(Problem(key, error.message))
        if problems:
            raise ProfileInvalid(tuple(problems))
        return texts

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
