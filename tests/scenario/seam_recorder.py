"""Recording seams of `am`: a driver run with the pin's interpreter calls one seam's public functions, twice, masked.

Each seam runs its driver twice, each time in a fresh temporary folder, and masks both answers; the seam recording is
written only when both answers pass the seam's checks and their masked texts are identical, and otherwise nothing is
written for it. Started by the seam record command, never by `pytest`:

    UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin uv run python -m tests.scenario.seam_recorder [SEAM ...]
"""

import json
import math
import os
import shutil
import signal
import subprocess
import sys
import tempfile
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from tests.scenario import seam_recording
from tests.scenario.drive import AM_VARIABLE_PREFIX, UV_SETTINGS
from tests.scenario.masking import MaskError, mask
from tests.scenario.recorder import (
    PIN_VARIABLE,
    RECORD_COMMAND,
    Pin,
    RecordingError,
    passes_differ,
    pin_checkout,
)
from tests.scenario.recording import PIN_COMMIT, dump
from tests.scenario.sandbox import GIT_VARIABLE_PREFIX, write_git_config
from tests.scenario.steps_cases import STEPS_CASES, steps_failures

PYTHON_TOKEN = "<python>"
"""Stands for the pin's interpreter: the driver expands it in what it is given and writes it in place of the interpreter."""

CASE_TOKEN = "<case>"
"""Stands for a case's own folder, which the driver makes; expanded in what the driver is given."""

RUN_CALLS = frozenset({"run_direct", "run_bwrap", "run_unshare"})
"""The calls that run a process and return an `Outcome`."""

STEP_CALLS = frozenset({"probe", "resolve_isolation"})
"""The calls whose case is a list of steps, each answered on its own."""

CALLS = RUN_CALLS | STEP_CALLS | {"wrap_argv", "get_launcher", "launchers", "kill_tree", "default_probe_runner"}
"""Every call the launcher driver supports."""

GRANDCHILD = "\n".join(
    [
        "import fcntl, sys, time",
        "handle = open(sys.argv[1], 'w')",
        "fcntl.flock(handle, fcntl.LOCK_EX)",
        "open(sys.argv[2], 'w').close()",
        "time.sleep(60)",
    ]
)
"""The tree cases' grandchild: holds the lock, makes the ready file, sleeps; dies only when its tree is killed."""

TREE_CHILD = "\n".join(
    [
        "import os, subprocess, sys, time",
        f"subprocess.Popen([sys.executable, '-c', {GRANDCHILD!r}, sys.argv[1], sys.argv[2]])",
        "while not os.path.exists(sys.argv[2]):",
        "    time.sleep(0.05)",
        "print('started', flush=True)",
        "time.sleep(60)",
    ]
)
"""The tree cases' child: starts the grandchild, waits until it holds the lock, says so, sleeps."""


def _python(code: str) -> list[str]:
    return [PYTHON_TOKEN, "-c", code]


def _run(case_id: str, call: str, argv: list[str], expect: str, **given: object) -> dict:
    defaults = {"argv": argv, "cwd": CASE_TOKEN, "timeout": 30, "stdout_path": f"{CASE_TOKEN}/stdout.log"}
    return {"id": case_id, "call": call, "given": {**defaults, **given}, "expect": expect}


def _tree(case_id: str, call: str) -> dict:
    argv = [*_python(TREE_CHILD), f"{CASE_TOKEN}/lock", f"{CASE_TOKEN}/ready"]
    return _run(case_id, call, argv, "returned", timeout=2.0, lock=f"{CASE_TOKEN}/lock", ready=f"{CASE_TOKEN}/ready")


def _wrap(case_id: str, mode: str, argv: list[str], expect: str) -> dict:
    return {"id": case_id, "call": "wrap_argv", "given": {"mode": mode, "argv": argv, "cwd": f"{CASE_TOKEN}/missing"}, "expect": expect}


