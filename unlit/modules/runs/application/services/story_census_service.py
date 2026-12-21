from collections.abc import Sequence
from pathlib import Path

from unlit.modules.runs.application.logic.assert_card_shape import assert_card_shape
from unlit.modules.runs.application.logic.assert_no_blocker_cycles import assert_no_blocker_cycles
from unlit.modules.runs.application.logic.claim_keys import story_claims
from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
from unlit.modules.runs.application.logic.outside_blockers import assert_no_open_outside_blockers
from unlit.modules.runs.application.logic.plan_levels import plan_levels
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
    whether a done blocker's tip is a local branch, and it writes nothing."""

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

    def story_plan(
        self, tree: CardNode, story: CardNode, roots: Sequence[CardNode], *, root: Path, base_branch: str,
        branch_prefix: str,
    ) -> tuple[Census, list[list[PlannedStory]], list[dict[str, str]], list[str]]:
        """A story run's `(plan, levels, tips, keys)`, cut from its milestone's `tree`; `story` is a child of `tree`
        and `roots` the board's root cards.

        `plan` is `story_census` and raises what it raises. `levels` are the plan's pending waves, none for a story
        with nothing to run; `tips` name `story` alone; `keys` are the story run's claim keys, never the integration
        branch and never the milestone card. A story the census dropped plans nothing and claims only its story card.
        """
        plan = self.story_census(tree, story, roots, root=root, branch_prefix=branch_prefix)
        selected = plan.stories[-1] if plan.stories else StoryPlan(story.id, story.title, story.status, [], [])
        levels = plan_levels(plan.stories, branch_prefix=branch_prefix, base_branch=base_branch)
        tips = [
            tip for tip in story_tips(plan.stories, branch_prefix=branch_prefix, base_branch=base_branch)
            if tip["story"] == selected.id
        ]
        return plan, levels, tips, story_claims(selected, branch_prefix)
