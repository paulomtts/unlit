import sqlite3
from dataclasses import dataclass
from pathlib import Path

import pytest

from unlit.modules.board.contract import (
    AddComment,
    Alien,
    Anonymous,
    Blank,
    Blocker,
    CardDetail,
    CardTree,
    Comment,
    Commented,
    Cyclic,
    Derived,
    Displayed,
    Document,
    DocumentDetail,
    Escaped,
    Foreign,
    Grown,
    Invalid,
    Issue,
    IssueDetail,
    ListComments,
    Missing,
    Mute,
    Nowhere,
    Outside,
    Owner,
    ShowCard,
    Shown,
    ShowTree,
    Thread,
    UpdateCard,
    Updated,
    Viewed,
)
from unlit.modules.board.contract import Card as StoredCard
from unlit.modules.harness.contract import HoldProjectLock, LockHeld, LockRefused, LockTimedOut
from unlit.modules.workflow.adapters.board_module_board import BoardModuleBoard
from unlit.modules.workflow.domain.board import BoardComment, Card, CardNode
from unlit.modules.workflow.domain.errors import BoardError, BoardLockError

HOME = Owner(id="p-home", name="home")
AWAY = Owner(id="p-away", name="away")
CREATED = "2026-01-02T03:04:05+00:00"
UPDATED = "2026-02-03T04:05:06+00:00"
WORK = Path("/work")
RESOLVED = {Path("."): WORK, Path("rel/x"): Path("/real/x")}
"""What the paths stub answers: the working directory and one relative spelling, each made real."""

STATUSES = "todo, in_progress, done, merged, canceled, archived"
NOT_A_PROJECT = ("no registered project at or above /work; run `unlit init` there", "ProjectNotFoundError")
HOSTILE = (" leading space\n$(touch pwned)\n`touch pwned`\n; echo pwned && rm -rf nothing | cat > /dev/null\n"
           "'single' \"double\" \\backslash \t tab, accents é, check ✓\nsee [[other-card]]\n")


def stored(card_id: str, *, parent_id: str | None = None, status: str = "todo", description: str | None = None) -> StoredCard:
    """A card as the board stores it; its title is its id in capitals."""
    return StoredCard(id=card_id, title=card_id.upper(), description=description, status=status, parent_id=parent_id,
                      created_at=CREATED, updated_at=UPDATED)


def blocker(blocker_id: str, kind: str | None = "card") -> Blocker:
    """An unreleased blocker entry of `kind`; `None` is an id the board does not hold."""
    if kind is None:
        return Blocker(id=blocker_id, kind=None, project=None, title=None, status="not-found", released=False)
    return Blocker(id=blocker_id, kind=kind, project=HOME, title=blocker_id, status="open" if kind == "issue" else "todo",
                   released=False)


def detail(card: StoredCard, status: str, *blockers: Blocker) -> CardDetail:
    """The card detail the board answers for `card`, read as `status`."""
    return CardDetail(card=card, children=(), owner=HOME, status=status, blockers=blockers)


def grown(card: StoredCard, status: str = "todo", *children: CardTree, blockers: tuple[Blocker, ...] = ()) -> CardTree:
    """One node of the board's tree."""
    return CardTree(card=card, status=status, blockers=blockers, children=children)


def comment(comment_id: str, body: str, author: str) -> Comment:
    """A comment on the card `t1` as the board stores it."""
    return Comment(id=comment_id, entity_id="t1", author=author, body=body, created_at=CREATED)


ISSUE = IssueDetail(issue=Issue(id="i1", title="I", body=None, status="open", close_reason=None, created_at=CREATED,
                                updated_at=UPDATED), owner=HOME, blocks=())
DOCUMENT = DocumentDetail(document=Document(id="d1", title="D", source_path="docs/d.md", stem="d", content_hash="h",
                                            created_at=CREATED, updated_at=UPDATED), state="ok", content="text", owner=HOME)


