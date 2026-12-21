# RC.07 bootstrap: the app hands out the ports of workflow and runs: design

Card `0812af26` (milestone M09 Real-code tests, story SA Foundations). Plan: Story A, Task 7 of
`docs/superpowers/plans/2026-12-09-real-code-tests.md` (commit `f649c345`, lines 321-351). Parent spec:
`docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (commit `f649c345`), referred to below as **RCT**.
Neither file is in this checkout's tree; read them with `git show f649c345:<path>`. The sibling cards RC.05
(`53459bf7`) and RC.06 (`ad8cc8d1`, spec `docs/superpowers/specs/rc-06-bootstrap-the-app-fa5bd4df.md`) set the shape
this card follows.

## 1. Goal

A test can read the adapters `bootstrap/` built for the workflow and runs modules from the app itself, and they are the
very objects the services of those modules hold. Production builds those services from the same objects. Nothing
else about the program changes. With this card `App.ports` carries all seven modules of RCT 5.2.

## 2. Inherited constraints

- RCT 5.2 (lines 341-362): `App.ports` holds the adapters `bootstrap/` built, typed by their port `Protocol`s, in frozen
  dataclasses in `unlit/bootstrap/ports.py`; each `_<module>(...)` builder of `app.py` builds its `<Module>Ports` first
  and builds its services from it.
- RCT 5.2 (lines 355-357): the field sets, in this order: `workflow: WorkflowPorts` (`files`, `lock`, `journal`,
  `recorded`, `roles`, `dispatch_files`, `launcher`, `logs`, `board`, `repo_docs`, `scratch`, `engine`);
  `runs: RunsPorts` (`records`, `outbox`, `board`, `steps`, `detacher`, `isolation`, `graph`, `settings`, `walker`).
- RCT 5.2 (lines 361-362): `RunsPorts.walker` is the factory `Callable[[Run], SubtaskWalker]` the wiring already has.
- RCT 10 (lines 508-517): no change of behaviour of `unlit`; `bootstrap/` gains only the seam of 5.1 (RC.04) and the
  ports of 5.2.
- Plan Task 5 step 4, which binds this task too: if `xarch` `dead-code` lists a field as read by tests only, the
  builder must read that field when it builds the services; `guards.dead-code.known` is not extended.
- Repository rules (`CLAUDE.md`, `AGENTS.md`, the plan's Global Constraints): no `#` comments in `unlit/` or `tests/`;
  docstrings state the contract only; `uv run xarch where <path>` before creating a file (none is created here); no
  test reads the wall clock; the profile `architecture/unlit/unlit.yaml` is not edited; the repository is public;
  gates `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` all green.

## 3. Observable behaviour

### 3.1 `unlit.bootstrap.ports`

Two new `@dataclass(frozen=True)` classes, each with a contract-only docstring in the wording of their neighbours
("The adapters the workflow module's services run on, one object each: the very objects they hold."). Assigning to a
field raises `FrozenInstanceError`.

- `WorkflowPorts`, in this order; every type is a `Protocol` from `unlit/modules/workflow/application/ports/` except
  `journal`:
  `files: Files`, `lock: RepositoryLock`, `journal: RunstoreJournal`, `recorded: RecordedRuns`, `roles: RoleFiles`,
  `dispatch_files: DispatchFiles`, `launcher: AgentLauncher`, `logs: SuiteLogs`, `board: BoardPort`,
  `repo_docs: RepoDocReader`, `scratch: Scratch`, `engine: SubtaskEngine`.
  `journal` is typed by the class `RunstoreJournal` (`unlit/modules/workflow/adapters/runstore_journal.py`) because the
  one object fills three ports (`PhaseJournal`, `StepJournal`, `CheckpointJournal`); the docstring says so.
- `RunsPorts`, in this order, every type from `unlit/modules/runs/application/ports/` except `walker`:
  `records: RunRecords`, `outbox: OutboxRecords`, `board: RunsBoard`, `steps: WorkflowSteps`,
  `detacher: RunDetacher`, `isolation: IsolationProbe`, `graph: GraphRunner`, `settings: RunSettings`,
  `walker: Callable[[Run], SubtaskWalker]` (`Run` from `unlit.modules.runs.contract`).
- `Ports` gains `workflow: WorkflowPorts` and `runs: RunsPorts`, after `harness`.

The edges (`clock`, `git`, `sleeper`, `commands`) are not ports: they stay on `Edges` (RCT 5.1) and are not duplicated.

### 3.2 The builders

`_workflow` and `_runs` build their ports from the same adapters, with the same arguments, that they build today, then
build every service from the ports' fields, and return the ports with the controller
(`_workflow` -> `(WorkflowPorts, WorkflowController)`, `_runs` -> `(RunsPorts, RunsController)`). `build_app` puts
both on `App.ports`. One rule binds every field: **the object on `App.ports` is the object the services hold.**

