# 02.3.4 board: `block`, `unblock` and the derived `blocked` status — spec

Card `71e66cc2`, story 3 (Cards) of phase 02, fourth subtask. Built on 02.3.3 (`fc610988`, present at `c498257`).
Parent design: `docs/superpowers/specs/2026-11-28-phase-02-board-design.md` (cited as *design*, by line). Earlier
specs: `docs/superpowers/specs/02-3-1-board-add-and-5e6157c3.md` (*02.3.1*), `02-3-2-board-list-and-6aa2c0cb.md`
(*02.3.2*), `02-3-3-board-delete-a-fc610988.md` (*02.3.3*), by line. Inventory:
`docs/superpowers/specs/2026-11-28-brd-inventory.md` (*inventory*). Source ported: `/home/mtts/Code/brd` at `b2635ed`,
read-only (cited as `brd:<file>:<line>`).

## Intent

Two new board commands, one new option, and the derived status everywhere a card is shown today:

- **`unlit block CARD_ID --by ID`** records that a card of the current project is blocked by a card or an issue of
  any project, and answers the card's detail.
- **`unlit unblock CARD_ID --by ID`** removes that edge (any edge, even to an id that no longer exists) and answers
  the card's detail.
- **`unlit add ... --blocked-by ID`** (repeatable) creates the card with those blockers.
- **The derived status.** Every card detail `add`, `show`, `list`, `update`, `block` and `unblock` answer carries
  `status` as `brd` resolves it (a stored `todo` reads `blocked` when held back), `blocked_by` (the blocker ids) and
  `blockers` (one entry per blocker: kind, project, title, status, released), in one order.
- A blocker of another project is allowed; a blocker that is not found reads `not-found` and blocks; a cycle of
  blockers is refused on write and, if one is stored anyway, ends (fail closed) on read.
- Not `tree`, `next` (cards 02.3.5, 02.3.6), not `--pretty`/`--human` and its `blocked by:` line (card 02.3.7,
  `e18a73da`), not the issue commands (story 4). The rule is written for any kind of blocker (card, issue, document,
  not found); issues can already be named as blockers when they exist in the store (see "Issues and documents").

## Inherited constraints

| Constraint | Source |
|---|---|
| Stored statuses `todo, in_progress, done, merged, canceled, archived`; `blocked` derived, never stored, refused on update | design l. 127-128 |
| A `todo` card reads `blocked` when a blocker is not found, is an open issue, or is a card not released; or when its parent reads `blocked` | design l. 128-129 |
| Released: `done`, `merged`, `canceled`, `archived`, or a card with children all released | design l. 130-131 |
| Cycles refused on write, fail closed on read | design l. 131 |
| Ids are full uuid4 strings matched exactly; no prefix matching | design l. 132 |
| A command acts on the current project; a foreign id is refused with the owner's name; blocker targets may be in another project; `show` is global | design l. 138-140 |
| Edges to something forgotten read "not-found" | design l. 140-141 |
| Rewrite into the rings, not a copy; `brd`'s tests ported as scenarios; oddities ported as they are and listed | design l. 32-35, 48, 81 |
| Same JSON envelope, field names, `error.type`, exit codes; ids compared by shape | design l. 20-22, 153-157 |
| Board commands are top level (`unlit block`, `unlit unblock`) | design l. 108-110 |
| No SQL outside `adapters/`/`platform/`; working directory read in `cli/` | design l. 60-61, 120-121 |
| `BEGIN IMMEDIATE` for writes that must not interleave; schema unchanged (no migration) | design l. 113-115 |
| No loosening, no baseline, no edit of `tests/architecture/test_rules.py` or the profile | design l. 57-59; `AGENTS.md` |
| The three gates pass with this subtask alone; it is a vertical slice | design l. 67-71; card |
| No `#` comments in `unlit/` or `tests/`; docstrings state a contract only; no new runtime dependency | design l. 65-66, 72-73; card |
| Domain rules: unit tables, one per rule; use case: one Given/When/Then table, a row per `Result` variant; adapters on a real SQLite file; commands: rendering and acceptance | design l. 161-167 |
| A `brd` scenario with no place here is listed as not ported, with the reason | design l. 168-169 |
| Story 3 carries the derived status; issues as blockers are story 4 | design l. 180-183 |
| Board failures through `refuse`, successes through `render`, both `pretty=False` | 02.3.1 l. 119-121; 02.3.2 l. 44 |
| An exception from the store propagates uncaught (no envelope) | 02.3.1 l. 378 |
| The order of detail keys: `id, kind, title, description, status, parent_id, created_at, updated_at, blocked_by, blockers, children, comments, refs, referenced_by` (+ `project` on `show`) | 02.3.1; `tests/acceptance/test_cards.py:11-12` |
| Do not push, do not run `uv tool install`, do not touch `~/.local` | card |

## Behaviour ported from `brd`

`brd:src/brd/core.py:17-116,129-140,174-229,275-295`, `brd:src/brd/views.py:21-37`, `brd:src/brd/db.py:682-713`,
`brd:src/brd/cli/cards.py:11-36,144-174`, `brd:src/brd/entities.py:17,29-31,72-79`.

### The derived status (`brd:core.py:17-73`)

`RELEASING = {done, merged, canceled, archived}`. Both functions take a `seen` set of card ids, passed **per path**
(each recursive call gets `seen ∪ {id}`, never a shared mutable set).

`resolve(c, seen)` for a card `c`:

1. `c`'s stored status is not `todo` → that stored status.
2. `c` in `seen` → `todo`.
3. `seen' = seen ∪ {c}`. For each blocker id `b` of `c`, in `blocked_by` order:
   - `b` is no entity at all (never existed, deleted, its project forgotten) → `blocked`;
   - `b` is an issue whose status is `open` → `blocked`; a `closed` issue does not block;
   - `b` is a card and not `released(b, seen')` → `blocked`;
   - `b` is a document → does not block.
4. `c` has a `parent_id` naming a card, and `resolve(parent, seen') == blocked` → `blocked`. A `parent_id` that names
   no card is ignored.
5. Otherwise `todo`.

`released(c, seen)` for a card `c`:

1. `resolve(c, seen)` in `RELEASING` → true.
2. `c` in `seen` → false (fail closed: a loop through `blocked_by` or containment).
3. Otherwise: `c` has at least one child (a card, of any project, whose `parent_id` is `c`) and every child is
   `released(child, seen ∪ {c})` → true; a childless card → false.

A card's own shown status is `resolve(c, ∅)`. A container whose children are all done keeps its own status (`todo`)
and is still released for its dependents (`brd:test_core.py:763,886`).

### Blocker entries (`brd:core.py:76-116`, `brd:views.py:21-37`)

One entry per blocker id, in `blocked_by` order, keys in exactly this order: `id, kind, project, title, status,
released`.

| Blocker | `kind` | `project` | `title` | `status` | `released` |
|---|---|---|---|---|---|
| not found | `null` | `null` | `null` | `"not-found"` | `false` |
| a card | `"card"` | `{"id", "name"}` of its owner | its title | `resolve(b, ∅)` | `released(b, ∅)` |
| an issue | `"issue"` | its owner | its title | `"open"` or `"closed"` | `status != "open"` |
| a document | `"document"` | its owner | its title | `null` | `true` |

Each entry is computed with a fresh `seen` (`brd:core.py:99-100`). `blocked_by` is `[entry.id for each entry]`: both
come from one read, so they are always in the same order.

### The order of `blocked_by` — a decision

The card and the inventory (l. 76) say "insertion order". `brd` does not do that: `brd:db.py:702-706` selects
`blocks_on_id FROM blocked_by WHERE card_id = ?` with no `ORDER BY`, and SQLite answers it from the covering primary
key index `(card_id, blocks_on_id)`. Checked on `brd`'s own schema while writing this spec: edges inserted `zz, aa, mm`
read back `aa, mm, zz` (`EXPLAIN QUERY PLAN`: `USING COVERING INDEX sqlite_autoindex_blocked_by_1`). `brd`'s tests
compare with `sorted()` (`brd:test_cli.py:967,1026,1089`, `brd:test_core.py:924-927`).

**This spec requires `blocked_by` ascending by blocker id** (plain string order, `ORDER BY blocks_on_id`), which is
what `brd` answers, made explicit so it does not depend on the query planner. The design's "same output"
(design l. 17-22, 57) outranks the card's wording; flagged for the maintainer. Tests pin it with ids whose string order
differs from their insertion order.

### Block-cycle check (`brd:core.py:129-140`)

`blocking card_id on blocker_id` closes a cycle when a depth-first walk from `blocker_id` over `blocked_by` edges only
(not containment), across all projects, with a visited set, reaches `card_id`. An id that is no entity, or has no
edges, is a dead end. Blocking a card on itself is a cycle. A stored cycle elsewhere does not hang the walk.

### `block` — checks in exactly this order (`brd:cli/cards.py:144-159`, `brd:core.py:166-180,275-288`)

Every check precedes the write; a refusal writes nothing.

