"""Unit: `WorkflowRunsBoard` answers `RunsBoard`'s card reads over `workflow`'s controller, one command per call:
`roots` sends `ReadBoardRoots`, `tree` sends `ReadCardTree` and `show` sends `ReadCard`, each with the repository as given
and the card id as given. A read answers `runs`' own `CardNode` or `Card` with every field and every descendant at its
depth, the roots in the order given and `[]` for a board with none. A `BoardRefused` raises `BoardError` with the board's
message and its `error_type` (`None` kept `None`); a `StepRefused` raises `BoardError` with the workflow's message and no
`error_type`; `str(error)` is the message. A call with no repository sends `Path("")` and is refused."""
from collections.abc import Callable
from pathlib import Path

import pytest

from unlit.modules.runs.adapters.workflow_runs_board import WorkflowRunsBoard
from unlit.modules.runs.domain.errors import BoardError
from unlit.modules.runs.domain.published import Card, CardNode
from unlit.modules.workflow.contract import (
    BoardRefused,
    BoardRootsRead,
    CardRead,
    CardTreeRead,
    ReadBoardRoots,
    ReadCard,
    ReadCardTree,
    StepRefused,
)
from unlit.modules.workflow.contract import Card as WorkflowCard
from unlit.modules.workflow.contract import CardNode as WorkflowNode

REPO = Path("/w/repo")
CREATED = "2026-12-27T10:00:00+00:00"

_Answer = BoardRootsRead | CardTreeRead | CardRead | BoardRefused | StepRefused
_Command = ReadBoardRoots | ReadCardTree | ReadCard


class _StubWorkflow:
    """Answers every read with `answer`; keeps each command sent, in order."""

    def __init__(self, answer: _Answer) -> None:
        self.answer = answer
        self.sent: list[_Command] = []

    def read_board_roots(self, cmd: ReadBoardRoots) -> _Answer:
        self.sent.append(cmd)
        return self.answer

    def read_card_tree(self, cmd: ReadCardTree) -> _Answer:
        self.sent.append(cmd)
        return self.answer

    def read_card(self, cmd: ReadCard) -> _Answer:
        self.sent.append(cmd)
        return self.answer


def _assert_all_runs_nodes(node: CardNode) -> None:
    assert isinstance(node, CardNode)
    for child in node.children:
        _assert_all_runs_nodes(child)


def test_roots_answers_every_root_with_its_whole_subtree():
    grandchild = WorkflowNode(id="s1", title="Subtask", status="todo", description="do it", blocked_by=["s0"],
                              created_at=CREATED)
    child = WorkflowNode(id="t1", title="Story", status="doing", children=[grandchild])
    first = WorkflowNode(id="m1", title="Milestone one", status="doing", description="the first", created_at=CREATED,
                         children=[child])
    second = WorkflowNode(id="m2", title="Milestone two", status="todo")
    stub = _StubWorkflow(BoardRootsRead((first, second)))

    answer = WorkflowRunsBoard(stub).roots(repo_dir=REPO)

    expected = [
        CardNode(id="m1", title="Milestone one", status="doing", description="the first", created_at=CREATED, children=[
            CardNode(id="t1", title="Story", status="doing", children=[
                CardNode(id="s1", title="Subtask", status="todo", description="do it", blocked_by=["s0"], created_at=CREATED),
            ]),
        ]),
        CardNode(id="m2", title="Milestone two", status="todo"),
    ]
    assert answer == expected
    assert isinstance(answer, list)
    for each in answer:
        _assert_all_runs_nodes(each)
    assert stub.sent == [ReadBoardRoots(REPO)]


def test_roots_of_an_empty_board_is_an_empty_list():
    stub = _StubWorkflow(BoardRootsRead(()))

    answer = WorkflowRunsBoard(stub).roots(repo_dir=REPO)

    assert answer == []
    assert isinstance(answer, list)
    assert stub.sent == [ReadBoardRoots(REPO)]


def test_roots_board_refused_raises_board_error_with_its_kind():
    stub = _StubWorkflow(BoardRefused("no project registered for /w/repo", "ProjectNotFound"))

    with pytest.raises(BoardError) as raised:
        WorkflowRunsBoard(stub).roots(repo_dir=REPO)

    assert raised.value.message == "no project registered for /w/repo"
    assert raised.value.error_type == "ProjectNotFound"
    assert str(raised.value) == "no project registered for /w/repo"
    assert stub.sent == [ReadBoardRoots(REPO)]


