from collections.abc import Sequence

from tests.fakes.fake_board_port import FakeBoardPort
from tests.modules.runs.builders import a_plan_id
from unlit.modules.runs.application.logic.card_status import is_finished
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.domain.census import SubtaskPlan

PREFIX = "m3"
MILESTONE = a_plan_id(900)
MILESTONE_TITLE = "Milestone 3: orchestration"


def seed_milestone(board: FakeBoardPort, n: int = 900, title: str = MILESTONE_TITLE) -> str:
    return board.add_card(title, card_id=a_plan_id(n))


def seed_story(
    board: FakeBoardPort,
    milestone: str,
    n: int,
    *,
    subtasks: int = 1,
    status: str = "todo",
    subtask_status: str | None = None,
    blocked_by: Sequence[str] = (),
) -> tuple[str, list[str]]:
    if subtask_status is None:
        subtask_status = "done" if is_finished(status) else "todo"
    story = board.add_card(f"Story {n}", parent_id=milestone, card_id=a_plan_id(n), status=status, blocked_by=blocked_by)
    chain: list[str] = []
    for k in range(1, subtasks + 1):
        chain.append(board.add_card(
            f"Story {n} subtask {k}", parent_id=story, card_id=a_plan_id(10 * n + k), status=subtask_status,
            blocked_by=chain[-1:],
        ))
    return story, chain


def seed_board_milestone(
    board: FakeBoardPort, n: int, story: int, *, blocked_by: Sequence[int] = (), status: str = "todo",
) -> str:
    milestone = board.add_card(
        f"Milestone {n}", card_id=a_plan_id(n), status=status, blocked_by=[a_plan_id(each) for each in blocked_by],
    )
    seed_story(board, milestone, story, subtasks=1, status="done" if is_finished(status) else "todo")
    return milestone


def board_prefix(n: int) -> str:
    return f"p{n:08x}"


def board_tip(board: FakeBoardPort, n: int, story: int) -> str:
    card = board.cards[a_plan_id(10 * story + 1)]
    return subtask_branch(board_prefix(n), SubtaskPlan(card.id, card.title, card.status))


def branch_of(board: FakeBoardPort, card_id: str) -> str:
    card = board.cards[card_id]
    return subtask_branch(PREFIX, SubtaskPlan(card.id, card.title, card.status))
