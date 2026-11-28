# 02.2.1 projects: `init` and `projects`, on a new store — spec

Card `1fa70f57`, story 2 (Projects) of phase 02, first subtask. Parent design:
`docs/superpowers/specs/2026-11-28-phase-02-board-design.md` (cited below as *design*, by section and line). Source
ported: `/home/mtts/Code/brd` at `b2635ed`, read-only (cited as `brd:<file>:<line>`).

## Intent

`unlit init [--name NAME]` registers the working directory as a project, and `unlit projects` lists the registered
projects. Both answer exactly as `brd init` and `brd projects` do: the same JSON, the same `--pretty`/`--human` text,
exit 0. To get there this card brings the store every later board command uses:

- the clock and id ports in `kernel/`, their platform implementations, and their fakes;
- a SQLite client in `platform/` (WAL, foreign keys on, a 10 s busy timeout, migrations applied under
  `BEGIN IMMEDIATE`);
- the store file `<data folder>/unlit.db`, created on the first command that needs it and never before;
- the first migration, in `bootstrap/migrations/`: `brd`'s whole schema version 5, created as this store's version 1,
  every table, check, index and trigger, so later stories add no migration;
- the `projects` module (domain, ports, service, controller, adapter, contract) and its two commands.

The design's story 1 lists the clock and id ports and the SQLite client under Foundations (design, The stories,
l. 175-176); they were not built there (`unlit/kernel/` and `unlit/bootstrap/migrations/` hold only `__init__.py`,
`unlit/platform/` only `files.py`), and the card assigns them here.

## Inherited constraints

| Constraint | Source |
|---|---|
| Rewrite into the rings, not a copy; `brd`'s tests ported as scenarios | design, Source being ported, l. 32-35; Approaches, l. 81 |
| Same JSON envelope and field names, same `error.type`, same exit codes, same `--pretty` text; ids and timestamps compared by shape | design, Done when, l. 20-22; Behaviour > Output, l. 153-157 |
| Board commands sit at the top level (`unlit init`, not `unlit projects init`); `profile` stays a group | design, Decisions > Shape, l. 108-110 |
| Two modules, `projects` (the registry) and `board`; this card builds `projects` | design, Decisions > Shape, l. 105-107 |
| One SQLite file `$XDG_DATA_HOME/unlit/unlit.db` (default `~/.local/share/unlit/unlit.db`); `brd`'s data never read or written | design, Decisions > Shape, l. 111-112 |
| Schema = `brd`'s version 5 as this store's version 1, by a migration in `bootstrap/migrations/`; WAL, foreign keys on, `BEGIN IMMEDIATE` for writes that must not interleave; later changes are new migration files | design, Decisions > Shape, l. 113-115 |
| The clock and new ids through two kernel ports with platform implementations and fakes; the working directory read in `cli/` and passed in | design, Decisions > Shape, l. 120-121 |
| Ids are full uuid4 strings | design, Behaviour > Ids, l. 132 |
| `--pretty` on board commands is `brd`'s text; on `profile` it stays indented JSON | design, Calls to review 1, l. 197-199 |
| No SQL or file access outside `adapters/` and `platform/`; clock, ids, environment read only in `bootstrap/` and `platform/` | design, Anti-goals, l. 60-61 |
| No loosening: no baseline, no dropped guard, no part made untested; do not edit `tests/architecture/test_rules.py` | design, Anti-goals, l. 58-59; `AGENTS.md`, "What not to do" |
| Each subtask passes `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` alone; a subtask is a vertical slice | design, Constraints, l. 67-71 |
| No `#` comments in `unlit/` or `tests/`; docstrings state a contract only | design, Constraints, l. 65-66; card |
| Python 3.13, no new runtime dependency: SQLite through stdlib `sqlite3`, not `sqlmodel` | design, Constraints, l. 72-73 |
| Tests: use case = one Given/When/Then table over the controller with fakes, a row per `Result` variant; each adapter unit-tested against a real SQLite file in a temporary folder; each command has rendering and acceptance tests | design, Decisions > Tests, l. 161-167 |
| A `brd` scenario with no place here is listed as not ported, with the reason | design, Decisions > Tests, l. 168-169 |
| `build_app` creates nothing on disk | `tests/acceptance/test_settings.py` ("building the settings and the app creates nothing"); spec 02.1.2, Out of scope |
| Table model = the database's shape, defined once in `platform/sql/tables/`; a migration builds tables from it | `docs/project/architecture.md` 9.2 and 9.4 |
| Do not push, do not run `uv tool install`, do not touch `~/.local` | card |

## Behaviour ported from `brd`

### `init`

`brd:src/brd/cli/project.py:17-39`, `brd:src/brd/master.py:76-92`, `brd:src/brd/db.py:508-517`.

- Options: `--name TEXT` (help `Override the default project name.`), `--pretty`/`--human` (one boolean option, help
  `Human-readable output.`, `brd:src/brd/cli/_app.py:59-60`). Help text of the command:
  `Register the current directory as an unlit project.` (`brd`'s says "a brd project"; design l. 156-157 asks for
  `unlit` in agent-facing text).
- The root is `str(Path.cwd())`, read in `cli/`. Nothing is resolved further: `Path.cwd()` already gives the
  physical path.
- The name is `--name` when it is given and non-empty, else the root folder's name (`name or root.name`). So
  `--name ""` falls back to the folder name, and a rerun **without** `--name` sets the name back to the folder name.
- A root not yet registered gets a new id (`str(uuid4())`) and `created_at` = the clock's UTC time as
  `datetime.isoformat()` (for example `2026-11-28T20:10:15.123456+00:00`; with zero microseconds the fraction is
  absent, as `isoformat` does).
- A root already registered keeps its id and `created_at`; only its name changes. The registration is one atomic
  upsert on `root_path` (`INSERT ... ON CONFLICT(root_path) DO UPDATE SET name = excluded.name`), committed, and the
  answer is the row as stored, read back.
- A root inside a registered root is a separate project (nested roots are registered on their own).
- Nothing is written under the root: no file, no folder, `.gitignore` and any `.brd` marker left as they are.
- Output: one line, `{"ok": true, "data": {"id": ..., "name": ..., "root_path": ..., "created_at": ...}}`, keys in
  that order, written by `json.dumps` with its defaults (so non-ASCII is escaped as `\uXXXX`, separators `", "` and
  `": "`). Exit 0.

### `projects`

`brd:src/brd/cli/project.py:42-50`, `brd:src/brd/db.py:530-532`.

- Options: `--pretty`/`--human` as above. Help text: `List all registered projects.`
- Lists every registered project, ordered by `created_at` (text order, `ORDER BY created_at`). Empty store:
  `{"ok": true, "data": []}`. Each item has the four keys in the order above. Exit 0.

### `--pretty` / `--human`

`brd:src/brd/output.py:32-49`. For these two commands the data never holds a `title`, so the text is Python's
`str()` of the data, followed by a newline:

- `init --pretty`: `{'id': '...', 'name': '...', 'root_path': '...', 'created_at': '...'}`
- `projects --pretty`: `[{'id': ..., ...}, {...}]`
- `projects --pretty` on an empty store: an empty line (`all()` of an empty list is true, so `brd` joins nothing and
  prints `"\n"`). Ported as is.

Not indented JSON: `cli/terminal.py`'s `show(..., pretty=True)` (used by `profile`) does not give this and must not be
changed (design, Calls to review 1).

### The store

`brd:src/brd/db.py:12-38`, `brd:src/brd/master.py:27-73`.

- The store is `<settings.data_dir>/unlit.db`. The first command that needs it creates the data folder (with parents)
  and the file. `build_app`, `--version`, `--help` and every `profile` command create nothing.
