"""Unit: `WorkflowRunsBoard` answers `RunsBoard` over `workflow`'s controller, one command per call: `roots` sends
`ReadBoardRoots`, `tree` sends `ReadCardTree`, `show` sends `ReadCard`, `comment_add` sends `AddCardComment` and
`comment_list` sends `ListCardComments`, each with the repository, the card id, the body and the author as given (the
author `unlit` when none is given). A read answers `runs`' own `CardNode` or `Card` with every field and every descendant
at its depth, the roots in the order given and `[]` for a board with none; `comment_add` answers the new id unchanged and
`comment_list` answers `runs`' own `BoardComment`s in the order given, `[]` for a card with none. A `BoardRefused` raises
`BoardError` with the board's message and its `error_type` (`None` kept `None`); a `StepRefused` raises `BoardError` with
the workflow's message and no `error_type`; `str(error)` is the message. A call with no repository sends `Path("")` and is
refused. `write_lock` sends nothing when built and one `HoldBoardLock` when entered: a held lock is entered once, runs
the block and is left once, by an exception too, and that exception goes on as the very same object; a
`BoardLockRefused` raises `BoardLockError` with its kind and message, a `StepRefused` raises `BoardLockError` of kind
`ValueError`, never a `BoardError`, and the block does not run."""
from collections.abc import Callable
from contextlib import AbstractContextManager
from pathlib import Path
from types import TracebackType

import pytest

from unlit.modules.runs.adapters.workflow_runs_board import WorkflowRunsBoard
from unlit.modules.runs.domain.board import BoardComment
from unlit.modules.runs.domain.errors import BoardError, BoardLockError
from unlit.modules.runs.domain.published import Card, CardNode
from unlit.modules.workflow.contract import (
    AddCardComment,
    BoardLockHeld,
    BoardLockRefused,
    BoardRefused,
    BoardRootsRead,
    CardCommentAdded,
    CardCommentsListed,
    CardRead,
    CardTreeRead,
    HoldBoardLock,
    ListCardComments,
    ReadBoardRoots,
    ReadCard,
    ReadCardTree,
    StepRefused,
)
from unlit.modules.workflow.contract import BoardComment as WorkflowComment
from unlit.modules.workflow.contract import Card as WorkflowCard
from unlit.modules.workflow.contract import CardNode as WorkflowNode

REPO = Path("/w/repo")
CREATED = "2026-12-27T10:00:00+00:00"

_Answer = (BoardRootsRead | CardTreeRead | CardRead | CardCommentAdded | CardCommentsListed | BoardLockHeld | BoardLockRefused
           | BoardRefused | StepRefused)
_Command = ReadBoardRoots | ReadCardTree | ReadCard | AddCardComment | ListCardComments | HoldBoardLock


class _StubWorkflow:
    """Answers every call with `answer`; keeps each command sent, in order."""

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

    def add_card_comment(self, cmd: AddCardComment) -> _Answer:
        self.sent.append(cmd)
        return self.answer

    def list_card_comments(self, cmd: ListCardComments) -> _Answer:
        self.sent.append(cmd)
        return self.answer

    def hold_board_lock(self, cmd: HoldBoardLock) -> _Answer:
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


BODY = "  Step 2 failed:\n  café ✓ — see the log  \n"


def test_comment_add_answers_the_new_id_with_the_default_author():
    stub = _StubWorkflow(CardCommentAdded("k1"))

    answer = WorkflowRunsBoard(stub).comment_add("c1", BODY, repo_dir=REPO)

    assert answer == "k1"
    assert stub.sent == [AddCardComment(REPO, "c1", BODY, "unlit")]


def test_comment_add_sends_the_given_author():
    stub = _StubWorkflow(CardCommentAdded("k2"))

    answer = WorkflowRunsBoard(stub).comment_add("c1", "a note", author="reviewer", repo_dir=REPO)

    assert answer == "k2"
    assert stub.sent == [AddCardComment(REPO, "c1", "a note", "reviewer")]


