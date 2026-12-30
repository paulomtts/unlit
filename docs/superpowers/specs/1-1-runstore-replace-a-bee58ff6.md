# 1.1 runstore: replace a run's claims in one transaction

Card `bee58ff6`, plan key `live-board-3/claims-rows` (plan card 2.1). Kind: behavior. About 210 counted lines.

## Goal

The claim rows of a run can be replaced as a whole, or not at all, under the lease the run holds. This is the row
level of the claim swap that a replan makes; the port and the use case that call it come in cards 1.2 and 1.3.

## Inherited constraints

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

## Behavior

### `DbLeases.replace_claims`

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

### `DbRunStore.replace_claims`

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

## Must not change

- `take_lease` of `DbLeases` and of `DbRunStore`, its refusals and its events (`lease_acquired`, `lease_taken_over`,
  `claim_conflict`). The existing tests pin them and are not edited.
- No other method of either class changes its contract.

## Tests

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

## Review focus for the planner

- A key repeated in `claims` and also already held: stored once, `claimed_at` kept.
- `claims` given as a generator: read once, before the job; a busy re-run writes the same keys.
- A conflict on a key that comes after a key that would be deleted or upserted: nothing is written (check before any
  write).
- Same key held by `RUN` in project `Q`: neither deleted nor changed by a replace in `P`.
- `claims` empty: all of the token's claims in the project are released, no error.

## Out of scope

- `Lease`, the runstore port and the `SwapClaims` use case (cards 1.2, 1.3); `RunRecords.reclaim` and the replan that
  calls it (later stories).
- Any change to `take_lease`, `release_claims`, `claim_conflicts`, the fence in `submit`, or the domain errors.
- New tables, columns, event kinds. Stop and report if one seems needed.
- `unlit/modules/runstore/domain/`, `tests/fakes/`, `tests/recordings/`, `architecture/`, `pyproject.toml`,
  `uv.lock`.

## Verification

In a step, only:

- `uv run pytest -q tests/modules/runstore/adapters/test_db_leases.py tests/modules/runstore/adapters/test_db_run_store.py`
- `uv run ruff check`
- `uv run xarch check --strict`

The verify step runs the gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
Guards that bite: `no-duplicates` (the upsert, shared), `pass-through` (the store method maps arguments, as
`release_claims` does), `dead-code.untested`, `no-comments`.
