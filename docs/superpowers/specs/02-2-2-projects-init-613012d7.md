# 02.2.2 projects: `init --relink` — spec

Card `613012d7`, story 2 (Projects) of phase 02, second subtask, blocked by `1fa70f57` (02.2.1, present at `98a9028`).
Parent design: `docs/superpowers/specs/2026-11-28-phase-02-board-design.md` (cited as *design*, by line). Previous
subtask's spec: `docs/superpowers/specs/02-2-1-projects-init-1fa70f57.md` (cited as *02.2.1*, by line). Source ported:
`/home/mtts/Code/brd` at `b2635ed`, read-only (cited as `brd:<file>:<line>`).

## Intent

`unlit init --relink OLD-ROOT-OR-ID [--name NAME]` points an existing project at the working directory, as
`brd init --relink` does, for example after the repository folder was moved or renamed. The reference is a project id
or the project's old root path (absolute, or relative to the working directory). The project keeps its id, its
`created_at` and everything it owns; its `root_path` becomes the working directory; its name changes only when a
non-empty `--name` is given. An unknown reference answers `ProjectNotFoundError`; a working directory that is already
another project's root answers `ProjectAlreadyExistsError`. Both are this repository's first board errors, so this
card also brings the board-style error rendering (`{"ok": false, "error": {...}}` / `Error (Type): message`, exit 1).

## Inherited constraints

| Constraint | Source |
|---|---|
| Rewrite into the rings, not a copy; `brd`'s tests ported as scenarios | design l. 32-35, 81 |
| Same JSON envelope, field names, `error.type`, exit codes, `--pretty` text; ids and timestamps compared by shape | design l. 20-22, 153-157 |
| Errors are one JSON line on stdout; `error.type` is `brd`'s error class name; exit 0 or 1 | design l. 153-155 |
| Agent-facing text says `unlit` where `brd`'s says `brd` | design l. 156-157; 02.2.1 l. 57-58 |
| `init` (with `--relink`) belongs to story 2 | design l. 178-179 |
| `BEGIN IMMEDIATE` for writes that must not interleave | design l. 113-115 |
| The working directory is read in `cli/` and passed in | design l. 120-121 |
| No SQL outside `adapters/` and `platform/`; no cwd/environment read outside `cli/`, `bootstrap/`, `platform/` | design l. 60-61 |
| No loosening, no baseline, no edit of `tests/architecture/test_rules.py` or the profile | design l. 58-59; `AGENTS.md` |
| The three gates pass with this subtask alone; it is a vertical slice | design l. 67-71 |
| No `#` comments in `unlit/` or `tests/`; docstrings state a contract only | design l. 65-66; card |
| No new runtime dependency; stdlib `sqlite3` | design l. 72-73 |
| Use case = one Given/When/Then table over the controller with fakes, a row per `Result` variant; adapters tested on a real SQLite file; each command has rendering and acceptance tests | design l. 161-167 |
| A `brd` scenario with no place here is listed as not ported, with the reason | design l. 168-169 |
| The atomic step sits behind the repo port, not in the service as read-then-write | 02.2.1 l. 256-260, 470-472 |
| The brd error renderer is built by the first card whose command fails, i.e. this one; `show`/`fail` stay unchanged for `profile` | 02.2.1 l. 454, 457; l. 287-288 |
| Do not push, do not run `uv tool install`, do not touch `~/.local` | card |

## Behaviour ported from `brd`

`brd:src/brd/cli/project.py:17-39`, `brd:src/brd/master.py:106-139`, `brd:src/brd/db.py:540-566`,
`brd:src/brd/output.py:9-10,32-49`, `brd:src/brd/cli/_app.py:69-71`.

### The option

- `init` gains `--relink`, a string option with metavar `OLD-ROOT-OR-ID` and help text, verbatim:
  `Point an existing project (by id or old root path) at the current directory instead of registering a new one, e.g.
  after moving the repo.` Options appear in the order `--name`, `--relink`, `--pretty`/`--human`.
- The branch is `relink is not None`: `--relink ""` takes the relink path (and is not found, below); without
  `--relink`, `init` behaves exactly as 02.2.1 states.
