# 03.4.4.4 workflow: usage-limit waits and adopting a recorded phase

Card `cc440b98`. Parent designs: `docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md` (below
"M4") and `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (below "P3"). Source: `am` at `74cc2a0`,
`/home/mtts/Code/agent-manager-pin/src/agent_manager/dispatch.py` lines 171-203 (`Adopted`, `_recorded_phase`),
366-378 (the limit constants), 421-436 (the runner's limit fields and `turn_allowance`), 559-573 and 586-588 (the
limit branch of the attempt loop and `except LimitWaitInterrupted`), 603-652 (`_limit_deadline`, `_wait_out`,
`_stopped`) and 783-861 (`adopt`, `_decline`); tests `tests/test_dispatch.py` lines 2400-2830 (adoption) and
2834-3150 (usage-limit waits), the 32 rows `docs/project/engine-test-map/test_dispatch.md` leaves to card `cc440b98`.

## 1. Goal

After this card, the runner of an agent phase (`AgentRunnerService`, card `bc8bb7ca`):

- **waits out a usage limit** instead of failing at once, when the run allows it: a limit hit with a known reset waits
  until the reset plus a margin, one with no known reset backs off a fixed time; the wait sleeps in short slices
  through an injected sleeper, asks an injected stop check between slices, and dispatches again without spending the
  retry budget or the free redispatch. A reset beyond the run's cap, too many waits, or a cap of 0 (the default) ends
  the phase `failed` with a detail that says why;
- **adopts a recorded phase**: given another run's id and a floor, it reuses that run's highest `ok` attempt above the
  floor for this card's phase, re-reading its result file and re-running its gates, records the phase `done` in the
  current run and returns the result, without dispatching; or it declines with a warning and writes nothing;
- and `turn_allowance(settings)`, the seconds a turn timeout must grow by so the waits fit, exists as a pure rule.

`test_dispatch.md` is closed: none of its rows names a card of milestone 4 when this card is done (section 8).

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| Pure rules go to `domain/` or `application/logic/`; what touches the world (the clock, sleeping, another run's records, a stop) goes behind a port in `application/ports/` with an adapter; a sequence over ports is a service. | M4 §3, lines 55-66; P3 §6, lines 138-140 |
| A port lands in the card whose own code first uses it; the dead-code guard refuses a Protocol no other app file names. | M4 §3, lines 74-75 |
| Another module is reached only through its `contract/`, by a port of this module with an adapter over that module's controller. | P3 §6, lines 135-136; M4 §5, lines 99-101 |
| A move may reshape layout, never behaviour; an obvious defect is fixed and recorded in `docs/project/engine-deviations.md`. | P3 §6, lines 161-162; M4 §6, lines 123-124 |
| The engine speaks as `unlit` where a person, agent or repository sees text; no other word changes. | P3 §5, lines 112-116 |
| Tests reshaped to this repository's tiers, no private names, nothing skipped; the runner's tests use a fake `AgentLauncher`. | P3 §7, lines 177-181; M4 §6, lines 118-119; M4 §7, lines 128-131 |
| No test waits on or asserts the wall clock: the clock and the sleeper are injected and the tests count the pauses. | M4 §6, lines 120-122; `CLAUDE.md` (the audit, `test_no_wall_clock.py`) |
| One map row per `am` test; every `Findings` entry ends with what closes it; a step's seam cases replayed by its card. | M4 §7, lines 128-136 |
| S4 runs before S6: the bridge, the walk, compile and the engine do not exist when this card runs. | M4 §8, lines 149-151 |
| Gates `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` green; no `#` comments; contract-only docstrings; never loosen a guard, the profile, a gate or an existing test. | `CLAUDE.md` |

## 3. What exists and is reused, not redone

- `workflow/application/services/agent_runner.py`: `AgentRunnerService(*, roles, launcher, journal, attempts, gates,
  clock, settings)` with `run(phase, context, rendered)` and `warnings`. Its loop has `if verdict.limit is not None:
  break` (the line this card replaces) and `except JournalBusy: raise` ahead of `except Exception`.
- `workflow/domain/dispatch.py`: `RunnerSettings` (frozen dataclass), `Verdict` (with `limit: LimitHit | None`),
  `ProcessEnd`, `DEFAULT_TIMEOUT`.
- `workflow/domain/errors.py`: `LimitWaitInterrupted(phase)` (defined, unused today), `AgentPhaseFailed`, `JournalBusy`,
  `EngineError`.
- `workflow/domain/journal.py`: `PhaseRecord`, `AttemptRecord`, `PhaseStatus`, `AttemptStatus`.
- `AttemptService.read_result(result_path, model)` (with `model None` it is `ok` and reads nothing);
  `GateEvaluationService.evaluate(phase, values, warnings)` (`pass`, `warn`, `fail`, `broken`);
  `logic/binding.gate_values`; `logic/dispatch.broken_gate_message`.
- `kernel/time.py` `Clock`; `kernel/limits.py` `LimitHit(kind, resets_at, raw)`; `kernel/stop.py` `StopSignal`
  (`triggered`); `infra/sleeper.py` `sleep(seconds)` (imported as `system_sleep` by `harness/adapters/process_lock.py`
  and `runstore/adapters/sleeping_polls.py`).
- Fakes: `FakeAgentLauncher(files, results, ends, names)` (the last end repeats), `FakeDispatchFiles`, `FakeRoleFiles`,
  `FakeClock(now)` (fixed, counts `reads`); the journal is `Mock(spec=PhaseJournal)`.
- The profile's dead-code guard here is `{untested: true}` (`architecture/unlit/unlit.yaml:387`): it checks ports and
  fakes, not public names only the tests use, so `adopt` and `turn_allowance` may land before their production callers.

## 4. Calls made here (the maintainer may overrule)

1. **The limit settings are fields of `RunnerSettings`**, defaulted: `max_limit_wait_hours: float = 0.0`,
   `limit_margin: float = LIMIT_MARGIN`, `unknown_reset_backoff: float = UNKNOWN_RESET_BACKOFF`,
   `poll_interval: float = LIMIT_POLL`. Existing constructions keep working; the cap's default is `am`'s
   (`DEFAULT_MAX_LIMIT_WAIT_HOURS = 0`, and `runs`' `max_limit_wait_hours` default `0.0`).
2. **The constants live in `domain/dispatch.py`**, next to `DEFAULT_TIMEOUT`, because `RunnerSettings` defaults to
   them and `domain/` cannot import `logic/`.
3. **Three ports land here, each named by the runner:** `Sleeper` (`sleep(seconds)`), `StopCheck`
   (`stop_requested() -> bool`) and `RecordedRuns` (`read(run_id) -> RecordedRun`). They are required keyword
   arguments of `AgentRunnerService` (`sleeper`, `stop`, `recorded`): a default would hide missing wiring.
4. **Two tiny adapters land here**: `SystemSleeper` over `infra/sleeper.py` and `SignalStopCheck` over a
   `kernel.stop.StopSignal`. Handing the runner the running subtask's signal is the runtime's wiring (Finding, section
   8). `RecordedRuns` gets no adapter here: reading a run's events needs a `runstore` contract read that does not exist,
   the same gap as `PhaseJournal`'s; card `ce03275f` (03.4.6.4) lands both adapters.
5. **`am`'s `_recorded_phase` stays a pure rule.** The port answers a run as a flat, ordered list of recorded
   subtasks (each with its story, card and phases with attempts); `logic/adoption.recorded_phase` searches it the way
   `am` searches its run tree, under whichever story holds the card. The adapter only translates.
6. **An unreadable source run is a domain error**, `RecordedRunUnreadable(reason)`, which the port raises where `am`
   caught `JournalError` and pydantic's `ValidationError`. The port's contract says `reason` names the failure as
   `"<class>: <text>"`, so the decline text stays `am`'s: `its events cannot be read: <class>: <text>`.
7. **`adopt` is a method of `AgentRunnerService`**, as in `am`: it shares the runner's `warnings`, journal, attempts,
   gates, clock and settings.
8. **The stop check is a port, not a lookup of the running subtask** (one deviation, section 9).

## 5. Observable behaviour

### 5.1 New values in `workflow/domain/`

`domain/dispatch.py`:

| Name | Value | Contract |
|---|---|---|
| `MAX_LIMIT_WAITS` | `6` | usage-limit waits one phase call accepts before escalating |
| `LIMIT_MARGIN` | `60.0` | seconds past a stated reset the phase waits before dispatching again |
| `UNKNOWN_RESET_BACKOFF` | `900.0` | seconds waited when a limit hit names no reset time |
| `UNKNOWN_RESET_RETRIES` | `4` | waits a phase call spends on limit hits with no reset time |
| `LIMIT_POLL` | `5.0` | longest sleep slice of a limit wait; a stop is noticed between slices |

- `RunnerSettings` gains the four defaulted fields of call 1, after the existing ones; its docstring states them
  (`max_limit_wait_hours` is the longest wait for a reset, in hours; 0 never waits).
- `Adopted`: frozen dataclass `result: Any`, `attempt: int`, `source_run: str`; two with the same fields are equal.

`domain/journal.py`:

- `RecordedPhase`: frozen dataclass `phase: PhaseRecord`, `attempts: tuple[AttemptRecord, ...]` (the attempts with the
  statuses the run's events last recorded).
- `RecordedSubtask`: frozen dataclass `story_id: str`, `card_id: str`, `phases: tuple[RecordedPhase, ...]`.
- `RecordedRun`: frozen dataclass `run_id: str`, `subtasks: tuple[RecordedSubtask, ...]`, in story order, then subtask
  order within a story.
- `PhaseRecord`'s docstring: `detail` says why a `failed` phase failed, or, on a `started` phase, what it waits for (a
  usage-limit reset or an interrupted wait); `None` otherwise.

`domain/errors.py`:

- `RecordedRunUnreadable(RuntimeError)`: `reason: str`; `str(error) == reason`.

### 5.2 Pure rules

`application/logic/limit_wait.py`:

- `limit_deadline(hit: LimitHit, waits: int, unknown_waits: int, now: datetime, settings: RunnerSettings) ->
  tuple[datetime | None, str]`. `waits` and `unknown_waits` already count this hit. With
  `prefix = f"usage limit hit ({hit.kind}, {reset}): {hit.raw}"`, `reset` being `reset time unknown` or
  `resets at {hit.resets_at.isoformat()}`, in this order:
  1. `settings.max_limit_wait_hours <= 0` → `(None, f"{prefix}; waiting is disabled (--max-limit-wait 0)")`;
  2. `waits > MAX_LIMIT_WAITS` or `unknown_waits > UNKNOWN_RESET_RETRIES` →
     `(None, f"{prefix}; the limit was still hit after {waits - 1} waits")`;
  3. no reset → `(now + unknown_reset_backoff seconds, "")`;
  4. `until = resets_at + limit_margin seconds`; if `(until - now)` is more than `cap * 3600` seconds →
     `(None, f"{prefix}; that is {away_hours:.1f}h away, over --max-limit-wait {cap:g}h")`; exactly the cap still waits;
  5. otherwise `(until, "")`. A reset already past gives an `until` at or before `now`.
  `--max-limit-wait` is a flag name and stays as it is.
- `turn_allowance(settings: RunnerSettings) -> float`: `0.0` when the cap is `<= 0`; otherwise
  `MAX_LIMIT_WAITS * (max(cap * 3600, unknown_reset_backoff) + limit_margin)`.
- The texts, as functions or constants of this file: `waiting_detail(until, kind)` →
  `f"waiting for usage limit reset at {until.isoformat()} ({kind} limit)"`; `INTERRUPTED_DETAIL =
  "usage-limit wait interrupted by a stop request"`; `waited_warning(phase, n, kind, until)` →
  `f"phase {phase!r}: attempt {n} hit the {kind} usage limit; waited until {until.isoformat()} and dispatched again"`.

`application/logic/adoption.py`:

- `recorded_phase(run: RecordedRun, card_id: str, phase_name: str) -> RecordedPhase | None`: the first phase named
  `phase_name` of the first subtask with `card_id`, searching every subtask in order, whatever its story; `None` when
  none.
- `adoptable_attempt(attempts, floor: int) -> AttemptRecord | None`: among attempts with `n > floor` and status `ok`,
  the one with the highest `n`; `None` when none. A `started` attempt (orphaned) or any other status never qualifies.
- `reused_warning(phase, n, source_run)` →
  `f"phase {phase!r} was not dispatched again: attempt {n} of run {source_run} had already succeeded (result reused)"`;
  `declined_warning(phase, n, source_run, why)` with `n: int | None` →
  `f"phase {phase!r}: attempt {'?' if n is None else n} of run {source_run} was not reused ({why}); dispatching again"`.

### 5.3 Ports

- `application/ports/sleeper.py` `Sleeper`: `sleep(seconds: float) -> None`, blocks the caller for `seconds`.
- `application/ports/stop_check.py` `StopCheck`: `stop_requested() -> bool`, whether a stop was asked for the work the
  runner is doing; asking twice may answer differently.
- `application/ports/recorded_runs.py` `RecordedRuns`: `read(run_id: str) -> RecordedRun`, the run's recorded subtasks,
  phases and attempts as its events last recorded them (never a projection). `RecordedRunUnreadable` when the run's
  records cannot be read, including a run with no events, its `reason` naming the failure as `"<class>: <text>"`.

### 5.4 Adapters

- `adapters/system_sleeper.py` `SystemSleeper(sleep: Callable[[float], None] = system_sleep)`: `sleep(seconds)` calls
  the given callable with `seconds`.
- `adapters/signal_stop_check.py` `SignalStopCheck(signal: StopSignal)`: `stop_requested()` is `signal.triggered`.

### 5.5 The limit wait in `AgentRunnerService.run`

`__init__` gains required keyword arguments `sleeper: Sleeper`, `stop: StopCheck`, `recorded: RecordedRuns`. Within one
`run` call, `waits` and `unknown_waits` start at 0. When an attempt's verdict carries a `limit` (only a failing exit
can; `exit_verdict` decides that):

1. `waits += 1`; `unknown_waits += 1` when `limit.resets_at is None`.
2. `until, refusal = limit_deadline(limit, waits, unknown_waits, clock.now(), settings)`.
3. `until is None` → the phase ends as any terminal failure does: recorded `failed` with `refusal` as its detail, and
   `AgentPhaseFailed(phase, outcome="harness_error", detail=refusal, result=None)` is raised. Nothing is slept.
4. Otherwise the wait: the phase is recorded `started` (the original `started_at`, `ended_at None`) with detail
   `waiting_detail(until, limit.kind)`; then, repeatedly: `remaining = until - clock.now()`; at `remaining <= 0` the
   wait ends; else if `stop.stop_requested()` the phase is recorded `started` with `INTERRUPTED_DETAIL` and
   `LimitWaitInterrupted(phase.name)` is raised; else `sleeper.sleep(min(settings.poll_interval, remaining seconds))`.
   After the wait the phase is recorded `started` with detail `None`.
5. `waited_warning(phase.name, n, limit.kind, until)` is appended to `warnings`; the next attempt is dispatched with
   the same feedback as before. The retry budget (`counted`) and the free redispatch (`redispatched`) are untouched.

`LimitWaitInterrupted` propagates out of `run` with nothing more recorded (a clause ahead of `except Exception`, next
to `JournalBusy`): the phase stays `started`, never `failed`. The attempt that hit the limit is recorded
`harness_error`, as now. A verdict with no `limit` takes the existing paths unchanged. The `run` docstring replaces "or a
usage-limit hit ends the phase at once" with the waits above.

### 5.6 `AgentRunnerService.adopt`

`adopt(phase: AgentPhase, context: Mapping[str, Any], *, source_run: str, floor: int) -> Adopted | None`:

1. `recorded.read(source_run)`; on `RecordedRunUnreadable` → decline with `n None` and
   `why = f"its events cannot be read: {error.reason}"`.
2. `recorded_phase(run, settings.card_id, phase.name)`; `None` → return `None`, no warning, nothing written.
3. `adoptable_attempt(found.attempts, floor)`; `None` → return `None`, no warning, nothing written.
4. `verdict = attempts.read_result(None if phase.result is None else attempt.result_path, phase.result)`; not `ok` →
   decline with `attempt.n` and `verdict.detail or verdict.status`.
5. `gates.evaluate(phase, gate_values(context, phase.name, verdict.result), warnings)`: `fail` → decline with the
   failure's `message`; `broken` → decline with `broken_gate_message(phase.name, detail)`. A gate's `warn` is appended
   to `warnings` and does not stop the adoption. An `EngineError` from binding a gate propagates, nothing recorded.
6. Adoption: the phase is recorded in the current run (`settings.story_id`, `settings.card_id`) as
   `PhaseRecord(phase.name, "agent", "done", found.phase.started_at, clock.now(), None)`; then
   `reused_warning(phase.name, attempt.n, source_run)` is appended; `Adopted(verdict.result, attempt.n, source_run)` is
   returned. No attempt is recorded, nothing is launched, no attempt folder is opened. A `JournalBusy` (or any error)
   from that record propagates and no warning is appended.

A decline appends `declined_warning(...)`, records nothing, launches nothing and returns `None`.

## 6. Placement (checked with `uv run xarch where`; the planner re-runs it before creating each file)

