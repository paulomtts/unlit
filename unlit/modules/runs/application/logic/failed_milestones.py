from collections.abc import Collection, Sequence

from unlit.modules.runs.application.logic.milestone_is_open import is_closed_unlanded, milestone_is_open, open_card_ids
from unlit.modules.runs.domain.own_runs import OwnRuns
from unlit.modules.runs.domain.published import CardNode


def failed_milestones(roots: Sequence[CardNode], own: OwnRuns, started: Collection[str] = ()) -> dict[str, str]:
    """The milestones of `roots` a board run runs again because their last run failed and an open milestone waits for
    them, in input order, each mapped to the branch prefix that run recorded.

    Such a milestone is `is_closed_unlanded` with no open card under it, has no live own run, is not in `started`, its
    newest own run is `failed`, and it is named in the `blocked_by` of a milestone that waits: an open one
    (`milestone_is_open`) that is not in `started` and has no live own run, or another milestone of the answer. No input
    is changed.
    """
    live = own.live()
    by_id = {card.id: card for card in roots}
    running = {*live, *started}
    waiting = [card for card in roots if card.id not in running and milestone_is_open(card)]
    failed: set[str] = set()
    while waiting:
        for blocker_id in waiting.pop().blocked_by:
            blocker, newest = by_id.get(blocker_id), own.newest(blocker_id)
            if blocker is None or newest is None or blocker_id in running or blocker_id in failed:
                continue
            if newest.failed and is_closed_unlanded(blocker) and not open_card_ids(blocker):
                failed.add(blocker_id)
                waiting.append(blocker)
    return {
        card.id: newest.branch_prefix for card in roots if card.id in failed and (newest := own.newest(card.id)) is not None
    }
