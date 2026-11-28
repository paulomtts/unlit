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

---

# 02.2.2 projects: `init --relink` — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `unlit init --relink OLD-ROOT-OR-ID [--name NAME]` points an existing project (by id, or by its old root path, absolute or relative) at the working directory, answering as `brd init --relink` does, including the first board errors `ProjectNotFoundError` and `ProjectAlreadyExistsError`.

**Architecture:** Two domain errors in `projects/domain/errors.py`; a pure `old_root` rule in `application/logic/`; one atomic port method `ProjectRepo.relink(ref, old_root, root_path, name)` that the SQLite adapter runs under `BEGIN IMMEDIATE` and the fake mirrors; `ProjectService.relink` computes the old root and the name rule; `ProjectsController.relink` maps the errors to `NotFound`/`RootTaken` results. In `cli/`, a new board-style failure renderer `refuse` and an `init --relink` branch.

**Tech Stack:** Python 3.13, stdlib `sqlite3`, typer 0.29, pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/02-2-2-projects-init-613012d7.md` (prepended above this plan, verbatim). Read it before each task; the plan argues from it.

## Global Constraints

- Gates, each clean after every task alone: `timeout 300 uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No new runtime dependency; stdlib `sqlite3` only.
- No `#` comments in `unlit/` or `tests/`; docstrings state a contract only.
- `typer.echo`, never `print`; return types on public functions; lines up to 140 characters.
- No SQL outside `adapters/` and `platform/`; the working directory is read in `cli/` only (`Path.cwd()`) and passed in.
- `cli/` may not import `domain/`: the `error.type` strings `ProjectNotFoundError` and `ProjectAlreadyExistsError` are literals in `cli/commands/projects.py`.
- Not-found message, exactly: `f"no project with id or root path {ref}; see `unlit projects`"` (`{ref}` as typed, no final period).
- Root-taken message, exactly: `f"{root} is already the root of project {other.name} ({other.id})"`.
- Failure output: one stdout line `json.dumps({"ok": False, "error": {"type": T, "message": M}})` (defaults, non-ASCII escaped), or with `--pretty`/`--human` `Error ({T}): {M}`; exit 1; nothing on stderr.
- `show`, `fail`, `render` in `cli/terminal.py`, plain `init`, `projects`, `profile` output: unchanged.
- No change to `cli/dependencies.py`, `bootstrap/`, `platform/`, migrations, `tests/cli/conftest.py`, the profile, or `tests/architecture/test_rules.py`.
- Do not push, do not run `uv tool install`, do not touch `~/.local`. Never `pkill`/`killall`; stop a stuck test with `timeout`.
- Every new path below was checked with `uv run xarch where <path>`; run it again before you create the file.

## Review Focus

Inputs a person will meet that the spec implies but its test list does not pin; each has a test in the owning task:

1. Running the same `init --relink <id>` twice (an agent retrying): the second answers the same project, unchanged, and `projects` still lists one — Task 2, `test_relink_by_id_twice_answers_the_same_project`.
2. `--relink <id> --name ""` end to end: the old name is kept (unlike plain `init`) — Task 2, `test_relink_with_an_empty_name_keeps_the_name`.
3. After a relink the old folder is free again: `init` there registers a new project with a new id, and both are listed — Task 2, `test_after_a_relink_the_old_folder_registers_as_a_new_project`.
4. A refused relink that also carried `--name`: the name is not half-applied (rollback covers the rename too) — Task 1, adapter tests `..._raises_not_found_and_changes_nothing` and `..._raises_root_taken_and_leaves_the_store_writable` and the two standalone integration tests pass `"renamed"` on the refused call.
5. A non-ASCII root or project name inside the refusal message: escaped as `\uXXXX` in the JSON line — Task 2, rendering row `a non-ASCII root and name in the refusal are escaped in JSON`.

