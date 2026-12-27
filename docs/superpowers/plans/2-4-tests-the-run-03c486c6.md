STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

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

---

# 2.4 tests: the run records adapter's holds and controls — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Pin, with unit tests, what `RunstoreRunRecords.hold`, `adopt`, `hand_off`, `set_holder`,
`release_handed_off`, `took_over`, `controlled` and `controlled_async` answer or raise and which `runstore` commands
they send.

**Architecture:** Tests only. One file grows: `tests/modules/runs/adapters/test_runstore_run_records.py`. Its private
stub `_Answering` (stands for `runstore`'s controller) gains one method per port call; the new tests are appended at
the end of the file, after `test_a_full_run_survives_the_store_and_back`, so every existing line stays byte-for-byte
except the module docstring and the import block.

**Tech Stack:** Python 3.13, pytest (sync tests only; `asyncio.run` drives the one coroutine), ruff, xarch.

**Spec:** `docs/superpowers/specs/2-4-tests-the-run-03c486c6.md` (prepended above).

## Global Constraints

- No product code changes. Only `tests/modules/runs/adapters/test_runstore_run_records.py` changes.
- Card ≤ 300 changed lines (`git diff -M --numstat dev...HEAD` or against the branch base); this plan adds about 215.
- No `#` comments in `tests/` (tool directives like `# noqa` excepted). Docstrings state the contract only.
- The stub is private to the test file; nothing is added to `tests/fakes/`. The stub imports only from
  `unlit.modules.runstore.contract`; the test file imports nothing from `unlit/bootstrap/`.
- `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/` untouched.
- The existing tests (lines 38–90 and 93–174) stay byte-for-byte. An existing assertion that turns red is a mistake to
  find, not to edit.
- A new test that fails against the current product code shows a fault: stop and report it in the card's result; do not
  change product code or the assertion to make it pass.
- Run only the named test file, `uv run ruff check`, and `uv run xarch check --strict`; never the whole suite.
- Ruff selects `PT` with `parametrize-names-type = "csv"`, `parametrize-values-type = "list"`,
  `parametrize-values-row-type = "tuple"`: write parametrize names as one comma-separated string and rows as tuples.
- Ruff selects `I` (import sorting). After editing imports run `uv run ruff check --fix tests/modules/runs/adapters/test_runstore_run_records.py`
  so the block is sorted; that only reorders imports.

## Review Focus

1. Claims given as a generator (not only a list) must arrive as a tuple in `HoldRun` — Task 1 adds
   `test_hold_sends_claims_given_as_a_generator_as_a_tuple`.
2. A hold or adoption whose block raises must release as failed and re-raise the same exception object — Task 1
   (`test_leaving_a_hold_by_an_exception_releases_it_as_failed`, asserts `raised.value is boom`) and Task 2
   (`test_leaving_an_adoption_by_an_exception_releases_it_as_failed`).
3. A refused hold or adoption must send no `ReleaseRun` and must not run the block body — Tasks 1 and 2 assert the whole
   `asked` list and an empty `ran` list.
4. A hold not entered must send nothing — Task 1 `test_hold_sends_nothing_until_the_block_is_entered`; Task 2 adds the
   same for `adopt` (`test_adopt_sends_nothing_until_the_block_is_entered`).
5. `controlled_async` must not leave an un-awaited coroutine and must hand back the awaited value — Task 3: the stub
   awaits `cmd.work`; the test asserts the value `"done"` came back through `ControlsApplied`.

---

### Task 1: The stub answers holds; `hold` rows

**Files:**
- Modify: `tests/modules/runs/adapters/test_runstore_run_records.py` (import block lines 5–17, stub lines 24–35, append
  after line 174)

**Interfaces:**
- Consumes: `RunstoreRunRecords(runstore).locate(repo_dir) -> Path`, `.hold(run_id: str, claims: Sequence[str]) ->
  AbstractContextManager[str]` (product, unchanged); existing module names `REPO_DIR`, `ROOT`, `STARTED`, `_Answering`.
- Produces (used by Tasks 2 and 3): `_Answering.hold_run`, `_Answering.release_run` (answers `Applied()`); module names
  `HOLDER = HolderEntry("run-0", 7, "host-a", STARTED)`, `LEASE = LeaseHolder("run-0", 7, "host-a", STARTED)`,
  `CLAIMS`, `HOLD`, class `_Boom(Exception)`, helper `_located(result: Any) -> tuple[_Answering, RunstoreRunRecords]`.

- [ ] **Step 1: Write the failing tests**

Append to the end of `tests/modules/runs/adapters/test_runstore_run_records.py` (after
`test_a_full_run_survives_the_store_and_back`, with two blank lines before):

```python
HOLDER = HolderEntry("run-0", 7, "host-a", STARTED)
LEASE = LeaseHolder("run-0", 7, "host-a", STARTED)
CLAIMS = ["card:c1", "branch:b"]
HOLD = HoldRun(ROOT, "run-1", ("card:c1", "branch:b"))


class _Boom(Exception):
    pass


def _located(result: Any) -> tuple[_Answering, RunstoreRunRecords]:
    runstore = _Answering(RepoLocated(ROOT))
    records = RunstoreRunRecords(runstore)
    records.locate(REPO_DIR)
    runstore.result = result
    return runstore, records


def test_hold_yields_the_token_and_sends_the_claims_as_a_tuple():
    runstore, records = _located(RunHeld("tok"))

    with records.hold("run-1", CLAIMS) as token:
        pass

    assert (token, runstore.asked) == ("tok", [LocateRepo(REPO_DIR), HOLD, ReleaseRun("tok", False)])


def test_hold_sends_claims_given_as_a_generator_as_a_tuple():
    runstore, records = _located(RunHeld("tok"))

    with records.hold("run-1", (key for key in CLAIMS)):
        pass

    assert runstore.asked == [LocateRepo(REPO_DIR), HOLD, ReleaseRun("tok", False)]


def test_hold_sends_nothing_until_the_block_is_entered():
    runstore, records = _located(RunHeld("tok"))

    records.hold("run-1", CLAIMS)

    assert runstore.asked == [LocateRepo(REPO_DIR)]


def test_leaving_a_hold_by_an_exception_releases_it_as_failed():
    runstore, records = _located(RunHeld("tok"))
    boom = _Boom()

    with pytest.raises(_Boom) as raised, records.hold("run-1", CLAIMS):
        raise boom

    assert raised.value is boom
    assert runstore.asked == [LocateRepo(REPO_DIR), HOLD, ReleaseRun("tok", True)]


def test_a_lease_held_elsewhere_raises_lease_held_error():
    runstore, records = _located(LeaseHeld(HOLDER))
    ran: list[str] = []

    with pytest.raises(LeaseHeldError) as raised, records.hold("run-1", CLAIMS):
        ran.append("body")

    assert (raised.value.holder, ran, runstore.asked) == (LEASE, [], [LocateRepo(REPO_DIR), HOLD])


def test_a_claim_held_elsewhere_raises_claim_held_error():
    runstore, records = _located(ClaimHeld(ClaimEntry("card:c1", HOLDER)))
    ran: list[str] = []

    with pytest.raises(ClaimHeldError) as raised, records.hold("run-1", CLAIMS):
        ran.append("body")

    assert (raised.value.holder, ran, runstore.asked) == (
        ClaimHolder("card:c1", "run-0", 7, "host-a", STARTED), [], [LocateRepo(REPO_DIR), HOLD])


def test_a_refused_hold_raises_the_store_refusal():
    runstore, records = _located(HoldRefused("StoreBusyError", "busy"))
    ran: list[str] = []

    with pytest.raises(RecordsRefusedError) as raised, records.hold("run-1", CLAIMS):
        ran.append("body")

    assert (raised.value.kind, raised.value.message, ran, runstore.asked) == (
        "StoreBusyError", "busy", [], [LocateRepo(REPO_DIR), HOLD])
```

Add the imports these tests need. Replace the import line 17

```python
from unlit.modules.runstore.contract import LocateRepo, ReadRefused, RepoLocated, SetLeaseHolder
```

with

```python
from unlit.modules.runstore.contract import (
    Applied,
    ClaimEntry,
    ClaimHeld,
    HolderEntry,
    HoldRefused,
    HoldRun,
    LeaseHeld,
    LocateRepo,
    ReadRefused,
    ReleaseRun,
    RepoLocated,
    RunHeld,
    SetLeaseHolder,
)
```

and replace line 16

```python
from unlit.modules.runs.domain.errors import RecordsRefusedError
```

with

```python
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.errors import ClaimHeldError, LeaseHeldError, RecordsRefusedError
```

(`Applied` is used by the stub in Step 3; it is imported now so Step 3 only touches the stub.)

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/adapters/test_runstore_run_records.py`
Expected: the 7 new tests FAIL with `AttributeError: '_Answering' object has no attribute 'hold_run'` (except
`test_hold_sends_nothing_until_the_block_is_entered`, which already passes because nothing is called); every existing
test passes.

- [ ] **Step 3: Extend the stub**

In class `_Answering`, after the existing `set_lease_holder` method (line 35), add:

```python

    def hold_run(self, cmd: HoldRun) -> Any:
        self.asked.append(cmd)
        return self.result

    def release_run(self, cmd: ReleaseRun) -> Applied:
        self.asked.append(cmd)
        return Applied()
```

- [ ] **Step 4: Run the tests and the linters**

Run: `timeout 300 uv run pytest -q tests/modules/runs/adapters/test_runstore_run_records.py`
Expected: all PASS (the existing tests + 7 new).

Run: `uv run ruff check --fix tests/modules/runs/adapters/test_runstore_run_records.py && uv run ruff check && uv run xarch check --strict`
Expected: no findings.

- [ ] **Step 5: Commit**

```bash
git add tests/modules/runs/adapters/test_runstore_run_records.py
git commit -m "$(cat <<'EOF'
tests(runs): a hold of the run records sends its claims on entry and releases the run on exit

Plan-Hash: <copy from the docs commit>

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
)"
```

---

### Task 2: The stub answers adoptions; `adopt` rows

**Files:**
- Modify: `tests/modules/runs/adapters/test_runstore_run_records.py` (import block, stub, append at the end)

**Interfaces:**
- Consumes: from Task 1 — `_located(result: Any) -> tuple[_Answering, RunstoreRunRecords]`, `_Boom`,
  `_Answering.release_run` (answers `Applied()`); product `RunstoreRunRecords.adopt(run_id: str, token: str) ->
  AbstractContextManager[None]`.
- Produces: `_Answering.adopt_run`; module name `ADOPT = AdoptRun(ROOT, "run-1", "tok")`.

- [ ] **Step 1: Write the failing tests**

Append to the end of the file:

```python
ADOPT = AdoptRun(ROOT, "run-1", "tok")


