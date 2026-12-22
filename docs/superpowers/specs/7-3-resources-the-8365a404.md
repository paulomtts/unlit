# 7.3 resources: the adaptive claim — design spec

Card `8365a404` (M08, Story 7, Task 7.3). Parent design: `docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md`
on the branch `docs/m08-recut-spec` (cited below as "design §x, line n"). Parent plan:
`docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md` on the same branch, "Global Constraints" (lines 20-42)
and "Task 7.3" (lines 745-779).

## 0. Step limit (read first)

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

## 1. What it delivers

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

## 2. Out of scope

- A background sampler or thread (design §8.4; §13 q. 11). A queue or fairness line between waiters (design §13 q. 9).
- Polling every 5 s while waiting, the `waiting for a <class> slot` detail, and turning `LimitChanged` into the
  `governor_limit` event on a run: Story 8 (Tasks 8.1-8.6). This card only returns `changes` in the claim results.
- What `ShowResources` shows (the `limits` / `state` view): Task 7.4.
- Any change to `read_limits`, the ring codec's format, `FlockSlotFiles`, the machine file or the ceilings, beyond
  §4.6 and §4.7.
- `unlit status` (Task 10.1). Step costs (Story 9).

## 3. Files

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

## 4. Observable behavior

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

## 5. Tests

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

## 6. Review focus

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

## 7. Constraints (every M08 card; plan Global Constraints, lines 20-42)

- Gates green before the commit: `uv run pytest -q -n 4` (run by the verify step only, see §0), `uv run ruff check`,
  `uv run xarch check --strict`. Fix the code, never the check.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- Tests run real code and fake only the edges; `/proc` and `/sys` are files under `Settings.host_root` in the
  sandbox. No new `Fake*` class; `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/` are not edited.
- Nothing under `tests/scenario/` is edited. No workflow digest changes. `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`.
- A new port is named by another file of the app in the same card (the sampler names `SampleRing`).
- Commit message: `feat(resources): the adaptive limit, sampled at the gate and replayed from the ring`.
