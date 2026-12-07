from collections.abc import Sequence

from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.domain.errors import NotResumableError
from unlit.modules.runs.domain.models import Run
from unlit.modules.runs.domain.published import CardNode


def find_run_milestone(roots: Sequence[CardNode] | None, run: Run) -> CardNode:
    """The root card, the very object, that the resumed milestone `run` drives; `None` roots read as none.

    A recorded `run.milestone_id` is authoritative: the root with exactly that id, else `NotResumableError`; the short
    id is then never tried. With no recorded id, the one root whose `short_id` equals the part of `run.id` after its
    last `-`; none or several raise `NotResumableError` naming how many roots matched.
    """
    pool = list(roots or [])
    if run.milestone_id is not None:
        for node in pool:
            if node.id == run.milestone_id:
                return node
        raise NotResumableError(
            f"run {run.id!r} belongs to milestone {run.milestone_id}, and no root card on the board has that id"
        )
    short = run.id.rsplit("-", 1)[-1]
    matches = [node for node in pool if short_id(node.id) == short]
    if len(matches) != 1:
        raise NotResumableError(
            f"run {run.id!r} belongs to milestone {short}, and {len(matches)} root cards on the board have that short id"
        )
    return matches[0]
