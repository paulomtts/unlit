import math
from collections.abc import Sequence

from unlit.modules.runs.application.logic.harness_override import HarnessOverride
from unlit.modules.runs.application.logic.harness_timeouts import parse_harness_timeouts
from unlit.modules.runs.application.logic.relaunch_command import flow_name
from unlit.modules.runs.application.logic.run_targets import check_run_targets
from unlit.modules.runs.application.logic.verify_commands import verify_commands
from unlit.modules.runs.application.ports.isolation_probe import IsolationProbe
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.application.services.base_branch_service import BaseBranchService
from unlit.modules.runs.application.services.run_settings_service import RunSettingsService
from unlit.modules.runs.contract import RunSettled, SettleRun
from unlit.modules.runs.domain.errors import InvalidProfileError, InvalidWorkflowError, RunFlagError, UnknownFlowError
from unlit.modules.runs.domain.models import Launcher
from unlit.modules.runs.domain.settings import SettingFlags


class RunFlagsService:
    """Checks the flags `run` and `resume` are given before any run is touched, a resume's bounds included, and
    settles what a new run starts with from `run`'s: its settings, the launcher its isolation gives and the branch it
    starts from. Construction does nothing."""

    def __init__(
        self,
        records: RunRecords,
        settings: RunSettingsService,
        *,
        isolation: IsolationProbe,
        base: BaseBranchService,
        workflows: WorkflowSteps,
    ) -> None:
        self._records = records
        self._settings = settings
        self._isolation = isolation
        self._base = base
        self._workflows = workflows

    def resume_flags(
        self, verify: Sequence[str], *, from_env: bool, verify_json: str | None, harness_timeouts: Sequence[str],
    ) -> tuple[tuple[str, ...], HarnessOverride | None]:
        """A resume's suite and harness override from its raw flags: the suite `verify_commands` gives, then the
        `--harness-timeout` values parsed against the milestone phases `WorkflowSteps.agent_phases` answers; the
        override is `None` when no value is given, else `(run default, per-phase map)`. Reads no record and no
        profile; `RunFlagError` and `InvalidWorkflowError` propagate."""
        commands = verify_commands(verify, from_env=from_env, raw=verify_json)
        default, per_phase = parse_harness_timeouts(harness_timeouts, phases=self._workflows.agent_phases().milestone)
        if not harness_timeouts:
            return commands, None
        return commands, (default, per_phase)

    def resume_bounds(self, max_concurrent: int | None, max_limit_wait_hours: float | None) -> None:
        """Check a resume's `--max-concurrent` and `--max-limit-wait` values before anything is read. In this order,
        the first refusal winning: a `max_concurrent` below 1 raises `RunFlagError` with the option
        `'--max-concurrent'` and the text `--max-concurrent must be at least 1, got <n>`; a `max_limit_wait_hours`
        below 0, NaN or infinite raises `RunFlagError` with the option `'--max-limit-wait'` and the text
        `--max-limit-wait must be 0 or more, got <hours>`. `None` is not given and is never refused. Reads no record
        and no profile and runs no probe."""
        if max_concurrent is not None and max_concurrent < 1:
            raise RunFlagError("'--max-concurrent'", f"--max-concurrent must be at least 1, got {max_concurrent}")
        if max_limit_wait_hours is not None and not (0 <= max_limit_wait_hours < math.inf):
            raise RunFlagError(
                "'--max-limit-wait'", f"--max-limit-wait must be 0 or more, got {max_limit_wait_hours}",
            )

    def settle(self, cmd: SettleRun) -> RunSettled:
        """The located repository, the settings a new run of `cmd`'s target starts with, the branch it starts from and
        the launcher its isolation gives.

        In this order, an earlier refusal winning and nothing after it running: the suite (`verify_commands`), the
        target combination (`check_run_targets`), the timeouts (against the task phases `WorkflowSteps.agent_phases`
        answers for a card or story target, its milestone phases otherwise), all three reading no record and no profile
        and refusing with `RunFlagError`, `InvalidWorkflowError` from `agent_phases` propagating; then `cmd.repo_dir`
        located (`RecordsRefusedError` propagates, no profile read); then the settings resolved at the
        located root with one profile read, each the flag's when given, else the profile's, else the default, an empty
        suite not given, the flow the one `cmd.workflow` names (`InvalidProfileError` and `UnreadableProfileError`
        propagate; a `cmd.workflow` the profile does not hold raises `RunFlagError` with the option `'--workflow'` and
        the text `names no workflow of <root>/unlit.toml; it has: <the profile's flows, sorted, joined by ", ", or
        none>`; then a settings rule's `ValueError` propagates); then, only when the settings carry a flow
        (`task_edits`), the flow checked once through `WorkflowSteps.workflow_digests` with the checker's `max_fixes`
        (`None` with no checker), a refused flow raising `InvalidProfileError` at `<root>/unlit.toml` with each
        problem's key under `workflow.<the flow's name>` (`workflow.task` for a document with no name; the key `""` as
        that prefix alone), in the workflow's order, and any other failure propagating; then, unless `cmd.dry_run`, the
        settled isolation resolved through `IsolationProbe` (`IsolationUnavailableError` propagates and no git runs), a
        dry run probing nothing and answering no launcher and no warning; last, the settled base branch resolved at the
        located root through `BaseBranchService`, reading git only (`BaseBranchError` propagates).
        `RunSettled.settings.base_branch` stays what was asked; `RunSettled.base_branch` is the branch that exists.
        """
        commands = verify_commands(cmd.verify, from_env=cmd.verify_from_env, raw=cmd.verify_json)
        check_run_targets(
            card=cmd.card, milestone=cmd.milestone, story=cmd.story, board=cmd.board, branch_prefix=cmd.branch_prefix,
            dry_run=cmd.dry_run, detach=cmd.detach, max_concurrent=cmd.max_concurrent,
        )
        phases = self._workflows.agent_phases()
        scoped = phases.task if cmd.card is not None or cmd.story is not None else phases.milestone
        default, per_phase = parse_harness_timeouts(cmd.harness_timeouts, phases=scoped)
        root = self._records.locate(cmd.repo_dir)
        try:
            resolved = self._settings.resolve(root, SettingFlags(
                base_branch=cmd.base_branch,
                max_concurrent=cmd.max_concurrent,
                isolation=cmd.isolation,
                verify=commands,
                harness_timeout=default,
                harness_timeouts=per_phase or None,
                max_limit_wait_hours=cmd.max_limit_wait_hours,
                workflow=cmd.workflow,
            ))
        except UnknownFlowError as unknown:
            names = ", ".join(unknown.names) or "none"
            raise RunFlagError(
                "'--workflow'", f"names no workflow of {root / 'unlit.toml'}; it has: {names}",
            ) from unknown
        if resolved.task_edits is not None:
            cap = resolved.check.max_fixes if resolved.check is not None else None
            try:
                self._workflows.workflow_digests(cap, resolved.task_edits)
            except InvalidWorkflowError as refused:
                prefix = f"workflow.{flow_name(resolved.task_edits) or 'task'}"
                raise InvalidProfileError(root / "unlit.toml", [
                    (f"{prefix}.{key}" if key else prefix, message) for key, message in refused.problems
                ]) from refused
        launcher: Launcher | None = None
        warning: str | None = None
        if not cmd.dry_run:
            launcher, warning = self._isolation.resolve(resolved.isolation)
        base_branch = self._base.resolve(root, resolved.base_branch)
        return RunSettled(root, resolved, base_branch, launcher, warning)
