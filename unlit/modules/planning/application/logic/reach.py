from collections.abc import Sequence

from unlit.modules.planning.domain.proposal import CardDraft, Proposal


def blockers_of(proposal: Proposal) -> dict[str, frozenset[str]]:
    """Every distinct key of `proposal.cards` mapped to every key it reaches over `blocked_by`, directly or through
    other cards; `frozenset()` for a card with no `blocked_by`.

    A card reaches itself only through a cycle. A `blocked_by` entry that names no card is in the set and is not
    followed further; when two cards share a key, the edges of the first one are followed. It never raises, always
    ends and does not change `proposal`.
    """
    return {key: _reached(proposal, key) for key in dict.fromkeys(card.key for card in proposal.cards)}


def in_order(proposal: Proposal, cards: Sequence[CardDraft]) -> tuple[CardDraft, ...]:
    """The cards of `cards`, each once, every one after each card of `cards` it reaches over `blocked_by` in
    `proposal` (through cards outside `cards` too), the lower `index` first where that does not decide.

    Cards whose blockers never all come first (a cycle) come last, by `index`. `()` gives `()`. It never raises.
    """
    reach = blockers_of(proposal)
    waiting = sorted(cards, key=lambda card: card.index)
    placed: list[CardDraft] = []
    while (ready := next((card for card in waiting if not _waits(card, waiting, reach)), None)) is not None:
        placed.append(ready)
        waiting.remove(ready)
    return (*placed, *waiting)


def _reached(proposal: Proposal, start: str) -> frozenset[str]:
    seen: set[str] = set()
    pending = [start]
    while pending:
        card = proposal.card(pending.pop())
        if card is None:
            continue
        fresh = [key for key in card.blocked_by if key not in seen]
        seen.update(fresh)
        pending.extend(fresh)
    return frozenset(seen)


def _waits(card: CardDraft, waiting: list[CardDraft], reach: dict[str, frozenset[str]]) -> bool:
    blockers = reach.get(card.key, frozenset())
    return any(other is not card and other.key in blockers for other in waiting)
