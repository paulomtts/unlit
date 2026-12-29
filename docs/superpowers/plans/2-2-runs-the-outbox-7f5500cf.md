# 2.2 runs: the outbox adapter — design spec

Card: `7f5500cf` "2.2 runs: the outbox adapter" (Plan-Key `bootstrap-untangle/outbox`), kind refactor.

Parent spec: `docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md` on the local branch
`docs/bootstrap-untangle-spec` (commit `c9aa55b4`). Read it with
`git show docs/bootstrap-untangle-spec:docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md`. It is not in
this worktree. Line numbers below refer to that file.

Parent plan: `docs/superpowers/plans/2026-12-27-bootstrap-untangle.md` on the same branch, task `outbox` (lines
159-166), and "Rules that bind every task" (lines 66-79).

Where the card and the parent plan differ, the card is right.

## 1. What it delivers

`RunstoreOutboxRecords`, the adapter that implements `runs`' port `OutboxRecords`
(`unlit/modules/runs/application/ports/outbox_records.py:8`) over `runstore`'s controller, moves from
`unlit/bootstrap/` to `unlit/modules/runs/adapters/`. Its body stays exactly the same. It also gets a unit test in
`tests/modules/runs/adapters/`.

Inherited requirements:

- `R-MOVED` (parent spec line 46): the class lives in `unlit/modules/runs/adapters/`, with no change other than its
  imports. This file's imports are already absolute and name no `bootstrap` module, so the file does not change at all.
- `R-TESTS` (parent spec line 49): the adapter has a unit test in `tests/modules/runs/adapters/` with a row for every
  variant of every `Result` it matches.
- Parent spec §5.3 (lines 316-335): the file moves with `git mv` and keeps its name. The class name stays the same.
  The only other change is the import in `bootstrap/app.py`. The test is `tests/modules/runs/adapters/test_<file>.py`
  in the shape of D5.
- Parent spec D5 (lines 241-253): the unit test hands the adapter a small private class, written in the test file. The
  class answers a `Result` from `runstore`'s contract and keeps the commands it was sent. The test imports neither
  `bootstrap/` nor another module's controller. Nothing is added to `tests/fakes/`.

## 2. Observable behavior that must not change

Every answer, error and command of the class stays the same (card, "Behaviour that must not change"). Today's code,
`unlit/bootstrap/runstore_outbox_records.py`, is the reference. The table below pins its behavior:

| Port call | Command sent to the controller | Controller answers | Port answers |
|---|---|---|---|
| `enqueue_comment(run_id=, card_id=, key=, body=, now=)` | `EnqueueComment(run_id, key, card_id, now, body)`, with every field matched by name | `Recorded()` | `None` |
| same | same | `RecordRefused(kind, message)` | raises `RecordsRefusedError` with `.kind == kind` and `.message == message` |
| `mark_comment_posted(key, comment_id, now)` | `MarkCommentPosted(key, comment_id, now)` | `Recorded()` | `None` |
| same | same | `RecordRefused(kind, message)` | raises `RecordsRefusedError(kind, message)` |
| `pending_comments(run_id, card_ids)` with `card_ids` a list | `PendingComments(run_id, tuple(card_ids))`: the ids sent as a tuple, in their order | `CommentsPending((QueuedEntry, ...))` | `list[PendingComment]`, one per entry in the same order, each field copied (`run_id`, `card_id`, `key`, `body`, `failed_attempts`) |
| `pending_comments(run_id, None)` | `PendingComments(run_id, None)` | `CommentsPending(())` | `[]` |
| `pending_comments(...)` | as above | `ReadRefused(kind, message)` | raises `RecordsRefusedError(kind, message)` |
| `record_comment_failure(key)` | `RecordCommentFailure(key)` | `FailureCounted(attempts, limit)` | `FailureCount(attempts=attempts, limit=limit)` |
| same | same | `RecordRefused(kind, message)` | raises `RecordsRefusedError(kind, message)` |

Each call sends exactly one command. Anything the controller raises propagates unchanged; the adapter does not catch
it (port docstring, `outbox_records.py:11`).

The composition is the same afterwards: `unlit/bootstrap/app.py` still wires `outbox=RunstoreOutboxRecords(runstore)`
(today line 775). Only the module that the import line names changes.

## 3. Changes