@pytest.mark.parametrize("call, command, refused, error_type", [
    (lambda board: board.comment_add("c1", "a note", repo_dir=REPO), AddCardComment(REPO, "c1", "a note", "unlit"),
     BoardRefused("card not found: c1", "CardNotFound"), "CardNotFound"),
    (lambda board: board.comment_add("c1", "a note", repo_dir=REPO), AddCardComment(REPO, "c1", "a note", "unlit"),
     StepRefused("add_card_comment needs an absolute path for repo, got PosixPath('w')"), None),
    (lambda board: board.comment_list("c1", repo_dir=REPO), ListCardComments(REPO, "c1"),
     BoardRefused("card not found: c1", None), None),
    (lambda board: board.comment_list("c1", repo_dir=REPO), ListCardComments(REPO, "c1"),
     StepRefused("list_card_comments needs an absolute path for repo, got PosixPath('w')"), None),
])
def test_a_refused_comment_call_raises_board_error(call: Callable[[WorkflowRunsBoard], object], command: _Command,
                                                   refused: BoardRefused | StepRefused, error_type: str | None):
    stub = _StubWorkflow(refused)

    with pytest.raises(BoardError) as raised:
        call(WorkflowRunsBoard(stub))

    assert raised.value.message == refused.message
    assert raised.value.error_type == error_type
    assert str(raised.value) == refused.message
    assert stub.sent == [command]


def test_comment_list_answers_runs_comments_in_order():
    stub = _StubWorkflow(CardCommentsListed((
        WorkflowComment(id="k2", body="second\nline", author="unlit"),
        WorkflowComment(id="k1", body="first", author="reviewer"),
    )))

    answer = WorkflowRunsBoard(stub).comment_list("c1", repo_dir=REPO)

    assert answer == [BoardComment(id="k2", body="second\nline", author="unlit"),
                      BoardComment(id="k1", body="first", author="reviewer")]
    assert isinstance(answer, list)
    assert all(isinstance(each, BoardComment) and not isinstance(each, WorkflowComment) for each in answer)
    assert stub.sent == [ListCardComments(REPO, "c1")]


def test_comment_list_of_a_card_with_none_is_an_empty_list():
    stub = _StubWorkflow(CardCommentsListed(()))

    answer = WorkflowRunsBoard(stub).comment_list("c1", repo_dir=REPO)

    assert answer == []
    assert isinstance(answer, list)
    assert stub.sent == [ListCardComments(REPO, "c1")]


