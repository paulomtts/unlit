from collections.abc import Iterable, Mapping, Sequence

from unlit.modules.workflow.domain.command_result import CommandResult

Answer = CommandResult | BaseException
"""What one call of a scripted command answers: its result, or the exception it raises."""


class FakeCommandRunner:
    """`CommandRunner` over scripted `answers`, each a `(when, answer)` pair, then `passing`, each a `when`: `run`
    appends `(argv copy, cwd, env copy or None)` to `calls` and its `nice` to `niceness`, then answers with the first
    pair of `answers` whose every `when` token is an element of `argv`, raising the answer when it is an exception; an
    answer that is a `list` is played one element per call that pair answers, in order, its last element repeating
    once they run out. Else, by the same rule, the first `when` of `passing` answers `CommandResult(0, "", "")`; no
    match raises `AssertionError` naming the argv. `is_directory(path)` is `path in directories`;
    `resolves(program, cwd)` appends `(program, cwd)` to `resolved` and is `program not in unresolvable`."""

    def __init__(
        self,
        answers: Iterable[tuple[Sequence[str], Answer | list[Answer]]] = (),
        *,
        passing: Iterable[Sequence[str]] = (),
        directories: Iterable[str] = (),
        unresolvable: Iterable[str] = (),
    ) -> None:
        self.answers = [(list(when), answer) for when, answer in answers]
        self.passing = [list(when) for when in passing]
        self.directories = set(directories)
        self.unresolvable = set(unresolvable)
        self.calls: list[tuple[list[str], str, dict[str, str] | None]] = []
        self.niceness: list[int] = []
        self.resolved: list[tuple[str, str]] = []
        self._played: dict[int, int] = {}

    def is_directory(self, path: str) -> bool:
        return path in self.directories

    def resolves(self, program: str, cwd: str) -> bool:
        self.resolved.append((program, cwd))
        return program not in self.unresolvable

    def run(self, argv: list[str], cwd: str, env: Mapping[str, str] | None, nice: int = 0) -> CommandResult:
        self.calls.append((list(argv), cwd, None if env is None else dict(env)))
        self.niceness.append(nice)
        for index, (when, answer) in enumerate(self.answers):
            if all(token in argv for token in when):
                chosen = self._turn(index, answer) if isinstance(answer, list) else answer
                if isinstance(chosen, BaseException):
                    raise chosen
                return chosen
        for when in self.passing:
            if all(token in argv for token in when):
                return CommandResult(0, "", "")
        raise AssertionError(f"no scripted answer for {argv!r}")

    def _turn(self, index: int, answers: list[Answer]) -> Answer:
        turn = self._played.get(index, 0)
        self._played[index] = turn + 1
        return answers[min(turn, len(answers) - 1)]


def a_result(stdout: str = "", returncode: int = 0) -> CommandResult:
    """The `CommandResult` of a command that exited `returncode` having printed `stdout`, and nothing on stderr."""
    return CommandResult(returncode, stdout, "")
