# 02.3.3 board: `delete` a card — spec

Card `fc610988`, story 3 (Cards) of phase 02, third subtask. Built on 02.3.2 (`6aa2c0cb`, present at `ef12efb`).
Parent design: `docs/superpowers/specs/2026-11-28-phase-02-board-design.md` (cited as *design*, by line). Earlier
specs: `docs/superpowers/specs/02-3-1-board-add-and-5e6157c3.md` (*02.3.1*) and
`docs/superpowers/specs/02-3-2-board-list-and-6aa2c0cb.md` (*02.3.2*), by line. Source ported:
`/home/mtts/Code/brd` at `b2635ed`, read-only (cited as `brd:<file>:<line>`).

## Intent

One more board command, on the `board` module 02.3.1 created:

- **`unlit delete ENTITY_ID [--cascade]`** deletes a card of the current project and answers
  `{"ok": true, "data": {"deleted": [<ids>]}}`.
- A card with children is refused without `--cascade` with `CardHasChildrenError`, and nothing is deleted. With
  `--cascade` the whole subtree is deleted, children before their parent, and `deleted` lists the ids in `brd`'s
  order (below). `--cascade` on a card without children deletes just that card.
- Every edge pointing at a deleted card (a `blocked_by` row whose `blocks_on_id` is it, a `refs` row whose `dst_id`
  is it, from any project) is removed with it; its own rows (outgoing edges, comments, tags) go too.
- An unknown id answers `CardNotFoundError`; a card of another project is refused with the owning project's name;
  outside every registered project `ProjectNotFoundError`.
- Not `--pretty`/`--human` (card 02.3.7, `e18a73da`, as 02.3.2 l. 20-22), and not deleting issues or documents
  (stories 4 and 5; see "Issues and documents").

## Inherited constraints

