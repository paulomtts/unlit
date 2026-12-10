# RC.13 tests(projects): the projects integration tests run the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `tests/modules/projects/application/` drives `init`, `list_projects`, `find_current`, `forget`, `relink`, `count_projects` and `purge` through the real `ProjectsController` that `build_app` wires (real `ProjectService` over real `DbProjectRepo`, `LocalDocumentBackups` and `LocalDataFolder`, SQLite and disk in the sandbox), and `FakeProjectRepo`, `FakeDataFolder`, the old `helpers.py` and every `Mock(spec=DocumentBackups)` are deleted.

**Architecture:** A new support file `tests/modules/projects/application/wired.py` builds `wired_app(fake_edges(now=..., ids=FakeIdSource(...)))`, registers the given projects through `app.ports.projects.repo`, writes each given document as the board stores one (an `entities` row, a `documents` row and a backup file), and optionally opens the store. The seven use-case test files import `controller` from it; the count, purge and forget files swap their fake-only givens (`folder=`, `backups=`) for real state and real reads. Last, the fakes and the helper go and the guard's `LEGACY_PROJECTS` becomes `()` and `DocumentBackups` leaves `LEGACY_MOCKS`.

**Tech Stack:** Python 3.13, pytest, SQLite (`sqlite3` through `SqliteClient`), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/rc-13-tests-projects-8eb44a54.md` (prepended below, verbatim).

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` stay). The `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only (what a caller can rely on), not history or implementation.
- `tests/scenario/` is frozen: never edit it. No change to `unlit/` is expected; a bug found is fixed in `unlit/` with a test and written up in `docs/project/engine-deviations.md`.
- Never loosen the profile, a guard, a gate or an existing test; never edit `tests/architecture/test_rules.py`, `architecture/unlit/unlit.yaml` or `guards.dead-code.known`.
- A test keeps its path, function name and row ids. `uv run pytest --collect-only -q tests/modules/projects/application` gives the same 96 ids before and after; the commit body says `Dropped: none`.
- `wired.py` imports nothing of `board` (not its contract, not its domain): documents are seeded by SQL through `app.store.connect()` and by `app.ports.board.backups.write`.
- `NOW` and `AN_ID` in `wired.py` come from `tests/modules/projects/builders.py`, never from `tests.fakes.edges`.
- Root paths (`/r/repo`, `/`) stay as they are; they are text in SQLite, not folders.
- Not touched: `test_wired_edges.py`, `application/logic/`, `adapters/`, `domain/` tests, `docs/project/engine-test-map/`, `docs/project/board-parity.md`.
- Every test of the touched files runs under 1 s.
- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Final commit message subject: `tests(projects): test_count_projects, test_find_current_project, test_forget_project, test_init_project, test_list_projects, test_purge_data, test_relink_project run the real code`, body `Dropped: none` and a line naming the `documents` deviation.
- Stop a stuck test with `timeout 300 uv run pytest ...`; never `pkill`/`killall`.

## Review Focus

1. A `documents` given that writes the backup file but no `entities` row: the real `forget` then discards nothing, and the refusal test passes for the wrong reason. Pinned by `test_forgetting_discards_the_backups_of_the_projects_documents_once` asserting `d1.md` and `d2.md` gone and `d3.md` kept (Task 2, Step 4), and by its flip in Task 2, Step 8.
2. A count or purge row named "empty store" that in fact reaches "no store": the service answers `0` for both, so the tables cannot tell them apart. The spec fixes the ids at 96, so no new test id is added; Task 1, Step 6 runs a probe that shows `wired(store=True)` leaves `DATA/unlit/unlit.db` and `wired()` leaves the sandbox empty.
3. Two projects with the same `created_at` (the `OLD` default of `a_project`) in a `Listed((x, y))` expectation: SQLite's order between them is not defined. Every two-project `Listed` in this plan uses distinct `created_at` (`A`/`C` in forget, `a`/`b` in relink, `EARLIER`/`LATER` in list); Task 2, Step 6 greps for any other.
4. `tests.fakes.edges.NOW` used in place of the module's `NOW`: every `Registered(a_new_project(...))` row then fails on `created_at`. Pinned by the nine `test_init_project` rows (Task 1, Step 4).
5. State leaking between tests through `DATA`: pinned by the existing autouse `fresh_sandbox()` in `conftest.py` and by `wired.py` holding no module-level `App`; the count row `{}` → `Counted(0)` fails if an earlier test's store survives.

---

## Prepended spec

The spec follows verbatim.

# RC.13 tests(projects): the projects integration tests run the real code

Card `8eb44a54`, story SB "Profile and projects onto real code", milestone M09 "Real-code tests".
Parent spec: `docs/superpowers/specs/2026-12-09-real-code-tests-design.md` on branch `docs/real-code-tests-spec`
(commit `f649c345`), cited below as **P** with section and line. Parent plan: Story B, Task 13, and "The migration
recipe".

## 1. Goal

`tests/modules/projects/application/` drives the projects use cases (`init`, `list_projects`, `find_current`, `forget`,
`relink`, `count_projects`, `purge`) through the `ProjectsController` that `build_app` wires: the real `ProjectService`
over the real `DbProjectRepo` (SQLite), `LocalDocumentBackups` and `LocalDataFolder` (disk), all in the sandbox. The
only fakes left are the edges `FakeClock` and `FakeIdSource`. `FakeProjectRepo`, `FakeDataFolder`, the module's old
`helpers.py` and every `Mock(spec=DocumentBackups)` are deleted; `LEGACY_PROJECTS` becomes empty and `DocumentBackups`
leaves `LEGACY_MOCKS`.

Inherited constraints:

- `FakeProjectRepo` is a SQLite fake; its real implementation is `DbProjectRepo(store)` (P 4.3, line 266).
  `FakeDataFolder` is a disk fake; its real implementation is `LocalDataFolder(store, files, data_dir)` (P 4.4,
  line 297). `Mock(spec=DocumentBackups)` goes; the real `LocalDocumentBackups` runs and the test asserts what a real
  read of the file gives (P 4.5, lines 300-307).
- The real adapters are reached through `App`: `app.projects` is the controller, `app.ports.projects.{repo, backups,
  folder}` the adapters (P 5.2, lines 341-362; `unlit/bootstrap/app.py:294-311`).
- Paths of state live under `SANDBOX`; `DATA` is `SANDBOX / "data"`; `wired_app` puts every file the program writes,
  SQLite included, under `DATA / "unlit"`; the module's `conftest.py` calls `fresh_sandbox()` in an autouse fixture
  (exists, `tests/modules/projects/application/conftest.py`); `wired(...)` and `controller(...)` call `wired_app`,
  write the starting state through the real controller and `App.ports`, and keep the keyword names the tables use
  where the state still means the same thing (P 5.3, lines 364-401).
- A test keeps its path, function name and row ids; an assertion on what an own-code fake recorded becomes an
  assertion on the `Result` or on a real read; each id that goes is listed under `Dropped:` (P 7, lines 457-475).
- The guard `tests/architecture/test_fakes_are_edges.py` fails on a listed name with no class and on a listed mock
  spec that is no longer mocked, so the fake files, the tuple entries and the mocks go together (P 6, lines 444-451).
- Every test of the touched files runs under 1 s; a slower one is fixed or named in the report (P 8, lines 476-494).

## 2. What `wired.py` provides (observable contract)

File: `tests/modules/projects/application/wired.py` (`xarch where`: support file, integration tier; it may import the
projects controller, services, logic, domain, ports and contract, `kernel/`, `bootstrap/` and `tests/fakes/`; it may
not import another module's domain or contract, so nothing of `board` is imported).

```python
BACKUPS: Path   # DATA / "unlit" / "docs", the folder the program keeps document backups in

