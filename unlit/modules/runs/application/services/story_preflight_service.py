from collections.abc import Mapping, Sequence
from pathlib import Path

from unlit.kernel.time import Clock
from unlit.modules.runs.application.logic.find_story import find_story
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.services.repository_upkeep_service import RepositoryUpkeepService
from unlit.modules.runs.application.services.story_census_service import StoryCensusService
from unlit.modules.runs.domain.errors import ClaimedError
from unlit.modules.runs.domain.models import CheckConfig, Launcher, Run, RunConfig
from unlit.modules.runs.domain.preflight import MilestonePreflight
from unlit.modules.runs.domain.resume import MILESTONE_WORKFLOW


class StoryPreflightService:
    """Stage 1 of a fresh story run: every read and refusal it makes before anything is written, then the run record
    it would write. Reads the board through `RunsBoard` and the claims through `RunRecords`, with time from `Clock`,
    and reaches the git refresh and the story cut through the services it is given; it writes nothing through any of
    them."""

    def __init__(
        self,
        records: RunRecords,
        board: RunsBoard,
        clock: Clock,
        upkeep: RepositoryUpkeepService,
        stories: StoryCensusService,
    ) -> None:
        self._records = records
        self._board = board
        self._clock = clock
        self._upkeep = upkeep
        self._stories = stories

    def preflight(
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
    ) -> MilestonePreflight:
        """What stage 1 of a run of the story `story` read and decided, in the repository at `root`, an absolute path.

        `story` names one story card, a child of a root card: its exact id, its exact title in any case, or one piece
        of its title. In this order, an earlier refusal winning and each leaving no git refresh, nothing written and
        the clock unread: `ValueError` for a relative `root`; `BoardError` from the board; `StoryNotFoundError` for a
        needle naming no story, several, a milestone or a subtask; `CensusOrderError` or `DependencyCycleError` for a
        blocker cycle anywhere in the story's milestone; `CardShapeError`, with `assert_card_shape`'s text, when the
        story has a shape a run would plan wrongly, a misshapen sibling story being no refusal; `StoryBlockedError`,
        naming every open direct blocker of its milestone, else every open one outside it, before any branch lookup; a
        `WorkflowStepError` of a done or stale blocker's tip lookup; `StoryBlockedError` for a stale direct blocker
        whose tip is not a local branch; then `ClaimedError`, the clock read once, when another run's live lease claims
        one of the story run's keys.

        It then refreshes git once, its only side effect, letting `RepositoryBusyError` and `WorkflowStepError`
        propagate with the clock unread. After the refresh, so against the refs the story will be cut from, a plan with
        a kept blocker looks `origin/<base_branch>` up once and asks, per kept blocker in order, whether its tip is an
        ancestor of that ref, or of `base_branch` when it does not resolve: a tip that is is dropped, its work already
        in the cut, and the story roots as if it had no such blocker; a `WorkflowStepError` of the lookup propagates
        with the clock unread. It then reads the clock once for the run's id, minted from the story's id, and
        its record: a `started` milestone run of the story's milestone, one story at a time, its `story_id` the story,
        with the given suite, opt-out, launcher (`direct` when `None`), warning, harness timeouts, limit wait, checker
        (`None` when `checks` is not given) and task edits (a `dict` equal to `task_edits`, `None` when it is not
        given). The plan holds the story last, after the done or stale (`blocker_tips`) direct blockers whose tip is a
        local branch the cut does not hold; a story out of play plans nothing and one with nothing left to run plans no
        wave, and neither is
        refused. `resumed` is `None`.
        """
        if not root.is_absolute():
            raise ValueError(f"preflight needs an absolute root, got {root!r}")
        roots = self._board.roots(repo_dir=root)
        match = find_story(roots, story)
        tree = self._board.tree(match.milestone.id, repo_dir=root)
        census = self._stories.story_census(tree, match.story, roots, root=root, branch_prefix=branch_prefix)
        holder = self._records.live_claim(
            self._stories.story_keys(match.story, census, branch_prefix=branch_prefix), excluding=None,
        )
        if holder is not None:
            raise ClaimedError(holder, self._clock.now())
        self._upkeep.refresh_git(root)
        plan, levels, tips, keys = self._stories.story_plan(
            tree, match.story, roots, root=root, base_branch=base_branch, branch_prefix=branch_prefix, census=census,
        )
        started_at = self._clock.now()
        run_id = mint_run_id(match.story.id, started_at)
        run_record = Run(
            id=run_id,
            workflow=MILESTONE_WORKFLOW,
            repo_dir=root,
            base_branch=base_branch,
            branch_prefix=branch_prefix,
            status="started",
            started_at=started_at,
            config=RunConfig(
                max_concurrent_stories=1,
                story_id=match.story.id,
                verify=list(commands),
                allow_no_verification=allow_no_verification,
                launcher="direct" if launcher is None else launcher,
                isolation_warning=isolation_warning,
                harness_timeout=harness_timeout,
                harness_timeouts=dict(harness_timeouts or {}),
                max_limit_wait_hours=max_limit_wait_hours,
                check=checks,
                task_edits=None if task_edits is None else dict(task_edits),
            ),
            milestone_id=match.milestone.id,
        )
        return MilestonePreflight(
            root=root,
            resumed=None,
            milestone_card=match.milestone,
            plan=plan,
            levels=levels,
            tips=tips,
            keys=keys,
            base_branch=base_branch,
            branch_prefix=branch_prefix,
            max_concurrent=1,
            run_id=run_id,
            run_record=run_record,
        )
