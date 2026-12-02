import json
import re
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.modules.runstore import recordings
from tests.modules.runstore.recordings import FINDINGS, HEX32, NOT_PROVED, PLACEHOLDER, Read, Substitution, as_unlit, printed
from unlit.infra.files import LocalFiles
from unlit.infra.ids import RandomIds
from unlit.infra.sql.client import Migration, SqliteClient
from unlit.modules.runstore.adapters.busy_retry import BusyRetry
from unlit.modules.runstore.adapters.db_checkpoints import DbCheckpoints
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_events_reader import DbEventsReader
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_logs_reader import DbLogsReader
from unlit.modules.runstore.adapters.db_outbox import DbOutbox
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.db_run_rows import DbRunRows
from unlit.modules.runstore.adapters.db_run_store import DbRunStore
from unlit.modules.runstore.adapters.db_runs_reader import DbRunsReader
from unlit.modules.runstore.adapters.db_status_reader import DbStatusReader
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.run_replay import RunReplay
from unlit.modules.runstore.adapters.runs_database import SCHEMA, SCHEMA_VERSION, RunsDatabase
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.mismatch import Mismatch
from unlit.modules.runstore.domain.status_read import EventCheck

TMP = Path("/recorded/tmp")
"""What `<tmp>` stands for where no file is written."""

NOW = datetime(2026, 6, 1, tzinfo=UTC)
"""The fixed instant every project row is registered at and every store's clock reads; no read prints it."""


class _Clock:
    """A clock that always reads `NOW`."""

    def now(self) -> datetime:
        return NOW


def _never_live(lease: LeaseRow) -> bool:
    return False


def _db(root: Path) -> Path:
    return root / "data" / "runs.db"


def _client(root: Path) -> SqliteClient:
    return SqliteClient(_db(root), (Migration(SCHEMA_VERSION, SCHEMA),))


def _repo_dirs(scenario: str, substitution: Substitution) -> dict[str, Path]:
    """Each run's `repo_dir` as its first `run_upsert` names it, masks undone, keyed by the run's id, masks undone, in
    the order of the runs' first `run_upsert`."""
    found: dict[str, Path] = {}
    for line in recordings.events_of(scenario):
        if line["event"] == "run_upsert":
            found.setdefault(substitution.undone(line["run_id"]), Path(substitution.undone(line["payload"]["repo_dir"])))
    return found


def _load(scenario: str, root: Path, substitution: Substitution) -> list[EventRow]:
    """Load every event of `scenario` into a fresh `runs.db` under `root` through `DbEvents.insert`, in `gseq` order,
    each repo folder created and registered when its first event comes; then rebuild every run's projection through
    `DbRunStore.rebuild_from_events`, each store closed before the next. The rows as inserted."""
    repos = _repo_dirs(scenario, substitution)
    RunsDatabase(_db(root), RandomIds()).open_db().close()
    client = _client(root)
    events, projects = DbEvents(client), DbProjects(client, LocalFiles())
    project_ids: dict[Path, int] = {}
    inserted: list[EventRow] = []
    try:
        with client.connect() as connection:
            for line in recordings.events_of(scenario):
                event = substitution.undone(line)
                repo = repos[event["run_id"]]
                if repo not in project_ids:
                    repo.mkdir(parents=True, exist_ok=True)
                    project_ids[repo] = projects.register(repo, NOW)
                inserted.append(
                    events.insert(
                        project_id=project_ids[repo],
                        run_id=event["run_id"],
                        ts=event["ts"],
                        kind=event["event"],
                        payload=event["payload"],
                        source="live",
                        story_id=event["story"],
                        card_id=event["card"],
                        phase=event["phase"],
                        attempt=event["attempt"],
                        run_seq=event["seq"],
                    )
                )
            connection.commit()
    finally:
        client.close()
    for run_id, repo in repos.items():
        store = _open_store(root, repo, run_id)
        try:
            store.rebuild_from_events(run_id)
        finally:
            store.close()
    return inserted


