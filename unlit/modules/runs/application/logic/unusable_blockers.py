from collections.abc import Collection, Mapping, Sequence

from unlit.modules.runs.application.logic.card_status import is_landed
from unlit.modules.runs.application.logic.milestone_is_open import is_closed_unlanded, open_card_ids
from unlit.modules.runs.domain.own_runs import OwnRuns
from unlit.modules.runs.domain.published import CardNode


def unusable_blockers(
    roots: Sequence[CardNode], own: OwnRuns, waited: Mapping[str, str], finished: Collection[str] = (),
) -> dict[str, str]:
    """The milestones of `roots` no other milestone may be built on, in input order, each mapped to why and what to do,
    worded to follow `milestone <id> is blocked by milestone <id>, `.

    Only a milestone that is `is_closed_unlanded`, or is in `finished` (its run ended `done` in this board run) and not
    landed, and has an own run, none of them live, is judged, by its newest one. When
    that is the run `waited` maps it to and it is `failed` or `abandoned`, the milestone is left out: a board run waited
    for it and holds its dependents by how it ended. The others read:
    `whose run <run id> recorded no end and is not live: ...` when that run is `abandoned`, and `which is <status> over open
    cards (<ids>) while its last run <run id> ended <status>: ...` when it recorded its end, `done` included, and a card
    in play under the milestone is not finished. `whose run <run id> ended <status> after this board run had built it: ...`
    when it is `failed` and the milestone is in `finished`. No input is changed.
    """
    live = own.live()
    unusable: dict[str, str] = {}
    for card in roots:
        newest = own.newest(card.id)
        if newest is None or card.id in live:
            continue
        if newest.id == waited.get(card.id) and (newest.failed or newest.abandoned):
            continue
        if is_landed(card.status) or not (is_closed_unlanded(card) or card.id in finished):
            continue
        rerun = f"`unlit run --milestone {card.id} --branch-prefix {newest.branch_prefix}`"
        landed = f"mark {card.id} merged if its work has landed"
        left = open_card_ids(card)
        if newest.abandoned:
            unusable[card.id] = (
                f"whose run {newest.id} recorded no end and is not live: `unlit resume {newest.id}`, or {landed}"
            )
        elif left:
            unusable[card.id] = (
                f"which is {card.status} over open cards ({', '.join(left)}) while its last run {newest.id} ended"
                f" {newest.status}: build them with {rerun}, or cancel them, or {landed}"
            )
        elif newest.failed and card.id in finished:
            unusable[card.id] = (
                f"whose run {newest.id} ended {newest.status} after this board run had built it: run it again with {rerun},"
                f" or {landed}"
            )
    return unusable
