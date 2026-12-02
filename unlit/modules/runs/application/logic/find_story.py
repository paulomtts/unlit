from unlit.modules.runs.application.logic.title_match import title_match
from unlit.modules.runs.domain.census import StoryMatch
from unlit.modules.runs.domain.errors import StoryNotFoundError
from unlit.modules.runs.domain.published import CardNode


def find_story(roots: list[CardNode] | None, needle: str | int) -> StoryMatch:
    """The one story `needle` names, with its root: exact id, exact title, or one substring.

    A story is a child of a root card; candidates are every story in board order, whatever its status. `needle` is
    read as `str(needle).strip()`, and `None` roots as none. An exact story id wins. The exact id of a root card or of a
    card below a story is refused as not a story. Then exactly one case-insensitive exact title wins, even when it is
    also a substring of another story's title; two or more are ambiguous. Only then is a substring tried
    (`title_match`), and it must match exactly one story. Root and subtask titles never match. Raises
    `StoryNotFoundError` naming the candidates.
    """
    wanted = str(needle).strip()
    pool = list(roots or [])
    stories = [StoryMatch(root, story) for root in pool for story in root.children]
    listed = ", ".join(match.story.title for match in stories) or "(none)"

    for match in stories:
        if match.story.id == wanted:
            return match

    if any(root.id == wanted for root in pool):
        raise StoryNotFoundError(f'card "{wanted}" is a milestone, not a story — stories are: {listed}')
    if any(_has_id(match.story.children, wanted) for match in stories):
        raise StoryNotFoundError(f'card "{wanted}" is a subtask, not a story — stories are: {listed}')

    lowered = wanted.lower()
    matches = [match for match in stories if match.story.title.lower() == lowered]
    if not matches:
        matches = [match for match in stories if title_match(match.story.title, wanted)]
        if not matches:
            raise StoryNotFoundError(f'no story card matching "{wanted}" — stories are: {listed}')
    if len(matches) == 1:
        return matches[0]
    titles = ", ".join(match.story.title for match in matches)
    raise StoryNotFoundError(f'ambiguous story "{wanted}" — matches: {titles}')


def _has_id(cards: list[CardNode], card_id: str) -> bool:
    return any(card.id == card_id or _has_id(card.children, card_id) for card in cards)
