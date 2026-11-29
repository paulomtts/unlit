# 02.3.5 board: `tree` — spec

Card `45a1e213`, story 3 (Cards) of phase 02, fifth subtask. Built on 02.3.4 (`71e66cc2`, present at `fa3d162`).
Parent design: `docs/superpowers/specs/2026-11-28-phase-02-board-design.md` (cited as *design*, by line). Earlier
specs: `docs/superpowers/specs/02-3-1-board-add-and-5e6157c3.md` (*02.3.1*), `02-3-4-board-block-71e66cc2.md`
(*02.3.4*), by line. Inventory: `docs/superpowers/specs/2026-11-28-brd-inventory.md` (*inventory*). Source ported:
`/home/mtts/Code/brd` at `b2635ed`, read-only (cited as `brd:<file>:<line>`).

## Intent

One new board command, the first one with a human rendering:

- **`unlit tree`** answers the current project's cards as nested nodes: its parentless cards oldest first, each with
  its children oldest first, all the way down. Each node carries `id`, `title`, `description`, the derived `status`,
  `blocked_by`, `blockers`, `created_at`, `updated_at` and `children` (nodes), in that order.
- **`unlit tree CARD_ID`** answers a one-element list: the tree rooted at that card of the current project.
- **`--pretty` / `--human`** prints `brd`'s tree text instead (`└── `, `├── `, `│   `, `    `), and the errors as
  `Error (Type): message`.
- Not `next` (02.3.6), not `--pretty`/`--human` on any other command (02.3.7, `e18a73da`), not export's node shape
  without `blockers` (story 6), not the README (story 7).

## Inherited constraints

| Constraint | Source |
|---|---|
| `tree`: roots are the project's parentless cards by creation time; children by creation time; each node carries the derived status, `blocked_by` and `blockers`; `tree ID` answers a one-element list | design l. 133-135 |
| The derived status and blocker entries, as 02.3.4 defines them (`resolve_status`, `blocker_entries`, `blocked_by` ascending by id) | design l. 127-131; 02.3.4 l. 60-114 |
| A command acts on the current project, the deepest registered folder at or above the working directory; a foreign id is refused with the owner's name; blocker targets may be in another project | design l. 138-140 |
| Edges to something forgotten read "not-found" | design l. 140-141 |
| Ids are full uuid4 strings matched exactly; no prefix matching | design l. 132 |
| Same JSON envelope, field names, `error.type`, exit codes; ids and timestamps compared by shape | design l. 17-22 |
| One JSON line on standard output, errors included; exit 0 or 1; `--pretty` and `--human` both give `brd`'s text rendering, glyphs included | design l. 153-156 |
| Board commands are top level (`unlit tree`) | design l. 108-110 |
| Rewrite into the rings, not a copy; `brd`'s tests ported as scenarios; oddities ported as they are and listed | design l. 32-35, 48, 81 |
| No SQL outside `adapters/`/`platform/`; working directory read in `cli/` | design l. 60-61, 120-121 |
| No loosening, no baseline, no edit of `tests/architecture/test_rules.py` or the profile | design l. 57-59; `AGENTS.md` |
| The three gates pass with this subtask alone; it is a vertical slice | design l. 67-71; card |
| No `#` comments in `unlit/` or `tests/`; docstrings state a contract only; no new runtime dependency | design l. 65-66, 72-73; card |
| Domain rules: unit tables, one per rule; use case: one Given/When/Then table, a row per `Result` variant; commands: rendering and acceptance | design l. 161-167 |
| A `brd` scenario with no place here is listed as not ported, with the reason | design l. 168-169 |
| Board failures through `refuse`, successes through `render` | 02.3.1 l. 119-121 |
| An exception from the store propagates uncaught (no envelope) | 02.3.1 l. 378 |
| Result variants one word, unions `<Verb>Result`, commands verb and thing | `docs/project/architecture.md` §8.8 |
| Do not push, do not run `uv tool install`, do not touch `~/.local` | card |

## Behaviour ported from `brd`

`brd:src/brd/cli/cards.py:177-188`, `brd:src/brd/core.py:160-171,339-372`, `brd:src/brd/db.py:659-679,709-713`,
`brd:src/brd/output.py:19-30,33-37`, `brd:src/brd/cli/_app.py:59-60,69-71,86-107`.

### The command

