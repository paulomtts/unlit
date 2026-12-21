# RC.06 bootstrap: the app hands out the ports of runstore and harness: design

Card `fa5bd4df` (milestone M09 Real-code tests, story SA Foundations). Plan: Story A, Task 6 of
`docs/superpowers/plans/2026-12-09-real-code-tests.md` (commit `f649c345`, lines 289-320). Parent spec:
`docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (commit `f649c345`), referred to below as **RCT**.
Neither file is in this checkout's tree; read them with `git show f649c345:<path>`. The sibling card RC.05
(`docs/superpowers/specs/rc-05-bootstrap-the-app-99eac67a.md`, landed as `53459bf7`) set the shape this card follows.

## 1. Goal

A test can read the adapters `bootstrap/` built for the runstore and harness modules from the app itself, and they
are the very objects the services of those modules hold. Production builds those services from the same objects.
Nothing else about the program changes.

## 2. Inherited constraints

- RCT 5.2 (lines 341-362): `App.ports` holds the adapters `bootstrap/` built, typed by their port `Protocol`s, in frozen
  dataclasses in `unlit/bootstrap/ports.py`; each `_<module>(...)` builder of `app.py` builds its `<Module>Ports` first
  and builds its services from it.
- RCT 5.2 (lines 352-354): the field sets, in this order: `runstore: RunstorePorts` (`status_reader`, `runs_reader`,
  `events_reader`, `logs_reader`, `watch_reader`, `attempt_files`, `folders`, `holds`, `reads`, `backups`,
  `control_requests`, `store_folders`, `journal`); `harness: HarnessPorts` (`log_tail`, `run_folders`, `detach_files`,
  `project_locks`).
- RCT 10 (lines 508-517): no change of behaviour of `unlit`; `bootstrap/` gains only the seam of 5.1 (RC.04) and the
  ports of 5.2.
- Plan Task 5 step 4, which binds this task too: if `xarch` `dead-code` lists a field as read by tests only, the
  builder must read that field when it builds the services; `guards.dead-code.known` is not extended.
- Repository rules (`CLAUDE.md`, `AGENTS.md`, the plan's Global Constraints): no `#` comments in `unlit/` or `tests/`;
  docstrings state the contract only; `uv run xarch where <path>` before creating a file; no test reads the wall
  clock; the profile `architecture/unlit/unlit.yaml` is not edited; the repository is public; gates
  `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` all green.

## 3. Observable behaviour

### 3.1 `unlit.bootstrap.ports`

Two new `@dataclass(frozen=True)` classes, each with a contract-only docstring in the wording of their neighbours
("The adapters the runstore module's services run on, one object each: the very objects they hold."). Assigning to a
field raises `FrozenInstanceError`.

- `RunstorePorts`, in this order, every type from `unlit/modules/runstore/application/ports/`:
  `status_reader: StatusReader`, `runs_reader: RunsReader`, `events_reader: EventsReader`, `logs_reader: LogsReader`,
  `watch_reader: WatchReader`, `attempt_files: AttemptFiles`, `folders: RepoFolders`, `holds: RunHolds`,
  `reads: RunReads`, `backups: Backups`, `control_requests: ControlRequests`, `store_folders: StoreFolders`,
  `journal: RunJournal`.
- `HarnessPorts`, in this order, every type from `unlit/modules/harness/application/ports/`: `log_tail: LogTail`,
  `run_folders: RunFolders`, `detach_files: DetachFiles`, `project_locks: ProjectLocks`.
- `Ports` gains `runstore: RunstorePorts` and `harness: HarnessPorts`, after `board`. Workflow and runs stay out
  (Task 7).

The edges (`Polls`, `Processes`, `Detacher`, `ProcessLauncher`, `ProbeRunner`, `Reexec`) are not ports here: they stay
on `Edges` (RCT 5.1) and are not duplicated on `Ports`.

### 3.2 The builders

