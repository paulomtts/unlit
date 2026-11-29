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
