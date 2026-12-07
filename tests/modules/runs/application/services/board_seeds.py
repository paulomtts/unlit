from collections.abc import Sequence

import pytest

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


SHAPES = [
    pytest.param("unchained", id="two subtasks with no edge between them"),
    pytest.param("no subtask", id="an open story with no subtask"),
    pytest.param("deep card", id="an open card below a subtask"),
]


def shape_problem(n: int, shape: str) -> str:
    story = a_plan_id(n)
    first = a_plan_id(10 * n + 1)
    if shape == "no subtask":
        return f'story "Story {n}" ({story}) has no subtask'
    if shape == "unchained":
        return (
            f'subtask "Story {n} subtask 2" ({a_plan_id(10 * n + 2)}) of story "Story {n}" ({story}) '
            f'is not blocked by "Story {n} subtask 1" ({first}), the subtask before it'
        )
    return f'card "Story {n} deep card" ({a_plan_id(1000 * n + 999)}) sits under subtask "Story {n} subtask 1" ({first})'


def seed_misshapen_story(
    board: FakeBoardPort, milestone: str, n: int, shape: str, *, blocked_by: Sequence[str] = (),
) -> str:
    if shape == "no subtask":
        story, _chain = seed_story(board, milestone, n, subtasks=0, blocked_by=blocked_by)
        return story
    story, (first,) = seed_story(board, milestone, n, blocked_by=blocked_by)
    if shape == "unchained":
        board.add_card(f"Story {n} subtask 2", parent_id=story, card_id=a_plan_id(10 * n + 2))
    else:
        board.add_card(f"Story {n} deep card", parent_id=first, card_id=a_plan_id(1000 * n + 999))
    return story


def shape_refusal(milestone: str, title: str, *problems: str) -> str:
    return (
        f'card shape: milestone "{title}" ({milestone}) has {len(problems)} problem(s) — '
        + "; ".join(problems)
        + " — a run drives the subtasks of a story, in the one order their blocked_by edges give; fix the board and run again"
    )


def seed_misshapen_board_milestone(
    board: FakeBoardPort, n: int, story: int, shape: str, *, blocked_by: Sequence[int] = (),
) -> str:
    milestone = board.add_card(f"Milestone {n}", card_id=a_plan_id(n), blocked_by=[a_plan_id(each) for each in blocked_by])
    seed_misshapen_story(board, milestone, story, shape)
    return milestone