| Path | Part | Test |
|---|---|---|
| `unlit/modules/workflow/application/logic/limit_wait.py` | logic | unit: `tests/modules/workflow/application/logic/test_limit_wait.py` |
| `unlit/modules/workflow/application/logic/adoption.py` | logic | unit: `tests/modules/workflow/application/logic/test_adoption.py` |
| `unlit/modules/workflow/application/ports/sleeper.py` | ports | integration: `tests/modules/workflow/application/ports/test_sleeper.py` |
| `unlit/modules/workflow/application/ports/stop_check.py` | ports | integration: `tests/modules/workflow/application/ports/test_stop_check.py` |
| `unlit/modules/workflow/application/ports/recorded_runs.py` | ports | integration: `tests/modules/workflow/application/ports/test_recorded_runs.py` |
| `unlit/modules/workflow/adapters/system_sleeper.py` | adapters | unit: `tests/modules/workflow/adapters/test_system_sleeper.py` |
| `unlit/modules/workflow/adapters/signal_stop_check.py` | adapters | unit: `tests/modules/workflow/adapters/test_signal_stop_check.py` |
| `unlit/modules/workflow/application/services/agent_runner.py` (edited) | services | integration: `tests/modules/workflow/application/services/test_agent_runner.py` |
| additions to `domain/dispatch.py`, `domain/journal.py`, `domain/errors.py` | domain | `tests/modules/workflow/domain/test_dispatch.py` and the tests above |
| `tests/fakes/fake_sleeper.py`, `fake_stop_check.py`, `fake_recorded_runs.py`; `fake_clock.py` (edited) | fakes | |

`application/logic/` and `ports/` may not read the clock: `limit_deadline` takes `now`; the service reads it.

## 7. Tests

`R` is `tests/modules/workflow/application/services/test_agent_runner.py`, its rig extended (below). No test reads or
asserts the wall clock or sleeps for real: time moves only when `FakeSleeper` advances `FakeClock`, and the tests
assert the sleeps it recorded and the fake clock's reading.

### 7.1 Fakes

- `FakeClock` gains `advance(seconds: float)`, which moves `now` forward. `now()` and `reads` are unchanged, so every
  existing use keeps its meaning.
- `FakeSleeper(clock: FakeClock | None = None)`: `sleep(seconds)` appends to `sleeps` and advances `clock` when given.
- `FakeStopCheck(answers: Sequence[bool] = (False,))`: each `stop_requested()` answers the next answer, the last one
  repeating; `calls` counts them.
- `FakeRecordedRuns(runs: Mapping[str, RecordedRun | RecordedRunUnreadable])`: `read(run_id)` appends to `calls`,
  answers the run or raises the error; an unknown id raises `RecordedRunUnreadable(f"LookupError: run {run_id!r} has no
  events")`.
- `a_rig` gains `clock`, `sleeper`, `stop` and `recorded` keywords defaulting to `FakeClock(NOW)`, a `FakeSleeper` over
  that clock, `FakeStopCheck()` and `FakeRecordedRuns({})`, and returns them on `Rig`. `LIMITED` keeps its value.

The constants the rows use: `WAITING = replace(SETTINGS, max_limit_wait_hours=8)`; `SESSION_RESET = NOW + 1h30m`;
`LATER_RESET = NOW + 4h`; `WEEKLY_RESET = NOW + 2 days`; `limited(kind, resets_at)` builds
`ProcessEnd(1, False, 1.25, LimitHit(kind, resets_at, f"LIMIT {kind}"))`; `UNTIL = SESSION_RESET + 60s`.

### 7.2 Unit: `tests/modules/workflow/application/logic/test_limit_wait.py`

- `test_limit_deadline` (one row per case, each with an `id`, asserting the exact pair): a cap of 0 with a known
  reset; a cap of 0 with no reset; the seventh known-reset hit (`waits 7`) names 6 waits; the fifth unknown hit
  (`unknown_waits 5`) names 4 waits; an unknown reset backs off 900 s from `now`; a known reset within the cap is the
  reset plus 60 s; a reset beyond the cap names the hours (`48.0h`) and the cap (`8h`); a cap of `1.6` is shown `1.6h`;
  a reset exactly at the cap still waits; the margin and the backoff come from the settings (`limit_margin=0`,
  `unknown_reset_backoff=30`); a reset already past is returned as it is.
- `test_turn_allowance`: cap 2 → `6 * (7200 + 60)`; cap 0 → `0`; cap `0.1` (360 s, under the backoff) →
  `6 * (900 + 60)`.
- `test_the_texts`: `waiting_detail`, `INTERRUPTED_DETAIL`, `waited_warning`, each the exact string.

### 7.3 Unit: `tests/modules/workflow/application/logic/test_adoption.py`

- `test_recorded_phase`: the card under the second story is found; the first subtask with the card wins; a phase name
  never recorded is `None`; a card never recorded is `None`; an empty run is `None`.
- `test_adoptable_attempt`: the highest `ok` above floor 0 and floor 1; nothing above floor 2; a `started` attempt with
  the highest number is passed over; `harness_error`, `schema_invalid`, `gate_failed` never qualify; no attempts.
- `test_the_warnings`: `reused_warning`, `declined_warning` with a number and with `None` (`?`), exact strings.

### 7.4 Integration: `R` (usage-limit waits)

- `test_a_limit_hit_waits_for_the_reset_then_dispatches_again`: ends `(limited("session", SESSION_RESET), CLEAN)`,
  `WAITING`: returns `PRODUCED`; 2 launches; `clock.now() == UNTIL`; every sleep `<= LIMIT_POLL` and their sum is 5460;
  attempts `[(1, S), (1, HE), (2, S), (2, OK)]`; `warnings == [waited_warning("explore", 1, "session", UNTIL)]`, no
  "dispatching once more".
- `test_the_limit_wait_is_recorded_on_the_phase`: same input; the phase records' `(status, detail)` are
  `[(started, None), (started, waiting_detail(UNTIL, "session")), (started, None), (done, None)]`, all with
  `started_at NOW`.
- `test_limit_waits` (table, output: result, launch count, sum of sleeps, final fake-clock reading):
  `a limit hit spends neither the retry budget nor the free redispatch` (ends: session limit, `EXIT_3`, later limit,
  `CLEAN`; four launches, `PRODUCED`, with a phase whose `retry` is `None`, so any spent budget would fail it);
  `a cap above the wait still waits` (cap `1.6`); `an unknown reset backs off a fixed time` (clock `NOW + 900 s`);
  `a reset already past dispatches again without sleeping` (reset `NOW - 1h`: no sleeps, 2 launches).
- `test_a_limit_hit_escalates` (table, output: `AgentPhaseFailed` outcome and exact detail, launches, sleeps, last
  phase status): `a reset beyond the cap escalates naming the reset time` (weekly, `WAITING`; detail
  `usage limit hit (weekly, resets at <WEEKLY_RESET iso>): LIMIT weekly; that is 48.0h away, over --max-limit-wait
  8h`); `a cap of zero never waits`; `by default a limit hit escalates at once` (`SETTINGS`, ends session limit then
  `CLEAN`: one launch, detail starting `usage limit hit (session, resets at`, no `harness exited`);
  `an unknown reset that keeps coming back escalates` (5 launches, `after 4 waits`, sleeps sum 3600);
  `a limit hit after six waits escalates` (reset already past every time: 7 launches, `after 6 waits`). Each: outcome
  `harness_error`, last phase record `failed` with that detail.
- `test_a_harness_without_limit_reporting_keeps_the_ordinary_harness_error_path`: `WAITING`, ends `(EXIT_3, CLEAN)`:
  returns, and the "dispatching once more" warning is there; no sleeps.
- `test_a_stop_interrupts_the_wait` (table): `a stop during the wait interrupts it without failing the phase` (answers
  `F, F, F, T`: 3 sleeps) and `a stop already requested interrupts before any sleep` (answers `T`: 0 sleeps). Each:
  `LimitWaitInterrupted` with `phase == "explore"`; 1 launch; the last phase record is `started` with
  `INTERRUPTED_DETAIL`; no `failed` record; attempts `[(1, S), (1, HE)]`.
- The existing row `R::test_the_redispatch[a usage-limit hit is never redispatched]` now expects the detail
  `usage limit hit (session, reset time unknown): You've hit your session limit; waiting is disabled
  (--max-limit-wait 0)`; its attempts and warnings are unchanged. That row is made stricter, not looser.

### 7.5 Integration: `R` (adoption)

The source is `FakeRecordedRuns({"r0": run})` with `run` holding the card `CARD_ID` under story `STORY` (or another
story where the row says so), phase `explore` started at `RECORDED_START = NOW - 1 day`, and attempts whose result
files sit in `FakeDispatchFiles` at `/data/unlit/runs/r0/<card>/explore.<n>/result.json`.

- `test_adopt` (table; output: the return value, launch count, the journal's phase records, its attempt records, the
  warnings): `the recorded result is returned without dispatching` (`Adopted(PRODUCED, 1, "r0")`, one record
  `PhaseRecord("explore", "agent", "done", RECORDED_START, NOW, None)` under `(STORY, CARD_ID)`, no attempt record,
  `[reused_warning]`); `the highest ok attempt above floor 0`, `... above floor 1` (both attempt 2), `nothing above
  floor 2` (`None`); `an attempt at or below the floor is not adopted`; `an orphaned started attempt is never adopted`
  (a valid file on disk); `a harness_error attempt is never adopted`; `a phase the source run never recorded adopts
  nothing`; `a card the source run never recorded adopts nothing`; `the card under another story is adopted` (recorded
  under the current `STORY`); `a phase without a result model adopts None` (`spec_phase()`; no file read);
  `a gate warning does not stop the adoption` (warnings: the gate's, then the reuse). Every `None` row: no warning, no
  record, no launch.
- `test_adopt_declines` (table; output: `None`, the one warning exactly, no record, no launch): `a deleted result
  declines` (`no_file`-style detail), `a result that is not JSON declines`, `a result the model refuses declines`,
  `a gate that fails now declines` (`BLOCKED`), `a gate that raises now declines` (`RAISED`, never an exception),
  `an unreadable source run declines` (`attempt ?`, `its events cannot be read: <reason>`), `a source run with no
  events declines` (the fake's unknown id).
- `test_adopt_propagates` (table): an unbindable gate raises `EngineError`, nothing recorded; a `JournalBusy` on the
  `done` record propagates and no reuse warning is appended.

### 7.6 Domain, ports and adapters

- `tests/modules/workflow/domain/test_dispatch.py`: `test_adopted_is_a_frozen_plain_value` (fields, equality,
  `FrozenInstanceError`); `test_the_runner_settings_limit_defaults`; the recorded values are frozen (one test).
- `tests/modules/workflow/application/ports/test_sleeper.py`, `test_stop_check.py`, `test_recorded_runs.py`: each
  fake against its port in the shape of `test_agent_launcher.py` (typed as the port): sleeps are recorded and advance a
  given clock; answers are scripted and the last repeats; a known run is answered, a scripted error raised, an unknown
  id raises with a `"<class>: <text>"` reason, calls are recorded.
- `tests/modules/workflow/adapters/test_system_sleeper.py`: `sleep(2.5)` forwards `2.5` to an injected callable;
  nothing really sleeps.
- `tests/modules/workflow/adapters/test_signal_stop_check.py`: a fresh signal answers `False`; after
  `request("pause")`, after `request("cancel")` and after `trigger(story)` it answers `True`.

## 8. Test map: `docs/project/engine-test-map/test_dispatch.md` (edited)

No table row of the file (`Where each name went`, `Tests`, `Added`) names a card of milestone 4 when this card is
done: `` grep -n '^|' docs/project/engine-test-map/test_dispatch.md | grep -E 'card `|03\.4\.' `` prints nothing. Findings may still end with `Closed by card ...`, which the
findings meta-test requires.

### 8.1 Rows

Aliases added to the `Tests` heading: `W` is `tests/modules/workflow/application/logic/test_limit_wait.py`, `P`
`tests/modules/workflow/application/logic/test_adoption.py`.

| `am` test | verdict | target / reason |
|---|---|---|
| `:2494` | reshaped | `R::test_adopt[the recorded result is returned without dispatching]` |
| `:2508` | moved | `D::test_adopted_is_a_frozen_plain_value` |
| `:2516` | reshaped | `R::test_adopt[an attempt at or below the floor is not adopted]`, `P::test_adoptable_attempt` |
| `:2526` | reshaped | `R::test_adopt[an orphaned started attempt ..., a harness_error attempt ...]` |
| `:2560[3]` | reshaped | `R::test_adopt_declines[a deleted result ..., a result that is not JSON ..., a result the model refuses ...]` |
| `:2583`, `:2596` | reshaped | `R::test_adopt_declines[a gate that fails now declines]`, `[a gate that raises now declines]` |
| `:2613` | left | reading a run's events, never a projection, is the `RecordedRuns` adapter's (Finding) |
| `:2624` | reshaped | `R::test_adopt[the recorded result is returned without dispatching]`: the source is a port argument, nothing is copied (no attempt record) |
| `:2650` | reshaped | `R::test_adopt[the card under another story is adopted]`, `P::test_recorded_phase` |
| `:2668` | reshaped | `R::test_adopt[a phase the source run never recorded ..., a card the source run never recorded ...]` |
| `:2688` | reshaped | `R::test_adopt[the highest ok attempt above floor 0, ... floor 1, nothing above floor 2]` |
| `:2707`, `:2741`, `:2760` | left | names `R::test_adopt_declines[an unreadable source run declines, a source run with no events declines]`, which proves the decline; turning those events into `RecordedRunUnreadable` is the adapter's (Finding) |
| `:2727` | reshaped | `R::test_adopt[a phase without a result model adopts None]` |
| `:2776` | left | shedding retired usage keys while reading events is the adapter's (Finding); `runstore` already sheds them (`test_store.md`, `:705`) |
| `:2811` | reshaped | `R::test_adopt[the recorded result is returned without dispatching]` (the record carries `RECORDED_START` and `NOW`) |
| `:2921` | reshaped | `R::test_a_limit_hit_waits_for_the_reset_then_dispatches_again`, `R::test_the_limit_wait_is_recorded_on_the_phase` |
| `:2942`, `:2988`, `:2998` | reshaped | `R::test_limit_waits[...]` by id |
| `:2958`, `:2974`, `:3007`, `:3088` | reshaped | `R::test_a_limit_hit_escalates[...]` by id; `:3088` also `D::test_the_runner_settings_limit_defaults` (the default cap is 0) |
| `:3017` | reshaped | `R::test_a_stop_interrupts_the_wait[a stop during the wait ...]` |
| `:3044` | reshaped | `R::test_a_stop_interrupts_the_wait[a stop already requested ...]`, `tests/modules/workflow/adapters/test_signal_stop_check.py::test_stop_requested`; that the runner is given the running subtask's signal is wiring (Finding) |
| `:3060` | reshaped | `W::test_turn_allowance` |
| `:3109` | reshaped | `R::test_a_harness_without_limit_reporting_keeps_the_ordinary_harness_error_path` |
| `:3120`, `:3139` | left | the runner is built by the run commands, milestone 5 |

Rows that name a milestone-4 card today, reworded without it: `:1173`, `:1961` ("the runner is built by the run
commands, milestone 5"); `:2350`, `:2378` ("... cancelling a running attempt is the bridge's (Finding 9)"). The
`Where each name went` rows: `AgentRunner.turn_allowance` → `turn_allowance` in `logic/limit_wait.py`; `Adopted` →
`domain/dispatch.py`; `_recorded_phase` → `recorded_phase` in `logic/adoption.py` over the `RecordedRuns` port; the
five constants → `domain/dispatch.py`; the runner's limit fields → `RunnerSettings`; `sleeper` → the `Sleeper` port
(`SystemSleeper`, `FakeSleeper`); `stop_requested` → the `StopCheck` port (`SignalStopCheck`, `FakeStopCheck`);
`_limit_deadline` → `limit_deadline`; `_wait_out`, `_stopped`, `adopt`, `_decline` → `AgentRunnerService`; `Clock`,
`_utcnow` → `kernel/time.py` `Clock`, injected; `store.replay_events` (as `adopt` uses it) → `RecordedRuns.read`;
`JournalError`, `ValidationError` (as `adopt` catches them) → `RecordedRunUnreadable`.

The count line is recounted (expected: 122 mapped, 16 `left`, of 138); an `## Added` section lists the `added` tests
(sections 7.2, 7.3, 7.6, the `added` rows of 7.4 and 7.5: six-waits escalation, reset already past, gate warning
during adoption, propagation).

### 8.2 Findings

The file's current Findings 6 (`Adopted` is not brought) and 8 (a usage-limit hit ends the phase at once) are both
"Closed by card `cc440b98`" and are closed by this card's work, so they are rewritten in place (keeping their numbers,
which other text refers to) as the two entries below; the two new entries are numbered 10 and 11, after the existing
Finding 9, which is left as it is. No entry keeps stale text about `Adopted` being unbrought or a limit ending the phase
at once.

- Finding 6 is rewritten: **`adopt` reads another run through the `RecordedRuns` port, which has no adapter yet**;
  reading the events (not a projection), an empty or undecodable run as `RecordedRunUnreadable` with a
  `"<class>: <text>"` reason, and retired usage keys are the adapter's. Closed by card `ce03275f` (03.4.6.4).
- Finding 8 is rewritten: **The runner is given its sleeper and stop check**; `SystemSleeper` and `SignalStopCheck`
  exist, and handing the runner the running subtask's `StopSignal` is the runtime's wiring. Closed by card `e12a99f9`
  (03.4.6.7).
- New: **`turn_allowance` has no caller yet**; growing a turn's timeout by it is compile's. Closed by card `5334e07d`
  (03.4.6.6).
- New: **`adopt` has no caller, in `am` as in `unlit`**: nothing in `am` at `74cc2a0` calls `AgentRunner.adopt`;
  whether resume adopts recorded phases is open. Milestone 4, the maintainer's call.

### 8.3 No seam file

`tests/scenario/recordings/seams/steps.json` has no dispatch, limit or adoption call; no `steps_seam_*.md` is written.

## 9. Deviation (`docs/project/engine-deviations.md`, one section)

**"A limit wait asks a stop check it is given"**: `am`: `AgentRunner.stop_requested` defaults to `None`, and then the
wait reads `runtime.state.current_run`'s `StopSignal`. `unlit`: the runner is always given a `StopCheck`;
`SignalStopCheck` answers a `StopSignal`'s `triggered`. Differs from `am`'s `test_dispatch.py:3044`; the pins are
`R::test_a_stop_interrupts_the_wait` and `test_signal_stop_check.py`. Commit: the card's. Milestone 5: the replay need
expect nothing.

No other deviation is decided. Kept as `am` has them, and noted here so the planner does not "fix" them: a wait whose
`until` is already past still writes its two `started` records; a stop that arrives when `remaining <= 0` is not seen
before the next dispatch; the clock is read once for the adoption's `ended_at` (`am` reads it for `started_at or now`
too, but `PhaseRecord.started_at` is never `None`).

## 10. Out of scope

- The `RecordedRuns` adapter and the `runstore` contract read it needs; the `PhaseJournal` adapter: card `ce03275f`
  (03.4.6.4).
- Building the runner with `SystemSleeper`, a `SignalStopCheck` over the running subtask's signal and the recorded-runs
  adapter; restoring a run's recorded `max_limit_wait_hours` (`am`'s `default_runner_factory`): card `e12a99f9`
  (03.4.6.7) and milestone 5's run commands.
