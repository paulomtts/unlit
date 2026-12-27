# 4.4 workflow: hold the board's write lock — design spec

Card `499000c1-54c8-49d4-b2b7-1b0d4ee9a72d`, plan key `bootstrap-untangle/board-lock`. Parent spec:
`docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md` on the local branch `docs/bootstrap-untangle-spec`
(not in this worktree; read it with `git show docs/bootstrap-untangle-spec:<path>`). Parent plan:
`docs/superpowers/plans/2026-12-27-bootstrap-untangle.md` on the same branch, section `` `board-lock` `` (plan lines
259–266) and "Rules that bind every task" (plan lines 66–79). Where this spec and the parent plan differ, the card is
right.

## Goal

`workflow`'s controller answers a new use case, `HoldBoardLock(repo)`, as a `Result`: the board's write lock for the
repository at `repo`, **already taken** when the answer comes back, or a refusal that holds nothing. `workflow`'s own
`BoardLockError` is caught inside the use case and never leaves the module. It is the sixth and last of the board use
cases of parent §5.2 (parent lines 279–314, table row 292, lock bullet lines 296–298) that let `runs` reach the board
through `workflow` (parent D2, lines 179–205; requirement `R-BOARD`, parent line 47). Its integration table is the part
of `R-TESTS` (parent line 49) that this card owns. It builds on 4.1–4.3 (HEAD `3a8a4327`).

## Inherited constraints

- Every method of `BoardService` requires an absolute `repo` with `required_repo`, then asks the port, so none is a
  plain forward and the guard `pass-through` reports none (parent §5.2, lines 281–283).
- `HoldBoardLock(repo)` answers `HoldBoardLockResult = BoardLockHeld(lock) | BoardLockRefused(kind, message) |
  StepRefused` (parent §5.2 table, line 292).
- The lock is taken inside the use case, so `workflow`'s `BoardLockError` never leaves the module; `BoardLockHeld.lock`
  is a context manager that is already holding, and leaving it releases; a lock not taken is `BoardLockRefused` with
  the error's `kind` and `message` (parent §5.2, lines 296–298; plan line 266).
- The controller already takes `board=BoardService`, and both construction sites (`bootstrap/app.py`,
  `tests/modules/workflow/application/wired.py`) already pass one (parent §5.2, lines 300–301; done by 4.1). No wiring
  change.
- Every new `Result` of `workflow` has its integration table (`R-TESTS`, parent line 49; D2 consequences, parent
  lines 196–198: `guards.scenario-coverage`), named `tests/modules/workflow/application/test_hold_board_lock.py`
  (card).
