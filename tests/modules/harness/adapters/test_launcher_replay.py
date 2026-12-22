"""The launcher's seam recording, replayed against the launchers, `ChildProcesses.kill_tree` and the probe runner: every
case but the probes and the resolves, and the check that every recorded case has a replay."""

import dataclasses
import fcntl
import os
import re
from collections import Counter
from pathlib import Path

import pytest

from tests.modules.harness.launcher_recording import CASES, REPLAYED_CALLS, Case, cases, expand
from unlit.infra.child_processes import ChildProcesses
from unlit.modules.harness.adapters.direct_launcher import DirectLauncher
from unlit.modules.harness.adapters.isolating_launcher import IsolatingLauncher
from unlit.modules.harness.adapters.launchers import Launchers
from unlit.modules.harness.adapters.subprocess_probe_runner import PROBE_TIMEOUT, SubprocessProbeRunner
from unlit.modules.harness.domain.errors import ProbeTimedOutError, UnsupportedLauncherError
from unlit.modules.harness.domain.launcher_form import SEAM_REASON, LauncherForm
from unlit.modules.harness.domain.outcome import Outcome

ERRORS = {error.__name__: error for error in (ValueError, NotADirectoryError, FileNotFoundError, RuntimeError)}

RECORDED_COUNTS = {
    "run_direct": 18, "kill_tree": 1, "get_launcher": 5, "launchers": 1, "wrap_argv": 11, "run_bwrap": 3,
    "run_unshare": 3, "probe": 13, "default_probe_runner": 5, "resolve_isolation": 12,
}

HUNG_PROBE = "default_runner_gives_up_on_a_hung_probe"
HUNG_PROBE_TIMEOUT = 0.1
HUNG_PROBE_MESSAGE = "probe timed out after 0.1s"

MODES = {"run_bwrap": "bwrap", "run_unshare": "unshare"}


class Ticks:
    """A monotonic clock that returns the given readings in order and fails the test when read once more."""

    def __init__(self, *readings: float) -> None:
        self._readings = list(readings)

    def __call__(self) -> float:
        if not self._readings:
            pytest.fail("the clock was read once more than the case allows")
        return self._readings.pop(0)


class StandInProcess:
    """Stands in for a started child process; nothing runs."""


class StandInChildProcesses:
    """Stands in for `ChildProcesses`; nothing is started. `start` records the argv and returns a `StandInProcess`,
    `wait` answers `exit_code` (`None` is a timeout), `kill_tree` records the process, `usage` answers `None`."""

    def __init__(self, exit_code: int | None) -> None:
        self.exit_code = exit_code
        self.started: list[list[str]] = []
        self.killed: list[StandInProcess] = []

    def start(self, argv: list[str], *, cwd: Path, stdout_path: Path) -> StandInProcess:
        self.started.append(list(argv))
        return StandInProcess()

    def wait(self, process: StandInProcess, timeout: float) -> int | None:
        return self.exit_code

    def kill_tree(self, process: StandInProcess) -> None:
        self.killed.append(process)

    def usage(self, process: StandInProcess) -> None:
        return None


class OwnGroupProcess:
    """Stands in for a child process in this process's own group: `kill` and `wait` only record that they ran."""

    def __init__(self) -> None:
        self.pid = os.getpid()
        self.returncode: int | None = None
        self.killed = False
        self.waited = False

    def kill(self) -> None:
        self.killed = True

    def wait(self) -> None:
        self.waited = True


class SpawnHook:
    """The recorded `on_spawn`: `record` notes the live process, `raise` keeps it and raises `RuntimeError("hook broke")`."""

    def __init__(self, kind: str) -> None:
        self.kind = kind
        self.calls = 0
        self.process = None
        self.saw_live_process: bool | None = None
        self.args0: str | None = None

    def __call__(self, process) -> None:
        self.calls += 1
        self.process = process
        self.saw_live_process = process.poll() is None
        self.args0 = process.args[0]
        if self.kind == "raise":
            raise RuntimeError("hook broke")


def _folder(tmp_path: Path, case: Case) -> Path:
    folder = tmp_path / case.id
    folder.mkdir()
    return folder


def _timeout(recorded: float | str) -> float:
    return float("nan") if recorded == "nan" else recorded


def _log(path: Path) -> str | None:
    return path.read_text() if path.exists() else None


def _lock_is_free(lock: Path) -> bool:
    with lock.open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        fcntl.flock(handle, fcntl.LOCK_UN)
    return True


def _without_usage(outcome: Outcome) -> Outcome:
    return dataclasses.replace(outcome, usage=None)


def _expected_outcome(case: Case, folder: Path) -> Outcome:
    returned = expand(case.returned, case, folder)
    return Outcome(
        argv=returned["argv"],
        exit_code=returned["exit_code"],
        timed_out=returned["timed_out"],
        duration=1.5,
        stdout_path=Path(returned["stdout_path"]),
    )


def _launchers() -> tuple[Launchers, dict[str, object]]:
    direct = DirectLauncher(StandInChildProcesses(0), Ticks())
    bwrap = IsolatingLauncher(direct, LauncherForm.of("bwrap"))
    unshare = IsolatingLauncher(direct, LauncherForm.of("unshare"))
    named = {"run_direct": direct.run_direct, "run_bwrap": bwrap.run, "run_unshare": unshare.run}
    return Launchers(direct, bwrap, unshare), named


