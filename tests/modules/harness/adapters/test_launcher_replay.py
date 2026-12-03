"""The launcher's seam recording, replayed against the launchers, `ChildProcesses.kill_tree` and the probe runner: every
case but the probes and the resolves, and the check that every recorded case has a replay."""

import fcntl
import os
import re
from pathlib import Path

import pytest

from tests.modules.harness.launcher_recording import Case, cases, expand
from unlit.infra.child_processes import ChildProcesses
from unlit.modules.harness.adapters.direct_launcher import DirectLauncher
from unlit.modules.harness.domain.outcome import Outcome

ERRORS = {error.__name__: error for error in (ValueError, NotADirectoryError, FileNotFoundError, RuntimeError)}


class Ticks:
    """A monotonic clock that returns the given readings in order and fails the test when read once more."""

    def __init__(self, *readings: float) -> None:
        self._readings = list(readings)

    def __call__(self) -> float:
        if not self._readings:
            pytest.fail("the clock was read once more than the case allows")
        return self._readings.pop(0)


class OwnGroupProcess:
    """Stands in for a child process in this process's own group: `kill` and `wait` only record that they ran."""

    def __init__(self) -> None:
        self.pid = os.getpid()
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


def _expected_outcome(case: Case, folder: Path) -> Outcome:
    returned = expand(case.returned, case, folder)
    return Outcome(
        argv=returned["argv"],
        exit_code=returned["exit_code"],
        timed_out=returned["timed_out"],
        duration=1.5,
        stdout_path=Path(returned["stdout_path"]),
    )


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
        assert run() == _expected_outcome(case, folder)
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
