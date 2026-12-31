from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path

from unlit.kernel.time import Clock
from unlit.modules.runs.application.logic.accepted_board import closed_again, judged_stories
from unlit.modules.runs.application.logic.assert_card_shape import assert_card_shape
from unlit.modules.runs.application.logic.built_tree import built_tree, planned_branches
from unlit.modules.runs.application.logic.built_work import (
    built_again_problems,
    built_work_problems,
    rebuilt_under_others,
)
from unlit.modules.runs.application.logic.card_status import is_out_of_play
from unlit.modules.runs.application.logic.claim_keys import milestone_claims
from unlit.modules.runs.application.logic.find_milestone import find_milestone
from unlit.modules.runs.application.logic.find_run_milestone import find_run_milestone
from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
from unlit.modules.runs.application.logic.foreign_cuts import foreign_cut_text, foreign_cuts
from unlit.modules.runs.application.logic.harness_override import HarnessOverride, with_harness_override
from unlit.modules.runs.application.logic.outside_blockers import assert_no_open_outside_blockers
from unlit.modules.runs.application.logic.plan_levels import plan_levels
from unlit.modules.runs.application.logic.recorded_work import last_kept, recorded_work, without_kept
from unlit.modules.runs.application.logic.resume_settings import with_resume_settings
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.logic.stack_links import before_finished, links_to_check
from unlit.modules.runs.application.logic.story_tips import story_tips
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.services.milestone_resume_service import MilestoneResumeService
from unlit.modules.runs.application.services.repository_upkeep_service import RepositoryUpkeepService
from unlit.modules.runs.application.services.story_census_service import StoryCensusService
from unlit.modules.runs.domain.census import Census, RecordedWork
from unlit.modules.runs.domain.errors import CardShapeError, ClaimedError, NotResumableError
from unlit.modules.runs.domain.models import CheckConfig, Launcher, Run, RunConfig
from unlit.modules.runs.domain.preflight import MilestonePreflight
from unlit.modules.runs.domain.published import CardNode
from unlit.modules.runs.domain.resume import MILESTONE_WORKFLOW
from unlit.modules.runs.domain.supervisor_plan import PlannedStory

_KNOWN = "on the board since the run started: "


