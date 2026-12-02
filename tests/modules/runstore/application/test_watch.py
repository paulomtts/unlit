"""Use case: read one run's, every run's or one repository's events, once or as a stream."""
from pathlib import Path

import pytest

from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.fakes.fake_watch_reader import FakeWatchReader
from tests.modules.runstore.application.helpers import controller
from unlit.modules.runstore.contract import WatchEvents, WatchRefused, WatchShown
from unlit.modules.runstore.domain.errors import StoreBusyError, StoreSchemaError
from unlit.modules.runstore.domain.event_row import EventRow

RUN_A, RUN_B, RUN_C = "run-a", "run-b", "run-c"
TS = "2026-10-07T12:00:00Z"
REPO, OTHER = Path("/w/repo"), Path("/w/other")
TYPED, A_FILE = Path("~/repo"), Path("/w/notes.txt")
PROJECTS = {REPO: 1, OTHER: 2}
FOLDERS = FakeRepoFolders({TYPED: REPO, Path("notes.txt"): A_FILE}, {REPO, OTHER})
NOTHING = {"folders": FakeRepoFolders({}, set(), raises=AssertionError("a folder was asked for"))}

WITH_RUN = "--project cannot be combined with RUN"
WITH_ALL = "--project cannot be combined with --all or --all-projects"
EXACTLY_ONE = (
    "give exactly one of RUN_ID, --all (or --all-projects) or --project:"
    " `unlit watch RUN_ID` reads one run, `unlit watch --all` every run of every"
    " project, `unlit watch --project PATH` one repository's runs"
)
SINCE_NEGATIVE = "--since must be 0 or more, got -1"
SINCE_SEQ_NEGATIVE = "--since-seq must be 0 or more, got -1"
FROM_NOW_SINCE = (
    "--from-now and --since are exclusive: --from-now skips the whole"
    " backlog, --since picks where in it to start; give one of them"
)
FROM_NOW_SINCE_SEQ = (
    "--from-now and --since-seq are exclusive: --from-now starts at head,"
    " --since-seq resumes after a cursor you already hold; give one of them"
)
NEEDS_FOLLOW = (
    "--from-now needs --follow: it skips the backlog of a stream,"
    " and without --follow there is only the backlog"
)
UNKNOWN = "run 'no-such-run' is not in the projection (`unlit runs --all-projects` lists the ones that are)"
SCHEMA_ERROR = StoreSchemaError(Path("/d/runs.db"), 1000, 1)
BUSY_ERROR = StoreBusyError("read", 5, 10.2)
DECODE_ERROR = ValueError("Expecting value: line 1 column 1 (char 0)")


def _row(
    seq: int, run_seq: int, run_id: str = RUN_A, project_id: int = 1, kind: str = "phase_upsert",
    payload: dict[str, object] | None = None,
) -> EventRow:
    return EventRow(
        seq=seq, project_id=project_id, run_id=run_id, run_seq=run_seq, ts=TS, kind=kind, story_id=None, card_id=None,
        phase=None, attempt=None, schema=1, payload={} if payload is None else payload, source="live",
    )


def _line(row: EventRow) -> dict[str, object]:
    """`row`'s line written out: the journal line plus `gseq`."""
    return {
        "seq": row.run_seq, "ts": TS, "run_id": row.run_id, "event": row.kind, "story": None, "card": None, "phase": None,
        "attempt": None, "payload": row.payload, "gseq": row.seq,
    }


def _lines(*rows: EventRow) -> list[dict[str, object]]:
    return [_line(row) for row in rows]


A1, B1, A2, B2, A3 = _row(1, 1), _row(2, 1, RUN_B, 2), _row(3, 2), _row(4, 2, RUN_B, 2), _row(5, 3)
ROWS = (A1, B1, A2, B2, A3)
BAD = _row(6, 4, kind="no_such_kind")


def _invalid_line() -> ValueError:
    """The error `EventRow.journal_line` raises for `BAD`, whose kind is outside `EventKind`."""
    try:
        BAD.journal_line()
    except ValueError as error:
        return error
    raise AssertionError("journal_line accepted a kind outside EventKind")


INVALID = _invalid_line()


def _watch(**given: object) -> WatchEvents:
    """`watch` with nothing given, with `given` replacing any field."""
    fields = {
        "run_id": None, "all_runs": False, "project": None, "since": None, "follow": False, "since_seq": None,
        "from_now": False, **given,
    }
    return WatchEvents(**fields)


def _read(run_id: str | None = None, project: Path | None = None, after_seq: int = 0) -> list[tuple[object, ...]]:
    return [("read", run_id, project, after_seq)]


