from unlit.modules.planning.domain.limits import MAX_FILES, MAX_LINES
from unlit.modules.planning.domain.proposal import CardDraft, Proposal
from unlit.modules.planning.domain.published import Finding

_RULE = "SIZE"


def counted_files(card: CardDraft) -> tuple[str, ...]:
    """The entries of `card.files` in their order, as written, without each entry whose last `/`-separated segment is
    `__init__.py` and each entry that starts with `tests/`. It raises nothing for any card."""
    return tuple(each for each in card.files if not each.startswith("tests/") and each.split("/")[-1] != "__init__.py")


def size_findings(proposal: Proposal) -> list[Finding]:
    """Every breach of the rule SIZE by the subtasks of `proposal`, in file order of the card at fault; `[]` when it
    passes.

    A subtask's `est_lines` above `MAX_LINES` is reported at `cards[i].est_lines` (`None` is not judged), and more than
    `MAX_FILES` counted files (`counted_files`) at `cards[i].files`, in that order; each message names the number found
    and the limit. A milestone, a story or a card that is not placed is not judged. It raises nothing for any
    `Proposal`.
    """
    return [finding for card in proposal.subtasks for finding in _card_findings(card)]


def _card_findings(card: CardDraft) -> list[Finding]:
    found: list[Finding] = []
    if card.est_lines is not None and card.est_lines > MAX_LINES:
        found.append(Finding(_RULE, f"{card.path}.est_lines", f"est_lines is {card.est_lines}; at most {MAX_LINES}"))
    counted = len(counted_files(card))
    if counted > MAX_FILES:
        message = f"names {counted} counted files; at most {MAX_FILES}, not counting __init__.py and tests/"
        found.append(Finding(_RULE, f"{card.path}.files", message))
    return found
