# 1.1 resources: a class's cost rises at once and falls slowly — design spec

Card `2b19e84c` (plan card 5.1, Plan-Key `small-faults/settled`). Parent design:
`docs/superpowers/specs/2026-12-30-small-faults-design.md`, section 7.2 (F5.1 to F5.4, lines 500-511), section 7.4
(decisions, lines 535-543) and section 7.6 (README, lines 560-563). Parent plan:
`docs/superpowers/plans/2026-12-30-small-faults.md`, "Card 5.1" (lines 72-121). Where this spec and the card differ
from the plan or the design, the card is right (card, "Read first").

## 1. Problem

The cost of a class (`agent`, `gate`) is today the 90th percentile of the `need_mb` of its newest `COST_WINDOW` = 50
measured steps (`unlit/modules/resources/application/logic/step_cost.py:14-21`,
`unlit/modules/resources/application/services/machine_service.py:64-71`). Fifty light steps in a row erase the memory
of every heavier step before them, so the governor can admit more steps than the machine can hold when the heavy
kind comes back. The fix keeps today's fast rise and adds a slow fall: a second, longer window at a higher
percentile, and the cost is the larger of the two.

## 2. Behaviour wanted

- **B1 (F5.1, design 7.2 l.502-504).** For each class, `MachineService.costs()` gives
  `max(class_cost(recent(kind), DEFAULT_COST_MB[kind]), settled_cost(settled(kind), DEFAULT_COST_MB[kind]))`, read
  from the store at every call (as today, `test_the_costs_are_read_at_each_show`).
- **B2 (F5.1).** `settled(kind)` is the newest `COST_LONG_WINDOW` = 500 measured steps of the class, newest first.
  With fewer than 500 recorded it is all of them.
- **B3 (card contract).** `settled_cost(uses, default)`: `default` when `len(uses) < COST_MINIMUM` (5); else, of the
  `n` values of `need_mb` sorted ascending, the one at the 1-based rank `ceil(COST_LONG_PERCENT * n / 100)` with
  `COST_LONG_PERCENT` = 95, computed in integers (`-(-95 * n // 100)`), as `class_cost` computes its rank. The order
  of `uses` does not matter. The result may be above or below `default`.
- **B4 (F5.2, design 7.2 l.505-506).** The cost is never below today's value (the max includes `class_cost` of the
  same 50 steps) and rises at least as fast: a heavy step among the newest 50 counts exactly as today.
- **B5 (F5.3, design 7.2 l.507-508).** With fewer than `COST_MINIMUM` steps of a class the cost is its default. A
  store that refuses (`StepCostsRefused`) makes both `recent` and `settled` give `()`, so the defaults, as today.
- **B6 (F5.4, design 7.2 l.509-511; design 7.4 l.537-539).** Two reads per class per call: `ShowStepCosts(kind, 50)`
  and `ShowStepCosts(kind, 500)`. Not one read of 500 cut in two: an existing adapter test pins the read of 50.
  500 is the largest `limit` `ShowStepCosts` allows (`unlit/modules/runstore/contract/commands.py:383-387`).

### Worked numbers (the store orders by `seq DESC`, so the last row written is the newest)

| Steps written, oldest first | newest 50, p90 rank | all (≤500), p95 rank | cost |
|---|---|---|---|
| 450 × 5000, 50 × 4000 (gate) | 45 → 4000 | 475 of 500 → 5000 | 5000 (today 4000) |
| 490 × 2000, 10 × 5000 (gate) | 45 → 5000 | 475 → 2000 | 5000 (today 5000) |
| 26 × 5000, 474 × 2000 (gate) | 45 → 2000 | 475 → 5000 | 5000 (today 2000) |
| 25 × 5000, 475 × 2000 (gate) | 45 → 2000 | 475 → 2000 | 2000 (today 2000) |
| 4 × 5000, 56 × 2000 (gate) | 45 → 2000 | 57 of 60 → 5000 | 5000 (today 2000) |
| 450 × 3000, 50 × 500 (agent) | 45 → 500 | 475 → 3000 | agent 3000, gate 2048 (today agent 500) |

## 3. Contract by file

- `unlit/modules/resources/domain/limits.py`: after `COST_WINDOW` (line 53-54), add `COST_LONG_WINDOW = 500` with
  the docstring "How many of the newest measured steps of a class the long window of its cost holds." and
  `COST_LONG_PERCENT = 95` with "The percentile of the long window a class's cost is held at." (wording free; contract
  only).
- `unlit/modules/resources/application/logic/step_cost.py`: add `settled_cost(uses: Sequence[StepUse], default: int)
  -> int` beside `class_cost`, docstring stating B3. `class_cost` and `need_mb` unchanged.