def _open_store(root: Path, repo: Path, run_id: str) -> DbRunStore:
    client = _client(root)
    return DbRunStore.open(
        client, RunsDatabase(_db(root), RandomIds()), DbProjects(client, LocalFiles()), DbLeases(client), DbEvents(client),
        DbRunRows(client), DbCheckpoints(client), DbOutbox(client), RunQueries(client), RunReplay(), _Clock(), BusyRetry(),
        repo, run_id, NOW,
    )


def _leases(root: Path) -> list[LeaseRow]:
    client = _client(root)
    try:
        return DbLeases(client).read_leases()
    finally:
        client.close()


def _parts(root: Path) -> tuple[RunsDatabase, RunQueries, DbEvents, DbLeases, DbProjects]:
    client = _client(root)
    return RunsDatabase(_db(root), RandomIds()), RunQueries(client), DbEvents(client), DbLeases(client), DbProjects(client, LocalFiles())


def _status(read: Read, root: Path, substitution: Substitution) -> tuple[object, object]:
    asked = recordings.question(substitution.undone(read.entry["argv"]))
    database, queries, events, leases, projects = _parts(root)
    found = DbStatusReader(database, queries, events, leases, projects, RunReplay()).read(asked.run, asked.repo_dir, _never_live)
    view = recordings.status_view(substitution.undone(read.data))
    masks = substitution.bound(read.data["store_id"], found.store_id)
    tree = {key: found.tree[key] for key in view.tree if key != "config"}
    tree["config"] = {key: found.tree["config"][key] for key in view.tree["config"]}
    got = (found.as_of_seq, bool(HEX32.fullmatch(found.store_id)), found.store_id, tree, found.events, found.lease)
    want = (view.as_of_seq, True, view.store_id, view.tree, view.events, None)
    return masks.redone(printed(got)), substitution.redone(printed(want))


def _runs(read: Read, root: Path, substitution: Substitution) -> tuple[object, object]:
    asked = recordings.question(substitution.undone(read.entry["argv"]))
    database, queries, events, leases, projects = _parts(root)
    scope = None if asked.all_projects else asked.repo_dir
    found = DbRunsReader(database, queries, events, leases, projects).read(scope, None, None, _never_live)
    view = recordings.runs_view(substitution.undone(read.data))
    masks = substitution.bound(read.data["store_id"], found.store_id)
    entries = [(entry.summary.model_dump(), entry.lease) for entry in found.entries]
    got = (found.as_of_seq, bool(HEX32.fullmatch(found.store_id)), found.store_id, entries)
    want = (view.as_of_seq, True, view.store_id, [(entry.summary.model_dump(), None) for entry in view.entries])
    return masks.redone(printed(got)), substitution.redone(printed(want))


def _events(read: Read, root: Path, substitution: Substitution) -> tuple[object, object]:
    asked = recordings.question(substitution.undone(read.entry["argv"]))
    database, queries, events, _, projects = _parts(root)
    found = DbEventsReader(database, queries, events, projects).read_run(asked.run, None, None, None, None)
    view = recordings.events_view(substitution.undone(read.data))
    got = (found.head, [(row.seq, row.journal_line()) for row in found.rows])
    want = (view.head, [(row.seq, row.journal_line()) for row in view.rows])
    return substitution.redone(printed(got)), substitution.redone(printed(want))


def _logs(read: Read, root: Path, substitution: Substitution) -> tuple[object, object]:
    asked = recordings.question(substitution.undone(read.entry["argv"]))
    database, queries, _, _, projects = _parts(root)
    found = DbLogsReader(database, queries, projects).run_tree(asked.run, asked.repo_dir)
    view = recordings.logs_view(substitution.undone(recordings.status_of(read).data), substitution.undone(read.data))
    got = None if found is None else {key: found[key] for key in view.tree}
    return substitution.redone(printed(got)), substitution.redone(printed(view.tree))


