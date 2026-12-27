# 2.4 tests: the run records adapter's holds and controls — design spec

Card `03c486c6` (Plan-Key `bootstrap-untangle/records-hold`), child of `ec4f159d`. Kind: refactor (tests only).

## 1. Goal

Each method of `RunstoreRunRecords` (`unlit/modules/runs/adapters/runstore_run_records.py`) that holds, hands on or
controls a run gets a unit test that pins its observable behaviour: the answer it gives (or the error it raises, with
its fields) and the exact commands it sends to the `runstore` controller. No product code changes.

## 2. Inherited constraints

- Parent spec `docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md` (branch `docs/bootstrap-untangle-spec`):
  - line 49, `R-TESTS`: every moved adapter has a unit test in `tests/modules/runs/adapters/` "with a row for every
    variant of every `Result` it matches".
  - §5.3, lines 322–323: the test is in the shape of D5: "one case for every variant of every `Result` the adapter
    matches, asserting the port's answer, or the raised error with its fields, and the command sent".
- Parent plan `docs/superpowers/plans/2026-12-27-bootstrap-untangle.md`, "Rules that bind every task": a private stub
  class in the test file; nothing added to `tests/fakes/`; no `#` comments; docstrings state the contract only;
  `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/` untouched;
  every task leaves the three gates green on its own; an existing assertion that turns red is a mistake to find.
- `CLAUDE.md`: card ≤ 300 changed lines (`git diff -M --numstat`); temp files only via `tempfile`/`tmp_path`.
- Where the card and the plan differ, the card is right (card text).

## 3. Files

- Modify: `tests/modules/runs/adapters/test_runstore_run_records.py` (174 lines now; about +190). Nothing else.
- The existing tests (the `locate` rows, lines 38–90, and the schema and round-trip tests from line 93 on) stay
  byte-for-byte as they are. Only the module docstring (lines 1–4), the import block and the stub `_Answering` grow.

## 4. The stub

The existing private stub `_Answering(result)` (lines 24–35) stands for `runstore`'s controller. It keeps every command
it is sent, in order, in `asked`, and answers with `self.result`, which a test may reassign between calls (the existing
`test_a_later_locate_replaces_the_root` already does). It is extended with one method per port call this card covers,
each appending its command to `asked` before answering:

| Method | Answers |
|---|---|
| `hold_run(cmd)` | `self.result` |
| `adopt_run(cmd)` | `self.result` |
| `show_takeover(cmd)` | `self.result` |
| `release_run(cmd)`, `hand_off_run(cmd)`, `release_handed_off(cmd)` | `Applied()` (the only answer their port type allows) |
| `apply_controls(cmd)` | `ControlsApplied(cmd.work())` |
| `async apply_controls_async(cmd)` | `ControlsApplied(await cmd.work)` |

`set_lease_holder` keeps answering `self.result` (existing tests depend on it). The controls methods run the work they
were handed so the test proves the work reached the store and its value came back; awaiting the coroutine also keeps
an un-awaited coroutine from leaking. The stub imports only from `unlit.modules.runstore.contract`; the test file
imports neither `unlit/bootstrap/` nor another module's controller (D5; the stub is the allowed edge).

A test that needs a repository first calls `records.locate(REPO_DIR)` with `result = RepoLocated(ROOT)`, then sets
`result` to the answer under test. `asked` is asserted as a whole list, `LocateRepo(REPO_DIR)` first.

## 5. Observable behaviour to pin

Values used below: `ROOT = Path("/home/dev/checkout")`, `REPO_DIR = Path("checkout/sub")`, `STARTED` (existing aware
UTC datetime in the file), a store holder `HolderEntry("run-0", 7, "host-a", STARTED)` and its runs-side twin
`LeaseHolder("run-0", 7, "host-a", STARTED)`.

### 5.1 `hold(run_id, claims)` — a context manager