class Handle:
    """A held lock's handle: counts its entries and keeps the exception type of each exit, `None` for a normal one."""

    def __init__(self) -> None:
        self.entered = 0
        self.exits: list[type[BaseException] | None] = []

    @property
    def held(self) -> bool:
        return self.entered > len(self.exits)

    def __enter__(self) -> None:
        self.entered += 1

    def __exit__(self, kind, value, traceback) -> bool:
        self.exits.append(kind)
        return False


class StubHarness:
    """Answers each `hold_project_lock` with the next of `answers`, a fresh held `Handle` once none is left; keeps every
    command asked and every handle given."""

    def __init__(self, *answers: object) -> None:
        self.answers = list(answers)
        self.asked: list[HoldProjectLock] = []
        self.handles: list[Handle] = []

    def hold_project_lock(self, cmd: HoldProjectLock):
        self.asked.append(cmd)
        answer = self.answers.pop(0) if self.answers else LockHeld(Handle())
        if isinstance(answer, LockHeld):
            self.handles.append(answer.lock)
        return answer

    @property
    def held(self) -> bool:
        return any(handle.held for handle in self.handles)


class StubBoard:
    """Answers every command with `answer`; keeps each command sent with whether the harness's lock was held then."""

    def __init__(self, answer: object, harness: StubHarness) -> None:
        self.answer = answer
        self.harness = harness
        self.sent: list[tuple[object, bool]] = []

    def take(self, cmd: object):
        self.sent.append((cmd, self.harness.held))
        return self.answer

    def show(self, cmd):
        return self.take(cmd)

    def tree(self, cmd):
        return self.take(cmd)

    def update(self, cmd):
        return self.take(cmd)

    def add_comment(self, cmd):
        return self.take(cmd)

    def list_comments(self, cmd):
        return self.take(cmd)

    @property
    def commands(self) -> list[object]:
        return [cmd for cmd, _ in self.sent]


class StubPaths:
    """Makes a path real by `RESOLVED` and keeps every path it was asked about."""

    def __init__(self) -> None:
        self.asked: list[Path] = []

    def real_path(self, path: Path) -> Path:
        self.asked.append(path)
        return RESOLVED[path]


@dataclass
class Wired:
    port: BoardModuleBoard
    board: StubBoard
    harness: StubHarness
    paths: StubPaths


def wired(answer: object = None, *lock_answers: object, lock_timeout: float | None = None) -> Wired:
    """An adapter over stubs: the board answers `answer`, the harness `lock_answers` and then held locks."""
    harness = StubHarness(*lock_answers)
    board = StubBoard(answer, harness)
    paths = StubPaths()
    return Wired(BoardModuleBoard(board, harness, paths, lock_timeout), board, harness, paths)


