# 4.6 runs: the board adapter's comments and write lock Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `WorkflowRunsBoard` gains `comment_add`, `comment_list` and `write_lock`, so it fills the whole `RunsBoard` port.

**Architecture:** Each method sends one `workflow` contract command to the controller and `match`es the `Result`: a success
is validated into `runs`' own type, `BoardRefused`/`StepRefused` on the comment calls become `runs`' `BoardError`
(through the existing `_refusal` helper), and `BoardLockRefused`/`StepRefused` on the lock become `runs`'
`BoardLockError`. `write_lock` is a `@contextmanager` generator, so building it sends nothing and an exception from the
`with` block passes through `with lock:` untranslated.

**Tech Stack:** Python 3.13, pydantic v2, `contextlib.contextmanager`, pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/4-6-runs-the-board-15481933.md` (copied in full at the end of this plan).

## Global Constraints

- Gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`; all three green after every task.
- During a step run only `uv run pytest -q tests/modules/runs/adapters/test_workflow_runs_board.py` (never the whole suite or whole folders; the verify step runs the gate).
- No `#` comments in `unlit/` or `tests/` (tool directives like `# noqa` excepted); the `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only: no history, no implementation, no comparison with `am` or with `bootstrap/board_module_runs_board.py`.
- Never loosen the profile, a guard, a gate or an existing test. Adding rows to an existing parametrized test is allowed.
- At most 300 changed lines in total (`git diff -M --numstat`), two files only: `unlit/modules/runs/adapters/workflow_runs_board.py` and `tests/modules/runs/adapters/test_workflow_runs_board.py`. Stop and report if this is passed or if the gates need any other file.
- Do not touch `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/`, `tests/fakes/`, `unlit/bootstrap/`.
- Unit test shape: the private `_StubWorkflow` in the test file answers a given `Result` and keeps each command sent; no `bootstrap/` or other module's controller imported; nothing added to `tests/fakes/`.
- No test waits on the clock or sleeps; no temporary files.
- Ruff: line length 140; `pytest.mark.parametrize` names as one comma-separated string, values a list of tuples; never `pytest.raises(Exception)` / `pytest.raises(BaseException)` without `match` (PT011).
- `write_lock` maps `StepRefused` to `BoardLockError(message, kind="ValueError")`, never `BoardError` (the port's contract wins over parent 5.2).

## Review Focus

1. **A `BaseException` that is not an `Exception` (e.g. `KeyboardInterrupt`) raised inside the `with` block** — the lock must still be left exactly once and the same object must propagate. Pinned in Task 2 by a parametrized row with a private `_Abort(BaseException)`.
2. **Nested holds on one thread (the port says the lock is reentrant)** — two nested `write_lock` entries each send their own `HoldBoardLock`, each enter and leave their own answer, the inner one left before the outer. Pinned in Task 2 (`test_write_lock_nested_holds_each_ask_and_leave_their_own_lock`).
3. **A refusal is not remembered** — after a `BoardLockRefused`, a later `write_lock` entry asks the controller again and can be held. Pinned in Task 2 (`test_write_lock_after_a_refusal_asks_again`).
4. **A comment body exactly as written** — newlines, non-ASCII text, leading and trailing spaces are sent unchanged, never stripped. Pinned in Task 1 (the body used by `test_comment_add_answers_the_new_id_with_the_default_author`).
5. **A comment of `runs` must not be `workflow`'s class** — an answer made of `workflow` `BoardComment`s would compare unequal in pydantic but slip past a field-only check. Pinned in Task 1 (`isinstance` against `runs`' class and `not isinstance` against `workflow`'s).

---

### Task 1: `comment_add` and `comment_list`

**Files:**
- Modify: `unlit/modules/runs/adapters/workflow_runs_board.py` (imports lines 1-18, `_Workflow` lines 21-26, class docstring lines 30-33, new methods after `show` ending line 56)
- Test: `tests/modules/runs/adapters/test_workflow_runs_board.py` (module docstring lines 1-6, imports lines 7-26, `_Answer`/`_Command` lines 31-32, `_StubWorkflow` lines 35-52, new tests, parametrized rows lines 200-204)

**Interfaces:**
- Consumes (from `unlit.modules.workflow.contract`): `AddCardComment(repo: Path, card_id: str, body: str, author: str)`, `ListCardComments(repo: Path, card_id: str)`, `CardCommentAdded(comment_id: str)`, `CardCommentsListed(comments: tuple[BoardComment, ...])`, `AddCardCommentResult = CardCommentAdded | BoardRefused | StepRefused`, `ListCardCommentsResult = CardCommentsListed | BoardRefused | StepRefused`, workflow `BoardComment(id, body, author)` (pydantic). From `runs`: `BoardComment` in `unlit.modules.runs.domain.board`, `BoardError(message, *, error_type=None)` in `unlit.modules.runs.domain.errors`. Existing helpers in the adapter: `_repo(repo_dir) -> Path`, `_refusal(refused) -> BoardError`.
- Produces: `WorkflowRunsBoard.comment_add(card_id: str, body: str, *, author: str = "unlit", repo_dir: Path | None = None) -> str`; `WorkflowRunsBoard.comment_list(card_id: str, *, repo_dir: Path | None = None) -> list[BoardComment]` (runs' class). In the test file: `_StubWorkflow.add_card_comment`, `_StubWorkflow.list_card_comments`, the widened `_Answer` and `_Command` unions, the alias `WorkflowComment` — Task 2 extends these same names.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/adapters/test_workflow_runs_board.py`:

1a. Replace the module docstring (lines 1-6) with:

```python
"""Unit: `WorkflowRunsBoard` answers `RunsBoard` over `workflow`'s controller, one command per call: `roots` sends
`ReadBoardRoots`, `tree` sends `ReadCardTree`, `show` sends `ReadCard`, `comment_add` sends `AddCardComment` and
`comment_list` sends `ListCardComments`, each with the repository, the card id, the body and the author as given (the
author `unlit` when none is given). A read answers `runs`' own `CardNode` or `Card` with every field and every descendant
at its depth, the roots in the order given and `[]` for a board with none; `comment_add` answers the new id unchanged and
`comment_list` answers `runs`' own `BoardComment`s in the order given, `[]` for a card with none. A `BoardRefused` raises
`BoardError` with the board's message and its `error_type` (`None` kept `None`); a `StepRefused` raises `BoardError` with
the workflow's message and no `error_type`; `str(error)` is the message. A call with no repository sends `Path("")` and is
refused."""
```

1b. Replace the import block from `from unlit.modules.runs.adapters.workflow_runs_board import WorkflowRunsBoard` down to `from unlit.modules.workflow.contract import CardNode as WorkflowNode` (lines 12-26) with:

```python
from unlit.modules.runs.adapters.workflow_runs_board import WorkflowRunsBoard
from unlit.modules.runs.domain.board import BoardComment
from unlit.modules.runs.domain.errors import BoardError
from unlit.modules.runs.domain.published import Card, CardNode
from unlit.modules.workflow.contract import (
    AddCardComment,
    BoardRefused,
    BoardRootsRead,
    CardCommentAdded,
    CardCommentsListed,
    CardRead,
    CardTreeRead,
    ListCardComments,
    ReadBoardRoots,
    ReadCard,
    ReadCardTree,
    StepRefused,
)
from unlit.modules.workflow.contract import BoardComment as WorkflowComment
from unlit.modules.workflow.contract import Card as WorkflowCard
from unlit.modules.workflow.contract import CardNode as WorkflowNode
```

1c. Replace the two union lines (lines 31-32) with:

```python
_Answer = BoardRootsRead | CardTreeRead | CardRead | CardCommentAdded | CardCommentsListed | BoardRefused | StepRefused
_Command = ReadBoardRoots | ReadCardTree | ReadCard | AddCardComment | ListCardComments
```

1d. Add these two methods to `_StubWorkflow`, after `read_card` (and change its docstring to `"""Answers every call with `answer`; keeps each command sent, in order."""`):

