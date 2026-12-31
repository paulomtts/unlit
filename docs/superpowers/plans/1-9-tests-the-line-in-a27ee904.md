# 1.9 tests: the line in adaptive mode — spec

Card `a27ee904` (plan card 9). Parent design: `docs/superpowers/specs/2026-12-29-slot-line-design.md` on the branch
`docs/slot-line-spec` (cited below as "design"). Requirements carried: L1, L2, L3, L10, L14 (design §2, lines 27-40).

## 1. Goal

Prove, with three tests and no change of code, that the slot line behaves as the design says when it sits beside the
three things adaptive mode adds: the memory check, the machine-wide limit read from the ring, and the in-process
fallback when the slot locks cannot be taken.

Tests only. The only file changed is `tests/modules/resources/application/test_claim_slot_adaptive.py`: three test
functions added at its end and `NEW_PLACE` added to its existing import from `unlit.modules.resources.contract`.

## 2. Inherited constraints

- Reasons are checked in the order `limit`, `memory`, `project ceiling`, `line`; `line` comes last, so with memory
  short and nothing running only the first in line can start (design D2, lines 53-61; scenario 14, §5 line ~389).
- The line never grants; it only adds refusals (design D3, lines 63-65; L2, line 28).
- Patience: `min(2 x ahead, 12)` refusals for `line` in a row (design D4, lines 67-76). With one place ahead and
  `passes` 0, the answer is `line`.
- No error of the line reaches the step; the claim is decided as if there were no line, and a withheld claim that
  names a place shows `; line fault: <error>` (L3, line 29; L14, line 40; design §6 row "An unreadable line
  folder, a file in its place …").
- When the slot locks cannot be taken in `adaptive` mode the governor decides inside the process and ignores the
  line; a grant leaves a place held from before; a refusal answers `cmd.place` unchanged, with no suffix (L10,
  line 36; design §4.5, `_in_process` bullet, line 297; scenario 16).
- Card rules (they win over the plan and the design where they differ): no `#` comments in `tests/`; no edit of an
  existing test or helper; nothing added to `tests/fakes/`; no fake or stand-in for the line; no sleep, no wall clock
  (time moves only through `fakes.clock.advance(SAMPLE_SECONDS)`); temporary files only through the sandbox of
  `tests/fakes/edges.py`; no at sign before a name in test text.

## 3. Observable behavior to prove

Shared vocabulary (all already in the file): `governed()` gives `(fakes, resources)` with the `CALM` host on a
16 GiB, 4-core machine in `adaptive` mode; `SAMPLE_SECONDS` is the shortest gap between two samples; a further
controller on the same machine and clock is `wired_app(fakes, governed=True).resources` (another process, one place
numbering of its own). `LOW_MEMORY` leaves 2000 MiB free: above the reserve (1638 MiB) so it is not the `low memory`
that cuts limits, below the reserve plus a `gate`'s cost (1638 + 2048 = 3686 MiB) so memory is short for one more
step. A new controller's first claim carries `changes`; for those answers the tests assert fields (`limit`,
`running`, `reason`, `place`), never the whole object.

A local one-line helper for `gate` claims is allowed (for example `ClaimSlot("gate", ceiling, place)` built inline);
nothing is imported from `test_claim_slot_line.py`.

### 3.1 `test_low_memory_with_nothing_running_starts_the_first_in_line_only` (L1, L2, D2, scenario 14)

All claims are `gate` claims. Controller A is `governed()`; B and C are further controllers.

