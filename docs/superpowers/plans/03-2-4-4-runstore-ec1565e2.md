# 03.2.4.4 runstore: leases through the writer, and the live control — spec

Card `ec1565e2`, milestone 2 (`runstore`) of phase 03, the fourth subtask of story S4 (`723935b0`). Built on cards
03.2.4.1 (`0eefeca7`, the writer core and `bind_lease`), 03.2.4.2 (`fcd8d458`, `record_*`), 03.2.4.3 (`8842d47a`,
checkpoints and comments) and 03.2.2.3 (`67ce9cf4`, `DbLeases`), all done. Parent design:
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited as *design*, by line). Source: `am` at `74cc2a0`,
the read-only checkout `/home/mtts/Code/agent-manager-pin` (cited as `am:<path>:<line>`; `writer.py` is
`src/agent_manager/store/writer.py`, `control.py` is `src/agent_manager/control.py`). Never edited, imported or
installed.

Sibling card named in `left` rows: **03.2.5.1** (`599ac420`, `load_run`, `rebuild_from_events`, `replay_events`,
`_node_lines`).

## Intent

Two things come over, unchanged in what they do.

1. **The lease and control methods of the store** (`writer.py:930-1160`). `DbRunStore` gains `take_lease` (with its
   private `_record_claim_conflict`), `release_claims`, `beat`, `close_window`, `release_lease`, `adopt_lease`,
   `set_lease_holder`, `pending_controls` and `mark_control_handled` (`bind_lease` is already there). Each writer is
   one job on the writer thread that calls `DbLeases` inside the job's transaction; `take_lease` and
   `mark_control_handled` insert their live event in the same transaction; `pending_controls` reads on the read
   connection. The SQL is the one `DbLeases` already holds (card 03.2.2.3); none of it is rewritten.
2. **The live control** (`control.py`, 338 lines): `pid_alive`, `lease_is_live`, `card_claim`, `branch_claim`,
   `Lease` (a context manager with a daemon heartbeat thread, `hand_off`, `adopt`), `apply_pending`, `watch`,
   `controlled`, and the three constants. The process check, the host name, the clock and the token source are
   injected, never read ambiently.

The card also creates the test map `docs/project/engine-test-map/test_control.md` (40 rows), closes the `left` rows
reading `card 03.2.4.4` in `test_writer.md` and `test_store.md`, and the findings that point at this card in those
maps, in `test_leases.md` and in `README.md`.

## Inherited constraints

| Constraint | Source |
|---|---|
| `runstore` takes `store/*` except `legacy`, and `control` (leases, heartbeat, control requests); the writer thread, the lease fence and savepoint batching are carried as they are | design §6 l. 144 |
| A move may change layout, never behaviour; a split moves code, never changes what it does | design §6 l. 161-162; card |
| Pure code goes to `domain/` or `application/logic/`; code that touches the outside goes to `adapters/` behind a port; code that reads a file, the clock or the environment is not pure | design §6 l. 138-140; card |
| The engine speaks as `unlit` where a person, an agent or a repository sees text: `am-lease-heartbeat` becomes `unlit-lease-heartbeat`; `am run --detach`, `am pause`, `am cancel` in docstrings become `unlit ...`; no other word changes | design §5 l. 112-116; card |
| The event line and its ten kinds with `gseq`, and the envelope, are frozen. `lease_acquired`, `lease_taken_over`, `claim_conflict`, `control_handled` are already `EventKind`s (`domain/journal.py:15-19`) and are live, non-node events: `EventKind` is untouched | design §3 l. 66-68; card |
| A port lands only in the card whose own application code first uses it; the dead-code guard refuses a port no other file names, and a read port needs a `Fake<Port>` | card; `docs/project/testing.md` §6 |
| Only `bootstrap/` may build an adapter (`parts.adapters.holds.classes.built_by`): nothing here builds a `LocalProcesses`, a `SystemClock` or a `RandomIds` as a default | `test_writer.md` Finding 13 |
| Adapters may import `application/ports/`, `domain/`, `kernel/`, `infra/`, any `contract/`, and their own part; never `application/logic/` | profile `parts.adapters.imports.may` (`xarch where`) |
| No function of `domain/` or `application/logic/` calls a parameter annotated as a callable | profile `guards.no-callbacks` |
| `pydantic`, `pygents`, `grafo` are not imported here | design §6 l. 152-154; card |
| No `#` comments; contract-only docstrings (no card ids such as `card aff9fdbf`, no `am` spec pointers such as `C2`, `X5`, `M9`); every guard on; the profile not loosened | design §3 l. 60; card |
| Tests reshaped into this repository's tiers; no private names; nothing skipped or xfailed; no wall-clock assertion (a test counts work or uses an injected clock; a timeout only bounds a broken test) | design §7 l. 177-181; card |
| The test map: every `am` test of the code brought over, against the `unlit` test or `left` with the reason; an unproved behaviour is a finding | design §7 l. 186-191; card |
| `tests/scenario/` is frozen | design §7 l. 192; card |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, green at the end of this card | design §3 l. 54-56; card |

## Placement (verified with `uv run xarch where`)

| What | Goes to | Its test (tier) |
|---|---|---|
| the nine store methods and `_record_claim_conflict` | `unlit/modules/runstore/adapters/db_run_store.py` (modified) | `tests/modules/runstore/adapters/test_db_run_store.py` (unit) |
| `pending_controls(..., *, connection=None)` | `unlit/modules/runstore/adapters/db_leases.py` (modified) | `tests/modules/runstore/adapters/test_db_leases.py` (unit) |
| `lease_is_live` as `LeaseRow.is_live`, and `LEASE_STALE_SECONDS` | `unlit/modules/runstore/domain/lease_row.py` (modified) | `tests/modules/runstore/domain/test_lease_row.py` (unit) |
| `card_claim`, `branch_claim` | `unlit/modules/runstore/domain/claim_keys.py` (new) | `tests/modules/runstore/domain/test_claim_keys.py` (unit) |
| `pid_alive`, the host name and this process's pid: `LocalProcesses` | `unlit/modules/runstore/adapters/local_processes.py` (new) | `tests/modules/runstore/adapters/test_local_processes.py` (unit) |
| `Lease`, `apply_pending`, `watch`, `controlled`, `HEARTBEAT_SECONDS`, `CONTROL_POLL_SECONDS`, `_logged_if_busy` | `unlit/modules/runstore/adapters/live_control.py` (new) | `tests/modules/runstore/adapters/test_live_control.py` (unit) |
| the two-process lease race | — | `tests/soak/runstore/test_lease_race.py` (soak, new; not in `pytest -q`, `pyproject.toml` `norecursedirs`) |

Why this placement (Calls 1-3 below): `Lease`, `watch` and `controlled` run threads and an event loop around
`DbRunStore`; they are not a use case with a `Result`, so they are not a service, and the controller has nothing to
map. Being adapters, they cannot import `application/logic/`, so the liveness rule they need lives on the value it
judges, `LeaseRow`, in `domain/`. No application code uses any of it yet, so no port is added (card rule). Run
`uv run xarch where` on each path before creating or editing it. Nothing goes to `application/`, `contract/`,
`kernel/`, `infra/` or `bootstrap/`.

## Behaviour

### B1. `DbLeases.pending_controls` takes a connection

```python
def pending_controls(self, run_id: str, token: str, *, connection: sqlite3.Connection | None = None) -> list[ControlRow]
```

With `connection` given, the query runs on it; the client's connection is not opened or touched, and the given one is
neither committed, rolled back nor closed. Without it, it behaves exactly as today; every existing test of
`test_db_leases.py` passes unchanged. No other `DbLeases` method changes.

### B2. The store's lease writers (`writer.py:941-1137`)

None is fenced (`am`'s `_submit` default, kept: `submit`'s `fenced` defaults to `False`). None returns before its
transaction committed. Every one touches only this store's `run_id`, and every one but `take_lease` touches only
rows whose token matches; any other token is a silent no-op.

| Method | The job | Batches (`coalesce=True`) | After commit |
|---|---|---|---|
| `take_lease(*, token, pid, host, now, is_live: Callable[[LeaseRow], bool], claims: Iterable[str] = ()) -> LeaseTake` | `leases.take_lease(run_id, project_id=..., token=..., pid=..., host=..., now=..., is_live=..., claims=keys)` then one event (below) | no | `bind_lease(token)` |
| `release_claims(token) -> None` | `leases.release_claims(run_id, token)` | no | — |
| `beat(token, now) -> None` | `leases.beat(run_id, token, now)` | yes | — |
| `close_window(token) -> None` | `leases.close_window(run_id, token)` | yes | — |
| `release_lease(token) -> None` | `leases.release_lease(run_id, token)` | no | — |
| `adopt_lease(token) -> LeaseRow` | `leases.read_lease(run_id)`; `None` or another token raises `LeaseLostError(run_id, current)`; else returns it | no | `bind_lease(token)` |
| `set_lease_holder(token, *, pid, host) -> None` | `leases.set_lease_holder(run_id, token, pid=..., host=...)` | yes | — |
| `mark_control_handled(seq, now) -> None` | `leases.mark_control_handled(run_id, seq, now)`; when it returns a row, one `control_handled` event | no | — |

`operation` is the method's name. `take_lease`:

- `claims` is read once, into a tuple, before the job is submitted, so a busy re-run (or a generator) claims every
  key.
- One transaction: a live lease under another token raises `LeaseHeldError`; else the first key another run of this
  project holds under a live lease raises `ClaimHeldError`; only then the lease (window open, acquired and beating at
  `now`) and every claim are upserted and one event inserted:
  - nothing displaced: `lease_acquired`, payload `{"token", "pid", "host", "claims": [keys in the order given]}`;
  - otherwise (a dead holder, or a re-take under the same token): `lease_taken_over`, payload `{"token", "pid",
    "host", "displaced": {"pid", "host", "heartbeat_at": iso(displaced.heartbeat_at)}}`, with no `claims` key.
- The event is a live event of this run (`source "live"`, the store's `project_id`, `run_seq` one past the run's
  highest, no story, card, phase or attempt), stamped by the store's clock read inside the job. It is not a node
  line: `DbEvents.run_lines` does not list it, but it spends a `run_seq`, so the next `record_*` is numbered after it.
- Any raise rolls all of it back, spends no `run_seq`, and leaves the bound token as it was. On success the store is
  bound to `token` after the commit and before any other job runs. The returned `LeaseTake` carries the new
  `LeaseRow` and the `displaced` row or `None`.
- A refusal (`LeaseHeldError` or `ClaimHeldError`) is then recorded by `_record_claim_conflict` as a second,
  unfenced job, operation `claim_conflict`, inserting one `claim_conflict` event, payload `{"key": the refused key or
  None for a live lease, "holder_run", "holder_pid", "holder_host"}`; then the very exception object the take raised
  is raised. If that job raises an `Exception` (a `StoreBusyError`, a disk error), it is logged as one `WARNING` on
  the logger `unlit.modules.runstore.adapters.db_run_store` (`logging.getLogger(__name__)`) whose message names the
  run and the failure, with `exc_info`, and the refusal is still raised. A `BaseException` that is not an
  `Exception` propagates instead.

`mark_control_handled`: only a pending request is marked; an unknown `seq`, or one already handled, changes nothing
and writes no event, so the first `handled_at` stands. The event payload is `{"command", "control_seq": seq,
"handled_at": iso(now)}`; its `ts` is the store's clock read in the job. If the event insert raises, the mark is
rolled back with it and the request stays pending.

Coalesced writes (`beat`, `close_window`, `set_lease_holder`) waiting together in the queue share one transaction,
each in its own savepoint, in queue order (the later beat wins); a stale-token write in the batch changes nothing and
fails no one. A `record_*` never batches with them.

### B3. `pending_controls(token) -> list[ControlRow]` (`writer.py:1110-1114`)

`read(lambda connection: leases.pending_controls(run_id, token, connection=connection))`: this run's unhandled
requests addressed to `token`, in `seq` order, on the calling thread and the read connection. It never waits for a
job, never starts the writer, and from inside a job sees only committed rows. After `close` it raises
`sqlite3.ProgrammingError("Cannot operate on a closed database.")`.

### B4. Errors of the store methods, in one place

| Condition | Outcome |
|---|---|
| `take_lease` while another token's lease is live (by `is_live`) | `LeaseHeldError(holder)`; no lease, claim or `lease_*` event; one `claim_conflict` event (`key: None`); bound token unchanged |
| `take_lease` naming a key another run of this project holds under a live lease | `ClaimHeldError(key, holder)` for the first such key in the order given; nothing of the take written (all or nothing, earlier keys included); one `claim_conflict` event naming that key |
| the `claim_conflict` job raises an `Exception` | one `WARNING` logged with `exc_info`; the refusal is raised, the same object |
| the `claim_conflict` job raises a non-`Exception` `BaseException` | that exception propagates |
| the `lease_*` event insert raises | that exception; nothing written; no `run_seq` spent; the store unbound if it was |
| `adopt_lease` of a token that does not hold the run | `LeaseLostError(run_id, holder)`, `holder` the row in place or `None`; the store stays as bound as it was |
| `mark_control_handled`'s event insert raises | that exception; the request stays pending; no event |
| any of them busy | the whole job re-run (the claims tuple reused, the clock read again); past the budget `StoreBusyError` naming the operation, nothing committed |
| any of them on a closed store, or one inherited across a fork | `sqlite3.ProgrammingError` (`_CLOSED` / `_FORKED` text); no writer started |
| any writer called from inside a job | `RuntimeError` whose text starts `"<operation>: a Store write was submitted"` |
| any write of a store bound to a token that lost the lease | the lease writers are unfenced and write as above (a stale token is a no-op); fenced writes (`record_*`, checkpoints, comments) raise `LeaseLostError` as before |

### B5. The liveness rule and the claim keys (`control.py:39-40`, `:69-90`)

```python
LEASE_STALE_SECONDS = 30.0

class LeaseRow:
    def is_live(self, *, now: datetime, here: str, pid_alive: bool, stale_after: float = LEASE_STALE_SECONDS) -> bool

def card_claim(card_id: str) -> str
def branch_claim(branch: str) -> str
```

