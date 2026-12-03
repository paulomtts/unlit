import json
import subprocess
import sys
import textwrap
import threading
from operator import methodcaller
from pathlib import Path

import pytest
from typer.testing import CliRunner

from unlit.bootstrap.app import App, build_app
from unlit.bootstrap.settings import Settings

HANG_GUARD = 30.0
"""How long a test waits on a thread, an event or a child before it calls the test broken; never compared with a
duration."""

STATUSES = "todo, in_progress, done, merged, canceled, archived"

_HOLDER = textwrap.dedent(
    """
    import sys
    from pathlib import Path
    from unlit.bootstrap.app import build_app
    from unlit.bootstrap.settings import Settings
    app = build_app(Settings.from_env({"XDG_DATA_HOME": sys.argv[1]}))
    repo = None if sys.argv[2] == "-" else Path(sys.argv[2])
    with app.workflow_board.write_lock(repo):
        print("held", flush=True)
        sys.stdin.readline()
    print("released", flush=True)
    """
)

_PROBE = textwrap.dedent(
    """
    import sys
    from pathlib import Path
    from unlit.bootstrap.app import build_app
    from unlit.bootstrap.settings import Settings
    from unlit.modules.harness.contract import HoldProjectLock, LockHeld
    app = build_app(Settings.from_env({"XDG_DATA_HOME": sys.argv[1]}))
    result = app.harness.hold_project_lock(HoldProjectLock(Path(sys.argv[2]), "board", 0))
    if isinstance(result, LockHeld):
        with result.lock:
            pass
    print(type(result).__name__, flush=True)
    """
)


class RealBoard:
    """The wired `app.workflow_board` over one project folder, `home`, seeded through the `unlit` command line.

    Cards and issues are named: `ids` maps a name to the id the board answered, `created` a card's name to its
    `created_at`, `cards` lists the card names in seeding order. The port calls below take names; a name never seeded is
    passed as the id itself. Every call names `home` as its `repo_dir`.
    """

    def __init__(self, app: App, home: Path) -> None:
        self.app = app
        self.port = app.workflow_board
        self.home = home
        self.ids: dict[str, str] = {}
        self.created: dict[str, str] = {}
        self.cards: list[str] = []

    def cli(self, *args: str) -> dict:
        result = CliRunner().invoke(self.app.cli, list(args), obj=self.app)
        assert (result.exit_code, result.stderr) == (0, ""), result.stdout
        return json.loads(result.stdout)["data"]

    def add_card(self, name: str, *, parent_id: str | None = None, status: str = "todo", description: str | None = None,
                 blocked_by: tuple[str, ...] = ()) -> None:
        args = ["add", "--title", name]
        if parent_id is not None:
            args += ["--parent", self.ids[parent_id]]
        if description is not None:
            args += ["--description", description]
        for blocker in blocked_by:
            args += ["--blocked-by", self.ids[blocker]]
        added = self.cli(*args)
        self.ids[name] = added["id"]
        self.created[name] = added["created_at"]
        self.cards.append(name)
        if status != "todo":
            self.cli("update", added["id"], "--status", status)

    def block(self, card_id: str, by: str) -> None:
        self.cli("block", self.ids[card_id], "--by", self.ids[by])

    def block_descending(self, card_id: str, *by: str) -> None:
        for name in sorted(by, key=lambda each: self.ids[each], reverse=True):
            self.block(card_id, name)

    def add_comment(self, card_id: str, body: str, *, author: str = "unlit") -> None:
        self.cli("comment", "add", self.ids[card_id], body, "--author", author)

    def open_issue(self, name: str) -> None:
        self.ids[name] = self.cli("issue", "open", "--title", name)["id"]

    def id(self, name: str) -> str:
        return self.ids.get(name, name)

    def name(self, entity_id: str) -> str:
        return next((name for name, each in self.ids.items() if each == entity_id), entity_id)

    def names(self, entity_ids: list[str]) -> list[str]:
        return [self.name(each) for each in entity_ids]

    def shape(self, node) -> tuple[str, list]:
        return (self.name(node.id), [self.shape(child) for child in node.children])

    def show(self, name: str):
        return self.port.show(self.id(name), repo_dir=self.home)

    def tree(self, name: str):
        return self.port.tree(self.id(name), repo_dir=self.home)

    def roots(self):
        return self.port.roots(repo_dir=self.home)

    def set_status(self, name: str, status: str):
        return self.port.set_status(self.id(name), status, repo_dir=self.home)

    def comment_add(self, name: str, body: str, **author: str) -> str:
        return self.port.comment_add(self.id(name), body, repo_dir=self.home, **author)

    def comment_list(self, name: str):
        return self.port.comment_list(self.id(name), repo_dir=self.home)

    def snapshot(self) -> tuple[dict, dict]:
        """Every seeded card's status and comments, by name: what a refused write leaves as it was."""
        statuses = {name: self.show(name).status for name in self.cards}
        comments = {name: [(each.body, each.author) for each in self.comment_list(name)] for name in self.cards}
        return statuses, comments