def test_adopt_opens_the_block_and_releases_it():
    runstore, records = _located(RunAdopted())

    with records.adopt("run-1", "tok") as opened:
        pass

    assert (opened, runstore.asked) == (None, [LocateRepo(REPO_DIR), ADOPT, ReleaseRun("tok", False)])


def test_adopt_sends_nothing_until_the_block_is_entered():
    runstore, records = _located(RunAdopted())

    records.adopt("run-1", "tok")

    assert runstore.asked == [LocateRepo(REPO_DIR)]


def test_leaving_an_adoption_by_an_exception_releases_it_as_failed():
    runstore, records = _located(RunAdopted())
    boom = _Boom()

    with pytest.raises(_Boom) as raised, records.adopt("run-1", "tok"):
        raise boom

    assert raised.value is boom
    assert runstore.asked == [LocateRepo(REPO_DIR), ADOPT, ReleaseRun("tok", True)]


@pytest.mark.parametrize(
    "refusal",
    [LeaseNotHeld("LeaseLostError", "gone"), HoldRefused("StoreBusyError", "busy")],
    ids=["lease-not-held", "hold-refused"],
)
def test_a_refused_adoption_raises_the_store_refusal(refusal: LeaseNotHeld | HoldRefused):
    runstore, records = _located(refusal)
    ran: list[str] = []

    with pytest.raises(RecordsRefusedError) as raised, records.adopt("run-1", "tok"):
        ran.append("body")

    assert (raised.value.kind, raised.value.message, ran, runstore.asked) == (
        refusal.kind, refusal.message, [], [LocateRepo(REPO_DIR), ADOPT])