@pytest.mark.parametrize("answer, when, then", [
    pytest.param(Shown(detail(stored("t1"), "blocked", blocker("a1", "issue"), blocker("b2", None))),
                 lambda port: port.show("t1"),
                 Card(id="t1", title="T1", status="blocked", parent_id=None, description=None, blocked_by=["a1", "b2"],
                      created_at=CREATED),
                 id="show answers the card, its derived status and every blocker in the board's order"),
    pytest.param(Shown(detail(stored("t1", parent_id="m1", status="in_progress", description="d"), "in_progress")),
                 lambda port: port.show("t1"),
                 Card(id="t1", title="T1", status="in_progress", parent_id="m1", description="d", blocked_by=[],
                      created_at=CREATED),
                 id="show keeps the parent and the description"),
    pytest.param(Grown((grown(stored("m1"), "todo",
                              grown(stored("s1", parent_id="m1"), "blocked",
                                    grown(stored("a1", parent_id="s1")), grown(stored("b1", parent_id="s1")),
                                    blockers=(blocker("x1"),))),)),
                 lambda port: port.tree("m1"),
                 CardNode(id="m1", title="M1", status="todo", created_at=CREATED, written_at=UPDATED, children=[
                     CardNode(id="s1", title="S1", status="blocked", blocked_by=["x1"], created_at=CREATED, written_at=UPDATED, children=[
                         CardNode(id="a1", title="A1", status="todo", created_at=CREATED, written_at=UPDATED),
                         CardNode(id="b1", title="B1", status="todo", created_at=CREATED, written_at=UPDATED)])]),
                 id="tree answers the nodes nested in the board's order"),
    pytest.param(Grown(()), lambda port: port.roots(), [], id="roots of no tree is empty"),
    pytest.param(Grown((grown(stored("m1")), grown(stored("m2")))), lambda port: port.roots(),
                 [CardNode(id="m1", title="M1", status="todo", created_at=CREATED, written_at=UPDATED),
                  CardNode(id="m2", title="M2", status="todo", created_at=CREATED, written_at=UPDATED)],
                 id="roots answers one node per tree in the board's order"),
    pytest.param(Updated(detail(stored("t1", status="done"), "done")), lambda port: port.set_status("t1", "done"),
                 Card(id="t1", title="T1", status="done", created_at=CREATED),
                 id="set_status answers the card as it is after the write"),
    pytest.param(Commented(comment("c9", "body", "unlit")), lambda port: port.comment_add("t1", "body"), "c9",
                 id="comment_add answers the new comment's id"),
    pytest.param(Thread((comment("c1", "first", "unlit"), comment("c2", "see [[x]]", "reviewer")), ("first", "see X")),
                 lambda port: port.comment_list("t1"),
                 [BoardComment(id="c1", body="first", author="unlit"), BoardComment(id="c2", body="see [[x]]", author="reviewer")],
                 id="comment_list answers the stored bodies and authors in the board's order, never the rendered text"),
])
def test_a_board_answer_becomes_the_ports_record(answer, when, then):
    assert when(wired(answer).port) == then


FOREIGN_CARD = "no card with id t1 in this project; it belongs to project away (p-away)"


