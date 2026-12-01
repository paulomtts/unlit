"""The `detached_*` family without `am`: each check passes a hand-built passing value, raw and masked, and names each
broken clause of it; the file, process and board-file readers on real files and processes."""

import hashlib
import subprocess
import sys
from pathlib import Path

import pytest

from tests.scenario import recorder
from tests.scenario.detached_run import (
    CASES,
    CHECKS,
    SCENARIOS,
    board_stem,
    detached_board_failures,
    detached_milestone_failures,
    detached_pid,
    digest_matches,
    file_mode,
    held_failures,
    only_run,
    pid_alive,
    session_leader,
)
from tests.scenario.drive import RecordingError, wait_until
from tests.scenario.masking import mask

ROOT = Path("/tmp/unlit-detached-q8v3")
"""A sandbox's temporary folder as the recorder names it; nothing is made there."""

DATA = f"{ROOT}/sandbox/data/agent-manager"
PROJECT = f"{ROOT}/sandbox/project"
BOARDS = f"{DATA}/boards"
PID = 41234
STEM = "20261130T120000Z-" + "ab" * 32
OTHER_STEM = "20261130T120001Z-" + "cd" * 32
NAMES = ("milestone", "A", "B", "C", "a1", "a2", "b1", "c1")


def _cards():
    return {name: f"{index:02x}eeeeee-0000-4000-8000-{index:012x}" for index, name in enumerate(NAMES, start=1)}


def _ok(argv, data, exit_code=0):
    return {"argv": list(argv), "exit_code": exit_code, "envelope": {"ok": True, "data": data}, "stdout": None, "stderr": ""}


def _run_id(cards):
    return f"20261130T120001Z-{cards['milestone'][:8]}"


def _listing(run_id, lease):
    return _ok(["runs", "--repo-dir", PROJECT], {"runs": [{"id": run_id, "lease": lease}]})


def _milestone():
    cards = _cards()
    run_id = _run_id(cards)
    run_dir = f"{DATA}/runs/{run_id}"
    detach = _ok(
        ["run", "--milestone", cards["milestone"], "--detach"],
        {"run_id": run_id, "pid": PID, "log": f"{run_dir}/run.log", "detached": True},
    )
    return {
        "cards": cards,
        "commands": [detach, _listing(run_id, {"pid": PID, "live": True})],
        "runs": [{"run": run_id, "final_status": {"run": "done", "stories": []}}],
        "listing": _listing(run_id, None),
        "observed": {
            "run_dir": run_dir,
            "held": {"pid_alive": True, "session_leader": True},
            "log_mode": "0o600",
            "report_mode": "0o600",
            "report": {"ok": True, "data": {"done": True, "run_id": run_id}},
        },
    }


def _board():
    cards = _cards()
    run_id = _run_id(cards)
    detach = _ok(
        ["run", "--board", "--detach"],
        {
            "board": True,
            "detached": True,
            "pid": PID,
            "log": f"{BOARDS}/{STEM}.log",
            "report": f"{BOARDS}/{STEM}.report.json",
            "levels": [{"level": 0, "milestones": [cards["milestone"]]}],
        },
    )
    entry = {"milestone_id": cards["milestone"], "status": "done", "run_id": run_id}
    return {
        "cards": cards,
        "commands": [detach, _listing(run_id, {"pid": PID, "live": True})],
        "runs": [{"run": run_id, "final_status": {"run": "done", "stories": []}}],
        "listing": _listing(run_id, None),
        "observed": {
            "boards_dir": BOARDS,
            "held": {"pid_alive": True, "session_leader": True, "report_before_release": False},
            "log_mode": "0o600",
            "report_mode": "0o600",
            "digest_matches": True,
            "report": {"ok": True, "data": {"board": True, "ok": True, "milestones": [entry]}},
        },
    }


BUILDERS = {"detached_milestone": _milestone, "detached_board": _board}

FAILURES = {"detached_milestone": detached_milestone_failures, "detached_board": detached_board_failures}