1. **The current project** of `Path.cwd().resolve()` (02.3.1's rule). None: `ProjectNotFoundError`,
   ``f"no registered project at or above {start}; run `unlit init` there"``.
2. **The card exists** (any project): else `CardNotFoundError`, exactly `f"no card with id {CARD_ID}"` (`update`'s
   message, not `show`'s).
3. **The card is this project's**: else `CardNotFoundError`, exactly
   `f"no card with id {CARD_ID} in this project; it belongs to project {owner.name} ({owner.id})"`.
4. **The blocker exists**, any project, any kind: else `CardNotFoundError`, exactly
   `f"no card or issue with id {BY}"` (`brd:test_project_scope.py:300-302`).
5. **The blocker's kind** is `card` or `issue`: else (a document) `InvalidBlockerError`, exactly
   `f"a {kind} can't block a card; only cards and issues can"` (`brd:test_project_scope.py:325-332`).
6. **No cycle**: else `CycleError`, exactly `f"blocking {CARD_ID} on {BY} would create a cycle"`
   (`brd:test_project_scope.py:335-339,387-396`).
7. **Write** the edge `(CARD_ID, BY)`. The card's `updated_at` is **not** changed. A repeated edge (the pair is already
   stored) is not checked: the store's primary key refuses it and `sqlite3.IntegrityError` propagates uncaught, as in
   `brd` (`brd:test_project_scope.py:342-348`): Typer reports the exception, exit 1, no envelope, nothing written.
8. **Answer** `{"ok": true, "data": <card detail>}` (no `project` key), one line, exit 0.

### `unblock` (`brd:cli/cards.py:162-174`, `brd:core.py:291-295`)

Checks 1-3 of `block`, with the same messages. The `--by` id is **not** validated: the edge `(CARD_ID, BY)` is deleted
if stored, whatever `BY` is (an id that is not found, of any project, a document); an edge that is not stored is a
silent success. `updated_at` is not changed. Answer: the card's detail, exit 0.

### `add --blocked-by` (`brd:cli/cards.py:11-36`, `brd:core.py:195-229`)

Order: the current project; the parent (02.3.1, unchanged: `no card with id {PARENT}` / the foreign message); then
every `--blocked-by` id **in the order given**, each by checks 4-5 of `block` (the first failing one is answered); then
the card and all its edges are written in **one transaction**. No cycle check: a new card has a fresh id that no edge
can reach. A `--blocked-by` given twice: the store refuses the second edge, `sqlite3.IntegrityError` propagates
uncaught and **nothing** is written, not even the card (Decisions). The answer is the new card's detail, its status
derived (`blocked` when any blocker holds it back).

### Every card detail

`add`, `show` (of any project), `list`, `update`, `block`, `unblock` answer `status = resolve(card, ∅)`,
`blocked_by` and `blockers` as above, computed after the command's write. `list --status X` still filters on the
**stored** status (`brd:db.py:660-678`) while showing the derived one: `list --status todo` lists a blocked card and
shows it `blocked`; `list --status blocked` answers `[]` (unchanged, 02.3.2). `update --status todo` on a held-back
card answers `blocked`.

### Issues and documents

No `unlit` command creates an issue or a document yet (stories 4 and 5). When one exists in the store (seeded by
SQL in tests, or by a later story):

- `block --by <issue id>` and `add --blocked-by <issue id>` accept it, of any project, as `brd` does; the entry shows
  `open`/`closed`, an open issue blocks.
- `block --by <document id>` and `add --blocked-by <document id>` are refused with `InvalidBlockerError`.
- A stored edge to a document (only an import writes one) shows the document entry and never blocks.
- `show`/`delete` of an issue or document id still answer `CardNotFoundError` (02.3.1, 02.3.3, unchanged).

## Required outcome

Run `uv run xarch where <path>` before creating each file. Names are the spec's; the planner may refine them within
`docs/project/architecture.md` section 8.8 (Result variants one word, unions `<Verb>Result`).

### 1. Domain

- `unlit/modules/board/domain/published.py`:
  - `Blocker(id: str, kind: str | None, project: Owner | None, title: str | None, status: str | None,
    released: bool)`, frozen; docstring: one entry of a card's `blockers`, as the table above.
  - `CardDetail` gains, after `owner`, `status: str` (the derived status) and `blockers: tuple[Blocker, ...]` (in
    `blocked_by` order). Both required, no defaults; its docstring updated.
- `unlit/modules/board/domain/graph.py` (new): `Node(kind: str, title: str, owner: Owner, status: str | None,
  parent_id: str | None = None, blocked_by: tuple[str, ...] = ())`, frozen; docstring: one entity of the store as the
  status rule reads it: `kind` `card`/`issue`/`document`; `status` the card's stored status, the issue's `open`/
  `closed`, `None` for a document; `parent_id` and `blocked_by` (ascending) for a card, `None`/`()` otherwise.
  A graph is a `Mapping[str, Node]`, entity id to node.
- `unlit/modules/board/domain/errors.py`: `UnknownBlocker(blocker_id)`, `UnfitBlocker(blocker_id, kind)`,
  `BlockCycle(card_id, blocker_id)`, written as `CardNotFound` is. The strings `InvalidBlockerError` and
  `CycleError` appear only in `cli/`.

### 2. Pure rules — `unlit/modules/board/application/logic/`

Values in, no callable, no I/O (the `no-callbacks` guard covers logic):

- `derived_status.py`: `resolve_status(card_id: str, graph: Mapping[str, Node]) -> str` and
  `is_released(card_id: str, graph: Mapping[str, Node]) -> bool`, the two functions of "The derived status" started
  with an empty `seen`; children are derived from the nodes' `parent_id` (cards only). `card_id` must name a card of
  `graph`.
- `blocker_entries.py`: `blocker_entries(card_id: str, graph: Mapping[str, Node]) -> tuple[Blocker, ...]`, the table
  of "Blocker entries", one per id of `graph[card_id].blocked_by`, in that order; an id not in `graph` is the
  not-found entry.
- `block_cycle.py`: `closes_a_block_cycle(card_id: str, blocker_id: str, graph: Mapping[str, Node]) -> bool`, the
  walk of "Block-cycle check".

### 3. Port — `unlit/modules/board/application/ports/card_repo.py`

- `add(project_id, card, blocked_by: Sequence[str] = ())`: docstring extended: also stores an edge from the card to
  each id of `blocked_by`, in order, all in the same atomic step; a refused edge (a repeated id) stores nothing and
  raises.
- `graph() -> Mapping[str, Node]`: every entity of every project, as a `Node`: its kind, title, owner, status; a card's
  `parent_id` and its `blocked_by` ids ascending (an edge to an id that is no entity is kept). Reads only.
- `block(card_id: str, blocker_id: str) -> None`: store the edge; a stored pair refuses, stores nothing, and raises.
- `unblock(card_id: str, blocker_id: str) -> None`: delete the edge if it is stored; nothing otherwise.

### 4. Service — `unlit/modules/board/application/services/card_service.py`

- `add(cwd, title, description, parent_id, blocked_by: Sequence[str]) -> CardDetail`: project; parent check
  (unchanged); `graph = self._repo.graph()`; for each id in order: not a key → `UnknownBlocker(id)`; kind not `card`
  or `issue` → `UnfitBlocker(id, kind)`; then build the card (unchanged) and `self._repo.add(project.id, card,
  blocked_by)`; answer its detail.
- `block(cwd, card_id, blocker_id) -> CardDetail`: `_project`; `_check_in_project(project, card_id)`; graph; unknown →
  `UnknownBlocker`; unfit → `UnfitBlocker`; `closes_a_block_cycle` → `BlockCycle(card_id, blocker_id)`;
  `self._repo.block(card_id, blocker_id)`; answer the detail (owner `project`).
- `unblock(cwd, card_id, blocker_id) -> CardDetail`: `_project`; `_check_in_project`; `self._repo.unblock(...)`;
  answer the detail.
- `show`, `list_cards`, `update` build their details with the derived status and blockers; `list_cards` reads the
  graph **once** for all its cards.
- One private helper builds a `CardDetail(card, children, owner, resolve_status(card.id, graph),
  blocker_entries(card.id, graph))` from a graph read **after** the write.

### 5. Contract — `unlit/modules/board/contract/`

- `commands.py`: `AddCard` gains `blocked_by: tuple[str, ...]` (last field, required); `BlockCard(cwd: Path,
  card_id: str, blocker_id: str)`; `UnblockCard(cwd: Path, card_id: str, blocker_id: str)`.
- `results.py`: `Added(detail: CardDetail)` (was `Added(card)`); `Blocked(detail)`, `Unblocked(detail)`,
  `Unknown(blocker_id: str)`, `Unfit(kind: str)`, `Looped(card_id: str, blocker_id: str)`;
  `AddCardResult = Added | Outside | Missing | Foreign | Unknown | Unfit`;
  `BlockCardResult = Blocked | Outside | Missing | Foreign | Unknown | Unfit | Looped`;
  `UnblockCardResult = Unblocked | Outside | Missing | Foreign`. `Cyclic` stays the parent cycle.
- `__init__.py`: the new names and `Blocker` in `__all__`.

### 6. Controller — `unlit/modules/board/application/controller.py`

`add` also maps `UnknownBlocker` → `Unknown(e.blocker_id)`, `UnfitBlocker` → `Unfit(e.kind)`, and answers
`Added(detail)`. `block(cmd: BlockCard) -> BlockCardResult`: `NoCurrentProject` → `Outside`; `CardNotFound` →
`Missing`; `CardInOtherProject` → `Foreign`; `UnknownBlocker` → `Unknown`; `UnfitBlocker` → `Unfit`; `BlockCycle` →
`Looped(e.card_id, e.blocker_id)`; else `Blocked(detail)`. `unblock(cmd: UnblockCard) -> UnblockCardResult`: the first
three, else `Unblocked(detail)`. Store exceptions are not caught.

### 7. Adapter — `unlit/modules/board/adapters/db_card_repo.py`

- `add`: inside its existing `BEGIN IMMEDIATE` transaction, after the two rows, `INSERT INTO blocked_by (card_id,
  blocks_on_id) VALUES (?, ?)` per id in order; any failure rolls back all and propagates.
- `graph`: one connection; entities joined to `projects` (owner) and left-joined to `cards`, `issues`, `documents`
  (title, status, `parent_id`); `SELECT card_id, blocks_on_id FROM blocked_by ORDER BY card_id, blocks_on_id`.
- `block`: `BEGIN IMMEDIATE`, the insert, commit; rollback and propagate on failure. `unblock`: `DELETE FROM blocked_by
  WHERE card_id = ? AND blocks_on_id = ?`, commit. Parameters always bound.

### 8. CLI — `unlit/cli/commands/board.py`

- Constants: `_BlockedBy = typer.Option([], "--blocked-by", help="Id of a card this one is blocked by (repeatable).")`;
  `_BlockedId = typer.Argument(..., metavar="CARD_ID", help="Id of the card to block.")`;
  `_By = typer.Option(..., "--by", help="Id of the card or issue blocking it; it may belong to another project.")`;
  `_UnblockedId = typer.Argument(..., metavar="CARD_ID", help="Id of the card to unblock.")`;
  `_UnblockBy = typer.Option(..., "--by", help="Id of the blocker to remove.")` (`brd:cli/cards.py:18-20,146-149,164-166`).
- `add` gains `blocked_by: list[str] = _BlockedBy`, sent as `tuple(blocked_by)`; renders `Added(detail)` as the
  detail; `Unknown(b)` → `CardNotFoundError`, `no card or issue with id {b}`; `Unfit(kind)` → `InvalidBlockerError`,
  `a {kind} can't block a card; only cards and issues can`.
- `block(ctx, card_id: str = _BlockedId, by: str = _By)`, docstring
  `Mark a card as blocked by another card or an open issue.`; sends `BlockCard(Path.cwd().resolve(), card_id, by)`.
  `Blocked(detail)` → the detail; `Outside` → at-or-above; `Missing(i)` → `CardNotFoundError`, `no card with id {i}`;
  `Foreign` → the foreign message; `Unknown`, `Unfit` as in `add`; `Looped(c, b)` → `CycleError`,
  `blocking {c} on {b} would create a cycle`.
- `unblock(ctx, card_id: str = _UnblockedId, by: str = _UnblockBy)`, docstring `Remove a blocked-by relationship.`;
  `Unblocked(detail)` → the detail; `Outside`, `Missing`, `Foreign` as in `block`.
- `_detail(detail: CardDetail)` (the signature may change) renders `status` from `detail.status`, `blocked_by` as
  `[b.id for b in detail.blockers]`, `blockers` as a list of `{"id", "kind", "project", "title", "status",
  "released"}` in that key order, `project` being `{"id", "name"}` or `None`. `show` adds `project` last, unchanged.
- `register` adds `add, show, list, update, delete, block, unblock` in that order (`brd`'s); its docstring names all
  seven.
- If `no-duplicates` reports the repeated refusal arms, share them through private helpers in this file.

### 9. Test support

- `tests/fakes/fake_card_repo.py`: holds edges `(card_id, blocker_id)` and non-card entities; constructor gains
  `edges: Iterable[tuple[str, str]] = ()` and `others: Iterable[tuple[str, str, str, str, str | None]] = ()`
  (`project_id, entity_id, kind, title, status`); `add` stores the edges (a repeated pair raises `ValueError`, nothing
  stored); `block` (same refusal), `unblock`, `graph` (as the port says, `blocked_by` sorted), `owner` answers for
  others too; `delete` also drops edges pointing at or from a deleted card.
- `tests/modules/board/application/helpers.py`: `controller()` gains `edges` and `others`, passed to the fake.
- `tests/modules/board/builders.py`: `I1_ID`, `I2_ID` (issues), `D1_ID` (a document), `GHOST` (an id never stored), and
  any more card ids needed; uuid4 shaped; no change to `a_card`.
- Existing tests that build `CardDetail` or `Added(card)` (`test_add_card.py`, `test_show_card.py`,
  `test_list_cards.py`, `test_update_card.py`, `test_delete_card.py`, `tests/cli/commands/test_board.py`) are updated
  to the new shapes, their rows otherwise unchanged; `AddCard(...)` gains `()`.
- `tests/modules/board/adapters/test_db_card_repo.py`: the fixture's migration adds `DOCUMENTS`.
- No change to `bootstrap/app.py`, `cli/dependencies.py`, `tests/cli/conftest.py`, the schema or migrations.

## Tests

Tables use `pytest.mark.parametrize(..., [pytest.param(..., id="...")])`; `brd` origins go in ids, never in `#`
comments; no branches in a test body.

**Notation for the unit tables.** Ids are short strings (`a`, `b`, `s`, `s1`…). `x` is a `todo` card of `HOME`;
`x:done` gives its stored status; `x<p` means x's parent is `p`; `x⟂b` means x is blocked by `b`; `i:open`/`i:closed`
an issue; `doc` a document; `ghost` appears only as a blocker, never as a node; `F:` before a node puts it in `AWAY`.

**unit — `tests/modules/board/application/logic/test_derived_status.py`.** Reason: a pure rule, one table each for
`resolve_status` and `is_released` (design l. 161).

`resolve_status`:

| id (with `brd` origin) | graph | card | then |
|---|---|---|---|
| no blockers (`test_core.py:29`) | `c` | `c` | `todo` |
| a todo blocker (`:35`) | `c⟂b`, `b` | `c` | `blocked` |
| a done / merged / canceled / archived blocker (`:43,665`), 4 rows | `c⟂b`, `b:<s>` | `c` | `todo` |
| a transitively blocked blocker (`:51`) | `c⟂b`, `b⟂a`, `a`, `a⟂z`, `z` | `c` | `blocked` |
| in_progress ignores blockers (`:61`) | `c:in_progress⟂b`, `b` | `c` | `in_progress` |
| each stored non-todo status is kept (done, merged, canceled, archived) | `c:<s>⟂ghost` | `c` | `<s>` |
| child of a blocked parent (`:69`) | `p⟂b`, `b`, `c<p` | `c` | `blocked` |
| grandchild of a blocked grandparent (`:79`) | `g⟂b`, `b`, `p<g`, `c<p` | `c` | `blocked` |
| child of an unblocked parent (`:90`) | `p`, `c<p` | `c` | `todo` |
| child of an in_progress parent that has blockers (`:98`) | `p:in_progress⟂b`, `b`, `c<p` | `c` | `todo` |
| an in_progress child of a blocked parent (`:106`) | `p⟂b`, `b`, `c:in_progress<p` | `c` | `in_progress` |
| a parent that is no node is ignored | `c<missing` | `c` | `todo` |
| a not-found blocker (`:161`) | `c⟂ghost` | `c` | `blocked` |
| not-found wins over released ones (`:167`) | `c⟂d`, `c⟂i`, `c⟂ghost`, `d:done`, `i:closed` | `c` | `blocked` |
| the same without the ghost (`:174`) | `c⟂d`, `c⟂i`, `d:done`, `i:closed` | `c` | `todo` |
| a not-found blocker on the parent (`:180`) | `p⟂ghost`, `c<p` | `c` | `blocked` |
| a done card with a not-found blocker releases (`:191`) | `x:done⟂ghost`, `y⟂x` | `y` | `todo` |
| a stored cycle ends blocked (`:233`) | `a⟂b`, `b⟂a` | `a` | `blocked` |
| a stored cycle with a ghost, both ends (`:198`), 2 rows | `a⟂b`, `b⟂a`, `a⟂ghost` | `a` / `b` | `blocked` |
| an open issue (`test_core.py:916`, `test_project_scope.py:363`) | `c⟂i`, `i:open` | `c` | `blocked` |
| a closed issue | `c⟂i`, `i:closed` | `c` | `todo` |
| a document never blocks (`:953`) | `c⟂doc` | `c` | `todo` |
| a foreign blocker counts as a local one (`test_project_scope.py:351`) | `c⟂F:f`, `F:f` | `c` | `blocked` |
| a story whose children all release (`:700`) | `s`, `s1:done<s`, `s2:merged<s`, `s3:canceled<s`, `s4:archived<s`, `d⟂s` | `d` | `todo` |
| a story with one todo child (`:707`) | the same plus `s5<s` | `d` | `blocked` |
| a story with an in_progress child (`:714`) | `s`, `s1:done<s`, `s2:in_progress<s`, `d⟂s` | `d` | `blocked` |
| a story with a blocked child (`:721`) | `s`, `s1:done<s`, `s2<s`, `s2⟂i`, `i:open`, `d⟂s` | `d` | `blocked` |
| a milestone with an unfinished story (`:735`) | `m`, `s1<m`, `s1a:done<s1`, `s2<m`, `s2a:done<s2`, `s2b<s2`, `d⟂m` | `d` | `blocked` |
| the same milestone once it finishes (`:747`) | as above with `s2b:done` | `d` | `todo` |
| a done story with a todo child releases its milestone (`:751`) | `m`, `s1:done<m`, `s1a<s1`, `s2<m`, `s2a:done<s2`, `d⟂m` | `d` | `todo` |
| a container keeps its own status (`:763`) | `s`, `s1:done<s`, `s2:done<s` | `s` | `todo` |
| a childless todo blocker blocks (`:770`) | `b`, `d⟂b` | `d` | `blocked` |
| an in_progress container with done children releases (`:777`) | `s:in_progress`, `s1:done<s`, `d⟂s` | `d` | `todo` |
| a blocked container with done children releases (`:784`) | `x`, `s⟂x`, `s1:done<s`, `d⟂s` | `d` | `todo` |
| ... and itself reads blocked (`:790`) | the same | `s` | `blocked` |
| a done container with a todo child releases (`:794`) | `s:done`, `s1<s`, `d⟂s` | `d` | `todo` |
| a child blocked by its own container ends blocked (`:801`) | `s`, `s1:done<s`, `s2<s`, `s2⟂s` | `s2` | `blocked` |
| a container's child blocked by the container's dependent, 2 rows (`:808`) | `s`, `s1<s`, `a⟂s`, `s1⟂a` | `a` / `s1` | `blocked` |
| a stored parent cycle ends (`:832`) | `p<q`, `q<p`, `d⟂p` | `d` | `blocked` |
| a foreign container releases when all its children do (`test_project_scope.py:374`) | `F:s`, `F:s1:done<s`, `F:s2:canceled<s`, `c⟂s` | `c` | `todo` |

`is_released`: `done`, `merged`, `canceled`, `archived` → true (4 rows); `in_progress` childless → false; `todo`
childless → false; `todo` with children all done → true; with one in_progress child → false; `in_progress` with all
children released → true; a `todo` card held by a todo blocker, children all done → true; a card in a stored blocking
cycle (`a⟂b`, `b⟂a`, card `a`) → false; a stored parent cycle `p<q`, `q<p` (card `p`) → false.

**unit — `tests/modules/board/application/logic/test_blocker_entries.py`.** Reason: a pure rule, one table
(design l. 161); the expected value is the full `tuple[Blocker, ...]`.

| id (`brd:test_core.py`) | graph | card | then |
|---|---|---|---|
| no blockers | `c` | `c` | `()` |
| a todo card of this project (`:877`) | `c⟂b`, `b` (title `B`) | `c` | `(Blocker(b, card, HOME, B, todo, False),)` |
| a done card (`:882`) | `c⟂b`, `b:done` | `c` | `(… done, True)` |
| a container whose children finished: own status todo, released (`:886`) | `c⟂s`, `s1:done<s`, `s2:merged<s` | `c` | `(s, card, HOME, …, todo, True)` |
| a milestone whose stories released (`:894`) | `c⟂m`, `s<m`, `s1:done<s`, `s2:canceled<m` | `c` | `(m, …, todo, True)` |
| ... until one story gains a todo child (`:902`) | the same plus `s3<s` | `c` | `(m, …, todo, False)` |
| a blocked card shows its resolved status (`:908`) | `c⟂b`, `b⟂i`, `i:open` | `c` | `(b, …, blocked, False)` |
| an open and a closed issue, in `blocked_by` order (`:916`) | `c⟂i1`, `c⟂i2` with `blocked_by=("i1", "i2")`; `i1:open` (`Open one`), `i2:closed` (`Closed one`) | `c` | `(Blocker(i1, issue, HOME, Open one, open, False), Blocker(i2, issue, HOME, Closed one, closed, True))` |
| a not-found id (`:930`) | `c⟂ghost` | `c` | `(Blocker(ghost, None, None, None, not-found, False),)` |
| a foreign card names its project (`:944`) | `c⟂f`, `F:f` | `c` | `(f, card, AWAY, …, todo, False)` |
| a document (`:953`) | `c⟂doc` (title `Notes`) | `c` | `(doc, document, HOME, Notes, None, True)` |
| a stored cycle ends (`:961`) | `a⟂b`, `b⟂a` | `a` | `(b, card, HOME, b, blocked, False)` |
| the order is `blocked_by`'s as given in the node | `c⟂z`, `c⟂a` with `blocked_by=("a", "z")` | `c` | entries `a`, `z` |

**unit — `tests/modules/board/application/logic/test_block_cycle.py`.** Reason: a pure rule, one table.

| id (`brd:test_core.py`, `test_project_scope.py`) | graph | `(card, blocker)` | then |
|---|---|---|---|
| direct (`:135`) | `a⟂b`, `b` | `(b, a)` | true |
| indirect (`:142`) | `a⟂b`, `b⟂c`, `c` | `(c, a)` | true |
| unrelated (`:151`) | `a`, `b`, `c⟂b` | `(a, b)` | false |
| itself (`test_project_scope.py:335`) | `a` | `(a, a)` | true |
| a not-found id is a dead end (`:208`) | `a⟂ghost`, `b` | `(b, a)` | false |
| ... unless it is the card (`:214`) | `a⟂ghost` | `(ghost, a)` | true |
| a stored cycle elsewhere ends (`:247`) | `a`, `b⟂c`, `c⟂b` | `(a, b)` | false |
| through another project (`test_project_scope.py:387`) | `p1⟂F:q1`, `F:q1⟂p2`, `p2` | `(q1, p1)` | true |
| through another project, longer (`:393`) | the same | `(p2, p1)` | true |
| containment is not followed | `c<a`, `a` | `(a, c)` | false |

**integration — `tests/modules/board/application/test_block_card.py`.** Reason: `BlockCardResult`'s table through the
real controller and service with fakes (design l. 162-163). Module docstring states the use case. Cards `C1`, `C2`,
`K2` of `HOME`, `F1` of `AWAY`, an issue `I1` of `AWAY`, a document `D1` of `AWAY`; the expected `Blocked(detail)`
is written out in full (card unchanged, `updated_at` included, children, owner `HOME`, status, blockers).

| id | given | when `BlockCard(cwd, card, by)` | then |
|---|---|---|---|
| by a todo card (`brd:test_core.py:309`, `test_cli.py:579`) | C1, C2 | `(C1, C2)` | `Blocked`, status `blocked`, one entry `C2 todo False` |
| by a done card (`brd:test_cli.py:1104`) | C1, C2 done | `(C1, C2)` | `Blocked`, status `todo`, entry `done True` |
| by a card of another project (`brd:test_cli.py:963`, `test_project_scope.py:313`) | C1, F1 | `(C1, F1)` | `Blocked`, `blocked`, entry project `AWAY` |
| by an open issue of another project (`test_project_scope.py:313`) | C1, I1 open | `(C1, I1)` | `Blocked`, `blocked`, entry `issue open False` |
| by a closed issue | C1, I1 closed | `(C1, I1)` | `Blocked`, `todo`, entry `closed True` |
| a second blocker, ascending order | C1, C2, K2, edge `C1⟂K2` | `(C1, C2)` | entries `C2` then `K2` (`c2…` < `f2…`) |
| a card with children keeps them | C1, its child K2, C2 | `(C1, C2)` | detail children `(K2,)` |
| outside every project, before any other check | `current=None` | `(UNKNOWN, UNKNOWN)` | `Outside` |
| an unknown card (`brd:test_core.py:433`) | C2 | `(UNKNOWN, C2)` | `Missing(UNKNOWN)` |
| an unknown card before an unknown blocker | — | `(UNKNOWN, GHOST)` | `Missing(UNKNOWN)` |
| a card of another project (`brd:test_cli.py:956`) | F1, C1 | `(F1, C1)` | `Foreign(F1, AWAY)` |
| a foreign card before an unknown blocker | F1 | `(F1, GHOST)` | `Foreign(F1, AWAY)` |
| an unknown blocker (`brd:test_core.py:439`, `test_project_scope.py:300`) | C1 | `(C1, GHOST)` | `Unknown(GHOST)` |
| a blocker is matched exactly | C1, C2 | `(C1, C2[:8])` | `Unknown(C2[:8])` |
| a document cannot block (`test_project_scope.py:294,325`) | C1, D1 | `(C1, D1)` | `Unfit("document")` |
| a direct cycle (`brd:test_core.py:316`, `test_cli.py:592`) | C1, C2, edge `C2⟂C1` | `(C1, C2)` | `Looped(C1, C2)` |
| itself (`test_project_scope.py:335`) | C1 | `(C1, C1)` | `Looped(C1, C1)` |
| a cycle through another project (`test_project_scope.py:387`) | C1, F1, C2, edges `C1⟂F1`, `F1⟂C2` | `(C2, C1)` | `Looped(C2, C1)` |

Beside it: a table over the refusing rows that reach the cards (`Missing`, `Foreign`, `Unknown`, `Unfit`, `Looped`;
columns not named `given, when, then`): `show` of a stored card the row names (for `Missing`, `C2`) answers the same
before and after the refusal (`brd:test_project_scope.py:325-339`). And: after `Blocked`, `show` of the card answers
`Shown` of the same detail, and the card's `updated_at` is the stored one, not the clock's.

**integration — `tests/modules/board/application/test_unblock_card.py`.** Reason: `UnblockCardResult`'s table.

| id | given | when `UnblockCard(cwd, card, by)` | then |
|---|---|---|---|
| removes the edge (`brd:test_core.py:324`, `test_cli.py:579`) | C1, C2, edge `C1⟂C2` | `(C1, C2)` | `Unblocked`, `todo`, no blockers |
| removes one of two | C1, C2, K2, edges to both | `(C1, C2)` | entries `K2` only, `blocked` |
| removes a not-found edge (`brd:test_core.py:222`) | C1, edge `C1⟂GHOST` | `(C1, GHOST)` | `Unblocked`, `todo` |
| an edge that is not stored is a silent success | C1, C2 | `(C1, C2)` | `Unblocked`, `todo` |
| the blocker is not validated | C1 | `(C1, "nope")` | `Unblocked` |
| a foreign blocker's edge (`brd:test_cli.py:1020`) | C1, F1, edge `C1⟂F1` | `(C1, F1)` | `Unblocked`, `todo` |
| outside every project | `current=None` | `(C1, C2)` | `Outside` |
| an unknown card (`brd:test_core.py:445`) | — | `(UNKNOWN, C2)` | `Missing(UNKNOWN)` |
| a card of another project (`brd:test_cli.py:956`) | F1, edge `F1⟂C1` | `(F1, C1)` | `Foreign(F1, AWAY)` |

Beside it: after the `Foreign` refusal, `show F1` still lists `C1`.

**integration — `test_add_card.py`** (extended; `AddCard` gains `blocked_by`). New rows:

| id | given | when `blocked_by` | then |
|---|---|---|---|
| a todo card blocks it (`brd:test_cli.py:369`, `test_core.py:263`) | C2 | `(C2,)` | `Added`, `blocked`, entry `C2` |
| several, shown ascending | C2, K2 | `(K2, C2)` | entries `C2`, `K2` |
| a foreign card and an open issue (`test_project_scope.py:319`) | F1, I1 | `(F1, I1)` | `blocked`, both entries with `AWAY` |
| an unknown blocker (`brd:test_cli.py:382`, `test_core.py:277`) | — | `(GHOST,)` | `Unknown(GHOST)` |
| the first bad blocker is named | C2, D1 | `(C2, GHOST, D1)` | `Unknown(GHOST)` |
| a document (`test_project_scope.py:325`) | D1 | `(D1,)` | `Unfit("document")` |
| the parent is checked before the blockers | — | parent `UNKNOWN`, `(GHOST,)` | `Missing(UNKNOWN)` |
| no blockers | — | `()` | `Added`, `todo`, `()` (the existing rows) |

And `test_a_refused_card_is_not_stored` gains the `Unknown` and `Unfit` cases.

**integration — `test_show_card.py`, `test_list_cards.py`, `test_update_card.py`** (extended):
- show: a card blocked by `GHOST` → `blocked`, the not-found entry (`brd:test_cli.py:1128`); a foreign card shows its
  own blockers (`brd:test_cli.py:963`); a child of a blocked parent shows `blocked`.
- list: a blocked card listed with its derived status and entries (`brd:test_cli.py:1077`); `status="todo"` lists the
  blocked card (stored `todo`) showing `blocked`; one graph serves every card (the rows say so by result only).
- update: blockers kept after a title change (`brd:test_cli.py:1094`); `status="todo"` on a blocked card answers
  `blocked`; `status="done"` on it answers `done`.

**unit (adapter) — `tests/modules/board/adapters/test_db_card_repo.py`.** Reason: the new SQL on a real SQLite file
in `tmp_path` (design l. 164). Rows seeded by plain SQL where no method writes them.
- `graph()` holds every entity of both projects with kind, title, owner, status; a card's `parent_id`; an issue's
  `open`/`closed`; a document with its title and a `None` status.
- `blocked_by` is ascending: edges inserted `zz…`, `aa…`, `mm…` (uuid4-shaped ids whose order differs from
  insertion) read back ascending; a dangling target is kept in `blocked_by` and is not a key.
- `add(HOME.id, card, (b2, b1))` stores both edges; `add` with a repeated id raises `sqlite3.IntegrityError` and
  stores neither the card nor any edge; `add` with no `blocked_by` behaves as before.
- `block` stores the edge (`brd:test_db.py:624`); a repeated `block` raises `sqlite3.IntegrityError` and one row remains;
  `block` does not change the card's `updated_at`.
- `unblock` removes the edge (`brd:test_db.py:631`); an edge not stored is no error; other edges are kept.
- after `block`/`unblock` a plain `sqlite3` connection sees the change (committed); a failed `block` leaves no lock.

**rendering — `tests/cli/commands/test_board.py`.** Reason: what each `Result` shows,
`Mock(spec=BoardController)`; output only, never an exit code (02.3.1 l. 321-325).
- a detail with blockers: one line, `blocked_by` the entries' ids in order, `blockers` exactly
  `[{"id", "kind", "project": {"id", "name"}, "title", "status", "released"}, …]` in key order; a not-found entry
  renders `"kind": null, "project": null, "title": null, "status": "not-found", "released": false`; `status` is the
  detail's, not the card's stored one. For `Added`, `Shown` (with `project` last), `Listed`, `Updated`, `Blocked`,
  `Unblocked`.
- `Unknown("nope")` → `CardNotFoundError`, `no card or issue with id nope`; `Unfit("document")` →
  `InvalidBlockerError`, `a document can't block a card; only cards and issues can`; `Looped("a", "b")` →
  `CycleError`, `blocking a on b would create a cycle`; `Missing("x")` from `block`/`unblock` → `no card with id x`;
  `Outside`, `Foreign` as for `update`. `Unknown`, `Unfit` from `add` the same.
- the sent command: `block X --by Y` → `BlockCard(Path.cwd().resolve(), "X", "Y")`; `unblock X --by Y` →
  `UnblockCard(…)`; `add --title t` → `AddCard(…, ())`; `add --title t --blocked-by b --blocked-by a` →
  `AddCard(…, ("b", "a"))` (order kept on the way in).
- `block X` / `unblock X` without `--by`, and either without `CARD_ID`: the controller is not called; output names
  the missing option or argument.
- `--help` of `block`, `unblock` show the docstrings and the option/argument help of "CLI"; `add --help` shows
  `Id of a card this one is blocked by (repeatable).` (`_plain`).

**acceptance — `tests/acceptance/test_cards.py`.** Reason: the commands end to end through the real wiring on a
temporary store (design l. 89, 165-167); each test asserts the exit code and the parsed envelope.
- `add B`; `add A --blocked-by B` exits 0, `blocked_by == [B]`, `status == "blocked"`, `blockers` the full entry with
  `home` (`brd:test_cli.py:369`).
- `add --blocked-by nope` exits 1, exactly `{"type": "CardNotFoundError", "message": "no card or issue with id nope"}`,
  and no card is stored (`:382`).
- `block A --by B` exits 0, keys `KEYS`, `blocked_by == [B]`; `show A` reads `blocked`; `unblock A --by B` exits 0;
  `show A` reads `todo` and `blocked_by == []` (`:579`). `updated_at` of A is unchanged by both.
- `block A --by B` then `block B --by A` exits 1, exactly `CycleError`, `blocking <B> on <A> would create a cycle`
  (`:592`); `block A --by A` the same with `A`, `A`.
- order: three cards; with ids taken from the answers, `block X --by` each of the other two; `blocked_by` equals the
  two ids sorted ascending and `blockers` follows it, in `block`, `show`, `list`, `update` answers alike
  (`brd:test_cli.py:1077`).
- two projects `home` and `away`, a card `F` in `away`: from `home`, `block mine --by F` exits 0 with the `away`
  entry; `add t --blocked-by F` the same; `block F --by mine` and `unblock F --by mine` exit 1 with the foreign
  message, and `show F` still has `blocked_by == []` (`:956-978`). `update F` in `away` to `done` (from `away`'s
  folder): `show mine` reads `todo`, entry `done`, `released: true` (`:1104`).
- an issue and a document of `away` seeded by plain SQL (`entities` and `issues`/`documents` rows): `block mine --by
  <issue>` exits 0, `blocked`, entry `issue`, `open`, `false`; setting the issue `closed` by SQL makes `show mine`
  read `todo`, entry `closed`, `true` (`brd:test_project_scope.py:366`); `block mine --by <document>` exits 1,
  `InvalidBlockerError`, exactly the message; a `blocked_by` row to the document seeded by SQL shows the document
  entry (`status: null`, `released: true`) and `todo` (`brd:test_cli.py:1002`).
- a `blocked_by` row to an id never stored, seeded by SQL: `show`, `list` read `blocked` with the not-found entry;
  `unblock mine --by <that id>` exits 0 and reads `todo` (`brd:test_core.py:222`).
- forget: `home` and `away`, `block mine --by theirs` (theirs in `away`), `forget --project <away id>`: `show mine`
  reads `blocked`, `blocked_by == [theirs]`, the not-found entry; `list` answers `[(mine, "blocked")]`
  (`brd:test_cli.py:1128`, its `show`/`list` half).
- a repeated `block A --by B` exits 1, `result.exception` is a `sqlite3.IntegrityError`, standard output has no
  envelope, and exactly one `blocked_by` row remains (`brd:test_project_scope.py:342`).
- `add t --blocked-by B --blocked-by B` exits 1 the same way, and no card titled `t` is stored (Decisions).
- `list --status todo` lists a blocked card showing `blocked`.
- from a folder outside every project, `block x --by y` and `unblock x --by y` exit 1, `ProjectNotFoundError`,
  at-or-above message (`brd:test_cli.py:395-413`).
- `block <id>` without `--by` exits 2; `unblock` without arguments exits 2.

### Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all clean with this change alone.

## Error paths

| Condition | Required behaviour |
|---|---|
| outside every registered root (`add`, `block`, `unblock`) | `ProjectNotFoundError`, at-or-above message, exit 1, nothing written (checked first) |
| `block`/`unblock`: no card `CARD_ID` (incl. prefix, an issue or document id) | `CardNotFoundError`, `no card with id {ID}`, exit 1, nothing written |
| `block`/`unblock`: a card of another project | `CardNotFoundError`, the foreign message, exit 1, nothing written |
| `block --by` / `add --blocked-by`: no entity with that id | `CardNotFoundError`, `no card or issue with id {ID}`, exit 1, nothing written |
| `block --by` / `add --blocked-by`: a document | `InvalidBlockerError`, `a document can't block a card; only cards and issues can`, exit 1 |
| `block`: a cycle, self included | `CycleError`, `blocking {CARD} on {BY} would create a cycle`, exit 1 |
| `block`: the edge is already stored; `add`: a `--blocked-by` given twice | `sqlite3.IntegrityError` uncaught, exit 1, no envelope, nothing written (as `brd`; for `add`, see Decisions) |
| `unblock`: the edge is not stored, or `--by` names nothing | ok, the detail |
| a stored blocking or parent cycle | the read ends and the cycle releases nothing (fail closed): `todo` cards of a blocking cycle, and cards blocked by a card of either kind of cycle, read `blocked`; cards of a parent cycle with no blockers keep reading `todo` (as `brd`) |
| a blocker id that is no entity (its project forgotten, or never stored) | reads `not-found`, blocks, `unblock` removes it (`unlit delete` of a blocker removes the edges to it, 02.3.3, unchanged) |
| without `--by` or `CARD_ID`; an unknown option (`--pretty`, `--human` included) | Typer usage error, exit 2, not an envelope |

## Decisions recorded

- **`blocked_by` ascending by blocker id**, `brd`'s actual output, not the "insertion order" the card and inventory
  state (see "The order of `blocked_by`"). Flagged.
- **`add --blocked-by` is all or nothing.** `brd` commits the card, then each edge (`brd:db.py:689`), so a repeated
  `--blocked-by` leaves the card and its first edge stored before the `IntegrityError`. Here the card and its edges
  are one transaction: the same error, nothing stored. Successful output is identical. (02.3.3 made the same choice
  for `delete`.)
- **No cycle check on `add`**: `brd` runs it (`brd:core.py:223-225`) but a new id cannot be reached by any edge.
- **A repeated `block` stays an uncaught `IntegrityError`**, a `brd` oddity ported as it is (design l. 48).
- **The rule reads one snapshot of the whole store** (`CardRepo.graph()`), since blockers, their parents and children
  span projects and the logic ring may take no lookup callable. The shown details come from one read per command
  (`list` included); `add` and `block` read it once more before the write, for their checks. The store is one person's
  boards. A narrower read (the closure from the shown cards) can replace it later behind the same port.
- **Issues are accepted as blockers now**, as `brd`, though no command creates one until story 4: the check is by
  kind, and refusing them would need a message `brd` never gives.
- **Check and write are not one transaction** (02.3.2 l. 417-418, 02.3.3): a concurrent `block` could pass the cycle
  check on a stale graph. As `brd`.

## Not ported, with the reason

- `tree`, `next` assertions in the scenarios used (`brd:test_cli.py:974-978,1093-1101,1114,1128`,
  `test_project_scope.py:351-385`, `brd:test_core.py:450-575,818,968-988`): cards 02.3.5 and 02.3.6.
- `--pretty`/`--human` text, the `blocked by:` line included (`brd:test_cli.py:980-1075`, `brd:pretty.py:33-42`):
  card 02.3.7.
- `issue open --blocks`, `issue close/reopen` (`brd:test_cli.py:1119`, `test_project_scope.py:363-372,399`,
  `test_master.py:780-845`'s issue halves): story 4; issue status changes are seeded by SQL here instead.
- `ref add` and the `refs` assertion of `brd:test_cli.py:1128`: story 5.
- `brd:test_core.py:577-645` (import maps `blocked` back to `todo`): story 6.

## Out of scope

- `tree`, `next` (02.3.5, 02.3.6); `--pretty`/`--human` on any card command (02.3.7); issue, comment, document, tag,
  reference commands (stories 4-5); export/import (story 6).
- Any change to `init`, `projects`, `forget`, `purge`, `profile`, `terminal.py`, `bootstrap/`, migrations, the
  schema, the profile, `tests/architecture/test_rules.py`, CI; `uv tool install`, `~/.local`, the `brd` repository.

## Flagged for the maintainer

- `blocked_by` order: ascending id (`brd`'s behaviour) rather than the card's "insertion order" (Decisions).
- `add --blocked-by X --blocked-by X` stores nothing, where `brd` leaves a half-written card.
- Issues can be named as blockers before story 4 (only reachable with a seeded store).

## For the planner

One task, green alone (the three gates cannot pass with a layer on its own, design l. 67-71): domain values and
errors, the three logic files with their unit tables, the port's four changes on port, fake and adapter, contract,
service, controller, the CLI (`add --blocked-by`, `block`, `unblock`, `_detail`, `register`), the updates to existing
tests for the new `CardDetail`/`Added`/`AddCard` shapes, and the new use-case, adapter, rendering and acceptance
tests. If the planner splits it, the split must still leave each task green: e.g. task 1 the derived status shown by
the current commands (rules, `graph`, `CardDetail`, `_detail`) with edges seeded by SQL/fakes; task 2 `block`,
`unblock` and `--blocked-by`. Lines up to 140; no `#` comments; `xarch where` before each new file.

---

# 02.3.4 board: `block`, `unblock` and the derived `blocked` status — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every card detail (`add`, `show`, `list`, `update`, and the new `block`, `unblock`) carries `brd`'s derived `status`, `blocked_by` (ascending by id) and `blockers`; `unlit block CARD_ID --by ID`, `unlit unblock CARD_ID --by ID` and `unlit add ... --blocked-by ID` (repeatable) write the edges, refusing exactly as `brd` does.

**Architecture:** Three pure rules in `application/logic/` (`derived_status.py`, `blocker_entries.py`, `block_cycle.py`) read one snapshot of the store, a `Mapping[str, Node]` (`domain/graph.py`), that the new port method `CardRepo.graph()` answers (adapter: one connection, two `SELECT`s; fake: built from its cards, edges and "others"). `CardService` builds every `CardDetail(card, children, owner, status, blockers)` from a graph read after its write; `block`/`add` read it once more before the write for their checks (unknown → `UnknownBlocker`, a document → `UnfitBlocker`, a cycle → `BlockCycle`). The controller maps those to `Unknown`/`Unfit`/`Looped`; `unlit/cli/commands/board.py` renders them with `render`/`refuse`, `pretty=False`.

**Tech Stack:** Python 3.13, stdlib `sqlite3`, typer 0.29, pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/02-3-4-board-block-71e66cc2.md` (prepended above this plan, verbatim). Read it before each task; the plan argues from it.

## Global Constraints

- Gates, each clean at the end of every task: `timeout 300 uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No new runtime dependency; stdlib `sqlite3` in `adapters/` and `platform/` only; no schema or migration change.
- No `#` comments in `unlit/` or `tests/`; docstrings state a contract only; lines up to 140 characters.
- The working directory is read in `cli/` only, as `Path.cwd().resolve()`, and passed in.
- `error.type` strings (`ProjectNotFoundError`, `CardNotFoundError`, `InvalidBlockerError`, `CycleError`) are literals in `unlit/cli/commands/board.py` only; every board command renders with `pretty=False`, no `--pretty`/`--human` (card 02.3.7).
- Messages, exactly (no final period):
  - ``f"no registered project at or above {start}; run `unlit init` there"``
  - `f"no card with id {CARD_ID}"` (`block`, `unblock`, as `update`)
  - `f"no card with id {CARD_ID} in this project; it belongs to project {owner.name} ({owner.id})"`
  - `f"no card or issue with id {BY}"`
  - `f"a {kind} can't block a card; only cards and issues can"`
  - `f"blocking {CARD_ID} on {BY} would create a cycle"`
- Help texts, exactly: `block` — `Mark a card as blocked by another card or an open issue.`; its `CARD_ID` — `Id of the card to block.`; its `--by` — `Id of the card or issue blocking it; it may belong to another project.`; `unblock` — `Remove a blocked-by relationship.`; its `CARD_ID` — `Id of the card to unblock.`; its `--by` — `Id of the blocker to remove.`; `add --blocked-by` — `Id of a card this one is blocked by (repeatable).`
- Detail keys, in order: `id, kind, title, description, status, parent_id, created_at, updated_at, blocked_by, blockers, children, comments, refs, referenced_by` (+ `project` last on `show`); a blocker entry: `id, kind, project, title, status, released`, `project` being `{"id", "name"}` or `null`.
- `blocked_by` ascending by blocker id (plain string order); `status` the derived one; `list --status X` filters on the stored status.
- A repeated `block` edge and a `--blocked-by` given twice: `sqlite3.IntegrityError` propagates uncaught (exit 1, no envelope), nothing written.
- `block`/`unblock` never change the card's `updated_at`.
- No change to `cli/terminal.py`, `bootstrap/`, `cli/dependencies.py`, `tests/cli/conftest.py`, migrations, the schema, the profile, `tests/architecture/test_rules.py`, CI. Do not push, do not run `uv tool install`, do not touch `~/.local`.
- Run `uv run xarch where <path>` before creating each new file.
- If a gate fails on import order only (`I001`), run `uv run ruff check --fix` and re-run the gates; fix any other violation by its `fix:`/`hint:` line, never the check.

## Review Focus

1. **A long chain of blockers** (card 0 blocked by 1 blocked by … 100): the status rule recurses; it must resolve, not hit Python's recursion limit. Pinned by the `a chain of a hundred blockers` row of `test_derived_status.py` (Task 1).
2. **`block X --by ""`** (an empty blocker id): looked up like any id, `CardNotFoundError`, `no card or issue with id `, nothing written. Pinned by the `an empty blocker id is looked up` row of `test_block_card.py` (Task 3).
3. **A new child of a held-back parent**: `add --parent P` where `P` is blocked answers the child `blocked` at once. Pinned by the `a child of a blocked parent is added blocked` row of `test_add_card.py` (Task 2) and `test_a_child_of_a_blocked_parent_reads_blocked_and_update_answers_the_derived_status` (Task 2, acceptance).
4. **Detaching a child from a blocked parent** (`update --clear-parent`): the answer reads `todo` again. Pinned by the `a child taken from a blocked parent reads todo again` row of `test_update_card.py` (Task 2).
5. **Deleting the card that blocks another**: the dependent reads `todo` again, with no blocker left. Pinned by `test_deleting_a_blocker_frees_the_card_it_blocked` in `test_delete_card.py` (Task 2).

## File map

| File | Task | Change | Responsibility |
|---|---|---|---|
| `unlit/modules/board/domain/graph.py` | 1 | create | `Node`: one entity as the status rule reads it |
| `unlit/modules/board/domain/published.py` | 1, 2 | modify | `Blocker` (1); `CardDetail` gains `status`, `blockers` (2) |
| `unlit/modules/board/application/logic/derived_status.py` | 1 | create | `resolve_status`, `is_released` |
| `unlit/modules/board/application/logic/blocker_entries.py` | 1 | create | `blocker_entries` |
| `unlit/modules/board/application/logic/block_cycle.py` | 1 | create | `closes_a_block_cycle` |
| `tests/modules/board/builders.py` | 1, 2 | modify | node builders (1); ids, `GONE`, others tuples, `a_detail` (2) |
| `tests/modules/board/domain/test_graph.py` | 1 | create | `Node`'s fields |
| `tests/modules/board/domain/test_published.py` | 1, 2 | modify | `Blocker`'s, `CardDetail`'s fields |
| `tests/modules/board/application/logic/test_derived_status.py` | 1 | create | two unit tables |
| `tests/modules/board/application/logic/test_blocker_entries.py` | 1 | create | unit table |
| `tests/modules/board/application/logic/test_block_cycle.py` | 1 | create | unit table |
| `unlit/modules/board/application/ports/card_repo.py` | 2, 3 | modify | `graph` (2); `add(..., blocked_by)`, `block`, `unblock` (3) |
| `unlit/modules/board/adapters/db_card_repo.py` | 2, 3 | modify | `graph` (2); edges on `add`, `block`, `unblock` (3) |
| `tests/fakes/fake_card_repo.py` | 2, 3 | modify | edges, others, `graph`, `owner` of others, `delete` drops edges (2); `add` edges, `block`, `unblock` (3) |
| `tests/modules/board/application/helpers.py` | 2 | modify | `controller(..., edges, others)` |
| `unlit/modules/board/application/services/card_service.py` | 2, 3 | modify | details with derived status (2); `add` blockers, `block`, `unblock` (3) |
| `unlit/modules/board/contract/results.py` | 2, 3 | modify | `Added(detail)` (2); new variants and unions (3) |
| `unlit/modules/board/contract/commands.py` | 3 | modify | `AddCard.blocked_by`, `BlockCard`, `UnblockCard` |
| `unlit/modules/board/contract/__init__.py` | 2, 3 | modify | exports |
| `unlit/modules/board/domain/errors.py` | 3 | modify | `UnknownBlocker`, `UnfitBlocker`, `BlockCycle` |
| `unlit/modules/board/application/controller.py` | 2, 3 | modify | `add` answers the detail (2); `add` maps, `block`, `unblock` (3) |
| `unlit/cli/commands/board.py` | 2, 3 | modify | `_detail(detail)` with blockers (2); `--blocked-by`, `block`, `unblock`, helpers, `register` (3) |
| `tests/modules/board/application/test_add_card.py` | 2, 3 | modify | new shapes, rows |
| `tests/modules/board/application/test_show_card.py` | 2 | modify | new shapes, rows |
| `tests/modules/board/application/test_list_cards.py` | 2 | modify | new shapes, rows |
| `tests/modules/board/application/test_update_card.py` | 2 | modify | new shapes, rows |
| `tests/modules/board/application/test_delete_card.py` | 2 | modify | new shape, a freed dependent |
| `tests/modules/board/application/test_block_card.py` | 3 | create | `BlockCardResult`'s table |
| `tests/modules/board/application/test_unblock_card.py` | 3 | create | `UnblockCardResult`'s table |
| `tests/modules/board/adapters/test_db_card_repo.py` | 2, 3 | modify | fixture gains `DOCUMENTS`; `graph` (2); edges (3) |
| `tests/cli/commands/test_board.py` | 2, 3 | modify | detail shapes and blockers (2); `block`, `unblock`, `--blocked-by` (3) |
| `tests/acceptance/test_cards.py` | 2, 3 | modify (append) | seeded edges (2); the commands end to end (3) |

---

## Task 1: the pure rules of the derived status

Values in, no callable, no I/O. Nothing in `unlit/` uses these yet; their unit tables are the deliverable. Green alone.

**Files:**
- Create: `unlit/modules/board/domain/graph.py`
- Modify: `unlit/modules/board/domain/published.py` (insert `Blocker` between `Owner` and `CardDetail`, after line 22)
- Create: `unlit/modules/board/application/logic/derived_status.py`
- Create: `unlit/modules/board/application/logic/blocker_entries.py`
- Create: `unlit/modules/board/application/logic/block_cycle.py`
- Modify: `tests/modules/board/builders.py` (import, append builders)
- Create: `tests/modules/board/domain/test_graph.py`
- Modify: `tests/modules/board/domain/test_published.py` (import line 3; append a test)
- Create: `tests/modules/board/application/logic/test_derived_status.py`
- Create: `tests/modules/board/application/logic/test_blocker_entries.py`
- Create: `tests/modules/board/application/logic/test_block_cycle.py`

**Interfaces:**
- Consumes (present): `Owner(id: str, name: str)` in `unlit.modules.board.domain.published`; `HOME`, `AWAY` in `tests/modules/board/builders.py`.
- Produces:
  - `Node(kind: str, title: str, owner: Owner, status: str | None, parent_id: str | None = None, blocked_by: tuple[str, ...] = ())`, frozen, in `unlit/modules/board/domain/graph.py`.
  - `Blocker(id: str, kind: str | None, project: Owner | None, title: str | None, status: str | None, released: bool)`, frozen, in `unlit/modules/board/domain/published.py`.
  - `resolve_status(card_id: str, graph: Mapping[str, Node]) -> str`, `is_released(card_id: str, graph: Mapping[str, Node]) -> bool` (`application/logic/derived_status.py`).
  - `blocker_entries(card_id: str, graph: Mapping[str, Node]) -> tuple[Blocker, ...]` (`application/logic/blocker_entries.py`).
  - `closes_a_block_cycle(card_id: str, blocker_id: str, graph: Mapping[str, Node]) -> bool` (`application/logic/block_cycle.py`).
  - Test builders: `a_node(status="todo", parent_id=None, blocked_by=(), owner=HOME, title="t") -> Node` (kind `card`), `an_issue(status, title="t", owner=HOME) -> Node`, `a_document(title="t", owner=HOME) -> Node`.

- [ ] **Step 1: Check the placement of every new file**

Run:
```bash
for p in unlit/modules/board/domain/graph.py tests/modules/board/domain/test_graph.py \
         unlit/modules/board/application/logic/derived_status.py unlit/modules/board/application/logic/blocker_entries.py \
         unlit/modules/board/application/logic/block_cycle.py \
         tests/modules/board/application/logic/test_derived_status.py tests/modules/board/application/logic/test_blocker_entries.py \
         tests/modules/board/application/logic/test_block_cycle.py; do uv run xarch where "$p" | head -3; done
```
Expected: the `domain/` and `application/logic/` parts of module `board`; the tests in the unit tier, importing from `tests/modules/board/` only.

- [ ] **Step 2: Add the node builders**

In `tests/modules/board/builders.py`, add after line 4 (`from unlit.modules.board.domain.published import Card, Owner`), keeping imports sorted (the `graph` import goes **before** `published`):

```python
from unlit.modules.board.domain.graph import Node
```

and append at the end of the file:

```python


def a_node(status: str = "todo", parent_id: str | None = None, blocked_by: tuple[str, ...] = (), owner: Owner = HOME,
           title: str = "t") -> Node:
    return Node(kind="card", title=title, owner=owner, status=status, parent_id=parent_id, blocked_by=blocked_by)


def an_issue(status: str, title: str = "t", owner: Owner = HOME) -> Node:
    return Node(kind="issue", title=title, owner=owner, status=status)


def a_document(title: str = "t", owner: Owner = HOME) -> Node:
    return Node(kind="document", title=title, owner=owner, status=None)
```

- [ ] **Step 3: Write the failing domain tests**

Create `tests/modules/board/domain/test_graph.py`:

```python
from dataclasses import fields

from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Owner


def test_a_node_is_what_the_status_rule_reads_of_an_entity_in_this_order():
    assert [field.name for field in fields(Node)] == ["kind", "title", "owner", "status", "parent_id", "blocked_by"]


def test_a_node_that_is_not_a_card_has_no_parent_and_no_blockers():
    node = Node(kind="issue", title="t", owner=Owner(id="p", name="home"), status="open")
    assert (node.parent_id, node.blocked_by) == (None, ())
```

In `tests/modules/board/domain/test_published.py`, replace line 3 with

```python
from unlit.modules.board.domain.published import Blocker, Card, CardDetail, Owner
```

and append:

```python


def test_a_blocker_entry_names_its_fields_in_this_order():
    assert [field.name for field in fields(Blocker)] == ["id", "kind", "project", "title", "status", "released"]
```

- [ ] **Step 4: Write the failing unit table of the derived status**

Create `tests/modules/board/application/logic/test_derived_status.py`:

```python
import pytest

from tests.modules.board.builders import AWAY, a_document, a_node, an_issue
from unlit.modules.board.application.logic.derived_status import is_released, resolve_status

RELEASING = ("done", "merged", "canceled", "archived")
DEPTH = 100
CHAIN = {**{f"n{i}": a_node(blocked_by=(f"n{i + 1}",)) for i in range(DEPTH)}, f"n{DEPTH}": a_node()}
CYCLE = {"a": a_node(blocked_by=("b",)), "b": a_node(blocked_by=("a",))}
CYCLE_AND_GHOST = {"a": a_node(blocked_by=("b", "ghost")), "b": a_node(blocked_by=("a",))}
STORY = {"s": a_node(), "s1": a_node("done", "s"), "s2": a_node("merged", "s"), "s3": a_node("canceled", "s"),
         "s4": a_node("archived", "s"), "d": a_node(blocked_by=("s",))}
MILESTONE = {"m": a_node(), "s1": a_node(parent_id="m"), "s1a": a_node("done", "s1"), "s2": a_node(parent_id="m"),
             "s2a": a_node("done", "s2"), "s2b": a_node(parent_id="s2"), "d": a_node(blocked_by=("m",))}
HELD_CONTAINER = {"x": a_node(), "s": a_node(blocked_by=("x",)), "s1": a_node("done", "s"), "d": a_node(blocked_by=("s",))}
DEPENDENT_CHILD = {"s": a_node(), "s1": a_node(parent_id="s", blocked_by=("a",)), "a": a_node(blocked_by=("s",))}
PARENT_CYCLE = {"p": a_node(parent_id="q"), "q": a_node(parent_id="p"), "d": a_node(blocked_by=("p",))}


@pytest.mark.parametrize("graph, card_id, then", [
    pytest.param({"c": a_node()}, "c", "todo", id="no blockers (brd test_core.py:29)"),
    pytest.param({"c": a_node(blocked_by=("b",)), "b": a_node()}, "c", "blocked", id="a todo blocker (brd test_core.py:35)"),
    *[pytest.param({"c": a_node(blocked_by=("b",)), "b": a_node(status)}, "c", "todo",
                   id=f"a {status} blocker releases it (brd test_core.py:43,665)") for status in RELEASING],
    pytest.param({"c": a_node(blocked_by=("b",)), "b": a_node(blocked_by=("a",)), "a": a_node(blocked_by=("z",)), "z": a_node()},
                 "c", "blocked", id="a transitively blocked blocker (brd test_core.py:51)"),
    pytest.param({"c": a_node("in_progress", blocked_by=("b",)), "b": a_node()}, "c", "in_progress",
                 id="in_progress ignores its blockers (brd test_core.py:61)"),
    *[pytest.param({"c": a_node(status, blocked_by=("ghost",))}, "c", status, id=f"a stored {status} is kept whatever blocks it")
      for status in RELEASING],
    pytest.param({"p": a_node(blocked_by=("b",)), "b": a_node(), "c": a_node(parent_id="p")}, "c", "blocked",
                 id="a child of a blocked parent (brd test_core.py:69)"),
    pytest.param({"g": a_node(blocked_by=("b",)), "b": a_node(), "p": a_node(parent_id="g"), "c": a_node(parent_id="p")},
                 "c", "blocked", id="a grandchild of a blocked grandparent (brd test_core.py:79)"),
    pytest.param({"p": a_node(), "c": a_node(parent_id="p")}, "c", "todo", id="a child of an unblocked parent (brd test_core.py:90)"),
    pytest.param({"p": a_node("in_progress", blocked_by=("b",)), "b": a_node(), "c": a_node(parent_id="p")}, "c", "todo",
                 id="a child of an in_progress parent that has blockers (brd test_core.py:98)"),
    pytest.param({"p": a_node(blocked_by=("b",)), "b": a_node(), "c": a_node("in_progress", "p")}, "c", "in_progress",
                 id="an in_progress child of a blocked parent (brd test_core.py:106)"),
    pytest.param({"c": a_node(parent_id="missing")}, "c", "todo", id="a parent that is no node is ignored"),
    pytest.param({"c": a_node(parent_id="i"), "i": an_issue("open")}, "c", "todo", id="a parent that is not a card is ignored"),
    pytest.param({"c": a_node(blocked_by=("ghost",))}, "c", "blocked", id="a blocker that is not found (brd test_core.py:161)"),
    pytest.param({"c": a_node(blocked_by=("d", "ghost", "i")), "d": a_node("done"), "i": an_issue("closed")}, "c", "blocked",
                 id="a not-found blocker wins over released ones (brd test_core.py:167)"),
    pytest.param({"c": a_node(blocked_by=("d", "i")), "d": a_node("done"), "i": an_issue("closed")}, "c", "todo",
                 id="the same without it (brd test_core.py:174)"),
    pytest.param({"p": a_node(blocked_by=("ghost",)), "c": a_node(parent_id="p")}, "c", "blocked",
                 id="a not-found blocker on the parent (brd test_core.py:180)"),
    pytest.param({"x": a_node("done", blocked_by=("ghost",)), "y": a_node(blocked_by=("x",))}, "y", "todo",
                 id="a done card with a not-found blocker releases (brd test_core.py:191)"),
    pytest.param(CYCLE, "a", "blocked", id="a stored cycle ends blocked (brd test_core.py:233)"),
    pytest.param(CYCLE_AND_GHOST, "a", "blocked", id="a stored cycle with a not-found blocker, one end (brd test_core.py:198)"),
    pytest.param(CYCLE_AND_GHOST, "b", "blocked", id="a stored cycle with a not-found blocker, other end (brd test_core.py:198)"),
    pytest.param({"c": a_node(blocked_by=("i",)), "i": an_issue("open")}, "c", "blocked",
                 id="an open issue (brd test_core.py:916, test_project_scope.py:363)"),
    pytest.param({"c": a_node(blocked_by=("i",)), "i": an_issue("closed")}, "c", "todo", id="a closed issue"),
    pytest.param({"c": a_node(blocked_by=("doc",)), "doc": a_document()}, "c", "todo",
                 id="a document never blocks (brd test_core.py:953)"),
    pytest.param({"c": a_node(blocked_by=("f",)), "f": a_node(owner=AWAY)}, "c", "blocked",
                 id="a blocker of another project counts as a local one (brd test_project_scope.py:351)"),
    pytest.param(STORY, "d", "todo", id="a story whose children all release (brd test_core.py:700)"),
    pytest.param({**STORY, "s5": a_node(parent_id="s")}, "d", "blocked", id="a story with one todo child (brd test_core.py:707)"),
    pytest.param({"s": a_node(), "s1": a_node("done", "s"), "s2": a_node("in_progress", "s"), "d": a_node(blocked_by=("s",))},
                 "d", "blocked", id="a story with an in_progress child (brd test_core.py:714)"),
    pytest.param({"s": a_node(), "s1": a_node("done", "s"), "s2": a_node(parent_id="s", blocked_by=("i",)), "i": an_issue("open"),
                  "d": a_node(blocked_by=("s",))}, "d", "blocked", id="a story with a blocked child (brd test_core.py:721)"),
    pytest.param(MILESTONE, "d", "blocked", id="a milestone with an unfinished story (brd test_core.py:735)"),
    pytest.param({**MILESTONE, "s2b": a_node("done", "s2")}, "d", "todo",
                 id="the same milestone once it finishes (brd test_core.py:747)"),
    pytest.param({"m": a_node(), "s1": a_node("done", "m"), "s1a": a_node(parent_id="s1"), "s2": a_node(parent_id="m"),
                  "s2a": a_node("done", "s2"), "d": a_node(blocked_by=("m",))}, "d", "todo",
                 id="a done story with a todo child releases its milestone (brd test_core.py:751)"),
    pytest.param({"s": a_node(), "s1": a_node("done", "s"), "s2": a_node("done", "s")}, "s", "todo",
                 id="a container keeps its own status (brd test_core.py:763)"),
    pytest.param({"b": a_node(), "d": a_node(blocked_by=("b",))}, "d", "blocked",
                 id="a childless todo blocker blocks (brd test_core.py:770)"),
    pytest.param({"s": a_node("in_progress"), "s1": a_node("done", "s"), "d": a_node(blocked_by=("s",))}, "d", "todo",
                 id="an in_progress container with done children releases (brd test_core.py:777)"),
    pytest.param(HELD_CONTAINER, "d", "todo", id="a blocked container with done children releases (brd test_core.py:784)"),
    pytest.param(HELD_CONTAINER, "s", "blocked", id="that container itself reads blocked (brd test_core.py:790)"),
    pytest.param({"s": a_node("done"), "s1": a_node(parent_id="s"), "d": a_node(blocked_by=("s",))}, "d", "todo",
                 id="a done container with a todo child releases (brd test_core.py:794)"),
    pytest.param({"s": a_node(), "s1": a_node("done", "s"), "s2": a_node(parent_id="s", blocked_by=("s",))}, "s2", "blocked",
                 id="a child blocked by its own container ends blocked (brd test_core.py:801)"),
    pytest.param(DEPENDENT_CHILD, "a", "blocked", id="a container's dependent blocking its child (brd test_core.py:808)"),
    pytest.param(DEPENDENT_CHILD, "s1", "blocked", id="the container's child blocked by that dependent (brd test_core.py:808)"),
    pytest.param(PARENT_CYCLE, "d", "blocked", id="a stored parent cycle ends (brd test_core.py:832)"),
    pytest.param(PARENT_CYCLE, "p", "todo", id="a card of a stored parent cycle with no blockers keeps todo"),
    pytest.param({"s": a_node(owner=AWAY), "s1": a_node("done", "s", owner=AWAY), "s2": a_node("canceled", "s", owner=AWAY),
                  "c": a_node(blocked_by=("s",))}, "c", "todo",
                 id="a container of another project releases when its children do (brd test_project_scope.py:374)"),
    pytest.param(CHAIN, "n0", "blocked", id="a chain of a hundred blockers resolves to its end"),
])
def test_resolve_status(graph, card_id, then):
    assert resolve_status(card_id, graph) == then


@pytest.mark.parametrize("graph, card_id, then", [
    *[pytest.param({"c": a_node(status)}, "c", True, id=f"a {status} card is released") for status in RELEASING],
    pytest.param({"c": a_node("in_progress")}, "c", False, id="a childless in_progress card is not"),
    pytest.param({"c": a_node()}, "c", False, id="a childless todo card is not"),
    pytest.param({"c": a_node(), "k1": a_node("done", "c"), "k2": a_node("done", "c")}, "c", True,
                 id="a todo card whose children are all done is"),
    pytest.param({"c": a_node(), "k1": a_node("done", "c"), "k2": a_node("in_progress", "c")}, "c", False,
                 id="one in_progress child holds it"),
    pytest.param({"c": a_node("in_progress"), "k1": a_node("merged", "c")}, "c", True,
                 id="an in_progress card whose children are all released is"),
    pytest.param({"c": a_node(blocked_by=("b",)), "b": a_node(), "k1": a_node("done", "c")}, "c", True,
                 id="a held-back todo card whose children are all done is"),
    pytest.param(CYCLE, "a", False, id="a card of a stored blocking cycle is not"),
    pytest.param(PARENT_CYCLE, "p", False, id="a card of a stored parent cycle is not"),
])
def test_is_released(graph, card_id, then):
    assert is_released(card_id, graph) is then
```

- [ ] **Step 5: Write the failing unit table of the blocker entries**

Create `tests/modules/board/application/logic/test_blocker_entries.py`:

```python
import pytest

from tests.modules.board.builders import AWAY, HOME, a_document, a_node, an_issue
from unlit.modules.board.application.logic.blocker_entries import blocker_entries
from unlit.modules.board.domain.published import Blocker

MILESTONE = {"c": a_node(blocked_by=("m",)), "m": a_node(), "s": a_node(parent_id="m"), "s1": a_node("done", "s"),
             "s2": a_node("canceled", "m")}
ISSUES = {"c": a_node(blocked_by=("i1", "i2")), "i1": an_issue("open", "Open one"), "i2": an_issue("closed", "Closed one")}


@pytest.mark.parametrize("graph, card_id, then", [
    pytest.param({"c": a_node()}, "c", (), id="no blockers"),
    pytest.param({"c": a_node(blocked_by=("b",)), "b": a_node(title="B")}, "c",
                 (Blocker("b", "card", HOME, "B", "todo", False),), id="a todo card of this project (brd test_core.py:877)"),
    pytest.param({"c": a_node(blocked_by=("b",)), "b": a_node("done")}, "c",
                 (Blocker("b", "card", HOME, "t", "done", True),), id="a done card (brd test_core.py:882)"),
    pytest.param({"c": a_node(blocked_by=("s",)), "s": a_node(), "s1": a_node("done", "s"), "s2": a_node("merged", "s")}, "c",
                 (Blocker("s", "card", HOME, "t", "todo", True),),
                 id="a container whose children finished reads todo and is released (brd test_core.py:886)"),
    pytest.param(MILESTONE, "c", (Blocker("m", "card", HOME, "t", "todo", True),),
                 id="a milestone whose stories released (brd test_core.py:894)"),
    pytest.param({**MILESTONE, "s3": a_node(parent_id="s")}, "c", (Blocker("m", "card", HOME, "t", "todo", False),),
                 id="the same until one story gains a todo child (brd test_core.py:902)"),
    pytest.param({"c": a_node(blocked_by=("b",)), "b": a_node(blocked_by=("i",)), "i": an_issue("open")}, "c",
                 (Blocker("b", "card", HOME, "t", "blocked", False),),
                 id="a blocked card shows its resolved status (brd test_core.py:908)"),
    pytest.param(ISSUES, "c",
                 (Blocker("i1", "issue", HOME, "Open one", "open", False), Blocker("i2", "issue", HOME, "Closed one", "closed", True)),
                 id="an open and a closed issue, in blocked_by order (brd test_core.py:916)"),
    pytest.param({"c": a_node(blocked_by=("ghost",))}, "c", (Blocker("ghost", None, None, None, "not-found", False),),
                 id="an id that is not found (brd test_core.py:930)"),
    pytest.param({"c": a_node(blocked_by=("f",)), "f": a_node(owner=AWAY)}, "c",
                 (Blocker("f", "card", AWAY, "t", "todo", False),), id="a card of another project names it (brd test_core.py:944)"),
    pytest.param({"c": a_node(blocked_by=("doc",)), "doc": a_document("Notes")}, "c",
                 (Blocker("doc", "document", HOME, "Notes", None, True),), id="a document (brd test_core.py:953)"),
    pytest.param({"a": a_node(blocked_by=("b",)), "b": a_node(blocked_by=("a",))}, "a",
                 (Blocker("b", "card", HOME, "t", "blocked", False),), id="a stored cycle ends (brd test_core.py:961)"),
    pytest.param({"c": a_node(blocked_by=("a", "z")), "a": a_node(), "z": a_node("done")}, "c",
                 (Blocker("a", "card", HOME, "t", "todo", False), Blocker("z", "card", HOME, "t", "done", True)),
                 id="the order is the node's blocked_by"),
])
def test_blocker_entries(graph, card_id, then):
    assert blocker_entries(card_id, graph) == then
```

- [ ] **Step 6: Write the failing unit table of the block cycle**

Create `tests/modules/board/application/logic/test_block_cycle.py`:

```python
import pytest

from tests.modules.board.builders import AWAY, a_node
from unlit.modules.board.application.logic.block_cycle import closes_a_block_cycle

ACROSS = {"p1": a_node(blocked_by=("q1",)), "q1": a_node(blocked_by=("p2",), owner=AWAY), "p2": a_node()}


@pytest.mark.parametrize("card_id, blocker_id, graph, then", [
    pytest.param("b", "a", {"a": a_node(blocked_by=("b",)), "b": a_node()}, True, id="direct (brd test_core.py:135)"),
    pytest.param("c", "a", {"a": a_node(blocked_by=("b",)), "b": a_node(blocked_by=("c",)), "c": a_node()}, True,
                 id="indirect (brd test_core.py:142)"),
    pytest.param("a", "b", {"a": a_node(), "b": a_node(), "c": a_node(blocked_by=("b",))}, False,
                 id="unrelated (brd test_core.py:151)"),
    pytest.param("a", "a", {"a": a_node()}, True, id="a card blocking itself (brd test_project_scope.py:335)"),
    pytest.param("b", "a", {"a": a_node(blocked_by=("ghost",)), "b": a_node()}, False,
                 id="an id that is not found ends its path (brd test_core.py:208)"),
    pytest.param("ghost", "a", {"a": a_node(blocked_by=("ghost",))}, True, id="unless it is the card (brd test_core.py:214)"),
    pytest.param("a", "b", {"a": a_node(), "b": a_node(blocked_by=("c",)), "c": a_node(blocked_by=("b",))}, False,
                 id="a stored cycle elsewhere ends (brd test_core.py:247)"),
    pytest.param("q1", "p1", ACROSS, True, id="through another project (brd test_project_scope.py:387)"),
    pytest.param("p2", "p1", ACROSS, True, id="through another project, longer (brd test_project_scope.py:393)"),
    pytest.param("a", "c", {"c": a_node(parent_id="a"), "a": a_node()}, False, id="containment is not followed"),
])
def test_closes_a_block_cycle(card_id, blocker_id, graph, then):
    assert closes_a_block_cycle(card_id, blocker_id, graph) is then
```

- [ ] **Step 7: Run the new tests to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/board/domain tests/modules/board/application/logic -q`
Expected: collection errors, `ModuleNotFoundError: No module named 'unlit.modules.board.domain.graph'` (and `ImportError: cannot import name 'Blocker'`).

- [ ] **Step 8: Write `Node`**

Create `unlit/modules/board/domain/graph.py`:

```python
from dataclasses import dataclass

from unlit.modules.board.domain.published import Owner


@dataclass(frozen=True)
class Node:
    """One entity of the store as the status rule reads it; a graph is a mapping of entity id to node. `kind` is `card`,
    `issue` or `document`; `status` is a card's stored status, an issue's `open` or `closed`, `None` for a document;
    `parent_id` and `blocked_by` (ascending) are a card's, `None` and `()` for any other kind."""

    kind: str
    title: str
    owner: Owner
    status: str | None
    parent_id: str | None = None
    blocked_by: tuple[str, ...] = ()
```

- [ ] **Step 9: Write `Blocker`**

In `unlit/modules/board/domain/published.py`, insert between `Owner` (ends line 22) and `CardDetail` (line 25):

```python


@dataclass(frozen=True)
class Blocker:
    """One entry of a card's `blockers`: the blocker's id, its kind (`card`, `issue` or `document`), the project that
    owns it, its title, its status, and whether it has released the card. A card shows its derived status and is
    released by the derived rule; an issue shows `open` or `closed` and is released once closed; a document shows no
    status and is always released; an id that is not found has no kind, project or title, shows `not-found` and is
    never released."""

    id: str
    kind: str | None
    project: Owner | None
    title: str | None
    status: str | None
    released: bool
```

- [ ] **Step 10: Write the derived status**

Create `unlit/modules/board/application/logic/derived_status.py`:

```python
from collections.abc import Mapping

from unlit.modules.board.domain.graph import Node

_RELEASING = frozenset({"done", "merged", "canceled", "archived"})


def resolve_status(card_id: str, graph: Mapping[str, Node]) -> str:
    """The status the card `card_id`, a card of `graph`, reads: its stored status unless that is `todo`; a `todo` card
    reads `blocked` when one of its blockers is not in `graph`, is an `open` issue, or is a card that is not released,
    or when its parent, a card, reads `blocked`; otherwise `todo`. A parent that is no card is ignored, a document never
    blocks, and a card met again on the same path reads `todo` and releases nothing, so a stored loop ends."""
    return _resolve(card_id, graph, _children(graph), frozenset())


def is_released(card_id: str, graph: Mapping[str, Node]) -> bool:
    """Whether the card `card_id`, a card of `graph`, no longer holds back the cards it blocks: it reads `done`,
    `merged`, `canceled` or `archived`, or it has at least one child card and every child is released. A card met
    again on the same path is not released, so a stored loop ends."""
    return _released(card_id, graph, _children(graph), frozenset())


def _children(graph: Mapping[str, Node]) -> dict[str, list[str]]:
    children: dict[str, list[str]] = {}
    for entity_id, node in graph.items():
        if node.kind == "card" and node.parent_id is not None:
            children.setdefault(node.parent_id, []).append(entity_id)
    return children


def _resolve(card_id: str, graph: Mapping[str, Node], children: Mapping[str, list[str]], seen: frozenset[str]) -> str:
    node = graph[card_id]
    if node.status is not None and node.status != "todo":
        return node.status
    if card_id in seen:
        return "todo"
    path = seen | {card_id}
    if any(_holds_back(blocker_id, graph, children, path) for blocker_id in node.blocked_by):
        return "blocked"
    parent = None if node.parent_id is None else graph.get(node.parent_id)
    if parent is not None and parent.kind == "card" and _resolve(node.parent_id, graph, children, path) == "blocked":
        return "blocked"
    return "todo"


def _holds_back(blocker_id: str, graph: Mapping[str, Node], children: Mapping[str, list[str]], seen: frozenset[str]) -> bool:
    blocker = graph.get(blocker_id)
    if blocker is None:
        return True
    if blocker.kind == "issue":
        return blocker.status == "open"
    if blocker.kind == "card":
        return not _released(blocker_id, graph, children, seen)
    return False


def _released(card_id: str, graph: Mapping[str, Node], children: Mapping[str, list[str]], seen: frozenset[str]) -> bool:
    if _resolve(card_id, graph, children, seen) in _RELEASING:
        return True
    if card_id in seen:
        return False
    path = seen | {card_id}
    kids = children.get(card_id, [])
    return bool(kids) and all(_released(child, graph, children, path) for child in kids)
```

Note for the implementer: `seen` is passed **per path** (`seen | {card_id}` builds a new frozenset), never shared; this is `brd:core.py:24-73` exactly. `node.parent_id` is not `None` on the line that calls `_resolve` for the parent (the `parent is not None` test guarantees it).

- [ ] **Step 11: Write the blocker entries**

Create `unlit/modules/board/application/logic/blocker_entries.py`:

```python
from collections.abc import Mapping

from unlit.modules.board.application.logic.derived_status import is_released, resolve_status
from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Blocker


def blocker_entries(card_id: str, graph: Mapping[str, Node]) -> tuple[Blocker, ...]:
    """One entry per id of the `blocked_by` of the card `card_id`, a card of `graph`, in that order: an id not in
    `graph` reads `not-found`, with no kind, project or title, and is not released; a card shows its derived status
    and whether it is released; an issue shows its `open` or `closed` and is released once closed; a document shows
    no status and is released. Each entry is worked out on its own."""
    return tuple(_entry(blocker_id, graph) for blocker_id in graph[card_id].blocked_by)


def _entry(blocker_id: str, graph: Mapping[str, Node]) -> Blocker:
    node = graph.get(blocker_id)
    if node is None:
        return Blocker(id=blocker_id, kind=None, project=None, title=None, status="not-found", released=False)
    if node.kind == "card":
        status, released = resolve_status(blocker_id, graph), is_released(blocker_id, graph)
    elif node.kind == "issue":
        status, released = node.status, node.status != "open"
    else:
        status, released = None, True
    return Blocker(id=blocker_id, kind=node.kind, project=node.owner, title=node.title, status=status, released=released)
```

- [ ] **Step 12: Write the block-cycle walk**

Create `unlit/modules/board/application/logic/block_cycle.py`:

```python
from collections.abc import Mapping

from unlit.modules.board.domain.graph import Node


def closes_a_block_cycle(card_id: str, blocker_id: str, graph: Mapping[str, Node]) -> bool:
    """Whether blocking the card `card_id` on `blocker_id` closes a loop: walking `blocked_by` edges only, never a
    parent, across every project, from `blocker_id`, true on reaching `card_id`. An id that is not in `graph` or has no
    edges ends its path, and an id met twice is not walked again."""
    stack = [blocker_id]
    visited: set[str] = set()
    while stack:
        current = stack.pop()
        if current == card_id:
            return True
        if current in visited:
            continue
        visited.add(current)
        node = graph.get(current)
        if node is not None:
            stack.extend(node.blocked_by)
    return False
```

- [ ] **Step 13: Run the new tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/board/domain tests/modules/board/application/logic -q`
Expected: all pass (the derived-status table has 51 rows, `is_released` 12, blocker entries 13, block cycle 10).

- [ ] **Step 14: Run the three gates**

Run: `timeout 300 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: every test passes; `All checks passed!`; `OK: no violations` with nothing under `strict:`.

- [ ] **Step 15: Commit**

```bash
git add unlit/modules/board/domain/graph.py unlit/modules/board/domain/published.py \
        unlit/modules/board/application/logic/derived_status.py unlit/modules/board/application/logic/blocker_entries.py \
        unlit/modules/board/application/logic/block_cycle.py \
        tests/modules/board/builders.py tests/modules/board/domain/test_graph.py tests/modules/board/domain/test_published.py \
        tests/modules/board/application/logic/test_derived_status.py tests/modules/board/application/logic/test_blocker_entries.py \
        tests/modules/board/application/logic/test_block_cycle.py
git commit -m "feat: brd's derived status as pure rules: resolve_status, is_released, blocker_entries, closes_a_block_cycle"
```

---

## Task 2: the derived status in every card detail of today's commands

`add`, `show`, `list`, `update` answer `status`, `blocked_by` and `blockers` from a graph the store answers. Edges are seeded by the fake's constructor and by plain SQL; no command writes one yet. Green alone.

**Files:**
- Modify: `unlit/modules/board/domain/published.py` (`CardDetail`)
- Modify: `unlit/modules/board/application/ports/card_repo.py` (imports; new method `graph`)
- Modify: `unlit/modules/board/adapters/db_card_repo.py` (imports; `_GRAPH`; method `graph`; helper `_node`)
- Modify: `tests/fakes/fake_card_repo.py` (whole file)
- Modify: `tests/modules/board/application/helpers.py` (whole file)
- Modify: `unlit/modules/board/application/services/card_service.py` (whole file)
- Modify: `unlit/modules/board/contract/results.py` (import line 3; `Added`)
- Modify: `unlit/modules/board/contract/__init__.py` (line 21; `__all__`)
- Modify: `unlit/modules/board/application/controller.py` (`add`, lines 41-50)
- Modify: `unlit/cli/commands/board.py` (imports; `add`, `show`, `list_cards`, `update` arms; `_detail`; new `_blocker`)
- Modify: `tests/modules/board/builders.py`, `tests/modules/board/domain/test_published.py`
- Modify: `tests/modules/board/application/test_add_card.py` (whole file), `test_show_card.py`, `test_list_cards.py`, `test_update_card.py`, `test_delete_card.py`
- Modify: `tests/modules/board/adapters/test_db_card_repo.py` (imports; fixture; append tests)
- Modify: `tests/cli/commands/test_board.py`
- Modify: `tests/acceptance/test_cards.py` (append)

**Interfaces:**
- Consumes (Task 1): `Node`, `Blocker`, `resolve_status(card_id, graph) -> str`, `blocker_entries(card_id, graph) -> tuple[Blocker, ...]`.
- Produces:
  - `CardDetail(card: Card, children: tuple[str, ...], owner: Owner, status: str, blockers: tuple[Blocker, ...])`.
  - `CardRepo.graph(self) -> Mapping[str, Node]` (port, `DbCardRepo`, `FakeCardRepo`).
  - `FakeCardRepo(owners=(), cards=(), edges: Iterable[tuple[str, str]] = (), others: Iterable[tuple[str, str, str, str, str | None]] = ())`; `others` rows are `(project_id, entity_id, kind, title, status)`.
  - `controller(owners=(HOME, AWAY), cards=(), current=HOME, now=NOW, ids=(AN_ID,), edges=(), others=())` in `tests/modules/board/application/helpers.py`.
  - `CardService.add(...) -> CardDetail` (was `Card`); private `CardService._stored_detail(card_id: str, owner: Owner) -> CardDetail` and `CardService._detail(card: Card, owner: Owner, graph: Mapping[str, Node]) -> CardDetail`.
  - `Added(detail: CardDetail)` (was `Added(card: Card)`); `Blocker` exported by `unlit.modules.board.contract`.
  - CLI `_detail(detail: CardDetail) -> dict[str, object]`, `_blocker(blocker: Blocker) -> dict[str, object]`.
  - Builders: `I1_ID = "91919191-9191-4919-8919-919191919191"`, `I2_ID = "92929292-9292-4929-8929-929292929292"`, `D1_ID = "d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0"`, `GHOST = "6a6a6a6a-6a6a-4a6a-8a6a-6a6a6a6a6a6a"`, `GONE` (the not-found `Blocker` of `GHOST`), `I1_OPEN`, `I1_CLOSED`, `D1_DOC` (others rows of `AWAY`), `a_detail(card, children=(), owner=HOME, status=None, blockers=()) -> CardDetail` (`status` `None` means the card's stored status).

### Part A — the domain shape and the builders

- [ ] **Step 1: Extend the builders**

In `tests/modules/board/builders.py`, replace the line `from unlit.modules.board.domain.published import Card, Owner` with

```python
from unlit.modules.board.domain.published import Blocker, Card, CardDetail, Owner
```

(the `graph` import from Task 1 stays above it). After the line `UNKNOWN = "0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d"` add:

```python
I1_ID = "91919191-9191-4919-8919-919191919191"
I2_ID = "92929292-9292-4929-8929-929292929292"
D1_ID = "d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0"
GHOST = "6a6a6a6a-6a6a-4a6a-8a6a-6a6a6a6a6a6a"
GONE = Blocker(id=GHOST, kind=None, project=None, title=None, status="not-found", released=False)
I1_OPEN = (AWAY.id, I1_ID, "issue", "An issue", "open")
I1_CLOSED = (AWAY.id, I1_ID, "issue", "An issue", "closed")
D1_DOC = (AWAY.id, D1_ID, "document", "Notes", None)
```

and after `a_card` (before `a_node`) add:

```python


def a_detail(card: Card, children: tuple[str, ...] = (), owner: Owner = HOME, status: str | None = None,
             blockers: tuple[Blocker, ...] = ()) -> CardDetail:
    return CardDetail(card=card, children=children, owner=owner, status=card.status if status is None else status,
                      blockers=blockers)
```

- [ ] **Step 2: Write the failing domain test**

In `tests/modules/board/domain/test_published.py`, replace the test `test_a_card_detail_is_the_card_its_children_and_its_owner` with:

```python
def test_a_card_detail_is_the_card_its_children_its_owner_its_derived_status_and_its_blockers():
    assert [field.name for field in fields(CardDetail)] == ["card", "children", "owner", "status", "blockers"]
```

- [ ] **Step 3: Change `CardDetail`**

In `unlit/modules/board/domain/published.py`, replace the whole `CardDetail` class with:

```python
@dataclass(frozen=True)
class CardDetail:
    """What the card commands answer: the card as stored, the ids of its children oldest first, the project that owns
    it, its derived status (a stored `todo` reads `blocked` while held back) and its blockers, ascending by id."""

    card: Card
    children: tuple[str, ...]
    owner: Owner
    status: str
    blockers: tuple[Blocker, ...]
```

### Part B — the port, the fake, the adapter

- [ ] **Step 4: Add `graph` to the port**

In `unlit/modules/board/application/ports/card_repo.py`, add the import (after `from typing import Protocol` and a blank line, sorted before `published`):

```python
from unlit.modules.board.domain.graph import Node
```

and append to `CardRepo` (after `delete`):

```python

    def graph(self) -> Mapping[str, Node]:
        """Every entity of every project, by id, as a `Node`: its kind, title, owner and status; a card's `parent_id` and
        the ids it is blocked by, ascending, an id that is no entity kept among them. Reads only."""
        ...
```

- [ ] **Step 5: Rewrite the fake**

Replace `tests/fakes/fake_card_repo.py` with:

```python
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import replace

from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Card, Owner


class FakeCardRepo:
    def __init__(
        self,
        owners: Iterable[Owner] = (),
        cards: Iterable[tuple[str, Card]] = (),
        edges: Iterable[tuple[str, str]] = (),
        others: Iterable[tuple[str, str, str, str, str | None]] = (),
    ) -> None:
        self._owners = {owner.id: owner for owner in owners}
        self._cards: dict[str, tuple[str, Card]] = {}
        self._edges = list(edges)
        self._others = {entity_id: (project_id, kind, title, status) for project_id, entity_id, kind, title, status in others}
        for project_id, card in cards:
            self.add(project_id, card)

    def add(self, project_id: str, card: Card) -> None:
        self._cards[card.id] = (project_id, card)

    def get(self, card_id: str) -> Card | None:
        stored = self._cards.get(card_id)
        return None if stored is None else stored[1]

    def owner(self, entity_id: str) -> Owner | None:
        if entity_id in self._cards:
            return self._owners.get(self._cards[entity_id][0])
        if entity_id in self._others:
            return self._owners.get(self._others[entity_id][0])
        return None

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

    def delete(self, card_ids: Sequence[str]) -> None:
        for card_id in card_ids:
            if self._cards.pop(card_id, None) is not None:
                self._edges = [edge for edge in self._edges if card_id not in edge]

    def graph(self) -> Mapping[str, Node]:
        others = {entity_id: Node(kind=kind, title=title, owner=self._owners[project_id], status=status)
                  for entity_id, (project_id, kind, title, status) in self._others.items()}
        cards = {card.id: Node(kind="card", title=card.title, owner=self._owners[project_id], status=card.status,
                               parent_id=card.parent_id, blocked_by=self._blockers_of(card.id))
                 for project_id, card in self._cards.values()}
        return {**others, **cards}

    def _blockers_of(self, card_id: str) -> tuple[str, ...]:
        return tuple(sorted(blocker_id for blocked_id, blocker_id in self._edges if blocked_id == card_id))
```

- [ ] **Step 6: Pass edges and others through the test helper**

Replace `tests/modules/board/application/helpers.py` with:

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
    edges: Iterable[tuple[str, str]] = (),
    others: Iterable[tuple[str, str, str, str, str | None]] = (),
) -> BoardController:
    repo = FakeCardRepo(owners, cards, edges, others)
    service = CardService(repo, FakeCurrentProject(current), FakeClock(now), FakeIdSource(*ids))
    return BoardController(service)
```

- [ ] **Step 7: Write the failing adapter tests**

In `tests/modules/board/adapters/test_db_card_repo.py`:

Add the imports (keeping them sorted): after `from unlit.modules.board.adapters.db_card_repo import DbCardRepo` add `from unlit.modules.board.domain.graph import Node`; after `from unlit.platform.sql.tables.comments import COMMENTS` add `from unlit.platform.sql.tables.documents import DOCUMENTS`.

In the `repo` fixture, replace the migration tuple with:

```python
    client = SqliteClient(path, (Migration(1, (*PROJECTS, *ENTITIES, *CARDS, *ISSUES, *DOCUMENTS, *BLOCKED_BY, *REFS, *COMMENTS,
                                               *TAGS)),))
```

Append at the end of the file:

```python
CLOSED_ID = "98989898-9898-4989-8989-989898989898"
DOC_ID = "d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0"
LOW = "0a0a0a0a-0a0a-4a0a-8a0a-0a0a0a0a0a0a"
HIGH = "f9f9f9f9-f9f9-4f9f-8f9f-f9f9f9f9f9f9"


def test_graph_holds_every_entity_of_every_project_with_its_kind_title_owner_and_status(repo: DbCardRepo, path: Path):
    repo.add(HOME.id, ONE)
    repo.add(HOME.id, UNDER_ONE)
    repo.add(AWAY.id, replace(TWO, title="Far", status="done"))
    _write(path, "INSERT INTO entities (id, kind, project_id) VALUES (?, ?, ?)",
           [(CLOSED_ID, "issue", HOME.id), (DOC_ID, "document", AWAY.id)])
    _write(path, "INSERT INTO issues (id, title, status, created_at, updated_at) VALUES (?, 'shut', 'closed', 't', 't')",
           [(CLOSED_ID,)])
    _write(path, "INSERT INTO documents (id, project_id, title, source_path, stem, content_hash, created_at, updated_at) "
                 "VALUES (?, ?, 'Notes', 'notes.md', 'notes', 'h', 't', 't')", [(DOC_ID, AWAY.id)])
    assert repo.graph() == {
        ONE.id: Node(kind="card", title="t", owner=HOME, status="todo"),
        UNDER_ONE.id: Node(kind="card", title="t", owner=HOME, status="todo", parent_id=ONE.id),
        TWO.id: Node(kind="card", title="Far", owner=AWAY, status="done"),
        ISSUE_ID: Node(kind="issue", title="an issue", owner=AWAY, status="open"),
        CLOSED_ID: Node(kind="issue", title="shut", owner=HOME, status="closed"),
        DOC_ID: Node(kind="document", title="Notes", owner=AWAY, status=None),
    }


def test_blocked_by_reads_back_ascending_whatever_the_insertion_order_and_keeps_a_dangling_target(repo: DbCardRepo, path: Path):
    for card in (ONE, TWO, THREE):
        repo.add(HOME.id, card)
    _blocked(path, (ONE.id, HIGH), (ONE.id, THREE.id), (ONE.id, LOW), (ONE.id, TWO.id))
    graph = repo.graph()
    assert (graph[ONE.id].blocked_by, graph[TWO.id].blocked_by, HIGH in graph, LOW in graph) == (
        (TWO.id, THREE.id, LOW, HIGH), (), False, False)


def test_graph_of_an_empty_store_holds_only_the_seeded_issue(repo: DbCardRepo):
    assert list(repo.graph()) == [ISSUE_ID]
```

- [ ] **Step 8: Run the adapter tests to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/board/adapters/test_db_card_repo.py -q`
Expected: the three new tests FAIL with `AttributeError: 'DbCardRepo' object has no attribute 'graph'`; the others pass.

- [ ] **Step 9: Write `DbCardRepo.graph`**

In `unlit/modules/board/adapters/db_card_repo.py`, add the import (sorted before `published`):

```python
from unlit.modules.board.domain.graph import Node
```

after the line `_QUALIFIED = ...` add:

```python
_GRAPH = (
    "SELECT entities.id, entities.kind, projects.id AS project_id, projects.name AS project_name, "
    "COALESCE(cards.title, issues.title, documents.title) AS title, COALESCE(cards.status, issues.status) AS status, "
    "cards.parent_id FROM entities JOIN projects ON projects.id = entities.project_id "
    "LEFT JOIN cards ON cards.id = entities.id LEFT JOIN issues ON issues.id = entities.id "
    "LEFT JOIN documents ON documents.id = entities.id"
)
```

append to `DbCardRepo` (after `delete`):

```python

    def graph(self) -> Mapping[str, Node]:
        with self._client.connect() as connection:
            rows = connection.execute(_GRAPH).fetchall()
            edges = connection.execute("SELECT card_id, blocks_on_id FROM blocked_by ORDER BY card_id, blocks_on_id").fetchall()
        blocked_by: dict[str, list[str]] = {}
        for edge in edges:
            blocked_by.setdefault(edge["card_id"], []).append(edge["blocks_on_id"])
        return {row["id"]: _node(row, tuple(blocked_by.get(row["id"], ()))) for row in rows}
```

and append after `_card` at the end of the file:

```python


def _node(row, blocked_by: tuple[str, ...]) -> Node:
    owner = Owner(id=row["project_id"], name=row["project_name"])
    if row["kind"] != "card":
        return Node(kind=row["kind"], title=row["title"], owner=owner, status=row["status"])
    return Node(kind="card", title=row["title"], owner=owner, status=row["status"], parent_id=row["parent_id"],
                blocked_by=blocked_by)
```

- [ ] **Step 10: Run the adapter tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/board/adapters/test_db_card_repo.py -q`
Expected: all pass.

### Part C — the use-case tests on the new shapes

- [ ] **Step 11: Rewrite the add-card tests**

Replace `tests/modules/board/application/test_add_card.py` with:

```python
"""Use case: add a card to the current project."""
from dataclasses import replace
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import AN_ID, AWAY, F1_ID, GHOST, HOME, NOW, P1_ID, UNKNOWN, a_card, a_detail
from unlit.modules.board.contract import AddCard, Added, Foreign, Missing, Outside, ShowCard, Shown

HERE = Path("/r/home")
ELSEWHERE = Path("/elsewhere")
NEW = a_card(id=str(AN_ID), title="My card", created_at=NOW.isoformat())
P1 = a_card(id=P1_ID, title="Parent")
F1 = a_card(id=F1_ID, title="Far")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, AddCard(HERE, "My card", None, None), Added(a_detail(NEW)),
                 id="a card with a title only is todo (brd test_cli.py:344, test_core.py:256)"),
    pytest.param({}, AddCard(HERE, "My card", "the details", None), Added(a_detail(replace(NEW, description="the details"))),
                 id="the description is stored (brd test_cli.py:361)"),
    pytest.param({}, AddCard(HERE, "", "", None), Added(a_detail(replace(NEW, title="", description=""))),
                 id="an empty title and description are kept as given"),
    pytest.param({"cards": ((HOME.id, P1),)}, AddCard(HERE, "Child", None, P1_ID),
                 Added(a_detail(replace(NEW, title="Child", parent_id=P1_ID))),
                 id="a child of a card of this project (brd test_core.py:263)"),
    pytest.param({"cards": ((HOME.id, P1),), "edges": ((P1_ID, GHOST),)}, AddCard(HERE, "Child", None, P1_ID),
                 Added(a_detail(replace(NEW, title="Child", parent_id=P1_ID), status="blocked")),
                 id="a child of a blocked parent is added blocked"),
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
    assert isinstance(result, Added) and result.detail.card.created_at == result.detail.card.updated_at == NOW.isoformat()


def test_an_added_card_is_then_shown_in_its_project():
    board = controller()
    board.add(AddCard(HERE, "My card", None, None))
    assert board.show(ShowCard(HERE, NEW.id)) == Shown(a_detail(NEW))


def test_a_new_child_is_listed_by_its_parent():
    board = controller(cards=((HOME.id, P1),))
    board.add(AddCard(HERE, "Child", None, P1_ID))
    assert board.show(ShowCard(HERE, P1_ID)) == Shown(a_detail(P1, (NEW.id,)))


@pytest.mark.parametrize("parent_id", [
    pytest.param(UNKNOWN, id="an unknown parent"),
    pytest.param(F1_ID, id="a parent of another project"),
])
def test_a_refused_card_is_not_stored(parent_id):
    board = controller(cards=((AWAY.id, F1),))
    board.add(AddCard(HERE, "Child", None, parent_id))
    assert board.show(ShowCard(HERE, NEW.id)) == Missing(NEW.id)
```

- [ ] **Step 12: Update the show-card tests**

In `tests/modules/board/application/test_show_card.py`:

1. Run `sed -i 's/CardDetail(/a_detail(/g' tests/modules/board/application/test_show_card.py` (every `CardDetail(card, children, owner)` becomes `a_detail(card, children, owner)`, the same positional meaning).
2. Replace the two import lines from `tests.modules.board.builders` and `unlit.modules.board.contract` with:

```python
from tests.modules.board.builders import AWAY, C1_ID, F1_ID, GHOST, GONE, HOME, I1_ID, I2_ID, K1_ID, K2_ID, a_card, a_detail
from unlit.modules.board.contract import Blocker, Missing, Outside, ShowCard, Shown
```

3. After the line `FAMILY = ((HOME.id, C1), (HOME.id, K2), (HOME.id, K1))` add:

```python
ISSUES = ((AWAY.id, I1_ID, "issue", "Open one", "open"), (HOME.id, I2_ID, "issue", "Closed one", "closed"))
```

4. Insert these rows just before the row with `id="an unknown id is missing (brd test_cli.py:452)"`:

```python
    pytest.param({"cards": ((HOME.id, C1),), "edges": ((C1_ID, GHOST),)}, ShowCard(HERE, C1_ID),
                 Shown(a_detail(C1, status="blocked", blockers=(GONE,))),
                 id="a blocker that is not found blocks (brd test_cli.py:1128)"),
    pytest.param({"cards": ((AWAY.id, F1), (HOME.id, C1)), "edges": ((F1_ID, C1_ID),)}, ShowCard(HERE, F1_ID),
                 Shown(a_detail(F1, (), AWAY, "blocked", (Blocker(C1_ID, "card", HOME, "Card", "todo", False),))),
                 id="a card of another project shows its own blockers (brd test_cli.py:963)"),
    pytest.param({"cards": FAMILY, "edges": ((C1_ID, GHOST),)}, ShowCard(HERE, K1_ID), Shown(a_detail(K1, status="blocked")),
                 id="a child of a blocked parent reads blocked"),
    pytest.param({"cards": ((HOME.id, C1),), "edges": ((C1_ID, I2_ID), (C1_ID, I1_ID)), "others": ISSUES}, ShowCard(HERE, C1_ID),
                 Shown(a_detail(C1, status="blocked", blockers=(Blocker(I1_ID, "issue", AWAY, "Open one", "open", False),
                                                                 Blocker(I2_ID, "issue", HOME, "Closed one", "closed", True)))),
                 id="an open and a closed issue, ascending by id"),
    pytest.param({"cards": ((HOME.id, replace(C1, status="done")),), "edges": ((C1_ID, GHOST),)}, ShowCard(HERE, C1_ID),
                 Shown(a_detail(replace(C1, status="done"), blockers=(GONE,))), id="a done card reads done whatever blocks it"),
```

- [ ] **Step 13: Update the list-cards tests**

In `tests/modules/board/application/test_list_cards.py`:

1. Replace the two import lines from `tests.modules.board.builders` and `unlit.modules.board.contract` with:

```python
from tests.modules.board.builders import AWAY, C1_ID, C2_ID, F1_ID, HOME, K1_ID, K2_ID, LATER, P1_ID, UNKNOWN, a_card, a_detail
from unlit.modules.board.contract import Blocker, Card, CardDetail, ListCards, Listed, Outside
```

2. After the line `F1 = a_card(id=F1_ID, title="Far")` add:

```python
EARLIER = Blocker(C1_ID, "card", HOME, "Earlier", "todo", False)
EARLIER_DONE = Blocker(C1_ID, "card", HOME, "Earlier", "done", True)
```

3. Replace the body of `_d` (`return CardDetail(card, children, HOME)`) with `return a_detail(card, children)`.
4. Insert these rows just before the row with `id="an empty board"`:

```python
    pytest.param({"cards": _home(C1, C2), "edges": ((C2_ID, C1_ID),)}, ListCards(HERE, None, None),
                 Listed((_d(C1), a_detail(C2, status="blocked", blockers=(EARLIER,)))),
                 id="a blocked card is listed with its derived status and its blockers (brd test_cli.py:1077)"),
    pytest.param({"cards": _home(C1, C2), "edges": ((C2_ID, C1_ID),)}, ListCards(HERE, "todo", None),
                 Listed((_d(C1), a_detail(C2, status="blocked", blockers=(EARLIER,)))),
                 id="the filter reads the stored todo and the answer shows blocked"),
    pytest.param({"cards": _home(C1_DONE, C2), "edges": ((C2_ID, C1_ID),)}, ListCards(HERE, None, None),
                 Listed((_d(C1_DONE), a_detail(C2, blockers=(EARLIER_DONE,)))),
                 id="a done blocker releases the card it blocks (brd test_cli.py:1104)"),
```

- [ ] **Step 14: Update the update-card tests**

In `tests/modules/board/application/test_update_card.py`:

1. Replace the import line from `tests.modules.board.builders` with:

```python
from tests.modules.board.builders import AWAY, C1_ID, F1_ID, GHOST, GONE, HOME, K1_ID, K2_ID, NOW, OLD, P1_ID, a_card, a_detail
```

and in the `unlit.modules.board.contract` import list add `Blocker,` as its first name (before `Card,`).
2. Run `sed -i 's/CardDetail(/a_detail(/g' tests/modules/board/application/test_update_card.py` (the annotation `-> CardDetail:` of `_stamped` has no `(` and stays; `CardDetail` stays imported for it).
3. After the line `UNDER_C1 = ...` add:

```python
P1_ENTRY = Blocker(P1_ID, "card", HOME, "Parent", "todo", False)
```

4. Insert these rows just after the row with `id="the answer lists the card's children"`:

```python
    pytest.param({"cards": _home(C1, P1), "edges": ((C1_ID, P1_ID),)}, _update(C1_ID, "New"),
                 Updated(a_detail(replace(C1, title="New", updated_at=STAMP), status="blocked", blockers=(P1_ENTRY,))),
                 id="the blockers are kept after a title change (brd test_cli.py:1094)"),
    pytest.param({"cards": _home(C1), "edges": ((C1_ID, GHOST),)}, _update(C1_ID, status="todo"),
                 Updated(a_detail(replace(C1, updated_at=STAMP), status="blocked", blockers=(GONE,))),
                 id="todo written on a held-back card answers blocked"),
    pytest.param({"cards": _home(C1), "edges": ((C1_ID, GHOST),)}, _update(C1_ID, status="done"),
                 Updated(a_detail(replace(C1, status="done", updated_at=STAMP), blockers=(GONE,))),
                 id="done written on a held-back card answers done"),
    pytest.param({"cards": _home(P1, K1), "edges": ((P1_ID, GHOST),)}, _update(K1_ID, clear=True),
                 Updated(_stamped(K1, parent_id=None)), id="a child taken from a blocked parent reads todo again"),
```

- [ ] **Step 15: Update the delete-card tests**

In `tests/modules/board/application/test_delete_card.py`:

1. Replace the import line from `tests.modules.board.builders` with:

```python
from tests.modules.board.builders import AWAY, C1_ID, C2_ID, F1_ID, G1_ID, HOME, K1_ID, K2_ID, P1_ID, UNKNOWN, a_card, a_detail
```

and remove `CardDetail,` from the `unlit.modules.board.contract` import list.
2. In `test_deleted_cards_are_gone_and_the_others_are_kept`, replace `Shown(CardDetail(C1, (), HOME))` with `Shown(a_detail(C1))`.
3. Append:

```python


def test_deleting_a_blocker_frees_the_card_it_blocked():
    board = controller(cards=_home(C1, C2), edges=((C1_ID, C2_ID),))
    board.delete(_delete(C2_ID))
    assert board.show(ShowCard(HERE, C1_ID)) == Shown(a_detail(C1))
```

(`C2` here is the file's `"Second child"` card whose parent `P1` is not stored; it has no children, so it is deleted alone.)

- [ ] **Step 16: Run the use-case tests to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/board -q`
Expected: FAIL — `TypeError: CardDetail.__init__() missing 2 required positional arguments: 'status' and 'blockers'` raised in `CardService`, and `Added(...)` comparisons failing.

### Part D — service, contract, controller

- [ ] **Step 17: Rewrite the service**

Replace `unlit/modules/board/application/services/card_service.py` with:

```python
from collections.abc import Mapping
from pathlib import Path

from unlit.kernel.identifiers import IdSource
from unlit.kernel.time import Clock
from unlit.modules.board.application.logic.blocker_entries import blocker_entries
from unlit.modules.board.application.logic.deletion_order import deletion_order
from unlit.modules.board.application.logic.derived_status import resolve_status
from unlit.modules.board.application.logic.parent_cycle import closes_a_cycle
from unlit.modules.board.application.ports.card_repo import CardRepo
from unlit.modules.board.application.ports.current_project import CurrentProject
from unlit.modules.board.domain.errors import (
    CardHasChildren,
    CardInOtherProject,
    CardNotFound,
    NoCurrentProject,
    ParentCycle,
)
from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Card, CardDetail, Owner
from unlit.modules.board.domain.status import StoredStatus


class CardService:
    def __init__(self, repo: CardRepo, current: CurrentProject, clock: Clock, ids: IdSource) -> None:
        self._repo = repo
        self._current = current
        self._clock = clock
        self._ids = ids

    def add(self, cwd: Path, title: str, description: str | None, parent_id: str | None) -> CardDetail:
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
        return self._detail(card, project, self._repo.graph())

    def show(self, cwd: Path, card_id: str) -> CardDetail:
        self._project(cwd)
        card = self._repo.get(card_id)
        owner = self._repo.owner(card_id)
        if card is None or owner is None:
            raise CardNotFound(card_id)
        return self._detail(card, owner, self._repo.graph())

    def list_cards(self, cwd: Path, status: str | None, parent_id: str | None) -> tuple[CardDetail, ...]:
        project = self._project(cwd)
        cards = self._repo.in_project(project.id, status, parent_id)
        graph = self._repo.graph()
        return tuple(self._detail(card, project, graph) for card in cards)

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
        return self._stored_detail(card_id, project)

    def delete(self, cwd: Path, card_id: str, cascade: bool) -> tuple[str, ...]:
        project = self._project(cwd)
        self._check_in_project(project, card_id)
        order = deletion_order(card_id, self._repo.in_project(project.id, None, None))
        if len(order) > 1 and not cascade:
            raise CardHasChildren(card_id)
        self._repo.delete(order)
        return order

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

    def _stored_detail(self, card_id: str, owner: Owner) -> CardDetail:
        card = self._repo.get(card_id)
        if card is None:
            raise CardNotFound(card_id)
        return self._detail(card, owner, self._repo.graph())

    def _detail(self, card: Card, owner: Owner, graph: Mapping[str, Node]) -> CardDetail:
        return CardDetail(card=card, children=self._repo.children(card.id), owner=owner, status=resolve_status(card.id, graph),
                          blockers=blocker_entries(card.id, graph))
```

- [ ] **Step 18: `Added` carries the detail**

In `unlit/modules/board/contract/results.py`, replace line 3 with

```python
from unlit.modules.board.domain.published import CardDetail, Owner
```

and replace the `Added` class with:

```python
@dataclass(frozen=True)
class Added:
    detail: CardDetail
```

In `unlit/modules/board/contract/__init__.py`, replace line 21 with

```python
from unlit.modules.board.domain.published import Blocker, Card, CardDetail, Owner
```

and in `__all__` add `"Blocker",` just before `"Card",`.

- [ ] **Step 19: The controller names it a detail**

In `unlit/modules/board/application/controller.py`, in `add`, replace `card = self._service.add(cmd.cwd, cmd.title, cmd.description, cmd.parent_id)` with `detail = self._service.add(cmd.cwd, cmd.title, cmd.description, cmd.parent_id)` and `return Added(card)` with `return Added(detail)`.

- [ ] **Step 20: Run the use-case tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/board -q`
Expected: all pass.

### Part E — rendering

- [ ] **Step 21: Update the rendering tests and write the failing ones**

In `tests/cli/commands/test_board.py`:

1. In the `unlit.modules.board.contract` import list add `Blocker,` just before `Card,`.
2. After the line `FOREIGN = f"no card with id f1 in this project; it belongs to project away ({AWAY.id})"` add:

```python
OWNED = Blocker("b1", "card", AWAY, "Blocker", "todo", False)
GONE = Blocker("g1", None, None, None, "not-found", False)
HELD = CardDetail(C, (), AWAY, "blocked", (OWNED, GONE))
ENTRIES = [{"id": "b1", "kind": "card", "project": {"id": AWAY.id, "name": "away"}, "title": "Blocker", "status": "todo",
            "released": False},
           {"id": "g1", "kind": None, "project": None, "title": None, "status": "not-found", "released": False}]
BLOCKED = {**DETAIL, "status": "blocked", "blocked_by": ["b1", "g1"], "blockers": ENTRIES}
```

3. After `_board` add:

```python


def _d(card: Card, children: tuple[str, ...] = ()) -> CardDetail:
    return CardDetail(card, children, AWAY, card.status, ())
```

4. Make these exact replacements:
   - `Added(C)` → `Added(_d(C))`
   - `Added(replace(C, title="café ✓"))` → `Added(_d(replace(C, title="café ✓")))`
   - in `_sent`: `return Added(Card(str(cmd.cwd), cmd.title, repr(cmd.description), type(cmd).__name__, repr(cmd.parent_id), "t", "t"))` → `return Added(_d(Card(str(cmd.cwd), cmd.title, repr(cmd.description), type(cmd).__name__, repr(cmd.parent_id), "t", "t")))`
   - `Shown(CardDetail(C, ("k1", "k2"), AWAY))` → `Shown(_d(C, ("k1", "k2")))`
   - in `_shown`: `return Shown(CardDetail(Card(str(cmd.cwd), cmd.card_id, None, type(cmd).__name__, None, "t", "t"), (), AWAY))` → `return Shown(_d(Card(str(cmd.cwd), cmd.card_id, None, type(cmd).__name__, None, "t", "t")))`
   - `Listed((CardDetail(C, ("k1",), AWAY), CardDetail(C2, (), AWAY)))` → `Listed((_d(C, ("k1",)), _d(C2)))`
   - in `_listed`: `return Listed((CardDetail(card, (), AWAY),))` → `return Listed((_d(card),))`
   - `Updated(CardDetail(C, (), AWAY))` → `Updated(_d(C))`
   - in `_updated`: `return Updated(CardDetail(card, (), AWAY))` → `return Updated(_d(card))`

   (`_d` takes the detail's status from the card, so the `_sent`/`_shown`/`_listed`/`_updated` probes, which smuggle the command's class name through `Card.status`, still read it back from `data["status"]`.)
5. After `test_a_non_ascii_title_is_escaped_in_json` add:

```python


@pytest.mark.parametrize("args, answers, data", [
    pytest.param(["add", "--title", "t"], {"add": lambda cmd: Added(HELD)}, BLOCKED, id="add"),
    pytest.param(["show", C.id], {"show": lambda cmd: Shown(HELD)}, {**BLOCKED, "project": {"id": AWAY.id, "name": "away"}},
                 id="show, its project last"),
    pytest.param(["list"], {"list_cards": lambda cmd: Listed((HELD,))}, [BLOCKED], id="list"),
    pytest.param(["update", C.id], {"update": lambda cmd: Updated(HELD)}, BLOCKED, id="update"),
])
def test_a_detail_shows_its_derived_status_and_its_blockers_in_order(client, args, answers, data):
    assert client(board=_board(**answers))(args).output == json.dumps({"ok": True, "data": data}) + "\n"
```

- [ ] **Step 22: Run the rendering tests to verify they fail**

Run: `timeout 300 uv run pytest tests/cli/commands/test_board.py -q`
Expected: FAIL — `AttributeError: 'CardDetail' object has no attribute 'id'` (the `add` arm still calls `_detail(card, ())` on the detail) and the new table's rows differing in `status`/`blocked_by`/`blockers`.

- [ ] **Step 23: Render the derived status and the blockers**

In `unlit/cli/commands/board.py`:

1. In the `unlit.modules.board.contract` import list replace `Card,` with the two lines `Blocker,` and `CardDetail,` (in that place: after `Added,`, before `Cyclic,`).
2. In `add`, replace

```python
        case Added(card):
            render(_detail(card, ()), pretty=False)
```

with

```python
        case Added(detail):
            render(_detail(detail), pretty=False)
```

3. In `show`, replace `render({**_detail(detail.card, detail.children), "project": owner}, pretty=False)` with `render({**_detail(detail), "project": owner}, pretty=False)`.
4. In `list_cards`, replace `render([_detail(detail.card, detail.children) for detail in details], pretty=False)` with `render([_detail(detail) for detail in details], pretty=False)`.
5. In `update`, replace `render(_detail(detail.card, detail.children), pretty=False)` with `render(_detail(detail), pretty=False)`.
6. Replace the whole `_detail` function with:

```python
def _detail(detail: CardDetail) -> dict[str, object]:
    card = detail.card
    return {
        "id": card.id,
        "kind": "card",
        "title": card.title,
        "description": card.description,
        "status": detail.status,
        "parent_id": card.parent_id,
        "created_at": card.created_at,
        "updated_at": card.updated_at,
        "blocked_by": [blocker.id for blocker in detail.blockers],
        "blockers": [_blocker(blocker) for blocker in detail.blockers],
        "children": list(detail.children),
        "comments": [],
        "refs": [],
        "referenced_by": [],
    }


def _blocker(blocker: Blocker) -> dict[str, object]:
    project = None if blocker.project is None else {"id": blocker.project.id, "name": blocker.project.name}
    return {"id": blocker.id, "kind": blocker.kind, "project": project, "title": blocker.title, "status": blocker.status,
            "released": blocker.released}
```

- [ ] **Step 24: Run the rendering tests to verify they pass**

Run: `timeout 300 uv run pytest tests/cli/commands/test_board.py -q`
Expected: all pass.

### Part F — acceptance on a seeded store

- [ ] **Step 25: Write the acceptance tests**

Append to `tests/acceptance/test_cards.py` (it already has `_data`, `_error`, `_cards`, `_project`, `_sql`, the `home` fixture, `KEYS`, and imports `sqlite3`, `pytest`, `Path`, `Settings`):

```python
NEVER = "6a6a6a6a-6a6a-4a6a-8a6a-6a6a6a6a6a6a"
SEEDED = "2026-01-02T03:04:05+00:00"
NOT_FOUND = {"id": NEVER, "kind": None, "project": None, "title": None, "status": "not-found", "released": False}


def _block_by_sql(settings: Settings, card_id: str, *blocker_ids: str) -> None:
    for blocker_id in blocker_ids:
        _sql(settings, "INSERT INTO blocked_by (card_id, blocks_on_id) VALUES (?, ?)", card_id, blocker_id)


def _issue_by_sql(settings: Settings, project_id: str, status: str) -> str:
    issue_id = "91919191-9191-4919-8919-919191919191"
    _sql(settings, "INSERT INTO entities (id, kind, project_id) VALUES (?, 'issue', ?)", issue_id, project_id)
    _sql(settings, "INSERT INTO issues (id, title, status, created_at, updated_at) VALUES (?, 'An issue', ?, ?, ?)",
         issue_id, status, SEEDED, SEEDED)
    return issue_id


def _document_by_sql(settings: Settings, project_id: str) -> str:
    document_id = "d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0"
    _sql(settings, "INSERT INTO entities (id, kind, project_id) VALUES (?, 'document', ?)", document_id, project_id)
    _sql(settings, "INSERT INTO documents (id, project_id, title, source_path, stem, content_hash, created_at, updated_at) "
                   "VALUES (?, ?, 'Notes', 'docs/notes.md', 'notes', 'h', ?, ?)", document_id, project_id, SEEDED, SEEDED)
    return document_id


def test_a_card_blocked_by_an_id_never_stored_reads_blocked_with_the_not_found_entry(client, settings, home):
    card = _data(client(["add", "--title", "Mine"]))["id"]
    _block_by_sql(settings, card, NEVER)
    shown = _data(client(["show", card]))
    assert (shown["status"], shown["blocked_by"], shown["blockers"]) == ("blocked", [NEVER], [NOT_FOUND])
    listed = [(item["id"], item["status"], item["blockers"]) for item in _data(client(["list"]))]
    assert listed == [(card, "blocked", [NOT_FOUND])]


def test_list_filters_on_the_stored_status_and_shows_the_derived_one(client, settings, home):
    card = _data(client(["add", "--title", "Mine"]))["id"]
    _block_by_sql(settings, card, NEVER)
    todo = [(item["id"], item["status"]) for item in _data(client(["list", "--status", "todo"]))]
    assert (todo, _data(client(["list", "--status", "blocked"]))) == ([(card, "blocked")], [])


def test_blockers_are_ascending_by_id_whatever_order_they_were_stored_in(client, settings, home):
    card, *others = [_data(client(["add", "--title", title]))["id"] for title in ("X", "A", "B")]
    _block_by_sql(settings, card, *sorted(others, reverse=True))
    answers = [_data(client(["show", card])), _data(client(["list"]))[0], _data(client(["update", card, "--title", "Y"]))]
    assert [(answer["blocked_by"], [entry["id"] for entry in answer["blockers"]]) for answer in answers] == [
        (sorted(others), sorted(others))] * 3


def test_an_issue_of_another_project_blocks_while_open(client, settings, tmp_path: Path, monkeypatch, home):
    mine = _data(client(["add", "--title", "Mine"]))["id"]
    away = _project(client, tmp_path / "away", monkeypatch)
    monkeypatch.chdir(tmp_path / "home")
    issue = _issue_by_sql(settings, away["id"], "open")
    _block_by_sql(settings, mine, issue)
    entry = {"id": issue, "kind": "issue", "project": {"id": away["id"], "name": "away"}, "title": "An issue", "status": "open",
             "released": False}
    shown = _data(client(["show", mine]))
    assert (shown["status"], shown["blockers"]) == ("blocked", [entry])
    _sql(settings, "UPDATE issues SET status = 'closed' WHERE id = ?", issue)
    shown = _data(client(["show", mine]))
    assert (shown["status"], shown["blockers"]) == ("todo", [{**entry, "status": "closed", "released": True}])


def test_a_stored_edge_to_a_document_shows_it_and_never_blocks(client, settings, tmp_path: Path, monkeypatch, home):
    mine = _data(client(["add", "--title", "Mine"]))["id"]
    away = _project(client, tmp_path / "away", monkeypatch)
    monkeypatch.chdir(tmp_path / "home")
    document = _document_by_sql(settings, away["id"])
    _block_by_sql(settings, mine, document)
    shown = _data(client(["show", mine]))
    entry = {"id": document, "kind": "document", "project": {"id": away["id"], "name": "away"}, "title": "Notes", "status": None,
             "released": True}
    assert (shown["status"], shown["blockers"]) == ("todo", [entry])


def test_a_blocker_whose_project_is_forgotten_reads_not_found_and_blocks(client, settings, tmp_path: Path, monkeypatch, home):
    mine = _data(client(["add", "--title", "Mine"]))["id"]
    away = _project(client, tmp_path / "away", monkeypatch)
    theirs = _data(client(["add", "--title", "Theirs"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    _block_by_sql(settings, mine, theirs)
    assert _data(client(["show", mine]))["blockers"][0]["project"] == {"id": away["id"], "name": "away"}
    _data(client(["forget", "--project", away["id"]]))
    shown = _data(client(["show", mine]))
    assert (shown["status"], shown["blocked_by"], shown["blockers"]) == ("blocked", [theirs], [{**NOT_FOUND, "id": theirs}])
    assert [(item["id"], item["status"]) for item in _data(client(["list"]))] == [(mine, "blocked")]


def test_a_child_of_a_blocked_parent_reads_blocked_and_update_answers_the_derived_status(client, settings, home):
    parent = _data(client(["add", "--title", "P"]))["id"]
    _block_by_sql(settings, parent, NEVER)
    child = _data(client(["add", "--title", "K", "--parent", parent]))
    assert (child["status"], child["blockers"]) == ("blocked", [])
    answers = [_data(client(["update", parent, "--status", status]))["status"] for status in ("todo", "done")]
    assert (answers, _data(client(["show", child["id"]]))["status"]) == (["blocked", "done"], "todo")
```

- [ ] **Step 26: Run the acceptance tests**

Run: `timeout 300 uv run pytest tests/acceptance/test_cards.py -q`
Expected: all pass (the code is already in place; these pin it end to end). If `test_a_blocker_whose_project_is_forgotten_...` fails because `forget` left the other project's cards, stop and report it: 02.2.3's `forget` must delete them, and this subtask does not change it.

- [ ] **Step 27: Run the three gates**

Run: `timeout 300 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `All checks passed!`; `OK: no violations` with nothing under `strict:`.

- [ ] **Step 28: Commit**

```bash
git add unlit/modules/board/domain/published.py unlit/modules/board/application/ports/card_repo.py \
        unlit/modules/board/adapters/db_card_repo.py unlit/modules/board/application/services/card_service.py \
        unlit/modules/board/contract/results.py unlit/modules/board/contract/__init__.py \
        unlit/modules/board/application/controller.py unlit/cli/commands/board.py \
        tests/fakes/fake_card_repo.py tests/modules/board/application/helpers.py tests/modules/board/builders.py \
        tests/modules/board/domain/test_published.py tests/modules/board/application/test_add_card.py \
        tests/modules/board/application/test_show_card.py tests/modules/board/application/test_list_cards.py \
        tests/modules/board/application/test_update_card.py tests/modules/board/application/test_delete_card.py \
        tests/modules/board/adapters/test_db_card_repo.py tests/cli/commands/test_board.py tests/acceptance/test_cards.py
git commit -m "feat: every card detail carries brd's derived status and its blockers, ascending by id"
```

---

## Task 3: `unlit block`, `unlit unblock`, `unlit add --blocked-by`

The writes, checked in `brd`'s order. Green alone.

**Files:**
- Modify: `unlit/modules/board/domain/errors.py` (append)
- Modify: `unlit/modules/board/application/ports/card_repo.py` (`add`; append `block`, `unblock`)
- Modify: `unlit/modules/board/adapters/db_card_repo.py` (`add`; append `block`, `unblock`)
- Modify: `tests/fakes/fake_card_repo.py` (`add`; append `block`, `unblock`)
- Modify: `unlit/modules/board/contract/commands.py`, `results.py`, `__init__.py` (whole files)
- Modify: `unlit/modules/board/application/services/card_service.py` (whole file)
- Modify: `unlit/modules/board/application/controller.py` (whole file)
- Modify: `unlit/cli/commands/board.py` (whole file)
- Modify: `tests/modules/board/application/test_add_card.py` (whole file)
- Create: `tests/modules/board/application/test_block_card.py`, `tests/modules/board/application/test_unblock_card.py`
- Modify: `tests/modules/board/adapters/test_db_card_repo.py` (append)
- Modify: `tests/cli/commands/test_board.py`
- Modify: `tests/acceptance/test_cards.py` (append)

**Interfaces:**
- Consumes (Tasks 1-2): `closes_a_block_cycle(card_id, blocker_id, graph) -> bool`; `CardRepo.graph()`; `CardService._project`, `_check_in_project`, `_stored_detail(card_id, owner)`, `_detail(card, owner, graph)`; `FakeCardRepo(owners, cards, edges, others)`; `controller(..., edges, others)`; builders `GHOST`, `GONE`, `I1_ID`, `D1_ID`, `I1_OPEN`, `I1_CLOSED`, `D1_DOC`, `a_detail`; test-board `_d`, `HELD`, `BLOCKED`; acceptance `NEVER`, `_block_by_sql`, `_issue_by_sql`, `_document_by_sql`.
- Produces:
  - `UnknownBlocker(blocker_id)` (`.blocker_id`), `UnfitBlocker(blocker_id, kind)` (`.blocker_id`, `.kind`), `BlockCycle(card_id, blocker_id)` (`.card_id`, `.blocker_id`).
  - `CardRepo.add(self, project_id: str, card: Card, blocked_by: Sequence[str] = ()) -> None`, `CardRepo.block(self, card_id: str, blocker_id: str) -> None`, `CardRepo.unblock(self, card_id: str, blocker_id: str) -> None` (port, adapter, fake; the fake raises `ValueError` where the adapter raises `sqlite3.IntegrityError`).
  - `AddCard(cwd, title, description, parent_id, blocked_by: tuple[str, ...])`; `BlockCard(cwd: Path, card_id: str, blocker_id: str)`; `UnblockCard(cwd: Path, card_id: str, blocker_id: str)`.
  - `Blocked(detail)`, `Unblocked(detail)`, `Unknown(blocker_id: str)`, `Unfit(kind: str)`, `Looped(card_id: str, blocker_id: str)`; `AddCardResult = Added | Outside | Missing | Foreign | Unknown | Unfit`; `BlockCardResult = Blocked | Outside | Missing | Foreign | Unknown | Unfit | Looped`; `UnblockCardResult = Unblocked | Outside | Missing | Foreign`.
  - `CardService.add(cwd, title, description, parent_id, blocked_by: Sequence[str]) -> CardDetail`, `CardService.block(cwd, card_id, blocker_id) -> CardDetail`, `CardService.unblock(cwd, card_id, blocker_id) -> CardDetail`.
  - `BoardController.block(cmd: BlockCard) -> BlockCardResult`, `BoardController.unblock(cmd: UnblockCard) -> UnblockCardResult`.
  - CLI `block(ctx, card_id, by)`, `unblock(ctx, card_id, by)`, `add(..., blocked_by: list[str])`; `register` adds `add, show, list, update, delete, block, unblock`.

- [ ] **Step 1: Check the placement of the new test files**

Run: `uv run xarch where tests/modules/board/application/test_block_card.py && uv run xarch where tests/modules/board/application/test_unblock_card.py`
Expected: both the integration tier, mirroring `application/controller.py`, fakes allowed.

### Part A — the store writes the edges

- [ ] **Step 2: Write the failing adapter tests**

Append to `tests/modules/board/adapters/test_db_card_repo.py`:

```python
def test_add_stores_an_edge_to_each_blocker_and_graph_reads_them_ascending(repo: DbCardRepo, path: Path):
    repo.add(HOME.id, ONE)
    repo.add(HOME.id, TWO)
    repo.add(HOME.id, THREE, (TWO.id, ONE.id))
    assert (_edges(path)[0], repo.graph()[THREE.id].blocked_by) == ([(THREE.id, ONE.id), (THREE.id, TWO.id)], (ONE.id, TWO.id))


def test_add_with_a_blocker_given_twice_raises_and_stores_neither_the_card_nor_an_edge(repo: DbCardRepo, path: Path):
    repo.add(HOME.id, ONE)
    with pytest.raises(sqlite3.IntegrityError):
        repo.add(HOME.id, TWO, (ONE.id, ONE.id))
    assert (repo.get(TWO.id), _plain(path, "SELECT id FROM entities WHERE id = ?", TWO.id), _edges(path)[0]) == (None, [], [])


def test_add_without_blockers_stores_no_edge(repo: DbCardRepo, path: Path):
    repo.add(HOME.id, ONE)
    assert (repo.get(ONE.id), _edges(path)[0]) == (ONE, [])


def test_block_stores_the_edge_for_a_plain_connection_and_leaves_the_card_as_it_was(repo: DbCardRepo, path: Path):
    repo.add(HOME.id, ONE)
    repo.add(HOME.id, TWO)
    repo.block(ONE.id, TWO.id)
    assert (_edges(path)[0], repo.get(ONE.id)) == ([(ONE.id, TWO.id)], ONE)


def test_a_repeated_block_raises_and_keeps_one_edge(repo: DbCardRepo, path: Path):
    repo.add(HOME.id, ONE)
    repo.add(HOME.id, TWO)
    repo.block(ONE.id, TWO.id)
    with pytest.raises(sqlite3.IntegrityError):
        repo.block(ONE.id, TWO.id)
    assert _edges(path)[0] == [(ONE.id, TWO.id)]


def test_a_failed_block_leaves_no_lock_behind(repo: DbCardRepo, path: Path):
    for card in (ONE, TWO, THREE):
        repo.add(HOME.id, card)
    repo.block(ONE.id, TWO.id)
    with pytest.raises(sqlite3.IntegrityError):
        repo.block(ONE.id, TWO.id)
    repo.block(ONE.id, THREE.id)
    assert _edges(path)[0] == [(ONE.id, TWO.id), (ONE.id, THREE.id)]


def test_unblock_removes_only_that_edge(repo: DbCardRepo, path: Path):
    for card in (ONE, TWO, THREE):
        repo.add(HOME.id, card)
    _blocked(path, (ONE.id, TWO.id), (ONE.id, THREE.id), (TWO.id, THREE.id))
    repo.unblock(ONE.id, TWO.id)
    assert _edges(path)[0] == [(ONE.id, THREE.id), (TWO.id, THREE.id)]


def test_unblock_of_an_edge_not_stored_changes_nothing(repo: DbCardRepo, path: Path):
    repo.add(HOME.id, ONE)
    _blocked(path, (ONE.id, TWO.id))
    repo.unblock(ONE.id, UNKNOWN)
    assert _edges(path)[0] == [(ONE.id, TWO.id)]
```

- [ ] **Step 3: Run them to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/board/adapters/test_db_card_repo.py -q`
Expected: the new tests FAIL — `TypeError: DbCardRepo.add() takes 3 positional arguments but 4 were given` and `AttributeError: 'DbCardRepo' object has no attribute 'block'` / `'unblock'`.

- [ ] **Step 4: Extend the port**

In `unlit/modules/board/application/ports/card_repo.py`, replace the `add` method with:

```python
    def add(self, project_id: str, card: Card, blocked_by: Sequence[str] = ()) -> None:
        """Store `card` as an entity of the project whose id is `project_id`, with an edge from it to each id of
        `blocked_by`, in order, all in one atomic step: both its rows and every edge, or nothing, a refused edge (an id
        given twice) raising."""
        ...
```

and append after `graph`:

```python

    def block(self, card_id: str, blocker_id: str) -> None:
        """Store the edge saying the card `card_id` is blocked by `blocker_id`. A pair already stored is refused:
        nothing is stored and it raises."""
        ...

    def unblock(self, card_id: str, blocker_id: str) -> None:
        """Delete the edge saying the card `card_id` is blocked by `blocker_id` when it is stored; nothing otherwise."""
        ...
```

- [ ] **Step 5: Write the adapter's edges**

In `unlit/modules/board/adapters/db_card_repo.py`, replace `add` with:

```python
    def add(self, project_id: str, card: Card, blocked_by: Sequence[str] = ()) -> None:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                connection.execute("INSERT INTO entities (id, kind, project_id) VALUES (?, 'card', ?)", (card.id, project_id))
                connection.execute(
                    f"INSERT INTO cards ({_COLUMNS}) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (card.id, card.title, card.description, card.status, card.parent_id, card.created_at, card.updated_at),
                )
                connection.executemany(
                    "INSERT INTO blocked_by (card_id, blocks_on_id) VALUES (?, ?)", [(card.id, blocker_id) for blocker_id in blocked_by]
                )
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
```

and append to `DbCardRepo` after `graph`:

```python

    def block(self, card_id: str, blocker_id: str) -> None:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                connection.execute("INSERT INTO blocked_by (card_id, blocks_on_id) VALUES (?, ?)", (card_id, blocker_id))
                connection.commit()
            except BaseException:
                connection.rollback()
                raise

    def unblock(self, card_id: str, blocker_id: str) -> None:
        with self._client.connect() as connection:
            try:
                connection.execute("DELETE FROM blocked_by WHERE card_id = ? AND blocks_on_id = ?", (card_id, blocker_id))
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
```

- [ ] **Step 6: Run the adapter tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/board/adapters/test_db_card_repo.py -q`
Expected: all pass.

- [ ] **Step 7: Extend the fake**

In `tests/fakes/fake_card_repo.py`, replace `add` with:

```python
    def add(self, project_id: str, card: Card, blocked_by: Sequence[str] = ()) -> None:
        edges = [(card.id, blocker_id) for blocker_id in blocked_by]
        if len(set(edges)) < len(edges):
            raise ValueError(f"a blocker is given twice for card {card.id}")
        self._cards[card.id] = (project_id, card)
        self._edges.extend(edges)
```

and append after `graph` (before `_blockers_of`):

```python

    def block(self, card_id: str, blocker_id: str) -> None:
        if (card_id, blocker_id) in self._edges:
            raise ValueError(f"card {card_id} is already blocked by {blocker_id}")
        self._edges.append((card_id, blocker_id))

    def unblock(self, card_id: str, blocker_id: str) -> None:
        self._edges = [edge for edge in self._edges if edge != (card_id, blocker_id)]
```

### Part B — the use cases

- [ ] **Step 8: Write the failing block-card tests**

Create `tests/modules/board/application/test_block_card.py`:

```python
"""Use case: mark a card of the current project as blocked by a card or an issue of any project."""
from dataclasses import replace
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import (
    AWAY,
    C1_ID,
    C2_ID,
    D1_DOC,
    D1_ID,
    F1_ID,
    GHOST,
    HOME,
    I1_CLOSED,
    I1_ID,
    I1_OPEN,
    K2_ID,
    LATER,
    UNKNOWN,
    a_card,
    a_detail,
)
from unlit.modules.board.contract import (
    BlockCard,
    Blocked,
    Blocker,
    Card,
    Foreign,
    Looped,
    Missing,
    Outside,
    ShowCard,
    Shown,
    Unfit,
    Unknown,
)

HERE = Path("/r/home")
C1 = a_card(id=C1_ID, title="Mine")
C2 = a_card(id=C2_ID, title="Theirs")
K2 = a_card(id=K2_ID, title="Other")
CHILD = a_card(id=K2_ID, title="Child", parent_id=C1_ID, created_at=LATER)
F1 = a_card(id=F1_ID, title="Far")
BY_C2 = Blocker(C2_ID, "card", HOME, "Theirs", "todo", False)
BY_K2 = Blocker(K2_ID, "card", HOME, "Other", "todo", False)


def _home(*cards: Card) -> tuple[tuple[str, Card], ...]:
    return tuple((HOME.id, card) for card in cards)


def _block(card_id: str, blocker_id: str, cwd: Path = HERE) -> BlockCard:
    return BlockCard(cwd, card_id, blocker_id)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"cards": _home(C1, C2)}, _block(C1_ID, C2_ID), Blocked(a_detail(C1, status="blocked", blockers=(BY_C2,))),
                 id="by a todo card (brd test_core.py:309, test_cli.py:579)"),
    pytest.param({"cards": _home(C1, replace(C2, status="done"))}, _block(C1_ID, C2_ID),
                 Blocked(a_detail(C1, blockers=(Blocker(C2_ID, "card", HOME, "Theirs", "done", True),))),
                 id="by a done card (brd test_cli.py:1104)"),
    pytest.param({"cards": (*_home(C1), (AWAY.id, F1))}, _block(C1_ID, F1_ID),
                 Blocked(a_detail(C1, status="blocked", blockers=(Blocker(F1_ID, "card", AWAY, "Far", "todo", False),))),
                 id="by a card of another project (brd test_cli.py:963, test_project_scope.py:313)"),
    pytest.param({"cards": _home(C1), "others": (I1_OPEN,)}, _block(C1_ID, I1_ID),
                 Blocked(a_detail(C1, status="blocked", blockers=(Blocker(I1_ID, "issue", AWAY, "An issue", "open", False),))),
                 id="by an open issue of another project (brd test_project_scope.py:313)"),
    pytest.param({"cards": _home(C1), "others": (I1_CLOSED,)}, _block(C1_ID, I1_ID),
                 Blocked(a_detail(C1, blockers=(Blocker(I1_ID, "issue", AWAY, "An issue", "closed", True),))),
                 id="by a closed issue"),
    pytest.param({"cards": _home(C1, C2, K2), "edges": ((C1_ID, K2_ID),)}, _block(C1_ID, C2_ID),
                 Blocked(a_detail(C1, status="blocked", blockers=(BY_C2, BY_K2))), id="a second blocker, ascending by id"),
    pytest.param({"cards": _home(C1, CHILD, C2)}, _block(C1_ID, C2_ID),
                 Blocked(a_detail(C1, (K2_ID,), status="blocked", blockers=(BY_C2,))), id="a card with children keeps them"),
    pytest.param({"cards": _home(C1), "current": None}, _block(UNKNOWN, UNKNOWN, Path("/elsewhere")), Outside("/elsewhere"),
                 id="outside every project, before any other check"),
    pytest.param({"cards": _home(C2)}, _block(UNKNOWN, C2_ID), Missing(UNKNOWN), id="an unknown card (brd test_core.py:433)"),
    pytest.param({}, _block(UNKNOWN, GHOST), Missing(UNKNOWN), id="an unknown card before an unknown blocker"),
    pytest.param({"cards": _home(C2), "others": (I1_OPEN,)}, _block(I1_ID, C2_ID), Missing(I1_ID), id="an issue is not a card"),
    pytest.param({"cards": ((AWAY.id, F1), *_home(C1))}, _block(F1_ID, C1_ID), Foreign(F1_ID, AWAY),
                 id="a card of another project (brd test_cli.py:956)"),
    pytest.param({"cards": ((AWAY.id, F1),)}, _block(F1_ID, GHOST), Foreign(F1_ID, AWAY), id="a foreign card before an unknown blocker"),
    pytest.param({"cards": _home(C1)}, _block(C1_ID, GHOST), Unknown(GHOST),
                 id="an unknown blocker (brd test_core.py:439, test_project_scope.py:300)"),
    pytest.param({"cards": _home(C1, C2)}, _block(C1_ID, C2_ID[:8]), Unknown(C2_ID[:8]), id="a blocker is matched exactly"),
    pytest.param({"cards": _home(C1)}, _block(C1_ID, ""), Unknown(""), id="an empty blocker id is looked up"),
    pytest.param({"cards": _home(C1), "others": (D1_DOC,)}, _block(C1_ID, D1_ID), Unfit("document"),
                 id="a document cannot block (brd test_project_scope.py:294,325)"),
    pytest.param({"cards": _home(C1, C2), "edges": ((C2_ID, C1_ID),)}, _block(C1_ID, C2_ID), Looped(C1_ID, C2_ID),
                 id="a direct cycle (brd test_core.py:316, test_cli.py:592)"),
    pytest.param({"cards": _home(C1)}, _block(C1_ID, C1_ID), Looped(C1_ID, C1_ID), id="itself (brd test_project_scope.py:335)"),
    pytest.param({"cards": (*_home(C1, C2), (AWAY.id, F1)), "edges": ((C1_ID, F1_ID), (F1_ID, C2_ID))}, _block(C2_ID, C1_ID),
                 Looped(C2_ID, C1_ID), id="a cycle through another project (brd test_project_scope.py:387)"),
])
def test_block_card(given, when, then):
    assert controller(**given).block(when) == then


@pytest.mark.parametrize("state, refused, card_id", [
    pytest.param({"cards": _home(C2)}, _block(UNKNOWN, C2_ID), C2_ID, id="an unknown card"),
    pytest.param({"cards": (*_home(C1), (AWAY.id, F1))}, _block(F1_ID, C1_ID), F1_ID, id="a card of another project"),
    pytest.param({"cards": _home(C1)}, _block(C1_ID, GHOST), C1_ID, id="an unknown blocker"),
    pytest.param({"cards": _home(C1), "others": (D1_DOC,)}, _block(C1_ID, D1_ID), C1_ID, id="a document (brd test_project_scope.py:325)"),
    pytest.param({"cards": _home(C1, C2), "edges": ((C2_ID, C1_ID),)}, _block(C1_ID, C2_ID), C1_ID,
                 id="a cycle (brd test_project_scope.py:335)"),
])
def test_a_refused_block_writes_nothing(state, refused, card_id):
    board = controller(**state)
    before = board.show(ShowCard(HERE, card_id))
    board.block(refused)
    assert board.show(ShowCard(HERE, card_id)) == before


def test_a_block_is_stored_and_does_not_stamp_the_card():
    board = controller(cards=_home(C1, C2))
    board.block(_block(C1_ID, C2_ID))
    assert board.show(ShowCard(HERE, C1_ID)) == Shown(a_detail(C1, status="blocked", blockers=(BY_C2,)))
```

(`a_detail(C1, ...)` holds `C1` exactly as built, `updated_at` the builder's `OLD`, never the clock's `NOW`: equality pins that `block` does not stamp.)

- [ ] **Step 9: Write the failing unblock-card tests**

Create `tests/modules/board/application/test_unblock_card.py`:

```python
"""Use case: remove a blocked-by edge from a card of the current project, whatever the blocker is."""
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import AWAY, C1_ID, C2_ID, F1_ID, GHOST, HOME, K2_ID, UNKNOWN, a_card, a_detail
from unlit.modules.board.contract import Blocker, Card, Foreign, Missing, Outside, ShowCard, Shown, UnblockCard, Unblocked

HERE = Path("/r/home")
C1 = a_card(id=C1_ID, title="Mine")
C2 = a_card(id=C2_ID, title="Theirs")
K2 = a_card(id=K2_ID, title="Other")
F1 = a_card(id=F1_ID, title="Far")
BY_K2 = Blocker(K2_ID, "card", HOME, "Other", "todo", False)


def _home(*cards: Card) -> tuple[tuple[str, Card], ...]:
    return tuple((HOME.id, card) for card in cards)


def _unblock(card_id: str, blocker_id: str, cwd: Path = HERE) -> UnblockCard:
    return UnblockCard(cwd, card_id, blocker_id)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"cards": _home(C1, C2), "edges": ((C1_ID, C2_ID),)}, _unblock(C1_ID, C2_ID), Unblocked(a_detail(C1)),
                 id="the edge is removed (brd test_core.py:324, test_cli.py:579)"),
    pytest.param({"cards": _home(C1, C2, K2), "edges": ((C1_ID, C2_ID), (C1_ID, K2_ID))}, _unblock(C1_ID, C2_ID),
                 Unblocked(a_detail(C1, status="blocked", blockers=(BY_K2,))), id="one of two edges is removed"),
    pytest.param({"cards": _home(C1), "edges": ((C1_ID, GHOST),)}, _unblock(C1_ID, GHOST), Unblocked(a_detail(C1)),
                 id="an edge to an id that is not found is removed (brd test_core.py:222)"),
    pytest.param({"cards": _home(C1, C2)}, _unblock(C1_ID, C2_ID), Unblocked(a_detail(C1)),
                 id="an edge that is not stored is a silent success"),
    pytest.param({"cards": _home(C1)}, _unblock(C1_ID, "nope"), Unblocked(a_detail(C1)), id="the blocker is not looked up"),
    pytest.param({"cards": (*_home(C1), (AWAY.id, F1)), "edges": ((C1_ID, F1_ID),)}, _unblock(C1_ID, F1_ID), Unblocked(a_detail(C1)),
                 id="an edge to a card of another project (brd test_cli.py:1020)"),
    pytest.param({"cards": _home(C1), "current": None}, _unblock(C1_ID, C2_ID, Path("/elsewhere")), Outside("/elsewhere"),
                 id="outside every project, before any other check"),
    pytest.param({}, _unblock(UNKNOWN, C2_ID), Missing(UNKNOWN), id="an unknown card (brd test_core.py:445)"),
    pytest.param({"cards": (*_home(C1), (AWAY.id, F1)), "edges": ((F1_ID, C1_ID),)}, _unblock(F1_ID, C1_ID), Foreign(F1_ID, AWAY),
                 id="a card of another project (brd test_cli.py:956)"),
])
def test_unblock_card(given, when, then):
    assert controller(**given).unblock(when) == then


