# 03.4.4.3 workflow: the runner of an agent phase

Card `bc8bb7ca`. Parent designs: `docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md` (below
"M4") and `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (below "P3"). Source: `am` at `74cc2a0`,
`/home/mtts/Code/agent-manager-pin/src/agent_manager/dispatch.py` lines 383-553 and 614-780 (`AgentRunner` without
its limit waits and `adopt`), and `runtime/walk.py` lines 169-215 (`bind_arguments`) and 284-376 (`GateVerdict`,
`gate_values`, `evaluate_gates`); tests `tests/test_dispatch.py`, the rows that
`docs/project/engine-test-map/test_dispatch.md` leaves to card `bc8bb7ca`.

## 1. Goal

After this card, `workflow` can run one agent phase to a terminal outcome, driven by a test over fakes:

- load the phase's role, resolve its harness and model, find the worktree to run in;
- per attempt: number and make the attempt folder, compose and write the brief (with the feedback of earlier
  attempts), build the dispatch record, record the attempt `started`, launch the harness through a port, classify how
  the attempt ended, run the phase's gates on an `ok` result, and record the attempt's outcome;
- retry within `retry.max_attempts` on the outcomes `retry.on` names, feeding each failure's detail back; give the
  first `harness_error` that did not time out one free extra dispatch; stop at once on a broken gate;
- record the phase `started`, then `done` or `failed`, and return the result or raise.

It also lands what the runner needs and nothing in the repository yet has: the `AgentLauncher` port with its adapter
over the `harness` module, a `PhaseJournal` port the runner records through, the gate evaluator (`bind_arguments`,
`gate_values`, `GateVerdict`, `evaluate_gates`), and two small read use cases in `harness`'s contract (the harness
names with the default, and the argv of one dispatch).

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| Pure rules go to `domain/` or `application/logic/`; what touches the world goes behind a port with an adapter; a sequence over ports is a service. The runner of an agent phase is a service. | M4 §3, lines 55-66; P3 §6, lines 138-140 |
| `AgentLauncher` is a `workflow` port over the `harness` module. | M4 §3, lines 64-65 |
| A port lands in the card whose own code first uses it; the dead-code guard refuses an unused Protocol. | M4 §3, lines 74-75 |
| Another module is reached only through its `contract/`, by a port of this module with an adapter over that module's controller (the `board` → `projects` pattern). | P3 §6, lines 135-136; M4 §5, lines 99-101 |
| The launch carries a caller-owned handle the caller can kill, not an `on_spawn` callback: the profile forbids calling callables in `domain/` and `logic/`; adapters and services may hold one. | M4 §5, lines 103-107 |
| Binding a phase's arguments and evaluating gates sit below `pygents`, in `application/`. | M4 §3, lines 55-56 and 69-73 |
| `pygents` only in `workflow/adapters/`; this card uses none. `pydantic` only where `xarch where` allows it. | M4 §3, line 69 |
| A move may reshape layout, never behaviour; an obvious defect is fixed and recorded in `docs/project/engine-deviations.md`. | P3 §6, lines 161-162; M4 §6, lines 123-124 |
| The engine speaks as `unlit` where a person, agent or repository sees text. | P3 §5, lines 112-116 |
| Tests reshaped to this repository's tiers, no private names, nothing skipped; the runtime's tests use a fake `AgentLauncher`. | P3 §7, lines 177-181; M4 §6, lines 118-119; M4 §7, lines 128-131 |
| No test waits on or asserts the wall clock: the clock is injected. | M4 §6, lines 120-122 |
| One map row per `am` test; every `Findings` entry ends with what closes it. | M4 §7, lines 128-131 |
| S4 runs before S6; nothing of S6 (the bridge, the walk, the runstore recording use case) exists when this card runs. | M4 §8, lines 149-151 |
| Gates `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` green; no `#` comments; contract-only docstrings. | `CLAUDE.md` |

## 3. What exists and is reused, not redone

- `workflow/domain/dispatch.py`: `RESULT_NAME`, `DEFAULT_TIMEOUT`, `Dispatch`, `HarnessAssignment`, `Target`,
  `ProcessEnd`, `ResultModel`, `Verdict`, `VerdictStatus`.
- `workflow/application/logic/dispatch.py`: `resolve_target`, `build_dispatch`, `exit_verdict`, `append_feedback`,
  `broken_gate_message`.
- `workflow/application/logic/brief.py`: `compose_brief`, `FEEDBACK_HEADING`, `RESULT_HEADING`.
- `workflow/application/services/attempt_service.py`: `AttemptService(files)` with `next_attempt`, `write_prompt`,
  `read_result`, `classify`.
- Ports and fakes: `DispatchFiles` (`LocalDispatchFiles`, `FakeDispatchFiles`), `RoleFiles` (`PackagedRoleFiles`,
  `FakeRoleFiles`).
- `workflow/domain/errors.py`: `AgentPhaseFailed`, `EngineError`, `LimitWaitInterrupted`.
- `workflow/domain/phases.py`: `AgentPhase` (`result` is a model class or `None`; there is no result-by-name table),
  `Retry`.
- `kernel/time.py` `Clock` (`now()`), `tests/fakes/fake_clock.py` `FakeClock`; `kernel/limits.py` `LimitHit`.
- `harness` contract: `Launch`, `Launched`, `LauncherUnsupported`, `IsolationUnavailable`, `LaunchRefused`,
  `LaunchHandle`, `Outcome`. Inside `harness` (not importable by `workflow`): `default_adapters()`, `DEFAULT_HARNESS`
  (`application/logic/registry.py`), `claude.build_command` (`application/logic/claude.py`).

## 4. Calls made here (the maintainer may overrule)

1. **The gate evaluator comes here, not in S6.** S6's walk cards (`c4d3cf88`, `ce03275f`) were cut to bring
   `bind_arguments`, `GateVerdict` and `evaluate_gates`, but S6 runs after S4 (M4 §8, line 151) and the runner cannot
   judge a result without them. This card brings them, with their own tests; the S6 cards reuse them and map
   `test_walk.py`'s rows onto these tests (or add rows), and do not bring them again.
2. **Recording goes through a `PhaseJournal` port that lands here with a fake only.** The runner is its first user. Its
   adapter needs a `runstore` contract command that does not exist; card `ce03275f` (03.4.6.4) is already told to add
   "the smallest use case it lacks in `runstore`'s contract", and lands the adapter over it. No adapter is written here.
3. **`harness` gains two read use cases**, `ListHarnesses` and `BuildCommand`. `workflow` must not import
   `harness`'s inner registry (P3 §6, lines 135-136), and the argv of a dispatch is the harness adapter's to build. This
   closes `test_dispatch.md` Finding 1.
4. **The launch handle is made by the launcher adapter, one per launch.** The application ring cannot name `harness`'s
   `LaunchHandle` (services import only their own module's contract). Reaching that handle to cancel a running attempt
   is the bridge's (card `da7f6748`, 03.4.6.2), which adds the way in; this card proves each launch gets a fresh,
   unkilled handle.
5. **A usage-limit hit ends the phase at once in this card.** The waits are card `cc440b98`'s (03.4.4.4). Until it
   lands, a verdict carrying a `limit` is terminal: not redispatched, not retried, the phase fails with that verdict.
   `am`'s default (`max_limit_wait_hours = 0`) also escalates at once; `cc440b98` replaces this branch and its detail
   text.
6. **`turn_allowance` stays with `cc440b98`.** It reads only that card's constants (`MAX_LIMIT_WAITS`,
   `LIMIT_MARGIN`, `UNKNOWN_RESET_BACKOFF`) and the limit-wait cap, and the map already leaves its test there
   (`test_dispatch.md`, row `:3060`).
7. **The runner is given its card folder's parent, the run folder.** It does not open it; the engine entry (card
   `e12a99f9`, 03.4.6.7) hands it the folder `runstore`'s `OpenRunFolder` answers. `test_dispatch.md` Finding 2 is
   re-pointed there (section 8).

## 5. Observable behaviour

### 5.1 New values in `workflow/domain/`

- `STDOUT_NAME = "stdout.log"` in `domain/dispatch.py`: the captured log of one attempt. A log, never read as a result.
- `HarnessNames(names: frozenset[str], default: str)`, frozen, in `domain/dispatch.py`: the harnesses that have an
  adapter and the one a role with no assignment goes to.
- `RunnerSettings`, frozen, in `domain/dispatch.py`: `story_id: str`, `card_id: str`, `run_folder: Path`,
  `launcher_mode: str`, `harness_map: Mapping[str, HarnessAssignment]` (default empty), `harness_timeout: float | None`
  (default `None`, meaning no run default), `harness_timeouts: Mapping[str, float]` (default empty). The card folder is
  `run_folder / card_id`.
- In a new `domain/journal.py`:
  - `PhaseRecord(name, kind, status, started_at, ended_at, detail)`, frozen: `kind` is `"agent"` or `"deterministic"`;
    `status` is `"started"`, `"done"` or `"failed"`; `ended_at` and `detail` may be `None`.
  - `AttemptRecord(n, dispatch, status, exit_code, duration, prompt_path, result_path, stdout_path)`, frozen: `status`
    is `"started"` or a `VerdictStatus`; `exit_code` and `duration` are `None` on `started`.
- In `domain/errors.py`:
  - `LaunchFailed(kind: str, message: str)`, a `RuntimeError`: the harness could not be started for an attempt; its
    text is `f"{kind}: {message}"`.
  - `JournalBusy(RuntimeError)`: the journal gave up on a write after its own retries.
- In a new `domain/gate_verdict.py`: `GateVerdict(kind, detail)`, frozen. `kind` is `"pass"`, `"warn"`, `"fail"` or
  `"broken"`. `detail` is `None` for `pass`; for `fail` it holds `gate`, `verdict` (the mapping), `message`; for
  `broken` it holds `gate`, `reason` (`"raised"` or `"not_a_mapping"`), `error`, and `returned_type` for
  `not_a_mapping`; for `warn` it holds `warnings`, the messages this evaluation added.
- `RESERVED_CONTEXT_KEYS` (`card`, `card_details`, `parent_story_details`, `branch`, `base`, `base_branch`,
  `worktree`, `repo_dir`, `commands`, `spec_path`, `plan_path`, as in `am`'s `walk.py:41-53`), in `domain/gate_verdict.py`
  beside `GateVerdict` (the planner may place it elsewhere in `domain/` if `xarch where` says so; S6 reuses it).

### 5.2 Pure rules (`application/logic/`)

- `timeout_for(phase_name, overrides, run_default) -> float` in `logic/dispatch.py`: `overrides[phase_name]` when
  present, else `run_default` when not `None`, else `DEFAULT_TIMEOUT` (1800.0). No bounds are checked: `2.0` passes
  through; an override for another phase is never read.
- `bind_arguments(fn, values, args=None, *, phase, function) -> dict[str, Any]` in a new `logic/binding.py`, as
  `am`'s `walk.py:169-215`: only parameters `fn` declares are bound, by name, from `values` overlaid by `args`;
  `*args`/`**kwargs` are skipped; an `args` key `fn` does not take raises `EngineError` (`phase`, `function`,
  `parameter` = the key) "the document declares args key ..., which this function does not take (it takes: ...)"; a
  required parameter with no value raises `EngineError` "no value for a required parameter (available: ...)"; a
  positional-only parameter that has a value raises `EngineError` "is positional-only, and the engine binds every
  argument by name". It reads the signature only; it never calls `fn` (the `no-callbacks` guard).
- `gate_values(context, phase_name, result) -> dict[str, Any]` in `logic/binding.py`: `context` plus `result` under
  `"result"`, and under `phase_name` too unless `phase_name` is in `RESERVED_CONTEXT_KEYS`.

### 5.3 `evaluate_gates(phase, values, warnings) -> GateVerdict` (`application/services/gate_evaluation.py`)

As `am`'s `walk.py:304-376`, a service because it calls the gates. For each gate of `phase.gates` in order, named by
its `__name__` (or `repr` when it has none):

- its keyword arguments are `bind_arguments(gate, values, phase=phase.name, function=name)`; an `EngineError` from
  binding propagates unchanged (a wiring bug, not a verdict);
- a gate that raises an `Exception` → `broken`, `reason` `"raised"`, `error` the exception; a `BaseException` that is
  not an `Exception` is not caught;
- `None` → next gate;
- not a `Mapping` → `broken`, `reason` `"not_a_mapping"`, `returned_type` the type's name, `error` an `EngineError`
  (`phase`, `function` = the gate) "gate returned <type>; a gate returns None to pass or a mapping verdict to fail, and
  anything else would be read as a pass by accident";
- a mapping holding `warn` → append `f"phase {phase!r} gate {name!r} warned: {verdict['warn']}"` to `warnings` and go on;
- any other mapping → `fail`, `message` `f"phase {phase!r} gate {name!r} failed: k=v, ..."` (keys sorted).

Evaluation stops at the first `fail` or `broken`; warnings appended before it stay. With none of those: `warn` if
anything was appended, else `pass`.

### 5.4 The port `AgentLauncher` (`application/ports/agent_launcher.py`)

- `harnesses() -> HarnessNames`: the harness names that have an adapter, and the default harness.
- `launch(dispatch: Dispatch, *, mode: str, stdout_path: Path) -> ProcessEnd`: build the argv of `dispatch`'s harness,
  start it in `dispatch.cwd` under the launcher mode `mode` with its output in `stdout_path`, end it after
  `dispatch.timeout` seconds, and answer how it ended, with the usage-limit hit already read (`None` after a clean exit,
  a timeout, or when none is reported). Raises `LaunchFailed` when the argv cannot be built or the process cannot be
  started; then no process is running.

The fake, `tests/fakes/fake_agent_launcher.py` `FakeAgentLauncher(files, results, ends, names)`: `files` is the
`FakeDispatchFiles` the runner uses; `results[i]` is attempt `i+1`'s result text (or `None` for no file), `ends[i]` its
`ProcessEnd` or a `BaseException` to raise, the last of each repeating; each `launch` appends `(dispatch, mode,
stdout_path)` to `calls`, appends the text at `dispatch.prompt_path` in `files` to `prompts`, stores a log line at
`stdout_path` and the canned result at `dispatch.result_path` straight into `files.files` (as bytes, never through
`write_text`, so `files.calls` and `files.writes` hold only what the runner and the service did), then answers or
raises. `harnesses()`
answers `names` (default `HarnessNames(frozenset({"fake"}), "fake")`).

### 5.5 The adapter `HarnessLauncher` (`adapters/harness_launcher.py`)

Wraps the `harness` controller through a private `Protocol` of the three calls it makes (the `ProjectsCurrentProject`
pattern, `unlit/modules/board/adapters/projects_current_project.py`):

- `harnesses()` → `ListHarnesses()` → `Harnesses(names, default)` → `HarnessNames(frozenset(names), default)`.
- `launch(dispatch, mode=, stdout_path=)`:
  1. `BuildCommand(harness, model, cwd, prompt_path, result_path)` from the dispatch; `CommandRefused(kind, message)`
     raises `LaunchFailed(kind, message)` and nothing is launched.
  2. `Launch(mode, tuple(argv), dispatch.cwd, dispatch.timeout, stdout_path, LaunchHandle())`: a new handle for every
     launch, never reused, never killed by the adapter.
  3. `Launched(outcome, limit)` → `ProcessEnd(outcome.exit_code, outcome.timed_out, outcome.duration, limit)`.
     `LauncherUnsupported(kind, reason)` → `LaunchFailed("LauncherUnsupported", f"{kind}: {reason}")`.
     `IsolationUnavailable(mode, detail)` → `LaunchFailed("IsolationUnavailable", f"{mode}: {detail}")`.
     `LaunchRefused(kind, message)` → `LaunchFailed(kind, message)`.

### 5.6 `harness` gains two use cases (contract and controller)

- `ListHarnesses()` → `Harnesses(names: tuple[str, ...], default: str)`: the names of `default_adapters()`, sorted, and
  `DEFAULT_HARNESS`. Today: `(("claude",), "claude")`. No failure variant: it reads nothing.
- `BuildCommand(harness, model, cwd, prompt_path, result_path)` → `CommandBuilt(argv: tuple[str, ...])` from that
  harness adapter's `build_command`, or `CommandRefused(kind, message)`: `kind` `"LookupError"` with
  `f"no adapter for harness {harness!r} (adapters: ...)"` when the name has none, or `"ValueError"` with the adapter's
  own message (a relative path, a wrong harness). Any other exception propagates.

Both are exported from `unlit/modules/harness/contract/__init__.py`. Nothing in `cli/` uses them.

### 5.7 The port `PhaseJournal` (`application/ports/phase_journal.py`)

- `record_phase(story_id: str, card_id: str, phase: PhaseRecord) -> None`
- `record_attempt(story_id: str, card_id: str, phase_name: str, attempt: AttemptRecord) -> None`

Either may raise `JournalBusy` when the journal gave up after its own retries; any other error propagates. Fire-only
for the runner: its tests use `Mock(spec=PhaseJournal)` (`AGENTS.md`, "a fire-only port is a mock with a spec") and
read `mock_calls`. No adapter in this card (call 2).

### 5.8 `DispatchFiles` and `AttemptService` gain the attempt folder

- `DispatchFiles.make_folder(path)`: make the folder at `path` with its missing parents; an existing folder is kept;
  the file system's `OSError` otherwise. `LocalDispatchFiles` (real files) and `FakeDispatchFiles` (adds the folder and
  every parent to `folders`, and raises the `OSError` that `files` holds at `path`, the way `write_text` does)
  implement it. Each call appends `("make_folder", path)` to `calls`.
- `AttemptService.open_attempt(card_folder, phase) -> tuple[int, Path]`: `n = next_attempt(card_folder, phase)`, then
  makes `card_folder / f"{phase}.{n}"` and returns `(n, that folder)`. An `OSError` raises `EngineError` naming the phase,
  the folder and the error, from it.

### 5.9 `AgentRunner` (`application/services/agent_runner.py`)

Built with `AgentRunner(*, roles: RoleFiles, launcher: AgentLauncher, journal: PhaseJournal, attempts: AttemptService,
clock: Clock, settings: RunnerSettings)`. It holds `warnings: list[str]`, empty when built, appended to by gate warnings
and redispatches across calls. `run(phase: AgentPhase, context: Mapping[str, Any], rendered: RenderedPrompt) -> Any`
returns the phase's result (the validated result's JSON dump, or `None` for a phase whose `result` is `None`) or raises.

**Before anything is recorded** (a failure here records nothing and launches nothing):

1. `role = roles.load(phase.role)`; `RoleBundleError` propagates.
2. `names = launcher.harnesses()`; `target = resolve_target(role, settings.harness_map, names.names,
   default_harness=names.default, phase=phase.name)`; its `EngineError` propagates.
3. `cwd = Path(context["worktree"])`; a missing or `None` worktree raises `EngineError(phase=phase.name)` "cannot
   dispatch: the context has no worktree to run the harness in (the worktree phase runs before any agent phase that
   writes)".

**Then** `started_at = clock.now()` and `record_phase(PhaseRecord(phase.name, "agent", "started", started_at, None,
None))`. The budget is `phase.retry.max_attempts` (1 with no retry block); `retry_on` is `phase.retry.on` (empty with
none).

**One attempt** (`am` `_attempt`):

1. `(n, folder) = attempts.open_attempt(settings.run_folder / settings.card_id, phase.name)`.
2. `brief = compose_brief(role, rendered, result_path=None if phase.result is None else folder / RESULT_NAME,
   result_model=phase.result)`; `prompt_path = attempts.write_prompt(replace(rendered, text=append_feedback(brief,
   feedback)), folder)`. The brief is composed from `rendered` every attempt, so a retry carries exactly one result
   contract, its own result path, and every earlier feedback block oldest first.
3. `timeout = timeout_for(phase.name, settings.harness_timeouts, settings.harness_timeout)`; `dispatch =
   build_dispatch(target=target, role=role, cwd=cwd, prompt_path=prompt_path, attempt_dir=folder, timeout=timeout)`.
4. `record_attempt(phase.name, AttemptRecord(n, dispatch, "started", None, None, prompt_path, dispatch.result_path,
   folder / STDOUT_NAME))`, before the launch.
5. `end = launcher.launch(dispatch, mode=settings.launcher_mode, stdout_path=folder / STDOUT_NAME)`.
6. `verdict = attempts.classify(end, None if phase.result is None else dispatch.result_path, phase.result)`. The log is
   never opened.
7. On `ok` only: `gates = evaluate_gates(phase, gate_values(context, phase.name, verdict.result), self.warnings)`.
   `fail` → `Verdict("gate_failed", detail=gates.detail["message"], result=verdict.result)`; `broken` →
   `Verdict("gate_failed", detail=broken_gate_message(phase.name, gates.detail), fatal=True, result=verdict.result)`;
   `pass` and `warn` keep `ok`. A result-less phase runs its gates with `result` `None`.
8. `record_attempt(phase.name, AttemptRecord(n, dispatch, verdict.status, end.exit_code, end.duration, prompt_path,
   dispatch.result_path, folder / STDOUT_NAME))`.

**The loop** (`am` `__call__`, minus the limit waits):

- `ok` → `record_phase(..., "done", started_at, clock.now(), None)` and return `verdict.result`.
- A verdict with `limit` set → the loop ends (call 5).
- The first `harness_error` of the call that is not `timed_out` → one more dispatch with the same feedback (none
  added), not counted against the budget; append `f"phase {phase.name!r}: attempt {n} ended harness_error
  ({verdict.detail}); dispatching once more"` (with `n` the recorded attempt number).
- Otherwise the attempt counts; the loop ends when the verdict is `fatal`, its status is not in `retry_on`, or the
  counted attempts reach the budget; else `verdict.detail or verdict.status` is appended to the feedback and the next
  attempt runs.

After the loop: `detail = verdict.detail or verdict.status`; `record_phase(..., "failed", started_at, clock.now(),
detail)`; raise `AgentPhaseFailed(phase.name, outcome=verdict.status, detail=detail, result=verdict.result)`.

**Errors after the phase is `started`:** `JournalBusy` propagates with no further record (the phase stays `started`
for a resume). Any other `Exception` (a `LaunchFailed`, an unbindable gate's `EngineError`, a prompt that cannot be
written, a failing attempt record) → `record_phase(..., "failed", started_at, clock.now(), f"{type(e).__name__}:
{e}")`, then it propagates unchanged and is not redispatched. A `BaseException` that is not an `Exception` (a gate's
control-flow signal) propagates with no record.

### 5.10 Deviations (sections in `docs/project/engine-deviations.md`)

1. **A launch carries a handle, not an `on_spawn` hook.** `am`: `_spawn_kwargs` inspects the launcher's signature and
   passes `bridge.current_spawn_hook()` (or `None` outside a bridge call) as `on_spawn`. `unlit`: the launcher adapter
   hands every `Launch` a fresh `LaunchHandle`; nothing inspects a signature. Differs from: `test_dispatch.py:2350`,
   `:2366`, `:2378`. Milestone 5: no recording sees the hook; the replay expects nothing different.
