# 03.2.2.3 runstore: leases, claims and control requests — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am`'s `store/leases.py:1-393` into `unlit`: the four frozen rows into the runstore domain, the three
lease errors beside `StoreBusyError`, and the fourteen functions over `run_leases`, `run_claims` and `run_controls` as
the adapter `DbLeases` over `SqliteClient`, with `am`'s behaviour unchanged; map `am`'s 28 lease tests.

**Architecture:** `unlit/modules/runstore/domain/lease_row.py` holds `LeaseRow`, `ClaimRow`, `ControlRow` and
`LeaseTake`, frozen dataclasses with no I/O. `unlit/modules/runstore/domain/errors.py` gains `LeaseHeldError`,
`ClaimHeldError` (both `RuntimeError`) and `LeaseLostError` (a `BaseException`). `unlit/modules/runstore/adapters/
db_leases.py` holds `DbLeases(store: SqliteClient)`: every method runs its own SQL inside `with self._store.connect()
as connection:`, so inside a caller's `connect()` block it joins the caller's transaction and never commits (as
`DbEvents` does); three private functions of that file read a `sqlite3.Row` into each row value. Timestamps are written
with the kernel's `iso`.

**Tech Stack:** Python 3.13, `sqlite3`, `pytest`, `ruff`, `xarch` (profile `architecture/unlit/unlit.yaml`), `uv`.

**Spec:** `docs/superpowers/specs/03-2-2-3-runstore-67ce9cf4.md`, reproduced in full (headings demoted one level) in
*The spec* right below the Review Focus. Read it before starting; the plan argues from it. `am` is the read-only
checkout `/home/mtts/Code/agent-manager-pin` at `74cc2a0`: read it, never edit, import or install it.

## Global Constraints

- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Run `uv run xarch where <path>` before creating any file. Checked while planning: `domain/lease_row.py` is `domain/`
  of module `runstore` (never `sqlite3`, no clock), `adapters/db_leases.py` is `adapters/` of `runstore` (must import an
  `infra/` client; may import `kernel/logic/`), and both new test files are unit tier.
- No `#` comments in code or tests; docstrings state contracts only; lines at most 140 characters (`ruff.toml`).
- A move may change layout, never behaviour: each method does what `am:src/agent_manager/store/leases.py` does. Error
  messages are `am`'s, character for character:
  `f"run {holder.run_id!r} is held by a live lease (pid {holder.pid} on {holder.host})"`,
  `f"{key!r} is claimed by run {holder.run_id!r}, whose lease is live (pid {holder.pid} on {holder.host})"`,
  `f"this process lost the lease of run {run_id!r}: {who}"` with `who` = `"no process holds it now"` or
  `f"pid {holder.pid} on {holder.host} holds it now"`.
- `LeaseLostError` is a `BaseException`, not an `Exception`.
- No method of `DbLeases` commits, rolls back or runs `BEGIN`. Reads write nothing and leave
  `connection.in_transaction` as they found it.
- `am`'s design tags ("live control C1/C2", "multi-process X4/X5", "outside the journal") are dropped from docstrings;
  `am pause`/`am status` are written `unlit pause`/`unlit status`; `Store.take_lease` is `DbLeases.take_lease`;
  `store_db.immediate` is `immediate`. No text the code writes names `am`.
- No port, nothing in `application/`, `contract/`, `domain/published.py`, `kernel/`, `bootstrap/`. `RunsDatabase`,
  `DbEvents`, `DbProjects`, `BusyRetry`, `SqliteClient`, `unlit/infra/` (the three table DDLs included), the profile,
  `pyproject.toml`, `tests/scenario/`, `tests/architecture/test_rules.py` and the `am` checkout are not changed.
- Tests: real SQLite files under `tmp_path`; no `.resolve()`, no environment reads, no private names imported
  (`_lease_from_row` and its siblings are never imported), nothing skipped or xfailed, no wall-clock assertion; a table
  row is `pytest.param(..., id="<what it shows>")`; `for` loops and `try` live in module-level helpers, not test bodies
  (comprehensions are fine).
- `ruff`'s `PT` rules apply: `parametrize` names are one comma-separated string, values a list; a `pytest.raises`
  block holds one simple statement.
- Never `pkill`/`killall`/`kill` by pattern; stop a stuck test with `timeout 300 uv run pytest ...`.

## Review Focus

The spec's five candidates are each pinned by a spec test (`T` 14 and 16, 19, 15, 31, 29). These five are what the
spec implies but its tests do not reach; each has its test in Task 2, which owns `DbLeases`:

1. **A live foreign lease on the run and a held claim key at once**: the lease is checked first, so the error is
   `LeaseHeldError` naming the run's own holder, never `ClaimHeldError` —
   `test_take_lease_checks_the_lease_before_the_claims`.
2. **A control request for a `project_id` with no `projects` row** (the spec's error paths name `add_control` too, but
   only `take_lease` has a test): `sqlite3.IntegrityError` matching `FOREIGN KEY constraint failed` —
   `test_add_control_refuses_a_project_with_no_row`.
