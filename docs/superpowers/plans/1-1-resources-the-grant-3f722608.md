# 1.1 resources: the grant of a slot is one pure rule — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The decision `GovernorService._take` makes when a slot is claimed becomes one pure function, `slot_verdict`, in `unlit/modules/resources/application/logic/slot_grant.py`, and no answer of `ClaimSlot` changes.

**Architecture:** A new pure-rule file in the `application/logic/` part of module `resources` holds two constants and `slot_verdict`. `GovernorService._take` calls it inside `decide` (under the class's gate lock, as now), records each verdict, and builds the withheld reason from the recorded verdict instead of computing it a second time. An adapter test proves `decide` runs while the gate lock is held.

**Tech Stack:** Python 3.13, pytest (+ xdist), ruff (line length 140), xarch.

**Spec:** `docs/superpowers/specs/1-1-resources-the-grant-3f722608.md` (copied in full at the end of this plan, under `## Appendix: the spec`).

## Global Constraints

- The reasons are checked in this order: `limit`, `memory`, `project ceiling`, `line`. The first three are today's, word for word.
- The line never grants: the function returns "start" (`None`) only when the three checks pass. The yield lifts only the `line` veto.
- `LINE_PATIENCE = 2`, `LINE_PATIENCE_MAX = 12`. Both are constants.
- With `ahead == 0` the function is today's expression, bit for bit.
- No clock: nothing in the rule reads a time. No I/O in `slot_grant.py`; it imports nothing outside the module's `logic/`, `domain/` and `unlit.kernel` (it needs no import at all).
- Nothing stored changes: no `runs.db` change, no new event kind, command, option or exit code.
- No `#` comments in `unlit/` or `tests/` (tool directives like `# noqa` excepted). Docstrings state the contract only.
- No existing test is edited; nothing is added to `tests/fakes/`; no sleeps, no wall clock; temporary files only under `tmp_path`.
- No at sign before a name in any docstring, commit message or test text.
- Not changed: `unlit/modules/resources/adapters/flock_slot_files.py`, `ports/slot_files.py`, `logic/control_law.py`, `logic/ceilings.py`, `services/sampler_service.py`, `services/machine_service.py`; methods `claim` (incl. its docstring), `view`, `release`, `_adaptive`, `_in_process` of `GovernorService`; `tests/recordings/`, `tests/fakes/`, `architecture/`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `uv.lock`.
- Size: about 140 changed lines over four files. If the change would pass 350 lines, stop and say so.
- Step rule: inside a step run only `uv run pytest -q <the four named files>`, `uv run ruff check`, `uv run xarch check --strict`. Never the whole suite or a whole folder; the verify step runs the full gates.
- Stop, and say so, if any of `tests/modules/resources/application/test_claim_slot.py`, `test_claim_slot_adaptive.py`, `test_release_slot.py`, `test_show_resources.py` changes its answer.

## Review Focus

1. The fallback reason when `decide` granted but no hold came back (the adapter found no free file): must stay `"project ceiling"`, not `None`, so `SlotWithheld.reason` stays a `str`. Task 2 writes it as `next(reversed(verdicts), None) or "project ceiling"`. No test can reach it without a fake of `SlotFiles`, and a fake of unlit's own code is not allowed, so a reviewer checks it by reading the code.
2. `decide` called more than once or not at all: `"busy"` must still come from `running is None`, never from an empty list; the reason must be the last verdict recorded (`reversed`, not `[0]`). Task 2 checks `running is None` before it reads the list. The existing `test_claim_slot.py` rows for busy pin this.
3. `ceiling == 0` must answer `"project ceiling"`, not be read as "no ceiling" by a truthiness test (`ceiling is not None`, never `if ceiling`). Task 1 pins it with the row `a project ceiling of 0` and the property products, which include `ceiling=0`.
4. `held` must be read at decide time (under the gate lock), as today, not before the claim: `self._slots.held(cmd.kind)` stays inside `decide`. Task 2's adapter test proves `decide` runs under the gate lock.
5. `passes` must never lift `limit`, `memory` or `project ceiling`. Task 1 pins it with the three `passes=99` rows and the L2 property test (`passes` 0..13, `ahead` 0..7).

---

## File Structure

| File | Action | Responsibility |
|---|---|---|
| `unlit/modules/resources/application/logic/slot_grant.py` | Create | The pure grant rule: `LINE_PATIENCE`, `LINE_PATIENCE_MAX`, `slot_verdict`. |
| `tests/modules/resources/application/logic/test_slot_grant.py` | Create | Unit tests: the verdict table and three property tests. |
| `unlit/modules/resources/application/services/governor_service.py` | Modify lines 8-9 (import) and 121-131 (`_take`) | `_take` decides through `slot_verdict` and reuses its verdict. |
| `tests/modules/resources/adapters/test_flock_slot_files.py` | Modify (append one test at the end, after line 284) | Proves `decide` runs while `gate.lock` is held. |

---

### Task 1: `slot_verdict`, the pure grant rule

**Files:**
- Create: `unlit/modules/resources/application/logic/slot_grant.py`
- Test: `tests/modules/resources/application/logic/test_slot_grant.py` (new; the folder and its `__init__.py` already exist)

**Interfaces:**
- Consumes: nothing.
- Produces: `LINE_PATIENCE: int = 2`, `LINE_PATIENCE_MAX: int = 12`, and
  `slot_verdict(*, running: int, limit: int, short: bool, held: int, ceiling: int | None, ahead: int = 0, passes: int = 0) -> str | None`
  returning `None` ("start") or one of `"limit"`, `"memory"`, `"project ceiling"`, `"line"`. Task 2 calls it with keyword arguments `running`, `limit`, `short`, `held`, `ceiling` only.

- [ ] **Step 1: Confirm where the files belong**

Run: `uv run xarch where unlit/modules/resources/application/logic/slot_grant.py` and `uv run xarch where tests/modules/resources/application/logic/test_slot_grant.py`
Expected: the first says `part: application/logic/ in module 'resources'`, `libraries: none`; the second says `kind: test, unit tier`.

- [ ] **Step 2: Write the failing test file**

Create `tests/modules/resources/application/logic/test_slot_grant.py` with exactly this content:

```python
import itertools

import pytest

from unlit.modules.resources.application.logic.slot_grant import LINE_PATIENCE, LINE_PATIENCE_MAX, slot_verdict


def _three_checks_pass(running: int, limit: int, short: bool, held: int, ceiling: int | None) -> bool:
    """True exactly when the limit, the memory check and the project ceiling all let a step start."""
    return running < limit and not (short and running >= 1) and (ceiling is None or held < ceiling)


_BASE = list(itertools.product(range(4), range(1, 4), (False, True), range(3), (None, 0, 1, 2)))


@pytest.mark.parametrize("running, limit, short, held, ceiling, ahead, passes, expected", [
    pytest.param(0, 2, False, 0, None, 0, 0, None, id="as today, start"),
    pytest.param(2, 2, False, 0, None, 0, 0, "limit", id="as today, limit"),
    pytest.param(3, 1, False, 0, None, 2, 9, "limit", id="a cut below the running; no yield against the limit"),
    pytest.param(1, 2, True, 0, None, 0, 0, "memory", id="as today, memory"),
    pytest.param(0, 2, True, 0, None, 0, 0, None, id="the floor, as today"),
    pytest.param(0, 4, False, 1, 1, 0, 0, "project ceiling", id="as today, project ceiling"),
    pytest.param(2, 2, False, 1, 1, 0, 0, "limit", id="limit before project ceiling, as today"),
    pytest.param(1, 2, True, 1, 1, 0, 0, "memory", id="memory before project ceiling, as today"),
    pytest.param(1, 2, False, 0, None, 1, 0, "line", id="one step ahead"),
    pytest.param(0, 4, False, 0, None, 1, 0, "line", id="one step ahead, even with three slots free"),
    pytest.param(0, 2, True, 0, None, 1, 0, "line", id="short memory, none running: the first in line starts, not this one"),
    pytest.param(1, 2, False, 0, None, 1, 1, "line", id="one yield is not enough"),
    pytest.param(1, 2, False, 0, None, 1, 2, None, id="refused twice in a row: the one ahead does not take it"),
    pytest.param(1, 2, False, 0, None, 2, 3, "line", id="two ahead need four"),
    pytest.param(1, 2, False, 0, None, 9, 12, None, id="the cap"),
    pytest.param(1, 2, True, 0, None, 1, 2, "memory", id="the yield lifts line only"),
    pytest.param(0, 2, False, 0, 0, 0, 0, "project ceiling", id="a project ceiling of 0 is a ceiling"),
    pytest.param(2, 2, False, 0, None, 1, 99, "limit", id="many passes do not lift the limit"),
    pytest.param(1, 2, True, 0, None, 1, 99, "memory", id="many passes do not lift memory"),
    pytest.param(0, 2, False, 1, 1, 1, 99, "project ceiling", id="many passes do not lift the project ceiling"),
])
def test_slot_verdict(running, limit, short, held, ceiling, ahead, passes, expected):
    verdict = slot_verdict(running=running, limit=limit, short=short, held=held, ceiling=ceiling, ahead=ahead, passes=passes)
    assert verdict == expected


def test_with_nobody_ahead_the_verdict_is_the_three_checks_of_before():
    assert all(
        (slot_verdict(running=running, limit=limit, short=short, held=held, ceiling=ceiling, passes=passes) is None)
        == _three_checks_pass(running, limit, short, held, ceiling)
        for (running, limit, short, held, ceiling), passes in itertools.product(_BASE, (0, 5))
    )


def test_the_line_never_starts_what_the_three_checks_refuse():
    assert all(
        _three_checks_pass(running, limit, short, held, ceiling)
        for (running, limit, short, held, ceiling), ahead, passes in itertools.product(_BASE, range(8), range(14))
        if slot_verdict(running=running, limit=limit, short=short, held=held, ceiling=ceiling, ahead=ahead, passes=passes) is None
    )


def test_anyone_ahead_means_line_until_the_patience_runs_out():
    assert all(
        slot_verdict(running=running, limit=limit, short=short, held=held, ceiling=ceiling, ahead=ahead, passes=passes)
        == ("line" if passes < min(LINE_PATIENCE * ahead, LINE_PATIENCE_MAX) else None)
        for (running, limit, short, held, ceiling), ahead, passes in itertools.product(_BASE, range(1, 8), range(14))
        if _three_checks_pass(running, limit, short, held, ceiling)
    )
```

Notes for the engineer: rows 1-16 are the 16 rows of design 4.2, in its order, each id being that row's "why" (made unique where the design repeats "as today"). Rows 17-20 are the spec's extra rows. `ahead=6` and `ahead=7` in the last test exercise the cap of 12. Check `ruff check` accepts the longest line (the `short memory` row): it must stay at or under 140 characters; if it does not, shorten the id to `"short memory, none running: the first in line starts"`.

- [ ] **Step 3: Run the test to verify it fails**

Run: `uv run pytest -q tests/modules/resources/application/logic/test_slot_grant.py`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.resources.application.logic.slot_grant'`.

- [ ] **Step 4: Write the implementation**

Create `unlit/modules/resources/application/logic/slot_grant.py` with exactly this content:

```python
LINE_PATIENCE = 2
"""The asks in a row answered `"line"` that each place ahead of an asker buys, before its next ask is no longer
refused for the line."""

LINE_PATIENCE_MAX = 12
"""The most asks in a row answered `"line"`, whatever the number of places ahead."""


def slot_verdict(
    *, running: int, limit: int, short: bool, held: int, ceiling: int | None, ahead: int = 0, passes: int = 0,
) -> str | None:
    """Whether a slot of a class may be taken now. `running` is the slots of the class held machine-wide, `limit` this
    process's limit for the class, `short` that free memory is below the reserve plus the class's cost, `held` the
    slots of the class this process holds, `ceiling` the project's ceiling (`None`: no ceiling, `0` refuses every
    slot), `ahead` the live places ahead of the asker in line and `passes` the asks in a row this place was answered
    `"line"` since the number ahead of it last fell. `None` means "start"; otherwise the answer is the first reason
    that holds, in this order: `"limit"` (`running` at or above `limit`), `"memory"` (`short` with at least one
    running), `"project ceiling"` (`held` at or above `ceiling`), `"line"` (anyone ahead and `passes` below
    `min(LINE_PATIENCE * ahead, LINE_PATIENCE_MAX)`). With `ahead` 0, `passes` has no effect. `passes` never lifts
    the first three reasons. Pure: reads no clock, does no I/O and raises nothing."""
    if running >= limit:
        return "limit"
    if short and running >= 1:
        return "memory"
    if ceiling is not None and held >= ceiling:
        return "project ceiling"
    if ahead > 0 and passes < min(LINE_PATIENCE * ahead, LINE_PATIENCE_MAX):
        return "line"
    return None
```

- [ ] **Step 5: Run the test to verify it passes**

Run: `uv run pytest -q tests/modules/resources/application/logic/test_slot_grant.py`
Expected: PASS, `23 passed` (20 table rows + 3 property tests).

- [ ] **Step 6: Lint and architecture check**

Run: `uv run ruff check` then `uv run xarch check --strict`
Expected: both clean. If `xarch check --strict` reports `slot_grant.py` as a file no non-test code reaches (a `weak` strict finding), that is cleared by Task 2, which imports it; do not change the profile. If the report is something else, fix it by its `fix:` line.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/resources/application/logic/slot_grant.py tests/modules/resources/application/logic/test_slot_grant.py
git commit -m "feat(resources): the grant of a slot is one pure rule, slot_verdict"
```

---

### Task 2: `_take` decides through `slot_verdict`; `decide` runs under the gate lock

**Files:**
- Modify: `unlit/modules/resources/application/services/governor_service.py:8-9` (add import) and `:121-131` (`_take`)
- Test: `tests/modules/resources/adapters/test_flock_slot_files.py` (append one test after the last line, 284)
- Regression (unedited): `tests/modules/resources/application/test_claim_slot.py`, `tests/modules/resources/application/test_claim_slot_adaptive.py`

**Interfaces:**
- Consumes: `slot_verdict(*, running, limit, short, held, ceiling, ahead=0, passes=0) -> str | None` from Task 1, module `unlit.modules.resources.application.logic.slot_grant`. `FlockSlotFiles.claim(kind, span, decide) -> tuple[int | None, int | None]` (unchanged), `FlockSlotFiles.release(hold) -> bool`, and the test file's helpers `_files(tmp_path) -> FlockSlotFiles` and `_is_held(path) -> bool`.
- Produces: no new public name. `GovernorService.claim` answers exactly as before.

- [ ] **Step 1: Write the adapter test**

Append to the end of `tests/modules/resources/adapters/test_flock_slot_files.py` (after `test_a_counting_reader_takes_no_slot`, with two blank lines before it):

```python


def test_decide_runs_while_the_gate_lock_is_held(tmp_path: Path):
    files = _files(tmp_path)
    gate = tmp_path / "slots" / "agent" / "gate.lock"
    seen: list[bool] = []

    def decide(running: int) -> bool:
        seen.append(_is_held(gate))
        return True

    hold, _ = files.claim("agent", 4, decide)
    assert (seen, _is_held(gate)) == ([True], False)
    assert files.release(hold) is True
```

This test pins behaviour the adapter already has (the spec forbids changing `flock_slot_files.py`), so it passes at once; it is the proof that the `held` read inside `decide` happens under the gate lock.

- [ ] **Step 2: Run the adapter test**

Run: `uv run pytest -q tests/modules/resources/adapters/test_flock_slot_files.py`
Expected: PASS, every test of the file, the new one included. If the new test fails, stop and say so: the adapter does not hold the gate lock while `decide` runs, and the line of later cards cannot stand on it.

- [ ] **Step 3: Record the claim tests' answers before the change**

Run: `uv run pytest -q tests/modules/resources/application/test_claim_slot.py tests/modules/resources/application/test_claim_slot_adaptive.py`
Expected: PASS. Note the count; it must be the same after Step 5.

- [ ] **Step 4: Change `_take`**

In `unlit/modules/resources/application/services/governor_service.py`, after line 8 (`from unlit.modules.resources.application.logic.resources_view import resources_view`) insert:

```python
from unlit.modules.resources.application.logic.slot_grant import slot_verdict
```

Then replace lines 121-131, which are now 122-132:

```python
    def _take(self, cmd: ClaimSlot, limit: int, short: bool, changes: tuple[LimitChanged, ...]) -> SlotGranted | SlotWithheld:
        def decide(running: int) -> bool:
            return running < limit and not (short and running >= 1) and (cmd.ceiling is None or self._slots.held(cmd.kind) < cmd.ceiling)

        hold, running = self._slots.claim(cmd.kind, limit, decide)
        if hold is not None:
            return SlotGranted(hold, changes)
        if running is None:
            return SlotWithheld(limit, UNCOUNTED, "busy", changes)
        reason = "limit" if running >= limit else "memory" if short and running >= 1 else "project ceiling"
        return SlotWithheld(limit, running, reason, changes)
```

with:

```python
    def _take(self, cmd: ClaimSlot, limit: int, short: bool, changes: tuple[LimitChanged, ...]) -> SlotGranted | SlotWithheld:
        verdicts: list[str | None] = []

        def decide(running: int) -> bool:
            verdict = slot_verdict(running=running, limit=limit, short=short, held=self._slots.held(cmd.kind), ceiling=cmd.ceiling)
            verdicts.append(verdict)
            return verdict is None

        hold, running = self._slots.claim(cmd.kind, limit, decide)
        if hold is not None:
            return SlotGranted(hold, changes)
        if running is None:
            return SlotWithheld(limit, UNCOUNTED, "busy", changes)
        return SlotWithheld(limit, running, next(reversed(verdicts), None) or "project ceiling", changes)
```

Why each piece (do not write these as comments; the file takes none):
- `self._slots.held(cmd.kind)` stays inside `decide`, so `held` is read under the gate lock, as before. Whatever it raises propagates, as before.
- `"busy"` is decided by `running is None` before the list is read, so an empty list never produces a reason.
- `next(reversed(verdicts), None)` is the last verdict recorded; `or "project ceiling"` keeps today's answer for the corner where `decide` said start (`None`) but the adapter kept no file, and for an empty list, so the reason is always a `str`. Today's line 130 gave `"project ceiling"` for exactly those inputs.
- Neither `ahead` nor `passes` is passed, so `"line"` is never answered.
- The `claim` docstring (lines 43-59) stays as it is.

- [ ] **Step 5: Run the regression and new tests**

Run: `uv run pytest -q tests/modules/resources/application/logic/test_slot_grant.py tests/modules/resources/adapters/test_flock_slot_files.py tests/modules/resources/application/test_claim_slot.py tests/modules/resources/application/test_claim_slot_adaptive.py`
Expected: PASS, with the claim tests' count the same as in Step 3. If any claim test fails, stop and say so (card "Stop, and say so, if"); do not edit the test.

- [ ] **Step 6: Lint and architecture check**

Run: `uv run ruff check` then `uv run xarch check --strict`
Expected: both clean (the import sits in sorted order after `logic.resources_view`, so ruff's `I` rule is satisfied; the new `decide` line is under 140 characters).

- [ ] **Step 7: Check the size**

Run: `git diff --stat HEAD~1 -- unlit tests` and `git diff --stat -- unlit tests`
Expected: the two tasks together change roughly 140 lines over four files. Over 350 lines: stop and say so.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/resources/application/services/governor_service.py tests/modules/resources/adapters/test_flock_slot_files.py
git commit -m "refactor(resources): a claim decides through slot_verdict, under the gate lock"
```

---

## Self-review against the spec

- 3.1 names, body, docstrings and edge results: Task 1 Step 4 (body verbatim from design 4.2); edges pinned by Task 1 rows `a project ceiling of 0 is a ceiling`, the three `many passes` rows, `the cap` and `ahead` 6..7 in the patience property, `passes` (0, 5) with `ahead` 0 in the first property.
- 3.2 `_take`: Task 2 Step 4 (calls with five keyword arguments, list local to `_take`, returns `verdict is None`, line 130 removed, `busy` unchanged, fallback `"project ceiling"`, `claim` docstring untouched, import after `logic.resources_view`).
- 3.3 nothing changes: Task 2 Steps 3 and 5 run `test_claim_slot.py` and `test_claim_slot_adaptive.py`; `test_release_slot.py` and `test_show_resources.py` are left to the verify step's full gate (the step rule allows only the four named files).
- 4 tests: all five named tests are written in full, in the named files and tiers; the 16 design rows plus the four extra rows are in the table.
- 5 error paths: `slot_verdict` has none; `decide` propagates `held`'s errors unchanged; `_adaptive` and `_in_process` are untouched.
- 6 out of scope and 7 size: Global Constraints; Task 2 Step 7.
- Placeholder scan: none. Names consistent: `slot_verdict`, `LINE_PATIENCE`, `LINE_PATIENCE_MAX`, `_files`, `_is_held`, `verdicts`.

## Appendix: the spec

# 1.1 resources: the grant of a slot is one pure rule — design spec

Card `3f722608` (plan card 1 of the slot line, Plan-Key `slot-line/rule`).

Parent design: `docs/superpowers/specs/2026-12-29-slot-line-design.md` on the local branch `docs/slot-line-spec`
(read with `git show docs/slot-line-spec:docs/superpowers/specs/2026-12-29-slot-line-design.md`). Line numbers below
are lines of that file. Parent plan: `docs/superpowers/plans/2026-12-29-slot-line.md`, section `## Card 1:` on the
same branch. Where this spec, the card, the plan and the design differ, the card is right.

## 1. Goal

The decision that `GovernorService._take` makes when a slot is claimed becomes one pure function,
`slot_verdict`, in a new file `unlit/modules/resources/application/logic/slot_grant.py`. No answer of `ClaimSlot`
changes. The function already knows the reason `line` (a step ahead in line), but no caller passes `ahead` or
`passes` in this card, so `line` is never answered by the running software after this card.

## 2. Inherited constraints

| Source | Constraint |
|---|---|
| design D2, L53-61 | The reasons are checked in this order: `limit`, `memory`, `project ceiling`, `line`. The first three are today's, word for word. |
| design D3, L63-65 | The line never grants: the function returns "start" only when the three checks pass. The yield lifts only the `line` veto. |
| design D4, L67-71 | The yield: `LINE_PATIENCE = 2` asks per place ahead, at most `LINE_PATIENCE_MAX = 12`. Both are constants. |
| design 4.2, L142-168 | The body of `slot_verdict`, whole, and its argument meanings. With `ahead == 0` the function is today's expression, bit for bit. |
| design 4.2, L170-187 | The 16-row table of verdicts; every row is one test row. |
| design L2, L28 | Never above the limit: the line only adds refusals. |
| design L1, L27 and L4, L30 | Order, and the bound `min(2 x places ahead, 12)` asks in a row. |
| design L6, L32 | No clock: nothing in the rule reads a time. |
| design L11, L37 | Nothing stored changes: no `runs.db` change, no new event kind, command, option or exit code. |
| design 7 (tests), L450 | The unit test lives in `tests/modules/resources/application/logic/test_slot_grant.py`. |
| `CLAUDE.md`, card rules | No `#` comments; docstrings state the contract only; no existing test is edited; nothing added to `tests/fakes/`; no sleeps, no wall clock; `tmp_path` only. |

## 3. Observable behavior

### 3.1 `slot_grant.py` (new, part `application/logic/` of module `resources`)

Public names, exact:

```python
LINE_PATIENCE = 2
"""<contract docstring: the asks answered `line` that one place ahead buys before the next ask ignores the line>"""

LINE_PATIENCE_MAX = 12
"""<contract docstring: the most asks in a row answered `line`, whatever the number ahead>"""

def slot_verdict(
    *, running: int, limit: int, short: bool, held: int, ceiling: int | None, ahead: int = 0, passes: int = 0,
) -> str | None:
    if running >= limit:
        return "limit"
    if short and running >= 1:
        return "memory"
    if ceiling is not None and held >= ceiling:
        return "project ceiling"
    if ahead > 0 and passes < min(LINE_PATIENCE * ahead, LINE_PATIENCE_MAX):
        return "line"
    return None
```

The docstrings say what a caller can rely on (the planner writes the words): `running` is the slots of the class
held machine-wide; `limit` this process's limit; `short` that free memory is below the reserve plus the class's
cost; `held` the slots of the class this process holds; `ceiling` the project's ceiling (`None`: no ceiling);
`ahead` the live places ahead of the asker; `passes` the asks in a row this place was answered `line` since the
number ahead of it last fell. The answer is `None` for "start", else the first reason that holds, in the order
`"limit"`, `"memory"`, `"project ceiling"`, `"line"`. The function is pure: no I/O, no clock, no import outside the
module's `logic/` and `domain/` and `unlit.kernel` (the part rule `xarch where` gives).

Defined results for edge inputs (all follow from the body; the tests pin them):

- `ceiling == 0`: `"project ceiling"` whenever `limit` and `memory` do not refuse first.
- `passes` large (99): changes nothing against `limit`, `memory`, `project ceiling`; it lifts only `line`.
- `ahead >= 6`: the patience is the cap, 12.
- `ahead == 0`: `passes` has no effect at all.

### 3.2 `GovernorService._take` (`unlit/modules/resources/application/services/governor_service.py:121-131`)

- The inner `decide(running)` calls
  `slot_verdict(running=running, limit=limit, short=short, held=self._slots.held(cmd.kind), ceiling=cmd.ceiling)`,
  appends the verdict to a list local to `_take`, and returns `verdict is None`. It passes neither `ahead` nor
  `passes`.
- When the claim grants (`hold is not None`): `SlotGranted(hold, changes)`, as today.
- When the claim answers `running is None` (gate lock held elsewhere, `decide` not called): `SlotWithheld(limit,
  UNCOUNTED, "busy", changes)`, as today, unchanged.
- When the claim answers `(None, running)`: `SlotWithheld(limit, running, reason, changes)`, where `reason` is the
  verdict `decide` recorded. The line at `governor_service.py:130` that computes the reason a second time is removed.
- The one corner where `decide` said "start" yet no hold came back (the adapter found no free file) keeps today's
  answer: the recorded verdict is `None`, and the withheld reason falls back to `"project ceiling"`, which is what
  today's expression at line 130 gives for inputs that `decide` granted. The type of the reason stays `str`.
- The contract docstring of `claim` (lines 43-59) does not change: its contract is unchanged.

### 3.3 What must not change

Every answer of `ClaimSlot`. These pass unedited: `tests/modules/resources/application/test_claim_slot.py`,
`test_claim_slot_adaptive.py`, `test_release_slot.py`, `test_show_resources.py`. If any of them changes its answer,
the work stops and says so (card "Stop, and say so, if").

## 4. Tests

| Test | File | Tier | Why this tier |
|---|---|---|---|
| `test_slot_verdict` | `tests/modules/resources/application/logic/test_slot_grant.py` (new) | unit | `slot_verdict` is a pure function of `logic/`; a table of inputs to outputs is its whole contract. |
| `test_with_nobody_ahead_the_verdict_is_the_three_checks_of_before` | same | unit (property over a small product) | proves design 4.2, L168: with `ahead == 0` the function is today's expression bit for bit, so the refactor of `_take` changes no answer. |
| `test_the_line_never_starts_what_the_three_checks_refuse` | same | unit (property) | L2 / D3: the line only adds refusals. |
| `test_anyone_ahead_means_line_until_the_patience_runs_out` | same | unit (property) | L1, L4 / D4: the exact patience bound. |
| `test_decide_runs_while_the_gate_lock_is_held` | `tests/modules/resources/adapters/test_flock_slot_files.py` (add one test) | adapter (real flock files under `tmp_path`) | the line will stand on `decide` running under the class's gate lock; only the real adapter with real file locks can prove it. |
| existing claim tests, unedited | `tests/modules/resources/application/test_claim_slot*.py`, `test_release_slot.py`, `test_show_resources.py` | use case (wired as `bootstrap/` wires it) | prove `_take` answers as before through the real service. |

Details:

- `test_slot_verdict`: one `@pytest.mark.parametrize` table, each row a `pytest.param` with an `id`, columns
  `running, limit, short, held, ceiling, ahead, passes, expected`. One row for each of the 16 rows of design 4.2
  (L172-187), with the table's "why" as the id. Extra rows: a project ceiling of 0 (`running=0, limit=2,
  short=False, held=0, ceiling=0` → `"project ceiling"`); `passes=99` with `ahead=1` against `limit`
  (`running=2, limit=2`), `memory` (`running=1, limit=2, short=True`) and `project ceiling` (`held=1, ceiling=1`),
  each answering its reason unchanged.
- `test_with_nobody_ahead_the_verdict_is_the_three_checks_of_before`: `itertools.product` of running `range(4)`,
  limit `range(1, 4)`, short `(False, True)`, held `range(3)`, ceiling `(None, 0, 1, 2)`, passes `(0, 5)`; `ahead`
  left at 0. One `assert all(...)` that the verdict is `None` exactly when
  `running < limit and not (short and running >= 1) and (ceiling is None or held < ceiling)`.
- `test_the_line_never_starts_what_the_three_checks_refuse`: the same product with passes `range(14)` in place of
  `(0, 5)`, and ahead `range(8)` added; one `assert all(...)` that a verdict of `None` implies that expression.
- `test_anyone_ahead_means_line_until_the_patience_runs_out`: over the same product, restricted to rows where the
  three checks pass and `ahead > 0`; one `assert all(...)` that the verdict is `"line"` exactly when
  `passes < min(LINE_PATIENCE * ahead, LINE_PATIENCE_MAX)` and `None` otherwise. Uses the imported constants.
- `test_decide_runs_while_the_gate_lock_is_held`: `files = _files(tmp_path)`; gate path
  `tmp_path / "slots" / "agent" / "gate.lock"`; a `decide(running)` that appends `_is_held(gate)` to a list and
  returns `True`; `files.claim("agent", 4, decide)`; assert the list is `[True]` and `_is_held(gate)` is `False`
  after the claim. Uses the file's existing helpers `_files` and `_is_held`; no existing test is touched.

Allowed commands inside a step (card step rule):
`uv run pytest -q tests/modules/resources/application/logic/test_slot_grant.py tests/modules/resources/adapters/test_flock_slot_files.py tests/modules/resources/application/test_claim_slot.py tests/modules/resources/application/test_claim_slot_adaptive.py`,
`uv run ruff check`, `uv run xarch check --strict`. The verify step runs the full gates.

## 5. Error paths

- `slot_verdict` raises nothing for any `int`/`bool`/`None` input; it has no error path.
- `decide` propagates what `self._slots.held` raises, as today's `decide` did; the adapter keeps no file then
  (`flock_slot_files.py` claim contract).
- `SlotLocksUnavailable` from the claim still reaches `_adaptive`, which decides in process (`_in_process`,
  unchanged) — this card does not touch that path.

## 6. Out of scope

- Tickets, places, and any caller that passes `ahead` or `passes`: cards 1.2 to 1.7.
- The waiting text suffix, the `line/` folder, verification waiting in line: later cards (1.8 onwards, 2.x, 3.1).
- Not changed: `unlit/modules/resources/adapters/flock_slot_files.py`; `ports/slot_files.py`,
  `logic/control_law.py`, `logic/ceilings.py`, `services/sampler_service.py`, `services/machine_service.py`; the
  methods `view`, `release`, `_adaptive`, `_in_process` of `GovernorService`; limits and how they move, the memory
  check, the "swapping" cut; `tests/recordings/`, `tests/fakes/`, `architecture/`, `tests/architecture/`,
  `ruff.toml`, `pyproject.toml`, `uv.lock`.
- No stored-format change, no new command, option, event kind or exit code.

## 7. Size

About 140 changed lines (code about 35, tests about 105) over four files, under the 300-line and 10-file limits of
`unlit plan check`. If the change would pass 350 lines, stop and say so; the natural split is the property tests of
`test_slot_grant.py` into a second card.

## 8. Plan handoff notes

- One task suffices or two: (1) `slot_grant.py` with `test_slot_grant.py` (TDD, pure); (2) `_take` uses it, plus
  the adapter test, with the existing claim tests as the regression proof.
- Run `uv run xarch where unlit/modules/resources/application/logic/slot_grant.py` and
  `uv run xarch where tests/modules/resources/application/logic/test_slot_grant.py` before creating them.
- The import in `governor_service.py` goes in alphabetical order after `logic.resources_view` (line 8).
- No at sign before a name in any docstring, commit message or test text.

## Review Focus

1. The fallback reason when `decide` granted but no hold came back: must stay `"project ceiling"`, not `None`, so
   `SlotWithheld.reason` stays a `str`.
2. `decide` called more than once or not at all: `busy` must still come from `running is None`, never from an empty
   list; the reason must be the last verdict recorded.
3. `ceiling == 0` must answer `"project ceiling"`, not be read as "no ceiling" by a truthiness test.
4. `held` must be read at decide time (under the gate lock), as today, not before the claim.
5. `passes` must never lift `limit`, `memory` or `project ceiling` (the 99 rows and the L2 property test pin it).
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 0cc1ec9e -->