Field to service, as the wiring is today:

| Field | Adapter built today | Held by |
|---|---|---|
| workflow `files` | `DiskFiles(files)` (local `disk`) | `PlanCheckService`, `DocsCommitService`, `CheckService`, `WorktreeService`, `MergeGateService`, `WalkService(files=)` |
| workflow `lock` | `HarnessRepositoryLock(harness)` | `WorktreeService`, `StaleBaseService`, `RepositoryGitService` |
| workflow `journal` | `RunstoreJournal(runstore)` | `agent_runner`, `checkpoints`, `steps` factories |
| workflow `recorded` | `RunstoreRecordedRuns(runstore)` | `agent_runner`, `checkpoints` factories |
| workflow `roles` | `PackagedRoleFiles(files)` | `DeclaredWorkflowsService`, `agent_runner` |
| workflow `dispatch_files` | `LocalDispatchFiles(files)`, today inline in `AttemptService(...)` | `AttemptService` |
| workflow `launcher` | `HarnessLauncher(harness)` | `agent_runner` |
| workflow `logs` | `LocalSuiteLogs(files)` | `VerifyService`, `CheckService` |
| workflow `board` | the `BoardModuleBoard` `build_app` passes in (also `App.workflow_board`) | `RollupService` |
| workflow `repo_docs` | `LocalRepoDocReader(files)`, today inline in `WalkService(...)` | `WalkService(repo_docs=)` |
| workflow `scratch` | `TempScratch()`, today inline in `DocsBackfillService(...)` | `DocsBackfillService` |
| workflow `engine` | `PygentsEngine()`, today inline in `WalkService(...)` | `WalkService(engine=)` |
| runs `records` | `RunstoreRunRecords(runstore)` | every service that takes `records` |
| runs `outbox` | `RunstoreOutboxRecords(runstore)` | `CommentOutboxService` |
| runs `board` | `BoardModuleRunsBoard(board)` (local `board_port`) | `CommentOutboxService`, `LaneService`, preflights, `DryRunService`, `ShapeCheckService` |
| runs `steps` | `WorkflowControllerSteps(workflow)` | `BasesService`, `IntegrationService`, upkeep, census, `BoardPreflightService`, `CardBranchService`, `BaseBranchService`, `RunFlagsService`, engine digests |
| runs `detacher` | `HarnessRunDetacher(harness)` | `DetachRunService`, `HandOffService`, `DetachBoardService` |
| runs `isolation` | `HarnessIsolationProbe(harness)` | `ResumeService`, `RunFlagsService` |
| runs `graph` | `GrafoGraphRunner()` | `SuperviseService`, `BoardRunService` |
| runs `settings` | `ProfileRunSettings(profile)`, today inline in `RunSettingsService(...)` | `RunSettingsService` |
| runs `walker` | the local `def walker(run)` | `drivers`, `supervisors` (`BasesService`), `integrations` |

- The five inline adapters (`dispatch_files`, `repo_docs`, `scratch`, `engine`, `settings`) are hoisted into the ports
  with unchanged arguments; each is still built exactly once per `build_app`.
- `walker` is defined before `RunsPorts` is built; `drivers`, `supervisors` and `integrations` call `ports.walker`.
- `_runs` keeps reading `workflow.describe_workflows(...)` from the controller as today; the controller is not a port.
- Every other line of `app.py`, and every behaviour of every command, is unchanged.

### 3.3 Error paths

None new. A construction error of an adapter surfaces from `build_app` exactly as today. `RunSettings.profile_values`
keeps its contract (`ProfileValues()` without `unlit.toml`; `InvalidProfileError` on a file that breaks the profile's
rules; `ValueError` on a relative path); this card reads it only on a valid file.

## 4. Where the card and the code disagree (the code wins)

1. The plan's test writes `verify = ["true"]`. The profile has no top-level `verify` array (its setting is
   `verify.commands`, `unlit/modules/profile/domain/settings.py`), so that file raises `InvalidProfileError`. The test
   writes `'version = 1\n\n[verify]\ncommands = ["true"]\n'`, the shape of `tests/acceptance/test_profile.py`.
2. The plan asserts `profile_values(tmp_path) is not None`, which holds even with no file at all (`ProfileValues()`).
   The test asserts `.verify == ("true",)`, so it fails if the port does not read the repository's file. The test name
   stays the plan's.
3. As in RC.05/RC.06, `xarch where tests/acceptance/test_edges.py` says an acceptance test runs one command; the test
   first runs `unlit runs` through the CLI (exit 0, `runs == []` over an empty sandbox), then reads `App.ports`. The
   profile goes in the folder the test `chdir`s into, not `tmp_path` itself, to match its neighbours.
