from collections.abc import Collection

from unlit.modules.runs.application.logic.milestone_is_open import milestone_is_open
from unlit.modules.runs.domain.errors import DependencyCycleError
from unlit.modules.runs.domain.published import CardNode


def board_levels(roots: list[CardNode], *, also_open: Collection[str] = ()) -> list[list[CardNode]]:
    """Open milestone roots grouped into dependency levels, each in input order.

    A root `milestone_is_open(root, also_open)` refuses is dropped first, so its id sits outside the set and a root it blocked is not
    held back by it. A kept root is ready once every blocker is either outside the kept set (ignored) or already
    placed. The same `CardNode` objects come back; the input list is not touched. A cycle raises
    `DependencyCycleError` naming every unplaced root in input order.
    """
    pending = [root for root in roots if milestone_is_open(root, also_open)]
    ids = {root.id for root in pending}
    placed: set[str] = set()
    levels: list[list[CardNode]] = []
    rest = list(pending)
    while rest:
        ready = [
            root
            for root in rest
            if all(dep not in ids or dep in placed for dep in root.blocked_by or [])
        ]
        if not ready:
            listed = ", ".join(f"#{root.id}" for root in rest)
            raise DependencyCycleError(f"dag: dependency cycle among milestones {listed}")
        levels.append(ready)
        placed.update(root.id for root in ready)
        rest = [root for root in rest if root.id not in placed]
    return levels