def wired(projects: Iterable[Project] = (), now: datetime = NOW, ids: tuple[UUID, ...] = (AN_ID,),
          documents: Mapping[str, Sequence[str]] | None = None, store: bool = False) -> App: ...
def controller(projects: Iterable[Project] = (), now: datetime = NOW, ids: tuple[UUID, ...] = (AN_ID,),
               documents: Mapping[str, Sequence[str]] | None = None, store: bool = False) -> ProjectsController: ...
```

- `NOW` and `AN_ID` are those of `tests/modules/projects/builders.py` (`NOW` = `2026-11-28T20:10:15.123456Z`, which
  `a_new_project` uses), **not** `tests.fakes.edges.NOW`.
- `wired` builds `wired_app(fake_edges(now=now, ids=FakeIdSource(*ids)))`: the program's clock answers `now`, its id
  source answers `ids` in order.
- Each of `projects` is saved with `app.ports.projects.repo.register(project)`: its id, name, root and `created_at`
  are stored as given. Listing orders by `created_at`, so the order of `projects` does not matter.
- `documents` maps a project id to the ids of that project's documents. For each id `wired` makes the document real
  in both places the program keeps it:
  - the rows the board keeps for a document: one `entities` row (`id`, kind `document`, the project id) and one
    `documents` row (same id and project, title, a `source_path` and `stem` unique within the project, a content
    hash, `created_at` and `updated_at` from `now`), written through `app.store.connect()`;
  - the backup file `BACKUPS / f"{id}.md"`, written with `app.ports.board.backups.write(id, data)`.
  A project id in `documents` must be one of `projects`; the projects are registered first, as the foreign key needs.
- `store=True` opens the store once (`app.store.connect()`), so the database file exists, migrated, with no project.
  With `store=False`, no `projects` and no `documents`, nothing is written: there is no database file.
- `controller(**given)` is `wired(**given).projects`.
- Root paths in `Project`s and in commands (`/r/repo`, `/`) stay as they are: the projects use cases read and write
  them only as text in SQLite and never touch a folder at a root, so they do not move under `SANDBOX`, and ids such as
  "a project at the filesystem root is reached" keep their meaning.

### Deviation from the card's wording

The card says `documents` "are written as backup files in `DATA`". That alone does not reach the path: the real
`ProjectService.forget` discards the ids `DbProjectRepo.forget` returns, and those come from the `entities` table
(`unlit/modules/projects/adapters/db_project_repo.py:63-75`). With backup files only, nothing is discarded and
`test_forgetting_discards_...` fails for the wrong reason. So `wired` writes the rows too. The commit message and the
report say this.

## 3. Behaviour each test proves over the real code

Only the import changes (`helpers` → `wired`) unless a section below says more. No `given` changes except where said.

### `test_init_project.py`, `test_list_projects.py`, `test_find_current_project.py`, `test_relink_project.py`

All rows and standalone tests keep their `given`, `when` and `then`. Over `DbProjectRepo` they must give the same
results the fake gave: the upsert on `root_path` keeps id and `created_at` and takes the new name; relink finds by id
first, then by old root; a root held by another project is `RootTaken` (from the real `IntegrityError`) and changes no
project; listing is oldest first. If a row disagrees, the real code wins unless it is a bug (section 6).

### `test_forget_project.py`

- `test_forget_project` (17 rows), `test_a_forgotten_project_is_no_longer_listed`,
  `test_a_forgotten_nested_project_hands_its_folder_back_to_the_outer_one`: unchanged expectations.
- `test_a_refusal_forgets_nothing_and_discards_no_backup` (3 rows): given `projects=(A, C)`,
  `documents={A_ID: ("d1", "d2")}`; then the list is still `Listed((A, C))` **and** `BACKUPS / "d1.md"` and
  `BACKUPS / "d2.md"` still exist. The `Mock` and `assert_not_called` go.
- `test_forgetting_discards_the_backups_of_the_projects_documents_once`: given `projects=(A, C)`,
  `documents={A_ID: ("d1", "d2"), C_ID: ("d3",)}`; forget at `/r/repo` gives `Forgotten(A)`; afterwards
  `BACKUPS / "d1.md"` and `BACKUPS / "d2.md"` do not exist and `BACKUPS / "d3.md"` still does. "Once" is not observable
  on disk; what the test now proves is "A's backups are gone, C's are kept". The name stays (rule: a test keeps its
  name); the report notes it.

### `test_count_projects.py`

| id | given | then |
|---|---|---|
| the registered roots are counted | two projects at different roots (`a_project("/r/a", ...)`, `a_project("/r/b", ...)` with distinct ids) | `Counted(2)` |
| a store with no project counts none | `{"store": True}` | `Counted(0)` |
| no store, one behind the newest version or one unreadable counts none (brd master.py:225-237) | `{}` (no database file) | `Counted(0)` |

The id of the third row keeps its wording; its integration row reaches only "no store". "Behind the newest version"
and "not SQLite" are proved on the real adapter by `tests/modules/projects/adapters/test_local_data_folder.py`
(`test_a_store_behind_the_newest_version_counts_none_and_is_not_migrated`, `test_a_store_that_is_not_sqlite_counts_none`).
No id is dropped.

### `test_purge_data.py`

| id | given | then |
|---|---|---|
| a purge answers how many were registered (brd test_master.py:171) | two projects | `Purged(2)` |
| a purge of an empty store answers none (brd test_master.py:187) | `{"store": True}` | `Purged(0)` |
| a purge with no readable store answers none | `{}` | `Purged(0)` |

`test_after_a_purge_nothing_is_counted`: given two projects; after `purge`, `count_projects` gives `Counted(0)` and
`DATA / "unlit"` no longer exists (added assertion: a real read, not weaker).

### Recipe step 4 (each test seen failing for the right reason)

One row per `Result` variant is flipped, run, and seen failing with the real outcome its id names, then put back:
`Registered`, `Listed`, `Found`, `NothingAbove`, `Forgotten`, `NotRegisteredAt`, `NotFound`, `Relinked`, `RootTaken`,
`Counted`, `Purged`; and each standalone test once (for the two backup tests: expect a kept file gone, see it fail).
`ProjectService.registered_count` maps the folder's `None` and `0` both to `0`, so only the count value (2 against 0)
can be flipped in the count and purge tables; the report notes that. A row that passes flipped is fixed in its `given`.

## 4. Deletions and the guard

- Delete `tests/modules/projects/application/helpers.py`, `tests/fakes/fake_project_repo.py`,
  `tests/fakes/fake_data_folder.py`. There is no `tests/modules/projects/application/ports/` folder; no port test goes.
- `tests/architecture/test_fakes_are_edges.py`: `LEGACY_PROJECTS = ()` (the name stays; `_LEGACY_TUPLES` lists it);
  `"DocumentBackups"` leaves `LEGACY_MOCKS`. Both are required: `Mock(spec=DocumentBackups)` appears today only in the
  projects `helpers.py` and `test_forget_project.py`.
- Afterwards `grep -rwn "FakeProjectRepo\|FakeDataFolder\|projects.application.helpers" tests unlit` and
  `grep -rn "spec=DocumentBackups" tests` find nothing.
- `test_wired_edges.py` and `application/logic/` are not touched.
- No row of `docs/project/engine-test-map/` names `tests/modules/projects/application/`; no map edit.
  `docs/project/board-parity.md:129-130` names two `test_find_current_project` ids that keep their names; no edit.

## 5. Ids

Before: `uv run pytest --collect-only -q tests/modules/projects/application` gives 96 ids. After: the same 96. No
`Dropped:` line is expected; if one turns out to be needed it is listed in the commit body as `<id>: fake-only` or
`<id>: moved to <test id>`, with the reason in the report.

## 6. Error paths and bugs

| What the fake gave | Where it now comes from |
|---|---|
| `ProjectNotFound` from relink | `DbProjectRepo._moved` finds no row by id or old root |
| `ProjectRootTaken` from relink | the `UNIQUE` `root_path` `IntegrityError`, read back as the holder |
| forget of an unknown id returns `()` | the service refuses before the repo is reached (`NotFound`, `NotRegisteredAt`, `NothingAbove`) |
| `FakeDataFolder(None)` | no database file (here); behind or not SQLite (adapter tests, section 3) |
| `FakeDataFolder(0)` | a migrated store with no project |

A row that the real code answers differently from the fake, where the fake was right, is an obvious bug: it is fixed
in `unlit/` in this card with a test, and written up in `docs/project/engine-deviations.md` if it deviates from `am`.
None is expected.

## 7. Tests that prove this card

All are integration tier (one `Result` per path, driven through the real controller `build_app` wires, SQLite and
disk in the sandbox), except where noted.

1. `test_init_project.py::test_init_project[*]` (9 rows): `Registered` from the real upsert, the fake clock and id
   source.
2. `test_list_projects.py::test_list_projects[*]` (2 rows): `Listed`, oldest first, from SQLite.
3. `test_find_current_project.py::test_find_current_project[*]` (5 rows): `Found`, `NothingAbove`.
4. `test_forget_project.py` (17 rows, 2 standalone, 3 refusal rows, 1 discard test): `Forgotten`, `NothingAbove`,
   `NotRegisteredAt`, `NotFound`; backups kept on refusal and discarded only for the forgotten project, read on disk.
5. `test_relink_project.py` (16 rows, 2 standalone): `Relinked`, `NotFound`, `RootTaken`; nothing changed on refusal.
6. `test_count_projects.py` (3 rows), `test_purge_data.py` (3 rows, 1 standalone): `Counted`, `Purged` from the real
   data folder; the folder is gone after a purge.
7. `tests/architecture/test_fakes_are_edges.py` (architecture tier, the guard): passes only with the two fake files
   gone, `LEGACY_PROJECTS` empty and `DocumentBackups` out of `LEGACY_MOCKS`.
8. `tests/modules/projects/adapters/test_local_data_folder.py`, `test_db_project_repo.py`,
   `test_local_document_backups.py` (unit tier of the adapters, unchanged): keep the conditions the integration rows
   no longer reach one by one.

## 8. Checks

- `uv run pytest -q --durations=10 tests/modules/projects/application`: all pass, none over 1 s.
- Collect before/after diff is empty (or equals the `Dropped:` lines).
- `uv run pytest -q tests/architecture`.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Commit: `tests(projects): test_count_projects, test_find_current_project, test_forget_project, test_init_project,
  test_list_projects, test_purge_data, test_relink_project run the real code`, with the `Dropped:` body (or
  `Dropped: none`) and a line naming the `documents` deviation of section 2.

## 9. Review Focus for this card

1. A `documents` given that writes backup files but no `entities` rows: the discard test then fails, or, worse, the
   refusal test passes for the wrong reason. The discard test must see `d1.md` and `d2.md` gone.
2. A count or purge row that reaches "no store" when its id says "empty store": `store=True` must create the file.
3. Projects given with a shared `created_at` (the `OLD` default of `a_project`): listing order between them is not
   defined by SQLite; any test that lists two projects gives them distinct `created_at` or compares without order.
   The implementer checks each `Listed((x, y))` expectation for this.
4. Mixing up `tests.fakes.edges.NOW` with the module's `NOW`: `Registered(a_new_project(...))` rows then fail on
   `created_at`.
5. State leaking through `DATA` between tests: the autouse `fresh_sandbox()` covers it; no module-level `App`.

## 10. Out of scope

- `profile` (plan Task 12, card `336c6860`) and every other module's tests.
- `tests/modules/projects/application/test_wired_edges.py`, `application/logic/`, `adapters/`, `domain/` tests
  (beyond leaving them green).
- Any change to `unlit/` (none expected; a bug found is fixed with a test and written up per the card's rules).
- `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/` (P 10, line 508).
- The profile `architecture/unlit/unlit.yaml`, `tests/architecture/test_rules.py`, `guards.dead-code.known`.
- Seeding documents through the board controller (`AddDocument`): `wired.py` may not import board's contract.

---

## File structure

| File | Action | Responsibility |
|---|---|---|
| `tests/modules/projects/application/wired.py` | Create | `BACKUPS`, `wired(...) -> App`, `controller(...) -> ProjectsController`: the real program with the test's projects, documents and store in the sandbox |
| `tests/modules/projects/application/test_init_project.py` | Modify line 7 | import `controller` from `wired` |
| `tests/modules/projects/application/test_list_projects.py` | Modify line 4 | import `controller` from `wired` |
| `tests/modules/projects/application/test_find_current_project.py` | Modify line 6 | import `controller` from `wired` |
| `tests/modules/projects/application/test_relink_project.py` | Modify line 7 | import `controller` from `wired` |
| `tests/modules/projects/application/test_forget_project.py` | Modify | import from `wired`; the two backup tests read the backup folder instead of a `Mock` |
| `tests/modules/projects/application/test_count_projects.py` | Rewrite | real projects / an empty store / no store instead of `FakeDataFolder` |
| `tests/modules/projects/application/test_purge_data.py` | Rewrite | same; the purge test also reads that `DATA/unlit` is gone |
| `tests/modules/projects/application/helpers.py` | Delete | |
| `tests/fakes/fake_project_repo.py` | Delete | |
| `tests/fakes/fake_data_folder.py` | Delete | |
| `tests/architecture/test_fakes_are_edges.py` | Modify lines 77-80, 103 | `LEGACY_PROJECTS = ()`; `"DocumentBackups"` out of `LEGACY_MOCKS` |

Facts the steps rely on (read from the code, not to be changed):

- `wired_app(fakes)` in `tests/fakes/edges.py` builds `build_app(Settings(data_dir=DATA / "unlit", ...), fakes.edges())`; building it writes nothing to disk.
- `app.ports.projects.repo` is `DbProjectRepo(app.store)`; `register` upserts on `root_path` and keeps id and `created_at`.
- `DbProjectRepo.forget` reads the ids to discard from `entities WHERE project_id = ? AND kind = 'document'`, then deletes the project; `entities.project_id` and `documents.id` are `ON DELETE CASCADE`.
- `documents` columns: `id, project_id, title, source_path, stem, content_hash, created_at, updated_at`, unique `(project_id, source_path)` and `(project_id, stem)`; a trigger refuses a `documents` row whose `project_id` differs from its `entities` row.
- `app.ports.board.backups.write(id, data)` writes `DATA/unlit/docs/<id>.md` atomically; the projects `LocalDocumentBackups` deletes the same path.
- `SqliteClient.connect()` creates and migrates the file; `LocalDataFolder.registered()` uses `peek()` and answers `None` when the file is missing; `erase()` deletes `DATA/unlit`.
- `FakeIdSource(*ids)` answers `ids` in order.

---

### Task 1: `wired.py`, and init, list, find_current and relink on the real code

**Files:**
- Create: `tests/modules/projects/application/wired.py`
- Modify: `tests/modules/projects/application/test_init_project.py:7`
- Modify: `tests/modules/projects/application/test_list_projects.py:4`
- Modify: `tests/modules/projects/application/test_find_current_project.py:6`
- Modify: `tests/modules/projects/application/test_relink_project.py:7`

**Interfaces:**
- Consumes: `tests.fakes.edges.DATA`, `fake_edges(*, now, **fakes) -> FakeEdges`, `wired_app(fakes) -> App`; `tests.fakes.fake_id_source.FakeIdSource(*ids: UUID)`; `tests.modules.projects.builders.AN_ID`, `NOW`; `unlit.bootstrap.app.App`; `unlit.modules.projects.application.controller.ProjectsController`; `unlit.modules.projects.domain.published.Project`.
- Produces (Task 2 relies on these exact names):
  - `BACKUPS: Path` = `DATA / "unlit" / "docs"`
  - `wired(projects: Iterable[Project] = (), now: datetime = NOW, ids: tuple[UUID, ...] = (AN_ID,), documents: Mapping[str, Sequence[str]] | None = None, store: bool = False) -> App`
  - `controller(` same five parameters `) -> ProjectsController`

- [ ] **Step 1: Record the ids before any change**

Run: `uv run pytest --collect-only -q tests/modules/projects/application | grep :: | sort > /tmp/rc13-before.txt; wc -l /tmp/rc13-before.txt`
Expected: `96 /tmp/rc13-before.txt`

- [ ] **Step 2: Point the four import-only files at `wired` (the failing change)**

In each of these four files replace the line

```python
from tests.modules.projects.application.helpers import controller
```

with

```python
from tests.modules.projects.application.wired import controller
```

Files: `tests/modules/projects/application/test_init_project.py` (line 7), `test_list_projects.py` (line 4), `test_find_current_project.py` (line 6), `test_relink_project.py` (line 7). Nothing else in these files changes.

Command that does exactly this:

```bash
sed -i 's/^from tests.modules.projects.application.helpers import controller$/from tests.modules.projects.application.wired import controller/' \
  tests/modules/projects/application/test_init_project.py \
  tests/modules/projects/application/test_list_projects.py \
  tests/modules/projects/application/test_find_current_project.py \
  tests/modules/projects/application/test_relink_project.py
