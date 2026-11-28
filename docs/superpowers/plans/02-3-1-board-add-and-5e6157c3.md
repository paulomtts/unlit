# 02.3.1 board: `add` and `show` a card — spec

Card `5e6157c3`, story 3 (Cards) of phase 02, first subtask. Built on 02.2.3 (`2090cb8d`, present at `43b1118`).
Parent design: `docs/superpowers/specs/2026-11-28-phase-02-board-design.md` (cited as *design*, by line). Earlier
spec: `docs/superpowers/specs/02-2-3-projects-forget-2090cb8d.md` (*02.2.3*), by line. Source ported:
`/home/mtts/Code/brd` at `b2635ed`, read-only (cited as `brd:<file>:<line>`).

## Intent

The `board` module is born with its first two commands, and `board` learns the current project from `projects`:

- **`unlit add --title T [--description D] [--parent ID]`** creates a card in the current project, status `todo`, and
  answers its detail exactly as `brd`'s `card_detail` does.
- **`unlit show ID`** answers a card's detail, whichever project owns it, followed by that owner as `project`.
- A `--parent` must be a card of the current project: an unknown id and another project's card are refused with
  `brd`'s `CardNotFoundError` and its two messages. `show` refuses only an unknown id (it is global).
- Both commands, run outside every registered project, answer `brd`'s `ProjectNotFoundError`.
- `projects` gains a "find the current project" use case, and `board` reaches it through a port of its own filled by
  an adapter over the `projects` controller (design l. 105-107; architecture.md section 6).

## Inherited constraints

| Constraint | Source |
|---|---|
| Rewrite into the rings, not a copy; `brd`'s tests ported as scenarios | design l. 32-35, 81 |
| Board behaviour is not changed; oddities are ported as they are | design l. 48 |
| Same JSON envelope, field names, `error.type`, exit codes; ids and timestamps compared by shape | design l. 20-22, 153-157 |
| Errors are one JSON line on stdout; `error.type` is `brd`'s error class name; exit 0 or 1 | design l. 153-155 |
| Agent-facing text says `unlit` where `brd`'s says `brd` | design l. 156-157; 02.2.3 "Decisions recorded" |
| Two modules: `projects` (the registry) and `board`; `board` learns the current project through its own port, filled by an adapter wrapping the `projects` controller | design l. 105-107 |
| Board commands are top level (`unlit add`, not `unlit board add`) | design l. 108-110 |
| Ids are full uuid4 strings matched exactly; no prefix matching | design l. 132 |
| A command acts on the current project (deepest registered folder at or above the cwd); a foreign id is refused with the owner's name; `show` is global | design l. 138-140 |
| Status: stored `todo` … `archived`; `blocked` is derived | design l. 127-131 |
| Schema is `brd`'s v5 as this store's version 1 (tables, triggers already exist); `BEGIN IMMEDIATE` for writes that must not interleave | design l. 113-115 |
| Clock and new ids through the kernel ports; the working directory is read in `cli/` and passed in | design l. 120-121 |
| No SQL outside `adapters/` and `platform/`; clock, ids, environment not read outside `bootstrap/`, `platform/` (cwd in `cli/`) | design l. 60-61 |
| No loosening, no baseline, no edit of `tests/architecture/test_rules.py` or the profile | design l. 57-59; `AGENTS.md` |
| The three gates pass with this subtask alone; it is a vertical slice | design l. 67-71; card |
| No `#` comments in `unlit/` or `tests/`; docstrings state a contract only | design l. 65-66; card |
| No new runtime dependency; stdlib `sqlite3` | design l. 72-73 |
| Use case = one Given/When/Then table over the controller with fakes, a row per `Result` variant; adapters on a real SQLite file; each command has rendering and acceptance tests | design l. 161-167 |
| A `brd` scenario with no place here is listed as not ported, with the reason | design l. 168-169 |
| Board failures use `cli/terminal.py`'s `refuse`, successes `render` | 02.2.3 l. 27 (its §8) |
| Do not push, do not run `uv tool install`, do not touch `~/.local` | card |

## Behaviour ported from `brd`

`brd:src/brd/cli/cards.py:11-49`, `brd:src/brd/core.py:150-229`, `brd:src/brd/views.py:21-38,80-98`,
`brd:src/brd/db.py:594-646,709-713`, `brd:src/brd/entities.py:41-45`, `brd:src/brd/cli/_app.py:73-105`.

### Order of checks (both commands)

1. The current project of `Path.cwd().resolve()` is found first (`brd:cli/_app.py:73-105`), by the rule of 02.2.3
   l. 35-51 (unchanged). None: `ProjectNotFoundError`, message exactly
   ``f"no registered project at or above {start}; run `unlit init` there"``, exit 1, nothing written. This holds for
   `show` too, although `show` then reads any project's card (`brd:test_cli.py:395-413`).
2. Then the command's own checks, below.

### `add`

Signature, in this order (Typer options): `--title` (string, **required**, help `Card title.`), `--description`
(string, optional, help `Card description.`), `--parent` (string, optional, help `Parent card id.`). Command help
(the docstring): `Create a card.` No `--blocked-by`, no `--pretty`/`--human` in this subtask (see Out of scope).
A missing `--title` is Typer's usage error: exit 2, message on stderr, not an envelope, nothing written (as `brd`).

1. `--parent` given (test `is not None`, so `--parent ""` counts) — `brd:core.py:160-171,202-203`:
   - no row in `cards` with that id (an unknown id, `""`, or the id of an issue or document): `CardNotFoundError`,
     message `f"no card with id {parent_id}"` (with `""` the message ends in a space: ported as is);
   - a card owned by another project: `CardNotFoundError`, message exactly
     `f"no card with id {parent_id} in this project; it belongs to project {owner.name} ({owner.id})"`
     (`brd:entities.py:41-45`, `brd:test_project_scope.py:202-206`).
   Either refusal writes nothing.
2. A new card: `id` a fresh uuid4 as a string (from the id port), `title` and `description` as given (an empty title
   or description is stored as `""`, no trimming; no `--description` stores NULL), `status` `"todo"`, `parent_id` as
   given, `created_at` and `updated_at` both `clock.now().isoformat()` (one reading: equal strings;
   `brd:test_core.py:847`).
3. Stored in one atomic write (`BEGIN IMMEDIATE`; `entities(id, 'card', project_id)` then the `cards` row; commit;
   any exception rolls back before it propagates) (`brd:db.py:626-641`). Visible to a fresh connection right after
   (`brd:test_db.py:724`). The schema's trigger `cards_parent_project_insert` stays as a second guard; the service's
   check comes first, so the trigger never fires from `add`.
4. Answer: the card detail below, **without** a `project` key (`brd:cli/cards.py:34`).

### `show`

