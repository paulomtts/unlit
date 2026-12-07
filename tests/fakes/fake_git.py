from collections.abc import Mapping, Sequence

from unlit.modules.workflow.domain.errors import GitError

Answer = str | GitError


class FakeGitPort:
    """`GitPort` answering from a script keyed by the whole argv.

    A `str` answer is returned on every call with that argv; a `GitError` answer is raised, that very object, on every
    call; a sequence answer (a `list` or a `tuple`) gives its items one per call, in order, and an argv whose sequence
    is used up is unscripted. An unscripted argv raises `LookupError`, a bug of the test and never a git failure.
    `calls` holds a copy of every argv run was given, in order, a failing one included, and `timeouts` the `(argv,
    timeout)` of every call given a timeout.
    """

    def __init__(self, answers: Mapping[tuple[str, ...], Answer | Sequence[Answer]] | None = None) -> None:
        self.answers: dict[tuple[str, ...], Answer | list[Answer]] = {
            key: answer if isinstance(answer, (str, GitError)) else list(answer) for key, answer in (answers or {}).items()
        }
        self.calls: list[list[str]] = []
        self.timeouts: list[tuple[list[str], float]] = []

    def run(self, argv: Sequence[str], *, timeout: float | None = None) -> str:
        self.calls.append(list(argv))
        if timeout is not None:
            self.timeouts.append((list(argv), timeout))
        answer = self.answers.get(tuple(argv))
        if isinstance(answer, list):
            answer = answer.pop(0) if answer else None
        if answer is None:
            raise LookupError(f"no git answer scripted for {list(argv)!r}")
        if isinstance(answer, GitError):
            raise answer
        return answer