```

- [ ] **Step 3: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/projects/application/test_init_project.py tests/modules/projects/application/test_list_projects.py tests/modules/projects/application/test_find_current_project.py tests/modules/projects/application/test_relink_project.py`
Expected: 4 collection errors, `ModuleNotFoundError: No module named 'tests.modules.projects.application.wired'`.

- [ ] **Step 4: Write `wired.py`**

Create `tests/modules/projects/application/wired.py` with exactly:

```python
"""The projects use cases over the real program, with the test's projects in its SQLite and the test's documents in
its SQLite and its backup folder, all in the sandbox."""
import hashlib
from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime
from pathlib import Path
from uuid import UUID

from tests.fakes.edges import DATA, fake_edges, wired_app
from tests.fakes.fake_id_source import FakeIdSource
from tests.modules.projects.builders import AN_ID, NOW
from unlit.bootstrap.app import App
from unlit.modules.projects.application.controller import ProjectsController
from unlit.modules.projects.domain.published import Project

BACKUPS: Path = DATA / "unlit" / "docs"
"""The folder the wired program keeps document backups in, one `<document id>.md` file each."""


def wired(
    projects: Iterable[Project] = (),
    now: datetime = NOW,
    ids: tuple[UUID, ...] = (AN_ID,),
    documents: Mapping[str, Sequence[str]] | None = None,
    store: bool = False,
) -> App:
    """The app `wired_app()` builds over edge fakes whose clock answers `now` and whose id source answers `ids` in
    order, after each of `projects` is registered as given and each document of `documents` (a project id mapped to the
    ids of its documents) is stored as the board stores one: its `entities` and `documents` rows and its backup file
    `BACKUPS / "<id>.md"`. `store=True` opens the store, so its file exists, migrated; with no `projects`, no
    `documents` and `store=False` nothing is written."""
    app = wired_app(fake_edges(now=now, ids=FakeIdSource(*ids)))
    for project in projects:
        app.ports.projects.repo.register(project)
    for project_id, document_ids in (documents or {}).items():
        for document_id in document_ids:
            _document(app, project_id, document_id, now)
    if store:
        with app.store.connect():
            pass
    return app


def controller(
    projects: Iterable[Project] = (),
    now: datetime = NOW,
    ids: tuple[UUID, ...] = (AN_ID,),
    documents: Mapping[str, Sequence[str]] | None = None,
    store: bool = False,
) -> ProjectsController:
    """The projects controller of `wired(projects, now, ids, documents, store)`."""
    return wired(projects, now, ids, documents, store).projects


def _document(app: App, project_id: str, document_id: str, now: datetime) -> None:
    data = f"# {document_id}\n".encode()
    stamp = now.isoformat()
    with app.store.connect() as connection:
        connection.execute("INSERT INTO entities (id, kind, project_id) VALUES (?, 'document', ?)", (document_id, project_id))
        connection.execute(
            "INSERT INTO documents (id, project_id, title, source_path, stem, content_hash, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (document_id, project_id, document_id, f"docs/{document_id}.md", document_id,
             hashlib.sha256(data).hexdigest(), stamp, stamp),
        )
        connection.commit()
    app.ports.board.backups.write(document_id, data)
```

