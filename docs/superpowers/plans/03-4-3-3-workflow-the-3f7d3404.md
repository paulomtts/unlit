# 03.4.3.3 workflow: the board adapter over the board module — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `BoardModuleBoard`, the `workflow` adapter that implements `BoardPort` over the `board` module's controller and
the `harness` module's `HoldProjectLock`, wired into the app as `App.workflow_board`, held to the in-memory fake case by
case, with `am`'s 70 board tests mapped.

**Architecture:** `unlit/modules/workflow/adapters/board_module_board.py` declares three private `Protocol`s (`_Board`,
`_Harness`, `_Paths`) for the little it calls, resolves every `repo_dir` through `_Paths.real_path`, sends one board
contract command per port call and translates the answer by a `match` over the result union: a success becomes the
port's record (`Card`, `CardNode`, a comment id, `BoardComment`s), every failure a `BoardError` worded as the `unlit`
command line words it. `write_lock` is a `contextmanager` that asks `HoldProjectLock(dir, "board", lock_timeout)` on
entry and enters the `LockHeld` handle, or raises the new `BoardLockError`. `set_status` sends its `UpdateCard` inside
`self.write_lock`. `build_app` builds one adapter over the app's `BoardController`, `HarnessController` and `LocalFiles`.

**Tech Stack:** Python 3.13, pydantic records, pytest, ruff, xarch (`uv run ...`).

**Spec:** `docs/superpowers/specs/03-4-3-3-workflow-the-3f7d3404.md` (card `3f7d3404`). Read it first; this plan argues
from it. Parent designs it names: `docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md` §3-§7,
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` §5-§7, `docs/project/board-contract.md`,
`docs/superpowers/specs/03-4-3-1-workflow-6cd37fc7.md`, `docs/superpowers/specs/03-4-3-2-harness-5c5fda84.md` §4.

## Global Constraints

- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` stay).
- Docstrings state the contract only (what a caller can rely on): no history, no implementation, no comparison with `am`.
- `workflow/adapters/` imports only its own `adapters/`, `application/ports/`, `domain/`, `kernel/`, `infra/` and any
  module's `contract/`; it never calls `Path.cwd`, `Path.resolve`, `.resolve()`, `os.environ` (its `uses.never`).
- `BoardError` has no `argv` and no `exit_code`. Every failure of an operation is a `BoardError`; a failure to take the
  write lock is a `BoardLockError`, never a `BoardError`.
- The engine speaks as `unlit`: where `am` wrote `brd` in a message, write `unlit`.
- Tests sit in the tier their folder gives them; no test reaches a private name; nothing skipped; no test asserts on the
  wall clock: a thread is joined, an event waited on, with the hang guard `HANG_GUARD = 30.0` only, never compared with
  a duration.
- The acceptance test imports only `unlit.bootstrap` (plus the standard library, `pytest` and `typer.testing`).
- `tests/scenario/` is frozen; the pinned `am` checkout `/home/mtts/Code/agent-manager-pin` is read, never edited.
- Never loosen the profile, a guard, a gate or an existing test. If a rule blocks the work, stop and say so.
- If a real-board case answers differently from the fake's case of the same id, stop and report it: the fix goes to the
  fake or the adapter, never a dropped case. (The planner ran every shared case's facts against the real controller on
  2026-12-03; all agree. The one known difference, the release rule, is in no shared case and is recorded as
  `test_board.md` Finding 6.)
- Never use `pkill`, `killall` or `kill` with a pattern. Stop a stuck test with `timeout` (for example
  `timeout 600 uv run pytest ...`).

## Review Focus

1. **A `with write_lock(...)` body that raises.** A reasonable person expects the lock handle to be left exactly once and
   the exception to come out unchanged. Pinned by `U::test_an_exception_in_the_body_propagates_and_leaves_the_lock_once`
   (Task 1) and `A::test_the_lock_is_free_after_a_board_error_inside_it` (Task 3).
2. **`set_status` when the lock is not had, or when the board refuses.** Nothing is sent without the lock; the lock is
   released after a refusal. Pinned by `U::test_set_status_sends_nothing_when_the_lock_is_not_had` and
   `U::test_set_status_leaves_the_lock_when_the_board_refuses` (Task 1).
3. **`repo_dir=None` after the working directory moved.** It means the working directory at the time of the call, not
   at construction. Pinned by `U::test_the_directory_is_resolved_at_each_call` (Task 1) and
   `A::test_the_working_directory_is_the_board_when_repo_dir_is_none` (Task 3, which changes directory between two calls
   on one adapter).
