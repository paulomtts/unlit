from collections.abc import Mapping
from dataclasses import dataclass

UNENDED_STATUSES = frozenset({"pending", "started"})
"""The statuses of a run that recorded no end."""


@dataclass(frozen=True)
class OwnRun:
    """One run of the milestone `milestone_id` itself, not of a story or a card in it, as the records list it: its id,
    the branch prefix it recorded, its status, whether it has a live lease, and the base branch it recorded. Equal by value."""

    id: str
    milestone_id: str
    branch_prefix: str
    status: str
    live: bool
    base_branch: str = ""

    @property
    def failed(self) -> bool:
        """Whether the run is not live and recorded an end other than `done`."""
        return not self.live and self.status != "done" and self.status not in UNENDED_STATUSES

    @property
    def abandoned(self) -> bool:
        """Whether the run recorded no end and has no live lease."""
        return not self.live and self.status in UNENDED_STATUSES


@dataclass(frozen=True)
class OwnRuns:
    """The own runs of a repository's milestones, `runs` newest first. Equal by value."""

    runs: tuple[OwnRun, ...] = ()

    def newest(self, milestone_id: str) -> OwnRun | None:
        """The newest own run of the milestone, or `None` when it has none."""
        return next((run for run in self.runs if run.milestone_id == milestone_id), None)

    def live(self) -> dict[str, str]:
        """Each milestone with a live own run, mapped to the id of the newest live one."""
        live: dict[str, str] = {}
        for run in self.runs:
            if run.live:
                live.setdefault(run.milestone_id, run.id)
        return live

    def ran_under(self, milestone_id: str, branch_prefix: str) -> bool:
        """Whether any own run of the milestone recorded `branch_prefix`."""
        return any(run.milestone_id == milestone_id and run.branch_prefix == branch_prefix for run in self.runs)

    def built(self, waited: Mapping[str, str]) -> set[str]:
        """The milestones whose newest own run did not fail, so their integrate branch must exist while they are not
        landed; one whose newest own run is the run `waited` maps it to is left out."""
        newest = {run.milestone_id: run for run in reversed(self.runs)}
        return {card_id for card_id, run in newest.items() if not run.failed and waited.get(card_id) != run.id}
