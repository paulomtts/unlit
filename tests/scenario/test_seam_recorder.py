"""The seam recorder without `am`: a fake driver script stands in for the launcher driver; the launcher cases and their checks."""

import copy
import json
import os
import sys
import tempfile
import time

import pytest

from tests.scenario import seam_recorder, seam_recording
from tests.scenario.recorder import DIFF_LINES, Pin, RecordingError, passes_differ
from tests.scenario.recording import dump, load
from tests.scenario.seam_recorder import (
    CALLS,
    DRIVER_TIMEOUT,
    LAUNCHER_CASES,
    RUN_CALLS,
    SEAM_GIT_DATE,
    SEAMS,
    STEP_CALLS,
    Seam,
    driver_command,
    launcher_failures,
    main,
    run_driver,
    seam_environment,
)

TIMED_OUT = {
    "direct_timeout_keeps_the_partial_log",
    "direct_timeout_kills_the_tree",
    "bwrap_timeout_kills_the_tree",
    "unshare_timeout_kills_the_tree",
}
"""The cases whose run the launcher kills at its timeout."""

TREE = {"log": "started\n", "ready": True, "tree_gone": True}
"""What a tree case observes when the whole tree was killed."""

OBSERVED = {
    "direct_timeout_keeps_the_partial_log": {"log": "started\n"},
    "direct_timeout_kills_the_tree": TREE,
    "bwrap_timeout_kills_the_tree": TREE,
    "unshare_timeout_kills_the_tree": TREE,
    "direct_stdin_is_at_eof": {"log": "stdin gave ''\n"},
    "direct_old_log_is_truncated": {"log": "this attempt\n"},
    "direct_on_spawn_sees_the_live_process": {
        "log": "done\n",
        "spawn_calls": 1,
        "spawn_saw_live_process": True,
        "spawn_args0": "<python>",
        "spawn_returncode": 0,
    },
    "direct_raising_on_spawn_kills_the_child": {"log": "", "spawn_calls": 1, "child_exited": True},
    "kill_tree_spares_the_own_group": {"killed": True, "waited": True},
}
"""What each case with a check on `observed` observes when it passes."""


def _raised(case_id):
    if case_id == "direct_raising_on_spawn_kills_the_child":
        return {"type": "RuntimeError", "message": "hook broke"}
    return {"type": "ValueError", "message": "refused"}


def _returned(case):
    if case["call"] in RUN_CALLS:
        timed_out = case["id"] in TIMED_OUT
        return {"argv": ["x"], "exit_code": None if timed_out else 0, "timed_out": timed_out, "duration": 0.5, "stdout_path": "/x"}
    return "answer"


def _answer(case):
    observed = copy.deepcopy(OBSERVED.get(case["id"], {}))
    if case["call"] == "wrap_argv":
        observed = {"input_unchanged": True, "new_list": True}
    answer = {"id": case["id"], "call": case["call"], "given": case["given"], "returned": None, "raised": None, "observed": observed}
    if case["call"] in STEP_CALLS:
        answer["returned"] = [{"returned": None} if kind == "returned" else {"raised": _raised(case["id"])} for kind in case["expect"]]
    elif case["expect"] == "returned":
        answer["returned"] = _returned(case)
    else:
        answer["raised"] = _raised(case["id"])
    return answer


def _answers():
    """A raw driver answer to every launcher case, each as `LAUNCHER_CASES` expects it."""
    return {"cases": [_answer(case) for case in LAUNCHER_CASES]}


def _case(value, case_id):
    return next(case for case in value["cases"] if case["id"] == case_id)


def test_launcher_cases_are_well_formed():
    ids = [case["id"] for case in LAUNCHER_CASES]

    assert len(ids) == len(set(ids))
    assert all(isinstance(case_id, str) and case_id for case_id in ids)
    assert [case["id"] for case in LAUNCHER_CASES if case["call"] not in CALLS] == []
    for case in LAUNCHER_CASES:
        if case["call"] in STEP_CALLS:
            assert isinstance(case["expect"], list), case["id"]
            assert len(case["expect"]) == len(case["given"]["steps"]), case["id"]
            assert set(case["expect"]) <= {"returned", "raised"}, case["id"]
        else:
            assert case["expect"] in ("returned", "raised"), case["id"]
        if case["call"] in RUN_CALLS:
            assert {"argv", "cwd", "timeout", "stdout_path"} <= set(case["given"]), case["id"]


