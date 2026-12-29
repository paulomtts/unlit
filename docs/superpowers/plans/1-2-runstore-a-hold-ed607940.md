# 1.2 runstore: a hold swaps its own claims — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `Lease.reclaim(claims)` and `RunHolds.reclaim(token, claims)` (implemented by `DbRunHolds`) swap the claims
of the hold a token names, in one fenced transaction, from any thread or context, while the token, the lease row and
the heartbeat stay as they are.

**Architecture:** `Lease` gains one private helper `_liveness()` that answers `now` (one clock read) and the
`is_live` callable; `__enter__` and the new `reclaim` both use it, and `reclaim` calls the existing
`DbRunStore.replace_claims` (card 1.1) under `self.token`. `DbRunHolds.reclaim` looks the token up in `self._open`
under its lock, raises `NoRunOpenError()` for a token no open hold has, and calls the hold's `lease.reclaim` outside
the lock. The `RunHolds` port gains the method and its contract.

**Tech Stack:** Python 3.13, SQLite (`sqlite3`), pytest, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/1-2-runstore-a-hold-ed607940.md` (copied in full in the next section).

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (the `xarch` guard `no-comments`); tool directives (`# noqa`, `# type: ignore`) stay.
- Docstrings state the contract only: no history, no implementation, no comparison with `am`.
- Never loosen a guard, a gate or an existing test; no existing assertion in `test_live_control.py` or `test_db_run_holds.py` is edited.
- Temporary files only through `tmp_path` or `tempfile`.
- Nothing stored changes shape: no field, table, column, migration, event kind, run status, command, option or exit code.
- Nothing is added to `tests/fakes/`; no test sleeps or asserts on the wall clock.
- Do not touch `unlit/modules/runstore/domain/`, `unlit/modules/runs/`, `tests/fakes/`, `architecture/`, `tests/architecture/`, `ruff.toml`, `tests/recordings/`, `pyproject.toml`, `uv.lock`.
- `DbRunStore.replace_claims` and `DbLeases.replace_claims` are not changed.
- The token never changes on a reclaim: no release and retake. Stop and say so if that seems needed.
- At most 300 changed lines (`git diff -M --numstat`); stop and say so if passed.
- In a step, run only the two test files named below, `uv run ruff check` and `uv run xarch check --strict`; never the whole suite.
- Never use `pkill`, `killall` or `kill` with a pattern; stop a stuck test with `timeout` (for example `timeout 300 uv run pytest ...`).

## Review Focus

1. A reclaim called from a context that never held, or whose newest hold is another one: it goes into the hold the
   token names, never `_current()`'s (Task 2, `test_reclaim_goes_into_the_hold_the_token_names`: both calls).
2. A refused reclaim leaves the hold usable, not half-released: a following reclaim succeeds and release frees
   everything (Task 2, `test_a_refused_reclaim_keeps_the_holds_claims`).
3. A token that was held and released: `NoRunOpenError`, not `KeyError` (Task 2,
   `test_reclaim_of_a_token_no_hold_has_is_refused`).
4. The heartbeat keeps running across a reclaim, and the lease row (token, `acquired_at`, `pid`, `host`) is untouched
   (Task 1, `test_reclaim_swaps_the_claims_under_the_same_token`: thread count and row fields).
5. An exit after a reclaim releases the claims the reclaim left, not the ones taken at entry (Task 1, both tests:
   `_all_claims(tmp_path) == []` after the exit).

`reclaim(())` (every claim goes, the lease stays) follows from `replace_claims`, which card 1.1 tests; the spec asks
for no extra test here.

---

## The spec (copied verbatim, headings one level down)

## 1.2 runstore: a hold swaps its own claims

Card `ed607940`, plan key `live-board-3/claims-hold` (plan card 2.2). Kind: behavior. About 180 counted lines.
Blocked by card 1.1 (`bee58ff6`), which added `DbRunStore.replace_claims`.

### Goal

