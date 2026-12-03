"""Which recorded attempt of another run a phase may reuse instead of dispatching, and the warnings reuse leaves."""

from collections.abc import Iterable

from unlit.modules.workflow.domain.journal import AttemptRecord, RecordedPhase, RecordedRun


def recorded_phase(run: RecordedRun, card_id: str, phase_name: str) -> RecordedPhase | None:
    """The first phase named `phase_name` recorded for the card `card_id` in `run`, searching its subtasks in order under
    whichever story holds them; `None` when there is none."""
    for subtask in run.subtasks:
        if subtask.card_id != card_id:
            continue
        for recorded in subtask.phases:
            if recorded.phase.name == phase_name:
                return recorded
    return None


def adoptable_attempt(attempts: Iterable[AttemptRecord], floor: int) -> AttemptRecord | None:
    """The attempt with the highest number among those numbered above `floor` whose status is `ok`; `None` when none
    is. An attempt of any other status, `started` included, never qualifies."""
    candidates = [attempt for attempt in attempts if attempt.n > floor and attempt.status == "ok"]
    return max(candidates, key=lambda attempt: attempt.n, default=None)


def reused_warning(phase: str, n: int, source_run: str) -> str:
    """The warning that `phase` reused attempt `n` of `source_run` instead of dispatching."""
    return f"phase {phase!r} was not dispatched again: attempt {n} of run {source_run} had already succeeded (result reused)"


def declined_warning(phase: str, n: int | None, source_run: str, why: str) -> str:
    """The warning that attempt `n` of `source_run` (`?` when `None`) was not reused for `phase`, and why."""
    shown = "?" if n is None else n
    return f"phase {phase!r}: attempt {shown} of run {source_run} was not reused ({why}); dispatching again"
