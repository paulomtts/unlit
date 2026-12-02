from pathlib import Path

import pytest

from unlit.modules.runstore.application.logic.watch import check_watch_request, start_cursor, watch_hello, watch_lines
from unlit.modules.runstore.domain.errors import CliError
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.watch_read import WatchStart

HERE = Path(".")
TS = "2026-10-07T12:00:00Z"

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


def _request(**given: object) -> dict[str, object]:
    """`check_watch_request`'s arguments, nothing given, with `given` replacing any of them."""
    return {
        "run_id": None, "all_runs": False, "project": None, "since": None, "since_seq": None, "from_now": False,
        "follow": False, **given,
    }


@pytest.mark.parametrize("request_, message", [
    pytest.param(_request(run_id="no-such-run", project=HERE), WITH_RUN, id="run-project"),
    pytest.param(_request(run_id="no-such-run", project=HERE, all_runs=True), WITH_RUN, id="run-project-all"),
    pytest.param(_request(run_id="no-such-run", project=HERE, since=-1), WITH_RUN, id="run-project-since-negative"),
    pytest.param(_request(project=HERE, all_runs=True), WITH_ALL, id="project-all"),
    pytest.param(_request(project=HERE, all_runs=True, follow=True), WITH_ALL, id="project-all-projects"),
    pytest.param(_request(project=HERE, all_runs=True, since=-1), WITH_ALL, id="project-all-since-negative"),
    pytest.param(_request(run_id="run-a", all_runs=True, follow=True), EXACTLY_ONE, id="run-all-projects"),
    pytest.param(_request(run_id="run-a", all_runs=True), EXACTLY_ONE, id="run-all"),
    pytest.param(_request(), EXACTLY_ONE, id="nothing"),
    pytest.param(_request(since=-1), EXACTLY_ONE, id="since-negative-alone"),
    pytest.param(_request(since=3), EXACTLY_ONE, id="since-alone"),
    pytest.param(_request(run_id="run-a", since=-1), SINCE_NEGATIVE, id="since-negative"),
    pytest.param(_request(run_id="run-a", since_seq=-1), SINCE_SEQ_NEGATIVE, id="since-seq-negative"),
    pytest.param(_request(all_runs=True, since=-1, since_seq=-1), SINCE_NEGATIVE, id="since-before-since-seq"),
    pytest.param(
        _request(all_runs=True, since_seq=-1, from_now=True, follow=True), SINCE_SEQ_NEGATIVE, id="since-seq-before-from-now",
    ),
    pytest.param(
        _request(all_runs=True, from_now=True, follow=True, since=1, since_seq=1), FROM_NOW_SINCE,
        id="from-now-since-before-since-seq",
    ),
    pytest.param(_request(all_runs=True, from_now=True, since_seq=1), FROM_NOW_SINCE_SEQ, id="from-now-since-seq-before-no-follow"),
    pytest.param(_request(run_id="run-a", all_runs=True, since_seq=-1), EXACTLY_ONE, id="form-first"),
    pytest.param(_request(run_id="run-a", from_now=True, follow=True, since=0), FROM_NOW_SINCE, id="from-now-since-0"),
    pytest.param(_request(run_id="run-a", from_now=True, follow=True, since=2), FROM_NOW_SINCE, id="from-now-since-2"),
    pytest.param(_request(run_id="run-a", from_now=True, since=2), FROM_NOW_SINCE, id="from-now-since-and-no-follow"),
    pytest.param(_request(run_id="run-a", from_now=True), NEEDS_FOLLOW, id="from-now-without-follow"),
    pytest.param(_request(all_runs=True, from_now=True), NEEDS_FOLLOW, id="from-now-without-follow-all"),
    pytest.param(_request(project=HERE, from_now=True), NEEDS_FOLLOW, id="from-now-without-follow-project"),
    pytest.param(_request(all_runs=True, from_now=True, follow=True, since_seq=0), FROM_NOW_SINCE_SEQ, id="from-now-since-seq-0"),
    pytest.param(_request(all_runs=True, from_now=True, follow=True, since_seq=2), FROM_NOW_SINCE_SEQ, id="from-now-since-seq-2"),
])
def test_check_watch_request_refuses_in_am_s_order(request_, message):
    with pytest.raises(CliError) as caught:
        check_watch_request(**request_)
    assert str(caught.value) == message