1. `git mv unlit/bootstrap/runstore_outbox_records.py unlit/modules/runs/adapters/runstore_outbox_records.py`. The
   content stays byte for byte the same. `uv run xarch where` on the new path puts it in `adapters/` of module `runs`.
   That part may import its own `domain/` (`RecordsRefusedError`, `FailureCount`, `PendingComment`) and any module's
   `contract/` (`unlit.modules.runstore.contract`), which are exactly the file's imports.
2. `unlit/bootstrap/app.py`: delete line 27 `from unlit.bootstrap.runstore_outbox_records import RunstoreOutboxRecords`.
   Add `from unlit.modules.runs.adapters.runstore_outbox_records import RunstoreOutboxRecords` in its isort position,
   right after line 120 (`from unlit.modules.runs.adapters.profile_run_settings import ProfileRunSettings`).
   `uv run ruff check` must accept the order.
3. New `tests/modules/runs/adapters/test_runstore_outbox_records.py`, about 110 lines, written first (§4).

No other file in `unlit/`, `tests/` or `architecture/` names the module or the class (explore finding).

## 4. Tests

All new tests are in one file, `tests/modules/runs/adapters/test_runstore_outbox_records.py`, in the **unit tier**.
Why: they test one adapter's translation against a stub of the provider's controller, with no store, disk or process.
That is the unit tier's litmus for an adapter (parent spec D5, lines 248-250), and `xarch where` names this exact file
as the adapter's unit test ("tested by: unit tier"). The file starts with a module docstring that begins `Unit:`, like
`tests/modules/resources/adapters/test_runstore_step_costs.py:1`.

The stub: a private class `_Answering` in the test file. It is built with the `Result` to answer and keeps a list
`asked` of every command it receives. It has the four methods the adapter's `_Runstore` protocol calls:
`enqueue_comment`, `mark_comment_posted`, `record_comment_failure` and `pending_comments`. Each method appends its
command and returns the given result. `now` is a fixed timezone-aware `datetime` constant, not the clock. The tests
import `QueuedEntry` from `unlit.modules.runstore.contract`, which re-exports it (`contract/__init__.py:129`). They do
not import it from `runstore.domain`.

Each case asserts the port's answer together with the commands sent, `(answer, runstore.asked) == (...)`. For a
refusal it asserts the raised `RecordsRefusedError`'s `.kind` and `.message` together with `runstore.asked`.

| # | Test | Proves |
|---|---|---|
| 1 | `test_an_enqueued_comment_is_written` | `Recorded()` gives `None`; the one command sent is `EnqueueComment(run_id=..., key=..., card_id=..., now=NOW, body=...)` with every field in its named place. Use different values for `card_id` and `key` so that swapping them fails the test. |
| 2 | `test_a_refused_enqueue_raises_the_store_refusal` | `RecordRefused("StoreBusyError", "busy")` raises `RecordsRefusedError` with `kind == "StoreBusyError"` and `message == "busy"`; the command was still sent once. |
| 3 | `test_a_posted_comment_is_written` | `Recorded()` gives `None`; the command sent is `MarkCommentPosted(key, comment_id, NOW)`. |
| 4 | `test_a_refused_post_mark_raises_the_store_refusal` | `RecordRefused("NoRunOpenError", ...)` raises `RecordsRefusedError` with that kind and message. |
| 5 | `test_pending_comments_are_each_queued_entry_in_order` | `CommentsPending` holding two `QueuedEntry` values with different fields gives two `PendingComment` values with the same fields in the same order. The card ids given as a `list` are sent as the same ids in a `tuple`. |
| 6 | `test_no_card_ids_are_sent_as_none` | `pending_comments(None, None)` sends `PendingComments(None, None)`; `CommentsPending(())` gives `[]`. |
| 7 | `test_a_refused_pending_read_raises_the_store_refusal` | `ReadRefused("RepoDirError", ...)` raises `RecordsRefusedError` with that kind and message. |
| 8 | `test_a_counted_failure_is_the_attempts_and_the_limit` | `FailureCounted(2, 5)` gives `FailureCount(attempts=2, limit=5)`; the command sent is `RecordCommentFailure(key)`. |
| 9 | `test_a_refused_failure_count_raises_the_store_refusal` | `RecordRefused(...)` raises `RecordsRefusedError` with that kind and message. |