def _steps(case_id: str, call: str, steps: list[dict], expect: list[str]) -> dict:
    return {"id": case_id, "call": call, "given": {"steps": steps}, "expect": expect}


def _probe(mode: str, runner: dict) -> dict:
    return {"mode": mode, "runner": runner}


def _resolve(requested: str, runner: dict) -> dict:
    return {"requested": requested, "runner": runner}


def _exits(bwrap: int, unshare: int) -> dict:
    return {"bwrap": {"exit": bwrap}, "unshare": {"exit": unshare}}


AWKWARD = ["prog", "", "a b", "$HOME", "'q'", "--", "ü"]
"""An argv whose elements a shell would split, expand or quote; a launcher passes each through as it is."""

LAUNCHER_CASES: list[dict] = [
    _run("direct_exit_zero_captures_stdout", "run_direct", _python("print('hello')"), "returned"),
    _run(
        "direct_stderr_is_merged_into_the_log",
        "run_direct",
        _python("import sys; sys.stdout.write('out\\n'); sys.stdout.flush(); sys.stderr.write('err\\n'); sys.stderr.flush()"),
        "returned",
    ),
    _run("direct_non_zero_exit_is_a_value", "run_direct", _python("import sys; sys.exit(3)"), "returned"),
    _run(
        "direct_timeout_keeps_the_partial_log",
        "run_direct",
        _python("import time; print('started', flush=True); time.sleep(60)"),
        "returned",
        timeout=1.0,
    ),
    _tree("direct_timeout_kills_the_tree", "run_direct"),
    _run("direct_runs_in_its_cwd", "run_direct", _python("import os; print(os.getcwd())"), "returned"),
    _run("direct_missing_cwd_is_refused", "run_direct", _python("pass"), "raised", cwd=f"{CASE_TOKEN}/missing"),
    _run(
        "direct_file_cwd_is_refused",
        "run_direct",
        _python("pass"),
        "raised",
        files={f"{CASE_TOKEN}/a-file": ""},
        cwd=f"{CASE_TOKEN}/a-file",
    ),
    _run("direct_zero_timeout_is_refused", "run_direct", _python("pass"), "raised", timeout=0),
    _run("direct_negative_timeout_is_refused", "run_direct", _python("pass"), "raised", timeout=-1.0),
    _run("direct_nan_timeout_is_refused", "run_direct", _python("pass"), "raised", timeout="nan"),
    _run("direct_empty_argv_is_refused", "run_direct", [], "raised"),
    _run("direct_missing_executable_raises", "run_direct", ["unlit-no-such-program"], "raised"),
    _run(
        "direct_stdin_is_at_eof",
        "run_direct",
        _python("import sys; print('stdin gave', repr(sys.stdin.read()))"),
        "returned",
        stdin="y\n",
    ),
    _run(
        "direct_old_log_is_truncated",
        "run_direct",
        _python("print('this attempt')"),
        "returned",
        files={f"{CASE_TOKEN}/stdout.log": "output from the attempt before the crash\n"},
    ),
    _run(
        "direct_on_spawn_sees_the_live_process",
        "run_direct",
        _python("import time; time.sleep(0.1); print('done')"),
        "returned",
        on_spawn="record",
    ),
    _run("direct_no_on_spawn_is_plain", "run_direct", _python("print('plain')"), "returned", on_spawn=None),
    _run(
        "direct_raising_on_spawn_kills_the_child",
        "run_direct",
        _python("import time; time.sleep(60)"),
        "raised",
        timeout=120,
        on_spawn="raise",
    ),
    {"id": "kill_tree_spares_the_own_group", "call": "kill_tree", "given": {"process": "own-group"}, "expect": "returned"},
    *[
        {"id": f"get_launcher_{kind}", "call": "get_launcher", "given": {"kind": kind}, "expect": "returned"}
        for kind in ("direct", "bwrap", "unshare")
    ],
    {"id": "get_launcher_container_is_refused", "call": "get_launcher", "given": {"kind": "container"}, "expect": "raised"},
    {"id": "get_launcher_unknown_is_refused", "call": "get_launcher", "given": {"kind": "docker"}, "expect": "raised"},
    {"id": "launchers_map", "call": "launchers", "given": {}, "expect": "returned"},
    *[_wrap(f"wrap_{mode}", mode, ["claude", "-p", "x"], "returned") for mode in ("bwrap", "unshare", "direct")],
    *[_wrap(f"wrap_awkward_{mode}", mode, AWKWARD, "returned") for mode in ("bwrap", "unshare", "direct")],
    *[_wrap(f"wrap_empty_argv_{mode}", mode, [], "raised") for mode in ("bwrap", "unshare", "direct")],
    _wrap("wrap_container_is_refused", "container", ["claude", "-p", "x"], "raised"),
    _wrap("wrap_unknown_is_refused", "docker", ["claude", "-p", "x"], "raised"),
    *[_run(f"{mode}_exit_zero_captures_stdout", f"run_{mode}", _python("print('hello')"), "returned") for mode in ("bwrap", "unshare")],
    *[_tree(f"{mode}_timeout_kills_the_tree", f"run_{mode}") for mode in ("bwrap", "unshare")],
    *[_run(f"{mode}_empty_argv_is_refused", f"run_{mode}", [], "raised") for mode in ("bwrap", "unshare")],
    *[_steps(f"probe_available_{mode}", "probe", [_probe(mode, {mode: {"exit": 0}})], ["returned"]) for mode in ("bwrap", "unshare")],
    _steps("probe_non_zero_names_argv_and_code", "probe", [_probe("bwrap", {"bwrap": {"exit": 1}})], ["returned"]),
    _steps("probe_missing_binary_is_a_reason", "probe", [_probe("bwrap", {"bwrap": {"raise": "FileNotFoundError"}})], ["returned"]),
    _steps("probe_permission_denied_is_a_reason", "probe", [_probe("bwrap", {"bwrap": {"raise": "PermissionError"}})], ["returned"]),
    _steps("probe_timeout_is_a_reason", "probe", [_probe("bwrap", {"bwrap": {"raise": "TimeoutExpired"}})], ["returned"]),
    _steps(
        "probe_other_error_propagates_uncached",
        "probe",
        [_probe("bwrap", {"bwrap": {"raise": "RuntimeError"}}), _probe("bwrap", {"bwrap": {"exit": 0}})],
        ["raised", "returned"],
    ),
    _steps(
        "probe_caches_a_failure",
        "probe",
        [_probe("bwrap", {"bwrap": {"exit": 1}}), _probe("bwrap", {"bwrap": {"exit": 0}})],
        ["returned", "returned"],
    ),
    *[_steps(f"probe_refuses_{mode}", "probe", [_probe(mode, {})], ["raised"]) for mode in ("direct", "container", "docker")],
    _steps("probe_killed_by_a_signal", "probe", [_probe("unshare", {"unshare": {"exit": -9}})], ["returned"]),
    _steps("probe_runner_mutating_argv", "probe", [_probe("bwrap", {"bwrap": {"exit": 1, "mutate": True}})], ["returned"]),
    {
        "id": "default_runner_returns_the_exit_code",
        "call": "default_probe_runner",
        "given": {"argv": _python("import sys; sys.exit(3)")},
        "expect": "returned",
    },
    {
        "id": "default_runner_missing_binary_raises",
        "call": "default_probe_runner",
        "given": {"argv": ["unlit-no-such-program"]},
        "expect": "raised",
    },
    {
        "id": "default_runner_root_and_stdin_eof",
        "call": "default_probe_runner",
        "given": {"argv": _python("import os, sys; sys.exit(0 if os.getcwd() == '/' and sys.stdin.read() == '' else 4)")},
        "expect": "returned",
    },
    {
        "id": "default_runner_gives_up_on_a_hung_probe",
        "call": "default_probe_runner",
        "given": {"argv": _python("import time; time.sleep(30)")},
        "expect": "raised",
    },
    {
        "id": "default_runner_own_session",
        "call": "default_probe_runner",
        "given": {"argv": _python("import os, sys; sys.exit(0 if os.getsid(0) == os.getpid() else 5)")},
        "expect": "returned",
    },
    _steps("auto_takes_bwrap", "resolve_isolation", [_resolve("auto", _exits(0, 0))], ["returned"]),
    _steps("auto_falls_back_to_unshare", "resolve_isolation", [_resolve("auto", _exits(1, 0))], ["returned"]),
    _steps("auto_lands_on_direct_with_a_warning", "resolve_isolation", [_resolve("auto", _exits(1, 1))], ["returned"]),
    _steps("none_probes_nothing", "resolve_isolation", [_resolve("none", {})], ["returned"]),
    _steps("explicit_bwrap_unavailable_raises", "resolve_isolation", [_resolve("bwrap", _exits(1, 0))], ["raised"]),
    _steps("explicit_unshare_unavailable_raises", "resolve_isolation", [_resolve("unshare", _exits(0, 1))], ["raised"]),
    _steps("explicit_bwrap_available", "resolve_isolation", [_resolve("bwrap", _exits(0, 1))], ["returned"]),
    *[
        _steps(f"unknown_request_{label}", "resolve_isolation", [_resolve(requested, {})], ["raised"])
        for label, requested in (("direct", "direct"), ("container", "container"), ("empty", ""), ("upper_auto", "AUTO"))
    ],
    _steps(
        "resolve_twice_probes_once",
        "resolve_isolation",
        [_resolve("auto", _exits(1, 0)), _resolve("auto", _exits(1, 0))],
        ["returned", "returned"],
    ),
]
"""Every case of the launcher seam, in the order the driver runs them; `expect` stays here and is never sent or recorded."""


