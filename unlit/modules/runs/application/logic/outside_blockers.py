from collections.abc import Collection, Iterator, Sequence

from unlit.modules.runs.application.logic.card_status import is_finished, is_out_of_play
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.errors import StoryBlockedError
from unlit.modules.runs.domain.published import CardNode

IN_ANOTHER_MILESTONE = "they are in another milestone; run them first"
OUTSIDE_THE_MILESTONE = "they are outside this milestone; run them first"


def assert_no_open_outside_blockers(
    roots: Sequence[CardNode], milestone: CardNode, stories: Sequence[StoryPlan], *, waits_for: Collection[str] = (),
) -> None:
    """Raise `StoryBlockedError` for the first of `stories`, in order, that has a remaining subtask and a direct blocker
    outside `milestone`'s subtree that still holds it back. It names every such blocker of that story, in `blocked_by`
    order, each once, and ends with `IN_ANOTHER_MILESTONE` when each of them sits under a root card, else with
    `OUTSIDE_THE_MILESTONE`.

    A blocker is a card of `roots`, at any depth. It no longer holds back when it is finished (`done`, `merged`) or out
    of play (`canceled`, `archived`), in any case, or when it has children and every child no longer holds back by the
    same rule; an ancestor's status is not read. A blocker id naming a card of `milestone`'s subtree, a card of the
    subtree of a root card whose id is in `waits_for`, or no card of `roots`, is not judged. No input is changed.
    """
    inside = {card.id for card, _nested in _walk([milestone], nested=False)}
    cards = {
        card.id: (card, nested)
        for root in roots if root.id not in waits_for
        for card, nested in _walk([root], nested=False)
        if card.id not in inside
    }
    for story in stories:
        if not remaining_subtasks(story):
            continue
        found = [cards[dep] for dep in dict.fromkeys(story.blocked_by) if dep in cards]
        held = [(card, nested) for card, nested in found if not _released(card)]
        if held:
            advice = IN_ANOTHER_MILESTONE if all(nested for _card, nested in held) else OUTSIDE_THE_MILESTONE
            raise StoryBlockedError(story.id, story.title, [(card.id, card.title) for card, _nested in held], advice=advice)


def _walk(cards: Sequence[CardNode], *, nested: bool) -> Iterator[tuple[CardNode, bool]]:
    for card in cards:
        yield card, nested
        yield from _walk(card.children, nested=True)


def _released(card: CardNode) -> bool:
    if is_finished(card.status) or is_out_of_play(card.status):
        return True
    return bool(card.children) and all(_released(child) for child in card.children)
