import inspect
import os
import re
import signal
import subprocess
import sys
import typing
from collections.abc import Callable
from pathlib import Path

import pytest

from unlit.infra.child_processes import ChildProcesses
from unlit.kernel.usage import ResourceUse
from unlit.modules.harness.adapters.direct_launcher import DirectLauncher
from unlit.modules.harness.domain.launcher import LauncherFn

EMPTY_ARGV = "launcher argv is empty: there is no program to run"

NOT_A_DIRECTORY = (
    "launcher cwd is not a directory: {cwd} -- the worktree step runs before any dispatch, so this is a bug above the"
    " launcher, not a harness failure"
)

PRINT_THEN_SIGNAL_THEN_SLEEP = (
    "import os, sys, time\n"
    "print('before the sleep', flush=True)\n"
    "os.write(os.open(sys.argv[1], os.O_WRONLY), b'r')\n"
    "time.sleep(30)\n"
)

GRANDCHILD = (
    "import os, sys, time\n"
    "ready = os.open(sys.argv[1], os.O_WRONLY)\n"
    "os.write(ready, b'r')\n"
    "time.sleep(30)\n"
    "os.write(ready, b's')\n"
)

CHILD_WITH_A_GRANDCHILD = (
    "import subprocess, sys, time\n"
    f"subprocess.Popen([sys.executable, '-c', {GRANDCHILD!r}, sys.argv[1]])\n"
    "time.sleep(30)\n"
)

SPIN = "import time\nwhile time.process_time() < 0.2:\n    pass\n"

TOUCH_64_MIB_THEN_SPIN = (
    "import time\n"
    "block = bytearray(64 * 1024 * 1024)\n"
    "for at in range(0, len(block), 4096):\n"
    "    block[at] = 1\n"
    "while time.process_time() < 0.2:\n"
    "    pass\n"
)

WAIT_FOR_A_SPINNING_GRANDCHILD = (
    "import subprocess, sys\n"
    f"subprocess.run([sys.executable, '-c', {SPIN!r}], check=True)\n"
)

BOTH_STREAMS = "import sys; print('to stdout'); sys.stderr.write('to stderr\\n')"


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


class RecordingProcess:
    """Stands in for a child process with the given pid: `kill` and `wait` only record that they were called."""

    def __init__(self, pid: int) -> None:
        self.pid = pid
        self.returncode: int | None = None
        self.killed = False
        self.waited = False

    def kill(self) -> None:
        self.killed = True

    def wait(self) -> None:
        self.waited = True


def _launcher(ticks: Ticks | None = None) -> DirectLauncher:
    return DirectLauncher(ChildProcesses(), monotonic=Ticks(100.0, 107.5) if ticks is None else ticks)


def _python(code: str, *args: str) -> list[str]:
    return [sys.executable, "-c", code, *args]


def _worktree(root: Path) -> Path:
    return root


def _missing(root: Path) -> Path:
    return root / "never-created"


def _a_file(root: Path) -> Path:
    path = root / "not-a-worktree.txt"
    path.write_text("")
    return path


def _fifo(root: Path) -> Path:
    path = root / "ready.fifo"
    os.mkfifo(path)
    return path


def _read_the_ready_byte(fifo: Path, spawned: list) -> Callable[..., None]:
    def hook(process) -> None:
        spawned.append(process)
        reader = os.open(fifo, os.O_RDONLY)
        try:
            ready = os.read(reader, 1)
        finally:
            os.close(reader)
        assert ready == b"r"

    return hook


def test_a_successful_command_reports_exit_zero_and_captures_stdout(tmp_path):
    log = tmp_path / "implement.1" / "stdout.log"
    argv = _python("print('hello from the child')")

    outcome = _launcher().run_direct(argv, cwd=tmp_path, timeout=30.0, stdout_path=log)

    assert (outcome.exit_code, outcome.timed_out, outcome.stdout_path, outcome.argv) == (0, False, log, argv)
    assert "hello from the child" in log.read_text()


