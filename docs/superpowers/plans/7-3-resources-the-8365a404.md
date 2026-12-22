STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# 7.3 resources: the adaptive claim — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** In `adaptive` mode a claim samples the machine at the gate (at most one sample per 15 s machine-wide),
replays the ring through `read_limits`, applies the admission check, reports every limit change once per governor
instance, and falls back to counting inside the process when a lock cannot be taken.

**Architecture:** A new `SamplerService` (`application/services/sampler_service.py`) owns the ring: it opens it lazily
through a factory (`bootstrap/app.py` passes `partial(FlockSampleRing, ...)`), appends one sample under the ring's lock
when the newest is 15 s old or newer than now, heals a damaged ring, and turns every `OSError` into
`SlotLocksUnavailable`. `GovernorService` gains the sampler and the `Clock`; in `adaptive` mode it calls `refresh()`,
replays the ring with `read_limits`, keeps a by-`seq` record of the changes it reported, and decides the claim under the
gate lock with the admission check (`control_law.reserve`, made public). When `refresh()` or `SlotFiles.claim` raises
`SlotLocksUnavailable`, the claim is decided in-process with negative holds. `fixed` and `off` keep the 7.2 behaviour.

**Tech Stack:** Python 3.13, frozen dataclasses, `typing.Protocol` ports, `fcntl.flock` (through `FlockSampleRing`
and `FlockSlotFiles`), pytest integration tier over `build_app` (`wired_app` in `tests/fakes/edges.py`), `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/7-3-resources-the-8365a404.md` (prepended in full below, then the plan).

---

## The spec

# 7.3 resources: the adaptive claim — design spec

Card `8365a404` (M08, Story 7, Task 7.3). Parent design: `docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md`
on the branch `docs/m08-recut-spec` (cited below as "design §x, line n"). Parent plan:
`docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md` on the same branch, "Global Constraints" (lines 20-42)
and "Task 7.3" (lines 745-779).

### 0. Step limit (read first)

In every step of this card (plan, implement, review) **never run the whole suite** (`uv run pytest -q -n 4`) and
never a whole folder such as `tests/` or `tests/modules/`: a step has a 30-minute limit and the whole suite, with the
run's temp folder on disk, does not fit in it. Run only the test files this spec names, plus `uv run ruff check` and
`uv run xarch check --strict`. The run's own verify step runs the full gate after review.

The plan written from this spec **must open with this exact first line**:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

Implement and review obey that line even where a methodology text says to run the project's whole suite.

The test files a step may run:

- `tests/modules/resources/application/test_claim_slot_adaptive.py` (new)
- `tests/modules/resources/application/test_claim_slot.py` and `test_release_slot.py` (the 7.2 tests; they must stay
  green and unchanged)
- `tests/modules/resources/application/logic/test_control_law.py` and any `test_control_law_*.py` beside it (only if
  `control_law.py` is touched, see §4.6)
- `tests/modules/resources/adapters/test_flock_sample_ring.py` (only if `flock_sample_ring.py` is touched, see §4.7)

### 1. What it delivers

In `adaptive` mode a claim samples the machine at the gate (at most one sample per 15 s on the machine, whoever
writes it), replays the ring through `read_limits`, applies the admission check, and reports every limit change
exactly once per governor instance. `fixed` and `off` behave as after 7.2.

Inherited constraints:

- Sampling at the gate, no daemon, no thread; skip when the ring's lock is held elsewhere; re-read the newest record
  under the lock (design §8.4, lines 277-289).
- The law is `read_limits`, already built (design §8.5, lines 291-345; plan Tasks 6.2, 6.3).
- The admission check (design §8.5 "The admission check", lines 339-341).
- Only new starts are withheld; no running step is stopped (design §8.5, lines 343-345).
- The table of `adaptive` / `fixed` / `off` / "a lock cannot be taken" (design §8.7, lines 353-362).
- The event shape, the reasons and "a process records each change once" (design §9.3, lines 424-442).
- Constants verbatim: `SAMPLE_SECONDS = 15.0`, reserve `max(1024, ram_mb // 10)`, `FLOOR = 1` (plan, Global
  Constraints, lines 36-41).
- No background sampler (design §13, question 11, line 562).

### 2. Out of scope

- A background sampler or thread (design §8.4; §13 q. 11). A queue or fairness line between waiters (design §13 q. 9).
- Polling every 5 s while waiting, the `waiting for a <class> slot` detail, and turning `LimitChanged` into the
  `governor_limit` event on a run: Story 8 (Tasks 8.1-8.6). This card only returns `changes` in the claim results.
- What `ShowResources` shows (the `limits` / `state` view): Task 7.4.
- Any change to `read_limits`, the ring codec's format, `FlockSlotFiles`, the machine file or the ceilings, beyond
  §4.6 and §4.7.
- `unlit status` (Task 10.1). Step costs (Story 9).

### 3. Files

- Create: `unlit/modules/resources/application/services/sampler_service.py`
- Create: `unlit/modules/resources/application/ports/sample_ring.py` (the `SampleRing` port the plan's Task 5.4 names
  but 5.4 did not ship; §4.7)
- Modify: `unlit/modules/resources/application/services/governor_service.py`, `unlit/bootstrap/app.py`
- Modify, small: `unlit/modules/resources/application/logic/control_law.py` (expose the reserve, §4.6),
  `unlit/modules/resources/adapters/flock_sample_ring.py` (subclass the port, §4.7), `unlit/bootstrap/ports.py` (only if
  the ring is exposed on `ResourcesPorts`)
- Test: `tests/modules/resources/application/test_claim_slot_adaptive.py`

Run `uv run xarch where <path>` before creating each new file.

Size: about 300 lines of code and tests is the target; the card must not exceed 500. Keep the test file compact
(shared host-file texts and a `claim`/`advance` helper; no copy of a helper that `host_files.py` or `wired.py`
already has). All thirteen tests of §5 belong to this card.

### 4. Observable behavior

### 4.1 Modes

| Mode / state | Limit | Counted | Samples | `changes` |
|---|---|---|---|---|
| governor off (`Settings.resources` false) | none | no | none, no file | none (as 7.2) |
| machine file broken | — | — | none, no file | `SlotRefused` (as 7.2) |
| `fixed` | the ceiling | machine-wide | none, no ring file created | none |
| `adaptive`, load readable | `read_limits(...).of(kind)` | machine-wide | yes | every new change |
| `adaptive`, no sample counts and no load readable | the ceiling | machine-wide | none | once: `no load reading` |
| `adaptive`, a lock cannot be taken | the ceiling | in this process only | none | once: `locks unavailable: <error>` |

- Building the app creates no file and no folder. The existing 7.2 tests
  `test_the_governor_off_makes_no_governor_folder` and `test_a_broken_machine_file_makes_no_governor_folder` stay
  green: the ring (`<data dir>/governor/samples.ring`, design §8.3 line 270) is created on the first adaptive claim
  or release that samples, never earlier, never in `fixed` or `off` mode, and never before `machine.config()` has been
  read without error.
- `fixed` mode keeps the 7.2 behaviour exactly.

### 4.2 `SamplerService.refresh() -> RingRead`

- Reads the ring. Its newest sample is the decodable sample with the highest `seq` (whether or not it counts for the
  law, and also in a damaged ring).
- When there is no newest sample, or the newest sample's `at` is `SAMPLE_SECONDS` or more before the clock's now, or
  after the clock's now (a clock set back), it reads `MachineService.load()`. With a readable load it appends one
  sample under the ring's lock, taken without waiting: inside the lock it reads the newest sample again and decides
  again, so two processes racing never both append. Not getting the lock: nothing is written.
- The sample appended: `seq` = newest `seq + 1` (1 when the ring holds no decodable sample), `at` = the clock's now
  as Unix seconds, `load` = `MachineService.load()`, `agents_running` / `gates_running` = `SlotFiles.running(kind,
  span)` with `span` the ceiling of that class.
- A damaged ring (`read_ring(...).damaged`) is healed by the writer: under the lock the ring is emptied and only the
  new sample is written, at `offset_of(seq)`, with `seq` continuing from the highest decodable `seq`. A ring read
  afterwards is not damaged.
- With no readable load nothing is appended.
- Answers the ring as it reads after any append.
- Uses only the injected `Clock` for time (never `time.time()` or `datetime.now()`).
- An `OSError` of the ring (creating, reading or locking it) and the `SlotLocksUnavailable` of `SlotFiles.running`
  are reported to the governor as "locks unavailable" (as `SlotLocksUnavailable` with the error's text, or an
  equivalent the plan picks); nothing else propagates out of `refresh()`.
- `SAMPLE_SECONDS = 15.0` is a public module constant (in `sampler_service.py` or a logic file) with a docstring.

### 4.3 `GovernorService.claim` in adaptive mode

Order of a claim:

1. Governor off: `SlotGranted(NO_SLOT)`, nothing read (as 7.2).
2. `machine.config()`; its `MachineConfigError` propagates before any file is touched (as 7.2).
3. `fixed`: the 7.2 claim, no sampling, `changes` empty.
4. `adaptive`: `refresh()`; then `read_limits(ring, now=clock's now, ceilings, facts, costs)`; the limit is
   `reading.of(kind)`; then the slot claim.

The decision under the gate lock (`SlotFiles.claim`), and the reason of a withheld claim, in this precedence:

- the gate lock is held elsewhere: `SlotWithheld(limit, UNCOUNTED, "busy")`;
- `running >= limit`: `"limit"`;
- the admission check fails — `running >= 1` and the reading's newest counted sample has `mem_available_mb` known and
  `< reserve(facts) + costs.of(kind)`: `"memory"`, whatever the limit (design §8.5 lines 339-341);
- this process holds `cmd.ceiling` or more slots of the class: `"project ceiling"`;
- otherwise `SlotGranted(hold)`.

No counted sample (`reading.newest is None`): the admission check is skipped.

