import inspect
import os
import select
import sys

import pytest

from unlit.infra.child_processes import ChildProcesses
from unlit.modules.harness.adapters.subprocess_probe_runner import PROBE_TIMEOUT, SubprocessProbeRunner
from unlit.modules.harness.domain.errors import ProbeTimedOutError

IN_ROOT_WITH_STDIN_AT_EOF = "import os, sys\nraise SystemExit(0 if os.getcwd() == '/' and sys.stdin.read() == '' else 4)\n"

IN_A_SESSION_OF_ITS_OWN = "import os\nraise SystemExit(0 if os.getsid(0) == os.getpid() else 5)\n"

GRANDCHILD = "import os, sys, time\nos.write(os.open(sys.argv[1], os.O_WRONLY), b'r')\ntime.sleep(30)\n"

HANGING_WITH_A_GRANDCHILD = (
    "import subprocess, sys, time\n"
    f"subprocess.Popen([sys.executable, '-c', {GRANDCHILD!r}, sys.argv[1]])\n"
    "time.sleep(30)\n"
)


def _python(code: str) -> list[str]:
    return [sys.executable, "-c", code]


def test_the_exit_code_is_returned():
    assert SubprocessProbeRunner(ChildProcesses()).run(_python("raise SystemExit(3)")) == 3


def test_a_missing_binary_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        SubprocessProbeRunner(ChildProcesses()).run([str(tmp_path / "no-such-bwrap"), "true"])


def test_the_probe_runs_in_root_with_stdin_at_eof():
    assert SubprocessProbeRunner(ChildProcesses()).run(_python(IN_ROOT_WITH_STDIN_AT_EOF)) == 0


def test_a_hung_probe_raises_probe_timed_out():
    runner = SubprocessProbeRunner(ChildProcesses(), timeout=0.1)

    with pytest.raises(ProbeTimedOutError) as raised:
        runner.run(_python("import time; time.sleep(30)"))

    assert raised.value.seconds == 0.1


def test_the_probe_runs_in_a_session_of_its_own():
    assert SubprocessProbeRunner(ChildProcesses()).run(_python(IN_A_SESSION_OF_ITS_OWN)) == 0


def test_the_default_timeout_is_ten_seconds():
    default = inspect.signature(SubprocessProbeRunner).parameters["timeout"].default

    assert (PROBE_TIMEOUT, default) == (10.0, PROBE_TIMEOUT)


def test_a_timeout_kills_what_the_probe_started(tmp_path):
    fifo = tmp_path / "alive.fifo"
    os.mkfifo(fifo)
    reader = os.open(fifo, os.O_RDONLY | os.O_NONBLOCK)
    runner = SubprocessProbeRunner(ChildProcesses(), timeout=2.0)
    try:
        with pytest.raises(ProbeTimedOutError):
            runner.run(_python(HANGING_WITH_A_GRANDCHILD) + [str(fifo)])
        select.select([reader], [], [], 5.0)
        ready = os.read(reader, 1)
        select.select([reader], [], [], 5.0)
        closed = os.read(reader, 1)
    finally:
        os.close(reader)
    assert (ready, closed) == (b"r", b"")