4. The plan's snippet never closes the SQLite handles; the test closes them with `_closed(app)` in `finally`.

## 5. Tests

| Test | Tier | Why this tier |
|---|---|---|
| `tests/acceptance/test_edges.py::test_the_runs_ports_read_the_profile_the_repository_holds` | acceptance | It builds the app with `build_app`, runs `runs` through the real CLI over real disk and SQLite in `tmp_path`, and reads `App.ports.runs` and `App.ports.workflow`; nothing is faked, and the file holds the tests of the `bootstrap/` seam. |

Shape (the planner may adjust to the code, not the assertions):

```python
def test_the_runs_ports_read_the_profile_the_repository_holds(settings: Settings, tmp_path: Path, monkeypatch):
    folder = tmp_path / "home"
    folder.mkdir()
    (folder / "unlit.toml").write_text('version = 1\n\n[verify]\ncommands = ["true"]\n', encoding="utf-8")
    monkeypatch.chdir(folder)
    app = build_app(settings)
    try:
        listed = _data(app, ["runs"])
        verify = app.ports.runs.settings.profile_values(folder.resolve()).verify
        one_board = app.ports.workflow.board is app.workflow_board
    finally:
        _closed(app)
    assert (listed["runs"], verify, one_board) == ([], ("true",), True)
```

- It fails before the change (`AttributeError`: `Ports` has no `runs`) and passes after; the implementer sees that
  failure first (plan Task 7 step 2).
- `one_board` pins that `WorkflowPorts` carries the object `build_app` built rather than a second one, through a public
  attribute only; no test reads private controller attributes.
- That every other field feeds a service is enforced by `uv run xarch check --strict` (`dead-code`): a field read only
  by tests fails the gate.
- Regression: the five tests already in `test_edges.py` and all of `tests/acceptance/` stay green unchanged; they pin
  that `build_app(settings)` behaves as before (plan Review Focus item 4).

## 6. Out of scope

- `tests/fakes/edges.py`, `wired_app` and the sandbox (plan Task 8; RCT 5.3).
- Making `_runs` read workflow phases from a port instead of the controller.
- Removing any fake or rewriting any test that uses one (the batch tasks).
- Any behaviour change of `unlit`; any edit to the profile, a guard, `guards.dead-code.known`, `tests/scenario/`,
  `tests/soak/`, `tests/architecture/test_rules.py`, or any row of `docs/project/engine-test-map/` (no test is renamed
  or removed).

## 7. Done when

- `WorkflowPorts` and `RunsPorts` are in `unlit/bootstrap/ports.py`; `Ports` has `workflow` and `runs`; `build_app`
  sets them, and `_workflow` / `_runs` build their services from them.
- The test of section 5 passes; `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` are green.
- Commit message: `bootstrap: the app hands out the ports of workflow and runs`, its body naming the deviations of
  section 4, with the `Plan-Hash` trailer the workflow requires on card branches.

---

# RC.07 bootstrap: the app hands out the ports of workflow and runs Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `App.ports.workflow` and `App.ports.runs` hold the adapters `build_app` built for those modules, and they are the very objects the services hold.

**Architecture:** Two new frozen dataclasses `WorkflowPorts` and `RunsPorts` in `unlit/bootstrap/ports.py`; `Ports` gains `workflow` and `runs` after `harness`. `_workflow` and `_runs` in `unlit/bootstrap/app.py` build their ports first (same adapters, same arguments as today), build every service from the ports' fields, and return `(ports, controller)`. RC.05 (`53459bf7`) and RC.06 (`ad8cc8d1`) set this exact shape for the other five modules.

**Tech Stack:** Python 3.13, dataclasses, Typer (`CliRunner`), pytest, `uv`, `ruff` (line length 140), `xarch`.

