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

---

# 1.3 runstore: the use case SwapClaims Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `RunstoreController.swap_claims(SwapClaims(token, claims))` makes the claims of the open hold `token` exactly
`claims`, answering `ClaimsSwapped()`, `ClaimHeld(...)` or `HoldRefused(...)`.

**Architecture:** One new command (`SwapClaims`), one new result (`ClaimsSwapped`) and one new union
(`SwapClaimsResult`) in the runstore contract; `HoldService.reclaim` forwards the token and keys to the existing port
method `RunHolds.reclaim` (card 1.2); the controller maps the port's exceptions to results exactly like `hold_run`.
One new integration test file drives the real controller wired by `bootstrap/`.

**Tech Stack:** Python 3, frozen dataclasses, pytest (parametrized `given, when, then` tables), `uv`.

**Spec:** `docs/superpowers/specs/1-3-runstore-the-use-a61322a0.md` (copied in full above this line).

## Global Constraints

- At most about 300 changed lines (code and tests, `git diff -M --numstat`) and ten files; this plan touches five.
- No `#` comments in `unlit/` or `tests/` (guard `no-comments`); tool directives such as `# noqa` stay allowed.
- Docstrings state the contract only (what a caller can rely on), not history or implementation.
- Nothing stored changes shape: no field, table, column, migration, event kind, run status, command, option or exit
  code.
- Never edit `_REFUSED`, `architecture/`, `tests/architecture/`, `ruff.toml`, `tests/recordings/`,
  `unlit/modules/runstore/domain/`, `tests/fakes/`, or any existing test file.
- No sleep and no wall-clock assertion; temporary files only through `tmp_path` or `tempfile` (the `wired` helper
  already does this).
- Ruff line length is 140.
- Gates (the verify step runs them; do not run the whole suite yourself): `uv run pytest -q -n 4`, `uv run ruff check`,
  `uv run xarch check --strict`. In this card's steps run only the two named test files.
- Stop and report (do not work around) if: `scenario-coverage` asks for a file or row this card does not name;
  `no-duplicates` requires editing another test file; the change passes 300 changed lines; an existing test fails.

## Review Focus

1. A swap to the same keys in another order: `ClaimsSwapped()`, and each key is still held by the hold, under the same
   holder; the release by the same token frees both. (Task 2, `test_a_swap_to_the_same_keys_in_another_order_keeps_each_key`.)
2. A swap to `()`: `ClaimsSwapped()`, every claim of the hold is free, the lease is still shown as held and the
   release by the same token answers `Applied()`. (Task 2, `test_a_swap_to_no_keys_frees_every_claim_and_keeps_the_lease`.)
3. A token that was held and then released: `HoldRefused("NoRunOpenError", ...)`, never a `KeyError`, nothing
   claimed. (Task 2, `test_a_released_token_is_refused_and_claims_nothing`.)
4. A key held by another run whose lease is not live (a lease of this host whose pid `alive` reports dead): the swap
   takes it over and answers `ClaimsSwapped()`. (Task 2, `test_a_key_whose_holder_is_not_live_is_taken_over`.)
5. Two keys held by others: `ClaimHeld` names the first in the order given, whichever order that is.
   (Task 2, `test_claim_held_names_the_first_held_key_in_the_order_given`.)

---

### Task 1: The use case `SwapClaims`, its contract and its result table

**Files:**
- Modify: `unlit/modules/runstore/contract/commands.py` (add `SwapClaims` after `HoldRun`, line ~141)
- Modify: `unlit/modules/runstore/contract/results.py:231-247` (widen `ClaimHeld` and `HoldRefused` docstrings; add
  `ClaimsSwapped` and `SwapClaimsResult` after `HoldRunResult`)
- Modify: `unlit/modules/runstore/contract/__init__.py` (imports and `__all__`)
- Modify: `unlit/modules/runstore/application/services/hold_service.py` (add `reclaim`)
- Modify: `unlit/modules/runstore/application/controller.py` (imports; add `swap_claims` after `hold_run`, line ~319)
- Create: `tests/modules/runstore/application/test_swap_claims.py`