_COMPARED = {"status": _status, "runs": _runs, "events": _events, "logs": _logs}
"""For each read command: the store's answer and the recorded view, each printed with the masks redone."""


@pytest.mark.parametrize("scenario", [pytest.param(scenario, id=scenario) for scenario in recordings.driven_scenarios()])
def test_undoing_then_redoing_the_masks_gives_the_recording_back(scenario: str) -> None:
    body = recordings.recording(scenario)
    substitution = Substitution.of(body, TMP)
    undone = substitution.undone(body)
    assert (PLACEHOLDER.findall(json.dumps(undone)), substitution.redone(undone)) == ([], body)


@pytest.mark.parametrize("value, renamed", [
    pytest.param("am-key:abc", "unlit-key:abc", id="the key prefix am-key: becomes unlit-key:"),
    pytest.param("AM_HOME=1", "UNLIT_HOME=1", id="AM_ before a capital becomes UNLIT_"),
    pytest.param("run am status", "run unlit status", id="the word am becomes unlit"),
    pytest.param("amber game", "amber game", id="am inside a longer word stays"),
    pytest.param("AM and AM_x", "AM and AM_x", id="AM alone or before a small letter stays"),
    pytest.param("agent-manager am_x x-am", "agent-manager am_x x-am", id="am joined by _ or - stays"),
    pytest.param({"am": ["am"]}, {"unlit": ["unlit"]}, id="keys and nested strings are renamed too"),
    pytest.param({"n": 3, "ok": None}, {"n": 3, "ok": None}, id="a value that is no string stays"),
])
def test_as_unlit(value: object, renamed: object) -> None:
    assert as_unlit(value) == renamed


def test_every_answered_read_with_a_blocker_is_not_proved_for_one_of_its_blockers() -> None:
    misfiled = [
        (read.id, recordings.not_proved(read), recordings.blockers(read))
        for scenario in recordings.scenarios()
        for read in recordings.answered(scenario)
        if recordings.blockers(read) and recordings.not_proved(read) not in recordings.blockers(read)
    ]
    assert misfiled == []


def test_a_not_proved_read_with_no_blocker_is_not_proved_for_a_finding() -> None:
    unexplained = [
        (read.id, recordings.not_proved(read))
        for scenario in recordings.scenarios()
        for read in recordings.answered(scenario)
        if not recordings.blockers(read) and recordings.not_proved(read) is not None
        and recordings.not_proved(read) not in FINDINGS
    ]
    assert unexplained == []


def test_every_not_proved_key_names_a_recording_or_an_answered_read() -> None:
    known = {*recordings.scenarios(), *(read.id for scenario in recordings.scenarios() for read in recordings.answered(scenario))}
    assert sorted(set(NOT_PROVED) - known) == []


@pytest.mark.parametrize("value, undone", [
    pytest.param(
        {"run_id": "<run:1>", "prompt_path": "<tmp>/runs/<run:1>/p.txt"},
        {"run_id": "20260101T000000Z-d0000001", "prompt_path": "/recorded/tmp/runs/20260101T000000Z-d0000001/p.txt"},
        id="a run id alone and inside a path is one value",
    ),
    pytest.param(
        ["<time:2:iso-z>", "<time:2:space-offset>", "<lane-time:iso-offset>"],
        ["2026-01-01T00:00:02Z", "2026-01-01 00:00:02+00:00", "2026-01-01T00:00:00+00:00"],
        id="one time in two forms is one instant written twice",
    ),
    pytest.param(
        {"pid": "<pid:3>", "detail": "pid <pid:3> died", "duration": "<duration>"},
        {"pid": 900003, "detail": "pid 900003 died", "duration": 1.5},
        id="a pid field is an int and a duration field a number",
    ),
    pytest.param(
        ["<uuid:4>", "branch-<uuid8:4>", "<hex32:1>", "<sha:2>"],
        ["a0000004-0000-4000-8000-000000000004", "branch-a0000004", "b" + "0" * 30 + "1", "c" + "0" * 38 + "2"],
        id="a short uuid is the first 8 characters of its uuid",
    ),
    pytest.param(
        "<board:1> resets <day> <seconds>", "<board:1> resets <day> <seconds>", id="a placeholder it does not name stays",
    ),
])
def test_a_substitution_undoes_and_redoes_each_placeholder(value: object, undone: object) -> None:
    substitution = Substitution.of(value, TMP)
    assert (substitution.undone(value), substitution.redone(undone)) == (undone, value)


