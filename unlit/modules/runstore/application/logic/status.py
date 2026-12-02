from collections.abc import Mapping, Sequence
from dataclasses import asdict
from typing import Any

from unlit.modules.runstore.domain.lease_row import ControlRow, LeaseRow
from unlit.modules.runstore.domain.status_read import EventCheck, StatusRead

RUN_IDENTITY = ("id", "workflow", "repo_dir", "base_branch", "branch_prefix", "status", "started_at")
"""The run's own fields the `status` header shows, in order, before `story_id`; `config` and the tree below the run
are not among them."""

_UNCHECKED = {"live": "lease is live", "no_events": "no events"}


def status_rows(tree: Mapping[str, Any]) -> list[dict[str, object]]:
    """The run's table: one row per attempt, in tree order, with the story, subtask and phase it belongs to, its `n` as
    `attempt` and its status as `state`; a phase with no attempts is one row of its own, with `attempt` `None` and the
    phase's status as `state`. A run with no phases has no rows."""
    rows: list[dict[str, object]] = []
    for story in tree["stories"]:
        for subtask in story["subtasks"]:
            for phase in subtask["phases"]:
                where = {"story": story["card_id"], "subtask": subtask["card_id"], "phase": phase["name"]}
                if not phase["attempts"]:
                    rows.append({**where, "attempt": None, "state": phase["status"]})
                for attempt in phase["attempts"]:
                    rows.append({**where, "attempt": attempt["n"], "state": attempt["status"]})
    return rows


def lease_fields(lease: LeaseRow, live: bool) -> dict[str, object]:
    """The lease fields `status` and `runs` both show: `pid`, `host`, `heartbeat_at` as ISO text, `accepting`, and
    `live` as given."""
    return {
        "pid": lease.pid,
        "host": lease.host,
        "heartbeat_at": lease.heartbeat_at.isoformat(),
        "accepting": lease.accepting,
        "live": live,
    }


def control_view(
    lease: LeaseRow | None, live: bool, requests: Sequence[ControlRow], claims: Sequence[str]
) -> dict[str, object]:
    """The `control` key: the lease (`lease_fields` plus `acquired_at` as ISO text) or `None`, every request in the
    order given with its times as ISO text, and `claims` as given."""
    return {
        "lease": None if lease is None else {**lease_fields(lease, live), "acquired_at": lease.acquired_at.isoformat()},
        "requests": [
            {
                "command": row.command,
                "requested_at": row.requested_at.isoformat(),
                "handled_at": None if row.handled_at is None else row.handled_at.isoformat(),
            }
            for row in requests
        ],
        "claims": list(claims),
    }


def integrity_view(check: EventCheck) -> dict[str, object]:
    """The `integrity` key, always `checked`, `reason` and `mismatches`: a comparison is checked with no reason and
    every mismatch as a dict; anything else is unchecked, with the reason why and no mismatch."""
    if check.state == "compared":
        return {"checked": True, "reason": None, "mismatches": [asdict(mismatch) for mismatch in check.mismatches]}
    reason = f"events unreadable: {check.error}" if check.state == "unreadable" else _UNCHECKED[check.state]
    return {"checked": False, "reason": reason, "mismatches": []}


def status_payload(read: StatusRead) -> dict[str, Any]:
    """`status`'s payload for a run `read` found (its `tree` and `events` set): the header (`RUN_IDENTITY` plus the
    config's `story_id`), the tree's stories, the rows, the control, the warnings (the config's recorded
    `isolation_warning`, or none), the integrity, `as_of_seq` and `store_id`. Values keep their `Path` and `datetime`
    objects."""
    tree: Mapping[str, Any] = read.tree
    config = tree["config"]
    warning = config["isolation_warning"]
    return {
        "run": {**{field: tree[field] for field in RUN_IDENTITY}, "story_id": config["story_id"]},
        "stories": tree["stories"],
        "rows": status_rows(tree),
        "control": control_view(read.lease, read.live, read.requests, read.claims),
        "warnings": [] if warning is None else [warning],
        "integrity": integrity_view(read.events),
        "as_of_seq": read.as_of_seq,
        "store_id": read.store_id,
    }
