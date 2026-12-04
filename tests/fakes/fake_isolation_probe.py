from collections.abc import Mapping

from unlit.modules.runs.domain.errors import IsolationUnavailableError
from unlit.modules.runs.domain.models import Launcher

Answer = tuple[Launcher, str | None] | IsolationUnavailableError


class FakeIsolationProbe:
    """`IsolationProbe` answering from `answers`, keyed by the request.

    `resolve(requested)` appends `requested` to `asked` (a list), then raises the answer when it is an
    `IsolationUnavailableError`, answers it otherwise, and answers `(requested, None)` for a request with no entry.
    """

    def __init__(self, answers: Mapping[str, Answer] | None = None) -> None:
        self.answers: dict[str, Answer] = dict(answers or {})
        self.asked: list[str] = []

    def resolve(self, requested: str) -> tuple[Launcher, str | None]:
        self.asked.append(requested)
        answer = self.answers.get(requested)
        if answer is None:
            return requested, None
        if isinstance(answer, IsolationUnavailableError):
            raise answer
        return answer