- Calling `turn_allowance` to grow a turn's timeout: card `5334e07d` (03.4.6.6).
- Calling `adopt` from a resume: card `6215a331` (03.4.6.8), or the maintainer's call (section 8.2).
- The `--max-limit-wait` flag and `unlit.toml` setting: milestone 5.
- The README's milestone 4 count table: card `b71967cd` (03.4.7.1).
- Any change to `tests/scenario/` or the `am` checkout.

## 11. Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, green at the end of the card and after each
task of the plan. The meta-tests in `tests/architecture/` (map rows name real tests, findings name their closing, no
wall clock) are part of the first. Long waits in the tests (1092 slices of 5 s) run in microseconds: only fake time
moves.

## 12. Risk

The ports land with fakes and two adapters; `xarch check --strict` must find every new Protocol named by
`agent_runner.py` and every new fake named by a test (run it after the task that adds them). Adding three required
arguments to `AgentRunnerService` touches the rig of `test_agent_runner.py` only (`a_rig`); no existing assertion is
loosened. A suggested task order, each leaving the gates green: domain values and constants; `limit_wait` and
`adoption` rules; ports, fakes, adapters and their tests; the runner's wait and `adopt` with their tests and the
edited redispatch row; the map, the findings and the deviation.

---

# 03.4.4.4 workflow: usage-limit waits and adopting a recorded phase — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `AgentRunnerService` waits out a usage limit (or escalates with a reason) instead of failing at once, can
adopt another run's recorded `ok` attempt instead of dispatching, and `turn_allowance` exists as a pure rule; all proved
over fakes, with fake time only, and `test_dispatch.md` names no milestone-4 card.

**Architecture:** New domain values (five constants and four `RunnerSettings` fields, `Adopted`, `RecordedPhase`,
`RecordedSubtask`, `RecordedRun`, `RecordedRunUnreadable`); two pure-rule files (`logic/limit_wait.py`,
`logic/adoption.py`); three ports (`Sleeper`, `StopCheck`, `RecordedRuns`) with fakes, and one adapter
(`SystemSleeper`); the runner gains three required keyword arguments, the wait inside `run`, and `adopt`. Then the test
map, its findings and one deviation.

**Tech Stack:** Python 3.13, pytest, `unittest.mock.Mock(spec=...)`, ruff, xarch (`uv run xarch where`,
`uv run xarch check --strict`).

**Spec:** `docs/superpowers/specs/03-4-4-4-workflow-usage-cc440b98.md` (copied in full above).

## Calls made by the planner

1. **`SignalStopCheck` lands in this card, as the spec says.** The profile's `parts.adapters.imports.must` is met
   (`uv run xarch check --strict` was run on `signal_stop_check.py` with its unit test: no violation; without the test
   it reports only the `guards.dead-code.untested` weak finding), so no import is added to get past a rule. Its test
   is `tests/modules/workflow/adapters/test_signal_stop_check.py`. Handing the runner the running subtask's signal
   stays the runtime wiring's job (card `e12a99f9`).
2. **`recorded_phase` keeps `am`'s search**: it returns the first phase of that name among *all* subtasks carrying the
   card, in order, so a first subtask of the card that lacks the phase does not hide a later one that has it (a move
   reshapes layout, never behaviour). The spec's wording "the first subtask with `card_id`" is read as that; the row
   `P::test_recorded_phase[a later subtask of the card is searched when the first lacks the phase]` pins it.
