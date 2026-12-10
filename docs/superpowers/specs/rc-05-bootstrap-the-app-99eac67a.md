# RC.05 bootstrap: the app hands out the ports of profile, projects and board: design

Card `99eac67a` (milestone M09 Real-code tests, story SA Foundations). Plan: Story A, Task 5 of
`docs/superpowers/plans/2026-12-09-real-code-tests.md` (commit `f649c345`, lines 256-288). Parent spec:
`docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (commit `f649c345`), referred to below as **RCT**.
Neither file is in this checkout's tree; read them with `git show f649c345:<path>`.

## 1. Goal

A test can read the adapters `bootstrap/` built for the profile, projects and board modules from the app itself, and
they are the very objects the controllers of those modules run on. Production builds its services from the same
objects, so what a test reads through `App.ports` is what the program reads. Nothing else about the program changes.

## 2. Inherited constraints

- RCT 5.2 (lines 341-362): `App` gains `ports`, the adapters `bootstrap/` built, typed by their port `Protocol`s, in a
  frozen dataclass `Ports` in `unlit/bootstrap/ports.py`; each `_<module>(...)` builder of `app.py` builds its
  `<Module>Ports` first and builds its services from it.
- RCT 5.2 (lines 347-350): the field sets: `profile: ProfilePorts` (`file`), `projects: ProjectsPorts` (`repo`,
  `backups`, `folder`), `board: BoardPorts` (`cards`, `comments`, `refs`, `issues`, `documents`, `tags`, `loader`,
  `current`, `backups`, `sources`, `snapshots`).
- RCT 10 (lines 515-516) and RCT 11 question 3 (line 531, settled yes): no change of behaviour of `unlit`; `bootstrap/`
  gains only the seam of 5.1 (landed in RC.04) and the ports of 5.2.
- Plan Task 5, step 4: if `xarch` `dead-code` lists a field as used by tests only, the builder must read that field
  when it builds the services; `guards.dead-code.known` is not extended.
- Repository rules (`CLAUDE.md`, `AGENTS.md`, the plan's Global Constraints): no `#` comments in `unlit/` or `tests/`;
  docstrings state the contract only; `uv run xarch where <path>` before creating a file; no test reads the wall
  clock; the profile `architecture/unlit/unlit.yaml` is not edited; gates `uv run pytest -q`, `uv run ruff check`,
  `uv run xarch check --strict` all green. The repository is public: no private names or personal paths.

## 3. Observable behaviour

### 3.1 `unlit.bootstrap.ports`

New module `unlit/bootstrap/ports.py` (`xarch where`: part `bootstrap/`, may import everything, no test of its own).
Modelled on `unlit/bootstrap/edges.py`: each class is `@dataclass(frozen=True)` with a contract-only docstring.
Assigning to any field raises `FrozenInstanceError`.

- `ProfilePorts`: `file: ProfileFile` (`unlit/modules/profile/application/ports/profile_file.py`).
- `ProjectsPorts`, in this order: `repo: ProjectRepo`, `backups: DocumentBackups` (the **projects** protocol,
  `unlit/modules/projects/application/ports/document_backups.py`), `folder: DataFolder`
  (`.../projects/application/ports/data_folder.py`).
- `BoardPorts`, in this order, all from `unlit/modules/board/application/ports/`: `cards: CardRepo`,
  `comments: CommentRepo`, `refs: RefRepo`, `issues: IssueRepo`, `documents: DocumentRepo`, `tags: TagRepo`,
  `loader: BoardLoader`, `current: CurrentProject`, `backups: DocumentBackups` (the **board** protocol,
  `document_backups.py`), `sources: SourceFiles`, `snapshots: SnapshotFile`.
- `Ports`: `profile: ProfilePorts`, `projects: ProjectsPorts`, `board: BoardPorts`. Only these three fields in this
  card; Tasks 6 and 7 add `runstore`, `harness`, `workflow`, `runs`.

The two `DocumentBackups` protocols share a name; `ports.py` imports at least one under an alias (for example
`DocumentBackups as BoardDocumentBackups`), mirroring the alias `app.py` already uses for the adapter (line 54).

### 3.2 `App.ports` and the builders

- `App` (`unlit/bootstrap/app.py:203-218`) gains the field `ports: Ports`, placed before `argv_warnings` (which has a
  default). `App` stays a mutable dataclass (`main.py:16` assigns `argv_warnings`).
