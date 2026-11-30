"""The `store_*` family without `am`: each check passes a hand-built passing value, raw and masked, and names each
broken clause of it; the four journal facts on hand-built event lists; `DbLock` against a real temporary SQLite file."""

import os
import sqlite3
from pathlib import Path

import pytest

from tests.scenario.drive import VERIFY, RecordingError
from tests.scenario.lanes import LANE_PROPERTIES
from tests.scenario.masking import mask
from tests.scenario.store_contention import (
    CASES,
    CHECKS,
    SCENARIOS,
    STORE_FACTS,
    DbLock,
    gseqs_disjoint,
    gseqs_increase,
    gseqs_interleave,
    seqs_from_one,
    store_busy_exit_3_failures,
    store_facts,
    store_path,
    store_two_processes_in_order_failures,
)

ROOT = Path("/tmp/unlit-store-r2m8")
"""A sandbox's temporary folder as the recorder names it; nothing is made there."""

PROJECT = f"{ROOT}/sandbox/project"

RUN_ONE = "20261130T120001Z-0a0a0a0a"
RUN_TWO = "20261130T120002Z-0b0b0b0b"

MILESTONE_NAMES = ("milestone", "A", "B", "C", "a1", "a2", "b1", "c1")
TWO_NAMES = ("first", "A", "B", "second", "C", "D", "a1", "b1", "c1", "d1")

BUSY_MESSAGE = (
    "record_attempt: the database stayed busy or locked through 1 attempt(s) over 30.0 s"
    " (retry budget: 5 attempts within 10 s)"
)

FAILURES = {
    "store_two_processes_in_order": store_two_processes_in_order_failures,
    "store_busy_exit_3": store_busy_exit_3_failures,
}


def _cards(names):
    return {name: f"{index:02x}ffffff-0000-4000-8000-{index:012x}" for index, name in enumerate(names, start=1)}


def _sha(index):
    return f"{index:040x}"


def _entry(argv, exit_code, envelope):
    return {"argv": list(argv), "exit_code": exit_code, "envelope": envelope, "stdout": None, "stderr": ""}


def _ok(argv, data):
    return _entry(argv, 0, {"ok": True, "data": data})


def _refused(argv, error_type, message):
    return _entry(argv, 3, {"ok": False, "error": {"type": error_type, "message": message}})


def _data(entry):
    return entry["envelope"]["data"]


def _integrity():
    return {"checked": True, "reason": None, "mismatches": []}


def _board(cards, open_names=()):
    return [
        {"id": card, "title": name, "status": "todo" if name in open_names else "done", "parent_id": None, "blocked_by": [], "comments": []}
        for name, card in cards.items()
    ]


def _git():
    branches = {"main": _sha(1), "m10a-integrate": _sha(2), "m10b-integrate": _sha(3)}
    return {"after": {"branches": branches, "contains": {}}, "changes": {"created": [], "deleted": [], "moved": {}}}


def _listing(*run_ids):
    return _ok(["runs", "--repo-dir", PROJECT], {"runs": [{"id": run_id, "lease": None} for run_id in run_ids]})


def _event(seq, gseq):
    return {"seq": seq, "gseq": gseq, "event": "phase_upsert", "story": None, "card": None, "phase": None, "attempt": None}


def _run_section(run_id, status="done"):
    data = {"run": {"status": status}, "stories": [], "integrity": _integrity()}
    read = _ok(["status", run_id, "--repo-dir", PROJECT], data)
    return {
        "run": run_id,
        "events": [],
        "final_status": {"run": status, "stories": []},
        "reads": {"status": read, "events": _ok(["events", run_id], {"events": []}), "logs": []},
    }


def _milestone_argv(milestone, prefix):
    return [
        "run", "--milestone", milestone, "--repo-dir", PROJECT, "--base-branch", "main", "--branch-prefix", prefix,
        "--verify", VERIFY, "--max-concurrent", "1",
    ]


def _two():
    cards = _cards(TWO_NAMES)
    commands = [
        _ok(_milestone_argv(cards["first"], "m10a"), {"run_id": RUN_ONE, "done": True}),
        _ok(_milestone_argv(cards["second"], "m10b"), {"run_id": RUN_TWO, "done": True}),
    ]
    lane = dict.fromkeys(LANE_PROPERTIES, True)
    return {
        "cards": cards,
        "commands": commands,
        "streams": [],
        "runs": [_run_section(RUN_ONE), _run_section(RUN_TWO)],
        "listing": _listing(RUN_ONE, RUN_TWO),
        "board": {"after": _board(cards)},
        "git": _git(),
        "observed": {
            "order": "lanes",
            "launches": [{}, {}],
            "arrived": 4,
            "properties": [dict(lane), dict(lane)],
            "store": dict.fromkeys(STORE_FACTS, True),
        },
    }