3. **A rolled-back control request** (a caller's `immediate` block that fails after `add_control`): its `seq` is
   free again, because `seq` is read as `MAX(seq) + 1` on the connection — `test_a_rolled_back_control_request_frees_its_seq`.
4. **Re-taking a run's dead lease under a new token while naming only some of its old claims**: the named ones move to
   the new token, the others stay under the old token (`held_claims` of the new token does not list them) —
   `test_retaking_a_runs_lease_moves_only_the_claims_it_names_to_the_new_token`.
5. **The same key twice in `claims`**: one claim row, no `IntegrityError`, because each claim is an upsert —
   `test_take_lease_with_a_repeated_claim_key_stores_it_once`.

## Calls flagged by the plan (beyond the spec's own)

1. **Five tests are added beyond the spec's T4** (Review Focus 1-5), so `test_leases.md`'s `Added` is 20, not the
   spec's 15; `Tests` 28, `Mapped` 21, `Left` 7 are unchanged. The `README.md` row carries 20.
2. **`T` 37 (`test_take_lease_and_add_control_write_project_id`) writes under `Q`** (the second project, id 2), not
   `P`, so a `project_id` that silently defaulted to 1 would fail. Still `moved`.
3. **`_projects(connection)` commits** (unlike `test_db_events.py`'s), so the `connection.in_transaction` assertions
   after a write prove the write opened the transaction, not the project rows.

All code and tests in this plan were run once against `6ec5199` while planning: `uv run pytest -q` 5018 passed,
`uv run ruff check` clean, `uv run xarch check --strict` "OK: no violations"; the files were then removed.

## File structure

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/runstore/domain/lease_row.py` (create) | 1 | the four frozen row values |
| `unlit/modules/runstore/domain/errors.py` (modify: one import, three classes appended) | 1 | `LeaseHeldError`, `ClaimHeldError`, `LeaseLostError` |
| `tests/modules/runstore/domain/test_lease_row.py` (create) | 1 | rows are frozen, equal by fields |
| `tests/modules/runstore/domain/test_errors.py` (modify: imports, two constants, five tests appended) | 1 | the three errors' messages, attributes and bases |
| `tests/modules/runstore/adapters/test_busy_retry.py` (modify: one import, one row) | 1 | `BusyRetry.run` lets `LeaseLostError` through |
| `unlit/modules/runstore/adapters/db_leases.py` (create) | 2 | `DbLeases` and the three private row readers |
| `tests/modules/runstore/adapters/test_db_leases.py` (create) | 2 | the fourteen methods on real SQLite files |
| `docs/project/engine-test-map/test_leases.md` (create) | 3 | the map of `am`'s 28 lease tests |
| `docs/project/engine-test-map/test_db.md` (modify) | 3 | Finding 9 closed, Finding 10, row `:1448` |
| `docs/project/engine-test-map/README.md` (modify) | 3 | the milestone-2 row, findings 18, 19, 38-44, *Not yet brought over* |

---

## The spec

## 03.2.2.3 runstore: leases, claims and control requests — spec

Card `67ce9cf4`, milestone 2 (`runstore`) of phase 03, the third subtask of story S2 (`86b34d2b`). Built on card
`3a2200ef` (03.2.2.2, head `6ec5199`). Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`
(cited as *design*, by line). Source: `am` at `74cc2a0`, the read-only checkout `/home/mtts/Code/agent-manager-pin`
(cited as `am:<path>:<line>`, paths under `src/agent_manager/` and `tests/`). Never edited, imported or installed.

### Intent

`am:store/leases.py:1-393` comes over: the four frozen row values `LeaseRow`, `ClaimRow`, `ControlRow`, `LeaseTake`;
the three errors `LeaseHeldError`, `ClaimHeldError`, `LeaseLostError`; the three private row readers; and the fourteen
functions over `run_leases`, `run_claims` and `run_controls`: `read_lease`, `read_leases`, `claim_conflicts`,
`held_claims`, `control_requests`, `add_control`, `take_lease`, `release_claims`, `beat`, `close_window`,
`release_lease`, `set_lease_holder`, `pending_controls`, `mark_control_handled`. Each does what it does in `am`; only
the layout changes, on the pattern card `3a2200ef` set for `store/events.py`:

- **The four rows** are frozen values with no I/O: they go to `unlit/modules/runstore/domain/lease_row.py`.
- **The three errors** are the module's errors: they go beside `StoreBusyError` in
  `unlit/modules/runstore/domain/errors.py`. `LeaseLostError` stays a `BaseException`, not an `Exception`.
- **The SQL** becomes the runstore adapter `DbLeases(store: SqliteClient)` in
  `unlit/modules/runstore/adapters/db_leases.py`, one method per `am` function, working on the calling thread's
  connection as `DbEvents` and `DbProjects` do. `_lease_from_row`, `_claim_from_row` and `_control_from_row` stay
  private functions of that file (domain may not import `sqlite3`). `store_db.iso` becomes the kernel's `iso`
  (`unlit/kernel/logic/iso.py`), its first production caller.

The three table DDLs stay as card 03.2.1.2 wrote them (`unlit/infra/sql/tables/run_leases.py`, `run_claims.py`,
`run_controls.py`, in `RunsDatabase`'s `SCHEMA`). Nothing in `unlit/infra/` changes.

The card creates `docs/project/engine-test-map/test_leases.md` for the 28 test functions of
`am:tests/store/test_leases.py`, closes `test_db.md` Finding 9 (the `LeaseLostError` row of the base-exception retry
test), and updates `docs/project/engine-test-map/README.md`.

### Inherited constraints

| Constraint | Source |
|---|---|
| `runstore` takes `store/*` except `legacy`, and "leases, heartbeat, control requests" | design l. 144; card |
| Leases and control requests land in milestone 2 | design l. 172 |
| Pure code to `domain/` or `application/logic/`; code that touches the outside to `adapters/` behind a port | design l. 138-140; card |
| A move may change layout, never behaviour | design l. 161-162; card |
| The engine speaks as `unlit` where a person, an agent or a repository sees the name; no other word changes | design l. 112-116; card |
| `pydantic` only where the profile says: not needed here, not used | design l. 152-154; card |
| No `#` comments, contract-only docstrings, every guard on, the profile not loosened | card |
| A port lands only in the card whose own code first uses it: no application code uses `DbLeases` here, so this card adds no port | card |
| Tests reshaped into this repository's tiers and shapes; no private names; nothing skipped or xfailed; no wall-clock assertion | design l. 177-181; card |
| The test map: every `am` test this card names, against the `unlit` test that proves the same thing, or `left` with the reason; an unproved behaviour is a finding | design l. 186-191; card |
| `tests/scenario/` is frozen | design l. 192; card |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end of this card | card |

### Placement (verified with `uv run xarch where`)

| What | Goes to | Why |
|---|---|---|
| `LeaseRow`, `ClaimRow`, `ControlRow`, `LeaseTake` (`am:13-28`, `:61-73`, `:177-189`, `:85-90`) | `unlit/modules/runstore/domain/lease_row.py` | values, no database, no clock (domain litmus) |
| `LeaseHeldError`, `ClaimHeldError`, `LeaseLostError` (`am:93-132`) | `unlit/modules/runstore/domain/errors.py` (exists) | errors the module's rules raise, named for its things |
| `_lease_from_row`, `_claim_from_row`, `_control_from_row` | private functions of `adapters/db_leases.py` | read a `sqlite3.Row`; domain may not use `sqlite3` |
| the fourteen functions | `DbLeases` methods, `unlit/modules/runstore/adapters/db_leases.py` | SQL against a real system: an adapter, which must import an `infra/` client (`parts.adapters.imports.must`) and holds classes; named `<System><Thing>` like `DbEvents` |

`claim_conflicts` reads rows, so it stays a `DbLeases` method; it is not split into `application/logic/`. Its
`is_live: Callable[[LeaseRow], bool]` stays injected (`am`'s `control.lease_is_live` is a later card's).

Tests: `tests/modules/runstore/domain/test_lease_row.py` (unit, new), rows added to
`tests/modules/runstore/domain/test_errors.py` (unit), `tests/modules/runstore/adapters/test_db_leases.py` (unit, new;
adapter on a real `SqliteClient` file, as `test_db_events.py`), and one row added to
`tests/modules/runstore/adapters/test_busy_retry.py` (unit). Nothing goes to `application/`, `contract/`,
`domain/published.py`, `kernel/` or `bootstrap/`. `RunsDatabase`, `DbEvents`, `DbProjects`, `SqliteClient` and the
table DDLs are not changed.

### Behaviour

#### B1. The rows, `unlit/modules/runstore/domain/lease_row.py`

Each `@dataclass(frozen=True)`, fields exactly in this order, no defaults:

- `LeaseRow`: `run_id: str`, `token: str`, `pid: int`, `host: str`, `acquired_at: datetime`, `heartbeat_at: datetime`,
  `accepting: bool`. Docstring: the running process's claim on a run, a row of `run_leases`; `accepting` is a real
  `bool`, `False` once the control window closes, and a new request must then be refused by the requester.
- `ClaimRow`: `key: str`, `run_id: str`, `token: str`, `claimed_at: datetime`. Docstring: one key a run's lease owns,
  a row of `run_claims`; it counts only while the `run_leases` row of `run_id` still carries `token` and is live,
  otherwise the next `DbLeases.take_lease` naming the key overwrites it.
- `ControlRow`: `run_id: str`, `seq: int`, `lease: str`, `command: str`, `requested_at: datetime`,
  `handled_at: datetime | None`. Docstring: one `unlit pause` / `unlit cancel` request, a row of `run_controls`;
  `lease` is the token it was addressed to, so a row under an old lease never reaches a resumed run.
- `LeaseTake`: `lease: LeaseRow`, `displaced: LeaseRow | None`. Docstring: what `DbLeases.take_lease` took, and the
  earlier lease row it replaced, if any.

`am`'s references to "live control C1/C2", "multi-process X5" and "outside the journal" are design tags of `am`'s own
documents and are dropped; `Store.take_lease` becomes `DbLeases.take_lease`. Assigning a field raises
`dataclasses.FrozenInstanceError`; equal fields mean equal rows.

#### B2. The errors, `unlit/modules/runstore/domain/errors.py` (added)

Messages are `am`'s, character for character (none names `am`):

| Error | Base | Constructor | `str(error)` | Attributes |
|---|---|---|---|---|
| `LeaseHeldError` | `RuntimeError` | `(holder: LeaseRow)` | `f"run {holder.run_id!r} is held by a live lease (pid {holder.pid} on {holder.host})"` | `holder` |
| `ClaimHeldError` | `RuntimeError` | `(key: str, holder: LeaseRow)` | `f"{key!r} is claimed by run {holder.run_id!r}, whose lease is live (pid {holder.pid} on {holder.host})"` | `key`, `holder` |
| `LeaseLostError` | `BaseException` (not `Exception`) | `(run_id: str, holder: LeaseRow \| None)` | `f"this process lost the lease of run {run_id!r}: {who}"`, `who` = `"no process holds it now"` when `holder` is `None`, else `f"pid {holder.pid} on {holder.host} holds it now"` | `run_id`, `holder` |

`LeaseLostError`'s docstring keeps `am:117-122`'s contract: a bound store's lease was taken over or deleted, so it must
write nothing; a `BaseException` so no `except Exception` can swallow it.

#### B3. `DbLeases`, `unlit/modules/runstore/adapters/db_leases.py`

`DbLeases(store: SqliteClient)`. Every method runs inside `with self._store.connect() as connection:`, so inside a
caller's `connect()` block it uses the caller's connection and joins its transaction. No method commits, rolls back
or runs `BEGIN`. Called outside any caller's block, a write is rolled back when the block the method opens ends (as
`DbEvents`, `test_events.md` Finding 2). A method that needs another (`take_lease` → `read_lease`,
`claim_conflicts`; `claim_conflicts` → `read_lease`) calls it on `self`, which joins the same connection. Timestamps
are written with the kernel's `iso` and read with `datetime.fromisoformat`; `accepting` is read as `bool(...)`.

| Method | Behaviour (`am:store/leases.py` lines) |
|---|---|
| `read_lease(self, run_id: str) -> LeaseRow \| None` | `:43-52`. The `run_leases` row of `run_id`, or `None`. |
| `read_leases(self) -> list[LeaseRow]` | `:55-58`. Every row, `ORDER BY run_id`. |
| `claim_conflicts(self, keys: Iterable[str], *, project_id: int, is_live: Callable[[LeaseRow], bool], run_id: str \| None = None) -> list[tuple[str, LeaseRow]]` | `:135-164`. Read-only. For each key in order: the `run_claims` row at `(project_id, key)`; no row, or its `run_id == run_id` → skipped; its run's lease missing, or under another token → skipped **without asking `is_live`**; `is_live(lease)` false → skipped; else `(key, lease)` appended. A claim in another project is never a conflict. |
| `held_claims(self, run_id: str, token: str) -> list[ClaimRow]` | `:167-173`. Rows of `run_id` under `token`, `ORDER BY key`. |
| `control_requests(self, run_id: str, *, lease: str \| None = None) -> list[ControlRow]` | `:204-221`. Every row of `run_id`, `ORDER BY seq`, handled or not; with `lease` only the rows addressed to it. |
| `add_control(self, run_id: str, *, project_id: int, lease: str, command: str, requested_at: datetime) -> ControlRow` | `:224-257`. `seq` = 0 for the run's first request, else `MAX(seq) + 1` of `run_id`, read on the same connection; one `INSERT` with `handled_at` NULL; returns the `ControlRow` built from the arguments. An unknown command raises `sqlite3.IntegrityError` from the table's `CHECK`, the only guard. The docstring says the caller's write transaction (`immediate`) makes the read and the insert one locked write. |
| `take_lease(self, run_id: str, *, project_id: int, token: str, pid: int, host: str, now: datetime, is_live: Callable[[LeaseRow], bool], claims: Iterable[str] = ()) -> LeaseTake` | `:260-320`. `keys = list(claims)` first (a one-shot iterator is read once). The current lease: under another token and `is_live` → `LeaseHeldError(current)`, nothing written. Then `claim_conflicts(keys, project_id=..., is_live=..., run_id=run_id)`: any → `ClaimHeldError(key, holder)` of the first, nothing written. Only then the lease upsert (`ON CONFLICT(run_id)`: token, pid, host, `acquired_at`, `heartbeat_at` = `now`, `accepting = 1`) and each claim's upsert (`ON CONFLICT(project_id, key)`: run_id, token, `claimed_at` = `now`), every row carrying `project_id`. Returns `LeaseTake(lease=LeaseRow(..., acquired_at=now, heartbeat_at=now, accepting=True), displaced=current)`; `current` is the row read before, whatever its token or liveness (so re-taking one's own token, or a dead lease, displaces it). |
| `release_claims(self, run_id: str, token: str) -> None` | `:323-328`. Deletes `run_id`'s claims under `token`, in every project; others untouched. |
| `beat(self, run_id: str, token: str, now: datetime) -> None` | `:331-336`. `heartbeat_at = now` where `run_id` and `token` match; else no row changes. |
| `close_window(self, run_id: str, token: str) -> None` | `:339-344`. `accepting = 0` where both match. |
| `release_lease(self, run_id: str, token: str) -> None` | `:347-352`. Deletes the row where both match. |
| `set_lease_holder(self, run_id: str, token: str, *, pid: int, host: str) -> None` | `:355-362`. Sets `pid`, `host` where both match. |
| `pending_controls(self, run_id: str, token: str) -> list[ControlRow]` | `:365-372`. Rows of `run_id` addressed to `token` with `handled_at IS NULL`, `ORDER BY seq`. |
| `mark_control_handled(self, run_id: str, seq: int, now: datetime) -> ControlRow \| None` | `:375-393`. Unknown `(run_id, seq)`, or already handled → `None`, row untouched (the first `handled_at` stands). Else `handled_at = now` and the row as it now stands (`dataclasses.replace(..., handled_at=now)`). |

The reads (`read_lease`, `read_leases`, `claim_conflicts`, `held_claims`, `control_requests`, `pending_controls`)
write nothing and leave `connection.in_transaction` as they found it. Method docstrings carry `am`'s contracts, with
"`am pause`, `am status`" written "`unlit pause`, `unlit status`", "without a `Store`" dropped (every reader is a
`DbLeases` now), and `store_db.immediate` written `immediate`. No text the code writes names `am`.

#### Error paths, in one place

- A live lease under another token: `LeaseHeldError`, `holder` the live row; no row written.
- A claim key another run of the same project holds under a live lease: `ClaimHeldError` for the first such key in
  `claims` order; no lease or claim written.
- An unknown control command: `sqlite3.IntegrityError` (`CHECK constraint failed`), unchanged.
- A `project_id` with no `projects` row, in `take_lease` or `add_control`: `sqlite3.IntegrityError`
  (`FOREIGN KEY constraint failed`), because `SqliteClient` turns foreign keys on; `am` stored it (Calls flagged 2).
- An unknown or handled `seq` in `mark_control_handled`: `None`, not an error.
- Any write whose `token` no longer holds the row (`beat`, `close_window`, `release_lease`, `set_lease_holder`,
  `release_claims`): nothing changes, no error.
- `LeaseLostError` is not raised by this card's code (the writer's fence raises it, a later card); `BusyRetry.run`
  lets it through like any base exception.

### Tests

All unit tier (`xarch where` gives each path the unit tier). Adapter tests use real SQLite files under `tmp_path`, as
`test_db_events.py` does. No test reads the environment, calls `.resolve()`, imports a private name, or asserts
time. Rows sharing a shape are one parametrized table, each row `pytest.param(..., id="<what it shows>")`.

#### T1. `tests/modules/runstore/domain/test_lease_row.py` (new)

1. `test_the_rows_are_frozen`, rows `lease-row`, `claim-row`, `control-row`, `lease-take`: assigning the first field
   raises `FrozenInstanceError` (added).
2. `test_rows_with_equal_fields_are_equal`: two `LeaseRow`s built from the same fields are equal and a `LeaseTake`
   holding them compares equal; changing `accepting` makes them unequal (added).

#### T2. `tests/modules/runstore/domain/test_errors.py` (tests added)

3. `test_the_lease_held_error_names_the_run_and_its_holder`: message as B2 for `LeaseRow(run_id="run-a", pid=7,
   host="h2", ...)`, `holder` is the row, a `RuntimeError` (added).
4. `test_the_claim_held_error_names_the_key_the_run_and_its_holder`: message, `key`, `holder`, a `RuntimeError`
   (added).
5. `test_the_lease_lost_error_names_who_holds_the_run_now`, rows `no-holder` (`"... no process holds it now"`) and
   `a-holder` (`"... pid 9 on h9 holds it now"`): message, `run_id`, `holder` (added).
6. `test_the_lease_lost_error_is_no_exception`: `issubclass(LeaseLostError, BaseException)` and not
   `issubclass(LeaseLostError, Exception)`; raised inside `try: ... except Exception:` it escapes (`pytest.raises`
   around the block) (added; `am:tests/test_store.py:4446`'s point, that file's map owns the row).

#### T3. `tests/modules/runstore/adapters/test_busy_retry.py` (one row added)

7. `test_run_lets_base_exceptions_through` gains the row `pytest.param(LeaseLostError("run-a", None),
   id="LeaseLostError")`; the test body is unchanged (`am:tests/store/test_db.py:1448`, closing `test_db.md`
   Finding 9).

#### T4. `tests/modules/runstore/adapters/test_db_leases.py` (new)

Helpers (test-local): `TS = "2026-10-07T12:00:00+00:00"`; `NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)`, `LATER =
NOW + timedelta(minutes=1)`; `RUN, OTHER, THIRD, FOURTH = "run-a", "run-b", "run-c", "run-d"`; `P, Q = 1, 2`;
`_client`, `_pair`, `_project`, `_projects` as in `test_db_events.py`; `_seed_lease(connection, run_id=RUN, *,
project_id=P, token="t1")`, `_seed_claim(connection, key, run_id, token, *, project_id=P)`,
`_seed_control(connection, seq, *, project_id=P, run_id=RUN, lease="t1", handled_at=None)` (raw SQL, as
`am:194-252`); `_claim_keys(connection)` and `_claim_rows(connection, key) -> list[tuple[int, str]]` (raw reads,
`am:255`, `:753`); `_take_in(leases, run_id, *, project_id, token, claims=(), is_live=lambda row: True)` (`am:731`).
Where `am` had `conns` (writer + observer), the test uses `_pair`: the writer's `DbLeases` runs inside one
`with writer.connect() as connection:` block, the observer's `DbLeases` sees only what `connection.commit()` made
visible. "Without committing" is: after the call, `connection.in_transaction` is true and the observer sees the old
state; after `connection.commit()`, it sees the new.

Reads:

8. `test_read_leases_lists_every_lease_row_in_run_id_order` (`am:205` moved): `[]` on an empty table; two seeded rows
   in `run_id` order; the first equals `read_lease(RUN)`.
9. `test_read_lease_of_a_run_with_no_lease_is_none` (added).
10. `test_held_claims_are_this_runs_claims_under_this_token_by_key` (added): seeded `k2`/`k1` under `t1`, `k3` under
    `t0`, `k4` of another run → `["k1", "k2"]`, each a `ClaimRow` with `claimed_at == NOW`.
11. `test_control_requests_return_every_request_by_seq_or_one_leases`, rows `every-lease` (`lease=None`: seqs 0-2,
    handled or not) and `one-lease` (`lease="t0"`: only its row) (added).

`take_lease`:

12. `test_take_lease_upserts_the_lease_and_every_claim_without_committing` (`am:259` reshaped): a seeded `t0` lease,
    `is_live` false, `claims` a one-shot generator of `k1`, `k2`; the returned `LeaseTake` equals
    `LeaseTake(lease=LeaseRow(RUN, "t1", 7, "h2", LATER, LATER, True), displaced=<the t0 row>)`; the observer sees the
    new lease and `held_claims(RUN, "t1")` keys `["k1", "k2"]` only after commit.
