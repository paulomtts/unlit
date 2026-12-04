from typing import Protocol

from unlit.modules.runs.domain.models import Launcher


class IsolationProbe(Protocol):
    """How this host can contain a harness process."""

    def resolve(self, requested: str) -> tuple[Launcher, str | None]:
        """The launcher mode the isolation request `requested` gives on this host, and the warning to show, if any.

        `none` is `direct` with no warning and probes nothing. `auto` is `bwrap` when this host can start it, else
        `unshare`, each with no warning, else `direct` with a warning; it is never refused. `bwrap` or `unshare` probes
        only that mode and never falls back: one this host cannot start raises `IsolationUnavailableError(requested,
        detail)`, `detail` the probe's reason, starting with its argv.
        """
        ...
