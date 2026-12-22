import asyncio
from collections.abc import Mapping, Sequence
from contextlib import ExitStack
from functools import partial
from pathlib import Path
from typing import Any

from unlit.modules.runs.application.logic.assert_fresh_milestone_run import assert_fresh_milestone_run
from unlit.modules.runs.application.logic.harness_override import HarnessOverride
from unlit.modules.runs.application.services.milestone_engine_service import MilestoneEngineService
from unlit.modules.runs.application.services.milestone_preflight_service import MilestonePreflightService
from unlit.modules.runs.domain.models import CheckConfig, Launcher


class MilestoneRunService:
    """One run of one milestone, fresh or resumed: its preflight, then the milestone engine's recorded stage and engine.
    Construction does nothing."""

    def __init__(self, preflight: MilestonePreflightService, engine: MilestoneEngineService) -> None:
        self._preflight = preflight
        self._engine = engine
        self._starting = asyncio.Lock()

    def run(
        self,
        milestone: str | None,
        *,
        root: Path,
        base_branch: str | None = None,
        branch_prefix: str | None = None,
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
        launcher: Launcher | None = None,
        isolation_warning: str | None = None,
        max_concurrent: int = 1,
        resume_run_id: str | None = None,
        harness_timeout: float | None = None,
        harness_timeouts: Mapping[str, float] | None = None,
        max_limit_wait_hours: float = 0.0,
        checks: CheckConfig | None = None,
        task_edits: Mapping[str, object] | None = None,
        harness_override: HarnessOverride | None = None,
        resumed_max_concurrent: int | None = None,
        resumed_max_limit_wait_hours: float | None = None,
    ) -> dict[str, Any]:
        """Run the milestone `milestone` of the repository at `root` in one event loop of its own, and answer the report.

        A fresh run (`resume_run_id` is `None`) is refused first, before any event loop starts, the board is read, git
        runs or the clock is read: `ValueError("max_concurrent must be at least 1, got <n>")` for a `max_concurrent`
        below 1, then `ValueError("a fresh milestone run needs a milestone, a base branch and a branch prefix")` when
        any of the three is `None`. A resume skips both checks: its base and prefix are the recorded run's, and its bound and limit wait the
        recorded ones unless `resumed_max_concurrent` or `resumed_max_limit_wait_hours` is given; both are read only on
        a resume (`resume_run_id` given) and ignored on a fresh run.
        Otherwise it answers what `run_async` answers for the same arguments with no `slots`, and raises what it
        raises; called inside a running event loop, a run that passes both checks raises `RuntimeError`.
        """
        if resume_run_id is None:
            assert_fresh_milestone_run(
                milestone, base_branch=base_branch, branch_prefix=branch_prefix, max_concurrent=max_concurrent,
            )
        return asyncio.run(self.run_async(
            milestone,
            root=root,
            base_branch=base_branch,
            branch_prefix=branch_prefix,
            commands=commands,
            allow_no_verification=allow_no_verification,
            launcher=launcher,
            isolation_warning=isolation_warning,
            max_concurrent=max_concurrent,
            resume_run_id=resume_run_id,
            harness_timeout=harness_timeout,
            harness_timeouts=harness_timeouts,
            max_limit_wait_hours=max_limit_wait_hours,
            checks=checks,
            task_edits=task_edits,
            harness_override=harness_override,
            resumed_max_concurrent=resumed_max_concurrent,
            resumed_max_limit_wait_hours=resumed_max_limit_wait_hours,
        ))

    async def run_async(
        self,
        milestone: str | None,
        *,
        root: Path,
        base_branch: str | None = None,
        branch_prefix: str | None = None,
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
        launcher: Launcher | None = None,
        isolation_warning: str | None = None,
        max_concurrent: int = 1,
        resume_run_id: str | None = None,
        harness_timeout: float | None = None,
        harness_timeouts: Mapping[str, float] | None = None,
        max_limit_wait_hours: float = 0.0,
        checks: CheckConfig | None = None,
        task_edits: Mapping[str, object] | None = None,
        harness_override: HarnessOverride | None = None,
        resumed_max_concurrent: int | None = None,
        resumed_max_limit_wait_hours: float | None = None,
        slots: asyncio.Semaphore | None = None,
    ) -> dict[str, Any]:
        """Run the milestone `milestone` of the repository at `root` in the caller's event loop, and answer the report.

        The arguments are not checked: a caller that skips `run` checks them itself. Every argument but `slots` reaches
        the milestone preflight unchanged, and its refusals propagate unchanged, nothing held, recorded or driven. The
        run is then recorded under its lease and driven by the engine with the given suite and opt-out: its lanes are
        bounded by `slots` when given, several runs sharing one semaphore that way, else by `max_concurrent` (on a
        resume, `resumed_max_concurrent` when given, else the recorded bound), and the run row records that bound
        whether or not `slots` is given. `resumed_max_concurrent` and `resumed_max_limit_wait_hours` are read only on a
        resume, each replacing the recorded value in the run row, and are ignored on a fresh run. The
        report is the engine's, unchanged; the engine's refusals and exceptions propagate unchanged, and the lease is
        released on every exit.

        The preflight runs on a worker thread, so runs sharing this loop keep being served while it reads the board and
        fetches. Their start-ups (preflight and recorded stage) take turns, in the order the calls were made.
        """
        preflight = partial(
            self._preflight.preflight,
            milestone,
            root=root,
            base_branch=base_branch,
            branch_prefix=branch_prefix,
            max_concurrent=max_concurrent,
            commands=commands,
            allow_no_verification=allow_no_verification,
            launcher=launcher,
            isolation_warning=isolation_warning,
            resume_run_id=resume_run_id,
            harness_timeout=harness_timeout,
            harness_timeouts=harness_timeouts,
            max_limit_wait_hours=max_limit_wait_hours,
            checks=checks,
            task_edits=task_edits,
            harness_override=harness_override,
            resumed_max_concurrent=resumed_max_concurrent,
            resumed_max_limit_wait_hours=resumed_max_limit_wait_hours,
        )
        with ExitStack() as stack:
            async with self._starting:
                pre = await asyncio.to_thread(preflight)
                recorded = stack.enter_context(self._engine.recorded(pre))
            return await self._engine.run(
                pre, recorded, commands=commands, allow_no_verification=allow_no_verification, slots=slots,
            )
