"""Use case: read one run's, every run's or one repository's events, once or as a stream."""
import importlib.metadata
import json
import sqlite3
from collections.abc import Callable
from pathlib import Path

import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.fakes.fake_polls import FakePolls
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
from unlit.modules.runstore.application.controller import RunstoreController
from unlit.modules.runstore.contract import (
    Applied,
    EventsShown,
    HoldRun,
    Recorded,
    RecordNotice,
    RecordRun,
    RecordStory,
    ReleaseRun,
    RunHeld,
    ShowEvents,
    WatchBroken,
    WatchEvents,
    WatchFollowing,
    WatchRefused,
    WatchResult,
    WatchShown,
)
from unlit.modules.runstore.domain.event_row import EventRow

VERSION = importlib.metadata.version("unlit")
RUNS_DIR = UNLIT / "runs"
OTHER = SANDBOX / "other"
TYPED = Path("~/repo")
A_FILE = SANDBOX / "notes.txt"
STORY_1 = {"card_id": "s-1", "title": "Story", "level": 0}
STORY_2 = {"card_id": "s-2", "title": "Story 2", "level": 0}
SEED_A = RecordedRunSeed("run-a", stories=(STORY_1,))
SEED_B = RecordedRunSeed("run-b", repository=OTHER, stories=(STORY_1,))
SEED_C = RecordedRunSeed("run-c")
SEED_D = RecordedRunSeed("run-d", repository=OTHER)
LEGACY = {"id": "run-old", "status": "cancelled"}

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
UNKNOWN_EMPTY = "run '' is not in the projection (`unlit runs --all-projects` lists the ones that are)"
DECODE_TEXT = str(json.JSONDecodeError("Expecting value", "not json", 0))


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


def _watch(**given: object) -> WatchEvents:
    """`watch` with nothing given, with `given` replacing any field."""
    fields = {
        "run_id": None, "all_runs": False, "project": None, "since": None, "follow": False, "since_seq": None,
        "from_now": False, **given,
    }
    return WatchEvents(**fields)


def _follow(**given: object) -> WatchEvents:
    """`_watch(**given)` with `--follow`."""
    return _watch(follow=True, **given)


STORE_ID = "the store id RUNS_DB's meta row held when watch was called"
"""Stands for the store id the hello reports, wherever that is the one `_store_id` read before the watch."""


def _hello(head: int, store_id: str | None = STORE_ID, reset: bool = False) -> dict[str, object]:
    return {
        "event": "watch", "schema": 2, "am": VERSION, "head": head, "cursor_reset": reset, "store_id": store_id,
        "runs_dir": str(RUNS_DIR),
    }


def _ids(gseqs: range, run_id: str, seqs: range) -> list[tuple[int, str, int]]:
    return [(gseq, run_id, seq) for gseq, seq in zip(gseqs, seqs, strict=True)]


A_1_3 = _ids(range(1, 4), "run-a", range(1, 4))
B_4_6 = _ids(range(4, 7), "run-b", range(1, 4))
ALL = [*A_1_3, *B_4_6]
A_MORE_7_9 = _ids(range(7, 10), "run-a", range(4, 7))
B_MORE_10_12 = _ids(range(10, 13), "run-b", range(4, 7))
C_7_8 = _ids(range(7, 9), "run-c", range(1, 3))


def _store_id() -> str | None:
    """`RUNS_DB`'s store id as its `meta` row holds it; `None` with no `RUNS_DB`."""
    if not RUNS_DB.exists():
        return None
    connection = sqlite3.connect(RUNS_DB)
    try:
        return connection.execute("SELECT value FROM meta WHERE key = 'store_id'").fetchone()[0]
    finally:
        connection.close()


def _key(line: object, runstore: RunstoreController) -> object:
    """`(gseq, run_id, seq)` of `line` when it is exactly the one line `runstore`'s `events` reads for its run from just
    below its `gseq`; `line` itself otherwise."""
    if not isinstance(line, dict):
        return line
    read = runstore.events(ShowEvents(str(line["run_id"]), False, None, int(line["gseq"]) - 1, 1, None, None))
    if isinstance(read, EventsShown) and read.data["events"] == [line]:
        return (line["gseq"], line["run_id"], line["seq"])
    return line


