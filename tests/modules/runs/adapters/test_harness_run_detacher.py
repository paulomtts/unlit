"""Unit: `HarnessRunDetacher` sends one `harness` command per call: an opened log is the run's files, a written report
is nothing, a detached child is its pid with the very `go` and `abort` harness gave, a taken board log raises
`BoardLogExistsError` with the log, and every refusal raises `DetachRefusedError` with harness' kind and message."""
from pathlib import Path

import pytest

from unlit.modules.harness.contract import (
    BoardLogTaken,
    Detach,
    Detached,
    DetachRefused,
    LogOpened,
    OpenBoardLog,
    OpenRunLog,
    ReportWritten,
    Spawned,
    WriteReport,
)
from unlit.modules.runs.adapters.harness_run_detacher import HarnessRunDetacher
from unlit.modules.runs.domain.detach import Child, RunFiles
from unlit.modules.runs.domain.errors import BoardLogExistsError, DetachRefusedError

_Result = LogOpened | BoardLogTaken | ReportWritten | Detached | DetachRefused

LOG = Path("runs/r1/run.log")
REPORT = Path("runs/r1/report.json")
REFUSED = DetachRefused("PermissionError", "runs/r1 is not writable")


class _Answering:
    def __init__(self, result: _Result) -> None:
        self.result = result
        self.asked: list[OpenRunLog | OpenBoardLog | WriteReport | Detach] = []

    def open_run_log(self, cmd: OpenRunLog) -> _Result:
        self.asked.append(cmd)
        return self.result

    def open_board_log(self, cmd: OpenBoardLog) -> _Result:
        self.asked.append(cmd)
        return self.result

    def write_report(self, cmd: WriteReport) -> _Result:
        self.asked.append(cmd)
        return self.result

    def detach(self, cmd: Detach) -> _Result:
        self.asked.append(cmd)
        return self.result


def _body() -> None:
    raise AssertionError("never called")


def _go() -> None:
    raise AssertionError("never called")


def _abort() -> None:
    raise AssertionError("never called")


def _refusal(excinfo: pytest.ExceptionInfo[DetachRefusedError]) -> tuple[type, str, str, str]:
    return type(excinfo.value), excinfo.value.kind, excinfo.value.message, str(excinfo.value)


EXPECTED_REFUSAL = (DetachRefusedError, "PermissionError", "runs/r1 is not writable", "PermissionError: runs/r1 is not writable")


def test_an_opened_run_log_is_the_run_files():
    harness = _Answering(LogOpened(LOG, REPORT))

    files = HarnessRunDetacher(harness).open_run_log("r1")

    assert (files, harness.asked) == (RunFiles(LOG, REPORT), [OpenRunLog("r1")])


def test_a_refused_run_log_raises_the_refusal():
    harness = _Answering(REFUSED)

    with pytest.raises(DetachRefusedError) as excinfo:
        HarnessRunDetacher(harness).open_run_log("r1")

    assert (_refusal(excinfo), harness.asked) == (EXPECTED_REFUSAL, [OpenRunLog("r1")])


def test_an_opened_board_log_is_the_run_files():
    log, report = Path("boards/20261227T1200.log"), Path("boards/20261227T1200.report.json")
    harness = _Answering(LogOpened(log, report))

    files = HarnessRunDetacher(harness).open_board_log("20261227T1200")

    assert (files, harness.asked) == (RunFiles(log, report), [OpenBoardLog("20261227T1200")])


def test_a_taken_board_log_raises_board_log_exists_with_the_log():
    log = Path("boards/20261227T1200.log")
    harness = _Answering(BoardLogTaken(log))

    with pytest.raises(BoardLogExistsError) as excinfo:
        HarnessRunDetacher(harness).open_board_log("20261227T1200")

    assert (type(excinfo.value), excinfo.value.log, harness.asked) == (BoardLogExistsError, log, [OpenBoardLog("20261227T1200")])


def test_a_refused_board_log_raises_the_refusal():
    harness = _Answering(REFUSED)

    with pytest.raises(DetachRefusedError) as excinfo:
        HarnessRunDetacher(harness).open_board_log("20261227T1200")

    assert (_refusal(excinfo), harness.asked) == (EXPECTED_REFUSAL, [OpenBoardLog("20261227T1200")])


def test_a_written_report_is_nothing():
    harness = _Answering(ReportWritten(REPORT))

    answer = HarnessRunDetacher(harness).write_report(REPORT, '{"status": "done"}')

    assert (answer, harness.asked) == (None, [WriteReport(REPORT, '{"status": "done"}')])


def test_a_refused_report_raises_the_refusal():
    harness = _Answering(REFUSED)

    with pytest.raises(DetachRefusedError) as excinfo:
        HarnessRunDetacher(harness).write_report(REPORT, '{"status": "done"}')

    assert (_refusal(excinfo), harness.asked) == (EXPECTED_REFUSAL, [WriteReport(REPORT, '{"status": "done"}')])


def test_a_detached_child_is_its_pid_with_the_same_go_and_abort():
    harness = _Answering(Detached(Spawned(4242, _go, _abort, "it may end")))

    child = HarnessRunDetacher(harness).detach(_body, LOG)

    assert (child, child.go is _go, child.abort is _abort, harness.asked) == (
        Child(4242, _go, _abort, "it may end"),
        True,
        True,
        [Detach(_body, LOG)],
    )


def test_a_refused_detach_raises_the_refusal():
    harness = _Answering(REFUSED)

    with pytest.raises(DetachRefusedError) as excinfo:
        HarnessRunDetacher(harness).detach(_body, LOG)

    assert (_refusal(excinfo), harness.asked) == (EXPECTED_REFUSAL, [Detach(_body, LOG)])
