# 03.2.2.2 runstore: the events table — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am`'s `store/events.py:1-298` into `unlit`: the frozen row value `EventRow` (with `journal_line` as
its method) into the runstore domain, and the nine functions over the `events` table as the adapter `DbEvents` over
`SqliteClient`, with `am`'s behaviour unchanged; pin the `events` DDL `am` tested; map `am`'s 67 events tests.

**Architecture:** `unlit/modules/runstore/domain/event_row.py` holds `EventRow`, a frozen dataclass, and its method
`journal_line()` that builds a `JournalLine`. `unlit/modules/runstore/adapters/db_events.py` holds `DbEvents(store:
SqliteClient)`: every method runs its own SQL inside `with self._store.connect() as connection:`, so inside a caller's
`connect()` block it uses the caller's connection and joins its transaction, and never commits (as `DbProjects` does).
Three private functions of that file, `_check_limit`, `_narrowed` and `_event_from_row`, hold the shared `limit`
check, the `run_id`/`project_id` filter building and the row reader. The DDL is unchanged; its tests join
`test_runs_database.py`.

**Tech Stack:** Python 3.13, `sqlite3`, `pydantic` 2 (domain only), `pytest`, `ruff`, `xarch` (profile
`architecture/unlit/unlit.yaml`), `uv`.

**Spec:** `docs/superpowers/specs/03-2-2-2-runstore-the-3a2200ef.md` (also reproduced in full, headings demoted one
level, in the section *The spec* below). Read it before starting; the plan argues from it. `am` is the read-only
checkout `/home/mtts/Code/agent-manager-pin` at `74cc2a0`: read it, never edit, import or install it.

## Global Constraints

- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Run `uv run xarch where <path>` before creating any file. Checked while planning: `domain/event_row.py` is `domain/`
  of module `runstore` (libraries: `pydantic`; never `sqlite3`), `adapters/db_events.py` is `adapters/` of `runstore`
  (must import an `infra/` client; no `pydantic`), and both test files are unit tier.
- No `#` comments in code or tests; docstrings state contracts only; lines at most 140 characters (`ruff.toml`).
- A move may change layout, never behaviour: each method does what `am:src/agent_manager/store/events.py:55-298`
  does, and every error message is `am`'s: `f"limit must be at least 1, got {limit}"` and
  `f"event run_seq {row['run_seq']} of run {run_id!r} has a payload that is not JSON: {error}"`.
- The event line and its ten kinds are a frozen contract: an event's `run_seq` is its journal line's `seq`, its `kind`
  the line's `event`. `domain/journal.py` is not changed.
- `domain/` holds classes only (`parts.domain.holds`), so `journal_line` is the method `EventRow.journal_line()`.
  `adapters/` may hold private top-level functions next to its class (checked while planning: `_event_from_row`,
  `_check_limit`, `_narrowed` pass `xarch check --strict`).
- `pydantic` only in runstore's `domain/`; `db_events.py` never imports it. A test file may import
  `pydantic.ValidationError`.
- No port, nothing in `application/`, `contract/`, `domain/published.py`, `kernel/`, `bootstrap/`. `RunsDatabase`,
  `DbProjects`, `JournalFile`, `SqliteClient`, `unlit/infra/`, the profile, `pyproject.toml`, `tests/scenario/`,
  `tests/architecture/test_rules.py` and the `am` checkout are not changed. No text the code writes names `am`.
- Tests: real SQLite files under `tmp_path`; no `.resolve()`, no environment reads, no private names imported
  (`_event_from_row` is never imported), nothing skipped or xfailed, no wall-clock assertion; a table row is
  `pytest.param(..., id="<what it shows>")`; loops and `try` live in module-level helpers, not test bodies.
- `ruff`'s `PT` rules apply: `parametrize` names are one comma-separated string, values a list; a `pytest.raises`
  block holds one simple statement.
- Never `pkill`/`killall`/`kill` by pattern; stop a stuck test with `timeout 300 uv run pytest ...`.

## Review Focus

The spec's five candidates (`read_last` newest-ascending with filters before the limit; `read_escalations`' exact
match, skip and limit; `run_seq` order; an unserialisable payload runs no SQL; per-run `run_seq` from 1 after an
explicit one) are pinned by its own tests (`test_read_last_returns_the_newest_rows_ascending`, the five
`read_escalations` tests, `test_read_run_returns_every_kind_of_one_run_by_run_seq`,
`test_run_lines_order_by_run_seq_not_insert_order`, `test_an_unserialisable_payload_raises_and_inserts_nothing`,
`test_run_seq_counts_per_run_from_one`, `test_an_explicit_run_seq_is_kept_and_the_next_follows_it`). These five are
what the spec implies but its tests do not reach; each has a test in Task 2, which owns the code:

1. **A non-JSON payload on a row `run_lines` does not read** (a corrupt `lease_acquired` row of the run): `run_lines`
   still returns the run's node lines, because the kind is filtered in SQL before any payload is decoded —
   `test_run_lines_never_read_a_row_of_another_kind`.
2. **A payload that is valid JSON but not an object** (a JSON array, a top-level JSON string `"escalated"`) in
   `read_escalations`: skipped, never an error — rows `a-json-array`, `a-json-string` of
   `test_read_escalations_skip_a_row_whose_payload_is_not_json`.
3. **The caller's own reads inside its open block see its uncommitted insert** (the point of joining the caller's
   transaction): `head()` and `read_run` on the writer's client return the row before the commit, while the observer
   sees nothing — the `own` column of `test_an_insert_is_seen_elsewhere_only_once_committed`.
4. **An unserialisable payload on a client that has never connected**: `TypeError` and no database file, because the
   payload is serialised before the client is asked for a connection —
   `test_an_unserialisable_payload_creates_no_database_file`.
5. **A non-positive `limit` on a client that has never connected**: `ValueError` and no database file (no SQL, no
   connection) — the `path.exists() is False` assertion of `test_the_reads_refuse_a_non_positive_limit`.

## Calls flagged by the plan (beyond the spec's own)

1. **Two tests are added beyond the spec's T2** (`test_run_lines_never_read_a_row_of_another_kind`,
   `test_an_unserialisable_payload_creates_no_database_file`, Review Focus 1 and 4), so the map's `Added` is 6, not
   the spec's estimate of 4. `am:1187`'s row becomes `reshaped` (two rows added, Review Focus 2). The spec asks for a
   recount; the counts below are the recount: Tests 67, Mapped 64, Left 3, Added 6.
2. **`_narrowed` is the `no-duplicates` fix the spec's hand-off foresees**, alongside `_check_limit`: `read`,
   `read_last` and `read_escalations` share it (`read_escalations` passes `run_id=None`). It returns new lists and
   never changes its arguments. Behaviour unchanged.
3. **`am:116` (`AUTOINCREMENT`) maps to `T::test_a_rolled_back_insert_consumes_no_seq`**, whose `sqlite_sequence`
   assertion is `am:116`'s second half; the source-text check `"AUTOINCREMENT" in sql` is not carried (the column tests
   and the sequence prove the behaviour).
4. **`am:204` (`live` and `imported` accepted) maps to `T::test_insert_returns_the_stored_row`**, as the spec says: its
   minimal row is `live`, its full row `imported`.
5. **Project ids are the literals `P, Q = 1, 2`** in `test_db_events.py`: each test builds a fresh file, and
   `_projects(connection)` asserts the two ids it creates are `(P, Q)`, so tables can name them as row values.

## The spec

## 03.2.2.2 runstore: the events table — spec