```python
    def add_card_comment(self, cmd: AddCardComment) -> _Answer:
        self.sent.append(cmd)
        return self.answer

    def list_card_comments(self, cmd: ListCardComments) -> _Answer:
        self.sent.append(cmd)
        return self.answer
```

1e. Add these tests just before the `@pytest.mark.parametrize("use_case, read, command", [` block:

```python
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
```

1f. In the existing `test_a_call_with_no_repository_is_refused` parametrize list, add two rows after the `read_card` row:

```python
    ("add_card_comment", lambda board: board.comment_add("c1", "a note"), AddCardComment(Path(""), "c1", "a note", "unlit")),
    ("list_card_comments", lambda board: board.comment_list("c1"), ListCardComments(Path(""), "c1")),
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/runs/adapters/test_workflow_runs_board.py`
Expected: the new comment tests FAIL with `AttributeError: 'WorkflowRunsBoard' object has no attribute 'comment_add'` (and `'comment_list'`); the existing roots/tree/show tests still pass.

- [ ] **Step 3: Write the implementation**

In `unlit/modules/runs/adapters/workflow_runs_board.py`:

3a. Replace the imports (lines 1-18) with:

```python
from pathlib import Path
from typing import Protocol

from unlit.modules.runs.domain.board import BoardComment
from unlit.modules.runs.domain.errors import BoardError
from unlit.modules.runs.domain.published import Card, CardNode
from unlit.modules.workflow.contract import (
    AddCardComment,
    AddCardCommentResult,
    BoardRefused,
    BoardRootsRead,
    CardCommentAdded,
    CardCommentsListed,
    CardRead,
    CardTreeRead,
    ListCardComments,
    ListCardCommentsResult,
    ReadBoardRoots,
    ReadBoardRootsResult,
    ReadCard,
    ReadCardResult,
    ReadCardTree,
    ReadCardTreeResult,
    StepRefused,
)
```

3b. Add to the `_Workflow` Protocol, after `read_card`:

```python
    def add_card_comment(self, cmd: AddCardComment) -> AddCardCommentResult: ...

    def list_card_comments(self, cmd: ListCardComments) -> ListCardCommentsResult: ...
```

3c. Replace the class docstring with:

```python
    """`RunsBoard`'s card reads and comments over the `workflow` module's controller, called in-process. Reads answer
    `runs`' own `Card` and `CardNode` with every field and every descendant at its depth; `comment_add` answers the
    board's new comment id, `comment_list` answers `runs`' own `BoardComment`s oldest first. Every refusal is a
    `BoardError` carrying the board's or the workflow's message unchanged, with the board's `error_type` (`None` when the
    board gave none or the workflow refused the input). A call with no repository is refused."""
```

3d. Add after `show`:

```python
    def comment_add(self, card_id: str, body: str, *, author: str = "unlit", repo_dir: Path | None = None) -> str:
        match self._workflow.add_card_comment(AddCardComment(_repo(repo_dir), card_id, body, author)):
            case CardCommentAdded(comment_id):
                return comment_id
            case BoardRefused() | StepRefused() as refused:
                raise _refusal(refused)

    def comment_list(self, card_id: str, *, repo_dir: Path | None = None) -> list[BoardComment]:
        match self._workflow.list_card_comments(ListCardComments(_repo(repo_dir), card_id)):
            case CardCommentsListed(comments):
                return [BoardComment.model_validate(each.model_dump()) for each in comments]
            case BoardRefused() | StepRefused() as refused:
                raise _refusal(refused)
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/adapters/test_workflow_runs_board.py`
Expected: all PASS.

Run: `uv run ruff check unlit/modules/runs/adapters/workflow_runs_board.py tests/modules/runs/adapters/test_workflow_runs_board.py`
Expected: `All checks passed!`

- [ ] **Step 5: Commit**

```bash
git add tests/modules/runs/adapters/test_workflow_runs_board.py unlit/modules/runs/adapters/workflow_runs_board.py
git commit -m "feat(runs): add and list a card's comments through workflow's controller"
```