def test_a_refused_unblock_keeps_the_edge():
    board = controller(cards=(*_home(C1), (AWAY.id, F1)), edges=((F1_ID, C1_ID),))
    board.unblock(_unblock(F1_ID, C1_ID))
    shown = Shown(a_detail(F1, (), AWAY, "blocked", (Blocker(C1_ID, "card", HOME, "Mine", "todo", False),)))
    assert board.show(ShowCard(HERE, F1_ID)) == shown
```

- [ ] **Step 10: Rewrite the add-card tests with blockers**

Replace `tests/modules/board/application/test_add_card.py` with:

```python
"""Use case: add a card to the current project, optionally blocked by cards and issues of any project."""
from dataclasses import replace
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import (
    AN_ID,
    AWAY,
    C2_ID,
    D1_DOC,
    D1_ID,
    F1_ID,
    GHOST,
    HOME,
    I1_ID,
    I1_OPEN,
    K2_ID,
    NOW,
    P1_ID,
    UNKNOWN,
    a_card,
    a_detail,
)
from unlit.modules.board.contract import AddCard, Added, Blocker, Foreign, Missing, Outside, ShowCard, Shown, Unfit, Unknown

HERE = Path("/r/home")
ELSEWHERE = Path("/elsewhere")
NEW = a_card(id=str(AN_ID), title="My card", created_at=NOW.isoformat())
P1 = a_card(id=P1_ID, title="Parent")
F1 = a_card(id=F1_ID, title="Far")
C2 = a_card(id=C2_ID, title="Second")
K2 = a_card(id=K2_ID, title="Other")
BY_C2 = Blocker(C2_ID, "card", HOME, "Second", "todo", False)
BY_K2 = Blocker(K2_ID, "card", HOME, "Other", "todo", False)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, AddCard(HERE, "My card", None, None, ()), Added(a_detail(NEW)),
                 id="a card with a title only is todo (brd test_cli.py:344, test_core.py:256)"),
    pytest.param({}, AddCard(HERE, "My card", "the details", None, ()), Added(a_detail(replace(NEW, description="the details"))),
                 id="the description is stored (brd test_cli.py:361)"),
    pytest.param({}, AddCard(HERE, "", "", None, ()), Added(a_detail(replace(NEW, title="", description=""))),
                 id="an empty title and description are kept as given"),
    pytest.param({"cards": ((HOME.id, P1),)}, AddCard(HERE, "Child", None, P1_ID, ()),
                 Added(a_detail(replace(NEW, title="Child", parent_id=P1_ID))),
                 id="a child of a card of this project (brd test_core.py:263)"),
    pytest.param({"cards": ((HOME.id, P1),), "edges": ((P1_ID, GHOST),)}, AddCard(HERE, "Child", None, P1_ID, ()),
                 Added(a_detail(replace(NEW, title="Child", parent_id=P1_ID), status="blocked")),
                 id="a child of a blocked parent is added blocked"),
    pytest.param({"cards": ((HOME.id, C2),)}, AddCard(HERE, "My card", None, None, (C2_ID,)),
                 Added(a_detail(NEW, status="blocked", blockers=(BY_C2,))),
                 id="a todo card blocks it (brd test_cli.py:369, test_core.py:263)"),
    pytest.param({"cards": ((HOME.id, C2), (HOME.id, K2))}, AddCard(HERE, "My card", None, None, (K2_ID, C2_ID)),
                 Added(a_detail(NEW, status="blocked", blockers=(BY_C2, BY_K2))), id="several blockers, shown ascending"),
    pytest.param({"cards": ((AWAY.id, F1),), "others": (I1_OPEN,)}, AddCard(HERE, "My card", None, None, (F1_ID, I1_ID)),
                 Added(a_detail(NEW, status="blocked", blockers=(Blocker(I1_ID, "issue", AWAY, "An issue", "open", False),
                                                                  Blocker(F1_ID, "card", AWAY, "Far", "todo", False)))),
                 id="a card of another project and an open issue (brd test_project_scope.py:319)"),
    pytest.param({}, AddCard(HERE, "Child", None, UNKNOWN, ()), Missing(UNKNOWN),
                 id="an unknown parent is missing (brd test_cli.py:353, test_core.py:271)"),
    pytest.param({}, AddCard(HERE, "Child", None, "", ()), Missing(""), id="an empty parent id is looked up, not ignored"),
    pytest.param({"cards": ((AWAY.id, F1),)}, AddCard(HERE, "t", None, F1_ID, ()), Foreign(F1_ID, AWAY),
                 id="a parent of another project is foreign (brd test_cli.py:943, test_project_scope.py:202)"),
    pytest.param({}, AddCard(HERE, "My card", None, None, (GHOST,)), Unknown(GHOST),
                 id="an unknown blocker (brd test_cli.py:382, test_core.py:277)"),
    pytest.param({"cards": ((HOME.id, C2),), "others": (D1_DOC,)}, AddCard(HERE, "My card", None, None, (C2_ID, GHOST, D1_ID)),
                 Unknown(GHOST), id="the first bad blocker is named"),
    pytest.param({"others": (D1_DOC,)}, AddCard(HERE, "My card", None, None, (D1_ID,)), Unfit("document"),
                 id="a document cannot block (brd test_project_scope.py:325)"),
    pytest.param({}, AddCard(HERE, "Child", None, UNKNOWN, (GHOST,)), Missing(UNKNOWN), id="the parent is checked before the blockers"),
    pytest.param({"current": None}, AddCard(ELSEWHERE, "X", None, None, ()), Outside("/elsewhere"),
                 id="outside every project (brd test_cli.py:395)"),
    pytest.param({"current": None}, AddCard(ELSEWHERE, "X", None, "nope", (GHOST,)), Outside("/elsewhere"),
                 id="outside wins over a bad parent and a bad blocker"),
])
def test_add_card(given, when, then):
    assert controller(**given).add(when) == then