- A connection: `sqlite3.connect(path, timeout=10)`, the stdlib's default transaction handling (as `brd`), rows read
  by column name, then `PRAGMA journal_mode=WAL` retried every 10 ms while it fails with an error containing
  `locked`, for up to 10 s (SQLite's busy handler does not cover that pragma on a new file), then
  `PRAGMA foreign_keys=ON`. A connection that fails to set up is closed before the error propagates.
- On every open, when `PRAGMA user_version` is below the newest migration's version: commit, `PRAGMA
  foreign_keys=OFF`, `BEGIN IMMEDIATE`, read `user_version` again (another process may have done the work: then roll
  back and continue), run each pending migration's statements in order, set `user_version` to the newest version,
  commit; on any error roll back and re-raise; in every case `PRAGMA foreign_keys=ON` afterwards.
- After the first command, `PRAGMA user_version` of `unlit.db` is `1`, and `PRAGMA journal_mode` read by any new
  connection is `wal`.
- `brd`'s legacy paths (`master.db`, per-project boards, `consolidate`, the one-time notice on stderr) do not exist
  here (design, Approaches, l. 99).

### The schema: `brd` version 5 as version 1

Taken from `init_brd_schema` run on `:memory:` at `b2635ed` (`brd:src/brd/db.py:480-490`). The migration creates
exactly these tables, indexes and triggers, and no others (no `*_register_entity` trigger:
`brd:tests/test_db.py:772`). Column order, types, `NOT NULL`, defaults, checks, keys, `COLLATE`, foreign keys with
their `ON DELETE`, trigger timing/event/`WHEN`/`RAISE` message must match; whitespace and quoting of the stored
`CREATE` text need not.

```sql
CREATE TABLE projects (
    id TEXT PRIMARY KEY NOT NULL,
    name TEXT NOT NULL,
    root_path TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL
);
CREATE TABLE entities (
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL CHECK (kind IN ('card', 'issue', 'document')),
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE
);
CREATE TABLE cards (
    id TEXT PRIMARY KEY REFERENCES entities(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    description TEXT,
    status TEXT NOT NULL CHECK (status IN ('todo', 'in_progress', 'done', 'merged', 'canceled', 'archived')),
    parent_id TEXT REFERENCES cards(id),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE issues (
    id TEXT PRIMARY KEY REFERENCES entities(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    body TEXT,
    status TEXT NOT NULL CHECK (status IN ('open', 'closed')),
    close_reason TEXT CHECK (close_reason IN ('resolved', 'wontfix', 'duplicate')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE documents (
    id TEXT PRIMARY KEY REFERENCES entities(id) ON DELETE CASCADE,
    project_id TEXT NOT NULL,
    title TEXT NOT NULL,
    source_path TEXT NOT NULL,
    stem TEXT NOT NULL COLLATE NOCASE,
    content_hash TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (project_id, source_path),
    UNIQUE (project_id, stem COLLATE NOCASE)
);
CREATE TABLE comments (
    id TEXT PRIMARY KEY,
    entity_id TEXT NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
    author TEXT NOT NULL,
    body TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE tags (
    entity_id TEXT NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
    tag TEXT NOT NULL,
    PRIMARY KEY (entity_id, tag)
);
CREATE TABLE blocked_by (
    card_id TEXT NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
    blocks_on_id TEXT NOT NULL,
    PRIMARY KEY (card_id, blocks_on_id)
);
CREATE TABLE refs (
    src_id TEXT NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
    dst_id TEXT NOT NULL,
    origin TEXT NOT NULL CHECK (origin IN ('explicit', 'link')),
    PRIMARY KEY (src_id, dst_id, origin)
);
CREATE INDEX entities_project ON entities(project_id, kind);
CREATE INDEX blocked_by_target ON blocked_by(blocks_on_id);
CREATE INDEX refs_target ON refs(dst_id);
CREATE INDEX cards_parent ON cards(parent_id, created_at);
CREATE TRIGGER documents_project_insert BEFORE INSERT ON documents
    WHEN NEW.project_id IS NOT (SELECT project_id FROM entities WHERE id = NEW.id)
    BEGIN SELECT RAISE(ABORT, 'a document must be in the same project as its entity'); END;
CREATE TRIGGER documents_project_update BEFORE UPDATE OF id, project_id ON documents
    WHEN NEW.project_id IS NOT (SELECT project_id FROM entities WHERE id = NEW.id)
    BEGIN SELECT RAISE(ABORT, 'a document must be in the same project as its entity'); END;
CREATE TRIGGER cards_parent_project_insert BEFORE INSERT ON cards
    WHEN NEW.parent_id IS NOT NULL
     AND (SELECT project_id FROM entities WHERE id = NEW.parent_id) IS NOT NULL
     AND (SELECT project_id FROM entities WHERE id = NEW.parent_id) IS NOT (SELECT project_id FROM entities WHERE id = NEW.id)
    BEGIN SELECT RAISE(ABORT, 'a card''s parent must be in the same project as the card'); END;
CREATE TRIGGER cards_parent_project_update BEFORE UPDATE OF parent_id ON cards
    WHEN NEW.parent_id IS NOT NULL
     AND (SELECT project_id FROM entities WHERE id = NEW.parent_id) IS NOT NULL
     AND (SELECT project_id FROM entities WHERE id = NEW.parent_id) IS NOT (SELECT project_id FROM entities WHERE id = NEW.id)
    BEGIN SELECT RAISE(ABORT, 'a card''s parent must be in the same project as the card'); END;
```

`blocked_by.blocks_on_id`, `refs.dst_id` and `documents.project_id` carry no foreign key (edges to something forgotten
read "not-found", design l. 140-141). Tables are created in an order that lets every `REFERENCES` resolve (projects,
entities, then the rest).

## Required outcome

### 1. Kernel ports

- `unlit/kernel/time.py`: `Clock`, a `Protocol` with `now(self) -> datetime`. Contract: an aware UTC datetime.
- `unlit/kernel/identifiers.py`: `IdSource`, a `Protocol` with `new(self) -> UUID`. Contract: a fresh uuid4 on every
  call.
- Both carry `typing.runtime_checkable` so their unit tests (outcome 8) can state that a matching object satisfies
  them; kernel imports only kernel.

### 2. Platform

- `unlit/platform/clock.py`: `SystemClock.now()` = `datetime.now(UTC)`.
- `unlit/platform/ids.py`: `RandomIds.new()` = `uuid4()`.
- `unlit/platform/sql/tables/<table>.py`, one file per table (`projects`, `entities`, `cards`, `issues`, `documents`,
  `comments`, `tags`, `blocked_by`, `refs`): the table's `CREATE TABLE` statement, followed by the `CREATE INDEX` and
  `CREATE TRIGGER` statements on that table, as one tuple of SQL strings named for the table (`PROJECTS`, `CARDS`,
  ...). This is the "table model, defined once" of `architecture.md` 9.2 in `sqlite3` terms: no module's types.
- `unlit/platform/sql/client.py` (names are the planner's to refine):
  - `Migration`: frozen dataclass, `version: int`, `statements: tuple[str, ...]`.
  - `SqliteClient(path: Path, migrations: Sequence[Migration])`. Building it touches nothing.
    `connect()` is a context manager that opens one connection as "The store" above describes (mkdir of
    `path.parent`, WAL retry, foreign keys, pending migrations under `BEGIN IMMEDIATE`), yields it, and closes it on
    exit, whatever happened. Every call opens a fresh connection, so the client may be shared across threads.
  - No `os.environ`; no module's types.

### 3. The migration

- `unlit/bootstrap/migrations/v0001_brd_schema.py` (a name that does not start with a digit, so it is imported
  normally; no `importlib`): `MIGRATION = Migration(1, (*PROJECTS, *ENTITIES, *CARDS, *ISSUES, *DOCUMENTS, *COMMENTS,
  *TAGS, *BLOCKED_BY, *REFS))`, importing the tuples from `platform/sql/tables/`.
- `unlit/bootstrap/migrations/__init__.py`: `MIGRATIONS = (v0001_brd_schema.MIGRATION,)`, the ordered list bootstrap
  hands to the client.

### 4. The `projects` module

`unlit/modules/projects/` with every layout folder and `__init__.py` (`domain/`, `application/{logic,ports,services}`,
`adapters/`, `contract/`), following `profile`'s shape. Run `uv run xarch where <path>` before each file.

- `domain/published.py`: `Project`, a frozen dataclass with fields in this order: `id: str`, `name: str`,
  `root_path: str`, `created_at: str`. It is the one project type: the contract re-exports it; no `ProjectView` or row
  class with the same fields (no-twins).
- `application/ports/project_repo.py`: `ProjectRepo` (`Protocol`):
  - `register(self, project: Project) -> Project`: stores a project whose `root_path` is new; for a `root_path`
    already stored, keeps the stored `id` and `created_at` and takes `project.name`; answers the stored project. One
    atomic step (two concurrent `init`s of one root must not fail on the unique `root_path`), which is why the
    keep-id rule sits behind the port and not in the service as read-then-write.
  - `all(self) -> list[Project]` (or a tuple): every project, ordered by `created_at`.
- `adapters/db_project_repo.py`: `DbProjectRepo(client: SqliteClient)`, the SQL of "Behaviour ported" (upsert,
  commit, read back by `root_path`; `SELECT ... ORDER BY created_at`), translating rows to `Project`.
- `application/services/project_service.py`: `ProjectService(repo: ProjectRepo, clock: Clock, ids: IdSource)`.
  `init(root: Path, name: str | None) -> Project` builds
  `Project(id=str(ids.new()), name=name or root.name, root_path=str(root), created_at=clock.now().isoformat())` and
  registers it. The list operation must not be a bare `return self._repo.all()` (xarch's pass-through finding fails
  `--strict`); it converts (for example to a tuple) or the controller builds the result.
- `contract/commands.py`: `InitProject(root: Path, name: str | None)`, `ListProjects()`.
- `contract/results.py`: `Registered(project: Project)`, `InitProjectResult = Registered`; `Listed(projects:
  tuple[Project, ...])`, `ListProjectsResult = Listed`. Single variants: neither use case has a failure `brd` reports
  (no `BrdError` reaches these commands; `ProjectNotFoundError` belongs to `--relink`/`forget`).
- `contract/__init__.py`: re-exports with `__all__`.
- `application/controller.py`: `ProjectsController(service)` with `init(cmd: InitProject) -> InitProjectResult` and
  `list(cmd: ListProjects) -> ListProjectsResult` (method names are the planner's).

### 5. CLI

- `cli/commands/projects.py`: the two commands, registered at the top level (`unlit init`, `unlit projects`), not as a
  group. `init` passes `Path.cwd()` and `--name` to the controller. Both render `dataclasses.asdict(project)` (keys in
  field order) through the brd renderer below. The mechanism of top-level registration (for example a
  `register(cli: Typer)` function, or `cli.command(name=...)` in bootstrap) is the planner's, but bootstrap and
  `tests/cli/conftest.py` must register them the same way.
- `cli/terminal.py`: add a brd-style renderer: JSON = `json.dumps({"ok": True, "data": data})` with defaults on one
  line; pretty = `str(data)`, with one exception for an empty list, which shows an empty line. `brd`'s other branch
  (the `"{id}  [{status}]  {title}"` lines for a list of dicts holding `title`, `brd:output.py:38-41`) is not built
  here: no command of this card renders it, and the cards story adds it. Output through `typer.echo`. The existing
  `show`/`fail` stay unchanged for `profile`.
- `cli/dependencies.py`: `projects_controller(ctx) -> ProjectsController`.

### 6. Bootstrap

- `build_app(settings)` builds `SqliteClient(settings.data_dir / "unlit.db", MIGRATIONS)`, `DbProjectRepo`,
  `ProjectService(repo, SystemClock(), RandomIds())`, `ProjectsController`, puts it on `App.projects`, and registers
  the two commands. Still creates nothing on disk.

### 7. Fakes

- `tests/fakes/fake_project_repo.py`: `FakeProjectRepo(projects: Iterable[Project] = ())`, in memory, keyed by
  `root_path`, with `register` keeping id and `created_at` of a known root and `all` sorted by `created_at`.
- `tests/fakes/fake_clock.py`: `FakeClock(now: datetime)` answering that time.
- `tests/fakes/fake_id_source.py`: `FakeIdSource(*ids: UUID)` answering them in order.

Each is named by an integration test (xarch refuses an unnamed fake).

### 8. Tests

Ported scenarios carry their `brd` origin in the test id or name where it helps, never as a `#` comment.

**unit — `tests/kernel/test_time.py`, `tests/kernel/test_identifiers.py`.** Reason: `xarch where unlit/kernel/time.py`
names these files as the unit tests of the ports. Kernel tests import only kernel (and the stdlib and pytest) and no
fakes: each declares a small stand-in class in the test file (`xarch check --strict` accepts that). A
`Mock(spec=["now"])` does not pass `isinstance` against a `runtime_checkable` protocol on Python 3.13.
- an object with `now()` returning a datetime is a `Clock`; one without `now` is not.
- an object with `new()` is an `IdSource`; one without is not.

**unit — `tests/modules/projects/adapters/test_db_project_repo.py`.** Reason: an adapter's translation, against a real
SQLite file in `tmp_path` (design l. 164; `profile`'s adapter tests already use real files). The test builds
`SqliteClient(tmp_path / "unlit.db", (Migration(1, PROJECTS),))` from `platform/` (adapter tests may import platform,
not bootstrap).
- a new project is stored and answered as stored (`brd:test_db.py:357`).
- a second register of the same root keeps id and `created_at`, takes the name, and the store holds one row
  (`brd:test_db.py:364`).
- `all` answers every project ordered by `created_at`, inserted later-first (`brd:test_db.py:380,388`).
- `all` on an empty store is empty (`brd:test_master.py:207`).
- a registration is visible to another client on the same file (committed) (`brd:test_db.py:397`).
- the client's connection has `journal_mode` `wal` and `foreign_keys` `1` (`brd:test_db.py:26`): one test that opens
  `client.connect()` beside the repo, flagged below.
- concurrent first opens: 20 attempts, each on a fresh file, 4 threads behind a `threading.Barrier`, each calling
  `DbProjectRepo(SqliteClient(...)).all()`; no thread raises, and afterwards `user_version` is 1
  (`brd:test_db.py:883`, `brd:test_single_db_migration.py:478`).
- a migration already applied by another connection is not applied twice: two clients on one file, both list; no
  error, `user_version` 1 (the re-read under `BEGIN IMMEDIATE`).
- a failing migration leaves nothing behind: a client with `Migration(1, (*PROJECTS, "NOT SQL"))` raises
  `sqlite3.OperationalError` on `connect()`; afterwards a plain `sqlite3` connection reads `user_version` 0 and finds
  no `projects` table.

**integration — `tests/modules/projects/application/test_init_project.py` and `test_list_projects.py`** (file names
from the `Result` unions), with `tests/modules/projects/builders.py` (`a_project(...)`, `NOW`, `AN_ID`) and
`application/helpers.py` (`controller(projects=(), now=NOW, ids=(AN_ID,))`). Reason: one use case through the real
controller and service with fakes, `given`/`when`/`then` columns, `pytest.param(..., id=...)`.

`test_init_project`, every row `then` = `Registered(...)`:

| id | given | when | then |
|---|---|---|---|
| a new root is registered under its folder name with a new id and the clock's time | nothing | `InitProject(Path("/r/myrepo"), None)` | `Project(str(AN_ID), "myrepo", "/r/myrepo", NOW.isoformat())` |
| a name overrides the folder name | nothing | `InitProject(root, "custom-name")` | name `custom-name` (`brd:test_cli.py:93`) |
| an empty name falls back to the folder name | nothing | `InitProject(root, "")` | name `myrepo` |
| a registered root keeps its id and created_at and takes the new name | `a_project(root, name="first-name")` | `InitProject(root, "second-name")` | old id and `created_at`, name `second-name` (`brd:test_master.py:107,246`) |
| a registered root rerun without a name takes its folder name back | `a_project(root, name="custom")` | `InitProject(root, None)` | old id, name `myrepo` |
| a root inside a registered root is a project of its own | `a_project("/r")` | `InitProject(Path("/r/sub"), None)` | new id, name `sub` (`brd:test_master.py:501`) |
| a second root gets its own id | `a_project("/r/repo1", id=other)` | `InitProject(Path("/r/repo2"), None)` | id `str(AN_ID)` (`brd:test_master.py:263`) |

`test_list_projects`, every row `then` = `Listed(...)`:

| id | given | then |
|---|---|---|
| nothing registered lists nothing | nothing | `Listed(())` |
| projects are listed oldest first | two projects, the later one given first | both, earlier first (`brd:test_master.py:120`) |

**rendering — `tests/cli/commands/test_projects.py`.** Reason: what is shown for each `Result`, with a `Mock`
controller injected through `tests/cli/conftest.py` (which gains `projects` on `_Obj` and registers the two commands);
asserts output only, never an exit code.
- `init` shows `Registered(p)` as the one JSON line `{"ok": true, "data": {...}}` with keys `id, name, root_path,
  created_at` in order, byte-exact against `json.dumps`.
- `init --pretty` and `init --human` show `str({'id': ..., ...})` and a newline (`brd:test_output.py:62`,
  `brd:test_cli.py:101`).
- `projects` shows `Listed((p1, p2))` as a JSON list in order; `Listed(())` as `{"ok": true, "data": []}`.
- `projects --pretty` shows `str([{...}, {...}])`; on `Listed(())` it shows an empty line (`"\n"`).
- a name with non-ASCII and a quote (`"café d'été"`) is escaped in JSON (`\u00e9`) and shown by Python `repr` rules in
  `--pretty`.
- `init` passes the working directory and `--name` to the controller (the `Mock` records the command; the assertion
  is on the shown output, with the root put in the answer from the received command).
- the `--help` of `init` and `projects` show their help text, `--pretty`, `--human` and `Human-readable output.`.
  Assert on the output with the ANSI codes removed, `re.sub(r"\x1b\[[0-9;]*m", "", result.output)` (under GitHub Actions typer colours help and the codes split the option
  names, which is why `brd`'s conftest disables it), and assert the two option names separately: the installed typer
  prints them as `--pretty,--human`, with no space.

**acceptance — `tests/acceptance/test_projects.py`.** Reason: the command through the real wiring on a temporary store
(design l. 89, 165-167). Uses the `settings`/`client` fixtures (`tests/acceptance/conftest.py:11-23`) and
`monkeypatch.chdir` into a folder under `tmp_path` named `myrepo`; may inspect `<data>/unlit.db` with stdlib `sqlite3`
(the test's own connection sets `PRAGMA foreign_keys=ON` itself). Imports only `unlit.bootstrap...`, stdlib, pytest.
- `init` exits 0 and answers `ok`, name `myrepo`, `root_path` = the folder, exactly the four keys in order, `id` a
  uuid4 string that round-trips, `created_at` parseable by `datetime.fromisoformat` and aware; the folder is still
  empty; the store holds `("myrepo", root)` (`brd:test_cli.py:62,858`, `brd:test_master.py:30`).
- `init` leaves an existing `.gitignore` and a `.brd` file in the folder byte-for-byte unchanged and adds nothing
  (`brd:test_master.py:53`, without its legacy-board part).
- `init --name custom-name` registers that name (`brd:test_cli.py:93`).
- `init` twice exits 0 both times; `init --name renamed` after `init` keeps id and `created_at`; `projects` then lists
  exactly the second answer, keys in order (`brd:test_cli.py:867`, `brd:test_master.py:246`).
- `init --pretty` / `init --human` (table) exit 0; output is not JSON and contains `myrepo` (`brd:test_cli.py:101`).
- `projects` after `init` lists `myrepo`; on a fresh store lists `[]` and creates `<data>/unlit.db`
  (`brd:test_cli.py:183,192`, `brd:test_master.py:207`).
- `projects --pretty` / `--human` contain `myrepo` and the id, not JSON (`brd:test_cli.py:201,879`).
- nested: `init` in `r`, then in `r/sub`; two projects with different ids (`brd:test_master.py:501`, registration
  part).
- the store: after `init`, `user_version` is 1, `journal_mode` is `wal`; the set of table, index (excluding
  `sqlite_autoindex_*`) and trigger names equals the schema above; `PRAGMA table_info`, `PRAGMA foreign_key_list` and
  `PRAGMA index_list` of each table match the schema above.
- schema scenarios, on the store `init` created, one table test (`pytest.raises(sqlite3.IntegrityError, match=...)`
  where `brd` matches), each row an `id`: a card status `blocked` is refused (`brd:test_db.py:261`); a duplicate
  `root_path` is refused; a duplicate or null project id is refused (`:272,285`); a card parent that does not exist
  fails on the foreign key (`:312`); edge targets accept unknown ids but edge sources do not (`:318`); a duplicate
  `blocked_by` edge is refused (`:334`); a raw card, issue or document row without its entity is refused, and no
  entity is created (`:772`); a document stem is unique per project regardless of case (`:793`); deleting a project
  row cascades its entities, cards, issues, documents, comments and tags and keeps incoming edges from other projects
  (`:805`); a document's project must match its entity's, on insert and on update (`:838`); a card's parent must be
  in the same project, on insert and update, and a non-card parent fails on the foreign key (`:856`).
- `profile explain run.isolation` and `--version` on a fresh settings folder leave the data folder absent.

### Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all clean with this change alone.

## Error paths

| Condition | Required behaviour |
|---|---|
| Any `init`/`projects` success | exit 0, one JSON line or the pretty text, nothing on stderr |
| The data folder cannot be created (for example `XDG_DATA_HOME` under a regular file) or the file cannot be opened | the `OSError`/`sqlite3.OperationalError` propagates uncaught, as in `brd` (no envelope, non-zero exit): no new `error.type` |
| The store stays locked by another writer for more than 10 s | `sqlite3.OperationalError` ("database is locked") propagates, as in `brd` |
| Several first commands at once on a fresh install | all succeed; the schema is created once (`BEGIN IMMEDIATE` plus the re-read of `user_version`) |
| A migration statement fails | the migration's transaction is rolled back, `user_version` stays 0, foreign keys are turned back on, the error propagates |
| The working directory no longer exists | `Path.cwd()` raises `FileNotFoundError`, uncaught, as in `brd` |
| `--name ""` | folder name used |
| Root `/` | name is `""` (`Path("/").name`), as in `brd`; registered normally |
| Two projects with the same `created_at` | listed in SQLite's order, unspecified, as in `brd` |

No new `error.type`: neither command raises a `brd` error at `b2635ed`.

## Not ported, with the reason

- `brd:test_master.py:90,276` and `brd:test_cli.py:79` (rerun keeps the project's cards): there are no cards yet;
  the id/`created_at` part is covered above, the cards part belongs to story 3.
- `brd:test_master.py:302` (unmigrated install keeps the registered id), `test_db.py:88-240` (`init_master_schema`
  and legacy layouts), `test_single_db_migration.py` except `:478`: legacy formats are dropped (design, Approaches,
  l. 99; Calls to review 2).
- `brd:test_master.py:53` legacy board part: legacy layouts are out of scope.
- `brd:test_db.py:33` (`row_factory is sqlite3.Row`): an implementation detail; reading by column name is covered by
  the adapter tests.
- `brd:test_db.py:409,416` (`get_project` by root): no port method answers it in this card; covered implicitly by
  `register` answering the stored row; `resolve_project` belongs to a sibling card.
- `brd:test_output.py:38` (pretty error), `:46,56` (pretty card list): no command here renders them; story 3 (or the
  `--relink`/`forget` card for the error text).
- `brd:test_paths.py` data-folder cases: already in `tests/acceptance/test_settings.py` (02.1.2).

## Out of scope

- `init --relink`, `forget`, `purge`, finding the current project (`resolve_project`): sibling subtasks of story 2
  (design, The stories, l. 178-179).
- `docs/` beside the store (document backups): story 5.
- Cards, issues, documents and every other board command (stories 3-7); only their tables are created here.
- The brd error renderer (`Error (Type): message`) and `fail` for board errors: the first card whose command fails.
- `prompt`, the help epilog, `no_args_is_help`: story 7.
- Legacy `brd` layouts, `master.db`, reading `brd.db`.
- Any change to `profile` output or to `cli/terminal.show`/`fail`.
- The profile, `tests/architecture/test_rules.py`, CI, `uv tool install`, `~/.local`, the `brd` repository.

## Flagged for the maintainer

- **Adapter tests on a real file and one client check.** The unit tier says "no I/O; an adapter gets a stub of its
  client" (`docs/project/testing.md` 1), but the design asks for adapter tests on a real SQLite file (l. 164), as
  `profile`'s adapter tests already do. The WAL/foreign-keys check and the concurrency tests reach `platform/sql/client.py`
  from the adapter test folder, because `platform/` has no tier and acceptance cannot run threads through
  `CliRunner` safely.
- **Schema DDL lives in `platform/sql/tables/`, the migration in `bootstrap/` lists it.** This follows
  `architecture.md` 9.4 and lets adapter tests build the one table they need without importing bootstrap. The
  alternative (DDL inside the migration file) would leave adapter tests unable to build any table.
- **The keep-id rule behind the port.** It is in the repo's atomic upsert, as in `brd`, not in the service, so two
  concurrent `init`s of one root cannot fail; the fake mirrors it, and the acceptance and adapter tests prove the real
  one.

## For the planner

Suggested tasks (each lands green alone only as a whole slice; a smaller split will trip xarch's unused-port,
unnamed-fake or untested-file findings):

1. Kernel ports + `platform/clock.py`, `platform/ids.py` + their fakes + kernel unit tests. Risk: a fake no test names
   fails `--strict`; if so, fold this into task 2.
2. The store and `init`/`projects` end to end: tables, client, migration, module, adapter, service, controller,
   commands, renderer, wiring, conftest changes, unit/integration/rendering/acceptance tests except the schema
   scenarios.
3. The full-schema acceptance tests (names, `PRAGMA` shape, constraint scenarios) and the concurrency adapter tests.

Run `uv run xarch where <path>` before every new file. Table tests use `pytest.mark.parametrize("given, when, then",
[pytest.param(..., id="...")])`. `typer.echo`, never `print`; aware datetimes only (ruff `DTZ`); return types on
public functions; lines up to 140. No `#` comments.

---

# 02.2.1 projects: `init` and `projects`, on a new store — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `unlit init [--name NAME]` registers the working directory as a project and `unlit projects` lists them, answering exactly as `brd init` / `brd projects` do, on a new SQLite store that holds `brd`'s whole schema version 5 as this store's version 1.

**Architecture:** Two kernel ports (`Clock`, `IdSource`) with platform implementations; a `platform/sql/` SQLite client that opens WAL connections and applies migrations under `BEGIN IMMEDIATE`; the schema as one tuple of SQL strings per table in `platform/sql/tables/`, listed by one migration in `bootstrap/migrations/`; a `projects` module (domain, port, service, controller, adapter, contract); two top-level typer commands rendered by a new brd-style renderer in `cli/terminal.py`; `build_app` wires it all and still creates nothing on disk.

**Tech Stack:** Python 3.13, stdlib `sqlite3`, typer 0.29, pytest, ruff, xarch 0.4.0.

**Spec:** `docs/superpowers/specs/02-2-1-projects-init-1fa70f57.md` (prepended above this plan, verbatim). Read it before each task; the plan argues from it.

## Global Constraints

- Gates, each clean after every task alone: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Python 3.13, no new runtime dependency: SQLite through stdlib `sqlite3`, not `sqlmodel`.
- No `#` comments in `unlit/` or `tests/`; docstrings state a contract only.
- `typer.echo`, never `print`; aware datetimes only (ruff `DTZ`); return types on public functions; lines up to 140.
- Same JSON envelope and field names as `brd`: `{"ok": true, "data": ...}` from `json.dumps` with its defaults, keys `id, name, root_path, created_at` in that order; ids and timestamps compared by shape.
- Board commands sit at the top level (`unlit init`, not `unlit projects init`); `profile` stays a group, and its output (`cli/terminal.py` `show`/`fail`) is unchanged.
- One SQLite file `<settings.data_dir>/unlit.db`; `brd`'s data is never read or written.
- Ids are full uuid4 strings (`str(uuid4())`); `created_at` is `datetime.isoformat()` of an aware UTC time.
- No SQL or file access outside `adapters/` and `platform/`; clock, ids, environment read only in `bootstrap/` and `platform/`; the working directory read in `cli/`.
- `build_app` creates nothing on disk.
- Do not edit `tests/architecture/test_rules.py`, the profile (`architecture/unlit/unlit.yaml`), CI, or anything under `~/.local`; do not push; do not run `uv tool install`.
- Run `uv run xarch where <path>` before creating each new file; every path in this plan was checked that way.
- Run every pytest under `timeout`, e.g. `timeout 300 uv run pytest -q`. Never `pkill`/`killall`.

## Review Focus

Inputs and failure modes the spec implies but its own test list does not pin; each has a test added to the task that owns the code:

1. The filesystem root `/` as working directory: name is `""` (`Path("/").name`) and it registers normally — Task 2, row `the filesystem root is registered with an empty name` in `test_init_project.py`.
2. A clock time on the whole second: `created_at` has no fraction (`2026-11-28T20:10:15+00:00`), as `isoformat` does — Task 2, row `a time on the whole second is written without a fraction`.
3. A name with non-ASCII and a quote stored in the real store and read back unchanged by `projects`, escaped as `é` in JSON — Task 3, `test_a_name_with_accents_and_a_quote_comes_back_from_the_store_as_given`.
4. A data folder that cannot be created (`XDG_DATA_HOME` is a regular file): the `OSError` propagates, exit non-zero, nothing on stdout, no envelope — Task 3, `test_a_data_folder_that_cannot_be_made_fails_with_the_error_and_prints_nothing`.
5. A working directory that no longer exists: `Path.cwd()`'s `FileNotFoundError` propagates, exit non-zero, nothing on stdout — Task 3, `test_a_working_directory_that_is_gone_fails_with_the_error`.

Also pinned beyond the spec's list: a data folder whose parents are all missing is created (Task 2, `test_the_folders_of_the_file_are_created_when_missing`); building a client touches nothing (Task 2, `test_building_a_client_touches_nothing`); `--help` creates no store (Task 3).

## File map

| File | Task | Responsibility |
|---|---|---|
| `unlit/kernel/time.py` | 1 | `Clock` port |
| `unlit/kernel/identifiers.py` | 1 | `IdSource` port |
| `unlit/platform/clock.py` | 1 | `SystemClock` |
| `unlit/platform/ids.py` | 1 | `RandomIds` |
| `tests/kernel/__init__.py`, `test_time.py`, `test_identifiers.py` | 1 | unit tests of the ports |
| `unlit/platform/sql/__init__.py`, `unlit/platform/sql/tables/__init__.py` | 2 | packages (empty) |
| `unlit/platform/sql/client.py` | 2 | `Migration`, `SqliteClient` |
| `unlit/platform/sql/tables/projects.py` | 2 | `PROJECTS` |
| `unlit/bootstrap/migrations/v0001_brd_schema.py` | 2, 4 | `MIGRATION` (projects only in 2, the whole schema in 4) |
| `unlit/bootstrap/migrations/__init__.py` | 2 | `MIGRATIONS` |
| `unlit/modules/projects/**` | 2 | the module |
| `tests/fakes/fake_project_repo.py`, `fake_clock.py`, `fake_id_source.py` | 2 | fakes |
| `tests/modules/projects/**` | 2 | builders, helpers, unit, integration tests |
| `unlit/cli/terminal.py` | 3 | add `render` |
| `unlit/cli/dependencies.py` | 3 | add `projects_controller` |
| `unlit/cli/commands/projects.py` | 3 | `init`, `projects`, `register(cli)` |
| `unlit/bootstrap/app.py` | 3 | wire store, module, commands |
| `tests/cli/conftest.py`, `tests/cli/test_terminal.py`, `tests/cli/commands/test_projects.py` | 3 | rendering tests |
| `tests/acceptance/test_projects.py` | 3, 4 | acceptance tests (commands in 3, schema in 4) |
| `unlit/platform/sql/tables/{entities,cards,issues,documents,comments,tags,blocked_by,refs}.py` | 4 | the other eight tables |

Decisions the spec left to the planner:

- Top-level registration is `register(cli: typer.Typer)` in `cli/commands/projects.py`, called by both `build_app` and `tests/cli/conftest.py`.
- Controller methods: `ProjectsController.init(cmd)` and `ProjectsController.list_projects(cmd)` (not `list`, which would shadow the builtin inside the class body). Service methods: `ProjectService.init(root, name)` and `ProjectService.projects() -> tuple[Project, ...]` (the `tuple(...)` keeps it from being a pass-through).
- Renderer: `render(data, *, pretty)` in `cli/terminal.py`.
- Port `ProjectRepo.all()` returns `list[Project]`.
- The spec's suggested task 3 (schema + concurrency) is split differently: the client's own behaviour (WAL, foreign keys, failing migration, re-read under `BEGIN IMMEDIATE`, concurrent first opens) is tested in Task 2 beside the client, so every test lands with the code it proves; Task 4 adds the eight other tables test-first against the full-schema acceptance tests.
- `unlit/modules/projects/application/logic/__init__.py` is created empty: `xarch check` refuses a module without `application/logic/`.

---

## Task 1: The clock and id ports, and their platform implementations

**Files:**
- Create: `unlit/kernel/time.py`, `unlit/kernel/identifiers.py`, `unlit/platform/clock.py`, `unlit/platform/ids.py`
- Test: `tests/kernel/__init__.py` (empty), `tests/kernel/test_time.py`, `tests/kernel/test_identifiers.py`

**Interfaces:**
- Consumes: nothing.
- Produces: `unlit.kernel.time.Clock` (`runtime_checkable` `Protocol`, `now(self) -> datetime`); `unlit.kernel.identifiers.IdSource` (`runtime_checkable` `Protocol`, `new(self) -> UUID`); `unlit.platform.clock.SystemClock().now() -> datetime` (`datetime.now(UTC)`); `unlit.platform.ids.RandomIds().new() -> UUID` (`uuid4()`).

Kernel tests import only `unlit.kernel`, the stdlib and pytest, never fakes, and never call `datetime.now`: each declares a small stand-in class. A `Mock(spec=["now"])` does not pass `isinstance` against a `runtime_checkable` protocol on 3.13, so do not use one.

- [ ] **Step 1: Write the failing tests**

Create `tests/kernel/__init__.py` empty, then:

`tests/kernel/test_time.py`:

```python
from datetime import UTC, datetime

from unlit.kernel.time import Clock


class _Fixed:
    def now(self) -> datetime:
        return datetime(2026, 11, 28, 20, 10, 15, tzinfo=UTC)


class _Silent:
    def later(self) -> datetime:
        return datetime(2026, 11, 28, tzinfo=UTC)


def test_an_object_that_tells_the_time_is_a_clock():
    assert isinstance(_Fixed(), Clock)


def test_an_object_without_now_is_not_a_clock():
    assert not isinstance(_Silent(), Clock)
```

`tests/kernel/test_identifiers.py`:

```python
from uuid import UUID

from unlit.kernel.identifiers import IdSource


class _One:
    def new(self) -> UUID:
        return UUID("3f2b8c1e-5d4a-4e6f-9a7b-0c1d2e3f4a5b")


class _None:
    def old(self) -> UUID:
        return UUID("3f2b8c1e-5d4a-4e6f-9a7b-0c1d2e3f4a5b")


def test_an_object_that_makes_ids_is_an_id_source():
    assert isinstance(_One(), IdSource)


def test_an_object_without_new_is_not_an_id_source():
    assert not isinstance(_None(), IdSource)
```

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest tests/kernel -q`
Expected: 2 errors during collection, `ModuleNotFoundError: No module named 'unlit.kernel.time'` (and `'unlit.kernel.identifiers'`).

- [ ] **Step 3: Write the ports and their implementations**

`unlit/kernel/time.py`:

```python
from datetime import datetime
from typing import Protocol, runtime_checkable


@runtime_checkable
class Clock(Protocol):
    def now(self) -> datetime:
        """The current time, an aware datetime in UTC."""
        ...
```

`unlit/kernel/identifiers.py`:

```python
from typing import Protocol, runtime_checkable
from uuid import UUID


@runtime_checkable
class IdSource(Protocol):
    def new(self) -> UUID:
        """A fresh uuid4, a different one on every call."""
        ...
```

`unlit/platform/clock.py`:

```python
from datetime import UTC, datetime


class SystemClock:
    def now(self) -> datetime:
        return datetime.now(UTC)
```

`unlit/platform/ids.py`:

```python
from uuid import UUID, uuid4


class RandomIds:
    def new(self) -> UUID:
        return uuid4()
```

- [ ] **Step 4: Run the tests to see them pass**

Run: `timeout 300 uv run pytest tests/kernel -q`
Expected: `4 passed`.

- [ ] **Step 5: Run the gates**

Run: `timeout 300 uv run pytest -q && uv run ruff check && timeout 120 uv run xarch check --strict`
Expected: all tests pass, `All checks passed!`, `OK: no violations`. (`SystemClock` and `RandomIds` are not used until Task 3; `platform/` has no test tier, so `--strict` does not list them.)

- [ ] **Step 6: Commit**

```bash
git add unlit/kernel/time.py unlit/kernel/identifiers.py unlit/platform/clock.py unlit/platform/ids.py tests/kernel
git commit -m "feat: Clock and IdSource kernel ports with system implementations"
```

---

## Task 2: The store and the `projects` module

**Files:**
- Create: `unlit/platform/sql/__init__.py` (empty), `unlit/platform/sql/tables/__init__.py` (empty), `unlit/platform/sql/client.py`, `unlit/platform/sql/tables/projects.py`, `unlit/bootstrap/migrations/v0001_brd_schema.py`
- Modify: `unlit/bootstrap/migrations/__init__.py` (empty today)
- Create (module): `unlit/modules/projects/__init__.py`, `domain/__init__.py`, `domain/published.py`, `application/__init__.py`, `application/logic/__init__.py`, `application/ports/__init__.py`, `application/ports/project_repo.py`, `application/services/__init__.py`, `application/services/project_service.py`, `application/controller.py`, `adapters/__init__.py`, `adapters/db_project_repo.py`, `contract/__init__.py`, `contract/commands.py`, `contract/results.py` (every `__init__.py` empty except `contract/__init__.py`)
- Create (fakes): `tests/fakes/fake_project_repo.py`, `tests/fakes/fake_clock.py`, `tests/fakes/fake_id_source.py`
- Test: `tests/modules/projects/__init__.py`, `tests/modules/projects/builders.py`, `tests/modules/projects/domain/__init__.py`, `tests/modules/projects/domain/test_published.py`, `tests/modules/projects/adapters/__init__.py`, `tests/modules/projects/adapters/test_db_project_repo.py`, `tests/modules/projects/application/__init__.py`, `tests/modules/projects/application/helpers.py`, `tests/modules/projects/application/test_init_project.py`, `tests/modules/projects/application/test_list_projects.py` (`__init__.py` files empty)

**Interfaces:**
- Consumes (Task 1): `Clock.now() -> datetime`, `IdSource.new() -> UUID`.
- Produces:
  - `unlit.platform.sql.client.Migration(version: int, statements: tuple[str, ...])` (frozen dataclass).
  - `unlit.platform.sql.client.SqliteClient(path: Path, migrations: Sequence[Migration])`; `connect()` is a context manager yielding a `sqlite3.Connection` (rows are `sqlite3.Row`).
  - `unlit.platform.sql.tables.projects.PROJECTS: tuple[str, ...]`.
  - `unlit.bootstrap.migrations.MIGRATIONS: tuple[Migration, ...]`.
  - `unlit.modules.projects.domain.published.Project(id: str, name: str, root_path: str, created_at: str)` (frozen).
  - `unlit.modules.projects.application.ports.project_repo.ProjectRepo` with `register(project: Project) -> Project`, `all() -> list[Project]`.
  - `unlit.modules.projects.adapters.db_project_repo.DbProjectRepo(client: SqliteClient)`.
  - `unlit.modules.projects.application.services.project_service.ProjectService(repo: ProjectRepo, clock: Clock, ids: IdSource)` with `init(root: Path, name: str | None) -> Project` and `projects() -> tuple[Project, ...]`.
  - `unlit.modules.projects.application.controller.ProjectsController(service: ProjectService)` with `init(cmd: InitProject) -> InitProjectResult` and `list_projects(cmd: ListProjects) -> ListProjectsResult`.
  - `unlit.modules.projects.contract`: `InitProject(root: Path, name: str | None)`, `ListProjects()`, `Registered(project: Project)`, `InitProjectResult = Registered`, `Listed(projects: tuple[Project, ...])`, `ListProjectsResult = Listed`, `Project`.

The keep-id rule sits behind the port, in one atomic upsert (`INSERT ... ON CONFLICT(root_path) DO UPDATE SET name = excluded.name`), so two concurrent `init`s of one root cannot fail on the unique `root_path`. The fake mirrors it.

xarch notes: a module folder must have `application/controller.py` and `application/logic/` from its first commit, every fake must be named by a test (here `helpers.py`), and the read port `ProjectRepo` needs `FakeProjectRepo`: that is why this whole module is one task.

- [ ] **Step 1: Create the packages**

```bash
mkdir -p unlit/platform/sql/tables \
  unlit/modules/projects/domain unlit/modules/projects/adapters unlit/modules/projects/contract \
  unlit/modules/projects/application/logic unlit/modules/projects/application/ports unlit/modules/projects/application/services \
  tests/modules/projects/domain tests/modules/projects/adapters tests/modules/projects/application
touch unlit/platform/sql/__init__.py unlit/platform/sql/tables/__init__.py \
  unlit/modules/projects/__init__.py unlit/modules/projects/domain/__init__.py unlit/modules/projects/adapters/__init__.py \
  unlit/modules/projects/application/__init__.py unlit/modules/projects/application/logic/__init__.py \
  unlit/modules/projects/application/ports/__init__.py unlit/modules/projects/application/services/__init__.py \
  tests/modules/projects/__init__.py tests/modules/projects/domain/__init__.py \
  tests/modules/projects/adapters/__init__.py tests/modules/projects/application/__init__.py
```

- [ ] **Step 2: Write the failing adapter and domain tests (unit tier)**

These run against a real SQLite file in `tmp_path` (the spec's "Flagged for the maintainer": the design asks for adapter tests on real files, as `profile`'s do), and reach `platform/sql/client.py` directly for the client's own behaviour. They import only the module's `adapters/` and `domain/`, `platform/`, the stdlib and pytest; never `bootstrap/`, never fakes.

`tests/modules/projects/domain/test_published.py`:

```python
from dataclasses import asdict

from unlit.modules.projects.domain.published import Project


def test_a_project_shows_its_fields_in_this_order():
    project = Project(id="i", name="n", root_path="/r", created_at="t")
    assert list(asdict(project).items()) == [("id", "i"), ("name", "n"), ("root_path", "/r"), ("created_at", "t")]
```

`tests/modules/projects/adapters/test_db_project_repo.py`:

```python
import sqlite3
import threading
from pathlib import Path

import pytest

from unlit.modules.projects.adapters.db_project_repo import DbProjectRepo
from unlit.modules.projects.domain.published import Project
from unlit.platform.sql.client import Migration, SqliteClient
from unlit.platform.sql.tables.projects import PROJECTS

FIRST = Project(id="9d8c7b6a-5f4e-4d3c-8b2a-1f0e9d8c7b6a", name="myrepo", root_path="/r/myrepo",
                created_at="2026-01-02T03:04:05.000006+00:00")
SECOND = Project(id="5b6c7d8e-9f0a-4b1c-8d2e-3f4a5b6c7d8e", name="other", root_path="/r/other",
                 created_at="2026-03-04T05:06:07+00:00")


def _client(path: Path) -> SqliteClient:
    return SqliteClient(path, (Migration(1, PROJECTS),))


def _repo(path: Path) -> DbProjectRepo:
    return DbProjectRepo(_client(path))


def _plain(path: Path, sql: str) -> list[tuple]:
    connection = sqlite3.connect(path)
    try:
        return connection.execute(sql).fetchall()
    finally:
        connection.close()


def test_a_new_project_is_stored_and_answered_as_stored(tmp_path: Path):
    repo = _repo(tmp_path / "unlit.db")
    assert (repo.register(FIRST), repo.all()) == (FIRST, [FIRST])


def test_a_second_register_of_a_root_keeps_its_id_and_created_at_and_takes_the_name(tmp_path: Path):
    repo = _repo(tmp_path / "unlit.db")
    repo.register(FIRST)
    again = Project(id="11111111-2222-4333-8444-555555555555", name="renamed", root_path=FIRST.root_path,
                    created_at="2026-12-01T00:00:00+00:00")
    kept = Project(id=FIRST.id, name="renamed", root_path=FIRST.root_path, created_at=FIRST.created_at)
    assert (repo.register(again), repo.all()) == (kept, [kept])


def test_all_answers_every_project_oldest_first(tmp_path: Path):
    repo = _repo(tmp_path / "unlit.db")
    repo.register(SECOND)
    repo.register(FIRST)
    assert repo.all() == [FIRST, SECOND]


def test_all_on_an_empty_store_is_empty(tmp_path: Path):
    assert _repo(tmp_path / "unlit.db").all() == []


def test_a_registration_is_seen_by_another_client_of_the_file(tmp_path: Path):
    _repo(tmp_path / "unlit.db").register(FIRST)
    assert _repo(tmp_path / "unlit.db").all() == [FIRST]


def test_the_folders_of_the_file_are_created_when_missing(tmp_path: Path):
    path = tmp_path / "a" / "b" / "unlit.db"
    _repo(path).all()
    assert path.is_file()


def test_building_a_client_touches_nothing(tmp_path: Path):
    _client(tmp_path / "data" / "unlit.db")
    assert not (tmp_path / "data").exists()


def test_a_connection_is_in_wal_mode_with_foreign_keys_on(tmp_path: Path):
    with _client(tmp_path / "unlit.db").connect() as connection:
        modes = (connection.execute("PRAGMA journal_mode").fetchone()[0], connection.execute("PRAGMA foreign_keys").fetchone()[0])
    assert modes == ("wal", 1)


def test_the_store_is_at_the_newest_version_after_the_first_open(tmp_path: Path):
    _repo(tmp_path / "unlit.db").all()
    assert _plain(tmp_path / "unlit.db", "PRAGMA user_version") == [(1,)]


def test_concurrent_first_opens_of_a_new_file_all_succeed(tmp_path: Path):
    for attempt in range(20):
        path = tmp_path / f"new{attempt}" / "unlit.db"
        barrier = threading.Barrier(4, timeout=20)
        errors: list[BaseException] = []

        def open_it(path: Path = path, barrier: threading.Barrier = barrier, errors: list[BaseException] = errors) -> None:
            try:
                barrier.wait()
                _repo(path).all()
            except BaseException as error:
                errors.append(error)

        threads = [threading.Thread(target=open_it) for _ in range(4)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        assert (attempt, errors, _plain(path, "PRAGMA user_version")) == (attempt, [], [(1,)])


def test_a_migration_another_client_applied_is_not_applied_again(tmp_path: Path):
    _repo(tmp_path / "unlit.db").all()
    assert (_repo(tmp_path / "unlit.db").all(), _plain(tmp_path / "unlit.db", "PRAGMA user_version")) == ([], [(1,)])


def test_a_failing_migration_leaves_nothing_behind(tmp_path: Path):
    path = tmp_path / "unlit.db"
    with pytest.raises(sqlite3.OperationalError):
        with SqliteClient(path, (Migration(1, (*PROJECTS, "NOT SQL")),)).connect():
            pass
    assert (_plain(path, "PRAGMA user_version"), _plain(path, "SELECT name FROM sqlite_master")) == ([(0,)], [])
```

- [ ] **Step 3: Write the builders, the fakes, the helper and the failing use-case tests (integration tier)**

`tests/modules/projects/builders.py`:

```python
from datetime import UTC, datetime
from uuid import UUID

from unlit.modules.projects.domain.published import Project

NOW = datetime(2026, 11, 28, 20, 10, 15, 123456, tzinfo=UTC)
AN_ID = UUID("3f2b8c1e-5d4a-4e6f-9a7b-0c1d2e3f4a5b")
OLD_ID = "9d8c7b6a-5f4e-4d3c-8b2a-1f0e9d8c7b6a"
OLD = "2026-01-02T03:04:05.000006+00:00"


def a_project(root: str = "/r/myrepo", name: str = "myrepo", id: str = OLD_ID, created_at: str = OLD) -> Project:
    return Project(id=id, name=name, root_path=root, created_at=created_at)


def a_new_project(root: str = "/r/myrepo", name: str = "myrepo", created_at: str = NOW.isoformat()) -> Project:
    return Project(id=str(AN_ID), name=name, root_path=root, created_at=created_at)
```

`tests/fakes/fake_project_repo.py`:

```python
from collections.abc import Iterable
from dataclasses import replace

from unlit.modules.projects.domain.published import Project


class FakeProjectRepo:
    def __init__(self, projects: Iterable[Project] = ()) -> None:
        self._by_root = {project.root_path: project for project in projects}

    def register(self, project: Project) -> Project:
        known = self._by_root.get(project.root_path)
        stored = project if known is None else replace(known, name=project.name)
        self._by_root[project.root_path] = stored
        return stored

    def all(self) -> list[Project]:
        return sorted(self._by_root.values(), key=lambda project: project.created_at)
```

`tests/fakes/fake_clock.py`:

```python
from datetime import datetime


class FakeClock:
    def __init__(self, now: datetime) -> None:
        self._now = now

    def now(self) -> datetime:
        return self._now
```

`tests/fakes/fake_id_source.py`:

```python
from uuid import UUID


class FakeIdSource:
    def __init__(self, *ids: UUID) -> None:
        self._ids = iter(ids)

    def new(self) -> UUID:
        return next(self._ids)
```

`tests/modules/projects/application/helpers.py`:

```python
from collections.abc import Iterable
from datetime import datetime
from uuid import UUID

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_id_source import FakeIdSource
from tests.fakes.fake_project_repo import FakeProjectRepo
from tests.modules.projects.builders import AN_ID, NOW
from unlit.modules.projects.application.controller import ProjectsController
from unlit.modules.projects.application.services.project_service import ProjectService
from unlit.modules.projects.domain.published import Project


def controller(projects: Iterable[Project] = (), now: datetime = NOW, ids: tuple[UUID, ...] = (AN_ID,)) -> ProjectsController:
    return ProjectsController(ProjectService(FakeProjectRepo(projects), FakeClock(now), FakeIdSource(*ids)))
```

`tests/modules/projects/application/test_init_project.py` (one row per path; every row's `then` is `Registered`, the only variant; `given` holds the keyword arguments of `controller(...)`, as `docs/project/testing.md` 5.2 asks when a row needs more than one port's state; the last two rows are Review Focus 1 and 2):

```python
"""Use case: register a folder as a project."""
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.modules.projects.application.helpers import controller
from tests.modules.projects.builders import a_new_project, a_project
from unlit.modules.projects.contract import InitProject, Registered

ROOT = Path("/r/myrepo")
ON_THE_SECOND = datetime(2026, 11, 28, 20, 10, 15, tzinfo=UTC)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, InitProject(ROOT, None), Registered(a_new_project("/r/myrepo", "myrepo")),
                 id="a new root is registered under its folder name with a new id and the clock's time"),
    pytest.param({}, InitProject(ROOT, "custom-name"), Registered(a_new_project("/r/myrepo", "custom-name")),
                 id="a name overrides the folder name (brd test_cli.py:93)"),
    pytest.param({}, InitProject(ROOT, ""), Registered(a_new_project("/r/myrepo", "myrepo")),
                 id="an empty name falls back to the folder name"),
    pytest.param({"projects": (a_project("/r/myrepo", "first-name"),)}, InitProject(ROOT, "second-name"),
                 Registered(a_project("/r/myrepo", "second-name")),
                 id="a registered root keeps its id and created_at and takes the new name (brd test_master.py:107,246)"),
    pytest.param({"projects": (a_project("/r/myrepo", "custom"),)}, InitProject(ROOT, None),
                 Registered(a_project("/r/myrepo", "myrepo")),
                 id="a registered root rerun without a name takes its folder name back"),
    pytest.param({"projects": (a_project("/r", "r"),)}, InitProject(Path("/r/sub"), None),
                 Registered(a_new_project("/r/sub", "sub")),
                 id="a root inside a registered root is a project of its own (brd test_master.py:501)"),
    pytest.param({"projects": (a_project("/r/repo1", "repo1"),)}, InitProject(Path("/r/repo2"), None),
                 Registered(a_new_project("/r/repo2", "repo2")),
                 id="a second root gets its own id (brd test_master.py:263)"),
    pytest.param({}, InitProject(Path("/"), None), Registered(a_new_project("/", "")),
                 id="the filesystem root is registered with an empty name"),
    pytest.param({"now": ON_THE_SECOND}, InitProject(ROOT, None),
                 Registered(a_new_project("/r/myrepo", "myrepo", "2026-11-28T20:10:15+00:00")),
                 id="a time on the whole second is written without a fraction"),
])
def test_init_project(given, when, then):
    assert controller(**given).init(when) == then
```

`tests/modules/projects/application/test_list_projects.py`:

```python
"""Use case: list the registered projects."""
import pytest

from tests.modules.projects.application.helpers import controller
from tests.modules.projects.builders import a_project
from unlit.modules.projects.contract import Listed, ListProjects

EARLIER = a_project("/r/a", "a")
LATER = a_project("/r/b", "b", id="5b6c7d8e-9f0a-4b1c-8d2e-3f4a5b6c7d8e", created_at="2026-03-04T05:06:07+00:00")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, ListProjects(), Listed(()), id="nothing registered lists nothing"),
    pytest.param({"projects": (LATER, EARLIER)}, ListProjects(), Listed((EARLIER, LATER)),
                 id="projects are listed oldest first (brd test_master.py:120)"),
])
def test_list_projects(given, when, then):
    assert controller(**given).list_projects(when) == then
```

- [ ] **Step 4: Run them to see them fail**

Run: `timeout 300 uv run pytest tests/modules/projects -q`
Expected: errors during collection, `ModuleNotFoundError: No module named 'unlit.modules.projects.domain.published'` (and the adapter, platform and contract modules).

- [ ] **Step 5: Write the platform client and the projects table**

`unlit/platform/sql/tables/projects.py`:

```python
PROJECTS = (
    """CREATE TABLE projects (
    id TEXT PRIMARY KEY NOT NULL,
    name TEXT NOT NULL,
    root_path TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL
)""",
)
```

`unlit/platform/sql/client.py` (the order in `_migrate` is `brd:src/brd/master.py:44-73`: commit, foreign keys off outside any transaction, `BEGIN IMMEDIATE`, re-read the version, apply, set `user_version`, commit; roll back on any error; foreign keys back on in every case. `_use_wal` is `brd:src/brd/db.py:15-27`):

```python
import sqlite3
import time
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

_BUSY_TIMEOUT = 10.0
_WAL_RETRY = 0.01


@dataclass(frozen=True)
class Migration:
    """One step of the schema: its statements, run in order, bring the store to `version`."""

    version: int
    statements: tuple[str, ...]


class SqliteClient:
    """Connections to one SQLite file, each brought up to the newest migration before it is handed out."""

    def __init__(self, path: Path, migrations: Sequence[Migration]) -> None:
        self._path = path
        self._migrations = tuple(migrations)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        """A fresh connection: WAL, foreign keys on, rows read by column name, the pending migrations applied.

        The folder of the file and the file itself are created when missing. The connection is closed on exit,
        whatever happened.
        """
        connection = self._open()
        try:
            yield connection
        finally:
            connection.close()

    def _open(self) -> sqlite3.Connection:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self._path, timeout=_BUSY_TIMEOUT)
        try:
            connection.row_factory = sqlite3.Row
            _use_wal(connection)
            connection.execute("PRAGMA foreign_keys=ON")
            self._migrate(connection)
        except BaseException:
            connection.close()
            raise
        return connection

    def _migrate(self, connection: sqlite3.Connection) -> None:
        newest = max((migration.version for migration in self._migrations), default=0)
        if _version(connection) >= newest:
            return
        connection.commit()
        connection.execute("PRAGMA foreign_keys=OFF")
        try:
            connection.execute("BEGIN IMMEDIATE")
            try:
                self._apply(connection, newest)
            except BaseException:
                connection.rollback()
                raise
        finally:
            connection.execute("PRAGMA foreign_keys=ON")

    def _apply(self, connection: sqlite3.Connection, newest: int) -> None:
        current = _version(connection)
        if current >= newest:
            connection.rollback()
            return
        for migration in self._migrations:
            if migration.version > current:
                for statement in migration.statements:
                    connection.execute(statement)
        connection.execute(f"PRAGMA user_version = {newest}")
        connection.commit()


def _version(connection: sqlite3.Connection) -> int:
    return connection.execute("PRAGMA user_version").fetchone()[0]


def _use_wal(connection: sqlite3.Connection) -> None:
    deadline = time.monotonic() + _BUSY_TIMEOUT
    while True:
        try:
            connection.execute("PRAGMA journal_mode=WAL")
            return
        except sqlite3.OperationalError as error:
            if "locked" not in str(error) or time.monotonic() >= deadline:
                raise
            time.sleep(_WAL_RETRY)
```

- [ ] **Step 6: Write the migration**

`unlit/bootstrap/migrations/v0001_brd_schema.py` (projects only for now; Task 4 adds the other eight tables to this same version 1, which no release has shipped):

```python
from unlit.platform.sql.client import Migration
from unlit.platform.sql.tables.projects import PROJECTS

MIGRATION = Migration(1, (*PROJECTS,))
```

`unlit/bootstrap/migrations/__init__.py` (replace the empty file):

```python
from unlit.bootstrap.migrations import v0001_brd_schema

MIGRATIONS = (v0001_brd_schema.MIGRATION,)
```

- [ ] **Step 7: Write the module**

`unlit/modules/projects/domain/published.py`:

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class Project:
    """A registered folder: its fields, in this order, are the keys the commands show."""

    id: str
    name: str
    root_path: str
    created_at: str
```

`unlit/modules/projects/application/ports/project_repo.py`:

```python
from typing import Protocol

from unlit.modules.projects.domain.published import Project


class ProjectRepo(Protocol):
    def register(self, project: Project) -> Project:
        """Store `project`, or, when its `root_path` is stored already, give that one `project.name` and keep its id
        and `created_at`; answer the project as stored. One atomic step."""
        ...

    def all(self) -> list[Project]:
        """Every stored project, ordered by `created_at`."""
        ...
```

`unlit/modules/projects/adapters/db_project_repo.py`:

```python
from unlit.modules.projects.domain.published import Project
from unlit.platform.sql.client import SqliteClient

_COLUMNS = "id, name, root_path, created_at"


class DbProjectRepo:
    def __init__(self, client: SqliteClient) -> None:
        self._client = client

    def register(self, project: Project) -> Project:
        with self._client.connect() as connection:
            connection.execute(
                f"INSERT INTO projects ({_COLUMNS}) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(root_path) DO UPDATE SET name = excluded.name",
                (project.id, project.name, project.root_path, project.created_at),
            )
            connection.commit()
            row = connection.execute(f"SELECT {_COLUMNS} FROM projects WHERE root_path = ?", (project.root_path,)).fetchone()
        return _project(row)

    def all(self) -> list[Project]:
        with self._client.connect() as connection:
            rows = connection.execute(f"SELECT {_COLUMNS} FROM projects ORDER BY created_at").fetchall()
        return [_project(row) for row in rows]


def _project(row) -> Project:
    return Project(id=row["id"], name=row["name"], root_path=row["root_path"], created_at=row["created_at"])
```

`unlit/modules/projects/contract/commands.py`:

```python
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class InitProject:
    root: Path
    name: str | None


@dataclass(frozen=True)
class ListProjects:
    pass
```

`unlit/modules/projects/contract/results.py`:

```python
from dataclasses import dataclass

from unlit.modules.projects.domain.published import Project


@dataclass(frozen=True)
class Registered:
    project: Project


InitProjectResult = Registered


@dataclass(frozen=True)
class Listed:
    projects: tuple[Project, ...]


ListProjectsResult = Listed
```

`unlit/modules/projects/contract/__init__.py`:

```python
from unlit.modules.projects.contract.commands import InitProject, ListProjects
from unlit.modules.projects.contract.results import InitProjectResult, Listed, ListProjectsResult, Registered
from unlit.modules.projects.domain.published import Project

__all__ = [
    "InitProject",
    "ListProjects",
    "Registered",
    "InitProjectResult",
    "Listed",
    "ListProjectsResult",
    "Project",
]
```

`unlit/modules/projects/application/services/project_service.py`:

```python
from pathlib import Path

from unlit.kernel.identifiers import IdSource
from unlit.kernel.time import Clock
from unlit.modules.projects.application.ports.project_repo import ProjectRepo
from unlit.modules.projects.domain.published import Project


class ProjectService:
    def __init__(self, repo: ProjectRepo, clock: Clock, ids: IdSource) -> None:
        self._repo = repo
        self._clock = clock
        self._ids = ids

    def init(self, root: Path, name: str | None) -> Project:
        project = Project(
            id=str(self._ids.new()),
            name=name or root.name,
            root_path=str(root),
            created_at=self._clock.now().isoformat(),
        )
        return self._repo.register(project)

    def projects(self) -> tuple[Project, ...]:
        return tuple(self._repo.all())
```

`unlit/modules/projects/application/controller.py`:

```python
from unlit.modules.projects.application.services.project_service import ProjectService
from unlit.modules.projects.contract import InitProject, InitProjectResult, Listed, ListProjects, ListProjectsResult, Registered


class ProjectsController:
    def __init__(self, service: ProjectService) -> None:
        self._service = service

    def init(self, cmd: InitProject) -> InitProjectResult:
        return Registered(self._service.init(cmd.root, cmd.name))

    def list_projects(self, cmd: ListProjects) -> ListProjectsResult:
        return Listed(self._service.projects())
```

- [ ] **Step 8: Run the module's tests to see them pass**

Run: `timeout 300 uv run pytest tests/modules/projects -q`
Expected: `24 passed` (1 domain, 12 adapter, 9 init rows, 2 list rows).

- [ ] **Step 9: Run the gates**

Run: `timeout 300 uv run pytest -q && uv run ruff check && timeout 120 uv run xarch check --strict`
Expected: all pass, `All checks passed!`, `OK: no violations`. If `xarch` reports `missing application/logic/`, the empty `unlit/modules/projects/application/logic/__init__.py` from Step 1 is missing.

- [ ] **Step 10: Commit**

```bash
git add unlit/platform/sql unlit/bootstrap/migrations unlit/modules/projects \
  tests/fakes/fake_project_repo.py tests/fakes/fake_clock.py tests/fakes/fake_id_source.py tests/modules/projects
git commit -m "feat: SQLite store with migrations and the projects module (register, list)"
```

---

## Task 3: The `init` and `projects` commands, wired

**Files:**
- Modify: `unlit/cli/terminal.py` (append `render`), `unlit/cli/dependencies.py` (add `projects_controller`), `unlit/bootstrap/app.py` (wire), `tests/cli/conftest.py` (register the commands, `projects` on `_Obj`), `tests/cli/test_terminal.py` (import `render`, three tests appended)
- Create: `unlit/cli/commands/projects.py`
- Test: `tests/cli/commands/test_projects.py`, `tests/acceptance/test_projects.py`

**Interfaces:**
- Consumes (Task 2): `ProjectsController.init(InitProject) -> Registered`, `ProjectsController.list_projects(ListProjects) -> Listed`, `ProjectService`, `DbProjectRepo`, `SqliteClient`, `MIGRATIONS`, `Project`; (Task 1) `SystemClock`, `RandomIds`.
- Produces: `unlit.cli.terminal.render(data: object, *, pretty: bool) -> None`; `unlit.cli.dependencies.projects_controller(ctx) -> ProjectsController`; `unlit.cli.commands.projects.register(cli: typer.Typer) -> None` adding top-level `init` and `projects`; `App.projects: ProjectsController`. The acceptance helpers `repo`, `_store`, `_query`, `_data` in `tests/acceptance/test_projects.py` are reused by Task 4.

`--pretty`/`--human` is one boolean option with two names (`typer.Option(False, "--pretty", "--human", help="Human-readable output.")`, `brd:src/brd/cli/_app.py:59-60`); typer 0.29 prints it in help as `--pretty,--human`. Pretty text is Python's `str()` of the data, and an empty list is an empty line (`brd:src/brd/output.py:32-49`). `brd`'s `"{id}  [{status}]  {title}"` branch is not built here.

- [ ] **Step 1: Write the failing rendering tests**

`tests/cli/conftest.py` (replace the whole file; existing callers pass `profile` positionally and `version` by keyword, which still works):

```python
from functools import partial

import pytest
from typer import Typer
from typer.testing import CliRunner

from unlit.cli import root
from unlit.cli.commands import profile as profile_commands
from unlit.cli.commands import projects as projects_commands
from unlit.modules.profile.application.controller import ProfileController
from unlit.modules.projects.application.controller import ProjectsController


class _Obj:
    def __init__(self, version: str, profile: ProfileController | None, projects: ProjectsController | None) -> None:
        self.version = version
        self.profile = profile
        self.projects = projects


@pytest.fixture
def client():
    def build(profile: ProfileController | None = None, version: str = "0.0.0", projects: ProjectsController | None = None):
        cli = Typer()
        cli.callback()(root.root)
        cli.add_typer(profile_commands.app, name="profile")
        projects_commands.register(cli)
        return partial(CliRunner().invoke, cli, obj=_Obj(version, profile, projects))
    return build
```

`tests/cli/test_terminal.py`: change the import line `from unlit.cli.terminal import fail, show` to

```python
from unlit.cli.terminal import fail, render, show
```

and append:

```python
def test_render_prints_the_envelope_as_one_line_of_default_json(capsys):
    render({"name": "café d'été"}, pretty=False)
    assert capsys.readouterr().out == '{"ok": true, "data": {"name": "caf\\u00e9 d\'\\u00e9t\\u00e9"}}\n'


def test_render_pretty_prints_the_python_text_of_the_data(capsys):
    render([{"id": "i", "name": "n"}], pretty=True)
    assert capsys.readouterr().out == "[{'id': 'i', 'name': 'n'}]\n"


def test_render_pretty_prints_an_empty_list_as_an_empty_line(capsys):
    render([], pretty=True)
    assert capsys.readouterr().out == "\n"
```

`tests/cli/commands/test_projects.py` (the help is read with the ANSI codes removed, because under GitHub Actions typer colours its help and the codes split option names; the two option names are asserted separately):

```python
import json
import re
from dataclasses import asdict
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.projects.contract import Listed, Project, Registered

P1 = Project(id="9d8c7b6a-5f4e-4d3c-8b2a-1f0e9d8c7b6a", name="myrepo", root_path="/r/myrepo",
             created_at="2026-01-02T03:04:05.000006+00:00")
P2 = Project(id="5b6c7d8e-9f0a-4b1c-8d2e-3f4a5b6c7d8e", name="other", root_path="/r/other",
             created_at="2026-03-04T05:06:07+00:00")
ACCENTED = Project(id="11111111-2222-4333-8444-555555555555", name="café d'été", root_path="/r/café",
                   created_at="2026-03-04T05:06:07+00:00")


def _json(data: object) -> str:
    return json.dumps({"ok": True, "data": data}) + "\n"


def _plain(output: str) -> str:
    return re.sub(r"\x1b\[[0-9;]*m", "", output)


@pytest.mark.parametrize("result, args, shown", [
    pytest.param(Registered(P1), ["init"], _json(asdict(P1)), id="a registration is one line of JSON, keys in order"),
    pytest.param(Registered(P1), ["init", "--pretty"], f"{asdict(P1)}\n", id="pretty shows the Python text of the project"),
    pytest.param(Registered(P1), ["init", "--human"], f"{asdict(P1)}\n", id="human is pretty"),
    pytest.param(Registered(ACCENTED), ["init"], _json(asdict(ACCENTED)), id="a non-ASCII name is escaped in JSON"),
    pytest.param(Registered(ACCENTED), ["init", "--pretty"], f"{asdict(ACCENTED)}\n",
                 id="a non-ASCII name with a quote is shown by repr rules when pretty"),
])
def test_init(client, result, args, shown):
    assert client(projects=Mock(init=lambda cmd: result))(args).output == shown


@pytest.mark.parametrize("result, args, shown", [
    pytest.param(Listed((P1, P2)), ["projects"], _json([asdict(P1), asdict(P2)]), id="projects are a JSON list in order"),
    pytest.param(Listed(()), ["projects"], '{"ok": true, "data": []}\n', id="no projects is an empty JSON list"),
    pytest.param(Listed((P1, P2)), ["projects", "--pretty"], f"{[asdict(P1), asdict(P2)]}\n",
                 id="pretty shows the Python text of the list"),
    pytest.param(Listed(()), ["projects", "--human"], "\n", id="pretty shows no projects as an empty line"),
])
def test_projects(client, result, args, shown):
    assert client(projects=Mock(list_projects=lambda cmd: result))(args).output == shown


@pytest.mark.parametrize("args, name", [
    pytest.param(["init"], None, id="without a name the controller gets none"),
    pytest.param(["init", "--name", "custom-name"], "custom-name", id="a name is passed on"),
    pytest.param(["init", "--name", ""], "", id="an empty name is passed on as given"),
])
def test_init_asks_for_the_working_directory_and_the_name(client, tmp_path: Path, monkeypatch, args, name):
    monkeypatch.chdir(tmp_path)
    answer = Mock(init=lambda cmd: Registered(Project("i", repr(cmd.name), str(cmd.root), "t")))
    shown = client(projects=answer)(args).output
    assert shown == _json({"id": "i", "name": repr(name), "root_path": str(tmp_path), "created_at": "t"})


@pytest.mark.parametrize("args, text", [
    pytest.param(["init", "--help"], "Register the current directory as an unlit project.", id="init says what it does"),
    pytest.param(["projects", "--help"], "List all registered projects.", id="projects says what it does"),
])
def test_help(client, args, text):
    shown = _plain(client()(args).output)
    assert (text in shown, "--pretty" in shown, "--human" in shown, "Human-readable output." in shown) == (True, True, True, True)
```

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest tests/cli -q`
Expected: pytest stops while loading `tests/cli/conftest.py`, with `ImportError: cannot import name 'projects' from 'unlit.cli.commands'`.

- [ ] **Step 3: Write the renderer, the dependency and the commands**

Append to `unlit/cli/terminal.py` (leave `_print`, `show`, `fail` as they are):

```python
def render(data: object, *, pretty: bool) -> None:
    """Show `data` as a board command does: the envelope as one line of JSON, or with `pretty` the data's Python text,
    an empty list being an empty line."""
    if not pretty:
        typer.echo(json.dumps({"ok": True, "data": data}))
    elif data == []:
        typer.echo("")
    else:
        typer.echo(str(data))
```

`unlit/cli/dependencies.py` (replace the whole file):

```python
import typer

from unlit.modules.profile.application.controller import ProfileController
from unlit.modules.projects.application.controller import ProjectsController


def profile_controller(ctx: typer.Context) -> ProfileController:
    return ctx.obj.profile


def projects_controller(ctx: typer.Context) -> ProjectsController:
    return ctx.obj.projects
```

`unlit/cli/commands/projects.py`:

```python
from dataclasses import asdict
from pathlib import Path

import typer

from unlit.cli.dependencies import projects_controller
from unlit.cli.terminal import render
from unlit.modules.projects.contract import InitProject, Listed, ListProjects, Registered

_Pretty = typer.Option(False, "--pretty", "--human", help="Human-readable output.")
_Name = typer.Option(None, "--name", help="Override the default project name.")


def init(ctx: typer.Context, name: str | None = _Name, pretty: bool = _Pretty) -> None:
    """Register the current directory as an unlit project."""
    match projects_controller(ctx).init(InitProject(Path.cwd(), name)):
        case Registered(project):
            render(asdict(project), pretty=pretty)


def projects(ctx: typer.Context, pretty: bool = _Pretty) -> None:
    """List all registered projects."""
    match projects_controller(ctx).list_projects(ListProjects()):
        case Listed(found):
            render([asdict(project) for project in found], pretty=pretty)


def register(cli: typer.Typer) -> None:
    """Add `init` and `projects` to `cli` as top-level commands."""
    cli.command()(init)
    cli.command()(projects)
```

- [ ] **Step 4: Run the rendering tests to see them pass**

Run: `timeout 300 uv run pytest tests/cli -q`
Expected: `37 passed` (the 20 existing ones and 17 new: 3 terminal, 5 init, 4 projects, 3 arguments, 2 help).

- [ ] **Step 5: Write the failing acceptance tests**

`tests/acceptance/test_projects.py` (it drives the app built by `bootstrap/` on a temporary store; it imports only `unlit.bootstrap...`, the stdlib, typer's runner and pytest; its own `sqlite3` connection turns foreign keys on itself; the last three tests are Review Focus 3, 4 and 5):

```python
import json
import sqlite3
from datetime import datetime
from pathlib import Path
from uuid import UUID

import pytest
from typer.testing import CliRunner

from unlit.bootstrap.app import build_app
from unlit.bootstrap.settings import Settings

KEYS = ["id", "name", "root_path", "created_at"]


@pytest.fixture
def repo(tmp_path: Path, monkeypatch) -> Path:
    folder = tmp_path / "myrepo"
    folder.mkdir()
    monkeypatch.chdir(folder)
    return folder


def _store(settings: Settings) -> Path:
    return settings.data_dir / "unlit.db"


def _query(settings: Settings, sql: str) -> list[tuple]:
    connection = sqlite3.connect(_store(settings))
    try:
        connection.execute("PRAGMA foreign_keys=ON")
        return connection.execute(sql).fetchall()
    finally:
        connection.close()


def _data(result) -> object:
    assert (result.exit_code, result.stderr) == (0, "")
    document = json.loads(result.stdout)
    assert (list(document), document["ok"], result.stdout.count("\n")) == (["ok", "data"], True, 1)
    return document["data"]


def test_init_registers_the_working_directory_under_its_name(client, settings, repo: Path):
    project = _data(client(["init"]))
    assert (list(project), project["name"], project["root_path"]) == (KEYS, "myrepo", str(repo))
    assert (str(UUID(project["id"], version=4)), datetime.fromisoformat(project["created_at"]).tzinfo is not None) == (project["id"], True)
    assert (list(repo.iterdir()), _query(settings, "SELECT name, root_path FROM projects")) == ([], [("myrepo", str(repo))])


def test_init_leaves_the_files_of_the_folder_as_they_are(client, repo: Path):
    (repo / ".gitignore").write_bytes(b"node_modules/\n")
    (repo / ".brd").write_bytes(b"legacy marker\n")
    _data(client(["init"]))
    assert sorted((path.name, path.read_bytes()) for path in repo.iterdir()) == [
        (".brd", b"legacy marker\n"), (".gitignore", b"node_modules/\n"),
    ]


def test_init_with_a_name_registers_that_name(client, repo: Path):
    assert _data(client(["init", "--name", "custom-name"]))["name"] == "custom-name"


def test_init_again_keeps_the_id_and_created_at_and_takes_the_name(client, repo: Path):
    first = _data(client(["init"]))
    second = _data(client(["init", "--name", "renamed"]))
    assert second == {**first, "name": "renamed"}
    assert _data(client(["projects"])) == [second]
    assert list(_data(client(["projects"]))[0]) == KEYS


@pytest.mark.parametrize("flag", ["--pretty", "--human"])
def test_init_pretty_is_text_holding_the_name(client, repo: Path, flag):
    result = client(["init", flag])
    assert (result.exit_code, result.stdout.startswith("{'id': '"), "myrepo" in result.stdout) == (0, True, True)


def test_projects_lists_what_init_registered(client, repo: Path):
    project = _data(client(["init"]))
    assert _data(client(["projects"])) == [project]


def test_projects_on_a_fresh_store_is_empty_and_creates_the_store(client, settings, repo: Path):
    assert (_data(client(["projects"])), _store(settings).is_file()) == ([], True)


@pytest.mark.parametrize("flag", ["--pretty", "--human"])
def test_projects_pretty_is_text_holding_the_name_and_the_id(client, repo: Path, flag):
    project = _data(client(["init"]))
    result = client(["projects", flag])
    assert (result.exit_code, result.stdout.startswith("[{'id': '"), "myrepo" in result.stdout, project["id"] in result.stdout) == (
        0, True, True, True)


def test_a_folder_inside_a_project_is_a_project_of_its_own(client, repo: Path, monkeypatch):
    outer = _data(client(["init"]))
    inner_folder = repo / "sub"
    inner_folder.mkdir()
    monkeypatch.chdir(inner_folder)
    inner = _data(client(["init"]))
    assert (inner["name"], inner["root_path"], inner["id"] != outer["id"]) == ("sub", str(inner_folder), True)
    assert sorted(project["root_path"] for project in _data(client(["projects"]))) == sorted([str(repo), str(inner_folder)])


def test_a_name_with_accents_and_a_quote_comes_back_from_the_store_as_given(client, repo: Path):
    result = client(["init", "--name", "café d'été"])
    assert "\\u00e9" in result.stdout
    assert [project["name"] for project in _data(client(["projects"]))] == ["café d'été"]


def test_after_the_first_command_the_store_is_at_version_1_in_wal_mode(client, settings, repo: Path):
    _data(client(["init"]))
    assert (_query(settings, "PRAGMA user_version"), _query(settings, "PRAGMA journal_mode")) == ([(1,)], [("wal",)])


@pytest.mark.parametrize("args", [
    pytest.param(["profile", "explain", "run.isolation"], id="a profile command creates no store"),
    pytest.param(["--version"], id="the version flag creates no store"),
    pytest.param(["--help"], id="the help creates no store"),
])
def test_commands_without_the_store_leave_the_data_folder_absent(client, settings, repo: Path, args):
    assert (client(args).exit_code, settings.data_dir.exists()) == (0, False)


def test_a_data_folder_that_cannot_be_made_fails_with_the_error_and_prints_nothing(tmp_path: Path, repo: Path):
    blocker = tmp_path / "a-file"
    blocker.write_text("not a folder", encoding="utf-8")
    app = build_app(Settings.from_env({"XDG_DATA_HOME": str(blocker)}))
    result = CliRunner().invoke(app.cli, ["init"], obj=app)
    assert (result.exit_code != 0, isinstance(result.exception, OSError), result.stdout) == (True, True, "")


def test_a_working_directory_that_is_gone_fails_with_the_error(client, repo: Path):
    repo.rmdir()
    result = client(["init"])
    assert (result.exit_code != 0, isinstance(result.exception, FileNotFoundError), result.stdout) == (True, True, "")
```

- [ ] **Step 6: Run them to see them fail**

Run: `timeout 300 uv run pytest tests/acceptance/test_projects.py -q`
Expected: most tests FAIL with `No such command 'init'` / `'projects'` in the output (exit code 2); the three "leave the data folder absent" rows and the two error tests may already pass.

- [ ] **Step 7: Wire the app**

`unlit/bootstrap/app.py` (replace the whole file; `SqliteClient(...)` touches nothing when built, so `build_app` still creates nothing on disk):

```python
import importlib.metadata
from dataclasses import dataclass

from typer import Typer

from unlit.bootstrap.migrations import MIGRATIONS
from unlit.bootstrap.settings import Settings
from unlit.cli import root
from unlit.cli.commands import profile as profile_commands
from unlit.cli.commands import projects as projects_commands
from unlit.modules.profile.adapters.toml_profile_file import TomlProfileFile
from unlit.modules.profile.application.controller import ProfileController
from unlit.modules.profile.application.services.profile_service import ProfileService
from unlit.modules.projects.adapters.db_project_repo import DbProjectRepo
from unlit.modules.projects.application.controller import ProjectsController
from unlit.modules.projects.application.services.project_service import ProjectService
from unlit.platform.clock import SystemClock
from unlit.platform.files import LocalFiles
from unlit.platform.ids import RandomIds
from unlit.platform.sql.client import SqliteClient


@dataclass
class App:
    cli: Typer
    version: str
    profile: ProfileController
    projects: ProjectsController
    settings: Settings


def build_app(settings: Settings) -> App:
    profile = ProfileController(ProfileService(TomlProfileFile(LocalFiles())))
    store = SqliteClient(settings.data_dir / "unlit.db", MIGRATIONS)
    projects = ProjectsController(ProjectService(DbProjectRepo(store), SystemClock(), RandomIds()))
    cli = Typer()
    cli.callback()(root.root)
    cli.add_typer(profile_commands.app, name="profile")
    projects_commands.register(cli)
    return App(cli=cli, version=importlib.metadata.version("unlit"), profile=profile, projects=projects, settings=settings)
```

- [ ] **Step 8: Run the acceptance tests to see them pass**

Run: `timeout 300 uv run pytest tests/acceptance -q`
Expected: all pass, including the existing `test_building_the_settings_and_the_app_creates_nothing`.

- [ ] **Step 9: Run the gates**

Run: `timeout 300 uv run pytest -q && uv run ruff check && timeout 120 uv run xarch check --strict`
Expected: all pass, `All checks passed!`, `OK: no violations`.

- [ ] **Step 10: Commit**

```bash
git add unlit/cli unlit/bootstrap/app.py tests/cli tests/acceptance/test_projects.py
git commit -m "feat: unlit init and unlit projects, answering as brd does"
```

---

## Task 4: `brd`'s whole schema as version 1

**Files:**
- Create: `unlit/platform/sql/tables/entities.py`, `cards.py`, `issues.py`, `documents.py`, `comments.py`, `tags.py`, `blocked_by.py`, `refs.py`
- Modify: `unlit/bootstrap/migrations/v0001_brd_schema.py` (list every table)
- Test: `tests/acceptance/test_projects.py` (append the schema tests)

**Interfaces:**
- Consumes (Task 2): `Migration`, `PROJECTS`; (Task 3) the acceptance helpers `repo`, `_store`, `_data` and the `client`/`settings` fixtures of `tests/acceptance/conftest.py`.
- Produces: `ENTITIES`, `CARDS`, `ISSUES`, `DOCUMENTS`, `COMMENTS`, `TAGS`, `BLOCKED_BY`, `REFS` (each `tuple[str, ...]`: the table's `CREATE TABLE`, then the `CREATE INDEX` and `CREATE TRIGGER` statements on it); `MIGRATION` lists them all, in an order where every `REFERENCES` resolves.

The test holds the spec's schema text verbatim (`SCHEMA`), builds it in `:memory:` as the reference, and compares the store `init` created against it: every object's `CREATE` text with whitespace collapsed (which pins checks, `COLLATE`, defaults, trigger bodies and the absence of any extra object), and per table `PRAGMA table_info`, `foreign_key_list`, `index_list` and `index_xinfo` of each index. The constraint scenarios are `brd`'s (`brd:tests/test_db.py`), each refused statement checked to change no row.

- [ ] **Step 1: Write the failing schema tests**

Append to `tests/acceptance/test_projects.py`:

```python
SCHEMA = """
CREATE TABLE projects (
    id TEXT PRIMARY KEY NOT NULL,
    name TEXT NOT NULL,
    root_path TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL
);
CREATE TABLE entities (
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL CHECK (kind IN ('card', 'issue', 'document')),
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE
);
CREATE TABLE cards (
    id TEXT PRIMARY KEY REFERENCES entities(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    description TEXT,
    status TEXT NOT NULL CHECK (status IN ('todo', 'in_progress', 'done', 'merged', 'canceled', 'archived')),
    parent_id TEXT REFERENCES cards(id),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE issues (
    id TEXT PRIMARY KEY REFERENCES entities(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    body TEXT,
    status TEXT NOT NULL CHECK (status IN ('open', 'closed')),
    close_reason TEXT CHECK (close_reason IN ('resolved', 'wontfix', 'duplicate')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE documents (
    id TEXT PRIMARY KEY REFERENCES entities(id) ON DELETE CASCADE,
    project_id TEXT NOT NULL,
    title TEXT NOT NULL,
    source_path TEXT NOT NULL,
    stem TEXT NOT NULL COLLATE NOCASE,
    content_hash TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (project_id, source_path),
    UNIQUE (project_id, stem COLLATE NOCASE)
);
CREATE TABLE comments (
    id TEXT PRIMARY KEY,
    entity_id TEXT NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
    author TEXT NOT NULL,
    body TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE tags (
    entity_id TEXT NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
    tag TEXT NOT NULL,
    PRIMARY KEY (entity_id, tag)
);
CREATE TABLE blocked_by (
    card_id TEXT NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
    blocks_on_id TEXT NOT NULL,
    PRIMARY KEY (card_id, blocks_on_id)
);
CREATE TABLE refs (
    src_id TEXT NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
    dst_id TEXT NOT NULL,
    origin TEXT NOT NULL CHECK (origin IN ('explicit', 'link')),
    PRIMARY KEY (src_id, dst_id, origin)
);
CREATE INDEX entities_project ON entities(project_id, kind);
CREATE INDEX blocked_by_target ON blocked_by(blocks_on_id);
CREATE INDEX refs_target ON refs(dst_id);
CREATE INDEX cards_parent ON cards(parent_id, created_at);
CREATE TRIGGER documents_project_insert BEFORE INSERT ON documents
    WHEN NEW.project_id IS NOT (SELECT project_id FROM entities WHERE id = NEW.id)
    BEGIN SELECT RAISE(ABORT, 'a document must be in the same project as its entity'); END;
CREATE TRIGGER documents_project_update BEFORE UPDATE OF id, project_id ON documents
    WHEN NEW.project_id IS NOT (SELECT project_id FROM entities WHERE id = NEW.id)
    BEGIN SELECT RAISE(ABORT, 'a document must be in the same project as its entity'); END;
CREATE TRIGGER cards_parent_project_insert BEFORE INSERT ON cards
    WHEN NEW.parent_id IS NOT NULL
     AND (SELECT project_id FROM entities WHERE id = NEW.parent_id) IS NOT NULL
     AND (SELECT project_id FROM entities WHERE id = NEW.parent_id) IS NOT (SELECT project_id FROM entities WHERE id = NEW.id)
    BEGIN SELECT RAISE(ABORT, 'a card''s parent must be in the same project as the card'); END;
CREATE TRIGGER cards_parent_project_update BEFORE UPDATE OF parent_id ON cards
    WHEN NEW.parent_id IS NOT NULL
     AND (SELECT project_id FROM entities WHERE id = NEW.parent_id) IS NOT NULL
     AND (SELECT project_id FROM entities WHERE id = NEW.parent_id) IS NOT (SELECT project_id FROM entities WHERE id = NEW.id)
    BEGIN SELECT RAISE(ABORT, 'a card''s parent must be in the same project as the card'); END;
"""
TABLES = ("projects", "entities", "cards", "issues", "documents", "comments", "tags", "blocked_by", "refs")


@pytest.fixture
def store(client, settings, repo: Path):
    _data(client(["init"]))
    connection = sqlite3.connect(_store(settings))
    connection.execute("PRAGMA foreign_keys=ON")
    connection.execute("INSERT INTO projects (id, name, root_path, created_at) VALUES ('p1', 'one', '/p1', 'now')")
    connection.execute("INSERT INTO projects (id, name, root_path, created_at) VALUES ('p2', 'two', '/p2', 'now')")
    connection.commit()
    yield connection
    connection.close()


@pytest.fixture
def reference():
    connection = sqlite3.connect(":memory:")
    connection.executescript(SCHEMA)
    yield connection
    connection.close()


def _objects(connection: sqlite3.Connection) -> set[tuple[str, str, str]]:
    rows = connection.execute("SELECT type, name, sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_autoindex_%'")
    return {(kind, name, " ".join(sql.split())) for kind, name, sql in rows}


def _shape(connection: sqlite3.Connection, table: str) -> tuple[list, list, list, list]:
    indexes = sorted(row[1:] for row in connection.execute(f"PRAGMA index_list({table})"))
    return (
        connection.execute(f"PRAGMA table_info({table})").fetchall(),
        sorted(connection.execute(f"PRAGMA foreign_key_list({table})").fetchall()),
        indexes,
        [connection.execute(f"PRAGMA index_xinfo({index[0]})").fetchall() for index in indexes],
    )


def _rows(connection: sqlite3.Connection) -> dict[str, list]:
    return {table: sorted(connection.execute(f"SELECT * FROM {table}").fetchall(), key=repr) for table in TABLES}


def _ids(connection: sqlite3.Connection, sql: str) -> list[str]:
    return [row[0] for row in connection.execute(sql)]


def _entity(id: str, kind: str, project: str = "p1") -> str:
    return f"INSERT INTO entities (id, kind, project_id) VALUES ('{id}', '{kind}', '{project}')"


def _card(id: str, parent: str | None = None, status: str = "todo") -> str:
    parent_sql = f"'{parent}'" if parent else "NULL"
    return (f"INSERT INTO cards (id, title, status, parent_id, created_at, updated_at) "
            f"VALUES ('{id}', 't', '{status}', {parent_sql}, 'now', 'now')")


def _issue(id: str) -> str:
    return f"INSERT INTO issues (id, title, status, created_at, updated_at) VALUES ('{id}', 'i', 'open', 'now', 'now')"


def _document(id: str, stem: str, project: str = "p1") -> str:
    return (f"INSERT INTO documents (id, project_id, title, source_path, stem, content_hash, created_at, updated_at) "
            f"VALUES ('{id}', '{project}', 'T', 'docs/{id}.md', '{stem}', 'h', 'now', 'now')")


def _run(connection: sqlite3.Connection, *statements: str) -> None:
    for statement in statements:
        connection.execute(statement)
    connection.commit()


def test_the_store_holds_exactly_the_tables_indexes_and_triggers_of_the_schema(store, reference):
    assert _objects(store) == _objects(reference)


@pytest.mark.parametrize("table", TABLES)
def test_each_table_has_the_columns_keys_and_indexes_of_the_schema(store, reference, table):
    assert _shape(store, table) == _shape(reference, table)


@pytest.mark.parametrize("given, refused, match", [
    pytest.param((_entity("c1", "card"),), _card("c1", status="blocked"), "CHECK",
                 id="a card status outside the list is refused (brd test_db.py:261)"),
    pytest.param((), _entity("x", "epic"), "CHECK", id="an entity kind outside card, issue, document is refused"),
    pytest.param((), "INSERT INTO projects (id, name, root_path, created_at) VALUES ('p3', 'x', '/p1', 'now')", "UNIQUE",
                 id="a second project at a root is refused"),
    pytest.param((), "INSERT INTO projects (id, name, root_path, created_at) VALUES ('p1', 'x', '/p3', 'now')", "UNIQUE",
                 id="a duplicate project id is refused (brd test_db.py:285)"),
    pytest.param((), "INSERT INTO projects (id, name, root_path, created_at) VALUES (NULL, 'x', '/p3', 'now')", "NOT NULL",
                 id="a project without an id is refused (brd test_db.py:285)"),
    pytest.param((_entity("c1", "card"),), _card("c1", parent="ghost"), "FOREIGN KEY",
                 id="a card parent that does not exist fails on the foreign key (brd test_db.py:312)"),
    pytest.param((_entity("c1", "card"), _card("c1")), "INSERT INTO blocked_by (card_id, blocks_on_id) VALUES ('ghost', 'c1')",
                 "FOREIGN KEY", id="a blocked_by edge from an unknown id is refused (brd test_db.py:318)"),
    pytest.param((_entity("c1", "card"), _card("c1")),
                 "INSERT INTO refs (src_id, dst_id, origin) VALUES ('ghost', 'c1', 'explicit')", "FOREIGN KEY",
                 id="a ref from an unknown id is refused (brd test_db.py:318)"),
    pytest.param((_entity("c1", "card"), _card("c1"), _entity("c2", "card"), _card("c2"),
                  "INSERT INTO blocked_by (card_id, blocks_on_id) VALUES ('c1', 'c2')"),
                 "INSERT INTO blocked_by (card_id, blocks_on_id) VALUES ('c1', 'c2')", "UNIQUE",
                 id="a duplicate blocked_by edge is refused (brd test_db.py:334)"),
    pytest.param((), _card("c"), "FOREIGN KEY", id="a card row without its entity is refused (brd test_db.py:772)"),
    pytest.param((), _issue("i"), "FOREIGN KEY", id="an issue row without its entity is refused (brd test_db.py:772)"),
    pytest.param((), _document("d", "d"), "same project", id="a document row without its entity is refused (brd test_db.py:772)"),
    pytest.param((_entity("d1", "document"), _document("d1", "a"), _entity("d3", "document")), _document("d3", "a"), "UNIQUE",
                 id="a document stem is unique in its project (brd test_db.py:793)"),
    pytest.param((_entity("d1", "document"), _document("d1", "a"), _entity("d4", "document")), _document("d4", "A"), "UNIQUE",
                 id="a document stem is unique in its project whatever its case (brd test_db.py:793)"),
    pytest.param((_entity("d", "document"),), _document("d", "d", project="p2"), "same project",
                 id="a document in another project than its entity is refused on insert (brd test_db.py:838)"),
    pytest.param((_entity("ok", "document"), _document("ok", "fine")), "UPDATE documents SET project_id = 'p2' WHERE id = 'ok'",
                 "same project", id="a document moved to another project than its entity is refused (brd test_db.py:838)"),
    pytest.param((_entity("foreign", "card", "p2"), _card("foreign"), _entity("child", "card")), _card("child", parent="foreign"),
                 "same project", id="a card parent in another project is refused on insert (brd test_db.py:856)"),
    pytest.param((_entity("foreign", "card", "p2"), _card("foreign"), _entity("home", "card"), _card("home")),
                 "UPDATE cards SET parent_id = 'foreign' WHERE id = 'home'", "same project",
                 id="a card parent in another project is refused on update (brd test_db.py:856)"),
    pytest.param((_entity("orphan", "card"), _entity("kid", "card")), _card("kid", parent="orphan"), "FOREIGN KEY",
                 id="a parent that is not a card fails on the foreign key (brd test_db.py:856)"),
])
def test_the_store_refuses(store, given, refused, match):
    _run(store, *given)
    before = _rows(store)
    with pytest.raises(sqlite3.IntegrityError, match=match):
        store.execute(refused)
    store.rollback()
    assert _rows(store) == before


@pytest.mark.parametrize("given", [
    pytest.param((_entity("c1", "card"), _card("c1"), "INSERT INTO blocked_by (card_id, blocks_on_id) VALUES ('c1', 'ghost')",
                  "INSERT INTO refs (src_id, dst_id, origin) VALUES ('c1', 'ghost', 'explicit')"),
                 id="edge targets accept unknown ids (brd test_db.py:318)"),
    pytest.param((_entity("d1", "document"), _document("d1", "a"), _entity("d2", "document", "p2"), _document("d2", "a", "p2")),
                 id="one stem may be used once in each project (brd test_db.py:793)"),
    pytest.param((_entity("home", "card"), _card("home"), _entity("kid", "card"), _card("kid", parent="home")),
                 id="a card parent in the same project is accepted (brd test_db.py:856)"),
])
def test_the_store_accepts(store, given):
    _run(store, *given)
    assert sum(len(rows) for rows in _rows(store).values()) == len(given) + 3


def test_deleting_a_project_row_cascades_and_keeps_edges_from_other_projects(store):
    for n, project in (("1", "p1"), ("2", "p2")):
        _run(store, _entity(f"c{n}", "card", project), _card(f"c{n}"), _entity(f"i{n}", "issue", project), _issue(f"i{n}"),
             _entity(f"d{n}", "document", project), _document(f"d{n}", f"notes{n}", project),
             f"INSERT INTO comments (id, entity_id, author, body, created_at) VALUES ('k{n}', 'c{n}', 'me', 'hi', 'now')",
             f"INSERT INTO tags (entity_id, tag) VALUES ('d{n}', 'design')")
    _run(store, "INSERT INTO blocked_by (card_id, blocks_on_id) VALUES ('c2', 'c1')", "DELETE FROM projects WHERE id = 'p1'")
    assert [_ids(store, f"SELECT {column} FROM {table} ORDER BY 1") for table, column in (
        ("entities", "id"), ("cards", "id"), ("issues", "id"), ("documents", "id"), ("comments", "id"), ("tags", "entity_id"),
        ("blocked_by", "blocks_on_id"),
    )] == [["c2", "d2", "i2"], ["c2"], ["i2"], ["d2"], ["k2"], ["d2"], ["c1"]]
```

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest tests/acceptance/test_projects.py -q`
Expected: `32 failed` (the two shape tests, eight of the nine per-table rows, and the scenarios that need a table other than `projects`, with `no such table: entities` and the like); the Task 3 tests still pass.

- [ ] **Step 3: Write the eight tables**

`unlit/platform/sql/tables/entities.py`:

```python
ENTITIES = (
    """CREATE TABLE entities (
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL CHECK (kind IN ('card', 'issue', 'document')),
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE
)""",
    "CREATE INDEX entities_project ON entities(project_id, kind)",
)
```

`unlit/platform/sql/tables/cards.py`:

```python
CARDS = (
    """CREATE TABLE cards (
    id TEXT PRIMARY KEY REFERENCES entities(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    description TEXT,
    status TEXT NOT NULL CHECK (status IN ('todo', 'in_progress', 'done', 'merged', 'canceled', 'archived')),
    parent_id TEXT REFERENCES cards(id),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
)""",
    "CREATE INDEX cards_parent ON cards(parent_id, created_at)",
    """CREATE TRIGGER cards_parent_project_insert BEFORE INSERT ON cards
    WHEN NEW.parent_id IS NOT NULL
     AND (SELECT project_id FROM entities WHERE id = NEW.parent_id) IS NOT NULL
     AND (SELECT project_id FROM entities WHERE id = NEW.parent_id) IS NOT (SELECT project_id FROM entities WHERE id = NEW.id)
    BEGIN SELECT RAISE(ABORT, 'a card''s parent must be in the same project as the card'); END""",
    """CREATE TRIGGER cards_parent_project_update BEFORE UPDATE OF parent_id ON cards
    WHEN NEW.parent_id IS NOT NULL
     AND (SELECT project_id FROM entities WHERE id = NEW.parent_id) IS NOT NULL
     AND (SELECT project_id FROM entities WHERE id = NEW.parent_id) IS NOT (SELECT project_id FROM entities WHERE id = NEW.id)
    BEGIN SELECT RAISE(ABORT, 'a card''s parent must be in the same project as the card'); END""",
)
```

`unlit/platform/sql/tables/issues.py`:

```python
ISSUES = (
    """CREATE TABLE issues (
    id TEXT PRIMARY KEY REFERENCES entities(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    body TEXT,
    status TEXT NOT NULL CHECK (status IN ('open', 'closed')),
    close_reason TEXT CHECK (close_reason IN ('resolved', 'wontfix', 'duplicate')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
)""",
)
```

`unlit/platform/sql/tables/documents.py`:

```python
DOCUMENTS = (
    """CREATE TABLE documents (
    id TEXT PRIMARY KEY REFERENCES entities(id) ON DELETE CASCADE,
    project_id TEXT NOT NULL,
    title TEXT NOT NULL,
    source_path TEXT NOT NULL,
    stem TEXT NOT NULL COLLATE NOCASE,
    content_hash TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (project_id, source_path),
    UNIQUE (project_id, stem COLLATE NOCASE)
)""",
    """CREATE TRIGGER documents_project_insert BEFORE INSERT ON documents
    WHEN NEW.project_id IS NOT (SELECT project_id FROM entities WHERE id = NEW.id)
    BEGIN SELECT RAISE(ABORT, 'a document must be in the same project as its entity'); END""",
    """CREATE TRIGGER documents_project_update BEFORE UPDATE OF id, project_id ON documents
    WHEN NEW.project_id IS NOT (SELECT project_id FROM entities WHERE id = NEW.id)
    BEGIN SELECT RAISE(ABORT, 'a document must be in the same project as its entity'); END""",
)
```

`unlit/platform/sql/tables/comments.py`:

```python
COMMENTS = (
    """CREATE TABLE comments (
    id TEXT PRIMARY KEY,
    entity_id TEXT NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
    author TEXT NOT NULL,
    body TEXT NOT NULL,
    created_at TEXT NOT NULL
)""",
)
```

`unlit/platform/sql/tables/tags.py`:

```python
TAGS = (
    """CREATE TABLE tags (
    entity_id TEXT NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
    tag TEXT NOT NULL,
    PRIMARY KEY (entity_id, tag)
)""",
)
```

`unlit/platform/sql/tables/blocked_by.py`:

```python
BLOCKED_BY = (
    """CREATE TABLE blocked_by (
    card_id TEXT NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
    blocks_on_id TEXT NOT NULL,
    PRIMARY KEY (card_id, blocks_on_id)
)""",
    "CREATE INDEX blocked_by_target ON blocked_by(blocks_on_id)",
)
```

`unlit/platform/sql/tables/refs.py`:

```python
REFS = (
    """CREATE TABLE refs (
    src_id TEXT NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
    dst_id TEXT NOT NULL,
    origin TEXT NOT NULL CHECK (origin IN ('explicit', 'link')),
    PRIMARY KEY (src_id, dst_id, origin)
)""",
    "CREATE INDEX refs_target ON refs(dst_id)",
)
```

- [ ] **Step 4: List them in the migration**

`unlit/bootstrap/migrations/v0001_brd_schema.py` (replace the whole file):

```python
from unlit.platform.sql.client import Migration
from unlit.platform.sql.tables.blocked_by import BLOCKED_BY
from unlit.platform.sql.tables.cards import CARDS
from unlit.platform.sql.tables.comments import COMMENTS
from unlit.platform.sql.tables.documents import DOCUMENTS
from unlit.platform.sql.tables.entities import ENTITIES
from unlit.platform.sql.tables.issues import ISSUES
from unlit.platform.sql.tables.projects import PROJECTS
from unlit.platform.sql.tables.refs import REFS
from unlit.platform.sql.tables.tags import TAGS

MIGRATION = Migration(1, (*PROJECTS, *ENTITIES, *CARDS, *ISSUES, *DOCUMENTS, *COMMENTS, *TAGS, *BLOCKED_BY, *REFS))
```

- [ ] **Step 5: Run the schema tests to see them pass**

Run: `timeout 300 uv run pytest tests/acceptance/test_projects.py -q`
Expected: all pass.

- [ ] **Step 6: Run the gates**

Run: `timeout 300 uv run pytest -q && uv run ruff check && timeout 120 uv run xarch check --strict`
Expected: `210 passed` (the count on a clean `main` plus this plan's tests), `All checks passed!`, `OK: no violations`.

- [ ] **Step 7: Commit**

```bash
git add unlit/platform/sql/tables unlit/bootstrap/migrations/v0001_brd_schema.py tests/acceptance/test_projects.py
git commit -m "feat: brd's whole schema version 5 as the store's version 1"
```

---

## Self-review against the spec

- Outcome 1 (kernel ports, `runtime_checkable`): Task 1. Outcome 2 (`SystemClock`, `RandomIds`, tables, `Migration`, `SqliteClient` with mkdir, WAL retry, foreign keys, migrations under `BEGIN IMMEDIATE`, fresh connection per call, no `os.environ`): Tasks 1, 2, 4. Outcome 3 (migration module, `MIGRATIONS`): Tasks 2, 4. Outcome 4 (module, every layout folder, `Project` the one type re-exported, port, adapter, service, contract, controller): Task 2. Outcome 5 (top-level commands, renderer, dependency): Task 3. Outcome 6 (bootstrap wiring, nothing on disk): Task 3. Outcome 7 (three fakes, each named by `helpers.py`): Task 2. Outcome 8 (unit, integration, rendering, acceptance tests as listed): Tasks 1-4; every listed scenario has a test, named for it, with the `brd` origin in its id where it helps.
- Error paths: data folder cannot be made and working directory gone (Task 3); locked store: not tested (it would need a 10 s wait), behaviour is SQLite's busy timeout of 10 s set in `connect`; concurrent first commands (Task 2); failing migration (Task 2); `--name ""` (Tasks 2, 3); root `/` (Task 2); equal `created_at`: unspecified, not tested.
- Not ported: as the spec lists; nothing in this plan ports them.
- Types: `init`/`list_projects` on the controller, `init`/`projects` on the service, `register`/`all` on the port, `render`, `register(cli)`, `projects_controller` are used under these names in every task.
- Every code block in this plan was run, task by task, in a scratch copy of the repository at `8ab47d9`: each task's gates were clean on its own, and Task 4's tests failed 32 times with Task 2's migration and passed with Task 4's.

<!-- task-pipeline: validated -->