(The workflow adds the `Plan-Hash` trailer; if committing by hand outside the workflow, add the `Plan-Hash:` trailer the
docs commit of this plan carries.)

---

### Task 2: `write_lock`

**Files:**
- Modify: `unlit/modules/runs/adapters/workflow_runs_board.py` (imports, `_Workflow`, class docstring, new method after `comment_list`)
- Test: `tests/modules/runs/adapters/test_workflow_runs_board.py` (module docstring, imports, `_Answer`/`_Command`, `_StubWorkflow`, new lock double and tests at the end of the file)

**Interfaces:**
- Consumes (from Task 1): `_StubWorkflow` with `answer` (mutable attribute) and `sent: list[_Command]`, the unions `_Answer` / `_Command`, `REPO`, `_repo`. From `unlit.modules.workflow.contract`: `HoldBoardLock(repo: Path)`, `BoardLockHeld(lock: AbstractContextManager[None])`, `BoardLockRefused(kind: str, message: str)`, `HoldBoardLockResult = BoardLockHeld | BoardLockRefused | StepRefused`. From `runs`: `BoardLockError(message, *, kind)` in `unlit.modules.runs.domain.errors` (not a subclass of `BoardError`).
- Produces: `WorkflowRunsBoard.write_lock(repo_dir: Path | None)`, decorated with `@contextmanager`, so calling it answers an `AbstractContextManager[None]` (a `_GeneratorContextManager[None]`), satisfying the port's `write_lock(self, repo_dir: Path | None) -> AbstractContextManager[None]`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/adapters/test_workflow_runs_board.py`:

1a. Replace the module docstring (the one Task 1 wrote) with:

```python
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
```

1b. Change the imports: add `from contextlib import AbstractContextManager` and `from types import TracebackType` to the standard-library group (sorted: `collections.abc`, `contextlib`, `pathlib`, `types`), change `from unlit.modules.runs.domain.errors import BoardError` to `from unlit.modules.runs.domain.errors import BoardError, BoardLockError`, and add `BoardLockHeld`, `BoardLockRefused` and `HoldBoardLock` to the `unlit.modules.workflow.contract` parenthesized import in alphabetical order. The standard-library group becomes:

```python
from collections.abc import Callable
from contextlib import AbstractContextManager
from pathlib import Path
from types import TracebackType
```

and the contract import becomes:

```python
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
```

1c. Widen the unions:

```python
_Answer = (BoardRootsRead | CardTreeRead | CardRead | CardCommentAdded | CardCommentsListed | BoardLockHeld | BoardLockRefused
           | BoardRefused | StepRefused)
_Command = ReadBoardRoots | ReadCardTree | ReadCard | AddCardComment | ListCardComments | HoldBoardLock
```

1d. Add to `_StubWorkflow`, after `list_card_comments`:

```python
    def hold_board_lock(self, cmd: HoldBoardLock) -> _Answer:
        self.sent.append(cmd)
        return self.answer
```

1e. Append at the end of the file:

```python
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
```

Notes for this step:
- `pytest.raises(type(error))` is deliberate: a literal `pytest.raises(BaseException)` would trip ruff PT011 and would not
  prove the type. `raised.value is error` proves the very same object came out.