4. **A board answer variant nobody expected** (an issue's or a document's id given to `show`, a tree with no root or two,
   another project's card or entity). It must come back as a `BoardError` with the `unlit` wording, never as `None` or an
   `AttributeError`. Pinned by `U::test_a_board_failure_becomes_a_board_error`, one row per (operation, variant) (Task 1),
   and `A::test_show_of_an_issue_is_refused` (Task 3).
5. **A hostile comment body** (shell metacharacters, leading whitespace, tabs, non-ASCII, `[[links]]`, 5,000 characters).
   It reaches the board byte for byte and nothing runs it. Pinned by
   `U::test_comment_add_sends_the_author_and_the_body_as_given` (Task 1) and
   `A::test_a_comment_body_reaches_the_real_board_byte_for_byte` (Task 3, which also checks the file the body names is
   never created).

Abbreviations used across this plan: `U` is `tests/modules/workflow/adapters/test_board_module_board.py`; `A` is
`tests/acceptance/test_workflow_board.py`; `P` is `tests/modules/workflow/application/ports/test_board.py`; `E` is
`tests/modules/workflow/domain/test_errors.py`; `D` is `tests/modules/workflow/domain/test_board.py`; `S` is
`tests/modules/workflow/application/services/test_rollup.py`.

---

## File structure

| Path | Part / tier (checked with `uv run xarch where`) | Responsibility |
|---|---|---|
| `unlit/modules/workflow/domain/errors.py` | domain | add `BoardLockError` |
| `unlit/modules/workflow/application/ports/board.py` | ports | `write_lock` docstring: the last sentence only |
| `unlit/modules/workflow/adapters/board_module_board.py` (new) | adapters | `BoardModuleBoard`, private `_Board`, `_Harness`, `_Paths`, translation helpers |
| `unlit/bootstrap/app.py` | bootstrap | `App.workflow_board`, its construction |
| `tests/fakes/fake_board_port.py` | fake | the status vocabulary; `blocked_by` ascending |
| `tests/modules/workflow/domain/test_errors.py` | unit | `BoardLockError` |
| `tests/modules/workflow/adapters/test_board_module_board.py` (new) | unit | the adapter's translation over stubs |
| `tests/modules/workflow/application/ports/test_board.py` | integration | new and renamed fake cases |
| `tests/acceptance/test_workflow_board.py` (new) | acceptance | the wired adapter over the real board and the real lock |
| `docs/project/engine-test-map/test_board.md` (new) | docs | `am`'s 70 board tests, one contract on two boards |
| `docs/project/engine-test-map/test_rollup.md`, `steps_seam_rollup.md`, `test_fake_board.md`, `test_locks.md`, `README.md` | docs | findings and rows this card closes |
| `docs/project/engine-deviations.md` | docs | two sections |
| `docs/project/board-contract.md` | docs | brought in line with the real board |

Verified facts of the real board this plan relies on (from `unlit/modules/board/application/controller.py`,
`card_service.py`, `comment_service.py`, `unlit/cli/commands/board.py`, `comments.py`, and a run against the real
controller):

- `ShowCardResult = Shown | Viewed | Displayed | Outside | Missing | Escaped`;
  `ShowTreeResult = Grown | Outside | Missing | Foreign`;
  `UpdateCardResult = Updated | Outside | Missing | Foreign | Derived | Invalid | Cyclic`;
  `AddCommentResult = Commented | Outside | Anonymous | Nowhere | Alien | Mute | Blank`;
  `ListCommentsResult = Thread | Outside | Nowhere | Alien`.
- `show("")` → `Missing("")`; an unknown card set to `blocked` → `Missing`; `"shipped"` and `"MERGED"` → `Invalid`; an
  empty body on an unknown card → `Nowhere`; a whitespace-only body → `Blank`; `show` of an issue id → `Viewed`; every
  operation from a folder no project owns → `Outside(start)` with `start` the resolved folder.
- `CardDetail.blockers` and `CardTree.blockers` are ascending by id; `CardTree.children` oldest first.
- Blocking a parent on its own child is allowed, and both read `blocked`.
- A comment body with a dangling `[[other-card]]` is stored unchanged.
- `HoldProjectLock(repo_dir, name, timeout=None)`; answers `LockHeld(lock)`, `LockTimedOut(path, timeout)`,
  `LockRefused(kind, message)`. `LockHeld.lock` is entered once, on the holding thread.
- `LocalFiles.real_path(path)` is `path.resolve()`.

---

### Task 1: The adapter and its unit test

**Files:**
- Modify: `unlit/modules/workflow/domain/errors.py` (append after `BoardError`, end of file)
- Modify: `unlit/modules/workflow/application/ports/board.py:41-44` (the `write_lock` docstring)
- Create: `unlit/modules/workflow/adapters/board_module_board.py`
- Modify: `tests/modules/workflow/domain/test_errors.py` (import line and one new test at the end)
- Create: `tests/modules/workflow/adapters/test_board_module_board.py`

**Interfaces:**
- Consumes: `BoardPort`, `Card`, `CardNode`, `BoardComment`, `BoardError` (existing, `workflow`); the board contract
  (`unlit.modules.board.contract`); the harness contract (`unlit.modules.harness.contract`).
- Produces:
  - `BoardLockError(message: str, *, kind: str)` in `unlit/modules/workflow/domain/errors.py`, a `RuntimeError` with
    `.message`, `.kind`, `str(error) == message`; not a `BoardError`.
  - `BoardModuleBoard(board, harness, paths, lock_timeout: float | None = None)` in
    `unlit/modules/workflow/adapters/board_module_board.py`, a `BoardPort`: `show`, `tree`, `roots`, `set_status`,
    `comment_add`, `comment_list`, `write_lock(repo_dir: Path | None) -> Iterator[None]` (a `contextmanager`).
    Task 3 constructs it as `BoardModuleBoard(board, harness, files)`.

- [ ] **Step 1: Write the failing test of `BoardLockError`**

In `tests/modules/workflow/domain/test_errors.py`, add `BoardLockError` to the existing
`from unlit.modules.workflow.domain.errors import (...)` list (keep it alphabetical: `AgentPhaseFailed`, `BoardError`,
`BoardLockError`, ...; run `uv run ruff check --fix tests/modules/workflow/domain/test_errors.py` if the order is off),
and append:

```python
def test_a_board_lock_error_carries_its_message_and_kind_and_is_no_board_error():
    error = BoardLockError("m", kind="LockTimeoutError")
    assert (str(error), error.message, error.kind) == ("m", "m", "LockTimeoutError")
    assert (isinstance(error, RuntimeError), isinstance(error, BoardError)) == (True, False)
```

- [ ] **Step 2: Run it to verify it fails**

Run: `uv run pytest tests/modules/workflow/domain/test_errors.py -q`
Expected: collection error, `ImportError: cannot import name 'BoardLockError'`.

- [ ] **Step 3: Add `BoardLockError`**

Append to `unlit/modules/workflow/domain/errors.py`:

```python


class BoardLockError(RuntimeError):
    """The board's write lock was not taken, and nothing is held: `kind` names the lock's failure (`LockTimeoutError`
    when the wait ran out, or the class name of the error that refused it), `message` says why; `str(error)` is exactly
    `message`."""

    def __init__(self, message: str, *, kind: str) -> None:
        self.message = message
        self.kind = kind
        super().__init__(message)
```

- [ ] **Step 4: Run it to verify it passes**

Run: `uv run pytest tests/modules/workflow/domain/test_errors.py -q`
Expected: all pass.

- [ ] **Step 5: Change the port's `write_lock` docstring**

In `unlit/modules/workflow/application/ports/board.py`, replace

```python
        """The board's write lock for `repo_dir`, held with `with`: reentrant on one thread, exclusive across threads
        and processes. A failure to take it is raised as it is, never as a `BoardError`."""
```

with

```python
        """The board's write lock for `repo_dir`, held with `with`: reentrant on one thread, exclusive across threads
        and processes. A failure to take it is raised as a `BoardLockError` on entry, holding nothing, never as a
        `BoardError`."""
```

- [ ] **Step 6: Write the failing unit test of the adapter**

Create `tests/modules/workflow/adapters/test_board_module_board.py`:

```python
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
                 CardNode(id="m1", title="M1", status="todo", created_at=CREATED, children=[
                     CardNode(id="s1", title="S1", status="blocked", blocked_by=["x1"], created_at=CREATED, children=[
                         CardNode(id="a1", title="A1", status="todo", created_at=CREATED),
                         CardNode(id="b1", title="B1", status="todo", created_at=CREATED)])]),
                 id="tree answers the nodes nested in the board's order"),
    pytest.param(Grown(()), lambda port: port.roots(), [], id="roots of no tree is empty"),
    pytest.param(Grown((grown(stored("m1")), grown(stored("m2")))), lambda port: port.roots(),
                 [CardNode(id="m1", title="M1", status="todo", created_at=CREATED),
                  CardNode(id="m2", title="M2", status="todo", created_at=CREATED)],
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
```

- [ ] **Step 7: Run it to verify it fails**

Run: `uv run pytest tests/modules/workflow/adapters/test_board_module_board.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.workflow.adapters.board_module_board'`.

- [ ] **Step 8: Write the adapter**

Run `uv run xarch where unlit/modules/workflow/adapters/board_module_board.py` first (expected part: `adapters/ in module
'workflow'`). Create `unlit/modules/workflow/adapters/board_module_board.py`:

```python
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Protocol

from unlit.modules.board.contract import (
    AddComment,
    AddCommentResult,
    Alien,
    Anonymous,
    Blank,
    CardDetail,
    CardTree,
    Commented,
    Cyclic,
    Derived,
    Displayed,
    Escaped,
    Foreign,
    Grown,
    Invalid,
    ListComments,
    ListCommentsResult,
    Missing,
    Mute,
    Nowhere,
    Outside,
    Owner,
    ShowCard,
    ShowCardResult,
    Shown,
    ShowTree,
    ShowTreeResult,
    Thread,
    UpdateCard,
    UpdateCardResult,
    Updated,
    Viewed,
)
from unlit.modules.harness.contract import HoldProjectLock, HoldProjectLockResult, LockHeld, LockRefused, LockTimedOut
from unlit.modules.workflow.application.ports.board import BoardPort
from unlit.modules.workflow.domain.board import BoardComment, Card, CardNode
from unlit.modules.workflow.domain.errors import BoardError, BoardLockError

_LOCK_NAME = "board"
_STATUSES = "todo, in_progress, done, merged, canceled, archived"
_NOT_FOUND = {"card": "CardNotFoundError", "issue": "IssueNotFoundError", "document": "DocumentNotFoundError"}


class _Board(Protocol):
    def show(self, cmd: ShowCard) -> ShowCardResult: ...

    def tree(self, cmd: ShowTree) -> ShowTreeResult: ...

    def update(self, cmd: UpdateCard) -> UpdateCardResult: ...

    def add_comment(self, cmd: AddComment) -> AddCommentResult: ...

    def list_comments(self, cmd: ListComments) -> ListCommentsResult: ...


class _Harness(Protocol):
    def hold_project_lock(self, cmd: HoldProjectLock) -> HoldProjectLockResult: ...


class _Paths(Protocol):
    def real_path(self, path: Path) -> Path: ...


class BoardModuleBoard(BoardPort):
    """The `board` module's board, called in-process, with the `harness` module's project lock `board` as its write
    lock. `repo_dir` is made real at each call, the working directory when it is `None`; a failure carries the message
    and error type the `unlit` command line gives for the same answer. `lock_timeout` is the wait for the write lock, in
    seconds; `None` is the harness's default wait."""

    def __init__(self, board: _Board, harness: _Harness, paths: _Paths, lock_timeout: float | None = None) -> None:
        self._board = board
        self._harness = harness
        self._paths = paths
        self._lock_timeout = lock_timeout

    def show(self, card_id: str, *, repo_dir: Path | None = None) -> Card:
        match self._board.show(ShowCard(self._paths.real_path(_spelled(repo_dir)), card_id)):
            case Shown(detail):
                return _card(detail)
            case Viewed() | Displayed():
                raise BoardError(f"no card with id {card_id}", error_type="CardNotFoundError")
            case Outside(start):
                raise _outside(start)
            case Missing(missing_id):
                raise BoardError(f"no card, issue, or document with id {missing_id}", error_type="CardNotFoundError")
            case Escaped(path, root):
                raise BoardError(f"{path} is outside the project root {root}", error_type="PathOutsideProjectError")

    def tree(self, card_id: str, *, repo_dir: Path | None = None) -> CardNode:
        match self._board.tree(ShowTree(self._paths.real_path(_spelled(repo_dir)), card_id)):
            case Grown((tree,)):
                return _node(tree)
            case Grown(trees):
                raise BoardError(f"unlit tree {card_id} returned {len(trees)} where exactly one root was expected")
            case Outside(start):
                raise _outside(start)
            case Missing(missing_id):
                raise _missing(missing_id)
            case Foreign(foreign_id, owner):
                raise _foreign("card", foreign_id, owner)

    def roots(self, *, repo_dir: Path | None = None) -> list[CardNode]:
        match self._board.tree(ShowTree(self._paths.real_path(_spelled(repo_dir)), None)):
            case Grown(trees):
                return [_node(tree) for tree in trees]
            case Outside(start):
                raise _outside(start)
            case Missing(missing_id):
                raise _missing(missing_id)
            case Foreign(foreign_id, owner):
                raise _foreign("card", foreign_id, owner)

    def set_status(self, card_id: str, status: str, *, repo_dir: Path | None = None) -> Card:
        with self.write_lock(repo_dir):
            answer = self._board.update(
                UpdateCard(self._paths.real_path(_spelled(repo_dir)), card_id, None, None, status, None, False))
        match answer:
            case Updated(detail):
                return _card(detail)
            case Outside(start):
                raise _outside(start)
            case Missing(missing_id):
                raise _missing(missing_id)
            case Foreign(foreign_id, owner):
                raise _foreign("card", foreign_id, owner)
            case Derived():
                raise BoardError("status cannot be set to 'blocked' directly; it is derived", error_type="InvalidStatusError")
            case Invalid(invalid):
                raise BoardError(f"invalid card status {invalid!r}; use one of {_STATUSES}", error_type="InvalidStatusError")
            case Cyclic(child_id, parent_id):
                raise BoardError(f"setting {child_id}'s parent to {parent_id} would create a cycle", error_type="CycleError")

    def comment_add(self, card_id: str, body: str, *, author: str = "unlit", repo_dir: Path | None = None) -> str:
        match self._board.add_comment(AddComment(self._paths.real_path(_spelled(repo_dir)), card_id, body, author)):
            case Commented(comment):
                return comment.id
            case Outside(start):
                raise _outside(start)
            case Anonymous():
                raise BoardError("no comment author; pass --author or set $UNLIT_AUTHOR", error_type="NoAuthorError")
            case Nowhere(entity_id):
                raise _nowhere(entity_id)
            case Alien(entity_id, kind, owner):
                raise _foreign(kind, entity_id, owner)
            case Mute(kind):
                raise BoardError(f"{kind}s can't be commented on", error_type="NotCommentableError")
            case Blank():
                raise BoardError("comment body is empty", error_type="EmptyCommentError")

    def comment_list(self, card_id: str, *, repo_dir: Path | None = None) -> list[BoardComment]:
        match self._board.list_comments(ListComments(self._paths.real_path(_spelled(repo_dir)), card_id)):
            case Thread(comments):
                return [BoardComment(id=each.id, body=each.body, author=each.author) for each in comments]
            case Outside(start):
                raise _outside(start)
            case Nowhere(entity_id):
                raise _nowhere(entity_id)
            case Alien(entity_id, kind, owner):
                raise _foreign(kind, entity_id, owner)

    @contextmanager
    def write_lock(self, repo_dir: Path | None) -> Iterator[None]:
        lock = HoldProjectLock(self._paths.real_path(_spelled(repo_dir)), _LOCK_NAME, self._lock_timeout)
        match self._harness.hold_project_lock(lock):
            case LockHeld(held):
                with held:
                    yield
            case LockTimedOut(path, timeout):
                raise BoardLockError(f"timed out after {timeout}s waiting for the lock {path}", kind="LockTimeoutError")
            case LockRefused(kind, message):
                raise BoardLockError(message, kind=kind)


def _spelled(repo_dir: Path | None) -> Path:
    return Path(".") if repo_dir is None else repo_dir


def _card(detail: CardDetail) -> Card:
    card = detail.card
    return Card(id=card.id, title=card.title, status=detail.status, parent_id=card.parent_id, description=card.description,
                blocked_by=[each.id for each in detail.blockers], created_at=card.created_at)


def _node(tree: CardTree) -> CardNode:
    card = tree.card
    return CardNode(id=card.id, title=card.title, status=tree.status, description=card.description,
                    blocked_by=[each.id for each in tree.blockers], created_at=card.created_at,
                    children=[_node(child) for child in tree.children])


def _outside(start: str) -> BoardError:
    return BoardError(f"no registered project at or above {start}; run `unlit init` there", error_type="ProjectNotFoundError")


def _missing(card_id: str) -> BoardError:
    return BoardError(f"no card with id {card_id}", error_type="CardNotFoundError")


def _nowhere(entity_id: str) -> BoardError:
    return BoardError(f"no entity with id {entity_id}", error_type="EntityNotFoundError")


def _foreign(kind: str, item_id: str, owner: Owner) -> BoardError:
    return BoardError(f"no {kind} with id {item_id} in this project; it belongs to project {owner.name} ({owner.id})",
                      error_type=_NOT_FOUND[kind])
```

Notes for the implementer:
- `Thread(comments)` matches the first positional field only (`__match_args__` of a dataclass), so `rendered` is never
  read: the port answers the stored body.
- `Grown((tree,))` must come before `Grown(trees)`: the first arm takes exactly one tree.
- `write_lock` is the `contextmanager` itself: building it runs nothing, so `test_building_the_write_lock_asks_nothing`
  holds; the harness and the paths are asked on entry.
- If `uv run xarch check --strict` reports any finding on this file (for example a method it reads as only forwarding),
  follow its `fix:` line; do not touch the profile.

- [ ] **Step 9: Run the adapter's test to verify it passes**

Run: `uv run pytest tests/modules/workflow/adapters/test_board_module_board.py tests/modules/workflow/domain/test_errors.py -q`
Expected: all pass.

- [ ] **Step 10: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `ruff check` reports import order (`I001`), run `uv run ruff check --fix` and re-run the gates.

- [ ] **Step 11: Commit**

```bash
git add unlit/modules/workflow/domain/errors.py unlit/modules/workflow/application/ports/board.py \
  unlit/modules/workflow/adapters/board_module_board.py tests/modules/workflow/domain/test_errors.py \
  tests/modules/workflow/adapters/test_board_module_board.py
git commit -m "feat(workflow): the board adapter over the board module, its lock failure a BoardLockError"
```

---

### Task 2: The fake follows the board

**Files:**
- Modify: `tests/fakes/fake_board_port.py` (module constant after `START`; `FakeBoardPort` docstring; `set_status`;
  `card`; `node`)
- Modify: `tests/modules/workflow/application/ports/test_board.py` (`test_the_fake`, `test_the_fake_refuses`,
  `test_the_fake_records_writes` tables)

**Interfaces:**
- Consumes: `BoardError` (existing).
- Produces: `STATUSES` in `tests/fakes/fake_board_port.py`, the tuple
  `("todo", "in_progress", "done", "merged", "canceled", "archived")`; `FakeBoardPort.set_status` refuses any other
  value but `blocked` with `BoardError("invalid card status '<value>'; use one of todo, in_progress, done, merged,
  canceled, archived", error_type="InvalidStatusError")`, after the unknown-card and `blocked` checks, recording no
  write; `show` and `tree` answer `blocked_by` ascending by id. Task 3 repeats the new case ids on the real board.

- [ ] **Step 1: Write the failing cases**

In `tests/modules/workflow/application/ports/test_board.py`:

(a) Append to the list of `test_the_fake`, after the row `id="comment_list of a card with no comments is empty"`:

```python
    pytest.param((card("A"), card("B"), card("Y", blocked_by=("B", "A"))),
                 lambda board: (board.show("Y").blocked_by, board.tree("Y").blocked_by), (["A", "B"], ["A", "B"]),
                 id="blocked_by lists the ids ascending"),
```

(b) Append to the list of `test_the_fake_refuses`, after the row `id="comment_list of an unknown card"`:

```python
    pytest.param((card("T"),), lambda board: board.set_status("T", "shipped"),
                 ("invalid card status 'shipped'; use one of todo, in_progress, done, merged, canceled, archived",
                  "InvalidStatusError"),
                 id="set_status to a status outside the board's vocabulary"),
    pytest.param((card("T"),), lambda board: board.set_status("T", "MERGED"),
                 ("invalid card status 'MERGED'; use one of todo, in_progress, done, merged, canceled, archived",
                  "InvalidStatusError"),
                 id="set_status to a status of the vocabulary in another case"),
```

(c) In `test_the_fake_records_writes`, rename the id `"set_status stores any status but blocked"` to
`"set_status stores a status of the board's vocabulary"` (the row itself, `merged`, is unchanged).

- [ ] **Step 2: Run them to verify the new ones fail**

Run: `uv run pytest tests/modules/workflow/application/ports/test_board.py -q`
Expected: 3 failures: `test_the_fake[blocked_by lists the ids ascending]` (`(['B', 'A'], ['B', 'A']) != (['A', 'B'], ['A', 'B'])`),
and the two new `test_the_fake_refuses` rows (`DID NOT RAISE`).

- [ ] **Step 3: Change the fake**

In `tests/fakes/fake_board_port.py`:

(a) After the `START` constant and its docstring, add:

```python

STATUSES = ("todo", "in_progress", "done", "merged", "canceled", "archived")
"""The statuses `set_status` stores, matched exactly, as the board's; `blocked` is derived, never stored."""
```

(b) Replace the first paragraph of the `FakeBoardPort` docstring

```python
    """One in-memory board. `repo_dir` selects nothing.
```

with

```python
    """One in-memory board. `repo_dir` selects nothing. `set_status` stores only a status of `STATUSES`, and `show` and
    `tree` answer `blocked_by` ascending by id, as the board does.
```

(c) Replace `set_status` with:

```python
    def set_status(self, card_id: str, status: str, *, repo_dir: Path | None = None) -> Card:
        self.record("set_status", repo_dir)
        stored = self.require_card(card_id)
        if status == "blocked":
            raise BoardError("status cannot be set to 'blocked' directly; it is derived", error_type="InvalidStatusError")
        if status not in STATUSES:
            raise BoardError(f"invalid card status {status!r}; use one of {', '.join(STATUSES)}",
                             error_type="InvalidStatusError")
        stored.status = status
        self.writes.append(("set_status", card_id, status))
        return self.card(stored)
```

(d) In `card`, replace `blocked_by=list(stored.blocked_by),` with `blocked_by=sorted(stored.blocked_by),`; in `node`, the
same replacement.

`add_card` keeps storing any seeded status but `blocked` (the rollup tests seed `MERGED` and `Canceled`); only
`set_status` is tightened.

- [ ] **Step 4: Run the fake's tests and every user of the fake**

Run: `uv run pytest tests/modules/workflow/application/ports/test_board.py tests/modules/workflow/application/services -q`
Expected: all pass (the rollup service tests and the rollup replay seed out-of-vocabulary statuses only through
`add_card`, and their `set_status` calls use `todo`, `in_progress`, `done`, `merged`, `canceled`, `archived`).

- [ ] **Step 5: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add tests/fakes/fake_board_port.py tests/modules/workflow/application/ports/test_board.py
git commit -m "test(workflow): the fake board refuses a status outside the vocabulary and lists blockers ascending"
```

---

### Task 3: The wiring and the acceptance test

**Files:**
- Modify: `unlit/bootstrap/app.py` (import block; `App` dataclass; `build_app`)
- Create: `tests/acceptance/test_workflow_board.py`

**Interfaces:**
- Consumes: `BoardModuleBoard(board, harness, paths, lock_timeout=None)` (Task 1); `BoardLockError` (Task 1); the case ids
  of `P` (Task 2).
- Produces: `App.workflow_board: BoardModuleBoard`, built by `build_app` over the app's `BoardController`,
  `HarnessController` and `LocalFiles`, `lock_timeout` left at `None`. The acceptance test names Task 4's map refers to
  (listed at the end of this task).

- [ ] **Step 1: Write the failing acceptance test**

Run `uv run xarch where tests/acceptance/test_workflow_board.py` first (expected: acceptance tier, imports only
`bootstrap/`, test code only from `tests/acceptance/`). Create `tests/acceptance/test_workflow_board.py`:

```python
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
```

Notes for the implementer:
- `pytest.raises(RuntimeError)`: `BoardError` and `BoardLockError` cannot be imported here (acceptance imports only
  `bootstrap/`); the class is checked by name. `BoardError` is a `RuntimeError`.
- `written == []` in the lock-5 assertion holds because the holder still has the lock: the writer cannot have written.
- A child's stderr is not captured, so an import error in `_HOLDER` or `_PROBE` shows in the pytest output.
- If a real-board case fails where the same case passes on the fake, stop: that is a disagreement between the boards,
  and the plan's rule (Global Constraints) applies. Report it; do not drop or loosen the case.

- [ ] **Step 2: Run it to verify it fails**

Run: `timeout 600 uv run pytest tests/acceptance/test_workflow_board.py -q -x`
Expected: FAIL with `AttributeError: 'App' object has no attribute 'workflow_board'`.

- [ ] **Step 3: Wire the adapter**

In `unlit/bootstrap/app.py`:

(a) Add the import, in sorted position after the `unlit.modules.runstore...` imports block (after
`from unlit.modules.runstore.domain.store_layout import StoreLayout`):

```python
from unlit.modules.workflow.adapters.board_module_board import BoardModuleBoard
```

(b) Add the field at the end of `App`:

```python
    harness: HarnessController
    workflow_board: BoardModuleBoard
```

(c) In `build_app`, after `harness = _harness(...)` add

```python
    workflow_board = BoardModuleBoard(board, harness, files)
```

and pass `workflow_board=workflow_board,` as the last argument of `App(...)` (after `harness=harness,`).

- [ ] **Step 4: Run the acceptance test to verify it passes**

Run: `timeout 600 uv run pytest tests/acceptance/test_workflow_board.py -q`
Expected: all pass (about 60 tests).

- [ ] **Step 5: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. `uv run python -m pytest tests/architecture/test_no_wall_clock.py -q` is part of the first gate;
it must stay green (the file reads no clock and asserts no duration).

- [ ] **Step 6: Commit**

```bash
git add unlit/bootstrap/app.py tests/acceptance/test_workflow_board.py
git commit -m "feat(bootstrap): wire the workflow board adapter, proved against the real board and lock"
```

Test names Task 4's maps refer to (all in `A`): `test_the_real_board`, `test_the_real_board_refuses`,
`test_the_real_board_records_writes`, `test_a_refused_write_changes_nothing`,
`test_comment_add_returns_a_new_id_and_lists_after_seeded_comments`, `test_writes_are_kept_in_call_order_across_kinds`,
`test_a_comment_body_reaches_the_real_board_byte_for_byte`, `test_the_default_comment_author_is_unlit`,
`test_the_same_comment_twice_is_two_comments`, `test_roots_carries_a_blocked_by_edge_across_top_level_cards`,
`test_the_real_board_refuses_outside_a_project`, `test_show_of_an_issue_is_refused`,
`test_the_working_directory_is_the_board_when_repo_dir_is_none`,
`test_a_later_show_sees_a_write_made_through_the_command_line`, `test_nothing_but_status_is_written`,
`test_the_write_lock_is_the_projects_cross_process_board_lock`, `test_every_spelling_of_the_repository_is_one_lock`,
`test_the_write_lock_is_reentrant_and_set_status_inside_it_does_not_wait_on_itself`,
`test_the_lock_is_free_after_a_board_error_inside_it`,
`test_set_status_waits_for_another_process_holding_the_lock_and_reads_do_not`.

---

### Task 4: Docs

**Files:**
- Create: `docs/project/engine-test-map/test_board.md`
- Modify: `docs/project/engine-test-map/test_rollup.md` (Finding 1; the `Abbreviations` line of `## Tests`; rows `:644`,
  `:669`, `:710`, `:718`)