def test_launcher_failures_accepts_the_expected_answers():
    raw = _answers()
    masked = copy.deepcopy(raw)
    for case in masked["cases"]:
        if isinstance(case["returned"], dict) and "duration" in case["returned"]:
            case["returned"]["duration"] = "<duration>"

    assert launcher_failures(raw) == []
    assert launcher_failures(masked) == []


def _swap_first_two(value):
    value["cases"][0], value["cases"][1] = value["cases"][1], value["cases"][0]


def _set(case_id, key, item):
    return lambda value: _case(value, case_id).update({key: item})


def _observe(case_id, key, item):
    return lambda value: _case(value, case_id)["observed"].update({key: item})


def _outcome(case_id, key, item):
    return lambda value: _case(value, case_id)["returned"].update({key: item})


def _unexpected_raise(value):
    _case(value, "direct_exit_zero_captures_stdout").update(returned=None, raised={"type": "OSError", "message": "boom"})


def _missing_raise(value):
    _case(value, "direct_missing_cwd_is_refused").update(returned={"argv": ["x"]}, raised=None)


def _drop_last(value):
    value["cases"].pop()


def _answer_extra(value):
    value["cases"].append(dict(value["cases"][0], id="extra"))


def _wrong_step(value):
    _case(value, "probe_other_error_propagates_uncached")["returned"][0] = {"returned": None}


@pytest.mark.parametrize(
    "change, start",
    [
        pytest.param(
            _unexpected_raise, "direct_exit_zero_captures_stdout: expected returned, got raised OSError: boom", id="an unexpected raise"
        ),
        pytest.param(_missing_raise, "direct_missing_cwd_is_refused: expected raised, got returned", id="a missing raise"),
        pytest.param(_wrong_step, "probe_other_error_propagates_uncached: step 0: expected raised", id="a step of the wrong kind"),
        pytest.param(
            _outcome("direct_exit_zero_captures_stdout", "exit_code", None),
            "direct_exit_zero_captures_stdout: timed_out is False with exit_code None",
            id="a null exit code that did not time out",
        ),
        pytest.param(
            _outcome("direct_non_zero_exit_is_a_value", "duration", 0),
            "direct_non_zero_exit_is_a_value: duration 0",
            id="a zero duration",
        ),
        pytest.param(
            _observe("bwrap_timeout_kills_the_tree", "tree_gone", False),
            "bwrap_timeout_kills_the_tree: tree_gone",
            id="a tree that outlived the kill",
        ),
        pytest.param(
            _observe("unshare_timeout_kills_the_tree", "ready", False),
            "unshare_timeout_kills_the_tree: ready",
            id="a tree that was never ready",
        ),
        pytest.param(
            _observe("direct_timeout_keeps_the_partial_log", "log", ""),
            "direct_timeout_keeps_the_partial_log: log",
            id="a partial log that is not started",
        ),
        pytest.param(
            _observe("direct_stdin_is_at_eof", "log", "stdin gave 'y\\n'\n"),
            "direct_stdin_is_at_eof: log",
            id="a child that read the driver's stdin",
        ),
        pytest.param(
            _observe("direct_old_log_is_truncated", "log", "output from the attempt before the crash\nthis attempt\n"),
            "direct_old_log_is_truncated: log",
            id="a log that kept the attempt before",
        ),
        pytest.param(
            _observe("direct_on_spawn_sees_the_live_process", "spawn_calls", 2),
            "direct_on_spawn_sees_the_live_process: spawn_calls",
            id="a hook called twice",
        ),
        pytest.param(
            _observe("direct_raising_on_spawn_kills_the_child", "child_exited", False),
            "direct_raising_on_spawn_kills_the_child: child_exited",
            id="a child left running by a raising hook",
        ),
        pytest.param(
            _observe("kill_tree_spares_the_own_group", "killed", False),
            "kill_tree_spares_the_own_group: killed",
            id="a stand-in that was not killed",
        ),
        pytest.param(_observe("wrap_bwrap", "input_unchanged", False), "wrap_bwrap: input_unchanged", id="a wrap that changed its input"),
        pytest.param(_observe("wrap_direct", "new_list", False), "wrap_direct: new_list", id="a direct wrap that returned its input"),
        pytest.param(
            _swap_first_two,
            f"{LAUNCHER_CASES[1]['id']}: answered at position 0",
            id="answers out of order",
        ),
        pytest.param(_drop_last, f"{LAUNCHER_CASES[-1]['id']}: not answered", id="the last case not answered"),
        pytest.param(
            _answer_extra,
            f"extra: answered at position {len(LAUNCHER_CASES)}, where no case was asked",
            id="an answer for a case not asked",
        ),
        pytest.param(
            _set("direct_raising_on_spawn_kills_the_child", "raised", {"type": "RuntimeError", "message": "other"}),
            "direct_raising_on_spawn_kills_the_child: raised",
            id="a raising hook whose error is not the hook's",
        ),
    ],
)
def test_launcher_failures_names_each_failure(change, start):
    value = _answers()
    change(value)

    failures = launcher_failures(value)

    assert len(failures) == 1, failures
    assert failures[0].startswith(start), failures