- The `BoardError` row proves an error of `runs`' own type raised by the block is not turned into `BoardLockError`.
- If ruff reports PT012 (more than one statement inside `pytest.raises`) it will not here: each `pytest.raises` body holds
  one `with` statement. If it reports `SIM117` it is not selected. Do not add `# noqa`.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/runs/adapters/test_workflow_runs_board.py`
Expected: the new `write_lock` tests FAIL with `AttributeError: 'WorkflowRunsBoard' object has no attribute 'write_lock'`; all Task 1 and earlier tests still pass.

- [ ] **Step 3: Write the implementation**

In `unlit/modules/runs/adapters/workflow_runs_board.py`:

3a. Imports: add at the top, before `from pathlib import Path`:

```python
from collections.abc import Iterator
from contextlib import contextmanager
```

change `from unlit.modules.runs.domain.errors import BoardError` to:

```python
from unlit.modules.runs.domain.errors import BoardError, BoardLockError
```

and add `BoardLockHeld`, `BoardLockRefused`, `HoldBoardLock` and `HoldBoardLockResult` to the contract import, so it reads:

```python
from unlit.modules.workflow.contract import (
    AddCardComment,
    AddCardCommentResult,
    BoardLockHeld,
    BoardLockRefused,
    BoardRefused,
    BoardRootsRead,
    CardCommentAdded,
    CardCommentsListed,
    CardRead,
    CardTreeRead,
    HoldBoardLock,
    HoldBoardLockResult,
    ListCardComments,
    ListCardCommentsResult,
    ReadBoardRoots,
    ReadBoardRootsResult,
    ReadCard,
    ReadCardResult,
    ReadCardTree,
    ReadCardTreeResult,
    StepRefused,
)
```

3b. Add to the `_Workflow` Protocol, after `list_card_comments`:

```python
    def hold_board_lock(self, cmd: HoldBoardLock) -> HoldBoardLockResult: ...
```

3c. Replace the class docstring with (contract only, the whole port):

```python
    """`RunsBoard` over the `workflow` module's controller, called in-process. Reads answer `runs`' own `Card` and
    `CardNode` with every field and every descendant at its depth; `comment_add` answers the board's new comment id,
    `comment_list` answers `runs`' own `BoardComment`s oldest first. Every refusal of a read or a comment call is a
    `BoardError` carrying the board's or the workflow's message unchanged, with the board's `error_type` (`None` when the
    board gave none or the workflow refused the input). `write_lock` asks for the lock only when entered; the block runs
    holding it and leaving the block releases it, letting any exception of the block go on unchanged. A lock not taken is
    a `BoardLockError` on entry with the lock's kind of failure (`ValueError` when the workflow refused the input) and
    its message, never a `BoardError`, and the block does not run. A call with no repository is refused."""
```

3d. Add after `comment_list`:

```python
    @contextmanager
    def write_lock(self, repo_dir: Path | None) -> Iterator[None]:
        match self._workflow.hold_board_lock(HoldBoardLock(_repo(repo_dir))):
            case BoardLockHeld(lock):
                with lock:
                    yield
            case BoardLockRefused(kind, message):
                raise BoardLockError(message, kind=kind)
            case StepRefused(message):
                raise BoardLockError(message, kind="ValueError")
```

Why this shape (do not put any of it in a comment): `@contextmanager` means calling `write_lock` only builds the
generator, so nothing is sent until `with` enters it; the refusals raise before the `yield`, so the block never runs; the
`yield` sits inside `with lock:` and outside any `try`, so an exception thrown into the generator at the `yield` passes
through `lock.__exit__` (which sees it) and `contextmanager` re-raises that very object.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/adapters/test_workflow_runs_board.py`
Expected: all PASS.

Run: `uv run ruff check unlit/modules/runs/adapters/workflow_runs_board.py tests/modules/runs/adapters/test_workflow_runs_board.py`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no finding. If it reports a finding on either file, fix it in that file by its `fix:` line; never edit the
profile or a guard.

Run: `git diff -M --numstat HEAD~1` and add Task 1's numbers from `git show --numstat HEAD`.
Expected: the two tasks together change at most 300 lines. Stop and report if not.

- [ ] **Step 5: Commit**

```bash
git add tests/modules/runs/adapters/test_workflow_runs_board.py unlit/modules/runs/adapters/workflow_runs_board.py
git commit -m "feat(runs): hold the board's write lock through workflow's controller"
```

(The workflow adds the `Plan-Hash` trailer; if committing by hand outside the workflow, add the `Plan-Hash:` trailer the
docs commit of this plan carries.)

---

## Self-review against the spec

