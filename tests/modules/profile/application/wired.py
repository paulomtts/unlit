"""The profile use cases over the real program, with the test's profile documents and prompt files on disk in the
sandbox."""
import json
import os
from collections.abc import Mapping
from pathlib import Path

from tests.fakes.edges import REPO, SANDBOX, wired_app
from unlit.bootstrap.app import App
from unlit.modules.profile.application.controller import ProfileController


def wired(
    files: Mapping[Path, Mapping[str, object] | str] | None = None, prompts: Mapping[Path, str] | None = None
) -> App:
    """The app `wired_app()` builds, after `REPO` is made and each of `files` and `prompts` is written with its parent
    folders: a mapping in `files` as a TOML document `tomllib` reads back equal to it, a text as its UTF-8 bytes; a
    prompt as its UTF-8 bytes. A path not under `SANDBOX` raises `ValueError`, a value that is not a mapping, `str`,
    `int`, `bool` or list of these raises `TypeError`; both before that path is written."""
    REPO.mkdir(parents=True, exist_ok=True)
    for path, content in (files or {}).items():
        _write(path, content if isinstance(content, str) else _toml(content))
    for path, text in (prompts or {}).items():
        _write(path, text)
    return wired_app()


def controller(
    files: Mapping[Path, Mapping[str, object] | str] | None = None, prompts: Mapping[Path, str] | None = None
) -> ProfileController:
    """The profile controller of `wired(files, prompts)`."""
    return wired(files, prompts).profile


def _write(path: Path, text: str) -> None:
    if not path.is_absolute() or not Path(os.path.normpath(path)).is_relative_to(SANDBOX):
        raise ValueError(f"wired() writes only under the sandbox, not {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


def _toml(document: Mapping[str, object]) -> str:
    return "".join(f"{_key(key)} = {_value(value)}\n" for key, value in document.items())


def _key(key: object) -> str:
    if not isinstance(key, str):
        raise TypeError(f"wired() cannot write a {type(key).__name__} key as TOML")
    return _string(key)


def _value(value: object) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, str):
        return _string(value)
    if isinstance(value, Mapping):
        return "{" + ", ".join(f"{_key(key)} = {_value(item)}" for key, item in value.items()) + "}"
    if isinstance(value, list | tuple):
        return "[" + ", ".join(_value(item) for item in value) + "]"
    raise TypeError(f"wired() cannot write a {type(value).__name__} as TOML")


def _string(text: str) -> str:
    return json.dumps(text, ensure_ascii=False).replace("\x7f", "\\u007f")