| # | Given / When | Then |
|---|---|---|
| 1 | A claims a `gate` slot (no place), then three times advances the clock by `SAMPLE_SECONDS` and claims again | first claim granted; the first two later asks withheld for `limit` with limit 1; the third granted (the calm minute raised the `gate` limit to 2). A holds two slots. |
| 2 | B, then C, claim `gate` with `NEW_PLACE` | each: `reason == "limit"`, `limit == 2`, `running == 2`, `place` not `None`. B is first in line, C second. The `limit == 2` is asserted: with limit 1 the rest of the test would pass without the line's rule. |
| 3 | write the `LOW_MEMORY` host files, advance the clock by `SAMPLE_SECONDS`, B asks once with its place (one sample is taken) | `reason == "limit"`, `limit == 2` (not cut to 1), place unchanged. |
| 4 | A releases both its holds; the clock is not moved | both `SlotReleased()`; no new sample. |
| 5 | C asks with its place | `reason == "line"`, `limit == 2`, `running == 0`. |
| 6 | B asks with its place | `SlotGranted` (the floor: memory short but nothing running). |
| 7 | C asks with its place | `reason == "memory"`, `limit == 2`, `running == 1`. |

Stop condition (card): if row 3 answers `limit == 1`, the sample reads as `low memory`. Then choose a free memory
between 1638 and 3686 MiB, as `test_low_memory_withholds_a_second_step_at_any_limit` does, define it in the test
(not by editing `LOW_MEMORY`), and say which value was chosen.

### 3.2 `test_a_line_that_cannot_be_read_keeps_the_machine_wide_limit` (L2, L3, L14)

| Given | When | Then |
|---|---|---|
| a regular file at `GOVERNOR / "line"` (parents made), `CALM` host | A (`governed()`) claims `agent` without a place; B (further controller) claims `ClaimSlot("agent", place=NEW_PLACE)` | A granted. No change in A's or B's answer has a reason starting `locks unavailable` (the slots still lock; the broken line is not a broken slot folder). B withheld with `limit == 1`, `running == 1` and a reason that starts `limit; line fault: `. |

### 3.3 `test_a_folder_that_cannot_be_locked_ignores_the_line_and_a_grant_leaves_the_place` (L10, scenario 16)

| # | Given / When | Then |
|---|---|---|
| 1 | A (`governed()`) claims `agent`; B claims `ClaimSlot("agent", place=NEW_PLACE)` | A granted; B withheld for `limit` with a place `p` not `None`. |
| 2 | the folder `SLOTS` is removed (with its contents) and a regular file is written at `SLOTS`, as `test_a_folder_that_cannot_be_locked_counts_in_this_process_and_says_so_once` does | — |
| 3 | B asks `ClaimSlot("agent", ceiling=0, place=p)` | `reason == "project ceiling"` exactly (no `; line fault` suffix), `place == p`, `running == 0`. Its changes carry one `locks unavailable: ` change. |
| 4 | B asks `ClaimSlot("agent", place=p)` | `SlotGranted` with a negative hold. |
| 5 | the file at `SLOTS` is removed; C (a third controller) claims `ClaimSlot("agent", place=NEW_PLACE)` | `SlotGranted` (not withheld for `line`): B's grant in row 4 left its place. |

## 4. Tests and their tier

All three are use-case tests in `tests/modules/resources/application/test_claim_slot_adaptive.py`: the real
`ResourcesController`, wired by `bootstrap/` through `wired_app`, with only the edges faked (clock, host files, data
folder sandbox). This tier is the one that sees the governor, the sampler, the flock slot files and the line together,
which is what the card proves; a unit test of `slot_verdict` cannot show the ring-read limit or the fallback, and an
acceptance test would not control the clock or the host files.

The card's rule "one Given / When / Then table of `pytest.param` rows" is not followed literally: the three tests are
ordered sequences over shared machine state, the card names each as one function, and the file's existing tests are
plain functions. Each test's tables above are its Given / When / Then.

## 5. Out of scope

- Any change in `unlit/` (the governor, the line, the slot files, the sampler, the control law). A test that exposes
  a defect of the line is reported with the failing test; no code is changed.
- Editing existing tests or helpers of the file, `LOW_MEMORY` included; anything in `tests/fakes/`.
- The line without adaptive mode (cards 1.1-1.8, `test_claim_slot_line.py`, `test_leave_line.py`).
- The workflow side: a claim carrying a place from a step's wait (plan card 10, milestone card 2.1), the waiting text
  (plan card 11, 2.2), docs and the switch (plan cards 12-13, 1.10 and 3.1).