@pytest.mark.parametrize("name", list(BUILDERS))
@pytest.mark.parametrize("masked", [pytest.param(False, id="raw"), pytest.param(True, id="masked")])
def test_each_case_check_passes_a_passing_value(name, masked):
    value = BUILDERS[name]()

    assert FAILURES[name](mask(value, ROOT) if masked else value) == []


def _data(value, index=0):
    return value["commands"][index]["envelope"]["data"]


def _held_rows(value):
    return _data(value, 1)["runs"]


def _report(value):
    return value["observed"]["report"]


SHARED_ROWS = [
    ("detach:", lambda v: v["commands"][0].update(exit_code=1), "a detach that exits 1 fails"),
    ("detach:", lambda v: _data(v).update(detached=False), "a run not detached fails"),
    ("detach:", lambda v: _data(v).update(extra=1), "an extra key fails"),
    ("modes:", lambda v: v["observed"].update(log_mode="0o644"), "a log others can read fails"),
    ("modes:", lambda v: v["observed"].update(report_mode="0o644"), "a report others can read fails"),
    ("held:", lambda v: v["observed"]["held"].update(pid_alive=False), "a dead child fails"),
    ("held:", lambda v: v["observed"]["held"].update(session_leader=False), "a child that leads no session fails"),
    ("listed:", lambda v: _held_rows(v)[0]["lease"].update(pid=PID + 1), "a lease held by another pid fails"),
    ("listed:", lambda v: _held_rows(v)[0]["lease"].update(live=False), "a lease not live fails"),
    ("released:", lambda v: v["listing"]["envelope"]["data"]["runs"][0].update(lease={"pid": PID, "live": True}),
     "a lease still held at the end fails"),
]
"""Rows both cases' checks have: `(prefix, change, id)`."""

CASE_ROWS = {
    "detached_milestone": [
        ("detach:", lambda v: _data(v).update(log=f"{DATA}/elsewhere/run.log"), "a log outside the run folder fails"),
        ("listed:", lambda v: _held_rows(v).append({"id": "x", "lease": None}), "two listed rows fail"),
        ("listed:", lambda v: _held_rows(v)[0].update(id="20261130T120009Z-0fffffff"), "a row of another run fails"),
        ("report:", lambda v: _report(v).update(ok=False), "a report not ok fails"),
        ("report:", lambda v: _report(v)["data"].update(done=False), "a report not done fails"),
        ("report:", lambda v: _report(v)["data"].update(run_id="20261130T120009Z-0fffffff"), "a report of another run fails"),
        ("run status:", lambda v: v["runs"][0]["final_status"].update(run="escalated"), "a run not done fails"),
    ],
    "detached_board": [
        ("detach:", lambda v: _data(v).update(board=False), "a payload not a board fails"),
        ("detach:", lambda v: _data(v).update(levels=[]), "no level fails"),
        ("files:", lambda v: _data(v).update(report=f"{BOARDS}/{OTHER_STEM}.report.json"), "two stems fail"),
        ("files:", lambda v: _data(v).update(log=f"{DATA}/runs/{STEM}.log"), "a log outside the boards folder fails"),
        ("files:", lambda v: _data(v).update(log=f"{BOARDS}/board.log"), "a stem that is not a board's fails"),
        ("files:", lambda v: v["observed"].update(digest_matches=False), "another project's digest fails"),
        ("held:", lambda v: v["observed"]["held"].update(report_before_release=True), "a report before the release fails"),
        ("report:", lambda v: _report(v).update(ok=False), "a report not ok fails"),
        ("report:", lambda v: _report(v)["data"].update(ok=False), "a board not ok fails"),
        ("report:", lambda v: _report(v)["data"]["milestones"].append({}), "two entries fail"),
        ("report:", lambda v: _report(v)["data"]["milestones"][0].update(status="escalated"), "an entry not done fails"),
        ("report:", lambda v: _report(v)["data"]["milestones"][0].update(run_id="20261130T120009Z-0fffffff"),
         "an entry of another run fails"),
    ],
}
"""Each case's own rows: `(prefix, change, id)`."""


def _rows():
    for name, rows in CASE_ROWS.items():
        for prefix, change, label in [*SHARED_ROWS, *rows]:
            yield pytest.param(name, change, prefix, id=f"{name}: {label}")


