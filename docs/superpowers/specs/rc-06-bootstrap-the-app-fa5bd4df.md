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