**Interfaces:**
- Consumes (card 1.2, already on this branch): `RunHolds.reclaim(self, token: str, claims: Sequence[str]) -> None`
  (`unlit/modules/runstore/application/ports/run_holds.py:50`), raising `ClaimHeldError(key, holder)`,
  `LeaseLostError`, `NoRunOpenError()` or a store refusal. In the controller, already imported:
  `ClaimHeldError`, `NoRunOpenError`, `_REFUSED`, `_kind`, `holder_entry`, `ClaimEntry`, `ClaimHeld`, `HoldRefused`.
- Produces:
  - `unlit.modules.runstore.contract.SwapClaims(token: str, claims: tuple[str, ...])` (frozen dataclass, no defaults)
  - `unlit.modules.runstore.contract.ClaimsSwapped()` (frozen dataclass, no fields)
  - `unlit.modules.runstore.contract.SwapClaimsResult = ClaimsSwapped | ClaimHeld | HoldRefused`
  - `HoldService.reclaim(self, cmd: SwapClaims) -> None`
  - `RunstoreController.swap_claims(self, cmd: SwapClaims) -> SwapClaimsResult`
  - In `tests/modules/runstore/application/test_swap_claims.py`: helpers `elsewhere(...)`, `_found(runstore, *keys)`,
    `_held_at_once(runstore, cmd)`, `_swap(given, when)` and constants `ME`, `NINE`, `HELD` that Task 2 reuses.

- [ ] **Step 1: Write the failing test file**

Create `tests/modules/runstore/application/test_swap_claims.py` with exactly:

```python
"""Use case: swap a hold's claims."""
import os
from dataclasses import replace

import pytest

from tests.fakes.edges import HERE, NOW, REPO
from tests.modules.runstore.application.wired import controller, wired
from unlit.modules.runstore.contract import (
    Applied,
    ClaimEntry,
    ClaimFound,
    ClaimHeld,
    ClaimsSwapped,
    FindLiveClaim,
    HandOffRun,
    HolderEntry,
    HoldRefused,
    HoldRun,
    ReleaseRun,
    RunHeld,
    SetLeaseHolder,
    SwapClaims,
)
from unlit.modules.runstore.domain.errors import NoRunOpenError

HELD = "a token"
ME = HolderEntry("r1", os.getpid(), HERE, NOW)
NINE = HolderEntry("r9", 77, "elsewhere", NOW)
NO_RUN_OPEN = HoldRefused("NoRunOpenError", str(NoRunOpenError()))

SPENT_IDS = 1000


def elsewhere(run_id, claims=(), host="elsewhere", pid=77, now=NOW, alive=None):
    program = wired(host=host, now=now, alive=alive)
    for _ in range(SPENT_IDS):
        program.fakes.ids.new()
    runstore = program.runstore
    hold = runstore.hold_run(HoldRun(REPO, run_id, claims))
    assert isinstance(hold, RunHeld), hold
    assert runstore.set_lease_holder(SetLeaseHolder(REPO, run_id, hold.token, pid)) == Applied()
    assert runstore.hand_off_run(HandOffRun(hold.token)) == Applied()
    assert runstore.release_run(ReleaseRun(hold.token)) == Applied()


def _found(runstore, *keys):
    return tuple(runstore.find_live_claim(FindLiveClaim(REPO, (key,), None)) for key in keys)


def _held_at_once(runstore, cmd):
    result = runstore.hold_run(cmd)
    if isinstance(result, RunHeld):
        runstore.release_run(ReleaseRun(result.token))
        return RunHeld(HELD)
    return result


def _swap(given, when):
    others, own = given
    if others is not None:
        elsewhere("r9", others)
    runstore = controller(alive={77: True, os.getpid(): True})
    hold = None if own is None else runstore.hold_run(HoldRun(REPO, "r1", own))
    assert hold is None or isinstance(hold, RunHeld), hold
    try:
        return runstore.swap_claims(when if hold is None else replace(when, token=hold.token))
    finally:
        if hold is not None:
            runstore.release_run(ReleaseRun(hold.token))


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        (None, ("card:c1", "branch:b")),
        SwapClaims(HELD, ("card:c2", "branch:b")),
        ClaimsSwapped(),
        id="swapped",
    ),
    pytest.param(
        (("card:c2",), ("card:c1",)),
        SwapClaims(HELD, ("card:c1", "card:c2")),
        ClaimHeld(ClaimEntry("card:c2", NINE)),
        id="claim held",
    ),
    pytest.param(
        (None, None),
        SwapClaims("no such token", ("card:c1",)),
        HoldRefused("NoRunOpenError", str(NoRunOpenError())),
        id="refused",
    ),
])
def test_swap_claims_result(given, when, then):
    assert _swap(given, when) == then


def test_a_swap_replaces_the_claims_and_keeps_the_token() -> None:
    runstore = controller(alive={os.getpid(): True})
    hold = runstore.hold_run(HoldRun(REPO, "r1", ("card:c1", "branch:b")))
    assert isinstance(hold, RunHeld), hold
    try:
        swapped = runstore.swap_claims(SwapClaims(hold.token, ("card:c2", "branch:b")))
        found = _found(runstore, "card:c1", "card:c2")
        other = _held_at_once(runstore, HoldRun(REPO, "r2", ("card:c1",)))
    finally:
        released = runstore.release_run(ReleaseRun(hold.token))
    assert (swapped, found, other, released, _found(runstore, "card:c2")) == (
        ClaimsSwapped(),
        (ClaimFound(None), ClaimFound(ClaimEntry("card:c2", ME))),
        RunHeld(HELD),
        Applied(),
        (ClaimFound(None),),
    )


def test_a_held_key_leaves_the_claims_as_they_were() -> None:
    elsewhere("r9", ("card:c2",))
    runstore = controller(alive={77: True, os.getpid(): True})
    hold = runstore.hold_run(HoldRun(REPO, "r1", ("card:c1",)))
    assert isinstance(hold, RunHeld), hold
    try:
        runstore.swap_claims(SwapClaims(hold.token, ("card:c1", "card:c2")))
        found = _found(runstore, "card:c1", "card:c2")
    finally:
        runstore.release_run(ReleaseRun(hold.token))
    assert found == (ClaimFound(ClaimEntry("card:c1", ME)), ClaimFound(ClaimEntry("card:c2", NINE)))


def test_a_swap_of_no_hold_claims_nothing() -> None:
    runstore = controller(alive={os.getpid(): True})
    runstore.swap_claims(SwapClaims("no such token", ("card:c1",)))
    assert _found(runstore, "card:c1") == (ClaimFound(None),)


def test_a_swap_replaces_the_claims_and_keeps_the_token() -> None:
    runstore = controller(alive={os.getpid(): True})
    hold = runstore.hold_run(HoldRun(REPO, "r1", ("card:c1", "branch:b")))
    assert isinstance(hold, RunHeld), hold
    try:
        swapped = runstore.swap_claims(SwapClaims(hold.token, ("card:c2", "branch:b")))
        found = _found(runstore, "card:c1", "card:c2")
        other = _held_at_once(runstore, HoldRun(REPO, "r2", ("card:c1",)))
    finally:
        released = runstore.release_run(ReleaseRun(hold.token))
    assert (swapped, found, other, released, _found(runstore, "card:c2")) == (
        ClaimsSwapped(),
        (ClaimFound(None), ClaimFound(ClaimEntry("card:c2", ME))),
        RunHeld(HELD),
        Applied(),
        (ClaimFound(None),),
    )


def test_a_held_key_leaves_the_claims_as_they_were() -> None:
    elsewhere("r9", ("card:c2",))
    runstore = controller(alive={77: True, os.getpid(): True})
    hold = runstore.hold_run(HoldRun(REPO, "r1", ("card:c1",)))
    assert isinstance(hold, RunHeld), hold
    try:
        runstore.swap_claims(SwapClaims(hold.token, ("card:c1", "card:c2")))
        found = _found(runstore, "card:c1", "card:c2")
    finally:
        runstore.release_run(ReleaseRun(hold.token))
    assert found == (ClaimFound(ClaimEntry("card:c1", ME)), ClaimFound(ClaimEntry("card:c2", NINE)))


def test_a_swap_of_no_hold_claims_nothing() -> None:
    runstore = controller(alive={os.getpid(): True})
    runstore.swap_claims(SwapClaims("no such token", ("card:c1",)))
    assert _found(runstore, "card:c1") == (ClaimFound(None),)
```