- `UNLIT_RESOURCES=off` (the other half of L10) and fixed mode.

## 6. Size and verification

About 90 lines added, one file. Step checks only:
`uv run pytest -q tests/modules/resources/application/test_claim_slot_adaptive.py`, `uv run ruff check`,
`uv run xarch check --strict`. The verify step runs the full gates.

---

# 1.9 tests: the line in adaptive mode — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Three use-case tests prove that the slot line keeps its rules beside adaptive mode's memory check, its ring-read limit and its in-process fallback, with no change of code.

**Architecture:** Tests only, in `tests/modules/resources/application/test_claim_slot_adaptive.py`. Each test drives real `ResourcesController`s wired by `wired_app` over the edge fakes (clock, host files, sandbox data folder); one controller is one process with its own place numbering, all on one machine and one clock. The clock moves only by `fakes.clock.advance(SAMPLE_SECONDS)`, so every sample is placed exactly.

**Tech Stack:** Python 3, pytest, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/1-9-tests-the-line-in-a27ee904.md` (copied in full at the top of this file, before the plan).

## Global Constraints

- No change in `unlit/`. A test that fails because the line misbehaves is reported with the failing test; no code is changed.
- The only file changed is `tests/modules/resources/application/test_claim_slot_adaptive.py`: `import shutil` and `NEW_PLACE` added to its imports, one one-line helper `gate`, and three test functions, all at the end of the file.
- No edit of an existing test or helper of that file, `LOW_MEMORY` included; nothing added to `tests/fakes/`; nothing imported from `test_claim_slot_line.py`.
- No fake or stand-in for the line; no sleep; no wall clock; time moves only through `fakes.clock.advance(SAMPLE_SECONDS)`.
- No `#` comments in `tests/` (tool directives stay). No at sign before a name in test text.
- Temporary files only inside the sandbox of `tests/fakes/edges.py` (`GOVERNOR`, `SLOTS` are under `DATA`).
- For answers that carry `changes` the tests assert fields (`limit`, `running`, `reason`, `place`), never the whole object.
- `ruff` line length is 140.
- Step rule: never run the whole suite, a whole folder, `uv run pytest -q -n 4`, or a long command in the background. Allowed commands:
  - `uv run pytest -q tests/modules/resources/application/test_claim_slot_adaptive.py` (or one test id of it)
  - `uv run ruff check`
  - `uv run xarch check --strict`
- Stop conditions: an existing test of the file fails; a new test fails at a row other than the one the stop condition of spec 3.1 names; `xarch` asks for a change outside this file. Stop and report, do not adapt code.
- Hand commits on a card branch carry the `Plan-Hash` trailer that the run gives; if the run gave you one, add it to each commit message.

## Review Focus

1. A sample with short memory must not be read as `low memory` and cut the `gate` limit to 1 — Task 1 asserts `limit == 2` on the ask after `LOW_MEMORY` is written (spec 3.1 row 3), and the stop condition says what to do if it does not hold.
2. A release must not take a sample when the clock has not moved, or the line test would see a different reading — Task 1 asserts `len(samples()) == 5` before and after A's two releases.
3. A broken line must not be mistaken for broken slot locks (no in-process fallback, no `locks unavailable` change), and the claim that named no place must not carry the fault — Task 2 asserts no `locks unavailable` change on either answer and that A is granted.
4. A withheld claim whose line could not give a ticket still answers a place to name at the next ask — Task 2 asserts `faulted.place is not None`.
5. A ticket dropped by an in-process grant leaves its file on disk; the next asker must count it dead, not ahead — Task 3 row 5 asserts C is granted on `NEW_PLACE`.

