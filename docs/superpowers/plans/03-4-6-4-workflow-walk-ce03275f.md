# 03.4.6.4 workflow: walk, evaluating gates and running one step — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am`'s `run_one_step` and the subtask status writes (`_record_subtask_status`, `_escalate`, `_stop`)
into `workflow` as `StepRunnerService`, recording through a new `StepJournal` port whose adapter `RunstoreJournal`
talks to `runstore`, which gains its first write use cases, `RecordPhase` and `RecordSubtask`.

**Architecture:** `runstore` gains a contract pair (`RecordPhase`, `RecordSubtask` → `Recorded | RecordRefused`), the
published values they carry (`PhaseEntry`, `SubtaskEntry`), a port `RunJournal`, a service `JournalService`, two
controller methods and two adapters (`StoreRunJournal` over `DbRunStore`, `ClosedRunJournal` for the command-line app,
which holds no run). `workflow` gains pure values (`domain/step_run.py`), a pure rule (`with_engine_value`), the port
`StepJournal`, the service `StepRunnerService` (one deterministic step: bind, attempt folder, call, gates, `when`,
record) and the adapter `RunstoreJournal` over `runstore`'s controller. Nothing calls `StepRunnerService` outside tests
yet.

**Tech Stack:** Python 3.13, stdlib `dataclasses`/`inspect`/`typing`, pydantic (`runs`' `PhaseRun`/`SubtaskRun`),
pytest with `unittest.mock`, ruff, `xarch`.

**Spec:** `docs/superpowers/specs/03-4-6-4-workflow-walk-ce03275f.md` (prepended in full below, in "The spec").
Executors read both; where this plan and the spec differ, "Where this plan departs from the spec" says why.

<details>
<summary>The spec (verbatim)</summary>

# 03.4.6.4 workflow: walk, evaluating gates and running one step

Card `ce03275f`, story S6 (the runtime) of phase 03 milestone 4. The fourth of the story's eight cards; it follows
`c4d3cf88` (03.4.6.3, walk: the subtask context and binding arguments) and precedes 03.4.6.5 (checkpoint hooks).

Parent designs, read first:

- `docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md` (the **milestone design**). Sections 3
  to 7 bind this card. In particular: §2, l. 35 (`runtime/... walk ...` is brought over); §3, l. 55-56 (evaluating
  gates is a pure rule or `application/`); §3, l. 57-58 (what touches the world goes behind a port with an adapter);
  §3, l. 66 (a sequence over ports is an `application/services/` service); §3, l. 69-73 (below `pygents`: "binding
  arguments, evaluating gates, running one step, recording a phase" is `application/`); §3, l. 74-75 (a port lands in
  the card whose code first uses it); §3, l. 76-78 and §8, l. 154-155 (the workflow controller's "walk a subtask" use
  case lands with the last S6 card, not this one); §5, l. 100-101 (`workflow` reaches another module only through a
  port with an adapter over that module's controller); §6, l. 118-124 (fake harness, no wall clock, a defect is fixed
  and recorded); §7, l. 126-136 (how tests come over; one map per `am` test file; findings end with their closing).
- `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (the **phase design**): §5 (the engine speaks as
  `unlit`: `UNLIT_RUN_ID`, `UNLIT_CARD_ID`), §6 (module parts; `runstore` owns the run database and is reached through
  its contract), §7 (tests and maps).
- `docs/superpowers/specs/03-4-6-3-workflow-walk-c4d3cf88.md` (the previous card: §3, l. 58-61 hands this card the
  names listed in §1 below; §7.1 wrote the `left` rows this card replaces).
- `CLAUDE.md`, `AGENTS.md`, `docs/project/testing.md`, `docs/project/engine-test-map/README.md` (the map format),
  `docs/project/engine-test-map/test_walk.md`, `docs/project/engine-deviations.md` (the section style).

The `am` source is the pinned checkout `/home/mtts/Code/agent-manager-pin` (commit `74cc2a0`):
`src/agent_manager/runtime/walk.py` l. 221-282 and 396-612, and `tests/runtime/test_walk.py` l. 58-182, 354-387,
419-646. Read them; never edit them, never import them.

## 1. What this card delivers

`evaluate_gates` (`walk.py` l. 333-395) is already `GateEvaluationService.evaluate`
(`unlit/modules/workflow/application/services/gate_evaluation.py`) and is reused unchanged. What this card brings:

1. **Running one deterministic step**, judged and recorded: `am`'s `run_one_step` with `_label`, `_skip_target`,
   `LOG_DIR_PARAMETER`/`_with_log_dir`, `RUN_ID_PARAMETER`/`_with_run_id`, `_render_error`, `_record_phase`,
   `_Outcome`, `_GateFailed` (§4.3-§4.6), as `StepRunnerService.run`.
2. **The subtask's status writes**: `am`'s `_record_subtask_status`, `_escalate`, `_stop` (§4.7), as
   `StepRunnerService.record_status`, `.escalate`, `.stop`.
3. **The recording port** `StepJournal` (§4.2) and its adapter `RunstoreJournal` over `runstore`'s controller (§5.2).
4. **`runstore`'s smallest missing use case: recording.** `runstore`'s contract is read-only today; it gains two
   commands, `RecordPhase` and `RecordSubtask`, with their results, a port, a service, two adapters, two controller
   methods and the bootstrap wiring (§5.1). **This addition is reported in the card's final report** (the card asks).
5. The `test_walk.md` rows of `run_one_step` (17) replaced, the "Where each name went" row of the second half replaced,
   Finding 1 closed (§8), and one deviation section (§7).

`_utcnow` and `Clock` are not carried: the clock is `unlit.kernel.time.Clock`, injected. `AgentPhaseRunner` is not
carried: it is a type alias for the agent runner's call, which is `AgentRunnerService.run` already; the engine-entry
card (03.4.6.7) names whatever it hands the compiled tools.

## 2. Out of scope

- **The engine** that calls `run`, `escalate`, `stop` and `record_status` (`am`'s `engine.py:319`, `:331`, `:352`,
  `:371`; cards 03.4.6.7 and 03.4.6.8), the bridge's `call_step` that calls `run_one_step` in `am` (the bridge is
  built; wiring it to this service is 03.4.6.6/03.4.6.7's), checkpoint hooks (03.4.6.5), compile (03.4.6.6). After this
  card `StepRunnerService` has no caller outside tests.
- **The workflow controller and contract.** No use case is added to `unlit/modules/workflow/application/controller.py`
  or `workflow/contract/`: the "walk a subtask" use case lands with the last S6 card (milestone design §8, l. 154-155).
- **Recording an attempt through `runstore`.** The agent runner's `PhaseJournal.record_attempt` still has no adapter;
  `runstore` gains no `RecordAttempt` here. The card that first composes `AgentRunnerService` with the real journal
  (03.4.6.7) adds `RecordAttempt` and extends `RunstoreJournal` to satisfy `PhaseJournal` too. `PhaseJournal` is not
  edited.
- **Opening a run's live store.** No code here opens a `DbRunStore`, takes a lease or binds a token; the process that
  runs a run (milestone 5, `unlit run`) composes `StoreRunJournal` over its own leased store (§5.1). Until then the
  command-line app records nothing: its journal refuses (§5.1, `ClosedRunJournal`).
- **No step seam replay**: `tests/scenario/recordings/seams/steps.json` has no `walk` call (stated in `test_walk.md`'s
  header), so there is no `steps_seam_*.md`.
- **`am`'s `tests/test_engine.py`** tests of `run_one_step`, `_escalate`, `_stop` are mapped by the card that writes
  `test_engine.md`; the tests of §6 are written so that card can name them.
- Nothing under `tests/scenario/` is touched; `docs/project/engine-test-map/README.md` is not edited (story S7 owns
  milestone 4's section).

## 3. Placement (checked with `uv run xarch where`, re-run before creating each file)

| File | Part | Test (tier) |
|---|---|---|
| `unlit/modules/workflow/domain/step_run.py` (new: `LOG_DIR_PARAMETER`, `RUN_ID_PARAMETER`, `RunPlace`, `StepSettings`, `StepOutcome`) | `domain/` | `tests/modules/workflow/domain/test_step_run.py` (unit) |
| `unlit/modules/workflow/application/logic/engine_arguments.py` (new: `with_engine_value`) | `application/logic/` | `tests/modules/workflow/application/logic/test_engine_arguments.py` (unit) |
| `unlit/modules/workflow/application/ports/step_journal.py` (new: `StepJournal`) | `application/ports/` | none of its own (a Protocol) |
| `unlit/modules/workflow/application/services/step_runner.py` (new: `StepRunnerService`) | `application/services/` | `tests/modules/workflow/application/services/test_step_runner.py` (integration) |
| `unlit/modules/workflow/adapters/runstore_journal.py` (new: `RunstoreJournal`) | `adapters/` | `tests/modules/workflow/adapters/test_runstore_journal.py` (unit) |
| `unlit/modules/runstore/contract/commands.py`, `results.py`, `__init__.py` (edit) | `contract/` | through the controller tests |
| `unlit/modules/runstore/domain/run_records.py` (new: `PhaseEntry`, `SubtaskEntry`) | `domain/` | `tests/modules/runstore/domain/test_run_records.py` (unit) only if the gate asks for one |
| `unlit/modules/runstore/domain/errors.py` (edit: `NoRunOpenError`) | `domain/` | through the controller tests |
| `unlit/modules/runstore/application/ports/run_journal.py` (new: `RunJournal`) | `application/ports/` | none of its own |
| `unlit/modules/runstore/application/services/journal_service.py` (new: `JournalService`) | `application/services/` | through the controller tests, as every other `runstore` service |
| `unlit/modules/runstore/application/controller.py` (edit) | controller | `tests/modules/runstore/application/test_record_phase.py`, `test_record_subtask.py` (integration) |
| `unlit/modules/runstore/adapters/store_run_journal.py` (new: `StoreRunJournal`) | `adapters/` | `tests/modules/runstore/adapters/test_store_run_journal.py` (unit) |
| `unlit/modules/runstore/adapters/closed_run_journal.py` (new: `ClosedRunJournal`) | `adapters/` | `tests/modules/runstore/adapters/test_closed_run_journal.py` (unit) |
| `unlit/bootstrap/app.py` (edit: `_runstore` passes `journal=JournalService(ClosedRunJournal())`) | bootstrap | the existing app tests stay green |
| `tests/modules/runstore/application/helpers.py` (edit: `controller(..., journal=None)` builds `JournalService(journal or Mock(spec=RunJournal))`) | test helper | — |

The names are fixed by this spec; if `xarch check --strict` refuses a placement or reports a weak finding (a method
that only forwards, a file no test reaches), follow its `fix:` line; if the fix would loosen a rule, stop and say so.

## 4. Behaviour: `workflow`

### 4.1 `domain/step_run.py`

- `LOG_DIR_PARAMETER = "log_dir"`: the parameter a step declares to be handed its attempt folder.
- `RUN_ID_PARAMETER = "run_id"`: the parameter a step declares to be handed the run's id.
- `RunPlace(run_id: str, folder: Path)`, frozen dataclass: the run a step runs in and the run's folder. An empty
  `run_id` raises `ValueError` at construction (so "no run" is only ever `None`, never `""`).
- `StepSettings(story_id: str, subtask: SubtaskFacts, run: RunPlace | None)`, frozen dataclass: what a step runner is
  bound to. `run` is `None` when the walk has no run (a step then gets neither a folder nor a run id).
- `StepOutcome`, frozen dataclass: `ok: bool`, `result: Any = None`, `detail: str | None = None`,
  `warnings: list[str] = field(default_factory=list)`, `skip_to: str | None = None`. Docstring: one deterministic
  phase's verdict, already recorded; `result` and `skip_to` are set only when `ok`; `detail` only when not `ok`;
  `warnings` are the gate warnings of this run of the phase, kept on failure too.

### 4.2 `StepJournal` (`application/ports/step_journal.py`)

```python
class StepJournal(Protocol):
    def record_phase(self, story_id: str, card_id: str, phase: PhaseRecord) -> None: ...
    def record_subtask(self, story_id: str, subtask: SubtaskFacts, status: SubtaskStatus) -> None: ...
```

Docstrings (contract only): `record_phase` replaces the earlier record of the phase of that name of the card;
`record_subtask` records the subtask (its card id, branch, base branch and worktree, as `subtask` gives them) with
`status`, replacing its earlier record. Both raise `JournalBusy` when the journal gave up after its own retries (the
write did not happen); any other error propagates. `SubtaskStatus` is the existing
`Literal["done", "escalated", "stopped"]` of `domain/subtask_summary.py`.

A new port rather than a widened `PhaseJournal`: the step runner never records attempts, and `PhaseJournal`'s only
adapter-to-be needs `RecordAttempt`, which is out of scope (§2). One adapter (`RunstoreJournal`) implements this port
now and `PhaseJournal` later.

### 4.3 `with_engine_value` (`application/logic/engine_arguments.py`)

```python
def with_engine_value(fn: Callable[..., Any], kwargs: Mapping[str, Any], name: str, value: object | None) -> dict[str, Any]
```

When `inspect.signature(fn).parameters` has no `name`: returns `dict(kwargs)` unchanged. Otherwise returns a new dict
of `kwargs` without the key `name`, plus `name: value` when `value is not None`. It never calls `fn` and never changes
`kwargs`. (This is `am`'s `_with_log_dir`/`_with_run_id` rule with the value computed by the caller: the engine's
value wins over the binding table and the document's `args`; no value leaves the step's own default.)

### 4.4 `StepRunnerService` (`application/services/step_runner.py`)

```python
class StepRunnerService:
    def __init__(self, *, journal: StepJournal, attempts: AttemptService, gates: GateEvaluationService,
                 clock: Clock, settings: StepSettings) -> None: ...
    def run(self, phase: Step, table: Mapping[str, Any]) -> StepOutcome: ...
    def record_status(self, status: SubtaskStatus) -> None: ...
    def escalate(self, summary: SubtaskSummary, phase_name: str, detail: str | None) -> SubtaskSummary: ...
    def stop(self, summary: SubtaskSummary, phase_name: str) -> SubtaskSummary: ...
```

`Clock` is `unlit.kernel.time.Clock` (`now()`); `AttemptService` and `GateEvaluationService` are the existing
services. A callable is named ("its label") by its `__name__`, or its `repr` when it has none.

### 4.5 `run(phase, table)`: the sequence and its outcomes

Every phase record is `PhaseRecord(phase.name, "deterministic", status, started_at, ended_at, detail)` for
`settings.story_id` and `settings.subtask.card_id`.

1. `started_at = clock.now()`; record `started` (`ended_at None`, `detail None`). An error from this write propagates
   and nothing else happens (the step is not called).
2. Inside one guarded block, `warnings` a new empty list:
   1. `kwargs = bind_arguments(phase.run, table, phase.args, phase=phase.name, function=<label of phase.run>)`.
   2. **`log_dir`**: when `phase.run`'s signature names `log_dir` and `settings.run` is not `None`, the folder is
      `attempts.open_attempt(settings.run.folder / settings.subtask.card_id, phase.name)[1]` (a new
      `<phase>.<n>`, `n` one past the folders that exist in a row from 1, made with its parents); otherwise no folder is
      made. `kwargs = with_engine_value(phase.run, kwargs, "log_dir", folder_or_None)`. A step that does not declare
      `log_dir` never causes a folder to be made, with or without a run.
   3. **`run_id`**: `kwargs = with_engine_value(phase.run, kwargs, "run_id", settings.run.run_id if settings.run else None)`.
   4. `result = phase.run(**kwargs)`.
   5. A `result` that is not a `Mapping` raises `EngineError(f"returned {type(result).__name__}, but a deterministic
      phase must return a mapping: a gate or a later `when` would read anything else as closed and the run would
      branch wrongly", phase=phase.name, function=<label>)` (backticks literal, as `am` `walk.py:502-507`).
   6. `verdict = gates.evaluate(phase, gate_values(table, phase.name, result), warnings)`.
      - `fail`: the outcome is a **gate failure** with `detail = verdict.detail["message"]`.
      - `broken`: `verdict.detail["error"]` is treated exactly as if the step had raised it (step 2's catch-all below).
   7. `skip_to`: `None` unless both `phase.when` and `phase.skip_to` are set; then `phase.when` is bound with
      `bind_arguments(phase.when, gate_values(table, phase.name, result), phase=phase.name, function=<label of
      phase.when>)` and called; a truthy return gives `phase.skip_to`, a falsy one `None`.
3. Outcomes:
   - **Success**: record `done` (`ended_at = clock.now()`, `detail None`); return `StepOutcome(ok=True, result=result,
     warnings=warnings, skip_to=skip_to)`.
   - **Gate failure** (step 6 `fail`): record `failed` with `ended_at = clock.now()` and the message; return
     `StepOutcome(ok=False, detail=message, warnings=warnings)`.
   - **`JournalBusy` raised anywhere inside step 2** (by the step, a gate, the predicate): re-raised unchanged; nothing
     more is recorded (the phase stays `started`).
   - **Any other `Exception` inside step 2** (a binding `EngineError`, the non-mapping `EngineError`, an
     `EngineError` from `open_attempt`, the step's own error, a broken gate's error, the predicate's error):
     `detail = f"{type(error).__name__}: {error}"`; record `failed` with `ended_at = clock.now()` and `detail`; return
     `StepOutcome(ok=False, detail=detail, warnings=warnings)` (warnings gathered before the error kept).
   - **A `BaseException` that is not an `Exception`** (a stop signal, `KeyboardInterrupt`): propagates unchanged;
     nothing more is recorded.
   - An error from the `done` or `failed` write propagates unchanged.
4. The clock is read exactly twice for a phase that ends (`started_at`, `ended_at`) and once for one that propagates
   out of step 2.

Docstring (contract only): the above, without `am`, spec ids or history. `best_effort` is the caller's: `run` returns
the verdict, not the walk's reaction to it.

### 4.6 What is kept from `am` exactly

- Detail strings: a broken gate records `"<Type>: <text>"` of the gate's own error (`"ValueError: gate blew up"`,
  `"KeyError: 'gone'"`), and a non-mapping gate records
  `"EngineError: phase 'a', function 'chatty': gate returned int; a gate returns None to pass or a mapping verdict to
  fail, and anything else would be read as a pass by accident"`, byte for byte.
- The engine's `log_dir` and `run_id` win over the document's `args` and the binding table; with no run the key is
  dropped and the step's default applies, even when `args` or the table set it.
- `verify`'s environment overlay is `UNLIT_RUN_ID`/`UNLIT_CARD_ID` (the engine speaks `unlit`; this is
  `VerifyService`'s existing behaviour, not new here).

### 4.7 `record_status`, `escalate`, `stop`

- `record_status(status)`: `journal.record_subtask(settings.story_id, settings.subtask, status)`; its errors
  propagate.
- `escalate(summary, phase_name, detail)`: sets `summary.status = "escalated"`, `summary.failed_phase = phase_name`,
  `summary.detail = detail`, then records the subtask `escalated`; returns the same `summary` object. Results,
  warnings and skips already on it are untouched. A journal error propagates after the summary was changed.
- `stop(summary, phase_name)`: sets `summary.status = "stopped"`, `summary.before_phase = phase_name`,
  `summary.detail = f"stopped before {phase_name}"`; `failed_phase` is left as it was (`stopped` is not `failed`);
  records the subtask `stopped`; returns the same object. A journal error propagates after the change.

## 5. Behaviour: the recording path through `runstore`

### 5.1 `runstore` gains recording

**Contract** (`runstore/contract/commands.py`, `results.py`, re-exported from `contract/__init__.py`):

```python
@dataclass(frozen=True)
class RecordPhase:
    story_id: str; card_id: str; name: str; kind: str; status: str
    started_at: datetime | None; ended_at: datetime | None; detail: str | None

@dataclass(frozen=True)
class RecordSubtask:
    story_id: str; card_id: str; branch: str; base_branch: str; status: str; worktree_path: Path | None

@dataclass(frozen=True)
class Recorded: ...                    # no fields

@dataclass(frozen=True)
class RecordRefused:
    kind: str; message: str

RecordPhaseResult = Recorded | RecordRefused
RecordSubtaskResult = Recorded | RecordRefused
```

Docstrings: `RecordPhase` records one phase of `card_id` in `story_id` of the run this process holds, replacing the
phase of that name (`kind` is `agent` or `deterministic`; `status` a run status: `pending`, `started`, `done`,
`failed`, `escalated`, `stopped`, `canceled`); `RecordSubtask` records one subtask likewise, without its phases;
`Recorded`: the write happened; `RecordRefused`: it did not, `kind` the refusing error's class name, `message` its text.

**Domain**: `runstore/domain/run_records.py`: frozen dataclasses `PhaseEntry(name, kind, status, started_at,
ended_at, detail)` and `SubtaskEntry(card_id, branch, base_branch, status, worktree_path)`, the same fields and types
as the commands minus `story_id`/`card_id` routing. `runstore/domain/errors.py` gains
`NoRunOpenError(RuntimeError)`: "this process holds no run to record into"; its text is exactly
`"this process holds no run to record into: a run's records are written by the process that runs it"`.

**Port**: `RunJournal` (`runstore/application/ports/run_journal.py`): `record_phase(story_id, card_id, entry:
PhaseEntry) -> None`, `record_subtask(story_id, entry: SubtaskEntry) -> None`; each raises `StoreBusyError` when the
store gave up after its retries, `NoRunOpenError` when there is no run to record into; anything else propagates.

**Service**: `JournalService(journal: RunJournal)` with `record_phase(cmd: RecordPhase) -> None` and
`record_subtask(cmd: RecordSubtask) -> None`, each building the entry from the command and writing it.

**Controller**: `RunstoreController.__init__` gains the keyword `journal: JournalService`;
`record_phase(cmd) -> RecordPhaseResult` and `record_subtask(cmd) -> RecordSubtaskResult` return `Recorded()` after the
write, `RecordRefused(kind, message)` for `StoreBusyError` and `NoRunOpenError`; any other exception propagates (as
`open_run_folder` does; `LeaseLostError` is a `BaseException` and passes through untouched). The two errors are
caught explicitly, not through `_REFUSED` (which also holds `ValueError` and would turn a bad value into a refusal).

**Adapters**:
- `StoreRunJournal(store: DbRunStore)`: `record_phase` calls `store.record_phase(story_id, card_id,
  PhaseRun(name=..., kind=..., status=..., started_at=..., ended_at=..., detail=...))` and `record_subtask` calls
  `store.record_subtask(story_id, SubtaskRun(card_id=..., branch=..., base_branch=..., status=...,
  worktree_path=...))` (`PhaseRun`, `SubtaskRun` from `unlit.modules.runs.contract`); the returned journal line is
  dropped; the store's errors (`StoreBusyError`, `LeaseLostError`, pydantic's `ValidationError` for a value the record
  refuses) propagate unchanged. Composed by milestone 5's run process over its leased store; nothing composes it yet.
- `ClosedRunJournal()`: both methods raise `NoRunOpenError()`. `bootstrap/app.py`'s `_runstore` builds the controller
  with `journal=JournalService(ClosedRunJournal())`: the command-line app holds no run.

### 5.2 `RunstoreJournal` (`workflow/adapters/runstore_journal.py`)

`RunstoreJournal(runstore: _Runstore)`, `_Runstore` a private Protocol with `record_phase(cmd: RecordPhase) ->
RecordPhaseResult` and `record_subtask(cmd: RecordSubtask) -> RecordSubtaskResult` (the pattern of
`adapters/board_module_board.py`; it imports `unlit.modules.runstore.contract` only).

- `record_phase(story_id, card_id, phase: PhaseRecord)` sends `RecordPhase(story_id, card_id, phase.name, phase.kind,
  phase.status, phase.started_at, phase.ended_at, phase.detail)`.
- `record_subtask(story_id, subtask, status)` sends `RecordSubtask(story_id, subtask.card_id, subtask.branch,
  subtask.base_branch, status, subtask.worktree_path)`.
- `Recorded` returns `None`. `RecordRefused("StoreBusyError", m)` raises `JournalBusy(m)`. Any other `RecordRefused(k,
  m)` raises `EngineError(f"the run journal refused the write: {k}: {m}")` (no phase, function or parameter).

## 6. Tests

Names are suggestions; the meaning is fixed. No test asserts on the wall clock, sleeps, reaches a private name,
skips or `xfail`s. Shared data from `am` `test_walk.py:65-68`: `RUN_ID = "run-2026-09-30-01"`, `STORY_ID =
"223f9973"`, `CARD_ID = "4957ac74"`, `FIXED = datetime(2026, 9, 30, tzinfo=UTC)`; a frozen dataclass `Subtask`
satisfying `SubtaskFacts` with `card_id=CARD_ID`, `branch=f"m13/task-add-gateverdict-and-the-{CARD_ID}"`,
`base_branch="m13/story-base"`, `worktree_path=Path("/w")`; `RUN_FOLDER = Path("/d/unlit/runs") / RUN_ID`;
`attempt(n, phase="verify") = RUN_FOLDER / CARD_ID / f"{phase}.{n}"`.

### 6.1 `tests/modules/workflow/application/services/test_step_runner.py` (integration tier: a service driven through its ports)

Built with `journal = Mock(spec=StepJournal)` (fire-only port: a mock with a spec, as `test_agent_runner.py` does),
`AttemptService(FakeDispatchFiles())`, `GateEvaluationService()`, `FakeClock(FIXED)`, and
`StepSettings(STORY_ID, Subtask(...), RunPlace(RUN_ID, RUN_FOLDER))` unless a test says `run=None`. A helper
`phase_rows(journal)` returns `[(record.name, record.status, record.detail) for each record_phase call]` and asserts
every call's `story_id, card_id` are `STORY_ID, CARD_ID`.

Proving `am` rows (§8 names each):

- `test_a_raising_gate_is_recorded_failed_with_its_error_text` (107): gates `(exploding, later)`; `ok False`,
  `detail "ValueError: gate blew up"`, `later` never called, rows `[("verify","started",None), ("verify","failed",
  "ValueError: gate blew up")]`.
- `test_a_busy_journal_error_from_the_step_propagates` (128): the step raises a `JournalBusy` object; `pytest.raises`
  catches that same object; rows `[("verify","started",None)]`.
- `test_a_non_mapping_gate_is_recorded_failed_as_an_engine_error` (141): the §4.6 string, byte for byte, as `detail`
  and as the last row's detail.
- `test_earlier_warnings_stay_when_a_later_gate_breaks` (159): gates warn `one`, warn `two`, raise `OSError("disk went
  away")`; `detail "OSError: disk went away"`, `warnings` the two messages in order.
- `test_a_fail_verdict_is_recorded_with_its_message` (354): a gate returning `{"k": "v"}` named `g`; `detail ==
  "phase 'a' gate 'g' failed: k=v"`, last row `("a","failed", that)`. (`am` patched `evaluate_gates`; here the real
  evaluator is driven by a real gate: no private name is reached.)
- `test_a_broken_verdict_goes_through_the_catch_all` (371): a gate raising `KeyError("gone")`; `detail "KeyError:
  'gone'"`, last row the same.
- `test_a_declaring_step_gets_a_fresh_attempt_folder_each_call` (436): a step `logging_step(log_dir=None)` run twice;
  it saw `[attempt(1), attempt(2)]`; both are folders of the fake files.
- `test_no_attempt_folder_is_made_for_a_step_that_does_not_declare_log_dir` (449): no `make_folder` call in the fake's
  `calls`; also with `run=None`.
- `test_the_engines_log_dir_wins_over_args_and_the_table` (458): `args={"log_dir": "/elsewhere"}`, table
  `{"log_dir": "/from-the-table"}`; the step saw `[attempt(1)]`.
- `test_an_earlier_attempt_folder_is_never_reused` (467): the fake starts with `attempt(1)` and a file in it; the step
  sees `attempt(2)`; the file is unchanged and no write touched it.
- `test_with_no_run_the_step_keeps_its_log_dir_default` (489): `run=None`, `args={"log_dir": "/elsewhere"}`; `ok
  True`, the step saw `[None]`, rows recorded as usual.
- `test_a_red_verify_leaves_its_logs_in_the_attempt_folder` (506): the step is `VerifyService(runner,
  logs).run_suite` with `FakeCommandRunner([(["boom"], CommandResult(exit 1, stdout "7 passed\n", stderr "E
  boom\n"))], directories=["/wt"])` and `FakeSuiteLogs(folders=[attempt(1)])`, gate
  `verification_passed_gate`, table `{"commands": ["boom"], "worktree": "/wt"}`; `ok False`, last row status
  `failed`, and `logs.files[attempt(1) / "stdout.log"] == "==> boom (exit 1)\n7 passed\n"`,
  `[... "stderr.log"] == "==> boom (exit 1)\nE boom\n"` (the exact section format is `log_section`'s; take the
  expected strings from it if the label differs). Reshaped: `am` ran a real interpreter under the `git` mark; the real
  process run is `VerifyService`'s and the runner adapter's own tests'; this proves the wiring (the attempt folder
  reaches the step and the logs land there).
- `test_a_declaring_step_gets_the_runs_id` (548): `run_id_step(run_id=None)` saw `[RUN_ID]`.
- `test_the_engines_run_id_wins_over_args_and_the_table` (558): `args={"run_id": "other"}`, table `{"run_id":
  "from-the-table"}`; saw `[RUN_ID]`.
- `test_with_no_run_the_step_keeps_its_run_id_default` (570): `run=None`, the same args and table; saw `[None]`.
- `test_a_step_that_does_not_declare_run_id_is_called_without_it` (587): `step(**kwargs)` with table `{"run_id":
  "from-the-table"}` saw `{}`; `plain(card)` with table `{"run_id": "x", "card": CARD_ID}` saw `{"card": CARD_ID}`.
- `test_the_verify_step_hands_its_runner_the_run_and_card_ids` (608): `VerifyService(FakeCommandRunner([(["uv"],
  CommandResult(exit 0, "ok\n", ""))], directories=[wt]), FakeSuiteLogs([attempt(1)]))`, table `{"commands": ["uv run
  pytest"], "worktree": wt, "card": CARD_ID}`; `ok True`, `set(result) == {"passed", "verified", "detail"}`, runner
  calls `[(["uv","run","pytest"], wt, {"UNLIT_RUN_ID": RUN_ID, "UNLIT_CARD_ID": CARD_ID})]`.

Added:

- `test_a_clean_step_is_recorded_started_then_done` : rows, `PhaseRecord.kind == "deterministic"`, `started_at ==
  FIXED`, `ended_at == FIXED + 5 s` where the step calls `clock.advance(5)`; outcome `ok`, `result` the step's
  mapping, `warnings []`, `skip_to None`, `clock.reads == 2`.
- `test_a_warning_gate_passes_with_its_warning` : `ok True`, `warnings` the one message, last row `done`.
- `test_a_step_returning_a_non_mapping_fails_with_the_engine_error` : a step returning `[]`; `detail ==
  "EngineError: phase 'verify', function 'step': returned list, but a deterministic phase must return a mapping: a gate
  or a later `when` would read anything else as closed and the run would branch wrongly"`.
- `test_an_unbindable_step_fails_before_it_is_called` : a step needing `missing`; `ok False`, `detail` starts
  `"EngineError: phase 'verify', function "`, the step not called, no folder made.
- `test_skip_to` (table): `when` true with `skip_to "c"` → `"c"`; `when` false → `None`; `when` set, `skip_to None` →
  `None` and `when` not called; `skip_to` set, `when None` → `None`; `when(result)` binds the step's result.
- `test_a_raising_predicate_is_recorded_failed` : `when` raises `RuntimeError("x")`; `detail "RuntimeError: x"`.
- `test_an_attempt_folder_that_cannot_be_made_fails_the_phase` : the fake holds a file at `attempt(1)`;
  `detail` starts `"EngineError: phase 'verify': cannot make the attempt folder "`, the step not called (§7).
- `test_a_base_exception_from_the_step_propagates_unrecorded` : a `BaseException` subclass; rows only `started`.
- `test_a_busy_started_write_stops_before_the_step` : `journal.record_phase.side_effect = JournalBusy("b")`; raises,
  the step not called.
- `test_a_failing_done_write_propagates` : `side_effect = [None, JournalBusy("b")]`; raises.
- `test_escalate_marks_the_summary_and_records_the_subtask` : a summary with `results {"a": 1}`, `warnings ["w"]`;
  the same object back with `status "escalated"`, `failed_phase "verify"`, `detail "boom"`, results and warnings kept;
  `journal.record_subtask.call_args_list == [call(STORY_ID, subtask, "escalated")]`.
- `test_stop_marks_the_summary_and_leaves_failed_phase_alone` : `status "stopped"`, `before_phase "integrate"`,
  `detail "stopped before integrate"`, `failed_phase None`; recorded `stopped`.
- `test_record_status_records_the_subtask` : `record_status("done")` → one `record_subtask(STORY_ID, subtask,
  "done")` call.
- `test_a_busy_subtask_write_propagates_after_the_summary_changed` : `record_subtask` raises `JournalBusy`; raises,
  and the summary already reads `escalated`.

### 6.2 `tests/modules/workflow/application/logic/test_engine_arguments.py` (unit)

`test_with_engine_value` (table): undeclared name → kwargs unchanged (also when kwargs hold the key: the key stays);
declared with a value → replaced; declared with `None` → key removed; declared, key absent, value set → added; the
input mapping is not changed; `fn` is never called (a function that would raise if called).

### 6.3 `tests/modules/workflow/domain/test_step_run.py` (unit)

`RunPlace("", p)` raises `ValueError`; `StepOutcome(ok=True)` defaults (`None`, `None`, `[]`, `None`) and each
instance has its own `warnings` list; the two constants' values.

### 6.4 `tests/modules/workflow/adapters/test_runstore_journal.py` (unit)

A local fake runstore (dataclass recording commands, answering a scripted result), as
`test_board_module_board.py` fakes the board: `record_phase` sends the exact `RecordPhase`; `record_subtask` sends
the exact `RecordSubtask` (with `worktree_path None` too); `Recorded` → `None`; `RecordRefused("StoreBusyError", "m")`
→ `JournalBusy` with text `"m"`; `RecordRefused("NoRunOpenError", "n")` → `EngineError` with text `"the run journal
refused the write: NoRunOpenError: n"`; the same three outcomes for `record_subtask`.

### 6.5 `runstore` tests

- `tests/modules/runstore/application/test_record_phase.py`, `test_record_subtask.py` (integration; the
  Given/When/Then table of AGENTS.md, one row per result variant, each with an `id`): `journal =
  Mock(spec=RunJournal)` passed through `helpers.controller(journal=...)`; rows: recorded (the port got the exact
  entry), refused busy (`StoreBusyError(...)` → `RecordRefused("StoreBusyError", str(error))`), refused no run
  (`NoRunOpenError()` → `RecordRefused("NoRunOpenError", <the §5.1 text>)`); plus one test that a `ValueError` from the
  port propagates (not refused).
- `tests/modules/runstore/adapters/test_store_run_journal.py` (unit): with `Mock(spec=DbRunStore)`, the exact
  `PhaseRun`/`SubtaskRun` handed to the store; a `StoreBusyError` side effect propagates as the same object; a
  status the record refuses (`"bogus"`) raises `pydantic.ValidationError` and calls the store not at all.
- `tests/modules/runstore/adapters/test_closed_run_journal.py` (unit): both methods raise `NoRunOpenError` with the
  §5.1 text.
- The existing runstore controller tests and the bootstrap/app tests pass unchanged except for the helper's new
  keyword.

## 7. Deviation (one section in `docs/project/engine-deviations.md`)

**A deterministic step's attempt folder that cannot be made fails with an `EngineError`.**
- `am`: `_with_log_dir` calls `paths.attempt_dir`, whose `OSError` is caught by `run_one_step`'s catch-all and
  recorded as `"<OSError class>: <text>"` (e.g. `"FileExistsError: ..."`).
- `unlit`: the folder is made by `AttemptService.open_attempt` (the agent runner's own), which raises `EngineError`
  naming the phase and the folder from the `OSError`; the phase is recorded `failed` with `"EngineError: phase
  '<p>': cannot make the attempt folder <path>: <class>: <text>"`. Same outcome (`failed`, the step not called), a
  more specific text, one numbering rule for both phase kinds.
- Differs from: `am` `runtime/walk.py:441-446`; no `am` test covers it. Pin:
  `tests/modules/workflow/application/services/test_step_runner.py::test_an_attempt_folder_that_cannot_be_made_fails_the_phase`.
- Commit: the implementing commit's short hash.
- Milestone 5: the replay need expect nothing: no recording holds a step whose attempt folder could not be made.

Not deviations (layout only, recorded in `test_walk.md`'s "Where each name went"): the store becomes the
`StepJournal` port; `am`'s `getattr(store, "run_id", None)` becomes `StepSettings.run`; `_GateFailed`/`_Outcome`
become a branch and the public `StepOutcome`.

## 8. Test map: `docs/project/engine-test-map/test_walk.md`

Add the alias `R` is `tests/modules/workflow/application/services/test_step_runner.py`. Replace the 17 `left` rows
naming card `ce03275f`:

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `…records_a_raising_gate_as_failed_with_the_error_text:107` | moved | `R::test_a_raising_gate_is_recorded_failed_with_its_error_text` | |
| `…lets_a_busy_store_error_from_the_step_propagate:128` | reshaped | `R::test_a_busy_journal_error_from_the_step_propagates` | `StoreBusyError` is the port's `JournalBusy` |
| `…records_a_non_mapping_gate_as_failed_engine_error:141` | moved | `R::test_a_non_mapping_gate_is_recorded_failed_as_an_engine_error` | |
| `…keeps_earlier_warnings_when_a_later_gate_breaks:159` | moved | `R::test_earlier_warnings_stay_when_a_later_gate_breaks` | |
| `…records_a_fail_verdict_with_its_message:354` | reshaped | `R::test_a_fail_verdict_is_recorded_with_its_message` | a real failing gate instead of a patched evaluator |
| `…sends_a_broken_verdict_through_the_catch_all:371` | reshaped | `R::test_a_broken_verdict_goes_through_the_catch_all` | same |
| `…hands_a_declaring_step_a_fresh_attempt_dir_each_call:436` | reshaped | `R::test_a_declaring_step_gets_a_fresh_attempt_folder_each_call` | folders in a fake |
| `…creates_no_attempt_dir_for_a_step_that_does_not_declare_log_dir:449` | reshaped | `R::test_no_attempt_folder_is_made_for_a_step_that_does_not_declare_log_dir` | |
| `…the_engines_log_dir_overrides_document_args_and_the_binding_table:458` | moved | `R::test_the_engines_log_dir_wins_over_args_and_the_table` | |
| `…never_overwrites_an_earlier_attempt_directory:467` | reshaped | `R::test_an_earlier_attempt_folder_is_never_reused` | |
| `…a_store_with_no_run_id_leaves_the_steps_default:489` | reshaped | `R::test_with_no_run_the_step_keeps_its_log_dir_default` | no run is `StepSettings.run = None` |
| `…a_red_verify_through_run_one_step_leaves_its_logs_under_the_run_dir:506` | reshaped | `R::test_a_red_verify_leaves_its_logs_in_the_attempt_folder` | fake runner and logs; the real process is `VerifyService`'s and its adapters' tests' |
| `…hands_a_declaring_step_the_stores_run_id:548` | moved | `R::test_a_declaring_step_gets_the_runs_id` | |
| `…the_engines_run_id_overrides_document_args_and_the_binding_table:558` | moved | `R::test_the_engines_run_id_wins_over_args_and_the_table` | |
| `…a_store_with_no_run_id_leaves_the_steps_run_id_default:570` | reshaped | `R::test_with_no_run_the_step_keeps_its_run_id_default` | |
| `…a_step_that_does_not_declare_run_id_is_called_without_it:587` | moved | `R::test_a_step_that_does_not_declare_run_id_is_called_without_it` | |
| `…the_real_verify_step_hands_its_runner_the_walks_run_and_card_ids:608` | reshaped | `R::test_the_verify_step_hands_its_runner_the_run_and_card_ids` | `UNLIT_RUN_ID`/`UNLIT_CARD_ID` |

(The `am` names are written in full in the file, as the existing rows are; `…` above only shortens this table.
These are all 17 rows whose note is `card ce03275f (03.4.6.4)`; none is left behind.)

Also:
- "Where each name went": replace the last row with rows: `_utcnow`, `Clock` → `unlit.kernel.time.Clock`, injected;
  `AgentPhaseRunner` → not carried (`AgentRunnerService.run` is the call; the engine-entry card names what it hands
  the tools); `_Outcome` → `StepOutcome`, `domain/step_run.py`; `_GateFailed`, `_render_error`, `_label`,
  `_skip_target`, `_record_phase` → inside `StepRunnerService.run`, `application/services/step_runner.py`;
  `LOG_DIR_PARAMETER`, `RUN_ID_PARAMETER` → `domain/step_run.py`; `_with_log_dir`, `_with_run_id` →
  `with_engine_value`, `application/logic/engine_arguments.py`, with the folder from `AttemptService.open_attempt`;
  `run_one_step` → `StepRunnerService.run`; `_record_subtask_status`, `_escalate`, `_stop` →
  `StepRunnerService.record_status`, `.escalate`, `.stop`; the `Store` → the `StepJournal` port with the
  `RunstoreJournal` adapter over `runstore`'s `RecordPhase`/`RecordSubtask`.
- Finding 1 is replaced by: "1. `run_one_step`, its attempt folder and its `log_dir`/`run_id` binding are proved by
  `R`. `StepRunnerService` has no caller yet. Closed by card `e12a99f9` (03.4.6.7)." (the `_CLOSING` regex of `tests/architecture/test_findings_name_their_closing.py` wants the 8-hex id in backticks)
- New Finding 5: "The real recording path (`RunstoreJournal` → `RunstoreController` → `JournalService` →
  `StoreRunJournal` → `DbRunStore`) is proved link by link, not end to end: nothing composes a leased store yet.
  Milestone 5."
- `## Added`: one row per §6.1 "Added" test, per §6.2-§6.4 test (verdict `added`, `am test` `—`). The `runstore`
  tests of §6.5 are not `test_walk.py`'s and are not listed.

## 9. Review focus (inputs the spec implies that are easy to get wrong)

1. A `JournalBusy` raised by the step itself must propagate with nothing more recorded, not be recorded `failed`
   (§4.5; `test_a_busy_journal_error_from_the_step_propagates`).
2. With no run, `log_dir`/`run_id` from `args` or the table must be dropped, not passed through (§4.3;
   the two "with no run" tests).
3. A step that does not declare `log_dir` must cause no folder, and a `run_id` key in the table must not reach a step
   that does not declare it even through `**kwargs` (§4.5; the 449 and 587 tests).
4. `stop` must leave `failed_phase` alone, and `escalate`/`stop` must return the same summary object (§4.7).
5. The controller must refuse only `StoreBusyError` and `NoRunOpenError`; a `ValueError` must propagate, not become a
   refusal (§5.1; the propagation test in §6.5).

## 10. For the planner

Four tasks, each running `uv run xarch where <path>` before creating a file and ending with `timeout 900 uv run pytest
-q`, `uv run ruff check`, `uv run xarch check --strict` green:

1. `runstore` recording (§5.1, §6.5): contract, domain, error, port, service, controller methods, both adapters,
   bootstrap wiring, the helper keyword, the tests.
2. `workflow`'s `StepJournal` port and `RunstoreJournal` adapter (§4.2, §5.2, §6.4). The port lands with its first
   user: if the dead-code guard refuses `StepJournal` before task 3 names it, merge tasks 2 and 3.
3. `domain/step_run.py`, `with_engine_value`, `StepRunnerService` (§4.1, §4.3-§4.7) with §6.1-§6.3.
4. The deviation (§7) and `test_walk.md` (§8); the meta-tests under `tests/architecture/` pass.

Rules for every task: no `#` comments in `unlit/` or `tests/`; docstrings state the contract only (no `am`, no card
ids, no spec ids, no history); no test reaches a private name; nothing under `tests/scenario/` is touched;
`/home/mtts/Code/agent-manager-pin` is read only; no wall-clock assertion and no sleep. If a guard blocks the work,
stop and say so.

## 11. Done when

- `StepRunnerService` behaves as §4 says; `runstore` records through `RecordPhase`/`RecordSubtask` as §5.1 says;
  `RunstoreJournal` as §5.2.
- The tests of §6 exist and pass; no existing test lost an assertion.
- `test_walk.md` has no row left for card `ce03275f`; Finding 1 is replaced and Finding 5 added as §8 says;
  `engine-deviations.md` has the §7 section.
- The final report says that `runstore` gained `RecordPhase` and `RecordSubtask` (contract, controller, service, port,
  `StoreRunJournal`, `ClosedRunJournal`) and that `RecordAttempt` is left to 03.4.6.7.
- `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` are green.

</details>

## Where this plan departs from the spec

Each departure follows a `fix:` line of `xarch check --strict` or a guard, as spec §3 asks; none loosens a rule.

1. **`RecordPhase` and `RecordSubtask` carry a nested value, not flat fields; `PhaseEntry`/`SubtaskEntry` live in
   `runstore/domain/published.py`, not `run_records.py`.** The planner wrote the spec's flat shape into the tree and
   ran `uv run xarch check --strict`; the `no-twins` guard refused it three times:
   `RecordPhase declares the fields of PhaseEntry ... in the same order, and 2 more (story_id, card_id) ... (no-twins)`,
   the same for `RecordPhase` against `workflow`'s `PhaseRecord` (refused even with no `PhaseEntry` at all), and for
   `RecordSubtask` against `SubtaskEntry`. The `fix:` line: "keep one of the two and import it from a part both may
   import". `runstore/contract/` may import only its own `contract/`, `domain/values:*Id` and `domain/published`, so the
   one shared value goes in `domain/published.py` (whose litmus is "a value the module hands out as it is") and the
   commands nest it:
   `RecordPhase(story_id: str, card_id: str, phase: PhaseEntry)`, `RecordSubtask(story_id: str, subtask: SubtaskEntry)`.
   The planner re-ran `xarch check --strict` on that shape: `OK: no violations`. The fields of `PhaseEntry` and
   `SubtaskEntry` are exactly the spec's. `JournalService` hands `cmd.phase`/`cmd.subtask` to the port as they are;
   `RunstoreJournal` builds the entry; `StoreRunJournal` builds `PhaseRun`/`SubtaskRun` from it. Every behaviour of
   spec §5 is unchanged.
2. **Five tasks, not four.** The `dead-code` guard refuses a port no other app file names
   (`xarch profile explain guards.dead-code`); `RunstoreJournal` satisfies `StepJournal` structurally and does not name
   it. So `StepJournal` lands in the same task as `StepRunnerService` (Task 3), as spec §10 item 2 foresees, and
   `RunstoreJournal` gets its own task (Task 4) after it.
3. **Five more tests** than spec §6.1, one per Review Focus line below.

## Global Constraints

- Gates, every task: `timeout 900 uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green.
- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay.
- Docstrings state the contract only: no `am`, no card ids, no spec ids, no history, no comparison.
- No test reaches a private name (a name starting with `_` of another module), skips, `xfail`s, sleeps, or asserts on
  the wall clock; the clock is `tests/fakes/fake_clock.py`'s `FakeClock`.
- Nothing under `tests/scenario/` is touched; `docs/project/engine-test-map/README.md` is not edited.
- `/home/mtts/Code/agent-manager-pin` is read only, never imported.
- Run `uv run xarch where <path>` before creating each file; if `xarch check --strict` refuses something, follow its
  `fix:` line; if the fix would loosen the profile, a guard, a gate or a test, stop and say so.
- Never loosen the profile, a guard, a gate or an existing test.
- When `ruff check` reports only import order (`I001`), run `uv run ruff check --fix` on the file; any other ruff
  finding is fixed by hand.
- Shared test data (spec §6): `RUN_ID = "run-2026-09-30-01"`, `STORY_ID = "223f9973"`, `CARD_ID = "4957ac74"`,
  `FIXED = datetime(2026, 9, 30, tzinfo=UTC)`, subtask `branch=f"m13/task-add-gateverdict-and-the-{CARD_ID}"`,
  `base_branch="m13/story-base"`, `worktree_path=Path("/w")`, `RUN_FOLDER = Path("/d/unlit/runs") / RUN_ID`.
- The exact `NoRunOpenError` text: `"this process holds no run to record into: a run's records are written by the
  process that runs it"`.
- The final report says that `runstore` gained `RecordPhase` and `RecordSubtask` (contract, controller, service, port,
  `StoreRunJournal`, `ClosedRunJournal`) and that `RecordAttempt` is left to 03.4.6.7.

## Review Focus

1. A `JournalBusy` raised by a **gate** or by the **`when` predicate** (not only by the step) must propagate with
   nothing more recorded, not be recorded `failed` — Task 3,
   `test_a_busy_journal_error_from_a_gate_or_the_predicate_propagates`.
2. A step whose `run` has no `__name__` (a `functools.partial`) must be labelled by its `repr` in the recorded error,
   not crash with `AttributeError` — Task 3, `test_a_callable_with_no_name_is_labelled_by_its_repr`.
3. Warnings appended by a gate before a **failing** (`fail`, not `broken`) gate stay on the outcome — Task 3,
   `test_warnings_before_a_failing_gate_stay_on_the_outcome`.
4. A step that declares `log_dir`, walked with no run, must touch the files not at all (no probe, no folder) — Task 3,
   `test_with_no_run_a_declaring_step_touches_no_files`.
5. A failed outcome carries no `result` and no `skip_to`, even when the step returned a mapping and `when`/`skip_to`
   are set — Task 3, `test_a_failed_outcome_carries_no_result_and_no_skip`.

## File structure

| File | Responsibility | Task |
|---|---|---|
| `unlit/modules/runstore/domain/published.py` (new) | `PhaseEntry`, `SubtaskEntry`: what a run's journal writes | 1 |
| `unlit/modules/runstore/domain/errors.py` (edit) | `NoRunOpenError` | 1 |
| `unlit/modules/runstore/contract/commands.py`, `results.py`, `__init__.py` (edit) | `RecordPhase`, `RecordSubtask`, `Recorded`, `RecordRefused`, the two result unions, the entries re-exported | 1 |
| `unlit/modules/runstore/application/ports/run_journal.py` (new) | `RunJournal` port | 1 |
| `unlit/modules/runstore/application/services/journal_service.py` (new) | `JournalService` | 1 |
| `unlit/modules/runstore/application/controller.py` (edit) | `journal=` keyword, `record_phase`, `record_subtask` | 1 |
| `unlit/modules/runstore/adapters/store_run_journal.py` (new) | `StoreRunJournal` over `DbRunStore` | 1 |
| `unlit/modules/runstore/adapters/closed_run_journal.py` (new) | `ClosedRunJournal` | 1 |
| `unlit/bootstrap/app.py` (edit) | `_runstore` passes `journal=JournalService(ClosedRunJournal())` | 1 |
| `tests/modules/runstore/application/helpers.py` (edit) | `controller(..., journal=None)` | 1 |
| `tests/modules/runstore/application/test_record_phase.py`, `test_record_subtask.py` (new) | controller tests | 1 |
| `tests/modules/runstore/adapters/test_store_run_journal.py`, `test_closed_run_journal.py` (new) | adapter tests | 1 |
| `unlit/modules/workflow/domain/step_run.py` (new) | `LOG_DIR_PARAMETER`, `RUN_ID_PARAMETER`, `RunPlace`, `StepSettings`, `StepOutcome` | 2 |
| `unlit/modules/workflow/application/logic/engine_arguments.py` (new) | `with_engine_value` | 2 |
| `tests/modules/workflow/domain/test_step_run.py`, `tests/modules/workflow/application/logic/test_engine_arguments.py` (new) | unit tests | 2 |
| `unlit/modules/workflow/application/ports/step_journal.py` (new) | `StepJournal` port | 3 |
| `unlit/modules/workflow/application/services/step_runner.py` (new) | `StepRunnerService` | 3 |
| `tests/modules/workflow/application/services/test_step_runner.py` (new) | integration tests | 3 |
| `unlit/modules/workflow/adapters/runstore_journal.py` (new) | `RunstoreJournal` | 4 |
| `tests/modules/workflow/adapters/test_runstore_journal.py` (new) | unit tests | 4 |
| `docs/project/engine-deviations.md`, `docs/project/engine-test-map/test_walk.md` (edit) | the deviation, the map | 5 |

---

### Task 1: `runstore` records a phase and a subtask

**Files:**
- Create: `unlit/modules/runstore/domain/published.py`
- Modify: `unlit/modules/runstore/domain/errors.py` (append `NoRunOpenError` at the end)
- Modify: `unlit/modules/runstore/contract/commands.py`, `unlit/modules/runstore/contract/results.py`,
  `unlit/modules/runstore/contract/__init__.py`
- Create: `unlit/modules/runstore/application/ports/run_journal.py`
- Create: `unlit/modules/runstore/application/services/journal_service.py`
- Modify: `unlit/modules/runstore/application/controller.py` (imports, `__init__`, two new methods after
  `open_boards_folder`)
- Create: `unlit/modules/runstore/adapters/store_run_journal.py`, `unlit/modules/runstore/adapters/closed_run_journal.py`
- Modify: `unlit/bootstrap/app.py` (imports near l. 83-107; `_runstore`, l. 366-375)
- Modify: `tests/modules/runstore/application/helpers.py`
- Test: `tests/modules/runstore/application/test_record_phase.py`, `tests/modules/runstore/application/test_record_subtask.py`,
  `tests/modules/runstore/adapters/test_store_run_journal.py`, `tests/modules/runstore/adapters/test_closed_run_journal.py`

**Interfaces:**
- Consumes: `DbRunStore.record_phase(story_id: str, card_id: str, phase: PhaseRun) -> JournalLine` and
  `DbRunStore.record_subtask(story_id: str, subtask: SubtaskRun) -> JournalLine`
  (`unlit/modules/runstore/adapters/db_run_store.py:354-370`); `PhaseRun`, `SubtaskRun` from
  `unlit.modules.runs.contract`; `StoreBusyError` (`unlit/modules/runstore/domain/errors.py:45`).
- Produces (Task 4 relies on these, all importable from `unlit.modules.runstore.contract`):
  - `PhaseEntry(name: str, kind: str, status: str, started_at: datetime | None, ended_at: datetime | None, detail: str | None)`
  - `SubtaskEntry(card_id: str, branch: str, base_branch: str, status: str, worktree_path: Path | None)`
  - `RecordPhase(story_id: str, card_id: str, phase: PhaseEntry)`, `RecordSubtask(story_id: str, subtask: SubtaskEntry)`
  - `Recorded()`, `RecordRefused(kind: str, message: str)`, `RecordPhaseResult = Recorded | RecordRefused`,
    `RecordSubtaskResult = Recorded | RecordRefused`
  - `RunstoreController.record_phase(cmd: RecordPhase) -> RecordPhaseResult`,
    `RunstoreController.record_subtask(cmd: RecordSubtask) -> RecordSubtaskResult`
  - `NoRunOpenError()` in `unlit.modules.runstore.domain.errors`

- [ ] **Step 1: Check the placements**

Run each and read its `part`, `may import` and `tested by` lines:

```bash
uv run xarch where unlit/modules/runstore/domain/published.py
uv run xarch where unlit/modules/runstore/application/ports/run_journal.py
uv run xarch where unlit/modules/runstore/application/services/journal_service.py
uv run xarch where unlit/modules/runstore/adapters/store_run_journal.py
uv run xarch where unlit/modules/runstore/adapters/closed_run_journal.py
uv run xarch where tests/modules/runstore/application/test_record_phase.py
uv run xarch where tests/modules/runstore/adapters/test_store_run_journal.py
```

Expected: `domain/`, `application/ports/`, `application/services/`, `adapters/` of module `runstore`; the contract may
import `domain/published`; the adapters may import any module's `contract/`.

- [ ] **Step 2: Write the failing controller tests**

Create `tests/modules/runstore/application/test_record_phase.py`:

```python
"""Use case: record one phase of a subtask of the run this process holds."""
from datetime import UTC, datetime, timedelta
from unittest.mock import Mock, call

import pytest

from tests.modules.runstore.application.helpers import controller
from unlit.modules.runstore.application.ports.run_journal import RunJournal
from unlit.modules.runstore.contract import PhaseEntry, Recorded, RecordPhase, RecordRefused
from unlit.modules.runstore.domain.errors import NoRunOpenError, StoreBusyError

AT = datetime(2026, 9, 30, tzinfo=UTC)
ENTRY = PhaseEntry("verify", "deterministic", "failed", AT, AT + timedelta(seconds=5), "ValueError: gate blew up")
BUSY = StoreBusyError("record_phase", 5, 10.0)
NO_RUN = "this process holds no run to record into: a run's records are written by the process that runs it"


@pytest.mark.parametrize("given, when, then", [
    pytest.param(None, RecordPhase("223f9973", "4957ac74", ENTRY), Recorded(), id="recorded"),
    pytest.param(
        BUSY, RecordPhase("223f9973", "4957ac74", ENTRY), RecordRefused("StoreBusyError", str(BUSY)), id="refused busy",
    ),
    pytest.param(
        NoRunOpenError(), RecordPhase("223f9973", "4957ac74", ENTRY), RecordRefused("NoRunOpenError", NO_RUN),
        id="refused no run",
    ),
])
def test_record_phase_result(given, when, then):
    journal = Mock(spec=RunJournal)
    journal.record_phase.side_effect = given
    result = controller(journal=journal).record_phase(when)
    assert (result, journal.record_phase.call_args_list) == (then, [call("223f9973", "4957ac74", ENTRY)])


def test_a_value_error_from_the_journal_propagates():
    journal = Mock(spec=RunJournal)
    journal.record_phase.side_effect = ValueError("not a status")
    with pytest.raises(ValueError, match="not a status"):
        controller(journal=journal).record_phase(RecordPhase("223f9973", "4957ac74", ENTRY))
```

Create `tests/modules/runstore/application/test_record_subtask.py`:

```python
"""Use case: record one subtask of the run this process holds, without its phases."""
from pathlib import Path
from unittest.mock import Mock, call

import pytest

from tests.modules.runstore.application.helpers import controller
from unlit.modules.runstore.application.ports.run_journal import RunJournal
from unlit.modules.runstore.contract import Recorded, RecordRefused, RecordSubtask, SubtaskEntry
from unlit.modules.runstore.domain.errors import NoRunOpenError, StoreBusyError

ENTRY = SubtaskEntry("4957ac74", "m13/task-add-gateverdict-and-the-4957ac74", "m13/story-base", "escalated", Path("/w"))
BUSY = StoreBusyError("record_subtask", 5, 10.0)
NO_RUN = "this process holds no run to record into: a run's records are written by the process that runs it"


@pytest.mark.parametrize("given, when, then", [
    pytest.param(None, RecordSubtask("223f9973", ENTRY), Recorded(), id="recorded"),
    pytest.param(BUSY, RecordSubtask("223f9973", ENTRY), RecordRefused("StoreBusyError", str(BUSY)), id="refused busy"),
    pytest.param(
        NoRunOpenError(), RecordSubtask("223f9973", ENTRY), RecordRefused("NoRunOpenError", NO_RUN), id="refused no run",
    ),
])
def test_record_subtask_result(given, when, then):
    journal = Mock(spec=RunJournal)
    journal.record_subtask.side_effect = given
    result = controller(journal=journal).record_subtask(when)
    assert (result, journal.record_subtask.call_args_list) == (then, [call("223f9973", ENTRY)])


def test_a_value_error_from_the_journal_propagates():
    journal = Mock(spec=RunJournal)
    journal.record_subtask.side_effect = ValueError("not a status")
    with pytest.raises(ValueError, match="not a status"):
        controller(journal=journal).record_subtask(RecordSubtask("223f9973", ENTRY))
```

- [ ] **Step 3: Run them to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/runstore/application/test_record_phase.py tests/modules/runstore/application/test_record_subtask.py -q`
Expected: collection errors, `ModuleNotFoundError: No module named 'unlit.modules.runstore.application.ports.run_journal'`.

- [ ] **Step 4: Write the published values, the error, the contract**

Create `unlit/modules/runstore/domain/published.py`:

```python
"""The records a run's journal writes, as the module hands them out."""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass(frozen=True)
class PhaseEntry:
    """One phase of a subtask as written: `kind` is `agent` or `deterministic`; `status` a run status (`pending`,
    `started`, `done`, `failed`, `escalated`, `stopped`, `canceled`); `ended_at` is `None` while the phase runs;
    `detail` is the phase's note, `None` when it has none."""

    name: str
    kind: str
    status: str
    started_at: datetime | None
    ended_at: datetime | None
    detail: str | None


@dataclass(frozen=True)
class SubtaskEntry:
    """One subtask as written, without its phases: its card, its branch and the branch it is based on, a run status,
    and its worktree, `None` before there is one."""

    card_id: str
    branch: str
    base_branch: str
    status: str
    worktree_path: Path | None
```

Append to `unlit/modules/runstore/domain/errors.py` (at the end of the file):

```python


class NoRunOpenError(RuntimeError):
    """This process holds no run to record into; the text says so, and that a run's records are written by the process
    that runs it."""

    def __init__(self) -> None:
        super().__init__("this process holds no run to record into: a run's records are written by the process that runs it")
```

In `unlit/modules/runstore/contract/commands.py`, add the import after `from pathlib import Path`:

```python
from unlit.modules.runstore.domain.published import PhaseEntry, SubtaskEntry
```

and append at the end of the file:

```python


@dataclass(frozen=True)
class RecordPhase:
    """Record `phase` of the card `card_id` in the story `story_id` of the run this process holds, replacing the phase
    of that name."""

    story_id: str
    card_id: str
    phase: PhaseEntry


@dataclass(frozen=True)
class RecordSubtask:
    """Record `subtask` of the story `story_id` of the run this process holds, without its phases, replacing the
    subtask of that card."""

    story_id: str
    subtask: SubtaskEntry
```

Append at the end of `unlit/modules/runstore/contract/results.py`:

```python


@dataclass(frozen=True)
class Recorded:
    """The write happened."""


@dataclass(frozen=True)
class RecordRefused:
    """The write did not happen: `kind` is the refusing error's class name, `message` its text."""

    kind: str
    message: str


RecordPhaseResult = Recorded | RecordRefused

RecordSubtaskResult = Recorded | RecordRefused
```

In `unlit/modules/runstore/contract/__init__.py`: add `RecordPhase` and `RecordSubtask` to the `commands` import
(alphabetical: after `OpenRunFolder`), add `Recorded`, `RecordPhaseResult`, `RecordRefused`, `RecordSubtaskResult` to the
`results` import (after `OpenRunFolderResult`), add a new import line

```python
from unlit.modules.runstore.domain.published import PhaseEntry, SubtaskEntry
```

after the `results` import, and append to `__all__` (before the closing `]`):

```python
    "PhaseEntry",
    "SubtaskEntry",
    "RecordPhase",
    "RecordSubtask",
    "Recorded",
    "RecordRefused",
    "RecordPhaseResult",
    "RecordSubtaskResult",
```

Then `uv run ruff check --fix unlit/modules/runstore/contract/` to sort the imports.

- [ ] **Step 5: Write the port and the service**

Create `unlit/modules/runstore/application/ports/run_journal.py`:

```python
from typing import Protocol

from unlit.modules.runstore.domain.published import PhaseEntry, SubtaskEntry


class RunJournal(Protocol):
    """Where the records of the run this process holds are written."""

    def record_phase(self, story_id: str, card_id: str, phase: PhaseEntry) -> None:
        """Write `phase` of the card `card_id` in the story `story_id`, replacing the phase of that name.
        `StoreBusyError` when the store gave up after its retries, `NoRunOpenError` when there is no run to record into;
        anything else propagates."""
        ...

    def record_subtask(self, story_id: str, subtask: SubtaskEntry) -> None:
        """Write `subtask` of the story `story_id`, without its phases, replacing the subtask of that card.
        `StoreBusyError` when the store gave up after its retries, `NoRunOpenError` when there is no run to record into;
        anything else propagates."""
        ...
```

Create `unlit/modules/runstore/application/services/journal_service.py`:

```python
from unlit.modules.runstore.application.ports.run_journal import RunJournal
from unlit.modules.runstore.contract import RecordPhase, RecordSubtask


class JournalService:
    """Writes the records of the run this process holds."""

    def __init__(self, journal: RunJournal) -> None:
        self._journal = journal

    def record_phase(self, cmd: RecordPhase) -> None:
        """Write the command's phase; the journal's errors propagate."""
        self._journal.record_phase(cmd.story_id, cmd.card_id, cmd.phase)

    def record_subtask(self, cmd: RecordSubtask) -> None:
        """Write the command's subtask; the journal's errors propagate."""
        self._journal.record_subtask(cmd.story_id, cmd.subtask)
```

- [ ] **Step 6: Wire the controller and the test helper**

In `unlit/modules/runstore/application/controller.py`:
- add `from unlit.modules.runstore.application.services.journal_service import JournalService` to the services imports;
- add `RecordPhase`, `RecordPhaseResult`, `RecordRefused`, `RecordSubtask`, `RecordSubtaskResult`, `Recorded` to the
  `unlit.modules.runstore.contract` import;
- add `NoRunOpenError` to the `unlit.modules.runstore.domain.errors` import (do **not** add it to `_REFUSED`);
- change `__init__` to:

```python
    def __init__(
        self,
        status: StatusService,
        runs: RunsService,
        events: EventsService,
        logs: LogsService,
        watch: WatchService,
        backup: BackupService,
        folders: StoreFoldersService,
        *,
        journal: JournalService,
    ) -> None:
        self._status = status
        self._runs = runs
        self._events = events
        self._logs = logs
        self._watch = watch
        self._backup = backup
        self._folders = folders
        self._journal = journal
```

- add after `open_boards_folder`:

```python
    def record_phase(self, cmd: RecordPhase) -> RecordPhaseResult:
        """`Recorded()` once the phase is written; `RecordRefused` with the error's class name and text when the store
        gave up after its retries (`StoreBusyError`) or this process holds no run (`NoRunOpenError`). Any other
        exception propagates."""
        try:
            self._journal.record_phase(cmd)
        except (StoreBusyError, NoRunOpenError) as error:
            return RecordRefused(kind=type(error).__name__, message=str(error))
        return Recorded()

    def record_subtask(self, cmd: RecordSubtask) -> RecordSubtaskResult:
        """`Recorded()` once the subtask is written; `RecordRefused` with the error's class name and text when the store
        gave up after its retries (`StoreBusyError`) or this process holds no run (`NoRunOpenError`). Any other
        exception propagates."""
        try:
            self._journal.record_subtask(cmd)
        except (StoreBusyError, NoRunOpenError) as error:
            return RecordRefused(kind=type(error).__name__, message=str(error))
        return Recorded()
```

In `tests/modules/runstore/application/helpers.py`:
- add imports `from unlit.modules.runstore.application.ports.run_journal import RunJournal` and
  `from unlit.modules.runstore.application.services.journal_service import JournalService`;
- add the parameter `journal: RunJournal | None = None,` after `store_folders: StoreFolders | None = None,`;
- add the keyword `journal=JournalService(Mock(spec=RunJournal) if journal is None else journal),` after the `folders=`
  line of the `RunstoreController(...)` call.

- [ ] **Step 7: Run the controller tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/runstore/application -q`
Expected: all pass (the new 8 and every existing one).

- [ ] **Step 8: Write the failing adapter tests**

Create `tests/modules/runstore/adapters/test_store_run_journal.py`:

```python
"""Unit: `StoreRunJournal` hands each entry to the run store as the store's record."""
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, call

import pytest
from pydantic import ValidationError

from unlit.modules.runs.contract import PhaseRun, SubtaskRun
from unlit.modules.runstore.adapters.db_run_store import DbRunStore
from unlit.modules.runstore.adapters.store_run_journal import StoreRunJournal
from unlit.modules.runstore.domain.errors import StoreBusyError
from unlit.modules.runstore.domain.published import PhaseEntry, SubtaskEntry

AT = datetime(2026, 9, 30, tzinfo=UTC)
PHASE = PhaseEntry("verify", "deterministic", "failed", AT, AT + timedelta(seconds=5), "boom")
BRANCH = "m13/task-add-gateverdict-and-the-4957ac74"


def test_a_phase_is_handed_to_the_store_as_its_record():
    store = Mock(spec=DbRunStore)
    StoreRunJournal(store).record_phase("223f9973", "4957ac74", PHASE)
    assert store.record_phase.call_args_list == [call("223f9973", "4957ac74", PhaseRun(
        name="verify", kind="deterministic", status="failed", started_at=AT, ended_at=AT + timedelta(seconds=5),
        detail="boom",
    ))]


@pytest.mark.parametrize("worktree", [
    pytest.param(Path("/w"), id="with a worktree"),
    pytest.param(None, id="before there is a worktree"),
])
def test_a_subtask_is_handed_to_the_store_as_its_record(worktree):
    store = Mock(spec=DbRunStore)
    StoreRunJournal(store).record_subtask("223f9973", SubtaskEntry("4957ac74", BRANCH, "m13/story-base", "done", worktree))
    assert store.record_subtask.call_args_list == [call("223f9973", SubtaskRun(
        card_id="4957ac74", branch=BRANCH, base_branch="m13/story-base", status="done", worktree_path=worktree,
    ))]


@pytest.mark.parametrize("method, write", [
    pytest.param("record_phase", lambda journal: journal.record_phase("223f9973", "4957ac74", PHASE), id="a phase"),
    pytest.param("record_subtask", lambda journal: journal.record_subtask(
        "223f9973", SubtaskEntry("4957ac74", BRANCH, "m13/story-base", "done", None)), id="a subtask"),
])
def test_a_busy_store_error_propagates_as_the_same_object(method, write):
    store = Mock(spec=DbRunStore)
    busy = StoreBusyError(method, 5, 10.0)
    getattr(store, method).side_effect = busy
    with pytest.raises(StoreBusyError) as caught:
        write(StoreRunJournal(store))
    assert caught.value is busy


@pytest.mark.parametrize("method, write", [
    pytest.param("record_phase", lambda journal: journal.record_phase(
        "223f9973", "4957ac74", PhaseEntry("verify", "deterministic", "bogus", AT, None, None)), id="a phase"),
    pytest.param("record_subtask", lambda journal: journal.record_subtask(
        "223f9973", SubtaskEntry("4957ac74", BRANCH, "m13/story-base", "bogus", None)), id="a subtask"),
])
def test_a_status_the_record_refuses_raises_and_writes_nothing(method, write):
    store = Mock(spec=DbRunStore)
    with pytest.raises(ValidationError):
        write(StoreRunJournal(store))
    assert getattr(store, method).call_args_list == []
```

Create `tests/modules/runstore/adapters/test_closed_run_journal.py`:

```python
"""Unit: `ClosedRunJournal` refuses every write: the process holds no run."""
from datetime import UTC, datetime

import pytest

from unlit.modules.runstore.adapters.closed_run_journal import ClosedRunJournal
from unlit.modules.runstore.domain.errors import NoRunOpenError
from unlit.modules.runstore.domain.published import PhaseEntry, SubtaskEntry

NO_RUN = "this process holds no run to record into: a run's records are written by the process that runs it"
PHASE = PhaseEntry("verify", "deterministic", "started", datetime(2026, 9, 30, tzinfo=UTC), None, None)
SUBTASK = SubtaskEntry("4957ac74", "m13/task-add-gateverdict-and-the-4957ac74", "m13/story-base", "done", None)


@pytest.mark.parametrize("write", [
    pytest.param(lambda journal: journal.record_phase("223f9973", "4957ac74", PHASE), id="a phase"),
    pytest.param(lambda journal: journal.record_subtask("223f9973", SUBTASK), id="a subtask"),
])
def test_the_closed_journal_refuses_every_write(write):
    with pytest.raises(NoRunOpenError) as caught:
        write(ClosedRunJournal())
    assert str(caught.value) == NO_RUN
```

- [ ] **Step 9: Run them to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/runstore/adapters/test_store_run_journal.py tests/modules/runstore/adapters/test_closed_run_journal.py -q`
Expected: collection errors, `ModuleNotFoundError: No module named 'unlit.modules.runstore.adapters.store_run_journal'`
(and `...closed_run_journal`).

- [ ] **Step 10: Write the two adapters**

Create `unlit/modules/runstore/adapters/store_run_journal.py`:

```python
from unlit.modules.runs.contract import PhaseRun, SubtaskRun
from unlit.modules.runstore.adapters.db_run_store import DbRunStore
from unlit.modules.runstore.domain.published import PhaseEntry, SubtaskEntry


class StoreRunJournal:
    """`RunJournal` over a run's store: each entry is written as the store's own record of it."""

    def __init__(self, store: DbRunStore) -> None:
        self._store = store

    def record_phase(self, story_id: str, card_id: str, phase: PhaseEntry) -> None:
        """Write `phase` as a phase record with no attempts. The store's errors, and the record's `ValidationError` for
        a value it refuses (then nothing is written), propagate unchanged."""
        self._store.record_phase(
            story_id,
            card_id,
            PhaseRun(
                name=phase.name,
                kind=phase.kind,
                status=phase.status,
                started_at=phase.started_at,
                ended_at=phase.ended_at,
                detail=phase.detail,
            ),
        )

    def record_subtask(self, story_id: str, subtask: SubtaskEntry) -> None:
        """Write `subtask` as a subtask record with no phases. The store's errors, and the record's `ValidationError`
        for a value it refuses (then nothing is written), propagate unchanged."""
        self._store.record_subtask(
            story_id,
            SubtaskRun(
                card_id=subtask.card_id,
                branch=subtask.branch,
                base_branch=subtask.base_branch,
                status=subtask.status,
                worktree_path=subtask.worktree_path,
            ),
        )
```

Create `unlit/modules/runstore/adapters/closed_run_journal.py`:

```python
from unlit.modules.runstore.domain.errors import NoRunOpenError
from unlit.modules.runstore.domain.published import PhaseEntry, SubtaskEntry


class ClosedRunJournal:
    """`RunJournal` of a process that holds no run: every write raises `NoRunOpenError`."""

    def record_phase(self, story_id: str, card_id: str, phase: PhaseEntry) -> None:
        """Raises `NoRunOpenError`; nothing is written."""
        raise NoRunOpenError()

    def record_subtask(self, story_id: str, subtask: SubtaskEntry) -> None:
        """Raises `NoRunOpenError`; nothing is written."""
        raise NoRunOpenError()
```

- [ ] **Step 11: Wire the app**

In `unlit/bootstrap/app.py`, add with the other runstore imports (ruff sorts them):

```python
from unlit.modules.runstore.adapters.closed_run_journal import ClosedRunJournal
from unlit.modules.runstore.application.services.journal_service import JournalService
```

and in `_runstore`'s `RunstoreController(...)` call add, after `folders=store_folders_service,`:

```python
            journal=JournalService(ClosedRunJournal()),
```

- [ ] **Step 12: Run the module's tests and the app's tests**

Run: `timeout 600 uv run pytest tests/modules/runstore tests/acceptance -q`
Expected: all pass.

- [ ] **Step 13: Run the three gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: pytest all pass, `All checks passed!`, `OK: no violations`.

If `xarch check --strict` lists `unlit/modules/runstore/domain/published.py` as `weak` (no unit test reaches it),
create `tests/modules/runstore/domain/test_published.py`:

```python
from dataclasses import FrozenInstanceError
from datetime import UTC, datetime
from pathlib import Path

import pytest

from unlit.modules.runstore.domain.published import PhaseEntry, SubtaskEntry

AT = datetime(2026, 9, 30, tzinfo=UTC)


@pytest.mark.parametrize("entry, twin", [
    pytest.param(PhaseEntry("verify", "deterministic", "started", AT, None, None),
                 PhaseEntry("verify", "deterministic", "started", AT, None, None), id="a phase"),
    pytest.param(SubtaskEntry("4957ac74", "b", "base", "done", Path("/w")),
                 SubtaskEntry("4957ac74", "b", "base", "done", Path("/w")), id="a subtask"),
])
def test_entries_compare_by_value_and_cannot_change(entry, twin):
    assert entry == twin
    with pytest.raises(FrozenInstanceError):
        entry.status = "failed"
```

and re-run the three gates. Any other finding: follow its `fix:` line, or stop and say so if the fix would loosen a rule.

- [ ] **Step 14: Commit**

```bash
git add unlit/modules/runstore unlit/bootstrap/app.py tests/modules/runstore
git commit -m "feat(runstore): record a phase and a subtask: RecordPhase, RecordSubtask, RunJournal, StoreRunJournal, ClosedRunJournal

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: `workflow`'s step values and `with_engine_value`

**Files:**
- Create: `unlit/modules/workflow/domain/step_run.py`
- Create: `unlit/modules/workflow/application/logic/engine_arguments.py`
- Test: `tests/modules/workflow/domain/test_step_run.py`, `tests/modules/workflow/application/logic/test_engine_arguments.py`

**Interfaces:**
- Consumes: `SubtaskFacts` (`unlit/modules/workflow/domain/subtask.py`).
- Produces (Task 3 relies on these):
  - `LOG_DIR_PARAMETER = "log_dir"`, `RUN_ID_PARAMETER = "run_id"`
  - `RunPlace(run_id: str, folder: Path)`, frozen; `ValueError` for `run_id == ""`
  - `StepSettings(story_id: str, subtask: SubtaskFacts, run: RunPlace | None)`, frozen
  - `StepOutcome(ok: bool, result: Any = None, detail: str | None = None, warnings: list[str] = [] per instance,
    skip_to: str | None = None)`, frozen
  - `with_engine_value(fn: Callable[..., Any], kwargs: Mapping[str, Any], name: str, value: object | None) -> dict[str, Any]`

- [ ] **Step 1: Check the placements**

```bash
uv run xarch where unlit/modules/workflow/domain/step_run.py
uv run xarch where unlit/modules/workflow/application/logic/engine_arguments.py
```

Expected: `domain/` and `application/logic/` of module `workflow`, unit tier.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/workflow/domain/test_step_run.py`:

```python
from pathlib import Path

import pytest

from unlit.modules.workflow.domain.step_run import LOG_DIR_PARAMETER, RUN_ID_PARAMETER, RunPlace, StepOutcome


def test_a_run_place_refuses_an_empty_run_id():
    with pytest.raises(ValueError, match="run id"):
        RunPlace("", Path("/d/unlit/runs/r"))


def test_a_run_place_keeps_its_id_and_folder():
    place = RunPlace("run-2026-09-30-01", Path("/d/unlit/runs/run-2026-09-30-01"))
    assert (place.run_id, place.folder) == ("run-2026-09-30-01", Path("/d/unlit/runs/run-2026-09-30-01"))


def test_a_step_outcome_defaults():
    outcome = StepOutcome(ok=True)
    assert (outcome.result, outcome.detail, outcome.warnings, outcome.skip_to) == (None, None, [], None)


def test_each_outcome_has_its_own_warnings():
    first, second = StepOutcome(ok=True), StepOutcome(ok=True)
    first.warnings.append("w")
    assert second.warnings == []


def test_the_engine_parameter_names():
    assert (LOG_DIR_PARAMETER, RUN_ID_PARAMETER) == ("log_dir", "run_id")
```

Create `tests/modules/workflow/application/logic/test_engine_arguments.py`:

```python
import pytest

from unlit.modules.workflow.application.logic.engine_arguments import with_engine_value


def declaring(log_dir=None, card=None):
    raise AssertionError("with_engine_value must never call the step")


def undeclaring(card=None):
    raise AssertionError("with_engine_value must never call the step")


@pytest.mark.parametrize("fn, kwargs, value, then", [
    pytest.param(undeclaring, {"card": "c"}, "/a", {"card": "c"}, id="an undeclared name leaves the kwargs as they are"),
    pytest.param(undeclaring, {"card": "c", "log_dir": "/t"}, "/a", {"card": "c", "log_dir": "/t"},
                 id="an undeclared name leaves even its own key in place"),
    pytest.param(declaring, {"card": "c", "log_dir": "/t"}, "/a", {"card": "c", "log_dir": "/a"},
                 id="a declared name with a value replaces the key"),
    pytest.param(declaring, {"card": "c", "log_dir": "/t"}, None, {"card": "c"},
                 id="a declared name with no value drops the key"),
    pytest.param(declaring, {"card": "c"}, "/a", {"card": "c", "log_dir": "/a"},
                 id="a declared name absent from the kwargs is added"),
    pytest.param(declaring, {"card": "c"}, None, {"card": "c"}, id="a declared name absent and no value adds nothing"),
])
def test_with_engine_value(fn, kwargs, value, then):
    given = dict(kwargs)
    result = with_engine_value(fn, given, "log_dir", value)
    assert (result, given, result is given) == (then, kwargs, False)
```

- [ ] **Step 3: Run them to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/workflow/domain/test_step_run.py tests/modules/workflow/application/logic/test_engine_arguments.py -q`
Expected: collection errors, `ModuleNotFoundError` for `step_run` and `engine_arguments`.

- [ ] **Step 4: Write the values and the rule**

Create `unlit/modules/workflow/domain/step_run.py`:

```python
"""What a deterministic step runs in, and its verdict."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from unlit.modules.workflow.domain.subtask import SubtaskFacts

LOG_DIR_PARAMETER = "log_dir"
"""The parameter a step declares to be handed its attempt folder."""

RUN_ID_PARAMETER = "run_id"
"""The parameter a step declares to be handed the run's id."""


@dataclass(frozen=True)
class RunPlace:
    """The run a step runs in, and the run's folder. `run_id` is never empty: a walk with no run has no `RunPlace`."""

    run_id: str
    folder: Path

    def __post_init__(self) -> None:
        if not self.run_id:
            raise ValueError("a run id is never empty: a walk with no run has no RunPlace")


@dataclass(frozen=True)
class StepSettings:
    """What a step runner is bound to: the story, the subtask, and the run, `None` when the walk has no run (then a
    step gets neither an attempt folder nor a run id)."""

    story_id: str
    subtask: SubtaskFacts
    run: RunPlace | None


@dataclass(frozen=True)
class StepOutcome:
    """One deterministic phase's verdict, already recorded.

    `result` and `skip_to` are set only when `ok`; `detail` only when not `ok`. `warnings` are the gate warnings of
    this run of the phase, kept on failure too; each outcome has its own list.
    """

    ok: bool
    result: Any = None
    detail: str | None = None
    warnings: list[str] = field(default_factory=list)
    skip_to: str | None = None
```

Create `unlit/modules/workflow/application/logic/engine_arguments.py`:

```python
"""The arguments the engine itself hands a step, over what the step was bound from."""

import inspect
from collections.abc import Callable, Mapping
from typing import Any


def with_engine_value(fn: Callable[..., Any], kwargs: Mapping[str, Any], name: str, value: object | None) -> dict[str, Any]:
    """A new dict of `kwargs` with the engine's `value` under `name`, for a `fn` that declares `name`.

    When `fn`'s signature has no parameter `name`, the copy is unchanged. Otherwise the key `name` is dropped and, when
    `value` is not `None`, set to `value`: the engine's value wins over whatever `kwargs` held, and no value leaves
    `fn`'s own default. `fn` is read, never called; `kwargs` is never changed.
    """
    if name not in inspect.signature(fn).parameters:
        return dict(kwargs)
    bound = {key: item for key, item in kwargs.items() if key != name}
    if value is not None:
        bound[name] = value
    return bound
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/workflow/domain/test_step_run.py tests/modules/workflow/application/logic/test_engine_arguments.py -q`
Expected: 11 passed.

- [ ] **Step 6: Run the three gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. (Nothing in `unlit/` names `StepSettings` yet; `dead-code` covers ports and fakes only, so this
is not a finding. If `xarch` reports anything, follow its `fix:` line.)

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/workflow/domain/step_run.py unlit/modules/workflow/application/logic/engine_arguments.py \
  tests/modules/workflow/domain/test_step_run.py tests/modules/workflow/application/logic/test_engine_arguments.py
git commit -m "feat(workflow): RunPlace, StepSettings, StepOutcome and with_engine_value

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 3: `StepJournal` and `StepRunnerService`

**Files:**
- Create: `unlit/modules/workflow/application/ports/step_journal.py`
- Create: `unlit/modules/workflow/application/services/step_runner.py`
- Test: `tests/modules/workflow/application/services/test_step_runner.py`

**Interfaces:**
- Consumes: everything Task 2 produces; `bind_arguments(fn, values, args=None, *, phase, function)` and
  `gate_values(context, phase_name, result)` (`application/logic/binding.py`); `GateEvaluationService.evaluate(phase,
  values, warnings) -> GateVerdict` (`kind` in `pass`/`warn`/`fail`/`broken`; `detail["message"]` for `fail`,
  `detail["error"]` for `broken`); `AttemptService.open_attempt(card_folder, phase) -> tuple[int, Path]` (raises
  `EngineError` naming the phase and folder on `OSError`); `Clock.now()` (`unlit/kernel/time.py`); `PhaseRecord(name,
  kind, status, started_at, ended_at, detail)` and `PhaseStatus` (`domain/journal.py`); `Step` (`domain/phases.py`:
  `name, run, args, gates, best_effort, when, skip_to`); `SubtaskSummary`, `SubtaskStatus`
  (`domain/subtask_summary.py`); `EngineError`, `JournalBusy` (`domain/errors.py`).
- Produces (Task 4 implements the port; later cards call the service):
  - `StepJournal.record_phase(story_id: str, card_id: str, phase: PhaseRecord) -> None`
  - `StepJournal.record_subtask(story_id: str, subtask: SubtaskFacts, status: SubtaskStatus) -> None`
  - `StepRunnerService(*, journal: StepJournal, attempts: AttemptService, gates: GateEvaluationService, clock: Clock,
    settings: StepSettings)` with `run(phase: Step, table: Mapping[str, Any]) -> StepOutcome`,
    `record_status(status: SubtaskStatus) -> None`, `escalate(summary: SubtaskSummary, phase_name: str, detail: str |
    None) -> SubtaskSummary`, `stop(summary: SubtaskSummary, phase_name: str) -> SubtaskSummary`

- [ ] **Step 1: Check the placements**

```bash
uv run xarch where unlit/modules/workflow/application/ports/step_journal.py
uv run xarch where unlit/modules/workflow/application/services/step_runner.py
uv run xarch where tests/modules/workflow/application/services/test_step_runner.py
```

Expected: `application/ports/` and `application/services/` of `workflow`; the test is integration tier and may
import `tests/fakes/`.

- [ ] **Step 2: Write the failing tests: the rig and the recording of a clean step**

Create `tests/modules/workflow/application/services/test_step_runner.py`:

```python
"""Integration: `StepRunnerService` driven through its ports: a mocked journal, fake files and a fake clock."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from functools import partial
from pathlib import Path
from unittest.mock import Mock, call

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_dispatch_files import FakeDispatchFiles
from tests.fakes.fake_suite_logs import FakeSuiteLogs
from unlit.modules.workflow.application.logic.gates import verification_passed_gate
from unlit.modules.workflow.application.ports.step_journal import StepJournal
from unlit.modules.workflow.application.services.attempt_service import AttemptService
from unlit.modules.workflow.application.services.gate_evaluation import GateEvaluationService
from unlit.modules.workflow.application.services.step_runner import StepRunnerService
from unlit.modules.workflow.application.services.verify import VerifyService
from unlit.modules.workflow.domain.command_result import CommandResult
from unlit.modules.workflow.domain.errors import JournalBusy
from unlit.modules.workflow.domain.journal import PhaseRecord
from unlit.modules.workflow.domain.phases import Step
from unlit.modules.workflow.domain.step_run import RunPlace, StepSettings
from unlit.modules.workflow.domain.subtask_summary import SubtaskSummary

RUN_ID = "run-2026-09-30-01"
STORY_ID = "223f9973"
CARD_ID = "4957ac74"
FIXED = datetime(2026, 9, 30, tzinfo=UTC)
RUN_FOLDER = Path("/d/unlit/runs") / RUN_ID
WT = "/wt"
NON_MAPPING_GATE = (
    "EngineError: phase 'a', function 'chatty': gate returned int; a gate returns None to pass or a mapping verdict to "
    "fail, and anything else would be read as a pass by accident"
)


@dataclass(frozen=True)
class Subtask:
    card_id: str
    branch: str
    base_branch: str
    worktree_path: Path | None


SUBTASK = Subtask(CARD_ID, f"m13/task-add-gateverdict-and-the-{CARD_ID}", "m13/story-base", Path("/w"))
PLACE = RunPlace(RUN_ID, RUN_FOLDER)


def attempt(n, phase="verify"):
    return RUN_FOLDER / CARD_ID / f"{phase}.{n}"


@dataclass
class Rig:
    runner: StepRunnerService
    journal: Mock
    disk: FakeDispatchFiles
    clock: FakeClock


def a_rig(run=PLACE, *, folders=(), files=None):
    disk = FakeDispatchFiles(folders, files)
    journal = Mock(spec=StepJournal)
    clock = FakeClock(FIXED)
    runner = StepRunnerService(journal=journal, attempts=AttemptService(disk), gates=GateEvaluationService(), clock=clock,
                               settings=StepSettings(STORY_ID, SUBTASK, run))
    return Rig(runner, journal, disk, clock)


def phase_rows(journal):
    calls = journal.record_phase.call_args_list
    assert all(c.args[:2] == (STORY_ID, CARD_ID) for c in calls)
    return [(c.args[2].name, c.args[2].status, c.args[2].detail) for c in calls]


def logging_step(seen):
    def logging_step(log_dir=None):
        seen.append(log_dir)
        return {}

    return logging_step


def run_id_step(seen):
    def run_id_step(run_id=None):
        seen.append(run_id)
        return {}

    return run_id_step


def test_a_clean_step_is_recorded_started_then_done():
    rig = a_rig()

    def step():
        rig.clock.advance(5)
        return {"ok": True}

    outcome = rig.runner.run(Step("verify", step), {})
    assert (outcome.ok, outcome.result, outcome.detail, outcome.warnings, outcome.skip_to) == (
        True, {"ok": True}, None, [], None)
    assert rig.journal.record_phase.call_args_list == [
        call(STORY_ID, CARD_ID, PhaseRecord("verify", "deterministic", "started", FIXED, None, None)),
        call(STORY_ID, CARD_ID, PhaseRecord("verify", "deterministic", "done", FIXED, FIXED + timedelta(seconds=5), None)),
    ]
    assert rig.clock.reads == 2
```

- [ ] **Step 3: Run it to verify it fails**

Run: `timeout 300 uv run pytest tests/modules/workflow/application/services/test_step_runner.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.ports.step_journal'`.

- [ ] **Step 4: Write the port and the service**

Create `unlit/modules/workflow/application/ports/step_journal.py`:

```python
from typing import Protocol

from unlit.modules.workflow.domain.journal import PhaseRecord
from unlit.modules.workflow.domain.subtask import SubtaskFacts
from unlit.modules.workflow.domain.subtask_summary import SubtaskStatus


class StepJournal(Protocol):
    """Where a subtask's deterministic phases, and the subtask's own status, are recorded."""

    def record_phase(self, story_id: str, card_id: str, phase: PhaseRecord) -> None:
        """Record `phase` of the card `card_id` of the story `story_id`, replacing the earlier record of the phase of
        that name. `JournalBusy` when the journal gave up after its own retries (the write did not happen); any other
        error propagates."""
        ...

    def record_subtask(self, story_id: str, subtask: SubtaskFacts, status: SubtaskStatus) -> None:
        """Record `subtask` of the story `story_id` (its card id, branch, base branch and worktree, as `subtask` gives
        them) with `status`, replacing its earlier record. `JournalBusy` when the journal gave up after its own retries
        (the write did not happen); any other error propagates."""
        ...
```

Create `unlit/modules/workflow/application/services/step_runner.py`:

```python
import inspect
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path
from typing import Any

from unlit.kernel.time import Clock
from unlit.modules.workflow.application.logic.binding import bind_arguments, gate_values
from unlit.modules.workflow.application.logic.engine_arguments import with_engine_value
from unlit.modules.workflow.application.ports.step_journal import StepJournal
from unlit.modules.workflow.application.services.attempt_service import AttemptService
from unlit.modules.workflow.application.services.gate_evaluation import GateEvaluationService
from unlit.modules.workflow.domain.errors import EngineError, JournalBusy
from unlit.modules.workflow.domain.journal import PhaseRecord, PhaseStatus
from unlit.modules.workflow.domain.phases import Step
from unlit.modules.workflow.domain.step_run import LOG_DIR_PARAMETER, RUN_ID_PARAMETER, StepOutcome, StepSettings
from unlit.modules.workflow.domain.subtask_summary import SubtaskStatus, SubtaskSummary


class StepRunnerService:
    """Runs one deterministic phase of a subtask, judges it by its gates and records it; records the subtask's status."""

    def __init__(
        self,
        *,
        journal: StepJournal,
        attempts: AttemptService,
        gates: GateEvaluationService,
        clock: Clock,
        settings: StepSettings,
    ) -> None:
        self._journal = journal
        self._attempts = attempts
        self._gates = gates
        self._clock = clock
        self._settings = settings

    def run(self, phase: Step, table: Mapping[str, Any]) -> StepOutcome:
        """Run `phase` once with arguments bound from `table`, judge it, record it and return the verdict.

        The phase is recorded `started` first (an error of that write propagates and the step is not called). The
        step's arguments are bound by name from `table` overlaid by `phase.args`; a step that declares `log_dir` gets a
        new attempt folder `<run folder>/<card>/<phase>.<n>` when there is a run, and a step that declares `run_id` gets
        the run's id; these win over `table` and `args`, and with no run the key is dropped so the step's default
        applies. No folder is made for a step that does not declare `log_dir`. A callable is named by its `__name__`,
        or its `repr` when it has none.

        The step must return a mapping; its gates are then run over `table` with the result under `result` and the
        phase's name. When the gates pass and both `when` and `skip_to` are set, `when` is bound the same way and called:
        a truthy answer gives `skip_to`. A passing phase is recorded `done` and returns `ok` with the result, the gate
        warnings and `skip_to`. A failing gate records `failed` with its message. Any other `Exception` (a binding
        error, a non-mapping result, an attempt folder that cannot be made, the step's own error, a broken gate's
        error, the predicate's error) records `failed` with `"<class>: <text>"`. A failed outcome carries `detail` and
        the warnings gathered before the failure. A `JournalBusy` raised by the step, a gate or the predicate, and a
        `BaseException` that is not an `Exception`, propagate with nothing more recorded; so does an error of the
        `done` or `failed` write. The clock is read when the phase starts and when it ends. Whether a failure stops
        the walk is the caller's to decide.
        """
        started_at = self._clock.now()
        self._record(phase, "started", started_at, None, None)
        warnings: list[str] = []
        try:
            result, failure, skip_to = self._judge(phase, table, warnings)
        except JournalBusy:
            raise
        except Exception as error:
            detail = f"{type(error).__name__}: {error}"
            self._record(phase, "failed", started_at, self._clock.now(), detail)
            return StepOutcome(ok=False, detail=detail, warnings=warnings)
        if failure is not None:
            self._record(phase, "failed", started_at, self._clock.now(), failure)
            return StepOutcome(ok=False, detail=failure, warnings=warnings)
        self._record(phase, "done", started_at, self._clock.now(), None)
        return StepOutcome(ok=True, result=result, warnings=warnings, skip_to=skip_to)

    def record_status(self, status: SubtaskStatus) -> None:
        """Record the subtask with `status`; the journal's errors propagate."""
        self._journal.record_subtask(self._settings.story_id, self._settings.subtask, status)

    def escalate(self, summary: SubtaskSummary, phase_name: str, detail: str | None) -> SubtaskSummary:
        """Mark `summary` `escalated` at `phase_name` with `detail`, record the subtask `escalated`, and return the same
        `summary`. Its results, warnings and skips are kept. A journal error propagates after `summary` was changed."""
        summary.status = "escalated"
        summary.failed_phase = phase_name
        summary.detail = detail
        self.record_status("escalated")
        return summary

    def stop(self, summary: SubtaskSummary, phase_name: str) -> SubtaskSummary:
        """Mark `summary` `stopped` before `phase_name`, with the detail `stopped before <phase_name>`, record the
        subtask `stopped`, and return the same `summary`. `failed_phase` is left as it was; results, warnings and skips
        are kept. A journal error propagates after `summary` was changed."""
        summary.status = "stopped"
        summary.before_phase = phase_name
        summary.detail = f"stopped before {phase_name}"
        self.record_status("stopped")
        return summary

    def _judge(self, phase: Step, table: Mapping[str, Any], warnings: list[str]) -> tuple[Any, str | None, str | None]:
        label = _label(phase.run)
        kwargs = bind_arguments(phase.run, table, phase.args, phase=phase.name, function=label)
        kwargs = with_engine_value(phase.run, kwargs, LOG_DIR_PARAMETER, self._attempt_folder(phase))
        run = self._settings.run
        kwargs = with_engine_value(phase.run, kwargs, RUN_ID_PARAMETER, None if run is None else run.run_id)
        result = phase.run(**kwargs)
        if not isinstance(result, Mapping):
            raise EngineError(
                f"returned {type(result).__name__}, but a deterministic phase must return a mapping: a gate or a later "
                "`when` would read anything else as closed and the run would branch wrongly",
                phase=phase.name,
                function=label,
            )
        values = gate_values(table, phase.name, result)
        verdict = self._gates.evaluate(phase, values, warnings)
        if verdict.kind == "fail":
            return result, verdict.detail["message"], None
        if verdict.kind == "broken":
            raise verdict.detail["error"]
        return result, None, _skip_target(phase, values)

    def _attempt_folder(self, phase: Step) -> Path | None:
        run = self._settings.run
        if run is None or LOG_DIR_PARAMETER not in inspect.signature(phase.run).parameters:
            return None
        return self._attempts.open_attempt(run.folder / self._settings.subtask.card_id, phase.name)[1]

    def _record(
        self, phase: Step, status: PhaseStatus, started_at: datetime, ended_at: datetime | None, detail: str | None
    ) -> None:
        self._journal.record_phase(
            self._settings.story_id,
            self._settings.subtask.card_id,
            PhaseRecord(phase.name, "deterministic", status, started_at, ended_at, detail),
        )


def _label(fn: object) -> str:
    return getattr(fn, "__name__", repr(fn))


def _skip_target(phase: Step, values: Mapping[str, Any]) -> str | None:
    if phase.when is None or phase.skip_to is None:
        return None
    kwargs = bind_arguments(phase.when, values, phase=phase.name, function=_label(phase.when))
    return phase.skip_to if phase.when(**kwargs) else None
```

- [ ] **Step 5: Run the first test to verify it passes**

Run: `timeout 300 uv run pytest tests/modules/workflow/application/services/test_step_runner.py -q`
Expected: 1 passed.

- [ ] **Step 6: Add the gate, error and busy tests**

Append to `tests/modules/workflow/application/services/test_step_runner.py`:

```python


def test_a_raising_gate_is_recorded_failed_with_its_error_text():
    later_calls = []

    def exploding(result):
        raise ValueError("gate blew up")

    def later(result):
        later_calls.append(result)

    rig = a_rig()
    outcome = rig.runner.run(Step("verify", lambda: {"ok": True}, gates=(exploding, later)), {})
    assert (outcome.ok, outcome.detail, later_calls) == (False, "ValueError: gate blew up", [])
    assert phase_rows(rig.journal) == [("verify", "started", None), ("verify", "failed", "ValueError: gate blew up")]


def test_a_busy_journal_error_from_the_step_propagates():
    busy = JournalBusy("the store stayed busy")

    def step():
        raise busy

    rig = a_rig()
    with pytest.raises(JournalBusy) as caught:
        rig.runner.run(Step("verify", step), {})
    assert caught.value is busy
    assert phase_rows(rig.journal) == [("verify", "started", None)]


BUSY = JournalBusy("the store stayed busy")


def busy_gate(result):
    raise BUSY


def busy_when(result):
    raise BUSY


@pytest.mark.parametrize("phase", [
    pytest.param(Step("verify", lambda: {}, gates=(busy_gate,)), id="from a gate"),
    pytest.param(Step("verify", lambda: {}, when=busy_when, skip_to="c"), id="from the predicate"),
])
def test_a_busy_journal_error_from_a_gate_or_the_predicate_propagates(phase):
    rig = a_rig()
    with pytest.raises(JournalBusy) as caught:
        rig.runner.run(phase, {})
    assert (caught.value is BUSY, phase_rows(rig.journal)) == (True, [("verify", "started", None)])


def test_a_non_mapping_gate_is_recorded_failed_as_an_engine_error():
    def chatty(result):
        return 3

    rig = a_rig()
    outcome = rig.runner.run(Step("a", lambda: {}, gates=(chatty,)), {})
    assert (outcome.ok, outcome.detail) == (False, NON_MAPPING_GATE)
    assert phase_rows(rig.journal)[-1] == ("a", "failed", NON_MAPPING_GATE)


def test_earlier_warnings_stay_when_a_later_gate_breaks():
    def first(result):
        return {"warn": "one"}

    def second(result):
        return {"warn": "two"}

    def exploding(result):
        raise OSError("disk went away")

    rig = a_rig()
    outcome = rig.runner.run(Step("a", lambda: {}, gates=(first, second, exploding)), {})
    assert (outcome.ok, outcome.detail, outcome.warnings) == (
        False, "OSError: disk went away", ["phase 'a' gate 'first' warned: one", "phase 'a' gate 'second' warned: two"])


def test_a_fail_verdict_is_recorded_with_its_message():
    def g(result):
        return {"k": "v"}

    rig = a_rig()
    outcome = rig.runner.run(Step("a", lambda: {}, gates=(g,)), {})
    assert (outcome.ok, outcome.detail, outcome.result) == (False, "phase 'a' gate 'g' failed: k=v", None)
    assert phase_rows(rig.journal)[-1] == ("a", "failed", "phase 'a' gate 'g' failed: k=v")


def test_warnings_before_a_failing_gate_stay_on_the_outcome():
    def first(result):
        return {"warn": "one"}

    def blocked(result):
        return {"k": "v"}

    rig = a_rig()
    outcome = rig.runner.run(Step("a", lambda: {}, gates=(first, blocked)), {})
    assert (outcome.ok, outcome.detail, outcome.warnings) == (
        False, "phase 'a' gate 'blocked' failed: k=v", ["phase 'a' gate 'first' warned: one"])


def test_a_broken_verdict_goes_through_the_catch_all():
    def gone(result):
        raise KeyError("gone")

    rig = a_rig()
    outcome = rig.runner.run(Step("a", lambda: {}, gates=(gone,)), {})
    assert (outcome.ok, outcome.detail) == (False, "KeyError: 'gone'")
    assert phase_rows(rig.journal)[-1] == ("a", "failed", "KeyError: 'gone'")


def test_a_warning_gate_passes_with_its_warning():
    def careful(result):
        return {"warn": "slow"}

    rig = a_rig()
    outcome = rig.runner.run(Step("a", lambda: {}, gates=(careful,)), {})
    assert (outcome.ok, outcome.warnings) == (True, ["phase 'a' gate 'careful' warned: slow"])
    assert phase_rows(rig.journal)[-1] == ("a", "done", None)


def test_a_step_returning_a_non_mapping_fails_with_the_engine_error():
    def step():
        return []

    rig = a_rig()
    outcome = rig.runner.run(Step("verify", step), {})
    assert (outcome.ok, outcome.detail) == (False, (
        "EngineError: phase 'verify', function 'step': returned list, but a deterministic phase must return a mapping: "
        "a gate or a later `when` would read anything else as closed and the run would branch wrongly"))


def test_an_unbindable_step_fails_before_it_is_called():
    called = []

    def step(missing):
        called.append(missing)
        return {}

    rig = a_rig()
    outcome = rig.runner.run(Step("verify", step), {})
    assert (outcome.ok, outcome.detail) == (False, (
        "EngineError: phase 'verify', function 'step', parameter 'missing': no value for a required parameter "
        "(available: nothing)"))
    assert (called, rig.disk.calls) == ([], [])


def test_a_callable_with_no_name_is_labelled_by_its_repr():
    def needs(missing, extra):
        return {}

    run = partial(needs, extra=1)
    rig = a_rig()
    outcome = rig.runner.run(Step("verify", run), {})
    assert outcome.detail == (
        f"EngineError: phase 'verify', function {repr(run)!r}, parameter 'missing': no value for a required parameter "
        "(available: nothing)")


def test_a_base_exception_from_the_step_propagates_unrecorded():
    class Halt(BaseException):
        pass

    def step():
        raise Halt()

    rig = a_rig()
    with pytest.raises(Halt):
        rig.runner.run(Step("verify", step), {})
    assert (phase_rows(rig.journal), rig.clock.reads) == ([("verify", "started", None)], 1)


def test_a_busy_started_write_stops_before_the_step():
    called = []
    rig = a_rig()
    rig.journal.record_phase.side_effect = JournalBusy("b")
    with pytest.raises(JournalBusy):
        rig.runner.run(Step("verify", lambda: called.append(1) or {}), {})
    assert called == []


def test_a_failing_done_write_propagates():
    rig = a_rig()
    rig.journal.record_phase.side_effect = [None, JournalBusy("b")]
    with pytest.raises(JournalBusy):
        rig.runner.run(Step("verify", lambda: {}), {})
```

- [ ] **Step 7: Run them**

Run: `timeout 300 uv run pytest tests/modules/workflow/application/services/test_step_runner.py -q`
Expected: 17 passed. (They pass on the Step 4 code; if one fails, the Step 4 code is wrong against §4.5 of the spec —
fix the code, not the test.)

- [ ] **Step 8: Add the `skip_to`, attempt folder and run id tests**

Append to `tests/modules/workflow/application/services/test_step_runner.py`:

```python


@pytest.mark.parametrize("answer, skip_to, declared, then, asked", [
    pytest.param(True, "c", True, "c", 1, id="a true when jumps to skip_to"),
    pytest.param(False, "c", True, None, 1, id="a false when falls through"),
    pytest.param(True, None, True, None, 0, id="a when with no skip_to is never asked"),
    pytest.param(True, "c", False, None, 0, id="a skip_to with no when does not jump"),
])
def test_skip_to(answer, skip_to, declared, then, asked):
    seen = []

    def when(result):
        seen.append(result)
        return answer

    rig = a_rig()
    outcome = rig.runner.run(Step("a", lambda: {"x": 1}, when=when if declared else None, skip_to=skip_to), {})
    assert (outcome.ok, outcome.skip_to, seen) == (True, then, [{"x": 1}] * asked)


def test_a_raising_predicate_is_recorded_failed():
    def when(result):
        raise RuntimeError("x")

    rig = a_rig()
    outcome = rig.runner.run(Step("a", lambda: {}, when=when, skip_to="c"), {})
    assert (outcome.ok, outcome.detail) == (False, "RuntimeError: x")
    assert phase_rows(rig.journal)[-1] == ("a", "failed", "RuntimeError: x")


def test_a_failed_outcome_carries_no_result_and_no_skip():
    def blocked(result):
        return {"k": "v"}

    rig = a_rig()
    outcome = rig.runner.run(Step("a", lambda: {"x": 1}, gates=(blocked,), when=lambda: True, skip_to="c"), {})
    assert (outcome.ok, outcome.result, outcome.skip_to) == (False, None, None)


def test_a_declaring_step_gets_a_fresh_attempt_folder_each_call():
    seen = []
    rig = a_rig()
    step = Step("verify", logging_step(seen))
    first, second = rig.runner.run(step, {}), rig.runner.run(step, {})
    assert (first.ok, second.ok, seen) == (True, True, [attempt(1), attempt(2)])
    assert {attempt(1), attempt(2)} <= rig.disk.folders


@pytest.mark.parametrize("run", [
    pytest.param(PLACE, id="with a run"),
    pytest.param(None, id="with no run"),
])
def test_no_attempt_folder_is_made_for_a_step_that_does_not_declare_log_dir(run):
    rig = a_rig(run)
    outcome = rig.runner.run(Step("verify", lambda: {}), {})
    assert (outcome.ok, rig.disk.calls) == (True, [])


def test_the_engines_log_dir_wins_over_args_and_the_table():
    seen = []
    rig = a_rig()
    rig.runner.run(Step("verify", logging_step(seen), args={"log_dir": "/elsewhere"}), {"log_dir": "/from-the-table"})
    assert seen == [attempt(1)]


def test_an_earlier_attempt_folder_is_never_reused():
    evidence = attempt(1) / "stdout.log"
    seen = []
    rig = a_rig(folders=[attempt(1)], files={evidence: b"the first run's evidence\n"})
    rig.runner.run(Step("verify", logging_step(seen)), {})
    assert (seen, rig.disk.files[evidence], rig.disk.writes) == ([attempt(2)], b"the first run's evidence\n", [])


def test_with_no_run_the_step_keeps_its_log_dir_default():
    seen = []
    rig = a_rig(None)
    outcome = rig.runner.run(Step("verify", logging_step(seen), args={"log_dir": "/elsewhere"}), {})
    assert (outcome.ok, seen) == (True, [None])
    assert phase_rows(rig.journal) == [("verify", "started", None), ("verify", "done", None)]


def test_with_no_run_a_declaring_step_touches_no_files():
    rig = a_rig(None)
    rig.runner.run(Step("verify", logging_step([])), {})
    assert rig.disk.calls == []


def test_an_attempt_folder_that_cannot_be_made_fails_the_phase():
    seen = []
    rig = a_rig(files={attempt(1): b"in the way"})
    outcome = rig.runner.run(Step("verify", logging_step(seen)), {})
    assert (outcome.ok, outcome.detail, seen) == (False, (
        f"EngineError: phase 'verify': cannot make the attempt folder {attempt(1)}: FileExistsError: [Errno 17] File "
        f"exists: '{attempt(1)}'"), [])
    assert phase_rows(rig.journal)[-1][:2] == ("verify", "failed")


def test_a_red_verify_leaves_its_logs_in_the_attempt_folder():
    runner = FakeCommandRunner([(["boom"], CommandResult(1, "7 passed\n", "E boom\n"))], directories=[WT])
    logs = FakeSuiteLogs([attempt(1)])
    rig = a_rig()
    step = Step("verify", VerifyService(runner, logs).run_suite, gates=(verification_passed_gate,))
    outcome = rig.runner.run(step, {"commands": ["boom"], "worktree": WT})
    assert (outcome.ok, phase_rows(rig.journal)[-1][:2]) == (False, ("verify", "failed"))
    assert logs.files[attempt(1) / "stdout.log"] == "==> boom (exit 1)\n7 passed\n"
    assert logs.files[attempt(1) / "stderr.log"] == "==> boom (exit 1)\nE boom\n"


def test_a_declaring_step_gets_the_runs_id():
    seen = []
    a_rig().runner.run(Step("verify", run_id_step(seen)), {})
    assert seen == [RUN_ID]


def test_the_engines_run_id_wins_over_args_and_the_table():
    seen = []
    outcome = a_rig().runner.run(Step("verify", run_id_step(seen), args={"run_id": "other"}), {"run_id": "from-the-table"})
    assert (outcome.ok, seen) == (True, [RUN_ID])


def test_with_no_run_the_step_keeps_its_run_id_default():
    seen = []
    outcome = a_rig(None).runner.run(Step("verify", run_id_step(seen), args={"run_id": "other"}), {"run_id": "from-the-table"})
    assert (outcome.ok, seen) == (True, [None])


def test_a_step_that_does_not_declare_run_id_is_called_without_it():
    seen = []

    def step(**kwargs):
        seen.append(kwargs)
        return {}

    def plain(card):
        seen.append({"card": card})
        return {}

    rig = a_rig()
    first = rig.runner.run(Step("verify", step), {"run_id": "from-the-table"})
    second = rig.runner.run(Step("verify", plain), {"run_id": "x", "card": CARD_ID})
    assert (first.ok, second.ok, seen) == (True, True, [{}, {"card": CARD_ID}])


def test_the_verify_step_hands_its_runner_the_run_and_card_ids():
    runner = FakeCommandRunner([(["uv"], CommandResult(0, "ok\n", ""))], directories=[WT])
    rig = a_rig()
    step = Step("verify", VerifyService(runner, FakeSuiteLogs([attempt(1)])).run_suite, gates=(verification_passed_gate,))
    outcome = rig.runner.run(step, {"commands": ["uv run pytest"], "worktree": WT, "card": CARD_ID})
    assert (outcome.ok, set(outcome.result)) == (True, {"passed", "verified", "detail"})
    assert runner.calls == [(["uv", "run", "pytest"], WT, {"UNLIT_RUN_ID": RUN_ID, "UNLIT_CARD_ID": CARD_ID})]
```

Note on `test_a_failed_outcome_carries_no_result_and_no_skip`: its `when` is `lambda: True` (no parameter), so binding
it needs nothing; the gate fails first, so `when` is never reached either way.

- [ ] **Step 9: Run them**

Run: `timeout 300 uv run pytest tests/modules/workflow/application/services/test_step_runner.py -q`
Expected: 37 passed. If the two verify tests disagree on the log header, read
`unlit/modules/workflow/application/logic/suite_report.py:38` (`log_section`) and `exit_label`; the expected strings are
`log_section("boom", 1, "7 passed\n")` and `log_section("boom", 1, "E boom\n")`.

- [ ] **Step 10: Add the subtask status tests**

Append to `tests/modules/workflow/application/services/test_step_runner.py`:

```python


def test_escalate_marks_the_summary_and_records_the_subtask():
    rig = a_rig()
    summary = SubtaskSummary(results={"a": 1}, warnings=["w"])
    returned = rig.runner.escalate(summary, "verify", "boom")
    assert returned is summary
    assert (summary.status, summary.failed_phase, summary.detail, summary.results, summary.warnings) == (
        "escalated", "verify", "boom", {"a": 1}, ["w"])
    assert rig.journal.record_subtask.call_args_list == [call(STORY_ID, SUBTASK, "escalated")]


def test_stop_marks_the_summary_and_leaves_failed_phase_alone():
    rig = a_rig()
    summary = SubtaskSummary(results={"a": 1}, warnings=["w"])
    returned = rig.runner.stop(summary, "integrate")
    assert returned is summary
    assert (summary.status, summary.before_phase, summary.detail, summary.failed_phase, summary.results) == (
        "stopped", "integrate", "stopped before integrate", None, {"a": 1})
    assert rig.journal.record_subtask.call_args_list == [call(STORY_ID, SUBTASK, "stopped")]


def test_record_status_records_the_subtask():
    rig = a_rig()
    rig.runner.record_status("done")
    assert rig.journal.record_subtask.call_args_list == [call(STORY_ID, SUBTASK, "done")]


def test_a_busy_subtask_write_propagates_after_the_summary_changed():
    rig = a_rig()
    rig.journal.record_subtask.side_effect = JournalBusy("b")
    summary = SubtaskSummary()
    with pytest.raises(JournalBusy):
        rig.runner.escalate(summary, "verify", "boom")
    assert summary.status == "escalated"
```

- [ ] **Step 11: Run them**

Run: `timeout 300 uv run pytest tests/modules/workflow/application/services/test_step_runner.py -q`
Expected: 41 passed.

- [ ] **Step 12: Run the three gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `xarch` reports `record_status` as a `pass-through` (it should not: it adds two arguments),
or `StepJournal` under `dead-code` (it should not: `step_runner.py` names it), follow the `fix:` line, or stop and say
so if the fix would loosen a rule.

- [ ] **Step 13: Commit**

```bash
git add unlit/modules/workflow/application/ports/step_journal.py unlit/modules/workflow/application/services/step_runner.py \
  tests/modules/workflow/application/services/test_step_runner.py
git commit -m "feat(workflow): StepRunnerService runs, judges and records one deterministic step; StepJournal

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 4: `RunstoreJournal`, the `StepJournal` adapter over `runstore`

**Files:**
- Create: `unlit/modules/workflow/adapters/runstore_journal.py`
- Test: `tests/modules/workflow/adapters/test_runstore_journal.py`

**Interfaces:**
- Consumes: from Task 1 (`unlit.modules.runstore.contract`): `PhaseEntry`, `SubtaskEntry`, `RecordPhase(story_id,
  card_id, phase)`, `RecordSubtask(story_id, subtask)`, `Recorded`, `RecordRefused(kind, message)`, `RecordPhaseResult`,
  `RecordSubtaskResult`; from Task 3: the `StepJournal` methods it satisfies; `PhaseRecord`, `SubtaskFacts`,
  `SubtaskStatus`, `EngineError`, `JournalBusy`.
- Produces: `RunstoreJournal(runstore: _Runstore)` with `record_phase(story_id: str, card_id: str, phase: PhaseRecord)
  -> None` and `record_subtask(story_id: str, subtask: SubtaskFacts, status: SubtaskStatus) -> None`. Nothing composes
  it yet (03.4.6.7 does).

- [ ] **Step 1: Check the placement**

Run: `uv run xarch where unlit/modules/workflow/adapters/runstore_journal.py`
Expected: `adapters/` of `workflow`, may import any module's `contract/`, unit tier.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/workflow/adapters/test_runstore_journal.py`:

```python
"""Unit: `RunstoreJournal` turns each write into a `runstore` command and its result into the port's answer."""
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from unlit.modules.runstore.contract import PhaseEntry, Recorded, RecordPhase, RecordRefused, RecordSubtask, SubtaskEntry
from unlit.modules.workflow.adapters.runstore_journal import RunstoreJournal
from unlit.modules.workflow.domain.errors import EngineError, JournalBusy
from unlit.modules.workflow.domain.journal import PhaseRecord

AT = datetime(2026, 9, 30, tzinfo=UTC)
BRANCH = "m13/task-add-gateverdict-and-the-4957ac74"


@dataclass(frozen=True)
class Subtask:
    card_id: str
    branch: str
    base_branch: str
    worktree_path: Path | None


@dataclass
class StubRunstore:
    """Answers every command with `answer`; keeps each command sent."""

    answer: object
    sent: list[object] = field(default_factory=list)

    def record_phase(self, cmd):
        self.sent.append(cmd)
        return self.answer

    def record_subtask(self, cmd):
        self.sent.append(cmd)
        return self.answer


WRITES = [
    pytest.param(lambda journal: journal.record_phase(
        "223f9973", "4957ac74", PhaseRecord("verify", "deterministic", "started", AT, None, None)), id="a phase"),
    pytest.param(lambda journal: journal.record_subtask(
        "223f9973", Subtask("4957ac74", BRANCH, "m13/story-base", None), "done"), id="a subtask"),
]


def test_record_phase_sends_the_phase():
    runstore = StubRunstore(Recorded())
    phase = PhaseRecord("verify", "deterministic", "failed", AT, AT + timedelta(seconds=5), "boom")
    RunstoreJournal(runstore).record_phase("223f9973", "4957ac74", phase)
    assert runstore.sent == [RecordPhase("223f9973", "4957ac74", PhaseEntry(
        "verify", "deterministic", "failed", AT, AT + timedelta(seconds=5), "boom"))]


@pytest.mark.parametrize("worktree", [
    pytest.param(Path("/w"), id="with a worktree"),
    pytest.param(None, id="before there is a worktree"),
])
def test_record_subtask_sends_the_subtask_with_its_status(worktree):
    runstore = StubRunstore(Recorded())
    RunstoreJournal(runstore).record_subtask("223f9973", Subtask("4957ac74", BRANCH, "m13/story-base", worktree), "escalated")
    assert runstore.sent == [RecordSubtask("223f9973", SubtaskEntry("4957ac74", BRANCH, "m13/story-base", "escalated", worktree))]


@pytest.mark.parametrize("write", WRITES)
def test_a_recorded_write_returns_nothing(write):
    assert write(RunstoreJournal(StubRunstore(Recorded()))) is None


@pytest.mark.parametrize("write", WRITES)
def test_a_busy_refusal_is_journal_busy(write):
    with pytest.raises(JournalBusy) as caught:
        write(RunstoreJournal(StubRunstore(RecordRefused("StoreBusyError", "m"))))
    assert str(caught.value) == "m"


@pytest.mark.parametrize("write", WRITES)
def test_any_other_refusal_is_an_engine_error(write):
    with pytest.raises(EngineError) as caught:
        write(RunstoreJournal(StubRunstore(RecordRefused("NoRunOpenError", "n"))))
    assert (str(caught.value), caught.value.phase, caught.value.function, caught.value.parameter) == (
        "the run journal refused the write: NoRunOpenError: n", None, None, None)
```

- [ ] **Step 3: Run them to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/workflow/adapters/test_runstore_journal.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.workflow.adapters.runstore_journal'`.

- [ ] **Step 4: Write the adapter**

Create `unlit/modules/workflow/adapters/runstore_journal.py`:

```python
from typing import Protocol

from unlit.modules.runstore.contract import (
    PhaseEntry,
    RecordPhase,
    RecordPhaseResult,
    RecordRefused,
    RecordSubtask,
    RecordSubtaskResult,
    SubtaskEntry,
)
from unlit.modules.workflow.domain.errors import EngineError, JournalBusy
from unlit.modules.workflow.domain.journal import PhaseRecord
from unlit.modules.workflow.domain.subtask import SubtaskFacts
from unlit.modules.workflow.domain.subtask_summary import SubtaskStatus


class _Runstore(Protocol):
    def record_phase(self, cmd: RecordPhase) -> RecordPhaseResult: ...

    def record_subtask(self, cmd: RecordSubtask) -> RecordSubtaskResult: ...


class RunstoreJournal:
    """`StepJournal` over the run store: each write is a `runstore` command, and a refusal is raised."""

    def __init__(self, runstore: _Runstore) -> None:
        self._runstore = runstore

    def record_phase(self, story_id: str, card_id: str, phase: PhaseRecord) -> None:
        """Record `phase` of `card_id` in `story_id`. `JournalBusy` with the store's text when the store gave up after
        its retries; `EngineError` naming the refusal for any other."""
        entry = PhaseEntry(phase.name, phase.kind, phase.status, phase.started_at, phase.ended_at, phase.detail)
        _settle(self._runstore.record_phase(RecordPhase(story_id, card_id, entry)))

    def record_subtask(self, story_id: str, subtask: SubtaskFacts, status: SubtaskStatus) -> None:
        """Record `subtask` of `story_id` with `status`. `JournalBusy` with the store's text when the store gave up
        after its retries; `EngineError` naming the refusal for any other."""
        entry = SubtaskEntry(subtask.card_id, subtask.branch, subtask.base_branch, status, subtask.worktree_path)
        _settle(self._runstore.record_subtask(RecordSubtask(story_id, entry)))


def _settle(result: RecordPhaseResult | RecordSubtaskResult) -> None:
    if not isinstance(result, RecordRefused):
        return
    if result.kind == "StoreBusyError":
        raise JournalBusy(result.message)
    raise EngineError(f"the run journal refused the write: {result.kind}: {result.message}")
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/workflow/adapters/test_runstore_journal.py -q`
Expected: 9 passed.

- [ ] **Step 6: Run the three gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/workflow/adapters/runstore_journal.py tests/modules/workflow/adapters/test_runstore_journal.py
git commit -m "feat(workflow): RunstoreJournal records steps and subtasks through runstore's RecordPhase and RecordSubtask

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 5: the deviation and the test map

**Files:**
- Modify: `docs/project/engine-deviations.md` (append a section at the end)
- Modify: `docs/project/engine-test-map/test_walk.md` (Findings, "Where each name went", the 17 `left` rows, `## Added`)

**Interfaces:**
- Consumes: the test names of Tasks 2-4 (exact, as written above); the short hash of Task 3's commit.
- Produces: nothing code reads; the meta-tests `tests/architecture/test_map_rows_name_real_tests.py` and
  `tests/architecture/test_findings_name_their_closing.py` check it.

- [ ] **Step 1: Find the commit hash**

Run: `git log --format=%h -1 -- unlit/modules/workflow/application/services/step_runner.py`
Expected: one short hash; call it `<HASH>` below and write the real value.

- [ ] **Step 2: Append the deviation**

Append to the end of `docs/project/engine-deviations.md` (one blank line before the heading):

```markdown

## A step's attempt folder that cannot be made is an `EngineError`

- **`am`.** `_with_log_dir` calls `paths.attempt_dir`, whose `OSError` is caught by `run_one_step`'s catch-all and
  recorded as `"<OSError class>: <text>"` (for example `"FileExistsError: ..."`).
- **`unlit`.** The folder is made by `AttemptService.open_attempt`, the agent runner's own
  (`unlit/modules/workflow/application/services/attempt_service.py`), which raises `EngineError` naming the phase and the
  folder, from the `OSError`; `StepRunnerService.run` records the phase `failed` with `"EngineError: phase '<p>': cannot
  make the attempt folder <path>: <class>: <text>"`. Same outcome (`failed`, the step not called), a more specific
  text, and one numbering rule for both phase kinds.
- **Differs from.** `am`'s `runtime/walk.py:441-446`; no `am` test covers it. The `unlit` pin is
  `tests/modules/workflow/application/services/test_step_runner.py::test_an_attempt_folder_that_cannot_be_made_fails_the_phase`.
- **Commit.** `<HASH>`.
- **Milestone 5.** The replay need expect nothing: no recording holds a step whose attempt folder could not be made.
```

- [ ] **Step 3: Rewrite the Findings of `test_walk.md`**

In `docs/project/engine-test-map/test_walk.md`, replace Finding 1 (the two lines starting `1. \`run_one_step\` and its
attempt directory`) with:

```markdown
1. `run_one_step`, its attempt folder and its `log_dir`/`run_id` binding are proved by `R`. `StepRunnerService` has no
   caller yet. Closed by card `e12a99f9` (03.4.6.7).
```

and append after Finding 4 (after its line `Milestone 5 (the \`runs\` caller passes its record).`):

```markdown
5. The real recording path (`RunstoreJournal` → `RunstoreController` → `JournalService` → `StoreRunJournal` →
   `DbRunStore`) is proved link by link, not end to end: nothing composes a leased store yet. Milestone 5.
```

- [ ] **Step 4: Rewrite "Where each name went"**

Replace the last row of that table (the one starting `| \`_utcnow\`, \`Clock\`, \`AgentPhaseRunner\``) with:

```markdown
| `_utcnow`, `Clock` | `unlit.kernel.time.Clock`, injected |
| `AgentPhaseRunner` | not carried: `AgentRunnerService.run` is the call; the engine-entry card names what it hands the tools |
| `_Outcome` | `StepOutcome`, `unlit/modules/workflow/domain/step_run.py` |
| `_GateFailed`, `_render_error`, `_label`, `_skip_target`, `_record_phase` | inside `StepRunnerService.run`, `unlit/modules/workflow/application/services/step_runner.py` |
| `LOG_DIR_PARAMETER`, `RUN_ID_PARAMETER` | `unlit/modules/workflow/domain/step_run.py` |
| `_with_log_dir`, `_with_run_id` | `with_engine_value`, `unlit/modules/workflow/application/logic/engine_arguments.py`, with the folder from `AttemptService.open_attempt` |
| `run_one_step` | `StepRunnerService.run` |
| `_record_subtask_status`, `_escalate`, `_stop` | `StepRunnerService.record_status`, `.escalate`, `.stop` |
| the `Store` | the `StepJournal` port, `unlit/modules/workflow/application/ports/step_journal.py`, with the `RunstoreJournal` adapter over `runstore`'s `RecordPhase`/`RecordSubtask` |
```