`_runstore` and `_harness` build their ports from the same adapters, with the same arguments, that they build today,
then build every service from the ports' fields, and return the ports with what they return today
(`_runstore` -> `(ports, controller, run_store)`, `_harness` -> `(ports, controller)`). `build_app` puts both on
`App.ports`. One rule binds every field: **the object on `App.ports` is the object the services hold.**

Field to service, as the wiring is today:

| Field | Adapter built today | Held by |
|---|---|---|
| `status_reader` | `DbStatusReader(...)` | `StatusService(reader=)` |
| `runs_reader` | `DbRunsReader(...)` | `RunsService(reader=)` |
| `events_reader` | `DbEventsReader(...)` | `EventsService(reader=)` |
| `logs_reader` | `DbLogsReader(...)` | `LogsService(reader=)` |
| `watch_reader` | `DbWatchReader(...)` | `WatchService(reader=)` |
| `attempt_files` | `LocalAttemptFiles(tree=LocalRunTree(layout, files), layout=layout)` | `LogsService(files=)` |
| `folders` | `LocalRepoFolders(files)` | every service's `folders=`, `HoldService`, `RecordReadService` |
| `holds` | `DbRunHolds(...)` | `HoldService(holds, ...)` |
| `reads` | `DbRunReads(...)` | `RecordReadService(reader=)` |
| `backups` | `SqliteBackups(...)`, today built inline in the `BackupService(...)` call | `BackupService(backups=)` |
| `control_requests` | `DbControlRequests(...)`, today inline in `ControlService(...)` | `ControlService(reader=)` |
| `store_folders` | `LocalRunTree(layout, files)`, today inline in `StoreFoldersService(...)` | `StoreFoldersService` |
| `journal` | the same `DbRunHolds` object as `holds` | `JournalService(...)` |
| `log_tail` | `LocalLogTail(files)` | `LimitService` |
| `run_folders` | `RunstoreRunFolders(runstore)` | `DetachService(folders=)` |
| `detach_files` | `LocalDetachFiles()` | `DetachService(files=)` |
| `project_locks` | `ProcessProjectLocks(ProcessLocks(data_dir))` | `LockService` |

- `journal` and `holds` are one object (`DbRunHolds` implements both `RunHolds` and `RunJournal`):
  `ports.runstore.journal is ports.runstore.holds`. `JournalService` is built from `ports.journal`, `HoldService`
  from `ports.holds`. The class `StoreRunJournal`, passed into `DbRunHolds(journal=...)`, is not this field.
- The three inline adapters (`backups`, `control_requests`, `store_folders`) are hoisted into the ports with
  unchanged arguments. The other `LocalRunTree`, `DbCheckpoints`, `DbOutbox` and `RunReplay` instances built inside
  adapters are internal pieces, not ports; they stay as they are (building them once instead would be a change of
  wiring this card does not make).
- Every other line of `app.py`, and every behaviour of every command, is unchanged.

### 3.3 Error paths

None new. The change adds no input and no failure; a construction error of an adapter surfaces from `build_app`
exactly as today. `LogTail.tail` of a missing file still returns `None`; `RepoFolders.locate` of a path that is no
folder still returns `(resolved, False)`; neither is changed or newly tested here.

## 4. Where the card and the code disagree (the code wins)

1. The plan's tests read the ports with no command. `xarch where tests/acceptance/test_edges.py` says an acceptance
   test builds the app, runs one command and asserts its output and exit code (RC.05 met the same point the same way).
   Each test below therefore first runs `unlit runs` through the CLI (it needs no `init` and answers
   `{"ok": true, "data": {"runs": [], ...}}` with exit 0 over an empty sandbox), then reads `App.ports`. No harness
   command runs without a child process, so the harness test also runs `runs`; its assertion stays the plan's.
2. The plan asserts `locate(tmp_path) == (tmp_path, True)`. `LocalRepoFolders.locate` returns the path with symlinks
   resolved; the expected value is `(folder.resolve(), True)`.
3. The plan's snippets never close the two SQLite handles; the tests close them with `_closed(app)` in `finally`, as
   their neighbours do.
4. `_runstore` returns `(RunstoreController, SqliteClient)` today; with the ports it returns a 3-tuple.

