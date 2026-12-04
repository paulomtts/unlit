from collections.abc import Sequence

from unlit.modules.runs.domain.published import CardNode


def prefix_cards(milestones: Sequence[CardNode], roots: Sequence[CardNode] = ()) -> list[CardNode]:
    """The cards whose branch prefix a board run derives, in the order `board_prefixes` reads them.

    Each of `milestones` first, in input order. Then each card of `roots`, in `roots` order, that one of `milestones`
    lists in `blocked_by` and that is not listed yet, whatever its status: a blocker that is no longer open keeps the
    prefix it ran under, so the integrate branch it left behind can be named. Only direct blockers are listed: a `roots`
    card no given milestone blocks on is not, a `blocked_by` id that is not in `roots` is ignored, and a blocker named
    twice is listed once. With no `roots` the answer is `milestones` alone. Neither input is changed.
    """
    cards = list(milestones)
    listed = {card.id for card in cards}
    blocker_ids = {blocker_id for card in milestones for blocker_id in card.blocked_by}
    for card in roots:
        if card.id in blocker_ids and card.id not in listed:
            cards.append(card)
            listed.add(card.id)
    return cards


def board_prefixes(derived: Sequence[tuple[str, object]]) -> dict[str, str]:
    """Each card's branch prefix, keyed by card id, in the order given.

    `derived` holds one `(card id, prefix)` pair per card of `prefix_cards`, in its order, the prefix as the caller
    derived it. The first pair, in order, that is wrong is refused: a prefix that is not a non-blank `str` is
    `ValueError("milestone <id> has no branch prefix (got <prefix!r>)")`; a prefix an earlier pair holds is
    `ValueError("milestones <earlier id> and <id> share the branch prefix <prefix!r>")`.
    """
    prefixes: dict[str, str] = {}
    owners: dict[str, str] = {}
    for card_id, prefix in derived:
        if not isinstance(prefix, str) or not prefix.strip():
            raise ValueError(f"milestone {card_id} has no branch prefix (got {prefix!r})")
        if prefix in owners:
            raise ValueError(f"milestones {owners[prefix]} and {card_id} share the branch prefix {prefix!r}")
        owners[prefix] = card_id
        prefixes[card_id] = prefix
    return prefixes
