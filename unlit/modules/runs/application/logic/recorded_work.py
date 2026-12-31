from collections.abc import Collection, Mapping, Sequence
from dataclasses import replace
from datetime import datetime

from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.application.logic.card_status import is_out_of_play
from unlit.modules.runs.domain.census import RecordedWork
from unlit.modules.runs.domain.integration import INTEGRATE_STORY_ID
from unlit.modules.runs.domain.models import Run, StoryRun, SubtaskRun
from unlit.modules.runs.domain.published import CardNode

LAST_PHASE = "mark_done"
"""The last phase of every flow a card is driven with; it starts once the card's work is complete and verified."""

_NOT_STARTED = frozenset({"todo", "blocked"})


def recorded_work(run: Run, root: CardNode) -> RecordedWork:
    """What `run` built and began, read from its rows and from the board's tree `root`; neither is changed.

    The story `integrate` and its subtasks appear in no field. `stories` holds the id of every other story row, whatever
    its status. `branches` maps every subtask of those stories whose row is `done` to that row's branch; `begun` maps
    every other one `has_begun` holds for to its row's branch.

    `kept` holds the ids of `branches` that stay links of their story's stack when they are out of play (`canceled` or
    `archived`, in any case). The recorded stack of a story is its begun rows, `done` ones included, each standing on
    the card of the story whose short id ends its row's base branch, or on the story's root when there is none. A card
    is passed over when it is not in play and another card stands in the same place that is in play, or whose row is
    `done` and whose last phase started later; with no such times both stay. A `done` card its story holds is kept unless
    it, or a card under it in the recorded stack, was passed over. A row that has not begun is no evidence. A subtask its
    story does not hold in `root` is neither in play nor kept.

    `unmarked` holds the ids of `branches` whose card reads `todo` or `blocked` and was last written before the last
    phase of its row started: that phase marks the card `done`, so nobody, the run included, has written it since.
    `completed` holds the ids of `begun` whose row's last started phase is `mark_done`, the last of every flow.
    """
    stories = [story for story in run.stories if story.card_id != INTEGRATE_STORY_ID]
    nodes = {node.id: node for node in root.children}
    cards = {card.id: card for node in root.children for card in node.children}
    rows = [row for story in stories for row in story.subtasks]
    return RecordedWork(
        branches={row.card_id: row.branch for row in rows if row.status == "done"},
        begun={row.card_id: row.branch for row in rows if row.status != "done" and has_begun(row)},
        kept=frozenset(
            card for story in stories if story.card_id in nodes for card in _kept(story, nodes[story.card_id])
        ),
        stories=frozenset(story.card_id for story in stories),
        unmarked=frozenset(row.card_id for row in rows if row.status == "done" and _unmarked(row, cards.get(row.card_id))),
        completed=frozenset(row.card_id for row in rows if row.status != "done" and has_completed(row)),
    )


def last_kept(planned: CardNode, root: CardNode, recorded: RecordedWork) -> dict[str, str]:
    """The branch of each card of `recorded.kept` that is out of play in `root` and the last of its story in play in
    `planned`, the tree `built_tree` made of `root`, by card id. A card is the last when none in play is blocked by it."""
    out = {card.id for story in root.children for card in story.children if is_out_of_play(card.status)} & recorded.kept
    return {
        card.id: recorded.branches[card.id]
        for story in planned.children for card in story.children
        if card.id in out and not any(card.id in each.blocked_by and not is_out_of_play(each.status) for each in story.children)
    }


def without_kept(recorded: RecordedWork, cards: Collection[str]) -> RecordedWork:
    """`recorded` with the ids `cards` no longer in `kept`."""
    return replace(recorded, kept=recorded.kept - set(cards))


def has_begun(row: SubtaskRun) -> bool:
    """True when the run worked on the subtask of `row`: its status is not `pending`, or it holds a phase, as the row of
    a built card a resume planned again does."""
    return row.status != "pending" or bool(row.phases)


def has_finished(row: SubtaskRun) -> bool:
    """True when the run ever finished the subtask of `row`: its status is `done`, or its phase `mark_done` started, even
    before a later build of the card that has not ended."""
    return row.status == "done" or any(phase.name == LAST_PHASE and phase.started_at is not None for phase in row.phases)


def has_completed(row: SubtaskRun) -> bool:
    """True when the last phase of `row` that started is `mark_done`: the run finished the subtask and has not begun to build
    it again since. Its status is not read."""
    started = {phase.name: phase.started_at for phase in row.phases if phase.started_at is not None}
    return LAST_PHASE in started and started[LAST_PHASE] == max(started.values())


def _unmarked(row: SubtaskRun, card: CardNode | None) -> bool:
    last = _last_start(row)
    if card is None or card.written_at is None or last is None or card.status.lower() not in _NOT_STARTED:
        return False
    try:
        return datetime.fromisoformat(card.written_at) < last
    except (TypeError, ValueError):
        return False


def _kept(story: StoryRun, node: CardNode) -> set[str]:
    begun = [row for row in story.subtasks if has_begun(row)]
    under = _under(begun, {*(row.card_id for row in begun), *(card.id for card in node.children)})
    passed = _passed_over(begun, under, {card.id for card in node.children if not is_out_of_play(card.status)})
    held = {card.id for card in node.children}
    built = [row.card_id for row in begun if row.status == "done" and row.card_id in held]
    return {card for card in built if passed.isdisjoint(_down(card, under))}


def _under(begun: Sequence[SubtaskRun], cards: set[str]) -> dict[str, str | None]:
    named = {short_id(card): card for card in cards}
    return {row.card_id: named.get(row.base_branch[-8:]) for row in begun}


def _passed_over(begun: Sequence[SubtaskRun], under: Mapping[str, str | None], in_play: set[str]) -> set[str]:
    return {
        row.card_id for row in begun
        if row.card_id not in in_play and any(
            under[other.card_id] == under[row.card_id] and (other.card_id in in_play or _built_after(other, row))
            for other in begun
        )
    }


def _built_after(other: SubtaskRun, row: SubtaskRun) -> bool:
    last, ended = _last_start(row), _last_start(other)
    return other.status == "done" and last is not None and ended is not None and ended > last


def _last_start(row: SubtaskRun) -> datetime | None:
    return max((phase.started_at for phase in row.phases if phase.started_at is not None), default=None)


def _down(card: str, under: Mapping[str, str | None]) -> list[str]:
    path: list[str] = []
    step: str | None = card
    while step in under and step not in path:
        path.append(step)
        step = under[step]
    return path
