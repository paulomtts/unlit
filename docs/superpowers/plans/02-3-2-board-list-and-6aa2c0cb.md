# 02.3.2 board: `list` and `update` cards — spec

Card `6aa2c0cb`, story 3 (Cards) of phase 02, second subtask. Built on 02.3.1 (`5e6157c3`, present at `32d06d7`).
Parent design: `docs/superpowers/specs/2026-11-28-phase-02-board-design.md` (cited as *design*, by line). Earlier
spec: `docs/superpowers/specs/02-3-1-board-add-and-5e6157c3.md` (*02.3.1*), by line. Source ported:
`/home/mtts/Code/brd` at `b2635ed`, read-only (cited as `brd:<file>:<line>`).

## Intent

Two more board commands, on the `board` module 02.3.1 created:

- **`unlit list [--status S] [--parent ID]`** answers the current project's cards, oldest first,
  each as its full card detail, optionally filtered by stored status and by parent. Filters are never validated: a
  value that matches nothing answers `[]`.
- **`unlit update ID [--title T] [--description D] [--status S] [--parent ID] [--clear-parent]`**
  edits the given fields of a card of the current project and answers its detail. `blocked` and any other value
  outside the six stored statuses are refused with `InvalidStatusError`; a parent that would close a loop is refused
  with `CycleError`; an unknown or foreign card (the card itself or the new parent) with `CardNotFoundError`.