The hold a token names can swap its claims, from any thread and any context, while its heartbeat goes on. The token,
the lease row and the heartbeat never change: the swap is never a release and a retake.

### Inherited constraints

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

### What exists (from the explore step)

- `DbRunStore.replace_claims(token, *, now, is_live, claims)` (`unlit/modules/runstore/adapters/db_run_store.py:696`):
  fenced once the store is bound (`LeaseLostError`), `ClaimHeldError` for the first key in order another run's live
  lease holds, nothing written on a refusal, no event, no `run_seq`.
- `Lease.__enter__` (`unlit/modules/runstore/adapters/live_control.py`, about line 95) builds its liveness inline from
  one `now = self._clock.now()`, `here = self._processes.host()` and
  `row.is_live(now=now, here=here, pid_alive=self._processes.alive(row.pid))`.
- `DbRunHolds._open: dict[str, _Held]` under `self._lock`; `_held(token)` raises `KeyError` for a token not open.
- `NoRunOpenError()` (`unlit/modules/runstore/domain/errors.py:305`) takes no arguments.

### Behavior

#### `Lease.reclaim(self, claims: Sequence[str]) -> None`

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

#### `DbRunHolds.reclaim(self, token: str, claims: Sequence[str]) -> None`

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

#### `RunHolds.reclaim(self, token: str, claims: Sequence[str]) -> None`

File: `unlit/modules/runstore/application/ports/run_holds.py`. Added to the `RunHolds` protocol with the docstring
contract:

- the claims of the open hold `token` become exactly the keys of `claims`, in one step under its lease, whichever
  context calls; the token, the lease and its heartbeat do not change;
- `ClaimHeldError` for the first key, in the order given, another run's live lease holds: nothing changed;
- `LeaseLostError` once the hold's lease is lost: nothing changed;
- `NoRunOpenError` for a token no open hold has.

No other implementer of `RunHolds` exists in `unlit/` or `tests/` (checked: only `DbRunHolds`); `HoldService` uses
the port and needs no change.

### Error paths, summary

| Condition | `Lease.reclaim` | `DbRunHolds.reclaim` | State after |
|---|---|---|---|
| key held by another run's live lease | `ClaimHeldError(key, holder)` | same | claims as before, lease held |
| key held by another run whose lease is not live | takes it over | same | key now under this token |
| token not among open holds | n/a | `NoRunOpenError` | nothing written |
| bound lease lost to another token | `LeaseLostError` | same | nothing written |
| database busy past retry | `StoreBusyError` | same | nothing written |

### Tests

All tests run real code: a real SQLite run database under `tmp_path`, real `DbRunStore`, `DbLeases`, `Lease`,
`DbRunHolds`. The only edges faked are the ones the files already fake (the `_Host` processes and `_clock` in
`test_live_control.py`). No sleep, no wall-clock assertion, nothing in `tests/fakes/`.

Tier: all five are adapter tests (`tests/modules/runstore/adapters/`), because the behavior is the adapters' own
contract over the real database: the token, `acquired_at` and claim rows are database state that only an adapter test
can read directly, and the units under test are adapters. No service or use case exists yet to test at a higher tier
(that is card 1.3).

#### `tests/modules/runstore/adapters/test_live_control.py`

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

#### `tests/modules/runstore/adapters/test_db_run_holds.py`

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

### Review focus (for the planner)

The inputs most likely to bite that the five named tests touch only in part; the plan should fold each into the
named tests above (extra asserts), not add test names beyond the card's:

1. A reclaim called from a context that never held (or holds another run): it must go into the token's hold, never
   into `_current()`'s. Covered by test 3's two calls.
2. A refused reclaim must leave the hold usable, not half-released: covered by test 5's follow-up reclaim and release.
3. A token that was held and released: `NoRunOpenError`, not `KeyError`: covered by test 4.
4. The heartbeat keeps running across a reclaim (no stop, no restart): covered by test 1's thread count.
5. `reclaim(())`, an empty list: every claim of the hold goes, the lease stays. Not named by the card; it follows from
   `replace_claims` (card 1.1 tests it at the row level). No extra test here.

