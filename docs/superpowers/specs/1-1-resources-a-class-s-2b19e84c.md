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
