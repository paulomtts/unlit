# 03.5.2.2 runs: the outbox and the flush Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `runs` gains `CommentOutboxService`: `enqueue` queues a composed `Comment` in the run store's outbox, and
`flush` posts every pending comment on its card exactly once, under the board's write lock, counting board failures,
proved over two new `runs` ports and their fakes.

**Architecture:** Values and errors in `runs/domain/` (`board.py`, `outbox.py`, `errors.py`); the warning's wording in
`runs/application/logic/outbox_warning.py`; the sequence in `runs/application/services/comment_outbox_service.py` over
two ports of `runs`, `RunsBoard` (the three board operations the flush uses) and `OutboxRecords` (the four outbox
writes and reads), each with a fake in `tests/fakes/`. No adapter over another module is built, and `runstore`,
`bootstrap/` and the acceptance tests are not touched: an import from `runs` to `runstore`, `harness` or `workflow`
closes the import cycle of `docs/project/engine-test-map/test_runs.md` Finding 4 (see "Where this plan departs from the
spec").

**Tech Stack:** Python 3.13, pytest, pydantic (`BoardComment` only), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/03-5-2-2-runs-the-bf93cdf1.md` (reproduced verbatim at the end, under "The spec").

## Global Constraints

- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` excepted); the `xarch` guard `no-comments`
  enforces it.
- Docstrings state the contract only: no history, no implementation notes, no comparison with `am`.
- `tests/scenario/` is frozen; the `am` pin (`/home/mtts/Code/agent-manager-pin`, commit `74cc2a0`) is read, never
  edited.
- Never loosen the profile, a guard, a gate or an existing test.
- The engine speaks as `unlit`: the post's author is `"unlit"`, the marker `unlit-key: <key>` (P3 §5).
- The clock is injected (`unlit.kernel.time.Clock`; tests use `tests/fakes/fake_clock.py`'s `FakeClock`); no test reads
  the wall clock.
- The flush runs outside any store transaction: every store call is one call of the port.
- `am`'s warning words are carried unchanged (spec §5.6).
- No adapter over another module's controller; no change to `runstore`, `workflow`, `board`, `harness`,
  `unlit/bootstrap/` or `tests/acceptance/`; `FakeBoardPort` is not changed.
- A port lands in the same commit as its first user: `xarch check --strict` reports a port nothing in the app names as
  `dead-code` (verified: `RunsBoard is a port that nothing else in the app names (dead-code)`). So `RunsBoard` and
  `OutboxRecords` land with `CommentOutboxService` in Task 3, and `xarch` is green only at that task's end.
- Line length is 140 (`ruff.toml`). Imports sorted (`ruff` rule `I`): `tests.*` before `unlit.*`.
- Before creating any file, run `uv run xarch where <path>`; every path below was checked with it.
- The code in this plan was run in this worktree before the plan was written (then removed): with it, the three gates
  were green (`10686 passed`, `All checks passed!`, `OK: no violations`).

## Review Focus

1. A comment already on the board from a flush that died before marking, with trailing whitespace or under a legacy
   `cancelled` header: a person expects it reused, never posted twice. Pinned by the `test_flush` rows `a comment
   already posted with trailing whitespace is reused` and `a legacy cancel comment already on the board is reused`, and
   by `test_a_crash_between_post_and_mark_never_double_posts` (Task 3).
2. A board that refuses its lock with something other than a timeout: a person expects a counted board failure and a
   warning, never a crashed run. Pinned by the row `a refused board lock is a counted board failure` (Task 3).
3. A store that refuses, or a lease lost, in the middle of a flush: a person expects it to propagate at once, nothing
   counted, the board lock left. Pinned by `test_a_lost_lease_while_marking_propagates_and_counts_no_failure`,
   `test_a_store_refusal_while_reading_propagates_before_the_board_is_touched` and
   `test_a_store_refusal_while_marking_propagates_and_counts_no_failure` (Task 3).
4. A card deleted from the board after its comment was queued: a person expects one warning per flush and the comment
   abandoned at the third failure, the other cards posted. Pinned by the rows `a card gone from the board is a counted
   failure`, `the third failure abandons the comment with one warning` and `an abandoned comment is never posted`
   (Task 3).
5. A failure counted while the board lock is still held would hold the project's board lock across a store write.
   A person expects the count after the lock is left and the mark inside it. Pinned by
   `test_a_failure_is_counted_after_the_lock_is_left` (Task 3).

## Where this plan departs from the spec, and why

The spec says "If a rule blocks the work, stop and say so" (§2). One rule blocks part of it. The plan builds the part
the rule allows, records the rest as a finding, and changes no rule. This follows card `b97774ca` of the same milestone
(its spec §1.1), which met the same cycle and built its ports and service with fakes only.

1. **No adapter, no `runstore` use case, no composition-root line, no acceptance test** (spec §3.1 adapters, §3.2,
   §3.4, §5.1, the `RunstoreRunRecords` and `BoardModuleRunsBoard` paragraphs of §5.2-5.3, §6.4, §6.5, §6.6, §6.7).
   `runstore`'s adapters import `runs.contract` (`db_run_rows.py`, `db_run_store.py`, `db_status_reader.py`,
   `run_queries.py`, `run_replay.py`, `store_run_journal.py`), `harness` imports `runstore`, and `workflow` imports
   both. A probe file in `unlit/modules/runs/adapters/` importing `unlit.modules.runstore.contract` made
   `uv run xarch check --strict` report `modules/runs and modules/runstore import each other in a cycle`; one importing
   `unlit.modules.harness.contract` reported the cycle `harness, runs, runstore`. This is
   `docs/project/engine-test-map/test_runs.md` Finding 4, "Milestone 5, the maintainer's call". The four `runstore`
   use cases are not added either: with no `runs` adapter to send them, they would have no caller, and "a port lands in
   the card whose own code first uses it" (M5 §3). The two flushes on one project at once (spec §9, item 2) rest on the
   real adapter sharing the project's one board lock; it cannot be proved until the adapter exists. All of this is the
   new Finding 4 of `test_comments.md` (Task 4).
2. **`OutboxRecords`, not `RunRecords`.** Card `b97774ca`, built in parallel in this milestone, creates
   `unlit/modules/runs/application/ports/run_records.py` (a `RunRecords` with `record_story` and `record_subtask`),
   `tests/fakes/fake_run_records.py` and `tests/modules/runs/application/ports/test_run_records.py`. The same three paths
   here would collide when the branches are integrated. The outbox's four methods are their own need, so they are their
   own port, the shape `runstore` uses (one port per need, spec §3.2): `OutboxRecords` in
   `runs/application/ports/outbox_records.py`, `FakeOutboxRecords` in `tests/fakes/fake_outbox_records.py`, tested in
   `tests/modules/runs/application/ports/test_outbox_records.py`. The contract is spec §5.2's, word for word.
3. **`RunsBoard` has the three members the flush uses** (`comment_add`, `comment_list`, `write_lock`), not seven.
   `show`, `tree`, `roots` and `set_status` have no user in this card; the rest of `RunsBoard`'s users are out of scope
   (§8), and each adds its member with its own code. So `test_runs_board.py` holds those three members' contract and
   the scripted failures of §5.4, not a copy of `workflow`'s whole port table, whose conformance to the real board is
   the adapter's (point 1).
4. **The fakes' scripted lock error.** `FakeRunsBoard.lock_error` is raised before `FakeBoardPort` is reached, so
   `board.lock_entries` and `board.lock_dirs` are both unchanged (spec §5.4 names `lock_entries`).
5. **Docs.** No "Milestone 5: use cases added to runstore" section (point 1), `test_fake_board.md` is not touched (no
   acceptance test `A`), and `test_outbox.md` Finding 1 stays open, now naming the port and the cycle it waits on.
   `test_outbox.md` Finding 6 and `README.md` entry 56 are answered (spec §5.7). The lock deviation's section is written
   (spec §5.5).
6. **Errors are inserted mid-file** (before `class BaseBranchError`), not appended, so this card's edit of
   `runs/domain/errors.py` and its test does not touch the lines other cards of the milestone append at the end.

## File structure

| File | Responsibility | Task |
|---|---|---|
| `unlit/modules/runs/domain/board.py` (new) | `BoardComment`, one comment as the board lists it | 1 |
| `unlit/modules/runs/domain/outbox.py` (new) | `PendingComment`, `FailureCount` (`abandoned`) | 1 |
| `unlit/modules/runs/domain/errors.py` (modify) | `BoardError`, `BoardLockError`, `RecordsRefusedError` | 1 |
| `tests/modules/runs/domain/test_board.py` (new) | unit | 1 |
| `tests/modules/runs/domain/test_outbox.py` (new) | unit | 1 |
| `tests/modules/runs/domain/test_errors.py` (modify) | unit | 1 |
| `unlit/modules/runs/application/logic/outbox_warning.py` (new) | the warning's two wordings | 2 |
| `tests/modules/runs/application/logic/test_outbox_warning.py` (new) | unit | 2 |
| `unlit/modules/runs/application/ports/runs_board.py` (new) | `RunsBoard` | 3 |
| `unlit/modules/runs/application/ports/outbox_records.py` (new) | `OutboxRecords` | 3 |
| `tests/fakes/fake_runs_board.py` (new) | `FakeRunsBoard` over `FakeBoardPort`, with `down`, `failing`, `lock_error` | 3 |
| `tests/fakes/fake_outbox_records.py` (new) | `FakeOutboxRecords`, the outbox in memory | 3 |
| `tests/modules/runs/application/ports/test_runs_board.py` (new) | the fake against the port's contract | 3 |
| `tests/modules/runs/application/ports/test_outbox_records.py` (new) | the fake against the port's contract | 3 |
| `unlit/modules/runs/application/services/comment_outbox_service.py` (new) | `CommentOutboxService.enqueue`, `.flush` | 3 |
| `tests/modules/runs/application/services/test_comment_outbox_service.py` (new) | integration, over the fakes | 3 |
| `docs/project/engine-test-map/test_comments.md`, `test_outbox.md`, `README.md`, `docs/project/engine-deviations.md` | the map and the deviation | 4 |

---

### Task 1: `runs`' board comment, outbox values and errors

**Files:**
- Create: `unlit/modules/runs/domain/board.py`
- Create: `unlit/modules/runs/domain/outbox.py`
- Modify: `unlit/modules/runs/domain/errors.py` (insert before `class BaseBranchError(RuntimeError):`, line 37)
- Test: `tests/modules/runs/domain/test_board.py`, `tests/modules/runs/domain/test_outbox.py` (new)
- Modify: `tests/modules/runs/domain/test_errors.py` (imports at lines 5-16; tests inserted before line 58)

**Interfaces:**
- Consumes: nothing new.
- Produces:
  - `unlit.modules.runs.domain.board.BoardComment(id: str, body: str, author: str)` (pydantic, unknown keys ignored).
  - `unlit.modules.runs.domain.outbox.PendingComment(run_id: str, card_id: str, key: str, body: str, failed_attempts:
    int)` (frozen dataclass).
  - `unlit.modules.runs.domain.outbox.FailureCount(attempts: int, limit: int)` (frozen dataclass) with property
    `abandoned -> bool` (`attempts >= limit`).
  - `unlit.modules.runs.domain.errors.BoardError(message: str, *, error_type: str | None = None)`: `RuntimeError`,
    attributes `message`, `error_type`; `str(error) == message`.
  - `unlit.modules.runs.domain.errors.BoardLockError(message: str, *, kind: str)`: `RuntimeError`, never a
    `BoardError`, attributes `message`, `kind`; `str(error) == message`.
  - `unlit.modules.runs.domain.errors.RecordsRefusedError(kind: str, message: str)`: `RuntimeError`, attributes `kind`,
    `message`; `str(error) == f"{kind}: {message}"`.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/runs/domain/test_board.py`:

```python
from unlit.modules.runs.domain.board import BoardComment


def test_a_board_comment_ignores_an_unknown_key():
    comment = BoardComment.model_validate({"id": "c1", "body": "hello\n", "author": "unlit", "created_at": "2026"})
    assert comment.model_dump() == {"id": "c1", "body": "hello\n", "author": "unlit"}
```

Create `tests/modules/runs/domain/test_outbox.py`:

```python
import dataclasses

import pytest

from unlit.modules.runs.domain.outbox import FailureCount, PendingComment


@pytest.mark.parametrize("attempts, limit, abandoned", [
    pytest.param(0, 3, False, id="no failure is not abandoned"),
    pytest.param(2, 3, False, id="one below the limit is not abandoned"),
    pytest.param(3, 3, True, id="the limit abandons"),
    pytest.param(4, 3, True, id="past the limit stays abandoned"),
])
def test_a_failure_count_is_abandoned_from_its_limit(attempts, limit, abandoned):
    assert FailureCount(attempts=attempts, limit=limit).abandoned is abandoned


def test_a_failure_count_is_frozen():
    count = FailureCount(attempts=1, limit=3)
    with pytest.raises(dataclasses.FrozenInstanceError):
        count.attempts = 2
    assert count == FailureCount(attempts=1, limit=3)


def test_a_pending_comment_is_frozen():
    pending = PendingComment(run_id="r1", card_id="card-a", key="r1/card-a/done", body="b", failed_attempts=0)
    with pytest.raises(dataclasses.FrozenInstanceError):
        pending.body = "x"
    assert pending == PendingComment(run_id="r1", card_id="card-a", key="r1/card-a/done", body="b", failed_attempts=0)