def test_a_new_card_is_created_and_updated_at_the_same_moment():
    result = controller().add(AddCard(HERE, "My card", None, None, ()))
    assert isinstance(result, Added) and result.detail.card.created_at == result.detail.card.updated_at == NOW.isoformat()


def test_an_added_card_is_then_shown_in_its_project():
    board = controller()
    board.add(AddCard(HERE, "My card", None, None, ()))
    assert board.show(ShowCard(HERE, NEW.id)) == Shown(a_detail(NEW))


def test_a_new_child_is_listed_by_its_parent():
    board = controller(cards=((HOME.id, P1),))
    board.add(AddCard(HERE, "Child", None, P1_ID, ()))
    assert board.show(ShowCard(HERE, P1_ID)) == Shown(a_detail(P1, (NEW.id,)))


def test_an_added_card_keeps_its_blockers():
    board = controller(cards=((HOME.id, C2),))
    board.add(AddCard(HERE, "My card", None, None, (C2_ID,)))
    assert board.show(ShowCard(HERE, NEW.id)) == Shown(a_detail(NEW, status="blocked", blockers=(BY_C2,)))


@pytest.mark.parametrize("parent_id, blocked_by", [
    pytest.param(UNKNOWN, (), id="an unknown parent"),
    pytest.param(F1_ID, (), id="a parent of another project"),
    pytest.param(None, (GHOST,), id="an unknown blocker"),
    pytest.param(None, (D1_ID,), id="a document as a blocker"),
])
def test_a_refused_card_is_not_stored(parent_id, blocked_by):
    board = controller(cards=((AWAY.id, F1),), others=(D1_DOC,))
    board.add(AddCard(HERE, "Child", None, parent_id, blocked_by))
    assert board.show(ShowCard(HERE, NEW.id)) == Missing(NEW.id)
