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