Signature: argument `ID` (string, required, help `Id of the card, issue, or document to show.`). Command help:
`Show a card, issue, or document in full.` (both `brd`'s verbatim; see Decisions). No `--pretty`/`--human`.

1. No row in `cards` with that id: `CardNotFoundError`, message `f"no card, issue, or document with id {card_id}"`
   (`brd:views.py:82-83`). Note this text differs from `add`'s unknown-parent text. In this subtask an issue or
   document id gets this answer too (see Decisions).
2. A card of **any** project is shown (no foreign refusal; `brd:test_cli.py:1198`): its detail, then
   `"project": {"id": owner.id, "name": owner.name}` of the project that **owns the card**, which may differ from the
   current project (`brd:views.py:84-98`).
3. Reads only: no row changes.

### The card detail

One JSON object, keys in exactly this order (`brd:views.py:21-38`):

| key | value in this subtask |
|---|---|
| `id` | the card's id |
| `kind` | `"card"` |
| `title` | as stored |
| `description` | as stored; `null` when none |
| `status` | the stored status (see Decisions: no blocker can exist yet, so it equals `brd`'s derived status) |
| `parent_id` | as stored; `null` when none |
| `created_at` | as stored |
| `updated_at` | as stored |
| `blocked_by` | `[]` |
| `blockers` | `[]` |
| `children` | ids of the cards whose `parent_id` is this card, `ORDER BY created_at` (`brd:db.py:709-713`); `[]` for `add` |
| `comments` | `[]` |
| `refs` | `[]` |
| `referenced_by` | `[]` |
| `project` | `show` only, last: `{"id", "name"}` of the owner |

Output: success `{"ok": true, "data": <detail>}` on one line through `render(..., pretty=False)` (`json.dumps`
defaults: `ensure_ascii`, `", "`/`": "` separators, as `brd:output.py:49`); exit 0. Failures through
`refuse(type, message, pretty=False)`; exit 1.

## Required outcome

Run `uv run xarch where <path>` before creating each file. Names are the spec's; the planner may refine them within
the naming table of `docs/project/architecture.md` section 8.8 (Result variants one word, unions `<Verb>Result`).
Every package folder gets an `__init__.py`, as `modules/projects` has, and so does every new test folder
(`tests/modules/board/`, `…/domain/`, `…/application/`, `…/adapters/`): `test_published.py` already exists under
other modules, and pytest needs the packages to tell the files apart. `modules/board/` also needs an
`application/logic/` folder holding only an empty `__init__.py`: `xarch check` (`structure`) requires the module's
full skeleton, although this subtask adds no pure rule.

### 1. `projects`: finding the current project as a use case

- `contract/commands.py`: `FindCurrentProject(cwd: Path)`.
- `contract/results.py`: `Found(project: Project)`; `FindCurrentProjectResult = Found | NothingAbove` (reusing
  02.2.3's `NothingAbove(start)`).
- `contract/__init__.py`: the three new names in `__all__`.
- `application/controller.py`: `find_current(cmd: FindCurrentProject) -> FindCurrentProjectResult`: calls the
  existing `service.current(cmd.cwd)`; `NoProjectAbove` → `NothingAbove(e.start)`; else `Found(project)`. No service
  change.

### 2. Board domain — `unlit/modules/board/domain/`

- `published.py`:
  - `Card(id: str, title: str, description: str | None, status: str, parent_id: str | None, created_at: str,
    updated_at: str)`, frozen; docstring: its fields, in this order, open the card detail.
  - `Owner(id: str, name: str)`, frozen: the project that owns a card, as `show` names it.
  - `CardDetail(card: Card, children: tuple[str, ...], owner: Owner)`, frozen: what `show` answers.
  (Composition, not a repeated field list, so no-twins does not see a copy of `Card`; `Owner` has two fields and is
  not a twin of `projects`' four-field `Project`.)
- `errors.py`: `NoCurrentProject(start: str)`, `CardNotFound(card_id: str)`, `CardInOtherProject(card_id: str,
  owner: Owner)`; plain `Exception` subclasses holding their values, as `projects/domain/errors.py` does.

### 3. Board ports — `unlit/modules/board/application/ports/`

- `card_repo.py`, `CardRepo` (read back: has a fake):
  - `add(project_id: str, card: Card) -> None`: store the card as an entity of that project, atomically.
  - `get(card_id: str) -> Card | None`: the card with exactly that id, any project; `None` otherwise (also for an
    issue or document id).
  - `owner(entity_id: str) -> Owner | None`: the project owning the entity, any kind; `None` for an unknown id.
  - `children(card_id: str) -> tuple[str, ...]`: ids of its direct children, oldest `created_at` first.
- `current_project.py`, `CurrentProject` (read back: has a fake): `at(cwd: Path) -> Owner | None`: the project the
  folder belongs to, `None` when it belongs to none.

### 4. Board service — `unlit/modules/board/application/services/card_service.py`

`CardService(repo: CardRepo, current: CurrentProject, clock: Clock, ids: IdSource)`.

- `add(cwd: Path, title: str, description: str | None, parent_id: str | None) -> Card`: owner = current project
  (`None` raises `NoCurrentProject(str(cwd))`); if `parent_id is not None`: `repo.get(parent_id)` `None` raises
  `CardNotFound(parent_id)`; `repo.owner(parent_id)` whose `id` differs from the current project's raises
  `CardInOtherProject(parent_id, that owner)`; build the `Card` (§ `add` step 2), `repo.add(current.id, card)`,
  answer the card.
- `show(cwd: Path, card_id: str) -> CardDetail`: current project first (as above, its value unused); `repo.get`
  `None` raises `CardNotFound(card_id)`; answer `CardDetail(card, repo.children(card_id), repo.owner(card_id))`.
  (A card row always has an owner: `cards.id` references `entities`, which references `projects`.)

### 5. Board contract — `unlit/modules/board/contract/`

- `commands.py`: `AddCard(cwd: Path, title: str, description: str | None, parent_id: str | None)`,
  `ShowCard(cwd: Path, card_id: str)`.
- `results.py`: `Added(card: Card)`, `Shown(detail: CardDetail)`, `Outside(start: str)`, `Missing(card_id: str)`,
  `Foreign(card_id: str, owner: Owner)`; `AddCardResult = Added | Outside | Missing | Foreign`;
  `ShowCardResult = Shown | Outside | Missing`.
- `__init__.py`: those, plus `Card`, `Owner`, `CardDetail` re-exported from `domain/published.py`, in `__all__`.

### 6. Board controller — `unlit/modules/board/application/controller.py`

`BoardController(service: CardService)`:
- `add(cmd: AddCard) -> AddCardResult`: `NoCurrentProject` → `Outside(e.start)`; `CardNotFound` →
  `Missing(e.card_id)`; `CardInOtherProject` → `Foreign(e.card_id, e.owner)`; else `Added(card)`.
- `show(cmd: ShowCard) -> ShowCardResult`: `NoCurrentProject` → `Outside`; `CardNotFound` → `Missing`; else
  `Shown(detail)`.

### 7. Board adapters — `unlit/modules/board/adapters/`

- `db_card_repo.py`, `DbCardRepo(client: SqliteClient)`, over `connect()` as `DbProjectRepo` does:
  - `add`: `BEGIN IMMEDIATE`; `INSERT INTO entities (id, kind, project_id) VALUES (?, 'card', ?)`;
    `INSERT INTO cards (id, title, description, status, parent_id, created_at, updated_at) VALUES (?, …)`; commit;
    any exception rolls back, then propagates.
  - `get`: `SELECT <the seven columns> FROM cards WHERE id = ?`.
  - `owner`: `SELECT projects.id, projects.name FROM entities JOIN projects ON projects.id = entities.project_id
    WHERE entities.id = ?` (`brd:db.py:594-600`).
  - `children`: `SELECT id FROM cards WHERE parent_id = ? ORDER BY created_at` (`brd:db.py:709-713`).
  - Parameters always bound. The row-to-`Card` mapper is private to this file and must not duplicate
    `db_project_repo.py`'s `_project` (no-duplicates).
- `projects_current_project.py`, `ProjectsCurrentProject(projects: _Projects)`: the only board file naming
  `projects`, importing only `unlit.modules.projects.contract` (as a package). A private `Protocol` `_Projects` with
  `find_current(cmd: FindCurrentProject) -> FindCurrentProjectResult`. `at(cwd)`: `Found(p)` → `Owner(p.id, p.name)`;
  `NothingAbove(_)` → `None`.

### 8. CLI — `unlit/cli/commands/board.py` (new)

- `add(ctx, title = Option(..., "--title", help="Card title."), description = Option(None, "--description",
  help="Card description."), parent = Option(None, "--parent", help="Parent card id."))`, docstring
  `Create a card.`; sends `AddCard(Path.cwd().resolve(), title, description, parent)`.
- `show(ctx, entity_id = Argument(..., help="Id of the card, issue, or document to show."))`, docstring
  `Show a card, issue, or document in full.`; sends `ShowCard(Path.cwd().resolve(), entity_id)`.
- Rendering by `match` on the result: `Added(card)` → `render(detail(card, ()), pretty=False)`; `Shown(d)` →
  `render({**detail(d.card, d.children), "project": {"id": d.owner.id, "name": d.owner.name}}, pretty=False)`;
  `Outside(start)` → `refuse("ProjectNotFoundError", <at-or-above message>, pretty=False)`; `Missing(id)` →
  `refuse("CardNotFoundError", "no card with id {id}" for add / "no card, issue, or document with id {id}" for show)`;
  `Foreign(id, owner)` → `refuse("CardNotFoundError", <foreign message>)`. `detail` is a private helper of this file
  building the 14-key dict of "The card detail" in order. `error.type` strings stay literals here.
- `register(cli: Typer) -> None` adds `add` then `show` at the top level; docstring names both.
- `unlit/cli/dependencies.py`: `board_controller(ctx) -> BoardController` (`ctx.obj.board`).
- The at-or-above message text already exists in `cli/commands/projects.py` for `forget`; if a shared copy would be
  reported by no-duplicates, keep one literal per command (it is one f-string, under the 4-statement threshold).

### 9. Wiring — `unlit/bootstrap/app.py`

- `App` gains `board: BoardController`.
- `board = BoardController(CardService(DbCardRepo(store), ProjectsCurrentProject(projects), SystemClock(),
  RandomIds()))`, after `projects` is built, on the same `store`.
- `board_commands.register(cli)` after `projects_commands.register(cli)`.

### 10. Test support

- `tests/fakes/fake_card_repo.py`, `FakeCardRepo(owners: Iterable[Owner] = (), cards: Iterable[tuple[str, Card]] =
  ())` (pairs of owner id and card): `add` records; `get` exact match; `owner` the `Owner` whose id the card was
  stored with, `None` otherwise; `children` by `created_at`, ties in insertion order.
- `tests/fakes/fake_current_project.py`, `FakeCurrentProject(owner: Owner | None)`: `at(cwd)` answers `owner`.
- `tests/modules/board/builders.py`: `NOW`, `AN_ID` (a uuid4), `HOME = Owner(<uuid4>, "home")`,
  `AWAY = Owner(<uuid4>, "away")`, `a_card(id=…, title="t", description=None, status="todo", parent_id=None,
  created_at=…)` (updated_at = created_at).
- `tests/modules/board/application/helpers.py`: `controller(owners=(HOME, AWAY), cards=(), current=HOME, now=NOW,
  ids=(AN_ID,)) -> BoardController` over the fakes and `FakeClock`/`FakeIdSource`.
- `tests/cli/conftest.py`: `_Obj` and `build(...)` gain `board: BoardController | None = None`, and
  `board_commands.register(cli)`.

## Tests

Tables use `pytest.mark.parametrize(..., [pytest.param(..., id="...")])`; ported scenarios carry their `brd` origin
in the id where useful, never in a `#` comment. Ids below are `C1`, `P1`… as fixed uuid4 strings in builders.

**unit — `tests/modules/board/domain/test_published.py`.** Reason: domain values; pins the field order the detail
relies on. `fields(Card)` names are `id, title, description, status, parent_id, created_at, updated_at`; `Owner` is
`id, name`; `CardDetail` is `card, children, owner`.

**integration — `tests/modules/board/application/test_add_card.py`.** Reason: the use case through the real
controller and service with fakes, one table, `controller(**given).add(when) == then`. `new = a_card(id=str(AN_ID),
created_at=NOW.isoformat())` with the fields of the row.

| id | given | when `AddCard(cwd, title, description, parent_id)` | then |
|---|---|---|---|
| a card with a title only is todo (`brd:test_cli.py:344`, `test_core.py:256`) | — | `("/r/home", "My card", None, None)` | `Added(new)` |
| the description is stored (`brd:test_cli.py:361`) | — | `(…, "My card", "the details", None)` | `Added(new, description="the details")` |
| an empty title and description are kept as given | — | `(…, "", "", None)` | `Added(title "", description "")` |
| a child of a card of this project (`brd:test_core.py:263`) | `(HOME.id, P1)` | `(…, "Child", None, P1.id)` | `Added(parent_id=P1.id)` |
| an unknown parent (`brd:test_cli.py:353`, `test_core.py:271`) | — | `(…, "Child", None, <fresh uuid4>)` | `Missing(<that>)` |
| an empty parent id is looked up, not ignored | — | `(…, "Child", None, "")` | `Missing("")` |
| a parent of another project (`brd:test_cli.py:943`, `test_project_scope.py:202`) | `(AWAY.id, F1)` | `(…, "t", None, F1.id)` | `Foreign(F1.id, AWAY)` |
| outside every project (`brd:test_cli.py:395`) | `current=None` | `("/elsewhere", "X", None, None)` | `Outside("/elsewhere")` |
| outside wins over a bad parent | `current=None` | `("/elsewhere", "X", None, "nope")` | `Outside("/elsewhere")` |

Beside the table, on one `controller(...)`: after `Added(new)`, `show(ShowCard(cwd, new.id))` answers
`Shown(CardDetail(new, (), HOME))`; `created_at == updated_at` (`brd:test_core.py:847`); after each refusal
`show` of the would-be id answers `Missing` (nothing stored). This applies to the
parent refusals only (`Missing`, `Foreign`): with `current=None`, `show` itself answers `Outside`.

**integration — `tests/modules/board/application/test_show_card.py`.** Reason: as above, `ShowCardResult`.

| id | given | when `ShowCard(cwd, id)` | then |
|---|---|---|---|
| a card of this project (`brd:test_cli.py:416`) | `(HOME.id, C1)` | `(…, C1.id)` | `Shown(CardDetail(C1, (), HOME))` |
| its children, oldest first (`brd:test_cli.py:430`) | `C1`; `K2` (parent C1, later), `K1` (parent C1, earlier) | `(…, C1.id)` | `Shown(CardDetail(C1, (K1.id, K2.id), HOME))` |
| a child names its parent and has no children | as above | `(…, K1.id)` | `Shown(CardDetail(K1, (), HOME))` |
| a card of another project, with its owner (`brd:test_cli.py:1198`) | `(AWAY.id, F1)` | `(…, F1.id)` | `Shown(CardDetail(F1, (), AWAY))` |
| a stored status is shown as it is | `C1` with status `in_progress` | `(…, C1.id)` | `Shown(… status in_progress …)` |
| an unknown id (`brd:test_cli.py:452`) | — | `(…, "nope")` | `Missing("nope")` |
| an id is matched exactly, no prefix (design l. 132) | `C1` | `(…, C1.id[:8])` | `Missing(C1.id[:8])` |
| outside every project, even for a known card (`brd:test_cli.py:395`) | `C1`, `current=None` | `("/elsewhere", C1.id)` | `Outside("/elsewhere")` |

**integration — `tests/modules/projects/application/test_find_current_project.py`.** Reason: the new
`FindCurrentProjectResult` needs its table (scenario-coverage). With 02.2.3's builders: `A` at `/r/repo`, `B` at
`/r/repo/inner`. Rows: at the root → `Found(A)`; from a subfolder → `Found(A)`; nested, inner wins → `Found(B)`;
a sibling with a common prefix (`/r/repo2`) → `NothingAbove("/r/repo2")`; nothing registered → `NothingAbove(…)`.

**unit (adapter) — `tests/modules/board/adapters/test_db_card_repo.py`.** Reason: the SQL on a real SQLite file in
`tmp_path` (design l. 164). Client from platform tables `Migration(1, (*PROJECTS, *ENTITIES, *CARDS, *ISSUES))`
(`ISSUES` for the seeded issue row); projects seeded with stdlib `sqlite3`.
- `add` then `get` answers the same `Card` (`brd:test_db.py:576`); a NULL description and parent read back `None`.
- `get` of an unknown id → `None` (`:585`); of an `issue` entity's id (seeded `entities` + `issues` rows) → `None`.
- after `add`, a separate plain `sqlite3` connection sees the `entities` row with kind `card` and the project id, and
  the `cards` row (`brd:test_db.py:724`, `brd:test_core.py:428`).
- `owner` of a card → its project's `Owner`; of an issue entity → its project; unknown → `None`.
- `children`: three children inserted out of `created_at` order come back oldest first; a card with none → `()`;
  a grandchild is not a child.
- the trigger still guards: `add` of a card whose `parent_id` is another project's card raises
  `sqlite3.IntegrityError` matching `same project`, and neither its `entities` nor its `cards` row exists
  afterwards (rolled back) (`brd:test_db.py:856`).
- a failed `add` (duplicate id) leaves no lock: a following `add` succeeds.

**unit (adapter) — `tests/modules/board/adapters/test_projects_current_project.py`.** Reason: the translation of the
`projects` contract into the port's answer. A small stub class with `find_current` answering a fixed result (a
stand-in for the controller in a unit test, typed by the adapter's protocol):
`Found(Project(id, name, root, created))` → `Owner(id, name)`; `NothingAbove("/x")` → `None`; the stub received
`FindCurrentProject(cwd)` with the given `cwd`.

**rendering — `tests/cli/commands/test_board.py`.** Reason: what each `Result` shows, `Mock(spec=BoardController)`
from `tests/cli/conftest.py`; output only, never an exit code. A rendering test may take test code only from
`tests/cli/` (`xarch where`), so it defines its own `Card` and `Owner` constants (`C`, `AWAY`) in the file, as
`tests/cli/commands/test_projects.py` does; the acceptance test likewise imports nothing from
`tests/modules/board/` or `tests/fakes/`.
- `add --title T` with `Added(C)` → exactly one line, `json.loads` equal to `{"ok": true, "data": {…}}` with the 14
  keys **in order** (compare `list(data)`), `children` `[]`, the empty lists, `description`/`parent_id` `null`, no
  `project`.
- `show ID` with `Shown(CardDetail(C, ("k1","k2"), AWAY))` → the same 14 keys in order, `children` `["k1","k2"]`,
  then `project` `{"id": AWAY.id, "name": "away"}` as the 15th key.
- `Outside("/r/x")` (both commands) → `{"ok": false, "error": {"type": "ProjectNotFoundError", "message":
  "no registered project at or above /r/x; run `unlit init` there"}}`.
- `add` `Missing("nope")` → `CardNotFoundError`, `no card with id nope`; `show` `Missing("nope")` →
  `CardNotFoundError`, `no card, issue, or document with id nope`.
- `Foreign("f1", AWAY)` → `CardNotFoundError`, `f"no card with id f1 in this project; it belongs to project away
  ({AWAY.id})"`.
- the sent command: `add --title T` → `AddCard(Path.cwd().resolve(), "T", None, None)`; with `--description D
  --parent P` → `(…, "T", "D", "P")`; `--parent ""` → `(…, "")`; `show X` → `ShowCard(Path.cwd().resolve(), "X")`.
- `add` without `--title`: the controller is not called (`assert_not_called`), output mentions `--title`.
- `add --help` shows the three option help texts and `Create a card.`; `show --help` shows the argument help and
  `Show a card, issue, or document in full.` (compare after 02.2.3's whitespace normalisation).
- A non-ASCII title (`"café ✓"`) is rendered with `\u` escapes, as `json.dumps` default.

**acceptance — `tests/acceptance/test_cards.py`.** Reason: the commands through the real wiring on a temporary store
(design l. 89, 165-167). Uses the `client`/`settings` fixtures; `monkeypatch.chdir`; each row asserts the exit code
and the parsed envelope.
- `init`, `add --title "My card"` exits 0: `ok` true, `title` `My card`, `status` `todo`, `id` a uuid4, `created_at
  == updated_at` and parses as an aware ISO time; keys in the detail order (`brd:test_cli.py:344`).
- `add --description "the details"` stores it (`:361`).
- `add --parent nope` exits 1, `CardNotFoundError`, `no card with id nope` (`:353`); no card row was written.
- `add` outside every project and `show <any>` outside exit 1, `ProjectNotFoundError`, at-or-above message with the
  resolved cwd; no store row written (`brd:test_cli.py:395`).
- `show <id>` of a fresh card exits 0 with `status` `todo`, `children` `[]`, `blocked_by` `[]` and `project` `{id,
  name}` of the project `projects` lists (`:416`).
- parent and child: `show parent` lists `[child]`; `show child` has `parent_id` the parent and `children` `[]`
  (`:430`, without its blocker part).
- `show nope` exits 1, `CardNotFoundError`, `no card, issue, or document with id nope` (`:452`).
- two projects `home` and `away` (each `init` in its folder); a card in `away`; from `home`:
  `add --parent <away card>` exits 1, `CardNotFoundError`, message contains `belongs to project away (<away id>)`
  (`brd:test_cli.py:943`); `show <away card>` exits 0 with `project` = `away`'s `{id, name}`, and `show <home card>`
  with `home`'s (`:1198`).
- `add` without `--title` exits 2.

### Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all clean with this change alone.

## Error paths

| Condition | Required behaviour |
|---|---|
| `add`/`show` outside every registered root | `ProjectNotFoundError`, at-or-above message with the resolved cwd, exit 1, nothing written (checked before anything else) |
| `add --parent ID`, no card with that id (incl. `""`, an issue or document id) | `CardNotFoundError`, `no card with id {ID}`, exit 1, nothing written |
| `add --parent ID`, a card of another project | `CardNotFoundError`, `no card with id {ID} in this project; it belongs to project {name} ({id})`, exit 1, nothing written |
| `show ID`, no card with that id (incl. a prefix, an issue or document id) | `CardNotFoundError`, `no card, issue, or document with id {ID}`, exit 1 |
| `show ID` of another project's card | success, with that project as `project` |
| `add` without `--title`; `--pretty`, `--human` or `--blocked-by` given | Typer usage error, exit 2, not an envelope (options not in this subtask) |
| A write fails in the store (trigger, constraint, lock) | the transaction is rolled back; the exception propagates uncaught, as 02.2.3 l. 412 |

## Decisions recorded

- **"A foreign or unknown id is refused" applies to `--parent` and to `show`'s unknown id only.** `brd`'s `show` is
  global (design l. 140, `brd:test_cli.py:1198`): it shows another project's card with its owner. Parity wins.
- **`show` of an issue or a document id answers `CardNotFoundError` with `show`'s unknown-id message.** No `unlit`
  command can create either yet; stories 4 and 5 add their detail (design l. 182-185). The help texts keep `brd`'s
  wording ("card, issue, or document") so they need no change later.
- **`status` is the stored status.** `brd` derives it (`brd:core.py:24-58`), but every input of the derivation
  (a `blocked_by` row, an open issue) is unwritable in this subtask, so for every card it can reach both are equal.
  The derivation lands with `block`/`--blocked-by`.
- **`children` is computed for real**, not fixed at `[]`, since `--parent` exists here.
- **The current project comes from a new `projects` use case**, as 02.2.3 l. 422-423 promised, wrapped by
  `ProjectsCurrentProject` (architecture.md section 6). `Owner` is board's word for it, with only `id` and `name`.
- **Links in a description are not indexed** (`brd:core.py:226-227` reindexes `[[…]]`): references are story 5;
  `refs`/`referenced_by` read `[]`.

## Not ported, with the reason

- `brd:test_cli.py:369-388` (`add --blocked-by`), the blocker half of `:430`, `brd:test_core.py:263`'s blocker
  assertion, `:274`: blockers are a later subtask of this story.
- `brd:test_pretty.py` and every `--pretty` case of `add`/`show`: `--pretty` is out of scope by the card.
- `show` of issues and documents (`brd:views.py:90-95`), document sync on `show` (`:89`): stories 4-5.
- `brd:test_cli.py:395-413`'s rows for `list`, `update`, `block`, `unblock`, `tree`, `next`: those commands do not
  exist yet; their rows come with them.
- `brd:test_db.py:856`'s `UPDATE` half (re-parenting through the trigger): `update` is a later subtask.

## Out of scope

- `--blocked-by`, blockers and derived status, comments, references and link reindexing, `--pretty`/`--human`,
  issues and documents in `show` (card).
- `list`, `update`, `delete`, `block`, `unblock`, `tree`, `next` (sibling subtasks of story 3).
- Any change to `init`, `projects`, `forget`, `purge`, `profile`, `terminal.py`, `settings.py`, migrations, the
  profile, `tests/architecture/test_rules.py`, CI; `uv tool install`, `~/.local`, the `brd` repository.

## Flagged for the maintainer

- `show`'s help says "card, issue, or document" while only cards are shown until stories 4-5.
- `--parent ""` is looked up and refused with a message ending in a space (ported as is).
- `show` resolves the current project although it never uses it, so `show` fails outside a project (as `brd`).

## For the planner

One task is the green unit: the `projects` use case alone would leave `find_current` with no caller (dead-code), and
the board's port, fake, adapter, service, controller, command and wiring fail `--strict` without each other. A
second task can carry `show` if `add` lands first with `CardRepo.add`/`get`/`owner` (needed by the parent check) and
`show` then adds `children` and its use case; each must pass the gates alone (the
`add` table's follow-up checks through `show` then belong to the second task). Rendering and acceptance tests live in
the task of their command. `typer.echo`, never `print`; lines up to 140; no `#` comments.

# 02.3.1 board: `add` and `show` a card — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The `board` module is born with `unlit add --title T [--description D] [--parent ID]` and `unlit show ID`, answering exactly as `brd`'s `card_detail` does, and learns the current project from a new `projects` use case (`find_current`) through a port of its own.

**Architecture:** `projects` gains `FindCurrentProject` → `Found | NothingAbove` over the existing `ProjectService.current`. `board` declares two read ports — `CardRepo` (SQLite, `DbCardRepo`) and `CurrentProject` (filled by `ProjectsCurrentProject`, which wraps the `projects` controller through a private `Protocol` and names only `unlit.modules.projects.contract`). `CardService` checks the current project first, then the parent; `BoardController` maps three domain errors to `Outside`, `Missing`, `Foreign`; `unlit/cli/commands/board.py` renders the 14-key card detail (plus `project` for `show`) with the existing `render`/`refuse`.

**Tech Stack:** Python 3.13, stdlib `sqlite3`, typer, pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/02-3-1-board-add-and-5e6157c3.md` (prepended above this plan, verbatim). Read it before each task; the plan argues from it.

## Global Constraints

- Gates, each clean after every task alone: `timeout 300 uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No new runtime dependency; stdlib `sqlite3` (in `adapters/` and `platform/` only).
- No `#` comments in `unlit/` or `tests/`; docstrings state a contract only (ports, domain values, cli `register`).
- `typer.echo`, never `print`; return types on public functions; lines up to 140 characters.
- The working directory is read in `cli/` only, as `Path.cwd().resolve()`, and passed in; the clock and new ids only through `Clock`/`IdSource`.
- `ProjectsCurrentProject` (`unlit/modules/board/adapters/projects_current_project.py`) is the only board file naming `projects`, and it imports only `unlit.modules.projects.contract` (as a package).
- `error.type` strings (`ProjectNotFoundError`, `CardNotFoundError`) are literals in `unlit/cli/commands/board.py`; both commands render with `pretty=False` (no `--pretty`/`--human`, no `--blocked-by` in this subtask).
- Messages, exactly (no final period):
  - ``f"no registered project at or above {start}; run `unlit init` there"``
  - `f"no card with id {parent_id}"` (`add`, unknown parent)
  - `f"no card with id {parent_id} in this project; it belongs to project {owner.name} ({owner.id})"` (`add`, foreign parent)
  - `f"no card, issue, or document with id {card_id}"` (`show`, unknown id)
- Help texts, exactly: `add` — `Create a card.`; `--title` — `Card title.`; `--description` — `Card description.`; `--parent` — `Parent card id.`; `show` — `Show a card, issue, or document in full.`; its argument — `Id of the card, issue, or document to show.`
- Card detail keys, in this order: `id, kind, title, description, status, parent_id, created_at, updated_at, blocked_by, blockers, children, comments, refs, referenced_by`, then `project` (`show` only, `{"id", "name"}` of the owner).
- No change to `cli/terminal.py`, `bootstrap/settings.py`, migrations, the profile, `tests/architecture/test_rules.py`, CI.
- Do not push, do not run `uv tool install`, do not touch `~/.local`. Never `pkill`/`killall`; stop a stuck test with `timeout`.
- Every new path below was checked with `uv run xarch where <path>`; run it again before you create the file.

## Review Focus

Inputs a person will meet that the spec implies but its test list does not pin; each has a test in the owning task:

1. `add` from a working directory reached through a symlink: the card lands in the project registered at the real path (the CLI sends `Path.cwd().resolve()`) — Task 1, acceptance `test_add_through_a_symlink_lands_in_the_project_of_the_real_folder`.
2. Nested projects: inside an inner project, `--parent` naming a card of the outer project is foreign and names the outer project — Task 1, acceptance `test_add_in_a_nested_project_refuses_a_parent_of_the_outer_one`.
3. An id typed in capitals is not the card (ids are matched exactly) — Task 1, adapter row `a card's id in capitals` of `test_get_answers_none_for_what_is_not_a_card`.
4. A title with quotes, a backslash and non-ASCII, a description with a newline, and an empty title and description come back from the store exactly as given (`""` is not NULL) — Task 2, acceptance `test_a_title_and_description_come_back_from_the_store_exactly_as_given`.
5. `add` from a deep subfolder of a project puts the card in that project, and `show` names it — Task 2, acceptance `test_show_from_a_subfolder_answers_the_card_added_there_with_its_project`.

## File map

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/projects/contract/{commands,results,__init__}.py` | 1 | `FindCurrentProject`, `Found`, `FindCurrentProjectResult` |
| `unlit/modules/projects/application/controller.py` | 1 | `find_current` |
| `tests/modules/projects/application/test_find_current_project.py` (new) | 1 | use case table |
| `unlit/modules/board/**/__init__.py` (new, empty) | 1 | the module skeleton, `application/logic/` included |
| `unlit/modules/board/domain/published.py` (new) | 1, 2 | `Card`, `Owner` (1); `CardDetail` (2) |
| `unlit/modules/board/domain/errors.py` (new) | 1 | `NoCurrentProject`, `CardNotFound`, `CardInOtherProject` |
| `unlit/modules/board/application/ports/card_repo.py` (new) | 1, 2 | `add`, `get`, `owner` (1); `children` (2) |
| `unlit/modules/board/application/ports/current_project.py` (new) | 1 | `CurrentProject.at` |
| `unlit/modules/board/adapters/db_card_repo.py` (new) | 1, 2 | the SQL |
| `unlit/modules/board/adapters/projects_current_project.py` (new) | 1 | wraps the `projects` controller |
| `unlit/modules/board/application/services/card_service.py` (new) | 1, 2 | `add` (1); `show` (2) |
| `unlit/modules/board/contract/{commands,results,__init__}.py` (new) | 1, 2 | `AddCard` & results (1); `ShowCard`, `Shown` (2) |
| `unlit/modules/board/application/controller.py` (new) | 1, 2 | `BoardController.add` (1); `.show` (2) |
| `unlit/cli/commands/board.py` (new) | 1, 2 | `add`, `_detail`, `register` (1); `show` (2) |
| `unlit/cli/dependencies.py` | 1 | `board_controller` |
| `unlit/bootstrap/app.py` | 1 | `App.board`, wiring, `board_commands.register` |
| `tests/fakes/fake_card_repo.py` (new) | 1, 2 | `FakeCardRepo` |
| `tests/fakes/fake_current_project.py` (new) | 1 | `FakeCurrentProject` |
| `tests/modules/board/builders.py` (new) | 1 | constants and `a_card` |
| `tests/modules/board/application/helpers.py` (new) | 1 | `controller(...)` |
| `tests/modules/board/{,domain/,application/,adapters/}__init__.py` (new, empty) | 1 | test packages |
| `tests/modules/board/domain/test_published.py` (new) | 1, 2 | field orders |
| `tests/modules/board/adapters/test_db_card_repo.py` (new) | 1, 2 | adapter on a real SQLite file |
| `tests/modules/board/adapters/test_projects_current_project.py` (new) | 1 | adapter translation |
| `tests/modules/board/application/test_add_card.py` (new) | 1, 2 | table (1); follow-ups through `show` (2) |
| `tests/modules/board/application/test_show_card.py` (new) | 2 | table |
| `tests/cli/conftest.py` | 1 | `board=` |
| `tests/cli/commands/test_board.py` (new) | 1, 2 | rendering |
| `tests/acceptance/test_cards.py` (new) | 1, 2 | acceptance |

Decisions the spec left to the planner:

- Two tasks, as the spec's "For the planner" allows. Task 1 is the `projects` use case and `add` end to end (port `CardRepo` with `add`/`get`/`owner`); Task 2 adds `show` (`CardDetail`, `CardRepo.children`, the `show` use case and command) and the `add` table's follow-up checks through `show`. Every code block below was run in two scratch worktrees at `43b1118`: after Task 1 the gates were clean (439 tests), after Task 2 clean (466 tests).
- `CardService.add` checks the parent in a private `_check_parent(project, parent_id)`, and both use cases find the current project through a private `_project(cwd)`, so `add` stays short and no method is a pass-through.
- `CardService.show` raises `CardNotFound` when `get` or `owner` answers `None` (a card row always has an owner, so the second case never happens; it narrows `Owner | None` to `Owner` for `CardDetail`). `_check_parent` likewise only compares an owner that is not `None`.
- `FakeCardRepo.add` is also how its constructor stores the starting cards, so `cards=` keeps insertion order; `children` sorts with Python's stable `sorted`, so ties stay in insertion order.
- The builders hold the fixed uuid4 ids `C1_ID`, `P1_ID`, `F1_ID`, `K1_ID`, `K2_ID`, `UNKNOWN` beside `HOME`, `AWAY`, `NOW`, `AN_ID`, `OLD`; the card values `C1`, `P1`, `F1`, `K1`, `K2` are built in each test file from them.
- The rendering test uses `Mock(spec=BoardController, ...)` (as the 02.2.3 rendering tests do since `43b1118`), and defines its own `Card`/`Owner` constants (`C`, `AWAY`): a rendering test takes test code from `tests/cli/` only. The acceptance file defines its own `_data`/`_error` helpers for the same reason.
- The adapter test seeds an `issues` row, so its client migrates `(*PROJECTS, *ENTITIES, *CARDS, *ISSUES)`.
- Ruff's import sorter is case-sensitive: `AddCardResult` sorts before `Added`, and `ShowCardResult` before `Shown`. The import lines below are already in ruff's order.

---

## Task 1: The current project, and `unlit add`

**Files:**
- Modify: `unlit/modules/projects/contract/commands.py` (append), `results.py` (append), `__init__.py` (whole file shown)
- Modify: `unlit/modules/projects/application/controller.py` (whole file shown)
- Create: `tests/modules/projects/application/test_find_current_project.py`
- Create: `unlit/modules/board/__init__.py`, `domain/__init__.py`, `application/__init__.py`, `application/logic/__init__.py`, `application/ports/__init__.py`, `application/services/__init__.py`, `adapters/__init__.py` (all empty)
- Create: `unlit/modules/board/domain/published.py`, `domain/errors.py`
- Create: `unlit/modules/board/application/ports/card_repo.py`, `application/ports/current_project.py`
- Create: `unlit/modules/board/adapters/db_card_repo.py`, `adapters/projects_current_project.py`
- Create: `unlit/modules/board/application/services/card_service.py`
- Create: `unlit/modules/board/contract/__init__.py`, `contract/commands.py`, `contract/results.py`
- Create: `unlit/modules/board/application/controller.py`
- Create: `unlit/cli/commands/board.py`
- Modify: `unlit/cli/dependencies.py` (whole file shown), `unlit/bootstrap/app.py` (whole file shown)
- Create: `tests/fakes/fake_card_repo.py`, `tests/fakes/fake_current_project.py`
- Create: `tests/modules/board/__init__.py`, `domain/__init__.py`, `application/__init__.py`, `adapters/__init__.py` (all empty)
- Create: `tests/modules/board/builders.py`, `tests/modules/board/application/helpers.py`
- Create: `tests/modules/board/domain/test_published.py`, `tests/modules/board/adapters/test_db_card_repo.py`, `tests/modules/board/adapters/test_projects_current_project.py`, `tests/modules/board/application/test_add_card.py`
- Modify: `tests/cli/conftest.py` (whole file shown)
- Create: `tests/cli/commands/test_board.py`, `tests/acceptance/test_cards.py`

**Interfaces:**
- Consumes: `ProjectService.current(start: Path) -> Project` raising `NoProjectAbove(start)` with `.start`; `NothingAbove(start: str)` and `Project(id, name, root_path, created_at)` from `unlit.modules.projects.contract`; `controller(projects=...)` and `a_project(root, name, id, created_at)` from `tests/modules/projects/`; `Clock.now() -> datetime`, `IdSource.new() -> UUID`; `SqliteClient(path, migrations).connect()`, `Migration(version, statements)`; table tuples `PROJECTS`, `ENTITIES`, `CARDS`, `ISSUES` in `unlit/platform/sql/tables/<name>.py`; `render(data, *, pretty)`, `refuse(type, message, *, pretty)` from `unlit/cli/terminal.py`; `FakeClock(now)`, `FakeIdSource(*ids)`; the acceptance `client(args)`/`settings` fixtures.
- Produces (Task 2 relies on these):
  - `unlit.modules.projects.contract.FindCurrentProject(cwd: Path)`, `Found(project: Project)`, `FindCurrentProjectResult = Found | NothingAbove`; `ProjectsController.find_current(cmd) -> FindCurrentProjectResult`
  - `unlit.modules.board.domain.published.Card(id, title, description, status, parent_id, created_at, updated_at)`, `Owner(id, name)`
  - `unlit.modules.board.domain.errors.NoCurrentProject(start)` `.start`, `CardNotFound(card_id)` `.card_id`, `CardInOtherProject(card_id, owner)` `.card_id`, `.owner`
  - `CardRepo.add(project_id: str, card: Card) -> None`, `.get(card_id: str) -> Card | None`, `.owner(entity_id: str) -> Owner | None`; `DbCardRepo(client: SqliteClient)` with module-level `_COLUMNS` and `_card(row)`
  - `CurrentProject.at(cwd: Path) -> Owner | None`; `ProjectsCurrentProject(projects)`
  - `CardService(repo, current, clock, ids)`; `.add(cwd, title, description, parent_id) -> Card`; private `._project(cwd) -> Owner`
  - `unlit.modules.board.contract`: `AddCard(cwd, title, description, parent_id)`, `Added(card)`, `Outside(start)`, `Missing(card_id)`, `Foreign(card_id, owner)`, `AddCardResult`, `Card`, `Owner`
  - `BoardController(service)`; `.add(cmd: AddCard) -> AddCardResult`
  - `unlit/cli/commands/board.py`: `add`, private `_detail(card: Card, children: tuple[str, ...]) -> dict[str, object]`, `register(cli)`; `unlit.cli.dependencies.board_controller(ctx) -> BoardController`
  - `FakeCardRepo(owners=(), cards=())` with `_cards: dict[str, tuple[str, Card]]`; `FakeCurrentProject(owner)`
  - `tests/modules/board/builders.py`: `NOW`, `AN_ID`, `OLD`, `HOME`, `AWAY`, `C1_ID`, `P1_ID`, `F1_ID`, `K1_ID`, `K2_ID`, `UNKNOWN`, `a_card(id=C1_ID, title="t", description=None, status="todo", parent_id=None, created_at=OLD)`
  - `tests/modules/board/application/helpers.py`: `controller(owners=(HOME, AWAY), cards=(), current=HOME, now=NOW, ids=(AN_ID,))`
  - `tests/cli/conftest.py`: `client()(..., board=None)`
  - In the test files: `HERE`, `NEW`, `P1`, `F1` (`test_add_card.py`); `CARD`, `BARE`, `HOME`, `AWAY`, `_card`, `_plain`, `repo`/`path` fixtures (`test_db_card_repo.py`); `C`, `AWAY`, `KEYS`, `DETAIL`, `NOT_ABOVE`, `_error`, `_plain`, `_board` (`test_board.py`); `KEYS`, `_data`, `_error`, `_cards`, `home` fixture (`test_cards.py`)

- [ ] **Step 1: Write the failing use-case test of finding the current project**

Run `uv run xarch where tests/modules/projects/application/test_find_current_project.py` (integration tier). Create it:

```python
"""Use case: find the project the working directory belongs to."""
from pathlib import Path

import pytest

from tests.modules.projects.application.helpers import controller
from tests.modules.projects.builders import a_project
from unlit.modules.projects.contract import FindCurrentProject, Found, NothingAbove

A = a_project("/r/repo", name="repo", id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
B = a_project("/r/repo/inner", name="inner", id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", created_at="2026-03-04T05:06:07+00:00")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"projects": (A,)}, FindCurrentProject(Path("/r/repo")), Found(A), id="at its root the project is found"),
    pytest.param({"projects": (A,)}, FindCurrentProject(Path("/r/repo/sub/deeper")), Found(A),
                 id="from a subfolder the project above is found"),
    pytest.param({"projects": (A, B)}, FindCurrentProject(Path("/r/repo/inner/x")), Found(B),
                 id="inside a nested project the inner one wins"),
    pytest.param({"projects": (A,)}, FindCurrentProject(Path("/r/repo2")), NothingAbove("/r/repo2"),
                 id="a sibling with a common prefix is not inside"),
    pytest.param({}, FindCurrentProject(Path("/r/repo")), NothingAbove("/r/repo"), id="with nothing registered there is nothing above"),
])
def test_find_current_project(given, when, then):
    assert controller(**given).find_current(when) == then
```

- [ ] **Step 2: Run it to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/projects/application/test_find_current_project.py`
Expected: collection error, `ImportError: cannot import name 'FindCurrentProject' from 'unlit.modules.projects.contract'`.

- [ ] **Step 3: Add the command, the result and the controller method**

Append to `unlit/modules/projects/contract/commands.py`:

```python
@dataclass(frozen=True)
class FindCurrentProject:
    cwd: Path
```

Append to `unlit/modules/projects/contract/results.py` (at the end of the file, after `PurgeDataResult`; two blank lines before each top-level block, as in the rest of the file):

```python
@dataclass(frozen=True)
class Found:
    project: Project


FindCurrentProjectResult = Found | NothingAbove
```

Replace `unlit/modules/projects/contract/__init__.py` with:

```python
from unlit.modules.projects.contract.commands import (
    CountProjects,
    FindCurrentProject,
    ForgetProject,
    InitProject,
    ListProjects,
    PurgeData,
    RelinkProject,
)
from unlit.modules.projects.contract.results import (
    Counted,
    CountProjectsResult,
    FindCurrentProjectResult,
    ForgetProjectResult,
    Forgotten,
    Found,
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
    "FindCurrentProject",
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
    "Found",
    "FindCurrentProjectResult",
    "Project",
]
```

Replace `unlit/modules/projects/application/controller.py` with (the new method is `find_current`; no service change):

```python
from unlit.modules.projects.application.services.project_service import ProjectService
from unlit.modules.projects.contract import (
    Counted,
    CountProjects,
    CountProjectsResult,
    FindCurrentProject,
    FindCurrentProjectResult,
    ForgetProject,
    ForgetProjectResult,
    Forgotten,
    Found,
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

    def find_current(self, cmd: FindCurrentProject) -> FindCurrentProjectResult:
        try:
            project = self._service.current(cmd.cwd)
        except NoProjectAbove as error:
            return NothingAbove(error.start)
        return Found(project)

    def count_projects(self, cmd: CountProjects) -> CountProjectsResult:
        return Counted(self._service.registered_count())

    def purge(self, cmd: PurgeData) -> PurgeDataResult:
        return Purged(self._service.purge())
```

- [ ] **Step 4: Run it to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/projects/application/test_find_current_project.py`
Expected: `5 passed`.

- [ ] **Step 5: Write the failing domain test of the board**

Run `uv run xarch where tests/modules/board/domain/test_published.py` (unit tier). Create the empty test packages `tests/modules/board/__init__.py`, `tests/modules/board/domain/__init__.py`, `tests/modules/board/application/__init__.py`, `tests/modules/board/adapters/__init__.py`, then `tests/modules/board/domain/test_published.py`:

```python
from dataclasses import fields

from unlit.modules.board.domain.published import Card, Owner


def test_a_card_opens_its_detail_with_its_fields_in_this_order():
    names = [field.name for field in fields(Card)]
    assert names == ["id", "title", "description", "status", "parent_id", "created_at", "updated_at"]


def test_an_owner_is_a_project_id_and_name():
    assert [field.name for field in fields(Owner)] == ["id", "name"]
```

- [ ] **Step 6: Run it to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/board/domain/test_published.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.board'`.

- [ ] **Step 7: Create the module skeleton and the domain**

Run `uv run xarch where` on each new path first. Create these empty files (the `structure` guard needs the whole skeleton, `application/logic/` included, although this subtask adds no pure rule):

```bash
mkdir -p unlit/modules/board/domain unlit/modules/board/application/logic unlit/modules/board/application/ports \
  unlit/modules/board/application/services unlit/modules/board/contract unlit/modules/board/adapters
touch unlit/modules/board/__init__.py unlit/modules/board/domain/__init__.py unlit/modules/board/application/__init__.py \
  unlit/modules/board/application/logic/__init__.py unlit/modules/board/application/ports/__init__.py \
  unlit/modules/board/application/services/__init__.py unlit/modules/board/adapters/__init__.py
```

(`contract/__init__.py` is not empty; it is written in Step 19.)

Create `unlit/modules/board/domain/published.py`:

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class Card:
    """A card: its fields, in this order, open the card detail the commands show."""

    id: str
    title: str
    description: str | None
    status: str
    parent_id: str | None
    created_at: str
    updated_at: str


@dataclass(frozen=True)
class Owner:
    """The project that owns a card, as `show` names it."""

    id: str
    name: str
```

Create `unlit/modules/board/domain/errors.py`:

```python
from unlit.modules.board.domain.published import Owner


class NoCurrentProject(Exception):
    def __init__(self, start: str) -> None:
        super().__init__(start)
        self.start = start


class CardNotFound(Exception):
    def __init__(self, card_id: str) -> None:
        super().__init__(card_id)
        self.card_id = card_id


class CardInOtherProject(Exception):
    def __init__(self, card_id: str, owner: Owner) -> None:
        super().__init__(card_id, owner)
        self.card_id = card_id
        self.owner = owner
```

- [ ] **Step 8: Run it to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/board/domain/test_published.py`
Expected: `2 passed`.

- [ ] **Step 9: Write the failing adapter test of the card store**

Run `uv run xarch where tests/modules/board/adapters/test_db_card_repo.py` (unit tier, adapter). Create it:

```python
import sqlite3
from pathlib import Path

import pytest

from unlit.modules.board.adapters.db_card_repo import DbCardRepo
from unlit.modules.board.domain.published import Card, Owner
from unlit.platform.sql.client import Migration, SqliteClient
from unlit.platform.sql.tables.cards import CARDS
from unlit.platform.sql.tables.entities import ENTITIES
from unlit.platform.sql.tables.issues import ISSUES
from unlit.platform.sql.tables.projects import PROJECTS

HOME = Owner(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", name="home")
AWAY = Owner(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away")
ISSUE_ID = "99999999-9999-4999-8999-999999999999"
UNKNOWN = "0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d"
CARD = Card(id="c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1", title="My card", description="the details", status="todo",
            parent_id=None, created_at="2026-11-28T20:10:15.123456+00:00", updated_at="2026-11-28T20:10:15.123456+00:00")
BARE = Card(id="d1d1d1d1-d1d1-4d1d-8d1d-d1d1d1d1d1d1", title="", description=None, status="todo", parent_id=None,
            created_at="2026-11-28T20:10:16+00:00", updated_at="2026-11-28T20:10:16+00:00")


def _card(id: str, parent_id: str | None = None, created_at: str = "2026-11-28T20:10:15+00:00") -> Card:
    return Card(id=id, title="t", description=None, status="todo", parent_id=parent_id, created_at=created_at,
                updated_at=created_at)


def _plain(path: Path, sql: str, *parameters: object) -> list[tuple]:
    connection = sqlite3.connect(path)
    try:
        return connection.execute(sql, parameters).fetchall()
    finally:
        connection.close()


@pytest.fixture
def path(tmp_path: Path) -> Path:
    return tmp_path / "unlit.db"


@pytest.fixture
def repo(path: Path) -> DbCardRepo:
    client = SqliteClient(path, (Migration(1, (*PROJECTS, *ENTITIES, *CARDS, *ISSUES)),))
    with client.connect() as connection:
        connection.executemany(
            "INSERT INTO projects (id, name, root_path, created_at) VALUES (?, ?, ?, '2026-01-02T03:04:05+00:00')",
            [(HOME.id, HOME.name, "/r/home"), (AWAY.id, AWAY.name, "/r/away")],
        )
        connection.execute("INSERT INTO entities (id, kind, project_id) VALUES (?, 'issue', ?)", (ISSUE_ID, AWAY.id))
        connection.execute(
            "INSERT INTO issues (id, title, status, created_at, updated_at) "
            "VALUES (?, 'an issue', 'open', '2026-01-02T03:04:05+00:00', '2026-01-02T03:04:05+00:00')",
            (ISSUE_ID,),
        )
        connection.commit()
    return DbCardRepo(client)


def test_an_added_card_is_read_back_as_it_was_given(repo: DbCardRepo):
    repo.add(HOME.id, CARD)
    assert repo.get(CARD.id) == CARD


def test_a_card_without_a_description_or_a_parent_reads_them_back_as_none(repo: DbCardRepo):
    repo.add(HOME.id, BARE)
    assert repo.get(BARE.id) == BARE


@pytest.mark.parametrize("card_id", [
    pytest.param(UNKNOWN, id="an unknown id"),
    pytest.param(ISSUE_ID, id="the id of an issue"),
    pytest.param(CARD.id[:8], id="a prefix of a card's id"),
    pytest.param(CARD.id.upper(), id="a card's id in capitals"),
])
def test_get_answers_none_for_what_is_not_a_card(repo: DbCardRepo, card_id):
    repo.add(HOME.id, CARD)
    assert repo.get(card_id) is None


def test_an_added_card_is_seen_by_a_plain_connection_as_an_entity_of_its_project(repo: DbCardRepo, path: Path):
    repo.add(HOME.id, CARD)
    entity = _plain(path, "SELECT kind, project_id FROM entities WHERE id = ?", CARD.id)
    card = _plain(path, "SELECT title, description, status, parent_id, created_at, updated_at FROM cards WHERE id = ?", CARD.id)
    assert (entity, card) == ([("card", HOME.id)], [("My card", "the details", "todo", None, CARD.created_at, CARD.updated_at)])


@pytest.mark.parametrize("entity_id, owner", [
    pytest.param(CARD.id, HOME, id="a card is owned by the project it was added to"),
    pytest.param(ISSUE_ID, AWAY, id="an issue is owned by its project"),
    pytest.param(UNKNOWN, None, id="an unknown id has no owner"),
])
def test_owner(repo: DbCardRepo, entity_id, owner):
    repo.add(HOME.id, CARD)
    assert repo.owner(entity_id) == owner


def test_the_schema_still_refuses_a_parent_of_another_project_and_nothing_is_kept(repo: DbCardRepo, path: Path):
    repo.add(AWAY.id, CARD)
    child = _card("e1e1e1e1-e1e1-4e1e-8e1e-e1e1e1e1e1e1", parent_id=CARD.id)
    with pytest.raises(sqlite3.IntegrityError, match="same project"):
        repo.add(HOME.id, child)
    entities = _plain(path, "SELECT id FROM entities WHERE id = ?", child.id)
    cards = _plain(path, "SELECT id FROM cards WHERE id = ?", child.id)
    assert (entities, cards) == ([], [])


def test_a_failed_add_leaves_no_lock_behind(repo: DbCardRepo):
    repo.add(HOME.id, CARD)
    with pytest.raises(sqlite3.IntegrityError):
        repo.add(HOME.id, CARD)
    repo.add(HOME.id, BARE)
    assert repo.get(BARE.id) == BARE
```

- [ ] **Step 10: Run it to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/board/adapters/test_db_card_repo.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.board.adapters.db_card_repo'`.

- [ ] **Step 11: Write the port and the adapter**

Create `unlit/modules/board/application/ports/card_repo.py`:

```python
from typing import Protocol

from unlit.modules.board.domain.published import Card, Owner


class CardRepo(Protocol):
    def add(self, project_id: str, card: Card) -> None:
        """Store `card` as an entity of the project whose id is `project_id`, in one atomic step: both its rows, or
        neither."""
        ...

    def get(self, card_id: str) -> Card | None:
        """The card whose id is exactly `card_id`, of any project; `None` when there is none, the id of an issue or a
        document included. Reads only."""
        ...

    def owner(self, entity_id: str) -> Owner | None:
        """The project owning the entity whose id is `entity_id`, of any kind; `None` for an unknown id. Reads only."""
        ...
```

Create `unlit/modules/board/adapters/db_card_repo.py` (both inserts under one `BEGIN IMMEDIATE`, rolled back on any exception; parameters always bound; `_card` is private to this file and differs from `db_project_repo.py`'s `_project`):

```python
from unlit.modules.board.domain.published import Card, Owner
from unlit.platform.sql.client import SqliteClient

_COLUMNS = "id, title, description, status, parent_id, created_at, updated_at"


class DbCardRepo:
    def __init__(self, client: SqliteClient) -> None:
        self._client = client

    def add(self, project_id: str, card: Card) -> None:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                connection.execute("INSERT INTO entities (id, kind, project_id) VALUES (?, 'card', ?)", (card.id, project_id))
                connection.execute(
                    f"INSERT INTO cards ({_COLUMNS}) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (card.id, card.title, card.description, card.status, card.parent_id, card.created_at, card.updated_at),
                )
                connection.commit()
            except BaseException:
                connection.rollback()
                raise

    def get(self, card_id: str) -> Card | None:
        with self._client.connect() as connection:
            row = connection.execute(f"SELECT {_COLUMNS} FROM cards WHERE id = ?", (card_id,)).fetchone()
        return None if row is None else _card(row)

    def owner(self, entity_id: str) -> Owner | None:
        with self._client.connect() as connection:
            row = connection.execute(
                "SELECT projects.id, projects.name FROM entities JOIN projects ON projects.id = entities.project_id "
                "WHERE entities.id = ?",
                (entity_id,),
            ).fetchone()
        return None if row is None else Owner(id=row["id"], name=row["name"])


def _card(row) -> Card:
    return Card(
        id=row["id"],
        title=row["title"],
        description=row["description"],
        status=row["status"],
        parent_id=row["parent_id"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )
```

- [ ] **Step 12: Run it to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/board/adapters/test_db_card_repo.py`
Expected: `12 passed`.

- [ ] **Step 13: Write the failing adapter test of the current project**

Run `uv run xarch where tests/modules/board/adapters/test_projects_current_project.py`. Create it (`_Answering` is a stand-in for the `projects` controller, typed by what the adapter calls):

```python
from pathlib import Path

import pytest

from unlit.modules.board.adapters.projects_current_project import ProjectsCurrentProject
from unlit.modules.board.domain.published import Owner
from unlit.modules.projects.contract import FindCurrentProject, FindCurrentProjectResult, Found, NothingAbove, Project

HOME = Project(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", name="home", root_path="/r/home", created_at="2026-01-02T03:04:05+00:00")


class _Answering:
    def __init__(self, result: FindCurrentProjectResult) -> None:
        self.result = result
        self.asked: list[FindCurrentProject] = []

    def find_current(self, cmd: FindCurrentProject) -> FindCurrentProjectResult:
        self.asked.append(cmd)
        return self.result


@pytest.mark.parametrize("result, owner", [
    pytest.param(Found(HOME), Owner(id=HOME.id, name="home"), id="a project found is its id and name"),
    pytest.param(NothingAbove("/x"), None, id="nothing above is no project"),
])
def test_the_current_project_is_what_projects_finds(result, owner):
    assert ProjectsCurrentProject(_Answering(result)).at(Path("/x")) == owner


def test_projects_is_asked_about_the_folder_given():
    projects = _Answering(Found(HOME))
    ProjectsCurrentProject(projects).at(Path("/r/home/sub"))
    assert projects.asked == [FindCurrentProject(Path("/r/home/sub"))]
```

- [ ] **Step 14: Run it to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/board/adapters/test_projects_current_project.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.board.adapters.projects_current_project'`.

- [ ] **Step 15: Write the port and the adapter over `projects`**

Create `unlit/modules/board/application/ports/current_project.py`:

```python
from pathlib import Path
from typing import Protocol

from unlit.modules.board.domain.published import Owner


class CurrentProject(Protocol):
    def at(self, cwd: Path) -> Owner | None:
        """The project the folder `cwd` belongs to, the deepest registered one at or above it; `None` when it belongs
        to none. Reads only."""
        ...
```

Create `unlit/modules/board/adapters/projects_current_project.py` (the only board file naming `projects`; it imports the contract as a package):

```python
from pathlib import Path
from typing import Protocol

from unlit.modules.board.domain.published import Owner
from unlit.modules.projects.contract import FindCurrentProject, FindCurrentProjectResult, Found, NothingAbove


class _Projects(Protocol):
    def find_current(self, cmd: FindCurrentProject) -> FindCurrentProjectResult: ...


class ProjectsCurrentProject:
    def __init__(self, projects: _Projects) -> None:
        self._projects = projects

    def at(self, cwd: Path) -> Owner | None:
        match self._projects.find_current(FindCurrentProject(cwd)):
            case Found(project):
                return Owner(id=project.id, name=project.name)
            case NothingAbove():
                return None
```

- [ ] **Step 16: Run it to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/board/adapters/test_projects_current_project.py`
Expected: `3 passed`.

- [ ] **Step 17: Write the fakes, the builders, the helper and the failing use-case test of `add`**

Create `tests/fakes/fake_card_repo.py`:

```python
from collections.abc import Iterable

from unlit.modules.board.domain.published import Card, Owner


class FakeCardRepo:
    def __init__(self, owners: Iterable[Owner] = (), cards: Iterable[tuple[str, Card]] = ()) -> None:
        self._owners = {owner.id: owner for owner in owners}
        self._cards: dict[str, tuple[str, Card]] = {}
        for project_id, card in cards:
            self.add(project_id, card)

    def add(self, project_id: str, card: Card) -> None:
        self._cards[card.id] = (project_id, card)

    def get(self, card_id: str) -> Card | None:
        stored = self._cards.get(card_id)
        return None if stored is None else stored[1]

    def owner(self, entity_id: str) -> Owner | None:
        stored = self._cards.get(entity_id)
        return None if stored is None else self._owners.get(stored[0])
```

Create `tests/fakes/fake_current_project.py`:

```python
from pathlib import Path

from unlit.modules.board.domain.published import Owner


class FakeCurrentProject:
    def __init__(self, owner: Owner | None) -> None:
        self._owner = owner

    def at(self, cwd: Path) -> Owner | None:
        return self._owner
```

Create `tests/modules/board/builders.py`:

```python
from datetime import UTC, datetime
from uuid import UUID

from unlit.modules.board.domain.published import Card, Owner

NOW = datetime(2026, 11, 28, 20, 10, 15, 123456, tzinfo=UTC)
AN_ID = UUID("7c9e6679-7425-40de-944b-e07fc1f90ae7")
OLD = "2026-01-02T03:04:05.000006+00:00"
HOME = Owner(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", name="home")
AWAY = Owner(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away")
C1_ID = "c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1"
P1_ID = "d1d1d1d1-d1d1-4d1d-8d1d-d1d1d1d1d1d1"
F1_ID = "e1e1e1e1-e1e1-4e1e-8e1e-e1e1e1e1e1e1"
K1_ID = "f1f1f1f1-f1f1-4f1f-8f1f-f1f1f1f1f1f1"
K2_ID = "f2f2f2f2-f2f2-4f2f-8f2f-f2f2f2f2f2f2"
UNKNOWN = "0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d"


def a_card(
    id: str = C1_ID,
    title: str = "t",
    description: str | None = None,
    status: str = "todo",
    parent_id: str | None = None,
    created_at: str = OLD,
) -> Card:
    return Card(id=id, title=title, description=description, status=status, parent_id=parent_id, created_at=created_at,
                updated_at=created_at)
```

Create `tests/modules/board/application/helpers.py`:

```python
from collections.abc import Iterable
from datetime import datetime
from uuid import UUID

from tests.fakes.fake_card_repo import FakeCardRepo
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_current_project import FakeCurrentProject
from tests.fakes.fake_id_source import FakeIdSource
from tests.modules.board.builders import AN_ID, AWAY, HOME, NOW
from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.application.services.card_service import CardService
from unlit.modules.board.domain.published import Card, Owner


def controller(
    owners: Iterable[Owner] = (HOME, AWAY),
    cards: Iterable[tuple[str, Card]] = (),
    current: Owner | None = HOME,
    now: datetime = NOW,
    ids: tuple[UUID, ...] = (AN_ID,),
) -> BoardController:
    service = CardService(FakeCardRepo(owners, cards), FakeCurrentProject(current), FakeClock(now), FakeIdSource(*ids))
    return BoardController(service)
```

Run `uv run xarch where tests/modules/board/application/test_add_card.py` (integration tier). Create it:

```python
"""Use case: add a card to the current project."""
from dataclasses import replace
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import AN_ID, AWAY, F1_ID, HOME, NOW, P1_ID, UNKNOWN, a_card
from unlit.modules.board.contract import AddCard, Added, Foreign, Missing, Outside

HERE = Path("/r/home")
ELSEWHERE = Path("/elsewhere")
NEW = a_card(id=str(AN_ID), title="My card", created_at=NOW.isoformat())
P1 = a_card(id=P1_ID, title="Parent")
F1 = a_card(id=F1_ID, title="Far")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, AddCard(HERE, "My card", None, None), Added(NEW),
                 id="a card with a title only is todo (brd test_cli.py:344, test_core.py:256)"),
    pytest.param({}, AddCard(HERE, "My card", "the details", None), Added(replace(NEW, description="the details")),
                 id="the description is stored (brd test_cli.py:361)"),
    pytest.param({}, AddCard(HERE, "", "", None), Added(replace(NEW, title="", description="")),
                 id="an empty title and description are kept as given"),
    pytest.param({"cards": ((HOME.id, P1),)}, AddCard(HERE, "Child", None, P1_ID), Added(replace(NEW, title="Child", parent_id=P1_ID)),
                 id="a child of a card of this project (brd test_core.py:263)"),
    pytest.param({}, AddCard(HERE, "Child", None, UNKNOWN), Missing(UNKNOWN),
                 id="an unknown parent is missing (brd test_cli.py:353, test_core.py:271)"),
    pytest.param({}, AddCard(HERE, "Child", None, ""), Missing(""), id="an empty parent id is looked up, not ignored"),
    pytest.param({"cards": ((AWAY.id, F1),)}, AddCard(HERE, "t", None, F1_ID), Foreign(F1_ID, AWAY),
                 id="a parent of another project is foreign (brd test_cli.py:943, test_project_scope.py:202)"),
    pytest.param({"current": None}, AddCard(ELSEWHERE, "X", None, None), Outside("/elsewhere"),
                 id="outside every project (brd test_cli.py:395)"),
    pytest.param({"current": None}, AddCard(ELSEWHERE, "X", None, "nope"), Outside("/elsewhere"),
                 id="outside wins over a bad parent"),
])
def test_add_card(given, when, then):
    assert controller(**given).add(when) == then


def test_a_new_card_is_created_and_updated_at_the_same_moment():
    result = controller().add(AddCard(HERE, "My card", None, None))
    assert isinstance(result, Added) and result.card.created_at == result.card.updated_at == NOW.isoformat()
```

- [ ] **Step 18: Run it to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/board/application/test_add_card.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.board.application.controller'`.

- [ ] **Step 19: Write the service, the contract and the controller**

Create `unlit/modules/board/application/services/card_service.py`:

```python
from pathlib import Path

from unlit.kernel.identifiers import IdSource
from unlit.kernel.time import Clock
from unlit.modules.board.application.ports.card_repo import CardRepo
from unlit.modules.board.application.ports.current_project import CurrentProject
from unlit.modules.board.domain.errors import CardInOtherProject, CardNotFound, NoCurrentProject
from unlit.modules.board.domain.published import Card, Owner


class CardService:
    def __init__(self, repo: CardRepo, current: CurrentProject, clock: Clock, ids: IdSource) -> None:
        self._repo = repo
        self._current = current
        self._clock = clock
        self._ids = ids

    def add(self, cwd: Path, title: str, description: str | None, parent_id: str | None) -> Card:
        project = self._project(cwd)
        if parent_id is not None:
            self._check_parent(project, parent_id)
        now = self._clock.now().isoformat()
        card = Card(
            id=str(self._ids.new()),
            title=title,
            description=description,
            status="todo",
            parent_id=parent_id,
            created_at=now,
            updated_at=now,
        )
        self._repo.add(project.id, card)
        return card

    def _project(self, cwd: Path) -> Owner:
        project = self._current.at(cwd)
        if project is None:
            raise NoCurrentProject(str(cwd))
        return project

    def _check_parent(self, project: Owner, parent_id: str) -> None:
        if self._repo.get(parent_id) is None:
            raise CardNotFound(parent_id)
        owner = self._repo.owner(parent_id)
        if owner is not None and owner.id != project.id:
            raise CardInOtherProject(parent_id, owner)
```

Create `unlit/modules/board/contract/commands.py`:

```python
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AddCard:
    cwd: Path
    title: str
    description: str | None
    parent_id: str | None
```

Create `unlit/modules/board/contract/results.py`:

```python
from dataclasses import dataclass

from unlit.modules.board.domain.published import Card, Owner


@dataclass(frozen=True)
class Added:
    card: Card


@dataclass(frozen=True)
class Outside:
    start: str


@dataclass(frozen=True)
class Missing:
    card_id: str


@dataclass(frozen=True)
class Foreign:
    card_id: str
    owner: Owner


AddCardResult = Added | Outside | Missing | Foreign
```

Create `unlit/modules/board/contract/__init__.py`:

```python
from unlit.modules.board.contract.commands import AddCard
from unlit.modules.board.contract.results import AddCardResult, Added, Foreign, Missing, Outside
from unlit.modules.board.domain.published import Card, Owner

__all__ = [
    "AddCard",
    "Added",
    "Outside",
    "Missing",
    "Foreign",
    "AddCardResult",
    "Card",
    "Owner",
]
```

Create `unlit/modules/board/application/controller.py`:

```python
from unlit.modules.board.application.services.card_service import CardService
from unlit.modules.board.contract import AddCard, AddCardResult, Added, Foreign, Missing, Outside
from unlit.modules.board.domain.errors import CardInOtherProject, CardNotFound, NoCurrentProject


class BoardController:
    def __init__(self, service: CardService) -> None:
        self._service = service

    def add(self, cmd: AddCard) -> AddCardResult:
        try:
            card = self._service.add(cmd.cwd, cmd.title, cmd.description, cmd.parent_id)
        except NoCurrentProject as error:
            return Outside(error.start)
        except CardNotFound as error:
            return Missing(error.card_id)
        except CardInOtherProject as error:
            return Foreign(error.card_id, error.owner)
        return Added(card)
```

- [ ] **Step 20: Run it to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/board/application/test_add_card.py`
Expected: `10 passed`.

- [ ] **Step 21: Write the failing rendering test of `add`**

Replace `tests/cli/conftest.py` with (a `board=` argument, and `board_commands.register(cli)`):

```python
from functools import partial

import pytest
from typer import Typer
from typer.testing import CliRunner

from unlit.cli import root
from unlit.cli.commands import board as board_commands
from unlit.cli.commands import profile as profile_commands
from unlit.cli.commands import projects as projects_commands
from unlit.modules.board.application.controller import BoardController
from unlit.modules.profile.application.controller import ProfileController
from unlit.modules.projects.application.controller import ProjectsController


class _Obj:
    def __init__(self, version: str, profile: ProfileController | None, projects: ProjectsController | None,
                 board: BoardController | None) -> None:
        self.version = version
        self.profile = profile
        self.projects = projects
        self.board = board


@pytest.fixture
def client():
    def build(profile: ProfileController | None = None, version: str = "0.0.0", projects: ProjectsController | None = None,
              board: BoardController | None = None):
        cli = Typer()
        cli.callback()(root.root)
        cli.add_typer(profile_commands.app, name="profile")
        projects_commands.register(cli)
        board_commands.register(cli)
        return partial(CliRunner().invoke, cli, obj=_Obj(version, profile, projects, board))
    return build
```

Run `uv run xarch where tests/cli/commands/test_board.py` (rendering tier). Create it:

```python
import json
import re
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.contract import AddCard, Added, Card, Foreign, Missing, Outside, Owner

C = Card(id="c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1", title="My card", description=None, status="todo", parent_id=None,
         created_at="2026-11-28T20:10:15.123456+00:00", updated_at="2026-11-28T20:10:15.123456+00:00")
AWAY = Owner(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away")
KEYS = ["id", "kind", "title", "description", "status", "parent_id", "created_at", "updated_at", "blocked_by", "blockers",
        "children", "comments", "refs", "referenced_by"]
DETAIL = {"id": C.id, "kind": "card", "title": "My card", "description": None, "status": "todo", "parent_id": None,
          "created_at": C.created_at, "updated_at": C.updated_at, "blocked_by": [], "blockers": [], "children": [],
          "comments": [], "refs": [], "referenced_by": []}
NOT_ABOVE = "no registered project at or above /r/x; run `unlit init` there"
FOREIGN = f"no card with id f1 in this project; it belongs to project away ({AWAY.id})"


def _error(type: str, message: str) -> str:
    return json.dumps({"ok": False, "error": {"type": type, "message": message}}) + "\n"


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


def _board(**answers) -> Mock:
    return Mock(spec=BoardController, **answers)


def test_an_added_card_is_one_line_of_its_detail_in_order(client):
    shown = client(board=_board(add=lambda cmd: Added(C)))(["add", "--title", "My card"]).output
    document = json.loads(shown)
    assert (shown.count("\n"), list(document), list(document["data"]), document) == (
        1, ["ok", "data"], KEYS, {"ok": True, "data": DETAIL})


def test_a_non_ascii_title_is_escaped_in_json(client):
    shown = client(board=_board(add=lambda cmd: Added(replace(C, title="café ✓"))))(["add", "--title", "x"]).output
    assert '"title": "caf\\u00e9 \\u2713"' in shown


@pytest.mark.parametrize("result, shown", [
    pytest.param(Outside("/r/x"), _error("ProjectNotFoundError", NOT_ABOVE), id="outside every project is the error envelope"),
    pytest.param(Missing("nope"), _error("CardNotFoundError", "no card with id nope"), id="an unknown parent is the error envelope"),
    pytest.param(Foreign("f1", AWAY), _error("CardNotFoundError", FOREIGN), id="a parent of another project names its owner"),
])
def test_add(client, result, shown):
    assert client(board=_board(add=lambda cmd: result))(["add", "--title", "T"]).output == shown


def _sent(cmd: AddCard) -> Added:
    return Added(Card(str(cmd.cwd), cmd.title, repr(cmd.description), type(cmd).__name__, repr(cmd.parent_id), "t", "t"))


@pytest.mark.parametrize("args, title, description, parent_id", [
    pytest.param(["add", "--title", "T"], "T", None, None, id="a title alone is sent with no description and no parent"),
    pytest.param(["add", "--title", "T", "--description", "D", "--parent", "P"], "T", "D", "P", id="a description and a parent are sent"),
    pytest.param(["add", "--title", "T", "--parent", ""], "T", None, "", id="an empty parent is sent as given"),
])
def test_add_sends_the_resolved_working_directory_and_what_was_given(client, tmp_path: Path, monkeypatch, args, title,
                                                                      description, parent_id):
    monkeypatch.chdir(tmp_path)
    data = json.loads(client(board=_board(add=_sent))(args).output)["data"]
    sent = (data["id"], data["title"], data["description"], data["status"], data["parent_id"])
    assert sent == (str(tmp_path.resolve()), title, repr(description), "AddCard", repr(parent_id))


def test_add_without_a_title_does_not_ask_the_controller(client):
    board = _board()
    result = client(board=board)(["add"])
    assert "--title" in _plain(result.output)
    board.add.assert_not_called()


def test_add_help_explains_its_options(client):
    shown = _plain(client()(["add", "--help"]).output)
    texts = ("Create a card.", "Card title.", "Card description.", "Parent card id.")
    assert ([flag in shown for flag in ("--title", "--description", "--parent")], [text in shown for text in texts]) == (
        [True, True, True], [True, True, True, True])
```

- [ ] **Step 22: Run it to verify it fails**

Run: `timeout 300 uv run pytest -q tests/cli/commands/test_board.py`
Expected: errors at fixture setup / collection, `ImportError: cannot import name 'board' from 'unlit.cli.commands'`.

- [ ] **Step 23: Write the command and its dependency**

Replace `unlit/cli/dependencies.py` with:

```python
import typer

from unlit.modules.board.application.controller import BoardController
from unlit.modules.profile.application.controller import ProfileController
from unlit.modules.projects.application.controller import ProjectsController


def profile_controller(ctx: typer.Context) -> ProfileController:
    return ctx.obj.profile


def projects_controller(ctx: typer.Context) -> ProjectsController:
    return ctx.obj.projects


def board_controller(ctx: typer.Context) -> BoardController:
    return ctx.obj.board
```

Create `unlit/cli/commands/board.py`:

```python
from pathlib import Path

import typer

from unlit.cli.dependencies import board_controller
from unlit.cli.terminal import refuse, render
from unlit.modules.board.contract import AddCard, Added, Card, Foreign, Missing, Outside

_Title = typer.Option(..., "--title", help="Card title.")
_Description = typer.Option(None, "--description", help="Card description.")
_Parent = typer.Option(None, "--parent", help="Parent card id.")


def add(ctx: typer.Context, title: str = _Title, description: str | None = _Description, parent: str | None = _Parent) -> None:
    """Create a card."""
    match board_controller(ctx).add(AddCard(Path.cwd().resolve(), title, description, parent)):
        case Added(card):
            render(_detail(card, ()), pretty=False)
        case Outside(start):
            refuse("ProjectNotFoundError", f"no registered project at or above {start}; run `unlit init` there", pretty=False)
        case Missing(card_id):
            refuse("CardNotFoundError", f"no card with id {card_id}", pretty=False)
        case Foreign(card_id, owner):
            refuse(
                "CardNotFoundError",
                f"no card with id {card_id} in this project; it belongs to project {owner.name} ({owner.id})",
                pretty=False,
            )


def _detail(card: Card, children: tuple[str, ...]) -> dict[str, object]:
    return {
        "id": card.id,
        "kind": "card",
        "title": card.title,
        "description": card.description,
        "status": card.status,
        "parent_id": card.parent_id,
        "created_at": card.created_at,
        "updated_at": card.updated_at,
        "blocked_by": [],
        "blockers": [],
        "children": list(children),
        "comments": [],
        "refs": [],
        "referenced_by": [],
    }


def register(cli: typer.Typer) -> None:
    """Add `add` to `cli` as a top-level command."""
    cli.command()(add)
```

- [ ] **Step 24: Run it to verify it passes**

Run: `timeout 300 uv run pytest -q tests/cli`
Expected: all pass (`test_board.py`: `10 passed`; the existing `test_projects.py`, `test_profile.py`, `test_root.py`, `test_terminal.py` unchanged and passing).

- [ ] **Step 25: Write the failing acceptance test of `add`**

Run `uv run xarch where tests/acceptance/test_cards.py` (acceptance tier). Create it:

```python
import json
import sqlite3
from datetime import datetime
from pathlib import Path
from uuid import UUID

import pytest

from unlit.bootstrap.settings import Settings

KEYS = ["id", "kind", "title", "description", "status", "parent_id", "created_at", "updated_at", "blocked_by", "blockers",
        "children", "comments", "refs", "referenced_by"]


def _data(result) -> dict:
    assert (result.exit_code, result.stderr, result.stdout.count("\n")) == (0, "", 1)
    document = json.loads(result.stdout)
    assert (list(document), document["ok"]) == (["ok", "data"], True)
    return document["data"]


def _error(result) -> dict:
    assert (result.exit_code, result.stderr, result.stdout.count("\n")) == (1, "", 1)
    document = json.loads(result.stdout)
    assert (list(document), document["ok"], list(document["error"])) == (["ok", "error"], False, ["type", "message"])
    return document["error"]


def _cards(settings: Settings) -> list[tuple]:
    connection = sqlite3.connect(settings.data_dir / "unlit.db")
    try:
        return connection.execute("SELECT id, title FROM cards").fetchall()
    finally:
        connection.close()


@pytest.fixture
def home(client, tmp_path: Path, monkeypatch) -> dict:
    folder = tmp_path / "home"
    folder.mkdir()
    monkeypatch.chdir(folder)
    return _data(client(["init"]))


def test_add_creates_a_todo_card_and_answers_its_detail(client, home):
    card = _data(client(["add", "--title", "My card"]))
    assert (list(card), card["kind"], card["title"], card["status"], card["description"], card["parent_id"]) == (
        KEYS, "card", "My card", "todo", None, None)
    assert (str(UUID(card["id"], version=4)), card["created_at"] == card["updated_at"]) == (card["id"], True)
    assert datetime.fromisoformat(card["created_at"]).tzinfo is not None
    assert [card[key] for key in KEYS[8:]] == [[], [], [], [], [], []]


def test_add_stores_the_description(client, home):
    assert _data(client(["add", "--title", "My card", "--description", "the details"]))["description"] == "the details"


def test_add_with_an_unknown_parent_is_refused_and_writes_nothing(client, settings, home):
    assert _error(client(["add", "--title", "Child", "--parent", "nope"])) == {
        "type": "CardNotFoundError", "message": "no card with id nope"}
    assert _cards(settings) == []


def test_add_of_a_child_names_its_parent(client, home):
    parent = _data(client(["add", "--title", "Parent"]))
    child = _data(client(["add", "--title", "Child", "--parent", parent["id"]]))
    assert (child["parent_id"], child["children"]) == (parent["id"], [])


def test_add_outside_every_project_is_refused_and_writes_nothing(client, settings, tmp_path: Path, monkeypatch):
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    monkeypatch.chdir(folder)
    message = f"no registered project at or above {folder.resolve()}; run `unlit init` there"
    assert _error(client(["add", "--title", "X"])) == {"type": "ProjectNotFoundError", "message": message}
    assert _cards(settings) == []


def test_add_of_a_parent_of_another_project_is_refused_with_its_owner(client, settings, tmp_path: Path, monkeypatch, home):
    away = tmp_path / "away"
    away.mkdir()
    monkeypatch.chdir(away)
    project = _data(client(["init"]))
    far = _data(client(["add", "--title", "Far"]))
    monkeypatch.chdir(tmp_path / "home")
    error = _error(client(["add", "--title", "t", "--parent", far["id"]]))
    assert error == {"type": "CardNotFoundError",
                     "message": f"no card with id {far['id']} in this project; it belongs to project away ({project['id']})"}
    assert _cards(settings) == [(far["id"], "Far")]


def test_add_through_a_symlink_lands_in_the_project_of_the_real_folder(client, settings, tmp_path: Path, monkeypatch, home):
    link = tmp_path / "link"
    link.symlink_to(tmp_path / "home")
    monkeypatch.chdir(link)
    card = _data(client(["add", "--title", "Linked"]))
    assert _cards(settings) == [(card["id"], "Linked")]


def test_add_in_a_nested_project_refuses_a_parent_of_the_outer_one(client, tmp_path: Path, monkeypatch, home):
    outer = _data(client(["add", "--title", "Outer"]))
    inner = tmp_path / "home" / "inner"
    inner.mkdir()
    monkeypatch.chdir(inner)
    _data(client(["init"]))
    error = _error(client(["add", "--title", "t", "--parent", outer["id"]]))
    assert error["message"] == f"no card with id {outer['id']} in this project; it belongs to project home ({home['id']})"


def test_add_without_a_title_is_a_usage_error(client, home):
    result = client(["add"])
    assert (result.exit_code, result.stdout) == (2, "")
```

- [ ] **Step 26: Run it to verify it fails**

Run: `timeout 300 uv run pytest -q tests/acceptance/test_cards.py`
Expected: FAIL — every test but `test_add_without_a_title_is_a_usage_error` fails, `add` exiting 2 with `No such command 'add'` (the app does not register the board yet); that one passes already, since an unknown command also exits 2.

- [ ] **Step 27: Wire the board**

Replace `unlit/bootstrap/app.py` with (`App.board`; the board built after `projects`, on the same `store`; `board_commands.register(cli)` after `projects_commands.register(cli)`):

```python
import importlib.metadata
from dataclasses import dataclass

from typer import Typer

from unlit.bootstrap.migrations import MIGRATIONS
from unlit.bootstrap.settings import Settings
from unlit.cli import root
from unlit.cli.commands import board as board_commands
from unlit.cli.commands import profile as profile_commands
from unlit.cli.commands import projects as projects_commands
from unlit.modules.board.adapters.db_card_repo import DbCardRepo
from unlit.modules.board.adapters.projects_current_project import ProjectsCurrentProject
from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.application.services.card_service import CardService
from unlit.modules.profile.adapters.toml_profile_file import TomlProfileFile
from unlit.modules.profile.application.controller import ProfileController
from unlit.modules.profile.application.services.profile_service import ProfileService
from unlit.modules.projects.adapters.db_project_repo import DbProjectRepo
from unlit.modules.projects.adapters.local_data_folder import LocalDataFolder
from unlit.modules.projects.adapters.local_document_backups import LocalDocumentBackups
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
    board: BoardController
    settings: Settings


def build_app(settings: Settings) -> App:
    files = LocalFiles()
    profile = ProfileController(ProfileService(TomlProfileFile(files)))
    store = SqliteClient(settings.data_dir / "unlit.db", MIGRATIONS)
    backups = LocalDocumentBackups(files, settings.data_dir / "docs")
    folder = LocalDataFolder(store, files, settings.data_dir)
    projects = ProjectsController(ProjectService(DbProjectRepo(store), SystemClock(), RandomIds(), backups, folder))
    board = BoardController(CardService(DbCardRepo(store), ProjectsCurrentProject(projects), SystemClock(), RandomIds()))
    cli = Typer()
    cli.callback()(root.root)
    cli.add_typer(profile_commands.app, name="profile")
    projects_commands.register(cli)
    board_commands.register(cli)
    return App(cli=cli, version=importlib.metadata.version("unlit"), profile=profile, projects=projects, board=board,
               settings=settings)
```

- [ ] **Step 28: Run it to verify it passes**

Run: `timeout 300 uv run pytest -q tests/acceptance/test_cards.py`
Expected: `9 passed`.

- [ ] **Step 29: Run the three gates**

Run: `timeout 300 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: `439 passed`; `All checks passed!`; `OK: no violations` and an `enforcement` section with no finding under it. If ruff reports `I001`, run `uv run ruff check --fix` (import order only) and re-run the gates.

- [ ] **Step 30: Commit**

```bash
git add unlit tests
git commit -m "feat: unlit add, in the current project found through projects, answering as brd does"
```

---

## Task 2: `unlit show`

**Files:**
- Modify: `unlit/modules/board/domain/published.py` (append `CardDetail`)
- Modify: `unlit/modules/board/application/ports/card_repo.py` (append `children`)
- Modify: `unlit/modules/board/adapters/db_card_repo.py` (whole file shown)
- Modify: `tests/fakes/fake_card_repo.py` (append `children`)
- Modify: `unlit/modules/board/application/services/card_service.py` (whole file shown)
- Modify: `unlit/modules/board/contract/commands.py` (append), `results.py`, `__init__.py` (whole files shown)
- Modify: `unlit/modules/board/application/controller.py` (whole file shown)
- Modify: `unlit/cli/commands/board.py` (whole file shown)
- Modify: `tests/modules/board/domain/test_published.py`, `tests/modules/board/application/test_add_card.py`, `tests/cli/commands/test_board.py` (whole files shown)
- Modify: `tests/modules/board/adapters/test_db_card_repo.py`, `tests/acceptance/test_cards.py` (append)
- Create: `tests/modules/board/application/test_show_card.py`

**Interfaces:**
- Consumes: everything Task 1 produces (see its Interfaces), in particular `CardService._project(cwd)`, `_detail(card, children)` in `unlit/cli/commands/board.py`, `FakeCardRepo._cards`, the builders, `controller(...)`, `client()(board=...)`, and the test-file names listed there.
- Produces:
  - `unlit.modules.board.domain.published.CardDetail(card: Card, children: tuple[str, ...], owner: Owner)`
  - `CardRepo.children(card_id: str) -> tuple[str, ...]` (and on `DbCardRepo`, `FakeCardRepo`)
  - `CardService.show(cwd: Path, card_id: str) -> CardDetail`
  - `unlit.modules.board.contract`: `ShowCard(cwd: Path, card_id: str)`, `Shown(detail: CardDetail)`, `ShowCardResult = Shown | Outside | Missing`, `CardDetail`
  - `BoardController.show(cmd: ShowCard) -> ShowCardResult`
  - `unlit show ID`; `register(cli)` adds `add` then `show`

- [ ] **Step 1: Write the failing domain test of the detail**

Replace `tests/modules/board/domain/test_published.py` with:

```python
from dataclasses import fields

from unlit.modules.board.domain.published import Card, CardDetail, Owner


def test_a_card_opens_its_detail_with_its_fields_in_this_order():
    names = [field.name for field in fields(Card)]
    assert names == ["id", "title", "description", "status", "parent_id", "created_at", "updated_at"]


def test_an_owner_is_a_project_id_and_name():
    assert [field.name for field in fields(Owner)] == ["id", "name"]


def test_a_card_detail_is_the_card_its_children_and_its_owner():
    assert [field.name for field in fields(CardDetail)] == ["card", "children", "owner"]
```

- [ ] **Step 2: Run it to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/board/domain/test_published.py`
Expected: collection error, `ImportError: cannot import name 'CardDetail' from 'unlit.modules.board.domain.published'`.

- [ ] **Step 3: Add `CardDetail`**

Append to `unlit/modules/board/domain/published.py`:

```python
@dataclass(frozen=True)
class CardDetail:
    """What `show` answers: the card, the ids of its children oldest first, and the project that owns it."""

    card: Card
    children: tuple[str, ...]
    owner: Owner
```

- [ ] **Step 4: Run it to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/board/domain/test_published.py`
Expected: `3 passed`.

- [ ] **Step 5: Write the failing adapter tests of children**

Append to `tests/modules/board/adapters/test_db_card_repo.py`:

```python
def test_children_come_back_oldest_first_and_a_grandchild_is_not_a_child(repo: DbCardRepo):
    repo.add(HOME.id, CARD)
    middle = _card("f2f2f2f2-f2f2-4f2f-8f2f-f2f2f2f2f2f2", CARD.id, "2026-11-28T20:10:17+00:00")
    newest = _card("f3f3f3f3-f3f3-4f3f-8f3f-f3f3f3f3f3f3", CARD.id, "2026-11-28T20:10:18+00:00")
    oldest = _card("f1f1f1f1-f1f1-4f1f-8f1f-f1f1f1f1f1f1", CARD.id, "2026-11-28T20:10:16+00:00")
    for child in (middle, newest, oldest):
        repo.add(HOME.id, child)
    repo.add(HOME.id, _card("f4f4f4f4-f4f4-4f4f-8f4f-f4f4f4f4f4f4", oldest.id, "2026-11-28T20:10:19+00:00"))
    assert repo.children(CARD.id) == (oldest.id, middle.id, newest.id)


def test_a_card_with_no_children_has_none(repo: DbCardRepo):
    repo.add(HOME.id, CARD)
    assert repo.children(CARD.id) == ()
```

- [ ] **Step 6: Run them to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/board/adapters/test_db_card_repo.py`
Expected: the two new tests FAIL with `AttributeError: 'DbCardRepo' object has no attribute 'children'`; the others pass.

- [ ] **Step 7: Add `children` to the port, the adapter and the fake**

Append to the `CardRepo` class in `unlit/modules/board/application/ports/card_repo.py`:

```python
    def children(self, card_id: str) -> tuple[str, ...]:
        """The ids of the cards whose parent is `card_id`, oldest `created_at` first; `()` when there are none. Reads
        only."""
        ...
```

Replace `unlit/modules/board/adapters/db_card_repo.py` with (the new method is `children`, `brd:db.py:709-713`):

```python
from unlit.modules.board.domain.published import Card, Owner
from unlit.platform.sql.client import SqliteClient

_COLUMNS = "id, title, description, status, parent_id, created_at, updated_at"


class DbCardRepo:
    def __init__(self, client: SqliteClient) -> None:
        self._client = client

    def add(self, project_id: str, card: Card) -> None:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                connection.execute("INSERT INTO entities (id, kind, project_id) VALUES (?, 'card', ?)", (card.id, project_id))
                connection.execute(
                    f"INSERT INTO cards ({_COLUMNS}) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (card.id, card.title, card.description, card.status, card.parent_id, card.created_at, card.updated_at),
                )
                connection.commit()
            except BaseException:
                connection.rollback()
                raise

    def get(self, card_id: str) -> Card | None:
        with self._client.connect() as connection:
            row = connection.execute(f"SELECT {_COLUMNS} FROM cards WHERE id = ?", (card_id,)).fetchone()
        return None if row is None else _card(row)

    def owner(self, entity_id: str) -> Owner | None:
        with self._client.connect() as connection:
            row = connection.execute(
                "SELECT projects.id, projects.name FROM entities JOIN projects ON projects.id = entities.project_id "
                "WHERE entities.id = ?",
                (entity_id,),
            ).fetchone()
        return None if row is None else Owner(id=row["id"], name=row["name"])

    def children(self, card_id: str) -> tuple[str, ...]:
        with self._client.connect() as connection:
            rows = connection.execute("SELECT id FROM cards WHERE parent_id = ? ORDER BY created_at", (card_id,)).fetchall()
        return tuple(row["id"] for row in rows)


def _card(row) -> Card:
    return Card(
        id=row["id"],
        title=row["title"],
        description=row["description"],
        status=row["status"],
        parent_id=row["parent_id"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )
```

Append to the `FakeCardRepo` class in `tests/fakes/fake_card_repo.py` (by `created_at`; `sorted` is stable, so ties stay in insertion order):

```python
    def children(self, card_id: str) -> tuple[str, ...]:
        stored = sorted((card for _, card in self._cards.values()), key=lambda card: card.created_at)
        return tuple(card.id for card in stored if card.parent_id == card_id)
```

- [ ] **Step 8: Run them to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/board/adapters/test_db_card_repo.py`
Expected: `14 passed`.

- [ ] **Step 9: Write the failing use-case tests of `show`, and `add`'s follow-ups through `show`**

Run `uv run xarch where tests/modules/board/application/test_show_card.py` (integration tier). Create it:

```python
"""Use case: show a card, whichever project owns it."""
from dataclasses import replace
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import AWAY, C1_ID, F1_ID, HOME, K1_ID, K2_ID, a_card
from unlit.modules.board.contract import CardDetail, Missing, Outside, ShowCard, Shown

HERE = Path("/r/home")
C1 = a_card(id=C1_ID, title="Card")
K1 = a_card(id=K1_ID, title="Older child", parent_id=C1_ID, created_at="2026-02-01T00:00:00+00:00")
K2 = a_card(id=K2_ID, title="Newer child", parent_id=C1_ID, created_at="2026-03-01T00:00:00+00:00")
F1 = a_card(id=F1_ID, title="Far")
FAMILY = ((HOME.id, C1), (HOME.id, K2), (HOME.id, K1))


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"cards": ((HOME.id, C1),)}, ShowCard(HERE, C1_ID), Shown(CardDetail(C1, (), HOME)),
                 id="a card of this project is shown with its owner (brd test_cli.py:416)"),
    pytest.param({"cards": FAMILY}, ShowCard(HERE, C1_ID), Shown(CardDetail(C1, (K1_ID, K2_ID), HOME)),
                 id="its children are listed oldest first (brd test_cli.py:430)"),
    pytest.param({"cards": FAMILY}, ShowCard(HERE, K1_ID), Shown(CardDetail(K1, (), HOME)),
                 id="a child names its parent and has no children"),
    pytest.param({"cards": ((AWAY.id, F1),)}, ShowCard(HERE, F1_ID), Shown(CardDetail(F1, (), AWAY)),
                 id="a card of another project is shown with that owner (brd test_cli.py:1198)"),
    pytest.param({"cards": ((HOME.id, replace(C1, status="in_progress")),)}, ShowCard(HERE, C1_ID),
                 Shown(CardDetail(replace(C1, status="in_progress"), (), HOME)), id="a stored status is shown as it is"),
    pytest.param({}, ShowCard(HERE, "nope"), Missing("nope"), id="an unknown id is missing (brd test_cli.py:452)"),
    pytest.param({"cards": ((HOME.id, C1),)}, ShowCard(HERE, C1_ID[:8]), Missing(C1_ID[:8]),
                 id="an id is matched exactly, never by prefix"),
    pytest.param({"cards": ((HOME.id, C1),), "current": None}, ShowCard(Path("/elsewhere"), C1_ID), Outside("/elsewhere"),
                 id="outside every project even a known card is refused (brd test_cli.py:395)"),
])
def test_show_card(given, when, then):
    assert controller(**given).show(when) == then
```

Replace `tests/modules/board/application/test_add_card.py` with (the import line gains `CardDetail`, `ShowCard`, `Shown`; three standalone tests are appended):

```python
"""Use case: add a card to the current project."""
from dataclasses import replace
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import AN_ID, AWAY, F1_ID, HOME, NOW, P1_ID, UNKNOWN, a_card
from unlit.modules.board.contract import AddCard, Added, CardDetail, Foreign, Missing, Outside, ShowCard, Shown

HERE = Path("/r/home")
ELSEWHERE = Path("/elsewhere")
NEW = a_card(id=str(AN_ID), title="My card", created_at=NOW.isoformat())
P1 = a_card(id=P1_ID, title="Parent")
F1 = a_card(id=F1_ID, title="Far")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, AddCard(HERE, "My card", None, None), Added(NEW),
                 id="a card with a title only is todo (brd test_cli.py:344, test_core.py:256)"),
    pytest.param({}, AddCard(HERE, "My card", "the details", None), Added(replace(NEW, description="the details")),
                 id="the description is stored (brd test_cli.py:361)"),
    pytest.param({}, AddCard(HERE, "", "", None), Added(replace(NEW, title="", description="")),
                 id="an empty title and description are kept as given"),
    pytest.param({"cards": ((HOME.id, P1),)}, AddCard(HERE, "Child", None, P1_ID), Added(replace(NEW, title="Child", parent_id=P1_ID)),
                 id="a child of a card of this project (brd test_core.py:263)"),
    pytest.param({}, AddCard(HERE, "Child", None, UNKNOWN), Missing(UNKNOWN),
                 id="an unknown parent is missing (brd test_cli.py:353, test_core.py:271)"),
    pytest.param({}, AddCard(HERE, "Child", None, ""), Missing(""), id="an empty parent id is looked up, not ignored"),
    pytest.param({"cards": ((AWAY.id, F1),)}, AddCard(HERE, "t", None, F1_ID), Foreign(F1_ID, AWAY),
                 id="a parent of another project is foreign (brd test_cli.py:943, test_project_scope.py:202)"),
    pytest.param({"current": None}, AddCard(ELSEWHERE, "X", None, None), Outside("/elsewhere"),
                 id="outside every project (brd test_cli.py:395)"),
    pytest.param({"current": None}, AddCard(ELSEWHERE, "X", None, "nope"), Outside("/elsewhere"),
                 id="outside wins over a bad parent"),
])
def test_add_card(given, when, then):
    assert controller(**given).add(when) == then


def test_a_new_card_is_created_and_updated_at_the_same_moment():
    result = controller().add(AddCard(HERE, "My card", None, None))
    assert isinstance(result, Added) and result.card.created_at == result.card.updated_at == NOW.isoformat()


def test_an_added_card_is_then_shown_in_its_project():
    board = controller()
    board.add(AddCard(HERE, "My card", None, None))
    assert board.show(ShowCard(HERE, NEW.id)) == Shown(CardDetail(NEW, (), HOME))


def test_a_new_child_is_listed_by_its_parent():
    board = controller(cards=((HOME.id, P1),))
    board.add(AddCard(HERE, "Child", None, P1_ID))
    assert board.show(ShowCard(HERE, P1_ID)) == Shown(CardDetail(P1, (NEW.id,), HOME))


@pytest.mark.parametrize("parent_id", [
    pytest.param(UNKNOWN, id="an unknown parent"),
    pytest.param(F1_ID, id="a parent of another project"),
])
def test_a_refused_card_is_not_stored(parent_id):
    board = controller(cards=((AWAY.id, F1),))
    board.add(AddCard(HERE, "Child", None, parent_id))
    assert board.show(ShowCard(HERE, NEW.id)) == Missing(NEW.id)
```

- [ ] **Step 10: Run them to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/board/application`
Expected: collection errors, `ImportError: cannot import name 'CardDetail' from 'unlit.modules.board.contract'`.

- [ ] **Step 11: Write the service method, the contract and the controller method**

Replace `unlit/modules/board/application/services/card_service.py` with (the new method is `show`; the current project is found first, its value unused):

```python
from pathlib import Path

from unlit.kernel.identifiers import IdSource
from unlit.kernel.time import Clock
from unlit.modules.board.application.ports.card_repo import CardRepo
from unlit.modules.board.application.ports.current_project import CurrentProject
from unlit.modules.board.domain.errors import CardInOtherProject, CardNotFound, NoCurrentProject
from unlit.modules.board.domain.published import Card, CardDetail, Owner


class CardService:
    def __init__(self, repo: CardRepo, current: CurrentProject, clock: Clock, ids: IdSource) -> None:
        self._repo = repo
        self._current = current
        self._clock = clock
        self._ids = ids

    def add(self, cwd: Path, title: str, description: str | None, parent_id: str | None) -> Card:
        project = self._project(cwd)
        if parent_id is not None:
            self._check_parent(project, parent_id)
        now = self._clock.now().isoformat()
        card = Card(
            id=str(self._ids.new()),
            title=title,
            description=description,
            status="todo",
            parent_id=parent_id,
            created_at=now,
            updated_at=now,
        )
        self._repo.add(project.id, card)
        return card

    def show(self, cwd: Path, card_id: str) -> CardDetail:
        self._project(cwd)
        card = self._repo.get(card_id)
        owner = self._repo.owner(card_id)
        if card is None or owner is None:
            raise CardNotFound(card_id)
        return CardDetail(card=card, children=self._repo.children(card_id), owner=owner)

    def _project(self, cwd: Path) -> Owner:
        project = self._current.at(cwd)
        if project is None:
            raise NoCurrentProject(str(cwd))
        return project

    def _check_parent(self, project: Owner, parent_id: str) -> None:
        if self._repo.get(parent_id) is None:
            raise CardNotFound(parent_id)
        owner = self._repo.owner(parent_id)
        if owner is not None and owner.id != project.id:
            raise CardInOtherProject(parent_id, owner)
```

Append to `unlit/modules/board/contract/commands.py`:

```python
@dataclass(frozen=True)
class ShowCard:
    cwd: Path
    card_id: str
```

Replace `unlit/modules/board/contract/results.py` with:

```python
from dataclasses import dataclass

from unlit.modules.board.domain.published import Card, CardDetail, Owner


@dataclass(frozen=True)
class Added:
    card: Card


@dataclass(frozen=True)
class Shown:
    detail: CardDetail


@dataclass(frozen=True)
class Outside:
    start: str


@dataclass(frozen=True)
class Missing:
    card_id: str


@dataclass(frozen=True)
class Foreign:
    card_id: str
    owner: Owner


AddCardResult = Added | Outside | Missing | Foreign
ShowCardResult = Shown | Outside | Missing
```

Replace `unlit/modules/board/contract/__init__.py` with:

```python
from unlit.modules.board.contract.commands import AddCard, ShowCard
from unlit.modules.board.contract.results import AddCardResult, Added, Foreign, Missing, Outside, ShowCardResult, Shown
from unlit.modules.board.domain.published import Card, CardDetail, Owner

__all__ = [
    "AddCard",
    "ShowCard",
    "Added",
    "Shown",
    "Outside",
    "Missing",
    "Foreign",
    "AddCardResult",
    "ShowCardResult",
    "Card",
    "CardDetail",
    "Owner",
]
```

Replace `unlit/modules/board/application/controller.py` with:

```python
from unlit.modules.board.application.services.card_service import CardService
from unlit.modules.board.contract import AddCard, AddCardResult, Added, Foreign, Missing, Outside, ShowCard, ShowCardResult, Shown
from unlit.modules.board.domain.errors import CardInOtherProject, CardNotFound, NoCurrentProject


class BoardController:
    def __init__(self, service: CardService) -> None:
        self._service = service

    def add(self, cmd: AddCard) -> AddCardResult:
        try:
            card = self._service.add(cmd.cwd, cmd.title, cmd.description, cmd.parent_id)
        except NoCurrentProject as error:
            return Outside(error.start)
        except CardNotFound as error:
            return Missing(error.card_id)
        except CardInOtherProject as error:
            return Foreign(error.card_id, error.owner)
        return Added(card)

    def show(self, cmd: ShowCard) -> ShowCardResult:
        try:
            detail = self._service.show(cmd.cwd, cmd.card_id)
        except NoCurrentProject as error:
            return Outside(error.start)
        except CardNotFound as error:
            return Missing(error.card_id)
        return Shown(detail)
```

- [ ] **Step 12: Run them to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/board/application`
Expected: `22 passed` (8 `show` rows; 9 `add` rows and 5 standalone tests).

- [ ] **Step 13: Write the failing rendering and acceptance tests of `show`**

Replace `tests/cli/commands/test_board.py` with (the import line gains `CardDetail`, `ShowCard`, `Shown`; four tests are appended):

```python
import json
import re
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.contract import AddCard, Added, Card, CardDetail, Foreign, Missing, Outside, Owner, ShowCard, Shown

C = Card(id="c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1", title="My card", description=None, status="todo", parent_id=None,
         created_at="2026-11-28T20:10:15.123456+00:00", updated_at="2026-11-28T20:10:15.123456+00:00")
AWAY = Owner(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away")
KEYS = ["id", "kind", "title", "description", "status", "parent_id", "created_at", "updated_at", "blocked_by", "blockers",
        "children", "comments", "refs", "referenced_by"]
DETAIL = {"id": C.id, "kind": "card", "title": "My card", "description": None, "status": "todo", "parent_id": None,
          "created_at": C.created_at, "updated_at": C.updated_at, "blocked_by": [], "blockers": [], "children": [],
          "comments": [], "refs": [], "referenced_by": []}
NOT_ABOVE = "no registered project at or above /r/x; run `unlit init` there"
FOREIGN = f"no card with id f1 in this project; it belongs to project away ({AWAY.id})"


def _error(type: str, message: str) -> str:
    return json.dumps({"ok": False, "error": {"type": type, "message": message}}) + "\n"


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


def _board(**answers) -> Mock:
    return Mock(spec=BoardController, **answers)


def test_an_added_card_is_one_line_of_its_detail_in_order(client):
    shown = client(board=_board(add=lambda cmd: Added(C)))(["add", "--title", "My card"]).output
    document = json.loads(shown)
    assert (shown.count("\n"), list(document), list(document["data"]), document) == (
        1, ["ok", "data"], KEYS, {"ok": True, "data": DETAIL})


def test_a_non_ascii_title_is_escaped_in_json(client):
    shown = client(board=_board(add=lambda cmd: Added(replace(C, title="café ✓"))))(["add", "--title", "x"]).output
    assert '"title": "caf\\u00e9 \\u2713"' in shown


@pytest.mark.parametrize("result, shown", [
    pytest.param(Outside("/r/x"), _error("ProjectNotFoundError", NOT_ABOVE), id="outside every project is the error envelope"),
    pytest.param(Missing("nope"), _error("CardNotFoundError", "no card with id nope"), id="an unknown parent is the error envelope"),
    pytest.param(Foreign("f1", AWAY), _error("CardNotFoundError", FOREIGN), id="a parent of another project names its owner"),
])
def test_add(client, result, shown):
    assert client(board=_board(add=lambda cmd: result))(["add", "--title", "T"]).output == shown


def _sent(cmd: AddCard) -> Added:
    return Added(Card(str(cmd.cwd), cmd.title, repr(cmd.description), type(cmd).__name__, repr(cmd.parent_id), "t", "t"))


@pytest.mark.parametrize("args, title, description, parent_id", [
    pytest.param(["add", "--title", "T"], "T", None, None, id="a title alone is sent with no description and no parent"),
    pytest.param(["add", "--title", "T", "--description", "D", "--parent", "P"], "T", "D", "P", id="a description and a parent are sent"),
    pytest.param(["add", "--title", "T", "--parent", ""], "T", None, "", id="an empty parent is sent as given"),
])
def test_add_sends_the_resolved_working_directory_and_what_was_given(client, tmp_path: Path, monkeypatch, args, title,
                                                                      description, parent_id):
    monkeypatch.chdir(tmp_path)
    data = json.loads(client(board=_board(add=_sent))(args).output)["data"]
    sent = (data["id"], data["title"], data["description"], data["status"], data["parent_id"])
    assert sent == (str(tmp_path.resolve()), title, repr(description), "AddCard", repr(parent_id))


def test_add_without_a_title_does_not_ask_the_controller(client):
    board = _board()
    result = client(board=board)(["add"])
    assert "--title" in _plain(result.output)
    board.add.assert_not_called()


def test_add_help_explains_its_options(client):
    shown = _plain(client()(["add", "--help"]).output)
    texts = ("Create a card.", "Card title.", "Card description.", "Parent card id.")
    assert ([flag in shown for flag in ("--title", "--description", "--parent")], [text in shown for text in texts]) == (
        [True, True, True], [True, True, True, True])


def test_a_shown_card_is_its_detail_then_its_owner(client):
    shown = client(board=_board(show=lambda cmd: Shown(CardDetail(C, ("k1", "k2"), AWAY))))(["show", C.id]).output
    document = json.loads(shown)
    data = {**DETAIL, "children": ["k1", "k2"], "project": {"id": AWAY.id, "name": "away"}}
    assert (shown.count("\n"), list(document["data"]), document) == (1, [*KEYS, "project"], {"ok": True, "data": data})


@pytest.mark.parametrize("result, shown", [
    pytest.param(Outside("/r/x"), _error("ProjectNotFoundError", NOT_ABOVE), id="outside every project is the error envelope"),
    pytest.param(Missing("nope"), _error("CardNotFoundError", "no card, issue, or document with id nope"),
                 id="an unknown id names cards, issues and documents"),
])
def test_show(client, result, shown):
    assert client(board=_board(show=lambda cmd: result))(["show", "nope"]).output == shown


def _shown(cmd: ShowCard) -> Shown:
    return Shown(CardDetail(Card(str(cmd.cwd), cmd.card_id, None, type(cmd).__name__, None, "t", "t"), (), AWAY))


def test_show_sends_the_resolved_working_directory_and_the_id(client, tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    data = json.loads(client(board=_board(show=_shown))(["show", "X"]).output)["data"]
    assert (data["id"], data["title"], data["status"]) == (str(tmp_path.resolve()), "X", "ShowCard")


def test_show_help_explains_its_argument(client):
    shown = _plain(client()(["show", "--help"]).output)
    assert ("Show a card, issue, or document in full." in shown, "Id of the card, issue, or document to show." in shown) == (
        True, True)
```

Append to `tests/acceptance/test_cards.py`:

```python
def test_show_of_a_fresh_card_names_its_project(client, home):
    card = _data(client(["add", "--title", "My card"]))
    shown = _data(client(["show", card["id"]]))
    assert (list(shown), shown["status"], shown["children"], shown["blocked_by"]) == ([*KEYS, "project"], "todo", [], [])
    assert shown == {**card, "project": {"id": home["id"], "name": home["name"]}}


def test_show_lists_a_parents_children_and_a_child_names_its_parent(client, home):
    parent = _data(client(["add", "--title", "Parent"]))
    child = _data(client(["add", "--title", "Child", "--parent", parent["id"]]))
    shown_parent = _data(client(["show", parent["id"]]))
    shown_child = _data(client(["show", child["id"]]))
    assert (shown_parent["children"], shown_child["parent_id"], shown_child["children"]) == ([child["id"]], parent["id"], [])


def test_show_of_an_unknown_id_is_refused(client, home):
    assert _error(client(["show", "nope"])) == {"type": "CardNotFoundError", "message": "no card, issue, or document with id nope"}


def test_show_outside_every_project_is_refused(client, tmp_path: Path, monkeypatch, home):
    card = _data(client(["add", "--title", "My card"]))
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    monkeypatch.chdir(folder)
    message = f"no registered project at or above {folder.resolve()}; run `unlit init` there"
    assert _error(client(["show", card["id"]])) == {"type": "ProjectNotFoundError", "message": message}


def test_show_answers_a_card_of_any_project_with_its_owner(client, tmp_path: Path, monkeypatch, home):
    mine = _data(client(["add", "--title", "Mine"]))
    away = tmp_path / "away"
    away.mkdir()
    monkeypatch.chdir(away)
    project = _data(client(["init"]))
    far = _data(client(["add", "--title", "Far"]))
    monkeypatch.chdir(tmp_path / "home")
    owners = (_data(client(["show", far["id"]]))["project"], _data(client(["show", mine["id"]]))["project"])
    assert owners == ({"id": project["id"], "name": "away"}, {"id": home["id"], "name": "home"})


def test_show_from_a_subfolder_answers_the_card_added_there_with_its_project(client, tmp_path: Path, monkeypatch, home):
    sub = tmp_path / "home" / "src" / "deep"
    sub.mkdir(parents=True)
    monkeypatch.chdir(sub)
    card = _data(client(["add", "--title", "Deep"]))
    assert _data(client(["show", card["id"]]))["project"] == {"id": home["id"], "name": "home"}


def test_a_title_and_description_come_back_from_the_store_exactly_as_given(client, home):
    title = 'say "hi" \\ café ✓'
    card = _data(client(["add", "--title", title, "--description", "line one\nline two"]))
    empty = _data(client(["add", "--title", "", "--description", ""]))
    shown = (_data(client(["show", card["id"]])), _data(client(["show", empty["id"]])))
    assert [(item["title"], item["description"]) for item in shown] == [(title, "line one\nline two"), ("", "")]
```

- [ ] **Step 14: Run them to verify they fail**

Run: `timeout 300 uv run pytest -q tests/cli/commands/test_board.py tests/acceptance/test_cards.py`
Expected: the new `show` tests FAIL (`No such command 'show'`, exit 2; the rendering ones on `json.loads` of an empty output or an unequal output); the `add` tests still pass.

- [ ] **Step 15: Write the `show` command**

Replace `unlit/cli/commands/board.py` with (the new function is `show`; `register` adds `add` then `show`):

```python
from pathlib import Path

import typer

from unlit.cli.dependencies import board_controller
from unlit.cli.terminal import refuse, render
from unlit.modules.board.contract import AddCard, Added, Card, Foreign, Missing, Outside, ShowCard, Shown

_Title = typer.Option(..., "--title", help="Card title.")
_Description = typer.Option(None, "--description", help="Card description.")
_Parent = typer.Option(None, "--parent", help="Parent card id.")
_EntityId = typer.Argument(..., help="Id of the card, issue, or document to show.")


def add(ctx: typer.Context, title: str = _Title, description: str | None = _Description, parent: str | None = _Parent) -> None:
    """Create a card."""
    match board_controller(ctx).add(AddCard(Path.cwd().resolve(), title, description, parent)):
        case Added(card):
            render(_detail(card, ()), pretty=False)
        case Outside(start):
            refuse("ProjectNotFoundError", f"no registered project at or above {start}; run `unlit init` there", pretty=False)
        case Missing(card_id):
            refuse("CardNotFoundError", f"no card with id {card_id}", pretty=False)
        case Foreign(card_id, owner):
            refuse(
                "CardNotFoundError",
                f"no card with id {card_id} in this project; it belongs to project {owner.name} ({owner.id})",
                pretty=False,
            )


def show(ctx: typer.Context, entity_id: str = _EntityId) -> None:
    """Show a card, issue, or document in full."""
    match board_controller(ctx).show(ShowCard(Path.cwd().resolve(), entity_id)):
        case Shown(detail):
            owner = {"id": detail.owner.id, "name": detail.owner.name}
            render({**_detail(detail.card, detail.children), "project": owner}, pretty=False)
        case Outside(start):
            refuse("ProjectNotFoundError", f"no registered project at or above {start}; run `unlit init` there", pretty=False)
        case Missing(card_id):
            refuse("CardNotFoundError", f"no card, issue, or document with id {card_id}", pretty=False)


def _detail(card: Card, children: tuple[str, ...]) -> dict[str, object]:
    return {
        "id": card.id,
        "kind": "card",
        "title": card.title,
        "description": card.description,
        "status": card.status,
        "parent_id": card.parent_id,
        "created_at": card.created_at,
        "updated_at": card.updated_at,
        "blocked_by": [],
        "blockers": [],
        "children": list(children),
        "comments": [],
        "refs": [],
        "referenced_by": [],
    }


def register(cli: typer.Typer) -> None:
    """Add `add` and `show` to `cli` as top-level commands."""
    cli.command()(add)
    cli.command()(show)
```

- [ ] **Step 16: Run them to verify they pass**

Run: `timeout 300 uv run pytest -q tests/cli/commands/test_board.py tests/acceptance/test_cards.py`
Expected: `31 passed` (15 rendering, 16 acceptance).

- [ ] **Step 17: Run the three gates**

Run: `timeout 300 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: `466 passed`; `All checks passed!`; `OK: no violations` and an `enforcement` section with no finding under it. If ruff reports `I001`, run `uv run ruff check --fix` (import order only) and re-run the gates.

- [ ] **Step 18: Commit**

```bash
git add unlit tests
git commit -m "feat: unlit show, a card of any project with its children and its owner, as brd does"
```

---

## Self-review against the spec

- Required outcome 1 (`projects`: `FindCurrentProject`, `Found`, `FindCurrentProjectResult`, `__all__`, `find_current` over `service.current`, no service change): Task 1 Steps 1-4. Outcome 2 (domain `Card`, `Owner`, `CardDetail`, errors): Task 1 Step 7, Task 2 Step 3. Outcome 3 (ports `CardRepo` four methods, `CurrentProject.at`): Task 1 Steps 11, 15; Task 2 Step 7. Outcome 4 (service `add`, `show`): Task 1 Step 19, Task 2 Step 11. Outcome 5 (contract): Task 1 Step 19, Task 2 Step 11. Outcome 6 (controller mappings): same steps. Outcome 7 (`DbCardRepo` with `BEGIN IMMEDIATE`, rollback, bound parameters, private `_card`; `ProjectsCurrentProject` with private `_Projects`): Task 1 Steps 11, 15; Task 2 Step 7. Outcome 8 (CLI `add`/`show`, `_detail` 14 keys, literals, `register` order and docstring, `board_controller`, one at-or-above literal per command): Task 1 Step 23, Task 2 Step 15. Outcome 9 (wiring): Task 1 Step 27. Outcome 10 (fakes, builders, helper, conftest): Task 1 Steps 17, 21; Task 2 Step 7. Skeleton (`application/logic/__init__.py`, every package and test folder an `__init__.py`): Task 1 Steps 5, 7.
- Tests: domain field orders (Task 1 Step 5, Task 2 Step 1); `add` table, all 9 rows of the spec, plus `created_at == updated_at` (Task 1 Step 17) and the follow-ups through `show` — shown after add, a new child listed by its parent, each parent refusal storing nothing (Task 2 Step 9); `show` table, all 8 rows (Task 2 Step 9); find-current table, 5 rows (Task 1 Step 1); `DbCardRepo`: add/get round trip, NULLs, unknown/issue/prefix/capitals → `None`, plain-connection visibility, owner of card/issue/unknown, trigger with rollback, no lock after a failed add (Task 1 Step 9), children order, grandchild, none (Task 2 Step 5); `ProjectsCurrentProject` translation and the command sent (Task 1 Step 13); rendering: detail in order with no `project`, non-ASCII escaped, `Outside`/`Missing`/`Foreign` for `add`, the sent commands incl. `--parent ""`, no title not calling the controller, `add --help` (Task 1 Step 21); `show` detail then `project` 15th, `Outside`/`Missing` for `show`, sent command, `show --help` (Task 2 Step 13); acceptance: every bullet of the spec's list (Task 1 Step 25 for `add`, Task 2 Step 13 for `show`).
- Error paths: every row has a test; a store write failing propagates uncaught (trigger and duplicate-id rows of the adapter test); `--pretty`/`--blocked-by` are simply not options (Typer's usage error), as the `add` without `--title` acceptance test shows for the usage-error path.
- Not ported / out of scope: nothing of them is planned.
- Placeholders: none; every code step shows the code.
- Types: `AddCard(cwd, title, description, parent_id)`, `ShowCard(cwd, card_id)`; `Outside.start`, `Missing.card_id`, `Foreign(card_id, owner)`, `Shown.detail`; `CardDetail(card, children, owner)`; `CardService(repo, current, clock, ids)`; `controller(owners, cards, current, now, ids)` — the same names in both tasks.
- Every code block was run in scratch worktrees at `43b1118`; the gates were clean after each task (439, then 466 tests).
<!-- task-pipeline: validated -->
