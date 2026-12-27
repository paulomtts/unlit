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