---

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `tests/modules/resources/application/test_claim_slot_adaptive.py` | modify | `import shutil` (Task 3), `NEW_PLACE` in the contract import (Task 1), helper `gate` and `test_low_memory_with_nothing_running_starts_the_first_in_line_only` (Task 1), `test_a_line_that_cannot_be_read_keeps_the_machine_wide_limit` (Task 2), `test_a_folder_that_cannot_be_locked_ignores_the_line_and_a_grant_leaves_the_place` (Task 3) |

Facts the tests rely on (traced in `unlit/modules/resources/application/services/governor_service.py`, `logic/slot_grant.py`, `logic/control_law.py`, `services/sampler_service.py`, `services/line_service.py`, `adapters/flock_slot_line.py`, `adapters/flock_slot_files.py`):

- `adaptive()` gives `agents_max = 4`, `gates_max = 4`; the `gate` cost is 2048 MiB (`DEFAULT_COST_MB`), the reserve on the 16 GiB machine is `16384 // 10 = 1638` MiB. `LOW_MEMORY` (`2048000 kB` = 2000 MiB) is not `low memory` (2000 ≥ 1638), not calm for `gate` and short for `gate` (2000 < 3686).
- A sample is taken by a claim (and quietly by a release) only when the ring's newest sample is 15 s old or more; every claim after a clock move by `SAMPLE_SECONDS` takes exactly one.
- Each class starts at limit 1 at the first sample; the fourth calm sample in a row with the class full raises it by one (`START_RAISE_RECORDS = 4`).
- `slot_verdict` order: `limit`, `memory` (short and at least one running), `project ceiling`, `line`.
- Places are numbered per controller from 1; each controller has its own `FlockSlotLine`, so a ticket of another controller counts as alive while held.
- `FlockSlotFiles.claim` raises `SlotLocksUnavailable` when `SLOTS/<kind>` cannot be made; the governor then decides in process: holds `-2`, `-3`, …, the first such claim carrying one `locks unavailable: <error>` change, and a grant drops the place's ticket (`LineService.leave`), whose file stays and is unlinked by the next `ahead` probe as dead.

---

### Task 1: low memory with nothing running starts the first in line only

**Files:**
- Modify: `tests/modules/resources/application/test_claim_slot_adaptive.py:9` (the contract import) and the end of the file
- Test: same file

**Interfaces:**
- Consumes (all in the file already): `governed() -> tuple[FakeEdges, ResourcesController]`, `samples() -> tuple[Sample, ...]`, `LOW_MEMORY`, `HOST`, `write_host`, `wired_app`, `SAMPLE_SECONDS`; `NEW_PLACE: int` (value 0) from `unlit.modules.resources.contract`.
- Produces: `gate(place: int | None = None) -> ClaimSlot`, the `gate` claim naming `place`, no project ceiling. Tasks 2 and 3 do not use it; it is placed before Task 1's test.

- [ ] **Step 1: Add `NEW_PLACE` to the contract import**

Replace line 9 of `tests/modules/resources/application/test_claim_slot_adaptive.py`:

```python
from unlit.modules.resources.contract import ClaimSlot, LimitChanged, ReleaseSlot, SlotGranted, SlotReleased, SlotUnknown, SlotWithheld
```

with:

```python
from unlit.modules.resources.contract import (
    NEW_PLACE,
    ClaimSlot,
    LimitChanged,
    ReleaseSlot,
    SlotGranted,
    SlotReleased,
    SlotUnknown,
    SlotWithheld,
)
```

(The single line with `NEW_PLACE, ` added is 146 characters, over the 140 limit, so it is wrapped the way `ruff` formats it.)

- [ ] **Step 2: Write the helper and the test at the end of the file**

Append to the end of `tests/modules/resources/application/test_claim_slot_adaptive.py`:

```python


def gate(place: int | None = None) -> ClaimSlot:
    return ClaimSlot("gate", None, place)


def test_low_memory_with_nothing_running_starts_the_first_in_line_only():
    fakes, a = governed()
    first = a.claim(gate())
    asks = []
    for _ in range(3):
        fakes.clock.advance(SAMPLE_SECONDS)
        asks.append(a.claim(gate()))
    assert isinstance(first, SlotGranted)
    assert [(ask.reason, ask.limit) for ask in asks[:2]] == [("limit", 1), ("limit", 1)]
    assert isinstance(asks[2], SlotGranted)
    b = wired_app(fakes, governed=True).resources
    c = wired_app(fakes, governed=True).resources
    waiting = [b.claim(gate(NEW_PLACE)), c.claim(gate(NEW_PLACE))]
    assert [(ask.reason, ask.limit, ask.running) for ask in waiting] == [("limit", 2, 2), ("limit", 2, 2)]
    assert [ask.place is None for ask in waiting] == [False, False]
    b_place, c_place = waiting[0].place, waiting[1].place
    write_host(HOST, LOW_MEMORY)
    fakes.clock.advance(SAMPLE_SECONDS)
    short = b.claim(gate(b_place))
    assert (short.reason, short.limit, short.place) == ("limit", 2, b_place)
    assert len(samples()) == 5
    assert [a.release(ReleaseSlot(hold)) for hold in (first.hold, asks[2].hold)] == [SlotReleased(), SlotReleased()]
    assert len(samples()) == 5
    behind = c.claim(gate(c_place))
    assert (behind.reason, behind.limit, behind.running) == ("line", 2, 0)
    assert isinstance(b.claim(gate(b_place)), SlotGranted)
    after = c.claim(gate(c_place))
    assert (after.reason, after.limit, after.running) == ("memory", 2, 1)
```

