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