The `scenario-coverage` guard reads the `then` column of the table: each row's `then` must start with a result variant
(`ClaimsSwapped()`, `ClaimHeld(...)` or `HoldRefused(...)`), so a tuple of the result and reads is refused (`row
'swapped' names no variant in its then column`). The table therefore asserts the swap's result only, and the state the
spec lists for each row is asserted by the three tests that follow it: `test_a_swap_replaces_the_claims_and_keeps_the_token`
(`swapped`: `card:c1` free for `r2`, `card:c2` held by `r1`, the release by the token held before the swap answers
`Applied()` and then frees `card:c2`, which proves the token did not change),
`test_a_held_key_leaves_the_claims_as_they_were` (`claim held`) and `test_a_swap_of_no_hold_claims_nothing` (`refused`).

`given` is `(others, own)`: `others` are the claims run `r9` holds on host `elsewhere` (pid 77) under a live lease, or
`None` for no other run; `own` the claims `r1` holds before the swap, or `None` for no hold. In `when`, the token
`HELD` is replaced by the hold's real token; the `refused` row has no hold and its token is sent as written.

- [ ] **Step 2: Run the test to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_swap_claims.py`
Expected: collection error, `ImportError: cannot import name 'ClaimsSwapped' from 'unlit.modules.runstore.contract'`.

- [ ] **Step 3: Add the command `SwapClaims`**

In `unlit/modules/runstore/contract/commands.py`, directly after the `HoldRun` class (which ends with
`claims: tuple[str, ...] = ()`) and before `@dataclass(frozen=True)\nclass AdoptRun:`, insert:

```python
@dataclass(frozen=True)
class SwapClaims:
    """Make the claims of the open hold `token` exactly the keys of `claims`, under the same token and lease."""

    token: str
    claims: tuple[str, ...]
```

Keep two blank lines before and after the class.

- [ ] **Step 4: Add the results and widen the docstrings**

In `unlit/modules/runstore/contract/results.py`, replace this block:

```python
@dataclass(frozen=True)
class ClaimHeld:
    """Another run's live lease holds a claim of the hold, `claim`; nothing was taken or written."""

    claim: ClaimEntry


@dataclass(frozen=True)
class HoldRefused:
    """The store refused the hold and nothing was taken: `kind` is the refusing error's class name, `message` its
    text."""

    kind: str
    message: str


HoldRunResult = RunHeld | LeaseHeld | ClaimHeld | HoldRefused
```

with:

```python
@dataclass(frozen=True)
class ClaimHeld:
    """Another run's live lease holds `claim`, a key the hold asked for; nothing was taken or written, and a hold
    already open keeps its claims as they were."""

    claim: ClaimEntry


@dataclass(frozen=True)
class HoldRefused:
    """The store refused the hold or its swap; nothing was taken and an open hold's claims are as they were: `kind` is
    the refusing error's class name, `message` its text."""

    kind: str
    message: str


HoldRunResult = RunHeld | LeaseHeld | ClaimHeld | HoldRefused


@dataclass(frozen=True)
class ClaimsSwapped:
    """The hold's claims are now exactly the keys asked for, under the same token."""


