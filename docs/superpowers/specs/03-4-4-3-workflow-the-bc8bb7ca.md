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