**Spec:** `docs/superpowers/specs/rc-07-bootstrap-the-app-0812af26.md` (prepended above).

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (tool directives like `# noqa` stay). The `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only: no history, implementation or comparison with `am`.
- No change of behaviour of `unlit`; `bootstrap/` gains only the ports of RCT 5.2.
- If `xarch` `dead-code` lists a field as read by tests only, the builder must read that field when it builds the services; `guards.dead-code.known` is not extended.
- Never edit `architecture/unlit/unlit.yaml`, a guard, `tests/scenario/`, `tests/soak/`, `tests/architecture/test_rules.py`, or `docs/project/engine-test-map/`.
- No test reads the wall clock; no test reads private controller attributes.
- The repository is public: no private names or personal paths in code, tests or commit messages.
- Gates, all green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- The edges (`clock`, `git`, `sleeper`, `commands`) stay on `Edges` and are not put on `Ports`.
- `_runs` keeps reading `workflow.describe_workflows(...)` from the controller; the controller is not a port.
- No new file is created (so no `xarch where` for a new path is needed); only `unlit/bootstrap/ports.py`, `unlit/bootstrap/app.py` and `tests/acceptance/test_edges.py` change.

## Review Focus

1. A port field that is a second instance the services never see (for example `LocalDispatchFiles(files)` hoisted into the ports but `AttemptService` still built with an inline `LocalDispatchFiles(files)`). Expected: every field is the service's object. Pinned by the constructor-count check in Step 6.
2. `WorkflowPorts.board` built as a new `BoardModuleBoard` instead of the one `build_app` passes in. Expected: `app.ports.workflow.board is app.workflow_board`. Pinned by the Step 1 assertion `one_board`.
3. `RunsPorts.settings` that does not read the repository's `unlit.toml` (or a test profile that the profile module rejects). Expected: a valid `[verify] commands = ["true"]` file reads back as `("true",)`. Pinned by the Step 1 assertion on `verify`.
4. A field read only by tests (for example `walker` kept as a local while `drivers` still calls the local name). Expected: every field feeds a service. Pinned by `uv run xarch check --strict` (`dead-code`) in Step 7 and by Step 6.
5. `build_app(settings)` behaves as before for every command. Expected: the whole existing suite, including the five tests already in `test_edges.py`, stays green unchanged. Pinned by Step 7.

---

### Task 1: Workflow and runs ports on the app

**Files:**
- Modify: `unlit/bootstrap/ports.py` (imports at top; two classes after `HarnessPorts`; two `Ports` fields at the end)
- Modify: `unlit/bootstrap/app.py:13` (import), `:243-248` (builder calls), `:265-271` (`Ports(...)`), `:584-651` (`_workflow`), `:654-733` (`_runs`)
- Test: `tests/acceptance/test_edges.py` (append one test)

**Interfaces:**
- Consumes: `Ports`, `ProfilePorts`, `ProjectsPorts`, `BoardPorts`, `RunstorePorts`, `HarnessPorts` from `unlit/bootstrap/ports.py` (RC.05, RC.06); the helpers `_data(app, args) -> dict` and `_closed(app) -> None` and the `settings` fixture already used in `tests/acceptance/test_edges.py`; `App.workflow_board: BoardModuleBoard`.
- Produces:
  - `WorkflowPorts(files: Files, lock: RepositoryLock, journal: RunstoreJournal, recorded: RecordedRuns, roles: RoleFiles, dispatch_files: DispatchFiles, launcher: AgentLauncher, logs: SuiteLogs, board: BoardPort, repo_docs: RepoDocReader, scratch: Scratch, engine: SubtaskEngine)`, frozen.
  - `RunsPorts(records: RunRecords, outbox: OutboxRecords, board: RunsBoard, steps: WorkflowSteps, detacher: RunDetacher, isolation: IsolationProbe, graph: GraphRunner, settings: RunSettings, walker: Callable[[Run], SubtaskWalker])`, frozen.
  - `Ports(profile, projects, board, runstore, harness, workflow: WorkflowPorts, runs: RunsPorts)`.
  - `_workflow(...) -> tuple[WorkflowPorts, WorkflowController]`; `_runs(...) -> tuple[RunsPorts, RunsController]`.

- [ ] **Step 1: Write the failing test**

`uv run xarch where tests/acceptance/test_edges.py` says an acceptance test builds the app, runs one command and asserts its output; so the test runs `unlit runs` through the CLI first (it needs no `init` and answers `{"ok": true, "data": {"runs": [], ...}}` over an empty sandbox), then reads `App.ports`. The profile file goes in the folder the test `chdir`s into. The profile's verify setting is `verify.commands` under a `[verify]` table; a top-level `verify = [...]` is rejected with `InvalidProfileError`.

Append to the end of `tests/acceptance/test_edges.py` (the imports `Path`, `build_app`, `Settings` are already at the top of the file):

```python


def test_the_runs_ports_read_the_profile_the_repository_holds(settings: Settings, tmp_path: Path, monkeypatch):
    folder = tmp_path / "home"
    folder.mkdir()
    (folder / "unlit.toml").write_text('version = 1\n\n[verify]\ncommands = ["true"]\n', encoding="utf-8")
    monkeypatch.chdir(folder)
    app = build_app(settings)
    try:
        listed = _data(app, ["runs"])
        verify = app.ports.runs.settings.profile_values(folder.resolve()).verify
        one_board = app.ports.workflow.board is app.workflow_board
    finally:
        _closed(app)
    assert (listed["runs"], verify, one_board) == ([], ("true",), True)
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `timeout 300 uv run pytest tests/acceptance/test_edges.py -q`
Expected: the new test FAILS with `AttributeError: 'Ports' object has no attribute 'runs'`; the five existing tests PASS.