## 5. Tests

| Test | Tier | Why this tier |
|---|---|---|
| `tests/acceptance/test_edges.py::test_the_runstore_port_locates_the_folder_the_controller_locates` | acceptance | It builds the app with `build_app`, runs `runs` through the real CLI over real disk and SQLite in `tmp_path`, and reads `App.ports.runstore`; nothing is faked, and the file holds the tests of the `bootstrap/` seam. |
| `tests/acceptance/test_edges.py::test_the_harness_port_reads_the_log_the_controller_reads` | acceptance | Same wiring; reads `App.ports.harness.log_tail` over a real file in `tmp_path`. |

Shapes (names from the plan; the planner may adjust to the code, not the assertions):

```python
def test_the_runstore_port_locates_the_folder_the_controller_locates(settings: Settings, tmp_path: Path, monkeypatch):
    folder = tmp_path / "home"
    folder.mkdir()
    monkeypatch.chdir(folder)
    app = build_app(settings)
    try:
        listed = _data(app, ["runs"])
        located = app.ports.runstore.folders.locate(folder)
        one_journal = app.ports.runstore.journal is app.ports.runstore.holds
    finally:
        _closed(app)
    assert (listed["runs"], located, one_journal) == ([], (folder.resolve(), True), True)


def test_the_harness_port_reads_the_log_the_controller_reads(settings: Settings, tmp_path: Path, monkeypatch):
    folder = tmp_path / "home"
    folder.mkdir()
    monkeypatch.chdir(folder)
    log = tmp_path / "stdout.log"
    log.write_text("the last line\n", encoding="utf-8")
    app = build_app(settings)
    try:
        _data(app, ["runs"])
        tail = app.ports.harness.log_tail.tail(log)
    finally:
        _closed(app)
    assert tail is not None and "the last line" in tail
```

- Both fail before the change (`AttributeError`: `Ports` has no `runstore` / `harness`) and pass after.
- `journal is holds` pins section 3.2's one-object rule, the only field where a wrong reading of the RCT list
  (building a second `DbRunHolds`, or passing `StoreRunJournal`) would still type-check.
- That every other field feeds a service is enforced by `uv run xarch check --strict` (`dead-code`): a field read only
  by tests fails the gate. No test asserts object identity against private controller attributes.
- Regression: the three tests already in `test_edges.py` and the whole of `tests/acceptance/` stay green unchanged;
  they pin that `build_app(settings)` behaves as before (plan Review Focus item 4).

## 6. Out of scope

- The ports of workflow and runs (plan Task 7; RCT 5.2 lines 355-356).
- `tests/fakes/edges.py`, `wired_app` and the sandbox (plan Task 8; RCT 5.3).
- Building the shared internal pieces (`LocalRunTree`, `DbCheckpoints`, `DbOutbox`, `RunReplay`) once.
- Removing any fake or rewriting any test that uses one (the batch tasks).
- Any behaviour change of `unlit`; any edit to the profile, a guard, `guards.dead-code.known`, `tests/scenario/`,
  `tests/soak/`, `tests/architecture/test_rules.py`, or any row of `docs/project/engine-test-map/` (no test is renamed
  or removed).

## 7. Done when

- `RunstorePorts` and `HarnessPorts` are in `unlit/bootstrap/ports.py`; `Ports` has `runstore` and `harness`;
  `build_app` sets them, and `_runstore` / `_harness` build their services from them.
- The two tests of section 5 pass; `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` are green.
- Commit message: `bootstrap: the app hands out the ports of runstore and harness`, its body naming the deviations of
  section 4, with the `Plan-Hash` trailer the workflow requires on card branches.

---

# RC.06 bootstrap: the app hands out the ports of runstore and harness Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `App.ports.runstore` and `App.ports.harness` hold the adapters `build_app` built for those modules, and they are the very objects the services hold.

