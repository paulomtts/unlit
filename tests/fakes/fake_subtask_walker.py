from collections.abc import Mapping, Sequence
from pathlib import Path

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.domain.models import SubtaskRun
from unlit.modules.runs.domain.published import Card
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.steps import SubtaskDrive, WalkEnd


class FakeSubtaskWalker:
    """`SubtaskWalker` answering each integrate walk with the next of `ends`, each task walk with the next of `drives`
    and each repair walk with the next of `repairs`, raising the answer when it is an exception.

    Each `walk_integrate` first appends `("walk_integrate", story_id, subtask, repo_dir, commands, dict(extra_context),
    stop, resume_from)`, each `walk_task` `("walk_task", story_id, subtask, repo_dir, commands, card, parent_story,
    dict(extra_context), stop, resume_from)` and each `walk_repair` `("walk_repair", story_id, subtask, repo_dir,
    commands, dict(extra_context), stop, resume_from)` to `journal` (the list given, kept as that very object, else a new list).
    The three sequences are consumed apart; `walked`, `walked_tasks` and `walked_repairs` count the walks of each kind.
    A walk past the last answer of its sequence raises `LookupError`, a bug of the test.
    """

    def __init__(
        self,
        ends: Sequence[WalkEnd | Exception] = (),
        journal: list[tuple] | None = None,
        *,
        drives: Sequence[SubtaskDrive | Exception] = (),
        repairs: Sequence[WalkEnd | Exception] = (),
    ) -> None:
        self.ends = list(ends)
        self.drives = list(drives)
        self.repairs = list(repairs)
        self.journal: list[tuple] = journal if journal is not None else []
        self.walked = 0
        self.walked_tasks = 0
        self.walked_repairs = 0

    def walk_integrate(
        self,
        *,
        story_id: str,
        subtask: SubtaskRun,
        repo_dir: Path,
        commands: tuple[str, ...],
        extra_context: Mapping[str, object],
        stop: StopSignal | None,
        resume_from: object | None,
    ) -> WalkEnd:
        self.journal.append(("walk_integrate", story_id, subtask, repo_dir, commands, dict(extra_context), stop, resume_from))
        self.walked += 1
        return scripted(self.ends, self.walked, f"no walk end scripted for walk {self.walked}")

    def walk_task(
        self,
        *,
        story_id: str,
        subtask: SubtaskRun,
        repo_dir: Path,
        commands: tuple[str, ...],
        card: Card,
        parent_story: Card,
        extra_context: Mapping[str, object],
        stop: StopSignal,
        resume_from: RunCheckpoint | None,
    ) -> SubtaskDrive:
        self.journal.append(
            ("walk_task", story_id, subtask, repo_dir, commands, card, parent_story, dict(extra_context), stop, resume_from)
        )
        self.walked_tasks += 1
        return scripted(self.drives, self.walked_tasks, f"no drive scripted for task walk {self.walked_tasks}")

    def walk_repair(
        self,
        *,
        story_id: str,
        subtask: SubtaskRun,
        repo_dir: Path,
        commands: tuple[str, ...],
        extra_context: Mapping[str, object],
        stop: StopSignal | None,
        resume_from: RunCheckpoint | None,
    ) -> WalkEnd:
        self.journal.append(("walk_repair", story_id, subtask, repo_dir, commands, dict(extra_context), stop, resume_from))
        self.walked_repairs += 1
        return scripted(self.repairs, self.walked_repairs, f"no walk end scripted for repair walk {self.walked_repairs}")


def scripted[T](answers: Sequence[T | Exception], count: int, missing: str) -> T:
    if count > len(answers):
        raise LookupError(missing)
    answer = answers[count - 1]
    if isinstance(answer, Exception):
        raise answer
    return answer