Why each value holds: samples 1-4 are taken by A's four claims (A's own `gate` slot counted from sample 2), sample 4 is the fourth calm one with the class full, so the `gate` limit becomes 2 and A's fourth claim is granted. B and C each get place 1 of their own numbering; B's ticket is first. Sample 5 (by B's ask after `LOW_MEMORY`) is short for `gate` but above the reserve, so the limit stays 2 and B is refused for `limit` (2 running). A's releases take no sample (clock not moved). C then has B ahead and 0 `line` refusals: `line`. B has nobody ahead and nothing runs: granted despite short memory. C then sees 1 running and short memory: `memory`.

- [ ] **Step 3: Run the test**

Run: `uv run pytest -q tests/modules/resources/application/test_claim_slot_adaptive.py::test_low_memory_with_nothing_running_starts_the_first_in_line_only`
Expected: PASS (1 passed). The behavior already exists; this card adds no code, so there is no RED step to make GREEN.

If it fails at `assert (short.reason, short.limit, short.place) == ("limit", 2, b_place)` with `short.limit == 1`, the sample reads as `low memory` (spec 3.1 stop condition). Then, without editing `LOW_MEMORY`, define inside the test a host with free memory between 1638 and 3686 MiB, as `test_low_memory_withholds_a_second_step_at_any_limit` does, for example by replacing `write_host(HOST, LOW_MEMORY)` with:

```python
    write_host(HOST, CALM | {"proc/meminfo": _meminfo(2560000)})
```

(2500 MiB), run again, and name the chosen value in the commit message and the report. Any other failure: stop and report the failing assertion; change no code.

- [ ] **Step 4: Run the whole file, ruff and xarch**

Run: `uv run pytest -q tests/modules/resources/application/test_claim_slot_adaptive.py`
Expected: all tests of the file pass.

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: exit 0, no finding.

- [ ] **Step 5: Commit**

```bash
git add tests/modules/resources/application/test_claim_slot_adaptive.py
git commit -m "test(resources): with low memory and nothing running only the first in line starts"
```

---

### Task 2: a line that cannot be read keeps the machine-wide limit

**Files:**
- Modify: end of `tests/modules/resources/application/test_claim_slot_adaptive.py`
- Test: same file

**Interfaces:**
- Consumes: `GOVERNOR` (`DATA / "unlit" / "governor"`), `governed()`, `AGENT` (`ClaimSlot("agent")`), `wired_app`, `NEW_PLACE` (imported by Task 1, Step 1; if Task 1 is not done, do its Step 1 first).
- Produces: nothing used by other tasks.

- [ ] **Step 1: Write the test at the end of the file**

Append to the end of `tests/modules/resources/application/test_claim_slot_adaptive.py`:

```python


def test_a_line_that_cannot_be_read_keeps_the_machine_wide_limit():
    GOVERNOR.mkdir(parents=True)
    (GOVERNOR / "line").write_text("", encoding="utf-8")
    fakes, a = governed()
    held = a.claim(AGENT)
    b = wired_app(fakes, governed=True).resources
    faulted = b.claim(ClaimSlot("agent", place=NEW_PLACE))
    assert isinstance(held, SlotGranted)
    reasons = [change.reason for result in (held, faulted) for change in result.changes]
    assert [reason for reason in reasons if reason.startswith("locks unavailable")] == []
    assert (faulted.limit, faulted.running) == (1, 1)
    assert faulted.reason.startswith("limit; line fault: ")
    assert faulted.place is not None
```

Why each value holds: A names no place, so the line is never touched and A takes the one `agent` slot of limit 1 (one sample, the start). B names `NEW_PLACE`: `FlockSlotLine.ahead` lists `line/agent` under a regular file (`NotADirectoryError`, an `OSError` but not `FileNotFoundError`), so `LineService.standing` notes a fault and answers `(0, 0)`; the verdict is `limit` (1 running of 1); `take` fails on `mkdir` the same way, the fault stays, and the place 1 is kept without a ticket. The slot folder works, so no `locks unavailable` change appears.

- [ ] **Step 2: Run the test**

Run: `uv run pytest -q tests/modules/resources/application/test_claim_slot_adaptive.py::test_a_line_that_cannot_be_read_keeps_the_machine_wide_limit`
Expected: PASS (1 passed). Any failure: stop and report the failing assertion; change no code.

- [ ] **Step 3: Run the whole file, ruff and xarch**

Run: `uv run pytest -q tests/modules/resources/application/test_claim_slot_adaptive.py`
Expected: all tests of the file pass.

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: exit 0, no finding.

- [ ] **Step 4: Commit**

```bash
git add tests/modules/resources/application/test_claim_slot_adaptive.py
git commit -m "test(resources): a slot line that cannot be read keeps the machine-wide limit and names its fault"
```

---

### Task 3: a folder that cannot be locked ignores the line, and a grant leaves the place

**Files:**
- Modify: `tests/modules/resources/application/test_claim_slot_adaptive.py:1-2` (add `import shutil`) and the end of the file
- Test: same file

**Interfaces:**
- Consumes: `SLOTS` (`GOVERNOR / "slots"`), `governed()`, `AGENT`, `wired_app`, `NEW_PLACE` (imported by Task 1, Step 1; if Task 1 is not done, do its Step 1 first), `shutil.rmtree`.
- Produces: nothing used by other tasks.

- [ ] **Step 1: Add `import shutil`**

Lines 1-2 of the file are:

```python
"""Use case: claim a slot in adaptive mode, the limit sampled at the gate and replayed from the ring."""
from collections.abc import Mapping
```

Make them:

```python
"""Use case: claim a slot in adaptive mode, the limit sampled at the gate and replayed from the ring."""
import shutil
from collections.abc import Mapping
```

- [ ] **Step 2: Write the test at the end of the file**

Append to the end of `tests/modules/resources/application/test_claim_slot_adaptive.py`:

```python


def test_a_folder_that_cannot_be_locked_ignores_the_line_and_a_grant_leaves_the_place():
    fakes, a = governed()
    held = a.claim(AGENT)
    b = wired_app(fakes, governed=True).resources
    waiting = b.claim(ClaimSlot("agent", place=NEW_PLACE))
    assert isinstance(held, SlotGranted)
    assert (waiting.reason, waiting.place is None) == ("limit", False)
    place = waiting.place
    shutil.rmtree(SLOTS)
    SLOTS.write_text("", encoding="utf-8")
    capped = b.claim(ClaimSlot("agent", ceiling=0, place=place))
    assert (capped.reason, capped.place, capped.running) == ("project ceiling", place, 0)
    assert [change.reason.startswith("locks unavailable: ") for change in capped.changes] == [True]
    assert b.claim(ClaimSlot("agent", place=place)) == SlotGranted(-2)
    SLOTS.unlink()
    c = wired_app(fakes, governed=True).resources
    assert isinstance(c.claim(ClaimSlot("agent", place=NEW_PLACE)), SlotGranted)
```

Why each value holds: A takes the one `agent` slot; B is refused for `limit` and gets place 1 with ticket 1. With a regular file at `SLOTS`, `FlockSlotFiles.claim` cannot make `SLOTS/agent` and raises `SlotLocksUnavailable`; the governor decides in process with no in-process hold of B yet: the ceiling 0 refuses, reason exactly `project ceiling` (the line is not asked, so no `; line fault` suffix), `place` is `cmd.place`, `running` 0, and this first fallback claim carries one `locks unavailable: ` change. The next ask is granted in process with hold `-2` (`FIRST_LOCAL_HOLD`) and no change (the fallback change is told once; the clock has not moved, so no new sample), and the grant leaves B's place, dropping its ticket. With `SLOTS` gone again, C (a third controller) finds the folder free (A's slot file went with `rmtree`) and B's ticket file unlocked, so nobody is ahead: granted. Had B's grant kept its place, C would be refused for `line`.