@pytest.mark.parametrize("use_case, read, command", [
    ("read_board_roots", lambda board: board.roots(), ReadBoardRoots(Path(""))),
    ("read_card_tree", lambda board: board.tree("m1"), ReadCardTree(Path(""), "m1")),
    ("read_card", lambda board: board.show("c1"), ReadCard(Path(""), "c1")),
    ("add_card_comment", lambda board: board.comment_add("c1", "a note"), AddCardComment(Path(""), "c1", "a note", "unlit")),
    ("list_card_comments", lambda board: board.comment_list("c1"), ListCardComments(Path(""), "c1")),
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


class _RecordingLock(AbstractContextManager[None]):
    """A lock already held: counts each entry and each exit, keeps the exception type each exit saw, and never swallows
    an exception. `log` collects `("enter", name)` and `("exit", name)` in order."""

    def __init__(self, name: str = "lock", log: list[tuple[str, str]] | None = None) -> None:
        self.name = name
        self.log = [] if log is None else log
        self.entered = 0
        self.left = 0
        self.saw: list[type[BaseException] | None] = []

    def __enter__(self) -> None:
        self.entered += 1
        self.log.append(("enter", self.name))

    def __exit__(self, kind: type[BaseException] | None, value: BaseException | None, traceback: TracebackType | None) -> None:
        self.left += 1
        self.saw.append(kind)
        self.log.append(("exit", self.name))


class _Thrown(Exception):
    """An exception raised by a test inside the held block."""


class _Abort(BaseException):
    """A `BaseException` that is not an `Exception`, raised by a test inside the held block."""


def test_write_lock_built_and_not_entered_sends_nothing():
    stub = _StubWorkflow(BoardLockHeld(_RecordingLock()))

    WorkflowRunsBoard(stub).write_lock(REPO)

    assert stub.sent == []


def test_write_lock_holds_the_lock_for_the_block_and_leaves_it_after():
    lock = _RecordingLock()
    stub = _StubWorkflow(BoardLockHeld(lock))
    inside: list[tuple[int, int]] = []

    with WorkflowRunsBoard(stub).write_lock(REPO):
        inside.append((lock.entered, lock.left))

    assert inside == [(1, 0)]
    assert (lock.entered, lock.left, lock.saw) == (1, 1, [None])
    assert stub.sent == [HoldBoardLock(REPO)]


@pytest.mark.parametrize("error", [
    _Thrown("boom"),
    BoardError("the board failed inside the block", error_type="CardNotFound"),
    _Abort(),
])
def test_write_lock_lets_an_error_of_the_block_go_on_unchanged(error: BaseException):
    lock = _RecordingLock()
    stub = _StubWorkflow(BoardLockHeld(lock))

    with pytest.raises(type(error)) as raised:
        with WorkflowRunsBoard(stub).write_lock(REPO):
            raise error

    assert raised.value is error
    assert not isinstance(raised.value, BoardLockError)
    assert (lock.entered, lock.left, lock.saw) == (1, 1, [type(error)])
    assert stub.sent == [HoldBoardLock(REPO)]


@pytest.mark.parametrize("refused, kind", [
    (BoardLockRefused("LockTimeoutError", "timed out waiting for /w/repo/.unlit/board.lock"), "LockTimeoutError"),
    (StepRefused("hold_board_lock needs an absolute path for repo, got PosixPath('w')"), "ValueError"),
])
def test_write_lock_not_taken_raises_board_lock_error_and_skips_the_block(refused: BoardLockRefused | StepRefused, kind: str):
    stub = _StubWorkflow(refused)
    ran: list[bool] = []

    with pytest.raises(BoardLockError) as raised:
        with WorkflowRunsBoard(stub).write_lock(REPO):
            ran.append(True)

    assert raised.value.kind == kind
    assert raised.value.message == refused.message
    assert str(raised.value) == refused.message
    assert not isinstance(raised.value, BoardError)
    assert ran == []
    assert stub.sent == [HoldBoardLock(REPO)]


def test_write_lock_with_no_repository_sends_an_empty_path():
    message = "hold_board_lock needs an absolute path for repo, got PosixPath('.')"
    stub = _StubWorkflow(StepRefused(message))

    with pytest.raises(BoardLockError) as raised:
        with WorkflowRunsBoard(stub).write_lock(None):
            pass

    assert raised.value.message == message
    assert stub.sent == [HoldBoardLock(Path(""))]


def test_write_lock_nested_holds_each_ask_and_leave_their_own_lock():
    log: list[tuple[str, str]] = []
    outer, inner = _RecordingLock("outer", log), _RecordingLock("inner", log)
    stub = _StubWorkflow(BoardLockHeld(outer))
    board = WorkflowRunsBoard(stub)

    with board.write_lock(REPO):
        stub.answer = BoardLockHeld(inner)
        with board.write_lock(REPO):
            pass

    assert log == [("enter", "outer"), ("enter", "inner"), ("exit", "inner"), ("exit", "outer")]
    assert stub.sent == [HoldBoardLock(REPO), HoldBoardLock(REPO)]


def test_write_lock_after_a_refusal_asks_again():
    lock = _RecordingLock()
    stub = _StubWorkflow(BoardLockRefused("LockTimeoutError", "timed out"))
    board = WorkflowRunsBoard(stub)
    with pytest.raises(BoardLockError):
        with board.write_lock(REPO):
            pass
    stub.answer = BoardLockHeld(lock)

    with board.write_lock(REPO):
        pass

    assert (lock.entered, lock.left) == (1, 1)
    assert stub.sent == [HoldBoardLock(REPO), HoldBoardLock(REPO)]


def test_a_node_keeps_when_it_was_last_written_and_leaves_it_out_of_a_dump():
    child = WorkflowNode(id="t1", title="Story", status="todo", written_at="2026-02-03T04:05:06+00:00")
    stub = _StubWorkflow(CardTreeRead(WorkflowNode(id="m1", title="Milestone", status="todo", children=[child])))

    [answer] = WorkflowRunsBoard(stub).tree("m1", repo_dir=REPO).children

    assert (answer.written_at, "written_at" in answer.model_dump()) == ("2026-02-03T04:05:06+00:00", False)
