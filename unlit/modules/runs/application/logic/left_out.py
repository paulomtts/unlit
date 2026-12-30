from collections.abc import Collection, Mapping, Sequence

from unlit.modules.runs.application.logic.card_status import is_finished, is_out_of_play
from unlit.modules.runs.application.logic.recorded_work import has_finished
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.domain.bases import BASES_STORY_ID
from unlit.modules.runs.domain.census import SubtaskPlan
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
        reason = out_of_play(places.get(row.card_id))
        if reason is not None:
            warnings.append(f"the work of card {row.card_id} is left out: {reason}, and {branch} does not hold its branch {row.branch}")
            continue
        story, _card = places[row.card_id]
        tip = tips.get(story.id, tips.get(story_row.card_id, branch))
        missing.append(_missing(row.card_id, row.branch, tip, branch, run_id))
    return LeftOut(tuple(missing), tuple(warnings))


def finished_branches(root: CardNode, branches: Collection[str], prefix: str) -> list[tuple[CardNode, CardNode, str]]:
    """Each finished card of `root`, under a story in play, whose branch under `prefix` and its title now is in
    `branches`, with its story and that branch, in the order of `root`."""
    return [
        (story, card, name)
        for story in root.children if not is_out_of_play(story.status)
        for card in story.children if is_finished(card.status)
        if (name := subtask_branch(prefix, SubtaskPlan(card.id, card.title, card.status))) in branches
    ]


def left_out_elsewhere(
    root: CardNode, branches: Collection[str], told: Collection[str], tips: Mapping[str, str], branch: str, run: Run,
) -> LeftOut:
    """What to say of each finished card whose branch under the prefix of `run` and its title now is in `branches`, the
    ones the integration branch `branch` does not hold: a card built, or built again, outside the run.

    `root` is the milestone as the board shows it now. Only the cards of a story in play that `tips` names are judged, and
    none whose branch is in `told`. A card is one of `missing`, in the words `left_out` has for a card in play, when the
    run finished a card of its story. In a story the run finished nothing of, an old fault the run did not make, it is one
    of `warnings`: the text names the card, its branch, the tip of its story and what to do. Both follow the order of
    `root`.
    """
    worked = {story.card_id for story in run.stories if any(has_finished(row) for row in story.subtasks)}
    missing: list[str] = []
    warnings: list[str] = []
    for story, card, name in finished_branches(root, branches, run.branch_prefix):
        if story.id not in tips or name in told:
            continue
        if story.id in worked:
            missing.append(_missing(card.id, name, tips[story.id], branch, run.id))
        else:
            warnings.append(
                f"card {card.id} is finished, this run did not build it, and {branch} does not hold its branch {name}; "
                f"merge {name} into {tips[story.id]}, the tip of its story, if that work is needed"
            )
    return LeftOut(tuple(missing), tuple(warnings))


def finished_out_of_play(root: CardNode, run: Run) -> list[tuple[CardNode, str]]:
    """Each finished card of the milestone `root` that is out of play, or whose story is, with why, in the order of `root`.

    A card `run` has a row for is finished when it `has_finished`, or when the board says so; a canceled or archived one
    `run` has no row for counts as finished, because the board no longer tells."""
    rows = {row.card_id: row for story in run.stories for row in story.subtasks}
    return [
        (card, reason) for story in root.children for card in story.children
        if (reason := out_of_play((story, card))) is not None and (
            is_finished(card.status) or (has_finished(rows[card.id]) if card.id in rows else is_out_of_play(card.status))
        )
    ]


def still_joined_text(card: str, reason: str, above: str, branch: str) -> str:
    """The warning that `branch` still holds the work of `card`, out of play for `reason`, under the card `above`."""
    return (
        f"card {card} is out of the milestone ({reason}), but {branch} still holds its work, because card {above} stands on"
        " it; only a later card that reverts its commits drops that work"
    )


def _missing(card: str, held: str, tip: str, branch: str, run_id: str) -> str:
    return (
        f"card {card} is finished and {branch} does not hold its branch {held}, because {tip}, the tip of its "
        f"story, does not; merge {held} into {tip}, or cancel card {card} to leave its work out, then "
        f"`unlit resume {run_id}`"
    )


def out_of_play(place: tuple[CardNode, CardNode] | None) -> str | None:
    """Why the card of `place`, a story and one of its cards, is out of play, `None` when it is in play; `place` is `None`
    for a card the milestone does not hold."""
    if place is None:
        return "it is no longer on the milestone"
    story, card = place
    if is_out_of_play(card.status):
        return f"it is {card.status.lower()}"
    return f"its story {story.id} is {story.status.lower()}" if is_out_of_play(story.status) else None
