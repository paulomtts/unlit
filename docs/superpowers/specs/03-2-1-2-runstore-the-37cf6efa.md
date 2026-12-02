# 03.2.1.2 runstore: the database, its schema and opening it — spec

Card `37cf6efa`, milestone 2 (`runstore`) of phase 03, the second subtask of story S1 (`d80db40e`). Built on
`c747dea` (card `182836c9`, 03.2.1.1). Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`
(cited as *design*, by line). Source: `am` at `74cc2a0`, the read-only checkout `/home/mtts/Code/agent-manager-pin`
(cited as `am:<path>:<line>`, paths under `src/agent_manager/` and `tests/`). Never edited, imported or installed.

## Intent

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

### Why not the existing `SqliteClient`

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

## Inherited constraints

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

## Placement (verified with `uv run xarch where`)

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

## Behaviour

### B1. The table models, `unlit/infra/sql/tables/`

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

### B2. `unlit/infra/sql/opening.py`

| Name | Behaviour |
|---|---|
| `enable_wal(connection, deadline_seconds: float, monotonic: Callable[[], float], sleep: Callable[[float], None]) -> None` | Runs `PRAGMA journal_mode=WAL`. On `sqlite3.OperationalError` whose text contains `database is locked`, pauses and tries again: the first pause is `0.05`, each later one doubles, capped at `0.5`, and each is clamped to the time left (`deadline - monotonic()`), where `deadline = monotonic() + deadline_seconds` is read once before the first attempt. When no time is left, the last error is re-raised unchanged, with no further pause. Any other error (another `OperationalError` message, a `DatabaseError`) is raised on the first attempt, with no pause. Uncontended, the pragma runs once and `sleep` is never called. (`am:307-331`) |
| `read_only_uri(location: Path) -> str` | `f"{location.absolute().as_uri()}?immutable=1"` when neither `<name>-wal` nor `<name>-shm` exists beside `location`, else `...?mode=ro`. (`am:363-373`) |
| `live_reader_uri(location: Path) -> str` | `f"{location.absolute().as_uri()}?mode=ro"`. (`am:603`) |

The pause constants are private to the file. The docstrings state these contracts.

### B3. `unlit/modules/runstore/domain/errors.py`

| Name | Behaviour |
|---|---|
| `RETRY_ATTEMPTS = 5`, `RETRY_DEADLINE_SECONDS = 10.0` | the retry budget named in `StoreBusyError`'s message (`am:225-231`); card 03.2.1.3's `run_with_retry` uses them |
| `StoreSchemaError(path: Path, found: int, known: int)`, a `RuntimeError` | message `f"{path} has schema version {found}, but this unlit only knows schema version {known}: this unlit is older than the database. Upgrade unlit; nothing has been changed"`; attributes `path`, `found`. `known` is a new argument because `SCHEMA_VERSION` lives in the adapter, which `domain/` may not import; the adapter always passes its `SCHEMA_VERSION`, so the text is `am`'s with `am` → `unlit` |
| `StoreBusyError(operation: str, attempts: int, elapsed: float)`, a `RuntimeError` | message `f"{operation}: the database stayed busy or locked through {attempts} attempt(s) over {elapsed:.1f} s (retry budget: {RETRY_ATTEMPTS} attempts within {RETRY_DEADLINE_SECONDS:g} s)"`; attributes `operation`, `attempts`, `elapsed`. Nothing raises it in this card (card 03.2.1.3 does) |

### B4. `RunsDatabase`, `unlit/modules/runstore/adapters/runs_database.py`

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

### Error paths, in one place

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

## Tests

All new tests are **unit tier** (`xarch where`): real SQLite files under `tmp_path`, as
`tests/modules/runstore/adapters/test_db_projects.py` does. No test calls `.resolve()` or `.absolute()`, reads the
environment, imports a private name, or asserts wall-clock time: the WAL tests inject a fake clock whose `sleep`
records the pause and advances its `monotonic`. Rows sharing a shape are one parametrized table, each row a
`pytest.param(..., id="<outcome>")`. Loops, `try` and thread plumbing live in module-level helpers, not in test
bodies. Threads are driven with `concurrent.futures.ThreadPoolExecutor`.

### T1. `tests/modules/runstore/domain/test_errors.py`

1. `test_the_schema_error_names_the_file_both_versions_and_unlit`: `StoreSchemaError(Path("/d/runs.db"), 2, 1)`:
   `str()` equals the full message of B3; `.path`, `.found`; `isinstance(..., RuntimeError)` (`am:683`, message half).
2. `test_the_busy_error_names_the_operation_and_the_budget`: `StoreBusyError("insert", 5, 10.24)`: `str()` ==
   `"insert: the database stayed busy or locked through 5 attempt(s) over 10.2 s (retry budget: 5 attempts within
   10 s)"`; attributes; a `RuntimeError` (added).

