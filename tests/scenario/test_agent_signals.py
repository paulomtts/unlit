"""The `signals_*` family without `am`: each check passes a hand-built passing value, raw and masked, and names each
broken clause of it; the marker, the sleeper, the engine's command line and the stand-in's log on real files and
processes."""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests.scenario import recorder
from tests.scenario.agent_signals import (
    CASES,
    CHECKS,
    ENGINE_FACTS,
    SCENARIOS,
    engine_facts,
    implement_pkills,
    launcher_of,
    marker_patterns,
    require_bwrap,
    signals_bwrap_detached_failures,
    signals_bwrap_foreground_failures,
    signals_unisolated_detached_failures,
    start_sleeper,
    verify_of,
    verify_text,
    write_pkill_marker,
)
from tests.scenario.detached_run import pid_alive, session_leader
from tests.scenario.drive import FAKE_LOG_NAME, RecordingError, run_dir, wait_until
from tests.scenario.fake_claude import pkill_patterns
from tests.scenario.masking import mask
from tests.scenario.sandbox import build_sandbox

ROOT = Path("/tmp/unlit-signals-q8v3")
"""A sandbox's temporary folder as the recorder names it; nothing is made there."""

PROJECT = f"{ROOT}/sandbox/project"
PID = 41234
V = "test -n am-a6-" + "e" * 32
NAMES = ("milestone", "A", "B", "C", "a1", "a2", "b1", "c1")


def _cards():
    return {name: f"{index:02x}aaaaaa-0000-4000-8000-{index:012x}" for index, name in enumerate(NAMES, start=1)}


def _ok(argv, data, exit_code=0):
    return {"argv": list(argv), "exit_code": exit_code, "envelope": {"ok": True, "data": data}, "stdout": None, "stderr": ""}


def _argv(cards, isolation, detached):
    argv = ["run", "--story", cards["A"], "--repo-dir", PROJECT, "--base-branch", "main", "--branch-prefix", "m3", "--verify", V,
            "--isolation", isolation]
    return [*argv, "--detach"] if detached else argv


def _events(launcher):
    upsert = {"event": "run_upsert", "payload": {"status": "started", "config": {"launcher": launcher}}}
    return _ok(["events"], {"events": [{"event": "lease_acquired", "payload": {}}, upsert]})


def _value(isolation, detached):
    cards = _cards()
    run_id = f"20261130T120001Z-{cards['A'][:8]}"
    data = {"run_id": run_id, "pid": PID, "detached": True} if detached else {"run_id": run_id, "done": True}
    held = {"pid_alive": True, "session_leader": True, "lease_is_envelope_pid": True} if detached else {"pid_alive": True}
    unisolated = isolation == "none"
    pkills = (
        [[{"pattern": V, "returncode": 0}], [{"pattern": V, "returncode": 1}]]
        if unisolated
        else [[{"pattern": V, "returncode": 1}, {"pattern": "", "returncode": 0}] for _ in range(2)]
    )
    observed = {
        "engine": dict.fromkeys(ENGINE_FACTS, True),
        "held": held,
        "stand_in": {"alive_while_held": True, "exit": -15 if unisolated else None},
        "pkills": pkills,
    }
    if detached:
        observed["report"] = {"ok": True, "data": {"done": True, "run_id": run_id}}
    return {
        "cards": cards,
        "commands": [_ok(_argv(cards, isolation, detached), data)],
        "runs": [
            {
                "run": run_id,
                "final_status": {"run": "done", "stories": []},
                "reads": {"events": _events("direct" if unisolated else "bwrap")},
            }
        ],
        "listing": _ok(["runs", "--repo-dir", PROJECT], {"runs": [{"id": run_id, "lease": None}]}),
        "observed": observed,
    }


BUILDERS = {
    "signals_unisolated_detached": lambda: _value("none", detached=True),
    "signals_bwrap_foreground": lambda: _value("bwrap", detached=False),
    "signals_bwrap_detached": lambda: _value("bwrap", detached=True),
}

FAILURES = {
    "signals_unisolated_detached": signals_unisolated_detached_failures,
    "signals_bwrap_foreground": signals_bwrap_foreground_failures,
    "signals_bwrap_detached": signals_bwrap_detached_failures,
}


