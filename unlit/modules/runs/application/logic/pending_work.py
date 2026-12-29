from collections.abc import Collection

from unlit.modules.runs.application.logic.card_status import is_finished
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


def _finished_ids(census: Census) -> frozenset[str]:
    return frozenset(subtask.id for story in census.stories for subtask in story.subtasks if is_finished(subtask.status))
