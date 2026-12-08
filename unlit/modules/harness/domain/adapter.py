"""The interface every harness adapter has, and the dispatch fields it reads."""

from pathlib import Path
from typing import Protocol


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