- Both answer `ProjectNotFoundError` outside every registered project.
- Neither takes `--pretty`/`--human`: sibling card 02.3.7 (`e18a73da`, "`--pretty` and `--human` for the card
  commands") owns that flag and `brd`'s human text for `list`, `update` and their errors. The card's shared sentence
  about `--pretty` text applies to commands that have the flag in scope, as for 02.3.1.

## Inherited constraints

| Constraint | Source |
|---|---|
| Rewrite into the rings, not a copy; `brd`'s tests ported as scenarios | design l. 32-35, 81 |
| Board behaviour is not changed; oddities are ported as they are and listed | design l. 48 |
| Same JSON envelope, field names, `error.type`, exit codes; ids and timestamps compared by shape | design l. 20-22 |
| One JSON line on stdout, errors included; `error.type` is `brd`'s class name (`InvalidStatusError` named); exit 0 or 1 | design l. 153-157 |
| Stored statuses `todo`, `in_progress`, `done`, `merged`, `canceled`, `archived`; `blocked` is derived, never stored, refused on update; cycles refused on write and fail closed on read | design l. 127-131 |
| Ids are full uuid4 strings matched exactly; no prefix matching | design l. 132 |
| A command acts on the current project (deepest registered folder at or above the cwd); a foreign id is refused with the owner's name | design l. 138-140 |
| Board commands are top level (`unlit list`, `unlit update`) | design l. 108-110 |
| Clock through the kernel port; the working directory read in `cli/` and passed in | design l. 120-121 |
| No SQL outside `adapters/`/`platform/`; clock and environment not read outside `bootstrap/`/`platform/` | design l. 60-61 |
| `BEGIN IMMEDIATE` for writes that must not interleave; schema unchanged (no migration) | design l. 113-115 |
| No loosening, no baseline, no edit of `tests/architecture/test_rules.py` or the profile | design l. 57-59; `AGENTS.md` |
| The three gates pass with this subtask alone; it is a vertical slice | design l. 67-71; card |
| No `#` comments in `unlit/` or `tests/`; docstrings state a contract only; no new runtime dependency | design l. 65-66, 72-73; card |
| Domain rules: unit tables; use case: one Given/When/Then table over the controller with fakes, a row per `Result` variant; adapters on a real SQLite file; commands: rendering and acceptance tests | design l. 161-167 |
| A `brd` scenario with no place here is listed as not ported, with the reason | design l. 168-169 |
| Board failures through `cli/terminal.py`'s `refuse`, successes through `render`, both with `pretty=False` | 02.3.1 l. 119-121; 02.2.3 l. 27 |
| `--pretty`/`--human` for `list` and `update` belongs to a sibling subtask | card 02.3.7 (`e18a73da`) |
| `status` in a detail is the stored status (no blocker can be written yet); `refs`/`referenced_by`/`comments`/`blocked_by`/`blockers` are `[]` | 02.3.1 l. 387-394 |
| Do not push, do not run `uv tool install`, do not touch `~/.local` | card |

## Behaviour ported from `brd`

`brd:src/brd/cli/cards.py:52-110`, `brd:src/brd/core.py:119-126,150-171,232-272`, `brd:src/brd/db.py:107,649-679`,
`brd:src/brd/entities.py:41-45`.

### Order of checks (both commands)

1. The current project of `Path.cwd().resolve()` is found first, by the rule 02.3.1 l. 54-57 uses (unchanged). None:
   `ProjectNotFoundError`, message exactly ``f"no registered project at or above {start}; run `unlit init` there"``,
   exit 1, nothing written, whatever the other arguments say (`brd:test_cli.py:388-413` has rows for `list` and
   `update`).
2. Then the command's own checks, below.

### `list`

Signature (Typer options, this order): `--status` (string, optional, help `Filter by stored status.`), `--parent`
(string, optional, help `Only cards whose parent is this card id.`). Command name `list`, help (the
docstring) `List cards, optionally filtered.` (`brd:cli/cards.py:52-60`).

1. The cards whose entity belongs to the current project, `ORDER BY cards.created_at` (`brd:db.py:659-679`).
2. `--status S` given (`is not None`): only cards whose **stored** status equals `S` exactly. Never validated:
   `blocked`, `cancelled`, `TODO` or `""` answer `[]`, exit 0.
3. `--parent ID` given (`is not None`, so `""` counts): only cards whose `parent_id` equals `ID` exactly. Never looked
   up: an unknown id, `""`, a prefix, or **another project's card** answer `[]`, exit 0 (`brd:test_project_scope.py:432`,
   `brd:test_cli.py:1185-1187`). `--parent` absent: no parent filter, so children are listed too
   (`brd:test_cli.py:470`). (`brd`'s "parent IS NULL" filter cannot be asked for from the command line.)
4. Both filters given: both apply.
5. Each item is the card detail of 02.3.1 l. 97-117 — the 14 keys in that order, `children` computed for real
   (direct children, oldest first), **no** `project` key (`brd:test_cli.py:1206`). An empty result is `"data": []`.
6. Reads only.

### `update`

Signature: argument `ID` (string, required, help `Id of the card to update.`; the parameter is named `card_id`, so
Typer shows it as `CARD_ID`, as `brd` does); options in this order: `--title`
(string, optional, help `New title.`), `--description` (string, optional, help `New description.`), `--status`
(string, optional, help `New stored status: todo, in_progress, done, merged, canceled or archived (cannot be
'blocked').`), `--parent` (string, optional, help `New parent card id.`), `--clear-parent` (flag, default off, help
`Detach the card from its parent.`, declared `typer.Option(False, "--clear-parent", ...)` as `brd`).
Command help: `Edit a card's fields.` (`brd:cli/cards.py:76-110`). A missing `ID` is Typer's usage error (exit 2).

Checks, in exactly this order; every check precedes any write, so a refusal writes nothing (`brd:core.py:232-272`):

1. **The card.** No row in `cards` with id `ID` (an unknown id, a prefix, `""`, an issue or document id of any
   project): `CardNotFoundError`, `f"no card with id {ID}"` (`brd:core.py:160-165`, `brd:test_project_scope.py:289`).
   A card owned by another project: `CardNotFoundError`,
   `f"no card with id {ID} in this project; it belongs to project {owner.name} ({owner.id})"` (`brd:core.py:150-157`,
   `brd:entities.py:41-45`, `brd:test_cli.py:938`). This comes before every other check: a foreign card with
   `--status blocked` answers the foreign refusal.
2. **`--status blocked`**: `InvalidStatusError`, exactly `status cannot be set to 'blocked' directly; it is derived`.
3. **`--status S`, `S` not one of the six** (`""` included, matched case-sensitively): `InvalidStatusError`,
   `f"invalid card status {S!r}; use one of todo, in_progress, done, merged, canceled, archived"` — `!r` is Python's
   `repr`, so `cancelled` reads `'cancelled'` and `""` reads `''` (`brd:core.py:251-255`, `brd:db.py:107`).
4. **The parent.**
   - `--clear-parent` given: the new `parent_id` is NULL. It **wins** over `--parent`: a `--parent` given with it is
     not looked up, so an unknown or foreign one is not refused (`brd:test_cli.py:607-623`, `brd:cli/cards.py:97`).
   - else `--parent P` given (`is not None`, `""` included): `P` is checked exactly as the card in step 1 (same two
     `CardNotFoundError` messages, with `P`); then if `P` is `ID` itself, or `ID` is reached by walking up from `P`
     through stored `parent_id`s, `CycleError`, exactly `f"setting {ID}'s parent to {P} would create a cycle"`
     (`brd:core.py:119-126,261-263`). A walk that reaches a card it already visited (a cycle already stored, not
     through `ID`) also answers that `CycleError` (see Decisions: fail closed). A walk stops at a NULL `parent_id` or
     at an id that is not a card (`brd:test_core.py:242`).
5. **The write.** The fields to write are exactly those given: `title` if `--title` is given, `description` if
   `--description` is given, `status` if `--status` is given, `parent_id` if `--clear-parent` or `--parent` is given.
   `""` counts as given and is stored as `""`. A value equal to the stored one still counts. If at least one field is
   to be written, `updated_at` becomes `clock.now().isoformat()` and those columns plus `updated_at` are written in
   one `UPDATE` of that one row; no other column changes, `created_at` never (`brd:test_core.py:282,413`). With no
   field to write, nothing is written and `updated_at` is unchanged (`brd:test_core.py:421`).
6. **Answer**: the card as stored after the write, as the 14-key detail (children computed for real), no `project`
   key.

The schema stays the second guard: `cards_parent_project_update` (`unlit/platform/sql/tables/cards.py`) refuses a
foreign parent and the status `CHECK` refuses a seventh status. The service's checks come first, so neither fires
from `update`.

### Output

Success `{"ok": true, "data": <list of details | detail>}` on one line through `render(data, pretty=False)`, exit 0;
an empty list is `"data": []`. Failures through `refuse(type, message, pretty=False)`, exit 1.

## Required outcome

Run `uv run xarch where <path>` before creating each file. Names below are the spec's; the planner may refine them
within the naming table of `docs/project/architecture.md` section 8.8 (Result variants one word, unions
`<Verb>Result`).

### 1. Domain — `unlit/modules/board/domain/`

- `errors.py` gains, as the existing three are written: `StatusIsDerived()` (no value), `UnknownStatus(status: str)`,
  `ParentCycle(card_id: str, parent_id: str)`.
- A stored-status value, e.g. `status.py` (unit-tested in `tests/modules/board/domain/test_status.py`):
  `STORED_STATUSES = ("todo", "in_progress", "done", "merged", "canceled", "archived")` in that order, and a frozen
  `StoredStatus(value: str)` whose construction raises `StatusIsDerived` for `"blocked"` and `UnknownStatus(value)`
  for anything else outside `STORED_STATUSES`. (A class, since `domain/` may hold no public top-level function.)

### 2. Pure rule — `unlit/modules/board/application/logic/parent_cycle.py`

`closes_a_cycle(card_id: str, new_parent_id: str, parents: Mapping[str, str | None]) -> bool`: walking from
`new_parent_id` through `parents` (card id → its `parent_id`), True when it meets `card_id`, or meets an id it already
visited; False when it reaches `None` or an id not in `parents`. Values in, no callable (`no-callbacks`), no I/O.

### 3. Port — `unlit/modules/board/application/ports/card_repo.py`

`CardRepo` gains (docstrings state the contracts):
- `in_project(project_id: str, status: str | None, parent_id: str | None) -> tuple[Card, ...]`: the project's cards,
  oldest `created_at` first; `status`/`parent_id` not `None` keep only exact matches. Reads only.
- `parents(project_id: str) -> Mapping[str, str | None]`: every card id of the project with its `parent_id`. Reads only.
- `update(card_id: str, changes: Mapping[str, str | None]) -> None`: write exactly the given columns of that card in
  one statement; keys are among `title`, `description`, `status`, `parent_id`, `updated_at`.
  (A `Mapping`, not a dataclass of `Card`'s fields: such a class would be reported by `no-twins`.)

### 4. Service — `unlit/modules/board/application/services/card_service.py`

- `list_cards(cwd: Path, status: str | None, parent_id: str | None) -> tuple[CardDetail, ...]`: current project
  first (`NoCurrentProject`); then `CardDetail(card, repo.children(card.id), project)` for each card of
  `repo.in_project(project.id, status, parent_id)`.
- `update(cwd: Path, card_id: str, title: str | None, description: str | None, status: str | None,
  parent_id: str | None, clear_parent: bool) -> CardDetail`: the checks of "`update`" in order — current project;
  the card checked as `_check_parent` already checks a parent (`CardNotFound` / `CardInOtherProject`; rename the
  helper to fit both uses); `StoredStatus(status)` when `status is not None`; `clear_parent` → `parent_id` NULL,
  else `parent_id is not None` → the same check on it, then `closes_a_cycle(card_id, parent_id,
  repo.parents(project.id))` raises `ParentCycle(card_id, parent_id)`; build `changes`; if any, add `updated_at`
  and `repo.update`; answer `CardDetail(repo.get(card_id), repo.children(card_id), project)`.

### 5. Contract — `unlit/modules/board/contract/`

- `commands.py`: `ListCards(cwd: Path, status: str | None, parent_id: str | None)`, `UpdateCard(cwd: Path,
  card_id: str, title: str | None, description: str | None, status: str | None, parent_id: str | None,
  clear_parent: bool)`.
- `results.py`: `Listed(details: tuple[CardDetail, ...])`, `Updated(detail: CardDetail)`, `Derived()` (the status
  `blocked`), `Invalid(status: str)`, `Cyclic(card_id: str, parent_id: str)`;
  `ListCardsResult = Listed | Outside`; `UpdateCardResult = Updated | Outside | Missing | Foreign | Derived | Invalid |
  Cyclic`.
- `__init__.py`: the new names in `__all__`.

### 6. Controller — `unlit/modules/board/application/controller.py`

- `list_cards(cmd: ListCards) -> ListCardsResult`: `NoCurrentProject` → `Outside(e.start)`; else `Listed(details)`.
- `update(cmd: UpdateCard) -> UpdateCardResult`: `NoCurrentProject` → `Outside`; `CardNotFound` → `Missing(e.card_id)`;
  `CardInOtherProject` → `Foreign(e.card_id, e.owner)`; `StatusIsDerived` → `Derived()`; `UnknownStatus` →
  `Invalid(e.status)`; `ParentCycle` → `Cyclic(e.card_id, e.parent_id)`; else `Updated(detail)`. `Missing`/`Foreign`
  carry whichever id was refused (the card's or the parent's).

### 7. Adapter — `unlit/modules/board/adapters/db_card_repo.py`

- `in_project`: `SELECT <the seven columns, cards.-qualified> FROM cards JOIN entities ON entities.id = cards.id
  WHERE entities.project_id = ?` plus `AND cards.status = ?` / `AND cards.parent_id = ?` when given,
  `ORDER BY cards.created_at`. Parameters always bound.
- `parents`: `SELECT cards.id, cards.parent_id FROM cards JOIN entities … WHERE entities.project_id = ?`.
- `update`: column names taken only from the fixed list `title, description, status, parent_id, updated_at` (a key
  outside it raises `ValueError`; no input text is ever put into SQL), `UPDATE cards SET <col> = ?, … WHERE id = ?`,
  commit; an exception (trigger, `CHECK`) rolls back and propagates.

### 8. CLI — `unlit/cli/commands/board.py`

- `list_cards(ctx, status = Option(None, "--status", …), parent = Option(None, "--parent", …))`, docstring
  `List cards, optionally filtered.`, registered as `cli.command(name="list")(list_cards)` (a function named `list`
  would shadow the builtin `_detail` uses). Sends `ListCards(Path.cwd().resolve(), status, parent)`.
  `Listed(details)` → `render([_detail(d.card, d.children) for d in details], pretty=False)`. `Outside(start)` →
  `refuse("ProjectNotFoundError", …, pretty=False)`.
- `update(ctx, card_id = Argument(...), title, description, status, parent, clear_parent)`, docstring
  `Edit a card's fields.`. Sends `UpdateCard(Path.cwd().resolve(), card_id, title, description, status, parent,
  clear_parent)`. `Updated(d)` → `render(_detail(d.card, d.children), pretty=False)`; `Outside`, `Missing` (`no card
  with id {id}`), `Foreign` (02.3.1's message), `Derived` → `InvalidStatusError` with the blocked message, `Invalid(s)`
  → `InvalidStatusError` with the `{s!r}` message, `Cyclic(c, p)` → `CycleError` with the cycle message; all with
  `pretty=False`. `error.type` strings stay literals here.
- `register` adds `add`, `show`, `list`, `update` in that order; its docstring names all four.
- The at-or-above and foreign messages now appear in several commands: if `no-duplicates` reports them, share them
  through private helpers in this file.
- `add` and `show` are not changed.

### 9. Test support

- `tests/fakes/fake_card_repo.py`: `in_project` (cards stored with that project id, filtered, sorted by `created_at`,
  ties in insertion order), `parents`, `update` (`dataclasses.replace` of the stored card with the changes).
- `tests/modules/board/builders.py`: more fixed uuid4 ids if needed (e.g. `C2_ID`, `C3_ID`), a `LATER` timestamp
  string; `a_card` unchanged in signature.
- No change to `bootstrap/app.py`, `cli/dependencies.py`, `tests/cli/conftest.py`, the schema or migrations.

## Tests

Tables use `pytest.mark.parametrize(..., [pytest.param(..., id="...")])`; ported scenarios carry their `brd` origin
in the id where useful, never in a `#` comment; no branches in a test body. Below, `C1`, `C2`, `P1`, `K1`, `K2`,
`F1` are cards built with `a_card` and the builders' fixed ids; `(HOME.id, X)` means X is stored in `home`.

**unit — `tests/modules/board/domain/test_status.py`.** Reason: a value's invariant, built and asked (design l. 161).
- each of the six statuses builds a `StoredStatus` holding it; `STORED_STATUSES` is exactly the six in `brd`'s order.
- `"blocked"` raises `StatusIsDerived`; `"cancelled"` (`brd:test_core.py:681`), `""`, `"TODO"`, `"open"` raise
  `UnknownStatus` holding the value.

**unit — `tests/modules/board/application/logic/test_parent_cycle.py`.** Reason: a pure rule, one table
(design l. 161). `parents` maps given inline.

| id | card, new parent | parents | then |
|---|---|---|---|
| a card as its own parent | `a`, `a` | `{a: None}` | True |
| direct: the new parent is its child (`brd:test_core.py:116`) | `a`, `b` | `{a: None, b: a}` | True |
| indirect: a grandchild (`:122`) | `a`, `c` | `{a: None, b: a, c: b}` | True |
| unrelated cards (`:129`) | `a`, `b` | `{a: None, b: None}` | False |
| moving under a sibling | `b`, `c` | `{a: None, b: a, c: a}` | False |
| moving under its own ancestor's ancestor | `c`, `a` | `{a: None, b: a, c: b}` | False |
| a new parent that is not a card (`:242`) | `a`, `ghost` | `{a: None}` | False |
| a stored cycle not through the card fails closed | `a`, `x` | `{a: None, x: y, y: x}` | True |

**integration — `tests/modules/board/application/test_list_cards.py`.** Reason: `ListCardsResult`'s table through
the real controller and service with fakes (`scenario-coverage`; design l. 162-163). `then` lists the cards in order;
each item is `CardDetail(card, its children, HOME)`.

| id | given | when `ListCards(cwd, status, parent_id)` | then |
|---|---|---|---|
| all of this project's cards, oldest first (`brd:test_cli.py:460`, `test_db.py:647`) | C2 (later), C1 (earlier) | `(…, None, None)` | `Listed((C1, C2))` |
| children are listed with no parent filter, and each names its children (`brd:test_cli.py:470`) | P1; K1 (parent P1) | `(…, None, None)` | `Listed((P1 with (K1,), K1 with ()))` |
| filtered by parent (`brd:test_cli.py:480`, `test_db.py:609`) | P1; K2, K1 (parent P1); C1 | `(…, None, P1.id)` | `Listed((K1, K2))` |
| filtered by stored status (`brd:test_cli.py:490`, `test_db.py:602`) | C1 todo, C2 done | `(…, "done", None)` | `Listed((C2,))` |
| both filters apply | P1; K1 todo, K2 done (parent P1); C1 done | `(…, "done", P1.id)` | `Listed((K2,))` |
| a status nothing has (`brd:test_cli.py:505`) | C1 todo | `(…, "done", None)` | `Listed(())` |
| `blocked` is never stored | C1 todo | `(…, "blocked", None)` | `Listed(())` |
| an unknown status is not refused | C1 | `(…, "bogus", None)` | `Listed(())` |
| an unknown parent is not refused | C1 | `(…, None, UNKNOWN)` | `Listed(())` |
| an empty parent id matches no card | C1 | `(…, None, "")` | `Listed(())` |
| a parent of another project answers nothing (`brd:test_project_scope.py:432`) | `(AWAY.id, F1)`; C1 | `(…, None, F1.id)` | `Listed(())` |
| another project's cards are left out (`brd:test_project_scope.py:425`, `test_cli.py:1183`) | C1; `(AWAY.id, F1)` | `(…, None, None)` | `Listed((C1,))` |
| an empty board | — | `(…, None, None)` | `Listed(())` |
| outside every project (`brd:test_cli.py:395`) | C1, `current=None` | `("/elsewhere", None, None)` | `Outside("/elsewhere")` |

**integration — `tests/modules/board/application/test_update_card.py`.** Reason: `UpdateCardResult`'s table, one
row per variant and per check order (design l. 162-163). Given cards are created at `OLD`; the clock reads `NOW`, so
a written card has `updated_at == NOW.isoformat()` and `created_at == OLD`. `then` names the expected result;
`Updated` rows give the expected card (and children).

| id | given | when `UpdateCard(cwd, id, title, description, status, parent, clear)` | then |
|---|---|---|---|
| a new title, other fields kept (`brd:test_cli.py:510`, `test_core.py:282`) | C1 title `Old`, description `d` | `(C1, "New", …)` | `Updated(C1 title New, description d, updated NOW)` |
| a new description | C1 | `(C1, description="the details")` | `Updated(description the details, updated NOW)` |
| an empty title and description are written as given | C1 `t`/`d` | `(C1, "", "")` | `Updated(title "", description "")` |
| each stored status is accepted (`brd:test_core.py:674`; six rows) | C1 todo | `(C1, status=s)` | `Updated(status s)` |
| reparented under a card of this project (`brd:test_cli.py:607`) | P1, C1 | `(C1, parent=P1.id)` | `Updated(parent_id P1.id)` |
| the parent is cleared (`brd:test_core.py:302`) | P1; K1 (parent P1) | `(K1, clear=True)` | `Updated(parent_id None)` |
| clearing wins over a parent given with it (`brd:test_cli.py:620`) | P1; K1 (parent P1) | `(K1, parent=P1.id, clear=True)` | `Updated(parent_id None)` |
| clearing wins over an unknown parent: it is not looked up | K1 (parent P1), P1 | `(K1, parent="nope", clear=True)` | `Updated(parent_id None)` |
| clearing wins over a foreign parent | K1 (parent P1), P1; `(AWAY.id, F1)` | `(K1, parent=F1.id, clear=True)` | `Updated(parent_id None)` |
| clearing a card with no parent still stamps it | C1 | `(C1, clear=True)` | `Updated(C1, updated NOW)` |
| a value equal to the stored one still stamps it | C1 title `t` | `(C1, "t")` | `Updated(C1, updated NOW)` |
| no field given writes nothing (`brd:test_core.py:421`) | C1 | `(C1)` | `Updated(C1 unchanged, updated OLD)` |
| the answer lists the card's children | C1; K1 (parent C1) | `(C1, "x")` | `Updated(detail with children (K1,))` |
| outside every project, before any other check (`brd:test_cli.py:395`) | C1, `current=None` | `("/elsewhere", C1, status="blocked")` | `Outside("/elsewhere")` |
| an unknown card (`brd:test_core.py:332`) | — | `("nope", "x")` | `Missing("nope")` |
| an id is matched exactly, no prefix | C1 | `(C1.id[:8], "x")` | `Missing(C1.id[:8])` |
| a card of another project (`brd:test_cli.py:938`, `test_project_scope.py:217`) | `(AWAY.id, F1)` | `(F1, "x")` | `Foreign(F1.id, AWAY)` |
| a foreign card is refused before its status | `(AWAY.id, F1)` | `(F1, status="blocked")` | `Foreign(F1.id, AWAY)` |
| a foreign card is refused even when only clearing its parent (`brd:test_project_scope.py:226`) | `(AWAY.id, F1)` | `(F1, clear=True)` | `Foreign(F1.id, AWAY)` |
| `blocked` is refused (`brd:test_cli.py:521`, `test_core.py:289`) | C1 | `(C1, status="blocked")` | `Derived()` |
| `blocked` is refused before a bad parent | C1 | `(C1, status="blocked", parent="nope")` | `Derived()` |
| an unknown status (`brd:test_core.py:681`) | C1 | `(C1, status="cancelled")` | `Invalid("cancelled")` |
| an empty status is unknown | C1 | `(C1, status="")` | `Invalid("")` |
| an unknown status is refused before a cycle | P1; K1 (parent P1) | `(P1, status="bogus", parent=K1.id)` | `Invalid("bogus")` |
| an unknown parent (`brd:test_core.py:407`) | C1 | `(C1, parent="nope")` | `Missing("nope")` |
| an empty parent id is looked up | C1 | `(C1, parent="")` | `Missing("")` |
| a parent of another project (`brd:test_cli.py:943`, `test_project_scope.py:229`) | C1; `(AWAY.id, F1)` | `(C1, "x", parent=F1.id)` | `Foreign(F1.id, AWAY)` |
| a card as its own parent | C1 | `(C1, parent=C1.id)` | `Cyclic(C1.id, C1.id)` |
| under its own child (`brd:test_cli.py:626`, `test_core.py:295`) | P1; K1 (parent P1) | `(P1, parent=K1.id)` | `Cyclic(P1.id, K1.id)` |
| under its grandchild | P1; K1 (parent P1); K2 (parent K1) | `(P1, parent=K2.id)` | `Cyclic(P1.id, K2.id)` |
| under a card hanging off a stored cycle fails closed | C1; K1 (parent K2), K2 (parent K1) | `(C1, parent=K1.id)` | `Cyclic(C1.id, K1.id)` |

Beside the table, in a second table over the refusing rows above (`Missing`, `Foreign`, `Derived`, `Invalid`,
`Cyclic`; `brd:test_project_scope.py:217-233` and `test_cli.py:943-947`; its columns are not named
`given, when, then`, e.g. `cards, when`): after the refused `update`, `show` of every
given card answers it exactly as given (nothing written, `updated_at` still `OLD`). And one check on a fresh
controller: after `Updated`, `show` answers the same card (the write was stored), `created_at` unchanged.

**unit (adapter) — `tests/modules/board/adapters/test_db_card_repo.py`.** Reason: the new SQL on a real SQLite file
in `tmp_path` (design l. 164), with the fixtures already there.
- `in_project`: two cards inserted out of `created_at` order come back oldest first (`brd:test_db.py:647`); no filter
  → all (`:595`); `status` filter (`:602`); `parent_id` filter (`:609`); both filters; another project's cards are
  left out and a foreign parent id answers `()` (`brd:test_project_scope.py:425-433`); an empty project → `()`.
- `parents`: the project's cards with their parent ids (NULL → `None`), none of another project's.
- `update` writes only the given columns: `title` and `updated_at` changed, `description`, `status`, `parent_id`,
  `created_at` kept (`brd:test_db.py:586`); `parent_id: None` clears it; `description: ""` stores `""`.
- after `update`, a plain `sqlite3` connection sees the new value (`brd:test_db.py:737`).
- the trigger still guards: `update(home_card, {"parent_id": away_card})` raises `sqlite3.IntegrityError` matching
  `same project`, and the row is unchanged (`brd:test_db.py:856`, its `UPDATE` half, deferred by 02.3.1 l. 404).
- the `CHECK` still guards: `update(card, {"status": "blocked"})` raises `sqlite3.IntegrityError`; row unchanged.
- a key outside the column list (e.g. `"id"`) raises `ValueError` and writes nothing.
- a failed `update` leaves no lock behind: a following `add` succeeds.

**rendering — `tests/cli/commands/test_board.py`.** Reason: what each `Result` shows, `Mock(spec=BoardController)`
from `tests/cli/conftest.py`; output only, never an exit code; own constants in the file (02.3.1 l. 321-325).
- `list` with `Listed((CardDetail(C, ("k1",), AWAY), CardDetail(C2, (), AWAY)))` → one line, `data` a list of two
  14-key details in order, the first with `children` `["k1"]`, neither with `project`.
- `list` with `Listed(())` → `{"ok": true, "data": []}`.
- `list` and `update`, `Outside("/r/x")` → the `ProjectNotFoundError` envelope.
- `update` with `Updated(CardDetail(C, (), AWAY))` → the 14-key detail, no `project`.
- `update`: `Missing("nope")` → `CardNotFoundError`, `no card with id nope`; `Foreign("f1", AWAY)` → 02.3.1's foreign
  message; `Derived()` → `InvalidStatusError`, `status cannot be set to 'blocked' directly; it is derived`;
  `Invalid("cancelled")` → `InvalidStatusError`, `invalid card status 'cancelled'; use one of todo, in_progress, done,
  merged, canceled, archived`; `Invalid("")` → message starts `invalid card status ''; `; `Cyclic("a", "b")` →
  `CycleError`, `setting a's parent to b would create a cycle`.
- the sent command: `list` → `ListCards(Path.cwd().resolve(), None, None)`; `list --status done --parent P` →
  `(…, "done", "P")`; `list --parent ""` → `(…, None, "")`; `update X` → `UpdateCard(…, "X", None, None, None, None,
  False)`; `update X --title T --description D --status done --parent P --clear-parent` → all given, `True`;
  `--title "" --description ""` → `""`, `""`.
- `update` without `ID`: the controller is not called, exit is Typer's (not asserted here), output mentions `CARD_ID`.
- `list --help` shows its option help texts and `List cards, optionally filtered.`; `update --help` shows the argument
  and option help texts (the status one in full) and `Edit a card's fields.` (02.2.3's whitespace normalisation,
  `_plain`).

**acceptance — `tests/acceptance/test_cards.py`.** Reason: the commands end to end through the real wiring on a
temporary store (design l. 89, 165-167); each test asserts the exit code and the parsed envelope (or exact text).
- `list` after two `add`s exits 0 with both, oldest first, 14 keys each, no `project` (`brd:test_cli.py:460,1206`);
  with a parent and a child, `list` has both and `list --parent <parent>` only the child (`:470`, `:480`).
- `list --status todo` has both; `list --status done` is `[]` (`:490`); after `update <a> --status done`,
  `list --status done` is `[a]`.
- `list --status blocked`, `list --status bogus`, `list --parent nope`, `list --parent ""` exit 0 with `[]`.
- `update <id> --title New` exits 0, `title` `New`, `updated_at` ≥ `created_at`, `created_at` unchanged (`:510`).
- `update <id> --status blocked` exits 1, `InvalidStatusError`, the blocked message (`:521`); `--status cancelled`
  exits 1 with the `'cancelled'` message; neither changed the row.
- reparent, clear, both (`:607-623`): `--parent <p>` sets it, `--clear-parent` clears it, both together clear it;
  `show <p>` lists the child after the reparent and `[]` after the clear.
- `update <p> --parent <child>` exits 1, `CycleError`, `setting <p>'s parent to <child> would create a cycle`
  (`:626`); `update <id> --parent <id>` likewise.
- `update nope --title x` exits 1, `CardNotFoundError`, `no card with id nope`; `update <id> --parent nope` likewise
  for the parent.
- two projects `home` and `away` with a card in each; from `home`: `update <away card> --title x` and
  `update <home card> --parent <away card>` exit 1, `CardNotFoundError`, message contains
  `belongs to project away (<away id>)`, and `show` of both cards answers them unchanged (`brd:test_cli.py:938-947`);
  `list`, `list --status todo` answer only the home card and `list --parent <away card>` `[]` (`:1183-1187`).
- leak guard (`brd:test_cli_leak_guard.py:136-138,178`): from `home`'s root and from `home/sub/deeper`, `list`,
  `list --status todo`, `list --parent <home parent>` exit 0, contain a home card id and
  neither `away`'s card ids nor `away`'s marker title; `list --parent <away card>` exits 0 with `[]`.
- `list` and `update <any> --title X` outside every project exit 1, `ProjectNotFoundError`, at-or-above message with
  the resolved cwd (`brd:test_cli.py:395-413`).
- `update` without `ID` exits 2.

### Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all clean with this change alone.

## Error paths

| Condition | Required behaviour |
|---|---|
| `list`/`update` outside every registered root | `ProjectNotFoundError`, at-or-above message with the resolved cwd, exit 1, nothing written (checked first) |
| `list --status S` matching nothing (incl. `blocked`, unknown, `""`) | ok, `[]`, exit 0 |
| `list --parent ID` unknown, `""`, a prefix, or another project's card | ok, `[]`, exit 0 |
| `update ID`, no card with that id (incl. prefix, `""`, issue/document id) | `CardNotFoundError`, `no card with id {ID}`, exit 1, nothing written |
| `update ID`, a card of another project | `CardNotFoundError`, foreign message with the owner, exit 1, nothing written (before every other check) |
| `update --status blocked` | `InvalidStatusError`, `status cannot be set to 'blocked' directly; it is derived`, exit 1 |
| `update --status S`, `S` not one of the six | `InvalidStatusError`, `invalid card status {S!r}; use one of …`, exit 1 |
| `update --parent P`, unknown or foreign `P` (without `--clear-parent`) | `CardNotFoundError`, the matching message with `P`, exit 1 |
| `update --parent P` closing a loop (incl. `P == ID`), or reaching a stored cycle | `CycleError`, `setting {ID}'s parent to {P} would create a cycle`, exit 1 |
| `update --parent P --clear-parent` | the parent is cleared; `P` is not looked up |
| `update ID` with no field | ok, the detail unchanged, nothing written |
| `update` without `ID`, an unknown option (`--pretty` and `--human` included) | Typer usage error, exit 2, not an envelope |
| A write fails in the store (trigger, `CHECK`, lock) | rolled back; the exception propagates uncaught (02.3.1 l. 378) |

## Decisions recorded

- **A walk up the parents that meets a card twice answers `CycleError`.** `brd`'s walk has no visited set and would
  loop forever on a cycle already stored (`brd:core.py:119-126`); the design says cycles fail closed
  (design l. 131). Refusing is the closed answer, and only a corrupted store can reach it.
- **`list --status`/`--parent` are not validated**, as `brd`: no `InvalidStatusError` from `list`, no foreign
  refusal for `--parent` (`brd:test_cli_leak_guard.py:178` expects ok `[]`).
- **`--clear-parent` wins without looking at `--parent`**, so a foreign or unknown `--parent` given with it passes.
  Ported as is.
- **`update` with no field answers ok and writes nothing**, as `brd`; with any field given, `updated_at` moves even
  when the value is unchanged.
- **`status` is the stored status** in `list` and `update`, for 02.3.1's reason (l. 387-389);
  so `list --status todo` and the shown status agree until blockers land.
- **The check and the write are not one transaction**, as `brd` (checks read, then one `UPDATE`). Two concurrent
  re-parentings could in theory pass both cycle checks; the read-side fail-closed rule covers the result.
- **Links in a new description are not reindexed** (`brd:core.py:269-270`): references are story 5.

## Not ported, with the reason

- `brd:test_db.py:616` (`list_cards(parent_id=None)`, parent IS NULL) and the `parent_id=None` rows of
  `brd:test_project_scope.py:425-429`: no command line can ask for it (`--parent` is a string or absent); `tree`
  roots are a later subtask.
- Derived status in listings (`brd:test_cli.py:1094,1149-1166`), `brd:test_core.py:674`'s `resolve_status`
  assertion: blockers and the derivation are a later subtask of this story.
- `brd:test_core.py:653` (removing a link drops its reference on update): references are story 5.
- `brd:test_pretty.py:46` (the `list` line), `brd:test_output.py:46-60` and the `--pretty` mode of the leak-guard
  rows: card 02.3.7.
- The leak-guard rows for `next`, `tree`, issues, documents, tags, comments, `show`, `export`
  (`brd:test_cli_leak_guard.py:125-150`): those commands are later subtasks or stories.
- `brd:test_cli.py:395-413`'s rows for `block`, `unblock`, `tree`, `next`: those commands do not exist yet.

## Out of scope

- Blockers (`block`, `unblock`, `--blocked-by`), derived status, `delete`, `tree`, `next` (sibling subtasks of
  story 3); comments, references and link reindexing (stories 4-5).
- `--pretty`/`--human` on any card command, `list` and `update` included (card 02.3.7).
- Any change to `init`, `projects`, `forget`, `purge`, `profile`, `terminal.py`, `settings.py`, `bootstrap/`,
  migrations, the schema, the profile, `tests/architecture/test_rules.py`, CI; `uv tool install`, `~/.local`, the
  `brd` repository.

## Flagged for the maintainer

- `update --clear-parent --parent <foreign>` succeeds (ported).
- The cycle walk refuses on a stored cycle where `brd` would hang (Decisions).

## For the planner

Two tasks, each green alone: (1) `list` — `CardRepo.in_project`, the fake's, the adapter's, `ListCards`/`Listed`/
`ListCardsResult`, service, controller, command, the list table, adapter, rendering and acceptance
tests; (2) `update` — the domain errors and `StoredStatus`, `parent_cycle.py`, `parents`/`update` on port, fake and
adapter, `UpdateCard` and its results, service, controller, command, its tables and tests. The acceptance test
"after `update --status done`, `list --status done`" belongs to task 2. Lines up to 140;
no `#` comments; `xarch where` before each new file (`application/logic/` test goes under
`tests/modules/board/application/logic/`, which needs an `__init__.py`).

# 02.3.2 board: `list` and `update` cards — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Two more top-level board commands on the `board` module of 02.3.1: `unlit list [--status S] [--parent ID]` (the current project's cards, oldest first, filters never validated) and `unlit update ID [--title T] [--description D] [--status S] [--parent ID] [--clear-parent]` (checks in `brd`'s order, then one `UPDATE` of the given columns), answering exactly as `brd` does.

**Architecture:** `CardRepo` gains `in_project` (Task 1), `parents` and `update` (Task 2), filled by `DbCardRepo` and `FakeCardRepo`. `CardService.list_cards` and `CardService.update` sit beside `add`/`show`; `update`'s rules live in a domain value `StoredStatus` (`domain/status.py`) and a pure rule `closes_a_cycle` (`application/logic/parent_cycle.py`). `BoardController` maps the domain errors to the new `Result` variants, and `unlit/cli/commands/board.py` renders them with the existing `render`/`refuse`, `pretty=False`.

**Tech Stack:** Python 3.13, stdlib `sqlite3`, typer, pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/02-3-2-board-list-and-6aa2c0cb.md` (prepended above this plan, verbatim). Read it before each task; the plan argues from it.

## Global Constraints

- Gates, each clean after every task alone: `timeout 300 uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No new runtime dependency; stdlib `sqlite3` in `adapters/` and `platform/` only; no schema or migration change.
- No `#` comments in `unlit/` or `tests/`; docstrings state a contract only; lines up to 140 characters; `typer.echo`, never `print`.
- The working directory is read in `cli/` only, as `Path.cwd().resolve()`, and passed in; the clock only through `Clock`.
- `error.type` strings (`ProjectNotFoundError`, `CardNotFoundError`, `InvalidStatusError`, `CycleError`) are literals in `unlit/cli/commands/board.py`; `list` and `update` render with `pretty=False` and take no `--pretty`/`--human` (card 02.3.7 owns them).
- Messages, exactly (no final period):
  - ``f"no registered project at or above {start}; run `unlit init` there"``
  - `f"no card with id {ID}"`
  - `f"no card with id {ID} in this project; it belongs to project {owner.name} ({owner.id})"`
  - `status cannot be set to 'blocked' directly; it is derived`
  - `f"invalid card status {S!r}; use one of todo, in_progress, done, merged, canceled, archived"`
  - `f"setting {ID}'s parent to {P} would create a cycle"`
- Help texts, exactly: `list` — `List cards, optionally filtered.`; its `--status` — `Filter by stored status.`; its `--parent` — `Only cards whose parent is this card id.`; `update` — `Edit a card's fields.`; its argument — `Id of the card to update.`; `--title` — `New title.`; `--description` — `New description.`; `--status` — `New stored status: todo, in_progress, done, merged, canceled or archived (cannot be 'blocked').`; `--parent` — `New parent card id.`; `--clear-parent` — `Detach the card from its parent.`
- Stored statuses, in this order: `todo, in_progress, done, merged, canceled, archived`; `blocked` is derived, never stored.
- A `list`/`update` item is the 14-key card detail of 02.3.1 (`_detail`), no `project` key.
- `add` and `show` keep their behaviour; the only change to their code is the rename of `CardService._check_parent` to `_check_in_project` (Task 2).
- No change to `cli/terminal.py`, `bootstrap/`, `cli/dependencies.py`, `tests/cli/conftest.py`, migrations, the schema, the profile, `tests/architecture/test_rules.py`, CI.
- Do not push, do not run `uv tool install`, do not touch `~/.local`. Never `pkill`/`killall`; stop a stuck test with `timeout`.
- Every new path below was checked with `uv run xarch where <path>`; run it again before you create the file.

## Review Focus

Inputs a person will meet that the spec implies but its test list does not pin; each has a test in the owning task:

1. `list` inside a project nested in another lists only the inner project's cards, never the outer one's — Task 1, acceptance `test_list_in_a_nested_project_leaves_out_the_outer_projects_cards`.
2. A filter value that looks like SQL (`todo' OR '1'='1`) is bound as a parameter and matches nothing — Task 1, adapter row `a filter value is bound, never read as SQL` of `test_in_project`.
3. After a card is moved to a new parent, its old parent no longer names it: `show <old>` has `children` `[]` and `list --parent <old>` is `[]` — Task 2, acceptance `test_a_reparented_card_leaves_its_old_parent`.
4. Editing an older card does not move it in `list` (the order is by `created_at`, not `updated_at`) — Task 2, acceptance `test_an_updated_card_keeps_its_place_in_the_list`.
5. Inside a nested project, `update` of a card of the outer project is refused as foreign and names the outer project — Task 2, acceptance `test_update_in_a_nested_project_refuses_a_card_of_the_outer_one`.

## File map

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/board/application/ports/card_repo.py` | 1, 2 | `in_project` (1); `parents`, `update` (2) |
| `unlit/modules/board/adapters/db_card_repo.py` | 1, 2 | the SQL of the three new methods |
| `tests/fakes/fake_card_repo.py` | 1, 2 | the fake's three new methods |
| `unlit/modules/board/contract/{commands,results,__init__}.py` | 1, 2 | `ListCards`, `Listed`, `ListCardsResult` (1); `UpdateCard`, `Updated`, `Derived`, `Invalid`, `Cyclic`, `UpdateCardResult` (2) |
| `unlit/modules/board/application/services/card_service.py` | 1, 2 | `list_cards` (1); `update`, `_check_in_project` (2) |
| `unlit/modules/board/application/controller.py` | 1, 2 | `list_cards` (1); `update` (2) |
| `unlit/cli/commands/board.py` | 1, 2 | `list_cards` and `register` (1); `update` (2) |
| `unlit/modules/board/domain/errors.py` | 2 | `StatusIsDerived`, `UnknownStatus`, `ParentCycle` |
| `unlit/modules/board/domain/status.py` (new) | 2 | `STORED_STATUSES`, `StoredStatus` |
| `unlit/modules/board/application/logic/parent_cycle.py` (new) | 2 | `closes_a_cycle` |
| `tests/modules/board/builders.py` | 1 | `C2_ID`, `LATER` |
| `tests/modules/board/application/test_list_cards.py` (new) | 1 | `ListCardsResult` table |
| `tests/modules/board/application/test_update_card.py` (new) | 2 | `UpdateCardResult` table, nothing-written table, stored check |
| `tests/modules/board/domain/test_status.py` (new) | 2 | `StoredStatus` |
| `tests/modules/board/application/logic/__init__.py` (new, empty), `test_parent_cycle.py` (new) | 2 | `closes_a_cycle` table |
| `tests/modules/board/adapters/test_db_card_repo.py` | 1, 2 | the new SQL on a real SQLite file |
| `tests/cli/commands/test_board.py` | 1, 2 | rendering |
| `tests/acceptance/test_cards.py` | 1, 2 | end to end |

Decisions the spec left to the planner, and where the plan differs from it:

- Two tasks, as the spec's "For the planner" asks. Every code block below was run in two scratch worktrees at `32d06d7`: after Task 1 alone the gates were clean (508 tests), after Task 2 clean (609 tests).
- **The argument is declared with `metavar="CARD_ID"`.** The spec wants Typer to show `CARD_ID`, as `brd` does. `brd`'s Typer (0.27.2) derives that from the parameter name; the installed one (0.29.3) would print `card_id`, so the metavar is set explicitly (as `projects.py` does for `OLD-ROOT-OR-ID`). The parameter is still named `card_id`; the tests assert `Missing argument 'CARD_ID'.` and `CARD_ID` in `--help`.
- `CardService._check_parent` becomes `_check_in_project(project, card_id)` (the spec's "rename the helper to fit both uses"); `add` calls it under the new name.
- `CardService.update` builds `changes` in check order (status, then parent, then title and description); the adapter writes the columns in its fixed order `title, description, status, parent_id, updated_at`, so the dict's order does not matter. After the write it reads the card back with `repo.get`; a `None` there (only a card deleted between check and read) raises `CardNotFound`, which narrows `Card | None` for `CardDetail`.
- `DbCardRepo.in_project` selects the seven columns qualified with `cards.` (a module constant `_QUALIFIED` built from `_COLUMNS`), so the join with `entities` is never ambiguous.
- `DbCardRepo.update` refuses a key outside `_WRITABLE` with `ValueError` before it opens a connection, and wraps its single `UPDATE` in `try`/`commit`/`rollback`, as `add` does; it needs no `BEGIN IMMEDIATE` (one statement is atomic). It is only called with at least one key: the service never sends an empty `changes`.
- `FakeCardRepo.update` is `dataclasses.replace` of the stored card; `in_project` sorts with Python's stable `sorted` by `created_at`, so ties keep insertion order.
- The `scenario-coverage` rule reads the `then` column only when every row is a literal `Result` call (`Listed(...)`, `Updated(...)`) and the rows are a literal list: the tables below therefore build details with small helpers *inside* the `Result` call (`Listed((_d(C1), _d(C2)))`, `Updated(_stamped(C1, title="New"))`) and write the six status rows out, never with a comprehension.
- The nothing-written table (`test_a_refused_update_writes_nothing`, columns `cards, when`) compares every given card's `show` before and after the refused `update`, which is the spec's "answers it exactly as given, `updated_at` still `OLD`" without a branch.
- The at-or-above and foreign messages appear in four and three commands; `xarch check --strict` reports no `no-duplicates` finding for them, so they stay inline literals, as in `add`/`show`.
- Ruff's import sorter is case-sensitive (`ListCardsResult` before `Listed`, `UpdateCardResult` before `Updated`); the import lines below are already in ruff's order. If ruff still reports `I001`, run `uv run ruff check --fix` (import order only).

---

## Task 1: `unlit list`

**Files:**
- Modify: `unlit/modules/board/application/ports/card_repo.py` (whole file shown)
- Modify: `unlit/modules/board/adapters/db_card_repo.py` (whole file shown)
- Modify: `tests/fakes/fake_card_repo.py` (whole file shown)
- Modify: `unlit/modules/board/contract/commands.py`, `results.py`, `__init__.py` (whole files shown)
- Modify: `unlit/modules/board/application/services/card_service.py` (whole file shown)
- Modify: `unlit/modules/board/application/controller.py` (whole file shown)
- Modify: `unlit/cli/commands/board.py` (whole file shown)
- Modify: `tests/modules/board/builders.py` (whole file shown)
- Create: `tests/modules/board/application/test_list_cards.py`
- Test: `tests/modules/board/adapters/test_db_card_repo.py`, `tests/cli/commands/test_board.py`, `tests/acceptance/test_cards.py` (edits shown)

**Interfaces:**
- Consumes (from 02.3.1, unchanged): `Card(id, title, description, status, parent_id, created_at, updated_at)`, `Owner(id, name)`, `CardDetail(card, children, owner)` in `unlit/modules/board/domain/published.py`; `CardRepo.children(card_id) -> tuple[str, ...]`; `CardService._project(cwd) -> Owner` (raises `NoCurrentProject`); `Outside(start)`; `_detail(card, children) -> dict[str, object]` in `unlit/cli/commands/board.py`; `controller(owners=(HOME, AWAY), cards=(), current=HOME, now=NOW, ids=(AN_ID,))` in `tests/modules/board/application/helpers.py`; `a_card(id=C1_ID, title="t", description=None, status="todo", parent_id=None, created_at=OLD)` in `tests/modules/board/builders.py`.
- Produces: `CardRepo.in_project(project_id: str, status: str | None, parent_id: str | None) -> tuple[Card, ...]`; `CardService.list_cards(cwd: Path, status: str | None, parent_id: str | None) -> tuple[CardDetail, ...]`; `ListCards(cwd: Path, status: str | None, parent_id: str | None)`; `Listed(details: tuple[CardDetail, ...])`; `ListCardsResult = Listed | Outside`; `BoardController.list_cards(cmd: ListCards) -> ListCardsResult`; CLI function `list_cards`, registered as `list`; builders `C2_ID = "c2c2c2c2-c2c2-4c2c-8c2c-c2c2c2c2c2c2"`, `LATER = "2026-02-03T04:05:06.000007+00:00"`; adapter-test constants `PARENT`, `LATE_CHILD`, `EARLY_CHILD`, `LONE_DONE`, `FAR` (Task 2's adapter tests reuse them); rendering-test constant `C2`; acceptance helper `_project(client, folder, monkeypatch) -> dict` (Task 2 reuses it).

- [ ] **Step 1: Write the failing adapter test**

In `tests/modules/board/adapters/test_db_card_repo.py`, add `from dataclasses import replace` as the second import, so the file starts:

```python
import sqlite3
from dataclasses import replace
from pathlib import Path
```

and append at the end of the file:

```python
PARENT = _card("a1a1a1a1-a1a1-4a1a-8a1a-a1a1a1a1a1a1", None, "2026-11-28T20:10:10+00:00")
LATE_CHILD = _card("a3a3a3a3-a3a3-4a3a-8a3a-a3a3a3a3a3a3", PARENT.id, "2026-11-28T20:10:13+00:00")
EARLY_CHILD = replace(_card("a2a2a2a2-a2a2-4a2a-8a2a-a2a2a2a2a2a2", PARENT.id, "2026-11-28T20:10:12+00:00"), status="done")
LONE_DONE = replace(_card("a4a4a4a4-a4a4-4a4a-8a4a-a4a4a4a4a4a4", None, "2026-11-28T20:10:11+00:00"), status="done")
FAR = _card("b1b1b1b1-b1b1-4b1b-8b1b-b1b1b1b1b1b1", None, "2026-11-28T20:10:09+00:00")


@pytest.mark.parametrize("status, parent_id, then", [
    pytest.param(None, None, (PARENT, LONE_DONE, EARLY_CHILD, LATE_CHILD),
                 id="no filter: every card of the project, oldest first (brd test_db.py:595, :647)"),
    pytest.param("done", None, (LONE_DONE, EARLY_CHILD), id="by stored status (brd test_db.py:602)"),
    pytest.param(None, PARENT.id, (EARLY_CHILD, LATE_CHILD), id="by parent (brd test_db.py:609)"),
    pytest.param("done", PARENT.id, (EARLY_CHILD,), id="both filters"),
    pytest.param(None, FAR.id, (), id="a parent of another project answers nothing (brd test_project_scope.py:432)"),
    pytest.param("blocked", None, (), id="a status no card can have"),
    pytest.param(None, "", (), id="an empty parent id"),
    pytest.param("todo' OR '1'='1", None, (), id="a filter value is bound, never read as SQL"),
])
def test_in_project(repo: DbCardRepo, status, parent_id, then):
    repo.add(AWAY.id, FAR)
    for card in (PARENT, LATE_CHILD, LONE_DONE, EARLY_CHILD):
        repo.add(HOME.id, card)
    assert repo.in_project(HOME.id, status, parent_id) == then


def test_a_project_with_no_cards_lists_none(repo: DbCardRepo):
    repo.add(AWAY.id, FAR)
    assert repo.in_project(HOME.id, None, None) == ()
```

- [ ] **Step 2: Run it to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/board/adapters/test_db_card_repo.py`
Expected: the 9 new tests FAIL with `AttributeError: 'DbCardRepo' object has no attribute 'in_project'`; the 14 old ones pass.

- [ ] **Step 3: Add `in_project` to the port and the adapter**

`unlit/modules/board/application/ports/card_repo.py`, whole file:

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

    def children(self, card_id: str) -> tuple[str, ...]:
        """The ids of the cards whose parent is `card_id`, oldest `created_at` first; `()` when there are none. Reads
        only."""
        ...

    def in_project(self, project_id: str, status: str | None, parent_id: str | None) -> tuple[Card, ...]:
        """The cards of the project whose id is `project_id`, oldest `created_at` first; a `status` or a `parent_id`
        that is not `None` keeps only the cards whose stored value equals it exactly. Reads only."""
        ...
```

`unlit/modules/board/adapters/db_card_repo.py`, whole file:

```python
from unlit.modules.board.domain.published import Card, Owner
from unlit.platform.sql.client import SqliteClient

_COLUMNS = "id, title, description, status, parent_id, created_at, updated_at"
_QUALIFIED = ", ".join(f"cards.{column}" for column in _COLUMNS.split(", "))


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

    def in_project(self, project_id: str, status: str | None, parent_id: str | None) -> tuple[Card, ...]:
        sql = f"SELECT {_QUALIFIED} FROM cards JOIN entities ON entities.id = cards.id WHERE entities.project_id = ?"
        parameters = [project_id]
        if status is not None:
            sql += " AND cards.status = ?"
            parameters.append(status)
        if parent_id is not None:
            sql += " AND cards.parent_id = ?"
            parameters.append(parent_id)
        with self._client.connect() as connection:
            rows = connection.execute(f"{sql} ORDER BY cards.created_at", parameters).fetchall()
        return tuple(_card(row) for row in rows)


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

- [ ] **Step 4: Run it to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/board/adapters/test_db_card_repo.py`
Expected: `23 passed`.

- [ ] **Step 5: Write the failing use case table**

Run `uv run xarch where tests/modules/board/application/test_list_cards.py` (integration tier, mirrors `application/controller.py`, may import `tests/fakes/`).

`tests/modules/board/builders.py`, whole file (adds `C2_ID` and `LATER`):

```python
from datetime import UTC, datetime
from uuid import UUID

from unlit.modules.board.domain.published import Card, Owner

NOW = datetime(2026, 11, 28, 20, 10, 15, 123456, tzinfo=UTC)
AN_ID = UUID("7c9e6679-7425-40de-944b-e07fc1f90ae7")
OLD = "2026-01-02T03:04:05.000006+00:00"
LATER = "2026-02-03T04:05:06.000007+00:00"
HOME = Owner(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", name="home")
AWAY = Owner(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away")
C1_ID = "c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1"
C2_ID = "c2c2c2c2-c2c2-4c2c-8c2c-c2c2c2c2c2c2"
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

Create `tests/modules/board/application/test_list_cards.py`:

```python
"""Use case: list the cards of the current project, optionally filtered."""
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import AWAY, C1_ID, C2_ID, F1_ID, HOME, K1_ID, K2_ID, LATER, P1_ID, UNKNOWN, a_card
from unlit.modules.board.contract import Card, CardDetail, ListCards, Listed, Outside

HERE = Path("/r/home")
C1 = a_card(id=C1_ID, title="Earlier")
C2 = a_card(id=C2_ID, title="Later", created_at=LATER)
C1_DONE = a_card(id=C1_ID, title="Earlier", status="done")
C2_DONE = a_card(id=C2_ID, title="Later", status="done", created_at=LATER)
P1 = a_card(id=P1_ID, title="Parent")
K1 = a_card(id=K1_ID, title="Older child", parent_id=P1_ID, created_at="2026-03-01T00:00:00+00:00")
K2 = a_card(id=K2_ID, title="Newer child", parent_id=P1_ID, created_at="2026-04-01T00:00:00+00:00")
K2_DONE = a_card(id=K2_ID, title="Newer child", status="done", parent_id=P1_ID, created_at="2026-04-01T00:00:00+00:00")
F1 = a_card(id=F1_ID, title="Far")


def _home(*cards: Card) -> tuple[tuple[str, Card], ...]:
    return tuple((HOME.id, card) for card in cards)


def _d(card: Card, children: tuple[str, ...] = ()) -> CardDetail:
    return CardDetail(card, children, HOME)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"cards": _home(C2, C1)}, ListCards(HERE, None, None), Listed((_d(C1), _d(C2))),
                 id="all of this project's cards oldest first (brd test_cli.py:460, test_db.py:647)"),
    pytest.param({"cards": _home(P1, K1)}, ListCards(HERE, None, None), Listed((_d(P1, (K1_ID,)), _d(K1))),
                 id="children are listed with no parent filter and each names its children (brd test_cli.py:470)"),
    pytest.param({"cards": _home(P1, K2, K1, C1)}, ListCards(HERE, None, P1_ID), Listed((_d(K1), _d(K2))),
                 id="filtered by parent (brd test_cli.py:480, test_db.py:609)"),
    pytest.param({"cards": _home(C1, C2_DONE)}, ListCards(HERE, "done", None), Listed((_d(C2_DONE),)),
                 id="filtered by stored status (brd test_cli.py:490, test_db.py:602)"),
    pytest.param({"cards": _home(P1, K1, K2_DONE, C1_DONE)}, ListCards(HERE, "done", P1_ID), Listed((_d(K2_DONE),)),
                 id="both filters apply"),
    pytest.param({"cards": _home(C1)}, ListCards(HERE, "done", None), Listed(()), id="a status nothing has (brd test_cli.py:505)"),
    pytest.param({"cards": _home(C1)}, ListCards(HERE, "blocked", None), Listed(()), id="blocked is never stored"),
    pytest.param({"cards": _home(C1)}, ListCards(HERE, "bogus", None), Listed(()), id="an unknown status is not refused"),
    pytest.param({"cards": _home(C1)}, ListCards(HERE, None, UNKNOWN), Listed(()), id="an unknown parent is not refused"),
    pytest.param({"cards": _home(C1)}, ListCards(HERE, None, ""), Listed(()), id="an empty parent id matches no card"),
    pytest.param({"cards": ((AWAY.id, F1), *_home(C1))}, ListCards(HERE, None, F1_ID), Listed(()),
                 id="a parent of another project answers nothing (brd test_project_scope.py:432)"),
    pytest.param({"cards": (*_home(C1), (AWAY.id, F1))}, ListCards(HERE, None, None), Listed((_d(C1),)),
                 id="another project's cards are left out (brd test_project_scope.py:425, test_cli.py:1183)"),
    pytest.param({}, ListCards(HERE, None, None), Listed(()), id="an empty board"),
    pytest.param({"cards": _home(C1), "current": None}, ListCards(Path("/elsewhere"), None, None), Outside("/elsewhere"),
                 id="outside every project (brd test_cli.py:395)"),
])
def test_list_cards(given, when, then):
    assert controller(**given).list_cards(when) == then
```

- [ ] **Step 6: Run it to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/board/application/test_list_cards.py`
Expected: collection ERROR, `ImportError: cannot import name 'ListCards' from 'unlit.modules.board.contract'`.

- [ ] **Step 7: Add the fake's `in_project`, the contract, the service step and the controller method**

`tests/fakes/fake_card_repo.py`, whole file:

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

    def children(self, card_id: str) -> tuple[str, ...]:
        stored = sorted((card for _, card in self._cards.values()), key=lambda card: card.created_at)
        return tuple(card.id for card in stored if card.parent_id == card_id)

    def in_project(self, project_id: str, status: str | None, parent_id: str | None) -> tuple[Card, ...]:
        mine = sorted((card for owner_id, card in self._cards.values() if owner_id == project_id), key=lambda card: card.created_at)
        return tuple(card for card in mine
                     if (status is None or card.status == status) and (parent_id is None or card.parent_id == parent_id))
```

`unlit/modules/board/contract/commands.py`, whole file:

```python
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AddCard:
    cwd: Path
    title: str
    description: str | None
    parent_id: str | None


@dataclass(frozen=True)
class ShowCard:
    cwd: Path
    card_id: str


@dataclass(frozen=True)
class ListCards:
    cwd: Path
    status: str | None
    parent_id: str | None
```

`unlit/modules/board/contract/results.py`, whole file:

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
class Listed:
    details: tuple[CardDetail, ...]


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
ListCardsResult = Listed | Outside
```

`unlit/modules/board/contract/__init__.py`, whole file:

```python
from unlit.modules.board.contract.commands import AddCard, ListCards, ShowCard
from unlit.modules.board.contract.results import (
    AddCardResult,
    Added,
    Foreign,
    ListCardsResult,
    Listed,
    Missing,
    Outside,
    ShowCardResult,
    Shown,
)
from unlit.modules.board.domain.published import Card, CardDetail, Owner

__all__ = [
    "AddCard",
    "ShowCard",
    "ListCards",
    "Added",
    "Shown",
    "Listed",
    "Outside",
    "Missing",
    "Foreign",
    "AddCardResult",
    "ShowCardResult",
    "ListCardsResult",
    "Card",
    "CardDetail",
    "Owner",
]
```

`unlit/modules/board/application/services/card_service.py`, whole file:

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

    def list_cards(self, cwd: Path, status: str | None, parent_id: str | None) -> tuple[CardDetail, ...]:
        project = self._project(cwd)
        cards = self._repo.in_project(project.id, status, parent_id)
        return tuple(CardDetail(card=card, children=self._repo.children(card.id), owner=project) for card in cards)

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

`unlit/modules/board/application/controller.py`, whole file:

```python
from unlit.modules.board.application.services.card_service import CardService
from unlit.modules.board.contract import (
    AddCard,
    AddCardResult,
    Added,
    Foreign,
    ListCards,
    ListCardsResult,
    Listed,
    Missing,
    Outside,
    ShowCard,
    ShowCardResult,
    Shown,
)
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

    def list_cards(self, cmd: ListCards) -> ListCardsResult:
        try:
            details = self._service.list_cards(cmd.cwd, cmd.status, cmd.parent_id)
        except NoCurrentProject as error:
            return Outside(error.start)
        return Listed(details)
```

- [ ] **Step 8: Run it to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/board`
Expected: all pass (`test_list_cards.py`: `14 passed`).

- [ ] **Step 9: Write the failing rendering and acceptance tests**

In `tests/cli/commands/test_board.py`, replace the one-line `from unlit.modules.board.contract import ...` with:

```python
from unlit.modules.board.contract import (
    AddCard,
    Added,
    Card,
    CardDetail,
    Foreign,
    ListCards,
    Listed,
    Missing,
    Outside,
    Owner,
    ShowCard,
    Shown,
)
```

add, right after the `C = Card(...)` constant (before `AWAY = ...`):

```python
C2 = Card(id="c2c2c2c2-c2c2-4c2c-8c2c-c2c2c2c2c2c2", title="Second", description="d", status="done", parent_id="p1",
          created_at="2026-11-28T20:10:16+00:00", updated_at="2026-11-28T20:10:17+00:00")
```

and append at the end of the file:

```python
def test_listed_cards_are_one_line_of_their_details_in_order(client):
    listed = Listed((CardDetail(C, ("k1",), AWAY), CardDetail(C2, (), AWAY)))
    shown = client(board=_board(list_cards=lambda cmd: listed))(["list"]).output
    document = json.loads(shown)
    second = {**DETAIL, "id": C2.id, "title": "Second", "description": "d", "status": "done", "parent_id": "p1",
              "created_at": C2.created_at, "updated_at": C2.updated_at}
    assert (shown.count("\n"), [list(item) for item in document["data"]], document) == (
        1, [KEYS, KEYS], {"ok": True, "data": [{**DETAIL, "children": ["k1"]}, second]})


@pytest.mark.parametrize("result, shown", [
    pytest.param(Listed(()), json.dumps({"ok": True, "data": []}) + "\n", id="an empty list is an empty data list"),
    pytest.param(Outside("/r/x"), _error("ProjectNotFoundError", NOT_ABOVE), id="outside every project is the error envelope"),
])
def test_list(client, result, shown):
    assert client(board=_board(list_cards=lambda cmd: result))(["list"]).output == shown


def _listed(cmd: ListCards) -> Listed:
    card = Card(str(cmd.cwd), repr(cmd.status), None, type(cmd).__name__, repr(cmd.parent_id), "t", "t")
    return Listed((CardDetail(card, (), AWAY),))


@pytest.mark.parametrize("args, status, parent_id", [
    pytest.param(["list"], None, None, id="no filter is sent as none"),
    pytest.param(["list", "--status", "done", "--parent", "P"], "done", "P", id="both filters are sent"),
    pytest.param(["list", "--parent", ""], None, "", id="an empty parent is sent as given"),
])
def test_list_sends_the_resolved_working_directory_and_the_filters(client, tmp_path: Path, monkeypatch, args, status, parent_id):
    monkeypatch.chdir(tmp_path)
    data = json.loads(client(board=_board(list_cards=_listed))(args).output)["data"][0]
    sent = (data["id"], data["title"], data["status"], data["parent_id"])
    assert sent == (str(tmp_path.resolve()), repr(status), "ListCards", repr(parent_id))


def test_list_help_explains_its_options(client):
    shown = _plain(client()(["list", "--help"]).output)
    texts = ("List cards, optionally filtered.", "Filter by stored status.", "Only cards whose parent is this card id.")
    assert ([flag in shown for flag in ("--status", "--parent")], [text in shown for text in texts]) == (
        [True, True], [True, True, True])
```

Append at the end of `tests/acceptance/test_cards.py`:

```python
def _project(client, folder: Path, monkeypatch) -> dict:
    folder.mkdir(parents=True)
    monkeypatch.chdir(folder)
    return _data(client(["init"]))


def test_list_answers_every_card_oldest_first_with_no_project_key(client, home):
    first = _data(client(["add", "--title", "First"]))
    second = _data(client(["add", "--title", "Second"]))
    listed = _data(client(["list"]))
    assert ([item["id"] for item in listed], [list(item) for item in listed]) == ([first["id"], second["id"]], [KEYS, KEYS])
    assert listed == [first, second]


def test_list_shows_children_and_filters_by_parent(client, home):
    parent = _data(client(["add", "--title", "Parent"]))
    child = _data(client(["add", "--title", "Child", "--parent", parent["id"]]))
    listed = _data(client(["list"]))
    assert ([item["id"] for item in listed], listed[0]["children"]) == ([parent["id"], child["id"]], [child["id"]])
    assert [item["id"] for item in _data(client(["list", "--parent", parent["id"]]))] == [child["id"]]


def test_list_filters_by_stored_status(client, home):
    cards = [_data(client(["add", "--title", title]))["id"] for title in ("A", "B")]
    assert ([item["id"] for item in _data(client(["list", "--status", "todo"]))], _data(client(["list", "--status", "done"]))) == (
        cards, [])


@pytest.mark.parametrize("args", [
    pytest.param(["list", "--status", "blocked"], id="blocked is never stored"),
    pytest.param(["list", "--status", "bogus"], id="an unknown status is not refused"),
    pytest.param(["list", "--parent", "nope"], id="an unknown parent is not refused"),
    pytest.param(["list", "--parent", ""], id="an empty parent matches no card"),
])
def test_list_with_a_filter_nothing_matches_answers_an_empty_list(client, home, args):
    _data(client(["add", "--title", "A"]))
    assert _data(client(args)) == []


def test_list_answers_only_the_current_projects_cards(client, tmp_path: Path, monkeypatch, home):
    mine = _data(client(["add", "--title", "Mine"]))
    _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "Far"]))
    monkeypatch.chdir(tmp_path / "home")
    answers = [_data(client(args)) for args in (["list"], ["list", "--status", "todo"], ["list", "--parent", far["id"]])]
    assert answers == [[mine], [mine], []]


@pytest.mark.parametrize("where", [
    pytest.param(".", id="from the project's root (brd test_cli_leak_guard.py:136)"),
    pytest.param("sub/deeper", id="from a subfolder (brd test_cli_leak_guard.py:178)"),
])
def test_list_never_leaks_another_projects_cards(client, tmp_path: Path, monkeypatch, home, where):
    parent = _data(client(["add", "--title", "Home parent"]))
    _data(client(["add", "--title", "Home child", "--parent", parent["id"]]))
    _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "AWAY-MARKER"]))
    far_child = _data(client(["add", "--title", "AWAY-MARKER child", "--parent", far["id"]]))
    folder = tmp_path / "home" / where
    folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(folder)
    outputs = [client(args).stdout for args in (["list"], ["list", "--status", "todo"], ["list", "--parent", parent["id"]])]
    assert [[parent["id"] in out, far["id"] in out, far_child["id"] in out, "AWAY-MARKER" in out]
            for out in outputs] == [[True, False, False, False]] * 3
    assert _data(client(["list", "--parent", far["id"]])) == []


def test_list_in_a_nested_project_leaves_out_the_outer_projects_cards(client, tmp_path: Path, monkeypatch, home):
    _data(client(["add", "--title", "Outer"]))
    _project(client, tmp_path / "home" / "inner", monkeypatch)
    inner = _data(client(["add", "--title", "Inner"]))
    assert _data(client(["list"])) == [inner]


def test_list_outside_every_project_is_refused(client, tmp_path: Path, monkeypatch, home):
    _data(client(["add", "--title", "A"]))
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    monkeypatch.chdir(folder)
    message = f"no registered project at or above {folder.resolve()}; run `unlit init` there"
    assert _error(client(["list"])) == {"type": "ProjectNotFoundError", "message": message}
```

- [ ] **Step 10: Run them to verify they fail**

Run: `timeout 300 uv run pytest -q tests/cli/commands/test_board.py tests/acceptance/test_cards.py`
Expected: the new tests FAIL, since `list` is not a command yet: Typer answers `No such command 'list'.` with exit 2, so the
rendering tests fail on `json.decoder.JSONDecodeError` or a missing help text, and the acceptance tests on
`assert (2, 'Usage: r...', 0) == (0, '', 1)`. The old tests pass.

- [ ] **Step 11: Add the `list` command**

`unlit/cli/commands/board.py`, whole file:

```python
from pathlib import Path

import typer

from unlit.cli.dependencies import board_controller
from unlit.cli.terminal import refuse, render
from unlit.modules.board.contract import AddCard, Added, Card, Foreign, ListCards, Listed, Missing, Outside, ShowCard, Shown

_Title = typer.Option(..., "--title", help="Card title.")
_Description = typer.Option(None, "--description", help="Card description.")
_Parent = typer.Option(None, "--parent", help="Parent card id.")
_EntityId = typer.Argument(..., help="Id of the card, issue, or document to show.")
_StatusFilter = typer.Option(None, "--status", help="Filter by stored status.")
_ParentFilter = typer.Option(None, "--parent", help="Only cards whose parent is this card id.")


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


def list_cards(ctx: typer.Context, status: str | None = _StatusFilter, parent: str | None = _ParentFilter) -> None:
    """List cards, optionally filtered."""
    match board_controller(ctx).list_cards(ListCards(Path.cwd().resolve(), status, parent)):
        case Listed(details):
            render([_detail(detail.card, detail.children) for detail in details], pretty=False)
        case Outside(start):
            refuse("ProjectNotFoundError", f"no registered project at or above {start}; run `unlit init` there", pretty=False)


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
    """Add `add`, `show` and `list` to `cli` as top-level commands."""
    cli.command()(add)
    cli.command()(show)
    cli.command(name="list")(list_cards)
```

- [ ] **Step 12: Run them to verify they pass**

Run: `timeout 300 uv run pytest -q tests/cli/commands/test_board.py tests/acceptance/test_cards.py`
Expected: `50 passed` (22 rendering, 28 acceptance).

- [ ] **Step 13: Run the three gates**

Run: `timeout 300 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: `508 passed`; `All checks passed!`; `OK: no violations` and an `enforcement` section with no finding under it.

- [ ] **Step 14: Commit**

```bash
git add unlit tests
git commit -m "feat: unlit list, the current project's cards oldest first, filtered as brd does"
```

---

## Task 2: `unlit update`

**Files:**
- Modify: `unlit/modules/board/domain/errors.py` (append)
- Create: `unlit/modules/board/domain/status.py`, `tests/modules/board/domain/test_status.py`
- Create: `unlit/modules/board/application/logic/parent_cycle.py`, `tests/modules/board/application/logic/__init__.py` (empty), `tests/modules/board/application/logic/test_parent_cycle.py`
- Modify: `unlit/modules/board/application/ports/card_repo.py`, `unlit/modules/board/adapters/db_card_repo.py`, `tests/fakes/fake_card_repo.py` (whole files shown)
- Modify: `unlit/modules/board/contract/commands.py`, `results.py`, `__init__.py` (whole files shown)
- Modify: `unlit/modules/board/application/services/card_service.py`, `unlit/modules/board/application/controller.py` (whole files shown)
- Modify: `unlit/cli/commands/board.py` (whole file shown)
- Create: `tests/modules/board/application/test_update_card.py`
- Test: `tests/modules/board/adapters/test_db_card_repo.py`, `tests/cli/commands/test_board.py`, `tests/acceptance/test_cards.py` (edits shown)

**Interfaces:**
- Consumes (Task 1): `CardRepo.in_project`, `ListCards`, `Listed`, `ListCardsResult`, `BoardController.list_cards`, CLI `list_cards`; adapter-test constants `PARENT`, `LATE_CHILD`, `LONE_DONE`, `FAR`; rendering-test constants `C`, `AWAY`, `KEYS`, `DETAIL`, `NOT_ABOVE`, `FOREIGN` and helpers `_error`, `_plain`, `_board`; acceptance helpers `_data`, `_error`, `_project` and fixture `home`; builders `C1_ID`, `P1_ID`, `F1_ID`, `K1_ID`, `K2_ID`, `HOME`, `AWAY`, `NOW`, `OLD`, `a_card`; 02.3.1's `CardInOtherProject(card_id, owner)`, `CardNotFound(card_id)`, `Missing(card_id)`, `Foreign(card_id, owner)`.
- Produces: `StatusIsDerived()`, `UnknownStatus(status: str)` (`.status`), `ParentCycle(card_id: str, parent_id: str)` (`.card_id`, `.parent_id`) in `domain/errors.py`; `STORED_STATUSES: tuple[str, ...]`, `StoredStatus(value: str)` in `domain/status.py`; `closes_a_cycle(card_id: str, new_parent_id: str, parents: Mapping[str, str | None]) -> bool`; `CardRepo.parents(project_id: str) -> Mapping[str, str | None]`, `CardRepo.update(card_id: str, changes: Mapping[str, str | None]) -> None`; `CardService.update(cwd, card_id, title, description, status, parent_id, clear_parent) -> CardDetail`; `UpdateCard(cwd: Path, card_id: str, title: str | None, description: str | None, status: str | None, parent_id: str | None, clear_parent: bool)`; `Updated(detail: CardDetail)`, `Derived()`, `Invalid(status: str)`, `Cyclic(card_id: str, parent_id: str)`; `UpdateCardResult = Updated | Outside | Missing | Foreign | Derived | Invalid | Cyclic`; `BoardController.update(cmd: UpdateCard) -> UpdateCardResult`; CLI function `update`.

- [ ] **Step 1: Write the failing domain test**

Run `uv run xarch where unlit/modules/board/domain/status.py` and `uv run xarch where tests/modules/board/domain/test_status.py` (unit tier; no fakes).

Create `tests/modules/board/domain/test_status.py`:

```python
import pytest

from unlit.modules.board.domain.errors import StatusIsDerived, UnknownStatus
from unlit.modules.board.domain.status import STORED_STATUSES, StoredStatus


def test_the_stored_statuses_are_brds_six_in_its_order():
    assert STORED_STATUSES == ("todo", "in_progress", "done", "merged", "canceled", "archived")


@pytest.mark.parametrize("value", STORED_STATUSES)
def test_each_stored_status_builds_a_value_holding_it(value):
    assert StoredStatus(value).value == value


def test_blocked_is_derived_and_cannot_be_stored():
    with pytest.raises(StatusIsDerived):
        StoredStatus("blocked")


@pytest.mark.parametrize("value", [
    pytest.param("cancelled", id="a misspelling (brd test_core.py:681)"),
    pytest.param("", id="an empty status"),
    pytest.param("TODO", id="a stored status in capitals"),
    pytest.param("open", id="an issue's status"),
])
def test_any_other_value_is_unknown_and_names_itself(value):
    with pytest.raises(UnknownStatus) as raised:
        StoredStatus(value)
    assert raised.value.status == value
```

- [ ] **Step 2: Run it to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/board/domain/test_status.py`
Expected: collection ERROR, `ImportError: cannot import name 'StatusIsDerived' from 'unlit.modules.board.domain.errors'`.

- [ ] **Step 3: Add the three errors and the stored status**

Append at the end of `unlit/modules/board/domain/errors.py`:

```python
class StatusIsDerived(Exception):
    def __init__(self) -> None:
        super().__init__()


class UnknownStatus(Exception):
    def __init__(self, status: str) -> None:
        super().__init__(status)
        self.status = status


class ParentCycle(Exception):
    def __init__(self, card_id: str, parent_id: str) -> None:
        super().__init__(card_id, parent_id)
        self.card_id = card_id
        self.parent_id = parent_id
```

Create `unlit/modules/board/domain/status.py`:

```python
from dataclasses import dataclass

from unlit.modules.board.domain.errors import StatusIsDerived, UnknownStatus

STORED_STATUSES = ("todo", "in_progress", "done", "merged", "canceled", "archived")


@dataclass(frozen=True)
class StoredStatus:
    """A status a card may be written with: one of `STORED_STATUSES`, matched exactly. `blocked` raises
    `StatusIsDerived`, since it is derived and never stored; any other value raises `UnknownStatus`."""

    value: str

    def __post_init__(self) -> None:
        if self.value == "blocked":
            raise StatusIsDerived()
        if self.value not in STORED_STATUSES:
            raise UnknownStatus(self.value)
```

- [ ] **Step 4: Run it to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/board/domain/test_status.py`
Expected: `12 passed`.

- [ ] **Step 5: Write the failing cycle-rule table**

Run `uv run xarch where unlit/modules/board/application/logic/parent_cycle.py` and `uv run xarch where tests/modules/board/application/logic/test_parent_cycle.py`. Create the empty `tests/modules/board/application/logic/__init__.py`, then `tests/modules/board/application/logic/test_parent_cycle.py`:

```python
import pytest

from unlit.modules.board.application.logic.parent_cycle import closes_a_cycle


@pytest.mark.parametrize("card_id, new_parent_id, parents, then", [
    pytest.param("a", "a", {"a": None}, True, id="a card as its own parent"),
    pytest.param("a", "b", {"a": None, "b": "a"}, True, id="direct: the new parent is its child (brd test_core.py:116)"),
    pytest.param("a", "c", {"a": None, "b": "a", "c": "b"}, True, id="indirect: a grandchild (brd test_core.py:122)"),
    pytest.param("a", "b", {"a": None, "b": None}, False, id="unrelated cards (brd test_core.py:129)"),
    pytest.param("b", "c", {"a": None, "b": "a", "c": "a"}, False, id="moving under a sibling"),
    pytest.param("c", "a", {"a": None, "b": "a", "c": "b"}, False, id="moving under its own ancestor's ancestor"),
    pytest.param("a", "ghost", {"a": None}, False, id="a new parent that is not a card (brd test_core.py:242)"),
    pytest.param("a", "x", {"a": None, "x": "y", "y": "x"}, True, id="a stored cycle not through the card fails closed"),
])
def test_closes_a_cycle(card_id, new_parent_id, parents, then):
    assert closes_a_cycle(card_id, new_parent_id, parents) is then
```

- [ ] **Step 6: Run it to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/board/application/logic/test_parent_cycle.py`
Expected: collection ERROR, `ModuleNotFoundError: No module named 'unlit.modules.board.application.logic.parent_cycle'`.

- [ ] **Step 7: Write the rule**

Create `unlit/modules/board/application/logic/parent_cycle.py`:

```python
from collections.abc import Mapping


def closes_a_cycle(card_id: str, new_parent_id: str, parents: Mapping[str, str | None]) -> bool:
    """Whether giving the card `card_id` the parent `new_parent_id` closes a loop, `parents` mapping each card id to
    its parent's id: walking up from `new_parent_id`, true on meeting `card_id` or an id already met; false on reaching
    `None` or an id that is not a key of `parents`."""
    seen: set[str] = set()
    current: str | None = new_parent_id
    while current is not None:
        if current == card_id or current in seen:
            return True
        if current not in parents:
            return False
        seen.add(current)
        current = parents[current]
    return False
```

- [ ] **Step 8: Run it to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/board/application/logic/test_parent_cycle.py`
Expected: `8 passed`.

- [ ] **Step 9: Write the failing adapter tests**

Append at the end of `tests/modules/board/adapters/test_db_card_repo.py` (it reuses Task 1's `PARENT`, `LATE_CHILD`, `LONE_DONE`, `FAR` and the file's `CARD`, `BARE`, `UNKNOWN`, `_plain`):

```python
def test_parents_maps_each_card_of_the_project_to_its_parent(repo: DbCardRepo):
    repo.add(AWAY.id, FAR)
    for card in (PARENT, LATE_CHILD, LONE_DONE):
        repo.add(HOME.id, card)
    assert repo.parents(HOME.id) == {PARENT.id: None, LATE_CHILD.id: PARENT.id, LONE_DONE.id: None}


def test_parents_of_a_project_with_no_cards_is_empty(repo: DbCardRepo):
    repo.add(AWAY.id, FAR)
    assert repo.parents(HOME.id) == {}


@pytest.mark.parametrize("changes, then", [
    pytest.param({"title": "New", "updated_at": "2026-11-29T00:00:00+00:00"},
                 replace(LATE_CHILD, title="New", updated_at="2026-11-29T00:00:00+00:00"),
                 id="only the given columns change (brd test_db.py:586)"),
    pytest.param({"parent_id": None}, replace(LATE_CHILD, parent_id=None), id="a parent of none clears it"),
    pytest.param({"description": ""}, replace(LATE_CHILD, description=""), id="an empty description is stored as given"),
    pytest.param({"status": "archived", "parent_id": LONE_DONE.id}, replace(LATE_CHILD, status="archived", parent_id=LONE_DONE.id),
                 id="several columns in one write"),
])
def test_update_writes_exactly_the_given_columns(repo: DbCardRepo, changes, then):
    for card in (PARENT, LATE_CHILD, LONE_DONE):
        repo.add(HOME.id, card)
    repo.update(LATE_CHILD.id, changes)
    assert (repo.get(LATE_CHILD.id), repo.get(PARENT.id), repo.get(LONE_DONE.id)) == (then, PARENT, LONE_DONE)


def test_an_update_is_seen_by_a_plain_connection(repo: DbCardRepo, path: Path):
    repo.add(HOME.id, CARD)
    repo.update(CARD.id, {"title": "Seen", "updated_at": "2026-11-29T00:00:00+00:00"})
    assert _plain(path, "SELECT title, updated_at FROM cards WHERE id = ?", CARD.id) == [("Seen", "2026-11-29T00:00:00+00:00")]


@pytest.mark.parametrize("changes, error, match", [
    pytest.param({"parent_id": FAR.id}, sqlite3.IntegrityError, "same project",
                 id="the trigger refuses a parent of another project (brd test_db.py:856)"),
    pytest.param({"status": "blocked"}, sqlite3.IntegrityError, "CHECK", id="the CHECK refuses a status that is not stored"),
    pytest.param({"id": UNKNOWN}, ValueError, "id", id="a key outside the writable columns is never written"),
])
def test_a_refused_update_changes_nothing(repo: DbCardRepo, changes, error, match):
    repo.add(AWAY.id, FAR)
    repo.add(HOME.id, CARD)
    with pytest.raises(error, match=match):
        repo.update(CARD.id, changes)
    assert (repo.get(CARD.id), repo.get(UNKNOWN)) == (CARD, None)


def test_a_failed_update_leaves_no_lock_behind(repo: DbCardRepo):
    repo.add(AWAY.id, FAR)
    repo.add(HOME.id, CARD)
    with pytest.raises(sqlite3.IntegrityError):
        repo.update(CARD.id, {"parent_id": FAR.id})
    repo.add(HOME.id, BARE)
    assert repo.get(BARE.id) == BARE
```

- [ ] **Step 10: Run them to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/board/adapters/test_db_card_repo.py`
Expected: the 11 new tests FAIL with `AttributeError: 'DbCardRepo' object has no attribute 'parents'` / `'update'`; the 23 others pass.

- [ ] **Step 11: Add `parents` and `update` to the port and the adapter**

`unlit/modules/board/application/ports/card_repo.py`, whole file:

```python
from collections.abc import Mapping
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

    def children(self, card_id: str) -> tuple[str, ...]:
        """The ids of the cards whose parent is `card_id`, oldest `created_at` first; `()` when there are none. Reads
        only."""
        ...

    def in_project(self, project_id: str, status: str | None, parent_id: str | None) -> tuple[Card, ...]:
        """The cards of the project whose id is `project_id`, oldest `created_at` first; a `status` or a `parent_id`
        that is not `None` keeps only the cards whose stored value equals it exactly. Reads only."""
        ...

    def parents(self, project_id: str) -> Mapping[str, str | None]:
        """Every card id of the project whose id is `project_id`, each with its `parent_id` (`None` for no parent).
        Reads only."""
        ...

    def update(self, card_id: str, changes: Mapping[str, str | None]) -> None:
        """Write exactly the columns `changes` names, with its values, to the card whose id is `card_id`, in one
        statement; its keys are among `title`, `description`, `status`, `parent_id` and `updated_at`. A refused write
        changes nothing and raises."""
        ...
```

`unlit/modules/board/adapters/db_card_repo.py`, whole file:

```python
from collections.abc import Mapping

from unlit.modules.board.domain.published import Card, Owner
from unlit.platform.sql.client import SqliteClient

_COLUMNS = "id, title, description, status, parent_id, created_at, updated_at"
_WRITABLE = ("title", "description", "status", "parent_id", "updated_at")
_QUALIFIED = ", ".join(f"cards.{column}" for column in _COLUMNS.split(", "))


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

    def in_project(self, project_id: str, status: str | None, parent_id: str | None) -> tuple[Card, ...]:
        sql = f"SELECT {_QUALIFIED} FROM cards JOIN entities ON entities.id = cards.id WHERE entities.project_id = ?"
        parameters = [project_id]
        if status is not None:
            sql += " AND cards.status = ?"
            parameters.append(status)
        if parent_id is not None:
            sql += " AND cards.parent_id = ?"
            parameters.append(parent_id)
        with self._client.connect() as connection:
            rows = connection.execute(f"{sql} ORDER BY cards.created_at", parameters).fetchall()
        return tuple(_card(row) for row in rows)

    def parents(self, project_id: str) -> Mapping[str, str | None]:
        with self._client.connect() as connection:
            rows = connection.execute(
                "SELECT cards.id, cards.parent_id FROM cards JOIN entities ON entities.id = cards.id WHERE entities.project_id = ?",
                (project_id,),
            ).fetchall()
        return {row["id"]: row["parent_id"] for row in rows}

    def update(self, card_id: str, changes: Mapping[str, str | None]) -> None:
        unknown = sorted(set(changes) - set(_WRITABLE))
        if unknown:
            raise ValueError(f"not a writable card column: {', '.join(unknown)}")
        columns = [column for column in _WRITABLE if column in changes]
        assignments = ", ".join(f"{column} = ?" for column in columns)
        with self._client.connect() as connection:
            try:
                connection.execute(f"UPDATE cards SET {assignments} WHERE id = ?", (*(changes[c] for c in columns), card_id))
                connection.commit()
            except BaseException:
                connection.rollback()
                raise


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

- [ ] **Step 12: Run them to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/board/adapters/test_db_card_repo.py`
Expected: `34 passed`.

- [ ] **Step 13: Write the failing use case tables**

Run `uv run xarch where tests/modules/board/application/test_update_card.py` (integration tier). Create `tests/modules/board/application/test_update_card.py`:

```python
"""Use case: edit the given fields of a card of the current project."""
from dataclasses import replace
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import AWAY, C1_ID, F1_ID, HOME, K1_ID, K2_ID, NOW, OLD, P1_ID, a_card
from unlit.modules.board.contract import (
    Card,
    CardDetail,
    Cyclic,
    Derived,
    Foreign,
    Invalid,
    Missing,
    Outside,
    ShowCard,
    Shown,
    UpdateCard,
    Updated,
)

HERE = Path("/r/home")
STAMP = NOW.isoformat()
C1 = a_card(id=C1_ID, title="t", description="d")
P1 = a_card(id=P1_ID, title="Parent")
K1 = a_card(id=K1_ID, title="Child", parent_id=P1_ID, created_at="2026-01-03T00:00:00+00:00")
K2 = a_card(id=K2_ID, title="Grandchild", parent_id=K1_ID, created_at="2026-01-04T00:00:00+00:00")
F1 = a_card(id=F1_ID, title="Far")
LOOP_K1 = a_card(id=K1_ID, title="Loop one", parent_id=K2_ID)
LOOP_K2 = a_card(id=K2_ID, title="Loop two", parent_id=K1_ID)
UNDER_C1 = a_card(id=K1_ID, title="Child", parent_id=C1_ID, created_at="2026-01-03T00:00:00+00:00")


def _home(*cards: Card) -> tuple[tuple[str, Card], ...]:
    return tuple((HOME.id, card) for card in cards)


def _update(card_id: str, title: str | None = None, description: str | None = None, status: str | None = None,
            parent: str | None = None, clear: bool = False, cwd: Path = HERE) -> UpdateCard:
    return UpdateCard(cwd, card_id, title, description, status, parent, clear)


def _stamped(card: Card, **changes: str | None) -> CardDetail:
    return CardDetail(replace(card, **changes, updated_at=STAMP), (), HOME)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"cards": _home(replace(C1, title="Old"))}, _update(C1_ID, "New"), Updated(_stamped(C1, title="New")),
                 id="a new title, other fields kept (brd test_cli.py:510, test_core.py:282)"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, description="the details"),
                 Updated(_stamped(C1, description="the details")), id="a new description"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, "", ""), Updated(_stamped(C1, title="", description="")),
                 id="an empty title and description are written as given"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, status="todo"), Updated(_stamped(C1, status="todo")),
                 id="the stored status todo is accepted (brd test_core.py:674)"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, status="in_progress"), Updated(_stamped(C1, status="in_progress")),
                 id="the stored status in_progress is accepted (brd test_core.py:674)"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, status="done"), Updated(_stamped(C1, status="done")),
                 id="the stored status done is accepted (brd test_core.py:674)"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, status="merged"), Updated(_stamped(C1, status="merged")),
                 id="the stored status merged is accepted (brd test_core.py:674)"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, status="canceled"), Updated(_stamped(C1, status="canceled")),
                 id="the stored status canceled is accepted (brd test_core.py:674)"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, status="archived"), Updated(_stamped(C1, status="archived")),
                 id="the stored status archived is accepted (brd test_core.py:674)"),
    pytest.param({"cards": _home(P1, C1)}, _update(C1_ID, parent=P1_ID), Updated(_stamped(C1, parent_id=P1_ID)),
                 id="reparented under a card of this project (brd test_cli.py:607)"),
    pytest.param({"cards": _home(P1, K1)}, _update(K1_ID, clear=True), Updated(_stamped(K1, parent_id=None)),
                 id="the parent is cleared (brd test_core.py:302)"),
    pytest.param({"cards": _home(P1, K1)}, _update(K1_ID, parent=P1_ID, clear=True), Updated(_stamped(K1, parent_id=None)),
                 id="clearing wins over a parent given with it (brd test_cli.py:620)"),
    pytest.param({"cards": _home(P1, K1)}, _update(K1_ID, parent="nope", clear=True), Updated(_stamped(K1, parent_id=None)),
                 id="clearing wins over an unknown parent, which is not looked up"),
    pytest.param({"cards": (*_home(P1, K1), (AWAY.id, F1))}, _update(K1_ID, parent=F1_ID, clear=True),
                 Updated(_stamped(K1, parent_id=None)), id="clearing wins over a foreign parent"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, clear=True), Updated(_stamped(C1)),
                 id="clearing a card with no parent still stamps it"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, "t"), Updated(_stamped(C1)),
                 id="a value equal to the stored one still stamps it"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID), Updated(CardDetail(C1, (), HOME)),
                 id="no field given writes nothing (brd test_core.py:421)"),
    pytest.param({"cards": _home(C1, UNDER_C1)}, _update(C1_ID, "x"),
                 Updated(CardDetail(replace(C1, title="x", updated_at=STAMP), (K1_ID,), HOME)),
                 id="the answer lists the card's children"),
    pytest.param({"cards": _home(C1), "current": None}, _update(C1_ID, status="blocked", cwd=Path("/elsewhere")),
                 Outside("/elsewhere"), id="outside every project before any other check (brd test_cli.py:395)"),
    pytest.param({}, _update("nope", "x"), Missing("nope"), id="an unknown card (brd test_core.py:332)"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID[:8], "x"), Missing(C1_ID[:8]), id="an id is matched exactly, no prefix"),
    pytest.param({"cards": ((AWAY.id, F1),)}, _update(F1_ID, "x"), Foreign(F1_ID, AWAY),
                 id="a card of another project (brd test_cli.py:938, test_project_scope.py:217)"),
    pytest.param({"cards": ((AWAY.id, F1),)}, _update(F1_ID, status="blocked"), Foreign(F1_ID, AWAY),
                 id="a foreign card is refused before its status"),
    pytest.param({"cards": ((AWAY.id, F1),)}, _update(F1_ID, clear=True), Foreign(F1_ID, AWAY),
                 id="a foreign card is refused even when only clearing its parent (brd test_project_scope.py:226)"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, status="blocked"), Derived(),
                 id="blocked is refused (brd test_cli.py:521, test_core.py:289)"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, status="blocked", parent="nope"), Derived(),
                 id="blocked is refused before a bad parent"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, status="cancelled"), Invalid("cancelled"),
                 id="an unknown status (brd test_core.py:681)"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, status=""), Invalid(""), id="an empty status is unknown"),
    pytest.param({"cards": _home(P1, K1)}, _update(P1_ID, status="bogus", parent=K1_ID), Invalid("bogus"),
                 id="an unknown status is refused before a cycle"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, parent="nope"), Missing("nope"),
                 id="an unknown parent (brd test_core.py:407)"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, parent=""), Missing(""), id="an empty parent id is looked up"),
    pytest.param({"cards": (*_home(C1), (AWAY.id, F1))}, _update(C1_ID, "x", parent=F1_ID), Foreign(F1_ID, AWAY),
                 id="a parent of another project (brd test_cli.py:943, test_project_scope.py:229)"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, parent=C1_ID), Cyclic(C1_ID, C1_ID), id="a card as its own parent"),
    pytest.param({"cards": _home(P1, K1)}, _update(P1_ID, parent=K1_ID), Cyclic(P1_ID, K1_ID),
                 id="under its own child (brd test_cli.py:626, test_core.py:295)"),
    pytest.param({"cards": _home(P1, K1, K2)}, _update(P1_ID, parent=K2_ID), Cyclic(P1_ID, K2_ID), id="under its grandchild"),
    pytest.param({"cards": _home(C1, LOOP_K1, LOOP_K2)}, _update(C1_ID, parent=K1_ID), Cyclic(C1_ID, K1_ID),
                 id="under a card hanging off a stored cycle fails closed"),
])
def test_update_card(given, when, then):
    assert controller(**given).update(when) == then


@pytest.mark.parametrize("cards, when", [
    pytest.param(_home(C1), _update("nope", "x"), id="an unknown card"),
    pytest.param((*_home(C1), (AWAY.id, F1)), _update(F1_ID, "x"), id="a card of another project (brd test_project_scope.py:217)"),
    pytest.param((*_home(C1), (AWAY.id, F1)), _update(C1_ID, "x", parent=F1_ID),
                 id="a parent of another project (brd test_cli.py:943, test_project_scope.py:229)"),
    pytest.param(_home(C1), _update(C1_ID, "x", status="blocked"), id="blocked"),
    pytest.param(_home(C1), _update(C1_ID, "x", status="cancelled"), id="an unknown status"),
    pytest.param(_home(C1), _update(C1_ID, "x", parent="nope"), id="an unknown parent"),
    pytest.param(_home(P1, K1), _update(P1_ID, "x", parent=K1_ID), id="a cycle"),
])
def test_a_refused_update_writes_nothing(cards, when):
    board = controller(cards=cards)
    before = [board.show(ShowCard(HERE, card.id)) for _, card in cards]
    board.update(when)
    assert [board.show(ShowCard(HERE, card.id)) for _, card in cards] == before


def test_an_update_is_stored_and_keeps_the_creation_time():
    board = controller(cards=_home(C1))
    board.update(_update(C1_ID, "New", status="done"))
    shown = board.show(ShowCard(HERE, C1_ID))
    assert shown == Shown(CardDetail(replace(C1, title="New", status="done", updated_at=STAMP), (), HOME))
    assert isinstance(shown, Shown) and shown.detail.card.created_at == OLD
```

- [ ] **Step 14: Run them to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/board/application/test_update_card.py`
Expected: collection ERROR, `ImportError: cannot import name 'Cyclic' from 'unlit.modules.board.contract'`.

- [ ] **Step 15: Add the fake's methods, the contract, the service step and the controller method**

`tests/fakes/fake_card_repo.py`, whole file:

```python
from collections.abc import Iterable, Mapping
from dataclasses import replace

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

    def children(self, card_id: str) -> tuple[str, ...]:
        stored = sorted((card for _, card in self._cards.values()), key=lambda card: card.created_at)
        return tuple(card.id for card in stored if card.parent_id == card_id)

    def in_project(self, project_id: str, status: str | None, parent_id: str | None) -> tuple[Card, ...]:
        mine = sorted((card for owner_id, card in self._cards.values() if owner_id == project_id), key=lambda card: card.created_at)
        return tuple(card for card in mine
                     if (status is None or card.status == status) and (parent_id is None or card.parent_id == parent_id))

    def parents(self, project_id: str) -> Mapping[str, str | None]:
        return {card.id: card.parent_id for owner_id, card in self._cards.values() if owner_id == project_id}

    def update(self, card_id: str, changes: Mapping[str, str | None]) -> None:
        project_id, card = self._cards[card_id]
        self._cards[card_id] = (project_id, replace(card, **changes))
```

`unlit/modules/board/contract/commands.py`, whole file:

```python
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AddCard:
    cwd: Path
    title: str
    description: str | None
    parent_id: str | None


@dataclass(frozen=True)
class ShowCard:
    cwd: Path
    card_id: str


@dataclass(frozen=True)
class ListCards:
    cwd: Path
    status: str | None
    parent_id: str | None


@dataclass(frozen=True)
class UpdateCard:
    cwd: Path
    card_id: str
    title: str | None
    description: str | None
    status: str | None
    parent_id: str | None
    clear_parent: bool
```

`unlit/modules/board/contract/results.py`, whole file:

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
class Listed:
    details: tuple[CardDetail, ...]


@dataclass(frozen=True)
class Updated:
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


@dataclass(frozen=True)
class Derived:
    pass


@dataclass(frozen=True)
class Invalid:
    status: str


@dataclass(frozen=True)
class Cyclic:
    card_id: str
    parent_id: str


AddCardResult = Added | Outside | Missing | Foreign
ShowCardResult = Shown | Outside | Missing
ListCardsResult = Listed | Outside
UpdateCardResult = Updated | Outside | Missing | Foreign | Derived | Invalid | Cyclic
```

`unlit/modules/board/contract/__init__.py`, whole file:

```python
from unlit.modules.board.contract.commands import AddCard, ListCards, ShowCard, UpdateCard
from unlit.modules.board.contract.results import (
    AddCardResult,
    Added,
    Cyclic,
    Derived,
    Foreign,
    Invalid,
    ListCardsResult,
    Listed,
    Missing,
    Outside,
    ShowCardResult,
    Shown,
    UpdateCardResult,
    Updated,
)
from unlit.modules.board.domain.published import Card, CardDetail, Owner

__all__ = [
    "AddCard",
    "ShowCard",
    "ListCards",
    "UpdateCard",
    "Added",
    "Shown",
    "Listed",
    "Updated",
    "Outside",
    "Missing",
    "Foreign",
    "Derived",
    "Invalid",
    "Cyclic",
    "AddCardResult",
    "ShowCardResult",
    "ListCardsResult",
    "UpdateCardResult",
    "Card",
    "CardDetail",
    "Owner",
]
```

`unlit/modules/board/application/services/card_service.py`, whole file (`_check_parent` is renamed `_check_in_project`, and `add` calls it under that name):

```python
from pathlib import Path

from unlit.kernel.identifiers import IdSource
from unlit.kernel.time import Clock
from unlit.modules.board.application.logic.parent_cycle import closes_a_cycle
from unlit.modules.board.application.ports.card_repo import CardRepo
from unlit.modules.board.application.ports.current_project import CurrentProject
from unlit.modules.board.domain.errors import CardInOtherProject, CardNotFound, NoCurrentProject, ParentCycle
from unlit.modules.board.domain.published import Card, CardDetail, Owner
from unlit.modules.board.domain.status import StoredStatus


class CardService:
    def __init__(self, repo: CardRepo, current: CurrentProject, clock: Clock, ids: IdSource) -> None:
        self._repo = repo
        self._current = current
        self._clock = clock
        self._ids = ids

    def add(self, cwd: Path, title: str, description: str | None, parent_id: str | None) -> Card:
        project = self._project(cwd)
        if parent_id is not None:
            self._check_in_project(project, parent_id)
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

    def list_cards(self, cwd: Path, status: str | None, parent_id: str | None) -> tuple[CardDetail, ...]:
        project = self._project(cwd)
        cards = self._repo.in_project(project.id, status, parent_id)
        return tuple(CardDetail(card=card, children=self._repo.children(card.id), owner=project) for card in cards)

    def update(self, cwd: Path, card_id: str, title: str | None, description: str | None, status: str | None,
               parent_id: str | None, clear_parent: bool) -> CardDetail:
        project = self._project(cwd)
        self._check_in_project(project, card_id)
        changes: dict[str, str | None] = {}
        if status is not None:
            changes["status"] = StoredStatus(status).value
        if clear_parent:
            changes["parent_id"] = None
        elif parent_id is not None:
            self._check_in_project(project, parent_id)
            if closes_a_cycle(card_id, parent_id, self._repo.parents(project.id)):
                raise ParentCycle(card_id, parent_id)
            changes["parent_id"] = parent_id
        if title is not None:
            changes["title"] = title
        if description is not None:
            changes["description"] = description
        if changes:
            self._repo.update(card_id, {**changes, "updated_at": self._clock.now().isoformat()})
        card = self._repo.get(card_id)
        if card is None:
            raise CardNotFound(card_id)
        return CardDetail(card=card, children=self._repo.children(card_id), owner=project)

    def _project(self, cwd: Path) -> Owner:
        project = self._current.at(cwd)
        if project is None:
            raise NoCurrentProject(str(cwd))
        return project

    def _check_in_project(self, project: Owner, card_id: str) -> None:
        if self._repo.get(card_id) is None:
            raise CardNotFound(card_id)
        owner = self._repo.owner(card_id)
        if owner is not None and owner.id != project.id:
            raise CardInOtherProject(card_id, owner)
```

`unlit/modules/board/application/controller.py`, whole file:

```python
from unlit.modules.board.application.services.card_service import CardService
from unlit.modules.board.contract import (
    AddCard,
    AddCardResult,
    Added,
    Cyclic,
    Derived,
    Foreign,
    Invalid,
    ListCards,
    ListCardsResult,
    Listed,
    Missing,
    Outside,
    ShowCard,
    ShowCardResult,
    Shown,
    UpdateCard,
    UpdateCardResult,
    Updated,
)
from unlit.modules.board.domain.errors import (
    CardInOtherProject,
    CardNotFound,
    NoCurrentProject,
    ParentCycle,
    StatusIsDerived,
    UnknownStatus,
)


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

    def list_cards(self, cmd: ListCards) -> ListCardsResult:
        try:
            details = self._service.list_cards(cmd.cwd, cmd.status, cmd.parent_id)
        except NoCurrentProject as error:
            return Outside(error.start)
        return Listed(details)

    def update(self, cmd: UpdateCard) -> UpdateCardResult:
        try:
            detail = self._service.update(cmd.cwd, cmd.card_id, cmd.title, cmd.description, cmd.status, cmd.parent_id,
                                          cmd.clear_parent)
        except NoCurrentProject as error:
            return Outside(error.start)
        except CardNotFound as error:
            return Missing(error.card_id)
        except CardInOtherProject as error:
            return Foreign(error.card_id, error.owner)
        except StatusIsDerived:
            return Derived()
        except UnknownStatus as error:
            return Invalid(error.status)
        except ParentCycle as error:
            return Cyclic(error.card_id, error.parent_id)
        return Updated(detail)
```

- [ ] **Step 16: Run them to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/board`
Expected: all pass (`test_update_card.py`: `44 passed`; `test_add_card.py` still passes after the rename).

- [ ] **Step 17: Write the failing rendering and acceptance tests**

In `tests/cli/commands/test_board.py`, the contract import becomes:

```python
from unlit.modules.board.contract import (
    AddCard,
    Added,
    Card,
    CardDetail,
    Cyclic,
    Derived,
    Foreign,
    Invalid,
    ListCards,
    Listed,
    Missing,
    Outside,
    Owner,
    ShowCard,
    Shown,
    UpdateCard,
    Updated,
)
```

add, right after the `NOT_ABOVE = ...` constant:

```python
INVALID = "invalid card status {}; use one of todo, in_progress, done, merged, canceled, archived"
```

and append at the end of the file:

```python
def test_an_updated_card_is_one_line_of_its_detail_with_no_project(client):
    shown = client(board=_board(update=lambda cmd: Updated(CardDetail(C, (), AWAY))))(["update", C.id, "--title", "x"]).output
    document = json.loads(shown)
    assert (shown.count("\n"), list(document["data"]), document) == (1, KEYS, {"ok": True, "data": DETAIL})


@pytest.mark.parametrize("result, shown", [
    pytest.param(Outside("/r/x"), _error("ProjectNotFoundError", NOT_ABOVE), id="outside every project is the error envelope"),
    pytest.param(Missing("nope"), _error("CardNotFoundError", "no card with id nope"), id="an unknown card or parent"),
    pytest.param(Foreign("f1", AWAY), _error("CardNotFoundError", FOREIGN), id="a card or parent of another project names its owner"),
    pytest.param(Derived(), _error("InvalidStatusError", "status cannot be set to 'blocked' directly; it is derived"),
                 id="blocked is derived"),
    pytest.param(Invalid("cancelled"), _error("InvalidStatusError", INVALID.format("'cancelled'")), id="an unknown status"),
    pytest.param(Invalid(""), _error("InvalidStatusError", INVALID.format("''")), id="an empty status reads as two quotes"),
    pytest.param(Cyclic("a", "b"), _error("CycleError", "setting a's parent to b would create a cycle"), id="a cycle"),
])
def test_update(client, result, shown):
    assert client(board=_board(update=lambda cmd: result))(["update", "X"]).output == shown


def _updated(cmd: UpdateCard) -> Updated:
    card = Card(str(cmd.cwd), cmd.card_id, repr(cmd.title), type(cmd).__name__, repr(cmd.description), repr(cmd.status),
                repr((cmd.parent_id, cmd.clear_parent)))
    return Updated(CardDetail(card, (), AWAY))


@pytest.mark.parametrize("args, title, description, status, parent", [
    pytest.param(["update", "X"], None, None, None, (None, False), id="an id alone sends no field"),
    pytest.param(["update", "X", "--title", "T", "--description", "D", "--status", "done", "--parent", "P", "--clear-parent"],
                 "T", "D", "done", ("P", True), id="every field is sent"),
    pytest.param(["update", "X", "--title", "", "--description", ""], "", "", None, (None, False),
                 id="an empty title and description are sent as given"),
])
def test_update_sends_the_resolved_working_directory_and_what_was_given(client, tmp_path: Path, monkeypatch, args, title,
                                                                         description, status, parent):
    monkeypatch.chdir(tmp_path)
    data = json.loads(client(board=_board(update=_updated))(args).output)["data"]
    sent = (data["id"], data["title"], data["description"], data["status"], data["parent_id"], data["created_at"],
            data["updated_at"])
    assert sent == (str(tmp_path.resolve()), "X", repr(title), "UpdateCard", repr(description), repr(status), repr(parent))


def test_update_without_an_id_does_not_ask_the_controller(client):
    board = _board()
    result = client(board=board)(["update"])
    assert "Missing argument 'CARD_ID'." in _plain(result.output)
    board.update.assert_not_called()


def test_update_help_explains_its_argument_and_options(client):
    shown = _plain(client()(["update", "--help"]).output)
    texts = ("Edit a card's fields.", "Id of the card to update.", "New title.", "New description.",
             "New stored status: todo, in_progress, done, merged, canceled or archived (cannot be 'blocked').",
             "New parent card id.", "Detach the card from its parent.")
    flags = ("CARD_ID", "--title", "--description", "--status", "--parent", "--clear-parent")
    assert ([flag in shown for flag in flags], [text in shown for text in texts]) == ([True] * 6, [True] * 7)
```

Append at the end of `tests/acceptance/test_cards.py`:

```python
def test_update_writes_the_title_and_keeps_the_creation_time(client, home):
    card = _data(client(["add", "--title", "Old"]))
    updated = _data(client(["update", card["id"], "--title", "New"]))
    assert (list(updated), updated["title"], updated["created_at"]) == (KEYS, "New", card["created_at"])
    assert datetime.fromisoformat(updated["updated_at"]) >= datetime.fromisoformat(updated["created_at"])
    assert _data(client(["show", card["id"]]))["title"] == "New"


def test_a_status_written_by_update_is_what_list_filters_on(client, home):
    card = _data(client(["add", "--title", "A"]))
    _data(client(["add", "--title", "B"]))
    _data(client(["update", card["id"], "--status", "done"]))
    assert [item["id"] for item in _data(client(["list", "--status", "done"]))] == [card["id"]]


@pytest.mark.parametrize("status, message", [
    pytest.param("blocked", "status cannot be set to 'blocked' directly; it is derived", id="blocked (brd test_cli.py:521)"),
    pytest.param("cancelled", "invalid card status 'cancelled'; use one of todo, in_progress, done, merged, canceled, archived",
                 id="a misspelt status"),
])
def test_update_refuses_a_status_that_cannot_be_stored_and_writes_nothing(client, home, status, message):
    card = _data(client(["add", "--title", "A"]))
    assert _error(client(["update", card["id"], "--title", "x", "--status", status])) == {
        "type": "InvalidStatusError", "message": message}
    assert _data(client(["show", card["id"]])) == {**card, "project": {"id": home["id"], "name": "home"}}


def test_update_reparents_and_clears_the_parent(client, home):
    parent = _data(client(["add", "--title", "Parent"]))
    card = _data(client(["add", "--title", "Card"]))
    assert _data(client(["update", card["id"], "--parent", parent["id"]]))["parent_id"] == parent["id"]
    assert _data(client(["show", parent["id"]]))["children"] == [card["id"]]
    assert _data(client(["update", card["id"], "--clear-parent"]))["parent_id"] is None
    assert _data(client(["show", parent["id"]]))["children"] == []
    _data(client(["update", card["id"], "--parent", parent["id"]]))
    assert _data(client(["update", card["id"], "--parent", parent["id"], "--clear-parent"]))["parent_id"] is None


def test_a_reparented_card_leaves_its_old_parent(client, home):
    old = _data(client(["add", "--title", "Old parent"]))
    new = _data(client(["add", "--title", "New parent"]))
    card = _data(client(["add", "--title", "Card", "--parent", old["id"]]))
    _data(client(["update", card["id"], "--parent", new["id"]]))
    answers = (_data(client(["show", old["id"]]))["children"], _data(client(["list", "--parent", old["id"]])),
               [item["id"] for item in _data(client(["list", "--parent", new["id"]]))])
    assert answers == ([], [], [card["id"]])


def test_an_updated_card_keeps_its_place_in_the_list(client, home):
    first = _data(client(["add", "--title", "First"]))
    second = _data(client(["add", "--title", "Second"]))
    _data(client(["update", first["id"], "--title", "First, edited"]))
    assert [item["id"] for item in _data(client(["list"]))] == [first["id"], second["id"]]


def test_update_refuses_a_parent_that_closes_a_loop(client, home):
    parent = _data(client(["add", "--title", "Parent"]))
    child = _data(client(["add", "--title", "Child", "--parent", parent["id"]]))
    errors = (_error(client(["update", parent["id"], "--parent", child["id"]])),
              _error(client(["update", parent["id"], "--parent", parent["id"]])))
    assert errors == (
        {"type": "CycleError", "message": f"setting {parent['id']}'s parent to {child['id']} would create a cycle"},
        {"type": "CycleError", "message": f"setting {parent['id']}'s parent to {parent['id']} would create a cycle"},
    )
    assert _data(client(["show", parent["id"]]))["parent_id"] is None


def test_update_refuses_an_unknown_card_or_parent(client, home):
    card = _data(client(["add", "--title", "A"]))
    errors = (_error(client(["update", "nope", "--title", "x"])), _error(client(["update", card["id"], "--parent", "nope"])))
    assert errors == ({"type": "CardNotFoundError", "message": "no card with id nope"},) * 2


def test_update_refuses_a_card_or_a_parent_of_another_project_and_writes_nothing(client, tmp_path: Path, monkeypatch, home):
    mine = _data(client(["add", "--title", "Mine"]))
    project = _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "Far"]))
    monkeypatch.chdir(tmp_path / "home")
    errors = (_error(client(["update", far["id"], "--title", "x"])), _error(client(["update", mine["id"], "--parent", far["id"]])))
    assert [error["type"] for error in errors] == ["CardNotFoundError"] * 2
    assert [f"belongs to project away ({project['id']})" in error["message"] for error in errors] == [True, True]
    shown = (_data(client(["show", far["id"]])), _data(client(["show", mine["id"]])))
    assert shown == ({**far, "project": {"id": project["id"], "name": "away"}}, {**mine, "project": {"id": home["id"], "name": "home"}})


def test_update_in_a_nested_project_refuses_a_card_of_the_outer_one(client, tmp_path: Path, monkeypatch, home):
    outer = _data(client(["add", "--title", "Outer"]))
    _project(client, tmp_path / "home" / "inner", monkeypatch)
    error = _error(client(["update", outer["id"], "--title", "x"]))
    assert error["message"] == f"no card with id {outer['id']} in this project; it belongs to project home ({home['id']})"


def test_update_outside_every_project_is_refused(client, tmp_path: Path, monkeypatch, home):
    card = _data(client(["add", "--title", "A"]))
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    monkeypatch.chdir(folder)
    message = f"no registered project at or above {folder.resolve()}; run `unlit init` there"
    assert _error(client(["update", card["id"], "--title", "X"])) == {"type": "ProjectNotFoundError", "message": message}


def test_update_without_an_id_is_a_usage_error(client, home):
    result = client(["update"])
    assert (result.exit_code, result.stdout) == (2, "")
```

- [ ] **Step 18: Run them to verify they fail**

Run: `timeout 300 uv run pytest -q tests/cli/commands/test_board.py tests/acceptance/test_cards.py`
Expected: the new tests FAIL, since `update` is not a command yet: Typer answers `No such command 'update'.` with exit 2, so
the rendering tests fail on `json.decoder.JSONDecodeError` or a missing text, and the acceptance tests on the exit code.
`test_update_without_an_id_is_a_usage_error` already passes (exit 2 either way). The old tests pass.

- [ ] **Step 19: Add the `update` command**

`unlit/cli/commands/board.py`, whole file:

```python
from pathlib import Path

import typer

from unlit.cli.dependencies import board_controller
from unlit.cli.terminal import refuse, render
from unlit.modules.board.contract import (
    AddCard,
    Added,
    Card,
    Cyclic,
    Derived,
    Foreign,
    Invalid,
    ListCards,
    Listed,
    Missing,
    Outside,
    ShowCard,
    Shown,
    UpdateCard,
    Updated,
)

_Title = typer.Option(..., "--title", help="Card title.")
_Description = typer.Option(None, "--description", help="Card description.")
_Parent = typer.Option(None, "--parent", help="Parent card id.")
_EntityId = typer.Argument(..., help="Id of the card, issue, or document to show.")
_StatusFilter = typer.Option(None, "--status", help="Filter by stored status.")
_ParentFilter = typer.Option(None, "--parent", help="Only cards whose parent is this card id.")
_CardId = typer.Argument(..., metavar="CARD_ID", help="Id of the card to update.")
_NewTitle = typer.Option(None, "--title", help="New title.")
_NewDescription = typer.Option(None, "--description", help="New description.")
_NewStatus = typer.Option(
    None, "--status", help="New stored status: todo, in_progress, done, merged, canceled or archived (cannot be 'blocked')."
)
_NewParent = typer.Option(None, "--parent", help="New parent card id.")
_ClearParent = typer.Option(False, "--clear-parent", help="Detach the card from its parent.")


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


def list_cards(ctx: typer.Context, status: str | None = _StatusFilter, parent: str | None = _ParentFilter) -> None:
    """List cards, optionally filtered."""
    match board_controller(ctx).list_cards(ListCards(Path.cwd().resolve(), status, parent)):
        case Listed(details):
            render([_detail(detail.card, detail.children) for detail in details], pretty=False)
        case Outside(start):
            refuse("ProjectNotFoundError", f"no registered project at or above {start}; run `unlit init` there", pretty=False)


def update(
    ctx: typer.Context,
    card_id: str = _CardId,
    title: str | None = _NewTitle,
    description: str | None = _NewDescription,
    status: str | None = _NewStatus,
    parent: str | None = _NewParent,
    clear_parent: bool = _ClearParent,
) -> None:
    """Edit a card's fields."""
    cmd = UpdateCard(Path.cwd().resolve(), card_id, title, description, status, parent, clear_parent)
    match board_controller(ctx).update(cmd):
        case Updated(detail):
            render(_detail(detail.card, detail.children), pretty=False)
        case Outside(start):
            refuse("ProjectNotFoundError", f"no registered project at or above {start}; run `unlit init` there", pretty=False)
        case Missing(missing_id):
            refuse("CardNotFoundError", f"no card with id {missing_id}", pretty=False)
        case Foreign(foreign_id, owner):
            refuse(
                "CardNotFoundError",
                f"no card with id {foreign_id} in this project; it belongs to project {owner.name} ({owner.id})",
                pretty=False,
            )
        case Derived():
            refuse("InvalidStatusError", "status cannot be set to 'blocked' directly; it is derived", pretty=False)
        case Invalid(invalid):
            refuse(
                "InvalidStatusError",
                f"invalid card status {invalid!r}; use one of todo, in_progress, done, merged, canceled, archived",
                pretty=False,
            )
        case Cyclic(child_id, parent_id):
            refuse("CycleError", f"setting {child_id}'s parent to {parent_id} would create a cycle", pretty=False)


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
    """Add `add`, `show`, `list` and `update` to `cli` as top-level commands."""
    cli.command()(add)
    cli.command()(show)
    cli.command(name="list")(list_cards)
    cli.command()(update)
```

- [ ] **Step 20: Run them to verify they pass**

Run: `timeout 300 uv run pytest -q tests/cli/commands/test_board.py tests/acceptance/test_cards.py`
Expected: `76 passed` (35 rendering, 41 acceptance).

- [ ] **Step 21: Run the three gates**

Run: `timeout 300 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: `609 passed`; `All checks passed!`; `OK: no violations` and an `enforcement` section with no finding under it.

- [ ] **Step 22: Commit**

```bash
git add unlit tests
git commit -m "feat: unlit update, the given fields of a card checked in brd's order and written at once"
```

---

## Self-review against the spec

- Required outcome 1 (domain errors, `STORED_STATUSES`, `StoredStatus`): Task 2 Step 3. Outcome 2 (`closes_a_cycle`, values in, no I/O): Task 2 Step 7. Outcome 3 (port `in_project`, `parents`, `update` with contract docstrings): Task 1 Step 3, Task 2 Step 11. Outcome 4 (service `list_cards`; `update` in the spec's order, helper renamed for both uses): Task 1 Step 7, Task 2 Step 15. Outcome 5 (contract names and unions, `__all__`): same steps. Outcome 6 (controller mappings, `Missing`/`Foreign` carrying whichever id was refused): same steps. Outcome 7 (adapter SQL: qualified columns, bound parameters, `ORDER BY cards.created_at`, fixed column list with `ValueError`, rollback): Task 1 Step 3, Task 2 Step 11. Outcome 8 (CLI `list_cards` registered as `list`, `update`, literals, `register` order `add, show, list, update` and docstring naming all four, `add`/`show` untouched): Task 1 Step 11, Task 2 Step 19. Outcome 9 (fake, builders; no change to bootstrap, dependencies, conftest, schema): Task 1 Steps 5, 7; Task 2 Step 15.
- Tests: `test_status.py` all bullets (Task 2 Step 1); `test_parent_cycle.py` all 8 rows (Task 2 Step 5); `test_list_cards.py` all 14 rows (Task 1 Step 5); `test_update_card.py` all 36 rows (six status rows written out), the nothing-written table over 7 refusals and the stored-write check (Task 2 Step 13); adapter: every bullet — order, filters, foreign parent, empty project (Task 1 Step 1), `parents`, column-exact `update`, `None` clears, `""` kept, plain-connection visibility, trigger, `CHECK`, `ValueError`, no lock left (Task 2 Step 9); rendering: every bullet (Task 1 Step 9 for `list`, Task 2 Step 17 for `update`); acceptance: every bullet (Task 1 Step 9 for `list`, Task 2 Step 17 for `update` and "after `update --status done`, `list --status done`").
- Error paths: each row has a test; a store failure propagating uncaught is the adapter's trigger/`CHECK` rows; `--pretty`/`--human` are simply not options (Typer usage error, exit 2), as `update` without `ID` shows.
- Not ported / out of scope: nothing of them is planned.
- Review Focus: each of the five lines has its named test in the owning task.
- Placeholders: none; every code step shows the code.
- Types: `ListCards(cwd, status, parent_id)`, `UpdateCard(cwd, card_id, title, description, status, parent_id, clear_parent)`, `Listed.details`, `Updated.detail`, `Invalid.status`, `Cyclic(card_id, parent_id)`, `CardRepo.in_project/parents/update`, `CardService.list_cards/update`, `_check_in_project(project, card_id)` — the same names in both tasks.
<!-- task-pipeline: validated -->