- Modify: `docs/project/engine-test-map/steps_seam_rollup.md` (Finding 1)
- Modify: `docs/project/engine-test-map/test_fake_board.md` (Finding 1; a new Finding 2; the renamed `## Added` row; three
  new `## Added` rows)
- Modify: `docs/project/engine-test-map/test_locks.md` (Finding 4)
- Modify: `docs/project/engine-test-map/README.md` (milestone 3 Finding 6, its second statement only)
- Modify: `docs/project/engine-deviations.md` (two sections at the end)
- Modify: `docs/project/board-contract.md` (sections 2 to 6, wording only)

**Interfaces:**
- Consumes: the test names of Tasks 1 to 3, the commit of Task 1.
- Produces: nothing code uses. The meta-tests `tests/architecture/test_map_rows_name_real_tests.py` and
  `tests/architecture/test_findings_name_their_closing.py` check every table row and finding written here.

- [ ] **Step 1: Find the commit of Task 1**

Run: `git log --format=%h -1 --grep='the board adapter over the board module'`
Expected: one short hash. Use it below wherever `<task-1 commit>` appears (that marker is the only text to substitute).

- [ ] **Step 2: Write `docs/project/engine-test-map/test_board.md`**

```markdown
# Test map: `am` `tests/test_board.py`

Source: `am` at `74cc2a0`, `tests/test_board.py` (70 test functions). Card `3f7d3404`.

`am`'s `board.py` ran the `brd` binary: it built an argv, ran it with the body on stdin, and decoded the JSON envelope
it printed. `BoardModuleBoard` (`unlit/modules/workflow/adapters/board_module_board.py`) calls the `board` module's
controller in-process and translates its result variants, so every test of argv building, of the process, of stdin
and of the envelope is `left`: an in-process board has no argv, no process and no envelope. The tests `am` ran against
a real `brd` are reshaped into tests of the wired adapter against the real board module and the real lock
(`tests/acceptance/test_workflow_board.py`), and into tests of the adapter's translation over stubs
(`tests/modules/workflow/adapters/test_board_module_board.py`).

Abbreviations: `A` is `tests/acceptance/test_workflow_board.py`; `U` is
`tests/modules/workflow/adapters/test_board_module_board.py`; `P` is
`tests/modules/workflow/application/ports/test_board.py`; `D` is `tests/modules/workflow/domain/test_board.py`; `E` is
`tests/modules/workflow/domain/test_errors.py`.

## Findings

1. The fake and the real board share one contract by case, not by code: the same case ids run in `P` (integration,
   over the fake) and in `A` (acceptance, over the wired adapter), and the meta-test proves every row of
   `## One contract, two boards` names tests that exist. One table run on both boards is impossible under the profile:
   an acceptance test may import test code only from `tests/acceptance/` and no fake, an integration test no bootstrap.
   A case added to one side and not the other is caught only in review. Milestone 4, the maintainer's call.