That gives one row for every variant of every `Result` the adapter matches (`RecordRowResult` ×2 calls,
`PendingCommentsResult`, `RecordCommentFailureResult`), plus the `None`/tuple card-id mapping, as `R-TESTS` requires.

Existing tests: the integration tests of `runs` run the adapter over the real store. They are not edited and must stay
green (card). No existing assertion is changed; if one turns red, that is a mistake to find.

## 5. Error paths

- A store refusal from any of the four calls surfaces as `RecordsRefusedError(kind, message)`, with
  `str(error) == f"{kind}: {message}"` (`runs/domain/errors.py:72`). Tests 2, 4, 7 and 9 pin the fields.
- Exceptions from the controller are not caught. This is unchanged and not tested here, because the adapter has no
  code for it.

## 6. Constraints (verbatim from the card and the parent plan's rules)

- Gates, all green with this card alone: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/`. Docstrings state the contract only.
- Tests run real code; only an edge is faked. Nothing is added to `tests/fakes/`.
- Do not touch `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml` or
  `tests/recordings/`.
- Run `uv run xarch where <path>` before creating or moving a file. Move with `git mv`.
- Temporary files only through `tempfile` or `tmp_path` (none are needed here).
- If a change would pass 300 changed lines (`git diff -M --numstat`), stop and say so. Estimate: about 115 counted
  lines, plus 66 moved lines that are not counted.

## 7. Out of scope

- `RunstoreRunRecords` and its test, including the two schema tests of §5.3: the next card, `records-move` (parent
  plan line 168).
- The other moved adapters (`HarnessIsolationProbe`, `HarnessRunDetacher`, `WorkflowControllerSteps`,
  `WorkflowSubtaskWalker`): stage S3.
- `bootstrap/`'s final shape (`R-WIRES`), the board adapter (`R-BOARD`), the statuses adapter (`R-STATUSES`), the
  ADR and docs (`R-DOCS`).
- Any change to the adapter's behavior, the port, `runstore`'s contract or the integration tests.

---

# 2.2 runs: the outbox adapter Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move `RunstoreOutboxRecords` from `unlit/bootstrap/` to `unlit/modules/runs/adapters/` unchanged, and give it a unit test.

**Architecture:** The adapter implements `runs`' port `OutboxRecords` over `runstore`'s controller. It moves with `git mv`, byte for byte; only the import in `unlit/bootstrap/app.py` changes. A new unit test hands it a private stub controller (`_Answering`) that answers a fixed `runstore` contract `Result` and records the commands sent.

**Tech Stack:** Python 3, pytest (`pytest-xdist`), ruff, xarch.

**Spec:** `docs/superpowers/specs/2-2-runs-the-outbox-7f5500cf.md` (prepended above).

## Global Constraints

- Gates, all green with this card alone: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/`. Docstrings state the contract only.
- Tests run real code; only an edge is faked. Nothing is added to `tests/fakes/`.
- Do not touch `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml` or `tests/recordings/`.
- Run `uv run xarch where <path>` before creating or moving a file. Move with `git mv`.
- Temporary files only through `tempfile` or `tmp_path` (none are needed here).
- If a change would pass 300 changed lines (`git diff -M --numstat`), stop and say so. Estimate: about 115 counted lines, plus 66 moved lines that are not counted.
- The test imports neither `unlit.bootstrap` nor another module's controller; `QueuedEntry` comes from `unlit.modules.runstore.contract`, never from `runstore.domain`.
- `now` in tests is a fixed timezone-aware `datetime` constant, never the clock.

## Review Focus

1. An empty `card_ids` list (`[]`) must be sent as an empty tuple `()`, not as `None`: the port says an empty `card_ids` matches nothing, while `None` means "no filter". Pinned by test `test_an_empty_card_id_list_is_sent_as_an_empty_tuple` in Task 1.
2. `card_id` and `key` are both `str` and sit next to each other in `EnqueueComment`; a positional swap would go unnoticed by types. Pinned by test 1 with distinct values for each field.
3. A refusal must still have sent its one command (no retry, no skip). Every refusal test asserts `runstore.asked` too.
4. The wiring in `bootstrap/app.py` must keep building `RunstoreOutboxRecords(runstore)` from the new path; the existing integration/acceptance tests cover it, run by the gate in Task 1 Step 7.
5. A stale `unlit/bootstrap/runstore_outbox_records.py` left behind (a copy, not a move) would let both paths import. Task 1 Step 6 checks the old path is gone and nothing names it.