- `--relink` given with no value is Typer's usage error, exit 2 (not an envelope).
- `--relink` never registers a new project.

### Finding the project

One atomic step: lookup and update see one state of `projects` (`brd` wraps both in `BEGIN IMMEDIATE` and rolls back
on any error).

1. A project whose `id` equals the reference exactly is the target.
2. Otherwise, only when the reference is non-empty, the old root is `os.path.normpath(os.path.join(cwd, ref))`, and
   the project whose `root_path` equals it exactly is the target. Not `resolve()`/`realpath`: symlinks are not
   followed and the old folder may no longer exist. So `{old}`, `{old}/`, `{old}/./`, `{old}/../old` and, from a
   sibling folder, `../old` all name the same project.
3. An empty reference matches nothing (it would normalise to the working directory itself), even when the working
   directory is registered.
4. No target: `ProjectNotFoundError`, with the message below (both backticks around `unlit projects` are part of it,
   there is no final period), where `{ref}` is the reference as typed (not normalised). Nothing is written.

   ```python
   f"no project with id or root path {ref}; see `unlit projects`"
   ```

Not-found is decided before any conflict check.

### Moving it

- The target's `root_path` becomes `str(cwd)`; its name becomes `--name` when given and non-empty, else it stays
  (`name or None`, then `COALESCE`). So `--name ""` keeps the old name — unlike plain `init`, where `""` falls back to
  the folder name. `id` and `created_at` never change; rows owned by the project (`entities.project_id`) are untouched.
- Relinking a project to the root it already has succeeds and changes nothing (except the name, when one is given).
- Relinking into a folder inside another project's root is allowed: the relinked project becomes nested.
- When `str(cwd)` is already the `root_path` of a different project: `ProjectAlreadyExistsError`, message
  `{cwd} is already the root of project {other.name} ({other.id})`. Nothing is written; the store stays writable.
- The answer is the target as stored after the update.

### Output

- Success: exactly the plain `init` answer (02.2.1 l. 71-73, 85-88): one line `{"ok": true, "data": {"id", "name",
  "root_path", "created_at"}}`, or with `--pretty`/`--human` the Python `str()` of that dict; exit 0.
- Failure: one line on stdout, `json.dumps({"ok": False, "error": {"type": T, "message": M}})` with `json.dumps`
  defaults (non-ASCII escaped), keys `ok`, `error` and inside it `type`, `message`, in that order; with
  `--pretty`/`--human` the text `Error ({T}): {M}` and a newline; exit 1; nothing on stderr. `T` is
  `ProjectNotFoundError` or `ProjectAlreadyExistsError`.

## Required outcome

Run `uv run xarch where <path>` before creating each file. Names below are the spec's; the planner may refine them
within the naming table of `docs/project/architecture.md`.

### 1. Domain errors — `unlit/modules/projects/domain/errors.py` (new)

- `ProjectNotFound(ref: str)`, holding `ref`.
- `ProjectRootTaken(root_path: str, other: Project)`, holding both.
- Plain `Exception` subclasses holding their values as attributes, as `unlit/modules/profile/domain/errors.py` does.
  (`xarch where` mentions `kernel/` bases; none exists and none is needed for this card.)

### 2. The old-root rule — `unlit/modules/projects/application/logic/old_root.py` (new)

- `old_root(root: str, ref: str) -> str | None`: `None` for an empty `ref`, else
  `os.path.normpath(os.path.join(root, ref))`. Pure; `os.path.normpath`/`join` are not in the part's `never` list
  (checked: `xarch check` accepts the file, flagging only its missing unit test).

### 3. Port — `unlit/modules/projects/application/ports/project_repo.py`

- `relink(self, ref: str, old_root: str | None, root_path: str, name: str | None) -> Project`. Contract docstring: the
  project whose id is `ref`, else (when `old_root` is not `None`) the one whose `root_path` is `old_root`, is given
  `root_path` and, when `name` is not `None`, `name`; id and `created_at` kept; answers it as stored. Raises
  `ProjectNotFound(ref)` when there is no such project, `ProjectRootTaken(root_path, other)` when another project has
  `root_path`; in both cases nothing changes. One atomic step.

