from collections.abc import Collection

from unlit.modules.runs.application.logic.card_status import is_finished, is_landed, is_out_of_play
from unlit.modules.runs.domain.published import CardNode


def open_card_ids(node: CardNode) -> list[str]:
    """The ids of the cards under `node`, at any depth, that are in play and not finished, a card before the ones under
    it. An out-of-play card and its whole subtree are skipped."""
    ids: list[str] = []
    for child in node.children:
        if not is_out_of_play(child.status):
            ids.extend([child.id] if not is_finished(child.status) else [])
            ids.extend(open_card_ids(child))
    return ids


def milestone_is_open(root: CardNode, also_open: Collection[str] = ()) -> bool:
    """True when the milestone `root` still has work a board run would dispatch or wait for.

    A root is open when it is neither finished nor out of play and some in-play card under it, at any depth, is not
    finished. An out-of-play card and its whole subtree are skipped. A root whose id is in `also_open` (the board's
    milestones with a live run of their own, or that it runs
    again) is open as well unless it is landed (`merged`, `canceled` or `archived`,
    in any case), whatever its own status (`done` included) and its cards'.
    """
    if root.id in also_open and not is_landed(root.status):
        return True
    return (
        not is_finished(root.status)
        and not is_out_of_play(root.status)
        and bool(open_card_ids(root))
    )


def is_closed_unlanded(root: CardNode) -> bool:
    """True when the milestone `root` is neither landed (`merged`, `canceled` or `archived`) nor open by its cards, and
    either its own card is finished or a card in play stands under it: work that is finished but not landed."""
    if is_landed(root.status) or milestone_is_open(root):
        return False
    return is_finished(root.status) or any(not is_out_of_play(child.status) for child in root.children)
