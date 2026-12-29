# 1.2 runstore: a hold swaps its own claims

Card `ed607940`, plan key `live-board-3/claims-hold` (plan card 2.2). Kind: behavior. About 180 counted lines.
Blocked by card 1.1 (`bee58ff6`), which added `DbRunStore.replace_claims`.

## Goal

The hold a token names can swap its claims, from any thread and any context, while its heartbeat goes on. The token,
the lease row and the heartbeat never change: the swap is never a release and a retake.

## Inherited constraints

Parent design: `docs/superpowers/specs/2026-12-28-live-board-3-design.md` on branch `docs/live-board-3-spec`.

- `R-CLAIMS` (design line 222): when a replan is accepted, the run's claims become those of the new plan and of the
  cards it took, in one step under its lease. A card another live run holds refuses the plan, naming the card and the
  run.
- D8 (design lines 395-406): the claims of the hold become exactly `claims` in one write transaction fenced by the
  hold's lease; a key another run's live lease holds changes nothing and names the holder. "The hold is named by its
  token, not by the calling context: in a board run several holds are open in one process. It works for an adopted
  hold too (a detached run)." Rejected there: "release the hold and take a new one (the token would change under the
  poster, the control window and the heartbeat)".
- 6.4 (design lines 734-739): a swap releases the keys that left, takes the keys that joined, and a key that stays keeps
  its row.
- Plan card 2.2 (plan `docs/superpowers/plans/2026-12-28-live-board-3.md`, `### Card 2.2`): the same behavior as this
  card; where they differ, the card is right.
- `CLAUDE.md`, "Rules for every card": no `#` comments in `unlit/` or `tests/`; docstrings state the contract only;
  never loosen a guard, gate or existing test; temporary files only through `tmp_path` or `tempfile`.
- The card's safety rules: nothing stored changes shape (no field, table, column, migration, event kind, run status,
  command, option or exit code); nothing is added to `tests/fakes/`; no test sleeps or asserts on the wall clock.

## What exists (from the explore step)

- `DbRunStore.replace_claims(token, *, now, is_live, claims)` (`unlit/modules/runstore/adapters/db_run_store.py:696`):
  fenced once the store is bound (`LeaseLostError`), `ClaimHeldError` for the first key in order another run's live
  lease holds, nothing written on a refusal, no event, no `run_seq`.
- `Lease.__enter__` (`unlit/modules/runstore/adapters/live_control.py`, about line 95) builds its liveness inline from
  one `now = self._clock.now()`, `here = self._processes.host()` and
  `row.is_live(now=now, here=here, pid_alive=self._processes.alive(row.pid))`.
- `DbRunHolds._open: dict[str, _Held]` under `self._lock`; `_held(token)` raises `KeyError` for a token not open.
- `NoRunOpenError()` (`unlit/modules/runstore/domain/errors.py:305`) takes no arguments.

## Behavior

### `Lease.reclaim(self, claims: Sequence[str]) -> None`

File: `unlit/modules/runstore/adapters/live_control.py`.

1. Calls `self._store.replace_claims(self.token, now=now, is_live=is_live, claims=claims)` with `now` read once from
   the lease's clock for this call, and `is_live` the same judgment `__enter__` uses: a row is live when
   `row.is_live(now=now, here=self._processes.host(), pid_alive=self._processes.alive(row.pid))`.
