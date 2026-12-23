STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

> The spec this plan implements, `docs/superpowers/specs/6-3-resources-the-law-aee464a0.md`, is prepended verbatim below; the plan starts at "Implementation Plan".

# 6.3 resources: the law cuts, cools down, holds over breaks and survives damage — design

Card `aee464a0`, story `586536e9` (M08 re-cut), blocked by card `50a2f3e2` (6.2, done on this branch: commits
`df3f6757`, `7923ae20`, `13bfae1e`). Parent design:
`git show docs/m08-recut-spec:docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` (cited below as
"design"); parent plan: `git show docs/m08-recut-spec:docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`
(cited as "plan"), Task 6.3 at plan lines 616-642, Global Constraints at plan lines 20-42, Review Focus 3 at plan
lines 50-51. The 6.2 design this card extends: `docs/superpowers/specs/6-2-resources-the-law-50a2f3e2.md`.

## 0. Step limit (read first)

**In every step of this card (spec, plan, implement, review) never run the whole suite (no `uv run pytest -q -n 4`)
and never a whole folder such as `tests/` or `tests/modules/`.** A step has a 30-minute limit, and the whole suite
with the run's temp folder on disk does not fit in it; steps of two earlier milestones were killed for this. Run only
the two test files this spec names (section 9), plus `uv run ruff check` and `uv run xarch check --strict`. The run's
own verify step runs the full gate after review. The reviewer does not run the suite either.

The plan written from this spec must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

## 1. What this card delivers

`read_limits` (in `unlit/modules/resources/application/logic/control_law.py`) gains the rest of the law of design
8.5 (lines 291-345): high records that **cut** a class to half of what ran, the **cut pause** and the **cooldown**
after a cut, the **slower raise** once a class was cut, **breaks** that hold the limit, the swapping row of the table,
and a **damaged** ring that gives the floor. It stays a pure function of the ring, `now`, the ceilings, the facts and
the costs: same inputs, same reading (design 8.5 lines 293-295; design 8.8 lines 369-372).

Everything 6.2 pinned stays true: `tests/modules/resources/application/logic/test_control_law.py` must stay green
unchanged. In particular `full` is judged against the limit at the time and cleared after a raise; a high record still
ends the calm run; the first record starts each class at `FLOOR` with two `start` changes, even when it is high.

Only `control_law.py` changes in production code. `domain/limits.py` (`Reading`, `LimitChange`) and
`domain/sample.py` (`RingRead`, `Sample`) are read, not changed. Nothing in the app calls `read_limits` yet.

## 2. New constants (module constants of `control_law.py`, one-line docstring each)

Verbatim from plan line 38 and the table of design 8.5 lines 306-313:

| Constant | Value | Meaning |
|---|---|---|
| `RAISE_RECORDS` | `12` | the calm run that raises a class once it was cut in the replay |
| `COOLDOWN_RECORDS` | `20` | records after a cut in which the class is not raised |
| `CUT_PAUSE_RECORDS` | `4` | records after a cut in which the class is not cut again |
| `BREAK_SECONDS` | `120.0` | neighbours more than this apart are a break |
| `MEMORY_SOME_HIGH` | `10.0` | `mem_some10` at or above it is high |
| `MEMORY_FULL_HIGH` | `5.0` | `mem_full10` at or above it is high |
| `SWAP_RECORDS` | `4` | swap growth is measured against the record this many before |
| `SWAP_HIGH_MB` | `256` | growth at or above it is high |
| `SWAP_CALM_MB` | `64` | calm needs growth below it |
| `IO_HIGH` | `40.0` | `io_some10` at or above it is high |
| `CPU_HIGH` | `80.0` | `cpu_some10` at or above it is high |
| `LOAD_HIGH` | `1.5` | `load1 / cores` at or above it is high, only when `cpu_some10` is `None` |

Existing constants keep their values (`FLOOR = 1`, `START_RAISE_RECORDS = 4`, `STALE_SECONDS = 120.0`, ...).
`BREAK_SECONDS` is its own constant although it equals `STALE_SECONDS`: the two rules are different (design 8.5
lines 298-299 and 331).

## 3. High: `high_reason`

Design 8.5 lines 304-318 (the table), line 315 (reserve, agent cut by memory alone), design 8.3 lines 256-266 (a
missing value skips its rule).

**`high_reason(sample: Sample, earlier: Sequence[Sample], kind: SlotKind, facts: HostFacts) -> str | None`**, public
in `control_law.py`. It answers the reason of the **first** row below that holds **and cuts `kind`**, in this order,
or `None` when none does:

| Order | Reason (exact string) | High when | Cuts |
|---|---|---|---|
| 1 | `"memory pressure"` | `mem_some10 >= 10` or `mem_full10 >= 5` | `agent`, `gate` |
| 2 | `"low memory"` | `mem_available_mb < reserve`, `reserve = max(1024, facts.ram_mb // 10)` | `agent`, `gate` |
| 3 | `"swapping"` | swap growth `>= 256` | `agent`, `gate` |
| 4 | `"io pressure"` | `io_some10 >= 40` | `gate` |
| 5 | `"cpu pressure"` | `cpu_some10 >= 80` | `gate` |
| 6 | `"load"` | `cpu_some10 is None` and `load1 / facts.cores >= 1.5` | `gate` |

- A `None` value skips its rule (it is never high). `load1` is ignored whenever `cpu_some10` is readable.
- **Swap growth** is `sample.load.swap_used_mb - earlier[-SWAP_RECORDS].load.swap_used_mb`: the growth over the 4
  records before `sample`. It is unknown (the rule skipped) when `earlier` holds fewer than 4 records or either value
  is `None`. `earlier` is the records before `sample`, oldest first; `high_reason` reads nothing else of it.
- So for `agent` only rows 1-3 are looked at: a record high on CPU alone gives `None` for `agent` and
  `"cpu pressure"` for `gate`. A record high on memory and CPU gives `"memory pressure"` for both.
- The low-memory threshold has no cost in it (high is `< reserve`; calm is `>= reserve + cost`, 6.2).

**Swapping in calm.** Calm now also needs swap growth `< 64` when the growth is known (design 8.5 line 310; the 6.2
spec, section 5, deferred it to this card). `is_calm(sample, kind, facts, costs)` keeps its signature and contract;
`read_limits` treats a record as calm for a class only when `is_calm` is `True` **and** the swap growth (same
`earlier` as `high_reason`) is unknown or below 64. A record with growth from 64 to 255 is neither calm nor high.

## 4. The replay

Design 8.5 lines 297-333; design 8.8 lines 371-372 (counts in records, not seconds), line 380 (cut by what ran),
line 381 (slow start).

The records that count and their order are 6.2's: `at` within `[now - 7200, now + 60]`, ascending `seq`. Positions
below are positions in that counted list (record 1 is the first counted record). Every count is in records, never in
seconds.

**Break.** Counted record `i > 1` is **the record after a break** when `at_i - at_(i-1) > 120` or `at_i < at_(i-1)`
(out of time order: a clock set back). Exactly 120 s apart is not a break; equal times are not a break.

**Earlier.** For swap growth (sections 3 and 4) `earlier` is the counted records since the last break and before
this one: it starts empty at record 1 and again at each record after a break, so a growth is never measured across a
break.

For each counted record, per class, in `KINDS` order (`agent` then `gate`), exactly one of these applies, the first
that matches:

1. **Record 1** starts the class at `FLOOR` with a `start` change (6.2), then goes on with rules 3-5 as any record
   (a high first record lowers nothing: `FLOOR` is already the least).