- `unlit/modules/resources/application/ports/step_costs.py`: add `settled(self, kind: SlotKind) -> tuple[StepUse,
  ...]` to `StepCosts`, docstring: "The newest `COST_LONG_WINDOW` measured steps of the class `kind`, newest first;
  all of them when fewer are recorded; `()` when none is recorded or the store refuses." `recent` unchanged.
- `unlit/modules/resources/adapters/runstore_step_costs.py`: add `settled`, the same `match` as `recent` but asking
  `ShowStepCosts(kind, COST_LONG_WINDOW)`. `recent` unchanged. A shared private helper is allowed only if `recent`'s
  observable behaviour and its three existing tests are unchanged.
- `unlit/modules/resources/application/services/machine_service.py`: `costs()` per B1; docstring says the cost of a
  class is the larger of `class_cost` of its `recent` steps and `settled_cost` of its `settled` steps, its
  `DEFAULT_COST_MB` the default of both, read at every call, and that a refusing store gives the defaults.
- `README.md`, heading "Resources", the paragraph that starts **Costs.** (now two lines, "Each agent attempt and each
  suite records a `step_cost` event; ..."): append exactly "The cost of a class is the larger of the 90th percentile
  of its newest 50 steps and the 95th of its newest 500, so it rises at once and falls slowly." Rewrap only that
  paragraph so no line passes 120 characters. Nothing else in "Resources" changes (design 7.6 l.560-563).

No other file changes. `RunstoreStepCosts` is the only implementer of `StepCosts` (wired at
`unlit/bootstrap/app.py:363`); no fake in `tests/fakes/` implements it, so nothing is added there.

## 4. Error paths

- Store refuses (`StepCostsRefused`, e.g. a `runs.db` of a newer `unlit`): `settled` gives `()`; `settled_cost(())`
  gives the default; with `recent` also `()`, `costs()` gives `DEFAULT_COST_MB`. Pinned by the existing row
  "a refusing store gives the default costs" and the new adapter test.
- No `runs.db`: unchanged; existing `test_no_run_database_gives_the_default_costs_and_makes_none` must still pass
  (the second read must not create the file either; it goes through the same reader).
- Fewer than 5 steps: default for the long window too (new logic test).

## 5. Tests

Tiers per `docs/project/testing.md` section 1: `application/logic/` and `adapters/` (with a scripted runstore) are
the unit tier; a use case through `ResourcesController` wired as `bootstrap/` wires it is the integration tier.
No test edits an existing test; tests are only added to the three named files. No `#` comments, no sleeps, no wall
clock.

### 5.1 Unit, `tests/modules/resources/application/logic/test_step_cost.py` (pure rule over values), with its `uses_of`

- `test_twenty_give_the_nineteenth_smallest`: 20 distinct needs, shuffled; rank `ceil(95*20/100)` = 19.
- `test_five_hundred_give_the_four_hundred_and_seventy_fifth_smallest`: needs 1..500 in descending order (e.g.
  `range(500, 0, -1)`); result 475.
- `test_fewer_than_the_minimum_give_the_default_for_the_long_window_too`: four uses, default 1024 → 1024.

All three fail today (`settled_cost` does not exist).

### 5.2 Unit, `tests/modules/resources/adapters/test_runstore_step_costs.py` (translation over a scripted edge), with its `_Answering`

- `test_the_settled_costs_are_the_newest_five_hundred_the_store_shows`: `_Answering(StepCostsShown((two entries)))`;
  `settled("gate")` gives the two `StepUse` values in the store's order, and `asked == [ShowStepCosts("gate", 500)]`
  (asked once).
- `test_a_refusing_store_gives_no_settled_costs`: `StepCostsRefused(...)` → `settled("gate") == ()`.

### 5.3 Integration, `tests/modules/resources/application/test_show_resources.py` (use case through the real wiring and real SQLite store, only edges faked)

Each: `write_host(HOST, MACHINE)`, `resources = controller(governed=True)`, rows written with `write_step_costs`
(one run id, e.g. `(1, "r1", step(kind, mb))`, last written newest), `step`'s defaults (cpu 1.0 below wall 2.0, so
need = peak), then `resources.show(ShowResources()).view["costs"]` compared with the whole costs dict.

- `test_a_cost_that_fell_in_the_newest_fifty_is_held_by_the_long_window`: row 1 of §2 → `{"agent_mb": 1024,
  "gate_mb": 5000}`. Fails today (4000).
- `test_ten_heavy_steps_among_the_newest_fifty_count_at_once`: row 2 → gate 5000. **Guard**: passes today.
- `test_twenty_six_heavy_steps_of_five_hundred_hold_the_cost_and_twenty_five_do_not`: one `pytest.mark.parametrize`
  table, columns given / when / then, two `pytest.param` rows with `id`s: 26 heavy then 474 light → 5000 (fails
  today); 25 heavy then 475 light → 2000 (**guard**, passes today). Heavy rows are older than the newest 50.