| Spec item | Where |
|---|---|
| 3.1 `comment_add` command, default author, `Path("")` | Task 1 tests 1e (`..._default_author`, `..._given_author`), 1f row |
| 3.1 `CardCommentAdded` → id; `BoardRefused`/`StepRefused` → `BoardError` | Task 1 3d, `test_a_refused_comment_call_raises_board_error` rows 1-2 |
| 3.2 `comment_list` → runs' `BoardComment`s, order, `[]`, `isinstance` | Task 1 `test_comment_list_answers_runs_comments_in_order`, `..._with_none_...` |
| 3.2 refusals, `error_type=None` kept | Task 1 parametrized rows 3-4 |
| 3.3 built not entered sends nothing | Task 2 `test_write_lock_built_and_not_entered_sends_nothing` |
| 3.3 held: entered once, left once | Task 2 `test_write_lock_holds_the_lock_for_the_block_and_leaves_it_after` |
| 3.3 block raises, same object, lock exit saw it; also runs' `BoardError` | Task 2 `test_write_lock_lets_an_error_of_the_block_go_on_unchanged` |
| 3.3 `BoardLockRefused` / `StepRefused` → `BoardLockError`, not `BoardError`, block skipped | Task 2 `test_write_lock_not_taken_...` |
| 3.3 `write_lock(None)` sends `Path("")` | Task 2 `test_write_lock_with_no_repository_sends_an_empty_path` |
| 3.4 `_refusal` reused; roots/tree/show untouched; class docstring widened | Task 1 3c/3d, Task 2 3c |
| 3.4 `CommentOutboxService` still catches `BoardError`/`BoardLockError` | runs' own error types are raised; errors of the block pass unchanged (Task 2) |
| Section 4 tests 1-16 | 1-2 → Task 1 two tests; 3,4,7,8 → one parametrized test; 5,6 → two tests; 16 → two rows; 9,10,15 → three tests; 11,12 → one parametrized test (plus `_Abort` row); 13,14 → one parametrized test |
| Section 6 two files, ≤300 lines | Global Constraints; Task 2 Step 4 numstat check |
| Section 7 `@contextmanager`, raise before `yield`, `yield` inside `with lock:` outside `try` | Task 2 3d (on the method itself, so no forwarding helper for `xarch` to flag) |

---

## The spec

# 4.6 runs: the board adapter's comments and write lock — design

Card `15481933`, plan key `bootstrap-untangle/runs-board-writes`. Parent design:
`docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md` on the local branch `docs/bootstrap-untangle-spec`
(read it with `git show docs/bootstrap-untangle-spec:<path>`). Line numbers below are of that file.

## 1. Goal

`WorkflowRunsBoard` (`unlit/modules/runs/adapters/workflow_runs_board.py`) gains the last three methods of the port
`RunsBoard` (`unlit/modules/runs/application/ports/runs_board.py:9-48`): `comment_add`, `comment_list` and
`write_lock`. After this card the class fills the whole port. Nothing builds it yet.

Requirements served: `R-BOARD` (parent line 47) and `R-TESTS` (parent line 49): a unit test row for every variant of
every `Result` the adapter matches.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| `runs` reaches the board through `workflow`'s controller, one adapter `WorkflowRunsBoard`; no second adapter over `board`. | Parent D2, lines 179-205 |
| The adapter sends the command, validates what comes back into `runs`' own `BoardComment`, raises `BoardError(message, error_type=...)` for `BoardRefused`, `BoardError(message)` for `StepRefused` on the comment calls, and `BoardLockError(message, kind=...)` for `BoardLockRefused`. | Parent 5.2, lines 303-308 |
| What a caller of `RunsBoard` sees does not change: same messages, error types and lock. | Parent 5.2, lines 306-308 |
| `BoardLockHeld.lock` is a context manager already holding; leaving it releases; a lock not taken is `BoardLockRefused(kind, message)`. | Parent 5.2, lines 296-298; `workflow/contract/results.py:249-262` |
| A call with no repository sends `Path("")`, which `workflow` refuses. | Parent 5.2, lines 310-314 |
| Unit test shape: a private stub class in the test file answers a given `Result` and keeps each command sent; no `bootstrap/` or other module's controller imported; nothing added to `tests/fakes/`. | Parent D5, lines 241-253 |
| Gates, no `#` comments, contract-only docstrings, untouched guard files, 300-line cap. | `CLAUDE.md`; plan "Rules that bind every task" |