2. That judgment is one private helper of `Lease` that both `__enter__` and `reclaim` call (it answers the `now` and
   the `is_live` callable). `__enter__`'s behavior does not change; every existing `test_live_control.py` test stays
   green unedited. (Without the shared helper, `xarch`'s `no-duplicates` can bite.)
3. On success the lease's claims in the database are exactly the keys of `claims`, as `replace_claims` defines it: a
   kept key keeps its `claimed_at`, a new key is claimed at `now`, a key that left is gone.
4. The lease row is untouched: same `token`, same `acquired_at`, same `pid` and `host`. `self.token`,
   `self.displaced`, the heartbeat thread and the store's binding stay as they are. The heartbeat thread keeps
   running; `reclaim` does not stop, join or restart it.
5. A refusal propagates unchanged: `ClaimHeldError` (another run's live claim; nothing changed), `LeaseLostError`
   (the store is bound and the token no longer holds the run), `StoreBusyError` (as `submit` raises it). After a
   refusal the lease is still held and usable: its exit releases as before.
6. It works the same for a lease taken (`adopt=None`) and for one adopted (`adopt=token`): the adopted lease reclaims
   under the token it adopted.
7. Exit is unchanged: it releases by token (`release_claims(self.token)`, then `release_lease(self.token)`), so it
   releases the claims the lease holds at that moment, whether they came from entry or from a reclaim.
8. The `Lease` class docstring gains one sentence for `reclaim`'s contract, and `reclaim` has its own contract
   docstring.

### `DbRunHolds.reclaim(self, token: str, claims: Sequence[str]) -> None`

File: `unlit/modules/runstore/adapters/db_run_holds.py`.

1. Looks `token` up in the open holds under `self._lock` (`self._open.get(token)`). A token no open hold has (never
   held, released, or unknown) raises `NoRunOpenError()`, never `KeyError`, with nothing written.
2. Otherwise calls that hold's `lease.reclaim(claims)` outside the lock, so a reclaim never blocks `hold`, `release`
   or a journal write of another hold for the length of a database transaction.
3. The hold is chosen by `token` only. The calling context's `_mine` and `_current()` play no part: a context that
   never held, a context whose newest hold is another one, and a thread with an empty context all reclaim into the
   hold `token` names.
4. The other holds' claims, leases and contexts are untouched.
5. `_held` keeps raising `KeyError` for its other callers (`hand_off`, `took_over`); those are not changed.
6. Refusals of `Lease.reclaim` propagate as they are.
7. Docstring: contract only, as above.

### `RunHolds.reclaim(self, token: str, claims: Sequence[str]) -> None`

File: `unlit/modules/runstore/application/ports/run_holds.py`. Added to the `RunHolds` protocol with the docstring
contract:

- the claims of the open hold `token` become exactly the keys of `claims`, in one step under its lease, whichever
  context calls; the token, the lease and its heartbeat do not change;
- `ClaimHeldError` for the first key, in the order given, another run's live lease holds: nothing changed;
- `LeaseLostError` once the hold's lease is lost: nothing changed;
- `NoRunOpenError` for a token no open hold has.

No other implementer of `RunHolds` exists in `unlit/` or `tests/` (checked: only `DbRunHolds`); `HoldService` uses
the port and needs no change.

## Error paths, summary

| Condition | `Lease.reclaim` | `DbRunHolds.reclaim` | State after |
|---|---|---|---|
| key held by another run's live lease | `ClaimHeldError(key, holder)` | same | claims as before, lease held |
| key held by another run whose lease is not live | takes it over | same | key now under this token |
| token not among open holds | n/a | `NoRunOpenError` | nothing written |
| bound lease lost to another token | `LeaseLostError` | same | nothing written |
| database busy past retry | `StoreBusyError` | same | nothing written |

## Tests

All tests run real code: a real SQLite run database under `tmp_path`, real `DbRunStore`, `DbLeases`, `Lease`,
`DbRunHolds`. The only edges faked are the ones the files already fake (the `_Host` processes and `_clock` in
`test_live_control.py`). No sleep, no wall-clock assertion, nothing in `tests/fakes/`.

Tier: all five are adapter tests (`tests/modules/runstore/adapters/`), because the behavior is the adapters' own
contract over the real database: the token, `acquired_at` and claim rows are database state that only an adapter test
can read directly, and the units under test are adapters. No service or use case exists yet to test at a higher tier
(that is card 1.3).

### `tests/modules/runstore/adapters/test_live_control.py`

1. `test_reclaim_swaps_the_claims_under_the_same_token`. Enter `_lease(store, claims=["card:a", "card:b"])`; read the
   lease row (`_read_lease`); `reclaim(["card:b", "card:c"])`; read the lease row and `_held(tmp_path, token)` inside
   the block; exit. Assert: the row's `token` and `acquired_at` are as they were before the reclaim, and equal
   `lease.token`; the held keys are exactly `card:b` and `card:c`; one heartbeat thread was running after the reclaim
   (`_heartbeat_threads()` has length 1); after the exit `_all_claims(tmp_path) == []` and `_read_lease(tmp_path)` is
   `None`.
2. `test_an_adopted_lease_reclaims_under_the_token_it_adopted`. Modelled on
   `test_an_adopting_lease_keeps_the_token_and_claims_and_releases_both_on_exit`: a first lease with `["card:a"]`
   hands off; a second store adopts the token (`adopt=token`) and reclaims `["card:b"]`. Assert: `adopted.token` is
   the handed-off token; inside the block `_held(tmp_path, token) == ["card:b"]` and the row's token is unchanged;
   after the exit no claim and no lease row is left.

### `tests/modules/runstore/adapters/test_db_run_holds.py`

3. `test_reclaim_goes_into_the_hold_the_token_names`. Two open holds in one `World`: `first = hold(repo, RUN,
   ("card:c1",))`, then `second = hold(repo, OTHER, ("card:c2",))`, both from the test's context, so its newest hold is
   `second`. Reclaim `first` with `("card:c1", "card:c3")` from that context, proving the token, not the context,
   chooses. Assert with `world.leases.held_claims(...)`: `RUN` under `first` holds exactly `card:c1` and `card:c3`;
   `OTHER` under `second` still holds exactly `card:c2`; `RUN`'s lease row still carries `first`. Then also reclaim
   `second` with `("card:c4",)` inside a fresh empty context (`contextvars.Context().run(world.holds.reclaim, second,
   ("card:c4",))`) and assert `OTHER` now holds exactly `card:c4`, so a context that never held reclaims too. Release
   both at the end.
4. `test_reclaim_of_a_token_no_hold_has_is_refused`. With one open hold, `reclaim("not-a-token", ("card:c1",))` raises
   `NoRunOpenError` (not `KeyError`); a released hold's token is refused the same way. The open hold's claims are
   unchanged.
5. `test_a_refused_reclaim_keeps_the_holds_claims`. `mine = hold(repo, RUN, ("card:c1",))`,
   `theirs = hold(repo, OTHER, ("card:c2",))`. `reclaim(mine, ("card:c1", "card:c2"))` raises `ClaimHeldError` whose
   `key == "card:c2"` and `holder.run_id == OTHER`. Afterwards `RUN` under `mine` still holds exactly `card:c1`,
   `OTHER` still holds `card:c2`, and `mine` is still an open hold: a following `reclaim(mine, ("card:c5",))`
   succeeds and `release(mine, failed=False)` leaves no claim of `RUN`.

## Review focus (for the planner)

The inputs most likely to bite that the five named tests touch only in part; the plan should fold each into the
named tests above (extra asserts), not add test names beyond the card's:

1. A reclaim called from a context that never held (or holds another run): it must go into the token's hold, never
   into `_current()`'s. Covered by test 3's two calls.
2. A refused reclaim must leave the hold usable, not half-released: covered by test 5's follow-up reclaim and release.
3. A token that was held and released: `NoRunOpenError`, not `KeyError`: covered by test 4.
4. The heartbeat keeps running across a reclaim (no stop, no restart): covered by test 1's thread count.
5. `reclaim(())`, an empty list: every claim of the hold goes, the lease stays. Not named by the card; it follows from
   `replace_claims` (card 1.1 tests it at the row level). No extra test here.

## Out of scope

- The use case `SwapClaims`, `RunRecords.reclaim` in `runs`, the replan that calls it, and any command or controller:
  card 1.3 and later.
- Any change to `DbRunStore.replace_claims` or `DbLeases.replace_claims` (card 1.1, done).
- `_held`'s `KeyError` for `hand_off` and `took_over`: unchanged.
- A reclaim on a hold that was handed off (`DbRunHolds.hand_off`) but not yet released: not specified by this card and
  not tested; no caller does it.
- Anything in `unlit/modules/runstore/domain/`, `unlit/modules/runs/`, `tests/fakes/`, `architecture/`,
  `tests/architecture/`, `ruff.toml`, `tests/recordings/`, `pyproject.toml`, `uv.lock`.

## Stop conditions

- Stop and say so if the swap needs the hold released and taken again: the token must never change.
- Stop and say so if the change passes 300 changed lines (`git diff -M --numstat`); the split would be the `Lease`
  part (`live_control.py` and its tests) and the `DbRunHolds` plus port part.
- Stop and report if an existing test fails; edit no existing assertion.

## Checks inside a step

- `uv run pytest -q tests/modules/runstore/adapters/test_live_control.py tests/modules/runstore/adapters/test_db_run_holds.py`
- `uv run ruff check`
- `uv run xarch check --strict`

The verify step runs the full gate (`uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`).
