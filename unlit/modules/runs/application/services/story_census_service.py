from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

from unlit.modules.runs.application.logic.assert_card_shape import assert_card_shape
from unlit.modules.runs.application.logic.assert_no_blocker_cycles import assert_no_blocker_cycles
from unlit.modules.runs.application.logic.claim_keys import story_claims
from unlit.modules.runs.application.logic.cut_ref import cut_ref, origin_of
from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
from unlit.modules.runs.application.logic.outside_blockers import assert_no_open_outside_blockers
from unlit.modules.runs.application.logic.plan_levels import plan_levels
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.story_blockers import (
    blocker_tips,
    restricted_stories,
    unlanded_stale_blockers,
)
from unlit.modules.runs.application.logic.story_tips import story_tips
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.domain.census import Census, StoryPlan
from unlit.modules.runs.domain.published import CardNode
from unlit.modules.runs.domain.supervisor_plan import PlannedStory


class StoryCensusService:
    """Cuts a milestone's census to one story and the done blockers it stacks on; through `WorkflowSteps` it asks only
    whether a done blocker's tip is a local branch and whether the ref a story is cut from already holds it, and it
    writes nothing."""

    def __init__(self, steps: WorkflowSteps) -> None:
        self._steps = steps

    def story_census(
        self, tree: CardNode, story: CardNode, roots: Sequence[CardNode], *, root: Path, branch_prefix: str,
    ) -> Census:
        """A story run's census: `tree`'s, cut to `story`, a child of `tree`, and the done blockers it stacks on.

        `tree`'s census is taken whole first: `CensusOrderError` for a sibling cycle, `DependencyCycleError` for a
        blocker cycle anywhere in it, even one `story` is not part of. Then `CardShapeError`, with `assert_card_shape`'s
        text, when `story` alone has a shape a run would plan wrongly, a misshapen sibling being no refusal. A `story`
        the census dropped (out of play) gives no stories and asks no git. An open blocker is `StoryBlockedError` before
        any git: one of `tree` first (`blocker_tips`; a stale one counts as done), then one outside it among `roots`,
        the board's root cards, as `assert_no_open_outside_blockers` judges it. Then each done or stale blocker's tip is
        looked up once, in order, as `refs/heads/<tip>` in the repository at `root`, so only a local branch counts, and
        a `WorkflowStepError` of the lookup propagates. A stale blocker whose tip is not local is `StoryBlockedError`
        (`unlanded_stale_blockers`); a `done` one whose tip is not local is dropped. The stories are the kept blockers,
        each with no `blocked_by`, then `story` blocked by them.
        """
        full = flatten_milestone(tree)
        assert_no_blocker_cycles(full.stories)
        assert_card_shape(tree, only=story.id)
        selected = next((each for each in full.stories if each.id == story.id), None)
        if selected is None:
            return Census(full.milestone_title, [])
        tips = blocker_tips(full.stories, selected, branch_prefix=branch_prefix)
        assert_no_open_outside_blockers(roots, tree, [selected])
        local = {tip for tip in dict.fromkeys(tips) if self._steps.ref_exists(root, f"refs/heads/{tip}")}
        unlanded_stale_blockers(full.stories, selected, branch_prefix=branch_prefix, local_tips=local)
        return Census(
            full.milestone_title,
            restricted_stories(full.stories, selected, branch_prefix=branch_prefix, local_tips=local),
        )

    def without_landed(self, census: Census, *, root: Path, base_branch: str, branch_prefix: str) -> Census:
        """`census`, a `story_census`, less each blocker whose work the ref a story is cut from already holds.

        With no blocker it is `census` and asks no git. Otherwise `origin/<base_branch>` is looked up once (a
        `WorkflowStepError` of it propagates), and the cut is that ref when it resolves, else `base_branch`. Then each
        blocker's tip is asked once, in order, whether it is an ancestor of the cut (`merge-base --is-ancestor`): one
        that is is dropped, and a check git cannot answer keeps the blocker. The story keeps its place, last, blocked by
        the blockers left. The refs are judged as they are when this runs, and nothing is fetched. Only a true merge
        counts: a blocker whose work reached the cut by squash or rebase is kept.
        """
        if len(census.stories) < 2:
            return census
        blockers, selected = census.stories[:-1], census.stories[-1]
        cut = cut_ref(base_branch, fetched=self._steps.ref_exists(root, origin_of(base_branch)))
        kept = [
            blocker for blocker in blockers
            if self._steps.run_git(
                root, ("merge-base", "--is-ancestor", f"refs/heads/{subtask_branch(branch_prefix, blocker.subtasks[-1])}", cut),
            ) is None
        ]
        ids = {blocker.id for blocker in kept}
        story = replace(selected, blocked_by=[each for each in selected.blocked_by if each in ids])
        return Census(census.milestone_title, [*kept, story])

    def story_keys(self, story: CardNode, census: Census, *, branch_prefix: str) -> list[str]:
        """The claim keys of the story run of `story` whose `story_census` is `census`, never the integration branch
        and never the milestone card; a story the census dropped claims only its story card. Dropping blockers never
        changes them."""
        return story_claims(self._selected(story, census), branch_prefix)

    def story_plan(
        self, tree: CardNode, story: CardNode, roots: Sequence[CardNode], *, root: Path, base_branch: str,
        branch_prefix: str, census: Census | None = None,
    ) -> tuple[Census, list[list[PlannedStory]], list[dict[str, str]], list[str]]:
        """A story run's `(plan, levels, tips, keys)`, cut from its milestone's `tree`; `story` is a child of `tree`
        and `roots` the board's root cards.

        `plan` is `without_landed` of `census`, or of `story_census` when `census` is `None`, and raises what they
        raise. `levels` are the plan's pending waves, none for a story with nothing to run; `tips` name `story` alone;
        `keys` are `story_keys`, never the integration branch and never the milestone card. A story the census dropped
        plans nothing and claims only its story card. A fresh story run calls this after its own git refresh, so the
        judgment uses the refs its cut uses. A resumed story run calls it before the engine's refresh and keeps that
        judgment, so a later fetch cannot flip it while the story's first branch may already sit on the blocker's tip;
        a blocker merged on `origin` after the escalation and not fetched before the resume is therefore still stacked
        on.
        """
        found = self.story_census(tree, story, roots, root=root, branch_prefix=branch_prefix) if census is None else census
        plan = self.without_landed(found, root=root, base_branch=base_branch, branch_prefix=branch_prefix)
        selected = self._selected(story, plan)
        levels = plan_levels(plan.stories, branch_prefix=branch_prefix, base_branch=base_branch)
        tips = [
            tip for tip in story_tips(plan.stories, branch_prefix=branch_prefix, base_branch=base_branch)
            if tip["story"] == selected.id
        ]
        return plan, levels, tips, story_claims(selected, branch_prefix)

    def _selected(self, story: CardNode, census: Census) -> StoryPlan:
        return census.stories[-1] if census.stories else StoryPlan(story.id, story.title, story.status, [], [])
