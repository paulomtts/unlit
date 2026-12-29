from collections.abc import Collection, Mapping, Sequence

from unlit.modules.runs.application.logic.card_status import is_out_of_play
from unlit.modules.runs.application.logic.recorded_work import has_finished
from unlit.modules.runs.domain.bases import BASES_STORY_ID
from unlit.modules.runs.domain.integration import INTEGRATE_STORY_ID, LeftOut
from unlit.modules.runs.domain.models import Run, StoryRun, SubtaskRun
from unlit.modules.runs.domain.published import CardNode


def finished_rows(run: Run, branches: Collection[str]) -> list[tuple[StoryRun, SubtaskRun]]:
    """Each subtask row of `run` that `has_finished` and whose branch is in `branches`, with its story row, in the order
    of the run; the rows of the stories `integrate` and `bases` are left out."""
    return [
        (story, row) for story in run.stories if story.card_id not in (INTEGRATE_STORY_ID, BASES_STORY_ID)
        for row in story.subtasks if has_finished(row) and row.branch in branches
    ]


def left_out(
    rows: Sequence[tuple[StoryRun, SubtaskRun]], root: CardNode, tips: Mapping[str, str], branch: str, run_id: str,
) -> LeftOut:
    """What to say of `rows`, the finished work of the run `run_id` that the integration branch `branch` does not hold.

    `root` is the milestone as the board shows it now and `tips` maps each integrated story to the tip merged for it. A
    card in play, under a story in play, is one of `missing`: its text names the card, its branch, the tip it is to be
    merged into and the way to leave it out instead. A card that is canceled or archived, whose story is, or that `root`
    does not hold is one of `warnings`: its text names the card, why, and its branch. Both follow the order of `rows`.
    """
    places = {card.id: (story, card) for story in root.children for card in story.children}
    missing: list[str] = []
    warnings: list[str] = []
    for story_row, row in rows:
        reason = _out_of_play(places.get(row.card_id))
        if reason is not None:
            warnings.append(f"the work of card {row.card_id} is left out: {reason}, and {branch} does not hold its branch {row.branch}")
            continue
        story, _card = places[row.card_id]
        tip = tips.get(story.id, tips.get(story_row.card_id, branch))
        missing.append(
            f"card {row.card_id} is finished and {branch} does not hold its branch {row.branch}, because {tip}, the tip of its "
            f"story, does not; merge {row.branch} into {tip}, or cancel card {row.card_id} to leave its work out, then "
            f"`unlit resume {run_id}`"
        )
    return LeftOut(tuple(missing), tuple(warnings))


def _out_of_play(place: tuple[CardNode, CardNode] | None) -> str | None:
    if place is None:
        return "it is no longer on the milestone"
    story, card = place
    if is_out_of_play(card.status):
        return f"it is {card.status.lower()}"
    return f"its story {story.id} is {story.status.lower()}" if is_out_of_play(story.status) else None