@pytest.mark.parametrize("given, when, then, calls", [
    pytest.param({}, _watch(run_id=RUN_A), WatchShown({"events": _lines(A1, A2, A3)}), _read(RUN_A), id="run"),
    pytest.param({}, _watch(all_runs=True), WatchShown({"events": _lines(*ROWS)}), _read(), id="all"),
    pytest.param({}, _watch(project=TYPED), WatchShown({"events": _lines(A1, A2, A3)}), _read(project=REPO), id="project-located"),
    pytest.param(
        {}, _watch(project=Path("notes.txt")), WatchShown({"events": []}), _read(project=A_FILE),
        id="project-not-a-folder-still-read",
    ),
    pytest.param({}, _watch(all_runs=True, since=1), WatchShown({"events": _lines(A2, B2, A3)}), _read(), id="since"),
    pytest.param({}, _watch(all_runs=True, since=0), WatchShown({"events": _lines(*ROWS)}), _read(), id="since-zero"),
    pytest.param(
        {}, _watch(all_runs=True, since_seq=3), WatchShown({"events": _lines(B2, A3)}), _read(after_seq=3), id="since-seq",
    ),
    pytest.param({}, _watch(all_runs=True, since_seq=0), WatchShown({"events": _lines(*ROWS)}), _read(), id="since-seq-zero"),
    pytest.param(
        {}, _watch(all_runs=True, since=2, since_seq=1), WatchShown({"events": _lines(A3)}), _read(after_seq=1),
        id="since-and-since-seq",
    ),
    pytest.param({}, _watch(run_id=RUN_B), WatchShown({"events": [_line(B1), _line(B2)]}), _read(RUN_B), id="no-hello-fields"),
    pytest.param({}, _watch(run_id=RUN_C), WatchShown({"events": []}), _read(RUN_C), id="empty"),
    pytest.param({}, _watch(run_id=""), WatchShown({"events": []}), _read(""), id="empty-run-id-is-a-run-id"),
    pytest.param(NOTHING, _watch(run_id=RUN_A, project=TYPED), WatchRefused("CliError", WITH_RUN), [], id="project-with-run"),
    pytest.param(NOTHING, _watch(all_runs=True, project=TYPED), WatchRefused("CliError", WITH_ALL), [], id="project-with-all"),
    pytest.param(NOTHING, _watch(), WatchRefused("CliError", EXACTLY_ONE), [], id="exactly-one-nothing"),
    pytest.param(NOTHING, _watch(run_id=RUN_A, all_runs=True), WatchRefused("CliError", EXACTLY_ONE), [], id="exactly-one-run-and-all"),
    pytest.param(NOTHING, _watch(run_id=RUN_A, since=-1), WatchRefused("CliError", SINCE_NEGATIVE), [], id="since-negative"),
    pytest.param(
        NOTHING, _watch(run_id=RUN_A, since_seq=-1), WatchRefused("CliError", SINCE_SEQ_NEGATIVE), [], id="since-seq-negative",
    ),
    pytest.param(
        NOTHING, _watch(run_id=RUN_A, from_now=True, since=0), WatchRefused("CliError", FROM_NOW_SINCE), [],
        id="from-now-with-since",
    ),
    pytest.param(
        NOTHING, _watch(all_runs=True, from_now=True, since_seq=0), WatchRefused("CliError", FROM_NOW_SINCE_SEQ), [],
        id="from-now-with-since-seq",
    ),
    pytest.param(
        NOTHING, _watch(project=TYPED, from_now=True), WatchRefused("CliError", NEEDS_FOLLOW), [], id="from-now-without-follow",
    ),
    pytest.param(
        {"unknown": {"no-such-run"}}, _watch(run_id="no-such-run"), WatchRefused("UnknownRunError", UNKNOWN),
        _read("no-such-run"), id="unknown-run",
    ),
    pytest.param(
        {"raises": SCHEMA_ERROR}, _watch(all_runs=True), WatchRefused("StoreSchemaError", str(SCHEMA_ERROR)), _read(),
        id="store-schema",
    ),
    pytest.param(
        {"raises": BUSY_ERROR}, _watch(all_runs=True), WatchRefused("StoreBusyError", str(BUSY_ERROR)), _read(), id="store-busy",
    ),
    pytest.param(
        {"raises": DECODE_ERROR}, _watch(all_runs=True), WatchRefused("ValueError", str(DECODE_ERROR)), _read(),
        id="validation",
    ),
    pytest.param(
        {"rows": (*ROWS, BAD)}, _watch(run_id=RUN_A), WatchRefused("ValidationError", str(INVALID)), _read(RUN_A),
        id="journal-line-refused",
    ),
])
def test_watch(given, when, then, calls):
    reader = FakeWatchReader(
        rows=given.get("rows", ROWS), projects=PROJECTS, unknown=given.get("unknown", ()), raises=given.get("raises"),
        start_raises=given.get("start_raises"),
    )
    result = controller(watch_reader=reader, folders=given.get("folders", FOLDERS)).watch(when)
    assert (result, reader.calls) == (then, calls)


def test_an_error_the_controller_does_not_handle_propagates():
    reader = FakeWatchReader(raises=RuntimeError("boom"))
    with pytest.raises(RuntimeError, match="boom"):
        controller(watch_reader=reader, folders=FOLDERS).watch(_watch(all_runs=True))
