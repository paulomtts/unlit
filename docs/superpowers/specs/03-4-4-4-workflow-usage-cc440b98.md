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