def _placed(result: WatchResult, store_id: str | None, runstore: RunstoreController) -> WatchResult:
    """`result` with each of its lines `_key`ed over `runstore`. A `WatchFollowing`'s lines are drained first (a `KeyboardInterrupt`
    raised while draining ends them with the text `"KeyboardInterrupt"`), and its hello's `store_id` stands as
    `STORE_ID` when it is `store_id` and not `None`. A refusal is left as it is."""
    if isinstance(result, WatchShown):
        return WatchShown({**result.data, "events": [_key(line, runstore) for line in result.data["events"]]})
    if not isinstance(result, WatchFollowing):
        return result
    lines: list[object] = []
    try:
        for line in result.lines:
            lines.append(line)
    except KeyboardInterrupt:
        lines.append("KeyboardInterrupt")
    hello = dict(result.hello)
    if store_id is not None and hello["store_id"] == store_id:
        hello["store_id"] = STORE_ID
    return WatchFollowing(hello, [_key(line, runstore) for line in lines])


def _nothing() -> None:
    return None


def _a_b() -> None:
    wired(runs=(SEED_A, SEED_B))


def _c_then_a_b() -> None:
    wired(runs=(SEED_C, SEED_A, SEED_B))


def _a_file() -> None:
    _a_b()
    A_FILE.write_text("not a folder")


def _not_json() -> None:
    wired(runs=(SEED_A,))
    bad_event("run-a", payload="not json")


def _no_such_kind() -> None:
    wired(runs=(SEED_A,))
    bad_event("run-a", kind="no_such_kind")


GOVERNOR = {"class": "gate", "old": None, "new": 2, "reason": "start"}


def _a_noticed() -> None:
    """`run-a` recorded, then held again and a `governor_limit` notice recorded into it: its line 4 is the new
    `lease_acquired`, its line 5 the notice."""
    program = wired(runs=(SEED_A,))
    held = program.runstore.hold_run(HoldRun(REPO, "run-a"))
    assert isinstance(held, RunHeld), held
    try:
        assert program.runstore.record_notice(RecordNotice("governor_limit", GOVERNOR)) == Recorded()
    finally:
        program.runstore.release_run(ReleaseRun(held.token))