FAKE_PIN_COMMIT = "74cc2a0" + "0" * 33
"""A commit a faked pin claims; no real checkout is at it."""


def _script(tmp_path, *lines):
    """A fake driver: a Python file in `tmp_path` holding `lines`, run as `[sys.executable, <file>]`."""
    path = tmp_path / "fake_driver.py"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return [sys.executable, str(path)]


def _request(tmp_path, ids=("x",)):
    path = tmp_path / "request.json"
    cases = [{"id": case_id, "call": "c", "given": {}} for case_id in ids]
    path.write_text(json.dumps({"work": str(tmp_path / "work"), "cases": cases}), encoding="utf-8")
    return path


ANSWERING_DRIVER = [
    "import json, os, sys",
    "from pathlib import Path",
    "request = json.loads(Path(sys.argv[1]).read_text())",
    "calls = Path(sys.argv[0]).with_name('calls.jsonl')",
    "with calls.open('a') as log:",
    "    xdg = {name: os.environ.get(name) for name in ('XDG_DATA_HOME', 'XDG_CONFIG_HOME', 'XDG_STATE_HOME')}",
    "    seen = {'work': request['work'], 'keys': sorted(request['cases'][0]), 'cwd': os.getcwd(), 'xdg': xdg}",
    "    log.write(json.dumps(seen) + '\\n')",
    "n = len(calls.read_text().splitlines())",
    "returned = {'duration': 0.01, 'stdout_path': request['work'] + '/x/stdout.log', 'n': n if DRIFTS else 1}",
    "observed = OBSERVED",
    "cases = [dict(c, returned=returned, raised=None, observed=observed) for c in request['cases']]",
    "sys.stdout.write(json.dumps({'cases': cases}))",
]
"""A fake driver that answers each requested case and notes, per run, its work folder, the keys of the first case it got,
its working directory and its XDG data folders.

`DRIFTS` and `OBSERVED` are defined by the lines placed before these."""


def _calls(tmp_path):
    path = tmp_path / "calls.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


