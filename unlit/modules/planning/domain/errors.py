from unlit.modules.planning.domain.published import ProposalProblem


class ProposalMalformed(Exception):
    """A proposal file's text is not a proposal; `problems` holds at least one problem, in the order they were found."""

    def __init__(self, problems: tuple[ProposalProblem, ...]) -> None:
        super().__init__(problems)
        self.problems = problems
