import os
import signal
import sys
import threading
from pathlib import Path

import pytest

from unlit.infra.child_processes import ChildProcesses
from unlit.modules.harness.adapters.direct_launcher import DirectLauncher
from unlit.modules.harness.adapters.isolating_launcher import IsolatingLauncher
from unlit.modules.harness.adapters.launchers import Launchers
from unlit.modules.harness.adapters.local_process_launcher import LocalProcessLauncher
from unlit.modules.harness.domain.errors import UnsupportedLauncherError
from unlit.modules.harness.domain.launcher_form import SEAM_REASON, UNKNOWN_REASON, LauncherForm
from unlit.modules.harness.domain.outcome import Outcome
from unlit.modules.harness.domain.published import LaunchHandle

READY_THEN_BLOCK = (
    "import os, sys, time\n"
    "os.write(os.open(sys.argv[1], os.O_WRONLY), b'r')\n"
    "time.sleep(120)\n"
)

GRANDCHILD = (
    "import os, sys, time\n"
    "ready = os.open(sys.argv[1], os.O_WRONLY)\n"
    "os.write(ready, b'r')\n"
    "time.sleep(120)\n"
    "os.write(ready, b's')\n"
)

CHILD_WITH_A_GRANDCHILD = (
    "import subprocess, sys, time\n"
    f"subprocess.Popen([sys.executable, '-c', {GRANDCHILD!r}, sys.argv[1]])\n"
    "time.sleep(120)\n"
)

BLOCK = "import time; time.sleep(120)"


def _still() -> float:
    return 0.0


def _local(bwrap: LauncherForm | None = None) -> LocalProcessLauncher:
    processes = ChildProcesses()
    direct = DirectLauncher(processes, _still)
    launchers = Launchers(
        direct,
        IsolatingLauncher(direct, LauncherForm.of("bwrap") if bwrap is None else bwrap),
        IsolatingLauncher(direct, LauncherForm.of("unshare")),
    )
    return LocalProcessLauncher(launchers, processes)


def _python(code: str, *args: str) -> list[str]:
    return [sys.executable, "-c", code, *args]


def _fifo(root: Path) -> Path:
    path = root / "ready.fifo"
    os.mkfifo(path)
    return path


def _read_the_ready_byte(fifo: Path) -> None:
    reader = os.open(fifo, os.O_RDONLY)
    try:
        assert os.read(reader, 1) == b"r"
    finally:
        os.close(reader)


class Launching:
    """One `direct` launch run on a thread of its own; `join` waits for it and answers its `Outcome`, or raises what it
    raised."""

    def __init__(self, launcher: LocalProcessLauncher, argv: list[str], root: Path, handle: LaunchHandle) -> None:
        self.outcome: Outcome | None = None
        self.error: BaseException | None = None
        self.thread = threading.Thread(target=self.run, args=(launcher, argv, root, handle))
        self.thread.start()

    def run(self, launcher: LocalProcessLauncher, argv: list[str], root: Path, handle: LaunchHandle) -> None:
        try:
            self.outcome = launcher.launch(
                "direct", argv, cwd=root, timeout=120.0, stdout_path=root / "stdout.log", handle=handle
            )
        except BaseException as error:
            self.error = error

    def join(self) -> Outcome:
        self.thread.join()
        if self.error is not None:
            raise self.error
        assert self.outcome is not None
        return self.outcome


def test_a_direct_launch_answers_the_exit_and_keeps_the_log(tmp_path):
    log = tmp_path / "plan.1" / "stdout.log"
    argv = _python("print('from the child'); raise SystemExit(3)")

    outcome = _local().launch("direct", argv, cwd=tmp_path, timeout=30.0, stdout_path=log, handle=LaunchHandle())

    assert (outcome.exit_code, outcome.timed_out, outcome.argv, outcome.stdout_path) == (3, False, argv, log)
    assert "from the child" in log.read_text()


def test_a_launch_that_outlives_its_timeout_is_answered_as_timed_out(tmp_path):
    handle = LaunchHandle()

    outcome = _local().launch(
        "direct", _python(BLOCK), cwd=tmp_path, timeout=0.2, stdout_path=tmp_path / "stdout.log", handle=handle
    )

    assert (outcome.timed_out, outcome.exit_code, handle.killed) == (True, None, False)


def test_a_kill_during_the_wait_ends_the_process_and_the_launch_answers_its_exit(tmp_path):
    fifo, handle = _fifo(tmp_path), LaunchHandle()
    launching = Launching(_local(), _python(READY_THEN_BLOCK, str(fifo)), tmp_path, handle)
    _read_the_ready_byte(fifo)

    handle.kill()
    outcome = launching.join()

    assert (outcome.exit_code, outcome.timed_out, handle.killed) == (-signal.SIGKILL, False, True)


def test_a_handle_killed_before_the_launch_kills_the_process_at_once(tmp_path):
    handle = LaunchHandle()
    handle.kill()

    outcome = _local().launch(
        "direct", _python(BLOCK), cwd=tmp_path, timeout=120.0, stdout_path=tmp_path / "stdout.log", handle=handle
    )

    assert (outcome.exit_code, outcome.timed_out) == (-signal.SIGKILL, False)


def test_a_kill_reaches_the_processes_the_child_started(tmp_path):
    fifo, handle = _fifo(tmp_path), LaunchHandle()
    launching = Launching(_local(), _python(CHILD_WITH_A_GRANDCHILD, str(fifo)), tmp_path, handle)
    reader = os.open(fifo, os.O_RDONLY)
    try:
        assert os.read(reader, 1) == b"r"
        handle.kill()
        outcome = launching.join()
        assert (outcome.exit_code, os.read(reader, 1)) == (-signal.SIGKILL, b"")
    finally:
        os.close(reader)


@pytest.mark.parametrize("mode, reason", [
    pytest.param("container", SEAM_REASON, id="container-is-a-seam"),
    pytest.param("docker", UNKNOWN_REASON, id="docker-is-unknown"),
])
def test_a_mode_that_cannot_run_is_refused_before_anything_starts(tmp_path, mode, reason):
    log = tmp_path / "logs" / "stdout.log"

    with pytest.raises(UnsupportedLauncherError) as raised:
        _local().launch(mode, _python("pass"), cwd=tmp_path, timeout=30.0, stdout_path=log, handle=LaunchHandle())

    assert (raised.value.kind, raised.value.reason, log.parent.exists()) == (mode, reason, False)


def test_an_isolating_mode_runs_through_its_form_and_the_handle_reaches_it(tmp_path):
    handle = LaunchHandle()
    handle.kill()
    argv = _python(BLOCK)

    outcome = _local(bwrap=LauncherForm(("env",))).launch(
        "bwrap", argv, cwd=tmp_path, timeout=120.0, stdout_path=tmp_path / "stdout.log", handle=handle
    )

    assert (outcome.argv, outcome.exit_code) == (["env", *argv], -signal.SIGKILL)


def test_a_missing_isolation_tool_propagates_and_nothing_is_probed(tmp_path):
    launcher = _local(bwrap=LauncherForm(("no-such-tool-unlit",)))

    with pytest.raises(FileNotFoundError):
        launcher.launch(
            "bwrap", _python("pass"), cwd=tmp_path, timeout=30.0, stdout_path=tmp_path / "stdout.log",
            handle=LaunchHandle(),
        )
