# 03.2.1.2 runstore: the database, its schema and opening it — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am`'s `store/db.py` up to `open_reader` into `unlit`: the run database's DDL as one table model per
table, the WAL switch and read-only URIs as infra, the two store errors as runstore domain errors, and opening
`runs.db` (`open_db`, `store_id`, `open_db_for_reading`, `open_reader`) as the runstore adapter `RunsDatabase`, with
`am`'s behaviour unchanged; then the test map `test_db.md`.

**Architecture:** `unlit/infra/sql/tables/<table>.py` holds one tuple of `CREATE ... IF NOT EXISTS` statements per
table; `unlit/infra/sql/opening.py` holds `enable_wal` (retry with an injected clock), `read_only_uri` and
`live_reader_uri`; `unlit/modules/runstore/domain/errors.py` holds `StoreSchemaError`, `StoreBusyError` and the retry
budget constants; `unlit/modules/runstore/adapters/runs_database.py` holds `SCHEMA`, the constants, `RunsDatabase`
(with the static method `store_id`). `SqliteClient` and `DbProjects` are not touched.

**Tech Stack:** Python 3.13, stdlib `sqlite3`, `pytest`, `ruff`, `xarch` (profile `architecture/unlit/unlit.yaml`),
`uv`.

**Spec:** `docs/superpowers/specs/03-2-1-2-runstore-the-37cf6efa.md` (also reproduced in full, headings demoted one level, in the section *The spec* below). Read it
before starting; the plan argues from it. `am` is the read-only checkout `/home/mtts/Code/agent-manager-pin` at
`74cc2a0`: read it, never edit, import or install it.

## Global Constraints

- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Run `uv run xarch where <path>` before creating any file (the paths below were checked while planning).
- No `#` comments in code or tests; docstrings state contracts only; lines at most 140 characters (`ruff.toml`).
- A move may change layout, never behaviour: every DDL column, type, constraint, default and column order is exactly
  `am`'s (`am:src/agent_manager/store/db.py:20-202`); only whitespace may differ.
- The engine speaks as `unlit` where a person sees the name (`StoreSchemaError`'s message: `am` → `unlit`); no other
  word changes.
- `pydantic` only where the profile allows; `pygents` and `grafo` not used; no port is added; nothing in `contract/`,
  `domain/published.py`, `kernel/`, `bootstrap/`.
- Not touched: `SqliteClient` (`unlit/infra/sql/client.py`), `DbProjects`, the profile, `tests/scenario/`,
  `tests/architecture/test_rules.py`, the `am` checkout.
- Tests: unit tier; real SQLite files under `tmp_path`; no `.resolve()` or `.absolute()` in tests or adapters; no
  environment reads; no private names imported; nothing skipped or xfailed; no wall-clock assertion (the WAL tests use
  a fake clock); a table row is `pytest.param(..., id="<outcome>")`; loops, `try` and thread plumbing live in
  module-level helpers, not test bodies; threads via `concurrent.futures.ThreadPoolExecutor`.
- `ruff`'s `PT` rules apply: `parametrize` names are one comma-separated string, values a list; a `pytest.raises`
  block holds one simple statement; `pytest.raises(OSError)` needs `match=`.
- Never `pkill`/`killall`/`kill` by pattern; stop a stuck test with `timeout 300 uv run pytest ...`.

## Review Focus

The spec's own five candidates (newer file byte-for-byte unchanged, missing file creates no folder, racing first
opens, lock waited out to 30 s, `open_reader` isolation) are pinned by T2.22, T2.30, T2.26, T2.4/T2.5 and T2.35. These
five are what the spec implies but its tests do not reach; each has a test in Task 4:

1. **A `runs.db` that is not SQLite, read by `open_db_for_reading`** (`unlit status` on a damaged file): raises
   `sqlite3.DatabaseError` (`file is not a database`) and creates no sidecar or folder —
   `test_reading_a_file_that_is_not_sqlite_raises_and_changes_nothing`.
2. **Reading while the writer has the file open** (sidecars present, so `mode=ro`, not `immutable`): a commit made
   after the read connection opened is seen by its next statement, and a write through it is refused —
   `test_reading_while_a_writer_is_open_sees_its_later_commits`.
3. **A stamped file missing a column** (Finding 1: no `_ADDED_COLUMNS`): `open_db_for_reading` treats it as "an older
   schema" and falls through to `open_db`, which mints a store id but does not add the column —
   `test_reading_a_file_missing_a_column_falls_through_to_open_db_and_leaves_the_column_missing`.
4. **The empty projection of a missing file is written into** by a careless caller: nothing reaches the disk and the
   next read is empty again — `test_writing_into_the_empty_projection_touches_no_file`.
5. **`open_reader` on a newer `runs.db`**: `am` does not check the version there (its caller opened the file with
   `open_db` first); the reader opens and reads it unchanged — `test_open_reader_does_not_check_the_schema_version`.

---

## The spec

The spec `docs/superpowers/specs/03-2-1-2-runstore-the-37cf6efa.md`, verbatim, its headings demoted one level.

## 03.2.1.2 runstore: the database, its schema and opening it — spec