- What a caller of the lock sees does not change: reentrant on one thread, exclusive across threads and processes
  (`BoardPort.write_lock` docstring, `unlit/modules/workflow/application/ports/board.py:41-45`; card "Behaviour that
  must not change"). `HoldBoardLock` is entered and left on the thread that asks (card).
- Project rules (`CLAUDE.md`, `AGENTS.md`, plan lines 66–79): no `#` comments in `unlit/` or `tests/`; docstrings
  state the contract only; tests run real code, only edges faked; nothing added to `tests/fakes/`;
  `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml` and `tests/recordings/`
  untouched; no existing test edited; new tests written first; `uv run xarch where <path>` before creating a file; the
  three gates (`uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`) green with this card alone;
  at most 300 changed lines (`git diff -M --numstat`), and a change that would pass it stops and says so.

## Facts of today's code the design rests on

- `BoardPort.write_lock(repo_dir)` answers a context manager; a failure to take the lock is raised as `BoardLockError`
  **on entry**, never when `write_lock(...)` is called (`ports/board.py:41-45`). The adapter implements it as a
  `@contextmanager` generator (`adapters/board_module_board.py:168-181`), so the lock is asked of the harness only when
  the block is entered. Calling `write_lock` and handing the unentered manager back would therefore let
  `BoardLockError` escape later, outside the module — exactly what this card forbids. The use case must **enter** it.
- `BoardLockError(message, kind=...)` (`domain/errors.py:246-255`) carries `.kind` (`LockTimeoutError`, or the class
  name of the refusing error such as `LockOrderError`) and `.message`; `str(error) == message`.
- The board's lock name is `board`; its file is `lock_path(REPO, "board")` of `wired.py`. The harness lock is reentrant
  per thread and refuses at once with `LockOrderError` when the thread already holds a different project lock of the
  repository (harness controller `hold_project_lock` docstring).

## Observable behaviour

### Contract (`unlit/modules/workflow/contract/`)

- `HoldBoardLock(repo: Path)`: a frozen dataclass in `commands.py`, after `ListCardComments`, shaped like
  `ReadBoardRoots`. Docstring: hold the board's write lock for the repository at `repo`, an absolute path; the answer
  holds it already, and the caller must leave it on the thread that asked.
- `BoardLockHeld(lock: AbstractContextManager[None])` and `BoardLockRefused(kind: str, message: str)`: frozen
  dataclasses in `results.py`, after `CardCommentsListed`. `AbstractContextManager` comes from the standard library's
  `contextlib`. Docstrings:
  - `BoardLockHeld`: the board's write lock is held by the calling thread; `with lock:` runs its block still holding
    it, and leaving the block releases it, by an exception too, which goes on. Leaving it is the caller's duty.
  - `BoardLockRefused`: the lock was not taken and nothing is held; `kind` names the lock's failure
    (`LockTimeoutError` when the wait ran out, otherwise the refusing error's class name), `message` says why.
- `HoldBoardLockResult = BoardLockHeld | BoardLockRefused | StepRefused` in `results.py`, after
  `ListCardCommentsResult`, with a docstring like the others ("What holding the board's write lock answers.").
- All new names (`HoldBoardLock`, `BoardLockHeld`, `BoardLockRefused`, `HoldBoardLockResult`) are imported in
  `contract/__init__.py` and listed in its `__all__`, import blocks kept sorted for ruff.

### `BoardService.held_lock(repo: object) -> AbstractContextManager[None]`

Beside `comment_list`. It requires an absolute `repo` with `required_repo(repo, "hold_board_lock")`, raising its
`ValueError("hold_board_lock needs an absolute path for repo, got <repo!r>")` before the port is asked. Then it takes
`self._board.write_lock(Path(<stripped text>))` **now**, entering it, and answers a context manager that is already
holding:

- `with held:` binds nothing useful, does not wait and does not take the lock a second time; the block runs holding the
  lock.
- Leaving the block releases this hold, by a normal exit or by an exception; the exception is not swallowed.
- If the port refuses on entry, its `BoardLockError` propagates and nothing is held.

Docstring follows `show`'s and states those three points. The class docstring grows to mention the write lock.
`BoardPort` and the board adapter are not changed.

A standard-library `contextlib.ExitStack` fits: `stack = ExitStack(); stack.enter_context(self._board.write_lock(...));
return stack` — `with stack:` re-enters as a no-op and its exit unwinds the held lock. (The planner may choose another
shape that keeps the three points; no third-party library.)

### `WorkflowController.hold_board_lock(cmd: HoldBoardLock) -> HoldBoardLockResult`

After `list_card_comments`, in the try/except shape of `read_card` (`controller.py:375-390`):

1. `repo` not an absolute path (relative, empty, blank, not a `str`/`Path`): `StepRefused` with the text of
   `required_repo(cmd.repo, "hold_board_lock")`'s `ValueError`, e.g.
   `StepRefused("hold_board_lock needs an absolute path for repo, got PosixPath('repo')")`. No lock is asked for: the
   board lock file is not even created.
2. The lock is taken: `BoardLockHeld(lock)` with the service's held manager. While the caller has not left it,
   `lock_free(REPO, "board")` is `False` (another process could not take it). After `with result.lock:` ends — normally
   or by an exception that goes on — `lock_free(REPO, "board")` is `True`.
3. The port raises `BoardLockError`: `BoardLockRefused(error.kind, error.message)`, holding nothing. With the
   repository's git lock held on the same thread, that is `kind == "LockOrderError"` and a message that starts with
   `f"{lock_path(REPO, 'board')}: "` (as `test_set_card_status.py:61-68` observes today).
4. Any other exception propagates. `BoardLockError` never does.

Reentrance: on a thread already holding the board lock through an earlier `BoardLockHeld`, a second `HoldBoardLock` of
the same repository answers `BoardLockHeld`; leaving the inner one keeps the outer hold (`lock_free` stays `False`),
leaving the outer one frees it. This is today's lock behaviour surfacing through the new use case, not new behaviour;
if it does not hold, that is a stop condition to report, not to work around.

### Must not change

`SetCardStatus` and `set_card_status` (its `BoardLockError` still propagates; `test_a_lock_not_taken_propagates`
stays green unedited), every other use case and `Result` union, `BoardPort`, the board adapter,
`BoardService.show`/`tree`/`roots`/`comment_add`/`comment_list`, `wired.py`, `bootstrap/app.py`. No existing test is
edited.

## Tests

One new file, written first: `tests/modules/workflow/application/test_hold_board_lock.py`, tier **integration**. Why
this tier: it mirrors `application/controller.py`, runs the real controller over the real board and the real harness
lock in the sandbox via `wired(cards=[...])` of `tests/modules/workflow/application/wired.py`, and observes the lock
the way another process would (`lock_free`, a real `flock` on the real lock file); `guards.scenario-coverage` wants
exactly this file for the new union. Module docstring starts with `Integration:` like
`test_add_card_comment.py`. Imports from `wired.py`: `REPO`, `lock_free`, `lock_path`, `no_wait_lock`, `wired`.

Cards: one or two `Card(id=str(UUID(int=n)), title=..., status="todo")` with `n` in 451–459 (101–104, 201–204, 301–30x,
401–404, 431–433 and 441–444 are taken). The lock needs a registered project with a board, which `wired(cards=...)`
gives; the cards themselves are not read.

Never hold the board lock as another process would (`held_elsewhere(REPO, "board")`) and then ask for it: the real
board lock waits 600 seconds and nothing in `wired.py` shortens it (card). The refusal comes from holding the
repository's git lock on the same thread, `with no_wait_lock(w).held(str(REPO)):`, which refuses the board lock at once
with `LockOrderError`.

### The table

One `@pytest.mark.parametrize("given, when, then", [pytest.param(..., id=...)])`, a row for every variant of
`HoldBoardLockResult`, modelled on `test_set_card_status.py`. `given` is what the asking thread already holds (a
callable `w -> context manager`: nothing, or `no_wait_lock(w).held(str(REPO))`); `when` the command; `then` the expected
observation. Because a `BoardLockHeld` holds a fresh manager that compares by identity, the test does not compare it
with `==`: the body maps the answer to one comparable observation, e.g. `(answer, free while answered, free after)`
where `answer` is the class `BoardLockHeld` for a held lock (entered with `with result.lock:` to read `lock_free`
inside, then released) and the result itself otherwise. The assertion stays one literal equality per row.

| id | given | when | then (answer, board lock free while answered, free after) |
|---|---|---|---|
| the lock is held until the block is left | nothing held | `HoldBoardLock(REPO)` | `(BoardLockHeld, False, True)` |
| a lock not taken is refused and holds nothing | git lock held on this thread | `HoldBoardLock(REPO)` | `(BoardLockRefused("LockOrderError", <message>), True, True)` |
| a relative repo is refused before the lock | nothing held | `HoldBoardLock(Path("repo"))` | `(StepRefused("hold_board_lock needs an absolute path for repo, got PosixPath('repo')"), True, True)` |

`<message>` begins with `f"{lock_path(REPO, 'board')}: "`; the full literal is the harness's `LockOrderError` text and
is confirmed by running the file once (then pinned literally), or the row compares `message.startswith(...)` the way
`test_set_card_status.py:66-68` does — the planner picks one and keeps the row a single equality.

For the `StepRefused` row "no lock asked for" is also pinned: after wiring, the board lock file
`lock_path(REPO, "board")` is removed if present, and after the call it does not exist (as `boarded()` of
`test_set_card_status.py:34-49` does). If `xarch`'s `no-duplicates` objects to a copied helper, the check is written
inline instead; a guard is never loosened.

### Standalone tests

- `test_leaving_the_block_frees_the_lock`: hold, `with held.lock:` asserts `lock_free(REPO, "board") is False`; after
  the block it is `True`.
- `test_an_exception_inside_the_block_goes_on_and_frees_the_lock`: hold; inside `with held.lock:` raise a test-local
  exception; `pytest.raises` sees that same exception (not swallowed, not wrapped); afterwards
  `lock_free(REPO, "board") is True`.
- `test_the_lock_is_reentrant_on_the_asking_thread`: hold; inside, a second `HoldBoardLock(REPO)` answers
  `BoardLockHeld`; leaving the inner block leaves `lock_free` `False`; leaving the outer makes it `True`.
- `test_the_lock_can_be_held_again_once_left`: hold and leave; a second `HoldBoardLock(REPO)` answers `BoardLockHeld`
  and frees on leaving.
- `test_an_absolute_repo_given_as_text_is_held`: `HoldBoardLock(str(REPO))` answers `BoardLockHeld` (left at once).

Every test that gets a `BoardLockHeld` leaves it inside the test (`with result.lock:`), so no lock outlives a test.

Why no unit test of `BoardService`: as in 4.1–4.3 the service is reached through the controller; the card names only
the integration file. If `uv run xarch check --strict` objects, that is a stop condition to report.

Existing coverage guarding "must not change": the whole suite, in particular `test_set_card_status.py` (the lock taken
by `set_card_status` and its propagating `BoardLockError`), `tests/modules/workflow/adapters/test_board_module_board.py`
(the adapter's `write_lock`), and the 4.1–4.3 integration files.

## Error paths summary

| condition | `hold_board_lock` |
|---|---|
| `repo` relative, empty, blank or not a path | `StepRefused(<required_repo message, "hold_board_lock">)`, no lock asked for |
| thread holds another project lock of the repository | `BoardLockRefused("LockOrderError", <message>)`, nothing held |
| wait for the lock ran out | `BoardLockRefused("LockTimeoutError", "timed out after <t>s waiting for the lock <path>")`, nothing held (not tested: the real wait is 600 s) |
| lock folder or file cannot be had, or another refusal of the harness | `BoardLockRefused(<class name>, <message>)`, nothing held |
| exception raised inside `with result.lock:` | goes on to the caller; the lock is released |
| any other exception | propagates |

## Out of scope

- `SetCardStatus`, whose `BoardLockError` still propagates (card).
- `WorkflowRunsBoard` and its translation of `BoardLockRefused` into `runs`' `BoardLockError`; any file of `runs` or of
  `bootstrap/` (card; parent §5.2 lines 303–314; plan section `runs-board`, line 268 on).
- A shorter board-lock wait in `wired.py`, a test of the timeout path, cross-thread contention tests, and any change to
  `BoardPort`, the adapter, the harness lock or the use cases of 4.1–4.3.

## Hand-off notes for the planner

- Files (6): `contract/commands.py`, `contract/results.py`, `contract/__init__.py`,
  `application/services/board_service.py`, `application/controller.py`, and the new test. Estimate ~140 lines.
- One task: the test file first, then contract, service method and controller method land together; `git show
  3a8a4327` is the template.
- `BoardLockError` comes from `unlit.modules.workflow.domain.errors`; check whether `controller.py` already imports it
  (`BoardError` is imported near line 88) and add it to that import.
- Run `uv run xarch where tests/modules/workflow/application/test_hold_board_lock.py` before creating it.
- Review focus candidates: the lock entered inside the use case, not when the caller enters `result.lock` (a refusal
  must come back as `BoardLockRefused`, never as a raised `BoardLockError` later); an exception inside the block
  released and not swallowed; reentrance on one thread; nothing held after a `BoardLockRefused`; no lock file created
  for a `StepRefused`; an absolute `repo` given as `str` accepted.


---

# 4.4 workflow: hold the board's write lock — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `WorkflowController.hold_board_lock(HoldBoardLock(repo))` answers `BoardLockHeld(lock)` with the board's write
lock already taken, `BoardLockRefused(kind, message)` holding nothing, or `StepRefused`; `BoardLockError` never leaves
`workflow`.

**Architecture:** `BoardService.held_lock(repo)` checks `repo` with `required_repo`, then enters the port's
`write_lock(...)` inside a `contextlib.ExitStack` and returns the stack (already holding; `with stack:` is a no-op entry
whose exit releases). The controller turns the `ValueError` into `StepRefused` and the port's `BoardLockError` into
`BoardLockRefused`. One integration test file, written first, drives the real controller over the real harness lock.

**Tech Stack:** Python 3.13, standard library `contextlib`, pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/4-4-workflow-hold-the-499000c1.md` (prepended above).

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (tool directives like `# noqa` excepted).
- Docstrings state the contract only.
- Tests run real code, only edges faked; nothing added to `tests/fakes/`.
- `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/` untouched; no
  existing test edited.
- `BoardPort`, the board adapter, `wired.py`, `bootstrap/app.py`, `SetCardStatus`/`set_card_status` unchanged.
- Gates green with this card alone: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- At most 300 changed lines (`git diff -M --numstat`); at most 10 non-test files.
- No third-party library for the held lock.
- Card ids in the test use `UUID(int=n)` with `n` in 451–459.
- Never hold the board lock with `held_elsewhere(REPO, "board")` and then ask for it (the real wait is 600 s).
- Process safety: never `pkill`/`killall`; stop a stuck test with `timeout 300 uv run pytest ...`.

## Review Focus

1. A refusal is detected when the use case runs, not when the caller enters `result.lock`: the lock must be entered
   inside `held_lock`, so a `LockOrderError` comes back as `BoardLockRefused`, never as a `BoardLockError` raised later
   (table row "a lock not taken is refused and holds nothing" — fails if the manager is handed back unentered).
2. An exception raised inside `with result.lock:` goes on unchanged and the lock is released
   (`test_an_exception_inside_the_block_goes_on_and_frees_the_lock`).
3. Reentrance on one thread: leaving an inner hold keeps the outer one (`test_the_lock_is_reentrant_on_the_asking_thread`).
4. Nothing held and no lock file created after `BoardLockRefused` or `StepRefused` (the `made` and `free` columns of the
   table; a `None` repo row).
5. A lock left once can be held again, and an absolute `repo` given as `str` is accepted
   (`test_the_lock_can_be_held_again_once_left`, `test_an_absolute_repo_given_as_text_is_held`).

---

### Task 1: `HoldBoardLock` through the controller as a result

**Files:**
- Create: `tests/modules/workflow/application/test_hold_board_lock.py`
- Modify: `unlit/modules/workflow/contract/commands.py` (after `ListCardComments`, ~line 189)
- Modify: `unlit/modules/workflow/contract/results.py` (import line 1–4; after `CardCommentsListed`, ~line 245; after
  `ListCardCommentsResult`, ~line 301)
- Modify: `unlit/modules/workflow/contract/__init__.py` (both import blocks and `__all__`)
- Modify: `unlit/modules/workflow/application/services/board_service.py` (imports, class docstring, new method at end)
- Modify: `unlit/modules/workflow/application/controller.py` (contract import block, errors import block, new method at end)

**Interfaces:**
- Consumes: `BoardPort.write_lock(repo_dir: Path | None) -> AbstractContextManager[None]` (raises `BoardLockError` on
  entry); `required_repo(repo: object, use: str) -> str` from `unlit.modules.workflow.application.logic.repository_git`;
  `BoardLockError(message, *, kind)` with `.message`, `.kind` from `unlit.modules.workflow.domain.errors`.
- Produces:
  - `HoldBoardLock(repo: Path)` (contract command)
  - `BoardLockHeld(lock: AbstractContextManager[None])`, `BoardLockRefused(kind: str, message: str)` (contract results)
  - `HoldBoardLockResult = BoardLockHeld | BoardLockRefused | StepRefused`
  - `BoardService.held_lock(repo: object) -> AbstractContextManager[None]`
  - `WorkflowController.hold_board_lock(cmd: HoldBoardLock) -> HoldBoardLockResult`

Background the engineer needs:

- `wired(cards=...)` (`tests/modules/workflow/application/wired.py`) builds the real program in the test sandbox and
  registers a project with a board at `REPO`.
- `lock_free(REPO, "board")` opens the board's lock file with a second descriptor and tries a non-blocking `flock`, the
  way another process would; it creates the file if missing. So check whether the file exists *before* calling
  `lock_free`.
- `no_wait_lock(w).held(str(REPO))` holds the repository's git lock on this thread. The harness lock allows a thread
  one project lock at a time, so asking the board lock then refuses at once with `LockOrderError`, whose text is
  `f"{lock_path(REPO, 'board')}: this thread already holds {[str(lock_path(REPO))]}"`
  (`unlit/modules/harness/adapters/process_lock.py:85`), and it opens no file.
- The guard `scenario-coverage` reads the `@pytest.mark.parametrize` table: the `then` cell of each row must be headed by
  a variant of `HoldBoardLockResult` (a bare name like `BoardLockHeld` counts, or a call like `StepRefused("...")`),
  every variant must head at least one row, every row needs a literal `id=`, and the table test's body must contain no
  `if`, `match`, `try`, `for`, `while` or `x if c else y`. That is why the `isinstance` branch lives in the helper
  `observed`, not in the test body, and why `then` is a column of its own beside `made` and `free`.

- [ ] **Step 1: Check where the test file belongs**

Run: `uv run xarch where tests/modules/workflow/application/test_hold_board_lock.py`
Expected: `kind: test, integration tier`, `mirrors: application/controller.py in module 'workflow'`.

- [ ] **Step 2: Write the failing test file**

Create `tests/modules/workflow/application/test_hold_board_lock.py` with exactly:

```python
"""Integration: the board's write lock of an absolute repository held through the controller, answered as a result that
already holds it, and released when the caller leaves it."""

from collections.abc import Callable
from contextlib import AbstractContextManager, nullcontext
from pathlib import Path
from uuid import UUID

import pytest

from tests.modules.workflow.application.wired import REPO, Wired, lock_free, lock_path, no_wait_lock, wired
from unlit.modules.workflow.contract import (
    BoardLockHeld,
    BoardLockRefused,
    Card,
    HoldBoardLock,
    HoldBoardLockResult,
    StepRefused,
)

CARD = str(UUID(int=451))
CARDS = (Card(id=CARD, title="Card", status="todo"),)
BOARD_LOCK = lock_path(REPO, "board")
ORDER_REFUSAL = f"{BOARD_LOCK}: this thread already holds {[str(lock_path(REPO))]}"


class Thrown(Exception):
    """An exception raised by a test inside a held block."""


def nothing(w: Wired) -> AbstractContextManager[object]:
    """Holds nothing for the block."""
    return nullcontext()


def git_lock(w: Wired) -> AbstractContextManager[object]:
    """Holds the repository's git lock on this thread for the block."""
    return no_wait_lock(w).held(str(REPO))


def unlocked() -> Wired:
    """The wired program with `CARDS` on its board and no board lock file on disk, so a file there later is a lock asked
    for since."""
    w = wired(cards=CARDS)
    BOARD_LOCK.unlink(missing_ok=True)
    return w


def observed(result: HoldBoardLockResult) -> tuple[object, bool, bool, bool]:
    """`(answer, the board lock file exists, the board lock free while the answer is held, free once it is left)`:
    `answer` is the class `BoardLockHeld` for a held lock, which is entered and left here, and `result` itself
    otherwise."""
    made = BOARD_LOCK.exists()
    if isinstance(result, BoardLockHeld):
        with result.lock:
            inside = lock_free(REPO, "board")
        return BoardLockHeld, made, inside, lock_free(REPO, "board")
    return result, made, lock_free(REPO, "board"), lock_free(REPO, "board")


@pytest.mark.parametrize("given, when, then, made, free", [
    pytest.param(nothing, HoldBoardLock(REPO), BoardLockHeld, True, (False, True),
                 id="the lock is held until the block is left"),
    pytest.param(git_lock, HoldBoardLock(REPO), BoardLockRefused("LockOrderError", ORDER_REFUSAL), False, (True, True),
                 id="a lock not taken is refused and holds nothing"),
    pytest.param(nothing, HoldBoardLock(Path("repo")),
                 StepRefused("hold_board_lock needs an absolute path for repo, got PosixPath('repo')"), False, (True, True),
                 id="a relative repo is refused before the lock"),
    pytest.param(nothing, HoldBoardLock(None),
                 StepRefused("hold_board_lock needs an absolute path for repo, got None"), False, (True, True),
                 id="a repo that is no path is refused before the lock"),
])
def test_hold_board_lock(
    given: Callable[[Wired], AbstractContextManager[object]], when, then, made, free,
):
    w = unlocked()

    with given(w):
        seen = observed(w.workflow.hold_board_lock(when))

    assert seen == (then, made, *free)


def test_leaving_the_block_frees_the_lock():
    w = wired(cards=CARDS)

    held = w.workflow.hold_board_lock(HoldBoardLock(REPO))

    assert isinstance(held, BoardLockHeld)
    with held.lock:
        assert lock_free(REPO, "board") is False
    assert lock_free(REPO, "board") is True


def test_an_exception_inside_the_block_goes_on_and_frees_the_lock():
    w = wired(cards=CARDS)
    thrown = Thrown("inside")

    held = w.workflow.hold_board_lock(HoldBoardLock(REPO))

    assert isinstance(held, BoardLockHeld)
    with pytest.raises(Thrown) as raised, held.lock:
        raise thrown
    assert (raised.value is thrown, lock_free(REPO, "board")) == (True, True)


def test_the_lock_is_reentrant_on_the_asking_thread():
    w = wired(cards=CARDS)

    outer = w.workflow.hold_board_lock(HoldBoardLock(REPO))

    assert isinstance(outer, BoardLockHeld)
    with outer.lock:
        inner = w.workflow.hold_board_lock(HoldBoardLock(REPO))
        assert isinstance(inner, BoardLockHeld)
        with inner.lock:
            pass
        free_after_inner = lock_free(REPO, "board")
    assert (free_after_inner, lock_free(REPO, "board")) == (False, True)


def test_the_lock_can_be_held_again_once_left():
    w = wired(cards=CARDS)
    first = w.workflow.hold_board_lock(HoldBoardLock(REPO))
    assert isinstance(first, BoardLockHeld)
    with first.lock:
        pass

    second = w.workflow.hold_board_lock(HoldBoardLock(REPO))

    assert isinstance(second, BoardLockHeld)
    with second.lock:
        assert lock_free(REPO, "board") is False
    assert lock_free(REPO, "board") is True


def test_an_absolute_repo_given_as_text_is_held():
    w = wired(cards=CARDS)

    held = w.workflow.hold_board_lock(HoldBoardLock(str(REPO)))

    assert isinstance(held, BoardLockHeld)
    with held.lock:
        assert lock_free(REPO, "board") is False
    assert lock_free(REPO, "board") is True
```

Notes on the file:
- `with pytest.raises(Thrown) as raised, held.lock:` enters `pytest.raises` first, so the lock is left (released)
  before `pytest.raises` catches the exception; the exception passing through `held.lock` unchanged is what
  `raised.value is thrown` proves.
- If ruff's `PT012` objects to `raise` inside `pytest.raises` with a second context manager, keep the single `raise`
  statement as the only statement of the block (it is); do not add `# noqa`.

- [ ] **Step 3: Run the test file to see it fail**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/test_hold_board_lock.py`
Expected: FAIL at collection with `ImportError: cannot import name 'BoardLockHeld' from 'unlit.modules.workflow.contract'`.

- [ ] **Step 4: Add the command**

In `unlit/modules/workflow/contract/commands.py`, directly after the `ListCardComments` dataclass (which ends with
`    card_id: str`) and before `class DescribeWorkflows`, insert:

```python
@dataclass(frozen=True)
class HoldBoardLock:
    """Hold the board's write lock for the repository at `repo`, an absolute path. The answer holds it already, and the
    caller must leave it on the thread that asked."""

    repo: Path


```

(two blank lines before the next `@dataclass`, as between the other classes.)

- [ ] **Step 5: Add the results and the union**

In `unlit/modules/workflow/contract/results.py`:

Replace the first two lines

```python
from collections.abc import Mapping
from dataclasses import dataclass
```

with

```python
from collections.abc import Mapping
from contextlib import AbstractContextManager
from dataclasses import dataclass
```

Directly after the `CardCommentsListed` dataclass (ending `    comments: tuple[BoardComment, ...]`) and before
`class BoardRefused`, insert:

```python
@dataclass(frozen=True)
class BoardLockHeld:
    """The board's write lock is held by the calling thread. `with lock:` runs its block still holding it, and leaving
    the block releases it, by an exception too, which goes on. Leaving it is the caller's duty."""

    lock: AbstractContextManager[None]


@dataclass(frozen=True)
class BoardLockRefused:
    """The board's write lock was not taken and nothing is held; `kind` names the lock's failure (`LockTimeoutError` when
    the wait ran out, otherwise the refusing error's class name), `message` says why."""

    kind: str
    message: str


```

Directly after

```python
ListCardCommentsResult = CardCommentsListed | BoardRefused | StepRefused
"""What listing a card's comments answers."""
```

insert (keeping two blank lines on each side):

```python


HoldBoardLockResult = BoardLockHeld | BoardLockRefused | StepRefused
"""What holding the board's write lock answers."""
```

- [ ] **Step 6: Export the new names**

In `unlit/modules/workflow/contract/__init__.py`:

In the `commands` import block, between `    ExplainTask,` and `    ListCardComments,` add:

```python
    HoldBoardLock,
```

In the `results` import block, between `    BoardFailed,` and `    BoardRefused,` add:

```python
    BoardLockHeld,
    BoardLockRefused,
```

and between `    GitRan,` and `    ListCardCommentsResult,` add:

```python
    HoldBoardLockResult,
```

In `__all__`, directly after `    "ListCardCommentsResult",` add:

```python
    "HoldBoardLock",
    "BoardLockHeld",
    "BoardLockRefused",
    "HoldBoardLockResult",
```

- [ ] **Step 7: Add `BoardService.held_lock`**

In `unlit/modules/workflow/application/services/board_service.py`, replace the first line

```python
from pathlib import Path
```

with

```python
from contextlib import AbstractContextManager, ExitStack
from pathlib import Path
```

Replace the class docstring line

```python
    """Reads the board of a repository given by its absolute path and adds comments to its cards."""
```

with

```python
    """Reads the board of a repository given by its absolute path, adds comments to its cards and holds its write
    lock."""
```

Append at the end of the class (after `comment_list`):

```python

    def held_lock(self, repo: object) -> AbstractContextManager[None]:
        """The board's write lock for the repository at `repo`, taken now by the calling thread, as a context manager
        that already holds it: `with` on it does not wait and does not take the lock a second time, and its block runs
        holding the lock. Leaving the block releases this hold, by a normal exit or by an exception, which is not
        swallowed. The lock is reentrant on one thread and exclusive across threads and processes.

        `repo` must be a string or a `Path` whose stripped text is a non-empty absolute path; otherwise
        `ValueError("hold_board_lock needs an absolute path for repo, got <repo!r>")` is raised and no lock is asked
        for. A `BoardLockError` from the board's lock propagates, and nothing is held."""
        lock = self._board.write_lock(Path(required_repo(repo, "hold_board_lock")))
        held = ExitStack()
        held.enter_context(lock)
        return held
```

(`ExitStack.__enter__` returns the stack itself and takes nothing; `ExitStack.__exit__` leaves the entered write lock and
lets the exception go on. If `enter_context` raises `BoardLockError`, the stack holds nothing.)

- [ ] **Step 8: Add `WorkflowController.hold_board_lock`**

In `unlit/modules/workflow/application/controller.py`:

In the `from unlit.modules.workflow.contract import (` block, between `    BoardFailed,` and `    BoardRefused,` add:

```python
    BoardLockHeld,
    BoardLockRefused,
```

and between `    GitRan,` and `    ListCardComments,` add:

```python
    HoldBoardLock,
    HoldBoardLockResult,
```

In the `from unlit.modules.workflow.domain.errors import (` block, between `    BoardError,` and `    CheckError,` add:

```python
    BoardLockError,
```

Append at the end of the class (after `list_card_comments`):

```python

    def hold_board_lock(self, cmd: HoldBoardLock) -> HoldBoardLockResult:
        """The board's write lock for the repository at `repo`, taken by the calling thread before the answer comes
        back, waiting as the board's lock waits. The answer is entered and left on the thread that asked.

        `BoardLockHeld` with the lock already held: `with lock:` runs its block holding it, and leaving the block
        releases it, by an exception too, which goes on. On a thread that already holds it, a second hold answers
        `BoardLockHeld` too, and leaving it keeps the outer hold. `BoardLockRefused` with the lock's kind of failure and
        its message when the lock was not taken, the wait running out or this thread holding another lock of the
        repository among them; nothing is held. `StepRefused` when `repo` is not an absolute path: no lock is asked
        for. Any other exception propagates."""
        try:
            repo = Path(required_repo(cmd.repo, "hold_board_lock"))
        except ValueError as error:
            return StepRefused(str(error))
        try:
            return BoardLockHeld(self._board.held_lock(repo))
        except BoardLockError as error:
            return BoardLockRefused(error.kind, error.message)
```

- [ ] **Step 9: Run the test file to see it pass**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/test_hold_board_lock.py`
Expected: `9 passed`.

If only the row "a lock not taken is refused and holds nothing" fails, and only on the text of the message, copy the
actual message from the failure into `ORDER_REFUSAL` as the literal it shows (it must still begin with
`f"{BOARD_LOCK}: "`); do not loosen the row to `startswith`. If the row fails on anything else (a raised
`BoardLockError`, `made` being `True`, the lock not free), the use case is wrong: fix `held_lock`, not the test.
If `test_the_lock_is_reentrant_on_the_asking_thread` fails because the inner hold is refused, stop and report it (spec:
a stop condition, not to be worked around).

- [ ] **Step 10: Run the neighbouring tests that must not change**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/test_set_card_status.py tests/modules/workflow/application/test_read_card.py tests/modules/workflow/application/test_add_card_comment.py tests/modules/workflow/adapters/test_board_module_board.py`
Expected: all pass (if a file name does not exist, drop it from the command; list them with
`ls tests/modules/workflow/application/ | grep -E "card|board"`).

- [ ] **Step 11: Run the three gates**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no violation. If `no-duplicates` reports `unlocked()` or a test against another file, rewrite the reported
lines inline in this file in a different shape; never loosen a guard. If `scenario-coverage` reports a row, read its
fix text: the `then` cell must stay a bare variant name or a variant call. If `xarch` asks for a unit test of
`BoardService.held_lock`, stop and report it (spec stop condition).

Run: `uv run pytest -q -n 4`
Expected: all pass.

- [ ] **Step 12: Check the size**

Run: `git diff -M --numstat HEAD; git status --short`
Expected: six files (five modified, one new), well under 300 changed lines in total (about 190). If over 300, stop
and report.

- [ ] **Step 13: Commit**

```bash
git add tests/modules/workflow/application/test_hold_board_lock.py \
  unlit/modules/workflow/contract/commands.py \
  unlit/modules/workflow/contract/results.py \
  unlit/modules/workflow/contract/__init__.py \
  unlit/modules/workflow/application/services/board_service.py \
  unlit/modules/workflow/application/controller.py
git commit -m "feat(workflow): hold the board's write lock through the controller as a result"
```

(The workflow adds the `Plan-Hash` trailer; if committing by hand outside the workflow, add the `Plan-Hash:` trailer the
docs commit of this plan carries.)

---

## Self-review against the spec

- Contract `HoldBoardLock`, `BoardLockHeld`, `BoardLockRefused`, `HoldBoardLockResult`, exports: Steps 4–6.
- `BoardService.held_lock` with `required_repo(repo, "hold_board_lock")`, entering the lock now, three points in its
  docstring, class docstring grown: Step 7.
- Controller method in `read_card`'s try/except shape, `BoardLockError` imported and caught: Step 8.
- Table rows for every variant, `then` a variant, one literal equality, the `StepRefused` row pinning no lock file:
  Step 2 (`made` column; `unlocked()` removes the file first). The refused row also pins `made == False` (the harness
  raises `LockOrderError` before opening the file).
- Standalone tests named in the spec (leave frees; exception goes on and frees; reentrant; held again; `str` repo):
  Step 2.
- Every `BoardLockHeld` left inside its test: the table via `observed`, each standalone test via `with ... .lock:`.
- No `held_elsewhere(REPO, "board")`; refusal via the git lock on the same thread: Step 2.
- Must not change: no edit to `set_card_status`, `BoardPort`, adapter, `wired.py`, `bootstrap/app.py`; Step 10 reruns
  their tests.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text d9dc1ba4 -->
