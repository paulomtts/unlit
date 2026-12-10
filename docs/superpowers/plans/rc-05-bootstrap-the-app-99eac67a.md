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

---

# RC.05 bootstrap: the app hands out the ports of profile, projects and board — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `App.ports` holds the adapters `bootstrap/` built for the profile, projects and board modules, and they are
the very objects those modules' services hold.

**Architecture:** A new composition-root module `unlit/bootstrap/ports.py` holds four frozen dataclasses
(`ProfilePorts`, `ProjectsPorts`, `BoardPorts`, `Ports`), each field typed by its port `Protocol`. In
`unlit/bootstrap/app.py`, `_profile`, `_projects` and `_board` build their `<Module>Ports` first, build every service
from its fields, and return `(ports, controller)`; `build_app` puts `Ports(...)` on the new field `App.ports`. Nothing
else changes.

**Tech Stack:** Python 3.13, `dataclasses`, `typer.testing.CliRunner`, `pytest`, `uv`; gates `uv run pytest -q`,
`uv run ruff check`, `uv run xarch check --strict`.

**Spec:** `docs/superpowers/specs/rc-05-bootstrap-the-app-99eac67a.md` (prepended above). Parent design and plan:
`git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (§5.2) and
`git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md` (Task 5).

## Global Constraints

- Files touched: create `unlit/bootstrap/ports.py`; modify `unlit/bootstrap/app.py` and
  `tests/acceptance/test_edges.py` (one new test, the two existing tests and helpers unchanged). `unlit/bootstrap/main.py`,
  `unlit/bootstrap/edges.py`, the profile `architecture/unlit/unlit.yaml`, `guards.dead-code.known`, `tests/scenario/`,
  `tests/soak/`, `tests/fakes/` and `tests/architecture/test_rules.py` stay untouched.
- `ProfilePorts`: `file: ProfileFile`. `ProjectsPorts`, in order: `repo: ProjectRepo`, `backups: DocumentBackups`
  (projects), `folder: DataFolder`. `BoardPorts`, in order: `cards: CardRepo`, `comments: CommentRepo`,
  `refs: RefRepo`, `issues: IssueRepo`, `documents: DocumentRepo`, `tags: TagRepo`, `loader: BoardLoader`,
  `current: CurrentProject`, `backups: DocumentBackups` (board), `sources: SourceFiles`, `snapshots: SnapshotFile`.
  `Ports`: `profile: ProfilePorts`, `projects: ProjectsPorts`, `board: BoardPorts` — only these three.
- All four classes are `@dataclass(frozen=True)` with a contract-only docstring. `App` stays a mutable `@dataclass`;
  `ports: Ports` goes immediately before `argv_warnings`.
- One adapter instance per field, built with exactly today's arguments; every service reads the field, never a separate
  local. No adapter is built twice.
- No change of behaviour of `unlit`.
- No `#` comments in `unlit/` or `tests/` (`xarch` guard `no-comments`); docstrings state the contract only.
- `ruff.toml`: line length 140; rule `I` sorts imports (run `uv run ruff check --fix` if it reports `I001`); `F401`
  forbids unused imports.
- `tests/acceptance/` may import only `unlit.bootstrap.*` and drives commands through the CLI. No test reads the wall
  clock.
- The repository is public: no personal path or private name in code, tests or the commit.
- Commit subject `bootstrap: the app hands out the ports of profile, projects and board`, body naming the three
  deviations of spec §4.
- Never loosen the profile, a guard, a gate or an existing test.

## Review Focus

1. **An adapter built twice.** If a builder keeps its old local (`card_repo = DbCardRepo(store)`) *and* builds a second
   `DbCardRepo(store)` for `BoardPorts`, `App.ports` hands out an object no service holds. Both read the same SQLite file,
   so the new test would still pass. Pinned by the Step 6 `grep -c` checks, which count each adapter constructor in
   `app.py` exactly once, and by Step 6's identity check script.