`unlit tree [CARD_ID] [--pretty | --human]`. Docstring (the help's first line): `Print the hierarchy and dependency
tree.` The argument is optional, shown in the usage line as `[card_id]` (as `brd`), help
`Root the tree at this card id (default: whole board).`
The flag has the two names `--pretty` and `--human`, help `Human-readable output.`, default off.

### Checks, in exactly this order

1. **The current project** of `Path.cwd().resolve()` (02.3.1's rule). None: `ProjectNotFoundError`,
   ``f"no registered project at or above {start}; run `unlit init` there"``.
2. Only when `CARD_ID` is given: **the card exists** in any project, else `CardNotFoundError`, exactly
   `f"no card with id {CARD_ID}"` (an issue's or a document's id, and a prefix of a card id, included).
3. Only when `CARD_ID` is given: **the card is this project's**, else `CardNotFoundError`, exactly
   `f"no card with id {CARD_ID} in this project; it belongs to project {owner.name} ({owner.id})"`.

Nothing is written by `tree`, ever.

### The nodes

- **Whole board** (no `CARD_ID`): one node per card of the current project whose `parent_id` is null, ascending by
  `created_at`. An empty project answers `[]`.
- **Rooted** (`CARD_ID`): exactly one node, for that card, whether or not it has a parent.
- **A node** for card `c` is a JSON object with exactly these keys, in this order:

  | key | value |
  |---|---|
  | `id` | `c.id` |
  | `title` | `c.title` |
  | `description` | `c.description` (string or `null`) |
  | `status` | `resolve_status(c, graph)`: the derived status (`blocked` for a held-back `todo`) |
  | `blocked_by` | the ids of `blockers`, in their order (ascending by id) |
  | `blockers` | the entries of 02.3.4's "Blocker entries", each `{"id", "kind", "project", "title", "status", "released"}`, `project` being `{"id", "name"}` or `null` |
  | `created_at` | `c.created_at` |
  | `updated_at` | `c.updated_at` |
  | `children` | one node per card whose `parent_id` is `c.id`, ascending by `created_at` |

  No `kind`, `parent_id`, `comments`, `refs`, `referenced_by` or `project` key (`brd:core.py:339-360`). Children are
  nodes (objects), not ids: the order and shape differ from the card detail of 02.3.1/02.3.4.
- A blocker of a node may be of another project, or not found; it is shown as everywhere else. A card of another
  project is never a node (the store's triggers keep a child in its parent's project:
  `unlit/platform/sql/tables/cards.py:12-21`).
- Cards whose `created_at` are equal keep the store's order for them; nothing in this card pins it (timestamps carry
  microseconds; ties come only from seeded data).

### JSON output

`{"ok": true, "data": [<node>, ...]}` on one line, exit 0, through `render(..., pretty=False)` (default
`json.dumps`, `ensure_ascii` on, as `brd`).

### Pretty output (`--pretty` or `--human`)

The tree text of `brd:output.py:19-30`, printed as one `typer.echo` of the whole text (so it ends in one newline):

```
draw(nodes, prefix=""):
    for each node at index i, last = (i == len(nodes) - 1):
        line   prefix + ("└── " if last else "├── ") + f"{title} [{status}] ({id})"
        then   draw(node.children, prefix + ("    " if last else "│   "))   if it has children
    lines joined by "\n"
```

- Roots carry connectors too: one root is `└── Root [todo] (<id>)`.
- Example: two roots `A` (with children `A1`, `A2`, and `A2` with child `A2x`) and `B`:

  ```
  ├── A [todo] (<a>)
  │   ├── A1 [todo] (<a1>)
  │   └── A2 [blocked] (<a2>)
  │       └── A2x [blocked] (<a2x>)
  └── B [done] (<b>)
  ```
- No `blocked by:` line, no blockers, descriptions or timestamps in the text (`brd:test_cli.py:1163-1164`).
- An empty answer prints one empty line (`brd` prints `""`), exit 0.
- Refusals in pretty mode print exactly `Error (<type>): <message>` (one line), exit 1, for all three checks.
- `--pretty` changes nothing but the rendering: same checks, same nodes.

### Error paths

| Condition | JSON | Pretty |
|---|---|---|
| outside every registered root | `ProjectNotFoundError`, at-or-above message, exit 1 | `Error (ProjectNotFoundError): …`, exit 1 |
| `tree X`: no card `X` (unknown, a prefix, an issue or document id) | `CardNotFoundError`, `no card with id X`, exit 1 | `Error (CardNotFoundError): no card with id X`, exit 1 |
| `tree X`: a card of another project | `CardNotFoundError`, the foreign message, exit 1 | the same as `Error (…): …`, exit 1 |
| outside a project and an unknown `X` | the project error (checked first) | the same |
| a stored parent cycle (only seeded data; `update` refuses one) | see "Decisions": every card at most once, no hang | the same |
| an unknown option, or two positional arguments | Typer usage error, exit 2, not an envelope | the same |
| an exception from the store | propagates uncaught | the same |

## Required outcome

Run `uv run xarch where <path>` before creating each file. Names are the spec's; the planner may refine them within
`docs/project/architecture.md` §8.8.

### 1. Domain — `unlit/modules/board/domain/published.py`

`CardTree(card: Card, status: str, blockers: tuple[Blocker, ...], children: tuple[CardTree, ...])`, frozen, fields in
that order (`children`'s self-reference written as a quoted forward reference); docstring: one node of the board's tree: the card as stored, its derived status, its blockers ascending by
id, and the trees of its children oldest first. `CardDetail` unchanged. (`Node` is already `domain/graph.py`'s.)

### 2. Pure rule — `unlit/modules/board/application/logic/card_trees.py`

`card_trees(root_id: str | None, cards: Sequence[Card], graph: Mapping[str, Node]) -> tuple[CardTree, ...]`, `cards`
being one project's cards oldest first and `graph` the store's (02.3.4):

- `root_id is None`: one tree per card of `cards` whose `parent_id` is `None`, in the order of `cards`.
- otherwise: `(tree of root_id,)`; `()` when `root_id` is not among `cards`.
- a tree's children: the cards of `cards` whose `parent_id` is that card's id, in the order of `cards`.
- each tree's `status = resolve_status(id, graph)`, `blockers = blocker_entries(id, graph)` (reused, not rewritten).
- a card already placed in the answer is not placed again (its subtree is left out), so a stored parent cycle ends.
- a chain 200 cards deep answers without `RecursionError` (the rule may be recursive or not; the test pins the depth).

### 3. Contract — `unlit/modules/board/contract/`

- `commands.py`: `ShowTree(cwd: Path, card_id: str | None)`, frozen.
- `results.py`: `Grown(trees: tuple[CardTree, ...])`; `ShowTreeResult = Grown | Outside | Missing | Foreign`.
- `__init__.py`: `CardTree`, `ShowTree`, `Grown`, `ShowTreeResult` in `__all__`.

### 4. Service — `unlit/modules/board/application/services/card_service.py`

`tree(cwd: Path, card_id: str | None) -> tuple[CardTree, ...]`: `project = self._project(cwd)`; if `card_id is not
None`, `self._check_in_project(project, card_id)`; then `card_trees(card_id, self._repo.in_project(project.id, None,
None), self._repo.graph())`. One `in_project` and one `graph` read per call; never `children` per node.

### 5. Controller — `unlit/modules/board/application/controller.py`

`tree(cmd: ShowTree) -> ShowTreeResult`: `NoCurrentProject` → `Outside(e.start)`; `CardNotFound` → `Missing(e.card_id)`;
`CardInOtherProject` → `Foreign(e.card_id, e.owner)`; else `Grown(trees)`. Store exceptions are not caught.

### 6. Port, adapter, fake

No change: `CardRepo.get/owner/in_project/graph` (`unlit/modules/board/application/ports/card_repo.py`), `DbCardRepo`
and `FakeCardRepo` already provide them. No change to `bootstrap/`, `cli/dependencies.py`, `cli/terminal.py`, the schema
or migrations.

### 7. CLI — `unlit/cli/commands/board.py`

- Constants: `_TreeRoot = typer.Argument(None, help="Root the tree at this card id (default: whole board).")`, with no
  `metavar` (unlike the required ids of the sibling commands: an explicit `"CARD_ID"` is printed verbatim, without the
  brackets that mark it optional; without it the usage line reads `[card_id]`, as `brd`'s); `_Pretty = typer.Option(False, "--pretty", "--human", help="Human-readable output.")`.
- `tree(ctx, card_id: str | None = _TreeRoot, pretty: bool = _Pretty)`, docstring `Print the hierarchy and dependency
  tree.`; sends `ShowTree(Path.cwd().resolve(), card_id)`.
  - `Grown(trees)`: without `pretty`, `render([_tree(t) for t in trees], pretty=False)`; with `pretty`,
    `render(_drawn(trees), pretty=True)` — `render` echoes `str(data)`, which for the drawn string is the text itself,
    and `""` for an empty tree (one empty line). No change to `terminal.py`.
  - `Outside`, `Missing`, `Foreign`: the existing `_outside`, `_missing`, `_foreign`, which gain a keyword parameter
    `pretty: bool = False` passed to `refuse`; every other caller is unchanged.
- `_tree(tree: CardTree) -> dict[str, object]`: the node keys of "The nodes", in order; `blockers` through the existing
  `_blocker`; `children` recursive.
- `_drawn(trees: Sequence[CardTree], prefix: str = "") -> str`: the drawing above.
- `register` adds `tree` after `unblock` (`brd`'s order); its docstring names all eight commands.

## Tests

Tables use `pytest.mark.parametrize(..., [pytest.param(..., id="...")])`; `brd` origins go in ids, never in `#`
comments; no branches in a test body. Builders: `tests/modules/board/builders.py` (`a_card`, `a_node`, `HOME`, `AWAY`,
`GHOST`, `GONE`, the `*_ID` constants); add ids there if more are needed (uuid4-shaped).

**unit — `tests/modules/board/domain/test_published.py`** (one case added). Reason: the published value's field order
is pinned like the others. `[f.name for f in fields(CardTree)] == ["card", "status", "blockers", "children"]`.

**unit — `tests/modules/board/application/logic/test_card_trees.py`.** Reason: a pure rule, one table (design l. 161);
`then` is the full `tuple[CardTree, ...]`. Cards built with `a_card` and distinct `created_at`, given oldest first;
`graph` built from the same cards (`a_node`) plus any blockers.

| id (with `brd` origin) | cards / graph | `root_id` | then |
|---|---|---|---|
| an empty project (`test_output.py:73`) | none | `None` | `()` |
| every root, oldest first, with its children (`test_core.py:507`) | R1, R2, R3, N<R3 | `None` | `(R1[], R2[], R3[N[]])` |
| a child is not a root | P, C<P | `None` | `(P[C[]],)` |
| children oldest first, at every depth | P, C2<P (older), C1<P, G<C1 | `None` | `(P[C2[], C1[G[]]],)` |
| a rooted tree (`test_core.py:480`) | P, B, C<P ⟂B | `P` | `(P[C[]],)`, C `blocked`, one entry B `todo False` |
| rooted at a child | P, C<P, G<C | `C` | `(C[G[]],)` |
| a root that is not among the cards | P | `UNKNOWN` | `()` |
| nodes carry their blockers, a not-found one included, ascending (`test_core.py:968`) | P, B (id `C2_ID`), C<P ⟂GHOST ⟂B (graph `blocked_by` `(GHOST, C2_ID)`) | `P` | P `()`; C entries `GONE`, then B `todo` |
| a foreign blocker on a node (`test_cli.py:1077`) | C ⟂F1 (F1 an `AWAY` node only) | `None` | C `blocked`, entry with project `AWAY` |
| a done card keeps its status | C:done | `None` | status `done` |
| a child of a blocked parent reads blocked | P ⟂B, B, C<P (in that order) | `None` | `(P[C], B)` both P and C `blocked` |
| a stored parent cycle, rooted, ends (Decisions) | p<q, q<p | `p` | `(p[q[]],)` |
| a stored parent cycle is unreachable from the roots | R, p<q, q<p | `None` | `(R[],)` |

Beside the table: a chain of 200 cards (each the child of the one before) answers one tree 200 levels deep.

**integration — `tests/modules/board/application/test_show_tree.py`.** Reason: `ShowTreeResult`'s table through the
real controller and service with fakes (design l. 162-163). Module docstring states the use case. The expected
`Grown(...)` is written out in full.

| id | given | when `ShowTree(cwd, card_id)` | then |
|---|---|---|---|
| an empty board (`brd:test_output.py:73`) | — | `None` | `Grown(())` |
| the whole board, roots oldest first (`brd:test_core.py:507`, `test_cli.py:638`) | C1, C2, P1, K1<P1 | `None` | `Grown((C1, C2, P1[K1]))` |
| a rooted tree (`brd:test_cli.py:651`) | P1, K1<P1, C1 | `P1` | `Grown((P1[K1],))` |
| rooted at a child card (`brd:test_cli.py:847`) | P1, K1<P1 | `K1` | `Grown((K1,))` |
| description and timestamps kept (`brd:test_core.py:499`) | C1 with description, `OLD`/`LATER` | `C1` | the node's card carries them |
| blockers on nodes, not-found included (`brd:test_core.py:968`) | P1, C2, K1<P1, edges `K1⟂C2`, `K1⟂GHOST` | `P1` | K1 `blocked`, entries `GONE`, then C2 (ascending: `GHOST` < `C2_ID`) |
| another project's cards are left out (`brd:test_project_scope.py:448`, `test_cli.py:1183`) | C1 of `HOME`, F1 of `AWAY` | `None` | `Grown((C1,))` |
| a foreign blocker shows its project (`brd:test_cli.py:1077`) | C1, F1 of `AWAY`, an issue `I1_OPEN`, edges `C1⟂F1`, `C1⟂I1` | `None` | C1 `blocked`, entries I1 then F1 (ascending), both naming `AWAY` |
| outside every project, before any other check (`brd:test_cli.py:395`) | `current=None` | `UNKNOWN` | `Outside` |
| an unknown card (`brd:test_core.py:521`, `test_cli.py:676`) | C1 | `UNKNOWN` | `Missing(UNKNOWN)` |
| a card id matched exactly | C1 | `C1[:8]` | `Missing(C1[:8])` |
| an issue id is no card | `I1_OPEN` | `I1_ID` | `Missing(I1_ID)` |
| a card of another project names its owner (`brd:test_project_scope.py:266`, `test_cli.py:1196`) | F1 of `AWAY` | `F1` | `Foreign(F1, AWAY)` |

**rendering — `tests/cli/commands/test_board.py`** (extended). Reason: what each `Result` shows,
`Mock(spec=BoardController)`; output only, never an exit code (02.3.1 l. 321-325).
- JSON: `Grown` of one root with one child, the child blocked by a card entry and `GONE`: one line, nodes with exactly
  the keys `["id", "title", "description", "status", "blocked_by", "blockers", "created_at", "updated_at", "children"]`
  in that order at both depths, `status` the tree's (not the card's stored one), `blocked_by` the entries' ids,
  `blockers` the six-key entries, the not-found one with `null`s; `Grown(())` → `{"ok": true, "data": []}`.
- Pretty, for `--pretty` and `--human` alike (parametrized): exactly `"└── Parent [todo] (p1)\n    └── Child [blocked]
  (c1)\n"` (`brd:test_output.py:76-97`); the two-root example of "Pretty output" exactly, line by line (both `├── `
  and `│   ` drawn); `Grown(())` → exactly `"\n"`; the output never contains `blocked by`. Do not use `_plain` here
  (it rewrites `│`).
- Refusals, JSON and pretty (table): `Outside` → `ProjectNotFoundError` / `Error (ProjectNotFoundError): no registered
  project at or above /r/x; run `unlit init` there`; `Missing("x")` → `no card with id x`; `Foreign("f1", AWAY)` →
  the foreign message; pretty rows exactly `Error (<type>): <message>\n`.
- The sent command: `tree` → `ShowTree(Path.cwd().resolve(), None)`; `tree X` → `ShowTree(…, "X")`; `tree --pretty X`
  and `tree X --human` send the same `ShowTree(…, "X")`.
- Two positional arguments (`tree X Y`) do not call the controller.
- `tree --help` shows `Print the hierarchy and dependency tree.`, `[card_id]`, `Root the tree at this card id (default:
  whole board).`, `--pretty`, `--human`, `Human-readable output.` (`_plain` is fine for help).
- Existing rendering tests of other commands: unchanged and still passing (the refusal helpers' default keeps them
  JSON).

**acceptance — `tests/acceptance/test_cards.py`** (extended). Reason: the command end to end through the real wiring
on a temporary store (design l. 89, 165-167); each test asserts the exit code and the output. `_data`/`_error` serve
JSON; pretty output is asserted on `result.stdout` directly (exit 0 or 1, empty stderr).
- `tree` on a new project: `[]`; `tree --pretty`: stdout exactly `"\n"`.
- `add "Root card"`; `tree` → one node, keys in the node order, `children == []`, `status == "todo"`, uuid4 id
  (`brd:test_cli.py:638`).