**Architecture:** Two new frozen dataclasses `RunstorePorts` and `HarnessPorts` in `unlit/bootstrap/ports.py`; `Ports` gains `runstore` and `harness` after `board`. `_runstore` and `_harness` in `unlit/bootstrap/app.py` build their ports first (same adapters, same arguments as today), build every service from the ports' fields, and return the ports with what they return today. RC.05 (`53459bf7`) set this exact shape for profile, projects and board.

**Tech Stack:** Python 3, dataclasses, Typer (`CliRunner`), pytest, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/rc-06-bootstrap-the-app-fa5bd4df.md` (prepended above).

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (tool directives like `# noqa` stay). The `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only: no history, implementation or comparison with `am`.
- No change of behaviour of `unlit`; `bootstrap/` gains only the ports of RCT 5.2.
- If `xarch` `dead-code` lists a field as read by tests only, the builder must read that field when it builds the services; `guards.dead-code.known` is not extended.
- Never edit `architecture/unlit/unlit.yaml`, a guard, `tests/scenario/`, `tests/soak/`, `tests/architecture/test_rules.py`, or `docs/project/engine-test-map/`.
- No test reads the wall clock.
- The repository is public: no private names or personal paths in code, tests or commit messages.
- Gates, all green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Workflow and runs ports stay out (Task 7). The edges (`Polls`, `Processes`, `Detacher`, `ProcessLauncher`, `ProbeRunner`, `Reexec`) stay on `Edges` and are not put on `Ports`.
- The internal pieces built inside adapters (`LocalRunTree` inside `LocalAttemptFiles` and `SqliteBackups`, `DbCheckpoints`, `DbOutbox`, `RunReplay`, `DbRunRows`) stay exactly as they are.

## Review Focus

1. A second `DbRunHolds` built for `journal`, or `StoreRunJournal` passed as `journal`: it type-checks but breaks "one object". Expected: `ports.runstore.journal is ports.runstore.holds`. Pinned by the runstore test (Step 1) and Step 6.
2. A field on `App.ports` that is a fresh instance instead of the one a service holds (e.g. building `LocalRepoFolders(files)` twice). Expected: every field is the service's object. Pinned by the identity script in Step 6.
3. A field read only by tests. Expected: every field feeds a service. Pinned by `uv run xarch check --strict` (`dead-code`) in Step 7.
4. `build_app(settings)` behaves as before for every command. Expected: the whole existing suite, including the three tests already in `test_edges.py`, stays green unchanged. Pinned by Step 7.
5. `locate` returns the symlink-resolved path, so a `tmp_path` under a symlinked temp root would not compare equal to the raw path. Expected: compare to `folder.resolve()`. Pinned by the Step 1 assertion.

---

### Task 1: Runstore and harness ports on the app

**Files:**
- Modify: `unlit/bootstrap/ports.py` (imports at top; new classes before `Ports`; `Ports` fields at the end)
- Modify: `unlit/bootstrap/app.py:13` (import), `:241-242` (builder calls), `:265` (`Ports(...)`), `:402-539` (`_runstore`), `:542-566` (`_harness`)
- Test: `tests/acceptance/test_edges.py` (append two tests)

**Interfaces:**
- Consumes: `Ports`, `ProfilePorts`, `ProjectsPorts`, `BoardPorts` from `unlit/bootstrap/ports.py` (RC.05); the helpers `_data(app, args) -> dict` and `_closed(app) -> None` and the `settings` fixture already used in `tests/acceptance/test_edges.py`.
- Produces:
  - `RunstorePorts(status_reader: StatusReader, runs_reader: RunsReader, events_reader: EventsReader, logs_reader: LogsReader, watch_reader: WatchReader, attempt_files: AttemptFiles, folders: RepoFolders, holds: RunHolds, reads: RunReads, backups: Backups, control_requests: ControlRequests, store_folders: StoreFolders, journal: RunJournal)`, frozen.
  - `HarnessPorts(log_tail: LogTail, run_folders: RunFolders, detach_files: DetachFiles, project_locks: ProjectLocks)`, frozen.
  - `Ports(profile, projects, board, runstore: RunstorePorts, harness: HarnessPorts)`.
  - `_runstore(...) -> tuple[RunstorePorts, RunstoreController, SqliteClient]`; `_harness(...) -> tuple[HarnessPorts, HarnessController]`.