- `test_fewer_steps_than_the_long_window_are_judged_on_all_of_them`: row 5 (60 suites, 4 heavy among the oldest 10)
  → 5000. Fails today.
- `test_the_agent_cost_takes_the_larger_too`: row 6, agent steps only → `{"agent_mb": 3000, "gate_mb": 2048}`. Fails
  today (500).

Order of work: write the two guards first and see them pass on today's code; every other named test must fail
before the card's code (card, "Rules").

### 5.4 Existing tests that must keep their answer

All of `test_show_resources.py`, `test_claim_slot_adaptive.py` and the `ReleaseSlot` tests. Checked by hand: the row
"the costs come from the recorded steps of every project" has 5 gate and 5 agent steps, where rank 5 of 5 is the same
at p90 and p95 (5000 and 500); "a class with too few steps keeps its default" gives 600 and 1024 either way;
`test_the_costs_are_read_at_each_show` gives the default then 3000. If any existing test of `ClaimSlot`,
`ReleaseSlot` or `ShowResources` changes its answer, stop and report it (card, "Stop").

## 6. Global constraints (copied from the card)

- At most about 300 changed lines, code and tests, by `git diff -M --numstat`; README lines and docs not counted.
  Estimate 125. Past 300: stop and say so.
- Gates, green with this card alone: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
  Inside a step run only: `uv run pytest -q tests/modules/resources/application/logic/test_step_cost.py
  tests/modules/resources/adapters/test_runstore_step_costs.py tests/modules/resources/application/test_show_resources.py
  tests/modules/resources/application/test_claim_slot_adaptive.py`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only; update the docstring of every changed
  contract (`costs`, the port, the adapter).
- A test file imports no other test file; nothing added to `tests/fakes/`; no existing test edited.
- Nothing stored changes shape; no new command, option, event kind or exit code; no version bump.
- Tests use only `tmp_path` and the sandbox of `tests/fakes/edges.py`; never the real `unlit` data, board or `runs.db`.
- No new file is needed; if one seems needed, run `uv run xarch where <path>` first.
- README lines at most 120 characters; find the paragraph by its bold first word.
- No at sign before a name in comments, commit messages or test text.

## 7. Review focus (inputs no named test pins, most likely first)

1. Ties across the two windows: when both windows give the same value the cost is that value (the existing
   five-step rows cover it at the use-case level).
2. A long window of exactly 5 to 19 steps: rank `ceil(95n/100)` equals `n`, i.e. the largest; a single heavy step
   sets the cost (design 7.2 l.505-506). The logic test of 20 sits at the boundary where the rank first drops below n.
3. Steps of the other class must not count: `settled("gate")` must ask with `kind`, not a fixed class; the agent
   integration test pins that agent rows do not move the gate cost (gate stays 2048).
4. Integer rank, not float: `95 * n / 100` in floats is exact for these n, but the rule must use `-(-95 * n // 100)`.
5. No `runs.db`: the second read must create no file (existing test pins it).

## 8. Out of scope

- How a step's need is measured (`need_mb`, the CPU-per-wall-second estimate; design 7.4 l.540-542).
- The limits, the ceilings, the memory check, the control law, the governor, the slot line and slot wait,
  `unlit/bootstrap/app.py`.
- `ShowStepCosts`, its limit range, and the query `NEWEST_STEP_COSTS` behind it.
- The other paragraphs of README "Resources".
- The other cards of milestone `c1e407e2` (faults 1 to 4 and 6 and the rest of the plan).

## 9. Note on the card versus the plan

The plan (line 118) speaks of "the two existing tests of the adapter"; the code has three
(`test_shown_costs_are_the_steps_newest_first`, `test_the_class_asked_is_the_class_sent`,
`test_a_refused_store_gives_no_steps`) and the card says three. The card is right; all three stay unchanged.

---

# 1.1 resources: a class's cost rises at once and falls slowly — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The cost of a class (`agent`, `gate`) becomes the larger of today's 90th percentile of its newest 50
measured steps and a new 95th percentile of its newest 500, so it rises at once and falls slowly.

**Architecture:** Two constants in `domain/limits.py`; a pure rule `settled_cost` beside `class_cost` in
`application/logic/step_cost.py`; a second read `settled(kind)` on the port `StepCosts` and its only adapter
`RunstoreStepCosts` (asking `ShowStepCosts(kind, 500)`); `MachineService.costs()` takes the max of the two rules.
README "Resources" gains one sentence.

**Tech Stack:** Python 3, pytest (+ xdist), ruff (line length 140), xarch, SQLite through the real runstore.

**Spec:** `docs/superpowers/specs/1-1-resources-a-class-s-2b19e84c.md` (prepended above; read it first).

## Global Constraints