- `add Parent`, `add Child --parent <Parent>`: `tree <Parent>` → one node `Parent` with one child `Child`
  (`:651`); `tree <Child>` → one node `Child`.
- three roots added in order and a nested card: `tree` lists the roots in creation order, the nested one under its
  parent (`brd:test_core.py:507`).
- `--pretty` and `--human` (parametrized), Parent and Child: stdout exactly
  `f"└── Parent [todo] ({p})\n    └── Child [todo] ({c})\n"`, and not JSON (`:663`).
- `tree nope` → `CardNotFoundError`, `no card with id nope` (`:676`); `tree nope --pretty` → stdout exactly
  `"Error (CardNotFoundError): no card with id nope\n"`, exit 1.
- blockers: `add B`, `add A --blocked-by B` under a parent: the node of `A` reads `blocked`, `blocked_by == [B]`, the
  full entry. A `blocked_by` row from `A` to an id never stored (the file's `NEVER`), seeded by plain SQL
  (`_block_by_sql`): the node's `blocked_by == sorted([B, NEVER])` (`B` is a random uuid4, so neither position is fixed),
  `blockers` follows that order and holds `NOT_FOUND`, the node reads `blocked`, and `tree --pretty` has no `blocked by`
  (`brd:test_cli.py:1150-1166`).
- `update <blocker> --status done`: `tree <story>`'s child is the subtask and reads `todo` (`brd:test_cli.py:840-848`).
- two projects `home` and `away` (as 02.3.4's acceptance tests set them up), a card of each: from `home`, and from a
  folder `home/sub/deeper`, `tree` and `tree --pretty` contain `home`'s card and neither `away`'s id nor its title
  (`brd:test_cli_leak_guard.py:141-142`); `tree <away card>` → the foreign message in JSON, and as
  `Error (CardNotFoundError): …` with `--pretty`, and the output holds neither its title (`:180`).
- a foreign blocker: `block mine --by <away card>`: `tree`'s node of `mine` carries the entry naming `away`
  (`brd:test_cli.py:1077-1096`).
- from a folder outside every project, `tree` → `ProjectNotFoundError` (`brd:test_cli.py:395-413`); `tree --pretty`
  → `Error (ProjectNotFoundError): no registered project at or above <folder>; run `unlit init` there`.
- `tree a b` exits 2.

### Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all clean with this change alone.

## Decisions recorded

- **Children come from the project's own cards**, one `in_project` read, not a per-node `children` query as `brd`
  (`brd:db.py:709-713`). Equal output: the store's triggers keep a child in its parent's project
  (`unlit/platform/sql/tables/cards.py:12-21`), and both orders are `created_at` ascending.
- **A stored parent cycle ends.** `brd` recurses forever on `tree <id of a card in a parent cycle>` (`RecursionError`,
  a traceback, exit 1). Here each card is placed once; the cycle's card met again is left out. Only seeded data can
  hold such a cycle (`update` refuses one). The whole-board tree is the same as `brd`'s (the cycle is unreachable from
  the roots). Flagged.
- **Pretty text goes through `typer.echo`**, as every other `unlit` output; `brd` uses `print`. They differ only for a
  title holding ANSI escape codes when standard output is not a terminal (click strips them). Accepted, not tested.
- **`--pretty` lands on `tree` only**; the other card commands get it in 02.3.7. The refusal helpers gain the
  parameter now, with a default that keeps every other caller as it is.

## Not ported, with the reason

- `brd:test_core.py:577-645,853,988`, `brd:test_snapshot.py` (`build_tree(with_blockers=False)`, export's nodes):
  story 6.
- `next` halves of the scenarios used (`brd:test_cli.py:840-846,1165`, `test_project_scope.py:440-446`): card 02.3.6.
- `--pretty` of `list`, `show` (`brd:test_cli.py:1163-1164`'s `list` and `show` halves): card 02.3.7.
- The leak-guard rows of other commands and the issue/doc/tag parts of its seed (`brd:test_cli_leak_guard.py`): their
  stories; only the `tree` and `tree-root` rows are carried here.
- `ref` assertions in `brd:test_cli.py:1150-1170`: story 5.

## Out of scope

- `next` (02.3.6); `--pretty`/`--human` on `add`, `show`, `list`, `update`, `delete`, `block`, `unblock` (02.3.7);
  any other pretty renderer; issue, comment, document, tag, reference commands (stories 4-5); export/import and the
  export node shape (story 6); the README's board section (story 7).
- Any change to the port, adapter, fake, `terminal.py`, `bootstrap/`, migrations, the schema, the profile,
  `tests/architecture/test_rules.py`, CI; `uv tool install`, `~/.local`, the `brd` repository.

## Review focus (inputs no row above pins, most likely first)

1. `tree --pretty` with three or more siblings at a nested level: only the last gets `└── `, the others `├── `, and
   their descendants' prefix carries `│   ` under every non-last ancestor.
2. `--pretty` given before the argument (`tree --pretty X`) and `--human` after it: same command sent.
3. A title or description with non-ASCII text (`é`, `→`): JSON escapes it as `brd` does (`ensure_ascii`), pretty
   prints it as is.
4. A deep chain (200 levels): JSON and pretty both answer, no `RecursionError` in the rule, the JSON builder or the
   drawing.
5. A rooted tree of a card whose blocker is a forgotten project's card: the node reads `blocked` with the not-found
   entry; pretty shows only `[blocked]`.

## Flagged for the maintainer

- A stored parent cycle no longer crashes `tree <id>` (Decisions).

## For the planner

One task, green alone (the gates cannot pass with a layer on its own, design l. 67-71): `CardTree`, `card_trees` with
its unit table, the contract, service, controller, the CLI (`tree`, `_tree`, `_drawn`, the refusal helpers' `pretty`,
`register`), and the published, use-case, rendering and acceptance tests. If the planner splits it, each task must
stay green: e.g. task 1 the JSON `tree` end to end; task 2 `--pretty`/`--human` with its rendering and acceptance
tests. Lines up to 140; no `#` comments; `xarch where` before each new file.

---

# 02.3.5 board: `tree` — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `unlit tree [CARD_ID] [--pretty | --human]` answers the current project's cards as nested nodes (JSON) or as `brd`'s tree text.

**Architecture:** A pure rule `card_trees` (application/logic) builds `CardTree` values (domain/published) from one `in_project` read and one `graph` read; `CardService.tree` runs the checks, `BoardController.tree` maps the errors to `ShowTreeResult`, and `unlit/cli/commands/board.py` renders a `Grown` as JSON nodes (`_tree`) or drawn text (`_drawn`). No port, adapter, fake, schema or `terminal.py` change.

**Tech Stack:** Python 3.13, Typer, pytest, ruff, xarch; run everything through `uv run`.

**Spec:** `docs/superpowers/specs/02-3-5-board-tree-45a1e213.md` (prepended above, verbatim).

## Global Constraints

- The three gates pass after each task alone: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Lines up to 140 characters; no `#` comments in `unlit/` or `tests/`; docstrings state a contract only.
- No new runtime dependency; no change to the port, adapter, fake, `terminal.py`, `bootstrap/`, migrations, the schema, the profile, `tests/architecture/test_rules.py`, CI.
- Run `uv run xarch where <path>` before creating each new file.
- Tables use `pytest.mark.parametrize("a, b", [pytest.param(..., id="...")])`; `brd` origins go in ids, never in `#` comments; no branches in a test body.
- One JSON line on standard output, errors included; exit 0 or 1; `--pretty` and `--human` both give `brd`'s text rendering, glyphs included (`└── `, `├── `, `│   `, `    `).
- Board failures through `refuse`, successes through `render`; an exception from the store propagates uncaught.
- Ids are full uuid4 strings matched exactly; no prefix matching.
- Do not push, do not run `uv tool install`, do not touch `~/.local`.

## Review Focus

1. `tree --pretty` with three or more siblings at a nested level: only the last gets `└── `, the others `├── `, and descendants carry `│   ` under every non-last ancestor — pinned by the `three siblings at a nested level` row of `test_tree_pretty` (Task 2).
2. `--pretty` given before the argument and `--human` after it send the same `ShowTree(cwd, "X")` — pinned by `test_pretty_tree_sends_the_same_command` (Task 2).
3. A non-ASCII title (`café → ✓`): JSON escapes it (`ensure_ascii`), pretty prints it as is — pinned by `test_a_non_ascii_title_is_escaped_in_json_and_drawn_as_it_is` (Task 2).
4. A 200-level chain: no `RecursionError` in the rule, the JSON builder or the drawing — pinned by `test_a_chain_200_cards_deep_answers_one_tree_that_deep` (Task 1), `test_a_tree_200_levels_deep_is_shown_in_full` (Task 1), `test_a_pretty_tree_200_levels_deep_is_drawn_in_full` (Task 2).
5. A rooted tree of a card whose blocker belongs to a forgotten project: the node reads `blocked` with the not-found entry, pretty shows only `[blocked]` — pinned by `test_tree_of_a_card_blocked_by_a_forgotten_projects_card_reads_blocked` (Task 2).

## File map

| File | Task | What changes |
|---|---|---|
| `unlit/modules/board/domain/published.py` | 1 | add `CardTree` |
| `unlit/modules/board/application/logic/card_trees.py` | 1 | new: the pure rule `card_trees` |
| `unlit/modules/board/contract/commands.py` | 1 | add `ShowTree` |
| `unlit/modules/board/contract/results.py` | 1 | add `Grown`, `ShowTreeResult` |
| `unlit/modules/board/contract/__init__.py` | 1 | export `CardTree`, `ShowTree`, `Grown`, `ShowTreeResult` |
| `unlit/modules/board/application/services/card_service.py` | 1 | add `CardService.tree` |
| `unlit/modules/board/application/controller.py` | 1 | add `BoardController.tree` |
| `unlit/cli/commands/board.py` | 1, 2 | Task 1: `tree` (JSON), `_tree`, `register`; Task 2: `--pretty`/`--human`, `_drawn`, refusal helpers' `pretty` |
| `tests/modules/board/domain/test_published.py` | 1 | one case |
| `tests/modules/board/application/logic/test_card_trees.py` | 1 | new unit table |
| `tests/modules/board/application/test_show_tree.py` | 1 | new use-case table |
| `tests/cli/commands/test_board.py` | 1, 2 | rendering tests |
| `tests/acceptance/test_cards.py` | 1, 2 | acceptance tests |

---

## Task 1: `unlit tree` in JSON, end to end

**Files:**
- Modify: `unlit/modules/board/domain/published.py` (append after `CardDetail`)
- Create: `unlit/modules/board/application/logic/card_trees.py`
- Modify: `unlit/modules/board/contract/commands.py` (append), `unlit/modules/board/contract/results.py`, `unlit/modules/board/contract/__init__.py`
- Modify: `unlit/modules/board/application/services/card_service.py` (imports; new method before `_project`)
- Modify: `unlit/modules/board/application/controller.py` (imports; append method)
- Modify: `unlit/cli/commands/board.py` (imports, constant, `tree`, `_tree`, `register`)
- Test: `tests/modules/board/domain/test_published.py`, `tests/modules/board/application/logic/test_card_trees.py` (new), `tests/modules/board/application/test_show_tree.py` (new), `tests/cli/commands/test_board.py`, `tests/acceptance/test_cards.py`

**Interfaces:**
- Consumes (existing): `resolve_status(card_id: str, graph: Mapping[str, Node]) -> str` (`unlit/modules/board/application/logic/derived_status.py`); `blocker_entries(card_id: str, graph: Mapping[str, Node]) -> tuple[Blocker, ...]` (`.../logic/blocker_entries.py`); `CardRepo.in_project(project_id, status, parent_id) -> tuple[Card, ...]` (oldest first), `CardRepo.graph() -> Mapping[str, Node]`; `CardService._project(cwd) -> Owner`, `CardService._check_in_project(project, card_id) -> None`; `_outside`, `_missing`, `_foreign`, `_blocker` in `board.py`; `render(data, *, pretty)` in `unlit/cli/terminal.py`.
- Produces:
  - `CardTree(card: Card, status: str, blockers: tuple[Blocker, ...], children: tuple[CardTree, ...])`, frozen, in `unlit.modules.board.domain.published`, re-exported from `unlit.modules.board.contract`.
  - `card_trees(root_id: str | None, cards: Sequence[Card], graph: Mapping[str, Node]) -> tuple[CardTree, ...]` in `unlit.modules.board.application.logic.card_trees`.
  - `ShowTree(cwd: Path, card_id: str | None)`; `Grown(trees: tuple[CardTree, ...])`; `ShowTreeResult = Grown | Outside | Missing | Foreign` — all in `unlit.modules.board.contract`.
  - `CardService.tree(cwd: Path, card_id: str | None) -> tuple[CardTree, ...]`; `BoardController.tree(cmd: ShowTree) -> ShowTreeResult`.
  - In `board.py`: `tree(ctx, card_id: str | None = _TreeRoot) -> None`; `_tree(tree: CardTree) -> dict[str, object]`. Task 2 adds the `pretty` parameter.
  - Test helpers Task 2 reuses in `tests/cli/commands/test_board.py`: `DEPTH = 200`, `_chain(depth: int) -> CardTree` (ids `n0`…`n{depth-1}`, titles `t`), `_sent_tree(cmd: ShowTree) -> Grown`.

- [ ] **Step 1: Check where the new files go**

Run:
```bash
uv run xarch where unlit/modules/board/application/logic/card_trees.py
uv run xarch where tests/modules/board/application/logic/test_card_trees.py
uv run xarch where tests/modules/board/application/test_show_tree.py
```
Expected: the first says `application/logic/ in module 'board'` (pure functions, tested by `tests/modules/board/application/logic/test_card_trees.py`); the second `test, unit tier`; the third `test, integration tier` mirroring `application/controller.py`.

- [ ] **Step 2: Write the failing unit tests for `CardTree` and `card_trees`**

In `tests/modules/board/domain/test_published.py`, change the import line

```python
from unlit.modules.board.domain.published import Blocker, Card, CardDetail, Owner
```
to
```python
from unlit.modules.board.domain.published import Blocker, Card, CardDetail, CardTree, Owner
```
and append at the end of the file:

```python


def test_a_card_tree_is_the_card_its_derived_status_its_blockers_and_its_child_trees():
    assert [field.name for field in fields(CardTree)] == ["card", "status", "blockers", "children"]
```

Create `tests/modules/board/application/logic/test_card_trees.py`:

```python
from functools import reduce

import pytest

from tests.modules.board.builders import AWAY, C2_ID, F1_ID, GHOST, GONE, HOME, UNKNOWN, a_card, a_node
from unlit.modules.board.application.logic.card_trees import card_trees
from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Blocker, Card, CardTree

DEPTH = 200


def _at(second: int) -> str:
    return f"2026-01-01T00:00:{second:02d}+00:00"


def _graph(cards: tuple[Card, ...], edges: tuple[tuple[str, str], ...] = (),
           others: tuple[tuple[str, Node], ...] = ()) -> dict[str, Node]:
    nodes = {card.id: a_node(card.status, card.parent_id, tuple(sorted(by for blocked, by in edges if blocked == card.id)),
                             title=card.title)
             for card in cards}
    return {**dict(others), **nodes}


def _t(card: Card, *children: CardTree, status: str = "todo", blockers: tuple[Blocker, ...] = ()) -> CardTree:
    return CardTree(card=card, status=status, blockers=blockers, children=children)


R1 = a_card(id="r1", title="R1", created_at=_at(1))
R2 = a_card(id="r2", title="R2", created_at=_at(2))
R3 = a_card(id="r3", title="R3", created_at=_at(3))
N = a_card(id="n", title="N", parent_id="r3", created_at=_at(4))
P = a_card(id="p", title="P", created_at=_at(1))
C = a_card(id="c", title="C", parent_id="p", created_at=_at(3))
K2 = a_card(id="k2", title="K2", parent_id="p", created_at=_at(2))
K1 = a_card(id="k1", title="K1", parent_id="p", created_at=_at(3))
G = a_card(id="g", title="G", parent_id="k1", created_at=_at(4))
GC = a_card(id="gc", title="GC", parent_id="c", created_at=_at(4))
B = a_card(id="b", title="B", created_at=_at(2))
B2 = a_card(id=C2_ID, title="B", created_at=_at(2))
CB = a_card(id="cb", title="CB", parent_id="p", created_at=_at(5))
M = a_card(id="m", title="M")
DONE = a_card(id="d", title="D", status="done")
LOOP_P = a_card(id="lp", title="LP", parent_id="lq", created_at=_at(1))
LOOP_Q = a_card(id="lq", title="LQ", parent_id="lp", created_at=_at(2))
FAR = a_node(owner=AWAY, title="Far")
BY_B = Blocker("b", "card", HOME, "B", "todo", False)
BY_B2 = Blocker(C2_ID, "card", HOME, "B", "todo", False)
BY_FAR = Blocker(F1_ID, "card", AWAY, "Far", "todo", False)
CHAIN = (a_card(id="n0", created_at="0"), *(a_card(id=f"n{i}", parent_id=f"n{i - 1}", created_at=str(i)) for i in range(1, DEPTH)))
CHAIN_TREE = reduce(lambda tree, card: _t(card, tree), reversed(CHAIN[:-1]), _t(CHAIN[-1]))


@pytest.mark.parametrize("root_id, cards, graph, then", [
    pytest.param(None, (), {}, (), id="an empty project (brd test_output.py:73)"),
    pytest.param(None, (R1, R2, R3, N), _graph((R1, R2, R3, N)), (_t(R1), _t(R2), _t(R3, _t(N))),
                 id="every root, oldest first, with its children (brd test_core.py:507)"),
    pytest.param(None, (P, C), _graph((P, C)), (_t(P, _t(C)),), id="a child is not a root"),
    pytest.param(None, (P, K2, K1, G), _graph((P, K2, K1, G)), (_t(P, _t(K2), _t(K1, _t(G))),),
                 id="children oldest first, at every depth"),
    pytest.param("p", (P, B, C), _graph((P, B, C), ((C.id, B.id),)), (_t(P, _t(C, status="blocked", blockers=(BY_B,))),),
                 id="a rooted tree (brd test_core.py:480)"),
    pytest.param("c", (P, C, GC), _graph((P, C, GC)), (_t(C, _t(GC)),), id="rooted at a child"),
    pytest.param(UNKNOWN, (P,), _graph((P,)), (), id="a root that is not among the cards"),
    pytest.param("p", (P, B2, C), _graph((P, B2, C), ((C.id, GHOST), (C.id, C2_ID))),
                 (_t(P, _t(C, status="blocked", blockers=(GONE, BY_B2))),),
                 id="nodes carry their blockers, a not-found one included, ascending (brd test_core.py:968)"),
    pytest.param(None, (M,), _graph((M,), ((M.id, F1_ID),), ((F1_ID, FAR),)), (_t(M, status="blocked", blockers=(BY_FAR,)),),
                 id="a foreign blocker on a node (brd test_cli.py:1077)"),
    pytest.param(None, (DONE,), _graph((DONE,)), (_t(DONE, status="done"),), id="a done card keeps its status"),
    pytest.param(None, (P, B, CB), _graph((P, B, CB), ((P.id, B.id),)),
                 (_t(P, _t(CB, status="blocked"), status="blocked", blockers=(BY_B,)), _t(B)),
                 id="a child of a blocked parent reads blocked"),
    pytest.param("lp", (LOOP_P, LOOP_Q), _graph((LOOP_P, LOOP_Q)), (_t(LOOP_P, _t(LOOP_Q)),),
                 id="a stored parent cycle, rooted, ends"),
    pytest.param(None, (R1, LOOP_P, LOOP_Q), _graph((R1, LOOP_P, LOOP_Q)), (_t(R1),),
                 id="a stored parent cycle is unreachable from the roots"),
])
def test_card_trees(root_id, cards, graph, then):
    assert card_trees(root_id, cards, graph) == then


def test_a_chain_200_cards_deep_answers_one_tree_that_deep():
    assert card_trees(None, CHAIN, _graph(CHAIN)) == (CHAIN_TREE,)
```

Notes for the reader: every row gives `cards` oldest first, as `in_project` does; `_graph` turns the cards into card nodes (their blocked-by ids sorted, as the store answers) and adds `others` (here `F1_ID`, a card node of `AWAY` that is not among `cards`). `GHOST` (`6a6a…`) sorts before `C2_ID` (`c2c2…`), so the not-found entry comes first.

- [ ] **Step 3: Run them to verify they fail**

Run: `uv run pytest -q tests/modules/board/domain/test_published.py tests/modules/board/application/logic/test_card_trees.py`
Expected: FAIL — collection errors `ImportError: cannot import name 'CardTree' from 'unlit.modules.board.domain.published'` and `ModuleNotFoundError: No module named 'unlit.modules.board.application.logic.card_trees'`.

- [ ] **Step 4: Add `CardTree` and `card_trees`**

Append to `unlit/modules/board/domain/published.py` (after `CardDetail`):

```python


@dataclass(frozen=True)
class CardTree:
    """One node of the board's tree: the card as stored, its derived status, its blockers ascending by id, and the trees
    of its children oldest first."""

    card: Card
    status: str
    blockers: tuple[Blocker, ...]
    children: tuple["CardTree", ...]
```

Create `unlit/modules/board/application/logic/card_trees.py`:

```python
from collections.abc import Mapping, Sequence

from unlit.modules.board.application.logic.blocker_entries import blocker_entries
from unlit.modules.board.application.logic.derived_status import resolve_status
from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Card, CardTree


def card_trees(root_id: str | None, cards: Sequence[Card], graph: Mapping[str, Node]) -> tuple[CardTree, ...]:
    """The board's trees, `cards` being one project's cards oldest first and `graph` the store's, which holds each of
    them: with no `root_id`, one tree per card of `cards` with no parent, in the order of `cards`; otherwise the one
    tree of the card `root_id`, or none when it is not among `cards`. A tree's children are the trees of the cards whose
    parent it is, in the order of `cards`; each tree carries its card's derived status and blocker entries. A card is
    placed once: met again, as in a stored loop of parents, it is left out with its subtree."""
    children: dict[str | None, list[Card]] = {}
    for card in cards:
        children.setdefault(card.parent_id, []).append(card)
    tops = children.get(None, []) if root_id is None else [card for card in cards if card.id == root_id]
    return _grow(tops, children, graph, set())


def _grow(cards: Sequence[Card], children: Mapping[str | None, list[Card]], graph: Mapping[str, Node],
          placed: set[str]) -> tuple[CardTree, ...]:
    trees: list[CardTree] = []
    for card in cards:
        if card.id in placed:
            continue
        placed.add(card.id)
        grown = _grow(children.get(card.id, []), children, graph, placed)
        trees.append(CardTree(card=card, status=resolve_status(card.id, graph), blockers=blocker_entries(card.id, graph),
                              children=grown))
    return tuple(trees)
```

(`placed` gets the card's id before its children are grown, so a parent loop stops at the card met again. Recursion depth is one frame per level: 200 levels are well inside Python's limit.)

- [ ] **Step 5: Run them to verify they pass**

Run: `uv run pytest -q tests/modules/board/domain/test_published.py tests/modules/board/application/logic/test_card_trees.py`
Expected: PASS (19 passed).

- [ ] **Step 6: Write the failing use-case table**

Create `tests/modules/board/application/test_show_tree.py`:

```python
"""Use case: show the current project's cards as trees, from its parentless cards or from one of its cards."""
from dataclasses import replace
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import (
    AWAY,
    C1_ID,
    C2_ID,
    F1_ID,
    GHOST,
    GONE,
    HOME,
    I1_ID,
    I1_OPEN,
    K1_ID,
    LATER,
    OLD,
    P1_ID,
    UNKNOWN,
    a_card,
)
from unlit.modules.board.contract import Blocker, Card, CardTree, Foreign, Grown, Missing, Outside, ShowTree

HERE = Path("/r/home")
C1 = a_card(id=C1_ID, title="First", created_at=OLD)
C2 = a_card(id=C2_ID, title="Second", created_at=LATER)
P1 = a_card(id=P1_ID, title="Parent", created_at="2026-03-01T00:00:00+00:00")
K1 = a_card(id=K1_ID, title="Child", parent_id=P1_ID, created_at="2026-04-01T00:00:00+00:00")
F1 = a_card(id=F1_ID, title="Far")
C1_FULL = replace(a_card(id=C1_ID, title="First", description="the details", created_at=OLD), updated_at=LATER)
BY_C2 = Blocker(C2_ID, "card", HOME, "Second", "todo", False)
BY_F1 = Blocker(F1_ID, "card", AWAY, "Far", "todo", False)
BY_I1 = Blocker(I1_ID, "issue", AWAY, "An issue", "open", False)


def _home(*cards: Card) -> tuple[tuple[str, Card], ...]:
    return tuple((HOME.id, card) for card in cards)


def _n(card: Card, *children: CardTree, status: str | None = None, blockers: tuple[Blocker, ...] = ()) -> CardTree:
    return CardTree(card=card, status=card.status if status is None else status, blockers=blockers, children=children)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, ShowTree(HERE, None), Grown(()), id="an empty board (brd test_output.py:73)"),
    pytest.param({"cards": _home(K1, P1, C2, C1)}, ShowTree(HERE, None), Grown((_n(C1), _n(C2), _n(P1, _n(K1)))),
                 id="the whole board, roots oldest first (brd test_core.py:507, test_cli.py:638)"),
    pytest.param({"cards": _home(P1, K1, C1)}, ShowTree(HERE, P1_ID), Grown((_n(P1, _n(K1)),)),
                 id="a rooted tree (brd test_cli.py:651)"),
    pytest.param({"cards": _home(P1, K1)}, ShowTree(HERE, K1_ID), Grown((_n(K1),)), id="rooted at a child card (brd test_cli.py:847)"),
    pytest.param({"cards": _home(C1_FULL)}, ShowTree(HERE, C1_ID), Grown((_n(C1_FULL),)),
                 id="description and timestamps kept (brd test_core.py:499)"),
    pytest.param({"cards": _home(P1, C2, K1), "edges": ((K1_ID, C2_ID), (K1_ID, GHOST))}, ShowTree(HERE, P1_ID),
                 Grown((_n(P1, _n(K1, status="blocked", blockers=(GONE, BY_C2))),)),
                 id="blockers on nodes, not-found included, ascending (brd test_core.py:968)"),
    pytest.param({"cards": (*_home(C1), (AWAY.id, F1))}, ShowTree(HERE, None), Grown((_n(C1),)),
                 id="another project's cards are left out (brd test_project_scope.py:448, test_cli.py:1183)"),
    pytest.param({"cards": (*_home(C1), (AWAY.id, F1)), "others": (I1_OPEN,), "edges": ((C1_ID, F1_ID), (C1_ID, I1_ID))},
                 ShowTree(HERE, None), Grown((_n(C1, status="blocked", blockers=(BY_I1, BY_F1)),)),
                 id="a foreign blocker shows its project (brd test_cli.py:1077)"),
    pytest.param({"cards": _home(C1), "current": None}, ShowTree(Path("/elsewhere"), UNKNOWN), Outside("/elsewhere"),
                 id="outside every project, before any other check (brd test_cli.py:395)"),
    pytest.param({"cards": _home(C1)}, ShowTree(HERE, UNKNOWN), Missing(UNKNOWN),
                 id="an unknown card (brd test_core.py:521, test_cli.py:676)"),
    pytest.param({"cards": _home(C1)}, ShowTree(HERE, C1_ID[:8]), Missing(C1_ID[:8]), id="a card id matched exactly"),
    pytest.param({"others": (I1_OPEN,)}, ShowTree(HERE, I1_ID), Missing(I1_ID), id="an issue id is no card"),
    pytest.param({"cards": ((AWAY.id, F1),)}, ShowTree(HERE, F1_ID), Foreign(F1_ID, AWAY),
                 id="a card of another project names its owner (brd test_project_scope.py:266, test_cli.py:1196)"),
])
def test_show_tree(given, when, then):
    assert controller(**given).tree(when) == then
```

- [ ] **Step 7: Run it to verify it fails**

Run: `uv run pytest -q tests/modules/board/application/test_show_tree.py`
Expected: FAIL — collection error `ImportError: cannot import name 'CardTree' from 'unlit.modules.board.contract'`.

- [ ] **Step 8: Add the contract, the service method and the controller method**

Append to `unlit/modules/board/contract/commands.py`:

```python


@dataclass(frozen=True)
class ShowTree:
    cwd: Path
    card_id: str | None
```

In `unlit/modules/board/contract/results.py`:
- change `from unlit.modules.board.domain.published import CardDetail, Owner` to
  `from unlit.modules.board.domain.published import CardDetail, CardTree, Owner`;
- insert just before `@dataclass(frozen=True)\nclass Outside:`:

```python
@dataclass(frozen=True)
class Grown:
    trees: tuple[CardTree, ...]


```
- append after the last line (`UnblockCardResult = Unblocked | Outside | Missing | Foreign`):

```python
ShowTreeResult = Grown | Outside | Missing | Foreign
```

Replace the whole of `unlit/modules/board/contract/__init__.py` with:

```python
from unlit.modules.board.contract.commands import AddCard, BlockCard, DeleteCard, ListCards, ShowCard, ShowTree, UnblockCard, UpdateCard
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
    Grown,
    Invalid,
    ListCardsResult,
    Listed,
    Looped,
    Missing,
    Outside,
    Parental,
    ShowCardResult,
    Shown,
    ShowTreeResult,
    UnblockCardResult,
    Unblocked,
    Unfit,
    Unknown,
    UpdateCardResult,
    Updated,
)
from unlit.modules.board.domain.published import Blocker, Card, CardDetail, CardTree, Owner

__all__ = [
    "AddCard",
    "ShowCard",
    "ListCards",
    "UpdateCard",
    "DeleteCard",
    "BlockCard",
    "UnblockCard",
    "ShowTree",
    "Added",
    "Shown",
    "Listed",
    "Updated",
    "Deleted",
    "Blocked",
    "Unblocked",
    "Grown",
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
    "ShowTreeResult",
    "Blocker",
    "Card",
    "CardDetail",
    "CardTree",
    "Owner",
]
```

In `unlit/modules/board/application/services/card_service.py`:
- after `from unlit.modules.board.application.logic.blocker_entries import blocker_entries` add the line
  `from unlit.modules.board.application.logic.card_trees import card_trees`;
- change `from unlit.modules.board.domain.published import Card, CardDetail, Owner` to
  `from unlit.modules.board.domain.published import Card, CardDetail, CardTree, Owner`;
- insert this method right before `    def _project(self, cwd: Path) -> Owner:` (after `unblock`):

```python
    def tree(self, cwd: Path, card_id: str | None) -> tuple[CardTree, ...]:
        project = self._project(cwd)
        if card_id is not None:
            self._check_in_project(project, card_id)
        return card_trees(card_id, self._repo.in_project(project.id, None, None), self._repo.graph())

```

In `unlit/modules/board/application/controller.py`:
- in the `from unlit.modules.board.contract import (...)` list, add `Grown,` after `Foreign,`, and `ShowTree,` and `ShowTreeResult,` after `Shown,` (the list stays alphabetical: `... Shown, ShowTree, ShowTreeResult, UnblockCard, ...`);
- append at the end of the class (after `unblock`):

```python

    def tree(self, cmd: ShowTree) -> ShowTreeResult:
        try:
            trees = self._service.tree(cmd.cwd, cmd.card_id)
        except NoCurrentProject as error:
            return Outside(error.start)
        except CardNotFound as error:
            return Missing(error.card_id)
        except CardInOtherProject as error:
            return Foreign(error.card_id, error.owner)
        return Grown(trees)
```

- [ ] **Step 9: Run it to verify it passes**

Run: `uv run pytest -q tests/modules/board`
Expected: PASS (all board tests, the 13 `test_show_tree` rows included).

- [ ] **Step 10: Write the failing rendering tests**

In `tests/cli/commands/test_board.py`, in the `from unlit.modules.board.contract import (...)` list add `CardTree,` after `CardDetail,`, `Grown,` after `Foreign,`, and `ShowTree,` after `Shown,`. Then append at the end of the file:

```python


NODE_KEYS = ["id", "title", "description", "status", "blocked_by", "blockers", "created_at", "updated_at", "children"]
LEAF = {"id": C2.id, "title": "Second", "description": "d", "status": "blocked", "blocked_by": ["b1", "g1"], "blockers": ENTRIES,
        "created_at": C2.created_at, "updated_at": C2.updated_at, "children": []}
ROOT = {"id": C.id, "title": "My card", "description": None, "status": "todo", "blocked_by": [], "blockers": [],
        "created_at": C.created_at, "updated_at": C.updated_at, "children": [LEAF]}
GROWN = Grown((CardTree(C, "todo", (), (CardTree(C2, "blocked", (OWNED, GONE), ()),)),))
DEPTH = 200


def _chain(depth: int) -> CardTree:
    tree = CardTree(Card(f"n{depth - 1}", "t", None, "todo", None, "t", "t"), "todo", (), ())
    for level in reversed(range(depth - 1)):
        tree = CardTree(Card(f"n{level}", "t", None, "todo", None, "t", "t"), "todo", (), (tree,))
    return tree


def _depth(node: dict) -> int:
    return 1 + max((_depth(child) for child in node["children"]), default=0)


def test_a_tree_is_one_line_of_nested_nodes_with_their_derived_status_and_blockers_in_order(client):
    shown = client(board=_board(tree=lambda cmd: GROWN))(["tree"]).output
    document = json.loads(shown)
    root = document["data"][0]
    assert (shown.count("\n"), list(root), list(root["children"][0]), document) == (
        1, NODE_KEYS, NODE_KEYS, {"ok": True, "data": [ROOT]})


@pytest.mark.parametrize("args, result, shown", [
    pytest.param(["tree"], Grown(()), json.dumps({"ok": True, "data": []}) + "\n", id="an empty tree is an empty data list"),
    pytest.param(["tree"], Outside("/r/x"), _error("ProjectNotFoundError", NOT_ABOVE), id="outside every project is the error envelope"),
    pytest.param(["tree", "x"], Missing("x"), _error("CardNotFoundError", "no card with id x"), id="an unknown card"),
    pytest.param(["tree", "f1"], Foreign("f1", AWAY), _error("CardNotFoundError", FOREIGN), id="a card of another project names its owner"),
])
def test_tree(client, args, result, shown):
    assert client(board=_board(tree=lambda cmd: result))(args).output == shown


def test_a_tree_200_levels_deep_is_shown_in_full(client):
    shown = client(board=_board(tree=lambda cmd: Grown((_chain(DEPTH),))))(["tree"]).output
    assert _depth(json.loads(shown)["data"][0]) == DEPTH


def _sent_tree(cmd: ShowTree) -> Grown:
    return Grown((CardTree(Card(str(cmd.cwd), repr(cmd.card_id), None, "todo", None, "t", "t"), type(cmd).__name__, (), ()),))


@pytest.mark.parametrize("args, card_id", [
    pytest.param(["tree"], None, id="no card id is sent as none"),
    pytest.param(["tree", "X"], "X", id="a card id is sent as given"),
])
def test_tree_sends_the_resolved_working_directory_and_the_card_id(client, tmp_path: Path, monkeypatch, args, card_id):
    monkeypatch.chdir(tmp_path)
    data = json.loads(client(board=_board(tree=_sent_tree))(args).output)["data"][0]
    assert (data["id"], data["title"], data["status"]) == (str(tmp_path.resolve()), repr(card_id), "ShowTree")


def test_tree_with_two_card_ids_does_not_ask_the_controller(client):
    board = _board()
    result = client(board=board)(["tree", "X", "Y"])
    assert "Got unexpected extra argument" in _plain(result.output)
    board.tree.assert_not_called()


def test_tree_help_explains_its_argument(client):
    shown = _plain(client()(["tree", "--help"]).output)
    texts = ("Print the hierarchy and dependency tree.", "[card_id]", "Root the tree at this card id (default: whole board).")
    assert [text in shown for text in texts] == [True] * 3
```

(`C`, `C2`, `OWNED`, `GONE`, `ENTRIES`, `AWAY`, `NOT_ABOVE`, `FOREIGN`, `_error`, `_plain`, `_board` already exist at the top of this file. The child's `status` is `"blocked"` while `C2`'s stored status is `"done"`: the node shows the tree's status, not the card's.)

- [ ] **Step 11: Write the failing acceptance tests**

Append to the end of `tests/acceptance/test_cards.py` (it already defines `_data`, `_error`, `_project`, `home`, `NEVER`, `NOT_FOUND`, `_block_by_sql`, and imports `UUID`, `Path`, `pytest`):

```python


NODE_KEYS = ["id", "title", "description", "status", "blocked_by", "blockers", "created_at", "updated_at", "children"]


def test_tree_of_a_new_project_is_an_empty_list(client, home):
    assert _data(client(["tree"])) == []


def test_tree_answers_a_root_card_as_a_node(client, home):
    card = _data(client(["add", "--title", "Root card"]))
    [node] = _data(client(["tree"]))
    assert (list(node), node["title"], node["status"], node["children"], str(UUID(node["id"], version=4))) == (
        NODE_KEYS, "Root card", "todo", [], card["id"])
    assert [node[key] for key in ("description", "blocked_by", "blockers", "created_at", "updated_at")] == [
        None, [], [], card["created_at"], card["updated_at"]]


def test_tree_rooted_at_a_parent_holds_its_child_and_rooted_at_the_child_holds_it_alone(client, home):
    parent = _data(client(["add", "--title", "Parent"]))["id"]
    child = _data(client(["add", "--title", "Child", "--parent", parent]))["id"]
    [rooted] = _data(client(["tree", parent]))
    assert (rooted["id"], [(item["id"], item["title"], item["children"]) for item in rooted["children"]]) == (
        parent, [(child, "Child", [])])
    assert [(item["id"], item["children"]) for item in _data(client(["tree", child]))] == [(child, [])]


def test_tree_lists_the_roots_in_creation_order_and_a_nested_card_under_its_parent(client, home):
    roots = [_data(client(["add", "--title", title]))["id"] for title in ("R1", "R2", "R3")]
    nested = _data(client(["add", "--title", "N", "--parent", roots[1]]))["id"]
    tree = _data(client(["tree"]))
    assert [(node["id"], [child["id"] for child in node["children"]]) for node in tree] == [
        (roots[0], []), (roots[1], [nested]), (roots[2], [])]


def test_tree_of_an_unknown_card_is_refused(client, home):
    assert _error(client(["tree", "nope"])) == {"type": "CardNotFoundError", "message": "no card with id nope"}


def test_tree_nodes_carry_their_blockers_a_not_found_one_included(client, settings, home):
    parent = _data(client(["add", "--title", "P"]))["id"]
    blocker = _data(client(["add", "--title", "B"]))["id"]
    blocked = _data(client(["add", "--title", "A", "--parent", parent, "--blocked-by", blocker]))["id"]
    entry = {"id": blocker, "kind": "card", "project": {"id": home["id"], "name": "home"}, "title": "B", "status": "todo",
             "released": False}
    [child] = _data(client(["tree", parent]))[0]["children"]
    assert (child["id"], child["status"], child["blocked_by"], child["blockers"]) == (blocked, "blocked", [blocker], [entry])
    _block_by_sql(settings, blocked, NEVER)
    [child] = _data(client(["tree", parent]))[0]["children"]
    entries = sorted([entry, NOT_FOUND], key=lambda item: item["id"])
    assert (child["status"], child["blocked_by"], child["blockers"]) == ("blocked", sorted([blocker, NEVER]), entries)


def test_a_done_blocker_releases_the_subtask_in_the_tree(client, home):
    story = _data(client(["add", "--title", "Story"]))["id"]
    blocker = _data(client(["add", "--title", "Blocker"]))["id"]
    subtask = _data(client(["add", "--title", "Subtask", "--parent", story, "--blocked-by", blocker]))["id"]
    before = [(child["id"], child["status"]) for child in _data(client(["tree", story]))[0]["children"]]
    _data(client(["update", blocker, "--status", "done"]))
    after = [(child["id"], child["status"]) for child in _data(client(["tree", story]))[0]["children"]]
    assert (before, after) == ([(subtask, "blocked")], [(subtask, "todo")])


@pytest.mark.parametrize("where", [
    pytest.param(".", id="from the project's root (brd test_cli_leak_guard.py:141)"),
    pytest.param("sub/deeper", id="from a subfolder (brd test_cli_leak_guard.py:142)"),
])
def test_tree_never_leaks_another_projects_cards(client, tmp_path: Path, monkeypatch, home, where):
    mine = _data(client(["add", "--title", "Home card"]))["id"]
    _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "AWAY-MARKER"]))["id"]
    folder = tmp_path / "home" / where
    folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(folder)
    result = client(["tree"])
    assert [node["id"] for node in _data(result)] == [mine]
    assert (far in result.stdout, "AWAY-MARKER" in result.stdout) == (False, False)


def test_tree_of_a_card_of_another_project_is_refused_with_its_owner(client, tmp_path: Path, monkeypatch, home):
    away = _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "AWAY-MARKER"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    result = client(["tree", far])
    message = f"no card with id {far} in this project; it belongs to project away ({away['id']})"
    assert (_error(result), "AWAY-MARKER" in result.stdout) == ({"type": "CardNotFoundError", "message": message}, False)


def test_tree_shows_a_blocker_of_another_project_with_its_project(client, tmp_path: Path, monkeypatch, home):
    mine = _data(client(["add", "--title", "Mine"]))["id"]
    away = _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "Far"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    _data(client(["block", mine, "--by", far]))
    [node] = _data(client(["tree"]))
    entry = {"id": far, "kind": "card", "project": {"id": away["id"], "name": "away"}, "title": "Far", "status": "todo",
             "released": False}
    assert (node["id"], node["status"], node["blockers"]) == (mine, "blocked", [entry])


def test_tree_outside_every_project_is_refused(client, tmp_path: Path, monkeypatch, home):
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    monkeypatch.chdir(folder)
    message = f"no registered project at or above {folder.resolve()}; run `unlit init` there"
    assert _error(client(["tree"])) == {"type": "ProjectNotFoundError", "message": message}


def test_tree_with_two_card_ids_is_a_usage_error(client, home):
    result = client(["tree", "a", "b"])
    assert (result.exit_code, result.stdout) == (2, "")
```

(`NEVER` is a fixed uuid4 and the blocker `B` a random one, so the test sorts both rather than fixing a position.)

- [ ] **Step 12: Run them to verify they fail**

Run: `uv run pytest -q tests/cli/commands/test_board.py tests/acceptance/test_cards.py -k tree`
Expected: FAIL — the CLI has no `tree` command yet: outputs carry `No such command 'tree'` (exit 2), so `json.loads` raises and the `assert` comparisons fail. (`test_tree_with_two_card_ids_is_a_usage_error` may already pass, since an unknown command also exits 2; that is fine.)

- [ ] **Step 13: Add the `tree` command (JSON)**

In `unlit/cli/commands/board.py`:
- in the `from unlit.modules.board.contract import (...)` list add `CardTree,` after `CardDetail,`, `Grown,` after `Foreign,`, and `ShowTree,` after `Shown,`;
- after the line `_UnblockBy = typer.Option(..., "--by", help="Id of the blocker to remove.")` add:

```python
_TreeRoot = typer.Argument(None, help="Root the tree at this card id (default: whole board).")
```
(no `metavar`: Typer then prints the usage as `[card_id]`, the brackets marking it optional, as `brd` does.)

- insert this function right before `def _outside(start: str) -> NoReturn:`:

```python
def tree(ctx: typer.Context, card_id: str | None = _TreeRoot) -> None:
    """Print the hierarchy and dependency tree."""
    match board_controller(ctx).tree(ShowTree(Path.cwd().resolve(), card_id)):
        case Grown(trees):
            render([_tree(grown) for grown in trees], pretty=False)
        case Outside(start):
            _outside(start)
        case Missing(missing_id):
            _missing(missing_id)
        case Foreign(foreign_id, owner):
            _foreign(foreign_id, owner)


```
- insert this function right before `def _blocker(blocker: Blocker) -> dict[str, object]:`:

```python
def _tree(tree: CardTree) -> dict[str, object]:
    card = tree.card
    return {
        "id": card.id,
        "title": card.title,
        "description": card.description,
        "status": tree.status,
        "blocked_by": [blocker.id for blocker in tree.blockers],
        "blockers": [_blocker(blocker) for blocker in tree.blockers],
        "created_at": card.created_at,
        "updated_at": card.updated_at,
        "children": [_tree(child) for child in tree.children],
    }


```
- in `register`, change the docstring to
  `"""Add `add`, `show`, `list`, `update`, `delete`, `block`, `unblock` and `tree` to `cli` as top-level commands."""`
  and add `    cli.command()(tree)` as the last line, after `    cli.command()(unblock)`.

- [ ] **Step 14: Run them to verify they pass**

Run: `uv run pytest -q tests/cli/commands/test_board.py tests/acceptance/test_cards.py`
Expected: PASS (every existing test in both files too).

- [ ] **Step 15: Run the three gates**

Run:
```bash
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all tests pass; `All checks passed!`; `OK: no violations`. Fix any finding by its `fix:` line before going on.

- [ ] **Step 16: Commit**

```bash
git add unlit/modules/board/domain/published.py unlit/modules/board/application/logic/card_trees.py \
  unlit/modules/board/contract/commands.py unlit/modules/board/contract/results.py unlit/modules/board/contract/__init__.py \
  unlit/modules/board/application/services/card_service.py unlit/modules/board/application/controller.py \
  unlit/cli/commands/board.py tests/modules/board/domain/test_published.py \
  tests/modules/board/application/logic/test_card_trees.py tests/modules/board/application/test_show_tree.py \
  tests/cli/commands/test_board.py tests/acceptance/test_cards.py
git commit -m "feat: unlit tree, the current project's cards as nested nodes oldest first, each with brd's derived status and blockers"
```

---

## Task 2: `unlit tree --pretty` / `--human`, `brd`'s tree text

**Files:**
- Modify: `unlit/cli/commands/board.py` (import, constant, `tree`, `_outside`, `_missing`, `_foreign`, new `_drawn`)
- Test: `tests/cli/commands/test_board.py`, `tests/acceptance/test_cards.py`

**Interfaces:**
- Consumes: from Task 1 — `tree`, `_tree`, `_TreeRoot`, `CardTree`, `Grown`, `ShowTree`; the test helpers `DEPTH`, `_chain`, `_sent_tree` at the end of `tests/cli/commands/test_board.py`; `render(data, *, pretty)` (with `pretty=True` it echoes `str(data)`, so a drawn string prints as itself and `""` prints one empty line); `refuse(type, message, *, pretty)` (with `pretty=True` it prints `Error (type): message`, exit 1).
- Produces: `tree(ctx, card_id: str | None = _TreeRoot, pretty: bool = _Pretty) -> None`; `_drawn(trees: Sequence[CardTree], prefix: str = "") -> str`; `_outside(start, *, pretty=False)`, `_missing(card_id, *, pretty=False)`, `_foreign(card_id, owner, *, pretty=False)` — every other caller unchanged (the default keeps it JSON).

- [ ] **Step 1: Write the failing rendering tests**

Append to the end of `tests/cli/commands/test_board.py`:

```python


def _n(card_id: str, title: str, *children: CardTree, status: str = "todo", blockers: tuple[Blocker, ...] = ()) -> CardTree:
    return CardTree(Card(card_id, title, "never shown", "todo", None, "t", "t"), status, blockers, children)


PARENT_AND_CHILD = Grown((_n("p1", "Parent", _n("c1", "Child", status="blocked", blockers=(OWNED, GONE))),))
TWO_ROOTS = Grown((_n("a", "A", _n("a1", "A1"), _n("a2", "A2", _n("a2x", "A2x", status="blocked"), status="blocked")),
                   _n("b", "B", status="done")))
TWO_ROOTS_DRAWN = ("├── A [todo] (a)\n"
                   "│   ├── A1 [todo] (a1)\n"
                   "│   └── A2 [blocked] (a2)\n"
                   "│       └── A2x [blocked] (a2x)\n"
                   "└── B [done] (b)\n")
SIBLINGS = Grown((_n("r", "R", _n("x", "X", _n("x1", "X1")), _n("y", "Y", _n("y1", "Y1", _n("y1a", "Y1a"))), _n("z", "Z")),))
SIBLINGS_DRAWN = ("└── R [todo] (r)\n"
                  "    ├── X [todo] (x)\n"
                  "    │   └── X1 [todo] (x1)\n"
                  "    ├── Y [todo] (y)\n"
                  "    │   └── Y1 [todo] (y1)\n"
                  "    │       └── Y1a [todo] (y1a)\n"
                  "    └── Z [todo] (z)\n")


@pytest.mark.parametrize("flag", ["--pretty", "--human"])
@pytest.mark.parametrize("result, shown", [
    pytest.param(PARENT_AND_CHILD, "└── Parent [todo] (p1)\n    └── Child [blocked] (c1)\n",
                 id="one root and its child, no blockers drawn (brd test_output.py:76)"),
    pytest.param(TWO_ROOTS, TWO_ROOTS_DRAWN, id="two roots, the first with a nested child"),
    pytest.param(SIBLINGS, SIBLINGS_DRAWN, id="three siblings at a nested level, only the last closes"),
    pytest.param(Grown(()), "\n", id="an empty tree is one empty line"),
    pytest.param(Outside("/r/x"), f"Error (ProjectNotFoundError): {NOT_ABOVE}\n", id="outside every project"),
    pytest.param(Missing("x"), "Error (CardNotFoundError): no card with id x\n", id="an unknown card"),
    pytest.param(Foreign("f1", AWAY), f"Error (CardNotFoundError): {FOREIGN}\n", id="a card of another project names its owner"),
])
def test_tree_pretty(client, flag, result, shown):
    assert client(board=_board(tree=lambda cmd: result))(["tree", flag]).output == shown


def test_a_pretty_tree_never_shows_a_blocked_by_line(client):
    assert "blocked by" not in client(board=_board(tree=lambda cmd: PARENT_AND_CHILD))(["tree", "--pretty"]).output


def test_a_pretty_tree_200_levels_deep_is_drawn_in_full(client):
    lines = client(board=_board(tree=lambda cmd: Grown((_chain(DEPTH),))))(["tree", "--pretty"]).output.splitlines()
    assert (len(lines), lines[0], lines[-1]) == (DEPTH, "└── t [todo] (n0)", f"{'    ' * (DEPTH - 1)}└── t [todo] (n{DEPTH - 1})")


def test_a_non_ascii_title_is_escaped_in_json_and_drawn_as_it_is(client):
    board = _board(tree=lambda cmd: Grown((_n("n1", "café → ✓"),)))
    shown = (client(board=board)(["tree"]).output, client(board=board)(["tree", "--human"]).output)
    assert ('"title": "caf\\u00e9 \\u2192 \\u2713"' in shown[0], shown[1]) == (True, "└── café → ✓ [todo] (n1)\n")


@pytest.mark.parametrize("args", [
    pytest.param(["tree", "--pretty", "X"], id="the flag before the card id"),
    pytest.param(["tree", "X", "--human"], id="the other name after the card id"),
])
def test_pretty_tree_sends_the_same_command(client, tmp_path: Path, monkeypatch, args):
    monkeypatch.chdir(tmp_path)
    assert client(board=_board(tree=_sent_tree))(args).output == f"└── 'X' [ShowTree] ({tmp_path.resolve()})\n"


def test_tree_help_explains_its_flag(client):
    shown = _plain(client()(["tree", "--help"]).output)
    assert [text in shown for text in ("--pretty", "--human", "Human-readable output.")] == [True] * 3
```

Do not run pretty output through `_plain` (it rewrites `│`); only help text goes through it. `_sent_tree` (Task 1) draws as `└── <repr(card_id)> [ShowTree] (<cwd>)`, so the expected line proves the command sent.

- [ ] **Step 2: Write the failing acceptance tests**

Append to the end of `tests/acceptance/test_cards.py`:

```python


def _shown(result) -> str:
    assert (result.exit_code, result.stderr) == (0, "")
    return result.stdout


def _refused(result) -> str:
    assert (result.exit_code, result.stderr) == (1, "")
    return result.stdout


def test_pretty_tree_of_a_new_project_is_one_empty_line(client, home):
    assert _shown(client(["tree", "--pretty"])) == "\n"


@pytest.mark.parametrize("flag", ["--pretty", "--human"])
def test_pretty_tree_draws_brds_text_and_not_json(client, home, flag):
    parent = _data(client(["add", "--title", "Parent"]))["id"]
    child = _data(client(["add", "--title", "Child", "--parent", parent]))["id"]
    assert _shown(client(["tree", flag])) == f"└── Parent [todo] ({parent})\n    └── Child [todo] ({child})\n"


def test_pretty_tree_of_an_unknown_card_is_the_error_line(client, home):
    assert _refused(client(["tree", "nope", "--pretty"])) == "Error (CardNotFoundError): no card with id nope\n"


def test_pretty_tree_shows_blocked_and_no_blocked_by_line(client, settings, home):
    parent = _data(client(["add", "--title", "P"]))["id"]
    blocker = _data(client(["add", "--title", "B"]))["id"]
    blocked = _data(client(["add", "--title", "A", "--parent", parent, "--blocked-by", blocker]))["id"]
    _block_by_sql(settings, blocked, NEVER)
    drawn = f"├── P [todo] ({parent})\n│   └── A [blocked] ({blocked})\n└── B [todo] ({blocker})\n"
    assert _shown(client(["tree", "--pretty"])) == drawn


@pytest.mark.parametrize("where", [
    pytest.param(".", id="from the project's root (brd test_cli_leak_guard.py:141)"),
    pytest.param("sub/deeper", id="from a subfolder (brd test_cli_leak_guard.py:142)"),
])
def test_pretty_tree_never_leaks_another_projects_cards(client, tmp_path: Path, monkeypatch, home, where):
    mine = _data(client(["add", "--title", "Home card"]))["id"]
    _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "AWAY-MARKER"]))["id"]
    folder = tmp_path / "home" / where
    folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(folder)
    assert _shown(client(["tree", "--pretty"])) == f"└── Home card [todo] ({mine})\n"
    assert far not in _shown(client(["tree", "--human"]))