def _busy():
    cards = _cards(MILESTONE_NAMES)
    argv = ["run", "--card", cards["a1"], "--repo-dir", PROJECT, "--base-branch", "main", "--branch-prefix", "m10", "--verify", VERIFY]
    commands = [
        _refused(argv, "StoreBusyError", BUSY_MESSAGE),
        _ok(["events", RUN_ONE], {"events": [_event(1, 1), _event(2, 2)]}),
        _ok(["events", RUN_ONE], {"events": [_event(1, 1), _event(2, 2)]}),
    ]
    return {
        "cards": cards,
        "commands": commands,
        "streams": [],
        "runs": [_run_section(RUN_ONE, status="started")],
        "listing": _listing(RUN_ONE),
        "board": {"after": _board(cards, open_names=MILESTONE_NAMES)},
        "git": _git(),
        "observed": {"launches": [{}]},
    }


BUILDERS = {"store_two_processes_in_order": _two, "store_busy_exit_3": _busy}


@pytest.mark.parametrize("name", list(BUILDERS))
@pytest.mark.parametrize("masked", [pytest.param(False, id="raw"), pytest.param(True, id="masked")])
def test_each_case_check_passes_a_passing_value(name, masked):
    value = BUILDERS[name]()

    assert FAILURES[name](mask(value, ROOT) if masked else value) == []


def _status_data(value, index):
    return _data(value["runs"][index]["reads"]["status"])


def _moved_main(value):
    value["git"]["changes"]["moved"]["main"] = [_sha(1), _sha(9)]


CASE_ROWS = {
    "store_two_processes_in_order": [
        ("order:", lambda v: v["observed"].pop("order"), "a body not in the board form fails"),
        ("runs:", lambda v: v["commands"][0].update(exit_code=1), "first exiting 1 fails"),
        ("runs:", lambda v: _data(v["commands"][1]).update(done=False), "second not done fails"),
        ("runs:", lambda v: _data(v["commands"][1]).update(run_id=RUN_ONE), "one run id for both fails"),
        ("store:", lambda v: v["observed"]["store"].update(seqs_from_one=False), "seqs not from one fail"),
        ("store:", lambda v: v["observed"]["store"].update(gseqs_increase=False), "gseqs not increasing fail"),
        ("store:", lambda v: v["observed"]["store"].update(gseqs_disjoint=False), "shared gseqs fail"),
        ("store:", lambda v: v["observed"]["store"].update(gseqs_interleave=False), "runs one after the other fail"),
        ("store:", lambda v: v["observed"]["store"].pop("gseqs_interleave"), "a missing fact fails"),
        (
            "integrity:",
            lambda v: _status_data(v, 0)["integrity"].update(checked=False, reason="lease is live"),
            "first's integrity unchecked fails",
        ),
        ("integrity:", lambda v: _status_data(v, 1)["integrity"]["mismatches"].append({"field": "status"}), "a mismatch in second fails"),
        ("rendezvous:", lambda v: v["observed"].update(arrived=3), "three arrivals fail"),
        ("board:", lambda v: v["board"]["after"][-1].update(status="todo"), "a subtask not done fails"),
        ("git:", _moved_main, "a moved main fails"),
        (
            "properties[0]",
            lambda v: v["observed"]["properties"][0].update(events_strictly_increasing=False),
            "first's property not true fails",
        ),
        ("properties[1]", lambda v: v["observed"]["properties"][1].pop("phases_in_order"), "second's property missing fails"),
    ],
    "store_busy_exit_3": [
        ("busy:", lambda v: v["commands"][0].update(exit_code=1), "a run exiting 1 fails"),
        ("busy:", lambda v: v["commands"][0]["envelope"]["error"].update(type="ClaimedError"), "another error fails"),
        ("busy:", lambda v: v["commands"][0]["envelope"]["error"].update(message=BUSY_MESSAGE.replace("record_attempt", "heartbeat")),
         "a write not named record_ fails"),
        ("busy:", lambda v: v["commands"][0]["envelope"]["error"].update(message="record_attempt: database is locked"),
         "a message without the budget words fails"),
        (
            "nothing under the lock:",
            lambda v: _data(v["commands"][2])["events"].append(_event(3, 3)),
            "an event committed under the lock fails",
        ),
        (
            "nothing under the lock:",
            lambda v: v["commands"][1].update(exit_code=3, envelope={"ok": False, "error": {"type": "E", "message": "m"}}),
            "a refused read under the lock fails",
        ),
        ("one run:", lambda v: _data(v["listing"])["runs"].append({"id": RUN_TWO, "lease": None}), "a second run fails"),
        ("integrity:", lambda v: _status_data(v, 0)["integrity"].update(checked=False, reason="no events"), "an unchecked run fails"),
        ("not done:", lambda v: v["runs"][0]["final_status"].update(run="done"), "a run done fails"),
        ("not done:", lambda v: v["board"]["after"][4].update(status="done"), "a1 done on the board fails"),
    ],
}
"""Each case's rows: `(prefix, change, id)`; each change breaks exactly one clause."""


