"""Use case: claim a slot of a class before a step starts, the slot line held by real processes on one machine."""
import contextlib
import os
import signal
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.modules.resources.application.host_files import fixed

ROOT = Path(__file__).parents[4]
"""The repository root: the working directory of every child, from which the child's module path resolves."""

ASKER = "tests.modules.resources.application.line_asker"
"""The module path of the child program."""


def end(child: subprocess.Popen[str]) -> None:
    """Kill `child` with `SIGKILL`, stopped or not, reap it and close its pipes; a child already ended or reaped is only
    closed, and nothing raises."""
    child.kill()
    child.wait()
    for pipe in (child.stdin, child.stdout, child.stderr):
        if pipe is not None:
            with contextlib.suppress(OSError):
                pipe.close()


def ask(child: subprocess.Popen[str], command: str) -> str:
    """Send `command` to `child` as one line and answer its one-line reply, stripped. When the child gives no reply
    because it ended or closed its output, it is killed and reaped and the test fails with the child's error output."""
    assert child.stdin is not None and child.stdout is not None and child.stderr is not None
    with contextlib.suppress(BrokenPipeError):
        child.stdin.write(command + "\n")
        child.stdin.flush()
    reply = child.stdout.readline()
    if not reply:
        child.kill()
        child.wait()
        error = child.stderr.read()
        end(child)
        pytest.fail(f"the child gave no reply to {command!r}; its error output: {error}")
    return reply.strip()


class Children:
    """The children of one test, all over the data, config and host folders of one machine under the test's folder,
    whose machine file is `fixed(2, 1)`: one `gate` slot machine-wide."""

    def __init__(self, root: Path) -> None:
        self._folders = [root / "data", root / "config", root / "host"]
        for folder in self._folders:
            folder.mkdir()
        (root / "config" / "config.toml").write_text(fixed(2, 1), encoding="utf-8")
        self._started: list[subprocess.Popen[str]] = []

    def start(self) -> subprocess.Popen[str]:
        """Start one child program over the machine's folders, with the environment inherited unchanged."""
        return self.run([sys.executable, "-m", ASKER, *(str(folder) for folder in self._folders)])

    def run(self, argv: list[str]) -> subprocess.Popen[str]:
        """Start `argv` from the repository root with its three standard streams piped as text, ended by `end_all`."""
        child = subprocess.Popen(
            argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=ROOT
        )
        self._started.append(child)
        return child

    def end_all(self) -> None:
        """End every child started, in the order they were started."""
        for child in self._started:
            end(child)


@pytest.fixture
def children(tmp_path: Path) -> Iterator[Children]:
    """The test's children; every one is killed, reaped and closed when the test ends, also when it fails."""
    started = Children(tmp_path)
    try:
        yield started
    finally:
        started.end_all()


def test_a_child_that_ends_without_a_reply_fails_the_ask_with_its_error_output(children):
    child = children.run([sys.executable, "-c", "import sys; sys.stderr.write('no app here'); sys.exit(3)"])

    with pytest.raises(pytest.fail.Exception, match="no app here"):
        ask(child, "claim")

    assert child.poll() is not None


def test_three_processes_get_the_slot_in_the_order_they_were_refused(children):
    x, a, b, c = (children.start() for _ in range(4))
    assert ask(x, "claim") == "granted"
    assert [ask(a, "claim"), ask(b, "claim"), ask(c, "claim")] == ["limit", "limit", "limit"]

    assert ask(x, "release") == "done"
    assert [ask(c, "claim"), ask(b, "claim"), ask(a, "claim")] == ["line", "line", "granted"]

    assert ask(a, "release") == "done"
    assert [ask(c, "claim"), ask(b, "claim")] == ["line", "granted"]

    assert ask(b, "release") == "done"
    assert ask(c, "claim") == "granted"


def test_a_killed_first_in_line_is_passed_at_the_next_ask(children):
    x, a, b = (children.start() for _ in range(3))
    assert ask(x, "claim") == "granted"
    assert [ask(a, "claim"), ask(b, "claim")] == ["limit", "limit"]

    a.kill()
    assert a.wait() == -signal.SIGKILL
    assert ask(x, "release") == "done"

    assert ask(b, "claim") == "granted"


def test_a_stopped_first_in_line_is_passed_after_two_asks_and_is_first_again_when_it_wakes(children):
    x, a, b = (children.start() for _ in range(3))
    assert ask(x, "claim") == "granted"
    assert [ask(a, "claim"), ask(b, "claim")] == ["limit", "limit"]

    os.kill(a.pid, signal.SIGSTOP)
    _, status = os.waitpid(a.pid, os.WUNTRACED)
    assert os.WIFSTOPPED(status)
    assert ask(x, "release") == "done"

    assert [ask(b, "claim"), ask(b, "claim"), ask(b, "claim")] == ["line", "line", "granted"]

    os.kill(a.pid, signal.SIGCONT)
    assert ask(b, "release") == "done"

    assert [ask(b, "claim"), ask(a, "claim")] == ["line", "granted"]
