from collections.abc import Mapping, MutableMapping
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from unlit.modules.runs.application.logic.verify_commands import VERIFY_VARIABLE

_AUTHOR_KEYS = ("UNLIT_AUTHOR", "BRD_AUTHOR", "LOGNAME", "USER", "LNAME", "USERNAME")


@dataclass(frozen=True)
class Settings:
    """What the program takes from its environment, read once at start."""

    data_dir: Path
    author: str | None
    verify_json: str | None = None
    resources: bool = True
    config_dir: Path | None = None
    host_root: Path = Path("/")
    temp_dir: Path = Path("/tmp")

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> Self:
        """Build the settings from `env` and nothing else, touching no file and changing nothing in `env`.

        `data_dir` is `XDG_DATA_HOME/unlit` when `XDG_DATA_HOME` is in `env` and non-empty, used as given; otherwise
        `HOME/.local/share/unlit`. With neither, it raises `KeyError` for `"HOME"`. `author`, the default comment author,
        is the first non-empty value of `UNLIT_AUTHOR`, `BRD_AUTHOR`, `LOGNAME`, `USER`, `LNAME` and `USERNAME`, in that
        order; `None` when there is none. `verify_json` is `UNLIT_VERIFY_JSON` as given, an empty string kept; `None`
        when it is unset. `resources` is `False` exactly when `UNLIT_RESOURCES` is `off`, and `True` for any other value
        or none. `config_dir` is `XDG_CONFIG_HOME/unlit` when `XDG_CONFIG_HOME` is non-empty, used as given; otherwise
        `HOME/.config/unlit` when `HOME` is non-empty; otherwise `None`. `host_root` is always `/`. `temp_dir` is
        `TMPDIR` when it is non-empty, used as given; otherwise `/tmp`.
        """
        xdg = env.get("XDG_DATA_HOME")
        base = Path(xdg) if xdg else Path(env["HOME"]) / ".local" / "share"
        return cls(
            data_dir=base / "unlit",
            author=next((env[key] for key in _AUTHOR_KEYS if env.get(key)), None),
            verify_json=env.get(VERIFY_VARIABLE),
            resources=env.get("UNLIT_RESOURCES") != "off",
            config_dir=_config_dir(env),
            temp_dir=Path(env.get("TMPDIR") or "/tmp"),
        )


def _config_dir(env: Mapping[str, str]) -> Path | None:
    if env.get("XDG_CONFIG_HOME"):
        return Path(env["XDG_CONFIG_HOME"]) / "unlit"
    if env.get("HOME"):
        return Path(env["HOME"]) / ".config" / "unlit"
    return None


def forget_verify_json(env: MutableMapping[str, str]) -> None:
    """Remove `UNLIT_VERIFY_JSON` from `env` when it is there, so no process started later inherits it; nothing else in
    `env` changes, and an unset variable is left so."""
    env.pop(VERIFY_VARIABLE, None)
