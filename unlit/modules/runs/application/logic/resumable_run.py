from pathlib import Path

from unlit.kernel.logic.canceled import is_canceled
from unlit.modules.runs.application.logic.relaunch_command import relaunch_command
from unlit.modules.runs.domain.errors import NotResumableError, UnknownRunError
from unlit.modules.runs.domain.models import Run
from unlit.modules.runs.domain.resume import MILESTONE_WORKFLOW


def resumable_run(run: Run | None, run_id: str, root: Path) -> Run:
    """`run`, the very object, when a milestone resume may continue it; else the refusal that says why not.

    `run` is what the records of the repository at `root` hold under `run_id`, `None` for none. Refused in this order,
    so an earlier refusal wins for a run that also meets a later one: no run (`UnknownRunError` naming `run_id` and
    `root`); a run of another workflow than `milestone`; a canceled run, in either spelling; a `done` run. The last
    three are `NotResumableError`, the canceled and finished ones pointing at the run's `relaunch_command`.
    """
    if run is None:
        raise UnknownRunError(run_id, root)
    if run.workflow != MILESTONE_WORKFLOW:
        raise NotResumableError(f"run {run_id!r} is a {run.workflow!r} run, not a {MILESTONE_WORKFLOW!r} run")
    if is_canceled(run.status):
        raise NotResumableError(f"run {run_id} was canceled; start new work with {relaunch_command(run)}")
    if run.status == "done":
        raise NotResumableError(f"run {run.id} finished; start new work with {relaunch_command(run)}")
    return run