@pytest.mark.parametrize("given, when, then", [
    pytest.param(_a_b, _watch(run_id="run-a"), WatchShown({"events": A_1_3}), id="run"),
    pytest.param(
        _a_noticed, _watch(run_id="run-a"), WatchShown({"events": _ids(range(1, 6), "run-a", range(1, 6))}),
        id="a notice is a line of the stream",
    ),
    pytest.param(_a_b, _watch(all_runs=True), WatchShown({"events": ALL}), id="all"),
    pytest.param(_a_b, _watch(project=TYPED), WatchShown({"events": A_1_3}), id="project-located"),
    pytest.param(_a_file, _watch(project=Path("notes.txt")), WatchShown({"events": []}), id="project-not-a-folder-still-read"),
    pytest.param(_a_b, _watch(all_runs=True, since=1), WatchShown({"events": [*A_1_3[1:], *B_4_6[1:]]}), id="since"),
    pytest.param(_a_b, _watch(all_runs=True, since=0), WatchShown({"events": ALL}), id="since-zero"),
    pytest.param(_a_b, _watch(all_runs=True, since_seq=3), WatchShown({"events": B_4_6}), id="since-seq"),
    pytest.param(_a_b, _watch(all_runs=True, since_seq=0), WatchShown({"events": ALL}), id="since-seq-zero"),
    pytest.param(
        _a_b, _watch(all_runs=True, since=2, since_seq=1), WatchShown({"events": [A_1_3[2], B_4_6[2]]}),
        id="since-and-since-seq",
    ),
    pytest.param(_a_b, _watch(run_id="run-b"), WatchShown({"events": B_4_6}), id="no-hello-fields"),
    pytest.param(_c_then_a_b, _watch(run_id="run-c", since_seq=2), WatchShown({"events": []}), id="empty"),
    pytest.param(_a_b, _watch(run_id=""), WatchRefused("UnknownRunError", UNKNOWN_EMPTY), id="empty-run-id-is-a-run-id"),
    pytest.param(_nothing, _watch(run_id="run-a", project=TYPED), WatchRefused("CliError", WITH_RUN), id="project-with-run"),
    pytest.param(_nothing, _watch(all_runs=True, project=TYPED), WatchRefused("CliError", WITH_ALL), id="project-with-all"),
    pytest.param(_nothing, _watch(), WatchRefused("CliError", EXACTLY_ONE), id="exactly-one-nothing"),
    pytest.param(
        _nothing, _watch(run_id="run-a", all_runs=True), WatchRefused("CliError", EXACTLY_ONE), id="exactly-one-run-and-all",
    ),
    pytest.param(_nothing, _watch(run_id="run-a", since=-1), WatchRefused("CliError", SINCE_NEGATIVE), id="since-negative"),
    pytest.param(
        _nothing, _watch(run_id="run-a", since_seq=-1), WatchRefused("CliError", SINCE_SEQ_NEGATIVE), id="since-seq-negative",
    ),
    pytest.param(
        _nothing, _watch(run_id="run-a", from_now=True, since=0), WatchRefused("CliError", FROM_NOW_SINCE),
        id="from-now-with-since",
    ),
    pytest.param(
        _nothing, _watch(all_runs=True, from_now=True, since_seq=0), WatchRefused("CliError", FROM_NOW_SINCE_SEQ),
        id="from-now-with-since-seq",
    ),
    pytest.param(
        _nothing, _watch(project=TYPED, from_now=True), WatchRefused("CliError", NEEDS_FOLLOW), id="from-now-without-follow",
    ),
    pytest.param(_a_b, _watch(run_id="no-such-run"), WatchRefused("UnknownRunError", UNKNOWN), id="unknown-run"),
    pytest.param(newer_store, _watch(all_runs=True), WatchRefused("StoreSchemaError", NEWER_REFUSAL), id="store-schema"),
    pytest.param(_not_json, _watch(all_runs=True), WatchRefused("JSONDecodeError", DECODE_TEXT), id="validation"),
    pytest.param(
        _no_such_kind, _watch(run_id="run-a"), WatchRefused("ValidationError", str(INVALID)), id="journal-line-refused",
    ),
    pytest.param(
        _nothing, _watch(run_id="run-a", project=TYPED, follow=True), WatchRefused("CliError", WITH_RUN),
        id="project-with-run-follow",
    ),
    pytest.param(
        _nothing, _watch(all_runs=True, project=TYPED, follow=True), WatchRefused("CliError", WITH_ALL),
        id="project-with-all-follow",
    ),
    pytest.param(_nothing, _watch(follow=True), WatchRefused("CliError", EXACTLY_ONE), id="exactly-one-follow"),
    pytest.param(
        _nothing, _watch(run_id="run-a", since=-1, follow=True), WatchRefused("CliError", SINCE_NEGATIVE),
        id="since-negative-follow",
    ),
    pytest.param(
        _nothing, _watch(run_id="run-a", since_seq=-1, follow=True), WatchRefused("CliError", SINCE_SEQ_NEGATIVE),
        id="since-seq-negative-follow",
    ),
    pytest.param(
        _nothing, _watch(run_id="run-a", from_now=True, since=0, follow=True), WatchRefused("CliError", FROM_NOW_SINCE),
        id="from-now-with-since-follow",
    ),
    pytest.param(
        _nothing, _watch(all_runs=True, from_now=True, since_seq=0, follow=True), WatchRefused("CliError", FROM_NOW_SINCE_SEQ),
        id="from-now-with-since-seq-follow",
    ),
    pytest.param(
        _a_b, _watch(run_id="no-such-run", follow=True), WatchRefused("UnknownRunError", UNKNOWN), id="unknown-run-follow",
    ),
    pytest.param(
        _a_b, _watch(run_id="no-such-run", from_now=True, follow=True), WatchRefused("UnknownRunError", UNKNOWN),
        id="unknown-run-follow-from-now",
    ),
    pytest.param(
        newer_store, _watch(run_id="run-a", follow=True), WatchRefused("StoreSchemaError", NEWER_REFUSAL),
        id="store-schema-on-start",
    ),
    pytest.param(
        newer_store, _watch(all_runs=True, follow=True), WatchRefused("StoreSchemaError", NEWER_REFUSAL),
        id="store-schema-on-start-all",
    ),
])
def test_watch(given, when, then, monkeypatch):
    """`given` writes the store; a shown line stands as its `(gseq, run_id, seq)` when it is the line `events` reads
    for its run at its gseq. `~` is `SANDBOX`, so `~/repo` is `REPO`, and the working folder is `SANDBOX`."""
    monkeypatch.setenv("HOME", str(SANDBOX))
    monkeypatch.chdir(SANDBOX)
    given()
    runstore = controller()
    assert _placed(runstore.watch(when), None, runstore) == then


