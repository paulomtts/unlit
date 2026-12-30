# 1.4 runs: `RunRecords.reclaim`

Card `356caf34`, plan key `live-board-3/records-reclaim` (plan card 2.4). Kind: behavior. About 120 counted lines,
code and tests together. Blocked by card 1.3 (`a61322a0`), which added `SwapClaims`, `ClaimsSwapped`,
`SwapClaimsResult` and `RunstoreController.swap_claims`.

## Goal

`runs` can swap the claims of the run it is driving through its own port, `RunRecords.reclaim`, without reaching
into `runstore`'s contract from its services.

## Inherited constraints

Parent design: `docs/superpowers/specs/2026-12-28-live-board-3-design.md` on branch `docs/live-board-3-spec`.

- `R-CLAIMS` (design line 222): when a replan is accepted, the run's claims become those of the new plan and of the
  cards it took, in one step under its lease. A card another live run holds refuses the plan, naming the card and
  the run.
- D8 (design lines 395-406): "`runs` reaches it as `RunRecords.reclaim(token, claims)`." "The hold is named by its
  token, not by the calling context: in a board run several holds are open in one process. It works for an adopted
  hold too." Rejected there: releasing the hold and taking a new one, because the token would change.
- 6.4 (design lines 734-739): a swap releases the keys that left, takes the keys that joined, and a key that stays
  keeps its row. (Done by `runstore`; this card only carries the request and the answer.)
- Plan card 2.4 (plan `docs/superpowers/plans/2026-12-28-live-board-3.md`, `### Card 2.4`): the same behavior as this
  card. Where they differ, the card is right.
- Plan, "Rules for every card" (plan lines 45-75): gates green with the card alone; at most about 300 changed lines
  and ten files; no `#` comments; contract-only docstrings, updated for every method whose contract changes; nothing
  added to `tests/fakes/`; guards `dead-code.untested`, `pass-through`, `no-duplicates`, `private-imports`.
- `CLAUDE.md` "Rules for every card" and the card's safety rules: nothing stored changes shape; no sleep and no
  wall-clock assertion; temporary files only through `tmp_path` or `tempfile`; never edit `architecture/`,
  `tests/architecture/`, `ruff.toml`, `tests/recordings/`, `unlit/modules/runstore/domain/`,
  `unlit/modules/runs/domain/models.py`.

## What exists (from the explore step)

- `RunRecords` (`unlit/modules/runs/application/ports/run_records.py:13`) is a `Protocol`; `Sequence` is already
  imported. Its only implementer is `RunstoreRunRecords` (`unlit/modules/runs/adapters/runstore_run_records.py:121`);
  no fake or other adapter implements the port, so no composition test finds an unfilled method (the card's stop
  condition is not met).
- `runstore.contract` exports `SwapClaims(token: str, claims: tuple[str, ...])`, `ClaimsSwapped()`,
  `SwapClaimsResult = ClaimsSwapped | ClaimHeld | HoldRefused`, `ClaimHeld(claim: ClaimEntry)`,
  `HoldRefused(kind, message)`.
- `RunstoreController.swap_claims` (`unlit/modules/runstore/application/controller.py:324`): `ClaimsSwapped()` on
  success; `ClaimHeld` for the first key, in the order given, another run's live lease holds; `HoldRefused` for a
  token no open hold has (`NoRunOpenError`) or a store refusal; nothing changed in either refusal. `LeaseLostError`
  and any other exception propagate.
- The adapter already turns `ClaimHeld(claim)` into `ClaimHeldError(_claim(claim.key, claim.holder))` in `_held`
  and `HoldRefused(kind, message)` into `RecordsRefusedError(kind, message)`. `ClaimHeldError` and
  `RecordsRefusedError` are those of `unlit/modules/runs/domain/errors.py`, already imported.
- `hand_off` and `took_over` already send a token without a located repository.

## Behavior

### Port: `RunRecords.reclaim` (`unlit/modules/runs/application/ports/run_records.py`)

`def reclaim(self, token: str, claims: Sequence[str]) -> None`, placed after `hand_off`. Docstring, contract only:

- The claims of the hold `token` (opened by `hold` or `adopt`, in any context of this process) become exactly the
  keys of `claims`, in one step under the lease it holds; token, lease and heartbeat are unchanged.
- `ClaimHeldError` for the first key, in the order given, that another run's live lease holds, its `holder` that key
  and that lease; nothing changed.
- `RecordsRefusedError` with the store's kind and message for a store refusal, a token no open hold has
  (`NoRunOpenError`) included; nothing changed.
- `LeaseLostError` crosses unchanged.
- Needs no located repository.