2. **A port field read by tests only.** A service still built from a leftover local leaves a field unused by production;
   `uv run xarch check --strict` (`dead-code`) then fails. Pinned by Step 7's gate; the fix is to read the field in the
   builder, never to extend `guards.dead-code.known`.
3. **The two `DocumentBackups` swapped.** `ProjectsPorts.backups` must be the projects `LocalDocumentBackups`,
   `BoardPorts.backups` the board one (`BoardDocumentBackups`). Both are `(files, data_dir / "docs")`; a swap would type-check
   only by structure. Pinned by the Step 6 identity check (`type(...).__module__`).
4. **`build_app(settings)` changes behaviour.** The tuple unpacking of `_profile`/`_projects`/`_board` must still hand
   the controllers (not the tuples) to `_board`, `BoardModuleBoard` and `_runs`. Pinned by the whole of
   `tests/acceptance/` and `uv run pytest -q` staying green (Step 7).
5. **The root path compared unresolved.** On a machine whose `tmp_path` sits behind a symlink, `init` stores the resolved
   path; the test expects `str(folder.resolve())`.

---

### Task 1: `Ports` on `App`, built by the profile, projects and board builders

**Files:**
- Create: `unlit/bootstrap/ports.py`
- Modify: `unlit/bootstrap/app.py:1-20` (imports), `:203-218` (`App`), `:226-263` (`build_app`), `:266-390`
  (`_profile`, `_projects`, `_board`)
- Test: `tests/acceptance/test_edges.py` (append one test)

**Interfaces:**
- Consumes: `build_app(settings: Settings, edges: Edges | None = None) -> App` (RC.04); `CardRepo.get(card_id: str) -> Card | None`
  (`Card.title: str`); `ProjectRepo.all() -> list[Project]` (`Project.root_path: str`); the CLI's `add` output
  `data["id"]` (`unlit/cli/commands/board.py:331-334`).
- Produces: `unlit.bootstrap.ports.ProfilePorts`, `ProjectsPorts`, `BoardPorts`, `Ports` (fields above);
  `App.ports: Ports`; `_profile(*, files) -> tuple[ProfilePorts, ProfileController]`,
  `_projects(...) -> tuple[ProjectsPorts, ProjectsController]`, `_board(...) -> tuple[BoardPorts, BoardController]`.
  Tasks 6 and 7 of the parent plan add `runstore`, `harness`, `workflow`, `runs` to `Ports` the same way.

- [ ] **Step 1: Write the failing test**

Append to `tests/acceptance/test_edges.py` (after the last test; it reuses `_data` and `_closed` already in the file
and needs no new import):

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

- [ ] **Step 2: Run the test to verify it fails**

Run: `timeout 300 uv run pytest tests/acceptance/test_edges.py::test_the_ports_the_app_hands_out_are_the_ones_its_controllers_use -q`
Expected: FAIL with `AttributeError: 'App' object has no attribute 'ports'`.

- [ ] **Step 3: Create `unlit/bootstrap/ports.py`**