- Nothing is sent until the block is entered (`hold()` returns a lazy context manager).
- On enter it sends `HoldRun(ROOT, run_id, tuple(claims))`: claims given as a list arrive as a tuple, order kept.
- `RunHeld(token)`: the block receives `token`. Leaving the block normally sends `ReleaseRun(token, False)`.
- Leaving the block by an exception sends `ReleaseRun(token, True)` and the same exception propagates unchanged.
- `LeaseHeld(holder)`: raises `LeaseHeldError` whose `.holder == LeaseHolder(run_id, pid, host, heartbeat_at)` of
  `holder`; no `ReleaseRun` is sent; the block body never runs.
- `ClaimHeld(ClaimEntry(key, holder))`: raises `ClaimHeldError` whose
  `.holder == ClaimHolder(key, holder.run_id, holder.pid, holder.host, holder.heartbeat_at)`; no `ReleaseRun`.
- `HoldRefused(kind, message)`: raises `RecordsRefusedError` with `.kind == kind`, `.message == message`; no
  `ReleaseRun`.

### 5.2 `adopt(run_id, token)` — a context manager

- On enter it sends `AdoptRun(ROOT, run_id, token)`.
- `RunAdopted()`: the block receives `None`; normal exit sends `ReleaseRun(token, False)`; exit by exception sends
  `ReleaseRun(token, True)` and the exception propagates.
- `LeaseNotHeld(kind, message)` and `HoldRefused(kind, message)`: each raises `RecordsRefusedError(kind, message)`;
  no `ReleaseRun` is sent.

### 5.3 Hand-on calls

- `hand_off(token)` sends `HandOffRun(token)` and needs no `locate` (`asked == [HandOffRun(token)]`); returns `None`.
- `set_holder(run_id, token, pid)` sends `SetLeaseHolder(ROOT, run_id, token, pid)` after a `locate`; returns `None`.
- `release_handed_off(run_id, token)` sends `ReleaseHandedOff(ROOT, run_id, token)` after a `locate`; returns `None`.
- `took_over(token)` sends `ShowTakeover(token)` (no `locate`); `TakeoverShown(holder)` answers the `LeaseHolder` twin;
  `TakeoverShown(None)` answers `None`.

### 5.4 Controls

- `controlled(work, token=, stop=)` sends `ApplyControls(token, work, stop)` (no `locate`) and returns the value
  of `work` as the store hands it back in `ControlsApplied.value`.
- `controlled_async(work, token=, stop=)` sends `ApplyControlsAsync(token, work, stop)` and returns the awaited value.
  The test drives it with `asyncio.run(...)` inside a sync test (no pytest-asyncio configuration is relied on).
- `stop` is a real `StopSignal()` from `unlit.kernel.stop`, compared by identity through the command's equality.

## 6. Tests (all unit tier)

Tier: **unit**, `tests/modules/runs/adapters/` mirroring the adapter's path. Why: the adapter is a translator between
the `runs` port and `runstore`'s commands and results; its contract is fully observable at that seam with a stub
controller, and D5 / `R-TESTS` place adapter tests there. Integration with the real store is covered elsewhere
(`bootstrap` and `runstore` tests) and is out of scope.

1. `test_hold_yields_the_token_and_sends_the_claims_as_a_tuple` — `RunHeld("tok")`, claims `["card:c1", "branch:b"]`;
   asserts yielded token and `asked == [LocateRepo, HoldRun(ROOT, "run-1", ("card:c1", "branch:b")), ReleaseRun("tok", False)]`.
2. `test_hold_sends_nothing_until_the_block_is_entered` — after `locate`, calling `hold(...)` without entering leaves
   `asked == [LocateRepo(REPO_DIR)]`.
3. `test_leaving_a_hold_by_an_exception_releases_it_as_failed` — raises a private `_Boom` inside the block; asserts
   `pytest.raises(_Boom)` catches the same instance and the last command is `ReleaseRun("tok", True)`.
4. `test_a_lease_held_elsewhere_raises_lease_held_error` — `LeaseHeld(HolderEntry(...))`; asserts `.holder` equals the
   `LeaseHolder` twin, the body did not run, and `asked == [LocateRepo, HoldRun(...)]` (no release).
