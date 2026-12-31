from collections.abc import Collection

from unlit.modules.runs.application.logic.card_status import is_finished, is_out_of_play
from unlit.modules.runs.application.logic.recorded_work import has_begun, has_completed
from unlit.modules.runs.application.logic.stack_geometry import stack_bases, story_root, story_tip, subtask_branch
from unlit.modules.runs.domain.bases import BASES_STORY_ID
from unlit.modules.runs.domain.census import Census, ForeignCut, SubtaskPlan
from unlit.modules.runs.domain.integration import INTEGRATE_STORY_ID
from unlit.modules.runs.domain.models import Run, SubtaskRun


def foreign_cuts(census: Census, run: Run, elsewhere: Collection[str]) -> list[ForeignCut]:
    """One `ForeignCut` per card the plan `census` would build again on a base that does not hold the one its branch was
    cut from, in the order of `run.stories` and of their subtask rows; `[]` when there is none.

    A card is judged when it is a subtask of a story of `census`, neither finished nor out of play, not in `elsewhere`,
    and its row stands under a story row other than `integrate` and is `done`, or `pending` when it `has_completed`: a card
    the run only started goes on from where it stopped. Its recorded base is its row's `base_branch`, its plan's base the
    base `stack_bases` gives it. Two branches are the same when
    their last 8 characters are equal. The plan's base holds the recorded one when that is the same as `run.base_branch`,
    as the plan's base, or as a branch the plan's base stands on, read downwards: a branch the same as the branch of a
    begun row under a story row other than `integrate` and `bases` stands on that row's `base_branch`; else one the same
    as the branch of a card of `census` with no such row on the base `stack_bases` gives that card; else one the same as
    the merged base of a story of `census` on `run.base_branch` and the `story_tip` of each of that story's blockers;
    else on nothing. A branch already read is not read again. No argument is changed and nothing else is read.
    """
    cards, bases, under = _places(census, run)
    cuts: list[ForeignCut] = []
    for story_row in run.stories:
        for row in story_row.subtasks if story_row.card_id != INTEGRATE_STORY_ID else ():
            card = cards.get(row.card_id)
            if card is not None and _judged(row, card, elsewhere) and not _holds(bases[card.id], row.base_branch, run.base_branch, under):
                cuts.append(ForeignCut(card.id, row.branch, row.base_branch, bases[card.id]))
    return cuts


def foreign_cut_text(cut: ForeignCut) -> str:
    """The text that names `cut`, its ids and branches in full, and the two ways out."""
    return (
        f"card {cut.card_id}, which this run already built on branch {cut.branch}, is open again; its branch was cut from "
        f"{cut.recorded} and the board now puts it on {cut.planned}, which does not hold {cut.recorded}; set it done again "
        "to keep its work and add a new card after it for the change, or put the cards and blockers before it back as they "
        "were"
    )


def _judged(row: SubtaskRun, card: SubtaskPlan, elsewhere: Collection[str]) -> bool:
    is_open = not is_finished(card.status) and not is_out_of_play(card.status)
    return is_open and card.id not in elsewhere and (row.status == "done" or (row.status == "pending" and has_completed(row)))


def _places(census: Census, run: Run) -> tuple[dict[str, SubtaskPlan], dict[str, str], dict[str, tuple[str, ...]]]:
    prefix, base = run.branch_prefix, run.base_branch
    by_id = {story.id: story for story in census.stories}
    begun = [
        row for story in run.stories if story.card_id not in (INTEGRATE_STORY_ID, BASES_STORY_ID)
        for row in story.subtasks if has_begun(row)
    ]
    rowed = {row.card_id for row in begun}
    under = {row.branch[-8:]: (row.base_branch,) for row in begun}
    cards = {subtask.id: subtask for story in census.stories for subtask in story.subtasks}
    bases = {card: branch for story in census.stories for card, branch in stack_bases(story, by_id, prefix, base).items()}
    for card in cards.values():
        if card.id not in rowed:
            under.setdefault(subtask_branch(prefix, card)[-8:], (bases[card.id],))
    for story in census.stories:
        root = story_root(story, by_id, prefix, base)
        if root.kind == "merged":
            under.setdefault(root.branch[-8:], (base, *(story_tip(by_id[each], by_id, prefix, base) for each in root.blockers)))
    return cards, bases, under


def _holds(planned: str, recorded: str, base: str, under: dict[str, tuple[str, ...]]) -> bool:
    target, seen, todo = recorded[-8:], set[str](), [planned]
    if target == base[-8:]:
        return True
    while todo:
        key = todo.pop()[-8:]
        if key == target:
            return True
        if key not in seen:
            seen.add(key)
            todo.extend(under.get(key, ()))
    return False
