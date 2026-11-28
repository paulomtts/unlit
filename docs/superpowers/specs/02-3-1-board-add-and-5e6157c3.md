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