Notes for the implementer:
- `fake_edges(now=now, ids=...)` gives the program a `FakeClock(now)` and a `FakeIdSource` answering `ids`; `NOW` is the module's `2026-11-28T20:10:15.123456Z`, the time `a_new_project` stamps.
- Projects are registered before documents: the `entities.project_id` foreign key needs the project row.
- `source_path` and `stem` are derived from the document id, so they are unique within a project as the `UNIQUE` constraints need.
- With no projects, no documents and `store=False`, `wired` touches neither SQLite nor disk: `count_projects` then reaches "no store".

- [ ] **Step 5: Run the four files to see them pass**

Run: `timeout 300 uv run pytest -q --durations=5 tests/modules/projects/application/test_init_project.py tests/modules/projects/application/test_list_projects.py tests/modules/projects/application/test_find_current_project.py tests/modules/projects/application/test_relink_project.py`
Expected: `34 passed` (9 init + 2 list + 5 find + 16 relink rows + 2 relink standalone), none of the durations over 1 s.

If a row fails, read the real outcome. The real `DbProjectRepo` wins over the fake unless the fake was right and the real code is wrong (spec section 6); in that case stop and fix `unlit/` with a test of its own and a section in `docs/project/engine-deviations.md`. None is expected: the trial run of this plan passed all four files.

