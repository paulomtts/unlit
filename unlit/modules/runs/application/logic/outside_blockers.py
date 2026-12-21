from collections.abc import Iterator, Sequence

from unlit.modules.runs.application.logic.card_status import is_finished, is_out_of_play
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.errors import StoryBlockedError
from unlit.modules.runs.domain.published import CardNode

OUTSIDE_ADVICE = "they are in another milestone; run them first"


def assert_no_open_outside_blockers(roots: Sequence[CardNode], milestone: CardNode, stories: Sequence[StoryPlan]) -> None:
    """Raise `StoryBlockedError`, with `OUTSIDE_ADVICE`, for the first of `stories`, in order, that has a remaining
    subtask and a direct blocker outside `milestone`'s subtree that is open: a card of `roots`, at any depth, neither
    finished nor out of play, in any case. It names every such blocker of that story, in `blocked_by` order, each once.

    A blocker id naming a card of `milestone`'s subtree, or no card of `roots`, is not judged. No input is changed.
    """
    inside = {card.id for card in _walk([milestone])}
    cards = {card.id: card for card in _walk(roots) if card.id not in inside}
    for story in stories:
        if not remaining_subtasks(story):
            continue
        blockers = [cards[dep] for dep in dict.fromkeys(story.blocked_by) if dep in cards]
        held = [card for card in blockers if not is_finished(card.status) and not is_out_of_play(card.status)]
        if held:
            raise StoryBlockedError(story.id, story.title, [(card.id, card.title) for card in held], advice=OUTSIDE_ADVICE)


def _walk(cards: Sequence[CardNode]) -> Iterator[CardNode]:
    for card in cards:
        yield card
        yield from _walk(card.children)
