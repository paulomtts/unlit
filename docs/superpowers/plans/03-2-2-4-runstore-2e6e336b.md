# 03.2.2.4 runstore: checkpoints and the comment outbox — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am`'s `store/checkpoints.py:1-228` and `store/outbox.py:1-139` into `unlit`: the frozen values
`TurnFloor`, `Checkpoint`, `CommentRow` and the constant `COMMENT_ATTEMPTS` into the runstore domain, and the nine
functions over `checkpoints`, `checkpoint_floors` and `board_comments` as the adapters `DbCheckpoints` and `DbOutbox`
over `SqliteClient`, with `am`'s behaviour unchanged; map `am`'s 9 checkpoint and 14 outbox tests.

**Architecture:** `unlit/modules/runstore/domain/checkpoint_row.py` holds `TurnFloor` and `Checkpoint`, and
`unlit/modules/runstore/domain/comment_row.py` holds `COMMENT_ATTEMPTS` and `CommentRow`: frozen dataclasses, no I/O.
`unlit/modules/runstore/adapters/db_checkpoints.py` holds `DbCheckpoints(store: SqliteClient)` and
`unlit/modules/runstore/adapters/db_outbox.py` holds `DbOutbox(store: SqliteClient)`: every method runs its SQL inside
`with self._store.connect() as connection:`, so inside a caller's `connect()` block it joins the caller's transaction
and never commits (as `DbLeases` does). The row readers (`_checkpoint_from_row`, `_comment_from_row`) and
`_CHECKPOINT_SELECT` are private to their adapter files. Timestamps are written with the kernel's `iso`; the cancel
statuses come from the kernel's `canceled.py`.

**Tech Stack:** Python 3.13, `sqlite3`, `json`, `pytest`, `ruff`, `xarch` (profile `architecture/unlit/unlit.yaml`),
`uv`.

**Spec:** `docs/superpowers/specs/03-2-2-4-runstore-2e6e336b.md`, reproduced in full (headings demoted one level) in
*The spec* right below *File structure*. Read it before starting; the plan argues from it. `am` is the read-only
checkout `/home/mtts/Code/agent-manager-pin` at `74cc2a0`: read it, never edit, import or install it.

## Global Constraints

- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Run `uv run xarch where <path>` before creating any file. Checked while planning: `domain/checkpoint_row.py` and
  `domain/comment_row.py` are `domain/` of module `runstore` (never `sqlite3`, no clock, may import only the module's
  `domain/`, `kernel/`, `kernel/logic/`); `adapters/db_checkpoints.py` and `adapters/db_outbox.py` are `adapters/` of
  `runstore` (must import an `infra/` client; may import `kernel/logic/` and the module's `domain/`); the four new test
  files are unit tier.
- No `#` comments in code or tests; docstrings state contracts only; lines at most 140 characters (`ruff.toml`).
- A move may change layout, never behaviour: each method does what `am:src/agent_manager/store/checkpoints.py` /
  `store/outbox.py` does. `agent` is written as `json.dumps(agent, sort_keys=True)` and read with `json.loads`;
  timestamps are written with `iso` (`unlit/kernel/logic/iso.py`) and read with `datetime.fromisoformat`.
- `COMMENT_ATTEMPTS = 3`, in `domain/comment_row.py`, imported from there by `db_outbox.py`.
- No method of `DbCheckpoints` or `DbOutbox` commits, rolls back or runs `BEGIN`. Readers write nothing and leave
  `connection.in_transaction` as they found it. `DbOutbox.pending_comments` with an empty `card_ids` returns `[]`
  before opening any connection.
- `am`'s design tags ("exactly-once 1.1", "pygents spec §6", "the §9 tree", "board-comments B6/B7/B9") and its notes on
  `rebuild_from_events` and `comments.py` are dropped from docstrings; "row-only, outside the journal" stays. No text
  the code writes names `am`, `brd`, `AM_` or `am-key:`.
- No port, nothing in `application/`, `contract/`, `domain/published.py`, `kernel/`, `bootstrap/`. `RunsDatabase`,
  `DbEvents`, `DbLeases`, `DbProjects`, `SqliteClient`, `unlit/infra/` (the three table DDLs included), the profile,
  `pyproject.toml`, `tests/scenario/`, `tests/architecture/test_rules.py` and the `am` checkout are not changed.
  `unlit/modules/runs/domain/models.py` is not imported.
- Tests: real SQLite files under `tmp_path`; no `.resolve()`, no environment reads, no private names imported
  (`_checkpoint_from_row`, `_CHECKPOINT_SELECT`, `_comment_from_row` are never imported), nothing skipped or xfailed,
  no wall-clock assertion; a table row is `pytest.param(..., id="<what it shows>")`; `for` loops live in module-level
  helpers, not test bodies (comprehensions are fine); a test handing `body=None` writes `body=cast(str, None)`.
- `ruff`'s `PT` rules apply: `parametrize` names are one comma-separated string, values a list; a `pytest.raises`
  block holds one simple statement.
- Never `pkill`/`killall`/`kill` by pattern; stop a stuck test with `timeout 300 uv run pytest ...`.

## Review Focus

The spec's five candidates are each pinned by a spec test (`T3` 16-18, `T3` 8 `negative-floor`, `T4` 27-28,
`T4` 24-25). These five are what the spec implies but its tests do not reach; each has its test in the task that owns
the code:

1. **An `agent` dict `json` cannot encode** (a `datetime` value, the likeliest slip of a runtime caller): `TypeError`
   from `json.dumps` before any SQL, so no transaction is opened and the card's next checkpoint is still `seq` 0 —
   Task 2, `test_insert_checkpoint_refuses_an_agent_json_cannot_encode_and_writes_nothing`.
2. **A `saved_at` with a non-UTC offset**: read back equal to what was saved, offset kept (`+02:00`), because `iso`
   writes `isoformat()` and the reader uses `fromisoformat` — Task 2,
   `test_a_saved_at_with_an_offset_and_a_nested_agent_read_back_as_saved`.
3. **A nested, non-ASCII `agent`** (`"café ✓"`, lists of dicts, `None`, `bool`, `float`): read back equal — the same
   test as 2.
