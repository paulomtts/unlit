from unlit.modules.runs.application.logic.card_status import is_finished, is_out_of_play
from unlit.modules.runs.domain.published import CardNode


def misplaced_cards(story: CardNode) -> list[str]:
    """One story's problems under the depth rule, one string each.

    The story's own problem comes first: an open story with no live (not `canceled`/`archived`) child answers
    `story "<title>" (<id>) has no subtask`. Then, in tree order (depth first, a card before the cards below it, the
    `children` lists as given), every open card below a live child of the story answers
    `card "<title>" (<id>) sits under subtask "<parent title>" (<parent id>)`, naming its own parent node. A finished
    (`done`/`merged`) card below a subtask is not reported but the cards below it are; an out-of-play card hides itself
    and everything below it. Statuses are read in any case and an unknown status is open. `[]` when the story is out of
    play or has no problem. The story and the nodes under it are not changed.
    """
    if is_out_of_play(story.status):
        return []
    subtasks = [child for child in story.children if not is_out_of_play(child.status)]
    problems: list[str] = []
    if not subtasks and not is_finished(story.status):
        problems.append(f'story "{story.title}" ({story.id}) has no subtask')
    for subtask in subtasks:
        problems.extend(_cards_below(subtask))
    return problems


def _cards_below(parent: CardNode) -> list[str]:
    problems: list[str] = []
    for card in parent.children:
        if is_out_of_play(card.status):
            continue
        if not is_finished(card.status):
            problems.append(f'card "{card.title}" ({card.id}) sits under subtask "{parent.title}" ({parent.id})')
        problems.extend(_cards_below(card))
    return problems