---

## File Structure

- Move: `unlit/bootstrap/runstore_outbox_records.py` → `unlit/modules/runs/adapters/runstore_outbox_records.py` (content unchanged).
- Modify: `unlit/bootstrap/app.py:27` (delete the old import) and after `unlit/bootstrap/app.py:120` (add the new import).
- Create: `tests/modules/runs/adapters/test_runstore_outbox_records.py` (unit tier).

One task: the test cannot pass until the file moves, and the move is meaningless without the import change, so a reviewer could not approve one part while rejecting another.

### Task 1: Move the outbox adapter into `runs/adapters/` with its unit test

**Files:**
- Move: `unlit/bootstrap/runstore_outbox_records.py` → `unlit/modules/runs/adapters/runstore_outbox_records.py`
- Modify: `unlit/bootstrap/app.py:27`, `unlit/bootstrap/app.py:120-121`
- Test: `tests/modules/runs/adapters/test_runstore_outbox_records.py`

**Interfaces:**
- Consumes (unchanged, existing): `RunstoreOutboxRecords(runstore)` with methods
  `enqueue_comment(*, run_id: str, card_id: str, key: str, body: str, now: datetime) -> None`,
  `pending_comments(run_id: str | None, card_ids: Sequence[str] | None) -> list[PendingComment]`,
  `mark_comment_posted(key: str, comment_id: str, now: datetime) -> None`,
  `record_comment_failure(key: str) -> FailureCount`.
  Contract types from `unlit.modules.runstore.contract`: commands `EnqueueComment(run_id, key, card_id, now, body)`, `MarkCommentPosted(key, comment_id, now)`, `RecordCommentFailure(key)`, `PendingComments(run_id, card_ids)`; results `Recorded()`, `RecordRefused(kind, message)`, `ReadRefused(kind, message)`, `FailureCounted(attempts, limit)`, `CommentsPending(comments)`, `QueuedEntry(run_id, card_id, key, body, failed_attempts)`.
  Domain: `RecordsRefusedError(kind, message)` from `unlit.modules.runs.domain.errors`; `PendingComment(run_id, card_id, key, body, failed_attempts)` and `FailureCount(attempts, limit)` from `unlit.modules.runs.domain.outbox`.
- Produces: the import path `unlit.modules.runs.adapters.runstore_outbox_records.RunstoreOutboxRecords`. The path `unlit.bootstrap.runstore_outbox_records` no longer exists.

- [ ] **Step 1: Check where the files belong**

Run:
```bash
uv run xarch where unlit/modules/runs/adapters/runstore_outbox_records.py
uv run xarch where tests/modules/runs/adapters/test_runstore_outbox_records.py
```
Expected: the first prints `part: adapters/ in module 'runs'` and `tested by: unit tier: tests/modules/runs/adapters/test_runstore_outbox_records.py`. The second places the test in the unit tier. (`xarch where` takes one path per call.)

- [ ] **Step 2: Write the failing test**

Create `tests/modules/runs/adapters/test_runstore_outbox_records.py` with exactly this content:

```python
"""Unit: `RunstoreOutboxRecords` sends one `runstore` command per call, turns each answer into the port's own, and
raises a store refusal as `RecordsRefusedError` with the store's kind and message."""
from datetime import UTC, datetime
from typing import Any

import pytest

from unlit.modules.runs.adapters.runstore_outbox_records import RunstoreOutboxRecords
from unlit.modules.runs.domain.errors import RecordsRefusedError
from unlit.modules.runs.domain.outbox import FailureCount, PendingComment
from unlit.modules.runstore.contract import (
    CommentsPending,
    EnqueueComment,
    FailureCounted,
    MarkCommentPosted,
    PendingComments,
    QueuedEntry,
    ReadRefused,
    RecordCommentFailure,
    Recorded,
    RecordRefused,
)

NOW = datetime(2026, 12, 27, 14, 0, tzinfo=UTC)


class _Answering:
    def __init__(self, result: Any) -> None:
        self.result = result
        self.asked: list[object] = []

    def enqueue_comment(self, cmd: EnqueueComment) -> Any:
        self.asked.append(cmd)
        return self.result

    def mark_comment_posted(self, cmd: MarkCommentPosted) -> Any:
        self.asked.append(cmd)
        return self.result

    def record_comment_failure(self, cmd: RecordCommentFailure) -> Any:
        self.asked.append(cmd)
        return self.result

    def pending_comments(self, cmd: PendingComments) -> Any:
        self.asked.append(cmd)
        return self.result


def test_an_enqueued_comment_is_written():
    runstore = _Answering(Recorded())

    answer = RunstoreOutboxRecords(runstore).enqueue_comment(
        run_id="run-1", card_id="card-7", key="key-3", body="hello", now=NOW)

    assert (answer, runstore.asked) == (
        None, [EnqueueComment(run_id="run-1", key="key-3", card_id="card-7", now=NOW, body="hello")])


def test_a_refused_enqueue_raises_the_store_refusal():
    runstore = _Answering(RecordRefused("StoreBusyError", "busy"))

    with pytest.raises(RecordsRefusedError) as raised:
        RunstoreOutboxRecords(runstore).enqueue_comment(
            run_id="run-1", card_id="card-7", key="key-3", body="hello", now=NOW)

    assert (raised.value.kind, raised.value.message, runstore.asked) == (
        "StoreBusyError", "busy",
        [EnqueueComment(run_id="run-1", key="key-3", card_id="card-7", now=NOW, body="hello")])


def test_a_posted_comment_is_written():
    runstore = _Answering(Recorded())

    answer = RunstoreOutboxRecords(runstore).mark_comment_posted("key-3", "comment-9", NOW)

    assert (answer, runstore.asked) == (None, [MarkCommentPosted("key-3", "comment-9", NOW)])


def test_a_refused_post_mark_raises_the_store_refusal():
    runstore = _Answering(RecordRefused("NoRunOpenError", "no run is open"))

    with pytest.raises(RecordsRefusedError) as raised:
        RunstoreOutboxRecords(runstore).mark_comment_posted("key-3", "comment-9", NOW)

    assert (raised.value.kind, raised.value.message, runstore.asked) == (
        "NoRunOpenError", "no run is open", [MarkCommentPosted("key-3", "comment-9", NOW)])


def test_pending_comments_are_each_queued_entry_in_order():
    runstore = _Answering(CommentsPending((
        QueuedEntry(run_id="run-1", card_id="card-7", key="key-3", body="first", failed_attempts=0),
        QueuedEntry(run_id="run-2", card_id="card-8", key="key-4", body="second", failed_attempts=2),
    )))

    answer = RunstoreOutboxRecords(runstore).pending_comments("run-1", ["card-7", "card-8"])

    assert (answer, runstore.asked) == (
        [
            PendingComment(run_id="run-1", card_id="card-7", key="key-3", body="first", failed_attempts=0),
            PendingComment(run_id="run-2", card_id="card-8", key="key-4", body="second", failed_attempts=2),
        ],
        [PendingComments("run-1", ("card-7", "card-8"))],
    )


def test_no_card_ids_are_sent_as_none():
    runstore = _Answering(CommentsPending(()))

    answer = RunstoreOutboxRecords(runstore).pending_comments(None, None)

    assert (answer, runstore.asked) == ([], [PendingComments(None, None)])


def test_an_empty_card_id_list_is_sent_as_an_empty_tuple():
    runstore = _Answering(CommentsPending(()))

    answer = RunstoreOutboxRecords(runstore).pending_comments("run-1", [])

    assert (answer, runstore.asked) == ([], [PendingComments("run-1", ())])


def test_a_refused_pending_read_raises_the_store_refusal():
    runstore = _Answering(ReadRefused("RepoDirError", "no repository"))

    with pytest.raises(RecordsRefusedError) as raised:
        RunstoreOutboxRecords(runstore).pending_comments("run-1", None)

    assert (raised.value.kind, raised.value.message, runstore.asked) == (
        "RepoDirError", "no repository", [PendingComments("run-1", None)])


def test_a_counted_failure_is_the_attempts_and_the_limit():
    runstore = _Answering(FailureCounted(2, 5))

    answer = RunstoreOutboxRecords(runstore).record_comment_failure("key-3")

    assert (answer, runstore.asked) == (FailureCount(attempts=2, limit=5), [RecordCommentFailure("key-3")])


def test_a_refused_failure_count_raises_the_store_refusal():
    runstore = _Answering(RecordRefused("StoreBusyError", "locked"))

    with pytest.raises(RecordsRefusedError) as raised:
        RunstoreOutboxRecords(runstore).record_comment_failure("key-3")

    assert (raised.value.kind, raised.value.message, runstore.asked) == (
        "StoreBusyError", "locked", [RecordCommentFailure("key-3")])
```