2. The workflow controller use case "write a card's status and roll it up" (milestone design §8) is not in this card:
   no command reaches `workflow` yet, and an acceptance test may build no `workflow` command. Until it lands the rollup
   runs over the real board in no test: the rollup's use of the lock is proved over the fake
   ([test_rollup.md](test_rollup.md)) and the adapter's lock over the real board (`A`). Milestone 4, the maintainer's
   call (story S7 or milestone 5).
3. `show` of an issue's or a document's id is refused by the adapter as `CardNotFoundError`, where `am` answered the
   issue as a card; see [engine-deviations.md](../engine-deviations.md). None, by design.
4. A comment body holding `[[card-id]]` also makes a link ref on the real board; the port's records carry no refs, and
   no engine code reads them. None, by design.
5. The wired adapter waits the harness's default ten minutes for the lock; no setting changes it, so a zero wait is
   proved only on the adapter over a stub harness (`U`). Milestone 5.
6. The fake's release rule is narrower than the board's: the fake releases a blocker only when it reads `done` and
   ignores a blocker id it does not hold, where the board also releases a blocker card that reads `merged`, `canceled`
   or `archived` or whose children are all released, and holds a card back on a blocker id it does not hold. No shared
   case depends on the difference; `a blocker not on the board is ignored` runs on the fake only, since the board
   refuses to seed an unknown blocker. Milestone 4, the maintainer's call.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `board.py`: `show`, `tree`, `roots`, `set_status`, `comment_add`, `comment_list`, `write_lock` | `BoardModuleBoard` in `unlit/modules/workflow/adapters/board_module_board.py`, implementing `BoardPort` |