2. **A launch that cannot start is `LaunchFailed`.** `am`: the launcher's own exception (`UnsupportedLauncherError`,
   `IsolationUnavailableError`, `ValueError`, `OSError`) propagates and the phase's detail is that class and text.
   `unlit`: the adapter turns each refusal into `LaunchFailed(kind, message)`, so the phase's detail is
   `"LaunchFailed: <kind>: <message>"`. Differs from: `test_dispatch.py:1324`, `:1879`. Milestone 5: a recording whose
   phase failed to launch shows the `LaunchFailed:` prefix in its phase detail.

Each section follows the file's style (the `am` behaviour, the `unlit` behaviour, differs from, the commit, the line for
milestone 5).

## 6. Placement (checked with `uv run xarch where`; the planner re-runs it before creating each file)

| Path | Part | Test |
|---|---|---|
| `unlit/modules/workflow/application/services/agent_runner.py` | services | integration: `tests/modules/workflow/application/services/test_agent_runner.py` |
| `unlit/modules/workflow/application/services/gate_evaluation.py` | services | integration: `tests/modules/workflow/application/services/test_gate_evaluation.py` |
| `unlit/modules/workflow/application/logic/binding.py` | logic | unit: `tests/modules/workflow/application/logic/test_binding.py` |
| `unlit/modules/workflow/application/logic/dispatch.py` (`timeout_for`) | logic | unit: `tests/modules/workflow/application/logic/test_dispatch.py` |
| `unlit/modules/workflow/application/ports/agent_launcher.py` | ports | integration: `tests/modules/workflow/application/ports/test_agent_launcher.py` |
| `unlit/modules/workflow/application/ports/phase_journal.py` | ports | reached by `test_agent_runner.py` (mock with spec) |
| `unlit/modules/workflow/adapters/harness_launcher.py` | adapters | unit: `tests/modules/workflow/adapters/test_harness_launcher.py` |
| `unlit/modules/workflow/domain/journal.py`, `domain/gate_verdict.py`, additions to `domain/dispatch.py`, `domain/errors.py` | domain | through the tests above |
| `unlit/modules/harness/contract/commands.py`, `results.py`, `application/controller.py` | harness contract and controller | integration: `tests/modules/harness/application/test_list_harnesses.py`, `test_build_command.py` |
| `tests/fakes/fake_agent_launcher.py` | fakes | |

## 7. Tests

`R` is `tests/modules/workflow/application/services/test_agent_runner.py`. Its rows build an `AgentRunner` over
`FakeRoleFiles` (an `explorer` role), `FakeAgentLauncher`, `Mock(spec=PhaseJournal)`, `AttemptService(FakeDispatchFiles)`
and `FakeClock`, with absolute paths (`/data/unlit/runs/r1` as the run folder, `/work/tree` as the worktree). A
helper may read the journal mock's calls as `(phase, status)` and `(n, status)` pairs. Each test is a parametrized
table where cases share a shape, one row per case, each with an `id`.

### 7.1 Unit: `tests/modules/workflow/application/logic/test_binding.py` (pure)

- `test_bind_arguments`: only declared parameters are bound; `args` overlays `values`; `**kwargs` gets nothing; a
  default fills a missing value.
- `test_bind_arguments_refuses`: an `args` key not taken; a required parameter with no value; a positional-only
  parameter: each an `EngineError` with its `phase`, `function`, `parameter` and whole reason.
- `test_gate_values`: the result under `result` and the phase name; a reserved phase name (`worktree`) keeps the
  context's value.

### 7.2 Unit: `tests/modules/workflow/application/logic/test_dispatch.py` (added)

- `test_timeout_for`: override wins; run default next; neither is 1800; an override for another phase is not read;
  sub-floor values `2.0` and `2.5` pass through.

### 7.3 Integration: `tests/modules/workflow/application/services/test_gate_evaluation.py`

- `test_evaluate_gates`: no gates → pass; `None` → pass; a warn → `warn` with the message appended once; a failing
  mapping → `fail` with the sorted `k=v` message; a raise → `broken`/`raised`; a `str` and an empty `list` →
  `broken`/`not_a_mapping` with `returned_type`; a warn before a fail keeps the warning and returns `fail`; a fail
  stops later gates (a later gate is not called).
- `test_an_unbindable_gate_propagates`: `EngineError` with `phase`, `function`, `parameter`.
- `test_a_control_flow_signal_is_not_caught`: a gate raising a `BaseException` subclass propagates.

### 7.4 Integration: `tests/modules/workflow/application/ports/test_agent_launcher.py`

The fake against the port, in the shape of `test_dispatch_files.py`: canned results land at the result path; the
prompt is read back; the last result and end repeat; a scripted exception is raised; `harnesses()` answers its names.
`test_dispatch_files.py` gains rows for `make_folder` (parents made, an existing folder kept).

### 7.5 Unit: `tests/modules/workflow/adapters/test_harness_launcher.py`

Over a hand-written stub of the private controller protocol that answers canned results and records the commands it
was sent (the `_Answering` shape of `tests/modules/board/adapters/test_projects_current_project.py`; the results are
read back, so no `Mock`):

- `test_harnesses`: `Harnesses(("claude",), "claude")` → `HarnessNames(frozenset({"claude"}), "claude")`.
- `test_launch`: `Launched` → the `ProcessEnd` with the limit; the `BuildCommand` fields are the dispatch's; the
  `Launch` carries the argv as built, `dispatch.cwd`, `dispatch.timeout`, the mode and the stdout path.
- `test_launch_refuses`: `CommandRefused`, `LauncherUnsupported`, `IsolationUnavailable`, `LaunchRefused` → each its
  `LaunchFailed(kind, message)` (section 5.5); after `CommandRefused` no `Launch` is sent.
- `test_every_launch_gets_a_fresh_unkilled_handle`: two launches, two distinct `LaunchHandle`s, neither `killed`.

`tests/modules/workflow/adapters/test_local_dispatch_files.py` gains `make_folder` rows on real files under `tmp_path`.

### 7.6 Integration: `tests/modules/harness/application/test_list_harnesses.py`, `test_build_command.py`