- [ ] **Step 6: Probe the `store` contract (Review Focus 2)**

Write `/tmp/rc13-probe.py` (outside the repo):

```python
from tests.fakes.edges import DATA, SANDBOX, fresh_sandbox
from tests.modules.projects.application.wired import wired

fresh_sandbox()
wired(store=True)
print("store=True:", (DATA / "unlit" / "unlit.db").is_file())
fresh_sandbox()
wired()
print("nothing given:", sorted(SANDBOX.rglob("*")))
```

Run: `uv run python /tmp/rc13-probe.py`
Expected:
```
store=True: True
nothing given: []
```

- [ ] **Step 7: Gates**

Run: `timeout 600 uv run pytest -q`, then `uv run ruff check`, then `uv run xarch check --strict`
Expected: all green. (`helpers.py` still exists and still serves count, purge and forget; that is fine until Task 2.)

- [ ] **Step 8: Commit**

```bash
git add tests/modules/projects/application/wired.py \
  tests/modules/projects/application/test_init_project.py \
  tests/modules/projects/application/test_list_projects.py \
  tests/modules/projects/application/test_find_current_project.py \
  tests/modules/projects/application/test_relink_project.py
git commit -m "tests(projects): wired runs the projects use cases over the real program; init, list, find_current and relink use it"
```