def test_stderr_is_merged_into_the_same_log(tmp_path):
    log = tmp_path / "stdout.log"

    outcome = _launcher().run_direct(
        _python("import sys; sys.stderr.write('a warning\\n'); print('a result')"),
        cwd=tmp_path, timeout=30.0, stdout_path=log,
    )

    text = log.read_text()
    assert (outcome.exit_code, "a warning" in text, "a result" in text) == (0, True, True)


def test_a_non_zero_exit_is_a_value_not_an_exception(tmp_path):
    outcome = _launcher().run_direct(
        _python("raise SystemExit(3)"), cwd=tmp_path, timeout=30.0, stdout_path=tmp_path / "stdout.log"
    )

    assert (outcome.exit_code, outcome.timed_out) == (3, False)


def test_the_child_runs_in_the_cwd_it_was_given(tmp_path):
    worktree = tmp_path / "worktree"
    worktree.mkdir()
    log = tmp_path / "stdout.log"

    _launcher().run_direct(_python("import os; print(os.getcwd())"), cwd=worktree, timeout=30.0, stdout_path=log)

    assert os.path.samefile(log.read_text().strip(), worktree)


@pytest.mark.parametrize("timeout", [
    pytest.param(30.0, id="finite-timeout"),
    pytest.param(float("inf"), id="infinite-timeout"),
])
def test_duration_is_the_second_clock_reading_minus_the_first(tmp_path, timeout):
    ticks = Ticks(100.0, 107.5)

    outcome = _launcher(ticks).run_direct(
        _python("pass"), cwd=tmp_path, timeout=timeout, stdout_path=tmp_path / "stdout.log"
    )

    assert (outcome.exit_code, outcome.timed_out, outcome.duration, ticks.reads) == (0, False, 7.5, 2)


@pytest.mark.parametrize("argv, cwd, timeout, error, message", [
    pytest.param([], _worktree, 30.0, ValueError, EMPTY_ARGV, id="empty-argv"),
    pytest.param(_python("pass"), _missing, 30.0, NotADirectoryError, NOT_A_DIRECTORY, id="missing-cwd"),
    pytest.param(_python("pass"), _a_file, 30.0, NotADirectoryError, NOT_A_DIRECTORY, id="cwd-is-a-file"),
    pytest.param(_python("pass"), _worktree, 0, ValueError, "launcher timeout must be positive, got 0",
                 id="zero-timeout"),
    pytest.param(_python("pass"), _worktree, -1.0, ValueError, "launcher timeout must be positive, got -1.0",
                 id="negative-timeout"),
    pytest.param(_python("pass"), _worktree, float("nan"), ValueError, "launcher timeout must be positive, got nan",
                 id="nan-timeout"),
])
def test_a_call_no_retry_can_fix_is_refused_before_anything_starts(tmp_path, argv, cwd, timeout, error, message):
    where = cwd(tmp_path)
    log = tmp_path / "logs" / "stdout.log"
    ticks = Ticks()

    with pytest.raises(error, match=re.escape(message.format(cwd=where))):
        _launcher(ticks).run_direct(argv, cwd=where, timeout=timeout, stdout_path=log)

    assert (log.parent.exists(), ticks.reads) == (False, 0)


@pytest.mark.parametrize("argv, error, message", [
    pytest.param([], ValueError, EMPTY_ARGV, id="argv-before-cwd-and-timeout"),
    pytest.param(_python("pass"), NotADirectoryError, NOT_A_DIRECTORY, id="cwd-before-timeout"),
])
def test_the_first_failed_check_is_the_one_raised(tmp_path, argv, error, message):
    missing = tmp_path / "never-created"

    with pytest.raises(error, match=re.escape(message.format(cwd=missing))):
        _launcher(Ticks()).run_direct(argv, cwd=missing, timeout=0, stdout_path=tmp_path / "stdout.log")


def test_a_missing_executable_propagates_rather_than_looking_like_an_exit(tmp_path):
    with pytest.raises(FileNotFoundError):
        _launcher().run_direct(
            [str(tmp_path / "no-such-harness"), "-p"], cwd=tmp_path, timeout=30.0, stdout_path=tmp_path / "stdout.log"
        )


