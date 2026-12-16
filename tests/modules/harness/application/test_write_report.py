"""Use case: replace a detached run's report with the envelope and one newline."""
import re
from dataclasses import replace

import pytest

from tests.fakes.edges import DATA
from tests.modules.harness.application.wired import controller, on_disk
from unlit.modules.harness.contract import DetachRefused, ReportWritten, WriteReport

REPORT = DATA / "unlit" / "runs" / "R" / "report.json"
ENVELOPE = '{"ok":true}'
TEMP = re.compile(r"\.report-[a-z0-9_]+\.tmp")
TEMP_SEEN = ".report-*.tmp"


def steady(result: object) -> object:
    """`result` with the random temp file name in a refusal's message written as `TEMP_SEEN`."""
    if isinstance(result, DetachRefused):
        return replace(result, message=TEMP.sub(TEMP_SEEN, result.message))
    return result


def folder_made() -> None:
    REPORT.parent.mkdir(parents=True)


def report_is_a_folder() -> None:
    REPORT.mkdir(parents=True)


def nothing_made() -> None:
    return None


@pytest.mark.parametrize("given, when, then, left", [
    pytest.param(
        folder_made, WriteReport(REPORT, ENVELOPE), ReportWritten(REPORT),
        {"report.json": ('{"ok":true}\n', 0o600)}, id="written",
    ),
    pytest.param(
        report_is_a_folder, WriteReport(REPORT, ENVELOPE),
        DetachRefused("IsADirectoryError", f"[Errno 21] Is a directory: '{REPORT.parent / TEMP_SEEN}' -> '{REPORT}'"),
        {"report.json": {}}, id="refused",
    ),
    pytest.param(
        nothing_made, WriteReport(REPORT, ENVELOPE),
        DetachRefused("FileNotFoundError", f"[Errno 2] No such file or directory: '{REPORT.parent / TEMP_SEEN}'"),
        None, id="refused-missing-folder",
    ),
])
def test_write_report_result(given, when, then, left):
    given()
    result = controller().write_report(when)
    assert (steady(result), on_disk(REPORT.parent)) == (then, left)