## File map

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/projects/domain/errors.py` (new) | 1 | `ProjectNotFound`, `ProjectRootTaken` |
| `unlit/modules/projects/application/logic/old_root.py` (new) | 1 | `old_root(root, ref)` |
| `unlit/modules/projects/application/ports/project_repo.py` | 1 | add `relink` to the port |
| `unlit/modules/projects/adapters/db_project_repo.py` | 1 | `DbProjectRepo.relink` under `BEGIN IMMEDIATE` |
| `tests/fakes/fake_project_repo.py` | 1 | `FakeProjectRepo.relink` |
| `unlit/modules/projects/application/services/project_service.py` | 1 | `ProjectService.relink` |
| `unlit/modules/projects/contract/{commands,results,__init__}.py` | 1 | `RelinkProject`, `Relinked`, `NotFound`, `RootTaken`, `RelinkProjectResult` |
| `unlit/modules/projects/application/controller.py` | 1 | `ProjectsController.relink` |
| `tests/modules/projects/application/logic/__init__.py`, `test_old_root.py` (new) | 1 | unit test of the rule |
| `tests/modules/projects/adapters/test_db_project_repo.py` | 1 | adapter tests on a real file |
| `tests/modules/projects/application/test_relink_project.py` (new) | 1 | the use case table |
| `unlit/cli/terminal.py` | 2 | add `refuse` |
| `unlit/cli/commands/projects.py` | 2 | `init --relink` |
| `tests/cli/test_terminal.py`, `tests/cli/commands/test_projects.py` | 2 | renderer and rendering tests |
| `tests/acceptance/test_projects.py` | 2 | acceptance tests |

Decisions the spec left to the planner:

- Two tasks, not one: Task 1 (the module, through the controller) is green alone with all three gates (checked: `xarch check --strict` raises no finding for a controller method no command calls yet); Task 2 is the command. A reviewer can approve the module and reject the command's text.
- The adapter's lookup and update sit in a private module function `_moved(connection, ...) -> str` (answers the target id), so `relink` holds only the transaction (`BEGIN IMMEDIATE`, commit, rollback on any `BaseException`, read back).
- `ProjectRootTaken` is raised `from None`, so the `IntegrityError` is not chained into it.
- The command's relink branch is a private `_relink(ctx, ref, name, pretty)` in `cli/commands/projects.py`; `init`'s body and docstring otherwise stay as they are.
- The acceptance helper the spec calls `moved` is a pytest fixture `moved` that answers the project as `init` answered it in `old`.

---

## Task 1: Relink in the `projects` module

**Files:**
- Create: `unlit/modules/projects/domain/errors.py`
- Create: `unlit/modules/projects/application/logic/old_root.py`
- Create: `tests/modules/projects/application/logic/__init__.py` (empty)
- Create: `tests/modules/projects/application/logic/test_old_root.py`
- Create: `tests/modules/projects/application/test_relink_project.py`
- Modify: `unlit/modules/projects/application/ports/project_repo.py` (append a method)
- Modify: `unlit/modules/projects/adapters/db_project_repo.py` (whole file shown)
- Modify: `tests/fakes/fake_project_repo.py` (whole file shown)
- Modify: `unlit/modules/projects/application/services/project_service.py:5` (import) and append a method
- Modify: `unlit/modules/projects/contract/commands.py`, `results.py` (append), `__init__.py` (whole file shown)
- Modify: `unlit/modules/projects/application/controller.py` (whole file shown)
- Test: `tests/modules/projects/adapters/test_db_project_repo.py` (append, plus one import)

**Interfaces:**
- Consumes: `Project(id: str, name: str, root_path: str, created_at: str)` from `unlit/modules/projects/domain/published.py`; `SqliteClient.connect()` (context manager answering a `sqlite3.Connection` with `row_factory = sqlite3.Row`); test helpers `controller(projects=..., now=..., ids=...)` from `tests/modules/projects/application/helpers.py` and `a_project(root="/r/myrepo", name="myrepo", id=OLD_ID, created_at=OLD)` from `tests/modules/projects/builders.py`.
- Produces (Task 2 relies on these):
  - `unlit.modules.projects.contract.RelinkProject(root: Path, ref: str, name: str | None)`
  - `unlit.modules.projects.contract.Relinked(project: Project)`, `NotFound(ref: str)`, `RootTaken(root_path: str, other: Project)`, `RelinkProjectResult = Relinked | NotFound | RootTaken`
  - `ProjectsController.relink(cmd: RelinkProject) -> RelinkProjectResult`
  - `ProjectService.relink(root: Path, ref: str, name: str | None) -> Project`
  - `ProjectRepo.relink(ref: str, old_root: str | None, root_path: str, name: str | None) -> Project`
  - `ProjectNotFound(ref)` with `.ref`; `ProjectRootTaken(root_path, other)` with `.root_path`, `.other`
  - `old_root(root: str, ref: str) -> str | None`

- [ ] **Step 1: Write the failing unit test of the old-root rule**

Run `uv run xarch where tests/modules/projects/application/logic/test_old_root.py` (unit tier). Create the empty package file `tests/modules/projects/application/logic/__init__.py`, then `tests/modules/projects/application/logic/test_old_root.py`:

```python
import pytest

from unlit.modules.projects.application.logic.old_root import old_root


@pytest.mark.parametrize("root, ref, then", [
    pytest.param("/a/new", "", None, id="an empty reference names no root"),
    pytest.param("/a/new", "/a/old", "/a/old", id="an absolute root is kept"),
    pytest.param("/a/new", "/a/old/", "/a/old", id="a trailing slash is dropped"),
    pytest.param("/a/new", "/a/old/./", "/a/old", id="a dot segment is dropped"),
    pytest.param("/a/new", "/a/old/../old", "/a/old", id="a parent segment is folded"),
    pytest.param("/a/new", "../old", "/a/old", id="a relative reference is taken from the root"),
    pytest.param("/a/new", ".", "/a/new", id="a dot is the root itself"),
])
def test_old_root(root, ref, then):
    assert old_root(root, ref) == then
```

- [ ] **Step 2: Run it to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/projects/application/logic`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.projects.application.logic.old_root'`.

- [ ] **Step 3: Write the rule**

Run `uv run xarch where unlit/modules/projects/application/logic/old_root.py`. Create `unlit/modules/projects/application/logic/old_root.py`:

```python
import os.path


def old_root(root: str, ref: str) -> str | None:
    """The root path `ref` names, taken from `root` when relative, with `.`, `..` and trailing slashes folded; no
    root for an empty `ref`."""
    if not ref:
        return None
    return os.path.normpath(os.path.join(root, ref))
```

(`os.path.normpath`/`join` are allowed here; `abspath`/`realpath`/`resolve` are not, and must not be used: symlinks are not followed and the old folder may no longer exist.)

- [ ] **Step 4: Run it to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/projects/application/logic`
Expected: `7 passed`.

- [ ] **Step 5: Write the domain errors**

Run `uv run xarch where unlit/modules/projects/domain/errors.py`. Create `unlit/modules/projects/domain/errors.py` (plain `Exception` subclasses, as `unlit/modules/profile/domain/errors.py` does; no `kernel/` base):

```python
from unlit.modules.projects.domain.published import Project


class ProjectNotFound(Exception):
    def __init__(self, ref: str) -> None:
        super().__init__(ref)
        self.ref = ref