Notes for the engineer:
- Before the move, `ruff check` on this file reports `I001` only because the module `unlit.modules.runs.adapters.runstore_outbox_records` does not exist yet and is read as third-party. After Step 4 the order above is accepted as written; do not reorder it before then.
- `from datetime import UTC` is how the suite already writes it (`tests/modules/board/builders.py:3`).

- [ ] **Step 3: Run the test to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/runs/adapters/test_runstore_outbox_records.py`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.runs.adapters.runstore_outbox_records'`.

- [ ] **Step 4: Move the adapter and fix the import**

Run:
```bash
git mv unlit/bootstrap/runstore_outbox_records.py unlit/modules/runs/adapters/runstore_outbox_records.py
```
Do not edit the moved file; its imports are already absolute and name no `bootstrap` module.

In `unlit/bootstrap/app.py`, delete this line (today line 27):
```python
from unlit.bootstrap.runstore_outbox_records import RunstoreOutboxRecords
```
and insert this line directly after `from unlit.modules.runs.adapters.profile_run_settings import ProfileRunSettings` (today line 120), so the block reads:
```python
from unlit.modules.runs.adapters.grafo_graph_runner import GrafoGraphRunner
from unlit.modules.runs.adapters.profile_run_settings import ProfileRunSettings
from unlit.modules.runs.adapters.runstore_outbox_records import RunstoreOutboxRecords
from unlit.modules.runs.application.controller import RunsController
```
Leave `outbox=RunstoreOutboxRecords(runstore),` (today line 775) unchanged.

- [ ] **Step 5: Run the test to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/runs/adapters/test_runstore_outbox_records.py`
Expected: `10 passed`.

- [ ] **Step 6: Check the move is clean**

Run:
```bash
git diff -M --cached --stat; git status --short
grep -rn "bootstrap.runstore_outbox_records\|bootstrap/runstore_outbox_records" unlit tests architecture || echo "no stale references"
git diff -M --numstat HEAD
uv run ruff check unlit/bootstrap/app.py unlit/modules/runs/adapters/runstore_outbox_records.py tests/modules/runs/adapters/test_runstore_outbox_records.py
uv run xarch check --strict
```
Expected: the move shows as a rename (`R100` or `0 0` in `--numstat` for the moved file); `no stale references`; counted lines about 115 (well under 300); ruff and xarch report no errors. `git diff -M HEAD -- unlit/modules/runs/adapters/runstore_outbox_records.py` shows no content change.

- [ ] **Step 7: Run the gates**

The verify step of the run executes the gates (`uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`). The integration tests of `runs` that run the adapter over the real store must stay green unchanged; if any turns red, find the mistake rather than edit the test.

- [ ] **Step 8: Commit**

```bash
git add tests/modules/runs/adapters/test_runstore_outbox_records.py unlit/bootstrap/app.py unlit/modules/runs/adapters/runstore_outbox_records.py
git commit -m "refactor(runs): the outbox adapter moves into runs/adapters with a unit test"
```
Add the `Plan-Hash` trailer the run requires on card-branch commits if the workflow did not add it.

---

## Self-review against the spec

- §3.1 move with `git mv`, content unchanged → Task 1 Step 4, verified Step 6.
- §3.2 import in `app.py` deleted at line 27, added after line 120 → Step 4.
- §3.3 / §4 tests 1-9 → Step 2 (all nine, same names), plus Review Focus test for `[]` → `()`.
- §4 unit-tier docstring starting `Unit:`, private `_Answering` with `asked`, fixed `NOW`, `QueuedEntry` from contract → Step 2.
- §5 refusals pin `.kind` and `.message` → tests 2, 4, 7(read), 9.
- §6 constraints → Global Constraints; size check in Step 6.
- §7 out of scope: `RunstoreRunRecords` and other adapters untouched.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 0a8c2a7a -->