@pytest.mark.parametrize("name", list(BUILDERS))
@pytest.mark.parametrize("masked", [pytest.param(False, id="raw"), pytest.param(True, id="masked")])
def test_each_case_check_passes_a_passing_value(name, masked):
    value = BUILDERS[name]()

    assert FAILURES[name](mask(value, ROOT) if masked else value) == []


def _data(value):
    return value["commands"][0]["envelope"]["data"]


def _observed(value, key):
    return value["observed"][key]


def _execed(pid, token):
    def found():
        return True if token.encode() in Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0") else None

    wait_until(found, "the child to exec", timeout=10)


def _launcher(value, launcher):
    value["runs"][0]["reads"]["events"]["envelope"]["data"]["events"][1]["payload"]["config"]["launcher"] = launcher


SHARED_ROWS = [
    ("neutral:", lambda v: _observed(v, "engine").update(has_from_env_flag=False), "an engine without the hidden flag fails"),
    ("neutral:", lambda v: _observed(v, "engine").update(no_verify_flag=False), "an engine with --verify fails"),
    ("neutral:", lambda v: _observed(v, "engine").update(no_verify_equals=False), "an engine with --verify= fails"),
    ("neutral:", lambda v: _observed(v, "engine").update(no_verify_text=False), "an engine holding the verify text fails"),
    ("neutral:", lambda v: _observed(v, "engine").update(no_verify_tail=False), "an engine holding the verify tail fails"),
    ("neutral:", lambda v: _observed(v, "engine").pop("no_verify_tail"), "a fact not read fails"),
    ("neutral:", lambda v: _observed(v, "held").update(pid_alive=False), "a dead engine fails"),
    ("stand-in:", lambda v: _observed(v, "stand_in").update(alive_while_held=False), "a sleeper dead before the release fails"),
    ("pkills:", lambda v: _observed(v, "pkills").pop(), "one implement's pkills missing fails"),
    ("pkills:", lambda v: _observed(v, "pkills")[0][0].update(returncode=2), "another pkill exit fails"),
]
"""Rows every case's check has: `(prefix, change, id)`."""

DETACHED_ROWS = [
    ("detach:", lambda v: v["commands"][0].update(exit_code=1), "a detach that exits 1 fails"),
    ("detach:", lambda v: _data(v).update(detached=False), "a run not detached fails"),
    ("neutral:", lambda v: _observed(v, "held").update(session_leader=False), "an engine leading no session fails"),
    ("neutral:", lambda v: _observed(v, "held").update(lease_is_envelope_pid=False), "a lease of another pid fails"),
    ("report:", lambda v: _observed(v, "report").update(ok=False), "a report not ok fails"),
    ("report:", lambda v: _observed(v, "report")["data"].update(done=False), "a report not done fails"),
]
"""Rows of both detached cases: `(prefix, change, id)`."""