2. **The record after a break holds**: it neither cuts nor raises, whatever its values; the calm run is set to 0
   and full is cleared, so the calm count starts again at the next record (design 8.5 lines 330-331: "a jump of the
   wall clock holds the limit for one window").
3. **Cut.** `high_reason(record, earlier, kind, facts)` is not `None`, the class is **out of its cut pause**, and
   `new = max(FLOOR, min(limit, running) // 2)` is **below** `limit` (`running` is `agents_running` or
   `gates_running` of this record). Then the limit becomes `new` with
   `LimitChange(seq, kind, old=limit, new=new, reason=<the high reason>, sample=record)`; the calm run is 0 and full
   is cleared; this record is the class's **last cut**; the class **was cut** in the window from now on.
   A high record that would not lower the limit (already at the floor, or `min(limit, running) // 2` rounds up to
   the floor at limit 1) is **no cut**: no change, no pause, no cooldown, and slow start goes on.
4. **Not calm** (a high record inside the cut pause or that is no cut, or any record not calm per section 3): the
   calm run is 0 and full is cleared.
5. **Calm**: as 6.2 section 6 (run + 1, full when `running >= limit`), except that the raise needs a run of at
   least `R`, where `R = RAISE_RECORDS` (12) once the class was cut in the window and `START_RAISE_RECORDS` (4) before,
   and the class must be **out of its cooldown**. A raise inside the cooldown is withheld; the run and full keep
   counting, so the first calm record out of the cooldown with run `>= R` and full raises.

**Cut pause and cooldown.** With the last cut at position `c`, the records at positions `c+1 .. c+4`
(`CUT_PAUSE_RECORDS`) never cut that class, and `c+1 .. c+20` (`COOLDOWN_RECORDS`) never raise it. Position `c+5`
may cut; `c+21` may raise. The counts go on over breaks (a break holds but is still a record). A later cut starts both
counts again from the new cut. Each class has its own.

**Worked numbers** (agent full and calm throughout unless named; ceiling 8):

- calm ×12 gives 4; a memory-high record with 4 agents running gives 2 (`"memory pressure"`).
- After a cut at `c`: no raise at `c+1 .. c+20`, a raise at `c+21` (run 21 `>= 12`); then the next raise is 12 calm
  full records later, not 4.
- High ×5 in a row from limit 8, running 8: `c` cuts to 4, `c+1 .. c+4` hold at 4, `c+5` cuts to
  `max(1, min(4, 8) // 2) = 2`.

## 5. States and damage

Design 8.5 lines 330-338; the `Reading` type of `domain/limits.py` (unchanged).

- **`empty`, `stale`, `live`** are 6.2's, decided only when the ring is **not** damaged.
- **`ring.damaged` is `True`** (design 8.5 lines 335-338: the reader uses the floor for both classes and does not
  raise):
  - the counted records are replayed as above only to learn each class's replayed limit;
  - the reading is `agent = gate = FLOOR`, `state = "damaged"`, `newest` = the counted record with the highest `seq`
    (`None` when none counts);
  - `changes` holds **only** the `ring damaged` changes: for each class in `KINDS` order whose replayed limit is
    above `FLOOR`, one `LimitChange(seq=newest.seq, kind, old=<replayed limit>, new=FLOOR, reason="ring damaged",
    sample=newest)`. The replay's own `start`, `calm` and cut changes are left out: a damaged ring's history is not
    evidence, and leaving them out keeps the `Reading` order rule (ascending `seq`, `agent` before `gate`) without a
    special case.
  - No record counts: `Reading(agent=1, gate=1, state="damaged", changes=(), newest=None)`.
  - `damaged` wins over `stale` and `empty`.
- The writer's emptying of a damaged ring is the ring file's (5.4) and the governor's (story 7), not this card's.

**Docstrings.** `read_limits`'s docstring is rewritten to the whole contract of sections 3-5 (cut, pause, cooldown,
`R`, break, damage, states), contract only. `high_reason` gets a docstring stating section 3. Each new constant gets
a one-line docstring.

## 6. Error paths

`read_limits` and `high_reason` raise nothing for any `RingRead` the codec can build: `None` values skip rules, an
empty or fully filtered ring is `empty` (or `damaged`), records in any order and with any times are replayed by
`seq`. `facts.cores` is at least 1 (5.1), so the load division cannot fail.

## 7. File shape

- `control_law.py` is about 104 lines now; expected about 190 after. Keep `read_limits` readable: a small private
  per-class state (for example a frozen or plain private dataclass holding limit, run, full, last cut position and
  cut-in-window) and private helpers for the swap growth and the break test are welcome; the planner chooses.
  Public names added: `high_reason` and the constants of section 2. `is_calm`, `read_limits`, `KINDS` and the 6.2
  constants keep their names and signatures.
- `application/logic` may import only the resources `domain`, its own `application/logic`, and the kernel
  (`uv run xarch where unlit/modules/resources/application/logic/control_law.py`). `Sequence` comes from
  `collections.abc`.

## 8. Out of scope

- **Killing, pausing or slowing a running step**: only new starts are withheld (design 8.5 lines 344-345). A limit
  cut below what runs simply lets the running steps finish.
- **6.4**: what a step costs (`Costs` from the run store); this card takes `Costs` as an argument.
- **Story 7**: the sampler and its own fresh sample after a clock set back (design 8.4 lines 280-282), emptying a
  damaged ring under the lock, the admission check (design 8.5 lines 340-342), the reasons `no load reading` and
  `locks unavailable`, the `governor_limit` events, `fixed` and `off`. Review Focus 3's second half ("sampling must go
  on") is task 7.3's test (plan line 51).
- Thresholds and windows as settings: they are constants.
- `domain/limits.py`, `domain/sample.py` and `sample_rows.py` are not changed.

## 9. Tests

All new tests in **`tests/modules/resources/application/logic/test_control_law_cuts.py`**, **unit tier**
(`uv run xarch where` on that path: a pure function from `logic/` called with values; no I/O, no clock, no fakes;
test code imports only from `tests/modules/resources/`). Plain pytest functions, `pytest.param(..., id=...)` for
tables. The file reuses `calm`, `high`, `plain` from `sample_rows.py` beside it (low memory, swap and load through
`calm(**load)`), and copies the small scaffolding of `test_control_law.py` it needs (`NOW = 100_000.0`,
`FACTS = HostFacts(cores=8, ram_mb=16384, swap_mb=0)`, `COSTS = Costs(agent_mb=1024, gate_mb=2048)`,
`CEILINGS = Ceilings(agent=8, gate=4)`, `RESERVE = 1638`, a `series` of records 15 s apart ending at `NOW`, a `read`
helper that also takes `damaged: bool = False`). It does not import from `test_control_law.py`. Records with a gap
or a set-back clock are built with explicit `at` values.