Given/When/Then tables through `HarnessController`, one row per result variant: `ListHarnesses` answers
`Harnesses(("claude",), "claude")` (closes Finding 1: the names and default are the harness module's real ones);
`BuildCommand` for `claude` with absolute paths answers the claude argv; an unknown harness and a relative `cwd` answer
`CommandRefused` with the whole message.

### 7.7 Integration: `tests/modules/workflow/application/services/test_attempt_service.py` (added)

- `test_open_attempt`: the first attempt makes `<phase>.1` in the card folder (parents made); an existing `<phase>.1`
  gives `<phase>.2`.
- `test_open_attempt_refuses`: an `OSError` held in `FakeDispatchFiles.files` at the attempt folder's path, raised by `make_folder`, is an
  `EngineError` naming the phase and the folder.

### 7.8 Integration: `R` (the runner)

Each row states its journal pairs and launcher calls in full.

- `test_run_returns`: a valid result with passing gates is the phase result (phase `started`, `done`; attempt 1
  `started`, `ok`; the prompt and result are in `/data/unlit/runs/r1/<card>/explore.1`, not under the worktree); a spec
  phase (`SpecResult`) returns its JSON dump; a result-less phase returns `None` (no result contract, no file read);
  a result class (`CriticResult`) is used directly; schema retried then ok under `Retry(2, ("schema_invalid",))`.
- `test_run_fails`: a persistently invalid result retries to `max_attempts` then fails `schema_invalid`; non-JSON is
  `schema_invalid` and retried; a spec result missing `path` fails `schema_invalid`; a spec attempt with no result file
  is `harness_error`; a gate failure outside `retry.on` is dispatched once; a phase with no retry block dispatches
  exactly once; `gate_failed` not in `on` with attempts left is dispatched once. Each: outcome, detail, attempt
  pairs, phase `failed` with that detail.
- `test_the_four_outcomes_are_recorded_as_themselves`: `ok`, `schema_invalid`, `gate_failed`, `harness_error`.
- `test_the_launcher_gets_the_attempts_dispatch`: the one call's dispatch equals `build_dispatch` of the attempt
  (harness, model, role, cwd, prompt, result path, resolved timeout) with the settings' mode and `stdout.log` in the
  attempt folder.
- `test_the_terminal_attempt_record`: exit code, duration and status of a clean exit; a timeout records `exit_code`
  `None` and its duration.
- `test_the_runner_never_opens_the_log`: no entry of `FakeDispatchFiles.calls` names `stdout.log`, after a clean exit,
  a non-zero exit and a timeout (the fake launcher's own log is stored outside `calls`, section 5.4).
- `test_the_redispatch`: a harness error redispatched once and the second attempt can succeed (warning names
  attempt 1); an ok first attempt dispatches once; the redispatch brief carries no feedback; the warning names the
  recorded attempt number on a folder that already held `explore.1` and `explore.2` (attempt 3); a redispatch does not
  spend the budget; redispatch plus a spent budget stops at budget plus one; a harness error after a schema retry is
  still redispatched; a second harness error after it fails the phase; two harness errors fail the phase; a phase with
  no retry block still gets it; a non-zero exit is redispatched; a result-less phase redispatches a bad exit; a broken
  gate on the redispatch fails at once; a timeout is never redispatched; a verdict with a usage-limit hit is never
  redispatched and fails the phase with its detail (call 5).
- `test_timeouts`: each attempt records the timeout resolved for its phase; the launcher's dispatch carries it; a
  redispatch keeps it; a timed-out attempt under an override is dispatched once with it.
- `test_gates_through_the_runner`: a retryable gate failure redispatches with the gate's message as feedback; a gate
  failure keeps the dispatch's own result on `AgentPhaseFailed.result`; a raising gate, a `str` gate, an empty-list
  gate each stop after one dispatch as fatal `gate_failed` with the `broken_gate_message` text, budget 3 and `on`
  listing `gate_failed`; a warning gate passes and warns once; a warning before a failing gate is kept once; a failing
  gate records the rendered message as the phase detail; a result-less phase runs its gates against `None`.
- `test_run_raises`: an unbindable gate (`EngineError`, `parameter` `provided_verification`, detail starting
  `"EngineError: phase 'explore', function 'output_gate', parameter 'provided_verification': no value for a required
  parameter"`, one launch, phase `failed`); a gate's control-flow signal (propagates, no `failed` record); a launcher
  raising `LaunchFailed` (no redispatch, attempt only `started`, phase `failed` with `"LaunchFailed: ..."`); a launcher
  raising `OSError` (phase `failed` with `"OSError: ..."`); a prompt that cannot be written (`EngineError` naming
  `prompt.txt`, nothing launched, phase `failed`); a failing `record_attempt` (`RuntimeError` propagates, phase
  `failed`, nothing launched).
- `test_run_refuses_before_recording`: no worktree, and a worktree `None` (`EngineError` naming the phase and
  "worktree"); an unknown harness from the map (`resolve_target`'s `EngineError`); in each, no journal call and no
  launch.
- `test_a_busy_journal_propagates_without_a_failed_record`: `JournalBusy` from `record_phase(done)` and from
  `record_attempt`: the same instance propagates, the recorded phase statuses are `started` then (for the first row)
  `done` attempted, and no `failed` is recorded.
- `test_the_brief`: the prompt the launcher is pointed at is the full `compose_brief` text; the result contract embeds
  the result schema; a result-less phase gets no contract; the recorded prompt path is the launcher's
  `dispatch.prompt_path`; a role with no methodology still composes; a methodology's own headings survive.
- `test_feedback_through_the_runner`: a retry prompt carries the feedback after exactly one contract; a third attempt
  carries both blocks, oldest first, with one contract; each attempt's prompt names its own result path; a retry
  changes only the result path and the feedback.
- `test_the_harness_names_come_from_the_launcher`: with no harness map entry, the role goes to the launcher's default
  harness and its policy model.

## 8. Test map

### 8.1 `docs/project/engine-test-map/test_dispatch.md` (edited)

Replace every row naming card `bc8bb7ca` (line 55, lines 78-154). Rows left to `cc440b98` stay as they are.

| `am` test | verdict | target |
|---|---|---|
| `:101` attempt directory outside the worktree | reshaped | `R::test_run_returns[a valid result with passing gates is the phase result]` and `S::test_open_attempt` |
| `:613`, `:631`, `:664`, `:703`, `:748` | reshaped | `R::test_run_returns`, `R::test_the_launcher_gets_the_attempts_dispatch` (`:631`: no process can start but through the port; the Popen trap has no counterpart, the service imports no process code), `R::test_the_terminal_attempt_record` (`:664`; no usage keys exist in `AttemptRecord`), `R::test_the_runner_never_opens_the_log` (`:703`, one row per variant), `:748` the timeout row |
| `:767`, `:793`, `:808`, `:838`, `:851` | reshaped | `R::test_run_fails`, `R::test_the_redispatch` |
| `:876`-`:1061`, `:1302` | reshaped | `R::test_the_redispatch` rows |
| `:1119` | reshaped | `L::test_timeout_for` |
| `:1173`, `:1961` (production runner factory) | left | the runner factory is built by the run commands, milestone 5; the 1800 default is `L::test_timeout_for[neither is 1800]` |
| `:1185` | left | `RunnerSettings` is frozen and built per runner; no default table is shared |
| `:1202`, `:1226`, `:1246`, `:1265` | reshaped | `R::test_timeouts`; `:1226` also `A::test_launch` |
| `:1288` | left | an unknown keyword is Python's refusal; nothing of `unlit`'s own |
| `:1324` | reshaped | `R::test_run_raises[a launcher raising LaunchFailed ...]` (deviation 2) |
| `:1344`-`:1585`, `:1676` | reshaped | `R::test_gates_through_the_runner`, `R::test_run_fails`; `:1543` and `:1608` `R::test_run_raises` and `G::...` |
| `:1622`, `:1651` (shared evaluator) | reshaped | `R::test_gates_through_the_runner` (a failing and a broken gate); the evaluator itself `G::test_evaluate_gates` |
| `:1693` | reshaped | `R::test_run_returns[a result-less phase returns None]` (there is no table to need an entry in) |
| `:1742`, `:1759`, `:1776` | reshaped | `R::test_run_returns`, `R::test_run_fails` |
| `:1790`, `:1943`, `:2271` | left | a phase's `result` is its class (`domain/phases.py`); there is no result-model table by name |
| `:1805` | reshaped | `R::test_run_refuses_before_recording` |
| `:1818` | reshaped | `R::test_run_raises[a failing record_attempt ...]`; that the event and row are one transaction is `runstore`'s |
| `:1842` | reshaped | `R::test_the_four_outcomes_are_recorded_as_themselves` |
| `:1879` | reshaped | `R::test_run_raises[a launcher raising OSError ...]` |
| `:1903[2]` | reshaped | `R::test_a_busy_journal_propagates_without_a_failed_record` |
| `:1992`-`:2099`, `:2186`, `:2254` | reshaped | `R::test_the_brief`, `R::test_run_returns` |
| `:2116` | reshaped | `R::test_run_raises[a prompt that cannot be written ...]` |
| `:2142`, `:2162`, `:2204`, `:2226` | reshaped | `R::test_feedback_through_the_runner` |
| `:2294`, `:2313` | reshaped | `R::test_run_returns`, `R::test_run_fails` |
| `:2350`, `:2378` | left | no `on_spawn` hook and no signature inspection: a launch carries a `LaunchHandle` (deviation 1); cancelling through it is proved where the bridge is brought (`test_bridge.md`) |
| `:2366` | reshaped | `A::test_every_launch_gets_a_fresh_unkilled_handle` |

Each reshaped row names the exact parametrized ids the plan writes. Also:

- "Where each name went": `STDOUT_NAME` → `domain/dispatch.py`; `_spawn_kwargs` → not brought (deviation 1);
  `AgentRunner` → `application/services/agent_runner.py`, its `timeout_for` → `logic/dispatch.py`, `turn_allowance` →
  card `cc440b98`; new: `AgentLauncher`, `HarnessLauncher`, `FakeAgentLauncher`, `PhaseJournal`, `PhaseRecord`,
  `AttemptRecord`, `LaunchFailed`, `JournalBusy`, `HarnessNames`, `RunnerSettings`; `walk.bind_arguments`,
  `gate_values`, `GateVerdict`, `evaluate_gates`, `RESERVED_CONTEXT_KEYS` → their files (call 1).
- The count line under "Tests", recounted.
- Findings 1: "Closed by card `bc8bb7ca` (03.4.4.3)" becomes "Proved by `tests/modules/harness/application/
  test_list_harnesses.py` and `R::test_the_harness_names_come_from_the_launcher`. None, by design." (or move it to the
  closed wording the README uses). Finding 2 is re-pointed: "the runner is given the run folder; that it is the folder
  `OpenRunFolder` answers is the engine entry's wiring. Closed by card `e12a99f9` (03.4.6.7)."
- New finding: "**The journal port has no adapter yet** (`PhaseJournal`); the runner's records are proved against a
  mock with the port's spec. Closed by card `ce03275f` (03.4.6.4)."
- New finding: "**A usage-limit hit ends the phase at once** until the waits land. Closed by card `cc440b98`
  (03.4.4.4)."
- "Added": the binding, gate-evaluation, adapter, port, harness and `open_attempt` tests.

### 8.2 No seam file

`steps.json` has no `dispatch` call (the map's header says so); no `steps_seam_*.md` is written.

## 9. Out of scope

- Usage-limit waiting, `MAX_LIMIT_WAITS` and the other limit constants, `turn_allowance`, `adopt`, `Adopted`,
  `_recorded_phase`: card `cc440b98` (03.4.4.4).
- The `PhaseJournal` adapter and the `runstore` contract command it needs: card `ce03275f` (03.4.6.4).
- Reaching the launch handle to cancel a running attempt; the stop signal's default; the thread bridge: card
  `da7f6748` (03.4.6.2).
- `test_walk.py`'s map (`test_walk.md`), `subtask_context`, `run_one_step`, recording a step's phase: cards
  `c4d3cf88` and `ce03275f`, which reuse the evaluator of call 1.
- Building a runner from a run's recorded settings (the runner factory), the workflow controller's use cases, the CLI:
  S6 card `e12a99f9` and milestone 5.
- Any change to `tests/scenario/` or the `am` checkout.

## 10. Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end of the card and after each
task of the plan. The meta-tests in `tests/architecture/` (map rows name real tests, findings name their closing, no
wall clock) are part of the first.

## 11. Risk

The card is large: about 300 lines of `am` source across the runner and the gate evaluator, two ports, an adapter, two
harness use cases and about 77 map rows. The plan should order its tasks so each leaves the gates green on its own:
harness use cases; domain values and pure rules; the gate evaluator; the files port's `make_folder` and
`open_attempt`; the launcher port, fake and adapter; the journal port and the runner; the map and deviations.

---

# 03.4.4.3 workflow: the runner of an agent phase — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `workflow` runs one agent phase to a terminal outcome over ports (role files, a harness launcher, a phase
journal, the attempt files, a clock), with its gate evaluator, its two new ports, the launcher's adapter over the
`harness` module and two new `harness` read use cases, all proved over fakes under `uv run pytest -q`.

**Architecture:** `harness` gains `ListHarnesses` and `BuildCommand` in its contract and controller. `workflow` gains
domain values (`STDOUT_NAME`, `HarnessNames`, `RunnerSettings`, `PhaseRecord`, `AttemptRecord`, `GateVerdict`,
`RESERVED_CONTEXT_KEYS`, `LaunchFailed`, `JournalBusy`), pure rules (`timeout_for`, `bind_arguments`, `gate_values`),
two services (`GateEvaluationService`, `AgentRunnerService`), `AttemptService.open_attempt` over a new
`DispatchFiles.make_folder`, two ports (`AgentLauncher`, `PhaseJournal`), the adapter `HarnessLauncher` over the
`harness` controller, and the fake `FakeAgentLauncher`. Then the test map and two deviations.

**Tech Stack:** Python 3.13, pydantic 2 (domain only), pytest, `unittest.mock.Mock(spec=...)`, ruff, xarch
(`uv run xarch where`, `uv run xarch check --strict`).

**Spec:** `docs/superpowers/specs/03-4-4-3-workflow-the-bc8bb7ca.md` (copied in full above).

## Calls made by the planner (each forced by the profile; checked by running `xarch check --strict` on a scratch file)

1. **The runner's class is `AgentRunnerService`, not `AgentRunner`.** The profile's `parts.services.holds.classes.names`
   is `*Service`; `class AgentRunner` in `application/services/` is refused ("AgentRunner does not match *Service").
   The file stays `application/services/agent_runner.py` and its test `test_agent_runner.py`, as the spec places them.
2. **The gate evaluator is a class, `GateEvaluationService.evaluate(phase, values, warnings)`, injected into the
   runner.** A top-level function in `services/` is a `weak` finding ("services/ ... holds classes"), and a service may
   not build another service ("only bootstrap/ may build"). So `AgentRunnerService` takes `gates:
   GateEvaluationService` as one more keyword argument, and its tests pass `GateEvaluationService()`.
3. **`BuildCommand`'s fields are `harness, model, prompt_path, result_path, cwd`** (the spec lists `cwd` third). In the
   spec's order its five fields are five of `Dispatch`'s seven in the same order, and the `no-twins` guard refuses it
   twice (against `workflow`'s and `runs`' `Dispatch`). Moving `cwd` last passes. The fields are the spec's; only the
   order differs.
4. **Test rows.** `am`'s `:793` (non-JSON, retried, then ok) ends `ok`, so it is a row of `R::test_run_returns`, not of
   `R::test_run_fails`. Rows whose shape differs from their table's (the redispatch brief, a gate's feedback, the
   dispatch's own result on a gate failure, an unbindable gate, a control-flow signal, a role that does not load, the
   prompt path) are standalone tests beside the table; the map names them.

## Global Constraints

- Gates, all green after every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (`# noqa`, `# type: ignore`, `# pragma:` excepted). Docstrings state the
  contract only: never history, implementation, or a comparison with `am`.
- `pygents` nowhere in this card. `pydantic` only in `domain/`. `application/` and its tests import no library.
- `workflow` reaches `harness` only through `unlit.modules.harness.contract`, and only from `workflow/adapters/` and
  that adapter's unit test.
- No test reaches a private name; nothing skipped or `xfail`; no test reads or waits on the wall clock (the clock is
  `FakeClock(NOW)`).
- Every table test is one `@pytest.mark.parametrize("a, b, c", [pytest.param(..., id="...")])`; its body has no `if`,
  `match`, `try`, `for` or `while` statement (a comprehension is fine). A case of another shape is a standalone test.
- Error texts copied below are exact; never paraphrase them.
- Never touch `tests/scenario/`, `/home/mtts/Code/agent-manager-pin`, `architecture/unlit/unlit.yaml`,
  `tests/architecture/test_rules.py`, or `unlit/bootstrap/`.
- If `uv run xarch check --strict` reports something these steps cannot fix without loosening the profile, a guard or a
  test, stop and report it; do not move code to escape a rule.
- If `uv run ruff check` reports only import order (`I001`), run `uv run ruff check --fix` and re-run.
- Never `pkill`/`killall`; stop a stuck command with `timeout 300 ...`.

## Review Focus

1. **A gate with no `__name__`** (a `functools.partial`, a callable object): it is named by its `repr` in every
   message, never an `AttributeError`. Pinned by Task 3's `G::test_evaluate_gates[a gate with no name is named by its
   repr]`.
2. **An attempt folder that cannot be made** (a file in the way, no permission): an `EngineError` naming the phase and
   the folder, the phase recorded `failed`, nothing launched. Pinned by Task 4's `S::test_open_attempt_refuses` and
   Task 6's `R::test_run_raises[an attempt folder that cannot be made]`.
3. **A role whose bundle does not load**: its `RoleBundleError` propagates, and nothing is recorded or launched. Pinned
   by Task 6's `R::test_a_role_that_does_not_load_records_nothing`.
4. **One runner used for two phases**: each `run` call gets its own one-shot redispatch, and `warnings` keeps both
   calls' lines. Pinned by Task 6's `R::test_each_call_gets_its_own_redispatch`.
5. **A launch that cannot start for each reason the harness gives** (no adapter, a relative path, an unsupported mode,
   an unavailable isolation, a refused launch): one `LaunchFailed` each, and after a refused build no launch is sent.
   Pinned by Task 5's `A::test_launch_refuses` and Task 1's `test_build_command`.

## File structure

| File | Responsibility |
|---|---|
| `unlit/modules/harness/contract/commands.py` (modify) | `ListHarnesses`, `BuildCommand` |
| `unlit/modules/harness/contract/results.py` (modify) | `Harnesses`, `CommandBuilt`, `CommandRefused`, `BuildCommandResult` |
| `unlit/modules/harness/contract/__init__.py` (modify) | export the six names |
| `unlit/modules/harness/application/controller.py` (modify) | `list_harnesses`, `build_command` |
| `tests/modules/harness/application/test_list_harnesses.py` (create) | integration: `ListHarnesses` |
| `tests/modules/harness/application/test_build_command.py` (create) | integration: `BuildCommand`, one row per variant |
| `unlit/modules/workflow/domain/dispatch.py` (modify) | `STDOUT_NAME`, `HarnessNames`, `RunnerSettings` |
| `unlit/modules/workflow/domain/journal.py` (create) | `PhaseRecord`, `AttemptRecord` |
| `unlit/modules/workflow/domain/gate_verdict.py` (create) | `RESERVED_CONTEXT_KEYS`, `GateVerdict` |
| `unlit/modules/workflow/domain/errors.py` (modify) | `LaunchFailed`, `JournalBusy` |
| `unlit/modules/workflow/application/logic/dispatch.py` (modify) | `timeout_for` |
| `unlit/modules/workflow/application/logic/binding.py` (create) | `bind_arguments`, `gate_values` |
| `unlit/modules/workflow/application/services/gate_evaluation.py` (create) | `GateEvaluationService` |
| `unlit/modules/workflow/application/ports/dispatch_files.py` (modify) | `make_folder` |
| `unlit/modules/workflow/adapters/local_dispatch_files.py` (modify) | `make_folder` on the disk |
| `tests/fakes/fake_dispatch_files.py` (modify) | `make_folder` in memory |
| `unlit/modules/workflow/application/services/attempt_service.py` (modify) | `open_attempt` |
| `unlit/modules/workflow/application/ports/agent_launcher.py` (create) | the `AgentLauncher` Protocol |
| `tests/fakes/fake_agent_launcher.py` (create) | `FakeAgentLauncher` |
| `unlit/modules/workflow/adapters/harness_launcher.py` (create) | `HarnessLauncher` over the `harness` controller |
| `unlit/modules/workflow/application/ports/phase_journal.py` (create) | the `PhaseJournal` Protocol |
| `unlit/modules/workflow/application/services/agent_runner.py` (create) | `AgentRunnerService` |
| tests under `tests/modules/workflow/` (create or modify, per task) | each task's tests |
| `docs/project/engine-test-map/test_dispatch.md` (modify) | the runner's rows, findings, names, count, added |
| `docs/project/engine-deviations.md` (modify) | two sections |

The planner ran `uv run xarch where` for every new path: each answer named the part above (`domain/`, `application/
logic/`, `application/services/`, `application/ports/`, `adapters/`, the fakes folder) and the test placement used
below. Re-run it before creating each file.

Abbreviations used in the plan's prose: `R` is `tests/modules/workflow/application/services/test_agent_runner.py`, `G`
`tests/modules/workflow/application/services/test_gate_evaluation.py`, `S`
`tests/modules/workflow/application/services/test_attempt_service.py`, `A`
`tests/modules/workflow/adapters/test_harness_launcher.py`, `L` `tests/modules/workflow/application/logic/test_dispatch.py`.

---

### Task 1: `harness` lists its harnesses and builds one dispatch's argv

**Files:**
- Modify: `unlit/modules/harness/contract/commands.py` (append), `unlit/modules/harness/contract/results.py` (append),
  `unlit/modules/harness/contract/__init__.py`, `unlit/modules/harness/application/controller.py`
- Test: `tests/modules/harness/application/test_list_harnesses.py`, `tests/modules/harness/application/test_build_command.py`

**Interfaces:**
- Consumes: `default_adapters() -> dict[str, HarnessAdapter]` and `DEFAULT_HARNESS = "claude"` from
  `unlit/modules/harness/application/logic/registry.py`; an adapter's `build_command(d) -> list[str]`, which reads `d`'s
  `harness`, `model`, `cwd`, `prompt_path`, `result_path` and raises `ValueError` on a relative path; the test helper
  `controller()` in `tests/modules/harness/application/helpers.py`.
- Produces (exported from `unlit.modules.harness.contract`):
  - `ListHarnesses()`; `Harnesses(names: tuple[str, ...], default: str)`
  - `BuildCommand(harness: str, model: str, prompt_path: Path, result_path: Path, cwd: Path)`
  - `CommandBuilt(argv: tuple[str, ...])`, `CommandRefused(kind: str, message: str)`,
    `BuildCommandResult = CommandBuilt | CommandRefused`
  - `HarnessController.list_harnesses(cmd: ListHarnesses) -> Harnesses`,
    `HarnessController.build_command(cmd: BuildCommand) -> BuildCommandResult`

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/harness/application/test_list_harnesses.py`:

```python
"""Use case: list the harnesses that have an adapter, and the default one."""
import pytest

from tests.modules.harness.application.helpers import controller
from unlit.modules.harness.contract import Harnesses, ListHarnesses


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, ListHarnesses(), Harnesses(("claude",), "claude"),
                 id="the shipped adapters sorted and the default harness"),
])
def test_list_harnesses(given, when, then):
    assert controller(**given).list_harnesses(when) == then
```

Create `tests/modules/harness/application/test_build_command.py`:

```python
"""Use case: build the argv that runs one dispatch's harness."""
from pathlib import Path

import pytest

from tests.modules.harness.application.helpers import controller
from unlit.modules.harness.contract import BuildCommand, CommandBuilt, CommandRefused

PROMPT = Path("/data/unlit/runs/r1/bf8e415b/explore.1/prompt.txt")
RESULT = Path("/data/unlit/runs/r1/bf8e415b/explore.1/result.json")
CWD = Path("/work/tree")
CLAUDE_ARGV = (
    "claude",
    "--model",
    "sonnet",
    "--dangerously-skip-permissions",
    "-p",
    f"Read {PROMPT} and follow the instructions in it exactly. It is your complete brief for this task.",
)
RELATIVE_CWD = (
    "Dispatch.cwd must be absolute, got 'work/tree': the harness starts in the worktree, so a relative path would"
    " resolve inside it -- and a result file written there gets committed (D4 keeps it outside)"
)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, BuildCommand("claude", "sonnet", PROMPT, RESULT, CWD), CommandBuilt(CLAUDE_ARGV),
                 id="claude with absolute paths builds the claude argv"),
    pytest.param({}, BuildCommand("codex", "o-whatever", PROMPT, RESULT, CWD),
                 CommandRefused("LookupError", "no adapter for harness 'codex' (adapters: claude)"),
                 id="a harness with no adapter is refused"),
    pytest.param({}, BuildCommand("claude", "sonnet", PROMPT, RESULT, Path("work/tree")),
                 CommandRefused("ValueError", RELATIVE_CWD), id="a relative cwd is refused with the adapter's message"),
])
def test_build_command(given, when, then):
    assert controller(**given).build_command(when) == then
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest -q tests/modules/harness/application/test_list_harnesses.py tests/modules/harness/application/test_build_command.py`
Expected: collection errors, `ImportError: cannot import name 'Harnesses'` / `'BuildCommand'`.

- [ ] **Step 3: Add the commands**

Append to `unlit/modules/harness/contract/commands.py`:

```python


@dataclass(frozen=True)
class ListHarnesses:
    """List the harnesses that have an adapter, and the harness a role with no assignment goes to."""


@dataclass(frozen=True)
class BuildCommand:
    """Build the argv that runs the harness `harness` with `model` on the brief at `prompt_path`, its result file at
    `result_path`, started in `cwd`. Nothing is read, made or started."""

    harness: str
    model: str
    prompt_path: Path
    result_path: Path
    cwd: Path
```

- [ ] **Step 4: Add the results**

Append to `unlit/modules/harness/contract/results.py`:

```python


@dataclass(frozen=True)
class Harnesses:
    """The names of the harnesses that have an adapter, sorted, and `default`, the harness a role with no assignment
    goes to."""

    names: tuple[str, ...]
    default: str


@dataclass(frozen=True)
class CommandBuilt:
    """The argv of the dispatch: plain strings, never a shell string."""

    argv: tuple[str, ...]


@dataclass(frozen=True)
class CommandRefused:
    """No argv was built: `kind` is `LookupError` when the harness has no adapter and `ValueError` when its adapter
    refused the dispatch; `message` says why."""

    kind: str
    message: str


BuildCommandResult = CommandBuilt | CommandRefused
```

- [ ] **Step 5: Export them**

In `unlit/modules/harness/contract/__init__.py`, add `BuildCommand` and `ListHarnesses` to the import from
`unlit.modules.harness.contract.commands`, add `BuildCommandResult`, `CommandBuilt`, `CommandRefused` and `Harnesses`
to the import from `unlit.modules.harness.contract.results` (keep each list sorted the way ruff's isort wants it), and
append to `__all__`:

```python
    "ListHarnesses",
    "Harnesses",
    "BuildCommand",
    "CommandBuilt",
    "CommandRefused",
    "BuildCommandResult",
```

- [ ] **Step 6: Add the two controller methods**

In `unlit/modules/harness/application/controller.py`, add the import
`from unlit.modules.harness.application.logic.registry import DEFAULT_HARNESS, default_adapters`, add `BuildCommand`,
`BuildCommandResult`, `CommandBuilt`, `CommandRefused`, `Harnesses`, `ListHarnesses` to the import from
`unlit.modules.harness.contract`, and append to `HarnessController`:

```python
    def list_harnesses(self, cmd: ListHarnesses) -> Harnesses:
        """`Harnesses(names, default)`: the names of the shipped adapters, sorted, and the default harness. Reads
        nothing and cannot fail."""
        return Harnesses(names=tuple(sorted(default_adapters())), default=DEFAULT_HARNESS)

    def build_command(self, cmd: BuildCommand) -> BuildCommandResult:
        """`CommandBuilt(argv)` from the adapter of `cmd.harness`. `CommandRefused("LookupError", ...)` when that
        harness has no adapter; `CommandRefused("ValueError", ...)` with the adapter's own message when it refuses the
        dispatch (a path that is not absolute). Any other exception propagates."""
        adapters = default_adapters()
        adapter = adapters.get(cmd.harness)
        if adapter is None:
            return CommandRefused(
                kind="LookupError",
                message=f"no adapter for harness {cmd.harness!r} (adapters: {', '.join(sorted(adapters)) or 'none'})",
            )
        try:
            argv = adapter.build_command(cmd)
        except ValueError as error:
            return CommandRefused(kind="ValueError", message=str(error))
        return CommandBuilt(argv=tuple(argv))
```

- [ ] **Step 7: Run the tests and the gates**

Run: `uv run pytest -q tests/modules/harness/application/test_list_harnesses.py tests/modules/harness/application/test_build_command.py`
Expected: 4 passed.
Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green (`OK: no violations`).

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/harness/contract unlit/modules/harness/application/controller.py \
  tests/modules/harness/application/test_list_harnesses.py tests/modules/harness/application/test_build_command.py
git commit -m "feat(harness): ListHarnesses and BuildCommand read use cases"
```

---

### Task 2: The runner's values and pure rules

**Files:**
- Modify: `unlit/modules/workflow/domain/dispatch.py`, `unlit/modules/workflow/domain/errors.py`,
  `unlit/modules/workflow/application/logic/dispatch.py`
- Create: `unlit/modules/workflow/domain/journal.py`, `unlit/modules/workflow/domain/gate_verdict.py`,
  `unlit/modules/workflow/application/logic/binding.py`
- Test: `tests/modules/workflow/domain/test_dispatch.py`, `tests/modules/workflow/domain/test_errors.py`,
  `tests/modules/workflow/application/logic/test_dispatch.py` (append), `tests/modules/workflow/application/logic/test_binding.py` (create)

**Interfaces:**
- Consumes: `HarnessAssignment`, `Dispatch`, `VerdictStatus`, `DEFAULT_TIMEOUT` (`domain/dispatch.py`); `EngineError`
  (`domain/errors.py`).
- Produces:
  - `domain/dispatch.py`: `STDOUT_NAME = "stdout.log"`; `HarnessNames(names: frozenset[str], default: str)`;
    `RunnerSettings(story_id: str, card_id: str, run_folder: Path, launcher_mode: str, harness_map:
    Mapping[str, HarnessAssignment] = {}, harness_timeout: float | None = None, harness_timeouts: Mapping[str, float] =
    {})`, all frozen.
  - `domain/journal.py`: `PhaseRecord(name, kind, status, started_at, ended_at, detail)`,
    `AttemptRecord(n, dispatch, status, exit_code, duration, prompt_path, result_path, stdout_path)`, frozen.
  - `domain/gate_verdict.py`: `RESERVED_CONTEXT_KEYS: tuple[str, ...]`; `GateVerdict(kind, detail)`, frozen.
  - `domain/errors.py`: `LaunchFailed(kind, message)` (`.kind`, `.message`, text `f"{kind}: {message}"`);
    `JournalBusy(RuntimeError)`.
  - `logic/dispatch.py`: `timeout_for(phase_name: str, overrides: Mapping[str, float], run_default: float | None) -> float`.
  - `logic/binding.py`: `bind_arguments(fn, values, args=None, *, phase: str, function: str) -> dict[str, Any]`;
    `gate_values(context: Mapping[str, Any], phase_name: str, result: Any) -> dict[str, Any]`.

- [ ] **Step 1: Write the failing domain tests**

In `tests/modules/workflow/domain/test_dispatch.py`, add the line `from dataclasses import FrozenInstanceError`
right after `import math`, and replace the existing `from unlit.modules.workflow.domain.dispatch import ...` line with

```python
from unlit.modules.workflow.domain.dispatch import (
    DEFAULT_TIMEOUT,
    STDOUT_NAME,
    Dispatch,
    HarnessAssignment,
    HarnessNames,
    RunnerSettings,
    Verdict,
)
```

then append:

```python


SETTINGS = RunnerSettings(story_id="2143808b", card_id="bf8e415b", run_folder=Path("/data/unlit/runs/r1"),
                          launcher_mode="direct")


def test_the_log_of_an_attempt_is_stdout_log():
    assert STDOUT_NAME == "stdout.log"


def test_the_runner_settings_default_to_no_assignment_and_no_timeouts():
    assert (dict(SETTINGS.harness_map), SETTINGS.harness_timeout, dict(SETTINGS.harness_timeouts)) == ({}, None, {})


def test_the_runner_settings_cannot_be_changed():
    with pytest.raises(FrozenInstanceError):
        SETTINGS.harness_timeout = 5.0


def test_harness_names_compare_by_value():
    assert HarnessNames(frozenset({"claude", "fake"}), "claude") == HarnessNames(frozenset({"fake", "claude"}), "claude")
```

In `tests/modules/workflow/domain/test_errors.py`, replace the import of `unlit.modules.workflow.domain.errors` with

```python
from unlit.modules.workflow.domain.errors import (
    AgentPhaseFailed,
    EngineError,
    JournalBusy,
    LaunchFailed,
    LimitWaitInterrupted,
    RoleBundleError,
    WorkflowError,
)
```

and append:

```python


def test_a_launch_failure_carries_its_kind_and_message():
    error = LaunchFailed("IsolationUnavailable", "bwrap: bwrap --bind / / true exited 1")
    assert (error.kind, error.message, str(error)) == (
        "IsolationUnavailable", "bwrap: bwrap --bind / / true exited 1",
        "IsolationUnavailable: bwrap: bwrap --bind / / true exited 1")
    assert isinstance(error, RuntimeError)


def test_a_busy_journal_is_a_runtime_error():
    error = JournalBusy("the journal gave up after 5 attempt(s)")
    assert (str(error), isinstance(error, RuntimeError)) == ("the journal gave up after 5 attempt(s)", True)
```

- [ ] **Step 2: Write the failing logic tests**

In `tests/modules/workflow/application/logic/test_dispatch.py`, add `timeout_for` to the import from
`unlit.modules.workflow.application.logic.dispatch`, then append:

```python


@pytest.mark.parametrize("phase, overrides, run_default, then", [
    pytest.param("explore", {"explore": 120.0}, 600.0, 120.0, id="the phase override wins"),
    pytest.param("spec", {"explore": 120.0}, 600.0, 600.0, id="the run default is next"),
    pytest.param("explore", {}, None, 1800.0, id="neither is 1800"),
    pytest.param("spec", {"explore": 120.0}, None, 1800.0, id="only another phase's override is 1800"),
    pytest.param("explore", {"integrate": 300.0}, 600.0, 600.0, id="an override for another phase is not read"),
    pytest.param("explore", {"explore": 2.0}, 2.5, 2.0, id="a sub-floor override passes through"),
    pytest.param("spec", {"explore": 2.0}, 2.5, 2.5, id="a sub-floor run default passes through"),
])
def test_timeout_for(phase, overrides, run_default, then):
    assert timeout_for(phase, overrides, run_default) == then
```

Create `tests/modules/workflow/application/logic/test_binding.py`:

```python
import pytest

from unlit.modules.workflow.application.logic.binding import bind_arguments, gate_values
from unlit.modules.workflow.domain.errors import EngineError

RESULT = {"summary": "explored the tree"}


def two(result, worktree):
    return None


def defaulted(result, mode="fast"):
    return None


def variadic(result, *args, **kwargs):
    return None


def positional(result, /):
    return None


@pytest.mark.parametrize("fn, values, args, then", [
    pytest.param(two, {"result": 1, "worktree": "/w", "card": "c"}, None, {"result": 1, "worktree": "/w"},
                 id="only declared parameters are bound"),
    pytest.param(two, {"result": 1, "worktree": "/w"}, {"worktree": "/x"}, {"result": 1, "worktree": "/x"},
                 id="args overlay values"),
    pytest.param(variadic, {"result": 1, "card": "c"}, None, {"result": 1}, id="variadic parameters get nothing"),
    pytest.param(defaulted, {"result": 1}, None, {"result": 1}, id="a default fills a missing value"),
    pytest.param(defaulted, {"result": 1, "mode": "slow"}, None, {"result": 1, "mode": "slow"},
                 id="a value replaces a default"),
])
def test_bind_arguments(fn, values, args, then):
    assert bind_arguments(fn, values, args, phase="explore", function="g") == then


@pytest.mark.parametrize("fn, values, args, parameter, reason", [
    pytest.param(two, {"result": 1, "worktree": "/w"}, {"branch": "b"}, "branch",
                 "the document declares args key 'branch', which this function does not take (it takes: result, "
                 "worktree)", id="an args key the function does not take"),
    pytest.param(two, {"result": 1}, None, "worktree", "no value for a required parameter (available: result)",
                 id="a required parameter with no value"),
    pytest.param(two, {}, None, "result", "no value for a required parameter (available: nothing)",
                 id="no value at all names nothing available"),
    pytest.param(positional, {"result": 1}, None, "result",
                 "is positional-only, and the engine binds every argument by name", id="a positional-only parameter"),
])
def test_bind_arguments_refuses(fn, values, args, parameter, reason):
    with pytest.raises(EngineError) as caught:
        bind_arguments(fn, values, args, phase="explore", function="g")

    assert (caught.value.phase, caught.value.function, caught.value.parameter, caught.value.reason) == (
        "explore", "g", parameter, reason)


@pytest.mark.parametrize("context, phase, result, then", [
    pytest.param({"card": "c"}, "explore", RESULT, {"card": "c", "result": RESULT, "explore": RESULT},
                 id="the result is under result and the phase name"),
    pytest.param({"worktree": "/w"}, "worktree", RESULT, {"worktree": "/w", "result": RESULT},
                 id="a reserved phase name keeps the context's value"),
    pytest.param({}, "spec", None, {"result": None, "spec": None}, id="a result of None is bound too"),
])
def test_gate_values(context, phase, result, then):
    assert gate_values(context, phase, result) == then
```

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest -q tests/modules/workflow/domain tests/modules/workflow/application/logic`
Expected: collection errors: `cannot import name 'STDOUT_NAME'`, `'JournalBusy'`, `'timeout_for'`, and
`No module named 'unlit.modules.workflow.application.logic.binding'`.

- [ ] **Step 4: Add the dispatch values**

In `unlit/modules/workflow/domain/dispatch.py`: change `from dataclasses import dataclass` to
`from dataclasses import dataclass, field`, add `from collections.abc import Mapping` above it, add after the
`DEFAULT_TIMEOUT` docstring:

```python

STDOUT_NAME = "stdout.log"
"""The captured log of one attempt, in its attempt folder: a log, never read as a result."""
```

and add after the `Target` class:

```python


@dataclass(frozen=True)
class HarnessNames:
    """The harness names that have an adapter, and `default`, the harness a role with no assignment goes to."""

    names: frozenset[str]
    default: str


@dataclass(frozen=True)
class RunnerSettings:
    """What a runner of one card's agent phases is bound to.

    The card's attempt folders are in `run_folder / card_id`. `launcher_mode` is the run's launcher mode. `harness_map`
    assigns a harness and model per role name. `harness_timeout` is the run's default attempt timeout in seconds, or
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

- [ ] **Step 5: Add the journal records**

Create `unlit/modules/workflow/domain/journal.py`:

```python
"""What the runner records about a phase and about each attempt at it."""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal

from unlit.modules.workflow.domain.dispatch import Dispatch, VerdictStatus

PhaseKind = Literal["agent", "deterministic"]
"""Whether an agent or a step carries a phase out."""

PhaseStatus = Literal["started", "done", "failed"]
"""Where a phase stands."""

AttemptStatus = Literal["started"] | VerdictStatus
"""Where an attempt stands: `started` until it ends, then how it ended."""


@dataclass(frozen=True)
class PhaseRecord:
    """One phase of a card as recorded: `ended_at` is `None` while it is `started`; `detail` says why a `failed` phase
    failed and is `None` otherwise."""

    name: str
    kind: PhaseKind
    status: PhaseStatus
    started_at: datetime
    ended_at: datetime | None
    detail: str | None


@dataclass(frozen=True)
class AttemptRecord:
    """One attempt at a phase as recorded, numbered from 1 within the phase: `exit_code` and `duration` are `None`
    while it is `started`."""

    n: int
    dispatch: Dispatch
    status: AttemptStatus
    exit_code: int | None
    duration: float | None
    prompt_path: Path
    result_path: Path
    stdout_path: Path
```

- [ ] **Step 6: Add the gate verdict**

Create `unlit/modules/workflow/domain/gate_verdict.py`:

```python
"""What one pass over a phase's gates concluded, and the context keys no phase result may replace."""

from dataclasses import dataclass
from typing import Any, Literal

RESERVED_CONTEXT_KEYS = (
    "card",
    "card_details",
    "parent_story_details",
    "branch",
    "base",
    "base_branch",
    "worktree",
    "repo_dir",
    "commands",
    "spec_path",
    "plan_path",
)
"""The context keys the engine owns: a phase named after one does not bind its result under its own name."""

GateKind = Literal["pass", "warn", "fail", "broken"]
"""What a pass over the gates concluded."""


@dataclass(frozen=True)
class GateVerdict:
    """What one pass over a phase's gates concluded.

    `detail` is `None` for `pass`. For `fail` it holds `gate` (the gate's name), `verdict` (the mapping it returned) and
    `message`. For `broken` it holds `gate`, `reason` (`"raised"` or `"not_a_mapping"`), `error` (the gate's exception,
    or the `EngineError` that names a value that is not a mapping) and, for `not_a_mapping`, `returned_type`. For
    `warn` it holds `warnings`, the messages this pass added.
    """

    kind: GateKind
    detail: dict[str, Any] | None
```

- [ ] **Step 7: Add the two errors**

Append to `unlit/modules/workflow/domain/errors.py`:

```python


class LaunchFailed(RuntimeError):
    """The harness could not be started for an attempt, and no process is running.

    `kind` names the refusal (the refusing error's class name, `LauncherUnsupported` or `IsolationUnavailable`);
    `message` says why. The text is `"<kind>: <message>"`.
    """

    def __init__(self, kind: str, message: str) -> None:
        self.kind = kind
        self.message = message
        super().__init__(f"{kind}: {message}")


class JournalBusy(RuntimeError):
    """The journal gave up on a write after its own retries; the write did not happen."""
```

- [ ] **Step 8: Add `timeout_for`**

In `unlit/modules/workflow/application/logic/dispatch.py`, change the domain import to
`from unlit.modules.workflow.domain.dispatch import DEFAULT_TIMEOUT, RESULT_NAME, Dispatch, HarnessAssignment, ProcessEnd, Target, Verdict`
and append:

```python


def timeout_for(phase_name: str, overrides: Mapping[str, float], run_default: float | None) -> float:
    """The seconds an attempt of `phase_name` gets: its entry in `overrides`, else `run_default` when it is not `None`,
    else `DEFAULT_TIMEOUT`. No bound is checked; an entry for another phase is never read."""
    if phase_name in overrides:
        return overrides[phase_name]
    if run_default is not None:
        return run_default
    return DEFAULT_TIMEOUT
```

- [ ] **Step 9: Add the binding rules**

Create `unlit/modules/workflow/application/logic/binding.py`:

```python
"""Binding a function's arguments by name from a table of values, and the table a phase's gates are bound from."""

import inspect
from collections.abc import Callable, Mapping
from typing import Any

from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.gate_verdict import RESERVED_CONTEXT_KEYS

_VARIADIC = (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD)


def bind_arguments(
    fn: Callable[..., Any],
    values: Mapping[str, Any],
    args: Mapping[str, Any] | None = None,
    *,
    phase: str,
    function: str,
) -> dict[str, Any]:
    """The keyword arguments for `fn`, by name, from `values` overlaid by `args`; `fn` is read, never called.

    Only the parameters `fn` declares are bound; `*args` and `**kwargs` get nothing, and a parameter with a default and
    no value is left out. `EngineError` with `phase`, `function` and the offending `parameter` when `args` holds a key
    `fn` does not take, when a required parameter has no value, or when a positional-only parameter has one.
    """
    given = {} if args is None else args
    parameters = inspect.signature(fn).parameters
    for key in given:
        if key not in parameters:
            raise EngineError(
                f"the document declares args key {key!r}, which this function does not "
                f"take (it takes: {', '.join(parameters) or 'nothing'})",
                phase=phase,
                function=function,
                parameter=key,
            )
    supplied = {**values, **given}
    bound: dict[str, Any] = {}
    for parameter in parameters.values():
        if parameter.kind in _VARIADIC:
            continue
        if parameter.name not in supplied:
            if parameter.default is inspect.Parameter.empty:
                raise EngineError(
                    f"no value for a required parameter (available: {', '.join(sorted(supplied)) or 'nothing'})",
                    phase=phase,
                    function=function,
                    parameter=parameter.name,
                )
            continue
        if parameter.kind is inspect.Parameter.POSITIONAL_ONLY:
            raise EngineError(
                "is positional-only, and the engine binds every argument by name",
                phase=phase,
                function=function,
                parameter=parameter.name,
            )
        bound[parameter.name] = supplied[parameter.name]
    return bound


def gate_values(context: Mapping[str, Any], phase_name: str, result: Any) -> dict[str, Any]:
    """The table a phase's gates are bound from: `context`, with `result` under `"result"` and under `phase_name`
    too, unless `phase_name` is one of `RESERVED_CONTEXT_KEYS`."""
    values = {**context, "result": result}
    if phase_name not in RESERVED_CONTEXT_KEYS:
        values[phase_name] = result
    return values
```

- [ ] **Step 10: Run the tests and the gates**

Run: `uv run pytest -q tests/modules/workflow/domain tests/modules/workflow/application/logic`
Expected: all pass.
Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 11: Commit**

```bash
git add unlit/modules/workflow/domain unlit/modules/workflow/application/logic tests/modules/workflow/domain \
  tests/modules/workflow/application/logic
git commit -m "feat(workflow): the runner's records, settings, errors, timeout_for and argument binding"
```

---

### Task 3: `GateEvaluationService`

**Files:**
- Create: `unlit/modules/workflow/application/services/gate_evaluation.py`
- Test: `tests/modules/workflow/application/services/test_gate_evaluation.py`

**Interfaces:**
- Consumes: Task 2 `bind_arguments`, `GateVerdict`; `EngineError`; `AgentPhase`, `Step` (`domain/phases.py`, each has
  `.name` and `.gates: tuple[Callable[..., Any], ...]`).
- Produces: `GateEvaluationService()` with
  `.evaluate(phase: Step | AgentPhase, values: Mapping[str, Any], warnings: list[str]) -> GateVerdict`.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/workflow/application/services/test_gate_evaluation.py`:

```python
import pytest

from unlit.modules.workflow.application.services.gate_evaluation import GateEvaluationService
from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.phases import AgentPhase

VALUES = {"result": {"summary": "explored the tree"}}
WARNED = "phase 'explore' gate 'warning' warned: coverage dipped"
NOT_A_MAPPING = (
    "; a gate returns None to pass or a mapping verdict to fail, and anything else would be read as a pass by accident"
)


def passing(result):
    return None


def warning(result):
    return {"warn": "coverage dipped"}


def blocked(result):
    return {"blocked": "x"}


def blocked_with_detail(result):
    return {"detail": "d", "blocked": "x"}


def raising(result):
    raise RuntimeError("the gate itself is broken")


def chatty(result):
    return "looks fine to me"


def empty_list(result):
    return []


def needs_more(result, provided_verification):
    return None


class Unnamed:
    def __call__(self, result):
        return {"blocked": "x"}

    def __repr__(self):
        return "Unnamed()"


class ControlSignal(BaseException):
    """A control-flow signal: a `BaseException` that is not an `Exception`."""


def signalling(result):
    raise ControlSignal()


def explore(*gates) -> AgentPhase:
    return AgentPhase(name="explore", role="explorer", inputs=(), result=None, gates=gates)


def shown(detail):
    if detail is None:
        return None
    return {key: f"{type(value).__name__}: {value}" if isinstance(value, BaseException) else value
            for key, value in detail.items()}


BLOCKED = {"gate": "blocked", "verdict": {"blocked": "x"}, "message": "phase 'explore' gate 'blocked' failed: blocked=x"}


@pytest.mark.parametrize("gates, then", [
    pytest.param((), ("pass", None, []), id="no gates pass"),
    pytest.param((passing,), ("pass", None, []), id="a gate returning None passes"),
    pytest.param((warning,), ("warn", {"warnings": [WARNED]}, [WARNED]), id="a warning is appended once and warns"),
    pytest.param((blocked_with_detail,),
                 ("fail", {"gate": "blocked_with_detail", "verdict": {"detail": "d", "blocked": "x"},
                           "message": "phase 'explore' gate 'blocked_with_detail' failed: blocked=x, detail=d"}, []),
                 id="a failing mapping fails with its sorted message"),
    pytest.param((raising,),
                 ("broken", {"gate": "raising", "reason": "raised", "error": "RuntimeError: the gate itself is broken"},
                  []),
                 id="a raising gate is broken"),
    pytest.param((chatty,),
                 ("broken", {"gate": "chatty", "reason": "not_a_mapping",
                             "error": "EngineError: phase 'explore', function 'chatty': gate returned str" + NOT_A_MAPPING,
                             "returned_type": "str"}, []),
                 id="a str is broken as not a mapping"),
    pytest.param((empty_list,),
                 ("broken", {"gate": "empty_list", "reason": "not_a_mapping",
                             "error": "EngineError: phase 'explore', function 'empty_list': gate returned list"
                                      + NOT_A_MAPPING,
                             "returned_type": "list"}, []),
                 id="an empty list is broken as not a mapping"),
    pytest.param((warning, blocked), ("fail", BLOCKED, [WARNED]), id="a warning before a failure is kept"),
    pytest.param((blocked, raising), ("fail", BLOCKED, []), id="a failure stops the later gates"),
    pytest.param((Unnamed(),),
                 ("fail", {"gate": "Unnamed()", "verdict": {"blocked": "x"},
                           "message": "phase 'explore' gate 'Unnamed()' failed: blocked=x"}, []),
                 id="a gate with no name is named by its repr"),
])
def test_evaluate_gates(gates, then):
    warnings: list[str] = []

    verdict = GateEvaluationService().evaluate(explore(*gates), VALUES, warnings)

    assert (verdict.kind, shown(verdict.detail), warnings) == then


def test_an_unbindable_gate_propagates():
    with pytest.raises(EngineError) as caught:
        GateEvaluationService().evaluate(explore(needs_more), VALUES, [])

    assert (caught.value.phase, caught.value.function, caught.value.parameter, caught.value.reason) == (
        "explore", "needs_more", "provided_verification", "no value for a required parameter (available: result)")


def test_a_control_flow_signal_is_not_caught():
    with pytest.raises(ControlSignal):
        GateEvaluationService().evaluate(explore(signalling), VALUES, [])
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_gate_evaluation.py`
Expected: collection error, `No module named 'unlit.modules.workflow.application.services.gate_evaluation'`.

- [ ] **Step 3: Write the service**

Create `unlit/modules/workflow/application/services/gate_evaluation.py`:

```python
from collections.abc import Mapping
from typing import Any

from unlit.modules.workflow.application.logic.binding import bind_arguments
from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.gate_verdict import GateVerdict
from unlit.modules.workflow.domain.phases import AgentPhase, Step


class GateEvaluationService:
    """Runs a phase's gates and says what they concluded."""

    def evaluate(self, phase: Step | AgentPhase, values: Mapping[str, Any], warnings: list[str]) -> GateVerdict:
        """Run `phase.gates` in order, each bound by name from `values`, and say what they concluded.

        A gate is named by its `__name__`, or its `repr` when it has none. `None` passes on to the next gate. A mapping
        holding `warn` appends `phase '<p>' gate '<g>' warned: <warn>` to `warnings` and goes on. Any other mapping is
        `fail`, its message `phase '<p>' gate '<g>' failed: k=v, ...` with the keys sorted. A gate that raises an
        `Exception`, or returns anything that is not a mapping, is `broken`. Evaluation stops at the first `fail` or
        `broken`; warnings appended before it stay. Otherwise the verdict is `warn` when this pass appended a warning,
        else `pass`. The `EngineError` of a gate that cannot be bound propagates unchanged, and so does a
        `BaseException` that is not an `Exception`.
        """
        warned: list[str] = []
        for gate in phase.gates:
            name = getattr(gate, "__name__", repr(gate))
            kwargs = bind_arguments(gate, values, phase=phase.name, function=name)
            try:
                verdict = gate(**kwargs)
            except Exception as error:
                return GateVerdict("broken", {"gate": name, "reason": "raised", "error": error})
            if verdict is None:
                continue
            if not isinstance(verdict, Mapping):
                returned_type = type(verdict).__name__
                error = EngineError(
                    f"gate returned {returned_type}; a gate returns None to pass or a mapping verdict to fail, and "
                    "anything else would be read as a pass by accident",
                    phase=phase.name,
                    function=name,
                )
                return GateVerdict(
                    "broken", {"gate": name, "reason": "not_a_mapping", "error": error, "returned_type": returned_type}
                )
            if "warn" in verdict:
                message = f"phase {phase.name!r} gate {name!r} warned: {verdict['warn']}"
                warnings.append(message)
                warned.append(message)
                continue
            rendered = ", ".join(f"{key}={value}" for key, value in sorted(verdict.items()))
            return GateVerdict(
                "fail",
                {"gate": name, "verdict": verdict, "message": f"phase {phase.name!r} gate {name!r} failed: {rendered}"},
            )
        if warned:
            return GateVerdict("warn", {"warnings": warned})
        return GateVerdict("pass", None)
```

- [ ] **Step 4: Run the tests and the gates**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_gate_evaluation.py`
Expected: 12 passed.
Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/workflow/application/services/gate_evaluation.py \
  tests/modules/workflow/application/services/test_gate_evaluation.py
git commit -m "feat(workflow): GateEvaluationService runs a phase's gates to one verdict"
```

---

### Task 4: The attempt folder: `make_folder` and `open_attempt`

**Files:**
- Modify: `unlit/modules/workflow/application/ports/dispatch_files.py`,
  `unlit/modules/workflow/adapters/local_dispatch_files.py`, `tests/fakes/fake_dispatch_files.py`,
  `unlit/modules/workflow/application/services/attempt_service.py`
- Test: `tests/modules/workflow/application/ports/test_dispatch_files.py`,
  `tests/modules/workflow/adapters/test_local_dispatch_files.py`,
  `tests/modules/workflow/application/services/test_attempt_service.py` (append to each)

**Interfaces:**
- Consumes: `AttemptService.next_attempt(card_folder, phase) -> int`; `EngineError`.
- Produces:
  - `DispatchFiles.make_folder(path: Path) -> None` (and on `LocalDispatchFiles`, `FakeDispatchFiles`; the fake appends
    `("make_folder", path)` to `calls` and adds `path` and every parent to `folders`).
  - `AttemptService.open_attempt(card_folder: Path, phase: str) -> tuple[int, Path]`.

- [ ] **Step 1: Write the failing tests**

Append to `tests/modules/workflow/application/ports/test_dispatch_files.py`:

```python


@pytest.mark.parametrize("given, then", [
    pytest.param({}, {ATTEMPT, *ATTEMPT.parents}, id="a folder is made with its parents"),
    pytest.param({"folders": {ATTEMPT}}, {ATTEMPT, *ATTEMPT.parents}, id="an existing folder is kept"),
])
def test_make_folder(given, then):
    fake = FakeDispatchFiles(**given)
    port: DispatchFiles = fake

    port.make_folder(ATTEMPT)

    assert (fake.folders, fake.calls[-1]) == (then, ("make_folder", ATTEMPT))


def test_a_made_folder_takes_a_write():
    port: DispatchFiles = FakeDispatchFiles()

    port.make_folder(ATTEMPT)
    port.write_text(PROMPT, "first prompt\n")

    assert port.read_text(PROMPT) == "first prompt\n"
```

and add two rows to the list of `test_the_fake_refuses`, after its last row:

```python
    pytest.param({"files": {ATTEMPT: REFUSED}}, methodcaller("make_folder", ATTEMPT), PermissionError,
                 id="a held error raises on make folder"),
    pytest.param({"files": {ATTEMPT: b"{}"}}, methodcaller("make_folder", ATTEMPT), FileExistsError,
                 id="a held file in the way raises on make folder"),
```

Append to `tests/modules/workflow/adapters/test_local_dispatch_files.py`:

```python


def test_make_folder_makes_the_folder_and_its_parents(tmp_path):
    files().make_folder(tmp_path / "runs" / "r1" / "explore.1")

    assert (tmp_path / "runs" / "r1" / "explore.1").is_dir()


def test_make_folder_keeps_an_existing_folder_and_what_it_holds(tmp_path):
    folder = a_folder(tmp_path)
    (folder / "prompt.txt").write_text("kept\n", encoding="utf-8")

    files().make_folder(folder)

    assert (folder / "prompt.txt").read_text(encoding="utf-8") == "kept\n"


def test_make_folder_over_a_file_raises(tmp_path):
    with pytest.raises(FileExistsError):
        files().make_folder(a_file(tmp_path))
```

Append to `tests/modules/workflow/application/services/test_attempt_service.py`:

```python


@pytest.mark.parametrize("given, phase, then", [
    pytest.param({}, "explore", (1, CARD / "explore.1"), id="the first attempt makes phase dot one in the card folder"),
    pytest.param({"folders": {CARD / "explore.1"}}, "explore", (2, CARD / "explore.2"),
                 id="an existing attempt gives the next number"),
])
def test_open_attempt(given, phase, then):
    files = FakeDispatchFiles(**given)

    opened = AttemptService(files).open_attempt(CARD, phase)

    assert (opened, then[1] in files.folders, CARD in files.folders) == (then, True, True)


def test_open_attempt_refuses():
    files = FakeDispatchFiles(files={ATTEMPT: PermissionError(13, "Permission denied")})

    with pytest.raises(EngineError) as caught:
        AttemptService(files).open_attempt(CARD, "explore")

    assert (caught.value.phase, caught.value.reason, type(caught.value.__cause__)) == (
        "explore", f"cannot make the attempt folder {ATTEMPT}: PermissionError: [Errno 13] Permission denied",
        PermissionError)
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest -q tests/modules/workflow/application/ports/test_dispatch_files.py tests/modules/workflow/adapters/test_local_dispatch_files.py tests/modules/workflow/application/services/test_attempt_service.py`
Expected: the new tests fail with `AttributeError: ... has no attribute 'make_folder'` / `'open_attempt'`.

- [ ] **Step 3: Add `make_folder` to the port, the adapter and the fake**

Append to the `DispatchFiles` Protocol in `unlit/modules/workflow/application/ports/dispatch_files.py`:

```python

    def make_folder(self, path: Path) -> None:
        """Make the folder at `path` with every missing parent; an existing folder is kept with what it holds. The file
        system's `OSError` otherwise (a file in the way is `FileExistsError`)."""
        ...
```

Append to `LocalDispatchFiles` in `unlit/modules/workflow/adapters/local_dispatch_files.py`:

```python

    def make_folder(self, path: Path) -> None:
        """Make the folder at `path` with every missing parent; an existing folder is kept. The file system's `OSError`
        otherwise (a file in the way is `FileExistsError`)."""
        path.mkdir(parents=True, exist_ok=True)
```

Append to `FakeDispatchFiles` in `tests/fakes/fake_dispatch_files.py`:

```python

    def make_folder(self, path: Path) -> None:
        self.calls.append(("make_folder", path))
        held = self.files.get(path)
        if isinstance(held, OSError):
            raise held
        if held is not None:
            raise FileExistsError(17, "File exists", str(path))
        self.folders.update({path, *path.parents})
```

- [ ] **Step 4: Add `open_attempt`**

Append to `AttemptService` in `unlit/modules/workflow/application/services/attempt_service.py`:

```python

    def open_attempt(self, card_folder: Path, phase: str) -> tuple[int, Path]:
        """Number the next attempt of `phase` in `card_folder` (as `next_attempt`) and make its folder,
        `<card_folder>/<phase>.<n>`, with any missing parent; return `(n, folder)`.

        Any `OSError` raises `EngineError` naming `phase`, the folder and the error, from that `OSError`.
        """
        n = self.next_attempt(card_folder, phase)
        folder = card_folder / f"{phase}.{n}"
        try:
            self._files.make_folder(folder)
        except OSError as error:
            raise EngineError(
                f"cannot make the attempt folder {folder}: {type(error).__name__}: {error}", phase=phase
            ) from error
        return n, folder
```

- [ ] **Step 5: Run the tests and the gates**

Run: `uv run pytest -q tests/modules/workflow/application/ports/test_dispatch_files.py tests/modules/workflow/adapters/test_local_dispatch_files.py tests/modules/workflow/application/services/test_attempt_service.py`
Expected: all pass.
Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/application/ports/dispatch_files.py unlit/modules/workflow/adapters/local_dispatch_files.py \
  tests/fakes/fake_dispatch_files.py unlit/modules/workflow/application/services/attempt_service.py \
  tests/modules/workflow/application/ports/test_dispatch_files.py tests/modules/workflow/adapters/test_local_dispatch_files.py \
  tests/modules/workflow/application/services/test_attempt_service.py
git commit -m "feat(workflow): DispatchFiles.make_folder and AttemptService.open_attempt"
```

---

### Task 5: The `AgentLauncher` port, its fake and `HarnessLauncher`

**Files:**
- Create: `unlit/modules/workflow/application/ports/agent_launcher.py`, `tests/fakes/fake_agent_launcher.py`,
  `unlit/modules/workflow/adapters/harness_launcher.py`
- Test: `tests/modules/workflow/application/ports/test_agent_launcher.py`,
  `tests/modules/workflow/adapters/test_harness_launcher.py`

**Interfaces:**
- Consumes: Task 1 `ListHarnesses`, `Harnesses`, `BuildCommand`, `CommandBuilt`, `CommandRefused`,
  `BuildCommandResult`; `harness` contract `Launch(mode, argv, cwd, timeout, stdout_path, handle)`,
  `Launched(outcome, limit)`, `LauncherUnsupported(kind, reason)`, `IsolationUnavailable(mode, detail)`,
  `LaunchRefused(kind, message)`, `LaunchResult`, `LaunchHandle` (`.killed`), `Outcome(argv, exit_code, timed_out,
  duration, stdout_path)`; Task 2 `HarnessNames`, `LaunchFailed`; `Dispatch`, `ProcessEnd`; Task 4 `FakeDispatchFiles`.
- Produces:
  - `AgentLauncher` Protocol: `harnesses() -> HarnessNames`;
    `launch(dispatch: Dispatch, *, mode: str, stdout_path: Path) -> ProcessEnd`.
  - `FakeAgentLauncher(files: FakeDispatchFiles, results: Sequence[str | None], ends: Sequence[ProcessEnd | BaseException], names: HarnessNames | None = None)`
    with `.calls: list[tuple[Dispatch, str, Path]]` and `.prompts: list[str]`.
  - `HarnessLauncher(harness)` where `harness` has `list_harnesses`, `build_command`, `launch` (the
    `HarnessController`'s signatures).

- [ ] **Step 1: Write the failing port test**

Create `tests/modules/workflow/application/ports/test_agent_launcher.py`:

```python
from pathlib import Path

import pytest

from tests.fakes.fake_agent_launcher import FakeAgentLauncher
from tests.fakes.fake_dispatch_files import FakeDispatchFiles
from unlit.modules.workflow.application.ports.agent_launcher import AgentLauncher
from unlit.modules.workflow.domain.dispatch import Dispatch, HarnessNames, ProcessEnd

ATTEMPT = Path("/data/unlit/runs/r1/bf8e415b/explore.1")
DISPATCH = Dispatch(harness="fake", model="fake-model", role="explorer", cwd=Path("/work/tree"),
                    prompt_path=ATTEMPT / "prompt.txt", result_path=ATTEMPT / "result.json", timeout=45.0)
LOG = ATTEMPT / "stdout.log"
CLEAN = ProcessEnd(0, False, 1.25, None)
EXIT_3 = ProcessEnd(3, False, 1.25, None)


def files() -> FakeDispatchFiles:
    return FakeDispatchFiles(folders={ATTEMPT}, files={DISPATCH.prompt_path: b"the brief\n"})


@pytest.mark.parametrize("results, ends, then", [
    pytest.param(['{"a": 1}'], [CLEAN], ([CLEAN], b'{"a": 1}'), id="a launch answers its end and lands its result"),
    pytest.param(["one", "two"], [EXIT_3, CLEAN], ([EXIT_3, CLEAN, CLEAN], b"two"),
                 id="the last result and the last end repeat"),
])
def test_launches_answer_their_ends_and_land_their_results(results, ends, then):
    disk = files()
    port: AgentLauncher = FakeAgentLauncher(disk, results, ends)

    answered = [port.launch(DISPATCH, mode="direct", stdout_path=LOG) for _ in then[0]]

    assert (answered, disk.files[DISPATCH.result_path]) == then


def test_no_result_leaves_no_result_file():
    disk = files()

    FakeAgentLauncher(disk, [None], [CLEAN]).launch(DISPATCH, mode="direct", stdout_path=LOG)

    assert DISPATCH.result_path not in disk.files


def test_each_launch_is_recorded_with_the_prompt_it_was_pointed_at():
    fake = FakeAgentLauncher(files(), ["{}"], [CLEAN])

    fake.launch(DISPATCH, mode="bwrap", stdout_path=LOG)

    assert (fake.calls, fake.prompts) == ([(DISPATCH, "bwrap", LOG)], ["the brief\n"])


def test_the_fake_lands_its_files_through_no_port_call():
    disk = files()

    FakeAgentLauncher(disk, ["{}"], [CLEAN]).launch(DISPATCH, mode="direct", stdout_path=LOG)

    assert (disk.calls, disk.writes, LOG in disk.files) == ([], [], True)


def test_a_scripted_exception_is_raised():
    port: AgentLauncher = FakeAgentLauncher(files(), [None], [OSError("the harness binary vanished")])

    with pytest.raises(OSError, match="the harness binary vanished"):
        port.launch(DISPATCH, mode="direct", stdout_path=LOG)


@pytest.mark.parametrize("names, then", [
    pytest.param(None, HarnessNames(frozenset({"fake"}), "fake"), id="the default is the fake harness alone"),
    pytest.param(HarnessNames(frozenset({"fake", "codex"}), "codex"), HarnessNames(frozenset({"fake", "codex"}), "codex"),
                 id="given names are answered"),
])
def test_harnesses(names, then):
    port: AgentLauncher = FakeAgentLauncher(files(), [None], [CLEAN], names)

    assert port.harnesses() == then
```

- [ ] **Step 2: Write the failing adapter test**

Create `tests/modules/workflow/adapters/test_harness_launcher.py`:

```python
from pathlib import Path

import pytest

from unlit.kernel.limits import LimitHit
from unlit.modules.harness.contract import (
    BuildCommand,
    BuildCommandResult,
    CommandBuilt,
    CommandRefused,
    Harnesses,
    IsolationUnavailable,
    Launch,
    Launched,
    LauncherUnsupported,
    LaunchRefused,
    LaunchResult,
    ListHarnesses,
    Outcome,
)
from unlit.modules.workflow.adapters.harness_launcher import HarnessLauncher
from unlit.modules.workflow.domain.dispatch import Dispatch, HarnessNames, ProcessEnd
from unlit.modules.workflow.domain.errors import LaunchFailed

ATTEMPT = Path("/data/unlit/runs/r1/bf8e415b/explore.1")
CWD = Path("/work/tree")
PROMPT = ATTEMPT / "prompt.txt"
RESULT = ATTEMPT / "result.json"
LOG = ATTEMPT / "stdout.log"
DISPATCH = Dispatch(harness="claude", model="sonnet", role="explorer", cwd=CWD, prompt_path=PROMPT, result_path=RESULT,
                    timeout=45.0)
ARGV = ("claude", "--model", "sonnet", "-p", f"Read {PROMPT}")
HIT = LimitHit("session", None, "You've hit your session limit")
BUILT = CommandBuilt(ARGV)
EXITED = Launched(Outcome(argv=list(ARGV), exit_code=1, timed_out=False, duration=2.5, stdout_path=LOG), HIT)
TIMED_OUT = Launched(Outcome(argv=list(ARGV), exit_code=None, timed_out=True, duration=45.0, stdout_path=LOG), None)


class Answering:
    def __init__(self, built: BuildCommandResult = BUILT, launched: LaunchResult = EXITED) -> None:
        self.built = built
        self.launched = launched
        self.sent: list[ListHarnesses | BuildCommand | Launch] = []

    def list_harnesses(self, cmd: ListHarnesses) -> Harnesses:
        self.sent.append(cmd)
        return Harnesses(("claude",), "claude")

    def build_command(self, cmd: BuildCommand) -> BuildCommandResult:
        self.sent.append(cmd)
        return self.built

    def launch(self, cmd: Launch) -> LaunchResult:
        self.sent.append(cmd)
        return self.launched


def test_harnesses():
    harness = Answering()

    names = HarnessLauncher(harness).harnesses()

    assert (names, harness.sent) == (HarnessNames(frozenset({"claude"}), "claude"), [ListHarnesses()])


@pytest.mark.parametrize("launched, then", [
    pytest.param(EXITED, ProcessEnd(1, False, 2.5, HIT), id="a non-zero exit ends with its limit hit"),
    pytest.param(TIMED_OUT, ProcessEnd(None, True, 45.0, None), id="a timeout ends with no exit code"),
])
def test_launch(launched, then):
    harness = Answering(launched=launched)

    end = HarnessLauncher(harness).launch(DISPATCH, mode="bwrap", stdout_path=LOG)
    build, launch = harness.sent

    assert (end, build, (launch.mode, launch.argv, launch.cwd, launch.timeout, launch.stdout_path)) == (
        then, BuildCommand("claude", "sonnet", PROMPT, RESULT, CWD), ("bwrap", ARGV, CWD, 45.0, LOG))


@pytest.mark.parametrize("built, launched, kind, message, sent", [
    pytest.param(CommandRefused("LookupError", "no adapter for harness 'claude' (adapters: none)"), EXITED,
                 "LookupError", "no adapter for harness 'claude' (adapters: none)", ["BuildCommand"],
                 id="a refused build launches nothing"),
    pytest.param(BUILT, LauncherUnsupported("container", "named but not built"), "LauncherUnsupported",
                 "container: named but not built", ["BuildCommand", "Launch"], id="an unsupported launcher mode"),
    pytest.param(BUILT, IsolationUnavailable("bwrap", "bwrap --bind / / true exited 1"), "IsolationUnavailable",
                 "bwrap: bwrap --bind / / true exited 1", ["BuildCommand", "Launch"], id="an unavailable isolation"),
    pytest.param(BUILT, LaunchRefused("NotADirectoryError", "launcher cwd is not a directory: /work/tree"),
                 "NotADirectoryError", "launcher cwd is not a directory: /work/tree", ["BuildCommand", "Launch"],
                 id="a refused launch"),
])
def test_launch_refuses(built, launched, kind, message, sent):
    harness = Answering(built, launched)

    with pytest.raises(LaunchFailed) as caught:
        HarnessLauncher(harness).launch(DISPATCH, mode="direct", stdout_path=LOG)

    assert (caught.value.kind, caught.value.message, str(caught.value), [type(cmd).__name__ for cmd in harness.sent]) == (
        kind, message, f"{kind}: {message}", sent)


def test_every_launch_gets_a_fresh_unkilled_handle():
    harness = Answering()
    launcher = HarnessLauncher(harness)

    launcher.launch(DISPATCH, mode="direct", stdout_path=LOG)
    launcher.launch(DISPATCH, mode="direct", stdout_path=LOG)
    first, second = harness.sent[1].handle, harness.sent[3].handle

    assert (first is second, first.killed, second.killed) == (False, False, False)
```

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest -q tests/modules/workflow/application/ports/test_agent_launcher.py tests/modules/workflow/adapters/test_harness_launcher.py`
Expected: collection errors, `No module named 'tests.fakes.fake_agent_launcher'` and
`No module named 'unlit.modules.workflow.adapters.harness_launcher'`.

- [ ] **Step 4: Write the port**

Create `unlit/modules/workflow/application/ports/agent_launcher.py`:

```python
from pathlib import Path
from typing import Protocol

from unlit.modules.workflow.domain.dispatch import Dispatch, HarnessNames, ProcessEnd


class AgentLauncher(Protocol):
    """Where an attempt's harness process is started, waited on and ended."""

    def harnesses(self) -> HarnessNames:
        """The harness names that have an adapter, and the harness a role with no assignment goes to."""
        ...

    def launch(self, dispatch: Dispatch, *, mode: str, stdout_path: Path) -> ProcessEnd:
        """Run `dispatch`'s harness on its brief in `dispatch.cwd` under the launcher mode `mode`, its output in
        `stdout_path`, ended after `dispatch.timeout` seconds, and answer how it ended, with the usage-limit hit already
        read (`None` after a clean exit, a timeout, or when none is reported).

        `LaunchFailed` when the argv cannot be built or the process cannot be started; then no process is running.
        """
        ...
```

- [ ] **Step 5: Write the fake**

Create `tests/fakes/fake_agent_launcher.py`:

```python
from collections.abc import Sequence
from pathlib import Path

from tests.fakes.fake_dispatch_files import FakeDispatchFiles
from unlit.modules.workflow.domain.dispatch import Dispatch, HarnessNames, ProcessEnd


class FakeAgentLauncher:
    """Answers scripted ends and lands scripted result texts in `files`, launch by launch; the last of each repeats.

    Each launch records `(dispatch, mode, stdout_path)` in `calls` and the brief at `dispatch.prompt_path` in
    `prompts`, stores a log line at `stdout_path` and the result text (when not `None`) at `dispatch.result_path`
    straight into `files.files`, never through a port call, then answers its end or raises it.
    """

    def __init__(
        self,
        files: FakeDispatchFiles,
        results: Sequence[str | None],
        ends: Sequence[ProcessEnd | BaseException],
        names: HarnessNames | None = None,
    ) -> None:
        self.files = files
        self.results = list(results)
        self.ends = list(ends)
        self.names = HarnessNames(frozenset({"fake"}), "fake") if names is None else names
        self.calls: list[tuple[Dispatch, str, Path]] = []
        self.prompts: list[str] = []

    def harnesses(self) -> HarnessNames:
        return self.names

    def launch(self, dispatch: Dispatch, *, mode: str, stdout_path: Path) -> ProcessEnd:
        index = len(self.calls)
        self.calls.append((dispatch, mode, stdout_path))
        brief = self.files.files.get(dispatch.prompt_path)
        self.prompts.append(brief.decode("utf-8") if isinstance(brief, bytes) else "")
        self.files.files[stdout_path] = b"fake harness ran\n"
        result = self.results[min(index, len(self.results) - 1)]
        if result is not None:
            self.files.files[dispatch.result_path] = result.encode("utf-8")
        end = self.ends[min(index, len(self.ends) - 1)]
        if isinstance(end, BaseException):
            raise end
        return end
```

- [ ] **Step 6: Write the adapter**

Create `unlit/modules/workflow/adapters/harness_launcher.py`:

```python
from pathlib import Path
from typing import Protocol

from unlit.modules.harness.contract import (
    BuildCommand,
    BuildCommandResult,
    CommandRefused,
    Harnesses,
    IsolationUnavailable,
    Launch,
    Launched,
    LauncherUnsupported,
    LaunchHandle,
    LaunchRefused,
    LaunchResult,
    ListHarnesses,
)
from unlit.modules.workflow.application.ports.agent_launcher import AgentLauncher
from unlit.modules.workflow.domain.dispatch import Dispatch, HarnessNames, ProcessEnd
from unlit.modules.workflow.domain.errors import LaunchFailed


class _Harness(Protocol):
    def list_harnesses(self, cmd: ListHarnesses) -> Harnesses: ...

    def build_command(self, cmd: BuildCommand) -> BuildCommandResult: ...

    def launch(self, cmd: Launch) -> LaunchResult: ...


class HarnessLauncher(AgentLauncher):
    """An attempt's harness process, started and ended by the `harness` module; every launch gets a new handle."""

    def __init__(self, harness: _Harness) -> None:
        self._harness = harness

    def harnesses(self) -> HarnessNames:
        """The names the `harness` module has an adapter for, and its default harness."""
        listed = self._harness.list_harnesses(ListHarnesses())
        return HarnessNames(names=frozenset(listed.names), default=listed.default)

    def launch(self, dispatch: Dispatch, *, mode: str, stdout_path: Path) -> ProcessEnd:
        """Build `dispatch`'s argv and launch it with a new `LaunchHandle`, never killed here; answer how it ended.

        `LaunchFailed(kind, message)` when the build is refused (nothing is launched then), or when the launch answers
        `LauncherUnsupported` (`kind` `LauncherUnsupported`, message `<mode>: <reason>`), `IsolationUnavailable`
        (`kind` `IsolationUnavailable`, message `<mode>: <detail>`) or `LaunchRefused` (its own kind and message).
        """
        built = self._harness.build_command(
            BuildCommand(
                harness=dispatch.harness,
                model=dispatch.model,
                prompt_path=dispatch.prompt_path,
                result_path=dispatch.result_path,
                cwd=dispatch.cwd,
            )
        )
        if isinstance(built, CommandRefused):
            raise LaunchFailed(built.kind, built.message)
        launched = self._harness.launch(
            Launch(
                mode=mode,
                argv=built.argv,
                cwd=dispatch.cwd,
                timeout=dispatch.timeout,
                stdout_path=stdout_path,
                handle=LaunchHandle(),
            )
        )
        match launched:
            case Launched(outcome, limit):
                return ProcessEnd(outcome.exit_code, outcome.timed_out, outcome.duration, limit)
            case LauncherUnsupported(kind, reason):
                raise LaunchFailed("LauncherUnsupported", f"{kind}: {reason}")
            case IsolationUnavailable(unavailable, detail):
                raise LaunchFailed("IsolationUnavailable", f"{unavailable}: {detail}")
            case LaunchRefused(kind, message):
                raise LaunchFailed(kind, message)
```

- [ ] **Step 7: Run the tests and the gates**

Run: `uv run pytest -q tests/modules/workflow/application/ports/test_agent_launcher.py tests/modules/workflow/adapters/test_harness_launcher.py`
Expected: all pass (8 + 8).
Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/workflow/application/ports/agent_launcher.py tests/fakes/fake_agent_launcher.py \
  unlit/modules/workflow/adapters/harness_launcher.py tests/modules/workflow/application/ports/test_agent_launcher.py \
  tests/modules/workflow/adapters/test_harness_launcher.py
git commit -m "feat(workflow): the AgentLauncher port, its fake and HarnessLauncher over the harness module"
```

---

### Task 6: The `PhaseJournal` port and `AgentRunnerService`

**Files:**
- Create: `unlit/modules/workflow/application/ports/phase_journal.py`,
  `unlit/modules/workflow/application/services/agent_runner.py`
- Test: `tests/modules/workflow/application/services/test_agent_runner.py`

**Interfaces:**
- Consumes: `RoleFiles.load(name) -> RoleBundle`; Task 5 `AgentLauncher`, `FakeAgentLauncher`; Task 4
  `AttemptService.open_attempt`, and `AttemptService.write_prompt(rendered, attempt_dir) -> Path`,
  `.classify(end, result_path, model) -> Verdict`; Task 3 `GateEvaluationService.evaluate`; Task 2 `RunnerSettings`,
  `STDOUT_NAME`, `PhaseRecord`, `AttemptRecord`, `JournalBusy`, `timeout_for`, `gate_values`; `resolve_target`,
  `build_dispatch`, `append_feedback`, `broken_gate_message` (`logic/dispatch.py`); `compose_brief` (`logic/brief.py`);
  `Clock.now()` (`unlit/kernel/time.py`); `AgentPhase`, `RenderedPrompt`, `AgentPhaseFailed`, `EngineError`.
- Produces:
  - `PhaseJournal` Protocol: `record_phase(story_id: str, card_id: str, phase: PhaseRecord) -> None`;
    `record_attempt(story_id: str, card_id: str, phase_name: str, attempt: AttemptRecord) -> None`.
  - `AgentRunnerService(*, roles: RoleFiles, launcher: AgentLauncher, journal: PhaseJournal, attempts: AttemptService,
    gates: GateEvaluationService, clock: Clock, settings: RunnerSettings)` with `.warnings: list[str]` and
    `.run(phase: AgentPhase, context: Mapping[str, Any], rendered: RenderedPrompt) -> Any`.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/workflow/application/services/test_agent_runner.py`:

```python
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import Mock, call

import pytest

from tests.fakes.fake_agent_launcher import FakeAgentLauncher
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_dispatch_files import FakeDispatchFiles
from tests.fakes.fake_role_files import FakeRoleFiles
from unlit.kernel.limits import LimitHit
from unlit.modules.workflow.application.logic.brief import (
    FEEDBACK_HEADING,
    METHODOLOGY_HEADING_PREFIX,
    RESULT_HEADING,
    compose_brief,
)
from unlit.modules.workflow.application.logic.dispatch import append_feedback, build_dispatch
from unlit.modules.workflow.application.ports.phase_journal import PhaseJournal
from unlit.modules.workflow.application.services.agent_runner import AgentRunnerService
from unlit.modules.workflow.application.services.attempt_service import AttemptService
from unlit.modules.workflow.application.services.gate_evaluation import GateEvaluationService
from unlit.modules.workflow.domain.dispatch import (
    STDOUT_NAME,
    HarnessAssignment,
    HarnessNames,
    ProcessEnd,
    RunnerSettings,
    Target,
    Verdict,
)
from unlit.modules.workflow.domain.errors import (
    AgentPhaseFailed,
    EngineError,
    JournalBusy,
    LaunchFailed,
    RoleBundleError,
)
from unlit.modules.workflow.domain.journal import AttemptRecord, PhaseRecord
from unlit.modules.workflow.domain.phases import AgentPhase, Retry
from unlit.modules.workflow.domain.prompt import RenderedPrompt
from unlit.modules.workflow.domain.results import CriticResult, ExploreResult, SpecResult
from unlit.modules.workflow.domain.roles import Policy, RoleBundle

NOW = datetime(2026, 12, 3, 2, 7, tzinfo=UTC)
STORY = "2143808b"
CARD_ID = "bf8e415b"
RUN = Path("/data/unlit/runs/r1")
CARD = RUN / CARD_ID
WORKTREE = Path("/work/tree")
CONTEXT = {"card": CARD_ID, "worktree": WORKTREE, "repo_dir": Path("/work")}
RENDERED = RenderedPrompt(phase="explore", text="# phase: explore\n# role: explorer\n", sections=(("card", "{}"),))
METHODOLOGY = "# Test-driven development\n\n## the loop\n\nRed, green, refactor.\n"
POLICY = Policy(allowed_tools=["Read"], default_model={"fake": "fake-model", "codex": "codex-model"}, max_attempts=2)
EXPLORER = RoleBundle(name="explorer", system="Standing instructions for explorer.\n", policy=POLICY,
                      methodology={"test-driven-development.md": METHODOLOGY})
BARE = RoleBundle(name="explorer", system="Standing instructions for explorer.\n", policy=POLICY)
BROKEN_ROLE = RoleBundleError("system.md is empty", role="explorer", path=Path("/roles/explorer/system.md"))
SETTINGS = RunnerSettings(story_id=STORY, card_id=CARD_ID, run_folder=RUN, launcher_mode="direct", harness_timeout=45.0)
RETRY = Retry(2, ("schema_invalid", "gate_failed"))

VALID = '{"blockers": false, "reason": null, "summary": "explored the tree"}'
PRODUCED = {"blockers": False, "reason": None, "summary": "explored the tree"}
TODO = '{"blockers": false, "reason": null, "summary": "todo"}'
INVALID = '{"blockers": false, "reason": null}'
NOT_JSON = "I could not produce JSON, sorry."
SPEC_VALID = '{"path": "docs/superpowers/specs/task-x.md", "note": null}'
SPEC_WITHOUT_PATH = '{"note": null}'
EXPLORE_VALID = ('{"refused": false, "reason": null, "summary": "explored the tree", '
                 '"verification": {"full_suite": ["uv run pytest -q"], "typecheck": "", "lint": []}}')
EXPLORED = {"refused": False, "reason": None, "summary": "explored the tree",
            "verification": {"full_suite": ["uv run pytest -q"], "typecheck": "", "lint": []}}

CLEAN = ProcessEnd(0, False, 1.25, None)
TIMEOUT = ProcessEnd(None, True, 1.25, None)
EXIT_2 = ProcessEnd(2, False, 1.25, None)
EXIT_3 = ProcessEnd(3, False, 1.25, None)
LIMITED = ProcessEnd(1, False, 1.25, LimitHit("session", None, "You've hit your session limit"))
TIMED_OUT = "the harness timed out and was killed after 1.2s"
LAUNCH_FAILED = LaunchFailed("FileNotFoundError", "[Errno 2] No such file or directory: 'claude'")
BUSY = JournalBusy("the journal gave up after 5 attempt(s)")
WORKTREE_REASON = ("cannot dispatch: the context has no worktree to run the harness in (the worktree phase runs before"
                   " any agent phase that writes)")


def attempt_folder(n: int, phase: str = "explore") -> Path:
    return CARD / f"{phase}.{n}"


def result_path(n: int, phase: str = "explore") -> Path:
    return attempt_folder(n, phase) / "result.json"


def no_file(n: int, phase: str = "explore") -> str:
    return f"the harness wrote no result file at {result_path(n, phase)}"


def not_json(n: int) -> str:
    return Verdict.of_result_text(result_path(n), NOT_JSON, CriticResult).detail


def redispatched(n: int, detail: str, phase: str = "explore") -> str:
    return f"phase {phase!r}: attempt {n} ended harness_error ({detail}); dispatching once more"


def brief(n: int, role: RoleBundle = EXPLORER) -> str:
    return compose_brief(role, RENDERED, result_path=result_path(n), result_model=CriticResult)


INVALID_DETAIL = Verdict.of_result_text(result_path(1), INVALID, CriticResult).detail
SPEC_WITHOUT_PATH_DETAIL = Verdict.of_result_text(result_path(1, "spec"), SPEC_WITHOUT_PATH, SpecResult).detail
PROMPT_1 = attempt_folder(1) / "prompt.txt"
LOG_1 = attempt_folder(1) / "stdout.log"
DISPATCH_1 = build_dispatch(target=Target("fake", "fake-model"), role=EXPLORER, cwd=WORKTREE, prompt_path=PROMPT_1,
                            attempt_dir=attempt_folder(1), timeout=45.0)


def passing(result):
    return None


def placeholder_summary(result):
    if result["summary"] == "todo":
        return {"blocked": "exploration", "detail": "summary is a placeholder"}
    return None


def blocked(result):
    return {"blocked": "x"}


def blocked_with_detail(result):
    return {"blocked": "x", "detail": "d"}


def warning(result):
    return {"warn": "coverage dipped"}


def raising(result):
    raise RuntimeError("the gate itself is broken")


def chatty(result):
    return "looks fine to me"


def empty_list(result):
    return []


def expects_nothing(result):
    if result is None:
        return None
    return {"blocked": "a result"}


def output_gate(result, provided_verification):
    return None


class ControlSignal(BaseException):
    """A control-flow signal: a `BaseException` that is not an `Exception`."""


def signalling(result):
    raise ControlSignal()


def busy_on_done(story_id, card_id, phase):
    if phase.status == "done":
        raise BUSY


PLACEHOLDER = "phase 'explore' gate 'placeholder_summary' failed: blocked=exploration, detail=summary is a placeholder"
BLOCKED = "phase 'explore' gate 'blocked' failed: blocked=x"
BLOCKED_DETAIL = "phase 'explore' gate 'blocked_with_detail' failed: blocked=x, detail=d"
WARNED = "phase 'explore' gate 'warning' warned: coverage dipped"
RAISED = ("phase 'explore' gate 'raising' raised RuntimeError: the gate itself is broken; a gate returns None to pass or"
          " a mapping verdict to fail, so this is a broken gate rather than a failed attempt")


def returned(gate: str, type_name: str) -> str:
    return (f"phase 'explore' gate {gate!r} returned {type_name}; a gate returns None to pass or a mapping verdict to"
            " fail, and anything else would be read as a pass by accident")


def explore(*gates, **fields) -> AgentPhase:
    return AgentPhase(**{"name": "explore", "role": "explorer", "inputs": (), "result": CriticResult, "gates": gates,
                         "retry": RETRY, **fields})


def spec_phase(*gates, result=None) -> AgentPhase:
    return explore(*gates, name="spec", result=result, retry=None, writes="docs/superpowers/specs/{stem}.md")


@dataclass
class Rig:
    agent: AgentRunnerService
    launcher: FakeAgentLauncher
    journal: Mock
    disk: FakeDispatchFiles


def a_rig(results=(VALID,), ends=(CLEAN,), *, role=EXPLORER, folders=(), files=None, names=None, settings=SETTINGS,
          phase_error=None, attempt_error=None) -> Rig:
    disk = FakeDispatchFiles(folders, files)
    launcher = FakeAgentLauncher(disk, results, ends, names)
    journal = Mock(spec=PhaseJournal)
    journal.record_phase.side_effect = phase_error
    journal.record_attempt.side_effect = attempt_error
    agent = AgentRunnerService(roles=FakeRoleFiles({"explorer": role}), launcher=launcher, journal=journal,
                               attempts=AttemptService(disk), gates=GateEvaluationService(), clock=FakeClock(NOW),
                               settings=settings)
    return Rig(agent, launcher, journal, disk)


def ran(rig: Rig, phase: AgentPhase, context=CONTEXT):
    try:
        return ("returned", rig.agent.run(phase, context, RENDERED))
    except AgentPhaseFailed as failure:
        return (failure.outcome, failure.detail)


def phases_of(journal: Mock) -> list[tuple[str, str]]:
    return [(c.args[2].name, c.args[2].status) for c in journal.record_phase.call_args_list]


def attempts_of(journal: Mock) -> list[tuple[int, str]]:
    return [(c.args[3].n, c.args[3].status) for c in journal.record_attempt.call_args_list]


def last_detail(journal: Mock) -> str | None:
    return journal.record_phase.call_args_list[-1].args[2].detail


def folders_of(launcher: FakeAgentLauncher) -> list[Path]:
    return [dispatch.result_path.parent for dispatch, _mode, _log in launcher.calls]


def reads_of(disk: FakeDispatchFiles) -> list[Path]:
    return [path for name, path in disk.calls if name == "read_text"]


S, OK, SI, GF, HE = "started", "ok", "schema_invalid", "gate_failed", "harness_error"


@pytest.mark.parametrize("phase, results, then, attempts, folders, reads", [
    pytest.param(explore(passing), (VALID,), PRODUCED, [(1, S), (1, OK)], [attempt_folder(1)], [result_path(1)],
                 id="a valid result with passing gates is the phase result"),
    pytest.param(spec_phase(result=SpecResult), (SPEC_VALID,), {"path": "docs/superpowers/specs/task-x.md", "note": None},
                 [(1, S), (1, OK)], [attempt_folder(1, "spec")], [result_path(1, "spec")],
                 id="a spec phase returns its json dump"),
    pytest.param(spec_phase(), (None,), None, [(1, S), (1, OK)], [attempt_folder(1, "spec")], [],
                 id="a result-less phase returns None"),
    pytest.param(explore(passing, result=ExploreResult), (EXPLORE_VALID,), EXPLORED, [(1, S), (1, OK)],
                 [attempt_folder(1)], [result_path(1)], id="a result class is used directly"),
    pytest.param(explore(passing, retry=Retry(2, ("schema_invalid",))), (INVALID, VALID), PRODUCED,
                 [(1, S), (1, SI), (2, S), (2, OK)], [attempt_folder(1), attempt_folder(2)],
                 [result_path(1), result_path(2)], id="a schema retry then ok"),
    pytest.param(explore(passing), (NOT_JSON, VALID), PRODUCED, [(1, S), (1, SI), (2, S), (2, OK)],
                 [attempt_folder(1), attempt_folder(2)], [result_path(1), result_path(2)],
                 id="a non-json result is schema invalid and retried"),
])
def test_run_returns(phase, results, then, attempts, folders, reads):
    rig = a_rig(results)

    result = rig.agent.run(phase, CONTEXT, RENDERED)

    assert (result, phases_of(rig.journal), attempts_of(rig.journal), folders_of(rig.launcher), reads_of(rig.disk)) == (
        then, [(phase.name, S), (phase.name, "done")], attempts, folders, reads)


@pytest.mark.parametrize("phase, results, then", [
    pytest.param(explore(passing), (VALID,),
                 [PhaseRecord("explore", "agent", "started", NOW, None, None),
                  PhaseRecord("explore", "agent", "done", NOW, NOW, None)], id="a done phase is started then done"),
    pytest.param(explore(passing, retry=None), (INVALID,),
                 [PhaseRecord("explore", "agent", "started", NOW, None, None),
                  PhaseRecord("explore", "agent", "failed", NOW, NOW, INVALID_DETAIL)],
                 id="a failed phase is started then failed with its detail"),
])
def test_the_phase_records(phase, results, then):
    rig = a_rig(results)

    ran(rig, phase)

    assert rig.journal.record_phase.call_args_list == [call(STORY, CARD_ID, record) for record in then]


@pytest.mark.parametrize("phase, results, ends, then, attempts", [
    pytest.param(explore(passing), (INVALID,), (CLEAN,), (SI, INVALID_DETAIL), [(1, S), (1, SI), (2, S), (2, SI)],
                 id="a persistently invalid result retries to max attempts then fails"),
    pytest.param(spec_phase(result=SpecResult), (SPEC_WITHOUT_PATH,), (CLEAN,), (SI, SPEC_WITHOUT_PATH_DETAIL),
                 [(1, S), (1, SI)], id="a spec result missing path is schema invalid"),
    pytest.param(spec_phase(result=SpecResult), (None,), (CLEAN,), (HE, no_file(2, "spec")),
                 [(1, S), (1, HE), (2, S), (2, HE)], id="a spec attempt with no result file is a harness error"),
    pytest.param(explore(blocked, retry=Retry(2, ("schema_invalid",))), (VALID,), (CLEAN,), (GF, BLOCKED),
                 [(1, S), (1, GF)], id="a gate failure outside retry on is dispatched once"),
    pytest.param(explore(passing, retry=None), (INVALID,), (CLEAN,), (SI, INVALID_DETAIL), [(1, S), (1, SI)],
                 id="a phase with no retry block dispatches exactly once"),
    pytest.param(explore(blocked, retry=Retry(3, ("schema_invalid",))), (VALID,), (CLEAN,), (GF, BLOCKED),
                 [(1, S), (1, GF)], id="a gate failure not in on with attempts left is dispatched once"),
    pytest.param(explore(passing), (VALID,), (EXIT_3,), (HE, "the harness exited 3"), [(1, S), (1, HE), (2, S), (2, HE)],
                 id="a non-zero exit is a harness error"),
    pytest.param(explore(passing), (None,), (TIMEOUT,), (HE, TIMED_OUT), [(1, S), (1, HE)],
                 id="a timeout is a harness error"),
])
def test_run_fails(phase, results, ends, then, attempts):
    rig = a_rig(results, ends)

    outcome = ran(rig, phase)

    assert (outcome, attempts_of(rig.journal), phases_of(rig.journal), last_detail(rig.journal)) == (
        then, attempts, [(phase.name, S), (phase.name, "failed")], then[1])


@pytest.mark.parametrize("phase, results, then", [
    pytest.param(explore(passing, retry=None), (VALID,), ("returned", OK), id="ok"),
    pytest.param(explore(passing, retry=None), (INVALID,), (SI, SI), id="schema_invalid"),
    pytest.param(explore(blocked, retry=None), (VALID,), (GF, GF), id="gate_failed"),
    pytest.param(explore(passing, retry=None), (None,), (HE, HE), id="harness_error"),
])
def test_the_four_outcomes_are_recorded_as_themselves(phase, results, then):
    rig = a_rig(results)

    outcome = ran(rig, phase)

    assert (outcome[0], attempts_of(rig.journal)[-1][1]) == then


def test_the_launcher_gets_the_attempts_dispatch():
    rig = a_rig()

    rig.agent.run(explore(passing), CONTEXT, RENDERED)

    assert rig.launcher.calls == [(DISPATCH_1, "direct", LOG_1)]


@pytest.mark.parametrize("results, ends, then", [
    pytest.param((VALID,), (CLEAN,), (OK, 0, 1.25), id="a clean exit"),
    pytest.param((None,), (TIMEOUT,), (HE, None, 1.25), id="a timeout"),
])
def test_the_terminal_attempt_record(results, ends, then):
    rig = a_rig(results, ends)
    status, exit_code, duration = then

    ran(rig, explore(passing))

    assert rig.journal.record_attempt.call_args_list == [
        call(STORY, CARD_ID, "explore", AttemptRecord(1, DISPATCH_1, S, None, None, PROMPT_1, result_path(1), LOG_1)),
        call(STORY, CARD_ID, "explore",
             AttemptRecord(1, DISPATCH_1, status, exit_code, duration, PROMPT_1, result_path(1), LOG_1)),
    ]


@pytest.mark.parametrize("results, ends", [
    pytest.param((VALID,), (CLEAN,), id="after a clean exit"),
    pytest.param((VALID,), (EXIT_3,), id="after a non-zero exit"),
    pytest.param((None,), (TIMEOUT,), id="after a timeout"),
])
def test_the_runner_never_opens_the_log(results, ends):
    rig = a_rig(results, ends)

    ran(rig, explore(passing))

    assert ([c for c in rig.disk.calls if c[1].name == STDOUT_NAME], LOG_1 in rig.disk.files) == ([], True)


@pytest.mark.parametrize("phase, given, then", [
    pytest.param(explore(passing), {"results": (None, VALID)},
                 (("returned", PRODUCED), [(1, S), (1, HE), (2, S), (2, OK)], [redispatched(1, no_file(1))]),
                 id="a harness error is redispatched once and the second attempt can succeed"),
    pytest.param(explore(passing), {"results": (VALID,)}, (("returned", PRODUCED), [(1, S), (1, OK)], []),
                 id="an ok first attempt dispatches once"),
    pytest.param(explore(passing), {"results": (None, VALID), "folders": {attempt_folder(1), attempt_folder(2)}},
                 (("returned", PRODUCED), [(3, S), (3, HE), (4, S), (4, OK)], [redispatched(3, no_file(3))]),
                 id="the warning names the recorded attempt number"),
    pytest.param(explore(passing), {"results": (None, NOT_JSON, VALID)},
                 (("returned", PRODUCED), [(1, S), (1, HE), (2, S), (2, SI), (3, S), (3, OK)],
                  [redispatched(1, no_file(1))]),
                 id="a redispatch does not spend the budget"),
    pytest.param(explore(passing), {"results": (None, NOT_JSON)},
                 ((SI, not_json(3)), [(1, S), (1, HE), (2, S), (2, SI), (3, S), (3, SI)], [redispatched(1, no_file(1))]),
                 id="a redispatch plus a spent budget stops at budget plus one"),
    pytest.param(explore(passing, retry=Retry(2, ("schema_invalid",))), {"results": (NOT_JSON, None, VALID)},
                 (("returned", PRODUCED), [(1, S), (1, SI), (2, S), (2, HE), (3, S), (3, OK)],
                  [redispatched(2, no_file(2))]),
                 id="a harness error after a schema retry is still redispatched"),
    pytest.param(explore(passing, retry=Retry(2, ("schema_invalid",))), {"results": (NOT_JSON, None)},
                 ((HE, no_file(3)), [(1, S), (1, SI), (2, S), (2, HE), (3, S), (3, HE)], [redispatched(2, no_file(2))]),
                 id="a second harness error after a schema retry fails the phase"),
    pytest.param(explore(passing), {"results": (None,)},
                 ((HE, no_file(2)), [(1, S), (1, HE), (2, S), (2, HE)], [redispatched(1, no_file(1))]),
                 id="two harness errors fail the phase"),
    pytest.param(explore(passing, retry=None), {"results": (None, VALID)},
                 (("returned", PRODUCED), [(1, S), (1, HE), (2, S), (2, OK)], [redispatched(1, no_file(1))]),
                 id="a phase with no retry block still gets the redispatch"),
    pytest.param(explore(passing), {"results": (VALID,), "ends": (EXIT_3, CLEAN)},
                 (("returned", PRODUCED), [(1, S), (1, HE), (2, S), (2, OK)],
                  [redispatched(1, "the harness exited 3")]),
                 id="a non-zero exit is redispatched"),
    pytest.param(spec_phase(), {"results": (None,), "ends": (EXIT_2, CLEAN)},
                 (("returned", None), [(1, S), (1, HE), (2, S), (2, OK)],
                  [redispatched(1, "the harness exited 2", "spec")]),
                 id="a result-less phase redispatches a bad exit"),
    pytest.param(explore(raising), {"results": (None, VALID)},
                 ((GF, RAISED), [(1, S), (1, HE), (2, S), (2, GF)], [redispatched(1, no_file(1))]),
                 id="a broken gate on the redispatch fails at once"),
    pytest.param(explore(passing), {"results": (None,), "ends": (TIMEOUT,)}, ((HE, TIMED_OUT), [(1, S), (1, HE)], []),
                 id="a timeout is never redispatched"),
    pytest.param(explore(passing), {"results": (None,), "ends": (LIMITED,)},
                 ((HE, "the harness exited 1"), [(1, S), (1, HE)], []),
                 id="a usage-limit hit is never redispatched"),
])
def test_the_redispatch(phase, given, then):
    rig = a_rig(**given)

    outcome = ran(rig, phase)

    assert (outcome, attempts_of(rig.journal), rig.agent.warnings) == then


def test_the_redispatch_brief_carries_no_feedback():
    rig = a_rig((None, VALID))

    rig.agent.run(explore(passing), CONTEXT, RENDERED)
    first, second = rig.launcher.prompts

    assert (FEEDBACK_HEADING in second, second) == (
        False, first.replace(str(attempt_folder(1)), str(attempt_folder(2))))


def test_each_call_gets_its_own_redispatch():
    rig = a_rig((None, VALID, None, VALID))

    first = rig.agent.run(explore(passing), CONTEXT, RENDERED)
    second = rig.agent.run(explore(passing, name="spec"), CONTEXT, RENDERED)

    assert (first, second, rig.agent.warnings) == (
        PRODUCED, PRODUCED, [redispatched(1, no_file(1)), redispatched(1, no_file(1, "spec"), "spec")])


@pytest.mark.parametrize("phases, results, ends, run_default, then", [
    pytest.param((explore(passing), explore(passing, name="spec")), (VALID,), (CLEAN,), 600.0,
                 ([("returned", PRODUCED), ("returned", PRODUCED)],
                  [("explore", 1, S, 120.0), ("explore", 1, OK, 120.0), ("spec", 1, S, 600.0), ("spec", 1, OK, 600.0)],
                  [120.0, 600.0]),
                 id="each attempt records the timeout resolved for its phase"),
    pytest.param((explore(passing),), (VALID,), (EXIT_3, CLEAN), 45.0,
                 ([("returned", PRODUCED)],
                  [("explore", 1, S, 120.0), ("explore", 1, HE, 120.0), ("explore", 2, S, 120.0), ("explore", 2, OK, 120.0)],
                  [120.0, 120.0]),
                 id="a redispatch keeps the phase timeout"),
    pytest.param((explore(passing),), (None,), (TIMEOUT,), 45.0,
                 ([(HE, TIMED_OUT)], [("explore", 1, S, 120.0), ("explore", 1, HE, 120.0)], [120.0]),
                 id="a timed-out attempt under an override is dispatched once with it"),
])
def test_timeouts(phases, results, ends, run_default, then):
    rig = a_rig(results, ends, settings=replace(SETTINGS, harness_timeouts={"explore": 120.0}, harness_timeout=run_default))

    outcomes = [ran(rig, phase) for phase in phases]

    recorded = [(c.args[2], c.args[3].n, c.args[3].status, c.args[3].dispatch.timeout)
                for c in rig.journal.record_attempt.call_args_list]
    assert (outcomes, recorded, [dispatch.timeout for dispatch, _mode, _log in rig.launcher.calls]) == then


@pytest.mark.parametrize("phase, results, then", [
    pytest.param(explore(placeholder_summary), (TODO, VALID),
                 (("returned", PRODUCED), [(1, S), (1, GF), (2, S), (2, OK)], [], None),
                 id="a retryable gate failure is retried"),
    pytest.param(explore(raising, retry=Retry(3, RETRY.on)), (VALID,), ((GF, RAISED), [(1, S), (1, GF)], [], RAISED),
                 id="a raising gate stops after one dispatch"),
    pytest.param(explore(chatty, retry=Retry(3, RETRY.on)), (VALID,),
                 ((GF, returned("chatty", "str")), [(1, S), (1, GF)], [], returned("chatty", "str")),
                 id="a str gate stops after one dispatch"),
    pytest.param(explore(empty_list, retry=Retry(3, RETRY.on)), (VALID,),
                 ((GF, returned("empty_list", "list")), [(1, S), (1, GF)], [], returned("empty_list", "list")),
                 id="an empty-list gate stops after one dispatch"),
    pytest.param(explore(warning), (VALID,), (("returned", PRODUCED), [(1, S), (1, OK)], [WARNED], None),
                 id="a warning gate passes and warns once"),
    pytest.param(explore(warning, blocked, retry=None), (VALID,), ((GF, BLOCKED), [(1, S), (1, GF)], [WARNED], BLOCKED),
                 id="a warning before a failing gate is kept once"),
    pytest.param(explore(blocked_with_detail), (VALID,),
                 ((GF, BLOCKED_DETAIL), [(1, S), (1, GF), (2, S), (2, GF)], [], BLOCKED_DETAIL),
                 id="a failing gate records the rendered message as the phase detail"),
    pytest.param(spec_phase(expects_nothing), (None,), (("returned", None), [(1, S), (1, OK)], [], None),
                 id="a result-less phase runs its gates against None"),
])
def test_gates_through_the_runner(phase, results, then):
    rig = a_rig(results)

    outcome = ran(rig, phase)

    assert (outcome, attempts_of(rig.journal), rig.agent.warnings, last_detail(rig.journal)) == then


def test_a_retryable_gate_failure_feeds_its_message_back():
    rig = a_rig((TODO, VALID))

    rig.agent.run(explore(placeholder_summary), CONTEXT, RENDERED)

    assert rig.launcher.prompts[1] == append_feedback(brief(2), (PLACEHOLDER,))


def test_a_gate_failure_keeps_the_dispatchs_own_result():
    rig = a_rig()

    with pytest.raises(AgentPhaseFailed) as caught:
        rig.agent.run(explore(blocked, retry=None), CONTEXT, RENDERED)

    assert (caught.value.outcome, caught.value.result) == (GF, PRODUCED)


def test_an_unbindable_gate_propagates_and_fails_the_phase():
    rig = a_rig()

    with pytest.raises(EngineError) as caught:
        rig.agent.run(explore(output_gate), CONTEXT, RENDERED)

    assert ((caught.value.phase, caught.value.function, caught.value.parameter), len(rig.launcher.calls),
            attempts_of(rig.journal), phases_of(rig.journal), last_detail(rig.journal)) == (
        ("explore", "output_gate", "provided_verification"), 1, [(1, S)], [("explore", S), ("explore", "failed")],
        "EngineError: phase 'explore', function 'output_gate', parameter 'provided_verification': no value for a"
        " required parameter (available: card, explore, repo_dir, result, worktree)")


def test_a_control_flow_signal_from_a_gate_propagates_unrecorded():
    rig = a_rig()

    with pytest.raises(ControlSignal):
        rig.agent.run(explore(signalling), CONTEXT, RENDERED)

    assert (len(rig.launcher.calls), phases_of(rig.journal)) == (1, [("explore", S)])


@pytest.mark.parametrize("given, raised, then", [
    pytest.param({"ends": (LAUNCH_FAILED,)}, LaunchFailed,
                 (1, [(1, S)], "LaunchFailed: FileNotFoundError: [Errno 2] No such file or directory: 'claude'"),
                 id="a launcher raising LaunchFailed"),
    pytest.param({"ends": (OSError("the run directory went away"),)}, OSError,
                 (1, [(1, S)], "OSError: the run directory went away"), id="a launcher raising OSError"),
    pytest.param({"files": {PROMPT_1: OSError(28, "No space left on device")}}, EngineError,
                 (0, [], f"EngineError: phase 'explore': cannot write the prompt to {PROMPT_1}: OSError: [Errno 28] No"
                         " space left on device"),
                 id="a prompt that cannot be written"),
    pytest.param({"files": {attempt_folder(1): PermissionError(13, "Permission denied")}}, EngineError,
                 (0, [], f"EngineError: phase 'explore': cannot make the attempt folder {attempt_folder(1)}:"
                         " PermissionError: [Errno 13] Permission denied"),
                 id="an attempt folder that cannot be made"),
    pytest.param({"attempt_error": RuntimeError("the projection is on fire")}, RuntimeError,
                 (0, [(1, S)], "RuntimeError: the projection is on fire"), id="a failing record_attempt"),
])
def test_run_raises(given, raised, then):
    rig = a_rig(**given)

    with pytest.raises(raised):
        rig.agent.run(explore(passing), CONTEXT, RENDERED)

    assert (len(rig.launcher.calls), attempts_of(rig.journal), last_detail(rig.journal)) == then
    assert (phases_of(rig.journal), rig.agent.warnings) == ([("explore", S), ("explore", "failed")], [])


@pytest.mark.parametrize("context, settings, reason", [
    pytest.param({"card": CARD_ID}, SETTINGS, WORKTREE_REASON, id="no worktree"),
    pytest.param({"card": CARD_ID, "worktree": None}, SETTINGS, WORKTREE_REASON, id="a worktree of None"),
    pytest.param(CONTEXT, replace(SETTINGS, harness_map={"explorer": HarnessAssignment(harness="codex", model="o")}),
                 "role 'explorer' is routed to harness 'codex', which has no adapter (adapters: fake)",
                 id="an unknown harness from the map"),
])
def test_run_refuses_before_recording(context, settings, reason):
    rig = a_rig(settings=settings)

    with pytest.raises(EngineError) as caught:
        rig.agent.run(explore(passing), context, RENDERED)

    assert (caught.value.phase, caught.value.reason, rig.journal.mock_calls, rig.launcher.calls, rig.disk.calls) == (
        "explore", reason, [], [], [])


def test_a_role_that_does_not_load_records_nothing():
    rig = a_rig(role=BROKEN_ROLE)

    with pytest.raises(RoleBundleError) as caught:
        rig.agent.run(explore(passing), CONTEXT, RENDERED)

    assert (caught.value is BROKEN_ROLE, rig.journal.mock_calls, rig.launcher.calls) == (True, [], [])


@pytest.mark.parametrize("given, then", [
    pytest.param({"phase_error": busy_on_done}, [S, "done"], id="from record_phase done"),
    pytest.param({"attempt_error": BUSY}, [S], id="from record_attempt"),
])
def test_a_busy_journal_propagates_without_a_failed_record(given, then):
    rig = a_rig(**given)

    with pytest.raises(JournalBusy) as caught:
        rig.agent.run(explore(passing), CONTEXT, RENDERED)

    assert (caught.value is BUSY, [c.args[2].status for c in rig.journal.record_phase.call_args_list]) == (True, then)


@pytest.mark.parametrize("role, phase, results, then", [
    pytest.param(EXPLORER, explore(passing), (VALID,), append_feedback(brief(1), ()),
                 id="the prompt is the whole brief with its result contract"),
    pytest.param(EXPLORER, spec_phase(), (None,), append_feedback(compose_brief(EXPLORER, RENDERED), ()),
                 id="a result-less phase gets no result contract"),
    pytest.param(BARE, explore(passing), (VALID,), append_feedback(brief(1, BARE), ()),
                 id="a role with no methodology still composes"),
])
def test_the_brief(role, phase, results, then):
    rig = a_rig(results, role=role)

    rig.agent.run(phase, CONTEXT, RENDERED)

    assert rig.launcher.prompts == [then]


def test_the_brief_holds_its_parts_in_order():
    rig = a_rig()

    rig.agent.run(explore(passing), CONTEXT, RENDERED)
    prompt = rig.launcher.prompts[0]
    marks = ["Standing instructions for explorer.", f"{METHODOLOGY_HEADING_PREFIX}test-driven-development.md",
             "## the loop", "Red, green, refactor.", "# phase: explore", RESULT_HEADING, str(result_path(1))]

    assert [prompt.index(mark) for mark in marks] == sorted(prompt.index(mark) for mark in marks)


@pytest.mark.parametrize("phase, results, keys", [
    pytest.param(explore(passing), (VALID,), ('"summary"', '"blockers"', '"required"', '"additionalProperties": false'),
                 id="an explore phase's CriticResult"),
    pytest.param(spec_phase(result=SpecResult), (SPEC_VALID,), ('"path"', '"note"', '"additionalProperties": false'),
                 id="a spec phase's SpecResult"),
])
def test_the_result_contract_embeds_the_result_schema(phase, results, keys):
    rig = a_rig(results)

    rig.agent.run(phase, CONTEXT, RENDERED)
    contract = rig.launcher.prompts[0].split(RESULT_HEADING, 1)[1]

    assert [key for key in keys if key not in contract] == []


def test_the_recorded_prompt_path_is_the_launchers():
    rig = a_rig()

    rig.agent.run(explore(passing), CONTEXT, RENDERED)
    recorded = rig.journal.record_attempt.call_args_list[-1].args[3].prompt_path
    pointed = rig.launcher.calls[0][0].prompt_path

    assert (recorded, pointed, rig.disk.files[pointed].decode("utf-8")) == (PROMPT_1, PROMPT_1, rig.launcher.prompts[0])


@pytest.mark.parametrize("phase, results, index, then", [
    pytest.param(explore(passing), (INVALID,), 0, append_feedback(brief(1), ()),
                 id="the first prompt carries no feedback and its own result path"),
    pytest.param(explore(passing), (INVALID,), 1, append_feedback(brief(2), (INVALID_DETAIL,)),
                 id="a retry carries the feedback after exactly one contract"),
    pytest.param(explore(passing, retry=Retry(3, RETRY.on)), (NOT_JSON, INVALID), 2,
                 append_feedback(brief(3), (not_json(1), INVALID_DETAIL)),
                 id="a third attempt carries both blocks oldest first with one contract"),
    pytest.param(explore(passing, retry=Retry(2, ("schema_invalid",))), (NOT_JSON, None, VALID), 2,
                 append_feedback(brief(3), (not_json(1),)),
                 id="a redispatch after a schema retry keeps the one feedback block"),
])
def test_feedback_through_the_runner(phase, results, index, then):
    rig = a_rig(results)

    ran(rig, phase)

    assert rig.launcher.prompts[index] == then


def test_the_harness_names_come_from_the_launcher():
    rig = a_rig(names=HarnessNames(frozenset({"fake", "codex"}), "codex"))

    rig.agent.run(explore(passing), CONTEXT, RENDERED)
    dispatch = rig.launcher.calls[0][0]

    assert (dispatch.harness, dispatch.model) == ("codex", "codex-model")
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_agent_runner.py`
Expected: collection error, `No module named 'unlit.modules.workflow.application.ports.phase_journal'`.

- [ ] **Step 3: Write the journal port**

Create `unlit/modules/workflow/application/ports/phase_journal.py`:

```python
from typing import Protocol

from unlit.modules.workflow.domain.journal import AttemptRecord, PhaseRecord


class PhaseJournal(Protocol):
    """Where a card's phases, and the attempts at them, are recorded."""

    def record_phase(self, story_id: str, card_id: str, phase: PhaseRecord) -> None:
        """Record `phase` of the card `card_id` of the story `story_id`, replacing the earlier record of the phase of
        that name. `JournalBusy` when the journal gave up after its own retries; any other error propagates."""
        ...

    def record_attempt(self, story_id: str, card_id: str, phase_name: str, attempt: AttemptRecord) -> None:
        """Record `attempt` of the phase `phase_name` of the card `card_id` of the story `story_id`, replacing the
        earlier record with its number. `JournalBusy` when the journal gave up after its own retries; any other error
        propagates."""
        ...
```

- [ ] **Step 4: Write the runner**

Create `unlit/modules/workflow/application/services/agent_runner.py`:

```python
from collections.abc import Mapping, Sequence
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from typing import Any

from unlit.kernel.time import Clock
from unlit.modules.workflow.application.logic.binding import gate_values
from unlit.modules.workflow.application.logic.brief import compose_brief
from unlit.modules.workflow.application.logic.dispatch import (
    append_feedback,
    broken_gate_message,
    build_dispatch,
    resolve_target,
    timeout_for,
)
from unlit.modules.workflow.application.ports.agent_launcher import AgentLauncher
from unlit.modules.workflow.application.ports.phase_journal import PhaseJournal
from unlit.modules.workflow.application.ports.role_files import RoleFiles
from unlit.modules.workflow.application.services.attempt_service import AttemptService
from unlit.modules.workflow.application.services.gate_evaluation import GateEvaluationService
from unlit.modules.workflow.domain.dispatch import RESULT_NAME, STDOUT_NAME, RunnerSettings, Target, Verdict
from unlit.modules.workflow.domain.errors import AgentPhaseFailed, EngineError, JournalBusy
from unlit.modules.workflow.domain.journal import AttemptRecord, PhaseRecord, PhaseStatus
from unlit.modules.workflow.domain.phases import AgentPhase
from unlit.modules.workflow.domain.prompt import RenderedPrompt
from unlit.modules.workflow.domain.roles import RoleBundle


class AgentRunnerService:
    """Runs one agent phase of a card to a terminal outcome.

    `warnings` starts empty and collects, across calls, every gate warning and every one-shot redispatch.
    """

    def __init__(
        self,
        *,
        roles: RoleFiles,
        launcher: AgentLauncher,
        journal: PhaseJournal,
        attempts: AttemptService,
        gates: GateEvaluationService,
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
        self.warnings: list[str] = []

    def run(self, phase: AgentPhase, context: Mapping[str, Any], rendered: RenderedPrompt) -> Any:
        """Run `phase` and return its result: the validated result's JSON dump, or `None` for a phase with no result.

        Before anything is recorded or launched, the role is loaded (its `RoleBundleError` propagates), its harness and
        model resolved, and `context["worktree"]` read; a resolution failure, or a worktree missing or `None`, raises
        `EngineError` naming the phase. Then the phase is recorded `started` and attempts run, each recorded `started`
        before its launch and again with how it ended. An attempt is retried within `phase.retry.max_attempts` (1 with
        no retry block) on the outcomes `phase.retry.on` names, each failure's detail fed back to the next brief; the
        first `harness_error` of a call that did not time out gets one more dispatch that spends no budget; a broken
        gate or a usage-limit hit ends the phase at once. On `ok` the phase is recorded `done`; otherwise `failed` with
        the detail, and `AgentPhaseFailed` is raised carrying the outcome, the detail and any result the attempt made.

        After `started`: `JournalBusy` propagates with nothing more recorded; any other `Exception` records the phase
        `failed` with `"<class>: <text>"` and propagates unchanged, never redispatched; a `BaseException` that is not an
        `Exception` propagates with nothing more recorded.
        """
        role = self._roles.load(phase.role)
        names = self._launcher.harnesses()
        target = resolve_target(
            role, self._settings.harness_map, names.names, default_harness=names.default, phase=phase.name
        )
        cwd = self._worktree(context, phase.name)
        started_at = self._clock.now()
        self._record_phase(phase.name, "started", started_at, None, None)
        budget = 1 if phase.retry is None else phase.retry.max_attempts
        retry_on = () if phase.retry is None else phase.retry.on
        feedback: list[str] = []
        redispatched = False
        counted = 0
        try:
            while True:
                n, verdict = self._attempt(phase, context, rendered, tuple(feedback), target, role, cwd)
                if verdict.status == "ok":
                    self._record_phase(phase.name, "done", started_at, self._clock.now(), None)
                    return verdict.result
                if verdict.limit is not None:
                    break
                if verdict.status == "harness_error" and not redispatched and not verdict.timed_out:
                    redispatched = True
                    self.warnings.append(
                        f"phase {phase.name!r}: attempt {n} ended harness_error ({verdict.detail}); dispatching once more"
                    )
                    continue
                counted += 1
                if verdict.fatal or verdict.status not in retry_on or counted >= budget:
                    break
                feedback.append(verdict.detail or verdict.status)
        except JournalBusy:
            raise
        except Exception as error:
            self._record_phase(phase.name, "failed", started_at, self._clock.now(), f"{type(error).__name__}: {error}")
            raise
        detail = verdict.detail or verdict.status
        self._record_phase(phase.name, "failed", started_at, self._clock.now(), detail)
        raise AgentPhaseFailed(phase.name, outcome=verdict.status, detail=detail, result=verdict.result)

    def _attempt(
        self,
        phase: AgentPhase,
        context: Mapping[str, Any],
        rendered: RenderedPrompt,
        feedback: Sequence[str],
        target: Target,
        role: RoleBundle,
        cwd: Path,
    ) -> tuple[int, Verdict]:
        n, folder = self._attempts.open_attempt(self._settings.run_folder / self._settings.card_id, phase.name)
        brief = compose_brief(
            role,
            rendered,
            result_path=None if phase.result is None else folder / RESULT_NAME,
            result_model=phase.result,
        )
        prompt_path = self._attempts.write_prompt(replace(rendered, text=append_feedback(brief, feedback)), folder)
        timeout = timeout_for(phase.name, self._settings.harness_timeouts, self._settings.harness_timeout)
        dispatch = build_dispatch(
            target=target, role=role, cwd=cwd, prompt_path=prompt_path, attempt_dir=folder, timeout=timeout
        )
        stdout_path = folder / STDOUT_NAME
        self._record_attempt(
            phase.name,
            AttemptRecord(n, dispatch, "started", None, None, prompt_path, dispatch.result_path, stdout_path),
        )
        end = self._launcher.launch(dispatch, mode=self._settings.launcher_mode, stdout_path=stdout_path)
        verdict = self._attempts.classify(end, None if phase.result is None else dispatch.result_path, phase.result)
        if verdict.status == "ok":
            verdict = self._judge(phase, context, verdict)
        self._record_attempt(
            phase.name,
            AttemptRecord(
                n, dispatch, verdict.status, end.exit_code, end.duration, prompt_path, dispatch.result_path, stdout_path
            ),
        )
        return n, verdict

    def _judge(self, phase: AgentPhase, context: Mapping[str, Any], verdict: Verdict) -> Verdict:
        gates = self._gates.evaluate(phase, gate_values(context, phase.name, verdict.result), self.warnings)
        if gates.kind == "fail" and gates.detail is not None:
            return Verdict("gate_failed", detail=gates.detail["message"], result=verdict.result)
        if gates.kind == "broken" and gates.detail is not None:
            return Verdict(
                "gate_failed",
                detail=broken_gate_message(phase.name, gates.detail),
                fatal=True,
                result=verdict.result,
            )
        return verdict

    def _record_phase(
        self, name: str, status: PhaseStatus, started_at: datetime, ended_at: datetime | None, detail: str | None
    ) -> None:
        self._journal.record_phase(
            self._settings.story_id,
            self._settings.card_id,
            PhaseRecord(name, "agent", status, started_at, ended_at, detail),
        )

    def _record_attempt(self, phase_name: str, attempt: AttemptRecord) -> None:
        self._journal.record_attempt(self._settings.story_id, self._settings.card_id, phase_name, attempt)

    def _worktree(self, context: Mapping[str, Any], phase_name: str) -> Path:
        worktree = context.get("worktree")
        if worktree is None:
            raise EngineError(
                "cannot dispatch: the context has no worktree to run the harness in (the worktree phase runs before"
                " any agent phase that writes)",
                phase=phase_name,
            )
        return Path(worktree)
```

If `uv run xarch check --strict` lists `_record_attempt` under `weak` as a method that only forwards (`pass-through`),
inline its body at its two call sites (`self._journal.record_attempt(self._settings.story_id, self._settings.card_id,
phase.name, AttemptRecord(...))`) and delete the method. No function may sit at the top level of a `services/` file
(the profile reports one as `weak`): keep `_worktree` a method.

- [ ] **Step 5: Run the tests**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_agent_runner.py`
Expected: all pass. If a schema-invalid row fails only in the detail, print
`Verdict.of_result_text(result_path(1), INVALID, CriticResult).detail` and check the runner records that exact text;
never loosen the expected value.

- [ ] **Step 6: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green (`test_no_wall_clock.py` included: the runner reads only `FakeClock`).

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/workflow/application/ports/phase_journal.py unlit/modules/workflow/application/services/agent_runner.py \
  tests/modules/workflow/application/services/test_agent_runner.py
git commit -m "feat(workflow): AgentRunnerService runs one agent phase to a terminal outcome"
```

---

### Task 7: The test map and the two deviations

`uv run pytest -q` runs the map meta-tests (`tests/architecture/test_map_rows_name_real_tests.py`,
`tests/architecture/test_findings_name_their_closing.py`); they are this task's red/green. A closing must read
``Closed by card `<8 hex>` `` or `None, by design.`

**Files:**
- Modify: `docs/project/engine-test-map/test_dispatch.md`, `docs/project/engine-deviations.md`

**Interfaces:**
- Consumes: the test names and ids of Tasks 1-6 exactly as written there.
- Produces: nothing code reads.

- [ ] **Step 1: Replace the runner's rows**

The rows to replace are line 55 (`test_the_attempt_directory_is_outside_the_worktree:101`) and lines 78-154 (from
`test_a_valid_result_with_passing_gates_is_the_phase_result:613` through
`test_a_launcher_without_on_spawn_still_works_inside_a_bridge_call:2378`). Write the block below to
`/tmp/rows_bc8bb7ca.md` (its first line is the new `:101` row, the other 77 lines the new `:613`-`:2378` rows), then run:

```bash
python3 - <<'EOF'
from pathlib import Path
path = Path("docs/project/engine-test-map/test_dispatch.md")
lines = path.read_text().splitlines(keepends=True)
new = Path("/tmp/rows_bc8bb7ca.md").read_text().splitlines(keepends=True)
assert lines[54].startswith("| `test_the_attempt_directory_is_outside_the_worktree:101`"), lines[54]
assert lines[77].startswith("| `test_a_valid_result_with_passing_gates_is_the_phase_result:613`"), lines[77]
assert lines[153].startswith("| `test_a_launcher_without_on_spawn_still_works_inside_a_bridge_call:2378`"), lines[153]
assert len(new) == 78
lines[54] = new[0]
lines[77:154] = new[1:]
path.write_text("".join(lines))
EOF
```

The block:

```markdown
| `test_the_attempt_directory_is_outside_the_worktree:101` | reshaped | `R::test_run_returns[a valid result with passing gates is the phase result]`, `S::test_open_attempt` | the folder is `<run folder>/<card>/<phase>.<n>`, never under the worktree; that the run folder is `runstore`'s is Finding 2 |
| `test_a_valid_result_with_passing_gates_is_the_phase_result:613` | reshaped | `R::test_run_returns[a valid result with passing gates is the phase result]`, `R::test_the_phase_records[a done phase is started then done]` | |
| `test_the_injected_launcher_is_the_only_way_a_process_could_start:631` | reshaped | `R::test_the_launcher_gets_the_attempts_dispatch`, `A::test_launch` | no `Popen` trap: the service imports no process code, and the argv is the harness's (`BuildCommand`) |
| `test_the_outcome_is_journalled_on_the_attempt:664` | reshaped | `R::test_the_terminal_attempt_record[a clean exit]` | the whole record; `AttemptRecord` has no usage fields |
| `test_the_engine_never_opens_the_harness_log[3]:703` | reshaped | `R::test_the_runner_never_opens_the_log[after a clean exit, after a non-zero exit, after a timeout]` | no file call names `stdout.log`; the log's state is the launcher's |
| `test_a_timed_out_attempt_journals_its_duration_and_no_usage:748` | reshaped | `R::test_the_terminal_attempt_record[a timeout]` | |
| `test_a_persistently_invalid_result_retries_to_max_attempts_then_fails:767` | reshaped | `R::test_run_fails[a persistently invalid result retries to max attempts then fails]`, `R::test_feedback_through_the_runner[a retry carries the feedback after exactly one contract]` | |
| `test_a_non_json_result_is_schema_invalid_and_retried:793` | reshaped | `R::test_run_returns[a non-json result is schema invalid and retried]` | |
| `test_two_harness_errors_fail_the_phase_as_today:808` | reshaped | `R::test_the_redispatch[two harness errors fail the phase]` | |
| `test_a_non_zero_exit_is_harness_error:838` | reshaped | `R::test_run_fails[a non-zero exit is a harness error]` | the whole detail |
| `test_a_timeout_is_harness_error_and_the_log_survives:851` | reshaped | `R::test_run_fails[a timeout is a harness error]`, `R::test_the_runner_never_opens_the_log[after a timeout]` | the log stays where the launcher left it |
| `test_a_harness_error_is_redispatched_once_and_the_second_attempt_can_succeed:876` | reshaped | `R::test_the_redispatch[a harness error is redispatched once and the second attempt can succeed]` | |
| `test_an_ok_first_attempt_dispatches_once:894` | reshaped | `R::test_the_redispatch[an ok first attempt dispatches once]` | |
| `test_a_redispatch_brief_carries_no_harness_error_feedback:906` | reshaped | `R::test_the_redispatch_brief_carries_no_feedback` | |
| `test_the_redispatch_warning_names_the_journalled_attempt_number:922` | reshaped | `R::test_the_redispatch[the warning names the recorded attempt number]` | |
| `test_a_redispatch_does_not_consume_the_retry_budget:941` | reshaped | `R::test_the_redispatch[a redispatch does not spend the budget]` | |
| `test_a_redispatch_plus_a_spent_retry_budget_stops_at_budget_plus_one:957` | reshaped | `R::test_the_redispatch[a redispatch plus a spent budget stops at budget plus one]` | |
| `test_a_harness_error_after_a_schema_retry_is_still_redispatched:975` | reshaped | `R::test_the_redispatch[a harness error after a schema retry is still redispatched]`, `R::test_feedback_through_the_runner[a redispatch after a schema retry keeps the one feedback block]` | |
| `test_a_second_harness_error_after_a_schema_retry_fails_the_phase:997` | reshaped | `R::test_the_redispatch[a second harness error after a schema retry fails the phase]` | |
| `test_a_phase_with_no_retry_block_still_gets_the_redispatch:1017` | reshaped | `R::test_the_redispatch[a phase with no retry block still gets the redispatch]` | |
| `test_a_broken_gate_on_the_redispatch_fails_at_once:1032` | reshaped | `R::test_the_redispatch[a broken gate on the redispatch fails at once]` | |
| `test_a_non_zero_exit_is_redispatched:1049` | reshaped | `R::test_the_redispatch[a non-zero exit is redispatched]` | |
| `test_a_timeout_is_never_redispatched:1061` | reshaped | `R::test_the_redispatch[a timeout is never redispatched]` | |
| `test_timeout_for_prefers_the_phase_override_then_the_run_default_then_1800:1119` | reshaped | `L::test_timeout_for[the phase override wins, the run default is next, neither is 1800, only another phase's override is 1800, an override for another phase is not read, a sub-floor override passes through, a sub-floor run default passes through]` | a pure rule |
| `test_the_production_runner_factory_resolves_1800_for_every_phase:1173` | left | — | the runner is built by the run commands (card `e12a99f9`, milestone 5); the 1800 default is `L::test_timeout_for[neither is 1800]` |
| `test_runners_do_not_share_one_overrides_table:1185` | left | — | `RunnerSettings` is frozen and built per runner, so no table is shared (`D::test_the_runner_settings_cannot_be_changed`) |
| `test_each_attempt_journals_the_timeout_resolved_for_its_phase:1202` | reshaped | `R::test_timeouts[each attempt records the timeout resolved for its phase]` | |
| `test_the_launcher_receives_the_resolved_timeout:1226` | reshaped | `R::test_timeouts[each attempt records the timeout resolved for its phase]`, `A::test_launch` | the dispatch carries the timeout; the adapter hands it to `Launch` |
| `test_a_redispatch_keeps_the_phase_timeout:1246` | reshaped | `R::test_timeouts[a redispatch keeps the phase timeout]` | |
| `test_a_timed_out_attempt_under_an_override_is_dispatched_once_with_it:1265` | reshaped | `R::test_timeouts[a timed-out attempt under an override is dispatched once with it]` | |
| `test_timeout_is_not_a_runner_field:1288` | left | — | an unknown keyword is Python's refusal; nothing of `unlit`'s own |
| `test_a_result_less_phase_redispatches_a_bad_exit:1302` | reshaped | `R::test_the_redispatch[a result-less phase redispatches a bad exit]` | |
| `test_a_launcher_exception_is_not_redispatched:1324` | reshaped | `R::test_run_raises[a launcher raising LaunchFailed, a launcher raising OSError]` | a launch that cannot start is `LaunchFailed` (deviation "A launch that cannot start is `LaunchFailed`") |
| `test_a_retryable_gate_failure_re_dispatches_with_the_gate_detail:1344` | reshaped | `R::test_gates_through_the_runner[a retryable gate failure is retried]`, `R::test_a_retryable_gate_failure_feeds_its_message_back` | |
| `test_a_gate_failure_outside_retry_on_is_not_retried:1369` | reshaped | `R::test_run_fails[a gate failure outside retry on is dispatched once]` | |
| `test_a_gate_failure_keeps_the_dispatch_s_own_result:1385` | reshaped | `R::test_a_gate_failure_keeps_the_dispatchs_own_result` | |
| `test_a_gate_that_raises_stops_after_one_dispatch:1403` | reshaped | `R::test_gates_through_the_runner[a raising gate stops after one dispatch]` | |
| `test_agent_runner_maps_a_broken_gate_to_a_fatal_gate_failed[3]:1479` | reshaped | `R::test_gates_through_the_runner[a raising gate stops after one dispatch, a str gate stops after one dispatch, an empty-list gate stops after one dispatch]` | the whole detail, recorded as the phase's |
| `test_a_warning_gate_passes_and_warns_exactly_once:1499` | reshaped | `R::test_gates_through_the_runner[a warning gate passes and warns once]` | |
| `test_a_failing_gate_records_the_rendered_message_as_the_detail:1517` | reshaped | `R::test_gates_through_the_runner[a failing gate records the rendered message as the phase detail]`, `R::test_a_retryable_gate_failure_feeds_its_message_back` | |
| `test_an_unbindable_gate_parameter_propagates_as_engine_error:1543` | reshaped | `R::test_an_unbindable_gate_propagates_and_fails_the_phase`, `G::test_an_unbindable_gate_propagates` | the whole detail |
| `test_a_warning_before_a_failing_gate_is_kept_once:1567` | reshaped | `R::test_gates_through_the_runner[a warning before a failing gate is kept once]` | |
| `test_a_result_less_phase_still_runs_its_gates_against_none:1585` | reshaped | `R::test_gates_through_the_runner[a result-less phase runs its gates against None]` | |
| `test_a_control_flow_signal_from_a_gate_is_not_caught:1608` | reshaped | `R::test_a_control_flow_signal_from_a_gate_propagates_unrecorded`, `G::test_a_control_flow_signal_is_not_caught` | |
| `test_agent_runner_takes_a_failing_verdict_from_the_shared_evaluator:1622` | reshaped | `R::test_gates_through_the_runner[a failing gate records the rendered message as the phase detail]`, `G::test_evaluate_gates[a failing mapping fails with its sorted message]` | no monkeypatched evaluator: the real one is driven through a failing gate |
| `test_agent_runner_maps_a_broken_verdict_from_the_shared_evaluator_to_fatal:1651` | reshaped | `R::test_gates_through_the_runner[a raising gate stops after one dispatch]`, `G::test_evaluate_gates[a raising gate is broken]` | as `:1622` |
| `test_a_phase_with_no_retry_block_dispatches_exactly_once:1676` | reshaped | `R::test_run_fails[a phase with no retry block dispatches exactly once]` | |
| `test_a_phase_with_no_result_model_declared_needs_no_table_entry:1693` | reshaped | `R::test_run_returns[a result-less phase returns None]` | there is no table to need an entry in; the result path is `spec.1/result.json` |
| `test_a_spec_phase_validates_its_result_and_returns_the_json_dump:1742` | reshaped | `R::test_run_returns[a spec phase returns its json dump]`, `R::test_the_result_contract_embeds_the_result_schema[a spec phase's SpecResult]` | |
| `test_a_spec_result_missing_path_is_schema_invalid_and_fails_the_phase:1759` | reshaped | `R::test_run_fails[a spec result missing path is schema invalid]` | the whole detail |
| `test_a_spec_attempt_that_writes_no_result_file_is_a_harness_error:1776` | reshaped | `R::test_run_fails[a spec attempt with no result file is a harness error]` | redispatched once, then the second attempt's detail |
| `test_an_unregistered_result_model_is_a_named_engine_error:1790` | left | — | a phase's `result` is its class (`domain/phases.py`); there is no result-model table by name |
| `test_a_context_with_no_worktree_is_a_named_engine_error:1805` | reshaped | `R::test_run_refuses_before_recording[no worktree, a worktree of None]` | nothing recorded, nothing launched |
| `test_a_failed_attempt_row_write_leaves_neither_line_nor_row:1818` | reshaped | `R::test_run_raises[a failing record_attempt]` | that an event and its row are one transaction is `runstore`'s |
| `test_all_four_outcome_names_are_journalled_as_distinct_values:1842` | reshaped | `R::test_the_four_outcomes_are_recorded_as_themselves[ok, schema_invalid, gate_failed, harness_error]` | |
| `test_an_unexpected_error_mid_attempt_still_closes_the_phase:1879` | reshaped | `R::test_run_raises[a launcher raising OSError]` | the whole detail |
| `test_a_busy_record_propagates_without_a_failed_phase_record[2]:1903` | reshaped | `R::test_a_busy_journal_propagates_without_a_failed_record[from record_phase done, from record_attempt]` | `JournalBusy` is the port's busy error |
| `test_a_default_runner_carries_the_shipped_result_model_table:1943` | left | — | a phase's `result` is its class; there is no result-model table by name |
| `test_the_production_runner_factory_carries_the_shipped_table:1961` | left | — | the runner is built by the run commands (card `e12a99f9`, milestone 5), and there is no table |
| `test_the_prompt_the_launcher_is_pointed_at_is_the_full_brief:1992` | reshaped | `R::test_the_brief_holds_its_parts_in_order`, `R::test_the_brief[the prompt is the whole brief with its result contract]` | |
| `test_the_result_contract_embeds_the_phases_result_schema:2013` | reshaped | `R::test_the_result_contract_embeds_the_result_schema[an explore phase's CriticResult]` | |
| `test_a_phase_with_no_declared_result_gets_no_result_contract:2028` | reshaped | `R::test_the_brief[a result-less phase gets no result contract]` | |
| `test_the_journalled_prompt_path_is_the_file_the_launcher_was_pointed_at:2051` | reshaped | `R::test_the_recorded_prompt_path_is_the_launchers` | |
| `test_a_role_with_no_methodology_still_composes_a_brief:2083` | reshaped | `R::test_the_brief[a role with no methodology still composes]` | |
| `test_a_methodology_documents_own_headings_survive_into_the_brief:2099` | reshaped | `R::test_the_brief_holds_its_parts_in_order` | |
| `test_a_prompt_that_cannot_be_written_is_a_named_engine_error:2116` | reshaped | `R::test_run_raises[a prompt that cannot be written]` | nothing launched, phase `failed` with the whole detail |
| `test_a_retry_prompt_carries_the_feedback_after_exactly_one_contract:2142` | reshaped | `R::test_feedback_through_the_runner[a retry carries the feedback after exactly one contract]` | the whole prompt |
| `test_a_third_attempt_accumulates_both_feedback_blocks_with_one_contract:2162` | reshaped | `R::test_feedback_through_the_runner[a third attempt carries both blocks oldest first with one contract]` | the whole prompt |
| `test_each_attempts_prompt_names_its_own_result_path:2186` | reshaped | `R::test_feedback_through_the_runner[the first prompt carries no feedback and its own result path, a retry carries the feedback after exactly one contract]` | |
| `test_a_retry_changes_only_the_result_path_and_the_feedback:2204` | reshaped | `R::test_feedback_through_the_runner[the first prompt carries no feedback and its own result path, a retry carries the feedback after exactly one contract]` | both prompts compared whole |
| `test_accumulated_feedback_blocks_keep_the_order_they_were_produced:2226` | reshaped | `R::test_feedback_through_the_runner[a third attempt carries both blocks oldest first with one contract]` | |
| `test_result_class_is_used_directly:2254` | reshaped | `R::test_run_returns[a result class is used directly]` | |
| `test_a_result_class_wins_over_a_same_named_table_entry:2271` | left | — | there is no result-model table by name |
| `test_phase_model_retry_is_honoured:2294` | reshaped | `R::test_run_returns[a schema retry then ok]` | |
| `test_phase_model_retry_does_not_retry_an_outcome_outside_on:2313` | reshaped | `R::test_run_fails[a gate failure not in on with attempts left is dispatched once]` | |
| `test_a_launcher_that_declares_on_spawn_gets_the_bridge_calls_hook:2350` | left | — | no `on_spawn` hook and no signature inspection (deviation "A launch carries a handle, not an `on_spawn` hook"); cancelling through the handle is the bridge's, card `da7f6748` |
| `test_a_launcher_that_declares_on_spawn_gets_none_outside_a_bridge_call:2366` | reshaped | `A::test_every_launch_gets_a_fresh_unkilled_handle` | outside a bridge call a launch's handle is fresh and never killed |
| `test_a_launcher_without_on_spawn_still_works_inside_a_bridge_call:2378` | left | — | no `on_spawn` hook (deviation "A launch carries a handle, not an `on_spawn` hook"); the bridge is card `da7f6748` |
```

- [ ] **Step 2: Update the header, the findings, the names and the count**

In `docs/project/engine-test-map/test_dispatch.md`:

1. In the `## Findings` list, replace Finding 1 and Finding 2 with:

```markdown
1. **The harness names and the default harness are given to `resolve_target`** by the runner, which asks its
   launcher (`AgentLauncher.harnesses`); `HarnessLauncher` reads them from `harness`'s `ListHarnesses`. Proved by
   `tests/modules/harness/application/test_list_harnesses.py` and
   `R::test_the_harness_names_come_from_the_launcher`. None, by design.
2. **The runner is given the run folder** (`RunnerSettings.run_folder`) and opens its attempts in
   `run_folder / card_id`; that the run folder is the one `runstore`'s `OpenRunFolder` answers is the engine entry's
   wiring. Closed by card `e12a99f9` (03.4.6.7).
```

   and append after Finding 6:

```markdown
7. **The journal port has no adapter yet** (`PhaseJournal`); the runner's records are proved against a mock with the
   port's spec. Closed by card `ce03275f` (03.4.6.4).
8. **A usage-limit hit ends the phase at once** until the waits land: a verdict carrying a `limit` is neither
   redispatched nor retried. Closed by card `cc440b98` (03.4.4.4).
9. **A running attempt cannot be cancelled yet**: `HarnessLauncher` makes a fresh `LaunchHandle` per launch, and nothing
   outside the adapter reaches it. Closed by card `da7f6748` (03.4.6.2).
```

2. In `## Where each name went`, replace the row
   `| \`STDOUT_NAME\`, \`_spawn_kwargs\`, \`AgentRunner\` and the rest of the runner | card \`bc8bb7ca\` (03.4.4.3) |`
   with:

```markdown
| `STDOUT_NAME`; new: `HarnessNames`, `RunnerSettings` | `unlit/modules/workflow/domain/dispatch.py` |
| `AgentRunner` (`__call__` is `run`, `_attempt`, `_worktree`, `_record_phase`, `_record_attempt`) | `AgentRunnerService` in `unlit/modules/workflow/application/services/agent_runner.py` (the profile names every service class `*Service`) |
| `AgentRunner.timeout_for` | `timeout_for` in `unlit/modules/workflow/application/logic/dispatch.py` |
| `AgentRunner.turn_allowance` | card `cc440b98` (03.4.4.4) |
| `_spawn_kwargs` | not brought (deviation "A launch carries a handle, not an `on_spawn` hook") |
| `walk.bind_arguments`, `walk.gate_values` | `unlit/modules/workflow/application/logic/binding.py` |
| `walk.GateVerdict`, `walk.RESERVED_CONTEXT_KEYS` | `unlit/modules/workflow/domain/gate_verdict.py` |
| `walk.evaluate_gates` | `GateEvaluationService.evaluate` in `unlit/modules/workflow/application/services/gate_evaluation.py` |
| `models.PhaseRun`, `models.Attempt` as the runner records them | `PhaseRecord`, `AttemptRecord` in `unlit/modules/workflow/domain/journal.py` |
| `store.record_phase`, `store.record_attempt` | the `PhaseJournal` port, `unlit/modules/workflow/application/ports/phase_journal.py` (Finding 7) |
| the launcher callable, `target.adapter.build_command` | the `AgentLauncher` port, `HarnessLauncher` over `harness`'s `BuildCommand` and `Launch`, `FakeAgentLauncher` |
| the launcher's own exceptions | `LaunchFailed` in `unlit/modules/workflow/domain/errors.py` |
| `store_db.StoreBusyError` as the runner sees it | `JournalBusy` in `unlit/modules/workflow/domain/errors.py` |
```

3. Replace the `## Tests` intro paragraph (the one that starts ``` `D` is ```) with:

```markdown
`D` is `tests/modules/workflow/domain/test_dispatch.py`, `L` `tests/modules/workflow/application/logic/test_dispatch.py`,
`S` `tests/modules/workflow/application/services/test_attempt_service.py`, `R`
`tests/modules/workflow/application/services/test_agent_runner.py`, `G`
`tests/modules/workflow/application/services/test_gate_evaluation.py`, `A`
`tests/modules/workflow/adapters/test_harness_launcher.py`. 97 rows are mapped and 41 are `left`.
```

4. Append to the `## Added` list:

```markdown
- `D::test_the_log_of_an_attempt_is_stdout_log`, `D::test_the_runner_settings_default_to_no_assignment_and_no_timeouts`,
  `D::test_the_runner_settings_cannot_be_changed`, `D::test_harness_names_compare_by_value`, and
  `tests/modules/workflow/domain/test_errors.py::test_a_launch_failure_carries_its_kind_and_message`,
  `tests/modules/workflow/domain/test_errors.py::test_a_busy_journal_is_a_runtime_error`: the runner's values.
- `tests/modules/workflow/application/logic/test_binding.py::test_bind_arguments`,
  `tests/modules/workflow/application/logic/test_binding.py::test_bind_arguments_refuses`,
  `tests/modules/workflow/application/logic/test_binding.py::test_gate_values`: `walk.py`'s binding rules, here because
  the runner needs them (card `c4d3cf88` maps `test_walk.py` onto them).
- `G::test_evaluate_gates`, `G::test_an_unbindable_gate_propagates`, `G::test_a_control_flow_signal_is_not_caught`: the
  shared evaluator on its own.
- `S::test_open_attempt`, `S::test_open_attempt_refuses`, and the `make_folder` rows of
  `tests/modules/workflow/application/ports/test_dispatch_files.py` and
  `tests/modules/workflow/adapters/test_local_dispatch_files.py`.
- `tests/modules/workflow/application/ports/test_agent_launcher.py`: the launcher's fake against its port.
- `A::test_harnesses`, `A::test_launch`, `A::test_launch_refuses`, `A::test_every_launch_gets_a_fresh_unkilled_handle`.
- `tests/modules/harness/application/test_list_harnesses.py::test_list_harnesses`,
  `tests/modules/harness/application/test_build_command.py::test_build_command`.
- `R::test_the_phase_records`, `R::test_each_call_gets_its_own_redispatch`,
  `R::test_a_role_that_does_not_load_records_nothing`, `R::test_run_raises[an attempt folder that cannot be made]`,
  `R::test_the_redispatch[a usage-limit hit is never redispatched]`.
```

Check the counts: `grep -c '| left |' docs/project/engine-test-map/test_dispatch.md` must print `41`, and
`grep -c '^| \`test_' docs/project/engine-test-map/test_dispatch.md` must print `138`.

- [ ] **Step 3: Add the two deviations**

Run `git log --format=%h -1 -- unlit/modules/workflow/adapters/harness_launcher.py` and use its output as `<commit>`
below (the Task 5 commit). Append to `docs/project/engine-deviations.md`:

```markdown

## A launch carries a handle, not an `on_spawn` hook

- **`am`.** `AgentRunner` inspects its launcher's signature (`_spawn_kwargs`) and, when the launcher declares
  `on_spawn`, passes `bridge.current_spawn_hook()`, or `None` outside a bridge call.
- **`unlit`.** `HarnessLauncher` (`unlit/modules/workflow/adapters/harness_launcher.py`) hands every `Launch` a new
  `LaunchHandle`, never reused and never killed by the adapter; nothing inspects a signature. Reaching the handle to
  cancel a running attempt is the bridge's (card `da7f6748`).
- **Differs from.** `am`'s `test_dispatch.py:2350`, `:2366` and `:2378`; the `unlit` pin is
  `tests/modules/workflow/adapters/test_harness_launcher.py::test_every_launch_gets_a_fresh_unkilled_handle`. No
  recording sees the hook.
- **Commit.** `<commit>`.
- **Milestone 5.** The replay need expect nothing.

## A launch that cannot start is `LaunchFailed`

- **`am`.** The launcher's own exception (`UnsupportedLauncherError`, `IsolationUnavailableError`, `ValueError`,
  `OSError`) propagates out of `AgentRunner`, and the phase's recorded detail is that class and its text.
- **`unlit`.** `HarnessLauncher` turns each refusal (`CommandRefused`, `LauncherUnsupported`, `IsolationUnavailable`,
  `LaunchRefused`) into `LaunchFailed(kind, message)`, so the phase's detail is `LaunchFailed: <kind>: <message>`.
- **Differs from.** `am`'s `test_dispatch.py:1324` and `:1879`; the `unlit` pins are
  `tests/modules/workflow/adapters/test_harness_launcher.py::test_launch_refuses` and
  `tests/modules/workflow/application/services/test_agent_runner.py::test_run_raises` (row `a launcher raising
  LaunchFailed`).
- **Commit.** `<commit>`.
- **Milestone 5.** A recording whose phase failed to launch shows the `LaunchFailed:` prefix in its phase detail.
```

- [ ] **Step 4: Run the gates**

Run: `uv run pytest -q tests/architecture`
Expected: all pass (every reshaped row names real tests; every finding ends with its closing).
Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 5: Commit**

```bash
git add docs/project/engine-test-map/test_dispatch.md docs/project/engine-deviations.md
git commit -m "docs: the runner's rows of the test_dispatch map, and two launch deviations"
```

---

## Self-review against the spec

- **Spec coverage.** §5.1 values: Task 2 (`STDOUT_NAME`, `HarnessNames`, `RunnerSettings`, `PhaseRecord`,
  `AttemptRecord`, `LaunchFailed`, `JournalBusy`, `GateVerdict`, `RESERVED_CONTEXT_KEYS`). §5.2 `timeout_for`,
  `bind_arguments`, `gate_values`: Task 2. §5.3 the evaluator: Task 3 (as `GateEvaluationService.evaluate`, call 2).
  §5.4 port and fake, §5.5 adapter: Task 5. §5.6 `ListHarnesses`, `BuildCommand`: Task 1 (field order, call 3). §5.7
  `PhaseJournal`: Task 6. §5.8 `make_folder`, `open_attempt`: Task 4. §5.9 the runner: Task 6 (as
  `AgentRunnerService`, call 1, with `gates` injected). §5.10 deviations: Task 7 Step 3. §7.1-7.8 tests: Tasks 1-6.
  §8.1 map: Task 7 Steps 1-2. §8.2 no seam file: nothing written. §10 gates: every task's last steps.
- **Placeholder scan.** The only filled-in-at-run-time value is the deviations' `<commit>`, taken from a stated
  `git log` command, since the hash cannot exist before Task 5 is committed.
- **Type consistency.** `open_attempt -> tuple[int, Path]` (Task 4) is what `_attempt` unpacks; `FakeAgentLauncher(files,
  results, ends, names)` (Task 5) is what `a_rig` builds; `GateEvaluationService.evaluate(phase, values, warnings)`
  (Task 3) is what `_judge` calls; `BuildCommand(harness, model, prompt_path, result_path, cwd)` (Task 1) is what the
  adapter and its test build; `PhaseStatus` (Task 2) types `_record_phase`.
- **Review Focus.** Each of its five lines names the test that pins it, in Tasks 1, 3, 4, 5 and 6.
- **Dry run.** The planner applied every code block of Tasks 1-7 to a scratch worktree of this branch's head: `uv run
  pytest -q` passed (8037 tests, the map meta-tests included after Task 7), `uv run xarch check --strict` reported no
  violation and no `weak` finding, and `uv run ruff check` asked only for import order in the two `harness` files Task 1
  edits (fixed by `uv run ruff check --fix`).
<!-- task-pipeline: validated -->
