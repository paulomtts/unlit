from unlit.modules.planning.domain.published import ProposalProblem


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
