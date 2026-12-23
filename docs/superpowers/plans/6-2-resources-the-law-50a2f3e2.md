STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

> The spec this plan implements, `docs/superpowers/specs/6-2-resources-the-law-50a2f3e2.md`, is prepended verbatim below; the plan starts at "Implementation Plan".

# 6.2 resources: the law starts, raises and holds — design

Card `50a2f3e2`, story `586536e9` (M08 re-cut), blocked by card `0a169128` (6.1, done on this branch). Parent design:
`git show docs/m08-recut-spec:docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` (cited below as
"design"); parent plan: `git show docs/m08-recut-spec:docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`
(cited as "plan"), Task 6.2 at plan lines 583-614, Global Constraints at plan lines 20-41.

## 0. Step limit (read first)

**In every step of this card (spec, plan, implement, review) never run the whole suite (no `uv run pytest -q -n 4`)
and never a whole folder such as `tests/` or `tests/modules/`.** A step has a 30-minute limit, and the whole suite
with the run's temp folder on disk does not fit in it; steps of two earlier milestones were killed for this. Run only
the test file this spec names (section 7), plus `uv run ruff check` and `uv run xarch check --strict`. The run's own
verify step runs the full gate after review. The reviewer does not run the suite either.

The plan written from this spec must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

## 1. What this card delivers

`read_limits`: the pure control law of the governor, replayed from the records of the sample ring (design 8.5,
lines 291-345). This card covers which records count, the start at the floor, the calm test, the raise after a calm
and full window, and the two holding states `empty` and `stale`. Every process that reads the same ring with the same
inputs gets the same answer (design 8.5 lines 293-295; design 8.8 lines 369-372).

The function is pure: no clock, no file, no process. `now` is a parameter. It lives in
`unlit/modules/resources/application/logic/control_law.py` (`xarch where`: unit tier, `application/logic`; it may
import only the resources module's `application/logic` and `domain`, and the kernel). Its data types live in
`unlit/modules/resources/domain/limits.py` beside `Ceilings`.

Nothing calls `read_limits` from the app yet; the governor service is a later card (section 8).

## 2. The types (in `domain/limits.py`)

All are frozen dataclasses with contract-only docstrings, in the style of `Ceilings` (`limits.py`).

- **`Costs(agent_mb: int, gate_mb: int)`**: the memory one step of each class is expected to use, in MiB.
  `Costs.of(kind)` answers `agent_mb` for `"agent"` and `gate_mb` for `"gate"`.
- **`LimitChange(seq: int, kind: SlotKind, old: int | None, new: int, reason: str, sample: Sample)`**: the limit of
  class `kind` went from `old` to `new` at the record `seq`, for `reason`; `sample` is that record. `old` is `None`
  only for the reason `start`.
- **`Reading(agent: int, gate: int, state: Literal["live", "stale", "empty", "damaged"],
  changes: tuple[LimitChange, ...], newest: Sample | None)`**: the limit of each class, the state of the ring, every
  change of the replay in order, and the newest record that counts. `Reading.of(kind)` answers `agent` for
  `"agent"` and `gate` for `"gate"`. `"damaged"` is part of the type now; no reading of this card has it (6.3).

`limits.py` imports `Sample` from `domain/sample.py` (domain to domain, allowed).

## 3. Which records count

Design 8.5 lines 297-299; plan line 38 for the constants.

- `read_limits(ring: RingRead, *, now: float, ceilings: Ceilings, facts: HostFacts, costs: Costs) -> Reading`.
- The records of `ring.samples` are replayed **in ascending `seq` order, never by time**. The function sorts by `seq`
  itself; it does not rely on the ring's order.
- A record counts unless its `at` is **more than** `FUTURE_SLACK_SECONDS = 60.0` after `now`
  (`at > now + 60`), or **more than** `MAX_AGE_SECONDS = 7200.0` before `now` (`at < now - 7200`). The boundaries
  count: `at == now + 60` and `at == now - 7200` are kept.
- A record that does not count is skipped as if it were absent: it neither starts, raises nor ends a calm run.
- `ring.damaged` is not read by this card (damage is 6.3).
- Breaks (neighbours more than 120 s apart or out of time order, design 8.5 lines 298-299) are not detected by this
  card; two counted records are neighbours whatever their times (6.3).

## 4. Start and the states

Design 8.5 lines 301-302 (start), lines 330-333 (hold); design 8.6 lines 347-351.

- **`FLOOR = 1`.** A limit is never below the floor and never 0.
- **`empty`**: no record counts. The reading is `agent = gate = FLOOR`, `state = "empty"`, `changes = ()`,
  `newest = None`.
- **Start**: at the first record that counts, each class's limit becomes `FLOOR`, with one change per class:
  `LimitChange(seq=<first seq>, kind, old=None, new=1, reason="start", sample=<first record>)`.
- **`newest`** is the counted record with the highest `seq` (even when another counted record has a later `at`).
- **`stale`**: `newest.at < now - STALE_SECONDS` with `STALE_SECONDS = 120.0`. The limits and changes are exactly
  those the replay of the same records gives; the state is `"stale"`. Exactly 120 s old is still `live`. A stale
  reading never adds a raise of its own: the present is unknown, so the limit is held (design 8.5 lines 331-332).
- **`live`**: any other reading with at least one counted record.
- **Order of `changes`**: ascending `seq`; at the same `seq`, `agent` before `gate`.
- A limit is never above the class's ceiling except when the ceiling is below `FLOOR` (not reachable: 6.1 gives
  ceilings of at least 1), where `FLOOR` wins.

## 5. Calm, high and neither

Design 8.5 lines 304-318 (the table), design 8.3 lines 254-266 (a missing value skips its rule).

**`is_calm(sample: Sample, kind: SlotKind, facts: HostFacts, costs: Costs) -> bool`**, public in `control_law.py`.
A class is calm only when **every readable signal is calm, whichever class the signal cuts** (design 8.5 line 317).
So IO, CPU and load decide the calm of the `agent` class too; only the memory row depends on `kind`, through the
cost. A signal whose value is `None` is skipped (it neither makes nor breaks calm).