class ProjectRootTaken(Exception):
    def __init__(self, root_path: str, other: Project) -> None:
        super().__init__(root_path, other)
        self.root_path = root_path
        self.other = other
```

- [ ] **Step 6: Write the failing adapter tests**

In `tests/modules/projects/adapters/test_db_project_repo.py`, add after the line `from unlit.modules.projects.adapters.db_project_repo import DbProjectRepo`:

```python
from unlit.modules.projects.domain.errors import ProjectNotFound, ProjectRootTaken
```

and append at the end of the file (two blank lines before the first new test):

```python
def test_a_relink_by_id_moves_the_root_and_keeps_the_rest(tmp_path: Path):
    repo = _repo(tmp_path / "unlit.db")
    repo.register(FIRST)
    moved = Project(id=FIRST.id, name=FIRST.name, root_path="/r/moved", created_at=FIRST.created_at)
    assert (repo.relink(FIRST.id, "/r/new/" + FIRST.id, "/r/moved", None), repo.all()) == (moved, [moved])


def test_after_a_relink_the_old_root_finds_no_project(tmp_path: Path):
    repo = _repo(tmp_path / "unlit.db")
    repo.register(FIRST)
    repo.relink(FIRST.id, None, "/r/moved", None)
    with pytest.raises(ProjectNotFound):
        repo.relink("/r/myrepo", "/r/myrepo", "/r/elsewhere", None)


def test_a_relink_with_a_name_renames(tmp_path: Path):
    repo = _repo(tmp_path / "unlit.db")
    repo.register(FIRST)
    assert repo.relink(FIRST.id, None, "/r/moved", "renamed").name == "renamed"


def test_a_relink_by_old_root_finds_the_project_when_no_id_matches(tmp_path: Path):
    repo = _repo(tmp_path / "unlit.db")
    repo.register(FIRST)
    assert repo.relink("../myrepo", "/r/myrepo", "/r/moved", None).id == FIRST.id


def test_a_relink_of_an_unknown_reference_raises_not_found_and_changes_nothing(tmp_path: Path):
    repo = _repo(tmp_path / "unlit.db")
    repo.register(FIRST)
    with pytest.raises(ProjectNotFound) as caught:
        repo.relink("0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d", None, "/r/moved", "renamed")
    assert (caught.value.ref, repo.all()) == ("0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d", [FIRST])


def test_a_relink_onto_another_projects_root_raises_root_taken_and_leaves_the_store_writable(tmp_path: Path):
    repo = _repo(tmp_path / "unlit.db")
    repo.register(FIRST)
    repo.register(SECOND)
    with pytest.raises(ProjectRootTaken) as caught:
        repo.relink(FIRST.id, None, SECOND.root_path, "renamed")
    assert (caught.value.root_path, caught.value.other, repo.all()) == (SECOND.root_path, SECOND, [FIRST, SECOND])
    third = Project(id="11111111-2222-4333-8444-555555555555", name="third", root_path="/r/third",
                    created_at="2026-12-01T00:00:00+00:00")
    assert repo.register(third) == third


def test_a_relink_to_the_root_it_has_answers_it_unchanged(tmp_path: Path):
    repo = _repo(tmp_path / "unlit.db")
    repo.register(FIRST)
    assert (repo.relink(FIRST.id, None, FIRST.root_path, None), repo.all()) == (FIRST, [FIRST])


def test_a_relink_is_seen_by_another_client_of_the_file(tmp_path: Path):
    _repo(tmp_path / "unlit.db").register(FIRST)
    _repo(tmp_path / "unlit.db").relink(FIRST.id, None, "/r/moved", None)
    assert _plain(tmp_path / "unlit.db", "SELECT id, root_path FROM projects") == [(FIRST.id, "/r/moved")]
```

- [ ] **Step 7: Run them to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/projects/adapters`
Expected: 8 failures, each `AttributeError: 'DbProjectRepo' object has no attribute 'relink'`; the 12 existing tests pass.

- [ ] **Step 8: Add `relink` to the port and the adapter**

Append to the class in `unlit/modules/projects/application/ports/project_repo.py` (after `all`, one blank line between methods):

```python
    def relink(self, ref: str, old_root: str | None, root_path: str, name: str | None) -> Project:
        """Give the project whose id is `ref`, else (when `old_root` is not `None`) the one whose `root_path` is
        `old_root`, the root `root_path` and, when `name` is not `None`, the name `name`, keeping its id and
        `created_at`; answer it as stored. Raise `ProjectNotFound(ref)` when there is no such project and
        `ProjectRootTaken(root_path, other)` when another project has `root_path`; either way nothing changes. One
        atomic step."""
        ...
```

Replace `unlit/modules/projects/adapters/db_project_repo.py` with (the `register`, `all` and `_project` bodies are unchanged):

```python
import sqlite3

from unlit.modules.projects.domain.errors import ProjectNotFound, ProjectRootTaken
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

    def relink(self, ref: str, old_root: str | None, root_path: str, name: str | None) -> Project:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                target = _moved(connection, ref, old_root, root_path, name)
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
            row = connection.execute(f"SELECT {_COLUMNS} FROM projects WHERE id = ?", (target,)).fetchone()
        return _project(row)


def _moved(connection: sqlite3.Connection, ref: str, old_root: str | None, root_path: str, name: str | None) -> str:
    row = connection.execute("SELECT id FROM projects WHERE id = ?", (ref,)).fetchone()
    if row is None and old_root is not None:
        row = connection.execute("SELECT id FROM projects WHERE root_path = ?", (old_root,)).fetchone()
    if row is None:
        raise ProjectNotFound(ref)
    try:
        connection.execute("UPDATE projects SET root_path = ?, name = COALESCE(?, name) WHERE id = ?", (root_path, name, row["id"]))
    except sqlite3.IntegrityError:
        other = connection.execute(f"SELECT {_COLUMNS} FROM projects WHERE root_path = ?", (root_path,)).fetchone()
        if other is None:
            raise
        raise ProjectRootTaken(root_path, _project(other)) from None
    return row["id"]


def _project(row) -> Project:
    return Project(id=row["id"], name=row["name"], root_path=row["root_path"], created_at=row["created_at"])
```

