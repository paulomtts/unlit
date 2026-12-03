from collections.abc import Iterable, Mapping, Sequence

from unlit.modules.runs.domain.models import Attempt, Run, StoryRun, SubtaskRun
from unlit.modules.runs.domain.resume import RunCheckpoint


class FakeRunRecords:
    """`RunRecords` in memory: each write appends `("record_story", story)` or `("record_subtask", story_id, subtask)` to
    `journal`, the list given, kept as that very object, else a new list.

    `record_attempt` appends `("record_attempt", story_id, subtask_id, phase_name, attempt)`. Reads append nothing:
    `load_run` answers from `runs`, keyed by run id, `None` for any other id; `latest_checkpoint` answers the
    highest-`seq` checkpoint of the card among `checkpoints`, `latest_turn_checkpoint` the highest-`seq` one whose
    `reason` is `turn`, each `None` when there is none.
    """

    def __init__(
        self,
        journal: list[tuple] | None = None,
        *,
        runs: Mapping[str, Run] | None = None,
        checkpoints: Sequence[RunCheckpoint] = (),
    ) -> None:
        self.journal: list[tuple] = journal if journal is not None else []
        self.runs: dict[str, Run] = dict(runs or {})
        self.checkpoints: tuple[RunCheckpoint, ...] = tuple(checkpoints)

    def record_story(self, story: StoryRun) -> None:
        self.journal.append(("record_story", story))

    def record_subtask(self, story_id: str, subtask: SubtaskRun) -> None:
        self.journal.append(("record_subtask", story_id, subtask))

    def record_attempt(self, story_id: str, subtask_id: str, phase_name: str, attempt: Attempt) -> None:
        self.journal.append(("record_attempt", story_id, subtask_id, phase_name, attempt))

    def load_run(self, run_id: str) -> Run | None:
        return self.runs.get(run_id)

    def latest_checkpoint(self, card_id: str) -> RunCheckpoint | None:
        return highest(each for each in self.checkpoints if each.card_id == card_id)

    def latest_turn_checkpoint(self, card_id: str) -> RunCheckpoint | None:
        return highest(each for each in self.checkpoints if each.card_id == card_id and each.reason == "turn")


def highest(found: Iterable[RunCheckpoint]) -> RunCheckpoint | None:
    return max(found, key=lambda checkpoint: checkpoint.seq, default=None)