### Out of scope

- The use case `SwapClaims`, `RunRecords.reclaim` in `runs`, the replan that calls it, and any command or controller:
  card 1.3 and later.
- Any change to `DbRunStore.replace_claims` or `DbLeases.replace_claims` (card 1.1, done).
- `_held`'s `KeyError` for `hand_off` and `took_over`: unchanged.
- A reclaim on a hold that was handed off (`DbRunHolds.hand_off`) but not yet released: not specified by this card and
  not tested; no caller does it.
- Anything in `unlit/modules/runstore/domain/`, `unlit/modules/runs/`, `tests/fakes/`, `architecture/`,
  `tests/architecture/`, `ruff.toml`, `tests/recordings/`, `pyproject.toml`, `uv.lock`.

### Stop conditions

- Stop and say so if the swap needs the hold released and taken again: the token must never change.
- Stop and say so if the change passes 300 changed lines (`git diff -M --numstat`); the split would be the `Lease`
  part (`live_control.py` and its tests) and the `DbRunHolds` plus port part.
- Stop and report if an existing test fails; edit no existing assertion.

### Checks inside a step

- `uv run pytest -q tests/modules/runstore/adapters/test_live_control.py tests/modules/runstore/adapters/test_db_run_holds.py`
- `uv run ruff check`
- `uv run xarch check --strict`

The verify step runs the full gate (`uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`).

---

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/runstore/adapters/live_control.py` | Modify | `Lease._liveness()` (shared by `__enter__` and `reclaim`), `Lease.reclaim`, one sentence in the `Lease` docstring |
| `tests/modules/runstore/adapters/test_live_control.py` | Modify (append) | two tests of `Lease.reclaim` |
| `unlit/modules/runstore/adapters/db_run_holds.py` | Modify | `DbRunHolds.reclaim` |
| `unlit/modules/runstore/application/ports/run_holds.py` | Modify | `RunHolds.reclaim` and its contract |
| `tests/modules/runstore/adapters/test_db_run_holds.py` | Modify (append, one import) | three tests of `DbRunHolds.reclaim` |

Task 1 is the `Lease` part; Task 2 is the `DbRunHolds` plus port part. Each is green on its own.

---

### Task 1: `Lease.reclaim` swaps the claims under the same token

**Files:**
- Modify: `unlit/modules/runstore/adapters/live_control.py:1-13` (imports), `:37-59` (class docstring), `:89-109` (`__enter__`), and add two methods after `beat` (`:160-162`)
- Test: `tests/modules/runstore/adapters/test_live_control.py` (append two tests after
  `test_an_adopting_lease_refuses_a_token_that_no_longer_holds_the_run`, which ends at line 687)

**Interfaces:**
- Consumes: `DbRunStore.replace_claims(self, token: str, *, now: datetime, is_live: Callable[[LeaseRow], bool], claims: Iterable[str]) -> None`
  (`unlit/modules/runstore/adapters/db_run_store.py:696`, card 1.1): fenced, `ClaimHeldError` / `LeaseLostError` /
  `StoreBusyError`, nothing written on a refusal, no event.
- Produces: `Lease.reclaim(self, claims: Sequence[str]) -> None`, used by `DbRunHolds.reclaim` in Task 2.
  Private: `Lease._liveness(self) -> tuple[datetime, Callable[[LeaseRow], bool]]`.

Test helpers already in `test_live_control.py` (do not change them): `_store(tmp_path, run_id=RUN_A, *, leases=DbLeases, cls=DbRunStore)`,
`_lease(store, **overrides)` (defaults `clock=_clock()`, `ids=RandomIds()`, `processes=_Host()`),
`_clock(start=0.0, *, step=0.0)` (reads `NOW + start + step * n` seconds on the n-th read), `_at(seconds)`,
`_read_lease(tmp_path) -> LeaseRow | None`, `_held(tmp_path, token) -> list[str]` (keys in key order),
`_with_leases(tmp_path, read)`, `_all_claims(tmp_path) -> list[tuple[str, str, str]]`,
`_heartbeat_threads() -> list[threading.Thread]`, the constants `RUN_A`, `NOW`, `ALWAYS = 10**6`.
`_Host` answers host `build-box`, pid `4242`.

- [ ] **Step 1: Write the two failing tests**

Append to the end of the block of lease tests in `tests/modules/runstore/adapters/test_live_control.py`, directly after
`test_an_adopting_lease_refuses_a_token_that_no_longer_holds_the_run` (insert at line 689, before
`test_an_adopting_lease_whose_first_beat_is_busy_unbinds_the_store_and_keeps_the_handed_off_lease`):

```python
def test_reclaim_swaps_the_claims_under_the_same_token(tmp_path):
    store = _store(tmp_path)
    try:
        with _lease(store, claims=["card:a", "card:b"], clock=_clock(step=1), heartbeat=ALWAYS) as lease:
            before = _read_lease(tmp_path)
            lease.reclaim(["card:b", "card:c"])
            after = _read_lease(tmp_path)
            rows = _with_leases(tmp_path, lambda leases: leases.held_claims(RUN_A, lease.token))
            threads, displaced = len(_heartbeat_threads()), lease.displaced
        released = (_all_claims(tmp_path), _read_lease(tmp_path), _heartbeat_threads())
    finally:
        store.close()

    assert before is not None and after is not None
    assert (after.token, after.acquired_at, after.pid, after.host) == (before.token, before.acquired_at, before.pid, before.host)
    assert (after.token, after.acquired_at, after.pid, after.host) == (lease.token, _at(0), 4242, "build-box")
    assert [(row.key, row.token, row.claimed_at) for row in rows] == [
        ("card:b", lease.token, _at(0)),
        ("card:c", lease.token, _at(1)),
    ]
    assert (threads, displaced) == (1, None)
    assert released == ([], None, [])


