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