| Signal | Calm needs |
|---|---|
| memory pressure | `mem_some10 < 2`, `mem_some60 < 2`, `mem_full10 < 1` (each skipped when `None`) |
| low memory | `mem_available_mb >= reserve + costs.of(kind)`, `reserve = max(1024, facts.ram_mb // 10)` |
| IO pressure | `io_some10 < 15` |
| CPU pressure | `cpu_some10 < 50` |
| load, only when `cpu_some10` is `None` | `load1 / facts.cores < 0.8` (skipped when `load1` is `None`) |

- When `cpu_some10` is readable, `load1` is ignored whatever its value.
- **A record whose load has no readable value at all** (`sample.load.readable` is `False`) is **not calm** for
  either class. The rules would all be skipped and the record would read as calm; a sample with nothing in it is no
  evidence for a higher limit. (The sampler never writes one, plan line 757; the `no load reading` ceiling is the
  governor service's, plan line 760.)
- **Swapping** (design 8.5 line 310) needs the four earlier records, which `is_calm`'s signature does not carry. It
  is not part of calm in this card; 6.3 adds it with `high_reason(sample, earlier, kind, facts)` (plan lines
  623-624).
- The thresholds are module constants of `control_law.py`, each with a one-line docstring, in the style of
  `application/logic/ceilings.py`: `MEMORY_SOME_CALM = 2.0`, `MEMORY_FULL_CALM = 1.0`, `IO_CALM = 15.0`,
  `CPU_CALM = 50.0`, `LOAD_CALM = 0.8`, `RESERVE_MIN_MB = 1024`, `RESERVE_SHARE = 10` (the divisor of `ram_mb`).
  They are constants, not settings.

**High** records are not detected in this card. A high record is simply not calm: it ends the calm run like a
record that is neither. 6.3 makes it cut.

## 6. Raise

Design 8.5 lines 320-323; design 8.6 lines 349-350; design 8.8 line 381 (slow start).

Per class, independently, the replay keeps a **calm run** (a count of calm records in a row) and whether the class
was **full** in any record of the run. Full means `running >= limit`, where `running` is `sample.agents_running` for
`agent` and `sample.gates_running` for `gate`, and `limit` is the class's limit before this record is applied.

For each counted record, in `seq` order, per class:

1. The first counted record starts the class (section 4) and then is also the first record of the calm run when it
   is calm (with `limit = 1` for the full test).
2. A record that is not calm for the class sets the run to 0 and clears full.
3. A calm record adds 1 to the run and sets full when the class is full at it.
4. When the run is at least `START_RAISE_RECORDS = 4`, full is set, and the limit is below `ceilings.of(kind)`: the
   limit goes up by 1 with `LimitChange(seq=<this record>, kind, old, new=old + 1, reason="calm", sample=<this
   record>)`, and the run and full start again from 0 (the next record is the first of a new run).
5. A run that reaches 4 with nobody full raises nothing and keeps counting; the first later calm record of the same
   run at which the class is full raises then.
6. A class at its ceiling is never raised; its run keeps counting without effect.

So on a calm machine with the class full, record 4 gives 2, record 8 gives 3, record 12 gives 4 (design 8.6). The
reason string `calm` is the one design 9.3 line 435 names. `RAISE_RECORDS = 12` (after a cut) is 6.3's.

## 7. Tests

All in `tests/modules/resources/application/logic/test_control_law.py`, **unit tier**: `read_limits` and `is_calm`
are pure functions in `application/logic`, so the unit tier runs them directly with values, no sandbox, no fakes, no
clock (`now` is a float). Plain pytest functions; `pytest.param(..., id=...)` for tables, as in `test_ceilings.py`.

**`tests/modules/resources/application/logic/sample_rows.py`** (a support module beside the test, same tier, imports
only resources `domain`): builds `Sample` and `HostLoad` directly.

- `calm(seq, at, *, running=(0, 0), **load)`: a sample calm for both classes under the test facts
  (`mem_some10 = mem_some60 = mem_full10 = 0.0`, `io_some10 = 1.0`, `cpu_some10 = 1.0`, `load1 = 0.1`,
  `mem_available_mb = 64000`, `swap_used_mb = 0`), `running = (agents_running, gates_running)`; `**load` replaces
  named `HostLoad` fields (through `dataclasses.replace`).
- `high(seq, at, *, signal="memory", running=(0, 0))`: a sample high for that signal (`"memory"`:
  `mem_some10 = 12.0`; `"cpu"`: `cpu_some10 = 90.0`; `"io"`: `io_some10 = 50.0`), otherwise calm.
- `plain(seq, at, *, running=(0, 0))`: neither calm nor high (`mem_some10 = 5.0`), otherwise calm.

The tests use `HostFacts(cores=8, ram_mb=16384, swap_mb=0)` (reserve 1638 MB), `Costs(agent_mb=1024,
gate_mb=2048)`, records 15 s apart ending at or near `now`.

| Test | What it pins |
|---|---|
| `test_an_empty_ring_is_the_floor_for_both_classes` | `RingRead((), False)` gives `agent = gate = 1`, `state "empty"`, `changes ()`, `newest None`; `Reading.of` answers each class |
| `test_the_first_record_starts_each_class_at_one` | one counted record gives `state "live"`, limits 1/1, exactly two changes `(seq, "agent", None, 1, "start")` then the gate's, `newest` is that record; also when it is not calm or is high |
| `test_four_calm_records_with_the_class_full_raise_it_by_one` | records 1-4 calm, agents running 1: agent 2 with a change `old 1, new 2, reason "calm"` at seq 4; three calm full records still give 1; eight give 3 (the count restarts after a raise) |
| `test_calm_records_nobody_filled_raise_nothing` | eight calm records with running 0 give 1/1 and only the start changes; a fifth calm record at which the class is full then raises (section 6 rule 5) |
| `test_a_record_that_is_neither_calm_nor_high_ends_the_calm_run` | calm, calm, calm, `plain`, calm full ×3 gives 1; one more calm gives 2; a `high` record ends the run the same way and cuts nothing |
| `test_the_limit_never_passes_the_ceiling` | ceiling 2, sixteen calm full records: limit 2, one raise change only; ceiling 1: no raise change at all |
| `test_a_raise_needs_memory_for_one_more_step_at_its_cost` | `mem_available_mb = 1638 + 1024 - 1` keeps the agent at 1; `1638 + 1024` raises it; `is_calm` for the gate is `False` at `1638 + 1024` and `True` at `1638 + 2048` |
| `test_the_two_classes_are_raised_apart` | agents full and gates not: agent 2, gate 1; `io_some10 = 20.0` with both full: neither raises (a gate signal blocks the agent's calm too) |
| `test_a_newest_record_older_than_two_minutes_is_stale_and_holds` | the same rows read with `now` 121 s after the newest give `state "stale"` and the same limits and changes as at 0 s; at exactly 120 s `state "live"` |
| `test_records_in_the_future_or_older_than_two_hours_do_not_count` | records at `now + 61` and `now - 7201` are skipped (only one other record: start only, `newest` is it; only those: `empty`); records at `now + 60` and `now - 7200` count; replay is by `seq` when `at` disagrees |
| `test_without_pressure_values_the_load_and_the_memory_decide` | every PSI field `None`: `load1 = 6.3` (0.79/core) with enough memory raises; `load1 = 6.4` (0.8/core) does not; memory below `reserve + cost` does not; with `cpu_some10 = 10.0`, `load1 = 100.0` still raises (the load is ignored) |
| `test_a_record_with_no_readable_value_is_not_calm` | a sample whose eight `HostLoad` fields are all `None`: `is_calm` is `False` for both classes, and four such records with the class full raise nothing (section 5) |

The last row is added by this spec beyond the card's list (Review Focus 1).

**Fails with:** `ModuleNotFoundError: No module named 'unlit.modules.resources.application.logic.control_law'`.

No existing test is renamed or removed, so `docs/project/engine-test-map/` does not change.

## 8. Out of scope

- **6.3** (`test_control_law_cuts.py`): high records that cut (`max(FLOOR, min(limit, running) // 2)`),
  `high_reason`, the swapping row, cooldowns (`COOLDOWN_RECORDS`, `CUT_PAUSE_RECORDS`), `RAISE_RECORDS = 12` after a
  cut, breaks (gap or clock set back), `ring.damaged` and the `damaged` state with reason `ring damaged`.
- **6.4**: `Costs` from the run store (`step_cost.py`, the `StepCosts` port); this card takes `Costs` as an argument.
- **Story 7**: the sampler, the governor service, the admission check (design 8.5 lines 340-342), the reasons
  `no load reading` and `locks unavailable`, events, `fixed` and `off` modes.
- Thresholds and windows as settings: they are constants (card description).

## 9. Constraints inherited

Plan Global Constraints, lines 20-41, every line applies; the ones this card meets most:

- At most about 300 changed lines of code and tests; green on its own. Expected: `control_law.py` about 100 lines,
  `limits.py` about 40 more, tests and `sample_rows.py` about 160.
- `uv run xarch where <path>` before creating each new file.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only. Update `limits.py`'s module types'
  docstrings only where the contract changes.
- No `Fake*` class; no change to `architecture/unlit/unlit.yaml`, the guards or `tests/architecture/`.
- No test asserts on the wall clock (`now` is a literal float).
- Constants verbatim from plan line 38: `STALE_SECONDS = 120.0`, `MAX_AGE_SECONDS = 7200.0`,
  `FUTURE_SLACK_SECONDS = 60.0`, `FLOOR = 1`, `START_RAISE_RECORDS = 4`, reserve `max(1024, ram_mb // 10)`.
- Gates for this card's steps: `uv run pytest -q tests/modules/resources/application/logic/test_control_law.py`,
  `uv run ruff check`, `uv run xarch check --strict` (section 0). The full suite is the verify step's.
- Commit: `feat(resources): the control law starts at one and raises after a calm, full minute`.

## 10. Review Focus (for the plan)

1. **A record with no readable value** (a container with no `/proc`): it must not read as calm and raise. Pinned by
   `test_a_record_with_no_readable_value_is_not_calm`.
2. **A ring not in `seq` order, or with times that disagree with `seq`**: the replay must follow `seq`. Pinned in
   `test_records_in_the_future_or_older_than_two_hours_do_not_count`.
3. **The boundaries `== 60`, `== 7200`, `== 120` s and `load1 / cores == 0.8`**: each pinned on both sides in the
   tests above.
4. **A run past four records with nobody full**: the first full calm record raises, not never. Pinned in
   `test_calm_records_nobody_filled_raise_nothing`.
5. **A ceiling of 1**: no `calm` change is ever produced. Pinned in `test_the_limit_never_passes_the_ceiling`.

# 6.2 resources: the law starts, raises and holds Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add `read_limits`, the pure control law that replays the sample ring into an `agent` and a `gate` limit (start at the floor, raise by one after four calm records with the class full, hold when the ring is `empty` or `stale`), and `is_calm`, the calm test of one record.

**Architecture:** Three value types (`Costs`, `LimitChange`, `Reading`) join `Ceilings` in `unlit/modules/resources/domain/limits.py`. The law is one pure file, `unlit/modules/resources/application/logic/control_law.py`: no clock (`now` is a parameter), no file, no process. Nothing in the app calls it yet; the governor service is a later card.

**Tech Stack:** Python 3.13, frozen dataclasses, pytest (unit tier), ruff, xarch.

**Spec:** `docs/superpowers/specs/6-2-resources-the-law-50a2f3e2.md` (prepended above).

## Global Constraints

- STEP LIMIT: never run `uv run pytest -q -n 4`, `tests/` or any whole folder. The only commands are
  `timeout 300 uv run pytest -q tests/modules/resources/application/logic/test_control_law.py`, `uv run ruff check`,
  `uv run xarch check --strict`.
- At most about 300 changed lines of code and tests; green on its own. (This plan: about 360 lines, of which about 180 are the test file.)
- `uv run xarch where <path>` before creating each new file (done while planning; the three new files are allowed where this plan puts them: `application/logic/` part, unit tier).
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only (what a caller can rely on).
- No `Fake*` class; no change to `architecture/unlit/unlit.yaml`, the guards or `tests/architecture/`.
- No test asserts on the wall clock: `now` is the literal float `NOW = 100_000.0`.
- Constants verbatim: `STALE_SECONDS = 120.0`, `MAX_AGE_SECONDS = 7200.0`, `FUTURE_SLACK_SECONDS = 60.0`, `FLOOR = 1`, `START_RAISE_RECORDS = 4`, reserve `max(1024, ram_mb // 10)`.
- Calm thresholds, constants not settings: `MEMORY_SOME_CALM = 2.0`, `MEMORY_FULL_CALM = 1.0`, `IO_CALM = 15.0`, `CPU_CALM = 50.0`, `LOAD_CALM = 0.8`, `RESERVE_MIN_MB = 1024`, `RESERVE_SHARE = 10`.
- No existing test is renamed or removed, so `docs/project/engine-test-map/` does not change.
- `control_law.py` may import only the resources module's `application/logic/` and `domain/`, and the kernel.
- Commit message: `feat(resources): the control law starts at one and raises after a calm, full minute`.
- Out of scope (do not add): cuts, `high_reason`, swapping, cooldowns, `RAISE_RECORDS`, breaks, `ring.damaged`, the `damaged` state's producer, `Costs` from the run store, the governor service.

## Review Focus

1. **A record with no readable value** (all eight `HostLoad` fields `None`, as in a container with no `/proc`): it must not read as calm and raise. Pinned by `test_a_record_with_no_readable_value_is_not_calm`.
2. **A ring not in `seq` order, with times that disagree with `seq`**: the replay must follow `seq`, and `newest` is the highest `seq`. Pinned at the end of `test_records_in_the_future_or_older_than_two_hours_do_not_count` (the ring is passed reversed and its times fall as `seq` rises).
3. **The boundaries** `at == now + 60`, `at == now - 7200`, newest exactly 120 s old, `load1 / cores == 0.8`, and each pressure exactly at its threshold: each pinned on both sides (the last by the extra table `test_each_pressure_at_its_threshold_is_not_calm`).
4. **A run past four records with nobody full**: the first later full calm record raises. Pinned in `test_calm_records_nobody_filled_raise_nothing`.
5. **A ceiling of 1**: no `calm` change is ever produced. Pinned in `test_the_limit_never_passes_the_ceiling`.

## File map

- Modify: `unlit/modules/resources/domain/limits.py` — add `Costs`, `LimitChange`, `Reading` beside `Ceilings`; import `Sample`.
- Create: `unlit/modules/resources/application/logic/control_law.py` — the constants, `is_calm`, `read_limits`.
- Create: `tests/modules/resources/application/logic/sample_rows.py` — builds `Sample` values: `calm`, `high`, `plain`.
- Create: `tests/modules/resources/application/logic/test_control_law.py` — the unit tests.

---

### Task 1: The control law starts, raises and holds

**Files:**
- Modify: `unlit/modules/resources/domain/limits.py` (append after `Ceilings`, line 28; add one import after line 2)
- Create: `unlit/modules/resources/application/logic/control_law.py`
- Create: `tests/modules/resources/application/logic/sample_rows.py`
- Test: `tests/modules/resources/application/logic/test_control_law.py`

**Interfaces:**
- Consumes (exist already):
  - `unlit.modules.resources.domain.limits.SlotKind = Literal["agent", "gate"]`, `Ceilings(agent: int, gate: int)` with `Ceilings.of(kind) -> int`.
  - `unlit.modules.resources.domain.host.HostFacts(cores: int, ram_mb: int, swap_mb: int, rotational: bool = False, temp_on_tmpfs: bool = False)`.
  - `unlit.modules.resources.domain.host.HostLoad(load1, cpu_some10, mem_some10, mem_some60, mem_full10, io_some10: float | None, mem_available_mb, swap_used_mb: int | None)` with the property `readable -> bool`.
  - `unlit.modules.resources.domain.sample.Sample(seq: int, at: float, load: HostLoad, agents_running: int, gates_running: int)`, `RingRead(samples: tuple[Sample, ...], damaged: bool)`.
- Produces (later cards 6.3, 6.4 and story 7 rely on these exact names):
  - `Costs(agent_mb: int, gate_mb: int)`, `Costs.of(kind: SlotKind) -> int`.
  - `LimitChange(seq: int, kind: SlotKind, old: int | None, new: int, reason: str, sample: Sample)`.
  - `Reading(agent: int, gate: int, state: Literal["live", "stale", "empty", "damaged"], changes: tuple[LimitChange, ...], newest: Sample | None)`, `Reading.of(kind: SlotKind) -> int`.
  - `control_law.is_calm(sample: Sample, kind: SlotKind, facts: HostFacts, costs: Costs) -> bool`.
  - `control_law.read_limits(ring: RingRead, *, now: float, ceilings: Ceilings, facts: HostFacts, costs: Costs) -> Reading`.
  - `control_law` constants `STALE_SECONDS`, `MAX_AGE_SECONDS`, `FUTURE_SLACK_SECONDS`, `FLOOR`, `START_RAISE_RECORDS`, `MEMORY_SOME_CALM`, `MEMORY_FULL_CALM`, `IO_CALM`, `CPU_CALM`, `LOAD_CALM`, `RESERVE_MIN_MB`, `RESERVE_SHARE`, `KINDS`.

Test machine used everywhere: `HostFacts(cores=8, ram_mb=16384, swap_mb=0)`, so the reserve is `max(1024, 16384 // 10) = 1638` MiB; `Costs(agent_mb=1024, gate_mb=2048)`; ceilings `Ceilings(agent=8, gate=4)` unless a test says otherwise; records 15 s apart, the last at `NOW`. `running=(8, 4)` makes both classes full at any limit the tests reach; `running=(8, 0)` makes only the agents full (gates running 0 is never `>= 1`).

- [ ] **Step 1: Write the sample builder**

Create `tests/modules/resources/application/logic/sample_rows.py`:

```python
"""Samples built from values for the control law's tests: calm for both classes unless a field is replaced."""
from dataclasses import replace
from typing import Literal

from unlit.modules.resources.domain.host import HostLoad
from unlit.modules.resources.domain.sample import Sample

CALM_LOAD = HostLoad(
    load1=0.1, cpu_some10=1.0, mem_some10=0.0, mem_some60=0.0, mem_full10=0.0, io_some10=1.0,
    mem_available_mb=64000, swap_used_mb=0,
)
"""A load calm for both classes on a machine of 8 CPUs and 16 GiB."""

HIGH_FIELDS = {"memory": {"mem_some10": 12.0}, "cpu": {"cpu_some10": 90.0}, "io": {"io_some10": 50.0}}
"""The field that makes each signal high, and its value."""


def calm(seq: int, at: float, *, running: tuple[int, int] = (0, 0), **load: float | int | None) -> Sample:
    """A sample `seq` at `at` with `CALM_LOAD`, its named fields replaced by `load`, and `running` as
    `(agents_running, gates_running)`."""
    return Sample(seq=seq, at=at, load=replace(CALM_LOAD, **load), agents_running=running[0], gates_running=running[1])


def high(seq: int, at: float, *, signal: Literal["memory", "cpu", "io"] = "memory", running: tuple[int, int] = (0, 0)) -> Sample:
    """A sample high for `signal`, otherwise calm."""
    return calm(seq, at, running=running, **HIGH_FIELDS[signal])


def plain(seq: int, at: float, *, running: tuple[int, int] = (0, 0)) -> Sample:
    """A sample neither calm nor high: the memory PSI `some avg10` is 5.0, otherwise calm."""
    return calm(seq, at, running=running, mem_some10=5.0)
```

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/resources/application/logic/test_control_law.py`:

```python
from collections.abc import Callable
from functools import partial

import pytest

from tests.modules.resources.application.logic.sample_rows import calm, high, plain
from unlit.modules.resources.application.logic.control_law import is_calm, read_limits
from unlit.modules.resources.domain.host import HostFacts
from unlit.modules.resources.domain.limits import Ceilings, Costs, LimitChange, Reading
from unlit.modules.resources.domain.sample import RingRead, Sample

NOW = 100_000.0
FACTS = HostFacts(cores=8, ram_mb=16384, swap_mb=0)
COSTS = Costs(agent_mb=1024, gate_mb=2048)
CEILINGS = Ceilings(agent=8, gate=4)
RESERVE = 1638
NO_PSI = {"cpu_some10": None, "mem_some10": None, "mem_some60": None, "mem_full10": None, "io_some10": None}
NOTHING = {**NO_PSI, "load1": None, "mem_available_mb": None, "swap_used_mb": None}
FULL = partial(calm, running=(8, 4))
AGENTS_FULL = partial(calm, running=(8, 0))


def series(*makers: Callable[..., Sample]) -> list[Sample]:
    """One sample per maker, `seq` from 1 up, 15 s apart, the last at `NOW`."""
    last = len(makers)
    return [make(seq, NOW - 15.0 * (last - seq)) for seq, make in enumerate(makers, start=1)]


def read(*samples: Sample, now: float = NOW, ceilings: Ceilings = CEILINGS) -> Reading:
    """The reading of a ring holding `samples` as given, under the test machine."""
    return read_limits(RingRead(tuple(samples), False), now=now, ceilings=ceilings, facts=FACTS, costs=COSTS)


def raises(reading: Reading) -> list[tuple[int, str, int | None, int]]:
    """`(seq, kind, old, new)` of each `calm` change of `reading`."""
    return [(change.seq, change.kind, change.old, change.new) for change in reading.changes if change.reason == "calm"]


def test_an_empty_ring_is_the_floor_for_both_classes():
    reading = read()

    assert reading == Reading(agent=1, gate=1, state="empty", changes=(), newest=None)
    assert (reading.of("agent"), reading.of("gate")) == (1, 1)
    assert Reading(agent=3, gate=2, state="live", changes=(), newest=None).of("gate") == 2


@pytest.mark.parametrize("make", [
    pytest.param(calm, id="calm"),
    pytest.param(plain, id="neither calm nor high"),
    pytest.param(high, id="high"),
])
def test_the_first_record_starts_each_class_at_one(make):
    first = make(7, NOW)

    reading = read(first)

    assert (reading.agent, reading.gate, reading.state, reading.newest) == (1, 1, "live", first)
    assert reading.changes == (
        LimitChange(7, "agent", None, 1, "start", first),
        LimitChange(7, "gate", None, 1, "start", first),
    )


def test_four_calm_records_with_the_class_full_raise_it_by_one():
    four = series(*[partial(calm, running=(1, 0))] * 4)

    reading = read(*four)

    assert (reading.agent, reading.gate) == (2, 1)
    assert reading.changes[-1] == LimitChange(4, "agent", 1, 2, "calm", four[-1])
    assert read(*series(*[partial(calm, running=(1, 0))] * 3)).agent == 1
    assert raises(read(*series(*[AGENTS_FULL] * 8))) == [(4, "agent", 1, 2), (8, "agent", 2, 3)]
    assert read(*series(*[AGENTS_FULL] * 12)).agent == 4


def test_calm_records_nobody_filled_raise_nothing():
    reading = read(*series(*[calm] * 8))

    assert (reading.agent, reading.gate) == (1, 1)
    assert [change.reason for change in reading.changes] == ["start", "start"]
    assert raises(read(*series(calm, calm, calm, calm, AGENTS_FULL))) == [(5, "agent", 1, 2)]


@pytest.mark.parametrize("breaker", [
    pytest.param(plain, id="neither calm nor high"),
    pytest.param(high, id="high memory"),
    pytest.param(partial(high, signal="cpu"), id="high cpu"),
    pytest.param(partial(high, signal="io"), id="high io"),
])
def test_a_record_that_is_neither_calm_nor_high_ends_the_calm_run(breaker):
    seven = series(FULL, FULL, FULL, partial(breaker, running=(8, 4)), FULL, FULL, FULL)

    assert read(*seven).agent == 1
    assert raises(read(*series(FULL, FULL, FULL, partial(breaker, running=(8, 4)), FULL, FULL, FULL, FULL))) == [
        (8, "agent", 1, 2), (8, "gate", 1, 2),
    ]


def test_the_limit_never_passes_the_ceiling():
    sixteen = series(*[FULL] * 16)

    capped = read(*sixteen, ceilings=Ceilings(agent=2, gate=1))

    assert (capped.agent, capped.gate) == (2, 1)
    assert raises(capped) == [(4, "agent", 1, 2)]
    assert raises(read(*sixteen, ceilings=Ceilings(agent=1, gate=1))) == []


def test_a_raise_needs_memory_for_one_more_step_at_its_cost():
    short = read(*series(*[partial(FULL, mem_available_mb=RESERVE + 1024 - 1)] * 4))
    enough = read(*series(*[partial(FULL, mem_available_mb=RESERVE + 1024)] * 4))

    assert (short.agent, short.gate) == (1, 1)
    assert (enough.agent, enough.gate) == (2, 1)
    assert is_calm(calm(1, NOW, mem_available_mb=RESERVE + 1024), "agent", FACTS, COSTS)
    assert not is_calm(calm(1, NOW, mem_available_mb=RESERVE + 1024), "gate", FACTS, COSTS)
    assert is_calm(calm(1, NOW, mem_available_mb=RESERVE + 2048), "gate", FACTS, COSTS)


def test_the_two_classes_are_raised_apart():
    agents_only = read(*series(*[AGENTS_FULL] * 4))
    io_busy = read(*series(*[partial(FULL, io_some10=20.0)] * 4))

    assert (agents_only.agent, agents_only.gate) == (2, 1)
    assert (io_busy.agent, io_busy.gate) == (1, 1)


def test_a_newest_record_older_than_two_minutes_is_stale_and_holds():
    four = series(*[FULL] * 4)
    fresh = read(*four)

    stale = read(*four, now=NOW + 121.0)

    assert (fresh.agent, fresh.gate, fresh.state) == (2, 2, "live")
    assert (stale.agent, stale.gate, stale.changes, stale.state) == (fresh.agent, fresh.gate, fresh.changes, "stale")
    assert read(*four, now=NOW + 120.0).state == "live"


def test_records_in_the_future_or_older_than_two_hours_do_not_count():
    kept = calm(2, NOW)

    only_kept = read(calm(1, NOW + 61.0), kept, calm(3, NOW - 7201.0))

    assert (only_kept.newest, [change.seq for change in only_kept.changes]) == (kept, [2, 2])
    assert read(calm(1, NOW + 61.0), calm(2, NOW - 7201.0)).state == "empty"
    assert (read(calm(1, NOW + 60.0)).state, read(calm(1, NOW - 7200.0)).state) == ("live", "stale")
    backwards = [plain(1, NOW, running=(8, 4))] + [FULL(seq, NOW - 15.0 * (seq - 1)) for seq in range(2, 6)]
    by_seq = read(*reversed(backwards))
    assert raises(by_seq) == [(5, "agent", 1, 2), (5, "gate", 1, 2)]
    assert (by_seq.newest, by_seq.state) == (backwards[-1], "live")


@pytest.mark.parametrize("load, agent", [
    pytest.param({"load1": 6.3}, 2, id="0.79 per CPU raises"),
    pytest.param({"load1": 6.4}, 1, id="0.8 per CPU holds"),
    pytest.param({"load1": 6.3, "mem_available_mb": RESERVE + 1024 - 1}, 1, id="memory below the reserve and cost holds"),
    pytest.param({"load1": 100.0, "cpu_some10": 10.0}, 2, id="the load is ignored when the cpu pressure reads"),
])
def test_without_pressure_values_the_load_and_the_memory_decide(load, agent):
    assert read(*series(*[partial(AGENTS_FULL, **{**NO_PSI, **load})] * 4)).agent == agent


@pytest.mark.parametrize("field, value", [
    pytest.param("mem_some10", 2.0, id="memory some avg10 at 2"),
    pytest.param("mem_some60", 2.0, id="memory some avg60 at 2"),
    pytest.param("mem_full10", 1.0, id="memory full avg10 at 1"),
    pytest.param("io_some10", 15.0, id="io at 15"),
    pytest.param("cpu_some10", 50.0, id="cpu at 50"),
])
def test_each_pressure_at_its_threshold_is_not_calm(field, value):
    assert not is_calm(calm(1, NOW, **{field: value}), "agent", FACTS, COSTS)
    assert is_calm(calm(1, NOW, **{field: value - 0.1}), "agent", FACTS, COSTS)


def test_a_record_with_no_readable_value_is_not_calm():
    empty = FULL(1, NOW, **NOTHING)

    assert (is_calm(empty, "agent", FACTS, COSTS), is_calm(empty, "gate", FACTS, COSTS)) == (False, False)
    assert raises(read(*series(*[partial(FULL, **NOTHING)] * 4))) == []
```

Why each odd-looking row holds (so you do not "fix" a test):
- `test_four_calm_records...`: the eight- and twelve-record checks use `running=(8, 0)` because after the first raise the agent limit is 2 and full needs `agents_running >= 2`.
- `test_a_record_that_is_neither_calm_nor_high_ends_the_calm_run`: `high` with `signal="cpu"` or `"io"` is not calm for either class (every readable signal decides both classes' calm), so with `running=(8, 4)` both classes raise together at record 8 and not at 7.
- `test_records_in_the_future...`: a record at exactly `NOW - 7200` counts but is older than 120 s, so the reading is `stale`. The last block passes the ring reversed and gives `seq` 2..5 falling times (`NOW`, `NOW - 15`, …, `NOW - 60`); a replay by ring order or by time would raise at `seq` 2, a replay by `seq` raises at 5, and `newest` is `seq` 5 even though its `at` is the earliest.
- `test_without_pressure_values...`: `6.4 / 8` is exactly the float `0.8`, so `< LOAD_CALM` is false; `6.3 / 8 = 0.7875`.
- `test_each_pressure_at_its_threshold_is_not_calm`: an extra table beyond the spec's list, pinning `<` (not `<=`) on each pressure threshold (Review Focus 3).

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/resources/application/logic/test_control_law.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.resources.application.logic.control_law'`.

- [ ] **Step 4: Add the value types to the domain**

In `unlit/modules/resources/domain/limits.py`, change the imports at the top from

```python
from dataclasses import dataclass
from typing import Literal
```

to

```python
from dataclasses import dataclass
from typing import Literal

from unlit.modules.resources.domain.sample import Sample
```

and append at the end of the file (after `Ceilings.of`):

```python
@dataclass(frozen=True)
class Costs:
    """The memory in MiB one step of each class is expected to use."""

    agent_mb: int
    gate_mb: int

    def of(self, kind: SlotKind) -> int:
        """The cost of the class `kind`: `agent_mb` for `"agent"`, `gate_mb` for `"gate"`."""
        return self.agent_mb if kind == "agent" else self.gate_mb


@dataclass(frozen=True)
class LimitChange:
    """The limit of the class `kind` went from `old` to `new` at the sample `seq`, for `reason`; `sample` is that
    sample. `old` is `None` only for the reason `start`."""

    seq: int
    kind: SlotKind
    old: int | None
    new: int
    reason: str
    sample: Sample


@dataclass(frozen=True)
class Reading:
    """The limit of each class, the state of the ring, every change of the replay in ascending `seq` order (`agent`
    before `gate` at the same `seq`) and the newest sample that counts (`None` when none counts)."""

    agent: int
    gate: int
    state: Literal["live", "stale", "empty", "damaged"]
    changes: tuple[LimitChange, ...]
    newest: Sample | None

    def of(self, kind: SlotKind) -> int:
        """The limit of the class `kind`: `agent` for `"agent"`, `gate` for `"gate"`."""
        return self.agent if kind == "agent" else self.gate
```

(`domain/sample.py` imports only `domain/host.py`, so there is no import cycle.)

- [ ] **Step 5: Write the control law**

Create `unlit/modules/resources/application/logic/control_law.py`:

```python
from typing import Literal

from unlit.modules.resources.domain.host import HostFacts
from unlit.modules.resources.domain.limits import Ceilings, Costs, LimitChange, Reading, SlotKind
from unlit.modules.resources.domain.sample import RingRead, Sample

STALE_SECONDS = 120.0
"""A newest sample more than this many seconds before `now` makes the reading `stale`."""

MAX_AGE_SECONDS = 7200.0
"""A sample more than this many seconds before `now` does not count."""

FUTURE_SLACK_SECONDS = 60.0
"""A sample more than this many seconds after `now` does not count."""

FLOOR = 1
"""The lowest limit of any class."""

START_RAISE_RECORDS = 4
"""The calm samples in a row, with the class full in one of them, that raise its limit by one."""

MEMORY_SOME_CALM = 2.0
"""Calm needs the memory PSI `some avg10` and `some avg60` below this."""

MEMORY_FULL_CALM = 1.0
"""Calm needs the memory PSI `full avg10` below this."""

IO_CALM = 15.0
"""Calm needs the IO PSI `some avg10` below this."""

CPU_CALM = 50.0
"""Calm needs the CPU PSI `some avg10` below this."""

LOAD_CALM = 0.8
"""Calm needs the one-minute load per CPU below this when the CPU PSI cannot be read."""

RESERVE_MIN_MB = 1024
"""The least memory in MiB kept free beside the cost of one more step."""

RESERVE_SHARE = 10
"""The memory kept free is at least the machine's memory divided by this."""

KINDS: tuple[SlotKind, ...] = ("agent", "gate")
"""The classes in the order their changes are listed at the same `seq`."""


def _below(value: float | None, threshold: float) -> bool:
    return value is None or value < threshold


def is_calm(sample: Sample, kind: SlotKind, facts: HostFacts, costs: Costs) -> bool:
    """`True` exactly when `sample` has at least one readable value and every readable signal is calm for `kind`:
    memory PSI `some avg10` and `some avg60` below `MEMORY_SOME_CALM` and `full avg10` below `MEMORY_FULL_CALM`;
    available memory at least `max(RESERVE_MIN_MB, ram_mb // RESERVE_SHARE) + costs.of(kind)`; IO PSI below
    `IO_CALM`; CPU PSI below `CPU_CALM`; and, only when the CPU PSI is `None`, `load1 / cores` below `LOAD_CALM`.
    A `None` value skips its rule."""
    load = sample.load
    if not load.readable:
        return False
    reserve = max(RESERVE_MIN_MB, facts.ram_mb // RESERVE_SHARE)
    memory = load.mem_available_mb is None or load.mem_available_mb >= reserve + costs.of(kind)
    per_core = load.cpu_some10 is not None or load.load1 is None or load.load1 / facts.cores < LOAD_CALM
    return (
        _below(load.mem_some10, MEMORY_SOME_CALM)
        and _below(load.mem_some60, MEMORY_SOME_CALM)
        and _below(load.mem_full10, MEMORY_FULL_CALM)
        and memory
        and _below(load.io_some10, IO_CALM)
        and _below(load.cpu_some10, CPU_CALM)
        and per_core
    )


def _counts(sample: Sample, now: float) -> bool:
    return now - MAX_AGE_SECONDS <= sample.at <= now + FUTURE_SLACK_SECONDS


def _running(sample: Sample, kind: SlotKind) -> int:
    return sample.agents_running if kind == "agent" else sample.gates_running


def read_limits(ring: RingRead, *, now: float, ceilings: Ceilings, facts: HostFacts, costs: Costs) -> Reading:
    """The limits replayed from the samples of `ring` that count (`at` from `now - MAX_AGE_SECONDS` to
    `now + FUTURE_SLACK_SECONDS`, both included), in ascending `seq` order. No sample counts: `FLOOR` for both
    classes, state `empty`. Otherwise each class starts at `FLOOR` at the first sample, and goes up by one, never
    past its ceiling, at the `START_RAISE_RECORDS`-th calm sample in a row once it was full (running at least its
    limit) in one of them; the count starts again after each raise and at every sample that is not calm. The state
    is `stale` when the newest sample (highest `seq`) is more than `STALE_SECONDS` before `now`, `live` otherwise.
    The same `ring` and arguments always give the same reading."""
    counted = sorted((sample for sample in ring.samples if _counts(sample, now)), key=lambda sample: sample.seq)
    if not counted:
        return Reading(agent=FLOOR, gate=FLOOR, state="empty", changes=(), newest=None)
    first = counted[0]
    limits = dict.fromkeys(KINDS, FLOOR)
    runs = dict.fromkeys(KINDS, 0)
    full = dict.fromkeys(KINDS, False)
    changes = [LimitChange(first.seq, kind, None, FLOOR, "start", first) for kind in KINDS]
    for sample in counted:
        for kind in KINDS:
            if not is_calm(sample, kind, facts, costs):
                runs[kind], full[kind] = 0, False
                continue
            runs[kind] += 1
            full[kind] = full[kind] or _running(sample, kind) >= limits[kind]
            if runs[kind] >= START_RAISE_RECORDS and full[kind] and limits[kind] < ceilings.of(kind):
                changes.append(LimitChange(sample.seq, kind, limits[kind], limits[kind] + 1, "calm", sample))
                limits[kind] += 1
                runs[kind], full[kind] = 0, False
    newest = counted[-1]
    state: Literal["live", "stale"] = "stale" if newest.at < now - STALE_SECONDS else "live"
    return Reading(agent=limits["agent"], gate=limits["gate"], state=state, changes=tuple(changes), newest=newest)
```

Notes for the implementer:
- The private helpers `_below`, `_counts`, `_running` have no docstring and no return annotation requirement (ruff asks only public functions); keep them private.
- A class whose limit is at its ceiling keeps counting its run without effect (the `limits[kind] < ceilings.of(kind)` test), so a ceiling of 1 never yields a `calm` change.
- `full` is tested against the limit before this record's raise, as the spec's section 6 says.

- [ ] **Step 6: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/resources/application/logic/test_control_law.py`
Expected: `25 passed`.

- [ ] **Step 7: Run the lint and architecture gates**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`. Do not run the whole suite (STEP LIMIT); the verify step runs it.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/resources/domain/limits.py \
        unlit/modules/resources/application/logic/control_law.py \
        tests/modules/resources/application/logic/sample_rows.py \
        tests/modules/resources/application/logic/test_control_law.py
git commit -m "feat(resources): the control law starts at one and raises after a calm, full minute"
```

(Hand commits on a card branch carry the run's `Plan-Hash` trailer; when the run engine gives you one, add it as a trailer line.)

---

## Self-review against the spec

**Spec coverage.**
- Section 0 (step limit): first line of this file; Global Constraints; Steps 3, 6, 7 run only the named file, ruff and xarch.
- Section 1 (pure function, place): Task 1 Step 5, `control_law.py` in `application/logic/`, `now` a parameter; types in `domain/limits.py` (Step 4).
- Section 2 (types `Costs`, `LimitChange`, `Reading`, `.of`, `damaged` in the Literal): Step 4; `Reading.of` pinned in `test_an_empty_ring...`.
- Section 3 (which records count, `seq` order, inclusive boundaries, skip as absent, `damaged` not read, no breaks): `_counts`, `sorted(... key=seq)`; `test_records_in_the_future_or_older_than_two_hours_do_not_count`.
- Section 4 (FLOOR, empty, start changes, newest by seq, stale at > 120 s, live, change order agent before gate): `read_limits`; `test_an_empty_ring...`, `test_the_first_record...`, `test_a_newest_record_older...`, `test_records_in_the_future...`.
- Section 5 (`is_calm` table, every signal decides both classes, `None` skips, load only without CPU PSI, unreadable record not calm, constants with docstrings): `is_calm`; `test_a_raise_needs_memory...`, `test_the_two_classes_are_raised_apart`, `test_without_pressure_values...`, `test_each_pressure_at_its_threshold_is_not_calm`, `test_a_record_with_no_readable_value_is_not_calm`.
- Section 6 (raise rules 1-6): the loop of `read_limits`; `test_four_calm_records...` (4 → 2, 8 → 3, 12 → 4), `test_calm_records_nobody_filled...` (rule 5), `test_a_record_that_is_neither...` (rule 2), `test_the_limit_never_passes_the_ceiling` (rule 6).
- Section 7 (tests, `sample_rows.py` builders, test machine, fails-with): Steps 1-3; every row of the spec's table is a test of the same name. The "replay is by `seq`" row sits inside `test_records_in_the_future...` as the spec places it.
- Section 8 (out of scope): nothing of 6.3, 6.4 or story 7 is added.
- Section 9 (constraints, commit message): Global Constraints, Step 8. Line count is about 360, over the spec's estimate of 300 mainly in the test file; still one service and one test file.

**Placeholder scan.** No TBD/TODO; every code step carries the full file or the exact insertion.

**Type consistency.** `Costs.of`, `Reading.of`, `LimitChange` field order `(seq, kind, old, new, reason, sample)` are the same in Step 4, Step 5 and the tests; `read_limits` keyword-only arguments `now, ceilings, facts, costs` match the test helper `read`.

**Review Focus.** Each of the five lines has its test in Task 1 Step 2.

**Verification while planning.** The code of Steps 1, 2, 4 and 5 was run in this worktree before the plan was written: `25 passed`, `ruff check` clean, `xarch check --strict` with no violations; the files were then removed again.
<!-- task-pipeline: validated -->