def _kind(answer: dict) -> str:
    return "raised" if answer.get("raised") is not None else "returned"


def _shown(answer: dict) -> str:
    raised = answer.get("raised")
    if raised is not None:
        return f"raised {raised['type']}: {raised['message']}"
    return f"returned {answer.get('returned')!r}"


def _outcome_failures(case_id: str, outcome: object) -> list[str]:
    if not isinstance(outcome, dict):
        return [f"{case_id}: returned {outcome!r}, not an Outcome"]
    failures = []
    if (outcome.get("exit_code") is None) != (outcome.get("timed_out") is True):
        failures.append(f"{case_id}: timed_out is {outcome.get('timed_out')!r} with exit_code {outcome.get('exit_code')!r}")
    duration = outcome.get("duration")
    positive = type(duration) in (int, float) and math.isfinite(duration) and duration > 0
    if duration != "<duration>" and not positive:
        failures.append(f"{case_id}: duration {duration!r} is neither <duration> nor a positive finite number")
    return failures


def _expected(case_id: str, observed: dict, key: str, value: object) -> list[str]:
    if observed.get(key) != value:
        return [f"{case_id}: {key} is {observed.get(key)!r}, expected {value!r}"]
    return []


def _case_failures(case: dict, answer: dict) -> list[str]:
    case_id, call, observed = case["id"], case["call"], answer.get("observed") or {}
    returned, raised = answer.get("returned"), answer.get("raised")
    if call in STEP_CALLS:
        if raised is not None:
            return [f"{case_id}: expected steps, got {_shown(answer)}"]
        steps = returned if isinstance(returned, list) else []
        failures = []
        if len(steps) != len(case["expect"]):
            failures.append(f"{case_id}: {len(steps)} steps answered, expected {len(case['expect'])}")
        for index, (expect, step) in enumerate(zip(case["expect"], steps, strict=False)):
            if _kind(step) != expect:
                failures.append(f"{case_id}: step {index}: expected {expect}, got {_shown(step)}")
        return failures
    if _kind(answer) != case["expect"]:
        return [f"{case_id}: expected {case['expect']}, got {_shown(answer)}"]
    failures = []
    if call in RUN_CALLS and raised is None:
        failures += _outcome_failures(case_id, returned)
    if case_id.endswith("_timeout_kills_the_tree"):
        failures += _expected(case_id, returned or {}, "timed_out", True)
        failures += _expected(case_id, observed, "ready", True)
        failures += _expected(case_id, observed, "tree_gone", True)
    if case_id == "direct_timeout_keeps_the_partial_log":
        failures += _expected(case_id, returned or {}, "timed_out", True)
        failures += _expected(case_id, observed, "log", "started\n")
    log = observed.get("log") or ""
    if case_id == "direct_stdin_is_at_eof" and "stdin gave ''" not in log:
        failures.append(f"{case_id}: log {log!r} does not hold stdin gave ''")
    if case_id == "direct_old_log_is_truncated" and ("this attempt" not in log or "before the crash" in log):
        failures.append(f"{case_id}: log {log!r} is not only this attempt's")
    if case_id == "direct_on_spawn_sees_the_live_process":
        failures += _expected(case_id, observed, "spawn_calls", 1)
        failures += _expected(case_id, observed, "spawn_saw_live_process", True)
        failures += _expected(case_id, observed, "spawn_returncode", 0)
    if case_id == "direct_raising_on_spawn_kills_the_child":
        failures += _expected(case_id, observed, "spawn_calls", 1)
        failures += _expected(case_id, observed, "child_exited", True)
        failures += _expected(case_id, answer, "raised", {"type": "RuntimeError", "message": "hook broke"})
    if case_id == "kill_tree_spares_the_own_group":
        failures += _expected(case_id, observed, "killed", True)
        failures += _expected(case_id, observed, "waited", True)
    if call == "wrap_argv" and raised is None:
        failures += _expected(case_id, observed, "input_unchanged", True)
        if case_id == "wrap_direct":
            failures += _expected(case_id, observed, "new_list", True)
    return failures


