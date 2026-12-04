from collections.abc import Mapping, Sequence

from unlit.modules.runs.application.logic.claim_keys import milestone_claims
from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
from unlit.modules.runs.domain.published import CardNode


def board_claims(milestones: Sequence[CardNode], prefixes: Mapping[str, str]) -> list[str]:
    """Every milestone's `milestone_claims`, in the order given, each over the stories `flatten_milestone` reads and the
    milestone's prefix in `prefixes`, concatenated; a key already listed is not repeated and its first occurrence keeps
    its place, so a milestone given twice adds nothing the second time."""
    keys: list[str] = []
    for card in milestones:
        keys.extend(milestone_claims(card.id, flatten_milestone(card).stories, prefixes[card.id]))
    return list(dict.fromkeys(keys))
