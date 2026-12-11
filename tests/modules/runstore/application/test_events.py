"""Use case: list one run's events, or every run's escalations."""
import json
import shutil
import sqlite3
from dataclasses import replace
from pathlib import Path

import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.runstore.application.wired import (
    NEWER_REFUSAL,
    RUNS_DB,
    UNLIT,
    RecordedRunSeed,
    bad_event,
    controller,
    newer_store,
    wired,
)
from unlit.modules.runstore.contract import EventsRefused, EventsShown, ShowEvents
from unlit.modules.runstore.domain.event_row import EventRow

STORY_1 = {"card_id": "s-1", "title": "Story", "level": 0}
STORY_2 = {"card_id": "s-2", "title": "Story 2", "level": 0}
SUBTASK = {"card_id": "c-1", "branch": "t/c-1", "base_branch": "main"}
RUN_A = RecordedRunSeed("run-a", stories=(STORY_1, STORY_2), subtasks=(("s-1", SUBTASK),))
MOVED = SANDBOX / "moved"
OTHER = SANDBOX / "other"
GONE = SANDBOX / "gone"
UNKNOWN_TEXT = "run 'run-x' is not in the projection (`unlit runs --all-projects` lists the ones that are)"


def _invalid_line() -> ValueError:
    """The error `EventRow.journal_line` raises for a kind outside `EventKind`."""
    unknown = EventRow(
        seq=1, project_id=1, run_id="run-a", run_seq=1, ts="2026-01-01T00:00:00Z", kind="no_such_kind", story_id=None,
        card_id=None, phase=None, attempt=None, schema=1, payload={}, source="live",
    )
    try:
        unknown.journal_line()
    except ValueError as error:
        return error
    raise AssertionError("journal_line accepted a kind outside EventKind")


INVALID = _invalid_line()
DECODE = json.JSONDecodeError("Expecting value", "not json", 0)


def _show(**given: object) -> ShowEvents:
    """Run `run-a`'s bare form, with `given` replacing any field."""
    fields = {
        "run_id": "run-a", "escalations": False, "project": None, "after_seq": None, "limit": None, "tail": None,
        "before_seq": None, **given,
    }
    return ShowEvents(**fields)


SEEN_HEAD = "the head the given's own read answered"
"""Stands for the head `given` read, wherever an answer's head is that one."""


def _read(when: ShowEvents) -> dict[str, object]:
    shown = controller().events(when)
    assert isinstance(shown, EventsShown), shown
    return shown.data


def _full() -> dict[str, object]:
    """`run-a`'s unwindowed read: the seed's five lines, `seq` and `gseq` 1 to 5, lease, run, two stories, subtask."""
    full = _read(_show())
    assert [(line["run_id"], line["seq"], line["gseq"], line["event"]) for line in full["events"]] == [
        ("run-a", 1, 1, "lease_acquired"),
        ("run-a", 2, 2, "run_upsert"),
        ("run-a", 3, 3, "story_upsert"),
        ("run-a", 4, 4, "story_upsert"),
        ("run-a", 5, 5, "subtask_upsert"),
    ], full
    assert full["head"] == 5, full
    return full


def _escalations(*runs: str) -> dict[str, object]:
    """Every run's escalation lines, one escalated `run_upsert` of each of `runs`, in that order."""
    seen = _read(_show(run_id=None, escalations=True))
    assert [(line["run_id"], line["event"], line["payload"]["status"]) for line in seen["events"]] == [
        (run_id, "run_upsert", "escalated") for run_id in runs
    ], seen
    return seen


def _escalated(run_id: str, repository: Path = REPO) -> RecordedRunSeed:
    return RecordedRunSeed(run_id, repository=repository, status="escalated")


def _run_a() -> dict[str, object]:
    wired(runs=(RUN_A,))
    return _full()


def _run_a_moved_away() -> dict[str, object]:
    wired(runs=(replace(RUN_A, repository=MOVED),))
    full = _full()
    shutil.rmtree(MOVED)
    return full


def _three_escalated() -> dict[str, object]:
    wired(runs=(_escalated("e-1"), _escalated("e-2"), _escalated("e-3"), RUN_A))
    seen = _escalations("e-1", "e-2", "e-3")
    assert [(line["seq"], line["gseq"]) for line in seen["events"]] == [(2, 2), (2, 4), (2, 6)], seen
    return seen


