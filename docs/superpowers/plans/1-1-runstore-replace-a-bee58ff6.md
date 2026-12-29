# 1.1 runstore: replace a run's claims in one transaction — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `DbLeases.replace_claims` and `DbRunStore.replace_claims` make a run's claim rows under one token exactly a
given key list, all or nothing, the store's call fenced by the run's lease and writing no event.

**Architecture:** `DbLeases.replace_claims` checks every key with the existing `claim_conflicts` first and raises
`ClaimHeldError` before any write; then it deletes the token's rows whose key left and upserts the keys that joined,
through one private `_upsert_claim` that `take_lease` now also uses. `DbRunStore.replace_claims` reads the keys into a
tuple and submits one fenced writer job that calls it.

**Tech Stack:** Python 3.13, SQLite (`sqlite3`), pytest, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/1-1-runstore-replace-a-bee58ff6.md` (copied in full in the next section).

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (the `xarch` guard `no-comments`); tool directives (`# noqa`, `# type: ignore`) stay.
- Docstrings state the contract only: no history, no implementation, no comparison with `am`.
- Never loosen a guard, a gate or an existing test; the existing `take_lease` tests are not edited.
- Temporary files only through `tmp_path` or `tempfile`.
- Nothing stored changes shape: no new table, column, migration, event kind, run status, command, option or exit code.
- Do not touch `unlit/modules/runstore/domain/`, `tests/fakes/`, `tests/recordings/`, `architecture/`, `pyproject.toml`, `uv.lock`.
- `take_lease` of both classes keeps its behavior, SQL, refusals and events (`lease_acquired`, `lease_taken_over`, `claim_conflict`).
- In a step, run only the two test files named below, `uv run ruff check` and `uv run xarch check --strict`; never the whole suite.
- Never use `pkill`, `killall` or `kill` with a pattern; stop a stuck test with `timeout`.

## Review Focus

1. A key repeated in `claims` that the run already holds: stored once, its `claimed_at` kept (Task 1, test 1: `k3` twice, `k2` kept at `NOW`).
2. `claims` given as a generator: read once; in the store, before the job, so a busy re-run writes the same keys (Task 1 test 1 passes a generator; Task 2 `test_a_busy_re_run_of_replace_claims_writes_the_same_keys`).
3. A conflict on a key after keys that would be upserted or deleted: nothing is written, not even the earlier keys (Task 1 test 2 compares every row before and after).
4. The same key held by `RUN` in project `Q`: neither deleted nor changed by a replace in `P` (Task 1 test 1 and `test_no_claims_release_every_claim_of_the_token_in_the_project`).
5. `claims` empty: every claim of the token in the project is released, no error, other tokens and projects untouched (Task 1 `test_no_claims_release_every_claim_of_the_token_in_the_project`).

---

## The spec (copied verbatim, headings one level down)

## 1.1 runstore: replace a run's claims in one transaction

Card `bee58ff6`, plan key `live-board-3/claims-rows` (plan card 2.1). Kind: behavior. About 210 counted lines.

### Goal

The claim rows of a run can be replaced as a whole, or not at all, under the lease the run holds. This is the row
level of the claim swap that a replan makes; the port and the use case that call it come in cards 1.2 and 1.3.

### Inherited constraints

Parent design: `docs/superpowers/specs/2026-12-28-live-board-3-design.md` on branch `docs/live-board-3-spec`.

- `R-CLAIMS` (design line 222): when a replan is accepted, the run's claims become those of the new plan and of the
  cards it took, in one step under its lease. A card another live run holds refuses the plan, naming the card and the
  run.
- D8 (design lines 395-406): in one write transaction, fenced by the hold's lease, the claims of the hold become exactly
  `claims`; when another run's live lease holds one of them, nothing changes and the answer names the holder. The hold
  is named by its token, not by the calling context (several holds are open in one process in a board run).
- 6.4 (design lines 734-739): a replan's swap releases the keys of cards that left, takes the keys of cards that
  joined, and a key that stays keeps its row.
- Plan card 2.1 (plan `docs/superpowers/plans/2026-12-28-live-board-3.md`, section `### Card 2.1`): the same behavior
  as this card. Where they differ, this card is right.
- `CLAUDE.md`, "Rules for every card": no `#` comments in `unlit/` or `tests/`; docstrings state the contract only;
  never loosen a guard, gate or existing test; temporary files only through `tmp_path` or `tempfile`.
- Nothing stored changes shape: no new table, column, migration, event kind, run status, command, option or exit code.
  The `run_claims` table already has `project_id`, `key`, `run_id`, `token`, `claimed_at`, primary key
  `(project_id, key)`; this is enough.

### Behavior

#### `DbLeases.replace_claims`