3. **Extra rows beyond the spec's list**, each pinning a boundary (see Review Focus): `W::test_limit_deadline[the sixth
   known-reset hit still waits, a reset whose margin crosses the cap escalates]`, `W::test_turn_allowance[a negative
   cap]`, `P::test_recorded_phase[the phase is found among the card's phases, a later subtask ...]`,
   `P::test_adoptable_attempt[the highest number wins in any order]`. `R::test_adopt` also asserts the source run is
   read exactly once.
4. **The runner's limit failure keeps `verdict.result`**: a limit verdict comes from `exit_verdict`, whose `result` is
   always `None`, so `AgentPhaseFailed(..., result=verdict.result)` carries `None` as the spec asks; the escalation
   table asserts it.

The planner applied every code block below to a scratch worktree of this branch's head (`3186ca1`): `uv run pytest -q`
passed (8120 tests), `uv run ruff check` passed, `uv run xarch check --strict` reported no violation, and after Task 7
the two map meta-tests passed, the grep of spec §8 printed nothing, and the row count was 122 mapped, 16 `left`, 138.

## Global Constraints

- Gates, all green after every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`. The full
  suite takes about 2.5 minutes; run it as `timeout 600 uv run pytest -q`.
- No `#` comments in `unlit/` or `tests/` (`# noqa`, `# type: ignore`, `# pragma:` excepted). Docstrings state the
  contract only: never history, implementation, or a comparison with `am`.
- No test reads, waits on or asserts the wall clock: time moves only when `FakeSleeper` advances `FakeClock`. Never
  name a variable `*_seconds`, `*_duration`, `*_elapsed`, `elapsed` or `duration` and compare it with `<`/`<=` to a
  number literal in an `assert` (the `test_no_wall_clock.py` guard reads that as a budget).
- `application/logic/` and `application/ports/` never read the clock: `limit_deadline` takes `now`.
- Error and warning texts below are exact; never paraphrase them. `--max-limit-wait` is a flag name and stays.
- Every table test is one `@pytest.mark.parametrize("a, b", [pytest.param(..., id="...")])`; its body has no `if`,
  `match`, `try`, `for` or `while` statement (a comprehension is fine).
- Never touch `tests/scenario/`, `/home/mtts/Code/agent-manager-pin`, `architecture/unlit/unlit.yaml`, or any guard.
  Never loosen an existing test: the one existing row this plan edits (`R::test_the_redispatch[a usage-limit hit is
  never redispatched]`) is made stricter (an exact, longer detail).
- If `uv run xarch check --strict` reports something these steps cannot fix without loosening the profile, a guard or a
  test, stop and report it; do not move code to escape a rule.
- If `uv run ruff check` reports only import order (`I001`), run `uv run ruff check --fix` and re-run.
- Never `pkill`/`killall`; stop a stuck command with `timeout`.

## Review Focus

1. **A stated reset whose margin pushes the wait just past the cap** (reset exactly `cap` hours away): it must escalate
   naming `8.0h`, while a reset `cap` hours minus the margin away still waits. Pinned by Task 2's
   `W::test_limit_deadline[a reset whose margin crosses the cap escalates]` and `[a reset exactly at the cap still waits]`.
2. **The sixth limit hit of one call** (the last one `MAX_LIMIT_WAITS` allows): it must still wait, and only the seventh
   escalates. Pinned by Task 2's `W::test_limit_deadline[the sixth known-reset hit still waits]` and Task 5's
   `R::test_a_limit_hit_escalates[a limit hit after six waits escalates]`.
3. **A negative cap** (a mistyped `--max-limit-wait -1`): waiting is off and the turn allowance is 0, never a negative
   timeout growth. Pinned by Task 2's `W::test_turn_allowance[a negative cap]`.
4. **A source run whose attempts are recorded out of number order**: the highest number wins, not the last listed.
   Pinned by Task 3's `P::test_adoptable_attempt[the highest number wins in any order]`.
5. **A card recorded under two subtasks where the first lacks the phase**: the later subtask's phase is still found.
   Pinned by Task 3's `P::test_recorded_phase[a later subtask of the card is searched when the first lacks the phase]`.

## File structure

| File | Responsibility |
|---|---|
| `unlit/modules/workflow/domain/dispatch.py` (modify) | the five limit constants, four `RunnerSettings` fields, `Adopted` |
| `unlit/modules/workflow/domain/journal.py` (modify) | `PhaseRecord` docstring; `RecordedPhase`, `RecordedSubtask`, `RecordedRun` |
| `unlit/modules/workflow/domain/errors.py` (modify) | `RecordedRunUnreadable` |
| `unlit/modules/workflow/application/logic/limit_wait.py` (create) | `limit_deadline`, `turn_allowance`, the wait's texts |
| `unlit/modules/workflow/application/logic/adoption.py` (create) | `recorded_phase`, `adoptable_attempt`, the adoption's warnings |
| `unlit/modules/workflow/application/ports/sleeper.py` (create) | `Sleeper` |
| `unlit/modules/workflow/application/ports/stop_check.py` (create) | `StopCheck` |
| `unlit/modules/workflow/application/ports/recorded_runs.py` (create) | `RecordedRuns` |
| `unlit/modules/workflow/adapters/system_sleeper.py` (create) | `SystemSleeper` over `infra/sleeper.py` |
| `tests/fakes/fake_clock.py` (modify) | `advance(seconds)` |
| `tests/fakes/fake_sleeper.py`, `fake_stop_check.py`, `fake_recorded_runs.py` (create) | the three fakes |
| `unlit/modules/workflow/application/services/agent_runner.py` (modify) | three ports injected; the wait in `run`; `adopt` |
| tests under `tests/modules/workflow/` (create or modify, per task) | each task's tests |
| `docs/project/engine-test-map/test_dispatch.md` (modify) | rows, names, aliases, count, findings 6, 8, 10, 11, added |
| `docs/project/engine-deviations.md` (modify) | "A limit wait asks a stop check it is given" |

The planner ran `uv run xarch where` for every new path; each answer matched spec §6 (logic files tested at the unit
tier, ports at the integration tier, the adapter at the unit tier with no fakes). Re-run it before creating each file.

Abbreviations in the plan's prose: `R` is `tests/modules/workflow/application/services/test_agent_runner.py`, `D`
`tests/modules/workflow/domain/test_dispatch.py`, `W` `tests/modules/workflow/application/logic/test_limit_wait.py`, `P`
`tests/modules/workflow/application/logic/test_adoption.py`.

---

### Task 1: The domain values

**Files:**
- Modify: `unlit/modules/workflow/domain/dispatch.py`, `unlit/modules/workflow/domain/journal.py`,
  `unlit/modules/workflow/domain/errors.py`
- Test: `tests/modules/workflow/domain/test_dispatch.py`, `tests/modules/workflow/domain/test_errors.py`

**Interfaces:**
- Consumes: `PhaseRecord`, `AttemptRecord` (existing, `domain/journal.py`).
- Produces: `MAX_LIMIT_WAITS = 6`, `LIMIT_MARGIN = 60.0`, `UNKNOWN_RESET_BACKOFF = 900.0`, `UNKNOWN_RESET_RETRIES = 4`,
  `LIMIT_POLL = 5.0` (all in `domain/dispatch.py`); `RunnerSettings.max_limit_wait_hours: float = 0.0`,
  `.limit_margin: float = LIMIT_MARGIN`, `.unknown_reset_backoff: float = UNKNOWN_RESET_BACKOFF`,
  `.poll_interval: float = LIMIT_POLL`; `Adopted(result: Any, attempt: int, source_run: str)` (frozen);
  `RecordedPhase(phase: PhaseRecord, attempts: tuple[AttemptRecord, ...])`,
  `RecordedSubtask(story_id: str, card_id: str, phases: tuple[RecordedPhase, ...])`,
  `RecordedRun(run_id: str, subtasks: tuple[RecordedSubtask, ...])` (all frozen, `domain/journal.py`);
  `RecordedRunUnreadable(reason: str)`, a `RuntimeError` with `.reason` and `str(error) == reason`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/workflow/domain/test_dispatch.py`, replace the first import lines

```python
import math
from dataclasses import FrozenInstanceError
from pathlib import Path
```

with

```python
import math
from dataclasses import FrozenInstanceError
from datetime import UTC, datetime
from pathlib import Path
```

and replace the import block from `unlit.modules.workflow.domain.dispatch` with

```python
from unlit.modules.workflow.domain.dispatch import (
    DEFAULT_TIMEOUT,
    LIMIT_MARGIN,
    LIMIT_POLL,
    MAX_LIMIT_WAITS,
    STDOUT_NAME,
    UNKNOWN_RESET_BACKOFF,
    UNKNOWN_RESET_RETRIES,
    Adopted,
    Dispatch,
    HarnessAssignment,
    HarnessNames,
    RunnerSettings,
    Verdict,
)
from unlit.modules.workflow.domain.journal import PhaseRecord, RecordedPhase, RecordedRun, RecordedSubtask
```

Append at the end of the file (after `test_harness_names_compare_by_value`; `SETTINGS` is the module's existing
constant):

```python
def test_adopted_is_a_frozen_plain_value():
    adopted = Adopted({"summary": "explored"}, 2, "r0")

    assert ((adopted.result, adopted.attempt, adopted.source_run), adopted == Adopted({"summary": "explored"}, 2, "r0"),
            adopted == Adopted({"summary": "explored"}, 3, "r0")) == (({"summary": "explored"}, 2, "r0"), True, False)
    with pytest.raises(FrozenInstanceError):
        adopted.attempt = 3


def test_the_runner_settings_limit_defaults():
    assert ((SETTINGS.max_limit_wait_hours, SETTINGS.limit_margin, SETTINGS.unknown_reset_backoff, SETTINGS.poll_interval),
            (MAX_LIMIT_WAITS, LIMIT_MARGIN, UNKNOWN_RESET_BACKOFF, UNKNOWN_RESET_RETRIES, LIMIT_POLL)) == (
        (0.0, 60.0, 900.0, 5.0), (6, 60.0, 900.0, 4, 5.0))


STARTED = datetime(2026, 12, 2, 2, 7, tzinfo=UTC)
RECORDED_PHASE = RecordedPhase(PhaseRecord("explore", "agent", "done", STARTED, STARTED, None), ())
RECORDED_SUBTASK = RecordedSubtask("2143808b", "bf8e415b", (RECORDED_PHASE,))


@pytest.mark.parametrize("value, name", [
    pytest.param(RECORDED_PHASE, "attempts", id="a recorded phase"),
    pytest.param(RECORDED_SUBTASK, "phases", id="a recorded subtask"),
    pytest.param(RecordedRun("r0", (RECORDED_SUBTASK,)), "subtasks", id="a recorded run"),
])
def test_the_recorded_values_are_frozen(value, name):
    with pytest.raises(FrozenInstanceError):
        setattr(value, name, ())
```

In `tests/modules/workflow/domain/test_errors.py`, add `RecordedRunUnreadable,` to the import list from
`unlit.modules.workflow.domain.errors`, between `LimitWaitInterrupted,` and `RoleBundleError,`, and append:

```python


def test_an_unreadable_recorded_run_carries_its_reason():
    error = RecordedRunUnreadable("LookupError: run 'r0' has no events")

    assert (error.reason, str(error), isinstance(error, RuntimeError)) == (
        "LookupError: run 'r0' has no events", "LookupError: run 'r0' has no events", True)
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/domain`
Expected: collection errors, `ImportError: cannot import name 'LIMIT_MARGIN'` and `cannot import name
'RecordedRunUnreadable'`.

- [ ] **Step 3: Implement the values**

In `unlit/modules/workflow/domain/dispatch.py`, directly after

```python
DEFAULT_TIMEOUT = 1800.0
"""Seconds one attempt gets unless told otherwise."""
```

insert

```python

MAX_LIMIT_WAITS = 6
"""Usage-limit waits one phase call accepts before escalating."""

LIMIT_MARGIN = 60.0
"""Seconds past a stated reset the phase waits before dispatching again."""

UNKNOWN_RESET_BACKOFF = 900.0
"""Seconds waited when a limit hit names no reset time."""

UNKNOWN_RESET_RETRIES = 4
"""Waits a phase call spends on limit hits with no reset time."""

LIMIT_POLL = 5.0
"""Longest sleep slice of a limit wait, in seconds; a stop is noticed between slices."""
```

Replace the end of `RunnerSettings` (from the docstring's last sentence to its last field)

```python
    `None` when the run has none; `harness_timeouts` overrides it per phase name.
    """

    story_id: str
    card_id: str
    run_folder: Path
    launcher_mode: str
    harness_map: Mapping[str, HarnessAssignment] = field(default_factory=dict)
    harness_timeout: float | None = None
    harness_timeouts: Mapping[str, float] = field(default_factory=dict)
```

with

```python
    `None` when the run has none; `harness_timeouts` overrides it per phase name. `max_limit_wait_hours` is the
    longest wait for a usage-limit reset, in hours; 0 never waits. `limit_margin` is the seconds waited past a stated
    reset, `unknown_reset_backoff` the seconds waited when no reset is stated, and `poll_interval` the longest sleep
    slice of a wait, in seconds.
    """

    story_id: str
    card_id: str
    run_folder: Path
    launcher_mode: str
    harness_map: Mapping[str, HarnessAssignment] = field(default_factory=dict)
    harness_timeout: float | None = None
    harness_timeouts: Mapping[str, float] = field(default_factory=dict)
    max_limit_wait_hours: float = 0.0
    limit_margin: float = LIMIT_MARGIN
    unknown_reset_backoff: float = UNKNOWN_RESET_BACKOFF
    poll_interval: float = LIMIT_POLL


@dataclass(frozen=True)
class Adopted:
    """An earlier attempt's result, reused instead of dispatching again.

    `result` is the result as re-validated (`None` for a phase with no result), `attempt` the recorded number of the
    attempt it came from, `source_run` the run that recorded it. Two with the same fields are equal.
    """

    result: Any
    attempt: int
    source_run: str
```

In `unlit/modules/workflow/domain/journal.py`, replace `PhaseRecord`'s docstring

```python
    """One phase of a card as recorded: `ended_at` is `None` while it is `started`; `detail` says why a `failed` phase
    failed and is `None` otherwise."""
```

with

```python
    """One phase of a card as recorded: `ended_at` is `None` while it is `started`. `detail` says why a `failed` phase
    failed, or, on a `started` phase, what it waits for (a usage-limit reset or an interrupted wait); `None` otherwise."""
```

and append at the end of the file:

```python


@dataclass(frozen=True)
class RecordedPhase:
    """One phase of a recorded run: its record, and its attempts with the statuses the run's events last recorded."""

    phase: PhaseRecord
    attempts: tuple[AttemptRecord, ...]


@dataclass(frozen=True)
class RecordedSubtask:
    """One subtask card of a recorded run: the story holding it, the card, and its recorded phases in order."""

    story_id: str
    card_id: str
    phases: tuple[RecordedPhase, ...]


@dataclass(frozen=True)
class RecordedRun:
    """A run as its events last recorded it: its subtasks in story order, then in subtask order within a story."""

    run_id: str
    subtasks: tuple[RecordedSubtask, ...]
```

In `unlit/modules/workflow/domain/errors.py`, append at the end:

```python


class RecordedRunUnreadable(RuntimeError):
    """A recorded run whose records cannot be read; `reason` names the failure as `"<class>: <text>"` and is the text."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/domain`
Expected: all pass (202 tests).

- [ ] **Step 5: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `OK: no violations`.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/domain tests/modules/workflow/domain
git commit -m "feat(workflow): the usage-limit constants, settings, Adopted and the recorded run's values"
```

---

### Task 2: The limit-wait rule (`logic/limit_wait.py`)

**Files:**
- Create: `unlit/modules/workflow/application/logic/limit_wait.py`
- Test: `tests/modules/workflow/application/logic/test_limit_wait.py`

**Interfaces:**
- Consumes: `LimitHit(kind, resets_at, raw)` (`unlit/kernel/limits.py`); `MAX_LIMIT_WAITS`, `UNKNOWN_RESET_RETRIES`,
  `RunnerSettings` (Task 1).
- Produces: `limit_deadline(hit: LimitHit, waits: int, unknown_waits: int, now: datetime, settings: RunnerSettings) ->
  tuple[datetime | None, str]`; `turn_allowance(settings: RunnerSettings) -> float`; `waiting_detail(until: datetime,
  kind: str) -> str`; `waited_warning(phase: str, n: int, kind: str, until: datetime) -> str`;
  `INTERRUPTED_DETAIL: str`.

- [ ] **Step 1: Write the failing test**

Run `uv run xarch where tests/modules/workflow/application/logic/test_limit_wait.py` (unit tier), then create the file:

```python
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from unlit.kernel.limits import LimitHit
from unlit.modules.workflow.application.logic.limit_wait import (
    INTERRUPTED_DETAIL,
    limit_deadline,
    turn_allowance,
    waited_warning,
    waiting_detail,
)
from unlit.modules.workflow.domain.dispatch import RunnerSettings

NOW = datetime(2026, 12, 3, 2, 7, tzinfo=UTC)
SETTINGS = RunnerSettings(story_id="2143808b", card_id="bf8e415b", run_folder=Path("/data/unlit/runs/r1"),
                          launcher_mode="direct")
WAITING = replace(SETTINGS, max_limit_wait_hours=8)
SESSION_RESET = NOW + timedelta(hours=1, minutes=30)
WEEKLY_RESET = NOW + timedelta(days=2)
PAST_RESET = NOW - timedelta(hours=1)
SESSION = LimitHit("session", SESSION_RESET, "LIMIT session")
WEEKLY = LimitHit("weekly", WEEKLY_RESET, "LIMIT weekly")
UNKNOWN = LimitHit("session", None, "LIMIT session")
SESSION_PREFIX = f"usage limit hit (session, resets at {SESSION_RESET.isoformat()}): LIMIT session"
WEEKLY_PREFIX = f"usage limit hit (weekly, resets at {WEEKLY_RESET.isoformat()}): LIMIT weekly"
UNKNOWN_PREFIX = "usage limit hit (session, reset time unknown): LIMIT session"


@pytest.mark.parametrize("hit, waits, unknown_waits, settings, then", [
    pytest.param(SESSION, 1, 0, SETTINGS, (None, f"{SESSION_PREFIX}; waiting is disabled (--max-limit-wait 0)"),
                 id="a cap of 0 with a known reset"),
    pytest.param(UNKNOWN, 1, 1, SETTINGS, (None, f"{UNKNOWN_PREFIX}; waiting is disabled (--max-limit-wait 0)"),
                 id="a cap of 0 with no reset"),
    pytest.param(SESSION, 7, 0, WAITING, (None, f"{SESSION_PREFIX}; the limit was still hit after 6 waits"),
                 id="the seventh known-reset hit names 6 waits"),
    pytest.param(UNKNOWN, 5, 5, WAITING, (None, f"{UNKNOWN_PREFIX}; the limit was still hit after 4 waits"),
                 id="the fifth unknown hit names 4 waits"),
    pytest.param(SESSION, 6, 0, WAITING, (SESSION_RESET + timedelta(seconds=60), ""),
                 id="the sixth known-reset hit still waits"),
    pytest.param(UNKNOWN, 4, 4, WAITING, (NOW + timedelta(seconds=900), ""), id="an unknown reset backs off 900 s"),
    pytest.param(SESSION, 1, 0, WAITING, (SESSION_RESET + timedelta(seconds=60), ""),
                 id="a known reset within the cap is the reset plus 60 s"),
    pytest.param(WEEKLY, 1, 0, WAITING, (None, f"{WEEKLY_PREFIX}; that is 48.0h away, over --max-limit-wait 8h"),
                 id="a reset beyond the cap names the hours and the cap"),
    pytest.param(WEEKLY, 1, 0, replace(SETTINGS, max_limit_wait_hours=1.6),
                 (None, f"{WEEKLY_PREFIX}; that is 48.0h away, over --max-limit-wait 1.6h"), id="a cap of 1.6 is shown 1.6h"),
    pytest.param(LimitHit("session", NOW + timedelta(hours=8, seconds=-60), "LIMIT session"), 1, 0, WAITING,
                 (NOW + timedelta(hours=8), ""), id="a reset exactly at the cap still waits"),
    pytest.param(LimitHit("session", NOW + timedelta(hours=8), "LIMIT session"), 1, 0, WAITING,
                 (None, f"usage limit hit (session, resets at {(NOW + timedelta(hours=8)).isoformat()}): LIMIT session;"
                        " that is 8.0h away, over --max-limit-wait 8h"),
                 id="a reset whose margin crosses the cap escalates"),
    pytest.param(SESSION, 1, 0, replace(WAITING, limit_margin=0), (SESSION_RESET, ""), id="the margin comes from the settings"),
    pytest.param(UNKNOWN, 1, 1, replace(WAITING, unknown_reset_backoff=30), (NOW + timedelta(seconds=30), ""),
                 id="the backoff comes from the settings"),
    pytest.param(LimitHit("session", PAST_RESET, "LIMIT session"), 1, 0, WAITING, (PAST_RESET + timedelta(seconds=60), ""),
                 id="a reset already past is returned as it is"),
])
def test_limit_deadline(hit, waits, unknown_waits, settings, then):
    assert limit_deadline(hit, waits, unknown_waits, NOW, settings) == then


@pytest.mark.parametrize("cap, then", [
    pytest.param(2, 6 * (7200 + 60), id="a cap of 2h"),
    pytest.param(0, 0.0, id="a cap of 0"),
    pytest.param(-1, 0.0, id="a negative cap"),
    pytest.param(0.1, 6 * (900 + 60), id="a cap under the backoff uses the backoff"),
])
def test_turn_allowance(cap, then):
    assert turn_allowance(replace(SETTINGS, max_limit_wait_hours=cap)) == then


def test_the_texts():
    until = SESSION_RESET + timedelta(seconds=60)

    assert (waiting_detail(until, "session"), INTERRUPTED_DETAIL, waited_warning("explore", 2, "weekly", until)) == (
        "waiting for usage limit reset at 2026-12-03T03:38:00+00:00 (session limit)",
        "usage-limit wait interrupted by a stop request",
        "phase 'explore': attempt 2 hit the weekly usage limit; waited until 2026-12-03T03:38:00+00:00 and dispatched"
        " again")
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_limit_wait.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.logic.limit_wait'`.

- [ ] **Step 3: Write the rule**

Run `uv run xarch where unlit/modules/workflow/application/logic/limit_wait.py` (part `application/logic/`), then create:

```python
"""When a phase that hit a usage limit dispatches again, how much a turn's timeout grows so the waits fit, and the texts
a wait records and warns with."""

from datetime import datetime, timedelta

from unlit.kernel.limits import LimitHit
from unlit.modules.workflow.domain.dispatch import MAX_LIMIT_WAITS, UNKNOWN_RESET_RETRIES, RunnerSettings

INTERRUPTED_DETAIL = "usage-limit wait interrupted by a stop request"
"""The detail of a phase whose usage-limit wait a stop interrupted."""


def limit_deadline(
    hit: LimitHit, waits: int, unknown_waits: int, now: datetime, settings: RunnerSettings
) -> tuple[datetime | None, str]:
    """When to dispatch again after `hit`, as `(until, "")`, or `(None, why)` when the phase escalates instead.

    `waits` counts this phase call's limit hits and `unknown_waits` those with no reset time, this one included. In
    order: a cap (`settings.max_limit_wait_hours`) of 0 or less escalates; more than `MAX_LIMIT_WAITS` waits, or more
    than `UNKNOWN_RESET_RETRIES` with no reset time, escalates; no reset time waits `settings.unknown_reset_backoff`
    seconds from `now`; a stated reset waits until it plus `settings.limit_margin` seconds, unless that is more than
    the cap away from `now`, which escalates. A reset already past gives an `until` at or before `now`. Every `why`
    starts `usage limit hit (<kind>, <reset>): <raw>`.
    """
    cap = settings.max_limit_wait_hours
    reset = "reset time unknown" if hit.resets_at is None else f"resets at {hit.resets_at.isoformat()}"
    prefix = f"usage limit hit ({hit.kind}, {reset}): {hit.raw}"
    if cap <= 0:
        return None, f"{prefix}; waiting is disabled (--max-limit-wait 0)"
    if waits > MAX_LIMIT_WAITS or unknown_waits > UNKNOWN_RESET_RETRIES:
        return None, f"{prefix}; the limit was still hit after {waits - 1} waits"
    if hit.resets_at is None:
        return now + timedelta(seconds=settings.unknown_reset_backoff), ""
    until = hit.resets_at + timedelta(seconds=settings.limit_margin)
    away = (until - now).total_seconds()
    if away > cap * 3600.0:
        return None, f"{prefix}; that is {away / 3600.0:.1f}h away, over --max-limit-wait {cap:g}h"
    return until, ""


def turn_allowance(settings: RunnerSettings) -> float:
    """The seconds a phase's turn timeout must grow by so its usage-limit waits fit inside it; 0 when waiting is off."""
    cap = settings.max_limit_wait_hours
    if cap <= 0:
        return 0.0
    return MAX_LIMIT_WAITS * (max(cap * 3600.0, settings.unknown_reset_backoff) + settings.limit_margin)


def waiting_detail(until: datetime, kind: str) -> str:
    """The detail of a phase waiting until `until` for a usage limit of kind `kind` to reset."""
    return f"waiting for usage limit reset at {until.isoformat()} ({kind} limit)"


def waited_warning(phase: str, n: int, kind: str, until: datetime) -> str:
    """The warning that attempt `n` of `phase` hit a `kind` usage limit and the phase waited until `until`."""
    return f"phase {phase!r}: attempt {n} hit the {kind} usage limit; waited until {until.isoformat()} and dispatched again"
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_limit_wait.py`
Expected: 19 passed.

- [ ] **Step 5: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/application/logic/limit_wait.py tests/modules/workflow/application/logic/test_limit_wait.py
git commit -m "feat(workflow): limit_deadline, turn_allowance and the limit wait's texts"
```

---

### Task 3: The adoption rule (`logic/adoption.py`)

**Files:**
- Create: `unlit/modules/workflow/application/logic/adoption.py`
- Test: `tests/modules/workflow/application/logic/test_adoption.py`

**Interfaces:**
- Consumes: `AttemptRecord`, `RecordedPhase`, `RecordedRun`, `RecordedSubtask`, `PhaseRecord` (Task 1); `Dispatch`.
- Produces: `recorded_phase(run: RecordedRun, card_id: str, phase_name: str) -> RecordedPhase | None`;
  `adoptable_attempt(attempts: Iterable[AttemptRecord], floor: int) -> AttemptRecord | None`;
  `reused_warning(phase: str, n: int, source_run: str) -> str`;
  `declined_warning(phase: str, n: int | None, source_run: str, why: str) -> str`.

- [ ] **Step 1: Write the failing test**

Run `uv run xarch where tests/modules/workflow/application/logic/test_adoption.py` (unit tier), then create:

```python
from datetime import UTC, datetime
from pathlib import Path

import pytest

from unlit.modules.workflow.application.logic.adoption import (
    adoptable_attempt,
    declined_warning,
    recorded_phase,
    reused_warning,
)
from unlit.modules.workflow.domain.dispatch import Dispatch
from unlit.modules.workflow.domain.journal import AttemptRecord, PhaseRecord, RecordedPhase, RecordedRun, RecordedSubtask

CARD_ID = "bf8e415b"
OTHER_CARD = "0c1d2e3f"
STORY = "2143808b"
OTHER_STORY = "5e6f7a8b"
SOURCE = Path("/data/unlit/runs/r0") / CARD_ID
FIRST_START = datetime(2026, 12, 1, 2, 7, tzinfo=UTC)
SECOND_START = datetime(2026, 12, 2, 2, 7, tzinfo=UTC)


def recorded(name: str, started_at: datetime = FIRST_START) -> RecordedPhase:
    return RecordedPhase(PhaseRecord(name, "agent", "done", started_at, started_at, None), ())


def attempt(n: int, status: str) -> AttemptRecord:
    folder = SOURCE / f"explore.{n}"
    dispatch = Dispatch(harness="fake", model="fake-model", role="explorer", cwd=Path("/work/tree"),
                        prompt_path=folder / "prompt.txt", result_path=folder / "result.json", timeout=45.0)
    ended = status != "started"
    return AttemptRecord(n, dispatch, status, 0 if ended else None, 1.25 if ended else None, folder / "prompt.txt",
                         folder / "result.json", folder / "stdout.log")


EXPLORE = recorded("explore")
LATER_EXPLORE = recorded("explore", SECOND_START)
SPEC = recorded("spec")


@pytest.mark.parametrize("subtasks, card_id, phase_name, then", [
    pytest.param((RecordedSubtask(STORY, OTHER_CARD, (LATER_EXPLORE,)), RecordedSubtask(OTHER_STORY, CARD_ID, (EXPLORE,))),
                 CARD_ID, "explore", EXPLORE, id="the card under the second story is found"),
    pytest.param((RecordedSubtask(STORY, CARD_ID, (EXPLORE,)), RecordedSubtask(OTHER_STORY, CARD_ID, (LATER_EXPLORE,))),
                 CARD_ID, "explore", EXPLORE, id="the first subtask with the card wins"),
    pytest.param((RecordedSubtask(STORY, CARD_ID, (SPEC,)), RecordedSubtask(OTHER_STORY, CARD_ID, (LATER_EXPLORE,))),
                 CARD_ID, "explore", LATER_EXPLORE, id="a later subtask of the card is searched when the first lacks the phase"),
    pytest.param((RecordedSubtask(STORY, CARD_ID, (SPEC, EXPLORE)),), CARD_ID, "explore", EXPLORE,
                 id="the phase is found among the card's phases"),
    pytest.param((RecordedSubtask(STORY, CARD_ID, (SPEC,)),), CARD_ID, "explore", None,
                 id="a phase name never recorded is None"),
    pytest.param((RecordedSubtask(STORY, OTHER_CARD, (EXPLORE,)),), CARD_ID, "explore", None,
                 id="a card never recorded is None"),
    pytest.param((), CARD_ID, "explore", None, id="an empty run is None"),
])
def test_recorded_phase(subtasks, card_id, phase_name, then):
    assert recorded_phase(RecordedRun("r0", subtasks), card_id, phase_name) == then


OK_OK_HE = (attempt(1, "ok"), attempt(2, "ok"), attempt(3, "harness_error"))


@pytest.mark.parametrize("attempts, floor, then", [
    pytest.param(OK_OK_HE, 0, attempt(2, "ok"), id="the highest ok above floor 0"),
    pytest.param(OK_OK_HE, 1, attempt(2, "ok"), id="the highest ok above floor 1"),
    pytest.param(OK_OK_HE, 2, None, id="nothing above floor 2"),
    pytest.param((attempt(2, "ok"), attempt(1, "ok")), 0, attempt(2, "ok"), id="the highest number wins in any order"),
    pytest.param((attempt(1, "ok"), attempt(2, "started")), 0, attempt(1, "ok"),
                 id="a started attempt with the highest number is passed over"),
    pytest.param((attempt(1, "harness_error"), attempt(2, "schema_invalid"), attempt(3, "gate_failed")), 0, None,
                 id="harness_error, schema_invalid and gate_failed never qualify"),
    pytest.param((), 0, None, id="no attempts"),
])
def test_adoptable_attempt(attempts, floor, then):
    assert adoptable_attempt(attempts, floor) == then


def test_the_warnings():
    assert (reused_warning("explore", 2, "r0"), declined_warning("explore", 2, "r0", "a gate failed"),
            declined_warning("explore", None, "r0", "its events cannot be read: LookupError: gone")) == (
        "phase 'explore' was not dispatched again: attempt 2 of run r0 had already succeeded (result reused)",
        "phase 'explore': attempt 2 of run r0 was not reused (a gate failed); dispatching again",
        "phase 'explore': attempt ? of run r0 was not reused (its events cannot be read: LookupError: gone); dispatching"
        " again")
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_adoption.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.logic.adoption'`.

- [ ] **Step 3: Write the rule**

Run `uv run xarch where unlit/modules/workflow/application/logic/adoption.py`, then create:

```python
"""Which recorded attempt of another run a phase may reuse instead of dispatching, and the warnings reuse leaves."""

from collections.abc import Iterable

from unlit.modules.workflow.domain.journal import AttemptRecord, RecordedPhase, RecordedRun


def recorded_phase(run: RecordedRun, card_id: str, phase_name: str) -> RecordedPhase | None:
    """The first phase named `phase_name` recorded for the card `card_id` in `run`, searching its subtasks in order under
    whichever story holds them; `None` when there is none."""
    for subtask in run.subtasks:
        if subtask.card_id != card_id:
            continue
        for recorded in subtask.phases:
            if recorded.phase.name == phase_name:
                return recorded
    return None


def adoptable_attempt(attempts: Iterable[AttemptRecord], floor: int) -> AttemptRecord | None:
    """The attempt with the highest number among those numbered above `floor` whose status is `ok`; `None` when none
    is. An attempt of any other status, `started` included, never qualifies."""
    candidates = [attempt for attempt in attempts if attempt.n > floor and attempt.status == "ok"]
    return max(candidates, key=lambda attempt: attempt.n, default=None)


def reused_warning(phase: str, n: int, source_run: str) -> str:
    """The warning that `phase` reused attempt `n` of `source_run` instead of dispatching."""
    return f"phase {phase!r} was not dispatched again: attempt {n} of run {source_run} had already succeeded (result reused)"


def declined_warning(phase: str, n: int | None, source_run: str, why: str) -> str:
    """The warning that attempt `n` of `source_run` (`?` when `None`) was not reused for `phase`, and why."""
    shown = "?" if n is None else n
    return f"phase {phase!r}: attempt {shown} of run {source_run} was not reused ({why}); dispatching again"
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_adoption.py`
Expected: 15 passed.

- [ ] **Step 5: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/application/logic/adoption.py tests/modules/workflow/application/logic/test_adoption.py
git commit -m "feat(workflow): recorded_phase, adoptable_attempt and the adoption's warnings"
```

---

### Task 4: The three ports, their fakes, `SystemSleeper`, and the runner given them

The ports land with the runner naming them: the `dead-code` guard refuses a Protocol no other app file names, so the
runner's constructor takes them in this task (they are used in Tasks 5 and 6).

**Files:**
- Create: `unlit/modules/workflow/application/ports/sleeper.py`, `unlit/modules/workflow/application/ports/stop_check.py`,
  `unlit/modules/workflow/application/ports/recorded_runs.py`, `unlit/modules/workflow/adapters/system_sleeper.py`,
  `unlit/modules/workflow/adapters/signal_stop_check.py`,
  `unlit/modules/workflow/adapters/signal_stop_check.py`, `tests/fakes/fake_sleeper.py`, `tests/fakes/fake_stop_check.py`, `tests/fakes/fake_recorded_runs.py`
- Modify: `tests/fakes/fake_clock.py`, `unlit/modules/workflow/application/services/agent_runner.py` (constructor),
  `tests/modules/workflow/application/services/test_agent_runner.py` (the rig)
- Test: `tests/modules/workflow/application/ports/test_sleeper.py`, `tests/modules/workflow/application/ports/test_stop_check.py`,
  `tests/modules/workflow/application/ports/test_recorded_runs.py`, `tests/modules/workflow/adapters/test_system_sleeper.py`,
  `tests/modules/workflow/adapters/test_signal_stop_check.py`

**Interfaces:**
- Consumes: `RecordedRun`, `RecordedRunUnreadable` (Task 1); `unlit.infra.sleeper.sleep`; `unlit.kernel.stop.StopSignal`.
- Produces: `Sleeper.sleep(seconds: float) -> None`; `StopCheck.stop_requested() -> bool`;
  `RecordedRuns.read(run_id: str) -> RecordedRun`; `SystemSleeper(sleep: Callable[[float], None] = system_sleep)`;
  `SignalStopCheck(signal: StopSignal)`;
  `FakeClock.advance(seconds: float) -> None`; `FakeSleeper(clock: FakeClock | None = None)` with `.sleeps: list[float]`;
  `FakeStopCheck(answers: Sequence[bool] = (False,))` with `.calls: int`;
  `FakeRecordedRuns(runs: Mapping[str, RecordedRun | RecordedRunUnreadable])` with `.calls: list[str]`;
  `AgentRunnerService(..., sleeper: Sleeper, stop: StopCheck, recorded: RecordedRuns)` (required keywords);
  the rig `a_rig(..., clock=None, sleeper=None, stop=None, recorded=None)` and `Rig.clock`, `Rig.sleeper`, `Rig.stop`,
  `Rig.recorded`.

- [ ] **Step 1: Write the failing port and adapter tests**

Create `tests/modules/workflow/application/ports/test_sleeper.py`:

```python
from datetime import UTC, datetime, timedelta

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_sleeper import FakeSleeper
from unlit.modules.workflow.application.ports.sleeper import Sleeper

NOW = datetime(2026, 12, 3, 2, 7, tzinfo=UTC)


def test_sleeps_are_recorded_and_advance_the_given_clock():
    clock = FakeClock(NOW)
    port: Sleeper = FakeSleeper(clock)

    port.sleep(5.0)
    port.sleep(2.5)

    assert (port.sleeps, clock.now()) == ([5.0, 2.5], NOW + timedelta(seconds=7.5))


def test_with_no_clock_sleeps_are_only_recorded():
    port: Sleeper = FakeSleeper()

    port.sleep(5.0)

    assert port.sleeps == [5.0]
```

Create `tests/modules/workflow/application/ports/test_stop_check.py`:

```python
import pytest

from tests.fakes.fake_stop_check import FakeStopCheck
from unlit.modules.workflow.application.ports.stop_check import StopCheck


@pytest.mark.parametrize("answers, then", [
    pytest.param(None, [False, False, False], id="by default no stop is requested"),
    pytest.param((False, True), [False, True, True], id="the answers come in turn and the last repeats"),
])
def test_answers_are_scripted(answers, then):
    port: StopCheck = FakeStopCheck() if answers is None else FakeStopCheck(answers)

    asked = [port.stop_requested() for _ in then]

    assert (asked, port.calls) == (then, len(then))
```

Create `tests/modules/workflow/application/ports/test_recorded_runs.py`:

```python
import pytest

from tests.fakes.fake_recorded_runs import FakeRecordedRuns
from unlit.modules.workflow.application.ports.recorded_runs import RecordedRuns
from unlit.modules.workflow.domain.errors import RecordedRunUnreadable
from unlit.modules.workflow.domain.journal import RecordedRun

RUN = RecordedRun("r0", ())
UNREADABLE = RecordedRunUnreadable("JournalError: the events of run 'r0' cannot be decoded")


def test_a_known_run_is_answered_and_the_read_recorded():
    port: RecordedRuns = FakeRecordedRuns({"r0": RUN})

    assert (port.read("r0"), port.calls) == (RUN, ["r0"])


@pytest.mark.parametrize("runs, run_id, reason", [
    pytest.param({"r0": UNREADABLE}, "r0", "JournalError: the events of run 'r0' cannot be decoded",
                 id="a scripted error is raised"),
    pytest.param({"r0": RUN}, "r9", "LookupError: run 'r9' has no events", id="an unknown id is a run with no events"),
])
def test_an_unreadable_run_raises(runs, run_id, reason):
    port: RecordedRuns = FakeRecordedRuns(runs)

    with pytest.raises(RecordedRunUnreadable) as caught:
        port.read(run_id)

    assert (caught.value.reason, port.calls) == (reason, [run_id])
```

Create `tests/modules/workflow/adapters/test_system_sleeper.py` (unit tier: no fakes, a list's `append` is the stub):

```python
from unlit.modules.workflow.adapters.system_sleeper import SystemSleeper


def test_a_sleep_is_forwarded_to_the_given_callable():
    slept: list[float] = []

    SystemSleeper(slept.append).sleep(2.5)

    assert slept == [2.5]
```

Create `tests/modules/workflow/adapters/test_signal_stop_check.py` (unit tier, a real `StopSignal`):

```python
import pytest

from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.adapters.signal_stop_check import SignalStopCheck


def test_a_fresh_signal_is_not_a_stop():
    assert SignalStopCheck(StopSignal()).stop_requested() is False


@pytest.mark.parametrize("fire", [
    pytest.param(lambda signal: signal.request("pause"), id="a pause"),
    pytest.param(lambda signal: signal.request("cancel"), id="a cancel"),
    pytest.param(lambda signal: signal.trigger("2143808b"), id="an escalation"),
])
def test_stop_requested(fire):
    signal = StopSignal()
    check = SignalStopCheck(signal)

    fire(signal)

    assert check.stop_requested() is True
```

- [ ] **Step 2: Run them to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/ports tests/modules/workflow/adapters/test_system_sleeper.py`
Expected: collection errors, `ModuleNotFoundError` for `tests.fakes.fake_sleeper`, `tests.fakes.fake_stop_check`,
`tests.fakes.fake_recorded_runs`, `unlit.modules.workflow.adapters.system_sleeper` and
`unlit.modules.workflow.adapters.signal_stop_check`.

- [ ] **Step 3: Write the ports**

`unlit/modules/workflow/application/ports/sleeper.py`:

```python
from typing import Protocol


class Sleeper(Protocol):
    """Where the runner pauses while it waits out a usage limit."""

    def sleep(self, seconds: float) -> None:
        """Block the caller for `seconds`."""
        ...
```

`unlit/modules/workflow/application/ports/stop_check.py`:

```python
from typing import Protocol


class StopCheck(Protocol):
    """Where the runner asks whether a stop was requested for the work it is doing."""

    def stop_requested(self) -> bool:
        """Whether a stop was asked for the work the runner is doing; asking twice may answer differently."""
        ...
```

`unlit/modules/workflow/application/ports/recorded_runs.py`:

```python
from typing import Protocol

from unlit.modules.workflow.domain.journal import RecordedRun


class RecordedRuns(Protocol):
    """Where the runner reads what another run recorded."""

    def read(self, run_id: str) -> RecordedRun:
        """The run `run_id`'s recorded subtasks, phases and attempts as its events last recorded them, never a
        projection. `RecordedRunUnreadable` when the run's records cannot be read, a run with no events included, its
        `reason` naming the failure as `"<class>: <text>"`."""
        ...
```

- [ ] **Step 4: Write the adapter and the fakes**

`unlit/modules/workflow/adapters/system_sleeper.py`:

```python
from collections.abc import Callable

from unlit.infra.sleeper import sleep as system_sleep
from unlit.modules.workflow.application.ports.sleeper import Sleeper


class SystemSleeper(Sleeper):
    """Pauses through the given callable, the thread-blocking sleep by default."""

    def __init__(self, sleep: Callable[[float], None] = system_sleep) -> None:
        self._sleep = sleep

    def sleep(self, seconds: float) -> None:
        """Call the given callable with `seconds`."""
        self._sleep(seconds)
```

`unlit/modules/workflow/adapters/signal_stop_check.py`:

```python
from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.application.ports.stop_check import StopCheck


class SignalStopCheck(StopCheck):
    """Answers whether a run's `StopSignal` has fired."""

    def __init__(self, signal: StopSignal) -> None:
        self._signal = signal

    def stop_requested(self) -> bool:
        """Whether the signal was triggered or a control was requested on it."""
        return self._signal.triggered
```

Replace the whole of `tests/fakes/fake_clock.py` with (adds `advance`; `now()` and `reads` keep their meaning):

```python
from datetime import datetime, timedelta


class FakeClock:
    """A clock that reads `now` until `advance` moves it forward; `reads` counts the `now()` calls."""

    def __init__(self, now: datetime) -> None:
        self._now = now
        self.reads = 0

    def now(self) -> datetime:
        self.reads += 1
        return self._now

    def advance(self, seconds: float) -> None:
        self._now += timedelta(seconds=seconds)
```

`tests/fakes/fake_sleeper.py`:

```python
from tests.fakes.fake_clock import FakeClock


class FakeSleeper:
    """Records every pause in `sleeps`, never blocks, and moves `clock` forward by it when one is given."""

    def __init__(self, clock: FakeClock | None = None) -> None:
        self.clock = clock
        self.sleeps: list[float] = []

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        if self.clock is not None:
            self.clock.advance(seconds)
```

`tests/fakes/fake_stop_check.py`:

```python
from collections.abc import Sequence


class FakeStopCheck:
    """Answers scripted answers in turn, the last one repeating; `calls` counts the questions."""

    def __init__(self, answers: Sequence[bool] = (False,)) -> None:
        self.answers = list(answers)
        self.calls = 0

    def stop_requested(self) -> bool:
        index = self.calls
        self.calls += 1
        return self.answers[min(index, len(self.answers) - 1)]
```

`tests/fakes/fake_recorded_runs.py`:

```python
from collections.abc import Mapping

from unlit.modules.workflow.domain.errors import RecordedRunUnreadable
from unlit.modules.workflow.domain.journal import RecordedRun


class FakeRecordedRuns:
    """Answers the scripted run by id, or raises its scripted `RecordedRunUnreadable`; an unknown id is a run with no
    events. `calls` records the ids read."""

    def __init__(self, runs: Mapping[str, RecordedRun | RecordedRunUnreadable]) -> None:
        self.runs = dict(runs)
        self.calls: list[str] = []

    def read(self, run_id: str) -> RecordedRun:
        self.calls.append(run_id)
        if run_id not in self.runs:
            raise RecordedRunUnreadable(f"LookupError: run {run_id!r} has no events")
        held = self.runs[run_id]
        if isinstance(held, RecordedRunUnreadable):
            raise held
        return held
```

- [ ] **Step 5: Run the port and adapter tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/ports tests/modules/workflow/adapters/test_system_sleeper.py tests/modules/workflow/adapters/test_signal_stop_check.py`
Expected: all pass.

- [ ] **Step 6: Give the runner the three ports**

In `unlit/modules/workflow/application/services/agent_runner.py`, replace

```python
from unlit.modules.workflow.application.ports.phase_journal import PhaseJournal
from unlit.modules.workflow.application.ports.role_files import RoleFiles
```

with

```python
from unlit.modules.workflow.application.ports.phase_journal import PhaseJournal
from unlit.modules.workflow.application.ports.recorded_runs import RecordedRuns
from unlit.modules.workflow.application.ports.role_files import RoleFiles
from unlit.modules.workflow.application.ports.sleeper import Sleeper
from unlit.modules.workflow.application.ports.stop_check import StopCheck
```

and replace the end of `__init__`'s signature and body

```python
        clock: Clock,
        settings: RunnerSettings,
    ) -> None:
        self._roles = roles
        self._launcher = launcher
        self._journal = journal
        self._attempts = attempts
        self._gates = gates
        self._clock = clock
        self._settings = settings