```

- [ ] **Step 11: Run the use-case tests to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/board/application -q`
Expected: collection errors, `ImportError: cannot import name 'BlockCard' from 'unlit.modules.board.contract'` (and `UnblockCard`, `Unknown`, `Unfit`); `test_add_card.py` fails on `AddCard` taking 5 arguments.

- [ ] **Step 12: Add the domain errors**

Append to `unlit/modules/board/domain/errors.py`:

```python


class UnknownBlocker(Exception):
    def __init__(self, blocker_id: str) -> None:
        super().__init__(blocker_id)
        self.blocker_id = blocker_id


class UnfitBlocker(Exception):
    def __init__(self, blocker_id: str, kind: str) -> None:
        super().__init__(blocker_id, kind)
        self.blocker_id = blocker_id
        self.kind = kind


class BlockCycle(Exception):
    def __init__(self, card_id: str, blocker_id: str) -> None:
        super().__init__(card_id, blocker_id)
        self.card_id = card_id
        self.blocker_id = blocker_id
```

- [ ] **Step 13: Rewrite the contract**

Replace `unlit/modules/board/contract/commands.py` with:

```python
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AddCard:
    cwd: Path
    title: str
    description: str | None
    parent_id: str | None
    blocked_by: tuple[str, ...]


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


@dataclass(frozen=True)
class DeleteCard:
    cwd: Path
    card_id: str
    cascade: bool


@dataclass(frozen=True)
class BlockCard:
    cwd: Path
    card_id: str
    blocker_id: str


@dataclass(frozen=True)
class UnblockCard:
    cwd: Path
    card_id: str
    blocker_id: str
```