### Adapter: `RunstoreRunRecords.reclaim` (`unlit/modules/runs/adapters/runstore_run_records.py`)

- `_Runstore` gains `def swap_claims(self, cmd: SwapClaims) -> SwapClaimsResult: ...`. `SwapClaims`,
  `ClaimsSwapped` and `SwapClaimsResult` join the alphabetical import list from `unlit.modules.runstore.contract`.
- `reclaim(token, claims)` sends exactly one command, `SwapClaims(token, tuple(claims))` (a generator or any other
  sequence becomes a tuple, order kept), and never calls `_located()`: it works before any `locate`.
- It matches the three variants:
  - `ClaimsSwapped()` → returns `None`.
  - `ClaimHeld(claim)` → raises `ClaimHeldError(_claim(claim.key, claim.holder))` (the `runs` error, its holder built
    as `hold` builds it).
  - `HoldRefused(kind, message)` → raises `RecordsRefusedError(kind, message)`.
- The class docstring already says every write other than `record_notice` raises a store refusal as
  `RecordsRefusedError` and that `LeaseLostError` crosses; it needs no change.

### Error paths

| Store answer | `reclaim` | Commands sent |
|---|---|---|
| `ClaimsSwapped()` | returns `None` | `[SwapClaims(token, tuple(claims))]` |
| `ClaimHeld(ClaimEntry(key, holder))` | `ClaimHeldError`, `holder == ClaimHolder(key, run_id, pid, host, heartbeat_at)` | same one command |
| `HoldRefused(kind, message)` | `RecordsRefusedError(kind, message)` | same one command |
| `LeaseLostError` raised | crosses unchanged | same one command |

## Tests

All in `tests/modules/runs/adapters/test_runstore_run_records.py`, **unit tier**: the file is the adapter's unit
test, driving `RunstoreRunRecords` against the stub `_Answering`, which records each command and answers a set
result. The adapter's only job is the translation of one command and its three answers, which a stub proves exactly;
the real swap is covered by card 1.3's integration test of `swap_claims`. No other file gets a test.

- `_Answering` gains `def swap_claims(self, cmd: SwapClaims) -> Any: self.asked.append(cmd); return self.result`.
- `test_reclaim_sends_the_token_and_the_claims_as_a_tuple`: `runstore = _Answering(ClaimsSwapped())`, no `locate`;
  `RunstoreRunRecords(runstore).reclaim("tok", (key for key in CLAIMS))` answers `None` and
  `runstore.asked == [SwapClaims("tok", ("card:c1", "branch:b"))]`. Proves the tuple, the order, one command, and no
  repository needed.
- `test_a_claim_held_elsewhere_refuses_the_reclaim`: answer `ClaimHeld(ClaimEntry("card:c1", HOLDER))`; raises the
  `runs` `ClaimHeldError` whose `holder` is checked field by field: `key == "card:c1"`, `run_id == "run-0"`,
  `pid == 7`, `host == "host-a"`, `heartbeat_at == STARTED`; and `asked == [SwapClaims("tok", tuple(CLAIMS))]`.
- `test_a_refused_reclaim_raises_the_store_refusal`: answer `HoldRefused("NoRunOpenError", "no run is open")`;
  raises `RecordsRefusedError` with `kind == "NoRunOpenError"`, `message == "no run is open"`; same one command sent.
- The module docstring of the test file gains one clause: a reclaim sends one command with the claims as a tuple,
  needs no repository, and raises the store's answer as `ClaimHeldError` or `RecordsRefusedError`.

No test is added for `LeaseLostError`: the adapter has no code for it (it is not caught), and the existing file does
not test that crossing for any other method either.

## Out of scope

- Who calls `reclaim`: the replan (card 4.8).
- `runstore`'s `SwapClaims`, `swap_claims` and `RunHolds.reclaim` (cards 1.2 and 1.3, done).
- Any change to `hold`, `adopt`, `hand_off`, the class docstring of `RunstoreRunRecords`, `runs/domain/errors.py`,
  `runs/domain/claims.py`, or `tests/fakes/`.
- Any stored shape (field, table, column, migration, event kind, run status, command, option, exit code).

## Stop conditions

- A composition test finds a port method no adapter fills, other than `reclaim`: stop and report.
- The change passes 300 changed lines (`git diff -M --numstat`): stop and say where it would split (expected about
  60-80).
- An existing test fails: stop and report it; edit no existing assertion.

## Checks in the step

- `uv run pytest -q tests/modules/runs/adapters/test_runstore_run_records.py`
- `uv run ruff check`
- `uv run xarch check --strict`

The verify step runs the gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