def test_a_child_that_reads_stdin_gets_eof_instead_of_hanging(tmp_path):
    log = tmp_path / "stdout.log"
    read_end, write_end = os.pipe()
    os.write(write_end, b"y\n")
    os.close(write_end)
    saved_stdin = os.dup(0)
    try:
        os.dup2(read_end, 0)
        os.close(read_end)
        outcome = _launcher().run_direct(
            _python("import sys; print('stdin gave', repr(sys.stdin.read()))"),
            cwd=tmp_path, timeout=30.0, stdout_path=log,
        )
    finally:
        os.dup2(saved_stdin, 0)
        os.close(saved_stdin)

    assert (outcome.exit_code, outcome.timed_out) == (0, False)
    assert "stdin gave ''" in log.read_text()


def test_an_existing_log_from_a_previous_attempt_is_truncated(tmp_path):
    log = tmp_path / "stdout.log"
    log.write_text("output from the attempt before the crash\n")

    _launcher().run_direct(_python("print('this attempt')"), cwd=tmp_path, timeout=30.0, stdout_path=log)

    text = log.read_text()
    assert ("this attempt" in text, "before the crash" in text) == (True, False)


def test_the_outcome_holds_a_copy_of_the_argv(tmp_path):
    argv = _python("pass")

    outcome = _launcher().run_direct(argv, cwd=tmp_path, timeout=30.0, stdout_path=tmp_path / "stdout.log")
    argv.append("--changed-afterwards")

    assert (outcome.argv, outcome.argv is argv) == ([sys.executable, "-c", "pass"], False)


def test_a_timeout_kills_the_child_and_returns_a_value(tmp_path):
    log = tmp_path / "stdout.log"
    fifo = _fifo(tmp_path)
    spawned: list = []
    ticks = Ticks(5.0, 5.25)

    outcome = _launcher(ticks).run_direct(
        _python(PRINT_THEN_SIGNAL_THEN_SLEEP, str(fifo)),
        cwd=tmp_path, timeout=0.1, stdout_path=log, on_spawn=_read_the_ready_byte(fifo, spawned),
    )

    assert (outcome.timed_out, outcome.exit_code, outcome.duration, ticks.reads) == (True, None, 0.25, 2)
    assert spawned[0].returncode == -signal.SIGKILL
    assert "before the sleep" in log.read_text()


def test_a_timeout_kills_the_processes_the_child_started(tmp_path):
    fifo = _fifo(tmp_path)
    readers: list[int] = []

    def hold_the_reader(process) -> None:
        readers.append(os.open(fifo, os.O_RDONLY))
        assert os.read(readers[0], 1) == b"r"

    try:
        outcome = _launcher().run_direct(
            _python(CHILD_WITH_A_GRANDCHILD, str(fifo)),
            cwd=tmp_path, timeout=0.1, stdout_path=tmp_path / "stdout.log", on_spawn=hold_the_reader,
        )
        assert outcome.timed_out is True
        assert os.read(readers[0], 1) == b""
    finally:
        for reader in readers:
            os.close(reader)


def test_kill_tree_never_signals_the_callers_own_process_group():
    caller = RecordingProcess(os.getpid())

    ChildProcesses().kill_tree(caller)

    assert (caller.killed, caller.waited) == (True, True)


def test_kill_tree_falls_back_to_the_process_when_its_group_is_gone(tmp_path):
    processes = ChildProcesses()
    finished = processes.start(_python("pass"), cwd=tmp_path, stdout_path=tmp_path / "stdout.log")
    finished.wait()
    gone = RecordingProcess(finished.pid)

    processes.kill_tree(gone)

    assert (gone.killed, gone.waited) == (True, True)


def test_kill_tree_does_not_signal_a_process_that_is_already_reaped(tmp_path):
    processes = ChildProcesses()
    stranger = processes.start(_python("import time; time.sleep(30)"), cwd=tmp_path, stdout_path=tmp_path / "stranger.log")
    reaped = RecordingProcess(stranger.pid)
    reaped.returncode = 0
    try:
        processes.kill_tree(reaped)
        assert (stranger.poll(), reaped.killed, reaped.waited) == (None, False, False)
    finally:
        processes.kill_tree(stranger)