def launcher_failures(value: dict) -> list[str]:
    """Every check of `LAUNCHER_CASES` the driver's answer `value` (`{"cases": [...]}`, raw or masked) fails; empty when it passed.

    Each line starts with the id of the case it is about. Answers for other ids, or in another order, give one line
    naming the first difference and nothing else.
    """
    answers = value["cases"]
    asked = [case["id"] for case in LAUNCHER_CASES]
    got = [answer.get("id") for answer in answers]
    if got != asked:
        index = next((i for i, (a, b) in enumerate(zip(got, asked, strict=False)) if a != b), min(len(got), len(asked)))
        if index < len(got):
            expected = asked[index] if index < len(asked) else "no case"
            return [f"{got[index]}: answered at position {index}, where {expected} was asked"]
        return [f"{asked[index]}: not answered"]
    failures = []
    for case, answer in zip(LAUNCHER_CASES, answers, strict=True):
        failures += _case_failures(case, answer)
    return failures


SEAM_COMMAND = f"{PIN_VARIABLE}=<a clean checkout of am at {PIN_COMMIT}> uv run python -m tests.scenario.seam_recorder [SEAM ...]"
"""The one command that records seams."""

DRIVER_TIMEOUT = 300
"""Seconds one launcher driver run may take before recording fails."""