- [ ] **Step 1: Write the failing tests**

Run `uv run xarch where tests/acceptance/test_edges.py` first: an acceptance test builds the app, runs one command and asserts its output. Each test therefore runs `unlit runs` through the CLI (it needs no `init` and answers `{"ok": true, "data": {"runs": [], ...}}` over an empty sandbox) and then reads `App.ports`.

Append to the end of `tests/acceptance/test_edges.py` (the imports `Path`, `build_app`, `Settings` are already at the top of the file):

```python


def test_the_runstore_port_locates_the_folder_the_controller_locates(settings: Settings, tmp_path: Path, monkeypatch):
    folder = tmp_path / "home"
    folder.mkdir()
    monkeypatch.chdir(folder)
    app = build_app(settings)
    try:
        listed = _data(app, ["runs"])
        located = app.ports.runstore.folders.locate(folder)
        one_journal = app.ports.runstore.journal is app.ports.runstore.holds
    finally:
        _closed(app)
    assert (listed["runs"], located, one_journal) == ([], (folder.resolve(), True), True)


def test_the_harness_port_reads_the_log_the_controller_reads(settings: Settings, tmp_path: Path, monkeypatch):
    folder = tmp_path / "home"
    folder.mkdir()
    monkeypatch.chdir(folder)
    log = tmp_path / "stdout.log"
    log.write_text("the last line\n", encoding="utf-8")
    app = build_app(settings)
    try:
        _data(app, ["runs"])
        tail = app.ports.harness.log_tail.tail(log)
    finally:
        _closed(app)
    assert tail is not None and "the last line" in tail
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest tests/acceptance/test_edges.py -q`
Expected: the two new tests FAIL with `AttributeError: 'Ports' object has no attribute 'runstore'` / `... 'harness'`; the three existing tests PASS.

If a new test instead fails inside `_data(app, ["runs"])` (non-zero exit or `ok` false), stop and inspect the output: the test's first line of evidence must be the command, and it must pass before the change too.

- [ ] **Step 3: Add the dataclasses to `unlit/bootstrap/ports.py`**

Add these imports to the import block, keeping it sorted (ruff `I` will tell you if not; `uv run ruff check --fix unlit/bootstrap/ports.py` sorts them):

```python
from unlit.modules.harness.application.ports.detach_files import DetachFiles
from unlit.modules.harness.application.ports.log_tail import LogTail
from unlit.modules.harness.application.ports.project_locks import ProjectLocks
from unlit.modules.harness.application.ports.run_folders import RunFolders
from unlit.modules.runstore.application.ports.attempt_files import AttemptFiles
from unlit.modules.runstore.application.ports.backups import Backups
from unlit.modules.runstore.application.ports.control_requests import ControlRequests
from unlit.modules.runstore.application.ports.events_reader import EventsReader
from unlit.modules.runstore.application.ports.logs_reader import LogsReader
from unlit.modules.runstore.application.ports.repo_folders import RepoFolders
from unlit.modules.runstore.application.ports.run_holds import RunHolds
from unlit.modules.runstore.application.ports.run_journal import RunJournal
from unlit.modules.runstore.application.ports.run_reads import RunReads
from unlit.modules.runstore.application.ports.runs_reader import RunsReader
from unlit.modules.runstore.application.ports.status_reader import StatusReader
from unlit.modules.runstore.application.ports.store_folders import StoreFolders
from unlit.modules.runstore.application.ports.watch_reader import WatchReader
```

Insert these two classes after `BoardPorts` and before `Ports`:

```python
@dataclass(frozen=True)
class RunstorePorts:
    """The adapters the runstore module's services run on, one object each: the very objects they hold. `journal` and
    `holds` are one object."""

    status_reader: StatusReader
    runs_reader: RunsReader
    events_reader: EventsReader
    logs_reader: LogsReader
    watch_reader: WatchReader
    attempt_files: AttemptFiles
    folders: RepoFolders
    holds: RunHolds
    reads: RunReads
    backups: Backups
    control_requests: ControlRequests
    store_folders: StoreFolders
    journal: RunJournal


@dataclass(frozen=True)
class HarnessPorts:
    """The adapters the harness module's services run on, one object each: the very objects they hold."""

    log_tail: LogTail
    run_folders: RunFolders
    detach_files: DetachFiles
    project_locks: ProjectLocks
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
```