def test_on_spawn_is_called_once_with_the_live_process(tmp_path):
    fifo = _fifo(tmp_path)
    seen = []

    def hook(process) -> None:
        seen.append((process, process.poll()))
        os.close(os.open(fifo, os.O_WRONLY))

    outcome = _launcher().run_direct(
        _python("import sys; open(sys.argv[1], 'rb').read(); print('done')", str(fifo)),
        cwd=tmp_path, timeout=30.0, stdout_path=tmp_path / "stdout.log", on_spawn=hook,
    )

    assert len(seen) == 1
    process, polled = seen[0]
    assert (polled, process.args[0], process.returncode, outcome.exit_code) == (None, sys.executable, 0, 0)


def test_passing_no_on_spawn_behaves_as_before(tmp_path):
    log = tmp_path / "stdout.log"

    outcome = _launcher().run_direct(_python("print('plain')"), cwd=tmp_path, timeout=30.0, stdout_path=log, on_spawn=None)

    assert (outcome.exit_code, outcome.timed_out, "plain" in log.read_text()) == (0, False, True)


@pytest.mark.parametrize("error", [
    pytest.param(RuntimeError("hook broke"), id="an-exception"),
    pytest.param(KeyboardInterrupt("hook broke"), id="a-keyboard-interrupt"),
])
def test_an_on_spawn_that_raises_kills_the_child_and_propagates(tmp_path, error):
    spawned = []
    ticks = Ticks(100.0)

    def hook(process) -> None:
        spawned.append(process)
        raise error

    with pytest.raises(type(error), match="hook broke"):
        _launcher(ticks).run_direct(
            _python("import time; time.sleep(30)"),
            cwd=tmp_path, timeout=120.0, stdout_path=tmp_path / "stdout.log", on_spawn=hook,
        )

    assert (len(spawned), spawned[0].returncode, ticks.reads) == (1, -signal.SIGKILL, 1)


def test_run_direct_satisfies_the_launcher_call_shape(tmp_path):
    run_direct = inspect.signature(_launcher().run_direct)
    shape = inspect.signature(LauncherFn.__call__)

    run_direct.bind([sys.executable], cwd=tmp_path, timeout=30.0, stdout_path=tmp_path / "stdout.log")

    assert [(each.name, each.kind) for each in list(run_direct.parameters.values())[:4]] == [
        (each.name, each.kind) for each in list(shape.parameters.values())[1:]
    ]
    assert run_direct.parameters["on_spawn"].default is None
    hints = typing.get_type_hints(DirectLauncher.run_direct)
    assert {name: hints[name] for name in ("argv", "cwd", "timeout", "stdout_path", "return")} == typing.get_type_hints(
        LauncherFn.__call__
    )


class InterruptedWait:
    """Stands in for `ChildProcesses` whose wait raises `error`; `kill_tree` records the process."""

    def __init__(self, error: BaseException) -> None:
        self._error = error
        self.killed: list[object] = []

    def start(self, argv: list[str], *, cwd: Path, stdout_path: Path) -> object:
        return RecordingProcess(1)

    def wait(self, process: object, timeout: float) -> int | None:
        raise self._error

    def kill_tree(self, process: object) -> None:
        self.killed.append(process)


@pytest.mark.parametrize("error", [
    pytest.param(KeyboardInterrupt("interrupted"), id="a-keyboard-interrupt"),
    pytest.param(RuntimeError("a signal handler raised"), id="an-exception"),
])
def test_a_wait_that_raises_kills_the_tree_and_propagates(tmp_path, error):
    processes = InterruptedWait(error)

    with pytest.raises(type(error), match=str(error)):
        DirectLauncher(processes, monotonic=Ticks(100.0)).run_direct(
            _python("pass"), cwd=tmp_path, timeout=30.0, stdout_path=tmp_path / "stdout.log"
        )

    assert len(processes.killed) == 1


