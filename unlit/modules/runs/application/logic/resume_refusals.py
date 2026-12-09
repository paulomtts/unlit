from unlit.kernel.logic.canceled import is_canceled
from unlit.modules.runs.application.logic.relaunch_command import relaunch_command
from unlit.modules.runs.domain.errors import CheckpointMismatchError, InvalidWorkflowError, NotResumableError
from unlit.modules.runs.domain.models import Run
from unlit.modules.runs.domain.resume import CARD_WORKFLOW, MILESTONE_WORKFLOW


def refuse_canceled(run: Run) -> None:
    """Raise `NotResumableError` when `run` is canceled, in either spelling, whatever its workflow: `run <id> was
    canceled; start new work with `<relaunch_command>``. Return otherwise."""
    if is_canceled(run.status):
        raise NotResumableError(f"run {run.id} was canceled; start new work with `{relaunch_command(run)}`")


def refuse_ended_task_run(run: Run) -> None:
    """Raise `NotResumableError` when `run` can no longer be continued: canceled, as `refuse_canceled` says it, or
    `done` (`run <id> finished; start new work with `unlit run --card``). Return otherwise."""
    refuse_canceled(run)
    if run.status == "done":
        raise NotResumableError(f"run {run.id} finished; start new work with `unlit run --card`")


def refuse_unresumable_workflow(run: Run) -> None:
    """Raise `NotResumableError` naming the run and its workflow when `run` records a workflow other than `task` and
    `milestone`, the only two a resume continues. Return otherwise."""
    if run.workflow not in (CARD_WORKFLOW, MILESTONE_WORKFLOW):
        raise NotResumableError(
            f"run {run.id!r} records workflow {run.workflow!r}, and `resume` continues only {CARD_WORKFLOW!r} and"
            f" {MILESTONE_WORKFLOW!r} runs"
        )


def unresolved_workflow(run: Run, error: InvalidWorkflowError) -> CheckpointMismatchError:
    """The refusal of a resume of `run` whose recorded workflow `error` refuses: `the workflow run <id> recorded no
    longer resolves (<error>); start new work with <relaunch_command>`."""
    return CheckpointMismatchError(
        f"the workflow run {run.id!r} recorded no longer resolves ({error}); start new work with {relaunch_command(run)}"
    )
