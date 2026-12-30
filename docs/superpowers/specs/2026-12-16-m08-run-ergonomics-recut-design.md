# M08 Run ergonomics, re-cut: design

Status: written by one design session on 2026-12-16, against `dev` at `ab8468ee` (M09 merged). Nobody could answer
questions while it was written: each open question has the recommended answer this spec is built on, and section 13
lists them all. Every claim about today's code was read in the code. Nothing was prototyped, no production code was
written and no test was run.

The plan is `docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`.
It replaces the spec and plan of 2026-12-09 (`docs/superpowers/specs/2026-12-09-run-ergonomics-design.md` on the local
branch `docs/run-ergonomics-spec`); section 2 says what is kept from them and what is dropped.

## 1. What it delivers

1. **A step close to its time limit is flagged.** Agent steps keep the 30-minute limit. An attempt that used 80% or
   more of its limit leaves a warning in the report and a `warning` event on the run (section 4).
2. **A resume can change the concurrency and the limit wait.** `unlit resume` takes `--max-concurrent` and
   `--max-limit-wait` (section 5).
3. **A stuck story stops alone.** Its siblings keep running; only its dependents wait. The run ends the moment no
   story runs and none can start (section 6).
4. **A usage limit is waited out by default.** The wait defaults to 5 hours: to the stated reset, else one retry an
   hour, at most 5 waits (section 7).
5. **A machine-wide, adaptive limit on the steps that run at once**, shared by every run of every project of the user:
   the resource governor (sections 8 and 9).
6. **What a step costs is measured** (CPU seconds, peak memory) and feeds the governor (section 10).
7. **A board mark that failed is applied again** at the end of the story, from the run record (section 11).

## 2. What is kept from the spec of 2026-12-09, and what is dropped

| Part of the old spec | Fate | Why |
|---|---|---|
| 3. Longer built-in time limits (1 h, 2 h for `plan` and `implement`) | **dropped** | Owner, 12-09: steps keep 30 minutes and no built-in limit is added; cards are cut smaller instead. Item 1 above replaces it. |
| 3.3 Documentation of the keys and the flag that set a limit | kept | Nothing in it depends on the dropped numbers. |
| 4. `resume --max-concurrent` and `--max-limit-wait` | kept, without `auto` | `--max-concurrent` stays an integer: `auto` now lives in the governor's settings. |
| 5. A stuck story stops alone; how the run ends | kept | Not built yet: `LaneService` still triggers the stop and `_Gates._failed` still holds every node back. |
| 5.2 `FakeGraphRunner` follows | dropped | M09 removed the fakes of `unlit`'s own code; the lanes' tests run the real graph runner. |
| 8.3, plan B3: the two scenarios move to `SUPERSEDED`, a new scenario test | dropped | `tests/scenario/` is frozen and its deletion is the next item of the roadmap. The proof is an integration test through the real controller (section 6.3, open question 3). |
| The limit wait's default stays 0 (old question 4) | overtaken | Owner, 12-09: the default is 5 hours. |
| 6. Story slots as rows of `runs.db`, bound to a lease, with a fairness line, `slot_state`, the event `slot_decided` | **dropped** | Owner, 12-16: the governor. It counts steps, not stories, in two classes, with `flock` files and no database row. |
| 6.1 `[machine] max_concurrent`, `story_memory_mb`, `run.max_concurrent = "auto"`, `--max-concurrent auto` | dropped | The ceiling is `[resources] agents_max` and `gates_max`; the memory need is measured, not set. `run.max_concurrent` stays an integer: how many stories of one run are in flight. |
| 6.5 The sample of the machine and its thresholds | kept as the starting values | Section 8.5 reuses the numbers; the rule around them is now AIMD over a recorded window. |

## 3. What exists today, read in the code

**Time limits.** `timeout_for` (`workflow/application/logic/dispatch.py`): the run's entry for the phase, else the
step's `limit`, else the run's default, else `DEFAULT_TIMEOUT`, 1800 s. No bundled step declares a `limit`, so each
gets 1800 s. `AgentRunnerService._attempt` knows the attempt's `timeout` and, after the launch, `end.duration`.

**Limit wait.** `limit_deadline` (`workflow/application/logic/limit_wait.py`) with `MAX_LIMIT_WAITS = 6`,
`UNKNOWN_RESET_RETRIES = 4`, `UNKNOWN_RESET_BACKOFF = 900.0` (`workflow/domain/dispatch.py`).
`DEFAULT_MAX_LIMIT_WAIT_HOURS = 0.0` (`runs/domain/models.py`) is the default of `RunConfig` and of
`RecordedSettings`, and what `new_run_settings` falls back to. The wait happens between two launches, in
`AgentRunnerService._wait_out`, which records the phase `started` with a `detail` and asks the stop before each sleep
slice.

**Resume.** `ResumeService.resume` passes a suite, the opt-out, the isolation and a harness override.
`MilestonePreflightService.preflight` reads `max_concurrent` from the recorded run. `unlit resume` has no
`--max-concurrent` and no `--max-limit-wait`.

**An escalation.** `LaneService` calls `stop.trigger(story_id)` in three places and `BaseOnlyLaneService` in one;
`_Gates` in `runs/adapters/grafo_graph_runner.py` sets `_failed` on the first error and every held node then answers
`None`.

