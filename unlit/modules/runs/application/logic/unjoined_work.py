from collections.abc import Collection, Mapping

from unlit.modules.runs.application.logic.card_status import is_out_of_play
from unlit.modules.runs.application.logic.integration_order import integration_branch
from unlit.modules.runs.application.logic.left_out import finished_branches
from unlit.modules.runs.application.logic.order_siblings import order_siblings
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.published import CardNode


def unjoined_work(
    root: CardNode, unheld: Collection[str] | None, prefix: str, renamed: Mapping[str, str] | None = None,
) -> str | None:
    """Why no milestone may be built on the integrate branch of the finished milestone `root` under `prefix`, and what to
    do, worded to follow `milestone <id> is blocked by milestone <id>, `; `None` when the branch holds every finished card.

    `unheld` holds the local branches the integrate branch does not hold, or is `None` when git could not list them, which
    is a reason too. Else the first card `finished_branches` gives is told: the card, its branch and the milestone run that
    joins it. When its story ends on another card whose branch is not in `unheld`, that run would not join it, so the text
    first says to merge the one branch into the other. `renamed` maps a card whose title gives no branch any more to the
    branch it was built on: with that branch in `unheld` it is told too, after the others, the text first saying to give the
    card its earlier title. A cycle among that story's cards raises `CensusOrderError`.
    """
    branch = integration_branch(prefix)
    landed = f"or mark {root.id} merged if its work has landed"
    if unheld is None:
        return f"and git could not list the branches {branch} does not hold: run the board again once git answers, {landed}"
    found = finished_branches(root, unheld, prefix)
    earlier = [
        (story, card, name) for story in root.children for card in story.children
        if (name := (renamed or {}).get(card.id)) is not None and name in unheld
    ]
    if not found and not earlier:
        return None
    story, card, held = (*found, *earlier)[0]
    last = next(each for each in reversed(order_siblings(story.children)) if not is_out_of_play(each.status))
    tip = subtask_branch(prefix, SubtaskPlan(last.id, last.title, last.status))
    merge = "" if tip in unheld else f"merge {held} into {tip}, the tip of its story, then "
    if not found:
        merge = "give the card the title it had when that branch was built, then "
    return (
        f"whose branch {branch} does not hold the branch {held} of its finished card {card.id}: {merge}join it with"
        f" `unlit run --milestone {root.id} --branch-prefix {prefix}`, or cancel the card to leave its work out, {landed}"
    )