Replace `unlit/modules/board/contract/results.py` with:

```python
from dataclasses import dataclass

from unlit.modules.board.domain.published import CardDetail, Owner


@dataclass(frozen=True)
class Added:
    detail: CardDetail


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
class Blocked:
    detail: CardDetail


@dataclass(frozen=True)
class Unblocked:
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


@dataclass(frozen=True)
class Deleted:
    card_ids: tuple[str, ...]


@dataclass(frozen=True)
class Parental:
    card_id: str


@dataclass(frozen=True)
class Unknown:
    blocker_id: str


@dataclass(frozen=True)
class Unfit:
    kind: str


@dataclass(frozen=True)
class Looped:
    card_id: str
    blocker_id: str


AddCardResult = Added | Outside | Missing | Foreign | Unknown | Unfit
ShowCardResult = Shown | Outside | Missing
ListCardsResult = Listed | Outside
UpdateCardResult = Updated | Outside | Missing | Foreign | Derived | Invalid | Cyclic
DeleteCardResult = Deleted | Outside | Missing | Foreign | Parental
BlockCardResult = Blocked | Outside | Missing | Foreign | Unknown | Unfit | Looped
UnblockCardResult = Unblocked | Outside | Missing | Foreign
```

Replace `unlit/modules/board/contract/__init__.py` with:

```python
from unlit.modules.board.contract.commands import AddCard, BlockCard, DeleteCard, ListCards, ShowCard, UnblockCard, UpdateCard
from unlit.modules.board.contract.results import (
    AddCardResult,
    Added,
    BlockCardResult,
    Blocked,
    Cyclic,
    DeleteCardResult,
    Deleted,
    Derived,
    Foreign,
    Invalid,
    ListCardsResult,
    Listed,
    Looped,
    Missing,
    Outside,
    Parental,
    ShowCardResult,
    Shown,
    UnblockCardResult,
    Unblocked,
    Unfit,
    Unknown,
    UpdateCardResult,
    Updated,
)
from unlit.modules.board.domain.published import Blocker, Card, CardDetail, Owner

__all__ = [
    "AddCard",
    "ShowCard",
    "ListCards",
    "UpdateCard",
    "DeleteCard",
    "BlockCard",
    "UnblockCard",
    "Added",
    "Shown",
    "Listed",
    "Updated",
    "Deleted",
    "Blocked",
    "Unblocked",
    "Outside",
    "Missing",
    "Foreign",
    "Derived",
    "Invalid",
    "Cyclic",
    "Parental",
    "Unknown",
    "Unfit",
    "Looped",
    "AddCardResult",
    "ShowCardResult",
    "ListCardsResult",
    "UpdateCardResult",
    "DeleteCardResult",
    "BlockCardResult",
    "UnblockCardResult",
    "Blocker",
    "Card",
    "CardDetail",
    "Owner",
]
```

- [ ] **Step 14: Rewrite the service**

Replace `unlit/modules/board/application/services/card_service.py` with:

```python
from collections.abc import Mapping, Sequence
from pathlib import Path

from unlit.kernel.identifiers import IdSource
from unlit.kernel.time import Clock
from unlit.modules.board.application.logic.block_cycle import closes_a_block_cycle
from unlit.modules.board.application.logic.blocker_entries import blocker_entries
from unlit.modules.board.application.logic.deletion_order import deletion_order
from unlit.modules.board.application.logic.derived_status import resolve_status
from unlit.modules.board.application.logic.parent_cycle import closes_a_cycle
from unlit.modules.board.application.ports.card_repo import CardRepo
from unlit.modules.board.application.ports.current_project import CurrentProject
from unlit.modules.board.domain.errors import (
    BlockCycle,
    CardHasChildren,
    CardInOtherProject,
    CardNotFound,
    NoCurrentProject,
    ParentCycle,
    UnfitBlocker,
    UnknownBlocker,
)
from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Card, CardDetail, Owner
from unlit.modules.board.domain.status import StoredStatus

_BLOCKER_KINDS = ("card", "issue")


class CardService:
    def __init__(self, repo: CardRepo, current: CurrentProject, clock: Clock, ids: IdSource) -> None:
        self._repo = repo
        self._current = current
        self._clock = clock
        self._ids = ids

    def add(self, cwd: Path, title: str, description: str | None, parent_id: str | None,
            blocked_by: Sequence[str]) -> CardDetail:
        project = self._project(cwd)
        if parent_id is not None:
            self._check_in_project(project, parent_id)
        graph = self._repo.graph()
        for blocker_id in blocked_by:
            _check_blocker(blocker_id, graph)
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
        self._repo.add(project.id, card, blocked_by)
        return self._detail(card, project, self._repo.graph())

    def show(self, cwd: Path, card_id: str) -> CardDetail:
        self._project(cwd)
        card = self._repo.get(card_id)
        owner = self._repo.owner(card_id)
        if card is None or owner is None:
            raise CardNotFound(card_id)
        return self._detail(card, owner, self._repo.graph())

    def list_cards(self, cwd: Path, status: str | None, parent_id: str | None) -> tuple[CardDetail, ...]:
        project = self._project(cwd)
        cards = self._repo.in_project(project.id, status, parent_id)
        graph = self._repo.graph()
        return tuple(self._detail(card, project, graph) for card in cards)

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
        return self._stored_detail(card_id, project)

    def delete(self, cwd: Path, card_id: str, cascade: bool) -> tuple[str, ...]:
        project = self._project(cwd)
        self._check_in_project(project, card_id)
        order = deletion_order(card_id, self._repo.in_project(project.id, None, None))
        if len(order) > 1 and not cascade:
            raise CardHasChildren(card_id)
        self._repo.delete(order)
        return order

    def block(self, cwd: Path, card_id: str, blocker_id: str) -> CardDetail:
        project = self._project(cwd)
        self._check_in_project(project, card_id)
        graph = self._repo.graph()
        _check_blocker(blocker_id, graph)
        if closes_a_block_cycle(card_id, blocker_id, graph):
            raise BlockCycle(card_id, blocker_id)
        self._repo.block(card_id, blocker_id)
        return self._stored_detail(card_id, project)

    def unblock(self, cwd: Path, card_id: str, blocker_id: str) -> CardDetail:
        project = self._project(cwd)
        self._check_in_project(project, card_id)
        self._repo.unblock(card_id, blocker_id)
        return self._stored_detail(card_id, project)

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

    def _stored_detail(self, card_id: str, owner: Owner) -> CardDetail:
        card = self._repo.get(card_id)
        if card is None:
            raise CardNotFound(card_id)
        return self._detail(card, owner, self._repo.graph())

    def _detail(self, card: Card, owner: Owner, graph: Mapping[str, Node]) -> CardDetail:
        return CardDetail(card=card, children=self._repo.children(card.id), owner=owner, status=resolve_status(card.id, graph),
                          blockers=blocker_entries(card.id, graph))


def _check_blocker(blocker_id: str, graph: Mapping[str, Node]) -> None:
    node = graph.get(blocker_id)
    if node is None:
        raise UnknownBlocker(blocker_id)
    if node.kind not in _BLOCKER_KINDS:
        raise UnfitBlocker(blocker_id, node.kind)
```

- [ ] **Step 15: Rewrite the controller**

Replace `unlit/modules/board/application/controller.py` with:

```python
from unlit.modules.board.application.services.card_service import CardService
from unlit.modules.board.contract import (
    AddCard,
    AddCardResult,
    Added,
    BlockCard,
    BlockCardResult,
    Blocked,
    Cyclic,
    DeleteCard,
    DeleteCardResult,
    Deleted,
    Derived,
    Foreign,
    Invalid,
    ListCards,
    ListCardsResult,
    Listed,
    Looped,
    Missing,
    Outside,
    Parental,
    ShowCard,
    ShowCardResult,
    Shown,
    UnblockCard,
    UnblockCardResult,
    Unblocked,
    Unfit,
    Unknown,
    UpdateCard,
    UpdateCardResult,
    Updated,
)
from unlit.modules.board.domain.errors import (
    BlockCycle,
    CardHasChildren,
    CardInOtherProject,
    CardNotFound,
    NoCurrentProject,
    ParentCycle,
    StatusIsDerived,
    UnfitBlocker,
    UnknownBlocker,
    UnknownStatus,
)


class BoardController:
    def __init__(self, service: CardService) -> None:
        self._service = service

    def add(self, cmd: AddCard) -> AddCardResult:
        try:
            detail = self._service.add(cmd.cwd, cmd.title, cmd.description, cmd.parent_id, cmd.blocked_by)
        except NoCurrentProject as error:
            return Outside(error.start)
        except CardNotFound as error:
            return Missing(error.card_id)
        except CardInOtherProject as error:
            return Foreign(error.card_id, error.owner)
        except UnknownBlocker as error:
            return Unknown(error.blocker_id)
        except UnfitBlocker as error:
            return Unfit(error.kind)
        return Added(detail)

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

    def delete(self, cmd: DeleteCard) -> DeleteCardResult:
        try:
            card_ids = self._service.delete(cmd.cwd, cmd.card_id, cmd.cascade)
        except NoCurrentProject as error:
            return Outside(error.start)
        except CardNotFound as error:
            return Missing(error.card_id)
        except CardInOtherProject as error:
            return Foreign(error.card_id, error.owner)
        except CardHasChildren as error:
            return Parental(error.card_id)
        return Deleted(card_ids)

    def block(self, cmd: BlockCard) -> BlockCardResult:
        try:
            detail = self._service.block(cmd.cwd, cmd.card_id, cmd.blocker_id)
        except NoCurrentProject as error:
            return Outside(error.start)
        except CardNotFound as error:
            return Missing(error.card_id)
        except CardInOtherProject as error:
            return Foreign(error.card_id, error.owner)
        except UnknownBlocker as error:
            return Unknown(error.blocker_id)
        except UnfitBlocker as error:
            return Unfit(error.kind)
        except BlockCycle as error:
            return Looped(error.card_id, error.blocker_id)
        return Blocked(detail)

    def unblock(self, cmd: UnblockCard) -> UnblockCardResult:
        try:
            detail = self._service.unblock(cmd.cwd, cmd.card_id, cmd.blocker_id)
        except NoCurrentProject as error:
            return Outside(error.start)
        except CardNotFound as error:
            return Missing(error.card_id)
        except CardInOtherProject as error:
            return Foreign(error.card_id, error.owner)
        return Unblocked(detail)
```

- [ ] **Step 16: Run the use-case tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/board -q`
Expected: all pass.

### Part C — the commands

- [ ] **Step 17: Write the failing rendering tests**

In `tests/cli/commands/test_board.py`:

1. Replace the `unlit.modules.board.contract` import block with:

```python
from unlit.modules.board.contract import (
    AddCard,
    Added,
    BlockCard,
    Blocked,
    Blocker,
    Card,
    CardDetail,
    Cyclic,
    DeleteCard,
    Deleted,
    Derived,
    Foreign,
    Invalid,
    ListCards,
    Listed,
    Looped,
    Missing,
    Outside,
    Owner,
    Parental,
    ShowCard,
    Shown,
    UnblockCard,
    Unblocked,
    Unfit,
    Unknown,
    UpdateCard,
    Updated,
)
```

2. After the line `FOREIGN = ...` add:

```python
UNFIT = "a document can't block a card; only cards and issues can"
```

3. In `test_a_detail_shows_its_derived_status_and_its_blockers_in_order`'s table, append after the `update` row:

```python
    pytest.param(["block", C.id, "--by", "b1"], {"block": lambda cmd: Blocked(HELD)}, BLOCKED, id="block"),
    pytest.param(["unblock", C.id, "--by", "b1"], {"unblock": lambda cmd: Unblocked(HELD)}, BLOCKED, id="unblock"),
```

4. In `test_add`'s table, append after the `Foreign` row:

```python
    pytest.param(Unknown("nope"), _error("CardNotFoundError", "no card or issue with id nope"), id="an unknown blocker"),
    pytest.param(Unfit("document"), _error("InvalidBlockerError", UNFIT), id="a document cannot block"),
```

5. Replace `_sent` and `test_add_sends_the_resolved_working_directory_and_what_was_given` with:

```python
def _sent(cmd: AddCard) -> Added:
    card = Card(str(cmd.cwd), cmd.title, repr(cmd.description), type(cmd).__name__, repr(cmd.parent_id), repr(cmd.blocked_by), "t")
    return Added(_d(card))


@pytest.mark.parametrize("args, title, description, parent_id, blocked_by", [
    pytest.param(["add", "--title", "T"], "T", None, None, (), id="a title alone is sent with no description, parent or blocker"),
    pytest.param(["add", "--title", "T", "--description", "D", "--parent", "P"], "T", "D", "P", (),
                 id="a description and a parent are sent"),
    pytest.param(["add", "--title", "T", "--parent", ""], "T", None, "", (), id="an empty parent is sent as given"),
    pytest.param(["add", "--title", "T", "--blocked-by", "b", "--blocked-by", "a"], "T", None, None, ("b", "a"),
                 id="blockers are sent in the order given"),
])
def test_add_sends_the_resolved_working_directory_and_what_was_given(client, tmp_path: Path, monkeypatch, args, title,
                                                                      description, parent_id, blocked_by):
    monkeypatch.chdir(tmp_path)
    data = json.loads(client(board=_board(add=_sent))(args).output)["data"]
    sent = (data["id"], data["title"], data["description"], data["status"], data["parent_id"], data["created_at"])
    assert sent == (str(tmp_path.resolve()), title, repr(description), "AddCard", repr(parent_id), repr(blocked_by))
```

6. Replace `test_add_help_explains_its_options` with:

```python
def test_add_help_explains_its_options(client):
    shown = _plain(client()(["add", "--help"]).output)
    texts = ("Create a card.", "Card title.", "Card description.", "Parent card id.", "Id of a card this one is blocked by (repeatable).")
    flags = ("--title", "--description", "--parent", "--blocked-by")
    assert ([flag in shown for flag in flags], [text in shown for text in texts]) == ([True] * 4, [True] * 5)
```

7. Append at the end of the file:

```python


