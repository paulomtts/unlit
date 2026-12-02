# 03.2.2.3 runstore: leases, claims and control requests — spec

Card `67ce9cf4`, milestone 2 (`runstore`) of phase 03, the third subtask of story S2 (`86b34d2b`). Built on card
`3a2200ef` (03.2.2.2, head `6ec5199`). Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`
(cited as *design*, by line). Source: `am` at `74cc2a0`, the read-only checkout `/home/mtts/Code/agent-manager-pin`
(cited as `am:<path>:<line>`, paths under `src/agent_manager/` and `tests/`). Never edited, imported or installed.

## Intent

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

## Inherited constraints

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

## Placement (verified with `uv run xarch where`)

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

## Behaviour

### B1. The rows, `unlit/modules/runstore/domain/lease_row.py`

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

### B2. The errors, `unlit/modules/runstore/domain/errors.py` (added)

Messages are `am`'s, character for character (none names `am`):

| Error | Base | Constructor | `str(error)` | Attributes |
|---|---|---|---|---|
| `LeaseHeldError` | `RuntimeError` | `(holder: LeaseRow)` | `f"run {holder.run_id!r} is held by a live lease (pid {holder.pid} on {holder.host})"` | `holder` |
| `ClaimHeldError` | `RuntimeError` | `(key: str, holder: LeaseRow)` | `f"{key!r} is claimed by run {holder.run_id!r}, whose lease is live (pid {holder.pid} on {holder.host})"` | `key`, `holder` |
| `LeaseLostError` | `BaseException` (not `Exception`) | `(run_id: str, holder: LeaseRow \| None)` | `f"this process lost the lease of run {run_id!r}: {who}"`, `who` = `"no process holds it now"` when `holder` is `None`, else `f"pid {holder.pid} on {holder.host} holds it now"` | `run_id`, `holder` |

`LeaseLostError`'s docstring keeps `am:117-122`'s contract: a bound store's lease was taken over or deleted, so it must
write nothing; a `BaseException` so no `except Exception` can swallow it.

### B3. `DbLeases`, `unlit/modules/runstore/adapters/db_leases.py`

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

### Error paths, in one place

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

## Tests

All unit tier (`xarch where` gives each path the unit tier). Adapter tests use real SQLite files under `tmp_path`, as
`test_db_events.py` does. No test reads the environment, calls `.resolve()`, imports a private name, or asserts
time. Rows sharing a shape are one parametrized table, each row `pytest.param(..., id="<what it shows>")`.

### T1. `tests/modules/runstore/domain/test_lease_row.py` (new)

1. `test_the_rows_are_frozen`, rows `lease-row`, `claim-row`, `control-row`, `lease-take`: assigning the first field
   raises `FrozenInstanceError` (added).
2. `test_rows_with_equal_fields_are_equal`: two `LeaseRow`s built from the same fields are equal and a `LeaseTake`
   holding them compares equal; changing `accepting` makes them unequal (added).

### T2. `tests/modules/runstore/domain/test_errors.py` (tests added)

3. `test_the_lease_held_error_names_the_run_and_its_holder`: message as B2 for `LeaseRow(run_id="run-a", pid=7,
   host="h2", ...)`, `holder` is the row, a `RuntimeError` (added).
4. `test_the_claim_held_error_names_the_key_the_run_and_its_holder`: message, `key`, `holder`, a `RuntimeError`
   (added).
5. `test_the_lease_lost_error_names_who_holds_the_run_now`, rows `no-holder` (`"... no process holds it now"`) and
   `a-holder` (`"... pid 9 on h9 holds it now"`): message, `run_id`, `holder` (added).
6. `test_the_lease_lost_error_is_no_exception`: `issubclass(LeaseLostError, BaseException)` and not
   `issubclass(LeaseLostError, Exception)`; raised inside `try: ... except Exception:` it escapes (`pytest.raises`
   around the block) (added; `am:tests/test_store.py:4446`'s point, that file's map owns the row).

### T3. `tests/modules/runstore/adapters/test_busy_retry.py` (one row added)

7. `test_run_lets_base_exceptions_through` gains the row `pytest.param(LeaseLostError("run-a", None),
   id="LeaseLostError")`; the test body is unchanged (`am:tests/store/test_db.py:1448`, closing `test_db.md`
   Finding 9).

### T4. `tests/modules/runstore/adapters/test_db_leases.py` (new)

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

## The test map

### `docs/project/engine-test-map/test_leases.md` (new, 28 rows)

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

### `docs/project/engine-test-map/test_db.md`

- Finding 9 becomes: "Closed by card 03.2.2.3 (`67ce9cf4`): `R::test_run_lets_base_exceptions_through` has the
  `LeaseLostError` row."
- Finding 10: `iso`'s first production caller is `DbLeases` (card `67ce9cf4`); the others still come later.
- Row `test_run_with_retry_lets_lease_lost_and_other_base_exceptions_through:1448`: note becomes "every row,
  `LeaseLostError` included"; its counts in the table and in `README.md` are unchanged (the row was already
  `reshaped`).

### `docs/project/engine-test-map/README.md`

- Milestone 2 table: add `| [test_leases.md](test_leases.md) | \`tests/store/test_leases.py\` | \`67ce9cf4\` | 28 | 21
  | 7 | <added> |` (the recounted numbers).