`is_live` is `False` when `now - heartbeat_at` is more than `stale_after` seconds (the boundary is live); otherwise
`True` when the row's `host` is not `here`, else `pid_alive`. `pid_alive` is the probe's answer about the row's pid,
which the caller supplies (Call 3); it is ignored for a row of another host. `LEASE_STALE_SECONDS` and `is_live` are in
`domain/lease_row.py` (the constant's docstring: a lease whose heartbeat is older than this is dead);
`card_claim(card_id)` returns `"card:<card_id>"` and `branch_claim(branch)` `"branch:<branch>"`, in
`domain/claim_keys.py`. The key formats `card:<id>` and
`branch:<name>` are exactly `am`'s.

### B6. `LocalProcesses` (`control.py:51-66`)

```python
class LocalProcesses:
    def host(self) -> str
    def pid(self) -> int
    def alive(self, pid: int) -> bool
```

`host()` is `socket.gethostname()`, `pid()` is `os.getpid()`. `alive`: a non-positive pid is never alive and is not signalled (`os.kill(0, 0)` would signal this process's group
and succeed); otherwise `os.kill(pid, 0)`: `ProcessLookupError` is `False`, `PermissionError` (the process exists,
owned by someone else) is `True`, no error is `True`. It sends no signal. Any other `OSError` propagates.

### B7. `Lease` (`control.py:93-230`)

```python
HEARTBEAT_SECONDS = 5.0

class Lease:
    def __init__(self, store: DbRunStore, *, clock: Clock, ids: IdSource, processes: _Processes,
                 claims: Sequence[str] = (), heartbeat: float = HEARTBEAT_SECONDS,
                 pid: int | None = None, host: str | None = None, adopt: str | None = None) -> None
    token: str
    displaced: LeaseRow | None
    def __enter__(self) -> "Lease"
    def __exit__(self, exc_type, exc, tb) -> None
    def hand_off(self) -> str
    def beat(self) -> None
    def close_window(self) -> None
```

`token` is `""` until entered; `beat()` is `store.beat(token, clock.now())`, `close_window()` is
`store.close_window(token)`. `clock` is `unlit.kernel.time.Clock`, `ids` is `unlit.kernel.identifiers.IdSource`, `processes` any object with
`host()`, `pid()` and `alive(pid)` (a private `Protocol`, `_Processes`, declared in `live_control.py`; `LocalProcesses`
is one). None has a default (Call 4).

- **Enter, taking.** `token = ids.new().hex` (32 lowercase hex digits), `now = clock.now()` read once, then
  `store.take_lease(token=..., pid=processes.pid() if pid is None else pid, host=processes.host() if host is None
  else host, now=now, is_live=<row.is_live(now=now, here=processes.host(), pid_alive=processes.alive(row.pid))>,
  claims=claims)`. Liveness is judged at the lease's own `now` and against this machine's host name, whatever `host`
  records. A refusal raises out of `with` (`LeaseHeldError`, `ClaimHeldError`) with no heartbeat thread started and
  nothing written but the store's `claim_conflict` event. `displaced` is the take's displaced row.
- **Enter, adopting** (`adopt=token`): no take. `store.adopt_lease(token)` (a token that no longer holds the run
  raises `LeaseLostError` out of `with`, nothing started), `displaced = None`, then one `beat()` at once.
- **Then**, either way, one daemon thread named `unlit-lease-heartbeat` starts. It waits on a `threading.Event` for
  `heartbeat` seconds, never `time.sleep`, and beats each time the wait times out. A beat that raises
  `StoreBusyError` is logged as one `WARNING` on `unlit.modules.runstore.adapters.live_control` naming the token and
  the error, and the next beat tries again. Any other exception ends the thread (through `threading.excepthook`).
- **Exit** (not handed off): stop the thread (set the event, join it), then release this token's claims, then this
  token's lease, then `bind_lease(None)` in a `finally`. On a clean exit an error of either release propagates, the
  lease release still attempted after a failed claims release. When the block raised, a `StoreBusyError` from either
  release is logged as one `WARNING` (token and error) and not raised, so the block's exception propagates and the
  unreleased row goes stale; any other release error propagates as it does today (the lease release still
  attempted). The block's exception is never swallowed. A process whose lease was taken over releases nothing of the
  new holder's.
- **`hand_off()`**: stop and join the heartbeat, `bind_lease(None)`, mark handed off, return the token. The lease row
  and its claims stay for a child to adopt; the exit then does nothing.
- While held, the store is bound to `token`, so fenced writes after a takeover raise `LeaseLostError`; after exit,
  hand-off or a refused enter, the store is unbound.

### B8. `apply_pending`, `watch`, `controlled` (`control.py:247-338`)

```python
CONTROL_POLL_SECONDS = 1.0

def apply_pending(store: DbRunStore, stop: StopSignal, token: str, *, clock: Clock) -> list[ControlRow]
async def watch(store: DbRunStore, stop: StopSignal, token: str, *, clock: Clock,
                interval: float = CONTROL_POLL_SECONDS) -> NoReturn
async def controlled[T](work: Awaitable[T], *, store: DbRunStore, stop: StopSignal, lease: Lease, clock: Clock,
                        interval: float = CONTROL_POLL_SECONDS) -> T
```

`StopSignal` and `Command` come from `unlit.kernel.stop`.

- `apply_pending`: for each row of `store.pending_controls(token)` in `seq` order, `stop.request(row.command)`, then
  `store.mark_control_handled(row.seq, clock.now())`; returns the rows applied. Rows addressed to another token
  (an earlier life of the run) are never read.
- `watch`: forever, `apply_pending`, then `await asyncio.sleep(interval)`. A `StoreBusyError` is swallowed and the
  next tick tries again; any other exception (a raw `sqlite3.OperationalError` included) ends it.
- `controlled`: runs `work` with `watch(store, stop, lease.token, ...)` beside it and returns `work`'s result. A
  control never cancels `work`. `work` is cancelled only when the watcher crashes (its error re-raised) or on any
  other exception, this task's cancellation included. On every exit: the watcher is cancelled and awaited, then
  `lease.close_window()`, then one final `apply_pending` sweep, in that order, so no request is accepted after the
  sweep. When `work` returned, an error of the close or the sweep propagates. Otherwise a `StoreBusyError` of either
  is logged as one `WARNING` (token and error) and not raised, the sweep still attempted after a busy close, and the
  original error (or the cancellation) propagates. No task is left behind.

## Tests

### Shape

`S` = `tests/modules/runstore/adapters/test_db_run_store.py`, `T` = `.../adapters/test_db_leases.py`, `L` =
`.../adapters/test_live_control.py` (new), `P` = `.../adapters/test_local_processes.py` (new), `H` =
`tests/modules/runstore/domain/test_lease_row.py`, `K` = `tests/modules/runstore/domain/test_claim_keys.py` (new),
`R` = `tests/soak/runstore/test_lease_race.py` (new).

`S`, `T`, `L`, `P` are unit tier because `xarch where` gives adapters' tests that tier: real SQLite under `tmp_path`,
nothing outside it. `H`, `K` are unit tier with no I/O. `R` is the soak tier: two real child processes racing for one
lease, the property only shows under repetition. Rules for all: no private name (no `store._token`; the binding is
observed by a fenced write after a `_steal`); no wall-clock assertion (event `ts` is compared with the `_Ticks`
reading, not `datetime.now`; a `TIMEOUT` only bounds a broken wait); nothing skipped. Rows of one shape are one
parametrized test with `pytest.param(..., id=...)`. Async tests are sync functions that call `asyncio.run(...)`
(`pyproject.toml` has no asyncio plugin). `am`'s `Wrapped` proxies become: a `DbLeases` or `DbEvents` subclass
handed to the store (the error then goes through the real writer and `BusyRetry`, `_retry(pauses)` so nothing
sleeps), or a `DbRunStore` subclass built through `Subclass.open(...)` that overrides one method and calls `super()`;
an order is proved by the state a collaborator sees when it is called (for example, the lease row still present when
claims are released), not by a list of calls. The one hook a test may replace is `threading.excepthook`, through
`monkeypatch`, to catch the heartbeat thread's raw error.

Helpers (in the file that uses them; if `no-duplicates` flags a copy, follow its `fix:` line):

- `S`: `_take(store, token="t1", *, pid=1, host="h", now=NOW, live=True, claims=()) -> LeaseTake` (`is_live=lambda
  row: live`); `_plant_control(tmp_path, command="pause", *, token="t1", run_id=RUN_A) -> ControlRow` through an
  observer `DbLeases.add_control` in a committed transaction; `_FailingEvents(DbEvents)` raising a given error when
  `kind` equals a given kind; `_RecordingLeases(DbLeases)` keeping each exception its `take_lease` raised;
  `_NO_COORDINATES`.
- `L`: `_store(tmp_path, run_id=RUN_A, *, leases=DbLeases, cls=DbRunStore)`, `_Host` (`host()` `"build-box"`,
  `pid()` `4242`, `alive(pid)` from a set of live pids), `_clock(*readings)` (a `Clock` stub returning `NOW +
  seconds`, stepping on each read), `_lease(store, **overrides) -> Lease` with `RandomIds()` (from `unlit.infra.ids`),
  `_Host()` and `_clock(0)` by default; `_plant(tmp_path, *, run_id=RUN_A, token, host, heartbeat_at, claims=())`;
  `_send(tmp_path, token, command)`; `_read_lease`, `_requests`, `_held`, `_all_claims`, `_heartbeat_threads()`
  (threads named `unlit-lease-heartbeat`), `_warnings(caplog)` (logger `unlit.modules.runstore.adapters.live_control`,
  level `WARNING`); `_BusyLeases(DbLeases)` whose named methods raise SQLite busy for their first `n` calls (`n =
  RETRY_ATTEMPTS` makes one store call exhaust its budget); `FakeAgent` with `pause()` counting.

### `S`: the lease and control methods (new, `am:tests/store/test_writer.py` and `am:tests/test_store.py`)

1. `test_a_first_take_lease_writes_one_lease_acquired_event` (`:2179`): `claims=["card:b", "card:a"]`; displaced
   `None`; one event, `(kind, source, project_id, schema, run_seq) == ("lease_acquired", "live", project_id, 1, 1)`,
   no coordinates, payload with the claims in the given order; `ts` is the `_Ticks` reading taken on the writer
   thread.
2. `test_a_take_lease_with_no_claims_records_an_empty_claims_list` (`:2213`).
3. `test_a_take_over_a_dead_holder_writes_lease_taken_over_naming_it` (`:2225`): payload with `displaced` and no
   `claims` key.
4. `test_a_re_take_under_the_same_token_writes_lease_taken_over` (`:2249`): `[("lease_acquired", 1),
   ("lease_taken_over", 2)]`.
5. `test_a_failed_lease_event_rolls_the_take_back_and_leaves_the_store_unbound` (`:2273`): `_FailingEvents` with
   `OperationalError("disk I/O error")`; no lease, no claim, no event; the next `record_run` lands with seq 1.
6. `test_a_busy_re_run_of_take_lease_commits_one_event_and_every_claim` (`:2302`, `:1953`): `_BusyAfterInsert`
   events, `claims` a generator of `card:a`, `card:b`: two inserts attempted, one `lease_acquired` at run_seq 1, both
   claims held.
7. `test_a_lease_event_takes_a_run_seq_but_is_no_node_line` (`:2327`).
8. `test_the_other_lease_writes_record_no_event` (`:2345`): beat, close_window, set_lease_holder, `bind_lease(None)`,
   adopt_lease, release_claims, release_lease: events `["lease_acquired"]`.
9. `test_a_take_refused_by_a_live_lease_records_one_claim_conflict` (`:2381`): `_RecordingLeases`; the caught
   exception is the one object `DbLeases.take_lease` raised; the planted lease kept; no claims; one `claim_conflict`
   event with `key: None` and the holder's run, pid, host.
10. `test_a_take_refused_by_a_held_claim_records_its_key_and_holder` (`:2419`): a second store over `RUN_B` holds
    `card:a`; claims `["card:z", "card:a"]`: `key == "card:a"`; no lease; claims `[("card:a", RUN_B)]`.
11. `test_a_failed_claim_conflict_write_is_logged_and_the_refusal_still_raised` (`:2455`): `_FailingEvents` for
    `claim_conflict`; the refusal is the same object; no event; one `WARNING` on
    `unlit.modules.runstore.adapters.db_run_store` naming `RUN_A` and `disk I/O error`, `exc_info[1]` an
    `OperationalError`.
12. `test_a_base_exception_from_the_claim_conflict_job_propagates` (`:2485`): `KeyboardInterrupt`.
13. `test_mark_control_handled_writes_one_control_handled_event_with_the_row` (`:2097`).
14. `test_mark_control_handled_changes_nothing_for_an_unknown_or_handled_seq`, rows `unknown-seq` (`:2128`),
    `handled-twice` (`:2142`): the first `handled_at` stands; at most the first event.
15. `test_a_failed_control_handled_insert_leaves_the_request_pending` (`:2159`).
16. `test_heartbeat_writes_waiting_together_share_one_transaction` (`:1732`): under `_Gate`, `beat`,
    `close_window`, `set_lease_holder` queued: all return; one `BEGIN`; the row has the later heartbeat, `accepting`
    false, pid 2, host `h2`.
17. `test_two_beats_in_one_batch_leave_the_later_heartbeat` (`:1793`).
18. `test_a_stale_token_heartbeat_in_a_batch_changes_nothing_and_fails_no_one` (`:1814`).
19. `test_heartbeats_racing_records_all_land` (`:1847`): four threads, ten `beat` + `record_attempt` each; 40 lines;
    the take's `lease_acquired` is run_seq 1 and the attempts 2-41.
20. `test_record_jobs_never_batch_with_beats` (`:1763`, the `beat` half): `beat`, `record_story`, `beat` queued:
    three `BEGIN`s, no savepoint.
21. `test_a_lost_lease_writes_no_event_and_no_row` (`:1881`): taken through `take_lease`, deleted by an observer; a
    `record_story` raises `LeaseLostError`; kinds `["run_upsert", "lease_acquired"]`; no stories row.
22. `test_a_lease_is_touched_only_through_its_own_token` (`:3801`).
23. `test_set_lease_holder_moves_pid_and_host_only_for_its_own_token` (`:3845`).
24. `test_adopt_lease_binds_the_held_token_and_numbers_after_the_last_line` (`:3864`).
25. `test_adopt_lease_refuses_a_token_that_does_not_hold_the_run` (`:3890`): holder `None`, then holder `t2`; the
    store stays unbound (a `record_run` lands).
26. `test_reacquiring_a_lease_replaces_the_old_token_and_other_runs_are_untouched` (`:3909`).
27. `test_a_request_from_another_connection_is_pending_for_its_lease_only` (`:3944`).
28. `test_control_requests_are_handled_per_run` (`:3984`).
29. `test_take_lease_refuses_a_live_foreign_lease` (`:4532`).
30. `test_take_lease_takes_over_a_dead_lease` (`:4549`).
31. `test_claims_are_all_or_nothing` (`:4575`).
32. `test_a_claim_under_a_dead_lease_is_overwritten` (`:4599`).
33. `test_a_resume_rewrites_its_own_runs_claims` (`:4617`).
34. `test_release_claims_deletes_only_its_own_tokens_rows` (`:4635`).
35. `test_the_new_owner_continues_the_sequence` (`:4656`): lines `[2, 4]`.
36. `test_every_fenced_write_of_a_store_taken_over_by_take_lease_raises_and_writes_nothing`, rows
    `save_checkpoint`, `save_checkpoint-with-floor`, `enqueue_comment`, `mark_comment_posted`,
    `record_comment_failure`, `record_run` (the `take_lease` halves of `:5110`, `:5569`, `:5791`): the store took
    `t1` with `take_lease`; a second store of the run takes `t2` over (`live=False`); the write raises
    `LeaseLostError` with `holder.token == "t2"`; nothing written.
37. `test_a_refused_floor_under_a_lease_taken_by_take_lease_keeps_the_lease` (`:5091`'s take half).
38. `test_a_refused_enqueue_under_a_taken_lease_writes_nothing` (`:5588`'s take half): `_refuse` then `_allow`.
39. Rows added to existing parametrized tests: `pending_controls` in `test_the_read_methods_do_not_use_the_writer`
    (`am:test_writer.py:806`'s `pending_controls` half); the nine methods in the after-close test and the eight
    writers in the from-inside-a-job test (`:912` through `beat`).
40. `test_pending_controls_sees_only_committed_requests` (added): from a held `submit` that inserted a request by
    SQL, another thread's `pending_controls("t1")` returns `[]` at once; from inside a job, `[]` and no deadlock;
    afterwards one row.
41. `test_take_lease_binds_the_store_after_the_commit_and_a_refusal_keeps_the_binding` (added): after a take, a
    `_steal` makes a fenced write raise; a refused take by a store bound to `t1` leaves it bound to `t1`.

### `T`

42. `test_pending_controls_reads_through_a_given_connection` (added): rows only in file B; a `DbLeases` over file
    A's client, given B's connection, returns B's rows; file A was never created; the connection is not in a
    transaction afterwards.

### `H`, `K`, `P`

43. `H::test_is_live` (`am:test_control.py:286-319`), columns `heartbeat_at, now, host, pid_alive, stale_after,
    live`: `fresh-same-host-live-pid` True; `at-the-boundary` (30 s) True; `just-past-the-boundary` (30.001 s) False;
    `a-shorter-stale-after` (5 s, 4.0) False; `same-host-dead-pid` False; `other-host-dead-pid` True;
    `other-host-stale` False.
44. `H::test_lease_stale_seconds_is_thirty` (`:327`'s third value).
45. `K::test_claim_keys` (`:372`): `card_claim("a1") == "card:a1"`, `branch_claim("m10/x") == "branch:m10/x"`.
46. `P::test_alive_answers_for_this_process_a_reaped_child_and_init` (`:261`): own pid `True`; a child spawned with
    `subprocess` and waited on `False`; pid 1 `True` (as non-root `PermissionError`, as root plain success: both
    `True`).
47. `P::test_a_non_positive_pid_is_never_alive`, rows `0`, `-1` (`:277`).
48. `P::test_host_and_pid_name_this_process` (added): `host() == socket.gethostname()`, `pid() == os.getpid()`.

### `L`: the lease, the watcher, the guard (new, `am:tests/test_control.py`)

49. `test_the_control_constants` (`:327`): `HEARTBEAT_SECONDS == 5.0`, `CONTROL_POLL_SECONDS == 1.0`.
50. `test_a_lease_holds_the_run_while_entered_and_releases_it_on_exit` (`:383`): token 32 hex; the row equals
    `LeaseRow(RUN_A, token, 4242, "build-box", NOW, NOW, True)`; gone after exit; no heartbeat thread; a second
    lease gets another token; with `pid`/`host` given the row carries them.
51. `test_a_lease_releases_on_an_exception_and_re_raises_it` (`:405`).
52. `test_lease_close_window_stops_accepting` (`:414`).
53. `test_the_heartbeat_thread_beats_and_stops_on_exit` (`:421`): `heartbeat=0.001`, a `DbRunStore` subclass whose
    `beat` sets an `Event` on its second call; one daemon `unlit-lease-heartbeat` thread; `heartbeat_at > acquired_at`;
    the thread not alive after exit.
54. `test_a_missed_heartbeat_is_logged_and_the_next_beat_moves_it` (`:444`, `:466`): `_BusyLeases(beat,
    n=2*RETRY_ATTEMPTS)`: two `WARNING`s naming the token and `beat: the database stayed busy`; the thread alive; the
    heartbeat then moves.
55. `test_a_raw_error_ends_the_heartbeat_thread` (`:499`): `DbLeases.beat` raising `OperationalError("disk I/O
    error")` (not busy, not retried); the replaced `threading.excepthook` sees that error on the
    `unlit-lease-heartbeat` thread, which ends.
56. `test_a_lease_fences_its_store_only_while_it_is_held` (`:527`).
57. `test_a_lease_takes_its_claims_and_displaces_nothing_on_a_fresh_run` (`:555`).
58. `test_a_lease_takes_over_a_holder_that_is_stale_at_its_own_clock` (`:568`): holder on `other-box`, clock at
    `LEASE_STALE_SECONDS + 1`.
59. `test_a_lease_refuses_a_live_holder_and_leaves_no_trace` (`:581`): holder on `other-box` at exactly
    `LEASE_STALE_SECONDS`: `LeaseHeldError`; holder kept; no claims; no thread.
60. `test_a_lease_refuses_a_same_host_holder_only_while_its_pid_lives` (added, the `pid_alive` wiring): a holder
    on `build-box` with pid 7: refused when `_Host` says 7 is alive, taken over when not.
61. `test_a_lease_refuses_a_key_another_live_run_claims` (`:601`).
62. `test_lease_exit_releases_claims_while_the_lease_still_stands_then_the_lease` (`:622`): a `DbLeases` subclass
    whose `release_claims` reads the lease row first: it was present; afterwards both gone; another run's claim kept.
63. `test_lease_exit_leaves_a_new_holders_lease_and_claims_alone` (`:656`).
64. `test_busy_releases_on_a_failing_exit_are_logged_and_the_error_kept` (`:677`): `_BusyLeases(release_claims,
    release_lease)`: the `RuntimeError` propagates; two `WARNING`s in that order; the row stays; the store unbound.
65. `test_a_busy_release_on_a_clean_exit_still_raises` (`:701`): both releases busy: the lease release is still
    attempted after the busy claims release, and its `StoreBusyError`, naming `release_lease`, is the one raised (it
    replaces the first, as `am`'s `try`/`finally` does); no warning; the store unbound.
66. `test_a_non_busy_release_error_on_a_failing_exit_propagates` (`:714`): `release_claims` raising
    `IntegrityError("claims broke")`: that error propagates; the lease still released; the store unbound.
67. `test_a_handed_off_lease_stops_beating_unbinds_and_releases_nothing` (`:741`).
68. `test_an_adopting_lease_keeps_the_token_and_claims_and_releases_both_on_exit` (`:770`): a `DbRunStore` subclass
    whose `take_lease` fails the test; the row keeps pid 4242 and host `build-box`; `heartbeat_at` is the adopter's
    clock; one thread; all released after exit.
69. `test_an_adopting_lease_refuses_a_token_that_no_longer_holds_the_run` (`:800`).
70. `test_apply_pending_requests_each_row_in_order_and_marks_it_handled` (`:817`): pause, pause, cancel: applied in
    seq order; `stop.requested == "cancel"`, `primary is None`; agent paused 3 times; three `control_handled`
    events in seq order; a second call returns `[]`.
71. `test_a_request_under_an_old_lease_token_is_never_applied` (`:847`).
72. `test_watch_swallows_store_busy_and_keeps_polling` (`:863` first half): `_BusyLeases(pending_controls...)` is not
    possible (a read does not retry), so a `DbRunStore` subclass whose `pending_controls` raises `StoreBusyError` on
    its first two calls: the pause is applied; the task cancelled.
73. `test_watch_ends_on_any_other_error`, rows `runtime-error`, `raw-operational-error` (`:863` second half).
74. `test_controlled_returns_the_works_result_and_applies_a_request_sent_mid_run` (`:912`).
75. `test_controlled_cancels_the_work_and_re_raises_when_the_watcher_crashes` (`:932`).
76. `test_controlled_closes_the_window_then_sweeps_once_on_exit` (`:958`): a request sent after the watcher parked on
    `interval=3600` is applied by the final sweep; the window is closed when the sweep reads (a subclass's
    `pending_controls` records `accepting` of the lease row on each call: `[True, False]`).
77. `test_controlled_cancels_the_work_on_an_exception_and_always_stops_the_watcher` (`:993`): outer cancellation
    and a failing `work`; no task left; window closed; the cancel applied.
78. `test_busy_cleanup_after_a_failed_work_is_logged_not_raised` (`:1031`): `_BusyLeases(close_window,
    mark_control_handled)`: `ValueError` propagates; two `WARNING`s, `close_window` then `mark_control_handled`.
79. `test_busy_cleanup_never_replaces_a_cancellation` (`:1063`).
80. `test_a_busy_final_sweep_after_the_work_returned_still_raises` (`:1092`): `StoreBusyError` naming
    `mark_control_handled`; no warning.

### `R`

81. `test_two_processes_taking_one_dead_lease_leave_exactly_one_owner` (`am:test_store.py:4716`), 20 attempts as
    rows: a dead `t0` planted; two children (a script string run with `sys.executable -c`, opening a `DbRunStore`
    over the same `runs.db`, `is_live = row.token != "t0"`) wait for `go`; outcomes `["LeaseHeldError", "took"]`;
    the row's token is the winner's. Run it once with `timeout 600 uv run pytest tests/soak/runstore/test_lease_race.py -q`.

Expected: `S` +38 functions and the new rows of three existing tables, `T` +1, `H` +2, `K` +1, `P` +3, `L` +32,
`R` +1. The implementer recounts.

## The test maps

### `test_control.md` (new)

Header and format as `test_writer.md` (Source line, `## Findings`, `## Where each name went`, `## Tests` with `am test
| verdict | unlit test | note`). One row per test of `am:tests/test_control.py` (40), none `left` for a sibling:
`:261`, `:277` → `P` 46, 47 (`reshaped`: a real reaped child and pid 1 instead of a patched `os.kill`); `:286`,
`:291`, `:307`, `:319` → `H` 43 rows; `:327` → `H` 44 and `L` 49; `:333`, `:356` → `left` (source scans:
`xarch check` holds the imports a part may make; `live_control.py` imports no `sqlite3`, which no rule pins: a
finding); `:372` → `K` 45; `:383`-`:1092` → `L` 50-80 as listed above. Findings: Calls 1-5 and 8 below; the
`sqlite3` import of `:356`; `:499`'s `threading.excepthook` replaced through `monkeypatch`. `Where each name went`:
`pid_alive` → `LocalProcesses.alive`; `lease_is_live` → `LeaseRow.is_live`; `_utcnow` → an injected `Clock`;
`uuid4().hex` → `IdSource.new().hex`; `card_claim`, `branch_claim` → `domain/claim_keys.py`; `Wrapped`,
`_BusyCleanup`, `_BusyRelease` → `_BusyLeases` and `DbRunStore` subclasses in `L`; `root`, `opened_store` → `_store`.

### `test_writer.md`

`:178`, `:180`-`:182`, `:186`, `:188`-`:203` → `S` 16, 17, 18, 19, 6, 13, 14, 14, 15, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10,
11, 12. `:179` note: the `beat` half is `S` 20. `:183` → `reshaped`, adds `S` 21. `:806` stays `left` (owner card
03.2.5.1, `load_run`); its note says `pending_controls` is the new row of `S::test_the_read_methods_do_not_use_the_writer`.
`:912` → `reshaped` with the `beat` row of the from-inside-a-job test. Findings 3, 8 and 12 updated (`_log` brought,
used by `_record_claim_conflict`; `_node_lines` still card 03.2.5.1). New findings numbered on: the unfenced lease
writers; the logger name. Recount.

### `test_store.md`

`:3801`-`:3984` → `S` 22-28; `:4532`-`:4656` → `S` 29-35; `:4716` → `R` 81 (`reshaped`: soak tier, as `am`'s soak
mark); `:5091`, `:5110`, `:5569`, `:5588`, `:5791` → `reshaped`, their `take_lease` halves `S` 37, 36, 36, 38, 36.
Recount.

### `test_leases.md`

Finding 4: `pending_controls` through the store is proved by behaviour (`S` 39-40, `T` 42); the lease ids of
`am:670` are brought over and proved by `S` 1-35; the row stays `left` (a spy). Closed by card `ec1565e2`. Finding 6:
`lease_is_live` is `LeaseRow.is_live`, wired by `Lease` (`L` 58-60). Closed.

### `README.md`

A row for `test_control.md` in the milestone 2 table; the `test_writer.md`, `test_store.md`, `test_leases.md` rows
recounted and `ec1565e2` added to their cards; findings 41, 65 and 69 updated; new findings numbered on from the last.
*Not yet brought over*: `control.py` leaves the runstore row; `store/writer.py`'s part gains `:930-1160` and `_log`.

## Out of scope

- `load_run`, `rebuild_from_events`, `replay_events`, `_node_lines` (card 03.2.5.1); the read commands `status`,
  `runs`, `events`, `watch`, `logs`, `backup` (later runstore cards), which will call `LeaseRow.is_live`.
- `unlit pause` / `unlit cancel` inserting requests, `run_lease` and the CLI refusals, `unlit run --detach`'s
  parent calling `set_lease_holder` (milestone 5, `runs`).
- A `RunStore`, `ProcessProbe` or `Leases` port, a fake of one, a controller method, `bootstrap/` wiring.
- Any change to `DbLeases`' SQL or other methods, the tables, `SqliteClient`, `RunsDatabase`, `BusyRetry`, the
  writer core, the `record_*`, checkpoint and comment methods, `StopSignal`, the profile,
  `tests/architecture/test_rules.py`, `tests/scenario/`, `pyproject.toml` or the `am` checkout.

## Calls flagged for the maintainer

1. **The live control is an adapter** (`adapters/live_control.py`), not a service: it runs a thread and an event loop
   around `DbRunStore` and has no `Result`. The `runs` module (milestone 5) will reach it through a runstore port or
   contract that the card adding that use adds.
2. **No port in this card.** No application code uses the process check or the store yet (card rule). The process
   check is `LocalProcesses`, injected into `Lease` through a private `Protocol`; the clock is `kernel`'s `Clock`;
   the token comes from `kernel`'s `IdSource`. A `ProcessProbe` port added now would be a read port needing a
   `FakeProcessProbe`, which the unit tier of these tests may not use.
3. **`lease_is_live` is `LeaseRow.is_live(now=, here=, pid_alive=, stale_after=)` in `domain/`.** Adapters cannot
   import `application/logic/`, and `no-callbacks` forbids calling an `alive` callable in `domain/` or `logic/`. So
   `Lease` asks the probe about the row's pid before the rule runs: also for a row of another host, whose answer is
   then ignored. `os.kill(pid, 0)` sends no signal, so the answer is the same and nothing is observable but the extra
   probe.
4. **`clock`, `ids` and `processes` are required** on `Lease`, and `clock` on `apply_pending`, `watch`,
   `controlled` (`am` defaulted them to the real clock, `uuid4`, `os.getpid`, `socket.gethostname`): an adapter
   builds no adapter and reads no clock by default.
5. **`DbLeases.pending_controls` takes a keyword-only `connection`**, as card 03.2.4.3 did for the checkpoint and
   outbox readers, so the store reads it on the read connection.
6. **Names a person sees:** the heartbeat thread is `unlit-lease-heartbeat`; the loggers are
   `unlit.modules.runstore.adapters.live_control` and `unlit.modules.runstore.adapters.db_run_store` (`am`:
   `agent_manager.control`, `agent_manager.store.writer`).
7. **The lease writers stay unfenced**, as in `am`: a token that lost the lease beats, closes and releases nothing,
   silently.
8. **`am`'s proxies are reshaped**: busy and broken writes go through a `DbLeases` subclass and the real retry; an
   order is proved by what the collaborator sees when called; `threading.excepthook` is the only hook replaced.

## Hand-off to the planner

Run `uv run xarch where` on each path first. Each task ends with all three gates green.

1. B1, and B5 (`LeaseRow.is_live`, `LEASE_STALE_SECONDS`, `claim_keys.py`), with `T` 42, `H` 43-44, `K` 45.
2. B2-B4: the store's lease and control methods, with `S` 1-41.
3. B6: `LocalProcesses`, with `P` 46-48.
4. B7: `Lease`, with `L` 49-69.
5. B8: `apply_pending`, `watch`, `controlled`, with `L` 70-80; then `R` 81, run once by hand.
6. The maps and `README.md`.

If `pass-through` flags `Lease.close_window` or a store method, follow its `fix:` line without changing behaviour. If
a guard refuses the private `Protocol`, a domain method, or an adapter importing another adapter of its part, stop and
say so.

### Review focus candidates

1. A refused take writes exactly one `claim_conflict` event and raises the same exception object; a failing
   conflict write never hides the refusal (`S` 9-12).
2. `Lease.__exit__` order and error precedence: heartbeat stopped, claims, lease, unbind; the block's error wins over
   a busy release, not over another error (`L` 62-66).
3. `controlled`'s close-then-sweep order: no request is accepted after the final sweep (`L` 76-80).
4. A busy re-run of `take_lease` claims every key of a generator and commits one event (`S` 6).
5. Liveness is judged at the lease's own clock and this machine's host name, boundary inclusive (`H` 43, `L` 58-60).


---

# 03.2.4.4 runstore: leases through the writer, and the live control — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am`'s lease and control methods of the store (`writer.py:930-1160`) onto `DbRunStore`, and `am`'s
`control.py` (the heartbeat `Lease`, the request watcher, the guard around a run's work) into `unlit`, unchanged in
behaviour, with the test maps that account for every `am` test of that code.

**Architecture:** Each new store writer is one unfenced job on the existing writer thread that calls `DbLeases` inside
the job's transaction (`take_lease` and `mark_control_handled` also insert their live event there); `pending_controls`
reads on the read connection through a new keyword-only `connection` of `DbLeases.pending_controls`. The liveness rule
moves onto the value it judges (`LeaseRow.is_live`, in `domain/`), the claim keys onto `ClaimRow`, the process probe to
`infra/` (`LocalProcesses`), and `Lease` plus `LiveControl` (the old `apply_pending`, `watch`, `controlled`) into one
adapter, `adapters/live_control.py`, with the clock, the token source and the process probe injected.

**Tech Stack:** Python 3.13, `sqlite3`, `threading`, `asyncio`, `pytest` (no asyncio plugin: async scenarios run under
`asyncio.run`), `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/03-2-4-4-runstore-ec1565e2.md` (prepended above).

## Global Constraints

- A move may change layout, never behaviour; the SQL `DbLeases` holds is not rewritten.
- Pure code goes to `domain/` or `application/logic/`; code that touches the outside goes to `adapters/` behind a port,
  or to `infra/` when it is a technology client that knows no module's types; code that reads a file, the clock or
  the environment is not pure.
- `am-lease-heartbeat` becomes `unlit-lease-heartbeat`; `am run --detach`, `am pause`, `am cancel` in docstrings become
  `unlit ...`; no other word changes.
- `EventKind` is untouched: `lease_acquired`, `lease_taken_over`, `claim_conflict`, `control_handled` are already kinds.
- No port, no `Fake<Port>`, no controller method, no `bootstrap/` wiring in this card.
- Only `bootstrap/` builds an adapter: nothing here builds a `LocalProcesses`, a `SystemClock` or a `RandomIds` as a
  default.
- Adapters may import `application/ports/`, `domain/`, `kernel/`, `infra/`, any `contract/`, their own part; never
  `application/logic/`.
- No function of `domain/` or `application/logic/` calls a parameter annotated as a callable (`guards.no-callbacks`).
- `pydantic`, `pygents`, `grafo` are not imported by any file this card writes.
- No `#` comments; contract-only docstrings (no card ids, no `am` spec pointers such as `C2`, `X5`, `M9`); every guard
  on; the profile not loosened; `tests/architecture/test_rules.py` and `tests/scenario/` untouched.
- Tests: no private name of the code under test (no `store._token`); no wall-clock assertion (a `TIMEOUT` only bounds a
  broken wait); nothing skipped or xfailed; rows of one shape are one parametrized test with `pytest.param(..., id=...)`;
  async tests are sync functions calling `asyncio.run(...)`.
- Logger names: `unlit.modules.runstore.adapters.db_run_store` and `unlit.modules.runstore.adapters.live_control`.
  Heartbeat thread name: `unlit-lease-heartbeat`.
- Gates, green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.

## Departures from the spec (the plan wins; each is a deliberate call)

Each was found by writing a throwaway file and running `uv run xarch check --strict` while planning; each follows the
`fix:` line or the litmus the guard prints, and each is recorded as a finding in `test_control.md` (Task 6).

1. **`LocalProcesses` goes to `unlit/infra/processes.py`, not `adapters/local_processes.py`.** An adapter file must
   import `infra/`, a `contract/`, or an outside package, or a file of its own part that does
   (`parts.adapters.imports.must`); `LocalProcesses` needs only `os` and `socket`, so in `adapters/` it fails with
   "imports nothing from infra/ or contract/ and no outside package". The `infra/` litmus fits it exactly (a client for
   an outside technology that knows no module's types), as `SystemClock` (`unlit/infra/clock.py`) and `RandomIds`
   (`unlit/infra/ids.py`) already are. `infra/` has no test tier (`xarch where`: "tested by: nothing"), so the spec's
   `P` tests 46-48 become tests of `Lease` wired to the real `LocalProcesses` in `L` (Task 4):
   `L::test_a_lease_on_the_local_processes_records_this_host_and_pid` (P 48) and
   `L::test_a_lease_on_the_local_processes_judges_a_same_host_holder_by_its_pid`, rows `this-process`, `init`,
   `a-reaped-child` (P 46), `pid-zero`, `a-negative-pid` (P 47). No file `tests/modules/runstore/adapters/test_local_processes.py`.
2. **`apply_pending`, `watch` and `controlled` are methods of `LiveControl(store, stop, *, clock, interval=CONTROL_POLL_SECONDS)`.**
   `parts.adapters.holds` refuses a public function at the top level of `adapters/` ("fix: make apply_pending a method of
   the class whose rule it is"). `LiveControl.apply_pending(token)`, `LiveControl.watch(token)` and
   `LiveControl.controlled(work, *, lease)` do exactly what B8 says, with the same arguments regrouped. The private
   `_logged_if_busy` stays a function (the guard reads public names only; checked).
3. **`card_claim` and `branch_claim` are static methods of `ClaimRow` in `domain/lease_row.py`**, not functions in a
   new `domain/claim_keys.py`. `parts.domain.holds` refuses a function at the top level of `domain/` ("fix: make
   card_claim a method of the class whose rule it is"); the key is `ClaimRow.key`. So the spec's `K` test is
   `H::test_claim_keys` in `tests/modules/runstore/domain/test_lease_row.py`; no `test_claim_keys.py`.

Not departures, but fixed here because the spec leaves them open: the `L` store's `BusyRetry` never sleeps
(`monotonic=lambda: 0.0, sleep=lambda seconds: None`), so `_BusyLeases` with `n = RETRY_ATTEMPTS` exhausts one store
call's budget at once; `_BusyLeases` keeps every attempted method name in a list the test owns; the `S` file's `_open`
and `_store` gain a `leases` factory, as they already have `events` and `checkpoints`.

## Review Focus

1. A refused take writes exactly one `claim_conflict` event and raises the very exception object `DbLeases.take_lease`
   raised; a failing conflict write is logged and never hides the refusal; a `BaseException` from it propagates
   (`S` 9-12, Task 2).
2. `Lease.__exit__` order and error precedence: heartbeat stopped, claims released while the lease row still stands,
   then the lease, then unbound in a `finally`; the block's error wins over a busy release but not over another error;
   on a clean exit the lease's busy release is the one raised (`L` 62-66, Task 4).
3. `LiveControl.controlled` closes the window before the one final sweep, so no request is accepted after it; a busy
   cleanup never replaces the work's error or a cancellation, but does raise after the work returned (`L` 76-80, Task 5).
4. A busy re-run of `take_lease` reuses the claims tuple read once before the job: a generator still claims every key,
   and one event is committed (`S` 6, Task 2).
5. Liveness is judged at the lease's own clock reading and against this machine's host name, boundary inclusive, and a
   same-host holder by the probe's answer about its pid (`H` 43, `L` 58-60 and the local-processes rows, Tasks 1 and 4).

---

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/runstore/adapters/db_leases.py` | modify | `pending_controls(..., *, connection=None)`; private `_reading` |
| `unlit/modules/runstore/domain/lease_row.py` | modify | `LEASE_STALE_SECONDS`, `LeaseRow.is_live`, `ClaimRow.card_claim`, `ClaimRow.branch_claim` |
| `unlit/modules/runstore/adapters/db_run_store.py` | modify | `_log`, `take_lease`, `_record_claim_conflict`, `release_claims`, `beat`, `close_window`, `release_lease`, `adopt_lease`, `set_lease_holder`, `pending_controls`, `mark_control_handled`; class docstring |
| `unlit/infra/processes.py` | create | `LocalProcesses`: `host()`, `pid()`, `alive(pid)` |
| `unlit/modules/runstore/adapters/live_control.py` | create | `HEARTBEAT_SECONDS`, `CONTROL_POLL_SECONDS`, `_Processes`, `Lease`, `LiveControl`, `_logged_if_busy`, `_log` |
| `tests/modules/runstore/adapters/test_db_leases.py` | modify | `T` 42 |
| `tests/modules/runstore/domain/test_lease_row.py` | modify | `H` 43-45 |
| `tests/modules/runstore/adapters/test_db_run_store.py` | modify | `S` 1-41 |
| `tests/modules/runstore/adapters/test_live_control.py` | create | `L` 49-80 and the local-processes tests |
| `tests/soak/runstore/test_lease_race.py` | create | `R` 81 |
| `docs/project/engine-test-map/test_control.md` | create | the new map |
| `docs/project/engine-test-map/test_writer.md`, `test_store.md`, `test_leases.md`, `README.md` | modify | rows, findings, counts |

Before creating or editing each code path, run `uv run xarch where <path>` and read what it prints (part, may import,
test location). All of them were checked while planning.

---

### Task 1: `DbLeases.pending_controls` takes a connection; the liveness rule and the claim keys on the rows (B1, B5)

**Files:**
- Modify: `unlit/modules/runstore/adapters/db_leases.py` (imports at the top; the class docstring; `pending_controls`, now at lines 184-191)
- Modify: `unlit/modules/runstore/domain/lease_row.py`
- Test: `tests/modules/runstore/adapters/test_db_leases.py`
- Test: `tests/modules/runstore/domain/test_lease_row.py`

**Interfaces:**
- Consumes: nothing new.
- Produces:
  - `DbLeases.pending_controls(self, run_id: str, token: str, *, connection: sqlite3.Connection | None = None) -> list[ControlRow]`
  - `LEASE_STALE_SECONDS: float = 30.0` in `unlit.modules.runstore.domain.lease_row`
  - `LeaseRow.is_live(self, *, now: datetime, here: str, pid_alive: bool, stale_after: float = LEASE_STALE_SECONDS) -> bool`
  - `ClaimRow.card_claim(card_id: str) -> str` and `ClaimRow.branch_claim(branch: str) -> str` (static methods)

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runstore/adapters/test_db_leases.py`, add `from contextlib import closing` to the imports (after
`import sqlite3`, keeping `ruff`'s import order), and append:

```python
def test_pending_controls_reads_through_a_given_connection(tmp_path: Path):
    theirs = _client(tmp_path / "b" / "runs.db")
    with theirs.connect() as connection:
        _projects(connection)
        _seed_control(connection, 0)
        _seed_control(connection, 1, handled_at=NOW)
        _seed_control(connection, 2)
        _seed_control(connection, 3, lease="t0")
    theirs.close()
    with closing(sqlite3.connect(tmp_path / "b" / "runs.db")) as given:
        given.row_factory = sqlite3.Row
        rows = DbLeases(_client(tmp_path / "a" / "runs.db")).pending_controls(RUN, "t1", connection=given)
        after = (given.in_transaction, given.execute("SELECT 1").fetchone()[0])
    assert [(row.seq, row.lease) for row in rows] == [(0, "t1"), (2, "t1")]
    assert (after, (tmp_path / "a").exists()) == ((False, 1), False)
```

Replace the imports and the module constants of `tests/modules/runstore/domain/test_lease_row.py` with:

```python
import dataclasses
from datetime import UTC, datetime, timedelta

import pytest

from unlit.modules.runstore.domain.lease_row import LEASE_STALE_SECONDS, ClaimRow, ControlRow, LeaseRow, LeaseTake

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

_LEASE = LeaseRow(run_id="run-a", token="t1", pid=7, host="h2", acquired_at=NOW, heartbeat_at=NOW, accepting=True)
```

and append to the same file:

```python
def _after(seconds: float) -> datetime:
    return NOW + timedelta(seconds=seconds)


@pytest.mark.parametrize("heartbeat_at, now, host, pid_alive, stale_after, live", [
    pytest.param(NOW, _after(10), "build-box", True, LEASE_STALE_SECONDS, True, id="fresh-same-host-live-pid"),
    pytest.param(NOW, _after(30), "build-box", True, LEASE_STALE_SECONDS, True, id="at-the-boundary"),
    pytest.param(NOW, _after(30.001), "build-box", True, LEASE_STALE_SECONDS, False, id="just-past-the-boundary"),
    pytest.param(NOW, _after(5), "build-box", True, 4.0, False, id="a-shorter-stale-after"),
    pytest.param(NOW, _after(1), "build-box", False, LEASE_STALE_SECONDS, False, id="same-host-dead-pid"),
    pytest.param(NOW, _after(1), "other-box", False, LEASE_STALE_SECONDS, True, id="other-host-dead-pid"),
    pytest.param(NOW, _after(31), "other-box", False, LEASE_STALE_SECONDS, False, id="other-host-stale"),
])
def test_is_live(heartbeat_at, now, host, pid_alive, stale_after, live):
    row = dataclasses.replace(_LEASE, host=host, heartbeat_at=heartbeat_at)
    assert row.is_live(now=now, here="build-box", pid_alive=pid_alive, stale_after=stale_after) is live


def test_lease_stale_seconds_is_thirty():
    assert LEASE_STALE_SECONDS == 30.0


def test_claim_keys():
    assert (ClaimRow.card_claim("a1"), ClaimRow.branch_claim("m10/x")) == ("card:a1", "branch:m10/x")
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/modules/runstore/adapters/test_db_leases.py tests/modules/runstore/domain/test_lease_row.py -q`
Expected: collection error in `test_lease_row.py` (`ImportError: cannot import name 'LEASE_STALE_SECONDS'`), and
`test_pending_controls_reads_through_a_given_connection` failing with
`TypeError: DbLeases.pending_controls() got an unexpected keyword argument 'connection'`.

- [ ] **Step 3: Implement**

In `unlit/modules/runstore/adapters/db_leases.py`, add the import (after `from collections.abc import Callable, Iterable`):

```python
from contextlib import AbstractContextManager, nullcontext
```

In the class docstring, append one sentence to its last paragraph, so it ends:

```python
    """The `run_leases`, `run_claims` and `run_controls` rows of the run database: who holds a run, the keys its lease
    owns, and the control requests addressed to it.

    Every method works on the calling thread's connection, so inside a caller's `connect()` block it joins that
    transaction; none commits, rolls back or begins one. Called outside a caller's block, a write is rolled back when the
    block the call opens ends. A second process (`unlit pause`, `unlit status`) reads these rows through its own
    `DbLeases`. `pending_controls` given `connection` runs its query on that connection instead: the client's connection
    is not opened, and the given one is neither committed, rolled back nor closed.
    """
```

Replace `pending_controls` with:

```python
    def pending_controls(
        self, run_id: str, token: str, *, connection: sqlite3.Connection | None = None
    ) -> list[ControlRow]:
        """`run_id`'s unhandled requests addressed to `token`, in `seq` order. Read-only; on `connection` when given."""
        with self._reading(connection) as reading:
            rows = reading.execute(
                "SELECT * FROM run_controls WHERE run_id = ? AND lease = ? AND handled_at IS NULL ORDER BY seq",
                (run_id, token),
            ).fetchall()
        return [_control_from_row(row) for row in rows]
```

and add, as the last method of the class (after `mark_control_handled`):

```python
    def _reading(self, connection: sqlite3.Connection | None) -> AbstractContextManager[sqlite3.Connection]:
        return self._store.connect() if connection is None else nullcontext(connection)
```

Replace `unlit/modules/runstore/domain/lease_row.py` from its imports through the end of `ClaimRow` with:

```python
from dataclasses import dataclass
from datetime import datetime

LEASE_STALE_SECONDS = 30.0
"""A lease whose heartbeat is older than this many seconds is dead."""


@dataclass(frozen=True)
class LeaseRow:
    """The running process's claim on a run: a row of `run_leases`.

    `accepting` is a real `bool`: it is `False` once the control window closes, and a new request must then be refused by
    the requester.
    """

    run_id: str
    token: str
    pid: int
    host: str
    acquired_at: datetime
    heartbeat_at: datetime
    accepting: bool

    def is_live(self, *, now: datetime, here: str, pid_alive: bool, stale_after: float = LEASE_STALE_SECONDS) -> bool:
        """Whether this lease still holds its run at `now`, judged on the machine named `here`.

        `False` when the heartbeat is more than `stale_after` seconds before `now` (exactly `stale_after` is live).
        Otherwise `True` for a row of another host, and `pid_alive` for a row of `here`: `pid_alive` is the caller's
        answer about this row's pid on `here`, ignored for a row of another host.
        """
        if (now - self.heartbeat_at).total_seconds() > stale_after:
            return False
        return self.host != here or pid_alive


@dataclass(frozen=True)
class ClaimRow:
    """One key a run's lease owns: a row of `run_claims`.

    It counts only while the `run_leases` row of `run_id` still carries `token` and is live; otherwise the next
    `DbLeases.take_lease` naming the key overwrites it.
    """

    key: str
    run_id: str
    token: str
    claimed_at: datetime

    @staticmethod
    def card_claim(card_id: str) -> str:
        """The key that says a run is driving card `card_id`: `card:<card_id>`."""
        return f"card:{card_id}"

    @staticmethod
    def branch_claim(branch: str) -> str:
        """The key that says a run owns git branch `branch`: `branch:<branch>`."""
        return f"branch:{branch}"
```

(`ControlRow` and `LeaseTake` below stay as they are.)

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/runstore/adapters/test_db_leases.py tests/modules/runstore/domain/test_lease_row.py -q`
Expected: all pass (the existing `test_db_leases.py` tests unchanged and green).

- [ ] **Step 5: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `ruff` reports `I001`, run `uv run ruff check --fix` (import order only) and re-run.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runstore/adapters/db_leases.py unlit/modules/runstore/domain/lease_row.py \
  tests/modules/runstore/adapters/test_db_leases.py tests/modules/runstore/domain/test_lease_row.py
git commit -m "runstore: DbLeases.pending_controls reads through a given connection; LeaseRow.is_live and ClaimRow's claim keys (ec1565e2)"
```

---

### Task 2: `DbRunStore.take_lease` and its claim-conflict record (B2 `take_lease`, B4)

**Files:**
- Modify: `unlit/modules/runstore/adapters/db_run_store.py` (imports; `_log` after `_FORKED`; `take_lease` and
  `_record_claim_conflict` after `pending_comments`, before `_drain`)
- Test: `tests/modules/runstore/adapters/test_db_run_store.py` (imports; `_open` and `_store` gain `leases`; new helpers and tests appended at the end of the file)

**Interfaces:**
- Consumes: `DbLeases.take_lease(run_id, *, project_id, token, pid, host, now, is_live, claims) -> LeaseTake`;
  `LeaseHeldError(holder)`, `ClaimHeldError(key, holder)` from `unlit.modules.runstore.domain.errors`;
  `iso` from `unlit.kernel.logic.iso`; the store's `submit`, `bind_lease`, `_insert_event`.
- Produces:
  - `DbRunStore.take_lease(self, *, token: str, pid: int, host: str, now: datetime, is_live: Callable[[LeaseRow], bool], claims: Iterable[str] = ()) -> LeaseTake`
  - module logger `_log = logging.getLogger(__name__)` (`unlit.modules.runstore.adapters.db_run_store`)
  - `S` helpers used by Task 3: `_take`, `_leases`, `_lease`, `_claims`, `_plant_holder`, `_FailingEvents`,
    `_RecordingLeases`, `_recording`, `_NO_COORDINATES`; `_open`/`_store` keyword `leases`.

- [ ] **Step 1: Extend the test helpers**

In `tests/modules/runstore/adapters/test_db_run_store.py`:

Change the imports: add `import logging` (after `import json`); change `from collections.abc import Callable` to
`from collections.abc import Callable, Iterable`; change the errors import to

```python
from unlit.modules.runstore.domain.errors import (
    RETRY_ATTEMPTS,
    ClaimHeldError,
    LeaseHeldError,
    LeaseLostError,
    StoreBusyError,
    StoreSchemaError,
)
```

and the lease-row import to

```python
from unlit.modules.runstore.domain.lease_row import LeaseRow, LeaseTake
```

Replace `_open` and `_store` with:

```python
def _open(
    tmp_path: Path,
    repo: Path,
    run_id: str,
    retry: BusyRetry | None = None,
    *,
    clock: _Ticks | None = None,
    events: Callable[[SqliteClient], DbEvents] = DbEvents,
    checkpoints: Callable[[SqliteClient], DbCheckpoints] = DbCheckpoints,
    leases: Callable[[SqliteClient], DbLeases] = DbLeases,
) -> DbRunStore:
    client, database = _parts(tmp_path)
    retry = BusyRetry() if retry is None else retry
    clock = _Ticks() if clock is None else clock
    return DbRunStore.open(
        client,
        database,
        DbProjects(client, LocalFiles()),
        leases(client),
        events(client),
        DbRunRows(client),
        checkpoints(client),
        DbOutbox(client),
        clock,
        retry,
        repo,
        run_id,
        NOW,
    )


def _store(
    tmp_path: Path,
    run_id: str = RUN_A,
    retry: BusyRetry | None = None,
    *,
    clock: _Ticks | None = None,
    events: Callable[[SqliteClient], DbEvents] = DbEvents,
    checkpoints: Callable[[SqliteClient], DbCheckpoints] = DbCheckpoints,
    leases: Callable[[SqliteClient], DbLeases] = DbLeases,
) -> DbRunStore:
    repo = tmp_path / "repo"
    repo.mkdir(parents=True, exist_ok=True)
    return _open(tmp_path, repo, run_id, retry, clock=clock, events=events, checkpoints=checkpoints, leases=leases)
```

Append to the end of the file:

```python
_NO_COORDINATES = (None, None, None, None)


def _take(
    store: DbRunStore,
    token: str = "t1",
    *,
    pid: int = 1,
    host: str = "h",
    now: datetime = NOW,
    live: bool = True,
    claims: Iterable[str] = (),
) -> LeaseTake:
    return store.take_lease(token=token, pid=pid, host=host, now=now, is_live=lambda row: live, claims=claims)


def _leases[T](tmp_path: Path, read: Callable[[DbLeases], T]) -> T:
    observer = _parts(tmp_path)[0]
    try:
        return read(DbLeases(observer))
    finally:
        observer.close()


def _lease(tmp_path: Path, run_id: str = RUN_A) -> LeaseRow | None:
    return _leases(tmp_path, lambda leases: leases.read_lease(run_id))


def _claims(tmp_path: Path) -> list[tuple[str, str]]:
    return _observe(
        tmp_path, lambda connection: [tuple(row) for row in connection.execute("SELECT key, run_id FROM run_claims ORDER BY key")]
    )


def _plant_holder(tmp_path: Path, *, token: str = "t0", pid: int = 7, host: str = "other-box") -> None:
    def plant(connection: sqlite3.Connection) -> None:
        project_id = connection.execute("SELECT MIN(id) FROM projects").fetchone()[0]
        connection.execute(
            "INSERT INTO run_leases (project_id, run_id, token, pid, host, acquired_at, heartbeat_at, accepting)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, 1)",
            (project_id, RUN_A, token, pid, host, NOW.isoformat(), NOW.isoformat()),
        )
        connection.commit()

    _observe(tmp_path, plant)


class _FailingEvents(DbEvents):
    """`DbEvents` whose insert of an event of `kind` raises `error`; every other kind is inserted."""

    def __init__(self, store: SqliteClient, kind: str, error: BaseException) -> None:
        super().__init__(store)
        self._kind = kind
        self._error = error

    def insert(self, **fields: Any) -> EventRow:
        if fields["kind"] == self._kind:
            raise self._error
        return super().insert(**fields)


class _RecordingLeases(DbLeases):
    """`DbLeases` that keeps every exception its `take_lease` raised, then raises it."""

    def __init__(self, store: SqliteClient) -> None:
        super().__init__(store)
        self.raised: list[BaseException] = []

    def take_lease(self, run_id: str, **fields: Any) -> LeaseTake:
        try:
            return super().take_lease(run_id, **fields)
        except BaseException as error:
            self.raised.append(error)
            raise


def _recording(made: list[_RecordingLeases]) -> Callable[[SqliteClient], DbLeases]:
    def build(client: SqliteClient) -> DbLeases:
        leases = _RecordingLeases(client)
        made.append(leases)
        return leases

    return build
```

- [ ] **Step 2: Write the failing tests (`S` 1-7, 9-12, 41)**

Append to the end of `tests/modules/runstore/adapters/test_db_run_store.py`:

```python
def test_a_first_take_lease_writes_one_lease_acquired_event(tmp_path):
    ticks = _Ticks()
    store = _store(tmp_path, clock=ticks)
    try:
        taken = _take(store, claims=["card:b", "card:a"])
        project_id = store.project_id
    finally:
        store.close()

    (event,) = _events(tmp_path)
    assert taken.displaced is None
    assert (event.kind, event.source, event.project_id, event.schema, event.run_seq) == ("lease_acquired", "live", project_id, 1, 1)
    assert (event.story_id, event.card_id, event.phase, event.attempt) == _NO_COORDINATES
    assert event.payload == {"token": "t1", "pid": 1, "host": "h", "claims": ["card:b", "card:a"]}
    assert event.ts == JournalLine.ts_text(ticks.readings[0])
    assert ticks.threads == [f"unlit-store-writer-{RUN_A}"]


def test_a_take_lease_with_no_claims_records_an_empty_claims_list(tmp_path):
    store = _store(tmp_path)
    try:
        _take(store)
    finally:
        store.close()

    (event,) = _events(tmp_path)
    assert event.payload["claims"] == []


def test_a_take_over_a_dead_holder_writes_lease_taken_over_naming_it(tmp_path):
    store = _store(tmp_path)
    try:
        _plant_holder(tmp_path)
        taken = _take(store, now=_at(1), live=False, claims=["card:a"])
    finally:
        store.close()

    (event,) = _events(tmp_path)
    assert taken.displaced is not None and taken.displaced.token == "t0"
    assert (event.kind, event.run_seq) == ("lease_taken_over", 1)
    assert (event.story_id, event.card_id, event.phase, event.attempt) == _NO_COORDINATES
    assert event.payload == {
        "token": "t1",
        "pid": 1,
        "host": "h",
        "displaced": {"pid": 7, "host": "other-box", "heartbeat_at": NOW.isoformat()},
    }


def test_a_re_take_under_the_same_token_writes_lease_taken_over(tmp_path):
    store = _store(tmp_path)
    try:
        _take(store)
        taken = _take(store, pid=2, host="h2", now=_at(1))
    finally:
        store.close()

    events = _events(tmp_path)
    assert taken.displaced is not None and taken.displaced.token == "t1"
    assert [(event.kind, event.run_seq) for event in events] == [("lease_acquired", 1), ("lease_taken_over", 2)]
    assert events[1].payload == {
        "token": "t1",
        "pid": 2,
        "host": "h2",
        "displaced": {"pid": 1, "host": "h", "heartbeat_at": NOW.isoformat()},
    }


def test_a_failed_lease_event_rolls_the_take_back_and_leaves_the_store_unbound(tmp_path):
    store = _store(
        tmp_path,
        events=lambda client: _FailingEvents(client, "lease_acquired", sqlite3.OperationalError("disk I/O error")),
    )
    try:
        with pytest.raises(sqlite3.OperationalError, match="disk I/O error"):
            _take(store, claims=["card:a"])
        state = (_lease(tmp_path), _claims(tmp_path), _events(tmp_path))
        line = store.record_run(_run(tmp_path / "repo"))
    finally:
        store.close()

    assert state == (None, [], [])
    assert line.seq == 1


def test_a_busy_re_run_of_take_lease_commits_one_event_and_every_claim(tmp_path):
    pauses: list[float] = []
    calls: list[int] = []
    store = _store(tmp_path, retry=_retry(pauses), events=lambda client: _BusyAfterInsert(client, calls))
    try:
        _take(store, claims=(key for key in ["card:a", "card:b"]))
    finally:
        store.close()

    events = _events(tmp_path)
    assert (len(calls), len(pauses)) == (2, 1)
    assert [(event.kind, event.run_seq) for event in events] == [("lease_acquired", 1)]
    assert events[0].payload["claims"] == ["card:a", "card:b"]
    assert _claims(tmp_path) == [("card:a", RUN_A), ("card:b", RUN_A)]


def test_a_lease_event_takes_a_run_seq_but_is_no_node_line(tmp_path):
    store = _store(tmp_path)
    try:
        _take(store)
        line = store.record_run(_run(tmp_path / "repo"))
    finally:
        store.close()

    assert [(event.kind, event.run_seq) for event in _events(tmp_path)] == [("lease_acquired", 1), ("run_upsert", 2)]
    assert line.seq == 2
    assert _lines(tmp_path) == [line]


def test_a_take_refused_by_a_live_lease_records_one_claim_conflict(tmp_path):
    made: list[_RecordingLeases] = []
    store = _store(tmp_path, leases=_recording(made))
    try:
        _plant_holder(tmp_path)
        with pytest.raises(LeaseHeldError) as caught:
            _take(store, claims=["card:a"])
        project_id = store.project_id
    finally:
        store.close()

    (event,) = _events(tmp_path)
    lease = _lease(tmp_path)
    assert len(made[0].raised) == 1 and caught.value is made[0].raised[0]
    assert lease is not None and (lease.token, lease.pid, lease.host) == ("t0", 7, "other-box")
    assert _claims(tmp_path) == []
    assert (event.kind, event.source, event.project_id, event.schema, event.run_seq) == ("claim_conflict", "live", project_id, 1, 1)
    assert (event.story_id, event.card_id, event.phase, event.attempt) == _NO_COORDINATES
    assert event.payload == {"key": None, "holder_run": RUN_A, "holder_pid": 7, "holder_host": "other-box"}


def test_a_take_refused_by_a_held_claim_records_its_key_and_holder(tmp_path):
    other, store = _store(tmp_path, RUN_B), _store(tmp_path)
    try:
        _take(other, "tb", pid=2, host="h2", claims=["card:a"])
        with pytest.raises(ClaimHeldError) as caught:
            _take(store, claims=["card:z", "card:a"])
    finally:
        store.close()
        other.close()

    (event,) = _events(tmp_path)
    assert caught.value.key == "card:a"
    assert _lease(tmp_path) is None
    assert _claims(tmp_path) == [("card:a", RUN_B)]
    assert event.kind == "claim_conflict"
    assert event.payload == {"key": "card:a", "holder_run": RUN_B, "holder_pid": 2, "holder_host": "h2"}


def test_a_failed_claim_conflict_write_is_logged_and_the_refusal_still_raised(tmp_path, caplog):
    caplog.set_level(logging.WARNING, logger="unlit.modules.runstore.adapters.db_run_store")
    made: list[_RecordingLeases] = []
    store = _store(
        tmp_path,
        leases=_recording(made),
        events=lambda client: _FailingEvents(client, "claim_conflict", sqlite3.OperationalError("disk I/O error")),
    )
    try:
        _plant_holder(tmp_path)
        with pytest.raises(LeaseHeldError) as caught:
            _take(store)
    finally:
        store.close()

    warnings = [record for record in caplog.records if record.name == "unlit.modules.runstore.adapters.db_run_store"]
    assert caught.value is made[0].raised[0]
    assert _events(tmp_path) == []
    (warning,) = warnings
    assert warning.levelno == logging.WARNING
    assert RUN_A in warning.getMessage() and "disk I/O error" in warning.getMessage()
    assert warning.exc_info is not None and isinstance(warning.exc_info[1], sqlite3.OperationalError)


def test_a_base_exception_from_the_claim_conflict_job_propagates(tmp_path):
    store = _store(tmp_path, events=lambda client: _FailingEvents(client, "claim_conflict", KeyboardInterrupt()))
    try:
        _plant_holder(tmp_path)
        with pytest.raises(KeyboardInterrupt):
            _take(store)
    finally:
        store.close()

    assert _events(tmp_path) == []


def test_take_lease_binds_the_store_after_the_commit_and_a_refusal_keeps_the_binding(tmp_path):
    store = _store(tmp_path)
    try:
        _take(store)
        with pytest.raises(LeaseHeldError):
            _take(store, "t2")
        landed = store.submit(_inserting("landed"), operation="landed", fenced=True)
        _steal(tmp_path, "t3")
        with pytest.raises(LeaseLostError) as caught:
            store.submit(_inserting("fenced"), operation="fenced", fenced=True)
    finally:
        store.close()

    assert landed == "landed"
    assert caught.value.holder is not None and caught.value.holder.token == "t3"
    assert _observe(tmp_path, lambda connection: _meta_keys(connection, "fenced")) == []
```

- [ ] **Step 3: Run them to verify they fail**

Run: `uv run pytest tests/modules/runstore/adapters/test_db_run_store.py -q -k "take or lease_event or claim_conflict"`
Expected: FAIL with `AttributeError: 'DbRunStore' object has no attribute 'take_lease'`.

- [ ] **Step 4: Implement `take_lease` and `_record_claim_conflict`**

In `unlit/modules/runstore/adapters/db_run_store.py`:

Add `import logging` after `import os`'s neighbours in sorted order (`import logging` before `import os`). Add
`from unlit.kernel.logic.iso import iso` after `from unlit.infra.sql.transactions import immediate, is_busy`. Change
the errors import to `from unlit.modules.runstore.domain.errors import ClaimHeldError, LeaseHeldError, LeaseLostError`
and add `from unlit.modules.runstore.domain.lease_row import LeaseRow, LeaseTake` after the `journal` import (keep
`ruff`'s order: `event_row`, `journal`, `lease_row`).

After the `_FORKED` constant and its docstring, add:

```python
_log = logging.getLogger(__name__)
```

Add these two methods after `pending_comments` and before `_drain`:

```python
    def take_lease(
        self,
        *,
        token: str,
        pid: int,
        host: str,
        now: datetime,
        is_live: Callable[[LeaseRow], bool],
        claims: Iterable[str] = (),
    ) -> LeaseTake:
        """Take this run's lease under `token`, with every key of `claims`, in one transaction, and bind the store to it.

        `claims` is read once, before the job, so a busy re-run claims every key. A live lease of this run under another
        token (by `is_live`) raises `LeaseHeldError`; then the first key, in the order given, that another run of this
        project holds under a live lease raises `ClaimHeldError`; only then are the lease (window open, acquired and
        beating at `now`) and every claim upserted and one live event inserted: `lease_acquired`, with the claim keys in
        the order given, when nothing was displaced; `lease_taken_over`, naming the displaced row's pid, host and
        heartbeat, otherwise, even under the same token. The event spends a `run_seq` and is no node line. Any raise
        rolls all of it back, spends no `run_seq` and leaves the bound token as it was; on success the store is bound to
        `token` after the commit and before any other job runs. Unfenced. A refusal is then recorded as one
        `claim_conflict` event by a job of its own, and the same exception object is raised; an `Exception` from that
        job is logged as a warning naming the run and the failure, and the refusal is still raised. Raises as `submit`
        does.
        """
        keys = tuple(claims)

        def job(connection: sqlite3.Connection) -> LeaseTake:
            taken = self._leases.take_lease(
                self._run_id,
                project_id=self._project_id,
                token=token,
                pid=pid,
                host=host,
                now=now,
                is_live=is_live,
                claims=keys,
            )
            displaced = taken.displaced
            if displaced is None:
                self._insert_event("lease_acquired", {"token": token, "pid": pid, "host": host, "claims": list(keys)})
            else:
                self._insert_event(
                    "lease_taken_over",
                    {
                        "token": token,
                        "pid": pid,
                        "host": host,
                        "displaced": {
                            "pid": displaced.pid,
                            "host": displaced.host,
                            "heartbeat_at": iso(displaced.heartbeat_at),
                        },
                    },
                )
            return taken

        try:
            return self.submit(job, operation="take_lease", after_commit=lambda: self.bind_lease(token))
        except (LeaseHeldError, ClaimHeldError) as refusal:
            self._record_claim_conflict(refusal)
            raise

    def _record_claim_conflict(self, refusal: LeaseHeldError | ClaimHeldError) -> None:
        key = refusal.key if isinstance(refusal, ClaimHeldError) else None
        holder = refusal.holder
        payload = {"key": key, "holder_run": holder.run_id, "holder_pid": holder.pid, "holder_host": holder.host}
        try:
            self.submit(lambda connection: self._insert_event("claim_conflict", payload), operation="claim_conflict")
        except Exception as failure:
            _log.warning(
                "run %s: take_lease was refused but its claim_conflict event was not recorded: %s",
                self._run_id,
                failure,
                exc_info=True,
            )
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/runstore/adapters/test_db_run_store.py -q`
Expected: all pass, the earlier tests included.

- [ ] **Step 6: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runstore/adapters/db_run_store.py tests/modules/runstore/adapters/test_db_run_store.py
git commit -m "runstore: DbRunStore.take_lease takes the lease and its claims in one job, its event beside them, and records a refusal as claim_conflict (ec1565e2)"
```

---

### Task 3: The other lease writers, `pending_controls` and `mark_control_handled` (B2, B3, B4)

**Files:**
- Modify: `unlit/modules/runstore/adapters/db_run_store.py` (lease-row import gains `ControlRow`; seven methods after
  `_record_claim_conflict`; the class docstring)
- Test: `tests/modules/runstore/adapters/test_db_run_store.py` (rows added to three existing parametrized tests; new
  helpers and tests appended)

**Interfaces:**
- Consumes: from Task 2, `take_lease`, `_take`, `_leases`, `_lease`, `_claims`, `_plant_holder`, `_FailingEvents`;
  from Task 1, `DbLeases.pending_controls(..., connection=...)`.
- Produces (used by Tasks 4 and 5):
  - `DbRunStore.release_claims(self, token: str) -> None`
  - `DbRunStore.beat(self, token: str, now: datetime) -> None` (coalesced)
  - `DbRunStore.close_window(self, token: str) -> None` (coalesced)
  - `DbRunStore.release_lease(self, token: str) -> None`
  - `DbRunStore.adopt_lease(self, token: str) -> LeaseRow`
  - `DbRunStore.set_lease_holder(self, token: str, *, pid: int, host: str) -> None` (coalesced)
  - `DbRunStore.pending_controls(self, token: str) -> list[ControlRow]`
  - `DbRunStore.mark_control_handled(self, seq: int, now: datetime) -> None`

- [ ] **Step 1: Add rows to three existing parametrized tests**

In `tests/modules/runstore/adapters/test_db_run_store.py`, change the lease-row import to
`from unlit.modules.runstore.domain.lease_row import ClaimRow, ControlRow, LeaseRow, LeaseTake`.

In `test_the_read_methods_do_not_use_the_writer`'s table, add as its last row:

```python
    pytest.param(lambda store: store.pending_controls("t1"), [], id="pending_controls"),
```

In `test_a_checkpoint_or_comment_call_after_close_raises_programming_error`'s table, add as its last rows:

```python
    pytest.param(lambda store: _take(store), id="take_lease"),
    pytest.param(lambda store: store.release_claims("t1"), id="release_claims"),
    pytest.param(lambda store: store.beat("t1", NOW), id="beat"),
    pytest.param(lambda store: store.close_window("t1"), id="close_window"),
    pytest.param(lambda store: store.release_lease("t1"), id="release_lease"),
    pytest.param(lambda store: store.adopt_lease("t1"), id="adopt_lease"),
    pytest.param(lambda store: store.set_lease_holder("t1", pid=2, host="h2"), id="set_lease_holder"),
    pytest.param(lambda store: store.pending_controls("t1"), id="pending_controls"),
    pytest.param(lambda store: store.mark_control_handled(0, NOW), id="mark_control_handled"),
```

In `test_a_checkpoint_or_comment_write_from_inside_a_job_raises_instead_of_deadlocking`'s table, add as its last rows:

```python
    pytest.param("take_lease", lambda store: _take(store), id="take_lease"),
    pytest.param("release_claims", lambda store: store.release_claims("t1"), id="release_claims"),
    pytest.param("beat", lambda store: store.beat("t1", NOW), id="beat"),
    pytest.param("close_window", lambda store: store.close_window("t1"), id="close_window"),
    pytest.param("release_lease", lambda store: store.release_lease("t1"), id="release_lease"),
    pytest.param("adopt_lease", lambda store: store.adopt_lease("t1"), id="adopt_lease"),
    pytest.param("set_lease_holder", lambda store: store.set_lease_holder("t1", pid=2, host="h2"), id="set_lease_holder"),
    pytest.param("mark_control_handled", lambda store: store.mark_control_handled(0, NOW), id="mark_control_handled"),
```

(`_take` is defined at the end of the file; a lambda resolves it when called, so the order is fine.)

- [ ] **Step 2: Write the new helpers and failing tests (`S` 8, 13-40)**

Append to the end of `tests/modules/runstore/adapters/test_db_run_store.py`:

```python
def _plant_control(tmp_path: Path, command: str = "pause", *, token: str = "t1", run_id: str = RUN_A) -> ControlRow:
    observer = _parts(tmp_path)[0]
    try:
        with observer.connect() as connection:
            project_id = connection.execute("SELECT MIN(id) FROM projects").fetchone()[0]
            row = DbLeases(observer).add_control(run_id, project_id=project_id, lease=token, command=command, requested_at=NOW)
            connection.commit()
        return row
    finally:
        observer.close()


def _plant_claim(tmp_path: Path, key: str, *, run_id: str, token: str) -> None:
    def plant(connection: sqlite3.Connection) -> None:
        project_id = connection.execute("SELECT MIN(id) FROM projects").fetchone()[0]
        connection.execute(
            "INSERT INTO run_claims (project_id, key, run_id, token, claimed_at) VALUES (?, ?, ?, ?, ?)",
            (project_id, key, run_id, token, NOW.isoformat()),
        )
        connection.commit()

    _observe(tmp_path, plant)


def _handled_at(tmp_path: Path, run_id: str = RUN_A) -> list[datetime | None]:
    return [row.handled_at for row in _leases(tmp_path, lambda leases: leases.control_requests(run_id))]


def _insert_request(connection: sqlite3.Connection, project_id: int, seq: int, token: str) -> None:
    connection.execute(
        "INSERT INTO run_controls (project_id, run_id, seq, lease, command, requested_at, handled_at)"
        " VALUES (?, ?, ?, ?, 'pause', ?, NULL)",
        (project_id, RUN_A, seq, token, NOW.isoformat()),
    )


def test_the_other_lease_writes_record_no_event(tmp_path):
    store = _store(tmp_path)
    try:
        _take(store, claims=["card:a"])
        store.beat("t1", _at(1))
        store.close_window("t1")
        store.set_lease_holder("t1", pid=2, host="h2")
        store.bind_lease(None)
        store.adopt_lease("t1")
        store.release_claims("t1")
        store.release_lease("t1")
    finally:
        store.close()

    assert [event.kind for event in _events(tmp_path)] == ["lease_acquired"]


def test_mark_control_handled_writes_one_control_handled_event_with_the_row(tmp_path):
    ticks = _Ticks()
    store = _store(tmp_path, clock=ticks)
    try:
        _plant_control(tmp_path, "cancel")
        store.mark_control_handled(0, _at(1))
        project_id = store.project_id
    finally:
        store.close()

    (event,) = _events(tmp_path)
    assert (event.kind, event.source, event.project_id, event.schema, event.run_seq) == ("control_handled", "live", project_id, 1, 1)
    assert (event.story_id, event.card_id, event.phase, event.attempt) == _NO_COORDINATES
    assert event.payload == {"command": "cancel", "control_seq": 0, "handled_at": _at(1).isoformat()}
    assert event.ts == JournalLine.ts_text(ticks.readings[0])
    assert _handled_at(tmp_path) == [_at(1)]


@pytest.mark.parametrize("marks, handled, stamps", [
    pytest.param([(5, 1)], [None], [], id="unknown-seq"),
    pytest.param([(0, 1), (0, 2)], [_at(1)], [_at(1).isoformat()], id="handled-twice"),
])
def test_mark_control_handled_changes_nothing_for_an_unknown_or_handled_seq(tmp_path, marks, handled, stamps):
    store = _store(tmp_path)
    try:
        _plant_control(tmp_path)
        for seq, minute in marks:
            store.mark_control_handled(seq, _at(minute))
    finally:
        store.close()

    assert _handled_at(tmp_path) == handled
    assert [event.payload["handled_at"] for event in _events(tmp_path)] == stamps


def test_a_failed_control_handled_insert_leaves_the_request_pending(tmp_path):
    store = _store(
        tmp_path,
        events=lambda client: _FailingEvents(client, "control_handled", sqlite3.OperationalError("disk I/O error")),
    )
    try:
        _plant_control(tmp_path)
        with pytest.raises(sqlite3.OperationalError, match="disk I/O error"):
            store.mark_control_handled(0, _at(1))
    finally:
        store.close()

    assert _handled_at(tmp_path) == [None]
    assert _events(tmp_path) == []


def test_heartbeat_writes_waiting_together_share_one_transaction(tmp_path):
    store = _store(tmp_path)
    try:
        _take(store)
        statements = _traced(store)
        with _Gate(store):
            statements.clear()
            callers = _enqueue_in_order(store, [
                lambda: store.beat("t1", _at(1)),
                lambda: store.close_window("t1"),
                lambda: store.set_lease_holder("t1", pid=2, host="h2"),
            ])
        _wait_all(callers)
    finally:
        store.close()

    lease = _lease(tmp_path)
    assert [(caller.value, caller.error) for caller in callers] == [(None, None)] * 3
    assert lease is not None and (lease.heartbeat_at, lease.accepting, lease.pid, lease.host) == (_at(1), False, 2, "h2")
    assert (_begins(statements), _savepoints(statements)) == (1, 3)


def test_two_beats_in_one_batch_leave_the_later_heartbeat(tmp_path):
    store = _store(tmp_path)
    try:
        _take(store)
        statements = _traced(store)
        with _Gate(store):
            statements.clear()
            callers = _enqueue_in_order(store, [lambda: store.beat("t1", _at(1)), lambda: store.beat("t1", _at(2))])
        _wait_all(callers)
    finally:
        store.close()

    lease = _lease(tmp_path)
    assert [caller.error for caller in callers] == [None, None]
    assert lease is not None and lease.heartbeat_at == _at(2)
    assert _begins(statements) == 1


def test_a_stale_token_heartbeat_in_a_batch_changes_nothing_and_fails_no_one(tmp_path):
    store = _store(tmp_path)
    try:
        _take(store)
        statements = _traced(store)
        with _Gate(store):
            statements.clear()
            callers = _enqueue_in_order(store, [
                lambda: store.close_window("stale"),
                lambda: store.beat("t1", _at(1)),
                lambda: store.set_lease_holder("stale", pid=9, host="other"),
            ])
        _wait_all(callers)
    finally:
        store.close()

    lease = _lease(tmp_path)
    assert [(caller.value, caller.error) for caller in callers] == [(None, None)] * 3
    assert lease is not None
    assert (lease.token, lease.heartbeat_at, lease.accepting, lease.pid, lease.host) == ("t1", _at(1), True, 1, "h")
    assert _begins(statements) == 1


def test_heartbeats_racing_records_all_land(tmp_path):
    repo = tmp_path / "repo"
    store = _store(tmp_path)
    start = threading.Barrier(4)

    def work(worker: int) -> None:
        start.wait(TIMEOUT)
        for i in range(10):
            store.beat("t1", NOW)
            store.record_attempt("story-a", "card-a", "implement", _attempt(repo, worker * 10 + i + 1))

    try:
        _take(store)
        callers = [_Caller(work, worker) for worker in range(4)]
        _wait_all(callers)
    finally:
        store.close()

    events = _events(tmp_path)
    assert [caller.error for caller in callers] == [None] * 4
    assert (events[0].kind, events[0].run_seq) == ("lease_acquired", 1)
    assert [event.run_seq for event in events[1:]] == list(range(2, 42))
    assert sorted(line.seq for line in _lines(tmp_path)) == list(range(2, 42))
    assert _count(tmp_path, "attempts") == 40


def test_record_jobs_never_batch_with_beats(tmp_path):
    store = _store(tmp_path)
    try:
        _take(store)
        statements = _traced(store)
        with _Gate(store):
            statements.clear()
            callers = _enqueue_in_order(store, [
                lambda: store.beat("t1", _at(1)),
                lambda: store.record_story(_STORY),
                lambda: store.beat("t1", _at(2)),
            ])
        _wait_all(callers)
    finally:
        store.close()

    assert [caller.error for caller in callers] == [None] * 3
    assert (_begins(statements), _savepoints(statements)) == (3, 0)
    assert [line.event for line in _lines(tmp_path)] == ["story_upsert"]


def test_a_lost_lease_writes_no_event_and_no_row(tmp_path):
    store = _store(tmp_path)
    try:
        store.record_run(_run(tmp_path / "repo"))
        _take(store)
        _steal(tmp_path)
        with pytest.raises(LeaseLostError):
            store.record_story(_STORY)
    finally:
        store.close()

    assert [event.kind for event in _events(tmp_path)] == ["run_upsert", "lease_acquired"]
    assert _count(tmp_path, "stories") == 0


def test_a_lease_is_touched_only_through_its_own_token(tmp_path):
    store = _store(tmp_path)
    try:
        lease = _take(store, pid=42, live=False).lease
        held = _lease(tmp_path)
        store.beat("other", _at(1))
        store.close_window("other")
        store.release_lease("other")
        untouched = _lease(tmp_path)
        store.beat("t1", _at(1))
        store.close_window("t1")
        moved = _lease(tmp_path)
        store.release_lease("t1")
        released = (_lease(tmp_path), _lease(tmp_path, "run-never-leased"))
    finally:
        store.close()

    assert lease == LeaseRow(run_id=RUN_A, token="t1", pid=42, host="h", acquired_at=NOW, heartbeat_at=NOW, accepting=True)
    assert held == untouched == lease
    assert moved is not None and (moved.heartbeat_at, moved.acquired_at, moved.accepting) == (_at(1), NOW, False)
    assert released == (None, None)


def test_set_lease_holder_moves_pid_and_host_only_for_its_own_token(tmp_path):
    store = _store(tmp_path)
    try:
        lease = _take(store, pid=42, live=False).lease
        store.set_lease_holder("other", pid=7, host="elsewhere")
        untouched = _lease(tmp_path)
        store.set_lease_holder("t1", pid=7, host="elsewhere")
        moved = _lease(tmp_path)
    finally:
        store.close()

    assert untouched == lease
    assert moved == replace(lease, pid=7, host="elsewhere")


def test_adopt_lease_binds_the_held_token_and_numbers_after_the_last_line(tmp_path):
    repo = tmp_path / "repo"
    first, second = _store(tmp_path), _store(tmp_path)
    try:
        _take(first, live=False)
        first_line = first.record_run(_run(repo))
        first.bind_lease(None)
        held = second.adopt_lease("t1")
        second_line = second.record_run(_run(repo))
        thief = _store(tmp_path)
        try:
            _take(thief, "thief", pid=9, now=_at(1), live=False)
        finally:
            thief.close()
        with pytest.raises(LeaseLostError) as caught:
            second.record_run(_run(repo))
    finally:
        first.close()
        second.close()

    assert (first_line.seq, held.token, second_line.seq) == (2, "t1", 3)
    assert caught.value.holder is not None and caught.value.holder.token == "thief"


def test_adopt_lease_refuses_a_token_that_does_not_hold_the_run(tmp_path):
    store = _store(tmp_path)
    try:
        with pytest.raises(LeaseLostError) as missing:
            store.adopt_lease("t1")
        _take(store, "t2", live=False)
        store.bind_lease(None)
        with pytest.raises(LeaseLostError) as other:
            store.adopt_lease("t1")
        line = store.record_run(_run(tmp_path / "repo"))
    finally:
        store.close()

    assert missing.value.holder is None
    assert other.value.holder is not None and other.value.holder.token == "t2"
    assert line.event == "run_upsert"


def test_reacquiring_a_lease_replaces_the_old_token_and_other_runs_are_untouched(tmp_path):
    other, store = _store(tmp_path, RUN_B), _store(tmp_path)
    try:
        theirs = _take(other, "new", pid=7, live=False).lease
        _take(store, "old", live=False)
        store.close_window("old")
        fresh = _take(store, "new", pid=2, now=_at(5), live=False).lease
        store.beat("old", _at(9))
        store.close_window("old")
        store.release_lease("old")
        kept = _lease(tmp_path)
        rows = _observe(
            tmp_path, lambda connection: connection.execute("SELECT COUNT(*) FROM run_leases WHERE run_id = ?", (RUN_A,)).fetchone()[0]
        )
        store.release_lease("new")
        after = (_lease(tmp_path), _lease(tmp_path, RUN_B))
    finally:
        store.close()
        other.close()

    assert (kept, fresh.accepting, rows) == (fresh, True, 1)
    assert after == (None, theirs)


def test_a_request_from_another_connection_is_pending_for_its_lease_only(tmp_path):
    store = _store(tmp_path)
    try:
        first = _plant_control(tmp_path, "pause", token="t1")
        second = _plant_control(tmp_path, "cancel", token="old")
        before = store.pending_controls("t1")
        store.mark_control_handled(0, _at(1))
        after = store.pending_controls("t1")
    finally:
        store.close()

    assert first == ControlRow(run_id=RUN_A, seq=0, lease="t1", command="pause", requested_at=NOW, handled_at=None)
    assert (second.seq, before, after) == (1, [first], [])
    assert _handled_at(tmp_path) == [_at(1), None]
    assert [row.seq for row in _leases(tmp_path, lambda leases: leases.control_requests(RUN_A, lease="old"))] == [1]
    assert _leases(tmp_path, lambda leases: leases.control_requests("run-never-controlled")) == []


def test_control_requests_are_handled_per_run(tmp_path):
    store = _store(tmp_path)
    try:
        a = _plant_control(tmp_path, "pause", token="t1")
        b = _plant_control(tmp_path, "cancel", token="t9", run_id=RUN_B)
        c = _plant_control(tmp_path, "cancel", token="t1")
        store.mark_control_handled(0, _at(2))
    finally:
        store.close()

    assert (a.seq, b.seq, c.seq) == (0, 0, 1)
    assert (_handled_at(tmp_path), _handled_at(tmp_path, RUN_B)) == ([_at(2), None], [None])


def test_take_lease_refuses_a_live_foreign_lease(tmp_path):
    mine, other = _store(tmp_path), _store(tmp_path)
    try:
        _take(mine)
        with pytest.raises(LeaseHeldError) as caught:
            _take(other, "t2", pid=2, now=_at(1), claims=["card:x"])
    finally:
        mine.close()
        other.close()

    kept = _lease(tmp_path)
    assert caught.value.holder.token == "t1"
    assert kept is not None and kept.token == "t1"
    assert _leases(tmp_path, lambda leases: leases.held_claims(RUN_A, "t2")) == []


def test_take_lease_takes_over_a_dead_lease(tmp_path):
    first, second, fresh_store = _store(tmp_path), _store(tmp_path), _store(tmp_path, RUN_B)
    try:
        _take(first)
        first.close_window("t1")
        took = _take(second, "t2", pid=2, host="h2", now=_at(5), live=False)
        fresh = _take(fresh_store, "t3", pid=3)
    finally:
        first.close()
        second.close()
        fresh_store.close()

    assert took.displaced is not None and took.displaced.token == "t1"
    assert took.lease == LeaseRow(
        run_id=RUN_A, token="t2", pid=2, host="h2", acquired_at=_at(5), heartbeat_at=_at(5), accepting=True
    )
    assert _lease(tmp_path) == took.lease
    assert fresh.displaced is None


def test_claims_are_all_or_nothing(tmp_path):
    a, b = _store(tmp_path), _store(tmp_path, RUN_B)
    try:
        _take(a, "ta", claims=["card:x"])
        with pytest.raises(ClaimHeldError) as caught:
            _take(b, "tb", pid=2, claims=["card:y", "card:x"])
    finally:
        a.close()
        b.close()

    assert caught.value.key == "card:x"
    assert (caught.value.holder.run_id, caught.value.holder.token) == (RUN_A, "ta")
    assert _lease(tmp_path, RUN_B) is None
    assert _claims(tmp_path) == [("card:x", RUN_A)]


def test_a_claim_under_a_dead_lease_is_overwritten(tmp_path):
    a, b = _store(tmp_path), _store(tmp_path, RUN_B)
    try:
        _take(a, "ta", claims=["card:x"])
        took = _take(b, "tb", pid=2, now=_at(3), live=False, claims=["card:x"])
    finally:
        a.close()
        b.close()

    kept = _lease(tmp_path)
    assert took.displaced is None
    assert _leases(tmp_path, lambda leases: leases.held_claims(RUN_B, "tb")) == [
        ClaimRow(key="card:x", run_id=RUN_B, token="tb", claimed_at=_at(3))
    ]
    assert _leases(tmp_path, lambda leases: leases.held_claims(RUN_A, "ta")) == []
    assert kept is not None and kept.token == "ta"


def test_a_resume_rewrites_its_own_runs_claims(tmp_path):
    keys = ["card:x", "branch:m10/x"]
    first, second = _store(tmp_path), _store(tmp_path)
    try:
        _take(first, claims=keys)
        took = _take(second, "t2", pid=2, now=_at(4), live=False, claims=keys)
    finally:
        first.close()
        second.close()

    held = _leases(tmp_path, lambda leases: leases.held_claims(RUN_A, "t2"))
    assert took.displaced is not None and took.displaced.token == "t1"
    assert [(claim.key, claim.token, claim.claimed_at) for claim in held] == [
        ("branch:m10/x", "t2", _at(4)),
        ("card:x", "t2", _at(4)),
    ]
    assert _leases(tmp_path, lambda leases: leases.held_claims(RUN_A, "t1")) == []


def test_release_claims_deletes_only_its_own_tokens_rows(tmp_path):
    a, b = _store(tmp_path), _store(tmp_path, RUN_B)
    try:
        _take(a, "ta", claims=["card:x", "card:y"])
        _take(b, "tb", pid=2, claims=["card:z"])
        _plant_claim(tmp_path, "card:q", run_id=RUN_A, token="stale")
        a.release_claims("nobody")
        a.release_claims("ta")
    finally:
        a.close()
        b.close()

    kept = _lease(tmp_path)
    assert _leases(tmp_path, lambda leases: leases.held_claims(RUN_A, "ta")) == []
    assert [claim.key for claim in _leases(tmp_path, lambda leases: leases.held_claims(RUN_A, "stale"))] == ["card:q"]
    assert [claim.key for claim in _leases(tmp_path, lambda leases: leases.held_claims(RUN_B, "tb"))] == ["card:z"]
    assert kept is not None and kept.token == "ta"


def test_the_new_owner_continues_the_sequence(tmp_path):
    repo = tmp_path / "repo"
    a, b = _store(tmp_path), _store(tmp_path)
    try:
        _take(a)
        a_line = a.record_run(_run(repo))
        _take(b, "t2", pid=2, now=_at(1), live=False)
        b_line = b.record_run(_run(repo, status="stopped"))
    finally:
        a.close()
        b.close()

    assert (a_line.seq, b_line.seq) == (2, 4)
    assert [line.seq for line in _lines(tmp_path)] == [2, 4]


@pytest.mark.parametrize("prepare, write, comment", [
    pytest.param(lambda store: None, lambda store: _save(store), None, id="save_checkpoint"),
    pytest.param(lambda store: None, lambda store: _save(store, floor=FLOOR), None, id="save_checkpoint-with-floor"),
    pytest.param(lambda store: None, lambda store: _enqueue(store, "k1"), None, id="enqueue_comment"),
    pytest.param(
        lambda store: _enqueue(store, "k1"),
        lambda store: store.mark_comment_posted("k1", "c-101", _at(2)),
        ("pending", None, 0, None),
        id="mark_comment_posted",
    ),
    pytest.param(
        lambda store: _enqueue(store, "k1"),
        lambda store: store.record_comment_failure("k1"),
        ("pending", None, 0, None),
        id="record_comment_failure",
    ),
    pytest.param(lambda store: None, lambda store: store.record_run(_run(Path("/repo"))), None, id="record_run"),
])
def test_every_fenced_write_of_a_store_taken_over_by_take_lease_raises_and_writes_nothing(tmp_path, prepare, write, comment):
    store, thief = _store(tmp_path), _store(tmp_path)
    try:
        _take(store)
        prepare(store)
        _take(thief, "t2", pid=2, now=_at(1), live=False)
        with pytest.raises(LeaseLostError) as caught:
            write(store)
    finally:
        store.close()
        thief.close()

    counts = (_count(tmp_path, "checkpoints"), _count(tmp_path, "checkpoint_floors"), _count(tmp_path, "runs"))
    assert (caught.value.run_id, caught.value.holder.token) == (RUN_A, "t2")
    assert (counts, _state(tmp_path, "k1")) == ((0, 0, 0), comment)


def test_a_refused_floor_under_a_lease_taken_by_take_lease_keeps_the_lease(tmp_path):
    store = _store(tmp_path)
    try:
        _take(store)
        with pytest.raises(sqlite3.IntegrityError):
            _save(store, floor=replace(FLOOR, floor=-1))
        counts = (_count(tmp_path, "checkpoints"), _count(tmp_path, "checkpoint_floors"))
        lease = _lease(tmp_path)
        saved = _save(store, floor=FLOOR)
    finally:
        store.close()

    assert (counts, lease.token) == ((0, 0), "t1")
    assert (saved.seq, saved.floor) == (0, FLOOR)


def test_a_refused_enqueue_under_a_taken_lease_writes_nothing(tmp_path):
    store = _store(tmp_path)
    try:
        _take(store)
        _refuse(tmp_path, "board_comments")
        with pytest.raises(sqlite3.IntegrityError):
            _enqueue(store, "k1")
        refused = _comment(tmp_path, "k1")
        _allow(tmp_path, "board_comments")
        again = _enqueue(store, "k1")
    finally:
        store.close()

    assert (refused, again, _state(tmp_path, "k1")) == (None, True, ("pending", None, 0, None))


def test_pending_controls_sees_only_committed_requests(tmp_path):
    inserted, release = threading.Event(), threading.Event()
    store = _store(tmp_path)

    def held_open(connection: sqlite3.Connection) -> None:
        _insert_request(connection, store.project_id, 0, "t1")
        inserted.set()
        assert release.wait(TIMEOUT)

    def insert_then_read(connection: sqlite3.Connection) -> list[ControlRow]:
        _insert_request(connection, store.project_id, 1, "t2")
        return store.pending_controls("t2")

    try:
        writing = _Caller(store.submit, held_open, operation="held_open")
        assert inserted.wait(TIMEOUT)
        during = _Caller(store.pending_controls, "t1").wait()
        release.set()
        writing.wait()
        inside = _Caller(store.submit, insert_then_read, operation="insert_then_read").wait()
        after = ([row.seq for row in store.pending_controls("t1")], [row.seq for row in store.pending_controls("t2")])
    finally:
        release.set()
        store.close()

    assert (during.value, during.error, writing.error) == ([], None, None)
    assert (inside.value, inside.error) == ([], None)
    assert after == ([0], [1])
```

- [ ] **Step 3: Run them to verify they fail**

Run: `uv run pytest tests/modules/runstore/adapters/test_db_run_store.py -q`
Expected: the new tests and the new table rows FAIL with `AttributeError: 'DbRunStore' object has no attribute
'beat'` (or `pending_controls`, `mark_control_handled`, `adopt_lease`, ...); the Task 2 tests still pass.

- [ ] **Step 4: Implement the seven methods**

In `unlit/modules/runstore/adapters/db_run_store.py`, change the lease-row import to
`from unlit.modules.runstore.domain.lease_row import ControlRow, LeaseRow, LeaseTake`.

Append one paragraph to the `DbRunStore` class docstring (after the checkpoint/comment paragraph):

```python
    The lease methods write this run's `run_leases`, `run_claims` and `run_controls` rows through `DbLeases`, each as one
    unfenced job. Every one but `take_lease` touches only rows whose token matches: any other token is a silent no-op.
    `take_lease` and `mark_control_handled` insert their live event in the same transaction; it spends a `run_seq` and
    is no node line. `beat`, `close_window` and `set_lease_holder` may share a transaction with each other.
    `pending_controls` reads on the read connection.
```

Add after `_record_claim_conflict`:

```python
    def release_claims(self, token: str) -> None:
        """Delete this run's claims held under `token`; any other row is untouched. Unfenced. Raises as `submit` does."""
        self.submit(lambda connection: self._leases.release_claims(self._run_id, token), operation="release_claims")

    def beat(self, token: str, now: datetime) -> None:
        """Move this run's lease heartbeat to `now`, if `token` still holds it; otherwise nothing changes.

        Unfenced. May share one transaction, in a savepoint of its own, with the `beat`, `close_window` and
        `set_lease_holder` calls waiting directly behind it, in queue order. Raises as `submit` does.
        """
        self.submit(lambda connection: self._leases.beat(self._run_id, token, now), operation="beat", coalesce=True)

    def close_window(self, token: str) -> None:
        """Stop this run's lease under `token` accepting control requests; otherwise nothing changes.

        Unfenced. May share one transaction, in a savepoint of its own, with the `beat`, `close_window` and
        `set_lease_holder` calls waiting directly behind it, in queue order. Raises as `submit` does.
        """
        self.submit(lambda connection: self._leases.close_window(self._run_id, token), operation="close_window", coalesce=True)

    def release_lease(self, token: str) -> None:
        """Delete this run's lease, if `token` still holds it; otherwise nothing changes. Unfenced. Raises as `submit`
        does."""
        self.submit(lambda connection: self._leases.release_lease(self._run_id, token), operation="release_lease")

    def adopt_lease(self, token: str) -> LeaseRow:
        """Bind this store to `token`, which already holds this run's lease, and return that row; nothing is taken.

        For the detached child of `unlit run --detach`, whose parent took the lease and handed it off. If the row is
        gone or carries another token, `LeaseLostError` names the row in place, or `None`, and the store stays as bound
        as it was. Otherwise the store is bound to `token` after the job and before any other job runs. Unfenced.
        Raises as `submit` does.
        """

        def job(connection: sqlite3.Connection) -> LeaseRow:
            current = self._leases.read_lease(self._run_id)
            if current is None or current.token != token:
                raise LeaseLostError(self._run_id, current)
            return current

        return self.submit(job, operation="adopt_lease", after_commit=lambda: self.bind_lease(token))

    def set_lease_holder(self, token: str, *, pid: int, host: str) -> None:
        """Name `pid` on `host` as this run's lease holder, if `token` still holds it; otherwise nothing changes.

        Unfenced. May share one transaction, in a savepoint of its own, with the `beat`, `close_window` and
        `set_lease_holder` calls waiting directly behind it, in queue order. Raises as `submit` does.
        """
        self.submit(
            lambda connection: self._leases.set_lease_holder(self._run_id, token, pid=pid, host=host),
            operation="set_lease_holder",
            coalesce=True,
        )

    def pending_controls(self, token: str) -> list[ControlRow]:
        """This run's unhandled requests addressed to `token`, in `seq` order. Read on the read connection: it never
        waits for a job and from inside one sees only committed rows."""
        return self.read(lambda connection: self._leases.pending_controls(self._run_id, token, connection=connection))

    def mark_control_handled(self, seq: int, now: datetime) -> None:
        """Record that this run's pending request `seq` was applied at `now`, and its `control_handled` event, in one
        transaction.

        Only a pending request is marked: an unknown `seq`, or one already handled, changes nothing and writes no event,
        so the first `handled_at` stands. The payload is the command, `control_seq` and `handled_at`; the event's `ts`
        is the clock read inside the job. If the event insert raises, the mark is rolled back with it. Unfenced. Raises
        as `submit` does.
        """

        def job(connection: sqlite3.Connection) -> None:
            handled = self._leases.mark_control_handled(self._run_id, seq, now)
            if handled is not None:
                self._insert_event(
                    "control_handled", {"command": handled.command, "control_seq": handled.seq, "handled_at": iso(now)}
                )

        self.submit(job, operation="mark_control_handled")
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/runstore/adapters/test_db_run_store.py -q`
Expected: all pass.

- [ ] **Step 6: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `pass-through` flags one of these methods (it did not flag this shape while planning), follow
its `fix:` line without changing behaviour.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runstore/adapters/db_run_store.py tests/modules/runstore/adapters/test_db_run_store.py
git commit -m "runstore: DbRunStore beats, closes, releases, adopts and re-homes its lease, and reads and marks control requests (ec1565e2)"
```

---

### Task 4: `LocalProcesses` and `Lease` (B6, B7)

**Files:**
- Create: `unlit/infra/processes.py`
- Create: `unlit/modules/runstore/adapters/live_control.py` (this task writes the constants, `_Processes`, `Lease`, `_logged_if_busy`; Task 5 appends `LiveControl`)
- Create: `tests/modules/runstore/adapters/test_live_control.py`

**Interfaces:**
- Consumes: the store methods of Tasks 2-3; `LeaseRow.is_live` (Task 1); `unlit.kernel.time.Clock`,
  `unlit.kernel.identifiers.IdSource`; `StoreBusyError` from `unlit.modules.runstore.domain.errors`.
- Produces:
  - `LocalProcesses()` with `host() -> str`, `pid() -> int`, `alive(pid: int) -> bool` in `unlit.infra.processes`
  - `HEARTBEAT_SECONDS = 5.0`, `CONTROL_POLL_SECONDS = 1.0` in `unlit.modules.runstore.adapters.live_control`
  - `Lease(store: DbRunStore, *, clock: Clock, ids: IdSource, processes: _Processes, claims: Sequence[str] = (), heartbeat: float = HEARTBEAT_SECONDS, pid: int | None = None, host: str | None = None, adopt: str | None = None)`
    with `token: str`, `displaced: LeaseRow | None`, `__enter__() -> Lease`, `__exit__(...) -> None`,
    `hand_off() -> str`, `beat() -> None`, `close_window() -> None`
  - private `_logged_if_busy(write: Callable[[], object], token: str) -> None` (Task 5 uses it)
  - test helpers in `L` that Task 5 uses: `_store`, `_lease`, `_clock`, `_Host`, `_send`, `_requests`, `_read_lease`,
    `_warnings`, `_BusyLeases`, `_busy_leases`, `ALWAYS`, `FakeAgent`, `TIMEOUT`.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/runstore/adapters/test_live_control.py`:

```python
import logging
import os
import re
import socket
import sqlite3
import subprocess
import sys
import threading
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from itertools import count
from pathlib import Path
from typing import Any, NoReturn

import pytest

from unlit.infra.files import LocalFiles
from unlit.infra.ids import RandomIds
from unlit.infra.processes import LocalProcesses
from unlit.infra.sql.client import Migration, SqliteClient
from unlit.modules.runstore.adapters.busy_retry import BusyRetry
from unlit.modules.runstore.adapters.db_checkpoints import DbCheckpoints
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_outbox import DbOutbox
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.db_run_rows import DbRunRows
from unlit.modules.runstore.adapters.db_run_store import DbRunStore
from unlit.modules.runstore.adapters.live_control import CONTROL_POLL_SECONDS, HEARTBEAT_SECONDS, Lease
from unlit.modules.runstore.adapters.runs_database import SCHEMA, SCHEMA_VERSION, RunsDatabase
from unlit.modules.runstore.domain.errors import (
    RETRY_ATTEMPTS,
    ClaimHeldError,
    LeaseHeldError,
    LeaseLostError,
    StoreBusyError,
)
from unlit.modules.runstore.domain.lease_row import LEASE_STALE_SECONDS, ControlRow, LeaseRow, LeaseTake

RUN_A = "run-2026-10-07-01"

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

TIMEOUT = 5.0
"""Bounds a wait on another thread or the event loop; it only expires on failure."""

HEARTBEAT_THREAD = "unlit-lease-heartbeat"

LOGGER = "unlit.modules.runstore.adapters.live_control"

ALWAYS = 10**6
"""A `_BusyLeases` count no test exhausts: the method stays busy."""


def _at(seconds: float) -> datetime:
    return NOW + timedelta(seconds=seconds)


class _Clock:
    """A clock reading `NOW` plus `start` seconds, and `step` seconds more on each later read."""

    def __init__(self, start: float, step: float) -> None:
        self._start = start
        self._step = step
        self._reads = count()

    def now(self) -> datetime:
        return _at(self._start + self._step * next(self._reads))


def _clock(start: float = 0.0, *, step: float = 0.0) -> _Clock:
    return _Clock(start, step)


class _Host:
    """This test's machine: `build-box`, this process pid 4242, and the pids it says are alive."""

    def __init__(self, alive: frozenset[int] = frozenset()) -> None:
        self._alive = alive

    def host(self) -> str:
        return "build-box"

    def pid(self) -> int:
        return 4242

    def alive(self, pid: int) -> bool:
        return pid in self._alive


class FakeAgent:
    def __init__(self) -> None:
        self.paused = 0

    def pause(self) -> None:
        self.paused += 1


def _busy() -> sqlite3.OperationalError:
    error = sqlite3.OperationalError("database is locked")
    error.sqlite_errorcode = sqlite3.SQLITE_BUSY
    return error


class _BusyLeases(DbLeases):
    """`DbLeases` whose methods named in `busy` raise SQLite busy for their first `busy[name]` calls; every attempt of
    such a method appends its name to `calls`."""

    def __init__(self, store: SqliteClient, busy: dict[str, int], calls: list[str]) -> None:
        super().__init__(store)
        self._left = dict(busy)
        self._calls = calls

    def _attempt(self, name: str) -> None:
        if name in self._left:
            self._calls.append(name)
            if self._left[name] > 0:
                self._left[name] -= 1
                raise _busy()

    def beat(self, run_id: str, token: str, now: datetime) -> None:
        self._attempt("beat")
        super().beat(run_id, token, now)

    def close_window(self, run_id: str, token: str) -> None:
        self._attempt("close_window")
        super().close_window(run_id, token)

    def release_claims(self, run_id: str, token: str) -> None:
        self._attempt("release_claims")
        super().release_claims(run_id, token)

    def release_lease(self, run_id: str, token: str) -> None:
        self._attempt("release_lease")
        super().release_lease(run_id, token)

    def mark_control_handled(self, run_id: str, seq: int, now: datetime) -> ControlRow | None:
        self._attempt("mark_control_handled")
        return super().mark_control_handled(run_id, seq, now)


def _busy_leases(calls: list[str], **busy: int) -> Callable[[SqliteClient], DbLeases]:
    return lambda client: _BusyLeases(client, busy, calls)


def _parts(tmp_path: Path) -> tuple[SqliteClient, RunsDatabase]:
    path = tmp_path / "data" / "runs.db"
    return SqliteClient(path, (Migration(SCHEMA_VERSION, SCHEMA),)), RunsDatabase(path, RandomIds())


def _store(
    tmp_path: Path,
    run_id: str = RUN_A,
    *,
    leases: Callable[[SqliteClient], DbLeases] = DbLeases,
    cls: type[DbRunStore] = DbRunStore,
) -> DbRunStore:
    repo = tmp_path / "repo"
    repo.mkdir(parents=True, exist_ok=True)
    client, database = _parts(tmp_path)
    retry = BusyRetry(monotonic=lambda: 0.0, sleep=lambda seconds: None, rng=lambda: 0.0)
    return cls.open(
        client,
        database,
        DbProjects(client, LocalFiles()),
        leases(client),
        DbEvents(client),
        DbRunRows(client),
        DbCheckpoints(client),
        DbOutbox(client),
        _clock(),
        retry,
        repo,
        run_id,
        NOW,
    )


def _lease(store: DbRunStore, **overrides: Any) -> Lease:
    options: dict[str, Any] = {"clock": _clock(), "ids": RandomIds(), "processes": _Host()}
    options.update(overrides)
    return Lease(store, **options)


def _observe[T](tmp_path: Path, query: Callable[[sqlite3.Connection], T]) -> T:
    observer = _parts(tmp_path)[0]
    try:
        with observer.connect() as connection:
            return query(connection)
    finally:
        observer.close()


def _with_leases[T](tmp_path: Path, read: Callable[[DbLeases], T]) -> T:
    observer = _parts(tmp_path)[0]
    try:
        return read(DbLeases(observer))
    finally:
        observer.close()


def _plant(
    tmp_path: Path,
    *,
    run_id: str = RUN_A,
    token: str,
    host: str,
    heartbeat_at: datetime,
    pid: int = 4242,
    claims: tuple[str, ...] = (),
) -> None:
    def plant(connection: sqlite3.Connection) -> None:
        project_id = connection.execute("SELECT MIN(id) FROM projects").fetchone()[0]
        connection.execute(
            "INSERT INTO run_leases (project_id, run_id, token, pid, host, acquired_at, heartbeat_at, accepting)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, 1)",
            (project_id, run_id, token, pid, host, NOW.isoformat(), heartbeat_at.isoformat()),
        )
        for key in claims:
            connection.execute(
                "INSERT INTO run_claims (project_id, key, run_id, token, claimed_at) VALUES (?, ?, ?, ?, ?)",
                (project_id, key, run_id, token, NOW.isoformat()),
            )
        connection.commit()

    _observe(tmp_path, plant)


def _send(tmp_path: Path, token: str, command: str) -> ControlRow:
    observer = _parts(tmp_path)[0]
    try:
        with observer.connect() as connection:
            project_id = connection.execute("SELECT MIN(id) FROM projects").fetchone()[0]
            row = DbLeases(observer).add_control(RUN_A, project_id=project_id, lease=token, command=command, requested_at=NOW)
            connection.commit()
        return row
    finally:
        observer.close()


def _steal(tmp_path: Path, token: str = "thief") -> None:
    def steal(connection: sqlite3.Connection) -> None:
        connection.execute("UPDATE run_leases SET token = ? WHERE run_id = ?", (token, RUN_A))
        connection.commit()

    _observe(tmp_path, steal)


def _read_lease(tmp_path: Path) -> LeaseRow | None:
    return _with_leases(tmp_path, lambda leases: leases.read_lease(RUN_A))


def _requests(tmp_path: Path) -> list[ControlRow]:
    return _with_leases(tmp_path, lambda leases: leases.control_requests(RUN_A))


def _held(tmp_path: Path, token: str) -> list[str]:
    return [claim.key for claim in _with_leases(tmp_path, lambda leases: leases.held_claims(RUN_A, token))]


def _all_claims(tmp_path: Path) -> list[tuple[str, str, str]]:
    return _observe(
        tmp_path,
        lambda connection: [tuple(row) for row in connection.execute("SELECT key, run_id, token FROM run_claims ORDER BY key")],
    )


def _handled(tmp_path: Path) -> list[dict[str, Any]]:
    observer = _parts(tmp_path)[0]
    try:
        events = DbEvents(observer).read(run_id=RUN_A)
    finally:
        observer.close()
    return [event.payload for event in events if event.kind == "control_handled"]


def _heartbeat_threads() -> list[threading.Thread]:
    return [thread for thread in threading.enumerate() if thread.name == HEARTBEAT_THREAD]


def _warnings(caplog: pytest.LogCaptureFixture) -> list[logging.LogRecord]:
    return [record for record in caplog.records if record.name == LOGGER and record.levelno == logging.WARNING]


def _fenced_write_lands(store: DbRunStore) -> bool:
    try:
        store.submit(lambda connection: None, operation="probe", fenced=True)
    except LeaseLostError:
        return False
    return True


def _unbound(tmp_path: Path, store: DbRunStore) -> bool:
    """Whether `store` is bound to no token: after a steal, only an unbound store's fenced write lands."""
    _steal(tmp_path)
    return _fenced_write_lands(store)


def _raise_inside(seen: list[LeaseRow | None], tmp_path: Path) -> NoReturn:
    seen.append(_read_lease(tmp_path))
    raise RuntimeError("inside the run")


def _reaped_pid() -> int:
    child = subprocess.Popen([sys.executable, "-c", "pass"])
    child.wait(TIMEOUT)
    return child.pid


def test_the_control_constants():
    assert (HEARTBEAT_SECONDS, CONTROL_POLL_SECONDS) == (5.0, 1.0)


def test_a_lease_holds_the_run_while_entered_and_releases_it_on_exit(tmp_path):
    store = _store(tmp_path)
    try:
        with _lease(store) as lease:
            held = _read_lease(tmp_path)
        after, threads = _read_lease(tmp_path), _heartbeat_threads()
        with _lease(store, pid=7, host="elsewhere") as named:
            named_row = _read_lease(tmp_path)
    finally:
        store.close()

    assert re.fullmatch("[0-9a-f]{32}", lease.token)
    assert held == LeaseRow(
        run_id=RUN_A, token=lease.token, pid=4242, host="build-box", acquired_at=NOW, heartbeat_at=NOW, accepting=True
    )
    assert (after, threads) == (None, [])
    assert named.token != lease.token
    assert named_row is not None and (named_row.pid, named_row.host) == (7, "elsewhere")


def test_a_lease_releases_on_an_exception_and_re_raises_it(tmp_path):
    seen: list[LeaseRow | None] = []
    store = _store(tmp_path)
    try:
        with pytest.raises(RuntimeError, match="inside the run"), _lease(store):
            _raise_inside(seen, tmp_path)
    finally:
        store.close()

    assert seen[0] is not None
    assert (_read_lease(tmp_path), _heartbeat_threads()) == (None, [])


def test_lease_close_window_stops_accepting(tmp_path):
    store = _store(tmp_path)
    try:
        with _lease(store) as lease:
            lease.close_window()
            row = _read_lease(tmp_path)
    finally:
        store.close()

    assert row is not None and row.accepting is False


def test_the_heartbeat_thread_beats_and_stops_on_exit(tmp_path):
    beaten = threading.Event()
    beats: list[datetime] = []

    class Counting(DbRunStore):
        def beat(self, token: str, now: datetime) -> None:
            super().beat(token, now)
            beats.append(now)
            if len(beats) >= 2:
                beaten.set()

    store = _store(tmp_path, cls=Counting)
    try:
        with _lease(store, heartbeat=0.001, clock=_clock(step=1)):
            assert beaten.wait(TIMEOUT)
            threads = _heartbeat_threads()
            row = _read_lease(tmp_path)
        alive_after = threads[0].is_alive()
    finally:
        store.close()

    assert len(threads) == 1 and threads[0].daemon
    assert row is not None and row.heartbeat_at > row.acquired_at == NOW
    assert alive_after is False
    assert _read_lease(tmp_path) is None


def test_a_missed_heartbeat_is_logged_and_the_next_beat_moves_it(tmp_path, caplog):
    caplog.set_level(logging.WARNING, logger=LOGGER)
    moved = threading.Event()

    class Watching(DbRunStore):
        def beat(self, token: str, now: datetime) -> None:
            super().beat(token, now)
            moved.set()

    store = _store(tmp_path, leases=_busy_leases([], beat=2 * RETRY_ATTEMPTS), cls=Watching)
    try:
        with _lease(store, heartbeat=0.001, clock=_clock(step=1)) as lease:
            assert moved.wait(TIMEOUT)
            alive = _heartbeat_threads()[0].is_alive()
            row = _read_lease(tmp_path)
    finally:
        store.close()

    warnings = _warnings(caplog)
    assert alive is True
    assert row is not None and row.heartbeat_at > row.acquired_at
    assert len(warnings) == 2
    assert all(lease.token in record.getMessage() for record in warnings)
    assert all("beat: the database stayed busy" in record.getMessage() for record in warnings)


def test_a_raw_error_ends_the_heartbeat_thread(tmp_path, monkeypatch):
    broken = sqlite3.OperationalError("disk I/O error")
    hooked = threading.Event()
    seen: list[tuple[BaseException | None, threading.Thread | None]] = []

    def record(args: threading.ExceptHookArgs) -> None:
        seen.append((args.exc_value, args.thread))
        hooked.set()

    class Broken(DbLeases):
        def beat(self, run_id: str, token: str, now: datetime) -> None:
            raise broken

    monkeypatch.setattr(threading, "excepthook", record)
    store = _store(tmp_path, leases=Broken)
    try:
        with _lease(store, heartbeat=0.001):
            assert hooked.wait(TIMEOUT)
            [(error, thread)] = seen
            assert thread is not None
            thread.join(TIMEOUT)
            ended = not thread.is_alive()
    finally:
        store.close()

    assert error is broken
    assert thread.name == HEARTBEAT_THREAD
    assert ended is True
    assert _heartbeat_threads() == []


def test_a_lease_fences_its_store_only_while_it_is_held(tmp_path):
    store = _store(tmp_path)
    try:
        with _lease(store):
            landed = _fenced_write_lands(store)
            _steal(tmp_path)
            with pytest.raises(LeaseLostError) as caught:
                store.submit(lambda connection: None, operation="probe", fenced=True)
        after = _fenced_write_lands(store)
    finally:
        store.close()

    assert (landed, caught.value.holder.token, after) == (True, "thief", True)


def test_a_lease_takes_its_claims_and_displaces_nothing_on_a_fresh_run(tmp_path):
    store = _store(tmp_path)
    try:
        with _lease(store, claims=["card:a", "branch:m10/b"]) as lease:
            displaced, held = lease.displaced, _held(tmp_path, lease.token)
    finally:
        store.close()

    assert (displaced, held, _all_claims(tmp_path)) == (None, ["branch:m10/b", "card:a"], [])


def test_a_lease_takes_over_a_holder_that_is_stale_at_its_own_clock(tmp_path):
    store = _store(tmp_path)
    try:
        _plant(tmp_path, token="dead", host="other-box", heartbeat_at=NOW)
        with _lease(store, clock=_clock(LEASE_STALE_SECONDS + 1)) as lease:
            displaced, row = lease.displaced, _read_lease(tmp_path)
    finally:
        store.close()

    assert displaced is not None and (displaced.token, displaced.host) == ("dead", "other-box")
    assert row is not None and row.token == lease.token
    assert _read_lease(tmp_path) is None


def test_a_lease_refuses_a_live_holder_and_leaves_no_trace(tmp_path):
    store = _store(tmp_path)
    try:
        _plant(tmp_path, token="alive", host="other-box", heartbeat_at=NOW)
        with pytest.raises(LeaseHeldError) as caught, _lease(store, claims=["card:a"], clock=_clock(LEASE_STALE_SECONDS)):
            pytest.fail("entered a lease another live process holds")
        unbound = _fenced_write_lands(store)
    finally:
        store.close()

    row = _read_lease(tmp_path)
    assert caught.value.holder.token == "alive"
    assert row is not None and row.token == "alive"
    assert (_all_claims(tmp_path), _heartbeat_threads(), unbound) == ([], [], True)


@pytest.mark.parametrize("alive, outcome", [
    pytest.param(frozenset({7}), "refused", id="pid-alive"),
    pytest.param(frozenset(), "taken", id="pid-dead"),
])
def test_a_lease_refuses_a_same_host_holder_only_while_its_pid_lives(tmp_path, alive, outcome):
    store = _store(tmp_path)
    try:
        _plant(tmp_path, token="holder", host="build-box", pid=7, heartbeat_at=NOW)
        try:
            with _lease(store, processes=_Host(alive)) as lease:
                result = ("taken", lease.displaced.token)
        except LeaseHeldError as refusal:
            result = ("refused", refusal.holder.token)
    finally:
        store.close()

    assert result == (outcome, "holder")


def test_a_lease_refuses_a_key_another_live_run_claims(tmp_path):
    store = _store(tmp_path)
    try:
        _plant(tmp_path, run_id="run-other", token="theirs", host="other-box", heartbeat_at=NOW, claims=("card:a",))
        with pytest.raises(ClaimHeldError) as caught, _lease(store, claims=["card:a"], clock=_clock(1)):
            pytest.fail("entered a lease whose claim another live run holds")
    finally:
        store.close()

    assert (caught.value.key, caught.value.holder.run_id) == ("card:a", "run-other")
    assert _read_lease(tmp_path) is None
    assert (_all_claims(tmp_path), _heartbeat_threads()) == ([("card:a", "run-other", "theirs")], [])


def test_lease_exit_releases_claims_while_the_lease_still_stands_then_the_lease(tmp_path):
    standing: list[LeaseRow | None] = []

    class Looking(DbLeases):
        def release_claims(self, run_id: str, token: str) -> None:
            standing.append(self.read_lease(run_id))
            super().release_claims(run_id, token)

    store = _store(tmp_path, leases=Looking)
    try:
        _plant(tmp_path, run_id="run-other", token="theirs", host="other-box", heartbeat_at=NOW, claims=("card:z",))
        with _lease(store, claims=["card:a"], clock=_clock(1)) as lease:
            held = _held(tmp_path, lease.token)
    finally:
        store.close()

    assert held == ["card:a"]
    assert [None if row is None else row.token for row in standing] == [lease.token]
    assert _read_lease(tmp_path) is None
    assert (_all_claims(tmp_path), _heartbeat_threads()) == ([("card:z", "run-other", "theirs")], [])


def test_lease_exit_leaves_a_new_holders_lease_and_claims_alone(tmp_path):
    store = _store(tmp_path)
    try:
        with _lease(store, claims=["card:a"]):
            thief = _store(tmp_path)
            try:
                thief.take_lease(
                    token="thief", pid=1, host="elsewhere", now=_at(1), is_live=lambda row: False, claims=["card:a"]
                )
            finally:
                thief.close()
    finally:
        store.close()

    row = _read_lease(tmp_path)
    assert row is not None and row.token == "thief"
    assert _all_claims(tmp_path) == [("card:a", RUN_A, "thief")]


def test_busy_releases_on_a_failing_exit_are_logged_and_the_error_kept(tmp_path, caplog):
    caplog.set_level(logging.WARNING, logger=LOGGER)
    store = _store(tmp_path, leases=_busy_leases([], release_claims=ALWAYS, release_lease=ALWAYS))
    lease = _lease(store, claims=["card:a"], clock=_clock(1))
    try:
        with pytest.raises(RuntimeError, match="inside the run") as caught, lease:
            raise RuntimeError("inside the run")
        row = _read_lease(tmp_path)
        unbound = _unbound(tmp_path, store)
    finally:
        store.close()

    warnings = _warnings(caplog)
    assert type(caught.value) is RuntimeError
    assert row is not None and row.token == lease.token
    assert unbound is True
    assert len(warnings) == 2
    assert all(lease.token in record.getMessage() for record in warnings)
    assert "release_claims: the database stayed busy" in warnings[0].getMessage()
    assert "release_lease: the database stayed busy" in warnings[1].getMessage()


def test_a_busy_release_on_a_clean_exit_still_raises(tmp_path, caplog):
    caplog.set_level(logging.WARNING, logger=LOGGER)
    calls: list[str] = []
    store = _store(tmp_path, leases=_busy_leases(calls, release_claims=ALWAYS, release_lease=ALWAYS))
    try:
        with pytest.raises(StoreBusyError) as caught, _lease(store, clock=_clock(1)):
            pass
        unbound = _unbound(tmp_path, store)
    finally:
        store.close()

    assert caught.value.operation == "release_lease"
    assert calls == ["release_claims"] * RETRY_ATTEMPTS + ["release_lease"] * RETRY_ATTEMPTS
    assert unbound is True
    assert _warnings(caplog) == []


def test_a_non_busy_release_error_on_a_failing_exit_propagates(tmp_path):
    class Broken(DbLeases):
        def release_claims(self, run_id: str, token: str) -> None:
            raise sqlite3.IntegrityError("claims broke")

    store = _store(tmp_path, leases=Broken)
    try:
        with pytest.raises(sqlite3.IntegrityError, match="claims broke"), _lease(store, clock=_clock(1)):
            raise RuntimeError("inside the run")
        row = _read_lease(tmp_path)
        unbound = _fenced_write_lands(store)
    finally:
        store.close()

    assert (row, unbound) == (None, True)


def test_a_handed_off_lease_stops_beating_unbinds_and_releases_nothing(tmp_path):
    store = _store(tmp_path)
    try:
        with _lease(store, claims=["card:a"]) as lease:
            token = lease.hand_off()
            threads = _heartbeat_threads()
        row, held = _read_lease(tmp_path), _held(tmp_path, token)
        unbound = _unbound(tmp_path, store)
    finally:
        store.close()

    assert (token, threads) == (lease.token, [])
    assert row is not None and row.token == token
    assert (held, unbound) == (["card:a"], True)


def test_an_adopting_lease_keeps_the_token_and_claims_and_releases_both_on_exit(tmp_path):
    class NoTake(DbRunStore):
        def take_lease(self, **fields: Any) -> LeaseTake:
            pytest.fail("an adopting lease took a new lease")

    store = _store(tmp_path)
    try:
        with _lease(store, claims=["card:a"]) as first:
            token = first.hand_off()
    finally:
        store.close()
    child = _store(tmp_path, cls=NoTake)
    try:
        with _lease(child, adopt=token, clock=_clock(100)) as adopted:
            seen = (adopted.token, adopted.displaced, len(_heartbeat_threads()))
            row, held = _read_lease(tmp_path), _held(tmp_path, token)
        after = (_read_lease(tmp_path), _all_claims(tmp_path), _heartbeat_threads())
    finally:
        child.close()

    assert seen == (token, None, 1)
    assert row is not None and (row.token, row.pid, row.host, row.heartbeat_at) == (token, 4242, "build-box", _at(100))
    assert held == ["card:a"]
    assert after == (None, [], [])


def test_an_adopting_lease_refuses_a_token_that_no_longer_holds_the_run(tmp_path):
    store = _store(tmp_path)
    try:
        _plant(tmp_path, token="someone-else", host="build-box", heartbeat_at=NOW, claims=("card:a",))
        with pytest.raises(LeaseLostError) as caught, _lease(store, adopt="handed-off"):
            pytest.fail("adopted a lease another process holds")
    finally:
        store.close()

    row = _read_lease(tmp_path)
    assert caught.value.holder is not None and caught.value.holder.token == "someone-else"
    assert row is not None and row.token == "someone-else"
    assert (_all_claims(tmp_path), _heartbeat_threads()) == ([("card:a", RUN_A, "someone-else")], [])


def test_a_lease_on_the_local_processes_records_this_host_and_pid(tmp_path):
    store = _store(tmp_path)
    try:
        with _lease(store, processes=LocalProcesses()):
            row = _read_lease(tmp_path)
    finally:
        store.close()

    assert row is not None and (row.pid, row.host) == (os.getpid(), socket.gethostname())


@pytest.mark.parametrize("holder_pid, outcome", [
    pytest.param(os.getpid, "refused", id="this-process"),
    pytest.param(lambda: 1, "refused", id="init"),
    pytest.param(_reaped_pid, "taken", id="a-reaped-child"),
    pytest.param(lambda: 0, "taken", id="pid-zero"),
    pytest.param(lambda: -1, "taken", id="a-negative-pid"),
])
def test_a_lease_on_the_local_processes_judges_a_same_host_holder_by_its_pid(tmp_path, holder_pid, outcome):
    store = _store(tmp_path)
    try:
        _plant(tmp_path, token="holder", host=socket.gethostname(), pid=holder_pid(), heartbeat_at=NOW)
        try:
            with _lease(store, processes=LocalProcesses()):
                result = "taken"
        except LeaseHeldError:
            result = "refused"
    finally:
        store.close()

    assert result == outcome
```

Notes for the implementer: `pid 1` is alive whether the test runs as root (plain success) or not (`PermissionError`);
`os.kill(0, 0)` would succeed, so `pid-zero` being taken over proves `alive` answered `False` without asking it.
`_BusyLeases` keeps only the names listed in `busy`, so `calls` lists only those attempts.

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest tests/modules/runstore/adapters/test_live_control.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.infra.processes'`.

- [ ] **Step 3: Write `LocalProcesses`**

Run `uv run xarch where unlit/infra/processes.py` (part `infra/`), then create `unlit/infra/processes.py`:

```python
import os
import socket


class LocalProcesses:
    """This machine's processes: its host name, this process's pid, and whether a pid exists here."""

    def host(self) -> str:
        """This machine's host name, as `socket.gethostname()` gives it."""
        return socket.gethostname()

    def pid(self) -> int:
        """This process's pid."""
        return os.getpid()

    def alive(self, pid: int) -> bool:
        """Whether process `pid` exists on this machine; no signal is sent.

        A non-positive pid is never alive and is not probed: `os.kill(0, 0)` would reach this process's own group and
        succeed. Otherwise `os.kill(pid, 0)`: no error, or `PermissionError` (the process exists, owned by someone
        else), is alive; `ProcessLookupError` is not. Any other `OSError` propagates.
        """
        if pid <= 0:
            return False
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
        return True
```

- [ ] **Step 4: Write `Lease`**

Run `uv run xarch where unlit/modules/runstore/adapters/live_control.py`, then create it:

```python
import logging
import threading
from collections.abc import Callable, Sequence
from types import TracebackType
from typing import Protocol

from unlit.kernel.identifiers import IdSource
from unlit.kernel.time import Clock
from unlit.modules.runstore.adapters.db_run_store import DbRunStore
from unlit.modules.runstore.domain.errors import StoreBusyError
from unlit.modules.runstore.domain.lease_row import LeaseRow

CONTROL_POLL_SECONDS = 1.0
"""How often, in seconds, a watcher looks for new control requests."""

HEARTBEAT_SECONDS = 5.0
"""How often, in seconds, a held `Lease` moves its `heartbeat_at`."""

_HEARTBEAT_THREAD = "unlit-lease-heartbeat"
"""The name of every `Lease`'s heartbeat thread."""

_log = logging.getLogger(__name__)


class _Processes(Protocol):
    """What a `Lease` asks of this machine: its host name, this process's pid, and whether a pid is alive here."""

    def host(self) -> str: ...

    def pid(self) -> int: ...

    def alive(self, pid: int) -> bool: ...


class Lease:
    """This process's claim on a run and its keys, held for a `with` block.

    Entering takes a fresh token (`ids.new().hex`) and calls `DbRunStore.take_lease` with `claims`, `now` read once from
    `clock`, and a liveness judged at that `now` against this machine's host name (`processes.host()`), asking
    `processes.alive` about each row's pid; `pid` and `host`, when given, are what the row records instead of this
    process's. A live holder of the run or of any key refuses the lease (`LeaseHeldError`, `ClaimHeldError`) before any
    thread starts; a dead one is taken over and kept in `displaced`. With `adopt=token` nothing is taken:
    `DbRunStore.adopt_lease` binds the store to that token (refusing one that no longer holds the run, with
    `LeaseLostError`), `displaced` is `None`, and one beat runs at once. Either way one daemon thread named
    `unlit-lease-heartbeat` then beats every `heartbeat` seconds, waiting on a `threading.Event`, never `time.sleep`; a
    beat that raises `StoreBusyError` is logged as a warning naming the token, and the next beat tries again; any other
    error ends the thread. Exiting stops and joins the thread, releases this token's claims, then this token's lease,
    and unbinds the store whatever happens. On a clean exit a release error propagates, the lease release still
    attempted after a failed claims release. When the block raised, a `StoreBusyError` from either release is logged
    as a warning and not raised, so the block's exception propagates and the unreleased row goes stale; any other
    release error propagates. A lease taken over by another process releases nothing of the new holder's.
    `hand_off()` stops the heartbeat and unbinds the store but releases nothing, for `unlit run --detach`'s child to
    adopt; the exit then does nothing.
    """

    def __init__(
        self,
        store: DbRunStore,
        *,
        clock: Clock,
        ids: IdSource,
        processes: _Processes,
        claims: Sequence[str] = (),
        heartbeat: float = HEARTBEAT_SECONDS,
        pid: int | None = None,
        host: str | None = None,
        adopt: str | None = None,
    ) -> None:
        self._store = store
        self._clock = clock
        self._ids = ids
        self._processes = processes
        self._claims = tuple(claims)
        self._heartbeat = heartbeat
        self._pid = pid
        self._host = host
        self._adopt = adopt
        self._handed_off = False
        self._stopped = threading.Event()
        self._thread: threading.Thread | None = None
        self.token = ""
        self.displaced: LeaseRow | None = None

    def __enter__(self) -> "Lease":
        if self._adopt is None:
            self.token = self._ids.new().hex
            now = self._clock.now()
            here = self._processes.host()
            taken = self._store.take_lease(
                token=self.token,
                pid=self._processes.pid() if self._pid is None else self._pid,
                host=here if self._host is None else self._host,
                now=now,
                is_live=lambda row: row.is_live(now=now, here=here, pid_alive=self._processes.alive(row.pid)),
                claims=self._claims,
            )
            self.displaced = taken.displaced
        else:
            self.token = self._adopt
            self._store.adopt_lease(self.token)
            self.displaced = None
            self.beat()
        self._handed_off = False
        self._stopped.clear()
        self._thread = threading.Thread(target=self._keep_beating, name=_HEARTBEAT_THREAD, daemon=True)
        self._thread.start()
        return self

    def __exit__(
        self, exc_type: type[BaseException] | None, exc: BaseException | None, tb: TracebackType | None
    ) -> None:
        if self._handed_off:
            return
        self._stop_heartbeat()
        try:
            if exc_type is None:
                try:
                    self._store.release_claims(self.token)
                finally:
                    self._store.release_lease(self.token)
            else:
                try:
                    _logged_if_busy(lambda: self._store.release_claims(self.token), self.token)
                finally:
                    _logged_if_busy(lambda: self._store.release_lease(self.token), self.token)
        finally:
            self._store.bind_lease(None)

    def hand_off(self) -> str:
        """Stop the heartbeat and unbind the store, releasing nothing; return the token, which the lease row and its
        claims keep for a child to adopt. The exit of the `with` block then does nothing."""
        self._stop_heartbeat()
        self._store.bind_lease(None)
        self._handed_off = True
        return self.token

    def beat(self) -> None:
        """Move this lease's heartbeat to the clock's reading now."""
        self._store.beat(self.token, self._clock.now())

    def close_window(self) -> None:
        """Stop this lease accepting control requests."""
        self._store.close_window(self.token)

    def _stop_heartbeat(self) -> None:
        self._stopped.set()
        if self._thread is not None:
            self._thread.join()
            self._thread = None

    def _keep_beating(self) -> None:
        while not self._stopped.wait(self._heartbeat):
            try:
                self.beat()
            except StoreBusyError as error:
                _log.warning("lease %s missed a heartbeat: %s", self.token, error)


def _logged_if_busy(write: Callable[[], object], token: str) -> None:
    try:
        write()
    except StoreBusyError as error:
        _log.warning("lease %s: a cleanup write after an earlier error failed: %s", token, error)
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/runstore/adapters/test_live_control.py -q`
Expected: all pass. Run it three times (`for i in 1 2 3; do uv run pytest tests/modules/runstore/adapters/test_live_control.py -q || break; done`)
to catch a thread race; every run green.

- [ ] **Step 6: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `pass-through` flags `Lease.close_window` (it did not flag this shape while planning), follow
its `fix:` line without changing behaviour. If a guard refuses `_Processes`, or `live_control.py` importing
`db_run_store.py`, stop and report it: the spec asks for that.

- [ ] **Step 7: Commit**

```bash
git add unlit/infra/processes.py unlit/modules/runstore/adapters/live_control.py tests/modules/runstore/adapters/test_live_control.py
git commit -m "runstore: Lease holds a run with a heartbeat thread, hands it off and adopts it; LocalProcesses probes this machine (ec1565e2)"
```

---

### Task 5: `LiveControl` (`apply_pending`, `watch`, `controlled`) and the two-process race (B8, `R` 81)

**Files:**
- Modify: `unlit/modules/runstore/adapters/live_control.py` (imports; `LiveControl` appended after `Lease`, before `_logged_if_busy`)
- Modify: `tests/modules/runstore/adapters/test_live_control.py` (imports; tests appended)
- Create: `tests/soak/runstore/test_lease_race.py`

**Interfaces:**
- Consumes: `Lease`, `_logged_if_busy`, `CONTROL_POLL_SECONDS` (Task 4); `DbRunStore.pending_controls`,
  `DbRunStore.mark_control_handled` (Task 3); `StopSignal`, `Command` from `unlit.kernel.stop`.
- Produces:
  - `LiveControl(store: DbRunStore, stop: StopSignal, *, clock: Clock, interval: float = CONTROL_POLL_SECONDS)`
  - `LiveControl.apply_pending(self, token: str) -> list[ControlRow]`
  - `async LiveControl.watch(self, token: str) -> NoReturn`
  - `async LiveControl.controlled[T](self, work: Awaitable[T], *, lease: Lease) -> T`

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runstore/adapters/test_live_control.py`: add `import asyncio` (first import); change
`from collections.abc import Callable` to `from collections.abc import Awaitable, Callable`; add
`from unlit.kernel.stop import StopSignal` (after the `unlit.infra.sql.client` import); change the `live_control` import
to `from unlit.modules.runstore.adapters.live_control import CONTROL_POLL_SECONDS, HEARTBEAT_SECONDS, Lease, LiveControl`.

Append:

```python
async def _within[T](awaitable: Awaitable[T]) -> T:
    return await asyncio.wait_for(awaitable, TIMEOUT)


async def _until(predicate: Callable[[], bool]) -> None:
    async with asyncio.timeout(TIMEOUT):
        while not predicate():
            await asyncio.sleep(0)


async def _blocked_forever(started: asyncio.Event, cancelled: list[bool]) -> str:
    started.set()
    try:
        await asyncio.Event().wait()
    except asyncio.CancelledError:
        cancelled.append(True)
        raise
    return "unreachable"


async def _failing() -> str:
    raise ValueError("work failed")


def test_apply_pending_requests_each_row_in_order_and_marks_it_handled(tmp_path):
    stop, agent = StopSignal(), FakeAgent()
    stop.register(agent)
    store = _store(tmp_path)
    try:
        with _lease(store) as lease:
            for command in ("pause", "pause", "cancel"):
                _send(tmp_path, lease.token, command)
            control = LiveControl(store, stop, clock=_clock(7))
            applied = control.apply_pending(lease.token)
            again = control.apply_pending(lease.token)
    finally:
        store.close()

    assert [(row.seq, row.command) for row in applied] == [(0, "pause"), (1, "pause"), (2, "cancel")]
    assert (stop.requested, stop.primary, agent.paused, again) == ("cancel", None, 3, [])
    assert [row.handled_at for row in _requests(tmp_path)] == [_at(7)] * 3
    assert _handled(tmp_path) == [
        {"command": "pause", "control_seq": 0, "handled_at": _at(7).isoformat()},
        {"command": "pause", "control_seq": 1, "handled_at": _at(7).isoformat()},
        {"command": "cancel", "control_seq": 2, "handled_at": _at(7).isoformat()},
    ]


def test_a_request_under_an_old_lease_token_is_never_applied(tmp_path):
    stop = StopSignal()
    store = _store(tmp_path)
    try:
        with _lease(store) as old:
            pass
        _send(tmp_path, old.token, "cancel")
        with _lease(store) as lease:
            applied = LiveControl(store, stop, clock=_clock()).apply_pending(lease.token)
    finally:
        store.close()

    assert (applied, stop.requested, stop.triggered) == ([], None, False)
    assert [(row.lease, row.handled_at) for row in _requests(tmp_path)] == [(old.token, None)]


def test_watch_swallows_store_busy_and_keeps_polling(tmp_path):
    calls: list[int] = []

    class Busy(DbRunStore):
        def pending_controls(self, token: str) -> list[ControlRow]:
            calls.append(1)
            if len(calls) <= 2:
                raise StoreBusyError("pending_controls", 5, 10.0)
            return super().pending_controls(token)

    async def scenario(store: DbRunStore) -> tuple[str | None, bool]:
        stop = StopSignal()
        task = asyncio.create_task(LiveControl(store, stop, clock=_clock(), interval=0).watch("t1"))
        try:
            await _until(lambda: stop.requested == "pause")
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        return stop.requested, task.cancelled()

    store = _store(tmp_path, cls=Busy)
    try:
        _send(tmp_path, "t1", "pause")
        outcome = asyncio.run(scenario(store))
    finally:
        store.close()

    assert outcome == ("pause", True)
    assert len(calls) >= 3


@pytest.mark.parametrize("error", [
    pytest.param(RuntimeError("not a lock"), id="runtime-error"),
    pytest.param(sqlite3.OperationalError("database is locked"), id="raw-operational-error"),
])
def test_watch_ends_on_any_other_error(tmp_path, error):
    class Broken(DbRunStore):
        def pending_controls(self, token: str) -> list[ControlRow]:
            raise error

    store = _store(tmp_path, cls=Broken)
    try:
        with pytest.raises(type(error)) as caught:
            asyncio.run(_within(LiveControl(store, StopSignal(), clock=_clock(), interval=0).watch("t1")))
    finally:
        store.close()

    assert caught.value is error


def test_controlled_returns_the_works_result_and_applies_a_request_sent_mid_run(tmp_path):
    stop, agent = StopSignal(), FakeAgent()
    stop.register(agent)
    store = _store(tmp_path)

    async def work(token: str) -> str:
        _send(tmp_path, token, "pause")
        await _until(lambda: stop.requested == "pause")
        return "done"

    try:
        with _lease(store) as lease:
            control = LiveControl(store, stop, clock=_clock(), interval=0)
            result = asyncio.run(_within(control.controlled(work(lease.token), lease=lease)))
    finally:
        store.close()

    assert (result, stop.primary) == ("done", None)
    assert agent.paused >= 1
    assert [row.handled_at is not None for row in _requests(tmp_path)] == [True]


def test_controlled_cancels_the_work_and_re_raises_when_the_watcher_crashes(tmp_path):
    cancelled: list[bool] = []
    started: list[asyncio.Event] = []
    exploded: list[bool] = []

    class Exploding(DbRunStore):
        def pending_controls(self, token: str) -> list[ControlRow]:
            if started and started[0].is_set() and not exploded:
                exploded.append(True)
                raise RuntimeError("boom")
            return super().pending_controls(token)

    async def scenario(store: DbRunStore, lease: Lease) -> str:
        started.append(asyncio.Event())
        control = LiveControl(store, StopSignal(), clock=_clock(), interval=0)
        return await _within(control.controlled(_blocked_forever(started[0], cancelled), lease=lease))

    store = _store(tmp_path, cls=Exploding)
    try:
        with _lease(store) as lease, pytest.raises(RuntimeError, match="boom"):
            asyncio.run(scenario(store, lease))
    finally:
        store.close()

    assert (cancelled, exploded) == ([True], [True])


def test_controlled_closes_the_window_then_sweeps_once_on_exit(tmp_path):
    accepting: list[bool] = []

    class Recording(DbRunStore):
        def pending_controls(self, token: str) -> list[ControlRow]:
            row = _read_lease(tmp_path)
            accepting.append(row is not None and row.accepting)
            return super().pending_controls(token)

    stop = StopSignal()
    store = _store(tmp_path, cls=Recording)

    async def work(token: str) -> str:
        await _until(lambda: len(accepting) >= 1)
        _send(tmp_path, token, "pause")
        return "done"

    try:
        with _lease(store) as lease:
            control = LiveControl(store, stop, clock=_clock(), interval=3600)
            result = asyncio.run(_within(control.controlled(work(lease.token), lease=lease)))
            row = _read_lease(tmp_path)
    finally:
        store.close()

    assert (result, accepting, stop.requested) == ("done", [True, False], "pause")
    assert row is not None and row.accepting is False
    assert [request.handled_at is not None for request in _requests(tmp_path)] == [True]


def test_controlled_cancels_the_work_on_an_exception_and_always_stops_the_watcher(tmp_path):
    stop = StopSignal()
    cancelled: list[bool] = []
    store = _store(tmp_path)

    async def scenario(lease: Lease) -> tuple[bool, bool, bool, bool]:
        before = asyncio.all_tasks()
        started = asyncio.Event()
        control = LiveControl(store, stop, clock=_clock(), interval=0)
        outer = asyncio.create_task(control.controlled(_blocked_forever(started, cancelled), lease=lease))
        await _within(started.wait())
        _send(tmp_path, lease.token, "cancel")
        outer.cancel()
        try:
            await outer
        except asyncio.CancelledError:
            outer_cancelled = True
        else:
            outer_cancelled = False
        none_left_after_cancel = asyncio.all_tasks() == before
        try:
            await _within(control.controlled(_failing(), lease=lease))
        except ValueError as error:
            failed = str(error) == "work failed"
        else:
            failed = False
        return outer_cancelled, none_left_after_cancel, failed, asyncio.all_tasks() == before

    try:
        with _lease(store) as lease:
            outcome = asyncio.run(scenario(lease))
            row = _read_lease(tmp_path)
    finally:
        store.close()

    assert outcome == (True, True, True, True)
    assert (cancelled, stop.requested) == ([True], "cancel")
    assert row is not None and row.accepting is False


def test_busy_cleanup_after_a_failed_work_is_logged_not_raised(tmp_path, caplog):
    caplog.set_level(logging.WARNING, logger=LOGGER)
    calls: list[str] = []
    store = _store(tmp_path, leases=_busy_leases(calls, close_window=ALWAYS, mark_control_handled=ALWAYS))
    try:
        with _lease(store) as lease:
            _send(tmp_path, lease.token, "pause")
            control = LiveControl(store, StopSignal(), clock=_clock(), interval=3600)
            with pytest.raises(ValueError, match="work failed"):
                asyncio.run(_within(control.controlled(_failing(), lease=lease)))
    finally:
        store.close()

    warnings = _warnings(caplog)
    assert len(warnings) == 2
    assert all(lease.token in record.getMessage() for record in warnings)
    assert "close_window: the database stayed busy" in warnings[0].getMessage()
    assert "mark_control_handled: the database stayed busy" in warnings[1].getMessage()
    assert calls[-1] == "mark_control_handled"
    assert calls.index("close_window") < len(calls) - RETRY_ATTEMPTS


def test_busy_cleanup_never_replaces_a_cancellation(tmp_path, caplog):
    caplog.set_level(logging.WARNING, logger=LOGGER)
    calls: list[str] = []
    cancelled: list[bool] = []
    store = _store(tmp_path, leases=_busy_leases(calls, close_window=ALWAYS, mark_control_handled=ALWAYS))

    async def scenario(lease: Lease) -> bool:
        started = asyncio.Event()
        control = LiveControl(store, StopSignal(), clock=_clock(), interval=3600)
        outer = asyncio.create_task(control.controlled(_blocked_forever(started, cancelled), lease=lease))
        await _within(started.wait())
        outer.cancel()
        try:
            await outer
        except asyncio.CancelledError:
            return True
        return False

    try:
        with _lease(store) as lease:
            _send(tmp_path, lease.token, "cancel")
            outer_cancelled = asyncio.run(scenario(lease))
    finally:
        store.close()

    assert (outer_cancelled, cancelled, len(_warnings(caplog))) == (True, [True], 2)
    assert "close_window" in calls and calls[-1] == "mark_control_handled"


def test_a_busy_final_sweep_after_the_work_returned_still_raises(tmp_path, caplog):
    caplog.set_level(logging.WARNING, logger=LOGGER)
    polled: list[int] = []

    class Polled(DbRunStore):
        def pending_controls(self, token: str) -> list[ControlRow]:
            polled.append(1)
            return super().pending_controls(token)

    store = _store(tmp_path, leases=_busy_leases([], mark_control_handled=ALWAYS), cls=Polled)

    async def work(token: str) -> str:
        await _until(lambda: len(polled) >= 1)
        _send(tmp_path, token, "pause")
        return "done"

    try:
        with _lease(store) as lease:
            control = LiveControl(store, StopSignal(), clock=_clock(), interval=3600)
            with pytest.raises(StoreBusyError) as caught:
                asyncio.run(_within(control.controlled(work(lease.token), lease=lease)))
    finally:
        store.close()

    assert caught.value.operation == "mark_control_handled"
    assert _warnings(caplog) == []
```

Create `tests/soak/runstore/test_lease_race.py` (run `uv run xarch where tests/soak/runstore/test_lease_race.py` first:
soak tier):

```python
import sqlite3
import subprocess
import sys
import textwrap
from contextlib import closing
from pathlib import Path

import pytest

WAIT = 60.0
"""Seconds any wait on a child may take; it only bounds a broken test."""

RUN_ID = "run-2026-10-07-01"

_TAKER = textwrap.dedent(
    """
    import sys
    from pathlib import Path

    from unlit.infra.clock import SystemClock
    from unlit.infra.files import LocalFiles
    from unlit.infra.ids import RandomIds
    from unlit.infra.sql.client import Migration, SqliteClient
    from unlit.modules.runstore.adapters.busy_retry import BusyRetry
    from unlit.modules.runstore.adapters.db_checkpoints import DbCheckpoints
    from unlit.modules.runstore.adapters.db_events import DbEvents
    from unlit.modules.runstore.adapters.db_leases import DbLeases
    from unlit.modules.runstore.adapters.db_outbox import DbOutbox
    from unlit.modules.runstore.adapters.db_projects import DbProjects
    from unlit.modules.runstore.adapters.db_run_rows import DbRunRows
    from unlit.modules.runstore.adapters.db_run_store import DbRunStore
    from unlit.modules.runstore.adapters.runs_database import SCHEMA, SCHEMA_VERSION, RunsDatabase
    from unlit.modules.runstore.domain.errors import LeaseHeldError

    path, repo, run_id, token, mode = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5]
    client = SqliteClient(path, (Migration(SCHEMA_VERSION, SCHEMA),))
    clock = SystemClock()
    store = DbRunStore.open(
        client, RunsDatabase(path, RandomIds()), DbProjects(client, LocalFiles()), DbLeases(client), DbEvents(client),
        DbRunRows(client), DbCheckpoints(client), DbOutbox(client), clock, BusyRetry(), repo, run_id, clock.now(),
    )
    try:
        if mode == "plant":
            store.take_lease(token=token, pid=0, host="h", now=clock.now(), is_live=lambda row: False)
            print("planted", flush=True)
        else:
            print("ready", flush=True)
            if sys.stdin.readline().strip() != "go":
                raise SystemExit("no go")
            try:
                store.take_lease(token=token, pid=0, host="h", now=clock.now(), is_live=lambda row: row.token != "t0")
            except LeaseHeldError as error:
                print(type(error).__name__, flush=True)
            else:
                print("took", flush=True)
    finally:
        store.close()
    """
)
"""A real second process over `runs.db`: `plant` leaves a lease under its token and exits without releasing it; any
other mode takes the run's lease once told `go` on stdin, counting only a lease under `t0` as dead."""


def _child(path: Path, repo: Path, token: str, mode: str) -> "subprocess.Popen[str]":
    return subprocess.Popen(
        [sys.executable, "-c", _TAKER, str(path), str(repo), RUN_ID, token, mode],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )


@pytest.mark.parametrize("attempt", [pytest.param(n, id=f"attempt-{n}") for n in range(20)])
def test_two_processes_taking_one_dead_lease_leave_exactly_one_owner(tmp_path, attempt):
    path, repo = tmp_path / "data" / "runs.db", tmp_path / "repo"
    repo.mkdir()
    planter = _child(path, repo, "t0", "plant")
    assert planter.communicate(timeout=WAIT)[0].strip() == "planted"
    tokens = ("ta", "tb")
    children = [_child(path, repo, token, "race") for token in tokens]
    try:
        for child in children:
            assert child.stdout is not None and child.stdout.readline().strip() == "ready"
        for child in children:
            assert child.stdin is not None
            child.stdin.write("go\n")
            child.stdin.flush()
        outcomes = {token: child.communicate(timeout=WAIT)[0].strip() for token, child in zip(tokens, children, strict=True)}
    finally:
        for child in children:
            if child.poll() is None:
                child.kill()
                child.wait()

    with closing(sqlite3.connect(path)) as connection:
        holder = connection.execute("SELECT token FROM run_leases WHERE run_id = ?", (RUN_ID,)).fetchone()[0]
    assert sorted(outcomes.values()) == ["LeaseHeldError", "took"]
    assert [child.returncode for child in children] == [0, 0]
    assert holder == next(token for token, outcome in outcomes.items() if outcome == "took")
```

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest tests/modules/runstore/adapters/test_live_control.py -q`
Expected: collection error, `ImportError: cannot import name 'LiveControl'`.

- [ ] **Step 3: Write `LiveControl`**

In `unlit/modules/runstore/adapters/live_control.py`: add `import asyncio` (first import); change
`from collections.abc import Callable, Sequence` to `from collections.abc import Awaitable, Callable, Sequence`; change
`from typing import Protocol` to `from typing import NoReturn, Protocol, cast`; add
`from unlit.kernel.stop import Command, StopSignal` after the `unlit.kernel.identifiers` import; change the lease-row
import to `from unlit.modules.runstore.domain.lease_row import ControlRow, LeaseRow`.

Add after the `Lease` class, before `_logged_if_busy`:

```python
class LiveControl:
    """Turns a held lease's control requests into `StopSignal.request` calls, on the run's event loop.

    `store` reads the requests and marks them handled, `stop` is the run's signal, `clock` stamps each `handled_at`, and
    `watch` polls every `interval` seconds. Only requests addressed to the given token are read, so one sent to an
    earlier life of the run never reaches this one. A control never cancels the work it watches: it parks the run
    through `stop`.
    """

    def __init__(self, store: DbRunStore, stop: StopSignal, *, clock: Clock, interval: float = CONTROL_POLL_SECONDS) -> None:
        self._store = store
        self._stop = stop
        self._clock = clock
        self._interval = interval

    def apply_pending(self, token: str) -> list[ControlRow]:
        """Apply the unhandled requests addressed to `token`, in `seq` order, and mark each handled; return them.

        Each row is requested of `stop` first, then marked handled at the clock's reading.
        """
        applied: list[ControlRow] = []
        for row in self._store.pending_controls(token):
            self._stop.request(cast(Command, row.command))
            self._store.mark_control_handled(row.seq, self._clock.now())
            applied.append(row)
        return applied

    async def watch(self, token: str) -> NoReturn:
        """Apply the requests addressed to `token`, then sleep `interval` seconds, forever.

        A `StoreBusyError` is swallowed and the next tick tries again; any other error ends the watcher.
        """
        while True:
            try:
                self.apply_pending(token)
            except StoreBusyError:
                pass
            await asyncio.sleep(self._interval)

    async def controlled[T](self, work: Awaitable[T], *, lease: Lease) -> T:
        """Run `work` with `watch(lease.token)` beside it and return `work`'s result.

        `work` is cancelled only when the watcher crashes (its error re-raised) or on any other exception, this task's
        cancellation included. On every exit the watcher is cancelled and awaited, then `lease.close_window()`, then one
        final `apply_pending` sweep, in that order, so no request is accepted after the sweep. When `work` returned, an
        error of the close or the sweep propagates. Otherwise a `StoreBusyError` of either is logged as a warning naming
        the token and not raised, the sweep still attempted after a busy close, and the original error or the
        cancellation propagates. No task is left behind.
        """
        work_task = asyncio.ensure_future(work)
        watcher = asyncio.create_task(self.watch(lease.token))
        returned = False
        try:
            done, _ = await asyncio.wait({work_task, watcher}, return_when=asyncio.FIRST_COMPLETED)
            if work_task in done:
                result = work_task.result()
                returned = True
                return result
            watcher.result()
            raise RuntimeError("the control watcher stopped without an error")
        except BaseException:
            work_task.cancel()
            await asyncio.gather(work_task, return_exceptions=True)
            raise
        finally:
            watcher.cancel()
            await asyncio.gather(watcher, return_exceptions=True)
            if returned:
                lease.close_window()
                self.apply_pending(lease.token)
            else:
                _logged_if_busy(lease.close_window, lease.token)
                _logged_if_busy(lambda: self.apply_pending(lease.token), lease.token)
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/runstore/adapters/test_live_control.py -q` three times in a row
(`for i in 1 2 3; do uv run pytest tests/modules/runstore/adapters/test_live_control.py -q || break; done`).
Expected: all pass every time.

- [ ] **Step 5: Run the soak race once by hand**

Run: `timeout 600 uv run pytest tests/soak/runstore/test_lease_race.py -q`
Expected: `20 passed`. It is not part of `uv run pytest -q` (`pyproject.toml` `norecursedirs` holds `soak`).

- [ ] **Step 6: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runstore/adapters/live_control.py tests/modules/runstore/adapters/test_live_control.py tests/soak/runstore/test_lease_race.py
git commit -m "runstore: LiveControl applies a lease's control requests, watches for them and guards a run's work; the two-process lease race in soak (ec1565e2)"
```

---

### Task 6: The test maps and `README.md`

**Files:**
- Create: `docs/project/engine-test-map/test_control.md`
- Modify: `docs/project/engine-test-map/test_writer.md`, `test_store.md`, `test_leases.md`, `README.md`

**Interfaces:**
- Consumes: the test names of Tasks 1-5, exactly as written there.
- Produces: no code.

- [ ] **Step 1: Write `test_control.md`**

Create `docs/project/engine-test-map/test_control.md`:

```markdown
# Test map: `am` `tests/test_control.py`

Source: `am` at `74cc2a0`, `tests/test_control.py`. Card `ec1565e2`.

## Findings

1. The live control is an adapter (`unlit/modules/runstore/adapters/live_control.py`), not a service: it runs a thread
   and an event loop around `DbRunStore` and has no `Result`, so the controller has nothing to map. The `runs` module
   will reach it through a runstore port or contract that the card adding that use adds. Flagged for the maintainer.
2. No port comes with this card: no application code uses the process probe or the store yet. The probe is
   `LocalProcesses` in `unlit/infra/processes.py`, not in `adapters/`: an adapter file must reach `infra/`, a
   `contract/` or an outside package (`parts.adapters.imports.must`), and the probe needs only `os` and `socket`; the
   `infra/` litmus (a technology client that knows no module's types) fits it, as `SystemClock` and `RandomIds`.
   `infra/` has no test tier, so `alive`, `host` and `pid` are proved through `Lease` wired to the real probe
   (`L::test_a_lease_on_the_local_processes_judges_a_same_host_holder_by_its_pid`,
   `L::test_a_lease_on_the_local_processes_records_this_host_and_pid`). `Lease` takes any object with `host()`,
   `pid()` and `alive(pid)` (the private `Protocol` `_Processes`). Flagged for the maintainer.
3. `lease_is_live` is `LeaseRow.is_live(now=, here=, pid_alive=, stale_after=)` in `domain/`: adapters cannot import
   `application/logic/`, and `guards.no-callbacks` forbids calling an `alive` callable there. So `Lease` asks the probe
   about the row's pid before the rule runs, also for a row of another host, whose answer is then ignored;
   `os.kill(pid, 0)` sends no signal, so nothing is observable but the extra probe. Flagged for the maintainer.
4. `clock` (`unlit.kernel.time.Clock`), `ids` (`unlit.kernel.identifiers.IdSource`) and `processes` are required by
   `Lease`, and `clock` by `LiveControl`; `am` defaulted them to the real clock, `uuid4`, `os.getpid` and
   `socket.gethostname`. An adapter builds no adapter and reads no clock by default. Flagged for the maintainer.
5. `DbLeases.pending_controls` takes a keyword-only `connection`, as card `8842d47a` did for the checkpoint and outbox
   readers, so the store reads it on the read connection
   (`tests/modules/runstore/adapters/test_db_leases.py::test_pending_controls_reads_through_a_given_connection`).
   Flagged for the maintainer.
6. `apply_pending`, `watch` and `controlled` are methods of `LiveControl(store, stop, *, clock, interval)`:
   `parts.adapters.holds` refuses a public function at the top level of `adapters/`. `apply_pending(token)`,
   `watch(token)` and `controlled(work, *, lease)` do what `am`'s functions did. Flagged for the maintainer.
7. `card_claim` and `branch_claim` are static methods of `ClaimRow`: `parts.domain.holds` refuses a function at the
   top level of `domain/`. The key formats `card:<id>` and `branch:<name>` are `am`'s. Flagged for the maintainer.
8. `am`'s `Wrapped` proxies are reshaped: a busy or broken write goes through a `DbLeases` subclass and the real
   `BusyRetry` (`_BusyLeases`), or a `DbRunStore` subclass overrides one method and calls `super()`; an order is
   proved by what a collaborator sees when it is called (the lease row still in place when claims are released, the
   `accepting` each poll sees), not by a list of calls. `threading.excepthook` is the one hook replaced, through
   `monkeypatch`. Flagged for the maintainer.
9. `:356`'s check that `control.py` imports no `sqlite3` is left: no rule pins it. `live_control.py` imports none.
   Flagged for the maintainer.
10. The heartbeat thread is `unlit-lease-heartbeat`; the warnings are on `unlit.modules.runstore.adapters.live_control`
    (`am`: `agent_manager.control`). None, by design.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `pid_alive` | `LocalProcesses.alive` in `unlit/infra/processes.py` (Finding 2) |
| `os.getpid()`, `socket.gethostname()` in `Lease` | `LocalProcesses.pid`, `LocalProcesses.host`, injected as `processes` (Findings 2, 4) |
| `lease_is_live` | `LeaseRow.is_live` in `unlit/modules/runstore/domain/lease_row.py` (Finding 3) |
| `LEASE_STALE_SECONDS` | `unlit/modules/runstore/domain/lease_row.py` |
| `CONTROL_POLL_SECONDS`, `HEARTBEAT_SECONDS`, `Lease`, `_logged_if_busy`, `_log` | `unlit/modules/runstore/adapters/live_control.py` |
| `apply_pending`, `watch`, `controlled` | `LiveControl.apply_pending`, `LiveControl.watch`, `LiveControl.controlled` (Finding 6) |
| `card_claim`, `branch_claim` | `ClaimRow.card_claim`, `ClaimRow.branch_claim` (Finding 7) |
| `_utcnow` | an injected `Clock` (Finding 4) |
| `uuid4().hex` | `IdSource.new().hex` (Finding 4) |
| `Store` | `DbRunStore` |
| `store_db.StoreBusyError` | `StoreBusyError` in `unlit/modules/runstore/domain/errors.py` |
| `Wrapped`, `_BusyCleanup`, `_BusyRelease` | `_BusyLeases` and `DbRunStore` subclasses in `L` (Finding 8) |
| `root`, `opened_store` | `_store` in `L` |
| `_send`, `_read_lease`, `_requests`, `_plant`, `_held`, `_all_claims`, `_within`, `_until`, `_heartbeat_threads`, `FakeAgent` | test-local helpers of `L` |
| `_events`, `_control_warnings` | `_handled` and `_warnings` in `L` |
| `_lease_row`, `_at` | `_LEASE` and `_after` in `H` |

## Tests

`L` is `tests/modules/runstore/adapters/test_live_control.py`; `H` is `tests/modules/runstore/domain/test_lease_row.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_pid_alive_true_for_self_false_for_missing_pid_true_on_permission_error:261` | reshaped | `L::test_a_lease_on_the_local_processes_judges_a_same_host_holder_by_its_pid` | rows `this-process`, `init`, `a-reaped-child`: a real reaped child and pid 1 instead of a patched `os.kill`, judged through `Lease` (Finding 2) |
| `test_pid_alive_is_false_for_non_positive_pids_without_signalling:277` | reshaped | `L::test_a_lease_on_the_local_processes_judges_a_same_host_holder_by_its_pid` | rows `pid-zero`, `a-negative-pid`: taken over, so never judged alive (`os.kill(0, 0)` would succeed) |
| `test_lease_is_live_within_stale_window_same_host_live_pid:286` | reshaped | `H::test_is_live` | row `fresh-same-host-live-pid` |
| `test_lease_is_stale_past_window:291` | reshaped | `H::test_is_live` | rows `at-the-boundary`, `just-past-the-boundary`, `a-shorter-stale-after` |
| `test_lease_on_same_host_with_dead_pid_is_not_live:307` | reshaped | `H::test_is_live` | row `same-host-dead-pid`; the probe's answer is `pid_alive` (Finding 3) |
| `test_lease_on_other_host_is_live_regardless_of_pid:319` | reshaped | `H::test_is_live` | rows `other-host-dead-pid`, `other-host-stale` |
| `test_control_constants_match_the_design:327` | reshaped | `H::test_lease_stale_seconds_is_thirty`, `L::test_the_control_constants` | split by where each constant lives |
| `test_control_module_imports_no_cli_orchestrate_or_grafo:333` | left | | source scan; `xarch check --strict` holds what a part may import |
| `test_control_does_not_import_sqlite3:356` | left | | source scan; no rule pins it (Finding 9) |
| `test_card_claim_and_branch_claim_name_their_keys:372` | reshaped | `H::test_claim_keys` | static methods of `ClaimRow` (Finding 7) |
| `test_lease_acquires_on_enter_and_releases_on_exit:383` | reshaped | `L::test_a_lease_holds_the_run_while_entered_and_releases_it_on_exit` | the default pid and host are `_Host`'s; the real ones are `L::test_a_lease_on_the_local_processes_records_this_host_and_pid` |
| `test_lease_releases_on_exception_and_reraises:405` | reshaped | `L::test_a_lease_releases_on_an_exception_and_re_raises_it` | |
| `test_lease_close_window_stops_accepting:414` | reshaped | `L::test_lease_close_window_stops_accepting` | |
| `test_lease_heartbeat_thread_beats_and_stops_on_exit:421` | reshaped | `L::test_the_heartbeat_thread_beats_and_stops_on_exit` | a `DbRunStore` subclass for `Wrapped` |
| `test_lease_heartbeat_survives_a_store_busy_error:444` | reshaped | `L::test_a_missed_heartbeat_is_logged_and_the_next_beat_moves_it` | `_BusyLeases` through the real retry; the thread alive after the busy beats |
| `test_a_missed_heartbeat_is_logged_and_the_next_beat_moves_it:466` | reshaped | `L::test_a_missed_heartbeat_is_logged_and_the_next_beat_moves_it` | `_BusyLeases` with `2 * RETRY_ATTEMPTS` busy calls for the patched `beat` |
| `test_lease_heartbeat_ends_on_a_raw_operational_error:499` | reshaped | `L::test_a_raw_error_ends_the_heartbeat_thread` | a raw `disk I/O error`, which the real retry does not retry, for `database is locked`, which it would; `threading.excepthook` through `monkeypatch` (Finding 8) |
| `test_a_lease_fences_its_store_only_while_it_is_held:527` | reshaped | `L::test_a_lease_fences_its_store_only_while_it_is_held` | the takeover by an observer `UPDATE`; a fenced `submit` for `record_run` |
| `test_a_lease_takes_its_claims_and_displaces_nothing_on_a_fresh_run:555` | reshaped | `L::test_a_lease_takes_its_claims_and_displaces_nothing_on_a_fresh_run` | |
| `test_a_lease_takes_over_a_holder_that_is_stale_at_its_own_clock:568` | reshaped | `L::test_a_lease_takes_over_a_holder_that_is_stale_at_its_own_clock` | |
| `test_a_lease_refuses_a_live_holder_and_leaves_no_trace:581` | reshaped | `L::test_a_lease_refuses_a_live_holder_and_leaves_no_trace` | the store unbound afterwards too |
| `test_a_lease_refuses_a_key_another_live_run_claims:601` | reshaped | `L::test_a_lease_refuses_a_key_another_live_run_claims` | |
| `test_lease_exit_releases_claims_then_lease_even_on_exception:622` | reshaped | `L::test_lease_exit_releases_claims_while_the_lease_still_stands_then_the_lease` | the order is what `release_claims` sees, the lease row still in place (Finding 8); the exception half is `L::test_a_lease_releases_on_an_exception_and_re_raises_it` |
| `test_lease_exit_leaves_a_new_holders_lease_and_claims_alone:656` | reshaped | `L::test_lease_exit_leaves_a_new_holders_lease_and_claims_alone` | |
| `test_busy_releases_on_a_failing_exit_are_logged_and_the_error_kept:677` | reshaped | `L::test_busy_releases_on_a_failing_exit_are_logged_and_the_error_kept` | `_BusyLeases`; the binding seen by a fenced write after a steal, not `_token` |
| `test_a_busy_release_on_a_clean_exit_still_raises:701` | reshaped | `L::test_a_busy_release_on_a_clean_exit_still_raises` | the attempts counted by `_BusyLeases` |
| `test_a_non_busy_release_error_on_a_failing_exit_keeps_todays_behaviour:714` | reshaped | `L::test_a_non_busy_release_error_on_a_failing_exit_propagates` | |
| `test_a_handed_off_lease_stops_beating_unbinds_and_releases_nothing:741` | reshaped | `L::test_a_handed_off_lease_stops_beating_unbinds_and_releases_nothing` | |
| `test_an_adopting_lease_keeps_the_token_and_claims_and_releases_both_on_exit:770` | reshaped | `L::test_an_adopting_lease_keeps_the_token_and_claims_and_releases_both_on_exit` | a `DbRunStore` subclass whose `take_lease` fails the test |
| `test_an_adopting_lease_refuses_a_token_that_no_longer_holds_the_run:800` | reshaped | `L::test_an_adopting_lease_refuses_a_token_that_no_longer_holds_the_run` | |
| `test_apply_pending_requests_each_row_in_order_and_marks_handled:817` | reshaped | `L::test_apply_pending_requests_each_row_in_order_and_marks_it_handled` | `LiveControl.apply_pending` (Finding 6) |
| `test_a_request_under_an_old_lease_token_is_never_applied:847` | reshaped | `L::test_a_request_under_an_old_lease_token_is_never_applied` | |
| `test_watch_swallows_store_busy_error_and_keeps_polling:863` | reshaped | `L::test_watch_swallows_store_busy_and_keeps_polling`, `L::test_watch_ends_on_any_other_error` | split; rows `runtime-error`, `raw-operational-error` |
| `test_controlled_returns_work_result_and_applies_a_request_sent_mid_run:912` | reshaped | `L::test_controlled_returns_the_works_result_and_applies_a_request_sent_mid_run` | |
| `test_controlled_cancels_work_and_reraises_when_the_watcher_crashes:932` | reshaped | `L::test_controlled_cancels_the_work_and_re_raises_when_the_watcher_crashes` | |
| `test_controlled_closes_the_window_then_sweeps_once_on_exit:958` | reshaped | `L::test_controlled_closes_the_window_then_sweeps_once_on_exit` | the order is the `accepting` each poll saw, `[True, False]` (Finding 8) |
| `test_controlled_cancels_work_on_exception_and_always_stops_the_watcher:993` | reshaped | `L::test_controlled_cancels_the_work_on_an_exception_and_always_stops_the_watcher` | |
| `test_busy_cleanup_writes_after_a_failed_work_are_logged_not_raised:1031` | reshaped | `L::test_busy_cleanup_after_a_failed_work_is_logged_not_raised` | `_BusyLeases` for `_BusyCleanup` |
| `test_busy_cleanup_writes_never_replace_a_cancellation:1063` | reshaped | `L::test_busy_cleanup_never_replaces_a_cancellation` | |
| `test_a_busy_final_sweep_after_work_returned_still_raises:1092` | reshaped | `L::test_a_busy_final_sweep_after_the_work_returned_still_raises` | |

Counts: Tests 40, Mapped 38 (moved 0, reshaped 38), Left 2, Added 2.

## Added

- `L::test_a_lease_refuses_a_same_host_holder_only_while_its_pid_lives`: rows `pid-alive` (refused), `pid-dead`
  (taken over): the probe's answer about the holder's pid decides (Finding 3).
- `L::test_a_lease_on_the_local_processes_records_this_host_and_pid`: the row carries `os.getpid()` and
  `socket.gethostname()` (Finding 2).
```

Recount the table before saving: `grep -c "^| \`test_" docs/project/engine-test-map/test_control.md` must print 40,
`grep -c "| left |"` 2, `grep -c "| reshaped |"` 38.

- [ ] **Step 2: Update `test_writer.md`**

In `docs/project/engine-test-map/test_writer.md`:

1. Line 3: `Cards \`0eefeca7\`, \`fcd8d458\`, \`8842d47a\`.` becomes `Cards \`0eefeca7\`, \`fcd8d458\`, \`8842d47a\`, \`ec1565e2\`.`
2. Finding 3 becomes: ``3. `bind_lease` came with card `0eefeca7`, because the fence cannot be proved without a bound token; the other lease methods came with card `ec1565e2` (Finding 23). Closed by card `ec1565e2`.``
3. Finding 8 becomes: ``8. `_log` came with card `ec1565e2`, used by `_record_claim_conflict` (Finding 24); `_node_lines` sits in `am:35-505` but has no caller until card 03.2.5.1. Card 03.2.5.1.``
4. Finding 12 becomes: ``12. Three rows are `left` for card 03.2.5.1 (`:317`, `:806`, `:1909`). Card 03.2.5.1.``
5. After Finding 22, add:

```markdown
23. The lease methods (`take_lease`, `release_claims`, `beat`, `close_window`, `release_lease`, `adopt_lease`,
    `set_lease_holder`, `mark_control_handled`) are unfenced, as in `am`: a token that lost the lease beats, closes and
    releases nothing, silently (`S::test_a_lease_is_touched_only_through_its_own_token`,
    `S::test_a_stale_token_heartbeat_in_a_batch_changes_nothing_and_fails_no_one`); `pending_controls` reads on the read
    connection through `DbLeases.pending_controls(..., connection=)`. None, by design.
24. `_record_claim_conflict`'s warning is on the logger `unlit.modules.runstore.adapters.db_run_store` (`am`:
    `agent_manager.store.writer`). None, by design.
```

6. In `## Where each name went`, replace the row `| \`_log\`, \`_node_lines\` | their cards (Finding 8) |` with the two rows

```markdown
| `_log` | `_log` in `unlit/modules/runstore/adapters/db_run_store.py` (Finding 24) |
| `_node_lines` | card 03.2.5.1 (Finding 8) |
```

   and add, after the `save_checkpoint, ...` row:

```markdown
| `take_lease`, `_record_claim_conflict`, `release_claims`, `beat`, `close_window`, `release_lease`, `adopt_lease`, `set_lease_holder`, `pending_controls`, `mark_control_handled` | `DbRunStore`, same names; `pending_controls` passes the read connection to `DbLeases` (Finding 23) |
| `_take_t1`, `_plant_holder`, `_plant_control`, `_claims`, `_failing_insert_for`, `_recording_take_lease`, `_stamped_between`, `_NO_COORDINATES` | `_take`, `_plant_holder`, `_plant_control`, `_claims`, `_FailingEvents`, `_RecordingLeases`, the `_Ticks` reading, `_NO_COORDINATES` in `S` |
```

7. Replace these rows of `## Tests` (match on the `am` test name):

```markdown
| `test_the_writer_is_not_used_by_reads:806` | left | | `S::test_a_read_does_not_use_the_writer` and `S::test_the_read_methods_do_not_use_the_writer` prove `read` and six of the seven (row `pending_controls` added by card `ec1565e2`); `load_run`: card 03.2.5.1 (card 03.2.5.1) |
| `test_a_write_from_inside_a_job_raises_instead_of_deadlocking:912` | reshaped | `S::test_a_checkpoint_or_comment_write_from_inside_a_job_raises_instead_of_deadlocking` | row `beat`, beside the other lease writers' rows; `S::test_a_submit_from_inside_a_job_raises_instead_of_deadlocking` proves it through `submit` |
| `test_heartbeat_writes_waiting_together_share_one_transaction:1732` | reshaped | `S::test_heartbeat_writes_waiting_together_share_one_transaction` | the row read through an observer client; the savepoints counted too |
| `test_record_jobs_never_batch:1763` | reshaped | `S::test_record_jobs_never_batch` | coalesced `submit`s; no savepoint either; the `beat` half is `S::test_record_jobs_never_batch_with_beats` |
| `test_two_beats_in_one_batch_leave_the_later_heartbeat:1793` | reshaped | `S::test_two_beats_in_one_batch_leave_the_later_heartbeat` | the row read through an observer client |
| `test_a_stale_token_heartbeat_in_a_batch_changes_nothing_and_fails_no_one:1814` | reshaped | `S::test_a_stale_token_heartbeat_in_a_batch_changes_nothing_and_fails_no_one` | the row read through an observer client |
| `test_heartbeats_racing_records_all_land:1847` | reshaped | `S::test_heartbeats_racing_records_all_land` | events and lines read through an observer client |
| `test_a_lost_lease_writes_no_line_no_event_and_no_row:1881` | reshaped | `S::test_a_lost_lease_writes_no_event_and_no_row` | the lease taken by `take_lease` and deleted by an observer; `S::test_a_record_of_a_store_that_lost_its_lease_writes_no_event_and_no_row` proves the record half with a seeded lease |
| `test_a_busy_re_run_of_take_lease_still_claims_every_key:1953` | reshaped | `S::test_a_busy_re_run_of_take_lease_commits_one_event_and_every_claim` | a `DbEvents` busy once after its insert, for the patched `take_lease`; the claims a generator |
| `test_mark_control_handled_writes_one_control_handled_event_with_the_row:2097` | reshaped | `S::test_mark_control_handled_writes_one_control_handled_event_with_the_row` | `ts` is the `_Ticks` reading, not a wall-clock window |
| `test_mark_control_handled_of_an_unknown_seq_changes_nothing:2128` | reshaped | `S::test_mark_control_handled_changes_nothing_for_an_unknown_or_handled_seq` | row `unknown-seq` |
| `test_a_second_mark_control_handled_keeps_the_first_and_writes_no_event:2142` | reshaped | `S::test_mark_control_handled_changes_nothing_for_an_unknown_or_handled_seq` | row `handled-twice` |
| `test_a_failed_control_handled_insert_leaves_the_request_pending:2159` | reshaped | `S::test_a_failed_control_handled_insert_leaves_the_request_pending` | `_FailingEvents` for the patched `store_events.insert` |
| `test_a_first_take_lease_writes_one_lease_acquired_event:2179` | reshaped | `S::test_a_first_take_lease_writes_one_lease_acquired_event` | `ts` is the `_Ticks` reading taken on the writer thread |
| `test_a_take_lease_with_no_claims_records_an_empty_claims_list:2213` | reshaped | `S::test_a_take_lease_with_no_claims_records_an_empty_claims_list` | events read through an observer client |
| `test_a_take_over_a_dead_holder_writes_lease_taken_over_naming_it:2225` | reshaped | `S::test_a_take_over_a_dead_holder_writes_lease_taken_over_naming_it` | the holder planted through an observer client |
| `test_a_re_take_under_the_same_token_writes_lease_taken_over:2249` | reshaped | `S::test_a_re_take_under_the_same_token_writes_lease_taken_over` | events read through an observer client |
| `test_a_failed_lease_event_rolls_the_take_back_and_leaves_the_store_unbound:2273` | reshaped | `S::test_a_failed_lease_event_rolls_the_take_back_and_leaves_the_store_unbound` | `_FailingEvents` for the patched `store_events.insert` |
| `test_a_busy_re_run_of_take_lease_commits_one_lease_event:2302` | reshaped | `S::test_a_busy_re_run_of_take_lease_commits_one_event_and_every_claim` | `_BusyAfterInsert` and `_retry` for `RETRY_FIRST_PAUSE` |
| `test_a_lease_event_takes_a_run_seq_but_is_no_node_line:2327` | reshaped | `S::test_a_lease_event_takes_a_run_seq_but_is_no_node_line` | lines read through an observer client |
| `test_the_other_lease_writes_record_no_event:2345` | reshaped | `S::test_the_other_lease_writes_record_no_event` | events read through an observer client |
| `test_a_take_refused_by_a_live_lease_records_one_claim_conflict:2381` | reshaped | `S::test_a_take_refused_by_a_live_lease_records_one_claim_conflict` | `_RecordingLeases` for the patched `take_lease` |
| `test_a_take_refused_by_a_held_claim_records_its_key_and_holder:2419` | reshaped | `S::test_a_take_refused_by_a_held_claim_records_its_key_and_holder` | events and claims read through an observer client |
| `test_a_failed_claim_conflict_write_is_logged_and_the_refusal_still_raised:2455` | reshaped | `S::test_a_failed_claim_conflict_write_is_logged_and_the_refusal_still_raised` | the logger `unlit.modules.runstore.adapters.db_run_store` (Finding 24) |
| `test_a_base_exception_from_the_claim_conflict_job_propagates:2485` | reshaped | `S::test_a_base_exception_from_the_claim_conflict_job_propagates` | `_FailingEvents` raising `KeyboardInterrupt` |
```

8. The counts line becomes `Counts: Tests 85, Mapped 74 (moved 5, reshaped 69), Left 11, Added 28.`
9. In `## Added`, append:

```markdown
- `S::test_pending_controls_sees_only_committed_requests`: a read beside a held write returns `[]` at once; a read
  inside a job returns `[]` and does not deadlock; both rows read afterwards (Finding 23).
- `S::test_take_lease_binds_the_store_after_the_commit_and_a_refusal_keeps_the_binding`: a fenced write lands after
  the take and is refused after a steal; a refused re-take leaves the binding to `t1`.
```

Recount: `grep -c "| left |" docs/project/engine-test-map/test_writer.md` must print 11; `grep -c "| reshaped |"` 69;
`grep -c "| moved |"` 5. If a number differs, fix the counts line to what the file holds and say so in the commit.

- [ ] **Step 3: Update `test_store.md`**

1. Line 3: add `` `ec1565e2` `` to the cards: `Cards \`0eefeca7\`, \`fcd8d458\`, \`8842d47a\`, \`ec1565e2\`.`
2. In `## Where each name went`, replace the row `| \`stores\`, \`_alive\`, \`_dead\`, ... |` with

```markdown
| `stores`, `_alive`, `_dead` | `_store` and `_take`'s `live` in `S` |
| `_plant_lease`, `_taker`, `_TAKER` | the `plant` and race modes of `_TAKER` in `tests/soak/runstore/test_lease_race.py` |
| `_record_full_run`, `_record_one_subtask`, `_plant_raw_payload`, `_raw_sql` | left with their tests |
```

3. Replace these rows of `## Tests`:

```markdown
| `test_a_lease_is_touched_only_through_its_own_token:3801` | reshaped | `S::test_a_lease_is_touched_only_through_its_own_token` | rows read through an observer client; `st.connection.in_transaction` has no counterpart (the writing connection never leaves its thread) |
| `test_set_lease_holder_moves_pid_and_host_only_for_its_own_token:3845` | reshaped | `S::test_set_lease_holder_moves_pid_and_host_only_for_its_own_token` | the row read through an observer client |
| `test_adopt_lease_binds_the_held_token_and_numbers_after_the_last_line:3864` | reshaped | `S::test_adopt_lease_binds_the_held_token_and_numbers_after_the_last_line` | |
| `test_adopt_lease_refuses_a_token_that_does_not_hold_the_run:3890` | reshaped | `S::test_adopt_lease_refuses_a_token_that_does_not_hold_the_run` | |
| `test_reacquiring_a_lease_replaces_the_old_token_and_other_runs_are_untouched:3909` | reshaped | `S::test_reacquiring_a_lease_replaces_the_old_token_and_other_runs_are_untouched` | the count read through an observer client |
| `test_a_request_from_another_connection_is_pending_for_its_lease_only:3944` | reshaped | `S::test_a_request_from_another_connection_is_pending_for_its_lease_only` | requests planted through an observer `DbLeases.add_control` |
| `test_control_seqs_are_numbered_and_handled_per_run:3984` | reshaped | `S::test_control_requests_are_handled_per_run` | requests planted through an observer `DbLeases.add_control` |
| `test_take_lease_refuses_a_live_foreign_lease:4532` | reshaped | `S::test_take_lease_refuses_a_live_foreign_lease` | `_alive` and `_dead` are `_take`'s `live` |
| `test_take_lease_takes_over_a_dead_lease:4549` | reshaped | `S::test_take_lease_takes_over_a_dead_lease` | |
| `test_claims_are_all_or_nothing:4575` | reshaped | `S::test_claims_are_all_or_nothing` | claims read through an observer client |
| `test_a_claim_under_a_dead_lease_is_overwritten:4599` | reshaped | `S::test_a_claim_under_a_dead_lease_is_overwritten` | |
| `test_a_resume_rewrites_its_own_runs_claims:4617` | reshaped | `S::test_a_resume_rewrites_its_own_runs_claims` | |
| `test_release_claims_deletes_only_its_own_tokens_rows:4635` | reshaped | `S::test_release_claims_deletes_only_its_own_tokens_rows` | the stale claim planted through an observer client |
| `test_the_new_owner_continues_the_sequence:4656` | reshaped | `S::test_the_new_owner_continues_the_sequence`, `S::test_a_fenced_job_lands_while_its_token_holds_the_lease` | lines read through an observer client |
| `test_two_processes_taking_one_dead_lease_leave_exactly_one_owner:4716` | reshaped | `tests/soak/runstore/test_lease_race.py::test_two_processes_taking_one_dead_lease_leave_exactly_one_owner` | soak tier, as `am`'s `soak` mark; 20 attempts as rows; the dead `t0` planted by a child (`plant` mode) |
| `test_a_refused_floor_under_a_held_lease_writes_nothing_and_keeps_the_lease:5091` | reshaped | `S::test_a_refused_floor_under_a_held_lease_keeps_the_lease`, `S::test_a_refused_floor_under_a_lease_taken_by_take_lease_keeps_the_lease` | a seeded lease and `bind_lease`, then a lease taken by `take_lease` |
| `test_a_taken_over_store_saves_neither_row_with_a_floor:5110` | reshaped | `S::test_every_checkpoint_and_comment_write_of_a_store_that_lost_its_lease_raises_and_writes_nothing`, `S::test_every_fenced_write_of_a_store_taken_over_by_take_lease_raises_and_writes_nothing` | rows `save_checkpoint`, `save_checkpoint-with-floor` of each |
| `test_an_enqueue_under_a_lost_lease_raises_and_writes_nothing:5569` | reshaped | `S::test_every_checkpoint_and_comment_write_of_a_store_that_lost_its_lease_raises_and_writes_nothing`, `S::test_every_fenced_write_of_a_store_taken_over_by_take_lease_raises_and_writes_nothing` | row `enqueue_comment` of each |
| `test_a_refused_enqueue_rolls_back_and_writes_nothing:5588` | reshaped | `S::test_a_refused_enqueue_writes_nothing_and_the_key_enqueues_later`, `S::test_a_refused_enqueue_under_a_taken_lease_writes_nothing` | row `refused-by-trigger`, then under a lease taken by `take_lease` |
| `test_a_taken_over_store_neither_marks_nor_fails_a_comment:5791` | reshaped | `S::test_every_checkpoint_and_comment_write_of_a_store_that_lost_its_lease_raises_and_writes_nothing`, `S::test_every_fenced_write_of_a_store_taken_over_by_take_lease_raises_and_writes_nothing` | rows `mark_comment_posted`, `record_comment_failure` of each |
```

4. The counts line becomes `Counts: Tests 234, Mapped 92, Left 142, Added 0.`

Recount: `grep -c "| left |" docs/project/engine-test-map/test_store.md` must print 142, and
`grep -c "03.2.4.4" docs/project/engine-test-map/test_store.md` 0.

- [ ] **Step 4: Update `test_leases.md`**

1. Line 3: `Cards \`67ce9cf4\`, \`8842d47a\`.` becomes `Cards \`67ce9cf4\`, \`8842d47a\`, \`ec1565e2\`.`
2. Finding 4 becomes:

```markdown
4. `am:431`'s check that `Store.pending_controls` returns what the leaf returns, and `am:670`'s eighteen delegation
   ids, are proved by behaviour, not a spy. The checkpoint and outbox ids came with card `8842d47a`; the lease ids
   with card `ec1565e2` (`test_db_run_store.py::test_a_first_take_lease_writes_one_lease_acquired_event` through
   `::test_the_new_owner_continues_the_sequence`), and `pending_controls`' read through the read connection
   (`test_db_run_store.py::test_the_read_methods_do_not_use_the_writer`, row `pending_controls`,
   `::test_pending_controls_sees_only_committed_requests`, and
   `T::test_pending_controls_reads_through_a_given_connection`). The row stays `left`, a spy being what this
   repository's rules forbid. Closed by card `ec1565e2`.
```

3. Finding 6 becomes:

```markdown
6. `is_live` stays an injected callable of `DbLeases.take_lease`; `am`'s `control.lease_is_live` is
   `LeaseRow.is_live`, wired by `Lease` (`test_live_control.py::test_a_lease_takes_over_a_holder_that_is_stale_at_its_own_clock`,
   `::test_a_lease_refuses_a_live_holder_and_leaves_no_trace`,
   `::test_a_lease_refuses_a_same_host_holder_only_while_its_pid_lives`). Closed by card `ec1565e2`.
```

4. In `## Added`, append:

```markdown
- `T::test_pending_controls_reads_through_a_given_connection`: given a connection on another file, the rows are that
  file's; the client's file is never created; the connection is left out of a transaction (Finding 4).
```

- [ ] **Step 5: Update `README.md`**

In `docs/project/engine-test-map/README.md`:

1. In the `## Milestone 2: the files mapped` table, replace the three rows and add one after `test_store.md`:

```markdown
| [test_leases.md](test_leases.md) | `tests/store/test_leases.py` | `67ce9cf4`, `0eefeca7`, `8842d47a`, `ec1565e2` | 28 | 22 | 6 | 21 |
| [test_writer.md](test_writer.md) | `tests/store/test_writer.py` | `0eefeca7`, `fcd8d458`, `8842d47a`, `ec1565e2` | 85 | 74 | 11 | 28 |
| [test_store.md](test_store.md) | `tests/test_store.py` | `0eefeca7`, `fcd8d458`, `8842d47a`, `ec1565e2` | 234 | 92 | 142 | 0 |
| [test_control.md](test_control.md) | `tests/test_control.py` | `ec1565e2` | 40 | 38 | 2 | 2 |
```

2. Finding 41 becomes: ``41. `Store`'s `pending_controls` comparison and the lease ids among its eighteen delegations are proved by behaviour through `DbRunStore` (card `ec1565e2`), as the checkpoint and outbox ids were (card `8842d47a`). Closed by card `ec1565e2`.`` (keep its link line).
3. Finding 43 becomes: ``43. `is_live` stays injected in `DbLeases`; `control.lease_is_live` is `LeaseRow.is_live`, wired by `Lease`. Closed by card `ec1565e2`.`` (keep its link line).
4. Finding 65 becomes: ``65. `_log` came with card `ec1565e2`; `_node_lines` has no caller until card 03.2.5.1. Card 03.2.5.1.`` (keep its link line).
5. Finding 69 becomes: ``69. Three rows are `left` for card 03.2.5.1. Card 03.2.5.1.`` (keep its link line).
6. After Finding 83's link line, before `## Not yet brought over`, add:

```markdown
**test_writer.md (card `ec1565e2`)**

84. The lease methods are unfenced, as in `am`: a stale token writes nothing, silently. None, by design.
    [test_writer.md, Finding 23](test_writer.md#findings)
85. `_record_claim_conflict` warns on `unlit.modules.runstore.adapters.db_run_store`. None, by design.
    [test_writer.md, Finding 24](test_writer.md#findings)

**test_control.md**

86. The live control is an adapter, not a service; the `runs` module reaches it through a port its card adds. Flagged
    for the maintainer. [test_control.md, Finding 1](test_control.md#findings)
87. No port; the process probe is `LocalProcesses` in `infra/` (an adapter must reach `infra/` or a `contract/`), proved
    through `Lease`. Flagged for the maintainer. [test_control.md, Finding 2](test_control.md#findings)
88. `lease_is_live` is `LeaseRow.is_live`; `Lease` asks the probe first, also for another host's row. Flagged for the
    maintainer. [test_control.md, Finding 3](test_control.md#findings)
89. `clock`, `ids` and `processes` are required, never defaulted to the real ones. Flagged for the maintainer.
    [test_control.md, Finding 4](test_control.md#findings)
90. `DbLeases.pending_controls` takes a keyword-only `connection`. Flagged for the maintainer.
    [test_control.md, Finding 5](test_control.md#findings)
91. `apply_pending`, `watch`, `controlled` are methods of `LiveControl` (`parts.adapters.holds`). Flagged for the
    maintainer. [test_control.md, Finding 6](test_control.md#findings)
92. `card_claim`, `branch_claim` are static methods of `ClaimRow` (`parts.domain.holds`). Flagged for the maintainer.
    [test_control.md, Finding 7](test_control.md#findings)
93. `am`'s proxies are reshaped into `DbLeases` and `DbRunStore` subclasses through the real retry; `threading.excepthook`
    is the one hook replaced. Flagged for the maintainer. [test_control.md, Finding 8](test_control.md#findings)
94. `:356`'s no-`sqlite3` scan is left; no rule pins it. Flagged for the maintainer.
    [test_control.md, Finding 9](test_control.md#findings)
95. The heartbeat thread and the logger are named for `unlit`. None, by design.
    [test_control.md, Finding 10](test_control.md#findings)
```

7. In `## Not yet brought over`, **Source files**, the `2, \`runstore\`` row becomes
   ``| 2, `runstore` | `store/{backup,queries,replay,writer}.py`, the read side of `cli.py` (`status`, `runs`, `events`, `watch`, `logs`, `backup`) |``
   (`control.py` leaves it).
8. In the paragraph after that table, change ``and the checkpoint and comment methods, `:764-940`), and `paths.py` `` to
   ``the checkpoint and comment methods, `:764-940`, and the lease and control methods with `_log`, `:930-1160`), `control.py` in full (with `pid_alive` in `infra/`), and `paths.py` ``.
9. In **Test files**, the `| 2 |` row drops `` `tests/test_control.py`, ``.

Check: `grep -n "03.2.4.4" docs/project/engine-test-map/*.md` prints nothing.

- [ ] **Step 6: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green (docs do not change them; this confirms the branch is green at the end of the card).

- [ ] **Step 7: Commit**

```bash
git add docs/project/engine-test-map/test_control.md docs/project/engine-test-map/test_writer.md \
  docs/project/engine-test-map/test_store.md docs/project/engine-test-map/test_leases.md docs/project/engine-test-map/README.md
git commit -m "Engine test map: test_control.md mapped; the lease rows of test_writer.md and test_store.md mapped; findings closed and added (ec1565e2)"
```

---

## Self-review against the spec

1. **Spec coverage.** B1 → Task 1 (`T` 42). B5 → Task 1 (`H` 43-45; `K` 45 is `H::test_claim_keys`, Departure 3).
   B2 `take_lease`, `_record_claim_conflict`, B4 refusal rows → Task 2 (`S` 1-7, 9-12, 41). B2 other writers, B3, B4
   other rows → Task 3 (`S` 8, 13-40; the three table extensions of `S` 39). B6 → Task 4 (`LocalProcesses` in `infra/`,
   Departure 1; `P` 46-48 as the two local-processes tests in `L`). B7 → Task 4 (`L` 49-69, plus `L` 60 added). B8 →
   Task 5 (`L` 70-80 through `LiveControl`, Departure 2). `R` 81 → Task 5, run once by hand. The maps and `README.md`
   → Task 6. The spec's out-of-scope items are untouched: no port, no `bootstrap/`, no `DbLeases` SQL change, no
   change to `pyproject.toml`, the profile, `tests/architecture/` or `tests/scenario/`.
2. **Placeholder scan.** Every code step holds the code; the only conditional steps are the spec's own ("if
   `pass-through` flags ..., follow its `fix:` line"; "if a guard refuses `_Processes` ..., stop and say so").
3. **Type consistency.** `take_lease(*, token, pid, host, now, is_live, claims)` is the same in Tasks 2, 4 and the soak
   script; `LiveControl(store, stop, *, clock, interval)` with `apply_pending(token)`, `watch(token)`,
   `controlled(work, *, lease)` is the same in Task 5's code and tests; `LeaseRow.is_live(*, now, here, pid_alive,
   stale_after)` matches Task 1 and Task 4's lambda; `_busy_leases(calls, **busy)` is called with a list first
   everywhere; `ClaimRow.card_claim`/`branch_claim` match Task 1 and the maps.
4. **Review Focus.** Each of the five lines names the tests that pin it, all inside Tasks 1, 2, 4 and 5.
<!-- task-pipeline: validated -->
