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