- [ ] **Step 4a: Update the import and the calls in `build_app` (`unlit/bootstrap/app.py`)**

Line 13 becomes:

```python
from unlit.bootstrap.ports import BoardPorts, HarnessPorts, Ports, ProfilePorts, ProjectsPorts, RunstorePorts
```

Lines 241-242 become:

```python
    runstore_ports, runstore, run_store = _runstore(settings=settings, files=files, edges=edges, version=version)
    harness_ports, harness = _harness(files=files, edges=edges, runstore=runstore, data_dir=settings.data_dir)
```

Line 265 becomes:

```python
        ports=Ports(
            profile=profile_ports,
            projects=projects_ports,
            board=board_ports,
            runstore=runstore_ports,
            harness=harness_ports,
        ),
```

- [ ] **Step 4b: Rewrite `_runstore` (`unlit/bootstrap/app.py:402-539`)**

Replace the whole function, from `def _runstore(` to its closing `)` of the return tuple, with the code below. Every adapter keeps the arguments it has today; the three adapters that were built inline (`SqliteBackups`, `DbControlRequests`, the `LocalRunTree` of `StoreFoldersService`) move into the ports unchanged; `journal` is the `holds` object; every service reads its adapter from `ports`.

```python
def _runstore(
    *, settings: Settings, files: LocalFiles, edges: Edges, version: str
) -> tuple[RunstorePorts, RunstoreController, SqliteClient]:
    clock = edges.clock
    ids = edges.ids
    layout = StoreLayout(settings.data_dir)
    db_path = layout.db_path
    run_store = SqliteClient(db_path, ())
    database = RunsDatabase(db_path, ids)
    queries = RunQueries(run_store)
    events = DbEvents(run_store)
    leases = DbLeases(run_store)
    projects = DbProjects(run_store, files)
    processes = edges.processes
    holds = DbRunHolds(
        client=run_store,
        database=database,
        projects=projects,
        leases=leases,
        events=events,
        rows=DbRunRows(run_store),
        checkpoints=DbCheckpoints(run_store),
        outbox=DbOutbox(run_store),
        queries=queries,
        clock=clock,
        ids=ids,
        processes=processes,
        replay=RunReplay(),
        retry=BusyRetry(),
        lease=Lease,
        control=LiveControl,
        journal=StoreRunJournal,
    )
    ports = RunstorePorts(
        status_reader=DbStatusReader(
            database=database,
            queries=queries,
            events=events,
            leases=leases,
            projects=projects,
            replay=RunReplay(),
        ),
        runs_reader=DbRunsReader(
            database=database,
            queries=queries,
            events=events,
            leases=leases,
            projects=projects,
        ),
        events_reader=DbEventsReader(
            database=database,
            queries=queries,
            events=events,
            projects=projects,
        ),
        logs_reader=DbLogsReader(
            database=database,
            queries=queries,
            projects=projects,
        ),
        watch_reader=DbWatchReader(
            database=database,
            queries=queries,
            events=events,
            projects=projects,
        ),
        attempt_files=LocalAttemptFiles(tree=LocalRunTree(layout, files), layout=layout),
        folders=LocalRepoFolders(files),
        holds=holds,
        reads=DbRunReads(
            database=database,
            projects=projects,
            leases=leases,
            events=events,
            checkpoints=DbCheckpoints(run_store),
            outbox=DbOutbox(run_store),
            queries=queries,
            replay=RunReplay(),
        ),
        backups=SqliteBackups(database=database, layout=layout, tree=LocalRunTree(layout, files), files=files),
        control_requests=DbControlRequests(
            client=run_store, database=database, projects=projects, queries=queries, leases=leases, events=events
        ),
        store_folders=LocalRunTree(layout, files),
        journal=holds,
    )

    status_service = StatusService(
        reader=ports.status_reader,
        folders=ports.folders,
        clock=clock,
        processes=processes,
    )
    runs_service = RunsService(
        reader=ports.runs_reader,
        folders=ports.folders,
        clock=clock,
        processes=processes,
    )
    events_service = EventsService(
        reader=ports.events_reader,
        folders=ports.folders,
    )

    logs_service = LogsService(
        reader=ports.logs_reader,
        files=ports.attempt_files,
        folders=ports.folders,
        polls=edges.logs_polls,
    )
    watch_service = WatchService(
        reader=ports.watch_reader,
        folders=ports.folders,
        polls=edges.watch_polls,
        version=version,
        runs_dir=layout.runs_path,
    )
    backup_service = BackupService(
        backups=ports.backups,
        clock=clock,
    )
    store_folders_service = StoreFoldersService(layout, ports.store_folders)
    control_service = ControlService(
        reader=ports.control_requests,
        folders=ports.folders,
        clock=clock,
        processes=processes,
    )

    return (
        ports,
        RunstoreController(
            status=status_service,
            runs=runs_service,
            events=events_service,
            logs=logs_service,
            watch=watch_service,
            backup=backup_service,
            folders=store_folders_service,
            journal=JournalService(ports.journal),
            control=control_service,
            holds=HoldService(ports.holds, ports.folders),
            reads=RecordReadService(reader=ports.reads, folders=ports.folders, clock=clock, processes=processes),
        ),
        run_store,
    )
```