| `board.py`: `BoardError` | `unlit/modules/workflow/domain/errors.py`, without `argv` and `exit_code` |
| `locks.LockTimeoutError`, `locks.LockOrderError` raised by `write_lock` | `BoardLockError` in `unlit/modules/workflow/domain/errors.py`, its `kind` the class name; see [engine-deviations.md](../engine-deviations.md) |
| `models.Card`, `models.CardNode`, `board.BoardComment` | `Card`, `CardNode`, `BoardComment` in `unlit/modules/workflow/domain/board.py` |
| `board.py`: `WRITE_LOCK` | the in-process layer of the harness's project lock (`ProcessLock`, [test_locks.md](test_locks.md)) |
| `board.py`: `run_brd`, `_run`, `BRD`, `show_argv`, `tree_argv`, `roots_argv`, `set_status_argv`, `comment_add_argv`, `comment_list_argv`, `_decode`, `_validated` | none: an in-process board has no argv, no process and no envelope |

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_show_argv_is_a_list_of_plain_arguments:23` | left | | an in-process board has no argv |
| `test_tree_argv_is_a_list_of_plain_arguments:27` | left | | an in-process board has no argv |
| `test_set_status_argv_uses_brd_update_with_a_status_option:31` | left | | an in-process board has no argv |
| `test_every_builder_returns_a_list_of_strings:51` | left | | an in-process board has no argv |
| `test_shell_metacharacters_stay_inside_one_argv_element:57` | left | | an in-process board has no argv; the body reaching the board unchanged is `A::test_a_comment_body_reaches_the_real_board_byte_for_byte` |
| `test_missing_brd_on_path_raises_board_error:71` | left | | an in-process board has no process |
| `test_non_zero_exit_with_no_stdout_reports_stderr_and_the_exit_code:82` | left | | an in-process board has no process |
| `test_run_returns_the_completed_process_on_success:96` | left | | an in-process board has no process |
| `test_run_invokes_brd_in_the_given_repo_dir:105` | reshaped | `U::test_every_operation_asks_the_board_in_the_resolved_directory` | the directory is the command's `cwd`, made real |
| `test_board_never_uses_a_shell:115` | left | | an in-process board has no argv |
| `test_decode_returns_the_data_of_an_ok_envelope:135` | left | | an in-process board has no envelope |
| `test_decode_raises_board_error_carrying_brds_own_message:148` | reshaped | `U::test_a_board_failure_becomes_a_board_error` | the message and error type are the `unlit` command line's for the same result, one row per variant |
| `test_decode_tolerates_an_error_envelope_without_a_message:163` | left | | an in-process board has no envelope |
| `test_non_json_stdout_raises_board_error_not_a_json_decode_error:178` | left | | an in-process board has no envelope |
| `test_json_that_is_not_an_envelope_raises_board_error:188` | left | | an in-process board has no envelope |
| `test_a_non_zero_exit_is_an_error_even_behind_an_ok_envelope:194` | left | | an in-process board has no envelope |
| `test_an_ok_envelope_with_no_data_raises_board_error:207` | left | | an in-process board has no envelope |
| `test_data_missing_a_required_field_raises_board_error:221` | left | | an in-process board has no payload to decode |
| `test_unknown_extra_fields_in_data_are_tolerated:229` | reshaped | `D::test_an_unknown_key_is_ignored` | the records still ignore unknown keys; the adapter builds them from the board's own values |
| `test_show_reads_a_card_from_a_real_board:277` | reshaped | `A::test_the_real_board[show returns the seeded card]` | the whole record is compared |
| `test_show_reports_a_top_level_card_with_no_parent:292` | reshaped | `A::test_the_real_board_records_writes[set_status answers the card as it is after the write]` | a top-level card's `parent_id` is `None` |
| `test_show_of_a_nonexistent_card_raises_board_error_with_brds_message:299` | reshaped | `A::test_the_real_board_refuses[show of an unknown card]` | no `exit_code`, no `argv` |
| `test_show_outside_a_brd_project_raises_board_error:309` | reshaped | `A::test_the_real_board_refuses_outside_a_project[show outside a project]` | the whole message is asserted |
| `test_tree_returns_the_root_node_not_a_list:323` | reshaped | `A::test_the_real_board[tree nests children in creation order]`, `U::test_a_board_answer_becomes_the_ports_record[tree answers the nodes nested in the board's order]` | |
| `test_tree_preserves_milestone_story_subtask_nesting:334` | reshaped | `A::test_the_real_board[tree nests children in creation order]` | |
| `test_tree_rooted_at_a_leaf_has_no_children:350` | reshaped | `A::test_the_real_board[tree nests children in creation order]` | the leaves' `children` are `[]` |
| `test_tree_does_not_re_sort_or_re_parent_what_brd_returned:359` | reshaped | `A::test_the_real_board[tree nests children in creation order]`, `U::test_a_board_answer_becomes_the_ports_record[tree answers the nodes nested in the board's order]` | the board's order, compared whole |
| `test_tree_requires_exactly_one_root:380` | reshaped | `U::test_a_board_failure_becomes_a_board_error[tree answered by no root]`, `U::test_a_board_failure_becomes_a_board_error[tree answered by two roots]` | a bare object cannot come back from an in-process board |
| `test_set_status_moves_the_status_and_a_later_show_sees_it:412` | reshaped | `A::test_the_real_board_records_writes[set_status is recorded and seen by a later show]` | |
| `test_set_status_is_idempotent:423` | reshaped | `A::test_the_real_board_records_writes[set_status to the same value twice succeeds twice and is recorded twice]` | |
| `test_set_status_round_trips_through_the_model_types:439` | reshaped | `A::test_the_real_board_records_writes[set_status answers the card as it is after the write]` | |
| `test_set_status_of_a_nonexistent_card_raises_board_error:454` | reshaped | `A::test_the_real_board_refuses[set_status of an unknown card]` | no `exit_code`, no `argv` |
| `test_set_status_blocked_propagates_brds_own_rejection:469` | reshaped | `A::test_the_real_board_refuses[set_status to blocked]` | the whole message is asserted |
| `test_write_lock_is_reentrant:479` | reshaped | `A::test_the_write_lock_is_reentrant_and_set_status_inside_it_does_not_wait_on_itself`, `U::test_nested_write_locks_ask_the_harness_twice_and_leave_both` | |
| `test_set_status_waits_for_the_board_write_lock:491` | reshaped | `A::test_set_status_waits_for_another_process_holding_the_lock_and_reads_do_not`, `U::test_set_status_sends_the_update_while_holding_the_lock` | the holder is another process; no join timeout is compared |
| `test_reads_do_not_wait_for_the_board_write_lock:519` | reshaped | `A::test_set_status_waits_for_another_process_holding_the_lock_and_reads_do_not`, `U::test_reads_and_comments_ask_for_no_lock` | |
| `test_a_lone_set_status_refuses_while_another_process_holds_the_board_lock:540` | reshaped | `U::test_a_lock_not_had_raises_a_board_lock_error_on_entry_holding_nothing`, `U::test_set_status_sends_nothing_when_the_lock_is_not_had`, `A::test_the_write_lock_is_the_projects_cross_process_board_lock` | the wired adapter takes no zero wait (Finding 5); a timeout is a `BoardLockError` |
| `test_brd_update_survives_concurrent_writers:572` | left | | it runs `brd update` from eight threads past `board.py`: the board module's own concurrency is phase 02's |
| `test_nothing_but_status_is_ever_written_to_the_board:620` | reshaped | `A::test_nothing_but_status_is_written` | the storage listing is not carried: the board's files are the board module's |
| `test_show_and_tree_carry_blocked_by_and_created_at_from_a_real_board:672` | reshaped | `A::test_the_real_board[show keeps the blocked_by ids]`, `A::test_the_real_board[blocked_by lists the ids ascending]`, `A::test_the_real_board[show returns the seeded card]`, `A::test_the_real_board[the tree shows the derived status]` | |
| `test_show_passes_status_and_blocked_by_through_after_the_blocker_is_done:710` | reshaped | `A::test_the_real_board[a card behind a finished blocker reads todo]` | |
| `test_roots_of_an_empty_board_is_an_empty_list:725` | reshaped | `A::test_the_real_board[roots of an empty board is empty]` | |
| `test_roots_returns_every_milestone_with_children_nested:731` | reshaped | `A::test_the_real_board[roots lists every top-level card with its children]` | |
| `test_roots_carries_a_cross_milestone_blocked_by_edge:762` | reshaped | `A::test_roots_carries_a_blocked_by_edge_across_top_level_cards` | |
| `test_census_from_a_real_board:783` | left | | `census` is `runs`', milestone 5; its `roots` part is the rows `:731` and `:762` |
| `test_roots_outside_a_brd_project_raises_board_error:842` | reshaped | `A::test_the_real_board_refuses_outside_a_project[roots outside a project]` | no `argv` |
| `test_roots_requires_a_list_of_roots:856` | left | | an in-process board has no payload to decode |
| `test_comment_add_returns_the_new_comments_id:890` | reshaped | `A::test_comment_add_returns_a_new_id_and_lists_after_seeded_comments` | the default author is `unlit` |
| `test_comment_add_passes_an_explicit_author:903` | reshaped | `A::test_comment_add_returns_a_new_id_and_lists_after_seeded_comments`, `U::test_comment_add_sends_the_author_and_the_body_as_given` | |
| `test_comment_add_on_an_unknown_card_raises_board_error:914` | reshaped | `A::test_the_real_board_refuses[comment_add on an unknown card]` | no `exit_code`, no `argv` |
| `test_comment_add_of_a_blank_body_raises_brds_own_rejection:932` | reshaped | `A::test_the_real_board_refuses[a whitespace-only comment body]` | nothing is listed after |
| `test_comment_add_requires_an_object_with_a_string_id:946` | left | | an in-process board has no payload to decode |
| `test_comment_list_of_a_card_with_no_comments_is_empty:983` | reshaped | `A::test_the_real_board[comment_list of a card with no comments is empty]` | |
| `test_comment_list_returns_comments_oldest_first_with_their_authors:989` | reshaped | `A::test_comment_add_returns_a_new_id_and_lists_after_seeded_comments` | the ids `comment_add` answered are the ids listed |
| `test_a_long_hostile_body_round_trips_exactly_through_stdin:1009` | reshaped | `A::test_a_comment_body_reaches_the_real_board_byte_for_byte[a long hostile body]`, `U::test_comment_add_sends_the_author_and_the_body_as_given` | no stdin: the body is a value; the file it names is never created |
| `test_comment_list_on_an_unknown_card_raises_board_error:1024` | reshaped | `A::test_the_real_board_refuses[comment_list of an unknown card]` | no `exit_code`, no `argv` |
| `test_comment_list_includes_comments_am_did_not_write:1034` | reshaped | `A::test_comment_add_returns_a_new_id_and_lists_after_seeded_comments` | the other author's comment is written by `unlit comment add --author reviewer` |
| `test_comment_add_does_not_deduplicate:1051` | reshaped | `A::test_the_same_comment_twice_is_two_comments` | |
| `test_comment_list_is_scoped_to_one_card:1065` | reshaped | `A::test_the_real_board[comment_list of a card with no comments is empty]` | the comment on the other card is not listed |
| `test_comment_list_requires_a_list_of_comments:1075` | left | | an in-process board has no payload to decode |
| `test_comment_list_rejects_an_item_that_is_not_a_comment:1095` | left | | an in-process board has no payload to decode |
| `test_roots_argv_is_brd_tree_with_no_id:1108` | left | | an in-process board has no argv; `roots` sends `ShowTree(dir, None)`, `U::test_every_operation_asks_the_board_in_the_resolved_directory` |
| `test_comment_add_argv_reads_the_body_from_stdin:1112` | left | | an in-process board has no argv |
| `test_comment_add_argv_has_no_way_to_carry_a_body:1125` | left | | an in-process board has no argv |
| `test_comment_list_argv_is_brd_comment_list_with_the_card_id:1134` | left | | an in-process board has no argv |
| `test_comment_argv_keeps_shell_metacharacters_inside_one_element:1143` | left | | an in-process board has no argv |
| `test_run_pipes_input_to_the_process_stdin:1157` | left | | an in-process board has no process and no stdin |
| `test_board_comment_is_a_frozen_plain_dataclass:1166` | reshaped | `D::test_a_comment_keeps_only_its_id_body_and_author` | `BoardComment` is a pydantic record; its fields are proved, its frozenness is not carried |
| `test_every_public_function_runs_brd_through_the_run_brd_seam:1202` | left | | an in-process board has no `run_brd` seam |
| `test_fake_board_answers_every_argv_like_real_brd_for_the_same_card_tree:1272` | reshaped | `P::test_the_fake`, `A::test_the_real_board`, `P::test_the_fake_refuses`, `A::test_the_real_board_refuses`, `P::test_the_fake_records_writes`, `A::test_the_real_board_records_writes` | each case of the fake's tables is repeated on the real board under the same id: `## One contract, two boards` |

## Added

| verdict | `unlit` test | note |
|---|---|---|
| added | `U::test_a_board_answer_becomes_the_ports_record` | every success variant |
| added | `U::test_the_directory_is_resolved_at_each_call` | |
| added | `U::test_building_the_write_lock_asks_nothing` | |
| added | `U::test_the_write_lock_takes_the_board_lock_of_the_resolved_directory_on_entry` | the wait is passed as given, `None` and `0` included |
| added | `U::test_an_exception_in_the_body_propagates_and_leaves_the_lock_once` | |
| added | `U::test_set_status_leaves_the_lock_when_the_board_refuses` | |
| added | `E::test_a_board_lock_error_carries_its_message_and_kind_and_is_no_board_error` | |
| added | `A::test_show_of_an_issue_is_refused` | see Finding 3 |
| added | `A::test_the_working_directory_is_the_board_when_repo_dir_is_none` | the directory changes between two calls on one adapter |
| added | `A::test_a_later_show_sees_a_write_made_through_the_command_line` | nothing is cached |
| added | `A::test_the_real_board_refuses_outside_a_project[tree outside a project]` | |
| added | `A::test_the_real_board_refuses_outside_a_project[set_status outside a project]` | |
| added | `A::test_every_spelling_of_the_repository_is_one_lock` | |
| added | `A::test_the_lock_is_free_after_a_board_error_inside_it` | |
| added | `A::test_a_refused_write_changes_nothing` | |
| added | `A::test_writes_are_kept_in_call_order_across_kinds` | |
| added | `A::test_the_default_comment_author_is_unlit` | the app's own author is `osuser`, so only the adapter's default can give `unlit` |

## One contract, two boards

Each case of the fake's contract tables in `P`, with the test that runs it on each board. `both` runs under the same
id in `P` and `A`; `fake only` and `real only` say why the other board cannot run it.

| case | verdict | `unlit` test | note |
|---|---|---|---|
| show returns the seeded card | both | `P::test_the_fake[show returns the seeded card]`, `A::test_the_real_board[show returns the seeded card]` | |
| show keeps the blocked_by ids | both | `P::test_the_fake[show keeps the blocked_by ids]`, `A::test_the_real_board[show keeps the blocked_by ids]` | |
| tree nests children in creation order | both | `P::test_the_fake[tree nests children in creation order]`, `A::test_the_real_board[tree nests children in creation order]` | |
| a tree node carries no parent id | both | `P::test_the_fake[a tree node carries no parent id]`, `A::test_the_real_board[a tree node carries no parent id]` | |
| children are ordered by created_at, not insertion | fake only | `P::test_the_fake[children are ordered by created_at, not insertion]` | the board stamps `created_at` from its clock; a test cannot set it |
| roots lists every top-level card with its children | both | `P::test_the_fake[roots lists every top-level card with its children]`, `A::test_the_real_board[roots lists every top-level card with its children]` | |
| roots of an empty board is empty | both | `P::test_the_fake[roots of an empty board is empty]`, `A::test_the_real_board[roots of an empty board is empty]` | |
| a card behind an unfinished blocker reads blocked | both | `P::test_the_fake[a card behind an unfinished blocker reads blocked]`, `A::test_the_real_board[a card behind an unfinished blocker reads blocked]` | |
| a card under a blocked parent reads blocked | both | `P::test_the_fake[a card under a blocked parent reads blocked]`, `A::test_the_real_board[a card under a blocked parent reads blocked]` | |
| a card behind a finished blocker reads todo | both | `P::test_the_fake[a card behind a finished blocker reads todo]`, `A::test_the_real_board[a card behind a finished blocker reads todo]` | |
| a blocker not on the board is ignored | fake only | `P::test_the_fake[a blocker not on the board is ignored]` | the board refuses an unknown blocker, so it cannot be seeded (Finding 6) |
| a stored status other than todo is kept behind an unfinished blocker | both | `P::test_the_fake[a stored status other than todo is kept behind an unfinished blocker]`, `A::test_the_real_board[a stored status other than todo is kept behind an unfinished blocker]` | |
| the tree shows the derived status | both | `P::test_the_fake[the tree shows the derived status]`, `A::test_the_real_board[the tree shows the derived status]` | |
| a parent blocked by its own child reads blocked | both | `P::test_the_fake[a parent blocked by its own child reads blocked]`, `A::test_the_real_board[a parent blocked by its own child reads blocked]` | |
| a child under a parent blocked by it reads blocked | both | `P::test_the_fake[a child under a parent blocked by it reads blocked]`, `A::test_the_real_board[a child under a parent blocked by it reads blocked]` | |
| comment_list of a card with no comments is empty | both | `P::test_the_fake[comment_list of a card with no comments is empty]`, `A::test_the_real_board[comment_list of a card with no comments is empty]` | |
| blocked_by lists the ids ascending | both | `P::test_the_fake[blocked_by lists the ids ascending]`, `A::test_the_real_board[blocked_by lists the ids ascending]` | the real side blocks on the higher id first |
| show of an unknown card | both | `P::test_the_fake_refuses[show of an unknown card]`, `A::test_the_real_board_refuses[show of an unknown card]` | |
| show of an empty card id | both | `P::test_the_fake_refuses[show of an empty card id]`, `A::test_the_real_board_refuses[show of an empty card id]` | |
| tree of an unknown card | both | `P::test_the_fake_refuses[tree of an unknown card]`, `A::test_the_real_board_refuses[tree of an unknown card]` | |
| set_status of an unknown card | both | `P::test_the_fake_refuses[set_status of an unknown card]`, `A::test_the_real_board_refuses[set_status of an unknown card]` | |
| set_status of an unknown card to blocked is refused for the card first | both | `P::test_the_fake_refuses[set_status of an unknown card to blocked is refused for the card first]`, `A::test_the_real_board_refuses[set_status of an unknown card to blocked is refused for the card first]` | |
| set_status to blocked | both | `P::test_the_fake_refuses[set_status to blocked]`, `A::test_the_real_board_refuses[set_status to blocked]` | |
| comment_add on an unknown card | both | `P::test_the_fake_refuses[comment_add on an unknown card]`, `A::test_the_real_board_refuses[comment_add on an unknown card]` | |
| comment_add of an empty body on an unknown card is refused for the card first | both | `P::test_the_fake_refuses[comment_add of an empty body on an unknown card is refused for the card first]`, `A::test_the_real_board_refuses[comment_add of an empty body on an unknown card is refused for the card first]` | |
| an empty comment body | both | `P::test_the_fake_refuses[an empty comment body]`, `A::test_the_real_board_refuses[an empty comment body]` | |
| a whitespace-only comment body | both | `P::test_the_fake_refuses[a whitespace-only comment body]`, `A::test_the_real_board_refuses[a whitespace-only comment body]` | |
| comment_list of an unknown card | both | `P::test_the_fake_refuses[comment_list of an unknown card]`, `A::test_the_real_board_refuses[comment_list of an unknown card]` | |
| set_status to a status outside the board's vocabulary | both | `P::test_the_fake_refuses[set_status to a status outside the board's vocabulary]`, `A::test_the_real_board_refuses[set_status to a status outside the board's vocabulary]` | |
| set_status to a status of the vocabulary in another case | both | `P::test_the_fake_refuses[set_status to a status of the vocabulary in another case]`, `A::test_the_real_board_refuses[set_status to a status of the vocabulary in another case]` | |
| set_status is recorded and seen by a later show | both | `P::test_the_fake_records_writes[set_status is recorded and seen by a later show]`, `A::test_the_real_board_records_writes[set_status is recorded and seen by a later show]` | the real side reads back where the fake reads `writes` |
| set_status answers the card as it is after the write | both | `P::test_the_fake_records_writes[set_status answers the card as it is after the write]`, `A::test_the_real_board_records_writes[set_status answers the card as it is after the write]` | |
| set_status to the same value twice succeeds twice and is recorded twice | both | `P::test_the_fake_records_writes[set_status to the same value twice succeeds twice and is recorded twice]`, `A::test_the_real_board_records_writes[set_status to the same value twice succeeds twice and is recorded twice]` | |
| set_status stores a status of the board's vocabulary | both | `P::test_the_fake_records_writes[set_status stores a status of the board's vocabulary]`, `A::test_the_real_board_records_writes[set_status stores a status of the board's vocabulary]` | |
| set_status to todo behind an unfinished blocker answers blocked | both | `P::test_the_fake_records_writes[set_status to todo behind an unfinished blocker answers blocked]`, `A::test_the_real_board_records_writes[set_status to todo behind an unfinished blocker answers blocked]` | |
| a refused write changes nothing | both | `P::test_a_refused_write_changes_nothing`, `A::test_a_refused_write_changes_nothing` | |
| comment_add answers a new id and lists after seeded comments | both | `P::test_comment_add_returns_a_new_id_and_lists_after_seeded_comments`, `A::test_comment_add_returns_a_new_id_and_lists_after_seeded_comments` | |
| writes are kept in call order across kinds | both | `P::test_writes_are_kept_in_call_order_across_kinds`, `A::test_writes_are_kept_in_call_order_across_kinds` | |
| a comment body reaches the board byte for byte | both | `P::test_a_comment_body_reaches_the_fake_byte_for_byte`, `A::test_a_comment_body_reaches_the_real_board_byte_for_byte` | the real side also runs `am`'s long hostile body |
| the default comment author is unlit | both | `P::test_the_default_comment_author_is_unlit`, `A::test_the_default_comment_author_is_unlit` | |
| seeding is not recorded | fake only | `P::test_seeding_is_not_recorded`, `P::test_seeding_refuses` | the fake's own instruments |
| the write lock as the fake records it | fake only | `P::test_the_write_lock_is_reentrant_and_entered_once`, `P::test_the_write_lock_is_free_after_an_error_inside_it`, `P::test_the_write_lock_records_each_repo_dir`, `P::test_a_lock_error_raises_on_entry_and_holds_nothing`, `P::test_calls_say_whether_the_calling_thread_held_the_lock`, `P::test_call_dirs_hold_the_repo_dir_of_every_operation` | the fake's own instruments; the real lock is `A`'s lock tests |
| outside a project | real only | `A::test_the_real_board_refuses_outside_a_project` | the fake has no project |
| show of an issue is refused | real only | `A::test_show_of_an_issue_is_refused` | the fake holds no issue |
| the working directory is the board when repo_dir is none | real only | `A::test_the_working_directory_is_the_board_when_repo_dir_is_none` | `repo_dir` selects nothing on the fake |
| a later show sees a write made through the command line | real only | `A::test_a_later_show_sees_a_write_made_through_the_command_line` | the fake has no command line |
| nothing but status is written | real only | `A::test_nothing_but_status_is_written` | |
```

- [ ] **Step 3: Update `docs/project/engine-test-map/test_rollup.md`**

(a) Replace Finding 1 (the whole entry, lines 7-10) with:

```markdown
1. The cross-process exclusion of the board's write lock (another engine process holding it, one `flock` per
   resolved repository, the working directory when `repo_dir` is `None`) was proved by no test of card `6cd37fc7`: the
   rollup runs over `FakeBoardPort`, whose lock is one in-process `RLock`. The wired board's `write_lock` is the
   harness's cross-process project lock, proved over the real board module by the lock tests of `A`; the rollup itself
   still runs over the fake ([test_board.md](test_board.md), Finding 2). Closed by card `3f7d3404`.