```

Add `AdoptRun`, `LeaseNotHeld` and `RunAdopted` to the `from unlit.modules.runstore.contract import (...)` block, so
it reads:

```python
from unlit.modules.runstore.contract import (
    AdoptRun,
    Applied,
    ClaimEntry,
    ClaimHeld,
    HolderEntry,
    HoldRefused,
    HoldRun,
    LeaseHeld,
    LeaseNotHeld,
    LocateRepo,
    ReadRefused,
    ReleaseRun,
    RepoLocated,
    RunAdopted,
    RunHeld,
    SetLeaseHolder,
)
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/adapters/test_runstore_run_records.py`
Expected: the adoption tests that enter the block FAIL with `AttributeError: '_Answering' object has no attribute
'adopt_run'`; `test_adopt_sends_nothing_until_the_block_is_entered` passes; every earlier test passes.

- [ ] **Step 3: Extend the stub**

In class `_Answering`, after `hold_run`, add:

```python

    def adopt_run(self, cmd: AdoptRun) -> Any:
        self.asked.append(cmd)
        return self.result
```

- [ ] **Step 4: Run the tests and the linters**

Run: `timeout 300 uv run pytest -q tests/modules/runs/adapters/test_runstore_run_records.py`
Expected: all PASS.

Run: `uv run ruff check --fix tests/modules/runs/adapters/test_runstore_run_records.py && uv run ruff check && uv run xarch check --strict`
Expected: no findings.

- [ ] **Step 5: Commit**

```bash
git add tests/modules/runs/adapters/test_runstore_run_records.py
git commit -m "$(cat <<'EOF'
tests(runs): an adoption of the run records opens on entry, raises a refusal and releases the run on exit