Note on order: `holds` is now built before the readers. Every adapter constructor here only stores its arguments (`__init__` of `DbRunHolds`, `DbStatusReader`, `DbRunsReader`, `DbRunReads`, `SqliteBackups`, `DbControlRequests`, `LocalRunTree`, `LocalRepoFolders`, `LocalAttemptFiles` assigns fields and nothing else), so the order changes no behaviour.

- [ ] **Step 4c: Rewrite `_harness` (`unlit/bootstrap/app.py:542-566`)**

Replace the whole function with:

```python
def _harness(
    *, files: LocalFiles, edges: Edges, runstore: RunstoreController, data_dir: Path
) -> tuple[HarnessPorts, HarnessController]:
    clock = edges.clock
    ports = HarnessPorts(
        log_tail=LocalLogTail(files),
        run_folders=RunstoreRunFolders(runstore),
        detach_files=LocalDetachFiles(),
        project_locks=ProcessProjectLocks(ProcessLocks(data_dir)),
    )

    limit_service = LimitService(ports.log_tail, clock)
    reexec_neutral_service = ReexecNeutralService(edges.reexec)
    detach_service = DetachService(folders=ports.run_folders, files=ports.detach_files, detacher=edges.detacher)
    isolation_service = IsolationService(edges.probes)
    lock_service = LockService(ports.project_locks)
    launch_service = LaunchService(edges.launcher, isolation_service, limit_service)

    return ports, HarnessController(
        limits=limit_service,
        reexec_neutral=reexec_neutral_service,
        detach=detach_service,
        isolation=isolation_service,
        locks=lock_service,
        launch=launch_service,
    )
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest tests/acceptance/test_edges.py -q`
Expected: 5 passed.

- [ ] **Step 6: Check that every field is the object its service holds**

A one-off check, not a test (the spec forbids tests that read private controller attributes). It walks the object graph from each controller and reports whether each port object is reachable from it. Run from the worktree root:

```bash
UNLIT_CHECK_DIR=$(mktemp -d)
UNLIT_CHECK_DIR="$UNLIT_CHECK_DIR" timeout 120 uv run python - <<'PY'
import gc
import os
import types
from pathlib import Path

from unlit.bootstrap.app import build_app
from unlit.bootstrap.settings import Settings

root = Path(os.environ["UNLIT_CHECK_DIR"])
os.chdir(root)
app = build_app(Settings.from_env({"XDG_DATA_HOME": str(root / "data")}))


def reachable(start):
    seen, stack = set(), [start]
    while stack:
        current = stack.pop()
        if id(current) in seen or isinstance(current, (str, bytes, int, float, type, types.ModuleType)):
            continue
        seen.add(id(current))
        stack.extend(gc.get_referents(current))
    return seen


try:
    from_runstore = reachable(app.runstore)
    from_harness = reachable(app.harness)
    for name, value in vars(app.ports.runstore).items():
        print("runstore", name, id(value) in from_runstore)
    for name, value in vars(app.ports.harness).items():
        print("harness", name, id(value) in from_harness)
    print("journal is holds", app.ports.runstore.journal is app.ports.runstore.holds)
finally:
    app.store.close()
    app.run_store.close()
PY
rm -rf "$UNLIT_CHECK_DIR"
```

Expected: 18 lines, every one ending in `True`. A `False` means that field is a second instance the services never see: make the service read `ports.<field>` instead (Step 4b/4c).

- [ ] **Step 7: Run the gates**

Run:
```bash
timeout 900 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all three green. `pytest -q` covers every existing acceptance test (Review Focus 4). If `xarch` `dead-code` lists a field of `RunstorePorts` or `HarnessPorts` as read by tests only, make the builder read that field when it builds the services (Step 4b/4c). Never extend `guards.dead-code.known`. If `ruff` reports import order, run `uv run ruff check --fix unlit/bootstrap/ports.py unlit/bootstrap/app.py` and re-run.

- [ ] **Step 8: Commit**

The workflow adds the `Plan-Hash` trailer on card branches; if you commit by hand, end the message with the `Plan-Hash: <hash>` trailer the docs commit of this plan carries (`git log -1 --format=%B -- docs/superpowers/plans/rc-06-bootstrap-the-app-fa5bd4df.md`).

```bash
git add unlit/bootstrap/ports.py unlit/bootstrap/app.py tests/acceptance/test_edges.py
git commit -m "bootstrap: the app hands out the ports of runstore and harness" -m "App.ports holds the adapters build_app built for runstore and harness (RunstorePorts, HarnessPorts in unlit/bootstrap/ports.py); _runstore and _harness build their ports first and every service from their fields, so the object on App.ports is the one the services hold. journal and holds are one DbRunHolds object.

The card's test sketch disagrees with the code, and the code wins:
- the acceptance tier drives commands, so each test runs runs through the CLI and reads App.ports afterwards;
- LocalRepoFolders.locate resolves symlinks, so the expected path is folder.resolve();
- the tests close both SQLite handles in finally, as their neighbours do;
- _runstore now returns (ports, controller, run_store)."
```

---

## Self-review against the spec

1. **Spec coverage.** §3.1 (two frozen dataclasses, field order and types, `Ports` gains `runstore`, `harness` after `board`, edges not duplicated) → Step 3. §3.2 (builders build ports from today's adapters and arguments, services from fields, return shapes, `journal is holds`, three inline adapters hoisted, internal pieces unchanged) → Steps 4a-4c, checked in Step 6. §3.3 (no new errors) → no new code path. §4 deviations → Step 1 test shape and Step 8 commit body. §5 tests → Steps 1, 2, 5; regression → Step 7. §6 out of scope → Global Constraints. §7 done-when → Steps 5, 7, 8.
2. **Placeholder scan.** Every code step shows its code; Step 6's script is complete and states its expected output.
3. **Type consistency.** Field names in Step 3 (`status_reader` ... `journal`; `log_tail`, `run_folders`, `detach_files`, `project_locks`) are the names used in Steps 1, 4b, 4c and 6. `_runstore -> tuple[RunstorePorts, RunstoreController, SqliteClient]` and `_harness -> tuple[HarnessPorts, HarnessController]` are unpacked so in 4a.
4. **Review Focus.** Item 1 → Step 1 assertion and Step 6; item 2 → Step 6; item 3 → Step 7 (`xarch dead-code`); item 4 → Step 7; item 5 → the Step 1 assertion uses `folder.resolve()`.
<!-- task-pipeline: validated -->