13. `test_take_lease_of_a_free_run_displaces_nothing_and_claims_nothing_by_default` (`am:298` moved).
14. `test_take_lease_refuses_a_live_lease_under_another_token_and_writes_nothing` (`am:312` reshaped): `LeaseHeldError`
    whose `holder.token == "t0"`; after the caller's rollback the `t0` lease stands and there are no claims.
15. `test_take_lease_retakes_its_own_live_token` (added): a live lease under `t1`, `take_lease(token="t1", is_live=
    lambda row: True)` succeeds, `displaced` is the old row, the new row carries the new `pid`, `host` and `now`.
16. `test_take_lease_refuses_a_key_another_live_run_holds_and_writes_nothing` (`am:336` reshaped): claims `["k0",
    "k1"]`, `k1` held by `OTHER` → `ClaimHeldError` with `key == "k1"`, `holder.run_id == OTHER`; no `RUN` lease;
    claim keys `["k1"]`.
17. `test_take_lease_refuses_a_project_with_no_row` (added; Calls flagged 2): `project_id=999` →
    `IntegrityError` matching `FOREIGN KEY constraint failed`.

`claim_conflicts`:

18. `test_claim_conflicts_only_looks_within_its_project` (`am:776` moved): the three assertions as rows or one tuple.
19. `test_claim_conflicts_skip_a_claim_whose_token_left_its_runs_lease_without_asking_is_live` (added): `OTHER`'s
    claim under `o0`, its lease under `o1`; a recording `is_live` (appends each row it is asked about, returns true)
    → `[]` and the recording is empty; with the lease missing altogether, the same.
20. `test_claim_conflicts_skip_a_dead_lease` (added): `is_live` false → `[]`; the claim row is unchanged
    (`claim_conflicts` writes nothing, `in_transaction` false after it).

Writes by token:

21. `test_release_claims_deletes_only_this_tokens_claims_without_committing` (`am:361` reshaped).
22. `test_beat_moves_only_the_matching_tokens_heartbeat_without_committing` (`am:375` reshaped).
23. `test_close_window_stops_accepting_without_committing` (`am:390` reshaped).
24. `test_release_lease_deletes_only_the_holders_row_without_committing` (`am:402` reshaped).
25. `test_set_lease_holder_renames_the_holder_without_committing` (`am:417` reshaped).
26. `test_a_write_outside_a_callers_block_leaves_no_row` (added): `take_lease` with no open block returns its
    `LeaseTake`, and a later `read_lease(RUN)` is `None`.

Controls:

27. `test_pending_controls_are_this_tokens_unhandled_requests_by_seq` (`am:431` reshaped): seeded as `am:433-437`
    → seqs `[0, 3]`, and `connection.in_transaction` is false after the read. `am`'s comparison with
    `Store.pending_controls` is left (Finding 4).
28. `test_mark_control_handled_marks_only_this_runs_request_without_committing` (`am:450` reshaped).
29. `test_mark_control_handled_reports_the_row_it_handled_and_only_once` (`am:464` moved): `handled` equals the full
    `ControlRow`; a second mark and an unknown `seq` give `None`; `handled_at` stays `LATER`.
30. `test_add_control_numbers_requests_without_committing` (`am:487` reshaped): first `seq` 0, the observer sees
    `[row]` only after commit.
31. `test_add_control_numbers_on_from_the_highest_seq_of_its_run` (added): seeded seqs 0 and 4 of `RUN`, seq 7 of
    `OTHER` → the next `RUN` request is 5, the next `OTHER` request is 8, a fresh run's is 0.
32. `test_add_control_refuses_an_unknown_command` (`am:502` reshaped): `IntegrityError` matching
    `CHECK constraint failed`; after rollback `control_requests(RUN) == []`.

Projects:

33. `test_the_same_claim_key_in_two_projects_does_not_clash` (`am:762` moved).
34. `test_a_claim_held_in_the_same_project_is_still_refused` (`am:794` moved).
35. `test_a_dead_claim_is_taken_over_within_its_project_only` (`am:811` moved).
36. `test_release_claims_leaves_the_other_projects_key` (`am:835` moved).
37. `test_take_lease_and_add_control_write_project_id` (`am:847` moved).

### The test map

#### `docs/project/engine-test-map/test_leases.md` (new, 28 rows)

Format as `test_events.md`: title ``# Test map: `am` `tests/store/test_leases.py` ``, a `Source:` line (`am` at
`74cc2a0`, `tests/store/test_leases.py`, card `67ce9cf4`), `## Findings`, `## Where each name went`, `## Tests`
(columns `am test | verdict | unlit test | note`) with aliases `D` = `tests/modules/runstore/domain/test_lease_row.py`,
`E` = `tests/modules/runstore/domain/test_errors.py`, `T` = `tests/modules/runstore/adapters/test_db_leases.py`, and
`## Added`. One row per `am` test function, `name:line`; the parametrized `:670` is one row.

| `am` tests | verdict | `unlit` test |
|---|---|---|
| `:205`, `:298`, `:464`, `:762`, `:776`, `:794`, `:811`, `:835`, `:847` | moved | `T` 8, 13, 29, 33, 18, 34, 35, 36, 37 |
| `:259`, `:312`, `:336`, `:361`, `:375`, `:390`, `:402`, `:417`, `:450`, `:487`, `:502` | reshaped | `T` 12, 14, 16, 21-25, 28, 30, 32 |
| `:431` | reshaped | `T` 27; the "like the Store" half is left (Finding 4) |
| `:70`, `:78`, `:118`, `:144`, `:172` | left | source scans of `am`'s package (leaf module, no re-export, stdlib-only imports, never commits, no caller through the package): `xarch check --strict` holds placement and imports, `unlit` has no `store` package; "never commits" is proved in part by the `in_transaction` and observer assertions of `T` 12, 21-25, 28, 30 and by `T` 26 |
| `:670` | left | `Store` methods call the leaf through the module (18 ids: `leases.*`, `checkpoints.*`, `outbox.*`): a spy on a module attribute, which this repository's rules forbid (a test asserting how a collaborator was called); `Store` is the card that brings over `store/writer.py` |
| `:710` | left | `Store`'s fence reads the lease through `store_leases.read_lease`: the same spy, and the fence is the writer card's |

Expected counts: Tests 28, Mapped 21, Left 7, Added 15 (`D` 1, 2; `E` 3-6; `T` 9, 10, 11, 15, 17, 19, 20, 26, 31).
The `LeaseLostError` row of `test_busy_retry.py` (T3) belongs to `test_db.md`'s row `:1448`, not to this map. The
implementer recounts from the finished table.

*Where each name went*: `LeaseRow`, `ClaimRow`, `ControlRow`, `LeaseTake` → `domain/lease_row.py`; the three errors
→ `domain/errors.py`; `_lease_from_row`, `_claim_from_row`, `_control_from_row` → private in `adapters/db_leases.py`;
the fourteen functions → `DbLeases` methods; `store_db.iso` → `unlit/kernel/logic/iso.py`'s `iso`; the `conns` fixture
→ `_pair`; `project_id` / `other_project_id` → `_projects`; `_seed_lease`, `_seed_claim`, `_seed_control`,
`_claim_keys`, `_take_in`, `_claim_rows` → test-local helpers of `T`; `_outside_imports`, `_transaction_control`,
`_hits`, `_DELEGATIONS`, `_no_setup`, `_take`, `_save_checkpoint`, `_READ_LEAVES`, `_run` → left with their tests.

Findings:

1. No production code uses `DbLeases` yet (in `am` its callers are `store/writer.py` and `control.py`, later cards);
   it has no port, and the card that first uses it adds one. None, by design.
2. `DbLeases` takes the `SqliteClient`, not a connection, because an adapter must import an `infra/` client; it works
   on the calling thread's connection and joins the caller's transaction, as `DbEvents` does. `am`'s readers were free
   functions so a second process could read without a `Store`; in `unlit` that process builds its own `DbLeases`.
   Alone, a write is rolled back (`T` 26). Flagged for the maintainer.
3. `SqliteClient` enforces `project_id REFERENCES projects(id)` on the three tables; `am` never did. A lease or control
   request naming no `projects` row is refused (`T` 17); `am` stored it. No `am` caller does this. Flagged for the
   maintainer.
4. `am:431`'s check that `Store.pending_controls` returns what the leaf returns, `am:670`'s eighteen delegation ids and
   `am:710`'s fence read are not proved: `Store` is not brought over. The card that brings over `store/writer.py`
   (and, for the `checkpoints.*` and `outbox.*` ids, the writer card too, since the delegation lives in `Store`).
5. `LeaseLostError` is not raised by any `unlit` code yet; its raiser is the writer's fence. That it escapes
   `except Exception` and `BusyRetry.run` is proved (`E` 6, `test_busy_retry.py`). The writer card.
6. `is_live` stays an injected callable; `am`'s `control.lease_is_live` comes with the card that brings over
   `control.py`. None, by design.
7. Five source-scan tests are left; `xarch check --strict` holds what they held. None, by design.

#### `docs/project/engine-test-map/test_db.md`

- Finding 9 becomes: "Closed by card 03.2.2.3 (`67ce9cf4`): `R::test_run_lets_base_exceptions_through` has the
  `LeaseLostError` row."
- Finding 10: `iso`'s first production caller is `DbLeases` (card `67ce9cf4`); the others still come later.
- Row `test_run_with_retry_lets_lease_lost_and_other_base_exceptions_through:1448`: note becomes "every row,
  `LeaseLostError` included"; its counts in the table and in `README.md` are unchanged (the row was already
  `reshaped`).

#### `docs/project/engine-test-map/README.md`

- Milestone 2 table: add `| [test_leases.md](test_leases.md) | \`tests/store/test_leases.py\` | \`67ce9cf4\` | 28 | 21
  | 7 | <added> |` (the recounted numbers).
- Milestone 2 findings: item 18 becomes "Closed by card 03.2.2.3." with its link; item 19 notes `DbLeases` as `iso`'s
  first caller; a **test_leases.md** block with Findings 1-7, numbered on from 38, one line each with its link, in
  the style of the blocks above it.
- *Not yet brought over*, sources: drop `leases` from the milestone-2 `store/{...}.py` list; the sentence under the
  table adds `store/leases.py` in full.
- *Not yet brought over*, test files: drop `leases` from the milestone-2 `tests/store/test_{...}.py` list.

### Hand-off to the planner

Suggested tasks, each ending with all three gates green; run `uv run xarch where` on each new path first:

1. The rows (B1) with T1, and the errors (B2) with T2 and the `test_busy_retry.py` row T3.
2. `DbLeases` (B3) with T4.
3. The maps: `test_leases.md`, `test_db.md`, `README.md`.

Docstrings state contracts only; no `#` comments (so `am`'s `# a one-shot iterator`, `# not the holder` and
`# Review Focus 4.` comments in tests are dropped or become row ids); lines within 140 characters (`ruff`). After each
task run `xarch check --strict`: a file no test reaches is `weak`, and a method that only forwards is `weak` too, so
each `DbLeases` method runs its own SQL (`claim_conflicts` and `take_lease` call `read_lease`, which is not
forwarding: they do more). The `no-duplicates` guard may flag the three `UPDATE ... WHERE run_id = ? AND token = ?`
methods or the two `control_requests` branches: a private helper in `db_leases.py` is the fix, behaviour unchanged.
`domain/errors.py` imports `LeaseRow` from `domain/lease_row.py` (domain may import its own domain).

#### Review focus candidates

1. `take_lease` writes nothing when it refuses, and checks the lease before the claims (`T` 14, 16).
2. `claim_conflicts` never asks `is_live` about a claim whose token left its run's lease (`T` 19).
3. Re-taking a lease under its own live token succeeds and displaces the old row (`T` 15).
4. `add_control`'s `seq` is per run, 0 first, one past the highest (`T` 31).
5. `mark_control_handled`: the first `handled_at` stands; unknown `seq` is `None` (`T` 29).

### Out of scope

- `store/writer.py` (`Store`, its lease methods and fence, `adopt_lease`), `control.py` (`lease_is_live`, heartbeat,
  `pause`/`cancel` requesters), `store/checkpoints.py`, `store/outbox.py`, and any port or `bootstrap/` wiring of
  `DbLeases`: later cards of story S2 and beyond.
- Changing the three tables' DDL, `RunsDatabase`, `SqliteClient`, `DbEvents`, `DbProjects` or `BusyRetry`'s code.
- Handing `LeaseRow` or the errors out through `contract/` or `domain/published.py`: the card whose other module
  first names them.
- Any change to the profile, `tests/scenario/`, `tests/architecture/test_rules.py`, `pyproject.toml`, or the `am`
  checkout.

### Calls flagged for the maintainer

1. **The fourteen functions become `DbLeases`, a class over `SqliteClient`**, as `DbEvents` did (`parts.adapters.
   imports.must`, `parts.adapters.holds`). The caller's open connection inside its `connect()` block, never a commit.
2. **Foreign keys.** `SqliteClient` enforces `project_id REFERENCES projects(id)` on `run_leases`, `run_claims` and
   `run_controls`; `am` did not. Pinned by `T` 17; if the maintainer wants `am`'s behaviour, the writer card's
   connection decides it.
3. **`am`'s design tags** ("live control C1/C2", "multi-process X4/X5") are dropped from docstrings: they point into
   `am`'s documents, which `unlit` does not carry.

