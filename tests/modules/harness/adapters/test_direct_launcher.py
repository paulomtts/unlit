import os
import re
import sys
from pathlib import Path

import pytest

from unlit.infra.child_processes import ChildProcesses
from unlit.modules.harness.adapters.direct_launcher import DirectLauncher

EMPTY_ARGV = "launcher argv is empty: there is no program to run"

NOT_A_DIRECTORY = (
    "launcher cwd is not a directory: {cwd} -- the worktree step runs before any dispatch, so this is a bug above the"
    " launcher, not a harness failure"
)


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
