from collections.abc import Mapping, Sequence

from unlit.modules.runs.application.logic.milestone_is_open import is_closed_unlanded, open_card_ids
from unlit.modules.runs.domain.own_runs import OwnRuns
from unlit.modules.runs.domain.published import CardNode


def unusable_blockers(roots: Sequence[CardNode], own: OwnRuns, waited: Mapping[str, str]) -> dict[str, str]:
    """The milestones of `roots` no other milestone may be built on, in input order, each mapped to why and what to do,
    worded to follow `milestone <id> is blocked by milestone <id>, `.

    Only a milestone that is `is_closed_unlanded` and has an own run, none of them live, is judged, by its newest one; when
    that is the run `waited` maps it to, a board run waited for it and holds its dependents by how it ended, and it is
    left out:
    `whose run <run id> recorded no end and is not live: ...` when that run is `abandoned`, and `which is done over open
    cards (<ids>) while its last run <run id> ended <status>: ...` when it recorded its end, `done` included, and a card
    in play under the milestone is not finished. No input is changed.
    """
    live = own.live()
    unusable: dict[str, str] = {}
    for card in roots:
        newest = own.newest(card.id)
        if newest is None or newest.id == waited.get(card.id) or card.id in live or not is_closed_unlanded(card):
            continue
        landed = f"mark {card.id} merged if its work has landed"
        left = open_card_ids(card)
        if newest.abandoned:
            unusable[card.id] = (
                f"whose run {newest.id} recorded no end and is not live: `unlit resume {newest.id}`, or {landed}"
            )
        elif left:
            unusable[card.id] = (
                f"which is done over open cards ({', '.join(left)}) while its last run {newest.id} ended"
                f" {newest.status}: build them with `unlit run --milestone {card.id} --branch-prefix {newest.branch_prefix}`,"
                f" or cancel them, or {landed}"
            )
    return unusable