---

### Task 1: The rows and the lease errors

**Files:**
- Create: `unlit/modules/runstore/domain/lease_row.py`
- Modify: `unlit/modules/runstore/domain/errors.py:1` (import) and append after `CorruptJournalError` (end of file, l. 60)
- Create: `tests/modules/runstore/domain/test_lease_row.py`
- Modify: `tests/modules/runstore/domain/test_errors.py:1-9` (imports) and append at the end
- Modify: `tests/modules/runstore/adapters/test_busy_retry.py:11` (import) and `:253-256` (one row)

**Interfaces:**
- Consumes: nothing new.
- Produces (Task 2 and later cards rely on these exact names, fields and order):
  - `unlit.modules.runstore.domain.lease_row.LeaseRow(run_id: str, token: str, pid: int, host: str,
    acquired_at: datetime, heartbeat_at: datetime, accepting: bool)`
  - `unlit.modules.runstore.domain.lease_row.ClaimRow(key: str, run_id: str, token: str, claimed_at: datetime)`
  - `unlit.modules.runstore.domain.lease_row.ControlRow(run_id: str, seq: int, lease: str, command: str,
    requested_at: datetime, handled_at: datetime | None)`
  - `unlit.modules.runstore.domain.lease_row.LeaseTake(lease: LeaseRow, displaced: LeaseRow | None)`
  - `unlit.modules.runstore.domain.errors.LeaseHeldError(holder: LeaseRow)` (`RuntimeError`; `.holder`)
  - `unlit.modules.runstore.domain.errors.ClaimHeldError(key: str, holder: LeaseRow)` (`RuntimeError`; `.key`,
    `.holder`)
  - `unlit.modules.runstore.domain.errors.LeaseLostError(run_id: str, holder: LeaseRow | None)` (`BaseException`;
    `.run_id`, `.holder`)

- [ ] **Step 1: Check the placement**

Run: `uv run xarch where unlit/modules/runstore/domain/lease_row.py && uv run xarch where tests/modules/runstore/domain/test_lease_row.py`
Expected: `part: domain/ in module 'runstore'` and `kind: test, unit tier`.

- [ ] **Step 2: Write the failing row tests**

Create `tests/modules/runstore/domain/test_lease_row.py`:

```python
import dataclasses
from datetime import UTC, datetime

import pytest

from unlit.modules.runstore.domain.lease_row import ClaimRow, ControlRow, LeaseRow, LeaseTake

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

_LEASE = LeaseRow(run_id="run-a", token="t1", pid=7, host="h2", acquired_at=NOW, heartbeat_at=NOW, accepting=True)


@pytest.mark.parametrize("row", [
    pytest.param(_LEASE, id="lease-row"),
    pytest.param(ClaimRow(key="k1", run_id="run-a", token="t1", claimed_at=NOW), id="claim-row"),
    pytest.param(
        ControlRow(run_id="run-a", seq=0, lease="t1", command="pause", requested_at=NOW, handled_at=None),
        id="control-row",
    ),
    pytest.param(LeaseTake(lease=_LEASE, displaced=None), id="lease-take"),
])
def test_the_rows_are_frozen(row: object):
    first = dataclasses.fields(row)[0].name
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(row, first, None)


def test_rows_with_equal_fields_are_equal():
    first, second = dataclasses.replace(_LEASE), dataclasses.replace(_LEASE)
    closed = dataclasses.replace(second, accepting=False)
    takes = (LeaseTake(lease=first, displaced=None), LeaseTake(lease=second, displaced=None))
    assert (first is second, first == second, takes[0] == takes[1], first == closed) == (False, True, True, False)
```

- [ ] **Step 3: Write the failing error tests**

In `tests/modules/runstore/domain/test_errors.py`, replace the import block at the top (l. 1-9):

```python
from pathlib import Path

from unlit.modules.runstore.domain.errors import (
    CorruptJournalError,
    JournalError,
    MissingJournalError,
    StoreBusyError,
    StoreSchemaError,
)
```

with:

```python
import dataclasses
from datetime import UTC, datetime
from pathlib import Path

import pytest

from unlit.modules.runstore.domain.errors import (
    ClaimHeldError,
    CorruptJournalError,
    JournalError,
    LeaseHeldError,
    LeaseLostError,
    MissingJournalError,
    StoreBusyError,
    StoreSchemaError,
)
from unlit.modules.runstore.domain.lease_row import LeaseRow

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

_HOLDER = LeaseRow(run_id="run-a", token="t0", pid=7, host="h2", acquired_at=NOW, heartbeat_at=NOW, accepting=True)
```

Then append at the end of the file (after `test_the_journal_errors_are_runtime_errors`):

```python
def _swallowing(error: BaseException) -> None:
    try:
        raise error
    except Exception:
        return


def test_the_lease_held_error_names_the_run_and_its_holder():
    error = LeaseHeldError(_HOLDER)
    assert (str(error), error.holder, isinstance(error, RuntimeError)) == (
        "run 'run-a' is held by a live lease (pid 7 on h2)",
        _HOLDER,
        True,
    )


def test_the_claim_held_error_names_the_key_the_run_and_its_holder():
    error = ClaimHeldError("card:k", _HOLDER)
    assert (str(error), error.key, error.holder, isinstance(error, RuntimeError)) == (
        "'card:k' is claimed by run 'run-a', whose lease is live (pid 7 on h2)",
        "card:k",
        _HOLDER,
        True,
    )


@pytest.mark.parametrize("holder, who", [
    pytest.param(None, "no process holds it now", id="no-holder"),
    pytest.param(dataclasses.replace(_HOLDER, pid=9, host="h9"), "pid 9 on h9 holds it now", id="a-holder"),
])
def test_the_lease_lost_error_names_who_holds_the_run_now(holder: LeaseRow | None, who: str):
    error = LeaseLostError("run-a", holder)
    assert (str(error), error.run_id, error.holder) == (f"this process lost the lease of run 'run-a': {who}", "run-a", holder)


def test_the_lease_lost_error_is_no_exception():
    error = LeaseLostError("run-a", None)
    with pytest.raises(LeaseLostError) as caught:
        _swallowing(error)
    assert (issubclass(LeaseLostError, BaseException), issubclass(LeaseLostError, Exception), caught.value is error) == (
        True,
        False,
        True,
    )
```

- [ ] **Step 4: Add the `LeaseLostError` row to the retry test**

In `tests/modules/runstore/adapters/test_busy_retry.py`, change the import (l. 11):

```python
from unlit.modules.runstore.domain.errors import StoreBusyError, StoreSchemaError
```

to:

```python
from unlit.modules.runstore.domain.errors import LeaseLostError, StoreBusyError, StoreSchemaError
```

and give `test_run_lets_base_exceptions_through` its third row (the test body is unchanged):

```python
@pytest.mark.parametrize("error", [
    pytest.param(KeyboardInterrupt(), id="KeyboardInterrupt"),
    pytest.param(SystemExit(3), id="SystemExit"),
    pytest.param(LeaseLostError("run-a", None), id="LeaseLostError"),
])
def test_run_lets_base_exceptions_through(error: BaseException):
```

- [ ] **Step 5: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/domain/test_lease_row.py tests/modules/runstore/domain/test_errors.py tests/modules/runstore/adapters/test_busy_retry.py`
Expected: three collection errors, `ModuleNotFoundError: No module named 'unlit.modules.runstore.domain.lease_row'`
(test_lease_row.py, test_errors.py) and `ImportError: cannot import name 'LeaseLostError'` (test_busy_retry.py).

- [ ] **Step 6: Write the rows**

Create `unlit/modules/runstore/domain/lease_row.py`:

```python
from dataclasses import dataclass
from datetime import datetime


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


@dataclass(frozen=True)
class ControlRow:
    """One `unlit pause` / `unlit cancel` request: a row of `run_controls`.

    `lease` is the token the request was addressed to, so a row under an old lease never reaches a resumed run.
    """

    run_id: str
    seq: int
    lease: str
    command: str
    requested_at: datetime
    handled_at: datetime | None


@dataclass(frozen=True)
class LeaseTake:
    """What `DbLeases.take_lease` took, and the earlier lease row it replaced, if any."""

    lease: LeaseRow
    displaced: LeaseRow | None
```

- [ ] **Step 7: Write the errors**

In `unlit/modules/runstore/domain/errors.py`, after the first line `from pathlib import Path`, add a blank line and:

```python
from unlit.modules.runstore.domain.lease_row import LeaseRow
```

so the top of the file reads:

```python
from pathlib import Path

from unlit.modules.runstore.domain.lease_row import LeaseRow

RETRY_ATTEMPTS = 5
```

Then append at the end of the file, after `CorruptJournalError`:

```python
class LeaseHeldError(RuntimeError):
    """Another process holds this run's lease and it is live. `holder` is that lease row."""

    def __init__(self, holder: LeaseRow) -> None:
        super().__init__(f"run {holder.run_id!r} is held by a live lease (pid {holder.pid} on {holder.host})")
        self.holder = holder


class ClaimHeldError(RuntimeError):
    """The claim key `key` belongs to another run whose lease is live. `holder` is that run's lease row."""

    def __init__(self, key: str, holder: LeaseRow) -> None:
        super().__init__(
            f"{key!r} is claimed by run {holder.run_id!r}, whose lease is live (pid {holder.pid} on {holder.host})"
        )
        self.key = key
        self.holder = holder


class LeaseLostError(BaseException):
    """A bound store's lease was taken over or deleted: it must write nothing.

    A `BaseException`, not an `Exception`, so no `except Exception` can swallow it and carry on writing a run this
    process no longer owns. `holder` is the lease row now in place, or `None` if there is none.
    """

    def __init__(self, run_id: str, holder: LeaseRow | None) -> None:
        who = "no process holds it now" if holder is None else f"pid {holder.pid} on {holder.host} holds it now"
        super().__init__(f"this process lost the lease of run {run_id!r}: {who}")
        self.run_id = run_id
        self.holder = holder
