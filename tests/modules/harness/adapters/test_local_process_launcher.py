import fcntl
import json
import os
import signal
import subprocess
import sys
import threading
from pathlib import Path

import pytest

from unlit.infra.child_processes import ChildProcesses
from unlit.infra.file_lock import FlockFiles
from unlit.infra.held_folders import HeldFolders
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


def _local(
    root: Path,
    bwrap: LauncherForm | None = None,
    processes: ChildProcesses | None = None,
    environment: dict[str, str] | None = None,
) -> LocalProcessLauncher:
    processes = ChildProcesses() if processes is None else processes
    direct = DirectLauncher(processes, _still)
    launchers = Launchers(
        direct,
        IsolatingLauncher(direct, LauncherForm.of("bwrap") if bwrap is None else bwrap),
        IsolatingLauncher(direct, LauncherForm.of("unshare")),
    )
    return LocalProcessLauncher(launchers, processes, HeldFolders(root / "temps", FlockFiles()), environment or {"PATH": os.defpath})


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

    outcome = _local(tmp_path).launch("direct", argv, cwd=tmp_path, timeout=30.0, stdout_path=log, handle=LaunchHandle())

    assert (outcome.exit_code, outcome.timed_out, outcome.argv, outcome.stdout_path) == (3, False, argv, log)
    assert "from the child" in log.read_text()


def test_a_launch_that_outlives_its_timeout_is_answered_as_timed_out(tmp_path):
    handle = LaunchHandle()

    outcome = _local(tmp_path).launch(
        "direct", _python(BLOCK), cwd=tmp_path, timeout=0.2, stdout_path=tmp_path / "stdout.log", handle=handle
    )

    assert (outcome.timed_out, outcome.exit_code, handle.killed) == (True, None, False)


def test_a_kill_during_the_wait_ends_the_process_and_the_launch_answers_its_exit(tmp_path):
    fifo, handle = _fifo(tmp_path), LaunchHandle()
    launching = Launching(_local(tmp_path), _python(READY_THEN_BLOCK, str(fifo)), tmp_path, handle)
    _read_the_ready_byte(fifo)

    handle.kill()
    outcome = launching.join()

    assert (outcome.exit_code, outcome.timed_out, handle.killed) == (-signal.SIGKILL, False, True)


def test_a_handle_killed_before_the_launch_kills_the_process_at_once(tmp_path):
    handle = LaunchHandle()
    handle.kill()

    outcome = _local(tmp_path).launch(
        "direct", _python(BLOCK), cwd=tmp_path, timeout=120.0, stdout_path=tmp_path / "stdout.log", handle=handle
    )

    assert (outcome.exit_code, outcome.timed_out) == (-signal.SIGKILL, False)


def test_a_kill_reaches_the_processes_the_child_started(tmp_path):
    fifo, handle = _fifo(tmp_path), LaunchHandle()
    launching = Launching(_local(tmp_path), _python(CHILD_WITH_A_GRANDCHILD, str(fifo)), tmp_path, handle)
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
        _local(tmp_path).launch(mode, _python("pass"), cwd=tmp_path, timeout=30.0, stdout_path=log, handle=LaunchHandle())

    assert (raised.value.kind, raised.value.reason, log.parent.exists()) == (mode, reason, False)


def test_an_isolating_mode_runs_through_its_form_and_the_handle_reaches_it(tmp_path):
    handle = LaunchHandle()
    handle.kill()
    argv = _python(BLOCK)

    outcome = _local(tmp_path, bwrap=LauncherForm(("env",))).launch(
        "bwrap", argv, cwd=tmp_path, timeout=120.0, stdout_path=tmp_path / "stdout.log", handle=handle
    )

    assert (outcome.argv, outcome.exit_code) == (["env", *argv], -signal.SIGKILL)


def test_a_missing_isolation_tool_propagates_and_nothing_is_probed(tmp_path):
    launcher = _local(tmp_path, bwrap=LauncherForm(("no-such-tool-unlit",)))

    with pytest.raises(FileNotFoundError):
        launcher.launch(
            "bwrap", _python("pass"), cwd=tmp_path, timeout=30.0, stdout_path=tmp_path / "stdout.log",
            handle=LaunchHandle(),
        )


REPORT = (
    "import json, os, tempfile\n"
    "names = ('TMPDIR', 'CLAUDE_CODE_TMPDIR', 'UNLIT_TEST_MARK')\n"
    "seen = {name: os.environ.get(name) for name in names}\n"
    "print(json.dumps(seen | {'isdir': os.path.isdir(seen['TMPDIR'] or ''), 'gettempdir': tempfile.gettempdir()}))\n"
)