def _two_projects() -> dict[str, object]:
    wired(runs=(_escalated("e-1"), _escalated("e-9", OTHER)))
    return _escalations("e-1", "e-9")


def _one_project_gone() -> dict[str, object]:
    wired(runs=(_escalated("e-1", GONE), _escalated("e-9")))
    seen = _escalations("e-1", "e-9")
    shutil.rmtree(GONE)
    return seen


def _newer() -> None:
    newer_store()


def _invalid_kind() -> None:
    _run_a()
    bad_event("run-a", kind="no_such_kind")


def _payload_not_json() -> None:
    _run_a()
    bad_event("run-a", payload="not json")


def _placed(result: object, seen: dict[str, object] | None) -> object:
    """`result` with each line `seen` has replaced by its index in `seen`'s lines, and `seen`'s head by `SEEN_HEAD`;
    a line or a head `seen` does not have, and any refusal, are left as they are."""
    if not isinstance(result, EventsShown) or seen is None:
        return result
    lines = seen["events"]
    placed = [lines.index(line) if line in lines else line for line in result.data["events"]]
    head = SEEN_HEAD if result.data["head"] == seen["head"] else result.data["head"]
    return EventsShown({"events": placed, "head": head})


@pytest.mark.parametrize("given, when, then", [
    pytest.param(_run_a, _show(), EventsShown({"events": [0, 1, 2, 3, 4], "head": SEEN_HEAD}), id="run-forward"),
    pytest.param(_run_a, _show(tail=2), EventsShown({"events": [3, 4], "head": SEEN_HEAD}), id="run-tail"),
    pytest.param(
        _run_a, _show(before_seq=4, limit=2), EventsShown({"events": [1, 2], "head": SEEN_HEAD}),
        id="run-before-seq-with-limit",
    ),
    pytest.param(
        _run_a_moved_away, _show(after_seq=0, limit=2), EventsShown({"events": [0, 1], "head": SEEN_HEAD}),
        id="run-asks-no-folder",
    ),
    pytest.param(
        _three_escalated, _show(run_id=None, escalations=True, after_seq=2, limit=1),
        EventsShown({"events": [1], "head": SEEN_HEAD}), id="escalations",
    ),
    pytest.param(
        _two_projects, _show(run_id=None, escalations=True, project=Path("~/repo")),
        EventsShown({"events": [0], "head": SEEN_HEAD}), id="escalations-project-resolved",
    ),
    pytest.param(
        _one_project_gone, _show(run_id=None, escalations=True, project=GONE),
        EventsShown({"events": [0], "head": SEEN_HEAD}), id="escalations-project-not-a-folder",
    ),
    pytest.param(
        _newer, _show(tail=5, limit=2), EventsRefused("CliError", "--tail cannot be combined with --limit"),
        id="cli-error-before-reading",
    ),
    pytest.param(_run_a, _show(run_id="run-x"), EventsRefused("UnknownRunError", UNKNOWN_TEXT), id="unknown-run"),
    pytest.param(_newer, _show(), EventsRefused("StoreSchemaError", NEWER_REFUSAL), id="store-schema"),
    pytest.param(_invalid_kind, _show(), EventsRefused("ValidationError", str(INVALID)), id="validation"),
    pytest.param(_payload_not_json, _show(), EventsRefused("JSONDecodeError", str(DECODE)), id="json-decode"),
])
def test_events(given, when, then, monkeypatch):
    """`given` writes the store and answers its own unwindowed read, if any; a line of the answer stands as its index
    in that read, the head as `SEEN_HEAD`. `~` is `SANDBOX`, so `~/repo` is `REPO`."""
    monkeypatch.setenv("HOME", str(SANDBOX))
    seen = given()
    assert _placed(controller().events(when), seen) == then


def test_an_error_the_controller_does_not_handle_propagates():
    runstore = controller()
    UNLIT.mkdir(parents=True, exist_ok=True)
    RUNS_DB.write_bytes(b"not a database" * 100)
    with pytest.raises(sqlite3.DatabaseError, match="not a database"):
        runstore.events(_show())