- At most about 300 changed lines, code and tests, by `git diff -M --numstat`; README lines and docs not counted. Estimate 125. Past 300: stop and say so.
- Gates, green with this card alone: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- Inside a step run only: `uv run pytest -q tests/modules/resources/application/logic/test_step_cost.py tests/modules/resources/adapters/test_runstore_step_costs.py tests/modules/resources/application/test_show_resources.py tests/modules/resources/application/test_claim_slot_adaptive.py`, `uv run ruff check`, `uv run xarch check --strict`. Never the whole suite or a whole folder.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only; update the docstring of every changed contract (`costs`, the port, the adapter).
- A test file imports no other test file; nothing added to `tests/fakes/`; no existing test edited.
- Nothing stored changes shape; no new command, option, event kind or exit code; no version bump.
- Tests use only `tmp_path` and the sandbox of `tests/fakes/edges.py`; never the real `unlit` data, board or `runs.db`.
- No new file is needed; if one seems needed, run `uv run xarch where <path>` first.
- README lines at most 120 characters; find the paragraph by its bold first word.
- No at sign before a name in comments, commit messages or test text.
- No other file changes than: `unlit/modules/resources/domain/limits.py`, `unlit/modules/resources/application/logic/step_cost.py`, `unlit/modules/resources/application/ports/step_costs.py`, `unlit/modules/resources/adapters/runstore_step_costs.py`, `unlit/modules/resources/application/services/machine_service.py`, `README.md`, and the three test files `tests/modules/resources/application/logic/test_step_cost.py`, `tests/modules/resources/adapters/test_runstore_step_costs.py`, `tests/modules/resources/application/test_show_resources.py`.
- If any existing test of `ClaimSlot`, `ReleaseSlot` or `ShowResources` changes its answer, stop and report it.

## Review Focus

1. A long window of 5 to 19 steps: rank `ceil(95n/100)` is `n`, so one heavy step sets the cost. Pinned by
   `test_five_give_the_largest_for_the_long_window_too` in Task 1.
2. Steps of the other class must not count: `settled` must ask with `kind`, not a fixed class. Pinned by
   `test_the_settled_class_asked_is_the_class_sent` in Task 2 and `test_the_agent_cost_takes_the_larger_too` in Task 3
   (gate stays 2048).
3. Ties across the two windows give that value: pinned by the existing rows "the costs come from the recorded steps of
   every project" and "a class with too few steps keeps its default" (Task 3, Step 6 runs them).
4. Integer rank, not float: the rule must be `-(-COST_LONG_PERCENT * n // 100)`; the reviewer checks the code of
   Task 1, Step 3 (no `/`, no `math.ceil`, no `0.95`).
5. No `runs.db`: the second read must create no file. Pinned by the existing
   `test_no_run_database_gives_the_default_costs_and_makes_none` (Task 3, Step 6 runs it).

## File Structure

| File | Responsibility | Change |
|---|---|---|
| `unlit/modules/resources/domain/limits.py` | the governor's constants and values | add `COST_LONG_WINDOW`, `COST_LONG_PERCENT` |
| `unlit/modules/resources/application/logic/step_cost.py` | pure cost rules | add `settled_cost` |
| `unlit/modules/resources/application/ports/step_costs.py` | port `StepCosts` | add `settled` |
| `unlit/modules/resources/adapters/runstore_step_costs.py` | adapter over the runstore | add `settled` |
| `unlit/modules/resources/application/services/machine_service.py` | `costs()` | max of both rules |
| `README.md` | "Resources", **Costs.** paragraph | one sentence |
| `tests/modules/resources/application/logic/test_step_cost.py` | unit tier | 4 tests |
| `tests/modules/resources/adapters/test_runstore_step_costs.py` | unit tier | 3 tests |
| `tests/modules/resources/application/test_show_resources.py` | integration tier | 5 tests (one parametrized) |

---

### Task 1: The long-window rule `settled_cost`

**Files:**
- Modify: `unlit/modules/resources/domain/limits.py:53-57` (after `COST_WINDOW`)
- Modify: `unlit/modules/resources/application/logic/step_cost.py` (imports, new function at the end)
- Test: `tests/modules/resources/application/logic/test_step_cost.py` (append at the end)

**Interfaces:**
- Consumes: `need_mb(use: StepUse) -> int`, `COST_MINIMUM` (5), `StepUse(wall_seconds, cpu_seconds, peak_rss_kb)`,
  the test helper `uses_of(*needs_mb: int) -> list[StepUse]` already in the test file.
- Produces: `COST_LONG_WINDOW: int = 500`, `COST_LONG_PERCENT: int = 95` in
  `unlit.modules.resources.domain.limits`; `settled_cost(uses: Sequence[StepUse], default: int) -> int` in
  `unlit.modules.resources.application.logic.step_cost`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/resources/application/logic/test_step_cost.py` change the import line

```python
from unlit.modules.resources.application.logic.step_cost import class_cost, need_mb
```

to

```python
from unlit.modules.resources.application.logic.step_cost import class_cost, need_mb, settled_cost
```

and append at the end of the file (leave every existing test and the module docstring as they are):

```python