STEPS_TIMEOUT = 1200
"""Seconds one steps driver run may take before recording fails: it builds a few hundred repositories."""

SEAM_GIT_DATE = "2026-01-01T00:00:00 +0000"
"""The author and committer date of every commit a driver makes, so both passes make the same shas."""

XDG_FOLDERS = (("XDG_DATA_HOME", "data"), ("XDG_CONFIG_HOME", "config"), ("XDG_STATE_HOME", "state"))
"""The data folders a driver run is given, each a subfolder of the pass's temporary folder."""

STDERR_LINES = 20
"""The most lines of a failed driver's stderr a failure shows."""

STDOUT_CHARACTERS = 200
"""The most characters of a driver's unreadable stdout a failure shows."""


@dataclass(frozen=True)
class Seam:
    """One seam of `am`: the driver that calls it, the cases it is given, and the checks their answers must pass."""

    driver: Path
    cases: list[dict]
    failures: Callable[[dict], list[str]]
    timeout: float = DRIVER_TIMEOUT


SEAMS: dict[str, Seam] = {
    "launcher": Seam(Path(__file__).with_name("seams") / "launcher_driver.py", LAUNCHER_CASES, launcher_failures),
    "steps": Seam(Path(__file__).with_name("seams") / "steps_driver.py", STEPS_CASES, steps_failures, timeout=STEPS_TIMEOUT),
}
"""Every seam, by name, in the order the seam record command records them."""


