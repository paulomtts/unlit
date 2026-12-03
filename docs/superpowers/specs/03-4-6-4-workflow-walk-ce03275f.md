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