```
replace_claims(self, run_id: str, *, project_id: int, token: str, now: datetime,
               is_live: Callable[[LeaseRow], bool], claims: Iterable[str]) -> None
```

File: `unlit/modules/runstore/adapters/db_leases.py`.

1. `claims` is read exactly once. A key given more than once counts once; the first position counts for order.
2. It works on the calling thread's connection, like every other method of `DbLeases`: inside a caller's `connect()`
   block it joins that transaction, and it never commits, rolls back or begins one.
3. Check first, write after. The keys are checked in the order given against `claim_conflicts(keys,
   project_id=project_id, is_live=is_live, run_id=run_id)`. If any key conflicts, the first one raises
   `ClaimHeldError(key, holder)` (`unlit/modules/runstore/domain/errors.py`), where `holder` is that conflicting
   run's `LeaseRow`. No row of any table is written, deleted or changed.
4. If nothing conflicts, after the call the rows of `run_claims` are these:
   - every row of `run_id` in `project_id` under `token` whose key is not in `claims` is gone;
   - a key of `claims` that `run_id` already held under `token` in `project_id` keeps its row unchanged, including
     its `claimed_at`;
   - every other key of `claims` has one row `(project_id, key, run_id, token, claimed_at=now)`. This includes a key
     whose row named a run whose lease is not live (by `is_live`, or a lease gone, or a lease under another token), and
     a key that `run_id` held under an older token of its own: that row is taken over.
   - every other row (another project, another run's live claim not in `claims`, a claim of `run_id` under another
     token whose key is not in `claims`) is untouched.
5. `claims` empty and no conflict: every claim of `run_id` under `token` in `project_id` is deleted.
6. The upsert of a claim row is the one `take_lease` makes (`INSERT ... ON CONFLICT(project_id, key) DO UPDATE SET
   run_id, token, claimed_at`). Both methods use one private method for it; `take_lease` behavior, SQL and refusals
   do not change. (Without the shared method the `xarch` guard `no-duplicates` fails.)
7. The method does not touch `run_leases` or `run_controls`. It does not check that `token` holds `run_id`'s lease:
   the fence of the caller (`DbRunStore`) does that.

Error paths:

| Input | Result |
| --- | --- |
| a key another run of `project_id` holds under a live lease whose token matches the claim | `ClaimHeldError(key, holder)` for the first such key in order; nothing written |
| several such keys | only the first in the order given is named |
| a key held by another run in another project | not a conflict; a row for this project is written |
| a key held by a run whose lease is not live, gone, or under another token | taken over |
| `project_id` with no `projects` row and a key to insert | `sqlite3.IntegrityError` from the foreign key, as in `take_lease` |

#### `DbRunStore.replace_claims`

```
replace_claims(self, token: str, *, now: datetime, is_live: Callable[[LeaseRow], bool],
               claims: Iterable[str]) -> None
```

File: `unlit/modules/runstore/adapters/db_run_store.py`.

1. `claims` is read once, into a tuple, before the job is submitted, so a busy re-run of the transaction writes the
   same keys.
2. One job of the writer: `submit(job, operation="replace_claims", fenced=True)`. The job calls
   `DbLeases.replace_claims(self._run_id, project_id=self._project_id, token=token, now=now, is_live=is_live,
   claims=keys)`.
3. Fenced: once the store is bound to a token (by `take_lease` or `adopt_lease`), the job first checks inside its
   transaction that the bound token still holds the run's lease. If not, `LeaseLostError` is raised and nothing is
   written. A store with no bound token is not fenced, as for every other fenced job (`submit` and `bind_lease`
   contracts; this card does not change them).
4. `ClaimHeldError` from `DbLeases` reaches the caller as the same object, with the transaction rolled back.
5. No event is inserted and no `run_seq` is spent, on success, on a `ClaimHeldError` and on a `LeaseLostError`.
   Unlike `take_lease`, a refusal records no `claim_conflict` event.
6. Raises as `submit` does otherwise: `RuntimeError` when called from inside a job on the writer thread (its message
   starts with `replace_claims: `), `sqlite3.ProgrammingError` after `close`.
7. The class docstring paragraph on the lease methods (the one that now says "each as one unfenced job") names
   `replace_claims` as the one fenced lease method, which writes no event.

### Must not change

- `take_lease` of `DbLeases` and of `DbRunStore`, its refusals and its events (`lease_acquired`, `lease_taken_over`,
  `claim_conflict`). The existing tests pin them and are not edited.
- No other method of either class changes its contract.

### Tests

All tests are adapter-tier tests in the existing files, in the shape of each file: real `SqliteClient` and real
`DbLeases` / `DbRunStore` on a database under `tmp_path`, no fakes, no wall clock. The adapter tier is right because
the behavior is SQL rows and transactions of these two classes; no service exists yet to test it through (cards 1.2,
1.3).

