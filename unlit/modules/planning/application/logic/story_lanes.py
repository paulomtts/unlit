from unlit.modules.planning.domain.proposal import Proposal


def story_levels(proposal: Proposal) -> tuple[tuple[str, ...], ...]:
    """The story keys in dependency levels: the first level holds every story with no story blocker, and each next
    level every story not yet placed whose story blockers are all in earlier levels.

    A `blocked_by` entry that names a subtask, the milestone or no card is ignored. Each level lists its keys in file
    order and no level is empty; `()` when the proposal has no story. Stories on a cycle, which never become ready, form
    one last level in file order. It never raises.
    """
    rest = proposal.stories
    keys = {story.key for story in rest}
    placed: set[str] = set()
    levels: list[tuple[str, ...]] = []
    while rest:
        ready = tuple(story for story in rest if keys.intersection(story.blocked_by) <= placed) or rest
        levels.append(tuple(story.key for story in ready))
        placed.update(story.key for story in ready)
        rest = tuple(story for story in rest if story not in ready)
    return tuple(levels)


def lanes(proposal: Proposal) -> tuple[str, ...]:
    """The story keys of the widest level of `story_levels`, the first of the widest on a tie; `()` when the proposal
    has no story. It never raises."""
    return max(story_levels(proposal), key=len, default=())
