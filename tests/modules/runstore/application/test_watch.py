"""Use case: read one run's, every run's or one repository's events, once or as a stream."""
from collections.abc import Callable
from pathlib import Path

import pytest

from tests.fakes.fake_polls import FakePolls
from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.fakes.fake_watch_reader import FakeWatchReader
from tests.modules.runstore.application.helpers import RUNS_DIR, VERSION, controller
from unlit.modules.runstore.contract import WatchBroken, WatchEvents, WatchFollowing, WatchRefused, WatchResult, WatchShown
from unlit.modules.runstore.domain.errors import RefusedValueError, StoreBusyError, StoreSchemaError
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.watch_read import WatchPoll, WatchStart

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
DECODE_ERROR = RefusedValueError("ValueError", "Expecting value: line 1 column 1 (char 0)")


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
    pytest.param(
        NOTHING, _watch(run_id=RUN_A, project=TYPED, follow=True), WatchRefused("CliError", WITH_RUN), [],
        id="project-with-run-follow",
    ),
    pytest.param(
        NOTHING, _watch(all_runs=True, project=TYPED, follow=True), WatchRefused("CliError", WITH_ALL), [],
        id="project-with-all-follow",
    ),
    pytest.param(NOTHING, _watch(follow=True), WatchRefused("CliError", EXACTLY_ONE), [], id="exactly-one-follow"),
    pytest.param(
        NOTHING, _watch(run_id=RUN_A, since=-1, follow=True), WatchRefused("CliError", SINCE_NEGATIVE), [],
        id="since-negative-follow",
    ),
    pytest.param(
        NOTHING, _watch(run_id=RUN_A, since_seq=-1, follow=True), WatchRefused("CliError", SINCE_SEQ_NEGATIVE), [],
        id="since-seq-negative-follow",
    ),
    pytest.param(
        NOTHING, _watch(run_id=RUN_A, from_now=True, since=0, follow=True), WatchRefused("CliError", FROM_NOW_SINCE), [],
        id="from-now-with-since-follow",
    ),
    pytest.param(
        NOTHING, _watch(all_runs=True, from_now=True, since_seq=0, follow=True), WatchRefused("CliError", FROM_NOW_SINCE_SEQ),
        [], id="from-now-with-since-seq-follow",
    ),
    pytest.param(
        {"unknown": {"no-such-run"}}, _watch(run_id="no-such-run", follow=True), WatchRefused("UnknownRunError", UNKNOWN),
        [("check_run", "no-such-run")], id="unknown-run-follow",
    ),
    pytest.param(
        {"unknown": {"no-such-run"}}, _watch(run_id="no-such-run", from_now=True, follow=True),
        WatchRefused("UnknownRunError", UNKNOWN), [("check_run", "no-such-run")], id="unknown-run-follow-from-now",
    ),
    pytest.param(
        {"start_raises": SCHEMA_ERROR}, _watch(run_id=RUN_A, follow=True), WatchRefused("StoreSchemaError", str(SCHEMA_ERROR)),
        [("check_run", RUN_A), ("start",)], id="store-schema-on-start",
    ),
    pytest.param(
        {"start_raises": SCHEMA_ERROR}, _watch(all_runs=True, follow=True), WatchRefused("StoreSchemaError", str(SCHEMA_ERROR)),
        [("start",)], id="store-schema-on-start-all",
    ),
    pytest.param(
        {"start_raises": BUSY_ERROR}, _watch(project=TYPED, follow=True), WatchRefused("StoreBusyError", str(BUSY_ERROR)),
        [("start",)], id="store-busy-on-start",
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


START = WatchStart(5, "s-1")
C1, C2 = _row(6, 1, RUN_C), _row(7, 2, RUN_C)
F1, F2, F3, F5, F6 = _row(1, 1), _row(2, 2), _row(3, 3), _row(5, 4), _row(6, 5)
OLD1 = _row(1, 1, "run-old", kind="run_upsert", payload={"run_id": "run-old", "status": "cancelled"})
OLD2 = _row(2, 2, "run-old", payload={"status": "started"})


def _follow(**given: object) -> WatchEvents:
    """`_watch(**given)` with `--follow`."""
    return _watch(follow=True, **given)


def _hello(head: int = 5, store_id: str | None = "s-1", reset: bool = False) -> dict[str, object]:
    return {
        "event": "watch", "schema": 2, "am": VERSION, "head": head, "cursor_reset": reset, "store_id": store_id,
        "runs_dir": str(RUNS_DIR),
    }


def _stream(*cursors: tuple[int, int | None], run_id: str | None = None, project: Path | None = None) -> list[tuple[object, ...]]:
    """The reader's calls for one stream: `check_run` when `run_id` is given, `start`, then one `poll` per
    `(after_seq, project_id)` cursor."""
    checked: list[tuple[object, ...]] = [] if run_id is None else [("check_run", run_id)]
    return [*checked, ("start",), *(("poll", after, run_id, project, known) for after, known in cursors)]


def _idle() -> None:
    return None


def _raise(error: BaseException) -> Callable[[], None]:
    def act() -> None:
        raise error
    return act


def _drained(result: WatchResult) -> WatchResult:
    """`result` as it is, or for `WatchFollowing` the same with its lines drained into a list; a `KeyboardInterrupt`
    raised while draining ends the list with the text `"KeyboardInterrupt"`."""
    if not isinstance(result, WatchFollowing):
        return result
    lines: list[object] = []
    try:
        for line in result.lines:
            lines.append(line)
    except KeyboardInterrupt:
        lines.append("KeyboardInterrupt")
    return WatchFollowing(result.hello, lines)


@pytest.mark.parametrize("given, when, then, waits, calls", [
    pytest.param(
        {"polls": [WatchPoll(None, (A1, A2, A3))]}, _follow(run_id=RUN_A),
        WatchFollowing(_hello(), _lines(A1, A2, A3)), 1, _stream((0, None), run_id=RUN_A), id="hello-run",
    ),
    pytest.param(
        {"polls": [WatchPoll(None, ROWS)]}, _follow(all_runs=True),
        WatchFollowing(_hello(), _lines(*ROWS)), 1, _stream((0, None)), id="hello-all",
    ),
    pytest.param(
        {"polls": [WatchPoll(1, (A1, A2, A3))]}, _follow(project=TYPED),
        WatchFollowing(_hello(), _lines(A1, A2, A3)), 1, _stream((0, None), project=REPO), id="hello-project",
    ),
    pytest.param(
        {"polls": [WatchPoll(None, (A1, A2, A3))]}, _follow(run_id=RUN_A, since=1),
        WatchFollowing(_hello(), _lines(A2, A3)), 1, _stream((0, None), run_id=RUN_A), id="hello-since",
    ),
    pytest.param({}, _follow(all_runs=True, from_now=True), WatchFollowing(_hello(), []), 1, _stream(), id="hello-from-now"),
    pytest.param(
        {"start": WatchStart(1, "s-1"), "polls": [WatchPoll(None, (A1,)), WatchPoll(None, (A2,))], "actions": [_idle, _idle]},
        _follow(run_id=RUN_A),
        WatchFollowing(_hello(1), _lines(A1, A2)), 3, _stream((0, None), (1, None), (3, None), run_id=RUN_A), id="backlog-then-new",
    ),
    pytest.param(
        {"polls": [WatchPoll(None, (A1, B1)), WatchPoll(None, (A2, B2, A3))], "actions": [_idle]}, _follow(all_runs=True),
        WatchFollowing(_hello(), _lines(*ROWS)), 2, _stream((0, None), (2, None)), id="one-cursor-across-runs",
    ),
    pytest.param(
        {
            "start": WatchStart(2, "s-1"), "polls": [WatchPoll(None, (F1, F2)), WatchPoll(None, (F3,)), WatchPoll(None, (F5,))],
            "actions": [_idle, _idle, _idle],
        },
        _follow(run_id=RUN_A, since=2),
        WatchFollowing(_hello(2), _lines(F3, F5)), 4, _stream((0, None), (2, None), (3, None), (5, None), run_id=RUN_A),
        id="filtered-rows-advance-cursor",
    ),
    pytest.param(
        {"polls": [WatchPoll(None, (F1, F2, F3, F5)), WatchPoll(None, (F6,))], "actions": [_idle, _idle]},
        _follow(run_id=RUN_A, since=99),
        WatchFollowing(_hello(), []), 3, _stream((0, None), (5, None), (6, None), run_id=RUN_A), id="filtered-quiet",
    ),
    pytest.param(
        {"start": WatchStart(0, None), "polls": [WatchPoll(None, ()), WatchPoll(None, (A1, B1))], "actions": [_idle]},
        _follow(all_runs=True),
        WatchFollowing(_hello(0, None), _lines(A1, B1)), 2, _stream((0, None), (0, None)), id="database-created-later",
    ),
    pytest.param(
        {
            "start": WatchStart(0, None), "polls": [WatchPoll(None, ()), WatchPoll(1, (A1,)), WatchPoll(1, (A2,))],
            "actions": [_idle, _idle],
        },
        _follow(project=TYPED),
        WatchFollowing(_hello(0, None), _lines(A1, A2)), 3, _stream((0, None), (0, None), (1, 1), project=REPO),
        id="project-appears-later",
    ),
    pytest.param(
        {"start": WatchStart(0, None), "actions": [_idle]}, _follow(all_runs=True),
        WatchFollowing(_hello(0, None), []), 2, _stream((0, None), (0, None)), id="empty-machine",
    ),
    pytest.param(
        {"start": WatchStart(3, "s-1"), "polls": [WatchPoll(None, (B2, A3))], "actions": [_idle]},
        _follow(all_runs=True, from_now=True),
        WatchFollowing(_hello(3), _lines(B2, A3)), 2, _stream((3, None)), id="from-now-starts-at-head",
    ),
    pytest.param(
        {"start": WatchStart(3, "s-1"), "polls": [WatchPoll(None, ()), WatchPoll(None, (A3,))], "actions": [_idle, _idle]},
        _follow(run_id=RUN_A, from_now=True),
        WatchFollowing(_hello(3), _lines(A3)), 3, _stream((3, None), (3, None), run_id=RUN_A), id="from-now-skips-backlog",
    ),
    pytest.param(
        {"polls": [WatchPoll(None, (C1, C2))], "actions": [_idle]}, _follow(all_runs=True, from_now=True),
        WatchFollowing(_hello(), _lines(C1, C2)), 2, _stream((5, None)), id="all-from-now-runs-created-later",
    ),
    pytest.param(
        {"start": WatchStart(0, None), "polls": [WatchPoll(None, (A1, B1))], "actions": [_idle]},
        _follow(all_runs=True, from_now=True),
        WatchFollowing(_hello(0, None), _lines(A1, B1)), 2, _stream((0, None)), id="from-now-empty-machine",
    ),
    pytest.param(
        {"polls": [WatchPoll(None, (A2, A3))], "actions": [_idle]}, _follow(run_id=RUN_A, since_seq=1),
        WatchFollowing(_hello(), _lines(A2, A3)), 2, _stream((1, None), (5, None), run_id=RUN_A), id="since-seq-resumes-run",
    ),
    pytest.param(
        {"polls": [WatchPoll(None, (A2, B2, A3))], "actions": [_idle]}, _follow(all_runs=True, since_seq=2),
        WatchFollowing(_hello(), _lines(A2, B2, A3)), 2, _stream((2, None), (5, None)), id="since-seq-resumes-all",
    ),
    pytest.param(
        {"polls": [WatchPoll(1, (A2, A3))], "actions": [_idle]}, _follow(project=TYPED, since_seq=2),
        WatchFollowing(_hello(), _lines(A2, A3)), 2, _stream((2, None), (5, 1), project=REPO), id="since-seq-resumes-project",
    ),
    pytest.param(
        {}, _follow(all_runs=True, since_seq=5), WatchFollowing(_hello(), []), 1, _stream((5, None)),
        id="since-seq-at-head-no-reset",
    ),
    pytest.param(
        {"polls": [WatchPoll(None, (C1,))]}, _follow(all_runs=True, since_seq=9),
        WatchFollowing(_hello(reset=True), _lines(C1)), 1, _stream((5, None)), id="since-seq-above-head-resets",
    ),
    pytest.param(
        {"polls": [WatchPoll(None, (C1, C2))]}, _follow(run_id=RUN_C, since=1, since_seq=9),
        WatchFollowing(_hello(reset=True), _lines(C2)), 1, _stream((5, None), run_id=RUN_C), id="reset-keeps-filters",
    ),
    pytest.param(
        {"polls": [WatchPoll(1, (C1,))]}, _follow(project=TYPED, since_seq=9),
        WatchFollowing(_hello(reset=True), _lines(C1)), 1, _stream((5, None), project=REPO), id="reset-keeps-project",
    ),
    pytest.param(
        {"start": WatchStart(2, "s-2")}, _follow(all_runs=True, since_seq=2),
        WatchFollowing(_hello(2, "s-2"), []), 1, _stream((2, None)), id="store-id-tells-replaced-database",
    ),
    pytest.param(
        {"polls": [WatchPoll(None, (B1, A2, B2, A3))]}, _follow(all_runs=True, since=2, since_seq=1),
        WatchFollowing(_hello(), _lines(A3)), 1, _stream((1, None)), id="since-and-since-seq-both-filter",
    ),
    pytest.param(
        {"polls": [WatchPoll(None, ()), WatchPoll(1, (C1,))], "actions": [_idle]}, _follow(project=TYPED, since_seq=3),
        WatchFollowing(_hello(), _lines(C1)), 2, _stream((3, None), (3, None), project=REPO), id="since-seq-project-created-later",
    ),
    pytest.param(
        {"start": WatchStart(2, "s-1"), "polls": [WatchPoll(None, (OLD1, OLD2))]}, _follow(run_id="run-old"),
        WatchFollowing(_hello(2), _lines(OLD1, OLD2)), 1, _stream((0, None), run_id="run-old"), id="legacy-cancelled-unchanged",
    ),
    pytest.param(
        {
            "start": WatchStart(2, "s-1"), "polls": [WatchPoll(None, (A1, B1)), WatchPoll(None, (A2,)), DECODE_ERROR],
            "actions": [_idle, _idle],
        },
        _follow(all_runs=True),
        WatchFollowing(_hello(2), [*_lines(A1, B1, A2), WatchBroken("ValueError", str(DECODE_ERROR))]), 2,
        _stream((0, None), (2, None), (3, None)), id="mid-stream-error",
    ),
    pytest.param(
        {"polls": [WatchPoll(None, (A1, BAD, A2))]}, _follow(run_id=RUN_A),
        WatchFollowing(_hello(), [_line(A1), WatchBroken("ValidationError", str(INVALID))]), 0,
        _stream((0, None), run_id=RUN_A), id="validation-mid-poll",
    ),
    pytest.param(
        {"polls": [WatchPoll(None, (A1,)), BUSY_ERROR], "actions": [_idle]}, _follow(all_runs=True),
        WatchFollowing(_hello(), [_line(A1), WatchBroken("StoreBusyError", str(BUSY_ERROR))]), 1,
        _stream((0, None), (1, None)), id="busy-mid-stream",
    ),
    pytest.param(
        {"polls": [WatchPoll(None, (A1, B1))], "actions": [_raise(KeyboardInterrupt())]}, _follow(all_runs=True),
        WatchFollowing(_hello(), [*_lines(A1, B1), "KeyboardInterrupt"]), 1, _stream((0, None)), id="ctrl-c-in-a-wait",
    ),
])
def test_watch_follows(given, when, then, waits, calls):
    reader = FakeWatchReader(given.get("start", START), polls=given.get("polls", ()), projects=PROJECTS)
    polls = FakePolls(*given.get("actions", ()))
    result = controller(watch_reader=reader, watch_polls=polls, folders=FOLDERS).watch(when)
    assert (_drained(result), polls.waits, reader.calls) == (then, waits, calls)


def test_nothing_of_the_stream_runs_until_it_is_iterated():
    reader = FakeWatchReader(START, polls=[WatchPoll(None, (A1,))])
    polls = FakePolls(_idle)
    result = controller(watch_reader=reader, watch_polls=polls, folders=FOLDERS).watch(_follow(all_runs=True))
    assert (type(result), reader.calls, polls.waits) == (WatchFollowing, [("start",)], 0)


def test_an_error_the_controller_does_not_handle_ends_the_stream_unchanged():
    reader = FakeWatchReader(START, polls=[WatchPoll(None, (A1,)), RuntimeError("boom")])
    result = controller(watch_reader=reader, watch_polls=FakePolls(_idle), folders=FOLDERS).watch(_follow(all_runs=True))
    lines = iter(result.lines)
    assert next(lines) == _line(A1)
    with pytest.raises(RuntimeError, match="boom"):
        next(lines)
