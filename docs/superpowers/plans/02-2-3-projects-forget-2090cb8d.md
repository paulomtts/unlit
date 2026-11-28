# 02.2.3 projects: `forget` and `purge`, and finding the current project — spec

Card `2090cb8d`, story 2 (Projects) of phase 02, third subtask, blocked by `613012d7` (02.2.2, present at `07d619c`).
Parent design: `docs/superpowers/specs/2026-11-28-phase-02-board-design.md` (cited as *design*, by line). Earlier
subtasks' specs: `docs/superpowers/specs/02-2-1-projects-init-1fa70f57.md` (*02.2.1*) and
`docs/superpowers/specs/02-2-2-projects-init-613012d7.md` (*02.2.2*), by line. Source ported: `/home/mtts/Code/brd` at
`b2635ed`, read-only (cited as `brd:<file>:<line>`).

## Intent

Three things land together, because `forget` is the first command that needs the third:

- **Finding the current project.** The current project is the registered project whose `root_path` is the working
  directory or its deepest ancestor. None gives `ProjectNotFoundError` with `brd`'s message, naming `unlit init`.
- **`unlit forget [PATH] [--project ID]`** un-registers one project and deletes what it owns in the store and its
  document backups. With no argument it forgets the current project. `PATH` names a root exactly, `--project` names an
  id. Giving both is refused with `brd`'s `UsageError` envelope before the store is touched. Edges from other
  projects that point at the forgotten project's entities stay.
- **`unlit purge [--yes]`** asks for confirmation (unless `--yes`), then deletes this tool's whole data folder and
  answers how many projects were registered. It never migrates the store, so it still works on a store that cannot be
  migrated or read.

## Inherited constraints

| Constraint | Source |
|---|---|
| Rewrite into the rings, not a copy; `brd`'s tests ported as scenarios | design l. 32-35, 81 |
| Board behaviour is not changed; oddities are ported as they are | design l. 48 |
| Same JSON envelope, field names, `error.type`, exit codes, `--pretty` text; ids and timestamps compared by shape | design l. 20-22, 153-157 |
| Errors are one JSON line on stdout; `error.type` is `brd`'s error class name; exit 0 or 1 | design l. 153-155 |
| Agent-facing text says `unlit` where `brd`'s says `brd` | design l. 156-157; 02.2.1 l. 57-58; 02.2.2 "Decision recorded" |
| The current project is the deepest registered folder at or above the working directory | design l. 138-139 |
| Edges to something forgotten stay (they read "not-found" and reconnect if the id returns) | design l. 140-141 |
| `forget`, `purge` and finding the current project belong to story 2 | design l. 178-179 |
| One SQLite file `<data_dir>/unlit.db`; document backups in `<data_dir>/docs/` beside it | design l. 111-112 |
| `BEGIN IMMEDIATE` for writes that must not interleave | design l. 113-115 |
| The working directory is read in `cli/` and passed in | design l. 120-121 |
| `board` will later learn the current project through its own port over the `projects` controller | design l. 105-107 |
| No SQL or file access outside `adapters/` and `platform/`; no cwd or environment read outside `cli/`, `bootstrap/`, `platform/` | design l. 60-61 |
| No loosening, no baseline, no edit of `tests/architecture/test_rules.py` or the profile | design l. 58-59; `AGENTS.md` |
| The three gates pass with this subtask alone; it is a vertical slice | design l. 67-71 |
| No `#` comments in `unlit/` or `tests/`; docstrings state a contract only | design l. 65-66; card |
| No new runtime dependency; stdlib `sqlite3` | design l. 72-73 |
| Use case = one Given/When/Then table over the controller with fakes, a row per `Result` variant; adapters tested on a real SQLite file; each command has rendering and acceptance tests | design l. 161-167 |
| A `brd` scenario with no place here is listed as not ported, with the reason | design l. 168-169 |
| Board failures use `cli/terminal.py`'s `refuse`, successes `render`; `show`/`fail` stay for `profile` | 02.2.2 §8 |
| Do not push, do not run `uv tool install`, do not touch `~/.local` | card |

## Behaviour ported from `brd`

`brd:src/brd/cli/project.py:57-110`, `brd:src/brd/master.py:95-103,151-243`, `brd:src/brd/db.py:568-585`,
`brd:src/brd/output.py:5-49`.

### Finding the current project

- The candidates are the start folder and every one of its ancestors, as strings (`/a/b/c` gives `/a/b/c`, `/a/b`,
  `/a`, `/`). The project is the registered one whose `root_path` equals one of them exactly, the longest one winning.
  So matching is by whole path components (`/r/repo2` is not inside `/r/repo`), `%` and `_` are plain characters, a
  project registered at `/` is reached from anywhere, and with nested projects the inner one wins whichever was
  registered first (`brd:db.py:568-577`).
- The start is the working directory with symlinks resolved (`brd:master.py:97`, `start.resolve()`). The CLI sends
  `Path.cwd().resolve()`; a working directory reached through a symlink finds the project registered at the real path.
- None: `ProjectNotFoundError`, message exactly (backticks part of it, no final period):

  ```python
  f"no registered project at or above {start}; run `unlit init` there"
  ```

- Finding writes nothing: no row changes, no transaction is left open (`brd:test_master.py:500`).
- A `.brd` file in a folder means nothing (`brd:test_master.py:487`); nothing reads one.

### `forget`

Signature, in this order: argument `PATH` (optional, a Typer `Path`), option `--project` (string, optional),
`--pretty`/`--human`. Help texts, verbatim:

- command: `Un-register a project and delete its stored data. Forgets the current project unless a path or --project
  is given.` (Typer shows the docstring; `brd`'s wraps after "Forgets", which Typer rejoins into one paragraph.)
- `PATH`: `Root path of the project to forget, matched exactly (defaults to the project the current directory belongs
  to).`
- `--project`: ``Id of the project to forget (see `unlit projects`), e.g. one whose directory is gone.``

Dispatch (`brd:cli/project.py:74-87`), each test being `is not None`:

1. Both `PATH` and `--project` given: `UsageError`, message `give either a path or --project, not both`, exit 1,
   before any store access (the store file is not even created). With `--pretty`:
   `Error (UsageError): give either a path or --project, not both`.
2. `--project ID` given: the project whose `id` equals `ID` exactly. A root path given as `ID` matches nothing.
   `--project ""` takes this branch and is not found. Not found:
   ``f"no project with id {ID}; see `unlit projects`"``.
3. `PATH` given: the project whose `root_path` equals `str(PATH)` exactly. The path is not resolved and need not exist
   (its folder may be gone). `pathlib.Path` folds a trailing slash and `./` segments but not `..`, and a relative
   path stays relative: `forget .` looks for the root `.` and is not found (ported as is, design l. 48). Not found:
   `f"no registered project at {PATH}"` with `PATH` as `str(Path(arg))`.
4. Neither: the current project of `Path.cwd().resolve()`, as above; not found gives the at-or-above message.

All three not-found answers have `error.type` `ProjectNotFoundError`, exit 1, nothing written.

Forgetting (`brd:master.py:181-196`, `brd:db.py:580-585`):

- In one atomic step, read the ids of the project's entities of `kind = 'document'`, then `DELETE FROM projects WHERE
  id = ?`. The schema's `ON DELETE CASCADE` removes the project's `entities` and, through them, its `cards`, `issues`,
  `documents`, `comments`, `tags`, and the `blocked_by` and `refs` rows whose source (`card_id`, `src_id`) is one of
  its entities.
- Rows of other projects stay. `blocked_by` rows with `blocks_on_id`, and `refs` rows with `dst_id`, pointing at the
  forgotten entities from another project's entities stay as they were (no foreign key on the target, by design).
- After the delete, the file `<data_dir>/docs/<id>.md` of each document id read is deleted; a missing file is not an
  error. Other projects' backups stay. Nothing inside any project root is touched (a `.brd` file there stays).
- A nested project, once forgotten, hands its folder back: the outer project becomes the current project there.
- The answer is the forgotten project as it was stored.

Output: success is the one line `{"ok": true, "data": {"id", "name", "root_path", "created_at"}}` (keys in that
order) or, with `--pretty`/`--human`, `str()` of that dict; exit 0 — exactly `init`'s rendering (02.2.1 l. 71-73).
Failures through `refuse`.

### `purge`

Signature: option `--yes` (flag, default false, help `Skip the confirmation prompt.`), `--pretty`/`--human`. Command
help: `Delete ALL unlit data for every project. Cannot be undone.`

1. Count the registered projects **without migrating or creating anything** (`brd:master.py:199-237`):
   - no store file at `<data_dir>/unlit.db` (or no data folder): 0, and no folder or file is created;
   - the file's `user_version` is below the newest migration's version: 0, and the file is not upgraded;
   - the file cannot be read as SQLite (`sqlite3.DatabaseError`, for example a file of random bytes): 0;
   - no `projects` table: 0;
   - otherwise `SELECT COUNT(DISTINCT root_path) FROM projects`.
2. Without `--yes`, `typer.confirm(f"Delete all unlit data for {count} project(s)? This cannot be undone.")`, which
   prints the question and ` [y/N]: ` on stdout and reads a line. Anything but a yes (`n`, an empty line) answers
   `Aborted`, message `Purge cancelled.`, exit 1, nothing deleted. End of input at the prompt is Typer's own abort
   (`Aborted.` on stderr, only the prompt on stdout, exit 1, not an envelope), as in `brd`; nothing catches it.
3. Count again the same way, then delete the whole data folder (`<data_dir>` and everything in it). An absent folder
   is not an error.
4. Answer `{"ok": true, "data": {"projects_removed": N}}` with the second count, or with `--pretty`
   `{'projects_removed': N}`; exit 0. With the prompt, the prompt text comes first on stdout and the answer is the last
   line.

## Required outcome

Run `uv run xarch where <path>` before creating each file. Names below are the spec's; the planner may refine them
within the naming table of `docs/project/architecture.md`. Every new or changed method keeps a contract docstring
where the neighbours have one (ports, platform, cli `register`).

### 1. Domain errors — `unlit/modules/projects/domain/errors.py`

- Add `ProjectNotRegisteredAt(root_path: str)` and `NoProjectAbove(start: str)`, plain `Exception` subclasses holding
  their value, as `ProjectNotFound(ref)` does. `ProjectNotFound(ref)` is reused for `--project`.

### 2. The candidate rule — `unlit/modules/projects/application/logic/candidate_roots.py` (new)

- `candidate_roots(start: str) -> tuple[str, ...]`: `start` then each ancestor, nearest first, each as `str`, built
  with `pathlib.PurePath(start)` and its `parents` (pure; no `resolve`, no filesystem). `"/"` gives `("/",)`.

### 3. Ports — `unlit/modules/projects/application/ports/`

- `project_repo.py`, `ProjectRepo` gains:
  - `by_id(project_id: str) -> Project | None`: the project with that id, else `None`. Reads only.
  - `deepest(root_paths: Sequence[str]) -> Project | None`: among projects whose `root_path` equals one of
    `root_paths` exactly, the one with the longest `root_path`; `None` when none (and for an empty sequence). Reads
    only.
  - `forget(project_id: str) -> tuple[str, ...]`: delete the project and everything it owns, keeping rows of other
    projects that point at its entities; answer the ids of the documents it owned, read in the same atomic step. No
    such project: delete nothing, answer `()`.
- `document_backups.py` (new), `DocumentBackups`: `discard(document_ids: Sequence[str]) -> None`: remove the stored
  backup of each document; a missing one is not an error. Fire-only.
- `data_folder.py` (new), `DataFolder`:
  - `registered() -> int | None`: the number of distinct registered roots, read from the store without migrating or
    creating it; `None` when there is no store, it is behind the newest version, or it cannot be read; `0` when it has
    no `projects` table.
  - `erase() -> None`: delete the whole data folder; an absent one is not an error.

### 4. Platform

- `unlit/platform/sql/client.py`, `SqliteClient.peek()`: a context manager yielding `sqlite3.Connection | None`:
  `None` when the file does not exist (nothing created, the folder not created either) or its `user_version` is below
  the newest migration; otherwise a connection (rows by column name, foreign keys on) that is not migrated and whose
  journal mode is not changed. Closed on exit. `sqlite3.DatabaseError` from an unreadable file propagates.
  `connect()` unchanged.
- `unlit/platform/files.py`, `LocalFiles` gains `delete(path: Path) -> None` (`unlink(missing_ok=True)`) and
  `delete_tree(path: Path) -> None` (`shutil.rmtree` when the folder exists, nothing otherwise). `shutil` lives here,
  not in an adapter.

### 5. Adapters — `unlit/modules/projects/adapters/`

- `db_project_repo.py`, `DbProjectRepo`:
  - `by_id`: `SELECT {_COLUMNS} FROM projects WHERE id = ?`.
  - `deepest`: `()` → `None` without SQL; else `SELECT {_COLUMNS} FROM projects WHERE root_path IN (?, …) ORDER BY
    length(root_path) DESC LIMIT 1`, parameters bound (never formatted into the SQL).
  - `forget`: on one connection, `BEGIN IMMEDIATE`; `SELECT id FROM entities WHERE project_id = ? AND kind =
    'document'`; `DELETE FROM projects WHERE id = ?`; `commit`; any exception rolls back before it propagates (the
    pattern of `relink`). Answers the ids as a tuple, in the order SQLite returns them.
- `local_document_backups.py` (new), `LocalDocumentBackups(files: LocalFiles, folder: Path)`: `discard` deletes
  `folder / f"{id}.md"` for each id through `files.delete`.
- `local_data_folder.py` (new), `LocalDataFolder(store: SqliteClient, files: LocalFiles, folder: Path)`:
  - `registered`: inside `try … except sqlite3.DatabaseError: return None`, `with store.peek() as connection`:
    `None` → `None`; no table named `projects` in `sqlite_master` → `0`; else the distinct-root count.
  - `erase`: `files.delete_tree(folder)`.

### 6. Service — `unlit/modules/projects/application/services/project_service.py`

`ProjectService(repo, clock, ids, backups: DocumentBackups, folder: DataFolder)` (the planner may split purge into a
service of its own if the constructor reads badly; behaviour is what counts).

- `current(start: Path) -> Project`: `repo.deepest(candidate_roots(str(start)))`; `None` raises
  `NoProjectAbove(str(start))`.
- `forget(cwd: Path, path: Path | None, project_id: str | None) -> Project`: `project_id is not None` →
  `repo.by_id(project_id)`, `None` raises `ProjectNotFound(project_id)`; else `path is not None` →
  `repo.deepest((str(path),))`, `None` raises `ProjectNotRegisteredAt(str(path))`; else `current(cwd)`. Then
  `backups.discard(repo.forget(project.id))`; answer `project`.
- `registered_count() -> int`: `folder.registered() or 0` (this is `brd`'s "unreadable falls through to 0", and keeps
  the method from being a bare pass-through).
- `purge() -> int`: `count = registered_count()`, `folder.erase()`, answer `count`.

### 7. Contract — `unlit/modules/projects/contract/`

- `commands.py`: `ForgetProject(cwd: Path, path: Path | None, project_id: str | None)`, `CountProjects()`,
  `PurgeData()`.
- `results.py`: `Forgotten(project: Project)`, `NotRegisteredAt(root_path: str)`, `NothingAbove(start: str)` (not
  `NoProjectAbove`: the controller imports the domain error of that name),
  `ForgetProjectResult = Forgotten | NotFound | NotRegisteredAt | NothingAbove` (reusing 02.2.2's `NotFound(ref)`
  for an unknown id); `Counted(count: int)`, `CountProjectsResult = Counted`; `Purged(projects_removed: int)`,
  `PurgeDataResult = Purged`.
- `__init__.py`: all new names in `__all__`.

### 8. Controller — `unlit/modules/projects/application/controller.py`

- `forget(cmd: ForgetProject) -> ForgetProjectResult`: calls `service.forget(cmd.cwd, cmd.path, cmd.project_id)`;
  `ProjectNotFound` → `NotFound(e.ref)`; `ProjectNotRegisteredAt` → `NotRegisteredAt(e.root_path)`;
  `NoProjectAbove` → `NothingAbove(e.start)`; else `Forgotten(project)`.
- `count_projects(cmd: CountProjects) -> CountProjectsResult`: `Counted(service.registered_count())`.
- `purge(cmd: PurgeData) -> PurgeDataResult`: `Purged(service.purge())`.

### 9. CLI — `unlit/cli/commands/projects.py`

- `forget(ctx, path: Path | None = Argument(None, help=…), project_id: str | None = Option(None, "--project",
  help=…), pretty = _Pretty)`, docstring = the command help above. Both given → `refuse("UsageError", "give either a
  path or --project, not both", pretty=pretty)` without calling the controller. Else
  `ForgetProject(Path.cwd().resolve(), path, project_id)` and match: `Forgotten(p)` → `render(asdict(p), …)`;
  `NotFound(ref)`, `NotRegisteredAt(root)`, `NothingAbove(start)` → `refuse("ProjectNotFoundError", <its message
  above>, …)`.
- `purge(ctx, yes: bool = Option(False, "--yes", help="Skip the confirmation prompt."), pretty = _Pretty)`,
  docstring = the command help above. `Counted(n)` from `count_projects(CountProjects())`; without `yes`, a declined
  `typer.confirm(...)` → `refuse("Aborted", "Purge cancelled.", …)`; then `Purged(n)` from `purge(PurgeData())` →
  `render({"projects_removed": n}, …)`.
- `register` adds, after `init` and `projects`, `forget` then `purge`; its docstring names all four.
- `error.type` strings stay literals in `cli/` (02.2.2 §8). No change to `terminal.py` or `dependencies.py`.

### 10. Wiring — `unlit/bootstrap/app.py`

- `files = LocalFiles()` shared; `ProjectService(DbProjectRepo(store), SystemClock(), RandomIds(),
  LocalDocumentBackups(files, settings.data_dir / "docs"), LocalDataFolder(store, files, settings.data_dir))`.
  `settings.py` unchanged.

### 11. Fakes — `tests/fakes/`

- `FakeProjectRepo(projects=(), documents: Mapping[str, Sequence[str]] = {})` (project id → its document ids) gains
  `by_id`, `deepest` (exact match against its roots, longest wins), `forget` (removes the project, answers
  `tuple(documents.get(id, ()))`, `()` for an unknown id).
- `fake_data_folder.py` (new), `FakeDataFolder(registered: int | None = 0)`: `registered()` answers it; `erase()`
  makes later `registered()` answer `None`. A fake, because `purge` reads `registered()` back.
- `DocumentBackups` is fire-only: tests use `Mock(spec=DocumentBackups)`; no fake.
- `tests/modules/projects/application/helpers.py`: `controller(...)` gains `documents=…`, `folder=…` (default
  `FakeDataFolder()`), `backups=…` (default `Mock(spec=DocumentBackups)`).

## Tests

Ported scenarios carry their `brd` origin in the test id or name where useful, never as a `#` comment. Tables use
`pytest.mark.parametrize(..., [pytest.param(..., id="...")])`.

**unit — `tests/modules/projects/application/logic/test_candidate_roots.py`.** Reason: a pure rule in
`application/logic/`; `xarch where` names this file. One table:

| id | start | then |
|---|---|---|
| a folder and every ancestor, nearest first | `/a/b/c` | `("/a/b/c", "/a/b", "/a", "/")` |
| the filesystem root alone | `/` | `("/",)` |
| one level below the root | `/a` | `("/a", "/")` |
| a percent and an underscore are kept as they are | `/r/a_%b/x` | `("/r/a_%b/x", "/r/a_%b", "/r", "/")` |

**integration — `tests/modules/projects/application/test_forget_project.py`.** Reason: the use case through the real
controller and service with fakes, one `given`/`when`/`then` table, `controller(**given).forget(when) == then`. Roots
under `/r`; `A = a_project("/r/repo", name="repo", id=A_ID)`, `B = a_project("/r/repo/inner", name="inner", id=B_ID)`,
`C = a_project("/r/other", name="other", id=C_ID)`.

| id | given | when `ForgetProject(cwd, path, project_id)` | then |
|---|---|---|---|
| the current project at its root (`brd:test_cli.py:210`) | `A` | `(/r/repo, None, None)` | `Forgotten(A)` |
| the current project from a subfolder (`brd:test_master.py:849`) | `A` | `(/r/repo/sub/deeper, None, None)` | `Forgotten(A)` |
| inside a nested project only it is forgotten (`:861`) | `A`, `B` | `(/r/repo/inner/x, None, None)` | `Forgotten(B)` |
| the deepest wins whichever was registered first | `B`, `A` | `(/r/repo/inner, None, None)` | `Forgotten(B)` |
| a sibling with a common prefix is not inside (`:388`) | `A` | `(/r/repo2, None, None)` | `NothingAbove("/r/repo2")` |
| a project at the filesystem root is reached (`:465`) | `a_project("/", id=T)` | `(/r/x, None, None)` | `Forgotten(that)` |
| nothing registered above (`:873`) | `A` | `(/elsewhere, None, None)` | `NothingAbove("/elsewhere")` |
| by exact path, from elsewhere (`brd:test_cli.py:225`) | `A`, `C` | `(/elsewhere, Path("/r/repo"), None)` | `Forgotten(A)` |
| a path names a root, not a folder inside it | `A` | `(/r, Path("/r/repo/sub"), None)` | `NotRegisteredAt("/r/repo/sub")` |
| a path is not resolved: `.` is not the working directory | `A` | `(/r/repo, Path("."), None)` | `NotRegisteredAt(".")` |
| a trailing slash is folded by Path | `A` | `(/r, Path("/r/repo/"), None)` | `Forgotten(A)` |
| an unregistered path (`brd:test_master.py:149`) | `A` | `(/r, Path("/r/none"), None)` | `NotRegisteredAt("/r/none")` |
| by id, from anywhere (`:705,737`) | `A`, `C` | `(/elsewhere, None, A_ID)` | `Forgotten(A)` |
| an unknown id (`:752`) | `A` | `(/r/repo, None, <fresh uuid4>)` | `NotFound(<that>)` |
| a root path is not an id (`:764`) | `A` | `(/r, None, "/r/repo")` | `NotFound("/r/repo")` |
| an empty id is not found even at a registered root | `A` | `(/r/repo, None, "")` | `NotFound("")` |
| an id wins over a path when both reach the controller | `A`, `C` | `(/r, Path("/r/other"), A_ID)` | `Forgotten(A)` |

Beside the table, each on one `controller(...)`:
- after `Forgotten(A)` with `A`, `C` given, `list_projects` answers `Listed((C,))`; after forgetting nested `B`,
  `forget` again from `/r/repo/inner/x` answers `Forgotten(A)` (the folder is handed back,
  `brd:test_master.py:516`).
- after each refusal (`NotFound`, `NotRegisteredAt`, `NothingAbove`), `list_projects` answers what was given.
- with `documents={A_ID: ("d1", "d2")}` and a `Mock(spec=DocumentBackups)`, forgetting `A` calls `discard` once
  with `("d1", "d2")`; a refusal calls nothing (`brd:test_master.py:213`).

**integration — `tests/modules/projects/application/test_count_projects.py`.** Reason: the `CountProjectsResult`
union needs its table (scenario-coverage). Rows: `FakeDataFolder(2)` → `Counted(2)`; `FakeDataFolder(0)` →
`Counted(0)`; `FakeDataFolder(None)` (no store, behind, or unreadable) → `Counted(0)` (`brd:master.py:225-237`).

**integration — `tests/modules/projects/application/test_purge_data.py`.** Reason: as above for `PurgeDataResult`.
Rows: `FakeDataFolder(2)` → `Purged(2)` (`brd:test_master.py:171`); `FakeDataFolder(0)` → `Purged(0)` (`:187`);
`FakeDataFolder(None)` → `Purged(0)`. Beside the table: after `purge`, `count_projects` answers `Counted(0)` on the
same controller (the folder was erased).

**unit (adapter) — `tests/modules/projects/adapters/test_db_project_repo.py`.** Reason: the SQL against a real SQLite
file in `tmp_path` (design l. 164). The forget tests need the board tables: a client built from the platform tables
(`Migration(1, (*PROJECTS, *ENTITIES, *CARDS, *ISSUES, *DOCUMENTS, *COMMENTS, *TAGS, *BLOCKED_BY, *REFS))`; the test
may not import `bootstrap/`); rows seeded with stdlib `sqlite3`, foreign keys on.
- `by_id`: the stored project; an unknown id and a root path given as id → `None`.
- `deepest`: exact match; longest of several matching roots, for both registration orders; `()` → `None`; a root
  that is a string prefix of a candidate (`/r/repo` vs `/r/repo2`) → `None`; `%`/`_` in roots are literal
  (`brd:test_master.py:422`); a project at `/` (`:465`).
- `forget` (`brd:test_master.py:705`): two projects, each with a card, an issue, a document (entity + `documents`
  row), a comment and a tag. Forgetting the first answers its document id; afterwards none of its `projects`,
  `entities`, `cards`, `issues`, `documents`, `comments`, `tags` rows exist, and all of the second's do.
- `forget` keeps foreign edges (`brd:test_master.py:779`): `b1` (second project) `blocked_by` `a1` and `b2`, `refs`
  `b1 → a1` and `b1 → b2`; `a1` `blocked_by` `b2` and `refs a1 → b2`. After forgetting the first: `blocked_by` is
  `{("b1","a1"), ("b1","b2")}`, `refs` `{("b1","a1"), ("b1","b2")}`: incoming kept, outgoing cascaded.
- `forget` of an unknown id answers `()` and changes nothing; a later `register` succeeds (no lock left held).
- `by_id`/`deepest` write nothing: the `projects` rows read with plain `sqlite3` are the same before and after a hit
  and a miss, and a `register` right after succeeds (no transaction left open) (`brd:test_master.py:500`).

**unit (adapter) — `tests/modules/projects/adapters/test_local_document_backups.py`.** Reason: an adapter over the
filesystem; real `LocalFiles` on `tmp_path`. `discard(["d1"])` deletes `docs/d1.md` and leaves `docs/d2.md` with its
text; a missing id is not an error; `discard([])` touches nothing; an absent `docs/` folder is not an error.

**unit (adapter) — `tests/modules/projects/adapters/test_local_data_folder.py`.** Reason: the non-migrating count and
the erase on a real file. Client `SqliteClient(folder / "unlit.db", (Migration(1, PROJECTS),))`.
- no folder: `registered()` is `None` and the folder still does not exist afterwards.
- folder without `unlit.db`: `None`, and no `unlit.db` is created.
- a migrated store with two projects: `2`; empty: `0`.
- a store at the newest version without a `projects` table (`user_version` set by hand): `0`.
- a store behind the newest version (`user_version 0`, a `projects` table with a row): `None`, and `user_version` is
  still `0` and no other table was created (`brd:test_master.py:915`, `brd:test_single_db_migration.py:547`).
- `unlit.db` holding random bytes: `None` (`brd:test_single_db_migration.py:719`).
- `erase()` removes the folder with `unlit.db`, its `-wal`/`-shm` and `docs/`; on an absent folder it does nothing.

**rendering — `tests/cli/commands/test_projects.py`.** Reason: what each `Result` shows, `Mock` controller from
`tests/cli/conftest.py`; output only, never an exit code. Helpers `_json`, `_error`, `_plain` already there.
- `forget` `Forgotten(P1)` → `_json(asdict(P1))`; `--pretty`/`--human` → `f"{asdict(P1)}\n"`.
- `NotFound("abc")` → `_error("ProjectNotFoundError", "no project with id abc; see `unlit projects`")`;
  `NotRegisteredAt("/r/x")` → `... "no registered project at /r/x"`; `NothingAbove("/r/x")` →
  ``"no registered project at or above /r/x; run `unlit init` there"``; each also with `--pretty` as
  `Error (ProjectNotFoundError): …\n`.
- `forget /r/a --project X` → `_error("UsageError", "give either a path or --project, not both")`, and with
  `--pretty` `Error (UsageError): give either a path or --project, not both\n`; the controller's `forget` is not
  called (`Mock(spec=…)`, `assert_not_called`).
- the sent command: `forget` → `ForgetProject(Path.cwd().resolve(), None, None)`; `forget /r/a` →
  `(…, Path("/r/a"), None)`; `forget --project X` → `(…, None, "X")`; `forget --project ""` → `(…, None, "")` (shown
  through the answer built from the received command, as the existing tests do).
- `purge --yes` with `Counted(3)`, `Purged(3)` → `_json({"projects_removed": 3})`; `--pretty` →
  `"{'projects_removed': 3}\n"`.
- With `Q = "Delete all unlit data for 3 project(s)? This cannot be undone. [y/N]: "`. `CliRunner` echoes the typed
  line into the output after the prompt, so: `purge` with input `y\n` → output is `Q + "y\n"` followed by the JSON
  line; with input `n\n` → `Q + "n\n"` then `_error("Aborted", "Purge cancelled.")`, and `purge` on the controller
  not called; with empty input `\n` → `Q + "\n"`, declined the same way; `--pretty` declined →
  `Q + "n\n" + "Error (Aborted): Purge cancelled.\n"`.
- `forget --help` shows `--project` and the three help texts; `purge --help` shows `--yes`, `Skip the confirmation
  prompt.` and the command help (compare after `" ".join(_plain(output).replace("│", " ").split())`, 02.2.2 l. 250).

**acceptance — `tests/acceptance/test_projects.py`.** Reason: the commands through the real wiring on a temporary
store (design l. 89, 165-167). `tests/acceptance/conftest.py`'s `client` gains an optional `input` passed to
`CliRunner.invoke`. Seeding uses stdlib `sqlite3` on `settings.data_dir / "unlit.db"` with foreign keys on; backups
are files written by the test under `settings.data_dir / "docs"`.
- `init`, then `forget` exits 0 with the project; `projects` is `[]`; the `projects` table is empty
  (`brd:test_cli.py:210`, `:886`).
- `forget <root>` from another folder exits 0 with it (`brd:test_cli.py:225`).
- `forget` with nothing registered exits 1, `ProjectNotFoundError`, message
  ``f"no registered project at or above {repo}; run `unlit init` there"`` (`brd:test_cli.py:235`,
  `brd:test_cli_app.py:108`).
- `forget --pretty` and `--human` exit 0, output not JSON, contains the name (`brd:test_cli.py:243`).
- `forget --project <id>` after the folder was deleted, from elsewhere, exits 0 with it; `projects` `[]`
  (`brd:test_cli.py:252`).
- `forget --project <fresh uuid4>` exits 1, `ProjectNotFoundError`; `projects` unchanged (`:262`).
- `forget` from a subfolder forgets the enclosing project (`:269`); through a symlinked working directory too
  (`brd:test_cli_app.py:95`): `chdir` into a link to the root.
- `forget <root> --project <id>` exits 1 with `UsageError`; `projects` unchanged (`brd:test_cli.py:280`); with no
  store yet, `unlit.db` is still absent afterwards.
- `forget .` from the root exits 1 with `ProjectNotFoundError`, message `no registered project at .`.
- `forget --help` exits 0 and mentions `--project` (ANSI removed) (`:287`).
- only the forgotten project's rows and backups go (`brd:test_cli.py:1291`): `keep` and `gone` registered by `init`;
  per project, seed a card, a child card, an issue blocking the child, a comment, a tag, a document with backup
  `docs/<doc>.md`; plus a `blocked_by` row from `keep`'s card to `gone`'s issue. `forget` in `gone`: its backup is
  gone, `keep`'s backup keeps its text, `projects` holds only `keep`'s root, no `entities`/`comments`/`tags`/
  `blocked_by(card_id)`/`refs(src_id)` row of `gone` remains, and `keep`'s `blocked_by` row to `gone`'s issue stays.
- nested: `outer` and `outer/inner` registered; `forget outer/inner` (absolute); `forget` from `outer/inner/x` then
  forgets `outer` (`brd:test_master.py:516`).
- `purge` with input `n` exits 1, last line `Aborted`; `projects` still lists the project (`brd:test_cli.py:304`).
- `purge` with input `y` exits 0, last line `{"projects_removed": 1}`; the data folder is gone (`:315`).
- `purge --yes` exits 0, exactly one JSON line `{"projects_removed": 1}`; the data folder is gone (`:325`).
- `purge --yes` with no data folder exits 0 with `0` and leaves no folder (`brd:test_master.py:187`).
- `purge --yes` with `unlit.db` holding random bytes exits 0 with `0`; the folder is gone
  (`brd:test_single_db_migration.py:719`).
- `purge` on a store behind the newest version (`user_version 0`, a `projects` table with one row), input `n`:
  the question says `0 project(s)`, `user_version` is still `0` (`brd:test_single_db_migration.py:547`).
- `purge --yes --pretty` prints `{'projects_removed': 1}`.

### Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all clean with this change alone.

## Error paths

| Condition | Required behaviour |
|---|---|
| `forget PATH --project ID` | `UsageError`, exit 1, store not opened (not created) |
| `forget` outside every registered root | `ProjectNotFoundError`, at-or-above message with the resolved cwd, exit 1 |
| `forget PATH` not exactly a root (incl. `.`, a subfolder, a relative path) | `ProjectNotFoundError`, `no registered project at {PATH}`, exit 1 |
| `forget --project ID` unknown, `""`, or a root path | `ProjectNotFoundError`, `no project with id {ID}; see `unlit projects``, exit 1 |
| A document backup of the forgotten project is already missing | success; the others are deleted |
| Other projects' edges point at the forgotten entities | kept |
| `purge` declined (`n`, empty line) | `Aborted` / `Purge cancelled.`, exit 1, nothing deleted |
| `purge` with end of input at the prompt | Typer's `Aborted.` on stderr, exit 1, nothing deleted (not an envelope) |
| `purge` with no data folder, no store, an unmigrated or unreadable store | counts 0, never migrates or creates, then deletes what exists; exit 0 |
| `forget` with a locked store, a failing migration or a gone cwd; a permission error deleting a backup (`forget`) or the folder (`purge`) | propagates uncaught, as 02.2.1 l. 421-425 (an unmigrated store is migrated by `connect()`, as for every command but `purge`) |

## Decisions recorded

- **`unlit` in the messages.** `brd`'s three texts naming itself (`run `brd init` there`, `see `brd projects``,
  `Delete all brd data for …` and the purge help `Delete ALL brd data …`) say `unlit` here, as design l. 156-157 asks
  and 02.2.2 did for `see `unlit projects``. Everything else is `brd`'s, character for character. The card asks for
  "brd's message naming `unlit init`", which is this.
- **`forget PATH` is not resolved.** `brd` compares `str(Path(arg))`: `forget .` and relative paths do not find the
  project. Ported as is (design l. 48), listed for the parity report.
- **The current project is resolved in the service, not as a use case.** Nothing outside `forget` consumes it yet;
  a public use case with no caller would fail `dead-code`. Story 3 adds the board's port and the use case it calls.
- **`registered()` answers `None`, the service folds it to 0.** That is `brd`'s `_count_projects` / `registry_count`
  split, and keeps `registered_count` from being a pass-through.

## Not ported, with the reason

- `brd:test_master.py:192`, the `master.db` parts of `brd:test_single_db_migration.py` and `registry_count`'s
  `master.db` fallback: legacy layouts are dropped (design l. 99, 200-201).
- `brd:test_cli.py:390-415` (board commands outside a project) and the `open_project` tests of
  `brd:test_cli_app.py:84-121` beyond what `forget` proves: no board command exists yet (story 3). Their
  current-project rules are covered here through `forget`.
- The derived-status assertions of `brd:test_master.py:779` (`b3` fails closed after its blocker is forgotten): status
  is story 3; edge survival is asserted instead.
- `brd:test_master.py:789` (deleting an entity removes incoming edges): entity deletion is story 3.
- `brd:paths.data_dir()` creating the folder on every call: `Settings` touches no file (02.2.1); `purge` on an absent
  folder still answers 0 and leaves no folder, which is `brd`'s end state.

## Out of scope

- `add`, `list`, `show`, `delete` and every card, issue, document, tag and reference command (stories 3-5), and the
  `board` port over the current project.
- Writing document backups (story 5); this card only deletes them.
- The README, `prompt`, help epilog (story 7).
- Any change to `init`, `init --relink`, `projects`, `profile`, `show`/`fail`/`render`/`refuse`, `settings.py`,
  migrations, the profile, `tests/architecture/test_rules.py`, CI; `uv tool install`, `~/.local`, the `brd`
  repository.

## Flagged for the maintainer

- **Three `ProjectNotFoundError` results.** `forget`'s not-found cases are distinct `Result` variants because their
  messages differ; the CLI maps all three to one `error.type`.
- **`SqliteClient.peek()`** is a second way into the store that skips migrations, for `purge` only.
- **The four `unlit` substitutions** above.

## For the planner

One task is probably the only green split for `forget` (errors, logic, three repo methods, backups port and adapter,
fake, service, contract, controller, command, wiring and their tests land together: an unused port method, an unnamed
fake or an untested logic file each fail `--strict`). `purge` (data-folder port, `peek`, `delete_tree`, adapter,
fake, two use cases, command) is independent of `forget` beyond `LocalFiles` and can be a second task, each passing
the gates alone; the acceptance conftest's `input=` lands with the first task that needs it. Rendering tests live in
the task of their command. `typer.echo`, never `print`; lines up to 140; no `#` comments.

---

# 02.2.3 projects: `forget` and `purge`, and finding the current project — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `unlit forget [PATH] [--project ID]` un-registers one project (the current one by default, found as the deepest registered folder at or above the working directory) and deletes what it owns and its document backups; `unlit purge [--yes]` deletes the whole data folder after a confirmation, counting the projects without ever migrating the store — both answering exactly as `brd` does.

**Architecture:** A pure `candidate_roots` rule lists the working directory and its ancestors; three new `ProjectRepo` methods (`by_id`, `deepest`, `forget`) read and delete in SQLite (`forget` under `BEGIN IMMEDIATE`, the schema's `ON DELETE CASCADE` doing the rest); a fire-only `DocumentBackups` port deletes `<data_dir>/docs/<id>.md`; a read `DataFolder` port counts through a new non-migrating `SqliteClient.peek()` and erases the folder through `LocalFiles.delete_tree`. `ProjectService` resolves the target and the count; `ProjectsController` maps three domain errors to three `Result` variants; two Typer commands render them with the existing `render`/`refuse`.

**Tech Stack:** Python 3.13, stdlib `sqlite3` and `shutil`, typer 0.29, pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/02-2-3-projects-forget-2090cb8d.md` (prepended above this plan, verbatim). Read it before each task; the plan argues from it.

## Global Constraints

- Gates, each clean after every task alone: `timeout 300 uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No new runtime dependency; stdlib `sqlite3`, `shutil` (in `platform/files.py` only).
- No `#` comments in `unlit/` or `tests/`; docstrings state a contract only (ports, platform, cli `register`).
- `typer.echo`, never `print`; return types on public functions; lines up to 140 characters.
- No SQL or file access outside `adapters/` and `platform/`; the working directory is read in `cli/` only, as `Path.cwd().resolve()`, and passed in.
- `error.type` strings (`ProjectNotFoundError`, `UsageError`, `Aborted`) are literals in `unlit/cli/commands/projects.py`; no change to `cli/terminal.py`, `cli/dependencies.py`, `bootstrap/settings.py`, migrations, the profile, `tests/architecture/test_rules.py`.
- Messages, exactly (no final period unless shown):
  - ``f"no registered project at or above {start}; run `unlit init` there"``
  - ``f"no project with id {ID}; see `unlit projects`"``
  - `f"no registered project at {PATH}"`
  - `give either a path or --project, not both`
  - `Purge cancelled.`
  - prompt `f"Delete all unlit data for {count} project(s)? This cannot be undone."`
- Help texts, exactly: `forget` — `Un-register a project and delete its stored data. Forgets the current project unless a path or --project is given.`; `PATH` — `Root path of the project to forget, matched exactly (defaults to the project the current directory belongs to).`; `--project` — ``Id of the project to forget (see `unlit projects`), e.g. one whose directory is gone.``; `purge` — `Delete ALL unlit data for every project. Cannot be undone.`; `--yes` — `Skip the confirmation prompt.`
- Success: `forget` renders `asdict(project)` exactly as `init`; `purge` renders `{"projects_removed": N}`. Failures through `refuse` (one JSON line or `Error (T): M`, exit 1).
- Do not push, do not run `uv tool install`, do not touch `~/.local`. Never `pkill`/`killall`; stop a stuck test with `timeout`.
- Every new path below was checked with `uv run xarch where <path>`; run it again before you create the file.

## Review Focus

Inputs a person will meet that the spec implies but its test list does not pin; each has a test in the owning task:

1. An agent retrying `forget` after it succeeded: the second call is a clean `ProjectNotFoundError`, not a crash — Task 2, `test_forget_twice_is_not_found_the_second_time`.
2. Forgetting a project whose documents have no backup file at all (no `docs/` folder yet, since story 5 writes them): success, rows gone — Task 2, `test_forget_of_a_project_whose_backups_are_missing_succeeds`.
3. A non-ASCII root in a not-found message: escaped as `é` in the JSON line — Task 2, rendering row `a non-ASCII path in the refusal is escaped in JSON`.
4. `purge --yes` run twice: the second answers `0` and still leaves no folder — Task 3, `test_purge_twice_answers_zero_the_second_time_and_leaves_no_folder`.
5. `init` right after a purge: a fresh store at version 1 with only the new project — Task 3, `test_init_after_a_purge_starts_a_fresh_store`.

## File map

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/projects/domain/errors.py` | 1 | add `ProjectNotRegisteredAt`, `NoProjectAbove` |
| `unlit/modules/projects/application/logic/candidate_roots.py` (new) | 1 | `candidate_roots(start)` |
| `unlit/modules/projects/application/ports/project_repo.py` | 1 | add `by_id`, `deepest`, `forget` |
| `unlit/modules/projects/application/ports/document_backups.py` (new) | 1 | `DocumentBackups.discard` (fire-only) |
| `unlit/modules/projects/adapters/db_project_repo.py` | 1 | the three methods in SQL |
| `unlit/platform/files.py` | 1, 3 | `delete` (1), `delete_tree` (3) |
| `unlit/modules/projects/adapters/local_document_backups.py` (new) | 1 | `LocalDocumentBackups` |
| `tests/fakes/fake_project_repo.py` | 1 | `documents=`, `by_id`, `deepest`, `forget` |
| `unlit/modules/projects/application/services/project_service.py` | 1, 3 | `current`, `forget` (1); `registered_count`, `purge` (3) |
| `unlit/modules/projects/contract/{commands,results,__init__}.py` | 1, 3 | `ForgetProject` & results (1); `CountProjects`, `PurgeData` & results (3) |
| `unlit/modules/projects/application/controller.py` | 1, 3 | `forget` (1); `count_projects`, `purge` (3) |
| `unlit/bootstrap/app.py` | 1, 3 | wiring |
| `tests/modules/projects/application/helpers.py` | 1, 3 | `documents=`, `backups=` (1); `folder=` (3) |
| `tests/modules/projects/application/logic/test_candidate_roots.py` (new) | 1 | unit |
| `tests/modules/projects/adapters/test_db_project_repo.py` | 1 | adapter |
| `tests/modules/projects/adapters/test_local_document_backups.py` (new) | 1 | adapter |
| `tests/modules/projects/application/test_forget_project.py` (new) | 1 | use case |
| `unlit/cli/commands/projects.py` | 2, 3 | `forget` (2); `purge` (3) |
| `tests/cli/commands/test_projects.py` | 2, 3 | rendering |
| `tests/acceptance/test_projects.py` | 2, 3 | acceptance |
| `unlit/platform/sql/client.py` | 3 | `peek()` |
| `unlit/modules/projects/application/ports/data_folder.py` (new) | 3 | `DataFolder` (read) |
| `unlit/modules/projects/adapters/local_data_folder.py` (new) | 3 | `LocalDataFolder` |
| `tests/fakes/fake_data_folder.py` (new) | 3 | `FakeDataFolder` |
| `tests/modules/projects/adapters/test_local_data_folder.py` (new) | 3 | adapter (and `peek`, `delete_tree`) |
| `tests/modules/projects/application/test_count_projects.py`, `test_purge_data.py` (new) | 3 | use cases |
| `tests/acceptance/conftest.py` | 3 | `client(args, input=None)` |

Decisions the spec left to the planner:

- Three tasks. Task 1 is the `forget` use case through the controller, its adapters and the wiring (green alone: a controller method no command calls yet raises no `xarch` finding, as in 02.2.2). Task 2 is the `forget` command. Task 3 is `purge` end to end. Each was run in a scratch worktree at `07d619c`: after Task 1 the gates were clean (321 tests), after Task 2 clean (355), after Task 3 clean (388).
- One `ProjectService` keeps all four collaborators plus the folder (`ProjectService(repo, clock, ids, backups, folder)`); Task 1 adds `backups`, Task 3 adds `folder`.
- `ProjectService.forget` picks its target in a private `_target(cwd, path, project_id)`; `forget` itself is three lines.
- `FakeProjectRepo.relink` now reuses `by_id` for its id lookup (same behaviour).
- `SqliteClient` gains a private `_newest()` used by both `_migrate` and `peek` (behaviour of `connect()` unchanged).
- `LocalFiles.delete_tree` is `shutil.rmtree` with `FileNotFoundError` ignored (no exists-then-delete race).
- `peek()` checks `path.is_file()` before connecting, so nothing is created; it never runs `PRAGMA journal_mode`.
- Rendering tests use a plain `Mock()` and `assert_not_called()` on its attribute: the `types-only` guard lets a rendering test use the controller class as a type only, so it is not passed as `spec=` either.
- `peek()`, `LocalFiles.delete` and `delete_tree` are tested through the adapter tests (`xarch where unlit/platform/files.py`: platform is tested through its adapters).
- The use-case table test files keep the table body `controller(**given).<method>(when) == then`; the extra checks the spec lists "beside the table" are standalone tests in the same file.

---

## Task 1: Forget in the `projects` module

**Files:**
- Modify: `unlit/modules/projects/domain/errors.py` (append two classes)
- Create: `unlit/modules/projects/application/logic/candidate_roots.py`
- Create: `tests/modules/projects/application/logic/test_candidate_roots.py`
- Modify: `unlit/modules/projects/application/ports/project_repo.py` (whole file shown)
- Create: `unlit/modules/projects/application/ports/document_backups.py`
- Modify: `unlit/modules/projects/adapters/db_project_repo.py` (one import, three methods)
- Modify: `unlit/platform/files.py` (append `delete`)
- Create: `unlit/modules/projects/adapters/local_document_backups.py`
- Create: `tests/modules/projects/adapters/test_local_document_backups.py`
- Modify: `tests/modules/projects/adapters/test_db_project_repo.py` (imports, append tests)
- Modify: `tests/fakes/fake_project_repo.py` (whole file shown)
- Modify: `unlit/modules/projects/application/services/project_service.py` (whole file shown)
- Modify: `unlit/modules/projects/contract/commands.py`, `results.py` (append), `__init__.py` (whole file shown)
- Modify: `unlit/modules/projects/application/controller.py` (whole file shown)
- Modify: `unlit/bootstrap/app.py:14-35`
- Modify: `tests/modules/projects/application/helpers.py` (whole file shown)
- Create: `tests/modules/projects/application/test_forget_project.py`

**Interfaces:**
- Consumes: `Project(id, name, root_path, created_at)`; `ProjectNotFound(ref)` with `.ref`; `NotFound(ref)` from `unlit.modules.projects.contract`; `SqliteClient(path, migrations).connect()`; `Migration(version, statements)`; the table tuples `PROJECTS`, `ENTITIES`, `CARDS`, `ISSUES`, `DOCUMENTS`, `COMMENTS`, `TAGS`, `BLOCKED_BY`, `REFS` in `unlit/platform/sql/tables/<name>.py`; `a_project(root, name, id, created_at)` from `tests/modules/projects/builders.py`.
- Produces (Tasks 2 and 3 rely on these):
  - `unlit.modules.projects.contract.ForgetProject(cwd: Path, path: Path | None, project_id: str | None)`
  - `unlit.modules.projects.contract.Forgotten(project: Project)`, `NotRegisteredAt(root_path: str)`, `NothingAbove(start: str)`, `ForgetProjectResult = Forgotten | NotFound | NotRegisteredAt | NothingAbove`
  - `ProjectsController.forget(cmd: ForgetProject) -> ForgetProjectResult`
  - `ProjectService(repo, clock, ids, backups: DocumentBackups)`; `.current(start: Path) -> Project`; `.forget(cwd: Path, path: Path | None, project_id: str | None) -> Project`
  - `ProjectRepo.by_id(project_id: str) -> Project | None`, `.deepest(root_paths: Sequence[str]) -> Project | None`, `.forget(project_id: str) -> tuple[str, ...]`
  - `DocumentBackups.discard(document_ids: Sequence[str]) -> None`
  - `LocalFiles.delete(path: Path) -> None`; `LocalDocumentBackups(files: LocalFiles, folder: Path)`
  - `FakeProjectRepo(projects=(), documents: Mapping[str, Sequence[str]] | None = None)`
  - `controller(projects=(), now=NOW, ids=(AN_ID,), documents=None, backups=None)` in `tests/modules/projects/application/helpers.py`
  - `candidate_roots(start: str) -> tuple[str, ...]`

- [ ] **Step 1: Write the failing unit test of the candidate rule**

Run `uv run xarch where tests/modules/projects/application/logic/test_candidate_roots.py` (unit tier). Create `tests/modules/projects/application/logic/test_candidate_roots.py`:

```python
import pytest

from unlit.modules.projects.application.logic.candidate_roots import candidate_roots


@pytest.mark.parametrize("start, then", [
    pytest.param("/a/b/c", ("/a/b/c", "/a/b", "/a", "/"), id="a folder and every ancestor, nearest first"),
    pytest.param("/", ("/",), id="the filesystem root alone"),
    pytest.param("/a", ("/a", "/"), id="one level below the root"),
    pytest.param("/r/a_%b/x", ("/r/a_%b/x", "/r/a_%b", "/r", "/"), id="a percent and an underscore are kept as they are"),
])
def test_candidate_roots(start, then):
    assert candidate_roots(start) == then
```

- [ ] **Step 2: Run it to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/projects/application/logic/test_candidate_roots.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.projects.application.logic.candidate_roots'`.

- [ ] **Step 3: Write the rule**

Run `uv run xarch where unlit/modules/projects/application/logic/candidate_roots.py`. Create it:

```python
from pathlib import PurePath


def candidate_roots(start: str) -> tuple[str, ...]:
    """`start` and each of its ancestors, nearest first, as strings: the roots a project holding `start` may have."""
    path = PurePath(start)
    return (str(path), *(str(parent) for parent in path.parents))
```

- [ ] **Step 4: Run it to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/projects/application/logic/test_candidate_roots.py`
Expected: `4 passed`.

- [ ] **Step 5: Write the failing adapter tests of `by_id`, `deepest` and `forget`**

In `tests/modules/projects/adapters/test_db_project_repo.py`, replace the import line `from unlit.platform.sql.tables.projects import PROJECTS` with:

```python
from unlit.platform.sql.tables.blocked_by import BLOCKED_BY
from unlit.platform.sql.tables.cards import CARDS
from unlit.platform.sql.tables.comments import COMMENTS
from unlit.platform.sql.tables.documents import DOCUMENTS
from unlit.platform.sql.tables.entities import ENTITIES
from unlit.platform.sql.tables.issues import ISSUES
from unlit.platform.sql.tables.projects import PROJECTS
from unlit.platform.sql.tables.refs import REFS
from unlit.platform.sql.tables.tags import TAGS
```

Then append to the end of the file (it already defines `FIRST`, `SECOND`, `_repo(path)` over `Migration(1, PROJECTS)` and `_plain(path, sql)`):

```python


THIRD = Project(id="11111111-2222-4333-8444-555555555555", name="third", root_path="/r/third", created_at="2026-12-01T00:00:00+00:00")
BOARD = Migration(1, (*PROJECTS, *ENTITIES, *CARDS, *ISSUES, *DOCUMENTS, *COMMENTS, *TAGS, *BLOCKED_BY, *REFS))
OWNED = ("entities", "cards", "issues", "documents", "comments", "tags")


def _board(path: Path) -> DbProjectRepo:
    return DbProjectRepo(SqliteClient(path, (BOARD,)))


def _seed(path: Path, *statements: tuple[str, tuple]) -> None:
    connection = sqlite3.connect(path)
    try:
        connection.execute("PRAGMA foreign_keys=ON")
        for sql, parameters in statements:
            connection.execute(sql, parameters)
        connection.commit()
    finally:
        connection.close()


def _entity(id: str, kind: str, project_id: str) -> tuple[str, tuple]:
    return "INSERT INTO entities (id, kind, project_id) VALUES (?, ?, ?)", (id, kind, project_id)


def _card(id: str, project_id: str) -> tuple[tuple[str, tuple], ...]:
    return (_entity(id, "card", project_id),
            ("INSERT INTO cards (id, title, status, created_at, updated_at) VALUES (?, 't', 'todo', 'now', 'now')", (id,)))


def _owned(project_id: str, n: str) -> tuple[tuple[str, tuple], ...]:
    return (
        *_card(f"c{n}", project_id),
        _entity(f"i{n}", "issue", project_id),
        ("INSERT INTO issues (id, title, status, created_at, updated_at) VALUES (?, 'i', 'open', 'now', 'now')", (f"i{n}",)),
        _entity(f"d{n}", "document", project_id),
        ("INSERT INTO documents (id, project_id, title, source_path, stem, content_hash, created_at, updated_at) "
         "VALUES (?, ?, 'T', ?, ?, 'h', 'now', 'now')", (f"d{n}", project_id, f"docs/d{n}.md", f"d{n}")),
        ("INSERT INTO comments (id, entity_id, author, body, created_at) VALUES (?, ?, 'me', 'hi', 'now')", (f"k{n}", f"c{n}")),
        ("INSERT INTO tags (entity_id, tag) VALUES (?, 'design')", (f"d{n}",)),
    )


def _ids(path: Path, table: str) -> list[str]:
    column = "entity_id" if table == "tags" else "id"
    return [row[0] for row in _plain(path, f"SELECT {column} FROM {table} ORDER BY 1")]


def test_by_id_answers_the_stored_project(tmp_path: Path):
    repo = _repo(tmp_path / "unlit.db")
    repo.register(FIRST)
    repo.register(SECOND)
    assert repo.by_id(SECOND.id) == SECOND


@pytest.mark.parametrize("project_id", [
    pytest.param("0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d", id="an unknown id"),
    pytest.param("/r/myrepo", id="a root path given as an id"),
])
def test_by_id_answers_none_for_an_id_no_project_has(tmp_path: Path, project_id):
    repo = _repo(tmp_path / "unlit.db")
    repo.register(FIRST)
    assert repo.by_id(project_id) is None


def test_deepest_answers_the_project_at_an_exact_root(tmp_path: Path):
    repo = _repo(tmp_path / "unlit.db")
    repo.register(FIRST)
    repo.register(SECOND)
    assert repo.deepest(("/r/other/sub", "/r/other", "/r", "/")) == SECOND


@pytest.mark.parametrize("order", [pytest.param((0, 1), id="outer first"), pytest.param((1, 0), id="inner first")])
def test_deepest_answers_the_longest_matching_root_whatever_the_registration_order(tmp_path: Path, order):
    outer = Project(id=FIRST.id, name="outer", root_path="/r/outer", created_at=FIRST.created_at)
    inner = Project(id=SECOND.id, name="inner", root_path="/r/outer/inner", created_at=SECOND.created_at)
    repo = _repo(tmp_path / "unlit.db")
    for index in order:
        repo.register((outer, inner)[index])
    assert repo.deepest(("/r/outer/inner/x", "/r/outer/inner", "/r/outer", "/r", "/")) == inner


@pytest.mark.parametrize("roots", [
    pytest.param((), id="no candidate"),
    pytest.param(("/r/myrepo2", "/r", "/"), id="a root that is a string prefix of a candidate (brd test_master.py:388)"),
    pytest.param(("/r/axb/x", "/r/axb", "/r", "/"), id="an underscore in a root is not a wildcard (brd test_master.py:422)"),
    pytest.param(("/r/a_yzb", "/r", "/"), id="a percent in a root is not a wildcard (brd test_master.py:422)"),
])
def test_deepest_answers_none_without_an_exact_match(tmp_path: Path, roots):
    repo = _repo(tmp_path / "unlit.db")
    repo.register(FIRST)
    repo.register(Project(id=SECOND.id, name="odd", root_path="/r/a_%b", created_at=SECOND.created_at))
    assert repo.deepest(roots) is None


def test_deepest_finds_a_root_holding_a_percent_and_an_underscore(tmp_path: Path):
    odd = Project(id=SECOND.id, name="odd", root_path="/r/a_%b", created_at=SECOND.created_at)
    repo = _repo(tmp_path / "unlit.db")
    repo.register(odd)
    assert repo.deepest(("/r/a_%b/x", "/r/a_%b", "/r", "/")) == odd


def test_deepest_reaches_a_project_at_the_filesystem_root(tmp_path: Path):
    top = Project(id=FIRST.id, name="", root_path="/", created_at=FIRST.created_at)
    repo = _repo(tmp_path / "unlit.db")
    repo.register(top)
    assert repo.deepest(("/r/x", "/r", "/")) == top


def test_reading_writes_nothing_and_leaves_no_transaction_open(tmp_path: Path):
    path = tmp_path / "unlit.db"
    repo = _repo(path)
    repo.register(FIRST)
    before = _plain(path, "SELECT * FROM projects")
    found = (repo.by_id(FIRST.id), repo.by_id("nope"), repo.deepest((FIRST.root_path,)), repo.deepest(("/nope",)))
    assert (found, _plain(path, "SELECT * FROM projects")) == ((FIRST, None, FIRST, None), before)
    assert repo.register(THIRD) == THIRD


def test_forget_deletes_the_project_and_what_it_owns_and_answers_its_documents(tmp_path: Path):
    path = tmp_path / "unlit.db"
    repo = _board(path)
    repo.register(FIRST)
    repo.register(SECOND)
    _seed(path, *_owned(FIRST.id, "1"), *_owned(SECOND.id, "2"))
    assert repo.forget(FIRST.id) == ("d1",)
    assert (repo.all(), [_ids(path, table) for table in OWNED]) == (
        [SECOND], [["c2", "d2", "i2"], ["c2"], ["i2"], ["d2"], ["k2"], ["d2"]])


def test_forget_keeps_edges_from_other_projects_and_cascades_its_own(tmp_path: Path):
    path = tmp_path / "unlit.db"
    repo = _board(path)
    repo.register(FIRST)
    repo.register(SECOND)
    edges = [("b1", "a1"), ("b1", "b2"), ("a1", "b2")]
    _seed(path, *_card("a1", FIRST.id), *_card("b1", SECOND.id), *_card("b2", SECOND.id),
          *(("INSERT INTO blocked_by (card_id, blocks_on_id) VALUES (?, ?)", edge) for edge in edges),
          *(("INSERT INTO refs (src_id, dst_id, origin) VALUES (?, ?, 'explicit')", edge) for edge in edges))
    repo.forget(FIRST.id)
    assert (set(_plain(path, "SELECT card_id, blocks_on_id FROM blocked_by")), set(_plain(path, "SELECT src_id, dst_id FROM refs"))) == (
        {("b1", "a1"), ("b1", "b2")}, {("b1", "a1"), ("b1", "b2")})


def test_forget_of_an_unknown_id_answers_nothing_changes_nothing_and_holds_no_lock(tmp_path: Path):
    path = tmp_path / "unlit.db"
    repo = _board(path)
    repo.register(FIRST)
    _seed(path, *_owned(FIRST.id, "1"))
    assert (repo.forget("0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d"), repo.all(), _ids(path, "entities")) == ((), [FIRST], ["c1", "d1", "i1"])
    assert repo.register(THIRD) == THIRD


def test_forget_of_a_project_without_documents_answers_none(tmp_path: Path):
    path = tmp_path / "unlit.db"
    repo = _board(path)
    repo.register(FIRST)
    _seed(path, *_card("c1", FIRST.id))
    assert (repo.forget(FIRST.id), repo.all(), _ids(path, "entities")) == ((), [], [])
```

- [ ] **Step 6: Run them to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/projects/adapters/test_db_project_repo.py`
Expected: the new tests fail with `AttributeError: 'DbProjectRepo' object has no attribute 'by_id'` (and `deepest`, `forget`); the existing tests pass.

- [ ] **Step 7: Add the three methods to the port and the adapter**

Replace `unlit/modules/projects/application/ports/project_repo.py` with:

```python
from collections.abc import Sequence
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

    def relink(self, ref: str, old_root: str | None, root_path: str, name: str | None) -> Project:
        """Give the project whose id is `ref`, else (when `old_root` is not `None`) the one whose `root_path` is
        `old_root`, the root `root_path` and, when `name` is not `None`, the name `name`, keeping its id and
        `created_at`; answer it as stored. Raise `ProjectNotFound(ref)` when there is no such project and
        `ProjectRootTaken(root_path, other)` when another project has `root_path`; either way nothing changes. One
        atomic step."""
        ...

    def by_id(self, project_id: str) -> Project | None:
        """The project whose id is `project_id`, else `None`. Reads only."""
        ...

    def deepest(self, root_paths: Sequence[str]) -> Project | None:
        """Among the projects whose `root_path` equals one of `root_paths` exactly, the one with the longest
        `root_path`; `None` when there is none, `root_paths` empty included. Reads only."""
        ...

    def forget(self, project_id: str) -> tuple[str, ...]:
        """Delete the project whose id is `project_id` and everything it owns, keeping the rows of other projects that
        point at what it owned; answer the ids of the documents it owned, read in the same atomic step. With no such
        project nothing is deleted and the answer is `()`."""
        ...
```

In `unlit/modules/projects/adapters/db_project_repo.py`, change line 1 `import sqlite3` to:

```python
import sqlite3
from collections.abc import Sequence
```

and insert after the `relink` method (after its `return _project(row)`, before `def _moved`):

```python

    def by_id(self, project_id: str) -> Project | None:
        with self._client.connect() as connection:
            row = connection.execute(f"SELECT {_COLUMNS} FROM projects WHERE id = ?", (project_id,)).fetchone()
        return None if row is None else _project(row)

    def deepest(self, root_paths: Sequence[str]) -> Project | None:
        if not root_paths:
            return None
        marks = ", ".join("?" for _ in root_paths)
        with self._client.connect() as connection:
            row = connection.execute(
                f"SELECT {_COLUMNS} FROM projects WHERE root_path IN ({marks}) ORDER BY length(root_path) DESC LIMIT 1",
                tuple(root_paths),
            ).fetchone()
        return None if row is None else _project(row)

    def forget(self, project_id: str) -> tuple[str, ...]:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                rows = connection.execute(
                    "SELECT id FROM entities WHERE project_id = ? AND kind = 'document'", (project_id,)
                ).fetchall()
                connection.execute("DELETE FROM projects WHERE id = ?", (project_id,))
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
        return tuple(row["id"] for row in rows)
```

(`marks` holds only `?` characters; the roots are bound as parameters, never formatted into the SQL.)

- [ ] **Step 8: Run the adapter tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/projects/adapters/test_db_project_repo.py`
Expected: all pass. (The full suite is not run yet: `FakeProjectRepo` lacks the new methods until Step 15, which `xarch` reports only in Step 16.)

- [ ] **Step 9: Write the failing tests of the backups adapter**

Run `uv run xarch where tests/modules/projects/adapters/test_local_document_backups.py`. Create it:

```python
from pathlib import Path

from unlit.modules.projects.adapters.local_document_backups import LocalDocumentBackups
from unlit.platform.files import LocalFiles


def _backups(folder: Path) -> LocalDocumentBackups:
    return LocalDocumentBackups(LocalFiles(), folder)


def _files(folder: Path) -> dict[str, str]:
    return {path.name: path.read_text(encoding="utf-8") for path in folder.iterdir()}


def test_a_discarded_backup_is_deleted_and_the_others_keep_their_text(tmp_path: Path):
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "d1.md").write_text("one", encoding="utf-8")
    (docs / "d2.md").write_text("two", encoding="utf-8")
    _backups(docs).discard(["d1"])
    assert _files(docs) == {"d2.md": "two"}


def test_a_missing_backup_is_not_an_error(tmp_path: Path):
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "d2.md").write_text("two", encoding="utf-8")
    _backups(docs).discard(["d1", "d2"])
    assert _files(docs) == {}


