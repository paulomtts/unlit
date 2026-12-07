from collections.abc import Sequence

from unlit.modules.runs.application.logic.integration_order import integration_branch
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.domain.census import StoryPlan


def card_claim(card_id: str) -> str:
    """The claim key that says a run is driving the card `card_id`: `card:<card_id>`."""
    return f"card:{card_id}"


def branch_claim(branch: str) -> str:
    """The claim key that says a run owns the git branch `branch`: `branch:<branch>`."""
    return f"branch:{branch}"


def milestone_claims(milestone_id: str, stories: Sequence[StoryPlan], branch_prefix: str) -> list[str]:
    """The keys a milestone run claims: the milestone card, then the card of every remaining subtask of each story in
    the order given (a done subtask, a closed story and a subtask-less story add none), then the integration branch
    `<branch_prefix>-integrate`. A key already listed is not repeated; its first occurrence keeps its place."""
    keys = [card_claim(milestone_id)]
    keys.extend(card_claim(subtask.id) for story in stories for subtask in remaining_subtasks(story))
    keys.append(branch_claim(integration_branch(branch_prefix)))
    return list(dict.fromkeys(keys))


def story_claims(milestone_id: str, story: StoryPlan, branch_prefix: str) -> list[str]:
    """The keys a story run claims: the milestone card, the story card, the card of each remaining subtask, then each
    of those subtasks' branches, in census order; never the integration branch. A closed story, or one with no
    remaining subtask, claims the milestone and story cards only. A key already listed is not repeated; its first
    occurrence keeps its place."""
    remaining = remaining_subtasks(story)
    keys = [card_claim(milestone_id), card_claim(story.id)]
    keys.extend(card_claim(subtask.id) for subtask in remaining)
    keys.extend(branch_claim(subtask_branch(branch_prefix, subtask)) for subtask in remaining)
    return list(dict.fromkeys(keys))
