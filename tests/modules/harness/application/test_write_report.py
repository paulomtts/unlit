"""Use case: replace a detached run's report with the envelope and one newline."""
from pathlib import Path
from unittest.mock import call

import pytest

from tests.modules.harness.application.helpers import detach_controller
from unlit.modules.harness.contract import DetachRefused, ReportWritten, WriteReport

REPORT = Path("/d/runs/R/report.json")
ENVELOPE = '{"ok":true}'
WRITTEN = [call(REPORT, '{"ok":true}\n')]


@pytest.mark.parametrize("given, when, then, calls", [
    pytest.param({}, WriteReport(REPORT, ENVELOPE), ReportWritten(REPORT), WRITTEN, id="written"),
    pytest.param(
        {"replace_whole": IsADirectoryError("is a folder")}, WriteReport(REPORT, ENVELOPE),
        DetachRefused("IsADirectoryError", "is a folder"), WRITTEN, id="refused",
    ),
    pytest.param(
        {"replace_whole": FileNotFoundError(2, "No such file or directory")}, WriteReport(REPORT, ENVELOPE),
        DetachRefused("FileNotFoundError", "[Errno 2] No such file or directory"), WRITTEN, id="refused-missing-folder",
    ),
])
def test_write_report_result(given, when, then, calls):
    controller, files, _ = detach_controller(**given)
    result = controller.write_report(when)
    assert (result, files.replace_whole.call_args_list) == (then, calls)