def test_discarding_nothing_touches_nothing(tmp_path: Path):
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "d1.md").write_text("one", encoding="utf-8")
    _backups(docs).discard([])
    assert _files(docs) == {"d1.md": "one"}


def test_an_absent_folder_is_not_an_error(tmp_path: Path):
    _backups(tmp_path / "docs").discard(["d1"])
    assert not (tmp_path / "docs").exists()
```

- [ ] **Step 10: Run them to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/projects/adapters/test_local_document_backups.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.projects.adapters.local_document_backups'`.

- [ ] **Step 11: Write `LocalFiles.delete` and the adapter**

Append to the class in `unlit/platform/files.py` (after `create_text`):

```python

    def delete(self, path: Path) -> None:
        """Remove the file at `path`; a file already missing is not an error."""
        path.unlink(missing_ok=True)
```

Run `uv run xarch where unlit/modules/projects/adapters/local_document_backups.py`. Create it:

```python
from collections.abc import Sequence
from pathlib import Path

from unlit.platform.files import LocalFiles


class LocalDocumentBackups:
    def __init__(self, files: LocalFiles, folder: Path) -> None:
        self._files = files
        self._folder = folder

    def discard(self, document_ids: Sequence[str]) -> None:
        for document_id in document_ids:
            self._files.delete(self._folder / f"{document_id}.md")
```

