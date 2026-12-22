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
