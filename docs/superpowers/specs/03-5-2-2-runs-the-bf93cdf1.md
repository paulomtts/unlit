# 03.5.2.2 runs: the outbox and the flush

Card `bf93cdf1`, story S2 ("Comments") of milestone 5, after card `96279f00` (the composers). Parent design:
`docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited as **M5**), and the phase design
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited as **P3**), sections 5 (l. 95-120), 6 (l. 121-162)
and 7 (l. 164-204). Board contract: `docs/project/board-contract.md` (cited as **BC**). Source: `am` at `74cc2a0`,
`/home/mtts/Code/agent-manager-pin` (read only): `src/agent_manager/comments.py` l. 369-449 (`enqueue`, `_post_one`,
`_warning`, `flush`) and `tests/test_comments.py` l. 771-1215 (the 16 outbox tests and their in-file `FakeBoard`).

## 1. Goal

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

## 2. Inherited constraints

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

## 3. Placement (each path checked with `uv run xarch where`)

### 3.1 `runs`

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

### 3.2 `runstore` (the use cases `runs` needs, added)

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

### 3.3 Fakes

| File | Stands in for |
|---|---|
| `tests/fakes/fake_runs_board.py`: `FakeRunsBoard` | `RunsBoard`, over a `FakeBoardPort` (Call 3: one fake board serves both ports) |
| `tests/fakes/fake_run_records.py`: `FakeRunRecords` | `RunRecords` |
| `tests/fakes/fake_comment_outbox.py`: `FakeCommentOutbox` | `runstore`'s `CommentOutbox` |

`FakeBoardPort` is not changed: its tests (`tests/modules/workflow/application/ports/test_board.py`) are not touched.

### 3.4 The composition root, two lines

`unlit/bootstrap/app.py`:

1. `RunstoreController` gains a required keyword `outbox`; the root passes `OutboxService(ClosedCommentOutbox())`, as it
   passes `JournalService(ClosedRunJournal())` today (the controller cannot be built without it).
2. `App` gains `runs_board: BoardModuleRunsBoard`, built as `BoardModuleRunsBoard(board, harness, files)`, beside
   `workflow_board`. This is the only way an acceptance test reaches the real adapter over the real board (the
   conformance of Call 3); it is what `workflow_board` is there for. Nothing else of S8's root is built here.

Run `uv run xarch where` on each new path before creating it; if its answer differs from these tables, follow `xarch`
and say so in the commit.

## 4. Types

### 4.1 `runs` domain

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

### 4.2 `runstore` published value and contract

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

## 5. Observable behavior

### 5.1 `runstore`: the four outbox use cases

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

### 5.2 `RunRecords` (port of `runs`, a read port) and `RunstoreRunRecords`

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

### 5.3 `RunsBoard` (port of `runs`, a read port) and `BoardModuleRunsBoard`

The port is `workflow`'s `BoardPort` (`unlit/modules/workflow/application/ports/board.py`) in `runs`' types: the same
seven members, signatures and docstrings, returning `runs`' `Card`, `CardNode`, `BoardComment`, raising `runs`'
`BoardError` and `BoardLockError`. `comment_add`'s `author` defaults to `"unlit"` (BC §3).

`BoardModuleRunsBoard(board, harness, paths, lock_timeout=None)` behaves exactly as `workflow`'s `BoardModuleBoard`
(the same commands to the `board` controller and `HoldProjectLock(<real path>, "board", lock_timeout)` to `harness`,
the same result-to-record and result-to-error translation, the same messages and `error_type`s, `repo_dir` made real at
each call, `None` the working directory), in `runs`' types. Its lock is the project's one `board` lock: the same lock
`workflow`'s adapter and the rollup take, across threads and processes.

### 5.4 `FakeRunsBoard`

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

### 5.5 `CommentOutboxService`: `enqueue` and `flush`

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

### 5.6 `outbox_warning(key, card_id, count: FailureCount, error: BaseException) -> str`

`am` l. 404-416, the words unchanged:

- `count.abandoned`: `f"board comment {key} on card {card_id} abandoned after {count.attempts} failed attempts: {error}"`;
- else: `f"board comment {key} on card {card_id} not posted (attempt {count.attempts} of {count.limit}), will retry: {error}"`.

A pure rule of what the warning says, so it lives in `application/logic/` and the service calls it.

### 5.7 What this card answers for the store's findings

- `test_outbox.md` Finding 1 (`DbOutbox` has no port): `CommentOutbox`, over `DbRunStore`, is that port. Closed by
  this card.
- `test_outbox.md` Finding 6 (a late post of an `abandoned` row): the flush reads only `pending` rows, so it never
  posts an abandoned comment; a row abandoned by one flush while another, which read it while it was still pending,
  posts it, ends `posted`, which is right: the comment is on the board. `am`'s behaviour is kept. None, by design.

## 6. Tests

Shapes: integration tests are given/when/then tables (`pytest.param` with an outcome `id`, no branch in the body);
unit tests touch nothing outside; the acceptance test builds the app through `build_app`. No test reads a private
name, no test reads the wall clock (the `FakeClock` gives `now`). Abbreviations used in the map are given in brackets.

### 6.1 `runs` services, integration: `test_comment_outbox_service.py` [`F`]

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

### 6.2 `runs` logic and domain, unit

- `test_outbox_warning.py` [`W`]: the two wordings, the boundary (`attempts == limit - 1` retries, `== limit` abandons,
  `> limit` abandons), the error's text as given.
- `test_outbox.py`: `FailureCount.abandoned` at the boundary; both values frozen.
- `test_board.py`: `BoardComment` ignores an unknown key.
- `test_errors.py` (add): `BoardError` text and `error_type`; `BoardLockError` text and `kind`, not a `BoardError`;
  `RecordsRefusedError` text and fields.

### 6.3 `runs` ports, integration (the fakes against the contract)

- `test_runs_board.py` [`B`]: the tables of `tests/modules/workflow/application/ports/test_board.py` (`test_the_fake`,
  `test_the_fake_refuses`, `test_the_fake_records_writes` and the stand-alone tests of comments and the write lock),
  copied with the same `id`s, over `FakeRunsBoard`, asserting `runs`' types; plus the scripted failures of 5.4 (`down`,
  `failing`, `lock_error`: raised, nothing recorded, nothing held). Test files may not import one another, so the rows
  are copied, as `workflow`'s acceptance test copies them.
- `test_run_records.py` [`K`]: `FakeRunRecords` against 5.2's contract: once per key in any state; oldest first then
  insertion order; the filters and an empty `card_ids`; mark in any state; the count to the limit and abandon; an
  unknown key; scripted errors raised before anything changes.

### 6.4 `runs` adapters, unit

- `test_board_module_runs_board.py` [`U`]: the tables of `tests/modules/workflow/adapters/test_board_module_board.py`,
  copied with the same `id`s, over stub `board`, `harness`, `paths`, asserting `runs`' types and errors.
- `test_runstore_run_records.py` [`T`]: each method builds its command from its arguments (a `card_ids` list becomes a
  tuple), and each result variant becomes its answer or `RecordsRefusedError`; a `BaseException` from the controller
  propagates.

### 6.5 Acceptance: `tests/acceptance/test_runs_board.py` [`A`]

Over `build_app(settings).runs_board`, seeded through the `unlit` command line as `tests/acceptance/test_workflow_board.py`
does: the same `id`s as `B`'s tables for every case the real board can be seeded for (the conformance of Call 3),
the comment tests (byte-for-byte body, default author `unlit`, the same comment twice is two comments, oldest first),
and `test_runs_and_workflow_take_one_board_lock`: while `app.workflow_board.write_lock(home)` is held, a probe child
gets `LockTimedOut` on the project's `board` lock through `runs_board`, and `LockHeld` after (the `_PROBE` pattern of
the workflow test).

### 6.6 `runstore`, integration and unit

- `tests/modules/runstore/application/test_comment_outbox.py`: one table per use case, rows `ok`, `refused busy`,
  `refused no run`, over `FakeCommentOutbox` with a scripted error; `FailureCounted(…, 3)`; `CommentsPending` in the
  outbox's order; `LeaseLostError` propagates out of each use case.
- `test_store_comment_outbox.py`: each call reaches `Mock(spec=DbRunStore)` unchanged; `CommentRow` → `CommentEntry`;
  a store error propagates.
- `test_closed_comment_outbox.py`: every method raises `NoRunOpenError` with the existing message.
- `tests/modules/runstore/application/helpers.py`: `controller(outbox=...)`, default `FakeCommentOutbox()`.

### 6.7 Composition root

The acceptance test of 6.5 reaches `app.runs_board`. Integration tests cannot reach the root, so the closed outbox is
proved there too: `test_the_wired_store_refuses_the_outbox_with_no_run_open` in `tests/acceptance/test_runs_board.py`
asserts `build_app(...).runstore.pending_comments(ListPendingComments(None, None))` is
`RecordRefused("NoRunOpenError", <the existing message>)`.

## 7. Docs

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

## 8. Out of scope

- Calling `enqueue` and `flush` from a run (the card run, story run, milestone run, the cancel; stories S6 and S8):
  which comments are queued when, and when a flush runs.
- A `runs` controller use case and any CLI command; S8's composition root (wiring `RunstoreRunRecords`, opening a real
  run store for a run). The root changes only as 3.4 says.
- The composers (card `96279f00`, done), the rest of `RunRecords` (events, runs, stories, checkpoints, leases, control
  requests: the cards that first use each), and the rest of `RunsBoard`'s users (the rollup, preflight, the board run).
- Changing `FakeBoardPort`, `workflow`'s port or adapter, or the store's outbox rules.

## 9. Review focus (inputs the tables above must not miss)

1. A comment already on the board from a dead flush, with trailing whitespace or a legacy header: reused, never posted
   twice (6.1 rows).
2. Two flushes on one project at once: the cross-process lock and the list-before-add make the second reuse the first's
   comment (proved by the lock being the one project lock, 6.5, and the match rule, 6.1).
3. A board that refuses the lock (not a timeout): counted, not fatal (the deviation, 6.1).
4. A store that refuses or a lease lost mid-flush: propagates, counts nothing, leaves the lock (6.1).
5. A card deleted from the board after its comment was queued: counted three times, then abandoned with one warning
   per flush (6.1).

## 10. For the planner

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