Why it is shaped this way: `BEGIN IMMEDIATE` takes the write lock before the lookup, so lookup and update see one state (as `brd:src/brd/master.py:106-139`); the `UNIQUE` constraint on `root_path` is what detects a root held by another project; an `IntegrityError` with no project at the new root is not ours to explain and is re-raised; every exception rolls back before it leaves, so the store stays writable.

- [ ] **Step 9: Run the adapter tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/projects/adapters`
Expected: `20 passed`.

- [ ] **Step 10: Write the failing use-case test**

Run `uv run xarch where tests/modules/projects/application/test_relink_project.py` (integration tier). Create `tests/modules/projects/application/test_relink_project.py`:

```python
"""Use case: point a registered project at the working directory."""
from dataclasses import replace
from pathlib import Path

import pytest

from tests.modules.projects.application.helpers import controller
from tests.modules.projects.builders import a_project
from unlit.modules.projects.contract import Listed, ListProjects, NotFound, Relinked, RelinkProject, RootTaken

NEW = Path("/r/new")
P = a_project("/r/old", name="old")
MOVED = replace(P, root_path="/r/new")
UNKNOWN = "0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d"
A_ID = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
B_ID = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
Q_ID = "cccccccc-cccc-4ccc-8ccc-cccccccccccc"
OUTER_ID = "dddddddd-dddd-4ddd-8ddd-dddddddddddd"


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"projects": (P,)}, RelinkProject(NEW, "/r/old", None), Relinked(MOVED),
                 id="by old root (brd test_master.py:548)"),
    pytest.param({"projects": (P,)}, RelinkProject(NEW, P.id, None), Relinked(MOVED), id="by id (brd test_master.py:563)"),
    pytest.param({"projects": (P,)}, RelinkProject(NEW, "/r/old/", None), Relinked(MOVED),
                 id="old root with a trailing slash (brd test_master.py:575)"),
    pytest.param({"projects": (P,)}, RelinkProject(NEW, "/r/old/../old", None), Relinked(MOVED),
                 id="old root with a parent segment"),
    pytest.param({"projects": (P,)}, RelinkProject(NEW, "/r/old/./", None), Relinked(MOVED), id="old root with a dot segment"),
    pytest.param({"projects": (P,)}, RelinkProject(NEW, "../old", None), Relinked(MOVED),
                 id="relative old root (brd test_master.py:583)"),
    pytest.param({"projects": (P,)}, RelinkProject(NEW, "/r/old", None), Relinked(replace(MOVED, name="old")),
                 id="the name stays unless one is given (brd test_master.py:591)"),
    pytest.param({"projects": (P,)}, RelinkProject(NEW, P.id, "renamed"), Relinked(replace(MOVED, name="renamed")),
                 id="a name renames"),
    pytest.param({"projects": (P,)}, RelinkProject(NEW, P.id, ""), Relinked(MOVED), id="an empty name keeps the name"),
    pytest.param({"projects": (P,)}, RelinkProject(Path("/r/old"), P.id, None), Relinked(P),
                 id="already at the working directory changes nothing (brd test_master.py:602)"),
    pytest.param({"projects": (P,)}, RelinkProject(NEW, UNKNOWN, None), NotFound(UNKNOWN),
                 id="an unknown id is not found (brd test_master.py:611)"),
    pytest.param({"projects": (P,)}, RelinkProject(NEW, "/never/registered", None), NotFound("/never/registered"),
                 id="an unknown path is not found"),
    pytest.param({"projects": (P,)}, RelinkProject(Path("/r/old"), "", None), NotFound(""),
                 id="an empty reference is not found even at a registered root (brd test_master.py:622)"),
    pytest.param({"projects": (a_project("/r/a", id=A_ID), a_project("/r/b", name="b", id=B_ID))}, RelinkProject(Path("/r/b"), A_ID, None),
                 RootTaken("/r/b", a_project("/r/b", name="b", id=B_ID)),
                 id="a root held by another project is refused (brd test_master.py:632)"),
    pytest.param({"projects": (P, a_project(f"/r/new/{P.id}", name="q", id=Q_ID))}, RelinkProject(NEW, P.id, None), Relinked(MOVED),
                 id="an id wins over an old root (brd master.py:126-128)"),
    pytest.param({"projects": (P, a_project("/r/outer", id=OUTER_ID))}, RelinkProject(Path("/r/outer/inner"), "/r/old", None),
                 Relinked(replace(P, root_path="/r/outer/inner")),
                 id="a root inside another project nests it (brd test_master.py:673)"),
])
def test_relink_project(given, when, then):
    assert controller(**given).relink(when) == then


def test_a_reference_not_found_changes_no_project():
    projects = controller(projects=(P,))
    projects.relink(RelinkProject(NEW, UNKNOWN, "renamed"))
    assert projects.list_projects(ListProjects()) == Listed((P,))


def test_a_root_held_by_another_project_changes_no_project():
    a, b = a_project("/r/a", name="a", id=A_ID), a_project("/r/b", name="b", id=B_ID, created_at="2026-03-04T05:06:07+00:00")
    projects = controller(projects=(a, b))
    projects.relink(RelinkProject(Path("/r/b"), A_ID, "renamed"))
    assert projects.list_projects(ListProjects()) == Listed((a, b))