```

In `tests/modules/runs/domain/test_errors.py`, change the import block (lines 5-16) to:

```python
from unlit.modules.runs.domain.errors import (
    BaseBranchError,
    BoardError,
    BoardLockError,
    CensusOrderError,
    CheckpointMismatchError,
    DependencyCycleError,
    InvalidProfileError,
    MilestoneNotFoundError,
    NotResumableError,
    RecordsRefusedError,
    StoryBlockedError,
    StoryNotFoundError,
    UnreadableProfileError,
)
```

and insert these tests directly above the line `@pytest.mark.parametrize("requested, branches, message", [` (the
base-branch table), leaving two blank lines before it:

```python
@pytest.mark.parametrize("error_type", [
    pytest.param("CardNotFoundError", id="with the board's kind"),
    pytest.param(None, id="without a kind"),
])
def test_a_board_error_carries_the_board_s_message_and_kind(error_type):
    error = BoardError("no card with id nope", error_type=error_type)
    assert (str(error), error.message, error.error_type, isinstance(error, RuntimeError)) == (
        "no card with id nope", "no card with id nope", error_type, True)


def test_a_board_lock_error_carries_its_kind_and_is_not_a_board_error():
    error = BoardLockError("the board lock is busy", kind="LockTimeoutError")
    assert (str(error), error.message, error.kind, isinstance(error, BoardError), isinstance(error, RuntimeError)) == (
        "the board lock is busy", "the board lock is busy", "LockTimeoutError", False, True)


def test_a_records_refusal_names_its_kind_before_its_message():
    error = RecordsRefusedError("StoreBusyError", "the store stayed busy")
    assert (str(error), error.kind, error.message, isinstance(error, RuntimeError)) == (
        "StoreBusyError: the store stayed busy", "StoreBusyError", "the store stayed busy", True)
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/runs/domain/test_board.py tests/modules/runs/domain/test_outbox.py tests/modules/runs/domain/test_errors.py`
Expected: three collection errors, `ModuleNotFoundError: No module named 'unlit.modules.runs.domain.board'`, `... 'unlit.modules.runs.domain.outbox'`
and `ImportError: cannot import name 'BoardError' from 'unlit.modules.runs.domain.errors'`.

- [ ] **Step 3: Write the implementation**

Create `unlit/modules/runs/domain/board.py`:

```python
from pydantic import BaseModel, ConfigDict


class BoardComment(BaseModel):
    """One comment on a card as the board lists it: its id, its body exactly as written, and its author. Any other key
    is dropped."""

    model_config = ConfigDict(extra="ignore")

    id: str
    body: str
    author: str
```

Create `unlit/modules/runs/domain/outbox.py`:

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class PendingComment:
    """One queued board comment as the outbox holds it: the run that queued it, its card, its key, its body exactly as
    queued, and how many posts of it have failed."""

    run_id: str
    card_id: str
    key: str
    body: str
    failed_attempts: int


@dataclass(frozen=True)
class FailureCount:
    """The failed posts of one queued comment, `attempts`, and the store's `limit` of them."""

    attempts: int
    limit: int

    @property
    def abandoned(self) -> bool:
        """True once `attempts` reached `limit`: the comment is never posted again."""
        return self.attempts >= self.limit
```

In `unlit/modules/runs/domain/errors.py`, insert directly above the line `class BaseBranchError(RuntimeError):`
(after `DependencyCycleError`), keeping two blank lines between classes:

```python
class BoardError(RuntimeError):
    """A board operation failed.

    `message` is the board's own message; `str(error)` is exactly `message`. `error_type` names the board's kind of
    failure, and is `None` when the board gave none.
    """

    def __init__(self, message: str, *, error_type: str | None = None) -> None:
        self.message = message
        self.error_type = error_type
        super().__init__(message)


class BoardLockError(RuntimeError):
    """The board's write lock was not taken, and nothing is held: `kind` names the lock's failure (`LockTimeoutError`
    when the wait ran out, or the class name of the error that refused it), `message` says why; `str(error)` is exactly
    `message`. Never a `BoardError`."""

    def __init__(self, message: str, *, kind: str) -> None:
        self.message = message
        self.kind = kind
        super().__init__(message)


class RecordsRefusedError(RuntimeError):
    """The run store refused a write or a read: `kind` is the refusal's name as the store reports it (`StoreBusyError`
    or `NoRunOpenError`), `message` says why; `str(error)` is `f"{kind}: {message}"`."""

    def __init__(self, kind: str, message: str) -> None:
        self.kind = kind
        self.message = message
        super().__init__(f"{kind}: {message}")
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/domain/test_board.py tests/modules/runs/domain/test_outbox.py tests/modules/runs/domain/test_errors.py`
Expected: all pass.

- [ ] **Step 5: Run the three gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: every test passes, `All checks passed!`, `OK: no violations`.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/domain/board.py unlit/modules/runs/domain/outbox.py unlit/modules/runs/domain/errors.py \
  tests/modules/runs/domain/test_board.py tests/modules/runs/domain/test_outbox.py tests/modules/runs/domain/test_errors.py
git commit -m "feat(runs): BoardComment, the outbox's PendingComment and FailureCount, and the board and records errors"
```

---

### Task 2: `outbox_warning`

**Files:**
- Create: `unlit/modules/runs/application/logic/outbox_warning.py`
- Test: `tests/modules/runs/application/logic/test_outbox_warning.py`

**Interfaces:**
- Consumes: `FailureCount` (Task 1), `BoardError` (Task 1, in the test only).
- Produces: `unlit.modules.runs.application.logic.outbox_warning.outbox_warning(key: str, card_id: str, count:
  FailureCount, error: BaseException) -> str`.

- [ ] **Step 1: Write the failing test**

Create `tests/modules/runs/application/logic/test_outbox_warning.py`:

```python
import pytest

from unlit.modules.runs.application.logic.outbox_warning import outbox_warning
from unlit.modules.runs.domain.errors import BoardError
from unlit.modules.runs.domain.outbox import FailureCount

KEY = "r1/card-a/done"
CARD = "card-a"
ERROR = BoardError("the board is down")


@pytest.mark.parametrize("count, warning", [
    pytest.param(FailureCount(attempts=1, limit=3),
                 "board comment r1/card-a/done on card card-a not posted (attempt 1 of 3), will retry: the board is down",
                 id="a first failure will retry"),
    pytest.param(FailureCount(attempts=2, limit=3),
                 "board comment r1/card-a/done on card card-a not posted (attempt 2 of 3), will retry: the board is down",
                 id="one below the limit will retry"),
    pytest.param(FailureCount(attempts=3, limit=3),
                 "board comment r1/card-a/done on card card-a abandoned after 3 failed attempts: the board is down",
                 id="the limit abandons"),
    pytest.param(FailureCount(attempts=5, limit=3),
                 "board comment r1/card-a/done on card card-a abandoned after 5 failed attempts: the board is down",
                 id="past the limit abandons with the count"),
    pytest.param(FailureCount(attempts=1, limit=5),
                 "board comment r1/card-a/done on card card-a not posted (attempt 1 of 5), will retry: the board is down",
                 id="the limit is the count's own"),
])
def test_the_warning_says_retry_or_abandoned(count, warning):
    assert outbox_warning(KEY, CARD, count, ERROR) == warning


def test_the_warning_ends_with_the_error_s_text_as_given():
    error = RuntimeError("  odd: text\nwith a line  ")
    assert outbox_warning(KEY, CARD, FailureCount(attempts=1, limit=3), error).endswith(
        "will retry:   odd: text\nwith a line  ")
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_outbox_warning.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.outbox_warning'`.

- [ ] **Step 3: Write the implementation**

Create `unlit/modules/runs/application/logic/outbox_warning.py`:

```python
from unlit.modules.runs.domain.outbox import FailureCount


def outbox_warning(key: str, card_id: str, count: FailureCount, error: BaseException) -> str:
    """The one warning for a queued comment whose post failed: abandoned once `count` reached its limit, else a retry
    with the attempt and the limit; the error's text ends it."""
    where = f"board comment {key} on card {card_id}"
    if count.abandoned:
        return f"{where} abandoned after {count.attempts} failed attempts: {error}"
    return f"{where} not posted (attempt {count.attempts} of {count.limit}), will retry: {error}"
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_outbox_warning.py`
Expected: 6 passed.

- [ ] **Step 5: Run the three gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: every test passes, `All checks passed!`, `OK: no violations` (checked: the logic file alone, with its test,
is not reported).

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/logic/outbox_warning.py tests/modules/runs/application/logic/test_outbox_warning.py
git commit -m "feat(runs): outbox_warning, the one warning for a comment whose post failed"
```

---

### Task 3: `RunsBoard`, `OutboxRecords`, their fakes, and `CommentOutboxService`

The two ports and the service land in one commit: `xarch check --strict` reports a port no application code names as
`dead-code`. Steps 1-4 bring the ports and fakes; `xarch` reports both ports until Step 7 adds the service. Do not
commit before Step 9.

**Files:**
- Create: `unlit/modules/runs/application/ports/runs_board.py`
- Create: `unlit/modules/runs/application/ports/outbox_records.py`
- Create: `tests/fakes/fake_runs_board.py`
- Create: `tests/fakes/fake_outbox_records.py`
- Create: `unlit/modules/runs/application/services/comment_outbox_service.py`
- Test: `tests/modules/runs/application/ports/test_runs_board.py`
- Test: `tests/modules/runs/application/ports/test_outbox_records.py`
- Test: `tests/modules/runs/application/services/test_comment_outbox_service.py`

**Interfaces:**
- Consumes: `BoardComment`, `PendingComment`, `FailureCount`, `BoardError`, `BoardLockError`, `RecordsRefusedError`
  (Task 1); `outbox_warning` (Task 2); `unlit.modules.runs.domain.comment.Comment(card_id, key, body)` and
  `unlit.modules.runs.application.logic.comments.compose_canceled`, `key` (existing); `unlit.kernel.time.Clock`
  (existing); `tests.fakes.fake_board_port.FakeBoardPort` and `tests.fakes.fake_clock.FakeClock` (existing, unchanged).
- Produces:
  - `RunsBoard` (Protocol): `comment_add(card_id: str, body: str, *, author: str = "unlit", repo_dir: Path | None =
    None) -> str`, `comment_list(card_id: str, *, repo_dir: Path | None = None) -> list[BoardComment]`,
    `write_lock(repo_dir: Path | None) -> AbstractContextManager[None]`.
  - `OutboxRecords` (Protocol): `enqueue_comment(*, run_id: str, card_id: str, key: str, body: str, now: datetime) ->
    None`, `pending_comments(run_id: str | None, card_ids: Sequence[str] | None) -> list[PendingComment]`,
    `mark_comment_posted(key: str, comment_id: str, now: datetime) -> None`, `record_comment_failure(key: str) ->
    FailureCount`.
  - `FakeRunsBoard(board: FakeBoardPort | None = None)` with attributes `board`, `down: bool`, `failing: set[str]`,
    `lock_error: BoardLockError | None`.
  - `FakeOutboxRecords(limit: int = 3, witness: Callable[[], object] | None = None)` with `rows: dict[str, OutboxRow]`
    (`OutboxRow`: `run_id, card_id, key, body, queued_at, state, failed_attempts, comment_id, posted_at`),
    `calls: list[tuple[str, str | None, object]]`, `errors: dict[str, list[BaseException]]`.
  - `CommentOutboxService(records: OutboxRecords, board: RunsBoard, clock: Clock)` with `enqueue(comment: Comment, *,
    run_id: str, now: datetime) -> None` and `flush(repo_dir: Path, *, run_id: str | None = None, card_ids:
    Sequence[str] | None = None) -> list[str]`; module constant `AUTHOR = "unlit"`.

- [ ] **Step 1: Write the fakes and the failing port tests**

Create `tests/fakes/fake_runs_board.py`:

```python
from collections.abc import Iterator
from contextlib import AbstractContextManager, contextmanager
from pathlib import Path

from tests.fakes.fake_board_port import FakeBoardPort
from unlit.modules.runs.domain.board import BoardComment
from unlit.modules.runs.domain.errors import BoardError, BoardLockError
from unlit.modules.workflow.domain.errors import BoardError as WorkflowBoardError


class FakeRunsBoard:
    """`RunsBoard` over a `FakeBoardPort`, kept as `board`: each operation is the fake board's, its comments as `runs`'
    `BoardComment`, its `BoardError` re-raised as `runs`' with the same message and `error_type`. `board`'s `writes`,
    `calls`, `call_dirs`, `lock_entries`, `lock_dirs`, `comments` and its seeding read and work as on `FakeBoardPort`.

    Scripted failures: while `down` is true, every operation raises `BoardError("the board is down")`; an operation on a
    card in `failing` raises `BoardError(f"card {card_id} is failing")`; when `lock_error` is set, entering
    `write_lock` raises it. Each is raised before `board` is reached, so nothing is recorded and nothing is held.
    """

    def __init__(self, board: FakeBoardPort | None = None) -> None:
        self.board = board if board is not None else FakeBoardPort()
        self.down = False
        self.failing: set[str] = set()
        self.lock_error: BoardLockError | None = None

    def comment_add(self, card_id: str, body: str, *, author: str = "unlit", repo_dir: Path | None = None) -> str:
        self.refuse(card_id)
        try:
            return self.board.comment_add(card_id, body, author=author, repo_dir=repo_dir)
        except WorkflowBoardError as error:
            raise BoardError(error.message, error_type=error.error_type) from error

    def comment_list(self, card_id: str, *, repo_dir: Path | None = None) -> list[BoardComment]:
        self.refuse(card_id)
        try:
            listed = self.board.comment_list(card_id, repo_dir=repo_dir)
        except WorkflowBoardError as error:
            raise BoardError(error.message, error_type=error.error_type) from error
        return [BoardComment(id=each.id, body=each.body, author=each.author) for each in listed]

    def write_lock(self, repo_dir: Path | None) -> AbstractContextManager[None]:
        return self.locked(repo_dir)

    @contextmanager
    def locked(self, repo_dir: Path | None) -> Iterator[None]:
        if self.lock_error is not None:
            raise self.lock_error
        with self.board.write_lock(repo_dir):
            yield

    def refuse(self, card_id: str) -> None:
        if self.down:
            raise BoardError("the board is down")
        if card_id in self.failing:
            raise BoardError(f"card {card_id} is failing")
```

Create `tests/fakes/fake_outbox_records.py`:

```python
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime

from unlit.modules.runs.domain.outbox import FailureCount, PendingComment


@dataclass
class OutboxRow:
    """One queued comment as `FakeOutboxRecords` stores it."""

    run_id: str
    card_id: str
    key: str
    body: str
    queued_at: datetime
    state: str = "pending"
    failed_attempts: int = 0
    comment_id: str | None = None
    posted_at: datetime | None = None


class FakeOutboxRecords:
    """`OutboxRecords` in memory: `rows` keyed by key, in insertion order, each with its state (`pending`, `posted`,
    `abandoned`), its failures, the id and time it was posted at, and the time it was queued at.

    `calls` lists every call as `(name, key or None, witnessed)`, `witnessed` being `witness()` at the call, `None`
    without a witness. `errors` scripts failures by method name: a call whose list is not empty pops its first error and
    raises it before anything changes.
    """

    def __init__(self, limit: int = 3, witness: Callable[[], object] | None = None) -> None:
        self.limit = limit
        self.witness = witness
        self.rows: dict[str, OutboxRow] = {}
        self.calls: list[tuple[str, str | None, object]] = []
        self.errors: dict[str, list[BaseException]] = {}

    def enqueue_comment(self, *, run_id: str, card_id: str, key: str, body: str, now: datetime) -> None:
        self.called("enqueue_comment", key)
        self.rows.setdefault(key, OutboxRow(run_id=run_id, card_id=card_id, key=key, body=body, queued_at=now))

    def pending_comments(self, run_id: str | None, card_ids: Sequence[str] | None) -> list[PendingComment]:
        self.called("pending_comments", None)
        cards = None if card_ids is None else set(card_ids)
        kept = [
            row for row in self.rows.values()
            if row.state == "pending"
            and (run_id is None or row.run_id == run_id)
            and (cards is None or row.card_id in cards)
        ]
        ordered = sorted(kept, key=lambda row: row.queued_at)
        return [
            PendingComment(run_id=row.run_id, card_id=row.card_id, key=row.key, body=row.body,
                           failed_attempts=row.failed_attempts)
            for row in ordered
        ]

    def mark_comment_posted(self, key: str, comment_id: str, now: datetime) -> None:
        self.called("mark_comment_posted", key)
        row = self.rows.get(key)
        if row is not None:
            row.state, row.comment_id, row.posted_at = "posted", comment_id, now

    def record_comment_failure(self, key: str) -> FailureCount:
        self.called("record_comment_failure", key)
        row = self.rows.get(key)
        if row is None:
            return FailureCount(attempts=0, limit=self.limit)
        row.failed_attempts += 1
        if row.state == "pending" and row.failed_attempts >= self.limit:
            row.state = "abandoned"
        return FailureCount(attempts=row.failed_attempts, limit=self.limit)

    def called(self, name: str, key: str | None) -> None:
        self.calls.append((name, key, None if self.witness is None else self.witness()))
        pending = self.errors.get(name)
        if pending:
            raise pending.pop(0)
```

Create `tests/modules/runs/application/ports/test_runs_board.py`:

```python
import threading
from pathlib import Path

import pytest

from tests.fakes.fake_runs_board import FakeRunsBoard
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.domain.board import BoardComment
from unlit.modules.runs.domain.errors import BoardError, BoardLockError

REPO = Path("/w/repo")


def seeded(*card_ids: str) -> FakeRunsBoard:
    fake = FakeRunsBoard()
    for card_id in card_ids:
        fake.board.add_card(card_id, card_id=card_id)
    return fake


def test_comment_list_answers_runs_comments_oldest_first():
    fake = seeded("T")
    fake.board.add_comment("T", "first", author="reviewer", comment_id="c1")
    fake.board.add_comment("T", "second", comment_id="c2")
    board: RunsBoard = fake
    assert board.comment_list("T") == [BoardComment(id="c1", body="first", author="reviewer"),
                                       BoardComment(id="c2", body="second", author="unlit")]


def test_comment_add_answers_the_new_id_and_keeps_the_body_byte_for_byte():
    body = "  leading space\n$(touch pwned)\n`echo x`\n\ttab, accents é, check ✓\n"
    fake = seeded("T")
    board: RunsBoard = fake
    new_id = board.comment_add("T", body)
    assert board.comment_list("T") == [BoardComment(id=new_id, body=body, author="unlit")]
    assert fake.board.writes == [("comment_add", "T", body, "unlit")]


def test_the_same_comment_twice_is_two_comments():
    fake = seeded("T")
    board: RunsBoard = fake
    first = board.comment_add("T", "same", author="reviewer")
    second = board.comment_add("T", "same", author="reviewer")
    assert (first != second, [each.id for each in board.comment_list("T")]) == (True, [first, second])


@pytest.mark.parametrize("when, then", [
    pytest.param(lambda board: board.comment_add("nope", "orphan"), ("no entity with id nope", "EntityNotFoundError"),
                 id="comment_add on an unknown card"),
    pytest.param(lambda board: board.comment_add("T", "  \n\t"), ("comment body is empty", "EmptyCommentError"),
                 id="a whitespace-only comment body"),
    pytest.param(lambda board: board.comment_list("nope"), ("no entity with id nope", "EntityNotFoundError"),
                 id="comment_list of an unknown card"),
])
def test_a_board_refusal_is_runs_board_error(when, then):
    fake = seeded("T")
    board: RunsBoard = fake
    with pytest.raises(BoardError) as raised:
        when(board)
    assert (raised.value.message, raised.value.error_type, fake.board.writes) == (*then, [])


def test_the_write_lock_is_reentrant_and_records_its_repo_dir():
    fake = FakeRunsBoard()
    board: RunsBoard = fake
    with board.write_lock(REPO), board.write_lock(None):
        held = (fake.board.lock_held, fake.board.lock_entries)
    assert (held, fake.board.lock_held, fake.board.lock_dirs) == ((True, 1), False, [REPO, None])


def test_calls_say_whether_the_calling_thread_held_the_lock():
    fake = seeded("T")
    board: RunsBoard = fake
    with board.write_lock(REPO):
        board.comment_list("T", repo_dir=REPO)
        other = threading.Thread(target=board.comment_list, args=("T",))
        other.start()
        other.join()
    assert (fake.board.calls, fake.board.call_dirs) == ([("comment_list", True), ("comment_list", False)], [REPO, None])


@pytest.mark.parametrize("arrange, when, message", [
    pytest.param(lambda fake: setattr(fake, "down", True), lambda board: board.comment_list("T"), "the board is down",
                 id="a down board refuses a read"),
    pytest.param(lambda fake: setattr(fake, "down", True), lambda board: board.comment_add("T", "x"),
                 "the board is down", id="a down board refuses a write"),
    pytest.param(lambda fake: fake.failing.add("T"), lambda board: board.comment_add("T", "x"), "card T is failing",
                 id="a failing card refuses a write"),
    pytest.param(lambda fake: fake.failing.add("T"), lambda board: board.comment_list("T"), "card T is failing",
                 id="a failing card refuses a read"),
])
def test_a_scripted_failure_reaches_nothing(arrange, when, message):
    fake = seeded("T")
    arrange(fake)
    board: RunsBoard = fake
    with pytest.raises(BoardError) as raised:
        when(board)
    assert (raised.value.message, raised.value.error_type, fake.board.calls, fake.board.writes) == (message, None, [], [])


def test_a_failing_card_leaves_the_other_cards_alone():
    fake = seeded("T", "U")
    fake.failing.add("T")
    board: RunsBoard = fake
    board.comment_add("U", "fine")
    assert fake.board.writes == [("comment_add", "U", "fine", "unlit")]


def test_a_scripted_lock_error_raises_on_entry_and_holds_nothing():
    fake = FakeRunsBoard()
    fake.lock_error = BoardLockError("the board lock is busy", kind="LockTimeoutError")
    board: RunsBoard = fake
    with pytest.raises(BoardLockError) as raised:
        board.write_lock(REPO).__enter__()
    assert (raised.value.kind, fake.board.lock_held, fake.board.lock_entries, fake.board.lock_dirs) == (
        "LockTimeoutError", False, 0, [])
```

Create `tests/modules/runs/application/ports/test_outbox_records.py`:

```python
from datetime import UTC, datetime, timedelta

import pytest

from tests.fakes.fake_outbox_records import FakeOutboxRecords
from unlit.modules.runs.application.ports.outbox_records import OutboxRecords
from unlit.modules.runs.domain.outbox import FailureCount, PendingComment

START = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)


def at(minutes: int) -> datetime:
    return START + timedelta(minutes=minutes)


def queue(records: OutboxRecords, key: str, *, card_id: str = "card-a", run_id: str = "r1", minutes: int = 0) -> None:
    records.enqueue_comment(run_id=run_id, card_id=card_id, key=key, body=f"body of {key}", now=at(minutes))


def keys(records: OutboxRecords, run_id: str | None = None, card_ids: list[str] | None = None) -> list[str]:
    return [each.key for each in records.pending_comments(run_id, card_ids)]


def test_a_queued_comment_is_pending_with_its_fields():
    records: OutboxRecords = FakeOutboxRecords()
    queue(records, "k1")
    assert records.pending_comments(None, None) == [
        PendingComment(run_id="r1", card_id="card-a", key="k1", body="body of k1", failed_attempts=0)]


@pytest.mark.parametrize("settle", [
    pytest.param(lambda records: None, id="pending"),
    pytest.param(lambda records: records.mark_comment_posted("k1", "c1", at(5)), id="posted"),
    pytest.param(lambda records: [records.record_comment_failure("k1") for _ in range(3)], id="abandoned"),
])
def test_a_key_already_queued_in_any_state_is_left_as_it_was(settle):
    fake = FakeOutboxRecords()
    records: OutboxRecords = fake
    records.enqueue_comment(run_id="r1", card_id="card-a", key="k1", body="first", now=at(0))
    settle(records)
    before = [(row.body, row.state, row.failed_attempts, row.queued_at) for row in fake.rows.values()]
    records.enqueue_comment(run_id="r2", card_id="card-b", key="k1", body="second", now=at(9))
    assert [(row.body, row.state, row.failed_attempts, row.queued_at) for row in fake.rows.values()] == before


def test_pending_comments_are_oldest_first_then_in_insertion_order():
    records: OutboxRecords = FakeOutboxRecords()
    queue(records, "late", minutes=5)
    queue(records, "tie-1", minutes=1)
    queue(records, "early", minutes=0)
    queue(records, "tie-2", minutes=1)
    assert keys(records) == ["early", "tie-1", "tie-2", "late"]


@pytest.mark.parametrize("run_id, card_ids, kept", [
    pytest.param(None, None, ["a1", "b1", "a2"], id="no filter keeps every pending comment"),
    pytest.param("r1", None, ["a1", "b1"], id="a run keeps that run's"),
    pytest.param(None, ["card-a"], ["a1", "a2"], id="cards keep those cards' across runs"),
    pytest.param("r1", ["card-a"], ["a1"], id="both filters AND"),
    pytest.param(None, [], [], id="an empty card filter matches nothing"),
])
def test_the_filters(run_id, card_ids, kept):
    records: OutboxRecords = FakeOutboxRecords()
    queue(records, "a1", card_id="card-a", run_id="r1", minutes=0)
    queue(records, "b1", card_id="card-b", run_id="r1", minutes=1)
    queue(records, "a2", card_id="card-a", run_id="r2", minutes=2)
    assert keys(records, run_id, card_ids) == kept


@pytest.mark.parametrize("settle", [
    pytest.param(lambda records: None, id="pending"),
    pytest.param(lambda records: [records.record_comment_failure("k1") for _ in range(3)], id="abandoned"),
])
def test_a_marked_comment_is_posted_whatever_its_state(settle):
    fake = FakeOutboxRecords()
    records: OutboxRecords = fake
    queue(records, "k1")
    settle(records)
    records.mark_comment_posted("k1", "c1", at(5))
    row = fake.rows["k1"]
    assert ((row.state, row.comment_id, row.posted_at), keys(records)) == (("posted", "c1", at(5)), [])


def test_marking_an_unknown_key_changes_nothing():
    fake = FakeOutboxRecords()
    records: OutboxRecords = fake
    queue(records, "k1")
    records.mark_comment_posted("ghost", "c1", at(5))
    assert (list(fake.rows), keys(records)) == (["k1"], ["k1"])


def test_failures_count_up_to_the_limit_and_abandon():
    records: OutboxRecords = FakeOutboxRecords()
    queue(records, "k1")
    counts = [records.record_comment_failure("k1") for _ in range(4)]
    assert (counts, keys(records)) == (
        [FailureCount(1, 3), FailureCount(2, 3), FailureCount(3, 3), FailureCount(4, 3)], [])


def test_a_pending_comment_below_the_limit_keeps_its_failures():
    records: OutboxRecords = FakeOutboxRecords(limit=5)
    queue(records, "k1")
    records.record_comment_failure("k1")
    assert [each.failed_attempts for each in records.pending_comments(None, None)] == [1]


def test_a_posted_comment_counts_a_failure_and_stays_posted():
    fake = FakeOutboxRecords()
    records: OutboxRecords = fake
    queue(records, "k1")
    records.mark_comment_posted("k1", "c1", at(5))
    counts = [records.record_comment_failure("k1") for _ in range(3)]
    assert (counts[-1], fake.rows["k1"].state) == (FailureCount(3, 3), "posted")


def test_an_unknown_key_counts_nothing():
    fake = FakeOutboxRecords()
    records: OutboxRecords = fake
    assert (records.record_comment_failure("ghost"), fake.rows) == (FailureCount(0, 3), {})


@pytest.mark.parametrize("name, when", [
    pytest.param("enqueue_comment", lambda records: queue(records, "k2"), id="enqueue"),
    pytest.param("pending_comments", lambda records: records.pending_comments(None, None), id="pending"),
    pytest.param("mark_comment_posted", lambda records: records.mark_comment_posted("k1", "c1", at(5)), id="mark"),
    pytest.param("record_comment_failure", lambda records: records.record_comment_failure("k1"), id="failure"),
])
def test_a_scripted_error_is_raised_before_anything_changes(name, when):
    fake = FakeOutboxRecords()
    records: OutboxRecords = fake
    queue(records, "k1")
    error = RuntimeError("scripted")
    fake.errors[name] = [error]
    with pytest.raises(RuntimeError) as raised:
        when(records)
    row = fake.rows["k1"]
    assert (raised.value, list(fake.rows), row.state, row.failed_attempts, fake.errors[name]) == (
        error, ["k1"], "pending", 0, [])


def test_calls_are_listed_with_their_key_and_what_the_witness_saw():
    seen = iter(["first", "second"])
    fake = FakeOutboxRecords(witness=lambda: next(seen))
    records: OutboxRecords = fake
    queue(records, "k1")
    records.pending_comments(None, None)
    assert fake.calls == [("enqueue_comment", "k1", "first"), ("pending_comments", None, "second")]
```

- [ ] **Step 2: Run the port tests to verify they fail**

Run: `uv run pytest -q tests/modules/runs/application/ports/test_runs_board.py tests/modules/runs/application/ports/test_outbox_records.py`
Expected: two collection errors, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.ports.runs_board'`
and `... 'unlit.modules.runs.application.ports.outbox_records'`.

- [ ] **Step 3: Write the two ports**

Create `unlit/modules/runs/application/ports/runs_board.py`:

```python
from contextlib import AbstractContextManager
from pathlib import Path
from typing import Protocol

from unlit.modules.runs.domain.board import BoardComment


class RunsBoard(Protocol):
    """The board `runs` writes its comments to.

    `repo_dir` names the directory whose board is meant; `None` means the working directory's. Every failure of an
    operation is a `BoardError` carrying the board's own message, unchanged. Reads take no lock and nothing is cached.
    """

    def comment_add(self, card_id: str, body: str, *, author: str = "unlit", repo_dir: Path | None = None) -> str:
        """Adds a comment with `body` exactly as given and answers its new id. Not safe to repeat: a second call adds a
        second comment."""
        ...

    def comment_list(self, card_id: str, *, repo_dir: Path | None = None) -> list[BoardComment]:
        """Every comment on the card, oldest first, every author included; `[]` when it has none."""
        ...

    def write_lock(self, repo_dir: Path | None) -> AbstractContextManager[None]:
        """The board's write lock for `repo_dir`, held with `with`: reentrant on one thread, exclusive across threads
        and processes. A failure to take it is raised as a `BoardLockError` on entry, holding nothing, never as a
        `BoardError`."""
        ...
```

Create `unlit/modules/runs/application/ports/outbox_records.py`:

```python
from collections.abc import Sequence
from datetime import datetime
from typing import Protocol

from unlit.modules.runs.domain.outbox import FailureCount, PendingComment


class OutboxRecords(Protocol):
    """The run store's outbox of board comments, as `runs` queues, reads and settles them.

    A store refusal raises `RecordsRefusedError`; anything else, a lost lease included, propagates unchanged.
    """

    def enqueue_comment(self, *, run_id: str, card_id: str, key: str, body: str, now: datetime) -> None:
        """Queues `body` for `card_id` as `pending` under `key`, once: a key already queued, in any state, is left
        exactly as it was."""
        ...

    def pending_comments(self, run_id: str | None, card_ids: Sequence[str] | None) -> list[PendingComment]:
        """Every `pending` comment, oldest first (enqueue time, then insertion order). A given `run_id` keeps that run's,
        given `card_ids` keep those cards' across runs; both filters AND, and an empty `card_ids` matches nothing."""
        ...

    def mark_comment_posted(self, key: str, comment_id: str, now: datetime) -> None:
        """Records that `key`'s comment is on the board as `comment_id`, posted at `now`: its state becomes `posted`,
        whatever it was. An unknown key changes nothing."""
        ...

    def record_comment_failure(self, key: str) -> FailureCount:
        """Counts one failed post of `key` and answers the new count with the limit. A `pending` comment reaching the
        limit becomes `abandoned` and is never `pending` again; a `posted` or `abandoned` one keeps its state and still
        counts. An unknown key changes nothing and answers `FailureCount(0, limit)`."""
        ...
```

- [ ] **Step 4: Run the port tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/application/ports/test_runs_board.py tests/modules/runs/application/ports/test_outbox_records.py`
Expected: all pass.

- [ ] **Step 5: Write the failing service test**

Create `tests/modules/runs/application/services/test_comment_outbox_service.py`:

```python
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_outbox_records import FakeOutboxRecords
from tests.fakes.fake_runs_board import FakeRunsBoard
from unlit.modules.runs.application.logic.comments import compose_canceled, key
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.domain.comment import Comment
from unlit.modules.runs.domain.errors import BoardLockError, RecordsRefusedError

RUN = "r1"
OTHER_RUN = "r2"
CARD = "card-476f1040"
REPO = Path("/w/repo")
START = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)
NOW = datetime(2026, 12, 3, 13, 0, tzinfo=UTC)
BRANCH = "m12/task-x-476f1040"
RELAUNCH = "unlit run --milestone ms-21f4cf06"


