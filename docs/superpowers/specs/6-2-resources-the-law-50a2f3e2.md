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