def test_twenty_give_the_nineteenth_smallest():
    needs = (700, 1500, 100, 1900, 400, 1200, 900, 200, 1600, 600, 2000, 300, 1100, 800, 1800, 500, 1300, 1000, 1700, 1400)

    assert settled_cost(uses_of(*needs), 1024) == 1900


def test_five_hundred_give_the_four_hundred_and_seventy_fifth_smallest():
    assert settled_cost(uses_of(*range(500, 0, -1)), 1024) == 475


def test_fewer_than_the_minimum_give_the_default_for_the_long_window_too():
    assert settled_cost(uses_of(100, 200, 300, 400), 1024) == 1024


def test_five_give_the_largest_for_the_long_window_too():
    assert settled_cost(uses_of(300, 500, 100, 400, 200), 1024) == 500
```

The 20 needs are 100 to 2000 in steps of 100, each once, shuffled; rank `ceil(95 * 20 / 100)` = 19 → 1900.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/resources/application/logic/test_step_cost.py`
Expected: collection error, `ImportError: cannot import name 'settled_cost'`.

- [ ] **Step 3: Write the minimal implementation**

In `unlit/modules/resources/domain/limits.py`, replace

```python
COST_WINDOW = 50
"""How many of the newest measured steps of a class its cost is judged on."""
```

with

```python
COST_WINDOW = 50
"""How many of the newest measured steps of a class its cost is judged on."""

COST_LONG_WINDOW = 500
"""How many of the newest measured steps of a class the long window of its cost holds."""

COST_LONG_PERCENT = 95
"""The percentile of the long window a class's cost is held at."""
```

In `unlit/modules/resources/application/logic/step_cost.py`, replace the import

```python
from unlit.modules.resources.domain.limits import COST_MINIMUM, StepUse
```

with

```python
from unlit.modules.resources.domain.limits import COST_LONG_PERCENT, COST_MINIMUM, StepUse
```

and append at the end of the file:

```python


def settled_cost(uses: Sequence[StepUse], default: int) -> int:
    """`default` when fewer than `COST_MINIMUM` uses are given; otherwise the `COST_LONG_PERCENT`th percentile by
    nearest rank of their `need_mb`: of the `n` needs sorted ascending, the one at rank `ceil(COST_LONG_PERCENT * n /
    100)` (1-based, computed in integers), whatever the order of `uses` and whether it is above `default` or below."""
    if len(uses) < COST_MINIMUM:
        return default
    needs = sorted(need_mb(use) for use in uses)
    return needs[-(-COST_LONG_PERCENT * len(needs) // 100) - 1]
```

Note: `-(-a // b)` is integer ceiling division; `-COST_LONG_PERCENT * len(needs)` is `-(95 * n)`, so the expression
is `ceil(95 * n / 100)` with no float. Leave `class_cost` and `need_mb` unchanged.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/resources/application/logic/test_step_cost.py`
Expected: 11 passed.

Run: `uv run ruff check` and `uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/resources/domain/limits.py unlit/modules/resources/application/logic/step_cost.py tests/modules/resources/application/logic/test_step_cost.py
git commit -m "feat(resources): the 95th percentile of a class's newest 500 steps"
```

---

### Task 2: The second read `settled` on the port and its adapter

**Files:**
- Modify: `unlit/modules/resources/application/ports/step_costs.py` (add a method to `StepCosts`)
- Modify: `unlit/modules/resources/adapters/runstore_step_costs.py` (whole file shown below)
- Test: `tests/modules/resources/adapters/test_runstore_step_costs.py` (append at the end)

**Interfaces:**
- Consumes: `COST_LONG_WINDOW` (500) from Task 1; `ShowStepCosts(kind: str, limit: int = 50)`,
  `StepCostsShown(costs: tuple[StepCostEntry, ...])`, `StepCostsRefused(kind: str, message: str)`,
  `StepCostEntry(kind, wall_seconds, cpu_seconds, peak_rss_kb)` from `unlit.modules.runstore.contract`; the test
  class `_Answering` already in the test file.
- Produces: `StepCosts.settled(self, kind: SlotKind) -> tuple[StepUse, ...]` and
  `RunstoreStepCosts.settled(self, kind: SlotKind) -> tuple[StepUse, ...]`, used by Task 3.

- [ ] **Step 1: Write the failing tests**

Append at the end of `tests/modules/resources/adapters/test_runstore_step_costs.py` (the three existing tests stay
unchanged):

```python


def test_the_settled_costs_are_the_newest_five_hundred_the_store_shows():
    runstore = _Answering(StepCostsShown((StepCostEntry("gate", 2.0, 1.0, 4096), StepCostEntry("gate", 3.0, 6.0, 8192))))

    settled = RunstoreStepCosts(runstore).settled("gate")

    assert (settled, runstore.asked) == ((StepUse(2.0, 1.0, 4096), StepUse(3.0, 6.0, 8192)), [ShowStepCosts("gate", 500)])