- [ ] **Step 3: Run the test**

Run: `uv run pytest -q tests/modules/resources/application/test_claim_slot_adaptive.py::test_a_folder_that_cannot_be_locked_ignores_the_line_and_a_grant_leaves_the_place`
Expected: PASS (1 passed). Any failure: stop and report the failing assertion; change no code.

- [ ] **Step 4: Run the whole file, ruff and xarch**

Run: `uv run pytest -q tests/modules/resources/application/test_claim_slot_adaptive.py`
Expected: all tests of the file pass.

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: exit 0, no finding.

- [ ] **Step 5: Commit**

```bash
git add tests/modules/resources/application/test_claim_slot_adaptive.py
git commit -m "test(resources): with the slot folder unlockable the line is ignored and a grant leaves its place"
```

---

## Self-review (done by the planner)

1. **Spec coverage.** 3.1 rows 1-7 → Task 1 (row 1: `first`, `asks`; row 2: `waiting` with `limit == 2`; row 3: `short`; row 4: releases and `len(samples()) == 5`; rows 5-7: `behind`, B's grant, `after`); the 3.1 stop condition → Task 1 Step 3. 3.2 → Task 2. 3.3 rows 1-5 → Task 3. §4 tier: all three use `governed()`/`wired_app`. §5 out of scope: no `unlit/` change, no existing test or `LOW_MEMORY` edited. §6: one file, step checks as listed.
2. **Deviation from spec §1.** Besides `NEW_PLACE`, the file gains `import shutil` (spec 3.3 row 2 removes `SLOTS` with its contents; `shutil.rmtree` is that removal) and the one-line helper `gate` that spec §3 allows. The contract import is wrapped because the one-line form would pass the 140-character limit.
3. **Placeholders.** None: every step has its code or command and expected output.
4. **Names.** `gate`, `governed`, `wired_app`, `samples`, `SAMPLE_SECONDS`, `LOW_MEMORY`, `CALM`, `_meminfo`, `HOST`, `write_host`, `GOVERNOR`, `SLOTS`, `AGENT`, `NEW_PLACE`, `ClaimSlot(kind, ceiling, place)`, `SlotGranted(hold, changes)`, `SlotWithheld(limit, running, reason, changes, place)`, `ReleaseSlot(hold)`, `SlotReleased()` match the file and the contract.
5. **Review Focus.** Each of its five lines has its assertion in the task named there.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 9e1c62b0 -->
