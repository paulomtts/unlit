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