def card(name: str, parent: str | None = None, **fields) -> methodcaller:
    """Seeds the card `name` under `parent`."""
    return methodcaller("add_card", name, parent_id=parent, **fields)


def comment(card_id: str, body: str, **fields) -> methodcaller:
    """Seeds a comment on `card_id`."""
    return methodcaller("add_comment", card_id, body, **fields)


def block(card_id: str, by: str) -> methodcaller:
    """Makes `card_id` wait on `by` after both are seeded."""
    return methodcaller("block", card_id, by)


def blocks_descending(card_id: str, *by: str) -> methodcaller:
    """Makes `card_id` wait on each of `by`, the highest id first."""
    return methodcaller("block_descending", card_id, *by)


def seeded(board: RealBoard, *steps: methodcaller) -> RealBoard:
    for step in steps:
        step(board)
    return board


def refusal(error: BaseException) -> tuple[str, str, str | None]:
    """A raised error as its class name, its `message` and its `error_type`."""
    return (type(error).__name__, error.message, error.error_type)


def expected(then, board: RealBoard):
    """`then`, or what it answers for `board` when it is a function of the board's ids."""
    return then(board) if callable(then) else then


def hostile(marker: Path) -> str:
    """5,000 characters a shell would mangle or run, naming `marker` as the file to create, ending in a newline."""
    head = (" leading space, then newlines\n"
            f"$(touch {marker})\n"
            f"`touch {marker}`\n"
            "; echo pwned && rm -rf nothing | cat > /dev/null\n"
            "'single' \"double\" \\backslash \t tab, accents é, check ✓\n")
    return (head + ("0123456789" * 7 + "\n") * 100)[:4999] + "\n"


def symlinked(target: Path, link: Path) -> Path:
    link.symlink_to(target)
    return link


def probe(data: Path, repo: Path) -> str:
    """The class name of what another process's `hold_project_lock(repo, "board", 0)` answers: `LockHeld` when the lock
    is free, `LockTimedOut` when another process holds it."""
    result = subprocess.run([sys.executable, "-c", _PROBE, str(data), str(repo)], capture_output=True, text=True, check=True)
    return result.stdout.strip()