### 4. Adapter — `unlit/modules/projects/adapters/db_project_repo.py`

- `DbProjectRepo.relink`: on one connection, `BEGIN IMMEDIATE`; `SELECT` by id, then (when `old_root` is not `None`)
  by `root_path`; none → raise `ProjectNotFound`; `UPDATE projects SET root_path = ?, name = COALESCE(?, name) WHERE
  id = ?`; on `sqlite3.IntegrityError` read the project at `root_path` (re-raise the `IntegrityError` when there is
  none) and raise `ProjectRootTaken`; `commit`; read back by id. Any exception rolls back before it propagates. Reuse
  `_COLUMNS` and `_project`.

### 5. Service — `unlit/modules/projects/application/services/project_service.py`

- `relink(root: Path, ref: str, name: str | None) -> Project`: `self._repo.relink(ref, old_root(str(root), ref),
  str(root), name or None)`. Not a bare pass-through (it computes the old root and the name rule).

### 6. Contract — `unlit/modules/projects/contract/`

- `commands.py`: `RelinkProject(root: Path, ref: str, name: str | None)`.
- `results.py`: `Relinked(project: Project)`, `NotFound(ref: str)`, `RootTaken(root_path: str, other: Project)`,
  `RelinkProjectResult = Relinked | NotFound | RootTaken`.
- `__init__.py`: re-export all four names and `RelinkProject` in `__all__`.

### 7. Controller — `unlit/modules/projects/application/controller.py`

- `relink(cmd: RelinkProject) -> RelinkProjectResult`: calls the service; `ProjectNotFound` → `NotFound(e.ref)`;
  `ProjectRootTaken` → `RootTaken(e.root_path, e.other)`; else `Relinked(project)`.

### 8. CLI

- `unlit/cli/terminal.py`: a board-style failure, for example `refuse(type: str, message: str, *, pretty: bool) ->
  NoReturn`: without `pretty` `typer.echo(json.dumps({"ok": False, "error": {"type": type, "message": message}}))`,
  with `pretty` `typer.echo(f"Error ({type}): {message}")`; then `raise typer.Exit(1)`. `show`, `fail` and `render`
  unchanged.
- `unlit/cli/commands/projects.py`: `init` gains `relink: str | None` (option as above, between `name` and `pretty`).
  When `relink is not None` it sends `RelinkProject(Path.cwd(), relink, name)` and matches:
  `Relinked(p)` → `render(asdict(p), pretty=pretty)`;
  `NotFound(ref)` → `refuse("ProjectNotFoundError", message, ...)` with the not-found message above;
  `RootTaken(root, other)` → `refuse("ProjectAlreadyExistsError", message, ...)` with, on one line with one space
  before the parenthesis, `f"{root} is already the root of project {other.name} ({other.id})"`. The `error.type` strings are literals in `cli/` (cli may not import `domain/`), as
  `cli/commands/profile.py` does. The plain `init` path and the docstring stay as they are.
- No change to `cli/dependencies.py`, `bootstrap/`, `platform/`, migrations, or `tests/cli/conftest.py`.

### 9. Fake — `tests/fakes/fake_project_repo.py`

- `FakeProjectRepo.relink` with the port's semantics: id first, then `old_root` in its `root_path` map (`None` matches
  nothing); miss → `ProjectNotFound(ref)`; `root_path` held by a project with another id → `ProjectRootTaken`;
  otherwise re-key the project under the new root (the old key removed) with `name` applied when not `None`.

### 10. Tests

Ported scenarios carry their `brd` origin in the test id or name where useful, never as a `#` comment.

**unit — `tests/modules/projects/application/logic/test_old_root.py`** (new folder with `__init__.py`). Reason: a pure
rule in `application/logic/`; `xarch where` names this file. One table, `pytest.param(..., id=...)`:

| id | root | ref | then |
|---|---|---|---|
| an empty reference names no root | `/a/new` | `""` | `None` |
| an absolute root is kept | `/a/new` | `/a/old` | `/a/old` |
| a trailing slash is dropped | `/a/new` | `/a/old/` | `/a/old` |
| a dot segment is dropped | `/a/new` | `/a/old/./` | `/a/old` |
| a parent segment is folded | `/a/new` | `/a/old/../old` | `/a/old` |
| a relative reference is taken from the root | `/a/new` | `../old` | `/a/old` |
| a dot is the root itself | `/a/new` | `.` | `/a/new` |

**unit (adapter) — `tests/modules/projects/adapters/test_db_project_repo.py`.** Reason: the adapter's SQL against a real
SQLite file in `tmp_path` (design l. 164), built as the existing tests there build it.
- relink by id moves the root and keeps id, name, `created_at`; the old root no longer finds a project; `all` holds
  one row (`brd:test_db.py:458`).
- relink with a name renames (`brd:test_db.py:464`).
- relink by old root (id not matching) finds the project; with `old_root=None` and an unknown id it raises
  `ProjectNotFound` holding the ref, rows unchanged (`brd:test_db.py:448,453`).
- relink onto another project's root raises `ProjectRootTaken` whose `root_path` and `other` are that root and that
  project; both rows unchanged; a later `register` of a third root succeeds (store not left locked or half-written)
  (`brd:test_db.py:476`, `brd:test_master.py:653`).
- relink to the root it already has answers the project unchanged.
- the relink is committed: a second client on the same file sees the new root.

**integration — `tests/modules/projects/application/test_relink_project.py`** (new). Reason: the use case through the
real controller and service with `FakeProjectRepo`, one `given`/`when`/`then` table with `controller(**given)`
(`tests/modules/projects/application/helpers.py`), builders `a_project` (`tests/modules/projects/builders.py`). Roots
`/r/old`, `/r/new`; `P = a_project("/r/old", name="old")`.

| id | given | when | then |
|---|---|---|---|
| by old root (`brd:test_master.py:548`) | `P` | `RelinkProject(Path("/r/new"), "/r/old", None)` | `Relinked(replace(P, root_path="/r/new"))` |
| by id (`:563`) | `P` | `(…/new, P.id, None)` | `Relinked(replace(P, root_path="/r/new"))` |
| old root with a trailing slash (`:575`) | `P` | `(…/new, "/r/old/", None)` | relinked |
| old root with a parent segment | `P` | `(…/new, "/r/old/../old", None)` | relinked |
| old root with a dot segment | `P` | `(…/new, "/r/old/./", None)` | relinked |
| relative old root (`:583`) | `P` | `(…/new, "../old", None)` | relinked |
| the name stays unless one is given (`:591`) | `P` | `(…/new, "/r/old", None)` | name `old` |
| a name renames | `P` | `(…/new, P.id, "renamed")` | name `renamed`, root `/r/new` |
| an empty name keeps the name | `P` | `(…/new, P.id, "")` | name `old` |
| already at the working directory changes nothing (`:602`) | `P` | `(Path("/r/old"), P.id, None)` | `Relinked(P)` |
| an unknown id is not found (`:611`) | `P` | `(…/new, "<a fresh uuid4 string>", None)` | `NotFound("<that string>")` |
| an unknown path is not found | `P` | `(…/new, "/never/registered", None)` | `NotFound("/never/registered")` |
| an empty reference is not found even at a registered root (`:622`) | `P` | `(Path("/r/old"), "", None)` | `NotFound("")` |
| a root held by another project is refused (`:632`) | `a_project("/r/a", id=A)`, `a_project("/r/b", name="b", id=B)` | `(Path("/r/b"), A, None)` | `RootTaken("/r/b", a_project("/r/b", name="b", id=B))` |
| an id wins over an old root (`brd:master.py:126-128`) | `P`, `a_project(f"/r/new/{P.id}", name="q", id=Q)` (its root is where `P.id` normalises to) | `(Path("/r/new"), P.id, None)` | `Relinked(replace(P, root_path="/r/new"))` |
| a root inside another project nests it (`:673`) | `P`, `a_project("/r/outer", id=O)` | `(Path("/r/outer/inner"), "/r/old", None)` | id `P.id`, root `/r/outer/inner` |

