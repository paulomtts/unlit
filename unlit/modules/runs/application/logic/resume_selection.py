from unlit.modules.runs.application.logic.relaunch_command import flow_name, no_suite_advice
from unlit.modules.runs.domain.errors import NotResumableError
from unlit.modules.runs.domain.models import Attempt, PhaseRun, Run, StoryRun, SubtaskRun

IN_FLIGHT = ("started", "stopped")
"""The subtask statuses `resume` always picks up; an `escalated` one only when the run has a suite or the opt-out."""


def select_resumable(run: Run) -> tuple[StoryRun, SubtaskRun]:
    """The one subtask of `run` to continue and its story, the very objects of the tree: one recorded `started` or
    `stopped`, or `escalated` when `run.config` has a verification suite or the opt-out.

    No such subtask, or more than one, raises `NotResumableError`. The first message lists every subtask as
    `<card_id>=<status>` in tree order (`no subtask at all` when there is none); the second names the subtasks found in
    tree order. Both point at `unlit status <run id>`. When a subtask escalated and the run has neither suite nor
    opt-out, the first ends with `no_suite_advice` for the first such subtask.
    """
    judged = bool(run.config.verify) or run.config.allow_no_verification
    picked = (*IN_FLIGHT, "escalated") if judged else IN_FLIGHT
    in_flight = [(story, subtask) for story in run.stories for subtask in story.subtasks if subtask.status in picked]
    if len(in_flight) == 1:
        return in_flight[0]
    if not in_flight:
        found = ", ".join(
            f"{subtask.card_id}={subtask.status}" for story in run.stories for subtask in story.subtasks
        ) or "no subtask at all"
        workflow = flow_name(run.config.task_edits)
        advice = next((
            f"; {no_suite_advice(subtask.card_id, run.branch_prefix, subtask.base_branch, workflow)}"
            for story in run.stories for subtask in story.subtasks if subtask.status == "escalated"
        ), "")
        raise NotResumableError(
            f"run {run.id!r} has no subtask recorded 'started' or 'stopped', so there is no work in flight to pick up"
            f" (found: {found}); `unlit status {run.id}` shows the run as it stands{advice}"
        )
    cards = ", ".join(subtask.card_id for _story, subtask in in_flight)
    raise NotResumableError(
        f"run {run.id!r} has {len(in_flight)} subtasks recorded 'started' or 'stopped' ({cards}), and `resume` drives"
        f" one subtask the way `run --card` does; `unlit status {run.id}` shows all of them"
    )


def orphan_attempts(subtask: SubtaskRun) -> list[tuple[PhaseRun, Attempt]]:
    """Every attempt of `subtask` recorded `started`, paired with its phase, in tree order; the very objects."""
    return [(phase, attempt) for phase in subtask.phases for attempt in phase.attempts if attempt.status == "started"]
