"""The interface every harness adapter has, the optional limit-reporting capability, and the dispatch fields they read."""

from datetime import datetime
from pathlib import Path
from typing import Protocol

from unlit.kernel.limits import LimitHit


class HarnessDispatch(Protocol):
    """The five fields of one dispatch an adapter reads; any object with them, read-only, is one."""

    @property
    def harness(self) -> str: ...

    @property
    def model(self) -> str: ...

    @property
    def cwd(self) -> Path: ...

    @property
    def prompt_path(self) -> Path: ...

    @property
    def result_path(self) -> Path: ...


class HarnessAdapter(Protocol):
    """What every harness adapter provides. An adapter is one by shape alone; `isinstance` cannot check it.

    `name` is the harness name a dispatch is routed by; `capabilities` is what the harness can do; `build_command`
    returns the argv for one attempt, a list of strings and never a shell string.
    """

    name: str
    capabilities: frozenset[str]

    def build_command(self, d: HarnessDispatch) -> list[str]: ...


class LimitReporting(Protocol):
    """The optional capability of an adapter that can tell a usage-limit hit; an adapter that cannot has no `limit_hit`."""

    def limit_hit(self, text: str, now: datetime) -> LimitHit | None:
        """The hit `text`, the end of a harness log, reports; `None` when it reports none.

        `now` anchors a reset time stated without a date.
        """
        ...