def test_the_settled_class_asked_is_the_class_sent():
    runstore = _Answering(StepCostsShown(()))

    settled = RunstoreStepCosts(runstore).settled("agent")

    assert (settled, runstore.asked) == ((), [ShowStepCosts("agent", 500)])


def test_a_refusing_store_gives_no_settled_costs():
    runstore = _Answering(StepCostsRefused("StoreSchemaError", "newer"))

    assert RunstoreStepCosts(runstore).settled("gate") == ()
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/resources/adapters/test_runstore_step_costs.py`
Expected: the 3 new tests FAIL with `AttributeError: 'RunstoreStepCosts' object has no attribute 'settled'`; the 3
existing tests pass.

- [ ] **Step 3: Write the minimal implementation**

In `unlit/modules/resources/application/ports/step_costs.py`, after the method `recent` (its body `...`), add inside
`class StepCosts`:

```python

    def settled(self, kind: SlotKind) -> tuple[StepUse, ...]:
        """The newest `COST_LONG_WINDOW` measured steps of the class `kind`, newest first; all of them when fewer are
        recorded; `()` when none is recorded or the store refuses."""
        ...
```

Replace the whole of `unlit/modules/resources/adapters/runstore_step_costs.py` with:

```python
from typing import Protocol

from unlit.modules.resources.domain.limits import COST_LONG_WINDOW, COST_WINDOW, SlotKind, StepUse
from unlit.modules.runstore.contract import ShowStepCosts, ShowStepCostsResult, StepCostsRefused, StepCostsShown


class _Runstore(Protocol):
    def show_step_costs(self, cmd: ShowStepCosts) -> ShowStepCostsResult: ...


class RunstoreStepCosts:
    def __init__(self, runstore: _Runstore) -> None:
        self._runstore = runstore

    def recent(self, kind: SlotKind) -> tuple[StepUse, ...]:
        """The newest `COST_WINDOW` step costs of the class `kind` that `runstore` shows, newest first, as `StepUse`
        values; `()` when it refuses."""
        return self._newest(kind, COST_WINDOW)

    def settled(self, kind: SlotKind) -> tuple[StepUse, ...]:
        """The newest `COST_LONG_WINDOW` step costs of the class `kind` that `runstore` shows, newest first, as
        `StepUse` values; all of them when fewer are recorded; `()` when it refuses."""
        return self._newest(kind, COST_LONG_WINDOW)

    def _newest(self, kind: SlotKind, limit: int) -> tuple[StepUse, ...]:
        match self._runstore.show_step_costs(ShowStepCosts(kind, limit)):
            case StepCostsShown(costs):
                return tuple(StepUse(cost.wall_seconds, cost.cpu_seconds, cost.peak_rss_kb) for cost in costs)
            case StepCostsRefused():
                return ()
```

`recent` keeps its observable behaviour (one `ShowStepCosts(kind, 50)`, same translation, `()` on refusal); its three
existing tests pin it.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/resources/adapters/test_runstore_step_costs.py`
Expected: 6 passed.

Run: `uv run ruff check` and `uv run xarch check --strict`
Expected: both clean. If xarch flags the private helper `_newest` (for example a docstring rule on methods), inline
the same `match` into both `recent` and `settled` instead, asking `ShowStepCosts(kind, COST_WINDOW)` and
`ShowStepCosts(kind, COST_LONG_WINDOW)`, and rerun.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/resources/application/ports/step_costs.py unlit/modules/resources/adapters/runstore_step_costs.py tests/modules/resources/adapters/test_runstore_step_costs.py
git commit -m "feat(resources): read the newest 500 step costs of a class"
```

---

### Task 3: `costs()` is the larger of the two windows; README

**Files:**
- Modify: `unlit/modules/resources/application/services/machine_service.py` (imports; method `costs` at the end)
- Modify: `README.md:1432-1433` (the **Costs.** paragraph under "Resources")
- Test: `tests/modules/resources/application/test_show_resources.py` (insert after
  `test_the_costs_are_read_at_each_show`)

**Interfaces:**
- Consumes: `settled_cost(uses, default) -> int` and `COST_LONG_WINDOW` (Task 1); `StepCosts.settled(kind)` (Task 2);
  existing `class_cost`, `StepCosts.recent`, `DEFAULT_COST_MB`, `Costs(agent_mb, gate_mb)`. In the test file:
  existing `write_host`, `HOST`, `MACHINE`, `controller(governed=True)`, `write_step_costs(resources, events)` (rows
  `(project_id, run_id, payload)`, last written is newest), `step(kind, peak_mb)` (cpu 1.0 under wall 2.0, so need =
  peak), `ShowResources`.
- Produces: `MachineService.costs() -> Costs` per spec B1. Nothing later relies on new names.

- [ ] **Step 1: Write the two guard tests**

In `tests/modules/resources/application/test_show_resources.py`, directly after the function
`test_the_costs_are_read_at_each_show` (and before `test_the_facts_are_read_once`), insert:

```python