If the new test instead fails inside `_data(app, ["runs"])` (non-zero exit or `ok` false), stop and inspect the output: the command must pass before the change too, so the profile file or the folder is wrong, not the wiring.

- [ ] **Step 3: Add the dataclasses to `unlit/bootstrap/ports.py`**

Add these imports to the import block (`from collections.abc import Callable` goes first, above `from dataclasses import dataclass`; the rest in sorted position). `uv run ruff check --fix unlit/bootstrap/ports.py` sorts them if the order is off:

```python
from collections.abc import Callable

from unlit.modules.runs.application.ports.graph_runner import GraphRunner
from unlit.modules.runs.application.ports.isolation_probe import IsolationProbe
from unlit.modules.runs.application.ports.outbox_records import OutboxRecords
from unlit.modules.runs.application.ports.run_detacher import RunDetacher
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.run_settings import RunSettings
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.ports.subtask_walker import SubtaskWalker
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.contract import Run
from unlit.modules.workflow.adapters.runstore_journal import RunstoreJournal
from unlit.modules.workflow.application.ports.agent_launcher import AgentLauncher
from unlit.modules.workflow.application.ports.board import BoardPort
from unlit.modules.workflow.application.ports.dispatch_files import DispatchFiles
from unlit.modules.workflow.application.ports.files import Files
from unlit.modules.workflow.application.ports.recorded_runs import RecordedRuns
from unlit.modules.workflow.application.ports.repo_doc_reader import RepoDocReader
from unlit.modules.workflow.application.ports.repository_lock import RepositoryLock
from unlit.modules.workflow.application.ports.role_files import RoleFiles
from unlit.modules.workflow.application.ports.scratch import Scratch
from unlit.modules.workflow.application.ports.subtask_engine import SubtaskEngine
from unlit.modules.workflow.application.ports.suite_logs import SuiteLogs
```

Insert these two classes after `HarnessPorts` and before `Ports`:

```python
@dataclass(frozen=True)
class WorkflowPorts:
    """The adapters the workflow module's services run on, one object each: the very objects they hold. `journal` is
    the one object that serves as the phase, step and checkpoint journal."""

    files: Files
    lock: RepositoryLock
    journal: RunstoreJournal
    recorded: RecordedRuns
    roles: RoleFiles
    dispatch_files: DispatchFiles
    launcher: AgentLauncher
    logs: SuiteLogs
    board: BoardPort
    repo_docs: RepoDocReader
    scratch: Scratch
    engine: SubtaskEngine


@dataclass(frozen=True)
class RunsPorts:
    """The adapters the runs module's services run on, one object each: the very objects they hold. `walker` makes the
    subtask walker of a run."""

    records: RunRecords
    outbox: OutboxRecords
    board: RunsBoard
    steps: WorkflowSteps
    detacher: RunDetacher
    isolation: IsolationProbe
    graph: GraphRunner
    settings: RunSettings
    walker: Callable[[Run], SubtaskWalker]
```

Replace the body of `Ports` so it reads:

```python
@dataclass(frozen=True)
class Ports:
    """The adapters `build_app` built, by module; what a reader gets here is what the program runs on."""

    profile: ProfilePorts
    projects: ProjectsPorts
    board: BoardPorts
    runstore: RunstorePorts
    harness: HarnessPorts
    workflow: WorkflowPorts
    runs: RunsPorts
```

- [ ] **Step 4a: Update the import and the calls in `build_app` (`unlit/bootstrap/app.py`)**

Line 13 becomes:

```python
from unlit.bootstrap.ports import (
    BoardPorts,
    HarnessPorts,
    Ports,
    ProfilePorts,
    ProjectsPorts,
    RunsPorts,
    RunstorePorts,
    WorkflowPorts,
)
```

(If `ruff` `I` wants a different order inside the parentheses, `uv run ruff check --fix unlit/bootstrap/app.py` fixes it.)

Lines 243-248 (from `workflow_board = ...` through the closing `)` of `_runs(...)`) become:

```python
    workflow_board = BoardModuleBoard(board, harness, files)
    workflow_ports, workflow = _workflow(files=files, edges=edges, harness=harness, runstore=runstore, board=workflow_board)
    runs_ports, runs = _runs(
        settings=settings, clock=clock, runstore=runstore, harness=harness, workflow=workflow, board=workflow_board,
        profile=profile,
    )
```

Lines 265-271 (`ports=Ports(...)`) become:

```python
        ports=Ports(
            profile=profile_ports,
            projects=projects_ports,
            board=board_ports,
            runstore=runstore_ports,
            harness=harness_ports,
            workflow=workflow_ports,
            runs=runs_ports,
        ),
```

- [ ] **Step 4b: Rewrite `_workflow` (`unlit/bootstrap/app.py:584-651`)**