**Concurrency.** A milestone run bounds its lanes with an `asyncio.Semaphore(max_concurrent)`; a board run shares one
between its milestones. A lane runs on a worker thread. Nothing is counted between processes, and nothing bounds the
steps: four lanes may run four suites at once.

**Where a step runs.** An agent attempt is one `AgentLauncher.launch` in `AgentRunnerService._attempt`. A suite is
`VerifyService.run_suite`, reached two ways: as the step `run_suite` or `run_commands` of a walk, through
`StepRunnerService.run`; and through `SuiteVerdictService.verdict` for a merged base and for the integrated branch.
Commands run through the port `CommandRunner` (`SubprocessCommandRunner`, `ChildProcesses.run_captured`); an agent
through `ProcessLauncher` (`DirectLauncher`, `ChildProcesses.start` and `wait`). Both ports are edges, faked in tests.

**Locks.** `FlockFiles` (`infra/file_lock.py`) opens a file close-on-exec and takes an exclusive `flock` without
waiting. `HeldFolders` and `ProcessLock` are built on it. A `flock` belongs to the open file description, so a forked
child that keeps the descriptor keeps the lock alive: pull request 70 (`fix/db-side-files`) fixed the same class of
bug for SQLite, where a child forked by `fork_session` inherited state its parent still used.

**Events.** `EventKind` (`runstore/domain/journal.py`) lists ten kinds; the five that are not node upserts are written
to the `events` table only, through `DbRunStore._insert_event`. A journal line of a kind this build does not know is
skipped by `JournalLine.from_record`. A phase row has a `detail` that says, on a `started` phase, what it waits for;
`unlit status` shows it.

**The run database.** `runs.db` in the data folder is shared by every project of the user. Its schema is a list of
`CREATE ... IF NOT EXISTS` statements with `SCHEMA_VERSION = 1`. A table that lacks a column of the schema is refused
(`StoreColumnsError`); a version above 1 is refused by an older build.

**Marks.** `mark_in_progress` and `mark_done` are `set_card_status` steps with `best_effort: True`
(`bundled_workflows.py`); a failure becomes the warning `best-effort phase '<name>' failed: ...`
(`workflow_compiler.py`) and the board keeps the old status. The next census reads the board, so a subtask whose
`mark_done` failed is planned again. `RepositoryUpkeepService.reroll_stale_stories` already repairs one case at the
start of a run: a story with no remaining subtask that is not closed.

