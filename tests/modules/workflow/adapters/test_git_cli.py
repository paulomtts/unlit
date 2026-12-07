import subprocess
from collections.abc import Sequence

import pytest

from unlit.infra.command_runs import CommandRuns
from unlit.modules.workflow.adapters.git_cli import GitCli
from unlit.modules.workflow.domain.errors import GitError

ARGV = ["-C", "/abs/repo", "rev-parse", "HEAD"]


class StubRuns(CommandRuns):
    def __init__(self, answer: tuple[int, str, str] | OSError | subprocess.TimeoutExpired) -> None:
        self.answer = answer
        self.asked: list[list[str]] = []
        self.timeouts: list[float | None] = []

    def run(self, argv: Sequence[str], *, timeout: float | None = None) -> tuple[int, str, str]:
        self.asked.append(list(argv))
        self.timeouts.append(timeout)
        if isinstance(self.answer, (OSError, subprocess.TimeoutExpired)):
            raise self.answer
        return self.answer


def test_stdout_is_returned_untouched_on_exit_zero():
    runs = StubRuns((0, "abc123\n", "a warning\n"))

    assert GitCli(runs=runs).run(ARGV) == "abc123\n"
    assert runs.asked == [["git", *ARGV]]


def test_the_executable_heads_the_command():
    runs = StubRuns((0, "", ""))

    GitCli(executable="/opt/git/bin/git", runs=runs).run(ARGV)

    assert runs.asked == [["/opt/git/bin/git", *ARGV]]


@pytest.mark.parametrize("output, message", [
    pytest.param((128, "out\n", "  fatal: not a git repository\n"), "fatal: not a git repository",
                 id="stderr stripped wins"),
    pytest.param((1, "  conflict in a.txt\n", " \n"), "conflict in a.txt", id="stdout stripped when stderr is blank"),
    pytest.param((1, "\n", ""), "no output", id="no output when both are blank"),
])
def test_a_non_zero_exit_becomes_a_git_error(output, message):
    with pytest.raises(GitError) as raised:
        GitCli(runs=StubRuns(output)).run(ARGV)

    assert (raised.value.message, raised.value.argv, raised.value.exit_code) == (message, ARGV, output[0])
    assert str(raised.value) == f"{message} (argv={ARGV!r}, exit_code={output[0]})"


def test_a_missing_program_becomes_a_git_error_with_no_exit_code():
    missing = FileNotFoundError(2, "No such file or directory", "/nowhere/git")

    with pytest.raises(GitError) as raised:
        GitCli(executable="/nowhere/git", runs=StubRuns(missing)).run(ARGV)

    assert str(raised.value) == (
        "could not run git: No such file or directory (argv=['-C', '/abs/repo', 'rev-parse', 'HEAD'], exit_code=None)"
    )
    assert (raised.value.message, raised.value.exit_code) == ("could not run git: No such file or directory", None)
    assert raised.value.__cause__ is missing


def test_any_other_os_error_starting_it_propagates_as_it_is():
    refused = PermissionError(13, "Permission denied", "/opt/git")

    with pytest.raises(PermissionError) as raised:
        GitCli(executable="/opt/git", runs=StubRuns(refused)).run(ARGV)

    assert raised.value is refused


def test_the_timeout_reaches_the_run_and_a_git_that_does_not_finish_is_a_git_error():
    hung = subprocess.TimeoutExpired(["git", *ARGV], 600.0)
    runs = StubRuns(hung)

    with pytest.raises(GitError) as raised:
        GitCli(runs=runs).run(ARGV, timeout=600.0)

    assert (raised.value.message, raised.value.exit_code, raised.value.__cause__, runs.timeouts) == (
        "git did not finish within 600s", None, hung, [600.0],
    )

