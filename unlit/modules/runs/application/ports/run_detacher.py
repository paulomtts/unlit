from collections.abc import Callable
from pathlib import Path
from typing import Protocol

from unlit.modules.runs.domain.detach import Child, RunFiles


class RunDetacher(Protocol):
    """The files of a detached run and the child process that runs it."""

    def open_run_log(self, run_id: str) -> RunFiles:
        """The files of the detached run `run_id`: its log exists (created when missing, its content kept, mode 0600,
        in the run's folder) and its report is named, not written, an earlier one of the run removed.
        `DetachRefusedError` when the folder or a file cannot be had."""
        ...

    def open_board_log(self, stem: str) -> RunFiles:
        """The files of a detached board run: its log `<stem>.log` is created empty and exclusively in the boards
        folder, and its report `<stem>.report.json` there is named, not written. `BoardLogExistsError(log)` when that
        log already exists, left as it was; `DetachRefusedError` when the folder or the file cannot be had."""
        ...

    def write_report(self, report: Path, text: str) -> None:
        """The report at `report` holds `text` and one newline, replaced whole, at mode 0600. `DetachRefusedError` when
        it cannot be written."""
        ...

    def detach(self, body: Callable[[], None], log: Path) -> Child:
        """A child in its own session that runs `body` once told to go, its output appended to `log`; it has not run
        `body`. The caller holds no open records and no heartbeat when it calls this. `DetachRefusedError` when nothing
        could be spawned."""
        ...