def test_roots_step_refused_raises_board_error_without_a_kind():
    message = "read_board_roots needs an absolute path for repo, got PosixPath('w')"
    stub = _StubWorkflow(StepRefused(message))

    with pytest.raises(BoardError) as raised:
        WorkflowRunsBoard(stub).roots(repo_dir=REPO)

    assert raised.value.message == message
    assert raised.value.error_type is None
    assert str(raised.value) == message
    assert stub.sent == [ReadBoardRoots(REPO)]


def test_tree_answers_the_node_with_its_subtree():
    node = WorkflowNode(id="m1", title="Milestone", status="doing", blocked_by=["m0"], children=[
        WorkflowNode(id="t1", title="Story", status="todo", description="a story", created_at=CREATED),
    ])
    stub = _StubWorkflow(CardTreeRead(node))

    answer = WorkflowRunsBoard(stub).tree("m1", repo_dir=REPO)

    assert answer == CardNode(id="m1", title="Milestone", status="doing", blocked_by=["m0"], children=[
        CardNode(id="t1", title="Story", status="todo", description="a story", created_at=CREATED),
    ])
    _assert_all_runs_nodes(answer)
    assert stub.sent == [ReadCardTree(REPO, "m1")]


def test_tree_board_refused_without_a_kind_keeps_none():
    stub = _StubWorkflow(BoardRefused("card not found: zz", None))

    with pytest.raises(BoardError) as raised:
        WorkflowRunsBoard(stub).tree("zz", repo_dir=REPO)

    assert raised.value.message == "card not found: zz"
    assert raised.value.error_type is None
    assert str(raised.value) == "card not found: zz"
    assert stub.sent == [ReadCardTree(REPO, "zz")]


def test_tree_step_refused_raises_board_error_without_a_kind():
    message = "read_card_tree needs an absolute path for repo, got PosixPath('w')"
    stub = _StubWorkflow(StepRefused(message))

    with pytest.raises(BoardError) as raised:
        WorkflowRunsBoard(stub).tree("m1", repo_dir=REPO)

    assert raised.value.message == message
    assert raised.value.error_type is None
    assert str(raised.value) == message
    assert stub.sent == [ReadCardTree(REPO, "m1")]


def test_show_answers_the_card_with_every_field():
    card = WorkflowCard(id="c1", title="A card", status="blocked", parent_id="t1", description="the card",
                        blocked_by=["c0", "c9"], created_at=CREATED)
    stub = _StubWorkflow(CardRead(card))

    answer = WorkflowRunsBoard(stub).show("c1", repo_dir=REPO)

    assert answer == Card(id="c1", title="A card", status="blocked", parent_id="t1", description="the card",
                          blocked_by=["c0", "c9"], created_at=CREATED)
    assert isinstance(answer, Card)
    assert stub.sent == [ReadCard(REPO, "c1")]


def test_show_board_refused_raises_board_error_with_its_kind():
    stub = _StubWorkflow(BoardRefused("card not found: c1", "CardNotFound"))

    with pytest.raises(BoardError) as raised:
        WorkflowRunsBoard(stub).show("c1", repo_dir=REPO)

    assert raised.value.message == "card not found: c1"
    assert raised.value.error_type == "CardNotFound"
    assert str(raised.value) == "card not found: c1"
    assert stub.sent == [ReadCard(REPO, "c1")]


def test_show_step_refused_raises_board_error_without_a_kind():
    message = "read_card needs an absolute path for repo, got PosixPath('w')"
    stub = _StubWorkflow(StepRefused(message))

    with pytest.raises(BoardError) as raised:
        WorkflowRunsBoard(stub).show("c1", repo_dir=REPO)

    assert raised.value.message == message
    assert raised.value.error_type is None
    assert str(raised.value) == message
    assert stub.sent == [ReadCard(REPO, "c1")]


@pytest.mark.parametrize("use_case, read, command", [
    ("read_board_roots", lambda board: board.roots(), ReadBoardRoots(Path(""))),
    ("read_card_tree", lambda board: board.tree("m1"), ReadCardTree(Path(""), "m1")),
    ("read_card", lambda board: board.show("c1"), ReadCard(Path(""), "c1")),
])
def test_a_call_with_no_repository_is_refused(use_case: str, read: Callable[[WorkflowRunsBoard], object], command: _Command):
    message = f"{use_case} needs an absolute path for repo, got PosixPath('.')"
    stub = _StubWorkflow(StepRefused(message))

    with pytest.raises(BoardError) as raised:
        read(WorkflowRunsBoard(stub))

    assert raised.value.message == message
    assert raised.value.error_type is None
    assert stub.sent == [command]
    assert stub.sent[0].repo == Path("")
