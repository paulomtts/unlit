from collections.abc import Mapping

from unlit.modules.runs.application.logic.card_status import is_out_of_play
from unlit.modules.runs.application.logic.order_siblings import order_siblings
from unlit.modules.runs.domain.census import Census, StoryPlan, SubtaskPlan
from unlit.modules.runs.domain.published import CardNode


def flatten_milestone(root: CardNode, branches: Mapping[str, str] | None = None) -> Census:
    """`root`'s live stories and each story's live subtasks, each list ordered by `order_siblings`.

    Out-of-play cards (`canceled`, `archived`, in any case) are dropped at any depth, together with every story
    `blocked_by` edge pointing at one of them; a story's other `blocked_by` ids are copied into a new list, ids outside
    the milestone included. A status of exactly `blocked` reads `todo`; every other status passes through unchanged. A
    root with no live story gives no stories. A cycle among the stories or among one story's subtasks raises
    `CensusOrderError`.

    A live subtask whose id is a key of `branches` carries that value as its `branch`; every other subtask carries
    `None`. Any other key (not on the board, out of play, a story, the root) is ignored. `branches` is only read.
    """
    recorded: Mapping[str, str] = {} if branches is None else branches
    out_of_play_ids: set[str] = set()

    def collect(card: CardNode) -> None:
        if is_out_of_play(card.status):
            out_of_play_ids.add(card.id)
        for child in card.children:
            collect(child)

    collect(root)

    def live(cards: list[CardNode]) -> list[CardNode]:
        return [card for card in cards if not is_out_of_play(card.status)]

    stories = [
        StoryPlan(
            id=story.id,
            title=story.title,
            status=_stored_status(story.status),
            blocked_by=[dep for dep in story.blocked_by if dep not in out_of_play_ids],
            subtasks=[
                SubtaskPlan(
                    id=subtask.id,
                    title=subtask.title,
                    status=_stored_status(subtask.status),
                    branch=recorded.get(subtask.id),
                )
                for subtask in order_siblings(live(story.children))
            ],
        )
        for story in order_siblings(live(root.children))
    ]
    return Census(milestone_title=root.title, stories=stories)


def _stored_status(status: str) -> str:
    return "todo" if status == "blocked" else status