def seam_environment(environ: Mapping[str, str], folder: Path) -> dict[str, str]:
    """`environ` without `VIRTUAL_ENV`, every `AM_` and every `GIT_` variable, with `UV_SETTINGS`, the XDG data folders and git's
    own config inside `folder`.

    `XDG_DATA_HOME`, `XDG_CONFIG_HOME` and `XDG_STATE_HOME` name `folder/data`, `folder/config` and `folder/state`, which
    are created. `GIT_CONFIG_GLOBAL` names `folder/gitconfig` (the sandbox's identity, no signing), `GIT_CONFIG_NOSYSTEM`
    is `1`, `GIT_AUTHOR_DATE` and `GIT_COMMITTER_DATE` are `SEAM_GIT_DATE`, and `TMPDIR` names `folder/scratch`, which is
    created. `XDG_CACHE_HOME`, `UV_CACHE_DIR` and `PATH` pass through as they are.
    """
    env = {
        name: value
        for name, value in environ.items()
        if name != "VIRTUAL_ENV" and not name.startswith(AM_VARIABLE_PREFIX) and not name.startswith(GIT_VARIABLE_PREFIX)
    }
    env.update(UV_SETTINGS)
    for name, subfolder in XDG_FOLDERS:
        path = folder / subfolder
        path.mkdir(parents=True, exist_ok=True)
        env[name] = str(path)
    scratch = folder / "scratch"
    scratch.mkdir(parents=True, exist_ok=True)
    env["TMPDIR"] = str(scratch)
    env["GIT_CONFIG_GLOBAL"] = str(write_git_config(folder / "gitconfig"))
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    env["GIT_AUTHOR_DATE"] = SEAM_GIT_DATE
    env["GIT_COMMITTER_DATE"] = SEAM_GIT_DATE
    return env


def driver_command(pin: Pin, driver: Path) -> list[str]:
    """`uv run --project <pin> python <driver>`, with `uv` found on `PATH`; no `uv` there raises `RecordingError`."""
    uv = shutil.which("uv")
    if uv is None:
        raise RecordingError("the uv command must be on PATH to record against am")
    return [uv, "run", "--project", str(pin.folder), "python", str(driver)]