The table's columns are exactly `given`, `when`, `then`, `then` is the `RelinkProject` `Result` alone and the body is
the one `controller(**given).relink(when) == then` (`docs/project/testing.md` section 5.2). That nothing changes on a
refusal is therefore proven by two standalone tests beside the table, each on one `controller(...)`: after a
`NotFound`, and after a `RootTaken`, `list_projects(ListProjects())` answers the projects it started with.

**unit (cli) — `tests/cli/test_terminal.py`.** Reason: the new renderer is `cli/terminal.py`'s and its existing tests
live there (and may assert `typer.Exit`).
- without pretty: one line, byte-exact `{"ok": false, "error": {"type": "T", "message": "m"}}`, `typer.Exit` code 1.
- non-ASCII in the message is escaped (`é`).
- with pretty: exactly `Error (CardNotFoundError): no card\n`, exit code 1 (`brd:test_output.py:38`).

**rendering — `tests/cli/commands/test_projects.py`.** Reason: what each `Result` shows, `Mock` controller from
`tests/cli/conftest.py`; asserts output only, never an exit code.
- `init --relink X` shows `Relinked(p)` as the one JSON line of plain `init`, byte-exact; `--pretty` and `--human`
  show `str(asdict(p))` and a newline.
- `NotFound("abc")` shows `{"ok": false, "error": {"type": "ProjectNotFoundError", "message": "no project with id or
  root path abc; see `unlit projects`"}}`; with `--pretty` `Error (ProjectNotFoundError): no project with id or root
  path abc; see `unlit projects``.
- `RootTaken("/r/b", other)` shows type `ProjectAlreadyExistsError`, message `/r/b is already the root of project b
  (<other.id>)`, in JSON and pretty.
- the command sends `RelinkProject(Path.cwd(), ref, name)`: with `--relink X`, with `--relink X --name n`, and with
  `--relink ""` (an empty ref still takes the relink path); plain `init` still sends `InitProject` (assert on the
  shown output, with the answer built from the received command, as the existing tests do).
- `init --help` shows `--relink`, `OLD-ROOT-OR-ID` and the help text: ANSI removed with the existing `_plain`, then,
  before matching the sentence, the help box's side borders removed and whitespace collapsed
  (`" ".join(_plain(output).replace("│", " ").split())`). At 80 columns the box wraps the sentence, so collapsing
  whitespace alone leaves `│ │` inside it.