- Milestone 2 findings: item 18 becomes "Closed by card 03.2.2.3." with its link; item 19 notes `DbLeases` as `iso`'s
  first caller; a **test_leases.md** block with Findings 1-7, numbered on from 38, one line each with its link, in
  the style of the blocks above it.
- *Not yet brought over*, sources: drop `leases` from the milestone-2 `store/{...}.py` list; the sentence under the
  table adds `store/leases.py` in full.
- *Not yet brought over*, test files: drop `leases` from the milestone-2 `tests/store/test_{...}.py` list.

## Hand-off to the planner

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

### Review focus candidates

1. `take_lease` writes nothing when it refuses, and checks the lease before the claims (`T` 14, 16).
2. `claim_conflicts` never asks `is_live` about a claim whose token left its run's lease (`T` 19).
3. Re-taking a lease under its own live token succeeds and displaces the old row (`T` 15).
4. `add_control`'s `seq` is per run, 0 first, one past the highest (`T` 31).
5. `mark_control_handled`: the first `handled_at` stands; unknown `seq` is `None` (`T` 29).

## Out of scope

- `store/writer.py` (`Store`, its lease methods and fence, `adopt_lease`), `control.py` (`lease_is_live`, heartbeat,
  `pause`/`cancel` requesters), `store/checkpoints.py`, `store/outbox.py`, and any port or `bootstrap/` wiring of
  `DbLeases`: later cards of story S2 and beyond.
- Changing the three tables' DDL, `RunsDatabase`, `SqliteClient`, `DbEvents`, `DbProjects` or `BusyRetry`'s code.
- Handing `LeaseRow` or the errors out through `contract/` or `domain/published.py`: the card whose other module
  first names them.
- Any change to the profile, `tests/scenario/`, `tests/architecture/test_rules.py`, `pyproject.toml`, or the `am`
  checkout.

## Calls flagged for the maintainer

1. **The fourteen functions become `DbLeases`, a class over `SqliteClient`**, as `DbEvents` did (`parts.adapters.
   imports.must`, `parts.adapters.holds`). The caller's open connection inside its `connect()` block, never a commit.
2. **Foreign keys.** `SqliteClient` enforces `project_id REFERENCES projects(id)` on `run_leases`, `run_claims` and
   `run_controls`; `am` did not. Pinned by `T` 17; if the maintainer wants `am`'s behaviour, the writer card's
   connection decides it.
3. **`am`'s design tags** ("live control C1/C2", "multi-process X4/X5") are dropped from docstrings: they point into
   `am`'s documents, which `unlit` does not carry.