```

- [ ] **Step 8: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/domain/test_lease_row.py tests/modules/runstore/domain/test_errors.py tests/modules/runstore/adapters/test_busy_retry.py`
Expected: all pass (5 in `test_lease_row.py`, 9 in `test_errors.py`, the `LeaseLostError` row among
`test_run_lets_base_exceptions_through`'s three).

- [ ] **Step 9: Run the gates**

Run: `timeout 300 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: every test passes, `All checks passed!`, `OK: no violations` with no `strict:` finding.

- [ ] **Step 10: Commit**

```bash
git add unlit/modules/runstore/domain/lease_row.py unlit/modules/runstore/domain/errors.py \
  tests/modules/runstore/domain/test_lease_row.py tests/modules/runstore/domain/test_errors.py \
  tests/modules/runstore/adapters/test_busy_retry.py
git commit -m "runstore: LeaseRow, ClaimRow, ControlRow, LeaseTake and the three lease errors (67ce9cf4)"
```

---

### Task 2: `DbLeases`, the lease, claim and control-request rows over `SqliteClient`

**Files:**
- Create: `unlit/modules/runstore/adapters/db_leases.py`
- Create: `tests/modules/runstore/adapters/test_db_leases.py`

**Interfaces:**
- Consumes (Task 1): `LeaseRow`, `ClaimRow`, `ControlRow`, `LeaseTake` from
  `unlit.modules.runstore.domain.lease_row`; `LeaseHeldError`, `ClaimHeldError` from
  `unlit.modules.runstore.domain.errors`. Existing: `SqliteClient`, `Migration` from `unlit.infra.sql.client`
  (`connect()` is a context manager yielding the thread's `sqlite3.Connection`; nested blocks share it; the outermost
  rolls back an open transaction on exit); `SCHEMA` from `unlit.modules.runstore.adapters.runs_database`; `iso(value:
  datetime | None) -> str | None` from `unlit.kernel.logic.iso`.
- Produces (later cards: the writer, `control.py`): `unlit.modules.runstore.adapters.db_leases.DbLeases(store:
  SqliteClient)` with
  - `read_lease(self, run_id: str) -> LeaseRow | None`
  - `read_leases(self) -> list[LeaseRow]`
  - `claim_conflicts(self, keys: Iterable[str], *, project_id: int, is_live: Callable[[LeaseRow], bool], run_id: str | None = None) -> list[tuple[str, LeaseRow]]`
  - `held_claims(self, run_id: str, token: str) -> list[ClaimRow]`
  - `control_requests(self, run_id: str, *, lease: str | None = None) -> list[ControlRow]`
  - `add_control(self, run_id: str, *, project_id: int, lease: str, command: str, requested_at: datetime) -> ControlRow`
  - `take_lease(self, run_id: str, *, project_id: int, token: str, pid: int, host: str, now: datetime, is_live: Callable[[LeaseRow], bool], claims: Iterable[str] = ()) -> LeaseTake`
  - `release_claims(self, run_id: str, token: str) -> None`
  - `beat(self, run_id: str, token: str, now: datetime) -> None`
  - `close_window(self, run_id: str, token: str) -> None`
  - `release_lease(self, run_id: str, token: str) -> None`
  - `set_lease_holder(self, run_id: str, token: str, *, pid: int, host: str) -> None`
  - `pending_controls(self, run_id: str, token: str) -> list[ControlRow]`
  - `mark_control_handled(self, run_id: str, seq: int, now: datetime) -> ControlRow | None`

How the tests read "without committing": the writer's `DbLeases` runs inside one `with writer.connect() as
connection:` block; a second `SqliteClient` on the same file (the observer, from `_pair`) sees only what
`connection.commit()` made visible. After the call, `connection.in_transaction` is true and the observer sees the old
state; after `connection.commit()`, it sees the new. Seed helpers commit, and `_projects` commits, so before the call
under test no transaction is open.

- [ ] **Step 1: Check the placement**

Run: `uv run xarch where unlit/modules/runstore/adapters/db_leases.py && uv run xarch where tests/modules/runstore/adapters/test_db_leases.py`
Expected: `part: adapters/ in module 'runstore'` and `kind: test, unit tier`.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/runstore/adapters/test_db_leases.py` (35 tests: the spec's 8-37 in its order, with Review Focus
1 after `T` 16, Review Focus 5 and 4 after `T` 17, Review Focus 3 after `T` 31 and Review Focus 2 after `T` 32):

```python
import sqlite3
from collections.abc import Callable, Iterable
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from unlit.infra.sql.client import Migration, SqliteClient
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.runs_database import SCHEMA
from unlit.modules.runstore.domain.errors import ClaimHeldError, LeaseHeldError
from unlit.modules.runstore.domain.lease_row import ClaimRow, ControlRow, LeaseRow, LeaseTake

TS = "2026-10-07T12:00:00+00:00"

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

LATER = NOW + timedelta(minutes=1)

RUN, OTHER, THIRD, FOURTH = "run-a", "run-b", "run-c", "run-d"

P, Q = 1, 2


class _Asked:
    def __init__(self) -> None:
        self.rows: list[LeaseRow] = []

    def __call__(self, row: LeaseRow) -> bool:
        self.rows.append(row)
        return True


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


def _seed_lease(connection: sqlite3.Connection, run_id: str = RUN, *, project_id: int = P, token: str = "t1") -> None:
    connection.execute(
        "INSERT INTO run_leases (project_id, run_id, token, pid, host, acquired_at, heartbeat_at, accepting)"
        " VALUES (?, ?, ?, 1, 'h', ?, ?, 1)",
        (project_id, run_id, token, TS, TS),
    )
    connection.commit()


def _seed_claim(connection: sqlite3.Connection, key: str, run_id: str, token: str, *, project_id: int = P) -> None:
    connection.execute(
        "INSERT INTO run_claims (project_id, key, run_id, token, claimed_at) VALUES (?, ?, ?, ?, ?)",
        (project_id, key, run_id, token, TS),
    )
    connection.commit()


def _seed_control(
    connection: sqlite3.Connection,
    seq: int,
    *,
    project_id: int = P,
    run_id: str = RUN,
    lease: str = "t1",
    handled_at: datetime | None = None,
) -> None:
    connection.execute(
        "INSERT INTO run_controls (project_id, run_id, seq, lease, command, requested_at, handled_at)"
        " VALUES (?, ?, ?, ?, 'pause', ?, ?)",
        (project_id, run_id, seq, lease, TS, None if handled_at is None else handled_at.isoformat()),
    )
    connection.commit()


def _claim_keys(connection: sqlite3.Connection) -> list[str]:
    return [row["key"] for row in connection.execute("SELECT key FROM run_claims ORDER BY key")]


def _claim_rows(connection: sqlite3.Connection, key: str) -> list[tuple[int, str]]:
    rows = connection.execute("SELECT project_id, run_id FROM run_claims WHERE key = ?", (key,))
    return sorted((row[0], row[1]) for row in rows)


def _project_ids(connection: sqlite3.Connection, table: str) -> list[int]:
    return [row[0] for row in connection.execute(f"SELECT project_id FROM {table}")]


def _take_in(
    leases: DbLeases,
    run_id: str,
    *,
    project_id: int,
    token: str,
    claims: Iterable[str] = (),
    is_live: Callable[[LeaseRow], bool] = lambda row: True,
) -> LeaseTake:
    return leases.take_lease(
        run_id, project_id=project_id, token=token, pid=1, host="h", now=NOW, is_live=is_live, claims=claims
    )


def _both_projects_claim(leases: DbLeases, connection: sqlite3.Connection) -> tuple[LeaseRow, LeaseRow]:
    mine = _take_in(leases, RUN, project_id=P, token="ta", claims=["card:k"]).lease
    theirs = _take_in(leases, OTHER, project_id=Q, token="tb", claims=["card:k"]).lease
    connection.commit()
    return mine, theirs


def test_read_leases_lists_every_lease_row_in_run_id_order(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        empty = leases.read_leases()
        _seed_lease(connection, OTHER, token="t2")
        _seed_lease(connection, RUN)
        found = leases.read_leases()
        first = leases.read_lease(RUN)
    assert (empty, [(lease.run_id, lease.token) for lease in found], found[0], first) == (
        [],
        [(RUN, "t1"), (OTHER, "t2")],
        LeaseRow(run_id=RUN, token="t1", pid=1, host="h", acquired_at=NOW, heartbeat_at=NOW, accepting=True),
        found[0],
    )


def test_read_lease_of_a_run_with_no_lease_is_none(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_lease(connection, OTHER)
        found = leases.read_lease(RUN)
    assert found is None


def test_held_claims_are_this_runs_claims_under_this_token_by_key(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_claim(connection, "k2", RUN, "t1")
        _seed_claim(connection, "k1", RUN, "t1")
        _seed_claim(connection, "k3", RUN, "t0")
        _seed_claim(connection, "k4", OTHER, "t1")
        held = leases.held_claims(RUN, "t1")
    assert held == [
        ClaimRow(key="k1", run_id=RUN, token="t1", claimed_at=NOW),
        ClaimRow(key="k2", run_id=RUN, token="t1", claimed_at=NOW),
    ]


@pytest.mark.parametrize("lease, expected", [
    pytest.param(None, [(0, "t1", None), (1, "t1", LATER), (2, "t0", None)], id="every-lease"),
    pytest.param("t0", [(2, "t0", None)], id="one-lease"),
])
def test_control_requests_return_every_request_by_seq_or_one_leases(
    tmp_path: Path, lease: str | None, expected: list[tuple[int, str, datetime | None]]
):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_control(connection, 1, handled_at=LATER)
        _seed_control(connection, 0)
        _seed_control(connection, 2, lease="t0")
        _seed_control(connection, 0, run_id=OTHER)
        rows = leases.control_requests(RUN, lease=lease)
    assert [(row.seq, row.lease, row.handled_at) for row in rows] == expected


def test_take_lease_upserts_the_lease_and_every_claim_without_committing(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    theirs = DbLeases(observer)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        _seed_lease(connection, token="t0")
        displaced = theirs.read_lease(RUN)
        taken = DbLeases(writer).take_lease(
            RUN,
            project_id=P,
            token="t1",
            pid=7,
            host="h2",
            now=LATER,
            is_live=lambda row: False,
            claims=(key for key in ("k1", "k2")),
        )
        open_after = connection.in_transaction
        before = (theirs.read_lease(RUN), _claim_keys(seen))
        connection.commit()
        after = (theirs.read_lease(RUN), [claim.key for claim in theirs.held_claims(RUN, "t1")])
    lease = LeaseRow(run_id=RUN, token="t1", pid=7, host="h2", acquired_at=LATER, heartbeat_at=LATER, accepting=True)
    assert (displaced.token, taken, open_after, before, after) == (
        "t0",
        LeaseTake(lease=lease, displaced=displaced),
        True,
        (displaced, []),
        (lease, ["k1", "k2"]),
    )


def test_take_lease_of_a_free_run_displaces_nothing_and_claims_nothing_by_default(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        taken = DbLeases(writer).take_lease(
            RUN, project_id=P, token="t1", pid=1, host="h", now=NOW, is_live=lambda row: True
        )
        connection.commit()
        found = (DbLeases(observer).read_lease(RUN), _claim_keys(seen))
    assert (taken.displaced, found) == (None, (taken.lease, []))


def test_take_lease_refuses_a_live_lease_under_another_token_and_writes_nothing(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        _seed_lease(connection, token="t0")
        with pytest.raises(LeaseHeldError) as raised:
            _take_in(DbLeases(writer), RUN, project_id=P, token="t1", claims=["k1"])
        open_after = connection.in_transaction
        connection.rollback()
        found = (DbLeases(observer).read_lease(RUN), _claim_keys(seen))
    assert (raised.value.holder.token, open_after, found[0].token, found[1]) == ("t0", False, "t0", [])


def test_take_lease_retakes_its_own_live_token(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_lease(connection, token="t1")
        taken = leases.take_lease(
            RUN, project_id=P, token="t1", pid=7, host="h2", now=LATER, is_live=lambda row: True
        )
        stored = leases.read_lease(RUN)
    old = LeaseRow(run_id=RUN, token="t1", pid=1, host="h", acquired_at=NOW, heartbeat_at=NOW, accepting=True)
    new = LeaseRow(run_id=RUN, token="t1", pid=7, host="h2", acquired_at=LATER, heartbeat_at=LATER, accepting=True)
    assert (taken, stored) == (LeaseTake(lease=new, displaced=old), new)


def test_take_lease_refuses_a_key_another_live_run_holds_and_writes_nothing(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        _seed_lease(connection, OTHER, token="o1")
        _seed_claim(connection, "k1", OTHER, "o1")
        with pytest.raises(ClaimHeldError) as raised:
            _take_in(DbLeases(writer), RUN, project_id=P, token="t1", claims=["k0", "k1"])
        open_after = connection.in_transaction
        connection.rollback()
        found = (DbLeases(observer).read_lease(RUN), _claim_keys(seen))
    assert (raised.value.key, raised.value.holder.run_id, open_after, found) == ("k1", OTHER, False, (None, ["k1"]))


def test_take_lease_checks_the_lease_before_the_claims(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_lease(connection, RUN, token="t0")
        _seed_lease(connection, OTHER, token="o1")
        _seed_claim(connection, "k1", OTHER, "o1")
        with pytest.raises(LeaseHeldError) as raised:
            _take_in(leases, RUN, project_id=P, token="t1", claims=["k1"])
    assert (raised.value.holder.run_id, raised.value.holder.token) == (RUN, "t0")


def test_take_lease_refuses_a_project_with_no_row(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY constraint failed"):
            _take_in(leases, RUN, project_id=999, token="t1")


def test_take_lease_with_a_repeated_claim_key_stores_it_once(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _take_in(leases, RUN, project_id=P, token="t1", claims=["k1", "k1"])
        held = leases.held_claims(RUN, "t1")
    assert held == [ClaimRow(key="k1", run_id=RUN, token="t1", claimed_at=NOW)]


def test_retaking_a_runs_lease_moves_only_the_claims_it_names_to_the_new_token(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_lease(connection, token="t0")
        _seed_claim(connection, "k1", RUN, "t0")
        _seed_claim(connection, "k2", RUN, "t0")
        _take_in(leases, RUN, project_id=P, token="t1", claims=["k1"], is_live=lambda row: False)
        found = [[claim.key for claim in leases.held_claims(RUN, token)] for token in ("t1", "t0")]
    assert found == [["k1"], ["k2"]]


def test_claim_conflicts_only_looks_within_its_project(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        mine, theirs = _both_projects_claim(leases, connection)
        found = [
            leases.claim_conflicts(["card:k"], project_id=project_id, is_live=lambda row: True, run_id=run_id)
            for project_id, run_id in ((Q, FOURTH), (Q, OTHER), (P, THIRD))
        ]
    assert found == [[("card:k", theirs)], [], [("card:k", mine)]]


def test_claim_conflicts_skip_a_claim_whose_token_left_its_runs_lease_without_asking_is_live(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    asked = _Asked()
    with store.connect() as connection:
        _projects(connection)
        _seed_lease(connection, OTHER, token="o1")
        _seed_claim(connection, "k1", OTHER, "o0")
        _seed_claim(connection, "k2", THIRD, "c0")
        _seed_claim(connection, "k3", OTHER, "o1")
        skipped = leases.claim_conflicts(["k1", "k2"], project_id=P, is_live=asked, run_id=RUN)
        unasked = list(asked.rows)
        held = leases.claim_conflicts(["k3"], project_id=P, is_live=asked, run_id=RUN)
    holder = leases.read_lease(OTHER)
    assert (skipped, unasked, held, asked.rows) == ([], [], [("k3", holder)], [holder])


def test_claim_conflicts_skip_a_dead_lease(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_lease(connection, OTHER, token="o1")
        _seed_claim(connection, "k1", OTHER, "o1")
        found = leases.claim_conflicts(["k1"], project_id=P, is_live=lambda row: False, run_id=RUN)
        open_after = connection.in_transaction
        rows = _claim_rows(connection, "k1")
    assert (found, open_after, rows) == ([], False, [(P, OTHER)])


def test_release_claims_deletes_only_this_tokens_claims_without_committing(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        _seed_claim(connection, "k1", RUN, "t1")
        _seed_claim(connection, "k2", RUN, "t0")
        _seed_claim(connection, "k3", OTHER, "t1")
        DbLeases(writer).release_claims(RUN, "t1")
        open_after = connection.in_transaction
        before = _claim_keys(seen)
        connection.commit()
        after = _claim_keys(seen)
    assert (open_after, before, after) == (True, ["k1", "k2", "k3"], ["k2", "k3"])


def test_beat_moves_only_the_matching_tokens_heartbeat_without_committing(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    ours, theirs = DbLeases(writer), DbLeases(observer)
    with writer.connect() as connection:
        _projects(connection)
        _seed_lease(connection, RUN, token="t1")
        _seed_lease(connection, OTHER, token="t1")
        ours.beat(RUN, "t1", LATER)
        ours.beat(RUN, "t9", LATER + timedelta(minutes=5))
        open_after = connection.in_transaction
        before = theirs.read_lease(RUN).heartbeat_at
        connection.commit()
        after = (theirs.read_lease(RUN).heartbeat_at, theirs.read_lease(OTHER).heartbeat_at)
    assert (open_after, before, after) == (True, NOW, (LATER, NOW))


def test_close_window_stops_accepting_without_committing(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    theirs = DbLeases(observer)
    with writer.connect() as connection:
        _projects(connection)
        _seed_lease(connection)
        DbLeases(writer).close_window(RUN, "t1")
        open_after = connection.in_transaction
        before = theirs.read_lease(RUN).accepting
        connection.commit()
        after = theirs.read_lease(RUN).accepting
    assert (open_after, before, after) == (True, True, False)


def test_release_lease_deletes_only_the_holders_row_without_committing(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    ours, theirs = DbLeases(writer), DbLeases(observer)
    with writer.connect() as connection:
        _projects(connection)
        _seed_lease(connection, RUN, token="t1")
        _seed_lease(connection, OTHER, token="o1")
        ours.release_lease(RUN, "t1")
        ours.release_lease(OTHER, "t9")
        open_after = connection.in_transaction
        before = theirs.read_lease(RUN) is not None
        connection.commit()
        after = (theirs.read_lease(RUN), theirs.read_lease(OTHER) is not None)
    assert (open_after, before, after) == (True, True, (None, True))


def test_set_lease_holder_renames_the_holder_without_committing(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    theirs = DbLeases(observer)
    with writer.connect() as connection:
        _projects(connection)
        _seed_lease(connection)
        DbLeases(writer).set_lease_holder(RUN, "t1", pid=9, host="h9")
        open_after = connection.in_transaction
        before = theirs.read_lease(RUN)
        connection.commit()
        after = theirs.read_lease(RUN)
    assert (open_after, (before.pid, before.host), (after.pid, after.host)) == (True, (1, "h"), (9, "h9"))


def test_a_write_outside_a_callers_block_leaves_no_row(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
    taken = _take_in(leases, RUN, project_id=P, token="t1")
    assert (taken.lease.token, leases.read_lease(RUN)) == ("t1", None)


def test_pending_controls_are_this_tokens_unhandled_requests_by_seq(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_control(connection, 0)
        _seed_control(connection, 1, handled_at=NOW)
        _seed_control(connection, 2, lease="t0")
        _seed_control(connection, 3)
        _seed_control(connection, 0, run_id=OTHER)
        rows = leases.pending_controls(RUN, "t1")
        open_after = connection.in_transaction
    assert ([row.seq for row in rows], rows[0], open_after) == (
        [0, 3],
        ControlRow(run_id=RUN, seq=0, lease="t1", command="pause", requested_at=NOW, handled_at=None),
        False,
    )


def test_mark_control_handled_marks_only_this_runs_request_without_committing(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    theirs = DbLeases(observer)
    with writer.connect() as connection:
        _projects(connection)
        _seed_control(connection, 0)
        _seed_control(connection, 0, run_id=OTHER)
        DbLeases(writer).mark_control_handled(RUN, 0, LATER)
        open_after = connection.in_transaction
        before = theirs.control_requests(RUN)[0].handled_at
        connection.commit()
        after = (theirs.control_requests(RUN)[0].handled_at, theirs.control_requests(OTHER)[0].handled_at)
    assert (open_after, before, after) == (True, None, (LATER, None))


def test_mark_control_handled_reports_the_row_it_handled_and_only_once(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_control(connection, 0)
        handled = leases.mark_control_handled(RUN, 0, LATER)
        again = leases.mark_control_handled(RUN, 0, LATER + timedelta(minutes=1))
        unknown = leases.mark_control_handled(RUN, 5, LATER)
        connection.commit()
        stamps = [row.handled_at for row in leases.control_requests(RUN)]
    assert (handled, again, unknown, stamps) == (
        ControlRow(run_id=RUN, seq=0, lease="t1", command="pause", requested_at=NOW, handled_at=LATER),
        None,
        None,
        [LATER],
    )


def test_add_control_numbers_requests_without_committing(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    theirs = DbLeases(observer)
    with writer.connect() as connection:
        _projects(connection)
        row = DbLeases(writer).add_control(RUN, project_id=P, lease="t1", command="pause", requested_at=NOW)
        open_after = connection.in_transaction
        before = theirs.control_requests(RUN)
        connection.commit()
        after = theirs.control_requests(RUN)
    assert (row, open_after, before, after) == (
        ControlRow(run_id=RUN, seq=0, lease="t1", command="pause", requested_at=NOW, handled_at=None),
        True,
        [],
        [row],
    )


def test_add_control_numbers_on_from_the_highest_seq_of_its_run(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_control(connection, 0)
        _seed_control(connection, 4)
        _seed_control(connection, 7, run_id=OTHER)
        seqs = [
            leases.add_control(run_id, project_id=P, lease="t1", command="cancel", requested_at=LATER).seq
            for run_id in (RUN, OTHER, THIRD)
        ]
    assert seqs == [5, 8, 0]


def test_a_rolled_back_control_request_frees_its_seq(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        first = leases.add_control(RUN, project_id=P, lease="t1", command="pause", requested_at=NOW)
        connection.commit()
        leases.add_control(RUN, project_id=P, lease="t1", command="cancel", requested_at=NOW)
        connection.rollback()
        retried = leases.add_control(RUN, project_id=P, lease="t1", command="cancel", requested_at=LATER)
        connection.commit()
        stored = [(row.seq, row.command) for row in leases.control_requests(RUN)]
    assert (first.seq, retried.seq, stored) == (0, 1, [(0, "pause"), (1, "cancel")])


def test_add_control_refuses_an_unknown_command(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
            leases.add_control(RUN, project_id=P, lease="t1", command="explode", requested_at=NOW)
        connection.rollback()
        found = leases.control_requests(RUN)
    assert found == []


def test_add_control_refuses_a_project_with_no_row(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY constraint failed"):
            leases.add_control(RUN, project_id=999, lease="t1", command="pause", requested_at=NOW)


def test_the_same_claim_key_in_two_projects_does_not_clash(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        _both_projects_claim(DbLeases(writer), connection)
        rows = _claim_rows(seen, "card:k")
    assert rows == [(P, RUN), (Q, OTHER)]


def test_a_claim_held_in_the_same_project_is_still_refused(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    leases = DbLeases(writer)
    with writer.connect() as connection:
        _projects(connection)
        _both_projects_claim(leases, connection)
        with pytest.raises(ClaimHeldError) as raised:
            _take_in(leases, THIRD, project_id=P, token="tc", claims=["card:k"])
        connection.rollback()
        third = DbLeases(observer).read_lease(THIRD)
    assert (raised.value.key, raised.value.holder.run_id, third) == ("card:k", RUN, None)


def test_a_dead_claim_is_taken_over_within_its_project_only(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    leases = DbLeases(writer)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        _both_projects_claim(leases, connection)
        _take_in(leases, THIRD, project_id=P, token="tc", claims=["card:k"], is_live=lambda row: False)
        connection.commit()
        rows = _claim_rows(seen, "card:k")
    assert rows == [(P, THIRD), (Q, OTHER)]


def test_release_claims_leaves_the_other_projects_key(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    leases = DbLeases(writer)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        _both_projects_claim(leases, connection)
        leases.release_claims(RUN, "ta")
        connection.commit()
        rows = _claim_rows(seen, "card:k")
    assert rows == [(Q, OTHER)]


def test_take_lease_and_add_control_write_project_id(tmp_path: Path):
    writer, observer = _pair(tmp_path)
    leases = DbLeases(writer)
    with writer.connect() as connection, observer.connect() as seen:
        _projects(connection)
        _take_in(leases, RUN, project_id=Q, token="t1", claims=["k1", "k2"])
        leases.add_control(RUN, project_id=Q, lease="t1", command="pause", requested_at=NOW)
        connection.commit()
        ids = [_project_ids(seen, table) for table in ("run_leases", "run_claims", "run_controls")]
    assert ids == [[Q], [Q, Q], [Q]]
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/adapters/test_db_leases.py`
Expected: a collection error, `ModuleNotFoundError: No module named 'unlit.modules.runstore.adapters.db_leases'`.

- [ ] **Step 4: Write `DbLeases`**

Create `unlit/modules/runstore/adapters/db_leases.py`. Notes: `take_lease` reads `claims` into a list before any SQL
(a one-shot iterator is read once), and calls `self.read_lease` and `self.claim_conflicts` inside its own `connect()`
block, so they join its connection; `claim_conflicts` checks the claim's token against the lease *before* calling
`is_live` (the `or` short-circuits); `mark_control_handled` returns `None` without writing when the row is missing or
already handled.

```python
import sqlite3
from collections.abc import Callable, Iterable
from dataclasses import replace
from datetime import datetime

from unlit.infra.sql.client import SqliteClient
from unlit.kernel.logic.iso import iso
from unlit.modules.runstore.domain.errors import ClaimHeldError, LeaseHeldError
from unlit.modules.runstore.domain.lease_row import ClaimRow, ControlRow, LeaseRow, LeaseTake


class DbLeases:
    """The `run_leases`, `run_claims` and `run_controls` rows of the run database: who holds a run, the keys its lease
    owns, and the control requests addressed to it.

    Every method works on the calling thread's connection, so inside a caller's `connect()` block it joins that
    transaction; none commits, rolls back or begins one. Called outside a caller's block, a write is rolled back when the
    block the call opens ends. A second process (`unlit pause`, `unlit status`) reads these rows through its own
    `DbLeases`.
    """

    def __init__(self, store: SqliteClient) -> None:
        self._store = store

    def read_lease(self, run_id: str) -> LeaseRow | None:
        """The lease row of `run_id`, or `None` if no process holds one. Read-only."""
        with self._store.connect() as connection:
            row = connection.execute("SELECT * FROM run_leases WHERE run_id = ?", (run_id,)).fetchone()
        return None if row is None else _lease_from_row(row)

    def read_leases(self) -> list[LeaseRow]:
        """Every `run_leases` row, in `run_id` order. Read-only."""
        with self._store.connect() as connection:
            rows = connection.execute("SELECT * FROM run_leases ORDER BY run_id").fetchall()
        return [_lease_from_row(row) for row in rows]

    def claim_conflicts(
        self,
        keys: Iterable[str],
        *,
        project_id: int,
        is_live: Callable[[LeaseRow], bool],
        run_id: str | None = None,
    ) -> list[tuple[str, LeaseRow]]:
        """The keys of `keys`, in order, that another run's live lease holds in `project_id`, each with that lease.

        Read-only. A key conflicts when its `run_claims` row in `project_id` names a run other than `run_id`, that run's
        `run_leases` row still carries the claim's token, and `is_live` says that lease row is live. A claim on the same
        key in another project is never a conflict. `is_live` is asked only about a claim whose token still matches its
        run's lease.
        """
        conflicts: list[tuple[str, LeaseRow]] = []
        with self._store.connect() as connection:
            for key in keys:
                claim = connection.execute(
                    "SELECT run_id, token FROM run_claims WHERE project_id = ? AND key = ?", (project_id, key)
                ).fetchone()
                if claim is None or claim["run_id"] == run_id:
                    continue
                lease = self.read_lease(claim["run_id"])
                if lease is None or lease.token != claim["token"] or not is_live(lease):
                    continue
                conflicts.append((key, lease))
        return conflicts

    def held_claims(self, run_id: str, token: str) -> list[ClaimRow]:
        """Every claim `run_id` holds under `token`, in key order. Read-only."""
        with self._store.connect() as connection:
            rows = connection.execute(
                "SELECT * FROM run_claims WHERE run_id = ? AND token = ? ORDER BY key", (run_id, token)
            ).fetchall()
        return [_claim_from_row(row) for row in rows]

    def control_requests(self, run_id: str, *, lease: str | None = None) -> list[ControlRow]:
        """Every control request of `run_id` in `seq` order, handled or not.

        With `lease=None` every lease's rows are returned; otherwise only the rows addressed to that token. Read-only.
        """
        with self._store.connect() as connection:
            if lease is None:
                rows = connection.execute("SELECT * FROM run_controls WHERE run_id = ? ORDER BY seq", (run_id,)).fetchall()
            else:
                rows = connection.execute(
                    "SELECT * FROM run_controls WHERE run_id = ? AND lease = ? ORDER BY seq", (run_id, lease)
                ).fetchall()
        return [_control_from_row(row) for row in rows]

    def add_control(
        self, run_id: str, *, project_id: int, lease: str, command: str, requested_at: datetime
    ) -> ControlRow:
        """Insert the next control request of `run_id`, addressed to `lease`, and return it.

        `seq` is 0 for the run's first request and one past the run's highest after that, read on the same connection;
        the row carries `project_id` and no `handled_at`. Does not commit: run it inside the caller's write transaction
        (`immediate`) so the read and the insert are one locked write. An unknown `command` is refused by the table's
        `CHECK` as `sqlite3.IntegrityError`; that is the only guard.
        """
        with self._store.connect() as connection:
            highest = connection.execute("SELECT MAX(seq) FROM run_controls WHERE run_id = ?", (run_id,)).fetchone()[0]
            seq = 0 if highest is None else highest + 1
            connection.execute(
                "INSERT INTO run_controls (project_id, run_id, seq, lease, command, requested_at, handled_at)"
                " VALUES (?, ?, ?, ?, ?, ?, NULL)",
                (project_id, run_id, seq, lease, command, iso(requested_at)),
            )
        return ControlRow(run_id=run_id, seq=seq, lease=lease, command=command, requested_at=requested_at, handled_at=None)

    def take_lease(
        self,
        run_id: str,
        *,
        project_id: int,
        token: str,
        pid: int,
        host: str,
        now: datetime,
        is_live: Callable[[LeaseRow], bool],
        claims: Iterable[str] = (),
    ) -> LeaseTake:
        """Take `run_id`'s lease under `token`, with every key of `claims` in `project_id`.

        Does not commit: run it inside the caller's write transaction (`immediate`) so the checks and the upserts are one
        locked write. `claims` is read once. A live lease under another token raises `LeaseHeldError`; otherwise the
        lease row read first, whatever its token, or `None`, is the `displaced` one. Then the first key another run of
        `project_id` holds under a live lease raises `ClaimHeldError`. Only then are the lease (window open, acquired
        and beating at `now`) and every claim upserted, each row carrying `project_id`; a claim is keyed
        `(project_id, key)`, so the same key in another project is untouched. A refusal writes nothing.
        """
        keys = list(claims)
        with self._store.connect() as connection:
            current = self.read_lease(run_id)
            if current is not None and current.token != token and is_live(current):
                raise LeaseHeldError(current)
            conflicts = self.claim_conflicts(keys, project_id=project_id, is_live=is_live, run_id=run_id)
            if conflicts:
                key, holder = conflicts[0]
                raise ClaimHeldError(key, holder)
            connection.execute(
                "INSERT INTO run_leases (project_id, run_id, token, pid, host, acquired_at, heartbeat_at, accepting)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, 1) ON CONFLICT(run_id) DO UPDATE SET token=excluded.token,"
                " pid=excluded.pid, host=excluded.host, acquired_at=excluded.acquired_at,"
                " heartbeat_at=excluded.heartbeat_at, accepting=1",
                (project_id, run_id, token, pid, host, iso(now), iso(now)),
            )
            for key in keys:
                connection.execute(
                    "INSERT INTO run_claims (project_id, key, run_id, token, claimed_at) VALUES (?, ?, ?, ?, ?)"
                    " ON CONFLICT(project_id, key) DO UPDATE SET run_id=excluded.run_id, token=excluded.token,"
                    " claimed_at=excluded.claimed_at",
                    (project_id, key, run_id, token, iso(now)),
                )
        lease = LeaseRow(
            run_id=run_id, token=token, pid=pid, host=host, acquired_at=now, heartbeat_at=now, accepting=True
        )
        return LeaseTake(lease=lease, displaced=current)

    def release_claims(self, run_id: str, token: str) -> None:
        """Delete `run_id`'s claims held under `token`, in every project; any other row is untouched."""
        with self._store.connect() as connection:
            connection.execute("DELETE FROM run_claims WHERE run_id = ? AND token = ?", (run_id, token))

    def beat(self, run_id: str, token: str, now: datetime) -> None:
        """Move the heartbeat of `run_id`'s lease to `now`, if `token` still holds it; otherwise nothing changes."""
        with self._store.connect() as connection:
            connection.execute(
                "UPDATE run_leases SET heartbeat_at = ? WHERE run_id = ? AND token = ?", (iso(now), run_id, token)
            )

    def close_window(self, run_id: str, token: str) -> None:
        """Stop `run_id`'s lease under `token` accepting control requests (`accepting = 0`); otherwise nothing changes."""
        with self._store.connect() as connection:
            connection.execute("UPDATE run_leases SET accepting = 0 WHERE run_id = ? AND token = ?", (run_id, token))

    def release_lease(self, run_id: str, token: str) -> None:
        """Delete `run_id`'s lease, if `token` still holds it; otherwise nothing changes."""
        with self._store.connect() as connection:
            connection.execute("DELETE FROM run_leases WHERE run_id = ? AND token = ?", (run_id, token))

    def set_lease_holder(self, run_id: str, token: str, *, pid: int, host: str) -> None:
        """Name `pid` on `host` as `run_id`'s lease holder, if `token` still holds it; otherwise nothing changes."""
        with self._store.connect() as connection:
            connection.execute(
                "UPDATE run_leases SET pid = ?, host = ? WHERE run_id = ? AND token = ?", (pid, host, run_id, token)
            )

    def pending_controls(self, run_id: str, token: str) -> list[ControlRow]:
        """`run_id`'s unhandled requests addressed to `token`, in `seq` order. Read-only."""
        with self._store.connect() as connection:
            rows = connection.execute(
                "SELECT * FROM run_controls WHERE run_id = ? AND lease = ? AND handled_at IS NULL ORDER BY seq",
                (run_id, token),
            ).fetchall()
        return [_control_from_row(row) for row in rows]

    def mark_control_handled(self, run_id: str, seq: int, now: datetime) -> ControlRow | None:
        """Record that `run_id`'s pending request `seq` was applied at `now`, and return the row as it now stands.

        An unknown `seq`, or one already handled, is left exactly as it is and gives `None`: the first handling's
        `handled_at` stands.
        """
        with self._store.connect() as connection:
            row = connection.execute("SELECT * FROM run_controls WHERE run_id = ? AND seq = ?", (run_id, seq)).fetchone()
            if row is None or row["handled_at"] is not None:
                return None
            connection.execute(
                "UPDATE run_controls SET handled_at = ? WHERE run_id = ? AND seq = ?", (iso(now), run_id, seq)
            )
        return replace(_control_from_row(row), handled_at=now)


def _lease_from_row(row: sqlite3.Row) -> LeaseRow:
    return LeaseRow(
        run_id=row["run_id"],
        token=row["token"],
        pid=row["pid"],
        host=row["host"],
        acquired_at=datetime.fromisoformat(row["acquired_at"]),
        heartbeat_at=datetime.fromisoformat(row["heartbeat_at"]),
        accepting=bool(row["accepting"]),
    )


def _claim_from_row(row: sqlite3.Row) -> ClaimRow:
    return ClaimRow(
        key=row["key"], run_id=row["run_id"], token=row["token"], claimed_at=datetime.fromisoformat(row["claimed_at"])
    )


def _control_from_row(row: sqlite3.Row) -> ControlRow:
    handled = row["handled_at"]
    return ControlRow(
        run_id=row["run_id"],
        seq=row["seq"],
        lease=row["lease"],
        command=row["command"],
        requested_at=datetime.fromisoformat(row["requested_at"]),
        handled_at=None if handled is None else datetime.fromisoformat(handled),
    )
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/adapters/test_db_leases.py`
Expected: 36 passed (35 tests, `test_control_requests_return_every_request_by_seq_or_one_leases` has two rows).

- [ ] **Step 6: Run the gates**

Run: `timeout 300 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: every test passes, `All checks passed!`, `OK: no violations` with no `strict:` finding. If `no-duplicates`
names two `DbLeases` methods, move the shared statements into a private function of `db_leases.py`, behaviour
unchanged (it did not fire while planning: every write method is two statements, under the guard's four).

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runstore/adapters/db_leases.py tests/modules/runstore/adapters/test_db_leases.py
git commit -m "runstore: DbLeases, the lease, claim and control-request rows over SqliteClient (67ce9cf4)"
```

---

### Task 3: The test maps

**Files:**
- Create: `docs/project/engine-test-map/test_leases.md`
- Modify: `docs/project/engine-test-map/test_db.md:29-34` (Findings 9 and 10) and `:132` (row `:1448`)
- Modify: `docs/project/engine-test-map/README.md:229` (after the `test_events.md` row), `:273-276` (items 18, 19),
  after `:325` (a new block), `:337`, `:348-350`, `:357`

**Interfaces:**
- Consumes: the test names of Tasks 1 and 2, exactly as written there.
- Produces: nothing code relies on.

- [ ] **Step 1: Recount the tests**

Run: `uv run pytest --collect-only -q tests/modules/runstore/adapters/test_db_leases.py tests/modules/runstore/domain/test_lease_row.py | tail -1`
Expected: `41 tests collected` (36 in `T`, 5 in `D`). Check that every `T::` and `D::` name in the map below exists:

Run: `grep -c "^def test_" tests/modules/runstore/adapters/test_db_leases.py tests/modules/runstore/domain/test_lease_row.py`
Expected: `...test_db_leases.py:35` and `...test_lease_row.py:2`.

- [ ] **Step 2: Write `test_leases.md`**

Create `docs/project/engine-test-map/test_leases.md`:

````markdown
# Test map: `am` `tests/store/test_leases.py`

Source: `am` at `74cc2a0`, `tests/store/test_leases.py`. Card `67ce9cf4`.

## Findings

1. No production code uses `DbLeases` yet: in `am` its callers are `store/writer.py` and `control.py`, which come with
   later cards. It has no port; the card that first uses it adds one. None, by design.
2. `DbLeases` takes the `SqliteClient`, not a connection, because an adapter must import an `infra/` client
   (`parts.adapters.imports.must`). It works on the calling thread's connection and joins the caller's transaction, as
   `DbEvents` does. `am`'s readers were free functions so a second process could read without a `Store`; in `unlit`
   that process builds its own `DbLeases`. Alone, a write is rolled back when the block it opens ends
   (`T::test_a_write_outside_a_callers_block_leaves_no_row`). Flagged for the maintainer.
3. `SqliteClient` enforces `project_id REFERENCES projects(id)` on `run_leases`, `run_claims` and `run_controls`; `am`
   never did. A lease or a control request naming no `projects` row is refused
   (`T::test_take_lease_refuses_a_project_with_no_row`, `T::test_add_control_refuses_a_project_with_no_row`); `am`
   stored it. No `am` caller does this. Flagged for the maintainer.
4. `am:431`'s check that `Store.pending_controls` returns what the leaf returns, `am:670`'s eighteen delegation ids and
   `am:710`'s fence read are not proved: `Store` is not brought over. The card that brings over `store/writer.py` (for
   the `checkpoints.*` and `outbox.*` ids too, since the delegation lives in `Store`).
