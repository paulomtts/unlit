import asyncio
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from unlit.modules.runs.application.logic.assert_fresh_milestone_run import assert_fresh_milestone_run
from unlit.modules.runs.application.logic.harness_override import HarnessOverride
from unlit.modules.runs.application.ports.run_detacher import RunDetacher
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.services.card_preflight_service import CardPreflightService
from unlit.modules.runs.application.services.card_run_service import CardRunService
from unlit.modules.runs.application.services.hand_off_service import HandOffService
from unlit.modules.runs.application.services.milestone_engine_service import MilestoneEngineService
from unlit.modules.runs.application.services.milestone_preflight_service import MilestonePreflightService
from unlit.modules.runs.application.services.story_preflight_service import StoryPreflightService
from unlit.modules.runs.application.services.task_resume_service import TaskResumeService
from unlit.modules.runs.domain.models import CheckConfig, Launcher, Run
from unlit.modules.runs.domain.preflight import MilestonePreflight


class DetachRunService:
    """A card, story or milestone run, fresh or resumed, whose preflight and recorded stage run here and whose engine runs in a
    detached child: the run is recorded and leased, its log opened, its lease handed off, and the child started by
    `HandOffService`. The child drives the run with the very services that recorded it. Construction does nothing."""

    def __init__(
        self,
        cards: CardRunService,
        card_preflight: CardPreflightService,
        story_preflight: StoryPreflightService,
        milestone_preflight: MilestonePreflightService,
        engine: MilestoneEngineService,
        records: RunRecords,
        detacher: RunDetacher,
        hand_offs: HandOffService,
        task_resumes: TaskResumeService,
    ) -> None:
        self._cards = cards
        self._card_preflight = card_preflight
        self._story_preflight = story_preflight
        self._milestone_preflight = milestone_preflight
        self._engine = engine
        self._records = records
        self._detacher = detacher
        self._hand_offs = hand_offs
        self._task_resumes = task_resumes

    def card(
        self,
        card_id: str,
        *,
        root: Path,
        branch_prefix: str,
        base_branch: str = "master",
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
        launcher: Launcher | None = None,
        isolation_warning: str | None = None,
        harness_timeout: float | None = None,
        harness_timeouts: Mapping[str, float] | None = None,
        max_limit_wait_hours: float = 0.0,
        checks: CheckConfig | None = None,
        task_edits: Mapping[str, object] | None = None,
    ) -> dict[str, Any]:
        """Start a run of the card `card_id` whose drive runs in a detached child, and answer the hand-off's payload.

        The card preflight runs with every argument, as `CardRunService.run` runs it; its refusals propagate with
        nothing held, opened or detached. The run is then recorded `started` under its lease, as
        `CardRunService.recorded` says, refusals included. Under the hold the run's log is opened and the lease handed
        off; a refused open propagates out of the hold, which releases the claims and the lease, the `started` rows
        staying and nothing detached. The child is then started as `HandOffService.hand_off` says, its engine
        `CardRunService.engine` on this preflight and token with `commands` and `allow_no_verification`. Nothing is
        driven, no driver is built and no comment is queued here.
        """
        pre = self._card_preflight.preflight(
            card_id,
            root=root,
            branch_prefix=branch_prefix,
            base_branch=base_branch,
            commands=commands,
            allow_no_verification=allow_no_verification,
            launcher=launcher,
            isolation_warning=isolation_warning,
            harness_timeout=harness_timeout,
            harness_timeouts=harness_timeouts,
            max_limit_wait_hours=max_limit_wait_hours,
            checks=checks,
            task_edits=task_edits,
        )
        with self._cards.recorded(pre) as token:
            files = self._detacher.open_run_log(pre.run_id)
            self._records.hand_off(token)
        return self._hand_offs.hand_off(
            run_id=pre.run_id,
            token=token,
            files=files,
            engine=lambda: self._cards.engine(
                pre, token, commands=commands, allow_no_verification=allow_no_verification,
            ),
        )

    def story(
        self,
        story: str,
        *,
        root: Path,
        base_branch: str,
        branch_prefix: str,
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
        launcher: Launcher | None = None,
        isolation_warning: str | None = None,
        harness_timeout: float | None = None,
        harness_timeouts: Mapping[str, float] | None = None,
        max_limit_wait_hours: float = 0.0,
        checks: CheckConfig | None = None,
        task_edits: Mapping[str, object] | None = None,
    ) -> dict[str, Any]:
        """Start a run of the story `story` whose engine runs in a detached child, and answer the hand-off's payload.

        The story preflight runs with every argument, as `StoryRunService.run` runs it; its refusals propagate with
        nothing held, opened or detached. Then the recorded hand-off: `milestone` says what it does. The child's
        report is the story run's, with no `integrated`.
        """
        pre = self._story_preflight.preflight(
            story,
            root=root,
            base_branch=base_branch,
            branch_prefix=branch_prefix,
            commands=commands,
            allow_no_verification=allow_no_verification,
            launcher=launcher,
            isolation_warning=isolation_warning,
            harness_timeout=harness_timeout,
            harness_timeouts=harness_timeouts,
            max_limit_wait_hours=max_limit_wait_hours,
            checks=checks,
            task_edits=task_edits,
        )
        return self._recorded(pre, commands=commands, allow_no_verification=allow_no_verification)

    def milestone(
        self,
        milestone: str | None,
        *,
        root: Path,
        base_branch: str | None,
        branch_prefix: str | None,
        max_concurrent: int = 1,
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
        launcher: Launcher | None = None,
        isolation_warning: str | None = None,
        harness_timeout: float | None = None,
        harness_timeouts: Mapping[str, float] | None = None,
        max_limit_wait_hours: float = 0.0,
        checks: CheckConfig | None = None,
        task_edits: Mapping[str, object] | None = None,
    ) -> dict[str, Any]:
        """Start a fresh run of the milestone `milestone` whose engine runs in a detached child, and answer the
        hand-off's payload.

        Its arguments are refused first, as `MilestoneRunService.run` refuses a fresh run's, before anything is read.
        The milestone preflight then runs with every argument; its refusals propagate with nothing held, opened or
        detached. Then the recorded hand-off: the run and its plan are recorded under the run's lease as
        `MilestoneEngineService.recorded` says, refusals included; under that hold the run's log is opened and the lease
        handed off, a refused open propagating out of the hold, which releases the claims and the lease. The child is
        then started as `HandOffService.hand_off` says, its engine `MilestoneEngineService.run` on this preflight and
        recorded run, in an event loop of the child's own. No event loop starts here.
        """
        assert_fresh_milestone_run(
            milestone, base_branch=base_branch, branch_prefix=branch_prefix, max_concurrent=max_concurrent,
        )
        pre = self._milestone_preflight.preflight(
            milestone,
            root=root,
            base_branch=base_branch,
            branch_prefix=branch_prefix,
            max_concurrent=max_concurrent,
            commands=commands,
            allow_no_verification=allow_no_verification,
            launcher=launcher,
            isolation_warning=isolation_warning,
            harness_timeout=harness_timeout,
            harness_timeouts=harness_timeouts,
            max_limit_wait_hours=max_limit_wait_hours,
            checks=checks,
            task_edits=task_edits,
        )
        return self._recorded(pre, commands=commands, allow_no_verification=allow_no_verification)

    def resumed_card(self, run: Run, *, root: Path, commands: Sequence[str] = ()) -> dict[str, Any]:
        """Resume the `task` run `run` with its drive in a detached child, and answer the hand-off's payload.

        `TaskResumeService.recorded` runs with every argument here, its refusals propagating with nothing opened or
        detached; under its hold the run's log is opened, its content kept, and the lease handed off. The child's engine
        is `TaskResumeService.engine`.
        """
        with self._task_resumes.recorded(run, root=root, commands=commands) as recorded:
            files = self._detacher.open_run_log(run.id)
            self._records.hand_off(recorded.token)
        return self._hand_offs.hand_off(
            run_id=run.id, token=recorded.token, files=files, engine=lambda: self._task_resumes.engine(recorded),
        )

    def resumed_milestone(
        self,
        run_id: str,
        *,
        root: Path,
        commands: Sequence[str],
        allow_no_verification: bool,
        launcher: Launcher,
        isolation_warning: str | None,
        harness_override: HarnessOverride | None,
        max_concurrent: int | None,
        max_limit_wait_hours: float | None,
    ) -> dict[str, Any]:
        """Resume the milestone or story run `run_id` with its engine in a detached child, and answer the hand-off's
        payload.

        The milestone preflight runs with every argument, as `MilestoneRunService.run` runs it for a resume; its
        refusals propagate with nothing held, opened or detached. Then the recorded hand-off: `milestone` says what it
        does. The run's log keeps its content.
        """
        pre = self._milestone_preflight.preflight(
            None,
            root=root,
            base_branch=None,
            branch_prefix=None,
            commands=commands,
            allow_no_verification=allow_no_verification,
            launcher=launcher,
            isolation_warning=isolation_warning,
            resume_run_id=run_id,
            harness_override=harness_override,
            resumed_max_concurrent=max_concurrent,
            resumed_max_limit_wait_hours=max_limit_wait_hours,
        )
        return self._recorded(pre, commands=commands, allow_no_verification=allow_no_verification)

    def _recorded(
        self, pre: MilestonePreflight, *, commands: Sequence[str], allow_no_verification: bool,
    ) -> dict[str, Any]:
        with self._engine.recorded(pre) as recorded:
            files = self._detacher.open_run_log(pre.run_id)
            self._records.hand_off(recorded.token)
        return self._hand_offs.hand_off(
            run_id=pre.run_id,
            token=recorded.token,
            files=files,
            engine=lambda: asyncio.run(self._engine.run(
                pre, recorded, commands=commands, allow_no_verification=allow_no_verification,
            )),
        )
