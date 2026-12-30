from collections.abc import Collection, Sequence

from unlit.modules.runs.application.logic.milestone_is_open import is_closed_unlanded
from unlit.modules.runs.domain.own_runs import OwnRuns
from unlit.modules.runs.domain.published import CardNode


def failed_milestones(roots: Sequence[CardNode], own: OwnRuns, started: Collection[str] = ()) -> dict[str, str]:
    """The milestones of `roots` a board run runs again because their last run failed, in input order, each mapped to
    the branch prefix that run recorded.

    Such a milestone is `is_closed_unlanded`, has no live own run, is not in `started`, and its newest own run is
    `failed`. No input is changed.
    """
    live = own.live()
    failed: dict[str, str] = {}
    for card in roots:
        newest = own.newest(card.id)
        if newest is None or not newest.failed or card.id in live or card.id in started:
            continue
        if is_closed_unlanded(card):
            failed[card.id] = newest.branch_prefix
    return failed