def run_driver(
    name: str, command: Sequence[str], request: Path, cwd: Path, env: Mapping[str, str], timeout: float = DRIVER_TIMEOUT
) -> list[dict]:
    """Run the seam `name`'s driver `command` with the `request` file's path in `cwd` with `env`, in a session of its own, and
    return the cases it printed.

    Its stdin is empty. Past `timeout` seconds its whole process group is killed. A timeout, a non-zero exit, stdout
    that is not one object with a `cases` list, or answers for other ids than the request's raise `RecordingError`
    naming `the <name> driver`.
    """
    process = subprocess.Popen(
        [*command, str(request)],
        cwd=cwd,
        env=dict(env),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    try:
        stdout, stderr = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired as error:
        os.killpg(process.pid, signal.SIGKILL)
        process.communicate()
        raise RecordingError(f"the {name} driver did not finish within {timeout} seconds") from error
    if process.returncode != 0:
        tail = "\n".join(stderr.splitlines()[-STDERR_LINES:])
        raise RecordingError(f"the {name} driver exited {process.returncode}: {tail}")
    try:
        printed = json.loads(stdout)
    except json.JSONDecodeError:
        printed = None
    cases = printed.get("cases") if isinstance(printed, dict) else None
    if not isinstance(cases, list) or not all(isinstance(case, dict) for case in cases):
        raise RecordingError(f"the {name} driver printed no cases: {stdout[:STDOUT_CHARACTERS]}")
    asked = [case["id"] for case in json.loads(request.read_text(encoding="utf-8"))["cases"]]
    answered = [case.get("id") for case in cases]
    if answered != asked:
        raise RecordingError(f"the {name} driver answered for {answered}, asked for {asked}")
    return cases


def _masked_pass(name: str, pin: Pin, environ: Mapping[str, str]) -> dict:
    seam = SEAMS[name]
    with tempfile.TemporaryDirectory(prefix=f"unlit-seam-{name}-") as folder:
        root = Path(folder)
        request = root / "request.json"
        sent = [{key: case[key] for key in ("id", "call", "given")} for case in seam.cases]
        request.write_text(json.dumps({"work": str(root / "work"), "cases": sent}), encoding="utf-8")
        cases = run_driver(name, driver_command(pin, seam.driver), request, root, seam_environment(environ, root), seam.timeout)
        failures = seam.failures({"cases": cases})
        if failures:
            raise RecordingError(failures[0])
        masked = mask({"cases": cases}, root)
    after = pin_checkout(environ)
    if after != pin:
        raise RecordingError(f"the pin moved from {pin.commit} to {after.commit} while {name} ran")
    value = {**masked, "format": seam_recording.SEAM_FORMAT, "seam": name, "am": {"commit": pin.commit}}
    found = seam_recording.problems(value, name)
    if found:
        raise RecordingError("the recording is malformed: " + "; ".join(found))
    return value


def record_seam(name: str, pin: Pin, environ: Mapping[str, str]) -> Path:
    """Run the seam `name`'s driver twice, each time in a fresh temporary folder, mask both, and write the seam recording.

    Returns the written path. After each pass the pin is checked again. Both temporary folders are removed whether the
    passes succeeded or not. A failing check, a moved pin, a malformed value, or two masked passes whose texts differ
    raise `RecordingError` or `MaskError` and write nothing; a failing first pass stops before the second.
    """
    first = dump(_masked_pass(name, pin, environ))
    second = dump(_masked_pass(name, pin, environ))
    differ = passes_differ(first, second)
    if differ is not None:
        raise RecordingError(differ)
    seam_recording.SEAMS_DIR.mkdir(parents=True, exist_ok=True)
    path = seam_recording.SEAMS_DIR / f"{name}.json"
    path.write_text(first, encoding="utf-8")
    return path


def main(argv: Sequence[str], environ: Mapping[str, str]) -> int:
    """Record the seams named in `argv` (every one when empty); return 0, 1 when one failed, 2 for an unknown name."""
    names = list(argv) or list(SEAMS)
    for name in names:
        if name not in SEAMS:
            sys.stderr.write(f"unknown seam: {name}; known: {', '.join(SEAMS)}\n")
            return 2
    try:
        pin = pin_checkout(environ)
    except RecordingError as error:
        sys.stderr.write(f"{str(error).replace(RECORD_COMMAND, SEAM_COMMAND)}\n")
        return 1
    failed = False
    for name in names:
        try:
            path = record_seam(name, pin, environ)
        except (RecordingError, MaskError) as error:
            sys.stderr.write(f"{name}: {error}\n")
            failed = True
        else:
            sys.stdout.write(f"recorded {name} -> {path}\n")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:], os.environ))
