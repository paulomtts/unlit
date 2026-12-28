from collections.abc import Callable
from pathlib import Path
from typing import Protocol

from unlit.modules.harness.contract import (
    BoardLogTaken,
    Detach,
    Detached,
    DetachRefused,
    DetachResult,
    LogOpened,
    OpenBoardLog,
    OpenBoardLogResult,
    OpenRunLog,
    OpenRunLogResult,
    ReportWritten,
    WriteReport,
    WriteReportResult,
)
from unlit.modules.runs.domain.detach import Child, RunFiles
from unlit.modules.runs.domain.errors import BoardLogExistsError, DetachRefusedError


class _Harness(Protocol):
    def open_run_log(self, cmd: OpenRunLog) -> OpenRunLogResult: ...

    def open_board_log(self, cmd: OpenBoardLog) -> OpenBoardLogResult: ...

    def write_report(self, cmd: WriteReport) -> WriteReportResult: ...

    def detach(self, cmd: Detach) -> DetachResult: ...


class HarnessRunDetacher:
    """`RunDetacher` over the `harness` module's controller; a refusal raises `DetachRefusedError` with harness's kind
    and message."""

    def __init__(self, harness: _Harness) -> None:
        self._harness = harness

    def open_run_log(self, run_id: str) -> RunFiles:
        match self._harness.open_run_log(OpenRunLog(run_id)):
            case LogOpened(log, report):
                return RunFiles(log, report)
            case DetachRefused(kind, message):
                raise DetachRefusedError(kind, message)

    def open_board_log(self, stem: str) -> RunFiles:
        match self._harness.open_board_log(OpenBoardLog(stem)):
            case LogOpened(log, report):
                return RunFiles(log, report)
            case BoardLogTaken(log):
                raise BoardLogExistsError(log)
            case DetachRefused(kind, message):
                raise DetachRefusedError(kind, message)

    def write_report(self, report: Path, text: str) -> None:
        match self._harness.write_report(WriteReport(report, text)):
            case ReportWritten():
                return
            case DetachRefused(kind, message):
                raise DetachRefusedError(kind, message)

    def detach(self, body: Callable[[], None], log: Path) -> Child:
        match self._harness.detach(Detach(body, log)):
            case Detached(spawned):
                return Child(spawned.pid, spawned.go, spawned.abort, spawned.warning)
            case DetachRefused(kind, message):
                raise DetachRefusedError(kind, message)
