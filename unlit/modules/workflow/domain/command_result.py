"""The record of a finished command."""

from dataclasses import dataclass


@dataclass(frozen=True)
class CommandResult:
    """A command that ran to its end: its exit code and its captured streams.

    Equal by value and immutable. A non-zero `exit_code` is a value, never an error.
    """

    exit_code: int
    stdout: str
    stderr: str