- [ ] **Step 12: Run them to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/projects/adapters/test_local_document_backups.py`
Expected: `4 passed`.

- [ ] **Step 13: Write the failing use-case table**

Run `uv run xarch where tests/modules/projects/application/test_forget_project.py` (integration tier). Create it:

```python
"""Use case: forget a registered project."""
from pathlib import Path
from unittest.mock import Mock

import pytest

from tests.modules.projects.application.helpers import controller
from tests.modules.projects.builders import a_project
from unlit.modules.projects.application.ports.document_backups import DocumentBackups
from unlit.modules.projects.contract import (
    ForgetProject,
    Forgotten,
    Listed,
    ListProjects,
    NotFound,
    NothingAbove,
    NotRegisteredAt,
)

A_ID = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
B_ID = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
C_ID = "cccccccc-cccc-4ccc-8ccc-cccccccccccc"
T_ID = "dddddddd-dddd-4ddd-8ddd-dddddddddddd"
UNKNOWN = "0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d"
A = a_project("/r/repo", name="repo", id=A_ID)
B = a_project("/r/repo/inner", name="inner", id=B_ID, created_at="2026-03-04T05:06:07+00:00")
C = a_project("/r/other", name="other", id=C_ID, created_at="2026-05-06T07:08:09+00:00")
TOP = a_project("/", name="", id=T_ID)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"projects": (A,)}, ForgetProject(Path("/r/repo"), None, None), Forgotten(A),
                 id="the current project at its root (brd test_cli.py:210)"),
    pytest.param({"projects": (A,)}, ForgetProject(Path("/r/repo/sub/deeper"), None, None), Forgotten(A),
                 id="the current project from a subfolder (brd test_master.py:849)"),
    pytest.param({"projects": (A, B)}, ForgetProject(Path("/r/repo/inner/x"), None, None), Forgotten(B),
                 id="inside a nested project only it is forgotten (brd test_master.py:861)"),
    pytest.param({"projects": (B, A)}, ForgetProject(Path("/r/repo/inner"), None, None), Forgotten(B),
                 id="the deepest wins whichever was registered first"),
    pytest.param({"projects": (A,)}, ForgetProject(Path("/r/repo2"), None, None), NothingAbove("/r/repo2"),
                 id="a sibling with a common prefix is not inside (brd test_master.py:388)"),
    pytest.param({"projects": (TOP,)}, ForgetProject(Path("/r/x"), None, None), Forgotten(TOP),
                 id="a project at the filesystem root is reached (brd test_master.py:465)"),
    pytest.param({"projects": (A,)}, ForgetProject(Path("/elsewhere"), None, None), NothingAbove("/elsewhere"),
                 id="nothing registered above (brd test_master.py:873)"),
    pytest.param({"projects": (A, C)}, ForgetProject(Path("/elsewhere"), Path("/r/repo"), None), Forgotten(A),
                 id="by exact path, from elsewhere (brd test_cli.py:225)"),
    pytest.param({"projects": (A,)}, ForgetProject(Path("/r"), Path("/r/repo/sub"), None), NotRegisteredAt("/r/repo/sub"),
                 id="a path names a root, not a folder inside it"),
    pytest.param({"projects": (A,)}, ForgetProject(Path("/r/repo"), Path("."), None), NotRegisteredAt("."),
                 id="a path is not resolved: a dot is not the working directory"),
    pytest.param({"projects": (A,)}, ForgetProject(Path("/r"), Path("/r/repo/"), None), Forgotten(A),
                 id="a trailing slash is folded by Path"),
    pytest.param({"projects": (A,)}, ForgetProject(Path("/r"), Path("/r/none"), None), NotRegisteredAt("/r/none"),
                 id="an unregistered path (brd test_master.py:149)"),
    pytest.param({"projects": (A, C)}, ForgetProject(Path("/elsewhere"), None, A_ID), Forgotten(A),
                 id="by id, from anywhere (brd test_master.py:705,737)"),
    pytest.param({"projects": (A,)}, ForgetProject(Path("/r/repo"), None, UNKNOWN), NotFound(UNKNOWN),
                 id="an unknown id (brd test_master.py:752)"),
    pytest.param({"projects": (A,)}, ForgetProject(Path("/r"), None, "/r/repo"), NotFound("/r/repo"),
                 id="a root path is not an id (brd test_master.py:764)"),
    pytest.param({"projects": (A,)}, ForgetProject(Path("/r/repo"), None, ""), NotFound(""),
                 id="an empty id is not found even at a registered root"),
    pytest.param({"projects": (A, C)}, ForgetProject(Path("/r"), Path("/r/other"), A_ID), Forgotten(A),
                 id="an id wins over a path when both reach the controller"),
])
def test_forget_project(given, when, then):
    assert controller(**given).forget(when) == then


