from collections.abc import Sequence

from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.application.logic.build_history import is_card_branch
from unlit.modules.runs.application.logic.card_status import is_finished, is_out_of_play
from unlit.modules.runs.domain.published import CardNode


def lost_branch_text(root: CardNode, branch: str, run_id: str, others: Sequence[str] = ()) -> str | None:
    """What to do about `branch`, a card's that does not exist, so that the run `run_id` can go on; `None` when no subtask
    of the milestone `root`, finished, out of play or open under a finished story, has a short id that ends it. The run
    goes on without a canceled
    card no card in play is blocked by. When one of `others`, the branches that exist, newest first, is the card's under
    another title, the text names the first such one and says to give the title back."""
    prefix = branch.rpartition("/task-")[0]
    for story in root.children:
        for card in story.children:
            named = branch.endswith(f"-{short_id(card.id)}")
            if named and is_finished(story.status) and not is_finished(card.status) and not is_out_of_play(card.status):
                return (
                    f"card {card.id} is open and was never built, because its story {story.id} is done: set the story to `todo`,"
                    f" then `unlit resume {run_id}`"
                )
            if named and (is_finished(card.status) or is_out_of_play(card.status)):
                renamed = next((name for name in others if is_card_branch(name, prefix) and name.endswith(short_id(card.id))), None)
                if renamed is not None:
                    return (
                        f"card {card.id} was renamed after it was built, and its work is on branch {renamed}: give the card the"
                        " title it had then, or set it to `todo` to build it again under its new title, then"
                        f" `unlit resume {run_id}`"
                    )
                followed = any(card.id in each.blocked_by and not is_out_of_play(each.status) for each in story.children)
                steps = [] if is_out_of_play(card.status) else ["cancel it"]
                steps += ["block the next card by the one before it instead"] if followed else []
                if not steps:
                    steps = ["when `origin` does not hold it either, leave it canceled"]
                leave = f", or {' and '.join(steps)} to go on without it"
                return (
                    f"branch {branch} of card {card.id} is gone: bring it back, or set the card to `todo` to build it again"
                    f"{leave}, then `unlit resume {run_id}`"
                )
    return None
