from collections.abc import Mapping, Sequence

from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.application.logic.card_status import is_out_of_play
from unlit.modules.runs.domain.census import RecordedWork
from unlit.modules.runs.domain.integration import INTEGRATE_STORY_ID
from unlit.modules.runs.domain.models import Run, StoryRun, SubtaskRun
from unlit.modules.runs.domain.published import CardNode


def recorded_work(run: Run, root: CardNode) -> RecordedWork:
    """What `run` built and began, read from its rows and from the board's tree `root`; neither is changed.

    The story `integrate` and its subtasks appear in no field. `stories` holds the id of every other story row, whatever
    its status. `branches` maps every subtask of those stories whose row is `done` to that row's branch; `begun` maps
    every other one `has_begun` holds for to its row's branch.

    `kept` holds the ids of `branches` that stay links of their story's stack when they are out of play (`canceled` or
    `archived`, in any case). The recorded stack of a story is its begun rows, `done` ones included, each standing on
    the card of the story whose short id ends its row's base branch, or on the story's root when there is none. A card
    is passed over when it is not in play and another card stands in the same place that is in play, or whose row comes
    later. A `done` card is kept unless it, or a card under it in the recorded stack, was passed over. A row that has not
    begun is no evidence. A subtask its story does not hold in `root` is not in play, and a story `root` does not
    hold keeps none.
    """
    stories = [story for story in run.stories if story.card_id != INTEGRATE_STORY_ID]
    nodes = {node.id: node for node in root.children}
    rows = [row for story in stories for row in story.subtasks]
    return RecordedWork(
        branches={row.card_id: row.branch for row in rows if row.status == "done"},
        begun={row.card_id: row.branch for row in rows if row.status != "done" and has_begun(row)},
        kept=frozenset(
            card for story in stories if story.card_id in nodes for card in _kept(story, nodes[story.card_id])
        ),
        stories=frozenset(story.card_id for story in stories),
    )


def has_begun(row: SubtaskRun) -> bool:
    """True when the run worked on the subtask of `row`: its status is not `pending`, or it holds a phase, as the row of
    a built card a resume planned again does."""
    return row.status != "pending" or bool(row.phases)


def _kept(story: StoryRun, node: CardNode) -> set[str]:
    begun = [row for row in story.subtasks if has_begun(row)]
    under = _under(begun, {*(row.card_id for row in begun), *(card.id for card in node.children)})
    passed = _passed_over(under, {card.id for card in node.children if not is_out_of_play(card.status)})
    return {row.card_id for row in begun if row.status == "done" and passed.isdisjoint(_down(row.card_id, under))}


def _under(begun: Sequence[SubtaskRun], cards: set[str]) -> dict[str, str | None]:
    named = {short_id(card): card for card in cards}
    return {row.card_id: named.get(row.base_branch[-8:]) for row in begun}


def _passed_over(under: Mapping[str, str | None], in_play: set[str]) -> set[str]:
    placed = list(enumerate(under))
    return {
        card for index, card in placed
        if card not in in_play
        and any(under[other] == under[card] and (other in in_play or later > index) for later, other in placed)
    }


def _down(card: str, under: Mapping[str, str | None]) -> list[str]:
    path: list[str] = []
    step: str | None = card
    while step in under and step not in path:
        path.append(step)
        step = under[step]
    return path