- [ ] **Step 9: See each row fail for the right reason (recipe step 4), then put it back**

For each flip below: make the one edit, run the file, see exactly the failure named, then restore with `git checkout -- <file>`. After the last flip, `git status --short` shows nothing under `tests/`.

| File | Row / test | Edit | Expected failure |
|---|---|---|---|
| `test_init_project.py` | `a registered root keeps its id and created_at and takes the new name ...` | `Registered(a_project("/r/myrepo", "second-name"))` → `Registered(a_project("/r/myrepo", "first-name"))` | `1 failed`; the real project has `name='second-name'` |
| `test_init_project.py` | `a new root is registered under its folder name ...` | its `Registered(a_new_project("/r/myrepo", "myrepo"))` → `Registered(a_new_project("/r/myrepo", "flipped"))` (the first occurrence in the file, line 15) | `1 failed`; real `name='myrepo'` |
| `test_list_projects.py` | `projects are listed oldest first ...` | `Listed((EARLIER, LATER))` → `Listed((LATER, EARLIER))` | `1 failed`; real order EARLIER, LATER |
| `test_find_current_project.py` | `inside a nested project the inner one wins` | `Found(B)` → `Found(A)` | `1 failed`; real `Found(B)` |
| `test_find_current_project.py` | `with nothing registered there is nothing above` | given `{}` → `{"projects": (A,)}` | `1 failed`; real `Found(A)` |
| `test_relink_project.py` | `by id (brd test_master.py:563)` | `Relinked(MOVED), id="by id` → `Relinked(P), id="by id` | `1 failed`; real `root_path='/r/new'` |
| `test_relink_project.py` | `an unknown id is not found ...` | `NotFound(UNKNOWN)` in that row → `Relinked(MOVED)` | `1 failed`; real `NotFound(...)` |
| `test_relink_project.py` | `a root held by another project is refused ...` | `RootTaken("/r/b", a_project("/r/b", name="b", id=B_ID))` → `RootTaken("/r/b", a_project("/r/a", id=A_ID))` | `1 failed`; the real holder is b, read back from SQLite |
| `test_relink_project.py` | `test_a_reference_not_found_changes_no_project` | `Listed((P,))` → `Listed(())` | `1 failed` |
| `test_relink_project.py` | `test_a_root_held_by_another_project_changes_no_project` | `Listed((a, b))` → `Listed((a,))` | `1 failed` |

Run for each: `timeout 300 uv run pytest -q tests/modules/projects/application/<file>`; restore: `git checkout -- tests/modules/projects/application/<file>`.

A flip that still passes means the row does not reach the code its id names: fix its `given` (not its `then`), rerun Step 5, amend the commit.

---

### Task 2: forget, count and purge on the real code; the fakes, the helper and the mocks go

**Files:**
- Modify: `tests/architecture/test_fakes_are_edges.py:77-80` and `:103`
- Delete: `tests/modules/projects/application/helpers.py`, `tests/fakes/fake_project_repo.py`, `tests/fakes/fake_data_folder.py`
- Modify: `tests/modules/projects/application/test_forget_project.py` (imports, lines 1-18; the last two tests, lines 83-100)
- Rewrite: `tests/modules/projects/application/test_count_projects.py`, `tests/modules/projects/application/test_purge_data.py`

**Interfaces:**
- Consumes (from Task 1): `tests.modules.projects.application.wired.BACKUPS: Path`, `controller(projects=(), now=NOW, ids=(AN_ID,), documents=None, store=False) -> ProjectsController`; `tests.fakes.edges.DATA`.
- Produces: nothing new; the guard tuples `LEGACY_PROJECTS = ()` and `LEGACY_MOCKS` without `"DocumentBackups"`.

- [ ] **Step 1: Tighten the guard (the failing change)**

In `tests/architecture/test_fakes_are_edges.py` replace

```python
LEGACY_PROJECTS = (
    "FakeProjectRepo",
    "FakeDataFolder",
)
```

with

```python
LEGACY_PROJECTS = ()
```

and in `LEGACY_MOCKS` delete the one line

```python
    "DocumentBackups",
```

so it reads

```python
LEGACY_MOCKS = (
    "CheckpointJournal",
    "DetachFiles",
    "PhaseJournal",
    "RunJournal",
    "StepJournal",
    "StoreFolders",
)
```

`LEGACY_PROJECTS` stays defined (it is listed in `_LEGACY_TUPLES`).

- [ ] **Step 2: Run the guard to see it fail**

Run: `timeout 300 uv run pytest -q tests/architecture/test_fakes_are_edges.py`
Expected: FAIL. `FakeProjectRepo` and `FakeDataFolder` are named as fakes that are neither edges nor listed, and `Mock(spec=DocumentBackups)` in `helpers.py` and `test_forget_project.py` is named as a mock of a port not listed.

- [ ] **Step 3: Delete the fakes and the helper**

