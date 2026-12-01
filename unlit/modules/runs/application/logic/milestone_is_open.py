from unlit.modules.runs.application.logic.card_status import is_finished, is_out_of_play
from unlit.modules.runs.domain.published import CardNode


def _has_open_descendant(node: CardNode) -> bool:
    return any(
        not is_finished(child.status) or _has_open_descendant(child)
        for child in node.children
        if not is_out_of_play(child.status)
    )


def milestone_is_open(root: CardNode) -> bool:
    """True when the milestone `root` still has work a board run would dispatch.

    A root is open when it is neither finished nor out of play and some in-play card under it, at any depth, is not
    finished. An out-of-play card and its whole subtree are skipped.
    """
    return (
        not is_finished(root.status)
        and not is_out_of_play(root.status)
        and _has_open_descendant(root)
    )