SwapClaimsResult = ClaimsSwapped | ClaimHeld | HoldRefused
```

- [ ] **Step 5: Export the new names**

In `unlit/modules/runstore/contract/__init__.py`:

1. In the `from unlit.modules.runstore.contract.commands import (` block, insert `    SwapClaims,` between
   `    ShowTakeover,` and `    TakeBackup,` (alphabetical).
2. In the `from unlit.modules.runstore.contract.results import (` block, insert `    ClaimsSwapped,` between
   `    ClaimHeld,` and `    CommentsPending,`, and `    SwapClaimsResult,` between `    StepCostsShown,` and
   `    TakeoverShown,` (both alphabetical; if `uv run ruff check` reports `I001`, run
   `uv run ruff check --fix unlit/modules/runstore/contract/__init__.py` and keep its order).
3. In `__all__`, which groups names by use case, replace

```python
    "HoldRefused",
    "HoldRunResult",
```

with

```python
    "HoldRefused",
    "HoldRunResult",
    "SwapClaims",
    "ClaimsSwapped",
    "SwapClaimsResult",
```

- [ ] **Step 6: Add `HoldService.reclaim`**

In `unlit/modules/runstore/application/services/hold_service.py`:

1. In the `from unlit.modules.runstore.contract import (` block insert `    SwapClaims,` between
   `    ShowTakeover,` and the closing `)`.
2. Directly after the `hand_off` method:

```python
    def hand_off(self, cmd: HandOffRun) -> None:
        """Hand the command's hold off."""
        self._reader.hand_off(cmd.token)
```

insert:

```python

    def reclaim(self, cmd: SwapClaims) -> None:
        """Make the command's hold's claims the command's keys; the port's refusals propagate."""
        self._reader.reclaim(cmd.token, cmd.claims)
```

- [ ] **Step 7: Add `RunstoreController.swap_claims`**

In `unlit/modules/runstore/application/controller.py`:

1. In the `from unlit.modules.runstore.contract import (` block insert `    ClaimsSwapped,` between `    ClaimHeld,`
   and `    CommentsPending,`; insert `    SwapClaims,` and `    SwapClaimsResult,` between `    StepCostsShown,`
   and `    TakeBackup,` (keep the alphabetical order; let `uv run ruff check --fix` settle it if `I001` appears).
2. Directly after `hold_run`, whose last lines are:

```python
        except ClaimHeldError as error:
            return ClaimHeld(ClaimEntry(error.key, holder_entry(error.holder)))
        except _REFUSED as error:
            return HoldRefused(_kind(error), str(error))
```

and before `    def adopt_run(self, cmd: AdoptRun) -> AdoptRunResult:`, insert:

```python

    def swap_claims(self, cmd: SwapClaims) -> SwapClaimsResult:
        """`ClaimsSwapped()` once the claims of the open hold `cmd.token` are exactly `cmd.claims`, under the same token;
        `ClaimHeld` for the first key, in the order given, another run's live lease holds, the hold's claims as they
        were; `HoldRefused` for a token no open hold has, nothing written, or a store refusal, the hold's claims as they
        were. `LeaseLostError` and any other exception propagate."""
        try:
            self._holds.reclaim(cmd)
        except ClaimHeldError as error:
            return ClaimHeld(ClaimEntry(error.key, holder_entry(error.holder)))
        except (*_REFUSED, NoRunOpenError) as error:
            return HoldRefused(_kind(error), str(error))
        return ClaimsSwapped()
```

`_REFUSED` itself is not edited. `NoRunOpenError` and `ClaimHeldError` are already imported from
`unlit.modules.runstore.domain.errors`.

- [ ] **Step 8: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_swap_claims.py tests/modules/runstore/application/test_hold_run.py`
Expected: all pass (3 rows of `test_swap_claims_result`, the 3 state tests and every `test_hold_run.py` test, unchanged).

If the `swapped` row fails because `find_live_claim` for `card:c2` after the release answers a claim, stop: the
token changed or the release did not free the swapped claim, which is a defect of card 1.2's adapter, not of this
card; report it.

- [ ] **Step 9: Lint and architecture check on the touched files**

Run: `uv run ruff check unlit/modules/runstore tests/modules/runstore/application/test_swap_claims.py`
Expected: `All checks passed!`

Run: `timeout 300 uv run xarch check --strict`
Expected: no finding. In particular `scenario-coverage` is satisfied by `test_swap_claims.py` with its
`given, when, then` table. If `no-duplicates` names `elsewhere` against another test file, stop and report (the
same helper already exists verbatim in `test_hold_run.py`, `test_find_live_claim.py`, `test_show_live_lease.py` and
`test_held_run.py`, so it is not expected to).

- [ ] **Step 10: Commit**

```bash
git add unlit/modules/runstore/contract/commands.py unlit/modules/runstore/contract/results.py \
  unlit/modules/runstore/contract/__init__.py unlit/modules/runstore/application/services/hold_service.py \
  unlit/modules/runstore/application/controller.py tests/modules/runstore/application/test_swap_claims.py
git commit -m "feat(runstore): SwapClaims makes an open hold's claims exactly the keys asked for, under the same token"
```

---

### Task 2: The cases the table does not cover

**Files:**
- Modify: `tests/modules/runstore/application/test_swap_claims.py` (append five tests at the end of the file)

**Interfaces:**
- Consumes (Task 1): `RunstoreController.swap_claims(SwapClaims) -> SwapClaimsResult`; `ClaimsSwapped`,
  `NO_RUN_OPEN`, `ME`, `NINE`, `elsewhere(run_id, claims=(), host="elsewhere", pid=77, now=NOW, alive=None)`,
  `_found(runstore, *keys) -> tuple[FindLiveClaimResult, ...]` from the same file.
- Produces: nothing other tasks use.

- [ ] **Step 1: Write the tests**

1. Add `LeaseShown` and `ShowLiveLease` to the `from unlit.modules.runstore.contract import (` block of
   `tests/modules/runstore/application/test_swap_claims.py`, in alphabetical order: `LeaseShown` between `HoldRun,`
   and `ReleaseRun,`; `ShowLiveLease` between `SetLeaseHolder,` and `SwapClaims,`.
2. Append at the end of the file:

```python


def test_a_swap_to_the_same_keys_in_another_order_keeps_each_key() -> None:
    runstore = controller(alive={os.getpid(): True})
    hold = runstore.hold_run(HoldRun(REPO, "r1", ("card:c1", "branch:b")))
    assert isinstance(hold, RunHeld), hold
    try:
        swapped = runstore.swap_claims(SwapClaims(hold.token, ("branch:b", "card:c1")))
        found = _found(runstore, "card:c1", "branch:b")
    finally:
        released = runstore.release_run(ReleaseRun(hold.token))
    assert (swapped, found, released, _found(runstore, "card:c1", "branch:b")) == (
        ClaimsSwapped(),
        (ClaimFound(ClaimEntry("card:c1", ME)), ClaimFound(ClaimEntry("branch:b", ME))),
        Applied(),
        (ClaimFound(None), ClaimFound(None)),
    )


def test_a_swap_to_no_keys_frees_every_claim_and_keeps_the_lease() -> None:
    runstore = controller(alive={os.getpid(): True})
    hold = runstore.hold_run(HoldRun(REPO, "r1", ("card:c1", "branch:b")))
    assert isinstance(hold, RunHeld), hold
    try:
        swapped = runstore.swap_claims(SwapClaims(hold.token, ()))
        found = _found(runstore, "card:c1", "branch:b")
        lease = runstore.show_live_lease(ShowLiveLease(REPO, "r1"))
    finally:
        released = runstore.release_run(ReleaseRun(hold.token))
    assert (swapped, found, lease, released) == (
        ClaimsSwapped(),
        (ClaimFound(None), ClaimFound(None)),
        LeaseShown(ME),
        Applied(),
    )


def test_a_released_token_is_refused_and_claims_nothing() -> None:
    runstore = controller(alive={os.getpid(): True})
    hold = runstore.hold_run(HoldRun(REPO, "r1", ("card:c1",)))
    assert isinstance(hold, RunHeld), hold
    assert runstore.release_run(ReleaseRun(hold.token)) == Applied()
    refused = runstore.swap_claims(SwapClaims(hold.token, ("card:c1", "card:c2")))
    assert (refused, _found(runstore, "card:c1", "card:c2")) == (NO_RUN_OPEN, (ClaimFound(None), ClaimFound(None)))


def test_a_key_whose_holder_is_not_live_is_taken_over() -> None:
    machine = {77: False, os.getpid(): True}
    elsewhere("r9", ("card:c2",), host=HERE, pid=77, alive=machine)
    runstore = controller(alive=machine)
    hold = runstore.hold_run(HoldRun(REPO, "r1", ("card:c1",)))
    assert isinstance(hold, RunHeld), hold
    try:
        swapped = runstore.swap_claims(SwapClaims(hold.token, ("card:c1", "card:c2")))
        found = _found(runstore, "card:c1", "card:c2")
    finally:
        runstore.release_run(ReleaseRun(hold.token))
    assert (swapped, found) == (
        ClaimsSwapped(),
        (ClaimFound(ClaimEntry("card:c1", ME)), ClaimFound(ClaimEntry("card:c2", ME))),
    )


def test_claim_held_names_the_first_held_key_in_the_order_given() -> None:
    elsewhere("r9", ("card:c2", "card:c3"))
    runstore = controller(alive={77: True, os.getpid(): True})
    hold = runstore.hold_run(HoldRun(REPO, "r1", ("card:c1",)))
    assert isinstance(hold, RunHeld), hold
    try:
        asked = (
            runstore.swap_claims(SwapClaims(hold.token, ("card:c1", "card:c3", "card:c2"))),
            runstore.swap_claims(SwapClaims(hold.token, ("card:c2", "card:c1", "card:c3"))),
        )
        found = _found(runstore, "card:c1")
    finally:
        runstore.release_run(ReleaseRun(hold.token))
    assert (asked, found) == (
        (ClaimHeld(ClaimEntry("card:c3", NINE)), ClaimHeld(ClaimEntry("card:c2", NINE))),
        (ClaimFound(ClaimEntry("card:c1", ME)),),
    )
```

Why the not-live test uses `host=HERE`: a lease of another host counts as live whatever its pid
(`LeaseRow.is_live` in `unlit/modules/runstore/domain/lease_row.py:24`); only a lease of this host is judged by its
pid. `elsewhere` gets the same `machine` map so every pid probe in both programs has an answer (the fake raises
`KeyError` for a pid it was not given).

- [ ] **Step 2: Run the new tests**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_swap_claims.py`
Expected: all pass (3 table rows and 8 tests). These tests pin behavior Task 1's code already has, so they are
expected to pass on first run; to see each one bite, temporarily change `return ClaimsSwapped()` in
`RunstoreController.swap_claims` to `return HoldRefused("x", "x")`, rerun (the reorder, empty and not-live tests, the `swapped` row
and the swapped-state test fail), then remove the temporary change and rerun until green. If one fails against the real code,
stop: it is a defect beneath this card (card 1.2's adapter); report it with the output, do not loosen the test.

- [ ] **Step 3: Lint and architecture check**

Run: `uv run ruff check tests/modules/runstore/application/test_swap_claims.py`
Expected: `All checks passed!`

Run: `timeout 300 uv run xarch check --strict`
Expected: no finding.

Run: `git diff -M --numstat HEAD~1` (Task 1's commit plus this task's uncommitted change)
Expected: the sum of added plus deleted lines over the five code files and the test file stays at or under 300.

- [ ] **Step 4: Commit**

```bash
git add tests/modules/runstore/application/test_swap_claims.py
git commit -m "test(runstore): a swap keeps reordered keys, frees all on no keys, refuses a released token, takes over a dead holder's key"
```
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text a7ce161e -->
