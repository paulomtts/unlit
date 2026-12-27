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
