# 1.3 runstore: the use case SwapClaims

Card `a61322a0`, plan key `live-board-3/swap-claims` (plan card 2.3). Kind: behavior. About 200 counted lines, code
and tests together. Blocked by card 1.2 (`ed607940`), which added `RunHolds.reclaim` and `DbRunHolds.reclaim`.

## Goal

`RunstoreController.swap_claims` makes the claims of an open hold exactly the ones asked for, or says who holds one
of them. The hold is named by its token; nothing else about the hold changes.

## Inherited constraints

Parent design: `docs/superpowers/specs/2026-12-28-live-board-3-design.md` on branch `docs/live-board-3-spec`.

- `R-CLAIMS` (design line 222): when a replan is accepted, the run's claims become those of the new plan and of the
  cards it took, in one step under its lease. A card another live run holds refuses the plan, naming the card and the
  run.
- D8 (design lines 395-406): "`runstore` gains one use case, `SwapClaims(token, claims)`: in one write transaction,
  fenced by the hold's lease, the claims of the hold become exactly `claims`; when another run's live lease holds one
  of them, nothing changes and the answer is `ClaimHeld` with the holder." "The hold is named by its token, not by
  the calling context." Rejected there: releasing the hold and taking a new one, because the token would change.
- 6.4 (design lines 734-739): a swap releases the keys that left, takes the keys that joined, and a key that stays
  keeps its row.
- Plan card 2.3 (plan `docs/superpowers/plans/2026-12-28-live-board-3.md`, `### Card 2.3`): the same behavior as this
  card. Where they differ, the card is right.
- Plan, "Rules for every card" (plan lines 45-75): gates green with the card alone; at most about 300 changed lines
  and ten files; `xarch where` before a new file; no `#` comments; contract-only docstrings, updated for every method
  whose contract changes; tests run real code wired by `bootstrap/`, only edges faked, nothing added to
  `tests/fakes/`; guards `dead-code.untested`, `pass-through`, `no-duplicates`, `private-imports`, and
  `scenario-coverage` (plan line 65: "a `...Result` union of a contract with no table test").
- `CLAUDE.md` "Rules for every card" and the card's safety rules: nothing stored changes shape (no field, table,
  column, migration, event kind, run status, command, option or exit code); no sleep and no wall-clock assertion;
  temporary files only through `tmp_path` or `tempfile`; never edit `_REFUSED`, `architecture/`,
  `tests/architecture/`, `ruff.toml`, `tests/recordings/`, `unlit/modules/runstore/domain/`.

## What exists (from the explore step)

- `RunHolds.reclaim(token, claims)` (`unlit/modules/runstore/application/ports/run_holds.py:50`) and
  `DbRunHolds.reclaim` (`unlit/modules/runstore/adapters/db_run_holds.py:132`). Contract: the claims of the open hold
  `token` become exactly `claims`, in one step under its lease, whichever context calls; token, lease and heartbeat
  unchanged. `ClaimHeldError(key, holder)` for the first key, in the order given, another run's live lease holds, and
  `LeaseLostError` once the lease is lost: nothing changed in either case. `NoRunOpenError()` for a token no open hold
  has, nothing written.
- `NoRunOpenError` (`unlit/modules/runstore/domain/errors.py:305`) takes no arguments; its text is fixed.
- `RunstoreController.hold_run` (`unlit/modules/runstore/application/controller.py:308`) already maps
  `ClaimHeldError` to `ClaimHeld(ClaimEntry(error.key, holder_entry(error.holder)))` and `_REFUSED` to
  `HoldRefused(_kind(error), str(error))`. `ClaimHeldError`, `NoRunOpenError`, `_kind`, `holder_entry` and
  `ClaimEntry` are already imported in the controller.
- `HoldService.release` and `HoldService.hand_off` already forward a token to the port without locating a repository.
- `xarch where tests/modules/runstore/application/test_swap_claims.py`: integration tier, mirrors
  `application/controller.py`; it may import the module's `domain/` and `contract/`, `bootstrap/`, and
  `tests/fakes/`; test code only from `tests/modules/runstore/`.

## Behavior

### Contract: `SwapClaims` (`unlit/modules/runstore/contract/commands.py`)

`@dataclass(frozen=True) class SwapClaims` with fields `token: str` and `claims: tuple[str, ...]`, in that order, no
defaults. Placed beside `HoldRun`. Docstring, contract only: make the claims of the open hold `token` exactly the
keys of `claims`, under the same token and lease.

### Contract: results (`unlit/modules/runstore/contract/results.py`)