def test_an_adopted_lease_reclaims_under_the_token_it_adopted(tmp_path):
    store = _store(tmp_path)
    try:
        with _lease(store, claims=["card:a"]) as first:
            token = first.hand_off()
    finally:
        store.close()
    child = _store(tmp_path)
    try:
        with _lease(child, adopt=token, clock=_clock(100)) as adopted:
            adopted.reclaim(["card:b"])
            seen = (adopted.token, len(_heartbeat_threads()))
            row, held = _read_lease(tmp_path), _held(tmp_path, token)
        after = (_read_lease(tmp_path), _all_claims(tmp_path), _heartbeat_threads())
    finally:
        child.close()

    assert seen == (token, 1)
    assert row is not None and row.token == token
    assert held == ["card:b"]
    assert after == (None, [], [])
```

Why these values: with `_clock(step=1)` and a heartbeat that never fires during the test (`heartbeat=ALWAYS`), the
entry reads the clock once (`_at(0)`: `acquired_at` and both claims), and `reclaim` reads it once more (`_at(1)`):
the kept key `card:b` keeps `_at(0)`, the joined key `card:c` is claimed at `_at(1)`, and `card:a` is gone. The empty
`_all_claims` after the exit proves the exit releases the claims the reclaim left.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/adapters/test_live_control.py -k reclaim`
Expected: 2 failed, each with `AttributeError: 'Lease' object has no attribute 'reclaim'`.

- [ ] **Step 3: Add the `datetime` import to `live_control.py`**

In `unlit/modules/runstore/adapters/live_control.py`, the imports become (one new line, `from datetime import datetime`):

```python
import asyncio
import logging
import threading
from collections.abc import Awaitable, Callable, Sequence
from datetime import datetime
from types import TracebackType
from typing import NoReturn, Protocol, cast
```

