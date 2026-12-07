from collections.abc import Callable

from unlit.kernel.logic.task_stem import task_stem
from unlit.modules.runs.domain.published import CardNode


def board_prefix_of(branch_prefix: str | None) -> Callable[[CardNode], str]:
    """How a board run derives one milestone's branch prefix.

    The answer maps a milestone card to `task_stem(card)` when `branch_prefix` is `None`, else to
    `f"{branch_prefix}-{task_stem(card)}"`, never `branch_prefix` alone. It reads only the card's `title` and `id`,
    never its `status`; an id `task_stem` cannot read raises `task_stem`'s `ValueError`. Checking the prefix (blank,
    shared) is `board_prefixes`'s.
    """

    def prefix_of(card: CardNode) -> str:
        stem = task_stem(card)
        return stem if branch_prefix is None else f"{branch_prefix}-{stem}"

    return prefix_of