class LeaseLost(BaseException):
    """A lost lease, as the store raises it: a `BaseException`, never caught as a failure."""


class Crash(Exception):
    """A crash between the post and the mark."""


@dataclass
class Rig:
    records: FakeOutboxRecords
    runs_board: FakeRunsBoard
    clock: FakeClock
    service: CommentOutboxService
    seeded: int = 0


def rig() -> Rig:
    runs_board = FakeRunsBoard()
    records = FakeOutboxRecords(witness=lambda: runs_board.board.lock_held)
    clock = FakeClock(NOW)
    return Rig(records, runs_board, clock, CommentOutboxService(records, runs_board, clock))


def at(minutes: int) -> datetime:
    return START + timedelta(minutes=minutes)


def comment(card_id: str, event: str, run_id: str = RUN) -> Comment:
    comment_key = key(run_id, card_id, event)
    return Comment(card_id=card_id, key=comment_key, body=f"unlit · {event} · run {run_id}\nunlit-key: {comment_key}")


def legacy_cancel(card_id: str) -> Comment:
    comment_key = key(RUN, card_id, "cancelled")
    body = "\n".join([f"unlit · cancelled · run {RUN}", f"branch: {BRANCH}", f"relaunch: `{RELAUNCH}`",
                      f"unlit-key: {comment_key}"])
    return Comment(card_id=card_id, key=comment_key, body=body)


