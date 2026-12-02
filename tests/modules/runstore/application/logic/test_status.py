import json
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from unlit.modules.runstore.application.logic.status import (
    RUN_IDENTITY,
    control_view,
    integrity_view,
    lease_fields,
    status_payload,
    status_rows,
)
from unlit.modules.runstore.domain.lease_row import ControlRow, LeaseRow
from unlit.modules.runstore.domain.mismatch import Mismatch
from unlit.modules.runstore.domain.status_read import EventCheck, StatusRead

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

STORE_ID = "0123456789abcdef0123456789abcdef"

LEASE = LeaseRow(
    run_id="run-a", token="t1", pid=41, host="h", acquired_at=NOW - timedelta(minutes=5),
    heartbeat_at=NOW - timedelta(seconds=5), accepting=True,
)

REQUESTS = (
    ControlRow(run_id="run-a", seq=0, lease="t0", command="pause", requested_at=NOW - timedelta(minutes=9), handled_at=NOW),
    ControlRow(run_id="run-a", seq=1, lease="t1", command="cancel", requested_at=NOW - timedelta(minutes=1), handled_at=None),
)

FOREIGN = Mismatch(
    node={"story": None, "card": None, "phase": None, "attempt": None}, field="status", journal="started",
    projection="canceled", kind="foreign",
)


def _attempt(n: int, status: str) -> dict[str, object]:
    return {"n": n, "status": status}


def _phase(name: str, status: str, *attempts: dict[str, object]) -> dict[str, object]:
    return {"name": name, "status": status, "attempts": list(attempts)}


def _subtask(card_id: str, *phases: dict[str, object]) -> dict[str, object]:
    return {"card_id": card_id, "phases": list(phases)}


def _story(card_id: str, *subtasks: dict[str, object]) -> dict[str, object]:
    return {"card_id": card_id, "subtasks": list(subtasks)}


def _tree(
    *stories: dict[str, object], status: str = "started", story_id: str | None = None, isolation_warning: str | None = None
) -> dict[str, object]:
    return {
        "id": "run-a", "workflow": "milestone", "repo_dir": Path("/repo"), "base_branch": "main", "branch_prefix": "m1/",
        "status": status, "started_at": NOW, "milestone_id": "m-1",
        "config": {"max_concurrent_stories": 4, "story_id": story_id, "isolation_warning": isolation_warning},
        "stories": list(stories),
    }


def _read(tree: dict[str, object], events: EventCheck = EventCheck("no_events")) -> StatusRead:
    return StatusRead(as_of_seq=7, store_id=STORE_ID, run_id="run-a", tree=tree, events=events)


@pytest.mark.parametrize("tree, rows", [
    pytest.param(
        _tree(
            _story("s-1", _subtask("c-1", _phase("spec", "done", _attempt(1, "gate_failed"), _attempt(2, "ok")),
                                   _phase("plan", "started", _attempt(1, "started")))),
            _story("s-2", _subtask("c-2", _phase("spec", "started", _attempt(1, "harness_error")))),
        ),
        [
            {"story": "s-1", "subtask": "c-1", "phase": "spec", "attempt": 1, "state": "gate_failed"},
            {"story": "s-1", "subtask": "c-1", "phase": "spec", "attempt": 2, "state": "ok"},
            {"story": "s-1", "subtask": "c-1", "phase": "plan", "attempt": 1, "state": "started"},
            {"story": "s-2", "subtask": "c-2", "phase": "spec", "attempt": 1, "state": "harness_error"},
        ],
        id="one-per-attempt-in-tree-order",
    ),
    pytest.param(
        _tree(_story("s-1", _subtask("c-1", _phase("spec", "done", _attempt(1, "ok")), _phase("plan", "pending")))),
        [
            {"story": "s-1", "subtask": "c-1", "phase": "spec", "attempt": 1, "state": "ok"},
            {"story": "s-1", "subtask": "c-1", "phase": "plan", "attempt": None, "state": "pending"},
        ],
        id="phase-without-attempts",
    ),
    pytest.param(_tree(), [], id="no-stories"),
    pytest.param(_tree(_story("s-1", _subtask("c-1"))), [], id="no-phases"),
    pytest.param(
        _tree(_story("s-1", _subtask("c-1", _phase("spec", "stopped"))), status="stopped"),
        [{"story": "s-1", "subtask": "c-1", "phase": "spec", "attempt": None, "state": "stopped"}],
        id="stopped-run-verbatim",
    ),
])
def test_status_rows_follow_the_tree(tree, rows):
    assert status_rows(tree) == rows


@pytest.mark.parametrize("tree, story_id, status", [
    pytest.param(_tree(), None, "started", id="card-run"),
    pytest.param(_tree(story_id="story-9"), "story-9", "started", id="story-run"),
    pytest.param(_tree(status="stopped"), None, "stopped", id="stopped"),
])
def test_the_header_is_the_runs_identity_plus_story_id(tree, story_id, status):
    header = status_payload(_read(tree))["run"]
    assert RUN_IDENTITY == ("id", "workflow", "repo_dir", "base_branch", "branch_prefix", "status", "started_at")
    assert header == {
        "id": "run-a", "workflow": "milestone", "repo_dir": Path("/repo"), "base_branch": "main", "branch_prefix": "m1/",
        "status": status, "started_at": NOW, "story_id": story_id,
    }


