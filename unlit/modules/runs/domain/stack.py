from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class RootPlan:
    """Where a story's stack starts, and why.

    `kind` is `"base"` when the story has no in-milestone blocker (`branch` is the milestone's base branch), `"tip"`
    when it has exactly one (`branch` is that blocker's tip), and `"merged"` when it has two or more (`branch` is the
    story's own `base_branch_name`, which a later card builds by merging the blockers' tips). `blockers` are the
    in-milestone blockers, de-duplicated, in the order the story's `blocked_by` lists them.
    """

    kind: Literal["base", "tip", "merged"]
    branch: str
    blockers: tuple[str, ...]