**Tests.** A wired test goes through `wired_app` (`tests/fakes/edges.py`), the only place that builds `Settings` in
the tests. The profile's `fakes.only` lists the seven edge ports that have a fake; `tests/architecture/
test_fakes_are_edges.py` lists the fake classes.

## 4. A step close to its limit is flagged (item 1)

An attempt whose process did not time out and whose `duration` is at least `NEAR_LIMIT_SHARE = 0.8` of its `timeout`
is flagged:

- the warning `phase '<phase>': attempt <n> ran <minutes:.1f> of <limit:.1f> min (<percent>% of its limit)` joins the
  runner's `warnings`, so it is in the subtask's report and in the run's;
- a `warning` event is recorded on the run (section 12), with the story, the card, the phase and the attempt, and the
  payload `{"code": "step_near_limit", "text": <the warning>, "duration": <s>, "timeout": <s>}`.

An attempt that timed out is not flagged: it already fails as `harness_error` with `timed_out`. A phase of any
workflow is flagged the same way (`task`, `integrate`, `repair`). The built-in limit, the order of precedence and the
workflow digests do not change. The README gets the part "Time limits" of the old spec's 3.3, with 1800 s as the
built-in limit.

## 5. Resume flags (item 2)

As the old spec's section 4. `unlit resume RUN_ID` takes:

| Option | Value | Applies to | Effect |
|---|---|---|---|
| `--max-concurrent N` | an integer of 1 or more | a milestone run, one started by a board run included | replaces `config.max_concurrent_stories` |
| `--max-limit-wait HOURS` | a number of 0 or more | every run | replaces `config.max_limit_wait_hours` |

Both are recorded in the run row written at the start of the resume, so a later resume without them keeps them.
`--max-concurrent` on a run of one card or one story is refused after the run is loaded and before anything is held
or written: `Invalid value for '--max-concurrent': applies only to a milestone run; run <id> drives one card` (or
`one story`). A value below 1 is refused before anything is read: `--max-concurrent must be at least 1, got <n>`.
A run recorded with `max_limit_wait_hours: 0.0` keeps 0 on resume unless the option is given: this option is how such
a run gains the wait.

## 6. A stuck story stops alone (item 3)

### 6.1 The rule

As the old spec's section 5. A story is stuck when its lane escalated (a subtask's walk ended `escalated`, or its
merged base failed).

- The stories that do not depend on it, directly or through other stories, keep running and keep starting.
- Its dependents, and theirs, never start in this run. They stay `pending`.
- The run ends when no story runs and none can start; it then ends `escalated`, with no Integrate.

`unlit pause`, `unlit cancel` and an unexpected error in a lane (an exception that is not an escalation the walk
reported) stop the whole run as before.

### 6.2 What changes

- `LaneService` and `BaseOnlyLaneService` no longer call `stop.trigger` when a drive answers `escalated` or a base
  fails. The call stays in the `except Exception` path of `LaneService.run`.
- `GraphRunner.run`: after a node raises an `Exception`, its dependents never start, nor theirs; every other node
  starts when its blockers answered. `GrafoGraphRunner` follows (`_Gates` keeps the failed nodes, not one flag).
- Nothing else: `collect_outcomes` marks the first escalation `primary`, the engine ends the run `escalated` when any
  lane escalated.

### 6.3 How the run ends, and its proof

The run row reads `started` while healthy stories run, which is now true. The moment the last running lane returns
the engine writes the run row `escalated`, posts the run-end comment and the process exits. A watcher learns of a
stuck story when it happens: its `story_upsert` event with `"status": "escalated"`.

Proof, through the real controller with the scripted agent (`tests/modules/runs/application/test_run.py`): on a board
where C is blocked by A and B is free, A escalates while B runs; B ends `done`; C stays `pending`; the run ends
`escalated` with no launch after B's last one; `resume` finishes A, runs C and integrates.

The two recorded scenarios that pin `am`'s parking (`milestone_parked_continues`,
`parallel_relaunch_after_escalation`) are not edited (open question 3).

### 6.4 Consequences

A cause that hits every story (a broken suite) now escalates each story on its own; each resumes from its own
checkpoint. With the limit wait on by default (section 7), a usage limit no longer escalates at once.

## 7. The usage-limit wait (item 4)

| Constant | Today | New |
|---|---|---|
| `DEFAULT_MAX_LIMIT_WAIT_HOURS` (`runs/domain/models.py`) | 0.0 | 5.0 |
| `MAX_LIMIT_WAITS` (`workflow/domain/dispatch.py`) | 6 | 5 |
| `UNKNOWN_RESET_RETRIES` | 4 | 5 |
| `UNKNOWN_RESET_BACKOFF` | 900.0 | 3600.0 |

So, with nothing set: a hit that states its reset waits until the reset plus 60 s, when that is at most 5 hours away;
a hit with no reset time waits one hour and dispatches again; the sixth hit of one phase call escalates. `limit_deadline`
does not change. `--max-limit-wait 0` (or a recorded 0) never waits, as today. The help of `--max-limit-wait` says
`The default 5 waits up to five hours`. The wait holds no slot of the governor: a slot is held around one launch
(section 9.1).

`turn_allowance` grows with the constants (5 x (18000 + 60) s); it is computed when a walk starts and is not part of a
digest. A service's own parameter default `max_limit_wait_hours: float = 0.0` is not touched: the settled value
always comes from `new_run_settings` or the run record.

## 8. The governor: how the limit is decided (item 5)

### 8.1 Two classes of slot

| Class | Held by | Why a class of its own |
|---|---|---|
| `agent` | one attempt of an agent step (`explore`, `spec`, `plan`, `implement`, `review`, `resolve`, `fix`, an own agent step), for the launch | bound by the API, light on the CPU most of the time |
| `gate` | one suite: the steps `run_suite` and `run_commands`, and the verification of a merged base and of the integrated branch | heavy: CPU, memory, temp files |

Every run of every project of the user counts against the same two limits: a card run, a story run, a milestone run,
a board run, Integrate and the repair walk included. `run.max_concurrent` keeps its meaning (how many stories of one
run are in flight) and its default, 4.

### 8.2 The settings

**The machine file**, `config.toml` in `$XDG_CONFIG_HOME/unlit/`, else `~/.config/unlit/`. No file means the defaults.

```toml
version = 1