Replace the whole function, from `def _workflow(` to the closing `)` of `return WorkflowController(...)`, with the code below. Every adapter keeps the arguments it has today; the four adapters that were built inline (`LocalDispatchFiles(files)`, `TempScratch()`, `LocalRepoDocReader(files)`, `PygentsEngine()`) move into the ports unchanged; `board` is the object passed in; every service reads its adapter from `ports`.

```python
def _workflow(
    *, files: LocalFiles, edges: Edges, harness: HarnessController, runstore: RunstoreController, board: BoardModuleBoard
) -> tuple[WorkflowPorts, WorkflowController]:
    clock = edges.clock
    git = edges.git
    ports = WorkflowPorts(
        files=DiskFiles(files),
        lock=HarnessRepositoryLock(harness),
        journal=RunstoreJournal(runstore),
        recorded=RunstoreRecordedRuns(runstore),
        roles=PackagedRoleFiles(files),
        dispatch_files=LocalDispatchFiles(files),
        launcher=HarnessLauncher(harness),
        logs=LocalSuiteLogs(files),
        board=board,
        repo_docs=LocalRepoDocReader(files),
        scratch=TempScratch(),
        engine=PygentsEngine(),
    )

    attempts = AttemptService(ports.dispatch_files)
    gates = GateEvaluationService()
    sleeper = edges.sleeper
    runner = edges.commands
    verify = VerifyService(runner, ports.logs)
    checks = CheckService(runner, ports.logs, ports.files, git)
    worktree = WorktreeService(git, ports.files, ports.lock, StaleBaseService(git, ports.lock))
    merge_gate = MergeGateService(git, ports.files)
    rollup = RollupService(ports.board)
    declared = DeclaredWorkflowsService(
        worktree,
        PlanCheckService(ports.files),
        DocsCommitService(git, ports.files, DocsBackfillService(git, ports.scratch, clock)),
        rollup,
        verify,
        merge_gate,
        checks,
        ports.roles,
    )

    def agent_runner(settings: RunnerSettings, stop: StopSignal) -> AgentRunnerService:
        return AgentRunnerService(
            roles=ports.roles, launcher=ports.launcher, journal=ports.journal, attempts=attempts, gates=gates, clock=clock,
            settings=settings, sleeper=sleeper, stop=stop, recorded=ports.recorded, cancelled=ThreadBridge.cancelled,
        )

    def checkpoints(run: RunPlace) -> CheckpointService:
        return CheckpointService(journal=ports.journal, attempts=attempts, wall_clock=clock, run=run, recorded=ports.recorded)

    def steps(settings: StepSettings) -> StepRunnerService:
        return StepRunnerService(
            journal=ports.journal, attempts=attempts, gates=gates, clock=clock, settings=settings,
            cancelled=ThreadBridge.cancelled,
        )

    walk = WalkService(
        engine=ports.engine,
        workflows=declared,
        worktree=worktree,
        files=ports.files,
        repo_docs=ports.repo_docs,
        agent_runner=agent_runner,
        checkpoints=checkpoints,
        steps=steps,
        clock=clock,
    )
    return ports, WorkflowController(
        walk,
        worktree=worktree,
        integrate=IntegrateService(git, worktree),
        merge_gate=merge_gate,
        repository=RepositoryGitService(git, ports.lock),
        suite=SuiteVerdictService(verify),
        checks=checks,
        rollup=rollup,
        workflows=declared,
    )
```

Note on order: `PygentsEngine()`, `LocalRepoDocReader(files)` and `TempScratch()` are now built before the services instead of inside the calls. Their constructors only store arguments (`TempScratch.__init__` stores `parent=None` and builds a `LocalFiles()`; `LocalRepoDocReader.__init__` stores `files`; `PygentsEngine` takes no arguments), so the order changes no behaviour.

- [ ] **Step 4c: Rewrite `_runs` (`unlit/bootstrap/app.py:654-733`)**

Replace the whole function, from `def _runs(` to the closing `)` of `return RunsController(...)`, with the code below. `walker` is defined before the ports and becomes the `walker` field; `drivers`, `supervisors` and `integrations` call `ports.walker`; the inline `ProfileRunSettings(profile)` moves into the ports unchanged; every service reads its adapter from `ports`. `described`/`phases` still read the controller `workflow`.

