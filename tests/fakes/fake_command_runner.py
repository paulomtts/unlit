from collections.abc import Iterable, Mapping, Sequence

from unlit.modules.workflow.domain.command_result import CommandResult


class FakeCommandRunner:
    """`CommandRunner` over scripted `answers`, each a `(when, answer)` pair, then `passing`, each a `when`: `run`
    appends `(argv copy, cwd, env copy or None)` to `calls`, then answers with the first pair of `answers` whose every
    `when` token is an element of `argv`, raising the answer when it is an exception; else, by the same rule, the first
    `when` of `passing` answers `CommandResult(0, "", "")`; no match raises `AssertionError` naming the argv.
    `is_directory(path)` is `path in directories`; `resolves(program, cwd)` appends `(program, cwd)` to `resolved` and
    is `program not in unresolvable`."""

    def __init__(
        self,
        answers: Iterable[tuple[Sequence[str], CommandResult | BaseException]] = (),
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
        self.resolved: list[tuple[str, str]] = []

    def is_directory(self, path: str) -> bool:
        return path in self.directories

    def resolves(self, program: str, cwd: str) -> bool:
        self.resolved.append((program, cwd))
        return program not in self.unresolvable

    def run(self, argv: list[str], cwd: str, env: Mapping[str, str] | None) -> CommandResult:
        self.calls.append((list(argv), cwd, None if env is None else dict(env)))
        for when, answer in self.answers:
            if all(token in argv for token in when):
                if isinstance(answer, BaseException):
                    raise answer
                return answer
        for when in self.passing:
            if all(token in argv for token in when):
                return CommandResult(0, "", "")
        raise AssertionError(f"no scripted answer for {argv!r}")


def a_result(stdout: str = "", returncode: int = 0) -> CommandResult:
    """The `CommandResult` of a command that exited `returncode` having printed `stdout`, and nothing on stderr."""
    return CommandResult(returncode, stdout, "")
