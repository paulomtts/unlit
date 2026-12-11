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


def branch_of(board: FakeBoardPort, card_id: str) -> str:
    card = board.cards[card_id]
    return subtask_branch(PREFIX, SubtaskPlan(card.id, card.title, card.status))


def shape_refusal(milestone: str, title: str, *problems: str) -> str:
    return (
        f'card shape: milestone "{title}" ({milestone}) has {len(problems)} problem(s) — '
        + "; ".join(problems)
        + " — a run drives the subtasks of a story, in the one order their blocked_by edges give; fix the board and run again"
    )
