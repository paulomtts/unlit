from collections.abc import Mapping
from typing import Protocol

from unlit.modules.workflow.domain.command_result import CommandResult


class CommandRunner(Protocol):
    """Where a card's verification commands run."""

    def is_directory(self, path: str) -> bool:
        """Whether a folder exists at `path`, symlinks followed."""
        ...

    def resolves(self, program: str, cwd: str) -> bool:
        """Whether `program` names something that can be run from the folder `cwd`."""
        ...

    def run(self, argv: list[str], cwd: str, env: Mapping[str, str] | None) -> CommandResult:
        """Run `argv` in `cwd`, with no shell, and return its `CommandResult`.

        `env` is an overlay of `UNLIT_RUN_ID` and `UNLIT_CARD_ID` on the environment the runner gives every child, or
        `None` for no overlay. A non-zero exit is a value. A command that does not end within the runner's timeout is
        answered with `CommandResult.timed_out`. Raises `FileNotFoundError`, `PermissionError` or `NotADirectoryError`
        when the command cannot be started at all.
        """
        ...