@pytest.mark.parametrize("answer, when, then", [
    pytest.param(Outside("/work"), lambda port: port.show("t1"), NOT_A_PROJECT, id="show outside a project"),
    pytest.param(Missing("t1"), lambda port: port.show("t1"),
                 ("no card, issue, or document with id t1", "CardNotFoundError"), id="show of an unknown id"),
    pytest.param(Viewed(ISSUE), lambda port: port.show("i1"), ("no card with id i1", "CardNotFoundError"),
                 id="show of an issue's id"),
    pytest.param(Displayed(DOCUMENT), lambda port: port.show("d1"), ("no card with id d1", "CardNotFoundError"),
                 id="show of a document's id"),
    pytest.param(Escaped("../x.md", "/work"), lambda port: port.show("t1"),
                 ("../x.md is outside the project root /work", "PathOutsideProjectError"), id="show of a path outside the root"),
    pytest.param(Outside("/work"), lambda port: port.tree("t1"), NOT_A_PROJECT, id="tree outside a project"),
    pytest.param(Missing("t1"), lambda port: port.tree("t1"), ("no card with id t1", "CardNotFoundError"),
                 id="tree of an unknown card"),
    pytest.param(Foreign("t1", AWAY), lambda port: port.tree("t1"), (FOREIGN_CARD, "CardNotFoundError"),
                 id="tree of another project's card"),
    pytest.param(Grown(()), lambda port: port.tree("t1"),
                 ("unlit tree t1 returned 0 where exactly one root was expected", None), id="tree answered by no root"),
    pytest.param(Grown((grown(stored("a1")), grown(stored("b1")))), lambda port: port.tree("t1"),
                 ("unlit tree t1 returned 2 where exactly one root was expected", None), id="tree answered by two roots"),
    pytest.param(Outside("/work"), lambda port: port.roots(), NOT_A_PROJECT, id="roots outside a project"),
    pytest.param(Missing("t1"), lambda port: port.roots(), ("no card with id t1", "CardNotFoundError"),
                 id="roots answered by an unknown card"),
    pytest.param(Foreign("t1", AWAY), lambda port: port.roots(), (FOREIGN_CARD, "CardNotFoundError"),
                 id="roots answered by another project's card"),
    pytest.param(Outside("/work"), lambda port: port.set_status("t1", "done"), NOT_A_PROJECT, id="set_status outside a project"),
    pytest.param(Missing("t1"), lambda port: port.set_status("t1", "done"), ("no card with id t1", "CardNotFoundError"),
                 id="set_status of an unknown card"),
    pytest.param(Foreign("t1", AWAY), lambda port: port.set_status("t1", "done"), (FOREIGN_CARD, "CardNotFoundError"),
                 id="set_status of another project's card"),
    pytest.param(Derived(), lambda port: port.set_status("t1", "blocked"),
                 ("status cannot be set to 'blocked' directly; it is derived", "InvalidStatusError"), id="set_status to blocked"),
    pytest.param(Invalid("shipped"), lambda port: port.set_status("t1", "shipped"),
                 (f"invalid card status 'shipped'; use one of {STATUSES}", "InvalidStatusError"),
                 id="set_status to a status outside the vocabulary"),
    pytest.param(Cyclic("t1", "p1"), lambda port: port.set_status("t1", "done"),
                 ("setting t1's parent to p1 would create a cycle", "CycleError"), id="set_status answered by a cycle"),
    pytest.param(Outside("/work"), lambda port: port.comment_add("t1", "b"), NOT_A_PROJECT, id="comment_add outside a project"),
    pytest.param(Anonymous(), lambda port: port.comment_add("t1", "b", author=""),
                 ("no comment author; pass --author or set $UNLIT_AUTHOR", "NoAuthorError"), id="comment_add with no author"),
    pytest.param(Nowhere("t1"), lambda port: port.comment_add("t1", "b"), ("no entity with id t1", "EntityNotFoundError"),
                 id="comment_add on an unknown entity"),
    pytest.param(Alien("t1", "card", AWAY), lambda port: port.comment_add("t1", "b"), (FOREIGN_CARD, "CardNotFoundError"),
                 id="comment_add on another project's card"),
    pytest.param(Alien("i1", "issue", AWAY), lambda port: port.comment_add("i1", "b"),
                 ("no issue with id i1 in this project; it belongs to project away (p-away)", "IssueNotFoundError"),
                 id="comment_add on another project's issue"),
    pytest.param(Alien("d1", "document", AWAY), lambda port: port.comment_add("d1", "b"),
                 ("no document with id d1 in this project; it belongs to project away (p-away)", "DocumentNotFoundError"),
                 id="comment_add on another project's document"),
    pytest.param(Mute("document"), lambda port: port.comment_add("d1", "b"),
                 ("documents can't be commented on", "NotCommentableError"), id="comment_add on what takes no comment"),
    pytest.param(Blank(), lambda port: port.comment_add("t1", " "), ("comment body is empty", "EmptyCommentError"),
                 id="comment_add of a blank body"),
    pytest.param(Outside("/work"), lambda port: port.comment_list("t1"), NOT_A_PROJECT, id="comment_list outside a project"),
    pytest.param(Nowhere("t1"), lambda port: port.comment_list("t1"), ("no entity with id t1", "EntityNotFoundError"),
                 id="comment_list of an unknown entity"),
    pytest.param(Alien("t1", "card", AWAY), lambda port: port.comment_list("t1"), (FOREIGN_CARD, "CardNotFoundError"),
                 id="comment_list of another project's card"),
])
def test_a_board_failure_becomes_a_board_error(answer, when, then):
    with pytest.raises(BoardError) as raised:
        when(wired(answer).port)
    assert (type(raised.value), raised.value.message, raised.value.error_type, str(raised.value)) == (BoardError, *then, then[0])


