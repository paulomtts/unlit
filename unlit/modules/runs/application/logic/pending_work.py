from collections.abc import Collection

from unlit.modules.runs.application.logic.card_status import is_finished, is_out_of_play
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.domain.census import Census
from unlit.modules.runs.domain.published import CardNode

type PendingWork = tuple[tuple[str, tuple[str, ...], tuple[tuple[str, bool], ...]], ...]
"""Per story, in order: its id, its `blocked_by` ids, and its unsettled subtasks as `(id, finished)` pairs."""


def pending_work(census: Census, settled: Collection[str]) -> PendingWork:
    """The work still to do on `census`: one entry per story of `census.stories`, in that order.

    Each entry holds the story's id, its `blocked_by` ids in the census's order, and, in the census's order, every
    subtask whose id is not in `settled` as `(id, is_finished(status))`. A story with no such subtask is still listed,
    with `()`. Titles, branches and story statuses are never read. Ids in `settled` not on the board are ignored.
    Neither argument is changed; the result is an immutable tuple comparable with `==`.
    """
    left_out = frozenset(settled)
    return tuple(
        (
            story.id,
            tuple(story.blocked_by),
            tuple((subtask.id, is_finished(subtask.status)) for subtask in story.subtasks if subtask.id not in left_out),
        )
        for story in census.stories
    )


def drifted(before: Census, after: Census, settled: Collection[str]) -> bool:
    """True when the pending work of `before` and of `after` differ.

    Both are read with `settled` widened by every subtask id finished in `before` and in `after` alike, matched by id
    across the whole census. A subtask finished in only one of the two is kept. Symmetric in `before` and `after`;
    no argument is changed; any two censuses give a bool.
    """
    left_out = frozenset(settled) | (_finished_ids(before) & _finished_ids(after))
    return pending_work(before, left_out) != pending_work(after, left_out)


def plan_changes(before: Census, after: Census, taken: Collection[str]) -> dict[str, list[str]]:
    """The cards a move from the plan of `before` to the plan of `after` adds and drops, matched by subtask id.

    `added` holds the ids of the remaining subtasks of `after` (`remaining_subtasks`) that `before` does not hold in any
    status or story. `removed` holds the ids of the remaining subtasks of `before` that are not in `taken` and are not
    remaining in `after`. The result is a new dict with exactly the keys `added` then `removed`, each a new list of ids
    sorted ascending without duplicates. `taken` narrows only `removed`; ids in it on neither census are ignored. Titles,
    branches, `blocked_by` and order are never read; no argument is changed; any two censuses give a result.
    """
    held_before = frozenset(subtask.id for story in before.stories for subtask in story.subtasks)
    remaining_before = _remaining_ids(before)
    remaining_after = _remaining_ids(after)
    return {
        "added": sorted(remaining_after - held_before),
        "removed": sorted(remaining_before - frozenset(taken) - remaining_after),
    }


def misplaced(root: CardNode) -> tuple[str, ...]:
    """The ids of the open cards at the wrong depth under the milestone node `root`.

    A story (a child of `root`) or a subtask (a child of a story) is live when it is not out of play (`canceled`,
    `archived`, any case); a finished one is still live. The result holds, in tree order (depth first, a card before
    the cards below it, `children` lists as given), the id of every card below a live subtask of a live story that is
    not finished (`done`, `merged`, any case); an unknown status is open. A finished card is not named but the open
    cards below it are; an out-of-play card hides itself and every card below it, whatever their status. Titles,
    descriptions and `blocked_by` are never read. `root` is not changed; the result is a new tuple, `()` when there is
    no such card.
    """
    return tuple(
        card_id
        for story in _live(root.children)
        for subtask in _live(story.children)
        for card_id in _open_below(subtask)
    )


def vanished(before: CardNode, after: CardNode, settled: Collection[str]) -> tuple[str, ...]:
    """The ids of `settled` that are cards of the tree `before` and of the tree `after` no more, sorted ascending.

    A card counts wherever it is in a tree, at any depth and in any status, so one that is canceled, archived or moved
    inside the tree has not vanished; a deleted card and one moved out of the tree have. Ids of `settled` on neither tree
    are ignored. No argument is changed.
    """
    return tuple(sorted((_ids(before) - _ids(after)) & frozenset(settled)))


def _ids(node: CardNode) -> frozenset[str]:
    return frozenset({node.id}).union(*(_ids(child) for child in node.children))


def _finished_ids(census: Census) -> frozenset[str]:
    return frozenset(subtask.id for story in census.stories for subtask in story.subtasks if is_finished(subtask.status))


def _remaining_ids(census: Census) -> frozenset[str]:
    return frozenset(subtask.id for story in census.stories for subtask in remaining_subtasks(story))


def _live(cards: list[CardNode]) -> list[CardNode]:
    return [card for card in cards if not is_out_of_play(card.status)]


def _open_below(parent: CardNode) -> list[str]:
    found: list[str] = []
    for card in _live(parent.children):
        if not is_finished(card.status):
            found.append(card.id)
        found.extend(_open_below(card))
    return found