Plan-Hash: <copy from the docs commit>

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
)"
```

---

### Task 3: Hand-on and control rows; the module docstring

**Files:**
- Modify: `tests/modules/runs/adapters/test_runstore_run_records.py` (docstring lines 1–4, import block, stub, append at
  the end)

**Interfaces:**
- Consumes: from Task 1 — `_located`, `HOLDER`, `LEASE`, `_Answering`; product `hand_off(token) -> None`,
  `set_holder(run_id, token, pid) -> None`, `release_handed_off(run_id, token) -> None`,
  `took_over(token) -> LeaseHolder | None`, `controlled(work, *, token, stop) -> T`,
  `async controlled_async(work, *, token, stop) -> T`.
- Produces: `_Answering.hand_off_run`, `.release_handed_off`, `.show_takeover`, `.apply_controls`,
  `async .apply_controls_async`.

- [ ] **Step 1: Write the failing tests**

Append to the end of the file:

```python
def test_hand_off_sends_the_token():
    runstore = _Answering(RepoLocated(ROOT))

    answer = RunstoreRunRecords(runstore).hand_off("tok")

    assert (answer, runstore.asked) == (None, [HandOffRun("tok")])


def test_set_holder_sends_the_root_run_token_and_pid():
    runstore, records = _located(Applied())

    answer = records.set_holder("run-1", "tok", 42)

    assert (answer, runstore.asked) == (None, [LocateRepo(REPO_DIR), SetLeaseHolder(ROOT, "run-1", "tok", 42)])


def test_release_handed_off_sends_the_root_run_and_token():
    runstore, records = _located(Applied())

    answer = records.release_handed_off("run-1", "tok")

    assert (answer, runstore.asked) == (None, [LocateRepo(REPO_DIR), ReleaseHandedOff(ROOT, "run-1", "tok")])


@pytest.mark.parametrize("shown, expected", [(HOLDER, LEASE), (None, None)], ids=["displaced", "free"])
def test_took_over_answers_the_displaced_holder(shown: HolderEntry | None, expected: LeaseHolder | None):
    runstore = _Answering(TakeoverShown(shown))

    answer = RunstoreRunRecords(runstore).took_over("tok")

    assert (answer, runstore.asked) == (expected, [ShowTakeover("tok")])


def test_controlled_hands_back_the_value_of_the_work():
    runstore = _Answering(None)
    stop = StopSignal()

    def work() -> str:
        return "done"

    answer = RunstoreRunRecords(runstore).controlled(work, token="tok", stop=stop)

    assert (answer, runstore.asked) == ("done", [ApplyControls("tok", work, stop)])


def test_controlled_async_hands_back_the_value_of_the_work():
    runstore = _Answering(None)
    stop = StopSignal()

    async def work() -> str:
        return "done"

    coro = work()
    answer = asyncio.run(RunstoreRunRecords(runstore).controlled_async(coro, token="tok", stop=stop))

    assert (answer, runstore.asked) == ("done", [ApplyControlsAsync("tok", coro, stop)])