**No load reading.** When the reading has no counted sample and `refresh()` could not append because the load is not
readable, the limit is the class's ceiling (slots still counted machine-wide), and the first such claim of this
service carries one `LimitChanged(kind, None, ceiling, "no load reading", inputs)`; later claims do not repeat it. A
ring whose samples count (written by another process) is replayed by the law as usual.

**Locks unavailable.** When `refresh()` or `SlotFiles.claim` reports that a lock cannot be taken, the claim is
decided inside this process: granted when this service's in-process holds of the class are fewer than the class's
ceiling and fewer than `cmd.ceiling` (any number when `None`), else `SlotWithheld(ceiling, in-process count,
"limit" | "project ceiling")`. An in-process hold is an `int` distinct from `NO_SLOT`, from `UNCOUNTED` and from every
hold `SlotFiles` gives (the plan picks the range). The first claim of this service that meets it carries one
`LimitChanged(kind, None, ceiling, "locks unavailable: <error text>", inputs)`; never again for this service. Nothing
raises; no sample is written.

**Changes.** The service remembers the highest `seq` of a change it has reported (0 at start). Each adaptive claim's
result (`SlotGranted.changes` and `SlotWithheld.changes`) holds, in the reading's order, every `LimitChange` of the
reading with `seq` above it, of both classes, as `LimitChanged(kind, old, new, reason, inputs)`; the remembered `seq`
then becomes the highest reported. When the ring's newest `seq` is below the remembered one (the ring was emptied),
the service reports from the start again. A new service instance (another process) reports every change the ring
holds at its first claim. The `no load reading` and `locks unavailable` changes are carried beside these.

