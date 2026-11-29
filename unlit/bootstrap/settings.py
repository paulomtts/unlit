from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Self

_AUTHOR_KEYS = ("UNLIT_AUTHOR", "BRD_AUTHOR", "LOGNAME", "USER", "LNAME", "USERNAME")


@dataclass(frozen=True)
class Settings:
    """What the program takes from its environment, read once at start."""

    data_dir: Path
    author: str | None

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> Self:
        """Build the settings from `env` and nothing else, touching no file.

        `data_dir` is `XDG_DATA_HOME/unlit` when `XDG_DATA_HOME` is in `env` and non-empty, used as given; otherwise
        `HOME/.local/share/unlit`. With neither, it raises `KeyError` for `"HOME"`. `author`, the default comment author,
        is the first non-empty value of `UNLIT_AUTHOR`, `BRD_AUTHOR`, `LOGNAME`, `USER`, `LNAME` and `USERNAME`, in that
        order; `None` when there is none.
        """
        xdg = env.get("XDG_DATA_HOME")
        base = Path(xdg) if xdg else Path(env["HOME"]) / ".local" / "share"
        return cls(data_dir=base / "unlit", author=next((env[key] for key in _AUTHOR_KEYS if env.get(key)), None))