```

Add `import asyncio` as the first line of the standard-library imports (before `import json`), add
`from unlit.kernel.stop import StopSignal` (ruff's `--fix` places it), and extend the contract import block so it reads:

```python
from unlit.modules.runstore.contract import (
    AdoptRun,
    Applied,
    ApplyControls,
    ApplyControlsAsync,
    ClaimEntry,
    ClaimHeld,
    ControlsApplied,
    HandOffRun,
    HolderEntry,
    HoldRefused,
    HoldRun,
    LeaseHeld,
    LeaseNotHeld,
    LocateRepo,
    ReadRefused,
    ReleaseHandedOff,
    ReleaseRun,
    RepoLocated,
    RunAdopted,
    RunHeld,
    SetLeaseHolder,
    ShowTakeover,
    TakeoverShown,
)
```

Replace the module docstring (lines 1–4) with:

```python
"""Unit: `RunstoreRunRecords` sends the store root of the last answered `locate` with every command that needs a
repository, raises a store refusal as `RecordsRefusedError` with the store's kind and message, and refuses a call that
needs a repository before any answered `locate` with nothing sent. A hold or an adoption sends its command when its
block is entered, raises the store's answer as `LeaseHeldError`, `ClaimHeldError` or `RecordsRefusedError` with nothing
released, and otherwise releases the run when the block is left, as failed when it is left by an exception; the
hand-on and control calls send one command each and hand back the store's answer. The run records of `runs` and of
`runstore` have the same schema and a full run survives the store and back."""
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/adapters/test_runstore_run_records.py`
Expected: `test_hand_off_sends_the_token`, `test_release_handed_off_sends_the_root_run_and_token`, both
`test_took_over_answers_the_displaced_holder` rows and both `controlled` tests FAIL with `AttributeError: '_Answering'
object has no attribute ...` (`hand_off_run`, `release_handed_off`, `show_takeover`, `apply_controls`,
`apply_controls_async`). `test_set_holder_sends_the_root_run_token_and_pid` already passes (the stub has
`set_lease_holder`). A `RuntimeWarning: coroutine ... was never awaited` may appear for the failing async test; it goes
away in Step 4.

- [ ] **Step 3: Extend the stub**

In class `_Answering`, after `release_run`, add:

```python

    def hand_off_run(self, cmd: HandOffRun) -> Applied:
        self.asked.append(cmd)
        return Applied()

    def release_handed_off(self, cmd: ReleaseHandedOff) -> Applied:
        self.asked.append(cmd)
        return Applied()

    def show_takeover(self, cmd: ShowTakeover) -> Any:
        self.asked.append(cmd)
        return self.result

    def apply_controls(self, cmd: ApplyControls) -> ControlsApplied:
        self.asked.append(cmd)
        return ControlsApplied(cmd.work())

    async def apply_controls_async(self, cmd: ApplyControlsAsync) -> ControlsApplied:
        self.asked.append(cmd)
        return ControlsApplied(await cmd.work)
```

- [ ] **Step 4: Run the tests and the linters**

Run: `timeout 300 uv run pytest -q tests/modules/runs/adapters/test_runstore_run_records.py`
Expected: all PASS, no `never awaited` warning.

Run: `uv run ruff check --fix tests/modules/runs/adapters/test_runstore_run_records.py && uv run ruff check && uv run xarch check --strict`
Expected: no findings.

Run: `git diff -M --numstat HEAD~2 -- tests/` (the card's three test commits together, counting this uncommitted one)
Expected: added + deleted under 300 (about 215). If it is over 300, stop and report.

- [ ] **Step 5: Commit**

```bash
git add tests/modules/runs/adapters/test_runstore_run_records.py
git commit -m "$(cat <<'EOF'
tests(runs): the run records' hand-on and control calls send one command each and hand back the store's answer

Plan-Hash: <copy from the docs commit>

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
)"
```

---

## Self-review against the spec

- §4 stub: `hold_run`, `adopt_run`, `show_takeover` answer `self.result`; `release_run`, `hand_off_run`,
  `release_handed_off` answer `Applied()`; `apply_controls` runs the work; `apply_controls_async` awaits it —
  Tasks 1–3, Step 3. `set_lease_holder` unchanged.
- §5.1 / §6 rows 1–6 — Task 1 (plus the generator row from Review Focus 1).
- §5.2 / §6 rows 7–9 — Task 2 (plus the not-entered adoption row from Review Focus 4).
- §5.3 / §6 rows 10–13 — Task 3. §5.4 / §6 rows 14–15 — Task 3; `asyncio.run` in a sync test; real `StopSignal()`.
- §6 docstring sentence — Task 3, Step 1. §3 existing tests untouched — new code is appended after line 174; only the
  docstring, imports and stub change above.
- §9 line budget — Task 3, Step 4 checks it.
- Names checked across tasks: `_located`, `_Boom`, `HOLDER`, `LEASE`, `CLAIMS`, `HOLD` (Task 1), `ADOPT` (Task 2).
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 53eeee17 -->