READS = [
    pytest.param(Shown(detail(stored("t1"), "todo")), lambda port, repo: port.show("t1", repo_dir=repo),
                 lambda where: ShowCard(where, "t1"), id="show"),
    pytest.param(Grown((grown(stored("t1")),)), lambda port, repo: port.tree("t1", repo_dir=repo),
                 lambda where: ShowTree(where, "t1"), id="tree"),
    pytest.param(Grown(()), lambda port, repo: port.roots(repo_dir=repo), lambda where: ShowTree(where, None), id="roots"),
    pytest.param(Commented(comment("c1", "hi", "unlit")), lambda port, repo: port.comment_add("t1", "hi", repo_dir=repo),
                 lambda where: AddComment(where, "t1", "hi", "unlit"), id="comment_add"),
    pytest.param(Thread(()), lambda port, repo: port.comment_list("t1", repo_dir=repo),
                 lambda where: ListComments(where, "t1"), id="comment_list"),
]
"""Every operation but `set_status`: its board answer, the call, and the command it must send for a directory."""

OPERATIONS = [
    *READS,
    pytest.param(Updated(detail(stored("t1", status="done"), "done")),
                 lambda port, repo: port.set_status("t1", "done", repo_dir=repo),
                 lambda where: UpdateCard(where, "t1", None, None, "done", None, False), id="set_status"),
]


@pytest.mark.parametrize("repo_dir, where", [
    pytest.param(Path("rel/x"), Path("/real/x"), id="a repo_dir given is made real"),
    pytest.param(None, WORK, id="no repo_dir is the working directory made real"),
])
@pytest.mark.parametrize("answer, when, command", OPERATIONS)
def test_every_operation_asks_the_board_in_the_resolved_directory(repo_dir, where, answer, when, command):
    wiring = wired(answer)
    when(wiring.port, repo_dir)
    assert wiring.board.commands == [command(where)]


def test_the_directory_is_resolved_at_each_call():
    wiring = wired(Shown(detail(stored("t1"), "todo")))
    wiring.port.show("t1")
    wiring.port.show("t1")
    assert wiring.paths.asked == [Path("."), Path(".")]


@pytest.mark.parametrize("given, author", [
    pytest.param({}, "unlit", id="the default author is unlit"),
    pytest.param({"author": "reviewer"}, "reviewer", id="an author given is sent"),
])
def test_comment_add_sends_the_author_and_the_body_as_given(given, author):
    wiring = wired(Commented(comment("c1", HOSTILE, author)))
    wiring.port.comment_add("t1", HOSTILE, **given)
    assert wiring.board.commands == [AddComment(WORK, "t1", HOSTILE, author)]


def test_building_the_write_lock_asks_nothing():
    wiring = wired()
    wiring.port.write_lock(Path("rel/x"))
    assert (wiring.harness.asked, wiring.paths.asked) == ([], [])


@pytest.mark.parametrize("lock_timeout", [
    pytest.param(None, id="no wait given is the harness's default"),
    pytest.param(0, id="a zero wait is passed as zero"),
    pytest.param(2.5, id="a wait given is passed as given"),
])
def test_the_write_lock_takes_the_board_lock_of_the_resolved_directory_on_entry(lock_timeout):
    wiring = wired(lock_timeout=lock_timeout)
    with wiring.port.write_lock(Path("rel/x")) as bound:
        inside = (bound, list(wiring.harness.asked), wiring.harness.held)
    handle = wiring.harness.handles[0]
    assert inside == (None, [HoldProjectLock(Path("/real/x"), "board", lock_timeout)], True)
    assert (wiring.harness.asked[0].timeout is lock_timeout, handle.entered, handle.exits) == (True, 1, [None])


def test_an_exception_in_the_body_propagates_and_leaves_the_lock_once():
    wiring = wired()
    with pytest.raises(ValueError, match="boom"), wiring.port.write_lock(None):
        raise ValueError("boom")
    handle = wiring.harness.handles[0]
    assert (wiring.harness.asked, handle.entered, handle.exits) == ([HoldProjectLock(WORK, "board", None)], 1, [ValueError])