class MilestonePreflightService:
    """Stage 1 of a milestone run, fresh or resumed: every read and refusal it makes before anything is written, then
    the run record it would write. Reads the store through `RunRecords` and the board through `RunsBoard`, with time
    from `Clock`, and reaches the resume checks, the git refresh and the story cut through the services it is given;
    it writes nothing through any of them."""

    def __init__(
        self,
        records: RunRecords,
        board: RunsBoard,
        clock: Clock,
        resume: MilestoneResumeService,
        upkeep: RepositoryUpkeepService,
        stories: StoryCensusService,
    ) -> None:
        self._records = records
        self._board = board
        self._clock = clock
        self._resume = resume
        self._upkeep = upkeep
        self._stories = stories

    def preflight(
        self,
        milestone: str | None,
        *,
        root: Path,
        base_branch: str | None = None,
        branch_prefix: str | None = None,
        max_concurrent: int = 1,
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
        launcher: Launcher | None = None,
        isolation_warning: str | None = None,
        resume_run_id: str | None = None,
        harness_timeout: float | None = None,
        harness_timeouts: Mapping[str, float] | None = None,
        max_limit_wait_hours: float = 0.0,
        checks: CheckConfig | None = None,
        task_edits: Mapping[str, object] | None = None,
        harness_override: HarnessOverride | None = None,
        resumed_max_concurrent: int | None = None,
        resumed_max_limit_wait_hours: float | None = None,
        accepted: CardNode | None = None,
        branches: Mapping[str, str] | None = None,
    ) -> MilestonePreflight:
        """What stage 1 of the milestone run read and decided, in the repository at `root`, an absolute path.

        A fresh run (`resume_run_id` is `None`) needs `milestone`, `base_branch` and `branch_prefix`. A resume reads the
        run `resume_run_id` and takes its base and prefix from it, whatever was passed, and its bound from it unless
        `resumed_max_concurrent` is given, and reads no `milestone`. In this order, an earlier refusal winning and each
        leaving no git refresh, nothing written and the clock unread: `ValueError` for a relative `root` or a fresh run
        missing an input, naming the missing ones; on a resume, `UnknownRunError` or `NotResumableError` for a run it
        may not continue; `BoardError` from the board; `MilestoneNotFoundError` for a fresh needle naming no milestone
        or several, `NotResumableError` for a resumed run whose milestone is not on the board; for a resumed story run,
        `NotResumableError` when its story is no longer a child of the milestone; `CensusOrderError` or
        `DependencyCycleError` for a cycle; `CardShapeError`, with `assert_card_shape`'s text, for a misshapen story: a
        fresh run and a resumed milestone run judge every story of the milestone, a resumed story run its own story
        alone, a misshapen sibling being no refusal; `StoryBlockedError` for a story it would run whose blocker outside
        its milestone is open, as `assert_no_open_outside_blockers` judges it, and, for a resumed story run, for a
        blocker reopened since; for a resumed milestone run, `CardShapeError` whose text is `built work: ` and the texts
        of `built_work_problems` joined by `; `, given the ids of the board's cards in play outside the milestone, when a card it
        built, or began, has moved, or, when that names nothing, the `foreign_cut_text` of each of `foreign_cuts`, given the
        same ids, for a card the run built that the plan would build again on a base that does not hold the one its branch was
        cut from, but for a branch that exists neither on `origin` nor locally (looked up for such a card alone), then, without
        `branches` and when there is no such cut, those of `built_again_problems`, a fresh run and a resumed
        story run making no such check; for a resumed milestone run,
        `CardShapeError` whose text is `stack: ` and the texts of `StoryCensusService.unlinked` joined by `; `, for the
        links `links_to_check` gives of the finished cards this run did not build, after read-only git (each such
        card's branch, and the branches before it, looked up on `origin` and locally, and ancestry checks), a
        `WorkflowStepError` of a lookup propagating with nothing written, a card this run built never being looked up
        and a fresh run and a resumed story run making no such lookup; when they all pass, `CardShapeError` whose text is
        `stack: ` and the texts of `before_finished` joined by `; `, for an open card before a finished one; for a resumed
        story run, the
        read-only git of `StoryCensusService.story_plan` (each done
        or stale blocker's tip lookup, `StoryBlockedError` for a stale blocker whose tip is not a local branch, the
        `origin/<base_branch>` lookup and one ancestry check per kept blocker, a merged tip dropping its blocker), a
        `WorkflowStepError` of a lookup propagating with nothing written; then `ClaimedError`, the clock read once, when
        another run's live lease claims one of the run's keys (a resume's own claims are never a conflict).

        For a resumed run without a story, the plan, the shape check and the outside-blocker check read the board
        with the run's rows: a card whose row is `done` and that was canceled or archived since stays a link of its
        story's stack, unless the run stacked other work around it (`recorded_work`) or it is the last of its stack and its
        branch exists neither on `origin` nor locally (looked up for such a card alone), which is one of `warnings`;
        a card whose row is `done`, and an unfinished one the run worked on, keeps its row's branch; a built card the
        board shows `in_progress` is finished;
        a story the board shows `done` with a subtask neither finished nor out of play is planned, its open subtasks
        included. A fresh run and a resumed story run read the board as it is.
        `milestone_card` is the milestone as the tree read gave it, for every run.

        `branches` maps the subtasks the plan in force of a live run holds finished to the branches it has them on; only a
        resumed run without a story reads it, for the cards finished outside the run: a card named in it stays on that
        branch, whatever its title is now, unless its title now gives another branch that exists, on `origin` or locally
        (one lookup of each for a card whose title changed): then it was built again, and is on that one.

        `accepted` is the milestone's tree as the run's first, fresh preflight read it; only a resumed run without a story
        reads it, a fresh run and a resumed story run behaving as without it, whatever it holds. With it, a cycle in it
        raises `CensusOrderError` as one on the board does, and the `stack: ` refusals above judge only the stories the
        edits since touched, as `judged_stories` judges them, their lookups first; the other stories' texts of `unlinked`,
        then of `before_finished`, each in census order and after `on the board since the run started: `, are `warnings`,
        never a refusal. A story `done` on the board now and in `accepted` that gained no open card reads `done` and is
        not planned. The shape check, the outside blockers, `built_work_problems` and the claims judge every story.
        `rebuilt` is `rebuilt_under_others` of the plan and the loaded run for a resumed run without a story, else empty.
        Without `accepted` every story is judged in full and `warnings` holds only the cards left out for a lost branch.

        A fresh run then refreshes git once, its only side effect, letting `RepositoryBusyError` and
        `WorkflowStepError` propagate with the clock unread, then reads the clock once for its id and its record:
        `started`, with the given suite, opt-out, launcher (`direct` when `None`), warning, harness timeouts, limit
        wait, checker (`None` when `checks` is not given) and task edits (a `dict` equal to `task_edits`, `None` when
        it is not given); `harness_override`, `resumed_max_concurrent` and `resumed_max_limit_wait_hours` are not
        read. A resume refreshes no git here and reads no clock: its record is the loaded run with
        `resumed_max_concurrent` and `resumed_max_limit_wait_hours` applied (each given one replaces the recorded
        concurrency or limit wait, a `None` keeping it), then `harness_override` applied, `started`, stamped with its
        milestone's id, the given suite and opt-out, and the given launcher and warning only when `launcher` is not
        `None`; `max_concurrent`, `max_limit_wait_hours`, `checks` and `task_edits` are not read on a resume, the
        loaded run's checker and task edits are kept. On a resume `max_concurrent` (the engine's lane bound) is the
        record's `max_concurrent_stories`: `resumed_max_concurrent` when given, else the recorded one. `resumed` is
        the loaded run, unchanged.
        """
        if not root.is_absolute():
            raise ValueError(f"preflight needs an absolute root, got {root!r}")
        resumed: Run | None = None
        if resume_run_id is None:
            missing = [
                name for name, value in (("milestone", milestone), ("base_branch", base_branch), ("branch_prefix", branch_prefix))
                if value is None
            ]
            if missing:
                raise ValueError(f"a fresh milestone preflight needs {', '.join(missing)}")
        else:
            resumed = self._resume.resumable_milestone_run(resume_run_id, root)
            applied = with_resume_settings(
                resumed, max_concurrent=resumed_max_concurrent, max_limit_wait_hours=resumed_max_limit_wait_hours,
            )
            base_branch = resumed.base_branch
            branch_prefix = resumed.branch_prefix
            max_concurrent = applied.config.max_concurrent_stories
        roots = self._board.roots(repo_dir=root)
        found = find_milestone(roots, milestone) if resumed is None else find_run_milestone(roots, resumed)
        milestone_card = self._board.tree(found.id, repo_dir=root)
        plan, levels, tips, keys, warnings = self._plan(
            milestone_card, resumed, roots, root=root, base_branch=base_branch, branch_prefix=branch_prefix,
            accepted=accepted, branches=branches,
        )
        holder = self._records.live_claim(keys, excluding=None if resumed is None else resumed.id)
        if holder is not None:
            raise ClaimedError(holder, self._clock.now())
        if resumed is None:
            self._upkeep.refresh_git(root)
            started_at = self._clock.now()
            run_id = mint_run_id(milestone_card.id, started_at)
            run_record = Run(
                id=run_id,
                workflow=MILESTONE_WORKFLOW,
                repo_dir=root,
                base_branch=base_branch,
                branch_prefix=branch_prefix,
                status="started",
                started_at=started_at,
                config=RunConfig(
                    max_concurrent_stories=max_concurrent,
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
                milestone_id=milestone_card.id,
            )
        else:
            run_id = resumed.id
            overridden = with_harness_override(applied, harness_override)
            config: dict[str, object] = {"verify": list(commands), "allow_no_verification": allow_no_verification}
            if launcher is not None:
                config.update(launcher=launcher, isolation_warning=isolation_warning)
            run_record = overridden.model_copy(update={
                "status": "started",
                "milestone_id": milestone_card.id,
                "config": overridden.config.model_copy(update=config),
            })
        return MilestonePreflight(
            root=root,
            resumed=resumed,
            milestone_card=milestone_card,
            plan=plan,
            levels=levels,
            tips=tips,
            keys=keys,
            base_branch=base_branch,
            branch_prefix=branch_prefix,
            max_concurrent=max_concurrent,
            run_id=run_id,
            run_record=run_record,
            warnings=warnings,
            rebuilt={} if resumed is None or resumed.config.story_id is not None else rebuilt_under_others(plan, resumed),
        )

    def _plan(
        self, tree: CardNode, resumed: Run | None, roots: Sequence[CardNode], *, root: Path, base_branch: str,
        branch_prefix: str, accepted: CardNode | None, branches: Mapping[str, str] | None,
    ) -> tuple[Census, list[list[PlannedStory]], list[dict[str, str]], list[str], tuple[str, ...]]:
        story_id = None if resumed is None else resumed.config.story_id
        if resumed is None or story_id is None:
            planned, recorded = _built(tree, resumed)
            dropped: tuple[str, ...] = ()
            if recorded is not None:
                planned, recorded, dropped = self._without_lost(root, tree, planned, recorded)
            touched: frozenset[str] | None = None
            if recorded is not None and accepted is not None:
                judged = judged_stories(flatten_milestone(accepted), flatten_milestone(tree), recorded)
                planned, touched = closed_again(planned, tree, accepted, judged.gained), judged.touched
            known = self._stories.not_built_again(root, planned, branches, branch_prefix=branch_prefix) if branches else {}
            plan = flatten_milestone(planned, None if recorded is None else planned_branches(planned, recorded, known))
            levels = plan_levels(plan.stories, branch_prefix=branch_prefix, base_branch=base_branch)
            assert_card_shape(planned)
            assert_no_open_outside_blockers(roots, planned, plan.stories)
            warnings: tuple[str, ...] = ()
            if resumed is not None and recorded is not None:
                outside = _outside(roots, tree)
                problems = built_work_problems(plan, resumed, outside)
                cuts = [] if problems else foreign_cuts(plan, resumed, outside)
                gone = self._stories.gone(root, [cut.branch for cut in cuts])
                cuts = [cut for cut in cuts if cut.branch not in gone]
                problems.extend(foreign_cut_text(cut) for cut in cuts)
                if branches is None and not cuts:
                    problems.extend(built_again_problems(plan, resumed))
                if problems:
                    raise CardShapeError("built work: " + "; ".join(problems))
                warnings = (*dropped, *self._stack_warnings(root, plan, recorded, touched, branch_prefix=branch_prefix))
            tips = story_tips(plan.stories, branch_prefix=branch_prefix, base_branch=base_branch)
            return plan, levels, tips, milestone_claims(tree.id, plan.stories, branch_prefix), warnings
        story_card = next((card for card in tree.children if card.id == story_id), None)
        if story_card is None:
            raise NotResumableError(
                f"run {resumed.id!r} runs story {story_id}, and milestone {tree.id} has no story card with that id"
            )
        plan, levels, tips, keys = self._stories.story_plan(
            tree, story_card, roots, root=root, base_branch=base_branch, branch_prefix=branch_prefix,
        )
        return plan, levels, tips, keys, ()

    def _without_lost(
        self, root: Path, tree: CardNode, planned: CardNode, recorded: RecordedWork,
    ) -> tuple[CardNode, RecordedWork, tuple[str, ...]]:
        statuses = {card.id: card.status.lower() for story in tree.children for card in story.children}
        texts: list[str] = []
        while last := last_kept(planned, tree, recorded):
            gone = self._stories.gone(root, list(last.values()))
            lost = {card: branch for card, branch in last.items() if branch in gone}
            if not lost:
                break
            texts.extend(
                f"card {card} is out of its story's stack: it is {statuses[card]}, and its branch {branch} does not exist; "
                "a card built on it may still hold its work"
                for card, branch in lost.items()
            )
            recorded = without_kept(recorded, lost)
            planned = built_tree(tree, recorded)
        return planned, recorded, tuple(texts)

    def _stack_warnings(
        self, root: Path, plan: Census, recorded: RecordedWork, touched: frozenset[str] | None, *, branch_prefix: str,
    ) -> tuple[str, ...]:
        strict = plan if touched is None else _stories_in(plan, touched, inside=True)
        links = links_to_check(strict, recorded)
        broken = self._stories.unlinked(root, links, branch_prefix=branch_prefix) or before_finished(strict)
        if broken:
            raise CardShapeError("stack: " + "; ".join(broken))
        if touched is None:
            return ()
        rest = _stories_in(plan, touched, inside=False)
        known = [*self._stories.unlinked(root, links_to_check(rest, recorded), branch_prefix=branch_prefix), *before_finished(rest)]
        return tuple(_KNOWN + text for text in known)


def _built(tree: CardNode, resumed: Run | None) -> tuple[CardNode, RecordedWork | None]:
    if resumed is None:
        return tree, None
    recorded = recorded_work(resumed, tree)
    return built_tree(tree, recorded), recorded


def _stories_in(census: Census, ids: frozenset[str], *, inside: bool) -> Census:
    return Census(census.milestone_title, [story for story in census.stories if (story.id in ids) is inside])


def _outside(roots: Sequence[CardNode], tree: CardNode) -> set[str]:
    return set(_ids([root for root in roots if root.id != tree.id]))


def _ids(cards: Sequence[CardNode]) -> Iterator[str]:
    for card in cards:
        if not is_out_of_play(card.status):
            yield card.id
        yield from _ids(card.children)
