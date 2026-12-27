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
