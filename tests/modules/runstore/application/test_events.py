"""Use case: list one run's events, or every run's escalations."""
import json
from pathlib import Path

import pytest

from tests.fakes.fake_events_reader import FakeEventsReader
from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.modules.runstore.application.helpers import controller
from unlit.modules.runstore.contract import EventsRefused, EventsShown, ShowEvents
from unlit.modules.runstore.domain.errors import RefusedValueError, StoreBusyError, StoreSchemaError, UnknownRunError
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.events_read import EventsRead

ROW = EventRow(
    seq=7, project_id=1, run_id="run-a", run_seq=3, ts="2026-10-07T12:00:00Z", kind="phase_upsert", story_id="s-1",
    card_id="c-1", phase="spec", attempt=2, schema=1, payload={"status": "started"}, source="live",
)
LINE = {
    "seq": 3, "ts": "2026-10-07T12:00:00Z", "run_id": "run-a", "event": "phase_upsert", "story": "s-1", "card": "c-1",
    "phase": "spec", "attempt": 2, "payload": {"status": "started"}, "gseq": 7,
}
READ = EventsRead(head=12, rows=(ROW,))
PAYLOAD = {"events": [LINE], "head": 12}

HOME_REPO, RESOLVED = Path("~/repo"), Path("/home/u/repo")
ASKS_NOTHING = FakeRepoFolders({}, set(), raises=AssertionError("a folder was asked for"))
RESOLVING = FakeRepoFolders({HOME_REPO: RESOLVED}, {RESOLVED})
NOT_A_FOLDER = FakeRepoFolders({Path("gone"): Path("/work/gone")}, set())


def _invalid_line() -> ValueError:
    """The error `EventRow.journal_line` raises for a kind outside `EventKind`."""
    unknown = EventRow(
        seq=1, project_id=1, run_id="run-a", run_seq=1, ts="2026-10-07T12:00:00Z", kind="no_such_kind", story_id=None,
        card_id=None, phase=None, attempt=None, schema=1, payload={}, source="live",
    )
    try:
        unknown.journal_line()
    except ValueError as error:
        return error
    raise AssertionError("journal_line accepted a kind outside EventKind")


INVALID = _invalid_line()
DECODE = json.JSONDecodeError("Expecting value", "x", 0)
SCHEMA_ERROR = StoreSchemaError(Path("/d/runs.db"), 1000, 1)
BUSY_ERROR = StoreBusyError("read", 5, 10.2)
UNKNOWN = UnknownRunError("run-x", None)
UNKNOWN_TEXT = "run 'run-x' is not in the projection (`unlit runs --all-projects` lists the ones that are)"


def _show(**given: object) -> ShowEvents:
    """Run `run-a`'s bare form, with `given` replacing any field."""
    fields = {
        "run_id": "run-a", "escalations": False, "project": None, "after_seq": None, "limit": None, "tail": None,
        "before_seq": None, **given,
    }
    return ShowEvents(**fields)


def _calls_run(after_seq=None, limit=None, tail=None, before_seq=None) -> list[tuple[object, ...]]:
    return [("run", "run-a", after_seq, limit, tail, before_seq)]


@pytest.mark.parametrize("given, when, then, asked", [
    pytest.param({"read": READ}, _show(), EventsShown(PAYLOAD), _calls_run(), id="run-forward"),
    pytest.param({"read": READ}, _show(tail=5), EventsShown(PAYLOAD), _calls_run(tail=5), id="run-tail"),
    pytest.param(
        {"read": READ}, _show(before_seq=9, limit=2), EventsShown(PAYLOAD), _calls_run(limit=2, before_seq=9),
        id="run-before-seq-with-limit",
    ),
    pytest.param(
        {"read": READ, "folders": ASKS_NOTHING}, _show(after_seq=0, limit=2), EventsShown(PAYLOAD),
        _calls_run(after_seq=0, limit=2), id="run-asks-no-folder",
    ),
    pytest.param(
        {"read": READ}, _show(run_id=None, escalations=True, after_seq=4, limit=2), EventsShown(PAYLOAD),
        [("escalations", None, 4, 2)], id="escalations",
    ),
    pytest.param(
        {"read": READ, "folders": RESOLVING}, _show(run_id=None, escalations=True, project=HOME_REPO), EventsShown(PAYLOAD),
        [("escalations", RESOLVED, None, None)], id="escalations-project-resolved",
    ),
    pytest.param(
        {"read": READ, "folders": NOT_A_FOLDER}, _show(run_id=None, escalations=True, project=Path("gone")),
        EventsShown(PAYLOAD), [("escalations", Path("/work/gone"), None, None)], id="escalations-project-not-a-folder",
    ),
    pytest.param(
        {"read": READ}, _show(tail=5, limit=2), EventsRefused("CliError", "--tail cannot be combined with --limit"), [],
        id="cli-error-before-reading",
    ),
    pytest.param(
        {"raises": UNKNOWN}, _show(run_id="run-x"), EventsRefused("UnknownRunError", UNKNOWN_TEXT),
        [("run", "run-x", None, None, None, None)], id="unknown-run",
    ),
    pytest.param(
        {"raises": SCHEMA_ERROR}, _show(), EventsRefused("StoreSchemaError", str(SCHEMA_ERROR)), _calls_run(), id="store-schema",
    ),
    pytest.param({"raises": BUSY_ERROR}, _show(), EventsRefused("StoreBusyError", str(BUSY_ERROR)), _calls_run(), id="store-busy"),
    pytest.param(
        {"raises": RefusedValueError("ValidationError", str(INVALID))}, _show(), EventsRefused("ValidationError", str(INVALID)),
        _calls_run(), id="validation",
    ),
    pytest.param(
        {"raises": RefusedValueError("JSONDecodeError", str(DECODE))}, _show(), EventsRefused("JSONDecodeError", str(DECODE)),
        _calls_run(), id="json-decode",
    ),
])
def test_events(given, when, then, asked):
    reader = FakeEventsReader(given.get("read", EventsRead(0, ())), raises=given.get("raises"))
    result = controller(events_reader=reader, folders=given.get("folders", ASKS_NOTHING)).events(when)
    assert (result, reader.calls) == (then, asked)


def test_an_error_the_controller_does_not_handle_propagates():
    with pytest.raises(RuntimeError, match="boom"):
        controller(events_reader=FakeEventsReader(raises=RuntimeError("boom")), folders=ASKS_NOTHING).events(_show())
