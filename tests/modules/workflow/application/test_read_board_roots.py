"""Integration: every top-level card of the board of an absolute repository, each with its descendants nested, read
through the controller and answered as a result."""

from contextlib import chdir
from functools import partial
from pathlib import Path
from uuid import UUID

import pytest
from typer.testing import CliRunner

from tests.fakes.edges import NOW
from tests.modules.workflow.application.wired import REPO, Wired, wired
from unlit.modules.workflow.contract import BoardRefused, BoardRootsRead, Card, CardNode, ReadBoardRoots, StepRefused

ROOT_A, ROOT_B, CHILD, GRANDCHILD = (str(UUID(int=number)) for number in range(401, 405))
CARDS = (
    Card(id=ROOT_A, title="Root A", status="in_progress"),
    Card(id=ROOT_B, title="Root B", status="todo"),
    Card(id=CHILD, title="Child", status="todo", parent_id=ROOT_A),
    Card(id=GRANDCHILD, title="Grandchild", status="todo", parent_id=CHILD),
)
GRANDCHILD_NODE = CardNode(id=GRANDCHILD, title="Grandchild", status="todo", created_at=NOW.isoformat())
CHILD_NODE = CardNode(id=CHILD, title="Child", status="todo", created_at=NOW.isoformat(), children=[GRANDCHILD_NODE])
ROOT_A_NODE = CardNode(id=ROOT_A, title="Root A", status="in_progress", created_at=NOW.isoformat(), children=[CHILD_NODE])
ROOT_B_NODE = CardNode(id=ROOT_B, title="Root B", status="todo", created_at=NOW.isoformat())
BOARDED = partial(wired, cards=CARDS)


def project_with_no_cards() -> Wired:
    w = wired()
    with chdir(REPO):
        result = CliRunner().invoke(w.app.cli, ["init"], obj=w.app)
    assert result.exit_code == 0, result.stdout
    return w


@pytest.mark.parametrize("given, when, then", [
    pytest.param(BOARDED, ReadBoardRoots(REPO), BoardRootsRead((ROOT_A_NODE, ROOT_B_NODE)),
                 id="every root is read with its subtree, in the board's order"),
    pytest.param(BOARDED, ReadBoardRoots(str(REPO)), BoardRootsRead((ROOT_A_NODE, ROOT_B_NODE)),
                 id="an absolute repo given as text is read too"),
    pytest.param(project_with_no_cards, ReadBoardRoots(REPO), BoardRootsRead(()),
                 id="a board with a project and no cards has no roots"),
    pytest.param(wired, ReadBoardRoots(REPO),
                 BoardRefused(f"no registered project at or above {REPO}; run `unlit init` there", "ProjectNotFoundError"),
                 id="a folder with no registered project is refused"),
    pytest.param(BOARDED, ReadBoardRoots(Path("repo")),
                 StepRefused("read_board_roots needs an absolute path for repo, got PosixPath('repo')"),
                 id="a relative repo is refused before the board"),
    pytest.param(BOARDED, ReadBoardRoots(None),
                 StepRefused("read_board_roots needs an absolute path for repo, got None"),
                 id="a repo that is no path is refused before the board"),
])
def test_read_board_roots(given, when, then):
    w = given()

    assert w.workflow.read_board_roots(when) == then