CASE_ROWS = {
    "signals_unisolated_detached": [
        *DETACHED_ROWS,
        ("stand-in:", lambda v: _observed(v, "stand_in").update(exit=None), "a sleeper the pkill missed fails"),
        ("stand-in:", lambda v: _observed(v, "stand_in").update(exit=-9), "a sleeper killed by another signal fails"),
        ("launcher:", lambda v: _launcher(v, "bwrap"), "another launcher fails"),
        ("final:", lambda v: v["runs"][0]["final_status"].update(run="escalated"), "a run not done fails"),
        ("final:", lambda v: v["listing"]["envelope"]["data"]["runs"][0].update(lease={"pid": PID, "live": True}),
         "a lease at the end fails"),
    ],
    "signals_bwrap_foreground": [
        ("run:", lambda v: v["commands"][0].update(exit_code=-15), "an engine killed by SIGTERM fails"),
        ("run:", lambda v: v["commands"][0].update(exit_code=-9), "an engine killed by SIGKILL fails"),
        ("run:", lambda v: _data(v).update(done=False), "a run not done fails"),
        ("stand-in:", lambda v: _observed(v, "stand_in").update(exit=-15), "a sleeper killed through bwrap fails"),
        ("launcher:", lambda v: _launcher(v, "direct"), "another launcher fails"),
    ],
    "signals_bwrap_detached": [
        *DETACHED_ROWS,
        ("stand-in:", lambda v: _observed(v, "stand_in").update(exit=-15), "a sleeper killed through bwrap fails"),
        ("launcher:", lambda v: _launcher(v, "direct"), "another launcher fails"),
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


def test_marker_patterns_never_give_the_empty_pattern_unisolated():
    assert marker_patterns("none", V) == [V]
    assert marker_patterns("bwrap", V) == [V, ""]


def test_verify_text_is_a_green_command_unique_per_call():
    first, second = verify_text(), verify_text()

    assert re.fullmatch(r"test -n am-a6-[0-9a-f]{32}", first)
    assert first != second
    assert subprocess.run(first.split(), check=False).returncode == 0


def test_write_pkill_marker_writes_what_the_stand_in_reads(sandbox):
    path = write_pkill_marker(sandbox, [V, ""])

    assert json.loads(path.read_text(encoding="utf-8")) == [V, ""]
    assert pkill_patterns(sandbox.root) == [V, ""]


def test_require_bwrap_refuses_a_path_without_it(tmp_path):
    tools = tmp_path / "tools"
    tools.mkdir()
    for name in ("git", "brd"):
        (tools / name).symlink_to(shutil.which(name))
    sandbox = build_sandbox(tmp_path / "sandbox", search_path=str(tools))

    with pytest.raises(RecordingError, match="bwrap"):
        require_bwrap(sandbox)


def test_the_sleeper_leads_its_own_session_and_carries_the_verify_text():
    sleeper = start_sleeper(V)
    try:
        _execed(sleeper.pid, V)
        assert session_leader(sleeper.pid) is True
    finally:
        sleeper.kill()
        sleeper.wait()

    assert pid_alive(sleeper.pid) is False


@pytest.mark.parametrize(
    "argv, expected",
    [
        pytest.param(["--verify-from-env"], dict.fromkeys(ENGINE_FACTS, True), id="a neutral command line"),
        pytest.param(
            ["--verify", V],
            {
                "has_from_env_flag": False,
                "no_verify_flag": False,
                "no_verify_equals": True,
                "no_verify_text": False,
                "no_verify_tail": False,
            },
            id="the verify flag and text",
        ),
        pytest.param(
            [f"--verify={V.split()[-1]}"],
            {
                "has_from_env_flag": False,
                "no_verify_flag": True,
                "no_verify_equals": False,
                "no_verify_text": True,
                "no_verify_tail": False,
            },
            id="the verify tail glued to the flag",
        ),
    ],
)
def test_engine_facts_read_a_process_command_line(argv, expected):
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)", *argv])
    try:
        _execed(child.pid, "import time; time.sleep(30)")
        assert engine_facts(child.pid, V) == expected
    finally:
        child.kill()
        child.wait()


def test_implement_pkills_reads_each_implement_line_in_log_order(sandbox):
    folder = run_dir(sandbox, "R")
    folder.mkdir(parents=True)
    lines = [
        {"phase": "explore", "cwd": "/w", "result_path": "/r"},
        {"phase": "implement", "cwd": "/w", "result_path": "/r", "pkill": [{"pattern": V, "returncode": 0}]},
        {"phase": "implement", "cwd": "/w", "result_path": "/r"},
    ]
    (folder / FAKE_LOG_NAME).write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")

    assert implement_pkills(sandbox, "R") == [[{"pattern": V, "returncode": 0}], None]
    assert implement_pkills(sandbox, "S") == []


def test_launcher_and_verify_are_read_from_the_recording():
    value = _value("bwrap", detached=False)

    assert launcher_of(value["runs"][0]) == "bwrap"
    assert verify_of(value["commands"][0]) == V
    assert verify_of(_ok(["run"], {})) is None


def test_the_cases_are_registered_in_order_with_their_checks():
    names = [case.name for case in CASES]

    assert names == ["signals_unisolated_detached", "signals_bwrap_foreground", "signals_bwrap_detached"]
    assert list(SCENARIOS) == names
    assert [CHECKS[name] for name in names] == [FAILURES[name] for name in names]
    assert [name for name in names if recorder.SCENARIOS.get(name) is not SCENARIOS[name]] == []
    assert [name for name in names if recorder.CHECKS.get(name) is not CHECKS[name]] == []