def test_a_forgotten_project_is_no_longer_listed():
    projects = controller(projects=(A, C))
    projects.forget(ForgetProject(Path("/r/repo"), None, None))
    assert projects.list_projects(ListProjects()) == Listed((C,))


def test_a_forgotten_nested_project_hands_its_folder_back_to_the_outer_one():
    projects = controller(projects=(A, B))
    inside = ForgetProject(Path("/r/repo/inner/x"), None, None)
    assert (projects.forget(inside), projects.forget(inside)) == (Forgotten(B), Forgotten(A))


@pytest.mark.parametrize("when", [
    pytest.param(ForgetProject(Path("/r"), None, UNKNOWN), id="an unknown id"),
    pytest.param(ForgetProject(Path("/r"), Path("/r/none"), None), id="an unregistered path"),
    pytest.param(ForgetProject(Path("/elsewhere"), None, None), id="nothing above"),
])
def test_a_refusal_forgets_nothing_and_discards_no_backup(when):
    backups = Mock(spec=DocumentBackups)
    projects = controller(projects=(A, C), documents={A_ID: ("d1", "d2")}, backups=backups)
    projects.forget(when)
    assert projects.list_projects(ListProjects()) == Listed((A, C))
    backups.discard.assert_not_called()


def test_forgetting_discards_the_backups_of_the_projects_documents_once():
    backups = Mock(spec=DocumentBackups)
    controller(projects=(A, C), documents={A_ID: ("d1", "d2"), C_ID: ("d3",)}, backups=backups).forget(
        ForgetProject(Path("/r/repo"), None, None))
    backups.discard.assert_called_once_with(("d1", "d2"))
```

- [ ] **Step 14: Run it to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/projects/application/test_forget_project.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.projects.application.ports.document_backups'`.

- [ ] **Step 15: Write the errors, the backups port, the fake, the service, the contract, the controller, the helper and the wiring**

Append to `unlit/modules/projects/domain/errors.py`:

```python


class ProjectNotRegisteredAt(Exception):
    def __init__(self, root_path: str) -> None:
        super().__init__(root_path)
        self.root_path = root_path


class NoProjectAbove(Exception):
    def __init__(self, start: str) -> None:
        super().__init__(start)
        self.start = start
```

Run `uv run xarch where unlit/modules/projects/application/ports/document_backups.py`. Create it:

```python
from collections.abc import Sequence
from typing import Protocol


class DocumentBackups(Protocol):
    def discard(self, document_ids: Sequence[str]) -> None:
        """Remove the stored backup of each document of `document_ids`; a backup already missing is not an error."""
        ...
```

Replace `tests/fakes/fake_project_repo.py` with:

```python
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import replace

from unlit.modules.projects.domain.errors import ProjectNotFound, ProjectRootTaken
from unlit.modules.projects.domain.published import Project


class FakeProjectRepo:
    def __init__(self, projects: Iterable[Project] = (), documents: Mapping[str, Sequence[str]] | None = None) -> None:
        self._by_root = {project.root_path: project for project in projects}
        self._documents = dict(documents or {})

    def register(self, project: Project) -> Project:
        known = self._by_root.get(project.root_path)
        stored = project if known is None else replace(known, name=project.name)
        self._by_root[project.root_path] = stored
        return stored

    def all(self) -> list[Project]:
        return sorted(self._by_root.values(), key=lambda project: project.created_at)

    def relink(self, ref: str, old_root: str | None, root_path: str, name: str | None) -> Project:
        target = self.by_id(ref)
        if target is None and old_root is not None:
            target = self._by_root.get(old_root)
        if target is None:
            raise ProjectNotFound(ref)
        other = self._by_root.get(root_path)
        if other is not None and other.id != target.id:
            raise ProjectRootTaken(root_path, other)
        moved = replace(target, root_path=root_path, name=target.name if name is None else name)
        del self._by_root[target.root_path]
        self._by_root[root_path] = moved
        return moved

    def by_id(self, project_id: str) -> Project | None:
        return next((project for project in self._by_root.values() if project.id == project_id), None)

    def deepest(self, root_paths: Sequence[str]) -> Project | None:
        found = [self._by_root[root] for root in root_paths if root in self._by_root]
        return max(found, key=lambda project: len(project.root_path), default=None)

    def forget(self, project_id: str) -> tuple[str, ...]:
        target = self.by_id(project_id)
        if target is None:
            return ()
        del self._by_root[target.root_path]
        return tuple(self._documents.get(project_id, ()))
```

Replace `unlit/modules/projects/application/services/project_service.py` with:

```python
from pathlib import Path

from unlit.kernel.identifiers import IdSource
from unlit.kernel.time import Clock
from unlit.modules.projects.application.logic.candidate_roots import candidate_roots
from unlit.modules.projects.application.logic.old_root import old_root
from unlit.modules.projects.application.ports.document_backups import DocumentBackups
from unlit.modules.projects.application.ports.project_repo import ProjectRepo
from unlit.modules.projects.domain.errors import NoProjectAbove, ProjectNotFound, ProjectNotRegisteredAt
from unlit.modules.projects.domain.published import Project


class ProjectService:
    def __init__(self, repo: ProjectRepo, clock: Clock, ids: IdSource, backups: DocumentBackups) -> None:
        self._repo = repo
        self._clock = clock
        self._ids = ids
        self._backups = backups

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

    def relink(self, root: Path, ref: str, name: str | None) -> Project:
        return self._repo.relink(ref, old_root(str(root), ref), str(root), name or None)

    def current(self, start: Path) -> Project:
        project = self._repo.deepest(candidate_roots(str(start)))
        if project is None:
            raise NoProjectAbove(str(start))
        return project

    def forget(self, cwd: Path, path: Path | None, project_id: str | None) -> Project:
        project = self._target(cwd, path, project_id)
        self._backups.discard(self._repo.forget(project.id))
        return project

    def _target(self, cwd: Path, path: Path | None, project_id: str | None) -> Project:
        if project_id is not None:
            project = self._repo.by_id(project_id)
            if project is None:
                raise ProjectNotFound(project_id)
            return project
        if path is not None:
            project = self._repo.deepest((str(path),))
            if project is None:
                raise ProjectNotRegisteredAt(str(path))
            return project
        return self.current(cwd)
```

Append to `unlit/modules/projects/contract/commands.py`:

```python


@dataclass(frozen=True)
class ForgetProject:
    cwd: Path
    path: Path | None
    project_id: str | None
```

Append to `unlit/modules/projects/contract/results.py`:

```python


@dataclass(frozen=True)
class Forgotten:
    project: Project


@dataclass(frozen=True)
class NotRegisteredAt:
    root_path: str


@dataclass(frozen=True)
class NothingAbove:
    start: str


ForgetProjectResult = Forgotten | NotFound | NotRegisteredAt | NothingAbove
```

Replace `unlit/modules/projects/contract/__init__.py` with:

```python
from unlit.modules.projects.contract.commands import ForgetProject, InitProject, ListProjects, RelinkProject
from unlit.modules.projects.contract.results import (
    ForgetProjectResult,
    Forgotten,
    InitProjectResult,
    Listed,
    ListProjectsResult,
    NotFound,
    NothingAbove,
    NotRegisteredAt,
    Registered,
    Relinked,
    RelinkProjectResult,
    RootTaken,
)
from unlit.modules.projects.domain.published import Project

__all__ = [
    "InitProject",
    "ListProjects",
    "RelinkProject",
    "ForgetProject",
    "Registered",
    "InitProjectResult",
    "Listed",
    "ListProjectsResult",
    "Relinked",
    "NotFound",
    "RootTaken",
    "RelinkProjectResult",
    "Forgotten",
    "NotRegisteredAt",
    "NothingAbove",
    "ForgetProjectResult",
    "Project",
]
```

Replace `unlit/modules/projects/application/controller.py` with:

```python
from unlit.modules.projects.application.services.project_service import ProjectService
from unlit.modules.projects.contract import (
    ForgetProject,
    ForgetProjectResult,
    Forgotten,
    InitProject,
    InitProjectResult,
    Listed,
    ListProjects,
    ListProjectsResult,
    NotFound,
    NothingAbove,
    NotRegisteredAt,
    Registered,
    Relinked,
    RelinkProject,
    RelinkProjectResult,
    RootTaken,
)
from unlit.modules.projects.domain.errors import NoProjectAbove, ProjectNotFound, ProjectNotRegisteredAt, ProjectRootTaken


class ProjectsController:
    def __init__(self, service: ProjectService) -> None:
        self._service = service

    def init(self, cmd: InitProject) -> InitProjectResult:
        return Registered(self._service.init(cmd.root, cmd.name))

    def list_projects(self, cmd: ListProjects) -> ListProjectsResult:
        return Listed(self._service.projects())

    def relink(self, cmd: RelinkProject) -> RelinkProjectResult:
        try:
            project = self._service.relink(cmd.root, cmd.ref, cmd.name)
        except ProjectNotFound as error:
            return NotFound(error.ref)
        except ProjectRootTaken as error:
            return RootTaken(error.root_path, error.other)
        return Relinked(project)

    def forget(self, cmd: ForgetProject) -> ForgetProjectResult:
        try:
            project = self._service.forget(cmd.cwd, cmd.path, cmd.project_id)
        except ProjectNotFound as error:
            return NotFound(error.ref)
        except ProjectNotRegisteredAt as error:
            return NotRegisteredAt(error.root_path)
        except NoProjectAbove as error:
            return NothingAbove(error.start)
        return Forgotten(project)
```

Replace `tests/modules/projects/application/helpers.py` with:

```python
from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime
from unittest.mock import Mock
from uuid import UUID

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_id_source import FakeIdSource
from tests.fakes.fake_project_repo import FakeProjectRepo
from tests.modules.projects.builders import AN_ID, NOW
from unlit.modules.projects.application.controller import ProjectsController
from unlit.modules.projects.application.ports.document_backups import DocumentBackups
from unlit.modules.projects.application.services.project_service import ProjectService
from unlit.modules.projects.domain.published import Project


def controller(
    projects: Iterable[Project] = (),
    now: datetime = NOW,
    ids: tuple[UUID, ...] = (AN_ID,),
    documents: Mapping[str, Sequence[str]] | None = None,
    backups: DocumentBackups | None = None,
) -> ProjectsController:
    repo = FakeProjectRepo(projects, documents)
    return ProjectsController(ProjectService(repo, FakeClock(now), FakeIdSource(*ids), backups or Mock(spec=DocumentBackups)))
```