@pytest.fixture
def faked_seam(tmp_path, monkeypatch):
    """`main` sees a valid pin and one seam `launcher` whose driver is `fake_driver.py` in `tmp_path` and whose checks pass.

    It writes under `tmp_path / "rec" / "seams"` and makes its temporary folders under `tmp_path / "tmp"`.
    """
    pin = Pin(tmp_path, FAKE_PIN_COMMIT)
    (tmp_path / "tmp").mkdir()
    monkeypatch.setattr(seam_recorder, "pin_checkout", lambda environ: pin)
    monkeypatch.setattr(seam_recording, "SEAMS_DIR", tmp_path / "rec" / "seams")
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path / "tmp"))
    monkeypatch.setattr(seam_recorder, "driver_command", lambda pin, driver: [sys.executable, str(driver)])
    seam = Seam(
        tmp_path / "fake_driver.py", [{"id": "x", "call": "c", "given": {"argv": ["<python>"]}, "expect": "returned"}], lambda value: []
    )
    monkeypatch.setattr(seam_recorder, "SEAMS", {"launcher": seam})
    return pin


def _driver(tmp_path, drifts=False, observed="{}"):
    _script(tmp_path, f"DRIFTS = {drifts}", f"OBSERVED = {observed}", *ANSWERING_DRIVER)


def test_seam_environment_keeps_data_in_the_folder(tmp_path):
    environ = {
        "VIRTUAL_ENV": "/venv",
        "AM_DATA_DIR": "/am",
        "XDG_CACHE_HOME": "/cache",
        "UV_CACHE_DIR": "/uv",
        "PATH": "/bin",
        "GIT_DIR": "/elsewhere/.git",
        "GIT_AUTHOR_NAME": "someone",
        "GIT_CONFIG_GLOBAL": "/home/someone/.gitconfig",
    }

    env = seam_environment(environ, tmp_path)

    assert "VIRTUAL_ENV" not in env
    assert [name for name in env if name.startswith("AM_")] == []
    assert (env["UV_FROZEN"], env["UV_PYTHON_DOWNLOADS"]) == ("1", "never")
    assert (env["XDG_DATA_HOME"], env["XDG_CONFIG_HOME"], env["XDG_STATE_HOME"]) == (
        str(tmp_path / "data"),
        str(tmp_path / "config"),
        str(tmp_path / "state"),
    )
    assert [(tmp_path / name).is_dir() for name in ("data", "config", "state")] == [True, True, True]
    assert (env["XDG_CACHE_HOME"], env["UV_CACHE_DIR"], env["PATH"]) == ("/cache", "/uv", "/bin")
    assert sorted(name for name in env if name.startswith("GIT_")) == [
        "GIT_AUTHOR_DATE",
        "GIT_COMMITTER_DATE",
        "GIT_CONFIG_GLOBAL",
        "GIT_CONFIG_NOSYSTEM",
    ]
    assert env["GIT_CONFIG_GLOBAL"] == str(tmp_path / "gitconfig")
    config = (tmp_path / "gitconfig").read_text(encoding="utf-8")
    assert [line for line in ("name = scenario tests", "email = scenario@example.com", "gpgsign = false") if line not in config] == []
    assert env["GIT_CONFIG_NOSYSTEM"] == "1"
    assert env["TMPDIR"] == str(tmp_path / "scratch")
    assert (tmp_path / "scratch").is_dir()
    assert (env["GIT_AUTHOR_DATE"], env["GIT_COMMITTER_DATE"]) == (SEAM_GIT_DATE, SEAM_GIT_DATE)


def test_driver_command_runs_python_in_the_pin(tmp_path, monkeypatch):
    tools = tmp_path / "tools"
    tools.mkdir()
    uv = tools / "uv"
    uv.write_text("#!/bin/sh\n", encoding="utf-8")
    uv.chmod(0o755)
    monkeypatch.setenv("PATH", str(tools))

    command = driver_command(Pin(tmp_path / "pin", FAKE_PIN_COMMIT), tmp_path / "driver.py")

    assert command == [str(uv), "run", "--project", str(tmp_path / "pin"), "python", str(tmp_path / "driver.py")]
    uv.unlink()
    with pytest.raises(RecordingError, match="the uv command must be on PATH"):
        driver_command(Pin(tmp_path / "pin", FAKE_PIN_COMMIT), tmp_path / "driver.py")


