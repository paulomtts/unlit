from collections.abc import Sequence
from pathlib import Path
from typing import Any, Literal

from unlit.kernel.time import Clock
from unlit.modules.runs.application.logic.harness_override import HarnessOverride
from unlit.modules.runs.application.logic.resume_refusals import refuse_canceled, refuse_unresumable_workflow
from unlit.modules.runs.application.logic.resume_settings import refuse_unbounded_run, with_resume_settings
from unlit.modules.runs.application.logic.resumed_run import resumed_run
from unlit.modules.runs.application.logic.run_agent_phases import refuse_undispatchable_harness_phases
from unlit.modules.runs.application.logic.suite_warnings import replaced_suite_warning, with_trailing_warnings
from unlit.modules.runs.application.ports.isolation_probe import IsolationProbe
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.application.services.detach_run_service import DetachRunService
from unlit.modules.runs.application.services.milestone_run_service import MilestoneRunService
from unlit.modules.runs.application.services.task_resume_service import TaskResumeService
from unlit.modules.runs.domain.errors import RunIsLiveError, UnknownRunError
from unlit.modules.runs.domain.models import Launcher, Run
from unlit.modules.runs.domain.resume import CARD_WORKFLOW

ISOLATED: tuple[Launcher, ...] = ("bwrap", "unshare")
"""The recorded launchers a resume probes again before it uses them."""


class ResumeService:
    """Picks a stopped, escalated or killed run back up from its checkpoints under the same run id, with the run's
    recorded settings and only the passed flags over them: a `task` run through `TaskResumeService`, a `milestone` run
    through `MilestoneRunService`. Construction does nothing."""

    def __init__(
        self,
        records: RunRecords,
        clock: Clock,
        isolation: IsolationProbe,
        tasks: TaskResumeService,
        milestones: MilestoneRunService,
        *,
        steps: WorkflowSteps,
        detached: DetachRunService,
    ) -> None:
        self._records = records
        self._clock = clock
        self._isolation = isolation
        self._tasks = tasks
        self._milestones = milestones
        self._steps = steps
        self._detached = detached

    def resume(
        self,
        run_id: str,
        repo_dir: Path,
        *,
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
        isolation: Literal["none"] | None = None,
        harness_override: HarnessOverride | None = None,
        max_concurrent: int | None = None,
        max_limit_wait_hours: float | None = None,
        detach: bool = False,
    ) -> dict[str, Any]:
        """Resume the run `run_id` of the repository `repo_dir` (as typed) and answer its report.

        Refused before anything is held or written, in this order: the records' refusal to locate `repo_dir`
        (`RecordsRefusedError`, nothing else read); a run the records do not hold (`UnknownRunError`, naming the located
        repository); a canceled run, either spelling (`NotResumableError`); a run whose lease is live
        (`RunIsLiveError`); a workflow other than `task` and `milestone` (`NotResumableError`); a `max_concurrent` for a
        run that drives one card or one story (`RunFlagError` with the option `'--max-concurrent'`); when
        `harness_override` is given, a phase of its map the run cannot dispatch, against the phases
        `WorkflowSteps.agent_phases` answers (`RunFlagError`; a `task` run and a story run dispatch only the task
        phases; `InvalidWorkflowError` from `agent_phases` propagates). Then the launcher is decided:
        `isolation="none"` is `direct` with no warning and probes nothing; a recorded `bwrap` or `unshare` is probed
        again, and one this host cannot start is `IsolationUnavailableError`, nothing written; any other recorded
        launcher is kept with its recorded warning. The range of `max_concurrent` and `max_limit_wait_hours` is not checked here.

        The run then goes on with its record (`resumed_run`): a non-empty `commands` replaces the recorded suite,
        `allow_no_verification` can only add the opt-out, the launcher and warning are the decided ones,
        `harness_override` replaces both recorded timeouts, and a given `max_concurrent` or `max_limit_wait_hours`
        replaces the recorded concurrency or limit wait, one not given keeping the recorded value. A `task` run is
        resumed by `TaskResumeService` (`commands` as passed); a `milestone` run is run by `MilestoneRunService` as a
        resume of `run_id`, in one event loop of its own, with both bounds. What either raises propagates unchanged.
        The report's `warnings` end with the decided isolation warning, when there is one, then
        `verification: replaced in run record: [...]` when a passed suite differs from the recorded one; the key is
        created when missing. No profile and no other setting is read.

        With `detach` every refusal is the same and is made here, and the run is recorded and leased here; its engine then
        runs in a detached child through `DetachRunService`. The answer is the hand-off's payload, with the same trailing
        warnings, and no event loop starts here.
        """
        root = self._records.locate(repo_dir)
        run = self._records.load_run(run_id)
        if run is None:
            raise UnknownRunError(run_id, root)
        refuse_canceled(run)
        holder = self._records.live_lease(run_id)
        if holder is not None:
            raise RunIsLiveError(holder, self._clock.now())
        refuse_unresumable_workflow(run)
        refuse_unbounded_run(run, max_concurrent)
        if harness_override is not None:
            refuse_undispatchable_harness_phases(run, harness_override[1], self._steps.agent_phases())
        mode, warning = self._launcher(run, isolation)
        resumed = resumed_run(
            with_resume_settings(run, max_concurrent=max_concurrent, max_limit_wait_hours=max_limit_wait_hours),
            commands=commands,
            allow_no_verification=allow_no_verification,
            launcher=mode,
            isolation_warning=warning,
            harness_override=harness_override,
        )
        replaced = replaced_suite_warning(commands, run.config.verify)
        if run.workflow == CARD_WORKFLOW:
            card_resume = self._detached.resumed_card if detach else self._tasks.resume
            payload = card_resume(resumed, root=root, commands=commands)
        elif detach:
            payload = self._detached.resumed_milestone(
                run.id,
                root=root,
                commands=list(resumed.config.verify),
                allow_no_verification=resumed.config.allow_no_verification,
                launcher=mode,
                isolation_warning=warning,
                harness_override=harness_override,
                max_concurrent=max_concurrent,
                max_limit_wait_hours=max_limit_wait_hours,
            )
        else:
            payload = self._milestones.run(
                None,
                root=root,
                commands=list(resumed.config.verify),
                allow_no_verification=resumed.config.allow_no_verification,
                launcher=mode,
                isolation_warning=warning,
                resume_run_id=run.id,
                harness_override=harness_override,
                resumed_max_concurrent=max_concurrent,
                resumed_max_limit_wait_hours=max_limit_wait_hours,
            )
        return with_trailing_warnings(payload, warning, replaced)

    def _launcher(self, run: Run, isolation: Literal["none"] | None) -> tuple[Launcher, str | None]:
        if isolation == "none":
            return "direct", None
        if run.config.launcher in ISOLATED:
            return self._isolation.resolve(run.config.launcher)
        return run.config.launcher, run.config.isolation_warning