Card `3a2200ef`, milestone 2 (`runstore`) of phase 03, the second subtask of story S2 (`86b34d2b`). Built on card
`0a1acfbb` (03.2.2.1, head `7cc6675`). Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`
(cited as *design*, by line). Source: `am` at `74cc2a0`, the read-only checkout `/home/mtts/Code/agent-manager-pin`
(cited as `am:<path>:<line>`, paths under `src/agent_manager/` and `tests/`). Never edited, imported or installed.

### Intent

`am:store/events.py:1-298` comes over: the frozen row value `EventRow`, the row reader `_event_from_row`, and the ten
functions over the `events` table, `insert`, `read`, `read_last`, `read_escalations`, `head`, `run_ids`, `has_run`,
`read_run`, `journal_line` and `run_lines`. Each does what it does in `am`; only the layout changes:

- **`EventRow`** is a frozen value with no I/O: it goes to the runstore domain, `unlit/modules/runstore/domain/event_row.py`.
  `journal_line(event)` is a pure mapping from one `EventRow` to one `JournalLine`, and `domain/` holds classes only
  (`parts.domain.holds`), so it becomes the method `EventRow.journal_line()`, as `ts_text` became
  `JournalLine.ts_text` (`docs/project/engine-test-map/test_journal.md`, Finding 7).
- **The SQL** becomes a runstore adapter, the class `DbEvents` in `unlit/modules/runstore/adapters/db_events.py`, one
  method per `am` function. An adapter must import an `infra/` client (`parts.adapters.imports.must`; probed: a
  `DbEvents` holding a bare `sqlite3.Connection` fails `xarch check` with that rule), and adapters hold classes
  (`parts.adapters.holds`). So `DbEvents` takes the `SqliteClient` and works on the calling thread's connection, as
  `DbProjects` (`unlit/modules/runstore/adapters/db_projects.py`) already does: inside the caller's `connect()` block
  every method uses the caller's open connection and joins its transaction, which is the story's "every function over
  an open connection" (card `86b34d2b`). `_event_from_row` stays a private function of that file (domain may not
  import `sqlite3`).

The `events` DDL, its two indexes and its two append-only triggers stay as card 03.2.1.2 wrote them
(`unlit/infra/sql/tables/events.py`, applied by `RunsDatabase`'s `SCHEMA`). Nothing in `unlit/infra/` changes.

The card creates `docs/project/engine-test-map/test_events.md` for the 67 test functions of
`am:tests/store/test_events.py` and adds its row and findings to `docs/project/engine-test-map/README.md`.

### Inherited constraints

| Constraint | Source |
|---|---|
| The event line and its ten kinds are a frozen contract: an event's `run_seq` is its journal line's `seq`, its `kind` the line's `event` | design l. 66-68; card |
| `runstore` takes `store/*` except `legacy`; `migrate` and `export` are not brought over | design l. 100-101, 144; card |
| `pydantic` only in runstore's `domain/`, not its `adapters/` | design l. 57-59, 152-154; profile `checks.pydantic-only-in-engine-domains`, `parts.adapters.imports.libraries` |
| Pure code to `domain/`; code that touches the outside to `adapters/`, which imports an `infra/` client | design l. 138-140; card; `xarch where`; `parts.adapters.imports.must` |
| A move may change layout, never behaviour | design l. 161-162; card |
| The engine speaks as `unlit` where a person, an agent or a repository sees the name; no other word changes | design l. 112-116; card |
| No `#` comments, contract-only docstrings, every guard on, the profile not loosened | design l. 60; card |
| A port lands only in the card whose own code first uses it: no application code uses `DbEvents` here, so this card adds no port | card |
| Tests reshaped into this repository's tiers and shapes; no private names; nothing skipped or xfailed; no wall-clock assertion | design l. 177-181; card |
| The test map: every `am` test this card names, against the `unlit` test that proves the same thing, or `left` with the reason; an unproved behaviour is a finding | design l. 186-191; card |
| `tests/scenario/` is frozen | design l. 192; card |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end of this card | design l. 54-56; card |

### Placement (verified with `uv run xarch where`, and by probe)

| What | Goes to | Why |
|---|---|---|
| `EventRow` (`am:15-34`) | `unlit/modules/runstore/domain/event_row.py` | a value, no database, no clock (domain litmus). Probed: `xarch check --strict` raises no twins finding against `JournalLine` |
| `journal_line` (`am:255-270`) | `EventRow.journal_line(self) -> JournalLine` | a pure mapping of one value; `domain/` holds classes only |
| `_event_from_row` (`am:37-52`) | private function `_event_from_row` in `adapters/db_events.py` | reads a `sqlite3.Row`; domain may not use `sqlite3` |
| `insert` … `run_lines` (`am:55-298` but `journal_line`) | `DbEvents` methods in `unlit/modules/runstore/adapters/db_events.py` | SQL against a real system: an adapter; named `<System><Thing>` like `DbProjects` |

Tests: `tests/modules/runstore/domain/test_event_row.py` (unit), `tests/modules/runstore/adapters/test_db_events.py`
(unit), and rows added to the existing `tests/modules/runstore/adapters/test_runs_database.py` (unit). Nothing goes to
`application/`, `contract/`, `domain/published.py`, `kernel/` or `bootstrap/`. `RunsDatabase`, `DbProjects`,
`JournalFile`, `SqliteClient` and `domain/journal.py` are not changed.

### Behaviour

#### B1. `EventRow`, `unlit/modules/runstore/domain/event_row.py`

`@dataclass(frozen=True) class EventRow` with exactly these fields, in this order: `seq: int`, `project_id: int`,
`run_id: str`, `run_seq: int`, `ts: str`, `kind: str`, `story_id: str | None`, `card_id: str | None`,
`phase: str | None`, `attempt: int | None`, `schema: int`, `payload: dict[str, Any]`, `source: str`. No defaults.
Docstring: "One row of `events`. `ts` is the text it was stored with; `payload` is the decoded JSON object."
Assigning a field raises `dataclasses.FrozenInstanceError`. Two rows with equal fields are equal.

`journal_line(self) -> JournalLine`: `JournalLine(seq=self.run_seq, ts=self.ts, run_id=self.run_id, event=self.kind,
story=self.story_id, card=self.card_id, phase=self.phase, attempt=self.attempt, payload=self.payload)`. The row's
`seq`, `project_id`, `schema` and `source` are not on the line. A field `JournalLine` refuses raises
`pydantic.ValidationError` unwrapped: a `kind` outside `EventKind`, a `run_seq` of 0 or below, an empty `run_id`, a
`ts` that is no timestamp. Docstring: `am:256-259`'s contract.

#### B2. `DbEvents`, `unlit/modules/runstore/adapters/db_events.py`

`DbEvents(store: SqliteClient)`. Every method runs inside `with self._store.connect() as connection:`, so it uses the
calling thread's connection; inside the caller's `connect()` block it joins the caller's transaction. No method
commits, rolls back, or runs `BEGIN`. A method called outside any caller's block opens the outermost block itself, so
the client rolls back any write when it returns (the same as `DbProjects`, `test_projects.md` Finding 2). Every method
returns rows through `_event_from_row`: each column by name, `payload` through `json.loads`.

| Method | Behaviour (`am` lines) |
|---|---|
| `insert(self, *, project_id: int, run_id: str, ts: str, kind: str, payload: Mapping[str, Any], source: str, story_id: str \| None = None, card_id: str \| None = None, phase: str \| None = None, attempt: int \| None = None, schema: int = 1, run_seq: int \| None = None) -> EventRow` | `am:55-110`. `text = json.dumps(dict(payload), sort_keys=True)` **before** the connection is asked for, so an unserialisable payload raises `TypeError` and runs no SQL. `run_seq=None` → `SELECT COALESCE(MAX(run_seq), 0) + 1 FROM events WHERE run_id = ?` on the same connection; an explicit `run_seq` is stored as given. One `INSERT` of the twelve columns (`seq` from `AUTOINCREMENT`), then `SELECT * FROM events WHERE seq = <lastrowid>`, returned as an `EventRow`. `ts` is stored verbatim. `sqlite3.IntegrityError` (NOT NULL, CHECK on `source`, UNIQUE `(run_id, run_seq)`, and FOREIGN KEY, see Calls flagged 2) propagates unchanged. |
| `read(self, *, after_seq: int = 0, limit: int \| None = None, run_id: str \| None = None, project_id: int \| None = None) -> list[EventRow]` | `am:113-141`. `limit` below 1 → `ValueError(f"limit must be at least 1, got {limit}")` before any SQL. Rows with `seq > after_seq`, ANDed with `run_id = ?` and `project_id = ?` when given, `ORDER BY seq`, `LIMIT ?` when `limit` is given. A negative `after_seq` reads every row. |
| `read_last(self, *, limit: int \| None = None, before_seq: int \| None = None, run_id: str \| None = None, project_id: int \| None = None) -> list[EventRow]` | `am:144-182`. Same `ValueError`. `seq < before_seq` when given, the filters ANDed, `ORDER BY seq DESC LIMIT ?`, then reversed: the `limit` newest matching rows, returned ascending. `before_seq` of 1 or less → `[]`. Filters narrow before the limit counts. |
| `read_escalations(self, *, after_seq: int = 0, limit: int \| None = None, project_id: int \| None = None) -> list[EventRow]` | `am:185-221`. Same `ValueError`. `seq > after_seq AND kind = 'run_upsert' AND CASE WHEN json_valid(payload) THEN json_extract(payload, '$.status') END = 'escalated'`, `project_id` ANDed when given, `ORDER BY seq`, `LIMIT ?`. Exact, case-sensitive, top-level string match; a payload that is not JSON is skipped, never an error; every matching row is returned (a run escalated twice yields two rows). The docstring keeps "This is the one definition of it." |
| `head(self) -> int` | `am:224-226`. `COALESCE(MAX(seq), 0)`. |
| `run_ids(self) -> list[str]` | `am:229-233`. `SELECT DISTINCT run_id … ORDER BY run_id`, every kind, every project. |
| `has_run(self, run_id: str) -> bool` | `am:236-242`. Whether one row of `run_id` exists, any kind, any project. |
| `read_run(self, run_id: str) -> list[EventRow]` | `am:245-252`. Every row of `run_id`, `ORDER BY run_seq` (not `seq`). |
| `run_lines(self, run_id: str) -> list[JournalLine]` | `am:273-298`. Rows of `run_id` whose `kind` is in `sorted(NODE_KINDS)` (bound as parameters), `ORDER BY run_seq`, each turned into `_event_from_row(row).journal_line()`. A payload that is not JSON raises `JournalError(f"event run_seq {row['run_seq']} of run {run_id!r} has a payload that is not JSON: {error}")` **from** the `json.JSONDecodeError`; a row `journal_line` refuses raises `pydantic.ValidationError` unwrapped. |

The reads write nothing and leave `connection.in_transaction` as they found it (false after a commit).

The class docstring states the shared contract (works on the calling thread's connection, joins the caller's
transaction, never commits; the table is append-only by its triggers). Method docstrings carry `am`'s contracts, with
`store.db` written as "the table's DDL" and `store_journal.NODE_KINDS` as `NODE_KINDS`. The `am` module docstring is
not carried (the repository's files have none). No text the code writes names `am`.

#### Error paths, in one place

- `limit` below 1 on `read`, `read_last`, `read_escalations`: `ValueError("limit must be at least 1, got <limit>")`,
  no SQL run.
- An unserialisable payload: `TypeError` from `json.dumps`, no SQL run, no transaction opened.
- A constraint the table refuses: `sqlite3.IntegrityError`, unchanged.
- A non-JSON payload met by `run_lines`: `JournalError` naming the run and `run_seq`, from the decode error. Met by
  `read_escalations`: skipped. Met by `read`, `read_last`, `read_run` or by `insert`'s read-back: the
  `json.JSONDecodeError` raises unwrapped, as in `am` (no test needed; `am` has none).
- A row no `JournalLine` can hold, in `run_lines` or `EventRow.journal_line()`: `pydantic.ValidationError`.

### Tests

All unit tier (`xarch where` gives each path the unit tier). Adapter tests use real SQLite files under `tmp_path`, as
`tests/modules/runstore/adapters/test_db_projects.py` and `test_runs_database.py` do. No test reads the environment,
calls `.resolve()`, imports a private name (`_event_from_row` is never imported), or asserts time. A test file may
import `pydantic.ValidationError`. Rows sharing a shape are one parametrized table, each row a
`pytest.param(..., id="<what it shows>")`.

#### T1. `tests/modules/runstore/domain/test_event_row.py`

`_ROW = EventRow(seq=9, project_id=1, run_id="run-a", run_seq=2, ts=JournalLine.ts_text(datetime(2026, 10, 7, 12, 0,
0, 123456, tzinfo=UTC)), kind="attempt_upsert", story_id="s", card_id="c", phase="implement", attempt=1, schema=1,
payload={"n": 1}, source="live")`.

1. `test_journal_line_is_the_event_as_a_journal_line` (added; the field assertions of `am:911`): `_ROW.journal_line()
   == JournalLine(seq=2, ts=_ROW.ts, run_id="run-a", event="attempt_upsert", story="s", card="c", phase="implement",
   attempt=1, payload={"n": 1})` and `JournalLine.ts_text(line.ts) == _ROW.ts`.
2. `test_journal_line_refuses_what_a_journal_line_refuses` (added), rows `a-kind-outside-event-kind`
   (`kind="phase_started"`), `run-seq-zero`, `an-empty-run-id`, `a-ts-that-is-no-time` (`ts="not a time"`), each via
   `dataclasses.replace(_ROW, ...)`: `ValidationError`.
3. `test_an_event_row_is_frozen` (added): assigning `seq` raises `FrozenInstanceError`.

#### T2. `tests/modules/runstore/adapters/test_db_events.py`

Helpers (test-local): `TS = "2026-10-07T12:00:00+00:00"`; `NODE_TS = JournalLine.ts_text(datetime(2026, 10, 7, 12,
0, 0, 123456, tzinfo=UTC))`; `_client(path) -> SqliteClient(path, (Migration(1, SCHEMA),))` with `SCHEMA` from
`adapters/runs_database.py` (the real schema; foreign keys on, as the client sets them); `_project(connection,
repo_dir) -> int` (a raw `INSERT INTO projects (repo_dir, created_at)` returning the id; projects `"/repo"` and
`"/other-repo"`); `_insert(events, project_id, **overrides) -> EventRow` (`am:28-41`: `run_id="run-a"`, `ts=TS`,
`kind="phase_started"`, `payload={"n": 1}`, `source="live"`); `_raw_insert(connection, project_id, *, run_id="run-a",
run_seq=1, ts=NODE_TS, kind="run_upsert", payload='{"id": "run-a"}', source="live")` (raw SQL, payload text verbatim:
what `insert` cannot write; `am:44-58`, `am:977-991`); `_five_rows` (`am:723-733`) and `_escalation_mix`
(`am:1039-1060`), each committing. Each test builds a fresh file, so `seq` runs from 1: a table may name `seq`s and row
indexes as literals; `_five_rows` asserts its `seq`s are `[1, 2, 3, 4, 5]`. Where `am` used an observer connection,
the test uses a second `_client` on the same file (`test_db_projects.py`'s `_pair`).

Insert:

4. `test_insert_returns_the_stored_row` (`am:394` moved, `am:204` reshaped): the minimal row (`source="live"`, run_seq
   1, schema 1, coordinates `None`) and the full row (`source="imported"`, run_seq 2, schema 3, every coordinate) equal
   the expected `EventRow`s; `read()` returns both.
5. `test_insert_stores_ts_verbatim` (`am:446` moved).
6. `test_insert_stores_the_payload_as_sorted_json`, rows `sorted-nested-keys` (`am:458`), `a-mapping-proxy`
   (`types.MappingProxyType({"b": 1, "a": 2})`, stored `'{"a": 2, "b": 1}'`, `am:473`), `unicode-and-nesting`
   (`am:485`): stored text `== json.dumps(dict(payload), sort_keys=True)`, the returned and the re-read `payload`
   equal `dict(payload)`.
7. `test_run_seq_counts_per_run_from_one` (`am:496` moved).
8. `test_an_explicit_run_seq_is_kept_and_the_next_follows_it` (`am:517` moved).
9. `test_a_duplicate_run_seq_of_one_run_is_refused` (`am:527`, `am:219` reshaped): `IntegrityError` matching
   `UNIQUE constraint failed: events\.run_id, events\.run_seq`; the same `run_seq` in another run is stored.
10. `test_insert_refuses_what_the_table_refuses`, rows `no-project-id`, `no-run-id`, `no-ts`, `no-kind` (each `None`;
    `NOT NULL constraint failed: events.<field>`), `a-source-outside-live-and-imported` (`"replayed"`; `CHECK
    constraint failed`), `a-project-with-no-row` (`project_id=999`; `FOREIGN KEY constraint failed`): `IntegrityError`,
    and `head()` is 0 after (`am:543`, `am:560` reshaped; the last row added, Calls flagged 2).
11. `test_seq_is_strictly_increasing_across_runs_and_projects` (`am:566` moved).
12. `test_an_insert_is_seen_elsewhere_only_once_committed` (`am:583` reshaped): inside the writer's block,
    `connection.in_transaction` after `insert`; the observer's `DbEvents` reads `head() == 0` and `read() == []`; after
    `connection.commit()`, `head() == row.seq` and `read() == [row]`.
13. `test_an_insert_outside_a_callers_block_leaves_no_row` (added): `insert` called with no open block returns its row,
    and a later `head()` is 0.
14. `test_a_rolled_back_insert_consumes_no_seq` (`am:596` moved, `am:116` reshaped): the next `seq` and `run_seq` follow
    the committed row, and `sqlite_sequence`'s `events` value is the last `seq`.
15. `test_an_unserialisable_payload_raises_and_inserts_nothing` (`am:613` moved): `TypeError`; `not
    connection.in_transaction`; `head()` unchanged.

`head`, `run_ids`, `has_run`, `read_run`:

16. `test_head_is_the_largest_seq_or_zero` (`am:629`, `am:634` reshaped).
17. `test_run_ids_list_each_run_once_sorted` (`am:645`, `am:650` reshaped): `[]` on an empty table; three runs over
    four kinds and two projects → `["run-a", "run-b", "run-c"]`.
18. `test_has_run_is_true_for_any_row_of_the_run`, rows `an-empty-table` (`False`), `another-run-only` (`False`),
    `a-lease-row` (`True`) (`am:667`, `am:676` reshaped).
19. `test_read_run_returns_every_kind_of_one_run_by_run_seq` (`am:690` moved): run_seq order wins over `seq`.
20. `test_read_run_of_an_unknown_run_is_empty` (`am:710` moved).

`read`:

21. `test_read_returns_the_rows_after_seq_in_order`, rows `after-0` (all), `after-2` (rows 3-5), `after-the-last`
    (`[]`), `past-the-head` (`after_seq=15`, `[]`), `negative` (`-5`, all) (`am:736`, `am:746` reshaped).
22. `test_read_pages_without_gap_or_repeat` (`am:756` moved).
23. `test_read_filters_by_run_and_project`, the six cases of `am:770` as rows (reshaped).

`read_last`:

24. `test_read_last_returns_the_newest_rows_ascending`, rows: `no-bound-no-limit` (all, and equal to `read()`),
    `limit-2`, `limit-1`, `limit-10`, `before-4-is-strict`, `before-5-limit-2` (rows 3, 4), `before-1`, `before-0`,
    `before-1-limit-3`, `before-0-limit-3`, `run-a-limit-1` (row 4), `run-a-limit-2` (rows 1, 4), `project-limit-2`
    (rows 2, 4), `run-a-and-project-limit-5`, `run-c-and-project` (`[]`), `run-a-before-4-limit-5` (row 1)
    (`am:809`, `:819`, `:831`, `:839`, `:853`, `:864` reshaped).

`run_lines`:

25. `test_run_lines_are_the_runs_node_events_by_run_seq` (`am:911` moved): two runs interleaved in `seq`; `run-a`'s
    lines `== [a1.journal_line(), a2.journal_line()]`; `run-b`'s lines have `run_id` `run-b` and `seq`s `[1, 2]`.
26. `test_run_lines_order_by_run_seq_not_insert_order` (`am:953` moved).
27. `test_run_lines_skip_other_kinds_and_are_empty_for_a_run_without_rows` (`am:965` moved).
28. `test_run_lines_name_the_run_and_run_seq_of_a_payload_that_is_not_json` (`am:994` moved): `JournalError`, message
    holds `'run-a'`, `run_seq 7` and `not JSON`; `__cause__` is a `json.JSONDecodeError`.
29. `test_run_lines_raise_validation_error_for_a_row_no_journal_line_can_hold`, rows `payload-array`, `ts-unparseable`,
    `run-seq-zero` (`am:1015` moved).

`read_escalations`:

30. `test_read_escalations_are_only_run_upserts_whose_status_is_escalated`, over `_escalation_mix` (escalations at
    `seq` 2, 5, 8), rows `everything`, `project-p` (2, 8), `project-q` (5), `an-unknown-project` (`[]`), `after-1`
    (2, 5, 8), `after-2` (5, 8), `after-8` (`[]`), `past-the-head` (`[]`) (`am:1063`, `:1073`, `:1093` reshaped).
31. `test_read_escalations_limit_counts_escalations_only` (`am:1108` moved).
32. `test_read_escalations_return_every_row_of_a_run_escalated_twice` (`am:1135` moved).
33. `test_read_escalations_match_the_status_exactly`, the nine rows of `am:1149-1171` (`am:1174` moved).
34. `test_read_escalations_skip_a_row_whose_payload_is_not_json` (`am:1187` moved).

Shared:

35. `test_the_reads_refuse_a_non_positive_limit`, rows `read`, `read_last`, `read_escalations` × `0`, `-1`:
    `ValueError` matching `^limit must be at least 1, got <limit>$` (`am:788`, `:888`, `:1128` reshaped).
36. `test_the_reads_open_no_transaction`, a row per read method called with its filters (`read(limit=2)`, `head()`,
    `read_last(limit=2, before_seq=4, run_id="run-a")`, `read_escalations(after_seq=1, limit=2, project_id=p)`,
    `run_ids()`, `has_run("run-a")`, `read_run("run-a")`, `run_lines("run-a")`): after committed rows, inside the
    writer's block, `connection.in_transaction` is false after the call (`am:794`, `:895`, `:1026`, `:1199`
    reshaped; the `in_transaction` lines of `am:650`, `:667`, `:690`).

#### T3. `tests/modules/runstore/adapters/test_runs_database.py` (tests added; existing ones unchanged)

The `events` DDL tests of `am:88-292` that no existing test proves, on `RunsDatabase` connections, in that file's
shape (`_db`, `_path`, `_project`, `_insert`, `_EVENT_ROW`):

37. `test_the_events_columns_keep_ams_types_and_reference_projects` (`am:88` reshaped): `PRAGMA table_info(events)` as
    `(name, type, notnull, dflt_value, pk)` equals `am:95-109`'s thirteen tuples; `PRAGMA foreign_key_list(events)` is
    `[("project_id", "projects", "id")]`.
38. `test_the_event_indexes_cover_run_and_project_by_seq` (`am:131` reshaped): `events_run_seq` → `[run_id, seq]`,
    `events_project_seq` → `[project_id, seq]`, `sqlite_autoindex_events_1` → `[run_id, run_seq]`.
39. `test_an_update_or_delete_matching_no_event_is_not_an_error` (`am:173` reshaped).
40. `test_the_append_only_triggers_hold_on_another_connection` (`am:185` reshaped): a second `open_db()` connection's
    `UPDATE` and `DELETE` raise `IntegrityError` matching `^events are append-only$`; the row is unchanged.
41. `test_reopening_keeps_one_events_table_its_indexes_and_triggers` (`am:229` reshaped): after two `open_db()`s,
    `sqlite_master`'s `events` objects are exactly `am:75-82`'s six.
42. `test_a_stamped_file_without_events_gains_it`, rows `open_db` / `open_db_for_reading` (`am:261`, `am:277`
    reshaped): a file built with `SCHEMA[:-len(EVENTS)]`, stamped `SCHEMA_VERSION`, holding project `/kept`, opened →
    the six `events` objects exist, `/kept` is still there, `user_version` is `SCHEMA_VERSION`.

### The test map

#### `docs/project/engine-test-map/test_events.md` (new, 67 rows)

Format as `test_journal.md`: title ``# Test map: `am` `tests/store/test_events.py` ``, a `Source:` line (`am` at
`74cc2a0`, `tests/store/test_events.py`, card `3a2200ef`), `## Findings`, `## Where each name went`, `## Tests`
(columns `am test | verdict | unlit test | note`) with aliases `D` = `tests/modules/runstore/domain/test_event_row.py`,
`T` = `tests/modules/runstore/adapters/test_db_events.py`, `R` = `tests/modules/runstore/adapters/test_runs_database.py`,
and `## Added`. One row per `am` test function, `name:line`, a parametrized function one row:

| `am` tests | verdict | `unlit` test |
|---|---|---|
| `:88`, `:131`, `:173`, `:185`, `:229`, `:261`, `:277` | reshaped | `R` 37-42 |
| `:147`, `:161` | reshaped | the two rows of `R::test_events_are_append_only` (existing) |
| `:211` | moved | `R::test_check_constraints_refuse_unknown_values`, row `an event source other than live or imported is refused` (existing) |
| `:116` | reshaped | `T` 14 |
| `:204` | reshaped | `T` 4 (`live` minimal row, `imported` full row) |
| `:219`, `:527` | reshaped | `T` 9 |
| `:394`, `:446`, `:496`, `:517`, `:566`, `:596`, `:613` | moved | `T` 4, 5, 7, 8, 11, 14, 15 |
| `:458`, `:473`, `:485` | reshaped | rows of `T` 6 |
| `:543`, `:560` | reshaped | rows of `T` 10 |
| `:583` | reshaped | `T` 12 |
| `:629`, `:634`, `:645`, `:650`, `:667`, `:676` | reshaped | `T` 16, 17, 18 |
| `:690`, `:710`, `:756`, `:911`, `:953`, `:965`, `:994`, `:1015`, `:1108`, `:1135`, `:1174`, `:1187` | moved | `T` 19, 20, 22, 25-29, 31-34 |
| `:736`, `:746`, `:770` | reshaped | rows of `T` 21, 23 |
| `:809`, `:819`, `:831`, `:839`, `:853`, `:864` | reshaped | rows of `T` 24 |
| `:1063`, `:1073`, `:1093` | reshaped | rows of `T` 30 |
| `:788`, `:888`, `:1128` | reshaped | rows of `T` 35 |
| `:794`, `:895`, `:1026`, `:1199` | reshaped | rows of `T` 36 |
| `:296`, `:360`, `:373` | left | source scans of `am`'s package (leaf module, imports, never commits): `xarch check --strict` holds placement and imports, `unlit` has no `store` package; "never commits" is proved in part by `T` 12 and 13, not by a source scan |

The table groups rows for this spec only; the map names each test in full. Expected counts: Tests 67, Mapped 64,
Left 3, Added 4 (`D` 1, 2, 3; `T` 13). The implementer recounts from the finished table.

*Where each name went*: `EventRow` → `domain/event_row.py`; `journal_line` → `EventRow.journal_line`;
`_event_from_row` → private in `adapters/db_events.py`; `insert`, `read`, `read_last`, `read_escalations`, `head`,
`run_ids`, `has_run`, `read_run`, `run_lines` → `DbEvents` methods; the `conns` fixture → two `SqliteClient`s on one
file with `Migration(1, SCHEMA)`; `project_id` / `other_project_id` → `_project(connection, "/repo")` /
`"/other-repo"`; `_insert`, `_raw_insert`, `_raw_node_row`, `_five_rows`, `_escalation_mix` → test-local helpers of
`T`; the events DDL → `unlit/infra/sql/tables/events.py` (card 03.2.1.2).

Findings:

1. No production code uses `DbEvents` yet (in `am` its callers are `store/writer.py` and `cli.py`'s read side, later
   cards); it has no port, and the card that first uses it adds one. None, by design.
2. `DbEvents` takes the `SqliteClient`, not a connection, because an adapter must import an `infra/` client; it works
   on the calling thread's connection and joins the caller's transaction, as `DbProjects` does. Alone, an insert is
   rolled back (`T` 13). Flagged for the maintainer.
3. `SqliteClient` turns foreign keys on; `am`'s `open_db` (and `RunsDatabase`) never did. Through `DbEvents` on a
   `SqliteClient`, an event naming no `projects` row is refused (`T` 10, `a-project-with-no-row`); `am` stored it. No
   `am` caller does this (each resolves its project first). Flagged for the maintainer.
4. No test proves `DbEvents` on the connection `RunsDatabase.open_db` returns, the one the writer will hold; this
   joins `test_db.md` Finding 4. The card that brings over `store/writer.py`.
5. `journal_line` is `EventRow.journal_line`, a method, because `domain/` holds no top-level function. None, by design.
6. Three source-scan tests are left; `xarch check --strict` holds what they held. None, by design.

#### `docs/project/engine-test-map/README.md`

- Milestone 2 table: add `| [test_events.md](test_events.md) | \`tests/store/test_events.py\` | \`3a2200ef\` | 67 |
  64 | 3 | 4 |` (the recounted numbers).
- Milestone 2 findings: a **test_events.md** block with Findings 1-6, numbered on from 32, one line each with its link,
  in the style of the blocks above it.
- *Not yet brought over*, sources: drop `events` from the milestone-2 `store/{...}.py` list; the sentence under the
  table adds that milestone 2 brought over `store/events.py` in full.
- *Not yet brought over*, test files: drop `events` from the milestone-2 `tests/store/test_{...}.py` list.

### Hand-off to the planner

Suggested tasks, each ending with all three gates green; run `uv run xarch where` on each new path first:

1. `EventRow` with `journal_line` (B1) and T1.
2. `DbEvents` (B2) with T2.
3. The DDL tests T3 in `test_runs_database.py`.
4. The maps: `test_events.md` and `README.md`.

Docstrings state contracts only; no `#` comments; lines within 140 characters (`ruff`). After each task run `xarch
check --strict`: a file no test reaches is `weak`, and a method that only forwards is `weak` too (`pass-through` covers
`adapters/`), so each `DbEvents` method runs its own SQL. The `no-duplicates` guard (4 statements) may flag the three
`limit` checks or the filter building of `read`/`read_last`/`read_escalations`: a private helper in `db_events.py`
that raises the `ValueError` is the fix, behaviour unchanged.

#### Review focus candidates

1. `read_last` returns the newest rows ascending, and filters narrow before the limit counts (`T` 24).
2. `read_escalations`: exact top-level string `"escalated"` on `run_upsert` only; a non-JSON payload is skipped; the
   limit counts escalations only (`T` 30-34).
3. `run_lines` and `read_run` order by `run_seq`, not `seq` (`T` 19, 26).
4. An unserialisable payload runs no SQL and leaves no transaction open (`T` 15).
5. `insert`'s default `run_seq` is per run, from 1, and follows an explicit one (`T` 7, 8).

### Out of scope

- `store/writer.py`, `store/replay.py`, `store/queries.py`, the CLI read side, and any port or `bootstrap/` wiring of
  `DbEvents`: later cards of story S2 and beyond.
- Changing the `events` DDL, `RunsDatabase`, `SqliteClient`, `DbProjects` or `domain/journal.py`.
- `export`, `migrate`, `store/legacy.py` (they call `store_events` in `am`): not brought over.
- Handing `EventRow` out through `contract/` or `domain/published.py`: the card whose other module first names it.
- Any change to the profile, `tests/scenario/`, `tests/architecture/test_rules.py`, `pyproject.toml`, or the `am`
  checkout.

### Calls flagged for the maintainer

1. **The ten functions become `DbEvents`, a class over `SqliteClient`.** Forced by `parts.adapters.imports.must` and
   `parts.adapters.holds` (probed). Semantics follow `DbProjects`: the caller's open connection inside its `connect()`
   block, never a commit.
2. **Foreign keys.** `SqliteClient` enforces `events.project_id REFERENCES projects(id)`; `am` did not. Pinned by `T`
   10; if the maintainer wants `am`'s behaviour, the writer card's connection decides it.
3. **The DDL tests land in `test_runs_database.py`**, beside the schema's other tests, not in `test_db_events.py`.

## File map

| File | Task | What |
|---|---|---|
| `unlit/modules/runstore/domain/event_row.py` (create) | 1 | `EventRow`, `EventRow.journal_line()` |
| `tests/modules/runstore/domain/test_event_row.py` (create) | 1 | T1: 3 test functions |
| `unlit/modules/runstore/adapters/db_events.py` (create) | 2 | `DbEvents`, `_check_limit`, `_narrowed`, `_event_from_row` |
| `tests/modules/runstore/adapters/test_db_events.py` (create) | 2 | T2: 35 test functions |
| `tests/modules/runstore/adapters/test_runs_database.py` (modify) | 3 | T3: 6 test functions, 4 helpers, 1 constant, 1 import |
| `docs/project/engine-test-map/test_events.md` (create) | 4 | the map, 67 rows |
| `docs/project/engine-test-map/README.md` (modify) | 4 | the table row, findings 32-37, *Not yet brought over* |

---

### Task 1: `EventRow` and its journal line (domain)

**Files:**
- Create: `unlit/modules/runstore/domain/event_row.py`
- Test: `tests/modules/runstore/domain/test_event_row.py`

**Interfaces:**
- Consumes: `JournalLine` from `unlit/modules/runstore/domain/journal.py` (a `pydantic` model: `seq: int > 0`,
  `ts: datetime`, `run_id: str` non-empty, `event: EventKind`, `story`, `card`, `phase: str | None`,
  `attempt: int | None`, `payload: dict[str, Any]`; static method `JournalLine.ts_text(ts: datetime) -> str`).
- Produces: `EventRow` (frozen dataclass, fields in order `seq: int, project_id: int, run_id: str, run_seq: int,
  ts: str, kind: str, story_id: str | None, card_id: str | None, phase: str | None, attempt: int | None, schema: int,
  payload: dict[str, Any], source: str`, no defaults) and `EventRow.journal_line(self) -> JournalLine`. Task 2 builds
  `EventRow`s from rows and calls `journal_line()`.

- [ ] **Step 1: Check the placement**

Run: `uv run xarch where unlit/modules/runstore/domain/event_row.py && uv run xarch where tests/modules/runstore/domain/test_event_row.py`
Expected: `part: domain/ in module 'runstore'` (libraries `pydantic`) and `kind: test, unit tier`.

- [ ] **Step 2: Write the failing test**

Create `tests/modules/runstore/domain/test_event_row.py`:

```python
import dataclasses
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.journal import JournalLine

_ROW = EventRow(
    seq=9,
    project_id=1,
    run_id="run-a",
    run_seq=2,
    ts=JournalLine.ts_text(datetime(2026, 10, 7, 12, 0, 0, 123456, tzinfo=UTC)),
    kind="attempt_upsert",
    story_id="s",
    card_id="c",
    phase="implement",
    attempt=1,
    schema=1,
    payload={"n": 1},
    source="live",
)


def test_journal_line_is_the_event_as_a_journal_line():
    line = _ROW.journal_line()
    expected = JournalLine(
        seq=2, ts=_ROW.ts, run_id="run-a", event="attempt_upsert", story="s", card="c", phase="implement", attempt=1,
        payload={"n": 1},
    )
    assert (line, JournalLine.ts_text(line.ts)) == (expected, _ROW.ts)


@pytest.mark.parametrize("changes", [
    pytest.param({"kind": "phase_started"}, id="a-kind-outside-event-kind"),
    pytest.param({"run_seq": 0}, id="run-seq-zero"),
    pytest.param({"run_id": ""}, id="an-empty-run-id"),
    pytest.param({"ts": "not a time"}, id="a-ts-that-is-no-time"),
])
def test_journal_line_refuses_what_a_journal_line_refuses(changes: dict[str, object]):
    row = dataclasses.replace(_ROW, **changes)
    with pytest.raises(ValidationError):
        row.journal_line()


def test_an_event_row_is_frozen():
    with pytest.raises(dataclasses.FrozenInstanceError):
        _ROW.seq = 10
```

- [ ] **Step 3: Run it to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/domain/test_event_row.py`
Expected: FAIL, collection error `ModuleNotFoundError: No module named 'unlit.modules.runstore.domain.event_row'`.

- [ ] **Step 4: Write the implementation**

Create `unlit/modules/runstore/domain/event_row.py`:

```python
from dataclasses import dataclass
from typing import Any

from unlit.modules.runstore.domain.journal import JournalLine


@dataclass(frozen=True)
class EventRow:
    """One row of `events`. `ts` is the text it was stored with; `payload` is the decoded JSON object."""

    seq: int
    project_id: int
    run_id: str
    run_seq: int
    ts: str
    kind: str
    story_id: str | None
    card_id: str | None
    phase: str | None
    attempt: int | None
    schema: int
    payload: dict[str, Any]
    source: str

    def journal_line(self) -> JournalLine:
        """The journal line this event is: its `run_seq` is the line's `seq` and its `kind` the line's `event`; `ts`,
        coordinates and payload are the event's own, unchanged. A field `JournalLine` refuses raises pydantic's
        `ValidationError`."""
        return JournalLine(
            seq=self.run_seq,
            ts=self.ts,
            run_id=self.run_id,
            event=self.kind,
            story=self.story_id,
            card=self.card_id,
            phase=self.phase,
            attempt=self.attempt,
            payload=self.payload,
        )
```

- [ ] **Step 5: Run the test to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/domain/test_event_row.py`
Expected: `6 passed`.

- [ ] **Step 6: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: `pytest` all pass, `ruff` prints `All checks passed!`, `xarch` prints `OK: no violations` with no `strict:` line.

If `xarch` reports `event_row.py` as a file no unit test reaches, the test file is not where `xarch where` said:
move it, do not change the profile.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runstore/domain/event_row.py tests/modules/runstore/domain/test_event_row.py
git commit -m "runstore: EventRow, the events row value, and its journal line (3a2200ef)"
```

---

### Task 2: `DbEvents`, the `events` table's reads and insert (adapter)

**Files:**
- Create: `unlit/modules/runstore/adapters/db_events.py`
- Test: `tests/modules/runstore/adapters/test_db_events.py`

**Interfaces:**
- Consumes: `EventRow` and `EventRow.journal_line()` (Task 1); `SqliteClient(path, migrations)` and
  `Migration(version, statements)` from `unlit/infra/sql/client.py` (`connect()` is a context manager yielding the
  calling thread's `sqlite3.Connection`, rows as `sqlite3.Row`, foreign keys on; the outermost block rolls back an open
  transaction on exit); `SCHEMA` from `unlit/modules/runstore/adapters/runs_database.py`; `NODE_KINDS`, `JournalLine`
  from `unlit/modules/runstore/domain/journal.py`; `JournalError` from `unlit/modules/runstore/domain/errors.py`.
- Produces: `DbEvents(store: SqliteClient)` with
  `insert(self, *, project_id: int, run_id: str, ts: str, kind: str, payload: Mapping[str, Any], source: str,
  story_id: str | None = None, card_id: str | None = None, phase: str | None = None, attempt: int | None = None,
  schema: int = 1, run_seq: int | None = None) -> EventRow`,
  `read(self, *, after_seq: int = 0, limit: int | None = None, run_id: str | None = None, project_id: int | None = None) -> list[EventRow]`,
  `read_last(self, *, limit: int | None = None, before_seq: int | None = None, run_id: str | None = None, project_id: int | None = None) -> list[EventRow]`,
  `read_escalations(self, *, after_seq: int = 0, limit: int | None = None, project_id: int | None = None) -> list[EventRow]`,
  `head(self) -> int`, `run_ids(self) -> list[str]`, `has_run(self, run_id: str) -> bool`,
  `read_run(self, run_id: str) -> list[EventRow]`, `run_lines(self, run_id: str) -> list[JournalLine]`.
  No later task in this card calls it; later cards (the writer, the CLI read side) will.

- [ ] **Step 1: Check the placement**

Run: `uv run xarch where unlit/modules/runstore/adapters/db_events.py && uv run xarch where tests/modules/runstore/adapters/test_db_events.py`
Expected: `part: adapters/ in module 'runstore'` (may import `infra/`) and `kind: test, unit tier`.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/runstore/adapters/test_db_events.py`. Each test builds its own file, so `seq` runs from 1 and
the project ids are `P` and `Q`; `_five_rows` asserts its `seq`s are `[1, 2, 3, 4, 5]`, so a table can name a row by
its index (`ALL` is every index). `_raw_insert` writes `payload` text verbatim: what `insert`, which serialises, cannot
write.

```python
import json
import sqlite3
import types
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from unlit.infra.sql.client import Migration, SqliteClient
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.runs_database import SCHEMA
from unlit.modules.runstore.domain.errors import JournalError
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.journal import JournalLine

TS = "2026-10-07T12:00:00+00:00"

NODE_TS = JournalLine.ts_text(datetime(2026, 10, 7, 12, 0, 0, 123456, tzinfo=UTC))

P, Q = 1, 2

ALL = [0, 1, 2, 3, 4]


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
    assert found == (P, Q)
    return found


def _fields(project_id: int) -> dict[str, Any]:
    return {"project_id": project_id, "run_id": "run-a", "ts": TS, "kind": "phase_started", "payload": {"n": 1}, "source": "live"}


def _insert(events: DbEvents, project_id: int, **overrides: Any) -> EventRow:
    return events.insert(**(_fields(project_id) | overrides))


def _raw_insert(
    connection: sqlite3.Connection,
    project_id: int,
    *,
    run_id: str = "run-a",
    run_seq: int = 1,
    ts: str = NODE_TS,
    kind: str = "run_upsert",
    payload: str = '{"id": "run-a"}',
    source: str = "live",
) -> int:
    return connection.execute(
        "INSERT INTO events (project_id, run_id, run_seq, ts, kind, payload, source) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (project_id, run_id, run_seq, ts, kind, payload, source),
    ).lastrowid


def _inserted(events: DbEvents, rows: list[tuple[str, int, str]]) -> list[EventRow]:
    return [_insert(events, project, run_id=run, kind=kind) for run, project, kind in rows]


def _five_rows(events: DbEvents, connection: sqlite3.Connection) -> list[EventRow]:
    order = [("run-a", P), ("run-b", P), ("run-c", Q), ("run-a", P), ("run-c", Q)]
    rows = [_insert(events, project, run_id=run) for run, project in order]
    connection.commit()
    assert [row.seq for row in rows] == [1, 2, 3, 4, 5]
    return rows


def _escalation_mix(events: DbEvents, connection: sqlite3.Connection) -> list[EventRow]:
    specs = [
        ("run-a", P, "run_upsert", {"status": "running"}),
        ("run-a", P, "run_upsert", {"status": "escalated"}),
        ("run-a", P, "story_upsert", {"status": "escalated"}),
        ("run-b", Q, "subtask_upsert", {"status": "escalated"}),
        ("run-b", Q, "run_upsert", {"status": "escalated"}),
        ("run-b", Q, "phase_upsert", {"status": "escalated"}),
        ("run-c", P, "attempt_upsert", {"status": "escalated"}),
        ("run-c", P, "run_upsert", {"status": "escalated"}),
        ("run-c", P, "run_upsert", {"status": "done"}),
        ("run-a", P, "lease_acquired", {"status": "escalated"}),
    ]
    rows = [_insert(events, project, run_id=run, kind=kind, payload=payload) for run, project, kind, payload in specs]
    connection.commit()
    return rows


def _picked(rows: list[EventRow], indexes: list[int]) -> list[EventRow]:
    return [rows[index] for index in indexes]


def _pages(events: DbEvents, size: int) -> list[list[EventRow]]:
    pages: list[list[EventRow]] = []
    after = 0
    while page := events.read(after_seq=after, limit=size):
        pages.append(page)
        after = page[-1].seq
    return pages


def _stored(connection: sqlite3.Connection, column: str) -> list[object]:
    return [row[0] for row in connection.execute(f"SELECT {column} FROM events ORDER BY seq")]


def test_insert_returns_the_stored_row(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        minimal = _insert(events, project_id)
        full = events.insert(
            project_id=project_id,
            run_id="run-a",
            ts=TS,
            kind="attempt_finished",
            payload={"exit_code": 0},
            source="imported",
            story_id="story-1",
            card_id="card-1",
            phase="plan",
            attempt=2,
            schema=3,
        )
        read = events.read()
    expected_minimal = EventRow(
        seq=1, project_id=project_id, run_id="run-a", run_seq=1, ts=TS, kind="phase_started", story_id=None,
        card_id=None, phase=None, attempt=None, schema=1, payload={"n": 1}, source="live",
    )
    expected_full = EventRow(
        seq=2, project_id=project_id, run_id="run-a", run_seq=2, ts=TS, kind="attempt_finished", story_id="story-1",
        card_id="card-1", phase="plan", attempt=2, schema=3, payload={"exit_code": 0}, source="imported",
    )
    assert (minimal, full, read) == (expected_minimal, expected_full, [expected_minimal, expected_full])


def test_insert_stores_ts_verbatim(tmp_path: Path):
    stamps = ["2026-10-07T12:00:00.123456+00:00", "2026-10-07T12:00:00Z"]
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        returned = [_insert(events, project_id, ts=stamp).ts for stamp in stamps]
        stored = _stored(connection, "ts")
        read = [row.ts for row in events.read()]
    assert (returned, stored, read) == (stamps, stamps, stamps)


@pytest.mark.parametrize("payload", [
    pytest.param({"zeta": 1, "alpha": {"y": 2, "b": 3}, "mid": [3, 1]}, id="sorted-nested-keys"),
    pytest.param(types.MappingProxyType({"b": 1, "a": 2}), id="a-mapping-proxy"),
    pytest.param({"title": "café ✓ 事件", "items": [{"k": None}, [1, 2.5, True]]}, id="unicode-and-nesting"),
])
def test_insert_stores_the_payload_as_sorted_json(tmp_path: Path, payload: dict[str, Any]):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        row = _insert(events, _project(connection, "/repo"), payload=payload)
        stored = _stored(connection, "payload")
        read = events.read()[0].payload
    assert (stored, row.payload, read) == ([json.dumps(dict(payload), sort_keys=True)], dict(payload), dict(payload))


def test_run_seq_counts_per_run_from_one(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        _projects(connection)
        rows = _inserted(events, [
            ("run-a", P, "phase_started"), ("run-b", Q, "phase_started"), ("run-a", P, "phase_started"),
            ("run-b", Q, "phase_started"), ("run-a", P, "phase_started"),
        ])
    assert [(row.run_id, row.run_seq) for row in rows] == [("run-a", 1), ("run-b", 1), ("run-a", 2), ("run-b", 2), ("run-a", 3)]


def test_an_explicit_run_seq_is_kept_and_the_next_follows_it(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        kept = _insert(events, project_id, run_seq=7)
        following = _insert(events, project_id)
    assert (kept.run_seq, following.run_seq) == (7, 8)


def test_a_duplicate_run_seq_of_one_run_is_refused(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        _insert(events, project_id, run_id="run-a", run_seq=4)
        with pytest.raises(sqlite3.IntegrityError, match=r"UNIQUE constraint failed: events\.run_id, events\.run_seq"):
            _insert(events, project_id, run_id="run-a", run_seq=4)
        elsewhere = _insert(events, project_id, run_id="run-b", run_seq=4)
        read = [(row.run_id, row.run_seq) for row in events.read()]
    assert (elsewhere.run_seq, read) == (4, [("run-a", 4), ("run-b", 4)])


@pytest.mark.parametrize("changes, message", [
    pytest.param({"project_id": None}, "NOT NULL constraint failed: events.project_id", id="no-project-id"),
    pytest.param({"run_id": None}, "NOT NULL constraint failed: events.run_id", id="no-run-id"),
    pytest.param({"ts": None}, "NOT NULL constraint failed: events.ts", id="no-ts"),
    pytest.param({"kind": None}, "NOT NULL constraint failed: events.kind", id="no-kind"),
    pytest.param({"source": "replayed"}, "CHECK constraint failed", id="a-source-outside-live-and-imported"),
    pytest.param({"project_id": 999}, "FOREIGN KEY constraint failed", id="a-project-with-no-row"),
])
def test_insert_refuses_what_the_table_refuses(tmp_path: Path, changes: dict[str, object], message: str):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        with pytest.raises(sqlite3.IntegrityError, match=message):
            events.insert(**(_fields(project_id) | changes))
        head = events.head()
    assert head == 0


def test_seq_is_strictly_increasing_across_runs_and_projects(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        _projects(connection)
        rows = _inserted(events, [
            ("run-a", P, "phase_started"), ("run-c", Q, "phase_started"), ("run-b", P, "phase_started"),
            ("run-c", Q, "phase_started"), ("run-a", P, "phase_started"),
        ])
    seqs = [row.seq for row in rows]
    assert seqs == sorted(set(seqs))


def test_an_insert_is_seen_elsewhere_only_once_committed(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    theirs = DbEvents(observer)
    with writer.connect() as connection:
        row = _insert(DbEvents(writer), _project(connection, "/repo"))
        open_after_insert = connection.in_transaction
        own = (DbEvents(writer).head(), DbEvents(writer).read_run("run-a"))
        before = (theirs.head(), theirs.read())
        connection.commit()
        after = (theirs.head(), theirs.read())
    assert (open_after_insert, own, before, after) == (True, (row.seq, [row]), (0, []), (row.seq, [row]))


def test_an_insert_outside_a_callers_block_leaves_no_row(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    with writer.connect() as connection:
        project_id = _project(connection, "/repo")
        connection.commit()
    row = _insert(DbEvents(writer), project_id)
    assert (row.seq, DbEvents(writer).head(), DbEvents(observer).head()) == (1, 0, 0)


def test_a_rolled_back_insert_consumes_no_seq(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        first = _insert(events, project_id)
        connection.commit()
        _insert(events, project_id)
        connection.rollback()
        second = _insert(events, project_id)
        connection.commit()
        sequence = connection.execute("SELECT seq FROM sqlite_sequence WHERE name = 'events'").fetchone()[0]
    assert ((second.seq, second.run_seq), sequence) == ((first.seq + 1, first.run_seq + 1), second.seq)


def test_an_unserialisable_payload_raises_and_inserts_nothing(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        before = _insert(events, project_id).seq
        connection.commit()
        with pytest.raises(TypeError):
            _insert(events, project_id, payload={"x": object()})
        open_after = connection.in_transaction
        head = events.head()
    assert (open_after, head) == (False, before)


def test_an_unserialisable_payload_creates_no_database_file(tmp_path: Path):
    path = tmp_path / "runs.db"
    with pytest.raises(TypeError):
        _insert(DbEvents(_client(path)), P, payload={"x": object()})
    assert path.exists() is False


def test_head_is_the_largest_seq_or_zero(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        empty = events.head()
        _projects(connection)
        _insert(events, P, run_id="run-a")
        last = _insert(events, Q, run_id="run-b")
        head = events.head()
    assert (empty, head) == (0, last.seq)


def test_run_ids_list_each_run_once_sorted(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        empty = events.run_ids()
        _projects(connection)
        _inserted(events, [
            ("run-c", P, "phase_upsert"), ("run-a", Q, "run_upsert"), ("run-b", P, "lease_acquired"),
            ("run-c", P, "attempt_upsert"),
        ])
        connection.commit()
        found = events.run_ids()
    assert (empty, found) == ([], ["run-a", "run-b", "run-c"])


@pytest.mark.parametrize("rows, expected", [
    pytest.param([], False, id="an-empty-table"),
    pytest.param([("run-b", P, "run_upsert")], False, id="another-run-only"),
    pytest.param([("run-a", P, "lease_acquired")], True, id="a-lease-row"),
])
def test_has_run_is_true_for_any_row_of_the_run(tmp_path: Path, rows: list[tuple[str, int, str]], expected: bool):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        _projects(connection)
        _inserted(events, rows)
        connection.commit()
        found = events.has_run("run-a")
    assert found is expected


def test_read_run_returns_every_kind_of_one_run_by_run_seq(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        _projects(connection)
        third = _insert(events, P, run_id="run-a", kind="lease_acquired", run_seq=3)
        _insert(events, Q, run_id="run-b", kind="run_upsert")
        first = _insert(events, P, run_id="run-a", kind="run_upsert", run_seq=1)
        second = _insert(events, P, run_id="run-a", kind="phase_upsert", run_seq=2)
        _insert(events, Q, run_id="run-b", kind="story_upsert")
        connection.commit()
        found = events.read_run("run-a")
    assert (found, third.seq < first.seq) == ([first, second, third], True)


def test_read_run_of_an_unknown_run_is_empty(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        empty = events.read_run("run-a")
        _insert(events, _project(connection, "/repo"), run_id="run-b")
        connection.commit()
        other_run_only = events.read_run("run-a")
    assert (empty, other_run_only) == ([], [])


@pytest.mark.parametrize("after_seq, expected", [
    pytest.param(0, ALL, id="after-0"),
    pytest.param(2, [2, 3, 4], id="after-2"),
    pytest.param(5, [], id="after-the-last"),
    pytest.param(15, [], id="past-the-head"),
    pytest.param(-5, ALL, id="negative"),
])
def test_read_returns_the_rows_after_seq_in_order(tmp_path: Path, after_seq: int, expected: list[int]):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        _projects(connection)
        rows = _five_rows(events, connection)
        found = events.read(after_seq=after_seq)
    assert found == _picked(rows, expected)


def test_read_pages_without_gap_or_repeat(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        _projects(connection)
        rows = _five_rows(events, connection)
        pages = _pages(events, 2)
    assert ([len(page) for page in pages], [row for page in pages for row in page]) == ([2, 2, 1], rows)


@pytest.mark.parametrize("arguments, expected", [
    pytest.param({"run_id": "run-a"}, [0, 3], id="run-a"),
    pytest.param({"project_id": Q}, [2, 4], id="the-other-project"),
    pytest.param({"project_id": P}, [0, 1, 3], id="the-project"),
    pytest.param({"run_id": "run-c", "project_id": P}, [], id="run-c-and-the-project"),
    pytest.param({"run_id": "run-a", "project_id": P}, [0, 3], id="run-a-and-the-project"),
    pytest.param({"run_id": "run-a", "after_seq": 1, "limit": 1}, [3], id="run-a-after-1-limit-1"),
])
def test_read_filters_by_run_and_project(tmp_path: Path, arguments: dict[str, Any], expected: list[int]):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        _projects(connection)
        rows = _five_rows(events, connection)
        found = events.read(**arguments)
    assert found == _picked(rows, expected)


@pytest.mark.parametrize("arguments, expected", [
    pytest.param({}, ALL, id="no-bound-no-limit"),
    pytest.param({"limit": 2}, [3, 4], id="limit-2"),
    pytest.param({"limit": 1}, [4], id="limit-1"),
    pytest.param({"limit": 10}, ALL, id="limit-10"),
    pytest.param({"before_seq": 4}, [0, 1, 2], id="before-4-is-strict"),
    pytest.param({"before_seq": 5, "limit": 2}, [2, 3], id="before-5-limit-2"),
    pytest.param({"before_seq": 1}, [], id="before-1"),
    pytest.param({"before_seq": 0}, [], id="before-0"),
    pytest.param({"before_seq": 1, "limit": 3}, [], id="before-1-limit-3"),
    pytest.param({"before_seq": 0, "limit": 3}, [], id="before-0-limit-3"),
    pytest.param({"run_id": "run-a", "limit": 1}, [3], id="run-a-limit-1"),
    pytest.param({"run_id": "run-a", "limit": 2}, [0, 3], id="run-a-limit-2"),
    pytest.param({"project_id": P, "limit": 2}, [1, 3], id="project-limit-2"),
    pytest.param({"run_id": "run-a", "project_id": P, "limit": 5}, [0, 3], id="run-a-and-project-limit-5"),
    pytest.param({"run_id": "run-c", "project_id": P}, [], id="run-c-and-project"),
    pytest.param({"run_id": "run-a", "before_seq": 4, "limit": 5}, [0], id="run-a-before-4-limit-5"),
])
def test_read_last_returns_the_newest_rows_ascending(tmp_path: Path, arguments: dict[str, Any], expected: list[int]):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        _projects(connection)
        rows = _five_rows(events, connection)
        found = events.read_last(**arguments)
        everything = events.read()
    assert (found, everything) == (_picked(rows, expected), rows)


def test_run_lines_are_the_runs_node_events_by_run_seq(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        a1 = _insert(events, project_id, run_id="run-a", kind="run_upsert", ts=NODE_TS, payload={"id": "run-a"})
        _insert(events, project_id, run_id="run-b", kind="run_upsert", ts=NODE_TS, payload={"id": "run-b"})
        a2 = _insert(
            events, project_id, run_id="run-a", kind="attempt_upsert", ts=NODE_TS, payload={"n": 1}, story_id="s",
            card_id="c", phase="implement", attempt=1,
        )
        _insert(events, project_id, run_id="run-b", kind="story_upsert", ts=NODE_TS, payload={"card_id": "s"}, story_id="s")
        connection.commit()
        run_a = events.run_lines("run-a")
        run_b = events.run_lines("run-b")
    assert (run_a, [(line.run_id, line.seq) for line in run_b]) == (
        [a1.journal_line(), a2.journal_line()], [("run-b", 1), ("run-b", 2)])


def test_run_lines_order_by_run_seq_not_insert_order(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        _insert(events, project_id, kind="story_upsert", ts=NODE_TS, payload={"card_id": "s"}, story_id="s", run_seq=2)
        _insert(events, project_id, kind="run_upsert", ts=NODE_TS, payload={"id": "run-a"}, run_seq=1)
        connection.commit()
        found = [line.event for line in events.run_lines("run-a")]
    assert found == ["run_upsert", "story_upsert"]


def test_run_lines_skip_other_kinds_and_are_empty_for_a_run_without_rows(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        _insert(events, project_id, kind="lease_acquired", payload={"token": "t1"})
        kept = _insert(events, project_id, kind="run_upsert", ts=NODE_TS, payload={"id": "run-a"})
        _insert(events, project_id, kind="phase_started")
        connection.commit()
        found = (events.run_lines("run-a"), events.run_lines("run-never"))
    assert found == ([kept.journal_line()], [])


def test_run_lines_name_the_run_and_run_seq_of_a_payload_that_is_not_json(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        _raw_insert(connection, project_id, run_seq=1)
        _raw_insert(connection, project_id, run_seq=7, payload="{not json")
        connection.commit()
        with pytest.raises(JournalError) as caught:
            events.run_lines("run-a")
    message = str(caught.value)
    assert ("'run-a'" in message, "run_seq 7" in message, "not JSON" in message, type(caught.value.__cause__)) == (
        True, True, True, json.JSONDecodeError)


def test_run_lines_never_read_a_row_of_another_kind(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        _raw_insert(connection, project_id, run_seq=1, kind="lease_acquired", payload="{not json")
        _raw_insert(connection, project_id, run_seq=2)
        connection.commit()
        found = [(line.seq, line.event) for line in events.run_lines("run-a")]
    assert found == [(2, "run_upsert")]


@pytest.mark.parametrize("overrides", [
    pytest.param({"payload": "[1, 2]"}, id="payload-array"),
    pytest.param({"ts": "not a time"}, id="ts-unparseable"),
    pytest.param({"run_seq": 0}, id="run-seq-zero"),
])
def test_run_lines_raise_validation_error_for_a_row_no_journal_line_can_hold(tmp_path: Path, overrides: dict[str, Any]):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        _raw_insert(connection, _project(connection, "/repo"), **overrides)
        connection.commit()
        with pytest.raises(ValidationError):
            events.run_lines("run-a")


@pytest.mark.parametrize("arguments, expected", [
    pytest.param({}, [1, 4, 7], id="everything"),
    pytest.param({"project_id": P}, [1, 7], id="project-p"),
    pytest.param({"project_id": Q}, [4], id="project-q"),
    pytest.param({"project_id": Q + 100}, [], id="an-unknown-project"),
    pytest.param({"after_seq": 1}, [1, 4, 7], id="after-1"),
    pytest.param({"after_seq": 2}, [4, 7], id="after-2"),
    pytest.param({"after_seq": 8}, [], id="after-8"),
    pytest.param({"after_seq": 20}, [], id="past-the-head"),
])
def test_read_escalations_are_only_run_upserts_whose_status_is_escalated(
    tmp_path: Path, arguments: dict[str, Any], expected: list[int]
):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        _projects(connection)
        rows = _escalation_mix(events, connection)
        found = events.read_escalations(**arguments)
    assert found == _picked(rows, expected)


def test_read_escalations_limit_counts_escalations_only(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        _inserted(events, [("run-a", project_id, "run_upsert")] * 20)
        escalations = [
            _insert(events, project_id, run_id=run, kind="run_upsert", payload={"status": "escalated"})
            for run in ("run-x", "run-y", "run-z")
        ]
        connection.commit()
        found = (
            events.read_escalations(limit=2),
            events.read_escalations(after_seq=escalations[0].seq, limit=1),
            events.read_escalations(limit=10),
        )
    assert found == (escalations[:2], [escalations[1]], escalations)


def test_read_escalations_return_every_row_of_a_run_escalated_twice(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        first = _insert(events, project_id, kind="run_upsert", payload={"status": "escalated"})
        _insert(events, project_id, kind="phase_upsert", payload={"status": "running"})
        second = _insert(events, project_id, kind="run_upsert", payload={"status": "escalated", "note": "again"})
        connection.commit()
        found = (events.read_escalations(), events.read_escalations(after_seq=first.seq))
    assert found == ([first, second], [second])


@pytest.mark.parametrize("payload", [
    pytest.param({}, id="no-status"),
    pytest.param({"status": None}, id="null"),
    pytest.param({"status": "Escalated"}, id="capitalised"),
    pytest.param({"status": "ESCALATED"}, id="upper"),
    pytest.param({"status": "escalated "}, id="trailing-space"),
    pytest.param({"status": ["escalated"]}, id="list"),
    pytest.param({"status": {"value": "escalated"}}, id="object"),
    pytest.param({"status": True}, id="bool"),
    pytest.param({"run": {"status": "escalated"}}, id="nested"),
])
def test_read_escalations_match_the_status_exactly(tmp_path: Path, payload: dict[str, Any]):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        _insert(events, project_id, kind="run_upsert", payload=payload)
        match = _insert(events, project_id, run_id="run-b", kind="run_upsert", payload={"status": "escalated"})
        connection.commit()
        found = events.read_escalations()
    assert found == [match]


@pytest.mark.parametrize("payload", [
    pytest.param("{not json", id="not-json"),
    pytest.param('["escalated"]', id="a-json-array"),
    pytest.param('"escalated"', id="a-json-string"),
])
def test_read_escalations_skip_a_row_whose_payload_is_not_json(tmp_path: Path, payload: str):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        project_id = _project(connection, "/repo")
        _raw_insert(connection, project_id, payload=payload)
        match = _insert(events, project_id, run_id="run-b", kind="run_upsert", payload={"status": "escalated"})
        connection.commit()
        found = events.read_escalations()
    assert found == [match]


@pytest.mark.parametrize("method, limit", [
    pytest.param(name, limit, id=f"{name}-{limit}")
    for name in ("read", "read_last", "read_escalations")
    for limit in (0, -1)
])
def test_the_reads_refuse_a_non_positive_limit(tmp_path: Path, method: str, limit: int):
    path = tmp_path / "runs.db"
    with pytest.raises(ValueError, match=f"^limit must be at least 1, got {limit}$"):
        getattr(DbEvents(_client(path)), method)(limit=limit)
    assert path.exists() is False


@pytest.mark.parametrize("call", [
    pytest.param(lambda events: events.read(limit=2), id="read"),
    pytest.param(lambda events: events.head(), id="head"),
    pytest.param(lambda events: events.read_last(limit=2, before_seq=4, run_id="run-a"), id="read_last"),
    pytest.param(lambda events: events.read_escalations(after_seq=1, limit=2, project_id=P), id="read_escalations"),
    pytest.param(lambda events: events.run_ids(), id="run_ids"),
    pytest.param(lambda events: events.has_run("run-a"), id="has_run"),
    pytest.param(lambda events: events.read_run("run-a"), id="read_run"),
    pytest.param(lambda events: events.run_lines("run-a"), id="run_lines"),
])
def test_the_reads_open_no_transaction(tmp_path: Path, call: Callable[[DbEvents], object]):
    store = _client(tmp_path / "runs.db")
    events = DbEvents(store)
    with store.connect() as connection:
        _projects(connection)
        _five_rows(events, connection)
        _insert(events, P, kind="run_upsert", ts=NODE_TS, payload={"id": "run-a"})
        connection.commit()
        before = connection.in_transaction
        call(events)
        after = connection.in_transaction
    assert (before, after) == (False, False)
```

- [ ] **Step 3: Run them to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/adapters/test_db_events.py`
Expected: FAIL, collection error `ModuleNotFoundError: No module named 'unlit.modules.runstore.adapters.db_events'`.

- [ ] **Step 4: Write the implementation**

Create `unlit/modules/runstore/adapters/db_events.py`. Every method opens `with self._store.connect() as connection:`
itself and runs its own SQL (a method that only forwards is `weak` under `--strict`); none calls `commit`, `rollback`
or `BEGIN`. `insert` serialises the payload before it asks for the connection.

```python
import json
import sqlite3
from collections.abc import Mapping
from typing import Any

from unlit.infra.sql.client import SqliteClient
from unlit.modules.runstore.domain.errors import JournalError
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.journal import NODE_KINDS, JournalLine


class DbEvents:
    """The append-only `events` rows of the run database, numbered by `seq`, and the journal lines they are.

    Every method works on the calling thread's connection, so inside a caller's `connect()` block it joins that
    transaction; none commits, rolls back or begins one. Called outside a caller's block, a write is rolled back when the
    block the call opens ends. The table's DDL and the triggers that refuse an update or a delete make it append-only.
    """

    def __init__(self, store: SqliteClient) -> None:
        self._store = store

    def insert(
        self,
        *,
        project_id: int,
        run_id: str,
        ts: str,
        kind: str,
        payload: Mapping[str, Any],
        source: str,
        story_id: str | None = None,
        card_id: str | None = None,
        phase: str | None = None,
        attempt: int | None = None,
        schema: int = 1,
        run_seq: int | None = None,
    ) -> EventRow:
        """Insert one event and return the row as stored, with its `seq` and `run_seq`.

        `ts` is stored verbatim. `payload` is stored as `json.dumps` with `sort_keys`; it is serialised before any SQL
        runs, so an unserialisable payload raises `TypeError` and inserts nothing. `run_seq=None` assigns one more than
        the run's largest `run_seq` (1 for its first event), read on the same connection before the insert; the caller's
        write transaction makes that read and the insert atomic. An explicit `run_seq` is stored as given. SQLite's
        `IntegrityError` (CHECK, UNIQUE, NOT NULL, FOREIGN KEY) propagates unchanged. Does not commit: the caller's
        transaction covers the insert.
        """
        text = json.dumps(dict(payload), sort_keys=True)
        with self._store.connect() as connection:
            if run_seq is None:
                run_seq = connection.execute(
                    "SELECT COALESCE(MAX(run_seq), 0) + 1 FROM events WHERE run_id = ?", (run_id,)
                ).fetchone()[0]
            cursor = connection.execute(
                "INSERT INTO events (project_id, run_id, run_seq, ts, kind, story_id, card_id, phase, attempt, schema,"
                " payload, source) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (project_id, run_id, run_seq, ts, kind, story_id, card_id, phase, attempt, schema, text, source),
            )
            row = connection.execute("SELECT * FROM events WHERE seq = ?", (cursor.lastrowid,)).fetchone()
        return _event_from_row(row)

    def read(
        self, *, after_seq: int = 0, limit: int | None = None, run_id: str | None = None, project_id: int | None = None
    ) -> list[EventRow]:
        """The rows with `seq > after_seq`, ascending by `seq`, at most `limit` of them.

        `run_id` and `project_id`, when given, narrow the result and are ANDed; with neither, every project's rows.
        `limit=None` means no limit; a `limit` below 1 raises `ValueError`. Read-only.
        """
        _check_limit(limit)
        clauses, params = _narrowed(["seq > ?"], [after_seq], run_id, project_id)
        sql = "SELECT * FROM events WHERE " + " AND ".join(clauses) + " ORDER BY seq"
        if limit is not None:
            sql += " LIMIT ?"
            params.append(limit)
        with self._store.connect() as connection:
            return [_event_from_row(row) for row in connection.execute(sql, params).fetchall()]

    def read_last(
        self,
        *,
        limit: int | None = None,
        before_seq: int | None = None,
        run_id: str | None = None,
        project_id: int | None = None,
    ) -> list[EventRow]:
        """The `limit` rows with the largest `seq` below `before_seq`, returned ascending by `seq`.

        `before_seq=None` means no bound; a `before_seq` of 1 or less yields `[]`. `run_id` and `project_id`, when
        given, narrow the rows before the limit counts them and are ANDed. `limit=None` means every row; a `limit` below
        1 raises `ValueError`. A caller pages backwards by passing the first `seq` of a page as the next `before_seq`.
        Read-only.
        """
        _check_limit(limit)
        bound = ([], []) if before_seq is None else (["seq < ?"], [before_seq])
        clauses, params = _narrowed(*bound, run_id, project_id)
        sql = "SELECT * FROM events"
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY seq DESC"
        if limit is not None:
            sql += " LIMIT ?"
            params.append(limit)
        with self._store.connect() as connection:
            rows = connection.execute(sql, params).fetchall()
        return [_event_from_row(row) for row in reversed(rows)]

    def read_escalations(
        self, *, after_seq: int = 0, limit: int | None = None, project_id: int | None = None
    ) -> list[EventRow]:
        """The escalation events with `seq > after_seq`, ascending by `seq`, at most `limit` of them.

        An escalation event is a `run_upsert` row whose payload's top-level `status` is exactly the string
        `"escalated"`. This is the one definition of it. A node of any other kind saying `"escalated"` is not one,
        matching is case-sensitive, and a payload that is not JSON is never a match (it is skipped, not an error). Every
        matching row is returned, so a run recorded twice while escalated yields two rows. `project_id`, when given,
        narrows the rows before the limit counts them; with none, every project's. `limit=None` means no limit; a
        `limit` below 1 raises `ValueError`. Read-only.
        """
        _check_limit(limit)
        clauses, params = _narrowed(
            [
                "seq > ?",
                "kind = 'run_upsert'",
                "CASE WHEN json_valid(payload) THEN json_extract(payload, '$.status') END = 'escalated'",
            ],
            [after_seq],
            None,
            project_id,
        )
        sql = "SELECT * FROM events WHERE " + " AND ".join(clauses) + " ORDER BY seq"
        if limit is not None:
            sql += " LIMIT ?"
            params.append(limit)
        with self._store.connect() as connection:
            return [_event_from_row(row) for row in connection.execute(sql, params).fetchall()]

    def head(self) -> int:
        """The largest `seq` in `events`, or 0 when it has no rows. Read-only."""
        with self._store.connect() as connection:
            return connection.execute("SELECT COALESCE(MAX(seq), 0) FROM events").fetchone()[0]

    def run_ids(self) -> list[str]:
        """Every distinct `run_id` in `events`, ascending, over every kind and every project; `[]` when the table has no
        rows. Read-only."""
        with self._store.connect() as connection:
            rows = connection.execute("SELECT DISTINCT run_id FROM events ORDER BY run_id").fetchall()
        return [row[0] for row in rows]

    def has_run(self, run_id: str) -> bool:
        """Whether `events` holds at least one row of `run_id`, of any kind and any project. Read-only."""
        with self._store.connect() as connection:
            row = connection.execute("SELECT 1 FROM events WHERE run_id = ? LIMIT 1", (run_id,)).fetchone()
        return row is not None

    def read_run(self, run_id: str) -> list[EventRow]:
        """Every row of `run_id`, of every kind and every project, ascending by `run_seq` (the journal's own order,
        which can differ from `seq` order); `[]` when the run has none. No other run's row is read. Read-only."""
        with self._store.connect() as connection:
            rows = connection.execute("SELECT * FROM events WHERE run_id = ? ORDER BY run_seq", (run_id,)).fetchall()
        return [_event_from_row(row) for row in rows]

    def run_lines(self, run_id: str) -> list[JournalLine]:
        """`run_id`'s events whose kind is in `NODE_KINDS`, as journal lines (`EventRow.journal_line`), ascending by
        `run_seq`.

        A row of any other kind is skipped; another run's rows are never read. `[]` when the run has no such row. A row
        whose payload is not JSON raises `JournalError` naming the run and the row's `run_seq`; a row
        `EventRow.journal_line` refuses raises pydantic's `ValidationError`. Read-only.
        """
        kinds = sorted(NODE_KINDS)
        with self._store.connect() as connection:
            rows = connection.execute(
                f"SELECT * FROM events WHERE run_id = ? AND kind IN ({', '.join('?' for _ in kinds)}) ORDER BY run_seq",
                (run_id, *kinds),
            ).fetchall()
        lines: list[JournalLine] = []
        for row in rows:
            try:
                event = _event_from_row(row)
            except json.JSONDecodeError as error:
                raise JournalError(
                    f"event run_seq {row['run_seq']} of run {run_id!r} has a payload that is not JSON: {error}"
                ) from error
            lines.append(event.journal_line())
        return lines


def _check_limit(limit: int | None) -> None:
    if limit is not None and limit < 1:
        raise ValueError(f"limit must be at least 1, got {limit}")


def _narrowed(
    clauses: list[str], params: list[object], run_id: str | None, project_id: int | None
) -> tuple[list[str], list[object]]:
    if run_id is not None:
        clauses = [*clauses, "run_id = ?"]
        params = [*params, run_id]
    if project_id is not None:
        clauses = [*clauses, "project_id = ?"]
        params = [*params, project_id]
    return clauses, params


def _event_from_row(row: sqlite3.Row) -> EventRow:
    return EventRow(
        seq=row["seq"],
        project_id=row["project_id"],
        run_id=row["run_id"],
        run_seq=row["run_seq"],
        ts=row["ts"],
        kind=row["kind"],
        story_id=row["story_id"],
        card_id=row["card_id"],
        phase=row["phase"],
        attempt=row["attempt"],
        schema=row["schema"],
        payload=json.loads(row["payload"]),
        source=row["source"],
    )
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/adapters/test_db_events.py`
Expected: `99 passed` (35 test functions).

- [ ] **Step 6: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: `pytest` all pass, `ruff` prints `All checks passed!`, `xarch` prints `OK: no violations` with no `strict:` line.

If `xarch` reports a `no-duplicates` finding in `db_events.py`, move the repeated statements into a private function
of that file (as `_check_limit` and `_narrowed` already are), behaviour unchanged; never loosen the profile.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runstore/adapters/db_events.py tests/modules/runstore/adapters/test_db_events.py
git commit -m "runstore: DbEvents, the events table's insert and reads over SqliteClient (3a2200ef)"
```

---

### Task 3: The `events` DDL tests (`test_runs_database.py`)

**Files:**
- Modify: `tests/modules/runstore/adapters/test_runs_database.py` (imports near line 11, constants after line 128,
  helpers after `_rows` near line 211, tests before `test_check_constraints_refuse_unknown_values` near line 787)

**Interfaces:**
- Consumes: `EVENTS` from `unlit/infra/sql/tables/events.py` (the five `events` statements, the last five of
  `SCHEMA`); the file's existing `_db`, `_path`, `_project`, `_insert`, `_EVENT_ROW`, `_rows`, `_count`, `_references`,
  `_tables`, `_repo_dirs`, `_user_version`, `_STAMP`, `SCHEMA`, `SCHEMA_VERSION`, `RunsDatabase`.
- Produces: nothing other tasks use.

These tests pin DDL card 03.2.1.2 already wrote, so they pass as soon as they are written: there is no RED step. The
existing tests of the file are not changed.

- [ ] **Step 1: Add the import**

In `tests/modules/runstore/adapters/test_runs_database.py`, after `from unlit.infra.sql.opening import enable_wal`,
add:

```python
from unlit.infra.sql.tables.events import EVENTS
```

- [ ] **Step 2: Add the constant**

After the line `_ACCEPTED: dict[str, dict[str, object]] = {**_MINIMAL_ROWS, "events": _EVENT_ROW}` and its blank line,
add:

```python
_EVENTS_OBJECTS = [
    ("index", "events_project_seq"),
    ("index", "events_run_seq"),
    ("index", "sqlite_autoindex_events_1"),
    ("table", "events"),
    ("trigger", "events_no_delete"),
    ("trigger", "events_no_update"),
]

```

- [ ] **Step 3: Add the helpers**

After the function `_rows(connection, table)` (the one returning `[tuple(row) for row in connection.execute(f"SELECT *
FROM {table}")]`), add:

```python
def _column_rows(connection: sqlite3.Connection, table: str) -> list[tuple]:
    return [
        (row["name"], row["type"], row["notnull"], row["dflt_value"], row["pk"])
        for row in connection.execute(f"PRAGMA table_info({table})")
    ]


def _index_columns(connection: sqlite3.Connection, table: str) -> dict[str, list[str]]:
    return {
        row["name"]: [column["name"] for column in connection.execute(f"PRAGMA index_info({row['name']})")]
        for row in connection.execute(f"PRAGMA index_list({table})")
    }


def _events_objects(connection: sqlite3.Connection) -> list[tuple[str, str]]:
    return [
        (row["type"], row["name"])
        for row in connection.execute("SELECT type, name FROM sqlite_master WHERE tbl_name = 'events' ORDER BY type, name")
    ]


def _write_without_events(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as built:
        for statement in SCHEMA[: -len(EVENTS)]:
            built.execute(statement)
        built.execute("INSERT INTO projects (repo_dir, created_at) VALUES (?, ?)", ("/kept", _STAMP))
        built.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        built.commit()


```

- [ ] **Step 4: Add the tests**

Directly above `@pytest.mark.parametrize("table, column, value", [` (the decorator of
`test_check_constraints_refuse_unknown_values`), add:

```python
def test_the_events_columns_keep_ams_types_and_reference_projects(tmp_path: Path):
    with closing(_db(_path(tmp_path)).open_db()) as connection:
        found = (_column_rows(connection, "events"), _references(connection, "events"))
    assert found == (
        [
            ("seq", "INTEGER", 0, None, 1),
            ("project_id", "INTEGER", 1, None, 0),
            ("run_id", "TEXT", 1, None, 0),
            ("run_seq", "INTEGER", 1, None, 0),
            ("ts", "TEXT", 1, None, 0),
            ("kind", "TEXT", 1, None, 0),
            ("story_id", "TEXT", 0, None, 0),
            ("card_id", "TEXT", 0, None, 0),
            ("phase", "TEXT", 0, None, 0),
            ("attempt", "INTEGER", 0, None, 0),
            ("schema", "INTEGER", 1, "1", 0),
            ("payload", "TEXT", 1, None, 0),
            ("source", "TEXT", 1, None, 0),
        ],
        [("project_id", "projects", "id")],
    )


def test_the_event_indexes_cover_run_and_project_by_seq(tmp_path: Path):
    with closing(_db(_path(tmp_path)).open_db()) as connection:
        found = _index_columns(connection, "events")
    assert found == {
        "events_run_seq": ["run_id", "seq"],
        "events_project_seq": ["project_id", "seq"],
        "sqlite_autoindex_events_1": ["run_id", "run_seq"],
    }


def test_an_update_or_delete_matching_no_event_is_not_an_error(tmp_path: Path):
    with closing(_db(_path(tmp_path)).open_db()) as connection:
        _insert(connection, "events", {"project_id": _project(connection), **_EVENT_ROW})
        connection.commit()
        connection.execute("UPDATE events SET kind = 'x' WHERE seq = -1")
        connection.execute("DELETE FROM events WHERE seq = -1")
        connection.commit()
        count = _count(connection, "events")
    assert count == 1


def test_the_append_only_triggers_hold_on_another_connection(tmp_path: Path):
    path = _path(tmp_path)
    with closing(_db(path).open_db()) as first, closing(_db(path).open_db()) as other:
        _insert(first, "events", {"project_id": _project(first), **_EVENT_ROW})
        first.commit()
        before = _rows(other, "events")
        with pytest.raises(sqlite3.IntegrityError, match="^events are append-only$"):
            other.execute("UPDATE events SET payload = '{\"x\": 1}'")
        other.rollback()
        with pytest.raises(sqlite3.IntegrityError, match="^events are append-only$"):
            other.execute("DELETE FROM events")
        other.rollback()
        after = _rows(other, "events")
    assert (len(before), after) == (1, before)


def test_reopening_keeps_one_events_table_its_indexes_and_triggers(tmp_path: Path):
    path = _path(tmp_path)
    _db(path).open_db().close()
    with closing(_db(path).open_db()) as connection:
        found = _events_objects(connection)
    assert found == _EVENTS_OBJECTS


@pytest.mark.parametrize("opener", [
    pytest.param(RunsDatabase.open_db, id="open_db adds events to a stamped file without it"),
    pytest.param(RunsDatabase.open_db_for_reading, id="open_db_for_reading adds events to a stamped file without it"),
])
def test_a_stamped_file_without_events_gains_it(tmp_path: Path, opener: Callable[[RunsDatabase], sqlite3.Connection]):
    path = _path(tmp_path)
    _write_without_events(path)
    before = "events" in _tables(path)
    with closing(opener(_db(path))) as connection:
        found = (_events_objects(connection), _repo_dirs(connection))
    assert (before, found, _user_version(path)) == (False, (_EVENTS_OBJECTS, ["/kept"]), SCHEMA_VERSION)


```

- [ ] **Step 5: Run the file**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/adapters/test_runs_database.py`
Expected: all pass (the file's earlier tests plus the 6 new functions, 7 cases).

- [ ] **Step 6: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: `pytest` all pass, `ruff` prints `All checks passed!`, `xarch` prints `OK: no violations` with no `strict:` line.

- [ ] **Step 7: Commit**

```bash
git add tests/modules/runstore/adapters/test_runs_database.py
git commit -m "runstore: the events table's column types, indexes, triggers and upgrade, pinned on RunsDatabase (3a2200ef)"
```

---

### Task 4: The test map

**Files:**
- Create: `docs/project/engine-test-map/test_events.md`
- Modify: `docs/project/engine-test-map/README.md` (the milestone-2 table near line 228, the findings after line 309,
  *Not yet brought over* near lines 321, 332-333 and 340)

**Interfaces:**
- Consumes: the test names of Tasks 1-3 (every `D::`, `T::`, `R::` name and row id below exists; check with Step 3).
- Produces: nothing code uses.

- [ ] **Step 1: Write the map**

Create `docs/project/engine-test-map/test_events.md` with exactly this content:

````markdown
# Test map: `am` `tests/store/test_events.py`

Source: `am` at `74cc2a0`, `tests/store/test_events.py`. Card `3a2200ef`.

## Findings

1. No production code uses `DbEvents` yet: in `am` its callers are `store/writer.py` and the read side of `cli.py`,
   which come with later cards. It has no port; the card that first uses it adds one. None, by design.
2. `DbEvents` takes the `SqliteClient`, not a connection, because an adapter must import an `infra/` client
   (`parts.adapters.imports.must`). It works on the calling thread's connection and joins the caller's transaction, as
   `DbProjects` does; alone, an insert is rolled back when the block it opens ends
   (`T::test_an_insert_outside_a_callers_block_leaves_no_row`). Flagged for the maintainer.
3. `SqliteClient` turns foreign keys on; `am`'s `open_db` (and `RunsDatabase`) never did. Through `DbEvents` on a
   `SqliteClient`, an event naming no `projects` row is refused (`T::test_insert_refuses_what_the_table_refuses`, row
   `a-project-with-no-row`); `am` stored it. No `am` caller does this: each resolves its project first. Flagged for the
   maintainer.
4. No test proves `DbEvents` on the connection `RunsDatabase.open_db` returns, the one the writer will hold. This joins
   `test_db.md` Finding 4. The card that brings over `store/writer.py`.
5. `journal_line` is `EventRow.journal_line`, a method, because `domain/` holds no top-level function
   (`parts.domain.holds`). Its mapping is unchanged (`D::test_journal_line_is_the_event_as_a_journal_line`). None, by
   design.
6. Three source-scan tests are left; `xarch check --strict` holds what they held. None, by design.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `EventRow` | `unlit/modules/runstore/domain/event_row.py` |
| `journal_line` | `EventRow.journal_line`, a method in the same file (Finding 5) |
| `_event_from_row` | a private function of `unlit/modules/runstore/adapters/db_events.py` |
| `insert`, `read`, `read_last`, `read_escalations`, `head`, `run_ids`, `has_run`, `read_run`, `run_lines` | methods of `DbEvents(store)` in `unlit/modules/runstore/adapters/db_events.py` (Finding 2) |
| the `events` DDL of `store/db.py` | `unlit/infra/sql/tables/events.py` (card 03.2.1.2) |
| the `conns` fixture | two `SqliteClient`s on one file with `Migration(1, SCHEMA)` (`_client`, `_pair` in `T`) |
| the `project_id` / `other_project_id` fixtures | `_projects(connection)`: `/repo` and `/other-repo`, ids `P` and `Q` in `T` |
| `_insert`, `_raw_insert`, `_raw_node_row`, `_five_rows`, `_escalation_mix` | test-local helpers of `T` (`_raw_node_row` is `_raw_insert`'s defaults) |
| `_events_objects`, `_EVENTS_OBJECTS`, `_write_pre_events_db` | `_events_objects`, `_EVENTS_OBJECTS`, `_write_without_events` in `R` |

## Tests

`D` is `tests/modules/runstore/domain/test_event_row.py`, `T` is `tests/modules/runstore/adapters/test_db_events.py`,
`R` is `tests/modules/runstore/adapters/test_runs_database.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_events_table_has_the_designed_columns:88` | reshaped | `R::test_the_events_columns_keep_ams_types_and_reference_projects` | on a `RunsDatabase` connection |
| `test_events_seq_is_autoincrement:116` | reshaped | `T::test_a_rolled_back_insert_consumes_no_seq` | `sqlite_sequence` holds the last `seq`; the `AUTOINCREMENT` text is not scanned |
| `test_events_indexes_cover_run_and_project_by_seq:131` | reshaped | `R::test_the_event_indexes_cover_run_and_project_by_seq` | |
| `test_update_of_an_event_is_refused:147` | reshaped | `R::test_events_are_append_only[an event cannot be updated]` | existing row |
| `test_delete_of_an_event_is_refused:161` | reshaped | `R::test_events_are_append_only[an event cannot be deleted]` | existing row |
| `test_update_or_delete_matching_no_row_is_not_an_error:173` | reshaped | `R::test_an_update_or_delete_matching_no_event_is_not_an_error` | |
| `test_the_triggers_hold_on_another_connection:185` | reshaped | `R::test_the_append_only_triggers_hold_on_another_connection` | |
| `test_live_and_imported_sources_are_accepted:204` | reshaped | `T::test_insert_returns_the_stored_row` | the minimal row is `live`, the full row `imported` |
| `test_source_outside_live_and_imported_is_refused:211` | moved | `R::test_check_constraints_refuse_unknown_values[an event source other than live or imported is refused]` | existing row |
| `test_a_raw_duplicate_run_seq_is_refused:219` | reshaped | `T::test_a_duplicate_run_seq_of_one_run_is_refused` | the message match joins `am:527` |
| `test_reopening_keeps_one_table_two_indexes_two_triggers:229` | reshaped | `R::test_reopening_keeps_one_events_table_its_indexes_and_triggers` | |
| `test_an_am_db_without_events_gains_it_on_open:261` | reshaped | `R::test_a_stamped_file_without_events_gains_it[open_db adds events to a stamped file without it]` | |
| `test_open_db_for_reading_upgrades_an_am_db_without_events:277` | reshaped | `R::test_a_stamped_file_without_events_gains_it[open_db_for_reading adds events to a stamped file without it]` | |
| `test_events_is_a_leaf_module_of_the_store_package:296` | left | | a source scan of `am`'s package; `unlit` has no `store` package, and `xarch check --strict` holds placement (Finding 6) |
| `test_events_imports_only_the_stdlib_store_db_and_store_journal:360` | left | | a source scan; `xarch check --strict` holds each part's imports and libraries (Finding 6) |
| `test_events_never_commits_or_opens_a_transaction:373` | left | | a source scan; that no method commits is proved in part by `T::test_an_insert_is_seen_elsewhere_only_once_committed` and `T::test_an_insert_outside_a_callers_block_leaves_no_row` (Finding 6) |
| `test_insert_returns_the_stored_row:394` | moved | `T::test_insert_returns_the_stored_row` | |
| `test_insert_stores_ts_verbatim:446` | moved | `T::test_insert_stores_ts_verbatim` | |
| `test_insert_stores_payload_with_sorted_keys:458` | reshaped | `T::test_insert_stores_the_payload_as_sorted_json[sorted-nested-keys]` | |
| `test_insert_accepts_any_mapping_payload:473` | reshaped | `T::test_insert_stores_the_payload_as_sorted_json[a-mapping-proxy]` | |
| `test_payload_round_trips_unicode_and_nesting:485` | reshaped | `T::test_insert_stores_the_payload_as_sorted_json[unicode-and-nesting]` | |
| `test_run_seq_counts_per_run_from_one:496` | moved | `T::test_run_seq_counts_per_run_from_one` | |
| `test_explicit_run_seq_is_kept:517` | moved | `T::test_an_explicit_run_seq_is_kept_and_the_next_follows_it` | |
| `test_duplicate_run_seq_is_refused:527` | reshaped | `T::test_a_duplicate_run_seq_of_one_run_is_refused` | joined with `am:219` |
| `test_a_missing_required_value_is_refused:543` | reshaped | `T::test_insert_refuses_what_the_table_refuses` | rows `no-project-id`, `no-run-id`, `no-ts`, `no-kind` |
| `test_source_outside_live_and_imported_is_refused_by_insert:560` | reshaped | `T::test_insert_refuses_what_the_table_refuses[a-source-outside-live-and-imported]` | row `a-project-with-no-row` added (Finding 3) |
| `test_seq_is_strictly_increasing_across_runs_and_projects:566` | moved | `T::test_seq_is_strictly_increasing_across_runs_and_projects` | |
| `test_insert_does_not_commit:583` | reshaped | `T::test_an_insert_is_seen_elsewhere_only_once_committed` | the observer is a second `SqliteClient` on the file; the writer's own reads see the row before the commit |
| `test_a_rolled_back_insert_consumes_no_seq:596` | moved | `T::test_a_rolled_back_insert_consumes_no_seq` | |
| `test_unserializable_payload_inserts_nothing:613` | moved | `T::test_an_unserialisable_payload_raises_and_inserts_nothing` | |
| `test_head_of_an_empty_table_is_zero:629` | reshaped | `T::test_head_is_the_largest_seq_or_zero` | joined with `am:634` |
| `test_head_is_the_largest_seq:634` | reshaped | `T::test_head_is_the_largest_seq_or_zero` | |
| `test_run_ids_of_an_empty_table_is_empty:645` | reshaped | `T::test_run_ids_list_each_run_once_sorted` | joined with `am:650` |
| `test_run_ids_lists_each_run_once_sorted_over_every_kind_and_project:650` | reshaped | `T::test_run_ids_list_each_run_once_sorted` | the `in_transaction` line is `T::test_the_reads_open_no_transaction[run_ids]` |
| `test_has_run_is_true_for_a_run_with_any_event_row:667` | reshaped | `T::test_has_run_is_true_for_any_row_of_the_run[a-lease-row]` | the `in_transaction` line is `T::test_the_reads_open_no_transaction[has_run]` |
| `test_has_run_is_false_for_an_absent_run_and_an_empty_table:676` | reshaped | `T::test_has_run_is_true_for_any_row_of_the_run` | rows `an-empty-table`, `another-run-only` |
| `test_read_run_returns_every_kind_of_one_run_by_run_seq:690` | moved | `T::test_read_run_returns_every_kind_of_one_run_by_run_seq` | the `in_transaction` line is `T::test_the_reads_open_no_transaction[read_run]` |
| `test_read_run_of_an_unknown_run_is_empty:710` | moved | `T::test_read_run_of_an_unknown_run_is_empty` | |
| `test_read_returns_rows_after_seq_in_order:736` | reshaped | `T::test_read_returns_the_rows_after_seq_in_order` | rows `after-0`, `after-2`, `after-the-last`, `past-the-head` |
| `test_read_with_a_negative_after_seq_reads_everything:746` | reshaped | `T::test_read_returns_the_rows_after_seq_in_order[negative]` | |
| `test_read_limit_pages_without_gap_or_repeat:756` | moved | `T::test_read_pages_without_gap_or_repeat` | |
| `test_read_filters_by_run_and_by_project:770` | reshaped | `T::test_read_filters_by_run_and_project` | six rows |
| `test_read_refuses_a_non_positive_limit:788` | reshaped | `T::test_the_reads_refuse_a_non_positive_limit` | rows `read-0`, `read--1` |
| `test_read_and_head_open_no_transaction:794` | reshaped | `T::test_the_reads_open_no_transaction` | rows `read`, `head` |
| `test_read_last_with_no_bound_and_no_limit_is_every_row_ascending:809` | reshaped | `T::test_read_last_returns_the_newest_rows_ascending[no-bound-no-limit]` | every row also checks `read()` is the five rows |
| `test_read_last_limit_is_the_last_rows_not_the_first:819` | reshaped | `T::test_read_last_returns_the_newest_rows_ascending` | rows `limit-2`, `limit-1`, `limit-10` |
| `test_read_last_before_seq_is_strict:831` | reshaped | `T::test_read_last_returns_the_newest_rows_ascending[before-4-is-strict]` | |
| `test_read_last_before_seq_with_limit_is_the_nearest_rows_before_it:839` | reshaped | `T::test_read_last_returns_the_newest_rows_ascending[before-5-limit-2]` | |
| `test_read_last_before_the_first_seq_is_empty:853` | reshaped | `T::test_read_last_returns_the_newest_rows_ascending` | rows `before-1`, `before-0`, `before-1-limit-3`, `before-0-limit-3` |
| `test_read_last_filters_by_run_and_project_before_limiting:864` | reshaped | `T::test_read_last_returns_the_newest_rows_ascending` | rows `run-a-limit-1`, `run-a-limit-2`, `project-limit-2`, `run-a-and-project-limit-5`, `run-c-and-project`, `run-a-before-4-limit-5` |
| `test_read_last_refuses_a_non_positive_limit:888` | reshaped | `T::test_the_reads_refuse_a_non_positive_limit` | rows `read_last-0`, `read_last--1` |
| `test_read_last_opens_no_transaction:895` | reshaped | `T::test_the_reads_open_no_transaction[read_last]` | |
| `test_run_lines_are_the_runs_node_events_ascending_by_run_seq:911` | moved | `T::test_run_lines_are_the_runs_node_events_by_run_seq` | the field assertions are `D::test_journal_line_is_the_event_as_a_journal_line` |
| `test_run_lines_order_by_run_seq_not_by_insert_order:953` | moved | `T::test_run_lines_order_by_run_seq_not_insert_order` | |
| `test_run_lines_skip_other_kinds_and_are_empty_for_a_run_without_rows:965` | moved | `T::test_run_lines_skip_other_kinds_and_are_empty_for_a_run_without_rows` | |
| `test_run_lines_name_the_run_and_run_seq_of_a_payload_that_is_not_json:994` | moved | `T::test_run_lines_name_the_run_and_run_seq_of_a_payload_that_is_not_json` | |
| `test_run_lines_raise_validation_error_for_a_row_no_journal_line_can_hold:1015` | moved | `T::test_run_lines_raise_validation_error_for_a_row_no_journal_line_can_hold` | three rows |
| `test_run_lines_open_no_transaction:1026` | reshaped | `T::test_the_reads_open_no_transaction[run_lines]` | |
| `test_read_escalations_are_only_run_upserts_whose_status_is_escalated:1063` | reshaped | `T::test_read_escalations_are_only_run_upserts_whose_status_is_escalated[everything]` | |
| `test_read_escalations_span_projects_unless_one_is_named:1073` | reshaped | `T::test_read_escalations_are_only_run_upserts_whose_status_is_escalated` | rows `everything`, `project-p`, `project-q`, `an-unknown-project` |
| `test_read_escalations_after_seq_is_strict:1093` | reshaped | `T::test_read_escalations_are_only_run_upserts_whose_status_is_escalated` | rows `after-1`, `after-2`, `after-8`, `past-the-head` |
| `test_read_escalations_limit_counts_escalations_only:1108` | moved | `T::test_read_escalations_limit_counts_escalations_only` | |
| `test_read_escalations_refuse_a_non_positive_limit:1128` | reshaped | `T::test_the_reads_refuse_a_non_positive_limit` | rows `read_escalations-0`, `read_escalations--1` |
| `test_read_escalations_return_every_row_of_a_run_escalated_twice:1135` | moved | `T::test_read_escalations_return_every_row_of_a_run_escalated_twice` | |
| `test_read_escalations_match_the_status_exactly:1174` | moved | `T::test_read_escalations_match_the_status_exactly` | nine rows |
| `test_read_escalations_skip_a_row_whose_payload_is_not_json:1187` | reshaped | `T::test_read_escalations_skip_a_row_whose_payload_is_not_json[not-json]` | rows `a-json-array` and `a-json-string` added |
| `test_read_escalations_open_no_transaction:1199` | reshaped | `T::test_the_reads_open_no_transaction[read_escalations]` | |

## Added

- `D::test_journal_line_is_the_event_as_a_journal_line`: the field assertions of `am:911`, without a database (also
  named in that row's note).
- `D::test_journal_line_refuses_what_a_journal_line_refuses`: a kind outside `EventKind`, a `run_seq` of 0, an empty
  `run_id` and a `ts` that is no time raise `ValidationError`.
- `D::test_an_event_row_is_frozen`: assigning a field raises `FrozenInstanceError`.
- `T::test_an_insert_outside_a_callers_block_leaves_no_row`: alone, an insert is rolled back (Finding 2).
- `T::test_an_unserialisable_payload_creates_no_database_file`: the payload is serialised before the client is asked
  for a connection, so a client that never connected creates no file.
- `T::test_run_lines_never_read_a_row_of_another_kind`: a lease row whose payload is not JSON does not stop
  `run_lines`; the kind is filtered in SQL before any payload is decoded.
````

- [ ] **Step 2: Recount the map**

Run:

```bash
python3 -c "
import re; s=open('docs/project/engine-test-map/test_events.md').read()
v=[l.split('|')[2].strip() for l in s.splitlines() if l.startswith('| \`test_')]
a=[l for l in s.split('## Added')[1].splitlines() if l.startswith('- ')]
print(len(v), sum(x != 'left' for x in v), v.count('left'), len(a))"
```

Expected: `67 64 3 6`. If the numbers differ, fix the map, then use the printed numbers in Step 4.

- [ ] **Step 3: Check every named test exists**

Run:

```bash
uv run pytest --collect-only -q tests/modules/runstore/domain/test_event_row.py tests/modules/runstore/adapters/test_db_events.py tests/modules/runstore/adapters/test_runs_database.py | sed 's/.*:://' > /tmp/event-ids.txt
python3 -c "
import re; s=open('docs/project/engine-test-map/test_events.md').read(); ids=set(open('/tmp/event-ids.txt').read().splitlines())
names={i.split('[')[0] for i in ids}
print([m for m in re.findall(r'\`[DTR]::(test_\w+(?:\[[^\]]+\])?)\`', s) if m not in ids and m not in names])"
```

Expected: `[]`.

- [ ] **Step 4: Add the table row to `README.md`**

In `docs/project/engine-test-map/README.md`, replace

```markdown
| [test_journal.md](test_journal.md) | `tests/store/test_journal.py` | `0a1acfbb` | 39 | 21 | 18 | 10 |
```

with

```markdown
| [test_journal.md](test_journal.md) | `tests/store/test_journal.py` | `0a1acfbb` | 39 | 21 | 18 | 10 |
| [test_events.md](test_events.md) | `tests/store/test_events.py` | `3a2200ef` | 67 | 64 | 3 | 6 |
```

- [ ] **Step 5: Add the findings to `README.md`**

Replace

```markdown
31. `ts_text` is `JournalLine.ts_text`, a static method, because `domain/` holds no top-level function. None, by
    design. [test_journal.md, Finding 7](test_journal.md#findings)
```

with

```markdown
31. `ts_text` is `JournalLine.ts_text`, a static method, because `domain/` holds no top-level function. None, by
    design. [test_journal.md, Finding 7](test_journal.md#findings)

**test_events.md**

32. No production code uses `DbEvents` yet, so it has no port. The card that first uses it adds one. None, by design.
    [test_events.md, Finding 1](test_events.md#findings)
33. `DbEvents` takes the `SqliteClient` and joins the caller's transaction; alone, its insert is rolled back. Flagged
    for the maintainer. [test_events.md, Finding 2](test_events.md#findings)
34. `SqliteClient` enforces `events.project_id`'s foreign key, which `am` never did: an event naming no `projects` row
    is refused. Flagged for the maintainer. [test_events.md, Finding 3](test_events.md#findings)
35. No test proves `DbEvents` on a `RunsDatabase` connection; this joins item 13 above. The card that brings over
    `store/writer.py`. [test_events.md, Finding 4](test_events.md#findings)
36. `journal_line` is `EventRow.journal_line`, a method, because `domain/` holds no top-level function. None, by
    design. [test_events.md, Finding 5](test_events.md#findings)
37. Three source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
    [test_events.md, Finding 6](test_events.md#findings)
```

- [ ] **Step 6: Update *Not yet brought over* in `README.md`**

Three replacements:

1. In the *Source files* table, replace

```markdown
`store/{backup,checkpoints,events,leases,outbox,queries,replay,writer}.py`
```

with

```markdown
`store/{backup,checkpoints,leases,outbox,queries,replay,writer}.py`
```

2. In the paragraph under that table, replace

```markdown
`store/journal.py` (all but its verbatim reader, which is not brought over), and `paths.py` in part.
```

with

```markdown
`store/journal.py` (all but its verbatim reader, which is not brought over), `store/events.py` in full, and `paths.py`
in part.
```

3. In the *Test files* table, replace

```markdown
`tests/store/test_{backup,checkpoints,events,leases,outbox,queries,replay,writer}.py`
```

with

```markdown
`tests/store/test_{backup,checkpoints,leases,outbox,queries,replay,writer}.py`
```

Run: `grep -n "events" docs/project/engine-test-map/README.md`
Expected: matches only in finding 21 (`replay_events`), finding 26 (`store/events.py`), the new `test_events.md` table
row, the `**test_events.md**` heading and findings 32-37, and the `store/events.py` sentence; none in the two
`{...}` lists.

- [ ] **Step 7: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: `pytest` all pass, `ruff` prints `All checks passed!`, `xarch` prints `OK: no violations` with no `strict:` line.

- [ ] **Step 8: Commit**

```bash
git add docs/project/engine-test-map/test_events.md docs/project/engine-test-map/README.md
git commit -m "Engine test map: test_events.md and its row and findings (3a2200ef)"
```

---

## Self-review (done while planning)

1. **Spec coverage.** B1 → Task 1 (`EventRow`, fields, docstring, `journal_line`, `ValidationError` unwrapped). B2 →
   Task 2 (every method, `insert` serialising before the connection, `run_seq` assignment, `ValueError` before SQL,
   `read_last` reversed, escalation SQL with the docstring's "This is the one definition of it.", `run_lines` with
   `JournalError` from the decode error, reads leaving `in_transaction` false). T1 items 1-3 → Task 1. T2 items 4-36 →
   Task 2, plus two Review Focus tests and two rows. T3 items 37-42 → Task 3. The map and README → Task 4.
   Out-of-scope items are untouched (no port, no `infra/` change).
2. **Placeholders.** None: every code step holds the full file or the full block to add; every run step names its
   command and expected output.
3. **Type consistency.** `EventRow` fields and `journal_line()` (Task 1) are what `_event_from_row` and `run_lines`
   use (Task 2); `DbEvents`' signatures in Task 2's *Interfaces* match the code; the map's test names and row ids were
   checked against `pytest --collect-only` while planning.
4. **Verified while planning.** All four production and test files, and the Task 3 additions, were written into this
   worktree and run: `uv run pytest -q` (whole suite) passed, `uv run ruff check` printed `All checks passed!`,
   `uv run xarch check --strict` printed `OK: no violations`; then the files were removed, so the engineer starts from
   the spec commit.
5. **Review Focus.** Five uncovered input classes, each with its test in Task 2 (listed above).
<!-- task-pipeline: validated -->