```

with

```python
        clock: Clock,
        settings: RunnerSettings,
        sleeper: Sleeper,
        stop: StopCheck,
        recorded: RecordedRuns,
    ) -> None:
        self._roles = roles
        self._launcher = launcher
        self._journal = journal
        self._attempts = attempts
        self._gates = gates
        self._clock = clock
        self._settings = settings
        self._sleeper = sleeper
        self._stop = stop
        self._recorded = recorded
```

- [ ] **Step 7: Run the runner's tests to see the rig break**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_agent_runner.py`
Expected: every test FAILS with `TypeError: AgentRunnerService.__init__() missing 3 required keyword-only arguments:
'sleeper', 'stop', and 'recorded'`.

- [ ] **Step 8: Extend the rig**

In `tests/modules/workflow/application/services/test_agent_runner.py`, replace

```python
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_dispatch_files import FakeDispatchFiles
from tests.fakes.fake_role_files import FakeRoleFiles
```

with

```python
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_dispatch_files import FakeDispatchFiles
from tests.fakes.fake_recorded_runs import FakeRecordedRuns
from tests.fakes.fake_role_files import FakeRoleFiles
from tests.fakes.fake_sleeper import FakeSleeper
from tests.fakes.fake_stop_check import FakeStopCheck
```

and replace the `Rig` dataclass and `a_rig` (from `@dataclass` through `return Rig(agent, launcher, journal, disk)`) with

