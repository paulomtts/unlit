from contextlib import nullcontext
from pathlib import Path

import pytest

from unlit.modules.runstore.domain.run_summary import (
    ProgressCount,
    ProgressCurrent,
    RunLease,
    RunProgress,
    RunProject,
    RunSummary,
)

_IDENTITY = {
    "id": "run-a",
    "workflow": "milestone",
    "repo_dir": "/runs-repo",
    "base_branch": "main",
    "branch_prefix": "m1/",
    "status": "started",
}

_LEASE = {"live": True, "pid": 7, "host": "h", "heartbeat_at": "2026-10-07T12:00:00+00:00", "accepting": False}

_PROJECT = {"id": 1, "repo_dir": "/repo"}

_COUNT = {"done": 1, "total": 2}

_CURRENT = {"card": "c-1", "phase": "spec", "attempt": None}


def test_a_summary_needs_only_its_identity():
    summary = RunSummary.model_validate(_IDENTITY)
    optional = [
        summary.started_at,
        summary.milestone_id,
        summary.card_id,
        summary.story_id,
        summary.lease,
        summary.progress,
        summary.project,
    ]
    assert (list(RunSummary.model_fields), optional) == (
        [
            "id",
            "workflow",
            "repo_dir",
            "base_branch",
            "branch_prefix",
            "status",
            "started_at",
            "milestone_id",
            "card_id",
            "story_id",
            "lease",
            "progress",
            "project",
        ],
        [None] * 7,
    )


def test_a_summary_reads_its_lease_and_project_as_their_models():
    summary = RunSummary.model_validate({**_IDENTITY, "lease": _LEASE, "project": _PROJECT})
    assert (summary.lease, summary.project) == (
        RunLease(live=True, pid=7, host="h", heartbeat_at="2026-10-07T12:00:00+00:00", accepting=False),
        RunProject(id=1, repo_dir=Path("/repo")),
    )


@pytest.mark.parametrize(
    "model, fields",
    [
        pytest.param(RunLease, _LEASE, id="lease"),
        pytest.param(ProgressCount, _COUNT, id="count"),
        pytest.param(ProgressCurrent, _CURRENT, id="current"),
        pytest.param(RunProgress, {"stories": _COUNT, "subtasks": _COUNT, "current": None}, id="progress"),
        pytest.param(RunProject, _PROJECT, id="project"),
        pytest.param(RunSummary, _IDENTITY, id="summary"),
    ],
)
def test_every_summary_model_refuses_an_unknown_key(model, fields):
    with pytest.raises(ValueError, match="Extra inputs are not permitted"):
        model.model_validate({**fields, "unknown": 1})


@pytest.mark.parametrize(
    "stored, outcome, expected",
    [
        pytest.param("pending", nullcontext(), "pending", id="pending"),
        pytest.param("started", nullcontext(), "started", id="started"),
        pytest.param("done", nullcontext(), "done", id="done"),
        pytest.param("failed", nullcontext(), "failed", id="failed"),
        pytest.param("escalated", nullcontext(), "escalated", id="escalated"),
        pytest.param("stopped", nullcontext(), "stopped", id="stopped"),
        pytest.param("canceled", nullcontext(), "canceled", id="canceled"),
        pytest.param("cancelled", nullcontext(), "canceled", id="legacy-cancelled"),
        pytest.param("bogus", pytest.raises(ValueError, match="validation error"), None, id="bogus"),
    ],
)
def test_a_summary_status_is_one_of_seven_and_reads_the_legacy_spelling(stored, outcome, expected):
    with outcome:
        assert RunSummary.model_validate({**_IDENTITY, "status": stored}).status == expected


def test_progress_current_is_required():
    with pytest.raises(ValueError, match="Field required"):
        RunProgress.model_validate({"stories": _COUNT, "subtasks": _COUNT})
    assert RunProgress.model_validate({"stories": _COUNT, "subtasks": _COUNT, "current": None}).current is None