### T2. `tests/modules/runstore/adapters/test_runs_database.py`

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

### Existing tests, unchanged

`tests/modules/runstore/adapters/test_db_projects.py` keeps building its client with `Migration(1, RUN_PROJECTS)`;
the `IF NOT EXISTS` change keeps it green.

## The test map: `docs/project/engine-test-map/test_db.md` (79 rows)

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

### Findings to record in `test_db.md`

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

### Other map edits

- `test_projects.md` Finding 3: replace "That card closes it" with: the real schema is `RunsDatabase`'s `SCHEMA`
  (card `37cf6efa`); joining `DbProjects` to it is `test_db.md` Finding 4.
- `test_paths.md` Finding 2: append "carried to `test_db.md` Finding 5".
- `README.md`, `## Milestone 2: the files mapped`: add the row `[test_db.md](test_db.md) | tests/store/test_db.py |
  37cf6efa | 79 | <mapped> | <left> | <added>`, and the findings of `test_db.md` to its findings list in the same
  style (continuing the numbering after 9). In `## Not yet brought over`, say `store/db.py` is brought over in
  part (up to `open_reader`; `immediate`, `read_snapshot`, `is_busy`, `run_with_retry`, `iso` remain, and the
  migration marker code is not brought over), and keep `tests/store/test_db.py` in the test table's waiting list, marked "in part, card 03.2.1.3".

## Hand-off to the planner

Suggested tasks, each ending with all three gates green; run `uv run xarch where` on each new path first:

1. The table models (B1, `RUN_PROJECTS` to `IF NOT EXISTS`) and the domain errors (B3) with T1.
2. `opening.py` (B2) and `RunsDatabase.open_db` with `SCHEMA` and `store_id` (B4), with T2.1-T2.29.
3. `open_db_for_reading` and `open_reader` (B4), with T2.30-T2.36.
4. `test_db.md`, the edits to `test_projects.md`, `test_paths.md` and the README.

Docstrings state contracts only; no `#` comments; lines within 140 characters. Check `xarch check --strict` after
task 1: a domain file or infra file that no test reaches is reported as `weak`.

### Review focus candidates

1. A newer `runs.db` must stay byte-for-byte as it was, with no sidecars, through both openers (T2.22).
2. `open_db_for_reading` on a missing file must not create the data folder (T2.30): `unlit status` on a fresh
   machine relies on it.
3. Four first opens racing on a missing file end with one store id and no error (T2.26).
4. A lock held before WAL is waited out, and the wait ends at 30 s with the lock error, not another one (T2.4, T2.5).
5. `open_reader` never sees another connection's open transaction and refuses writes (T2.35).

## Out of scope

- `immediate`, `read_snapshot`, `is_busy`, `run_with_retry`, `iso`, `RETRY_FIRST_PAUSE`, `RETRY_PAUSE_CAP`, their
  tests and `tests/store/test_contention.py`: card 03.2.1.3 (`36516290`), which replaces this card's `card
  03.2.1.3` rows in `test_db.md`.
- The migration marker, `MigrationRequiredError`, `migration_marker`, `_refuse_unmigrated`,
  `open_db_for_migration`, `migrate`, `store/legacy.py`, `export` (not brought over).
- The writer thread, events, leases, checkpoints, control requests, backups, the read commands: later cards.
- Any port, any `bootstrap/` wiring, any change to `SqliteClient`, `DbProjects`, the profile, `tests/scenario/`,
  `tests/architecture/test_rules.py`, or the `am` checkout.

## Calls flagged for the maintainer

1. **`runs.db` gets its own opener, not `SqliteClient`.** Extending the shared client would change `unlit.db`'s
   behaviour (newer-schema refusal, timeouts, threads); not extending it means `runs.db` is opened exactly as
   `am.db` was. The cost: two SQLite openers in the repository, and `DbProjects` (03.2.1.1) still typed on
   `SqliteClient` until the writer card joins them (Finding 4).
2. **`_ADDED_COLUMNS` is dropped** (Finding 1): a column-adding path with nothing to add. If the maintainer wants it
   kept for future added columns, it comes back as infra code with a test that builds an older table.
3. **`StoreSchemaError` gains a `known` argument** (Finding 7): layout, not behaviour.
4. **`RETRY_ATTEMPTS` and `RETRY_DEADLINE_SECONDS` live in `domain/errors.py`**, beside the error whose message
   names them; card 03.2.1.3 may move them with `run_with_retry` if the profile says otherwise.
