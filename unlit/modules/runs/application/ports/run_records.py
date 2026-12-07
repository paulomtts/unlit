from collections.abc import Sequence
from typing import Protocol

from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.models import Attempt, Run, StoryRun, SubtaskRun
from unlit.modules.runs.domain.resume import RunCheckpoint


class RunRecords(Protocol):
    """The writes `runs` makes to the records of the run it is driving, and the reads a resume makes of them."""

    def record_story(self, story: StoryRun) -> None:
        """Insert or update the row of `story` in the run."""
        ...

    def record_subtask(self, story_id: str, subtask: SubtaskRun) -> None:
        """Insert or update the row of `subtask` under the story `story_id`."""
        ...

    def record_attempt(self, story_id: str, subtask_id: str, phase_name: str, attempt: Attempt) -> None:
        """Insert or update the row of `attempt`, keyed by its `n`, under the phase `phase_name` of the subtask
        `subtask_id` of the story `story_id`."""
        ...

    def load_run(self, run_id: str) -> Run | None:
        """The run `run_id` with its stories, subtasks, phases and attempts as recorded, or `None` when the project of the
        repository these records belong to holds no such run (a run of another project is `None`). Reads only."""
        ...

    def latest_checkpoint(self, card_id: str) -> RunCheckpoint | None:
        """The highest-`seq` checkpoint of `card_id` in the run, any reason, or `None`. Reads only."""
        ...

    def latest_turn_checkpoint(self, card_id: str) -> RunCheckpoint | None:
        """The highest-`seq` `turn` checkpoint of `card_id` in the run, or `None`. Reads only."""
        ...

    def latest_open_checkpoint(self, card_id: str, workflow: str) -> RunCheckpoint | None:
        """The newest open checkpoint of `card_id` saved under `workflow`, across every run of this repository's project.

        The card's newest checkpoint in any run and any workflow decides first: when it is saved `done`, or belongs to a
        canceled run (either spelling), the card is closed and the answer is `None`. Otherwise it is the newest `turn`,
        `parked` or `escalated` checkpoint of `workflow` not belonging to a canceled run, or `None`. Reads only.
        """
        ...

    def live_claim(self, keys: Sequence[str], *, excluding: str | None) -> ClaimHolder | None:
        """The first key of `keys`, in the order given, that a live lease of another run of this repository's project
        holds, as that holder; `None` when no key is so held, and when the project has no records at all.

        A claim counts only while its run's lease still carries the claim's token and is live at the time of the read:
        a heartbeat no older than the stale limit, and another host or a live pid on this one. The rows of the run
        `excluding` are never a conflict. Reads only: never creates the project, takes no lease, claim or lock.
        """
        ...
