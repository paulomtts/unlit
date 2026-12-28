from collections.abc import Mapping, Sequence
from dataclasses import replace
from pathlib import Path

from unlit.modules.runs.application.logic.assert_card_shape import assert_card_shape
from unlit.modules.runs.application.logic.assert_no_blocker_cycles import assert_no_blocker_cycles
from unlit.modules.runs.application.logic.card_status import is_finished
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
from unlit.modules.runs.domain.census import Census, StackLink, StoryPlan, SubtaskPlan
from unlit.modules.runs.domain.published import CardNode
from unlit.modules.runs.domain.supervisor_plan import PlannedStory


class StoryCensusService:
    """Cuts a milestone's census to one story and the done blockers it stacks on; through `WorkflowSteps` it asks only
    whether a done blocker's tip is a local branch and whether the ref a story is cut from already holds it; for
    `unlinked` it also looks up whether a card's branch exists as `refs/remotes/origin/<branch>` or
    `refs/heads/<branch>` and whether it holds the branch of the nearest card before it whose branch exists. It writes
    nothing and fetches nothing."""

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

    def unlinked(self, root: Path, links: Sequence[StackLink], *, branch_prefix: str) -> list[str]:
        """One text per link of `links`, in order, whose finished card is no real link of its stack; `[]` when every
        link passes, and with no link no git runs.

        A branch exists when `refs/remotes/origin/<branch>` or `refs/heads/<branch>` does. A card whose branch does not
        exist fails when `link.needed`, with the text naming the card and its branch and saying to cancel the card, and
        passes otherwise. A card whose branch exists is read on `origin` when that ref exists, else locally. The card
        before is the first of `link.before` whose branch exists; with none the link passes. Otherwise the link passes
        when a ref of the card before, local or on `origin`, is an ancestor of the card's ref, and a check git cannot
        answer counts as not an ancestor. A link that fails has a text naming both branches and saying to merge the
        branch before or cancel the card. A `WorkflowStepError` of a ref lookup propagates, with no partial answer. Refs
        are judged as they are, and nothing is written or fetched.
        """
        texts: list[str] = []
        for each in links:
            text = self._unlinked_text(root, each, branch_prefix)
            if text is not None:
                texts.append(text)
        return texts

    def unheld(self, root: Path, plan: Census, begun: Mapping[str, str], *, branch_prefix: str) -> list[str]:
        """One text per open card of `plan` that `begun` names, not the first of its story, whose branch does not hold the
        branch of the card before it, in census order: it names both branches and says to cancel the card and add it again.

        Refs are found and compared as for `unlinked`. A card passes when its own branch, or the branch before, does not
        exist. A `WorkflowStepError` of a ref lookup propagates, and nothing is written or fetched.
        """
        texts: list[str] = []
        for story in plan.stories:
            for before, card in zip(story.subtasks, story.subtasks[1:]):
                if card.id not in begun or is_finished(card.status):
                    continue
                own = self._refs(root, card, branch_prefix)
                held = self._refs(root, before, branch_prefix) if own else []
                if held and not self._holds_any(root, held, own[-1]):
                    branch, base = subtask_branch(branch_prefix, card), subtask_branch(branch_prefix, before)
                    texts.append(
                        f"card {card.id}, which this run already started on branch {branch}, does not hold {base}, the branch "
                        f"of card {before.id} before it; cancel card {card.id} and add it again"
                    )
        return texts

    def _holds_any(self, root: Path, held: Sequence[str], ref: str) -> bool:
        return any(self._steps.run_git(root, ("merge-base", "--is-ancestor", each, ref)) is not None for each in held)

    def _refs(self, root: Path, card: SubtaskPlan, branch_prefix: str) -> list[str]:
        branch = subtask_branch(branch_prefix, card)
        refs = (f"refs/remotes/origin/{branch}", f"refs/heads/{branch}")
        return [ref for ref in refs if self._steps.ref_exists(root, ref)]

    def _unlinked_text(self, root: Path, link: StackLink, branch_prefix: str) -> str | None:
        branch = subtask_branch(branch_prefix, link.card)
        found = self._refs(root, link.card, branch_prefix)
        if not found:
            if not link.needed:
                return None
            return (
                f"card {link.card.id} is done, this run did not build it, and its branch {branch} does not exist; "
                "cancel the card to leave it out of the stack"
            )
        for earlier in link.before:
            held = self._refs(root, earlier, branch_prefix)
            if held:
                break
        else:
            return None
        if self._holds_any(root, held, found[0]):
            return None
        before = subtask_branch(branch_prefix, earlier)
        return (
            f"branch {branch} of done card {link.card.id}, which this run did not build, does not hold {before}, "
            f"the branch of the card before it; merge {before} into {branch}, or cancel card {link.card.id}"
        )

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