def test_a_notice_is_streamed_with_its_kind_and_payload(monkeypatch):
    monkeypatch.setenv("HOME", str(SANDBOX))
    _a_noticed()
    shown = controller().watch(_watch(run_id="run-a"))
    assert isinstance(shown, WatchShown), shown
    last = shown.data["events"][-1]
    assert (last["event"], last["payload"], last["seq"]) == ("governor_limit", GOVERNOR, 5)


def test_an_error_the_controller_does_not_handle_propagates():
    runstore = controller()
    UNLIT.mkdir(parents=True, exist_ok=True)
    RUNS_DB.write_bytes(b"not a database" * 100)
    with pytest.raises(sqlite3.DatabaseError, match="not a database"):
        runstore.watch(_watch(all_runs=True))


def _drop_database() -> None:
    """Remove `RUNS_DB` with its `-wal` and `-shm` files."""
    for path in (RUNS_DB, RUNS_DB.with_name("runs.db-wal"), RUNS_DB.with_name("runs.db-shm")):
        path.unlink(missing_ok=True)


def _record_through(runstore: RunstoreController, seed: RecordedRunSeed) -> None:
    """Hold `seed`'s run through `runstore`, record its row and its stories, and release it."""
    held = runstore.hold_run(HoldRun(seed.repository, seed.id))
    assert isinstance(held, RunHeld), held
    assert isinstance(runstore.record_run(RecordRun(seed.run_row())), Recorded)
    for story in seed.stories:
        assert isinstance(runstore.record_story(RecordStory(story)), Recorded)
    assert runstore.release_run(ReleaseRun(held.token)) == Applied()


def record(*seeds: RecordedRunSeed) -> Callable[[], None]:
    """A step that records `seeds` through another program over the same data folder."""
    def act() -> None:
        wired(runs=seeds)
    return act


def more(run_id: str, repository: Path = REPO) -> Callable[[], None]:
    """A step in which another program holds the recorded run `run_id` again and appends its `lease_acquired`, its
    `run_upsert` and the `story_upsert` of `STORY_2`."""
    return record(RecordedRunSeed(run_id, repository=repository, stories=(STORY_2,)))


def _both_more() -> None:
    more("run-a")()
    more("run-b", OTHER)()


def _idle() -> None:
    return None


def _raise(error: BaseException) -> Callable[[], None]:
    def act() -> None:
        raise error
    return act


def _bad_payload() -> None:
    bad_event("run-a", payload="not json")


def _bad_kind_then_more() -> None:
    _no_such_kind()
    more("run-a")()


def _legacy_cancelled() -> None:
    wired(runs=(RecordedRunSeed("run-old"),))
    bad_event("run-old", payload=json.dumps(LEGACY))
    read = controller().events(ShowEvents("run-old", False, None, None, None, None, None))
    assert isinstance(read, EventsShown) and read.data["events"][-1]["payload"] == LEGACY, read


def _replaced_database() -> None:
    wired(runs=(SEED_A, SEED_B))
    old = _store_id()
    _drop_database()
    program = wired()
    program.fakes.ids.new()
    _record_through(program.runstore, SEED_A)
    assert _store_id() not in (old, None)


