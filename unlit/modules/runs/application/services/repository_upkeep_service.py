from collections.abc import Sequence
from pathlib import Path

from unlit.modules.runs.application.logic.stale_story_anchors import stale_story_anchors
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.errors import CardStatusError


class RepositoryUpkeepService:
    """Keeps a run's repository and board current, through `WorkflowSteps`."""

    def __init__(self, steps: WorkflowSteps) -> None:
        self._steps = steps

    def refresh_git(self, root: Path) -> None:
        """Refresh the repository at `root`, an absolute path, once: fetch `origin` when it is one of its remotes, then
        prune its worktree records, under its git lock.

        A relative `root` raises `ValueError` and asks nothing. `RepositoryBusyError` and `WorkflowStepError` propagate
        unchanged.
        """
        if not root.is_absolute():
            raise ValueError(f"refresh_git needs an absolute root, got {root!r}")
        self._steps.refresh_repository(root)

    def reroll_stale_stories(self, stories: Sequence[StoryPlan], root: Path) -> list[str]:
        """Write `done` on each stale story's anchor subtask, in order, rolling it up to the story and its ancestors.

        A board failure on one story (`CardStatusError`) becomes the warning `could not re-roll stale story <story>
        through subtask <anchor>: <message>` and the next story is still re-rolled; any other exception propagates.
        Answers the warnings in story order, `[]` when none.
        """
        warnings: list[str] = []
        for story, anchor in stale_story_anchors(stories):
            try:
                self._steps.set_card_status(root, anchor.id, "done")
            except CardStatusError as error:
                warnings.append(f"could not re-roll stale story {story.id} through subtask {anchor.id}: {error}")
        return warnings

    def reopen_stories(self, story_ids: Sequence[str], root: Path) -> list[str]:
        """Write `in_progress` on the card of each story of `story_ids`, in order, rolling it up to the story's
        ancestors.

        A board failure on one story (`CardStatusError`) becomes the warning `could not open story <story> again:
        <message>` and the next story is still written; any other exception propagates, and the stories after it are
        not written. Answers the warnings in story order, `[]` when none; an empty `story_ids` writes nothing.
        """
        warnings: list[str] = []
        for story_id in story_ids:
            try:
                self._steps.set_card_status(root, story_id, "in_progress")
            except CardStatusError as error:
                warnings.append(f"could not open story {story_id} again: {error}")
        return warnings
