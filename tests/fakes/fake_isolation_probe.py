from collections.abc import Mapping

from unlit.modules.runs.domain.errors import IsolationUnavailableError
from unlit.modules.runs.domain.models import Launcher

Answer = tuple[Launcher, str | None] | IsolationUnavailableError

_UNSCRIPTED: dict[str, Launcher] = {"auto": "bwrap", "none": "direct"}


class FakeIsolationProbe:
    """`IsolationProbe` answering from `answers`, keyed by the request.

    `resolve(requested)` appends `requested` to `asked` (a list), then raises the answer when it is an
    `IsolationUnavailableError` and answers it otherwise. A request with no entry is answered as the real probe answers
    a host that can start `bwrap`: `auto` is `("bwrap", None)`, `none` is `("direct", None)`, and any other request is
    `(requested, None)`.
    """

    def __init__(self, answers: Mapping[str, Answer] | None = None) -> None:
        self.answers: dict[str, Answer] = dict(answers or {})
        self.asked: list[str] = []

    def resolve(self, requested: str) -> tuple[Launcher, str | None]:
        self.asked.append(requested)
        answer = self.answers.get(requested)
        if answer is None:
            return _UNSCRIPTED.get(requested, requested), None
        if isinstance(answer, IsolationUnavailableError):
            raise answer
        return answer
