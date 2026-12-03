from pathlib import Path

from unlit.modules.harness.domain.errors import UnsafeNameError

RUN_LOG_NAME = "run.log"
"""A detached run's stdout and stderr, in the run's folder."""

REPORT_NAME = "report.json"
"""The envelope a foreground run would have printed, in the run's folder, written when the engine ends."""

BOARD_LOG_SUFFIX = ".log"
"""A detached board run's stdout and stderr: `<stem>.log` in the boards folder."""

BOARD_REPORT_SUFFIX = ".report.json"
"""A detached board run's final envelope: `<stem>.report.json` in the boards folder."""


def single_component(name: str) -> str:
    """`name` itself when it is one path component; `UnsafeNameError` when it is empty, `.`, `..`, or holds `/` or a
    NUL."""
    if name in ("", ".", "..") or "/" in name or "\0" in name:
        raise UnsafeNameError(name)
    return name


def run_files(folder: Path) -> tuple[Path, Path]:
    """The run log and the report of the run whose folder is `folder`, in that order."""
    return folder / RUN_LOG_NAME, folder / REPORT_NAME


def board_files(folder: Path, stem: str) -> tuple[Path, Path]:
    """The log and the report of the detached board run `stem` in the boards folder `folder`, in that order.
    `UnsafeNameError` when `stem` is not one path component."""
    single_component(stem)
    return folder / f"{stem}{BOARD_LOG_SUFFIX}", folder / f"{stem}{BOARD_REPORT_SUFFIX}"


def report_text(text: str) -> str:
    """What a report file holds for the envelope `text`: the text and one newline."""
    return text + "\n"