@pytest.mark.parametrize("result, shown", [
    pytest.param(Outside("/r/x"), _error("ProjectNotFoundError", NOT_ABOVE), id="outside every project is the error envelope"),
    pytest.param(Missing("x"), _error("CardNotFoundError", "no card with id x"), id="an unknown card"),
    pytest.param(Foreign("f1", AWAY), _error("CardNotFoundError", FOREIGN), id="a card of another project names its owner"),
    pytest.param(Unknown("nope"), _error("CardNotFoundError", "no card or issue with id nope"), id="an unknown blocker"),
    pytest.param(Unfit("document"), _error("InvalidBlockerError", UNFIT), id="a document cannot block"),
    pytest.param(Looped("a", "b"), _error("CycleError", "blocking a on b would create a cycle"), id="a cycle"),
])
def test_block(client, result, shown):
    assert client(board=_board(block=lambda cmd: result))(["block", "X", "--by", "Y"]).output == shown


@pytest.mark.parametrize("result, shown", [
    pytest.param(Outside("/r/x"), _error("ProjectNotFoundError", NOT_ABOVE), id="outside every project is the error envelope"),
    pytest.param(Missing("x"), _error("CardNotFoundError", "no card with id x"), id="an unknown card"),
    pytest.param(Foreign("f1", AWAY), _error("CardNotFoundError", FOREIGN), id="a card of another project names its owner"),
])
def test_unblock(client, result, shown):
    assert client(board=_board(unblock=lambda cmd: result))(["unblock", "X", "--by", "Y"]).output == shown


def _blocked(cmd: BlockCard) -> Blocked:
    return Blocked(_d(Card(str(cmd.cwd), cmd.card_id, cmd.blocker_id, type(cmd).__name__, None, "t", "t")))


def _unblocked(cmd: UnblockCard) -> Unblocked:
    return Unblocked(_d(Card(str(cmd.cwd), cmd.card_id, cmd.blocker_id, type(cmd).__name__, None, "t", "t")))


@pytest.mark.parametrize("args, answers, sent", [
    pytest.param(["block", "X", "--by", "Y"], {"block": _blocked}, "BlockCard", id="block"),
    pytest.param(["unblock", "X", "--by", "Y"], {"unblock": _unblocked}, "UnblockCard", id="unblock"),
])
def test_block_and_unblock_send_the_resolved_working_directory_the_card_and_the_blocker(client, tmp_path: Path, monkeypatch, args,
                                                                                        answers, sent):
    monkeypatch.chdir(tmp_path)
    data = json.loads(client(board=_board(**answers))(args).output)["data"]
    assert (data["id"], data["title"], data["description"], data["status"]) == (str(tmp_path.resolve()), "X", "Y", sent)


@pytest.mark.parametrize("args, named", [
    pytest.param(["block", "X"], "--by", id="block without --by"),
    pytest.param(["block", "--by", "Y"], "CARD_ID", id="block without a card"),
    pytest.param(["unblock", "X"], "--by", id="unblock without --by"),
    pytest.param(["unblock", "--by", "Y"], "CARD_ID", id="unblock without a card"),
])
def test_block_and_unblock_without_an_argument_do_not_ask_the_controller(client, args, named):
    board = _board()
    result = client(board=board)(args)
    assert (named in _plain(result.output), board.block.called, board.unblock.called) == (True, False, False)


@pytest.mark.parametrize("command, texts", [
    pytest.param("block", ("Mark a card as blocked by another card or an open issue.", "Id of the card to block.",
                           "Id of the card or issue blocking it; it may belong to another project."), id="block"),
    pytest.param("unblock", ("Remove a blocked-by relationship.", "Id of the card to unblock.", "Id of the blocker to remove."),
                 id="unblock"),
])
def test_block_and_unblock_help_explain_their_argument_and_option(client, command, texts):
    shown = _plain(client()([command, "--help"]).output)
    assert ([flag in shown for flag in ("CARD_ID", "--by")], [text in shown for text in texts]) == ([True, True], [True] * 3)
```

- [ ] **Step 18: Run the rendering tests to verify they fail**

Run: `timeout 300 uv run pytest tests/cli/commands/test_board.py -q`
Expected: FAIL — `No such command 'block'` / `'unblock'` in the output, `No such option: --blocked-by`, and the `Unknown`/`Unfit` rows of `test_add` printing nothing (no `case` arm matches).

- [ ] **Step 19: Rewrite the board commands**

Replace `unlit/cli/commands/board.py` with:

```python
from pathlib import Path
from typing import NoReturn

import typer

from unlit.cli.dependencies import board_controller
from unlit.cli.terminal import refuse, render
from unlit.modules.board.contract import (
    AddCard,
    Added,
    BlockCard,
    Blocked,
    Blocker,
    CardDetail,
    Cyclic,
    DeleteCard,
    Deleted,
    Derived,
    Foreign,
    Invalid,
    ListCards,
    Listed,
    Looped,
    Missing,
    Outside,
    Owner,
    Parental,
    ShowCard,
    Shown,
    UnblockCard,
    Unblocked,
    Unfit,
    Unknown,
    UpdateCard,
    Updated,
)

_Title = typer.Option(..., "--title", help="Card title.")
_Description = typer.Option(None, "--description", help="Card description.")
_Parent = typer.Option(None, "--parent", help="Parent card id.")
_BlockedBy = typer.Option([], "--blocked-by", help="Id of a card this one is blocked by (repeatable).")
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
_DeletedId = typer.Argument(..., metavar="ENTITY_ID", help="Id of the card, issue, or document to delete.")
_Cascade = typer.Option(False, "--cascade", help="Also delete all descendant cards (cards only).")
_BlockedId = typer.Argument(..., metavar="CARD_ID", help="Id of the card to block.")
_By = typer.Option(..., "--by", help="Id of the card or issue blocking it; it may belong to another project.")
_UnblockedId = typer.Argument(..., metavar="CARD_ID", help="Id of the card to unblock.")
_UnblockBy = typer.Option(..., "--by", help="Id of the blocker to remove.")


def add(
    ctx: typer.Context,
    title: str = _Title,
    description: str | None = _Description,
    parent: str | None = _Parent,
    blocked_by: list[str] = _BlockedBy,
) -> None:
    """Create a card."""
    match board_controller(ctx).add(AddCard(Path.cwd().resolve(), title, description, parent, tuple(blocked_by))):
        case Added(detail):
            render(_detail(detail), pretty=False)
        case Outside(start):
            _outside(start)
        case Missing(card_id):
            _missing(card_id)
        case Foreign(card_id, owner):
            _foreign(card_id, owner)
        case Unknown(blocker_id):
            _unknown(blocker_id)
        case Unfit(kind):
            _unfit(kind)


def show(ctx: typer.Context, entity_id: str = _EntityId) -> None:
    """Show a card, issue, or document in full."""
    match board_controller(ctx).show(ShowCard(Path.cwd().resolve(), entity_id)):
        case Shown(detail):
            owner = {"id": detail.owner.id, "name": detail.owner.name}
            render({**_detail(detail), "project": owner}, pretty=False)
        case Outside(start):
            _outside(start)
        case Missing(card_id):
            refuse("CardNotFoundError", f"no card, issue, or document with id {card_id}", pretty=False)


def list_cards(ctx: typer.Context, status: str | None = _StatusFilter, parent: str | None = _ParentFilter) -> None:
    """List cards, optionally filtered."""
    match board_controller(ctx).list_cards(ListCards(Path.cwd().resolve(), status, parent)):
        case Listed(details):
            render([_detail(detail) for detail in details], pretty=False)
        case Outside(start):
            _outside(start)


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
            render(_detail(detail), pretty=False)
        case Outside(start):
            _outside(start)
        case Missing(missing_id):
            _missing(missing_id)
        case Foreign(foreign_id, owner):
            _foreign(foreign_id, owner)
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


def delete(ctx: typer.Context, entity_id: str = _DeletedId, cascade: bool = _Cascade) -> None:
    """Delete a card, issue, or document (a document's source file is kept)."""
    match board_controller(ctx).delete(DeleteCard(Path.cwd().resolve(), entity_id, cascade)):
        case Deleted(card_ids):
            render({"deleted": list(card_ids)}, pretty=False)
        case Outside(start):
            _outside(start)
        case Missing(missing_id):
            refuse("CardNotFoundError", f"no card, issue, or document with id {missing_id}", pretty=False)
        case Foreign(foreign_id, owner):
            _foreign(foreign_id, owner)
        case Parental(parent_id):
            refuse("CardHasChildrenError", f"card {parent_id} has children; use --cascade to delete them too", pretty=False)


def block(ctx: typer.Context, card_id: str = _BlockedId, by: str = _By) -> None:
    """Mark a card as blocked by another card or an open issue."""
    match board_controller(ctx).block(BlockCard(Path.cwd().resolve(), card_id, by)):
        case Blocked(detail):
            render(_detail(detail), pretty=False)
        case Outside(start):
            _outside(start)
        case Missing(missing_id):
            _missing(missing_id)
        case Foreign(foreign_id, owner):
            _foreign(foreign_id, owner)
        case Unknown(blocker_id):
            _unknown(blocker_id)
        case Unfit(kind):
            _unfit(kind)
        case Looped(blocked_id, blocker_id):
            refuse("CycleError", f"blocking {blocked_id} on {blocker_id} would create a cycle", pretty=False)


def unblock(ctx: typer.Context, card_id: str = _UnblockedId, by: str = _UnblockBy) -> None:
    """Remove a blocked-by relationship."""
    match board_controller(ctx).unblock(UnblockCard(Path.cwd().resolve(), card_id, by)):
        case Unblocked(detail):
            render(_detail(detail), pretty=False)
        case Outside(start):
            _outside(start)
        case Missing(missing_id):
            _missing(missing_id)
        case Foreign(foreign_id, owner):
            _foreign(foreign_id, owner)


def _outside(start: str) -> NoReturn:
    refuse("ProjectNotFoundError", f"no registered project at or above {start}; run `unlit init` there", pretty=False)


def _missing(card_id: str) -> NoReturn:
    refuse("CardNotFoundError", f"no card with id {card_id}", pretty=False)


def _foreign(card_id: str, owner: Owner) -> NoReturn:
    refuse(
        "CardNotFoundError",
        f"no card with id {card_id} in this project; it belongs to project {owner.name} ({owner.id})",
        pretty=False,
    )


def _unknown(blocker_id: str) -> NoReturn:
    refuse("CardNotFoundError", f"no card or issue with id {blocker_id}", pretty=False)


def _unfit(kind: str) -> NoReturn:
    refuse("InvalidBlockerError", f"a {kind} can't block a card; only cards and issues can", pretty=False)


def _detail(detail: CardDetail) -> dict[str, object]:
    card = detail.card
    return {
        "id": card.id,
        "kind": "card",
        "title": card.title,
        "description": card.description,
        "status": detail.status,
        "parent_id": card.parent_id,
        "created_at": card.created_at,
        "updated_at": card.updated_at,
        "blocked_by": [blocker.id for blocker in detail.blockers],
        "blockers": [_blocker(blocker) for blocker in detail.blockers],
        "children": list(detail.children),
        "comments": [],
        "refs": [],
        "referenced_by": [],
    }


def _blocker(blocker: Blocker) -> dict[str, object]:
    project = None if blocker.project is None else {"id": blocker.project.id, "name": blocker.project.name}
    return {"id": blocker.id, "kind": blocker.kind, "project": project, "title": blocker.title, "status": blocker.status,
            "released": blocker.released}


def register(cli: typer.Typer) -> None:
    """Add `add`, `show`, `list`, `update`, `delete`, `block` and `unblock` to `cli` as top-level commands."""
    cli.command()(add)
    cli.command()(show)
    cli.command(name="list")(list_cards)
    cli.command()(update)
    cli.command()(delete)
    cli.command()(block)
    cli.command()(unblock)
```

(The refusal arms every command shares go through the one-statement helpers `_outside`, `_missing`, `_foreign`, `_unknown`, `_unfit`; their messages and types are unchanged, so every earlier rendering test still holds.)

- [ ] **Step 20: Run the rendering tests to verify they pass**

Run: `timeout 300 uv run pytest tests/cli -q`
Expected: all pass.

### Part D — acceptance

- [ ] **Step 21: Write the acceptance tests**

Append to `tests/acceptance/test_cards.py`:

```python
def test_add_blocked_by_a_card_answers_it_blocked_with_the_full_entry(client, home):
    blocker = _data(client(["add", "--title", "B"]))["id"]
    card = _data(client(["add", "--title", "A", "--blocked-by", blocker]))
    entry = {"id": blocker, "kind": "card", "project": {"id": home["id"], "name": "home"}, "title": "B", "status": "todo",
             "released": False}
    assert (list(card), card["status"], card["blocked_by"], card["blockers"]) == (KEYS, "blocked", [blocker], [entry])


def test_add_blocked_by_an_unknown_id_is_refused_and_stores_nothing(client, settings, home):
    assert _error(client(["add", "--title", "A", "--blocked-by", "nope"])) == {
        "type": "CardNotFoundError", "message": "no card or issue with id nope"}
    assert _cards(settings) == []


def test_block_then_unblock_round_trips_and_never_stamps_the_card(client, home):
    blocker = _data(client(["add", "--title", "B"]))["id"]
    card = _data(client(["add", "--title", "A"]))
    blocked = _data(client(["block", card["id"], "--by", blocker]))
    assert (list(blocked), blocked["status"], blocked["blocked_by"]) == (KEYS, "blocked", [blocker])
    assert _data(client(["show", card["id"]]))["status"] == "blocked"
    unblocked = _data(client(["unblock", card["id"], "--by", blocker]))
    shown = _data(client(["show", card["id"]]))
    assert (unblocked["status"], shown["status"], shown["blocked_by"]) == ("todo", "todo", [])
    assert [answer["updated_at"] for answer in (blocked, unblocked, shown)] == [card["updated_at"]] * 3


def test_block_refuses_a_cycle_and_a_card_blocking_itself(client, home):
    first = _data(client(["add", "--title", "A"]))["id"]
    second = _data(client(["add", "--title", "B"]))["id"]
    _data(client(["block", first, "--by", second]))
    errors = (_error(client(["block", second, "--by", first])), _error(client(["block", first, "--by", first])))
    assert errors == ({"type": "CycleError", "message": f"blocking {second} on {first} would create a cycle"},
                      {"type": "CycleError", "message": f"blocking {first} on {first} would create a cycle"})
    assert _data(client(["show", second]))["blocked_by"] == []


def test_blockers_added_by_block_are_ascending_in_every_answer(client, home):
    card, *others = [_data(client(["add", "--title", title]))["id"] for title in ("X", "A", "B")]
    blocks = [_data(client(["block", card, "--by", other])) for other in sorted(others, reverse=True)]
    answers = [blocks[-1], _data(client(["show", card])), _data(client(["list"]))[0], _data(client(["update", card, "--title", "Y"]))]
    assert [(answer["blocked_by"], [entry["id"] for entry in answer["blockers"]]) for answer in answers] == [
        (sorted(others), sorted(others))] * 4


def test_blockers_may_be_of_another_project_and_a_foreign_card_is_refused(client, tmp_path: Path, monkeypatch, home):
    mine = _data(client(["add", "--title", "Mine"]))["id"]
    away = _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "Far"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    entry = {"id": far, "kind": "card", "project": {"id": away["id"], "name": "away"}, "title": "Far", "status": "todo",
             "released": False}
    assert _data(client(["block", mine, "--by", far]))["blockers"] == [entry]
    assert _data(client(["add", "--title", "t", "--blocked-by", far]))["blockers"] == [entry]
    foreign = {"type": "CardNotFoundError",
               "message": f"no card with id {far} in this project; it belongs to project away ({away['id']})"}
    assert (_error(client(["block", far, "--by", mine])), _error(client(["unblock", far, "--by", mine]))) == (foreign, foreign)
    assert _data(client(["show", far]))["blocked_by"] == []
    monkeypatch.chdir(tmp_path / "away")
    _data(client(["update", far, "--status", "done"]))
    monkeypatch.chdir(tmp_path / "home")
    shown = _data(client(["show", mine]))
    assert (shown["status"], shown["blockers"]) == ("todo", [{**entry, "status": "done", "released": True}])


def test_block_accepts_an_issue_and_refuses_a_document(client, settings, tmp_path: Path, monkeypatch, home):
    mine = _data(client(["add", "--title", "Mine"]))["id"]
    away = _project(client, tmp_path / "away", monkeypatch)
    monkeypatch.chdir(tmp_path / "home")
    issue = _issue_by_sql(settings, away["id"], "open")
    document = _document_by_sql(settings, away["id"])
    blocked = _data(client(["block", mine, "--by", issue]))
    entries = [(entry["kind"], entry["status"], entry["released"]) for entry in blocked["blockers"]]
    assert (blocked["status"], entries) == ("blocked", [("issue", "open", False)])
    _sql(settings, "UPDATE issues SET status = 'closed' WHERE id = ?", issue)
    assert _data(client(["show", mine]))["status"] == "todo"
    assert _error(client(["block", mine, "--by", document])) == {
        "type": "InvalidBlockerError", "message": "a document can't block a card; only cards and issues can"}


def test_unblock_removes_an_edge_to_an_id_never_stored(client, settings, home):
    mine = _data(client(["add", "--title", "Mine"]))["id"]
    _block_by_sql(settings, mine, NEVER)
    unblocked = _data(client(["unblock", mine, "--by", NEVER]))
    assert (unblocked["status"], unblocked["blocked_by"]) == ("todo", [])


def test_a_repeated_block_is_the_stores_refusal_and_keeps_one_edge(client, settings, home):
    blocker = _data(client(["add", "--title", "B"]))["id"]
    card = _data(client(["add", "--title", "A"]))["id"]
    _data(client(["block", card, "--by", blocker]))
    result = client(["block", card, "--by", blocker])
    assert (result.exit_code, isinstance(result.exception, sqlite3.IntegrityError), '"ok"' in result.stdout) == (1, True, False)
    assert _sql(settings, "SELECT card_id, blocks_on_id FROM blocked_by") == [(card, blocker)]


def test_add_with_a_blocker_given_twice_is_the_stores_refusal_and_stores_nothing(client, settings, home):
    blocker = _data(client(["add", "--title", "B"]))["id"]
    result = client(["add", "--title", "t", "--blocked-by", blocker, "--blocked-by", blocker])
    assert (result.exit_code, isinstance(result.exception, sqlite3.IntegrityError), '"ok"' in result.stdout) == (1, True, False)
    assert (_cards(settings), _sql(settings, "SELECT card_id, blocks_on_id FROM blocked_by")) == ([(blocker, "B")], [])


@pytest.mark.parametrize("args", [
    pytest.param(["block", "x", "--by", "y"], id="block (brd test_cli.py:395)"),
    pytest.param(["unblock", "x", "--by", "y"], id="unblock (brd test_cli.py:395)"),
])
def test_block_and_unblock_outside_every_project_are_refused(client, tmp_path: Path, monkeypatch, home, args):
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    monkeypatch.chdir(folder)
    message = f"no registered project at or above {folder.resolve()}; run `unlit init` there"
    assert _error(client(args)) == {"type": "ProjectNotFoundError", "message": message}


@pytest.mark.parametrize("args", [
    pytest.param(["block", "x"], id="block without --by"),
    pytest.param(["unblock"], id="unblock without arguments"),
])
def test_block_and_unblock_without_their_arguments_are_usage_errors(client, home, args):
    result = client(args)
    assert (result.exit_code, result.stdout) == (2, "")
```

- [ ] **Step 22: Run the acceptance tests**

Run: `timeout 300 uv run pytest tests/acceptance/test_cards.py -q`
Expected: all pass.

- [ ] **Step 23: Run the three gates**

Run: `timeout 300 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `All checks passed!`; `OK: no violations` with nothing under `strict:`.

- [ ] **Step 24: Commit**

```bash
git add unlit/modules/board/domain/errors.py unlit/modules/board/application/ports/card_repo.py \
        unlit/modules/board/adapters/db_card_repo.py unlit/modules/board/contract/commands.py \
        unlit/modules/board/contract/results.py unlit/modules/board/contract/__init__.py \
        unlit/modules/board/application/services/card_service.py unlit/modules/board/application/controller.py \
        unlit/cli/commands/board.py tests/fakes/fake_card_repo.py \
        tests/modules/board/application/test_add_card.py tests/modules/board/application/test_block_card.py \
        tests/modules/board/application/test_unblock_card.py tests/modules/board/adapters/test_db_card_repo.py \
        tests/cli/commands/test_board.py tests/acceptance/test_cards.py
git commit -m "feat: unlit block, unblock and add --blocked-by, checked in brd's order, blocked_by ascending"
```

---

## Self-review against the spec

**Spec coverage.**
- The derived status (`resolve`, `released`, per-path `seen`) → Task 1 Step 10; every `brd` row of the spec's `resolve_status` table and its `is_released` list → Step 4 (plus "a parent that is not a card", "a parent-cycle card keeps todo", the 100-deep chain).
- Blocker entries (table, fresh `seen`, `blocked_by` order) → Step 11, table Step 5 (all 13 rows).
- Block-cycle check (`blocked_by` only, all projects, visited set) → Step 12, table Step 6 (all 10 rows).
- The order of `blocked_by`, ascending → adapter `ORDER BY card_id, blocks_on_id` (Task 2 Step 9), fake `sorted` (Step 5); pinned by Task 2 Step 7 (insertion `f9, 03, 0a, 02` reads `02, 03, 0a, f9`) and acceptance (seeded Task 2 Step 25; by `block` Task 3 Step 21, in `block`, `show`, `list`, `update`).
- `block` checks 1-8 in order → Task 3 Step 14 (`_project`, `_check_in_project`, graph, `_check_blocker`, cycle, write, `_stored_detail`); order pinned by rows "outside … before any other check", "an unknown card before an unknown blocker", "a foreign card before an unknown blocker" (Step 8); no `updated_at` change → `test_a_block_is_stored_and_does_not_stamp_the_card`, acceptance round trip; repeated edge → adapter (Step 2), acceptance (Step 21).
- `unblock` (checks 1-3, `--by` not validated, silent success) → Step 14; table Step 9.
- `add --blocked-by` (parent before blockers, in order, first failing named, one transaction, no cycle check, duplicate all-or-nothing) → Steps 5, 14; rows Step 10; adapter Step 2; acceptance Step 21.
- Every card detail derived after the write; `list` one graph; `list --status` stored → Task 2 Step 17; rows Steps 12-14; acceptance Step 25.
- Issues and documents (accepted / refused / stored document edge / `show` of an issue id unchanged) → Task 3 rows "by an open issue", "a document cannot block", "an issue is not a card"; Task 2 acceptance document edge; Task 3 acceptance issue/document.
- Required outcome 1 (domain) → Task 1 Steps 8-9, Task 2 Step 3, Task 3 Step 12; 2 (logic) → Task 1; 3 (port) → Task 2 Step 4, Task 3 Step 4; 4 (service) → Task 2 Step 17, Task 3 Step 14; 5 (contract) → Task 2 Step 18, Task 3 Step 13; 6 (controller) → Task 3 Step 15; 7 (adapter) → Task 2 Step 9, Task 3 Step 5; 8 (CLI: constants, `add`, `block`, `unblock`, `_detail`, `register` order and docstring, shared refusal helpers) → Task 2 Step 23, Task 3 Step 19; 9 (test support) → Task 1 Step 2, Task 2 Steps 1, 5, 6, 7, 11-15, 21, Task 3 Step 7. No change to `bootstrap/app.py`, `cli/dependencies.py`, `tests/cli/conftest.py`, schema, migrations.
- Tests section: every listed file and row has a step; the rendering list (detail with blockers for all six results, error arms, sent commands, missing arguments, help) → Task 2 Step 21, Task 3 Step 17; acceptance list → Task 2 Step 25, Task 3 Step 21.
- Error paths table → covered row by row by the tests above; the usage errors by Task 3 Step 17 (rendering) and Step 21 (exit 2).
- Gates → Task 1 Step 14, Task 2 Step 27, Task 3 Step 23.

**Placeholder scan.** Every code step shows the code; edits to long existing test files are given as exact replacements, `sed` lines whose effect is stated, or whole files.

**Type consistency.** `Node(kind, title, owner, status, parent_id, blocked_by)` is built the same in builders, fake and adapter; `Blocker(id, kind, project, title, status, released)` positionally in tests matches its field order; `CardDetail(card, children, owner, status, blockers)` ↔ `a_detail(card, children, owner, status, blockers)` ↔ test-board `_d`; `FakeCardRepo(owners, cards, edges, others)` ↔ `controller(..., edges, others)`; `others` rows `(project_id, entity_id, kind, title, status)` ↔ `I1_OPEN`, `I1_CLOSED`, `D1_DOC`; `CardRepo.add(project_id, card, blocked_by=())` ↔ service call `self._repo.add(project.id, card, blocked_by)`; `UnfitBlocker.kind` ↔ `Unfit(kind)` ↔ CLI `_unfit(kind)`; `BlockCycle(card_id, blocker_id)` ↔ `Looped(card_id, blocker_id)` ↔ `Looped(blocked_id, blocker_id)` arm; `AddCard.blocked_by: tuple[str, ...]` ↔ `tuple(blocked_by)` in the CLI.

**Decisions taken here, within the spec.**
- Three tasks instead of one, along the split the spec's "For the planner" offers (rules; the derived status in today's commands with seeded edges; the writes), each green alone.
- `a_detail` (test builder) and `_d` (rendering test helper) build `CardDetail` so the existing rows keep their meaning with the two new fields; the existing rows are otherwise unchanged.
- The graph attaches `blocked_by` to cards only, as the spec's `Node` docstring says; a stored edge whose source is an issue (only seeded data) is not walked by the cycle check.
- The shared refusal arms of `board.py` become one-statement private helpers in Task 3 (below `no-duplicates`' four-statement floor), written up front rather than waiting for the guard.
<!-- task-pipeline: validated -->