```python
def _runs(
    *,
    settings: Settings,
    clock: Clock,
    runstore: RunstoreController,
    harness: HarnessController,
    workflow: WorkflowController,
    board: BoardModuleBoard,
    profile: ProfileController,
) -> tuple[RunsPorts, RunsController]:
    layout = StoreLayout(settings.data_dir)

    def walker(run: Run) -> WorkflowSubtaskWalker:
        return WorkflowSubtaskWalker(workflow, run, layout.run_path(run.id))

    ports = RunsPorts(
        records=RunstoreRunRecords(runstore),
        outbox=RunstoreOutboxRecords(runstore),
        board=BoardModuleRunsBoard(board),
        steps=WorkflowControllerSteps(workflow),
        detacher=HarnessRunDetacher(harness),
        isolation=HarnessIsolationProbe(harness),
        graph=GrafoGraphRunner(),
        settings=ProfileRunSettings(profile),
        walker=walker,
    )
    described = {each.name: each for each in workflow.describe_workflows(DescribeWorkflows()).workflows}
    phases = AgentPhases(
        task=described["task"].agent_phases,
        milestone=tuple(dict.fromkeys((*described["task"].agent_phases, *described["integrate"].agent_phases))),
    )

    def drivers(run: Run) -> SubtaskDriveService:
        return SubtaskDriveService(ports.walker(run))

    comments = CommentOutboxService(ports.outbox, ports.board, clock)
    posters = partial(RunCommentService, comments, clock)

    def supervisors(run: Run, poster: RunCommentService) -> SuperviseService:
        bases = BasesService(ports.steps, ports.walker(run), ports.records)
        lane = LaneService(
            ports.records, ports.board, bases, BaseOnlyLaneService(bases, ports.records, poster), drivers(run),
            StoryRecorderService, poster,
        )
        return SuperviseService(ports.graph, lane)

    def integrations(run: Run) -> IntegrationService:
        return IntegrationService(ports.steps, ports.walker(run), ports.records)

    upkeep = RepositoryUpkeepService(ports.steps)
    census = StoryCensusService(ports.steps)
    milestone_resume = MilestoneResumeService(ports.records)
    engine = MilestoneEngineService(
        ports.records, PlanRecordService(ports.records), upkeep, milestone_resume, comments, posters, supervisors,
        integrations, clock, ports.steps.workflow_digests,
    )
    story_preflights = StoryPreflightService(ports.records, ports.board, clock, upkeep, census)
    milestone_preflights = MilestonePreflightService(ports.records, ports.board, clock, milestone_resume, upkeep, census)
    board_preflights = BoardPreflightService(ports.records, ports.board, ports.steps, clock)
    card_preflights = CardPreflightService(ports.records, ports.board, clock, CardBranchService(ports.steps))
    milestones = MilestoneRunService(milestone_preflights, engine)
    cards = CardRunService(card_preflights, ports.records, drivers, comments, clock)
    board_runs = BoardRunService(board_preflights, milestones.run_async, ports.graph)
    task_resumes = TaskResumeService(ports.records, ports.board, drivers, comments, clock, ports.steps.workflow_digests)

    return ports, RunsController(
        cards,
        StoryRunService(story_preflights, engine),
        milestones,
        board_runs,
        DetachRunService(
            cards, card_preflights, story_preflights, milestone_preflights, engine, ports.records, ports.detacher,
            HandOffService(ports.records, ports.detacher),
        ),
        DetachBoardService(board_preflights, board_runs, ports.detacher, clock),
        DryRunService(ports.board, census, board_preflights),
        control=RunsControlService(ports.records),
        reset=ResetService(ports.records, clock),
        resume=ResumeService(ports.records, clock, ports.isolation, task_resumes, milestones, phases=phases),
        flags=RunFlagsService(
            ports.records, RunSettingsService(ports.settings), phases, isolation=ports.isolation,
            base=BaseBranchService(ports.steps), workflows=ports.steps,
        ),
        check=ShapeCheckService(ports.records, ports.board),
    )
```

Note on order: the adapters `RunstoreRunRecords`, `RunstoreOutboxRecords`, `BoardModuleRunsBoard`, `WorkflowControllerSteps`, `HarnessRunDetacher`, `HarnessIsolationProbe` only store their argument in `__init__` (`RunstoreRunRecords` also sets `_root = None`), and `ProfileRunSettings(profile)` only stores `profile`, so building them before `described` changes no behaviour. `walker` closes over `workflow` and `layout` exactly as before.

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest tests/acceptance/test_edges.py -q`
Expected: 6 passed.

- [ ] **Step 6: Check that every field is the object its service holds**

A one-off check, not a test (no test reads private controller attributes). Do not check this by object reachability from the controllers: the closures `agent_runner`, `checkpoints`, `steps`, `drivers`, `supervisors` and `integrations` capture the whole `ports` object, so every field is reachable through it even when a service holds a second instance; such a check cannot fail. Instead, check that each adapter is constructed exactly once in `app.py` (inside `WorkflowPorts(...)` / `RunsPorts(...)`, or `build_app` for `BoardModuleBoard`), so no service can hold a second instance, and that no old local name survives. Run from the worktree root:

```bash
for name in 'DiskFiles(' 'HarnessRepositoryLock(' 'RunstoreJournal(' 'RunstoreRecordedRuns(' 'PackagedRoleFiles(' \
    'LocalDispatchFiles(' 'HarnessLauncher(' 'LocalSuiteLogs(' 'LocalRepoDocReader(' 'TempScratch(' 'PygentsEngine(' \
    'RunstoreRunRecords(' 'RunstoreOutboxRecords(' 'BoardModuleRunsBoard(' 'WorkflowControllerSteps(' \
    'HarnessRunDetacher(' 'HarnessIsolationProbe(' 'GrafoGraphRunner(' 'ProfileRunSettings(' 'BoardModuleBoard('; do
  printf '%s %s\n' "$name" "$(grep -c -F "$name" unlit/bootstrap/app.py)"