def test_run_driver_returns_the_cases(tmp_path):
    command = _script(
        tmp_path,
        "import json, sys",
        "request = json.load(open(sys.argv[1]))",
        "sys.stdout.write(json.dumps({'cases': [{'id': c['id'], 'returned': 1} for c in request['cases']]}))",
    )

    cases = run_driver("launcher", command, _request(tmp_path, ("a", "b")), tmp_path, dict(os.environ))

    assert cases == [{"id": "a", "returned": 1}, {"id": "b", "returned": 1}]


def test_run_driver_gives_the_driver_no_stdin_and_its_own_session(tmp_path):
    command = _script(
        tmp_path,
        "import json, os, sys",
        "answer = {'id': 'x', 'stdin_empty': sys.stdin.read() == '', 'own_session': os.getsid(0) == os.getpid()}",
        "sys.stdout.write(json.dumps({'cases': [answer]}))",
    )

    cases = run_driver("launcher", command, _request(tmp_path), tmp_path, dict(os.environ))

    assert (cases[0]["stdin_empty"], cases[0]["own_session"]) == (True, True)


@pytest.mark.parametrize(
    "name, lines, timeout, words",
    [
        pytest.param(
            "launcher",
            ["import sys", "sys.stderr.write('driver broke\\n')", "sys.exit(1)"],
            30,
            ["the launcher driver exited 1", "driver broke"],
            id="a driver that exits 1 is named with its stderr",
        ),
        pytest.param(
            "launcher",
            ["import sys", "sys.stdout.write('not json')"],
            30,
            ["the launcher driver printed no cases: not json"],
            id="junk on stdout is named",
        ),
        pytest.param(
            "launcher",
            ["import sys", 'sys.stdout.write(\'{"cases": [{"id": "other"}]}\')'],
            30,
            ["the launcher driver answered for ['other'], asked for ['x']"],
            id="answers for other ids are named",
        ),
        pytest.param(
            "launcher",
            ["import time", "time.sleep(30)"],
            1,
            ["the launcher driver did not finish within 1 seconds"],
            id="a driver past its timeout is named",
        ),
        pytest.param(
            "launcher",
            [
                "import subprocess, sys, time",
                "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'])",
                "time.sleep(30)",
            ],
            1,
            ["did not finish within 1 seconds"],
            id="a driver whose child holds its output is killed with its whole group",
        ),
        pytest.param(
            "steps",
            ["import sys", "sys.stderr.write('steps broke\\n')", "sys.exit(3)"],
            30,
            ["the steps driver exited 3", "steps broke"],
            id="the steps driver is named as the steps driver",
        ),
    ],
)
def test_run_driver_failures_are_named(tmp_path, name, lines, timeout, words):
    command = _script(tmp_path, *lines)
    started = time.monotonic()

    with pytest.raises(RecordingError) as caught:
        run_driver(name, command, _request(tmp_path), tmp_path, dict(os.environ), timeout=timeout)

    assert [word for word in words if word not in str(caught.value)] == []
    assert time.monotonic() - started < 10


def test_main_writes_a_seam_recording_twice_masked(tmp_path, faked_seam, capsys):
    _driver(tmp_path)

    code = main([], {})

    path = tmp_path / "rec" / "seams" / "launcher.json"
    text = path.read_text(encoding="utf-8")
    calls = _calls(tmp_path)
    assert code == 0, capsys.readouterr().err
    assert capsys.readouterr().out == f"recorded launcher -> {path}\n"
    assert text == dump(load(path))
    assert "<duration>" in text
    assert "<tmp>/work/x/stdout.log" in text
    assert "/tmp/" not in text
    assert load(path)["am"] == {"commit": FAKE_PIN_COMMIT}
    assert load(path)["cases"][0]["given"] == {"argv": ["<python>"]}
    assert len(calls) == 2
    assert calls[0]["work"] != calls[1]["work"]
    assert [call["keys"] for call in calls] == [["call", "given", "id"], ["call", "given", "id"]]
    for call in calls:
        folder = os.path.dirname(call["work"])
        assert os.path.realpath(call["cwd"]) == os.path.realpath(folder)
        assert call["xdg"] == {
            "XDG_DATA_HOME": os.path.join(folder, "data"),
            "XDG_CONFIG_HOME": os.path.join(folder, "config"),
            "XDG_STATE_HOME": os.path.join(folder, "state"),
        }
    assert list((tmp_path / "tmp").iterdir()) == []