```

(b) Replace the `Abbreviations` line of `## Tests`

```markdown
Abbreviations: `S` is `tests/modules/workflow/application/services/test_rollup.py`; `L` is
`tests/modules/workflow/application/logic/test_rollup.py`.
```

with

```markdown
Abbreviations: `S` is `tests/modules/workflow/application/services/test_rollup.py`; `L` is
`tests/modules/workflow/application/logic/test_rollup.py`; `A` is `tests/acceptance/test_workflow_board.py`; `U` is
`tests/modules/workflow/adapters/test_board_module_board.py`.
```

(c) Replace the four rows:

```markdown
| `test_a_rollup_waits_for_another_process_holding_the_board_lock:644` | reshaped | `A::test_set_status_waits_for_another_process_holding_the_lock_and_reads_do_not`, `S::test_every_board_call_of_a_rollup_is_made_under_the_write_lock` | the lock is proved on the adapter over the real board, the walk over the fake ([test_board.md](test_board.md), Finding 2) |
| `test_a_nested_rollup_walk_runs_every_brd_call_under_one_flock:669` | reshaped | `A::test_the_write_lock_is_reentrant_and_set_status_inside_it_does_not_wait_on_itself`, `S::test_every_board_call_of_a_rollup_is_made_under_the_write_lock` | the lock is proved on the adapter over the real board, the walk over the fake ([test_board.md](test_board.md), Finding 2) |
```

