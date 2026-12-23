from pathlib import Path
from typing import get_args

import pytest

from unlit.modules.harness.adapters.direct_launcher import DirectLauncher
from unlit.modules.harness.adapters.isolating_launcher import IsolatingLauncher
from unlit.modules.harness.adapters.launchers import Launchers
from unlit.modules.harness.contract import LauncherMode
from unlit.modules.harness.domain.errors import UnsupportedLauncherError
from unlit.modules.harness.domain.launcher import LauncherFn
from unlit.modules.harness.domain.launcher_form import BWRAP_PREFIX, SEAM_REASON, UNKNOWN_REASON, LauncherForm
from unlit.modules.runs.contract import Launcher


class Ticks:
    """A monotonic clock that returns the given readings in order and fails the test when read once more."""

    def __init__(self, *readings: float) -> None:
        self._readings = list(readings)
        self.reads = 0

    def __call__(self) -> float:
        if not self._readings:
            pytest.fail(f"the clock was read more than {self.reads} times")
        self.reads += 1
        return self._readings.pop(0)


class StubProcess:
    """Stands in for a started child process; nothing runs."""


class StubChildProcesses:
    """Stands in for `ChildProcesses`: `start` records `(argv, cwd, stdout_path)` and returns `process`; `wait` records
    the timeout and answers `0`; `kill_tree` records the process; `usage` answers `None`, as for a process whose use was
    not measured."""

    def __init__(self) -> None:
        self.process = StubProcess()
        self.started: list[tuple[list[str], Path, Path]] = []
        self.waited: list[float] = []
        self.killed: list[StubProcess] = []

    def start(self, argv: list[str], *, cwd: Path, stdout_path: Path) -> StubProcess:
        self.started.append((list(argv), cwd, stdout_path))
        return self.process

    def wait(self, process: StubProcess, timeout: float) -> int:
        self.waited.append(timeout)
        return 0

    def kill_tree(self, process: StubProcess) -> None:
        self.killed.append(process)

    def usage(self, process: StubProcess) -> None:
        return None


def _build(
    processes: StubChildProcesses | None = None,
) -> tuple[DirectLauncher, IsolatingLauncher, IsolatingLauncher, Launchers]:
    direct = DirectLauncher(StubChildProcesses() if processes is None else processes, monotonic=Ticks(100.0, 107.5))
    bwrap = IsolatingLauncher(direct, LauncherForm.of("bwrap"))
    unshare = IsolatingLauncher(direct, LauncherForm.of("unshare"))
    return direct, bwrap, unshare, Launchers(direct, bwrap, unshare)


def test_each_implemented_mode_gives_its_launcher():
    direct, bwrap, unshare, launchers = _build()

    assert (launchers.get("direct"), launchers.get("bwrap"), launchers.get("unshare")) == (
        direct.run_direct, bwrap.run, unshare.run,
    )
    assert launchers.get("bwrap") == launchers.get("bwrap")


def test_the_direct_launcher_runs_through_the_launcher_call_shape(tmp_path):
    processes = StubChildProcesses()
    launcher: LauncherFn = _build(processes)[3].get("direct")

    outcome = launcher(["claude", "-p", "hi"], cwd=tmp_path, timeout=30.0, stdout_path=tmp_path / "stdout.log")

    assert (outcome.exit_code, outcome.argv, outcome.usage) == (0, ["claude", "-p", "hi"], None)
    assert processes.started == [(["claude", "-p", "hi"], tmp_path, tmp_path / "stdout.log")]


@pytest.mark.parametrize("kind, reason, message", [
    pytest.param(
        "container",
        "is a seam, not an implementation -- the implemented modes are direct, bwrap and unshare",
        "launcher 'container': is a seam, not an implementation -- the implemented modes are direct, bwrap and unshare",
        id="container-is-a-seam",
    ),
    pytest.param(
        "docker",
        "not a launcher mode; the modes are direct, bwrap, unshare and container",
        "launcher 'docker': not a launcher mode; the modes are direct, bwrap, unshare and container",
        id="docker-is-unknown",
    ),
])
def test_a_mode_that_cannot_run_is_refused(kind, reason, message):
    launchers = _build()[3]

    with pytest.raises(UnsupportedLauncherError) as raised:
        launchers.get(kind)

    assert (raised.value.kind, raised.value.reason, str(raised.value)) == (kind, reason, message)


def test_the_four_modes_agree_with_the_runs_launcher_names():
    launchers = _build()[3]

    assert set(get_args(LauncherMode)) == set(get_args(Launcher)) == {"direct", "bwrap", "unshare", "container"}
    answered = [launchers.get(mode) for mode in ("direct", "bwrap", "unshare")]
    with pytest.raises(UnsupportedLauncherError) as raised:
        launchers.get("container")
    assert (len(answered), raised.value.reason) == (3, SEAM_REASON)


def test_spawning_gives_the_same_launcher_as_get():
    direct, bwrap, unshare, launchers = _build()

    assert [launchers.spawning(mode) for mode in ("direct", "bwrap", "unshare")] == [
        direct.run_direct, bwrap.run, unshare.run,
    ]
    assert [launchers.spawning(mode) for mode in ("direct", "bwrap", "unshare")] == [
        launchers.get(mode) for mode in ("direct", "bwrap", "unshare")
    ]


@pytest.mark.parametrize("kind, reason", [
    pytest.param("container", SEAM_REASON, id="container-is-a-seam"),
    pytest.param("docker", UNKNOWN_REASON, id="docker-is-unknown"),
])
def test_spawning_refuses_what_get_refuses(kind, reason):
    with pytest.raises(UnsupportedLauncherError) as raised:
        _build()[3].spawning(kind)

    assert (raised.value.kind, raised.value.reason) == (kind, reason)


@pytest.mark.parametrize("mode, prefix", [
    pytest.param("direct", (), id="direct"),
    pytest.param("bwrap", BWRAP_PREFIX, id="bwrap"),
])
def test_the_on_spawn_given_to_a_spawning_launcher_sees_the_started_process(tmp_path, mode, prefix):
    processes = StubChildProcesses()
    seen: list[StubProcess] = []

    _build(processes)[3].spawning(mode)(
        ["claude"], cwd=tmp_path, timeout=30.0, stdout_path=tmp_path / "stdout.log", on_spawn=seen.append
    )

    assert (seen, processes.started[0][0]) == ([processes.process], [*prefix, "claude"])
