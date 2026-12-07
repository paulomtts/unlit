from unlit.modules.runs.domain.errors import NotResumableError
from unlit.modules.runs.domain.models import Attempt, PhaseRun, Run, StoryRun, SubtaskRun

IN_FLIGHT = ("started", "stopped")
"""The subtask statuses `resume` picks up."""


def select_resumable(run: Run) -> tuple[StoryRun, SubtaskRun]:
    """The one subtask of `run` in flight (`started` or `stopped`) and its story, the very objects of the tree.

    No subtask in flight, or more than one, raises `NotResumableError`. The first message lists every subtask as
    `<card_id>=<status>` in tree order (`no subtask at all` when there is none); the second names the in-flight
    subtasks in tree order. Both end by pointing at `unlit status <run id>`.
    """
    in_flight = [(story, subtask) for story in run.stories for subtask in story.subtasks if subtask.status in IN_FLIGHT]
    if len(in_flight) == 1:
        return in_flight[0]
    if not in_flight:
        found = ", ".join(
            f"{subtask.card_id}={subtask.status}" for story in run.stories for subtask in story.subtasks
        ) or "no subtask at all"
        raise NotResumableError(
            f"run {run.id!r} has no subtask recorded 'started' or 'stopped', so there is no work in flight to pick up"
            f" (found: {found}); `unlit status {run.id}` shows the run as it stands"
        )
    cards = ", ".join(subtask.card_id for _story, subtask in in_flight)
    raise NotResumableError(
        f"run {run.id!r} has {len(in_flight)} subtasks recorded 'started' or 'stopped' ({cards}), and `resume` drives"
        f" one subtask the way `run --card` does; `unlit status {run.id}` shows all of them"
    )


def orphan_attempts(subtask: SubtaskRun) -> list[tuple[PhaseRun, Attempt]]:
    """Every attempt of `subtask` recorded `started`, paired with its phase, in tree order; the very objects."""
    return [(phase, attempt) for phase in subtask.phases for attempt in phase.attempts if attempt.status == "started"]