def test_a_finished_process_reports_its_cpu_seconds_and_peak_memory(tmp_path):
    outcome = _launcher(Ticks(100.0, 107.5)).run_direct(
        _python(TOUCH_64_MIB_THEN_SPIN), cwd=tmp_path, timeout=30.0, stdout_path=tmp_path / "stdout.log"
    )

    assert (outcome.exit_code, isinstance(outcome.usage, ResourceUse)) == (0, True)
    assert outcome.usage.cpu_seconds >= 0.1
    assert outcome.usage.peak_rss_kb >= 60000
    assert outcome.usage.wall_seconds == outcome.duration == 7.5


def test_a_process_killed_at_its_timeout_still_has_an_outcome(tmp_path):
    fifo = _fifo(tmp_path)
    spawned: list = []

    outcome = _launcher(Ticks(5.0, 5.25)).run_direct(
        _python(PRINT_THEN_SIGNAL_THEN_SLEEP, str(fifo)),
        cwd=tmp_path, timeout=0.1, stdout_path=tmp_path / "stdout.log", on_spawn=_read_the_ready_byte(fifo, spawned),
    )

    assert (outcome.timed_out, outcome.exit_code, spawned[0].returncode) == (True, None, -signal.SIGKILL)
    assert (isinstance(outcome.usage, ResourceUse), outcome.usage.wall_seconds) == (True, 0.25)


def test_the_usage_counts_a_grandchild_the_child_waited_for(tmp_path):
    outcome = _launcher().run_direct(
        _python(WAIT_FOR_A_SPINNING_GRANDCHILD), cwd=tmp_path, timeout=30.0, stdout_path=tmp_path / "stdout.log"
    )

    assert (outcome.exit_code, outcome.usage is not None) == (0, True)
    assert outcome.usage.cpu_seconds >= 0.1


def test_a_process_reaped_without_the_hook_has_no_usage(tmp_path):
    processes = ChildProcesses()
    plain = subprocess.Popen(_python("pass"), stdout=subprocess.DEVNULL)
    plain.wait()
    polled = processes.start(_python("pass"), cwd=tmp_path, stdout_path=tmp_path / "polled.log")
    os.waitid(os.P_PID, polled.pid, os.WEXITED | os.WNOWAIT)
    polled.poll()
    running = processes.start(_python("import time; time.sleep(30)"), cwd=tmp_path, stdout_path=tmp_path / "running.log")
    try:
        assert [processes.usage(each) for each in (plain, polled, running, RecordingProcess(1))] == [None] * 4
        assert polled.returncode == 0
    finally:
        processes.kill_tree(running)


def test_a_child_reaped_elsewhere_exits_zero_with_no_usage(tmp_path):
    processes = ChildProcesses()
    previous = signal.signal(signal.SIGCHLD, signal.SIG_IGN)
    try:
        process = processes.start(_python("raise SystemExit(3)"), cwd=tmp_path, stdout_path=tmp_path / "stdout.log")
        exit_code = process.wait()
    finally:
        signal.signal(signal.SIGCHLD, previous)

    assert (exit_code, processes.usage(process)) == (0, None)


def test_run_measured_reports_the_usage_with_the_captured_streams(tmp_path):
    processes = ChildProcesses()

    exit_code, stdout, stderr, usage = processes.run_measured(_python(BOTH_STREAMS), cwd=tmp_path, env={}, timeout=30.0)

    assert (exit_code, stdout, stderr) == (0, "to stdout\n", "to stderr\n")
    assert usage is not None and usage[0] >= 0.0 and usage[1] > 0
    assert processes.run_captured(_python(BOTH_STREAMS), cwd=tmp_path, env={}, timeout=30.0) == (
        0, "to stdout\n", "to stderr\n",
    )


def test_run_measured_still_reports_a_usage_after_a_timeout(tmp_path):
    fifo = _fifo(tmp_path)
    spawned: list = []

    exit_code, stdout, _, usage = ChildProcesses().run_measured(
        _python(PRINT_THEN_SIGNAL_THEN_SLEEP, str(fifo)), cwd=tmp_path, env={}, timeout=0.1,
        on_spawn=_read_the_ready_byte(fifo, spawned),
    )

    assert (exit_code, stdout, spawned[0].returncode) == (None, "before the sleep\n", -signal.SIGKILL)
    assert isinstance(usage, tuple)
