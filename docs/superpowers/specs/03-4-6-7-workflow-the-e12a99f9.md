# 03.4.6.7 workflow: the engine, running one subtask

Card `e12a99f9`, story S6 (the runtime) of phase 03 milestone 4. The seventh of the story's eight cards; it follows
`5334e07d` (03.4.6.6, compile) and precedes `6215a331` (03.4.6.8, the engine's loop, resume and exactly-once).

Parent designs, read first:

- `docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md` (the **milestone design**). Sections 3 to
  7 bind this card: §2 l. 35 (`runtime/... engine` is brought over, with `test_engine` 91); §3 l. 55-56 (pure rules go
  to `application/logic/` or `domain/`); §3 l. 57-65 (what touches the world is behind a port); §3 l. 66 (sequences are
  services); §3 l. 69-73 (`pygents` only in `workflow/adapters/`; the agent loop *is* pygents, so it is an adapter
  "behind a port the controller's use case calls"); §3 l. 74-75 (a port lands in the card whose code first uses it);
  §3 l. 76-78 and §8 l. 154-155 (the controller gains the use case "walk a subtask" with S6, a contract command and
  result, every failure a result variant, nothing wired into `cli/`); §6 l. 113-124 (fake harness, real `pygents`; no
  test waits on the wall clock; a defect is fixed and recorded); §7 l. 126-136 (tests reshaped; one map per `am` test
  file; findings end with their closing; seam cases replayed by the card of each step).
- `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (the **phase design**): §5 l. 112-116 (the engine
  speaks as `unlit`; no other word changes); §6 l. 121-139 (modules reach each other only through a contract; pure code,
  ports, services); §6 l. 160-161 (a split of a large file may move code, never change what it does); §7 l. 176-199
  (tests reshaped to the tier rules, the test map, no test reaches a private name).
- `CLAUDE.md`, `AGENTS.md`, `docs/project/testing.md`, `docs/project/engine-test-map/README.md` (map format),
  `docs/project/engine-test-map/test_compile.md` (a model map), `docs/project/engine-deviations.md` (section style),
  `docs/superpowers/specs/03-4-6-6-workflow-5334e07d.md` (how compile reaches the run through `RunDeps`).

The `am` source is the pinned checkout `/home/mtts/Code/agent-manager-pin` (commit `74cc2a0`):
`src/agent_manager/runtime/engine.py` (394 lines), `tests/test_engine.py` (91 test functions),
`tests/runtime/test_engine_registry.py` (rows 1-5), `tests/runtime/test_checkpoint.py` (the rows left to this card),
`tests/runtime/test_stop_bridge.py:103`. Read them; never edit them, never import them.

## 1. What this card delivers, and the split with card 6215a331

The card names `engine.py` lines 1-260 (`CheckpointMismatch`, `pending_phase`, `kept_commands`, `run_subtask`,
`run_subtask_async`, `_worktree_kept`) and leaves `_run`, `_collect`, `_forget` (l. 303-394) to card `6215a331`. But
`run_subtask_async` ends in `return await _run(agent, deps)` inside `try: ... finally: _forget(agent.name)`: the entry
cannot walk a subtask without the loop, and a stub loop would change what the code does (phase design §6 l. 160-161).

**Call (for the maintainer to overrule):** this card brings **all of `engine.py`'s code**, including `_run`,
`_collect` and `_forget`, with one test per branch of the loop (§5.1). Card `6215a331` keeps what its own text names
beyond the code: the rest of `tests/test_engine.py`'s rows (those marked `left` with `card 03.4.6.8` in §6.1),
`tests/runtime/test_resume.py` (36), `tests/runtime/test_exactly_once.py` (15), and the walk of a whole subtask through
`TASK` against a fake launcher and the real `pygents`. If it finds a defect in the loop it fixes it there.

In `unlit` the engine becomes:

1. **`CheckpointMismatch`**, a domain error (§4.1).
2. **`SavedCheckpoint`**, the domain value a resume continues from: `am`'s `store.checkpoints.Checkpoint` (§4.2).
3. **`kept_commands`** as `SavedCheckpoint.kept_commands()`, and the pool's two reserved item ids moved to `domain/`
   (§4.2). `pending_phase` is the existing `NextTurn.of(state)` (`domain/checkpoint.py:21`); nothing new.
4. **`WalkPlan`**, the domain value the service hands the engine port (§4.3).
5. **The port `SubtaskEngine`** (`application/ports/subtask_engine.py`), its fake `FakeSubtaskEngine` and the port
   test (§4.4).
6. **The adapter `PygentsEngine`** (`adapters/pygents_engine.py`): the agent build, seed, first turn, the loop
   (`_run`), `_collect`, `forget` (§4.5).
7. **`WalkService`** (`application/services/walk_service.py`): the binding, the reserved-key refusal, the document
   paths, the digest check, the worktree check of a resume (`_worktree_kept`), and the assembly of `RunDeps` from the
   module's services (§4.6).
8. **The workflow module's controller and contract**, created by this card (both files are empty today):
   `WorkflowController.walk_subtask(WalkSubtask) -> WalkSubtaskResult` (§4.7), with `domain/published.py`.
9. **Documents**: the new map `test_engine.md`, the findings and rows other maps left to this card, the README, two
   deviation sections (§6).

No `cli/` command and no `bootstrap/` wiring: `run`, `resume` and the composition root are milestone 5.

### Placement (checked with `uv run xarch where`)

| Path | Part | Test (tier) |
|---|---|---|
| `unlit/modules/workflow/domain/errors.py` (`CheckpointMismatch`) | `domain/` | `tests/modules/workflow/domain/test_errors.py` (unit) |
| `unlit/modules/workflow/domain/checkpoint.py` (`SavedCheckpoint`) | `domain/` | `tests/modules/workflow/domain/test_checkpoint.py` (unit) |
| `unlit/modules/workflow/domain/context_codec.py` (`SUBTASK`, `SKIPPED` moved here) | `domain/` | existing |
| `unlit/modules/workflow/domain/walk_plan.py` (new, `WalkPlan`) | `domain/` | `tests/modules/workflow/domain/test_walk_plan.py` (unit) |
| `unlit/modules/workflow/domain/published.py` (new) | `domain/` | `tests/modules/workflow/domain/test_published.py` (unit) |
| `unlit/modules/workflow/application/ports/subtask_engine.py` (new) | `application/ports/` | `tests/modules/workflow/application/ports/test_subtask_engine.py` (integration) |
| `tests/fakes/fake_subtask_engine.py` (new) | fakes | through the port test |
| `unlit/modules/workflow/adapters/pygents_engine.py` (new) | `adapters/`; `pygents` allowed | `tests/modules/workflow/adapters/test_pygents_engine.py` (unit) |
| `unlit/modules/workflow/application/logic/resume.py` (new) | `application/logic/` | `tests/modules/workflow/application/logic/test_resume.py` (unit) |
| `unlit/modules/workflow/application/services/walk_service.py` (new) | `application/services/` | through the use case test (integration) |
| `unlit/modules/workflow/application/controller.py` | controller | `tests/modules/workflow/application/test_walk_subtask.py` (integration) |
| `unlit/modules/workflow/contract/{__init__,commands,results}.py` | `contract/`; no library, no `typing.Any` | `tests/modules/workflow/contract/test_commands.py`, `test_results.py` (integration) |
| `tests/modules/workflow/application/helpers.py` (new) | test helper, not a test | builds the controller over fakes, as `tests/modules/harness/application/helpers.py` does |

The implementer runs `uv run xarch where <path>` before creating each file and follows it where it disagrees.

## 2. Out of scope

- The rows of `tests/test_engine.py` marked `left` for `card 03.4.6.8` in §6.1 (the stop matrix, the busy-store
  matrix beyond one row, the TASK walks with an agent registry, the clock rows), `tests/runtime/test_resume.py`,
  `tests/runtime/test_exactly_once.py`, `test_stop_bridge.md`'s rows for card 03.4.6.8, and `test_cancellation.md`:
  card `6215a331`.
- The `INTEGRATE` workflow end to end over a real git conflict (`test_integrate_workflow.md`): card `6215a331` (§6.3).
- The integrate-workflow and write-and-rollup use cases of the controller: not this card's (milestone design §8
  l. 154-155); `WalkSubtask` with `workflow="integrate"` walks `INTEGRATE` but adds no merge-specific behaviour.
- Composing the controller in `bootstrap/` with `RunstoreJournal`, `SystemClock`, the harness launcher and the real git
  adapter, and the command that calls it: milestone 5.
- `am`'s `RunConfig`, `Store`, `models.SubtaskRun`: not brought; `runs` passes its own record as `SubtaskFacts`.
- The steps' seam recording: the engine brings no step (no `call` of `steps.json` names it), so no `steps_seam_*.md`.
- Any change to `WorkflowCompiler`, `CheckpointHooks`, `CheckpointService`, `StepRunnerService`, `AgentRunnerService`,
  `ThreadBridge`, `PoolCodec`'s behaviour: called as they are.

## 3. The words

No string this card adds names `am`, `brd`, `AM_` or `am-key:`. The carried messages stay word for word (the only
`am` wording changes are none: no message of `engine.py` names `am`):

- reserved keys: `"extra_context supplies {keys}, which the engine owns (reserved: {all})"`, `{keys}` the sorted
  offending keys each `repr`'d and joined by `", "`, `{all}` `RESERVED_CONTEXT_KEYS` joined by `", "`;
- mismatch: `"checkpoint {card_id}#{seq} was saved under digest {saved}, but workflow {name!r} has digest {digest}"`;
- worktree, re-added: `"{label}: worktree {path} was missing and was added again for branch '{branch}'; resuming at
  '{phase}'"`;
- worktree, branch gone: `"{label} was not resumed (worktree {path} is missing and branch '{branch}' no longer
  exists); starting from the first phase"`;
- worktree, ensure failed: `"{label} was not resumed (worktree {path} is missing and could not be added again:
  {Class}: {text}); starting from the first phase"`;
- `{label}` is `"checkpoint #{seq} of run {run_id}"`.

## 4. Behaviour

### 4.1 `CheckpointMismatch` (domain error)

`class CheckpointMismatch(Exception)` in `domain/errors.py`: a checkpoint saved under another digest of the workflow
asked to resume it. `str(error)` is the message it was given. Docstring: the contract only.

### 4.2 `SavedCheckpoint`, `kept_commands`, the reserved item ids

`SUBTASK = "subtask"` and `SKIPPED = "skipped"` move from `adapters/pool_codec.py` to `domain/context_codec.py` (same
names, same docstrings); `pool_codec.py` imports them from there, so `PoolCodec` and every existing importer of
`pool_codec.SUBTASK`/`SKIPPED` keep working unchanged.

`SavedCheckpoint` (frozen dataclass, `domain/checkpoint.py`): `run_id: str`, `card_id: str`, `seq: int`,
`checkpoint: CheckpointRecord`. Docstring: one checkpoint as the run's store holds it, the run and card it belongs to
and its sequence number.

- `kept_commands(self) -> list[str] | None`: in `checkpoint.agent["context_pool"]["items"]`, the first item whose `id`
  is `SUBTASK`; its `content["commands"]` as a new list when it is a list; `None` when there is no pool, no items, no
  such item, a content that is not a mapping, no `commands`, or `commands` that is not a list. Never raises on a
  malformed state. Reads nothing else.

`pending_phase` is not added: `NextTurn.of(record.agent)` already answers it (the turn in flight, else the queue head,
else `None`). If `xarch check --strict` lists `kept_commands` as a name only the tests use, the implementer stops and
says so (its caller is milestone 5's resume report) rather than loosening a guard.

### 4.3 `WalkPlan` (domain value)

`WalkPlan` (frozen dataclass, `domain/walk_plan.py`): what the engine needs to walk one subtask.

- `deps: RunDeps`: the run's dependencies, every field set by the service (§4.6), `compiled` `None`.
- `binding: Mapping[str, Any]`: the seed binding table.
- `agent_name: str`: `"{run_id}:{card_id}"`.
- `saved_agent: Mapping[str, Any] | None`: the saved `Agent.to_dict()` to continue from; `None` for a fresh walk.
- `stale_name: str | None`: a name to free before the agent is built (the saved agent's `name`, also when the resume
  was declined); `None` for a fresh walk.
- `launcher_timeout: Callable[[str], float] | None`: the run's launcher seconds for an agent phase, by name.

### 4.4 The port `SubtaskEngine`

`application/ports/subtask_engine.py`:

```python
class SubtaskEngine(Protocol):
    def walk(self, plan: WalkPlan) -> SubtaskSummary:
        """Walk `plan.deps.workflow` for `plan.deps.subtask` to an end and return the summary. ..."""
```

Docstring contract (the adapter's §4.5, stated as the caller may rely on it): returns `done`, `escalated` or `stopped`;
raises `EngineError` (a wiring or workflow fault: nothing more recorded) and `JournalBusy` (after triggering
`plan.deps.stop` with the story id when it is set); a `BaseException` that is not an `Exception` propagates.

`tests/fakes/fake_subtask_engine.py`, `FakeSubtaskEngine(answer: SubtaskSummary | Exception | None = None)`: `walk`
appends the plan to `self.plans` and returns `answer` (a new `SubtaskSummary()` when `None`) or raises it.
Port test (`test_subtask_engine.py`, one table): by default a clean `done` summary and the plan recorded; a scripted
summary returned as is; a scripted error raised, the plan still recorded.

### 4.5 The adapter `PygentsEngine`

`adapters/pygents_engine.py`, a class implementing `SubtaskEngine`. Importing it imports `checkpoint_hooks` (so the
hooks are registered) and `workflow_compiler`.

**`walk(plan) -> SubtaskSummary`**: `asyncio.run` of the walk below on the calling thread. A caller that runs an event
loop calls it from a worker thread (deviation, §6.4).

The walk, in order:

1. `compiled = WorkflowCompiler.compile_workflow(deps.workflow, launcher_timeout=plan.launcher_timeout)`;
   `deps.compiled = compiled`.
2. When `plan.stale_name` is set, `forget(plan.stale_name)`.
3. Fresh (`saved_agent is None`): `Agent(plan.agent_name, deps.workflow.name, [compiled.agent_phase,
   compiled.step_phase], context_pool=ContextPool(), context_queue=ContextQueue(limit=10), tags=["subtask"])`; then
   inside the `try` of step 5, `await agent.context_pool.add(PoolCodec.seed_item(plan.binding))` and `await
   agent.put(compiled.first_turn(deps.turn_allowance))`.
   Resume: `agent = Agent.from_dict(dict(plan.saved_agent))`, then `agent.resume()` (a pause restored from a `parked`
   row belongs to the stopped run); no seed, no first turn.
4. The loop (`am`'s `_run`), with `current_run` set to `deps` for its whole life and reset on every exit:
   - `deps.stop.register(agent)` when `deps.stop` is set (a signal already fired pauses it before its first turn);
   - `async for _ in agent.run(): pass`, always consumed to the end (no `break`, no `return` inside);
   - `Parked` → `_collect`; `deps.steps.stop(summary, parked.before_phase)`; no further checkpoint;
   - `Escalated` → `_collect`; when `esc.result` is not `None`, `summary.results[esc.phase] = esc.result`;
     `CheckpointHooks.save(agent, "escalated")`; `deps.steps.escalate(summary, esc.phase, esc.detail)`;
   - `EngineError` → raised as is; no checkpoint, no status;
   - `JournalBusy` → `deps.stop.trigger(deps.story_id)` when `deps.stop` is set; raised as is; nothing written;
   - any other `Exception` → `_collect`; `CheckpointHooks.save(agent, "escalated")`;
     `deps.steps.escalate(summary, deps.running or "?", f"{type(error).__name__}: {error}")`;
   - no error → `_collect`; `CheckpointHooks.save(agent, "done")`; then, after the `finally`,
     `deps.steps.record_status(summary.status)`;
   - `finally`: `deps.stop.unregister(agent)` when set; `current_run.reset(token)`. A `BaseException` passes through
     and writes nothing.
5. `try: ... finally: forget(agent.name)` around steps 3 (seeding) and 4: the name is free on every exit.

`_collect(agent, deps, summary)`: `summary.results` = every pool item but `SUBTASK` and `SKIPPED`, by id,
`ContextCodec.decode`d; `summary.skipped = list(deps.skipped)`; `summary.warnings = list(deps.warnings)`.

**`forget(name) -> None`** (public static, so its tests reach no private name): `AgentRegistry.unregister(name)` with
only `UnregisteredAgentError` suppressed; any other error propagates.

The adapter never reads `deps.store` or `deps.clock`.

### 4.6 `WalkService`

`application/services/walk_service.py`, `WalkService.walk(cmd: WalkSubtask) -> SubtaskSummary`, raising
`EngineError`, `CheckpointMismatch`, `JournalBusy`; the controller turns them into results (§4.7).

Constructor (keyword only): `engine: SubtaskEngine`, `workflows: DeclaredWorkflowsService`, `worktree:
WorktreeService`, `files: Files`, `steps_journal: StepJournal`, `phase_journal: PhaseJournal`, `checkpoint_journal:
CheckpointJournal`, `attempts: AttemptService`, `gates: GateEvaluationService`, `clock: Clock`, `roles: RoleFiles`,
`launcher: AgentLauncher`, `sleeper: Sleeper`, `recorded: RecordedRuns`.

`walk(cmd)`, in order (nothing is recorded, run or asked of git before step 4, except the worktree check of step 3):

1. **Workflow:** `self._workflows.task()` for `"task"`, `.integrate()` for `"integrate"`.
2. **Binding** (`application/logic/resume.py` holds the pure parts):
   `subtask_context(cmd.subtask, cmd.repo_dir, cmd.commands, card=cmd.card, parent_story=cmd.parent_story)`; when
   `cmd.extra_context` holds any key of `RESERVED_CONTEXT_KEYS`, `EngineError` with the §3 text (no phase); else the
   extra keys are added; then `document_paths(workflow, cmd.card)` is added (its `EngineError` propagates).
   Logic function: `reserved_keys_error(extra: Mapping[str, object]) -> EngineError | None` (pure; returns the error
   to raise, never raises).
3. **Resume** (`cmd.resume_from` set; `saved = cmd.resume_from`):
   - `saved.checkpoint.digest != workflow.digest()` → `CheckpointMismatch` with the §3 text. Nothing else happens.
   - The worktree check (`am`'s `_worktree_kept`): `path = cmd.subtask.worktree_path`; `None`, or
     `files.is_folder(path)` → kept, no git, no warning. Otherwise one `worktree.ensure(subtask.branch,
     subtask.base_branch, str(path), str(cmd.repo_dir))`: an `Exception` → declined with the "could not be added
     again" warning; a report whose `branch_existed` is falsy → declined with the "no longer exists" warning; else kept
     with the "added again" warning, naming `NextTurn.of(saved.checkpoint.agent).phase`. Exactly one warning per
     non-fast outcome. Never raises. The warning texts are pure functions of `logic/resume.py`
     (`worktree_readded(...)`, `worktree_branch_gone(...)`, `worktree_unrecoverable(...)`, `checkpoint_label(saved)`).
   - Kept → `saved_agent = saved.checkpoint.agent`, `adopt = saved.checkpoint.floor`, `resumed_at =` the pending phase
     (`None` when the state holds no turn). Declined → `saved_agent = None`, `adopt = None`, `resumed_at = None`.
     Either way `stale_name = saved.checkpoint.agent["name"]`.
4. **Assembly:** `runner_settings = RunnerSettings(story_id=cmd.story_id, card_id=cmd.subtask.card_id,
   run_folder=cmd.run.folder, launcher_mode=cmd.agents.launcher_mode, harness_map=cmd.agents.harness_map,
   harness_timeout=cmd.agents.harness_timeout, harness_timeouts=cmd.agents.harness_timeouts,
   max_limit_wait_hours=cmd.agents.max_limit_wait_hours)`. `stop_check = cmd.stop` or a new `StopSignal()` that is
   never triggered. `RunDeps(workflow, None, cmd.story_id, cmd.subtask, AgentRunnerService(...runner_settings,
   stop=stop_check...), self._clock.now, stop=cmd.stop, warnings=<the warnings of step 3>, adopt=adopt,
   checkpoints=CheckpointService(journal=checkpoint_journal, attempts, wall_clock=clock, run=cmd.run),
   steps=StepRunnerService(journal=steps_journal, attempts, gates, clock, settings=StepSettings(cmd.story_id,
   cmd.subtask, cmd.run)), render=render_prompt, turn_allowance=turn_allowance(runner_settings))`.
   `launcher_timeout = lambda name: timeout_for(name, cmd.agents.harness_timeouts, cmd.agents.harness_timeout)`.
   `agent_name = f"{cmd.run.run_id}:{cmd.subtask.card_id}"`.
5. `summary = engine.walk(WalkPlan(deps, binding, agent_name, saved_agent, stale_name, launcher_timeout))`;
   `summary.resumed_at = resumed_at`; return it.

### 4.7 Contract and controller

`contract/commands.py`:

- `AgentSettings` (frozen dataclass): `launcher_mode: str`, `harness_map: Mapping[str, HarnessAssignment] = {}`,
  `harness_timeout: float | None = None`, `harness_timeouts: Mapping[str, float] = {}`, `max_limit_wait_hours: float =
  0.0` (defaults through `field(default_factory=dict)`).
- `WalkSubtask` (frozen dataclass): `workflow: Literal["task", "integrate"]`, `story_id: str`, `subtask:
  SubtaskFacts`, `repo_dir: Path`, `run: RunPlace`, `agents: AgentSettings`, `commands: tuple[str, ...] = ()`, `card:
  Card | None = None`, `parent_story: Card | None = None`, `extra_context: Mapping[str, object] = {}`, `stop:
  StopSignal | None = None`, `resume_from: SavedCheckpoint | None = None`. `stop` is the walk's only stop.

`contract/results.py`, one union `WalkSubtaskResult`:

| Variant | When |
|---|---|
| `SubtaskWalked(summary: SubtaskSummary)` | the walk ended `done`, `escalated` or `stopped` |
| `WalkRefused(phase: str \| None, message: str)` | an `EngineError` (reserved key, document path input, missing runner, unresolvable input): nothing more recorded |
| `CheckpointMismatched(message: str)` | `CheckpointMismatch`: nothing run or recorded |
| `WalkBusy(message: str)` | `JournalBusy`: the stop was triggered when set, nothing more written |

`message` is `str(error)`. A `BaseException` that is not an `Exception` propagates.

`domain/published.py` re-exports, as `harness/domain/published.py` does (`from ... import X as X`): `Card`,
`SubtaskFacts`, `RunPlace`, `SavedCheckpoint`, `CheckpointRecord`, `Adoption`, `SubtaskSummary`, `SubtaskStatus`,
`HarnessAssignment`. `contract/__init__.py` re-exports the commands, results and published names with `__all__`.

`WorkflowController(walk: WalkService)`, `walk_subtask(cmd) -> WalkSubtaskResult`, docstring stating the four
variants. No other use case.

## 5. Tests

No test waits on the wall clock: no `sleep`, no deadline loop. A stop is triggered from inside a step (a stub step
calls `deps.stop.trigger(story_id)`), as `am`'s `_StepStop` does (`tests/test_engine.py:2364`). Turn timeouts are
values and may be asserted. Async code runs through `PygentsEngine.walk` (its own `asyncio.run`); no `pytest-asyncio`.

**Registry isolation.** `pygents`' registries are process-wide. Every workflow a test compiles gets a unique name
(`f"engine-{next(NAMES)}"`, an `itertools.count`) and every walk a unique agent name; no test clears a registry or
reaches a private name (`tests/architecture/test_no_private_registry_access.py` holds for tests by review).

### 5.1 `T` = `tests/modules/workflow/adapters/test_pygents_engine.py` (unit)

Stubs in the file: `StubSteps` (`run(phase, table)` answers a `StepOutcome` per phase, default `ok` with `{}`, or calls
a per-phase callable, which may raise or trigger the stop; `escalate`, `stop`, `record_status` record their calls and
mark the summary the way `StepRunnerService` does); `StubCheckpoints` (`save(deps, state, reason)` records `(reason,
state)`, can raise on the n-th call); `StubRunner` (agent phases); `render` stub. A helper builds `RunDeps` and a
`WalkPlan` over a small workflow of `Step`s and one `AgentPhase`.

| Test | Proves |
|---|---|
| `test_a_clean_walk_ends_done_with_every_result` | phases run in order; `results` holds each phase's decoded result and no `subtask`/`skipped` item; `record_status("done")` once; the last checkpoint is `done`; a `turn` checkpoint precedes each turn |
| `test_the_seed_is_the_binding_and_the_first_turn_carries_the_allowance` | the first step's table holds the binding's keys; the first saved turn's timeout is declared + `turn_allowance` for an agent first phase |
| `test_the_run_compilation_is_set_on_deps` | after the walk `deps.compiled` is the derived compilation (`launcher_timeout` set), and `current_run.get(None) is None` |
| `test_a_failed_step_escalates_keeping_earlier_results_and_warnings` | `escalate(summary, phase, detail)`; results before it kept; warnings kept; last checkpoint `escalated`; no `record_status` beyond `escalate`'s |
| `test_an_agent_failures_own_result_reaches_summary_results` | `AgentPhaseFailed(detail, result=...)` with no `on_fail` → `summary.results[phase]` is that result |
| `test_an_error_outside_any_phase_escalates_at_question_mark` | a `turn` checkpoint write raising `RuntimeError("x")` on the first save → escalated at `"?"`, detail `"RuntimeError: x"`, an `escalated` save attempted |
| `test_an_error_after_a_phase_ran_escalates_at_the_running_phase` | the same error on the second turn's save → escalated at the first phase |
| `test_an_engine_error_propagates_and_writes_no_after_run_row` | an agent phase with `agent_runner=None` → `EngineError` raised; no `done`/`escalated` save; no status |
| `test_a_busy_journal_triggers_the_stop_and_propagates` | `JournalBusy` from a step → raised; `deps.stop.stop_requested()`; no status, no after-run save |
| `test_a_busy_journal_with_no_stop_propagates` | same with `stop=None` |
| `test_a_stop_from_inside_a_step_stops_before_the_next_phase` | `steps.stop(summary, <next phase>)`; the next phase never ran; the last save is `parked` |
| `test_a_base_exception_propagates_and_writes_nothing_after` | a `BaseException` subclass from a step → propagates; no status, no after-run save; the name is free afterwards |
| `test_a_finished_run_frees_its_agent_name` | `AgentRegistry.get(name)` raises `UnregisteredAgentError` after a `done` walk |
| `test_an_escalated_run_frees_its_agent_name` | the same after an escalated walk |
| `test_forget_of_a_name_never_registered_does_not_raise` | `forget("never-registered")` |
| `test_forget_frees_a_registered_name` | a registered `Agent`'s name is free after `forget` |
| `test_forget_lets_other_errors_through` | `monkeypatch` `AgentRegistry.unregister` to raise `RuntimeError` → it propagates |
| `test_a_saved_agent_continues_where_it_was_saved` | a `turn` state saved before phase 2 of a first walk, walked again as `saved_agent`: phase 1 does not run again, its result is in `results`, no second seed item |
| `test_a_parked_agent_is_resumed_not_parked_again` | the `parked` state of the stop test, walked with no stop: the pending phase runs and the walk ends `done` |
| `test_a_stale_registration_of_the_saved_name_is_freed` | an `Agent` registered under `stale_name` first: the walk is not refused |
| `test_the_turn_checkpoint_records_the_derived_timeout` | `launcher_timeout=lambda n: 3600.0` → the saved agent turn's timeout is `3900.0` |
| `test_without_a_launcher_timeout_the_declared_timeout_is_saved` | `launcher_timeout=None` → the declared timeout |

### 5.2 Domain and logic (unit)

| File | Test | Proves |
|---|---|---|
| `tests/modules/workflow/domain/test_errors.py` | `test_checkpoint_mismatch_carries_its_message` | §4.1 |
| `tests/modules/workflow/domain/test_checkpoint.py` | `test_kept_commands` (one table: a seed with commands; no pool; no items; no seed; content not a mapping; no `commands`; `commands` not a list; a new list each call) | §4.2 |
| `tests/modules/workflow/domain/test_walk_plan.py` | `test_a_walk_plan_holds_what_it_was_given` | §4.3 |
| `tests/modules/workflow/domain/test_published.py` | `test_published_names_are_the_domain_values` | each re-export is the domain object |
| `tests/modules/workflow/application/logic/test_resume.py` | `test_reserved_keys_error` (table: none; one key; two keys sorted; the base-branch alias), `test_checkpoint_label`, `test_worktree_warnings` (the three texts of §3) | §4.6 steps 2-3 |
| `tests/modules/workflow/adapters/test_pool_codec.py` | existing tests unchanged, green | the constants' move |

### 5.3 The use case: `tests/modules/workflow/application/test_walk_subtask.py` (integration)

Driven through `WorkflowController.walk_subtask` built by `tests/modules/workflow/application/helpers.py` over
`FakeSubtaskEngine`, `FakeGit`, `FakeFiles`, `FakeRepositoryLock`, `FakeRoleFiles`, `FakeAgentLauncher`,
`FakeSleeper`, `FakeRecordedRuns`, `FakeDispatchFiles`, `FakeClock`, the board/command fakes the declared workflows'
services need, and `Mock(spec=...)` for the three fire-only journal ports.

`test_walk_subtask`: one Given/When/Then table, one row per path, each with an `id`:

| id | Given | When | Then |
|---|---|---|---|
| a fresh walk returns the engine's summary | engine answers an escalated summary | `WalkSubtask("task", ...)` | `SubtaskWalked(<that summary>)`, `resumed_at is None` |
| a reserved extra key is refused | — | `extra_context={"worktree": "/x"}` | `WalkRefused(None, <exact text>)`; engine not called |
| a document path input without a card is refused | — | `card=None` | `WalkRefused(...)` with `document_paths`' message; engine not called |
| an engine error is refused | engine raises `EngineError("r", phase="p")` | — | `WalkRefused("p", "phase 'p': r")` |
| a busy journal is busy | engine raises `JournalBusy("busy")` | — | `WalkBusy("busy")` |
| a checkpoint of another digest is refused | — | `resume_from` with digest `"0"*64` | `CheckpointMismatched(<exact text>)`; engine not called; no git |
| a kept resume continues at its pending phase | worktree folder exists | `resume_from` (turn at `plan`) | `SubtaskWalked`, `resumed_at == "plan"`; no git |
| a resume with no worktree path is kept | `worktree_path=None` | `resume_from` | `resumed_at` set; no git |
| a missing worktree on a surviving branch is re-added | folder missing; branch exists | `resume_from` | `resumed_at` set; summary warnings hold the "added again" line |
| a missing worktree on a gone branch starts over | folder missing; branch gone | `resume_from` | `resumed_at is None`; "no longer exists" line |
| an ensure that fails starts over | folder missing; git raises | `resume_from` | `resumed_at is None`; "could not be added again" line |

The warnings reach the summary through `deps.warnings`, which `FakeSubtaskEngine`'s default answer does not copy, so
the helper's fake engine for these rows answers `SubtaskSummary(warnings=list(plan.deps.warnings))` (a scripted
callable answer is allowed: add `FakeSubtaskEngine(answer=callable)` taking the plan, and its port-test row).

Plain tests in the same file (what the result does not say, read off `FakeSubtaskEngine.plans[0]`):

| Test | Proves |
|---|---|
| `test_the_plan_carries_the_binding_extra_context_and_document_paths` | binding = `subtask_context(...)` + extra keys + `spec_path`/`plan_path` |
| `test_the_plan_names_the_agent_after_the_run_and_the_card` | `agent_name == "run-1:card-1"`, `saved_agent is None`, `stale_name is None` |
| `test_the_deps_carry_the_runs_runners_and_its_one_stop` | `deps.stop is cmd.stop`; `deps.steps` a `StepRunnerService`; `deps.agent_runner` an `AgentRunnerService`; `deps.checkpoints` a `CheckpointService`; `deps.render is render_prompt`; `deps.compiled is None`; `deps.story_id`, `deps.subtask` |
| `test_the_turn_allowance_comes_from_the_agent_settings` | `max_limit_wait_hours=1` → `deps.turn_allowance == turn_allowance(RunnerSettings(...))`; `0` → `0.0` |
| `test_the_launcher_timeout_is_the_runs_per_phase_seconds` | `harness_timeouts={"plan": 90}`, `harness_timeout=60` → `plan` 90, `spec` 60 |
| `test_a_kept_resume_hands_the_saved_agent_and_its_floor` | `saved_agent == record.agent`, `deps.adopt == record.floor`, `stale_name` the saved name |
| `test_a_declined_resume_still_frees_the_saved_name` | `saved_agent is None`, `deps.adopt is None`, `stale_name` the saved name |
| `test_the_integrate_workflow_is_walked_by_name` | `workflow="integrate"` → `deps.workflow.name == "integrate"` |

### 5.4 Contract (integration)

`tests/modules/workflow/contract/test_commands.py`: `test_walk_subtask_defaults` (the defaults of §4.7, each mapping
its own) and `test_walk_subtask_takes_a_stop_signal_and_no_other_stop` (the field names of `WalkSubtask`, in order,
equal the §4.7 list: `stop` the only stop). `test_results.py`: `test_walk_subtask_result_variants` (each variant
compares by value).

## 6. Documents

### 6.1 `docs/project/engine-test-map/test_engine.md` (new)

`Source:` `am` at `74cc2a0`, `tests/test_engine.py`, which tests `src/agent_manager/runtime/engine.py` (and, through
it, `walk.py`, `compile.py`); card `e12a99f9`; the rows marked `card 03.4.6.8` are card `6215a331`'s, per the shared
map rule. Headings: `## Findings`, `## Where each name went`, `## Tests`, `## Added`. One row per `am` test function
(91), columns `am test | verdict | unlit test | note`, verdicts per the README. Assignment:

- **l. 73-317** (`subtask_context`, `bind_arguments`, bindings of `mark_validated`, `docs_commit`, `rollup`): already
  proved; `reshaped`/`moved` to the existing tests of `test_subtask_context.py`, `test_binding.py`,
  `test_engine_arguments.py` (and the step services' binding tests) that `test_walk.md` names for the same behaviour.
- **l. 401-1047, 1251-1352, 2659-2689** (order, binding into later phases, declared args, gates, `when`/`skip_to`,
  best effort, journal rows, `run_one_step`): `reshaped` to `test_step_runner.py` and `test_workflow_compiler.py`
  (e.g. order and later binding → `test_workflow_compiler.py::test_linear_flow_stores_every_result`; best effort →
  `::test_best_effort_failure_is_a_warning`; journal rows → `test_step_runner.py::test_a_fail_verdict_is_recorded_with_its_message`).
- **l. 1084, 1113, 1941, 1967** (agent phase to runner, no runner, unexpected runner error, advance): `reshaped` to the
  compile tests, plus `T::test_an_engine_error_propagates_and_writes_no_after_run_row` for "no runner".
- **l. 1481-1835** (document paths, inputs): `reshaped` to `test_document_paths.py`, `test_prompt.py`, and the
  use-case rows of §5.3 for "with no card"/"no writing phase".
- **l. 1866, 1907, 1987, 2016, 2046, 2705**: `T` rows of §5.1.
- **l. 2077-2124** (extra context): §5.3's binding test and `test_resume.py::test_reserved_keys_error`.
- **l. 2327**: `moved` to `tests/modules/workflow/domain/test_subtask_summary.py::test_a_subtask_summary_may_report_stopped`.
- **l. 2781**: `reshaped` to `test_workflow_compiler.py::test_the_turn_allowance_grows_every_agent_turn` and
  §5.3's `test_the_turn_allowance_comes_from_the_agent_settings`.
- **`left`, note `card 03.4.6.8`**: l. 1128 (built-in TASK against a fake registry), 1408 and 1451 (clock), 2196 and
  2268 (blocked coder / reviewer over TASK), 2389-2615 and 2745 (the stop matrix; one stop row is §5.1's, named in the
  note of l. 2389), 2814-3026 (the busy-store matrix; §5.1's two busy rows named in the note of l. 2814).

Every non-`left` row names a test that exists (meta-test). Findings (each ends with its closing):

1. The walk's real composition (`RunstoreJournal`, `SystemClock`, `HarnessLauncher`, the git adapter) is not built:
   the use case is tested over fakes and the adapter over stubs. Milestone 5.
2. `kept_commands` has no caller outside tests: its caller is the resume report. Milestone 5.
3. The rows left to card 03.4.6.8. Closed by card `6215a331` (03.4.6.8).

"Where each name went": `CheckpointMismatch` → `domain/errors.py`; `pending_phase` → `NextTurn.of`
(`domain/checkpoint.py`); `kept_commands` → `SavedCheckpoint.kept_commands`; `store_checkpoints.Checkpoint` →
`SavedCheckpoint`; `run_subtask`, `run_subtask_async` → `WorkflowController.walk_subtask` (`WalkService.walk`,
`PygentsEngine.walk`); `_worktree_kept` → `WalkService` with `logic/resume.py`'s texts; `_run`, `_collect` →
`PygentsEngine`; `_forget` → `PygentsEngine.forget`; `ensure_worktree` → `WorktreeService.ensure`;
`store_db.StoreBusyError` → `JournalBusy`; `walk._render_error` → the inline `"<class>: <text>"`; `context.SUBTASK`,
`SKIPPED` → `domain/context_codec.py`.

### 6.2 Other maps

- `test_engine_registry.md`: rows 1-5 → `T::test_a_finished_run_frees_its_agent_name`,
  `T::test_an_escalated_run_frees_its_agent_name`, `T::test_forget_of_a_name_never_registered_does_not_raise`,
  `T::test_forget_frees_a_registered_name`, `T::test_forget_lets_other_errors_through` (`reshaped`/`moved`); Finding 1
  removed; "Where each name went" updated.
- `test_checkpoint.md`: rows l. 45-52 → §5.1 tests (done row: `T::test_a_clean_walk_ends_done_with_every_result`;
  escalated row: `T::test_a_failed_step_escalates_keeping_earlier_results_and_warnings`; error outside a phase:
  `T::test_an_error_outside_any_phase_escalates_at_question_mark`; engine error:
  `T::test_an_engine_error_propagates_and_writes_no_after_run_row`; timeouts: the two timeout tests). Finding 1
  removed. Finding 2 (a stop into `stopped` from `Parked`): row-proved by
  `T::test_a_stop_from_inside_a_step_stops_before_the_next_phase`; the finding is removed or reworded to what card
  6215a331 still owes. Finding 3 re-pointed: `WalkService` sets `RunDeps.checkpoints`; composing it with
  `RunstoreJournal` and `SystemClock` is milestone 5's root. Milestone 5.
- `test_compile.md`: Finding 1 re-pointed (the real `TASK` through a derived compilation needs the adapter and the
  service together, which card 6215a331's whole-subtask walk does). Closed by card `6215a331` (03.4.6.8). Finding 2:
  the service sets `story_id` and `clock` (`self._clock.now`) and `store` to `None`; the field stays for the positional
  order `test_run_deps_binds_the_stop_signal_seventh` pins. None, by design. Finding 3 removed (pinned by §5.3's deps
  test and `T`).
- `test_dispatch.md`: Finding 2 re-pointed (the service hands the runner `cmd.run.folder`; that it is `runstore`'s
  `OpenRunFolder` answer is milestone 5's). Milestone 5. Finding 8 re-pointed (the service hands the runner the walk's
  `StopSignal`; a stop interrupting a usage-limit wait end to end is card 6215a331's). Closed by card `6215a331`
  (03.4.6.8). Finding 10 removed (pinned by §5.3's turn-allowance test).
- `test_walk.md`: Finding 1 removed (`WalkService` builds `StepRunnerService`).
- `test_stop_bridge.md`: row l. 27 → `reshaped`,
  `tests/modules/workflow/contract/test_commands.py::test_walk_subtask_takes_a_stop_signal_and_no_other_stop`;
  "Where each class went" names the new places.
- `test_integrate_workflow.md`: Finding 1 re-pointed. Closed by card `6215a331` (03.4.6.8). Its rows' notes keep
  `left`, now naming card 03.4.6.8.

### 6.3 README

`docs/project/engine-test-map/README.md` "Not yet brought over": the source row drops `engine` from
`runtime/{...}`; the test-file row drops `engine_registry` from `tests/runtime/test_{...}` (`tests/test_engine.py`
stays until card 6215a331 takes its left rows). If a milestone-4 "files mapped" table exists on the card's base, it
gains `test_engine.md` (91 tests, with the left count).

### 6.4 `docs/project/engine-deviations.md`: two sections

**"The walk is the workflow controller's `WalkSubtask`"**: `am`'s `run_subtask` /
`run_subtask_async` take a store and raise `EngineError`, `CheckpointMismatch`, `StoreBusyError`; `unlit`'s
`WalkSubtask` names the workflow, carries a required `RunPlace` (the agent name is `"{run_id}:{card_id}"`, never
`am`'s `"run:{card_id}"` fallback), answers `WalkRefused`, `CheckpointMismatched`, `WalkBusy`; there is no async
entry (`PygentsEngine.walk` runs `asyncio.run`; a caller with a loop calls it on a worker thread). Differs from
`am:runtime/engine.py:79-256`. Pins: the §5.3 rows. Milestone 5: `runs` maps the three results back to the envelope
errors `am` printed; the replay expects the same event lines.

**"A resume checks its worktree before the workflow is compiled"**: `am` compiles, then checks the digest and the
worktree on a worker thread with an injected `ensure_worktree`; `unlit` checks both in `WalkService` before the engine
is asked, through `Files.is_folder` and `WorktreeService.ensure`. No observable difference but that a refused or
declined resume compiles nothing. Differs from `am:runtime/engine.py:183-207,258-300`. Pins: the resume rows of §5.3.
Milestone 5: the replay need expect nothing.

Both: **Commit.** the implementing commit.

## 7. Errors, summarised

| Condition | Result |
|---|---|
| reserved `extra_context` key | `WalkRefused(None, "extra_context supplies ...")`; engine not called |
| document path input unresolvable | `WalkRefused(...)` from `document_paths`; engine not called |
| resume digest differs | `CheckpointMismatched(...)`; engine not called; no git |
| worktree missing, branch gone / ensure failed | resume declined, one warning, fresh walk, saved name freed |
| `EngineError` inside the walk | `WalkRefused(phase, message)`; no after-run checkpoint, no status |
| `JournalBusy` inside the walk | stop triggered (when set); `WalkBusy(message)`; nothing more written |
| `Escalated` / other `Exception` inside the walk | `SubtaskWalked` with an `escalated` summary; `escalated` checkpoint |
| `Parked` | `SubtaskWalked` with a `stopped` summary; `parked` is the last checkpoint |
| `BaseException` | propagates; nothing more written; name freed |

## 8. Suggested task cut for the planner

1. **Domain**: `CheckpointMismatch`, the constants' move, `SavedCheckpoint` with `kept_commands`, `WalkPlan`; §5.2's
   domain tests.
2. **Port, fake, adapter**: `SubtaskEngine`, `FakeSubtaskEngine` and its port test, `PygentsEngine`; §5.1.
3. **Logic, service, contract, controller**: `logic/resume.py`, `WalkService`, `domain/published.py`, the contract,
   `WorkflowController`, the helper; §5.2's logic and published tests, §5.3, §5.4.
4. **Documents**: §6.

Each task leaves the three gates green. Task 2's port needs a user in the same task for the dead-code guard: if the
guard refuses the port before task 3's service names it, fold tasks 2 and 3's port-naming file together (create
`walk_service.py` naming the port in task 2) rather than loosening anything.

## 9. Review focus (inputs no row above might catch)

1. A saved agent whose name differs from `"{run_id}:{card_id}"` (a resume from an older run): the stale name is freed
   and the resumed agent keeps its saved name; the fresh-walk fallback uses the new name.
2. `extra_context` naming `spec_path`: not reserved, but overwritten by `document_paths` (am's order: extra, then
   paths); a test pins that the document path wins.
3. A `parked` checkpoint resumed while `cmd.stop` has already fired: the agent is resumed, then registered, and parks
   again before its first turn (stopped at the same phase).
4. An `escalated` checkpoint resumed (no turn): `resumed_at is None` and the walk ends at once `done`; `kept`, not
   declined.
5. A worktree path that exists but is a file: `is_folder` false, so `ensure` runs and its refusal declines the resume.
