from collections.abc import Collection, Sequence

from unlit.modules.runs.domain.preflight import BoardPreflight
from unlit.modules.runs.domain.published import CardNode


def board_plan_diff(old: BoardPreflight, new: BoardPreflight, started: Collection[str]) -> list[dict[str, str]]:
    """The board-level changes from plan `old` to plan `new`, one `{"change", "milestone_id", "detail"}` dict each.

    Every value is a `str`. A card id given twice in a plan is read once, at its first place, and an id in `started`
    gives nothing; ids of `started` in neither plan are ignored. For each other milestone of `new.milestones`, in order:
    one not in `old.milestones` gives `joined` with detail `""`; one in both gives `edges` when the set of distinct ids
    of its `blocked_by` differs, with detail those ids of the new card sorted ascending and joined by `", "` (`""` when
    it has none), then `base` when its base differs, with detail `"<old base> -> <new base>"`. A milestone's base in a
    plan is `plan.bases[id]`, or the plan's `base_branch` when `bases` has no such key. Then each milestone of
    `old.milestones` not in `new.milestones`, in order, gives `dropped` with detail `""`. Two equal plans give `[]`. No
    input is changed and nothing is raised.
    """
    old_cards, new_cards = _first_cards(old.milestones), _first_cards(new.milestones)
    changes: list[dict[str, str]] = []
    for card_id, card in new_cards.items():
        if card_id in started:
            continue
        before = old_cards.get(card_id)
        if before is None:
            changes.append(_change("joined", card_id, ""))
            continue
        if set(before.blocked_by) != set(card.blocked_by):
            changes.append(_change("edges", card_id, ", ".join(sorted(set(card.blocked_by)))))
        old_base, new_base = _base(old, card_id), _base(new, card_id)
        if old_base != new_base:
            changes.append(_change("base", card_id, f"{old_base} -> {new_base}"))
    for card_id in old_cards:
        if card_id not in new_cards and card_id not in started:
            changes.append(_change("dropped", card_id, ""))
    return changes


def _first_cards(milestones: Sequence[CardNode]) -> dict[str, CardNode]:
    cards: dict[str, CardNode] = {}
    for card in milestones:
        cards.setdefault(card.id, card)
    return cards


def _base(plan: BoardPreflight, card_id: str) -> str:
    return plan.bases.get(card_id, plan.base_branch)


def _change(change: str, milestone_id: str, detail: str) -> dict[str, str]:
    return {"change": change, "milestone_id": milestone_id, "detail": detail}