def current_cancel(card_id: str) -> Comment:
    return compose_canceled(run_id=RUN, card_id=card_id, before_phase=None, branch=BRANCH, relaunch=RELAUNCH)


def cards(*card_ids: str) -> Callable[[Rig], None]:
    def seed(each: Rig) -> None:
        for card_id in card_ids:
            each.runs_board.board.add_card(card_id, card_id=card_id)
    return seed


def queued(queued_comment: Comment, minutes: int, run_id: str = RUN) -> Callable[[Rig], None]:
    def seed(each: Rig) -> None:
        each.service.enqueue(queued_comment, run_id=run_id, now=at(minutes))
    return seed


def on_board(card_id: str, body: str, comment_id: str) -> Callable[[Rig], None]:
    def seed(each: Rig) -> None:
        each.runs_board.board.add_comment(card_id, body, comment_id=comment_id)
    return seed


def down(each: Rig) -> None:
    each.runs_board.down = True


def failing(card_id: str) -> Callable[[Rig], None]:
    def seed(each: Rig) -> None:
        each.runs_board.failing.add(card_id)
    return seed


def lock_refused(kind: str) -> Callable[[Rig], None]:
    def seed(each: Rig) -> None:
        each.runs_board.lock_error = BoardLockError(f"the board lock was not taken ({kind})", kind=kind)
    return seed


def failures(record_key: str, count: int) -> Callable[[Rig], None]:
    def seed(each: Rig) -> None:
        for _ in range(count):
            each.records.record_comment_failure(record_key)
        each.records.calls.clear()
    return seed


def built(*steps: Callable[[Rig], None]) -> Rig:
    each = rig()
    for step in steps:
        step(each)
    each.seeded = len(each.runs_board.board.comments)
    return each


def outcome(each: Rig, warnings: list[str]) -> tuple:
    """What a flush left: its warnings, the board's writes, and each row's key, state, failures and comment id, an id
    the flush's own post made written as `NEW`."""
    added = {stored.id for stored in each.runs_board.board.comments[each.seeded:]}
    rows = [(row.key, row.state, row.failed_attempts, NEW if row.comment_id in added else row.comment_id)
            for row in each.records.rows.values()]
    return warnings, each.runs_board.board.writes, rows


A = comment("card-a", "done")
B = comment("card-b", "done")
C = comment("card-c", "done")
OTHER = comment("card-a", "done", run_id=OTHER_RUN)
DOWN = "the board is down"
NEW = "new"


def posted(posted_comment: Comment) -> tuple[str, str, str, str]:
    return ("comment_add", posted_comment.card_id, posted_comment.body, "unlit")


def will_retry(failed: Comment, attempt: int, error: str) -> str:
    return (f"board comment {failed.key} on card {failed.card_id} not posted (attempt {attempt} of 3), will retry:"
            f" {error}")


def abandoned(failed: Comment, attempts: int, error: str) -> str:
    return f"board comment {failed.key} on card {failed.card_id} abandoned after {attempts} failed attempts: {error}"


ROWS = [
    pytest.param((cards("card-a", "card-b", "card-c"), queued(B, 2), queued(C, 3), queued(A, 1)), {},
                 ([], [posted(A), posted(B), posted(C)], [(B.key, "posted", 0, NEW), (C.key, "posted", 0, NEW),
                                                          (A.key, "posted", 0, NEW)]),
                 id="pending comments are posted oldest first as unlit"),
    pytest.param((cards("card-a", "card-b"), queued(A, 0), queued(B, 1)), {"run_id": RUN, "card_ids": ["card-b"]},
                 ([], [posted(B)], [(A.key, "pending", 0, None), (B.key, "posted", 0, NEW)]),
                 id="the card filter keeps only the cards named"),
    pytest.param((cards("card-a"), queued(A, 0), queued(OTHER, 1, run_id=OTHER_RUN)), {"run_id": OTHER_RUN},
                 ([], [posted(OTHER)], [(A.key, "pending", 0, None), (OTHER.key, "posted", 0, NEW)]),
                 id="the run filter keeps only that run's comments"),
    pytest.param((cards("card-a"), queued(A, 0)), {"card_ids": []},
                 ([], [], [(A.key, "pending", 0, None)]),
                 id="an empty card filter posts nothing"),
    pytest.param((cards("card-a"), queued(A, 0), on_board("card-a", A.body + "\n\n  ", "c-prior")), {},
                 ([], [], [(A.key, "posted", 0, "c-prior")]),
                 id="a comment already posted with trailing whitespace is reused"),
    pytest.param((cards(CARD), queued(current_cancel(CARD), 0), on_board(CARD, legacy_cancel(CARD).body, "c-legacy")),
                 {}, ([], [], [(current_cancel(CARD).key, "posted", 0, "c-legacy")]),
                 id="a legacy cancel comment already on the board is reused"),
    pytest.param((cards("card-a"), queued(A, 0), on_board("card-a", A.body + "\nunlit-key: r1/card-a/other", "c-other"),
                  on_board("card-a", f"see unlit-key: {A.key} quoted\nthanks", "c-quote")), {},
                 ([], [posted(A)], [(A.key, "posted", 0, NEW)]),
                 id="a comment ending in another key or quoting the marker is not a match"),
    pytest.param((cards("card-a"), queued(A, 0), on_board("card-a", A.body, "c-first"),
                  on_board("card-a", A.body, "c-second")), {},
                 ([], [], [(A.key, "posted", 0, "c-first")]),
                 id="the first matching comment wins"),
    pytest.param((cards("card-a", "card-b"), queued(A, 0), queued(B, 1), down), {},
                 ([will_retry(A, 1, DOWN), will_retry(B, 1, DOWN)], [],
                  [(A.key, "pending", 1, None), (B.key, "pending", 1, None)]),
                 id="a board that is down leaves every comment pending with one warning each"),
    pytest.param((cards("card-a"), queued(A, 0), failures(A.key, 2), down), {},
                 ([abandoned(A, 3, DOWN)], [], [(A.key, "abandoned", 3, None)]),
                 id="the third failure abandons the comment with one warning"),
    pytest.param((cards("card-a"), queued(A, 0), failures(A.key, 3)), {},
                 ([], [], [(A.key, "abandoned", 3, None)]),
                 id="an abandoned comment is never posted"),
    pytest.param((cards("card-a", "card-b"), queued(A, 0), queued(B, 1), failing("card-a")), {},
                 ([will_retry(A, 1, "card card-a is failing")], [posted(B)],
                  [(A.key, "pending", 1, None), (B.key, "posted", 0, NEW)]),
                 id="one failing card does not block the others"),
    pytest.param((cards("card-b"), queued(A, 0), queued(B, 1)), {},
                 ([will_retry(A, 1, "no entity with id card-a")], [posted(B)],
                  [(A.key, "pending", 1, None), (B.key, "posted", 0, NEW)]),
                 id="a card gone from the board is a counted failure"),
    pytest.param((cards("card-a"), queued(A, 0), lock_refused("LockTimeoutError")), {},
                 ([will_retry(A, 1, "the board lock was not taken (LockTimeoutError)")], [],
                  [(A.key, "pending", 1, None)]),
                 id="a board lock timeout is a counted board failure"),
    pytest.param((cards("card-a"), queued(A, 0), lock_refused("OSError")), {},
                 ([will_retry(A, 1, "the board lock was not taken (OSError)")], [], [(A.key, "pending", 1, None)]),
                 id="a refused board lock is a counted board failure"),
]


@pytest.mark.parametrize("given, when, then", ROWS)
def test_flush(given, when, then):
    each = built(*given)
    assert outcome(each, each.service.flush(REPO, **when)) == then


def test_enqueue_queues_one_pending_row_per_key():
    each = built(queued(A, 0))
    each.service.enqueue(Comment(card_id=A.card_id, key=A.key, body="another body"), run_id=RUN, now=at(1))
    assert [(row.key, row.body, row.state, row.queued_at) for row in each.records.rows.values()] == [
        (A.key, A.body, "pending", at(0))]


def test_a_legacy_queued_cancel_comment_is_not_queued_again():
    each = built(queued(legacy_cancel(CARD), 0))
    each.service.enqueue(current_cancel(CARD), run_id=RUN, now=at(1))
    assert [(row.key, row.body) for row in each.records.rows.values()] == [(current_cancel(CARD).key,
                                                                           legacy_cancel(CARD).body)]


@pytest.mark.parametrize("error", [
    pytest.param(LeaseLost("taken over by t2"), id="a lost lease"),
    pytest.param(RecordsRefusedError("StoreBusyError", "the store stayed busy"), id="a store refusal"),
])
def test_enqueue_on_a_refusing_store_raises_and_writes_no_row(error):
    each = rig()
    each.records.errors["enqueue_comment"] = [error]
    with pytest.raises(type(error)) as raised:
        each.service.enqueue(A, run_id=RUN, now=at(0))
    assert (raised.value, each.records.rows) == (error, {})


def test_each_posted_comment_is_marked_with_its_id_and_the_clock_s_now():
    each = built(cards("card-a", "card-b"), queued(A, 0), queued(B, 1))
    each.service.flush(REPO)
    ids = [stored.id for stored in each.runs_board.board.comments]
    marked = [(row.comment_id, row.posted_at) for row in each.records.rows.values()]
    assert (marked, each.clock.reads) == ([(ids[0], NOW), (ids[1], NOW)], 2)