```bash
git rm tests/modules/projects/application/helpers.py tests/fakes/fake_project_repo.py tests/fakes/fake_data_folder.py
```

- [ ] **Step 4: Move `test_forget_project.py` onto `wired`**

Replace lines 1-18 (the docstring and the imports, through the closing `)` of the `contract` import) with:

```python
"""Use case: forget a registered project."""
from pathlib import Path

import pytest

from tests.modules.projects.application.wired import BACKUPS, controller
from tests.modules.projects.builders import a_project
from unlit.modules.projects.contract import (
    ForgetProject,
    Forgotten,
    Listed,
    ListProjects,
    NotFound,
    NothingAbove,
    NotRegisteredAt,
)
```

(`from unittest.mock import Mock` and the `DocumentBackups` import go.) The constants, the 17-row table, `test_a_forgotten_project_is_no_longer_listed`, `test_a_forgotten_nested_project_hands_its_folder_back_to_the_outer_one` and the `@pytest.mark.parametrize("when", [...])` of the refusal test stay as they are.

Replace the two functions at the end of the file (from `def test_a_refusal_forgets_nothing_and_discards_no_backup(when):` to the end) with:

```python
def test_a_refusal_forgets_nothing_and_discards_no_backup(when):
    projects = controller(projects=(A, C), documents={A_ID: ("d1", "d2")})
    projects.forget(when)
    assert projects.list_projects(ListProjects()) == Listed((A, C))
    assert (BACKUPS / "d1.md").exists() and (BACKUPS / "d2.md").exists()


def test_forgetting_discards_the_backups_of_the_projects_documents_once():
    projects = controller(projects=(A, C), documents={A_ID: ("d1", "d2"), C_ID: ("d3",)})
    assert projects.forget(ForgetProject(Path("/r/repo"), None, None)) == Forgotten(A)
    assert [(BACKUPS / f"{name}.md").exists() for name in ("d1", "d2", "d3")] == [False, False, True]
```

- [ ] **Step 5: Rewrite `test_count_projects.py` and `test_purge_data.py`**

`tests/modules/projects/application/test_count_projects.py`, whole file:

```python
"""Use case: count the registered projects before a purge."""
import pytest

from tests.modules.projects.application.wired import controller
from tests.modules.projects.builders import a_project
from unlit.modules.projects.contract import Counted, CountProjects

A = a_project("/r/a", name="a", id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
B = a_project("/r/b", name="b", id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", created_at="2026-03-04T05:06:07+00:00")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"projects": (A, B)}, CountProjects(), Counted(2), id="the registered roots are counted"),
    pytest.param({"store": True}, CountProjects(), Counted(0), id="a store with no project counts none"),
    pytest.param({}, CountProjects(), Counted(0),
                 id="no store, one behind the newest version or one unreadable counts none (brd master.py:225-237)"),
])
def test_count_projects(given, when, then):
    assert controller(**given).count_projects(when) == then
```

`tests/modules/projects/application/test_purge_data.py`, whole file:

```python
"""Use case: delete every project's data."""
import pytest

from tests.fakes.edges import DATA
from tests.modules.projects.application.wired import controller
from tests.modules.projects.builders import a_project
from unlit.modules.projects.contract import Counted, CountProjects, Purged, PurgeData

A = a_project("/r/a", name="a", id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
B = a_project("/r/b", name="b", id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", created_at="2026-03-04T05:06:07+00:00")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"projects": (A, B)}, PurgeData(), Purged(2),
                 id="a purge answers how many were registered (brd test_master.py:171)"),
    pytest.param({"store": True}, PurgeData(), Purged(0),
                 id="a purge of an empty store answers none (brd test_master.py:187)"),
    pytest.param({}, PurgeData(), Purged(0), id="a purge with no readable store answers none"),
])
def test_purge_data(given, when, then):
    assert controller(**given).purge(when) == then


def test_after_a_purge_nothing_is_counted():
    projects = controller(projects=(A, B))
    projects.purge(PurgeData())
    assert projects.count_projects(CountProjects()) == Counted(0)
    assert not (DATA / "unlit").exists()
```

`A` and `B` have distinct ids, roots and `created_at`. The row ids are unchanged.

- [ ] **Step 6: Run the module, the guard and the leftovers checks**

Run: `timeout 300 uv run pytest -q --durations=10 tests/modules/projects/application tests/architecture/test_fakes_are_edges.py`
Expected: all pass; no duration in `tests/modules/projects/application` over 1 s.

Run: `grep -rwn "FakeProjectRepo\|FakeDataFolder\|projects.application.helpers" tests unlit; grep -rn "spec=DocumentBackups" tests`
Expected: no output.

Run: `grep -rn "Listed((" tests/modules/projects/application/test_*.py`
Expected: every expectation with two projects is `Listed((A, C))` (forget), `Listed((a, b))` (relink) or `Listed((EARLIER, LATER))` (list); each pair has distinct `created_at` (Review Focus 3). Any other two-project `Listed` must get distinct `created_at` in its `given`.

Run: `uv run pytest --collect-only -q tests/modules/projects/application | grep :: | sort > /tmp/rc13-after.txt; diff /tmp/rc13-before.txt /tmp/rc13-after.txt && echo SAME`
Expected: `SAME` (96 ids, none dropped).

- [ ] **Step 7: Gates**

Run: `timeout 600 uv run pytest -q`, then `timeout 300 uv run pytest -q tests/architecture`, then `uv run ruff check`, then `uv run xarch check --strict`
Expected: all green.

- [ ] **Step 8: Commit**

