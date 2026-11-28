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
