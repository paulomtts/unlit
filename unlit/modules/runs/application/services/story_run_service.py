from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from unlit.modules.runs.application.services.milestone_engine_service import MilestoneEngineService
from unlit.modules.runs.application.services.story_preflight_service import StoryPreflightService
from unlit.modules.runs.domain.models import CheckConfig, Launcher


class StoryRunService:
    """One run of one story: its preflight, then the milestone engine's recorded stage and engine, with no Integrate.
    Construction does nothing."""

    def __init__(self, preflight: StoryPreflightService, engine: MilestoneEngineService) -> None:
        self._preflight = preflight
        self._engine = engine

    async def run(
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
        """Run every remaining subtask of the story `story` of the repository at `root`, and answer the report.

        The story preflight's refusals propagate unchanged, nothing held, recorded, built or driven. The run is a
        `milestone` run of the story's milestone, one lane at a time, its `story_id` the story, recorded with the given
        suite, opt-out, launcher, warning, harness timeouts, limit wait, checker and task edits; the engine's refusals and
        exceptions propagate unchanged. A clean run is recorded `done` and reports `done_payload`'s shape with no
        `integrated` key; a story with nothing left to run reports the same with no level and nothing driven. A pause,
        a cancel and an escalation report as a milestone run's do.
        """
        pre = self._preflight.preflight(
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
        with self._engine.recorded(pre) as recorded:
            return await self._engine.run(
                pre, recorded, commands=commands, allow_no_verification=allow_no_verification,
            )