**acceptance — `tests/acceptance/test_projects.py`.** Reason: the command through the real wiring on a temporary store
(design l. 89, 165-167). A helper `moved` (name the planner's) makes `tmp_path/old`, `chdir`s there, runs `init`,
seeds one `entities` row (`kind='card'`, `project_id` = the answer's id) and its `cards` row with stdlib `sqlite3`,
renames `old` to `new`, and `chdir`s into `new` (`brd:test_cli.py:109-121`).
- `init --relink <old>` exits 0 and answers the old project with `root_path` = `new`, same id/name/`created_at`;
  `projects` lists exactly that; the seeded card's `project_id` is unchanged (`brd:test_cli.py:123`).
- `init --relink <id> --name renamed` answers it with root `new` and name `renamed`; `projects` equals `[that]`
  (`brd:test_cli.py:133`).
- `init --relink ../old` (relative) relinks.
- `init --relink <fresh uuid4>` exits 1, one JSON line, `error.type` `ProjectNotFoundError`, message contains the
  ref and `unlit projects`; `projects` unchanged (`brd:test_cli.py:143`).
- `a` and `b` registered; in `b`, `init --relink <a's id>` exits 1 with `ProjectAlreadyExistsError`, message
  containing `b`'s root, name and id; `projects` unchanged; afterwards `init` in a third folder `c` exits 0
  (`brd:test_cli.py:150`, `brd:test_master.py:653`).
- `init --relink <old> --pretty` (and `--human`) exits 0; output is not JSON and contains the new root
  (`brd:test_cli.py:166`).
- `init --relink <unknown> --pretty` exits 1 and prints `Error (ProjectNotFoundError): ...`.
- `init --relink` with no value exits 2.
- `init --help` mentions `--relink` (`brd:test_cli.py:177`); ANSI codes removed before matching, since forced colour
  can split the option name.

### Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all clean with this change alone.

## Error paths

| Condition | Required behaviour |
|---|---|
| Reference is a registered id | that project relinked, exit 0 |
| Reference is neither an id nor an old root (after normalisation) | `ProjectNotFoundError`, raw ref in the message, exit 1, nothing written |
| Reference is `""` | `ProjectNotFoundError`, even when the cwd is registered |
| Reference is both some project's id and, normalised, another's root | the id wins |
| The cwd is another project's root | `ProjectAlreadyExistsError` with that root, name, id; exit 1; nothing written; store writable after |
| The cwd is the target's own root | success, unchanged (name applied if given) |
| The cwd is inside another project's root | success; the project is nested |
| `--name ""` with `--relink` | old name kept |
| `--relink` without a value | Typer usage error, exit 2 |
| An `IntegrityError` on the update with no project at the new root | re-raised uncaught (as `brd`); no envelope |
| Store unopenable/locked > 10 s, cwd gone | propagates uncaught, as 02.2.1 l. 421-425 |

## Decision recorded

- **`see `unlit projects``.** `brd`'s not-found message ends `see `brd projects``. Here it ends `see `unlit
  projects``: the card asks for `brd`'s text, but design l. 156-157 asks agent-facing text to name `unlit`, and 02.2.1
  made the same substitution in `init`'s help (l. 57-58). Pointing at a `brd` command that this program does not ship
  would mislead an agent. The rest of the message is `brd`'s, character for character.

## Not ported, with the reason

- `brd:test_db.py:469` (`relink_project` does not commit): `brd`'s db layer leaves the commit to `master`; here the
  adapter owns the whole transaction and commits, which the adapter tests prove the other way round.
- `brd:test_db.py:448,453` (`get_project_by_id`) as a port method: no use case answers a project by id alone; the
  lookup is internal to `relink` and covered through it.
- The `resolve_project` assertions of `brd:test_master.py:548,653,673` and the `list` assertions of
  `brd:test_cli.py:123,133` (before relink `list` is `ProjectNotFoundError`, after it the card is listed): finding the
  current project is a sibling card, and `list` belongs to story 3. Ownership is checked instead on a seeded
  `entities` row.
- `brd:test_master.py:563` (old directory deleted before a relink by id): covered by the integration row "by id"
  (nothing reads the folder) and the acceptance rename; no separate `rmtree` scenario is needed since no code path
  touches the filesystem.

## Out of scope

- `forget`, `purge`, finding the current project (`resolve_project`): sibling subtasks of story 2 (design l. 178-179).
- `add`, `list` and every card command (story 3); `docs/` backups (story 5).
- Any change to plain `init`, to `projects`, to `profile` output or to `show`/`fail`.
- A `kernel/` error base or a generic domain-error-to-envelope mapping: later cards may introduce one.
- Migrations, `platform/`, `bootstrap/`, the profile, `tests/architecture/test_rules.py`, CI, `uv tool install`,
  `~/.local`, the `brd` repository.

## Flagged for the maintainer

- **Lookup and update behind one port method.** `relink(ref, old_root, root_path, name)` is wider than a
  get-then-update pair, but only one method lets the adapter hold `BEGIN IMMEDIATE` across both, as `brd` does; the
  same reasoning as `register` (02.2.1 l. 470-472).
- **The not-found message names `unlit projects`** (Decision recorded).

## For the planner

One task is enough and probably the only green split: the errors, logic, port, adapter, fake, service, contract,
controller, renderer and command land together (an unused port method, an unnamed fake path or an untested logic file
each fail `--strict`). A second task for the acceptance scenarios is possible if the first already carries the
rendering and integration tests. Table tests use `pytest.mark.parametrize("given, when, then",
[pytest.param(..., id="...")])`; `typer.echo`, never `print`; lines up to 140; no `#` comments.
