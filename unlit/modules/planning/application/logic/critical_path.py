from unlit.modules.planning.application.logic.reach import in_order
from unlit.modules.planning.domain.proposal import Proposal

_Chain = tuple[int, tuple[str, ...]]


def critical_path(proposal: Proposal) -> tuple[str, ...]:
    """The heaviest chain of stories over `blocked_by`, each story weighing its number of subtasks, as the subtask keys
    from the first story to the last, each story's subtasks in `blocked_by` order.

    Only `blocked_by` entries that name a story link stories; a story without subtasks weighs nothing and adds no key.
    On a tie the chain whose last story comes first in the file wins, and walking back each story keeps its heaviest
    story blocker that comes first in the file. `()` when the proposal has no story. It never raises and always ends.
    """
    stories = proposal.stories
    place: dict[str, int] = {}
    for story in stories:
        place.setdefault(story.key, story.index)
    best: dict[str, _Chain] = {}
    for story in in_order(proposal, stories):
        blockers = sorted((key for key in set(story.blocked_by) if key in best), key=place.__getitem__)
        weight, chain = max((best[key] for key in blockers), key=_weight, default=(0, ()))
        best[story.key] = (weight + len(proposal.children(story.key)), (*chain, story.key))
    _, heaviest = max((best[story.key] for story in stories), key=_weight, default=(0, ()))
    return tuple(card.key for key in heaviest for card in in_order(proposal, proposal.children(key)))


def _weight(chain: _Chain) -> int:
    return chain[0]