**Deviation, by the card's word.** Parent 5.2 (line 307) maps every `StepRefused` to `BoardError`. For `write_lock`
this card maps `StepRefused` to `BoardLockError(message, kind="ValueError")`, because the port
(`runs_board.py:40-44`) says a failure to take the lock is raised as a `BoardLockError` and *never* as a `BoardError`.
The port's contract wins. `kind="ValueError"` names the class of error `workflow`'s `required_repo` refuses with.

## 3. Observable behavior

### 3.1 `comment_add(card_id, body, *, author="unlit", repo_dir=None) -> str`

- Sends exactly one `AddCardComment(repo, card_id, body, author)` to the controller's `add_card_comment`, with
  `repo = repo_dir`, or `Path("")` when `repo_dir` is `None`; `body` and `card_id` exactly as given; `author` as given,
  `"unlit"` when not given.
- `CardCommentAdded(comment_id)` → answers `comment_id` unchanged.
- `BoardRefused(message, error_type)` → raises `runs`' `BoardError` with `.message == message`,
  `.error_type == error_type` (`None` kept `None`), `str(error) == message`.
- `StepRefused(message)` → raises `BoardError` with `.message == message`, `.error_type is None`.

### 3.2 `comment_list(card_id, *, repo_dir=None) -> list[BoardComment]`

- Sends exactly one `ListCardComments(repo, card_id)` to `list_card_comments`, `repo` as in 3.1.
- `CardCommentsListed(comments)` → answers a `list` of `runs`' `BoardComment`
  (`unlit/modules/runs/domain/board.py`), one per comment, same order, each with the same `id`, `body` and `author`;
  `[]` for `()`. The items are instances of `runs`' class, not `workflow`'s.
- `BoardRefused` / `StepRefused` → the same `BoardError` as in 3.1.

### 3.3 `write_lock(repo_dir) -> AbstractContextManager[None]`

- Calling `write_lock` sends nothing; the controller is asked only when the returned manager is entered.
- On entry: sends exactly one `HoldBoardLock(repo)` to `hold_board_lock`, `repo` as in 3.1.
- `BoardLockHeld(lock)` → enters `lock` once, runs the `with` block, then leaves `lock` once when the block ends.
- When the block raises, `lock` is still left exactly once (its `__exit__` sees the exception), and the very same
  exception object propagates out of the `with` statement, untranslated: never turned into a `BoardError` or
  `BoardLockError`. This holds for any exception, including a `runs` `BoardError` raised by the block itself.
- `BoardLockRefused(kind, message)` → entering raises `runs`' `BoardLockError` with `.kind == kind`,
  `.message == message`, `str(error) == message`; it is not a `BoardError`; the block does not run; nothing is held.
- `StepRefused(message)` → entering raises `BoardLockError(message, kind="ValueError")`; not a `BoardError`; the block
  does not run.
- `write_lock(None)` sends `HoldBoardLock(Path(""))`.

### 3.4 Behavior that must not change

- `CommentOutboxService.flush` (`unlit/modules/runs/application/services/comment_outbox_service.py:30-46`) catches
  `BoardError` and `BoardLockError` around `with self._board.write_lock(...)`; both must keep reaching it as those
  `runs` types, and an error inside the block must reach it unchanged.
- `roots`, `tree`, `show` and their tests stay as they are; the existing `_refusal` helper is reused, not duplicated.
- The class docstring is widened to the whole port (contract only).

## 4. Tests (written first)

All in `tests/modules/runs/adapters/test_workflow_runs_board.py`, **unit tier**: the subject is one adapter's
translation of a contract `Result` into the port's answer or error; the only collaborator is the provider's
controller, which D5 allows to be a private stub in the test file. The integration tier already runs the real
controller's six use cases (their tables belong to cards 4.1-4.4) and the next card's wiring runs this adapter in
`tests/modules/runs/` and `tests/acceptance/`.

