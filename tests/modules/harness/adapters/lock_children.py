"""Test support: child processes that probe a lock file or idle, a test clock and sleeper, and a thread probe of an
in-process lock. Order across processes comes from the child's output, never from a wait on the clock."""
import contextlib
import subprocess
import sys
import textwrap
import threading
from collections.abc import Callable
from pathlib import Path

import pytest

HANG_GUARD = 30.0
"""How long a test waits on an event or a thread before it calls the test broken; never compared with a duration."""

_PROBE = textwrap.dedent(
    """
    import fcntl, os, sys
    fd = os.open(sys.argv[1], os.O_RDWR | os.O_CREAT, 0o644)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("busy", flush=True)
    else:
        print("free", flush=True)
    finally:
        os.close(fd)
    """
)

_IDLE = "import sys\nsys.stdin.readline()\n"

_HOLDER = textwrap.dedent(
    """
    import sys
    from pathlib import Path
    from unlit.modules.harness.adapters.process_lock import ProcessLocks
    lock = ProcessLocks(Path(sys.argv[1])).lock(Path(sys.argv[2]), sys.argv[3])
    lock.acquire()
    print("held", flush=True)
    sys.stdin.readline()
    lock.release()
    print("released", flush=True)
    """
)

_LOCK_PATH = textwrap.dedent(
    """
    import sys
    from pathlib import Path
    from unlit.modules.harness.adapters.process_lock import ProcessLocks
    print(ProcessLocks(Path(sys.argv[1])).lock(Path(sys.argv[2]), sys.argv[3]).path, flush=True)
    """
)


class FakeTime:
    """A clock that moves only when slept on: `monotonic()` is `now`; `sleep(seconds)` records the pause, adds it to
    `now`, then runs `on_sleep` when one is given."""

    def __init__(self, on_sleep: Callable[[], None] | None = None) -> None:
        self.now = 0.0
        self.pauses: list[float] = []
        self._on_sleep = on_sleep

    def monotonic(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.pauses.append(seconds)
        self.now += seconds
        if self._on_sleep is not None:
            self._on_sleep()


def reap(child: subprocess.Popen[str]) -> None:
    """Kill `child` if it still runs, wait for it and close its pipes."""
    if child.poll() is None:
        child.kill()
    child.wait()
    for stream in (child.stdin, child.stdout):
        if stream is not None and not stream.closed:
            with contextlib.suppress(OSError):
                stream.close()


def probe(path: Path) -> str:
    """`"busy"` when another process holds the `flock` on `path`, else `"free"`; the file is created when missing."""
    result = subprocess.run([sys.executable, "-c", _PROBE, str(path)], capture_output=True, text=True, check=True)
    return result.stdout.strip()


def idle_child() -> subprocess.Popen[str]:
    """A child started with `close_fds=False` that runs until a line arrives on its stdin."""
    return subprocess.Popen([sys.executable, "-c", _IDLE], stdin=subprocess.PIPE, text=True, close_fds=False)


def free_to_another_thread(local: object) -> bool:
    """Whether a different thread can take `local` right now, without blocking."""
    outcome: list[bool] = []

    def take() -> None:
        got = local.acquire(blocking=False)
        if got:
            local.release()
        outcome.append(got)

    worker = threading.Thread(target=take)
    worker.start()
    worker.join(HANG_GUARD)
    assert not worker.is_alive()
    return outcome[0]


def hold(data: Path, root: Path, name: str) -> subprocess.Popen[str]:
    """A child that holds `ProcessLocks(data).lock(root, name)` until `let_go`; returns once it said `held`."""
    child = subprocess.Popen(
        [sys.executable, "-c", _HOLDER, str(data), str(root), name],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    line = child.stdout.readline().strip()
    if line != "held":
        reap(child)
        pytest.fail(f"the holder did not say 'held' (it said {line!r})")
    return child


def let_go(child: subprocess.Popen[str]) -> None:
    """Tell a `hold` child to release, and return once it has and exited cleanly."""
    child.stdin.write("\n")
    child.stdin.flush()
    assert child.stdout.readline().strip() == "released"
    child.stdin.close()
    assert child.wait() == 0
    child.stdout.close()


def lock_path_from(cwd: Path, data: Path, root: str, name: str) -> Path:
    """The path `ProcessLocks(data).lock(Path(root), name)` names in a child started in `cwd`."""
    result = subprocess.run(
        [sys.executable, "-c", _LOCK_PATH, str(data), root, name], cwd=cwd, capture_output=True, text=True, check=True
    )
    return Path(result.stdout.strip())
