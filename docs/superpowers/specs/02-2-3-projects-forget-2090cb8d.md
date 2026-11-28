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