[resources]
mode = "adaptive"     # "adaptive" (default) or "fixed": the limit is always the ceiling
agents_max = "auto"   # an integer from 1 to 64, or "auto" (default)
gates_max = "auto"    # an integer from 1 to 64, or "auto" (default)
gate_nice = 10        # 0 to 19 (default 10): the niceness verification commands run at
```

**The profile**, `unlit.toml`, can only lower a ceiling:

```toml
[resources]
gates_max = 2         # an integer from 1 to 64: this repository's runs hold at most 2 gate slots each
agents_max = 4        # the same for agent slots
gate_nice = 15        # 0 to 19: replaces the machine's value for this repository
```

**The environment**: `UNLIT_RESOURCES=off` switches the governor off for that process: its steps take no slot and
are not counted. It is the switch to pull if the governor misbehaves, and what the tests' wiring uses by default.

`auto` is derived from the machine's facts, read once per process:

| Fact | Read from | Unknown means |
|---|---|---|
| cores | `/sys/devices/system/cpu/online` | 4 |
| RAM | `MemTotal` of `/proc/meminfo` | 8 GiB |
| swap | `SwapTotal` | none |
| rotational storage | any `/sys/block/<disk>/queue/rotational` that reads `1`, the disks named `loop*`, `ram*`, `zram*` and `sr*` left out | not rotational |
| temp folder on tmpfs | the longest mount point of `/proc/mounts` that holds `$TMPDIR` (else `/tmp`) | not tmpfs |

- `agents_max` = `min(cores // 2, ram_gib // 2)`, at least 1, at most 8.
- `gates_max` = `min(cores // 4, ram_gib // G)`, at least 1, at most 4, where `G` is 6 when the temp folder is tmpfs
  (a suite's temp files then use RAM) and 4 otherwise; at most 2 on rotational storage.

A machine file that breaks a rule is not read as its defaults: the first claim answers the file and the key, the step
fails with that text, and the walk escalates at its first step (open question 6). The profile's keys are checked with
the rest of the profile. The profile is read live (once per process and repository) and not recorded in the run: the
keys say how hard this repository may load this machine now, so a resume uses what the file says now
(open question 7). A profile that cannot be read then gives no project ceiling and one warning.

**The project ceiling counts the run's own slots.** A step of a run starts only when the machine-wide count is under
the machine-wide limit **and** the slots this process holds in the class are fewer than the project's ceiling. So a
repository with `gates_max = 2` runs at most 2 suites at once per run, and is not starved by other repositories'
suites (open question 8).

### 8.3 The inputs

**A sample** of the live load, read from `/proc`:

| Value | From | Missing means |
|---|---|---|
| `load1` | `/proc/loadavg` | the load rule is skipped |
| `cpu_some10` | `some avg10` of `/proc/pressure/cpu` | the load rule stands in for it |
| `mem_some10`, `mem_some60`, `mem_full10` | `/proc/pressure/memory` | the rule is skipped |
| `io_some10` | `/proc/pressure/io` | the rule is skipped |
| `mem_available_mb` | `MemAvailable` | the rule is skipped |
| `swap_used_mb` | `SwapTotal - SwapFree` | the rule is skipped |
| `agents_running`, `gates_running` | the slot files held (section 9.1) | |

On a kernel or in a container with no `/proc/pressure`, the rules fall back to `load1` and `MemAvailable`. With no
load value readable at all (no `/proc`), there is nothing to adapt to: the limit is the ceiling, as in `fixed` mode,
and the reason shown is `no load reading`.

**The window.** Samples are kept in a ring file, `<data dir>/governor/samples.ring`: 240 fixed records of 64 bytes
(one hour at one sample per 15 seconds), not in SQLite. Record `n` is at offset `(seq mod 240) x 64`. A record is a
magic number, a format version, the sequence number, the wall-clock time, the values above and a CRC-32 of the rest.
A writer holds an exclusive `flock` on the file for the read of the newest record and the write of the next.

**The cost of a step**, per class: section 10.

### 8.4 Who samples

There is no daemon and no background thread. A sample is taken by whichever process is at the gate: at every claim,
at every poll of a step that waits for a slot (every 5 s), and at every release. The process reads the ring; when its
newest record is 15 s old or older (or newer than now: a clock that went back), it takes the ring's `flock` without
waiting, reads the newest record again, and appends one sample. A process that does not get the lock skips: another
one is writing. So at most one sample is written per 15 s on the machine, whoever writes it, and when the process that
wrote the last one dies, the next claim or poll of any other writes the next: the kernel freed the lock with the
process.

This departs from the agreed "one elected sampler that ticks every 15 s" in one way: no sample is written while no
step of any run starts, ends or waits. That is when no limit is being used. Each sample carries the kernel's own
averages (10 s, 60 s), so the first sample after a quiet time still sees the last minute. The reasons are in 8.8.

### 8.5 The law

Each process computes the limits itself, as a pure function of the ring's records, the machine's ceilings and facts,
and the two costs: `read_limits`. It replays the records in sequence order, so every process that reads the same ring
gets the same limits without talking to another. It is AIMD with hysteresis, per class.

**Which records count.** Ordered by sequence number, never by time. A record whose time is more than 60 s after now,
or more than 2 hours before now, is ignored. Two neighbours more than 120 s apart, or out of time order, are a
**break**.

**Start.** The limit of a class starts at the floor, 1, at the first record that counts. It is never 0: a machine
with nothing running always lets one step of each class start.

**Each record is high, calm or neither**, per class:

| Signal | High (cut) | Calm needs | Cuts |
|---|---|---|---|
| memory pressure | `mem_some10 >= 10` or `mem_full10 >= 5` | `mem_some10 < 2`, `mem_some60 < 2`, `mem_full10 < 1` | both classes |
| low memory | `mem_available_mb < reserve` | `mem_available_mb >= reserve + cost(class)` | both classes |
| swapping | `swap_used_mb` grew by 256 or more over the 4 records before | grew by less than 64 | both classes |
| IO pressure | `io_some10 >= 40` | `io_some10 < 15` | `gate` |
| CPU pressure | `cpu_some10 >= 80` | `cpu_some10 < 50` | `gate` |
| load, only when `cpu_some10` is missing | `load1 / cores >= 1.5` | `load1 / cores < 0.8` | `gate` |

`reserve` is the larger of 1024 MB and 10% of the RAM. The `agent` class is cut by memory alone: an agent step waits
on the API, so halving agents does not relieve a CPU or a disk that suites load, and the `gate` class is cut for
those. A class is calm only when every signal that can be read is calm, whichever class it cuts. Between high and
calm the record is neither: the two thresholds are apart so the limit does not flap.

**Raise.** The limit of a class goes up by 1, to at most the ceiling, after `R` calm records in a row with no break,
when in at least one of them the class was full (`running >= limit`): a limit nobody reached is not evidence for a
higher one. `R` is 4 (one minute) until the class is cut for the first time in the replayed window (slow start), and
12 (three minutes) after that. The count starts again after each raise.

**Cut.** On a high record, the limit of each class the signal cuts becomes `max(1, min(limit, running) // 2)`: half of
what actually ran, since the load came from that, not half of an unused limit. After a cut the class is not raised
for 20 records (five minutes) and not cut again for 4 (one minute, the time the kernel's 10-second average and the
steps that were already running need).

**Hold.** A break keeps the limit and starts the calm count again: a jump of the wall clock holds the limit for one
window. A ring whose newest record is more than 120 s old means the present is unknown: the limit is held, never
raised; the claimant's own fresh sample (8.4) is what ends that state. Cooldowns and windows are counted in records,
not in seconds, so no clock can shorten them; inside a process the 5-second poll goes through the sleeper.

**Damage.** A record with a wrong CRC at the place the writer writes next is a write in flight and is skipped. A file
of the wrong size, or any other record that is neither empty nor valid, is damage: the reader uses the floor for
both classes and does not raise; the next writer, holding the lock, empties the ring, and the limits start again
from the floor.

**The admission check.** A claim is also withheld, whatever the limit, when the class already runs at least one step
and the newest sample has `mem_available_mb < reserve + cost(class)`: there must be memory for one more step at its
measured cost.

**Only new starts are withheld.** No step is ever killed, paused or slowed. When a limit drops under the number
running, the running steps finish.

### 8.6 What the first minutes look like

On a machine with an empty or old ring, the first step of each class starts at once. A second lane's step waits; its
polls write a sample every 15 s; after one calm minute the limit is 2, after two 3, after three 4. A machine under
load stays at 1. A cut to half takes effect for the next start.

### 8.7 `fixed`, `off`, and a machine that cannot lock

| State | Limit | Slots counted | Samples | Events |
|---|---|---|---|---|
| `adaptive` | the law's, at most the ceiling | machine-wide | yes | `governor_limit` |
| `fixed` | the ceiling | machine-wide | none | none |
| `UNLIT_RESOURCES=off` | none | no | none | none |
| a lock cannot be taken (`OSError` other than "held": a network file system) | the ceiling, counted inside this process only | no | none | one `governor_limit` with the reason `locks unavailable: <error>` |

`flock` is only relied on for a data folder on a local file system; the last row is what happens elsewhere.

### 8.8 Decisions, and why

- **AIMD, not a formula from free memory.** The old spec computed a limit from free memory and an assumed 2048 MB
  per story. The cost of a step varies by a factor of ten between repositories; feedback from the machine's own
  pressure needs no assumption, and the measured cost (section 10) guards the memory.
- **The limit is replayed from the ring, not stored.** A stored limit needs a writer everyone trusts; a replay needs
  none, survives the death of any process, and makes every change explainable from the records.
- **Counts in records, not seconds.** It makes the law a pure function, testable with a table of samples, and
  immune to the wall clock.
- **No background thread.** A thread per controller must be stopped before every fork (pull request 70 is that bug
  for SQLite), must not outlive a test's sandbox, and needs one more edge in the profile. Sampling at the gate needs
  none of it and writes a sample exactly when a limit is in use.
- **`/proc` is a folder under a root, not a new fake.** The reader takes a root folder (`/` in production). A test
  writes the files `proc/loadavg`, `proc/pressure/memory`, ... into its sandbox: that folder is the fake `/proc`.
  The parser and the reader both run as in production, and neither `fakes.only` in the profile nor the fakes guard
  changes (open question 1).
- **Cut by what ran.** Halving a limit of 8 with 2 running would withhold nothing.
- **Slow start.** Without it a fresh ring would need nine minutes to reach four agents, every morning.
- **No queue.** A waiting step polls; whoever polls first after a slot is free takes it. A fairness line across
  processes needs shared state, which the design avoids (open question 9).
  **Reversed by the owner on 2026-12-29:** the step that has waited longest gets the next free slot. Steps were
  overtaken in practice: all five waits of 20 minutes or more that morning. See
  `2026-12-29-slot-line-design.md`.

## 9. The governor: slots, events and status

### 9.1 A slot

A slot is a file `<data dir>/governor/slots/<class>/<n>.lock`, `n` from 1, held with an exclusive `flock` for as
long as the step runs, through a descriptor opened close-on-exec (`FlockFiles.open`), so the agent or the suite does
not inherit it. The number running is the number of files held. The kernel frees a slot when its process dies.

A claim, under a short exclusive `flock` on `<class>/gate.lock` (taken without waiting; not taken means "try at the
next poll"):

1. try each file `1 .. max(the machine's ceiling, the highest file there)` without waiting; the ones not obtained
   are held by others: that is `running`; release every one obtained but the lowest;
2. grant when `running < limit` and the admission check passes and this process holds fewer than the project's
   ceiling; else release the one kept and answer why not;
3. release the gate lock.

So two processes cannot both take the last free slot. A reader that only counts (`unlit status`, the sampler) probes
the files without the gate lock; the worst it can do is make a claim count one too many for an instant, which
withholds one start until the next poll.

**A crash** leaves nothing: the kernel frees the `flock`. **A controller that hangs but is alive** keeps its slots
until it is killed; nothing takes them from it, because nothing can tell a hung controller from a long step.
**A fork**: `unlit run --detach` forks before any step runs, so the parent holds no slot then; all the same, the
adapter registers `os.register_at_fork(after_in_child=...)` and the child closes every governor descriptor it
inherited, without unlocking, so a child never keeps a parent's slot alive and never releases it either.

### 9.2 Waiting

A step that is withheld is recorded: its phase is written `started` with the detail
`waiting for a <class> slot: <running> running, limit <limit> (<reason>)`, so `unlit status` shows it as it shows a
usage-limit wait. It asks again every 5 s through the sleeper, asking the stop before each sleep. A pause or a cancel
ends the wait as it ends a usage-limit wait: the phase is recorded `started` with the detail
`slot wait interrupted by a stop request`, and the walk parks before that phase. When the slot is granted the detail
is cleared.

The two verifications outside a walk (a merged base, the integrated branch) wait the same way but do not watch the
stop, as they already run their suite to its end whatever is asked.

### 9.3 Events

Every change of a limit is the event `governor_limit` on the run of the step that met it, at a claim or a poll:

```json
{"class": "gate", "old": 4, "new": 2, "reason": "memory pressure",
 "inputs": {"seq": 811, "load1": 9.1, "cores": 16, "cpu_some10": 31.0, "mem_some10": 14.2, "mem_some60": 6.0,
            "mem_full10": 1.1, "io_some10": 3.0, "mem_available_mb": 2210, "swap_used_mb": 512,
            "running": {"agent": 3, "gate": 4}, "ceiling": 4, "cost_mb": 3100}}
```

`reason` is one of `start` (the first limit a run meets, `old` is `null`), `calm`, `memory pressure`, `low memory`,
`swapping`, `io pressure`, `cpu pressure`, `load`, `ring damaged`, `no load reading`, `locks unavailable: <error>`.
A process records each change once: it remembers the sequence number of the last change it recorded and, at each
claim or poll, records every change the replay holds after it, in order. So a run that had no step at the gate for
ten minutes records, at its next claim, every change of those ten minutes.

`unlit watch` carries these events as it carries every other. The events are written to the `events` table only,
like the lease events.

### 9.4 `unlit status`

For a run whose lease is live, the envelope gains the key `resources`:

```json
{"mode": "adaptive", "state": "live", "sampled_at": "2026-12-16T18:02:11Z",
 "limits": {"agent": 4, "gate": 2}, "running": {"agent": 3, "gate": 2}, "ceilings": {"agent": 8, "gate": 4},
 "costs": {"agent_mb": 900, "gate_mb": 3100}, "gate_nice": 10,
 "pressure": {"load1": 9.1, "cpu_some10": 31.0, "mem_some10": 14.2, "mem_some60": 6.0, "mem_full10": 1.1,
              "io_some10": 3.0, "mem_available_mb": 2210, "swap_used_mb": 512},
 "facts": {"cores": 16, "ram_mb": 64000, "swap_mb": 8192, "rotational": false, "temp_on_tmpfs": true}}
```

`state` is `live`, `stale` (the newest sample is older than 120 s), `empty`, `damaged` or `fixed`; with the governor
off the view is `{"mode": "off"}`. `pressure` is read from the machine when the command runs; the command writes no
sample and takes no slot. The key is absent for a run that is not live, so every other status
envelope is unchanged. The command line composes it: `runstore` answers the run, `resources` answers the machine.

### 9.5 Where the code goes

A new module, `unlit/modules/resources/`: the governor is not a rule of `runs`, `workflow` or `harness`, and both
`workflow` (its steps hold slots) and the command line (status) need it.

| Part | Path |
|---|---|
| values | `resources/domain/host.py` (`HostFacts`, `HostLoad`), `sample.py` (`Sample`, `RingRead`), `limits.py` (`SlotKind`, `Ceilings`, `MachineConfig`, `Costs`, `LimitChange`, `Reading`), `errors.py` |
| pure rules | `resources/application/logic/host_text.py`, `ring_codec.py`, `ceilings.py`, `machine_config.py`, `control_law.py`, `step_cost.py`, `resources_view.py` |
| ports | `resources/application/ports/host_reader.py`, `sample_ring.py`, `slot_files.py`, `machine_file.py`, `step_costs.py` |
| services | `resources/application/services/machine_service.py`, `sampler_service.py`, `governor_service.py` |
| adapters | `resources/adapters/folder_host_reader.py`, `flock_sample_ring.py`, `flock_slot_files.py`, `toml_machine_file.py`, `runstore_step_costs.py` |
| use cases | `ShowResources`, `ClaimSlot`, `ReleaseSlot` (`resources/contract/`) |
| the steps' side | `workflow/application/ports/step_slots.py`, `notices.py`, `project_caps.py`; `workflow/application/services/slot_wait.py`; `workflow/adapters/resources_step_slots.py`, `profile_project_caps.py` |
| settings | `Settings.resources`, `config_dir`, `host_root`, `temp_dir` (`bootstrap/settings.py`) |

Each path is to be checked with `uv run xarch where <path>` by the card that creates it.

## 10. What a step costs (item 6)

**Measured.** The process of a step is reaped with `wait4`, which gives its resource use and that of every
descendant it waited for: CPU seconds (`ru_utime + ru_stime`) and the peak resident memory of the largest single
process (`ru_maxrss`). `ChildProcesses` starts its children as a `Popen` subclass whose reaping call is `os.wait4`;
`Outcome` (an agent) and `CommandResult` (a command) gain an optional `usage` (`cpu_seconds`, `peak_rss_kb`,
`wall_seconds`). The hook overrides one private method of `Popen` (`_try_wait`); a real-process test pins it, and
when it is not called the usage is `None` and nothing is recorded (open question 5).

**Stored with the phase, as an event.** A step with a usage records the event `step_cost` on its run, with the
payload `{"class", "wall_seconds", "cpu_seconds", "peak_rss_kb"}`: an agent attempt after its launch, with its
story, card, phase and attempt; a suite once for all its commands (CPU and wall summed, the largest peak), with its
card. The
"migration" is one additive statement, an index `events_kind_seq` on `events (kind, seq)`, so the read below does not
scan; `SCHEMA_VERSION` stays 1. No column is added to `phases`: a new column is refused by `StoreColumnsError` on
every existing file, changes the frozen row models and the journal, and a raised version locks out an older build
that shares `runs.db` (open question 4).

**Read.** The governor asks the run store for the newest 50 `step_cost` events of a class, of every run and project.
The need of one step is `peak_rss_mb x max(1, ceil(cpu_seconds / wall_seconds))`: `ru_maxrss` is the largest single
process, and a suite on four workers has four of them; the ratio of CPU to wall time is how many ran at once. The
cost of a class is the 90th percentile of those needs, or the default (2048 MB for `gate`, 1024 MB for `agent`) while
fewer than 5 are recorded.

**Nice.** A command of a suite is started as `nice -n <gate_nice> <argv...>` when `gate_nice` is above 0 and
`nice` is on the `PATH`; what is reported, logged and shown stays the command as written. `gate_nice` is the
repository's value, else the machine's.

## 11. Missed marks are applied again (item 7)

**The fault.** When `mark_done` fails (the board's database is locked past its busy timeout, say), the walk goes on,
the run record says the subtask is `done`, and the board says `in_progress`. The next run's census reads the board
and does the subtask again.

**The repair.** At the end of every lane (`done`, `escalated` or `stopped`), for each subtask of the story in order:

| The run record says | The board says | Written |
|---|---|---|
| `done` | anything but `done`, and not a status only a person sets | `done`, rolled up |
| `started`, `escalated` or `stopped` | `todo` | `in_progress`, rolled up |
| anything else | | nothing |

The run record (the run's own subtask rows, read back from the store) is the source of truth; the board is read
first and written only where it differs, through `WorkflowSteps.set_card_status`, so the repair is deterministic and
safe to repeat. Each mark it had to write is a warning in the lane's outcome,
`re-applied the mark '<status>' on <card>: the board said '<was>'`, and a `warning` event with the code
`mark_repaired`. A repair the board refuses again is the warning
`could not re-apply the mark '<status>' on <card>: <message>` and the code `mark_not_repaired`; the lane's outcome is
otherwise unchanged. It is the same kind of repair as `reroll_stale_stories`, at the other end of the run.

**The proof** runs no stand-in for `unlit`'s own code: the failure is made at the real edge. In an integration test
through the real controller, the scripted agent's `review` of subtask 1 opens a second, real SQLite connection to the
board's database and begins an immediate transaction; `mark_done` of subtask 1 then really fails after the board's
busy timeout, and so does the done comment; the agent's `explore` of subtask 2 rolls that connection back; at the
end of the story the board says `done` for both, and the run holds one `warning` event with `mark_repaired` (open
question 2 is about the test's duration). A second run of the milestone then plans nothing for subtask 1.

## 12. Two new event kinds for notices, one for costs

`EventKind` gains `warning`, `governor_limit` and `step_cost`. None is a node kind: each is written to `events`
only, in the transaction of the run's writer, through a new command of `runstore`, `RecordNotice`. A `warning` has
the payload `{"code", "text", ...}`; the codes are `step_near_limit`, `mark_repaired` and `mark_not_repaired`.

An `unlit` older than this one that reads the same `runs.db` skips such a line in a journal file but refuses it in
`unlit watch` and `unlit events`, as it would any kind it does not list. Runs of an older build are not affected;
its watchers are, until they are upgraded.

## 13. Open questions, and the answer assumed

| # | Question | Answer this spec is built on |
|---|---|---|
| 1 | The brief names a fake `ProcReader`. Is a fake class wanted, or the sandbox folder? | The sandbox folder: `/proc` and `/sys` are read under a root folder and a test writes the files. A `FakeHostReader` would add an edge to `Edges`, a line to `fakes.only` in the profile and to the fakes guard; the profile says never to loosen it. |
| 2 | The missed-marks test waits about 20 s of real time (two writes blocked for the 10 s busy timeout of `SqliteClient`). Acceptable in the gate suite? | Yes, for one test. The alternative is a constructor value for the busy timeout that the tests' wiring shortens. |
| 3 | The `scenario` CI job replays two recordings that pin the old parking, the old help text and the old limit-wait default. | The scenario tier is deleted before M08 is merged into `main` (the roadmap's order). M08 touches nothing under `tests/scenario/`. If the order turns, those replays fail on the pull request into `main`. |
| 4 | "Stored with the phase: a migration": a column on `phases`, or an event? | The event `step_cost` with the phase's coordinates, plus one index. A column breaks every existing `runs.db` (`StoreColumnsError`) or locks out older builds. |
| 5 | `wait4` through a private hook of `Popen`? | Yes, pinned by a real-process test, with `usage = None` as the fallback. The alternative is a wrapper process around every step. |
| 6 | A broken machine file fails the first step of the run. Should `unlit run` and `unlit resume` refuse it before they start? | Not in this milestone: it needs a path from the command line to the new module in two commands. The step's failure names the file and the key. |
| 7 | Are the profile's `[resources]` keys recorded in the run? | No: read live. Recording them means one more value through every preflight and run service (about ten signatures). |
| 8 | Does a project ceiling count the run's own slots, or the machine's? | The run's own. Two runs of the same repository each get the ceiling; the machine-wide limit still bounds the sum. |
| 9 | Is a fairness line between waiting runs needed? | No. Waiters poll every 5 s and the first to ask after a slot is free gets it. Revisit if one run starves another in practice. **Revisited: the owner decided for a line on 2026-12-29**, see `2026-12-29-slot-line-design.md`. |
| 10 | The thresholds, the windows (4, 12, 20 records), the caps of `auto` (8 and 4), the default costs. | As in section 8, as constants; first values, to be revised after a few runs. None is a setting yet. |
| 11 | No background sampler (8.4): acceptable? | Yes. If a continuous hour of samples is wanted even while no step starts or waits, add a fire-only edge `Pulse` and a thread per controller: two more cards and one more edge in the profile. |
| 12 | Do the checker's commands (`check.commands`) hold a `gate` slot, or run under `nice`? | Neither: they are linters, not suites, and they keep running as they do today. |
| 13 | Does `run.max_concurrent` change its default or take `auto`? | No. It bounds the stories of one run; the governor bounds the steps of the machine. |
| 14 | `--max-limit-wait` on resume for a run recorded with 0 before the new default? | It keeps 0 unless the option is given. No recorded run is rewritten. |
| 15 | May `unlit status` gain the key `resources` for a live run? | Yes; absent otherwise, so no other envelope changes. |

## 14. Out of scope

- Killing, pausing or slowing a running step for load.
- A limit per harness, per model or per account.
- A queue or priorities between waiting runs.
- cgroups, and any measurement that needs them.
- A background sampler (open question 11).
- Any change under `tests/scenario/`, to a workflow digest, to `SCHEMA_VERSION`, to the profile
  (`architecture/unlit/unlit.yaml`) or to a guard.
- Validating the machine file when a command starts (open question 6).
- Slots and `nice` for the checker's commands (open question 12).

## 15. Deviations to write

Each is a section of `docs/project/engine-deviations.md`, written by the last story (plan, story 12):

1. A step close to its limit is flagged.
2. A resume can change how many stories run at once, and the limit wait.
3. A story that escalates stops alone.
4. A usage limit is waited out by default, for up to five hours.
5. The machine limits how many steps run at once (the governor, its events, `status`).
6. A step's cost is recorded, and verification commands run under `nice`.
7. A mark the board missed is applied again at the end of the story.

## 16. The cut

Twelve stories, 40 cards, each card at most about 300 changed lines of code and tests and green on its own. A story's
cards are a strict stack; stories with no edge between them run in parallel.

| # | Story | Cards | Depends on | Why |
|---|---|---|---|---|
| 1 | Run store: notices and step costs | 2 | | |
| 2 | Resume flags | 3 | | |
| 3 | A stuck story stops alone | 3 | | |
| 4 | Agent steps: the limit wait and the near-limit flag | 3 | 1 | the flag records a `warning` event |
| 5 | Governor: the machine and its history | 4 | | |
| 6 | Governor: the limit | 4 | 5, 1 | the law reads samples; the cost reads `step_cost` events |
| 7 | Governor: slots and claims | 4 | 6 | a claim needs the limit |
| 8 | Steps hold slots | 8 | 7, 4 | the steps claim; story 4 is the earlier writer of `agent_runner.py` |
| 9 | Step cost and nice | 3 | 8 | it writes the same step services after story 8 |
| 10 | `unlit status` shows the governor | 1 | 7 | it shows the claim's numbers |
| 11 | Missed marks | 3 | 1, 3 | the `warning` event; story 3 is the earlier writer of `lane_service.py` |
| 12 | Documents | 2 | all | the deviations and the README name what the others built |

Stories 1, 2, 3 and 5 start at once. The file sets of two stories with no edge between them are disjoint, with two
known exceptions: `unlit/bootstrap/app.py` is edited by stories 5 to 9 (a chain) and by story 11 (another function of
the file), and `docs/project/engine-test-map/` rows are renamed by stories 3 and 4 in different files.