5. `LeaseLostError` is not raised by any `unlit` code yet; its raiser is the writer's fence. That it escapes
   `except Exception` and `BusyRetry.run` is proved (`E::test_the_lease_lost_error_is_no_exception`,
   `test_busy_retry.py::test_run_lets_base_exceptions_through[LeaseLostError]`). The card that brings over
   `store/writer.py`.
6. `is_live` stays an injected callable; `am`'s `control.lease_is_live` comes with the card that brings over
   `control.py`. None, by design.
7. Five source-scan tests are left; `xarch check --strict` holds what they held. None, by design.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `LeaseRow`, `ClaimRow`, `ControlRow`, `LeaseTake` | `unlit/modules/runstore/domain/lease_row.py` |
| `LeaseHeldError`, `ClaimHeldError`, `LeaseLostError` | `unlit/modules/runstore/domain/errors.py` |
| `_lease_from_row`, `_claim_from_row`, `_control_from_row` | private functions of `unlit/modules/runstore/adapters/db_leases.py` |
| `read_lease`, `read_leases`, `claim_conflicts`, `held_claims`, `control_requests`, `add_control`, `take_lease`, `release_claims`, `beat`, `close_window`, `release_lease`, `set_lease_holder`, `pending_controls`, `mark_control_handled` | methods of `DbLeases(store)` in `unlit/modules/runstore/adapters/db_leases.py` (Finding 2) |
| `store_db.iso` | `iso` in `unlit/kernel/logic/iso.py` |
| the `run_leases`, `run_claims`, `run_controls` DDL of `store/db.py` | `unlit/infra/sql/tables/run_leases.py`, `run_claims.py`, `run_controls.py` (card 03.2.1.2) |
| the `conns` fixture | two `SqliteClient`s on one file with `Migration(1, SCHEMA)` (`_client`, `_pair` in `T`) |
| the `project_id` / `other_project_id` fixtures | `_projects(connection)`: `/repo` and `/other-repo`, ids `P` and `Q` in `T` |
| `_seed_lease`, `_seed_claim`, `_seed_control`, `_claim_keys`, `_take_in`, `_claim_rows` | test-local helpers of `T` |
| `_outside_imports`, `_transaction_control`, `_hits`, `_DELEGATIONS`, `_no_setup`, `_take`, `_save_checkpoint`, `_READ_LEAVES`, `_run` | left with their tests |