- [ ] **Step 4: Move the liveness judgment of `__enter__` into `_liveness` and use it**

Replace the taken branch of `Lease.__enter__` (currently lines 90-103):

```python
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
            self._start_heartbeat(release=True)
```

with:

```python
        if self._adopt is None:
            self.token = self._ids.new().hex
            now, is_live = self._liveness()
            taken = self._store.take_lease(
                token=self.token,
                pid=self._processes.pid() if self._pid is None else self._pid,
                host=self._processes.host() if self._host is None else self._host,
                now=now,
                is_live=is_live,
                claims=self._claims,
            )
            self.displaced = taken.displaced
            self._start_heartbeat(release=True)
```

The `else` (adopt) branch and `return self` stay exactly as they are.

- [ ] **Step 5: Add `reclaim` and `_liveness`**

In `Lease`, directly after `beat` (the method ending `self._store.beat(self.token, self._clock.now())`), add:

```python
    def reclaim(self, claims: Sequence[str]) -> None:
        """Make this lease's claims exactly the keys of `claims`, in one transaction fenced by this lease, with `now`
        read once from the clock and liveness judged as on entry.

        A kept key keeps its `claimed_at`, a new key is claimed at `now`, a key that left is released. The token, the
        lease row, `displaced`, the heartbeat thread and the store's binding do not change. `ClaimHeldError` (another
        run's live lease holds a key), `LeaseLostError` (the bound token no longer holds the run) and `StoreBusyError`
        propagate with nothing changed, and the lease is still held: its exit releases as before.
        """
        now, is_live = self._liveness()
        self._store.replace_claims(self.token, now=now, is_live=is_live, claims=claims)

    def _liveness(self) -> tuple[datetime, Callable[[LeaseRow], bool]]:
        now = self._clock.now()
        here = self._processes.host()
        return now, lambda row: row.is_live(now=now, here=here, pid_alive=self._processes.alive(row.pid))
```

- [ ] **Step 6: Add `reclaim`'s sentence to the `Lease` class docstring**

In the `Lease` class docstring, the sentence

```
    `hand_off()` stops the heartbeat and unbinds the store but releases nothing, for `unlit run --detach`'s child to
    adopt; the exit then does nothing.
```

becomes (one sentence added in front of it, the lines rewrapped to at most 120 characters):

```
    `reclaim(claims)` makes the lease's claims exactly `claims` under the same token, fenced, while the heartbeat goes
    on; the exit then releases the claims held at that moment. `hand_off()` stops the heartbeat and unbinds the store
    but releases nothing, for `unlit run --detach`'s child to adopt; the exit then does nothing.
```

Keep the rest of the docstring word for word.

- [ ] **Step 7: Run the tests to verify they pass, and the file stays green**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/adapters/test_live_control.py`
Expected: all pass, including the two new tests; every existing test passes unedited (the `__enter__` change keeps its
behavior: one clock read, liveness at that `now` against `processes.host()`).

- [ ] **Step 8: Lint and architecture checks**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean. If `no-duplicates` names `_liveness` and another spot, report it; do not loosen the guard.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/runstore/adapters/live_control.py tests/modules/runstore/adapters/test_live_control.py
git commit -m "feat(runstore): a lease swaps its claims under the same token while its heartbeat goes on"
```

(Hand commits on a card branch carry the `Plan-Hash` trailer of the plan commit: copy it from `git log -1 --format=%B`
of the commit that added this plan, and end with the `Co-Authored-By` line the session gives.)

---

### Task 2: `DbRunHolds.reclaim` and `RunHolds.reclaim`: the token chooses the hold

**Files:**
- Modify: `unlit/modules/runstore/application/ports/run_holds.py` (add `reclaim` after `took_over`, which ends at about line 50)
- Modify: `unlit/modules/runstore/adapters/db_run_holds.py` (add `reclaim` after `took_over`, about line 145)
- Test: `tests/modules/runstore/adapters/test_db_run_holds.py` (one import at the top; three tests appended after
  `test_set_holder_records_the_pid_on_the_handed_off_lease`, before `def a_pause_for`)