```markdown
| `test_a_failed_rollup_releases_the_board_flock:710` | reshaped | `A::test_the_lock_is_free_after_a_board_error_inside_it`, `S::test_the_lock_is_free_after_a_refused_rollup` | the lock is proved on the adapter over the real board, the walk over the fake ([test_board.md](test_board.md), Finding 2) |
| `test_the_board_lock_is_one_per_resolved_repository_and_defaults_to_the_cwd:718` | reshaped | `A::test_every_spelling_of_the_repository_is_one_lock`, `U::test_every_operation_asks_the_board_in_the_resolved_directory`, `S::test_the_lock_is_taken_for_the_repo_dir_given` | the service passes `repo_dir` as given; the adapter makes it real, the working directory when `None` |
```

(The row `:696` between `:669` and `:710` stays as it is.)

- [ ] **Step 4: Update `docs/project/engine-test-map/steps_seam_rollup.md`**

Replace Finding 1 (lines 22-24) with:

```markdown
1. The recorded lock was a real `flock` taken by `brd`'s caller; the replay runs against the fake's in-process lock,
   so it proves the walk holds the board's lock once, makes every call under it and releases it. That the wired
   board's lock keeps another process out is proved on the adapter over the real board module by the lock tests of
   `tests/acceptance/test_workflow_board.py` ([test_board.md](test_board.md)). Closed by card `3f7d3404`.
```

- [ ] **Step 5: Update `docs/project/engine-test-map/test_fake_board.md`**

(a) Replace Finding 1 with two entries:

```markdown
1. The fake is held to the real board case by case: every case of `P`'s tables that the real board can be seeded for
   runs again under the same id over the wired adapter in `tests/acceptance/test_workflow_board.py`, and the cases
   that run on one board only say why ([test_board.md](test_board.md), `## One contract, two boards`). Closed by card
   `3f7d3404`.
2. The fake stored any status but `blocked` and answered `blocked_by` in insertion order, where the board refuses a
   status outside `todo`, `in_progress`, `done`, `merged`, `canceled` and `archived` (matched exactly) and answers
   `blocked_by` ascending by id. The fake now does both, pinned by
   `P::test_the_fake_refuses[set_status to a status outside the board's vocabulary]` and
   `P::test_the_fake[blocked_by lists the ids ascending]`. Closed by card `3f7d3404`.
```

(b) In `## Added`, replace the row

```markdown
| added | `P::test_the_fake_records_writes[set_status stores any status but blocked]` | |
```

with

