from collections.abc import Mapping, Sequence
from pathlib import Path

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.domain.models import SubtaskRun
from unlit.modules.runs.domain.steps import WalkEnd


class FakeSubtaskWalker:
    """`SubtaskWalker` answering each walk with the next of `ends`, raising it when it is an exception.

    Each call first appends `("walk_integrate", story_id, subtask, repo_dir, commands, dict(extra_context), stop,
    resume_from)` to `journal` (the list given, kept as that very object, else a new list). A walk past the last end
    raises `LookupError`, a bug of the test.
    """

    def __init__(self, ends: Sequence[WalkEnd | Exception] = (), journal: list[tuple] | None = None) -> None:
        self.ends = list(ends)
        self.journal: list[tuple] = journal if journal is not None else []
        self.walked = 0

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
        if self.walked > len(self.ends):
            raise LookupError(f"no walk end scripted for walk {self.walked}")
        end = self.ends[self.walked - 1]
        if isinstance(end, Exception):
            raise end
        return end