**Interfaces:**
- Consumes: `Lease.reclaim(self, claims: Sequence[str]) -> None` (Task 1). `DbRunHolds._open: dict[str, _Held]`
  and `self._lock` (existing). `NoRunOpenError()` (`unlit/modules/runstore/domain/errors.py:305`, no arguments, already
  imported in `db_run_holds.py`).
- Produces: `RunHolds.reclaim(self, token: str, claims: Sequence[str]) -> None` and
  `DbRunHolds.reclaim(self, token: str, claims: Sequence[str]) -> None`, for card 1.3's use case.

Test helpers already in `test_db_run_holds.py` (do not change them): the `world` fixture (`World(tmp_path)`: one run
database, `world.repo`, `world.holds: DbRunHolds` over `SystemClock()` and `LocalProcesses()`, `world.leases: DbLeases`),
the constants `RUN`, `OTHER`. Both runs live in the same project (`world.repo`), and every hold is this process's, so
`LocalProcesses` judges each hold's lease live: a key one hold claims refuses the other.

- [ ] **Step 1: Write the three failing tests**

At the top of `tests/modules/runstore/adapters/test_db_run_holds.py`, add `import contextvars` so the imports begin:

```python
import asyncio
import contextvars
import sqlite3
import threading
```

Then insert, directly before `def a_pause_for(world: World) -> None:`:

```python
def keys_of(world: World, run_id: str, token: str) -> list[str]:
    return [row.key for row in world.leases.held_claims(run_id, token)]


def test_reclaim_goes_into_the_hold_the_token_names(world: World) -> None:
    first = world.holds.hold(world.repo, RUN, ("card:c1",))
    second = world.holds.hold(world.repo, OTHER, ("card:c2",))
    world.holds.reclaim(first, ("card:c1", "card:c3"))
    swapped = (keys_of(world, RUN, first), keys_of(world, OTHER, second), world.leases.read_lease(RUN))
    contextvars.Context().run(world.holds.reclaim, second, ("card:c4",))
    from_nowhere = (keys_of(world, RUN, first), keys_of(world, OTHER, second), world.leases.read_lease(OTHER))
    world.holds.release(second, failed=False)
    world.holds.release(first, failed=False)

    assert swapped[:2] == (["card:c1", "card:c3"], ["card:c2"])
    assert swapped[2] is not None and swapped[2].token == first
    assert from_nowhere[:2] == (["card:c1", "card:c3"], ["card:c4"])
    assert from_nowhere[2] is not None and from_nowhere[2].token == second
    assert (keys_of(world, RUN, first), keys_of(world, OTHER, second)) == ([], [])


def test_reclaim_of_a_token_no_hold_has_is_refused(world: World) -> None:
    mine = world.holds.hold(world.repo, RUN, ("card:c1",))
    gone = world.holds.hold(world.repo, OTHER, ("card:c2",))
    world.holds.release(gone, failed=False)
    with pytest.raises(NoRunOpenError):
        world.holds.reclaim("not-a-token", ("card:c1",))
    with pytest.raises(NoRunOpenError):
        world.holds.reclaim(gone, ("card:c9",))
    kept = (keys_of(world, RUN, mine), keys_of(world, OTHER, gone), world.leases.read_lease(OTHER))
    world.holds.release(mine, failed=False)

    assert kept == (["card:c1"], [], None)


def test_a_refused_reclaim_keeps_the_holds_claims(world: World) -> None:
    mine = world.holds.hold(world.repo, RUN, ("card:c1",))
    theirs = world.holds.hold(world.repo, OTHER, ("card:c2",))
    with pytest.raises(ClaimHeldError) as refused:
        world.holds.reclaim(mine, ("card:c1", "card:c2"))
    kept = (keys_of(world, RUN, mine), keys_of(world, OTHER, theirs))
    world.holds.reclaim(mine, ("card:c5",))
    followed = keys_of(world, RUN, mine)
    world.holds.release(mine, failed=False)
    after = (keys_of(world, RUN, mine), world.leases.read_lease(RUN))
    world.holds.release(theirs, failed=False)

    assert (refused.value.key, refused.value.holder.run_id) == ("card:c2", OTHER)
    assert kept == (["card:c1"], ["card:c2"])
    assert followed == ["card:c5"]
    assert after == ([], None)
```