| Test | What it pins |
|---|---|
| `test_memory_pressure_halves_what_ran_in_both_classes` | 12 calm full records (running 8, 4) give 4/4; then `high` memory with running (4, 4) gives 2/2 with changes `(seq, "agent", 4, 2, "memory pressure")` then the gate's at that seq. 28 calm records with agents full give agent 8; `high` with running (2, 0) gives agent 1 (`min(8, 2) // 2`) and gate stays 1 with no gate change. `mem_full10 = 5.0` cuts the same; `mem_some10 = 9.9` with `mem_full10 = 4.9` cuts nothing. **Fails first with:** the limit stays 4. |
| `test_cpu_and_io_pressure_cut_the_gates_and_leave_the_agents` | from 4/4 (12 calm full), each of `cpu_some10 = 80.0` (`"cpu pressure"`), `io_some10 = 40.0` (`"io pressure"`), and all PSI `None` with `load1 = 12.0` (1.5 per CPU, `"load"`), with running (4, 4), gives gate 2 and agent 4; `cpu_some10 = 79.9` cuts nothing; `load1 = 100.0` with `cpu_some10 = 10.0` cuts nothing. `high_reason` direct: memory and CPU both high gives `"memory pressure"` for both kinds; CPU alone gives `None` for `agent` |
| `test_a_cut_is_never_below_one` | limit 2 with running 1, high: limit 1; limit 3 with running 0: 1; at limit 1 a high record lists no change, and 4 calm full records after it raise to 2 (slow start kept, section 4 rule 3) |
| `test_no_second_cut_for_four_records` | from 8 (agents), five high memory records with running 8: the first cuts to 4, the next four list no change and the agent stays 4 |
| `test_a_fifth_high_record_cuts_again` | the same with a sixth high record (position `c+5`): cut to 2 at that seq; a plain record between does not move the pause |
| `test_no_raise_for_twenty_records_after_a_cut` | cut to 2, then 20 calm full records: still 2 and no `calm` change; the 21st raises to 3 |
| `test_after_a_cut_a_raise_needs_twelve_calm_records` | after the raise at `c+21`, 11 calm full records give no raise and the 12th does; a ring with no cut still raises every 4 |
| `test_swap_that_grew_by_256_mb_over_four_records_cuts` | from 4/4, `swap_used_mb` 0,0,0,0 then 256 (running 4, 4) cuts both with `"swapping"`; 255 cuts nothing; with fewer than 4 earlier records no swap cut; a `None` swap value skips the rule; growth 63 over four records still lets a raise happen, growth 64 does not (calm needs `< 64`) |
| `test_low_memory_cuts` | from 4/4, `mem_available_mb = 1637` (`RESERVE - 1`) with running (4, 4) cuts both with `"low memory"`; `1638` cuts nothing and raises nothing |
| `test_a_gap_of_more_than_two_minutes_holds_the_limit_and_restarts_the_window` | 3 calm full records, then a 4th 121 s after the 3rd: no raise at it (would raise without the gap); the 4 calm full records after it raise at the 4th; a high record that follows a gap cuts nothing; exactly 120 s is no break (the 4th raises) |
| `test_a_clock_set_back_holds_the_limit_for_one_window` | 3 calm full records, a 4th whose `at` is 45 s before the 3rd's (all counted), then records 15 s apart: limit 1 up to the 7th record, raise at the 8th; a high record whose `at` is before its neighbour's cuts nothing. Review Focus 3 |
| `test_a_damaged_ring_is_the_floor_and_says_so` | the 12-record series that gives 4/4 read with `damaged=True`: `Reading(1, 1, "damaged", (change agent 4→1, change gate 4→1), newest)`, both reason `"ring damaged"` at `newest.seq`; a series that gives agent 3, gate 1: one agent change only; a damaged ring of one record: no change; a damaged empty ring: `Reading(1, 1, "damaged", (), None)`; a damaged ring whose newest is 121 s old is `damaged`, not `stale` |
| `test_the_same_ring_gives_the_same_reading_twice` | a ring with a raise, a cut, a pause, a break and a damaged flag read twice gives equal readings; the same records in reversed tuple order give the same reading |

Plus the existing **`tests/modules/resources/application/logic/test_control_law.py`**, unchanged and green.

Commands for every step of this card:

```
uv run pytest -q tests/modules/resources/application/logic/test_control_law_cuts.py tests/modules/resources/application/logic/test_control_law.py
uv run ruff check
uv run xarch check --strict
```

No test is renamed or removed; no row of `docs/project/engine-test-map/` names a control-law test, so the map does
not change.

## 10. Constraints inherited

Plan Global Constraints, lines 20-42, every line applies; the ones this card meets most:

- At most about 300 changed lines of code and tests; green on its own. Expected: `control_law.py` about 90 more
  lines, the new test file about 200.
- `uv run xarch where <path>` before creating the test file.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only; `read_limits`'s docstring is updated.
- No `Fake*` class; no change to `architecture/unlit/unlit.yaml`, the guards or `tests/architecture/`; nothing under
  `tests/scenario/`; no workflow digest change; `SCHEMA_VERSION` stays 1.
- No test asserts on the wall clock (`now` is a literal float).
- Constants verbatim from plan line 38: `FLOOR = 1`, `START_RAISE_RECORDS = 4`, `RAISE_RECORDS = 12`,
  `COOLDOWN_RECORDS = 20`, `CUT_PAUSE_RECORDS = 4`, reserve `max(1024, ram_mb // 10)`; thresholds from design 8.5
  table, lines 306-313.
- Commit: `feat(resources): the control law halves on pressure, cools down and holds over a break`.

## 11. Review Focus (for the plan)