`inputs` (design §9.3, lines 428-432), from the change's own sample: `seq`, `load1`, `cpu_some10`, `mem_some10`,
`mem_some60`, `mem_full10`, `io_some10`, `mem_available_mb`, `swap_used_mb` (each `None` when missing), `running`:
`{"agent": agents_running, "gate": gates_running}`, plus `cores` (`facts.cores`), `ceiling` (the class's ceiling) and
`cost_mb` (`costs.of(kind)` of the change's class). For `no load reading` and `locks unavailable` there is no sample:
`inputs` holds only `cores`, `ceiling` and `cost_mb`.

### 4.4 `GovernorService.release`

- An in-process hold: `SlotReleased()`, the count goes down by one; the same hold again: `SlotUnknown(hold)`.
- Otherwise `SlotFiles.release` as in 7.2.
- In adaptive mode the release also calls `refresh()` (design §8.4 line 280). Sampling at a release never changes the
  release's result and never raises: a broken machine file, `fixed` mode, no load or locks unavailable simply skip it.

### 4.5 A running step is never stopped

A limit below the number running withholds new claims only; every hold already granted stays valid and releases with
`SlotReleased()` (design §8.5 lines 343-345).

### 4.6 The reserve

The admission check uses the same reserve as the law: `control_law`'s private `_reserve` becomes public (`reserve`,
with a contract docstring) and the governor imports it. The formula is not copied. The law's behaviour does not
change.

### 4.7 The `SampleRing` port

`ports/sample_ring.py`: a `Protocol` with `read() -> bytes` and `append(edit: Callable[[bytes], tuple[int, bytes] |
None]) -> bool`, contracts copied from `FlockSampleRing`. `FlockSampleRing` subclasses it, as `FlockSlotFiles`
subclasses `SlotFiles`; its behaviour does not change. The sampler gets the ring lazily (a factory or equivalent built
in `bootstrap/app.py` over `settings.data_dir / "governor" / "samples.ring"`, `FlockFiles()`, size
`RING_RECORDS * RECORD.size`), so §4.1's "no file at build" holds. `bootstrap/app.py` passes the app's `Clock` to the
service(s) that need it.

### 4.8 Docstrings

`GovernorService.claim` / `release` and `SamplerService.refresh` docstrings state the contract of §4.2-4.5 (modes,
limit, admission check, reasons, changes, locks unavailable, no load reading), contract only.

### 5. Tests

All in `tests/modules/resources/application/test_claim_slot_adaptive.py`, **integration tier**: they drive the real
`ResourcesController` of `wired_app(fakes, governed=True)` (from `tests/fakes/edges.py`), with the host's `/proc` and
`/sys` written as files under the sandbox's host root (`write_host(HOST, ...)`), the machine file written with
`write_config(...)`, and only the clock faked (`fakes.clock.advance(seconds)`). Why this tier: the behaviour is the
cooperation of the sampler, the ring file, the slot files, the law and the machine file; only the real program over
real files proves it, and the edges rule says only the clock may be faked. No `Fake*` class is added; no test asserts
on the wall clock; no sleeping. Each test that waits does it as a waiting step does: write the host files, advance
the fake clock by 15 s, claim again.

Shared test setup: a machine of 16 GiB and 4 cores (`sys/devices/system/cpu/online` `0-3`, `MemTotal: 16777216 kB`),
so the reserve is 1638 MB and the agent cost 1024 MB (no run database: default costs). Machine file: `version = 1`,
`[resources]`, `mode = "adaptive"`, `agents_max = 4`, `gates_max = 4`. Host texts (values exactly representable in
float32):

- calm: PSI files all `0.00`, `MemAvailable: 8388608 kB`, swap total and free equal, `loadavg` `0.50 ...`;
- memory pressure: as calm but memory `some avg10=14.50`;
- low memory: as calm but `MemAvailable: 2048000 kB` (2000 MB: at least the reserve, below reserve + cost, so the law
  neither cuts nor raises).

Ring inspection reads `DATA / "unlit" / "governor" / "samples.ring"` with `read_ring` (a logic function, allowed in a
test). Claims use `kind="agent"` unless stated.

| # | Test | Proves |
|---|---|---|
| 1 | `test_the_first_step_of_a_class_starts_at_once_and_the_second_waits` | Calm host, empty ring: the first claim is granted and its `changes` hold `start` (`None -> 1`) for `agent` and `gate`; a second claim at the same time is `SlotWithheld(1, 1, "limit")`. |
| 2 | `test_a_calm_minute_with_the_class_full_lets_the_second_step_start` | One step holds; the second claims at t = 0, 15, 30 (withheld, `limit`) and t = 45 (the fourth sample): granted, its `changes` hold `agent` `1 -> 2`, reason `calm`. |
| 3 | `test_memory_pressure_halves_the_limit_and_names_the_reason` | After test 2's state (two holds, limit 2), the memory-pressure host and +15 s: a third claim is withheld with limit 1 and its `changes` hold `agent` `2 -> 1`, reason `memory pressure`, `inputs` with `mem_some10 == 14.5`, `running == {"agent": 2, "gate": 0}`, `ceiling == 4`, `cost_mb == 1024`, `cores == 4`. |
| 4 | `test_a_running_step_is_never_asked_to_stop` | In that state (limit 1, two holds): further claims are withheld (`limit`, running 2), and both holds release with `SlotReleased()`. |
| 5 | `test_a_ring_gone_stale_holds_until_the_claim_samples` | Three calm samples with the class full, then +300 s: the claim is withheld (limit held at 1, no raise although four calm samples exist, `changes` empty), and the ring now holds a sample at the claim's time. |
| 6 | `test_a_clock_set_back_keeps_sampling_and_does_not_raise` | Three calm samples with the class full; `advance(-3600)`; claims at that time and +15 s raise no exception, each appends one sample (`seq` 4, then 5), both are withheld at limit 1, and the first carries `start` (`None -> 1`) at `seq` 4: the samples now more than 60 s ahead no longer count. |
| 7 | `test_a_damaged_ring_falls_to_the_floor_and_heals` | Limit 2 with two holds (as test 2), one more calm claim at +15 s (`seq` 5, no change), then garbage written over the record of `seq` 2, same clock time: the claim appends nothing, its limit is 1 and its `changes` hold `agent` `2 -> 1` `ring damaged`; +15 s: the claim writes a new sample (`seq` 6), the ring file reads not damaged with that one sample, and `changes` hold `start` (`None -> 1`). |
| 8 | `test_low_memory_withholds_a_second_step_at_any_limit` | Limit 2 with one hold, then the low-memory host, +15 s: the claim is `SlotWithheld(2, 1, "memory")`. |
| 9 | `test_a_machine_with_no_proc_runs_at_the_ceiling` | No host files, `agents_max = 3`: claims 1-3 granted, the first carries one `LimitChanged("agent", None, 3, "no load reading", ...)`, the others none; the fourth is `SlotWithheld(3, 3, "limit")`; the ring holds no sample. |
| 10 | `test_every_change_is_reported_once` | Through tests 2-3's sequence, the `changes` of all claims together list each change once (by `kind`, `inputs["seq"]`, `reason`) in order; a second app built over the same fakes (same clock, same data) reports all of them again at its first claim, at the same time. |
| 11 | `test_two_samples_are_never_less_than_fifteen_seconds_apart` | Claims and a release at t = 0, 5, 10, 14 write one sample; a release at t = 15 writes the second, whose `at` is 15 s after the first. |
| 12 | `test_a_folder_that_cannot_be_locked_counts_in_this_process_and_says_so_once` | `DATA/"unlit"/"governor"/"slots"` is a regular file: claims up to the ceiling (4) are granted, the first carries one change `None -> 4` with a reason starting `locks unavailable: `, the others none; the fifth is `SlotWithheld(4, 4, "limit")`; releasing a hold answers `SlotReleased()`, again `SlotUnknown`; then a claim is granted; nothing raises; the ring holds no sample. |
| 13 | `test_fixed_mode_writes_no_sample` | `mode = "fixed"`, calm host: claims behave as at the ceiling, carry no `changes`, and no ring file exists. |

**Fails first with:** test 1 — the second claim is granted (no adaptive limit yet: 7.2 grants up to the ceiling).

The 7.2 tests (`test_claim_slot.py`, `test_release_slot.py`) stay green unchanged. No engine-test-map row names a
test this card renames or removes (none is renamed or removed).

### 6. Review focus

1. **NFS (plan Review Focus 1):** a data folder whose locks raise `OSError` still grants, counted in-process, and says
   so once — test 12. Check that the ring's own `OSError` takes the same path and never escapes `claim` or `release`.
2. **A clock set back (plan Review Focus 3):** limits hold (do not raise early), sampling continues, nothing raises —
   test 6. Check the sampler's "newer than now" rule uses the highest-`seq` sample, not the law's newest counted one.
3. **Reporting bookkeeping after a heal:** a ring emptied by a heal must not silence later changes — test 7. Known
   edge of the by-`seq` rule (design §9.3 lines 437-439): a `ring damaged` change is dated at the newest sample, so
   when a change at that same `seq` was already reported it is not reported again; test 7 avoids it on purpose and
   the plan does not add bookkeeping for it.
4. **Laziness:** no governor folder or ring file in `off`, `fixed`, or with a broken machine file — the two 7.2
   tests and test 13.
5. **Release never fails because of sampling** — test 11 drives a sampling release; review that a broken config or
   locks unavailable at release are swallowed.

### 7. Constraints (every M08 card; plan Global Constraints, lines 20-42)

- Gates green before the commit: `uv run pytest -q -n 4` (run by the verify step only, see §0), `uv run ruff check`,
  `uv run xarch check --strict`. Fix the code, never the check.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- Tests run real code and fake only the edges; `/proc` and `/sys` are files under `Settings.host_root` in the
  sandbox. No new `Fake*` class; `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/` are not edited.
- Nothing under `tests/scenario/` is edited. No workflow digest changes. `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`.
- A new port is named by another file of the app in the same card (the sampler names `SampleRing`).
- Commit message: `feat(resources): the adaptive limit, sampled at the gate and replayed from the ring`.

---

## Global Constraints

- STEP LIMIT: never run `uv run pytest -q -n 4`, `tests/` or any whole folder in implement or review. Run only:
  `tests/modules/resources/application/test_claim_slot_adaptive.py`, `tests/modules/resources/application/test_claim_slot.py`,
  `tests/modules/resources/application/test_release_slot.py`, `tests/modules/resources/application/logic/test_control_law.py`,
  `tests/modules/resources/application/logic/test_control_law_cuts.py`, `tests/modules/resources/adapters/test_flock_sample_ring.py`,
  plus `uv run ruff check` and `uv run xarch check --strict`. The verify step runs the gate.
- Constants verbatim: `SAMPLE_SECONDS = 15.0`, reserve `max(1024, ram_mb // 10)` (the existing `RESERVE_MIN_MB` /
  `RESERVE_SHARE`, never copied), `FLOOR = 1` (existing, unchanged).
- No background sampler, no thread, no daemon: sampling happens only inside a claim or a release.
- Only the injected `Clock` gives time (never `time.time()` or `datetime.now()`).
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- Tests run real code and fake only the clock; `/proc` and `/sys` are files under the sandbox's host root. No new
  `Fake*` class. `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/` are not edited.
- `read_limits`, the ring codec format, `FlockSlotFiles`, the machine file and the ceilings do not change. In
  `control_law.py` only `_reserve` becomes `reserve` with a docstring; `FlockSampleRing` only gains its port as base class.
- `tests/modules/resources/application/test_claim_slot.py` and `test_release_slot.py` stay green and unchanged.
- Nothing under `tests/scenario/` is edited. No workflow digest changes. `SCHEMA_VERSION` stays 1.
- Temporary files only through the sandbox of `tests/fakes/edges.py` (every path in this plan is under `DATA` or `HOST`).
- Run `uv run xarch where <path>` before creating each new file.
- Size: about 300 lines of code and tests is the target; the card must not exceed 500.
- The final commit message: `feat(resources): the adaptive limit, sampled at the gate and replayed from the ring`.

## Review Focus

Inputs the spec implies but its thirteen tests do not exercise, most likely first; each has a test in the task named:

1. **The ring file itself cannot be opened** (`samples.ring` is a folder, an NFS mount refusing `flock`): the claim
   must still grant, counted in-process, say `locks unavailable: ...` once, and a release must not raise — Task 3,
   `test_a_ring_that_cannot_be_opened_counts_in_this_process_under_the_project_ceiling`.
2. **The ring file removed while steps run** (a user cleans the data folder): the ring starts again at `seq` 1, below
   the remembered `seq`, and the new `start` changes must be reported, not silenced — Task 2,
   `test_a_ring_removed_while_running_reports_the_start_again`.
3. **A ring file of the wrong size** (an older version, a truncated copy): the first sample rewrites it whole and
   it reads undamaged — Task 1, `test_a_ring_of_the_wrong_size_is_rewritten_by_the_first_sample`.
4. **A broken machine file at a release** of a governed process: the release answers as 7.2 and touches no file —
   Task 1, `test_a_broken_machine_file_never_fails_a_release`.
5. **A project ceiling while counting in-process**: `cmd.ceiling` still limits the process —
   Task 3, the same test as line 1 (its claims carry `ceiling=1`; one test keeps the card under 500 lines).

Known and accepted (spec §6.3): a `ring damaged` change dated at a `seq` whose change was already reported is not
reported again; no bookkeeping is added for it. `fixed` mode keeps the 7.2 behaviour exactly, including raising
`SlotLocksUnavailable` when the slots cannot be locked (spec §4.1: the in-process fallback is an `adaptive` row only).

## File structure

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/resources/application/ports/sample_ring.py` (new) | 1 | `SampleRing` Protocol: `read()`, `append(edit)` |
| `unlit/modules/resources/adapters/flock_sample_ring.py` | 1 | `FlockSampleRing(SampleRing)`; behaviour unchanged |
| `unlit/modules/resources/application/services/sampler_service.py` (new) | 1 | `SAMPLE_SECONDS`, `SamplerService.refresh()` |
| `unlit/modules/resources/application/services/governor_service.py` | 1, 2, 3 | the claim and release of every mode |
| `unlit/bootstrap/app.py` | 1 | builds the lazy ring factory and the sampler, passes the `Clock` |
| `unlit/modules/resources/application/logic/control_law.py` | 2 | `_reserve` becomes public `reserve` |
| `tests/modules/resources/application/test_claim_slot_adaptive.py` (new) | 1, 2, 3 | all tests of this card |

`unlit/bootstrap/ports.py` does not change: the ring is built lazily, so no ring object exists at build time to put on
`ResourcesPorts`.

### Facts every task relies on

- Test machine: `sys/devices/system/cpu/online` `0-3` (4 cores), `MemTotal: 16777216 kB` (16384 MB). Reserve
  `max(1024, 16384 // 10) = 1638`; default costs agent 1024, gate 2048 (no run database). Calm for `agent` needs
  `mem_available_mb >= 2662`.
- `wired_app(fakes, governed=True)` builds the real program with data under `DATA / "unlit"`, host root
  `SANDBOX / "host"` (= `HOST`) and config `SANDBOX / "config" / "config.toml"` (= `CONFIG`). The conftest of the folder
  empties the sandbox before every test. `fakes.clock` is a `FakeClock` at `NOW = 2026-01-01T00:00:00Z`;
  `advance(seconds)` accepts negative seconds.
- `FlockSlotFiles` numbers holds 1, 2, 3, ... per instance; a test that holds a slot keeps its controller alive.
- `read_limits`: the first counted sample gives `start` (`None -> 1`) for `agent` then `gate`; four calm samples in a
  row with the class full (running >= limit) in one of them raise by one (`calm`); a sample with memory `some avg10`
  >= 10 cuts both classes to `max(1, min(limit, running) // 2)` (`memory pressure`); a gap above 120 s is a break
  (holds); samples more than 60 s ahead of now do not count; a damaged ring gives `FLOOR` and one `ring damaged` change
  per class whose replayed limit is above `FLOOR`, at the newest counted sample.

---

### Task 1: The sampler writes at most one sample per 15 s, lazily

**Files:**
- Create: `unlit/modules/resources/application/ports/sample_ring.py`
- Create: `unlit/modules/resources/application/services/sampler_service.py`
- Modify: `unlit/modules/resources/adapters/flock_sample_ring.py:1-8` (import and class line)
- Modify: `unlit/modules/resources/application/services/governor_service.py` (whole file)
- Modify: `unlit/bootstrap/app.py:100-106` (imports), `:270` (call), `:328-344` (`_resources`)
- Test: `tests/modules/resources/application/test_claim_slot_adaptive.py` (new)

**Interfaces:**
- Consumes: `FlockSampleRing(path: Path, flocks: FlockFiles, size: int)` with `read() -> bytes` and
  `append(edit: Callable[[bytes], tuple[int, bytes] | None]) -> bool`; `read_ring(data: bytes) -> RingRead`,
  `pack(sample: Sample) -> bytes`, `offset_of(seq: int) -> int`, `RING_RECORDS`, `RECORD` from
  `application/logic/ring_codec.py`; `MachineService.config()/facts()/load()`; `SlotFiles.running(kind, span) -> int`;
  `ceilings(config, facts) -> Ceilings`; `Clock.now() -> datetime`.
- Produces:
  - `SampleRing` (Protocol) in `unlit/modules/resources/application/ports/sample_ring.py`.
  - `SAMPLE_SECONDS: float = 15.0` and `SamplerService(ring: Callable[[], SampleRing], machine: MachineService,
    slots: SlotFiles, clock: Clock)` with `refresh() -> RingRead` (raises only `SlotLocksUnavailable`).
  - `GovernorService(machine: MachineService, slots: SlotFiles, sampler: SamplerService, clock: Clock, governed: bool)`
    with `claim(cmd: ClaimSlot) -> SlotGranted | SlotWithheld`, `release(cmd: ReleaseSlot) -> SlotReleased | SlotUnknown`,
    and the private `_take(cmd: ClaimSlot, limit: int, short: bool, changes: tuple[LimitChanged, ...])`.
  - Test helpers in the test file: `GOVERNOR`, `RING`, `SLOTS`, `AGENT`, `CALM`, `MEMORY_PRESSURE`, `LOW_MEMORY`,
    `adaptive(agents=4)`, `governed(host=CALM, config=adaptive())`, `later(fakes, resources, seconds=SAMPLE_SECONDS)`
    (answers the claim result), `samples()`.

- [ ] **Step 1: Check the placement of the new files**

Run:
```bash
uv run xarch where unlit/modules/resources/application/ports/sample_ring.py
uv run xarch where unlit/modules/resources/application/services/sampler_service.py
uv run xarch where tests/modules/resources/application/test_claim_slot_adaptive.py
```
Expected: `application/ports/`, `application/services/` in module `resources`, and an integration-tier test mirroring
`application/controller.py`.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/resources/application/test_claim_slot_adaptive.py`:

```python
"""Use case: claim a slot in adaptive mode, the limit sampled at the gate and replayed from the ring."""
from collections.abc import Mapping

from tests.fakes.edges import DATA, FakeEdges, fake_edges, wired_app
from tests.modules.resources.application.host_files import BROKEN, HOST, fixed, write_config, write_host
from unlit.modules.resources.application.controller import ResourcesController
from unlit.modules.resources.application.logic.ring_codec import RECORD, RING_RECORDS, read_ring
from unlit.modules.resources.application.services.sampler_service import SAMPLE_SECONDS
from unlit.modules.resources.contract import ClaimSlot, ReleaseSlot, SlotGranted, SlotUnknown, SlotWithheld
from unlit.modules.resources.domain.sample import Sample

GOVERNOR = DATA / "unlit" / "governor"
"""The governor's folder under the data folder of `wired_app()`."""

RING = GOVERNOR / "samples.ring"
"""The machine's sample ring."""

SLOTS = GOVERNOR / "slots"
"""The folder of the slot files."""

AGENT = ClaimSlot("agent")
"""A claim of one `agent` slot with no project ceiling."""

_PSI = "some avg10={} avg60=0.00 avg300=0.00 total=0\nfull avg10=0.00 avg60=0.00 avg300=0.00 total=0\n"


def _meminfo(available_kb: int) -> str:
    """A `/proc/meminfo` of 16 GiB with `available_kb` available and 4 GiB of swap, none in use."""
    return f"MemTotal: 16777216 kB\nMemAvailable: {available_kb} kB\nSwapTotal: 4194304 kB\nSwapFree: 4194304 kB\n"


CALM = {
    "sys/devices/system/cpu/online": "0-3\n",
    "proc/meminfo": _meminfo(8388608),
    "proc/loadavg": "0.50 0.40 0.30 1/200 300\n",
    "proc/pressure/cpu": _PSI.format("0.00"),
    "proc/pressure/memory": _PSI.format("0.00"),
    "proc/pressure/io": _PSI.format("0.00"),
}
"""A calm machine of 4 cores and 16 GiB, 8 GiB available."""

MEMORY_PRESSURE = CALM | {"proc/pressure/memory": _PSI.format("14.50")}
"""The calm machine with the memory PSI `some avg10` at 14.5."""

LOW_MEMORY = CALM | {"proc/meminfo": _meminfo(2048000)}
"""The calm machine with 2000 MB available: above the reserve, below the reserve plus one agent."""


def adaptive(agents: int = 4) -> str:
    """A machine file of `adaptive` mode whose ceilings are `agents` agents and 4 gates."""
    return f'version = 1\n[resources]\nmode = "adaptive"\nagents_max = {agents}\ngates_max = 4\n'


def governed(host: Mapping[str, str] | None = CALM, config: str = adaptive()) -> tuple[FakeEdges, ResourcesController]:
    """Write `host` (none for `None`) and the machine file `config`; new edge fakes and the governed controller."""
    write_host(HOST, host or {})
    write_config(config)
    fakes = fake_edges()
    return fakes, wired_app(fakes, governed=True).resources


def later(fakes: FakeEdges, resources: ResourcesController, seconds: float = SAMPLE_SECONDS):
    """Advance the clock by `seconds` and answer the claim of an `agent` slot, as a waiting step asks again."""
    fakes.clock.advance(seconds)
    return resources.claim(AGENT)


def samples() -> tuple[Sample, ...]:
    """The samples of the ring file, `()` when it does not exist."""
    return read_ring(RING.read_bytes()).samples if RING.exists() else ()


def test_two_samples_are_never_less_than_fifteen_seconds_apart():
    fakes, resources = governed()
    first_hold = resources.claim(AGENT).hold
    later(fakes, resources, 5)
    fakes.clock.advance(5)
    resources.release(ReleaseSlot(first_hold))
    second_hold = later(fakes, resources, 4).hold
    assert len(samples()) == 1
    fakes.clock.advance(1)
    resources.release(ReleaseSlot(second_hold))
    first, second = samples()
    assert second.at - first.at == SAMPLE_SECONDS


def test_fixed_mode_writes_no_sample():
    _, resources = governed(config=fixed(2, 4))
    claims = [resources.claim(AGENT) for _ in range(3)]
    assert claims == [SlotGranted(1), SlotGranted(2), SlotWithheld(2, 2, "limit")]
    assert not RING.exists()


def test_a_ring_of_the_wrong_size_is_rewritten_by_the_first_sample():
    RING.parent.mkdir(parents=True)
    RING.write_bytes(b"\x01" * 100)
    _, resources = governed()
    assert isinstance(resources.claim(AGENT), SlotGranted)
    assert [sample.seq for sample in samples()] == [1]
    assert not read_ring(RING.read_bytes()).damaged
    assert RING.stat().st_size == RING_RECORDS * RECORD.size


def test_a_broken_machine_file_never_fails_a_release():
    _, resources = governed(config=BROKEN)
    assert resources.release(ReleaseSlot(7)) == SlotUnknown(7)
    assert not GOVERNOR.exists()
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/resources/application/test_claim_slot_adaptive.py -q`
Expected: collection ERROR, `ModuleNotFoundError: No module named
'unlit.modules.resources.application.services.sampler_service'`.

- [ ] **Step 4: Create the `SampleRing` port**

Create `unlit/modules/resources/application/ports/sample_ring.py`:

```python
from collections.abc import Callable
from typing import Protocol


class SampleRing(Protocol):
    """The bytes of the machine's sample ring: a file of a fixed size, changed by one process at a time under an
    exclusive lock taken without waiting, read by anyone without a lock."""

    def read(self) -> bytes:
        """The whole ring, read without a lock; `b""` when it is missing. Writes nothing. Raises any other `OSError`."""
        ...

    def append(self, edit: Callable[[bytes], tuple[int, bytes] | None]) -> bool:
        """Take the lock without waiting; `False`, with nothing read, called or written, when another holder has it.
        Holding it: call `edit` once with the whole ring (`b""` for a missing or empty one); an answer
        `(offset, data)` writes `data` at `offset` and then makes the ring its fixed size, cutting or zero-filling its
        end; a `None` answer writes nothing. Returns `True`. The lock is released whatever happens; the `OSError` of a
        file system without locks, and whatever `edit` or the file raise, propagate, and nothing is written when `edit`
        raises."""
        ...
```

- [ ] **Step 5: Make `FlockSampleRing` implement the port**

In `unlit/modules/resources/adapters/flock_sample_ring.py`, change the imports and the class line (lines 1-8) from:

```python
import os
from collections.abc import Callable
from pathlib import Path

from unlit.infra.file_lock import FlockFiles


class FlockSampleRing:
```

to:

```python
import os
from collections.abc import Callable
from pathlib import Path

from unlit.infra.file_lock import FlockFiles
from unlit.modules.resources.application.ports.sample_ring import SampleRing


class FlockSampleRing(SampleRing):
```

Nothing else in the file changes.

- [ ] **Step 6: Create the sampler**

Create `unlit/modules/resources/application/services/sampler_service.py`:

```python
from collections.abc import Callable

from unlit.kernel.time import Clock
from unlit.modules.resources.application.logic.ceilings import ceilings
from unlit.modules.resources.application.logic.ring_codec import RECORD, RING_RECORDS, offset_of, pack, read_ring
from unlit.modules.resources.application.ports.sample_ring import SampleRing
from unlit.modules.resources.application.ports.slot_files import SlotFiles
from unlit.modules.resources.application.services.machine_service import MachineService
from unlit.modules.resources.domain.errors import SlotLocksUnavailable
from unlit.modules.resources.domain.sample import RingRead, Sample

SAMPLE_SECONDS = 15.0
"""A new sample is due when the ring's newest sample is at least this many seconds old, or newer than now."""


class SamplerService:
    def __init__(self, ring: Callable[[], SampleRing], machine: MachineService, slots: SlotFiles, clock: Clock) -> None:
        """Calls `ring` at the first `refresh` that gets that far, never before, and keeps the ring it answers."""
        self._make_ring = ring
        self._ring: SampleRing | None = None
        self._machine = machine
        self._slots = slots
        self._clock = clock

    def refresh(self) -> RingRead:
        """The ring as it reads after this call's sample, if any. A sample is due when the ring's newest decodable
        sample (highest `seq`) is missing, `SAMPLE_SECONDS` or more before the clock's now, or after it; with a readable
        `machine.load()` it is appended under the ring's lock taken without waiting, decided again under that lock:
        `seq` one above the newest (1 for none), `at` the clock's now in Unix seconds, that load, and the slots running
        of each class over its ceiling. A damaged ring then holds only the new sample. The lock held elsewhere or an
        unreadable load write nothing. Raises only `SlotLocksUnavailable` (with the error's text, when the ring cannot
        be created, read or locked or the slots cannot be counted); called only once `machine.config()` succeeded."""
        try:
            ring = self._opened()
            now = self._clock.now().timestamp()
            if _due(read_ring(ring.read()), now):
                self._append(ring, now)
            return read_ring(ring.read())
        except OSError as error:
            raise SlotLocksUnavailable(str(error)) from error

    def _opened(self) -> SampleRing:
        if self._ring is None:
            self._ring = self._make_ring()
        return self._ring

    def _append(self, ring: SampleRing, now: float) -> None:
        load = self._machine.load()
        if not load.readable:
            return
        tops = ceilings(self._machine.config(), self._machine.facts())
        agents = self._slots.running("agent", tops.agent)
        gates = self._slots.running("gate", tops.gate)

        def edit(data: bytes) -> tuple[int, bytes] | None:
            read = read_ring(data)
            if not _due(read, now):
                return None
            seq = read.samples[-1].seq + 1 if read.samples else 1
            record = pack(Sample(seq=seq, at=now, load=load, agents_running=agents, gates_running=gates))
            if not read.damaged:
                return offset_of(seq), record
            whole = bytearray(RING_RECORDS * RECORD.size)
            whole[offset_of(seq) : offset_of(seq) + RECORD.size] = record
            return 0, bytes(whole)

        ring.append(edit)


def _due(read: RingRead, now: float) -> bool:
    if not read.samples:
        return True
    newest = read.samples[-1].at
    return now - newest >= SAMPLE_SECONDS or newest > now
```

`RingRead.samples` is in ascending `seq` order, so `samples[-1]` is the highest-`seq` decodable sample, whether it
counts for the law or not, and also in a damaged ring.

- [ ] **Step 7: Give the governor the sampler and the clock**

Replace the whole of `unlit/modules/resources/application/services/governor_service.py` with:

```python
import contextlib

from unlit.kernel.time import Clock
from unlit.modules.resources.application.logic.ceilings import ceilings
from unlit.modules.resources.application.ports.slot_files import SlotFiles
from unlit.modules.resources.application.services.machine_service import MachineService
from unlit.modules.resources.application.services.sampler_service import SamplerService
from unlit.modules.resources.contract import ClaimSlot, LimitChanged, ReleaseSlot, SlotGranted, SlotReleased, SlotUnknown, SlotWithheld
from unlit.modules.resources.domain.errors import MachineConfigError, SlotLocksUnavailable

NO_SLOT = 0
"""The hold of a claim granted while the governor is off: no slot was taken."""

UNCOUNTED = -1
"""The `running` of a claim withheld because another claim of the class holds its gate lock."""


class GovernorService:
    def __init__(self, machine: MachineService, slots: SlotFiles, sampler: SamplerService, clock: Clock, governed: bool) -> None:
        self._machine = machine
        self._slots = slots
        self._sampler = sampler
        self._clock = clock
        self._governed = governed

    def claim(self, cmd: ClaimSlot) -> SlotGranted | SlotWithheld:
        """`SlotGranted(0)` when the governor is off, reading and locking nothing. Otherwise the limit is the class's
        ceiling under `machine.config()` on `machine.facts()`, and in `adaptive` mode the machine is first sampled
        (`SamplerService.refresh`). A slot is kept when the slots held machine-wide in the class are fewer than the
        limit and this process holds fewer than `cmd.ceiling` of them (any number when it is `None`):
        `SlotGranted(hold)`. Else `SlotWithheld(limit, running, reason)` with `reason` `"busy"` and `running` -1 when
        another claim holds the class's gate lock, `"limit"` when the class is at its limit, `"project ceiling"` when
        only the project ceiling forbids it. Raises the `MachineConfigError` of `machine.config()` before any file is
        touched, and `SlotLocksUnavailable` when the slots or the ring cannot be locked."""
        if not self._governed:
            return SlotGranted(NO_SLOT)
        config = self._machine.config()
        limit = ceilings(config, self._machine.facts()).of(cmd.kind)
        if config.mode == "adaptive":
            self._sampler.refresh()
        return self._take(cmd, limit, False, ())

    def release(self, cmd: ReleaseSlot) -> SlotReleased | SlotUnknown:
        """`SlotReleased()` when the slot of `cmd.hold` is given up, and `SlotUnknown(cmd.hold)`, changing nothing, for
        a hold this process did not give or has already released. In `adaptive` mode the machine is then sampled as
        `SamplerService.refresh` does; a broken machine file, `fixed` mode or a lock that cannot be taken skip it, and
        sampling never changes the answer or raises."""
        released = self._slots.release(cmd.hold)
        self._sample_quietly()
        return SlotReleased() if released else SlotUnknown(cmd.hold)

    def _take(self, cmd: ClaimSlot, limit: int, short: bool, changes: tuple[LimitChanged, ...]) -> SlotGranted | SlotWithheld:
        ceiling = cmd.ceiling

        def decide(running: int) -> bool:
            return running < limit and not (short and running >= 1) and (ceiling is None or self._slots.held(cmd.kind) < ceiling)

        hold, running = self._slots.claim(cmd.kind, limit, decide)
        if hold is not None:
            return SlotGranted(hold, changes)
        if running is None:
            return SlotWithheld(limit, UNCOUNTED, "busy", changes)
        reason = "limit" if running >= limit else "memory" if short and running >= 1 else "project ceiling"
        return SlotWithheld(limit, running, reason, changes)

    def _sample_quietly(self) -> None:
        if not self._governed:
            return
        with contextlib.suppress(MachineConfigError, SlotLocksUnavailable):
            if self._machine.config().mode == "adaptive":
                self._sampler.refresh()
```

`short` is `False` in this task; Task 2 computes it. The 7.2 behaviour of `fixed` mode is unchanged: same limit, same
`decide`, same reasons, `SlotLocksUnavailable` of the slots still raised.

- [ ] **Step 8: Wire the ring factory, the sampler and the clock**

In `unlit/bootstrap/app.py`:

(a) Below the line `from unlit.modules.resources.adapters.flock_slot_files import FlockSlotFiles` (line 100) add,
in import order:

```python
from unlit.modules.resources.adapters.flock_sample_ring import FlockSampleRing
```

(it sorts before `flock_slot_files`, so put it on the line above it), and below
`from unlit.modules.resources.application.controller import ResourcesController` add:

```python
from unlit.modules.resources.application.logic.ring_codec import RECORD, RING_RECORDS
```

and below `from unlit.modules.resources.application.services.machine_service import MachineService` add:

```python
from unlit.modules.resources.application.services.sampler_service import SamplerService
```

(`partial` is already imported from `functools` at line 3.)

(b) Line 270, change:

```python
    resources_ports, resources = _resources(settings=settings, files=files, runstore=runstore)
```

to:

```python
    resources_ports, resources = _resources(settings=settings, files=files, runstore=runstore, clock=clock)
```

(c) Replace `_resources` (lines 328-344) with:

```python
def _resources(
    *, settings: Settings, files: LocalFiles, runstore: RunstoreController, clock: Clock
) -> tuple[ResourcesPorts, ResourcesController]:
    ports = ResourcesPorts(
        reader=FolderHostReader(files, settings.host_root),
        machine_file=TomlMachineFile(files, settings.config_dir),
        step_costs=RunstoreStepCosts(runstore),
        slots=FlockSlotFiles(settings.data_dir / "governor" / "slots", FlockFiles()),
    )

    machine_service = MachineService(
        ports.reader, ports.machine_file, settings.resources, str(settings.temp_dir), ports.step_costs
    )
    ring = partial(FlockSampleRing, settings.data_dir / "governor" / "samples.ring", FlockFiles(), RING_RECORDS * RECORD.size)
    sampler = SamplerService(ring, machine_service, ports.slots, clock)
    governor_service = GovernorService(machine_service, ports.slots, sampler, clock, governed=settings.resources)

    return ports, ResourcesController(machine_service, governor_service)
```

`partial` builds nothing: the ring file and its folder are created at the first `refresh` only, which runs only in
`adaptive` mode after `machine.config()` succeeded.

- [ ] **Step 9: Run the tests to verify they pass**

Run:
```bash
timeout 300 uv run pytest tests/modules/resources/application/test_claim_slot_adaptive.py tests/modules/resources/application/test_claim_slot.py tests/modules/resources/application/test_release_slot.py tests/modules/resources/adapters/test_flock_sample_ring.py -q
```
Expected: all PASS (4 new tests; the 7.2 tests and the ring adapter tests unchanged).

- [ ] **Step 10: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: no finding. If `ruff` asks to reorder imports in `app.py`, apply `uv run ruff check --fix unlit/bootstrap/app.py`.

- [ ] **Step 11: Commit**

```bash
git add unlit/modules/resources/application/ports/sample_ring.py unlit/modules/resources/adapters/flock_sample_ring.py \
  unlit/modules/resources/application/services/sampler_service.py unlit/modules/resources/application/services/governor_service.py \
  unlit/bootstrap/app.py tests/modules/resources/application/test_claim_slot_adaptive.py
git commit -m "feat(resources): sample the machine at the gate, at most once per 15 s"
```

---

### Task 2: The adaptive limit, the admission check and the changes

**Files:**
- Modify: `unlit/modules/resources/application/logic/control_law.py:94-95` (`_reserve` -> `reserve`) and its two uses
  (in `is_calm` and `high_reason`)
- Modify: `unlit/modules/resources/application/services/governor_service.py` (whole file)
- Test: `tests/modules/resources/application/test_claim_slot_adaptive.py` (imports, helpers, nine tests)

**Interfaces:**
- Consumes: Task 1's `SamplerService.refresh() -> RingRead`, `GovernorService._take(...)`, the test helpers of Task 1;
  `read_limits(ring: RingRead, *, now: float, ceilings: Ceilings, facts: HostFacts, costs: Costs) -> Reading`;
  `Reading.of(kind)`, `Reading.changes: tuple[LimitChange, ...]`, `Reading.newest: Sample | None`;
  `MachineService.costs() -> Costs`, `MachineService.load() -> HostLoad`.
- Produces: `reserve(facts: HostFacts) -> int` in `control_law.py`; `GovernorService` keeps the Task 1 constructor and
  gains the private state `_reported: int`, `_told: set[str]`, `_lock: threading.Lock` and the private methods
  `_adaptive(cmd, tops, facts)`, `_news(ring, reading, facts, tops, costs)`, `_once(key, reason, kind,
  facts, tops, costs)`; module functions `_short(newest, kind, facts, costs) -> bool`, `_event(change, facts, tops,
  costs) -> LimitChanged`, `_base(kind, facts, tops, costs) -> dict[str, object]`. Test helpers `STARTS`,
  `held_and_asking(fakes, resources, times)`, `cut_to_one(fakes, resources)`, `brief(result)`, `told(results)`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/resources/application/test_claim_slot_adaptive.py` replace the import block (from
`from collections.abc import Mapping` to `from unlit.modules.resources.domain.sample import Sample`) with:

```python
from collections.abc import Mapping

from tests.fakes.edges import DATA, NOW, FakeEdges, fake_edges, wired_app
from tests.modules.resources.application.host_files import BROKEN, HOST, fixed, write_config, write_host
from unlit.modules.resources.application.controller import ResourcesController
from unlit.modules.resources.application.logic.ring_codec import RECORD, RING_RECORDS, offset_of, read_ring
from unlit.modules.resources.application.services.sampler_service import SAMPLE_SECONDS
from unlit.modules.resources.contract import ClaimSlot, LimitChanged, ReleaseSlot, SlotGranted, SlotReleased, SlotUnknown, SlotWithheld
from unlit.modules.resources.domain.sample import Sample
```

Below the helper `samples()` add:

```python
STARTS = [("agent", None, 1, "start"), ("gate", None, 1, "start")]
"""The changes of a first counted sample, as `brief` lists them."""


def held_and_asking(fakes: FakeEdges, resources: ResourcesController, times: int) -> list:
    """One `agent` step holds from now and a second claims now and `times` more times, each `SAMPLE_SECONDS` later:
    with `times` 3 it is granted at the fourth sample, so two steps hold (holds 1 and 2) at limit 2."""
    return [resources.claim(AGENT), resources.claim(AGENT), *(later(fakes, resources) for _ in range(times))]


def cut_to_one(fakes: FakeEdges, resources: ResourcesController) -> list:
    """Every result of `held_and_asking(fakes, resources, 3)` and of one more claim under memory pressure, at limit 1."""
    results = held_and_asking(fakes, resources, 3)
    write_host(HOST, MEMORY_PRESSURE)
    return [*results, later(fakes, resources)]


def brief(result) -> list[tuple[str, int | None, int, str]]:
    """Each change of the claim result `result` as `(kind, old, new, reason)`."""
    return [(change.kind, change.old, change.new, change.reason) for change in result.changes]


def told(results: list) -> list[tuple[str, object, str]]:
    """Every change of the claim results `results`, in order, as `(kind, inputs["seq"], reason)`."""
    return [(change.kind, change.inputs["seq"], change.reason) for result in results for change in result.changes]
```

At the end of the file add:

```python
def test_the_first_step_of_a_class_starts_at_once_and_the_second_waits():
    _, resources = governed()
    first, second = resources.claim(AGENT), resources.claim(AGENT)
    assert first == SlotGranted(1, first.changes)
    assert brief(first) == STARTS
    assert second == SlotWithheld(1, 1, "limit")


def test_a_calm_minute_with_the_class_full_lets_the_second_step_start():
    fakes, resources = governed()
    results = held_and_asking(fakes, resources, 3)
    assert results[1:4] == [SlotWithheld(1, 1, "limit")] * 3
    assert results[4] == SlotGranted(2, results[4].changes)
    assert brief(results[4]) == [("agent", 1, 2, "calm")]


def test_memory_pressure_halves_the_limit_and_names_the_reason():
    fakes, resources = governed()
    withheld = cut_to_one(fakes, resources)[-1]
    assert withheld == SlotWithheld(1, 2, "limit", withheld.changes)
    assert brief(withheld) == [("agent", 2, 1, "memory pressure")]
    inputs = withheld.changes[0].inputs
    assert (inputs["seq"], inputs["mem_some10"], inputs["running"]) == (5, 14.5, {"agent": 2, "gate": 0})
    assert (inputs["ceiling"], inputs["cost_mb"], inputs["cores"]) == (4, 1024, 4)


def test_a_running_step_is_never_asked_to_stop():
    fakes, resources = governed()
    cut_to_one(fakes, resources)
    assert resources.claim(AGENT) == SlotWithheld(1, 2, "limit")
    assert later(fakes, resources) == SlotWithheld(1, 2, "limit")
    assert [resources.release(ReleaseSlot(hold)) for hold in (1, 2)] == [SlotReleased(), SlotReleased()]


def test_a_ring_gone_stale_holds_until_the_claim_samples():
    fakes, resources = governed()
    held_and_asking(fakes, resources, 2)
    assert later(fakes, resources, 300) == SlotWithheld(1, 1, "limit")
    assert samples()[-1].at == NOW.timestamp() + 330


def test_a_clock_set_back_keeps_sampling_and_does_not_raise():
    fakes, resources = governed()
    held_and_asking(fakes, resources, 2)
    first, second = later(fakes, resources, -3600), later(fakes, resources)
    assert first == SlotWithheld(1, 1, "limit", first.changes)
    assert brief(first) == STARTS
    assert [change.inputs["seq"] for change in first.changes] == [4, 4]
    assert second == SlotWithheld(1, 1, "limit")
    assert [sample.seq for sample in samples()] == [1, 2, 3, 4, 5]


def test_a_damaged_ring_falls_to_the_floor_and_heals():
    fakes, resources = governed()
    held_and_asking(fakes, resources, 3)
    assert later(fakes, resources) == SlotWithheld(2, 2, "limit")
    with RING.open("r+b") as ring:
        ring.seek(offset_of(2))
        ring.write(b"\xff" * RECORD.size)
    dropped = resources.claim(AGENT)
    assert dropped == SlotWithheld(1, 2, "limit", dropped.changes)
    assert brief(dropped) == [("agent", 2, 1, "ring damaged")]
    assert [sample.seq for sample in samples()] == [1, 3, 4, 5]
    assert brief(later(fakes, resources)) == STARTS
    assert [sample.seq for sample in samples()] == [6]
    assert not read_ring(RING.read_bytes()).damaged


def test_low_memory_withholds_a_second_step_at_any_limit():
    fakes, resources = governed()
    held_and_asking(fakes, resources, 3)
    assert resources.release(ReleaseSlot(1)) == SlotReleased()
    write_host(HOST, LOW_MEMORY)
    assert later(fakes, resources) == SlotWithheld(2, 1, "memory")


def test_a_machine_with_no_proc_runs_at_the_ceiling():
    _, resources = governed(host=None, config=adaptive(agents=3))
    results = [resources.claim(AGENT) for _ in range(4)]
    no_load = LimitChanged("agent", None, 3, "no load reading", {"cores": 4, "ceiling": 3, "cost_mb": 1024})
    assert results == [SlotGranted(1, (no_load,)), SlotGranted(2), SlotGranted(3), SlotWithheld(3, 3, "limit")]
    assert samples() == ()


def test_every_change_is_reported_once():
    fakes, resources = governed()
    expected = [("agent", 1, "start"), ("gate", 1, "start"), ("agent", 4, "calm"), ("agent", 5, "memory pressure")]
    assert told(cut_to_one(fakes, resources)) == expected
    assert told([wired_app(fakes, governed=True).resources.claim(AGENT)]) == expected


def test_a_ring_removed_while_running_reports_the_start_again():
    fakes, resources = governed()
    held_and_asking(fakes, resources, 3)
    RING.unlink()
    restarted = later(fakes, resources)
    assert restarted == SlotWithheld(1, 2, "limit", restarted.changes)
    assert brief(restarted) == STARTS
    assert [sample.seq for sample in samples()] == [1]
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/resources/application/test_claim_slot_adaptive.py -q`
Expected: the Task 1 tests PASS; the new ones FAIL. First failure,
`test_the_first_step_of_a_class_starts_at_once_and_the_second_waits`: `brief(first)` is `[]` (no change reported
yet), and once that is fixed the second claim is `SlotGranted(hold=2)` instead of `SlotWithheld(1, 1, "limit")` (no
adaptive limit yet: 7.2 grants up to the ceiling).

- [ ] **Step 3: Make the reserve public**

In `unlit/modules/resources/application/logic/control_law.py` replace:

```python
def _reserve(facts: HostFacts) -> int:
    return max(RESERVE_MIN_MB, facts.ram_mb // RESERVE_SHARE)
```

with:

```python
def reserve(facts: HostFacts) -> int:
    """The memory in MiB kept free beside the cost of one more step on the machine `facts`:
    `max(RESERVE_MIN_MB, facts.ram_mb // RESERVE_SHARE)`."""
    return max(RESERVE_MIN_MB, facts.ram_mb // RESERVE_SHARE)
```

and change its two calls: in `is_calm`, `load.mem_available_mb >= _reserve(facts) + costs.of(kind)` becomes
`load.mem_available_mb >= reserve(facts) + costs.of(kind)`; in `high_reason`, `load.mem_available_mb < _reserve(facts)`
becomes `load.mem_available_mb < reserve(facts)`. Run `grep -n "_reserve" unlit tests -r`: expected no output.

- [ ] **Step 4: Run the law's tests to verify nothing changed**

Run: `timeout 300 uv run pytest tests/modules/resources/application/logic/test_control_law.py tests/modules/resources/application/logic/test_control_law_cuts.py -q`
Expected: all PASS.

- [ ] **Step 5: Write the adaptive claim**

Replace the whole of `unlit/modules/resources/application/services/governor_service.py` with:

```python
import contextlib
import threading
from dataclasses import asdict

from unlit.kernel.time import Clock
from unlit.modules.resources.application.logic.ceilings import ceilings
from unlit.modules.resources.application.logic.control_law import read_limits, reserve
from unlit.modules.resources.application.ports.slot_files import SlotFiles
from unlit.modules.resources.application.services.machine_service import MachineService
from unlit.modules.resources.application.services.sampler_service import SamplerService
from unlit.modules.resources.contract import ClaimSlot, LimitChanged, ReleaseSlot, SlotGranted, SlotReleased, SlotUnknown, SlotWithheld
from unlit.modules.resources.domain.errors import MachineConfigError, SlotLocksUnavailable
from unlit.modules.resources.domain.host import HostFacts
from unlit.modules.resources.domain.limits import Ceilings, Costs, LimitChange, Reading, SlotKind
from unlit.modules.resources.domain.sample import RingRead, Sample

NO_SLOT = 0
"""The hold of a claim granted while the governor is off: no slot was taken."""

UNCOUNTED = -1
"""The `running` of a claim withheld because another claim of the class holds its gate lock."""


class GovernorService:
    def __init__(self, machine: MachineService, slots: SlotFiles, sampler: SamplerService, clock: Clock, governed: bool) -> None:
        self._machine = machine
        self._slots = slots
        self._sampler = sampler
        self._clock = clock
        self._governed = governed
        self._lock = threading.Lock()
        self._reported = 0
        self._told: set[str] = set()

    def claim(self, cmd: ClaimSlot) -> SlotGranted | SlotWithheld:
        """`SlotGranted(0)` when the governor is off, reading and locking nothing. Otherwise raises the
        `MachineConfigError` of `machine.config()` before any file is touched. The limit is the class's ceiling in
        `fixed` mode; in `adaptive` mode the machine is first sampled (`SamplerService.refresh`) and the limit is
        `read_limits` of the ring at the clock's now, or the ceiling when no sample counts and the load cannot be read.
        A slot is kept when, under the class's gate lock, fewer slots than the limit are held machine-wide, the
        admission check passes (none held, or the newest counted sample's available memory unknown or at least
        `reserve(facts)` plus the class's cost) and this process holds fewer than `cmd.ceiling` (any number for `None`):
        `SlotGranted(hold)`. Else `SlotWithheld(limit, running, reason)`, the reason the first that holds of `"busy"`
        (the gate lock held elsewhere; `running` -1), `"limit"`, `"memory"`, `"project ceiling"`. A limit below the
        steps running withholds new claims only. In `adaptive` mode `changes` hold, in the ring's order, each change of
        the replay with a `seq` above the highest this service reported (from the start again when the ring's highest
        `seq` is below it), then, once per service, a `"no load reading"` change to the ceiling; `fixed` gives none.
        Raises `SlotLocksUnavailable` when the slots or the ring cannot be locked."""
        if not self._governed:
            return SlotGranted(NO_SLOT)
        config = self._machine.config()
        facts = self._machine.facts()
        tops = ceilings(config, facts)
        if config.mode == "fixed":
            return self._take(cmd, tops.of(cmd.kind), False, ())
        return self._adaptive(cmd, tops, facts)

    def release(self, cmd: ReleaseSlot) -> SlotReleased | SlotUnknown:
        """`SlotReleased()` when the slot of `cmd.hold` is given up, and `SlotUnknown(cmd.hold)`, changing nothing, for
        a hold this process did not give or has already released. In `adaptive` mode the machine is then sampled as
        `SamplerService.refresh` does; a broken machine file, `fixed` mode or a lock that cannot be taken skip it, and
        sampling never changes the answer or raises."""
        released = self._slots.release(cmd.hold)
        self._sample_quietly()
        return SlotReleased() if released else SlotUnknown(cmd.hold)

    def _adaptive(self, cmd: ClaimSlot, tops: Ceilings, facts: HostFacts) -> SlotGranted | SlotWithheld:
        costs = self._machine.costs()
        ring = self._sampler.refresh()
        reading = read_limits(ring, now=self._clock.now().timestamp(), ceilings=tops, facts=facts, costs=costs)
        changes = self._news(ring, reading, facts, tops, costs)
        limit = reading.of(cmd.kind)
        if reading.newest is None and not self._machine.load().readable:
            limit = tops.of(cmd.kind)
            changes += self._once("no load reading", "no load reading", cmd.kind, facts, tops, costs)
        return self._take(cmd, limit, _short(reading.newest, cmd.kind, facts, costs), changes)

    def _take(self, cmd: ClaimSlot, limit: int, short: bool, changes: tuple[LimitChanged, ...]) -> SlotGranted | SlotWithheld:
        ceiling = cmd.ceiling

        def decide(running: int) -> bool:
            return running < limit and not (short and running >= 1) and (ceiling is None or self._slots.held(cmd.kind) < ceiling)

        hold, running = self._slots.claim(cmd.kind, limit, decide)
        if hold is not None:
            return SlotGranted(hold, changes)
        if running is None:
            return SlotWithheld(limit, UNCOUNTED, "busy", changes)
        reason = "limit" if running >= limit else "memory" if short and running >= 1 else "project ceiling"
        return SlotWithheld(limit, running, reason, changes)

    def _news(self, ring: RingRead, reading: Reading, facts: HostFacts, tops: Ceilings, costs: Costs) -> tuple[LimitChanged, ...]:
        top = ring.samples[-1].seq if ring.samples else 0
        with self._lock:
            if top < self._reported:
                self._reported = 0
            fresh = [change for change in reading.changes if change.seq > self._reported]
            self._reported = max([self._reported, *(change.seq for change in fresh)])
        return tuple(_event(change, facts, tops, costs) for change in fresh)

    def _once(self, key: str, reason: str, kind: SlotKind, facts: HostFacts, tops: Ceilings, costs: Costs) -> tuple[LimitChanged, ...]:
        with self._lock:
            if key in self._told:
                return ()
            self._told.add(key)
        return (LimitChanged(kind, None, tops.of(kind), reason, _base(kind, facts, tops, costs)),)

    def _sample_quietly(self) -> None:
        if not self._governed:
            return
        with contextlib.suppress(MachineConfigError, SlotLocksUnavailable):
            if self._machine.config().mode == "adaptive":
                self._sampler.refresh()


def _short(newest: Sample | None, kind: SlotKind, facts: HostFacts, costs: Costs) -> bool:
    if newest is None or newest.load.mem_available_mb is None:
        return False
    return newest.load.mem_available_mb < reserve(facts) + costs.of(kind)


def _event(change: LimitChange, facts: HostFacts, tops: Ceilings, costs: Costs) -> LimitChanged:
    sample = change.sample
    running = {"agent": sample.agents_running, "gate": sample.gates_running}
    inputs = {"seq": sample.seq, **asdict(sample.load), "running": running, **_base(change.kind, facts, tops, costs)}
    return LimitChanged(change.kind, change.old, change.new, change.reason, inputs)


def _base(kind: SlotKind, facts: HostFacts, tops: Ceilings, costs: Costs) -> dict[str, object]:
    return {"cores": facts.cores, "ceiling": tops.of(kind), "cost_mb": costs.of(kind)}
```

Notes for the implementer:
- `asdict(sample.load)` gives exactly `load1`, `cpu_some10`, `mem_some10`, `mem_some60`, `mem_full10`, `io_some10`,
  `mem_available_mb`, `swap_used_mb`, each `None` when missing (spec §4.3 `inputs`).
- `ring.samples[-1].seq` is the ring's highest decodable `seq`; below the remembered one (the ring was removed or
  emptied) the service reports from the start again. A new `GovernorService` starts at 0, so it reports every change
  the ring holds at its first claim.
- "No load reading" is decided as the spec words it: no counted sample, and `machine.load()` not readable. A ring with
  counted samples from another process is replayed as usual even when this process reads no load.

- [ ] **Step 6: Run the tests to verify they pass**

Run:
```bash
timeout 300 uv run pytest tests/modules/resources/application/test_claim_slot_adaptive.py tests/modules/resources/application/test_claim_slot.py tests/modules/resources/application/test_release_slot.py tests/modules/resources/application/logic/test_control_law.py tests/modules/resources/application/logic/test_control_law_cuts.py -q
```
Expected: all PASS.

- [ ] **Step 7: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: no finding.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/resources/application/logic/control_law.py unlit/modules/resources/application/services/governor_service.py \
  tests/modules/resources/application/test_claim_slot_adaptive.py
git commit -m "feat(resources): replay the ring for the adaptive limit and report each change once"
```

---

### Task 3: Locks unavailable: count in this process and say so once

**Files:**
- Modify: `unlit/modules/resources/application/services/governor_service.py` (constants, `__init__`, `claim`
  docstring, `release`, `_adaptive`, new `_in_process`)
- Test: `tests/modules/resources/application/test_claim_slot_adaptive.py` (two tests at the end)

**Interfaces:**
- Consumes: Task 2's `GovernorService` (`_adaptive`, `_take`, `_once`, `_news`, `_lock`), the test helpers
  `governed`, `samples`, `brief`, `AGENT`, `SLOTS`, `RING`.
- Produces: `FIRST_LOCAL_HOLD = -2` in `governor_service.py`; in-process holds `-2, -3, -4, ...` (never `NO_SLOT`, never
  `UNCOUNTED`, never a positive `SlotFiles` hold); private `_in_process(cmd: ClaimSlot, top: int, changes:
  tuple[LimitChanged, ...]) -> SlotGranted | SlotWithheld`, state `_local: dict[int, SlotKind]`, `_next_local: int`.

- [ ] **Step 1: Write the failing tests**

At the end of `tests/modules/resources/application/test_claim_slot_adaptive.py` add:

```python
def test_a_folder_that_cannot_be_locked_counts_in_this_process_and_says_so_once():
    SLOTS.parent.mkdir(parents=True)
    SLOTS.write_text("", encoding="utf-8")
    _, resources = governed()
    results = [resources.claim(AGENT) for _ in range(5)]
    first = results[0]
    assert first == SlotGranted(-2, first.changes)
    assert [(change.kind, change.old, change.new) for change in first.changes] == [("agent", None, 4)]
    assert first.changes[0].reason.startswith("locks unavailable: ")
    assert results[1:] == [SlotGranted(-3), SlotGranted(-4), SlotGranted(-5), SlotWithheld(4, 4, "limit")]
    assert resources.release(ReleaseSlot(-2)) == SlotReleased()
    assert resources.release(ReleaseSlot(-2)) == SlotUnknown(-2)
    assert resources.claim(AGENT) == SlotGranted(-6)
    assert samples() == ()


def test_a_ring_that_cannot_be_opened_counts_in_this_process_under_the_project_ceiling():
    RING.mkdir(parents=True)
    _, resources = governed()
    granted = resources.claim(ClaimSlot("agent", ceiling=1))
    assert granted == SlotGranted(-2, granted.changes)
    assert [change.reason.startswith("locks unavailable: ") for change in granted.changes] == [True]
    assert resources.claim(ClaimSlot("agent", ceiling=1)) == SlotWithheld(4, 1, "project ceiling")
    assert resources.release(ReleaseSlot(-2)) == SlotReleased()
```

`SLOTS` as a regular file makes `SlotFiles.running` and `SlotFiles.claim` raise `SlotLocksUnavailable`
(`NotADirectoryError` / `FileExistsError` under `slots/`); `RING` as a folder makes `FlockSampleRing(...)` raise
`IsADirectoryError` when the sampler first opens it.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/resources/application/test_claim_slot_adaptive.py -q`
Expected: the Task 1 and 2 tests PASS; the two new tests FAIL with
`unlit.modules.resources.domain.errors.SlotLocksUnavailable` raised out of `resources.claim`.

- [ ] **Step 3: Decide in this process when a lock cannot be taken**

In `unlit/modules/resources/application/services/governor_service.py`:

(a) Below the `UNCOUNTED` constant add:

```python
FIRST_LOCAL_HOLD = -2
"""The hold of the first claim this service decides inside the process because a lock cannot be taken; each later
such hold is one lower."""
```

(b) At the end of `__init__` add:

```python
        self._local: dict[int, SlotKind] = {}
        self._next_local = FIRST_LOCAL_HOLD
```

(c) In the `claim` docstring replace its last line,
`        Raises \`SlotLocksUnavailable\` when the slots or the ring cannot be locked."""`, with:

```python
        When a lock of the slots or the ring cannot be taken in `adaptive` mode the claim is decided in this process,
        raising nothing: granted with a negative hold while this service's in-process holds of the class are fewer than
        its ceiling and than `cmd.ceiling`, else `SlotWithheld(ceiling, in-process holds, "limit" | "project ceiling")`;
        the first such claim of this service carries one `"locks unavailable: <error>"` change to the ceiling. In
        `fixed` mode `SlotLocksUnavailable` is raised when the slots cannot be locked."""
```

(d) Replace `release` with:

```python
    def release(self, cmd: ReleaseSlot) -> SlotReleased | SlotUnknown:
        """`SlotReleased()` when the slot of `cmd.hold`, or the in-process hold `cmd.hold`, is given up, and
        `SlotUnknown(cmd.hold)`, changing nothing, for a hold this service did not give or has already released. In
        `adaptive` mode the machine is then sampled as `SamplerService.refresh` does; a broken machine file, `fixed`
        mode or a lock that cannot be taken skip it, and sampling never changes the answer or raises."""
        with self._lock:
            local = self._local.pop(cmd.hold, None) is not None
        released = local or self._slots.release(cmd.hold)
        self._sample_quietly()
        return SlotReleased() if released else SlotUnknown(cmd.hold)
```

(e) Replace `_adaptive` with:

```python
    def _adaptive(self, cmd: ClaimSlot, tops: Ceilings, facts: HostFacts) -> SlotGranted | SlotWithheld:
        costs = self._machine.costs()
        changes: tuple[LimitChanged, ...] = ()
        try:
            ring = self._sampler.refresh()
            reading = read_limits(ring, now=self._clock.now().timestamp(), ceilings=tops, facts=facts, costs=costs)
            changes = self._news(ring, reading, facts, tops, costs)
            limit = reading.of(cmd.kind)
            if reading.newest is None and not self._machine.load().readable:
                limit = tops.of(cmd.kind)
                changes += self._once("no load reading", "no load reading", cmd.kind, facts, tops, costs)
            return self._take(cmd, limit, _short(reading.newest, cmd.kind, facts, costs), changes)
        except SlotLocksUnavailable as error:
            reason = f"locks unavailable: {error.text}"
            changes += self._once("locks unavailable", reason, cmd.kind, facts, tops, costs)
            return self._in_process(cmd, tops.of(cmd.kind), changes)
```

(f) Below `_take` add:

```python
    def _in_process(self, cmd: ClaimSlot, top: int, changes: tuple[LimitChanged, ...]) -> SlotGranted | SlotWithheld:
        with self._lock:
            count = sum(1 for kind in self._local.values() if kind == cmd.kind)
            if count < top and (cmd.ceiling is None or count < cmd.ceiling):
                hold = self._next_local
                self._next_local -= 1
                self._local[hold] = cmd.kind
                return SlotGranted(hold, changes)
        return SlotWithheld(top, count, "limit" if count >= top else "project ceiling", changes)
```

`SlotFiles.release` of a negative hold answers `False` (it never gave one), so a released in-process hold answers
`SlotUnknown` the second time. No sample is written on this path: `refresh` raised before appending, or the claim
failed after it.

- [ ] **Step 4: Run the tests to verify they pass**

Run:
```bash
timeout 300 uv run pytest tests/modules/resources/application/test_claim_slot_adaptive.py tests/modules/resources/application/test_claim_slot.py tests/modules/resources/application/test_release_slot.py -q
```
Expected: all PASS (17 tests in the new file; the 7.2 tests unchanged).

- [ ] **Step 5: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: no finding.

- [ ] **Step 6: Count the card's lines**

Run: `git diff --stat HEAD~2 -- unlit tests` (with Tasks 1 and 2 committed) plus the working tree; expected below 500
changed lines; the plan's code is likely 540-600 counting insertions and deletions, so expect to trim. Trim, in this
order, never a test and never a contract sentence of `claim`, `release` or `refresh`: the long `_event`/`_base`/
`_short` shape (inline `_base` into its two callers only if it saves lines), the test helper docstrings to one line,
blank lines inside the test file's helper block. Report the final count in the commit body.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/resources/application/services/governor_service.py tests/modules/resources/application/test_claim_slot_adaptive.py
git commit -m "feat(resources): the adaptive limit, sampled at the gate and replayed from the ring"
```

---

## Self-review (against the spec)

**Spec coverage.**
- §0 step limit: first line of the plan, Global Constraints, every run step names files only.
- §1 / §4.1 modes: off (unchanged, 7.2 tests), broken file (7.2 tests, Task 1 release test), `fixed` (Task 1
  `test_fixed_mode_writes_no_sample`), `adaptive` with load (Task 2 tests 1-8, 10), no load (Task 2 test 9), locks
  unavailable (Task 3 test 12). No file at build: `partial` in Task 1 Step 8; the 7.2 folder tests stay green.
- §4.2 `refresh`: due rule with highest-`seq` sample and "after now" (Task 1 Step 6; tests 6, 11), append under the lock
  re-deciding (edit re-reads), `seq`/`at`/load/running (Step 6), heal of a damaged ring (`whole` at offset 0; tests 7 and
  the wrong-size test), no load nothing appended (test 9), `OSError` and `SlotLocksUnavailable` as
  `SlotLocksUnavailable` (Step 6; Task 3 tests), clock only (Step 6), `SAMPLE_SECONDS` public with docstring.
- §4.3 claim order and precedence busy/limit/memory/project ceiling (`_take`; tests 1, 3, 8; busy from 7.2's `fixed`
  test path through the same `_take`), no counted sample skips admission (`_short`), no load reading once (test 9),
  locks unavailable in-process with distinct holds (Task 3), changes by `seq` with reset (tests 7, 10, ring removed),
  `inputs` (test 3, test 9).
- §4.4 release: in-process (test 12), slots as 7.2, sampling at release never raises (test 11, broken-file test, test 12).
- §4.5 running steps never stopped: test 4.
- §4.6 `reserve` public, formula not copied: Task 2 Step 3.
- §4.7 `SampleRing` port, `FlockSampleRing(SampleRing)`, lazy factory, clock passed: Task 1 Steps 4, 5, 8.
- §4.8 docstrings: `refresh` (Task 1), `claim`/`release` (Tasks 2 and 3).
- §5: all thirteen named tests are in the file (Task 1: 11, 13; Task 2: 1-10; Task 3: 12), integration tier over
  `wired_app(fakes, governed=True)`, only the clock faked, no sleeping, no new `Fake*`.
- §7: commit message on the final commit; no comments; constraints listed.

**Placeholder scan.** No "TBD", no "similar to"; every code step carries its code.

**Type consistency.** `SamplerService(ring, machine, slots, clock)` and `GovernorService(machine, slots, sampler, clock,
governed=...)` match `bootstrap/app.py`; `_take(cmd, limit, short, changes)` is the same in Tasks 1-3;
`_once(key, reason, kind, facts, tops, costs)` matches both calls; `FIRST_LOCAL_HOLD = -2` matches the holds the tests
expect (-2 ... -6).

**Review Focus.** Five lines, each with its test in the owning task (Task 1: wrong-size ring, broken file at release;
Task 2: ring removed; Task 3: ring folder with a project ceiling in-process, one test for two lines).
<!-- task-pipeline: validated -->