```

Notes for the reader: `P.id` is `OLD_ID` from the builders. In the row `an id wins over an old root`, `P.id` from `/r/new` normalises to `/r/new/<P.id>`, which is `Q`'s root; the id must win. The two standalone tests pass `"renamed"` so that a half-applied rename would show.

- [ ] **Step 11: Run it to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/projects/application/test_relink_project.py`
Expected: collection error, `ImportError: cannot import name 'NotFound' from 'unlit.modules.projects.contract'`.

- [ ] **Step 12: Add the contract types**

Append to `unlit/modules/projects/contract/commands.py`:

```python
@dataclass(frozen=True)
class RelinkProject:
    root: Path
    ref: str
    name: str | None
```

Append to `unlit/modules/projects/contract/results.py`:

```python
@dataclass(frozen=True)
class Relinked:
    project: Project


@dataclass(frozen=True)
class NotFound:
    ref: str


@dataclass(frozen=True)
class RootTaken:
    root_path: str
    other: Project


RelinkProjectResult = Relinked | NotFound | RootTaken
```

Replace `unlit/modules/projects/contract/__init__.py` with:

```python
from unlit.modules.projects.contract.commands import InitProject, ListProjects, RelinkProject
from unlit.modules.projects.contract.results import (
    InitProjectResult,
    Listed,
    ListProjectsResult,
    NotFound,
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
    "Registered",
    "InitProjectResult",
    "Listed",
    "ListProjectsResult",
    "Relinked",
    "NotFound",
    "RootTaken",
    "RelinkProjectResult",
    "Project",
]
```

- [ ] **Step 13: Add the fake's `relink`**

Replace `tests/fakes/fake_project_repo.py` with (same semantics as the port: id first, then `old_root` in the root map, `None` matching nothing; a root held by a project with another id refused; the project re-keyed under its new root):

```python
from collections.abc import Iterable
from dataclasses import replace

from unlit.modules.projects.domain.errors import ProjectNotFound, ProjectRootTaken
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

    def relink(self, ref: str, old_root: str | None, root_path: str, name: str | None) -> Project:
        target = next((project for project in self._by_root.values() if project.id == ref), None)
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
```

- [ ] **Step 14: Add the service and controller methods**

In `unlit/modules/projects/application/services/project_service.py`, add the import (keep the imports sorted; it goes just before the `ports` import):

```python
from unlit.modules.projects.application.logic.old_root import old_root
```

and append to the class `ProjectService`:

```python
    def relink(self, root: Path, ref: str, name: str | None) -> Project:
        return self._repo.relink(ref, old_root(str(root), ref), str(root), name or None)
```

Replace `unlit/modules/projects/application/controller.py` with:

```python
from unlit.modules.projects.application.services.project_service import ProjectService
from unlit.modules.projects.contract import (
    InitProject,
    InitProjectResult,
    Listed,
    ListProjects,
    ListProjectsResult,
    NotFound,
    Registered,
    Relinked,
    RelinkProject,
    RelinkProjectResult,
    RootTaken,
)
from unlit.modules.projects.domain.errors import ProjectNotFound, ProjectRootTaken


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
```

- [ ] **Step 15: Run the use-case test to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/projects`
Expected: all pass (the table's 16 rows, the 2 standalone tests, and the existing ones).

- [ ] **Step 16: Run the three gates**

Run: `timeout 300 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all tests pass; `All checks passed!`; `OK: no violations`. If `xarch` reports `RelinkProjectResult has no test file test_relink_project.py`, the test file is misnamed or misplaced: it must be `tests/modules/projects/application/test_relink_project.py`.

- [ ] **Step 17: Commit**

```bash
git add unlit/modules/projects tests/fakes/fake_project_repo.py tests/modules/projects
git commit -m "feat: relink a project to a new root, by id or old root, in one atomic step"
```

---

## Task 2: `unlit init --relink`, with the board error rendering

**Files:**
- Modify: `unlit/cli/terminal.py` (append `refuse`)
- Modify: `unlit/cli/commands/projects.py` (whole file shown)
- Test: `tests/cli/test_terminal.py` (one import, append)
- Test: `tests/cli/commands/test_projects.py` (one import, one helper, append)
- Test: `tests/acceptance/test_projects.py` (one import, append)

**Interfaces:**
- Consumes (from Task 1): `RelinkProject(root: Path, ref: str, name: str | None)`, `Relinked(project)`, `NotFound(ref)`, `RootTaken(root_path, other)` from `unlit.modules.projects.contract`; `ProjectsController.relink(cmd) -> RelinkProjectResult`. Existing: `render(data, *, pretty)` in `unlit/cli/terminal.py`; `projects_controller(ctx)` in `unlit/cli/dependencies.py`; the `client` fixture of `tests/cli/conftest.py` (`client(projects=<controller>)(args)` answers a `CliRunner` result); the `client`, `settings`, `repo` fixtures and `_data`, `_query`, `_store` helpers of the acceptance tests.
- Produces: `refuse(type: str, message: str, *, pretty: bool) -> NoReturn` in `unlit/cli/terminal.py`; `init --relink OLD-ROOT-OR-ID`.

- [ ] **Step 1: Write the failing renderer tests**

In `tests/cli/test_terminal.py`, change the import line to:

```python
from unlit.cli.terminal import fail, refuse, render, show
```

and append:

