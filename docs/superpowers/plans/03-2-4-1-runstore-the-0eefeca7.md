<!-- The spec this plan implements, `docs/superpowers/specs/03-2-4-1-runstore-the-0eefeca7.md`, is prepended verbatim; the implementation plan starts at the next top-level heading after it. Where they differ, the plan's departures section says why, and the plan wins. -->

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

---

# 03.2.4.1 runstore: the writer thread, its jobs and the fence — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am`'s `store/writer.py` core over as `DbRunStore`, an adapter that runs every write to `runs.db` as a
job on one writer thread (FIFO, `BEGIN IMMEDIATE`, busy re-runs, savepoint batching, the lease fence), reads on a
separate read-only connection, and goes inert in a forked child; plus the two test maps and the map updates.

**Architecture:** One new adapter file, `unlit/modules/runstore/adapters/db_run_store.py`, built over the existing
`SqliteClient` (the writing connection is the client's connection on the writer thread, so `Db*` adapters called in a
job join its transaction), `RunsDatabase` (file creation and the read-only reader), `DbLeases` (the fence read),
`DbProjects` (registration in `open`) and `BusyRetry` (the busy re-run). Its unit tests live in one new file,
`tests/modules/runstore/adapters/test_db_run_store.py`, on real SQLite files under `tmp_path` and in-process threads,
as the neighbouring adapter tests already do. No port, no `bootstrap/` wiring.

**Tech Stack:** Python 3.13 (PEP 695 generics), `sqlite3`, `threading`, `queue.SimpleQueue`,
`concurrent.futures.Future`, `pytest`, `ruff`, `xarch`. Commands run through `uv run`.

**Spec:** `docs/superpowers/specs/03-2-4-1-runstore-the-0eefeca7.md` (prepended below). `am` source: the read-only
checkout `/home/mtts/Code/agent-manager-pin` (never edit, import or install it).

## Where this plan departs from the spec, and why (verified, flagged for the maintainer)

The planner built the whole plan in a scratch copy of the repository and ran the three gates on it. Three things in the
spec could not be done as written; each change below keeps `am`'s behaviour and changes only layout, and each is
recorded as a finding in `test_writer.md` (Task 4).

