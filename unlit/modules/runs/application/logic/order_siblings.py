from unlit.modules.runs.domain.errors import CensusOrderError
from unlit.modules.runs.domain.published import CardNode


def order_siblings(cards: list[CardNode] | None) -> list[CardNode]:
    """`cards` in execution order, by the `blocked_by` edges among them.

    Kahn's algorithm; `None` or no cards give `[]`. Only edges whose blocker is in `cards` count, and a duplicate
    blocker id still resolves. Ready cards go earliest-created first (`created_at or ""`, then id), and the ready queue
    is re-sorted after every pop. The same `CardNode` objects come back, reordered, in a new list; the input list is not
    touched. A card that cannot be placed (a cycle, a self-block included) raises `CensusOrderError` naming the stuck
    ids in input order; no card is ever silently dropped.
    """
    pool = list(cards or [])
    if not pool:
        return []

    by_id = {card.id: card for card in pool}
    indegree = {card.id: 0 for card in pool}
    unlocks: dict[str, list[str]] = {card.id: [] for card in pool}

    for card in pool:
        for blocker_id in card.blocked_by:
            if blocker_id not in by_id:
                continue
            unlocks[blocker_id].append(card.id)
            indegree[card.id] += 1

    def earliest_first(card_id: str) -> tuple[str, str]:
        return (by_id[card_id].created_at or "", card_id)

    ready = sorted((card.id for card in pool if indegree[card.id] == 0), key=earliest_first)
    ordered: list[CardNode] = []
    while ready:
        card_id = ready.pop(0)
        ordered.append(by_id[card_id])
        for unlocked in unlocks[card_id]:
            indegree[unlocked] -= 1
            if indegree[unlocked] == 0:
                ready.append(unlocked)
        ready.sort(key=earliest_first)

    if len(ordered) != len(pool):
        placed = {id(card) for card in ordered}
        stuck = [card.id for card in pool if id(card) not in placed]
        raise CensusOrderError(
            f"census: {len(stuck)} card(s) could not be ordered — "
            f"cyclic blocked_by among siblings: {', '.join(stuck)}"
        )
    return ordered