def test_pretty_tree_of_a_card_of_another_project_is_the_error_line(client, tmp_path: Path, monkeypatch, home):
    away = _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "AWAY-MARKER"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    message = f"no card with id {far} in this project; it belongs to project away ({away['id']})"
    assert _refused(client(["tree", far, "--pretty"])) == f"Error (CardNotFoundError): {message}\n"


def test_pretty_tree_outside_every_project_is_the_error_line(client, tmp_path: Path, monkeypatch, home):
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    monkeypatch.chdir(folder)
    message = f"no registered project at or above {folder.resolve()}; run `unlit init` there"
    assert _refused(client(["tree", "--pretty"])) == f"Error (ProjectNotFoundError): {message}\n"


def test_tree_of_a_card_blocked_by_a_forgotten_projects_card_reads_blocked(client, settings, tmp_path: Path, monkeypatch, home):
    mine = _data(client(["add", "--title", "Mine"]))["id"]
    away = _project(client, tmp_path / "away", monkeypatch)
    theirs = _data(client(["add", "--title", "Theirs"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    _block_by_sql(settings, mine, theirs)
    _data(client(["forget", "--project", away["id"]]))
    [node] = _data(client(["tree", mine]))
    assert (node["status"], node["blocked_by"], node["blockers"]) == ("blocked", [theirs], [{**NOT_FOUND, "id": theirs}])
    assert _shown(client(["tree", mine, "--pretty"])) == f"└── Mine [blocked] ({mine})\n"
```

(In `test_pretty_tree_shows_blocked_and_no_blocked_by_line`, `P` is the first of two roots, so its child is drawn under `│   `; `B` is the last root.)

- [ ] **Step 3: Run them to verify they fail**

Run: `uv run pytest -q tests/cli/commands/test_board.py tests/acceptance/test_cards.py -k "pretty or human or non_ascii or forgotten"`
Expected: FAIL — `No such option: --pretty` / `No such option: --human` (exit 2), so outputs differ; `test_tree_help_explains_its_flag` fails on `--pretty`. (`test_a_pretty_tree_never_shows_a_blocked_by_line` may pass already, since a usage error contains no `blocked by`; the forgotten-project test fails at its pretty assertion.)

- [ ] **Step 4: Add `--pretty`/`--human` and the drawing**

In `unlit/cli/commands/board.py`:
- add `from collections.abc import Sequence` as the first line of the file, above `from pathlib import Path`;
- after the line `_TreeRoot = typer.Argument(None, help="Root the tree at this card id (default: whole board).")` add:

```python
_Pretty = typer.Option(False, "--pretty", "--human", help="Human-readable output.")
```
- replace the whole `tree` function with:

```python
def tree(ctx: typer.Context, card_id: str | None = _TreeRoot, pretty: bool = _Pretty) -> None:
    """Print the hierarchy and dependency tree."""
    match board_controller(ctx).tree(ShowTree(Path.cwd().resolve(), card_id)):
        case Grown(trees):
            render(_drawn(trees) if pretty else [_tree(grown) for grown in trees], pretty=pretty)
        case Outside(start):
            _outside(start, pretty=pretty)
        case Missing(missing_id):
            _missing(missing_id, pretty=pretty)
        case Foreign(foreign_id, owner):
            _foreign(foreign_id, owner, pretty=pretty)
```
- replace `_outside`, `_missing` and `_foreign` with:

```python
def _outside(start: str, *, pretty: bool = False) -> NoReturn:
    refuse("ProjectNotFoundError", f"no registered project at or above {start}; run `unlit init` there", pretty=pretty)


def _missing(card_id: str, *, pretty: bool = False) -> NoReturn:
    refuse("CardNotFoundError", f"no card with id {card_id}", pretty=pretty)


def _foreign(card_id: str, owner: Owner, *, pretty: bool = False) -> NoReturn:
    refuse(
        "CardNotFoundError",
        f"no card with id {card_id} in this project; it belongs to project {owner.name} ({owner.id})",
        pretty=pretty,
    )
```
- insert this function right before `def _blocker(blocker: Blocker) -> dict[str, object]:` (after `_tree`):

```python
def _drawn(trees: Sequence[CardTree], prefix: str = "") -> str:
    lines: list[str] = []
    for index, tree in enumerate(trees):
        last = index == len(trees) - 1
        lines.append(f"{prefix}{'└── ' if last else '├── '}{tree.card.title} [{tree.status}] ({tree.card.id})")
        if tree.children:
            lines.append(_drawn(tree.children, prefix + ("    " if last else "│   ")))
    return "\n".join(lines)


```

`render(text, pretty=True)` echoes `str(text)`: the drawn text plus one newline, and `""` (an empty tree) as one empty line. No change to `terminal.py`.

- [ ] **Step 5: Run them to verify they pass**

Run: `uv run pytest -q tests/cli/commands/test_board.py tests/acceptance/test_cards.py`
Expected: PASS (every existing test too: the refusal helpers' default keeps the other commands JSON).

- [ ] **Step 6: Run the three gates**

Run:
```bash
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all tests pass; `All checks passed!`; `OK: no violations`.

- [ ] **Step 7: Commit**

```bash
git add unlit/cli/commands/board.py tests/cli/commands/test_board.py tests/acceptance/test_cards.py
git commit -m "feat: unlit tree --pretty and --human draw brd's tree text, refusals as Error (Type): message"
```

---

## Self-review against the spec

**Spec coverage.**
- §1 `CardTree` (fields, order, quoted forward reference, docstring) — Task 1 Step 4; field-order test Step 2.
- §2 `card_trees` (roots in order of `cards`, rooted, `()` for an unknown root, children in order, `resolve_status`/`blocker_entries` reused, each card once, 200 deep) — Task 1 Steps 2, 4; every row of the spec's unit table is a row of `test_card_trees`, the chain beside it.
- §3 contract (`ShowTree`, `Grown`, `ShowTreeResult`, `__all__`) — Task 1 Step 8.
- §4 service (one `in_project`, one `graph`, `_check_in_project` only with a card id, never `children`) — Task 1 Step 8.
- §5 controller (three errors mapped, store exceptions not caught) — Task 1 Step 8; the 13 rows of the spec's use-case table are `test_show_tree`'s rows.
- §6 no port/adapter/fake change — nothing in the plan touches them.
- §7 CLI (`_TreeRoot` without metavar, `_Pretty` with two names, `tree`, `_tree`, `_drawn`, the refusal helpers' keyword `pretty`, `register` order and docstring) — Task 1 Step 13, Task 2 Step 4.
- Checks in order (project first, then exists, then owned) — the service's order; `outside every project, before any other check` row; acceptance outside tests.
- Nothing written by `tree` — the service only reads.
- Rendering list: JSON keys at both depths, tree status, entries, `Grown(())`; pretty for both flags, parent/child exact, two-root example exact, empty → `"\n"`, no `blocked by`; refusals JSON and pretty; sent command for `tree`, `tree X`, `tree --pretty X`, `tree X --human`; two positionals; help texts — Task 1 Step 10, Task 2 Step 1.
- Acceptance list: empty `[]` and `"\n"`; root node keys, uuid4; parent/child rooted both ways; three roots plus nested; pretty both flags exact; `tree nope` JSON and pretty; blockers with `NEVER` sorted, pretty without `blocked by`; done blocker releases the subtask; leak guard from root and `sub/deeper`, JSON and pretty; foreign card JSON and pretty, title absent; foreign blocker entry; outside JSON and pretty; `tree a b` exit 2 — Task 1 Step 11, Task 2 Step 2.
- Decisions (children from `in_project`; a parent loop ends; `typer.echo`; `--pretty` on `tree` only) — Task 1 Step 4/8, Task 2 Step 4.

**Placeholder scan.** No TBD/TODO; every code step carries its code; every edit names its exact anchor line.

**Type consistency.** `CardTree(card, status, blockers, children)` everywhere; `card_trees(root_id, cards, graph)`; `CardService.tree(cwd, card_id)`; `BoardController.tree(cmd)`; `Grown(trees)`; `ShowTree(cwd, card_id)`; `_drawn(trees, prefix="")`; the refusal helpers' keyword-only `pretty`. Task 2 reuses `DEPTH`, `_chain`, `_sent_tree` exactly as Task 1 defines them.

**Review Focus.** All five lines have their tests in the owning task (listed in the Review Focus section).

**Verified.** The code and tests of both tasks were run in a scratch copy of the branch: after Task 1, 929 tests pass; after Task 2, 959 tests pass; `ruff check` and `xarch check --strict` are clean at both points.
<!-- task-pipeline: validated -->
