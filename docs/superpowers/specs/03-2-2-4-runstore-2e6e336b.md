# 03.2.2.4 runstore: checkpoints and the comment outbox — spec

Card `2e6e336b`, milestone 2 (`runstore`) of phase 03, the fourth subtask of story S2 (`86b34d2b`). Built on card
`67ce9cf4` (03.2.2.3, head `c8e5a2a`). Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`
(cited as *design*, by line). Source: `am` at `74cc2a0`, the read-only checkout `/home/mtts/Code/agent-manager-pin`
(cited as `am:<path>:<line>`, paths under `src/agent_manager/` and `tests/`). Never edited, imported or installed.

## Intent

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

## Inherited constraints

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

## Placement (verified with `uv run xarch where`)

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

## Behaviour

### B1. `unlit/modules/runstore/domain/checkpoint_row.py`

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

### B2. `unlit/modules/runstore/domain/comment_row.py`

- `COMMENT_ATTEMPTS = 3`, docstring: failed posts after which a `board_comments` row is `abandoned`. (`am`'s note
  that the warning lives in `comments.py` is dropped: that file is milestone 5's.)
- `CommentRow`, `@dataclass(frozen=True)`, no defaults: `run_id: str`, `card_id: str`, `key: str`, `body: str`,
  `state: str`, `comment_id: str | None`, `failed_attempts: int`. Docstring: one queued outcome comment, a row of
  `board_comments`, row-only and outside the journal; `key` is the idempotency key a replay or resume enqueues again;
  `comment_id` is the board's id once posted, else `None`.

### B3. `DbCheckpoints`, `unlit/modules/runstore/adapters/db_checkpoints.py`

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

### B4. `DbOutbox`, `unlit/modules/runstore/adapters/db_outbox.py`

`DbOutbox(store: SqliteClient)`, connection and transaction rules as B3.

| Method | Behaviour (`am:store/outbox.py` lines) |
|---|---|
| `enqueue_comment(self, *, project_id: int, run_id: str, card_id: str, key: str, body: str, now: datetime) -> bool` | `:46-71`. One insert of a `pending` row (`comment_id` NULL, `failed_attempts` 0, `created_at = iso(now)`, `posted_at` NULL) with `ON CONFLICT(project_id, key) DO NOTHING`. `True` when the row went in; `False` when `(project_id, key)` already had a row, which is left exactly as it was. The same `key` in another project is a separate row. Any other refusal (a NULL `body`) raises `sqlite3.IntegrityError` for the caller to roll back. |
| `pending_comments(self, run_id: str \| None = None, card_ids: Iterable[str] \| None = None) -> list[CommentRow]` | `:74-102`. Every `pending` row, `ORDER BY created_at, rowid`. `run_id` and `card_ids`, when given, narrow and are ANDed; with neither, every pending row of every run and project. `card_ids` is read once (a one-shot iterator works). An empty `card_ids` returns `[]` **before opening any connection**. |
| `mark_comment_posted(self, key: str, comment_id: str, now: datetime, *, project_id: int) -> None` | `:105-119`. `state = 'posted'`, `comment_id`, `posted_at = iso(now)` where `(project_id, key)` matches, whatever the row's state (an `abandoned` row becomes `posted`, as in `am`). An unknown pair changes nothing; the same key in another project is untouched. |
| `record_comment_failure(self, key: str, *, project_id: int) -> int` | `:122-139`. `failed_attempts + 1` where `(project_id, key)` matches; a `pending` row whose new count reaches `COMMENT_ATTEMPTS` becomes `abandoned`; a `posted` or `abandoned` row keeps its state and still counts. Returns the new `failed_attempts`, or 0 for an unknown pair (nothing written). The same key in another project is untouched. |

`pending_comments` writes nothing and leaves `in_transaction` as it found it. Method docstrings carry `am`'s contracts
without its design tags ("board-comments B6/B7/B9"). `COMMENT_ATTEMPTS` is imported from `domain/comment_row.py`.

### Error paths, in one place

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

## Tests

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

### T1. `tests/modules/runstore/domain/test_checkpoint_row.py` (new)

1. `test_the_values_are_frozen`, rows `turn-floor`, `checkpoint`: assigning the first field raises
   `FrozenInstanceError` (added).
2. `test_a_checkpoint_has_no_floor_unless_given_and_equal_fields_are_equal`: a `Checkpoint` built without `floor` has
   `floor is None`; two built from the same fields are equal; one with `floor=TurnFloor("spec", 1, "run-0", 3)` is not
   equal to one without (added).

### T2. `tests/modules/runstore/domain/test_comment_row.py` (new)

3. `test_a_comment_row_is_frozen_and_equal_by_fields` (added).
4. `test_a_comment_is_abandoned_after_three_failed_posts`: `COMMENT_ATTEMPTS == 3` (added; pins `am`'s value, which
   T4 rows depend on).

### T3. `tests/modules/runstore/adapters/test_db_checkpoints.py` (new)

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

### T4. `tests/modules/runstore/adapters/test_db_outbox.py` (new)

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

## The test maps

Format as `test_leases.md`: title ``# Test map: `am` `tests/store/test_<x>.py` ``, a `Source:` line (`am` at
`74cc2a0`, the file, card `2e6e336b`), `## Findings`, `## Where each name went`, `## Tests` (columns
`am test | verdict | unlit test | note`), `## Added`. One row per `am` test function, `name:line`.