1. **The adapters `DbRunStore` uses are constructor parameters.** `xarch check --strict` refuses an adapter that builds
   another adapter of its module (`parts.adapters.holds.classes.built_by`: "adapters/ of modules/runstore builds
   BusyRetry … which only bootstrap/ may build; fix: take BusyRetry as a parameter of the constructor, and build it in
   bootstrap/"), and the same for `DbLeases` and `DbProjects`. So the surface is
   `DbRunStore(client, database, leases, retry, run_id, project_id)` and
   `DbRunStore.open(client, database, projects, leases, retry, repo_dir, run_id, now)`: `retry` has no default (B1's
   `retry: BusyRetry | None = None` would build `BusyRetry()`), and `open` takes `projects: DbProjects` instead of
   `files: LocalFiles`. `projects` and `leases` must work over `client` (the docstrings say so; `S` 47 and the
   adapter-join test prove the fence and a job's adapter calls share the job's connection). `test_db.md` Finding 11
   already expected `BusyRetry` to be built in `bootstrap/`.
2. **The forked-child test (`K` 50) is `S` 50, in the unit file.** `xarch` refuses `infra/` imports in a soak test
   ("a soak test may not import infra/ … import here only what the subject of the soak tier may"; the profile's soak
   tier may import only `adapters/` and `bootstrap/`), and a `DbRunStore` cannot be built without `SqliteClient`. The
   soak litmus also says a test that one pass proves is not a soak test. So the test runs in the default gate
   (`uv run pytest -q`), where `am` kept it opt-in (`e2e_fake`). It takes about 0.05 s. No soak file is created.
3. **The child's own store writes a second file, not the parent's.** Verified with a bare `sqlite3` probe: a child
   forked while the parent's writer holds a write transaction (the gate) can never take the write lock on that file,
   because SQLite's per-process lock table is copied into the child and never updated there; its `BEGIN IMMEDIATE`
   fails with `database is locked` after the whole busy timeout, even after the parent commits. A second file works. So
   the child opens `_store(tmp_path / "child", RUN_B)` and writes `"child"` there; the parent checks its own write and
   the child's file. This is the same in `am` (its test forked while no transaction was open). New finding, flagged.

Smaller, local choices: the observer is `_observe(tmp_path, query)` (a fresh client per observation, closed after it)
instead of a long-lived `_observer` client; `_seed_lease(tmp_path, token, project_id)` and `_steal(tmp_path, token)`
take `tmp_path` for the same reason.

## Global Constraints

- Python `>=3.13`; line length 140 (`ruff.toml`); `ruff` rules `E, F, I, TID252, ANN201/205/206, PT, T20, DTZ, RUF100`.
- Gates, green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in app or test code (`no-comments`); contract-only docstrings; no test imports a name starting with
  `_` from another file (`private-imports`).
- The writer thread's name is `unlit-store-writer-<run_id>`. No other word changes: `_CLOSED` is
  `"Cannot operate on a closed database."`, `_FORKED` is
  `"this Store was inherited across a fork; the child process must open a Store of its own"`, and both
  `RuntimeError` texts keep `am`'s wording, `Store` included.
- No port is added; nothing goes to `domain/`, `application/`, `contract/`, `kernel/`, `infra/` or `bootstrap/`.
- `pydantic`, `pygents`, `grafo` are not used.
- Do not change `immediate`, `SqliteClient`, `RunsDatabase`, `BusyRetry`, `DbLeases`, `DbProjects`, the profile
  (`architecture/unlit/unlit.yaml`), `tests/architecture/test_rules.py`, `tests/scenario/`, `pyproject.toml`, or the
  `am` checkout. Do not loosen a guard, skip a test or mark one xfail.
- Tests: no private-name import, no environment read, no monkeypatching of a module attribute, no elapsed-time
  assertion. A wait on another thread is bounded by `TIMEOUT = 5.0`, which only expires on failure; no bare `join()`.
- Rows that share a shape are one parametrized test with `pytest.param(..., id=...)`; parametrize names are one
  comma-separated string (`"token, holder"`), rows a list.
- Never use `pkill`, `killall` or `kill` with a pattern. Stop a stuck run with `timeout 300 uv run pytest ...`.

## Review Focus

1. A body that calls a runstore `Db*` adapter over the store's own client must join the job's transaction: a raise
   after the adapter's write undoes it (B5). Test: `test_a_db_adapter_called_in_a_job_joins_its_transaction`, Task 1.
2. An `open` that fails after the file exists (the `projects` insert refused) must leave no connection open and
   re-raise the error (B2.3): no `-wal`/`-shm` file is left beside `runs.db`. Test:
   `test_an_open_that_fails_to_register_leaves_no_connection_open`, Task 1.
3. A `BaseException` raised by `after_commit` (a `KeyboardInterrupt`) reaches only its caller, the commit stands and
   the writer serves on (B5, error table). Test:
   `test_a_base_exception_from_after_commit_reaches_its_caller_and_keeps_the_commit`, Task 1.
4. A read whose query raises must release the reader lock, so the next read (from any thread) still answers (B7).
   Test: `test_a_read_that_raises_leaves_the_store_readable`, Task 1.
5. `close` queued directly behind a single coalesced job (a batch of one with `None` held over) runs that job, then
   stops the writer (B5's held-over `None`). Test: `test_close_behind_a_lone_coalesced_job_runs_it_then_stops`,
   Task 2.

---

## File structure

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/runstore/adapters/db_run_store.py` (new) | 1, 2, 3 | `DbRunStore` and its private `_Job`, `_CLOSED`, `_FORKED`; then batching; then `_STORES`, `_after_fork_in_child`, the at-fork registration |
| `tests/modules/runstore/adapters/test_db_run_store.py` (new) | 1, 2, 3 | every unit test, `S` 1-50 plus the five Review Focus tests |
| `docs/project/engine-test-map/test_writer.md` (new) | 4 | map of `am:tests/store/test_writer.py`, 85 rows |
| `docs/project/engine-test-map/test_store.md` (new) | 4 | map of `am:tests/test_store.py`, 234 rows |
| `docs/project/engine-test-map/{test_db,test_leases,test_events,test_contention,test_checkpoints,test_outbox,README}.md` | 4 | findings and counts re-pointed |

`uv run xarch where unlit/modules/runstore/adapters/db_run_store.py` says: adapters/ of `runstore`, may import its own
`adapters/`, `application/ports/`, `domain/`, `kernel/`, `infra/`; tested by
`tests/modules/runstore/adapters/test_db_run_store.py` (unit tier). Run it before creating the file.

---

### Task 1: `DbRunStore` without batching: open, identity, jobs, the fence, close, reads

Spec B1-B4, B5 (the path where every job runs alone), B6-B8; tests `S` 1-31, 44-46 and Review Focus 1-4.

**Files:**
- Create: `unlit/modules/runstore/adapters/db_run_store.py`
- Test: `tests/modules/runstore/adapters/test_db_run_store.py` (create)

**Interfaces:**
- Consumes (existing, unchanged):
  - `SqliteClient(path: Path, migrations: Sequence[Migration])`, `.connect()` (context manager, the calling thread's
    connection, nested blocks share it), `.close()` (closes the calling thread's connection) — `unlit/infra/sql/client.py`
  - `immediate(connection)` (context manager: commits an open implicit transaction, `BEGIN IMMEDIATE`, commit on exit,
    rollback and re-raise on any raise) — `unlit/infra/sql/transactions.py`
  - `RunsDatabase(path, ids)`, `.open_db() -> sqlite3.Connection`, `.open_reader() -> sqlite3.Connection`,
    `RunsDatabase.store_id(connection) -> str | None`, `BUSY_TIMEOUT_SECONDS = 30.0`, `SCHEMA`, `SCHEMA_VERSION = 1` —
    `unlit/modules/runstore/adapters/runs_database.py`
  - `BusyRetry(monotonic=..., sleep=..., rng=...)`, `.run(job, *, operation) -> T` — `adapters/busy_retry.py`
  - `DbLeases(client)`, `.read_lease(run_id) -> LeaseRow | None`, `.release_lease(run_id, token)` — `adapters/db_leases.py`
  - `DbProjects(client, files)`, `.register(repo_dir, now) -> int` — `adapters/db_projects.py`
  - `LeaseLostError(run_id, holder)` (a `BaseException`; `.run_id`, `.holder`), `StoreBusyError` (`.operation`,
    `.attempts`), `StoreSchemaError`, `RETRY_ATTEMPTS = 5` — `domain/errors.py`; `LeaseRow` — `domain/lease_row.py`
  - `LocalFiles().real_path(path)`, `RandomIds()` — `unlit/infra/files.py`, `unlit/infra/ids.py`
- Produces (later tasks and cards rely on these exact names):
  - `DbRunStore(client: SqliteClient, database: RunsDatabase, leases: DbLeases, retry: BusyRetry, run_id: str, project_id: int)`
  - `DbRunStore.open(client, database, projects: DbProjects, leases: DbLeases, retry: BusyRetry, repo_dir: Path, run_id: str, now: datetime) -> DbRunStore`
  - properties `project_id: int`, `run_id: str`, `read_connection: sqlite3.Connection`, `waiting: int`
  - `submit[T](body, *, operation: str, fenced: bool = False, after_commit: Callable[[], object] | None = None, coalesce: bool = False) -> T`
  - `read[T](query) -> T`, `bind_lease(token: str | None) -> None`, `close() -> None`
  - private: `_Job(body, operation, fenced, after_commit, coalesce=False, future)`, `_drain`, `_run_alone`,
    `_transaction` (context manager), `_transact`, `_check_fence(job)`, `_open_reader`; fields `_jobs`, `_writer`,
    `_state_lock`, `_reader_lock`, `_closed`, `_forked`, `_reader`, `_token`, `_waits_long`
  - test helpers in the test file: `_parts`, `_open`, `_store`, `_observe`, `_retry`, `_busy`, `_insert_meta`,
    `_meta_keys`, `_inserting`, `_deleting_lease`, `_seed_lease`, `_steal`, `_writer_threads`, `_main_file`,
    `_Caller`, `_Gate`, `_wait_enqueued`, `_wait_all`

- [ ] **Step 1: Check the placement**

Run: `uv run xarch where unlit/modules/runstore/adapters/db_run_store.py` and
`uv run xarch where tests/modules/runstore/adapters/test_db_run_store.py`
Expected: `part: adapters/ in module 'runstore'`; the test is `test, unit tier`, mirroring that part.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/runstore/adapters/test_db_run_store.py` with exactly this content:

```python
import re
import sqlite3
import threading
import time
from collections.abc import Callable
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

import pytest

from unlit.infra.files import LocalFiles
from unlit.infra.ids import RandomIds
from unlit.infra.sql.client import Migration, SqliteClient
from unlit.modules.runstore.adapters.busy_retry import BusyRetry
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.db_run_store import DbRunStore
from unlit.modules.runstore.adapters.runs_database import SCHEMA, SCHEMA_VERSION, RunsDatabase
from unlit.modules.runstore.domain.errors import RETRY_ATTEMPTS, LeaseLostError, StoreBusyError, StoreSchemaError
from unlit.modules.runstore.domain.lease_row import LeaseRow

RUN_A, RUN_B = "run-2026-10-07-01", "run-2026-10-07-02"

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

TIMEOUT = 5.0
"""Bounds a wait on another thread; it only expires on failure."""


def _parts(tmp_path: Path) -> tuple[SqliteClient, RunsDatabase]:
    path = tmp_path / "data" / "runs.db"
    return SqliteClient(path, (Migration(SCHEMA_VERSION, SCHEMA),)), RunsDatabase(path, RandomIds())


def _open(tmp_path: Path, repo: Path, run_id: str, retry: BusyRetry | None = None) -> DbRunStore:
    client, database = _parts(tmp_path)
    retry = BusyRetry() if retry is None else retry
    return DbRunStore.open(client, database, DbProjects(client, LocalFiles()), DbLeases(client), retry, repo, run_id, NOW)


def _store(tmp_path: Path, run_id: str = RUN_A, retry: BusyRetry | None = None) -> DbRunStore:
    repo = tmp_path / "repo"
    repo.mkdir(parents=True, exist_ok=True)
    return _open(tmp_path, repo, run_id, retry)


def _observe[T](tmp_path: Path, query: Callable[[sqlite3.Connection], T]) -> T:
    observer = _parts(tmp_path)[0]
    try:
        with observer.connect() as connection:
            return query(connection)
    finally:
        observer.close()


def _retry(pauses: list[float]) -> BusyRetry:
    return BusyRetry(monotonic=lambda: 0.0, sleep=pauses.append, rng=lambda: 0.0)


def _busy() -> sqlite3.OperationalError:
    error = sqlite3.OperationalError("database is locked")
    error.sqlite_errorcode = sqlite3.SQLITE_BUSY
    return error


def _insert_meta(connection: sqlite3.Connection, key: str) -> None:
    connection.execute("INSERT INTO meta (key, value) VALUES (?, 'v')", (key,))


def _meta_keys(connection: sqlite3.Connection, prefix: str) -> list[str]:
    return [row[0] for row in connection.execute("SELECT key FROM meta WHERE key LIKE ? ORDER BY rowid", (prefix + "%",))]


def _inserting(key: str) -> Callable[[sqlite3.Connection], str]:
    def body(connection: sqlite3.Connection) -> str:
        _insert_meta(connection, key)
        return key

    return body


def _deleting_lease(connection: sqlite3.Connection) -> None:
    connection.execute("DELETE FROM run_leases WHERE run_id = ?", (RUN_A,))


def _seed_lease(tmp_path: Path, token: str, project_id: int) -> None:
    def seed(connection: sqlite3.Connection) -> None:
        connection.execute(
            "INSERT INTO run_leases (project_id, run_id, token, pid, host, acquired_at, heartbeat_at, accepting)"
            " VALUES (?, ?, ?, 1, 'h', ?, ?, 1)",
            (project_id, RUN_A, token, NOW.isoformat(), NOW.isoformat()),
        )
        connection.commit()

    _observe(tmp_path, seed)


def _steal(tmp_path: Path, token: str | None = None) -> None:
    def steal(connection: sqlite3.Connection) -> None:
        if token is None:
            _deleting_lease(connection)
        else:
            connection.execute("UPDATE run_leases SET token = ? WHERE run_id = ?", (token, RUN_A))
        connection.commit()

    _observe(tmp_path, steal)


def _writer_threads(run_id: str) -> list[threading.Thread]:
    return [thread for thread in threading.enumerate() if thread.name == f"unlit-store-writer-{run_id}"]


def _main_file(connection: sqlite3.Connection) -> str:
    return next(row[2] for row in connection.execute("PRAGMA database_list") if row[1] == "main")


class _Caller:
    """Calls `fn(*args, **kwargs)` on a thread of its own and keeps the outcome."""

    def __init__(self, fn: Callable[..., object], *args: object, **kwargs: object) -> None:
        self.value: object = None
        self.error: BaseException | None = None
        self.thread = threading.Thread(target=self._run, args=(fn, args, kwargs), daemon=True)
        self.thread.start()

    def _run(self, fn: Callable[..., object], args: tuple[object, ...], kwargs: dict[str, object]) -> None:
        try:
            self.value = fn(*args, **kwargs)
        except BaseException as error:
            self.error = error

    def wait(self) -> "_Caller":
        self.thread.join(TIMEOUT)
        assert not self.thread.is_alive(), "the call did not return within the timeout"
        return self


class _Gate:
    """A job that holds the writer thread, inside its open transaction, until released."""

    def __init__(self, store: DbRunStore) -> None:
        self.entered = threading.Event()
        self.released = threading.Event()
        self._caller = _Caller(store.submit, self._body, operation="gate")
        assert self.entered.wait(TIMEOUT), "the gate job never started"

    def _body(self, connection: sqlite3.Connection) -> None:
        self.entered.set()
        assert self.released.wait(TIMEOUT), "the gate was never released"

    def release(self) -> None:
        self.released.set()
        self._caller.wait()

    def __enter__(self) -> "_Gate":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.release()


def _wait_enqueued(store: DbRunStore, count: int) -> None:
    deadline = time.monotonic() + TIMEOUT
    while store.waiting < count:
        assert time.monotonic() < deadline, f"{count} job(s) were never enqueued"
        time.sleep(0.001)


def _wait_all(callers: list[_Caller]) -> None:
    for caller in callers:
        caller.wait()


def test_open_registers_the_project_once_per_repo(tmp_path):
    first, second = _store(tmp_path, RUN_A), _store(tmp_path, RUN_B)
    try:
        ids = (first.project_id, second.project_id)
    finally:
        first.close()
        second.close()

    rows = _observe(tmp_path, lambda connection: [tuple(row) for row in connection.execute("SELECT id, repo_dir FROM projects")])
    store_id = _observe(tmp_path, RunsDatabase.store_id)
    version = _observe(tmp_path, lambda connection: connection.execute("PRAGMA user_version").fetchone()[0])

    assert ids[0] == ids[1]
    assert rows == [(ids[0], str(LocalFiles().real_path(tmp_path / "repo")))]
    assert re.fullmatch("[0-9a-f]{32}", store_id)
    assert version == SCHEMA_VERSION


def test_open_through_a_symlink_is_the_same_project(tmp_path):
    direct = _store(tmp_path)
    link = tmp_path / "repo-link"
    link.symlink_to(tmp_path / "repo", target_is_directory=True)
    linked = _open(tmp_path, link, RUN_B)
    try:
        ids = (direct.project_id, linked.project_id)
    finally:
        direct.close()
        linked.close()

    count = _observe(tmp_path, lambda connection: connection.execute("SELECT COUNT(*) FROM projects").fetchone()[0])

    assert ids[0] == ids[1]
    assert count == 1


def test_project_id_and_run_id_are_set_by_the_constructor_and_read_only(tmp_path):
    client, database = _parts(tmp_path)
    store = DbRunStore(client, database, DbLeases(client), BusyRetry(), RUN_A, 7)
    try:
        identity = (store.project_id, store.run_id)
        with pytest.raises(AttributeError):
            store.project_id = 8
        with pytest.raises(AttributeError):
            store.run_id = RUN_B
    finally:
        store.close()

    assert identity == (7, RUN_A)


def test_open_creates_nothing_but_the_database(tmp_path):
    store = _store(tmp_path)
    try:
        names = sorted(path.name for path in (tmp_path / "data").iterdir())
    finally:
        store.close()

    assert "runs.db" in names
    assert [name for name in names if not name.startswith("runs.db")] == []
    assert not (tmp_path / "data" / "runs").exists()


def test_open_refuses_a_newer_database_and_registers_nothing(tmp_path):
    path = tmp_path / "data" / "runs.db"
    path.parent.mkdir()
    with closing(sqlite3.connect(path)) as connection:
        connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION + 1}")
    before = path.read_bytes()

    with pytest.raises(StoreSchemaError):
        _open(tmp_path, tmp_path / "repo", RUN_A)

    assert path.read_bytes() == before


def test_an_open_that_fails_to_register_leaves_no_connection_open(tmp_path):
    client, database = _parts(tmp_path)
    database.open_db().close()
    path = tmp_path / "data" / "runs.db"
    with closing(sqlite3.connect(path)) as connection:
        connection.execute("CREATE TRIGGER refuse BEFORE INSERT ON projects BEGIN SELECT RAISE(ABORT, 'refused'); END")

    with pytest.raises(sqlite3.IntegrityError, match="refused"):
        _open(tmp_path, tmp_path / "repo", RUN_A)

    assert sorted(child.name for child in path.parent.iterdir()) == ["runs.db"]


def test_every_job_runs_on_the_one_writer_thread(tmp_path):
    store = _store(tmp_path)
    try:
        callers = [_Caller(store.submit, lambda connection: threading.current_thread(), operation="probe") for _ in range(2)]
        ran_on = [caller.wait().value for caller in callers]
    finally:
        store.close()

    assert [caller.error for caller in callers] == [None, None]
    assert ran_on[0] is ran_on[1]
    assert ran_on[0] not in [caller.thread for caller in callers]
    assert ran_on[0] is not threading.current_thread()
    assert ran_on[0].name == "unlit-store-writer-run-2026-10-07-01"


def test_no_writer_thread_exists_until_the_first_write(tmp_path):
    store = _store(tmp_path)
    try:
        store.read(lambda connection: connection.execute("SELECT 1").fetchone())
        before = _writer_threads(RUN_A)
        store.submit(lambda connection: None, operation="first")
        alive = [thread.is_alive() for thread in _writer_threads(RUN_A)]
    finally:
        store.close()

    assert before == []
    assert alive == [True]


def test_jobs_run_in_the_order_they_were_submitted(tmp_path):
    store = _store(tmp_path)
    try:
        callers: list[_Caller] = []
        with _Gate(store):
            for n in range(5):
                callers.append(_Caller(store.submit, _inserting(f"fifo-{n}"), operation="fifo"))
                _wait_enqueued(store, n + 1)
        _wait_all(callers)
        keys = store.read(lambda connection: _meta_keys(connection, "fifo-"))
    finally:
        store.close()

    assert [(caller.value, caller.error) for caller in callers] == [(f"fifo-{n}", None) for n in range(5)]
    assert keys == [f"fifo-{n}" for n in range(5)]


def test_waiting_counts_the_jobs_queued_behind_the_running_one(tmp_path):
    store = _store(tmp_path)
    try:
        with _Gate(store):
            callers = [_Caller(store.submit, _inserting(f"wait-{n}"), operation="wait") for n in range(2)]
            _wait_enqueued(store, 2)
            queued = store.waiting
        _wait_all(callers)
        after = store.waiting
    finally:
        store.close()

    assert queued == 2
    assert after == 0


def test_a_failing_job_fails_only_its_own_caller(tmp_path):
    failure = ValueError("job A refuses")
    ran_on: list[threading.Thread] = []

    def job_a(connection: sqlite3.Connection) -> None:
        ran_on.append(threading.current_thread())
        _insert_meta(connection, "job-a")
        raise failure

    store = _store(tmp_path)
    try:
        with pytest.raises(ValueError, match="job A refuses") as caught:
            store.submit(job_a, operation="job_a")
        b = store.submit(_inserting("job-b"), operation="job_b")
        third_ran_on = store.submit(lambda connection: threading.current_thread(), operation="job_c")
        keys = store.read(lambda connection: _meta_keys(connection, "job-"))
    finally:
        store.close()

    assert caught.value is failure
    assert b == "job-b"
    assert keys == ["job-b"]
    assert third_ran_on is ran_on[0]


@pytest.mark.parametrize("error", [
    pytest.param(LeaseLostError(RUN_A, None), id="lease-lost"),
    pytest.param(KeyboardInterrupt(), id="keyboard-interrupt"),
])
def test_a_base_exception_from_a_job_reaches_its_caller_unchanged(tmp_path, error):
    def job(connection: sqlite3.Connection) -> None:
        raise error

    store = _store(tmp_path)
    try:
        with pytest.raises(type(error)) as caught:
            store.submit(job, operation="raises")
        after = store.submit(lambda connection: "still serving", operation="after")
    finally:
        store.close()

    assert caught.value is error
    assert after == "still serving"


def test_a_busy_job_is_rolled_back_and_re_run_from_its_start(tmp_path):
    attempts: list[int] = []
    pauses: list[float] = []

    def job(connection: sqlite3.Connection) -> str:
        attempts.append(len(attempts) + 1)
        _insert_meta(connection, f"busy-{len(attempts)}")
        if len(attempts) == 1:
            raise _busy()
        return f"attempt {len(attempts)}"

    store = _store(tmp_path, retry=_retry(pauses))
    try:
        result = store.submit(job, operation="busy_once")
        keys = store.read(lambda connection: _meta_keys(connection, "busy-"))
    finally:
        store.close()

    assert attempts == [1, 2]
    assert result == "attempt 2"
    assert keys == ["busy-2"]
    assert len(pauses) == 1


def test_a_job_busy_past_the_budget_raises_store_busy_error(tmp_path):
    calls: list[int] = []

    def job(connection: sqlite3.Connection) -> None:
        calls.append(1)
        _insert_meta(connection, f"never-{len(calls)}")
        raise _busy()

    store = _store(tmp_path, retry=_retry([]))
    try:
        with pytest.raises(StoreBusyError) as caught:
            store.submit(job, operation="always_busy")
        after = store.submit(_inserting("next"), operation="next")
        never = store.read(lambda connection: _meta_keys(connection, "never-"))
    finally:
        store.close()

    assert caught.value.operation == "always_busy"
    assert caught.value.attempts == RETRY_ATTEMPTS
    assert isinstance(caught.value.__cause__, sqlite3.OperationalError)
    assert len(calls) == RETRY_ATTEMPTS
    assert never == []
    assert after == "next"


def test_an_integrity_error_is_not_retried(tmp_path):
    calls: list[int] = []

    def job(connection: sqlite3.Connection) -> None:
        calls.append(1)
        connection.execute("INSERT INTO meta (key, value) VALUES ('refused', NULL)")

    store = _store(tmp_path, retry=_retry([]))
    try:
        with pytest.raises(sqlite3.IntegrityError):
            store.submit(job, operation="refused")
    finally:
        store.close()

    assert calls == [1]


def test_a_submit_from_inside_a_job_raises_instead_of_deadlocking(tmp_path):
    store = _store(tmp_path)
    try:
        call = _Caller(
            store.submit, lambda connection: store.submit(lambda inner: None, operation="inner"), operation="outer"
        ).wait()
    finally:
        store.close()

    assert isinstance(call.error, RuntimeError)
    assert str(call.error).startswith("inner: ")
    assert "writer thread" in str(call.error)


def test_concurrent_submits_all_land(tmp_path):
    store = _store(tmp_path)
    start = threading.Barrier(4)

    def submit_ten(worker: int) -> None:
        start.wait(TIMEOUT)
        for i in range(10):
            store.submit(_inserting(f"many-{worker}-{i}"), operation="many")

    try:
        callers = [_Caller(submit_ten, worker) for worker in range(4)]
        _wait_all(callers)
        keys = store.read(lambda connection: _meta_keys(connection, "many-"))
    finally:
        store.close()

    assert [caller.error for caller in callers] == [None] * 4
    assert sorted(keys) == sorted(f"many-{worker}-{i}" for worker in range(4) for i in range(10))


def test_the_writer_waits_as_long_for_a_lock_as_runs_database(tmp_path):
    store = _store(tmp_path)
    try:
        timeout = store.submit(lambda connection: connection.execute("PRAGMA busy_timeout").fetchone()[0], operation="timeout")
    finally:
        store.close()

    assert timeout == 30000


def test_a_db_adapter_called_in_a_job_joins_its_transaction(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    client, database = _parts(tmp_path)
    leases = DbLeases(client)
    store = DbRunStore.open(client, database, DbProjects(client, LocalFiles()), leases, BusyRetry(), repo, RUN_A, NOW)

    def release_then_fail(connection: sqlite3.Connection) -> None:
        leases.release_lease(RUN_A, "t1")
        raise ValueError("after the release")

    def count(connection: sqlite3.Connection) -> int:
        return connection.execute("SELECT COUNT(*) FROM run_leases").fetchone()[0]

    try:
        _seed_lease(tmp_path, "t1", store.project_id)
        with pytest.raises(ValueError, match="after the release"):
            store.submit(release_then_fail, operation="release_then_fail")
        kept = store.read(count)
        store.submit(lambda connection: leases.release_lease(RUN_A, "t1"), operation="release")
        released = store.read(count)
    finally:
        store.close()

    assert (kept, released) == (1, 0)


def test_after_commit_runs_on_the_writer_thread_before_the_next_job(tmp_path):
    ran_on: list[str] = []
    store = _store(tmp_path)

    def bind() -> None:
        ran_on.append(threading.current_thread().name)
        store.bind_lease("t1")

    try:
        _seed_lease(tmp_path, "t1", store.project_id)
        with _Gate(store):
            binding = _Caller(store.submit, lambda connection: None, operation="bind", after_commit=bind)
            _wait_enqueued(store, 1)
            stealing = _Caller(store.submit, _deleting_lease, operation="steal")
            _wait_enqueued(store, 2)
            fenced = _Caller(store.submit, _inserting("fenced"), operation="fenced", fenced=True)
            _wait_enqueued(store, 3)
        _wait_all([binding, stealing, fenced])
        keys = store.read(lambda connection: _meta_keys(connection, "fenced"))
    finally:
        store.close()

    assert (binding.error, stealing.error) == (None, None)
    assert isinstance(fenced.error, LeaseLostError)
    assert fenced.error.holder is None
    assert ran_on == ["unlit-store-writer-run-2026-10-07-01"]
    assert keys == []


def test_an_after_commit_failure_reaches_the_caller_and_keeps_the_commit(tmp_path):
    failure = OSError("after failed")

    def fail() -> None:
        raise failure

    store = _store(tmp_path)
    try:
        with pytest.raises(OSError, match="after failed") as caught:
            store.submit(_inserting("kept"), operation="kept", after_commit=fail)
        after = store.submit(lambda connection: "next", operation="next")
    finally:
        store.close()

    assert caught.value is failure
    assert _observe(tmp_path, lambda connection: _meta_keys(connection, "kept")) == ["kept"]
    assert after == "next"


def test_a_base_exception_from_after_commit_reaches_its_caller_and_keeps_the_commit(tmp_path):
    interrupt = KeyboardInterrupt()

    def interrupt_after() -> None:
        raise interrupt

    store = _store(tmp_path)
    try:
        with pytest.raises(KeyboardInterrupt) as caught:
            store.submit(_inserting("kept"), operation="kept", after_commit=interrupt_after)
        after = store.submit(lambda connection: "still serving", operation="after")
        keys = store.read(lambda connection: _meta_keys(connection, "kept"))
    finally:
        store.close()

    assert caught.value is interrupt
    assert after == "still serving"
    assert keys == ["kept"]


def test_after_commit_does_not_run_when_the_body_fails(tmp_path):
    ran: list[str] = []

    def job(connection: sqlite3.Connection) -> None:
        raise ValueError("the body fails")

    store = _store(tmp_path)
    try:
        with pytest.raises(ValueError, match="the body fails"):
            store.submit(job, operation="fails", after_commit=lambda: ran.append("after_commit"))
    finally:
        store.close()

    assert ran == []


def test_close_without_a_write_and_twice_is_safe(tmp_path):
    store = _store(tmp_path)
    store.close()
    store.close()

    assert _writer_threads(RUN_A) == []
    with pytest.raises(sqlite3.ProgrammingError, match="closed database"):
        store.submit(lambda connection: None, operation="after")


def test_close_lets_already_submitted_jobs_finish(tmp_path):
    store = _store(tmp_path)
    gate = _Gate(store)
    try:
        queued = _Caller(store.submit, _inserting("queued"), operation="queued")
        _wait_enqueued(store, 1)
        closer = _Caller(store.close)
        _wait_enqueued(store, 2)
        gate.release()
        _wait_all([closer, queued])
    finally:
        gate.release()
        store.close()

    assert (queued.value, queued.error) == ("queued", None)
    assert closer.error is None
    assert _observe(tmp_path, lambda connection: _meta_keys(connection, "queued")) == ["queued"]
    assert _writer_threads(RUN_A) == []


def test_close_from_inside_a_job_raises(tmp_path):
    store = _store(tmp_path)
    try:
        with pytest.raises(RuntimeError, match="writer thread"):
            store.submit(lambda connection: store.close(), operation="closes")
        after = store.submit(lambda connection: "open", operation="after")
    finally:
        store.close()

    assert after == "open"


def test_a_write_racing_close_either_lands_or_raises_programming_error(tmp_path):
    store = _store(tmp_path)
    start = threading.Barrier(9)

    def write(n: int) -> int:
        start.wait(TIMEOUT)
        store.submit(_inserting(f"race-{n}"), operation="race")
        return n

    def close() -> None:
        start.wait(TIMEOUT)
        store.close()

    try:
        writers = [_Caller(write, n) for n in range(8)]
        closer = _Caller(close)
        _wait_all([*writers, closer])
    finally:
        store.close()

    keys = set(_observe(tmp_path, lambda connection: _meta_keys(connection, "race-")))
    refused = [caller.error for caller in writers if caller.error is not None]

    assert closer.error is None
    assert all(isinstance(error, sqlite3.ProgrammingError) for error in refused)
    assert keys == {f"race-{caller.value}" for caller in writers if caller.error is None}
    assert _writer_threads(RUN_A) == []


def test_close_stops_the_writer_and_closes_both_connections(tmp_path):
    store = _store(tmp_path)
    writing = store.submit(lambda connection: connection, operation="grab")
    reader = store.read_connection
    (writer,) = _writer_threads(RUN_A)

    store.close()

    assert writer.is_alive() is False
    with pytest.raises(sqlite3.ProgrammingError, match="closed database"):
        writing.total_changes
    with pytest.raises(sqlite3.ProgrammingError, match="closed database"):
        reader.execute("SELECT 1")


@pytest.mark.parametrize("call", [
    pytest.param(lambda store: store.submit(lambda connection: None, operation="after"), id="submit"),
    pytest.param(lambda store: store.read(lambda connection: None), id="read"),
    pytest.param(lambda store: store.read_connection, id="read-connection"),
])
def test_a_write_or_a_read_after_close_raises_programming_error(tmp_path, call):
    store = _store(tmp_path)
    store.close()

    with pytest.raises(sqlite3.ProgrammingError) as caught:
        call(store)

    assert str(caught.value) == "Cannot operate on a closed database."
    assert _writer_threads(RUN_A) == []


def test_a_write_from_another_thread_after_close_starts_no_writer(tmp_path):
    store = _store(tmp_path)
    store.close()

    call = _Caller(store.submit, _inserting("late"), operation="late").wait()

    assert isinstance(call.error, sqlite3.ProgrammingError)
    assert _writer_threads(RUN_A) == []
    assert _observe(tmp_path, lambda connection: _meta_keys(connection, "late")) == []


def test_a_read_does_not_wait_for_a_running_write(tmp_path):
    inserted, release = threading.Event(), threading.Event()

    def held_open(connection: sqlite3.Connection) -> None:
        _insert_meta(connection, "held")
        inserted.set()
        assert release.wait(TIMEOUT)

    store = _store(tmp_path)
    try:
        writing = _Caller(store.submit, held_open, operation="held_open")
        assert inserted.wait(TIMEOUT)
        during = _Caller(store.read, lambda connection: _meta_keys(connection, "held")).wait()
        release.set()
        writing.wait()
        after = store.read(lambda connection: _meta_keys(connection, "held"))
    finally:
        release.set()
        store.close()

    assert (during.value, during.error) == ([], None)
    assert writing.error is None
    assert after == ["held"]


def test_a_read_sees_the_callers_own_completed_write(tmp_path):
    store = _store(tmp_path)
    try:
        store.submit(_inserting("mine"), operation="mine")
        keys = store.read(lambda connection: _meta_keys(connection, "mine"))
    finally:
        store.close()

    assert keys == ["mine"]


def test_a_read_that_raises_leaves_the_store_readable(tmp_path):
    store = _store(tmp_path)
    try:
        with pytest.raises(sqlite3.OperationalError, match="no such table"):
            store.read(lambda connection: connection.execute("SELECT * FROM no_such_table").fetchall())
        call = _Caller(store.read, lambda connection: connection.execute("SELECT 1").fetchone()[0]).wait()
    finally:
        store.close()

    assert (call.value, call.error) == (1, None)


def test_the_read_connection_is_a_kept_read_only_connection_on_the_same_file(tmp_path):
    store = _store(tmp_path)
    try:
        reader = store.read_connection
        again = store.read_connection
        writing = store.submit(lambda connection: connection, operation="grab")
        writer_file = store.submit(_main_file, operation="main_file")
        reader_file = _main_file(reader)
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            reader.execute("INSERT INTO meta (key, value) VALUES ('refused', 'v')")
    finally:
        store.close()

    assert again is reader
    assert reader is not writing
    assert reader_file == writer_file != ""
    assert reader.row_factory is sqlite3.Row


@pytest.mark.parametrize("read", [
    pytest.param(lambda store: store.read(lambda connection: connection.execute("SELECT 1").fetchone()[0]), id="read"),
    pytest.param(lambda store: store.read_connection.execute("SELECT 1").fetchone()[0], id="read-connection"),
])
def test_a_read_does_not_use_the_writer(tmp_path, read):
    store = _store(tmp_path)
    try:
        with _Gate(store):
            call = _Caller(read, store).wait()
    finally:
        store.close()

    assert (call.value, call.error) == (1, None)


def test_a_fenced_job_lands_while_its_token_holds_the_lease(tmp_path):
    store = _store(tmp_path)
    try:
        _seed_lease(tmp_path, "t1", store.project_id)
        store.bind_lease("t1")
        value = store.submit(_inserting("fenced"), operation="fenced", fenced=True)
    finally:
        store.close()

    assert value == "fenced"
    assert _observe(tmp_path, lambda connection: _meta_keys(connection, "fenced")) == ["fenced"]


@pytest.mark.parametrize("token, holder", [
    pytest.param(None, None, id="deleted"),
    pytest.param(
        "t2",
        LeaseRow(run_id=RUN_A, token="t2", pid=1, host="h", acquired_at=NOW, heartbeat_at=NOW, accepting=True),
        id="taken-over",
    ),
])
def test_a_fenced_job_of_a_store_that_lost_its_lease_raises_and_writes_nothing(tmp_path, token, holder):
    store = _store(tmp_path)
    try:
        _seed_lease(tmp_path, "t1", store.project_id)
        store.bind_lease("t1")
        _steal(tmp_path, token)
        with pytest.raises(LeaseLostError) as caught:
            store.submit(_inserting("lost"), operation="lost", fenced=True)
        after = store.submit(_inserting("unfenced"), operation="unfenced")
        keys = store.read(lambda connection: _meta_keys(connection, "lost"))
    finally:
        store.close()

    assert (caught.value.run_id, caught.value.holder) == (RUN_A, holder)
    assert keys == []
    assert after == "unfenced"


@pytest.mark.parametrize("bind, fenced", [
    pytest.param(lambda store: store.bind_lease("t1"), False, id="unfenced-job"),
    pytest.param(lambda store: None, True, id="never-bound"),
    pytest.param(lambda store: (store.bind_lease("t1"), store.bind_lease(None)), True, id="unbound-again"),
])
def test_an_unfenced_job_or_an_unbound_store_writes_whatever_the_lease(tmp_path, bind, fenced):
    store = _store(tmp_path)
    try:
        _seed_lease(tmp_path, "t1", store.project_id)
        bind(store)
        _steal(tmp_path)
        value = store.submit(_inserting("free"), operation="free", fenced=fenced)
    finally:
        store.close()

    assert value == "free"
    assert _observe(tmp_path, lambda connection: _meta_keys(connection, "free")) == ["free"]
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/runstore/adapters/test_db_run_store.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runstore.adapters.db_run_store'`.

- [ ] **Step 4: Write the adapter (every job runs alone)**

Create `unlit/modules/runstore/adapters/db_run_store.py` with exactly this content:

```python
import queue
import sqlite3
import threading
from collections.abc import Callable, Iterator
from concurrent.futures import Future
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from unlit.infra.sql.client import SqliteClient
from unlit.infra.sql.transactions import immediate
from unlit.modules.runstore.adapters.busy_retry import BusyRetry
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.runs_database import BUSY_TIMEOUT_SECONDS, RunsDatabase
from unlit.modules.runstore.domain.errors import LeaseLostError

_CLOSED = "Cannot operate on a closed database."
"""The message of the `sqlite3.ProgrammingError` a closed store raises, as a closed `sqlite3.Connection` words it."""

_FORKED = "this Store was inherited across a fork; the child process must open a Store of its own"
"""The message of the `sqlite3.ProgrammingError` a store inherited by a forked child raises."""


@dataclass
class _Job:
    """One write: `body(connection)` inside a transaction, then `after_commit`.

    The job runs alone, in a transaction of its own, unless it `batches`: then it may share one transaction with the
    jobs that batch and wait directly behind it in the queue, inside a savepoint of its own. `future` carries the body's
    return value, or whatever the body, the retry or `after_commit` raised, to the thread that submitted the job.
    """

    body: Callable[[sqlite3.Connection], Any]
    operation: str
    fenced: bool
    after_commit: Callable[[], object] | None
    coalesce: bool = False
    future: Future = field(default_factory=Future)


class DbRunStore:
    """Every write to a run's rows in the run database, as a job on one writer thread, under the lease fence.

    Every write is one job on the store's single writer thread, run in the order it was submitted, inside a
    `BEGIN IMMEDIATE` transaction that is re-run from its start while SQLite is busy. The calling thread blocks until
    its job's transaction has committed or given up and gets the job's result or exception. Once a token is bound,
    every fenced job first checks, inside its transaction, that the token still holds the run's lease. Reads run on the
    calling thread, on a separate read-only connection: they see only committed rows and never wait for a write.
    """

    def __init__(
        self,
        client: SqliteClient,
        database: RunsDatabase,
        leases: DbLeases,
        retry: BusyRetry,
        run_id: str,
        project_id: int,
    ) -> None:
        self._client = client
        self._database = database
        self._leases = leases
        self._retry = retry
        self._run_id = run_id
        self._project_id = project_id
        self._token: str | None = None
        self._jobs: queue.SimpleQueue[_Job | None] = queue.SimpleQueue()
        self._writer: threading.Thread | None = None
        self._state_lock = threading.Lock()
        self._closed = False
        self._waits_long = False
        self._reader: sqlite3.Connection | None = None
        self._reader_lock = threading.Lock()
        self._forked = False

    @classmethod
    def open(
        cls,
        client: SqliteClient,
        database: RunsDatabase,
        projects: DbProjects,
        leases: DbLeases,
        retry: BusyRetry,
        repo_dir: Path,
        run_id: str,
        now: datetime,
    ) -> "DbRunStore":
        """A store of `run_id` bound to `repo_dir`'s `projects` row, inserted with `now` when there is none.

        `client` and `database` name the same file, and `projects` and `leases` work over `client`. The file is
        created, stamped and given a store id first; a file stamped by a newer `unlit` raises `StoreSchemaError` with
        its bytes unchanged. The row is committed before the store exists, so every run of one project shares one id,
        and spellings of one folder share one row. No connection is left open, whatever happens, and nothing is created
        beside the database file.
        """
        database.open_db().close()
        try:
            with client.connect() as connection:
                project_id = projects.register(repo_dir, now)
                connection.commit()
        finally:
            client.close()
        return cls(client, database, leases, retry, run_id, project_id)

    @property
    def project_id(self) -> int:
        """The `projects.id` every row this store writes carries."""
        return self._project_id

    @property
    def run_id(self) -> str:
        """The run every fenced write of this store is about."""
        return self._run_id

    @property
    def read_connection(self) -> sqlite3.Connection:
        """The read-only connection every read uses, opened on first use and the same object afterwards.

        On the store's file, never written through and never used by a job; usable from any thread. Raises
        `sqlite3.ProgrammingError` once `close` has begun, or on a store inherited across a fork.
        """
        with self._reader_lock:
            return self._open_reader()

    @property
    def waiting(self) -> int:
        """How many submitted jobs the writer has not taken yet, the stop a pending `close` enqueued included."""
        return self._jobs.qsize()

    def submit[T](
        self,
        body: Callable[[sqlite3.Connection], T],
        *,
        operation: str,
        fenced: bool = False,
        after_commit: Callable[[], object] | None = None,
        coalesce: bool = False,
    ) -> T:
        """Run `body` as one job on the writer thread and return what it returned.

        Blocks until the job is done; jobs run in the order they were submitted. `body` gets the writing connection
        inside a `BEGIN IMMEDIATE` transaction, under the lease fence when `fenced`, and the whole attempt re-runs from
        `BEGIN` while SQLite is busy (`operation` names the write). With `coalesce` and no `after_commit`, the job may
        share its transaction with the coalesced jobs waiting directly behind it, inside a savepoint of its own: a raise
        then undoes only this job's writes, and this call returns once the shared transaction has committed.
        `after_commit` runs on the writer thread after the commit and before the next job, and is neither retried nor
        rolled back. Whatever the body, the retry or `after_commit` raised is raised here as the same object. The first
        call starts the writer. Raises `RuntimeError` on the writer thread itself and `sqlite3.ProgrammingError` once
        `close` has begun or on a store inherited across a fork.
        """
        if threading.current_thread() is self._writer:
            raise RuntimeError(
                f"{operation}: a Store write was submitted from inside a job on the writer thread, which would wait on"
                " itself forever"
            )
        job = _Job(body, operation, fenced, after_commit, coalesce)
        with self._state_lock:
            if self._closed:
                raise sqlite3.ProgrammingError(_FORKED if self._forked else _CLOSED)
            if self._writer is None:
                self._writer = threading.Thread(
                    target=self._drain, name=f"unlit-store-writer-{self._run_id}", daemon=True
                )
                self._writer.start()
            self._jobs.put(job)
        return job.future.result()

    def read[T](self, query: Callable[[sqlite3.Connection], T]) -> T:
        """`query(read_connection)`, run on the calling thread.

        Reads are serialised among themselves by a lock no write takes, so a read never waits for a job and sees only
        committed rows. Raises as `read_connection` does.
        """
        with self._reader_lock:
            return query(self._open_reader())

    def bind_lease(self, token: str | None) -> None:
        """Fence this store's fenced writes to `token`, or stop fencing with `None`.

        Every fenced job reads the token bound when it runs.
        """
        self._token = token

    def close(self) -> None:
        """Let every job already submitted finish, stop and join the writer, then close the read connection.

        The writer thread closes the writing connection before it ends. Works whether or not the writer was ever
        started; a second call, or a call on a store inherited across a fork, returns at once. Called from inside a job
        it raises `RuntimeError` and the store stays open. Afterwards every write and read raises
        `sqlite3.ProgrammingError`.
        """
        if threading.current_thread() is self._writer:
            raise RuntimeError(
                "close() was called from inside a job on the writer thread, which would wait on itself forever"
            )
        with self._state_lock:
            if self._closed:
                return
            self._closed = True
            writer = self._writer
            if writer is not None:
                self._jobs.put(None)
        if writer is not None:
            writer.join()
        with self._reader_lock:
            if self._reader is not None:
                self._reader.close()

    def _drain(self) -> None:
        try:
            while (job := self._jobs.get()) is not None:
                self._run_alone(job)
        finally:
            self._client.close()

    def _run_alone(self, job: _Job) -> None:
        try:
            result = self._retry.run(lambda: self._transact(job), operation=job.operation)
            if job.after_commit is not None:
                job.after_commit()
        except BaseException as error:
            job.future.set_exception(error)
        else:
            job.future.set_result(result)

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        with self._client.connect() as connection:
            if not self._waits_long:
                connection.execute(f"PRAGMA busy_timeout = {round(BUSY_TIMEOUT_SECONDS * 1000)}")
                self._waits_long = True
            with immediate(connection):
                yield connection

    def _transact(self, job: _Job) -> Any:
        with self._transaction() as connection:
            self._check_fence(job)
            return job.body(connection)

    def _check_fence(self, job: _Job) -> None:
        token = self._token
        if job.fenced and token is not None:
            current = self._leases.read_lease(self._run_id)
            if current is None or current.token != token:
                raise LeaseLostError(self._run_id, current)

    def _open_reader(self) -> sqlite3.Connection:
        if self._closed:
            raise sqlite3.ProgrammingError(_FORKED if self._forked else _CLOSED)
        if self._reader is None:
            self._reader = self._database.open_reader()
        return self._reader
```

Notes for the implementer:
- The writing connection is `client`'s connection on the writer thread: `_transaction` nests `client.connect()` and
  `immediate`, so `DbLeases.read_lease` in `_check_fence` and any `Db*` adapter a body calls over the same client run
  on that connection, inside the job's transaction. Do not open a connection of your own.
- `_waits_long` is touched only on the writer thread. The busy timeout is set inside the retried attempt (not at the
  top of `_drain`), so a failure to connect reaches the job's caller instead of killing the writer thread silently.
- `_forked` and `_FORKED` are used from this task on; `inherit_across_fork` (Task 3) is the only thing that sets
  `_forked`.
- `close` does not close the writing connection itself: the writer thread does, in `_drain`'s `finally`, and
  `writer.join()` waits for that. A store whose writer never started has no writing connection (`open` closed the
  calling thread's).

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/runstore/adapters/test_db_run_store.py -q`
Expected: `45 passed` (38 test functions; the parametrized ones count 2, 3, 2, 2 and 3 rows).

- [ ] **Step 6: Run the three gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all tests pass; `All checks passed!`; `OK: no violations`. If `xarch` lists a `strict:` finding (for
example `pass-through` on `waiting` or a property), follow its `fix:` line without changing behaviour; if it refuses
`_Job`, stop and report it.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runstore/adapters/db_run_store.py tests/modules/runstore/adapters/test_db_run_store.py
git commit -m "runstore: DbRunStore, every write a job on one writer thread under the lease fence (0eefeca7)"
```

---

### Task 2: Batching: coalesced jobs share one transaction, each in its own savepoint

Spec B5's batch path (`_drain` with the held-over job, `_run_batch`, `_transact_batch`); tests `S` 32-43, 47 and
Review Focus 5.

**Files:**
- Modify: `unlit/modules/runstore/adapters/db_run_store.py` (import line, `_Job`, the class docstring, `_drain`, two
  new methods)
- Test: `tests/modules/runstore/adapters/test_db_run_store.py` (append)

**Interfaces:**
- Consumes: Task 1's `DbRunStore`, `_Job`, `_run_alone`, `_transaction`, `_check_fence`; test helpers `_store`,
  `_observe`, `_retry`, `_busy`, `_insert_meta`, `_meta_keys`, `_inserting`, `_deleting_lease`, `_seed_lease`, `_steal`,
  `_writer_threads`, `_Caller`, `_Gate`, `_wait_enqueued`, `_wait_all`; `is_busy(error) -> bool` from
  `unlit/infra/sql/transactions.py`.
- Produces: `_Job.batches -> bool` (property), `DbRunStore._run_batch(batch: list[_Job]) -> None`,
  `DbRunStore._transact_batch(batch: list[_Job]) -> list[tuple[Any, BaseException | None]]`; test helpers `_traced`,
  `_begins`, `_savepoints`, `_coalesced`, `_enqueue_in_order`.

- [ ] **Step 1: Write the failing tests**

Append exactly this to the end of `tests/modules/runstore/adapters/test_db_run_store.py`:

```python


def _traced(store: DbRunStore) -> list[str]:
    statements: list[str] = []
    store.submit(lambda connection: connection.set_trace_callback(statements.append), operation="trace")
    return statements


def _begins(statements: list[str]) -> int:
    return sum(1 for statement in statements if statement == "BEGIN IMMEDIATE")


def _savepoints(statements: list[str]) -> int:
    return sum(1 for statement in statements if statement.startswith("SAVEPOINT"))


def _coalesced(store: DbRunStore, body: Callable[[sqlite3.Connection], object], operation: str = "batch") -> Callable[[], object]:
    return lambda: store.submit(body, operation=operation, coalesce=True)


def _enqueue_in_order(store: DbRunStore, calls: list[Callable[[], object]]) -> list[_Caller]:
    callers: list[_Caller] = []
    for call in calls:
        callers.append(_Caller(call))
        _wait_enqueued(store, len(callers))
    return callers


def test_coalesced_jobs_queued_together_commit_in_one_transaction(tmp_path):
    store = _store(tmp_path)
    statements = _traced(store)
    try:
        with _Gate(store):
            callers = _enqueue_in_order(store, [_coalesced(store, _inserting(f"batch-{n}")) for n in range(3)])
        _wait_all(callers)
        keys = store.read(lambda connection: _meta_keys(connection, "batch-"))
    finally:
        store.close()

    assert [(caller.value, caller.error) for caller in callers] == [(f"batch-{n}", None) for n in range(3)]
    assert keys == ["batch-0", "batch-1", "batch-2"]
    assert _begins(statements) == 2
    assert _savepoints(statements) == 3


def test_no_caller_in_a_batch_returns_before_the_commit(tmp_path):
    b_entered, b_released = threading.Event(), threading.Event()

    def job_b(connection: sqlite3.Connection) -> str:
        _insert_meta(connection, "batch-b")
        b_entered.set()
        assert b_released.wait(TIMEOUT), "job B was never released"
        return "batch-b"

    store = _store(tmp_path)
    try:
        with _Gate(store):
            a, b = _enqueue_in_order(store, [_coalesced(store, _inserting("batch-a")), _coalesced(store, job_b)])
        assert b_entered.wait(TIMEOUT), "job B never started"
        a.thread.join(0.05)
        a_still_waiting = a.thread.is_alive()
        seen_before_commit = store.read(lambda connection: _meta_keys(connection, "batch-"))
        b_released.set()
        _wait_all([a, b])
        keys = store.read(lambda connection: _meta_keys(connection, "batch-"))
    finally:
        b_released.set()
        store.close()

    assert a_still_waiting
    assert seen_before_commit == []
    assert (a.value, a.error) == ("batch-a", None)
    assert (b.value, b.error) == ("batch-b", None)
    assert keys == ["batch-a", "batch-b"]


def test_a_job_that_cannot_batch_runs_alone_in_queue_order(tmp_path):
    store = _store(tmp_path)
    statements = _traced(store)
    try:
        with _Gate(store):
            callers = _enqueue_in_order(store, [
                _coalesced(store, _inserting("order-c1")),
                _coalesced(store, _inserting("order-c2")),
                lambda: store.submit(_inserting("order-p"), operation="plain"),
                _coalesced(store, _inserting("order-c3")),
            ])
        _wait_all(callers)
        keys = store.read(lambda connection: _meta_keys(connection, "order-"))
    finally:
        store.close()

    assert [caller.error for caller in callers] == [None] * 4
    assert keys == ["order-c1", "order-c2", "order-p", "order-c3"]
    assert _begins(statements) == 4


def test_a_coalesced_job_with_after_commit_runs_alone(tmp_path):
    order: list[str] = []

    def first(connection: sqlite3.Connection) -> str:
        order.append("body 1")
        return "one"

    def second(connection: sqlite3.Connection) -> str:
        order.append("body 2")
        return "two"

    store = _store(tmp_path)
    statements = _traced(store)
    try:
        with _Gate(store):
            callers = _enqueue_in_order(store, [
                lambda: store.submit(first, operation="first", coalesce=True, after_commit=lambda: order.append("after_commit 1")),
                _coalesced(store, second),
            ])
        _wait_all(callers)
    finally:
        store.close()

    assert [(caller.value, caller.error) for caller in callers] == [("one", None), ("two", None)]
    assert order == ["body 1", "after_commit 1", "body 2"]
    assert _begins(statements) == 3


def test_close_finishes_a_queued_batch_then_stops(tmp_path):
    store = _store(tmp_path)
    gate = _Gate(store)
    try:
        callers = _enqueue_in_order(store, [_coalesced(store, _inserting(f"closing-{n}")) for n in range(3)])
        closer = _Caller(store.close)
        _wait_enqueued(store, 4)
        gate.release()
        _wait_all([closer, *callers])
    finally:
        gate.release()
        store.close()

    assert [(caller.value, caller.error) for caller in callers] == [(f"closing-{n}", None) for n in range(3)]
    assert closer.error is None
    assert _observe(tmp_path, lambda connection: _meta_keys(connection, "closing-")) == ["closing-0", "closing-1", "closing-2"]
    assert _writer_threads(RUN_A) == []


def test_close_behind_a_lone_coalesced_job_runs_it_then_stops(tmp_path):
    store = _store(tmp_path)
    gate = _Gate(store)
    try:
        (lone,) = _enqueue_in_order(store, [_coalesced(store, _inserting("lone"))])
        closer = _Caller(store.close)
        _wait_enqueued(store, 2)
        gate.release()
        _wait_all([closer, lone])
    finally:
        gate.release()
        store.close()

    assert (lone.value, lone.error) == ("lone", None)
    assert closer.error is None
    assert _observe(tmp_path, lambda connection: _meta_keys(connection, "lone")) == ["lone"]
    assert _writer_threads(RUN_A) == []


def test_a_batch_busy_past_the_budget_fails_every_caller(tmp_path):
    calls: list[int] = []

    def always_busy(connection: sqlite3.Connection) -> None:
        calls.append(1)
        _insert_meta(connection, "budget-b")
        raise _busy()

    store = _store(tmp_path, retry=_retry([]))
    try:
        with _Gate(store):
            a, b = _enqueue_in_order(store, [
                _coalesced(store, _inserting("budget-a"), operation="op_a"),
                _coalesced(store, always_busy, operation="op_b"),
            ])
        _wait_all([a, b])
        after = store.submit(_inserting("budget-after"), operation="after")
        keys = store.read(lambda connection: _meta_keys(connection, "budget-"))
    finally:
        store.close()

    assert isinstance(a.error, StoreBusyError)
    assert b.error is a.error
    assert a.error.operation == "op_a+op_b"
    assert a.error.attempts == RETRY_ATTEMPTS
    assert len(calls) == RETRY_ATTEMPTS
    assert keys == ["budget-after"]
    assert after == "budget-after"


def test_a_failure_outside_every_savepoint_fails_the_whole_batch(tmp_path):
    def job_b(connection: sqlite3.Connection) -> str:
        _insert_meta(connection, "whole-b")
        connection.execute("ROLLBACK")
        return "whole-b"

    store = _store(tmp_path)
    try:
        with _Gate(store):
            a, b = _enqueue_in_order(store, [_coalesced(store, _inserting("whole-a")), _coalesced(store, job_b)])
        _wait_all([a, b])
        after = store.submit(_inserting("whole-after"), operation="after")
        keys = store.read(lambda connection: _meta_keys(connection, "whole-"))
    finally:
        store.close()

    assert isinstance(a.error, sqlite3.OperationalError)
    assert "no such savepoint" in str(a.error)
    assert b.error is a.error
    assert keys == ["whole-after"]
    assert after == "whole-after"


def _raise_value_error(connection: sqlite3.Connection, raised: list[BaseException]) -> None:
    error = ValueError("job B refuses")
    raised.append(error)
    raise error


def _raise_integrity_error(connection: sqlite3.Connection, raised: list[BaseException]) -> None:
    try:
        _insert_meta(connection, "batch-b")
    except sqlite3.IntegrityError as error:
        raised.append(error)
        raise


def _raise_operational_error(connection: sqlite3.Connection, raised: list[BaseException]) -> None:
    try:
        connection.execute("SELECT * FROM no_such_table")
    except sqlite3.OperationalError as error:
        raised.append(error)
        raise


@pytest.mark.parametrize("fail", [
    pytest.param(_raise_value_error, id="value-error"),
    pytest.param(_raise_integrity_error, id="integrity-error"),
    pytest.param(_raise_operational_error, id="operational-error"),
])
def test_a_job_raising_in_a_batch_fails_only_its_own_caller(tmp_path, fail):
    raised: list[BaseException] = []

    def job_b(connection: sqlite3.Connection) -> None:
        _insert_meta(connection, "batch-b")
        fail(connection, raised)

    store = _store(tmp_path)
    statements = _traced(store)
    try:
        with _Gate(store):
            a, b, c = _enqueue_in_order(store, [
                _coalesced(store, _inserting("batch-a")),
                _coalesced(store, job_b),
                _coalesced(store, _inserting("batch-c")),
            ])
        _wait_all([a, b, c])
        keys = store.read(lambda connection: _meta_keys(connection, "batch-"))
    finally:
        store.close()

    assert len(raised) == 1
    assert b.error is raised[0]
    assert (a.value, a.error) == ("batch-a", None)
    assert (c.value, c.error) == ("batch-c", None)
    assert keys == ["batch-a", "batch-c"]
    assert _begins(statements) == 2


@pytest.mark.parametrize("error", [
    pytest.param(LeaseLostError(RUN_A, None), id="lease-lost"),
    pytest.param(KeyboardInterrupt(), id="keyboard-interrupt"),
])
def test_a_base_exception_in_a_batch_reaches_only_its_caller(tmp_path, error):
    def job_b(connection: sqlite3.Connection) -> None:
        _insert_meta(connection, "batch-b")
        raise error

    store = _store(tmp_path)
    try:
        with _Gate(store):
            a, b, c = _enqueue_in_order(store, [
                _coalesced(store, _inserting("batch-a")),
                _coalesced(store, job_b),
                _coalesced(store, _inserting("batch-c")),
            ])
        _wait_all([a, b, c])
        after = store.submit(lambda connection: "still serving", operation="after")
        keys = store.read(lambda connection: _meta_keys(connection, "batch-"))
    finally:
        store.close()

    assert b.error is error
    assert (a.value, a.error) == ("batch-a", None)
    assert (c.value, c.error) == ("batch-c", None)
    assert keys == ["batch-a", "batch-c"]
    assert after == "still serving"


def test_a_busy_job_re_runs_the_whole_batch(tmp_path):
    a_calls: list[int] = []
    b_calls: list[int] = []

    def job_a(connection: sqlite3.Connection) -> str:
        a_calls.append(len(a_calls) + 1)
        _insert_meta(connection, "rerun-a")
        return f"a{len(a_calls)}"

    def job_b(connection: sqlite3.Connection) -> str:
        b_calls.append(len(b_calls) + 1)
        _insert_meta(connection, "rerun-b")
        if len(b_calls) == 1:
            raise _busy()
        return f"b{len(b_calls)}"

    store = _store(tmp_path, retry=_retry([]))
    statements = _traced(store)
    try:
        with _Gate(store):
            a, b = _enqueue_in_order(store, [_coalesced(store, job_a), _coalesced(store, job_b)])
        _wait_all([a, b])
        keys = store.read(lambda connection: _meta_keys(connection, "rerun-"))
    finally:
        store.close()

    assert a_calls == [1, 2]
    assert b_calls == [1, 2]
    assert (a.value, a.error) == ("a2", None)
    assert (b.value, b.error) == ("b2", None)
    assert keys == ["rerun-a", "rerun-b"]
    assert _begins(statements) == 3


def test_outcomes_come_from_the_batchs_final_attempt(tmp_path):
    a_calls: list[int] = []
    b_calls: list[int] = []

    def job_a(connection: sqlite3.Connection) -> str:
        a_calls.append(1)
        _insert_meta(connection, "final-a")
        if len(a_calls) == 1:
            raise ValueError("attempt 1 only")
        return "a2"

    def job_b(connection: sqlite3.Connection) -> str:
        b_calls.append(1)
        _insert_meta(connection, "final-b")
        if len(b_calls) == 1:
            raise _busy()
        return "b2"

    store = _store(tmp_path, retry=_retry([]))
    try:
        with _Gate(store):
            a, b = _enqueue_in_order(store, [_coalesced(store, job_a), _coalesced(store, job_b)])
        _wait_all([a, b])
        keys = store.read(lambda connection: _meta_keys(connection, "final-"))
    finally:
        store.close()

    assert (a.value, a.error) == ("a2", None)
    assert (b.value, b.error) == ("b2", None)
    assert keys == ["final-a", "final-b"]


def test_a_fenced_job_in_a_batch_is_fenced_in_its_own_savepoint(tmp_path):
    store = _store(tmp_path)
    try:
        _seed_lease(tmp_path, "t1", store.project_id)
        store.bind_lease("t1")
        _steal(tmp_path)
        with _Gate(store):
            a, b, c = _enqueue_in_order(store, [
                _coalesced(store, _inserting("fence-a")),
                lambda: store.submit(_inserting("fence-b"), operation="fenced", fenced=True, coalesce=True),
                _coalesced(store, _inserting("fence-c")),
            ])
        _wait_all([a, b, c])
        keys = store.read(lambda connection: _meta_keys(connection, "fence-"))
    finally:
        store.close()

    assert isinstance(b.error, LeaseLostError)
    assert (a.value, a.error) == ("fence-a", None)
    assert (c.value, c.error) == ("fence-c", None)
    assert keys == ["fence-a", "fence-c"]


def test_the_fence_sees_an_earlier_batch_jobs_uncommitted_write(tmp_path):
    store = _store(tmp_path)
    try:
        _seed_lease(tmp_path, "t1", store.project_id)
        store.bind_lease("t1")
        with _Gate(store):
            deleting, fenced = _enqueue_in_order(store, [
                _coalesced(store, _deleting_lease, operation="steal"),
                lambda: store.submit(_inserting("after-steal"), operation="fenced", fenced=True, coalesce=True),
            ])
        _wait_all([deleting, fenced])
        keys = store.read(lambda connection: _meta_keys(connection, "after-steal"))
        leases = store.read(lambda connection: connection.execute("SELECT COUNT(*) FROM run_leases").fetchone()[0])
    finally:
        store.close()

    assert deleting.error is None
    assert isinstance(fenced.error, LeaseLostError)
    assert fenced.error.holder is None
    assert keys == []
    assert leases == 0
```

- [ ] **Step 2: Run the tests to verify the batch ones fail**

Run: `timeout 300 uv run pytest tests/modules/runstore/adapters/test_db_run_store.py -q`
Expected: `10 failed, 52 passed`. The ten failures, all because every job still runs alone:
`test_coalesced_jobs_queued_together_commit_in_one_transaction` (begins 4, savepoints 0),
`test_no_caller_in_a_batch_returns_before_the_commit` (A returned early),
`test_a_job_that_cannot_batch_runs_alone_in_queue_order` (begins 5),
`test_a_batch_busy_past_the_budget_fails_every_caller`, `test_a_failure_outside_every_savepoint_fails_the_whole_batch`,
the three rows of `test_a_job_raising_in_a_batch_fails_only_its_own_caller` (begins 4),
`test_a_busy_job_re_runs_the_whole_batch`, `test_outcomes_come_from_the_batchs_final_attempt`. The other seven new
items (`..._with_after_commit_runs_alone`, `test_close_finishes_a_queued_batch_then_stops`,
`test_close_behind_a_lone_coalesced_job_runs_it_then_stops`, both rows of `..._base_exception_in_a_batch_...`,
`..._fenced_in_its_own_savepoint`, `test_the_fence_sees_...`) already pass: they pin order, `close` and the fence,
which must keep holding once jobs batch.

- [ ] **Step 3: Add batching to the adapter**

In `unlit/modules/runstore/adapters/db_run_store.py`:

(a) Replace the import line

```python
from unlit.infra.sql.transactions import immediate
```

with

```python
from unlit.infra.sql.transactions import immediate, is_busy
```

(b) In `_Job`, after the line `    future: Future = field(default_factory=Future)`, add:

```python

    @property
    def batches(self) -> bool:
        """Whether the job may share a transaction: `coalesce` and no `after_commit`, so `after_commit` still runs
        before the next job starts."""
        return self.coalesce and self.after_commit is None
```

(c) In the `DbRunStore` class docstring, replace

```python
    Every write is one job on the store's single writer thread, run in the order it was submitted, inside a
    `BEGIN IMMEDIATE` transaction that is re-run from its start while SQLite is busy. The calling thread blocks until
    its job's transaction has committed or given up and gets the job's result or exception. Once a token is bound,
```

with

```python
    Every write is one job on the store's single writer thread, run in the order it was submitted, inside a
    `BEGIN IMMEDIATE` transaction that is re-run from its start while SQLite is busy. Jobs that may batch and wait in
    the queue together share one transaction, each inside a savepoint of its own, so one that raises fails only its own
    caller. The calling thread blocks until its job's transaction has committed or given up and gets the job's result
    or exception. Once a token is bound,
```

(d) Replace the whole `_drain` method with:

```python
    def _drain(self) -> None:
        try:
            held: list[_Job | None] = []
            while (job := held.pop() if held else self._jobs.get()) is not None:
                if not job.batches:
                    self._run_alone(job)
                    continue
                batch = [job]
                while not held:
                    try:
                        waiting = self._jobs.get_nowait()
                    except queue.Empty:
                        break
                    if waiting is not None and waiting.batches:
                        batch.append(waiting)
                    else:
                        held.append(waiting)
                if len(batch) == 1:
                    self._run_alone(job)
                else:
                    self._run_batch(batch)
        finally:
            self._client.close()
```

(e) After `_run_alone`, add:

```python
    def _run_batch(self, batch: list[_Job]) -> None:
        operation = "+".join(dict.fromkeys(job.operation for job in batch))
        try:
            outcomes = self._retry.run(lambda: self._transact_batch(batch), operation=operation)
        except BaseException as error:
            for job in batch:
                job.future.set_exception(error)
            return
        for job, (value, error) in zip(batch, outcomes, strict=True):
            if error is None:
                job.future.set_result(value)
            else:
                job.future.set_exception(error)
```

(f) After `_transact`, add:

```python
    def _transact_batch(self, batch: list[_Job]) -> list[tuple[Any, BaseException | None]]:
        outcomes: list[tuple[Any, BaseException | None]] = []
        with self._transaction() as connection:
            for n, job in enumerate(batch):
                savepoint = f"job_{n}"
                connection.execute(f"SAVEPOINT {savepoint}")
                try:
                    self._check_fence(job)
                    value = job.body(connection)
                except BaseException as error:
                    if isinstance(error, sqlite3.OperationalError) and is_busy(error):
                        raise
                    connection.execute(f"ROLLBACK TO {savepoint}")
                    connection.execute(f"RELEASE {savepoint}")
                    outcomes.append((None, error))
                else:
                    outcomes.append((value, None))
                    connection.execute(f"RELEASE {savepoint}")
        return outcomes
```

Notes: the `RELEASE` of a successful job sits outside the `try` on purpose (as `am:390-397`): a raise there, such as
`no such savepoint` after a body ran `ROLLBACK`, is outside every savepoint and fails the whole batch with one object.
The fence runs inside the job's savepoint on the shared connection, so it sees earlier batch jobs' uncommitted writes.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/runstore/adapters/test_db_run_store.py -q`
Expected: `62 passed`.

- [ ] **Step 5: Run the three gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `All checks passed!`; `OK: no violations`.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runstore/adapters/db_run_store.py tests/modules/runstore/adapters/test_db_run_store.py
git commit -m "runstore: DbRunStore batches coalesced jobs in one transaction, a savepoint each (0eefeca7)"
```

---

### Task 3: Fork: an inherited store is inert, every store is tracked weakly, the at-fork hook

Spec B9; tests `S` 48, 49 and the forked-child test (`S` 50; see the departures section, item 2 and 3).

**Files:**
- Modify: `unlit/modules/runstore/adapters/db_run_store.py` (imports, class docstring, `__init__`, new
  `inherit_across_fork`, module tail)
- Test: `tests/modules/runstore/adapters/test_db_run_store.py` (imports, append)

**Interfaces:**
- Consumes: Tasks 1-2's `DbRunStore` and test helpers (`_store`, `_observe`, `_inserting`, `_meta_keys`,
  `_writer_threads`, `_Caller`, `_Gate`, `_wait_enqueued`, `TIMEOUT`, `RUN_A`, `RUN_B`).
- Produces: `DbRunStore.inherit_across_fork() -> None`; module-private `_STORES: weakref.WeakSet[DbRunStore]`,
  `_after_fork_in_child() -> None`, and one `os.register_at_fork(after_in_child=_after_fork_in_child)` call at import.

- [ ] **Step 1: Write the failing tests**

(a) In `tests/modules/runstore/adapters/test_db_run_store.py`, replace the first import lines

```python
import re
import sqlite3
import threading
import time
from collections.abc import Callable
```

with

```python
import gc
import os
import re
import signal
import sqlite3
import threading
import time
import warnings
import weakref
from collections.abc import Callable
```

(b) Append exactly this to the end of the file:

```python


def _answers(connection: sqlite3.Connection) -> bool:
    try:
        return connection.execute("SELECT 1").fetchone()[0] == 1
    except sqlite3.ProgrammingError:
        return False


def test_a_store_is_held_weakly(tmp_path):
    store = _store(tmp_path)
    store.close()
    gone = weakref.ref(store)
    del store
    gc.collect()

    assert gone() is None


@pytest.mark.parametrize("prepare, message, reader_answers", [
    pytest.param(lambda store: None, "inherited across a fork", True, id="never-written"),
    pytest.param(lambda store: store.close(), "closed database", False, id="already-closed"),
])
def test_a_store_inherited_across_a_fork_is_inert(tmp_path, prepare, message, reader_answers):
    store = _store(tmp_path)
    reader = store.read_connection
    try:
        prepare(store)
        store.inherit_across_fork()
        with pytest.raises(sqlite3.ProgrammingError, match=message):
            store.submit(_inserting("inherited"), operation="inherited")
        with pytest.raises(sqlite3.ProgrammingError, match=message):
            store.read(lambda connection: None)
        with pytest.raises(sqlite3.ProgrammingError, match=message):
            store.read_connection
        store.close()
        answers = _answers(reader)
    finally:
        reader.close()

    assert answers is reader_answers
    assert _writer_threads(RUN_A) == []


def _in_forked_child(inherited: DbRunStore, own_path: Path) -> int:
    """What the child does with the parent's store, then with one of its own; 0 when all held."""
    try:
        inherited.submit(_inserting("inherited"), operation="inherited")
    except sqlite3.ProgrammingError as error:
        if "inherited across a fork" not in str(error):
            return 3
    else:
        return 2
    try:
        inherited.read(lambda connection: _meta_keys(connection, "parent"))
    except sqlite3.ProgrammingError:
        pass
    else:
        return 4
    inherited.close()
    own = _store(own_path, RUN_B)
    try:
        own.submit(_inserting("child"), operation="child")
    finally:
        own.close()
    return 0


def _fork(child: Callable[[], int]) -> int:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        pid = os.fork()
    if pid == 0:
        code = 1
        try:
            code = child()
        finally:
            os._exit(code)
    return pid


def _exit_code(pid: int) -> int:
    statuses: list[int] = []
    waiter = threading.Thread(target=lambda: statuses.append(os.waitpid(pid, 0)[1]), daemon=True)
    waiter.start()
    waiter.join(TIMEOUT)
    if waiter.is_alive():
        os.kill(pid, signal.SIGKILL)
        waiter.join(TIMEOUT)
        pytest.fail(f"the forked child {pid} did not exit within {TIMEOUT} s")
    return os.waitstatus_to_exitcode(statuses[0])


def test_a_forked_child_never_waits_on_the_parents_writer(tmp_path):
    parent = _store(tmp_path)
    gate = _Gate(parent)
    try:
        waiting = _Caller(parent.submit, _inserting("parent"), operation="parent")
        _wait_enqueued(parent, 1)
        pid = _fork(lambda: _in_forked_child(parent, tmp_path / "child"))
        gate.release()
        code = _exit_code(pid)
        waiting.wait()
        seen = parent.read(lambda connection: _meta_keys(connection, "parent"))
    finally:
        gate.release()
        parent.close()

    assert code == 0
    assert (waiting.value, waiting.error) == ("parent", None)
    assert seen == ["parent"]
    assert _observe(tmp_path / "child", lambda connection: _meta_keys(connection, "child")) == ["child"]
```

Notes: the child's own store is on `tmp_path / "child" / "data" / "runs.db"`, a second file. Do not point it at the
parent's file: the parent's writer holds a write transaction (the gate) at the moment of the fork, and SQLite's
per-process lock table, copied into the child, then refuses the child every write lock on that file for good
(departures, item 3). `os.kill` here signals only the PID this test forked.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/runstore/adapters/test_db_run_store.py -q`
Expected: `3 failed, 63 passed`: both rows of `test_a_store_inherited_across_a_fork_is_inert` fail with
`AttributeError: 'DbRunStore' object has no attribute 'inherit_across_fork'`;
`test_a_forked_child_never_waits_on_the_parents_writer` fails after about 5 s with "the forked child … did not exit
within 5.0 s" (the child's `submit` enqueues on a writer thread that did not survive the fork and waits forever).
`test_a_store_is_held_weakly` already passes: it pins that `_STORES` will hold stores weakly.

- [ ] **Step 3: Add the fork handling to the adapter**

In `unlit/modules/runstore/adapters/db_run_store.py`:

(a) Replace

```python
import queue
import sqlite3
import threading
```

with

```python
import os
import queue
import sqlite3
import threading
import weakref
```

(b) In the `DbRunStore` class docstring, replace

```python
    calling thread, on a separate read-only connection: they see only committed rows and never wait for a write.
    """
```

with

```python
    calling thread, on a separate read-only connection: they see only committed rows and never wait for a write. A
    store inherited by a forked child process is inert: every write and read raises `sqlite3.ProgrammingError`, and
    `close` touches neither connection, so the child opens a store of its own.
    """
```

(c) In `__init__`, after `        self._forked = False`, add the line

```python
        _STORES.add(self)
```

(d) After the `close` method, add:

```python
    def inherit_across_fork(self) -> None:
        """In a forked child, leave this store inert; a closed store is left as it is.

        The job queue, the writer handle and both locks are replaced, so nothing waits on a thread that did not survive
        the fork or on a lock one of the parent's threads held. The store then counts as closed, as an inherited one:
        every write and read raises `sqlite3.ProgrammingError` naming the fork, and `close` returns without touching
        either connection, which belong to the parent.
        """
        if self._closed:
            return
        self._jobs = queue.SimpleQueue()
        self._writer = None
        self._state_lock = threading.Lock()
        self._reader_lock = threading.Lock()
        self._forked = True
        self._closed = True
```

(e) At the end of the file, after `_open_reader`, add:

```python


_STORES: "weakref.WeakSet[DbRunStore]" = weakref.WeakSet()
"""Every `DbRunStore` constructed in this process, held weakly for the at-fork hook."""


def _after_fork_in_child() -> None:
    for store in list(_STORES):
        store.inherit_across_fork()


os.register_at_fork(after_in_child=_after_fork_in_child)
```

If `xarch check --strict` refuses the module-level `os.register_at_fork` call, the `_STORES` set or the private
`_after_fork_in_child` function, stop and report it to the maintainer; do not work around it.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/runstore/adapters/test_db_run_store.py -q`
Expected: `66 passed`. Run it three times in a row; it must pass each time.

- [ ] **Step 5: Run the three gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass (about 5125 tests); `All checks passed!`; `OK: no violations`.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runstore/adapters/db_run_store.py tests/modules/runstore/adapters/test_db_run_store.py
git commit -m "runstore: a DbRunStore inherited across a fork is inert; the at-fork hook (0eefeca7)"
```

---

### Task 4: The test maps and the README

Spec "The test maps", "Updates to S1 and S2 maps", "`README.md`". Docs only; the gates must stay green.

**Files:**
- Create: `docs/project/engine-test-map/test_writer.md`, `docs/project/engine-test-map/test_store.md`
- Modify: `docs/project/engine-test-map/test_db.md`, `test_leases.md`, `test_events.md`, `test_contention.md`,
  `test_checkpoints.md`, `test_outbox.md`, `README.md`

**Interfaces:**
- Consumes: the final test names of `tests/modules/runstore/adapters/test_db_run_store.py` (alias `S`); the `S`
  numbers below are the spec's numbering, `S` 50 being the forked-child test.
- Produces: nothing code depends on.

`S` numbers to test names (use the names in the map, prefixed `S::`):

| # | test | # | test |
|---|---|---|---|
| 1 | `test_open_registers_the_project_once_per_repo` | 26 | `test_a_write_or_a_read_after_close_raises_programming_error` |
| 2 | `test_open_through_a_symlink_is_the_same_project` | 27 | `test_a_write_from_another_thread_after_close_starts_no_writer` |
| 3 | `test_project_id_and_run_id_are_set_by_the_constructor_and_read_only` | 28 | `test_a_read_does_not_wait_for_a_running_write` |
| 4 | `test_open_creates_nothing_but_the_database` | 29 | `test_a_read_sees_the_callers_own_completed_write` |
| 5 | `test_open_refuses_a_newer_database_and_registers_nothing` | 30 | `test_the_read_connection_is_a_kept_read_only_connection_on_the_same_file` |
| 6 | `test_every_job_runs_on_the_one_writer_thread` | 31 | `test_a_read_does_not_use_the_writer` |
| 7 | `test_no_writer_thread_exists_until_the_first_write` | 32 | `test_coalesced_jobs_queued_together_commit_in_one_transaction` |
| 8 | `test_jobs_run_in_the_order_they_were_submitted` | 33 | `test_no_caller_in_a_batch_returns_before_the_commit` |
| 9 | `test_waiting_counts_the_jobs_queued_behind_the_running_one` | 34 | `test_a_job_that_cannot_batch_runs_alone_in_queue_order` |
| 10 | `test_a_failing_job_fails_only_its_own_caller` | 35 | `test_a_coalesced_job_with_after_commit_runs_alone` |
| 11 | `test_a_base_exception_from_a_job_reaches_its_caller_unchanged` | 36 | `test_close_finishes_a_queued_batch_then_stops` |
| 12 | `test_a_busy_job_is_rolled_back_and_re_run_from_its_start` | 37 | `test_a_batch_busy_past_the_budget_fails_every_caller` |
| 13 | `test_a_job_busy_past_the_budget_raises_store_busy_error` | 38 | `test_a_failure_outside_every_savepoint_fails_the_whole_batch` |
| 14 | `test_an_integrity_error_is_not_retried` | 39 | `test_a_job_raising_in_a_batch_fails_only_its_own_caller` |
| 15 | `test_a_submit_from_inside_a_job_raises_instead_of_deadlocking` | 40 | `test_a_base_exception_in_a_batch_reaches_only_its_caller` |
| 16 | `test_concurrent_submits_all_land` | 41 | `test_a_busy_job_re_runs_the_whole_batch` |
| 17 | `test_the_writer_waits_as_long_for_a_lock_as_runs_database` | 42 | `test_outcomes_come_from_the_batchs_final_attempt` |
| 18 | `test_after_commit_runs_on_the_writer_thread_before_the_next_job` | 43 | `test_a_fenced_job_in_a_batch_is_fenced_in_its_own_savepoint` |
| 19 | `test_an_after_commit_failure_reaches_the_caller_and_keeps_the_commit` | 44 | `test_a_fenced_job_lands_while_its_token_holds_the_lease` |
| 20 | `test_after_commit_does_not_run_when_the_body_fails` | 45 | `test_a_fenced_job_of_a_store_that_lost_its_lease_raises_and_writes_nothing` |
| 21 | `test_close_without_a_write_and_twice_is_safe` | 46 | `test_an_unfenced_job_or_an_unbound_store_writes_whatever_the_lease` |
| 22 | `test_close_lets_already_submitted_jobs_finish` | 47 | `test_the_fence_sees_an_earlier_batch_jobs_uncommitted_write` |
| 23 | `test_close_from_inside_a_job_raises` | 48 | `test_a_store_is_held_weakly` |
| 24 | `test_a_write_racing_close_either_lands_or_raises_programming_error` | 49 | `test_a_store_inherited_across_a_fork_is_inert` |
| 25 | `test_close_stops_the_writer_and_closes_both_connections` | 50 | `test_a_forked_child_never_waits_on_the_parents_writer` |

The five Review Focus tests are `added` rows of `test_writer.md` too:
`test_a_db_adapter_called_in_a_job_joins_its_transaction`,
`test_an_open_that_fails_to_register_leaves_no_connection_open`,
`test_a_base_exception_from_after_commit_reaches_its_caller_and_keeps_the_commit`,
`test_a_read_that_raises_leaves_the_store_readable`, `test_close_behind_a_lone_coalesced_job_runs_it_then_stops`.

- [ ] **Step 1: Confirm the `am` test lists**

Run:

```bash
grep -n "^def test_" /home/mtts/Code/agent-manager-pin/tests/store/test_writer.py | wc -l
grep -n "^def test_" /home/mtts/Code/agent-manager-pin/tests/test_store.py | wc -l
grep -c "^def test_" tests/modules/runstore/adapters/test_db_run_store.py
```

Expected: `85`, `234`, `55`.

- [ ] **Step 2: Write `docs/project/engine-test-map/test_writer.md`**

Create it with exactly this content:

````markdown
# Test map: `am` `tests/store/test_writer.py`

Source: `am` at `74cc2a0`, `tests/store/test_writer.py`. Card `0eefeca7`.

## Findings

1. No application code uses `DbRunStore`, so it has no port; the card whose application code first uses it adds
   `RunStore`. None, by design.
2. `submit`, `read`, `waiting` and `inherit_across_fork` are public (`am`: `_submit`, `_read`, `_jobs.qsize()`,
   `_inherit_across_fork`), so tests reach no private name; later cards' methods call `submit` and `read`. Flagged
   for the maintainer.
3. `bind_lease` comes with this card, because the fence cannot be proved without a bound token; card 03.2.4.4 brings
   the other lease methods. Flagged for the maintainer.
4. The writing connection is the store's `SqliteClient` connection on the writer thread, so a `Db*` adapter called in
   a job joins its transaction (`S::test_a_db_adapter_called_in_a_job_joins_its_transaction`); `am`'s `connection`
   property is not brought over, because that connection may not leave its thread. Its busy wait is set to
   `RunsDatabase`'s 30 s (`S::test_the_writer_waits_as_long_for_a_lock_as_runs_database`); `SqliteClient` turns
   foreign keys on, which `am`'s connection did not (`test_leases.md` and `test_events.md` Finding 3). Flagged for the
   maintainer.
5. `read_connection` opens `RunsDatabase.open_reader()` on the store's file; a store over an in-memory database cannot
   be built, so `am:851`'s `ValueError` has nothing to prove, and `_main_file` is not brought over. Flagged for the
   maintainer.
6. A `COMMIT` that fails leaves the transaction open, because `immediate` commits outside its `try`, in `am` and here:
   the next job's `immediate` then commits that transaction first.
   `S::test_a_failure_outside_every_savepoint_fails_the_whole_batch` proves a failure outside every savepoint at
   `RELEASE` (a body runs `ROLLBACK`, so `RELEASE job_1` raises `no such savepoint`); no test pins the `COMMIT` case.
   Flagged for the maintainer.
7. The at-fork hook is proved by `S::test_a_forked_child_never_waits_on_the_parents_writer`, which forks a real child
   inside the default gate (`uv run pytest -q`); `am` kept it opt-in (`e2e_fake`). It is not a soak test: the soak
   tier may import only `adapters/` and `bootstrap/`, a `DbRunStore` needs `SqliteClient` from `infra/`, and the
   soak litmus sends a one-pass test elsewhere. `inherit_across_fork` and weak tracking are proved without a fork
   (`S::test_a_store_inherited_across_a_fork_is_inert`, `S::test_a_store_is_held_weakly`). `am:2513`'s
   `time.monotonic()` bound on `close` is dropped (no wall-clock assertion). Flagged for the maintainer.
8. `_text`, `_log`, `_node_lines`, `_insert_event` and `_record` sit in `am:35-505` but have no caller until cards
   03.2.4.2, 03.2.4.4 and 03.2.5.1. Those cards.
9. The writer thread is named `unlit-store-writer-<run_id>`. None, by design.
10. `open` takes `now` (the `projects` row's `created_at`) and `projects` (a `DbProjects` over the store's client)
    instead of reading the clock and resolving the path itself. None, by design.
11. Seven source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
12. 38 rows are `left` for cards 03.2.4.2, 03.2.4.4 and 03.2.5.1. Card 03.2.5.1.
13. `DbRunStore` takes `leases` (`DbLeases`), `retry` (`BusyRetry`) and, in `open`, `projects` (`DbProjects`) as
    parameters, because `xarch` lets only `bootstrap/` build an adapter (`parts.adapters.holds.classes.built_by`);
    `retry` has no default. Both must work over the store's `client`. The first card whose application code opens the
    store builds them in `bootstrap/`. Flagged for the maintainer.
14. A child forked while the parent's writer is inside a transaction can never write the parent's `runs.db`: SQLite's
    per-process lock table is copied into the child and never updated there, so the child's `BEGIN IMMEDIATE` waits
    out its busy timeout and fails `database is locked`, even after the parent commits. The same holds in `am`. The
    forked-child test writes the child's own store to a second file. Flagged for the maintainer.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `Store` | `DbRunStore` in `unlit/modules/runstore/adapters/db_run_store.py` |
| `Store.__init__(conn, run_id, project_id)` | `DbRunStore(client, database, leases, retry, run_id, project_id)` (Findings 4, 13) |
| `Store.open(root, run_id)` | `DbRunStore.open(client, database, projects, leases, retry, repo_dir, run_id, now)` (Findings 10, 13) |
| `store_db.open_db` | `RunsDatabase.open_db` |
| `store_projects.resolve` | `DbProjects.register` |
| `store_db.run_with_retry` | `BusyRetry.run` |
| `store_db.immediate`, `store_db.is_busy` | `immediate`, `is_busy` in `unlit/infra/sql/transactions.py` |
| `store_leases.read_lease` | `DbLeases.read_lease` |
| `store_db.open_reader` | `RunsDatabase.open_reader` |
| `_submit`, `_read`, `_jobs.qsize()`, `_inherit_across_fork` | `submit`, `read`, `waiting`, `inherit_across_fork` (Finding 2) |
| `_Job`, `_drain`, `_run_alone`, `_run_batch`, `_transact`, `_transact_batch`, `_check_fence`, `_open_reader`, `_STORES`, `_after_fork_in_child`, `_CLOSED`, `_FORKED` | private, in the same file |
| `connection`, `_main_file` | not brought over (Findings 4, 5) |
| `_text`, `_log`, `_node_lines`, `_insert_event`, `_record` | their cards (Finding 8) |
| the `repo` fixture | `_store` and `_parts` in `S` |
| `_Caller`, `_Gate`, `_wait_enqueued`, `_traced`, `_begins`, `_savepoints`, `_inserting`, `_coalesced`, `_enqueue_in_order`, `_wait_all`, `_busy`, `_insert_meta`, `_meta_keys`, `_writer_threads`, `_main_file_of` | test-local helpers of `S` (`_main_file_of` is `_main_file`) |
| `RETRY_FIRST_PAUSE` monkeypatching | `_retry` in `S`: a `BusyRetry` whose clock never moves and whose sleep records the pause |
| `_STORE_LEAVES`, `_WRITER_MAY_IMPORT`, `_imported_modules`, `_hits`, `_record_tree`, `_project_ids`, `_run`, `_attempt`, `_count`, `_events`, `_take_t1`, `_raise_*` | left with their tests, or reshaped into `S` (`_raise_*` kept as they are) |
| `_in_forked_child`, `FORK_DEADLINE` | `_in_forked_child`, `_fork` and `_exit_code` in `S`, bounded by `TIMEOUT` |

## Tests

`S` is `tests/modules/runstore/adapters/test_db_run_store.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_store_is_defined_in_the_writer_module:77` | left | | source scan of `am`'s package; `xarch check --strict` holds placement and imports (Finding 11) |
| `test_the_store_package_holds_no_code_and_re_exports_nothing:84` | left | | source scan; `xarch check --strict` (Finding 11) |
| `test_writer_imports_only_models_and_the_store_leaves:122` | left | | source scan; `xarch check --strict` (Finding 11) |
| `test_no_store_leaf_imports_the_writer:134` | left | | source scan; `xarch check --strict` (Finding 11) |
| `test_no_caller_reaches_store_through_the_store_package:164` | left | | source scan; `xarch check --strict` (Finding 11) |
| `test_writer_module_docstring_states_a_contract:192` | left | | source scan; `xarch check --strict` (Finding 11) |
| `test_every_source_caller_binds_the_one_store_class:198` | left | | source scan; `xarch check --strict` (Finding 11) |
| `test_store_open_resolves_the_project_once_per_repo:211` | reshaped | `S::test_open_registers_the_project_once_per_repo` | observed through a second client; also the store id and `user_version` (closes `test_db.md` Finding 4) |
| `test_store_open_through_a_symlink_is_the_same_project:231` | reshaped | `S::test_open_through_a_symlink_is_the_same_project` | the count is read through a second client, not `Store.connection` |
| `test_store_project_id_is_read_only_and_set_by_the_constructor:248` | moved | `S::test_project_id_and_run_id_are_set_by_the_constructor_and_read_only` | `run_id` too |
| `test_every_row_the_store_writes_carries_its_project_id:317` | left | | needs every write method and `rebuild_from_events`: card 03.2.5.1 |
| `test_every_job_runs_on_the_one_writer_thread:440` | reshaped | `S::test_every_job_runs_on_the_one_writer_thread` | `submit` for `_submit`; the thread is `unlit-store-writer-…` |
| `test_jobs_run_in_the_order_they_were_enqueued:458` | reshaped | `S::test_jobs_run_in_the_order_they_were_submitted` | `waiting` for `_jobs.qsize()`; keys read with `read` |
| `test_a_failing_job_fails_only_its_own_caller:482` | moved | `S::test_a_failing_job_fails_only_its_own_caller` | |
| `test_a_base_exception_from_a_job_reaches_its_caller_unchanged:516` | moved | `S::test_a_base_exception_from_a_job_reaches_its_caller_unchanged` | rows `lease-lost`, `keyboard-interrupt` |
| `test_a_busy_job_is_rolled_back_and_re_run_from_its_start:532` | reshaped | `S::test_a_busy_job_is_rolled_back_and_re_run_from_its_start` | an injected `_retry` for `RETRY_FIRST_PAUSE`; the one pause is counted |
| `test_a_job_busy_past_the_budget_raises_store_busy_error:555` | reshaped | `S::test_a_job_busy_past_the_budget_raises_store_busy_error` | an injected `_retry` |
| `test_an_integrity_error_is_not_retried:585` | reshaped | `S::test_an_integrity_error_is_not_retried` | an injected `_retry` |
| `test_a_submit_from_inside_a_job_raises_instead_of_deadlocking:603` | reshaped | `S::test_a_submit_from_inside_a_job_raises_instead_of_deadlocking` | the message starts with the inner operation |
| `test_close_without_a_write_and_twice_is_safe:618` | reshaped | `S::test_close_without_a_write_and_twice_is_safe` | `submit` after `close` raises, for `connection.execute` |
| `test_close_lets_already_enqueued_jobs_finish:628` | reshaped | `S::test_close_lets_already_submitted_jobs_finish` | `waiting` for `_jobs.qsize()` |
| `test_close_from_inside_a_job_raises:659` | reshaped | `S::test_close_from_inside_a_job_raises` | `submit` for `_submit` |
| `test_a_write_racing_close_either_lands_or_raises_programming_error:671` | reshaped | `S::test_a_write_racing_close_either_lands_or_raises_programming_error` | `submit` for `_submit` |
| `test_a_read_does_not_wait_for_a_running_write:709` | reshaped | `S::test_a_read_does_not_wait_for_a_running_write` | `read` of `meta` keys for `latest_checkpoint` and `pending_comments` (cards 03.2.4.3) |
| `test_a_read_sees_the_callers_own_completed_write:758` | reshaped | `S::test_a_read_sees_the_callers_own_completed_write` | `submit` and `read` for `save_checkpoint` and `latest_checkpoint` |
| `test_reads_use_the_read_connection_and_writes_the_writing_connection:775` | reshaped | `S::test_the_read_connection_is_a_kept_read_only_connection_on_the_same_file` | the writing connection is read inside a job, for `Store.connection` |
| `test_the_writer_is_not_used_by_reads:806` | left | | `S::test_a_read_does_not_use_the_writer` proves the `read` half; the seven read methods: cards 03.2.4.3, 03.2.4.4, 03.2.5.1 (card 03.2.5.1) |
| `test_close_joins_the_writer_and_closes_both_connections:817` | reshaped | `S::test_close_stops_the_writer_and_closes_both_connections` | the writing connection, taken from a job, reports closed after `close` |
| `test_a_write_or_read_after_close_raises_programming_error:840` | reshaped | `S::test_a_write_or_a_read_after_close_raises_programming_error` | rows `submit`, `read`, `read-connection`; the exact message; `_reader` is not read |
| `test_the_first_read_of_a_store_over_an_in_memory_connection_raises_value_error:851` | left | | no in-memory store can be built (Finding 5) |
| `test_no_writer_thread_exists_until_the_first_write:897` | reshaped | `S::test_no_writer_thread_exists_until_the_first_write` | `read` and `submit` for `latest_checkpoint` and `beat` |
| `test_a_write_from_inside_a_job_raises_instead_of_deadlocking:912` | left | | the guard through `beat`: card 03.2.4.4; `S::test_a_submit_from_inside_a_job_raises_instead_of_deadlocking` proves it through `submit` |
| `test_after_commit_runs_on_the_writer_thread_before_the_next_job:924` | reshaped | `S::test_after_commit_runs_on_the_writer_thread_before_the_next_job` | `bind_lease` in an `after_commit` and a seeded lease row for `take_lease`; a fenced `submit` for `record_story` |
| `test_store_open_creates_nothing_under_runs:968` | reshaped | `S::test_open_creates_nothing_but_the_database` | the `record_run` half is card 03.2.4.2's (`am:982`) |
| `test_every_record_writes_no_journal_file_and_returns_the_committed_line:982` | left | | `record_*`: card 03.2.4.2 |
| `test_a_runs_existing_journal_file_is_left_byte_identical:1005` | left | | `record_*`: card 03.2.4.2 |
| `test_a_journal_path_that_is_a_directory_does_not_stop_a_record:1039` | left | | `record_*`: card 03.2.4.2 |
| `test_a_record_commits_its_event_and_its_row_together:1098` | left | | `record_*`: card 03.2.4.2 |
| `test_a_failed_row_write_leaves_no_event_and_consumes_no_run_seq:1123` | left | | `record_*`: card 03.2.4.2 |
| `test_record_returns_the_line_numbered_by_the_events_table:1147` | left | | `record_*`: card 03.2.4.2 |
| `test_each_run_numbers_its_own_events_from_one:1166` | left | | `record_*`: card 03.2.4.2 |
| `test_a_busy_re_run_of_a_record_writes_one_event_and_one_line:1183` | left | | `record_*`: card 03.2.4.2 |
| `test_a_canceled_status_is_stored_verbatim:1210` | left | | `record_*`: card 03.2.4.2 |
| `test_a_legacy_cancelled_event_is_stored_verbatim:1223` | left | | `record_*`: card 03.2.4.2 |
| `test_coalesced_jobs_queued_together_commit_in_one_transaction:1301` | reshaped | `S::test_coalesced_jobs_queued_together_commit_in_one_transaction` | `_traced` sets the trace inside a job, for `Store.connection` |
| `test_no_caller_in_a_batch_returns_before_the_commit:1322` | reshaped | `S::test_no_caller_in_a_batch_returns_before_the_commit` | the observation before the commit is `read` |
| `test_a_job_that_cannot_batch_runs_alone_in_queue_order:1356` | reshaped | `S::test_a_job_that_cannot_batch_runs_alone_in_queue_order` | `submit` for `_submit` |
| `test_a_coalesced_job_with_after_commit_runs_alone:1381` | reshaped | `S::test_a_coalesced_job_with_after_commit_runs_alone` | `submit` for `_submit` |
| `test_close_finishes_a_queued_batch_then_stops:1420` | reshaped | `S::test_close_finishes_a_queued_batch_then_stops` | `waiting` for `_jobs.qsize()` |
| `test_a_batch_busy_past_the_budget_fails_every_caller:1450` | reshaped | `S::test_a_batch_busy_past_the_budget_fails_every_caller` | an injected `_retry` |
| `test_a_failure_outside_every_savepoint_fails_the_whole_batch:1484` | reshaped | `S::test_a_failure_outside_every_savepoint_fails_the_whole_batch` | a body-run `ROLLBACK` makes `RELEASE` fail, for the monkeypatched `immediate` (Finding 6) |
| `test_a_job_raising_in_a_batch_fails_only_its_own_caller:1553` | reshaped | `S::test_a_job_raising_in_a_batch_fails_only_its_own_caller` | rows `value-error`, `integrity-error`, `operational-error` |
| `test_a_base_exception_in_a_batch_reaches_only_its_caller:1590` | reshaped | `S::test_a_base_exception_in_a_batch_reaches_only_its_caller` | rows `lease-lost`, `keyboard-interrupt` |
| `test_a_busy_job_re_runs_the_whole_batch:1619` | reshaped | `S::test_a_busy_job_re_runs_the_whole_batch` | an injected `_retry` |
| `test_outcomes_come_from_the_batchs_final_attempt:1654` | reshaped | `S::test_outcomes_come_from_the_batchs_final_attempt` | an injected `_retry` |
| `test_a_fenced_job_in_a_batch_is_fenced_in_its_own_savepoint:1687` | reshaped | `S::test_a_fenced_job_in_a_batch_is_fenced_in_its_own_savepoint` | `bind_lease` and a seeded lease row for `take_lease` |
| `test_heartbeat_writes_waiting_together_share_one_transaction:1732` | left | | lease and control writes: card 03.2.4.4 |
| `test_record_jobs_never_batch:1763` | left | | `record_*`: card 03.2.4.2 |
| `test_two_beats_in_one_batch_leave_the_later_heartbeat:1793` | left | | lease and control writes: card 03.2.4.4 |
| `test_a_stale_token_heartbeat_in_a_batch_changes_nothing_and_fails_no_one:1814` | left | | lease and control writes: card 03.2.4.4 |
| `test_heartbeats_racing_records_all_land:1847` | left | | lease and control writes: card 03.2.4.4 |
| `test_a_lost_lease_writes_no_line_no_event_and_no_row:1881` | left | | `S::test_a_fenced_job_of_a_store_that_lost_its_lease_raises_and_writes_nothing` proves the fence half; `take_lease` and `record_story`: card 03.2.4.4 |
| `test_rebuild_from_events_is_one_transaction_without_a_token:1909` | left | | `rebuild_from_events`: card 03.2.5.1 |
| `test_concurrent_record_calls_all_land:1929` | left | | `record_*`: card 03.2.4.2; `S::test_concurrent_submits_all_land` proves the writer half |
| `test_a_busy_re_run_of_take_lease_still_claims_every_key:1953` | left | | lease and control writes: card 03.2.4.4 |
| `test_an_after_commit_failure_reaches_the_caller_and_keeps_the_commit:1985` | reshaped | `S::test_an_after_commit_failure_reaches_the_caller_and_keeps_the_commit` | `submit(after_commit=...)` for the patched `bind_lease` |
| `test_mark_control_handled_writes_one_control_handled_event_with_the_row:2097` | left | | lease and control writes: card 03.2.4.4 |
| `test_mark_control_handled_of_an_unknown_seq_changes_nothing:2128` | left | | lease and control writes: card 03.2.4.4 |
| `test_a_second_mark_control_handled_keeps_the_first_and_writes_no_event:2142` | left | | lease and control writes: card 03.2.4.4 |
| `test_a_failed_control_handled_insert_leaves_the_request_pending:2159` | left | | lease and control writes: card 03.2.4.4 |
| `test_a_first_take_lease_writes_one_lease_acquired_event:2179` | left | | lease and control writes: card 03.2.4.4 |
| `test_a_take_lease_with_no_claims_records_an_empty_claims_list:2213` | left | | lease and control writes: card 03.2.4.4 |
| `test_a_take_over_a_dead_holder_writes_lease_taken_over_naming_it:2225` | left | | lease and control writes: card 03.2.4.4 |
| `test_a_re_take_under_the_same_token_writes_lease_taken_over:2249` | left | | lease and control writes: card 03.2.4.4 |
| `test_a_failed_lease_event_rolls_the_take_back_and_leaves_the_store_unbound:2273` | left | | lease and control writes: card 03.2.4.4 |
| `test_a_busy_re_run_of_take_lease_commits_one_lease_event:2302` | left | | lease and control writes: card 03.2.4.4 |
| `test_a_lease_event_takes_a_run_seq_but_is_no_node_line:2327` | left | | lease and control writes: card 03.2.4.4 |
| `test_the_other_lease_writes_record_no_event:2345` | left | | lease and control writes: card 03.2.4.4 |
| `test_a_take_refused_by_a_live_lease_records_one_claim_conflict:2381` | left | | lease and control writes: card 03.2.4.4 |
| `test_a_take_refused_by_a_held_claim_records_its_key_and_holder:2419` | left | | lease and control writes: card 03.2.4.4 |
| `test_a_failed_claim_conflict_write_is_logged_and_the_refusal_still_raised:2455` | left | | lease and control writes: card 03.2.4.4 |
| `test_a_base_exception_from_the_claim_conflict_job_propagates:2485` | left | | lease and control writes: card 03.2.4.4 |
| `test_every_store_is_tracked_weakly_for_the_fork_hook:2502` | reshaped | `S::test_a_store_is_held_weakly` | the membership in `_STORES` (private) is not read |
| `test_the_at_fork_hook_leaves_every_open_store_inert:2513` | reshaped | `S::test_a_store_inherited_across_a_fork_is_inert` | `inherit_across_fork` called directly, for the patched `_STORES`; rows `never-written`, `already-closed`; no wall-clock bound (Finding 7) |
| `test_a_forked_child_never_waits_on_the_parents_writer:2584` | reshaped | `S::test_a_forked_child_never_waits_on_the_parents_writer` | a gate and a waiting caller, for the held `_state_lock`; in the default gate, not opt-in (Finding 7); the child's own store is a second file (Finding 14) |

Counts: Tests 85, Mapped 39 (moved 3, reshaped 36), Left 46, Added 13.

## Added

- `S::test_open_refuses_a_newer_database_and_registers_nothing`: a file stamped `SCHEMA_VERSION + 1` raises
  `StoreSchemaError` and its bytes are unchanged.
- `S::test_waiting_counts_the_jobs_queued_behind_the_running_one`: `waiting` is 2 behind a gate, 0 after.
- `S::test_concurrent_submits_all_land`: four threads, ten submits each, 40 keys, no error (the writer half of `:1929`).
- `S::test_the_writer_waits_as_long_for_a_lock_as_runs_database`: `PRAGMA busy_timeout` in a job is 30000 (Finding 4).
- `S::test_after_commit_does_not_run_when_the_body_fails`.
- `S::test_a_fenced_job_of_a_store_that_lost_its_lease_raises_and_writes_nothing`: rows `deleted` (`holder is None`),
  `taken-over` (the new holder's row); nothing written; the next unfenced job returns.
- `S::test_an_unfenced_job_or_an_unbound_store_writes_whatever_the_lease`: rows `unfenced-job`, `never-bound`,
  `unbound-again`.
- `S::test_the_fence_sees_an_earlier_batch_jobs_uncommitted_write`: the fence reads on the job's connection, inside its
  savepoint.
- `S::test_a_db_adapter_called_in_a_job_joins_its_transaction`: a `DbLeases` write in a job is undone with the job.
- `S::test_an_open_that_fails_to_register_leaves_no_connection_open`: a refused `projects` insert leaves only
  `runs.db` (no `-wal`, no `-shm`).
- `S::test_a_base_exception_from_after_commit_reaches_its_caller_and_keeps_the_commit`.
- `S::test_a_read_that_raises_leaves_the_store_readable`.
- `S::test_close_behind_a_lone_coalesced_job_runs_it_then_stops`.

`S::test_a_fenced_job_lands_while_its_token_holds_the_lease` is mapped in `test_leases.md`,
`S::test_a_write_from_another_thread_after_close_starts_no_writer` in `test_store.md`, and
`S::test_a_read_does_not_use_the_writer` is named by the `:806` row.
````

- [ ] **Step 3: Recount `test_writer.md`**

Run:

```bash
f=docs/project/engine-test-map/test_writer.md
grep -c "^| \`test_.*:[0-9]*\` | " $f
grep -c "^| \`test_.*\` | moved | " $f
grep -c "^| \`test_.*\` | reshaped | " $f
grep -c "^| \`test_.*\` | left | " $f
grep -c "^- \`S::" $f
```

Expected: `85`, `3`, `36`, `46`, `13`. If a number differs, fix the table (not the expected number), then fix the
`Counts:` line.

- [ ] **Step 4: Write `docs/project/engine-test-map/test_store.md`**

List the rows with:

```bash
grep -n "^def test_" /home/mtts/Code/agent-manager-pin/tests/test_store.py | sed -E 's/^([0-9]+):def (test_[a-zA-Z0-9_]+).*/\2:\1/'
```

That prints 234 `name:line` entries in file order: one table row each, in that order. Read each `am` test (its body,
from its `def` to the next `def test_`) before writing its row. Choose its verdict by the first rule that fits; a test
that fits two takes the card that brings the code its key assertion proves:

1. **Proved here** (`reshaped`): `:2105` → `S::test_close_stops_the_writer_and_closes_both_connections` (note: "the
   writing connection, taken from a job, reports closed once the writer thread has ended; the spy on `Store._conn.close`
   is not carried"), `:2180` → `S::test_a_write_from_another_thread_after_close_starts_no_writer`.
2. **Writer half proved here, the rest a sibling's** (`left`, note "`S::<test>` proves the writer half; card 03.2.x.y"):
   `:103`, `:244`, `:1992`, `:2118`, `:2142`, `:2154`, `:5409` → card 03.2.4.2; `:4656`, `:5091`, `:5110`, `:5569`,
   `:5588`, `:5791` → card 03.2.4.4; `:2047`, `:2165`, `:2245`, `:4765`, `:4815`, `:4843`, `:4879`, `:5303`, `:6390` →
   card 03.2.5.1. The `S` test is the one proving the same writer property: `S` 10 (a raising job fails only its
   caller and the writer serves on), `S` 6 (jobs run on the writer thread), `S` 26/27 (closed store), `S` 45 (lost
   lease), `S` 46 (unbound), `S` 44 (bound commits), `S` 16 (concurrent submits), `S` 28-29 (reads see committed rows).
   These rows count `Left`.
3. **A sibling's code** (`left`, note exactly `card 03.2.x.y`, preceded by the bucket letter): a test whose key
   assertion needs a `record_*` method (R) → `R; card 03.2.4.2`; `save_checkpoint`, the checkpoint readers or the
   comment methods through the store (C) → `C; card 03.2.4.3`; `take_lease`, `release_claims`, `beat`,
   `close_window`, `release_lease`, `adopt_lease`, `set_lease_holder`, `pending_controls`, `mark_control_handled` (L)
   → `L; card 03.2.4.4`; `load_run`, `rebuild_from_events`, `replay_events` (B), `store/queries.py` reached through
   recorded runs (Q), or `store/replay.py`'s `diverging` (the 14 tests that call it) → `B; card 03.2.5.1`,
   `Q; card 03.2.5.1`, `diverging; card 03.2.5.1`. When it needs several, the last of those cards.
4. **Already proved by an S1 or S2 card**: each test of `store/db.py`'s schema, `immediate` or
   `open_db_for_reading` (`:4010`, `:4049`, `:6459`, `:6479`, `:6494`, `:6518` and the schema tests `:2479`,
   `:2672`, `:2781`, `:3396`, `:4926`, `:4965`, `:5454`, `:5494`, `:4033`), and of `store/leases.py` and
   `store/checkpoints.py` directly (`:4429`, `:4460`, `:4495`, `:4979`). Find the `unlit` test that proves the same
   thing: search `tests/modules/runstore/` (`grep -rn "def test_" tests/modules/runstore/`) and the maps
   `test_db.md`, `test_leases.md`, `test_checkpoints.md` for the `am` behaviour. Write `moved` (same shape) or
   `reshaped` with that test as `T::<name>` (or `R::`, `D::`, … with the alias declared at the top of `## Tests`). If
   none proves it, write `left` and add it to Finding 4.
5. **Not brought over** (`left`, the reason, no card): the migrations of an existing database (`:2584`, `:2708`,
   `:2833`, `:2886`, `:2899`, `:2916`, `:3745`, `:4397`, `:5466`) → "migrates an existing `am` database; migration is
   not brought over (design l. 100-101)"; `:5243` → "`_checkpoint_from_row` without floor columns: private, dropped
   by card `2e6e336b`"; `:1406` and `:4754` → "a source scan / the soak-mark check: `xarch` and this repository's
   tiers hold it".

The file has this content, with the 234 rows in the table:

````markdown
# Test map: `am` `tests/test_store.py`

Source: `am` at `74cc2a0`, `tests/test_store.py`. Card `0eefeca7`.

## Findings

1. The fence, the closed store and the writer thread are proved through `submit` (`S` 10, 26, 27, 44-46), not
   through `record_*`, `save_checkpoint`, `enqueue_comment` or `rebuild_from_events`. Cards 03.2.4.2-03.2.5.1.
2. `:2105` spied `Store._conn.close`; `S::test_close_stops_the_writer_and_closes_both_connections` proves the writing
   connection is closed by the writer thread before it ends (the thread is joined, then the connection reports
   closed). None, by design.
3. Every row of a sibling's code is `left` with its card; card 03.2.5.1 closes the file. Card 03.2.5.1.
4. Tests of `store/db.py`, `leases.py` or `checkpoints.py` with no `unlit` proof found: <the `am` names and lines,
   one per line, each with what is unproved and "Card 03.2.5.1"; or the words "None found.">

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `Store` and its methods | as in [test_writer.md](test_writer.md#where-each-name-went) |
| `_writer_serves` | a following `submit` that returns |
| `_SpyingConnection` | `S::test_close_stops_the_writer_and_closes_both_connections`'s closed-connection check |
| `stores`, `_alive`, `_dead`, `_record_full_run`, `_record_one_subtask`, `_plant_raw_payload`, `_raw_sql` | left with their tests |

## Tests

`S` is `tests/modules/runstore/adapters/test_db_run_store.py`; <one line per further alias used in rule 4, for
example `T` is `tests/modules/runstore/adapters/test_db_leases.py`>. Buckets of `left` rows: R `record_*`, C
checkpoints and comments through the store, L lease and control methods, B `load_run`/`rebuild_from_events`/
`replay_events`, Q `store/queries.py` through recorded runs.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `<name>:<line>` | <verdict> | <`S::…` / `T::…` or empty> | <note> |

Counts: Tests 234, Mapped <n>, Left <n>, Added 0.
````

The two `<…>` slots in Findings 4 and the alias line are filled from what rule 4 finds; every other line is written
as shown. Nothing else in the file is left in angle brackets.

- [ ] **Step 5: Recount `test_store.md`**

Run:

```bash
f=docs/project/engine-test-map/test_store.md
grep -c "^| \`test_.*:[0-9]*\` | " $f
grep -cE "^\| \`test_.*\` \| (moved|reshaped) \| " $f
grep -c "^| \`test_.*\` | left | " $f
grep -c "<" $f
```

Expected: `234`; Mapped = 2 plus the rule-4 rows found; Left = 234 minus Mapped; `0` angle brackets except inside
backticked code (check any hit by eye). Write the numbers into the `Counts:` line.

- [ ] **Step 6: Update the S1 and S2 maps**

(a) `docs/project/engine-test-map/test_db.md`, Finding 4: replace its text (from `4. \`DbProjects\` runs on` to
`… reaches \`DbProjects\`.`) with:

```markdown
4. `DbProjects` runs on a `SqliteClient` (with `Migration(1, RUN_PROJECTS)` in its tests), while `runs.db` is opened
   by `RunsDatabase`. Closed by card `0eefeca7`: `DbRunStore.open` registers through `DbProjects` on the file
   `RunsDatabase.open_db` created and stamped (`test_db_run_store.py::test_open_registers_the_project_once_per_repo`).
```

Finding 11: replace its text with:

```markdown
11. `BusyRetry` and `immediate` are used by `DbRunStore` (card `0eefeca7`), which takes the `BusyRetry` it is given;
    `read_snapshot` still has no user, and no `bootstrap/` code builds `BusyRetry` yet: the first card whose
    application code opens the store. None, by design.
```

(b) `docs/project/engine-test-map/test_leases.md`: replace the row

```markdown
| `test_fence_reads_the_lease_through_store_leases:710` | left | | the same spy; the fence is the writer card's (Finding 4) |
```

with

```markdown
| `test_fence_reads_the_lease_through_store_leases:710` | reshaped | `test_db_run_store.py::test_a_fenced_job_lands_while_its_token_holds_the_lease` | the fence reads `DbLeases.read_lease` inside the job's transaction, as `test_a_fenced_job_of_a_store_that_lost_its_lease_raises_and_writes_nothing` and `test_the_fence_sees_an_earlier_batch_jobs_uncommitted_write` also show; the spy is not carried |
```

Replace Finding 4 with:

```markdown
4. `am:431`'s check that `Store.pending_controls` returns what the leaf returns (card 03.2.4.4) and `am:670`'s
   eighteen delegation ids (cards 03.2.4.3, 03.2.4.4) are not proved: those `Store` methods are not brought over yet.
   Card 03.2.4.4.
```

Replace Finding 5 with:

```markdown
5. `LeaseLostError` is raised by `DbRunStore`'s fence. Closed by card `0eefeca7`
   (`test_db_run_store.py::test_a_fenced_job_of_a_store_that_lost_its_lease_raises_and_writes_nothing`).
```

If the file has a counts line, set it to Tests 28, Mapped 22, Left 6, Added 20.

(c) `docs/project/engine-test-map/test_events.md`, Finding 4: replace with:

```markdown
4. No test proves `DbEvents` on the writer's connection, which is `DbRunStore`'s `SqliteClient` connection on the file
   `RunsDatabase` opened (card `0eefeca7`). This joins `test_db.md` Finding 4. Card 03.2.4.2 (the first `DbEvents`
   caller in the writer) and card 03.2.5.1 (`load_run`, `replay_events`).
```

(d) `docs/project/engine-test-map/test_contention.md`, Finding 1: replace the last sentence ("Closed by the card that
brings over `store/writer.py`, which re-runs these four cases through the `Store`.") with:

```markdown
   The writer's connection is now `DbRunStore`'s `SqliteClient` connection on the file `RunsDatabase` opened (card
   `0eefeca7`). Card 03.2.4.2 (the `record_*` writes, `run_seq` and the event line) and card 03.2.5.1 (`load_run`,
   `replay_events`) re-run these cases through the store.
```

(e) `docs/project/engine-test-map/test_checkpoints.md`, Finding 4: replace "The card that brings over
`store/writer.py`." with "`DbRunStore` is brought over by card `0eefeca7` without them. Card 03.2.4.3."

(f) `docs/project/engine-test-map/test_outbox.md`, Finding 4: replace "The card that brings over `store/writer.py`." with
"`DbRunStore` is brought over by card `0eefeca7` without it. Card 03.2.4.3."

- [ ] **Step 7: Update `README.md`**

In `docs/project/engine-test-map/README.md`:

(a) Milestone 2 table: change the `test_leases.md` row to
`| [test_leases.md](test_leases.md) | \`tests/store/test_leases.py\` | \`67ce9cf4\`, \`0eefeca7\` | 28 | 22 | 6 | 20 |`
and add after the `test_outbox.md` row:

```markdown
| [test_writer.md](test_writer.md) | `tests/store/test_writer.py` | `0eefeca7` | 85 | 39 | 46 | 13 |
| [test_store.md](test_store.md) | `tests/test_store.py` | `0eefeca7` | 234 | <Mapped from Step 5> | <Left from Step 5> | 0 |
```

(write the two numbers from Step 5; no angle brackets stay).

(b) Milestone 2 findings, reworded (keep each item's link line as it is):
- 13 → "13. `DbProjects` on a `RunsDatabase` file is proved through `DbRunStore.open`. Closed by card `0eefeca7`."
- 20 → "20. `DbRunStore` uses `BusyRetry` and `immediate` (card `0eefeca7`); `read_snapshot` has no user yet, and no
  `bootstrap/` code builds `BusyRetry`: the first card whose application code opens the store. None, by design."
- 21 → "21. The contention tests run on raw SQL, not the store: `run_seq`, the mirrored event line, the journal's node
  seqs, `load_run` and `replay_events` after a retry or a crash are not proved. Cards 03.2.4.2 and 03.2.5.1."
- 35 → "35. No test proves `DbEvents` on the writer's connection; this joins item 13 above. Cards 03.2.4.2 and
  03.2.5.1."
- 41 → "41. `Store`'s `pending_controls` comparison and its eighteen delegations are left; the fence read is proved
  through `DbRunStore`. Card 03.2.4.4."
- 42 → "42. `LeaseLostError` is raised by `DbRunStore`'s fence. Closed by card `0eefeca7`."
- 48 → "48. `Store`'s checkpoint readers are not compared with `DbCheckpoints`'s: they are not brought over yet.
  Card 03.2.4.3."
- 54 → "54. `Store.pending_comments` is not compared with `DbOutbox`'s: it is not brought over yet. Card 03.2.4.3."

(c) After item 57 and its link line, add a **test_writer.md** block (items 58-71, one per Finding 1-14 of
`test_writer.md`, each one line summarising it, with its closing words copied, and a link line
`[test_writer.md, Finding N](test_writer.md#findings)`), then a **test_store.md** block (items 72-75, one per Finding
1-4 of `test_store.md`, same form). Example of the first:

```markdown
**test_writer.md**

58. No application code uses `DbRunStore`, so it has no port; the first card whose application code uses it adds
    `RunStore`. None, by design. [test_writer.md, Finding 1](test_writer.md#findings)
```

(d) *Not yet brought over*, the sentence under the source table: after "`store/outbox.py` in full," add
"`store/writer.py` in part (the writer core, `:35-505` less `_text`, `_log`, `_node_lines`, `_insert_event`,
`_record`, `_main_file` and `connection`, plus `bind_lease` and the at-fork hook)," — `store/writer.py` stays in the
milestone-2 row of the source table.

- [ ] **Step 8: Check the docs for leftovers**

Run:

```bash
grep -n "<Mapped\|<Left\|<the \`am\`\|<one line" docs/project/engine-test-map/*.md
grep -n "card that brings over \`store/writer.py\`" docs/project/engine-test-map/*.md
```

Expected: the first prints nothing. The second prints nothing in `test_db.md`, `test_leases.md`, `test_events.md`,
`test_contention.md`, `test_checkpoints.md`, `test_outbox.md` and the README items this task reworded (any remaining
hit elsewhere belongs to another card; leave it and mention it in the commit body).

- [ ] **Step 9: Run the three gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `All checks passed!`; `OK: no violations`.

- [ ] **Step 10: Commit**

```bash
git add docs/project/engine-test-map/
git commit -m "Engine test map: test_writer.md, test_store.md, their rows and findings; S1/S2 maps re-pointed (0eefeca7)"
```

---

## Self-review (done by the planner)

- **Spec coverage.** B1 (surface; changed per departure 1) Task 1; B2 `open` Task 1 (S 1, 2, 4, 5, RF 2); B3 Task 1
  (S 3); B4 `submit` Task 1 (S 6-8, 15, 16); B5 alone path Task 1 (S 10-14, 17-20, RF 1, 3), batch path Task 2 (S
  32-43, RF 5); B6 fence Tasks 1-2 (S 18, 43-47); B7 reads Task 1 (S 9, 28-31, RF 4); B8 close Task 1 (S 21-27); B9
  fork Task 3 (S 48-50); error table: every row has a test (newer file S 5; submit/close in a job S 15, 23; after
  close S 26-27; inherited S 49; body raises S 10-11, 39-40; busy S 12-13, 37, 41; non-busy S 14, 39; lost lease S
  45; `after_commit` raises S 19, RF 3; outside every savepoint S 38). Maps and README Task 4.
- **Placeholders.** The only angle-bracket slots are in `test_store.md`'s Finding 4 and alias line and the README's
  two counts, each filled from a named step's output and checked by Step 8.
- **Type consistency.** `DbRunStore(client, database, leases, retry, run_id, project_id)` and
  `open(client, database, projects, leases, retry, repo_dir, run_id, now)` are used the same in the adapter, `_open`,
  test 3 and the adapter-join test; `_store(tmp_path, run_id=RUN_A, retry=None)` everywhere.
- **Verified.** The planner ran the finished adapter and test file in a scratch copy: `66 passed` for the file
  (stable over three runs), `5125 passed` for `uv run pytest -q`, `ruff check` and `xarch check --strict` clean; Task 1
  alone `45 passed` and clean; Task 2's ten RED tests are exactly those listed; dropping `client.close()` from `open`
  fails `test_an_open_that_fails_to_register_leaves_no_connection_open`.
<!-- task-pipeline: validated -->