def test_flush_calls_the_board_only_under_its_write_lock_once_per_row():
    each = built(cards("card-a", "card-b"), queued(A, 0), queued(B, 1))
    each.service.flush(REPO)
    fake = each.runs_board.board
    assert fake.calls == [("comment_list", True), ("comment_add", True)] * 2
    assert (fake.lock_entries, fake.lock_dirs, fake.call_dirs, fake.lock_held) == (2, [REPO, REPO], [REPO] * 4, False)


def test_flush_with_nothing_pending_never_touches_the_board():
    each = built(cards("card-a"))
    fake = each.runs_board.board
    assert each.service.flush(REPO) == []
    assert (fake.calls, fake.lock_entries, fake.lock_dirs, each.clock.reads) == ([], 0, [], 0)


def test_a_board_lock_timeout_reaches_no_board_operation():
    each = built(cards("card-a"), queued(A, 0), lock_refused("LockTimeoutError"))
    each.service.flush(REPO)
    fake = each.runs_board.board
    assert (fake.calls, fake.lock_entries, fake.lock_held) == ([], 0, False)


def test_a_failure_is_counted_after_the_lock_is_left():
    each = built(cards("card-a", "card-b"), queued(A, 0), queued(B, 1), failing("card-a"))
    each.service.flush(REPO)
    settled = [(name, witnessed) for name, _key, witnessed in each.records.calls
               if name in ("record_comment_failure", "mark_comment_posted")]
    assert settled == [("record_comment_failure", False), ("mark_comment_posted", True)]


def test_a_crash_between_post_and_mark_never_double_posts():
    each = built(cards("card-a"), queued(A, 0))
    each.records.errors["mark_comment_posted"] = [Crash("died before marking")]
    with pytest.raises(Crash):
        each.service.flush(REPO)
    first = [stored.id for stored in each.runs_board.board.comments]
    after_crash = ([(row.state, row.failed_attempts) for row in each.records.rows.values()],
                   each.runs_board.board.lock_held)
    assert (len(first), after_crash) == (1, ([("pending", 0)], False))
    assert each.service.flush(REPO) == []
    assert ([(row.state, row.comment_id) for row in each.records.rows.values()], each.runs_board.board.writes) == (
        [("posted", first[0])], [posted(A)])


def test_board_down_leaves_rows_pending_then_posts_them_later():
    each = built(cards("card-a", "card-b"), queued(A, 0), queued(B, 1), down)
    assert len(each.service.flush(REPO)) == 2
    each.runs_board.down = False
    assert each.service.flush(REPO) == []
    assert ([(row.state, row.failed_attempts) for row in each.records.rows.values()], each.runs_board.board.writes) == (
        [("posted", 1), ("posted", 1)], [posted(A), posted(B)])


def test_three_failures_abandon_a_row_with_one_warning_each_flush():
    each = built(cards("card-a"), queued(A, 0), down)
    warnings = [each.service.flush(REPO) for _ in range(3)]
    each.runs_board.down = False
    after = each.service.flush(REPO)
    assert warnings == [[will_retry(A, 1, DOWN)], [will_retry(A, 2, DOWN)], [abandoned(A, 3, DOWN)]]
    assert (after, each.runs_board.board.calls, each.runs_board.board.writes) == ([], [], [])


def test_a_lost_lease_while_marking_propagates_and_counts_no_failure():
    each = built(cards("card-a"), queued(A, 0))
    each.records.errors["mark_comment_posted"] = [LeaseLost("taken over by t2")]
    with pytest.raises(LeaseLost):
        each.service.flush(REPO)
    assert ([(row.state, row.failed_attempts) for row in each.records.rows.values()],
            each.runs_board.board.lock_held) == ([("pending", 0)], False)


def test_a_store_refusal_while_reading_propagates_before_the_board_is_touched():
    each = built(cards("card-a"), queued(A, 0))
    each.records.errors["pending_comments"] = [RecordsRefusedError("NoRunOpenError", "no run is open")]
    with pytest.raises(RecordsRefusedError, match="NoRunOpenError: no run is open"):
        each.service.flush(REPO)
    assert (each.runs_board.board.calls, each.runs_board.board.lock_dirs) == ([], [])


def test_a_store_refusal_while_marking_propagates_and_counts_no_failure():
    each = built(cards("card-a"), queued(A, 0))
    each.records.errors["mark_comment_posted"] = [RecordsRefusedError("StoreBusyError", "the store stayed busy")]
    with pytest.raises(RecordsRefusedError, match="StoreBusyError: the store stayed busy"):
        each.service.flush(REPO)
    assert ([(row.state, row.failed_attempts) for row in each.records.rows.values()],
            each.runs_board.board.lock_held) == ([("pending", 0)], False)
```

- [ ] **Step 6: Run the service test to verify it fails**

Run: `uv run pytest -q tests/modules/runs/application/services/test_comment_outbox_service.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.services.comment_outbox_service'`.

- [ ] **Step 7: Write the service**

Create `unlit/modules/runs/application/services/comment_outbox_service.py`:

```python
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path

from unlit.kernel.time import Clock
from unlit.modules.runs.application.logic.outbox_warning import outbox_warning
from unlit.modules.runs.application.ports.outbox_records import OutboxRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.domain.comment import Comment
from unlit.modules.runs.domain.errors import BoardError, BoardLockError
from unlit.modules.runs.domain.outbox import PendingComment

AUTHOR = "unlit"


class CommentOutboxService:
    """Queues composed comments in the run store's outbox and posts the queued ones on their cards, each exactly once."""

    def __init__(self, records: OutboxRecords, board: RunsBoard, clock: Clock) -> None:
        self._records = records
        self._board = board
        self._clock = clock

    def enqueue(self, comment: Comment, *, run_id: str, now: datetime) -> None:
        """Queues `comment` under its key for `run_id`, once; nothing is posted and nothing is caught."""
        self._records.enqueue_comment(
            run_id=run_id, card_id=comment.card_id, key=comment.key, body=comment.body, now=now
        )

    def flush(self, repo_dir: Path, *, run_id: str | None = None, card_ids: Sequence[str] | None = None) -> list[str]:
        """Posts every pending comment, oldest first, each under the board's write lock, and answers one warning per
        comment whose post failed on the board, in order.

        A comment already on its card, its last line `unlit-key: <key>`, is marked with that comment's id, never posted
        again. A `BoardError` or `BoardLockError` is counted after the lock is left and never raised; every other
        exception propagates at once, counting nothing.
        """
        warnings: list[str] = []
        for row in self._records.pending_comments(run_id, card_ids):
            try:
                with self._board.write_lock(repo_dir):
                    self._post(row, repo_dir)
            except (BoardError, BoardLockError) as error:
                count = self._records.record_comment_failure(row.key)
                warnings.append(outbox_warning(row.key, row.card_id, count, error))
        return warnings

    def _post(self, row: PendingComment, repo_dir: Path) -> None:
        marker = f"unlit-key: {row.key}"
        listed = self._board.comment_list(row.card_id, repo_dir=repo_dir)
        match = next((each for each in listed if each.body.rstrip().endswith(marker)), None)
        if match is None:
            comment_id = self._board.comment_add(row.card_id, row.body, author=AUTHOR, repo_dir=repo_dir)
        else:
            comment_id = match.id
        self._records.mark_comment_posted(row.key, comment_id, self._clock.now())
```

- [ ] **Step 8: Run the service test, then the three gates**

Run: `uv run pytest -q tests/modules/runs/application/services/test_comment_outbox_service.py`
Expected: 30 passed.

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: every test passes, `All checks passed!`, `OK: no violations`.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/runs/application/ports/runs_board.py unlit/modules/runs/application/ports/outbox_records.py \
  unlit/modules/runs/application/services/comment_outbox_service.py \
  tests/fakes/fake_runs_board.py tests/fakes/fake_outbox_records.py \
  tests/modules/runs/application/ports/test_runs_board.py tests/modules/runs/application/ports/test_outbox_records.py \
  tests/modules/runs/application/services/test_comment_outbox_service.py
git commit -m "feat(runs): CommentOutboxService enqueues and flushes the board comments over RunsBoard and OutboxRecords"
```

---

### Task 4: the test map and the deviation

**Files:**
- Modify: `docs/project/engine-test-map/test_comments.md`
- Modify: `docs/project/engine-test-map/test_outbox.md` (Findings 1 and 6, lines 7-8 and 19-22)
- Modify: `docs/project/engine-test-map/README.md` (entries 51 and 56, lines 455-467; the `test_comments.md` row, line 1274)
- Modify: `docs/project/engine-deviations.md` (a new section at the end)

**Interfaces:**
- Consumes: the test names of Tasks 1-3 (the meta-test `tests/architecture/test_map_rows_name_real_tests.py` resolves
  every `X::name` against them) and the Task 3 commit's short hash.
- Produces: nothing code uses.

- [ ] **Step 1: Update `test_comments.md`'s header, abbreviations and findings**

Replace lines 3-7 (from `Source:` to the end of the `Abbreviations:` paragraph) with:

```markdown
Source: `am` at `74cc2a0`, `tests/test_comments.py`, which tests `src/agent_manager/comments.py`. Card `96279f00` maps
the composers (l. 1-367); card `bf93cdf1` maps the outbox (`enqueue`, `flush`, l. 369-449; tests l. 771-1215).

Abbreviations: `C` is `tests/modules/runs/application/logic/test_comments.py`, `D` is
`tests/modules/runs/domain/test_comment.py`, `F` is `tests/modules/runs/application/services/test_comment_outbox_service.py`,
`W` is `tests/modules/runs/application/logic/test_outbox_warning.py`, `B` is
`tests/modules/runs/application/ports/test_runs_board.py`, `K` is
`tests/modules/runs/application/ports/test_outbox_records.py`, `O` is `tests/modules/runs/domain/test_outbox.py`, `G` is
`tests/modules/runs/domain/test_board.py`, `E` is `tests/modules/runs/domain/test_errors.py`.
```

Replace Finding 2 (the two lines starting `2. Queuing and posting`) with:

```markdown
2. Queuing and posting (`enqueue`, `flush`), the post's author `unlit`, and recognising an already-posted comment by its
   last `unlit-key:` line are proved over `FakeOutboxRecords` and `FakeRunsBoard` (`F`). Closed by card `bf93cdf1`.