1. `@dataclass(frozen=True) class ClaimsSwapped` with no fields. Docstring: the hold's claims are now exactly the
   keys asked for, under the same token.
2. `SwapClaimsResult = ClaimsSwapped | ClaimHeld | HoldRefused`, placed after `HoldRunResult`.
3. `ClaimHeld`'s docstring widens to cover both uses: another run's live lease holds `claim`, a key the hold asked
   for; nothing was taken or written, and a hold already open keeps its claims as they were.
4. `HoldRefused`'s docstring widens to cover both uses: the store refused the hold or its swap, nothing was taken and
   an open hold's claims are as they were; `kind` is the refusing error's class name, `message` its text.
5. No field of `ClaimHeld` or `HoldRefused` changes; `HoldRunResult` is unchanged.

### Contract exports (`unlit/modules/runstore/contract/__init__.py`)

`SwapClaims`, `ClaimsSwapped` and `SwapClaimsResult` are imported in the matching blocks and listed in `__all__`, in
the file's alphabetical order.

### `HoldService.reclaim(self, cmd: SwapClaims) -> None` (`application/services/hold_service.py`)

Calls `self._reader.reclaim(cmd.token, cmd.claims)`. No repository is located: the token names the hold. The port's
exceptions propagate unchanged. Docstring, contract only: make the command's hold's claims the command's keys; the
port's refusals propagate.

### `RunstoreController.swap_claims(self, cmd: SwapClaims) -> SwapClaimsResult` (`application/controller.py`)

Placed after `hold_run`. Calls `self._holds.reclaim(cmd)` and answers:

| Condition | Answer | State after |
|---|---|---|
| the swap succeeds | `ClaimsSwapped()` | claims are exactly `cmd.claims`; token unchanged |
| another run's live lease holds a key of `cmd.claims` | `ClaimHeld(ClaimEntry(key, holder_entry(holder)))` for the first such key in the order given | claims as they were |
| `cmd.token` names no open hold | `HoldRefused("NoRunOpenError", str(error))` | nothing written |
| a store refusal of `_REFUSED` (busy, schema, columns, read, ...) | `HoldRefused(_kind(error), str(error))` | claims as they were |
| the hold's lease is lost (`LeaseLostError`, a `BaseException`) | propagates | claims as they were |
| any other exception | propagates | as the port leaves it |

- `NoRunOpenError` is caught in this method beside `_REFUSED` (for example `except (*_REFUSED, NoRunOpenError)`);
  `_REFUSED` itself is not edited.
- The `ClaimHeldError` handler comes before the refusal handler, as in `hold_run`.
- Docstring, contract only, in the style of `hold_run`'s: the rows of the table above.

## Out of scope

- `runs`: `RunRecords.reclaim` and its adapter over this use case are card 1.4. The replan that calls it is a later
  story.
- `LeaseLostError` at this tier: it propagates untouched, and the adapter tests of card 1.2 prove when it is raised.
  Losing a live lease from inside an integration test would need a second writer racing the heartbeat; not done here.
- No change to `_REFUSED`, `hold_run`, `HoldRun`, the port, the adapters, or anything stored.
- No change to `tests/fakes/`, `test_hold_run.py`, `test_find_live_claim.py` or any other existing test.

## Tests

One new file, `tests/modules/runstore/application/test_swap_claims.py`, module docstring `"""Use case: swap a
hold's claims."""`.

Tier: integration (`tests/modules/runstore/application/`). Why: the card's deliverable is one controller use case and
its three result variants; `xarch where` says this tier "proves one `Result` variant per path, driven through the
controller", over the real controller and real adapters as `bootstrap/` wires them (`wired`, `controller` from
`tests/modules/runstore/application/wired.py`). The `scenario-coverage` guard
(`architecture/unlit/unlit.yaml:367-372`) asks exactly this: `SwapClaimsResult` in the contract needs
`test_swap_claims.py` in the integration tier with a table whose columns are `given, when, then`. The adapter
behavior beneath (row shapes, heartbeat, fencing) is proven by card 1.2's adapter tests and is not re-tested here.

