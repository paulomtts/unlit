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