FILL = (
    "import os, sys\n"
    "os.makedirs(os.path.join(os.environ['TMPDIR'], 'venv', 'lib'))\n"
    "open(os.path.join(os.environ['TMPDIR'], 'venv', 'lib', 'big'), 'w').write('x')\n"
)

REPORT_THEN_BLOCK = (
    "import json, os, sys, time\n"
    "ready = os.open(sys.argv[1], os.O_WRONLY)\n"
    "os.write(ready, json.dumps([os.getpid(), os.environ['TMPDIR']]).encode())\n"
    "os.close(ready)\n"
    "time.sleep(120)\n"
)

LOCK_DOWN_THEN_FILL = FILL + (
    "os.chmod(os.path.dirname(os.environ['TMPDIR']), 0o500)\n"
)

LEAVE_TRAPS = FILL + (
    "os.symlink(sys.argv[1], os.path.join(os.environ['TMPDIR'], 'outside'))\n"
    "os.chmod(os.path.join(os.environ['TMPDIR'], 'venv', 'lib'), 0o500)\n"
    "os.chmod(os.path.join(os.environ['TMPDIR'], 'venv'), 0o000)\n"
)

ENGINE = (
    "import sys\n"
    "from pathlib import Path\n"
    "from unlit.infra.child_processes import ChildProcesses\n"
    "from unlit.infra.file_lock import FlockFiles\n"
    "from unlit.infra.held_folders import HeldFolders\n"
    "from unlit.modules.harness.adapters.direct_launcher import DirectLauncher\n"
    "from unlit.modules.harness.adapters.isolating_launcher import IsolatingLauncher\n"
    "from unlit.modules.harness.adapters.launchers import Launchers\n"
    "from unlit.modules.harness.adapters.local_process_launcher import LocalProcessLauncher\n"
    "from unlit.modules.harness.domain.launcher_form import LauncherForm\n"
    "from unlit.modules.harness.domain.published import LaunchHandle\n"
    "root, child, fifo = Path(sys.argv[1]), sys.argv[2], sys.argv[3]\n"
    "processes = ChildProcesses()\n"
    "direct = DirectLauncher(processes, lambda: 0.0)\n"
    "isolating = IsolatingLauncher(direct, LauncherForm.of('bwrap'))\n"
    "local = LocalProcessLauncher(Launchers(direct, isolating, isolating), processes,\n"
    "                             HeldFolders(root / 'temps', FlockFiles()), {})\n"
    "local.launch('direct', [sys.executable, '-c', child, fifo], cwd=root, timeout=120.0,\n"
    "             stdout_path=root / 'engine.log', handle=LaunchHandle())\n"
)


class InterruptedWait(ChildProcesses):
    """`ChildProcesses` whose wait is interrupted as a cancelled engine's is."""

    def wait(self, process: subprocess.Popen[bytes], timeout: float) -> int | None:
        raise KeyboardInterrupt


def _temps(root: Path) -> list[str]:
    return sorted(each.name for each in (root / "temps").iterdir())


def _run(launcher: LocalProcessLauncher, argv: list[str], root: Path, mode: str = "direct") -> Outcome:
    return launcher.launch(
        mode, argv, cwd=root, timeout=30.0, stdout_path=root / "stdout.log", handle=LaunchHandle()
    )


def _seen(root: Path) -> dict:
    return json.loads((root / "stdout.log").read_text())


@pytest.mark.parametrize("mode", [pytest.param("direct", id="direct"), pytest.param("bwrap", id="prefixed")])
def test_the_child_is_given_a_temp_folder_of_its_own_in_both_variables(tmp_path, mode):
    callers = str(tmp_path)
    environment = {"PATH": os.defpath, "UNLIT_TEST_MARK": "inherited", "TMPDIR": callers, "CLAUDE_CODE_TMPDIR": callers}
    given = dict(environment)

    _run(_local(tmp_path, bwrap=LauncherForm(("env",)), environment=environment), _python(REPORT), tmp_path, mode)

    seen = _seen(tmp_path)
    folder = Path(seen["TMPDIR"])
    assert (seen["CLAUDE_CODE_TMPDIR"], seen["gettempdir"], seen["isdir"], seen["UNLIT_TEST_MARK"]) == (
        str(folder), str(folder), True, "inherited"
    )
    assert (folder.parent, len(folder.name), environment) == (tmp_path / "temps", 8, given)