@pytest.mark.parametrize("name, change, start", list(_rows()))
def test_each_case_check_names_each_failure(name, change, start):
    value = BUILDERS[name]()
    change(value)

    failures = FAILURES[name](value)

    assert len(failures) == 1, failures
    assert failures[0].startswith(start), failures


def test_held_failures_names_each_wrong_fact():
    assert held_failures({"pid_alive": True, "x": False}, {"pid_alive": True, "x": False}) == []
    assert held_failures({"pid_alive": False}, {"pid_alive": True}) == ["held: {'pid_alive': False}, expected {'pid_alive': True}"]
    assert held_failures(None, {"pid_alive": True}) == ["held: {'pid_alive': None}, expected {'pid_alive': True}"]


def test_file_mode_reads_the_permission_bits(tmp_path):
    path = tmp_path / "f"
    path.write_text("x", encoding="utf-8")
    path.chmod(0o600)

    assert file_mode(path) == "0o600"


def _execed(pid):
    def found():
        return True if b"import time; time.sleep(30)" in Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0") else None

    wait_until(found, "the child to exec", timeout=10)


def test_pid_alive_and_session_leader_read_a_real_child():
    leader = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"], start_new_session=True)
    member = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        _execed(leader.pid)
        _execed(member.pid)
        assert (pid_alive(leader.pid), session_leader(leader.pid)) == (True, True)
        assert (pid_alive(member.pid), session_leader(member.pid)) == (True, False)
    finally:
        for child in (leader, member):
            child.kill()
            child.wait()

    assert (pid_alive(leader.pid), session_leader(leader.pid)) == (False, False)


def test_detached_pid_and_only_run_read_an_envelope_or_refuse():
    assert detached_pid(_ok(["run"], {"pid": PID})) == PID
    assert only_run(_ok(["runs"], {"runs": [{"id": "R"}]})) == "R"
    with pytest.raises(RecordingError, match="no data.pid"):
        detached_pid(_ok(["run"], {"pid": "x"}))
    with pytest.raises(RecordingError, match="expected one run"):
        only_run(_ok(["runs"], {"runs": [{"id": "R"}, {"id": "S"}]}))


@pytest.mark.parametrize(
    "path, folder, suffix, stem",
    [
        pytest.param(f"{BOARDS}/{STEM}.log", BOARDS, ".log", STEM, id="a raw stem"),
        pytest.param("<tmp>/boards/<board:1>.report.json", "<tmp>/boards", ".report.json", "<board:1>", id="a masked stem"),
        pytest.param(f"{BOARDS}/{STEM}.report.json", BOARDS, ".log", None, id="another suffix"),
        pytest.param(f"{DATA}/runs/{STEM}.log", BOARDS, ".log", None, id="another folder"),
        pytest.param(f"{BOARDS}/run.log", BOARDS, ".log", None, id="not a board's stem"),
        pytest.param(None, BOARDS, ".log", None, id="no path"),
    ],
)
def test_board_stem_reads_a_board_file_s_stem(path, folder, suffix, stem):
    assert board_stem(path, folder, suffix) == stem


def test_digest_matches_the_sha256_of_the_resolved_root(sandbox):
    digest = hashlib.sha256(str(sandbox.root.resolve()).encode()).hexdigest()

    assert digest_matches(sandbox, f"/x/boards/20261130T120000Z-{digest}.log") is True
    assert digest_matches(sandbox, f"/x/boards/20261130T120000Z-{'0' * 64}.log") is False
    assert digest_matches(sandbox, "/x/boards/board.log") is False


def test_the_cases_are_registered_in_order_with_their_checks():
    names = [case.name for case in CASES]

    assert names == ["detached_milestone", "detached_board"]
    assert list(SCENARIOS) == names
    assert list(CHECKS) == names
    assert [CHECKS[name] for name in names] == [FAILURES[name] for name in names]
    assert [name for name in names if recorder.SCENARIOS.get(name) is not SCENARIOS[name]] == []
    assert [name for name in names if recorder.CHECKS.get(name) is not CHECKS[name]] == []