@pytest.mark.parametrize("case", cases("run_direct"))
def test_a_direct_run_answers_what_am_recorded(tmp_path, case: Case):
    folder = _folder(tmp_path, case)
    given = expand(case.given, case, folder)
    for path, text in given.get("files", {}).items():
        Path(path).write_text(text)
    hook = SpawnHook(given["on_spawn"]) if given.get("on_spawn") else None
    launcher = DirectLauncher(ChildProcesses(), Ticks(100.0, 101.5))

    def run() -> Outcome:
        return launcher.run_direct(
            given["argv"], cwd=Path(given["cwd"]), timeout=_timeout(given["timeout"]),
            stdout_path=Path(given["stdout_path"]), on_spawn=hook,
        )

    if case.raised is None:
        assert _without_usage(run()) == _expected_outcome(case, folder)
    else:
        message = expand(case.raised["message"], case, folder)
        with pytest.raises(ERRORS[case.raised["type"]], match=f"^{re.escape(message)}$") as raised:
            run()
        assert type(raised.value).__name__ == case.raised["type"]

    observed = expand(case.observed, case, folder)
    assert _log(Path(given["stdout_path"])) == observed["log"]
    if "ready" in observed:
        assert ((folder / "ready").exists(), _lock_is_free(Path(given["lock"]))) == (
            observed["ready"], observed["tree_gone"],
        )
    if hook is not None and hook.kind == "record":
        assert (hook.calls, hook.saw_live_process, hook.args0, hook.process.returncode) == (
            observed["spawn_calls"], observed["spawn_saw_live_process"], observed["spawn_args0"],
            observed["spawn_returncode"],
        )
    if hook is not None and hook.kind == "raise":
        assert (hook.calls, hook.process.poll() is not None) == (observed["spawn_calls"], observed["child_exited"])


@pytest.mark.parametrize("case", cases("kill_tree"))
def test_kill_tree_spares_the_callers_own_group(case: Case):
    process = OwnGroupProcess()

    ChildProcesses().kill_tree(process)

    assert (process.killed, process.waited) == (case.observed["killed"], case.observed["waited"])


@pytest.mark.parametrize("case", cases("get_launcher"))
def test_get_answers_the_launcher_am_named(case: Case):
    launchers, named = _launchers()

    if case.raised is None:
        assert launchers.get(case.given["kind"]) == named[case.returned]
    else:
        with pytest.raises(UnsupportedLauncherError, match=f"^{re.escape(case.raised['message'])}$") as raised:
            launchers.get(case.given["kind"])
        assert type(raised.value).__name__ == case.raised["type"]


@pytest.mark.parametrize("case", cases("launchers"))
def test_the_launchers_map_is_what_get_answers(case: Case):
    launchers, named = _launchers()

    for kind, name in case.returned.items():
        if name is None:
            with pytest.raises(UnsupportedLauncherError) as raised:
                launchers.get(kind)
            assert raised.value.reason == SEAM_REASON
        else:
            assert launchers.get(kind) == named[name]


@pytest.mark.parametrize("case", cases("run_bwrap", "run_unshare"))
def test_an_isolated_run_answers_what_am_recorded(tmp_path, case: Case):
    folder = _folder(tmp_path, case)
    given = expand(case.given, case, folder)
    processes = StandInChildProcesses(None if case.returned and case.returned["timed_out"] else 0)
    launcher = IsolatingLauncher(DirectLauncher(processes, Ticks(100.0, 101.5)), LauncherForm.of(MODES[case.call]))

    def run() -> Outcome:
        return launcher.run(
            given["argv"], cwd=Path(given["cwd"]), timeout=given["timeout"], stdout_path=Path(given["stdout_path"])
        )

    if case.raised is None:
        expected = _expected_outcome(case, folder)
        assert (_without_usage(run()), processes.started) == (expected, [expected.argv])
        assert len(processes.killed) == (1 if expected.timed_out else 0)
    else:
        with pytest.raises(ValueError, match=f"^{re.escape(case.raised['message'])}$") as raised:
            run()
        assert type(raised.value).__name__ == case.raised["type"]
        assert (processes.started, processes.killed, _log(Path(given["stdout_path"]))) == ([], [], case.observed["log"])


@pytest.mark.parametrize("case", cases("default_probe_runner"))
def test_the_probe_runner_answers_what_am_recorded(tmp_path, case: Case):
    argv = expand(case.given["argv"], case, tmp_path)

    if case.id == HUNG_PROBE:
        with pytest.raises(ProbeTimedOutError, match=f"^{re.escape(HUNG_PROBE_MESSAGE)}$"):
            SubprocessProbeRunner(ChildProcesses(), timeout=HUNG_PROBE_TIMEOUT).run(argv)
    elif case.raised is None:
        assert SubprocessProbeRunner(ChildProcesses(), timeout=PROBE_TIMEOUT).run(argv) == case.returned
    else:
        with pytest.raises(ERRORS[case.raised["type"]], match=f"^{re.escape(case.raised['message'])}$") as raised:
            SubprocessProbeRunner(ChildProcesses(), timeout=PROBE_TIMEOUT).run(argv)
        assert type(raised.value).__name__ == case.raised["type"]


def test_every_recorded_case_is_replayed():
    ids = [case.id for case in CASES]

    assert (len(ids), len(set(ids))) == (72, 72)
    assert Counter(case.call for case in CASES) == RECORDED_COUNTS
    assert set(RECORDED_COUNTS) == REPLAYED_CALLS