```markdown
| added | `P::test_the_fake_records_writes[set_status stores a status of the board's vocabulary]` | |
```

and append at the end of the `## Added` table:

```markdown
| added | `P::test_the_fake[blocked_by lists the ids ascending]` | Finding 2 |
| added | `P::test_the_fake_refuses[set_status to a status outside the board's vocabulary]` | Finding 2 |
| added | `P::test_the_fake_refuses[set_status to a status of the vocabulary in another case]` | Finding 2; `MERGED` |
```

- [ ] **Step 6: Update `docs/project/engine-test-map/test_locks.md` Finding 4**

Replace

```markdown
4. No caller takes the lock yet: the `workflow` board adapter's write lock and the git lock of milestone 4, and the
   outbox flush of milestone 5, are its callers. Until one lands, the bootstrap wiring of `HoldProjectLock` is exercised
   by no test. Milestones 4 and 5.
```

with

```markdown
4. The `workflow` board adapter `BoardModuleBoard` takes the lock (name `board`) through `HoldProjectLock`, and the lock
   tests of `tests/acceptance/test_workflow_board.py` exercise the bootstrap wiring of `HoldProjectLock` (card
   `3f7d3404`). The git lock of milestone 4 and the outbox flush of milestone 5 do not take it yet. Milestones 4 and 5.
```

- [ ] **Step 7: Update `docs/project/engine-test-map/README.md` milestone 3 Finding 6**

Replace

```markdown
   [test_locks.md, Finding 1](test_locks.md#findings) No caller takes the lock yet (the `workflow` board adapter and
   the git lock of milestone 4, the outbox flush of milestone 5), so the bootstrap wiring is exercised by no test.
   Milestones 4 and 5. [test_locks.md, Finding 4](test_locks.md#findings)
```

with

```markdown
   [test_locks.md, Finding 1](test_locks.md#findings) The `workflow` board adapter now takes the lock and its
   acceptance test exercises the bootstrap wiring (card `3f7d3404`); the git lock of milestone 4 and the outbox flush
   of milestone 5 do not take it yet. Milestones 4 and 5. [test_locks.md, Finding 4](test_locks.md#findings)
```

- [ ] **Step 8: Append two sections to `docs/project/engine-deviations.md`**

Append at the end of the file (substitute `<task-1 commit>` with the hash of Step 1):

```markdown

## The board's write lock fails as `BoardLockError`

- **`am`.** `board.write_lock(repo_dir)` returned a `ProcessLock`; `with` raised `LockTimeoutError` (`timed out after
  <timeout>s waiting for the lock <path>`) when the wait ran out, and `LockOrderError` when the thread held another
  project's lock.
- **`unlit`.** `BoardModuleBoard.write_lock` raises `BoardLockError(message, kind=...)` on entry, holding nothing:
  `kind` is `LockTimeoutError` with the same text for a timeout, or the class name of the error that refused the lock
  (`LockOrderError` among them) with that error's text. It is not a `BoardError`.
- **Differs from.** No recording (the steps seam has no lock step). The `unlit` pins are
  `tests/modules/workflow/adapters/test_board_module_board.py::test_a_lock_not_had_raises_a_board_lock_error_on_entry_holding_nothing`,
  `tests/modules/workflow/adapters/test_board_module_board.py::test_set_status_sends_nothing_when_the_lock_is_not_had`
  and `tests/modules/workflow/domain/test_errors.py::test_a_board_lock_error_carries_its_message_and_kind_and_is_no_board_error`.
- **Commit.** `<task-1 commit>`.
- **Milestone 5.** A caller that catches the board's lock failure catches `BoardLockError`; the printed text is
  unchanged.

## `show` of an issue or a document is refused

- **`am`.** `brd show <issue-id>` answered the issue, which `board.py` validated as a `Card` (an issue has an id, a
  title and a status), so `board.show` of an issue id answered a card.
- **`unlit`.** `BoardModuleBoard.show` of an issue's or a document's id raises `BoardError("no card with id <id>",
  error_type="CardNotFoundError")`.
- **Differs from.** No recording. The `unlit` pins are
  `tests/modules/workflow/adapters/test_board_module_board.py::test_a_board_failure_becomes_a_board_error` (its rows
  `show of an issue's id` and `show of a document's id`) and
  `tests/acceptance/test_workflow_board.py::test_show_of_an_issue_is_refused`.
- **Commit.** `<task-1 commit>`.
- **Milestone 5.** A run started on an issue's id fails at the card read.
```

- [ ] **Step 9: Bring `docs/project/board-contract.md` in line with the real board**

Make these replacements, and no other change (the structure stays):

(a) Section 2, replace
`` `status` is a free string in the board's own vocabulary: `todo`, `in_progress`, `done`, `blocked`. `blocked` is derived from unfinished blockers or a blocked parent; it is never stored. ``
with
`` `status` is a string of the board's vocabulary: the six stored statuses `todo`, `in_progress`, `done`, `merged`, `canceled`, `archived`, and `blocked`, which is derived from unfinished blockers or a blocked parent and never stored. ``

(b) Section 3, in the table row of `comment_add`, replace `` `author` (default `"am"`) `` with `` `author` (default `"unlit"`) ``.

(c) Section 3, replace the bullet
`` - `set_status` does not check the status string itself. Which values the board accepts is the board's rule. Setting `blocked` is refused by the fake (section 6); `board.py` does not say whether the board itself refuses it. ``
with
`` - `set_status` stores only one of the six stored statuses, matched exactly: the board refuses any other value (`InvalidStatusError`) and refuses `blocked`, which it derives. The fake refuses the same values (section 6). ``

(d) Section 3, replace the bullet
`` - An empty body is refused by the board; today's fake also refuses a body that is only whitespace. Whether the real board refuses a whitespace-only body is not in `board.py`. ``
with
`` - An empty body and a body that is only whitespace are both refused by the board (`EmptyCommentError`), and by the fake. ``

(e) Section 3, replace the bullet that starts `` - Failures where the board never answers properly are also `BoardError`s `` (the whole bullet) with
`` - The board is called in-process, so the failures of a command-line board (no program, no output, text that is not JSON, a malformed envelope) do not arise. ``

(f) Section 4, replace `Every failure surfaces as `BoardError`. Today it carries four fields.` with
`` Every failure surfaces as `BoardError`. It carries two fields, `message` and `error_type`; `argv` and `exit_code` are dropped (see [engine-deviations.md](engine-deviations.md)). ``
and in its table replace the `argv` row's last cell `yes` with `yes; dropped`, and the `exit_code` row's last cell `yes`
with `yes; dropped`.

(g) Section 4, replace
`` The values today's fake gives, as it mirrors the board (`board.py` itself names only `EntityNotFoundError`): ``
with
`` The values the board gives, and the fake with it: ``
and append two rows to that table:

```markdown
| a directory no project owns, on any operation (the board only) | `ProjectNotFoundError` |
| `set_status` to a status outside the six stored statuses | `InvalidStatusError` |
```

(h) Section 4, replace `` `argv` and `exit_code` only make sense for a command-line board. Whether they stay is decided in 3.7. `` with
`` `argv` and `exit_code` only make sense for a command-line board, and are dropped. ``
and replace `A lock timeout (section 5) is a different error and is not a `BoardError`.` with
`` A failure to take the write lock (section 5) is a `BoardLockError`, not a `BoardError`. ``

(i) Section 5, replace `If the lock cannot be taken in time, `LockTimeoutError` is raised and is not turned into a `BoardError`.` with
`` If the lock cannot be taken (the wait ran out, or the lock was refused), a `BoardLockError` is raised on entry, holding nothing: its `kind` is `LockTimeoutError` for a timeout, its message the lock's own, and it is never a `BoardError`. ``

(j) Section 6, replace
`` - It refuses an unknown card, setting `blocked`, and a blank comment body (empty or whitespace-only). Whether the real board refuses `blocked` is not in `board.py`. ``
with
`` - It refuses an unknown card, setting `blocked`, a status outside the six stored statuses (matched exactly), and a blank comment body (empty or whitespace-only), as the board does. ``
and after the bullet `` - It orders `tree`, `roots` and `comment_list` by creation time, oldest first. `` add
`` - It answers `blocked_by` ascending by id, as the board does. ``

(k) Section 6, append to the bullet that starts `` - It derives `blocked` only for a card whose stored status is `todo` `` the sentence
`` The board's release rule is wider (a blocker card reading `merged`, `canceled` or `archived`, or whose children are all released, also releases; an unknown blocker id holds back); see [engine-test-map/test_board.md](engine-test-map/test_board.md), Finding 6. ``

- [ ] **Step 10: Run the map meta-tests**

Run: `uv run pytest tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py -q`
Expected: all pass. If a row is reported, fix the row's test name to the one Tasks 1-3 defined (never remove the row or
change a verdict to `left` to silence it).

- [ ] **Step 11: Count the map**

Run: `grep -c '^| `test_' docs/project/engine-test-map/test_board.md` and
`grep -c '^def test_' /home/mtts/Code/agent-manager-pin/tests/test_board.py`
Expected: `70` and `70`.

- [ ] **Step 12: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 13: Commit**

```bash
git add docs/project/engine-test-map/test_board.md docs/project/engine-test-map/test_rollup.md \
  docs/project/engine-test-map/steps_seam_rollup.md docs/project/engine-test-map/test_fake_board.md \
  docs/project/engine-test-map/test_locks.md docs/project/engine-test-map/README.md \
  docs/project/engine-deviations.md docs/project/board-contract.md
git commit -m "docs(workflow): map am's board tests, close the lock findings and record the adapter's deviations"
```

---

## Self-review against the spec

**Spec coverage.**
- §1.1 the adapter, private `Protocol`s, contract-only imports → Task 1 Step 8.
- §1.2 `BoardLockError` and the port docstring → Task 1 Steps 1-5.
- §1.3 the fake follows the board (vocabulary, ascending `blocked_by`) → Task 2.
- §1.4 wiring `App.workflow_board` → Task 3 Step 3.
- §1.5 tests: unit (6.1) → Task 1 Step 6; errors (6.2) → Task 1 Step 1; acceptance (6.3) → Task 3 Step 1; fake cases
  (6.4) → Task 2 Step 1.
- §1.6 docs → Task 4 (7.1 Step 2; 7.2 Steps 3-7; 7.3 Step 8; 7.4 Step 9).
- §4.1 directory resolution at each call, `Path(".")` for `None` → `_spelled` and `real_path` in every method; pinned by
  `test_every_operation_asks_the_board_in_the_resolved_directory`, `test_the_directory_is_resolved_at_each_call`.
- §4.2 success and failure tables → `test_a_board_answer_becomes_the_ports_record` and
  `test_a_board_failure_becomes_a_board_error` (one row per (operation, variant), plus the `tree` root count and
  `show` of `Viewed`/`Displayed`). Facts the tests pin: unknown card before `blocked` and before an empty body, the
  whitespace body, a repeated status, reads and comments take no lock → `A` refuse rows and
  `test_reads_and_comments_ask_for_no_lock`.
- §4.3 the write lock (entry, exit once, exception through, timeout and refusal as `BoardLockError`, nesting, `set_status`
  under the lock, nothing sent without it) → Task 1 lock tests and Task 3 lock tests 1-5.
- §4.4 wiring with `lock_timeout=None` → Task 3 Step 3.
- §4.5 decisions: vocabulary and order in the fake (Task 2); `show` of an issue pinned on the adapter (Task 1 rows, Task 3
  `test_show_of_an_issue_is_refused`); unknown blocker and `created_at` order fake-only (Task 4 One contract table); the
  renamed case (Task 2 Step 1c, Task 4 Step 5b).
- §6.3 real-side tables under the fake's ids, standalone tests, real-only tests, the child-process lock tests → Task 3.
  The `am` `:540` zero-wait reshaping → `U` lock tests plus `A` lock 1, as the spec says.
- §6.4 new fake cases (`blocked_by` ascending; `shipped`; `MERGED`) and the rename; the rollup tests re-run → Task 2
  Step 4.
- §7.1 verdicts: every one of the 70 rows follows the spec's list; `:1166` is judged `reshaped` (the fields are proved by
  `D::test_a_comment_keeps_only_its_id_body_and_author`, frozenness noted as not carried). Findings 1-5 as the spec
  words them, each closing in a form the meta-test accepts (`Milestone 4, the maintainer's call` for the spec's
  "the maintainer's call"). Finding 6 is the planner's check of the release rule against the real controller (a
  difference the spec asked to record as a finding, not to change silently).

**Placeholder scan.** The only substitution is `<task-1 commit>`, produced by Task 4 Step 1's command; no TBD, no "similar
to", every code step carries its code.

**Type consistency.** `BoardModuleBoard(board, harness, paths, lock_timeout=None)` in Task 1, constructed as
`BoardModuleBoard(board, harness, files)` in Task 3. `BoardLockError(message, *, kind)` with `.message`, `.kind` in Task 1,
read in `U` and named by class in `A`. Case ids added in Task 2 are repeated verbatim in Task 3 and in Task 4's table.
Every test name in Task 4's maps is defined in Tasks 1-3 (listed at the end of Task 3 for `A`).

**Review Focus.** Each of the five lines names a test in its owning task. The spec's sixth review-focus line (a real case
that disagrees with the fake is a stop) is a process rule, kept in Global Constraints and in Task 3's notes.
<!-- task-pipeline: validated -->