def test_no_two_launches_are_given_the_same_folder(tmp_path):
    launcher, folders = _local(tmp_path), []

    for _ in range(2):
        _run(launcher, _python(REPORT), tmp_path)
        folders.append(_seen(tmp_path)["TMPDIR"])

    assert folders[0] != folders[1]


@pytest.mark.parametrize("code, timeout, killed", [
    pytest.param(FILL, 30.0, False, id="success"),
    pytest.param(FILL + "raise SystemExit(3)\n", 30.0, False, id="failure"),
    pytest.param(FILL + "import time; time.sleep(120)\n", 1.0, False, id="timeout"),
    pytest.param(BLOCK, 30.0, True, id="killed-handle"),
])
def test_the_folder_is_gone_when_the_launch_ends(tmp_path, code, timeout, killed):
    handle = LaunchHandle()
    if killed:
        handle.kill()

    _local(tmp_path).launch(
        "direct", _python(code), cwd=tmp_path, timeout=timeout, stdout_path=tmp_path / "stdout.log", handle=handle
    )

    assert _temps(tmp_path) == []


@pytest.mark.parametrize("argv, processes, error", [
    pytest.param(_python(BLOCK), InterruptedWait(), KeyboardInterrupt, id="interrupted-wait"),
    pytest.param(["no-such-program-unlit"], ChildProcesses(), FileNotFoundError, id="missing-executable"),
])
def test_the_folder_is_gone_when_the_launch_raises(tmp_path, argv, processes, error):
    with pytest.raises(error):
        _run(_local(tmp_path, processes=processes), argv, tmp_path)

    assert _temps(tmp_path) == []


def test_the_folder_is_removed_whole_and_a_link_out_of_it_is_not_followed(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "kept").write_text("kept")

    outcome = _run(_local(tmp_path), _python(LEAVE_TRAPS, str(outside)), tmp_path)

    assert (outcome.exit_code, _temps(tmp_path), (outside / "kept").read_text()) == (0, [], "kept")


def test_a_folder_that_cannot_be_removed_does_not_fail_the_launch_and_a_later_launch_removes_it(tmp_path):
    launcher = _local(tmp_path)
    try:
        outcome = _run(launcher, _python(LOCK_DOWN_THEN_FILL), tmp_path)
        left = _temps(tmp_path)
    finally:
        (tmp_path / "temps").chmod(0o700)

    _run(launcher, _python("pass"), tmp_path)

    assert (outcome.exit_code, len(left), _temps(tmp_path)) == (0, 2, [])


def test_a_launch_leaves_the_folder_of_a_running_one_alone(tmp_path):
    fifo, handle, launcher = _fifo(tmp_path), LaunchHandle(), _local(tmp_path)
    launching = Launching(launcher, _python(REPORT_THEN_BLOCK, str(fifo)), tmp_path, handle)
    folder = Path(json.loads(fifo.read_text())[1])

    launcher.launch(
        "direct", _python("pass"), cwd=tmp_path, timeout=30.0, stdout_path=tmp_path / "other.log",
        handle=LaunchHandle(),
    )
    kept = folder.is_dir()
    handle.kill()
    launching.join()

    assert (kept, _temps(tmp_path)) == (True, [])


def test_what_a_killed_engine_left_is_removed_only_once_its_harness_process_is_gone(tmp_path):
    fifo = _fifo(tmp_path)
    with subprocess.Popen([sys.executable, "-c", ENGINE, str(tmp_path), REPORT_THEN_BLOCK, str(fifo)]) as engine:
        pid, folder = json.loads(fifo.read_text())
        engine.kill()
    try:
        _run(_local(tmp_path), _python("pass"), tmp_path)
        kept_while_it_lived = Path(folder).is_dir()
    finally:
        os.kill(pid, signal.SIGKILL)
    with open(f"{folder}.lock", "rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)

    _run(_local(tmp_path), _python("pass"), tmp_path)

    assert (kept_while_it_lived, _temps(tmp_path)) == (True, [])


def test_a_folder_no_launch_made_is_left_alone(tmp_path):
    (tmp_path / "temps" / "mine").mkdir(parents=True)

    _run(_local(tmp_path), _python("pass"), tmp_path)

    assert _temps(tmp_path) == ["mine"]


def test_a_temp_folder_that_cannot_be_made_starts_nothing(tmp_path):
    (tmp_path / "temps").write_text("a file where the folder goes")

    with pytest.raises(FileExistsError):
        _run(_local(tmp_path), _python("pass"), tmp_path)

    assert not (tmp_path / "stdout.log").exists()
