from datetime import UTC, datetime
from pathlib import Path

import pytest

from unlit.modules.runs.application.logic.report_text import error_report, ok_report
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.errors import (
    ClaimedError,
    RecordsRefusedError,
    RepositoryBusyError,
    SubtaskWalkError,
    WorkflowStepError,
)

NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)


def test_an_ok_report_is_one_line_of_sorted_json_with_a_path_as_its_text():
    assert ok_report({"b": 1, "a": Path("/x")}) == '{"data":{"a":"/x","b":1},"ok":true}'


@pytest.mark.parametrize("error, text", [
    pytest.param(ValueError("x"), '{"error":{"message":"x","type":"ValueError"},"ok":false}', id="a-builtin-error"),
    pytest.param(
        ClaimedError(ClaimHolder(key="card:c1", run_id="r2", pid=7, host="box", heartbeat_at=NOW), NOW),
        '{"error":{"message":"card c1 is being driven by run r2 (pid 7 on box, heartbeat 0s ago); wait for it, or'
        ' `unlit pause r2`","type":"ClaimedError"},"ok":false}',
        id="a-runs-error",
    ),
    pytest.param(RecordsRefusedError("StoreBusyError", "busy"),
                 '{"error":{"message":"busy","type":"StoreBusyError"},"ok":false}', id="a-store-refusal-is-its-kind"),
    pytest.param(RepositoryBusyError("/w/repo", "the git lock of /w/repo is held by another holder"),
                 '{"error":{"message":"the git lock of /w/repo is held by another holder","type":"LockTimeoutError"},'
                 '"ok":false}',
                 id="a-busy-repository-is-a-lock-timeout"),
    pytest.param(WorkflowStepError("fatal: could not fetch origin"),
                 '{"error":{"message":"fatal: could not fetch origin","type":"WorkflowStepError"},"ok":false}',
                 id="a-step-failure-keeps-its-class"),
    pytest.param(SubtaskWalkError("the workflow refused the walk"),
                 '{"error":{"message":"the workflow refused the walk","type":"SubtaskWalkError"},"ok":false}',
                 id="a-walk-failure-keeps-its-class"),
])
def test_an_error_report_names_the_errors_own_class_and_its_text(error, text):
    assert error_report(error) == text
