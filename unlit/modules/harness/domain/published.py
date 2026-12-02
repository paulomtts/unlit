from dataclasses import dataclass
from typing import Literal

LauncherMode = Literal["direct", "bwrap", "unshare", "container"]
"""How a harness process is contained: run as it is, under `bwrap`, under `unshare`, or in a container (named, not
implemented)."""

IsolationRequest = Literal["auto", "bwrap", "unshare", "none"]
"""The isolation an operator can ask for; resolving it gives the `LauncherMode` a run uses."""

ISOLATION_NONE_WARNING = "isolation: none (bwrap and unshare are unavailable): agents can signal the engine"
"""The warning shown when `auto` finds neither `bwrap` nor `unshare` and the run goes uncontained."""


@dataclass(frozen=True)
class Isolation:
    """The launcher mode a run uses and the warning to show, if any."""

    mode: LauncherMode
    warning: str | None
