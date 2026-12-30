from datetime import datetime
from pathlib import Path
from typing import Protocol

from unlit.modules.runs.domain.own_runs import OwnRuns


class MilestoneStatuses(Protocol):
    """Where a board run re-reads a milestone's real status, which another process may have changed: its card on the
    board, its newest run in the records, the milestones' own runs, and a given run by its id, whether live,
    its status or whose run it is. Each call reads afresh and caches nothing; a failure raises whatever the reader
    raises."""

    def card_status(self, milestone_id: str, root: Path) -> str:
        """The status of the card `milestone_id` on the board of the repository at `root`, as the board stores it; an
        unknown id raises."""
        ...

    def latest_run_status(self, milestone_id: str, root: Path) -> str | None:
        """The status of the newest run of the milestone `milestone_id` itself (not a story's run inside it, not a
        card's) in the records of the repository at `root`, or `None` when it has none."""
        ...

    def run_is_live(self, run_id: str, root: Path) -> bool:
        """Whether the run `run_id` holds a lease that is live at the time of the read in the records of the repository
        at `root`; `False` when the records hold no such run or the run has no lease."""
        ...

    def run_status(self, run_id: str, root: Path) -> str | None:
        """The status of the run `run_id` in the records of the repository at `root`, or `None` when they hold no such
        run."""
        ...

    def runs_milestone(self, run_id: str, milestone_id: str, root: Path) -> bool:
        """Whether the records of the repository at `root` hold the run `run_id` and it is a run of the milestone
        `milestone_id` itself: its milestone is that id and it has no story. `False` when they hold no such run."""
        ...

    def run_ended_at(self, run_id: str) -> datetime | None:
        """When the last thing the run `run_id` recorded was written, or `None` when no records hold it."""
        ...

    def live_milestone_runs(self, root: Path) -> dict[str, str]:
        """Each milestone with a run of its own (its milestone is that id and it has no story) whose lease is live at
        the time of the read in the records of the repository at `root`, mapped to the id of the newest such run; empty
        when there is none."""
        ...

    def own_milestone_runs(self, root: Path) -> OwnRuns:
        """Every run of a milestone itself (it has a milestone and no story) in the records of the repository at `root`,
        newest first, each lease judged live at the time of the one read."""
        ...
