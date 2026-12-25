from pathlib import Path
from typing import Protocol


class MilestoneStatuses(Protocol):
    """Where a board run re-reads a milestone's real status, which another process may have changed: its card on the
    board and its newest run in the records. Each call reads afresh and caches nothing; a failure raises whatever the
    reader raises."""

    def card_status(self, milestone_id: str, root: Path) -> str:
        """The status of the card `milestone_id` on the board of the repository at `root`, as the board stores it; an
        unknown id raises."""
        ...

    def latest_run_status(self, milestone_id: str, root: Path) -> str | None:
        """The status of the newest run of the milestone `milestone_id` itself (not a story's run inside it, not a
        card's) in the records of the repository at `root`, or `None` when it has none."""
        ...

    def run_is_live(self, milestone_id: str, root: Path) -> bool:
        """Whether the newest run of the milestone `milestone_id` itself, as `latest_run_status` picks it, holds a lease
        that is live at the time of the read in the records of the repository at `root`; `False` when it has no run or
        its run has no lease."""
        ...