Edges faked: only those `wired` already fakes (processes' `alive` and host, the clock at `NOW`, ids). No sleep, no
wall-clock assertion, nothing new in `tests/fakes/`.

### Helpers in the file

- Constants and imports from `tests.fakes.edges` (`HERE`, `NOW`, `REPO`) and
  `tests.modules.runstore.application.wired` (`controller`, `wired`).
- `elsewhere(run_id, claims=(), host="elsewhere", pid=77)`: as `test_hold_run.py`'s helper of the same name, it
  builds `wired(host=host, now=NOW)`, spends `SPENT_IDS = 1000` ids from `program.fakes.ids.new()` so its token
  differs from the test's, holds `run_id` with `claims` in `REPO`, sets `pid` as the lease's holder, hands the hold
  off and releases the handed-off hold, so another host's live lease on `run_id` holds `claims`. Asserts each step's
  result.
- A row driver that builds the runstore for the row (`controller(alive={77: True, os.getpid(): True})`), holds `r1`
  with the row's first claims, runs `swap_claims(when)` (for the `refused` row, without a hold), reads what the row
  observes, and releases every hold it took in a `try/finally`, so no row leaks a lease into the next.
- If `no-duplicates` bites between this `elsewhere` and the copies in `test_hold_run.py` or
  `test_find_live_claim.py`, stop and report (the card forbids editing those files).

### The table: `test_swap_claims_result(given, when, then)`

`@pytest.mark.parametrize("given, when, then", [...])` with one `pytest.param(..., id=...)` per row. `given` is the
state before the swap (another run's claims, the hold's own claims), `when` the `SwapClaims` (its token filled in
from the hold the driver takes, or a fixed string for the refused row), `then` a tuple of the result and what real
reads give back afterwards. The driver returns the same tuple shape, and the test asserts `driver(given, when) ==
then`.

1. `swapped`. Given: no other run; `r1` holds `("card:c1", "branch:b")`. When: `SwapClaims(<r1's token>,
   ("card:c2", "branch:b"))`. Then:
   - the result is `ClaimsSwapped()`;
   - `card:c1` is free for another run: `hold_run(HoldRun(REPO, "r2", ("card:c1",)))` answers `RunHeld` (released at
     once);
   - `card:c2` is held by `r1`: `find_live_claim(FindLiveClaim(REPO, ("card:c2",), None))` answers
     `ClaimFound(ClaimEntry("card:c2", HolderEntry("r1", os.getpid(), HERE, NOW)))`;
   - the token is the same: `release_run(ReleaseRun(<the token held before the swap>))` answers `Applied()`, and
     afterwards `find_live_claim` for `card:c2` answers `ClaimFound(None)` (the release by that token freed the
     swapped claim).
2. `claim held`. Given: `elsewhere("r9", ("card:c2",))`; `r1` holds `("card:c1",)`. When: `SwapClaims(<r1's token>,
   ("card:c1", "card:c2"))`. Then:
   - the result is `ClaimHeld(ClaimEntry("card:c2", HolderEntry("r9", 77, "elsewhere", NOW)))`;
   - the hold's claims are as they were: `find_live_claim(FindLiveClaim(REPO, ("card:c1",), None))` answers
     `ClaimFound(ClaimEntry("card:c1", HolderEntry("r1", os.getpid(), HERE, NOW)))`, and `card:c2` is still `r9`'s.
3. `refused`. Given: no hold. When: `SwapClaims("no such token", ("card:c1",))`. Then:
   - the result is `HoldRefused("NoRunOpenError", str(NoRunOpenError()))`, the expected text built from
     `unlit.modules.runstore.domain.errors.NoRunOpenError` (the tier may import `domain/`), not copied;
   - nothing was claimed: `find_live_claim` for `card:c1` answers `ClaimFound(None)`.

Each row asserts the result and the reads together in one comparison, so a failure shows the whole observed state.

### Existing tests

`uv run pytest -q tests/modules/runstore/application/test_swap_claims.py
tests/modules/runstore/application/test_hold_run.py` stays green; `test_hold_run.py` proves the widened docstrings
changed no behavior of `hold_run`. No existing assertion is edited.

## Review focus for the planner

The cases the table does not cover but a caller will meet; the planner adds a test for each where it fits the card's
size, otherwise notes why not.

1. A swap to the same keys in another order: answers `ClaimsSwapped()` and the hold still holds each key once, under
   the same holder.
2. A swap to `()`: answers `ClaimsSwapped()` and every claim of the hold is free; the lease stays held (release by the
   same token still answers `Applied()`).
3. A token that was held and then released: `HoldRefused("NoRunOpenError", ...)`, never a `KeyError`.
4. A key held by another run whose lease is not live (its pid dead in `alive`): the swap takes it over and answers
   `ClaimsSwapped()`, not `ClaimHeld`.
5. `ClaimHeld` names the first held key in the order given when two keys are held by others.

## Stop conditions

- `scenario-coverage` asks for a file or a row this card does not name.
- `no-duplicates` requires editing another test file.
- The change passes 300 changed lines (`git diff -M --numstat`). The split would be: contract and service (with the
  table's `refused` row) first, the controller's `ClaimHeld` and `swapped` rows second.
- An existing test fails.