@pytest.mark.parametrize("answer, message, kind", [
    pytest.param(LockTimedOut(Path("/data/locks/x.lock"), 2.5), "timed out after 2.5s waiting for the lock /data/locks/x.lock",
                 "LockTimeoutError", id="the wait ran out"),
    pytest.param(LockRefused("LockOrderError", "m"), "m", "LockOrderError", id="the lock was refused"),
])
def test_a_lock_not_had_raises_a_board_lock_error_on_entry_holding_nothing(answer, message, kind):
    wiring = wired(None, answer)
    entered = []
    with pytest.raises(BoardLockError) as raised, wiring.port.write_lock(None):
        entered.append(True)
    error = raised.value
    assert (error.message, error.kind, str(error), isinstance(error, BoardError)) == (message, kind, message, False)
    assert (entered, wiring.harness.handles) == ([], [])


def test_nested_write_locks_ask_the_harness_twice_and_leave_both():
    wiring = wired()
    with wiring.port.write_lock(None), wiring.port.write_lock(None):
        held = [handle.held for handle in wiring.harness.handles]
    assert held == [True, True]
    assert [(handle.entered, handle.exits) for handle in wiring.harness.handles] == [(1, [None]), (1, [None])]
    assert len(wiring.harness.asked) == 2


def test_set_status_sends_the_update_while_holding_the_lock():
    wiring = wired(Updated(detail(stored("t1", status="done"), "done")))
    wiring.port.set_status("t1", "done")
    assert wiring.board.sent == [(UpdateCard(WORK, "t1", None, None, "done", None, False), True)]
    assert (wiring.harness.asked, wiring.harness.held) == ([HoldProjectLock(WORK, "board", None)], False)


def test_set_status_leaves_the_lock_when_the_board_refuses():
    wiring = wired(Missing("t1"))
    with pytest.raises(BoardError):
        wiring.port.set_status("t1", "done")
    handle = wiring.harness.handles[0]
    assert ([held for _, held in wiring.board.sent], handle.entered, len(handle.exits), wiring.harness.held) == ([True], 1, 1, False)


def test_set_status_sends_nothing_when_the_lock_is_not_had():
    wiring = wired(Updated(detail(stored("t1", status="done"), "done")), LockTimedOut(Path("/data/locks/x.lock"), 0))
    with pytest.raises(BoardLockError) as raised:
        wiring.port.set_status("t1", "done")
    assert (raised.value.kind, wiring.board.sent) == ("LockTimeoutError", [])


@pytest.mark.parametrize("answer, when, command", READS)
def test_reads_and_comments_ask_for_no_lock(answer, when, command):
    wiring = wired(answer)
    when(wiring.port, None)
    assert (wiring.harness.asked, [held for _, held in wiring.board.sent]) == ([], [False])


def test_set_status_locks_and_writes_the_directory_resolved_once():
    wiring = wired(Updated(detail(stored("t1", status="done"), "done")))
    wiring.port.set_status("t1", "done", repo_dir=Path("rel/x"))
    assert (wiring.paths.asked, wiring.harness.asked[0].repo_dir, wiring.board.commands[0].cwd) == (
        [Path("rel/x")], Path("/real/x"), Path("/real/x"))


@pytest.mark.parametrize("answer, when, command", OPERATIONS)
def test_a_board_whose_database_is_locked_is_a_board_error_and_leaves_no_lock(monkeypatch, answer, when, command):
    wiring = wired(answer)

    def locked(_cmd: object) -> object:
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(wiring.board, "take", locked)

    with pytest.raises(BoardError) as raised:
        when(wiring.port, Path("rel/x"))

    assert (str(raised.value), raised.value.error_type, wiring.harness.held) == (
        "the board's database cannot be used: database is locked", "OperationalError", False,
    )