- [ ] **Step 5: Define the alias `R` and replace the 17 `left` rows**

Replace the sentence under `## Tests`:

```markdown
`G` is `tests/modules/workflow/application/services/test_gate_evaluation.py`; `B` is
`tests/modules/workflow/application/logic/test_binding.py`.
```

with:

```markdown
`G` is `tests/modules/workflow/application/services/test_gate_evaluation.py`; `B` is
`tests/modules/workflow/application/logic/test_binding.py`; `R` is
`tests/modules/workflow/application/services/test_step_runner.py`.
```

Then replace each row whose note is `card ce03275f (03.4.6.4)`, in place (keep the table's order), by its row below
(17 rows; afterwards `grep -c "ce03275f" docs/project/engine-test-map/test_walk.md` must print `1`, the header line):

```markdown
| `test_run_one_step_records_a_raising_gate_as_failed_with_the_error_text:107` | moved | `R::test_a_raising_gate_is_recorded_failed_with_its_error_text` | |
| `test_run_one_step_lets_a_busy_store_error_from_the_step_propagate:128` | reshaped | `R::test_a_busy_journal_error_from_the_step_propagates` | `StoreBusyError` is the port's `JournalBusy` |
| `test_run_one_step_records_a_non_mapping_gate_as_failed_engine_error:141` | moved | `R::test_a_non_mapping_gate_is_recorded_failed_as_an_engine_error` | |
| `test_run_one_step_keeps_earlier_warnings_when_a_later_gate_breaks:159` | moved | `R::test_earlier_warnings_stay_when_a_later_gate_breaks` | |
| `test_run_one_step_records_a_fail_verdict_with_its_message:354` | reshaped | `R::test_a_fail_verdict_is_recorded_with_its_message` | a real failing gate instead of a patched evaluator |
| `test_run_one_step_sends_a_broken_verdict_through_the_catch_all:371` | reshaped | `R::test_a_broken_verdict_goes_through_the_catch_all` | a real raising gate instead of a patched evaluator |
| `test_run_one_step_hands_a_declaring_step_a_fresh_attempt_dir_each_call:436` | reshaped | `R::test_a_declaring_step_gets_a_fresh_attempt_folder_each_call` | folders in a fake |
| `test_run_one_step_creates_no_attempt_dir_for_a_step_that_does_not_declare_log_dir:449` | reshaped | `R::test_no_attempt_folder_is_made_for_a_step_that_does_not_declare_log_dir` | with and without a run |
| `test_the_engines_log_dir_overrides_document_args_and_the_binding_table:458` | moved | `R::test_the_engines_log_dir_wins_over_args_and_the_table` | |
| `test_run_one_step_never_overwrites_an_earlier_attempt_directory:467` | reshaped | `R::test_an_earlier_attempt_folder_is_never_reused` | folders in a fake |
| `test_a_store_with_no_run_id_leaves_the_steps_default:489` | reshaped | `R::test_with_no_run_the_step_keeps_its_log_dir_default` | no run is `StepSettings.run = None` |
| `test_a_red_verify_through_run_one_step_leaves_its_logs_under_the_run_dir:506` | reshaped | `R::test_a_red_verify_leaves_its_logs_in_the_attempt_folder` | fake runner and logs; the real process is `VerifyService`'s and its adapters' tests' |
| `test_run_one_step_hands_a_declaring_step_the_stores_run_id:548` | moved | `R::test_a_declaring_step_gets_the_runs_id` | |
| `test_the_engines_run_id_overrides_document_args_and_the_binding_table:558` | moved | `R::test_the_engines_run_id_wins_over_args_and_the_table` | |
| `test_a_store_with_no_run_id_leaves_the_steps_run_id_default:570` | reshaped | `R::test_with_no_run_the_step_keeps_its_run_id_default` | no run is `StepSettings.run = None` |
| `test_a_step_that_does_not_declare_run_id_is_called_without_it:587` | moved | `R::test_a_step_that_does_not_declare_run_id_is_called_without_it` | |
| `test_the_real_verify_step_hands_its_runner_the_walks_run_and_card_ids:608` | reshaped | `R::test_the_verify_step_hands_its_runner_the_run_and_card_ids` | `UNLIT_RUN_ID`/`UNLIT_CARD_ID`; a fake runner |
```

- [ ] **Step 6: Extend `## Added`**

Replace its alias sentence:

```markdown
`S` is `tests/modules/workflow/application/logic/test_subtask_context.py`; `D` is
`tests/modules/workflow/application/logic/test_document_paths.py`; `U` is
`tests/modules/workflow/domain/test_subtask_summary.py`.
```

with:

```markdown
`S` is `tests/modules/workflow/application/logic/test_subtask_context.py`; `D` is
`tests/modules/workflow/application/logic/test_document_paths.py`; `U` is
`tests/modules/workflow/domain/test_subtask_summary.py`; `E` is
`tests/modules/workflow/application/logic/test_engine_arguments.py`; `P` is
`tests/modules/workflow/domain/test_step_run.py`; `J` is `tests/modules/workflow/adapters/test_runstore_journal.py`.
```

and append these rows at the end of the `## Added` table:

```markdown
| — | added | `R::test_a_clean_step_is_recorded_started_then_done` | the two records whole; the clock read twice |
| — | added | `R::test_a_busy_journal_error_from_a_gate_or_the_predicate_propagates` | |
| — | added | `R::test_warnings_before_a_failing_gate_stay_on_the_outcome` | |
| — | added | `R::test_a_warning_gate_passes_with_its_warning` | |
| — | added | `R::test_a_step_returning_a_non_mapping_fails_with_the_engine_error` | the whole text |
| — | added | `R::test_an_unbindable_step_fails_before_it_is_called` | no folder made |
| — | added | `R::test_a_callable_with_no_name_is_labelled_by_its_repr` | a `functools.partial` |
| — | added | `R::test_skip_to` | a table: true, false, no `skip_to`, no `when` |
| — | added | `R::test_a_raising_predicate_is_recorded_failed` | |
| — | added | `R::test_a_failed_outcome_carries_no_result_and_no_skip` | |
| — | added | `R::test_with_no_run_a_declaring_step_touches_no_files` | |
| — | added | `R::test_an_attempt_folder_that_cannot_be_made_fails_the_phase` | a deviation (engine-deviations.md) |
| — | added | `R::test_a_base_exception_from_the_step_propagates_unrecorded` | |
| — | added | `R::test_a_busy_started_write_stops_before_the_step` | |
| — | added | `R::test_a_failing_done_write_propagates` | |
| — | added | `R::test_escalate_marks_the_summary_and_records_the_subtask` | |
| — | added | `R::test_stop_marks_the_summary_and_leaves_failed_phase_alone` | |
| — | added | `R::test_record_status_records_the_subtask` | |
| — | added | `R::test_a_busy_subtask_write_propagates_after_the_summary_changed` | |
| — | added | `E::test_with_engine_value` | a table; the input is unchanged and the step never called |
| — | added | `P::test_a_run_place_refuses_an_empty_run_id` | |
| — | added | `P::test_a_run_place_keeps_its_id_and_folder` | |
| — | added | `P::test_a_step_outcome_defaults` | |
| — | added | `P::test_each_outcome_has_its_own_warnings` | |
| — | added | `P::test_the_engine_parameter_names` | |
| — | added | `J::test_record_phase_sends_the_phase` | |
| — | added | `J::test_record_subtask_sends_the_subtask_with_its_status` | with and without a worktree |
| — | added | `J::test_a_recorded_write_returns_nothing` | both writes |
| — | added | `J::test_a_busy_refusal_is_journal_busy` | both writes |
| — | added | `J::test_any_other_refusal_is_an_engine_error` | both writes |
```

- [ ] **Step 7: Run the map meta-tests**

Run: `timeout 300 uv run pytest tests/architecture -q`
Expected: all pass. A failure names the row or Finding at fault: fix the map, not the meta-test.

- [ ] **Step 8: Run the three gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 9: Commit**

```bash
git add docs/project/engine-deviations.md docs/project/engine-test-map/test_walk.md
git commit -m "docs: map run_one_step's tests to StepRunnerService; record the attempt folder deviation

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

- [ ] **Step 10: Final report**

The report says: `StepRunnerService`, `StepJournal`, `RunstoreJournal` landed; `runstore` gained `RecordPhase` and
`RecordSubtask` (contract with `PhaseEntry`/`SubtaskEntry`, controller, `JournalService`, the `RunJournal` port,
`StoreRunJournal`, `ClosedRunJournal`, the app wired with `ClosedRunJournal`); `RecordAttempt` is left to 03.4.6.7; and
the shape departure of "Where this plan departs from the spec" item 1 (nested entries, forced by `no-twins`).
<!-- task-pipeline: validated -->