```python
def test_refuse_prints_the_error_envelope_as_one_line_and_exits_with_1(capsys):
    with pytest.raises(typer.Exit) as caught:
        refuse("T", "m", pretty=False)
    assert (capsys.readouterr().out, caught.value.exit_code) == ('{"ok": false, "error": {"type": "T", "message": "m"}}\n', 1)


def test_refuse_escapes_non_ascii_in_the_message(capsys):
    with pytest.raises(typer.Exit):
        refuse("T", "café", pretty=False)
    assert capsys.readouterr().out == '{"ok": false, "error": {"type": "T", "message": "caf\\u00e9"}}\n'


def test_refuse_pretty_prints_the_type_and_the_message_and_exits_with_1(capsys):
    with pytest.raises(typer.Exit) as caught:
        refuse("CardNotFoundError", "no card", pretty=True)
    assert (capsys.readouterr().out, caught.value.exit_code) == ("Error (CardNotFoundError): no card\n", 1)
```

- [ ] **Step 2: Run them to verify they fail**

Run: `timeout 300 uv run pytest -q tests/cli/test_terminal.py`
Expected: collection error, `ImportError: cannot import name 'refuse' from 'unlit.cli.terminal'`.

- [ ] **Step 3: Write `refuse`**

Append to `unlit/cli/terminal.py` (`json`, `NoReturn` and `typer` are imported there already; `show`, `fail`, `render` stay as they are):

```python
def refuse(type: str, message: str, *, pretty: bool) -> NoReturn:
    """Show a failure as a board command does: the error envelope as one line of JSON, or with `pretty` the line
    `Error (type): message`; then exit with 1."""
    if pretty:
        typer.echo(f"Error ({type}): {message}")
    else:
        typer.echo(json.dumps({"ok": False, "error": {"type": type, "message": message}}))
    raise typer.Exit(1)
```

- [ ] **Step 4: Run them to verify they pass**

Run: `timeout 300 uv run pytest -q tests/cli/test_terminal.py`
Expected: `9 passed`.

- [ ] **Step 5: Write the failing rendering tests**

In `tests/cli/commands/test_projects.py`, change the contract import to:

```python
from unlit.modules.projects.contract import InitProject, Listed, NotFound, Project, Registered, Relinked, RelinkProject, RootTaken
```

add this helper between `_json` and `_plain` (two blank lines around it):

```python
def _error(type: str, message: str) -> str:
    return json.dumps({"ok": False, "error": {"type": type, "message": message}}) + "\n"
```

and append at the end of the file:

```python
NOT_FOUND = "no project with id or root path abc; see `unlit projects`"
TAKEN = f"/r/b is already the root of project other ({P2.id})"


@pytest.mark.parametrize("result, args, shown", [
    pytest.param(Relinked(P1), ["init", "--relink", "X"], _json(asdict(P1)), id="a relink is the one JSON line of init"),
    pytest.param(Relinked(P1), ["init", "--relink", "X", "--pretty"], f"{asdict(P1)}\n", id="a relink pretty is the Python text"),
    pytest.param(Relinked(P1), ["init", "--relink", "X", "--human"], f"{asdict(P1)}\n", id="a relink human is pretty"),
    pytest.param(NotFound("abc"), ["init", "--relink", "abc"], _error("ProjectNotFoundError", NOT_FOUND),
                 id="a reference not found is the error envelope"),
    pytest.param(NotFound("abc"), ["init", "--relink", "abc", "--pretty"], f"Error (ProjectNotFoundError): {NOT_FOUND}\n",
                 id="a reference not found pretty is the error line"),
    pytest.param(RootTaken("/r/b", P2), ["init", "--relink", "abc"], _error("ProjectAlreadyExistsError", TAKEN),
                 id="a root held by another project is the error envelope"),
    pytest.param(RootTaken("/r/b", P2), ["init", "--relink", "abc", "--human"], f"Error (ProjectAlreadyExistsError): {TAKEN}\n",
                 id="a root held by another project pretty is the error line"),
    pytest.param(RootTaken("/r/café", ACCENTED), ["init", "--relink", "abc"],
                 _error("ProjectAlreadyExistsError", f"/r/café is already the root of project café d'été ({ACCENTED.id})"),
                 id="a non-ASCII root and name in the refusal are escaped in JSON"),
])
def test_init_relink(client, result, args, shown):
    assert client(projects=Mock(relink=lambda cmd: result))(args).output == shown


def _echo(cmd: object) -> Relinked | Registered:
    project = Project(type(cmd).__name__, repr(getattr(cmd, "ref", None)), str(cmd.root), repr(cmd.name))
    return Relinked(project) if isinstance(cmd, RelinkProject) else Registered(project)


@pytest.mark.parametrize("args, sent, ref, name", [
    pytest.param(["init", "--relink", "X"], RelinkProject, "X", None, id="a reference is sent with no name"),
    pytest.param(["init", "--relink", "X", "--name", "n"], RelinkProject, "X", "n", id="a reference is sent with the name"),
    pytest.param(["init", "--relink", ""], RelinkProject, "", None, id="an empty reference still relinks"),
    pytest.param(["init"], InitProject, None, None, id="without a reference init registers"),
])
def test_init_sends_a_relink_only_with_a_reference(client, tmp_path: Path, monkeypatch, args, sent, ref, name):
    monkeypatch.chdir(tmp_path)
    shown = client(projects=Mock(init=_echo, relink=_echo))(args).output
    assert shown == _json({"id": sent.__name__, "name": repr(ref), "root_path": str(tmp_path), "created_at": repr(name)})


def test_init_help_explains_relink(client):
    shown = " ".join(_plain(client()(["init", "--help"]).output).replace("│", " ").split())
    text = ("Point an existing project (by id or old root path) at the current directory instead of registering a new one, "
            "e.g. after moving the repo.")
    assert ("--relink" in shown, "OLD-ROOT-OR-ID" in shown, text in shown) == (True, True, True)
```