| Constraint | Source |
|---|---|
| Rewrite into the rings, not a copy; `brd`'s tests ported as scenarios | design l. 32-35, 81 |
| Board behaviour is not changed; oddities are ported as they are and listed | design l. 48 |
| Same JSON envelope, field names, `error.type`, exit codes; ids compared by shape | design l. 20-22 |
| One JSON line on stdout, errors included; `error.type` is `brd`'s class name; exit 0 or 1 | design l. 153-157 |
| Ids are full uuid4 strings matched exactly; no prefix matching | design l. 132 |
| A command acts on the current project; a foreign id is refused with the owner's name | design l. 138-140 |
| Edges to something gone read "not-found" (here: the deleted card's incoming edges are removed, so nothing dangles from a delete) | design l. 140-141 |
| Board commands are top level (`unlit delete`) | design l. 108-110 |
| The working directory read in `cli/` and passed in | design l. 120-121 |
| No SQL outside `adapters/`/`platform/` | design l. 60-61 |
| `BEGIN IMMEDIATE` for writes that must not interleave; schema unchanged (no migration) | design l. 113-115 |
| No loosening, no baseline, no edit of `tests/architecture/test_rules.py` or the profile | design l. 57-59; `AGENTS.md` |
| The three gates pass with this subtask alone; it is a vertical slice | design l. 67-71; card |
| No `#` comments in `unlit/` or `tests/`; docstrings state a contract only; no new runtime dependency | design l. 65-66, 72-73; card |
| Domain rules: unit tables; use case: one Given/When/Then table, a row per `Result` variant; adapters on a real SQLite file; commands: rendering and acceptance tests | design l. 161-167 |
| A `brd` scenario with no place here is listed as not ported, with the reason | design l. 168-169 |
| Board failures through `refuse`, successes through `render`, both `pretty=False` | 02.3.1 l. 119-121; 02.3.2 l. 44 |
| `--pretty`/`--human` belongs to a sibling subtask | card 02.3.7 (`e18a73da`) |
| Issues and documents: `show` and `delete` for them are stories 4 and 5 | design l. 182-185; card |
| Do not push, do not run `uv tool install`, do not touch `~/.local` | card |

## Behaviour ported from `brd`

`brd:src/brd/cli/cards.py:113-141`, `brd:src/brd/core.py:150-171,298-315`, `brd:src/brd/db.py:708-729`,
`brd:src/brd/errors.py:33`.

### Signature

Command name `delete`, help (the docstring) exactly `Delete a card, issue, or document (a document's source file is
kept).` Argument: the parameter is named `entity_id`, so Typer shows `ENTITY_ID` as `brd` does; required; help
`Id of the card, issue, or document to delete.` Option `--cascade`: flag, default off, declared
`typer.Option(False, "--cascade", ...)`, help `Also delete all descendant cards (cards only).`
(`brd:cli/cards.py:128-136`). A missing `ENTITY_ID` is Typer's usage error (exit 2, no envelope). The texts are
`brd`'s verbatim even though issues and documents cannot be deleted yet (Decisions).

### Checks, in exactly this order

Every check precedes any write, so a refusal deletes nothing.

1. **The current project** of `Path.cwd().resolve()`, by 02.3.1's rule (unchanged). None: `ProjectNotFoundError`,
   message exactly ``f"no registered project at or above {start}; run `unlit init` there"``, exit 1, whatever the
   other arguments say (`brd:cli/_app.py`'s `run` opens the project before the action).
2. **The card.** No row in `cards` with id `ENTITY_ID` (an unknown id, a prefix, `""`, an issue or a document id of
   any project): `CardNotFoundError`, message exactly `f"no card, issue, or document with id {ENTITY_ID}"` — the
   `show` message, not `update`'s (`brd:cli/cards.py:116-118`, `brd:test_cli_social.py:68-70`).
3. **The owner.** A card owned by another project: `CardNotFoundError`, exactly
   `f"no card with id {ENTITY_ID} in this project; it belongs to project {owner.name} ({owner.id})"`
   (`brd:core.py:150-157,168-171`, `brd:test_cli.py:950-953`). This comes **before** the children check: a foreign
   card with children answers the foreign refusal, with or without `--cascade`.
4. **Children.** The card has at least one child and `--cascade` is not given: `CardHasChildrenError`, exactly
   `f"card {ENTITY_ID} has children; use --cascade to delete them too"` (`brd:core.py:303-307`).
5. **The delete.** The ids to delete, in this order (`brd:core.py:309-314`): for each direct child, oldest
   `created_at` first, that child's own list (recursively, the same rule), then the card itself last. So a
   depth-first post-order: each sibling's whole subtree before the next sibling, every card after all its
   descendants. A card without children: `[ENTITY_ID]`.

   Example: `P` with children `A` (older) and `B` (newer), `A` with child `G` created after `B`: `[G, A, B, P]`.

   For every id in that order: delete the `blocked_by` rows with `blocks_on_id` equal to it, the `refs` rows with
   `dst_id` equal to it (`explicit` and `link`, whatever project the source is in), then its `entities` row; the
   foreign keys' `ON DELETE CASCADE` takes its `cards` row, its outgoing `blocked_by` and `refs` rows, its
   `comments` and its `tags` (`brd:db.py:716-729`). Rows of cards not in the list are untouched. All of it in **one
   transaction** (`BEGIN IMMEDIATE` … commit; any failure rolls back all and propagates).
6. **Answer**: `{"ok": true, "data": {"deleted": [<the ids in that order>]}}`, one line, exit 0.

The order of the deletes is required by the schema too: `cards.parent_id REFERENCES cards(id)` has no `ON DELETE`
(`unlit/platform/sql/tables/cards.py`), and foreign keys are on, so a parent cannot go before its children.

### Issues and documents

`brd` deletes an issue or a document through the same command (`brd:cli/cards.py:119-125`). Here `CardRepo.get`
answers `None` for their ids (02.3.1's contract), so check 2 answers `CardNotFoundError` with the
"no card, issue, or document" message and **nothing** is deleted: in particular no entity of another kind is ever
removed by this command. No command creates issues or documents yet, so no user can reach this; stories 4 and 5
replace it with `brd`'s behaviour.

## Required outcome

Run `uv run xarch where <path>` before creating each file. Names are the spec's; the planner may refine them within
`docs/project/architecture.md` section 8.8 (Result variants one word, unions `<Verb>Result`).

### 1. Domain — `unlit/modules/board/domain/errors.py`

`CardHasChildren(card_id: str)`, written as `CardNotFound` is. The string `CardHasChildrenError` appears only in
`cli/`.

### 2. Pure rule — `unlit/modules/board/application/logic/deletion_order.py`

`deletion_order(card_id: str, cards: Sequence[Card]) -> tuple[str, ...]`: given a project's cards oldest
`created_at` first (as `CardRepo.in_project` answers them), the ids to delete for `card_id` in the order of check 5,
ending with `card_id`. Children of an id are the cards in `cards` whose `parent_id` is that id, in the order they
appear in `cards`. An id met a second time (only a stored parent cycle can do that) is not listed again, so the walk
always ends. `card_id` not among `cards` answers `(card_id,)`. Values in, no callable, no I/O. Tested by
`tests/modules/board/application/logic/test_deletion_order.py` (unit).

### 3. Port — `unlit/modules/board/application/ports/card_repo.py`

`CardRepo` gains `delete(card_ids: Sequence[str]) -> None`, docstring stating: delete, in the given order, each
card whose id is given, with every `blocked_by` and `refs` row pointing at it from any project and every row of its
own; all in one atomic step: every one of them, or none, the refusal raising. An id that is not a card is skipped.

### 4. Service — `unlit/modules/board/application/services/card_service.py`

`delete(cwd: Path, card_id: str, cascade: bool) -> tuple[str, ...]`: `project = self._project(cwd)`
(`NoCurrentProject`); `self._check_in_project(project, card_id)` (`CardNotFound` / `CardInOtherProject`, in that
order); `order = deletion_order(card_id, self._repo.in_project(project.id, None, None))`; `len(order) > 1` and not
`cascade` → `CardHasChildren(card_id)`; `self._repo.delete(order)`; answer `order`. Nothing else is written.

### 5. Contract — `unlit/modules/board/contract/`

- `commands.py`: `DeleteCard(cwd: Path, card_id: str, cascade: bool)`.
- `results.py`: `Deleted(card_ids: tuple[str, ...])`, `Parental(card_id: str)` (the card has children);
  `DeleteCardResult = Deleted | Outside | Missing | Foreign | Parental`.
- `__init__.py`: the new names in `__all__`.

### 6. Controller — `unlit/modules/board/application/controller.py`

`delete(cmd: DeleteCard) -> DeleteCardResult`: `NoCurrentProject` → `Outside(e.start)`; `CardNotFound` →
`Missing(e.card_id)`; `CardInOtherProject` → `Foreign(e.card_id, e.owner)`; `CardHasChildren` →
`Parental(e.card_id)`; else `Deleted(ids)`.

### 7. Adapter — `unlit/modules/board/adapters/db_card_repo.py`

`delete`: one connection, `BEGIN IMMEDIATE`; for each id in order `DELETE FROM blocked_by WHERE blocks_on_id = ?`,
`DELETE FROM refs WHERE dst_id = ?`, `DELETE FROM entities WHERE id = ? AND kind = 'card'`; commit; any exception
rolls back and propagates (the pattern of `add`). Parameters always bound. The incoming edges are deleted
explicitly: `blocks_on_id` and `dst_id` carry no foreign key, so no cascade would remove them. The `kind = 'card'`
guard keeps the port's "not a card is skipped" promise; its incoming-edge deletes for such an id must not run
either (select the card first, or guard each statement on `EXISTS (SELECT 1 FROM cards WHERE id = ?)`).

### 8. CLI — `unlit/cli/commands/board.py`

- Module constants `_DeletedId = typer.Argument(..., help="Id of the card, issue, or document to delete.")` and
  `_Cascade = typer.Option(False, "--cascade", help="Also delete all descendant cards (cards only).")`.
- `delete(ctx, entity_id: str = _DeletedId, cascade: bool = _Cascade)`, docstring
  `Delete a card, issue, or document (a document's source file is kept).`; sends
  `DeleteCard(Path.cwd().resolve(), entity_id, cascade)`.
  `Deleted(ids)` → `render({"deleted": list(ids)}, pretty=False)`; `Outside` → `ProjectNotFoundError` (at-or-above
  message); `Missing(i)` → `CardNotFoundError`, `no card, issue, or document with id {i}`; `Foreign` → 02.3.1's
  foreign message; `Parental(i)` → `CardHasChildrenError`, `card {i} has children; use --cascade to delete them
  too`; all `pretty=False`.
- `register` adds `add`, `show`, `list`, `update`, `delete` in that order; its docstring names all five.
- If `no-duplicates` reports the repeated at-or-above or foreign messages, share them through private helpers in
  this file. `add`, `show`, `list`, `update` behave unchanged.

### 9. Test support

- `tests/fakes/fake_card_repo.py`: `delete(card_ids)` removes each given id from the stored cards (an unknown id
  skipped). The fake holds no edges.
- `tests/modules/board/builders.py`: more fixed uuid4 ids if needed (e.g. `G1_ID`), no change to `a_card`.
- `tests/modules/board/adapters/test_db_card_repo.py`: the fixture's migration adds `BLOCKED_BY`, `REFS`, `COMMENTS`
  and `TAGS` (from `unlit/platform/sql/tables/`).
- No change to `bootstrap/app.py`, `cli/dependencies.py`, `tests/cli/conftest.py`, the schema or migrations.

## Tests

Tables use `pytest.mark.parametrize(..., [pytest.param(..., id="...")])`; `brd` origins go in ids, never in `#`
comments; no branches in a test body. `P1`, `K1`, `K2`, `C1`, `C2`, `F1` are cards built with `a_card` and the
builders' ids; `(AWAY.id, X)` means X is stored in `away`, otherwise in `home`. The **family** is: `P1`; `K1`
(parent `P1`, created `01-03`); `C2` (parent `P1`, created `01-04`); `K2` (parent `K1`, created `01-05`), given to the
fake in the order `P1, K2, C2, K1` so that insertion order differs from creation order. Its delete order is
`(K2, K1, C2, P1)`.

**unit — `tests/modules/board/application/logic/test_deletion_order.py`.** Reason: a pure rule, one table
(design l. 161). Cards built inline, listed oldest first.

| id | card | cards (oldest first; `x<-y` means x's parent is y) | then |
|---|---|---|---|
| a leaf is itself (`brd:test_core.py:337`) | `a` | `a` | `(a,)` |
| a child goes first | `a` | `a`, `b<-a` | `(b, a)` |
| siblings oldest first | `a` | `a`, `b<-a`, `c<-a` | `(b, c, a)` |
| a sibling's subtree before the next sibling | `p` | `p`, `a<-p`, `b<-p`, `g<-a` | `(g, a, b, p)` |
| only the card's own subtree | `a` | `p`, `a<-p`, `s<-p`, `k<-a` | `(k, a)` |
| a grandchild before its parent (`brd:test_core.py:357`) | `p` | `p`, `c<-p`, `g<-c` | `(g, c, p)` |
| a card not among the cards | `x` | `a` | `(x,)` |
| a stored cycle ends | `a` | `a<-b`, `b<-a` | `(b, a)` |

**integration — `tests/modules/board/application/test_delete_card.py`.** Reason: `DeleteCardResult`'s table through
the real controller and service with fakes (`scenario-coverage`; design l. 162-163). Module docstring states the use
case.

| id | given | when `DeleteCard(cwd, id, cascade)` | then |
|---|---|---|---|
| a leaf card (`brd:test_core.py:337`, `test_cli.py:532`) | C1 | `(C1, False)` | `Deleted((C1,))` |
| a leaf card with cascade | C1 | `(C1, True)` | `Deleted((C1,))` |
| a subtree, in `brd`'s order (`brd:test_core.py:357`, `test_cli.py:564`) | the family | `(P1, True)` | `Deleted((K2, K1, C2, P1))` |
| a child's subtree only | the family | `(K1, True)` | `Deleted((K2, K1))` |
| outside every project, before any other check | the family, `current=None` | `("/elsewhere", P1, False)` | `Outside("/elsewhere")` |
| an unknown card (`brd:test_core.py:344`, `test_cli.py:545`, `test_cli_social.py:68`) | — | `(UNKNOWN, False)` | `Missing(UNKNOWN)` |
| an id is matched exactly, no prefix | C1 | `(C1[:8], False)` | `Missing(C1[:8])` |
| a card of another project (`brd:test_cli.py:950`, `test_project_scope.py:238`) | `(AWAY.id, F1)` | `(F1, False)` | `Foreign(F1, AWAY)` |
| a foreign card with cascade (`brd:test_cli.py:952`, `test_project_scope.py:240`) | `(AWAY.id, F1)` | `(F1, True)` | `Foreign(F1, AWAY)` |
| a foreign card with children is refused as foreign | `(AWAY.id, F1)`, `(AWAY.id, child of F1)` | `(F1, False)` | `Foreign(F1, AWAY)` |
| a card with children, no cascade (`brd:test_core.py:349`, `test_cli.py:553`) | P1, K1 | `(P1, False)` | `Parental(P1)` |

Beside it, a second table over the refusing rows that reach the cards (`Missing`, `Foreign`, `Parental`; columns not
named `given, when, then`, e.g. `cards, when`; the controller's current project is `HOME`): after the refusal, `show`
of every given card answers it unchanged (`brd:test_core.py:354`). `Outside` has no row there: with no current project
`show` answers `Outside` too, so the comparison would prove nothing; the acceptance test proves that refusal deletes
nothing. And one check on a fresh controller with the family plus `C1`: after `Deleted`, `show` of
each deleted id answers `Missing`, and `show` of `C1` still answers `Shown`.

**unit (adapter) — `tests/modules/board/adapters/test_db_card_repo.py`.** Reason: the new SQL on a real SQLite file
in `tmp_path` (design l. 164). Edges and rows inserted by plain SQL in the test.
- `delete([c])` removes the `cards` and `entities` rows (`brd:test_db.py:663`); `get` answers `None`.
- edges in both directions: with `c3` blocked by `c1` and `c1` blocked by `c2`, `delete([c1])` leaves no
  `blocked_by` row mentioning `c1`, and `c2` is still there (`brd:test_db.py:669`).
- incoming edges, explicitly: `blocked_by (c3→c1)`, `(c3→c2)`; `refs (c2→c1 explicit)`, `(c3→c1 link)`;
  `delete([c1])` leaves no row with `blocks_on_id = c1` or `dst_id = c1`, and `c3`'s edge to `c2` remains
  (`brd:test_db.py:686`).
- edges from another project: a card of `away` blocked by and referring to a `home` card; `delete([home card])`
  removes both rows (`brd:test_master.py:822`, its `delete_card` half).
- the deleted card's own comments, tags and outgoing `refs` are gone; another card's are kept.
- `delete([child, parent])` removes both; `delete([parent, child])` raises `sqlite3.IntegrityError` and **neither**
  row, nor any edge to either, is removed (one transaction; replaces `brd:test_db.py:707`).
- an issue id given is skipped: `delete([ISSUE_ID])` leaves the issue's `entities` row and an edge pointing at it.
- an unknown id is skipped without error.
- a failed `delete` leaves no lock: a following `add` succeeds.
- after `delete`, a plain `sqlite3` connection no longer sees the row (committed).

**rendering — `tests/cli/commands/test_board.py`.** Reason: what each `Result` shows, `Mock(spec=BoardController)`;
output only, never an exit code (02.3.1 l. 321-325).
- `Deleted(("g", "a", "p"))` → one line, exactly `{"ok": true, "data": {"deleted": ["g", "a", "p"]}}` (order kept).
- `Outside("/r/x")` → the `ProjectNotFoundError` envelope; `Missing("nope")` → `CardNotFoundError`,
  `no card, issue, or document with id nope`; `Foreign("f1", AWAY)` → the foreign message;
  `Parental("p")` → `CardHasChildrenError`, `card p has children; use --cascade to delete them too`.
- the sent command: `delete X` → `DeleteCard(Path.cwd().resolve(), "X", False)`; `delete X --cascade` →
  `(…, "X", True)`; `delete --cascade X` → the same.
- `delete` without `ENTITY_ID`: the controller is not called; output mentions `ENTITY_ID`.
- `delete --help` shows `Delete a card, issue, or document (a document's source file is kept).`, the argument's
  help and `Also delete all descendant cards (cards only).` (02.2.3's whitespace normalisation, `_plain`).

**acceptance — `tests/acceptance/test_cards.py`.** Reason: the command end to end through the real wiring on a
temporary store (design l. 89, 165-167); each test asserts the exit code and the parsed envelope.
- `add` then `delete <id>` exits 0, `data` is exactly `{"deleted": [<id>]}`; `show <id>` then answers
  `CardNotFoundError` (`brd:test_cli.py:532`).
- `delete nope` exits 1, `{"type": "CardNotFoundError", "message": "no card, issue, or document with id nope"}`
  (`:545`, `brd:test_cli_social.py:68`).
- `add P`, `add C --parent P`: `delete P` exits 1, `CardHasChildrenError`, `card <P> has children; use --cascade to
  delete them too`; both cards still in `cards` (`:553`).
- `add P`, `add A --parent P`, `add B --parent P`, `add G --parent A`: `delete P --cascade` exits 0 with
  `deleted == [G, A, B, P]` exactly; `cards` is empty; `show` of each answers `CardNotFoundError` (`:564`).
- `delete <leaf> --cascade` exits 0 with `[<leaf>]`.
- edges: `add P`, `add K --parent P`, `add O`, `add U`; with `blocked_by` rows (`O→K`, `O→U`) and a `refs` row
  (`O→P`, `explicit`) seeded by plain SQL, `delete P --cascade` exits 0 with `[K, P]`, removes `O→K` and `O→P`,
  and keeps `O→U` and the cards `O` and `U` (`brd:test_core.py:370,380`).
- two projects `home` and `away`, a card in each, `away`'s card with a child: from `home`, `delete <away card>` and
  `delete <away card> --cascade` exit 1, `CardNotFoundError`, message contains `belongs to project away (<away id>)`;
  `show` of both `away` cards still answers them (`brd:test_cli.py:950-953`).
- `add` a card in `home`, then from a folder outside every project `delete <its id>` exits 1, `ProjectNotFoundError`,
  at-or-above message with the resolved cwd, and the card is still stored.
- `delete` without `ENTITY_ID` exits 2.

### Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all clean with this change alone.

## Error paths

| Condition | Required behaviour |
|---|---|
| outside every registered root | `ProjectNotFoundError`, at-or-above message with the resolved cwd, exit 1, nothing deleted (checked first) |
| no card with that id (incl. prefix, `""`, an issue or document id) | `CardNotFoundError`, `no card, issue, or document with id {ID}`, exit 1, nothing deleted |
| a card of another project, with or without `--cascade`, with or without children | `CardNotFoundError`, foreign message with the owner, exit 1, nothing deleted |
| a card with children, no `--cascade` | `CardHasChildrenError`, `card {ID} has children; use --cascade to delete them too`, exit 1, nothing deleted |
| `--cascade` on a leaf | ok, `{"deleted": [ID]}` |
| without `ENTITY_ID`, an unknown option (`--pretty`, `--human` included) | Typer usage error, exit 2, not an envelope |
| a write fails in the store (lock, a child added between check and delete) | the whole delete rolled back; the exception propagates uncaught (02.3.1 l. 378) |

## Decisions recorded

- **One transaction for the whole cascade.** `brd` commits per card (`brd:db.py:729`), so a failure halfway leaves a
  partial delete. Here all or nothing; the output on success is identical. `brd:test_db.py:707`
  (`delete_incoming_edges` does not commit) is about that same atomicity and is replaced by the adapter test above.
- **The order is computed from the project's cards** (`in_project`), not from `brd`'s unscoped `list_children`. The
  `cards_parent_project_*` triggers keep a card's children in its project, so the two are the same set.
- **A stored parent cycle does not hang the walk** (`deletion_order` lists an id once). `brd` would recurse until it
  failed; only a corrupted store can reach this, and the store's foreign key then refuses the delete (rolled back).
- **Issue and document ids answer `CardNotFoundError`** with `brd`'s "no card, issue, or document" message and are
  never deleted, until stories 4 and 5 port their deletion. The help texts already say `brd`'s words.
- **Check and write are not one transaction**, as `brd` (and 02.3.2 l. 417-418): a child added between the check and
  the delete makes the delete fail on the foreign key, rolled back.

## Not ported, with the reason

- Deleting issues and documents: `brd:test_entities.py:42,56`, `brd:test_cli_issues.py:55-70`,
  `brd:test_cli_docs.py:80`, `brd:test_cli.py:1218,1232`, the issue half of `brd:test_master.py:822-845`: stories 4
  and 5 (card: out of scope).
- `brd:test_master.py:845`'s `resolve_status` assertion, and `brd:test_core.py:370,380`'s use of `block_card`: blockers
  and derived status are card 02.3.4; their edges are seeded by plain SQL here.
- The `PRAGMA foreign_keys=OFF` part of `brd:test_core.py:380` and `brd:test_db.py:686`: unlit's client always turns
  foreign keys on, and the incoming edges carry no foreign key, so the test without the pragma proves the same.
- `--pretty`/`--human` output of `delete`, its `CardHasChildrenError` refusal included (`brd`'s tests state no
  scenario for it): card 02.3.7.

## Out of scope

- Blockers (`block`, `unblock`), derived status, `tree`, `next` (sibling subtasks of story 3); issues, comments,
  documents, tags, references (stories 4-5).
- `--pretty`/`--human` on any card command (card 02.3.7).
- Any change to `add`, `show`, `list`, `update`, `init`, `projects`, `forget`, `purge`, `profile`, `terminal.py`,
  `bootstrap/`, migrations, the schema, the profile, `tests/architecture/test_rules.py`, CI; `uv tool install`,
  `~/.local`, the `brd` repository.

## Flagged for the maintainer

- `delete` is all-or-nothing where `brd` commits card by card (Decisions).
- `delete <issue or document id>` answers `CardNotFoundError` until stories 4-5.

## For the planner

One task, green alone: `CardHasChildren`, `deletion_order.py` with its unit table, `CardRepo.delete` on port, fake
and adapter (fixture gains the four tables), `DeleteCard`/`Deleted`/`Parental`/`DeleteCardResult`, service,
controller, command and `register`, the use-case tables, adapter, rendering and acceptance tests. Lines up to 140; no
`#` comments; `xarch where` before each new file.

---

# 02.3.3 board: `delete` a card — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A top-level `unlit delete ENTITY_ID [--cascade]` that deletes a card of the current project (with `--cascade` its whole subtree, children before their parent, in `brd`'s order) together with every edge pointing at it, in one transaction, and answers `{"ok": true, "data": {"deleted": [<ids>]}}`, refusing exactly as `brd` does.

**Architecture:** A pure rule `deletion_order` (`application/logic/deletion_order.py`) turns the project's cards into the post-order list of ids. `CardService.delete` checks project, card, owner (reusing `_project` and `_check_in_project`), computes the order, refuses with the new domain error `CardHasChildren` when there are children and no cascade, then calls the new port method `CardRepo.delete`, implemented by `DbCardRepo` (one `BEGIN IMMEDIATE` transaction) and `FakeCardRepo`. `BoardController.delete` maps the errors to `Outside | Missing | Foreign | Parental` and success to `Deleted`; `unlit/cli/commands/board.py` renders them with the existing `render`/`refuse`, `pretty=False`.

**Tech Stack:** Python 3.13, stdlib `sqlite3`, typer, pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/02-3-3-board-delete-a-fc610988.md` (prepended above this plan, verbatim). Read it before the task; the plan argues from it.

## Global Constraints

- Gates, each clean with this change alone: `timeout 300 uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No new runtime dependency; stdlib `sqlite3` in `adapters/` and `platform/` only; no schema or migration change.
- No `#` comments in `unlit/` or `tests/`; docstrings state a contract only; lines up to 140 characters.
- The working directory is read in `cli/` only, as `Path.cwd().resolve()`, and passed in.
- `error.type` strings (`ProjectNotFoundError`, `CardNotFoundError`, `CardHasChildrenError`) are literals in `unlit/cli/commands/board.py` only; `delete` renders with `pretty=False` and takes no `--pretty`/`--human` (card 02.3.7).
- Messages, exactly (no final period):
  - ``f"no registered project at or above {start}; run `unlit init` there"``
  - `f"no card, issue, or document with id {ID}"`
  - `f"no card with id {ID} in this project; it belongs to project {owner.name} ({owner.id})"`
  - `f"card {ID} has children; use --cascade to delete them too"`
- Help texts, exactly: command — `Delete a card, issue, or document (a document's source file is kept).`; argument (`ENTITY_ID`) — `Id of the card, issue, or document to delete.`; `--cascade` — `Also delete all descendant cards (cards only).`
- Success: `{"ok": true, "data": {"deleted": [<ids in deletion order>]}}`, one line, exit 0.
- `add`, `show`, `list`, `update` keep their behaviour and code. No change to `cli/terminal.py`, `bootstrap/`, `cli/dependencies.py`, `tests/cli/conftest.py`, migrations, the schema, the profile, `tests/architecture/test_rules.py`, CI. Do not push, do not run `uv tool install`, do not touch `~/.local`.
- Run `uv run xarch where <path>` before creating each new file.

## Review Focus

1. **A very deep subtree** (a chain of thousands of cards): `deletion_order` must not hit Python's recursion limit; it walks with an explicit stack. Pinned by the `a chain deeper than the recursion limit` row of `test_deletion_order.py` (Step 1).
2. **An empty id** `delete ""`: `CardNotFoundError` with `no card, issue, or document with id ` and nothing deleted. Pinned by the `an empty id is unknown` row of `test_delete_card.py` (Step 5).
3. **Running from a subfolder of the project**: the card is found through the deepest registered folder at or above the cwd and deleted. Pinned by `test_delete_from_a_subfolder_deletes_the_projects_card` (Step 13).
4. **A nested project deleting a card of the outer one**: refused as foreign, naming the outer project, nothing deleted. Pinned by `test_delete_in_a_nested_project_refuses_a_card_of_the_outer_one` (Step 13).
5. **An edge whose source is an issue** (a `blocked_by` / `refs` row from an issue to the deleted card): removed with the card, the issue kept. Pinned by `test_delete_removes_edges_from_an_issue_and_keeps_the_issue` (Step 9).

## File map

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/board/application/logic/deletion_order.py` | create | pure rule: ids to delete, post-order, cycle-safe, iterative |
| `tests/modules/board/application/logic/test_deletion_order.py` | create | its unit table |
| `unlit/modules/board/domain/errors.py` | modify (append) | `CardHasChildren` |
| `unlit/modules/board/application/ports/card_repo.py` | modify | `CardRepo.delete` |
| `unlit/modules/board/application/services/card_service.py` | modify | `CardService.delete` |
| `unlit/modules/board/contract/commands.py` | modify (append) | `DeleteCard` |
| `unlit/modules/board/contract/results.py` | modify | `Deleted`, `Parental`, `DeleteCardResult` |
| `unlit/modules/board/contract/__init__.py` | modify | export the new names |
| `unlit/modules/board/application/controller.py` | modify | `BoardController.delete` |
| `unlit/modules/board/adapters/db_card_repo.py` | modify | `DbCardRepo.delete` |
| `unlit/cli/commands/board.py` | modify | `delete` command, `register` |
| `tests/fakes/fake_card_repo.py` | modify | `FakeCardRepo.delete` |
| `tests/modules/board/builders.py` | modify | `G1_ID` |
| `tests/modules/board/application/test_delete_card.py` | create | use-case tables |
| `tests/modules/board/adapters/test_db_card_repo.py` | modify | fixture gains four tables; delete tests |
| `tests/cli/commands/test_board.py` | modify | rendering tests |
| `tests/acceptance/test_cards.py` | modify (append) | end-to-end tests |

---

## Task 1: `unlit delete`

One task, green alone (spec, "For the planner"): every piece below is needed for the command to exist, and the gates must pass only at the end.

**Files:**
- Create: `unlit/modules/board/application/logic/deletion_order.py`
- Create: `tests/modules/board/application/logic/test_deletion_order.py`
- Create: `tests/modules/board/application/test_delete_card.py`
- Modify: `unlit/modules/board/domain/errors.py` (append after line 38)
- Modify: `unlit/modules/board/application/ports/card_repo.py` (imports line 1; append after line 41)
- Modify: `unlit/modules/board/application/services/card_service.py` (imports lines 5-8; new method after `update`, before `_project` at line 75)
- Modify: `unlit/modules/board/contract/commands.py` (append after line 34)
- Modify: `unlit/modules/board/contract/results.py` (new classes after `Cyclic`, union after line 61)
- Modify: `unlit/modules/board/contract/__init__.py` (whole file)
- Modify: `unlit/modules/board/application/controller.py` (imports lines 1-29; append method after line 79)
- Modify: `unlit/modules/board/adapters/db_card_repo.py` (import line 1; new method after `update`, before `_card`)
- Modify: `unlit/cli/commands/board.py` (imports lines 7-23; constants after line 38; new function after `update`; `register` lines 134-139)
- Modify: `tests/fakes/fake_card_repo.py` (imports line 1; append method)
- Modify: `tests/modules/board/builders.py` (after line 56)
- Modify: `tests/modules/board/adapters/test_db_card_repo.py` (imports lines 9-13; fixture line 45; append tests)
- Modify: `tests/cli/commands/test_board.py` (imports lines 10-28; append tests)
- Modify: `tests/acceptance/test_cards.py` (append helpers and tests)

**Interfaces:**
- Consumes (already present): `Card` (`unlit.modules.board.domain.published`: `id, title, description, status, parent_id, created_at, updated_at`), `Owner(id, name)`; `CardService._project(cwd: Path) -> Owner` (raises `NoCurrentProject`), `CardService._check_in_project(project: Owner, card_id: str) -> None` (raises `CardNotFound`, then `CardInOtherProject`); `CardRepo.in_project(project_id, None, None) -> tuple[Card, ...]` oldest first; `Outside(start)`, `Missing(card_id)`, `Foreign(card_id, owner)` in `contract/results.py`; `render(data, *, pretty)`, `refuse(type, message, *, pretty)` in `unlit/cli/terminal.py`; `board_controller(ctx)` in `unlit/cli/dependencies.py`; test helper `controller(owners=(HOME, AWAY), cards=(), current=HOME, ...)` in `tests/modules/board/application/helpers.py`.
- Produces:
  - `deletion_order(card_id: str, cards: Sequence[Card]) -> tuple[str, ...]`
  - `CardHasChildren(card_id: str)` with attribute `.card_id`
  - `CardRepo.delete(self, card_ids: Sequence[str]) -> None` (port, `DbCardRepo`, `FakeCardRepo`)
  - `CardService.delete(self, cwd: Path, card_id: str, cascade: bool) -> tuple[str, ...]`
  - `DeleteCard(cwd: Path, card_id: str, cascade: bool)` (frozen dataclass)
  - `Deleted(card_ids: tuple[str, ...])`, `Parental(card_id: str)`, `DeleteCardResult = Deleted | Outside | Missing | Foreign | Parental`
  - `BoardController.delete(self, cmd: DeleteCard) -> DeleteCardResult`
  - CLI `delete(ctx, entity_id, cascade)` registered as `unlit delete`
  - `G1_ID = "a7a7a7a7-a7a7-4a7a-8a7a-a7a7a7a7a7a7"` in `tests/modules/board/builders.py`

### Part A — the pure rule

- [ ] **Step 1: Write the failing unit table**

Run first: `uv run xarch where unlit/modules/board/application/logic/deletion_order.py` and `uv run xarch where tests/modules/board/application/logic/test_deletion_order.py` (both: `application/logic/` in module `board`, unit tier; the test may import the module's `application/logic/` and `domain/`).

Create `tests/modules/board/application/logic/test_deletion_order.py`:

```python
import pytest

from unlit.modules.board.application.logic.deletion_order import deletion_order
from unlit.modules.board.domain.published import Card

DEPTH = 3000


def _card(id: str, parent_id: str | None = None) -> Card:
    return Card(id=id, title="t", description=None, status="todo", parent_id=parent_id, created_at="t", updated_at="t")


CHAIN = (_card("n0"), *(_card(f"n{i}", f"n{i - 1}") for i in range(1, DEPTH)))


@pytest.mark.parametrize("card_id, cards, then", [
    pytest.param("a", (_card("a"),), ("a",), id="a leaf is itself (brd test_core.py:337)"),
    pytest.param("a", (_card("a"), _card("b", "a")), ("b", "a"), id="a child goes first"),
    pytest.param("a", (_card("a"), _card("b", "a"), _card("c", "a")), ("b", "c", "a"), id="siblings oldest first"),
    pytest.param("p", (_card("p"), _card("a", "p"), _card("b", "p"), _card("g", "a")), ("g", "a", "b", "p"),
                 id="a sibling's subtree before the next sibling"),
    pytest.param("a", (_card("p"), _card("a", "p"), _card("s", "p"), _card("k", "a")), ("k", "a"),
                 id="only the card's own subtree"),
    pytest.param("p", (_card("p"), _card("c", "p"), _card("g", "c")), ("g", "c", "p"),
                 id="a grandchild before its parent (brd test_core.py:357)"),
    pytest.param("x", (_card("a"),), ("x",), id="a card not among the cards"),
    pytest.param("a", (_card("a", "b"), _card("b", "a")), ("b", "a"), id="a stored cycle ends"),
    pytest.param("n0", CHAIN, tuple(f"n{i}" for i in reversed(range(DEPTH))), id="a chain deeper than the recursion limit"),
])
def test_deletion_order(card_id, cards, then):
    assert deletion_order(card_id, cards) == then
```

- [ ] **Step 2: Run it to verify it fails**

Run: `timeout 300 uv run pytest tests/modules/board/application/logic/test_deletion_order.py -q`
Expected: FAIL — collection error `ModuleNotFoundError: No module named 'unlit.modules.board.application.logic.deletion_order'`.

- [ ] **Step 3: Write the rule**

Create `unlit/modules/board/application/logic/deletion_order.py`:

```python
from collections.abc import Iterator, Sequence

from unlit.modules.board.domain.published import Card


def deletion_order(card_id: str, cards: Sequence[Card]) -> tuple[str, ...]:
    """The ids to delete for the card `card_id`, `cards` being a project's cards oldest first: for each child of the
    card, in the order of `cards`, that child's own ids by the same rule, then `card_id` last. An id met a second time
    is not listed again; a `card_id` that is not among `cards` answers `(card_id,)`."""
    children: dict[str, list[str]] = {}
    for card in cards:
        if card.parent_id is not None:
            children.setdefault(card.parent_id, []).append(card.id)
    order: list[str] = []
    seen = {card_id}
    stack: list[tuple[str, Iterator[str]]] = [(card_id, iter(children.get(card_id, ())))]
    while stack:
        current, pending = stack[-1]
        child = next((candidate for candidate in pending if candidate not in seen), None)
        if child is None:
            stack.pop()
            order.append(current)
        else:
            seen.add(child)
            stack.append((child, iter(children.get(child, ()))))
    return tuple(order)
```

- [ ] **Step 4: Run it to verify it passes**

Run: `timeout 300 uv run pytest tests/modules/board/application/logic/test_deletion_order.py -q`
Expected: PASS, 9 passed.

### Part B — domain error, contract, port, fake, service, controller

- [ ] **Step 5: Write the failing use-case tables**

Run first: `uv run xarch where tests/modules/board/application/test_delete_card.py` (integration tier, mirrors `application/controller.py`, may import `tests/fakes/`).

Add to `tests/modules/board/builders.py`, after the line `K2_ID = "f2f2f2f2-f2f2-4f2f-8f2f-f2f2f2f2f2f2"`:

```python
G1_ID = "a7a7a7a7-a7a7-4a7a-8a7a-a7a7a7a7a7a7"
```

Create `tests/modules/board/application/test_delete_card.py`:

```python
"""Use case: delete a card of the current project, with `cascade` its whole subtree, children before their parent."""
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import AWAY, C1_ID, C2_ID, F1_ID, G1_ID, HOME, K1_ID, K2_ID, P1_ID, UNKNOWN, a_card
from unlit.modules.board.contract import (
    Card,
    CardDetail,
    DeleteCard,
    Deleted,
    Foreign,
    Missing,
    Outside,
    Parental,
    ShowCard,
    Shown,
)

HERE = Path("/r/home")
C1 = a_card(id=C1_ID, title="Lone")
P1 = a_card(id=P1_ID, title="Parent")
K1 = a_card(id=K1_ID, title="Child", parent_id=P1_ID, created_at="2026-01-03T00:00:00+00:00")
C2 = a_card(id=C2_ID, title="Second child", parent_id=P1_ID, created_at="2026-01-04T00:00:00+00:00")
K2 = a_card(id=K2_ID, title="Grandchild", parent_id=K1_ID, created_at="2026-01-05T00:00:00+00:00")
F1 = a_card(id=F1_ID, title="Far")
G1 = a_card(id=G1_ID, title="Far child", parent_id=F1_ID, created_at="2026-01-03T00:00:00+00:00")
FAMILY_ORDER = (K2_ID, K1_ID, C2_ID, P1_ID)


def _home(*cards: Card) -> tuple[tuple[str, Card], ...]:
    return tuple((HOME.id, card) for card in cards)


FAMILY = _home(P1, K2, C2, K1)


def _delete(card_id: str, cascade: bool = False, cwd: Path = HERE) -> DeleteCard:
    return DeleteCard(cwd, card_id, cascade)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"cards": _home(C1)}, _delete(C1_ID), Deleted((C1_ID,)),
                 id="a leaf card (brd test_core.py:337, test_cli.py:532)"),
    pytest.param({"cards": _home(C1)}, _delete(C1_ID, True), Deleted((C1_ID,)), id="a leaf card with cascade"),
    pytest.param({"cards": FAMILY}, _delete(P1_ID, True), Deleted(FAMILY_ORDER),
                 id="a subtree, in brd's order (brd test_core.py:357, test_cli.py:564)"),
    pytest.param({"cards": FAMILY}, _delete(K1_ID, True), Deleted((K2_ID, K1_ID)), id="a child's subtree only"),
    pytest.param({"cards": FAMILY, "current": None}, _delete(P1_ID, cwd=Path("/elsewhere")), Outside("/elsewhere"),
                 id="outside every project, before any other check"),
    pytest.param({}, _delete(UNKNOWN), Missing(UNKNOWN),
                 id="an unknown card (brd test_core.py:344, test_cli.py:545, test_cli_social.py:68)"),
    pytest.param({"cards": _home(C1)}, _delete(C1_ID[:8]), Missing(C1_ID[:8]), id="an id is matched exactly, no prefix"),
    pytest.param({"cards": _home(C1)}, _delete(""), Missing(""), id="an empty id is unknown"),
    pytest.param({"cards": ((AWAY.id, F1),)}, _delete(F1_ID), Foreign(F1_ID, AWAY),
                 id="a card of another project (brd test_cli.py:950, test_project_scope.py:238)"),
    pytest.param({"cards": ((AWAY.id, F1),)}, _delete(F1_ID, True), Foreign(F1_ID, AWAY),
                 id="a foreign card with cascade (brd test_cli.py:952, test_project_scope.py:240)"),
    pytest.param({"cards": ((AWAY.id, F1), (AWAY.id, G1))}, _delete(F1_ID), Foreign(F1_ID, AWAY),
                 id="a foreign card with children is refused as foreign"),
    pytest.param({"cards": _home(P1, K1)}, _delete(P1_ID), Parental(P1_ID),
                 id="a card with children, no cascade (brd test_core.py:349, test_cli.py:553)"),
])
def test_delete_card(given, when, then):
    assert controller(**given).delete(when) == then


@pytest.mark.parametrize("cards, when", [
    pytest.param(_home(C1), _delete(UNKNOWN), id="an unknown card"),
    pytest.param(_home(C1), _delete(C1_ID[:8]), id="a prefix of an id"),
    pytest.param(_home(C1), _delete(""), id="an empty id"),
    pytest.param((*_home(C1), (AWAY.id, F1)), _delete(F1_ID), id="a foreign card"),
    pytest.param((*_home(C1), (AWAY.id, F1)), _delete(F1_ID, True), id="a foreign leaf card with cascade"),
    pytest.param((*_home(C1), (AWAY.id, F1), (AWAY.id, G1)), _delete(F1_ID), id="a foreign card with children"),
    pytest.param((*_home(C1), (AWAY.id, F1), (AWAY.id, G1)), _delete(F1_ID, True), id="a foreign card with children and cascade"),
    pytest.param(FAMILY, _delete(P1_ID), id="a card with children, no cascade (brd test_core.py:354)"),
])
def test_a_refused_delete_deletes_nothing(cards, when):
    board = controller(cards=cards)
    before = [board.show(ShowCard(HERE, card.id)) for _, card in cards]
    board.delete(when)
    assert [board.show(ShowCard(HERE, card.id)) for _, card in cards] == before


def test_deleted_cards_are_gone_and_the_others_are_kept():
    board = controller(cards=(*FAMILY, *_home(C1)))
    assert board.delete(_delete(P1_ID, True)) == Deleted(FAMILY_ORDER)
    gone = [board.show(ShowCard(HERE, card_id)) for card_id in FAMILY_ORDER]
    assert (gone, board.show(ShowCard(HERE, C1_ID))) == ([Missing(card_id) for card_id in FAMILY_ORDER],
                                                         Shown(CardDetail(C1, (), HOME)))
```

- [ ] **Step 6: Run it to verify it fails**

Run: `timeout 300 uv run pytest tests/modules/board/application/test_delete_card.py -q`
Expected: FAIL — collection error `ImportError: cannot import name 'DeleteCard' from 'unlit.modules.board.contract'`.

- [ ] **Step 7: Implement domain error, contract, port, fake, service and controller**

7a. Append to `unlit/modules/board/domain/errors.py` (after `ParentCycle`):

```python


class CardHasChildren(Exception):
    def __init__(self, card_id: str) -> None:
        super().__init__(card_id)
        self.card_id = card_id
```

7b. Append to `unlit/modules/board/contract/commands.py` (after `UpdateCard`):

```python


@dataclass(frozen=True)
class DeleteCard:
    cwd: Path
    card_id: str
    cascade: bool
```

7c. In `unlit/modules/board/contract/results.py`, insert after the `Cyclic` class (before `AddCardResult = ...`):

```python
@dataclass(frozen=True)
class Deleted:
    card_ids: tuple[str, ...]


@dataclass(frozen=True)
class Parental:
    card_id: str


```

and append after the line `UpdateCardResult = Updated | Outside | Missing | Foreign | Derived | Invalid | Cyclic`:

```python
DeleteCardResult = Deleted | Outside | Missing | Foreign | Parental
```

7d. Replace the whole of `unlit/modules/board/contract/__init__.py` with:

```python
from unlit.modules.board.contract.commands import AddCard, DeleteCard, ListCards, ShowCard, UpdateCard
from unlit.modules.board.contract.results import (
    AddCardResult,
    Added,
    Cyclic,
    DeleteCardResult,
    Deleted,
    Derived,
    Foreign,
    Invalid,
    ListCardsResult,
    Listed,
    Missing,
    Outside,
    Parental,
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
    "DeleteCard",
    "Added",
    "Shown",
    "Listed",
    "Updated",
    "Deleted",
    "Outside",
    "Missing",
    "Foreign",
    "Derived",
    "Invalid",
    "Cyclic",
    "Parental",
    "AddCardResult",
    "ShowCardResult",
    "ListCardsResult",
    "UpdateCardResult",
    "DeleteCardResult",
    "Card",
    "CardDetail",
    "Owner",
]
```

(If `ruff check` asks for a different import order inside the parenthesised list, run `uv run ruff check --fix unlit/modules/board/contract/__init__.py` and keep its order.)

7e. In `unlit/modules/board/application/ports/card_repo.py`, change line 1 to:

```python
from collections.abc import Mapping, Sequence
```

and append after the `update` method:

```python

    def delete(self, card_ids: Sequence[str]) -> None:
        """Delete, in the given order, each card whose id is in `card_ids`, with every `blocked_by` and `refs` row
        pointing at it from any project and every row of its own, all in one atomic step: every one of them, or none,
        the refusal raising. An id that is not a card is skipped."""
        ...
```

7f. In `tests/fakes/fake_card_repo.py`, change line 1 to:

```python
from collections.abc import Iterable, Mapping, Sequence
```

and append after the `update` method:

```python

    def delete(self, card_ids: Sequence[str]) -> None:
        for card_id in card_ids:
            self._cards.pop(card_id, None)
```

7g. In `unlit/modules/board/application/services/card_service.py`, replace the import lines 5-8 with:

```python
from unlit.modules.board.application.logic.deletion_order import deletion_order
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
```

and insert, after the `update` method and before `def _project`:

```python
    def delete(self, cwd: Path, card_id: str, cascade: bool) -> tuple[str, ...]:
        project = self._project(cwd)
        self._check_in_project(project, card_id)
        order = deletion_order(card_id, self._repo.in_project(project.id, None, None))
        if len(order) > 1 and not cascade:
            raise CardHasChildren(card_id)
        self._repo.delete(order)
        return order

```

7h. In `unlit/modules/board/application/controller.py`, replace the two import blocks (lines 2-29) with:

```python
from unlit.modules.board.contract import (
    AddCard,
    AddCardResult,
    Added,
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
    Missing,
    Outside,
    Parental,
    ShowCard,
    ShowCardResult,
    Shown,
    UpdateCard,
    UpdateCardResult,
    Updated,
)
from unlit.modules.board.domain.errors import (
    CardHasChildren,
    CardInOtherProject,
    CardNotFound,
    NoCurrentProject,
    ParentCycle,
    StatusIsDerived,
    UnknownStatus,
)
```

and append after the `update` method:

```python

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
```

- [ ] **Step 8: Run the use-case tables to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/board/application -q`
Expected: PASS (the 12 + 7 + 1 new tests and every existing board application test).

### Part C — the adapter

- [ ] **Step 9: Write the failing adapter tests**

In `tests/modules/board/adapters/test_db_card_repo.py`, replace the import lines 9-13 with:

```python
from unlit.platform.sql.client import Migration, SqliteClient
from unlit.platform.sql.tables.blocked_by import BLOCKED_BY
from unlit.platform.sql.tables.cards import CARDS
from unlit.platform.sql.tables.comments import COMMENTS
from unlit.platform.sql.tables.entities import ENTITIES
from unlit.platform.sql.tables.issues import ISSUES
from unlit.platform.sql.tables.projects import PROJECTS
from unlit.platform.sql.tables.refs import REFS
from unlit.platform.sql.tables.tags import TAGS
```

replace the fixture line `client = SqliteClient(path, (Migration(1, (*PROJECTS, *ENTITIES, *CARDS, *ISSUES)),))` with:

```python
    client = SqliteClient(path, (Migration(1, (*PROJECTS, *ENTITIES, *CARDS, *ISSUES, *BLOCKED_BY, *REFS, *COMMENTS, *TAGS)),))
```

and append at the end of the file:

```python


ONE = _card("01010101-0101-4101-8101-010101010101", None, "2026-11-28T20:10:01+00:00")
TWO = _card("02020202-0202-4202-8202-020202020202", None, "2026-11-28T20:10:02+00:00")
THREE = _card("03030303-0303-4303-8303-030303030303", None, "2026-11-28T20:10:03+00:00")
UNDER_ONE = _card("04040404-0404-4404-8404-040404040404", ONE.id, "2026-11-28T20:10:04+00:00")


def _write(path: Path, sql: str, rows: list[tuple]) -> None:
    connection = sqlite3.connect(path)
    try:
        connection.executemany(sql, rows)
        connection.commit()
    finally:
        connection.close()


def _blocked(path: Path, *rows: tuple[str, str]) -> None:
    _write(path, "INSERT INTO blocked_by (card_id, blocks_on_id) VALUES (?, ?)", list(rows))


def _refs(path: Path, *rows: tuple[str, str, str]) -> None:
    _write(path, "INSERT INTO refs (src_id, dst_id, origin) VALUES (?, ?, ?)", list(rows))


def _edges(path: Path) -> tuple[list[tuple], list[tuple]]:
    return (_plain(path, "SELECT card_id, blocks_on_id FROM blocked_by ORDER BY card_id, blocks_on_id"),
            _plain(path, "SELECT src_id, dst_id, origin FROM refs ORDER BY src_id, dst_id, origin"))


def test_a_deleted_card_is_gone_for_a_plain_connection(repo: DbCardRepo, path: Path):
    repo.add(HOME.id, ONE)
    repo.add(HOME.id, TWO)
    repo.delete([ONE.id])
    entities = _plain(path, "SELECT id FROM entities WHERE kind = 'card'")
    cards = _plain(path, "SELECT id FROM cards")
    assert (repo.get(ONE.id), entities, cards) == (None, [(TWO.id,)], [(TWO.id,)])


def test_delete_removes_the_cards_edges_in_both_directions(repo: DbCardRepo, path: Path):
    for card in (ONE, TWO, THREE):
        repo.add(HOME.id, card)
    _blocked(path, (THREE.id, ONE.id), (ONE.id, TWO.id))
    repo.delete([ONE.id])
    assert (_edges(path), repo.get(TWO.id), repo.get(THREE.id)) == (([], []), TWO, THREE)


def test_delete_removes_every_edge_pointing_at_the_card_and_keeps_the_others(repo: DbCardRepo, path: Path):
    for card in (ONE, TWO, THREE):
        repo.add(HOME.id, card)
    _blocked(path, (THREE.id, ONE.id), (THREE.id, TWO.id))
    _refs(path, (TWO.id, ONE.id, "explicit"), (THREE.id, ONE.id, "link"))
    repo.delete([ONE.id])
    assert _edges(path) == ([(THREE.id, TWO.id)], [])


def test_delete_removes_edges_from_a_card_of_another_project(repo: DbCardRepo, path: Path):
    repo.add(HOME.id, ONE)
    repo.add(AWAY.id, TWO)
    _blocked(path, (TWO.id, ONE.id))
    _refs(path, (TWO.id, ONE.id, "explicit"))
    repo.delete([ONE.id])
    assert (_edges(path), repo.get(TWO.id)) == (([], []), TWO)


def test_delete_removes_edges_from_an_issue_and_keeps_the_issue(repo: DbCardRepo, path: Path):
    repo.add(HOME.id, ONE)
    _blocked(path, (ISSUE_ID, ONE.id))
    _refs(path, (ISSUE_ID, ONE.id, "link"))
    repo.delete([ONE.id])
    assert (_edges(path), _plain(path, "SELECT kind FROM entities WHERE id = ?", ISSUE_ID)) == (([], []), [("issue",)])


def test_delete_removes_the_cards_own_comments_tags_and_refs_and_keeps_another_cards(repo: DbCardRepo, path: Path):
    repo.add(HOME.id, ONE)
    repo.add(HOME.id, TWO)
    _write(path, "INSERT INTO comments (id, entity_id, author, body, created_at) VALUES (?, ?, 'me', 'b', '2026-01-01T00:00:00+00:00')",
           [("k1", ONE.id), ("k2", TWO.id)])
    _write(path, "INSERT INTO tags (entity_id, tag) VALUES (?, 'x')", [(ONE.id,), (TWO.id,)])
    _refs(path, (ONE.id, TWO.id, "explicit"), (TWO.id, ISSUE_ID, "link"))
    repo.delete([ONE.id])
    kept = (_plain(path, "SELECT id FROM comments"), _plain(path, "SELECT entity_id FROM tags"), _edges(path)[1])
    assert kept == ([("k2",)], [(TWO.id,)], [(TWO.id, ISSUE_ID, "link")])


def test_delete_of_a_child_then_its_parent_removes_both(repo: DbCardRepo, path: Path):
    repo.add(HOME.id, ONE)
    repo.add(HOME.id, UNDER_ONE)
    repo.delete([UNDER_ONE.id, ONE.id])
    cards = _plain(path, "SELECT id FROM entities WHERE kind = 'card'")
    assert (repo.get(ONE.id), repo.get(UNDER_ONE.id), cards) == (None, None, [])


def test_a_refused_delete_removes_nothing_at_all(repo: DbCardRepo, path: Path):
    for card in (ONE, UNDER_ONE, TWO, THREE):
        repo.add(HOME.id, card)
    _blocked(path, (THREE.id, ONE.id), (THREE.id, TWO.id))
    _refs(path, (THREE.id, UNDER_ONE.id, "explicit"))
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        repo.delete([TWO.id, ONE.id, UNDER_ONE.id])
    kept = (repo.get(TWO.id), repo.get(ONE.id), repo.get(UNDER_ONE.id))
    assert (kept, _edges(path)) == ((TWO, ONE, UNDER_ONE), ([(THREE.id, ONE.id), (THREE.id, TWO.id)],
                                                            [(THREE.id, UNDER_ONE.id, "explicit")]))


def test_a_failed_delete_leaves_no_lock_behind(repo: DbCardRepo):
    repo.add(HOME.id, ONE)
    repo.add(HOME.id, UNDER_ONE)
    with pytest.raises(sqlite3.IntegrityError):
        repo.delete([ONE.id])
    repo.add(HOME.id, BARE)
    assert repo.get(BARE.id) == BARE


def test_delete_skips_an_issue_id_and_the_edges_pointing_at_it(repo: DbCardRepo, path: Path):
    repo.add(HOME.id, ONE)
    _blocked(path, (ONE.id, ISSUE_ID))
    _refs(path, (ONE.id, ISSUE_ID, "link"))
    repo.delete([ISSUE_ID])
    issue = _plain(path, "SELECT kind FROM entities WHERE id = ?", ISSUE_ID)
    assert (issue, _edges(path)) == ([("issue",)], ([(ONE.id, ISSUE_ID)], [(ONE.id, ISSUE_ID, "link")]))


def test_delete_skips_an_unknown_id(repo: DbCardRepo):
    repo.add(HOME.id, ONE)
    repo.delete([UNKNOWN])
    assert repo.get(ONE.id) == ONE
```

Origins (spec "Tests", adapter list): the first test is `brd test_db.py:663`, the both-directions test `:669`, the incoming-edges test `:686`, the other-project test `brd test_master.py:822` (its `delete_card` half), the refused test replaces `brd test_db.py:707`. They are named in this plan, not in `#` comments.

- [ ] **Step 10: Run them to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/board/adapters/test_db_card_repo.py -q`
Expected: the 11 new tests FAIL with `AttributeError: 'DbCardRepo' object has no attribute 'delete'`; every existing test still PASSES (the fixture's extra tables change nothing for them).

- [ ] **Step 11: Implement `DbCardRepo.delete`**

In `unlit/modules/board/adapters/db_card_repo.py`, change line 1 to:

```python
from collections.abc import Mapping, Sequence
```

and insert after the `update` method (before the module-level `def _card`):

```python
    def delete(self, card_ids: Sequence[str]) -> None:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                for card_id in card_ids:
                    if connection.execute("SELECT 1 FROM cards WHERE id = ?", (card_id,)).fetchone() is None:
                        continue
                    connection.execute("DELETE FROM blocked_by WHERE blocks_on_id = ?", (card_id,))
                    connection.execute("DELETE FROM refs WHERE dst_id = ?", (card_id,))
                    connection.execute("DELETE FROM entities WHERE id = ? AND kind = 'card'", (card_id,))
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
```

The `ON DELETE CASCADE` foreign keys remove the `cards` row, its outgoing `blocked_by`/`refs`, its `comments` and `tags`; `blocks_on_id`/`dst_id` carry no foreign key, hence the two explicit deletes. A parent deleted before its child fails on `cards.parent_id` (no `ON DELETE`), and the rollback restores everything.

- [ ] **Step 12: Run them to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/board/adapters/test_db_card_repo.py -q`
Expected: PASS, every test.

### Part D — the command

- [ ] **Step 13: Write the failing rendering and acceptance tests**

13a. In `tests/cli/commands/test_board.py`, replace the contract import block (lines 10-28) with:

```python
from unlit.modules.board.contract import (
    AddCard,
    Added,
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
    Missing,
    Outside,
    Owner,
    Parental,
    ShowCard,
    Shown,
    UpdateCard,
    Updated,
)
```

and append at the end of the file:

```python


def test_deleted_ids_are_one_line_in_their_order(client):
    shown = client(board=_board(delete=lambda cmd: Deleted(("g", "a", "p"))))(["delete", "p"]).output
    assert shown == '{"ok": true, "data": {"deleted": ["g", "a", "p"]}}\n'


@pytest.mark.parametrize("result, shown", [
    pytest.param(Outside("/r/x"), _error("ProjectNotFoundError", NOT_ABOVE), id="outside every project is the error envelope"),
    pytest.param(Missing("nope"), _error("CardNotFoundError", "no card, issue, or document with id nope"),
                 id="an unknown id names cards, issues and documents"),
    pytest.param(Foreign("f1", AWAY), _error("CardNotFoundError", FOREIGN), id="a card of another project names its owner"),
    pytest.param(Parental("p"), _error("CardHasChildrenError", "card p has children; use --cascade to delete them too"),
                 id="a card with children asks for cascade"),
])
def test_delete(client, result, shown):
    assert client(board=_board(delete=lambda cmd: result))(["delete", "X"]).output == shown


def _deleted(cmd: DeleteCard) -> Deleted:
    return Deleted((str(cmd.cwd), cmd.card_id, repr(cmd.cascade), type(cmd).__name__))


@pytest.mark.parametrize("args, cascade", [
    pytest.param(["delete", "X"], False, id="no cascade by default"),
    pytest.param(["delete", "X", "--cascade"], True, id="cascade after the id"),
    pytest.param(["delete", "--cascade", "X"], True, id="cascade before the id"),
])
def test_delete_sends_the_resolved_working_directory_the_id_and_cascade(client, tmp_path: Path, monkeypatch, args, cascade):
    monkeypatch.chdir(tmp_path)
    data = json.loads(client(board=_board(delete=_deleted))(args).output)["data"]
    assert data["deleted"] == [str(tmp_path.resolve()), "X", repr(cascade), "DeleteCard"]


def test_delete_without_an_id_does_not_ask_the_controller(client):
    board = _board()
    result = client(board=board)(["delete"])
    assert "ENTITY_ID" in _plain(result.output)
    board.delete.assert_not_called()


def test_delete_help_explains_its_argument_and_option(client):
    shown = _plain(client()(["delete", "--help"]).output)
    texts = ("Delete a card, issue, or document (a document's source file is kept).",
             "Id of the card, issue, or document to delete.", "Also delete all descendant cards (cards only).")
    assert ([flag in shown for flag in ("ENTITY_ID", "--cascade")], [text in shown for text in texts]) == (
        [True, True], [True, True, True])
```

13b. Append to `tests/acceptance/test_cards.py`:

```python


def _sql(settings: Settings, sql: str, *parameters: object) -> list[tuple]:
    connection = sqlite3.connect(settings.data_dir / "unlit.db")
    try:
        rows = connection.execute(sql, parameters).fetchall()
        connection.commit()
        return rows
    finally:
        connection.close()


def test_delete_answers_the_deleted_id_and_the_card_is_gone(client, settings, home):
    card = _data(client(["add", "--title", "A"]))
    assert _data(client(["delete", card["id"]])) == {"deleted": [card["id"]]}
    assert _error(client(["show", card["id"]])) == {
        "type": "CardNotFoundError", "message": f"no card, issue, or document with id {card['id']}"}
    assert _cards(settings) == []


def test_delete_of_an_unknown_id_is_refused(client, home):
    assert _error(client(["delete", "nope"])) == {"type": "CardNotFoundError", "message": "no card, issue, or document with id nope"}


def test_delete_of_a_card_with_children_needs_cascade_and_deletes_nothing(client, settings, home):
    parent = _data(client(["add", "--title", "P"]))
    child = _data(client(["add", "--title", "C", "--parent", parent["id"]]))
    assert _error(client(["delete", parent["id"]])) == {
        "type": "CardHasChildrenError", "message": f"card {parent['id']} has children; use --cascade to delete them too"}
    assert sorted(_cards(settings)) == sorted([(parent["id"], "P"), (child["id"], "C")])


def test_delete_with_cascade_deletes_the_subtree_children_first(client, settings, home):
    parent = _data(client(["add", "--title", "P"]))["id"]
    first = _data(client(["add", "--title", "A", "--parent", parent]))["id"]
    second = _data(client(["add", "--title", "B", "--parent", parent]))["id"]
    grandchild = _data(client(["add", "--title", "G", "--parent", first]))["id"]
    assert _data(client(["delete", parent, "--cascade"])) == {"deleted": [grandchild, first, second, parent]}
    assert _cards(settings) == []
    assert [_error(client(["show", card_id]))["type"] for card_id in (grandchild, first, second, parent)] == [
        "CardNotFoundError"] * 4


def test_delete_of_a_leaf_with_cascade_deletes_just_it(client, home):
    card = _data(client(["add", "--title", "A"]))
    assert _data(client(["delete", card["id"], "--cascade"])) == {"deleted": [card["id"]]}


def test_delete_removes_the_edges_pointing_at_the_deleted_cards_and_keeps_the_others(client, settings, home):
    parent = _data(client(["add", "--title", "P"]))["id"]
    child = _data(client(["add", "--title", "K", "--parent", parent]))["id"]
    other = _data(client(["add", "--title", "O"]))["id"]
    unrelated = _data(client(["add", "--title", "U"]))["id"]
    _sql(settings, "INSERT INTO blocked_by (card_id, blocks_on_id) VALUES (?, ?), (?, ?)", other, child, other, unrelated)
    _sql(settings, "INSERT INTO refs (src_id, dst_id, origin) VALUES (?, ?, 'explicit')", other, parent)
    assert _data(client(["delete", parent, "--cascade"])) == {"deleted": [child, parent]}
    edges = (_sql(settings, "SELECT card_id, blocks_on_id FROM blocked_by"), _sql(settings, "SELECT src_id, dst_id FROM refs"))
    assert edges == ([(other, unrelated)], [])
    assert sorted(_cards(settings)) == sorted([(other, "O"), (unrelated, "U")])


def test_delete_refuses_a_card_of_another_project_with_or_without_cascade(client, tmp_path: Path, monkeypatch, home):
    _data(client(["add", "--title", "Mine"]))
    project = _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "Far"]))
    far_child = _data(client(["add", "--title", "Far child", "--parent", far["id"]]))
    monkeypatch.chdir(tmp_path / "home")
    errors = (_error(client(["delete", far["id"]])), _error(client(["delete", far["id"], "--cascade"])))
    assert [error["type"] for error in errors] == ["CardNotFoundError"] * 2
    assert [f"belongs to project away ({project['id']})" in error["message"] for error in errors] == [True, True]
    assert [_data(client(["show", card["id"]]))["id"] for card in (far, far_child)] == [far["id"], far_child["id"]]


def test_delete_in_a_nested_project_refuses_a_card_of_the_outer_one(client, settings, tmp_path: Path, monkeypatch, home):
    outer = _data(client(["add", "--title", "Outer"]))
    _project(client, tmp_path / "home" / "inner", monkeypatch)
    assert _error(client(["delete", outer["id"]])) == {
        "type": "CardNotFoundError",
        "message": f"no card with id {outer['id']} in this project; it belongs to project home ({home['id']})"}
    assert _cards(settings) == [(outer["id"], "Outer")]


def test_delete_from_a_subfolder_deletes_the_projects_card(client, settings, tmp_path: Path, monkeypatch, home):
    card = _data(client(["add", "--title", "A"]))
    sub = tmp_path / "home" / "src"
    sub.mkdir()
    monkeypatch.chdir(sub)
    assert _data(client(["delete", card["id"]])) == {"deleted": [card["id"]]}
    assert _cards(settings) == []


def test_delete_outside_every_project_is_refused_and_deletes_nothing(client, settings, tmp_path: Path, monkeypatch, home):
    card = _data(client(["add", "--title", "A"]))
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    monkeypatch.chdir(folder)
    message = f"no registered project at or above {folder.resolve()}; run `unlit init` there"
    assert _error(client(["delete", card["id"]])) == {"type": "ProjectNotFoundError", "message": message}
    assert _cards(settings) == [(card["id"], "A")]


def test_delete_without_an_id_is_a_usage_error(client, home):
    result = client(["delete"])
    assert (result.exit_code, result.stdout) == (2, "")
```

Origins (spec "Tests", acceptance list): `brd test_cli.py:532` (first), `:545` and `brd test_cli_social.py:68` (unknown), `:553` (children), `:564` (cascade order), `brd test_core.py:370,380` (edges), `brd test_cli.py:950-953` (other project).

- [ ] **Step 14: Run them to verify they fail**

Run: `timeout 300 uv run pytest tests/cli/commands/test_board.py tests/acceptance/test_cards.py -q`
Expected: the new tests FAIL — Typer answers `No such command 'delete'` (exit 2), so `json.loads` raises / the `_data`/`_error` exit-code assertions fail; `test_delete_without_an_id_is_a_usage_error` may already pass (exit 2 for an unknown command). Every existing test still PASSES.

- [ ] **Step 15: Implement the command**

In `unlit/cli/commands/board.py`, replace the contract import block (lines 7-23) with:

```python
from unlit.modules.board.contract import (
    AddCard,
    Added,
    Card,
    Cyclic,
    DeleteCard,
    Deleted,
    Derived,
    Foreign,
    Invalid,
    ListCards,
    Listed,
    Missing,
    Outside,
    Parental,
    ShowCard,
    Shown,
    UpdateCard,
    Updated,
)
```

add after the line `_ClearParent = typer.Option(False, "--clear-parent", help="Detach the card from its parent.")`:

```python
_DeletedId = typer.Argument(..., metavar="ENTITY_ID", help="Id of the card, issue, or document to delete.")
_Cascade = typer.Option(False, "--cascade", help="Also delete all descendant cards (cards only).")
```

insert after the `update` function (before `def _detail`):

```python
def delete(ctx: typer.Context, entity_id: str = _DeletedId, cascade: bool = _Cascade) -> None:
    """Delete a card, issue, or document (a document's source file is kept)."""
    match board_controller(ctx).delete(DeleteCard(Path.cwd().resolve(), entity_id, cascade)):
        case Deleted(card_ids):
            render({"deleted": list(card_ids)}, pretty=False)
        case Outside(start):
            refuse("ProjectNotFoundError", f"no registered project at or above {start}; run `unlit init` there", pretty=False)
        case Missing(missing_id):
            refuse("CardNotFoundError", f"no card, issue, or document with id {missing_id}", pretty=False)
        case Foreign(foreign_id, owner):
            refuse(
                "CardNotFoundError",
                f"no card with id {foreign_id} in this project; it belongs to project {owner.name} ({owner.id})",
                pretty=False,
            )
        case Parental(parent_id):
            refuse("CardHasChildrenError", f"card {parent_id} has children; use --cascade to delete them too", pretty=False)


```

The argument carries `metavar="ENTITY_ID"`, beside the spec's `help`: the installed Typer otherwise shows the parameter as lowercase `entity_id` (in `--help` and in `Missing argument 'entity_id'.`), and the spec requires `ENTITY_ID` as `brd` shows it; `update`'s `_CardId` does the same with `metavar="CARD_ID"`.

and replace `register` (lines 134-139) with:

```python
def register(cli: typer.Typer) -> None:
    """Add `add`, `show`, `list`, `update` and `delete` to `cli` as top-level commands."""
    cli.command()(add)
    cli.command()(show)
    cli.command(name="list")(list_cards)
    cli.command()(update)
    cli.command()(delete)
```

- [ ] **Step 16: Run them to verify they pass**

Run: `timeout 300 uv run pytest tests/cli/commands/test_board.py tests/acceptance/test_cards.py -q`
Expected: PASS, every test.

### Part E — gates and commit

- [ ] **Step 17: Run the three gates**

Run: `timeout 300 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all tests pass; `All checks passed!`; `OK: no violations` with nothing under `strict:`.

If `xarch check --strict` reports `no-duplicates` for `delete` and another command in `unlit/cli/commands/board.py` (the repeated at-or-above or foreign `refuse` calls), follow its `fix:` line by adding, in that file, the private helpers

```python
def _outside(start: str) -> NoReturn:
    refuse("ProjectNotFoundError", f"no registered project at or above {start}; run `unlit init` there", pretty=False)


def _foreign(card_id: str, owner: Owner) -> NoReturn:
    refuse(
        "CardNotFoundError",
        f"no card with id {card_id} in this project; it belongs to project {owner.name} ({owner.id})",
        pretty=False,
    )
```

(`from typing import NoReturn`; `Owner` imported from `unlit.modules.board.contract`), and calling `_outside(start)` / `_foreign(foreign_id, owner)` in the `case` arms of the commands it names; rerun Step 17. If any other violation shows, fix the code by its `fix:` and `hint:` lines, never the check.

- [ ] **Step 18: Commit**

```bash
git add unlit/modules/board/application/logic/deletion_order.py \
        unlit/modules/board/domain/errors.py \
        unlit/modules/board/application/ports/card_repo.py \
        unlit/modules/board/application/services/card_service.py \
        unlit/modules/board/contract/commands.py \
        unlit/modules/board/contract/results.py \
        unlit/modules/board/contract/__init__.py \
        unlit/modules/board/application/controller.py \
        unlit/modules/board/adapters/db_card_repo.py \
        unlit/cli/commands/board.py \
        tests/fakes/fake_card_repo.py \
        tests/modules/board/builders.py \
        tests/modules/board/application/logic/test_deletion_order.py \
        tests/modules/board/application/test_delete_card.py \
        tests/modules/board/adapters/test_db_card_repo.py \
        tests/cli/commands/test_board.py \
        tests/acceptance/test_cards.py
git commit -m "feat: unlit delete, a card and with --cascade its subtree in brd's order, edges to it removed, all at once"
```

---

## Self-review against the spec

**Spec coverage.**
- Intent, signature, help texts, `ENTITY_ID` → Step 15; Step 13a help/usage tests; Step 13b usage error exit 2.
- Checks 1-4 in order (project → card → owner → children) → Step 7g (`_project`, `_check_in_project`, then `CardHasChildren`); rows "outside … before any other check", "a foreign card with children is refused as foreign" pin the order (Step 5).
- Check 5 order → `deletion_order` (Step 3) with the spec's eight rows plus the deep chain (Step 1); family `(K2, K1, C2, P1)` given out of creation order (Step 5); acceptance `[G, A, B, P]` (Step 13b).
- Edge removal, own rows by cascade, other rows untouched, one transaction → Step 11; adapter tests in Step 9 (both directions, incoming, other project, issue source, own comments/tags/refs, child-then-parent, refused all-or-nothing, no lock, issue skipped, unknown skipped, plain connection).
- Answer envelope → Step 15; Step 13a exact line.
- Issues and documents answer `CardNotFoundError` → `_check_in_project` uses `CardRepo.get` (None for them); adapter skips non-cards (Step 9 test).
- Required outcome 1-9 → Steps 7a (1), 3 (2), 7e (3), 7g (4), 7b-7d (5), 7h (6), 11 (7), 15 (8), 5/7f/9 (9). No change to `bootstrap/app.py`, `cli/dependencies.py`, `tests/cli/conftest.py`, schema, migrations.
- Use-case second table (refusals that reach the cards, no `Outside` row) and the fresh-controller check → Step 5.
- Gates → Step 17.

**Placeholder scan.** Every code step shows the code; the only conditional step (no-duplicates helpers, Step 17) gives the helpers in full.

**Type consistency.** `deletion_order(card_id, cards) -> tuple[str, ...]` used in Step 7g; `CardRepo.delete(card_ids: Sequence[str])` takes that tuple; `CardService.delete(cwd, card_id, cascade) -> tuple[str, ...]` → `Deleted(card_ids: tuple[str, ...])`; `DeleteCard(cwd, card_id, cascade)` field names match controller use `cmd.cwd, cmd.card_id, cmd.cascade`; `Parental(card_id)` ↔ `CardHasChildren.card_id`; CLI match arms destructure `Deleted(card_ids)`, `Parental(parent_id)` positionally (dataclass `__match_args__`).

**Deviation from the spec, one.** `_DeletedId` carries `metavar="ENTITY_ID"` (Step 15): without it the installed Typer shows `entity_id`, against the spec's own required outcome (`ENTITY_ID`, as `brd`). Flag it to the maintainer.

**Review Focus.** Five lines, each pinned by a test in Steps 1, 5, 9 and 13b.
<!-- task-pipeline: validated -->