- `_profile`, `_projects` and `_board` each build their `<Module>Ports` from the same adapters, with the same
  arguments, that they build today (`TomlProfileFile(files)`; `DbProjectRepo(store)`,
  `LocalDocumentBackups(files, data_dir / "docs")`, `LocalDataFolder(store, files, data_dir)`; the seven `Db*` board
  adapters over `store`, `ProjectsCurrentProject(projects)`, `BoardDocumentBackups(files, data_dir / "docs")`,
  `LocalSourceFiles(files)`, `LocalSnapshotFile(files)`), then build every service from the ports' fields rather
  than from separate locals, and return `(ports, controller)`.
- `build_app` puts `Ports(profile=..., projects=..., board=...)` on `App.ports`. One adapter instance per field: the
  object on `App.ports` is the object every service of that module holds. No adapter is built twice.
- Every other line of `app.py`, and every behaviour of every command, is unchanged.

### 3.3 Error paths

None new. The change adds no input and no failure; a construction error of an adapter surfaces from `build_app`
exactly as it does today.

## 4. Where the card and the code disagree (the code wins)

1. The plan's test calls `app.board.add_card(...)`. `BoardController` has no `add_card`; the method is
   `add(cmd: AddCard) -> AddCardResult` (`unlit/modules/board/application/controller.py:197`), whose success is
   `Added(detail)`.
2. The plan's test calls the controllers directly from `tests/acceptance/`. `xarch where tests/acceptance/test_edges.py`
   says an acceptance test runs commands through the CLI; one that calls a controller directly is an integration test.
   The test below therefore drives `init` and `add` through the CLI, in the style of the two tests already in
   `test_edges.py`, and reads `App.ports` afterwards. It asserts what the plan asserts, plus the projects port.
3. The plan's snippet never closes the two SQLite handles; the test closes them with `_closed(app)` in `finally`, as
   its neighbours do.

## 5. Tests

| Test | Tier | Why this tier |
|---|---|---|
| `tests/acceptance/test_edges.py::test_the_ports_the_app_hands_out_are_the_ones_its_controllers_use` | acceptance | It builds the app with `build_app`, runs `init` and `add` through the real CLI over real disk and SQLite in `tmp_path`, and checks the result through `App.ports`; nothing is faked, and the file already holds the tests of the `bootstrap/` seam (RC.04). |

Shape (the plan may adjust names to the code, not the assertions):

```python
def test_the_ports_the_app_hands_out_are_the_ones_its_controllers_use(settings: Settings, tmp_path: Path, monkeypatch):
    folder = tmp_path / "home"
    folder.mkdir()
    monkeypatch.chdir(folder)
    app = build_app(settings)
    try:
        _data(app, ["init"])
        card = _data(app, ["add", "--title", "A card"])
        stored = app.ports.board.cards.get(card["id"])
        roots = [project.root_path for project in app.ports.projects.repo.all()]
    finally:
        _closed(app)
    assert (stored is not None and stored.title, roots) == ("A card", [str(folder.resolve())])
```

- It fails before the change (`App` has no `ports`) and passes after.
- `init` stores `Path.cwd()` as the root, which the OS answers with symlinks resolved, so the expected root is
  `str(folder.resolve())`, not `str(folder)`.
- The planner confirms the `add` output's id key and `Card`'s title attribute and the `Project.root_path` form against
  the code; the assertion stays a read through `App.ports` of what the CLI wrote.
- The profile port has no command-visible state to read back in this test; that every `ProfilePorts`, `ProjectsPorts`
  and `BoardPorts` field feeds a service is enforced by `uv run xarch check --strict` (`dead-code`, profile line 399):
  a field read only by tests fails the gate.
- Regression: the existing `test_edges.py` tests (2) and the whole of `tests/acceptance/` stay green unchanged; they
  pin that `build_app(settings)` behaves as before (plan Review Focus item 4).

## 6. Out of scope

- The ports of runstore, harness, workflow and runs (plan Tasks 6 and 7; RCT 5.2 lines 351-356).
- `tests/fakes/edges.py`, `wired_app` and the sandbox (plan Task 8; RCT 5.3).
- Removing any fake or rewriting any test that uses one (the batch tasks).
- Any behaviour change of `unlit`; any edit to the profile, a guard, `guards.dead-code.known`, `tests/scenario/`,
  `tests/soak/` or `tests/architecture/test_rules.py`.

## 7. Done when

- `unlit/bootstrap/ports.py` holds the four frozen dataclasses of 3.1; `App.ports` is set by `build_app`.
- The test of section 5 passes; `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` are green.
- Commit message: `bootstrap: the app hands out the ports of profile, projects and board`, its body naming the
  deviations of section 4.