```

Append after Finding 3:

```markdown
4. The outbox reaches neither the run store nor the board: no adapter carries `OutboxRecords` to `runstore`'s
   controller, which has no outbox use case, nor `RunsBoard` to the `board` module and `harness`'s project lock. An
   import from `runs` to `runstore`, `harness` or `workflow` closes the cycle of
   [test_runs.md, Finding 4](test_runs.md#findings), which `xarch check --strict` refuses. Until one edge is cut,
   `CommentOutboxService` is reached only with fakes, two flushes on one project are not proved to share the one board
   lock, and `runstore`'s `DbOutbox` keeps no port ([test_outbox.md, Finding 1](test_outbox.md#findings)). Milestone 5,
   the maintainer's call.
5. Every failure to take the board's write lock is a counted board failure, a refusal as well as a timeout
   (`F::test_flush`, row `a refused board lock is a counted board failure`). None, by design.
   [engine-deviations.md](../engine-deviations.md#a-refused-board-lock-is-a-counted-outbox-failure)
6. The outbox's store side is its own port, `OutboxRecords`, and the board's is `RunsBoard` with the three operations
   the flush uses; the milestone's other store writes (`RunRecords`) and board operations come with the cards that
   first use them. None, by design.
```

- [ ] **Step 2: Update "Where each name went"**

Replace the line `- `enqueue`, `_post_one`, `_warning`, `flush` → card 03.5.2.2.` with:

```markdown
- `enqueue`, `flush`, `_post_one` → `CommentOutboxService.enqueue`, `.flush` in
  `unlit/modules/runs/application/services/comment_outbox_service.py` (`_post_one` is its flush's private step).
- `_warning` → `outbox_warning` in `unlit/modules/runs/application/logic/outbox_warning.py`.
- `store_outbox.COMMENT_ATTEMPTS` → the store's; `runs` reads it as `FailureCount.limit`
  (`unlit/modules/runs/domain/outbox.py`).
- The in-file `FakeBoard` (`down`, `fail_cards`, `lock_timeout`) → `FakeRunsBoard` (`down`, `failing`, `lock_error`) in
  `tests/fakes/fake_runs_board.py`.
- `_Crash`, `CrashOnFirstMark` → `FakeOutboxRecords`' scripted `mark_comment_posted` error
  (`tests/fakes/fake_outbox_records.py`).
- `board.BoardError`, `locks.LockTimeoutError` → `BoardError`, `BoardLockError` in `unlit/modules/runs/domain/errors.py`.
```

- [ ] **Step 3: Replace the sixteen `left` rows**

Replace the sixteen rows from `| `test_enqueue_queues_one_pending_row_per_key:821` | left | — | card 03.5.2.2 |` through
`| `test_a_lost_lease_while_marking_propagates_and_counts_no_failure:1198` | left | — | card 03.5.2.2 |` with:

```markdown
| `test_enqueue_queues_one_pending_row_per_key:821` | carried | `F::test_enqueue_queues_one_pending_row_per_key` | over `FakeOutboxRecords` |
| `test_a_legacy_queued_cancel_comment_is_not_queued_again:852` | carried | `F::test_a_legacy_queued_cancel_comment_is_not_queued_again` | the legacy body speaks as `unlit` |
| `test_enqueue_on_a_taken_over_store_raises_and_writes_no_row:870` | reshaped | `F::test_enqueue_on_a_refusing_store_raises_and_writes_no_row` | the lost lease is scripted (a test-local `BaseException`), and a `RecordsRefusedError` is a second row; taking a lease over is `runstore`'s |
| `test_flush_posts_pending_rows_oldest_first_as_am:964` | reshaped | `F::test_flush`, `F::test_each_posted_comment_is_marked_with_its_id_and_the_clock_s_now` | row `pending comments are posted oldest first as unlit`; author `unlit`; the mark's time is the injected clock's |
| `test_flush_calls_the_board_only_under_its_write_lock_once_per_row:989` | carried | `F::test_flush_calls_the_board_only_under_its_write_lock_once_per_row` | also `call_dirs` and the lock free after |
| `test_flush_filters_by_run_and_cards:1007` | reshaped | `F::test_flush` | rows `the card filter keeps only the cards named`, `the run filter keeps only that run's comments`, `an empty card filter posts nothing` |
| `test_flush_with_nothing_pending_never_touches_the_board:1028` | carried | `F::test_flush_with_nothing_pending_never_touches_the_board` | also no clock read |
| `test_a_crash_between_post_and_mark_never_double_posts:1037` | carried | `F::test_a_crash_between_post_and_mark_never_double_posts` | the crash is `FakeOutboxRecords`' scripted mark error |
| `test_flush_recognises_a_posted_body_with_trailing_whitespace:1060` | reshaped | `F::test_flush` | row `a comment already posted with trailing whitespace is reused` |
| `test_flush_recognises_a_legacy_cancel_comment_already_on_the_board:1075` | reshaped | `F::test_flush` | row `a legacy cancel comment already on the board is reused` |
| `test_flush_ignores_comments_whose_last_line_is_another_key:1097` | reshaped | `F::test_flush` | row `a comment ending in another key or quoting the marker is not a match` |
| `test_board_down_leaves_rows_pending_with_warnings_then_posts_them_later:1117` | reshaped | `F::test_flush`, `F::test_board_down_leaves_rows_pending_then_posts_them_later` | row `a board that is down leaves every comment pending with one warning each`; the later post is the standalone test |
| `test_a_board_lock_timeout_is_a_counted_board_failure:1141` | reshaped | `F::test_flush`, `F::test_a_board_lock_timeout_reaches_no_board_operation` | row `a board lock timeout is a counted board failure` |
| `test_three_failures_abandon_a_row_with_one_warning:1156` | carried | `F::test_three_failures_abandon_a_row_with_one_warning_each_flush` | |
| `test_one_failing_card_does_not_block_the_others:1182` | reshaped | `F::test_flush` | row `one failing card does not block the others` |
| `test_a_lost_lease_while_marking_propagates_and_counts_no_failure:1198` | carried | `F::test_a_lost_lease_while_marking_propagates_and_counts_no_failure` | the lost lease is a test-local `BaseException` |
```

- [ ] **Step 4: Extend `## Added`**

Append to the end of the `## Added` list:

```markdown
- `F::test_flush`, row `a refused board lock is a counted board failure`: a `BoardLockError` of kind `OSError` is
  counted with one warning (the deviation).
- `F::test_flush`, row `a card gone from the board is a counted failure`: the board's `EntityNotFoundError` is counted,
  the other card posted.
- `F::test_flush`, row `the first matching comment wins`: two comments ending with the key; the older one's id is
  marked.
- `F::test_flush`, row `the third failure abandons the comment with one warning`: the abandon wording at the limit.
- `F::test_flush`, row `an abandoned comment is never posted`: the flush reads only pending comments.
- `F::test_a_failure_is_counted_after_the_lock_is_left`: the failure is counted with the lock free, the mark with it
  held.
- `F::test_a_store_refusal_while_reading_propagates_before_the_board_is_touched`: a `RecordsRefusedError` from
  `pending_comments`, the board never called.
- `F::test_a_store_refusal_while_marking_propagates_and_counts_no_failure`: a `RecordsRefusedError` from
  `mark_comment_posted`, nothing counted, the lock left.
- `W::test_the_warning_says_retry_or_abandoned`, `W::test_the_warning_ends_with_the_error_s_text_as_given`: the two
  wordings, the boundary, the error's text as given.
- `B::test_a_scripted_failure_reaches_nothing`, `B::test_a_scripted_lock_error_raises_on_entry_and_holds_nothing`, and
  the rest of `B`: `FakeRunsBoard` against `RunsBoard`'s contract.
- `K::test_a_key_already_queued_in_any_state_is_left_as_it_was`, `K::test_the_filters`, and the rest of `K`:
  `FakeOutboxRecords` against `OutboxRecords`' contract.
- `O::test_a_failure_count_is_abandoned_from_its_limit`: `FailureCount.abandoned` at the boundary; `O` also pins both
  values frozen.
- `G::test_a_board_comment_ignores_an_unknown_key`.
- `E::test_a_board_error_carries_the_board_s_message_and_kind`,
  `E::test_a_board_lock_error_carries_its_kind_and_is_not_a_board_error`,
  `E::test_a_records_refusal_names_its_kind_before_its_message`.
```

- [ ] **Step 5: Update `test_outbox.md` Findings 1 and 6**

Replace Finding 1 (lines 7-8) with:

```markdown
1. No production code uses `DbOutbox` yet: in `am` its callers are `store/writer.py` and `comments.py` (milestones 2
   and 5). It has no port; the card that first uses it adds one. `runs` names its need as `OutboxRecords` (card
   `bf93cdf1`), whose adapter waits on [test_runs.md, Finding 4](test_runs.md#findings). None, by design.
```

Replace Finding 6 (lines 19-22) with:

```markdown
6. `mark_comment_posted` posts an `abandoned` row, and `record_comment_failure` keeps counting an `abandoned` or
   `posted` row, as in `am` (`T::test_record_comment_failure_on_an_abandoned_row_counts_on_and_it_stays_abandoned`,
   `T::test_mark_comment_posted_posts_an_abandoned_row`). The flush reads only `pending` rows, so it never posts an
   abandoned comment (`tests/modules/runs/application/services/test_comment_outbox_service.py::test_flush`, row `an
   abandoned comment is never posted`); a row abandoned by one flush while another, which read it still pending, posts
   it ends `posted`, which is right: the comment is on the board. None, by design.
```

- [ ] **Step 6: Update `README.md`**

Replace entry 51 (two lines, `51. `DbOutbox` has no port: ...`) with:

```markdown
51. `DbOutbox` has no port: its only user is `DbRunStore`, which no application code uses before the write side and
    `comments.py`; `runs` names its need as `OutboxRecords`, whose adapter waits on the import cycle of test_runs.md
    Finding 4. Milestone 5. [test_outbox.md, Finding 1](test_outbox.md#findings)
```

Replace entry 56 (three lines, `56. An `abandoned` row can still be posted, ...`) with:

```markdown
56. An `abandoned` row can still be posted, and failures keep counting on `posted` and `abandoned` rows, as in `am`;
    the flush reads only `pending` rows, so it never posts an abandoned comment, and a late post of one ends `posted`.
    None, by design. [test_outbox.md, Finding 6](test_outbox.md#findings)
```

Replace the `test_comments.md` row of "Milestone 5: the files mapped" with:

```markdown
| [test_comments.md](test_comments.md) | `tests/test_comments.py` | `96279f00`, `bf93cdf1` | 61 | 61 | 0 | 19 |
```

(`Added` = the 5 entries card `96279f00` listed + the 14 this card lists in Step 4; no row of `## Tests` is `added`.)

- [ ] **Step 7: Add the deviation**

Get the Task 3 commit's short hash: `git log -1 --format=%h --grep="CommentOutboxService enqueues"`. Append to
`docs/project/engine-deviations.md`, with `<hash>` replaced by that hash:

```markdown
## A refused board lock is a counted outbox failure

- **`am`.** `comments.flush` counts a `board.BoardError` or a `locks.LockTimeoutError` as a failed post of the row and
  goes on; any other failure to take the board's write lock propagates out of the flush and can end the run.
- **`unlit`.** `CommentOutboxService.flush` counts every `BoardLockError`, a timeout (`kind` `LockTimeoutError`) or a
  refusal (`kind` the refusing error's class name), as one failed post with one warning, then tries the next row: the
  board contract (`docs/project/board-contract.md` §5) gives both as the one lock failure, and a board failure never
  escalates or changes a run.
- **Differs from.** No recording is known to reach a refused board lock. The pin is
  `tests/modules/runs/application/services/test_comment_outbox_service.py::test_flush`, row `a refused board lock is a
  counted board failure`.
- **Commit.** `<hash>`.
- **Milestone 5.** The replay expects nothing new, unless a recording shows a refused board lock ending a run.
```

- [ ] **Step 8: Run the map's meta-tests, then the three gates**

Run: `uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py`
Expected: all pass. A failure names the map line and the reference it could not resolve or the finding that does not
end in its closing; fix the text, never the meta-test.

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: every test passes, `All checks passed!`, `OK: no violations`.

- [ ] **Step 9: Commit**

```bash
git add docs/project/engine-test-map/test_comments.md docs/project/engine-test-map/test_outbox.md \
  docs/project/engine-test-map/README.md docs/project/engine-deviations.md
git commit -m "docs(test-map): map am's outbox tests to CommentOutboxService, and the refused board lock deviation"
```

---

## Self-review against the spec

- §1 goal: `enqueue` and `flush` (Task 3); the two ports (Task 3, narrowed and renamed: departures 2 and 3); the
  `runstore` use cases are not added (departure 1).
- §2 constraints: placement checked with `xarch where`; ports in `application/ports/`, the sequence in
  `application/services/`, the wording in `application/logic/`; read ports have fakes (`stand-ins`); no controller
  use case; no `bootstrap/` change (departure 1); gates in every task.
- §3.1 `runs` table: every row but the two adapters (Tasks 1-3). §3.2, §3.4: departure 1. §3.3 fakes: `FakeRunsBoard`,
  `FakeOutboxRecords` (Task 3); `FakeCommentOutbox` has no port to stand in for (departure 1).
- §4.1 types: Task 1, fields and messages as written. §4.2: departure 1.
- §5.1: departure 1. §5.2 contract: `OutboxRecords`' docstrings and `FakeOutboxRecords` (Task 3), `K`'s tests.
  §5.3: the three members (departure 3). §5.4: `FakeRunsBoard` and `B`'s scripted-failure tests. §5.5: `F`, every step
  and the deviation (Task 4, Step 7). §5.6: Task 2, the words unchanged. §5.7: Task 4, Step 5.
- §6.1: every `am` row and every added test (Task 3, mapped in Task 4). §6.2: Tasks 1-2. §6.3: Task 3 (`B` narrowed,
  departure 3). §6.4-6.7: departure 1.
- §7 docs: Task 4, less the parts departure 5 names.
- §9 review focus: items 1, 3, 4, 5 pinned (Review Focus above); item 2 rests on the adapter (departure 1, Finding 4).
- Placeholders: none; the one value filled at execution time is the deviation's commit hash, with the command that
  gives it.
- Names: `OutboxRecords`, `FakeOutboxRecords`, `OutboxRow`, `RunsBoard`, `FakeRunsBoard`, `CommentOutboxService`,
  `outbox_warning`, `PendingComment`, `FailureCount`, `BoardComment`, `BoardError`, `BoardLockError`,
  `RecordsRefusedError` are spelled the same in every task.

---

## The spec (verbatim, headings nested under this section)

### 03.5.2.2 runs: the outbox and the flush

Card `bf93cdf1`, story S2 ("Comments") of milestone 5, after card `96279f00` (the composers). Parent design:
`docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited as **M5**), and the phase design
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited as **P3**), sections 5 (l. 95-120), 6 (l. 121-162)
and 7 (l. 164-204). Board contract: `docs/project/board-contract.md` (cited as **BC**). Source: `am` at `74cc2a0`,
`/home/mtts/Code/agent-manager-pin` (read only): `src/agent_manager/comments.py` l. 369-449 (`enqueue`, `_post_one`,
`_warning`, `flush`) and `tests/test_comments.py` l. 771-1215 (the 16 outbox tests and their in-file `FakeBoard`).

#### 1. Goal

`runs` gains the second half of the board comments: queuing a composed `Comment` in the run store's outbox, and the
flush that posts every pending outbox row on its card, exactly once, under the board's write lock. To do it, `runs`
gains its two first ports onto other modules:

- `RunsBoard`: the six board operations and the write lock of BC, over the `board` module's controller and `harness`'s
  project lock (M5 §3, l. 71-73; **Call 3**, l. 213-214);
- `RunRecords`: the store writes `runs` makes, here only the four the outbox needs, over `runstore`'s controller (M5
  §3, l. 64-66). `runstore`'s controller has no outbox use case today, so this card adds four to `runstore`'s
  contract and controller (a small change in another module, with its own tests, recorded in the map).

The behaviour is `am`'s, carried. Changes: the engine speaks as `unlit` (P3 §5, l. 112-116: author `unlit`, marker
`unlit-key:`); the clock is injected; one decided deviation (5.5: every write-lock failure is a counted board failure).

#### 2. Inherited constraints

- Placement by `uv run xarch where`, not `am`'s folders (M5 §3, l. 56-57). Pure rules to `domain/` or
  `application/logic/`; what touches the store or the board goes behind a port in `application/ports/` with an adapter
  in `adapters/`; the sequence is a service in `application/services/` (M5 §3, l. 58-61, 81-84). The comments' outbox
  flush is named as one service (M5 §3, l. 82).
- Other modules are reached only through their `contract/`, by a port of `runs` with an adapter over that module's
  controller (M5 §3, l. 61-63; P3 §6, l. 135-136). A use case `runs` needs and another module's contract lacks is added
  there with its own test, and said in the map (card text; M5 §3, l. 68-70 for the same rule on `workflow`).
- A port lands in the card whose own code first uses it (M5 §3, l. 79-80): both new `runs` ports are named by the
  flush service of this card; the new `runstore` port is named by its new service. A read port (a method returns a
  value) needs a `Fake<Port>` in `tests/fakes/` (`architecture/unlit/testing.md` §6; the `stand-ins` guard).
- The flush runs outside any store transaction (`am`'s X8): every store call it makes is one call of the port.
- The controller of `runs` gains no use case here: "the controller's use cases land with the last card of the story
  that makes each one possible", and no command reaches the flush yet (M5 §8, l. 193-195). This card tests the service
  directly. M5 §8 l. 194-195 says S8 is the first story to touch `unlit/bootstrap/`; this card makes one exception,
  limited to two lines of wiring, justified in 3.4.
- `am`'s `brd` tier is replaced by tests against the board module and `FakeBoardPort` (M5 §6, l. 133-134; P3 §6,
  l. 159-160). `am`'s outbox tests used an in-file `FakeBoard`, not the real `brd`; their board side becomes the tests
  of `RunsBoard`'s fake and adapter (section 6).
- Tests reshaped to `docs/project/testing.md`: each in its folder's tier and shape, no private names, nothing skipped,
  no wall clock (inject the `Clock`, never measure time); one map file per `am` test file; every `Findings` entry ends
  with what closes it (M5 §6, l. 124-132; P3 §7, l. 177-191).
- No `#` comments in `unlit/` or `tests/`; contract-only docstrings; `tests/scenario/` untouched; the pin read only;
  never loosen the profile, a guard, a gate or a test (`CLAUDE.md`). If a rule blocks the work, stop and say so.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green.

#### 3. Placement (each path checked with `uv run xarch where`)

##### 3.1 `runs`

| File | Part | Test (tier) |
|---|---|---|
| `unlit/modules/runs/domain/board.py` (new): `BoardComment` | domain | `tests/modules/runs/domain/test_board.py` (unit) |
| `unlit/modules/runs/domain/errors.py` (add): `BoardError`, `BoardLockError`, `RecordsRefusedError` | domain | `tests/modules/runs/domain/test_errors.py` (unit) |
| `unlit/modules/runs/domain/outbox.py` (new): `PendingComment`, `FailureCount` | domain | `tests/modules/runs/domain/test_outbox.py` (unit) |
| `unlit/modules/runs/application/ports/runs_board.py` (new): `RunsBoard` | ports | `tests/modules/runs/application/ports/test_runs_board.py` (integration, over `FakeRunsBoard`) |
| `unlit/modules/runs/application/ports/run_records.py` (new): `RunRecords` | ports | `tests/modules/runs/application/ports/test_run_records.py` (integration, over `FakeRunRecords`) |
| `unlit/modules/runs/adapters/board_module_runs_board.py` (new): `BoardModuleRunsBoard` | adapters | `tests/modules/runs/adapters/test_board_module_runs_board.py` (unit, stubs) and `tests/acceptance/test_runs_board.py` (acceptance, the wired adapter) |
| `unlit/modules/runs/adapters/runstore_run_records.py` (new): `RunstoreRunRecords` | adapters | `tests/modules/runs/adapters/test_runstore_run_records.py` (unit, a stub controller) |
| `unlit/modules/runs/application/logic/outbox_warning.py` (new): `outbox_warning` | logic | `tests/modules/runs/application/logic/test_outbox_warning.py` (unit) |
| `unlit/modules/runs/application/services/comment_outbox_service.py` (new): `CommentOutboxService` | services | `tests/modules/runs/application/services/test_comment_outbox_service.py` (integration, fakes) |

`Card` and `CardNode` already exist in `runs/domain/published.py` and are reused as the port's records. The adapter's
class is not called `BoardModuleBoard` so the composition root can import it beside `workflow`'s without an alias.

##### 3.2 `runstore` (the use cases `runs` needs, added)

| File | Part | Test (tier) |
|---|---|---|
| `unlit/modules/runstore/domain/published.py` (add): `CommentEntry` | domain | through the tests below |
| `unlit/modules/runstore/contract/commands.py`, `results.py`, `__init__.py` (add) | contract | through the controller test |
| `unlit/modules/runstore/application/ports/comment_outbox.py` (new): `CommentOutbox` | ports | through the controller test, over `FakeCommentOutbox` |
| `unlit/modules/runstore/application/services/outbox_service.py` (new): `OutboxService` | services | through the controller test |
| `unlit/modules/runstore/application/controller.py` (add four methods, a keyword `outbox`) | controller | `tests/modules/runstore/application/test_comment_outbox.py` (integration) |
| `unlit/modules/runstore/adapters/store_comment_outbox.py` (new): `StoreCommentOutbox` | adapters | `tests/modules/runstore/adapters/test_store_comment_outbox.py` (unit, `Mock(spec=DbRunStore)`) |
| `unlit/modules/runstore/adapters/closed_comment_outbox.py` (new): `ClosedCommentOutbox` | adapters | `tests/modules/runstore/adapters/test_closed_comment_outbox.py` (unit) |
| `tests/modules/runstore/application/helpers.py` (add `outbox=`) | test helper | |

The shape is the journal's (`RunJournal`, `JournalService`, `StoreRunJournal`, `ClosedRunJournal`), one port per need.

##### 3.3 Fakes

| File | Stands in for |
|---|---|
| `tests/fakes/fake_runs_board.py`: `FakeRunsBoard` | `RunsBoard`, over a `FakeBoardPort` (Call 3: one fake board serves both ports) |
| `tests/fakes/fake_run_records.py`: `FakeRunRecords` | `RunRecords` |
| `tests/fakes/fake_comment_outbox.py`: `FakeCommentOutbox` | `runstore`'s `CommentOutbox` |

`FakeBoardPort` is not changed: its tests (`tests/modules/workflow/application/ports/test_board.py`) are not touched.

##### 3.4 The composition root, two lines

`unlit/bootstrap/app.py`:

1. `RunstoreController` gains a required keyword `outbox`; the root passes `OutboxService(ClosedCommentOutbox())`, as it
   passes `JournalService(ClosedRunJournal())` today (the controller cannot be built without it).
2. `App` gains `runs_board: BoardModuleRunsBoard`, built as `BoardModuleRunsBoard(board, harness, files)`, beside
   `workflow_board`. This is the only way an acceptance test reaches the real adapter over the real board (the
   conformance of Call 3); it is what `workflow_board` is there for. Nothing else of S8's root is built here.

Run `uv run xarch where` on each new path before creating it; if its answer differs from these tables, follow `xarch`
and say so in the commit.

#### 4. Types

##### 4.1 `runs` domain

- `BoardComment(id: str, body: str, author: str)`: a pydantic model, unknown keys ignored, the shape of
  `workflow/domain/board.py`'s `BoardComment` and BC §2's comment record.
- `BoardError(message, *, error_type=None)`: a `RuntimeError`; `str(error) == message`; `error_type` is the board's
  failure kind or `None` (BC §4).
- `BoardLockError(message, *, kind)`: a `RuntimeError`, never a `BoardError`; `str(error) == message`; `kind` is
  `LockTimeoutError` for a timed-out wait, else the refusing error's class name (BC §5, l. 105).
- `RecordsRefusedError(kind, message)`: a `RuntimeError`; the store refused a write or a read (`kind` is the refusal's
  class name as `runstore` reports it, `StoreBusyError` or `NoRunOpenError`); `str(error) == f"{kind}: {message}"`.
- `PendingComment(run_id, card_id, key, body, failed_attempts: int)`: a frozen dataclass, one queued comment as the
  outbox holds it.
- `FailureCount(attempts: int, limit: int)`: a frozen dataclass; property `abandoned` is `attempts >= limit`. The limit
  is the store's (`COMMENT_ATTEMPTS = 3` in `runstore`'s domain); `runs` holds no copy of it.

##### 4.2 `runstore` published value and contract

- `CommentEntry(run_id, card_id, key, body, failed_attempts: int)`: a frozen dataclass in `domain/published.py`,
  re-exported by `contract/`.
- Commands (frozen dataclasses, docstrings in the style of `RecordPhase`):
  - `EnqueueComment(run_id: str, card_id: str, key: str, body: str, now: datetime)`;
  - `ListPendingComments(run_id: str | None, card_ids: tuple[str, ...] | None)`;
  - `MarkCommentPosted(key: str, comment_id: str, now: datetime)`;
  - `RecordCommentFailure(key: str)`.
- Results: `EnqueueCommentResult = Recorded | RecordRefused`; `MarkCommentPostedResult = Recorded | RecordRefused`;
  `ListPendingCommentsResult = CommentsPending | RecordRefused` with `CommentsPending(entries: tuple[CommentEntry, ...])`;
  `RecordCommentFailureResult = FailureCounted | RecordRefused` with `FailureCounted(attempts: int, limit: int)`.

#### 5. Observable behavior

##### 5.1 `runstore`: the four outbox use cases

`CommentOutbox` (port, a read port): `enqueue_comment(*, run_id, card_id, key, body, now) -> None`,
`pending_comments(run_id: str | None, card_ids: tuple[str, ...] | None) -> list[CommentEntry]`,
`mark_comment_posted(key, comment_id, now) -> None`, `record_comment_failure(key) -> int`. Each raises
`StoreBusyError` when the store gave up after its retries and `NoRunOpenError` when there is no run; anything else
propagates.

`StoreCommentOutbox(store: DbRunStore)` hands each call to the store's method of the same name, unchanged, and turns
each `CommentRow` into a `CommentEntry` (state dropped: every row the store answers is `pending`). The store's errors,
`LeaseLostError` included, propagate unchanged. `ClosedCommentOutbox` raises `NoRunOpenError` on every call, writing
and reading nothing.

`OutboxService(outbox)` passes each command to the port; `record_comment_failure` answers
`FailureCounted(attempts, COMMENT_ATTEMPTS)`; `pending_comments` answers `CommentsPending(tuple(entries))`.

`RunstoreController` gains `enqueue_comment`, `pending_comments`, `mark_comment_posted`, `record_comment_failure`, each
taking its command and answering its result: the success variant, or `RecordRefused(kind, message)` when the port
raised `StoreBusyError` or `NoRunOpenError`. Every other exception propagates, `LeaseLostError` (a `BaseException`)
among them, so a process that lost its lease is never told "refused" and carries on.

##### 5.2 `RunRecords` (port of `runs`, a read port) and `RunstoreRunRecords`

```
enqueue_comment(*, run_id: str, card_id: str, key: str, body: str, now: datetime) -> None
pending_comments(run_id: str | None, card_ids: Sequence[str] | None) -> list[PendingComment]
mark_comment_posted(key: str, comment_id: str, now: datetime) -> None
record_comment_failure(key: str) -> FailureCount
```

Contract (the port's docstrings): `enqueue_comment` queues the comment as `pending` once per key; a key already queued,
in any state, is left exactly as it was. `pending_comments` answers every `pending` comment, oldest first (enqueue time,
then insertion order); a given `run_id` keeps that run's, given `card_ids` keep those cards' across runs, both filters
AND, an empty `card_ids` matches nothing. `mark_comment_posted` takes the comment out of `pending` (state `posted`,
whatever it was); an unknown key changes nothing. `record_comment_failure` counts one failed post and answers the new
count with the limit; a `pending` comment reaching the limit is `abandoned` and never `pending` again; an unknown key
answers `FailureCount(0, limit)`. A store refusal raises `RecordsRefusedError`; anything else, a lost lease included,
propagates unchanged.

`RunstoreRunRecords(runstore)` (`runstore` is a private Protocol of the four controller methods) builds the command,
calls the controller once, and answers: `Recorded` → `None`; `CommentsPending(entries)` → a list of `PendingComment`,
same order, fields copied; `FailureCounted(a, l)` → `FailureCount(a, l)`; `RecordRefused(kind, message)` → raises
`RecordsRefusedError(kind, message)`. `card_ids` is passed as a tuple (`None` stays `None`).

`FakeRunRecords(limit: int = 3, witness: Callable[[], object] | None = None)` is that contract in memory: rows keyed by
key, each with its state (`pending`, `posted`, `abandoned`), `failed_attempts`, `comment_id`, `posted_at`, and the
`now` it was queued at (exposed as `rows`, for the tests to read). `calls` lists every call as `(name, key or None,
witnessed)`, `witnessed` being `witness()` at the call (`None` without a witness). Scripted errors: `errors:
dict[str, list[BaseException]]`, keyed by method name; a call whose list is not empty pops its first error and raises
it before anything changes. `FakeCommentOutbox` is the same for `runstore`'s `CommentOutbox` (answering `CommentEntry`
and an `int`), with `errors` scripted the same way.

##### 5.3 `RunsBoard` (port of `runs`, a read port) and `BoardModuleRunsBoard`

The port is `workflow`'s `BoardPort` (`unlit/modules/workflow/application/ports/board.py`) in `runs`' types: the same
seven members, signatures and docstrings, returning `runs`' `Card`, `CardNode`, `BoardComment`, raising `runs`'
`BoardError` and `BoardLockError`. `comment_add`'s `author` defaults to `"unlit"` (BC §3).

`BoardModuleRunsBoard(board, harness, paths, lock_timeout=None)` behaves exactly as `workflow`'s `BoardModuleBoard`
(the same commands to the `board` controller and `HoldProjectLock(<real path>, "board", lock_timeout)` to `harness`,
the same result-to-record and result-to-error translation, the same messages and `error_type`s, `repo_dir` made real at
each call, `None` the working directory), in `runs`' types. Its lock is the project's one `board` lock: the same lock
`workflow`'s adapter and the rollup take, across threads and processes.

##### 5.4 `FakeRunsBoard`

`FakeRunsBoard(board: FakeBoardPort | None = None)` keeps a `FakeBoardPort` as `board` (a new one when `None`) and is
`RunsBoard` over it: each operation is delegated, its records converted to `runs`' records with equal fields, a
`workflow` `BoardError`/`BoardLockError` re-raised as `runs`' with the same message and `error_type`/`kind`. So
`board.writes`, `board.calls` (with the lock-held flag), `board.call_dirs`, `board.lock_entries`, `board.lock_dirs`,
`board.comments` and `board.add_card`/`board.add_comment` seeding read and work as they do on `FakeBoardPort`.

Scripted failures, which `FakeBoardPort` lacks and `am`'s `FakeBoard` had (`down`, `fail_cards`, `lock_timeout`):

- `down: bool`: while true, every one of the six operations raises `BoardError("the board is down")` without reaching
  `board` (nothing recorded in `board.calls` or `board.writes`);
- `failing: set[str]`: an operation naming a card in it raises `BoardError(f"card {card_id} is failing")` the same way;
- `lock_error: BoardLockError | None`: when set, `write_lock(...)` raises it on entry, holding nothing,
  `board.lock_entries` unchanged.

##### 5.5 `CommentOutboxService`: `enqueue` and `flush`

`CommentOutboxService(records: RunRecords, board: RunsBoard, clock: Clock)`.

**`enqueue(comment: Comment, *, run_id: str, now: datetime) -> None`** (`am` l. 372-388). Queues `comment` under its
key: `records.enqueue_comment(run_id=run_id, card_id=comment.card_id, key=comment.key, body=comment.body, now=now)`.
Nothing is posted and nothing is caught: a lost lease and a `RecordsRefusedError` propagate, and no row is written.

**`flush(repo_dir: Path, *, run_id: str | None = None, card_ids: Sequence[str] | None = None) -> list[str]`** (`am`
l. 419-449). Posts every pending row, oldest first, and answers the warnings, one per failed row, in row order:

1. Reads `records.pending_comments(run_id, card_ids)` once, before touching the board. Nothing pending: the board is
   never called and its lock never taken (`am` l. 1028).
2. For each row, in that order, enters `board.write_lock(repo_dir)` once, and inside it:
   1. `board.comment_list(row.card_id, repo_dir=repo_dir)`;
   2. the first listed comment whose `body.rstrip()` ends with `f"unlit-key: {row.key}"` is this row, posted by an
      earlier flush that died before marking, or by a concurrent flush: its id is used and nothing is added. A comment
      that holds the marker anywhere but at its end (a person quoting it), or ends with another key, is not a match;
   3. otherwise `board.comment_add(row.card_id, row.body, author="unlit", repo_dir=repo_dir)`, the body exactly as
      queued;
   4. `records.mark_comment_posted(row.key, <the id>, clock.now())`: one clock read per marked row.
3. A `BoardError` or a `BoardLockError` (any `kind`) raised for a row is counted after the lock is left:
   `records.record_comment_failure(row.key)`, then one warning (5.6), then the next row. A board failure never stops
   the flush, never raises out of it, and never blocks the other rows (`am`'s B8).
4. Every other exception propagates at once, the lock left: a lost lease (a `BaseException`), a `RecordsRefusedError`,
   a crash between the post and the mark. No failure is counted for them, and the row stays `pending`, so the next
   flush finds the comment already on the board by its last line and only marks it (never a second post).

**Deviation.** `am` counted `locks.LockTimeoutError` only; any other failure to take its lock propagated and could end
the run. `unlit` counts every `BoardLockError` (a timeout or a refusal), since BC §5 gives both as the one lock
failure and B8 says a board failure never escalates or changes a run. A section in `docs/project/engine-deviations.md`
records it (`am` behaviour, `unlit` behaviour, what it differs from — no recording is known to reach a refused lock —,
the commit, and what the replay must expect: nothing, unless a recording shows a refused board lock ending a run).

##### 5.6 `outbox_warning(key, card_id, count: FailureCount, error: BaseException) -> str`

`am` l. 404-416, the words unchanged:

- `count.abandoned`: `f"board comment {key} on card {card_id} abandoned after {count.attempts} failed attempts: {error}"`;
- else: `f"board comment {key} on card {card_id} not posted (attempt {count.attempts} of {count.limit}), will retry: {error}"`.

A pure rule of what the warning says, so it lives in `application/logic/` and the service calls it.

##### 5.7 What this card answers for the store's findings

- `test_outbox.md` Finding 1 (`DbOutbox` has no port): `CommentOutbox`, over `DbRunStore`, is that port. Closed by
  this card.
- `test_outbox.md` Finding 6 (a late post of an `abandoned` row): the flush reads only `pending` rows, so it never
  posts an abandoned comment; a row abandoned by one flush while another, which read it while it was still pending,
  posts it, ends `posted`, which is right: the comment is on the board. `am`'s behaviour is kept. None, by design.

#### 6. Tests

Shapes: integration tests are given/when/then tables (`pytest.param` with an outcome `id`, no branch in the body);
unit tests touch nothing outside; the acceptance test builds the app through `build_app`. No test reads a private
name, no test reads the wall clock (the `FakeClock` gives `now`). Abbreviations used in the map are given in brackets.

##### 6.1 `runs` services, integration: `test_comment_outbox_service.py` [`F`]

Built from `FakeRunRecords`, `FakeRunsBoard` (cards seeded on `fake.board`), `FakeClock`. Each `am` test becomes a
row or a test of the same name, reshaped:

| `am` test | Proves here |
|---|---|
| `test_enqueue_queues_one_pending_row_per_key:821` | two enqueues of one key, other bodies: one pending row with the first body |
| `test_a_legacy_queued_cancel_comment_is_not_queued_again:852` | a queued `unlit · cancelled · …` body under `compose_canceled`'s key; the current composer's comment is not queued again |
| `test_enqueue_on_a_taken_over_store_raises_and_writes_no_row:870` | `FakeRunRecords` scripted to raise a test-local `BaseException` subclass (a lost lease) on enqueue: it propagates, no row; also a `RecordsRefusedError` |
| `test_flush_posts_pending_rows_oldest_first_as_am:964` | three rows queued out of order: `fake.board.writes` posts them oldest first, author `unlit`; each marked with its comment's id and the clock's `now` |
| `test_flush_calls_the_board_only_under_its_write_lock_once_per_row:989` | `board.calls == [("comment_list", True), ("comment_add", True)] * 2`, `lock_entries == 2`, `lock_dirs == [repo, repo]`, `call_dirs` all `repo`, lock free after |
| `test_flush_filters_by_run_and_cards:1007` | `run_id`, `card_ids`, and `card_ids=[]` (touches nothing) |
| `test_flush_with_nothing_pending_never_touches_the_board:1028` | `calls == []`, `lock_entries == 0`, `lock_dirs == []`, `clock.reads == 0` |
| `test_a_crash_between_post_and_mark_never_double_posts:1037` | first mark raises a test-local exception: propagates, the comment is on the board, row pending, 0 failures, lock free; a second flush marks it with that id, no second `comment_add` |
| `test_flush_recognises_a_posted_body_with_trailing_whitespace:1060` | a seeded comment of body + `"\n\n  "`: reused, nothing added |
| `test_flush_recognises_a_legacy_cancel_comment_already_on_the_board:1075` | a seeded `unlit · cancelled` body with the key: reused |
| `test_flush_ignores_comments_whose_last_line_is_another_key:1097` | a comment ending in another key and a person's comment quoting the marker mid-body: neither matches, one post |
| `test_board_down_leaves_rows_pending_with_warnings_then_posts_them_later:1117` | `down`: two warnings `… (attempt 1 of 3), will retry: …`, rows pending at 1 failure, nothing written; then up: both posted |
| `test_a_board_lock_timeout_is_a_counted_board_failure:1141` | `lock_error = BoardLockError(…, kind="LockTimeoutError")`: one warning, `board.calls == []`, row pending at 1 |
| `test_three_failures_abandon_a_row_with_one_warning:1156` | three flushes while down: retry, retry, `abandoned after 3 failed attempts`; then up: nothing called, nothing written |
| `test_one_failing_card_does_not_block_the_others:1182` | `failing={"card-a"}`: one warning, card-b posted |
| `test_a_lost_lease_while_marking_propagates_and_counts_no_failure:1198` | mark raises the test-local `BaseException`: propagates, 0 failures, lock free |

Added, from sections 5.5 and the review focus below:

- `test_a_refused_board_lock_is_a_counted_board_failure`: `BoardLockError(kind="OSError")` → counted, one warning (the
  deviation);
- `test_a_failure_is_counted_after_the_lock_is_left`: `FakeRunRecords(witness=lambda: fake.board.lock_held)` records
  `False` for the `record_comment_failure` call and `True` for `mark_comment_posted`;
- `test_a_card_gone_from_the_board_is_a_counted_failure`: a row whose card is not on the board (`EntityNotFoundError`)
  is counted, others posted;
- `test_a_store_refusal_while_reading_or_marking_propagates`: `RecordsRefusedError` from `pending_comments` (board never
  touched) and from `mark_comment_posted` (no failure counted);
- `test_the_first_matching_comment_wins`: two comments on the card both end with the key: the older one's id is marked.

##### 6.2 `runs` logic and domain, unit

- `test_outbox_warning.py` [`W`]: the two wordings, the boundary (`attempts == limit - 1` retries, `== limit` abandons,
  `> limit` abandons), the error's text as given.
- `test_outbox.py`: `FailureCount.abandoned` at the boundary; both values frozen.
- `test_board.py`: `BoardComment` ignores an unknown key.
- `test_errors.py` (add): `BoardError` text and `error_type`; `BoardLockError` text and `kind`, not a `BoardError`;
  `RecordsRefusedError` text and fields.

##### 6.3 `runs` ports, integration (the fakes against the contract)

- `test_runs_board.py` [`B`]: the tables of `tests/modules/workflow/application/ports/test_board.py` (`test_the_fake`,
  `test_the_fake_refuses`, `test_the_fake_records_writes` and the stand-alone tests of comments and the write lock),
  copied with the same `id`s, over `FakeRunsBoard`, asserting `runs`' types; plus the scripted failures of 5.4 (`down`,
  `failing`, `lock_error`: raised, nothing recorded, nothing held). Test files may not import one another, so the rows
  are copied, as `workflow`'s acceptance test copies them.
- `test_run_records.py` [`K`]: `FakeRunRecords` against 5.2's contract: once per key in any state; oldest first then
  insertion order; the filters and an empty `card_ids`; mark in any state; the count to the limit and abandon; an
  unknown key; scripted errors raised before anything changes.

##### 6.4 `runs` adapters, unit

- `test_board_module_runs_board.py` [`U`]: the tables of `tests/modules/workflow/adapters/test_board_module_board.py`,
  copied with the same `id`s, over stub `board`, `harness`, `paths`, asserting `runs`' types and errors.
- `test_runstore_run_records.py` [`T`]: each method builds its command from its arguments (a `card_ids` list becomes a
  tuple), and each result variant becomes its answer or `RecordsRefusedError`; a `BaseException` from the controller
  propagates.

##### 6.5 Acceptance: `tests/acceptance/test_runs_board.py` [`A`]

Over `build_app(settings).runs_board`, seeded through the `unlit` command line as `tests/acceptance/test_workflow_board.py`
does: the same `id`s as `B`'s tables for every case the real board can be seeded for (the conformance of Call 3),
the comment tests (byte-for-byte body, default author `unlit`, the same comment twice is two comments, oldest first),
and `test_runs_and_workflow_take_one_board_lock`: while `app.workflow_board.write_lock(home)` is held, a probe child
gets `LockTimedOut` on the project's `board` lock through `runs_board`, and `LockHeld` after (the `_PROBE` pattern of
the workflow test).

##### 6.6 `runstore`, integration and unit

- `tests/modules/runstore/application/test_comment_outbox.py`: one table per use case, rows `ok`, `refused busy`,
  `refused no run`, over `FakeCommentOutbox` with a scripted error; `FailureCounted(…, 3)`; `CommentsPending` in the
  outbox's order; `LeaseLostError` propagates out of each use case.
- `test_store_comment_outbox.py`: each call reaches `Mock(spec=DbRunStore)` unchanged; `CommentRow` → `CommentEntry`;
  a store error propagates.
- `test_closed_comment_outbox.py`: every method raises `NoRunOpenError` with the existing message.
- `tests/modules/runstore/application/helpers.py`: `controller(outbox=...)`, default `FakeCommentOutbox()`.

##### 6.7 Composition root

The acceptance test of 6.5 reaches `app.runs_board`. Integration tests cannot reach the root, so the closed outbox is
proved there too: `test_the_wired_store_refuses_the_outbox_with_no_run_open` in `tests/acceptance/test_runs_board.py`
asserts `build_app(...).runstore.pending_comments(ListPendingComments(None, None))` is
`RecordRefused("NoRunOpenError", <the existing message>)`.

#### 7. Docs

- `docs/project/engine-test-map/test_comments.md`: replace the 16 `left | — | card 03.5.2.2` rows with their verdicts
  and tests (6.1); add the abbreviations of 6.1-6.6 used; the header line names this card; "Where each name went"
  gains `enqueue`, `flush` → `CommentOutboxService`, `_post_one` → its flush, `_warning` → `outbox_warning`, the
  in-file `FakeBoard` → `FakeRunsBoard`, `_Crash`/`CrashOnFirstMark` → `FakeRunRecords`' scripted mark error; Finding
  2 ends `Closed by card bf93cdf1`; a new finding for the lock deviation (`None, by design`, pointing at
  `engine-deviations.md`); `## Added` lists each added test.
- `docs/project/engine-test-map/test_outbox.md`: Findings 1 and 6 as in 5.7; `README.md` entries 51 and 56 likewise.
- `docs/project/engine-test-map/test_fake_board.md` Finding 1: the runs fake is held to the real board the same way
  (`B` and `A`).
- `docs/project/engine-test-map/README.md`: the `test_comments.md` row of "Milestone 5: the files mapped" becomes
  card `96279f00`, `bf93cdf1`, 61 | 61 | 0 | its new added count; a section "Milestone 5: use cases added to runstore"
  lists the four use cases and the `am` call each carries (`comments.py` l. 381, 401, 446, 444).
- `docs/project/engine-deviations.md`: the section of 5.5.

#### 8. Out of scope

- Calling `enqueue` and `flush` from a run (the card run, story run, milestone run, the cancel; stories S6 and S8):
  which comments are queued when, and when a flush runs.
- A `runs` controller use case and any CLI command; S8's composition root (wiring `RunstoreRunRecords`, opening a real
  run store for a run). The root changes only as 3.4 says.
