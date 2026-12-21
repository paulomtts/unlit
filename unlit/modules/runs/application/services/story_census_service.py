from pathlib import Path

from unlit.modules.runs.application.logic.assert_card_shape import assert_card_shape
from unlit.modules.runs.application.logic.assert_no_blocker_cycles import assert_no_blocker_cycles
from unlit.modules.runs.application.logic.claim_keys import story_claims
from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
from unlit.modules.runs.application.logic.plan_levels import plan_levels
from unlit.modules.runs.application.logic.story_blockers import blocker_tips, restricted_stories
from unlit.modules.runs.application.logic.story_tips import story_tips
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.domain.census import Census, StoryPlan
from unlit.modules.runs.domain.published import CardNode
from unlit.modules.runs.domain.supervisor_plan import PlannedStory


class StoryCensusService:
    """Cuts a milestone's census to one story and the done blockers it stacks on; through `WorkflowSteps` it asks only
    whether a done blocker's tip is a local branch and whether the base branch already holds it, and it writes nothing."""

    def __init__(self, steps: WorkflowSteps) -> None:
        self._steps = steps

    def story_census(self, tree: CardNode, story: CardNode, *, root: Path, base_branch: str, branch_prefix: str) -> Census:
        """A story run's census: `tree`'s, cut to `story`, a child of `tree`, and the done blockers it stacks on.

        `tree`'s census is taken whole first: `CensusOrderError` for a sibling cycle, `DependencyCycleError` for a
        blocker cycle anywhere in it, even one `story` is not part of. Then `CardShapeError`, with `assert_card_shape`'s
        text, when `story` alone has a shape a run would plan wrongly, a misshapen sibling being no refusal. A `story`
        the census dropped (out of play) gives no stories and asks no git. An open blocker is `StoryBlockedError` before
        any git. Then each done blocker's tip is looked up once, in order, as `refs/heads/<tip>` in the repository at
        `root`, so only a local branch counts; a blocker whose tip is not local is dropped, and a `WorkflowStepError` of
        the lookup propagates. When any tip is local, the ref a story is cut from is looked up once:
        `refs/remotes/origin/<base_branch>` when it resolves, else `base_branch`, a `WorkflowStepError` of that lookup
        propagating. Then each local tip is asked once, in the same order, whether it is an ancestor of that ref
        (`merge-base --is-ancestor`); one that is is dropped too, since the cut already holds its work, and a check git
        cannot answer keeps the blocker. The stories are the kept blockers, each with no `blocked_by`,
        then `story` blocked by them.
        """
        full = flatten_milestone(tree)
        assert_no_blocker_cycles(full.stories)
        assert_card_shape(tree, only=story.id)
        selected = next((each for each in full.stories if each.id == story.id), None)
        if selected is None:
            return Census(full.milestone_title, [])
        tips = blocker_tips(full.stories, selected, branch_prefix=branch_prefix)
        local = [tip for tip in dict.fromkeys(tips) if self._steps.ref_exists(root, f"refs/heads/{tip}")]
        cut = self._cut_ref(root, base_branch) if local else base_branch
        unmerged = {
            tip for tip in local
            if self._steps.run_git(root, ("merge-base", "--is-ancestor", f"refs/heads/{tip}", cut)) is None
        }
        return Census(
            full.milestone_title,
            restricted_stories(full.stories, selected, branch_prefix=branch_prefix, local_tips=unmerged),
        )

    def _cut_ref(self, root: Path, base_branch: str) -> str:
        remote = f"refs/remotes/origin/{base_branch}"
        return remote if self._steps.ref_exists(root, remote) else base_branch

    def story_plan(
        self, tree: CardNode, story: CardNode, *, root: Path, base_branch: str, branch_prefix: str,
    ) -> tuple[Census, list[list[PlannedStory]], list[dict[str, str]], list[str]]:
        """A story run's `(plan, levels, tips, keys)`, cut from its milestone's `tree`; `story` is a child of `tree`.

        `plan` is `story_census` and raises what it raises. `levels` are the plan's pending waves, none for a story
        with nothing to run; `tips` name `story` alone; `keys` are the story run's claim keys, never the integration
        branch. A story the census dropped plans nothing and claims only the milestone and story cards.
        """
        plan = self.story_census(tree, story, root=root, base_branch=base_branch, branch_prefix=branch_prefix)
        selected = plan.stories[-1] if plan.stories else StoryPlan(story.id, story.title, story.status, [], [])
        levels = plan_levels(plan.stories, branch_prefix=branch_prefix, base_branch=base_branch)
        tips = [
            tip for tip in story_tips(plan.stories, branch_prefix=branch_prefix, base_branch=base_branch)
            if tip["story"] == selected.id
        ]
        return plan, levels, tips, story_claims(tree.id, selected, branch_prefix)