def gate_steps(*runs: tuple[int, int]) -> list[tuple[int, str, dict[str, object]]]:
    """`count` gate step rows of peak `peak_mb` for each `(count, peak_mb)` of `runs`, oldest first, all of the run
    `r1` of project 1."""
    return [(1, "r1", step("gate", peak_mb)) for count, peak_mb in runs for _ in range(count)]


def test_ten_heavy_steps_among_the_newest_fifty_count_at_once():
    write_host(HOST, MACHINE)
    resources = controller(governed=True)
    write_step_costs(resources, gate_steps((490, 2000), (10, 5000)))

    assert resources.show(ShowResources()).view["costs"] == {"agent_mb": 1024, "gate_mb": 5000}


@pytest.mark.parametrize("given, when, then", [
    pytest.param(gate_steps((26, 5000), (474, 2000)), ShowResources(), {"agent_mb": 1024, "gate_mb": 5000},
                 id="twenty-six heavy steps of five hundred hold the cost"),
    pytest.param(gate_steps((25, 5000), (475, 2000)), ShowResources(), {"agent_mb": 1024, "gate_mb": 2000},
                 id="twenty-five heavy steps of five hundred do not"),
])
def test_twenty_six_heavy_steps_of_five_hundred_hold_the_cost_and_twenty_five_do_not(given, when, then):
    write_host(HOST, MACHINE)
    resources = controller(governed=True)
    write_step_costs(resources, given)

    assert resources.show(when).view["costs"] == then
```

`gate_steps` is a helper of this test file only (no other test file imports it). Its name must not clash: the file
already has `GATE`, `governed`, `two_gates_held`; `gate_steps` is free.

- [ ] **Step 2: Run the guards and see them pass on today's code**

Run: `uv run pytest -q tests/modules/resources/application/test_show_resources.py -k "ten_heavy or twenty_six_heavy"`
Expected: 2 passed, 1 failed. The passes are the two guards: `test_ten_heavy_steps_among_the_newest_fifty_count_at_once`
and the row "twenty-five heavy steps of five hundred do not". The failure is the row "twenty-six heavy steps of five
hundred hold the cost" (`gate_mb` 2000, not 5000); it is wanted, that row is not a guard. If either guard fails, stop:
the test setup is wrong, not the code.

- [ ] **Step 3: Write the failing tests**

Directly after `test_twenty_six_heavy_steps_of_five_hundred_hold_the_cost_and_twenty_five_do_not`, insert:

```python


def test_a_cost_that_fell_in_the_newest_fifty_is_held_by_the_long_window():
    write_host(HOST, MACHINE)
    resources = controller(governed=True)
    write_step_costs(resources, gate_steps((450, 5000), (50, 4000)))

    assert resources.show(ShowResources()).view["costs"] == {"agent_mb": 1024, "gate_mb": 5000}


def test_fewer_steps_than_the_long_window_are_judged_on_all_of_them():
    write_host(HOST, MACHINE)
    resources = controller(governed=True)
    write_step_costs(resources, gate_steps((4, 5000), (56, 2000)))

    assert resources.show(ShowResources()).view["costs"] == {"agent_mb": 1024, "gate_mb": 5000}


def test_the_agent_cost_takes_the_larger_too():
    write_host(HOST, MACHINE)
    resources = controller(governed=True)
    write_step_costs(resources, [(1, "r1", step("agent", 3000))] * 450 + [(1, "r1", step("agent", 500))] * 50)

    assert resources.show(ShowResources()).view["costs"] == {"agent_mb": 3000, "gate_mb": 2048}