def _rows():
    for name, rows in CASE_ROWS.items():
        for prefix, change, label in rows:
            yield pytest.param(name, change, prefix, id=f"{name}: {label}")


@pytest.mark.parametrize("name, change, start", list(_rows()))
def test_each_case_check_names_each_failure(name, change, start):
    value = BUILDERS[name]()
    change(value)

    failures = FAILURES[name](value)

    assert len(failures) == 1, failures
    assert failures[0].startswith(start), failures


def _events(*pairs):
    return [{"seq": seq, "gseq": gseq} for seq, gseq in pairs]


def test_seqs_from_one_holds_only_for_one_to_n():
    assert seqs_from_one(_events((1, 4), (2, 7), (3, 9))) is True
    assert seqs_from_one(_events((1, 4), (3, 7))) is False
    assert seqs_from_one(_events((2, 4), (3, 7))) is False
    assert seqs_from_one([]) is False


def test_gseqs_increase_holds_only_when_strictly_increasing():
    assert gseqs_increase(_events((1, 4), (2, 7))) is True
    assert gseqs_increase(_events((1, 5), (2, 5))) is False
    assert gseqs_increase(_events((1, 7), (2, 4))) is False
    assert gseqs_increase([]) is False


def test_gseqs_disjoint_fails_on_a_shared_gseq():
    assert gseqs_disjoint(_events((1, 1), (2, 3)), _events((1, 2), (2, 4))) is True
    assert gseqs_disjoint(_events((1, 1), (2, 3)), _events((1, 3), (2, 4))) is False


def test_gseqs_interleave_fails_for_runs_one_after_the_other():
    assert gseqs_interleave(_events((1, 1), (2, 3)), _events((1, 2), (2, 4))) is True
    assert gseqs_interleave(_events((1, 1), (2, 2)), _events((1, 3), (2, 4))) is False
    assert gseqs_interleave(_events((1, 3), (2, 4)), _events((1, 1), (2, 2))) is False
    assert gseqs_interleave([], _events((1, 1))) is False


def test_store_facts_names_the_four_facts_in_order():
    first, second = _events((1, 1), (2, 3)), _events((1, 2), (2, 4))

    assert store_facts(first, second) == dict.fromkeys(STORE_FACTS, True)
    assert list(store_facts(first, [])) == list(STORE_FACTS)
    assert store_facts(first, [])["seqs_from_one"] is False


def test_store_path_is_am_s_database_under_the_sandbox_data_folder(sandbox):
    assert store_path(sandbox) == sandbox.data_home / "agent-manager" / "am.db"


def _blank(path):
    sqlite3.connect(path).close()
    return path


def test_the_lock_holds_the_write_lock_until_released(tmp_path):
    path = _blank(tmp_path / "store.db")
    lock = DbLock(path, os.environ)
    try:
        lock.take()
        other = sqlite3.connect(path, timeout=0.1, isolation_level=None)
        with pytest.raises(sqlite3.OperationalError, match="locked"):
            other.execute("BEGIN IMMEDIATE")
        lock.release()
        other.execute("BEGIN IMMEDIATE")
        other.execute("ROLLBACK")
        other.close()
    finally:
        lock.close()

    assert lock.exited


def test_a_lock_child_that_exits_first_raises_and_is_reaped(tmp_path):
    lock = DbLock(tmp_path / "no-such-folder" / "store.db", os.environ)

    with pytest.raises(RecordingError, match="expected 'held'"):
        lock.take()

    assert lock.exited


def test_a_lock_child_that_says_nothing_in_time_raises_and_is_stopped(tmp_path):
    path = _blank(tmp_path / "store.db")
    holder = sqlite3.connect(path, isolation_level=None)
    holder.execute("BEGIN IMMEDIATE")
    lock = DbLock(path, os.environ, line_timeout=0.5)
    try:
        with pytest.raises(RecordingError, match="expected 'held'"):
            lock.take()
        assert lock.exited
    finally:
        lock.close()
        holder.execute("ROLLBACK")
        holder.close()


def test_close_is_safe_twice_and_after_release(tmp_path):
    path = _blank(tmp_path / "store.db")
    lock = DbLock(path, os.environ)
    lock.take()
    lock.release()

    first = lock.close()

    assert lock.close() == first
    assert lock.exited


def test_close_stops_a_lock_still_held(tmp_path):
    path = _blank(tmp_path / "store.db")
    lock = DbLock(path, os.environ)
    lock.take()

    lock.close()

    assert lock.exited
    other = sqlite3.connect(path, timeout=1.0, isolation_level=None)
    other.execute("BEGIN IMMEDIATE")
    other.execute("ROLLBACK")
    other.close()


def test_the_cases_are_listed_in_order_with_their_checks():
    names = [case.name for case in CASES]

    assert names == ["store_two_processes_in_order", "store_busy_exit_3"]
    assert list(SCENARIOS) == names
    assert list(CHECKS) == names
    assert [CHECKS[name] for name in names] == [FAILURES[name] for name in names]