@pytest.mark.parametrize("request_", [
    pytest.param(_request(run_id="run-a", since=0), id="since-zero-without-from-now"),
    pytest.param(_request(run_id="run-a", since_seq=0), id="since-seq-zero"),
    pytest.param(_request(run_id="run-a"), id="run-alone"),
    pytest.param(_request(all_runs=True), id="all-alone"),
    pytest.param(_request(project=HERE), id="project-alone"),
    pytest.param(_request(run_id=""), id="empty-run-id"),
    pytest.param(_request(all_runs=True, from_now=True, follow=True), id="from-now-with-follow"),
    pytest.param(_request(project=HERE, since=2, since_seq=7, follow=True), id="project-since-since-seq-follow"),
])
def test_check_watch_request_accepts(request_):
    assert check_watch_request(**request_) is None


@pytest.mark.parametrize("head, from_now, since_seq, expected", [
    pytest.param(5, False, None, (0, False), id="no-since-seq"),
    pytest.param(5, False, 0, (0, False), id="since-seq-zero"),
    pytest.param(5, False, 3, (3, False), id="since-seq-below-head"),
    pytest.param(5, False, 5, (5, False), id="since-seq-at-head"),
    pytest.param(5, False, 9, (5, True), id="since-seq-above-head"),
    pytest.param(5, True, None, (5, False), id="from-now"),
    pytest.param(0, True, None, (0, False), id="empty-machine-from-now"),
    pytest.param(0, False, 3, (0, True), id="empty-machine-since-seq-above"),
])
def test_start_cursor(head, from_now, since_seq, expected):
    assert start_cursor(head, from_now, since_seq) == expected


@pytest.mark.parametrize("start, reset, expected", [
    pytest.param(
        WatchStart(7, "abc"), True,
        {
            "event": "watch", "schema": 2, "am": "1.2.3", "head": 7, "cursor_reset": True, "store_id": "abc",
            "runs_dir": "/d/unlit/runs",
        },
        id="recorded",
    ),
    pytest.param(
        WatchStart(0, None), False,
        {
            "event": "watch", "schema": 2, "am": "1.2.3", "head": 0, "cursor_reset": False, "store_id": None,
            "runs_dir": "/d/unlit/runs",
        },
        id="no-database-keeps-store-id-none",
    ),
])
def test_watch_hello_is_schema_2(start, reset, expected):
    hello = watch_hello("1.2.3", start, reset, Path("/d/unlit/runs"))
    assert hello == expected
    assert (type(hello["schema"]), type(hello["head"]), list(hello)) == (
        int, int, ["event", "schema", "am", "head", "cursor_reset", "store_id", "runs_dir"],
    )


def _row(seq: int, run_seq: int, run_id: str, kind: str = "phase_upsert", payload: dict[str, object] | None = None) -> EventRow:
    return EventRow(
        seq=seq, project_id=1, run_id=run_id, run_seq=run_seq, ts=TS, kind=kind, story_id=None, card_id=None, phase=None,
        attempt=None, schema=1, payload={} if payload is None else payload, source="live",
    )


def _line(row: EventRow) -> dict[str, object]:
    """`row`'s line written out: the journal line's keys in order, then `gseq`."""
    return {
        "seq": row.run_seq, "ts": TS, "run_id": row.run_id, "event": row.kind, "story": None, "card": None, "phase": None,
        "attempt": None, "payload": row.payload, "gseq": row.seq,
    }


A1, B1, A2, B2, A3 = _row(1, 1, "run-a"), _row(2, 1, "run-b"), _row(3, 2, "run-a"), _row(4, 2, "run-b"), _row(5, 3, "run-a")
OLD = _row(9, 1, "run-old", "run_upsert", {"run_id": "run-old", "status": "cancelled"})


@pytest.mark.parametrize("rows, since, expected", [
    pytest.param((A1, B1, A2, B2, A3), 0, [_line(A1), _line(B1), _line(A2), _line(B2), _line(A3)], id="since-zero-keeps-every-row"),
    pytest.param((A1, B1, A2, B2, A3), 1, [_line(A2), _line(B2), _line(A3)], id="since-filters-each-runs-own-seq"),
    pytest.param((A3, A1), 0, [_line(A3), _line(A1)], id="the-given-order"),
    pytest.param((A1, A2), 9, [], id="since-above-every-seq"),
    pytest.param((OLD,), 0, [_line(OLD)], id="legacy-cancelled-unchanged"),
    pytest.param((), 0, [], id="no-row"),
])
def test_watch_lines(rows, since, expected):
    assert watch_lines(rows, since) == expected


def test_a_lines_keys_are_the_journal_lines_then_gseq():
    assert list(watch_lines((A1,), 0)[0]) == ["seq", "ts", "run_id", "event", "story", "card", "phase", "attempt", "payload", "gseq"]


def test_watch_lines_raise_for_a_row_the_journal_line_refuses():
    with pytest.raises(ValueError, match="validation error"):
        watch_lines((A1, _row(6, 4, "run-a", "no_such_kind")), 0)