```python
@dataclass
class Rig:
    agent: AgentRunnerService
    launcher: FakeAgentLauncher
    journal: Mock
    disk: FakeDispatchFiles
    clock: FakeClock
    sleeper: FakeSleeper
    stop: FakeStopCheck
    recorded: FakeRecordedRuns


def a_rig(results=(VALID,), ends=(CLEAN,), *, role=EXPLORER, folders=(), files=None, names=None, settings=SETTINGS,
          phase_error=None, attempt_error=None, clock=None, sleeper=None, stop=None, recorded=None) -> Rig:
    disk = FakeDispatchFiles(folders, files)
    launcher = FakeAgentLauncher(disk, results, ends, names)
    journal = Mock(spec=PhaseJournal)
    journal.record_phase.side_effect = phase_error
    journal.record_attempt.side_effect = attempt_error
    clock = FakeClock(NOW) if clock is None else clock
    sleeper = FakeSleeper(clock) if sleeper is None else sleeper
    stop = FakeStopCheck() if stop is None else stop
    recorded = FakeRecordedRuns({}) if recorded is None else recorded
    agent = AgentRunnerService(roles=FakeRoleFiles({"explorer": role}), launcher=launcher, journal=journal,
                               attempts=AttemptService(disk), gates=GateEvaluationService(), clock=clock,
                               settings=settings, sleeper=sleeper, stop=stop, recorded=recorded)
    return Rig(agent, launcher, journal, disk, clock, sleeper, stop, recorded)
```

- [ ] **Step 9: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `OK: no violations` (each new Protocol is named by `agent_runner.py`, each fake by a test).

- [ ] **Step 10: Commit**

```bash
git add unlit/modules/workflow/application/ports unlit/modules/workflow/adapters/system_sleeper.py unlit/modules/workflow/adapters/signal_stop_check.py \
  unlit/modules/workflow/application/services/agent_runner.py tests/fakes \
  tests/modules/workflow/application/ports tests/modules/workflow/adapters/test_system_sleeper.py tests/modules/workflow/adapters/test_signal_stop_check.py \
  tests/modules/workflow/application/services/test_agent_runner.py
git commit -m "feat(workflow): the Sleeper, StopCheck and RecordedRuns ports, their fakes, SystemSleeper and SignalStopCheck"
```

---

### Task 5: The runner waits out a usage limit

**Files:**
- Modify: `unlit/modules/workflow/application/services/agent_runner.py` (`run`, new `_wait_out`)
- Test: `tests/modules/workflow/application/services/test_agent_runner.py`

**Interfaces:**
- Consumes: `limit_deadline`, `waiting_detail`, `waited_warning`, `INTERRUPTED_DETAIL` (Task 2); `LIMIT_POLL` (Task 1);
  `Sleeper`, `StopCheck`, the rig's `clock`, `sleeper`, `stop` (Task 4); `LimitWaitInterrupted(phase)` (existing).
- Produces: `run`'s wait behaviour (spec §5.5); `AgentRunnerService._wait_out(phase_name, started_at, kind, until)`
  (private).

- [ ] **Step 1: Write the failing tests**

In `R`, replace the first import line `from datetime import UTC, datetime` with
`from datetime import UTC, datetime, timedelta`; after the import of `append_feedback, build_dispatch` add

```python
from unlit.modules.workflow.application.logic.limit_wait import INTERRUPTED_DETAIL, waited_warning, waiting_detail
```

add `LIMIT_POLL,` as the first name of the import list from `unlit.modules.workflow.domain.dispatch` (before
`STDOUT_NAME,`), and add `LimitWaitInterrupted,` to the import list from `unlit.modules.workflow.domain.errors`, between
`LaunchFailed,` and `RoleBundleError,`.

Make the existing row stricter: in `test_the_redispatch`, replace

```python
    pytest.param(explore(passing), {"results": (None,), "ends": (LIMITED,)},
                 ((HE, "the harness exited 1"), [(1, S), (1, HE)], []),
                 id="a usage-limit hit is never redispatched"),
```

with

```python
    pytest.param(explore(passing), {"results": (None,), "ends": (LIMITED,)},
                 ((HE, "usage limit hit (session, reset time unknown): You've hit your session limit; waiting is disabled"
                       " (--max-limit-wait 0)"), [(1, S), (1, HE)], []),
                 id="a usage-limit hit is never redispatched"),
```

Append at the end of the file:

```python


WAITING = replace(SETTINGS, max_limit_wait_hours=8)
SESSION_RESET = NOW + timedelta(hours=1, minutes=30)
LATER_RESET = NOW + timedelta(hours=4)
WEEKLY_RESET = NOW + timedelta(days=2)
PAST_RESET = NOW - timedelta(hours=1)
UNTIL = SESSION_RESET + timedelta(seconds=60)


def limited(kind: str, resets_at: datetime | None) -> ProcessEnd:
    return ProcessEnd(1, False, 1.25, LimitHit(kind, resets_at, f"LIMIT {kind}"))


def test_a_limit_hit_waits_for_the_reset_then_dispatches_again():
    rig = a_rig((VALID,), (limited("session", SESSION_RESET), CLEAN), settings=WAITING)

    result = rig.agent.run(explore(passing), CONTEXT, RENDERED)

    assert (result, len(rig.launcher.calls), rig.clock.now(), max(rig.sleeper.sleeps) <= LIMIT_POLL,
            sum(rig.sleeper.sleeps), attempts_of(rig.journal), rig.agent.warnings) == (
        PRODUCED, 2, UNTIL, True, 5460.0, [(1, S), (1, HE), (2, S), (2, OK)],
        [waited_warning("explore", 1, "session", UNTIL)])


def test_the_limit_wait_is_recorded_on_the_phase():
    rig = a_rig((VALID,), (limited("session", SESSION_RESET), CLEAN), settings=WAITING)

    rig.agent.run(explore(passing), CONTEXT, RENDERED)

    assert rig.journal.record_phase.call_args_list == [call(STORY, CARD_ID, record) for record in [
        PhaseRecord("explore", "agent", "started", NOW, None, None),
        PhaseRecord("explore", "agent", "started", NOW, None, waiting_detail(UNTIL, "session")),
        PhaseRecord("explore", "agent", "started", NOW, None, None),
        PhaseRecord("explore", "agent", "done", NOW, UNTIL, None),
    ]]


@pytest.mark.parametrize("phase, ends, settings, then", [
    pytest.param(explore(passing, retry=None),
                 (limited("session", SESSION_RESET), EXIT_3, limited("session", LATER_RESET), CLEAN), WAITING,
                 (PRODUCED, 4, 14460.0, LATER_RESET + timedelta(seconds=60)),
                 id="a limit hit spends neither the retry budget nor the free redispatch"),
    pytest.param(explore(passing), (limited("session", SESSION_RESET), CLEAN), replace(SETTINGS, max_limit_wait_hours=1.6),
                 (PRODUCED, 2, 5460.0, UNTIL), id="a cap above the wait still waits"),
    pytest.param(explore(passing), (limited("session", None), CLEAN), WAITING,
                 (PRODUCED, 2, 900.0, NOW + timedelta(seconds=900)), id="an unknown reset backs off a fixed time"),
    pytest.param(explore(passing), (limited("session", PAST_RESET), CLEAN), WAITING, (PRODUCED, 2, 0, NOW),
                 id="a reset already past dispatches again without sleeping"),
])
def test_limit_waits(phase, ends, settings, then):
    rig = a_rig((VALID,), ends, settings=settings)

    result = rig.agent.run(phase, CONTEXT, RENDERED)

    assert (result, len(rig.launcher.calls), sum(rig.sleeper.sleeps), rig.clock.now()) == then


@pytest.mark.parametrize("ends, settings, then", [
    pytest.param((limited("weekly", WEEKLY_RESET),), WAITING,
                 (f"usage limit hit (weekly, resets at {WEEKLY_RESET.isoformat()}): LIMIT weekly; that is 48.0h away, over"
                  " --max-limit-wait 8h", 1, 0),
                 id="a reset beyond the cap escalates naming the reset time"),
    pytest.param((limited("weekly", WEEKLY_RESET), CLEAN), replace(WAITING, max_limit_wait_hours=0),
                 (f"usage limit hit (weekly, resets at {WEEKLY_RESET.isoformat()}): LIMIT weekly; waiting is disabled"
                  " (--max-limit-wait 0)", 1, 0),
                 id="a cap of zero never waits"),
    pytest.param((limited("session", SESSION_RESET), CLEAN), SETTINGS,
                 (f"usage limit hit (session, resets at {SESSION_RESET.isoformat()}): LIMIT session; waiting is disabled"
                  " (--max-limit-wait 0)", 1, 0),
                 id="by default a limit hit escalates at once"),
    pytest.param((limited("session", None),), WAITING,
                 ("usage limit hit (session, reset time unknown): LIMIT session; the limit was still hit after 4 waits",
                  5, 3600.0),
                 id="an unknown reset that keeps coming back escalates"),
    pytest.param((limited("session", PAST_RESET),), WAITING,
                 (f"usage limit hit (session, resets at {PAST_RESET.isoformat()}): LIMIT session; the limit was still hit"
                  " after 6 waits", 7, 0),
                 id="a limit hit after six waits escalates"),
])
def test_a_limit_hit_escalates(ends, settings, then):
    rig = a_rig((VALID,), ends, settings=settings)

    with pytest.raises(AgentPhaseFailed) as caught:
        rig.agent.run(explore(passing), CONTEXT, RENDERED)

    detail, launches, slept = then
    last = rig.journal.record_phase.call_args_list[-1].args[2]
    assert (caught.value.outcome, caught.value.detail, caught.value.result, len(rig.launcher.calls),
            sum(rig.sleeper.sleeps), last.status, last.detail) == (HE, detail, None, launches, slept, "failed", detail)


def test_a_harness_without_limit_reporting_keeps_the_ordinary_harness_error_path():
    rig = a_rig((VALID,), (EXIT_3, CLEAN), settings=WAITING)

    result = rig.agent.run(explore(passing), CONTEXT, RENDERED)

    assert (result, rig.agent.warnings, rig.sleeper.sleeps) == (PRODUCED, [redispatched(1, "the harness exited 3")], [])


@pytest.mark.parametrize("answers, then", [
    pytest.param((False, False, False, True), 3, id="a stop during the wait interrupts it without failing the phase"),
    pytest.param((True,), 0, id="a stop already requested interrupts before any sleep"),
])
def test_a_stop_interrupts_the_wait(answers, then):
    rig = a_rig((VALID,), (limited("session", SESSION_RESET), CLEAN), settings=WAITING, stop=FakeStopCheck(answers))

    with pytest.raises(LimitWaitInterrupted) as caught:
        rig.agent.run(explore(passing), CONTEXT, RENDERED)

    last = rig.journal.record_phase.call_args_list[-1].args[2]
    assert (caught.value.phase, len(rig.launcher.calls), len(rig.sleeper.sleeps), (last.status, last.detail),
            [status for _name, status in phases_of(rig.journal) if status == "failed"], attempts_of(rig.journal)) == (
        "explore", 1, then, (S, INTERRUPTED_DETAIL), [], [(1, S), (1, HE)])

```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_agent_runner.py`
Expected: FAIL in the new tests and in `test_the_redispatch[a usage-limit hit is never redispatched]` (today a limit
hit ends the phase with `the harness exited 1` and nothing sleeps); every other test passes.

- [ ] **Step 3: Implement the wait**

In `unlit/modules/workflow/application/services/agent_runner.py`, after the import block from
`unlit.modules.workflow.application.logic.dispatch` (ending `timeout_for,\n)`) add

```python
from unlit.modules.workflow.application.logic.limit_wait import (
    INTERRUPTED_DETAIL,
    limit_deadline,
    waited_warning,
    waiting_detail,
)
```

and replace

```python
from unlit.modules.workflow.domain.errors import AgentPhaseFailed, EngineError, JournalBusy
```

with

```python
from unlit.modules.workflow.domain.errors import AgentPhaseFailed, EngineError, JournalBusy, LimitWaitInterrupted
```

Replace the class docstring's second paragraph

```python
    `warnings` starts empty and collects, across calls, every gate warning and every one-shot redispatch.
```

with

```python
    `warnings` starts empty and collects, across calls, every gate warning, every one-shot redispatch and every
    usage-limit wait.
```

In `run`'s docstring, replace

```python
        first `harness_error` of a call that did not time out gets one more dispatch that spends no budget; a broken
        gate or a usage-limit hit ends the phase at once. On `ok` the phase is recorded `done`; otherwise `failed` with
        the detail, and `AgentPhaseFailed` is raised carrying the outcome, the detail and any result the attempt made.

        After `started`: `JournalBusy` propagates with nothing more recorded; any other `Exception` records the phase
        `failed` with `"<class>: <text>"` and propagates unchanged, never redispatched; a `BaseException` that is not an
        `Exception` propagates with nothing more recorded.
```

with

```python
        first `harness_error` of a call that did not time out gets one more dispatch that spends no budget; a broken
        gate ends the phase at once. A usage-limit hit spends neither: when `limit_deadline` gives a time, the phase is
        recorded `started` with `waiting_detail`, the runner sleeps in slices of at most `settings.poll_interval`
        seconds until then, asking the stop check before each slice, records the phase `started` with no detail,
        appends `waited_warning` and dispatches again with the same feedback; when it gives none, the phase ends
        `harness_error` with its refusal as the detail. A stop asked for during a wait records the phase `started`
        with `INTERRUPTED_DETAIL` and raises `LimitWaitInterrupted`. On `ok` the phase is recorded `done`; otherwise
        `failed` with the detail, and `AgentPhaseFailed` is raised carrying the outcome, the detail and any result the
        attempt made.

        After `started`: `JournalBusy` and `LimitWaitInterrupted` propagate with nothing more recorded; any other
        `Exception` records the phase `failed` with `"<class>: <text>"` and propagates unchanged, never redispatched; a
        `BaseException` that is not an `Exception` propagates with nothing more recorded.
```

In `run`'s body, replace

```python
        redispatched = False
        counted = 0
        try:
```

with

```python
        redispatched = False
        counted = 0
        waits = 0
        unknown_waits = 0
        try:
```

replace

```python
                if verdict.limit is not None:
                    break
```

with

```python
                if verdict.limit is not None:
                    waits += 1
                    if verdict.limit.resets_at is None:
                        unknown_waits += 1
                    until, refusal = limit_deadline(verdict.limit, waits, unknown_waits, self._clock.now(), self._settings)
                    if until is None:
                        verdict = replace(verdict, detail=refusal)
                        break
                    self._wait_out(phase.name, started_at, verdict.limit.kind, until)
                    self.warnings.append(waited_warning(phase.name, n, verdict.limit.kind, until))
                    continue
```

and replace

```python
        except JournalBusy:
            raise
```

with

```python
        except (JournalBusy, LimitWaitInterrupted):
            raise
