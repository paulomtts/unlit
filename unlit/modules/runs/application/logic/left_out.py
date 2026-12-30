from collections.abc import Collection

from unlit.modules.runs.application.logic.card_status import is_finished, is_out_of_play
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.published import CardNode


def finished_branches(root: CardNode, branches: Collection[str], prefix: str) -> list[tuple[CardNode, CardNode, str]]:
    """Each finished card of `root`, under a story in play, whose branch under `prefix` and its title now is in
    `branches`, with its story and that branch, in the order of `root`."""
    return [
        (story, card, name)
        for story in root.children if not is_out_of_play(story.status)
        for card in story.children if is_finished(card.status)
        if (name := subtask_branch(prefix, SubtaskPlan(card.id, card.title, card.status))) in branches
    ]


def out_of_play(place: tuple[CardNode, CardNode] | None) -> str | None:
    """Why the card of `place`, a story and one of its cards, is out of play, `None` when it is in play; `place` is `None`
    for a card the milestone does not hold."""
    if place is None:
        return "it is no longer on the milestone"
    story, card = place
    if is_out_of_play(card.status):
        return f"it is {card.status.lower()}"
    return f"its story {story.id} is {story.status.lower()}" if is_out_of_play(story.status) else None