1. **A wall clock set back** (design 8.5 lines 298-299, 330-331; plan lines 50-51): the record out of time order
   holds and the raise needs a whole new window after it. Pinned by
   `test_a_clock_set_back_holds_the_limit_for_one_window`. A clock set back by more than 60 s also drops the earlier
   records as "in the future" (6.2's filter); the replay then starts at the floor, which never raises early.
2. **A high record right after a break**: held, not cut; the next high record cuts. Pinned in the gap and clock
   tests.
3. **A high record at the floor**: no change, no pause, no cooldown, slow start kept. Pinned by
   `test_a_cut_is_never_below_one`.
4. **Swap values missing or a window shorter than four records** (a fresh ring, a ring just after a break): the
   swap rule is skipped, never read as growth from 0. Pinned in the swap test.
5. **A damaged ring with a raise or a cut at its newest record**: only `ring damaged` changes, in `agent`, `gate`
   order. Pinned in the damaged-ring test.

---

# 6.3 resources: the law cuts, cools down, holds over breaks and survives damage Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Complete `read_limits` with the rest of the law of design 8.5: cuts to half of what ran on a high record (`high_reason`), the cut pause and the cooldown, the slower raise once a class was cut, breaks that hold, swap growth, and a damaged ring that gives the floor.

**Architecture:** Only `unlit/modules/resources/application/logic/control_law.py` changes in production code. It stays a pure function file: the per-class state of the replay is a private frozen record `_Law`, advanced by a pure `_step` with `dataclasses.replace` (xarch's `parts.logic.holds` rejects a class with methods in `logic/`: "logic/ of modules/resources holds functions, records and exceptions"). The new tests are one unit-tier file beside the 6.2 tests.

**Tech Stack:** Python 3.13, frozen dataclasses, pytest (unit tier), ruff, xarch.

**Spec:** `docs/superpowers/specs/6-3-resources-the-law-aee464a0.md` (prepended above).

## Spec conflict found while planning (read this)

Spec section 4 makes a record **out of time order** (`at_i < at_(i-1)`) a break, and spec section 1 says
`tests/modules/resources/application/logic/test_control_law.py` must stay green **unchanged**. These two cannot both
hold: line 149 of that file builds its `backwards` ring with times that **fall** as `seq` rises
(`FULL(seq, NOW - 15.0 * (seq - 1))`), so under the break rule every record 2..5 is a break, holds, and the expected
raise at seq 5 never comes. The 6.2 fixture predates breaks (the 6.2 spec, section 3, said breaks were not detected
yet). The design (8.5 lines 298-299) and parent Review Focus 3 require the set-back break, so the break rule wins.

Resolution in this plan (Step 1): change **only the times** on line 149 so they rise with `seq`; every assertion of
that test stays as it is, and the ring is still passed reversed, so "replayed by `seq`, not by tuple order" stays
pinned. The other half of 6.2's Review Focus 2 ("`newest` is the highest `seq` even when an earlier `seq` has a later
`at`") moves to the new file: `test_a_clock_set_back_holds_the_limit_for_one_window` asserts
`read(*eight[:4]).newest == eight[3]` where `eight[2].at > eight[3].at`. No assertion is removed or loosened; no test
is renamed, so `docs/project/engine-test-map/` does not change. This was checked: with the new `control_law.py`, the
old line fails and the changed line passes; with the old `control_law.py`, the changed line passes too.

## Global Constraints

- STEP LIMIT: never run `uv run pytest -q -n 4`, `tests/` or any whole folder. The only commands are
  `timeout 300 uv run pytest -q tests/modules/resources/application/logic/test_control_law_cuts.py tests/modules/resources/application/logic/test_control_law.py`,
  `uv run ruff check`, `timeout 600 uv run xarch check --strict`.
- At most about 300 changed lines of code and tests; green on its own. This plan: `control_law.py` about +185/-27
  (the twelve new constants with their docstrings and the two contract docstrings are about 75 of them), the new test
  file 226 lines, one changed line in `test_control_law.py`. That is over the spec's estimate; the code was written and
  run while planning, and nothing in it is optional.
- `uv run xarch where tests/modules/resources/application/logic/test_control_law_cuts.py` was run while planning:
  new file, unit tier, may import its own module's `application/logic/` and `domain/` and the kernel, test code from
  `tests/modules/resources/` only, no I/O, no clock, no fakes.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only (what a caller can rely on).
- No `Fake*` class; no change to `architecture/unlit/unlit.yaml`, the guards or `tests/architecture/`; nothing under
  `tests/scenario/`; no workflow digest change; `SCHEMA_VERSION` stays 1.
- No test asserts on the wall clock: `now` is the literal float `NOW = 100_000.0`.
- Constants verbatim: `FLOOR = 1`, `START_RAISE_RECORDS = 4`, `RAISE_RECORDS = 12`, `COOLDOWN_RECORDS = 20`,
  `CUT_PAUSE_RECORDS = 4`, `BREAK_SECONDS = 120.0`, `MEMORY_SOME_HIGH = 10.0`, `MEMORY_FULL_HIGH = 5.0`,
  `SWAP_RECORDS = 4`, `SWAP_HIGH_MB = 256`, `SWAP_CALM_MB = 64`, `IO_HIGH = 40.0`, `CPU_HIGH = 80.0`,
  `LOAD_HIGH = 1.5`; reserve `max(1024, ram_mb // 10)`. The 6.2 constants keep their values.
- Reasons, exact strings: `"memory pressure"`, `"low memory"`, `"swapping"`, `"io pressure"`, `"cpu pressure"`,
  `"load"`, `"ring damaged"` (and 6.2's `"start"`, `"calm"`).
- `domain/limits.py`, `domain/sample.py` and `tests/modules/resources/application/logic/sample_rows.py` are not changed.
- `control_law.py` may import only the resources module's `application/logic/` and `domain/`, and the kernel;
  `Sequence` comes from `collections.abc`. No class with methods in `logic/` (xarch `parts.logic.holds`).
- Out of scope (do not add): killing or pausing running steps, `Costs` from the run store (6.4), the sampler, emptying
  a damaged ring, the admission check, `no load reading`, `locks unavailable`, `governor_limit` events, `fixed`/`off`
  (story 7), thresholds as settings.
- Commit message: `feat(resources): the control law halves on pressure, cools down and holds over a break`.

## Review Focus

1. **A wall clock set back** (a record whose `at` is before its neighbour's): it holds, and the raise needs a whole
   new window after it. Pinned by `test_a_clock_set_back_holds_the_limit_for_one_window` (limit 1 through the 7th
   record, raise at the 8th; a high record set back cuts nothing).
2. **A high record right after a break** (gap or set-back clock): held, not cut; the next high record cuts. Pinned in
   `test_a_gap_of_more_than_two_minutes_holds_the_limit_and_restarts_the_window` (`next_high` cuts at seq 14) and the
   set-back test.
3. **A high record at the floor**: no change, no pause, no cooldown, slow start kept (4 calm full records raise).
   Pinned by `test_a_cut_is_never_below_one` (`at_floor`).
4. **Swap values missing or a window shorter than four records** (fresh ring, ring just after a break): the rule is
   skipped, never read as growth from 0. Pinned in `test_swap_that_grew_by_256_mb_over_four_records_cuts`
   (`after_break` with 3 earlier records cuts nothing, the 4th does; a `None` at the base or at the record cuts
   nothing).
5. **A damaged ring with a raise or a cut at its newest record**: only `ring damaged` changes, `agent` before `gate`.
   Pinned in `test_a_damaged_ring_is_the_floor_and_says_so` (raise at seq 12; cut at seq 13).

## File map

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/resources/application/logic/control_law.py` | modify (whole file given below) | the pure law: constants, `is_calm`, `high_reason`, `read_limits` and private helpers |
| `tests/modules/resources/application/logic/test_control_law_cuts.py` | create | unit tests of the cut, pause, cooldown, slower raise, breaks, swap, low memory, damage, determinism |
| `tests/modules/resources/application/logic/test_control_law.py` | modify line 149 only | the 6.2 fixture's times rise with `seq` (see "Spec conflict") |

---

### Task 1: The control law halves on pressure, cools down and holds over a break

**Files:**
- Modify: `tests/modules/resources/application/logic/test_control_law.py:149`
- Create: `tests/modules/resources/application/logic/test_control_law_cuts.py`
- Modify: `unlit/modules/resources/application/logic/control_law.py` (whole file, currently 111 lines)

**Interfaces:**
- Consumes (unchanged, read only): `Sample(seq, at, load, agents_running, gates_running)` and
  `RingRead(samples, damaged)` from `unlit/modules/resources/domain/sample.py`; `HostLoad` fields `load1`,
  `cpu_some10`, `mem_some10`, `mem_some60`, `mem_full10`, `io_some10`, `mem_available_mb`, `swap_used_mb` and
  `HostFacts(cores, ram_mb, swap_mb)` from `domain/host.py`; `Ceilings.of`, `Costs.of`,
  `LimitChange(seq, kind, old, new, reason, sample)`, `Reading(agent, gate, state, changes, newest)`, `SlotKind` from
  `domain/limits.py`; `calm(seq, at, *, running=(0, 0), **load)`, `high(seq, at, *, signal="memory", running=(0, 0))`
  (memory high is `mem_some10=12.0`, cpu `cpu_some10=90.0`, io `io_some10=50.0`), `plain(seq, at, *, running)`
  (`mem_some10=5.0`) from `tests/modules/resources/application/logic/sample_rows.py`. `CALM_LOAD` there has
  `swap_used_mb=0`, `mem_available_mb=64000`, `cpu_some10=1.0`.
- Produces: `high_reason(sample: Sample, earlier: Sequence[Sample], kind: SlotKind, facts: HostFacts) -> str | None`;
  the constants of spec section 2; `read_limits(ring, *, now, ceilings, facts, costs) -> Reading` (same signature,
  fuller contract); `is_calm(sample, kind, facts, costs) -> bool` (unchanged contract).

How the replay works (the code below does exactly this; read it with spec section 4 beside it):

- Records that count are sorted by `seq`; `position` is the 0-based index in that list (only differences of positions
  are used, so 0- or 1-based makes no difference).
- `earlier` is the list of counted records since the last break, before the current one. At a record after a break it
  becomes `[that record]` (so the next record has one earlier record), and that record is skipped for both classes
  after its run and full are cleared (`continue`).
- Per class, `_step` tries a cut first (high reason, out of the pause `position - last_cut > 4`, and
  `max(1, min(limit, running) // 2) < limit`); otherwise a record that is not calm clears run and full; otherwise it
  counts run and full and raises when `run >= R` (`R` is 4 before any cut and 12 after), full, out of the cooldown
  (`position - last_cut > 20`) and below the ceiling.
- A high record is never calm (every high threshold is above its calm threshold, and `is_calm` checks every signal for
  both classes), so "high but no cut" falls into the "not calm" branch.

- [ ] **Step 1: Make the 6.2 fixture's times rise with `seq`**

In `tests/modules/resources/application/logic/test_control_law.py`, replace line 149:

```python
    backwards = [plain(1, NOW, running=(8, 4))] + [FULL(seq, NOW - 15.0 * (seq - 1)) for seq in range(2, 6)]
```

with:

```python
    backwards = [plain(1, NOW - 60.0, running=(8, 4))] + [FULL(seq, NOW - 15.0 * (5 - seq)) for seq in range(2, 6)]
```

Change nothing else in that file. Then run it against the current (old) law:

Run: `timeout 300 uv run pytest -q tests/modules/resources/application/logic/test_control_law.py`
Expected: `25 passed`.

- [ ] **Step 2: Write the failing tests**

Run first: `uv run xarch where tests/modules/resources/application/logic/test_control_law_cuts.py` (expect
`kind: test, unit tier`). Then create `tests/modules/resources/application/logic/test_control_law_cuts.py` with
exactly this content:

```python
from collections.abc import Callable
from functools import partial

import pytest

from tests.modules.resources.application.logic.sample_rows import calm, high, plain
from unlit.modules.resources.application.logic.control_law import high_reason, read_limits
from unlit.modules.resources.domain.host import HostFacts
from unlit.modules.resources.domain.limits import Ceilings, Costs, LimitChange, Reading
from unlit.modules.resources.domain.sample import RingRead, Sample

NOW = 100_000.0
FACTS = HostFacts(cores=8, ram_mb=16384, swap_mb=0)
COSTS = Costs(agent_mb=1024, gate_mb=2048)
CEILINGS = Ceilings(agent=8, gate=4)
RESERVE = 1638
NO_PSI = {"cpu_some10": None, "mem_some10": None, "mem_some60": None, "mem_full10": None, "io_some10": None}
FULL = partial(calm, running=(8, 4))
AGENTS_FULL = partial(calm, running=(8, 0))
HALF = partial(calm, running=(4, 4))
FOUR_BY_FOUR = [(15.0, FULL)] * 12
EIGHT_AGENTS = [(15.0, AGENTS_FULL)] * 28


def series(*makers: Callable[..., Sample]) -> list[Sample]:
    """One sample per maker, `seq` from 1 up, 15 s apart, the last at `NOW`."""
    last = len(makers)
    return [make(seq, NOW - 15.0 * (last - seq)) for seq, make in enumerate(makers, start=1)]


def timed(*steps: tuple[float, Callable[..., Sample]]) -> list[Sample]:
    """One sample per `(gap, maker)`, `seq` from 1 up, each `gap` seconds after the sample before it (the first gap is
    not read), the last at `NOW`."""
    at = NOW - sum(gap for gap, _ in steps[1:])
    samples = []
    for seq, (gap, make) in enumerate(steps, start=1):
        at += gap if seq > 1 else 0.0
        samples.append(make(seq, at))
    return samples


def read(*samples: Sample, now: float = NOW, ceilings: Ceilings = CEILINGS, damaged: bool = False) -> Reading:
    """The reading of a ring holding `samples` as given, under the test machine."""
    return read_limits(RingRead(tuple(samples), damaged), now=now, ceilings=ceilings, facts=FACTS, costs=COSTS)


def raises(reading: Reading) -> list[tuple[int, str, int | None, int]]:
    """`(seq, kind, old, new)` of each `calm` change of `reading`."""
    return [(change.seq, change.kind, change.old, change.new) for change in reading.changes if change.reason == "calm"]


def cuts(reading: Reading) -> list[tuple[int, str, int | None, int, str]]:
    """`(seq, kind, old, new, reason)` of each change of `reading` that is neither `start` nor `calm`."""
    return [
        (change.seq, change.kind, change.old, change.new, change.reason)
        for change in reading.changes
        if change.reason not in ("start", "calm")
    ]


def test_memory_pressure_halves_what_ran_in_both_classes():
    ring = timed(*FOUR_BY_FOUR, (15.0, partial(high, running=(4, 4))))

    reading = read(*ring)

    assert (read(*ring[:12]).agent, read(*ring[:12]).gate) == (4, 4)
    assert (reading.agent, reading.gate) == (2, 2)
    assert reading.changes[-2:] == (
        LimitChange(13, "agent", 4, 2, "memory pressure", ring[-1]),
        LimitChange(13, "gate", 4, 2, "memory pressure", ring[-1]),
    )
    few_ran = read(*timed(*EIGHT_AGENTS, (15.0, partial(high, running=(2, 0)))))
    assert read(*timed(*EIGHT_AGENTS)).agent == 8
    assert (few_ran.agent, few_ran.gate, cuts(few_ran)) == (1, 1, [(29, "agent", 8, 1, "memory pressure")])
    assert cuts(read(*timed(*FOUR_BY_FOUR, (15.0, partial(HALF, mem_full10=5.0))))) == [
        (13, "agent", 4, 2, "memory pressure"), (13, "gate", 4, 2, "memory pressure"),
    ]
    below = read(*timed(*FOUR_BY_FOUR, (15.0, partial(HALF, mem_some10=9.9, mem_full10=4.9))))
    assert (below.agent, below.gate, cuts(below)) == (4, 4, [])


@pytest.mark.parametrize("load, reason", [
    pytest.param({"cpu_some10": 80.0}, "cpu pressure", id="cpu at 80"),
    pytest.param({"io_some10": 40.0}, "io pressure", id="io at 40"),
    pytest.param({**NO_PSI, "load1": 12.0}, "load", id="1.5 per CPU without pressure values"),
    pytest.param({"cpu_some10": 79.9}, None, id="cpu at 79.9"),
    pytest.param({"load1": 100.0, "cpu_some10": 10.0}, None, id="the load is ignored when the cpu pressure reads"),
])
def test_cpu_and_io_pressure_cut_the_gates_and_leave_the_agents(load, reason):
    reading = read(*timed(*FOUR_BY_FOUR, (15.0, partial(HALF, **load))))

    assert reading.agent == 4
    assert (reading.gate, cuts(reading)) == ((2, [(13, "gate", 4, 2, reason)]) if reason else (4, []))
    both = calm(1, NOW, mem_some10=12.0, cpu_some10=90.0)
    assert (high_reason(both, [], "agent", FACTS), high_reason(both, [], "gate", FACTS)) == ("memory pressure",) * 2
    cpu = high(1, NOW, signal="cpu")
    assert (high_reason(cpu, [], "agent", FACTS), high_reason(cpu, [], "gate", FACTS)) == (None, "cpu pressure")


def test_a_cut_is_never_below_one():
    from_two = read(*timed(*[(15.0, FULL)] * 4, (15.0, partial(high, running=(1, 1)))))
    from_three = read(*timed(*[(15.0, FULL)] * 8, (15.0, high)))

    assert cuts(from_two) == [(5, "agent", 2, 1, "memory pressure"), (5, "gate", 2, 1, "memory pressure")]
    assert cuts(from_three) == [(9, "agent", 3, 1, "memory pressure"), (9, "gate", 3, 1, "memory pressure")]
    at_floor = read(*series(FULL, partial(high, running=(8, 4)), FULL, FULL, FULL, FULL))
    assert (cuts(at_floor), raises(at_floor)) == ([], [(6, "agent", 1, 2), (6, "gate", 1, 2)])


def test_no_second_cut_for_four_records():
    reading = read(*timed(*EIGHT_AGENTS, *[(15.0, partial(high, running=(8, 0)))] * 5))

    assert (reading.agent, cuts(reading)) == (4, [(29, "agent", 8, 4, "memory pressure")])


def test_a_fifth_high_record_cuts_again():
    hot = partial(high, running=(8, 0))

    six = read(*timed(*EIGHT_AGENTS, *[(15.0, hot)] * 6))
    with_plain = read(*timed(*EIGHT_AGENTS, (15.0, hot), (15.0, plain), *[(15.0, hot)] * 4))

    assert (six.agent, cuts(six)) == (2, [(29, "agent", 8, 4, "memory pressure"), (34, "agent", 4, 2, "memory pressure")])
    assert cuts(with_plain) == cuts(six)


def test_no_raise_for_twenty_records_after_a_cut():
    cut = [(15.0, AGENTS_FULL)] * 12 + [(15.0, partial(high, running=(4, 0)))]

    twenty = read(*timed(*cut, *[(15.0, AGENTS_FULL)] * 20))
    twenty_one = read(*timed(*cut, *[(15.0, AGENTS_FULL)] * 21))

    assert (twenty.agent, raises(twenty)[-1][0], cuts(twenty)) == (2, 12, [(13, "agent", 4, 2, "memory pressure")])
    assert (twenty_one.agent, raises(twenty_one)[-1]) == (3, (34, "agent", 2, 3))


def test_after_a_cut_a_raise_needs_twelve_calm_records():
    cut = [(15.0, AGENTS_FULL)] * 12 + [(15.0, partial(high, running=(4, 0)))]

    eleven = read(*timed(*cut, *[(15.0, AGENTS_FULL)] * 32))
    twelve = read(*timed(*cut, *[(15.0, AGENTS_FULL)] * 33))

    assert (eleven.agent, raises(eleven)[-1]) == (3, (34, "agent", 2, 3))
    assert (twelve.agent, raises(twelve)[-1]) == (4, (46, "agent", 3, 4))
    assert [seq for seq, *_ in raises(read(*timed(*EIGHT_AGENTS)))] == [4, 8, 12, 16, 20, 24, 28]


def test_swap_that_grew_by_256_mb_over_four_records_cuts():
    grew = read(*timed(*FOUR_BY_FOUR, (15.0, partial(HALF, swap_used_mb=256))))
    almost = read(*timed(*FOUR_BY_FOUR, (15.0, partial(HALF, swap_used_mb=255))))

    assert (grew.agent, grew.gate) == (2, 2)
    assert cuts(grew) == [(13, "agent", 4, 2, "swapping"), (13, "gate", 4, 2, "swapping")]
    assert (almost.agent, almost.gate, cuts(almost)) == (4, 4, [])
    after_break = [*FOUR_BY_FOUR, (121.0, HALF), (15.0, HALF), (15.0, HALF), (15.0, partial(HALF, swap_used_mb=4096))]
    assert cuts(read(*timed(*after_break))) == []
    assert cuts(read(*timed(*after_break, (15.0, partial(HALF, swap_used_mb=8192)))))[0][4] == "swapping"
    unknown = [*[(15.0, FULL)] * 8, (15.0, partial(FULL, swap_used_mb=None)), *[(15.0, FULL)] * 3]
    assert cuts(read(*timed(*unknown, (15.0, partial(HALF, swap_used_mb=4096))))) == []
    assert cuts(read(*timed(*FOUR_BY_FOUR, (15.0, partial(HALF, swap_used_mb=None))))) == []
    before = [(15.0, FULL)] * 7
    assert read(*timed(*before, (15.0, partial(FULL, swap_used_mb=63)))).agent == 3
    assert read(*timed(*before, (15.0, partial(FULL, swap_used_mb=64)))).agent == 2


def test_low_memory_cuts():
    short = read(*timed(*FOUR_BY_FOUR, (15.0, partial(HALF, mem_available_mb=RESERVE - 1))))
    enough = read(*timed(*FOUR_BY_FOUR, (15.0, partial(HALF, mem_available_mb=RESERVE))))

    assert cuts(short) == [(13, "agent", 4, 2, "low memory"), (13, "gate", 4, 2, "low memory")]
    assert (enough.agent, enough.gate, cuts(enough), len(raises(enough))) == (4, 4, [], 6)


def test_a_gap_of_more_than_two_minutes_holds_the_limit_and_restarts_the_window():
    three = [(15.0, AGENTS_FULL)] * 3

    gap = read(*timed(*three, (121.0, AGENTS_FULL)))
    after = read(*timed(*three, (121.0, AGENTS_FULL), *[(15.0, AGENTS_FULL)] * 4))

    assert (gap.agent, read(*series(*[AGENTS_FULL] * 4)).agent) == (1, 2)
    assert raises(after) == [(8, "agent", 1, 2)]
    assert read(*timed(*three, (120.0, AGENTS_FULL))).agent == 2
    held = read(*timed(*FOUR_BY_FOUR, (121.0, partial(high, running=(4, 4)))))
    assert (held.agent, held.gate, cuts(held)) == (4, 4, [])
    next_high = read(*timed(*FOUR_BY_FOUR, (121.0, partial(high, running=(4, 4))), (15.0, partial(high, running=(4, 4)))))
    assert cuts(next_high) == [(14, "agent", 4, 2, "memory pressure"), (14, "gate", 4, 2, "memory pressure")]


def test_a_clock_set_back_holds_the_limit_for_one_window():
    eight = timed(*[(15.0, AGENTS_FULL)] * 3, (-45.0, AGENTS_FULL), *[(15.0, AGENTS_FULL)] * 4)

    reading = read(*eight)

    assert [read(*eight[:count]).agent for count in range(1, 8)] == [1] * 7
    assert raises(reading) == [(8, "agent", 1, 2)]
    assert read(*eight[:4]).newest == eight[3]
    set_back = read(*timed(*FOUR_BY_FOUR, (-45.0, partial(high, running=(4, 4)))))
    assert (set_back.agent, set_back.gate, cuts(set_back)) == (4, 4, [])


def test_a_damaged_ring_is_the_floor_and_says_so():
    twelve = timed(*FOUR_BY_FOUR)
    newest = twelve[-1]

    reading = read(*twelve, damaged=True)

    assert reading == Reading(agent=1, gate=1, state="damaged", changes=(
        LimitChange(12, "agent", 4, 1, "ring damaged", newest),
        LimitChange(12, "gate", 4, 1, "ring damaged", newest),
    ), newest=newest)
    eight = timed(*[(15.0, AGENTS_FULL)] * 8)
    assert read(*eight, damaged=True).changes == (LimitChange(8, "agent", 3, 1, "ring damaged", eight[-1]),)
    cut = timed(*FOUR_BY_FOUR, (15.0, partial(high, running=(4, 4))))
    assert cuts(read(*cut, damaged=True)) == [(13, "agent", 2, 1, "ring damaged"), (13, "gate", 2, 1, "ring damaged")]
    assert read(calm(1, NOW), damaged=True) == Reading(agent=1, gate=1, state="damaged", changes=(), newest=calm(1, NOW))
    assert read(damaged=True) == Reading(agent=1, gate=1, state="damaged", changes=(), newest=None)
    assert read(*twelve, now=NOW + 121.0, damaged=True).state == "damaged"


def test_the_same_ring_gives_the_same_reading_twice():
    hot = partial(high, running=(4, 4))
    ring = timed(*FOUR_BY_FOUR, (15.0, hot), (15.0, hot), (121.0, FULL), *[(15.0, FULL)] * 3)

    for damaged in (False, True):
        assert read(*ring, damaged=damaged) == read(*ring, damaged=damaged)
        assert read(*reversed(ring), damaged=damaged) == read(*ring, damaged=damaged)
    assert cuts(read(*ring)) == [(13, "agent", 4, 2, "memory pressure"), (13, "gate", 4, 2, "memory pressure")]
```

What the numbers mean (ceilings agent 8, gate 4; records 15 s apart unless a gap is named):

- `FOUR_BY_FOUR`: 12 calm records with running (8, 4): both classes raise at seq 4, 8, 12, so 4/4. A 13th record
  with running (4, 4) that is high cuts to `max(1, min(4, 4) // 2) = 2`.
- `EIGHT_AGENTS`: 28 calm records with running (8, 0): the agent raises every 4 records to 8 (seq 4..28), the gate
  stays 1. A high record with running (8, 0) cuts the agent to 4; the gate is at the floor and lists nothing.
- In `test_no_raise_for_twenty_records_after_a_cut` the cut is at seq 13; seq 14..33 are the 20 records of the
  cooldown; seq 34 (`c+21`, run 21 >= 12) raises 2 to 3. `test_after_a_cut_a_raise_needs_twelve_calm_records`
  continues: seq 35..45 do not raise, seq 46 (run 12) raises 3 to 4.
- In the swap test, the growth at seq 13 is measured against seq 9 (`earlier[-4]`). `after_break` puts a 121 s gap
  before seq 13, so at seq 16 `earlier` holds only seq 13..15 (3 records): unknown, no cut; seq 17 has 4 and cuts.
  `before` is 7 calm full records (2/2 at seq 4); the 8th has growth 63 or 64 against seq 4: 63 is calm and raises the
  agent to 3, 64 is not calm and the agent stays 2.
- In the set-back test `eight` has times `NOW-45, NOW-30, NOW-15, NOW-60, NOW-45, NOW-30, NOW-15, NOW`: record 4
  is before record 3, so it is the record after a break.

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/resources/application/logic/test_control_law_cuts.py tests/modules/resources/application/logic/test_control_law.py`
Expected: collection error in `test_control_law_cuts.py`:
`ImportError: cannot import name 'high_reason' from 'unlit.modules.resources.application.logic.control_law'`.

- [ ] **Step 4: Write the law**

Replace the whole content of `unlit/modules/resources/application/logic/control_law.py` with exactly this (the 6.2
parts are kept: the constants, `_below`, `is_calm`'s contract, `_counts`, `_running`; `is_calm` now uses the shared
`_reserve`):

```python
from collections.abc import Sequence
from dataclasses import dataclass, replace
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

RAISE_RECORDS = 12
"""The calm samples in a row that raise a class once it was cut in the replay."""

COOLDOWN_RECORDS = 20
"""The samples after a cut in which the class is not raised."""

CUT_PAUSE_RECORDS = 4
"""The samples after a cut in which the class is not cut again."""

BREAK_SECONDS = 120.0
"""Two neighbouring samples more than this many seconds apart are a break."""

MEMORY_SOME_CALM = 2.0
"""Calm needs the memory PSI `some avg10` and `some avg60` below this."""

MEMORY_FULL_CALM = 1.0
"""Calm needs the memory PSI `full avg10` below this."""

MEMORY_SOME_HIGH = 10.0
"""The memory PSI `some avg10` at or above this is high."""

MEMORY_FULL_HIGH = 5.0
"""The memory PSI `full avg10` at or above this is high."""

SWAP_RECORDS = 4
"""Swap growth is measured against the sample this many before."""

SWAP_HIGH_MB = 256
"""Swap growth in MiB at or above this is high."""

SWAP_CALM_MB = 64
"""Calm needs a known swap growth in MiB below this."""

IO_CALM = 15.0
"""Calm needs the IO PSI `some avg10` below this."""

IO_HIGH = 40.0
"""The IO PSI `some avg10` at or above this is high."""

CPU_CALM = 50.0
"""Calm needs the CPU PSI `some avg10` below this."""

CPU_HIGH = 80.0
"""The CPU PSI `some avg10` at or above this is high."""

LOAD_CALM = 0.8
"""Calm needs the one-minute load per CPU below this when the CPU PSI cannot be read."""

LOAD_HIGH = 1.5
"""The one-minute load per CPU at or above this is high when the CPU PSI cannot be read."""

RESERVE_MIN_MB = 1024
"""The least memory in MiB kept free beside the cost of one more step."""

RESERVE_SHARE = 10
"""The memory kept free is at least the machine's memory divided by this."""

KINDS: tuple[SlotKind, ...] = ("agent", "gate")
"""The classes in the order their changes are listed at the same `seq`."""


def _below(value: float | None, threshold: float) -> bool:
    return value is None or value < threshold


def _at_least(value: float | None, threshold: float) -> bool:
    return value is not None and value >= threshold


def _reserve(facts: HostFacts) -> int:
    return max(RESERVE_MIN_MB, facts.ram_mb // RESERVE_SHARE)


def is_calm(sample: Sample, kind: SlotKind, facts: HostFacts, costs: Costs) -> bool:
    """`True` exactly when `sample` has at least one readable value and every readable signal is calm for `kind`:
    memory PSI `some avg10` and `some avg60` below `MEMORY_SOME_CALM` and `full avg10` below `MEMORY_FULL_CALM`;
    available memory at least `max(RESERVE_MIN_MB, ram_mb // RESERVE_SHARE) + costs.of(kind)`; IO PSI below
    `IO_CALM`; CPU PSI below `CPU_CALM`; and, only when the CPU PSI is `None`, `load1 / cores` below `LOAD_CALM`.
    A `None` value skips its rule."""
    load = sample.load
    if not load.readable:
        return False
    memory = load.mem_available_mb is None or load.mem_available_mb >= _reserve(facts) + costs.of(kind)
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


def _swap_growth(sample: Sample, earlier: Sequence[Sample]) -> int | None:
    if len(earlier) < SWAP_RECORDS:
        return None
    used, before = sample.load.swap_used_mb, earlier[-SWAP_RECORDS].load.swap_used_mb
    return None if used is None or before is None else used - before


def high_reason(sample: Sample, earlier: Sequence[Sample], kind: SlotKind, facts: HostFacts) -> str | None:
    """The reason `sample` is high for `kind`, or `None`. `earlier` is the samples before `sample`, oldest first; only
    its last `SWAP_RECORDS` are read. The rows, in this order, the first that holds and cuts `kind` answering:
    `"memory pressure"` (memory PSI `some avg10` at least `MEMORY_SOME_HIGH` or `full avg10` at least
    `MEMORY_FULL_HIGH`), `"low memory"` (available memory below `max(RESERVE_MIN_MB, ram_mb // RESERVE_SHARE)`) and
    `"swapping"` (swap growth over the `SWAP_RECORDS` samples before at least `SWAP_HIGH_MB`), which cut both
    classes; `"io pressure"` (IO PSI at least `IO_HIGH`), `"cpu pressure"` (CPU PSI at least `CPU_HIGH`) and
    `"load"` (`load1 / cores` at least `LOAD_HIGH`, only when the CPU PSI is `None`), which cut only `gate`. A `None`
    value skips its rule; the swap growth is unknown, and its rule skipped, when `earlier` holds fewer than
    `SWAP_RECORDS` samples."""
    load = sample.load
    growth = _swap_growth(sample, earlier)
    rows: tuple[tuple[str, bool, tuple[SlotKind, ...]], ...] = (
        ("memory pressure", _at_least(load.mem_some10, MEMORY_SOME_HIGH) or _at_least(load.mem_full10, MEMORY_FULL_HIGH), KINDS),
        ("low memory", load.mem_available_mb is not None and load.mem_available_mb < _reserve(facts), KINDS),
        ("swapping", growth is not None and growth >= SWAP_HIGH_MB, KINDS),
        ("io pressure", _at_least(load.io_some10, IO_HIGH), ("gate",)),
        ("cpu pressure", _at_least(load.cpu_some10, CPU_HIGH), ("gate",)),
        ("load", load.cpu_some10 is None and load.load1 is not None and load.load1 / facts.cores >= LOAD_HIGH, ("gate",)),
    )
    return next((reason for reason, holds, cuts in rows if holds and kind in cuts), None)


def _counts(sample: Sample, now: float) -> bool:
    return now - MAX_AGE_SECONDS <= sample.at <= now + FUTURE_SLACK_SECONDS


def _running(sample: Sample, kind: SlotKind) -> int:
    return sample.agents_running if kind == "agent" else sample.gates_running


def _is_break(before: Sample, sample: Sample) -> bool:
    return sample.at - before.at > BREAK_SECONDS or sample.at < before.at


@dataclass(frozen=True)
class _Law:
    kind: SlotKind
    ceiling: int
    limit: int = FLOOR
    run: int = 0
    full: bool = False
    last_cut: int | None = None


def _within(law: _Law, position: int, records: int) -> bool:
    return law.last_cut is not None and position - law.last_cut <= records


def _step(law: _Law, sample: Sample, position: int, reason: str | None, calm: bool) -> tuple[_Law, LimitChange | None]:
    running = _running(sample, law.kind)
    cut = max(FLOOR, min(law.limit, running) // 2)
    if reason is not None and not _within(law, position, CUT_PAUSE_RECORDS) and cut < law.limit:
        change = LimitChange(sample.seq, law.kind, law.limit, cut, reason, sample)
        return replace(law, limit=cut, run=0, full=False, last_cut=position), change
    if not calm:
        return replace(law, run=0, full=False), None
    counted = replace(law, run=law.run + 1, full=law.full or running >= law.limit)
    needed = START_RAISE_RECORDS if law.last_cut is None else RAISE_RECORDS
    if counted.run < needed or not counted.full or _within(law, position, COOLDOWN_RECORDS) or law.limit >= law.ceiling:
        return counted, None
    change = LimitChange(sample.seq, law.kind, law.limit, law.limit + 1, "calm", sample)
    return replace(law, limit=law.limit + 1, run=0, full=False), change


def _replay(counted: list[Sample], ceilings: Ceilings, facts: HostFacts, costs: Costs) -> tuple[dict[SlotKind, _Law], list[LimitChange]]:
    first = counted[0]
    laws = {kind: _Law(kind, ceilings.of(kind)) for kind in KINDS}
    changes = [LimitChange(first.seq, kind, None, FLOOR, "start", first) for kind in KINDS]
    earlier: list[Sample] = []
    for position, sample in enumerate(counted):
        if position and _is_break(counted[position - 1], sample):
            earlier = [sample]
            laws = {kind: replace(law, run=0, full=False) for kind, law in laws.items()}
            continue
        growth = _swap_growth(sample, earlier)
        for kind in KINDS:
            calm = is_calm(sample, kind, facts, costs) and (growth is None or growth < SWAP_CALM_MB)
            laws[kind], change = _step(laws[kind], sample, position, high_reason(sample, earlier, kind, facts), calm)
            if change is not None:
                changes.append(change)
        earlier.append(sample)
    return laws, changes


def read_limits(ring: RingRead, *, now: float, ceilings: Ceilings, facts: HostFacts, costs: Costs) -> Reading:
    """The limits replayed from the samples of `ring` that count (`at` from `now - MAX_AGE_SECONDS` to
    `now + FUTURE_SLACK_SECONDS`, both included), in ascending `seq` order; every count is in samples, never in
    seconds. No sample counts: `FLOOR` for both classes, no change, state `damaged` when `ring.damaged` and `empty`
    otherwise. Otherwise each class starts at `FLOOR` at the first sample, and then at each sample:

    - the sample after a break (more than `BREAK_SECONDS` after the one before it, or before it in time) holds: no
      cut, no raise, and the calm count starts again;
    - a sample high for the class (`high_reason`, the swap growth measured only within samples since the last break)
      cuts it to `max(FLOOR, min(limit, running) // 2)`, with the high reason, when that is below the limit and the
      class is not within `CUT_PAUSE_RECORDS` samples after its last cut;
    - a sample calm for the class (`is_calm`, and a known swap growth below `SWAP_CALM_MB`) counts toward a raise by
      one, never past its ceiling, once the class was full (running at least its limit) in one of them, at the
      `START_RAISE_RECORDS`-th calm sample in a row, or the `RAISE_RECORDS`-th once the class was cut, and never
      within `COOLDOWN_RECORDS` samples after its last cut;
    - a cut, a raise and any sample neither cutting nor calm start the calm count again.

    When `ring.damaged`, both limits are `FLOOR`, the state is `damaged`, and the only changes are one `"ring damaged"`
    change at the newest sample for each class whose replayed limit is above `FLOOR`. Otherwise the state is `stale`
    when the newest sample (highest `seq`) is more than `STALE_SECONDS` before `now`, `live` otherwise. The same
    `ring` and arguments always give the same reading."""
    counted = sorted((sample for sample in ring.samples if _counts(sample, now)), key=lambda sample: sample.seq)
    if not counted:
        return Reading(agent=FLOOR, gate=FLOOR, state="damaged" if ring.damaged else "empty", changes=(), newest=None)
    laws, changes = _replay(counted, ceilings, facts, costs)
    newest = counted[-1]
    if ring.damaged:
        dropped = tuple(
            LimitChange(newest.seq, kind, law.limit, FLOOR, "ring damaged", newest) for kind, law in laws.items() if law.limit > FLOOR
        )
        return Reading(agent=FLOOR, gate=FLOOR, state="damaged", changes=dropped, newest=newest)
    state: Literal["live", "stale"] = "stale" if newest.at < now - STALE_SECONDS else "live"
    return Reading(agent=laws["agent"].limit, gate=laws["gate"].limit, state=state, changes=tuple(changes), newest=newest)
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/resources/application/logic/test_control_law_cuts.py tests/modules/resources/application/logic/test_control_law.py`
Expected: `42 passed` (17 new test cases, the cpu/io table counting 5, and the 25 of 6.2).

- [ ] **Step 6: Run the lint and architecture gates**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `timeout 600 uv run xarch check --strict`
Expected: no `weak:` or `strict:` finding line (if `_Law` is reported by `parts.logic.holds`, it has gained a method:
keep it a plain frozen record and keep the logic in `_step`).

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/resources/application/logic/control_law.py \
  tests/modules/resources/application/logic/test_control_law_cuts.py \
  tests/modules/resources/application/logic/test_control_law.py
git commit -m "feat(resources): the control law halves on pressure, cools down and holds over a break"
```

## Self-review against the spec

- §1 rest of the law, pure, 6.2 still true: Step 4; 6.2 file green (Step 1 changes times only, see "Spec conflict").
- §2 constants with one-line docstrings, `BREAK_SECONDS` separate from `STALE_SECONDS`: Step 4.
- §3 `high_reason` order, kinds, `None` skips, `load1` ignored when CPU PSI reads, swap growth over `earlier[-4]`,
  calm needs growth `< 64`: Step 4 (`high_reason`, `_swap_growth`, `_replay`); tests memory, cpu/io/load, low memory,
  swap.
- §4 break (`> 120` or set back; exactly 120 and equal times are not), `earlier` reset at a break, rules 1-5, pause
  `c+1..c+4`, cooldown `c+1..c+20`, `R` 4/12, no-cut at floor, counts over breaks: `_is_break`, `_step`, `_replay`;
  tests gap, set-back, never below one, second cut, fifth cut, twenty, twelve.
- §5 damaged: floor, `newest`, only `ring damaged` changes for classes above the floor, empty damaged, damaged over
  stale: `read_limits`; damaged test.
- §6 raises nothing: `None` skips everywhere, `cores >= 1`.
- §7 file shape: public names `high_reason` and the constants; private `_Law`, `_step`, `_within`, `_swap_growth`,
  `_is_break`, `_reserve`, `_at_least`, `_replay`.
- §9 every named test exists in Step 2 with the spec's name; both named files are the only test commands.
- §11 Review Focus: copied above with the assertion that pins each.
<!-- task-pipeline: validated -->