```

Then insert this method directly before `def _attempt(` (`replace` and `datetime` are already imported):

```python
    def _wait_out(self, phase_name: str, started_at: datetime, kind: str, until: datetime) -> None:
        self._record_phase(phase_name, "started", started_at, None, waiting_detail(until, kind))
        while True:
            remaining = (until - self._clock.now()).total_seconds()
            if remaining <= 0:
                break
            if self._stop.stop_requested():
                self._record_phase(phase_name, "started", started_at, None, INTERRUPTED_DETAIL)
                raise LimitWaitInterrupted(phase_name)
            self._sleeper.sleep(min(self._settings.poll_interval, remaining))
        self._record_phase(phase_name, "started", started_at, None, None)

```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_agent_runner.py tests/architecture/test_no_wall_clock.py`
Expected: all pass, in a few seconds (the 1092-slice waits move only fake time).

- [ ] **Step 5: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass.

- [ ] **Step 6: Commit** (the message's words "wait out a usage limit" are what Task 7's deviation looks up)

```bash
git add unlit/modules/workflow/application/services/agent_runner.py tests/modules/workflow/application/services/test_agent_runner.py
git commit -m "feat(workflow): the runner can wait out a usage limit before dispatching again"
```

---

### Task 6: `AgentRunnerService.adopt`

**Files:**
- Modify: `unlit/modules/workflow/application/services/agent_runner.py` (`adopt`, `_decline`)
- Test: `tests/modules/workflow/application/services/test_agent_runner.py`

**Interfaces:**
- Consumes: `recorded_phase`, `adoptable_attempt`, `reused_warning`, `declined_warning` (Task 3); `Adopted`,
  `RecordedPhase`, `RecordedSubtask`, `RecordedRun`, `RecordedRunUnreadable` (Task 1); `RecordedRuns`,
  `FakeRecordedRuns`, the rig's `recorded` (Task 4); `AttemptService.read_result`, `GateEvaluationService.evaluate`,
  `gate_values`, `broken_gate_message` (existing).
- Produces: `AgentRunnerService.adopt(phase: AgentPhase, context: Mapping[str, Any], *, source_run: str, floor: int) ->
  Adopted | None`.

- [ ] **Step 1: Write the failing tests**

In `R`, add before the import from `unlit.modules.workflow.application.logic.brief`:

```python
from unlit.modules.workflow.application.logic.adoption import declined_warning, reused_warning
```

add `Adopted,` to the import list from `unlit.modules.workflow.domain.dispatch` directly after `STDOUT_NAME,`; add
`RecordedRunUnreadable,` to the import list from `unlit.modules.workflow.domain.errors` between `LimitWaitInterrupted,`
and `RoleBundleError,`; and replace

```python
from unlit.modules.workflow.domain.journal import AttemptRecord, PhaseRecord
```

with

```python
from unlit.modules.workflow.domain.journal import AttemptRecord, PhaseRecord, RecordedPhase, RecordedRun, RecordedSubtask
```

Append at the end of the file:

```python


SOURCE_RUN = "r0"
SOURCE = Path("/data/unlit/runs/r0") / CARD_ID
RECORDED_START = NOW - timedelta(days=1)
OTHER_STORY = "5e6f7a8b"
OTHER_CARD = "0c1d2e3f"
UNREADABLE = RecordedRunUnreadable("JournalError: the events of run 'r0' cannot be decoded")


def source_result(n: int) -> Path:
    return SOURCE / f"explore.{n}" / "result.json"


def recorded_attempt(n: int, status: str = OK) -> AttemptRecord:
    folder = SOURCE / f"explore.{n}"
    dispatch = build_dispatch(target=Target("fake", "fake-model"), role=EXPLORER, cwd=WORKTREE,
                              prompt_path=folder / "prompt.txt", attempt_dir=folder, timeout=45.0)
    ended = status != S
    return AttemptRecord(n, dispatch, status, 0 if ended else None, 1.25 if ended else None, folder / "prompt.txt",
                         dispatch.result_path, folder / STDOUT_NAME)


def source_run(*attempts: AttemptRecord, story: str = STORY, card: str = CARD_ID, phase: str = "explore") -> RecordedRun:
    recorded = RecordedPhase(PhaseRecord(phase, "agent", "done", RECORDED_START, RECORDED_START, None), attempts)
    return RecordedRun(SOURCE_RUN, (RecordedSubtask(story, card, (recorded,)),))


def on_disk(*numbers: int, text: str = VALID) -> dict[Path, bytes]:
    return {source_result(n): text.encode("utf-8") for n in numbers}


def adopted_record(name: str = "explore"):
    return call(STORY, CARD_ID, PhaseRecord(name, "agent", "done", RECORDED_START, NOW, None))


def reused(n: int, phase: str = "explore") -> str:
    return reused_warning(phase, n, SOURCE_RUN)


def declined(n: int | None, why: str) -> str:
    return declined_warning("explore", n, SOURCE_RUN, why)


OK_OK_HE = source_run(recorded_attempt(1), recorded_attempt(2), recorded_attempt(3, HE))
NOTHING = (None, [], [], [])


@pytest.mark.parametrize("phase, run, files, floor, then", [
    pytest.param(explore(passing), source_run(recorded_attempt(1)), on_disk(1), 0,
                 (Adopted(PRODUCED, 1, SOURCE_RUN), [adopted_record()], [reused(1)], [source_result(1)]),
                 id="the recorded result is returned without dispatching"),
    pytest.param(explore(passing), OK_OK_HE, on_disk(1, 2, 3), 0,
                 (Adopted(PRODUCED, 2, SOURCE_RUN), [adopted_record()], [reused(2)], [source_result(2)]),
                 id="the highest ok attempt above floor 0"),
    pytest.param(explore(passing), OK_OK_HE, on_disk(1, 2, 3), 1,
                 (Adopted(PRODUCED, 2, SOURCE_RUN), [adopted_record()], [reused(2)], [source_result(2)]),
                 id="the highest ok attempt above floor 1"),
    pytest.param(explore(passing), OK_OK_HE, on_disk(1, 2, 3), 2, NOTHING, id="nothing above floor 2"),
    pytest.param(explore(passing), source_run(recorded_attempt(1)), on_disk(1), 1, NOTHING,
                 id="an attempt at or below the floor is not adopted"),
    pytest.param(explore(passing), source_run(recorded_attempt(1, S)), on_disk(1), 0, NOTHING,
                 id="an orphaned started attempt is never adopted"),
    pytest.param(explore(passing), source_run(recorded_attempt(1, HE)), on_disk(1), 0, NOTHING,
                 id="a harness_error attempt is never adopted"),
    pytest.param(explore(passing), source_run(recorded_attempt(1), phase="spec"), on_disk(1), 0, NOTHING,
                 id="a phase the source run never recorded adopts nothing"),
    pytest.param(explore(passing), source_run(recorded_attempt(1), card=OTHER_CARD), on_disk(1), 0, NOTHING,
                 id="a card the source run never recorded adopts nothing"),
    pytest.param(explore(passing), source_run(recorded_attempt(1), story=OTHER_STORY), on_disk(1), 0,
                 (Adopted(PRODUCED, 1, SOURCE_RUN), [adopted_record()], [reused(1)], [source_result(1)]),
                 id="the card under another story is adopted"),
    pytest.param(spec_phase(), source_run(recorded_attempt(1), phase="spec"), {}, 0,
                 (Adopted(None, 1, SOURCE_RUN), [adopted_record("spec")], [reused(1, "spec")], []),
                 id="a phase without a result model adopts None"),
    pytest.param(explore(warning), source_run(recorded_attempt(1)), on_disk(1), 0,
                 (Adopted(PRODUCED, 1, SOURCE_RUN), [adopted_record()], [WARNED, reused(1)], [source_result(1)]),
                 id="a gate warning does not stop the adoption"),
])
def test_adopt(phase, run, files, floor, then):
    rig = a_rig(files=files, recorded=FakeRecordedRuns({SOURCE_RUN: run}))

    adopted = rig.agent.adopt(phase, CONTEXT, source_run=SOURCE_RUN, floor=floor)

    assert (adopted, rig.journal.record_phase.call_args_list, rig.agent.warnings, reads_of(rig.disk),
            rig.journal.record_attempt.call_args_list, rig.launcher.calls, rig.recorded.calls) == (
        *then, [], [], [SOURCE_RUN])


@pytest.mark.parametrize("phase, runs, files, then", [
    pytest.param(explore(passing), {SOURCE_RUN: source_run(recorded_attempt(1))}, {},
                 declined(1, f"the harness wrote no result file at {source_result(1)}"), id="a deleted result declines"),
    pytest.param(explore(passing), {SOURCE_RUN: source_run(recorded_attempt(1))}, on_disk(1, text=NOT_JSON),
                 declined(1, Verdict.of_result_text(source_result(1), NOT_JSON, CriticResult).detail),
                 id="a result that is not JSON declines"),
    pytest.param(explore(passing), {SOURCE_RUN: source_run(recorded_attempt(1))}, on_disk(1, text=INVALID),
                 declined(1, Verdict.of_result_text(source_result(1), INVALID, CriticResult).detail),
                 id="a result the model refuses declines"),
    pytest.param(explore(blocked), {SOURCE_RUN: source_run(recorded_attempt(1))}, on_disk(1), declined(1, BLOCKED),
                 id="a gate that fails now declines"),
    pytest.param(explore(raising), {SOURCE_RUN: source_run(recorded_attempt(1))}, on_disk(1), declined(1, RAISED),
                 id="a gate that raises now declines"),
    pytest.param(explore(passing), {SOURCE_RUN: UNREADABLE}, {},
                 declined(None, "its events cannot be read: JournalError: the events of run 'r0' cannot be decoded"),
                 id="an unreadable source run declines"),
    pytest.param(explore(passing), {}, {}, declined(None, "its events cannot be read: LookupError: run 'r0' has no events"),
                 id="a source run with no events declines"),
])
def test_adopt_declines(phase, runs, files, then):
    rig = a_rig(files=files, recorded=FakeRecordedRuns(runs))

    adopted = rig.agent.adopt(phase, CONTEXT, source_run=SOURCE_RUN, floor=0)

    assert (adopted, rig.agent.warnings, rig.journal.mock_calls, rig.launcher.calls) == (None, [then], [], [])


@pytest.mark.parametrize("phase, given, raised, then", [
    pytest.param(explore(output_gate), {}, EngineError, [], id="an unbindable gate raises and records nothing"),
    pytest.param(explore(passing), {"phase_error": busy_on_done}, JournalBusy, ["done"],
                 id="a busy journal on the done record propagates and warns nothing"),
])
def test_adopt_propagates(phase, given, raised, then):
    rig = a_rig(files=on_disk(1), recorded=FakeRecordedRuns({SOURCE_RUN: source_run(recorded_attempt(1))}), **given)

    with pytest.raises(raised):
        rig.agent.adopt(phase, CONTEXT, source_run=SOURCE_RUN, floor=0)

    assert ([c.args[2].status for c in rig.journal.record_phase.call_args_list],
            rig.journal.record_attempt.call_args_list, rig.agent.warnings, rig.launcher.calls) == (then, [], [], [])
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_agent_runner.py`
Expected: 21 FAIL (every `test_adopt*` row) with `AttributeError: 'AgentRunnerService' object has no attribute 'adopt'`.

- [ ] **Step 3: Implement `adopt`**

In `unlit/modules/workflow/application/services/agent_runner.py`, after `from unlit.kernel.time import Clock` add

```python
from unlit.modules.workflow.application.logic.adoption import (
    adoptable_attempt,
    declined_warning,
    recorded_phase,
    reused_warning,
)
```

replace

```python
from unlit.modules.workflow.domain.dispatch import RESULT_NAME, STDOUT_NAME, RunnerSettings, Target, Verdict
from unlit.modules.workflow.domain.errors import AgentPhaseFailed, EngineError, JournalBusy, LimitWaitInterrupted
```

with

```python
from unlit.modules.workflow.domain.dispatch import RESULT_NAME, STDOUT_NAME, Adopted, RunnerSettings, Target, Verdict
from unlit.modules.workflow.domain.errors import (
    AgentPhaseFailed,
    EngineError,
    JournalBusy,
    LimitWaitInterrupted,
    RecordedRunUnreadable,
)
```

replace the class docstring's second paragraph

```python
    `warnings` starts empty and collects, across calls, every gate warning, every one-shot redispatch and every
    usage-limit wait.
```

with

```python
    `warnings` starts empty and collects, across calls, every gate warning, every one-shot redispatch, every
    usage-limit wait and every reused or declined recorded attempt.
```

and insert these two methods directly before `def _wait_out(`:

```python
    def adopt(self, phase: AgentPhase, context: Mapping[str, Any], *, source_run: str, floor: int) -> Adopted | None:
        """Reuse the run `source_run`'s recorded `ok` attempt at `phase` of this card instead of dispatching.

        The phase is looked up in `source_run` as `recorded_phase` finds it, under whichever story holds the card, and
        its attempt chosen by `adoptable_attempt` above `floor`. With none, `None` is returned and nothing is warned or
        written. The chosen attempt's result file is read again and judged by `phase.result`, and `phase`'s gates run
        against it in `context` (a gate's warning is appended to `warnings`). A result that is no longer `ok`, a gate
        that fails or is broken, or a `source_run` whose records cannot be read declines: `declined_warning` is
        appended, nothing is recorded or launched, and `None` is returned. Otherwise the phase is recorded `done` in
        this run, with the recorded phase's `started_at` and the clock's time, `reused_warning` is appended, and the
        result is returned as `Adopted`; no attempt is recorded and nothing is launched. An `EngineError` from binding a
        gate, and any error from the `done` record, propagate with no warning appended.
        """
        try:
            run = self._recorded.read(source_run)
        except RecordedRunUnreadable as error:
            return self._decline(phase.name, None, source_run, f"its events cannot be read: {error.reason}")
        found = recorded_phase(run, self._settings.card_id, phase.name)
        if found is None:
            return None
        attempt = adoptable_attempt(found.attempts, floor)
        if attempt is None:
            return None
        verdict = self._attempts.read_result(None if phase.result is None else attempt.result_path, phase.result)
        if verdict.status != "ok":
            return self._decline(phase.name, attempt.n, source_run, verdict.detail or verdict.status)
        gates = self._gates.evaluate(phase, gate_values(context, phase.name, verdict.result), self.warnings)
        if gates.kind == "fail" and gates.detail is not None:
            return self._decline(phase.name, attempt.n, source_run, gates.detail["message"])
        if gates.kind == "broken" and gates.detail is not None:
            return self._decline(phase.name, attempt.n, source_run, broken_gate_message(phase.name, gates.detail))
        self._record_phase(phase.name, "done", found.phase.started_at, self._clock.now(), None)
        self.warnings.append(reused_warning(phase.name, attempt.n, source_run))
        return Adopted(verdict.result, attempt.n, source_run)

    def _decline(self, phase_name: str, n: int | None, source_run: str, why: str) -> None:
        self.warnings.append(declined_warning(phase_name, n, source_run, why))

```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_agent_runner.py`
Expected: all pass (115 tests).

- [ ] **Step 5: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `OK: no violations`.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/application/services/agent_runner.py tests/modules/workflow/application/services/test_agent_runner.py
git commit -m "feat(workflow): AgentRunnerService.adopt reuses another run's recorded ok attempt"
```

---

### Task 7: The test map, its findings and the deviation

**Files:**
- Modify: `docs/project/engine-test-map/test_dispatch.md`, `docs/project/engine-deviations.md`

**Interfaces:**
- Consumes: every test name of Tasks 1-6, exactly as written there.
- Produces: no row of the map names a milestone-4 card; Findings 6 and 8 rewritten, 10 and 11 added; one deviation.

- [ ] **Step 1: Confirm the meta-tests pass before the edit, and see the rows to change**

Run: `timeout 300 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py`
Expected: pass.
Run: `` grep -n '^|' docs/project/engine-test-map/test_dispatch.md | grep -E 'card `|03\.4\.' ``
Expected: 38 lines (the rows this task rewrites).

- [ ] **Step 2: Apply the map edits**

Save this script as `/tmp/map_patch_cc440b98.py` (outside the repository) and run it from the worktree root with
`python3 /tmp/map_patch_cc440b98.py`. Every `swap` asserts its old text occurs exactly once, so a mismatch stops it
before anything is written.

```python
from pathlib import Path
p = Path("docs/project/engine-test-map/test_dispatch.md")
s = p.read_text()

def swap(old, new):
    global s
    assert s.count(old) == 1, old
    s = s.replace(old, new)

swap('''an agent phase (`AgentRunner`), its usage-limit waits and `adopt`. Card `d0d50a8e` maps the whole file; it brings lines
1-380 of `dispatch.py`, and the rows it does not bring are `left` naming the card that does.''',
'''an agent phase (`AgentRunner`), its usage-limit waits and `adopt`. Card `d0d50a8e` maps the whole file and brings lines
1-380 of `dispatch.py`; card `bc8bb7ca` brings the runner, and card `cc440b98` its usage-limit waits and `adopt`. The
rows still `left` say why.''')

swap('''6. **`Adopted` is not brought**: nothing here uses it, and an unused value is dead code. Closed by card `cc440b98`
   (03.4.4.4).''',
'''6. **`adopt` reads another run through the `RecordedRuns` port, which has no adapter yet**: reading the run's events
   (never a projection), turning an empty or undecodable run into `RecordedRunUnreadable` with a `"<class>: <text>"`
   reason, and shedding retired usage keys are the adapter's. Closed by card `ce03275f` (03.4.6.4).''')

swap('''8. **A usage-limit hit ends the phase at once** until the waits land: a verdict carrying a `limit` is neither
   redispatched nor retried. Closed by card `cc440b98` (03.4.4.4).''',
'''8. **The runner is given its sleeper and stop check**: `SystemSleeper` and `SignalStopCheck` exist, and handing the
   runner the running subtask's `StopSignal` is the runtime's wiring. Closed by card `e12a99f9` (03.4.6.7).''')

swap('''   outside the adapter reaches it. Closed by card `da7f6748` (03.4.6.2).
''', '''   outside the adapter reaches it. Closed by card `da7f6748` (03.4.6.2).
10. **`turn_allowance` has no caller yet**: growing a turn's timeout by it is compile's. Closed by card `5334e07d`
    (03.4.6.6).
11. **`adopt` has no caller, in `am` as in `unlit`**: nothing in `am` at `74cc2a0` calls `AgentRunner.adopt`; whether
    resume adopts recorded phases is open. Milestone 4, the maintainer's call.
''')

swap('''| `AgentRunner.turn_allowance` | card `cc440b98` (03.4.4.4) |''',
'''| `AgentRunner.turn_allowance` | `turn_allowance` in `unlit/modules/workflow/application/logic/limit_wait.py` (Finding 10) |''')

swap('''| `Adopted`, `_recorded_phase`, `MAX_LIMIT_WAITS`, `LIMIT_MARGIN`, `UNKNOWN_RESET_BACKOFF`, `UNKNOWN_RESET_RETRIES`, `LIMIT_POLL`, `Clock`, `_utcnow` | card `cc440b98` (03.4.4.4) |''',
'''| `Adopted`, `MAX_LIMIT_WAITS`, `LIMIT_MARGIN`, `UNKNOWN_RESET_BACKOFF`, `UNKNOWN_RESET_RETRIES`, `LIMIT_POLL` | `unlit/modules/workflow/domain/dispatch.py` |
| the runner's `max_limit_wait_hours`, `limit_margin`, `unknown_reset_backoff`, `poll_interval` | fields of `RunnerSettings` in `unlit/modules/workflow/domain/dispatch.py` |
| `_recorded_phase` | `recorded_phase` in `unlit/modules/workflow/application/logic/adoption.py`, over the `RecordedRuns` port (Finding 6) |
| `_limit_deadline` | `limit_deadline` in `unlit/modules/workflow/application/logic/limit_wait.py` |
| `sleeper` | the `Sleeper` port, `unlit/modules/workflow/application/ports/sleeper.py` (`SystemSleeper`, `FakeSleeper`) |
| `stop_requested` | the `StopCheck` port, `unlit/modules/workflow/application/ports/stop_check.py` (`SignalStopCheck`, `FakeStopCheck`; Finding 8) |
| `_wait_out`, `_stopped`, `adopt`, `_decline` | `AgentRunnerService` in `unlit/modules/workflow/application/services/agent_runner.py` |
| `Clock`, `_utcnow` | `kernel/time.py` `Clock`, injected |
| `store.replay_events` (as `adopt` uses it) | `RecordedRuns.read`, `unlit/modules/workflow/application/ports/recorded_runs.py` (Finding 6) |
| `JournalError`, `ValidationError` (as `adopt` catches them) | `RecordedRunUnreadable` in `unlit/modules/workflow/domain/errors.py` |
| new: `RecordedPhase`, `RecordedSubtask`, `RecordedRun` | `unlit/modules/workflow/domain/journal.py` |''')

swap('''`tests/modules/workflow/adapters/test_harness_launcher.py`. 97 rows are mapped and 41 are `left`.''',
'''`tests/modules/workflow/adapters/test_harness_launcher.py`, `W` `tests/modules/workflow/application/logic/test_limit_wait.py`,
`P` `tests/modules/workflow/application/logic/test_adoption.py`. 122 rows are mapped and 16 are `left`.''')

swap('''the runner is built by the run commands (card `e12a99f9`, milestone 5); the 1800 default is''',
     '''the runner is built by the run commands, milestone 5; the 1800 default is''')
swap('''the runner is built by the run commands (card `e12a99f9`, milestone 5), and there is no table''',
     '''the runner is built by the run commands, milestone 5, and there is no table''')
swap('''cancelling through the handle is the bridge's, card `da7f6748` |''',
     '''cancelling a running attempt is the bridge's (Finding 9) |''')
swap('''(deviation "A launch carries a handle, not an `on_spawn` hook"); the bridge is card `da7f6748` |''',
     '''(deviation "A launch carries a handle, not an `on_spawn` hook"); cancelling a running attempt is the bridge's (Finding 9) |''')

rows = {
 "test_adopt_returns_the_recorded_result_without_dispatching:2494": ("reshaped", "`R::test_adopt[the recorded result is returned without dispatching]`", "the source run is the `RecordedRuns` port's answer"),
 "test_adopted_is_a_frozen_plain_value:2508": ("moved", "`D::test_adopted_is_a_frozen_plain_value`", ""),
 "test_an_attempt_at_or_below_the_floor_is_not_adopted:2516": ("reshaped", "`R::test_adopt[an attempt at or below the floor is not adopted]`, `P::test_adoptable_attempt`", ""),
 "test_an_orphaned_attempt_is_never_adopted:2526": ("reshaped", "`R::test_adopt[an orphaned started attempt is never adopted, a harness_error attempt is never adopted]`", "a valid file on disk does not rescue either"),
 "test_a_result_that_no_longer_validates_is_declined[3]:2560": ("reshaped", "`R::test_adopt_declines[a deleted result declines, a result that is not JSON declines, a result the model refuses declines]`", ""),
 "test_a_gate_that_fails_now_declines:2583": ("reshaped", "`R::test_adopt_declines[a gate that fails now declines]`", ""),
 "test_a_gate_that_raises_now_declines_rather_than_raising:2596": ("reshaped", "`R::test_adopt_declines[a gate that raises now declines]`", ""),
 "test_adopt_reads_the_journal_not_the_projection:2613": ("left", "—", "reading a run's events, never a projection, is the `RecordedRuns` adapter's (Finding 6)"),
 "test_adopt_reads_another_runs_journal:2624": ("reshaped", "`R::test_adopt[the recorded result is returned without dispatching]`", "the source is a port argument, nothing is copied (no attempt record)"),
 "test_adopt_finds_the_card_under_any_story_of_the_source_run:2650": ("reshaped", "`R::test_adopt[the card under another story is adopted]`, `P::test_recorded_phase`", ""),
 "test_a_phase_or_card_the_source_run_never_recorded_adopts_nothing_silently:2668": ("reshaped", "`R::test_adopt[a phase the source run never recorded adopts nothing, a card the source run never recorded adopts nothing]`", ""),
 "test_the_highest_ok_attempt_above_the_floor_is_adopted:2688": ("reshaped", "`R::test_adopt[the highest ok attempt above floor 0, the highest ok attempt above floor 1, nothing above floor 2]`", ""),
 "test_a_source_run_with_no_events_declines:2707": ("left", "—", "`R::test_adopt_declines[an unreadable source run declines, a source run with no events declines]` proves the decline; turning those events into `RecordedRunUnreadable` is the adapter's (Finding 6)"),
 "test_a_phase_without_a_result_model_adopts_none:2727": ("reshaped", "`R::test_adopt[a phase without a result model adopts None]`", ""),
 "test_a_source_event_that_fails_validation_declines:2741": ("left", "—", "`R::test_adopt_declines[an unreadable source run declines, a source run with no events declines]` proves the decline; turning those events into `RecordedRunUnreadable` is the adapter's (Finding 6)"),
 "test_a_source_event_whose_payload_is_not_json_declines:2760": ("left", "—", "`R::test_adopt_declines[an unreadable source run declines, a source run with no events declines]` proves the decline; turning those events into `RecordedRunUnreadable` is the adapter's (Finding 6)"),
 "test_a_source_run_whose_ok_attempt_carries_retired_usage_keys_is_still_adopted:2776": ("left", "—", "shedding retired usage keys while reading events is the adapter's (Finding 6); `runstore` already sheds them (`test_store.md`, `:705`)"),
 "test_an_adopted_phase_keeps_the_recorded_start:2811": ("reshaped", "`R::test_adopt[the recorded result is returned without dispatching]`", "the record carries `RECORDED_START` and `NOW`"),
 "test_a_limit_hit_waits_for_the_reset_then_dispatches_again:2921": ("reshaped", "`R::test_a_limit_hit_waits_for_the_reset_then_dispatches_again`, `R::test_the_limit_wait_is_recorded_on_the_phase`", "fake time: the sleeper moves the fake clock"),
 "test_a_limit_hit_uses_up_neither_the_retry_budget_nor_the_free_redispatch:2942": ("reshaped", "`R::test_limit_waits[a limit hit spends neither the retry budget nor the free redispatch]`", ""),
 "test_a_reset_beyond_the_cap_escalates_naming_the_reset_time:2958": ("reshaped", "`R::test_a_limit_hit_escalates[a reset beyond the cap escalates naming the reset time]`", ""),
 "test_a_cap_of_zero_never_waits:2974": ("reshaped", "`R::test_a_limit_hit_escalates[a cap of zero never waits]`", ""),
 "test_a_cap_above_the_wait_still_waits:2988": ("reshaped", "`R::test_limit_waits[a cap above the wait still waits]`", ""),
 "test_an_unknown_reset_backs_off_a_fixed_time:2998": ("reshaped", "`R::test_limit_waits[an unknown reset backs off a fixed time]`", ""),
 "test_an_unknown_reset_that_keeps_coming_back_escalates:3007": ("reshaped", "`R::test_a_limit_hit_escalates[an unknown reset that keeps coming back escalates]`", ""),
 "test_a_stop_during_the_wait_interrupts_it_without_failing_the_phase:3017": ("reshaped", "`R::test_a_stop_interrupts_the_wait[a stop during the wait interrupts it without failing the phase]`", ""),
 "test_the_default_stop_is_the_running_subtasks_signal:3044": ("reshaped", "`R::test_a_stop_interrupts_the_wait[a stop already requested interrupts before any sleep]`, `tests/modules/workflow/adapters/test_signal_stop_check.py::test_stop_requested`", "the runner is given a `StopCheck` (deviation \"A limit wait asks a stop check it is given\"); that it is given the running subtask's signal is wiring (Finding 8)"),
 "test_the_turn_allowance_covers_the_waits_and_is_zero_when_waiting_is_off:3060": ("reshaped", "`W::test_turn_allowance`", "a pure rule (Finding 10)"),
 "test_by_default_a_limit_hit_escalates_at_once_without_spending_any_budget:3088": ("reshaped", "`R::test_a_limit_hit_escalates[by default a limit hit escalates at once]`, `D::test_the_runner_settings_limit_defaults`", "the default cap is 0"),
 "test_a_harness_without_limit_reporting_keeps_the_ordinary_harness_error_path:3109": ("reshaped", "`R::test_a_harness_without_limit_reporting_keeps_the_ordinary_harness_error_path`", ""),
 "test_the_default_runner_factory_restores_the_runs_recorded_limit_wait:3120": ("left", "—", "the runner is built by the run commands, milestone 5"),
 "test_the_default_runner_factory_without_a_recorded_run_is_refused_not_given_a_default_wait:3139": ("left", "—", "the runner is built by the run commands, milestone 5"),
}
lines = s.split("\n")
for i, line in enumerate(lines):
    for name, (verdict, test, note) in rows.items():
        if line.startswith(f"| `{name}` |"):
            lines[i] = f"| `{name}` | {verdict} | {test} | {note} |"
s = "\n".join(lines)

swap('''- `R::test_the_phase_records`, `R::test_each_call_gets_its_own_redispatch`,
  `R::test_a_role_that_does_not_load_records_nothing`, `R::test_run_raises[an attempt folder that cannot be made]`,
  `R::test_the_redispatch[a usage-limit hit is never redispatched]`.''',
'''- `R::test_the_phase_records`, `R::test_each_call_gets_its_own_redispatch`,
  `R::test_a_role_that_does_not_load_records_nothing`, `R::test_run_raises[an attempt folder that cannot be made]`,
  `R::test_the_redispatch[a usage-limit hit is never redispatched]`.
- `W::test_limit_deadline`, `W::test_the_texts`, `P::test_recorded_phase`, `P::test_adoptable_attempt`,
  `P::test_the_warnings`: the waits' and the adoption's pure rules.
- `D::test_the_recorded_values_are_frozen`,
  `tests/modules/workflow/domain/test_errors.py::test_an_unreadable_recorded_run_carries_its_reason`: the recorded run's
  values.
- `tests/modules/workflow/application/ports/test_sleeper.py`, `tests/modules/workflow/application/ports/test_stop_check.py`,
  `tests/modules/workflow/application/ports/test_recorded_runs.py`: the three ports' fakes;
  `tests/modules/workflow/adapters/test_system_sleeper.py`: the sleeper's adapter.
- `R::test_a_limit_hit_escalates[a limit hit after six waits escalates]`, `R::test_limit_waits[a reset already past
  dispatches again without sleeping]`, `R::test_adopt[a gate warning does not stop the adoption]`,
  `R::test_adopt_propagates`.''')
p.write_text(s)
```

- [ ] **Step 3: Check the map**

Run: `` grep -n '^|' docs/project/engine-test-map/test_dispatch.md | grep -E 'card `|03\.4\.' ``
Expected: no output.
Run: ``awk -F'|' '/^\| `test_/{v=$3; gsub(/ /,"",v); if(v=="left")l++; else m++} END{print m, l, m+l}' docs/project/engine-test-map/test_dispatch.md``
Expected: `122 16 138`.
Run: `timeout 300 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py`
Expected: pass.

- [ ] **Step 4: Add the deviation**

Run `git log -1 --format=%h --grep="wait out a usage limit"` and note the hash (Task 5's commit). Append to the end of
`docs/project/engine-deviations.md` (one blank line after the last section), with that hash in place of `HASH`:

```markdown
## A limit wait asks a stop check it is given

- **`am`.** `AgentRunner.stop_requested` defaults to `None`, and then the usage-limit wait reads the `StopSignal` of
  `runtime.state.current_run`.
- **`unlit`.** `AgentRunnerService` is always given a `StopCheck` (`unlit/modules/workflow/application/ports/stop_check.py`)
  and asks it between the slices of a wait; `SignalStopCheck` answers a `StopSignal`'s `triggered`, and nothing looks up
  the running subtask. Handing the runner the running subtask's signal is the runtime's wiring (card `e12a99f9`).
- **Differs from.** `am`'s `test_dispatch.py:3044`; the `unlit` pin is
  `tests/modules/workflow/application/services/test_agent_runner.py::test_a_stop_interrupts_the_wait` and
  `tests/modules/workflow/adapters/test_signal_stop_check.py`.
- **Commit.** `HASH`.
- **Milestone 5.** The replay need expect nothing.
```

- [ ] **Step 5: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass.

- [ ] **Step 6: Commit**

```bash
git add docs/project/engine-test-map/test_dispatch.md docs/project/engine-deviations.md
git commit -m "docs: the waits' and adopt's rows of the test_dispatch map, its findings and one deviation"
```

---

## Self-review against the spec

- **Spec coverage.** §5.1 domain values: Task 1. §5.2 `limit_wait.py`: Task 2; `adoption.py`: Task 3. §5.3 ports:
  Task 4. §5.4 adapters: `SystemSleeper` in Task 4; `SignalStopCheck` in Task 4. §5.5 the wait: Task 5 (constructor in Task 4). §5.6 `adopt`: Task 6. §6 placement: re-checked with
  `xarch where` in each task. §7.1 fakes and rig: Task 4. §7.2: Task 2. §7.3: Task 3. §7.4 and the stricter redispatch
  row: Task 5. §7.5: Task 6. §7.6: Tasks 1 and 4 (`test_signal_stop_check.py` in Task 4). §8.1 rows,
  names, aliases, count: Task 7 Step 2 (the `:3044` row names the `R` row and `test_signal_stop_check.py`). §8.2 findings: Task 7 Step 2
  (6 and 8 rewritten in place, 10 and 11 added after 9). §8.3 no seam file: nothing written. §9 deviation: Task 7
  Step 4; the three "kept as `am` has them" behaviours are kept (a past `until` still writes both `started` records; no
  stop check when `remaining <= 0`; one clock read for the adoption's `ended_at`). §11 gates: every task's last steps.
- **Placeholder scan.** The only value filled in at run time is the deviation's `HASH`, taken from a stated `git log`
  command, since Task 5's commit cannot exist before it is made.
- **Type consistency.** `limit_deadline(hit, waits, unknown_waits, now, settings)` (Task 2) is what `run` calls in
  Task 5; `adoptable_attempt(attempts, floor)` and `recorded_phase(run, card_id, phase_name)` (Task 3) are what `adopt`
  calls in Task 6; `RecordedPhase.phase.started_at` (Task 1) is the adoption's `started_at`; `FakeSleeper(clock)`,
  `FakeStopCheck(answers)`, `FakeRecordedRuns(runs)` (Task 4) are what the rig and Tasks 5-6 build; `Rig.clock`,
  `.sleeper`, `.recorded` are what the assertions read.
- **Review Focus.** Each of its five lines names the test that pins it, in Tasks 2, 3 and 5.
<!-- task-pipeline: validated -->