In `unlit/bootstrap/app.py`, after the import `from unlit.modules.projects.adapters.db_project_repo import DbProjectRepo` add:

```python
from unlit.modules.projects.adapters.local_document_backups import LocalDocumentBackups
```

and replace the first three lines of `build_app`'s body:

```python
    profile = ProfileController(ProfileService(TomlProfileFile(LocalFiles())))
    store = SqliteClient(settings.data_dir / "unlit.db", MIGRATIONS)
    projects = ProjectsController(ProjectService(DbProjectRepo(store), SystemClock(), RandomIds()))
```

with:

```python
    files = LocalFiles()
    profile = ProfileController(ProfileService(TomlProfileFile(files)))
    store = SqliteClient(settings.data_dir / "unlit.db", MIGRATIONS)
    backups = LocalDocumentBackups(files, settings.data_dir / "docs")
    projects = ProjectsController(ProjectService(DbProjectRepo(store), SystemClock(), RandomIds(), backups))
```

- [ ] **Step 16: Run the use case, then all three gates**

Run: `timeout 300 uv run pytest -q tests/modules/projects/application/test_forget_project.py`
Expected: `23 passed` (17 table rows, 2 standalone checks, 3 refusal rows, 1 discard check).

Run: `timeout 300 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all tests pass (321), `All checks passed!`, `OK: no violations` with no `strict:` finding.

- [ ] **Step 17: Commit**

```bash
git add unlit/modules/projects unlit/platform/files.py unlit/bootstrap/app.py tests/fakes/fake_project_repo.py tests/modules/projects
git commit -m "feat: forget a project by id, root or the folder it holds, with its rows and backups"
```

---

## Task 2: `unlit forget`

**Files:**
- Modify: `unlit/cli/commands/projects.py` (whole file shown)
- Modify: `tests/cli/commands/test_projects.py` (import block, append tests)
- Modify: `tests/acceptance/test_projects.py` (append tests)

**Interfaces:**
- Consumes (from Task 1): `ForgetProject(cwd, path, project_id)`, `Forgotten(project)`, `NotFound(ref)`, `NotRegisteredAt(root_path)`, `NothingAbove(start)` from `unlit.modules.projects.contract`; `ProjectsController.forget(cmd)`; `refuse(type, message, *, pretty)` and `render(data, *, pretty)` from `unlit/cli/terminal.py`; `projects_controller(ctx)` from `unlit/cli/dependencies.py`. In the tests: the `client` fixture of `tests/cli/conftest.py` (`client(projects=...)(args)`), helpers `_json`, `_error`, `_plain` and `P1` in `tests/cli/commands/test_projects.py`; fixtures `client`, `settings`, `repo` and helpers `_data`, `_error`, `_store`, `_query`, `_entity`, `_card`, `_issue`, `_document` in `tests/acceptance/test_projects.py`.
- Produces (Task 3 relies on these): `forget(ctx, path, project_id, pretty)` and `register(cli)` registering `init`, `projects`, `forget` in that order; module-level option objects `_Pretty` etc. in `unlit/cli/commands/projects.py`.

- [ ] **Step 1: Write the failing rendering tests**

In `tests/cli/commands/test_projects.py`, replace the import line
`from unlit.modules.projects.contract import InitProject, Listed, NotFound, Project, Registered, Relinked, RelinkProject, RootTaken`
with:

```python
from unlit.modules.projects.contract import (
    ForgetProject,
    Forgotten,
    InitProject,
    Listed,
    NotFound,
    NothingAbove,
    NotRegisteredAt,
    Project,
    Registered,
    Relinked,
    RelinkProject,
    RootTaken,
)
```

Append to the end of the file:

```python


GONE = "no project with id abc; see `unlit projects`"
NOT_AT = "no registered project at /r/x"
NOT_ABOVE = "no registered project at or above /r/x; run `unlit init` there"
BOTH = "give either a path or --project, not both"
ESCAPED = '{"ok": false, "error": {"type": "ProjectNotFoundError", "message": "no registered project at /r/caf\\u00e9"}}\n'


@pytest.mark.parametrize("result, args, shown", [
    pytest.param(Forgotten(P1), ["forget"], _json(asdict(P1)), id="a forgotten project is the one JSON line of init"),
    pytest.param(Forgotten(P1), ["forget", "--pretty"], f"{asdict(P1)}\n", id="a forgotten project pretty is the Python text"),
    pytest.param(Forgotten(P1), ["forget", "--human"], f"{asdict(P1)}\n", id="a forgotten project human is pretty"),
    pytest.param(NotFound("abc"), ["forget"], _error("ProjectNotFoundError", GONE), id="an unknown id is the error envelope"),
    pytest.param(NotFound("abc"), ["forget", "--pretty"], f"Error (ProjectNotFoundError): {GONE}\n",
                 id="an unknown id pretty is the error line"),
    pytest.param(NotRegisteredAt("/r/x"), ["forget"], _error("ProjectNotFoundError", NOT_AT),
                 id="an unregistered path is the error envelope"),
    pytest.param(NotRegisteredAt("/r/x"), ["forget", "--pretty"], f"Error (ProjectNotFoundError): {NOT_AT}\n",
                 id="an unregistered path pretty is the error line"),
    pytest.param(NothingAbove("/r/x"), ["forget"], _error("ProjectNotFoundError", NOT_ABOVE),
                 id="no project above the working directory is the error envelope"),
    pytest.param(NothingAbove("/r/x"), ["forget", "--pretty"], f"Error (ProjectNotFoundError): {NOT_ABOVE}\n",
                 id="no project above the working directory pretty is the error line"),
    pytest.param(NotRegisteredAt("/r/café"), ["forget"], ESCAPED,
                 id="a non-ASCII path in the refusal is escaped in JSON"),
])
def test_forget(client, result, args, shown):
    assert client(projects=Mock(forget=lambda cmd: result))(args).output == shown


@pytest.mark.parametrize("args, shown", [
    pytest.param(["forget", "/r/a", "--project", "X"], _error("UsageError", BOTH), id="a path and an id is the usage error envelope"),
    pytest.param(["forget", "/r/a", "--project", "X", "--pretty"], f"Error (UsageError): {BOTH}\n",
                 id="a path and an id pretty is the usage error line"),
])
def test_forget_refuses_a_path_and_an_id_without_asking_the_controller(client, args, shown):
    answer = Mock()
    assert client(projects=answer)(args).output == shown
    answer.forget.assert_not_called()


def _forgotten(cmd: ForgetProject) -> Forgotten:
    return Forgotten(Project(repr(cmd.path), repr(cmd.project_id), str(cmd.cwd), type(cmd).__name__))


@pytest.mark.parametrize("args, path, project_id", [
    pytest.param(["forget"], None, None, id="no argument sends neither a path nor an id"),
    pytest.param(["forget", "/r/a"], Path("/r/a"), None, id="a path is sent as a path"),
    pytest.param(["forget", "--project", "X"], None, "X", id="an id is sent as an id"),
    pytest.param(["forget", "--project", ""], None, "", id="an empty id is sent as given"),
])
def test_forget_sends_the_resolved_working_directory_and_what_was_given(client, tmp_path: Path, monkeypatch, args, path, project_id):
    monkeypatch.chdir(tmp_path)
    shown = client(projects=Mock(forget=_forgotten))(args).output
    assert shown == _json({"id": repr(path), "name": repr(project_id), "root_path": str(tmp_path.resolve()), "created_at": "ForgetProject"})


def test_forget_help_explains_the_path_and_the_id(client):
    shown = " ".join(_plain(client()(["forget", "--help"]).output).replace("│", " ").split())
    texts = (
        "Un-register a project and delete its stored data. Forgets the current project unless a path or --project is given.",
        "Root path of the project to forget, matched exactly (defaults to the project the current directory belongs to).",
        "Id of the project to forget (see `unlit projects`), e.g. one whose directory is gone.",
    )
    assert ("--project" in shown, [text in shown for text in texts]) == (True, [True, True, True])
```

- [ ] **Step 2: Write the failing acceptance tests**

Append to the end of `tests/acceptance/test_projects.py`:

```python


def test_forget_at_the_root_forgets_the_project_and_its_row(client, settings, repo: Path):
    project = _data(client(["init"]))
    assert (_data(client(["forget"])), _data(client(["projects"])), _query(settings, "SELECT * FROM projects")) == (project, [], [])


def test_forget_by_root_from_another_folder_forgets_it(client, tmp_path: Path, repo: Path, monkeypatch):
    project = _data(client(["init"]))
    monkeypatch.chdir(tmp_path)
    assert (_data(client(["forget", str(repo)])), _data(client(["projects"]))) == (project, [])


def test_forget_with_nothing_registered_is_not_found_above_the_working_directory(client, repo: Path):
    error = _error(client(["forget"]))
    assert error == {"type": "ProjectNotFoundError",
                     "message": f"no registered project at or above {repo.resolve()}; run `unlit init` there"}


@pytest.mark.parametrize("flag", ["--pretty", "--human"])
def test_forget_pretty_is_text_holding_the_name(client, repo: Path, flag):
    _data(client(["init"]))
    result = client(["forget", flag])
    assert (result.exit_code, result.stdout.startswith("{'id': '"), "myrepo" in result.stdout) == (0, True, True)


def test_forget_by_id_after_the_folder_is_gone_forgets_it(client, tmp_path: Path, repo: Path, monkeypatch):
    project = _data(client(["init"]))
    monkeypatch.chdir(tmp_path)
    repo.rmdir()
    assert (_data(client(["forget", "--project", project["id"]])), _data(client(["projects"]))) == (project, [])


def test_forget_by_an_unknown_id_is_not_found_and_changes_nothing(client, repo: Path):
    project = _data(client(["init"]))
    unknown = "0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d"
    error = _error(client(["forget", "--project", unknown]))
    assert (error, _data(client(["projects"]))) == (
        {"type": "ProjectNotFoundError", "message": f"no project with id {unknown}; see `unlit projects`"}, [project])


def test_forget_from_a_subfolder_forgets_the_enclosing_project(client, repo: Path, monkeypatch):
    project = _data(client(["init"]))
    (repo / "sub" / "deeper").mkdir(parents=True)
    monkeypatch.chdir(repo / "sub" / "deeper")
    assert (_data(client(["forget"])), _data(client(["projects"]))) == (project, [])


def test_forget_through_a_symlinked_working_directory_finds_the_real_root(client, tmp_path: Path, repo: Path, monkeypatch):
    project = _data(client(["init"]))
    link = tmp_path / "link"
    link.symlink_to(repo, target_is_directory=True)
    monkeypatch.chdir(link)
    assert _data(client(["forget"])) == project


def test_forget_with_a_path_and_an_id_is_a_usage_error_and_changes_nothing(client, repo: Path):
    project = _data(client(["init"]))
    error = _error(client(["forget", str(repo), "--project", project["id"]]))
    assert (error, _data(client(["projects"]))) == (
        {"type": "UsageError", "message": "give either a path or --project, not both"}, [project])


def test_forget_with_a_path_and_an_id_creates_no_store(client, settings, repo: Path):
    assert (_error(client(["forget", str(repo), "--project", "X"]))["type"], _store(settings).exists()) == ("UsageError", False)


def test_forget_dot_is_not_the_working_directory(client, repo: Path):
    _data(client(["init"]))
    assert _error(client(["forget", "."])) == {"type": "ProjectNotFoundError", "message": "no registered project at ."}


def test_forget_help_mentions_the_project_option(client):
    result = client(["forget", "--help"])
    assert (result.exit_code, "--project" in re.sub(r"\x1b\[[0-9;]*m", "", result.output)) == (0, True)


def _owned_by(connection: sqlite3.Connection, project_id: str, x: str) -> None:
    connection.execute(_entity(f"{x}c", "card", project_id))
    connection.execute(_card(f"{x}c"))
    connection.execute(_entity(f"{x}child", "card", project_id))
    connection.execute(_card(f"{x}child", parent=f"{x}c"))
    connection.execute(_entity(f"{x}i", "issue", project_id))
    connection.execute(_issue(f"{x}i"))
    connection.execute(f"INSERT INTO blocked_by (card_id, blocks_on_id) VALUES ('{x}child', '{x}i')")
    connection.execute(f"INSERT INTO comments (id, entity_id, author, body, created_at) VALUES ('{x}k', '{x}c', 'me', 'hi', 'now')")
    connection.execute(f"INSERT INTO tags (entity_id, tag) VALUES ('{x}c', 'design')")
    connection.execute(_entity(f"{x}d", "document", project_id))
    connection.execute(_document(f"{x}d", f"{x}notes", project_id))
    connection.execute(f"INSERT INTO refs (src_id, dst_id, origin) VALUES ('{x}c', '{x}d', 'explicit')")


def test_forget_deletes_only_the_forgotten_projects_rows_and_backups(client, settings, tmp_path: Path, monkeypatch):
    ids = {}
    for name in ("keep", "gone"):
        (tmp_path / name).mkdir()
        monkeypatch.chdir(tmp_path / name)
        ids[name] = _data(client(["init"]))["id"]
    connection = sqlite3.connect(_store(settings))
    try:
        connection.execute("PRAGMA foreign_keys=ON")
        _owned_by(connection, ids["keep"], "k")
        _owned_by(connection, ids["gone"], "g")
        connection.execute("INSERT INTO blocked_by (card_id, blocks_on_id) VALUES ('kc', 'gi')")
        connection.commit()
    finally:
        connection.close()
    docs = settings.data_dir / "docs"
    docs.mkdir()
    (docs / "kd.md").write_text("kept", encoding="utf-8")
    (docs / "gd.md").write_text("gone", encoding="utf-8")
    _data(client(["forget"]))
    assert (sorted(path.name for path in docs.iterdir()), (docs / "kd.md").read_text(encoding="utf-8")) == (["kd.md"], "kept")
    assert _query(settings, "SELECT root_path FROM projects") == [(str(tmp_path / "keep"),)]
    assert [_query(settings, sql) for sql in (
        "SELECT id FROM entities WHERE id LIKE 'g%'", "SELECT id FROM comments WHERE id LIKE 'g%'",
        "SELECT entity_id FROM tags WHERE entity_id LIKE 'g%'", "SELECT card_id FROM blocked_by WHERE card_id LIKE 'g%'",
        "SELECT src_id FROM refs WHERE src_id LIKE 'g%'",
    )] == [[], [], [], [], []]
    assert sorted(_query(settings, "SELECT card_id, blocks_on_id FROM blocked_by")) == [("kc", "gi"), ("kchild", "ki")]


def test_forgetting_a_nested_project_hands_its_folder_back_to_the_outer_one(client, tmp_path: Path, monkeypatch):
    outer, inner = tmp_path / "outer", tmp_path / "outer" / "inner"
    (inner / "x").mkdir(parents=True)
    monkeypatch.chdir(outer)
    first = _data(client(["init"]))
    monkeypatch.chdir(inner)
    second = _data(client(["init"]))
    monkeypatch.chdir(inner / "x")
    assert (_data(client(["forget", str(inner)])), _data(client(["forget"])), _data(client(["projects"]))) == (second, first, [])


def test_forget_twice_is_not_found_the_second_time(client, repo: Path):
    _data(client(["init"]))
    _data(client(["forget"]))
    assert _error(client(["forget"]))["type"] == "ProjectNotFoundError"


def test_forget_of_a_project_whose_backups_are_missing_succeeds(client, settings, repo: Path):
    project = _data(client(["init"]))
    connection = sqlite3.connect(_store(settings))
    try:
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute(_entity("d1", "document", project["id"]))
        connection.execute(_document("d1", "notes", project["id"]))
        connection.commit()
    finally:
        connection.close()
    assert (_data(client(["forget"])), (settings.data_dir / "docs").exists(), _query(settings, "SELECT id FROM entities")) == (
        project, False, [])
```

(`_entity(id, kind, project)`, `_card(id, parent=None, status="todo")`, `_issue(id)`, `_document(id, stem, project)` and `_error(result)` already exist in this file; the `_error` there asserts exit 1, empty stderr and one stdout line, and answers the `error` object.)

- [ ] **Step 3: Run them to verify they fail**

Run: `timeout 300 uv run pytest -q tests/cli/commands/test_projects.py tests/acceptance/test_projects.py`
Expected: every new test fails (Typer answers `No such command 'forget'`, exit 2); the existing ones pass.

- [ ] **Step 4: Write the command**

Replace `unlit/cli/commands/projects.py` with:

```python
from dataclasses import asdict
from pathlib import Path