## Tests

`D` is `tests/modules/runstore/domain/test_lease_row.py`, `E` is `tests/modules/runstore/domain/test_errors.py`, `T` is
`tests/modules/runstore/adapters/test_db_leases.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_leases_is_a_leaf_module_of_the_store_package:70` | left | | a source scan of `am`'s package; `unlit` has no `store` package, and `xarch check --strict` holds placement. Its `BaseException` half is `E::test_the_lease_lost_error_is_no_exception` (Finding 7) |
| `test_the_store_package_does_not_re_export_lease_names:78` | left | | a source scan of `am`'s package `__init__`; `unlit` has no `store` package (Finding 7) |
| `test_leases_imports_only_the_stdlib_and_store_db:118` | left | | a source scan; `xarch check --strict` holds each part's imports and libraries (Finding 7) |
| `test_leases_never_commits_or_opens_a_transaction:144` | left | | a source scan; that no method commits is proved in part by the `in_transaction` and observer assertions of `T`'s `..._without_committing` tests and by `T::test_a_write_outside_a_callers_block_leaves_no_row` (Finding 7) |
| `test_no_caller_reaches_a_lease_name_through_the_store_package:172` | left | | a source scan of `am`'s callers; `unlit` has no `store` package (Finding 7) |
| `test_read_leases_lists_every_lease_row_in_run_id_order:205` | moved | `T::test_read_leases_lists_every_lease_row_in_run_id_order` | the first row is also compared field by field |
| `test_take_lease_upserts_the_lease_and_every_claim_without_committing:259` | reshaped | `T::test_take_lease_upserts_the_lease_and_every_claim_without_committing` | the observer is a second `SqliteClient` on the file; the writer runs inside one `connect()` block |
| `test_take_lease_of_a_free_run_displaces_nothing_and_claims_nothing_by_default:298` | moved | `T::test_take_lease_of_a_free_run_displaces_nothing_and_claims_nothing_by_default` | |
| `test_take_lease_refuses_a_live_lease_under_another_token_and_writes_nothing:312` | reshaped | `T::test_take_lease_refuses_a_live_lease_under_another_token_and_writes_nothing` | also: no transaction is open after the refusal |
| `test_take_lease_refuses_a_key_another_live_run_holds_and_writes_nothing:336` | reshaped | `T::test_take_lease_refuses_a_key_another_live_run_holds_and_writes_nothing` | also: no transaction is open after the refusal |
| `test_release_claims_deletes_only_this_tokens_claims_without_committing:361` | reshaped | `T::test_release_claims_deletes_only_this_tokens_claims_without_committing` | |
| `test_beat_moves_only_the_matching_tokens_heartbeat_without_committing:375` | reshaped | `T::test_beat_moves_only_the_matching_tokens_heartbeat_without_committing` | |
| `test_close_window_stops_accepting_without_committing:390` | reshaped | `T::test_close_window_stops_accepting_without_committing` | |
| `test_release_lease_deletes_only_the_holders_row_without_committing:402` | reshaped | `T::test_release_lease_deletes_only_the_holders_row_without_committing` | |
| `test_set_lease_holder_renames_the_holder_without_committing:417` | reshaped | `T::test_set_lease_holder_renames_the_holder_without_committing` | |
| `test_pending_controls_reads_this_tokens_unhandled_requests_like_the_store:431` | reshaped | `T::test_pending_controls_are_this_tokens_unhandled_requests_by_seq` | the "like the Store" half is left (Finding 4) |
| `test_mark_control_handled_marks_only_this_runs_request_without_committing:450` | reshaped | `T::test_mark_control_handled_marks_only_this_runs_request_without_committing` | |
| `test_mark_control_handled_reports_the_row_it_handled_and_only_once:464` | moved | `T::test_mark_control_handled_reports_the_row_it_handled_and_only_once` | |
| `test_add_control_numbers_requests_without_committing:487` | reshaped | `T::test_add_control_numbers_requests_without_committing` | |
| `test_add_control_refuses_an_unknown_command:502` | reshaped | `T::test_add_control_refuses_an_unknown_command` | the message is matched: `CHECK constraint failed` |
| `test_store_methods_call_the_leaf_through_the_module:670` | left | | eighteen ids (`leases.*`, `checkpoints.*`, `outbox.*`): a spy on a module attribute, which this repository's rules forbid (a test asserting how a collaborator was called); `Store` is not brought over (Finding 4) |
| `test_fence_reads_the_lease_through_store_leases:710` | left | | the same spy; the fence is the writer card's (Finding 4) |
| `test_the_same_claim_key_in_two_projects_does_not_clash:762` | moved | `T::test_the_same_claim_key_in_two_projects_does_not_clash` | |
| `test_claim_conflicts_only_looks_within_its_project:776` | moved | `T::test_claim_conflicts_only_looks_within_its_project` | the three assertions as one list |
| `test_a_claim_held_in_the_same_project_is_still_refused:794` | moved | `T::test_a_claim_held_in_the_same_project_is_still_refused` | |
| `test_a_dead_claim_is_taken_over_within_its_project_only:811` | moved | `T::test_a_dead_claim_is_taken_over_within_its_project_only` | |
| `test_release_claims_leaves_the_other_projects_key:835` | moved | `T::test_release_claims_leaves_the_other_projects_key` | |
| `test_take_lease_and_add_control_write_project_id:847` | moved | `T::test_take_lease_and_add_control_write_project_id` | written under the second project, `Q`, so a default of 1 would fail |

