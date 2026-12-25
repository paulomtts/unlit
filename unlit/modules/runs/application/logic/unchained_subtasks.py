from unlit.modules.runs.application.logic.card_status import is_finished, is_out_of_play
from unlit.modules.runs.application.logic.order_siblings import order_siblings
from unlit.modules.runs.domain.published import CardNode


def unchained_subtasks(story: CardNode) -> list[str]:
    """The story's problems under the chain rule, one line each, in chain order; `[]` when there is none.

    A subtask is live when its status is not out of play (`canceled`/`archived`, any case). The story is judged only
    when it is neither out of play nor finished (`done`/`merged`, any case) and at least one live subtask is open;
    otherwise the answer is `[]`, decided before any ordering, however the subtasks are linked, a cycle included.

    A judged story's live subtasks, finished ones included, are put in `order_siblings` order. Each subtask after the
    first whose `blocked_by` does not hold the id of the subtask just before it is one problem, written exactly as
    `subtasks "<title before>" (<id before>) and "<title>" (<id>) of story "<story title>" (<story id>) can run at the
    same time; block one of them by the other so the story is one chain`, on one line with no trailing punctuation.
    That is the true cause of every such problem: the order is topological, so a path of `blocked_by` edges between
    the two through other live subtasks would put those subtasks between them. Only a live sibling is a link: a
    blocker outside the story or an out-of-play sibling counts for nothing. Grandchildren are not looked at.

    The story and its children are not changed. The only error raised is `order_siblings`' `CensusOrderError`, when
    the live subtasks of a judged story form a cycle.
    """
    if is_out_of_play(story.status) or is_finished(story.status):
        return []
    live = [child for child in story.children if not is_out_of_play(child.status)]
    if all(is_finished(child.status) for child in live):
        return []
    chain = order_siblings(live)
    return [
        f'subtasks "{before.title}" ({before.id}) and "{card.title}" ({card.id}) of story "{story.title}" ({story.id}) '
        "can run at the same time; block one of them by the other so the story is one chain"
        for before, card in zip(chain, chain[1:])
        if before.id not in card.blocked_by
    ]
