from unlit.modules.runs.application.logic.title_match import title_match
from unlit.modules.runs.domain.errors import MilestoneNotFoundError
from unlit.modules.runs.domain.published import CardNode


def find_milestone(roots: list[CardNode] | None, needle: str | int) -> CardNode:
    """The one root card `needle` names: exact id, exact title, or one substring.

    `needle` is read as `str(needle).strip()`, and `None` roots as none. Order matters. An exact id wins. Then an exact
    case-insensitive title wins outright, the first of duplicates, even when it is also a substring of another root's
    title. Only then is a substring tried (`title_match`), and it must match exactly one root. Raises
    `MilestoneNotFoundError` naming every root title when none matches, or the matching titles when two or more do.
    """
    wanted = str(needle).strip()
    pool = list(roots or [])

    for root in pool:
        if root.id == wanted:
            return root

    lowered = wanted.lower()
    for root in pool:
        if root.title.lower() == lowered:
            return root

    matches = [root for root in pool if title_match(root.title, wanted)]
    if len(matches) == 1:
        return matches[0]
    if not matches:
        listed = ", ".join(root.title for root in pool) or "(none)"
        raise MilestoneNotFoundError(f'no milestone card matching "{wanted}" — root cards are: {listed}')
    listed = ", ".join(match.title for match in matches)
    raise MilestoneNotFoundError(f'ambiguous milestone "{wanted}" — matches: {listed}')
