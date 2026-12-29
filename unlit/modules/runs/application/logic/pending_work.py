from collections.abc import Collection

from unlit.modules.runs.application.logic.card_status import is_finished
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.domain.census import Census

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


def _finished_ids(census: Census) -> frozenset[str]:
    return frozenset(subtask.id for story in census.stories for subtask in story.subtasks if is_finished(subtask.status))


def _remaining_ids(census: Census) -> frozenset[str]:
    return frozenset(subtask.id for story in census.stories for subtask in remaining_subtasks(story))