```bash
git add -A tests/architecture/test_fakes_are_edges.py tests/fakes/fake_project_repo.py tests/fakes/fake_data_folder.py \
  tests/modules/projects/application/helpers.py \
  tests/modules/projects/application/test_forget_project.py \
  tests/modules/projects/application/test_count_projects.py \
  tests/modules/projects/application/test_purge_data.py
git commit -F - <<'MSG'
tests(projects): test_count_projects, test_find_current_project, test_forget_project, test_init_project, test_list_projects, test_purge_data, test_relink_project run the real code

Dropped: none

wired writes a document's entities and documents rows as well as its backup file, not the backup file alone: the real
forget discards the ids DbProjectRepo.forget reads from entities, so backup files alone would reach no discard.
test_forgetting_discards_the_backups_of_the_projects_documents_once keeps its name; "once" is not observable on disk,
the test now proves that the forgotten project's backups are gone and the other project's are kept.
MSG
```

- [ ] **Step 9: See each row fail for the right reason (recipe step 4), then put it back**

Same procedure as Task 1, Step 9: one edit, run the file with `timeout 300 uv run pytest -q tests/modules/projects/application/<file>`, see the failure, `git checkout -- tests/modules/projects/application/<file>`.

| File | Row / test | Edit | Expected failure |
|---|---|---|---|
| `test_forget_project.py` | `the current project at its root (brd test_cli.py:210)` | its `Forgotten(A)` → `Forgotten(C)` | `1 failed`; real `Forgotten(A)` |
| `test_forget_project.py` | `an unregistered path (brd test_master.py:149)` | `NotRegisteredAt("/r/none")` → `Forgotten(A)` | `1 failed`; real `NotRegisteredAt` |
| `test_forget_project.py` | `nothing registered above (brd test_master.py:873)` | `NothingAbove("/elsewhere")` in that row → `Forgotten(A)` | `1 failed`; real `NothingAbove` |
| `test_forget_project.py` | `an unknown id (brd test_master.py:752)` | `NotFound(UNKNOWN)` → `Forgotten(A)` | `1 failed`; real `NotFound` |
| `test_forget_project.py` | `test_a_forgotten_project_is_no_longer_listed` | `Listed((C,))` → `Listed((A, C))` | `1 failed` |
| `test_forget_project.py` | `test_a_forgotten_nested_project_hands_its_folder_back_to_the_outer_one` | `(Forgotten(B), Forgotten(A))` → `(Forgotten(B), Forgotten(B))` | `1 failed` |
| `test_forget_project.py` | `test_a_refusal_forgets_nothing_and_discards_no_backup` | `assert (BACKUPS / "d1.md").exists() and ...` → `assert not (BACKUPS / "d1.md").exists()` | `3 failed` (the kept file is there) |
| `test_forget_project.py` | `test_forgetting_discards_the_backups_of_the_projects_documents_once` | `[False, False, True]` → `[False, False, False]` | `1 failed`, `At index 2 diff: True != False` (C's backup kept) |
| `test_count_projects.py` | `the registered roots are counted` | `Counted(2)` → `Counted(0)` | `1 failed`; real `Counted(2)` |
| `test_purge_data.py` | `a purge answers how many were registered ...` | `Purged(2)` → `Purged(0)` | `1 failed`; real `Purged(2)` |
| `test_purge_data.py` | `test_after_a_purge_nothing_is_counted` | `assert not (DATA / "unlit").exists()` → `assert (DATA / "unlit").exists()` | `1 failed` |

The `store=True` and `{}` rows of count and purge both answer `0` (the service maps the folder's `None` and `0` to `0`), so only the count value can be flipped there; the difference between them is shown by the probe of Task 1, Step 6. Say this in the report.

After the last flip: `git status --short` shows nothing under `tests/`.

- [ ] **Step 10: Report**

The report names: the `documents` deviation (rows and backup file, spec section 2); that `test_forgetting_..._once` keeps its name and what it now proves; that count and purge flips can only change the count value; `Dropped: none`; the slowest test of the module from Step 6.

---

## Self-review against the spec

- **§1 Goal / inherited constraints:** real controller via `wired_app` (Task 1, Step 4); `FakeProjectRepo`, `FakeDataFolder`, `helpers.py`, both `Mock(spec=DocumentBackups)` deleted, `LEGACY_PROJECTS = ()`, `DocumentBackups` out of `LEGACY_MOCKS`, all in one commit (Task 2, Steps 1-8); conftest already autouse (unchanged); under 1 s (Task 1 Step 5, Task 2 Step 6).
- **§2 `wired.py` contract:** `BACKUPS`, `wired`, `controller` with the five keywords; module `NOW`/`AN_ID`; `register` through `app.ports.projects.repo`; `entities` + `documents` rows through `app.store.connect()` and backup file through `app.ports.board.backups.write`; projects before documents; `store=True` opens the store; nothing written otherwise (probed, Task 1 Step 6); root paths unchanged; no `board` import.
- **§3 per file:** import-only files (Task 1 Step 2); forget refusal and discard tests (Task 2 Step 4); count and purge tables and the added `DATA/unlit` assertion (Task 2 Step 5); recipe step 4 flips for `Registered`, `Listed`, `Found`, `NothingAbove`, `Relinked`, `NotFound`, `RootTaken` (Task 1 Step 9) and `Forgotten`, `NotRegisteredAt`, `Counted`, `Purged` and every standalone test (Task 2 Step 9).
- **§4 deletions and guard:** Task 2 Steps 1-3, greps in Step 6; `test_wired_edges.py`, `logic/`, the test map and `board-parity.md` untouched.
- **§5 ids:** before/after diff (Task 1 Step 1, Task 2 Step 6); `Dropped: none` in the commit.
- **§6 bugs:** Task 1 Step 5 says what to do if the real code disagrees; none expected (a trial run of this plan's code passed the module and `tests/architecture`, with `ruff` and `xarch check --strict` clean).
- **§8 checks and commit message:** Task 2 Steps 6-8, subject verbatim from the spec.
- **§9 Review Focus:** all five carried into the Review Focus section above with their pins.
- **Placeholders:** none; every code step carries the full code. **Names:** `BACKUPS`, `wired`, `controller`, `A`, `B`, `C`, `A_ID`, `C_ID`, `DATA` used consistently across tasks.
<!-- task-pipeline: validated -->