@pytest.mark.parametrize("argv, message", [
    pytest.param(["events", "r", "--since", "3"], "unknown option '--since'", id="an events option it does not know"),
    pytest.param(["logs", "r", "c", "--follow", "--repo-dir", "/x"], "unknown option '--follow'", id="logs --follow"),
    pytest.param(["status", "r", "s", "--repo-dir", "/x"], "unexpected argument 's'", id="one argument too many"),
])
def test_a_question_with_an_option_it_does_not_know_is_refused(argv: list[str], message: str) -> None:
    with pytest.raises(ValueError, match=re.escape(message)):
        recordings.question(argv)


@pytest.mark.parametrize("integrity, check", [
    pytest.param(
        {"checked": True, "reason": None, "mismatches": []}, EventCheck("compared"), id="a checked integrity was compared",
    ),
    pytest.param(
        {"checked": True, "reason": None, "mismatches": [
            {"node": {"story": None, "card": None, "phase": None, "attempt": None}, "field": "status",
             "journal": "started", "projection": "done", "kind": "stale"},
        ]},
        EventCheck("compared", mismatches=(Mismatch({"story": None, "card": None, "phase": None, "attempt": None},
                                                    "status", "started", "done", "stale"),)),
        id="its mismatches are kept in order",
    ),
    pytest.param({"checked": False, "reason": "no events", "mismatches": []}, EventCheck("no_events"), id="no events"),
    pytest.param({"checked": False, "reason": "lease is live", "mismatches": []}, EventCheck("live"), id="a live lease"),
    pytest.param(
        {"checked": False, "reason": "events unreadable: bad line", "mismatches": []},
        EventCheck("unreadable", error="bad line"),
        id="unreadable events keep their error",
    ),
])
def test_the_recorded_view_of_a_status_has_the_event_check_its_integrity_names(integrity: dict, check: EventCheck) -> None:
    data = {
        "run": {"id": "r", "workflow": "task", "repo_dir": "/x", "base_branch": "main", "branch_prefix": "c1",
                "status": "done", "started_at": None, "story_id": None},
        "stories": [], "warnings": [], "integrity": integrity, "as_of_seq": 1, "store_id": None,
    }
    assert recordings.status_view(data).events == check


@pytest.mark.parametrize("read", [pytest.param(read, id=read.id) for read in recordings.driven_reads()])
def test_a_recordings_events_load_into_the_recorded_view(read: Read, tmp_path: Path) -> None:
    substitution = Substitution.of(recordings.recording(read.scenario), tmp_path)
    _load(read.scenario, tmp_path, substitution)
    got, want = _COMPARED[read.command](read, tmp_path, substitution)
    assert got == want


@pytest.mark.parametrize("scenario", [pytest.param(scenario, id=scenario) for scenario in recordings.driven_scenarios()])
def test_a_loaded_recording_keeps_every_gseq_and_leaves_no_lease(scenario: str, tmp_path: Path) -> None:
    inserted = _load(scenario, tmp_path, Substitution.of(recordings.recording(scenario), tmp_path))
    runs = recordings.runs_of(scenario)
    read_back = [sorted(line["gseq"] for line in run["reads"]["events"]["envelope"]["data"]["events"]) for run in runs]
    recorded = [sorted(event["gseq"] for event in run["events"]) for run in runs]
    got = ([row.seq for row in inserted], read_back, _leases(tmp_path))
    assert got == ([line["gseq"] for line in recordings.events_of(scenario)], recorded, [])