```python
from dataclasses import dataclass

from unlit.modules.board.application.ports.board_loader import BoardLoader
from unlit.modules.board.application.ports.card_repo import CardRepo
from unlit.modules.board.application.ports.comment_repo import CommentRepo
from unlit.modules.board.application.ports.current_project import CurrentProject
from unlit.modules.board.application.ports.document_backups import DocumentBackups as BoardDocumentBackups
from unlit.modules.board.application.ports.document_repo import DocumentRepo
from unlit.modules.board.application.ports.issue_repo import IssueRepo
from unlit.modules.board.application.ports.ref_repo import RefRepo
from unlit.modules.board.application.ports.snapshot_file import SnapshotFile
from unlit.modules.board.application.ports.source_files import SourceFiles
from unlit.modules.board.application.ports.tag_repo import TagRepo
from unlit.modules.profile.application.ports.profile_file import ProfileFile
from unlit.modules.projects.application.ports.data_folder import DataFolder
from unlit.modules.projects.application.ports.document_backups import DocumentBackups
from unlit.modules.projects.application.ports.project_repo import ProjectRepo


@dataclass(frozen=True)
class ProfilePorts:
    """The adapter the profile module's services run on: the very object they hold."""

    file: ProfileFile


@dataclass(frozen=True)
class ProjectsPorts:
    """The adapters the projects module's services run on, one object each: the very objects they hold."""

    repo: ProjectRepo
    backups: DocumentBackups
    folder: DataFolder


@dataclass(frozen=True)
class BoardPorts:
    """The adapters the board module's services run on, one object each: the very objects they hold."""

    cards: CardRepo
    comments: CommentRepo
    refs: RefRepo
    issues: IssueRepo
    documents: DocumentRepo
    tags: TagRepo
    loader: BoardLoader
    current: CurrentProject
    backups: BoardDocumentBackups
    sources: SourceFiles
    snapshots: SnapshotFile


@dataclass(frozen=True)
class Ports:
    """The adapters `build_app` built, by module; what a reader gets here is what the program runs on."""

    profile: ProfilePorts
    projects: ProjectsPorts
    board: BoardPorts
```

- [ ] **Step 4: Change `unlit/bootstrap/app.py`**

4a. Add the import, in sorted position after `from unlit.bootstrap.migrations import MIGRATIONS`:

```python
from unlit.bootstrap.ports import BoardPorts, Ports, ProfilePorts, ProjectsPorts
```

4b. In `App`, add `ports: Ports` between `runs: RunsController` and `argv_warnings`:

```python
@dataclass
class App:
    cli: Typer
    version: str
    profile: ProfileController
    projects: ProjectsController
    board: BoardController
    settings: Settings
    store: SqliteClient
    runstore: RunstoreController
    run_store: SqliteClient
    harness: HarnessController
    workflow_board: BoardModuleBoard
    workflow: WorkflowController
    runs: RunsController
    ports: Ports
    argv_warnings: tuple[str, ...] = ()
```

4c. In `build_app`, replace the three builder lines

```python
    profile = _profile(files=files)
    projects = _projects(settings=settings, files=files, clock=clock, ids=ids, store=store)
    board = _board(settings=settings, files=files, clock=clock, ids=ids, store=store, projects=projects)
```

with

```python
    profile_ports, profile = _profile(files=files)
    projects_ports, projects = _projects(settings=settings, files=files, clock=clock, ids=ids, store=store)
    board_ports, board = _board(settings=settings, files=files, clock=clock, ids=ids, store=store, projects=projects)
```

and in the `return App(...)` add, after `runs=runs,`:

```python
        ports=Ports(profile=profile_ports, projects=projects_ports, board=board_ports),
```

4d. Replace `_profile`, `_projects` and `_board` (today lines 266-390) with:

```python
def _profile(*, files: LocalFiles) -> tuple[ProfilePorts, ProfileController]:
    ports = ProfilePorts(file=TomlProfileFile(files))

    profile_service = ProfileService(ports.file)

    return ports, ProfileController(profile_service)


def _projects(
    *, settings: Settings, files: LocalFiles, clock: Clock, ids: IdSource, store: SqliteClient
) -> tuple[ProjectsPorts, ProjectsController]:
    ports = ProjectsPorts(
        repo=DbProjectRepo(store),
        backups=LocalDocumentBackups(files, settings.data_dir / "docs"),
        folder=LocalDataFolder(store, files, settings.data_dir),
    )

    project_service = ProjectService(
        repo=ports.repo,
        clock=clock,
        ids=ids,
        backups=ports.backups,
        folder=ports.folder,
    )

    return ports, ProjectsController(project_service)


def _board(
    *, settings: Settings, files: LocalFiles, clock: Clock, ids: IdSource, store: SqliteClient, projects: ProjectsController
) -> tuple[BoardPorts, BoardController]:
    ports = BoardPorts(
        cards=DbCardRepo(store),
        comments=DbCommentRepo(store),
        refs=DbRefRepo(store),
        issues=DbIssueRepo(store),
        documents=DbDocumentRepo(store),
        tags=DbTagRepo(store),
        loader=DbBoardLoader(store),
        current=ProjectsCurrentProject(projects),
        backups=BoardDocumentBackups(files, settings.data_dir / "docs"),
        sources=LocalSourceFiles(files),
        snapshots=LocalSnapshotFile(files),
    )

    link_service = LinkService(
        cards=ports.cards,
        issues=ports.issues,
        comments=ports.comments,
        documents=ports.documents,
        backups=ports.backups,
        refs=ports.refs,
    )
    issue_service = IssueService(
        issues=ports.issues,
        cards=ports.cards,
        current=ports.current,
        clock=clock,
        ids=ids,
        comments=ports.comments,
        refs=ports.refs,
        links=link_service,
    )
    comment_service = CommentService(
        comments=ports.comments,
        cards=ports.cards,
        current=ports.current,
        clock=clock,
        ids=ids,
        author=settings.author,
        links=link_service,
    )
    document_service = DocumentService(
        documents=ports.documents,
        sources=ports.sources,
        backups=ports.backups,
        current=ports.current,
        clock=clock,
        ids=ids,
        cards=ports.cards,
        tags=ports.tags,
        refs=ports.refs,
        links=link_service,
    )
    card_service = CardService(
        repo=ports.cards,
        current=ports.current,
        clock=clock,
        ids=ids,
        issues=issue_service,
        comments=ports.comments,
        documents=document_service,
        refs=ports.refs,
        links=link_service,
    )
    snapshot_service = SnapshotService(
        current=ports.current,
        cards=ports.cards,
        issues=ports.issues,
        comments=ports.comments,
        tags=ports.tags,
        refs=ports.refs,
        documents=document_service,
    )
    import_service = ImportService(
        files=ports.snapshots,
        current=ports.current,
        cards=ports.cards,
        issues=ports.issues,
        documents=ports.documents,
        comments=ports.comments,
        backups=ports.backups,
        loader=ports.loader,
        ids=ids,
        clock=clock,
        sources=ports.sources,
        links=link_service,
    )
    tag_service = TagService(tags=ports.tags, cards=ports.cards, current=ports.current)
    ref_service = RefService(refs=ports.refs, cards=ports.cards, current=ports.current)

    return ports, BoardController(
        service=card_service,
        issues=issue_service,
        comments=comment_service,
        documents=document_service,
        tags=tag_service,
        refs=ref_service,
        snapshots=snapshot_service,
        imports=import_service,
    )
```

Before replacing, compare each service's keyword arguments in the old body with the new one line by line: the new body
must pass the same keywords in the same order, each old local swapped for its field (`card_repo` → `ports.cards`,
`comment_repo` → `ports.comments`, `ref_repo` → `ports.refs`, `issue_repo` → `ports.issues`, `document_repo` →
`ports.documents`, `tag_repo` → `ports.tags`, `board_loader` → `ports.loader`, `current_project` → `ports.current`,
`document_backups` → `ports.backups`, `source_files` → `ports.sources`, `snapshot_file` → `ports.snapshots`;
projects: `project_repo` → `ports.repo`, `document_backups` → `ports.backups`, `data_folder` → `ports.folder`;
profile: `profile_file` → `ports.file`). If the old body differs from what Step 4d shows (another card edited it),
keep the old body's arguments and apply only that swap.

- [ ] **Step 5: Run the test to verify it passes**

Run: `timeout 300 uv run pytest tests/acceptance/test_edges.py -q`
Expected: `3 passed`.

- [ ] **Step 6: Check one instance per adapter and the identity of each field**

Run:

```bash
for adapter in "TomlProfileFile(" "DbProjectRepo(" "LocalDocumentBackups(" "LocalDataFolder(" "DbCardRepo(" \
  "DbCommentRepo(" "DbRefRepo(" "DbIssueRepo(" "DbDocumentRepo(" "DbTagRepo(" "DbBoardLoader(" \
  "ProjectsCurrentProject(" "BoardDocumentBackups(" "LocalSourceFiles(" "LocalSnapshotFile("; do
  printf '%s %s\n' "$adapter" "$(grep -c "$adapter" unlit/bootstrap/app.py)"
done
```

Expected: every line ends in `1`.

Then run this throw-away check (nothing is saved; the data dir is a fresh temporary directory, built the way
`tests/acceptance/conftest.py`'s `settings` fixture builds it, and removed afterwards):

```bash
CHECK_DIR=$(mktemp -d) && timeout 120 uv run python - "$CHECK_DIR" <<'PY'
import sys

from unlit.bootstrap.app import build_app
from unlit.bootstrap.settings import Settings

app = build_app(Settings.from_env({"XDG_DATA_HOME": sys.argv[1]}))
try:
    print(app.board._service._repo is app.ports.board.cards)
    print(type(app.ports.projects.backups).__module__, type(app.ports.board.backups).__module__)
finally:
    app.store.close()
    app.run_store.close()
PY
rm -rf "$CHECK_DIR"
```

Expected output (`BoardController._service` is the `CardService`, whose `_repo` is the card repo it was built with):

```
True
unlit.modules.projects.adapters.local_document_backups unlit.modules.board.adapters.local_document_backups
```

- [ ] **Step 7: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `ruff` reports `I001`, run `uv run ruff check --fix` and rerun. If `xarch` `dead-code` names a
field of `ProfilePorts`, `ProjectsPorts` or `BoardPorts` as used by tests only, a service is still built from a local:
make the builder read that field. Never extend `guards.dead-code.known`.

- [ ] **Step 8: Commit**

```bash
git add unlit/bootstrap/ports.py unlit/bootstrap/app.py tests/acceptance/test_edges.py
git commit -m "bootstrap: the app hands out the ports of profile, projects and board" -m "App.ports holds the adapters build_app built for profile, projects and board (ProfilePorts, ProjectsPorts, BoardPorts in unlit/bootstrap/ports.py); each builder builds its ports first and every service from their fields, so the object on App.ports is the one the services hold.

The card's test sketch disagrees with the code, and the code wins:
- there is no app.board.add_card; the controller method is BoardController.add(AddCard);
- the acceptance tier drives commands, so the test runs init and add through the CLI and reads App.ports afterwards;
- the test closes both SQLite handles in finally, as its neighbours do."
```

---

## Self-review against the spec

1. **Spec coverage.** §3.1 (four frozen dataclasses, field order, the aliased board `DocumentBackups`) → Step 3.
   §3.2 (`App.ports` before `argv_warnings`, `App` stays mutable, builders build ports first and services from fields,
   return `(ports, controller)`, one instance per field) → Steps 4b-4d, checked in Step 6. §3.3 (no new errors) → no
   new code path. §4 deviations → Step 1 test shape and Step 8 commit body. §5 test → Steps 1, 2, 5; regression → Step 7.
   §6 out of scope → Global Constraints. §7 done-when → Steps 5, 7, 8.
2. **Placeholder scan.** No TBD/TODO; every code step shows its code. Step 6's identity script is complete and states its
   expected output.
3. **Type consistency.** `ProfilePorts.file`, `ProjectsPorts.repo/backups/folder`, `BoardPorts.cards/.../snapshots`,
   `Ports.profile/projects/board` are used with the same names in Steps 1, 3 and 4; `_profile/_projects/_board` return
   `tuple[<Module>Ports, <Module>Controller]` and are unpacked so in 4c.
4. **Review Focus.** Items 1 and 3 → Step 6; item 2 → Step 7 (`xarch dead-code`); item 4 → Step 7 (`pytest -q`);
   item 5 → the Step 1 assertion uses `folder.resolve()`.
<!-- task-pipeline: validated -->