5. `test_a_claim_held_elsewhere_raises_claim_held_error` — `ClaimHeld(ClaimEntry("card:c1", holder))`; asserts
   `.holder == ClaimHolder("card:c1", "run-0", 7, "host-a", STARTED)` and no release.
6. `test_a_refused_hold_raises_the_store_refusal` — `HoldRefused("StoreBusyError", "busy")`; asserts kind, message, no
   release.
7. `test_adopt_opens_the_block_and_releases_it` — `RunAdopted()`; yielded `None`;
   `asked == [LocateRepo, AdoptRun(ROOT, "run-1", "tok"), ReleaseRun("tok", False)]`.
8. `test_leaving_an_adoption_by_an_exception_releases_it_as_failed` — last command `ReleaseRun("tok", True)`, the
   exception propagates.
9. `test_a_refused_adoption_raises_the_store_refusal` — parametrized over `LeaseNotHeld("LeaseLostError", "gone")`
   and `HoldRefused("StoreBusyError", "busy")`; asserts kind, message, no release, body not run.
10. `test_hand_off_sends_the_token` — `asked == [HandOffRun("tok")]`, answer `None`.
11. `test_set_holder_sends_the_root_run_token_and_pid` — `asked[-1] == SetLeaseHolder(ROOT, "run-1", "tok", 42)`.
12. `test_release_handed_off_sends_the_root_run_and_token` — `asked[-1] == ReleaseHandedOff(ROOT, "run-1", "tok")`.
13. `test_took_over_answers_the_displaced_holder` — parametrized: `TakeoverShown(holder)` → `LeaseHolder` twin;
    `TakeoverShown(None)` → `None`; `asked == [ShowTakeover("tok")]`.
14. `test_controlled_hands_back_the_value_of_the_work` — a local `work` returning `"done"`; answer `"done"`,
    `asked == [ApplyControls("tok", work, stop)]`.
15. `test_controlled_async_hands_back_the_value_of_the_work` — a coroutine object from a local `async def` returning
    `"done"`; `asyncio.run(records.controlled_async(coro, token="tok", stop=stop))` is `"done"`;
    `asked == [ApplyControlsAsync("tok", coro, stop)]`.

Rows may be merged by parametrization where the assertions are identical in shape; the count of rows above is the
coverage floor. The module docstring gains one sentence, contract-only, e.g.: "A hold or an adoption sends its command
when its block is entered, raises the store's answer as `LeaseHeldError`, `ClaimHeldError` or `RecordsRefusedError`
with nothing released, and otherwise releases the run when the block is left, as failed when it is left by an
exception; the hand-on and control calls send one command each and hand back the store's answer."

## 7. Faults

Exploration found none in these paths. The tests describe the class as it is; a test that shows a fault is reported in
the card's result, not changed to pass. Observed and pinned rather than judged: `hold()` and `adopt()` do not touch the
store until their block is entered.

## 8. Out of scope

- `record_run`, `record_story`, `record_subtask`, `record_attempt`, `record_notice`, `load_run`, the checkpoint reads
  (`latest_checkpoint`, `run_checkpoint`, `latest_open_checkpoint`), `live_claim` and `request_control`: the next card
  (`records-rows`).
- `locate` and the call-before-`locate` refusal: already covered by the existing rows (lines 38–90).
- Any product code change, any new fake in `tests/fakes/`, any change to `bootstrap/` tests.

## 9. Verification

- `uv run pytest -q tests/modules/runs/adapters/test_runstore_run_records.py` during work; then the gates
  `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- `git diff -M --numstat` stays under 300 changed lines; if it would not, stop and say so.

## 10. Review focus (for the planner)

1. Claims given as a generator or list must arrive as a tuple in `HoldRun` (test 1 uses a list).
2. A hold whose block raises must release as failed *and* re-raise the same exception object (test 3).
3. A refused hold or adoption must send no `ReleaseRun` (tests 4–6, 9 assert the full `asked`).
4. A hold not entered must send nothing (test 2).
5. `controlled_async` must not leave an un-awaited coroutine: the stub awaits `cmd.work` (test 15).
