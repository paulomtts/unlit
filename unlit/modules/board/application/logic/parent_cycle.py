from collections.abc import Mapping


def closes_a_cycle(card_id: str, new_parent_id: str, parents: Mapping[str, str | None]) -> bool:
    """Whether giving the card `card_id` the parent `new_parent_id` closes a loop, `parents` mapping each card id to
    its parent's id: walking up from `new_parent_id`, true on meeting `card_id` or an id already met; false on reaching
    `None` or an id that is not a key of `parents`."""
    seen: set[str] = set()
    current: str | None = new_parent_id
    while current is not None:
        if current == card_id or current in seen:
            return True
        if current not in parents:
            return False
        seen.add(current)
        current = parents[current]
    return False