Test doubles, private to the file: the existing `_StubWorkflow` grows `add_card_comment`, `list_card_comments` and
`hold_board_lock` (the `_Answer` / `_Command` unions widened), each recording the command and answering the given
result; and a small recording lock class (a context manager counting entries and exits and keeping the exception type
its exit saw). The module docstring is extended to describe the comment and lock behavior.

| # | Test | Proves |
|---|---|---|
| 1 | comment_add answered, default author | answers the id; sent `[AddCardComment(REPO, "c1", body, "unlit")]` |
| 2 | comment_add answered, explicit author | sent author is the given one |
| 3 | comment_add board-refused | `BoardError` with message and `error_type`; same command sent |
| 4 | comment_add step-refused | `BoardError`, `error_type is None` |
| 5 | comment_list answered | two workflow comments → two `runs` `BoardComment`s, equal fields, order kept, `isinstance` of runs' class; sent `[ListCardComments(REPO, "c1")]` |
| 6 | comment_list of a card with none | `[]` |
| 7 | comment_list board-refused (`error_type=None`) | `BoardError`, `None` kept |
| 8 | comment_list step-refused | `BoardError`, `error_type is None` |
| 9 | write_lock built, not entered | `stub.sent == []` |
| 10 | write_lock held | sent `[HoldBoardLock(REPO)]`; lock entered once, inside the block entered and not yet left, left once after |
| 11 | write_lock block raises | the same exception object propagates (`pytest.raises` + `is`), not a `BoardError`/`BoardLockError`; lock left once, its exit saw that exception type |
| 12 | write_lock block raises `runs`' `BoardError` | propagates as that same object, not translated to `BoardLockError` |
| 13 | write_lock board-lock-refused | `BoardLockError` with `.kind`, `.message`, `str()`; not a `BoardError`; block body never ran |
| 14 | write_lock step-refused | `BoardLockError(kind="ValueError")`, message kept; not a `BoardError`; block never ran |
| 15 | write_lock with no repository | sends `HoldBoardLock(Path(""))` |
| 16 | comment calls with no repository | extend the existing parametrized `test_a_call_with_no_repository_is_refused` rows, or add one case, for `comment_add` / `comment_list` sending `Path("")` (adding rows is not loosening) |

No test waits on the clock or sleeps; no temporary files are needed.

## 5. Out of scope

- Wiring the adapter into `unlit/bootstrap/app.py` and deleting `unlit/bootstrap/board_module_runs_board.py`
  (next card, plan `board-switch`).
- The three reads `roots`, `tree`, `show` (card 4.5, done).
- `workflow`'s use cases, contract and integration tables (cards 4.1-4.4, done).
- Re-reading the 22 call sites of `RunsBoard` for a `None` repository: that check belongs to the wiring card.
- Any change to `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`,
  `tests/recordings/`, `tests/fakes/`.

## 6. Size and stop conditions

Two files: about 45 lines in the adapter, about 95-130 in the test. Stop and report if `git diff -M --numstat` passes
300 changed lines, or if the gates cannot be made green without touching an out-of-scope file.

## 7. Notes for the planner

- Build `write_lock` as a `@contextmanager` generator (as `bootstrap/board_module_runs_board.py:40-46` does) so that
  building sends nothing. Match the result and raise *before* the `yield`; put the `yield` inside `with lock:` and
  outside any `try`/`except`, so an error from the block is never caught or translated.
- Import `runs`' `BoardComment` from `unlit.modules.runs.domain.board` (the port's own import), and the new contract
  names (`AddCardComment`, `AddCardCommentResult`, `CardCommentAdded`, `ListCardComments`, `ListCardCommentsResult`,
  `CardCommentsListed`, `HoldBoardLock`, `HoldBoardLockResult`, `BoardLockHeld`, `BoardLockRefused`) from
  `unlit.modules.workflow.contract`; the workflow `BoardComment` is also exported there (alias it in the test, as
  `Card as WorkflowCard` already is).
- Add the three methods to the `_Workflow` Protocol of the adapter.
- Gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`; during the step run only
  `uv run pytest -q tests/modules/runs/adapters/test_workflow_runs_board.py`.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 3eb126ed -->
