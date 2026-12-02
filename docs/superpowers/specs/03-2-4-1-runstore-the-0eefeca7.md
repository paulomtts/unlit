# 03.2.4.1 runstore: the writer thread, its jobs and the fence — spec

Card `0eefeca7`, milestone 2 (`runstore`) of phase 03, the first subtask of story S4 (`723935b0`). Built on story S2
(`86b34d2b`, done; head `2b2f1d0`). Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`
(cited as *design*, by line). Source: `am` at `74cc2a0`, the read-only checkout `/home/mtts/Code/agent-manager-pin`
(cited as `am:<path>:<line>`, paths under `src/agent_manager/` and `tests/`). Never edited, imported or installed.

Sibling cards of S4, named in `left` rows: **03.2.4.2** (`fcd8d458`, `record_run` … `record_attempt`,
`am:store/writer.py:506-748`), **03.2.4.3** (`8842d47a`, checkpoints and comments through the writer, `:764-940`),
**03.2.4.4** (`ec1565e2`, the lease methods and `control.py`, `:942-1160`). Story S5's first card, **03.2.5.1**
(`599ac420`, `load_run`, `rebuild_from_events`, `replay_events`, `:749-763`, `:1163-1250`), closes both map files this
card creates.

## Intent

The core of `am:store/writer.py` comes over: one adapter, `DbRunStore`, that runs every write to `runs.db` as a job on
one writer thread draining a FIFO queue, each job in a `BEGIN IMMEDIATE` transaction re-run while SQLite is busy,
under the lease fence; jobs that may batch and wait together share one transaction, each in its own savepoint; reads
run on a separate read-only connection on the calling thread; a process forked while a store is open gets an inert
copy. What `am` does, `DbRunStore` does; only the layout changes, and every layout change is listed under *Calls
flagged for the maintainer*.

Brought over, with their `am` lines: `_CLOSED`, `_FORKED` (`:53-62`), `_Job` (`:64-89`), `Store.__init__` (`:134-152`),
`Store.open` (`:154-174`), `project_id`, `run_id`, `read_connection` (`:176-199`), `close` (`:201-226`),
`_inherit_across_fork` (`:228-245`), `_submit` (`:247-290`), `_drain` (`:292-321`), `_run_alone` (`:323-334`),
`_run_batch` (`:336-358`), `_transact` (`:360-367`), `_transact_batch` (`:369-399`), `_check_fence` (`:401-408`),
`_read`, `_open_reader` (`:410-430`), `bind_lease` (`:1048-1053`, see Call 3), `_STORES`, `_after_fork_in_child` and
the `os.register_at_fork` line (`:1247-1257`).

Not brought over by this card although inside `:35-505`: `_text` (`:35`, used only by `record_subtask` and
`record_attempt`: card 03.2.4.2), `_log` (`:39`, used only by `take_lease`: card 03.2.4.4), `_node_lines` (`:42-49`,
used only by `rebuild_from_events` and `replay_events`: card 03.2.5.1), `_insert_event` and `_record` (`:441-504`,
whose first callers are the `record_*` methods: card 03.2.4.2), `_main_file` (`:92-94`; Call 5), the `connection`
property (`:186-188`; Call 4). Each would be code no caller reaches, which `xarch check --strict` lists.

The card creates `docs/project/engine-test-map/test_writer.md` (85 rows, `am:tests/store/test_writer.py`) and
`docs/project/engine-test-map/test_store.md` (234 rows, `am:tests/test_store.py`), and updates the findings that S1 and
S2 left for "the card that brings over `store/writer.py`" in `test_db.md`, `test_leases.md`, `test_events.md`,
`test_contention.md`, `test_checkpoints.md`, `test_outbox.md` and `README.md` of that folder.

## Inherited constraints

| Constraint | Source |
|---|---|
| `runstore` takes `store/*` except `legacy`; the single writer thread, the lease fence and savepoint batching are carried as they are | design §6 l. 144; anti-goal design l. 47-48 |
| The writer thread lands in milestone 2 | design §7 l. 172 |
| Code that touches the outside goes to `adapters/`; pure code to `domain/` or `application/logic/` | design §6 l. 138-140; card |
| A move may change layout, never behaviour | design §6 l. 161-162; card |
| The engine speaks as `unlit` where a person or an agent sees the name: the writer thread's name `am-store-writer-<run_id>` becomes `unlit-store-writer-<run_id>`. No other word changes: `_CLOSED`, `_FORKED` and both `RuntimeError` messages keep `am`'s text, `Store` included | design §5 l. 112-116; card |
| A port lands only in the card whose own code first uses it: no application code uses `DbRunStore` here, so no port is added | card |
| `pydantic`, `pygents`, `grafo` are not used | design §6 l. 152-154; card |
| No `#` comments; contract-only docstrings; every guard on; the profile not loosened | card |
| Tests reshaped into this repository's tiers and shapes; no private names; nothing skipped or xfailed; no wall-clock assertion (a wait bounded by a timeout that only expires on failure is allowed, as `tests/soak/runstore/test_contention.py`'s `WAIT`) | design §7 l. 177-181; card |
| Soak tests are opt-in, outside `uv run pytest -q` | design §7 l. 201-204; `test_contention.md` Finding 2 |
| The test map: every `am` test of both files, against the `unlit` test that proves the same thing or `left` with the reason; rows of a sibling card's code are `left` with the text `card 03.2.x.y`; an unproved behaviour is a finding | design §7 l. 186-191; card |
| `tests/scenario/` is frozen | design §7 l. 192; card |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, green at the end of this card | card |

## Placement (verified with `uv run xarch where`)

| What | Goes to | Why |
|---|---|---|
| `DbRunStore` and its private `_Job`, `_CLOSED`, `_FORKED`, `_STORES`, `_after_fork_in_child`, the `os.register_at_fork` call | `unlit/modules/runstore/adapters/db_run_store.py` (new) | threads and SQLite: an adapter, which must import an `infra/` client (`SqliteClient`, `immediate`, `is_busy`); named `<System><PortName>` after the port the first application user will add (`RunStore`) |
| its unit tests | `tests/modules/runstore/adapters/test_db_run_store.py` (new, unit tier) | real SQLite files under `tmp_path` and in-process threads, as `test_db_leases.py` and `test_runs_database.py` already do in this tier |
| the forked-child test | `tests/soak/runstore/test_db_run_store_fork.py` (new, soak tier) | a real child process; `am` kept it opt-in (`e2e_fake`), and the soak tier is this repository's opt-in tier that may touch child processes |

Nothing goes to `domain/`, `application/`, `contract/`, `kernel/`, `infra/` or `bootstrap/`. `LeaseLostError` and
`StoreBusyError` already live in `domain/errors.py`; `RunsDatabase`, `BusyRetry`, `DbLeases`, `DbProjects`,
`SqliteClient` and `immediate` are used as they are and not changed.

## Behaviour

### B1. The surface of `DbRunStore`

```python
class DbRunStore:
    def __init__(self, client: SqliteClient, database: RunsDatabase, run_id: str, project_id: int,
                 retry: BusyRetry | None = None) -> None: ...
    @classmethod
    def open(cls, client: SqliteClient, database: RunsDatabase, files: LocalFiles, repo_dir: Path, run_id: str,
             now: datetime, retry: BusyRetry | None = None) -> "DbRunStore": ...
    @property
    def project_id(self) -> int: ...
    @property
    def run_id(self) -> str: ...
    @property
    def read_connection(self) -> sqlite3.Connection: ...
    @property
    def waiting(self) -> int: ...
    def submit[T](self, body: Callable[[sqlite3.Connection], T], *, operation: str, fenced: bool = False,
                  after_commit: Callable[[], object] | None = None, coalesce: bool = False) -> T: ...
    def read[T](self, query: Callable[[sqlite3.Connection], T]) -> T: ...
    def bind_lease(self, token: str | None) -> None: ...
    def close(self) -> None: ...
    def inherit_across_fork(self) -> None: ...
```

`client` and `database` name the same `runs.db`; the store owns `client` (nothing else uses it). `retry` defaults to
`BusyRetry()`, the production budget. The class docstring carries `am`'s (`:107-132`) without its design tags
("pygents spec §6", "exactly-once 1.1", "live control C1/C2", "multi-process X4/X5", "board-comments B6", "card
1.2.7") and without the sentences about methods later cards bring (the `record_*` and lease writes), keeping: every
write is one job on the single writer thread, in submission order, in a `BEGIN IMMEDIATE` transaction re-run while
SQLite is busy; batchable jobs waiting together share one transaction, each in a savepoint of its own; once a token is
bound, every fenced job first checks inside its transaction that the token still holds the lease; reads run on the
calling thread on a separate read-only connection, see only committed rows and never wait for a write; a store
inherited by a forked child is inert. Every instance is added to `_STORES` when constructed.

### B2. `open` (`am:154-174`)

1. `database.open_db()`, and that connection is closed at once: the file and its folder are created, `SCHEMA`
   applied, the file stamped, a store id minted, WAL on, as `RunsDatabase` promises. A `StoreSchemaError` (a newer
   file) propagates before anything else, the file's bytes unchanged.
2. Inside `with client.connect() as connection:` on the calling thread, `DbProjects(client, files).register(repo_dir,
   now)` gives the project id, then `connection.commit()`. Spellings of one folder (a symlink) share one row.
3. Whatever happened in 2, the calling thread's connection of `client` is closed (`client.close()`), so `open` leaves
   no connection open; any error is re-raised unchanged.
4. Returns `cls(client, database, run_id, project_id, retry)`.

`now` is the row's `created_at` (injected; `am` read `datetime.now` here). Nothing is created beside `runs.db` but
its `-wal`/`-shm` files: no `runs/` folder, no run folder, no journal file.

### B3. Identity

`project_id` and `run_id` return what the constructor got; neither has a setter (assigning raises `AttributeError`).

### B4. `submit` (`am:247-290`)

- Called on the writer thread itself: `RuntimeError(f"{operation}: a Store write was submitted from inside a job on
  the writer thread, which would wait on itself forever")`, nothing enqueued.
- Under the state lock: closed → `sqlite3.ProgrammingError(_FORKED if forked else _CLOSED)`; else, the first call
  starts the writer, a daemon `threading.Thread` named `f"unlit-store-writer-{run_id}"`, then the job is enqueued.
- Blocks until the job's future is set; returns the body's value, or raises whatever the body, the retry or
  `after_commit` raised, as the same object.
- `_Job` as `am:64-89`: `body`, `operation`, `fenced`, `after_commit`, `coalesce`, `future`; `batches` is `coalesce and
  after_commit is None`.

### B5. The writer thread (`am:292-399`)

- `_drain` as `am:292-321`, the held-over logic unchanged: a job that batches takes along every batching job already
  waiting directly behind it; the first non-batching job, or the `None` that `close` enqueues, is held over and taken
  next; `None` ends the loop only after the batch before it. A batch of one runs alone. Every outcome, any
  `BaseException` included, goes to that job's caller; the loop always moves on.
- When the loop ends, the writer thread closes its own connection (`client.close()` on the writer thread), in a
  `finally`.
- **The writing connection** is `client`'s connection of the writer thread. Each attempt runs
  `with client.connect() as connection, immediate(connection):`, so a body that calls a runstore `Db*` adapter over
  the same `client` joins the job's transaction. The first time the writer thread connects it sets
  `PRAGMA busy_timeout` to `BUSY_TIMEOUT_SECONDS * 1000` (30 000 ms), the wait `am`'s writing connection had
  (`RunsDatabase.open_db` opens with `timeout=BUSY_TIMEOUT_SECONDS`; `SqliteClient` alone gives 10 s).
- `_run_alone`: `retry.run(lambda: self._transact(job), operation=job.operation)`, then `after_commit` (on the writer
  thread, after the commit, before the next job; neither retried nor rolled back). A raise from the retry or from
  `after_commit` becomes the job's exception; a body that raised never reaches `after_commit`.
- `_transact`: `BEGIN IMMEDIATE`, the fence, the body, `COMMIT`; any raise rolls the whole transaction back.
- `_run_batch`: one `retry.run` over `_transact_batch`, `operation` the batch's distinct operations in order joined
  with `+`. No caller hears back before the commit. If the retry gives up, or anything outside every job's savepoint
  raises, every caller gets that same exception object and nothing of the batch is committed. Otherwise each caller
  gets its own job's value or exception from the final attempt.
- `_transact_batch`: inside one `immediate`, job `n` runs in `SAVEPOINT job_<n>`: fence, body. A
  `sqlite3.OperationalError` that `is_busy` escapes (the whole transaction rolls back and the retry re-runs the batch
  from its first job). Any other raise, `BaseException`s included, is `ROLLBACK TO job_<n>`, `RELEASE job_<n>`, and
  becomes that job's outcome; the other jobs' writes stand. Success is `RELEASE job_<n>`.

### B6. The fence (`am:401-408`, `:1048-1053`)

`bind_lease(token)` sets the token every later fenced job reads when it runs; `None` stops fencing. In an attempt, if
the job is `fenced` and a token is bound, `DbLeases(client).read_lease(run_id)` is read **on the job's connection,
inside its transaction** (in a batch, inside its savepoint, so it sees earlier batch jobs' uncommitted writes); a
missing row, or a row whose token differs, raises `LeaseLostError(run_id, row)` before the body runs. Unfenced jobs and
an unbound store are never fenced. `LeaseLostError` is a `BaseException`: `BusyRetry` lets it through, and the job's
caller gets it unchanged.

### B7. Reads (`am:190-199`, `:410-430`)

- `read_connection`: under the reader lock; closed → `ProgrammingError(_FORKED if forked else _CLOSED)`; else the
  connection `database.open_reader()` returned the first time (read-only, `sqlite3.Row`, usable from any thread),
  the same object on every later call. Writes on it raise `sqlite3.OperationalError` (`readonly`).
- `read(query)`: `query(read_connection)` under the reader lock, on the calling thread. No write takes that lock, so a
  read never waits for a job, and it sees only committed rows.
- `waiting`: the number of jobs enqueued and not yet taken by the writer (`SimpleQueue.qsize()`), the `None` of a
  pending `close` included. Read-only, takes no lock.

### B8. `close` (`am:201-226`)

On the writer thread: `RuntimeError("close() was called from inside a job on the writer thread, which would wait on
itself forever")`, the store left open. Otherwise, under the state lock, a closed store returns at once (a second
call, or an inherited one); else it is marked closed and, if the writer was started, `None` is enqueued. Outside the
lock, the writer is joined (every job enqueued before the `None`, a queued batch included, finishes first), then the
reader, if opened, is closed under the reader lock. The writing connection was closed by the writer thread (B5).
Afterwards `submit`, `read` and `read_connection` raise `ProgrammingError("Cannot operate on a closed database.")`
and no writer thread is started. A write racing `close` either lands or raises that `ProgrammingError`.

### B9. Fork (`am:228-245`, `:1247-1257`)

- `inherit_across_fork()`: a closed store is left as it is. Otherwise the queue, the writer handle and both locks are
  replaced, and the store becomes closed and forked: `submit`, `read` and `read_connection` raise
  `ProgrammingError(_FORKED)` (`"this Store was inherited across a fork; the child process must open a Store of its
  own"`), and `close` returns at once touching neither connection (they are the parent's).
- `_STORES` is a module-level `weakref.WeakSet` holding every constructed store weakly (a store is collected once
  nothing else holds it); `_after_fork_in_child` calls `inherit_across_fork()` on each; the module calls
  `os.register_at_fork(after_in_child=_after_fork_in_child)` once, at import.

### Error paths, in one place

| Condition | Outcome |
|---|---|
| `open` on a file whose `user_version` is newer | `StoreSchemaError`; no project row; file unchanged |
| `submit` or `close` from inside a job | `RuntimeError`, the store still serves |
| `submit`, `read`, `read_connection` after `close` | `ProgrammingError("Cannot operate on a closed database.")` |
| the same on an inherited store | `ProgrammingError(_FORKED)` |
| a body raises (anything, `BaseException`s included) | its transaction (or savepoint) rolled back, the same object raised to its caller, the writer serves on |
| busy (`is_busy`) | the attempt (or the whole batch) re-run from `BEGIN`; past the budget `StoreBusyError` from the last busy error, nothing committed, the writer serves on |
| a non-busy `OperationalError`, `IntegrityError` | not retried: one call |
| a fenced job of a bound store whose lease row is gone or carries another token | `LeaseLostError(run_id, row)`, nothing of that job written |
| `after_commit` raises | the commit stands; the caller gets the exception |
| a raise outside every savepoint of a batch | every caller of the batch gets the same object; nothing committed |

## Tests

### Shape

`S` = `tests/modules/runstore/adapters/test_db_run_store.py` (unit), `K` = `tests/soak/runstore/test_db_run_store_fork.py`
(soak). No test imports a private name, reads the environment, monkeypatches a module attribute, or asserts elapsed
time. Rows sharing a shape are one parametrized test with `pytest.param(..., id=...)`. `am`'s `#` comments in tests
(`# Review Focus 1.`, `# the gate's, then the batch's`, …) are dropped; their substance goes into names, ids or map
notes.

Local helpers of `S` (and, copied, of `K`; if `no-duplicates` flags the copies, follow its `fix:` line):

- `RUN_A, RUN_B = "run-2026-10-07-01", "run-2026-10-07-02"`; `NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)`;
  `TIMEOUT = 5.0` (docstring: bounds a wait on another thread; it only expires on failure).
- `_parts(tmp_path) -> tuple[SqliteClient, RunsDatabase]` on `tmp_path / "data" / "runs.db"`:
  `SqliteClient(path, (Migration(SCHEMA_VERSION, SCHEMA),))`, `RunsDatabase(path, RandomIds())`.
- `_store(tmp_path, run_id=RUN_A, retry=None) -> DbRunStore`: `tmp_path / "repo"` made, then `DbRunStore.open(client,
  database, LocalFiles(), repo, run_id, NOW, retry)`. Each test closes its stores in `finally`.
- `_observer(tmp_path) -> SqliteClient`: a second client on the file; observations run in `with observer.connect()`.
- `_retry(pauses: list[float]) -> BusyRetry`: `BusyRetry(monotonic=lambda: 0.0, sleep=pauses.append, rng=lambda:
  0.0)`, so the attempt budget (`RETRY_ATTEMPTS`) decides and nothing sleeps.
- `_busy() -> sqlite3.OperationalError`: `"database is locked"` with `sqlite_errorcode = sqlite3.SQLITE_BUSY`.
- `_insert_meta(connection, key)`, `_meta_keys(connection, prefix) -> list[str]` (in `rowid` order), `_inserting(key)`
  (a body that inserts `key` and returns it), as `am:test_writer.py:369-383`, `:1268-1276`.
- `_writer_threads(run_id) -> list[threading.Thread]`: `threading.enumerate()` filtered by the name
  `f"unlit-store-writer-{run_id}"`.
- `_Caller`, `_Gate`, `_wait_enqueued(store, count)`, `_enqueue_in_order(store, calls)`, `_coalesced(store, body,
  operation="batch")`, `_wait_all(callers)` as `am:test_writer.py:385-438`, `:1278-1298`, with `store.submit` for
  `st._submit` and `store.waiting` for `st._jobs.qsize()`. `_wait_enqueued` polls until `store.waiting >= count`,
  bounded by `TIMEOUT`.
- `_traced(store) -> list[str]`: `store.submit(lambda connection: connection.set_trace_callback(statements.append),
  operation="trace")`, so the list collects every later statement of the writing connection; `_begins` counts
  `"BEGIN IMMEDIATE"`, `_savepoints` statements starting with `SAVEPOINT`.
- `_seed_lease(observer, run_id, token, project_id)`: one committed `run_leases` row, as `test_db_leases.py`'s
  `_seed_lease`; `_steal(observer, run_id, token=None)`: deletes the row (`None`) or sets its token, committed.

### S: identity and `open`

1. `test_open_registers_the_project_once_per_repo` (`am:211` reshaped): two stores of one repo, `RUN_A` and `RUN_B`,
   share `project_id`; the observer sees one `projects` row, `repo_dir == str(LocalFiles().real_path(repo))`;
   `RunsDatabase.store_id(connection)` is a 32-character hex string and `PRAGMA user_version` is `SCHEMA_VERSION`
   (closes `test_db.md` Finding 4).
2. `test_open_through_a_symlink_is_the_same_project` (`am:231` reshaped): count of `projects` rows is 1.
3. `test_project_id_and_run_id_are_set_by_the_constructor_and_read_only` (`am:248` moved): `DbRunStore(client,
   database, RUN_A, 7)`; assigning either property raises `AttributeError`.
4. `test_open_creates_nothing_but_the_database` (`am:968` reshaped): after `open`, the data folder holds only names
   starting with `runs.db`; no `runs` folder exists.
5. `test_open_refuses_a_newer_database_and_registers_nothing` (added): a file stamped `SCHEMA_VERSION + 1` →
   `StoreSchemaError`; the file's bytes are unchanged.

### S: the writer thread and its jobs

6. `test_every_job_runs_on_the_one_writer_thread` (`am:440` reshaped): two callers; one thread, neither caller's nor
   the test's, named `unlit-store-writer-run-2026-10-07-01`.
7. `test_no_writer_thread_exists_until_the_first_write` (`am:897` reshaped): a `read` starts none; one `submit` starts
   exactly one, alive.
8. `test_jobs_run_in_the_order_they_were_submitted` (`am:458` reshaped).
9. `test_waiting_counts_the_jobs_queued_behind_the_running_one` (added): under a gate, two callers → `waiting == 2`;
   after release and both done, `0`.
10. `test_a_failing_job_fails_only_its_own_caller` (`am:482` moved).
11. `test_a_base_exception_from_a_job_reaches_its_caller_unchanged`, rows `lease-lost`, `keyboard-interrupt`
    (`am:516` moved).
12. `test_a_busy_job_is_rolled_back_and_re_run_from_its_start` (`am:532` reshaped): `_retry`; attempts `[1, 2]`,
    value `"attempt 2"`, keys `["busy-2"]`, one pause.
13. `test_a_job_busy_past_the_budget_raises_store_busy_error` (`am:555` reshaped): `operation == "always_busy"`,
    `attempts == RETRY_ATTEMPTS`, `__cause__` an `OperationalError`, the body called `RETRY_ATTEMPTS` times, nothing
    committed, the next job returns.
14. `test_an_integrity_error_is_not_retried` (`am:585` reshaped).
15. `test_a_submit_from_inside_a_job_raises_instead_of_deadlocking` (`am:603` reshaped): `RuntimeError` whose text
    starts `"inner: "` and contains `"writer thread"`.
16. `test_concurrent_submits_all_land` (added; the writer half of `am:1929`): four threads behind a
    `threading.Barrier`, ten submits each of distinct keys; no error, 40 keys.
17. `test_the_writer_waits_as_long_for_a_lock_as_runs_database` (added; Call 4): a job returns `PRAGMA
    busy_timeout` → `30000`.
18. `test_after_commit_runs_on_the_writer_thread_before_the_next_job` (`am:924` reshaped): lease `t1` seeded; under a
    gate, in order: a job whose `after_commit` records its thread's name and calls `store.bind_lease("t1")`; a job
    deleting the lease row; a fenced job inserting `"fenced"`. The third raises `LeaseLostError` with `holder is
    None`; the recorded name is the writer's; `"fenced"` is absent.
19. `test_an_after_commit_failure_reaches_the_caller_and_keeps_the_commit` (`am:1985` reshaped): `OSError("after
    failed")` raised by `after_commit` is the caller's, the observer sees the body's key, the next job returns.
20. `test_after_commit_does_not_run_when_the_body_fails` (added).

### S: close

21. `test_close_without_a_write_and_twice_is_safe` (`am:618` reshaped): no writer thread; `submit` then raises
    `ProgrammingError` matching `closed database`.
22. `test_close_lets_already_submitted_jobs_finish` (`am:628` reshaped): observer sees `"queued"`; no writer thread.
23. `test_close_from_inside_a_job_raises` (`am:659` reshaped).
24. `test_a_write_racing_close_either_lands_or_raises_programming_error` (`am:671` reshaped).
25. `test_close_stops_the_writer_and_closes_both_connections` (`am:817`, `test_store.py:2105` reshaped): the writing
    connection is the value of `store.submit(lambda connection: connection, operation="grab")`; after `close` the
    writer thread is not alive, `writing.total_changes` and `reader.execute("SELECT 1")` each raise `ProgrammingError`
    matching `closed database` (the writer thread closed its own connection before it ended).
26. `test_a_write_or_a_read_after_close_raises_programming_error`, rows `submit`, `read`, `read-connection`
    (`am:840` reshaped): the message is exactly `"Cannot operate on a closed database."`; no writer thread.
27. `test_a_write_from_another_thread_after_close_starts_no_writer` (`test_store.py:2180` reshaped).

### S: reads

28. `test_a_read_does_not_wait_for_a_running_write` (`am:709` reshaped): a job inserts `"held"` and waits; a caller
    thread's `store.read(...)` of the keys returns `[]` while it waits; after release, `["held"]`.
29. `test_a_read_sees_the_callers_own_completed_write` (`am:758` reshaped).
30. `test_the_read_connection_is_a_kept_read_only_connection_on_the_same_file` (`am:775` reshaped): the same object
    twice; not the writing connection; `PRAGMA database_list`'s main file equals the writer's (read inside a job) and
    is not `""`; an insert raises `OperationalError` matching `readonly`; `row_factory is sqlite3.Row`.
31. `test_a_read_does_not_use_the_writer`, rows `read`, `read-connection` (`am:806`'s `read` half): under a gate a
    caller's `SELECT 1` returns `1`.

### S: batching

32. `test_coalesced_jobs_queued_together_commit_in_one_transaction` (`am:1301` reshaped): begins 2, savepoints 3.
33. `test_no_caller_in_a_batch_returns_before_the_commit` (`am:1322` reshaped): the observation before the commit is
    `store.read`.
34. `test_a_job_that_cannot_batch_runs_alone_in_queue_order` (`am:1356` reshaped): begins 4.
35. `test_a_coalesced_job_with_after_commit_runs_alone` (`am:1381` reshaped): begins 3.
36. `test_close_finishes_a_queued_batch_then_stops` (`am:1420` reshaped).
37. `test_a_batch_busy_past_the_budget_fails_every_caller` (`am:1450` reshaped): one error object for both callers,
    `operation == "op_a+op_b"`.
38. `test_a_failure_outside_every_savepoint_fails_the_whole_batch` (`am:1484` reshaped): job B's body inserts its key
    and executes `ROLLBACK`, so `RELEASE job_1` fails outside every savepoint: both callers get the same
    `sqlite3.OperationalError` (matching `no such savepoint`), neither key is committed, the next job returns. `am`
    refused the `COMMIT` through a monkeypatched `immediate`; see Finding 6 of `test_writer.md`.
39. `test_a_job_raising_in_a_batch_fails_only_its_own_caller`, rows `value-error`, `integrity-error`,
    `operational-error` (`am:1553` reshaped): begins 2.
40. `test_a_base_exception_in_a_batch_reaches_only_its_caller`, rows `lease-lost`, `keyboard-interrupt`
    (`am:1590` reshaped).
41. `test_a_busy_job_re_runs_the_whole_batch` (`am:1619` reshaped): begins 3.
42. `test_outcomes_come_from_the_batchs_final_attempt` (`am:1654` reshaped).
43. `test_a_fenced_job_in_a_batch_is_fenced_in_its_own_savepoint` (`am:1687` reshaped): lease seeded, bound, stolen by
    the observer; a, c land, b raises `LeaseLostError`.

### S: the fence

44. `test_a_fenced_job_lands_while_its_token_holds_the_lease` (`test_leases.py:710` reshaped): lease `t1` seeded and
    bound; a fenced job's key is committed.
45. `test_a_fenced_job_of_a_store_that_lost_its_lease_raises_and_writes_nothing`, rows `deleted` (`holder is None`),
    `taken-over` (`holder.token == "t2"`) (added; the writer half of `am:1881`, `test_store.py:4765`): `run_id` is the
    store's; nothing written; the next unfenced job returns.
46. `test_an_unfenced_job_or_an_unbound_store_writes_whatever_the_lease`, rows `unfenced-job`, `never-bound`,
    `unbound-again` (added; the writer half of `test_store.py:4815`).
47. `test_the_fence_sees_an_earlier_batch_jobs_uncommitted_write` (added): lease seeded and bound; under a gate, a
    coalesced job deleting the lease row, then a coalesced fenced job → the second raises `LeaseLostError`, the first
    succeeds and its delete is committed. Proves B6's "on the job's connection".

### S: fork

48. `test_a_store_is_held_weakly` (`am:2502` reshaped): after `close` and `del`, `gc.collect()` leaves the
    `weakref.ref` dead.
49. `test_a_store_inherited_across_a_fork_is_inert`, rows `never-written`, `already-closed` (`am:2513` reshaped):
    `never-written` opens `read_connection` first, then `inherit_across_fork()`: `submit`, `read`, `read_connection`
    raise `ProgrammingError` matching `inherited across a fork`; `close` returns; the reader still answers `SELECT 1`
    (the test closes it); no writer thread. `already-closed`: closed first; after `inherit_across_fork()` the
    message is still `closed database`.

### K: the forked child

50. `test_a_forked_child_never_waits_on_the_parents_writer` (`am:2584` reshaped). The parent's store has a live
    writer held by a gate, and a second parent caller waits in `submit`. The parent forks (`DeprecationWarning`
    filtered, as `am`). The child: `inherited.submit(...)` must raise `ProgrammingError` with `inherited across a
    fork` (else exit 2 or 3), `inherited.read(...)` must raise `ProgrammingError` (else 4), `inherited.close()`, then
    a fresh `DbRunStore(SqliteClient(path, ...), RunsDatabase(path, RandomIds()), RUN_B, project_id)` submits key
    `"child"` and closes; `os._exit(0)`. The parent releases the gate, waits for the child with `os.waitpid` on a
    helper thread joined with a `WAIT` bound (on expiry: `SIGKILL`, reap, `pytest.fail`), and asserts exit code 0,
    the waiting caller succeeded, and its own `read` sees `"child"`.

Expected: `S` 49 tests (rows counted once), `K` 1. The implementer recounts.

## The test maps

Format as `test_leases.md`: title ``# Test map: `am` `<path>` ``, `Source:` line (`am` at `74cc2a0`, the file, card
`0eefeca7`), `## Findings`, `## Where each name went`, `## Tests` (columns `am test | verdict | unlit test | note`),
`## Added`. One row per `am` test function, `name:line`, in file order. Aliases `S` and `K` as above. A `left` row of a
sibling card's code has the note `card 03.2.x.y` (the card that brings the method the test needs; when it needs
several, the last of them), and, when this card proves the writer half, names that `S` test (it then counts `Left`).

### `docs/project/engine-test-map/test_writer.md` (new, 85 rows)

| `am` tests | verdict | `unlit` test / note |
|---|---|---|
| `:77`, `:84`, `:122`, `:134`, `:164`, `:192`, `:198` | left | source scans of `am`'s package; `xarch check --strict` holds placement and imports |
| `:248` → `S` 3; `:482` → `S` 10; `:516` → `S` 11 | moved | |
| `:211` → 1, `:231` → 2, `:968` → 4, `:440` → 6, `:897` → 7, `:458` → 8, `:532` → 12, `:555` → 13, `:585` → 14, `:603` → 15, `:924` → 18, `:1985` → 19, `:618` → 21, `:628` → 22, `:659` → 23, `:671` → 24, `:817` → 25, `:840` → 26, `:709` → 28, `:758` → 29, `:775` → 30, `:1301` → 32, `:1322` → 33, `:1356` → 34, `:1381` → 35, `:1420` → 36, `:1450` → 37, `:1484` → 38, `:1553` → 39, `:1590` → 40, `:1619` → 41, `:1654` → 42, `:1687` → 43, `:2502` → 48, `:2513` → 49 (all `S`), `:2584` → `K` 50 | reshaped | the note says what changed: `submit` for a `record_*` or `_submit`, an injected `_retry` for `RETRY_FIRST_PAUSE`, `waiting` for `_jobs.qsize()`, a body-run `ROLLBACK` for the monkeypatched `immediate` (`:1484`), `bind_lease` and a seeded row for `take_lease` (`:924`, `:1687`), `submit(after_commit=...)` for the patched `bind_lease` (`:1985`), the `record_run` half of `:968` being card 03.2.4.2's (`am:982`) |
| `:317` | left | needs every write method and `rebuild_from_events`: card 03.2.5.1 |
| `:806` | left | `S` 31 proves the `read` half; the seven read methods: cards 03.2.4.3, 03.2.4.4, 03.2.5.1 (card 03.2.5.1) |
| `:851` | left | no in-memory store can be built (Finding 5) |
| `:912` | left | the guard through `beat`: card 03.2.4.4; `S` 15 proves it through `submit` |
| `:982`, `:1005`, `:1039`, `:1098`, `:1123`, `:1147`, `:1166`, `:1183`, `:1210`, `:1223`, `:1763`, `:1929` | left | `record_*`: card 03.2.4.2 (`:1929`'s writer half is `S` 16) |
| `:1732`, `:1793`, `:1814`, `:1847`, `:1953`, `:2097`, `:2128`, `:2142`, `:2159`, `:2179`, `:2213`, `:2225`, `:2249`, `:2273`, `:2302`, `:2327`, `:2345`, `:2381`, `:2419`, `:2455`, `:2485` | left | lease and control writes and their events: card 03.2.4.4 |
| `:1881` | left | `S` 45 proves the fence half; `take_lease` and `record_story`: card 03.2.4.4 |
| `:1909` | left | `rebuild_from_events`: card 03.2.5.1 |

Expected: Tests 85, Mapped 39, Left 46, Added 8 (`S` 5, 9, 16, 17, 20, 45, 46, 47; `S` 44 is `test_leases.md`'s,
`S` 27 is `test_store.md`'s, `S` 31 is named by the `:806` row). The implementer recounts from the finished table.

*Where each name went*: `Store` → `DbRunStore` (`adapters/db_run_store.py`); `Store.open` → `DbRunStore.open` with
`client`, `database`, `files`, `now`; `store_db.open_db` → `RunsDatabase.open_db`; `store_projects.resolve` →
`DbProjects.register`; `store_db.run_with_retry` → `BusyRetry.run`; `store_db.immediate`, `is_busy` →
`unlit/infra/sql/transactions.py`; `store_leases.read_lease` → `DbLeases.read_lease`; `store_db.open_reader` →
`RunsDatabase.open_reader`; `_submit` → `submit`; `_read` → `read`; `_jobs.qsize()` → `waiting`;
`_inherit_across_fork` → `inherit_across_fork`; `_Job`, `_drain`, `_run_alone`, `_run_batch`, `_transact`,
`_transact_batch`, `_check_fence`, `_open_reader`, `_STORES`, `_after_fork_in_child`, `_CLOSED`, `_FORKED` → private
in the same file; `connection`, `_main_file` → not brought over (Findings 4, 5); `_text`, `_log`, `_node_lines`,
`_insert_event`, `_record` → their cards (Finding 8); the `repo` fixture → `_store`/`_parts`; `_Caller`, `_Gate`,
`_wait_enqueued`, `_traced`, `_begins`, `_savepoints`, `_inserting`, `_coalesced`, `_enqueue_in_order`, `_wait_all`,
`_busy`, `_insert_meta`, `_meta_keys`, `_writer_threads` → test-local helpers of `S`; `RETRY_FIRST_PAUSE`
monkeypatching → `_retry`; `_STORE_LEAVES`, `_WRITER_MAY_IMPORT`, the scan helpers, `_record_tree`, `_run`,
`_attempt`, `_count`, `_events`, `_take_t1`, `_in_forked_child` → left with their tests or reshaped into `K`.

Findings (each closes with a milestone or says "None"):

1. No application code uses `DbRunStore`, so it has no port; the card whose application code first uses it adds
   `RunStore`. None, by design.
2. `submit`, `read`, `waiting` and `inherit_across_fork` are public (`am`: `_submit`, `_read`, `_jobs.qsize()`,
   `_inherit_across_fork`), so tests reach no private name; later cards' methods call `submit` and `read`. Flagged.
3. `bind_lease` comes with this card, because the fence cannot be proved without a bound token; card 03.2.4.4 brings
   the other lease methods. Flagged.
4. The writing connection is the store's `SqliteClient` connection on the writer thread (so a `Db*` adapter called in
   a job joins its transaction); `am`'s `connection` property is not brought over, because that connection may not
   leave its thread. Its busy wait is set to `RunsDatabase`'s 30 s (`S` 17); `SqliteClient` turns foreign keys on,
   which `am`'s connection did not (S2 Findings, `test_db_leases`/`test_events` Finding 3). Flagged.
5. `read_connection` opens `RunsDatabase.open_reader()` on the store's file; a store over an in-memory database cannot
   be built, so `am:851`'s `ValueError` has nothing to prove. Flagged.
6. A `COMMIT` that fails leaves the transaction open, because `immediate` commits outside its `try`, in `am` and here:
   the next job's `immediate` then commits that transaction first. `S` 38 proves a failure outside every savepoint at
   `RELEASE`; no test pins the `COMMIT` case. Flagged for the maintainer.
7. The at-fork hook itself is proved only by `K` 50, which is opt-in (`uv run pytest tests/soak -q`), as `am`'s was
   (`e2e_fake`); the gate proves `inherit_across_fork` (`S` 49) and weak tracking (`S` 48). `am:2513`'s
   `time.monotonic()` bound on `close` is dropped (no wall-clock assertion). None, by design.
8. `_text`, `_log`, `_node_lines`, `_insert_event` and `_record` sit in `:35-505` but have no caller until cards
   03.2.4.2, 03.2.4.4 and 03.2.5.1. Those cards.
9. The writer thread is named `unlit-store-writer-<run_id>`. None, by design.
10. `open` takes `now` (the `projects` row's `created_at`) and `files` instead of reading the clock and resolving the
    path itself. None, by design.
11. Seven source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
12. 38 rows are `left` for cards 03.2.4.2, 03.2.4.3, 03.2.4.4 and 03.2.5.1. Card 03.2.5.1.

### `docs/project/engine-test-map/test_store.md` (new, 234 rows)

Every `def test_` of `am:tests/test_store.py`, in file order. Verdicts:

- **Proved here** (reshaped): `:2105` → `S` 25; `:2180` → `S` 27.
- **Writer half proved here, rest a sibling's** (`left`, naming the `S` test and the card): `:103`, `:244`, `:1992`,
  `:2118`, `:2142`, `:2154`, `:5409` (card 03.2.4.2); `:4656`, `:5091`, `:5110`, `:5569`, `:5588`, `:5791` (card
  03.2.4.4); `:2047`, `:2165`, `:2245`, `:4765`, `:4815`, `:4843`, `:4879`, `:5303`, `:6390` (card 03.2.5.1). The `S`
  test is the one proving the same writer property: `S` 10 (a raising job fails only its caller and the writer serves
  on), `S` 6 (jobs run on the writer thread), `S` 26/27 (closed store), `S` 45 (lost lease), `S` 46 (unbound),
  `S` 44 (bound commits), `S` 16 (concurrent submits), `S` 28-29 (reads see committed rows).
- **A sibling's code** (`left`, `card 03.2.x.y`): `record_*` (bucket R) card 03.2.4.2; checkpoints and comments
  through the store (C) card 03.2.4.3; lease and control methods (L) card 03.2.4.4; `load_run`,
  `rebuild_from_events`, `replay_events` (B), `store/queries.py` reached through recorded runs (Q) and
  `store/replay.py`'s `diverging` (14 tests) card 03.2.5.1.
- **Already proved by an S1 or S2 card**: each test of `store/db.py`'s schema, `immediate`, `open_db_for_reading`
  (`:4010`, `:4049`, `:6459`, `:6479`, `:6494`, `:6518` and the schema tests `:2479`, `:2672`, `:2781`, `:3396`,
  `:4926`, `:4965`, `:5454`, `:5494`, `:4033`), and of `store/leases.py` and `store/checkpoints.py` directly
  (`:4429`, `:4460`, `:4495`, `:4979`): `moved` or `reshaped` to the existing `unlit` test, found in
  `tests/modules/runstore/` and the maps `test_db.md`, `test_leases.md`, `test_checkpoints.md`; if none proves it,
  `left` with that as a finding.
- **Not brought over** (`left`, reason, no card): the migrations of an existing database (`:2584`, `:2708`, `:2833`,
  `:2886`, `:2899`, `:2916`, `:3745`, `:4397`, `:5466`), `_checkpoint_from_row` without floor columns (`:5243`,
  private, dropped by card `2e6e336b`), the source scan `:1406` and the soak-mark check `:4754` (`xarch` and this
  repository's tiers hold them).

The implementer reads each test before writing its row; a test that fits two lines takes the card that brings the
code its key assertion proves. Expected: Tests 234, Mapped 2 plus the S1/S2 rows found, Left the rest, Added 0
beyond those first named here.

*Where each name went*: the `Store` names as in `test_writer.md`; `_writer_serves` → a following `submit` that
returns; `_SpyingConnection` → `S` 25's `total_changes` check; `stores`, `_alive`, `_dead`, `_record_full_run`,
`_record_one_subtask`, `_plant_raw_payload`, `_raw_sql` → left with their tests.

Findings:

1. The fence, the closed store and the writer thread are proved through `submit` (`S` 10, 26, 27, 44-46), not through
   `record_*`, `save_checkpoint`, `enqueue_comment` or `rebuild_from_events`. Cards 03.2.4.2-03.2.5.1.
2. `:2105` spied `Store._conn.close`; `S` 25 proves the writing connection is closed by the writer thread before it
   ends (the thread is joined, then the connection reports closed). None, by design.
3. Every row of a sibling's code is `left` with its card; card 03.2.5.1 closes the file. Card 03.2.5.1.
4. Any test of `store/db.py`, `leases.py` or `checkpoints.py` with no `unlit` proof found (the implementer lists them,
   or writes "none found").

### Updates to S1 and S2 maps

- `test_db.md` Finding 4: closed by card `0eefeca7` (`S` 1: `DbRunStore.open` registers through `DbProjects` on the
  file `RunsDatabase.open_db` created and stamped). Finding 11: `BusyRetry` and `immediate` are used by `DbRunStore`
  (card `0eefeca7`); `read_snapshot` still has no user, and no `bootstrap/` code builds `BusyRetry` (the first card
  whose application code opens the store).
- `test_leases.md`: row `test_fence_reads_the_lease_through_store_leases:710` becomes `reshaped` → `S` 44
  (the fence reads `DbLeases.read_lease` inside the job's transaction, as `S` 45 and 47 also show; the spy is not
  carried). Finding 4 keeps only
  `am:431` (`pending_controls`, card 03.2.4.4) and `am:670`'s delegation ids (cards 03.2.4.3, 03.2.4.4). Finding 5:
  closed by card `0eefeca7` (`S` 45 raises it).
- `test_events.md` Finding 4 and `test_contention.md` Finding 1: re-pointed to card 03.2.4.2 (the first `DbEvents`
  caller in the writer) and card 03.2.5.1 (`load_run`, `replay_events`); add that the writer's connection is the
  store's `SqliteClient` connection on the file `RunsDatabase` opened.
- `test_checkpoints.md` Finding 4 and `test_outbox.md` Finding 4: re-pointed to card 03.2.4.3.

### `docs/project/engine-test-map/README.md`

- Milestone 2 table: rows for `test_writer.md` and `test_store.md` (card `0eefeca7`), recounted; the `test_leases.md`
  row recounted (Mapped 22, Left 6).
- Milestone 2 findings: items 13, 20, 21, 35, 41, 42, 48, 54 reworded as the map updates above; a
  **test_writer.md** block and a **test_store.md** block, numbered on from 58, one line each with its link.
- *Not yet brought over*, sources: `store/writer.py` stays in the milestone-2 list; the sentence under the table adds
  "`store/writer.py` in part (the writer core, `:35-505` less `_text`, `_log`, `_node_lines`, `_insert_event`,
  `_record`, `_main_file` and `connection`, plus `bind_lease` and the at-fork hook)".

## Hand-off to the planner

Run `uv run xarch where` on each new path first. Each task ends with all three gates green.

1. `DbRunStore` without batching: B1-B4, B5 (alone path), B6-B8, with `S` 1-31 and 44-46.
2. Batching: B5's batch path in `_drain`, `_run_batch`, `_transact_batch`, with `S` 32-43 and 47.
3. Fork: B9, with `S` 48-49 and `K` 50 (run with `uv run pytest tests/soak/runstore/test_db_run_store_fork.py -q`).
4. The maps and the README.

After each task run `xarch check --strict`. A method that only forwards is `weak` (`pass-through`): if `waiting` or a
property is flagged, follow the `fix:` line without changing behaviour. If a guard refuses the module-level
`os.register_at_fork` call, the `_STORES` set or the private `_Job` dataclass, stop and say so: do not work around it.
A test whose thread can hang uses `_Caller.wait()`'s `TIMEOUT`; no bare `join()` without a bound.

### Review focus candidates

1. Order: a non-batching job or `close`'s `None` behind a batch is held over, never reordered or lost (`S` 34, 36).
2. A batch: no caller returns before the commit; a busy re-run re-runs every job and the outcomes are the final
   attempt's (`S` 33, 41, 42).
3. The fence runs on the job's own connection inside its transaction, and in a batch inside its savepoint (`S` 43, 47).
4. `close` racing writes, and from inside a job (`S` 23, 24); the writer thread closes its own connection (`S` 25).
5. A forked child's store neither waits nor touches the parent's connections (`S` 49, `K` 50).

## Out of scope

- `record_*` and `_insert_event`/`_record` (card 03.2.4.2); `save_checkpoint`, the checkpoint readers and the comment
  methods (card 03.2.4.3); `take_lease`, `release_claims`, `beat`, `close_window`, `release_lease`, `adopt_lease`,
  `set_lease_holder`, `pending_controls`, `mark_control_handled`, `control.py` (card 03.2.4.4); `load_run`,
  `rebuild_from_events`, `replay_events` (card 03.2.5.1).
- A `RunStore` port, `bootstrap/` wiring, `StoreLayout(settings.data_dir).db_path`: the first card whose application
  code opens the store.
- Fixing Finding 6 (a failed `COMMIT`), or any change to `immediate`, `SqliteClient`, `RunsDatabase`, `BusyRetry`,
  `DbLeases`, `DbProjects`, the profile, `tests/architecture/test_rules.py`, `tests/scenario/`, `pyproject.toml` or the
  `am` checkout.

## Calls flagged for the maintainer

1. **`Store` becomes `DbRunStore`**, an adapter named after the port its first application user will add.
2. **Public `submit`, `read`, `waiting`, `inherit_across_fork`** (Finding 2 of `test_writer.md`).
3. **`bind_lease` moves into this card** from card 03.2.4.4's list (Finding 3).
4. **The writing connection is `SqliteClient`'s, on the writer thread**, with `RunsDatabase`'s 30 s busy wait set on
   it and foreign keys on; no `connection` property (Finding 4).
5. **No in-memory store**; `_main_file` and `am:851` are left (Finding 5).
6. **A failed `COMMIT` leaves its transaction open**, as in `am`; reported, not fixed (Finding 6).
7. **The real fork test is a soak test**, opt-in as in `am` (Finding 7).