What each pins:
- The first `reclaim` in test 1 runs from the test's own context, whose newest hold is `second`: the token `first`,
  not the context, chooses. The second runs in a fresh empty `contextvars.Context()`, which never held: it still goes
  into `second`. `RUN`'s claims are untouched by it.
- Test 2: an unknown token and a released one both raise `NoRunOpenError` (a `KeyError` would fail the
  `pytest.raises`), with nothing written: `mine` keeps `card:c1`, `gone` left no claim and no lease.
- Test 3: the refusal names `card:c2` and `OTHER`; `mine` keeps `card:c1`, `theirs` keeps `card:c2`; `mine` stays open
  and usable (the next reclaim succeeds), and its release frees all of it.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/adapters/test_db_run_holds.py -k reclaim`
Expected: 3 failed, each with `AttributeError: 'DbRunHolds' object has no attribute 'reclaim'`. (Test 1's holds stay
open when it fails; the test's `tmp_path` database is thrown away and the heartbeat threads are daemons, so no other
test is affected.)

- [ ] **Step 3: Add `reclaim` to the `RunHolds` port**

In `unlit/modules/runstore/application/ports/run_holds.py`, directly after `took_over`:

```python
    def took_over(self, token: str) -> LeaseRow | None:
        """The lease the open hold `token` displaced when it was taken, or `None`."""
        ...
```

add:

```python
    def reclaim(self, token: str, claims: Sequence[str]) -> None:
        """Make the claims of the open hold `token` exactly the keys of `claims`, in one step under its lease,
        whichever context calls; the token, the lease and its heartbeat do not change. `ClaimHeldError` for the first
        key, in the order given, another run's live lease holds, and `LeaseLostError` once the hold's lease is lost:
        nothing changed. `NoRunOpenError` for a token no open hold has."""
        ...
```

`Sequence` is already imported there (`from collections.abc import Awaitable, Callable, Mapping, Sequence`).

- [ ] **Step 4: Add `reclaim` to `DbRunHolds`**

In `unlit/modules/runstore/adapters/db_run_holds.py`, directly after `took_over`:

```python
    def took_over(self, token: str) -> LeaseRow | None:
        """The lease row the open hold `token` displaced, or `None`."""
        return self._held(token).lease.displaced
```

add:

```python
    def reclaim(self, token: str, claims: Sequence[str]) -> None:
        """`Lease.reclaim(claims)` on the open hold `token`, whichever context calls; the calling context's holds play
        no part, and the other holds are untouched. `NoRunOpenError` with nothing written for a token no open hold has;
        the lease's refusals propagate unchanged."""
        with self._lock:
            held = self._open.get(token)
        if held is None:
            raise NoRunOpenError()
        held.lease.reclaim(claims)
```

The lock is held only for the lookup, so a reclaim's database transaction never blocks `hold`, `release` or another
hold's journal write. `_held` is not changed (it keeps raising `KeyError` for `hand_off` and `took_over`).
`Sequence` and `NoRunOpenError` are already imported in this file.

- [ ] **Step 5: Run the tests to verify they pass, and both files stay green**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/adapters/test_live_control.py tests/modules/runstore/adapters/test_db_run_holds.py`
Expected: all pass, the three new tests included.

- [ ] **Step 6: Lint, architecture checks and size**