4. **A replay that enqueues an already-posted key again** (`am`'s idempotency key exists for exactly this): returns
   `False`, the row stays `posted` with its first body and board id, and `pending_comments()` does not list it —
   Task 3, `test_enqueuing_a_posted_key_again_leaves_it_posted`.
5. **The same card named twice in `card_ids`**: each pending row of the card listed once —
   Task 3, `test_pending_comments_lists_a_row_once_when_its_card_is_named_twice`.

## Calls flagged by the plan (beyond the spec's own)

1. **Four tests are added beyond the spec's T3 and T4** (Review Focus 1-5), so `test_checkpoints.md`'s `Added` is 15,
   not the spec's 13, and `test_outbox.md`'s is 9, not 7; `Tests`, `Mapped`, `Left` are the spec's. The `README.md`
   rows carry 15 and 9.
2. **`latest_checkpoint` and `latest_turn_checkpoint` share a private `_latest(run_id, card_id, narrowing)`** of
   `DbCheckpoints`, taking the extra `WHERE` text (`""` or `" AND c.reason = 'turn'"`), as the spec's hand-off
   suggests; `xarch check --strict` does not flag the two one-line public methods (checked while planning).
3. **`_checkpoint_from_row` drops `am`'s `"floor_phase" in row.keys()` guard**: every select here carries the
   `floor_*` columns (spec B3 allows either).
4. **`latest_open_checkpoint` orders by the `saved_at` text, as `am` does.** Two checkpoints of one card saved with
   different UTC offsets order by their text, not their instant. Kept (a move never changes behaviour); every
   `unlit` timestamp today is UTC from the `Clock` port. Not a map finding; flagged here for the maintainer.

All code and tests in this plan were run once against `c8e5a2a` while planning: `uv run pytest -q` 5064 passed,
`uv run ruff check` clean, `uv run xarch check --strict` "OK: no violations"; the files were then removed.

## File structure

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/runstore/domain/checkpoint_row.py` (create) | 1 | `TurnFloor`, `Checkpoint` |
| `unlit/modules/runstore/domain/comment_row.py` (create) | 1 | `COMMENT_ATTEMPTS`, `CommentRow` |
| `tests/modules/runstore/domain/test_checkpoint_row.py` (create) | 1 | values frozen, equal by fields, `floor` default |
| `tests/modules/runstore/domain/test_comment_row.py` (create) | 1 | frozen, equal by fields, `COMMENT_ATTEMPTS == 3` |
| `unlit/modules/runstore/adapters/db_checkpoints.py` (create) | 2 | `DbCheckpoints`, `_CHECKPOINT_SELECT`, `_checkpoint_from_row` |
| `tests/modules/runstore/adapters/test_db_checkpoints.py` (create) | 2 | spec T3 5-19, Review Focus 1-3 |
| `unlit/modules/runstore/adapters/db_outbox.py` (create) | 3 | `DbOutbox`, `_comment_from_row` |
| `tests/modules/runstore/adapters/test_db_outbox.py` (create) | 3 | spec T4 20-33, Review Focus 4-5 |
| `docs/project/engine-test-map/test_checkpoints.md` (create) | 4 | the map of `am`'s 9 checkpoint tests |
| `docs/project/engine-test-map/test_outbox.md` (create) | 4 | the map of `am`'s 14 outbox tests |
| `docs/project/engine-test-map/test_db.md` (modify: Finding 10, l. 30-32) | 4 | `iso`'s production callers |
| `docs/project/engine-test-map/README.md` (modify: l. 230, 275-276, 343, 355, 366-367, 375) | 4 | rows, findings, *Not yet brought over* |

## The spec

## 03.2.2.4 runstore: checkpoints and the comment outbox — spec

Card `2e6e336b`, milestone 2 (`runstore`) of phase 03, the fourth subtask of story S2 (`86b34d2b`). Built on card
`67ce9cf4` (03.2.2.3, head `c8e5a2a`). Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`
(cited as *design*, by line). Source: `am` at `74cc2a0`, the read-only checkout `/home/mtts/Code/agent-manager-pin`
(cited as `am:<path>:<line>`, paths under `src/agent_manager/` and `tests/`). Never edited, imported or installed.

### Intent

Two `am` files come over:

- `am:store/checkpoints.py:1-228`: the frozen values `TurnFloor` and `Checkpoint`, the private `_checkpoint_from_row`
  and `_CHECKPOINT_SELECT`, and the five functions over `checkpoints` and `checkpoint_floors`: `insert_checkpoint`,
  `latest_checkpoint`, `latest_turn_checkpoint`, `latest_open_checkpoint`, `checkpoint_cards`.
- `am:store/outbox.py:1-139`: the constant `COMMENT_ATTEMPTS`, the frozen value `CommentRow`, the private
  `_comment_from_row`, and the four functions over `board_comments`: `enqueue_comment`, `pending_comments`,
  `mark_comment_posted`, `record_comment_failure`.

Each function does what it does in `am`; only the layout changes, on the pattern cards `3a2200ef` (`DbEvents`) and
`67ce9cf4` (`DbLeases`) set:

- **The values** (`TurnFloor`, `Checkpoint`, `CommentRow`, `COMMENT_ATTEMPTS`) have no I/O: they go to the module's
  `domain/`.
- **The SQL** becomes two runstore adapters over `SqliteClient`: `DbCheckpoints` and `DbOutbox`, one method per `am`
  function, working on the calling thread's connection as `DbLeases` does. The row readers stay private functions of
  their adapter files (domain may not import `sqlite3`). `store_db.iso` becomes the kernel's `iso`
  (`unlit/kernel/logic/iso.py`); `models.is_canceled`, `models.CANCELED`, `models.LEGACY_CANCELED` become the kernel's
  (`unlit/kernel/logic/canceled.py`).

The three table DDLs stay as card 03.2.1.2 wrote them (`unlit/infra/sql/tables/checkpoints.py`,
`checkpoint_floors.py`, `board_comments.py`, in `RunsDatabase`'s `SCHEMA`, `unlit/modules/runstore/adapters/
runs_database.py:34-49`). Nothing in `unlit/infra/` or `unlit/kernel/` changes.

The card creates `docs/project/engine-test-map/test_checkpoints.md` (the 9 test functions of
`am:tests/store/test_checkpoints.py`) and `docs/project/engine-test-map/test_outbox.md` (the 14 of
`am:tests/store/test_outbox.py`), and updates `README.md` and `test_db.md` Finding 10 in that folder.

### Inherited constraints

| Constraint | Source |
|---|---|
| `runstore` takes `store/*` except `legacy` | design §6 l. 144; card |
| Checkpoints and the outbox land in milestone 2 | design §7 l. 172 |
| Pure code to `domain/` or `application/logic/`; code that touches the outside to `adapters/` behind a port | design §6 l. 138-140; card |
| A move may change layout, never behaviour | design §6 l. 161-162; card |
| The engine speaks as `unlit` where a person, an agent or a repository sees the name; no other word changes. Neither source file writes `am`, `brd`, `AM_` or `am-key:` in such text, so no word changes here | design §5 l. 112-116; card |
| `pydantic` only where the profile says: not needed here, not used | design §6 l. 152-154; card |
| No `#` comments, contract-only docstrings, every guard on, the profile not loosened | card |
| A port lands only in the card whose own code first uses it: no application code uses `DbCheckpoints` or `DbOutbox` here, so this card adds no port | card |
| Tests reshaped into this repository's tiers and shapes; no private names; nothing skipped or xfailed; no wall-clock assertion | design §7 l. 177-181; card |
| The test map: every `am` test this card names, against the `unlit` test that proves the same thing, or `left` with the reason; an unproved behaviour is a finding | design §7 l. 186-191; card |
| `tests/scenario/` is frozen | design §7 l. 192; card |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end of this card | card |

### Placement (verified with `uv run xarch where`)

| What | Goes to | Why |
|---|---|---|
| `TurnFloor`, `Checkpoint` (`am:store/checkpoints.py:13-46`) | `unlit/modules/runstore/domain/checkpoint_row.py` (new) | values, no database, no clock (domain litmus) |
| `COMMENT_ATTEMPTS`, `CommentRow` (`am:store/outbox.py:11-33`) | `unlit/modules/runstore/domain/comment_row.py` (new) | a value and the module's rule-constant, as `RETRY_ATTEMPTS` sits in `domain/errors.py` |
| `_checkpoint_from_row`, `_CHECKPOINT_SELECT` | private in `adapters/db_checkpoints.py` | read a `sqlite3.Row` / SQL text; domain may not use `sqlite3` |
| `_comment_from_row` | private in `adapters/db_outbox.py` | same |
| the five checkpoint functions | `DbCheckpoints` methods, `unlit/modules/runstore/adapters/db_checkpoints.py` (new) | SQL against a real system: an adapter, which must import an `infra/` client; named `<System><Thing>` like `DbLeases` |
| the four outbox functions | `DbOutbox` methods, `unlit/modules/runstore/adapters/db_outbox.py` (new) | same |

Tests (each path's tier per `xarch where`, all unit): `tests/modules/runstore/domain/test_checkpoint_row.py`,
`tests/modules/runstore/domain/test_comment_row.py`, `tests/modules/runstore/adapters/test_db_checkpoints.py`,
`tests/modules/runstore/adapters/test_db_outbox.py`, all new. Domain tests import only the runstore `domain/` and the
kernel; adapter tests use a real `SqliteClient` file under `tmp_path`, as `test_db_leases.py` does. Nothing goes to
`application/`, `contract/`, `domain/published.py`, `kernel/` or `bootstrap/`. `RunsDatabase`, `DbEvents`,
`DbLeases`, `DbProjects`, `SqliteClient` and the table DDLs are not changed. `unlit/modules/runs/domain/models.py`
is another module's and is not imported.

### Behaviour

#### B1. `unlit/modules/runstore/domain/checkpoint_row.py`

Each `@dataclass(frozen=True)`, fields exactly in this order:

- `TurnFloor`: `phase: str`, `loop: int`, `source_run: str`, `floor: int`. Docstring: the turn identity saved beside
  an agent-phase checkpoint, one row of `checkpoint_floors` keyed like its `checkpoints` row; computing it is the
  runtime's job, not the store's.
- `Checkpoint`: `run_id: str`, `card_id: str`, `seq: int`, `workflow: str`, `digest: str`, `reason: str`,
  `agent: dict`, `saved_at: datetime`, `floor: TurnFloor | None = None`. Docstring: one saved turn of a subtask's
  agent, a row of `checkpoints`; `agent` is the decoded JSON of the stored text, never the dict the caller handed in.

`am`'s design tags ("exactly-once 1.1", "pygents spec §6", "the §9 tree") and its notes on the journal and
`rebuild_from_events` (`am:15-19`, `:30-35`) point into `am`'s documents and code not yet brought over; they are
dropped, keeping the sentence "row-only, outside the journal" as the contract. Assigning a field raises
`dataclasses.FrozenInstanceError`; equal fields mean equal values.

#### B2. `unlit/modules/runstore/domain/comment_row.py`

- `COMMENT_ATTEMPTS = 3`, docstring: failed posts after which a `board_comments` row is `abandoned`. (`am`'s note
  that the warning lives in `comments.py` is dropped: that file is milestone 5's.)
- `CommentRow`, `@dataclass(frozen=True)`, no defaults: `run_id: str`, `card_id: str`, `key: str`, `body: str`,
  `state: str`, `comment_id: str | None`, `failed_attempts: int`. Docstring: one queued outcome comment, a row of
  `board_comments`, row-only and outside the journal; `key` is the idempotency key a replay or resume enqueues again;
  `comment_id` is the board's id once posted, else `None`.

#### B3. `DbCheckpoints`, `unlit/modules/runstore/adapters/db_checkpoints.py`

`DbCheckpoints(store: SqliteClient)`. Every method runs inside `with self._store.connect() as connection:`, so inside
a caller's `connect()` block it uses the caller's connection and joins its transaction. No method commits, rolls back
or runs `BEGIN`. Called outside any caller's block, a write is rolled back when the block the method opens ends (as
`DbLeases`, `test_leases.md` Finding 2). Timestamps are written with the kernel's `iso` and read with
`datetime.fromisoformat`; `agent` is written as `json.dumps(agent, sort_keys=True)` and read with `json.loads`.

| Method | Behaviour (`am:store/checkpoints.py` lines) |
|---|---|
| `insert_checkpoint(self, run_id: str, card_id: str, *, project_id: int, workflow: str, digest: str, reason: str, agent: dict, saved_at: datetime, floor: TurnFloor \| None = None) -> Checkpoint` | `:86-153`. `seq` = 0 for the card's first row under `run_id`, else `MAX(seq) + 1` of `(run_id, card_id)`, read on the same connection. One `checkpoints` insert carrying `project_id`; then, only when `floor` is given, one `checkpoint_floors` insert with the same key and `project_id`. Returns `Checkpoint(..., agent=json.loads(text), saved_at=saved_at, floor=floor)`. An unknown `reason` or a negative `floor.floor` raises `sqlite3.IntegrityError` from the table's `CHECK`; on the floor's refusal the `checkpoints` row is already written and still uncommitted, and the caller's rollback takes it back. |
| `latest_checkpoint(self, run_id: str, card_id: str) -> Checkpoint \| None` | `:156-166`. Highest `seq` of `(run_id, card_id)`, any reason, with its floor if it has one; `None` when there is none. |
| `latest_turn_checkpoint(self, run_id: str, card_id: str) -> Checkpoint \| None` | `:169-179`. The same, `reason = 'turn'` only. |
| `latest_open_checkpoint(self, card_id: str, workflow: str) -> Checkpoint \| None` | `:182-214`. First, the card's newest row in any run and any workflow (`ORDER BY saved_at DESC, seq DESC`, `LEFT JOIN runs`) decides: none, `reason = 'done'`, or its run's status canceled in either spelling (`is_canceled`) → `None`. Otherwise the newest (same order) row of `card_id` and `workflow` whose reason is `turn`, `parked` or `escalated` and whose `run_id` is not a run with status `CANCELED` or `LEGACY_CANCELED`; or `None`. A checkpoint whose run has no `runs` row counts as not canceled. |
| `checkpoint_cards(self, run_id: str) -> list[tuple[str, str]]` | `:217-228`. Every distinct `(card_id, workflow)` with a row under `run_id`, any reason (`done` included), `ORDER BY card_id, workflow`. |

The four readers write nothing and leave `connection.in_transaction` as they found it. Every reader returns the floor
through the `LEFT JOIN checkpoint_floors` of `_CHECKPOINT_SELECT`; a row with no floor row gives `floor=None`.
(`am`'s `"floor_phase" in row.keys()` guard served a select without the `floor_*` columns; every select here has them,
so the implementer may keep or drop the guard, behaviour unchanged.)

#### B4. `DbOutbox`, `unlit/modules/runstore/adapters/db_outbox.py`

`DbOutbox(store: SqliteClient)`, connection and transaction rules as B3.

| Method | Behaviour (`am:store/outbox.py` lines) |
|---|---|
| `enqueue_comment(self, *, project_id: int, run_id: str, card_id: str, key: str, body: str, now: datetime) -> bool` | `:46-71`. One insert of a `pending` row (`comment_id` NULL, `failed_attempts` 0, `created_at = iso(now)`, `posted_at` NULL) with `ON CONFLICT(project_id, key) DO NOTHING`. `True` when the row went in; `False` when `(project_id, key)` already had a row, which is left exactly as it was. The same `key` in another project is a separate row. Any other refusal (a NULL `body`) raises `sqlite3.IntegrityError` for the caller to roll back. |
| `pending_comments(self, run_id: str \| None = None, card_ids: Iterable[str] \| None = None) -> list[CommentRow]` | `:74-102`. Every `pending` row, `ORDER BY created_at, rowid`. `run_id` and `card_ids`, when given, narrow and are ANDed; with neither, every pending row of every run and project. `card_ids` is read once (a one-shot iterator works). An empty `card_ids` returns `[]` **before opening any connection**. |
| `mark_comment_posted(self, key: str, comment_id: str, now: datetime, *, project_id: int) -> None` | `:105-119`. `state = 'posted'`, `comment_id`, `posted_at = iso(now)` where `(project_id, key)` matches, whatever the row's state (an `abandoned` row becomes `posted`, as in `am`). An unknown pair changes nothing; the same key in another project is untouched. |
| `record_comment_failure(self, key: str, *, project_id: int) -> int` | `:122-139`. `failed_attempts + 1` where `(project_id, key)` matches; a `pending` row whose new count reaches `COMMENT_ATTEMPTS` becomes `abandoned`; a `posted` or `abandoned` row keeps its state and still counts. Returns the new `failed_attempts`, or 0 for an unknown pair (nothing written). The same key in another project is untouched. |

`pending_comments` writes nothing and leaves `in_transaction` as it found it. Method docstrings carry `am`'s contracts
without its design tags ("board-comments B6/B7/B9"). `COMMENT_ATTEMPTS` is imported from `domain/comment_row.py`.

#### Error paths, in one place

- `insert_checkpoint` with a `reason` outside `turn`/`parked`/`done`/`escalated`: `sqlite3.IntegrityError`
  (`CHECK constraint failed`); nothing written once the caller rolls back.
- `insert_checkpoint` with a negative floor: `sqlite3.IntegrityError` after the `checkpoints` row went in; the
  transaction is still open; after the caller's rollback neither table has a row, and the next insert of the card is
  `seq` 0.
- `enqueue_comment` with `body=None`: `sqlite3.IntegrityError` (`NOT NULL constraint failed`).
- A `project_id` with no `projects` row in `insert_checkpoint` or `enqueue_comment`: `sqlite3.IntegrityError`
  (`FOREIGN KEY constraint failed`), because `SqliteClient` turns foreign keys on; `am` stored it (Calls flagged 2).
- An unknown key in `mark_comment_posted`: nothing, no error. In `record_comment_failure`: returns 0, no error.
- The readers on no rows: `None` (`latest_*`) or `[]` (`checkpoint_cards`, `pending_comments`).

### Tests

All unit tier. Adapter tests use real SQLite files under `tmp_path`, as `test_db_leases.py` does; each test file has
its own local helpers `_client`, `_pair`, `_project`, `_projects` shaped as `test_db_leases.py:34-54`, `NOW =
datetime(2026, 10, 7, 12, 0, tzinfo=UTC)`, `LATER = NOW + timedelta(minutes=1)`, `RUN, OTHER = "run-a", "run-b"`,
`P, Q = 1, 2`. Where `am` had `conns` (writer + observer), the test uses `_pair`: the writer's adapter runs inside one
`with writer.connect() as connection:` block; the observer's adapter (or a raw `observer.connect()` read) sees only
what `connection.commit()` made visible. "Without committing" means: after the call `connection.in_transaction` is
true and the observer sees the old state; after `connection.commit()` it sees the new. No test reads the environment,
imports a private name, or asserts time. Rows sharing a shape are one parametrized table, each
`pytest.param(..., id="<what it shows>")`. `am`'s `#` comments in tests (`# unknown key`, `# Review Focus 3.`, `# The
checkpoints row went in before ...`) are dropped; their substance goes into test names, ids or map notes. A test that
hands `body=None` writes `body=cast(str, None)`.

#### T1. `tests/modules/runstore/domain/test_checkpoint_row.py` (new)

1. `test_the_values_are_frozen`, rows `turn-floor`, `checkpoint`: assigning the first field raises
   `FrozenInstanceError` (added).
2. `test_a_checkpoint_has_no_floor_unless_given_and_equal_fields_are_equal`: a `Checkpoint` built without `floor` has
   `floor is None`; two built from the same fields are equal; one with `floor=TurnFloor("spec", 1, "run-0", 3)` is not
   equal to one without (added).

#### T2. `tests/modules/runstore/domain/test_comment_row.py` (new)

3. `test_a_comment_row_is_frozen_and_equal_by_fields` (added).
4. `test_a_comment_is_abandoned_after_three_failed_posts`: `COMMENT_ATTEMPTS == 3` (added; pins `am`'s value, which
   T4 rows depend on).

#### T3. `tests/modules/runstore/adapters/test_db_checkpoints.py` (new)

Local helpers: `FLOOR = TurnFloor(phase="spec", loop=1, source_run="run-earlier", floor=3)`;
`_save(checkpoints, connection, run_id, card_id, *, reason, saved_at, workflow="task", project_id=P) -> Checkpoint`
(insert then `connection.commit()`, as `am:165-188`); `_count(connection, table) -> int`;
`_seed_run(connection, run_id, status, *, project_id=P)` (raw insert into `runs` with every `NOT NULL` column:
`project_id, id, workflow='task', repo_dir='/repo', base_branch='main', branch_prefix='unlit/', status,
started_at=NULL, config='{}', milestone_id=NULL`, then commit).

5. `test_insert_checkpoint_numbers_rows_per_card_and_writes_a_floor_only_when_given` (`am:191` reshaped): first insert
   `agent={"b": 1, "a": [2]}` → `seq` 0, `floor is None`, `agent == {"a": [2], "b": 1}`; uncommitted (observer counts 0
   `checkpoints`); second insert `reason="parked"`, `floor=FLOOR` → `seq` 1; after commit the observer reads the stored
   `agent` text `'{"a": [2], "b": 1}'` for `seq` 0, `checkpoint_floors` holds exactly `(RUN, "card-a", 1, "spec", 1,
   "run-earlier", 3)`, and the observer's `latest_checkpoint(RUN, "card-a")` equals the second returned value.
6. `test_insert_checkpoint_returns_the_decoded_agent_not_the_callers_dict` (added): the returned `agent` equals the
   input and `is not` it; mutating the input afterwards leaves the returned value unchanged.
7. `test_seq_counts_per_run_and_card` (added): two rows of `(RUN, "card-a")` → 0, 1; then `(RUN, "card-b")` → 0 and
   `(OTHER, "card-a")` → 0.
8. `test_insert_checkpoint_leaves_a_refused_row_for_the_caller_to_roll_back`, rows `unknown-reason`
   (`reason="bogus"`) and `negative-floor` (`floor=TurnFloor("spec", 1, RUN, -1)`) (`am:239` reshaped): raises
   `IntegrityError` matching `CHECK constraint failed`; `connection.in_transaction` is true; after `rollback()`, both
   tables count 0 on the writer and the observer, and the next `_save` of the card is `seq` 0.
9. `test_insert_checkpoint_refuses_a_project_with_no_row` (added; Calls flagged 2): `project_id=999` →
   `IntegrityError` matching `FOREIGN KEY constraint failed`.
10. `test_insert_checkpoint_writes_project_id_on_checkpoint_and_floor` (`am:302` moved): with `project_id=Q` (the
    second project, so a hard-coded 1 would fail), the observer reads `[Q]` from both tables.
11. `test_a_write_outside_a_callers_block_leaves_no_row` (added): `insert_checkpoint` with no open block returns its
    `Checkpoint`, and a later `latest_checkpoint(RUN, "card-a")` is `None`.
12. `test_checkpoint_readers` (`am:278` reshaped; the `Store` half is left, Finding 4): `_save` turn at `NOW`,
    escalated at `LATER` for `(RUN, "card-a")`, done at `LATER` for `(OTHER, "card-b")`. Then
    `latest_checkpoint(RUN, "card-a")` is the escalated one; `latest_turn_checkpoint(RUN, "card-a")` the turn one;
    `latest_open_checkpoint("card-a", "task")` the escalated one; `latest_open_checkpoint("card-a", "other")` and
    `latest_open_checkpoint("card-b", "task")` are `None`; `checkpoint_cards(RUN) == [("card-a", "task")]`,
    `checkpoint_cards(OTHER) == [("card-b", "task")]`; `connection.in_transaction` is false after the reads.
13. `test_the_readers_return_none_or_nothing_for_an_unknown_card_or_run` (added): on an empty file, the three
    `latest_*` readers give `None` and `checkpoint_cards(RUN) == []`.
14. `test_latest_checkpoint_carries_its_floor` (added): `seq` 0 saved without a floor, `seq` 1 with `FLOOR`, `seq` 2
    without: `latest_checkpoint` is `seq` 2 with `floor is None`; with `seq` 2 being `reason="parked"`,
    `latest_turn_checkpoint` is `seq` 1 with `floor == FLOOR`.
15. `test_checkpoint_cards_lists_each_card_and_workflow_once_in_order` (added): rows `(card-b, task)`,
    `(card-a, x)`, `(card-a, task)` twice, `(card-a, task, done)` under `RUN`, one `(card-c, task)` under `OTHER` →
    `[("card-a", "task"), ("card-a", "x"), ("card-b", "task")]`.
16. `test_latest_open_checkpoint_is_none_once_the_cards_newest_row_is_done` (added): a `turn` row of workflow `task`
    at `NOW` in `RUN`, then a `done` row of workflow `other` in `OTHER` at `LATER` → `latest_open_checkpoint("card-a",
    "task") is None`: the newest row decides across runs and workflows.
17. `test_latest_open_checkpoint_is_none_when_the_newest_row_is_in_a_canceled_run`, rows `canceled` and
    `cancelled` (added): `RUN` seeded `running`, `OTHER` seeded with the row's status; turn in `RUN` at `NOW`, turn in
    `OTHER` at `LATER` → `None`.
18. `test_latest_open_checkpoint_skips_rows_of_a_canceled_run`, rows `canceled` and `cancelled` (added): `RUN`
    seeded `running`, `OTHER` seeded with the row's status, a third run `"run-c"` seeded `running`; `card-a` rows: a
    `parked` row of `task` in `RUN` at `NOW`, a `turn` row of `task` in `OTHER` at `LATER`, a `turn` row of workflow
    `other` in `"run-c"` at `LATER + 1 min` (the newest, in a live run, not done) → `latest_open_checkpoint("card-a",
    "task")` is the `RUN` row.
19. `test_latest_open_checkpoint_orders_by_saved_at_then_seq`, rows `saved-at-wins` and `seq-breaks-a-tie`
    (added): `saved-at-wins`: a `turn` in `RUN` with `seq` 0 at `LATER` and two in `OTHER` (`seq` 0, 1) at `NOW` → the
    `RUN` row; `seq-breaks-a-tie`: two rows of `RUN` at `NOW` → `seq` 1. A `runs` row is not needed (the `LEFT JOIN`
    makes a missing run not canceled; the assertion holds with no `runs` rows seeded).

#### T4. `tests/modules/runstore/adapters/test_db_outbox.py` (new)

Local helpers: `_enqueue(outbox, connection, key, *, project_id=P, run_id=RUN, card_id="card-a", now=NOW)` (asserts
the call returns `True`, body `f"body {key}"`, then commits, as `am:162-179`); `_count(connection) -> int`;
`_state(connection, key) -> tuple` (`state, comment_id, failed_attempts, posted_at`, as `am:182-189`);
`_comment(connection, project_id, key) -> tuple | None` (`body, state, comment_id, failed_attempts`, as
`am:310-317`).

20. `test_enqueue_comment_queues_a_key_once_without_committing` (`am:182` reshaped): first enqueue `True`,
    uncommitted (observer `pending_comments() == []`); after commit a second enqueue of the same key with
    `body="second"`, `now=LATER` is `False`; the observer's `pending_comments()` is exactly
    `[CommentRow(RUN, "card-a", "k1", "first", "pending", None, 0)]`.
21. `test_enqueue_comment_with_no_body_raises_and_leaves_nothing_once_rolled_back` (`am:217` reshaped):
    `IntegrityError` matching `NOT NULL constraint failed`; after rollback writer and observer count 0.
22. `test_enqueue_comment_refuses_a_project_with_no_row` (added; Calls flagged 2): `FOREIGN KEY constraint failed`.
23. `test_pending_comments_filters_and_orders`, one parametrized table (`am:231` reshaped; the `Store` half is left,
    Finding 4): seeded `k1` (`RUN`, `card-a`, `NOW`), `k2` (`OTHER`, `card-b`, `NOW`), `k3` (`RUN`, `NOW - 1 min`),
    `k4` (`RUN`, `NOW - 2 min`, then posted), committed. Rows: `no-filter` → `["k3", "k1", "k2"]`; `by-run` →
    `["k3", "k1"]`; `by-card` (`card_ids=["card-b"]`) → `["k2"]`; `both-anded` (`run_id=RUN`,
    `card_ids=iter(["card-b"])`) → `[]`; `no-cards` (`card_ids=[]`) → `[]`. After each, `in_transaction` is false.
24. `test_pending_comments_with_no_card_ids_never_opens_the_database` (`am:258` reshaped): a `DbOutbox` over a
    `SqliteClient` at `tmp_path / "absent" / "runs.db"` that was never connected; `pending_comments(card_ids=[]) == []`
    and `(tmp_path / "absent").exists()` is false afterwards (any `connect()` would have created the folder and file).
25. `test_pending_comments_reads_a_one_shot_card_iterator_once` (added): `card_ids=(c for c in ["card-a"])` → the
    `card-a` keys, not `[]`.
26. `test_mark_comment_posted_records_the_board_id_without_committing` (`am:265` reshaped): marking `k1` as `c-9` at
    `LATER` and an unknown key `nope` as `c-0`; uncommitted, the observer sees `("pending", None, 0, None)`; after
    commit `("posted", "c-9", 0, LATER.isoformat())` and the row count is still 1.
27. `test_record_comment_failure_counts_abandons_at_the_cap_and_keeps_posted_rows` (`am:279` reshaped): first failure
    of pending `k1` returns 1, uncommitted (observer still 0); the next `COMMENT_ATTEMPTS - 1` return `[2, 3]` and `k1`
    is `("abandoned", ..., 3, ...)`; `COMMENT_ATTEMPTS` failures of posted `k2` return `[1, 2, 3]` and `k2` stays
    `posted`; an unknown key returns 0; `pending_comments()` no longer lists `k1`.
28. `test_record_comment_failure_on_an_abandoned_row_counts_on_and_it_stays_abandoned` (added): a fourth failure of
    an abandoned row returns 4 and the state stays `abandoned`.
29. `test_mark_comment_posted_posts_an_abandoned_row` (added; pins `am`'s behaviour, Finding 6): an abandoned row
    marked posted becomes `("posted", "c-1", 3, LATER.isoformat())`.
30. `test_a_write_outside_a_callers_block_leaves_no_row` (added): `enqueue_comment` with no open block returns
    `True`, and a later `pending_comments()` is `[]`.
31. `test_the_same_comment_key_in_two_projects_queues_twice` (`am:320` moved).
32. `test_mark_posted_and_record_failure_touch_only_their_project` (`am:339` moved).
33. `test_a_key_only_another_project_has_is_unknown_to_this_one` (`am:358` moved; `# Review Focus 3.` dropped).

### The test maps

Format as `test_leases.md`: title ``# Test map: `am` `tests/store/test_<x>.py` ``, a `Source:` line (`am` at
`74cc2a0`, the file, card `2e6e336b`), `## Findings`, `## Where each name went`, `## Tests` (columns
`am test | verdict | unlit test | note`), `## Added`. One row per `am` test function, `name:line`.

#### `docs/project/engine-test-map/test_checkpoints.md` (new, 9 rows)

Aliases `D` = `tests/modules/runstore/domain/test_checkpoint_row.py`, `T` =
`tests/modules/runstore/adapters/test_db_checkpoints.py`.

| `am` tests | verdict | `unlit` test |
|---|---|---|
| `:302` | moved | `T` 10 |
| `:191`, `:239` | reshaped | `T` 5, 8 |
| `:278` | reshaped | `T` 12; the `Store.*` half is left (Finding 4) |
| `:52`, `:59`, `:93`, `:120`, `:144` | left | source scans of `am`'s package (leaf module, no re-export, stdlib/`models`/`store.db`-only imports, never commits, no caller through the package): `xarch check --strict` holds placement and imports, `unlit` has no `store` package; "never commits" is proved by the `in_transaction` and observer assertions of `T` 5, 8, 12 and by `T` 11 |

Expected: Tests 9, Mapped 4, Left 5, Added 13 (`D` 1, 2; `T` 6, 7, 9, 11, 13-19). The implementer recounts.

*Where each name went*: `TurnFloor`, `Checkpoint` → `domain/checkpoint_row.py`; `_checkpoint_from_row`,
`_CHECKPOINT_SELECT` → private in `adapters/db_checkpoints.py`; the five functions → `DbCheckpoints` methods;
`store_db.iso` → `unlit/kernel/logic/iso.py`; `models.is_canceled`, `CANCELED`, `LEGACY_CANCELED` →
`unlit/kernel/logic/canceled.py`; the DDL → `unlit/infra/sql/tables/checkpoints.py`, `checkpoint_floors.py` (card
03.2.1.2); `conns` → `_pair`; `project_id` → `_projects`; `_save`, `_count` → test-local helpers of `T`;
`_REPO`, `_NEW_TEST_FILES`, `_PUBLIC_CHECKPOINT_NAMES`, `_CHECKPOINT_NAMES`, the scan helpers and
`_THROUGH_THE_PACKAGE` → left with their tests.

Findings:

1. No production code uses `DbCheckpoints` yet (in `am` its callers are `store/writer.py` and the runtime, later
   cards); it has no port, and the card that first uses it adds one. None, by design.
2. `DbCheckpoints` takes the `SqliteClient` and joins the caller's transaction, as `DbLeases`; alone, a write is
   rolled back (`T` 11). Flagged for the maintainer.
3. `SqliteClient` enforces `project_id REFERENCES projects(id)` on `checkpoints` and `checkpoint_floors`; `am` never
   did. A checkpoint naming no `projects` row is refused (`T` 9). Flagged for the maintainer.
4. `am:278`'s comparison with `Store.latest_checkpoint`, `latest_turn_checkpoint`, `latest_open_checkpoint` and
   `checkpoint_cards` is not proved: `Store` is not brought over. The card that brings over `store/writer.py`.
5. `latest_open_checkpoint`'s two canceled checks (the newest row's run, and the `NOT IN` filter), in both spellings,
   had no `am` test in this file (`am` never seeded `runs`); they are added (`T` 17, 18). None.
6. Five source-scan tests are left; `xarch check --strict` holds what they held. None, by design.

#### `docs/project/engine-test-map/test_outbox.md` (new, 14 rows)

Aliases `D` = `tests/modules/runstore/domain/test_comment_row.py`, `T` =
`tests/modules/runstore/adapters/test_db_outbox.py`.

| `am` tests | verdict | `unlit` test |
|---|---|---|
| `:320`, `:339`, `:358` | moved | `T` 31, 32, 33 |
| `:182`, `:217`, `:265`, `:279` | reshaped | `T` 20, 21, 26, 27 |
| `:231` | reshaped | `T` 23; the `Store` half is left (Finding 4) |
| `:258` | reshaped | `T` 24: a never-connected client whose folder stays absent stands for `am`'s closed connection |
| `:44`, `:50`, `:84`, `:110`, `:133` | left | source scans, as in `test_checkpoints.md`; "never commits" is proved by `T` 20, 26, 27 and `T` 30 |

Expected: Tests 14, Mapped 9, Left 5, Added 7 (`D` 3, 4; `T` 22, 25, 28, 29, 30). The implementer recounts from
the finished table.

*Where each name went*: `COMMENT_ATTEMPTS`, `CommentRow` → `domain/comment_row.py`; `_comment_from_row` → private in
`adapters/db_outbox.py`; the four functions → `DbOutbox` methods; `store_db.iso` → `iso`; the DDL →
`unlit/infra/sql/tables/board_comments.py`; `conns` → `_pair`; `project_id` / `other_project_id` → `_projects`;
`_enqueue`, `_count`, `_state`, `_comment` → test-local helpers of `T`; the scan helpers → left with their tests.

Findings:

1. No production code uses `DbOutbox` yet (`am`'s callers are `store/writer.py` and `comments.py`, milestones 2 and
   5); no port. None, by design.
2. `DbOutbox` takes the `SqliteClient` and joins the caller's transaction; alone, a write is rolled back (`T` 30).
   Flagged for the maintainer.
3. `SqliteClient` enforces `board_comments.project_id`'s foreign key; `am` never did (`T` 22). Flagged for the
   maintainer.
4. `am:231`'s comparison with `Store.pending_comments` is not proved: `Store` is not brought over. The card that
   brings over `store/writer.py`.
5. `am:258` passed a closed connection; `DbOutbox` opens its own, so "never queries" is proved as "never opens the
   database" (`T` 24). None, by design.
6. `mark_comment_posted` posts an `abandoned` row and `record_comment_failure` keeps counting an `abandoned` or
   `posted` row, as in `am` (`T` 28, 29); whether a late post of an abandoned comment should win is `comments.py`'s
   question (milestone 5). Flagged for the maintainer.
7. Five source-scan tests are left; `xarch check --strict` holds what they held. None, by design.

#### `docs/project/engine-test-map/test_db.md`

Finding 10: `iso`'s production callers are `DbLeases`, `DbCheckpoints` and `DbOutbox` (cards `67ce9cf4`,
`2e6e336b`); `store/checkpoints.py` leaves the list of later callers (`store/projects.py`, `store/writer.py`, the
CLI's read side remain).

#### `docs/project/engine-test-map/README.md`

- Milestone 2 table (after the `test_leases.md` row): `| [test_checkpoints.md](test_checkpoints.md) |
  \`tests/store/test_checkpoints.py\` | \`2e6e336b\` | 9 | 4 | 5 | <added> |` and `| [test_outbox.md](test_outbox.md)
  | \`tests/store/test_outbox.py\` | \`2e6e336b\` | 14 | 9 | 5 | <added> |`, recounted.
- Milestone 2 findings: item 19 names `DbCheckpoints` and `DbOutbox` beside `DbLeases`; a **test_checkpoints.md**
  block (Findings 1-6, numbered on from 45) and a **test_outbox.md** block (Findings 1-7, numbered on), one line each
  with its link, in the style of the blocks above.
- *Not yet brought over*, sources: drop `checkpoints` and `outbox` from the milestone-2 `store/{...}.py` list; the
  sentence under the table adds `store/checkpoints.py` in full and `store/outbox.py` in full.
- *Not yet brought over*, test files: drop `checkpoints` and `outbox` from the milestone-2 `tests/store/test_{...}.py`
  list.

### Hand-off to the planner

Suggested tasks, each ending with all three gates green; run `uv run xarch where` on each new path first:

1. The values (B1, B2) with T1 and T2.
2. `DbCheckpoints` (B3) with T3.
3. `DbOutbox` (B4) with T4.
4. The maps: `test_checkpoints.md`, `test_outbox.md`, `test_db.md`, `README.md`.

Docstrings state contracts only; no `#` comments; lines within the `ruff` limit (the existing adapters run to about
120 characters). After each task run `xarch check --strict`: a file no test reaches is `weak`, and a method that only
forwards is `weak` too, so each method runs its own SQL. The `no-duplicates` guard may flag the near-identical
`latest_checkpoint` / `latest_turn_checkpoint` bodies: a private helper in `db_checkpoints.py` taking the extra
`WHERE` text is the fix, behaviour unchanged. The test helpers (`_client`, `_pair`, `_projects`) are copied per test
file as `test_db_leases.py` has them; if the duplicate guard flags them across test files, follow its `fix:` line and
say what it was.

#### Review focus candidates

1. `latest_open_checkpoint`: the newest row of the card, across runs and workflows, decides first (`T` 16, 17).
2. The `NOT IN` filter skips canceled runs in both spellings while a live run's row is returned (`T` 18).
3. A refused floor leaves the `checkpoints` row uncommitted for the caller's rollback (`T` 8 `negative-floor`).
4. `record_comment_failure` abandons only a `pending` row and only at `COMMENT_ATTEMPTS` (`T` 27, 28).
5. `pending_comments` with an empty `card_ids` opens nothing; a one-shot iterator is read once (`T` 24, 25).

### Out of scope

- `store/writer.py` (`Store`, its checkpoint and outbox methods, the delegation `am:tests/store/test_leases.py:670`
  checks), `comments.py` (posting, the abandoned-row warning, the `unlit-key:` marker), the runtime's checkpoint use
  (`runtime/checkpoint.py`), and any port or `bootstrap/` wiring of `DbCheckpoints` or `DbOutbox`: later cards.
- `rebuild_from_events` / `store/replay.py`: a later card of this milestone.
- Changing the three tables' DDL, `RunsDatabase`, `SqliteClient`, `DbEvents`, `DbLeases`, `DbProjects`, the kernel.
- Handing `Checkpoint`, `TurnFloor` or `CommentRow` out through `contract/` or `domain/published.py`: the card whose
  other module first names them.
- Any change to the profile, `tests/scenario/`, `tests/architecture/test_rules.py`, `pyproject.toml`, or the `am`
  checkout.

### Calls flagged for the maintainer

1. **The nine functions become `DbCheckpoints` and `DbOutbox`, classes over `SqliteClient`**, as `DbLeases` did; the
   caller's open connection inside its `connect()` block, never a commit.
2. **Foreign keys.** `SqliteClient` enforces `project_id REFERENCES projects(id)` on `checkpoints`,
   `checkpoint_floors` and `board_comments`; `am` did not. Pinned by `T3` 9 and `T4` 22.
3. **`COMMENT_ATTEMPTS` lives in `domain/comment_row.py`**, beside `CommentRow`, as `RETRY_ATTEMPTS` lives in
   `domain/errors.py`; `comments.py` (milestone 5, module `runs`) will reach it through `runstore`'s `contract/`.
4. **`am`'s design tags** (exactly-once 1.1, pygents spec §6, board-comments B6/B7/B9) are dropped from docstrings.

---

### Task 1: The values: `TurnFloor`, `Checkpoint`, `COMMENT_ATTEMPTS`, `CommentRow`

**Files:**
- Create: `unlit/modules/runstore/domain/checkpoint_row.py`
- Create: `unlit/modules/runstore/domain/comment_row.py`
- Test: `tests/modules/runstore/domain/test_checkpoint_row.py`
- Test: `tests/modules/runstore/domain/test_comment_row.py`

**Interfaces:**
- Consumes: nothing.
- Produces (Tasks 2-3 import these exact names):
  - `unlit.modules.runstore.domain.checkpoint_row.TurnFloor(phase: str, loop: int, source_run: str, floor: int)`,
    frozen dataclass.
  - `unlit.modules.runstore.domain.checkpoint_row.Checkpoint(run_id: str, card_id: str, seq: int, workflow: str,
    digest: str, reason: str, agent: dict, saved_at: datetime, floor: TurnFloor | None = None)`, frozen dataclass.
  - `unlit.modules.runstore.domain.comment_row.COMMENT_ATTEMPTS: int = 3`.
  - `unlit.modules.runstore.domain.comment_row.CommentRow(run_id: str, card_id: str, key: str, body: str, state: str,
    comment_id: str | None, failed_attempts: int)`, frozen dataclass, no defaults.

- [ ] **Step 1: Check the placement**

Run: `uv run xarch where unlit/modules/runstore/domain/checkpoint_row.py && uv run xarch where unlit/modules/runstore/domain/comment_row.py`
Expected: both `part: domain/ in module 'runstore'`, `tested by: unit tier: tests/modules/runstore/domain/test_<name>.py`.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/runstore/domain/test_checkpoint_row.py`:

```python
import dataclasses
from datetime import UTC, datetime

import pytest

from unlit.modules.runstore.domain.checkpoint_row import Checkpoint, TurnFloor

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

FLOOR = TurnFloor(phase="spec", loop=1, source_run="run-0", floor=3)


def _checkpoint(floor: TurnFloor | None = None) -> Checkpoint:
    return Checkpoint(
        run_id="run-a",
        card_id="card-a",
        seq=0,
        workflow="task",
        digest="d",
        reason="turn",
        agent={"a": 1},
        saved_at=NOW,
        floor=floor,
    )


@pytest.mark.parametrize("value", [
    pytest.param(FLOOR, id="turn-floor"),
    pytest.param(_checkpoint(), id="checkpoint"),
])
def test_the_values_are_frozen(value: object):
    first = dataclasses.fields(value)[0].name
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(value, first, None)


def test_a_checkpoint_has_no_floor_unless_given_and_equal_fields_are_equal():
    bare = Checkpoint(
        run_id="run-a", card_id="card-a", seq=0, workflow="task", digest="d", reason="turn", agent={"a": 1}, saved_at=NOW
    )
    assert (bare.floor, bare == _checkpoint(), bare is _checkpoint(), _checkpoint(FLOOR) == bare) == (
        None,
        True,
        False,
        False,
    )
```

Create `tests/modules/runstore/domain/test_comment_row.py`:

```python
import dataclasses

import pytest

from unlit.modules.runstore.domain.comment_row import COMMENT_ATTEMPTS, CommentRow

_ROW = CommentRow(
    run_id="run-a", card_id="card-a", key="k1", body="b", state="pending", comment_id=None, failed_attempts=0
)


def test_a_comment_row_is_frozen_and_equal_by_fields():
    with pytest.raises(dataclasses.FrozenInstanceError):
        _ROW.run_id = "run-b"
    copy = dataclasses.replace(_ROW)
    posted = dataclasses.replace(_ROW, state="posted", comment_id="c-1")
    assert (copy is _ROW, copy == _ROW, posted == _ROW) == (False, True, False)


def test_a_comment_is_abandoned_after_three_failed_posts():
    assert COMMENT_ATTEMPTS == 3
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/domain/test_checkpoint_row.py tests/modules/runstore/domain/test_comment_row.py`
Expected: 2 errors during collection, `ModuleNotFoundError: No module named 'unlit.modules.runstore.domain.checkpoint_row'`
and `... 'unlit.modules.runstore.domain.comment_row'`.

- [ ] **Step 4: Write `checkpoint_row.py`**

Create `unlit/modules/runstore/domain/checkpoint_row.py`:

```python
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class TurnFloor:
    """The turn identity saved beside an agent-phase checkpoint: one row of `checkpoint_floors`, keyed like its
    `checkpoints` row.

    Row-only, outside the journal. Computing it is the runtime's job, not the store's.
    """

    phase: str
    loop: int
    source_run: str
    floor: int


@dataclass(frozen=True)
class Checkpoint:
    """One saved turn of a subtask's agent: a row of `checkpoints`, row-only, outside the journal.

    `agent` is the decoded JSON of the stored text, never the dict the caller handed in.
    """

    run_id: str
    card_id: str
    seq: int
    workflow: str
    digest: str
    reason: str
    agent: dict
    saved_at: datetime
    floor: TurnFloor | None = None
```

- [ ] **Step 5: Write `comment_row.py`**

Create `unlit/modules/runstore/domain/comment_row.py`:

```python
from dataclasses import dataclass

COMMENT_ATTEMPTS = 3
"""Failed posts after which a `board_comments` row is `abandoned`."""


@dataclass(frozen=True)
class CommentRow:
    """One queued outcome comment: a row of `board_comments`, row-only, outside the journal.

    `key` is the idempotency key a replay or resume enqueues again; `comment_id` is the board's id once posted, else
    `None`.
    """

    run_id: str
    card_id: str
    key: str
    body: str
    state: str
    comment_id: str | None
    failed_attempts: int
```

- [ ] **Step 6: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/domain/test_checkpoint_row.py tests/modules/runstore/domain/test_comment_row.py`
Expected: `5 passed`.

- [ ] **Step 7: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: every test passes, `All checks passed!`, `OK: no violations` with no `strict:` finding.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runstore/domain/checkpoint_row.py unlit/modules/runstore/domain/comment_row.py tests/modules/runstore/domain/test_checkpoint_row.py tests/modules/runstore/domain/test_comment_row.py
git commit -m "runstore: TurnFloor, Checkpoint, CommentRow and COMMENT_ATTEMPTS (2e6e336b)"
```

---

### Task 2: `DbCheckpoints`, the checkpoint and floor rows over `SqliteClient`

**Files:**
- Create: `unlit/modules/runstore/adapters/db_checkpoints.py`
- Test: `tests/modules/runstore/adapters/test_db_checkpoints.py`

**Interfaces:**
- Consumes: `TurnFloor`, `Checkpoint` (Task 1); `SqliteClient`, `Migration` from `unlit/infra/sql/client.py`; `SCHEMA`
  from `unlit/modules/runstore/adapters/runs_database.py`; `iso` from `unlit/kernel/logic/iso.py`; `CANCELED`,
  `LEGACY_CANCELED`, `is_canceled` from `unlit/kernel/logic/canceled.py`.
- Produces (no later task imports it; the later card that first uses it adds a port):
  - `DbCheckpoints(store: SqliteClient)`
  - `.insert_checkpoint(run_id: str, card_id: str, *, project_id: int, workflow: str, digest: str, reason: str, agent: dict, saved_at: datetime, floor: TurnFloor | None = None) -> Checkpoint`
  - `.latest_checkpoint(run_id: str, card_id: str) -> Checkpoint | None`
  - `.latest_turn_checkpoint(run_id: str, card_id: str) -> Checkpoint | None`
  - `.latest_open_checkpoint(card_id: str, workflow: str) -> Checkpoint | None`
  - `.checkpoint_cards(run_id: str) -> list[tuple[str, str]]`

How the tests read: `_pair(tmp_path)` gives two `SqliteClient`s on one file, both migrated. The writer's adapter runs
inside one `with writer.connect() as connection:` block; the observer (`seen`, a raw connection of the second client,
or a `DbCheckpoints(observer)`) sees only what `connection.commit()` made visible. `_projects(connection)` inserts
projects `P` = 1 and `Q` = 2 and commits. `_save` inserts and commits. `_seed_run` writes a `runs` row with every
`NOT NULL` column. Test numbers below are the spec's T3 numbers.

- [ ] **Step 1: Check the placement**

Run: `uv run xarch where unlit/modules/runstore/adapters/db_checkpoints.py`
Expected: `part: adapters/ in module 'runstore'`, `tested by: unit tier: tests/modules/runstore/adapters/test_db_checkpoints.py`.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/runstore/adapters/test_db_checkpoints.py` (spec T3 5-19 in order, then Review Focus 1-3):

```python
import sqlite3
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import pytest

from unlit.infra.sql.client import Migration, SqliteClient
from unlit.modules.runstore.adapters.db_checkpoints import DbCheckpoints
from unlit.modules.runstore.adapters.runs_database import SCHEMA
from unlit.modules.runstore.domain.checkpoint_row import Checkpoint, TurnFloor

TS = "2026-10-07T12:00:00+00:00"

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

LATER = NOW + timedelta(minutes=1)

RUN, OTHER = "run-a", "run-b"

P, Q = 1, 2

FLOOR = TurnFloor(phase="spec", loop=1, source_run="run-earlier", floor=3)


def _client(path: Path) -> SqliteClient:
    return SqliteClient(path, (Migration(1, SCHEMA),))


def _pair(tmp_path: Path) -> tuple[SqliteClient, SqliteClient]:
    writer, observer = _client(tmp_path / "runs.db"), _client(tmp_path / "runs.db")
    with writer.connect(), observer.connect():
        pass
    return writer, observer


def _project(connection: sqlite3.Connection, repo_dir: str) -> int:
    return connection.execute("INSERT INTO projects (repo_dir, created_at) VALUES (?, ?)", (repo_dir, TS)).lastrowid


def _projects(connection: sqlite3.Connection) -> tuple[int, int]:
    found = (_project(connection, "/repo"), _project(connection, "/other-repo"))
    connection.commit()
    assert found == (P, Q)
    return found


def _save(
    checkpoints: DbCheckpoints,
    connection: sqlite3.Connection,
    run_id: str,
    card_id: str,
    *,
    reason: str,
    saved_at: datetime,
    workflow: str = "task",
    project_id: int = P,
    floor: TurnFloor | None = None,
) -> Checkpoint:
    checkpoint = checkpoints.insert_checkpoint(
        run_id,
        card_id,
        project_id=project_id,
        workflow=workflow,
        digest="d",
        reason=reason,
        agent={},
        saved_at=saved_at,
        floor=floor,
    )
    connection.commit()
    return checkpoint


def _count(connection: sqlite3.Connection, table: str) -> int:
    return connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def _seed_run(connection: sqlite3.Connection, run_id: str, status: str, *, project_id: int = P) -> None:
    connection.execute(
        "INSERT INTO runs (project_id, id, workflow, repo_dir, base_branch, branch_prefix, status, started_at, config,"
        " milestone_id) VALUES (?, ?, 'task', '/repo', 'main', 'unlit/', ?, NULL, '{}', NULL)",
        (project_id, run_id, status),
    )
    connection.commit()


def test_insert_checkpoint_numbers_rows_per_card_and_writes_a_floor_only_when_given(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    checkpoints = DbCheckpoints(writer)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        first = checkpoints.insert_checkpoint(
            RUN, "card-a", project_id=P, workflow="task", digest="d1", reason="turn", agent={"b": 1, "a": [2]}, saved_at=NOW
        )
        open_after = connection.in_transaction
        before = _count(seen, "checkpoints")
        second = checkpoints.insert_checkpoint(
            RUN,
            "card-a",
            project_id=P,
            workflow="task",
            digest="d1",
            reason="parked",
            agent={},
            saved_at=LATER,
            floor=FLOOR,
        )
        connection.commit()
        stored = seen.execute("SELECT agent FROM checkpoints WHERE seq = 0").fetchone()[0]
        floors = [
            tuple(row)
            for row in seen.execute("SELECT run_id, card_id, seq, phase, loop, source_run, floor FROM checkpoint_floors")
        ]
        latest = DbCheckpoints(observer).latest_checkpoint(RUN, "card-a")
    assert (first.seq, second.seq, first.floor, first.agent, open_after, before) == (
        0,
        1,
        None,
        {"a": [2], "b": 1},
        True,
        0,
    )
    assert (stored, floors, latest) == ('{"a": [2], "b": 1}', [(RUN, "card-a", 1, "spec", 1, "run-earlier", 3)], second)


def test_insert_checkpoint_returns_the_decoded_agent_not_the_callers_dict(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    agent = {"turns": [1, 2], "model": "m"}
    with store.connect() as connection:
        _projects(connection)
        saved = DbCheckpoints(store).insert_checkpoint(
            RUN, "card-a", project_id=P, workflow="task", digest="d", reason="turn", agent=agent, saved_at=NOW
        )
    equal, same = saved.agent == agent, saved.agent is agent
    agent["turns"].append(3)
    assert (equal, same, saved.agent) == (True, False, {"model": "m", "turns": [1, 2]})


def test_seq_counts_per_run_and_card(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    checkpoints = DbCheckpoints(store)
    with store.connect() as connection:
        _projects(connection)
        found = [
            _save(checkpoints, connection, run_id, card_id, reason="turn", saved_at=NOW).seq
            for run_id, card_id in ((RUN, "card-a"), (RUN, "card-a"), (RUN, "card-b"), (OTHER, "card-a"))
        ]
    assert found == [0, 1, 0, 0]


@pytest.mark.parametrize("reason, floor", [
    pytest.param("bogus", None, id="unknown-reason"),
    pytest.param("turn", TurnFloor("spec", 1, RUN, -1), id="negative-floor"),
])
def test_insert_checkpoint_leaves_a_refused_row_for_the_caller_to_roll_back(
    tmp_path: Path, reason: str, floor: TurnFloor | None
):
    writer, observer = _pair(tmp_path)
    checkpoints = DbCheckpoints(writer)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
            checkpoints.insert_checkpoint(
                RUN, "card-a", project_id=P, workflow="task", digest="d", reason=reason, agent={}, saved_at=NOW, floor=floor
            )
        open_after = connection.in_transaction
        connection.rollback()
        counts = [_count(on, table) for on in (connection, seen) for table in ("checkpoints", "checkpoint_floors")]
        next_seq = _save(checkpoints, connection, RUN, "card-a", reason="turn", saved_at=NOW).seq
    assert (open_after, counts, next_seq) == (True, [0, 0, 0, 0], 0)


def test_insert_checkpoint_refuses_a_project_with_no_row(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    with store.connect() as connection:
        _projects(connection)
        with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY constraint failed"):
            DbCheckpoints(store).insert_checkpoint(
                RUN, "card-a", project_id=999, workflow="task", digest="d", reason="turn", agent={}, saved_at=NOW
            )


def test_insert_checkpoint_writes_project_id_on_checkpoint_and_floor(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        _save(DbCheckpoints(writer), connection, RUN, "card-a", reason="turn", saved_at=NOW, project_id=Q, floor=FLOOR)
        found = [[row[0] for row in seen.execute(f"SELECT project_id FROM {table}")] for table in ("checkpoints", "checkpoint_floors")]
    assert found == [[Q], [Q]]


def test_a_write_outside_a_callers_block_leaves_no_row(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    checkpoints = DbCheckpoints(store)
    with store.connect() as connection:
        _projects(connection)
    saved = checkpoints.insert_checkpoint(
        RUN, "card-a", project_id=P, workflow="task", digest="d", reason="turn", agent={}, saved_at=NOW
    )
    assert (saved.seq, checkpoints.latest_checkpoint(RUN, "card-a")) == (0, None)


def test_checkpoint_readers(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    checkpoints = DbCheckpoints(store)
    with store.connect() as connection:
        _projects(connection)
        turn = _save(checkpoints, connection, RUN, "card-a", reason="turn", saved_at=NOW)
        escalated = _save(checkpoints, connection, RUN, "card-a", reason="escalated", saved_at=LATER)
        _save(checkpoints, connection, OTHER, "card-b", reason="done", saved_at=LATER)
        found = (
            checkpoints.latest_checkpoint(RUN, "card-a"),
            checkpoints.latest_turn_checkpoint(RUN, "card-a"),
            checkpoints.latest_open_checkpoint("card-a", "task"),
            checkpoints.latest_open_checkpoint("card-a", "other"),
            checkpoints.latest_open_checkpoint("card-b", "task"),
            checkpoints.checkpoint_cards(RUN),
            checkpoints.checkpoint_cards(OTHER),
            connection.in_transaction,
        )
    assert found == (escalated, turn, escalated, None, None, [("card-a", "task")], [("card-b", "task")], False)


def test_the_readers_return_none_or_nothing_for_an_unknown_card_or_run(tmp_path: Path):
    checkpoints = DbCheckpoints(_client(tmp_path / "runs.db"))
    found = (
        checkpoints.latest_checkpoint(RUN, "card-a"),
        checkpoints.latest_turn_checkpoint(RUN, "card-a"),
        checkpoints.latest_open_checkpoint("card-a", "task"),
        checkpoints.checkpoint_cards(RUN),
    )
    assert found == (None, None, None, [])


def test_latest_checkpoint_carries_its_floor(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    checkpoints = DbCheckpoints(store)
    with store.connect() as connection:
        _projects(connection)
        _save(checkpoints, connection, RUN, "card-a", reason="turn", saved_at=NOW)
        _save(checkpoints, connection, RUN, "card-a", reason="turn", saved_at=NOW, floor=FLOOR)
        _save(checkpoints, connection, RUN, "card-a", reason="parked", saved_at=NOW)
        latest = checkpoints.latest_checkpoint(RUN, "card-a")
        turn = checkpoints.latest_turn_checkpoint(RUN, "card-a")
    assert (latest.seq, latest.floor, turn.seq, turn.floor) == (2, None, 1, FLOOR)


def _save_all(checkpoints: DbCheckpoints, connection: sqlite3.Connection, rows: list[tuple[str, str, str, str]]) -> None:
    for run_id, card_id, workflow, reason in rows:
        _save(checkpoints, connection, run_id, card_id, reason=reason, saved_at=NOW, workflow=workflow)


def test_checkpoint_cards_lists_each_card_and_workflow_once_in_order(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    checkpoints = DbCheckpoints(store)
    rows = [
        (RUN, "card-b", "task", "turn"),
        (RUN, "card-a", "x", "turn"),
        (RUN, "card-a", "task", "turn"),
        (RUN, "card-a", "task", "turn"),
        (RUN, "card-a", "task", "done"),
        (OTHER, "card-c", "task", "turn"),
    ]
    with store.connect() as connection:
        _projects(connection)
        _save_all(checkpoints, connection, rows)
        found = checkpoints.checkpoint_cards(RUN)
    assert found == [("card-a", "task"), ("card-a", "x"), ("card-b", "task")]


def test_latest_open_checkpoint_is_none_once_the_cards_newest_row_is_done(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    checkpoints = DbCheckpoints(store)
    with store.connect() as connection:
        _projects(connection)
        _save(checkpoints, connection, RUN, "card-a", reason="turn", saved_at=NOW)
        _save(checkpoints, connection, OTHER, "card-a", reason="done", saved_at=LATER, workflow="other")
        found = checkpoints.latest_open_checkpoint("card-a", "task")
    assert found is None


@pytest.mark.parametrize("status", [
    pytest.param("canceled", id="canceled"),
    pytest.param("cancelled", id="cancelled"),
])
def test_latest_open_checkpoint_is_none_when_the_newest_row_is_in_a_canceled_run(tmp_path: Path, status: str):
    store = _client(tmp_path / "runs.db")
    checkpoints = DbCheckpoints(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_run(connection, RUN, "running")
        _seed_run(connection, OTHER, status)
        _save(checkpoints, connection, RUN, "card-a", reason="turn", saved_at=NOW)
        _save(checkpoints, connection, OTHER, "card-a", reason="turn", saved_at=LATER)
        found = checkpoints.latest_open_checkpoint("card-a", "task")
    assert found is None


@pytest.mark.parametrize("status", [
    pytest.param("canceled", id="canceled"),
    pytest.param("cancelled", id="cancelled"),
])
def test_latest_open_checkpoint_skips_rows_of_a_canceled_run(tmp_path: Path, status: str):
    store = _client(tmp_path / "runs.db")
    checkpoints = DbCheckpoints(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_run(connection, RUN, "running")
        _seed_run(connection, OTHER, status)
        _seed_run(connection, "run-c", "running")
        parked = _save(checkpoints, connection, RUN, "card-a", reason="parked", saved_at=NOW)
        _save(checkpoints, connection, OTHER, "card-a", reason="turn", saved_at=LATER)
        _save(checkpoints, connection, "run-c", "card-a", reason="turn", saved_at=LATER + timedelta(minutes=1), workflow="other")
        found = checkpoints.latest_open_checkpoint("card-a", "task")
    assert found == parked


def _two_runs_newest_later(checkpoints: DbCheckpoints, connection: sqlite3.Connection) -> Checkpoint:
    newest = _save(checkpoints, connection, RUN, "card-a", reason="turn", saved_at=LATER)
    _save(checkpoints, connection, OTHER, "card-a", reason="turn", saved_at=NOW)
    _save(checkpoints, connection, OTHER, "card-a", reason="turn", saved_at=NOW)
    return newest


def _one_run_same_time(checkpoints: DbCheckpoints, connection: sqlite3.Connection) -> Checkpoint:
    _save(checkpoints, connection, RUN, "card-a", reason="turn", saved_at=NOW)
    return _save(checkpoints, connection, RUN, "card-a", reason="turn", saved_at=NOW)


@pytest.mark.parametrize("seed, expected", [
    pytest.param(_two_runs_newest_later, (RUN, 0), id="saved-at-wins"),
    pytest.param(_one_run_same_time, (RUN, 1), id="seq-breaks-a-tie"),
])
def test_latest_open_checkpoint_orders_by_saved_at_then_seq(tmp_path: Path, seed, expected: tuple[str, int]):
    store = _client(tmp_path / "runs.db")
    checkpoints = DbCheckpoints(store)
    with store.connect() as connection:
        _projects(connection)
        newest = seed(checkpoints, connection)
        found = checkpoints.latest_open_checkpoint("card-a", "task")
    assert (found, (found.run_id, found.seq)) == (newest, expected)


def test_insert_checkpoint_refuses_an_agent_json_cannot_encode_and_writes_nothing(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    checkpoints = DbCheckpoints(store)
    with store.connect() as connection:
        _projects(connection)
        with pytest.raises(TypeError, match="not JSON serializable"):
            checkpoints.insert_checkpoint(
                RUN, "card-a", project_id=P, workflow="task", digest="d", reason="turn", agent={"at": NOW}, saved_at=NOW
            )
        open_after = connection.in_transaction
        next_seq = _save(checkpoints, connection, RUN, "card-a", reason="turn", saved_at=NOW).seq
    assert (open_after, next_seq) == (False, 0)


def test_a_saved_at_with_an_offset_and_a_nested_agent_read_back_as_saved(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    checkpoints = DbCheckpoints(store)
    saved_at = datetime(2026, 10, 7, 14, 0, tzinfo=timezone(timedelta(hours=2)))
    agent = {"note": "café ✓", "turns": [{"n": 1, "ok": True, "cost": 0.5, "tag": None}]}
    with store.connect() as connection:
        _projects(connection)
        checkpoints.insert_checkpoint(
            RUN, "card-a", project_id=P, workflow="task", digest="d", reason="turn", agent=agent, saved_at=saved_at
        )
        connection.commit()
        found = checkpoints.latest_checkpoint(RUN, "card-a")
    assert (found.saved_at, found.saved_at.utcoffset(), found.agent) == (saved_at, timedelta(hours=2), agent)
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/adapters/test_db_checkpoints.py`
Expected: 1 error during collection, `ModuleNotFoundError: No module named 'unlit.modules.runstore.adapters.db_checkpoints'`.

- [ ] **Step 4: Write `DbCheckpoints`**

Create `unlit/modules/runstore/adapters/db_checkpoints.py`:

```python
import json
import sqlite3
from datetime import datetime

from unlit.infra.sql.client import SqliteClient
from unlit.kernel.logic.canceled import CANCELED, LEGACY_CANCELED, is_canceled
from unlit.kernel.logic.iso import iso
from unlit.modules.runstore.domain.checkpoint_row import Checkpoint, TurnFloor

_CHECKPOINT_SELECT = (
    "SELECT c.*, f.phase AS floor_phase, f.loop AS floor_loop, f.source_run AS floor_source_run, f.floor AS floor_floor"
    " FROM checkpoints c LEFT JOIN checkpoint_floors f ON f.run_id = c.run_id AND f.card_id = c.card_id AND f.seq = c.seq"
)
"""Every checkpoint reader's select: the row plus its floor, if it has one."""


class DbCheckpoints:
    """The `checkpoints` and `checkpoint_floors` rows of the run database: each saved turn of a subtask's agent, and the
    turn identity saved beside it.

    Every method works on the calling thread's connection, so inside a caller's `connect()` block it joins that
    transaction; none commits, rolls back or begins one. Called outside a caller's block, a write is rolled back when the
    block the call opens ends.
    """

    def __init__(self, store: SqliteClient) -> None:
        self._store = store

    def insert_checkpoint(
        self,
        run_id: str,
        card_id: str,
        *,
        project_id: int,
        workflow: str,
        digest: str,
        reason: str,
        agent: dict,
        saved_at: datetime,
        floor: TurnFloor | None = None,
    ) -> Checkpoint:
        """Insert the next checkpoint of `card_id` under `run_id`, and its floor if given, and return it.

        `seq` is 0 for the card's first row in the run and one past the highest after that, read on the same connection.
        Both rows carry `project_id`. Does not commit or roll back: an unknown `reason` or a negative floor raises
        `sqlite3.IntegrityError` from the table's `CHECK`, and the caller discards the transaction. `agent` in the result
        is the decoded JSON of the stored text.
        """
        text = json.dumps(agent, sort_keys=True)
        with self._store.connect() as connection:
            highest = connection.execute(
                "SELECT MAX(seq) FROM checkpoints WHERE run_id = ? AND card_id = ?", (run_id, card_id)
            ).fetchone()[0]
            seq = 0 if highest is None else highest + 1
            connection.execute(
                "INSERT INTO checkpoints (project_id, run_id, card_id, seq, workflow, digest, reason, agent, saved_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (project_id, run_id, card_id, seq, workflow, digest, reason, text, iso(saved_at)),
            )
            if floor is not None:
                connection.execute(
                    "INSERT INTO checkpoint_floors (project_id, run_id, card_id, seq, phase, loop, source_run, floor)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (project_id, run_id, card_id, seq, floor.phase, floor.loop, floor.source_run, floor.floor),
                )
        return Checkpoint(
            run_id=run_id,
            card_id=card_id,
            seq=seq,
            workflow=workflow,
            digest=digest,
            reason=reason,
            agent=json.loads(text),
            saved_at=saved_at,
            floor=floor,
        )

    def latest_checkpoint(self, run_id: str, card_id: str) -> Checkpoint | None:
        """The highest-`seq` checkpoint of `card_id` in `run_id`, any reason, or `None`. Read-only."""
        return self._latest(run_id, card_id, "")

    def latest_turn_checkpoint(self, run_id: str, card_id: str) -> Checkpoint | None:
        """The highest-`seq` `turn` checkpoint of `card_id` in `run_id`, or `None`. Read-only."""
        return self._latest(run_id, card_id, " AND c.reason = 'turn'")

    def latest_open_checkpoint(self, card_id: str, workflow: str) -> Checkpoint | None:
        """The newest open checkpoint of `card_id` for `workflow`, across every run, or `None`. Read-only.

        The card's newest row in any run and any workflow decides first: if it is `done`, or it belongs to a run canceled
        in either spelling, the card is closed and this returns `None`. Otherwise it is the newest
        `turn`/`parked`/`escalated` row of `workflow` that does not belong to a run canceled in either spelling, or
        `None`. "Newest" is the latest `saved_at`, then the highest `seq`; a checkpoint whose run has no `runs` row is
        not canceled.
        """
        with self._store.connect() as connection:
            newest = connection.execute(
                "SELECT c.reason, r.status FROM checkpoints c LEFT JOIN runs r ON r.id = c.run_id"
                " WHERE c.card_id = ? ORDER BY c.saved_at DESC, c.seq DESC LIMIT 1",
                (card_id,),
            ).fetchone()
            if newest is None or newest["reason"] == "done" or is_canceled(newest["status"]):
                return None
            row = connection.execute(
                _CHECKPOINT_SELECT + " WHERE c.card_id = ? AND c.workflow = ? AND c.reason IN ('turn', 'parked', 'escalated')"
                " AND c.run_id NOT IN (SELECT id FROM runs WHERE status IN (?, ?))"
                " ORDER BY c.saved_at DESC, c.seq DESC LIMIT 1",
                (card_id, workflow, CANCELED, LEGACY_CANCELED),
            ).fetchone()
        return None if row is None else _checkpoint_from_row(row)

    def checkpoint_cards(self, run_id: str) -> list[tuple[str, str]]:
        """Every distinct `(card_id, workflow)` with a checkpoint row under `run_id`, any `reason` (`done` included),
        ordered by `card_id`, then `workflow`. Read-only."""
        with self._store.connect() as connection:
            rows = connection.execute(
                "SELECT DISTINCT card_id, workflow FROM checkpoints WHERE run_id = ? ORDER BY card_id, workflow", (run_id,)
            ).fetchall()
        return [(row["card_id"], row["workflow"]) for row in rows]

    def _latest(self, run_id: str, card_id: str, narrowing: str) -> Checkpoint | None:
        with self._store.connect() as connection:
            row = connection.execute(
                _CHECKPOINT_SELECT + " WHERE c.run_id = ? AND c.card_id = ?" + narrowing + " ORDER BY c.seq DESC LIMIT 1",
                (run_id, card_id),
            ).fetchone()
        return None if row is None else _checkpoint_from_row(row)


def _checkpoint_from_row(row: sqlite3.Row) -> Checkpoint:
    floor = None
    if row["floor_phase"] is not None:
        floor = TurnFloor(
            phase=row["floor_phase"], loop=row["floor_loop"], source_run=row["floor_source_run"], floor=row["floor_floor"]
        )
    return Checkpoint(
        run_id=row["run_id"],
        card_id=row["card_id"],
        seq=row["seq"],
        workflow=row["workflow"],
        digest=row["digest"],
        reason=row["reason"],
        agent=json.loads(row["agent"]),
        saved_at=datetime.fromisoformat(row["saved_at"]),
        floor=floor,
    )
```

Notes for the implementer: `json.dumps` runs before `connect()`, so an unencodable `agent` opens no transaction
(Review Focus 1). `_latest` is the shared body of the two `latest_*` methods (Calls flagged by the plan, 2). The
`NOT IN (SELECT id FROM runs ...)` filter and the `LEFT JOIN runs` make a checkpoint whose run has no `runs` row count
as not canceled. Do not add `commit()`, `rollback()` or `BEGIN` anywhere.

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/adapters/test_db_checkpoints.py`
Expected: `21 passed` (17 functions; four of them carry two rows each).

- [ ] **Step 6: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: every test passes, `All checks passed!`, `OK: no violations` with no `strict:` finding. If `no-duplicates`
or a `weak` finding names a `DbCheckpoints` method, follow its `fix:` line, behaviour unchanged (neither fired while
planning).

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runstore/adapters/db_checkpoints.py tests/modules/runstore/adapters/test_db_checkpoints.py
git commit -m "runstore: DbCheckpoints, the checkpoint and floor rows over SqliteClient (2e6e336b)"
```

---

### Task 3: `DbOutbox`, the comment outbox rows over `SqliteClient`

**Files:**
- Create: `unlit/modules/runstore/adapters/db_outbox.py`
- Test: `tests/modules/runstore/adapters/test_db_outbox.py`

**Interfaces:**
- Consumes: `COMMENT_ATTEMPTS`, `CommentRow` (Task 1); `SqliteClient`, `Migration`; `SCHEMA`; `iso`.
- Produces (no later task imports it; the later card that first uses it adds a port):
  - `DbOutbox(store: SqliteClient)`
  - `.enqueue_comment(*, project_id: int, run_id: str, card_id: str, key: str, body: str, now: datetime) -> bool`
  - `.pending_comments(run_id: str | None = None, card_ids: Iterable[str] | None = None) -> list[CommentRow]`
  - `.mark_comment_posted(key: str, comment_id: str, now: datetime, *, project_id: int) -> None`
  - `.record_comment_failure(key: str, *, project_id: int) -> int`

The test helpers `_client`, `_pair`, `_project`, `_projects` are copied from Task 2's file, as `test_db_leases.py` has
them per file. `_enqueue` asserts the call returned `True`, body `f"body {key}"`, then commits. `_state` reads
`(state, comment_id, failed_attempts, posted_at)` by key; `_comment` reads `(body, state, comment_id,
failed_attempts)` by `(project_id, key)` or `None`; `_failures` records `times` failures of a key in project `P`.
Test numbers below are the spec's T4 numbers.

- [ ] **Step 1: Check the placement**

Run: `uv run xarch where unlit/modules/runstore/adapters/db_outbox.py`
Expected: `part: adapters/ in module 'runstore'`, `tested by: unit tier: tests/modules/runstore/adapters/test_db_outbox.py`.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/runstore/adapters/test_db_outbox.py` (spec T4 20-33 in order, then Review Focus 4-5):

```python
import sqlite3
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import cast

import pytest

from unlit.infra.sql.client import Migration, SqliteClient
from unlit.modules.runstore.adapters.db_outbox import DbOutbox
from unlit.modules.runstore.adapters.runs_database import SCHEMA
from unlit.modules.runstore.domain.comment_row import COMMENT_ATTEMPTS, CommentRow

TS = "2026-10-07T12:00:00+00:00"

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

LATER = NOW + timedelta(minutes=1)

RUN, OTHER = "run-a", "run-b"

P, Q = 1, 2


def _client(path: Path) -> SqliteClient:
    return SqliteClient(path, (Migration(1, SCHEMA),))


def _pair(tmp_path: Path) -> tuple[SqliteClient, SqliteClient]:
    writer, observer = _client(tmp_path / "runs.db"), _client(tmp_path / "runs.db")
    with writer.connect(), observer.connect():
        pass
    return writer, observer


def _project(connection: sqlite3.Connection, repo_dir: str) -> int:
    return connection.execute("INSERT INTO projects (repo_dir, created_at) VALUES (?, ?)", (repo_dir, TS)).lastrowid


def _projects(connection: sqlite3.Connection) -> tuple[int, int]:
    found = (_project(connection, "/repo"), _project(connection, "/other-repo"))
    connection.commit()
    assert found == (P, Q)
    return found


def _enqueue(
    outbox: DbOutbox,
    connection: sqlite3.Connection,
    key: str,
    *,
    project_id: int = P,
    run_id: str = RUN,
    card_id: str = "card-a",
    now: datetime = NOW,
) -> None:
    assert outbox.enqueue_comment(project_id=project_id, run_id=run_id, card_id=card_id, key=key, body=f"body {key}", now=now)
    connection.commit()


def _count(connection: sqlite3.Connection) -> int:
    return connection.execute("SELECT COUNT(*) FROM board_comments").fetchone()[0]


def _state(connection: sqlite3.Connection, key: str) -> tuple:
    row = connection.execute(
        "SELECT state, comment_id, failed_attempts, posted_at FROM board_comments WHERE key = ?", (key,)
    ).fetchone()
    return tuple(row)


def _comment(connection: sqlite3.Connection, project_id: int, key: str) -> tuple | None:
    row = connection.execute(
        "SELECT body, state, comment_id, failed_attempts FROM board_comments WHERE project_id = ? AND key = ?",
        (project_id, key),
    ).fetchone()
    return None if row is None else tuple(row)


def _failures(outbox: DbOutbox, key: str, times: int) -> list[int]:
    return [outbox.record_comment_failure(key, project_id=P) for _ in range(times)]


def test_enqueue_comment_queues_a_key_once_without_committing(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    outbox, theirs = DbOutbox(writer), DbOutbox(observer)
    with writer.connect() as connection, observer.connect():
        _projects(connection)
        first = outbox.enqueue_comment(project_id=P, run_id=RUN, card_id="card-a", key="k1", body="first", now=NOW)
        open_after = connection.in_transaction
        before = theirs.pending_comments()
        connection.commit()
        second = outbox.enqueue_comment(project_id=P, run_id=RUN, card_id="card-a", key="k1", body="second", now=LATER)
        connection.commit()
        after = theirs.pending_comments()
    assert (first, open_after, before, second, after) == (
        True,
        True,
        [],
        False,
        [CommentRow(RUN, "card-a", "k1", "first", "pending", None, 0)],
    )


def test_enqueue_comment_with_no_body_raises_and_leaves_nothing_once_rolled_back(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        with pytest.raises(sqlite3.IntegrityError, match="NOT NULL constraint failed"):
            DbOutbox(writer).enqueue_comment(
                project_id=P, run_id=RUN, card_id="card-a", key="k1", body=cast(str, None), now=NOW
            )
        connection.rollback()
        counts = (_count(connection), _count(seen))
    assert counts == (0, 0)


def test_enqueue_comment_refuses_a_project_with_no_row(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    with store.connect() as connection:
        _projects(connection)
        with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY constraint failed"):
            DbOutbox(store).enqueue_comment(project_id=999, run_id=RUN, card_id="card-a", key="k1", body="b", now=NOW)


@pytest.mark.parametrize("filters, expected", [
    pytest.param({}, ["k3", "k1", "k2"], id="no-filter"),
    pytest.param({"run_id": RUN}, ["k3", "k1"], id="by-run"),
    pytest.param({"card_ids": ["card-b"]}, ["k2"], id="by-card"),
    pytest.param({"run_id": RUN, "card_ids": iter(["card-b"])}, [], id="both-anded"),
    pytest.param({"card_ids": []}, [], id="no-cards"),
])
def test_pending_comments_filters_and_orders(tmp_path: Path, filters: dict, expected: list[str]):
    store = _client(tmp_path / "runs.db")
    outbox = DbOutbox(store)
    with store.connect() as connection:
        _projects(connection)
        _enqueue(outbox, connection, "k1", now=NOW)
        _enqueue(outbox, connection, "k2", run_id=OTHER, card_id="card-b", now=NOW)
        _enqueue(outbox, connection, "k3", now=NOW - timedelta(minutes=1))
        _enqueue(outbox, connection, "k4", now=NOW - timedelta(minutes=2))
        outbox.mark_comment_posted("k4", "c-4", NOW, project_id=P)
        connection.commit()
        keys = [row.key for row in outbox.pending_comments(**filters)]
        open_after = connection.in_transaction
    assert (keys, open_after) == (expected, False)


def test_pending_comments_with_no_card_ids_never_opens_the_database(tmp_path: Path):
    outbox = DbOutbox(_client(tmp_path / "absent" / "runs.db"))
    found = outbox.pending_comments(card_ids=[])
    assert (found, (tmp_path / "absent").exists()) == ([], False)


def test_pending_comments_reads_a_one_shot_card_iterator_once(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    outbox = DbOutbox(store)
    with store.connect() as connection:
        _projects(connection)
        _enqueue(outbox, connection, "k1")
        _enqueue(outbox, connection, "k2", card_id="card-b")
        found = [row.key for row in outbox.pending_comments(card_ids=(card for card in ["card-a"]))]
    assert found == ["k1"]


def test_mark_comment_posted_records_the_board_id_without_committing(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    outbox = DbOutbox(writer)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        _enqueue(outbox, connection, "k1")
        outbox.mark_comment_posted("k1", "c-9", LATER, project_id=P)
        outbox.mark_comment_posted("nope", "c-0", LATER, project_id=P)
        open_after = connection.in_transaction
        before = _state(seen, "k1")
        connection.commit()
        after = (_state(seen, "k1"), _count(seen))
    assert (open_after, before, after) == (
        True,
        ("pending", None, 0, None),
        (("posted", "c-9", 0, LATER.isoformat()), 1),
    )


def test_record_comment_failure_counts_abandons_at_the_cap_and_keeps_posted_rows(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    outbox = DbOutbox(writer)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        _enqueue(outbox, connection, "k1")
        _enqueue(outbox, connection, "k2")
        outbox.mark_comment_posted("k2", "c-2", NOW, project_id=P)
        connection.commit()
        first = outbox.record_comment_failure("k1", project_id=P)
        open_after = connection.in_transaction
        before = _state(seen, "k1")[2]
        connection.commit()
        counts = _failures(outbox, "k1", COMMENT_ATTEMPTS - 1)
        posted = _failures(outbox, "k2", COMMENT_ATTEMPTS)
        connection.commit()
        unknown = outbox.record_comment_failure("nope", project_id=P)
        states = (_state(seen, "k1")[0::2], _state(seen, "k2")[0])
        pending = [row.key for row in outbox.pending_comments()]
    assert (first, open_after, before, counts, posted, unknown, states, pending) == (
        1,
        True,
        0,
        [2, 3],
        [1, 2, 3],
        0,
        (("abandoned", 3), "posted"),
        [],
    )


def test_record_comment_failure_on_an_abandoned_row_counts_on_and_it_stays_abandoned(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    outbox = DbOutbox(store)
    with store.connect() as connection:
        _projects(connection)
        _enqueue(outbox, connection, "k1")
        _failures(outbox, "k1", COMMENT_ATTEMPTS)
        fourth = outbox.record_comment_failure("k1", project_id=P)
        state = _state(connection, "k1")
    assert (fourth, state[0], state[2]) == (4, "abandoned", 4)


def test_mark_comment_posted_posts_an_abandoned_row(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    outbox = DbOutbox(store)
    with store.connect() as connection:
        _projects(connection)
        _enqueue(outbox, connection, "k1")
        _failures(outbox, "k1", COMMENT_ATTEMPTS)
        outbox.mark_comment_posted("k1", "c-1", LATER, project_id=P)
        state = _state(connection, "k1")
    assert state == ("posted", "c-1", 3, LATER.isoformat())


def test_a_write_outside_a_callers_block_leaves_no_row(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    outbox = DbOutbox(store)
    with store.connect() as connection:
        _projects(connection)
    queued = outbox.enqueue_comment(project_id=P, run_id=RUN, card_id="card-a", key="k1", body="b", now=NOW)
    assert (queued, outbox.pending_comments()) == (True, [])


def test_the_same_comment_key_in_two_projects_queues_twice(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    outbox = DbOutbox(writer)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        queued = [
            outbox.enqueue_comment(project_id=project_id, run_id=run_id, card_id="card-a", key="c", body=body, now=now)
            for project_id, run_id, body, now in ((P, RUN, "for A", NOW), (Q, OTHER, "for B", NOW), (P, RUN, "again", LATER))
        ]
        connection.commit()
        found = (_comment(seen, P, "c"), _comment(seen, Q, "c"))
    assert (queued, found) == ([True, True, False], (("for A", "pending", None, 0), ("for B", "pending", None, 0)))


def test_mark_posted_and_record_failure_touch_only_their_project(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    outbox = DbOutbox(writer)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        _enqueue(outbox, connection, "c", project_id=P, run_id=RUN)
        _enqueue(outbox, connection, "c", project_id=Q, run_id=OTHER)
        outbox.mark_comment_posted("c", "c-1", LATER, project_id=P)
        failures = outbox.record_comment_failure("c", project_id=Q)
        connection.commit()
        found = (_comment(seen, P, "c"), _comment(seen, Q, "c"))
    assert (failures, found) == (1, (("body c", "posted", "c-1", 0), ("body c", "pending", None, 1)))


def test_a_key_only_another_project_has_is_unknown_to_this_one(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    outbox = DbOutbox(writer)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        _enqueue(outbox, connection, "c", project_id=Q, run_id=OTHER)
        outbox.mark_comment_posted("c", "c-1", LATER, project_id=P)
        failures = outbox.record_comment_failure("c", project_id=P)
        connection.commit()
        found = (_comment(seen, Q, "c"), _comment(seen, P, "c"))
    assert (failures, found) == (0, (("body c", "pending", None, 0), None))


def test_enqueuing_a_posted_key_again_leaves_it_posted(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    outbox = DbOutbox(store)
    with store.connect() as connection:
        _projects(connection)
        _enqueue(outbox, connection, "k1")
        outbox.mark_comment_posted("k1", "c-1", LATER, project_id=P)
        again = outbox.enqueue_comment(project_id=P, run_id=RUN, card_id="card-a", key="k1", body="replayed", now=LATER)
        found = (_comment(connection, P, "k1"), outbox.pending_comments())
    assert (again, found) == (False, (("body k1", "posted", "c-1", 0), []))


def test_pending_comments_lists_a_row_once_when_its_card_is_named_twice(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    outbox = DbOutbox(store)
    with store.connect() as connection:
        _projects(connection)
        _enqueue(outbox, connection, "k1")
        found = [row.key for row in outbox.pending_comments(card_ids=["card-a", "card-a"])]
    assert found == ["k1"]
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/adapters/test_db_outbox.py`
Expected: 1 error during collection, `ModuleNotFoundError: No module named 'unlit.modules.runstore.adapters.db_outbox'`.

- [ ] **Step 4: Write `DbOutbox`**

Create `unlit/modules/runstore/adapters/db_outbox.py`:

```python
import sqlite3
from collections.abc import Iterable
from datetime import datetime

from unlit.infra.sql.client import SqliteClient
from unlit.kernel.logic.iso import iso
from unlit.modules.runstore.domain.comment_row import COMMENT_ATTEMPTS, CommentRow


class DbOutbox:
    """The `board_comments` rows of the run database: the outcome comments queued for the board, keyed by
    `(project_id, key)`.

    Every method works on the calling thread's connection, so inside a caller's `connect()` block it joins that
    transaction; none commits, rolls back or begins one. Called outside a caller's block, a write is rolled back when the
    block the call opens ends.
    """

    def __init__(self, store: SqliteClient) -> None:
        self._store = store

    def enqueue_comment(self, *, project_id: int, run_id: str, card_id: str, key: str, body: str, now: datetime) -> bool:
        """Queue `body` for `card_id` under `(project_id, key)`, once.

        `True` when a `pending` row was inserted; `False` when that pair already had a row, which is left exactly as it
        was. The same `key` in another project is a separate row. Only the key collision is ignored: a NULL body or any
        other refused value raises `sqlite3.IntegrityError` for the caller to roll back.
        """
        with self._store.connect() as connection:
            cursor = connection.execute(
                "INSERT INTO board_comments (project_id, run_id, card_id, key, body, state, comment_id, failed_attempts,"
                " created_at, posted_at) VALUES (?, ?, ?, ?, ?, 'pending', NULL, 0, ?, NULL)"
                " ON CONFLICT(project_id, key) DO NOTHING",
                (project_id, run_id, card_id, key, body, iso(now)),
            )
        return cursor.rowcount == 1

    def pending_comments(self, run_id: str | None = None, card_ids: Iterable[str] | None = None) -> list[CommentRow]:
        """Every `pending` row, oldest `created_at` first, then insertion order. Read-only.

        Each given filter narrows the result and they are ANDed; with neither, every pending row of every run and project
        is returned. `card_ids` is read once; an empty `card_ids` matches nothing and opens no connection.
        """
        clauses = ["state = 'pending'"]
        params: list[str] = []
        if run_id is not None:
            clauses.append("run_id = ?")
            params.append(run_id)
        if card_ids is not None:
            cards = list(card_ids)
            if not cards:
                return []
            clauses.append(f"card_id IN ({', '.join('?' for _ in cards)})")
            params.extend(cards)
        with self._store.connect() as connection:
            rows = connection.execute(
                "SELECT * FROM board_comments WHERE " + " AND ".join(clauses) + " ORDER BY created_at, rowid", params
            ).fetchall()
        return [_comment_from_row(row) for row in rows]

    def mark_comment_posted(self, key: str, comment_id: str, now: datetime, *, project_id: int) -> None:
        """Record that `(project_id, key)`'s body is on the board as `comment_id`, posted at `now`, whatever the row's
        state; an unknown pair changes nothing, and the same key in another project is untouched."""
        with self._store.connect() as connection:
            connection.execute(
                "UPDATE board_comments SET state = 'posted', comment_id = ?, posted_at = ? WHERE project_id = ? AND key = ?",
                (comment_id, iso(now), project_id, key),
            )

    def record_comment_failure(self, key: str, *, project_id: int) -> int:
        """Count one failed post of `(project_id, key)` and return the new `failed_attempts`.

        A `pending` row reaching `COMMENT_ATTEMPTS` becomes `abandoned`; a row already `posted` or `abandoned` keeps its
        state and still counts. An unknown pair changes nothing and gives 0; the same key in another project is
        untouched.
        """
        with self._store.connect() as connection:
            connection.execute(
                "UPDATE board_comments SET failed_attempts = failed_attempts + 1,"
                " state = CASE WHEN state = 'pending' AND failed_attempts + 1 >= ? THEN 'abandoned' ELSE state END"
                " WHERE project_id = ? AND key = ?",
                (COMMENT_ATTEMPTS, project_id, key),
            )
            row = connection.execute(
                "SELECT failed_attempts FROM board_comments WHERE project_id = ? AND key = ?", (project_id, key)
            ).fetchone()
        return 0 if row is None else row["failed_attempts"]


def _comment_from_row(row: sqlite3.Row) -> CommentRow:
    return CommentRow(
        run_id=row["run_id"],
        card_id=row["card_id"],
        key=row["key"],
        body=row["body"],
        state=row["state"],
        comment_id=row["comment_id"],
        failed_attempts=row["failed_attempts"],
    )
```

Notes for the implementer: in `pending_comments` the filters, and the early `return []` for an empty `card_ids`, come
before `self._store.connect()`; moving `connect()` up makes `test_pending_comments_with_no_card_ids_never_opens_the_database`
fail (the client creates the folder on first connect). `record_comment_failure` reads the new count on the same
connection, so it sees its own uncommitted update.

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/adapters/test_db_outbox.py`
Expected: `20 passed` (16 functions; one table of five rows).

- [ ] **Step 6: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: every test passes, `All checks passed!`, `OK: no violations` with no `strict:` finding. If the duplicate
guard flags the copied test helpers across test files, follow its `fix:` line and say in the commit body what it was
(it did not fire while planning).

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runstore/adapters/db_outbox.py tests/modules/runstore/adapters/test_db_outbox.py
git commit -m "runstore: DbOutbox, the board-comment outbox rows over SqliteClient (2e6e336b)"
```

---

### Task 4: The test maps

**Files:**
- Create: `docs/project/engine-test-map/test_checkpoints.md`
- Create: `docs/project/engine-test-map/test_outbox.md`
- Modify: `docs/project/engine-test-map/test_db.md:30-32` (Finding 10)
- Modify: `docs/project/engine-test-map/README.md:230` (table), `:275-276` (item 19), `:343` (new blocks), `:355`,
  `:366-367`, `:375` (*Not yet brought over*)

**Interfaces:**
- Consumes: the test names of Tasks 1-3, exactly as written there.
- Produces: nothing code reads.

- [ ] **Step 1: Recount the tests**

Run: `grep -c "^def test_" tests/modules/runstore/domain/test_checkpoint_row.py tests/modules/runstore/adapters/test_db_checkpoints.py tests/modules/runstore/domain/test_comment_row.py tests/modules/runstore/adapters/test_db_outbox.py`
Expected: `2`, `17`, `2`, `16`. Checkpoints: 4 `am` tests mapped to `T` (4 functions), 15 added (`D` 2 + `T` 13).
Outbox: 9 `am` tests mapped to `T` (9 functions), 9 added (`D` 2 + `T` 7). If a count differs, recount the tables
below from the finished files before writing them.

- [ ] **Step 2: Write `test_checkpoints.md`**

Create `docs/project/engine-test-map/test_checkpoints.md`:

````markdown
# Test map: `am` `tests/store/test_checkpoints.py`

Source: `am` at `74cc2a0`, `tests/store/test_checkpoints.py`. Card `2e6e336b`.

## Findings

1. No production code uses `DbCheckpoints` yet: in `am` its callers are `store/writer.py` and the runtime, which come
   with later cards. It has no port; the card that first uses it adds one. None, by design.
2. `DbCheckpoints` takes the `SqliteClient`, not a connection, because an adapter must import an `infra/` client. It
   works on the calling thread's connection and joins the caller's transaction, as `DbLeases` does. Alone, a write is
   rolled back when the block it opens ends (`T::test_a_write_outside_a_callers_block_leaves_no_row`). Flagged for the
   maintainer.
3. `SqliteClient` enforces `project_id REFERENCES projects(id)` on `checkpoints` and `checkpoint_floors`; `am` never
   did. A checkpoint naming no `projects` row is refused (`T::test_insert_checkpoint_refuses_a_project_with_no_row`);
   `am` stored it. Flagged for the maintainer.
4. `am:278`'s comparison with `Store.latest_checkpoint`, `latest_turn_checkpoint`, `latest_open_checkpoint` and
   `checkpoint_cards` is not proved: `Store` is not brought over. The card that brings over `store/writer.py`.
5. `latest_open_checkpoint`'s two canceled checks (the newest row's run, and the `NOT IN` filter), in both spellings,
   had no `am` test in this file (`am` never seeded `runs`); they are added
   (`T::test_latest_open_checkpoint_is_none_when_the_newest_row_is_in_a_canceled_run`,
   `T::test_latest_open_checkpoint_skips_rows_of_a_canceled_run`). None.
6. Five source-scan tests are left; `xarch check --strict` holds what they held. None, by design.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `TurnFloor`, `Checkpoint` | `unlit/modules/runstore/domain/checkpoint_row.py` |
| `_checkpoint_from_row`, `_CHECKPOINT_SELECT` | private to `unlit/modules/runstore/adapters/db_checkpoints.py` |
| `insert_checkpoint`, `latest_checkpoint`, `latest_turn_checkpoint`, `latest_open_checkpoint`, `checkpoint_cards` | methods of `DbCheckpoints(store)` in `unlit/modules/runstore/adapters/db_checkpoints.py` (Finding 2) |
| `store_db.iso` | `iso` in `unlit/kernel/logic/iso.py` |
| `models.is_canceled`, `models.CANCELED`, `models.LEGACY_CANCELED` | `unlit/kernel/logic/canceled.py` |
| the `checkpoints`, `checkpoint_floors` DDL of `store/db.py` | `unlit/infra/sql/tables/checkpoints.py`, `checkpoint_floors.py` (card 03.2.1.2) |
| the `conns` fixture | two `SqliteClient`s on one file with `Migration(1, SCHEMA)` (`_client`, `_pair` in `T`) |
| the `project_id` fixture | `_projects(connection)`: `/repo` and `/other-repo`, ids `P` and `Q` in `T` |
| `_save`, `_count` | test-local helpers of `T` |
| `_REPO`, `_NEW_TEST_FILES`, `_PUBLIC_CHECKPOINT_NAMES`, `_CHECKPOINT_NAMES`, the scan helpers, `_THROUGH_THE_PACKAGE` | left with their tests |

## Tests

`D` is `tests/modules/runstore/domain/test_checkpoint_row.py`, `T` is
`tests/modules/runstore/adapters/test_db_checkpoints.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_checkpoints_is_a_leaf_module_of_the_store_package:52` | left | | a source scan of `am`'s package; `unlit` has no `store` package, and `xarch check --strict` holds placement (Finding 6) |
| `test_the_store_package_does_not_re_export_checkpoint_names:59` | left | | a source scan of `am`'s package `__init__`; `unlit` has no `store` package (Finding 6) |
| `test_checkpoints_imports_only_the_stdlib_models_and_store_db:93` | left | | a source scan; `xarch check --strict` holds each part's imports and libraries (Finding 6) |
| `test_checkpoints_never_commits_or_opens_a_transaction:120` | left | | a source scan; that no method commits is proved by the `in_transaction` and observer assertions of `T::test_insert_checkpoint_numbers_rows_per_card_and_writes_a_floor_only_when_given`, `T::test_insert_checkpoint_leaves_a_refused_row_for_the_caller_to_roll_back`, `T::test_checkpoint_readers` and by `T::test_a_write_outside_a_callers_block_leaves_no_row` (Finding 6) |
| `test_no_caller_reaches_a_checkpoints_name_through_the_store_package:144` | left | | a source scan of `am`'s callers; `unlit` has no `store` package (Finding 6) |
| `test_insert_checkpoint_numbers_rows_per_card_and_writes_a_floor_only_when_given:191` | reshaped | `T::test_insert_checkpoint_numbers_rows_per_card_and_writes_a_floor_only_when_given` | the observer is a second `SqliteClient` on the file; the writer runs inside one `connect()` block |
| `test_insert_checkpoint_leaves_a_refused_row_for_the_caller_to_roll_back:239` | reshaped | `T::test_insert_checkpoint_leaves_a_refused_row_for_the_caller_to_roll_back` | rows `unknown-reason`, `negative-floor`; the message is matched (`CHECK constraint failed`); `am`'s comment on the floor's refusal is the `negative-floor` row's `in_transaction` assertion |
| `test_checkpoint_readers_match_the_store_methods:278` | reshaped | `T::test_checkpoint_readers` | the `Store.*` half is left (Finding 4) |
| `test_insert_checkpoint_writes_project_id_on_checkpoint_and_floor:302` | moved | `T::test_insert_checkpoint_writes_project_id_on_checkpoint_and_floor` | written under the second project, `Q`, so a hard-coded 1 would fail |

## Added

- `D::test_the_values_are_frozen`: rows `turn-floor`, `checkpoint`; assigning the first field raises
  `FrozenInstanceError`.
- `D::test_a_checkpoint_has_no_floor_unless_given_and_equal_fields_are_equal`.
- `T::test_insert_checkpoint_returns_the_decoded_agent_not_the_callers_dict`.
- `T::test_seq_counts_per_run_and_card`.
- `T::test_insert_checkpoint_refuses_a_project_with_no_row`: Finding 3.
- `T::test_a_write_outside_a_callers_block_leaves_no_row`: alone, a write is rolled back (Finding 2).
- `T::test_the_readers_return_none_or_nothing_for_an_unknown_card_or_run`.
- `T::test_latest_checkpoint_carries_its_floor`.
- `T::test_checkpoint_cards_lists_each_card_and_workflow_once_in_order`.
- `T::test_latest_open_checkpoint_is_none_once_the_cards_newest_row_is_done`: the newest row decides across runs and
  workflows.
- `T::test_latest_open_checkpoint_is_none_when_the_newest_row_is_in_a_canceled_run`: rows `canceled`, `cancelled`
  (Finding 5).
- `T::test_latest_open_checkpoint_skips_rows_of_a_canceled_run`: rows `canceled`, `cancelled` (Finding 5).
- `T::test_latest_open_checkpoint_orders_by_saved_at_then_seq`: rows `saved-at-wins`, `seq-breaks-a-tie`.
- `T::test_insert_checkpoint_refuses_an_agent_json_cannot_encode_and_writes_nothing`: `TypeError` before any SQL.
- `T::test_a_saved_at_with_an_offset_and_a_nested_agent_read_back_as_saved`.
````

- [ ] **Step 3: Write `test_outbox.md`**

Create `docs/project/engine-test-map/test_outbox.md`:

````markdown
# Test map: `am` `tests/store/test_outbox.py`

Source: `am` at `74cc2a0`, `tests/store/test_outbox.py`. Card `2e6e336b`.

## Findings

1. No production code uses `DbOutbox` yet: in `am` its callers are `store/writer.py` and `comments.py` (milestones 2
   and 5). It has no port; the card that first uses it adds one. None, by design.
2. `DbOutbox` takes the `SqliteClient` and joins the caller's transaction, as `DbLeases` does; alone, a write is rolled
   back when the block it opens ends (`T::test_a_write_outside_a_callers_block_leaves_no_row`). Flagged for the
   maintainer.
3. `SqliteClient` enforces `board_comments.project_id`'s foreign key; `am` never did. A comment naming no `projects`
   row is refused (`T::test_enqueue_comment_refuses_a_project_with_no_row`). Flagged for the maintainer.
4. `am:231`'s comparison with `Store.pending_comments` is not proved: `Store` is not brought over. The card that
   brings over `store/writer.py`.
5. `am:258` passed a closed connection; `DbOutbox` opens its own, so "never queries" is proved as "never opens the
   database" (`T::test_pending_comments_with_no_card_ids_never_opens_the_database`). None, by design.
6. `mark_comment_posted` posts an `abandoned` row, and `record_comment_failure` keeps counting an `abandoned` or
   `posted` row, as in `am` (`T::test_record_comment_failure_on_an_abandoned_row_counts_on_and_it_stays_abandoned`,
   `T::test_mark_comment_posted_posts_an_abandoned_row`); whether a late post of an abandoned comment should win is
   `comments.py`'s question (milestone 5). Flagged for the maintainer.
7. Five source-scan tests are left; `xarch check --strict` holds what they held. None, by design.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `COMMENT_ATTEMPTS`, `CommentRow` | `unlit/modules/runstore/domain/comment_row.py` |
| `_comment_from_row` | private to `unlit/modules/runstore/adapters/db_outbox.py` |
| `enqueue_comment`, `pending_comments`, `mark_comment_posted`, `record_comment_failure` | methods of `DbOutbox(store)` in `unlit/modules/runstore/adapters/db_outbox.py` (Finding 2) |
| `store_db.iso` | `iso` in `unlit/kernel/logic/iso.py` |
| the `board_comments` DDL of `store/db.py` | `unlit/infra/sql/tables/board_comments.py` (card 03.2.1.2) |
| the `conns` fixture | two `SqliteClient`s on one file with `Migration(1, SCHEMA)` (`_client`, `_pair` in `T`) |
| the `project_id` / `other_project_id` fixtures | `_projects(connection)`: `/repo` and `/other-repo`, ids `P` and `Q` in `T` |
| `_enqueue`, `_count`, `_state`, `_comment` | test-local helpers of `T` |
| the scan helpers | left with their tests |

## Tests

`D` is `tests/modules/runstore/domain/test_comment_row.py`, `T` is `tests/modules/runstore/adapters/test_db_outbox.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_outbox_is_a_leaf_module_of_the_store_package:44` | left | | a source scan of `am`'s package; `unlit` has no `store` package, and `xarch check --strict` holds placement (Finding 7) |
| `test_the_store_package_does_not_re_export_outbox_names:50` | left | | a source scan of `am`'s package `__init__`; `unlit` has no `store` package (Finding 7) |
| `test_outbox_imports_only_the_stdlib_and_store_db:84` | left | | a source scan; `xarch check --strict` holds each part's imports and libraries (Finding 7) |
| `test_outbox_never_commits_or_opens_a_transaction:110` | left | | a source scan; that no method commits is proved by the `in_transaction` and observer assertions of `T::test_enqueue_comment_queues_a_key_once_without_committing`, `T::test_mark_comment_posted_records_the_board_id_without_committing`, `T::test_record_comment_failure_counts_abandons_at_the_cap_and_keeps_posted_rows` and by `T::test_a_write_outside_a_callers_block_leaves_no_row` (Finding 7) |
| `test_no_caller_reaches_an_outbox_name_through_the_store_package:133` | left | | a source scan of `am`'s callers; `unlit` has no `store` package (Finding 7) |
| `test_enqueue_comment_queues_a_key_once_without_committing:182` | reshaped | `T::test_enqueue_comment_queues_a_key_once_without_committing` | the observer is a second `DbOutbox` on the file; the writer runs inside one `connect()` block |
| `test_enqueue_comment_with_no_body_raises_and_leaves_nothing_once_rolled_back:217` | reshaped | `T::test_enqueue_comment_with_no_body_raises_and_leaves_nothing_once_rolled_back` | the message is matched: `NOT NULL constraint failed` |
| `test_pending_comments_filters_and_orders_like_the_store:231` | reshaped | `T::test_pending_comments_filters_and_orders` | one table: `no-filter`, `by-run`, `by-card`, `both-anded`, `no-cards`; the `Store` half is left (Finding 4) |
| `test_pending_comments_with_no_card_ids_never_queries:258` | reshaped | `T::test_pending_comments_with_no_card_ids_never_opens_the_database` | a never-connected client whose folder stays absent stands for `am`'s closed connection (Finding 5) |
| `test_mark_comment_posted_records_the_board_id_without_committing:265` | reshaped | `T::test_mark_comment_posted_records_the_board_id_without_committing` | `am`'s `# unknown key` call stays, uncommented |
| `test_record_comment_failure_counts_abandons_at_the_cap_and_keeps_posted_rows:279` | reshaped | `T::test_record_comment_failure_counts_abandons_at_the_cap_and_keeps_posted_rows` | also: `pending_comments()` no longer lists the abandoned key |
| `test_the_same_comment_key_in_two_projects_queues_twice:320` | moved | `T::test_the_same_comment_key_in_two_projects_queues_twice` | |
| `test_mark_posted_and_record_failure_touch_only_their_project:339` | moved | `T::test_mark_posted_and_record_failure_touch_only_their_project` | |
| `test_a_key_only_another_project_has_is_unknown_to_this_one:358` | moved | `T::test_a_key_only_another_project_has_is_unknown_to_this_one` | `am`'s `# Review Focus 3.` comment is dropped |

## Added

- `D::test_a_comment_row_is_frozen_and_equal_by_fields`.
- `D::test_a_comment_is_abandoned_after_three_failed_posts`: pins `COMMENT_ATTEMPTS == 3`.
- `T::test_enqueue_comment_refuses_a_project_with_no_row`: Finding 3.
- `T::test_pending_comments_reads_a_one_shot_card_iterator_once`.
- `T::test_record_comment_failure_on_an_abandoned_row_counts_on_and_it_stays_abandoned`: Finding 6.
- `T::test_mark_comment_posted_posts_an_abandoned_row`: Finding 6.
- `T::test_a_write_outside_a_callers_block_leaves_no_row`: alone, a write is rolled back (Finding 2).
- `T::test_enqueuing_a_posted_key_again_leaves_it_posted`: a replay's enqueue of a posted key is a no-op.
- `T::test_pending_comments_lists_a_row_once_when_its_card_is_named_twice`.
````

- [ ] **Step 4: Update `test_db.md`**

In `docs/project/engine-test-map/test_db.md`, replace Finding 10 (l. 30-32):

```markdown
10. `iso` lives in `kernel/logic/`. Its first production caller is `DbLeases` (card `67ce9cf4`); its other callers
    (`store/projects.py`, `store/checkpoints.py`, `store/writer.py`, the CLI's read side) come with later cards. None,
    by design.
```

with:

```markdown
10. `iso` lives in `kernel/logic/`. Its production callers are `DbLeases` (card `67ce9cf4`), `DbCheckpoints` and
    `DbOutbox` (card `2e6e336b`); its other callers (`store/projects.py`, `store/writer.py`, the CLI's read side) come
    with later cards. None, by design.
```

No row of `test_db.md` changes, so its counts and its `README.md` row do not change.

- [ ] **Step 5: Update `README.md`**

In `docs/project/engine-test-map/README.md`:

(a) In the *Milestone 2: the files mapped* table, after the `test_leases.md` row (l. 230), add:

```markdown
| [test_checkpoints.md](test_checkpoints.md) | `tests/store/test_checkpoints.py` | `2e6e336b` | 9 | 4 | 5 | 15 |
| [test_outbox.md](test_outbox.md) | `tests/store/test_outbox.py` | `2e6e336b` | 14 | 9 | 5 | 9 |
```

(b) Replace item 19 (l. 275-276):

```markdown
19. `iso` lives in `kernel/logic/`; `DbLeases` is its first production caller, the others come later. None, by design.
    [test_db.md, Finding 10](test_db.md#findings)
```

with:

```markdown
19. `iso` lives in `kernel/logic/`; `DbLeases`, `DbCheckpoints` and `DbOutbox` are its production callers, the others
    come later. None, by design. [test_db.md, Finding 10](test_db.md#findings)
```

(c) After item 44 (the last line of the **test_leases.md** block, `[test_leases.md, Finding 7](test_leases.md#findings)`,
l. 343), add a blank line and:

```markdown
**test_checkpoints.md**

45. No production code uses `DbCheckpoints` yet, so it has no port. The card that first uses it adds one. None, by
    design. [test_checkpoints.md, Finding 1](test_checkpoints.md#findings)
46. `DbCheckpoints` takes the `SqliteClient` and joins the caller's transaction; alone, its write is rolled back.
    Flagged for the maintainer. [test_checkpoints.md, Finding 2](test_checkpoints.md#findings)
47. `SqliteClient` enforces the `project_id` foreign key of `checkpoints` and `checkpoint_floors`, which `am` never
    did: a checkpoint naming no `projects` row is refused. Flagged for the maintainer.
    [test_checkpoints.md, Finding 3](test_checkpoints.md#findings)
48. `Store`'s checkpoint readers are not compared with `DbCheckpoints`'s: `Store` is not brought over. The card that
    brings over `store/writer.py`. [test_checkpoints.md, Finding 4](test_checkpoints.md#findings)
49. `latest_open_checkpoint`'s canceled-run checks, in both spellings, had no `am` test; they are added. None.
    [test_checkpoints.md, Finding 5](test_checkpoints.md#findings)
50. Five source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
    [test_checkpoints.md, Finding 6](test_checkpoints.md#findings)

**test_outbox.md**

51. No production code uses `DbOutbox` yet, so it has no port. The card that first uses it adds one. None, by design.
    [test_outbox.md, Finding 1](test_outbox.md#findings)
52. `DbOutbox` takes the `SqliteClient` and joins the caller's transaction; alone, its write is rolled back. Flagged
    for the maintainer. [test_outbox.md, Finding 2](test_outbox.md#findings)
53. `SqliteClient` enforces `board_comments.project_id`'s foreign key, which `am` never did: a comment naming no
    `projects` row is refused. Flagged for the maintainer. [test_outbox.md, Finding 3](test_outbox.md#findings)
54. `Store.pending_comments` is not compared with `DbOutbox`'s: `Store` is not brought over. The card that brings over
    `store/writer.py`. [test_outbox.md, Finding 4](test_outbox.md#findings)
55. "Never queries" with an empty `card_ids` is proved as "never opens the database". None, by design.
    [test_outbox.md, Finding 5](test_outbox.md#findings)
56. An `abandoned` row can still be posted, and failures keep counting on `posted` and `abandoned` rows, as in `am`;
    whether a late post should win is `comments.py`'s question (milestone 5). Flagged for the maintainer.
    [test_outbox.md, Finding 6](test_outbox.md#findings)
57. Five source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
    [test_outbox.md, Finding 7](test_outbox.md#findings)
```

(d) In *Not yet brought over*, **Source files** (l. 355), change
`` `store/{backup,checkpoints,outbox,queries,replay,writer}.py` `` to `` `store/{backup,queries,replay,writer}.py` ``.

(e) In the paragraph under that table (l. 366-367), change `` `store/leases.py` in full, and `paths.py` `` to
`` `store/leases.py` in full, `store/checkpoints.py` in full, `store/outbox.py` in full, and `paths.py` ``.

(f) In **Test files** (l. 375), change `` `tests/store/test_{backup,checkpoints,outbox,queries,replay,writer}.py` `` to
`` `tests/store/test_{backup,queries,replay,writer}.py` ``.

Check: `grep -n "checkpoints\|outbox" docs/project/engine-test-map/README.md`
Expected: the two new table rows, the two new blocks (45-57), and `store/checkpoints.py` / `store/outbox.py` in the
paragraph of (e); no `checkpoints` or `outbox` inside a `{...}` list.

- [ ] **Step 6: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: every test passes, `All checks passed!`, `OK: no violations`.

- [ ] **Step 7: Commit**

```bash
git add docs/project/engine-test-map/test_checkpoints.md docs/project/engine-test-map/test_outbox.md docs/project/engine-test-map/test_db.md docs/project/engine-test-map/README.md
git commit -m "Engine test map: test_checkpoints.md, test_outbox.md, their rows and findings; test_db.md Finding 10 (2e6e336b)"
```

---

## Self-review (done while planning)

- **Spec coverage.** B1 → Task 1 Step 4; B2 → Task 1 Step 5; B3 (five methods, `iso`, `fromisoformat`, `json` with
  `sort_keys`, no commit, the `LEFT JOIN` floor, both canceled checks) → Task 2 Step 4; B4 (four methods, the early
  `[]`, `ON CONFLICT ... DO NOTHING`, the `CASE` abandon) → Task 3 Step 4; error paths → `T3` 8, 9, `T4` 21, 22, 26 and 27
  (the unknown key) and the readers' `None`/`[]` (`T3` 13, `T4` 23 `no-cards`); T1, T2 → Task 1 Step 2; T3 5-19 → Task 2 Step 2;
  T4 20-33 → Task 3 Step 2, each test named as the spec names it; the maps (`test_checkpoints.md`, `test_outbox.md`,
  `test_db.md` Finding 10, `README.md` rows, item 19, blocks 45-57, *Not yet brought over*) → Task 4. Out-of-scope
  items are untouched.
- **Placeholders.** None: every code step holds the code that was run.
- **Type consistency.** The field names and order of the three values and the nine method signatures in the
  *Interfaces* blocks match the code blocks and the spec's B1-B4; the map tables name the test functions exactly as
  the test files define them.
- **Review Focus.** Five lines, each pinned by a test in Task 2 or 3 (lines 2 and 3 share one test).
<!-- task-pipeline: validated -->
