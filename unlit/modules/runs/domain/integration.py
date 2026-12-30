from dataclasses import dataclass
from pathlib import Path
from typing import Literal

INTEGRATE_STORY_ID = "integrate"
"""The story every integrate resolver's subtask hangs from."""

INTEGRATE_STORY_TITLE = "Integrate"
"""The title of the `integrate` story."""

CHECK_CARD_ID = "check"
"""The card of the subtask, under the `integrate` story, that walks the `repair` workflow over the check of the
integrated branch."""

INTEGRATE_PHASE = "integrate"
"""The `phase` every integrate escalation names."""


@dataclass(frozen=True)
class IntegrateSuccess:
    """Every story tip is in `branch`, checked out at `worktree`, and its final verification passed or was opted out.

    `merged` lists the story ids whose tip is in `branch`, in merge order, already-merged ones included; `resolved` lists
    the story ids whose conflict a resolver merged, each in `merged` too.
    """

    branch: str
    worktree: Path
    merged: tuple[str, ...]
    resolved: tuple[str, ...]


@dataclass(frozen=True)
class IntegrateEscalation:
    """Integration stopped; a person reads `detail`, and the worktree is left as it is.

    `story` is the story whose tip was involved, `None` for the final verification; `files` the unmerged files of a
    conflict the resolver did not finish, in git's order, empty otherwise.
    """

    story: str | None
    files: tuple[str, ...]
    detail: str
    phase: str = INTEGRATE_PHASE


@dataclass(frozen=True)
class LeftOut:
    """The finished work an integration branch does not hold, one text a card: `missing` for a card still in play, which
    keeps the run from ending `done`, `warnings` for one a person took out of play."""

    missing: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True)
class JoinedBuild:
    """A build of a card that an integration branch holds: the `name` of the card's branch, the commit `sha`, and what tells
    of it: the card's `branch`, a `stale` ref, or a `merge` commit."""

    name: str
    sha: str
    source: Literal["branch", "stale", "merge"]