Run: `uv run ruff check && uv run xarch check --strict && git diff -M --numstat HEAD~1`
Expected: ruff and xarch clean. The card's two commits together (`git diff -M --numstat` against the plan commit)
stay well under 300 lines (about 150).

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runstore/application/ports/run_holds.py unlit/modules/runstore/adapters/db_run_holds.py tests/modules/runstore/adapters/test_db_run_holds.py
git commit -m "feat(runstore): a hold swaps its own claims by token, from any context"
```

(With the `Plan-Hash` trailer and the `Co-Authored-By` line, as in Task 1.)

---

## Self-review against the spec

**Spec coverage.**

| Spec item | Where |
|---|---|
| `Lease.reclaim` 1 (calls `replace_claims` with one `now`, `__enter__`'s judgment) | Task 1 Step 5 |
| `Lease.reclaim` 2 (one private helper for both; `__enter__` unchanged; existing tests unedited) | Task 1 Steps 4, 5, 7 |
| `Lease.reclaim` 3 (claims exactly the keys; kept `claimed_at`, new at `now`, left gone) | Task 1 test 1 (`rows` with `claimed_at`) |
| `Lease.reclaim` 4 (row, token, `displaced`, heartbeat, binding untouched) | Task 1 test 1 (row fields, `displaced`, thread count); Step 5 touches none of them |
| `Lease.reclaim` 5 (refusals propagate; lease still held) | Task 1 Step 5 (no `try`); Task 2 test 3 (`ClaimHeldError`, then a reclaim and a release) |
| `Lease.reclaim` 6 (adopted lease) | Task 1 test 2 |
| `Lease.reclaim` 7 (exit releases by token, the claims held then) | Task 1 tests 1 and 2 (`[]` claims after the exit); `__exit__` unchanged |
| `Lease.reclaim` 8 (class docstring sentence; method docstring) | Task 1 Steps 5, 6 |
| `DbRunHolds.reclaim` 1 (lookup under lock; `NoRunOpenError`, not `KeyError`) | Task 2 Step 4; test 2 |
| `DbRunHolds.reclaim` 2 (lease call outside the lock) | Task 2 Step 4 |
| `DbRunHolds.reclaim` 3 (token only; any context) | Task 2 test 1 (both calls) |
| `DbRunHolds.reclaim` 4 (other holds untouched) | Task 2 test 1 (`RUN` unchanged by the second call), test 3 (`theirs` keeps `card:c2`) |
| `DbRunHolds.reclaim` 5 (`_held` unchanged) | Task 2 Step 4 |
| `DbRunHolds.reclaim` 6, 7 (refusals propagate; docstring) | Task 2 Step 4; test 3 |
| `RunHolds.reclaim` contract | Task 2 Step 3 |
| Error table: other run live → `ClaimHeldError` | Task 2 test 3 |
| Error table: other run not live → taken over | `replace_claims` (card 1.1 tests it); no new test named by the spec |
| Error table: token not open → `NoRunOpenError` | Task 2 test 2 |
| Error table: lease lost → `LeaseLostError`; busy → `StoreBusyError` | propagate from `replace_claims` unchanged (card 1.1 tests them); no new test named by the spec |
| Tests 1-5 by name | Task 1 (1, 2), Task 2 (3, 4, 5) |

**Placeholder scan.** No "TBD", no "similar to", every code step has its code.

**Type consistency.** `Lease.reclaim(claims: Sequence[str]) -> None` (Task 1) is what `DbRunHolds.reclaim` calls
(Task 2); `RunHolds.reclaim(token: str, claims: Sequence[str]) -> None` matches `DbRunHolds.reclaim`. `_liveness()`
answers `tuple[datetime, Callable[[LeaseRow], bool]]`, which is what `take_lease` and `replace_claims` take as `now`
and `is_live`.

**Review Focus.** Each of the five lines names the test in its owning task; all are asserts inside the five tests the
spec names, plus one helper `keys_of` in `test_db_run_holds.py` (a helper, not a test).
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 65d627a9 -->