def hold(data: Path, repo: Path | None, cwd: Path) -> subprocess.Popen[str]:
    """A child, started in `cwd`, holding its own app's `workflow_board.write_lock(repo)` until `let_go`; returns once it
    said `held`."""
    child = subprocess.Popen([sys.executable, "-c", _HOLDER, str(data), "-" if repo is None else str(repo)], cwd=cwd,
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    line = child.stdout.readline().strip()
    if line != "held":
        reap(child)
        pytest.fail(f"the holder did not say 'held' (it said {line!r})")
    return child


def let_go(child: subprocess.Popen[str]) -> None:
    """Tell a `hold` child to release, and return once it has and exited cleanly."""
    child.stdin.write("\n")
    child.stdin.flush()
    assert child.stdout.readline().strip() == "released"
    child.stdin.close()
    assert child.wait() == 0
    child.stdout.close()


def reap(child: subprocess.Popen[str]) -> None:
    """Kill `child` if it still runs, wait for it and close its pipes."""
    if child.poll() is None:
        child.kill()
    child.wait()
    for stream in (child.stdin, child.stdout):
        if stream is not None and not stream.closed:
            stream.close()


@pytest.fixture
def data(tmp_path: Path) -> Path:
    return tmp_path / "data"


@pytest.fixture
def settings(data: Path) -> Settings:
    return Settings.from_env({"XDG_DATA_HOME": str(data), "USER": "osuser"})


@pytest.fixture
def board(settings: Settings, tmp_path: Path, monkeypatch) -> RealBoard:
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.chdir(home)
    real = RealBoard(build_app(settings), home)
    real.cli("init")
    return real


@pytest.mark.parametrize("given, when, then", [
    pytest.param((card("M"), card("T", "M", description="the fake")), lambda board: board.show("T").model_dump(),
                 lambda board: {"id": board.ids["T"], "title": "T", "status": "todo", "parent_id": board.ids["M"],
                                "description": "the fake", "blocked_by": [], "created_at": board.created["T"]},
                 id="show returns the seeded card"),
    pytest.param((card("X"), card("Y", blocked_by=("X",))), lambda board: board.names(board.show("Y").blocked_by), ["X"],
                 id="show keeps the blocked_by ids"),
    pytest.param((card("M"), card("S", "M"), card("A", "S"), card("B", "S")), lambda board: board.shape(board.tree("M")),
                 ("M", [("S", [("A", []), ("B", [])])]),
                 id="tree nests children in creation order"),
    pytest.param((card("M"), card("S", "M")), lambda board: "parent_id" in board.tree("S").model_dump(), False,
                 id="a tree node carries no parent id"),
    pytest.param((card("M1"), card("S", "M1"), card("M2")), lambda board: [board.shape(node) for node in board.roots()],
                 [("M1", [("S", [])]), ("M2", [])],
                 id="roots lists every top-level card with its children"),
    pytest.param((), lambda board: board.roots(), [], id="roots of an empty board is empty"),
    pytest.param((card("X"), card("Y", blocked_by=("X",))), lambda board: board.show("Y").status, "blocked",
                 id="a card behind an unfinished blocker reads blocked"),
    pytest.param((card("X"), card("Y", blocked_by=("X",)), card("Z", "Y")), lambda board: board.show("Z").status, "blocked",
                 id="a card under a blocked parent reads blocked"),
    pytest.param((card("F", status="done"), card("Y", blocked_by=("F",))), lambda board: board.show("Y").status, "todo",
                 id="a card behind a finished blocker reads todo"),
    pytest.param((card("F", status="merged"), card("Y", blocked_by=("F",))), lambda board: board.show("Y").status, "todo",
                 id="a card behind a merged blocker reads todo"),
    pytest.param((card("F", status="canceled"), card("Y", blocked_by=("F",))), lambda board: board.show("Y").status, "todo",
                 id="a card behind a canceled blocker reads todo"),
    pytest.param((card("F", status="archived"), card("Y", blocked_by=("F",))), lambda board: board.show("Y").status, "todo",
                 id="a card behind an archived blocker reads todo"),
    pytest.param((card("P"), card("C1", "P", status="done"), card("C2", "P", status="canceled"), card("Y", blocked_by=("P",))),
                 lambda board: board.show("Y").status, "todo", id="a card behind a blocker whose children are all released reads todo"),
    pytest.param((card("P"), card("C1", "P", status="done"), card("C2", "P"), card("Y", blocked_by=("P",))),
                 lambda board: board.show("Y").status, "blocked", id="a card behind a blocker with one child left reads blocked"),
    pytest.param((card("X"), card("Y", status="in_progress", blocked_by=("X",))), lambda board: board.show("Y").status,
                 "in_progress", id="a stored status other than todo is kept behind an unfinished blocker"),
    pytest.param((card("X"), card("Y", blocked_by=("X",))), lambda board: board.tree("Y").status, "blocked",
                 id="the tree shows the derived status"),
    pytest.param((card("P"), card("C", "P"), block("P", "C")), lambda board: board.show("P").status, "blocked",
                 id="a parent blocked by its own child reads blocked"),
    pytest.param((card("P"), card("C", "P"), block("P", "C")),
                 lambda board: (board.show("C").status, board.tree("P").children[0].status), ("blocked", "blocked"),
                 id="a child under a parent blocked by it reads blocked"),
    pytest.param((card("A"), card("B"), comment("B", "not mine")), lambda board: board.comment_list("A"), [],
                 id="comment_list of a card with no comments is empty"),
    pytest.param((card("A"), card("B"), card("Y"), blocks_descending("Y", "A", "B")),
                 lambda board: (board.show("Y").blocked_by, board.tree("Y").blocked_by),
                 lambda board: (sorted([board.ids["A"], board.ids["B"]]), sorted([board.ids["A"], board.ids["B"]])),
                 id="blocked_by lists the ids ascending"),
])
def test_the_real_board(board, given, when, then):
    seeded(board, *given)
    assert when(board) == expected(then, board)


@pytest.mark.parametrize("given, when, then", [
    pytest.param((), lambda board: board.show("nope"), ("no card, issue, or document with id nope", "CardNotFoundError"),
                 id="show of an unknown card"),
    pytest.param((), lambda board: board.show(""), ("no card, issue, or document with id ", "CardNotFoundError"),
                 id="show of an empty card id"),
    pytest.param((), lambda board: board.tree("nope"), ("no card with id nope", "CardNotFoundError"),
                 id="tree of an unknown card"),
    pytest.param((), lambda board: board.set_status("nope", "done"), ("no card with id nope", "CardNotFoundError"),
                 id="set_status of an unknown card"),
    pytest.param((), lambda board: board.set_status("nope", "blocked"), ("no card with id nope", "CardNotFoundError"),
                 id="set_status of an unknown card to blocked is refused for the card first"),
    pytest.param((card("T"),), lambda board: board.set_status("T", "blocked"),
                 ("status cannot be set to 'blocked' directly; it is derived", "InvalidStatusError"),
                 id="set_status to blocked"),
    pytest.param((), lambda board: board.comment_add("nope", "orphan"), ("no entity with id nope", "EntityNotFoundError"),
                 id="comment_add on an unknown card"),
    pytest.param((), lambda board: board.comment_add("nope", ""), ("no entity with id nope", "EntityNotFoundError"),
                 id="comment_add of an empty body on an unknown card is refused for the card first"),
    pytest.param((card("T"),), lambda board: board.comment_add("T", ""), ("comment body is empty", "EmptyCommentError"),
                 id="an empty comment body"),
    pytest.param((card("T"),), lambda board: board.comment_add("T", "  \n\t"), ("comment body is empty", "EmptyCommentError"),
                 id="a whitespace-only comment body"),
    pytest.param((), lambda board: board.comment_list("nope"), ("no entity with id nope", "EntityNotFoundError"),
                 id="comment_list of an unknown card"),
    pytest.param((card("T"),), lambda board: board.set_status("T", "shipped"),
                 (f"invalid card status 'shipped'; use one of {STATUSES}", "InvalidStatusError"),
                 id="set_status to a status outside the board's vocabulary"),
    pytest.param((card("T"),), lambda board: board.set_status("T", "MERGED"),
                 (f"invalid card status 'MERGED'; use one of {STATUSES}", "InvalidStatusError"),
                 id="set_status to a status of the vocabulary in another case"),
])
def test_the_real_board_refuses(board, given, when, then):
    seeded(board, *given)
    before = board.snapshot()
    with pytest.raises(RuntimeError) as raised:
        when(board)
    assert (refusal(raised.value), board.snapshot()) == (("BoardError", *then), before)


@pytest.mark.parametrize("given, when, then", [
    pytest.param((card("T"),), lambda board: (board.set_status("T", "in_progress").status, board.show("T").status),
                 ("in_progress", "in_progress"),
                 id="set_status is recorded and seen by a later show"),
    pytest.param((card("T"),), lambda board: (board.set_status("T", "done").model_dump(), board.show("T").status),
                 lambda board: ({"id": board.ids["T"], "title": "T", "status": "done", "parent_id": None, "description": None,
                                 "blocked_by": [], "created_at": board.created["T"]}, "done"),
                 id="set_status answers the card as it is after the write"),
    pytest.param((card("T"),),
                 lambda board: ([board.set_status("T", "done").status, board.set_status("T", "done").status],
                                board.show("T").status),
                 (["done", "done"], "done"),
                 id="set_status to the same value twice succeeds twice and is recorded twice"),
    pytest.param((card("T"),), lambda board: (board.set_status("T", "merged").status, board.show("T").status),
                 ("merged", "merged"),
                 id="set_status stores a status of the board's vocabulary"),
    pytest.param((card("X"), card("Y", status="in_progress", blocked_by=("X",))),
                 lambda board: (board.set_status("Y", "todo").status, board.show("Y").status), ("blocked", "blocked"),
                 id="set_status to todo behind an unfinished blocker answers blocked"),
])
def test_the_real_board_records_writes(board, given, when, then):
    seeded(board, *given)
    assert when(board) == expected(then, board)


def test_a_refused_write_changes_nothing(board):
    seeded(board, card("T"))
    with pytest.raises(RuntimeError):
        board.set_status("T", "blocked")
    with pytest.raises(RuntimeError):
        board.comment_add("T", " ")
    assert (board.show("T").status, board.comment_list("T")) == ("todo", [])


def test_comment_add_returns_a_new_id_and_lists_after_seeded_comments(board):
    seeded(board, card("T"), comment("T", "seeded", author="reviewer"))
    first = board.comment_add("T", "first")
    second = board.comment_add("T", "second", author="reviewer")
    assert isinstance(first, str) and first and first != second
    listed = board.comment_list("T")
    assert [(each.body, each.author) for each in listed] == [("seeded", "reviewer"), ("first", "unlit"), ("second", "reviewer")]
    assert [each.id for each in listed[1:]] == [first, second]


def test_writes_are_kept_in_call_order_across_kinds(board):
    seeded(board, card("T"))
    board.set_status("T", "in_progress")
    board.comment_add("T", "started")
    board.set_status("T", "done")
    assert (board.show("T").status, [(each.body, each.author) for each in board.comment_list("T")]) == (
        "done", [("started", "unlit")])


@pytest.mark.parametrize("body", [
    pytest.param(lambda marker: "  leading space\nsee [[other-card]]\n$(touch pwned)\n`echo x`\n\ttab, accents é, check ✓\n",
                 id="a body with a link and shell text"),
    pytest.param(hostile, id="a long hostile body"),
])
def test_a_comment_body_reaches_the_real_board_byte_for_byte(board, tmp_path, body):
    marker = tmp_path / "pwned"
    text = body(marker)
    seeded(board, card("T"))
    written = board.comment_add("T", text)
    listed = [(each.id, each.body, each.author) for each in board.comment_list("T")]
    assert (listed, marker.exists(), (board.home / "pwned").exists()) == ([(written, text, "unlit")], False, False)


def test_the_default_comment_author_is_unlit(board):
    seeded(board, card("T"), comment("T", "seeded"))
    board.comment_add("T", "written")
    assert [each.author for each in board.comment_list("T")] == ["unlit", "unlit"]


def test_the_same_comment_twice_is_two_comments(board):
    seeded(board, card("T"))
    first = board.comment_add("T", "same body")
    second = board.comment_add("T", "same body")
    assert (first != second, [each.id for each in board.comment_list("T")]) == (True, [first, second])


def test_roots_carries_a_blocked_by_edge_across_top_level_cards(board):
    seeded(board, card("M1"), card("A", "M1"), card("M2"), card("B", "M2"), block("B", "A"))
    nodes = board.roots()
    blocked = nodes[1].children[0]
    assert [board.shape(node) for node in nodes] == [("M1", [("A", [])]), ("M2", [("B", [])])]
    assert (board.names(blocked.blocked_by), blocked.status, nodes[0].children[0].blocked_by) == (["A"], "blocked", [])


@pytest.mark.parametrize("when", [
    pytest.param(lambda port, folder: port.show("x", repo_dir=folder), id="show outside a project"),
    pytest.param(lambda port, folder: port.tree("x", repo_dir=folder), id="tree outside a project"),
    pytest.param(lambda port, folder: port.roots(repo_dir=folder), id="roots outside a project"),
    pytest.param(lambda port, folder: port.set_status("x", "done", repo_dir=folder), id="set_status outside a project"),
])
def test_the_real_board_refuses_outside_a_project(board, tmp_path, when):
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    with pytest.raises(RuntimeError) as raised:
        when(board.port, folder)
    message = f"no registered project at or above {folder.resolve()}; run `unlit init` there"
    assert refusal(raised.value) == ("BoardError", message, "ProjectNotFoundError")


def test_show_of_an_issue_is_refused(board):
    board.open_issue("I")
    with pytest.raises(RuntimeError) as raised:
        board.show("I")
    assert refusal(raised.value) == ("BoardError", f"no card with id {board.ids['I']}", "CardNotFoundError")


def test_the_working_directory_is_the_board_when_repo_dir_is_none(board, tmp_path, monkeypatch):
    seeded(board, card("T"))
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    with pytest.raises(RuntimeError) as raised:
        board.port.show(board.ids["T"])
    inside = board.home / "sub"
    inside.mkdir()
    monkeypatch.chdir(inside)
    assert (raised.value.error_type, board.port.show(board.ids["T"]).id) == ("ProjectNotFoundError", board.ids["T"])


def test_a_later_show_sees_a_write_made_through_the_command_line(board):
    seeded(board, card("T"))
    before = board.show("T").status
    board.cli("update", board.ids["T"], "--status", "in_progress")
    assert (before, board.show("T").status) == ("todo", "in_progress")


def test_nothing_but_status_is_written(board):
    seeded(board, card("M"), card("S", "M"), card("T", "S"))
    before = [node.model_dump() for node in board.roots()]
    board.set_status("T", "in_progress")
    board.set_status("T", "done")
    after = [node.model_dump() for node in board.roots()]
    before[0]["children"][0]["children"][0]["status"] = "done"
    assert after == before


def test_the_write_lock_is_the_projects_cross_process_board_lock(board, data):
    with board.port.write_lock(board.home):
        inside = probe(data, board.home)
    assert (inside, probe(data, board.home)) == ("LockTimedOut", "LockHeld")


@pytest.mark.parametrize("spelling", [
    pytest.param(lambda home, tmp_path: (home / "x" / "..", tmp_path), id="through a path with dot-dot"),
    pytest.param(lambda home, tmp_path: (symlinked(home, tmp_path / "link"), tmp_path), id="through a symlink"),
    pytest.param(lambda home, tmp_path: (None, home), id="through the working directory"),
])
def test_every_spelling_of_the_repository_is_one_lock(board, data, tmp_path, spelling):
    repo, cwd = spelling(board.home, tmp_path)
    holder = hold(data, repo, cwd)
    try:
        busy = probe(data, board.home)
        let_go(holder)
    finally:
        reap(holder)
    assert (busy, probe(data, board.home)) == ("LockTimedOut", "LockHeld")


def test_the_write_lock_is_reentrant_and_set_status_inside_it_does_not_wait_on_itself(board, data):
    seeded(board, card("T"))
    held, release = threading.Event(), threading.Event()
    answered: list[str] = []

    def work() -> None:
        with board.port.write_lock(board.home), board.port.write_lock(board.home):
            answered.append(board.set_status("T", "done").status)
            held.set()
            release.wait(HANG_GUARD)

    worker = threading.Thread(target=work)
    worker.start()
    try:
        assert held.wait(HANG_GUARD)
        busy = probe(data, board.home)
    finally:
        release.set()
        worker.join(HANG_GUARD)
    assert (worker.is_alive(), answered, busy, probe(data, board.home)) == (False, ["done"], "LockTimedOut", "LockHeld")


def test_the_lock_is_free_after_a_board_error_inside_it(board, data):
    with pytest.raises(RuntimeError) as raised, board.port.write_lock(board.home):
        board.show("nope")
    assert (type(raised.value).__name__, probe(data, board.home)) == ("BoardError", "LockHeld")


def test_set_status_waits_for_another_process_holding_the_lock_and_reads_do_not(board, data):
    seeded(board, card("T"))
    written: list[str] = []
    read: list[tuple] = []
    holder = hold(data, board.home, board.home)
    try:
        writer = threading.Thread(target=lambda: written.append(board.set_status("T", "in_progress").status))
        writer.start()
        reader = threading.Thread(
            target=lambda: read.append((board.show("T").status, board.tree("T").status, [node.status for node in board.roots()])))
        reader.start()
        reader.join(HANG_GUARD)
        assert (reader.is_alive(), read, written) == (False, [("todo", "todo", ["todo"])], [])
        let_go(holder)
        writer.join(HANG_GUARD)
        assert (writer.is_alive(), written) == (False, ["in_progress"])
    finally:
        reap(holder)
    assert board.show("T").status == "in_progress"