- The composers (card `96279f00`, done), the rest of `RunRecords` (events, runs, stories, checkpoints, leases, control
  requests: the cards that first use each), and the rest of `RunsBoard`'s users (the rollup, preflight, the board run).
- Changing `FakeBoardPort`, `workflow`'s port or adapter, or the store's outbox rules.

#### 9. Review focus (inputs the tables above must not miss)

1. A comment already on the board from a dead flush, with trailing whitespace or a legacy header: reused, never posted
   twice (6.1 rows).
2. Two flushes on one project at once: the cross-process lock and the list-before-add make the second reuse the first's
   comment (proved by the lock being the one project lock, 6.5, and the match rule, 6.1).
3. A board that refuses the lock (not a timeout): counted, not fatal (the deviation, 6.1).
4. A store that refuses or a lease lost mid-flush: propagates, counts nothing, leaves the lock (6.1).
5. A card deleted from the board after its comment was queued: counted three times, then abandoned with one warning
   per flush (6.1).

#### 10. For the planner

Write the plan in the `writing-plans` format. Suggested tasks, each with its own test cycle and its own commit, in this
order because each consumes the previous one's interfaces:

1. `runstore`'s outbox use cases (3.2, 5.1, 6.6), the helper, the root's `outbox=` line.
2. `runs`' domain types and errors (4.1, 6.2).
3. `RunsBoard`, `BoardModuleRunsBoard`, `FakeRunsBoard`, the root's `runs_board` line, and their tests (5.3, 5.4, 6.3
   `B`, 6.4 `U`, 6.5).
4. `RunRecords`, `RunstoreRunRecords`, `FakeRunRecords` and their tests (5.2, 6.3 `K`, 6.4 `T`).
5. `outbox_warning` and `CommentOutboxService` (5.5, 5.6, 6.1, 6.2 `W`). The ports of tasks 3 and 4 have no
   application user before this task: if the dead-code guard refuses them at the end of tasks 3 or 4, fold those tasks
   into this one rather than working around the guard.
6. The docs of section 7.

Run the three gates at the end of every task.
<!-- task-pipeline: validated -->