Card `37cf6efa`, milestone 2 (`runstore`) of phase 03, the second subtask of story S1 (`d80db40e`). Built on
`c747dea` (card `182836c9`, 03.2.1.1). Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`
(cited as *design*, by line). Source: `am` at `74cc2a0`, the read-only checkout `/home/mtts/Code/agent-manager-pin`
(cited as `am:<path>:<line>`, paths under `src/agent_manager/` and `tests/`). Never edited, imported or installed.

### Intent

`am:store/db.py` (717 lines) up to `open_reader` comes over: the two store errors, the DDL of the run database with
its indexes and triggers, switching to WAL with its retry, opening the database for writing (`open_db`), its identity
(`store_id`), opening it for reading (`open_db_for_reading`) and the live read-only connection (`open_reader`). The
behaviour of each stays as it is in `am`; the layout follows the profile:

- **The DDL** becomes infra table models, one file per table, as `unlit.db`'s tables already are
  (`unlit/infra/sql/tables/*.py`), and the `projects` table of 03.2.1.1 joins them.
- **The SQLite technology that knows no module** (the WAL switch and its retry, the read-only URIs) becomes an infra
  file, `unlit/infra/sql/opening.py`.
- **Opening `runs.db`** (the schema applied, the version checked and stamped, the store id minted) becomes a runstore
  adapter, `RunsDatabase`.
- **The two errors** become runstore domain errors.

The test map file `docs/project/engine-test-map/test_db.md` is created with a row for each of the 79 tests of
`am:tests/store/test_db.py`.

#### Why not the existing `SqliteClient`

`unlit/infra/sql/client.py` (`SqliteClient`) already opens `unlit.db` for the board, and 03.2.1.1's `DbProjects`
runs on it. It does not do what `am`'s `open_db` does, and changing it would change the board's database:

| `am` `open_db` (`am:store/db.py:460-497`) | `SqliteClient` |
|---|---|
| a `user_version` above the build's raises `StoreSchemaError`, file untouched | a newer file is used as it is |
| busy timeout 30 s | 10 s |
| WAL retry only on `database is locked`, pauses 0.05 s doubling to 0.5 s, clamped to the time left | any message with `locked`, a fixed 0.01 s pause |
| one connection usable from any thread (`check_same_thread=False`) | one connection per thread |
| the schema is applied on every open (`IF NOT EXISTS`), the store id minted when missing | migrations run only when `user_version` is behind |
| a read path that never writes (`open_db_for_reading`, `open_reader`) | `peek()`, `None` when the file is missing or behind |

So `SqliteClient` is not touched, and `runs.db` is opened by its own adapter, with `am`'s behaviour. How
`DbProjects` (which takes a `SqliteClient`) and `RunsDatabase` meet is left to the writer card (see *Calls flagged*,
1).

### Inherited constraints

| Constraint | Source |
|---|---|
| `runstore` takes `store/*` except `legacy`; its own database file, `runs.db`, beside `unlit.db` | design l. 144; card |
| Not brought over: `migrate`, the legacy import, `export`; in `store/db.py`, the migration marker and legacy-import code (`MIGRATED_KEY`, `MigrationRequiredError`, `migration_marker`, `_refuse_unmigrated`, `open_db_for_migration`) | design l. 100-101; card |
| Pure code to `domain/` or `application/logic/`; code that touches the outside to `adapters/`; technology that knows no module's types to `infra/` | design l. 138-140; card; `xarch where` |
| A move may change layout, never behaviour | design l. 161-162; card |
| The engine speaks as `unlit` where a person, an agent or a repository sees the name; no other word changes | design l. 112-116; card |
| Frozen contracts (event line, envelope, exit codes) unchanged; none is touched here | design l. 66-68; card |
| No `#` comments, contract-only docstrings, every guard on | design l. 60; card |
| `pydantic` only where the profile allows; `pygents` and `grafo` not used | design l. 57-59; card |
| A port lands only in the card whose own code first uses it | card |
| Tests reshaped into this repository's tiers and shapes; no private names; nothing skipped or xfailed; no wall-clock assertion (count work or inject a clock) | design l. 177-181; card |
| The test map: every `am` test of `test_db.py` against the `unlit` test that proves the same thing, or `left` with the reason; rows of a sibling card's code are `left` with `card 03.2.1.3`; an unproved behaviour is a finding | design l. 186-191; card |
| `tests/scenario/` is frozen | design l. 192; card |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end of this card | design l. 54-56; card |

### Placement (verified with `uv run xarch where`)

| What | Goes to | Why |
|---|---|---|
| the DDL of each table (`am:store/db.py:20-202`) | `unlit/infra/sql/tables/<table>.py`, one tuple of statements per table (below) | infra: "table models, named for the table" |
| `_enable_wal`, `_WAL_RETRY_FIRST_PAUSE`, `_WAL_RETRY_PAUSE_CAP` (`am:300-331`) | `unlit/infra/sql/opening.py`: `enable_wal` | SQLite technology, knows no module |
| `_read_only_uri` (`am:363-373`), and the `mode=ro` URI of `open_reader` (`am:603`) | `unlit/infra/sql/opening.py`: `read_only_uri`, `live_reader_uri` | they call `Path.absolute()`, which `adapters/` may not |
| `StoreSchemaError` (`am:244-258`), `StoreBusyError` (`am:279-297`), `RETRY_ATTEMPTS`, `RETRY_DEADLINE_SECONDS` (`am:225-231`) | `unlit/modules/runstore/domain/errors.py` | domain: "the errors the module's rules raise"; the two constants are part of `StoreBusyError`'s message |
| `BUSY_TIMEOUT_SECONDS`, `SCHEMA_VERSION`, `STORE_ID_KEY` (`am:205-221`); `open_db`, `store_id`, `_table_columns`, `_current_columns`, `_has_current_schema`, `open_db_for_reading`, `open_reader` (`am:419-610`) | `unlit/modules/runstore/adapters/runs_database.py` | touches the disk; `xarch where` gives it the unit tier |
| the schema as one ordered tuple | `runs_database.py`: `SCHEMA` | the adapter applies it; tests build "an older file" from it |
| `uuid4().hex` for the store id | `RandomIds().new().hex` (`unlit/infra/ids.py`) | same 32 lowercase hex characters |
| `_ADDED_COLUMNS`, `_add_missing_columns` (`am:334-360`) | **left** | see *Calls flagged*, 2 |
| `MIGRATED_KEY`, `MigrationRequiredError`, `migration_marker`, `_refuse_unmigrated`, `open_db_for_migration` as a name | **left** (card; design l. 100-101). `open_db_for_migration`'s body is `RunsDatabase.open_db` | |
| `RETRY_FIRST_PAUSE`, `RETRY_PAUSE_CAP`, `immediate`, `read_snapshot`, `is_busy`, `run_with_retry`, `iso` | **left** for card 03.2.1.3 (`36516290`) | its card |

No port is added: no application code in this card uses the database (card rule). Nothing goes to `contract/`,
`domain/published.py`, `kernel/` or `bootstrap/`. `SqliteClient` and `DbProjects` are not changed.

### Behaviour

#### B1. The table models, `unlit/infra/sql/tables/`

Each file holds one module-level tuple of SQL strings, one statement per string (the opener runs them with
`connection.execute`, one at a time, never `executescript`). Every statement is `CREATE ... IF NOT EXISTS`, so
applying the whole tuple to a database that already has it changes nothing. Columns, types, constraints, defaults
and column order are exactly `am`'s (`am:store/db.py:20-202`); only the whitespace may differ.

| File | Constant | Statements |
|---|---|---|
| `run_projects.py` (exists) | `RUN_PROJECTS` | `projects`: becomes `CREATE TABLE IF NOT EXISTS` (today `CREATE TABLE`); nothing else changes |
| `runs.py` | `RUNS` | `runs`, `milestone_id` last |
| `stories.py` | `STORIES` | `stories` |
| `subtasks.py` | `SUBTASKS` | `subtasks` |
| `phases.py` | `PHASES` | `phases`, `detail` last |
| `attempts.py` | `ATTEMPTS` | `attempts` |
| `checkpoints.py` | `CHECKPOINTS` | `checkpoints`, `CHECK (reason IN ('turn', 'parked', 'done', 'escalated'))` |
| `checkpoint_floors.py` | `CHECKPOINT_FLOORS` | `checkpoint_floors`, `CHECK (floor >= 0)` |
| `run_controls.py` | `RUN_CONTROLS` | `run_controls`, `CHECK (command IN ('pause', 'cancel'))` |
| `run_leases.py` | `RUN_LEASES` | `run_leases` |
| `run_claims.py` | `RUN_CLAIMS` | `run_claims`, `PRIMARY KEY (project_id, key)` |
| `board_comments.py` | `BOARD_COMMENTS` | `board_comments`, state `CHECK`, `failed_attempts ... DEFAULT 0`, `PRIMARY KEY (project_id, key)` |
| `meta.py` | `META` | `meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)` |
| `events.py` | `EVENTS` | the `events` table (`AUTOINCREMENT`, `schema ... DEFAULT 1`, source `CHECK`, `UNIQUE (run_id, run_seq)`), then the indexes `events_run_seq (run_id, seq)` and `events_project_seq (project_id, seq)`, then the triggers `events_no_update` and `events_no_delete`, each `SELECT RAISE(ABORT, 'events are append-only')` |

Every table but `projects`, `meta` and `events` (where it is second) has `project_id INTEGER NOT NULL REFERENCES
projects(id)` as its first column; `events` has it second, after `seq`, as in `am`.

#### B2. `unlit/infra/sql/opening.py`

| Name | Behaviour |
|---|---|
| `enable_wal(connection, deadline_seconds: float, monotonic: Callable[[], float], sleep: Callable[[float], None]) -> None` | Runs `PRAGMA journal_mode=WAL`. On `sqlite3.OperationalError` whose text contains `database is locked`, pauses and tries again: the first pause is `0.05`, each later one doubles, capped at `0.5`, and each is clamped to the time left (`deadline - monotonic()`), where `deadline = monotonic() + deadline_seconds` is read once before the first attempt. When no time is left, the last error is re-raised unchanged, with no further pause. Any other error (another `OperationalError` message, a `DatabaseError`) is raised on the first attempt, with no pause. Uncontended, the pragma runs once and `sleep` is never called. (`am:307-331`) |
| `read_only_uri(location: Path) -> str` | `f"{location.absolute().as_uri()}?immutable=1"` when neither `<name>-wal` nor `<name>-shm` exists beside `location`, else `...?mode=ro`. (`am:363-373`) |
| `live_reader_uri(location: Path) -> str` | `f"{location.absolute().as_uri()}?mode=ro"`. (`am:603`) |

The pause constants are private to the file. The docstrings state these contracts.

#### B3. `unlit/modules/runstore/domain/errors.py`

| Name | Behaviour |
|---|---|
| `RETRY_ATTEMPTS = 5`, `RETRY_DEADLINE_SECONDS = 10.0` | the retry budget named in `StoreBusyError`'s message (`am:225-231`); card 03.2.1.3's `run_with_retry` uses them |
| `StoreSchemaError(path: Path, found: int, known: int)`, a `RuntimeError` | message `f"{path} has schema version {found}, but this unlit only knows schema version {known}: this unlit is older than the database. Upgrade unlit; nothing has been changed"`; attributes `path`, `found`. `known` is a new argument because `SCHEMA_VERSION` lives in the adapter, which `domain/` may not import; the adapter always passes its `SCHEMA_VERSION`, so the text is `am`'s with `am` → `unlit` |
| `StoreBusyError(operation: str, attempts: int, elapsed: float)`, a `RuntimeError` | message `f"{operation}: the database stayed busy or locked through {attempts} attempt(s) over {elapsed:.1f} s (retry budget: {RETRY_ATTEMPTS} attempts within {RETRY_DEADLINE_SECONDS:g} s)"`; attributes `operation`, `attempts`, `elapsed`. Nothing raises it in this card (card 03.2.1.3 does) |

#### B4. `RunsDatabase`, `unlit/modules/runstore/adapters/runs_database.py`

Module constants: `BUSY_TIMEOUT_SECONDS = 30.0`, `SCHEMA_VERSION = 1`, `STORE_ID_KEY = "store_id"`, and
`SCHEMA: tuple[str, ...] = (*RUN_PROJECTS, *RUNS, *STORIES, *SUBTASKS, *PHASES, *ATTEMPTS, *CHECKPOINTS,
*CHECKPOINT_FLOORS, *RUN_CONTROLS, *RUN_LEASES, *RUN_CLAIMS, *BOARD_COMMENTS, *META, *EVENTS)`, `am`'s order.

`RunsDatabase(path: Path, ids: RandomIds, monotonic: Callable[[], float] = time.monotonic, sleep: Callable[[float],
None] = time.sleep)`. `path` is the database file (in the app, `StoreLayout(data_dir).db_path`, `<data>/runs.db`);
`am`'s ignored `root` argument is gone. `monotonic` and `sleep` drive only the WAL retry. Every connection it returns
has `row_factory = sqlite3.Row` and `check_same_thread=False`.

| Member | Behaviour (`am:store/db.py:...`) |
|---|---|
| `open_db() -> sqlite3.Connection` | (`:460-497`, without `_refuse_unmigrated`, `:419-457`) Creates `path`'s folder and parents. Connects with `timeout=BUSY_TIMEOUT_SECONDS`. Reads `PRAGMA user_version`: above `SCHEMA_VERSION`, closes the connection and raises `StoreSchemaError(path, found, SCHEMA_VERSION)`, the file's bytes unchanged. Then `enable_wal(connection, BUSY_TIMEOUT_SECONDS, monotonic, sleep)`; every statement of `SCHEMA`; `INSERT INTO meta (key, value) VALUES (STORE_ID_KEY, ids.new().hex) ON CONFLICT(key) DO NOTHING`; when `found < SCHEMA_VERSION`, `PRAGMA user_version = SCHEMA_VERSION`; `commit()`. Returns the connection with no transaction open. On any error after connecting, the connection is closed and the error raised unchanged. Rows already in the file are kept; an existing store id is never changed. |
| `store_id(connection) -> str \| None` (module-level function) | (`:500-511`) The `meta` value under `STORE_ID_KEY`, or `None` when there is no row. Reads by position, so any row factory works. Never writes, commits or mints. |
| `open_db_for_reading() -> sqlite3.Connection` | (`:545-589`, without `_refuse_unmigrated`) No file at `path`: an in-memory database with every statement of `SCHEMA` applied, and nothing created on disk (not even the folder). A file: connects to `read_only_uri(path)` (`uri=True`, busy timeout); `user_version` above `SCHEMA_VERSION` closes it and raises `StoreSchemaError`, nothing created or changed; `user_version == SCHEMA_VERSION` and every table and column of `SCHEMA` present (extra ones allowed): returns that connection, which refuses any write. Otherwise ("an older schema": unstamped, or a table or column missing): closes it and returns `open_db()`, which stamps the file and mints a store id. |
| `open_reader() -> sqlite3.Connection` | (`:592-610`) Connects to `live_reader_uri(path)` (`uri=True`, busy timeout), never `immutable`: each statement sees what was committed when it began, never another connection's open transaction. Any write raises `sqlite3.OperationalError` (`readonly`). A missing file raises `sqlite3.OperationalError` (`unable to open database file`), creating nothing. |

The "current schema" check builds `SCHEMA` once in an in-memory database and compares table and column names, as
`am`'s `_current_columns` (cached) and `_has_current_schema` do; these stay private.

#### Error paths, in one place

- A newer `runs.db`: `open_db` and `open_db_for_reading` raise `StoreSchemaError`; the file, its folder and the
  sidecars are as they were.
- A file that is not SQLite: `open_db` raises `sqlite3.DatabaseError` (`file is not a database`) at once, no pause.
- A lock held on a fresh, pre-WAL file: `open_db` pauses and retries the WAL switch until the lock goes or 30 s
  (by `monotonic`) have passed, then raises the last `sqlite3.OperationalError` (`database is locked`).
- A plain file where `path`'s folder must be: `open_db` raises the `OSError` of `mkdir`.
- `open_reader` on a missing file: `sqlite3.OperationalError`, nothing created.
- A write on an `open_db_for_reading` or `open_reader` connection to an existing file: `sqlite3.OperationalError`.
- `UPDATE` or `DELETE` on `events`: `sqlite3.IntegrityError` (`events are append-only`).
- A row breaking a `NOT NULL`, `CHECK` or `UNIQUE`/`PRIMARY KEY` constraint: `sqlite3.IntegrityError`.

### Tests

All new tests are **unit tier** (`xarch where`): real SQLite files under `tmp_path`, as
`tests/modules/runstore/adapters/test_db_projects.py` does. No test calls `.resolve()` or `.absolute()`, reads the
environment, imports a private name, or asserts wall-clock time: the WAL tests inject a fake clock whose `sleep`
records the pause and advances its `monotonic`. Rows sharing a shape are one parametrized table, each row a
`pytest.param(..., id="<outcome>")`. Loops, `try` and thread plumbing live in module-level helpers, not in test
bodies. Threads are driven with `concurrent.futures.ThreadPoolExecutor`.

#### T1. `tests/modules/runstore/domain/test_errors.py`

1. `test_the_schema_error_names_the_file_both_versions_and_unlit`: `StoreSchemaError(Path("/d/runs.db"), 2, 1)`:
   `str()` equals the full message of B3; `.path`, `.found`; `isinstance(..., RuntimeError)` (`am:683`, message half).
2. `test_the_busy_error_names_the_operation_and_the_budget`: `StoreBusyError("insert", 5, 10.24)`: `str()` ==
   `"insert: the database stayed busy or locked through 5 attempt(s) over 10.2 s (retry budget: 5 attempts within
   10 s)"`; attributes; a `RuntimeError` (added).

#### T2. `tests/modules/runstore/adapters/test_runs_database.py`

Helpers in the file: `_db(path, clock=None) -> RunsDatabase` (real `RandomIds`; the clock's `monotonic`/`sleep` when
given); `_Clock` (`now`, `pauses`, `monotonic()`, `sleep(s)` appends and advances; optional `on_first_sleep`
callback); `_hold_reserved(path)` (a second connection, `isolation_level=None`, `BEGIN IMMEDIATE` on a fresh file:
the lock the WAL pragma fails on at once, `am:tests/store/test_db.py:174-187`); `_user_version(path)`;
`_store_id_rows(path)`; `_listing(folder)` (every path under it with its bytes); `_write_newer(path)` (a bare file
with table `sentinel`, `user_version = SCHEMA_VERSION + 1`); `_write_current(path, stamped: bool, store_id=None)`
(every statement of `SCHEMA`, optionally stamped, optionally a store id); `_MINIMAL_ROWS` and `_PROJECT_TABLES`
copied from `am:tests/store/test_db.py:30-143`. `path = tmp_path / "data" / "runs.db"`.

Opening and WAL:

1. `test_open_db_creates_runs_db_in_wal_mode_and_no_projects_folder` (`am:306`): data folder missing before; after,
   the file exists, `journal_mode == "wal"`, `data / "projects"` does not exist.
2. `test_two_openers_of_one_file_share_rows` (`am:319`, reshaped: no `root`): two `RunsDatabase(path)`; a `projects`
   row committed through the first is read through the second.
3. `test_the_connection_works_from_another_thread_with_a_30_s_busy_timeout` (`am:336`): a `SELECT COUNT(*) FROM runs`
   from a worker thread gives `0`, no error; `PRAGMA busy_timeout == 30000`; `journal_mode == "wal"`.
4. `test_open_db_waits_out_a_lock_held_before_wal` (`am:365`): a reserved lock held on the fresh file; the fake
   clock's first `sleep` releases it; `open_db` returns, `pauses == [0.05]`, WAL on, `runs` empty.
5. `test_open_db_gives_up_at_the_deadline_with_the_lock_error` (`am:395`): the lock never released; raises
   `sqlite3.OperationalError` matching `database is locked`; `pauses[:6] == [0.05, 0.1, 0.2, 0.4, 0.5, 0.5]`,
   `max(pauses) == 0.5`, `sum(pauses) == pytest.approx(30.0)`.
6. `test_a_file_that_is_not_sqlite_raises_at_once` (`am:411`): junk bytes at `path` → `sqlite3.DatabaseError`
   matching `file is not a database`; `pauses == []`.
7. `test_enable_wal_does_not_retry_another_operational_error` (`am:426`): `enable_wal` from `unlit.infra.sql.opening`
   on a `file:<path>?mode=ro` connection → `OperationalError` matching `readonly database`; `pauses == []`.
8. `test_open_db_does_not_pause_when_nothing_holds_a_lock` (`am:451`).
9. `test_a_file_where_the_data_folder_must_be_raises_oserror` (added): `tmp_path / "data"` is a file → `OSError`,
   the file unchanged.

The schema:

10. `test_each_table_has_ams_columns_in_order`, a table of 14 rows (`table`, the column names in `am`'s order), from
    `PRAGMA table_info` after `open_db` (`am:465`, `:479`, `:598`, `:715`). Its rows pin `phases` ending in
    `detail` and `runs` in `milestone_id`.
11. `test_the_projects_and_meta_columns_keep_their_types`, a table: `projects.id` `INTEGER` pk 1; `repo_dir` and
    `created_at` not null; `meta.key` `TEXT` pk 1; `meta.value` `TEXT` not null (`am:479`, `:715`).
12. `test_projects_repo_dir_is_unique` (`am:491`).
13. `test_reopening_keeps_the_rows` (`am:506`).
14. `test_every_project_table_has_a_not_null_project_id_first`, 11 rows (`am:543`): name, type, not null, and the
    only foreign key `("project_id", "projects", "id")`.
15. `test_a_row_without_project_id_is_refused`, 11 rows (`am:558`): `IntegrityError` matching `NOT NULL constraint
    failed: <table>.project_id`; the same row with a project id goes in (count 1).
16. `test_claims_and_comments_are_keyed_by_project_and_key`, 2 rows (`am:576`).
17. `test_events_are_append_only`, 2 rows (added): with one event inserted, `UPDATE events ...` and `DELETE FROM
    events` raise `IntegrityError` matching `events are append-only`; the row is unchanged.
18. `test_the_event_indexes_exist` (added): `sqlite_master` holds `events_run_seq` and `events_project_seq` on
    `events`.
19. `test_check_constraints_refuse_unknown_values`, 5 rows (added): `checkpoints.reason = 'other'`,
    `checkpoint_floors.floor = -1`, `run_controls.command = 'stop'`, `board_comments.state = 'gone'`,
    `events.source = 'other'` → `IntegrityError` matching `CHECK constraint failed`.

Versions:

20. `test_a_new_file_is_stamped_and_reopening_keeps_the_stamp` (`am:653`): `1` after each open.
21. `test_an_unstamped_file_with_the_current_tables_is_stamped_and_keeps_its_rows` (`am:661`).
22. `test_a_newer_file_is_refused_and_left_as_it_was`, 2 rows `open_db` / `open_db_for_reading` (`am:683`, `:705`):
    `StoreSchemaError` with `.found == SCHEMA_VERSION + 1` and `.path == path`; `_listing(data)` unchanged (bytes,
    no sidecars, only `sentinel`).

The store id:

23. `test_open_db_mints_a_store_id_and_commits_it` (`am:765`, `:921`): 32 lowercase hex, no transaction open, a
    fresh connection reads the same single row.
24. `test_the_store_id_is_stable_across_reopens` (`am:778`).
25. `test_two_fresh_files_get_different_store_ids` (`am:788`, reshaped: two paths, no environment).
26. `test_racing_first_opens_agree_on_one_store_id` (`am:802`): 4 workers released by a `threading.Barrier`, each
    `open_db()` then `store_id`; no error, one value, one row.
27. `test_open_db_backfills_a_store_id_into_a_stamped_file_without_one` (`am:837`).
28. `test_open_db_never_changes_an_existing_store_id` (`am:906`).
29. `test_store_id_reads_the_same_with_a_tuple_row_factory` (`am:875`).

Reading:

30. `test_reading_a_missing_file_gives_an_empty_projection_and_creates_nothing` (`am:850`, added half): `store_id`
    is `None`; every table of `SCHEMA` is present and empty; `tmp_path / "data"` does not exist after.
31. `test_reading_a_settled_file_creates_no_sidecars` (`am:610`).
32. `test_reading_reads_the_store_id_open_db_minted` (`am:858`).
33. `test_reading_a_current_file_never_mints_or_writes` (`am:864`): stamped, no store id → `None`, listing
    unchanged, no row; an `INSERT` through the connection raises `OperationalError` (added half).
34. `test_reading_an_unstamped_file_falls_through_to_open_db`, (`am:888`, `:930`): rows kept and read, the file
    stamped `1`, a store id minted and readable.
35. `test_open_reader_is_read_only_and_sees_only_committed_rows` (`am:1549`).
36. `test_open_reader_on_a_missing_file_raises_and_creates_nothing` (added).

#### Existing tests, unchanged

`tests/modules/runstore/adapters/test_db_projects.py` keeps building its client with `Migration(1, RUN_PROJECTS)`;
the `IF NOT EXISTS` change keeps it green.

### The test map: `docs/project/engine-test-map/test_db.md` (79 rows)

Format as `test_projects.md`: `Source:` line (`am` at `74cc2a0`, `tests/store/test_db.py`, card `37cf6efa`),
`## Findings`, `## Where each name went` (the *Placement* table), `## Tests` (`am test | verdict | unlit test |
note`), one row per `def test_` (re-count with `grep -c '^def test_' tests/store/test_db.py` in the pin: 79), then
`added` rows. A parametrized `am` test is one row.

| `am` tests | verdict | `unlit` test(s) |
|---|---|---|
| `test_db_is_a_leaf_module_of_the_store_package:196`, `test_the_store_package_does_not_re_export_db_names:225`, `test_db_imports_only_the_stdlib_and_paths:238`, `test_no_caller_reaches_a_db_name_through_the_store_package:290` | left | source scans; layout and imports are held by `xarch check --strict` |
| `test_iso_is_the_column_encoding_of_a_timestamp:229` | left | `card 03.2.1.3` |
| `test_the_wal_deadline_is_read_from_db_at_call_time:263` | left | patches a module global; `unlit` injects the clock (T2.5 covers the deadline). Finding 3 |
| `:306` | moved | T2.1 |
| `:319` | reshaped | T2.2 |
| `:336` | moved | T2.3 |
| `:365` | reshaped | T2.4 (injected clock, no `time.sleep(0.3)`) |
| `:395` | reshaped | T2.5 (pauses counted, no elapsed time) |
| `:411` | reshaped | T2.6 (`pauses == []` instead of `< 2 s`) |
| `:426` | reshaped | T2.7 |
| `:451` | moved | T2.8 |
| `:465` | reshaped | T2.10 |
| `:479` | reshaped | T2.10, T2.11 |
| `:491` | moved | T2.12 |
| `:506` | moved | T2.13 |
| `test_immediate_holds_the_write_lock_from_begin:526` | left | `card 03.2.1.3` |
| `:543`, `:558`, `:576` | moved | T2.14, T2.15, T2.16 |
| `:598` | reshaped | T2.10 rows `phases`, `runs` (no `_ADDED_COLUMNS`: Finding 1) |
| `:610` | moved | T2.31 |
| `:653`, `:661` | moved | T2.20, T2.21 |
| `:683`, `:705` | reshaped | T2.22 rows, T1.1 (message) |
| `:715` | reshaped | T2.10, T2.11 |
| `:765` | reshaped | T2.23 |
| `:778`, `:802`, `:837`, `:858`, `:875`, `:906` | moved | T2.24, T2.26, T2.27, T2.32, T2.29, T2.28 |
| `:788` | reshaped | T2.25 |
| `:850` | reshaped | T2.30 |
| `:864` | moved | T2.33 |
| `:888`, `:930` | reshaped | T2.34 |
| `:921` | reshaped | T2.23 |
| the 14 legacy and migration tests `:979`, `:998`, `:1010`, `:1024`, `:1040`, `:1058`, `:1070`, `:1078`, `:1090`, `:1113`, `:1118`, `:1132`, `:1142`, `:1166` | left | the migration marker, the legacy refusal and `open_db_for_migration` are not brought over (design l. 100-101; card) |
| the 14 `test_run_with_retry_*` (`:1208`-`:1519`) and the 8 `test_read_snapshot_*`/`test_without_read_snapshot_*` (`:1604`-`:1720`) | left | `card 03.2.1.3` |
| `:1549` | moved | T2.35 |
| — | added | T1.2, T2.9, T2.17, T2.18, T2.19, T2.30 (the schema half), T2.33 (the write half), T2.36 |

Expected counts: Tests 79; Mapped 36 (every test of this card's code: the 36 rows above whose verdict is
`moved` or `reshaped`); Left 43 (4 source scans, `iso` 1, the deadline global 1, `immediate` 1, legacy 14, retry 14,
snapshot 8); Added 8. The implementer recounts from the finished table and the README row uses those numbers.

#### Findings to record in `test_db.md`

1. `_ADDED_COLUMNS` and `_add_missing_columns` are not brought over: every `runs.db` is created by `unlit` with
   `phases.detail` and `runs.milestone_id` already last, and no `am.db` is ever opened (migration not brought over).
   A `runs.db` lacking them would not gain them. Flagged for the maintainer; none if accepted.
2. `open_db` has no `root`: `RunsDatabase` is given the file. None, by design.
3. The WAL retry's clock and sleep are injected into `RunsDatabase`, not read from module globals at call time;
   T2.4-T2.8 count pauses instead of timing them. None, by design.
4. `DbProjects` runs on a `SqliteClient` (with `Migration(1, RUN_PROJECTS)` in its tests), while `runs.db` is opened
   by `RunsDatabase`: no test yet proves `DbProjects` on a `RunsDatabase` connection. Closed by the card that
   brings over the writer (`store/writer.py`), which decides how the store's connection reaches `DbProjects`.
5. No `bootstrap/` code builds `RunsDatabase(StoreLayout(settings.data_dir).db_path, ...)`: no test proves `runs.db`
   is opened beside `unlit.db` in the built app. Carries `test_paths.md` Finding 2 forward; closed by the first
   card whose application code opens the store.
6. `StoreBusyError` is raised by nothing in this card; only its message is proved (T1.2). Closed by card 03.2.1.3.
7. `StoreSchemaError` takes the known version as an argument (`domain/` cannot import the adapter's
   `SCHEMA_VERSION`); the message is `am`'s with `am` → `unlit`. None, by design.

#### Other map edits

- `test_projects.md` Finding 3: replace "That card closes it" with: the real schema is `RunsDatabase`'s `SCHEMA`
  (card `37cf6efa`); joining `DbProjects` to it is `test_db.md` Finding 4.
- `test_paths.md` Finding 2: append "carried to `test_db.md` Finding 5".
- `README.md`, `## Milestone 2: the files mapped`: add the row `[test_db.md](test_db.md) | tests/store/test_db.py |
  37cf6efa | 79 | <mapped> | <left> | <added>`, and the findings of `test_db.md` to its findings list in the same
  style (continuing the numbering after 9). In `## Not yet brought over`, say `store/db.py` is brought over in
  part (up to `open_reader`; `immediate`, `read_snapshot`, `is_busy`, `run_with_retry`, `iso` remain, and the
  migration marker code is not brought over), and keep `tests/store/test_db.py` in the test table's waiting list, marked "in part, card 03.2.1.3".

### Hand-off to the planner

Suggested tasks, each ending with all three gates green; run `uv run xarch where` on each new path first:

1. The table models (B1, `RUN_PROJECTS` to `IF NOT EXISTS`) and the domain errors (B3) with T1.
2. `opening.py` (B2) and `RunsDatabase.open_db` with `SCHEMA` and `store_id` (B4), with T2.1-T2.29.
3. `open_db_for_reading` and `open_reader` (B4), with T2.30-T2.36.
4. `test_db.md`, the edits to `test_projects.md`, `test_paths.md` and the README.

Docstrings state contracts only; no `#` comments; lines within 140 characters. Check `xarch check --strict` after
task 1: a domain file or infra file that no test reaches is reported as `weak`.

#### Review focus candidates

1. A newer `runs.db` must stay byte-for-byte as it was, with no sidecars, through both openers (T2.22).
2. `open_db_for_reading` on a missing file must not create the data folder (T2.30): `unlit status` on a fresh
   machine relies on it.
3. Four first opens racing on a missing file end with one store id and no error (T2.26).
4. A lock held before WAL is waited out, and the wait ends at 30 s with the lock error, not another one (T2.4, T2.5).
5. `open_reader` never sees another connection's open transaction and refuses writes (T2.35).

### Out of scope

- `immediate`, `read_snapshot`, `is_busy`, `run_with_retry`, `iso`, `RETRY_FIRST_PAUSE`, `RETRY_PAUSE_CAP`, their
  tests and `tests/store/test_contention.py`: card 03.2.1.3 (`36516290`), which replaces this card's `card
  03.2.1.3` rows in `test_db.md`.
- The migration marker, `MigrationRequiredError`, `migration_marker`, `_refuse_unmigrated`,
  `open_db_for_migration`, `migrate`, `store/legacy.py`, `export` (not brought over).
- The writer thread, events, leases, checkpoints, control requests, backups, the read commands: later cards.
- Any port, any `bootstrap/` wiring, any change to `SqliteClient`, `DbProjects`, the profile, `tests/scenario/`,
  `tests/architecture/test_rules.py`, or the `am` checkout.

### Calls flagged for the maintainer

1. **`runs.db` gets its own opener, not `SqliteClient`.** Extending the shared client would change `unlit.db`'s
   behaviour (newer-schema refusal, timeouts, threads); not extending it means `runs.db` is opened exactly as
   `am.db` was. The cost: two SQLite openers in the repository, and `DbProjects` (03.2.1.1) still typed on
   `SqliteClient` until the writer card joins them (Finding 4).
2. **`_ADDED_COLUMNS` is dropped** (Finding 1): a column-adding path with nothing to add. If the maintainer wants it
   kept for future added columns, it comes back as infra code with a test that builds an older table.
3. **`StoreSchemaError` gains a `known` argument** (Finding 7): layout, not behaviour.
4. **`RETRY_ATTEMPTS` and `RETRY_DEADLINE_SECONDS` live in `domain/errors.py`**, beside the error whose message
   names them; card 03.2.1.3 may move them with `run_with_retry` if the profile says otherwise.

---

## File map

| File | Action | Responsibility |
|---|---|---|
| `unlit/modules/runstore/domain/errors.py` | create | `RETRY_ATTEMPTS`, `RETRY_DEADLINE_SECONDS`, `StoreSchemaError`, `StoreBusyError` |
| `tests/modules/runstore/domain/test_errors.py` | create | T1.1, T1.2 |
| `unlit/infra/sql/tables/run_projects.py` | modify | `CREATE TABLE` → `CREATE TABLE IF NOT EXISTS` |
| `unlit/infra/sql/tables/{runs,stories,subtasks,phases,attempts,checkpoints,checkpoint_floors,run_controls,run_leases,run_claims,board_comments,meta,events}.py` | create | one DDL tuple each |
| `unlit/infra/sql/opening.py` | create | `enable_wal` (Task 2), `read_only_uri`, `live_reader_uri` (Task 4) |
| `unlit/modules/runstore/adapters/runs_database.py` | create | constants, `SCHEMA`, `RunsDatabase`, `store_id` |
| `tests/modules/runstore/adapters/test_runs_database.py` | create | T2.1-T2.36 and the five Review Focus tests |
| `docs/project/engine-test-map/test_db.md` | create | the 79-row map |
| `docs/project/engine-test-map/test_projects.md`, `test_paths.md`, `README.md` | modify | findings and counts |

---

### Task 1: The store errors (B3, T1)

**Files:**
- Create: `unlit/modules/runstore/domain/errors.py`
- Test: `tests/modules/runstore/domain/test_errors.py`

**Interfaces:**
- Consumes: nothing.
- Produces: `RETRY_ATTEMPTS: int = 5`, `RETRY_DEADLINE_SECONDS: float = 10.0`,
  `StoreSchemaError(path: Path, found: int, known: int)` (a `RuntimeError`, attributes `path`, `found`),
  `StoreBusyError(operation: str, attempts: int, elapsed: float)` (a `RuntimeError`, attributes `operation`,
  `attempts`, `elapsed`), all in `unlit.modules.runstore.domain.errors`.

- [ ] **Step 1: Write the failing test**

Create `tests/modules/runstore/domain/test_errors.py`:

```python
from pathlib import Path

from unlit.modules.runstore.domain.errors import StoreBusyError, StoreSchemaError


def test_the_schema_error_names_the_file_both_versions_and_unlit():
    error = StoreSchemaError(Path("/d/runs.db"), 2, 1)
    assert (str(error), error.path, error.found, isinstance(error, RuntimeError)) == (
        "/d/runs.db has schema version 2, but this unlit only knows schema version 1: this unlit is older than the"
        " database. Upgrade unlit; nothing has been changed",
        Path("/d/runs.db"),
        2,
        True,
    )


def test_the_busy_error_names_the_operation_and_the_budget():
    error = StoreBusyError("insert", 5, 10.24)
    assert (str(error), error.operation, error.attempts, error.elapsed, isinstance(error, RuntimeError)) == (
        "insert: the database stayed busy or locked through 5 attempt(s) over 10.2 s"
        " (retry budget: 5 attempts within 10 s)",
        "insert",
        5,
        10.24,
        True,
    )
```

- [ ] **Step 2: Run test to verify it fails**

Run: `timeout 300 uv run pytest tests/modules/runstore/domain/test_errors.py -v`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.runstore.domain.errors'`.

- [ ] **Step 3: Write minimal implementation**

Create `unlit/modules/runstore/domain/errors.py`:

```python
from pathlib import Path

RETRY_ATTEMPTS = 5
"""The most times a busy write is tried before `StoreBusyError`."""

RETRY_DEADLINE_SECONDS = 10.0
"""No retry of a busy write starts once this many seconds have passed since its first attempt began."""


class StoreSchemaError(RuntimeError):
    """The run database's `PRAGMA user_version` is `found`, above the `known` version this build can open.

    Raised before anything is written: the file was written by a newer `unlit`. Never retried. `path` is the file.
    """

    def __init__(self, path: Path, found: int, known: int) -> None:
        super().__init__(
            f"{path} has schema version {found}, but this unlit only knows schema version {known}: this unlit is older"
            " than the database. Upgrade unlit; nothing has been changed"
        )
        self.path = path
        self.found = found


class StoreBusyError(RuntimeError):
    """A write stayed busy or locked through the whole retry budget (`RETRY_ATTEMPTS` within `RETRY_DEADLINE_SECONDS`).

    `operation` names the write, `attempts` the tries made, `elapsed` the seconds since the first one began. Never
    retried itself.
    """

    def __init__(self, operation: str, attempts: int, elapsed: float) -> None:
        super().__init__(
            f"{operation}: the database stayed busy or locked through {attempts} attempt(s) over {elapsed:.1f} s"
            f" (retry budget: {RETRY_ATTEMPTS} attempts within {RETRY_DEADLINE_SECONDS:g} s)"
        )
        self.operation = operation
        self.attempts = attempts
        self.elapsed = elapsed
```

- [ ] **Step 4: Run test to verify it passes**

Run: `timeout 300 uv run pytest tests/modules/runstore/domain/test_errors.py -v`
Expected: 2 passed.

- [ ] **Step 5: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `xarch` prints `OK: no violations` and no `strict:` finding. Fix any finding by its `fix:` line.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runstore/domain/errors.py tests/modules/runstore/domain/test_errors.py
git commit -m "runstore: StoreSchemaError and StoreBusyError (37cf6efa)"
```

---

### Task 2: The table models, `enable_wal` and `RunsDatabase.open_db` with the schema (B1, B2 `enable_wal`, B4 part; T2.1-T2.19)

This task's `open_db` creates the folder, connects, switches to WAL with retry, applies `SCHEMA` and commits. The
version check, the stamp and the store id come in Task 3.

**Files:**
- Modify: `unlit/infra/sql/tables/run_projects.py` (line 2)
- Create: `unlit/infra/sql/tables/runs.py`, `stories.py`, `subtasks.py`, `phases.py`, `attempts.py`, `checkpoints.py`,
  `checkpoint_floors.py`, `run_controls.py`, `run_leases.py`, `run_claims.py`, `board_comments.py`, `meta.py`,
  `events.py`
- Create: `unlit/infra/sql/opening.py`
- Create: `unlit/modules/runstore/adapters/runs_database.py`
- Test: `tests/modules/runstore/adapters/test_runs_database.py`

**Interfaces:**
- Consumes: `unlit.infra.ids.RandomIds` (`new() -> UUID`).
- Produces:
  - `unlit.infra.sql.tables.<file>.<CONSTANT>: tuple[str, ...]` for each table (names in the file map below).
  - `unlit.infra.sql.opening.enable_wal(connection: sqlite3.Connection, deadline_seconds: float, monotonic:
    Callable[[], float], sleep: Callable[[float], None]) -> None`.
  - `unlit.modules.runstore.adapters.runs_database`: `BUSY_TIMEOUT_SECONDS = 30.0`, `SCHEMA_VERSION = 1`,
    `STORE_ID_KEY = "store_id"`, `SCHEMA: tuple[str, ...]`, `RunsDatabase(path: Path, ids: RandomIds, monotonic:
    Callable[[], float] = time.monotonic, sleep: Callable[[float], None] = time.sleep)` with `open_db() ->
    sqlite3.Connection`.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/runstore/adapters/test_runs_database.py`:

```python
import sqlite3
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

import pytest

from unlit.infra.ids import RandomIds
from unlit.infra.sql.opening import enable_wal
from unlit.modules.runstore.adapters.runs_database import BUSY_TIMEOUT_SECONDS, RunsDatabase

RUN_ID = "run-2026-09-23-01"

_STAMP = "2026-10-07T12:00:00+00:00"

_PROJECT_TABLES = (
    "runs",
    "stories",
    "subtasks",
    "phases",
    "attempts",
    "checkpoints",
    "checkpoint_floors",
    "run_controls",
    "run_leases",
    "run_claims",
    "board_comments",
)

_MINIMAL_ROWS: dict[str, dict[str, object]] = {
    "runs": {
        "id": RUN_ID,
        "workflow": "milestone",
        "repo_dir": "/repo",
        "base_branch": "main",
        "branch_prefix": "m1/",
        "status": "started",
        "config": "{}",
    },
    "stories": {"run_id": RUN_ID, "card_id": "c1", "title": "t", "level": 0, "status": "pending", "position": 0},
    "subtasks": {
        "run_id": RUN_ID,
        "story_id": "s1",
        "card_id": "c1",
        "branch": "b",
        "base_branch": "main",
        "status": "pending",
        "position": 0,
    },
    "phases": {
        "run_id": RUN_ID,
        "story_id": "s1",
        "card_id": "c1",
        "name": "spec",
        "kind": "agent",
        "status": "pending",
        "position": 0,
    },
    "attempts": {
        "run_id": RUN_ID,
        "story_id": "s1",
        "card_id": "c1",
        "phase": "spec",
        "n": 1,
        "status": "started",
        "dispatch": "{}",
    },
    "checkpoints": {
        "run_id": RUN_ID,
        "card_id": "c1",
        "seq": 0,
        "workflow": "task",
        "digest": "d",
        "reason": "turn",
        "agent": "{}",
        "saved_at": _STAMP,
    },
    "checkpoint_floors": {
        "run_id": RUN_ID,
        "card_id": "c1",
        "seq": 0,
        "phase": "spec",
        "loop": 0,
        "source_run": RUN_ID,
        "floor": 0,
    },
    "run_controls": {"run_id": RUN_ID, "seq": 0, "lease": "t1", "command": "pause", "requested_at": _STAMP},
    "run_leases": {
        "run_id": RUN_ID,
        "token": "t1",
        "pid": 1,
        "host": "h",
        "acquired_at": _STAMP,
        "heartbeat_at": _STAMP,
        "accepting": 1,
    },
    "run_claims": {"key": "card:c1", "run_id": RUN_ID, "token": "t1", "claimed_at": _STAMP},
    "board_comments": {
        "run_id": RUN_ID,
        "card_id": "c1",
        "key": "k1",
        "body": "b",
        "state": "pending",
        "created_at": _STAMP,
    },
}

_EVENT_ROW: dict[str, object] = {
    "run_id": RUN_ID,
    "run_seq": 1,
    "ts": _STAMP,
    "kind": "run_upsert",
    "payload": "{}",
    "source": "live",
}

_ACCEPTED: dict[str, dict[str, object]] = {**_MINIMAL_ROWS, "events": _EVENT_ROW}


class _Clock:
    def __init__(self, on_first_sleep: Callable[[], object] = lambda: None) -> None:
        self.now = 0.0
        self.pauses: list[float] = []
        self._on_first_sleep = on_first_sleep

    def monotonic(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        if not self.pauses:
            self._on_first_sleep()
        self.pauses.append(seconds)
        self.now += seconds


def _path(tmp_path: Path) -> Path:
    return tmp_path / "data" / "runs.db"


def _db(path: Path, clock: _Clock | None = None) -> RunsDatabase:
    if clock is None:
        return RunsDatabase(path, RandomIds())
    return RunsDatabase(path, RandomIds(), clock.monotonic, clock.sleep)


def _insert(connection: sqlite3.Connection, table: str, row: dict[str, object]) -> None:
    columns = ", ".join(row)
    marks = ", ".join("?" for _ in row)
    connection.execute(f"INSERT INTO {table} ({columns}) VALUES ({marks})", tuple(row.values()))


def _project(connection: sqlite3.Connection, repo_dir: str = "/repo") -> int:
    return connection.execute("INSERT INTO projects (repo_dir, created_at) VALUES (?, ?)", (repo_dir, _STAMP)).lastrowid


def _hold_reserved(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    holder = sqlite3.connect(path, isolation_level=None)
    holder.execute("BEGIN IMMEDIATE")
    return holder


def _write_plain(path: Path) -> None:
    with closing(sqlite3.connect(path)) as writer:
        writer.execute("CREATE TABLE t (x)")
        writer.commit()


def _journal_mode(connection: sqlite3.Connection) -> str:
    return connection.execute("PRAGMA journal_mode").fetchone()[0]


def _count(connection: sqlite3.Connection, table: str) -> int:
    return connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def _columns(connection: sqlite3.Connection, table: str) -> list[str]:
    return [row[1] for row in connection.execute(f"PRAGMA table_info({table})")]


def _column_info(connection: sqlite3.Connection, table: str, column: str) -> tuple[str, int, int]:
    rows = {row[1]: (row[2], row[3], row[5]) for row in connection.execute(f"PRAGMA table_info({table})")}
    return rows[column]


def _first_column(connection: sqlite3.Connection, table: str) -> tuple[str, str, int]:
    row = connection.execute(f"PRAGMA table_info({table})").fetchall()[0]
    return (row["name"], row["type"], row["notnull"])


def _references(connection: sqlite3.Connection, table: str) -> list[tuple[str, str, str]]:
    return [(row["from"], row["table"], row["to"]) for row in connection.execute(f"PRAGMA foreign_key_list({table})")]


def _key_columns(connection: sqlite3.Connection, table: str) -> dict[str, int]:
    return {row["name"]: row["pk"] for row in connection.execute(f"PRAGMA table_info({table})") if row["pk"]}


def _rows(connection: sqlite3.Connection, table: str) -> list[tuple]:
    return [tuple(row) for row in connection.execute(f"SELECT * FROM {table}")]


def _in_worker(job: Callable[[], object]) -> object:
    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(job).result()


def test_open_db_creates_runs_db_in_wal_mode_and_no_projects_folder(tmp_path: Path):
    path = _path(tmp_path)
    existed_before = path.parent.exists()
    with closing(_db(path).open_db()) as connection:
        mode = _journal_mode(connection)
    assert (existed_before, path.is_file(), mode, (path.parent / "projects").exists()) == (False, True, "wal", False)


def test_two_openers_of_one_file_share_rows(tmp_path: Path):
    path = _path(tmp_path)
    with closing(_db(path).open_db()) as first, closing(_db(path).open_db()) as second:
        project_id = _project(first)
        first.commit()
        seen = second.execute("SELECT id FROM projects WHERE repo_dir = '/repo'").fetchone()[0]
    assert seen == project_id


def test_the_connection_works_from_another_thread_with_a_30_s_busy_timeout(tmp_path: Path):
    with closing(_db(_path(tmp_path)).open_db()) as connection:
        counted = _in_worker(lambda: _count(connection, "runs"))
        timeout = connection.execute("PRAGMA busy_timeout").fetchone()[0]
        mode = _journal_mode(connection)
    assert (counted, timeout, mode) == (0, int(BUSY_TIMEOUT_SECONDS * 1000), "wal")


def test_open_db_waits_out_a_lock_held_before_wal(tmp_path: Path):
    path = _path(tmp_path)
    with closing(_hold_reserved(path)) as holder:
        clock = _Clock(on_first_sleep=holder.close)
        with closing(_db(path, clock).open_db()) as connection:
            seen = (clock.pauses, _journal_mode(connection), _count(connection, "runs"))
    assert seen == ([0.05], "wal", 0)


def test_open_db_gives_up_at_the_deadline_with_the_lock_error(tmp_path: Path):
    path = _path(tmp_path)
    clock = _Clock()
    with closing(_hold_reserved(path)), pytest.raises(sqlite3.OperationalError, match="database is locked"):
        _db(path, clock).open_db()
    assert (clock.pauses[:6], max(clock.pauses), sum(clock.pauses)) == (
        [0.05, 0.1, 0.2, 0.4, 0.5, 0.5],
        0.5,
        pytest.approx(30.0),
    )


def test_a_file_that_is_not_sqlite_raises_at_once(tmp_path: Path):
    path = _path(tmp_path)
    path.parent.mkdir(parents=True)
    path.write_bytes(b"not a database" * 200)
    clock = _Clock()
    with pytest.raises(sqlite3.DatabaseError, match="file is not a database"):
        _db(path, clock).open_db()
    assert clock.pauses == []


def test_enable_wal_does_not_retry_another_operational_error(tmp_path: Path):
    path = tmp_path / "ro.db"
    _write_plain(path)
    clock = _Clock()
    reader = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    with closing(reader), pytest.raises(sqlite3.OperationalError, match="readonly database"):
        enable_wal(reader, 2.0, clock.monotonic, clock.sleep)
    assert clock.pauses == []


def test_open_db_does_not_pause_when_nothing_holds_a_lock(tmp_path: Path):
    clock = _Clock()
    with closing(_db(_path(tmp_path), clock).open_db()) as connection:
        mode = _journal_mode(connection)
    assert (mode, clock.pauses) == ("wal", [])


def test_a_file_where_the_data_folder_must_be_raises_oserror(tmp_path: Path):
    (tmp_path / "data").write_bytes(b"in the way")
    with pytest.raises(OSError, match="File exists"):
        _db(_path(tmp_path)).open_db()
    assert (tmp_path / "data").read_bytes() == b"in the way"


@pytest.mark.parametrize("table, columns", [
    pytest.param("projects", ["id", "repo_dir", "created_at"], id="projects has its three columns"),
    pytest.param(
        "runs",
        ["project_id", "id", "workflow", "repo_dir", "base_branch", "branch_prefix", "status", "started_at", "config",
         "milestone_id"],
        id="runs ends in milestone_id",
    ),
    pytest.param(
        "stories",
        ["project_id", "run_id", "card_id", "title", "level", "status", "tip_branch", "position"],
        id="stories has am's columns in order",
    ),
    pytest.param(
        "subtasks",
        ["project_id", "run_id", "story_id", "card_id", "branch", "base_branch", "status", "worktree_path", "position"],
        id="subtasks has am's columns in order",
    ),
    pytest.param(
        "phases",
        ["project_id", "run_id", "story_id", "card_id", "name", "kind", "status", "started_at", "ended_at", "position",
         "detail"],
        id="phases ends in detail",
    ),
    pytest.param(
        "attempts",
        ["project_id", "run_id", "story_id", "card_id", "phase", "n", "status", "exit_code", "duration", "prompt_path",
         "result_path", "stdout_path", "dispatch"],
        id="attempts has am's columns in order and no token or cost columns",
    ),
    pytest.param(
        "checkpoints",
        ["project_id", "run_id", "card_id", "seq", "workflow", "digest", "reason", "agent", "saved_at"],
        id="checkpoints has am's columns in order",
    ),
    pytest.param(
        "checkpoint_floors",
        ["project_id", "run_id", "card_id", "seq", "phase", "loop", "source_run", "floor"],
        id="checkpoint_floors has am's columns in order",
    ),
    pytest.param(
        "run_controls",
        ["project_id", "run_id", "seq", "lease", "command", "requested_at", "handled_at"],
        id="run_controls has am's columns in order",
    ),
    pytest.param(
        "run_leases",
        ["project_id", "run_id", "token", "pid", "host", "acquired_at", "heartbeat_at", "accepting"],
        id="run_leases has am's columns in order",
    ),
    pytest.param(
        "run_claims",
        ["project_id", "key", "run_id", "token", "claimed_at"],
        id="run_claims has am's columns in order",
    ),
    pytest.param(
        "board_comments",
        ["project_id", "run_id", "card_id", "key", "body", "state", "comment_id", "failed_attempts", "created_at",
         "posted_at"],
        id="board_comments has am's columns in order",
    ),
    pytest.param("meta", ["key", "value"], id="meta is a key and a value"),
    pytest.param(
        "events",
        ["seq", "project_id", "run_id", "run_seq", "ts", "kind", "story_id", "card_id", "phase", "attempt", "schema",
         "payload", "source"],
        id="events has seq first and project_id second",
    ),
])
def test_each_table_has_ams_columns_in_order(tmp_path: Path, table: str, columns: list[str]):
    with closing(_db(_path(tmp_path)).open_db()) as connection:
        found = _columns(connection, table)
    assert found == columns


@pytest.mark.parametrize("table, column, info", [
    pytest.param("projects", "id", ("INTEGER", 0, 1), id="projects.id is the integer primary key"),
    pytest.param("projects", "repo_dir", ("TEXT", 1, 0), id="projects.repo_dir is text, not null"),
    pytest.param("projects", "created_at", ("TEXT", 1, 0), id="projects.created_at is text, not null"),
    pytest.param("meta", "key", ("TEXT", 0, 1), id="meta.key is the text primary key"),
    pytest.param("meta", "value", ("TEXT", 1, 0), id="meta.value is text, not null"),
])
def test_the_projects_and_meta_columns_keep_their_types(tmp_path: Path, table: str, column: str, info: tuple):
    with closing(_db(_path(tmp_path)).open_db()) as connection:
        found = _column_info(connection, table, column)
    assert found == info


def test_projects_repo_dir_is_unique(tmp_path: Path):
    with closing(_db(_path(tmp_path)).open_db()) as connection:
        _project(connection, "/a")
        with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
            _project(connection, "/a")


def test_reopening_keeps_the_rows(tmp_path: Path):
    path = _path(tmp_path)
    with closing(_db(path).open_db()) as first:
        project_id = _project(first)
        _insert(first, "runs", {"project_id": project_id, **_MINIMAL_ROWS["runs"]})
        first.commit()
    with closing(_db(path).open_db()) as second:
        rows = [tuple(row) for row in second.execute("SELECT project_id, id, workflow FROM runs")]
    assert rows == [(project_id, RUN_ID, "milestone")]


@pytest.mark.parametrize(
    "table",
    [pytest.param(table, id=f"{table} starts with a not-null project_id that references projects") for table in _PROJECT_TABLES],
)
def test_every_project_table_has_a_not_null_project_id_first(tmp_path: Path, table: str):
    with closing(_db(_path(tmp_path)).open_db()) as connection:
        found = (_first_column(connection, table), _references(connection, table))
    assert found == (("project_id", "INTEGER", 1), [("project_id", "projects", "id")])


@pytest.mark.parametrize(
    "table",
    [pytest.param(table, id=f"a {table} row without a project_id is refused") for table in _PROJECT_TABLES],
)
def test_a_row_without_project_id_is_refused(tmp_path: Path, table: str):
    with closing(_db(_path(tmp_path)).open_db()) as connection:
        with pytest.raises(sqlite3.IntegrityError, match=f"NOT NULL constraint failed: {table}.project_id"):
            _insert(connection, table, _MINIMAL_ROWS[table])
        _insert(connection, table, {"project_id": _project(connection), **_MINIMAL_ROWS[table]})
        count = _count(connection, table)
    assert count == 1


@pytest.mark.parametrize("table", [
    pytest.param("run_claims", id="a claim is keyed by project and key"),
    pytest.param("board_comments", id="a board comment is keyed by project and key"),
])
def test_claims_and_comments_are_keyed_by_project_and_key(tmp_path: Path, table: str):
    with closing(_db(_path(tmp_path)).open_db()) as connection:
        key_columns = _key_columns(connection, table)
        mine, theirs = _project(connection, "/mine"), _project(connection, "/theirs")
        _insert(connection, table, {"project_id": mine, **_MINIMAL_ROWS[table]})
        _insert(connection, table, {"project_id": theirs, **_MINIMAL_ROWS[table]})
        with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
            _insert(connection, table, {"project_id": mine, **_MINIMAL_ROWS[table]})
        count = _count(connection, table)
    assert (key_columns, count) == ({"project_id": 1, "key": 2}, 2)


@pytest.mark.parametrize("statement", [
    pytest.param("UPDATE events SET kind = 'changed'", id="an event cannot be updated"),
    pytest.param("DELETE FROM events", id="an event cannot be deleted"),
])
def test_events_are_append_only(tmp_path: Path, statement: str):
    with closing(_db(_path(tmp_path)).open_db()) as connection:
        _insert(connection, "events", {"project_id": _project(connection), **_EVENT_ROW})
        before = _rows(connection, "events")
        with pytest.raises(sqlite3.IntegrityError, match="events are append-only"):
            connection.execute(statement)
        after = _rows(connection, "events")
    assert (len(before), after) == (1, before)


def test_the_event_indexes_exist(tmp_path: Path):
    with closing(_db(_path(tmp_path)).open_db()) as connection:
        indexes = [
            tuple(row)
            for row in connection.execute(
                "SELECT name, tbl_name FROM sqlite_master WHERE type = 'index' AND name LIKE 'events%' ORDER BY name"
            )
        ]
    assert indexes == [("events_project_seq", "events"), ("events_run_seq", "events")]


@pytest.mark.parametrize("table, column, value", [
    pytest.param("checkpoints", "reason", "other", id="a checkpoint reason outside the four is refused"),
    pytest.param("checkpoint_floors", "floor", -1, id="a negative checkpoint floor is refused"),
    pytest.param("run_controls", "command", "stop", id="a control command other than pause or cancel is refused"),
    pytest.param("board_comments", "state", "gone", id="a comment state outside the three is refused"),
    pytest.param("events", "source", "other", id="an event source other than live or imported is refused"),
])
def test_check_constraints_refuse_unknown_values(tmp_path: Path, table: str, column: str, value: object):
    with closing(_db(_path(tmp_path)).open_db()) as connection:
        row = {"project_id": _project(connection), **_ACCEPTED[table], column: value}
        with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
            _insert(connection, table, row)
```

Note on `test_the_event_indexes_exist`: the `ORDER BY name` puts `events_project_seq` before `events_run_seq`; the
`LIKE 'events%'` excludes SQLite's own `sqlite_autoindex_events_1` (it starts with `sqlite_`). The test body holds a
comprehension, which is allowed; if `ruff` or `xarch` objects, move it into a helper `_event_indexes(connection)`.

If the `id=f"..."` comprehension lines exceed 140 characters, wrap them; keep the ids as written.

- [ ] **Step 2: Run tests to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/runstore/adapters/test_runs_database.py -v`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.infra.sql.opening'`.

- [ ] **Step 3: Make `projects` idempotent**

In `unlit/infra/sql/tables/run_projects.py`, change line 2 from `    """CREATE TABLE projects (` to
`    """CREATE TABLE IF NOT EXISTS projects (`. The file becomes:

```python
RUN_PROJECTS = (
    """CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY,
    repo_dir TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL
)""",
)
```

- [ ] **Step 4: Create the thirteen table models**

`unlit/infra/sql/tables/runs.py`:

```python
RUNS = (
    """CREATE TABLE IF NOT EXISTS runs (
    project_id INTEGER NOT NULL REFERENCES projects(id),
    id TEXT PRIMARY KEY,
    workflow TEXT NOT NULL,
    repo_dir TEXT NOT NULL,
    base_branch TEXT NOT NULL,
    branch_prefix TEXT NOT NULL,
    status TEXT NOT NULL,
    started_at TEXT,
    config TEXT NOT NULL,
    milestone_id TEXT
)""",
)
```

`unlit/infra/sql/tables/stories.py`:

```python
STORIES = (
    """CREATE TABLE IF NOT EXISTS stories (
    project_id INTEGER NOT NULL REFERENCES projects(id),
    run_id TEXT NOT NULL,
    card_id TEXT NOT NULL,
    title TEXT NOT NULL,
    level INTEGER NOT NULL,
    status TEXT NOT NULL,
    tip_branch TEXT,
    position INTEGER NOT NULL,
    PRIMARY KEY (run_id, card_id)
)""",
)
```

`unlit/infra/sql/tables/subtasks.py`:

```python
SUBTASKS = (
    """CREATE TABLE IF NOT EXISTS subtasks (
    project_id INTEGER NOT NULL REFERENCES projects(id),
    run_id TEXT NOT NULL,
    story_id TEXT NOT NULL,
    card_id TEXT NOT NULL,
    branch TEXT NOT NULL,
    base_branch TEXT NOT NULL,
    status TEXT NOT NULL,
    worktree_path TEXT,
    position INTEGER NOT NULL,
    PRIMARY KEY (run_id, story_id, card_id)
)""",
)
```

`unlit/infra/sql/tables/phases.py`:

```python
PHASES = (
    """CREATE TABLE IF NOT EXISTS phases (
    project_id INTEGER NOT NULL REFERENCES projects(id),
    run_id TEXT NOT NULL,
    story_id TEXT NOT NULL,
    card_id TEXT NOT NULL,
    name TEXT NOT NULL,
    kind TEXT NOT NULL,
    status TEXT NOT NULL,
    started_at TEXT,
    ended_at TEXT,
    position INTEGER NOT NULL,
    detail TEXT,
    PRIMARY KEY (run_id, story_id, card_id, name)
)""",
)
```

`unlit/infra/sql/tables/attempts.py`:

```python
ATTEMPTS = (
    """CREATE TABLE IF NOT EXISTS attempts (
    project_id INTEGER NOT NULL REFERENCES projects(id),
    run_id TEXT NOT NULL,
    story_id TEXT NOT NULL,
    card_id TEXT NOT NULL,
    phase TEXT NOT NULL,
    n INTEGER NOT NULL,
    status TEXT NOT NULL,
    exit_code INTEGER,
    duration REAL,
    prompt_path TEXT,
    result_path TEXT,
    stdout_path TEXT,
    dispatch TEXT NOT NULL,
    PRIMARY KEY (run_id, story_id, card_id, phase, n)
)""",
)
```

`unlit/infra/sql/tables/checkpoints.py`:

```python
CHECKPOINTS = (
    """CREATE TABLE IF NOT EXISTS checkpoints (
    project_id INTEGER NOT NULL REFERENCES projects(id),
    run_id TEXT NOT NULL,
    card_id TEXT NOT NULL,
    seq INTEGER NOT NULL,
    workflow TEXT NOT NULL,
    digest TEXT NOT NULL,
    reason TEXT NOT NULL CHECK (reason IN ('turn', 'parked', 'done', 'escalated')),
    agent TEXT NOT NULL,
    saved_at TEXT NOT NULL,
    PRIMARY KEY (run_id, card_id, seq)
)""",
)
```

`unlit/infra/sql/tables/checkpoint_floors.py`:

```python
CHECKPOINT_FLOORS = (
    """CREATE TABLE IF NOT EXISTS checkpoint_floors (
    project_id INTEGER NOT NULL REFERENCES projects(id),
    run_id TEXT NOT NULL,
    card_id TEXT NOT NULL,
    seq INTEGER NOT NULL,
    phase TEXT NOT NULL,
    loop INTEGER NOT NULL,
    source_run TEXT NOT NULL,
    floor INTEGER NOT NULL CHECK (floor >= 0),
    PRIMARY KEY (run_id, card_id, seq)
)""",
)
```

`unlit/infra/sql/tables/run_controls.py`:

```python
RUN_CONTROLS = (
    """CREATE TABLE IF NOT EXISTS run_controls (
    project_id INTEGER NOT NULL REFERENCES projects(id),
    run_id TEXT NOT NULL,
    seq INTEGER NOT NULL,
    lease TEXT NOT NULL,
    command TEXT NOT NULL CHECK (command IN ('pause', 'cancel')),
    requested_at TEXT NOT NULL,
    handled_at TEXT,
    PRIMARY KEY (run_id, seq)
)""",
)
```

`unlit/infra/sql/tables/run_leases.py`:

```python
RUN_LEASES = (
    """CREATE TABLE IF NOT EXISTS run_leases (
    project_id INTEGER NOT NULL REFERENCES projects(id),
    run_id TEXT PRIMARY KEY,
    token TEXT NOT NULL,
    pid INTEGER NOT NULL,
    host TEXT NOT NULL,
    acquired_at TEXT NOT NULL,
    heartbeat_at TEXT NOT NULL,
    accepting INTEGER NOT NULL
)""",
)
```

`unlit/infra/sql/tables/run_claims.py`:

```python
RUN_CLAIMS = (
    """CREATE TABLE IF NOT EXISTS run_claims (
    project_id INTEGER NOT NULL REFERENCES projects(id),
    key TEXT NOT NULL,
    run_id TEXT NOT NULL,
    token TEXT NOT NULL,
    claimed_at TEXT NOT NULL,
    PRIMARY KEY (project_id, key)
)""",
)
```

`unlit/infra/sql/tables/board_comments.py`:

```python
BOARD_COMMENTS = (
    """CREATE TABLE IF NOT EXISTS board_comments (
    project_id INTEGER NOT NULL REFERENCES projects(id),
    run_id TEXT NOT NULL,
    card_id TEXT NOT NULL,
    key TEXT NOT NULL,
    body TEXT NOT NULL,
    state TEXT NOT NULL CHECK (state IN ('pending', 'posted', 'abandoned')),
    comment_id TEXT,
    failed_attempts INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    posted_at TEXT,
    PRIMARY KEY (project_id, key)
)""",
)
```

`unlit/infra/sql/tables/meta.py`:

```python
META = (
    """CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
)""",
)
```

`unlit/infra/sql/tables/events.py`:

```python
EVENTS = (
    """CREATE TABLE IF NOT EXISTS events (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL REFERENCES projects(id),
    run_id TEXT NOT NULL,
    run_seq INTEGER NOT NULL,
    ts TEXT NOT NULL,
    kind TEXT NOT NULL,
    story_id TEXT,
    card_id TEXT,
    phase TEXT,
    attempt INTEGER,
    schema INTEGER NOT NULL DEFAULT 1,
    payload TEXT NOT NULL,
    source TEXT NOT NULL CHECK (source IN ('live', 'imported')),
    UNIQUE (run_id, run_seq)
)""",
    "CREATE INDEX IF NOT EXISTS events_run_seq ON events (run_id, seq)",
    "CREATE INDEX IF NOT EXISTS events_project_seq ON events (project_id, seq)",
    """CREATE TRIGGER IF NOT EXISTS events_no_update BEFORE UPDATE ON events
BEGIN
    SELECT RAISE(ABORT, 'events are append-only');
END""",
    """CREATE TRIGGER IF NOT EXISTS events_no_delete BEFORE DELETE ON events
BEGIN
    SELECT RAISE(ABORT, 'events are append-only');
END""",
)
```

Diff each file against `am:src/agent_manager/store/db.py:20-202` by eye: column names, types, constraints, defaults and
order must match; only whitespace differs.

- [ ] **Step 5: Create `opening.py` with `enable_wal`**

Create `unlit/infra/sql/opening.py`:

```python
import sqlite3
from collections.abc import Callable

_FIRST_PAUSE = 0.05
_PAUSE_CAP = 0.5


def enable_wal(
    connection: sqlite3.Connection,
    deadline_seconds: float,
    monotonic: Callable[[], float],
    sleep: Callable[[float], None],
) -> None:
    """Switch `connection` to WAL mode, retrying while the database is locked.

    SQLite fails `PRAGMA journal_mode=WAL` at once, without its busy handler, against another connection's write lock
    on a database still in rollback-journal mode. So on `sqlite3.OperationalError` whose text contains `database is
    locked`, it pauses and tries again: the first pause is 0.05 s, each later one doubles up to 0.5 s, and each is
    clamped to the time left before `monotonic()` (read once, before the first attempt) plus `deadline_seconds`. When no
    time is left, the last error is re-raised unchanged, with no further pause. Any other error is raised on the first
    attempt, with no pause. Uncontended, the pragma runs once and `sleep` is never called.
    """
    deadline = monotonic() + deadline_seconds
    pause = _FIRST_PAUSE
    while True:
        try:
            connection.execute("PRAGMA journal_mode=WAL")
            return
        except sqlite3.OperationalError as error:
            if "database is locked" not in str(error):
                raise
            remaining = deadline - monotonic()
            if remaining <= 0:
                raise
            sleep(min(pause, remaining))
            pause = min(pause * 2, _PAUSE_CAP)
```

- [ ] **Step 6: Create `runs_database.py` with `open_db` (schema only)**

Create `unlit/modules/runstore/adapters/runs_database.py`:

```python
import sqlite3
import time
from collections.abc import Callable
from pathlib import Path

from unlit.infra.ids import RandomIds
from unlit.infra.sql.opening import enable_wal
from unlit.infra.sql.tables.attempts import ATTEMPTS
from unlit.infra.sql.tables.board_comments import BOARD_COMMENTS
from unlit.infra.sql.tables.checkpoint_floors import CHECKPOINT_FLOORS
from unlit.infra.sql.tables.checkpoints import CHECKPOINTS
from unlit.infra.sql.tables.events import EVENTS
from unlit.infra.sql.tables.meta import META
from unlit.infra.sql.tables.phases import PHASES
from unlit.infra.sql.tables.run_claims import RUN_CLAIMS
from unlit.infra.sql.tables.run_controls import RUN_CONTROLS
from unlit.infra.sql.tables.run_leases import RUN_LEASES
from unlit.infra.sql.tables.run_projects import RUN_PROJECTS
from unlit.infra.sql.tables.runs import RUNS
from unlit.infra.sql.tables.stories import STORIES
from unlit.infra.sql.tables.subtasks import SUBTASKS

BUSY_TIMEOUT_SECONDS = 30.0
"""How long a statement on `runs.db` waits for another connection's lock before `database is locked`."""

SCHEMA_VERSION = 1
"""The `PRAGMA user_version` this build stamps `runs.db` with and can open."""

STORE_ID_KEY = "store_id"
"""The `meta` key of the database's identity: 32 lowercase hex characters, minted once and never changed."""

SCHEMA: tuple[str, ...] = (
    *RUN_PROJECTS,
    *RUNS,
    *STORIES,
    *SUBTASKS,
    *PHASES,
    *ATTEMPTS,
    *CHECKPOINTS,
    *CHECKPOINT_FLOORS,
    *RUN_CONTROLS,
    *RUN_LEASES,
    *RUN_CLAIMS,
    *BOARD_COMMENTS,
    *META,
    *EVENTS,
)
"""Every statement of the run database, in order; each is `IF NOT EXISTS`, so applying it again changes nothing."""


class RunsDatabase:
    """Opens the run database file `path`. Every connection it returns reads rows as `sqlite3.Row` and may be used
    from any thread; `monotonic` and `sleep` drive only the wait for the WAL switch."""

    def __init__(
        self,
        path: Path,
        ids: RandomIds,
        monotonic: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._path = path
        self._ids = ids
        self._monotonic = monotonic
        self._sleep = sleep

    def open_db(self) -> sqlite3.Connection:
        """A writing connection on `path` in WAL mode, with every statement of `SCHEMA` applied and committed.

        The folder of `path` and its parents are created. The WAL switch is retried while another connection holds a
        lock, until `BUSY_TIMEOUT_SECONDS` have passed. Rows already in the file are kept. On any error after
        connecting, the connection is closed and the error raised unchanged.
        """
        self._path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self._path, timeout=BUSY_TIMEOUT_SECONDS, check_same_thread=False)
        try:
            connection.row_factory = sqlite3.Row
            enable_wal(connection, BUSY_TIMEOUT_SECONDS, self._monotonic, self._sleep)
            for statement in SCHEMA:
                connection.execute(statement)
            connection.commit()
        except BaseException:
            connection.close()
            raise
        return connection
```

`SCHEMA_VERSION` and `STORE_ID_KEY` are defined now and used in Task 3; if `xarch check --strict` reports them as
names only the tests use or unused, carry on: Task 3 uses them. If `ruff` reports nothing, fine.

- [ ] **Step 7: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/runstore/adapters/test_runs_database.py tests/modules/runstore/adapters/test_db_projects.py -v`
Expected: all pass (`test_db_projects.py` stays green with `IF NOT EXISTS`). If
`test_open_db_waits_out_a_lock_held_before_wal` fails with `database is locked` after the first pause, check that the
fake clock's `on_first_sleep` is `holder.close` (closing releases the RESERVED lock).

- [ ] **Step 8: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass. Fix each violation by its `fix:` line; never loosen the profile.

- [ ] **Step 9: Commit**

```bash
git add unlit/infra/sql/tables/ unlit/infra/sql/opening.py unlit/modules/runstore/adapters/runs_database.py \
  tests/modules/runstore/adapters/test_runs_database.py
git commit -m "runstore: the runs.db table models and RunsDatabase.open_db with the WAL retry (37cf6efa)"
```

---

### Task 3: The schema version and the store id (B4 `open_db` complete, `store_id`; T2.20-T2.29)

**Files:**
- Modify: `unlit/modules/runstore/adapters/runs_database.py` (imports; `open_db`; add the static method `store_id`)
- Test: `tests/modules/runstore/adapters/test_runs_database.py` (imports; helpers; tests appended)

**Interfaces:**
- Consumes: `StoreSchemaError(path, found, known)` (Task 1); `RunsDatabase`, `SCHEMA`, `SCHEMA_VERSION`,
  `STORE_ID_KEY` (Task 2).
- Produces: `RunsDatabase.store_id(connection: sqlite3.Connection) -> str | None` in
  `unlit.modules.runstore.adapters.runs_database`; `open_db` now refuses a newer file, stamps `user_version`, mints
  the store id.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runstore/adapters/test_runs_database.py`, replace the import block (top of file, through the
`runs_database` import) with:

```python
import re
import sqlite3
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

import pytest

from unlit.infra.ids import RandomIds
from unlit.infra.sql.opening import enable_wal
from unlit.modules.runstore.adapters.runs_database import (
    BUSY_TIMEOUT_SECONDS,
    SCHEMA,
    SCHEMA_VERSION,
    STORE_ID_KEY,
    RunsDatabase,
)
from unlit.modules.runstore.domain.errors import StoreSchemaError
```

Below `_in_worker` (before the first test), add these helpers:

```python
_HEX_ID = re.compile(r"[0-9a-f]{32}")


def _user_version(path: Path) -> int:
    with closing(sqlite3.connect(path)) as connection:
        return connection.execute("PRAGMA user_version").fetchone()[0]


def _store_id_rows(path: Path) -> list[str]:
    with closing(sqlite3.connect(path)) as connection:
        return [row[0] for row in connection.execute("SELECT value FROM meta WHERE key = ?", (STORE_ID_KEY,))]


def _tables(path: Path) -> list[str]:
    with closing(sqlite3.connect(path)) as connection:
        return [row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")]


def _listing(folder: Path) -> dict[str, bytes | None]:
    if not folder.exists():
        return {}
    return {
        str(entry.relative_to(folder)): entry.read_bytes() if entry.is_file() else None for entry in sorted(folder.rglob("*"))
    }


def _write_newer(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as built:
        built.execute("CREATE TABLE sentinel (x)")
        built.execute(f"PRAGMA user_version = {SCHEMA_VERSION + 1}")
        built.commit()


def _write_current(path: Path, stamped: bool, existing_id: str | None = None, repo_dirs: tuple[str, ...] = ()) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as built:
        for statement in SCHEMA:
            built.execute(statement)
        built.executemany("INSERT INTO projects (repo_dir, created_at) VALUES (?, ?)", [(repo, _STAMP) for repo in repo_dirs])
        built.executemany(
            "INSERT INTO meta (key, value) VALUES (?, ?)", [] if existing_id is None else [(STORE_ID_KEY, existing_id)]
        )
        built.execute(f"PRAGMA user_version = {SCHEMA_VERSION if stamped else 0}")
        built.commit()


def _read_store_id(open_connection: Callable[[], sqlite3.Connection]) -> str | None:
    with closing(open_connection()) as connection:
        return RunsDatabase.store_id(connection)


def _first_open(database: RunsDatabase, barrier: threading.Barrier) -> str | None:
    barrier.wait(timeout=10)
    return _read_store_id(database.open_db)


def _race_first_opens(database: RunsDatabase, racers: int) -> list[str | None]:
    barrier = threading.Barrier(racers)
    with ThreadPoolExecutor(max_workers=racers) as pool:
        return list(pool.map(lambda _: _first_open(database, barrier), range(racers)))


def _repo_dirs(connection: sqlite3.Connection) -> list[str]:
    return [row["repo_dir"] for row in connection.execute("SELECT repo_dir FROM projects")]
```

Append these tests at the end of the file:

```python
def test_a_new_file_is_stamped_and_reopening_keeps_the_stamp(tmp_path: Path):
    path = _path(tmp_path)
    _db(path).open_db().close()
    first = _user_version(path)
    _db(path).open_db().close()
    assert (first, _user_version(path), SCHEMA_VERSION) == (1, 1, 1)


def test_an_unstamped_file_with_the_current_tables_is_stamped_and_keeps_its_rows(tmp_path: Path):
    path = _path(tmp_path)
    _write_current(path, stamped=False, repo_dirs=("/kept",))
    before = _user_version(path)
    with closing(_db(path).open_db()) as connection:
        kept = _repo_dirs(connection)
    assert (before, kept, _user_version(path)) == (0, ["/kept"], 1)


@pytest.mark.parametrize("opener", [
    pytest.param(RunsDatabase.open_db, id="open_db refuses a newer file and leaves it as it was"),
])
def test_a_newer_file_is_refused_and_left_as_it_was(tmp_path: Path, opener: Callable[[RunsDatabase], sqlite3.Connection]):
    path = _path(tmp_path)
    _write_newer(path)
    before = _listing(path.parent)
    with pytest.raises(StoreSchemaError) as raised:
        opener(_db(path))
    assert (raised.value.found, raised.value.path, _listing(path.parent), _tables(path)) == (
        SCHEMA_VERSION + 1,
        path,
        before,
        ["sentinel"],
    )


def test_open_db_mints_a_store_id_and_commits_it(tmp_path: Path):
    path = _path(tmp_path)
    with closing(_db(path).open_db()) as connection:
        minted, open_transaction = RunsDatabase.store_id(connection), connection.in_transaction
    assert (bool(_HEX_ID.fullmatch(minted)), open_transaction, _store_id_rows(path)) == (True, False, [minted])


def test_the_store_id_is_stable_across_reopens(tmp_path: Path):
    path = _path(tmp_path)
    reads = [_read_store_id(_db(path).open_db) for _ in range(3)]
    assert (reads[0] is not None, len(set(reads)), _store_id_rows(path)) == (True, 1, [reads[0]])


def test_two_fresh_files_get_different_store_ids(tmp_path: Path):
    first_path, second_path = tmp_path / "one" / "runs.db", tmp_path / "two" / "runs.db"
    first, second = _read_store_id(_db(first_path).open_db), _read_store_id(_db(second_path).open_db)
    assert (first is not None, second is not None, first != second) == (True, True, True)


def test_racing_first_opens_agree_on_one_store_id(tmp_path: Path):
    path = _path(tmp_path)
    seen = _race_first_opens(_db(path), 4)
    assert (len(seen), len(set(seen)), seen[0] is not None, _store_id_rows(path)) == (4, 1, True, [seen[0]])


def test_open_db_backfills_a_store_id_into_a_stamped_file_without_one(tmp_path: Path):
    path = _path(tmp_path)
    _write_current(path, stamped=True)
    before = _store_id_rows(path)
    minted = _read_store_id(_db(path).open_db)
    assert (before, bool(_HEX_ID.fullmatch(minted)), _store_id_rows(path), _user_version(path)) == (
        [],
        True,
        [minted],
        1,
    )


def test_open_db_never_changes_an_existing_store_id(tmp_path: Path):
    path = _path(tmp_path)
    _write_current(path, stamped=True, existing_id="kept-as-is")
    reads = (_read_store_id(_db(path).open_db), _read_store_id(_db(path).open_db))
    assert (reads, _store_id_rows(path)) == (("kept-as-is", "kept-as-is"), ["kept-as-is"])


def test_store_id_reads_the_same_with_a_tuple_row_factory(tmp_path: Path):
    with closing(_db(_path(tmp_path)).open_db()) as connection:
        with_rows = RunsDatabase.store_id(connection)
        connection.row_factory = None
        with_tuples = RunsDatabase.store_id(connection)
    assert (with_rows is not None, with_tuples) == (True, with_rows)
```

`test_the_store_id_is_stable_across_reopens` holds a list comprehension over `range(3)`; that is not a `for`
statement. If a guard reports it, replace it with three named calls `first`, `second`, `third`.

- [ ] **Step 2: Run tests to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/runstore/adapters/test_runs_database.py -v`
Expected: the Task 2 tests still pass; the new ones FAIL, among them every test that reads the store id with
`AttributeError: type object 'RunsDatabase' has no attribute 'store_id'`, and
`test_a_newer_file_is_refused_and_left_as_it_was` with `DID NOT RAISE <class '...StoreSchemaError'>`.

- [ ] **Step 3: Implement the version check, the stamp, the store id and `store_id`**

In `unlit/modules/runstore/adapters/runs_database.py`, add after the last `unlit.infra.sql.tables` import:

```python
from unlit.modules.runstore.domain.errors import StoreSchemaError
```

Replace the whole `open_db` method with:

```python
    def open_db(self) -> sqlite3.Connection:
        """A writing connection on `path` in WAL mode, with every statement of `SCHEMA` applied, the file stamped
        `SCHEMA_VERSION` and a store id present, all committed; no transaction is open on return.

        The folder of `path` and its parents are created. A `user_version` above `SCHEMA_VERSION` closes the
        connection and raises `StoreSchemaError` before anything is written, so the file's bytes are unchanged. The WAL
        switch is retried while another connection holds a lock, until `BUSY_TIMEOUT_SECONDS` have passed. A missing
        `STORE_ID_KEY` row is inserted with a fresh 32-character lowercase hex id; an existing one is never changed.
        Rows already in the file are kept. On any error after connecting, the connection is closed and the error raised
        unchanged.
        """
        self._path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self._path, timeout=BUSY_TIMEOUT_SECONDS, check_same_thread=False)
        try:
            connection.row_factory = sqlite3.Row
            found = connection.execute("PRAGMA user_version").fetchone()[0]
            if found > SCHEMA_VERSION:
                raise StoreSchemaError(self._path, found, SCHEMA_VERSION)
            enable_wal(connection, BUSY_TIMEOUT_SECONDS, self._monotonic, self._sleep)
            for statement in SCHEMA:
                connection.execute(statement)
            connection.execute(
                "INSERT INTO meta (key, value) VALUES (?, ?) ON CONFLICT(key) DO NOTHING",
                (STORE_ID_KEY, self._ids.new().hex),
            )
            if found < SCHEMA_VERSION:
                connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
            connection.commit()
        except BaseException:
            connection.close()
            raise
        return connection
```

Add this static method to `RunsDatabase`, after `open_db` (`xarch` holds `adapters/` to classes: a top-level public
function is reported as `weak` by `parts.adapters.holds`):

```python
    @staticmethod
    def store_id(connection: sqlite3.Connection) -> str | None:
        """The database's `STORE_ID_KEY` value from `meta`, or `None` when there is no such row.

        Never writes, commits or mints; any row factory works.
        """
        row = connection.execute("SELECT value FROM meta WHERE key = ?", (STORE_ID_KEY,)).fetchone()
        return None if row is None else row[0]
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/runstore/adapters/test_runs_database.py -v`
Expected: all pass. `test_a_file_that_is_not_sqlite_raises_at_once` now fails on the `user_version` read, still
`DatabaseError` (`file is not a database`) with no pause.

- [ ] **Step 5: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runstore/adapters/runs_database.py tests/modules/runstore/adapters/test_runs_database.py
git commit -m "runstore: runs.db's schema version and store id (37cf6efa)"
```

---

### Task 4: Reading: `open_db_for_reading` and `open_reader` (B2 URIs, B4 rest; T2.22 second row, T2.30-T2.36, Review Focus)

**Files:**
- Modify: `unlit/infra/sql/opening.py` (add `read_only_uri`, `live_reader_uri`; add `from pathlib import Path`)
- Modify: `unlit/modules/runstore/adapters/runs_database.py` (imports; `functools`; private schema check; two methods)
- Test: `tests/modules/runstore/adapters/test_runs_database.py`

**Interfaces:**
- Consumes: everything from Tasks 2-3.
- Produces: `read_only_uri(location: Path) -> str`, `live_reader_uri(location: Path) -> str` in
  `unlit.infra.sql.opening`; `RunsDatabase.open_db_for_reading() -> sqlite3.Connection`,
  `RunsDatabase.open_reader() -> sqlite3.Connection`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runstore/adapters/test_runs_database.py`:

Add the second row to the `opener` table of `test_a_newer_file_is_refused_and_left_as_it_was`, so the decorator reads:

```python
@pytest.mark.parametrize("opener", [
    pytest.param(RunsDatabase.open_db, id="open_db refuses a newer file and leaves it as it was"),
    pytest.param(RunsDatabase.open_db_for_reading, id="open_db_for_reading refuses a newer file and creates nothing"),
])
```

Add these helpers below `_repo_dirs`:

```python
_ALL_TABLES = ("projects", *_PROJECT_TABLES, "meta", "events")


def _counts(connection: sqlite3.Connection) -> dict[str, int]:
    return {table: _count(connection, table) for table in _ALL_TABLES}


def _sidecars(path: Path) -> list[str]:
    return sorted(entry.name for entry in path.parent.glob(f"{path.name}-*"))


def _meta_keys(connection: sqlite3.Connection) -> set[str]:
    return {row["key"] for row in connection.execute("SELECT key FROM meta")}


def _drop_column(path: Path, table: str, column: str) -> None:
    with closing(sqlite3.connect(path)) as connection:
        connection.execute(f"ALTER TABLE {table} DROP COLUMN {column}")
        connection.commit()
```

Append these tests:

```python
def test_reading_a_missing_file_gives_an_empty_projection_and_creates_nothing(tmp_path: Path):
    with closing(_db(_path(tmp_path)).open_db_for_reading()) as connection:
        seen = (RunsDatabase.store_id(connection), _counts(connection))
    assert (seen, (tmp_path / "data").exists()) == ((None, dict.fromkeys(_ALL_TABLES, 0)), False)


def test_reading_a_settled_file_creates_no_sidecars(tmp_path: Path):
    path = _path(tmp_path)
    _db(path).open_db().close()
    before = _sidecars(path)
    _db(path).open_db_for_reading().close()
    assert (before, _sidecars(path)) == ([], [])


def test_reading_reads_the_store_id_open_db_minted(tmp_path: Path):
    database = _db(_path(tmp_path))
    minted = _read_store_id(database.open_db)
    assert (minted is not None, _read_store_id(database.open_db_for_reading)) == (True, minted)


def test_reading_a_current_file_never_mints_or_writes(tmp_path: Path):
    path = _path(tmp_path)
    _write_current(path, stamped=True)
    before = _listing(path.parent)
    with closing(_db(path).open_db_for_reading()) as connection:
        read = RunsDatabase.store_id(connection)
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            _project(connection)
    assert (read, _listing(path.parent), _store_id_rows(path)) == (None, before, [])


def test_reading_an_unstamped_file_falls_through_to_open_db(tmp_path: Path):
    path = _path(tmp_path)
    _write_current(path, stamped=False, repo_dirs=("/kept",))
    with closing(_db(path).open_db_for_reading()) as connection:
        kept, read = _repo_dirs(connection), RunsDatabase.store_id(connection)
    assert (kept, read is not None, _user_version(path), _store_id_rows(path)) == (["/kept"], True, 1, [read])


def test_open_reader_is_read_only_and_sees_only_committed_rows(tmp_path: Path):
    database = _db(_path(tmp_path))
    with closing(database.open_db()) as writer, closing(database.open_reader()) as reader:
        writer.execute("INSERT INTO meta (key, value) VALUES ('committed', 'v')")
        writer.commit()
        writer.execute("INSERT INTO meta (key, value) VALUES ('uncommitted', 'v')")
        keys = _meta_keys(reader)
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            reader.execute("INSERT INTO meta (key, value) VALUES ('refused', 'v')")
        writer.rollback()
    assert ("committed" in keys, "uncommitted" in keys) == (True, False)


def test_open_reader_on_a_missing_file_raises_and_creates_nothing(tmp_path: Path):
    with pytest.raises(sqlite3.OperationalError, match="unable to open database file"):
        _db(_path(tmp_path)).open_reader()
    assert not (tmp_path / "data").exists()


def test_reading_a_file_that_is_not_sqlite_raises_and_changes_nothing(tmp_path: Path):
    path = _path(tmp_path)
    path.parent.mkdir(parents=True)
    path.write_bytes(b"not a database" * 200)
    before = _listing(path.parent)
    with pytest.raises(sqlite3.DatabaseError, match="file is not a database"):
        _db(path).open_db_for_reading()
    assert _listing(path.parent) == before


def test_reading_while_a_writer_is_open_sees_its_later_commits(tmp_path: Path):
    database = _db(_path(tmp_path))
    with closing(database.open_db()) as writer, closing(database.open_db_for_reading()) as reader:
        before = _count(reader, "projects")
        _project(writer)
        writer.commit()
        after = _count(reader, "projects")
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            _project(reader)
    assert (before, after) == (0, 1)


def test_reading_a_file_missing_a_column_falls_through_to_open_db_and_leaves_the_column_missing(tmp_path: Path):
    path = _path(tmp_path)
    _write_current(path, stamped=True)
    _drop_column(path, "phases", "detail")
    with closing(_db(path).open_db_for_reading()) as connection:
        read, columns = RunsDatabase.store_id(connection), _columns(connection, "phases")
    assert (read is not None, "detail" in columns, _store_id_rows(path)) == (True, False, [read])


def test_writing_into_the_empty_projection_touches_no_file(tmp_path: Path):
    database = _db(_path(tmp_path))
    with closing(database.open_db_for_reading()) as first:
        _project(first)
        first.commit()
    with closing(database.open_db_for_reading()) as second:
        count = _count(second, "projects")
    assert (count, (tmp_path / "data").exists()) == (0, False)


def test_open_reader_does_not_check_the_schema_version(tmp_path: Path):
    path = _path(tmp_path)
    _write_newer(path)
    with closing(_db(path).open_reader()) as reader:
        seen = (reader.execute("PRAGMA user_version").fetchone()[0], _count(reader, "sentinel"))
    assert seen == (SCHEMA_VERSION + 1, 0)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/runstore/adapters/test_runs_database.py -v`
Expected: FAIL at collection with `AttributeError: type object 'RunsDatabase' has no attribute
'open_db_for_reading'` (raised by the `opener` table).

- [ ] **Step 3: Add the URIs to `opening.py`**

In `unlit/infra/sql/opening.py`, add `from pathlib import Path` to the imports (after `from collections.abc import
Callable`), and append:

```python
def read_only_uri(location: Path) -> str:
    """A URI that opens the existing file `location` without writing or creating anything.

    `immutable=1` (no lock, nothing created, the rows as they are at open) when neither `<name>-wal` nor `<name>-shm`
    exists beside `location`, so no connection holds the file; else `mode=ro`, which reads the rows live.
    """
    settled = not any(location.with_name(location.name + suffix).exists() for suffix in ("-wal", "-shm"))
    return f"{location.absolute().as_uri()}?{'immutable=1' if settled else 'mode=ro'}"


def live_reader_uri(location: Path) -> str:
    """A `mode=ro` URI on `location`, never `immutable`: each statement sees what was committed when it began."""
    return f"{location.absolute().as_uri()}?mode=ro"
```

- [ ] **Step 4: Add the reading methods to `RunsDatabase`**

In `unlit/modules/runstore/adapters/runs_database.py`:

Add `import functools` as the first import line (before `import sqlite3`), and change the `opening` import to:

```python
from unlit.infra.sql.opening import enable_wal, live_reader_uri, read_only_uri
```

Add these two methods to `RunsDatabase`, after `open_db`:

```python
    def open_db_for_reading(self) -> sqlite3.Connection:
        """A connection that reads the run database and, for a current file, never writes it.

        No file at `path`: an in-memory database with every statement of `SCHEMA` applied, and nothing created on disk.
        A `user_version` above `SCHEMA_VERSION`: `StoreSchemaError`, nothing created or changed. `SCHEMA_VERSION` with
        every table and column of `SCHEMA` present (extra ones allowed): a read-only connection that refuses any write.
        Anything older (unstamped, or a table or column missing): `open_db()`, which stamps the file and mints a store
        id.
        """
        if not self._path.exists():
            memory = sqlite3.connect(":memory:", check_same_thread=False)
            memory.row_factory = sqlite3.Row
            for statement in SCHEMA:
                memory.execute(statement)
            return memory
        connection = sqlite3.connect(
            read_only_uri(self._path), uri=True, timeout=BUSY_TIMEOUT_SECONDS, check_same_thread=False
        )
        connection.row_factory = sqlite3.Row
        try:
            found = connection.execute("PRAGMA user_version").fetchone()[0]
            if found > SCHEMA_VERSION:
                raise StoreSchemaError(self._path, found, SCHEMA_VERSION)
            current = found == SCHEMA_VERSION and _has_current_schema(connection)
        except BaseException:
            connection.close()
            raise
        if current:
            return connection
        connection.close()
        return self.open_db()

    def open_reader(self) -> sqlite3.Connection:
        """A read-only connection on the existing file `path`, which another connection may be writing.

        Each statement sees what was committed when it began, never another connection's open transaction. Any write
        raises `sqlite3.OperationalError`. A missing file raises `sqlite3.OperationalError` and nothing is created. The
        schema version is not checked.
        """
        connection = sqlite3.connect(
            live_reader_uri(self._path), uri=True, timeout=BUSY_TIMEOUT_SECONDS, check_same_thread=False
        )
        connection.row_factory = sqlite3.Row
        return connection
```

Append at the end of the module, the private schema check:

```python
def _table_columns(connection: sqlite3.Connection) -> dict[str, set[str]]:
    tables = [row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")]
    return {table: {row[1] for row in connection.execute(f"PRAGMA table_info({table})")} for table in tables}


@functools.cache
def _current_columns() -> dict[str, set[str]]:
    memory = sqlite3.connect(":memory:")
    try:
        for statement in SCHEMA:
            memory.execute(statement)
        return _table_columns(memory)
    finally:
        memory.close()


def _has_current_schema(connection: sqlite3.Connection) -> bool:
    found = _table_columns(connection)
    return all(columns <= found.get(table, set()) for table, columns in _current_columns().items())
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/runstore/adapters/test_runs_database.py -v`
Expected: all pass. If `test_reading_a_file_missing_a_column_...` fails at `_drop_column` with a syntax error, the
bundled SQLite is older than 3.35; check `python -c "import sqlite3; print(sqlite3.sqlite_version)"` and report it —
do not skip the test.

- [ ] **Step 6: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass. `opening.py` calls `.absolute()`, allowed in `infra/` (not in `adapters/`); if `xarch` reports
the adapter calling it, the call has leaked into `runs_database.py`: move it back into `opening.py`.

- [ ] **Step 7: Commit**

```bash
git add unlit/infra/sql/opening.py unlit/modules/runstore/adapters/runs_database.py \
  tests/modules/runstore/adapters/test_runs_database.py
git commit -m "runstore: reading runs.db with open_db_for_reading and open_reader (37cf6efa)"
```

---

### Task 5: The test map `test_db.md` and the edits to the other maps

**Files:**
- Create: `docs/project/engine-test-map/test_db.md`
- Modify: `docs/project/engine-test-map/test_projects.md` (Finding 3)
- Modify: `docs/project/engine-test-map/test_paths.md` (Finding 2)
- Modify: `docs/project/engine-test-map/README.md` (milestone 2 table, findings, *Not yet brought over*)

**Interfaces:**
- Consumes: the test names of Tasks 1-4 (exact, below).
- Produces: documentation only.

- [ ] **Step 1: Re-count the `am` tests and check the `unlit` names**

Run: `grep -c '^def test_' /home/mtts/Code/agent-manager-pin/tests/store/test_db.py`
Expected: `79`.

Run: `timeout 300 uv run pytest tests/modules/runstore -q --collect-only | tail -3`
Expected: every test named in the table below is collected (compare by eye; names in the map must match exactly).

- [ ] **Step 2: Create `test_db.md`**

Create `docs/project/engine-test-map/test_db.md` with this content (`T` stands for
`tests/modules/runstore/adapters/test_runs_database.py`, as the first paragraph of `## Tests` says):

````markdown
# Test map: `am` `tests/store/test_db.py`

Source: `am` at `74cc2a0`, `tests/store/test_db.py`. Card `37cf6efa`.

## Findings

1. `_ADDED_COLUMNS` and `_add_missing_columns` are not brought over: every `runs.db` is created by `unlit` with
   `phases.detail` and `runs.milestone_id` already last, and no `am.db` is ever opened (migration not brought over).
   A `runs.db` lacking them would not gain them (pinned by
   `test_reading_a_file_missing_a_column_falls_through_to_open_db_and_leaves_the_column_missing`). Flagged for the
   maintainer; none if accepted.
2. `open_db` has no `root`: `RunsDatabase` is given the file. None, by design.
3. The WAL retry's clock and sleep are injected into `RunsDatabase`, not read from module globals at call time; the
   WAL tests count pauses instead of timing them. None, by design.
4. `DbProjects` runs on a `SqliteClient` (with `Migration(1, RUN_PROJECTS)` in its tests), while `runs.db` is opened
   by `RunsDatabase`: no test yet proves `DbProjects` on a `RunsDatabase` connection. Closed by the card that brings
   over the writer (`store/writer.py`), which decides how the store's connection reaches `DbProjects`.
5. No `bootstrap/` code builds `RunsDatabase(StoreLayout(settings.data_dir).db_path, ...)`: no test proves `runs.db`
   is opened beside `unlit.db` in the built app. Carries `test_paths.md` Finding 2 forward; closed by the first card
   whose application code opens the store.
6. `StoreBusyError` is raised by nothing in this card; only its message is proved
   (`tests/modules/runstore/domain/test_errors.py::test_the_busy_error_names_the_operation_and_the_budget`). Closed
   by card 03.2.1.3 (`36516290`).
7. `StoreSchemaError` takes the known version as an argument (`domain/` cannot import the adapter's
   `SCHEMA_VERSION`); the message is `am`'s with `am` → `unlit`. None, by design.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `store/db.py`: the DDL of each table (`store/db.py:20-202`) | `unlit/infra/sql/tables/<table>.py`: `RUN_PROJECTS` (now `IF NOT EXISTS`), `RUNS`, `STORIES`, `SUBTASKS`, `PHASES`, `ATTEMPTS`, `CHECKPOINTS`, `CHECKPOINT_FLOORS`, `RUN_CONTROLS`, `RUN_LEASES`, `RUN_CLAIMS`, `BOARD_COMMENTS`, `META`, `EVENTS` |
| `_SCHEMA` | `unlit/modules/runstore/adapters/runs_database.py`: `SCHEMA`, one statement per string, `am`'s order |
| `_enable_wal`, `_WAL_RETRY_FIRST_PAUSE`, `_WAL_RETRY_PAUSE_CAP` | `unlit/infra/sql/opening.py`: `enable_wal` (clock and sleep injected), private pause constants |
| `_read_only_uri`; the `mode=ro` URI of `open_reader` | `unlit/infra/sql/opening.py`: `read_only_uri`, `live_reader_uri` |
| `StoreSchemaError`, `StoreBusyError`, `RETRY_ATTEMPTS`, `RETRY_DEADLINE_SECONDS` | `unlit/modules/runstore/domain/errors.py` (`StoreSchemaError` gains `known`) |
| `BUSY_TIMEOUT_SECONDS`, `SCHEMA_VERSION`, `STORE_ID_KEY` | `unlit/modules/runstore/adapters/runs_database.py` |
| `open_db`, `open_db_for_migration`'s body | `RunsDatabase.open_db` |
| `store_id` | `RunsDatabase.store_id`, a static method (`adapters/` holds classes: `parts.adapters.holds`) |
| `_table_columns`, `_current_columns`, `_has_current_schema` | private in `runs_database.py` |
| `open_db_for_reading`, `open_reader` | `RunsDatabase.open_db_for_reading`, `RunsDatabase.open_reader` |
| `uuid4().hex` | `RandomIds().new().hex` (`unlit/infra/ids.py`) |
| `_ADDED_COLUMNS`, `_add_missing_columns` | left: Finding 1 |
| `MIGRATED_KEY`, `MigrationRequiredError`, `migration_marker`, `_refuse_unmigrated`, `open_db_for_migration` (as a name) | left: not brought over (design l. 100-101) |
| `RETRY_FIRST_PAUSE`, `RETRY_PAUSE_CAP`, `immediate`, `read_snapshot`, `is_busy`, `run_with_retry`, `iso` | left for card 03.2.1.3 (`36516290`) |

## Tests

`T` is `tests/modules/runstore/adapters/test_runs_database.py`; `E` is
`tests/modules/runstore/domain/test_errors.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_db_is_a_leaf_module_of_the_store_package:196` | left | | source scan; layout is held by `xarch check --strict` |
| `test_the_store_package_does_not_re_export_db_names:225` | left | | source scan; held by `xarch check --strict` |
| `test_iso_is_the_column_encoding_of_a_timestamp:229` | left | | card 03.2.1.3 |
| `test_db_imports_only_the_stdlib_and_paths:238` | left | | source scan; imports are held by `xarch check --strict` |
| `test_the_wal_deadline_is_read_from_db_at_call_time:263` | left | | patches a module global; `unlit` injects the clock (`T::test_open_db_gives_up_at_the_deadline_with_the_lock_error` covers the deadline). Finding 3 |
| `test_no_caller_reaches_a_db_name_through_the_store_package:290` | left | | source scan; held by `xarch check --strict` |
| `test_open_db_creates_the_machine_file_in_wal_mode_and_no_projects_dir:306` | moved | `T::test_open_db_creates_runs_db_in_wal_mode_and_no_projects_folder` | |
| `test_two_roots_open_one_file:319` | reshaped | `T::test_two_openers_of_one_file_share_rows` | no `root` (Finding 2) |
| `test_open_db_connection_can_be_used_from_another_thread:336` | moved | `T::test_the_connection_works_from_another_thread_with_a_30_s_busy_timeout` | |
| `test_open_db_waits_out_a_writer_holding_a_fresh_db_before_wal:365` | reshaped | `T::test_open_db_waits_out_a_lock_held_before_wal` | injected clock, no `time.sleep(0.3)` |
| `test_open_db_reraises_database_is_locked_after_the_deadline:395` | reshaped | `T::test_open_db_gives_up_at_the_deadline_with_the_lock_error` | pauses counted, no elapsed time |
| `test_open_db_does_not_retry_an_error_other_than_database_is_locked:411` | reshaped | `T::test_a_file_that_is_not_sqlite_raises_at_once` | `pauses == []` instead of `< 2 s` |
| `test_enable_wal_does_not_retry_an_operational_error_other_than_locked:426` | reshaped | `T::test_enable_wal_does_not_retry_another_operational_error` | injected clock |
| `test_open_db_does_not_sleep_when_nothing_holds_a_lock:451` | moved | `T::test_open_db_does_not_pause_when_nothing_holds_a_lock` | |
| `test_open_db_creates_every_projection_table:465` | reshaped | `T::test_each_table_has_ams_columns_in_order` | every table, with its columns |
| `test_open_db_creates_the_projects_table:479` | reshaped | `T::test_each_table_has_ams_columns_in_order`, `T::test_the_projects_and_meta_columns_keep_their_types` | |
| `test_projects_repo_dir_is_unique:491` | moved | `T::test_projects_repo_dir_is_unique` | |
| `test_reopening_an_existing_db_keeps_its_rows:506` | moved | `T::test_reopening_keeps_the_rows` | |
| `test_immediate_holds_the_write_lock_from_begin:526` | left | | card 03.2.1.3 |
| `test_every_project_table_has_a_not_null_project_id_first:543` | moved | `T::test_every_project_table_has_a_not_null_project_id_first` | |
| `test_a_row_without_project_id_is_refused:558` | moved | `T::test_a_row_without_project_id_is_refused` | |
| `test_claims_and_comments_are_keyed_by_project_and_key:576` | moved | `T::test_claims_and_comments_are_keyed_by_project_and_key` | |
| `test_added_columns_stay_last:598` | reshaped | `T::test_each_table_has_ams_columns_in_order[phases ends in detail]`, `[runs ends in milestone_id]` | no `_ADDED_COLUMNS` (Finding 1) |
| `test_open_db_for_reading_a_settled_db_creates_no_sidecars:610` | moved | `T::test_reading_a_settled_file_creates_no_sidecars` | |
| `test_a_new_db_is_stamped_with_the_schema_version_and_reopening_keeps_it:653` | moved | `T::test_a_new_file_is_stamped_and_reopening_keeps_the_stamp` | |
| `test_an_unstamped_db_with_the_current_tables_is_stamped_and_keeps_its_rows:661` | moved | `T::test_an_unstamped_file_with_the_current_tables_is_stamped_and_keeps_its_rows` | |
| `test_open_db_refuses_a_newer_db_and_leaves_it_untouched:683` | reshaped | `T::test_a_newer_file_is_refused_and_left_as_it_was[open_db refuses a newer file and leaves it as it was]`, `E::test_the_schema_error_names_the_file_both_versions_and_unlit` | the message is pinned whole in `E` |
| `test_open_db_for_reading_refuses_a_newer_db_and_creates_nothing:705` | reshaped | `T::test_a_newer_file_is_refused_and_left_as_it_was[open_db_for_reading refuses a newer file and creates nothing]` | |
| `test_open_db_creates_the_meta_table:715` | reshaped | `T::test_each_table_has_ams_columns_in_order`, `T::test_the_projects_and_meta_columns_keep_their_types` | |
| `test_open_db_mints_a_store_id:765` | reshaped | `T::test_open_db_mints_a_store_id_and_commits_it` | with `:921` |
| `test_store_id_is_stable_across_reopen:778` | moved | `T::test_the_store_id_is_stable_across_reopens` | |
| `test_store_id_differs_across_fresh_databases:788` | reshaped | `T::test_two_fresh_files_get_different_store_ids` | two paths, no environment |
| `test_racing_first_opens_agree_on_one_store_id:802` | moved | `T::test_racing_first_opens_agree_on_one_store_id` | `ThreadPoolExecutor` |
| `test_open_db_backfills_a_store_id_into_a_stamped_db_without_one:837` | moved | `T::test_open_db_backfills_a_store_id_into_a_stamped_file_without_one` | |
| `test_store_id_is_none_on_an_in_memory_read_projection:850` | reshaped | `T::test_reading_a_missing_file_gives_an_empty_projection_and_creates_nothing` | adds that every table is present and empty |
| `test_open_db_for_reading_reads_the_store_id_open_db_minted:858` | moved | `T::test_reading_reads_the_store_id_open_db_minted` | |
| `test_open_db_for_reading_does_not_mint_into_an_existing_db:864` | moved | `T::test_reading_a_current_file_never_mints_or_writes` | adds the refused write |
| `test_store_id_reads_the_same_with_a_tuple_row_factory:875` | moved | `T::test_store_id_reads_the_same_with_a_tuple_row_factory` | |
| `test_open_db_for_reading_mints_when_it_falls_through_to_open_db:888` | reshaped | `T::test_reading_an_unstamped_file_falls_through_to_open_db` | with `:930` |
| `test_open_db_never_changes_an_existing_store_id:906` | moved | `T::test_open_db_never_changes_an_existing_store_id` | |
| `test_the_minted_store_id_is_committed_before_open_db_returns:921` | reshaped | `T::test_open_db_mints_a_store_id_and_commits_it` | with `:765` |
| `test_open_db_for_reading_stamps_an_unstamped_db_and_reads_its_rows:930` | reshaped | `T::test_reading_an_unstamped_file_falls_through_to_open_db` | with `:888` |
| `test_legacy_dbs_and_no_am_db_refuse_and_change_nothing:979` | left | | the legacy refusal is not brought over (design l. 100-101) |
| `test_legacy_dbs_and_an_am_db_without_the_marker_refuse:998` | left | | as above |
| `test_legacy_dbs_and_an_am_db_without_a_meta_table_refuse:1010` | left | | as above |
| `test_legacy_dbs_and_the_marker_open_normally:1024` | left | | as above |
| `test_the_migrated_marker_and_the_store_id_coexist:1040` | left | | the migration marker is not brought over |
| `test_lock_files_sidecars_and_directories_under_projects_never_refuse:1058` | left | | as above |
| `test_the_refusal_is_checked_before_the_schema_version:1070` | left | | as above |
| `test_store_open_on_an_unmigrated_machine_refuses_before_any_run_directory:1078` | left | | as above |
| `test_the_refusal_check_does_not_wait_for_a_writer_holding_a_transaction:1090` | left | | as above |
| `test_migration_marker_is_none_and_creates_nothing_without_an_am_db:1113` | left | | `migration_marker` is not brought over |
| `test_migration_marker_is_none_without_a_meta_table_or_without_its_row:1118` | left | | as above |
| `test_migration_marker_reads_the_value_and_changes_nothing:1132` | left | | as above |
| `test_open_db_for_migration_creates_the_full_schema_on_an_unmigrated_machine:1142` | left | | `open_db_for_migration` is not brought over; its body is `RunsDatabase.open_db` |
| `test_open_db_for_migration_refuses_a_newer_db_and_leaves_it_untouched:1166` | left | | as above |
| `test_run_with_retry_returns_the_jobs_value_without_sleeping:1208` | left | | card 03.2.1.3 |
| `test_run_with_retry_retries_busy_then_returns:1221` | left | | card 03.2.1.3 |
| `test_run_with_retry_retries_locked_and_extended_busy_codes:1242` | left | | card 03.2.1.3 |
| `test_run_with_retry_gives_up_after_the_attempt_budget:1258` | left | | card 03.2.1.3 |
| `test_run_with_retry_stops_at_the_deadline_before_the_attempt_budget:1284` | left | | card 03.2.1.3 |
| `test_run_with_retry_clamps_the_pause_to_the_time_left:1303` | left | | card 03.2.1.3 |
| `test_run_with_retry_backoff_doubles_is_jittered_and_capped:1321` | left | | card 03.2.1.3 |
| `test_run_with_retry_reads_the_budget_at_call_time:1341` | left | | card 03.2.1.3 |
| `test_run_with_retry_does_not_retry_other_errors:1420` | left | | card 03.2.1.3 |
| `test_run_with_retry_lets_lease_lost_and_other_base_exceptions_through:1448` | left | | card 03.2.1.3 |
| `test_run_with_retry_lets_an_interrupt_during_a_pause_through:1466` | left | | card 03.2.1.3 |
| `test_run_with_retry_with_no_time_left_raises_after_one_attempt_without_sleeping:1486` | left | | card 03.2.1.3 |
| `test_run_with_retry_returns_a_falsy_value_unchanged:1506` | left | | card 03.2.1.3 |
| `test_run_with_retry_reruns_an_immediate_write_refused_by_a_real_lock:1519` | left | | card 03.2.1.3 |
| `test_open_reader_is_read_only_and_sees_committed_rows:1549` | moved | `T::test_open_reader_is_read_only_and_sees_only_committed_rows` | |
| `test_read_snapshot_leaves_no_transaction_open:1604` | left | | card 03.2.1.3 |
| `test_read_snapshot_hides_a_commit_made_after_its_first_read:1621` | left | | card 03.2.1.3 |
| `test_read_snapshot_sees_a_commit_made_before_its_first_read:1638` | left | | card 03.2.1.3 |
| `test_without_read_snapshot_a_later_statement_sees_a_concurrent_commit:1650` | left | | card 03.2.1.3 |
| `test_read_snapshot_rolls_back_and_reraises_on_error:1665` | left | | card 03.2.1.3 |
| `test_read_snapshot_refuses_an_open_transaction:1681` | left | | card 03.2.1.3 |
| `test_read_snapshot_on_the_in_memory_projection:1708` | left | | card 03.2.1.3 |
| `test_read_snapshot_on_an_immutable_connection:1720` | left | | card 03.2.1.3 |
| — | added | `E::test_the_busy_error_names_the_operation_and_the_budget` | pins Finding 6's message |
| — | added | `T::test_a_file_where_the_data_folder_must_be_raises_oserror` | |
| — | added | `T::test_events_are_append_only` | the two triggers |
| — | added | `T::test_the_event_indexes_exist` | |
| — | added | `T::test_check_constraints_refuse_unknown_values` | the five `CHECK`s |
| — | added | `T::test_reading_a_missing_file_gives_an_empty_projection_and_creates_nothing` | the schema half |
| — | added | `T::test_reading_a_current_file_never_mints_or_writes` | the refused-write half |
| — | added | `T::test_open_reader_on_a_missing_file_raises_and_creates_nothing` | |
| — | added | `T::test_reading_a_file_that_is_not_sqlite_raises_and_changes_nothing` | |
| — | added | `T::test_reading_while_a_writer_is_open_sees_its_later_commits` | `mode=ro` while sidecars exist |
| — | added | `T::test_reading_a_file_missing_a_column_falls_through_to_open_db_and_leaves_the_column_missing` | pins Finding 1 |
| — | added | `T::test_writing_into_the_empty_projection_touches_no_file` | |
| — | added | `T::test_open_reader_does_not_check_the_schema_version` | carried `am` behaviour |
````

- [ ] **Step 3: Count the table**

Run:

```bash
f=docs/project/engine-test-map/test_db.md
grep -cE '^\| `test_' $f
grep -cE '^\| `test_[^|]*\| (moved|reshaped) \|' $f
grep -cE '^\| `test_[^|]*\| left \|' $f
grep -cE '^\| — \| added \|' $f
```

Expected: `79`, `36`, `43`, `13`. If any number differs, fix the table (not the expectation) until the first three
are 79, 36, 43; use the real `added` count in the README row.

- [ ] **Step 4: Edit `test_projects.md` Finding 3**

In `docs/project/engine-test-map/test_projects.md`, replace:

```markdown
3. The tests open `runs.db` with `Migration(1, RUN_PROJECTS)` only; the real migration list of `runs.db` belongs to
   the `store/db.py` card. That card closes it.
```

with:

```markdown
3. The tests open `runs.db` with `Migration(1, RUN_PROJECTS)` only. The real schema is `RunsDatabase`'s `SCHEMA`
   (card `37cf6efa`); joining `DbProjects` to it is [test_db.md](test_db.md) Finding 4.
```

- [ ] **Step 5: Edit `test_paths.md` Finding 2**

In `docs/project/engine-test-map/test_paths.md`, replace:

```markdown
   `unlit.db` in the built app. Closed by the milestone-2 card that first opens `runs.db` (the `store/db.py` card).
```

with:

```markdown
   `unlit.db` in the built app. Closed by the milestone-2 card that first opens `runs.db` (the `store/db.py` card);
   carried to [test_db.md](test_db.md) Finding 5.
```

- [ ] **Step 6: Edit the README**

In `docs/project/engine-test-map/README.md`:

(a) In the `## Milestone 2: the files mapped` table, after the `test_projects.md` row, add:

```markdown
| [test_db.md](test_db.md) | `tests/store/test_db.py` | `37cf6efa` | 79 | 36 | 43 | 13 |
```

(b) In `### Milestone 2 findings`, replace finding 2's tail `The milestone-2 \`store/db.py\` card. [test_paths.md, Finding 2](test_paths.md#findings)`
with `Carried to test_db.md Finding 5 (item 14 below). [test_paths.md, Finding 2](test_paths.md#findings)`, and
replace item 9:

```markdown
9. The tests open `runs.db` with `RUN_PROJECTS` only. The milestone-2 `store/db.py` card.
   [test_projects.md, Finding 3](test_projects.md#findings)
```

with:

```markdown
9. The tests open `runs.db` with `RUN_PROJECTS` only; the real schema is `RunsDatabase`'s `SCHEMA`, and joining
   `DbProjects` to it is item 13 below. [test_projects.md, Finding 3](test_projects.md#findings)
```

(c) After item 9, add:

```markdown

**test_db.md**

10. `_ADDED_COLUMNS` is not brought over: a `runs.db` lacking `phases.detail` or `runs.milestone_id` would not gain
    them. Flagged for the maintainer; none if accepted. [test_db.md, Finding 1](test_db.md#findings)
11. `RunsDatabase` is given the file; `open_db` has no `root`. None, by design.
    [test_db.md, Finding 2](test_db.md#findings)
12. The WAL retry's clock and sleep are injected; the tests count pauses. None, by design.
    [test_db.md, Finding 3](test_db.md#findings)
13. No test proves `DbProjects` on a `RunsDatabase` connection. The card that brings over `store/writer.py`.
    [test_db.md, Finding 4](test_db.md#findings)
14. No `bootstrap/` code opens `runs.db` beside `unlit.db`. The first card whose application code opens the store.
    [test_db.md, Finding 5](test_db.md#findings)
15. `StoreBusyError` is raised by nothing yet; only its message is proved. Card 03.2.1.3.
    [test_db.md, Finding 6](test_db.md#findings)
16. `StoreSchemaError` takes the known version as an argument. None, by design.
    [test_db.md, Finding 7](test_db.md#findings)
```

(d) In `## Not yet brought over`, **Source files** table, row `2, \`runstore\``: replace
`` `store/{backup,checkpoints,db,events,journal,leases,outbox,queries,replay,writer}.py` `` with
`` `store/{backup,checkpoints,events,journal,leases,outbox,queries,replay,writer}.py`, the rest of `store/db.py` (`immediate`, `read_snapshot`, `is_busy`, `run_with_retry`, `iso`, `RETRY_FIRST_PAUSE`, `RETRY_PAUSE_CAP`; card 03.2.1.3) ``.
In the row `not brought over`, append `, `store/db.py`'s migration marker code (`MIGRATED_KEY`,
`MigrationRequiredError`, `migration_marker`, `_refuse_unmigrated`, `open_db_for_migration`) and `_ADDED_COLUMNS`` to
the list, before ` (design l. 100-101)`.

(e) Replace the sentence `Milestone 2 brought over \`store/projects.py\` in full and \`paths.py\` in part.` with
`Milestone 2 brought over \`store/projects.py\` in full, and \`paths.py\` and \`store/db.py\` (up to \`open_reader\`) in part.`

(f) In the **Test files** table, row `2`: replace `` `tests/store/test_{backup,checkpoints,contention,db,events,journal,leases,outbox,queries,replay,writer}.py` ``
with `` `tests/store/test_{backup,checkpoints,contention,events,journal,leases,outbox,queries,replay,writer}.py`, `tests/store/test_db.py` (in part, card 03.2.1.3) ``.

- [ ] **Step 7: Check the docs render and the gates stay green**

Run: `grep -n "test_db" docs/project/engine-test-map/README.md`
Expected: the table row, the `**test_db.md**` findings block, the "in part, card 03.2.1.3" test row.

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass.

- [ ] **Step 8: Commit**

```bash
git add docs/project/engine-test-map/
git commit -m "Engine test map: test_db (37cf6efa)"
```

---

## Self-review (done while planning)

- **Spec coverage.** B1 → Task 2 Steps 3-4; B2 `enable_wal` → Task 2 Step 5, URIs → Task 4 Step 3; B3 → Task 1; B4
  `open_db` → Tasks 2-3, `store_id` → Task 3, `open_db_for_reading`/`open_reader` → Task 4. T1.1-T1.2 → Task 1;
  T2.1-T2.19 → Task 2; T2.20-T2.29 (T2.22's `open_db` row) → Task 3; T2.22's reading row, T2.30-T2.36 → Task 4. The
  test map, `test_projects.md`, `test_paths.md`, README → Task 5. *Error paths*: newer file (T2.22), not SQLite
  (T2.6 + Review Focus 1), lock to 30 s (T2.5), folder is a file (T2.9), `open_reader` missing (T2.36), read-only
  writes (T2.33, T2.35, Review Focus 2), events append-only (T2.17), constraints (T2.12, T2.15, T2.16, T2.19).
- **Deviations from the spec, on purpose.** The spec's task 1 also held the table models; they move to Task 2 so no
  file lands with no test reaching it (`--strict` reports untested files as `weak`). `_write_current` gains a
  `repo_dirs` argument and names its id argument `existing_id` (it would shadow `store_id`). `_hold_reserved`'s lock
  is released by closing the holder (close rolls back). Five Review Focus tests are added, so `Added` is 13, not 8.
- **Type consistency.** `RunsDatabase(path, ids, monotonic, sleep)`, `open_db`, `open_db_for_reading`,
  `open_reader`, `RunsDatabase.store_id(connection)`, `enable_wal(connection, deadline_seconds, monotonic, sleep)`,
  `read_only_uri(location)`, `live_reader_uri(location)`, `StoreSchemaError(path, found, known)`,
  `StoreBusyError(operation, attempts, elapsed)` are used with these exact signatures in every task.

<!-- task-pipeline: validated -->