import typer

from unlit.cli.dependencies import projects_controller
from unlit.cli.terminal import refuse, render
from unlit.modules.projects.contract import (
    ForgetProject,
    Forgotten,
    InitProject,
    Listed,
    ListProjects,
    NotFound,
    NothingAbove,
    NotRegisteredAt,
    Registered,
    Relinked,
    RelinkProject,
    RootTaken,
)

_Pretty = typer.Option(False, "--pretty", "--human", help="Human-readable output.")
_Name = typer.Option(None, "--name", help="Override the default project name.")
_Relink = typer.Option(
    None,
    "--relink",
    metavar="OLD-ROOT-OR-ID",
    help="Point an existing project (by id or old root path) at the current directory instead of registering a new one, "
    "e.g. after moving the repo.",
)
_ForgetPath = typer.Argument(
    None, help="Root path of the project to forget, matched exactly (defaults to the project the current directory belongs to)."
)
_ForgetId = typer.Option(None, "--project", help="Id of the project to forget (see `unlit projects`), e.g. one whose directory is gone.")


def init(ctx: typer.Context, name: str | None = _Name, relink: str | None = _Relink, pretty: bool = _Pretty) -> None:
    """Register the current directory as an unlit project."""
    if relink is not None:
        _relink(ctx, relink, name, pretty)
        return
    match projects_controller(ctx).init(InitProject(Path.cwd(), name)):
        case Registered(project):
            render(asdict(project), pretty=pretty)


def _relink(ctx: typer.Context, ref: str, name: str | None, pretty: bool) -> None:
    match projects_controller(ctx).relink(RelinkProject(Path.cwd(), ref, name)):
        case Relinked(project):
            render(asdict(project), pretty=pretty)
        case NotFound(missing):
            refuse("ProjectNotFoundError", f"no project with id or root path {missing}; see `unlit projects`", pretty=pretty)
        case RootTaken(root, other):
            refuse("ProjectAlreadyExistsError", f"{root} is already the root of project {other.name} ({other.id})", pretty=pretty)


def projects(ctx: typer.Context, pretty: bool = _Pretty) -> None:
    """List all registered projects."""
    match projects_controller(ctx).list_projects(ListProjects()):
        case Listed(found):
            render([asdict(project) for project in found], pretty=pretty)


def forget(ctx: typer.Context, path: Path | None = _ForgetPath, project_id: str | None = _ForgetId, pretty: bool = _Pretty) -> None:
    """Un-register a project and delete its stored data. Forgets the current project unless a path or --project
    is given."""
    if path is not None and project_id is not None:
        refuse("UsageError", "give either a path or --project, not both", pretty=pretty)
    match projects_controller(ctx).forget(ForgetProject(Path.cwd().resolve(), path, project_id)):
        case Forgotten(project):
            render(asdict(project), pretty=pretty)
        case NotFound(missing):
            refuse("ProjectNotFoundError", f"no project with id {missing}; see `unlit projects`", pretty=pretty)
        case NotRegisteredAt(root):
            refuse("ProjectNotFoundError", f"no registered project at {root}", pretty=pretty)
        case NothingAbove(start):
            refuse("ProjectNotFoundError", f"no registered project at or above {start}; run `unlit init` there", pretty=pretty)


def register(cli: typer.Typer) -> None:
    """Add `init`, `projects` and `forget` to `cli` as top-level commands."""
    cli.command()(init)
    cli.command()(projects)
    cli.command()(forget)
```

(The both-given check runs before `Path.cwd()` and before the controller, so the store is never opened: `SqliteClient` creates the file only on `connect()`.)

- [ ] **Step 5: Run the tests, then all three gates**

Run: `timeout 300 uv run pytest -q tests/cli/commands/test_projects.py tests/acceptance/test_projects.py`
Expected: all pass.

Run: `timeout 300 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all tests pass (355), `All checks passed!`, `OK: no violations` with no `strict:` finding.

- [ ] **Step 6: Commit**

```bash
git add unlit/cli/commands/projects.py tests/cli/commands/test_projects.py tests/acceptance/test_projects.py
git commit -m "feat: unlit forget, by path, by id or the current project, answering as brd does"
```

---

## Task 3: `unlit purge`

**Files:**
- Modify: `unlit/platform/sql/client.py` (add `peek`, `_newest`; `_migrate` uses `_newest`)
- Modify: `unlit/platform/files.py` (add `import shutil`, `delete_tree`)
- Create: `unlit/modules/projects/adapters/local_data_folder.py`
- Create: `tests/modules/projects/adapters/test_local_data_folder.py`
- Create: `unlit/modules/projects/application/ports/data_folder.py`
- Create: `tests/fakes/fake_data_folder.py`
- Modify: `unlit/modules/projects/application/services/project_service.py` (import, constructor, two methods)
- Modify: `unlit/modules/projects/contract/commands.py`, `results.py` (append), `__init__.py` (whole file shown)
- Modify: `unlit/modules/projects/application/controller.py` (imports, two methods)
- Modify: `tests/modules/projects/application/helpers.py` (whole file shown)
- Modify: `unlit/bootstrap/app.py`
- Create: `tests/modules/projects/application/test_count_projects.py`, `tests/modules/projects/application/test_purge_data.py`
- Modify: `unlit/cli/commands/projects.py` (imports, `_Yes`, `purge`, `register`)
- Modify: `tests/cli/commands/test_projects.py` (imports, append tests)
- Modify: `tests/acceptance/conftest.py` (`input`)
- Modify: `tests/acceptance/test_projects.py` (append tests)

**Interfaces:**
- Consumes: from Task 1, `ProjectService(repo, clock, ids, backups)`, `LocalDocumentBackups`, `LocalFiles`, the `controller(...)` helper; from Task 2, `unlit/cli/commands/projects.py` as Task 2 left it; `SqliteClient`'s private `_version(connection)` and `_BUSY_TIMEOUT` in `unlit/platform/sql/client.py`.
- Produces:
  - `SqliteClient.peek() -> ContextManager[sqlite3.Connection | None]`; `LocalFiles.delete_tree(path: Path) -> None`
  - `DataFolder.registered() -> int | None`, `DataFolder.erase() -> None`; `LocalDataFolder(store: SqliteClient, files: LocalFiles, folder: Path)`
  - `FakeDataFolder(registered: int | None = 0)`
  - `ProjectService(repo, clock, ids, backups, folder: DataFolder)`; `.registered_count() -> int`; `.purge() -> int`
  - `CountProjects()`, `PurgeData()`, `Counted(count: int)`, `CountProjectsResult = Counted`, `Purged(projects_removed: int)`, `PurgeDataResult = Purged`
  - `ProjectsController.count_projects(cmd: CountProjects) -> CountProjectsResult`, `.purge(cmd: PurgeData) -> PurgeDataResult`
  - `controller(..., folder: FakeDataFolder | None = None)`; acceptance `client(args, input=None)`

- [ ] **Step 1: Write the failing adapter tests of the data folder**

Run `uv run xarch where tests/modules/projects/adapters/test_local_data_folder.py`. Create it:

```python
import sqlite3
from pathlib import Path

from unlit.modules.projects.adapters.local_data_folder import LocalDataFolder
from unlit.platform.files import LocalFiles
from unlit.platform.sql.client import Migration, SqliteClient
from unlit.platform.sql.tables.projects import PROJECTS


def _folder(folder: Path) -> LocalDataFolder:
    return LocalDataFolder(SqliteClient(folder / "unlit.db", (Migration(1, PROJECTS),)), LocalFiles(), folder)


def _write(path: Path, *statements: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    try:
        for statement in statements:
            connection.execute(statement)
        connection.commit()
    finally:
        connection.close()


def _plain(path: Path, sql: str) -> list[tuple]:
    connection = sqlite3.connect(path)
    try:
        return connection.execute(sql).fetchall()
    finally:
        connection.close()


def _project(id: str, root: str) -> str:
    return f"INSERT INTO projects (id, name, root_path, created_at) VALUES ('{id}', 'n', '{root}', 'now')"


def test_no_folder_counts_none_and_creates_nothing(tmp_path: Path):
    assert (_folder(tmp_path / "data").registered(), (tmp_path / "data").exists()) == (None, False)


def test_a_folder_without_a_store_counts_none_and_creates_no_store(tmp_path: Path):
    (tmp_path / "data").mkdir()
    assert (_folder(tmp_path / "data").registered(), list((tmp_path / "data").iterdir())) == (None, [])


def test_a_migrated_store_counts_its_projects(tmp_path: Path):
    _write(tmp_path / "data" / "unlit.db", *PROJECTS, _project("a", "/r/a"), _project("b", "/r/b"), "PRAGMA user_version = 1")
    assert _folder(tmp_path / "data").registered() == 2


def test_an_empty_migrated_store_counts_zero(tmp_path: Path):
    _write(tmp_path / "data" / "unlit.db", *PROJECTS, "PRAGMA user_version = 1")
    assert _folder(tmp_path / "data").registered() == 0


def test_a_store_at_the_newest_version_without_a_projects_table_counts_zero(tmp_path: Path):
    _write(tmp_path / "data" / "unlit.db", "PRAGMA user_version = 1")
    assert _folder(tmp_path / "data").registered() == 0


def test_a_store_behind_the_newest_version_counts_none_and_is_not_migrated(tmp_path: Path):
    path = tmp_path / "data" / "unlit.db"
    _write(path, *PROJECTS, _project("a", "/r/a"))
    assert (_folder(tmp_path / "data").registered(), _plain(path, "PRAGMA user_version"),
            _plain(path, "SELECT name FROM sqlite_master WHERE type = 'table'")) == (None, [(0,)], [("projects",)])


def test_a_store_that_is_not_sqlite_counts_none(tmp_path: Path):
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "unlit.db").write_bytes(b"this is not a database\n" * 64)
    assert _folder(tmp_path / "data").registered() is None


def test_counting_leaves_the_journal_mode_as_it_was(tmp_path: Path):
    path = tmp_path / "data" / "unlit.db"
    _write(path, *PROJECTS, "PRAGMA user_version = 1")
    _folder(tmp_path / "data").registered()
    assert _plain(path, "PRAGMA journal_mode") == [("delete",)]


def test_erase_removes_the_folder_and_everything_in_it(tmp_path: Path):
    folder = tmp_path / "data"
    (folder / "docs").mkdir(parents=True)
    for name in ("unlit.db", "unlit.db-wal", "unlit.db-shm", "docs/d1.md"):
        (folder / name).write_bytes(b"x")
    _folder(folder).erase()
    assert (folder.exists(), tmp_path.exists()) == (False, True)


def test_erase_of_an_absent_folder_does_nothing(tmp_path: Path):
    _folder(tmp_path / "data").erase()
    assert list(tmp_path.iterdir()) == []
```

- [ ] **Step 2: Run them to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/projects/adapters/test_local_data_folder.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.projects.adapters.local_data_folder'`.

- [ ] **Step 3: Write `peek`, `delete_tree` and the adapter**

In `unlit/platform/sql/client.py`, insert after the `connect` method (after its `connection.close()`, before `def _open`):

```python

    @contextmanager
    def peek(self) -> Iterator[sqlite3.Connection | None]:
        """A connection to the file as it is, or `None` when the file is missing or behind the newest migration.

        Nothing is created, migrated or switched to WAL. The connection has foreign keys on and reads rows by column
        name, and is closed on exit, whatever happened. A file that is not SQLite raises `sqlite3.DatabaseError`.
        """
        if not self._path.is_file():
            yield None
            return
        connection = sqlite3.connect(self._path, timeout=_BUSY_TIMEOUT)
        try:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys=ON")
            yield connection if _version(connection) >= self._newest() else None
        finally:
            connection.close()

    def _newest(self) -> int:
        return max((migration.version for migration in self._migrations), default=0)
```

and in `_migrate`, replace its first line

```python
        newest = max((migration.version for migration in self._migrations), default=0)
```

with

```python
        newest = self._newest()
```

In `unlit/platform/files.py`, make the first line `import shutil` (above `from pathlib import Path`), and append to the class after `delete`:

```python

    def delete_tree(self, path: Path) -> None:
        """Remove the folder at `path` and everything in it; a folder already missing is not an error."""
        try:
            shutil.rmtree(path)
        except FileNotFoundError:
            pass
```

Run `uv run xarch where unlit/modules/projects/adapters/local_data_folder.py`. Create it:

```python
import sqlite3
from pathlib import Path

from unlit.platform.files import LocalFiles
from unlit.platform.sql.client import SqliteClient


class LocalDataFolder:
    def __init__(self, store: SqliteClient, files: LocalFiles, folder: Path) -> None:
        self._store = store
        self._files = files
        self._folder = folder

    def registered(self) -> int | None:
        try:
            with self._store.peek() as connection:
                if connection is None:
                    return None
                if connection.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'projects'").fetchone() is None:
                    return 0
                return connection.execute("SELECT COUNT(DISTINCT root_path) FROM projects").fetchone()[0]
        except sqlite3.DatabaseError:
            return None

    def erase(self) -> None:
        self._files.delete_tree(self._folder)
```

- [ ] **Step 4: Run them to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/projects/adapters`
Expected: all pass (the 10 new ones and every earlier adapter test, `connect()` unchanged).

- [ ] **Step 5: Write the failing use-case tables**

Run `uv run xarch where tests/modules/projects/application/test_count_projects.py` and the same for `test_purge_data.py` (integration tier). Create `tests/modules/projects/application/test_count_projects.py`:

```python
"""Use case: count the registered projects before a purge."""
import pytest

from tests.fakes.fake_data_folder import FakeDataFolder
from tests.modules.projects.application.helpers import controller
from unlit.modules.projects.contract import Counted, CountProjects


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"folder": FakeDataFolder(2)}, CountProjects(), Counted(2), id="the registered roots are counted"),
    pytest.param({"folder": FakeDataFolder(0)}, CountProjects(), Counted(0), id="a store with no project counts none"),
    pytest.param({"folder": FakeDataFolder(None)}, CountProjects(), Counted(0),
                 id="no store, one behind the newest version or one unreadable counts none (brd master.py:225-237)"),
])
def test_count_projects(given, when, then):
    assert controller(**given).count_projects(when) == then
```

Create `tests/modules/projects/application/test_purge_data.py`:

```python
"""Use case: delete every project's data."""
import pytest

from tests.fakes.fake_data_folder import FakeDataFolder
from tests.modules.projects.application.helpers import controller
from unlit.modules.projects.contract import Counted, CountProjects, Purged, PurgeData


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"folder": FakeDataFolder(2)}, PurgeData(), Purged(2),
                 id="a purge answers how many were registered (brd test_master.py:171)"),
    pytest.param({"folder": FakeDataFolder(0)}, PurgeData(), Purged(0),
                 id="a purge of an empty store answers none (brd test_master.py:187)"),
    pytest.param({"folder": FakeDataFolder(None)}, PurgeData(), Purged(0), id="a purge with no readable store answers none"),
])
def test_purge_data(given, when, then):
    assert controller(**given).purge(when) == then


def test_after_a_purge_nothing_is_counted():
    projects = controller(folder=FakeDataFolder(2))
    projects.purge(PurgeData())
    assert projects.count_projects(CountProjects()) == Counted(0)
```

- [ ] **Step 6: Run them to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/projects/application/test_count_projects.py tests/modules/projects/application/test_purge_data.py`
Expected: collection errors, `ModuleNotFoundError: No module named 'tests.fakes.fake_data_folder'`.

- [ ] **Step 7: Write the port, the fake, the service, the contract, the controller, the helper and the wiring**

Run `uv run xarch where unlit/modules/projects/application/ports/data_folder.py`. Create it:

```python
from typing import Protocol


class DataFolder(Protocol):
    def registered(self) -> int | None:
        """The number of distinct registered roots, read from the store without creating or migrating it; `None` when
        there is no store, it is behind the newest version or it cannot be read, `0` when it has no projects table."""
        ...

    def erase(self) -> None:
        """Delete the whole data folder and everything in it; a folder already missing is not an error."""
        ...
```

Run `uv run xarch where tests/fakes/fake_data_folder.py`. Create it:

```python
class FakeDataFolder:
    def __init__(self, registered: int | None = 0) -> None:
        self._registered = registered

    def registered(self) -> int | None:
        return self._registered

    def erase(self) -> None:
        self._registered = None
```

In `unlit/modules/projects/application/services/project_service.py`:
- before `from unlit.modules.projects.application.ports.document_backups import DocumentBackups` add
  `from unlit.modules.projects.application.ports.data_folder import DataFolder`;
- replace the constructor with:

```python
    def __init__(self, repo: ProjectRepo, clock: Clock, ids: IdSource, backups: DocumentBackups, folder: DataFolder) -> None:
        self._repo = repo
        self._clock = clock
        self._ids = ids
        self._backups = backups
        self._folder = folder
```

- insert before `def _target`:

```python
    def registered_count(self) -> int:
        return self._folder.registered() or 0

    def purge(self) -> int:
        count = self.registered_count()
        self._folder.erase()
        return count

```

Append to `unlit/modules/projects/contract/commands.py`:

```python


@dataclass(frozen=True)
class CountProjects:
    pass


@dataclass(frozen=True)
class PurgeData:
    pass
```

Append to `unlit/modules/projects/contract/results.py`:

```python


@dataclass(frozen=True)
class Counted:
    count: int


CountProjectsResult = Counted


@dataclass(frozen=True)
class Purged:
    projects_removed: int


PurgeDataResult = Purged
```

Replace `unlit/modules/projects/contract/__init__.py` with:

```python
from unlit.modules.projects.contract.commands import CountProjects, ForgetProject, InitProject, ListProjects, PurgeData, RelinkProject
from unlit.modules.projects.contract.results import (
    Counted,
    CountProjectsResult,
    ForgetProjectResult,
    Forgotten,
    InitProjectResult,
    Listed,
    ListProjectsResult,
    NotFound,
    NothingAbove,
    NotRegisteredAt,
    Purged,
    PurgeDataResult,
    Registered,
    Relinked,
    RelinkProjectResult,
    RootTaken,
)
from unlit.modules.projects.domain.published import Project

__all__ = [
    "InitProject",
    "ListProjects",
    "RelinkProject",
    "ForgetProject",
    "CountProjects",
    "PurgeData",
    "Registered",
    "InitProjectResult",
    "Listed",
    "ListProjectsResult",
    "Relinked",
    "NotFound",
    "RootTaken",
    "RelinkProjectResult",
    "Forgotten",
    "NotRegisteredAt",
    "NothingAbove",
    "ForgetProjectResult",
    "Counted",
    "CountProjectsResult",
    "Purged",
    "PurgeDataResult",
    "Project",
]
```

In `unlit/modules/projects/application/controller.py`, the contract import list becomes (sorted as ruff wants):

```python
from unlit.modules.projects.contract import (
    Counted,
    CountProjects,
    CountProjectsResult,
    ForgetProject,
    ForgetProjectResult,
    Forgotten,
    InitProject,
    InitProjectResult,
    Listed,
    ListProjects,
    ListProjectsResult,
    NotFound,
    NothingAbove,
    NotRegisteredAt,
    Purged,
    PurgeData,
    PurgeDataResult,
    Registered,
    Relinked,
    RelinkProject,
    RelinkProjectResult,
    RootTaken,
)
```

and append to the class:

```python

    def count_projects(self, cmd: CountProjects) -> CountProjectsResult:
        return Counted(self._service.registered_count())

    def purge(self, cmd: PurgeData) -> PurgeDataResult:
        return Purged(self._service.purge())
```

Replace `tests/modules/projects/application/helpers.py` with:

```python
from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime
from unittest.mock import Mock
from uuid import UUID

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_data_folder import FakeDataFolder
from tests.fakes.fake_id_source import FakeIdSource
from tests.fakes.fake_project_repo import FakeProjectRepo
from tests.modules.projects.builders import AN_ID, NOW
from unlit.modules.projects.application.controller import ProjectsController
from unlit.modules.projects.application.ports.document_backups import DocumentBackups
from unlit.modules.projects.application.services.project_service import ProjectService
from unlit.modules.projects.domain.published import Project


def controller(
    projects: Iterable[Project] = (),
    now: datetime = NOW,
    ids: tuple[UUID, ...] = (AN_ID,),
    documents: Mapping[str, Sequence[str]] | None = None,
    backups: DocumentBackups | None = None,
    folder: FakeDataFolder | None = None,
) -> ProjectsController:
    service = ProjectService(FakeProjectRepo(projects, documents), FakeClock(now), FakeIdSource(*ids),
                             backups or Mock(spec=DocumentBackups), folder or FakeDataFolder())
    return ProjectsController(service)
```

In `unlit/bootstrap/app.py`, after `from unlit.modules.projects.adapters.db_project_repo import DbProjectRepo` add

```python
from unlit.modules.projects.adapters.local_data_folder import LocalDataFolder
```

and replace

```python
    projects = ProjectsController(ProjectService(DbProjectRepo(store), SystemClock(), RandomIds(), backups))
```

with

```python
    folder = LocalDataFolder(store, files, settings.data_dir)
    projects = ProjectsController(ProjectService(DbProjectRepo(store), SystemClock(), RandomIds(), backups, folder))
```

- [ ] **Step 8: Run the module's tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules`
Expected: all pass.

- [ ] **Step 9: Write the failing rendering and acceptance tests**

In `tests/cli/commands/test_projects.py`, add `Counted,` as the first name and `Purged,` after `Project,` in the `from unlit.modules.projects.contract import (...)` block, then append:

```python


QUESTION = "Delete all unlit data for 3 project(s)? This cannot be undone. [y/N]: "
CANCELLED = "Purge cancelled."


def _purging() -> Mock:
    return Mock(count_projects=lambda cmd: Counted(3), purge=lambda cmd: Purged(3))


@pytest.mark.parametrize("args, typed, shown", [
    pytest.param(["purge", "--yes"], None, _json({"projects_removed": 3}), id="with --yes the purge is one JSON line and no question"),
    pytest.param(["purge", "--yes", "--pretty"], None, "{'projects_removed': 3}\n", id="with --yes pretty is the Python text"),
    pytest.param(["purge"], "y\n", QUESTION + "y\n" + _json({"projects_removed": 3}), id="a yes at the question purges"),
])
def test_purge(client, args, typed, shown):
    assert client(projects=_purging())(args, input=typed).output == shown


@pytest.mark.parametrize("args, typed, shown", [
    pytest.param(["purge"], "n\n", QUESTION + "n\n" + _error("Aborted", CANCELLED), id="a no at the question is the abort envelope"),
    pytest.param(["purge"], "\n", QUESTION + "\n" + _error("Aborted", CANCELLED), id="an empty answer is a no"),
    pytest.param(["purge", "--pretty"], "n\n", QUESTION + "n\n" + f"Error (Aborted): {CANCELLED}\n", id="a no pretty is the error line"),
])
def test_purge_declined_does_not_purge(client, args, typed, shown):
    answer = _purging()
    answer.purge = Mock()
    assert client(projects=answer)(args, input=typed).output == shown
    answer.purge.assert_not_called()


def test_purge_help_explains_yes(client):
    shown = " ".join(_plain(client()(["purge", "--help"]).output).replace("│", " ").split())
    texts = ("Delete ALL unlit data for every project. Cannot be undone.", "Skip the confirmation prompt.")
    assert ("--yes" in shown, [text in shown for text in texts]) == (True, [True, True])
```

(`CliRunner` echoes the typed line after the prompt, which is why `"y\n"` follows `QUESTION` in the output.)

In `tests/acceptance/conftest.py`, replace

```python
    def run(args: list[str]):
        return CliRunner().invoke(app.cli, args, obj=app)
```

with

```python
    def run(args: list[str], input: str | None = None):
        return CliRunner().invoke(app.cli, args, obj=app, input=input)
```

Append to `tests/acceptance/test_projects.py`:

```python


def _last(result) -> dict:
    return json.loads(result.stdout.splitlines()[-1])


def test_purge_declined_exits_1_and_keeps_the_projects(client, repo: Path):
    project = _data(client(["init"]))
    result = client(["purge"], input="n\n")
    assert (result.exit_code, _last(result), _data(client(["projects"]))) == (
        1, {"ok": False, "error": {"type": "Aborted", "message": "Purge cancelled."}}, [project])


def test_purge_confirmed_removes_the_data_folder(client, settings, repo: Path):
    _data(client(["init"]))
    result = client(["purge"], input="y\n")
    assert (result.exit_code, _last(result), settings.data_dir.exists()) == (0, {"ok": True, "data": {"projects_removed": 1}}, False)


def test_purge_with_yes_asks_nothing_and_removes_the_data_folder(client, settings, repo: Path):
    _data(client(["init"]))
    (settings.data_dir / "docs").mkdir()
    (settings.data_dir / "docs" / "d1.md").write_text("backup", encoding="utf-8")
    assert (_data(client(["purge", "--yes"])), settings.data_dir.exists()) == ({"projects_removed": 1}, False)


def test_purge_with_no_data_folder_answers_zero_and_creates_nothing(client, settings, repo: Path):
    assert (_data(client(["purge", "--yes"])), settings.data_dir.exists()) == ({"projects_removed": 0}, False)


def test_purge_of_a_store_that_is_not_sqlite_answers_zero_and_removes_it(client, settings, repo: Path):
    settings.data_dir.mkdir(parents=True)
    _store(settings).write_bytes(b"this is not a database\n" * 64)
    assert (_data(client(["purge", "--yes"])), settings.data_dir.exists()) == ({"projects_removed": 0}, False)


def test_purge_of_a_store_behind_the_newest_version_counts_zero_and_does_not_migrate_it(client, settings, repo: Path):
    settings.data_dir.mkdir(parents=True)
    connection = sqlite3.connect(_store(settings))
    try:
        connection.execute("CREATE TABLE projects (id TEXT PRIMARY KEY NOT NULL, name TEXT NOT NULL, root_path TEXT NOT NULL UNIQUE, "
                           "created_at TEXT NOT NULL)")
        connection.execute("INSERT INTO projects (id, name, root_path, created_at) VALUES ('p1', 'one', '/p1', 'now')")
        connection.commit()
    finally:
        connection.close()
    result = client(["purge"], input="n\n")
    assert (result.exit_code, "Delete all unlit data for 0 project(s)?" in result.stdout, _query(settings, "PRAGMA user_version")) == (
        1, True, [(0,)])


def test_purge_with_yes_pretty_is_the_python_text(client, repo: Path):
    _data(client(["init"]))
    result = client(["purge", "--yes", "--pretty"])
    assert (result.exit_code, result.stdout) == (0, "{'projects_removed': 1}\n")


def test_purge_twice_answers_zero_the_second_time_and_leaves_no_folder(client, settings, repo: Path):
    _data(client(["init"]))
    _data(client(["purge", "--yes"]))
    assert (_data(client(["purge", "--yes"])), settings.data_dir.exists()) == ({"projects_removed": 0}, False)


def test_init_after_a_purge_starts_a_fresh_store(client, settings, repo: Path):
    first = _data(client(["init"]))
    _data(client(["purge", "--yes"]))
    second = _data(client(["init"]))
    assert (second["id"] != first["id"], _data(client(["projects"])), _query(settings, "PRAGMA user_version")) == (True, [second], [(1,)])
```

- [ ] **Step 10: Run them to verify they fail**

Run: `timeout 300 uv run pytest -q tests/cli/commands/test_projects.py tests/acceptance/test_projects.py`
Expected: every new `purge` test fails (`No such command 'purge'`); the rest pass.

- [ ] **Step 11: Write the command**

In `unlit/cli/commands/projects.py`:
- in the contract import block add `Counted,` and `CountProjects,` as the first two names, and `Purged,` and `PurgeData,` after `NotRegisteredAt,`;
- after the `_ForgetId = ...` line add

```python
_Yes = typer.Option(False, "--yes", help="Skip the confirmation prompt.")
```

- replace `register` with:

```python
def purge(ctx: typer.Context, yes: bool = _Yes, pretty: bool = _Pretty) -> None:
    """Delete ALL unlit data for every project. Cannot be undone."""
    controller = projects_controller(ctx)
    match controller.count_projects(CountProjects()):
        case Counted(count):
            if not yes and not typer.confirm(f"Delete all unlit data for {count} project(s)? This cannot be undone."):
                refuse("Aborted", "Purge cancelled.", pretty=pretty)
    match controller.purge(PurgeData()):
        case Purged(removed):
            render({"projects_removed": removed}, pretty=pretty)


def register(cli: typer.Typer) -> None:
    """Add `init`, `projects`, `forget` and `purge` to `cli` as top-level commands."""
    cli.command()(init)
    cli.command()(projects)
    cli.command()(forget)
    cli.command()(purge)
```

(End of input at the prompt raises Typer's own abort — `Aborted.` on stderr, exit 1 — which nothing catches, as the spec asks.)

- [ ] **Step 12: Run the tests, then all three gates**

Run: `timeout 300 uv run pytest -q tests/cli/commands/test_projects.py tests/acceptance/test_projects.py`
Expected: all pass.

Run: `timeout 300 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all tests pass (388), `All checks passed!`, `OK: no violations` with no `strict:` finding.

- [ ] **Step 13: Commit**

```bash
git add unlit tests
git commit -m "feat: unlit purge, counting without migrating, as brd does"
```

---

## Self-review against the spec

- Outcome 1 (errors): Task 1 Step 15. Outcome 2 (`candidate_roots`, `PurePath`, the spec's four rows): Task 1 Steps 1-4. Outcome 3 (ports): `ProjectRepo.by_id`/`deepest`/`forget` Task 1 Step 7; `DocumentBackups` Task 1 Step 15; `DataFolder` Task 3 Step 7. Outcome 4 (platform): `delete` Task 1 Step 11; `peek`, `delete_tree` Task 3 Step 3. Outcome 5 (adapters, bound parameters, `BEGIN IMMEDIATE` + rollback, `LocalDocumentBackups`, `LocalDataFolder` with `DatabaseError` → `None`): Task 1 Steps 7, 11; Task 3 Step 3. Outcome 6 (service `current`, `forget`, `registered_count` = `registered() or 0`, `purge`): Task 1 Step 15, Task 3 Step 7. Outcome 7 (contract, `__all__`): Task 1 Step 15, Task 3 Step 7. Outcome 8 (controller): same steps. Outcome 9 (CLI, both-given check before the controller and before `Path.cwd()`, literals, `register` order and docstring): Task 2 Step 4, Task 3 Step 11. Outcome 10 (wiring, shared `LocalFiles`): Task 1 Step 15, Task 3 Step 7. Outcome 11 (fakes, helper): Task 1 Step 15, Task 3 Step 7.
- Tests: unit table (4 rows); forget table (the spec's 17 rows) plus listing after forget, the nested hand-back, each refusal leaving the projects and calling no `discard`, and one `discard(("d1", "d2"))`; count (3 rows) and purge (3 rows + count after purge); adapter tests for `by_id` (hit, unknown, root as id), `deepest` (exact, longest in both orders, `()`, prefix, `%`/`_`, `/`), reads write nothing and leave no transaction, `forget` cascade, foreign edges kept, unknown id; backups adapter (four cases); data-folder adapter (no folder, no file, 2, 0, no table, behind, random bytes, erase, erase absent; plus journal mode untouched); rendering (forget: each result JSON/pretty, usage error with no controller call, sent commands incl. `--project ""`, help; purge: `--yes` JSON/pretty, `y`, `n`, empty line, pretty decline, help); acceptance (every bullet of the spec's acceptance list).
- Error paths table: every row has a test except a locked store, a failing migration, a gone cwd and permission errors while deleting, which propagate uncaught as in 02.2.1; end of input at the prompt is Typer's own behaviour, untested as in `brd`.
- Not ported: as the spec lists.
- Placeholders: none; every code step shows the code.
- Types: `ForgetProject(cwd, path, project_id)`; `NotRegisteredAt.root_path`, `NothingAbove.start`, `NotFound.ref`; `Counted.count`, `Purged.projects_removed`; `ProjectService(repo, clock, ids, backups[, folder])`; `controller(..., documents, backups[, folder])` — the same names in every task.
- Every code block was run in a scratch worktree at `07d619c`; the gates were clean after each task.
<!-- task-pipeline: validated -->
