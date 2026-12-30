from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.application.logic.card_status import is_finished, is_out_of_play
from unlit.modules.runs.domain.published import CardNode


def lost_branch_text(root: CardNode, branch: str, run_id: str) -> str | None:
    """What to do about `branch`, a card's that does not exist, so that the run `run_id` can go on; `None` when no subtask
    of the milestone `root`, finished or out of play, has a short id that ends it. The run goes on without a canceled
    card no card in play is blocked by."""
    for story in root.children:
        for card in story.children:
            if branch.endswith(f"-{short_id(card.id)}") and (is_finished(card.status) or is_out_of_play(card.status)):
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