done
sed -n '/^def _workflow(/,/^def _cli(/p' unlit/bootstrap/app.py | grep -nE '\b(disk|board_port)\b|[^.]\bwalker\(run\)' || echo "no old locals"
```

Expected: 20 lines each ending in `1` (every adapter is built once, as before the change), then `no old locals`. Then read `_workflow` and `_runs` once against the table of spec section 3.2: every service argument that was a local adapter is now `ports.<field>`. A count above 1 means a second instance: make the service read `ports.<field>` instead (Step 4b/4c). `ruff` (`F821`/`F841`) in Step 7 also catches a removed local still referenced or a port built and left unused.

- [ ] **Step 7: Run the gates**

Run:
```bash
timeout 900 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all three green. `pytest -q` covers every existing acceptance test (Review Focus 5). If `xarch` `dead-code` lists a field of `WorkflowPorts` or `RunsPorts` as read by tests only, make the builder read that field when it builds the services (Step 4b/4c). Never extend `guards.dead-code.known`. If `ruff` reports import order or line length, run `uv run ruff check --fix unlit/bootstrap/ports.py unlit/bootstrap/app.py` and wrap any line over 140 characters by hand, then re-run.

- [ ] **Step 8: Commit**

The workflow adds the `Plan-Hash` trailer on card branches; if you commit by hand, end the message with the `Plan-Hash: <hash>` trailer the docs commit of this plan carries (`git log -1 --format=%B -- docs/superpowers/plans/rc-07-bootstrap-the-app-0812af26.md`).

```bash
git add unlit/bootstrap/ports.py unlit/bootstrap/app.py tests/acceptance/test_edges.py
git commit -m "bootstrap: the app hands out the ports of workflow and runs" -m "App.ports holds the adapters build_app built for workflow and runs (WorkflowPorts, RunsPorts in unlit/bootstrap/ports.py); _workflow and _runs build their ports first and every service from their fields, so the object on App.ports is the one the services hold. App.ports now carries all seven modules.

The card's test sketch disagrees with the code, and the code wins:
- the profile has no top-level verify array, so the test writes [verify] commands = [\"true\"];
- profile_values is never None, so the test asserts .verify == (\"true\",);
- the acceptance tier drives commands, so the test runs runs through the CLI and reads App.ports afterwards;
- the test closes both SQLite handles in finally, as its neighbours do."
```

---

## Self-review against the spec

1. **Spec coverage.** §3.1 (two frozen dataclasses, field order and types, `journal` typed by `RunstoreJournal` with a docstring saying so, `walker: Callable[[Run], SubtaskWalker]`, `Ports` gains `workflow`, `runs` after `harness`, edges not duplicated) → Step 3. §3.2 (builders build ports from today's adapters and arguments, services from fields, return `(ports, controller)`, five inline adapters hoisted, `walker` defined before `RunsPorts` and called as `ports.walker`, `describe_workflows` still read from the controller) → Steps 4a-4c, checked in Step 6. §3.3 (no new errors) → no new code path. §4 deviations → Step 1 test shape and Step 8 commit body. §5 test → Steps 1, 2, 5; dead-code → Step 7; regression → Step 7. §6 out of scope → Global Constraints. §7 done-when → Steps 5, 7, 8.
2. **Placeholder scan.** Every code step shows its code; Step 6's check is complete and states its expected output (20 count lines of `1`, then `no old locals`).
3. **Type consistency.** Field names in Step 3 (`files` ... `engine`; `records` ... `walker`) are the names used in Steps 1, 4b, 4c and 6. `_workflow -> tuple[WorkflowPorts, WorkflowController]` and `_runs -> tuple[RunsPorts, RunsController]` are unpacked so in 4a. Port classes and modules match the files in `unlit/modules/workflow/application/ports/` and `unlit/modules/runs/application/ports/`.
4. **Review Focus.** Item 1 → Step 6; item 2 → Step 1 `one_board`; item 3 → Step 1 `verify`; item 4 → Steps 6 and 7; item 5 → Step 7.
<!-- task-pipeline: validated -->
