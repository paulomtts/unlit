import inspect
import re
from pathlib import Path

import pytest

from unlit.modules.harness.adapters.direct_launcher import DirectLauncher
from unlit.modules.harness.adapters.isolating_launcher import IsolatingLauncher
from unlit.modules.harness.domain.launcher import LauncherFn
from unlit.modules.harness.domain.launcher_form import LauncherForm

BWRAP_FORM = [
    "bwrap", "--bind", "/", "/", "--dev-bind", "/dev", "/dev", "--proc", "/proc", "--unshare-pid", "--die-with-parent",
    "--new-session",
]
UNSHARE_FORM = ["unshare", "--user", "--map-root-user", "--pid", "--fork", "--mount-proc"]

EMPTY_ARGV = "launcher argv is empty: there is no program to run"

MODES = [
    pytest.param("bwrap", BWRAP_FORM, id="bwrap"),
    pytest.param("unshare", UNSHARE_FORM, id="unshare"),
]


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


def _isolating(processes: StubChildProcesses, mode: str, ticks: Ticks | None = None) -> IsolatingLauncher:
    direct = DirectLauncher(processes, monotonic=Ticks(100.0, 107.5) if ticks is None else ticks)
    return IsolatingLauncher(direct, LauncherForm.of(mode))


@pytest.mark.parametrize("mode, form", MODES)
def test_the_isolating_launcher_hands_the_direct_launcher_the_wrapped_argv(tmp_path, mode, form):
    processes = StubChildProcesses()
    log = tmp_path / "stdout.log"
    spawned: list[StubProcess] = []

    outcome = _isolating(processes, mode).run(
        ["claude", "-p", "hi"], cwd=tmp_path, timeout=12.5, stdout_path=log, on_spawn=spawned.append
    )

    assert processes.started == [([*form, "claude", "-p", "hi"], tmp_path, log)]
    assert (processes.waited, spawned, processes.killed) == ([12.5], [processes.process], [])
    assert (outcome.exit_code, outcome.timed_out, outcome.stdout_path, outcome.duration) == (0, False, log, 7.5)


@pytest.mark.parametrize("mode, form", MODES)
def test_the_outcome_argv_is_the_wrapped_argv(tmp_path, mode, form):
    argv = ["claude", "-p", "hi"]

    outcome = _isolating(StubChildProcesses(), mode).run(
        argv, cwd=tmp_path, timeout=30.0, stdout_path=tmp_path / "stdout.log"
    )

    assert (outcome.argv, argv) == ([*form, "claude", "-p", "hi"], ["claude", "-p", "hi"])


@pytest.mark.parametrize("mode, form", MODES)
def test_run_takes_the_spawn_hook_and_has_the_launcher_call_shape(tmp_path, mode, form):
    run = inspect.signature(_isolating(StubChildProcesses(), mode).run)
    shape = inspect.signature(LauncherFn.__call__)

    run.bind(["claude"], cwd=tmp_path, timeout=30.0, stdout_path=tmp_path / "stdout.log")

    assert [(each.name, each.kind) for each in list(run.parameters.values())[:4]] == [
        (each.name, each.kind) for each in list(shape.parameters.values())[1:]
    ]
    on_spawn = run.parameters["on_spawn"]
    assert (on_spawn.kind, on_spawn.default) == (inspect.Parameter.KEYWORD_ONLY, None)


@pytest.mark.parametrize("mode, form", MODES)
def test_an_empty_argv_never_reaches_the_direct_launcher(tmp_path, mode, form):
    processes, ticks = StubChildProcesses(), Ticks()

    with pytest.raises(ValueError, match=f"^{re.escape(EMPTY_ARGV)}$"):
        _isolating(processes, mode, ticks).run([], cwd=tmp_path, timeout=30.0, stdout_path=tmp_path / "stdout.log")

    assert (processes.started, ticks.reads) == ([], 0)
