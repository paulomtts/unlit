from collections.abc import Collection, Mapping, Sequence

from unlit.modules.runs.application.logic.integration_order import integration_branch
from unlit.modules.runs.application.logic.milestone_is_open import milestone_is_open
from unlit.modules.runs.domain.own_runs import OwnRuns
from unlit.modules.runs.domain.published import CardNode


def recorded_prefixes(
    cards: Sequence[CardNode], prefixes: Mapping[str, str], own: OwnRuns, *, also_open: Collection[str] = (),
) -> dict[str, str]:
    """`prefixes` with each card of `cards` that is not open (`milestone_is_open(card, also_open)`) and has an own run
    under the prefix its newest own run recorded, in `cards` order.

    A card with neither such a run nor a key of `prefixes` gets no key. No input is changed.
    """
    recorded: dict[str, str] = {}
    for card in cards:
        newest = None if milestone_is_open(card, also_open) else own.newest(card.id)
        if newest is not None:
            recorded[card.id] = newest.branch_prefix
        elif card.id in prefixes:
            recorded[card.id] = prefixes[card.id]
    return recorded


def standing_prefixes(
    prefixes: Mapping[str, str], recorded: Mapping[str, str], own: OwnRuns, local_branches: Collection[str],
) -> dict[str, str]:
    """`recorded`, except that a milestone keeps its prefix of `prefixes` when the integrate branch of the recorded one
    is not in `local_branches`, that of the other is, and no own run of the milestone recorded the other: a branch a
    run left under an older prefix is never taken for the work of the newest run. No input is changed."""
    standing = dict(recorded)
    for card_id, prefix in prefixes.items():
        if card_id not in recorded or integration_branch(recorded[card_id]) in local_branches:
            continue
        if integration_branch(prefix) in local_branches and not own.ran_under(card_id, prefix):
            standing[card_id] = prefix
    return standing
