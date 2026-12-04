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

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> Self:
        """Build the settings from `env` and nothing else, touching no file and changing nothing in `env`.

        `data_dir` is `XDG_DATA_HOME/unlit` when `XDG_DATA_HOME` is in `env` and non-empty, used as given; otherwise
        `HOME/.local/share/unlit`. With neither, it raises `KeyError` for `"HOME"`. `author`, the default comment author,
        is the first non-empty value of `UNLIT_AUTHOR`, `BRD_AUTHOR`, `LOGNAME`, `USER`, `LNAME` and `USERNAME`, in that
        order; `None` when there is none. `verify_json` is `UNLIT_VERIFY_JSON` as given, an empty string kept; `None`
        when it is unset.
        """
        xdg = env.get("XDG_DATA_HOME")
        base = Path(xdg) if xdg else Path(env["HOME"]) / ".local" / "share"
        return cls(
            data_dir=base / "unlit",
            author=next((env[key] for key in _AUTHOR_KEYS if env.get(key)), None),
            verify_json=env.get(VERIFY_VARIABLE),
        )


def forget_verify_json(env: MutableMapping[str, str]) -> None:
    """Remove `UNLIT_VERIFY_JSON` from `env` when it is there, so no process started later inherits it; nothing else in
    `env` changes, and an unset variable is left so."""
    env.pop(VERIFY_VARIABLE, None)
