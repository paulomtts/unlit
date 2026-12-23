from unlit.modules.planning.domain.proposal import CardDraft, Proposal
from unlit.modules.planning.domain.published import Finding

_RULE = "FILES"


def files_findings(proposal: Proposal) -> list[Finding]:
    """Every breach of the rule FILES by the subtasks of `proposal`, in file order of the card at fault; `[]` when it
    passes.

    A subtask names at least one file (else the one finding at `cards[i].files`). Each entry `cards[i].files[j]` draws
    at most one finding, the first that applies: empty, whitespace at either end (a blank entry too), a backslash,
    absolute, a `.` or `..` segment, an empty segment, or the same string as an earlier entry of the card (the repeat
    names the first one). A milestone, a story or a card that is not placed is not judged. It raises nothing for any `Proposal`.
    """
    return [finding for card in proposal.subtasks for finding in _card_findings(card)]


def _card_findings(card: CardDraft) -> list[Finding]:
    if not card.files:
        return [Finding(_RULE, f"{card.path}.files", "a subtask names at least one file")]
    found: list[Finding] = []
    first: dict[str, int] = {}
    for place, entry in enumerate(card.files):
        message = _shape_problem(entry) or _repeat_problem(card, entry, first.get(entry))
        if message is not None:
            found.append(Finding(_RULE, f"{card.path}.files[{place}]", message))
        first.setdefault(entry, place)
    return found


def _shape_problem(entry: str) -> str | None:
    if entry == "":
        return "is empty; an entry names a file"
    if entry != entry.strip():
        return f'"{entry}" has whitespace at an end; an entry names a file as written in the repository'
    if "\\" in entry:
        return f'"{entry}" has a backslash; a path uses / as its separator'
    if entry.startswith("/"):
        return f'"{entry}" is absolute; a path is relative to the repository'
    segments = entry.split("/")
    dot = next((each for each in segments if each in (".", "..")), None)
    if dot is not None:
        return f'"{entry}" has a "{dot}" segment; a path has no . or .. segment'
    if "" in segments:
        return f'"{entry}" has an empty segment'
    return None


def _repeat_problem(card: CardDraft, entry: str, earlier: int | None) -> str | None:
    return None if earlier is None else f'"{entry}" is already {card.path}.files[{earlier}]'
