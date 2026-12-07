from collections.abc import Sequence
from typing import Protocol


class GitPort(Protocol):
    """Where the workflow's steps run git."""

    def run(self, argv: Sequence[str], *, timeout: float | None = None) -> str:
        """Run `git` with `argv`, the arguments after the executable, each reaching git as one argument with no shell; the
        folder is carried in `argv` as `-C <dir>`. Returns git's whole stdout as text, untouched, its trailing newline
        kept.

        Raises `GitError` when git exits non-zero (its `exit_code` set; its message git's stripped stderr, else its
        stripped stdout, else `no output`) or cannot be started (its `exit_code` `None`; its message
        `could not run git: <reason>`). With a `timeout`, a git still running after that many seconds is killed and is a
        `GitError` too (`exit_code` `None`; message `git did not finish within <timeout>s`)."""
        ...