## Added

- `D::test_the_rows_are_frozen`: assigning the first field of each of the four rows raises `FrozenInstanceError`.
- `D::test_rows_with_equal_fields_are_equal`: equal fields mean equal rows and equal `LeaseTake`s; `accepting` counts.
- `E::test_the_lease_held_error_names_the_run_and_its_holder`: `am`'s message, `holder`, a `RuntimeError`.
- `E::test_the_claim_held_error_names_the_key_the_run_and_its_holder`: `am`'s message, `key`, `holder`, a
  `RuntimeError`.
- `E::test_the_lease_lost_error_names_who_holds_the_run_now`: both messages, `run_id`, `holder`.
- `E::test_the_lease_lost_error_is_no_exception`: a `BaseException` that escapes `except Exception` (Finding 5).
- `T::test_read_lease_of_a_run_with_no_lease_is_none`.
- `T::test_held_claims_are_this_runs_claims_under_this_token_by_key`.
- `T::test_control_requests_return_every_request_by_seq_or_one_leases`: rows `every-lease`, `one-lease`.
- `T::test_take_lease_retakes_its_own_live_token`: the old row is `displaced`, the new one carries the new holder.
- `T::test_take_lease_checks_the_lease_before_the_claims`: a live foreign lease and a held key give `LeaseHeldError`.
- `T::test_take_lease_refuses_a_project_with_no_row`: Finding 3.
- `T::test_take_lease_with_a_repeated_claim_key_stores_it_once`.
- `T::test_retaking_a_runs_lease_moves_only_the_claims_it_names_to_the_new_token`.
- `T::test_claim_conflicts_skip_a_claim_whose_token_left_its_runs_lease_without_asking_is_live`.
- `T::test_claim_conflicts_skip_a_dead_lease`: read-only, the claim row unchanged.
- `T::test_a_write_outside_a_callers_block_leaves_no_row`: alone, a write is rolled back (Finding 2).
- `T::test_add_control_numbers_on_from_the_highest_seq_of_its_run`: `seq` is per run.
- `T::test_a_rolled_back_control_request_frees_its_seq`.
- `T::test_add_control_refuses_a_project_with_no_row`: Finding 3.
````

Check the counts from the finished table:

Run: `grep -c '^| \`test_' docs/project/engine-test-map/test_leases.md; grep -c '| moved |' docs/project/engine-test-map/test_leases.md; grep -c '| reshaped |' docs/project/engine-test-map/test_leases.md; grep -c '| left |' docs/project/engine-test-map/test_leases.md; grep -c '^- `' docs/project/engine-test-map/test_leases.md`
Expected: `28`, `9`, `12`, `7`, `20` (Tests 28, Mapped 9 + 12 = 21, Left 7, Added 20).

- [ ] **Step 3: Update `test_db.md`**

In `docs/project/engine-test-map/test_db.md`, replace Finding 9 (l. 29-31):

```markdown
9. The `LeaseLostError` row of `test_run_with_retry_lets_lease_lost_and_other_base_exceptions_through` is left:
   `LeaseLostError` is not brought over yet. `run` lets every non-busy exception through (R rows 12-13), so it would
   pass; the leases card (`store/leases.py`) adds that row.
```

with:

```markdown
9. Closed by card 03.2.2.3 (`67ce9cf4`): `R::test_run_lets_base_exceptions_through` has the `LeaseLostError` row.
```

Replace Finding 10 (l. 32-34 before the edit above, the paragraph starting `10. \`iso\` lives in`) with:

```markdown
10. `iso` lives in `kernel/logic/`. Its first production caller is `DbLeases` (card `67ce9cf4`); its other callers
    (`store/projects.py`, `store/checkpoints.py`, `store/writer.py`, the CLI's read side) come with later cards. None,
    by design.
```

Replace the row (l. 132):

```markdown
| `test_run_with_retry_lets_lease_lost_and_other_base_exceptions_through:1448` | reshaped | `R::test_run_lets_base_exceptions_through` | the `LeaseLostError` row is left (Finding 9) |
```

with:

```markdown
| `test_run_with_retry_lets_lease_lost_and_other_base_exceptions_through:1448` | reshaped | `R::test_run_lets_base_exceptions_through` | every row, `LeaseLostError` included (Finding 9) |
```

The row stays `reshaped`, so the counts of `test_db.md` and its `README.md` row (79, 60, 19, 21) do not change.

- [ ] **Step 4: Update `README.md`**

In `docs/project/engine-test-map/README.md`:

(a) In the *Milestone 2: the files mapped* table, after the `test_events.md` row (l. 229), add:

```markdown
| [test_leases.md](test_leases.md) | `tests/store/test_leases.py` | `67ce9cf4` | 28 | 21 | 7 | 20 |
```

(b) Replace items 18 and 19 (l. 273-276):

```markdown
18. The `LeaseLostError` row of the base-exception retry test is left until `LeaseLostError` comes over. The leases
    card. [test_db.md, Finding 9](test_db.md#findings)
19. `iso` lives in `kernel/logic/` with no production caller yet. None, by design.
    [test_db.md, Finding 10](test_db.md#findings)
```

with:

```markdown
18. Closed by card 03.2.2.3. [test_db.md, Finding 9](test_db.md#findings)
19. `iso` lives in `kernel/logic/`; `DbLeases` is its first production caller, the others come later. None, by design.
    [test_db.md, Finding 10](test_db.md#findings)
```

(c) After item 37 (the last line of the **test_events.md** block, `[test_events.md, Finding 6](test_events.md#findings)`,
l. 325), add a blank line and:

```markdown
**test_leases.md**

38. No production code uses `DbLeases` yet, so it has no port. The card that first uses it adds one. None, by design.
    [test_leases.md, Finding 1](test_leases.md#findings)
39. `DbLeases` takes the `SqliteClient` and joins the caller's transaction; alone, its write is rolled back. Flagged
    for the maintainer. [test_leases.md, Finding 2](test_leases.md#findings)
40. `SqliteClient` enforces the `project_id` foreign key of `run_leases`, `run_claims` and `run_controls`, which `am`
    never did: a lease or a control request naming no `projects` row is refused. Flagged for the maintainer.
    [test_leases.md, Finding 3](test_leases.md#findings)
41. `Store`'s `pending_controls` comparison, its eighteen delegations and its fence read are left with `Store`. The
    card that brings over `store/writer.py`. [test_leases.md, Finding 4](test_leases.md#findings)
42. No `unlit` code raises `LeaseLostError` yet; that it escapes `except Exception` and `BusyRetry.run` is proved. The
    card that brings over `store/writer.py`. [test_leases.md, Finding 5](test_leases.md#findings)
43. `is_live` stays injected; `control.lease_is_live` comes with `control.py`. None, by design.
    [test_leases.md, Finding 6](test_leases.md#findings)
44. Five source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
    [test_leases.md, Finding 7](test_leases.md#findings)
```

(d) In *Not yet brought over*, **Source files** (l. 337), change
`` `store/{backup,checkpoints,leases,outbox,queries,replay,writer}.py` `` to
`` `store/{backup,checkpoints,outbox,queries,replay,writer}.py` ``.

(e) In the paragraph under that table (l. 348-350), change `` `store/events.py` in full, and `paths.py` `` to
`` `store/events.py` in full, `store/leases.py` in full, and `paths.py` ``.

(f) In **Test files** (l. 357), change `` `tests/store/test_{backup,checkpoints,leases,outbox,queries,replay,writer}.py` ``
to `` `tests/store/test_{backup,checkpoints,outbox,queries,replay,writer}.py` ``.

Check: `grep -n "leases" docs/project/engine-test-map/README.md`
Expected: the new table row, the new block (38-44), and `store/leases.py` in the paragraph of (e); no `leases` inside
a `{...}` list.

- [ ] **Step 5: Run the gates**

Run: `timeout 300 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: every test passes, `All checks passed!`, `OK: no violations`.

- [ ] **Step 6: Commit**

```bash
git add docs/project/engine-test-map/test_leases.md docs/project/engine-test-map/test_db.md docs/project/engine-test-map/README.md
git commit -m "Engine test map: test_leases.md, its row and findings; test_db.md Finding 9 closed (67ce9cf4)"
```

---

## Self-review (done while planning)

- **Spec coverage.** B1 → Task 1 Step 6; B2 → Task 1 Step 7; B3 (fourteen methods, `iso`, `fromisoformat`, `bool`,
  no commit, self-calls) → Task 2 Step 4; error paths → `T` 14, 16, 17, 32, 29, 21-25 and Review Focus 1-2; T1 → Task 1
  Step 2; T2 → Step 3; T3 → Step 4; T4 8-37 → Task 2 Step 2, each test named as the spec names it; the maps
  (`test_leases.md`, `test_db.md` Findings 9 and 10 and row `:1448`, `README.md` row, items 18-19, block 38-44, *Not
  yet brought over*) → Task 3. Out of scope items are untouched.
- **Placeholders.** None: every code step holds the code that was run.
- **Type consistency.** The field names and order of the four rows, the error constructors and the fourteen method
  signatures in Task 1/2 *Interfaces* match the code blocks and the spec's B1-B3.
- **Review Focus.** Five lines, each with its test in Task 2.
<!-- task-pipeline: validated -->
