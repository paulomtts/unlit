from dataclasses import dataclass


@dataclass(frozen=True)
class ProposalProblem:
    """One reason a proposal file's text is not a proposal: `path` names the field at fault (`$` for the whole
    document, `slug`, `requirements[1]`, `cards[2].files[0]`), `message` says what is wrong with it."""

    path: str
    message: str


@dataclass(frozen=True)
class Finding:
    """One breach of a rule by a read proposal: the rule's name, the path of the field at fault and a message."""

    rule: str
    path: str
    message: str