def test_main_fails_when_the_two_passes_differ(tmp_path, faked_seam, capsys):
    _driver(tmp_path, drifts=True)
    old = tmp_path / "rec" / "seams" / "launcher.json"
    old.parent.mkdir(parents=True)
    old.write_text("old\n", encoding="utf-8")

    code = main([], {})

    err = capsys.readouterr().err
    assert code == 1
    assert "launcher: the two passes differ" in err
    assert "pass 1" in err
    assert "pass 2" in err
    assert old.read_text(encoding="utf-8") == "old\n"
    assert list((tmp_path / "tmp").iterdir()) == []


def test_main_fails_a_seam_whose_cases_fail_their_checks(tmp_path, faked_seam, monkeypatch, capsys):
    _driver(tmp_path)
    seam = seam_recorder.SEAMS["launcher"]
    monkeypatch.setattr(seam_recorder, "SEAMS", {"launcher": Seam(seam.driver, seam.cases, lambda value: ["x: broken"])})

    code = main([], {})

    assert code == 1
    assert "launcher: x: broken" in capsys.readouterr().err
    assert len(_calls(tmp_path)) == 1
    assert not (tmp_path / "rec").exists()


def test_main_fails_a_seam_whose_masking_would_merge_keys(tmp_path, faked_seam, capsys):
    _driver(tmp_path, observed="{'2026-11-30T11:58:05.5Z': 1, '2026-11-30T11:58:05.500000Z': 2}")

    code = main([], {})

    err = capsys.readouterr().err
    assert code == 1
    assert err.startswith("launcher: masking")
    assert not (tmp_path / "rec").exists()


def test_main_fails_when_the_pin_moves(tmp_path, faked_seam, monkeypatch, capsys):
    _driver(tmp_path)
    pins = iter([Pin(tmp_path, FAKE_PIN_COMMIT), Pin(tmp_path, "74cc2a0" + "1" * 33)])
    monkeypatch.setattr(seam_recorder, "pin_checkout", lambda environ: next(pins))

    code = main([], {})

    assert code == 1
    assert "launcher: the pin moved from" in capsys.readouterr().err
    assert not (tmp_path / "rec").exists()


def test_main_refuses_an_unknown_seam(capsys):
    code = main(["nope"], {"UNLIT_PIN_AM": "/nowhere"})

    assert code == 2
    assert "unknown seam: nope; known: launcher" in capsys.readouterr().err


def test_each_seam_has_its_timeout(tmp_path, faked_seam, monkeypatch, capsys):
    assert SEAMS["launcher"].timeout == DRIVER_TIMEOUT
    _script(tmp_path, "import time", "time.sleep(30)")
    seam = seam_recorder.SEAMS["launcher"]
    monkeypatch.setattr(seam_recorder, "SEAMS", {"launcher": Seam(seam.driver, seam.cases, seam.failures, timeout=1)})
    started = time.monotonic()

    code = main([], {})

    assert code == 1
    assert "launcher: the launcher driver did not finish within 1 seconds" in capsys.readouterr().err
    assert time.monotonic() - started < 10


def test_main_without_the_pin_names_the_variable(capsys):
    code = main([], {})

    err = capsys.readouterr().err
    assert code == 1
    assert "UNLIT_PIN_AM" in err
    assert "python -m tests.scenario.seam_recorder" in err


def test_passes_differ():
    first = "".join(f"line {n}\n" for n in range(50))
    second = "".join(f"other {n}\n" for n in range(50))

    differ = passes_differ(first, second)

    assert passes_differ(first, first) is None
    assert differ.startswith("the two passes differ:\n")
    assert "pass 1" in differ
    assert len(differ.splitlines()) - 1 <= DIFF_LINES
