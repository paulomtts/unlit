from collections.abc import Iterable, Mapping, Sequence

from unlit.modules.workflow.domain.command_result import CommandResult


class FakeCommandRunner:
    """`CommandRunner` over scripted `answers`, each a `(when, answer)` pair: `run` appends `(argv copy, cwd, env copy
    or None)` to `calls`, then answers with the first pair whose every `when` token is an element of `argv`, raising
    the answer when it is an exception; no match raises `AssertionError` naming the argv. `is_directory(path)` is
    `path in directories`; `resolves(program, cwd)` appends `(program, cwd)` to `resolved` and is `program not in
    unresolvable`."""

    def __init__(
        self,
        answers: Iterable[tuple[Sequence[str], CommandResult | BaseException]] = (),
        *,
        directories: Iterable[str] = (),
        unresolvable: Iterable[str] = (),
    ) -> None:
        self.answers = [(list(when), answer) for when, answer in answers]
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
        raise AssertionError(f"no scripted answer for {argv!r}")
