from unlit.modules.planning.domain.published import ProposalProblem
from unlit.modules.planning.domain.verdict import Verdict


class ProposalMalformed(Exception):
    """A proposal file's text is not a proposal; `problems` holds at least one problem, in the order they were found."""

    def __init__(self, problems: tuple[ProposalProblem, ...]) -> None:
        super().__init__(problems)
        self.problems = problems


class ProposalUnreadable(Exception):
    """A proposal file cannot be read as text; `reason` names the cause and is never empty."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class ProposalRejected(Exception):
    """A read proposal breaks at least one rule; `verdict` is its judgement and holds at least one finding."""

    def __init__(self, verdict: Verdict) -> None:
        super().__init__(verdict)
        self.verdict = verdict


class PlanBoardRefused(Exception):
    """The board would not answer, or holds cards the proposal cannot be applied over; `message` is the reason and is
    never empty."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class ApplyStopped(Exception):
    """An apply stopped by a board refusal; `message` is the board's reason and is never empty; `created` holds the plan
    keys of the cards the apply created before the refusal, in the order created, possibly empty."""

    def __init__(self, message: str, created: tuple[str, ...]) -> None:
        super().__init__(message, created)
        self.message = message
        self.created = created
