from typing import Any

from unlit.modules.runs.domain.integration import IntegrateSuccess


def integrated_payload(outcome: IntegrateSuccess) -> dict[str, Any]:
    """The `integrated` value of a clean milestone run's report, plain JSON; a new dict.

    Keys in order: `branch`, `worktree` (the path as a `str`), `merged` and `resolved`, each a new list in the order
    `outcome` holds them.
    """
    return {
        "branch": outcome.branch,
        "worktree": str(outcome.worktree),
        "merged": list(outcome.merged),
        "resolved": list(outcome.resolved),
    }