```

Worked numbers (spec §2): 450×5000 then 50×4000 → newest 50 p90 = 4000, all 500 p95 rank 475 = 5000. 4×5000 then
56×2000 → newest 50 all 2000, all 60 p95 rank 57 = 5000. 450×3000 then 50×500 agent → newest 50 = 500, rank 475 of
500 = 3000; no gate rows, so gate is its default 2048.

- [ ] **Step 4: Run the tests to verify the new ones fail**

Run: `uv run pytest -q tests/modules/resources/application/test_show_resources.py -k "fell_in_the_newest or fewer_steps_than_the_long or agent_cost_takes or twenty_six"`
Expected: 4 failed, 1 passed. Failures: `gate_mb` 4000 (not 5000); `gate_mb` 2000 (not 5000); `agent_mb` 500 (not
3000); the row "twenty-six ... hold the cost" `gate_mb` 2000 (not 5000). The pass is the guard row "twenty-five ... do
not".

- [ ] **Step 5: Write the minimal implementation**

In `unlit/modules/resources/application/services/machine_service.py`, replace the import

```python
from unlit.modules.resources.application.logic.step_cost import class_cost
```

with

```python
from unlit.modules.resources.application.logic.step_cost import class_cost, settled_cost
```

and replace

```python
from unlit.modules.resources.domain.limits import DEFAULT_COST_MB, Costs, MachineConfig
```

with

```python
from unlit.modules.resources.domain.limits import DEFAULT_COST_MB, Costs, MachineConfig, SlotKind
```

Replace the whole method `costs` (the last method of the class) with:

```python
    def costs(self) -> Costs:
        """The cost in MiB of one step of each class: the larger of `class_cost` of the class's `recent` measured steps
        and `settled_cost` of its `settled` measured steps, its `DEFAULT_COST_MB` the default of both, read at every
        call; a refusing store gives the defaults."""
        return Costs(agent_mb=self._cost("agent"), gate_mb=self._cost("gate"))

    def _cost(self, kind: SlotKind) -> int:
        default = DEFAULT_COST_MB[kind]
        return max(class_cost(self._step_costs.recent(kind), default), settled_cost(self._step_costs.settled(kind), default))
```

Each call of `costs()` makes exactly two reads per class: `recent(kind)` (`ShowStepCosts(kind, 50)`) and
`settled(kind)` (`ShowStepCosts(kind, 500)`). Both go through the same reader, which creates no `runs.db`.

- [ ] **Step 6: Run the card's tests**

Run: `uv run pytest -q tests/modules/resources/application/logic/test_step_cost.py tests/modules/resources/adapters/test_runstore_step_costs.py tests/modules/resources/application/test_show_resources.py tests/modules/resources/application/test_claim_slot_adaptive.py`
Expected: all pass, including every existing row of `test_show_resources` ("the costs come from the recorded steps of
every project" → 500 / 5000, "a class with too few steps keeps its default" → 1024 / 600, "a refusing store gives the
default costs"), `test_no_run_database_gives_the_default_costs_and_makes_none` and
`test_the_costs_are_read_at_each_show`. If an existing test of `ClaimSlot`, `ReleaseSlot` or `ShowResources` changes
its answer, stop and report it; do not edit it.

Run: `uv run ruff check` and `uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 7: Update the README**

In `README.md`, under the heading "Resources", replace the paragraph

```markdown
**Costs.** Each agent attempt and each suite records a `step_cost` event; the governor keeps memory free for one more
step at the measured cost.
```

with

```markdown
**Costs.** Each agent attempt and each suite records a `step_cost` event; the governor keeps memory free for one more
step at the measured cost. The cost of a class is the larger of the 90th percentile of its newest 50 steps and the 95th
of its newest 500, so it rises at once and falls slowly.
```

No line passes 120 characters (the longest is 120). Nothing else in "Resources" changes.

Check: `awk 'length > 120 {print FILENAME": "FNR}' README.md | head` prints no line of this paragraph.

- [ ] **Step 8: Check the size**

Run: `git diff -M --numstat 27a03fe8 -- unlit tests` (27a03fe8 is the base of this card)
Expected: the sum of added and deleted lines is well under 300 (about 125). Past 300: stop and say so.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/resources/application/services/machine_service.py tests/modules/resources/application/test_show_resources.py README.md
git commit -m "feat(resources): a class's cost rises at once and falls slowly"
```

---

## Spec coverage check

| Spec item | Task |
|---|---|
| B1 `costs()` = max of both, read at each call | Task 3, Step 5; existing `test_the_costs_are_read_at_each_show` |
| B2 `settled` = newest 500, all when fewer | Task 2; Task 3 `test_fewer_steps_than_the_long_window_are_judged_on_all_of_them` |
| B3 `settled_cost` rule, integer rank, order-free | Task 1 |
| B4 never below today, rises as fast | Task 3 guards `test_ten_heavy_steps_among_the_newest_fifty_count_at_once` and the "twenty-five" row |
| B5 fewer than 5 → default; refusal → defaults | Task 1 `..._for_the_long_window_too`; Task 2 `test_a_refusing_store_gives_no_settled_costs`; existing refusing row |
| B6 two reads, 50 and 500 | Task 2 (asked `ShowStepCosts(kind, 500)`), existing adapter tests (50) |
| §3 limits.py constants and docstrings | Task 1, Step 3 |
| §3 port docstring | Task 2, Step 3 |
| §3 README sentence | Task 3, Step 7 |
| §4 no `runs.db` creates none | Task 3, Step 6 (existing test) |
| §5 named tests | Tasks 1-3, names as in the spec (plus one Review Focus test in Task 1 and one in Task 2) |
| §5.4 existing tests keep their answer | Task 3, Step 6 |
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text e713e4b5 -->