How `test_init_sends_a_relink_only_with_a_reference` works: `_echo` answers a project built from the command it received (its class name as id, `repr` of the ref as name, the root, `repr` of the name as `created_at`), so the shown JSON proves which command was sent with which values; it asserts output only, never an exit code. The help test removes ANSI codes, the box's `│` borders and collapses whitespace, because at 80 columns the box wraps the sentence.

- [ ] **Step 6: Write the failing acceptance tests**

In `tests/acceptance/test_projects.py`, add `import re` right after `import json` at the top, and append at the end of the file:

```python
def _error(result) -> dict:
    assert (result.exit_code, result.stderr, result.stdout.count("\n")) == (1, "", 1)
    document = json.loads(result.stdout)
    assert (list(document), document["ok"], list(document["error"])) == (["ok", "error"], False, ["type", "message"])
    return document["error"]


@pytest.fixture
def moved(client, settings, tmp_path: Path, monkeypatch) -> dict:
    old = tmp_path / "old"
    old.mkdir()
    monkeypatch.chdir(old)
    project = _data(client(["init"]))
    connection = sqlite3.connect(_store(settings))
    try:
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("INSERT INTO entities (id, kind, project_id) VALUES ('c1', 'card', ?)", (project["id"],))
        connection.execute("INSERT INTO cards (id, title, status, created_at, updated_at) VALUES ('c1', 't', 'todo', 'now', 'now')")
        connection.commit()
    finally:
        connection.close()
    new = tmp_path / "new"
    old.rename(new)
    monkeypatch.chdir(new)
    return project


def test_relink_by_old_root_moves_the_project_and_keeps_what_it_owns(client, settings, tmp_path: Path, moved: dict):
    relinked = _data(client(["init", "--relink", str(tmp_path / "old")]))
    assert relinked == {**moved, "root_path": str(tmp_path / "new")}
    assert (_data(client(["projects"])), _query(settings, "SELECT project_id FROM entities")) == ([relinked], [(moved["id"],)])


def test_relink_by_id_with_a_name_moves_and_renames(client, tmp_path: Path, moved: dict):
    relinked = _data(client(["init", "--relink", moved["id"], "--name", "renamed"]))
    assert relinked == {**moved, "root_path": str(tmp_path / "new"), "name": "renamed"}
    assert _data(client(["projects"])) == [relinked]


def test_relink_by_a_relative_old_root_moves_the_project(client, tmp_path: Path, moved: dict):
    assert _data(client(["init", "--relink", "../old"])) == {**moved, "root_path": str(tmp_path / "new")}


def test_relink_of_an_unknown_reference_is_not_found_and_changes_nothing(client, moved: dict):
    unknown = "0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d"
    error = _error(client(["init", "--relink", unknown]))
    assert (error["type"], unknown in error["message"], "unlit projects" in error["message"]) == ("ProjectNotFoundError", True, True)
    assert _data(client(["projects"])) == [moved]


def test_relink_onto_another_projects_root_is_refused_and_the_store_stays_writable(client, tmp_path: Path, monkeypatch):
    for folder in ("a", "b", "c"):
        (tmp_path / folder).mkdir()
    monkeypatch.chdir(tmp_path / "a")
    a = _data(client(["init"]))
    monkeypatch.chdir(tmp_path / "b")
    b = _data(client(["init"]))
    error = _error(client(["init", "--relink", a["id"]]))
    assert (error["type"], [part in error["message"] for part in (b["root_path"], b["name"], b["id"])]) == (
        "ProjectAlreadyExistsError", [True, True, True])
    assert _data(client(["projects"])) == [a, b]
    monkeypatch.chdir(tmp_path / "c")
    assert _data(client(["init"]))["root_path"] == str(tmp_path / "c")


@pytest.mark.parametrize("flag", ["--pretty", "--human"])
def test_relink_pretty_is_text_holding_the_new_root(client, tmp_path: Path, moved: dict, flag):
    result = client(["init", "--relink", str(tmp_path / "old"), flag])
    assert (result.exit_code, result.stdout.startswith("{'id': '"), str(tmp_path / "new") in result.stdout) == (0, True, True)


def test_relink_pretty_of_an_unknown_reference_is_the_error_line(client, moved: dict):
    result = client(["init", "--relink", "nowhere", "--pretty"])
    shown = "Error (ProjectNotFoundError): no project with id or root path nowhere; see `unlit projects`\n"
    assert (result.exit_code, result.stdout) == (1, shown)


def test_relink_without_a_value_is_a_usage_error(client, repo: Path):
    assert client(["init", "--relink"]).exit_code == 2


def test_init_help_mentions_relink(client):
    assert "--relink" in re.sub(r"\x1b\[[0-9;]*m", "", client(["init", "--help"]).output)


def test_relink_by_id_twice_answers_the_same_project(client, moved: dict):
    first = _data(client(["init", "--relink", moved["id"]]))
    assert (_data(client(["init", "--relink", moved["id"]])), _data(client(["projects"]))) == (first, [first])


def test_relink_with_an_empty_name_keeps_the_name(client, moved: dict):
    assert _data(client(["init", "--relink", moved["id"], "--name", ""]))["name"] == "old"


def test_after_a_relink_the_old_folder_registers_as_a_new_project(client, tmp_path: Path, monkeypatch, moved: dict):
    relinked = _data(client(["init", "--relink", moved["id"]]))
    (tmp_path / "old").mkdir()
    monkeypatch.chdir(tmp_path / "old")
    fresh = _data(client(["init"]))
    assert (fresh["id"] != moved["id"], fresh["root_path"], _data(client(["projects"]))) == (True, str(tmp_path / "old"), [relinked, fresh])
```