@pytest.mark.parametrize("given, actions, after_start, when, then, waits", [
    pytest.param(_a_b, (), _idle, _follow(run_id="run-a"), WatchFollowing(_hello(6), A_1_3), 1, id="hello-run"),
    pytest.param(_a_b, (), _idle, _follow(all_runs=True), WatchFollowing(_hello(6), ALL), 1, id="hello-all"),
    pytest.param(_a_b, (), _idle, _follow(project=TYPED), WatchFollowing(_hello(6), A_1_3), 1, id="hello-project"),
    pytest.param(
        _a_b, (), _idle, _follow(run_id="run-a", since=1), WatchFollowing(_hello(6), A_1_3[1:]), 1, id="hello-since",
    ),
    pytest.param(_a_b, (), _idle, _follow(all_runs=True, from_now=True), WatchFollowing(_hello(6), []), 1, id="hello-from-now"),
    pytest.param(
        record(SEED_A), (more("run-a"), _idle), _idle, _follow(run_id="run-a"),
        WatchFollowing(_hello(3), [*A_1_3, *_ids(range(4, 7), "run-a", range(4, 7))]), 3, id="backlog-then-new",
    ),
    pytest.param(
        _a_b, (_both_more,), _idle, _follow(all_runs=True), WatchFollowing(_hello(6), [*ALL, *A_MORE_7_9, *B_MORE_10_12]), 2,
        id="one-cursor-across-runs",
    ),
    pytest.param(
        record(SEED_A), (more("run-a"), _idle, _idle), _idle, _follow(run_id="run-a", since=2),
        WatchFollowing(_hello(3), [A_1_3[2], *_ids(range(4, 7), "run-a", range(4, 7))]), 4, id="filtered-rows-advance-cursor",
    ),
    pytest.param(
        record(SEED_A), (more("run-a"), _idle), _idle, _follow(run_id="run-a", since=99), WatchFollowing(_hello(3), []), 3,
        id="filtered-quiet",
    ),
    pytest.param(
        _nothing, (record(SEED_A, SEED_B),), _idle, _follow(all_runs=True), WatchFollowing(_hello(0, None), ALL), 2,
        id="database-created-later",
    ),
    pytest.param(
        _nothing, (record(SEED_A), more("run-a")), _idle, _follow(project=TYPED),
        WatchFollowing(_hello(0, None), [*A_1_3, *_ids(range(4, 7), "run-a", range(4, 7))]), 3, id="project-appears-later",
    ),
    pytest.param(_nothing, (_idle,), _idle, _follow(all_runs=True), WatchFollowing(_hello(0, None), []), 2, id="empty-machine"),
    pytest.param(
        _a_b, (_both_more,), _idle, _follow(all_runs=True, from_now=True),
        WatchFollowing(_hello(6), [*A_MORE_7_9, *B_MORE_10_12]), 2, id="from-now-starts-at-head",
    ),
    pytest.param(
        record(SEED_A), (_idle, more("run-a")), _idle, _follow(run_id="run-a", from_now=True),
        WatchFollowing(_hello(3), _ids(range(4, 7), "run-a", range(4, 7))), 3, id="from-now-skips-backlog",
    ),
    pytest.param(
        _a_b, (record(SEED_C),), _idle, _follow(all_runs=True, from_now=True), WatchFollowing(_hello(6), C_7_8), 2,
        id="all-from-now-runs-created-later",
    ),
    pytest.param(
        _nothing, (record(SEED_A, SEED_B),), _idle, _follow(all_runs=True, from_now=True),
        WatchFollowing(_hello(0, None), ALL), 2, id="from-now-empty-machine",
    ),
    pytest.param(
        _a_b, (more("run-a"),), _idle, _follow(run_id="run-a", since_seq=1),
        WatchFollowing(_hello(6), [*A_1_3[1:], *A_MORE_7_9]), 2, id="since-seq-resumes-run",
    ),
    pytest.param(
        _a_b, (more("run-a"),), _idle, _follow(all_runs=True, since_seq=2),
        WatchFollowing(_hello(6), [*ALL[2:], *A_MORE_7_9]), 2, id="since-seq-resumes-all",
    ),
    pytest.param(
        _a_b, (more("run-a"),), _idle, _follow(project=TYPED, since_seq=2),
        WatchFollowing(_hello(6), [A_1_3[2], *A_MORE_7_9]), 2, id="since-seq-resumes-project",
    ),
    pytest.param(
        _a_b, (), _idle, _follow(all_runs=True, since_seq=6), WatchFollowing(_hello(6), []), 1,
        id="since-seq-at-head-no-reset",
    ),
    pytest.param(
        _a_b, (), record(SEED_C), _follow(all_runs=True, since_seq=9), WatchFollowing(_hello(6, reset=True), C_7_8), 1,
        id="since-seq-above-head-resets",
    ),
    pytest.param(
        _c_then_a_b, (), more("run-c"), _follow(run_id="run-c", since=3, since_seq=99),
        WatchFollowing(_hello(8, reset=True), _ids(range(10, 12), "run-c", range(4, 6))), 1, id="reset-keeps-filters",
    ),
    pytest.param(
        _a_b, (), record(SEED_C, SEED_D), _follow(project=TYPED, since_seq=99), WatchFollowing(_hello(6, reset=True), C_7_8),
        1, id="reset-keeps-project",
    ),
    pytest.param(
        _replaced_database, (), _idle, _follow(all_runs=True, since_seq=2), WatchFollowing(_hello(3), [A_1_3[2]]), 1,
        id="store-id-tells-replaced-database",
    ),
    pytest.param(
        _a_b, (), _idle, _follow(all_runs=True, since=2, since_seq=1), WatchFollowing(_hello(6), [A_1_3[2], B_4_6[2]]), 1,
        id="since-and-since-seq-both-filter",
    ),
    pytest.param(
        record(SEED_B), (record(SEED_A),), _idle, _follow(project=TYPED, since_seq=3),
        WatchFollowing(_hello(3), _ids(range(4, 7), "run-a", range(1, 4))), 2, id="since-seq-project-created-later",
    ),
    pytest.param(
        _legacy_cancelled, (), _idle, _follow(run_id="run-old"),
        WatchFollowing(_hello(3), _ids(range(1, 4), "run-old", range(1, 4))), 1, id="legacy-cancelled-unchanged",
    ),
    pytest.param(
        _a_b, (more("run-a"), _bad_payload), _idle, _follow(all_runs=True),
        WatchFollowing(_hello(6), [*ALL, *A_MORE_7_9, WatchBroken("JSONDecodeError", DECODE_TEXT)]), 2,
        id="mid-stream-error",
    ),
    pytest.param(
        _bad_kind_then_more, (), _idle, _follow(run_id="run-a"),
        WatchFollowing(_hello(7), [*A_1_3, WatchBroken("ValidationError", str(INVALID))]), 0, id="validation-mid-poll",
    ),
    pytest.param(
        _a_b, (_raise(KeyboardInterrupt()),), _idle, _follow(all_runs=True),
        WatchFollowing(_hello(6), [*ALL, "KeyboardInterrupt"]), 1, id="ctrl-c-in-a-wait",
    ),
])
def test_watch_follows(given, actions, after_start, when, then, waits, monkeypatch):
    """`given` writes the store before the watching program is wired; `actions` run in its waits, `after_start` once
    `watch` has answered and before the stream is drained. A streamed line stands as its `(gseq, run_id, seq)` when it
    is the line `events` reads for its run at its gseq, and the hello's store id as `STORE_ID` when it is the one
    `RUNS_DB` held before the watch. `~` is `SANDBOX`, so `~/repo` is `REPO`."""
    monkeypatch.setenv("HOME", str(SANDBOX))
    given()
    polls = FakePolls(*actions)
    runstore = wired(watch_polls=polls).runstore
    store_id = _store_id()
    result = runstore.watch(when)
    after_start()
    assert (_placed(result, store_id, runstore), polls.waits) == (then, waits)


def _corrupt() -> None:
    """Replace `RUNS_DB` with bytes that are not a database."""
    _drop_database()
    RUNS_DB.write_bytes(b"not a database" * 100)


def test_nothing_of_the_stream_runs_until_it_is_iterated():
    wired(runs=(SEED_A,))
    polls = FakePolls(_idle)
    runstore = wired(watch_polls=polls).runstore
    result = runstore.watch(_follow(all_runs=True))
    record(SEED_B)()
    assert (type(result), result.hello["head"], polls.waits) == (WatchFollowing, 3, 0)
    assert (_placed(result, None, runstore).lines, polls.waits) == (ALL, 2)


def test_an_error_the_controller_does_not_handle_ends_the_stream_unchanged():
    wired(runs=(SEED_A,))
    runstore = wired(watch_polls=FakePolls(_corrupt)).runstore
    lines = iter(runstore.watch(_follow(all_runs=True)).lines)
    assert [_key(next(lines), runstore) for _ in range(3)] == A_1_3
    with pytest.raises(sqlite3.DatabaseError, match="not a database"):
        next(lines)