### `docs/project/engine-test-map/test_checkpoints.md` (new, 9 rows)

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

### `docs/project/engine-test-map/test_outbox.md` (new, 14 rows)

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

### `docs/project/engine-test-map/test_db.md`

Finding 10: `iso`'s production callers are `DbLeases`, `DbCheckpoints` and `DbOutbox` (cards `67ce9cf4`,
`2e6e336b`); `store/checkpoints.py` leaves the list of later callers (`store/projects.py`, `store/writer.py`, the
CLI's read side remain).

### `docs/project/engine-test-map/README.md`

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

## Hand-off to the planner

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

### Review focus candidates

1. `latest_open_checkpoint`: the newest row of the card, across runs and workflows, decides first (`T` 16, 17).
2. The `NOT IN` filter skips canceled runs in both spellings while a live run's row is returned (`T` 18).
3. A refused floor leaves the `checkpoints` row uncommitted for the caller's rollback (`T` 8 `negative-floor`).
4. `record_comment_failure` abandons only a `pending` row and only at `COMMENT_ATTEMPTS` (`T` 27, 28).
5. `pending_comments` with an empty `card_ids` opens nothing; a one-shot iterator is read once (`T` 24, 25).

## Out of scope

- `store/writer.py` (`Store`, its checkpoint and outbox methods, the delegation `am:tests/store/test_leases.py:670`
  checks), `comments.py` (posting, the abandoned-row warning, the `unlit-key:` marker), the runtime's checkpoint use
  (`runtime/checkpoint.py`), and any port or `bootstrap/` wiring of `DbCheckpoints` or `DbOutbox`: later cards.
- `rebuild_from_events` / `store/replay.py`: a later card of this milestone.
- Changing the three tables' DDL, `RunsDatabase`, `SqliteClient`, `DbEvents`, `DbLeases`, `DbProjects`, the kernel.
- Handing `Checkpoint`, `TurnFloor` or `CommentRow` out through `contract/` or `domain/published.py`: the card whose
  other module first names them.
- Any change to the profile, `tests/scenario/`, `tests/architecture/test_rules.py`, `pyproject.toml`, or the `am`
  checkout.

## Calls flagged for the maintainer

1. **The nine functions become `DbCheckpoints` and `DbOutbox`, classes over `SqliteClient`**, as `DbLeases` did; the
   caller's open connection inside its `connect()` block, never a commit.
2. **Foreign keys.** `SqliteClient` enforces `project_id REFERENCES projects(id)` on `checkpoints`,
   `checkpoint_floors` and `board_comments`; `am` did not. Pinned by `T3` 9 and `T4` 22.
3. **`COMMENT_ATTEMPTS` lives in `domain/comment_row.py`**, beside `CommentRow`, as `RETRY_ATTEMPTS` lives in
   `domain/errors.py`; `comments.py` (milestone 5, module `runs`) will reach it through `runstore`'s `contract/`.
4. **`am`'s design tags** (exactly-once 1.1, pygents spec §6, board-comments B6/B7/B9) are dropped from docstrings.