The `moved` fixture follows `brd:test_cli.py:109-121`: it registers `tmp_path/old`, seeds a card owned by it with stdlib `sqlite3`, renames the folder to `new` and moves into it. `tmp_path` is already a physical path, so `str(tmp_path / "old")` is the root `init` stored.

- [ ] **Step 7: Run them to verify they fail**

Run: `timeout 300 uv run pytest -q tests/cli/commands/test_projects.py tests/acceptance/test_projects.py`
Expected: `24 failed, 67 passed` (the output says `No such option: --relink`, exit code 2, so the shown text, the exit code and `--help` differ). Every existing test passes, and so do two new ones that hold before the change: the rendering row `without a reference init registers` and `test_relink_without_a_value_is_a_usage_error`.

- [ ] **Step 8: Write the command**

Replace `unlit/cli/commands/projects.py` with:

```python
from dataclasses import asdict
from pathlib import Path

import typer

from unlit.cli.dependencies import projects_controller
from unlit.cli.terminal import refuse, render
from unlit.modules.projects.contract import InitProject, Listed, ListProjects, NotFound, Registered, Relinked, RelinkProject, RootTaken

_Pretty = typer.Option(False, "--pretty", "--human", help="Human-readable output.")
_Name = typer.Option(None, "--name", help="Override the default project name.")
_Relink = typer.Option(
    None,
    "--relink",
    metavar="OLD-ROOT-OR-ID",
    help="Point an existing project (by id or old root path) at the current directory instead of registering a new one, "
    "e.g. after moving the repo.",
)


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


def register(cli: typer.Typer) -> None:
    """Add `init` and `projects` to `cli` as top-level commands."""
    cli.command()(init)
    cli.command()(projects)
```

The branch is `relink is not None`, so `--relink ""` takes the relink path and is answered not found by the module. The help sentence is one string split over two literals; check it reads, joined, exactly `Point an existing project (by id or old root path) at the current directory instead of registering a new one, e.g. after moving the repo.` Options appear in the order `--name`, `--relink`, `--pretty`/`--human`.

- [ ] **Step 9: Run the CLI and acceptance tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/cli tests/acceptance`
Expected: all pass.

- [ ] **Step 10: Run the three gates**

Run: `timeout 300 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all tests pass; `All checks passed!`; `OK: no violations`.

- [ ] **Step 11: Try it by hand (optional, touches only `/tmp`)**

From the repository root:

```bash
REPO="$(pwd)"; export XDG_DATA_HOME=/tmp/relink-try/data
mkdir -p /tmp/relink-try/old && cd /tmp/relink-try/old && uv run --project "$REPO" unlit init
cd /tmp/relink-try && mv old new && cd new && uv run --project "$REPO" unlit init --relink ../old
cd "$REPO"; unset XDG_DATA_HOME
```

Expected: the second command prints the same id as the first, with `root_path` `/tmp/relink-try/new`.

- [ ] **Step 12: Commit**

```bash
git add unlit/cli tests/cli tests/acceptance/test_projects.py
git commit -m "feat: unlit init --relink, answering as brd does, with brd's error envelope"
```

---

## Self-review against the spec

- Outcome 1 (errors): Task 1 Step 5. Outcome 2 (`old_root`): Task 1 Steps 1-4, the spec's seven rows exactly. Outcome 3 (port, contract docstring): Step 8. Outcome 4 (adapter: `BEGIN IMMEDIATE`, by id then by root, `COALESCE`, `IntegrityError` → `ProjectRootTaken` or re-raise, rollback on any exception, commit, read back by id, `_COLUMNS`/`_project` reused): Step 8. Outcome 5 (service, `name or None`): Step 14. Outcome 6 (contract, `__all__`): Step 12. Outcome 7 (controller): Step 14. Outcome 8 (CLI `refuse`, `init --relink`, literals in `cli/`, no change to dependencies/bootstrap/conftest): Task 2 Steps 3, 8. Outcome 9 (fake): Step 13. Outcome 10 (tests): unit `old_root` table (7 rows), adapter tests (spec's six bullets: by id with all and old root gone, name, by old root and not found, root taken + store writable, same root, second client), integration table (spec's 16 rows; `given`/`when`/`then` only, body `controller(**given).relink(when) == then`) and the two standalone no-change tests, terminal tests (byte-exact line, `é` escaped, pretty `Error (CardNotFoundError): no card`), rendering (relinked JSON/pretty/human, not found JSON/pretty, root taken JSON/pretty, sent commands incl. `--relink ""` and plain `init`, help with borders removed), acceptance (by old root with seeded card, by id with name, relative, unknown id, root taken + third folder, pretty/human, pretty unknown, no value exit 2, help).
- Error paths table: every row has a test, except store locked > 10 s and cwd gone, which propagate as in 02.2.1 and are untested here as there; `IntegrityError` with no project at the new root cannot be produced with this schema (only `root_path` is `UNIQUE` among updated columns), so the re-raise is code without a test, as the spec allows.
- Not ported: as the spec lists; nothing here ports them.
- Types: `relink` on port/adapter/fake `(ref, old_root, root_path, name)`, on service `(root, ref, name)`, on controller `(cmd)`; `NotFound.ref`, `RootTaken.root_path`/`.other`; `refuse(type, message, *, pretty)` — the same names in every task.
- Every code block was run in a scratch worktree at `98a9028`: after Task 1 alone the gates were clean (243 tests), after Task 2 they were clean (272 tests).
<!-- task-pipeline: validated -->