`tests/modules/runstore/adapters/test_db_leases.py` (uses `_client`, `_projects`, `_seed_lease`, `_seed_claim`,
`held_claims`, constants `TS`, `NOW`, `LATER`, `RUN`, `OTHER`, `P`, `Q`):

1. `test_replace_claims_drops_the_keys_left_out_and_adds_the_new_ones`: `RUN` holds `k1`, `k2` under `t1` (claimed at
   `TS`); `replace_claims(..., claims=["k2", "k3", "k3"], now=LATER)`. `held_claims(RUN, "t1")` is `k2` with
   `claimed_at` `NOW` (from `TS`, unchanged) and `k3` with `claimed_at` `LATER`, once; `k1` is gone. A claim of `RUN`
   on `k1` in project `Q` is untouched.
2. `test_a_key_another_live_run_holds_refuses_and_changes_nothing`: `OTHER` holds `k2` under its live lease `o1`;
   `RUN` holds `k1` under `t1`. `replace_claims(claims=["k0", "k2"], is_live=lambda row: True)` raises
   `ClaimHeldError` with `key == "k2"` and `holder.run_id == OTHER`; every `run_claims` row is as before (`k1` still
   `RUN`'s, no `k0`).
3. `test_a_key_of_a_run_whose_lease_is_not_live_is_taken_over`: `OTHER` holds `k1` under lease `o1` that `is_live`
   says is not live; `RUN` holds `k2` under its older token `t0` and its lease is now `t1`.
   `replace_claims(token="t1", claims=["k1", "k2"], now=LATER, is_live=lambda row: False)`: `held_claims(RUN, "t1")`
   is `k1` and `k2`, both at `LATER`; `held_claims(RUN, "t0")` and `OTHER`'s claims are empty. This test covers the
   older-token case.
4. `test_the_same_keys_again_change_nothing`: after a first `replace_claims(claims=["k1", "k2"], now=NOW)`, a second
   with the same keys at `LATER` leaves `held_claims(RUN, "t1")` exactly equal to what the first left (both at
   `NOW`).

`tests/modules/runstore/adapters/test_db_run_store.py` (uses `_store`, `_take`, `_steal`, `_events`, `_leases`):

5. `test_a_lost_lease_refuses_the_swap`: `_take(store, claims=["k1"])`, `_steal(tmp_path)`; then
   `store.replace_claims("t1", now=..., is_live=..., claims=["k2"])` raises `LeaseLostError`; the run's claims are
   still `["k1"]` under `t1`, and the events are only `["lease_acquired"]`.
6. `test_no_event_is_written`: `_take(store, claims=["k1"])`; a successful `replace_claims` to `["k2"]`; then a refused
   one, against a claim on `k3` that another run holds under a live lease (planted through a second store or the
   leases helper), raises `ClaimHeldError`. The events stay `["lease_acquired"]` (no `claim_conflict`, no `run_seq`
   spent), and the claims are `["k2"]`.

Optional, additive only: a `replace_claims` row in the two parametrized lists of lease methods
(`test_a_checkpoint_or_comment_call_after_close_raises_programming_error` and
`test_a_checkpoint_or_comment_write_from_inside_a_job_raises_instead_of_deadlocking`). Adding a `pytest.param` row
edits no assertion; it is allowed if the line budget holds.

### Review focus for the planner

- A key repeated in `claims` and also already held: stored once, `claimed_at` kept.
- `claims` given as a generator: read once, before the job; a busy re-run writes the same keys.
- A conflict on a key that comes after a key that would be deleted or upserted: nothing is written (check before any
  write).
- Same key held by `RUN` in project `Q`: neither deleted nor changed by a replace in `P`.
- `claims` empty: all of the token's claims in the project are released, no error.

### Out of scope

- `Lease`, the runstore port and the `SwapClaims` use case (cards 1.2, 1.3); `RunRecords.reclaim` and the replan that
  calls it (later stories).
- Any change to `take_lease`, `release_claims`, `claim_conflicts`, the fence in `submit`, or the domain errors.
- New tables, columns, event kinds. Stop and report if one seems needed.
- `unlit/modules/runstore/domain/`, `tests/fakes/`, `tests/recordings/`, `architecture/`, `pyproject.toml`,
  `uv.lock`.

### Verification

In a step, only:

- `uv run pytest -q tests/modules/runstore/adapters/test_db_leases.py tests/modules/runstore/adapters/test_db_run_store.py`
- `uv run ruff check`
- `uv run xarch check --strict`

The verify step runs the gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
Guards that bite: `no-duplicates` (the upsert, shared), `pass-through` (the store method maps arguments, as
`release_claims` does), `dead-code.untested`, `no-comments`.

---

## File Structure

- Modify `unlit/modules/runstore/adapters/db_leases.py`: new public `replace_claims`, new private `_upsert_claim`;
  `take_lease`'s claim loop calls `_upsert_claim` (same SQL, same parameters).
- Modify `unlit/modules/runstore/adapters/db_run_store.py`: new public `replace_claims` after `release_claims`; the
  class docstring paragraph on the lease methods names it.
- Modify `tests/modules/runstore/adapters/test_db_leases.py`: six new tests at the end of the file.
- Modify `tests/modules/runstore/adapters/test_db_run_store.py`: one helper class, three new tests, and one
  `pytest.param` row in each of the two parametrized lists of store calls.

Two tasks: Task 1 is the row level (`DbLeases`), green on its own; Task 2 is the store job that calls it.

---

### Task 1: `DbLeases.replace_claims` and the shared claim upsert

**Files:**
- Modify: `unlit/modules/runstore/adapters/db_leases.py:114-166` (`take_lease`'s claim loop at 151-157; new method after `release_claims` at 163-166; new private method after `_reading` at 218-219)
- Test: `tests/modules/runstore/adapters/test_db_leases.py` (append at the end, after line 674)

**Interfaces:**
- Consumes (existing, unchanged): `DbLeases.claim_conflicts(keys, *, project_id, is_live, run_id=None) -> list[tuple[str, LeaseRow]]`;
  `ClaimHeldError(key: str, holder: LeaseRow)` from `unlit.modules.runstore.domain.errors` (attributes `.key`, `.holder`);
  `iso(datetime) -> str` from `unlit.kernel.logic.iso`.
- Produces:
  `DbLeases.replace_claims(self, run_id: str, *, project_id: int, token: str, now: datetime, is_live: Callable[[LeaseRow], bool], claims: Iterable[str]) -> None`
  and private `DbLeases._upsert_claim(self, connection: sqlite3.Connection, *, project_id: int, key: str, run_id: str, token: str, now: datetime) -> None`.
  Task 2 calls `replace_claims` with keyword arguments exactly as named here.

Test helpers already in `test_db_leases.py` (do not redefine): `_client(path)`, `_projects(connection)` (inserts projects
`P == 1` and `Q == 2` and commits), `_seed_lease(connection, run_id=RUN, *, project_id=P, token="t1")`,
`_seed_claim(connection, key, run_id, token, *, project_id=P)` (claimed at `TS`, which is `NOW`; commits),
`TS`, `NOW`, `LATER` (`NOW` + 1 minute), `RUN, OTHER, THIRD, FOURTH`, `P, Q`. `DbLeases.held_claims(run_id, token)`
returns every claim of the run under the token in key order, **in every project** (a `ClaimRow` carries no project).
`sqlite3`, `pytest`, `ClaimHeldError`, `ClaimRow`, `DbLeases` are already imported.

- [ ] **Step 1: Write the failing tests**

Append to the end of `tests/modules/runstore/adapters/test_db_leases.py`:

```python
def _all_claims(connection: sqlite3.Connection) -> list[tuple]:
    return [tuple(row) for row in connection.execute("SELECT * FROM run_claims ORDER BY project_id, key")]


def _replace(
    leases: DbLeases,
    claims: Iterable[str],
    *,
    token: str = "t1",
    project_id: int = P,
    now: datetime = LATER,
    is_live: Callable[[LeaseRow], bool] = lambda row: True,
) -> None:
    leases.replace_claims(RUN, project_id=project_id, token=token, now=now, is_live=is_live, claims=claims)


def test_replace_claims_drops_the_keys_left_out_and_adds_the_new_ones(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_claim(connection, "k1", RUN, "t1")
        _seed_claim(connection, "k2", RUN, "t1")
        _seed_claim(connection, "k1", RUN, "t1", project_id=Q)
        _replace(leases, (key for key in ["k2", "k3", "k3"]))
        open_after = connection.in_transaction
        held = leases.held_claims(RUN, "t1")
        k1_rows = _claim_rows(connection, "k1")
    assert open_after is True
    assert held == [
        ClaimRow(key="k1", run_id=RUN, token="t1", claimed_at=NOW),
        ClaimRow(key="k2", run_id=RUN, token="t1", claimed_at=NOW),
        ClaimRow(key="k3", run_id=RUN, token="t1", claimed_at=LATER),
    ]
    assert k1_rows == [(Q, RUN)]


def test_a_key_another_live_run_holds_refuses_and_changes_nothing(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_lease(connection, OTHER, token="o1")
        _seed_claim(connection, "k2", OTHER, "o1")
        _seed_lease(connection, THIRD, token="c1")
        _seed_claim(connection, "k4", THIRD, "c1")
        _seed_claim(connection, "k1", RUN, "t1")
        before = _all_claims(connection)
        with pytest.raises(ClaimHeldError) as raised:
            _replace(leases, ["k0", "k2", "k4"])
        after = _all_claims(connection)
    assert (raised.value.key, raised.value.holder.run_id, raised.value.holder.token) == ("k2", OTHER, "o1")
    assert after == before
    assert [(row[1], row[2]) for row in after] == [("k1", RUN), ("k2", OTHER), ("k4", THIRD)]


def test_a_key_of_a_run_whose_lease_is_not_live_is_taken_over(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_lease(connection, OTHER, token="o1")
        _seed_claim(connection, "k1", OTHER, "o1")
        _seed_lease(connection, RUN, token="t1")
        _seed_claim(connection, "k2", RUN, "t0")
        _seed_claim(connection, "k3", THIRD, "c1")
        _replace(leases, ["k1", "k2", "k3"], is_live=lambda row: False)
        found = [leases.held_claims(run_id, token) for run_id, token in ((RUN, "t0"), (OTHER, "o1"), (THIRD, "c1"))]
        held = leases.held_claims(RUN, "t1")
    assert found == [[], [], []]
    assert held == [ClaimRow(key=key, run_id=RUN, token="t1", claimed_at=LATER) for key in ("k1", "k2", "k3")]


def test_the_same_keys_again_change_nothing(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _replace(leases, ["k1", "k2"], now=NOW)
        first = _all_claims(connection)
        _replace(leases, ["k2", "k1"], now=LATER)
        second = _all_claims(connection)
    assert second == first
    assert [(row[1], row[4]) for row in second] == [("k1", TS), ("k2", TS)]


def test_no_claims_release_every_claim_of_the_token_in_the_project(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        _seed_claim(connection, "k1", RUN, "t1")
        _seed_claim(connection, "k2", RUN, "t1")
        _seed_claim(connection, "k3", RUN, "t0")
        _seed_claim(connection, "k1", RUN, "t1", project_id=Q)
        _seed_claim(connection, "k4", OTHER, "t1")
        _replace(leases, [])
        rows = [(row[0], row[1], row[2], row[3]) for row in _all_claims(connection)]
    assert rows == [(P, "k3", RUN, "t0"), (P, "k4", OTHER, "t1"), (Q, "k1", RUN, "t1")]


def test_replace_claims_refuses_a_project_with_no_row(tmp_path: Path):
    store = _client(tmp_path / "runs.db")
    leases = DbLeases(store)
    with store.connect() as connection:
        _projects(connection)
        with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY constraint failed"):
            _replace(leases, ["k1"], project_id=999)
```

Notes for the engineer:
- `_all_claims` rows are `(project_id, key, run_id, token, claimed_at)`, the column order of `run_claims`; `row[4]` is the
  stored ISO text, which is `TS` for `NOW`.
- In `test_the_same_keys_again_change_nothing` the second call gives the keys in another order on purpose: order does
  not matter for rows, and a kept key keeps its `claimed_at`.
- `_claim_rows(connection, key)` already exists in this file and returns sorted `(project_id, run_id)` pairs.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/adapters/test_db_leases.py -k "replace_claims or another_live_run_holds_refuses or not_live_is_taken_over or same_keys_again or no_claims_release"`
Expected: 6 FAILED, each with `AttributeError: 'DbLeases' object has no attribute 'replace_claims'`.

- [ ] **Step 3: Add the shared upsert and use it in `take_lease`**

In `unlit/modules/runstore/adapters/db_leases.py`, replace the claim loop of `take_lease` (lines 151-157):

```python
            for key in keys:
                connection.execute(
                    "INSERT INTO run_claims (project_id, key, run_id, token, claimed_at) VALUES (?, ?, ?, ?, ?)"
                    " ON CONFLICT(project_id, key) DO UPDATE SET run_id=excluded.run_id, token=excluded.token,"
                    " claimed_at=excluded.claimed_at",
                    (project_id, key, run_id, token, iso(now)),
                )
```

with:

```python
            for key in keys:
                self._upsert_claim(connection, project_id=project_id, key=key, run_id=run_id, token=token, now=now)
```

and add the private method right after `_reading` (after line 219, before the module-level `_lease_from_row`):

```python
    def _upsert_claim(
        self, connection: sqlite3.Connection, *, project_id: int, key: str, run_id: str, token: str, now: datetime
    ) -> None:
        connection.execute(
            "INSERT INTO run_claims (project_id, key, run_id, token, claimed_at) VALUES (?, ?, ?, ?, ?)"
            " ON CONFLICT(project_id, key) DO UPDATE SET run_id=excluded.run_id, token=excluded.token,"
            " claimed_at=excluded.claimed_at",
            (project_id, key, run_id, token, iso(now)),
        )
```

- [ ] **Step 4: Add `replace_claims`**

In the same file, right after `release_claims` (after line 166, before `def beat`), add:

```python
    def replace_claims(
        self,
        run_id: str,
        *,
        project_id: int,
        token: str,
        now: datetime,
        is_live: Callable[[LeaseRow], bool],
        claims: Iterable[str],
    ) -> None:
        """Make `run_id`'s claims under `token` in `project_id` exactly the keys of `claims`, or change nothing.

        Does not commit: run it inside the caller's write transaction (`immediate`) so the check and the writes are one
        locked write. `claims` is read once; a key given twice counts once. First every key, in the order given, is
        checked as `claim_conflicts` checks it: the first one another run of `project_id` holds under a live lease (by
        `is_live`) raises `ClaimHeldError` naming that lease, and no row is written. Otherwise the token's claims in
        `project_id` whose key is not in `claims` are deleted, a key the token already holds keeps its row and its
        `claimed_at`, and every other key is upserted as `(project_id, key, run_id, token, now)`, taking over a row of
        a run whose lease is not live, or of an older token of `run_id`. Rows of other projects, other runs' live claims
        and claims of other tokens not in `claims` are untouched. `run_leases` and `run_controls` are not touched, and
        whether `token` holds `run_id`'s lease is not checked. A `project_id` with no `projects` row raises
        `sqlite3.IntegrityError` when a key is written.
        """
        keys = list(dict.fromkeys(claims))
        with self._store.connect() as connection:
            conflicts = self.claim_conflicts(keys, project_id=project_id, is_live=is_live, run_id=run_id)
            if conflicts:
                key, holder = conflicts[0]
                raise ClaimHeldError(key, holder)
            held = {
                row["key"]
                for row in connection.execute(
                    "SELECT key FROM run_claims WHERE project_id = ? AND run_id = ? AND token = ?",
                    (project_id, run_id, token),
                )
            }
            for key in held.difference(keys):
                connection.execute("DELETE FROM run_claims WHERE project_id = ? AND key = ?", (project_id, key))
            for key in keys:
                if key not in held:
                    self._upsert_claim(connection, project_id=project_id, key=key, run_id=run_id, token=token, now=now)
```

- [ ] **Step 5: Run the new tests and the whole file to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/adapters/test_db_leases.py`
Expected: all pass (the existing `take_lease` tests included, unchanged).

- [ ] **Step 6: Lint and architecture check**

Run: `uv run ruff check` then `uv run xarch check --strict`
Expected: both clean. If `xarch` reports `no-duplicates` for the claim upsert, `take_lease` still holds its own copy of
the SQL: make sure Step 3 removed it.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runstore/adapters/db_leases.py tests/modules/runstore/adapters/test_db_leases.py
git commit -m "feat(runstore): DbLeases replaces a run's claims under its token, all or nothing"
```

---

### Task 2: `DbRunStore.replace_claims`, one fenced job that writes no event

**Files:**
- Modify: `unlit/modules/runstore/adapters/db_run_store.py:105-106` (class docstring) and after line 693 (`release_claims`)
- Test: `tests/modules/runstore/adapters/test_db_run_store.py` (two `pytest.param` rows near lines 3017 and 3041; new class and tests appended after `test_release_claims_deletes_only_its_own_tokens_rows`, i.e. before the parametrized `test_every_fenced_write_of_a_store_taken_over_by_take_lease_raises_and_writes_nothing` block)

**Interfaces:**
- Consumes: `DbLeases.replace_claims(run_id, *, project_id, token, now, is_live, claims) -> None` from Task 1;
  `DbRunStore.submit(body, *, operation, fenced=False, ...)`; `self._leases`, `self._run_id`, `self._project_id`.
- Produces: `DbRunStore.replace_claims(self, token: str, *, now: datetime, is_live: Callable[[LeaseRow], bool], claims: Iterable[str]) -> None`
  (cards 1.2 and 1.3 call it through the port).

Test helpers already in `test_db_run_store.py` (do not redefine): `_store(tmp_path, run_id=RUN_A, retry=None, *, leases=DbLeases, ...)`,
`_take(store, token="t1", *, pid=1, host="h", now=NOW, live=True, claims=())`, `_steal(tmp_path, token=None)` (deletes
`RUN_A`'s lease row), `_events(tmp_path, run_id=RUN_A) -> list[EventRow]`, `_leases(tmp_path, read)`,
`_claims(tmp_path) -> list[tuple[str, str]]` (`(key, run_id)` of every claim, by key), `_retry(pauses)`, `_busy()`,
`_Caller`, `NOW`, `RUN_A`, `RUN_B`. `Any`, `DbLeases`, `SqliteClient`, `ClaimHeldError`, `LeaseLostError` are already imported.

- [ ] **Step 1: Write the failing tests**

(a) In the list of `test_a_checkpoint_or_comment_call_after_close_raises_programming_error`, after the row
`pytest.param(lambda store: store.release_claims("t1"), id="release_claims"),` add:

```python
    pytest.param(lambda store: store.replace_claims("t1", now=NOW, is_live=lambda row: True, claims=[]), id="replace_claims"),
```

(b) In the list of `test_a_checkpoint_or_comment_write_from_inside_a_job_raises_instead_of_deadlocking`, after the row
`pytest.param("release_claims", lambda store: store.release_claims("t1"), id="release_claims"),` add:

```python
    pytest.param(
        "replace_claims",
        lambda store: store.replace_claims("t1", now=NOW, is_live=lambda row: True, claims=[]),
        id="replace_claims",
    ),
```

(c) After `test_release_claims_deletes_only_its_own_tokens_rows` (ends near line 3940), add:

```python
class _BusyAfterReplace(DbLeases):
    """`DbLeases` whose first `replace_claims` writes and then raises SQLite busy; each call appends its keys to `calls`."""

    def __init__(self, store: SqliteClient, calls: list[list[str]]) -> None:
        super().__init__(store)
        self._calls = calls

    def replace_claims(self, run_id: str, **fields: Any) -> None:
        self._calls.append(list(fields["claims"]))
        super().replace_claims(run_id, **fields)
        if len(self._calls) == 1:
            raise _busy()


def test_a_lost_lease_refuses_the_swap(tmp_path):
    store = _store(tmp_path)
    try:
        _take(store, claims=["k1"])
        _steal(tmp_path)
        with pytest.raises(LeaseLostError):
            store.replace_claims("t1", now=NOW, is_live=lambda row: True, claims=["k2"])
    finally:
        store.close()

    assert [claim.key for claim in _leases(tmp_path, lambda leases: leases.held_claims(RUN_A, "t1"))] == ["k1"]
    assert [event.kind for event in _events(tmp_path)] == ["lease_acquired"]


def test_no_event_is_written(tmp_path):
    other, store = _store(tmp_path, RUN_B), _store(tmp_path)
    try:
        _take(store, claims=["k1"])
        _take(other, "tb", pid=2, host="h2", claims=["k3"])
        store.replace_claims("t1", now=NOW, is_live=lambda row: True, claims=["k2"])
        with pytest.raises(ClaimHeldError) as caught:
            store.replace_claims("t1", now=NOW, is_live=lambda row: True, claims=["k2", "k3"])
    finally:
        store.close()
        other.close()

    assert (caught.value.key, caught.value.holder.run_id) == ("k3", RUN_B)
    assert [(event.kind, event.run_seq) for event in _events(tmp_path)] == [("lease_acquired", 1)]
    assert _claims(tmp_path) == [("k2", RUN_A), ("k3", RUN_B)]


def test_a_busy_re_run_of_replace_claims_writes_the_same_keys(tmp_path):
    pauses: list[float] = []
    calls: list[list[str]] = []
    store = _store(tmp_path, retry=_retry(pauses), leases=lambda client: _BusyAfterReplace(client, calls))
    try:
        _take(store, claims=["k1"])
        store.replace_claims("t1", now=NOW, is_live=lambda row: True, claims=(key for key in ["k2", "k3"]))
    finally:
        store.close()

    assert (calls, len(pauses)) == ([["k2", "k3"], ["k2", "k3"]], 1)
    assert _claims(tmp_path) == [("k2", RUN_A), ("k3", RUN_A)]
    assert [event.kind for event in _events(tmp_path)] == ["lease_acquired"]
```

Notes for the engineer:
- `_events(tmp_path)` defaults to `RUN_A`; `RUN_B`'s own `lease_acquired` is not in it. `run_seq` 1 is the
  `lease_acquired` of `_take(store, ...)`: no later `run_seq` was spent.
- The second `replace_claims` in `test_no_event_is_written` asks for `k2` (kept) and `k3` (held live by `RUN_B`): the
  refusal leaves `k2` in place and writes no `claim_conflict` event, unlike `take_lease`.
- In the busy test the first attempt's rows are rolled back by the retry; both attempts must see the same keys,
  which is what proves `claims` was read before the job.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/adapters/test_db_run_store.py -k "replace_claims or lost_lease_refuses_the_swap or no_event_is_written"`
Expected: FAILED for every selected test, with `AttributeError: 'DbRunStore' object has no attribute 'replace_claims'`
(the `after_close` row: `AttributeError` instead of `sqlite3.ProgrammingError`; the `inside_a_job` row: `call.error`
is an `AttributeError`, not a `RuntimeError`).

- [ ] **Step 3: Add `DbRunStore.replace_claims`**

In `unlit/modules/runstore/adapters/db_run_store.py`, right after `release_claims` (after line 693, before `def beat`), add:

```python
    def replace_claims(
        self, token: str, *, now: datetime, is_live: Callable[[LeaseRow], bool], claims: Iterable[str]
    ) -> None:
        """Make this run's claims under `token` in this project exactly the keys of `claims`, in one transaction, or
        change nothing.

        `claims` is read once, before the job, so a busy re-run writes the same keys. Fenced: once the store is bound,
        a bound token that no longer holds the run's lease raises `LeaseLostError`. Then the first key, in the order
        given, that another run of this project holds under a live lease (by `is_live`) raises `ClaimHeldError`, the
        same object `DbLeases.replace_claims` raised. Either refusal writes nothing. Otherwise the rows become what
        `DbLeases.replace_claims` makes them, a kept key keeping its `claimed_at` and a new one claimed at `now`. No
        event is written and no `run_seq` is spent, on success or on a refusal. Raises as `submit` does.
        """
        keys = tuple(claims)
        self.submit(
            lambda connection: self._leases.replace_claims(
                self._run_id, project_id=self._project_id, token=token, now=now, is_live=is_live, claims=keys
            ),
            operation="replace_claims",
            fenced=True,
        )
```

- [ ] **Step 4: Name it in the class docstring**

In the class docstring of `DbRunStore` (lines 105-106), replace:

```
    The lease methods write this run's `run_leases`, `run_claims` and `run_controls` rows through `DbLeases`, each as one
    unfenced job. Every one but `take_lease` touches only rows whose token matches: any other token is a silent no-op.
```

with:

```
    The lease methods write this run's `run_leases`, `run_claims` and `run_controls` rows through `DbLeases`, each as one
    job, unfenced but for `replace_claims`, the one fenced lease method, which writes no event. Every one but
    `take_lease` and `replace_claims` touches only rows whose token matches: any other token is a silent no-op.
```

Leave the rest of the paragraph (the `take_lease` and `mark_control_handled` event sentence onward) as it is.

- [ ] **Step 5: Run both test files to verify they pass**

Run: `timeout 600 uv run pytest -q tests/modules/runstore/adapters/test_db_leases.py tests/modules/runstore/adapters/test_db_run_store.py`
Expected: all pass, the existing `take_lease` tests unchanged.

- [ ] **Step 6: Lint and architecture check**

Run: `uv run ruff check` then `uv run xarch check --strict`
Expected: both clean. `pass-through` does not fire: the store method adds `self._run_id`, `self._project_id`, reads
`claims` into a tuple and fences the job. If any line is over 140 characters, wrap it; do not add `# noqa`.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runstore/adapters/db_run_store.py tests/modules/runstore/adapters/test_db_run_store.py
git commit -m "feat(runstore): the run store swaps its claims in one fenced job that writes no event"
```

---

## Self-review against the spec

- `DbLeases.replace_claims` 1 (read once, duplicates once, first position): Task 1 Step 4 `list(dict.fromkeys(claims))`; test 1 (generator, `k3` twice).
- 2 (joins the caller's transaction, never commits): `with self._store.connect()`; test 1 asserts `connection.in_transaction is True` after the call.
- 3 (check first, `ClaimHeldError` first key, nothing written): test 2 (`k0` would be inserted, `k1` deleted, `k2` and `k4` conflict, only `k2` named, all rows equal before and after).
- 4 (rows after): test 1 (dropped, kept with `claimed_at`, added at `now`, project `Q` untouched), test 3 (not-live lease, lease gone, older own token taken over), test 5 (other token and other run untouched).
- 5 (empty claims): `test_no_claims_release_every_claim_of_the_token_in_the_project`.
- 6 (shared upsert, `take_lease` unchanged): Task 1 Step 3; the existing `take_lease` tests run in Step 5.
- 7 (no `run_leases`/`run_controls`, no token check): the method touches only `run_claims`; the store's fence does the check (Task 2 test 5).
- Error table: live holder (test 2), several (test 2), other project (test 1 via `Q`), dead/gone/other token (test 3), missing project (`test_replace_claims_refuses_a_project_with_no_row`).
- `DbRunStore.replace_claims` 1 (tuple before job): busy test. 2 (one fenced job, `operation="replace_claims"`): Task 2 Step 3. 3 (fence): `test_a_lost_lease_refuses_the_swap`. 4 (same object, rolled back): `test_no_event_is_written` (`k2` kept). 5 (no event, no `run_seq`): tests 5, 6 and the busy test. 6 (`RuntimeError` prefix, `ProgrammingError` after close): the two `pytest.param` rows. 7 (class docstring): Task 2 Step 4.
- Must not change: no existing test is edited; only additive `pytest.param` rows.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 6cdec021 -->
