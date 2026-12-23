"""The host files and the machine file a test's machine has, written under the wired app's host root and config
folder."""
from collections.abc import Mapping
from pathlib import Path

from tests.fakes.edges import SANDBOX

HOST: Path = SANDBOX / "host"
"""The host root of `wired_app()`: `/proc/meminfo` is read from `HOST / "proc/meminfo"`."""

CONFIG: Path = SANDBOX / "config" / "config.toml"
"""The machine file of `wired_app()`."""

BROKEN = 'version = 1\n[resources]\ngates_max = "two"\n'
"""A machine file whose `resources.gates_max` breaks a rule."""


def write_host(root: Path, files: Mapping[str, str]) -> None:
    """Write each relative path of `files` under `root` with its text, making the folders it needs."""
    for relative, text in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def write_config(text: str | None) -> None:
    """Write `text` as the machine file, making its folder; `None` writes nothing."""
    if text is not None:
        CONFIG.parent.mkdir(parents=True, exist_ok=True)
        CONFIG.write_text(text, encoding="utf-8")


def fixed(agents: int, gates: int) -> str:
    """A machine file of `fixed` mode whose ceilings are `agents` agents and `gates` gates."""
    return f'version = 1\n[resources]\nmode = "fixed"\nagents_max = {agents}\ngates_max = {gates}\n'
