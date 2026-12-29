"""Integration: one card of the board of an absolute repository with its descendants nested, read through the
controller and answered as a result."""

from pathlib import Path
from uuid import UUID

import pytest

from tests.fakes.edges import NOW, SANDBOX
from tests.modules.workflow.application.wired import REPO, wired
from unlit.modules.workflow.contract import BoardRefused, Card, CardNode, CardTreeRead, ReadCardTree, StepRefused

MILESTONE, STORY, FIRST, SECOND, OTHER, ABSENT = (str(UUID(int=number)) for number in range(301, 307))
CARDS = (
    Card(id=MILESTONE, title="Milestone", status="in_progress"),
    Card(id=STORY, title="Story", status="in_progress", parent_id=MILESTONE),
    Card(id=FIRST, title="First", status="todo", parent_id=STORY),
    Card(id=SECOND, title="Second", status="todo", parent_id=STORY, blocked_by=[FIRST]),
    Card(id=OTHER, title="Other", status="todo"),
)
STAMPS = {"created_at": NOW.isoformat(), "written_at": NOW.isoformat()}
FIRST_NODE = CardNode(id=FIRST, title="First", status="todo", **STAMPS)
SECOND_NODE = CardNode(id=SECOND, title="Second", status="blocked", blocked_by=[FIRST], **STAMPS)
STORY_NODE = CardNode(
    id=STORY, title="Story", status="in_progress", children=[FIRST_NODE, SECOND_NODE], **STAMPS
)
MILESTONE_NODE = CardNode(
    id=MILESTONE, title="Milestone", status="in_progress", children=[STORY_NODE], **STAMPS
)
ELSEWHERE = SANDBOX / "elsewhere"


@pytest.mark.parametrize("given, when, then", [
    pytest.param(CARDS, ReadCardTree(REPO, MILESTONE), CardTreeRead(MILESTONE_NODE),
                 id="a tree is read nested over three levels, derived statuses included"),
    pytest.param(CARDS, ReadCardTree(REPO, STORY), CardTreeRead(STORY_NODE),
                 id="a subtree is read from a card below the top"),
    pytest.param(CARDS, ReadCardTree(REPO, SECOND), CardTreeRead(SECOND_NODE),
                 id="a leaf is read with no children, its derived status included"),
    pytest.param(CARDS, ReadCardTree(str(REPO), MILESTONE), CardTreeRead(MILESTONE_NODE),
                 id="an absolute repo given as text is read too"),
    pytest.param(CARDS, ReadCardTree(REPO, ABSENT), BoardRefused(f"no card with id {ABSENT}", "CardNotFoundError"),
                 id="an unknown card is refused with the board's message and type"),
    pytest.param(CARDS, ReadCardTree(ELSEWHERE, MILESTONE),
                 BoardRefused(f"no registered project at or above {ELSEWHERE}; run `unlit init` there", "ProjectNotFoundError"),
                 id="a folder with no project is refused"),
    pytest.param(CARDS, ReadCardTree(Path("repo"), MILESTONE),
                 StepRefused("read_card_tree needs an absolute path for repo, got PosixPath('repo')"),
                 id="a relative repo is refused before the board"),
    pytest.param(CARDS, ReadCardTree("  ", MILESTONE),
                 StepRefused("read_card_tree needs an absolute path for repo, got '  '"),
                 id="a blank repo is refused before the board"),
])
def test_read_card_tree(given, when, then):
    w = wired(cards=given)

    assert w.workflow.read_card_tree(when) == then
