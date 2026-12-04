from collections.abc import Callable, Mapping
from pathlib import Path

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.domain.models import SubtaskRun
from unlit.modules.runs.domain.published import Card
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.steps import SubtaskDrive

ScriptedDrive = SubtaskDrive | BaseException | Callable[[StopSignal], SubtaskDrive]


class FakeSubtaskDriver:
    """`SubtaskDriver` answering each drive from `drives`, keyed by the subtask's card id.

    Each drive first appends `("drive", card.id, parent.id, subtask, repo_dir, commands, allow_no_verification, stop,
    resume_from)` to `journal` (the list given, kept as that very object, else a new list); then, when `card.id` is in
    `triggers`, triggers `stop` for the story `triggers[card.id]`, as another lane's escalation landing during the
    drive; then answers `drives[card.id]`: raising it when it is a `BaseException`, calling it with `stop` when it is
    callable (on the drive's own thread; its answer is the drive's and what it raises propagates), and
    `SubtaskDrive("done")` when the card has no entry.
    """

    def __init__(
        self,
        drives: Mapping[str, ScriptedDrive] | None = None,
        journal: list[tuple] | None = None,
        triggers: Mapping[str, str] | None = None,
    ) -> None:
        self.drives: dict[str, ScriptedDrive] = dict(drives or {})
        self.journal: list[tuple] = journal if journal is not None else []
        self.triggers: dict[str, str] = dict(triggers or {})

    def drive(
        self,
        *,
        card: Card,
        parent: Card,
        subtask: SubtaskRun,
        repo_dir: Path,
        commands: tuple[str, ...],
        allow_no_verification: bool,
        stop: StopSignal,
        resume_from: RunCheckpoint | None,
    ) -> SubtaskDrive:
        self.journal.append(("drive", card.id, parent.id, subtask, repo_dir, commands, allow_no_verification, stop, resume_from))
        if card.id in self.triggers:
            stop.trigger(self.triggers[card.id])
        answer = self.drives.get(card.id, SubtaskDrive("done"))
        if isinstance(answer, BaseException):
            raise answer
        if callable(answer):
            return answer(stop)
        return answer