@pytest.mark.parametrize("warning, warnings", [
    pytest.param("isolation fell back to direct: bwrap is missing", ["isolation fell back to direct: bwrap is missing"], id="recorded"),
    pytest.param(None, [], id="none"),
])
def test_warnings_list_a_recorded_isolation_warning_or_are_empty(warning, warnings):
    assert status_payload(_read(_tree(isolation_warning=warning)))["warnings"] == warnings


_LEASE_VIEW = {
    "pid": 41, "host": "h", "heartbeat_at": (NOW - timedelta(seconds=5)).isoformat(), "accepting": True,
    "acquired_at": (NOW - timedelta(minutes=5)).isoformat(),
}

_REQUEST_VIEWS = [
    {"command": "pause", "requested_at": (NOW - timedelta(minutes=9)).isoformat(), "handled_at": NOW.isoformat()},
    {"command": "cancel", "requested_at": (NOW - timedelta(minutes=1)).isoformat(), "handled_at": None},
]


@pytest.mark.parametrize("lease, live, requests, claims, view", [
    pytest.param(None, False, (), (), {"lease": None, "requests": [], "claims": []}, id="no-lease"),
    pytest.param(
        LEASE, True, REQUESTS, (), {"lease": {**_LEASE_VIEW, "live": True}, "requests": _REQUEST_VIEWS, "claims": []}, id="live"
    ),
    pytest.param(
        LEASE, False, REQUESTS, (), {"lease": {**_LEASE_VIEW, "live": False}, "requests": _REQUEST_VIEWS, "claims": []}, id="stale"
    ),
    pytest.param(
        LEASE, True, (), ("branch:m1/task-c-1", "card:c-1"),
        {"lease": {**_LEASE_VIEW, "live": True}, "requests": [], "claims": ["branch:m1/task-c-1", "card:c-1"]},
        id="claims",
    ),
])
def test_control_view_shapes_the_lease_requests_and_claims(lease, live, requests, claims, view):
    assert control_view(lease, live, requests, claims) == view


def test_lease_fields_are_the_lease_without_acquired_at():
    assert lease_fields(LEASE, False) == {
        "pid": 41, "host": "h", "heartbeat_at": (NOW - timedelta(seconds=5)).isoformat(), "accepting": True, "live": False,
    }


@pytest.mark.parametrize("check, view", [
    pytest.param(EventCheck("live"), {"checked": False, "reason": "lease is live", "mismatches": []}, id="live"),
    pytest.param(EventCheck("no_events"), {"checked": False, "reason": "no events", "mismatches": []}, id="no-events"),
    pytest.param(
        EventCheck("unreadable", error="event run_seq 6 of run 'run-a' has a payload that is not JSON: x"),
        {"checked": False, "reason": "events unreadable: event run_seq 6 of run 'run-a' has a payload that is not JSON: x",
         "mismatches": []},
        id="unreadable",
    ),
    pytest.param(EventCheck("compared"), {"checked": True, "reason": None, "mismatches": []}, id="compared-clean"),
    pytest.param(
        EventCheck("compared", mismatches=(FOREIGN,)),
        {"checked": True, "reason": None, "mismatches": [{
            "node": {"story": None, "card": None, "phase": None, "attempt": None}, "field": "status", "journal": "started",
            "projection": "canceled", "kind": "foreign",
        }]},
        id="compared-foreign",
    ),
])
def test_integrity_view_has_three_keys_for_every_check(check, view):
    assert integrity_view(check) == view and view["mismatches"] == [asdict(m) for m in check.mismatches]


def test_the_payload_has_eight_keys_and_survives_json_with_its_paths():
    tree = _tree(_story("s-1", _subtask("c-1", _phase("spec", "started", _attempt(1, "ok")))))
    payload = status_payload(StatusRead(
        as_of_seq=7, store_id=STORE_ID, run_id="run-a", tree=tree, lease=LEASE, live=True, claims=("card:c-1",),
        requests=REQUESTS, events=EventCheck("live"),
    ))
    rendered = json.loads(json.dumps(payload, default=str))
    assert set(payload) == {"run", "stories", "rows", "control", "warnings", "integrity", "as_of_seq", "store_id"}
    assert (payload["stories"] is tree["stories"], payload["as_of_seq"], payload["store_id"]) == (True, 7, STORE_ID)
    assert (payload["control"]["claims"], payload["integrity"]["reason"]) == (["card:c-1"], "lease is live")
    assert (rendered["run"]["repo_dir"], rendered["run"]["started_at"]) == ("/repo", "2026-10-07 12:00:00+00:00")
