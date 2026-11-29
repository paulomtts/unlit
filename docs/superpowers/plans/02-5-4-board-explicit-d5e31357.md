# 02.5.4 board: explicit references — spec

Card `d5e31357`, story 5 (Documents, tags and references) of phase 02, fourth subtask. Built on 02.5.3 (tags, present at
`eeb2634`). Parent design: `docs/superpowers/specs/2026-11-28-phase-02-board-design.md` (cited as *design*, by line).
Previous spec: `docs/superpowers/specs/02-5-3-board-tags-f66e3f2c.md` (*02.5.3*), by line. Source ported:
`/home/mtts/Code/brd` at `b2635ed`, read-only (cited as `brd:<file>:<line>`).

## Intent

Explicit references between entities, and both directions of every reference shown in the details:

- **`unlit ref add SRC_ID DST_ID`** stores an explicit reference from an entity of the current project to any entity of
  any project, and answers `{"id": SRC_ID, "refs": [...]}`, the source's outgoing references after the write.
- **`unlit ref remove SRC_ID DST_ID`** removes that explicit reference (never a `link` one) and answers the same shape.
- **`unlit issue open --ref ID`** (repeatable) opens the issue with explicit references to those entities.
- **Every card and issue detail, and the document detail of `show`**, answers the entity's real outgoing (`refs`) and
  incoming (`referenced_by`) references in place of the `[]` hard-coded today (`unlit/cli/commands/board.py:307`,
  `:342-343`, `:361-362`); `show --pretty` prints `refs:` and `referenced by:` lines.

A self reference is refused (`SelfReferenceError`). Targets may be in another project. Order as `brd`'s.

Out of scope: `[[links]]` (parsing, reindexing, their rows' creation, `[[..]]` rendering in `--pretty`): card 02.5.5
(`17c82cf5`). This card still **reads** `link`-origin rows wherever references are shown, and `ref remove` leaves them
alone. See "Out of scope".

## Inherited constraints

| Constraint | Source |
|---|---|
| Rewrite into the rings, not a copy; `brd`'s tests ported as scenarios | design l. 32-35 |
| Board behaviour is not changed; oddities are ported as they are and listed | design l. 48 |
| Same JSON envelope, field names, `error.type`, exit codes, `--pretty` text; ids and timestamps compared by shape | design l. 17-22 |
| One JSON line on stdout, errors included; `error.type` is `brd`'s class name; exit 0 or 1; `--pretty`/`--human` give `brd`'s text | design l. 153-157 |
| A command acts on the current project; a foreign id is refused with the owner's name; **reference targets may be in another project**; `show` is global; edges to something forgotten read "not-found" | design l. 138-141 |
| Ids are full uuid4 strings matched exactly; no prefix matching | design l. 132 |
| Use case: one Given/When/Then table over the controller with fakes, a row per `Result` variant; adapter on a real SQLite file; commands: rendering and acceptance | design l. 159-167 |
| The working directory read in `cli/` and passed in | design l. 120-121 |
| No SQL or file access outside `adapters/` and `platform/` | design l. 60-61 |
| Schema unchanged: `refs(src_id → entities ON DELETE CASCADE, dst_id (no FK), origin CHECK IN ('explicit','link'), PK(src_id, dst_id, origin))`, index `refs_target(dst_id)`, `unlit/platform/sql/tables/refs.py` | design l. 113-115 |
| The card, issue and document detail key orders as earlier subtasks fixed them (`refs`, `referenced_by` already in place) | `unlit/cli/commands/board.py:303-363` |
| The foreign-entity refusal is `alien(id, kind, owner)`, the unknown one `nowhere(id)` (`board.py:276-283`) | 02.5.3 l. 230-232 |
| No loosening, no baseline, no edit of `tests/architecture/test_rules.py` or the profile | design l. 57-59; `AGENTS.md` |
| The three gates pass with this subtask alone; it is a vertical slice | design l. 67-71; card |
| No `#` comments in `unlit/` or `tests/`; docstrings state a contract only; no new runtime dependency | design l. 65-66, 72-73; card |
| Do not push, do not run `uv tool install`, do not touch `~/.local` | card |

## Behaviour ported from `brd`

Sources: `brd:src/brd/refs.py:107-159`, `brd:src/brd/cli/refs.py:1-37`, `brd:src/brd/issues.py:73-105`,
`brd:src/brd/cli/issues.py:11-27`, `brd:src/brd/views.py:14-77`, `brd:src/brd/pretty.py:18-30,60-99`,
`brd:src/brd/entities.py:82-92`.

### A reference entry (`brd:refs.py:131-159`)

One entry is `{"id", "kind", "title", "origin"}`, keys in that order. `origin` is `explicit` or `link`. `kind` and
`title` are the other end's (`card`, `issue` or `document`, and its title), whichever project owns it. **A row whose other
end is no entity** (its project was forgotten) keeps its id with `kind` and `title` `null`, rather than being dropped
(`brd:test_cli.py:1144-1147`).

- **Outgoing** (`refs`) of `X`: every row with `src_id = X`, `ORDER BY origin, dst_id` (so every `explicit` before every
  `link`, then by id as SQLite compares text).
- **Incoming** (`referenced_by`) of `X`: every row with `dst_id = X`, `ORDER BY origin, src_id`, the entry describing the
  source.
- The same id may appear twice, once per origin (`brd:test_refs.py:148-163`: `[GHOST explicit, B explicit, GHOST link]`
  where `GHOST` = `99999999-…` sorts before `B`'s `b…`).

### `unlit ref add SRC_ID DST_ID` (`brd:refs.py:107-117`)

Checks, in exactly this order, all before any write:

1. **The current project**; none → `ProjectNotFoundError`, ``no registered project at or above {start}; run `unlit init`
   there``.
2. **Source existence**: no entity of any project has exactly `SRC_ID` → `EntityNotFoundError`, `no entity with id
   {SRC_ID}`.
3. **Source ownership**: another project's → `<Kind>NotFoundError` by its kind, `foreign_message(kind, SRC_ID, owner)`.
4. **Target existence**: no entity of **any** project has exactly `DST_ID` → `EntityNotFoundError`, `no entity with id
   {DST_ID}`. A target of another project is accepted.
5. **Self**: `SRC_ID == DST_ID` → `SelfReferenceError`, exactly `{SRC_ID} can't reference itself`.

So `ref add X X` answers `EntityNotFoundError` for an unknown `X`, `<Kind>NotFoundError` for a foreign `X`, and
`SelfReferenceError` only for an own `X`. Any kind may be the source or the target (a document may reference a card).

Then one row `(SRC_ID, DST_ID, 'explicit')` is stored, a repeat ignored (`INSERT OR IGNORE`: a second `ref add` is not
an error, `brd:test_refs.py:122-128`). An existing `link` row for the same pair is kept beside it. The source's
`updated_at` is unchanged; no document sync. Answer `{"id": SRC_ID, "refs": outgoing(SRC_ID)}`, `link` rows included.

### `unlit ref remove SRC_ID DST_ID` (`brd:refs.py:120-128`)

Checks 1-3 above (current project, source existence, source ownership). **The target is never checked**: a missing,
foreign or forgotten target, or the source itself, is accepted (`brd:test_project_scope.py:859-868`,
`brd:test_cli.py:1172`). Then the row `(SRC_ID, DST_ID, 'explicit')` is deleted when present; `link` rows are never
deleted; an absent row is a no-op, exit 0. Answer as `ref add`.

### `unlit issue open --ref ID` (`brd:issues.py:73-105`)

Option `--ref`, a `list[str]` defaulting to empty, repeatable, help `Id of a card/issue/document it references
(repeatable).`, declared between `--body` and `--blocks` (`brd:cli/issues.py:13-16`). Order:

1. The current project.
2. The `--ref` ids de-duplicated keeping first order; **every** one must be an entity of any project, else
   `EntityNotFoundError`, `no entity with id {ID}` for the first missing one.
3. The `--blocks` ids, as today (`CardNotFoundError`, `no card with id {ID}`).
4. The writes. Nothing is written when 2 or 3 refuses: no entity, no issue, no reference, no edge
   (`brd:test_project_scope.py:896-901`, `brd:test_issues.py:58-62`).

Each ref is stored as `(issue_id, ID, 'explicit')`; refs may be foreign (`brd:test_project_scope.py:891-893`). The answer
is the issue detail, its `refs` holding them in outgoing order (by id, not by the order given). So `--ref nope --blocks
nope` answers `EntityNotFoundError`, refs being checked first.

### References in the details (`brd:views.py:14-77`)

- **Card detail** (every command answering one: `add`, `show`, `list`, `update`, `block`, `unblock`, `next`): `refs` and
  `referenced_by` filled. `tree` nodes have neither (unchanged).
- **Issue detail** (`issue open/list/update/close/reopen`, `show`): both filled.
- **Document**: only the `show` detail (`_document_detail`) has them; the document summary (`doc add/list/update/restore`)
  has neither key (unchanged).
- `show` is global: a foreign entity's references are shown, and an entity referenced from another project lists that
  source in `referenced_by` (`brd:test_cli.py:1248-1252`).
- Deleting an entity removes every row pointing at it (`DELETE FROM refs WHERE dst_id = ?`, already done by
  `db_card_repo.py:102`, `db_issue_repo.py:66`, `db_document_repo.py:7`) and its own rows (cascade), so no detail lists a
  deleted entity (`brd:test_refs.py:98-103`, `brd:test_entities.py:55-73`). Forgetting a project leaves the other
  projects' rows pointing into it; they read `kind`/`title` `null` (`brd:test_cli.py:1139-1147`).

### `--pretty` / `--human` text (`brd:pretty.py:18-30,84-96`)

- **`show` of a card, an issue or a document**: after the header, the `blocked by:`/`blocks:`/`path:`/`tags:` lines and
  the body, and **before** `── comments ──`: when there is at least one reference, a blank line, then
  `refs: {items}` when there are outgoing ones, then `referenced by: {items}` when there are incoming ones. Each item is
  `{title} ({kind})`, or `not-found {id}` when `kind` is null; items joined by `, `; within a line, entries are
  de-duplicated **by id, keeping the first** (so an id held both `explicit` and `link` is shown once). No references: no
  blank line, no `refs` lines. Examples: `refs: Tokenizer spike (card)` (`brd:test_pretty.py:11`), `referenced by: Q
  (issue)` (`brd:test_pretty.py:35`).
- **`ref add`, `ref remove`**: `str({'id': ..., 'refs': [{'id': ..., 'kind': ..., 'title': ..., 'origin': ...}]})` on one
  line (`unlit/cli/terminal.py` `render`, unchanged), `None` for a null kind or title.
- **Every other command printing a detail dict as `str(...)`** (`add`, `update`, `block`, `unblock`, `issue
  open/update/close/reopen`) now shows the filled `refs`/`referenced_by` lists inside it; list lines (`list`, `next`,
  `issue list`, `doc list`) are unchanged.
- **Refusals**: `Error ({type}): {message}`, exit 1.

`[[...]]` rendering of bodies is 02.5.5's; bodies keep printing as today.

### The `ref` group (`brd:cli/refs.py`)

`typer.Typer(help="Explicit references between entities.", no_args_is_help=True)`, registered as `ref`. Commands in this
order:

| command | docstring | arguments |
|---|---|---|
| `add` | `Add an explicit reference.` | `SRC_ID` (required, help `Referencing entity id.`), `DST_ID` (required, help `Referenced entity id.`), `--pretty/--human` (help `Human-readable output.`) |
| `remove` | `Remove an explicit reference ([[links]] are managed by editing text).` | `SRC_ID`, `DST_ID` (same helps), `--pretty/--human` |

A missing `SRC_ID` or `DST_ID` is a Typer usage error, exit 2, no envelope, controller not called. `unlit ref` alone
shows the group help.

## Required outcome

Run `uv run xarch where <path>` before creating each file (checked for every new file below). Names are the spec's; the
planner may refine them within `docs/project/architecture.md` §8.8 (a `Result` variant is one word; unions
`<Verb><Noun>Result`; the 58 names of `unlit/modules/board/contract/results.py`, `Added` … `Malformed`, are taken).

### 1. Domain — `unlit/modules/board/domain/`

- `published.py`: new `Reference(id: str, kind: str | None, title: str | None, origin: str)`, a frozen dataclass whose
  docstring states the entry above; `CardDetail`, `IssueDetail` and `DocumentDetail` each gain, last and defaulted,
  `refs: tuple[Reference, ...] = ()` and `referenced_by: tuple[Reference, ...] = ()`; their docstrings say what they
  hold. `Reference` re-exported by `contract/__init__.py`.
- `errors.py`: `SelfReference(entity_id: str)`, written as the existing ones. Reused: `NoCurrentProject`,
  `EntityNotFound`, `EntityInOtherProject`. `brd`'s type names appear only in `cli/`.

### 2. Port, adapter, fake

- `application/ports/ref_repo.py` (new): `RefRepo` Protocol:
  `add(src_id: str, dst_id: str) -> None` (one `explicit` row, a repeat ignored);
  `remove(src_id: str, dst_id: str) -> None` (the `explicit` row only, absent ignored);
  `outgoing(entity_id: str) -> tuple[Reference, ...]` and `incoming(entity_id: str) -> tuple[Reference, ...]` (the order
  above, the other end's kind and title resolved across every project, `None` for an id that is no entity; reads only).
- `ports/issue_repo.py`: `IssueRepo.open(project_id, issue, blocks=(), refs: Sequence[str] = ())` stores one `explicit`
  row per ref **in the same atomic step** as the entity, the issue and the edges; its docstring says so.
- `adapters/db_ref_repo.py` (new): `DbRefRepo(SqliteClient)` as `db_tag_repo.py` (`BEGIN IMMEDIATE`, commit, rollback on
  error): `INSERT OR IGNORE INTO refs (src_id, dst_id, origin) VALUES (?, ?, 'explicit')`; `DELETE FROM refs WHERE
  src_id = ? AND dst_id = ? AND origin = 'explicit'`; reads with `LEFT JOIN entities` and the kind's table for the title,
  `ORDER BY origin, dst_id` / `ORDER BY origin, src_id`.
- `adapters/db_issue_repo.py`: `open` inserts the ref rows inside its existing transaction.
- `tests/fakes/fake_ref_repo.py` (new): `FakeRefRepo(cards: FakeCardRepo, refs=())`, seeded with `(src_id, dst_id,
  origin)` rows from the test (`link` rows included), resolving kind and title from the `FakeCardRepo`'s graph, sorting
  as the adapter. The rows themselves are **held by the `FakeCardRepo`**, as its block edges are: `FakeIssueRepo` and
  `FakeDocumentRepo` are given only the `FakeCardRepo`, so `FakeIssueRepo.open` stores its refs there, and
  `FakeCardRepo.delete`/`drop` (`fake_card_repo.py:57-60,81-83`; the issue and document deletes go through `drop`) remove
  the rows pointing at the entity and its own, as the adapters do. `FakeRefRepo` reads and writes those rows.

### 3. Services — `unlit/modules/board/application/services/`

- `ref_service.py` (new): `RefService(refs: RefRepo, cards: CardRepo, current: CurrentProject)` with
  `add(cwd, src_id, dst_id) -> tuple[Reference, ...]` and `remove(cwd, src_id, dst_id) -> tuple[Reference, ...]`, the
  checks above in order: source by `owned_node(src_id, project, cards.graph())` (`application/logic/owned_node.py`),
  target existence by `dst_id in graph` (else `EntityNotFound(dst_id)`), then `SelfReference(src_id)`. Both answer
  `refs.outgoing(src_id)`.
- `issue_service.py`: the constructor gains the `RefRepo`; `open(cwd, title, body, blocks, refs: Sequence[str] = ())`
  de-duplicates refs keeping order and checks each against `cards.graph()` (`EntityNotFound`) **before** the blocks loop
  (`issue_service.py:28-31`), then passes them to `IssueRepo.open`. `_detail` fills `refs`/`referenced_by`.
- `card_service.py` `_detail` (`:170`) and `document_service.py` (`:57`, `:96`, `:151`): fill `refs`/`referenced_by`
  from the `RefRepo` they are now given. (The document summary ignores them; only `show` renders them.)

### 4. Contract — `unlit/modules/board/contract/`

- `commands.py`: `OpenIssue` gains `refs: tuple[str, ...] = ()` last; new `AddRef(cwd: Path, src_id: str, dst_id: str)`,
  `RemoveRef(cwd: Path, src_id: str, dst_id: str)`.
- `results.py` (names indicative, all untaken): `Referenced(entity_id: str, refs: tuple[Reference, ...])` (add),
  `Unreferenced(entity_id, refs)` (remove), `Reflexive(entity_id: str)`. Unions:
  - `AddRefResult = Referenced | Outside | Nowhere | Alien | Reflexive`;
  - `RemoveRefResult = Unreferenced | Outside | Nowhere | Alien`;
  - `OpenIssueResult = Opened | Outside | Nowhere | Missing`.
- `__init__.py`: every new name in the imports and `__all__`.

### 5. Controller — `unlit/modules/board/application/controller.py`

`BoardController.__init__` gains the `RefService`. It and the services are constructed only in `unlit/bootstrap/app.py`
(one `DbRefRepo` passed to `RefService` and to the card, issue and document services) and in
`tests/modules/board/application/helpers.py` (`wired`, which gains `refs: Iterable[tuple[str, str, str]] = ()`, with
`Wired` exposing the fake). `tests/cli/conftest.py` constructs neither (it is given a mock controller). New `add_ref`, `remove_ref`: `NoCurrentProject` → `Outside`, `EntityNotFound` → `Nowhere`,
`EntityInOtherProject` → `Alien`, `SelfReference` → `Reflexive`. `open_issue` passes `cmd.refs` and maps
`EntityNotFound` → `Nowhere`.

### 6. CLI — `unlit/cli/commands/refs.py` (new), `issues.py`, `board.py`; wiring

- `refs.py`: the group above, modelled on `tags.py` (module-level `typer.Argument`/`Option` constants, `match` on every
  variant, `board_controller(ctx)`, `Path.cwd().resolve()`); `Referenced`/`Unreferenced` → `{"id": id, "refs": [entry,
  ...]}`; `Nowhere(i)` → `nowhere(i)`; `Alien(i, k, o)` → `alien(i, k, o)`; `Reflexive(i)` → `SelfReferenceError`,
  `{i} can't reference itself`.
- One shared `reference_dict(ref: Reference) -> dict` in `board.py` (`{"id", "kind", "title", "origin"}`), used by the
  three detail dicts and `refs.py`; no copy (`no-duplicates`).
- `issues.py`: `_Ref` option between `_Body` and `_Blocks`, sent as `tuple(ref)` in `OpenIssue`; the `Nowhere` arm →
  `nowhere(id)`.
- `board.py`: `_detail`, `issue_detail`, `_document_detail` answer the filled lists; `_described`, `_issue_text`,
  `_document_text` add the reference block above, through one shared helper; docstrings that become false are updated.
- `cli.add_typer(refs_commands.app, name="ref")` after `tag` in `unlit/bootstrap/app.py` and `tests/cli/conftest.py`.

No change to the schema, migrations, `terminal.py`, `main.py`, the profile, the guard test.

## Tests

Conventions as 02.5.3 l. 245-247: `pytest.mark.parametrize` with `pytest.param(..., id=...)`, `brd` origins in ids, no
branches in a test body, literal ids; builders `HOME`, `AWAY`, `ROOT`, `C1`, `C2` (of `HOME`), `CA` (a card of `AWAY`), an
issue `I1`, `D1`, `DA`, `GHOST` (an id that is no entity). `a_detail`, `an_issue_detail`, `a_doc_detail` gain `refs` and
`referenced_by` passthroughs.

**integration — `tests/modules/board/application/test_add_ref.py`, `test_remove_ref.py` (new).** Reason: each use
case's `Result` table through the controller with fakes (design l. 162-163).

`AddRef(cwd, src, dst)`:

| id | given | when | then |
|---|---|---|---|
| adds (`brd:test_cli_social.py:49-55`) | `C1` "A", `C2` "B" | `(ROOT, C1, C2)` | `Referenced(C1, (Reference(C2,"card","B","explicit"),))` |
| repeat ignored (`brd:test_refs.py:122-128`) | row `(C1,C2,explicit)` | `(ROOT, C1, C2)` | `Referenced(C1, (…C2 explicit,))` |
| keeps a link row beside it | row `(C1,C2,link)` | `(ROOT, C1, C2)` | `Referenced(C1, (C2 explicit, C2 link))` |
| foreign target (`brd:test_project_scope.py:870-879`) | `C1`, `DA`, an issue of `AWAY` | `(ROOT, C1, DA)` | `Referenced(C1, (Reference(DA,"document",…),))` |
| document source | `D1`, `C1` | `(ROOT, D1, C1)` | `Referenced(D1, (C1 explicit,))` |
| outside every project | `current=None` | any | `Outside(...)` |
| unknown source (`brd:test_refs.py:114-115`) | `C1` | `(ROOT, GHOST, C1)` | `Nowhere(GHOST)` |
| foreign source (`brd:test_project_scope.py:575-577`) | `CA`, `C1` | `(ROOT, CA, C1)` | `Alien(CA, "card", AWAY)` |
| unknown target (`brd:test_project_scope.py:883-885`) | `C1` | `(ROOT, C1, "nope")` | `Nowhere("nope")` |
| self (`brd:test_refs.py:110-111`) | `C1` | `(ROOT, C1, C1)` | `Reflexive(C1)` |
| unknown self | — | `(ROOT, GHOST, GHOST)` | `Nowhere(GHOST)` |
| foreign self | `CA` | `(ROOT, CA, CA)` | `Alien(CA, "card", AWAY)` |

Beside it, on `wired()`'s fakes: after every refusal the ref store is unchanged (`brd:test_project_scope.py:882-888`).

`RemoveRef`: removes (`brd:test_refs.py:122-128` → `Unreferenced(C1, ())`); absent row a no-op; a `link` row for the pair
is kept (`Unreferenced(C1, (C2 link,))`); a foreign target removed (`brd:test_project_scope.py:866`); a `GHOST` target
removed (`brd:test_cli.py:1172`); `(ROOT, C1, C1)` → `Unreferenced(C1, ())`, no refusal; `Outside`; `Nowhere(GHOST)`;
foreign source → `Alien(CA, "card", AWAY)` with its row still stored (`brd:test_project_scope.py:864-865`).

**integration — `test_open_issue.py`, `test_show_card.py` and the detail-answering tables (extended).**
- `OpenIssue(..., refs=(C2, C2))` → `Opened` whose detail's `refs` is `(C2 explicit,)` (`brd:test_issues.py:110-114`);
  `refs=(C1, DA)` → both, ordered by id (`brd:test_project_scope.py:891-893`); `refs=("nope",)` → `Nowhere("nope")`;
  `refs=("nope",), blocks=("nope",)` → `Nowhere("nope")` (refs first); `refs=(C1, "nope")` → `Nowhere`, and a standalone
  test that after it no issue and no ref row exist (`brd:test_project_scope.py:896-901`); `refs=(C1,), blocks=(C1,)` →
  `Opened` with both (`brd:test_issues.py:51-55`).
- `show` of `C1` with rows `(C1,C2,explicit)`, `(C1,GHOST,explicit)`, `(C1,GHOST,link)`: `refs` = `[GHOST explicit (None,
  None), C2 explicit, GHOST link]` in that order (`brd:test_refs.py:148-163`, ids chosen so `GHOST` sorts first);
  `show` of `C2` → `referenced_by` `(C1 explicit,)`; `show` of an issue and of a document carry both directions; `show
  DA` from `HOME` carries `DA`'s incoming row from `C1` (global show).
- One row each, in the tables of `add`/`list`/`update`/`block`/`unblock`/`next` and `issue list/update/close/reopen`,
  showing the detail carries a seeded reference.
- `delete` of `C2` with a row `(C1,C2,explicit)`: afterwards `show C1` → `refs` `()` (`brd:test_refs.py:98-103`).

**unit (adapter) — `tests/modules/board/adapters/test_db_ref_repo.py` (new), `test_db_issue_repo.py` (extended).**
Reason: the SQL on a real SQLite file (design l. 164); fixtures as `test_db_tag_repo.py`. `add` stores one `explicit`
row and ignores a repeat; `add` beside a `link` row keeps both; `remove` deletes only the `explicit` row and ignores an
absent one; `outgoing` orders by origin then id and resolves kind and title for a card, an issue and a document of
another project; a row to an id with no entity reads `Reference(id, None, None, origin)`; `incoming` orders by origin
then source id; deleting the source entity removes its rows (cascade); `DbIssueRepo.open` with refs stores them as
`explicit` rows, and an `open` refused mid-step (a blocks edge to an id that is no entity) stores neither issue nor refs.

**rendering — `tests/cli/commands/test_refs.py` (new), `test_issues.py`, `test_board.py` (extended).** Reason: what each
`Result` shows, `Mock(spec=BoardController)`, output only.
- Each `AddRefResult`/`RemoveRefResult` variant, JSON and pretty: `Referenced(C1, (Reference(C2,"card","B","explicit"),))`
  → `{"id": C1, "refs": [{"id": C2, "kind": "card", "title": "B", "origin": "explicit"}]}` and its `str(dict)`; a null
  entry → `"kind": null, "title": null` and `'kind': None`; `Nowhere` → `EntityNotFoundError`; `Alien` for each kind;
  `Reflexive(C1)` → `SelfReferenceError`, `{C1} can't reference itself`.
- Sent commands: `ref add A B` → `AddRef(cwd, A, B)`; `ref remove A B` → `RemoveRef(cwd, A, B)`; `issue open --title T
  --ref X --ref Y` → `OpenIssue(cwd, "T", None, (), ("X", "Y"))`. Usage errors, controller not called: `ref add`, `ref add
  A`, `ref remove A`. The row `test_issues.py:131` that expects `--ref` to be a usage error is removed.
- `issue open` `Nowhere("nope")` → `EntityNotFoundError`, `no entity with id nope`.
- Help: `ref --help` shows `Explicit references between entities.` and lists `add`, `remove` in order; each docstring,
  `SRC_ID`, `DST_ID` and their helps; `issue open --help` shows `--ref` and its help, between `--body` and `--blocks`.
- Details: the card, issue and document detail JSON answer the filled `refs`/`referenced_by` entries in key order.
- `show --pretty`: a card with outgoing `Tokenizer spike (card)` → the line `refs: Tokenizer spike (card)` after a blank
  line, after the body and before `── comments ──`; a document with an incoming issue `Q` → `referenced by: Q (issue)`,
  after `tags:` and the content; a null entry → `not-found {id}`; an id twice (explicit and link) → shown once; both
  lines present in order `refs` then `referenced by`; no references → no blank line added (existing texts unchanged).

**acceptance — `tests/acceptance/test_refs.py` (new), `test_issues.py`, `test_cards.py`, `test_documents.py`
(extended).** Reason: the commands end to end through the real wiring (design l. 165-167); each asserts the exit code
and the parsed envelope.
- `brd:test_cli_social.py:49-59`: `ref add A B` → `show A` `refs` `[{"id": B, "kind": "card", "title": "B", "origin":
  "explicit"}]`; `show B` `referenced_by[0].id == A`; `ref remove A B` → `show A` `refs` `[]`; `ref add A A` →
  `SelfReferenceError`, exit 1.
- `ref add A B` answer equals `{"id": A, "refs": [...]}`; a second `ref add A B` → the same, exit 0; `ref remove A B`
  twice → exit 0.
- scoping (`brd:test_cli.py:1238-1258`): with `away`'s card `F` and issue `FI`: `ref add F mine`, `ref remove F mine` →
  `CardNotFoundError`, foreign message ending `it belongs to project away (<id>)`; `show mine`/`show F` `refs` `[]`;
  `ref add mine FI` → `{"id": mine, "refs": [{"id": FI, "kind": "issue", "title": …, "origin": "explicit"}]}`; `show FI`
  from `home` → `referenced_by` ids `[mine]`; `issue open --title q --ref F` → `show <issue>` `refs` ids `[F]`.
- forgotten target (`brd:test_cli.py:1139-1175`, ref parts): `ref add mine theirs`, `forget` `theirs`'s project →
  `show mine` `refs` `[{"id": theirs, "kind": null, "title": null, "origin": "explicit"}]`; `show mine --human` contains
  `refs: not-found {theirs}`; `ref remove mine theirs` → `refs` `[]`; `ref add mine theirs` → `EntityNotFoundError`.
- `issue open` (`brd:test_cli_issues.py:22-31`): `--ref C --blocks C` → `blocks` `[C]`; `show C` `referenced_by[0].id`
  is the issue, status `blocked`; `--ref nope` → `EntityNotFoundError`, then `issue list` → `[]`.
- delete: `ref add A B`, `delete B` → `show A` `refs` `[]`.
- `--pretty` (`brd:test_pretty.py:25-35`): an issue `Q` opened with `--ref D` → `show D --human` contains `referenced
  by: Q (issue)`; `ref add A B --pretty` prints `{'id': '…', 'refs': [{'id': '…', 'kind': 'card', 'title': 'B',
  'origin': 'explicit'}]}`; a refusal `Error (SelfReferenceError): {A} can't reference itself`.
- usage: `ref add`, `ref add A` exit 2; `ref` alone shows the group help; outside every project `ref add`/`ref remove`
  → `ProjectNotFoundError`.

### Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all clean with this change alone.

## Error paths

| Condition | Required behaviour |
|---|---|
| outside every registered root (`ref add/remove`, `issue open --ref`) | `ProjectNotFoundError`, exit 1, nothing written |
| `SRC_ID` of no entity | `EntityNotFoundError`, `no entity with id {SRC_ID}`, exit 1 |
| `SRC_ID` of another project's entity | `<Kind>NotFoundError` by kind, foreign message, exit 1, nothing written; before any target check |
| `ref add` with a `DST_ID` of no entity (a forgotten one included) | `EntityNotFoundError`, `no entity with id {DST_ID}`, exit 1 |
| `ref add X X`, `X` own | `SelfReferenceError`, `{X} can't reference itself`, exit 1 |
| `ref add` of a row already held | ignored, exit 0 |
| `ref remove` of an absent row, of a missing/foreign/self target | no-op, exit 0, answer the current refs |
| `ref remove` where only a `link` row exists | the `link` row kept, exit 0 |
| `issue open --ref` of no entity | `EntityNotFoundError`, exit 1, no issue, ref or edge written; checked before `--blocks` |
| a target forgotten after the reference was made | entry kept with `kind`/`title` `null`; `not-found {id}` in `--pretty` |
| a write failing in the adapter | rolled back, the error propagates |
| missing `SRC_ID`/`DST_ID` | Typer usage error, exit 2, no envelope |

## Decisions recorded

- **`issue open --ref` is one atomic write** with the issue and its edges (`brd` commits the issue and then each ref;
  every ref is pre-checked and a new issue cannot reference itself, so the observable result is the same, and one step
  cannot leave an issue without its refs).
- **The adapter resolves kind and title** (a `LEFT JOIN`), so `RefRepo` answers `Reference` values and no service needs
  the graph to describe a reference.
- **Document summaries carry no reference keys**; only `show` answers them (`brd:views.py:57-77`).
- **The source is checked before the target, and the target before self**, as `brd`, so `ref add X X` reports the
  source's error first.
- **`ref remove` checks no target**, as `brd` (`refs.py:121-122`).

## Not ported, with the reason

- `brd:test_refs.py` link parts (reindex, comment links, document backup links, self-links dropped, `reindex_mentions`),
  `brd:test_pretty.py:9-14` link-title rendering: card 02.5.5.
- References in `export`/`import` (`brd:test_snapshot.py`): story 6. `prompt`/README text: story 7.

## Out of scope

- `[[links]]`: parsing, reindexing on any change, `link`-origin rows' creation, `[[..]]` rendering (02.5.5). This card
  only reads and preserves `link` rows.
- Export/import (story 6); `prompt`, the help epilog, the README and the order of the root help's commands (story 7).
- Any change to card, issue, comment, document, tag or `projects` behaviour beyond the references in their answers and
  `issue open --ref`; `terminal.py`, `main.py`, migrations, the schema, the profile, `tests/architecture/test_rules.py`,
  CI; `uv tool install`, `~/.local`, the `brd` repository.

## For the planner

Two tasks fit, each passing the gates alone: (1) the `ref` group and references in the details: `Reference`, the
details' two fields, `SelfReference`, `RefRepo` with `DbRefRepo` and `FakeRefRepo` (and the fakes' delete mirroring),
`RefService`, `AddRef`/`RemoveRef` with their results, the controller methods and constructor changes, the
`refs`/`referenced_by` filling in the card, issue and document services, `reference_dict`, the JSON and `--pretty`
rendering, `cli/commands/refs.py` and its wiring, with their use-case, adapter, rendering and acceptance tests; (2)
`issue open --ref`: `IssueRepo.open` refs in its transaction, the service check before blocks, `OpenIssue.refs`,
`Nowhere` in `OpenIssueResult`, the `--ref` option and arm, and their tests (removing `test_issues.py:131`'s row). Every
new `Result` variant has its table row in the same task (`scenario-coverage`); every new name a test reaches in the same
task (`dead-code`). The acceptance scenarios that run `issue open --ref` (the last step of "scoping", the `issue open`
bullet and the `referenced by: Q (issue)` text) belong to task 2; task 1 shows incoming references with `ref add`. Lines up to 140; no `#` comments; `xarch where` before each new file. Review Focus should weigh:
`ref add X X` for an unknown or foreign `X` (source error first, not `SelfReferenceError`); `ref remove` never touching a
`link` row, and never checking the target; a forgotten target reading `null` rather than vanishing (and `delete` making
it vanish); one id held both `explicit` and `link` (two JSON entries, one `--pretty` item); `--ref nope --blocks nope`
(refs first, nothing written).

---

# 02.5.4 board: explicit references — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add `unlit ref add|remove SRC_ID DST_ID`, `unlit issue open --ref ID`, and every card, issue and document detail's real `refs` and `referenced_by`, with their `--pretty` lines, exactly as `brd` does.

**Architecture:** A frozen value `Reference(id, kind, title, origin)` (domain) is one end of a reference. A `RefRepo` port (adapter `DbRefRepo` on the existing `refs` table, resolving the other end with `LEFT JOIN`s; fake `FakeRefRepo`, whose rows live in the `FakeCardRepo` so deletes drop them) stores and reads rows. `RefService` runs `ref add`/`ref remove` with `brd`'s check order (project → source exists → source owned → target exists → not self) through the shared rule `owned_node`. The card, issue and document services are given the `RefRepo` and fill both lists in every detail. The controller maps errors to three new `Result` variants; `unlit/cli/commands/refs.py` is the `ref` group; `board.py` gains the shared `reference_dict` and the `refs:`/`referenced by:` text. Then `IssueRepo.open` stores `--ref` rows in its transaction, checked by `IssueService.open` before `--blocks`.

**Tech Stack:** Python 3.13, Typer 0.29, SQLite (`unlit.platform.sql.client.SqliteClient`), pytest, ruff, `xarch`.

**Spec:** `docs/superpowers/specs/02-5-4-board-explicit-d5e31357.md` (prepended above).

## Global Constraints

- Gates, all clean after **every** task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Run `uv run xarch where <path>` before creating each new file (the planner ran it for every new file below; each sits in the part and tier the plan names). Services, controller, adapters, logic and domain never call `.resolve()`, `.absolute()`, `Path.cwd`; `cli/` may.
- Where a step creates a file or edits an import list, run `uv run ruff check --fix` to settle import order (isort, case-insensitive) before the gates.
- No `#` comments in `unlit/` or `tests/`. Docstrings state a contract only. No new runtime dependency. Lines at most 140 characters.
- No change to the schema, migrations, `unlit/cli/terminal.py`, `unlit/bootstrap/main.py`, the profile, `tests/architecture/test_rules.py`, CI. No loosening, no baseline. Do not push, do not run `uv tool install`, do not touch `~/.local`, do not touch `/home/mtts/Code/brd`. Never use `pkill`/`killall`; stop a stuck run with `timeout`.
- `brd`'s error class names (`ProjectNotFoundError`, `EntityNotFoundError`, `CardNotFoundError`, `IssueNotFoundError`, `DocumentNotFoundError`, `SelfReferenceError`) appear only in `cli/`. `cli/` imports `contract/`, never `domain/`.
- Exact messages:
  - `no registered project at or above {start}; run `unlit init` there`
  - `no entity with id {ID}`
  - `no {kind} with id {ID} in this project; it belongs to project {owner.name} ({owner.id})` (`foreign_message(kind, ID, owner)`, through `alien`)
  - `{SRC_ID} can't reference itself`
- A reference entry is `{"id", "kind", "title", "origin"}`, keys in that order; `kind`/`title` `null` (pretty `None`) for an id that is no entity. Outgoing: rows with `src_id = X`, `ORDER BY origin, dst_id`; incoming: rows with `dst_id = X`, `ORDER BY origin, src_id`. The same id may appear twice, once per origin.
- Check order, `ref add`: current project → source exists in any project (`EntityNotFound`) → source owned (`EntityInOtherProject`) → target exists in any project (`EntityNotFound`) → `SRC_ID == DST_ID` (`SelfReference`) → `INSERT OR IGNORE` one `explicit` row → answer `outgoing(SRC_ID)`. `ref remove`: project → source exists → source owned → delete the `explicit` row only (target never checked) → answer `outgoing(SRC_ID)`. `issue open --ref`: project → refs de-duplicated keeping order, each an entity of any project (`EntityNotFound`, first missing) → `--blocks` as today (`CardNotFound`) → one atomic write.
- Help texts, verbatim. Group: `Explicit references between entities.` (`no_args_is_help=True`), registered as `ref` after `tag`. `add`: docstring `Add an explicit reference.`; `remove`: `Remove an explicit reference ([[links]] are managed by editing text).` (Typer's rich markup renders it `Remove an explicit reference ([] are managed by editing text).`, as `--body`'s `[[links]]` already renders `[]`). Arguments `SRC_ID` help `Referencing entity id.`, `DST_ID` help `Referenced entity id.`; each command has `--pretty/--human`, help `Human-readable output.`. `issue open --ref` help `Id of a card/issue/document it references (repeatable).`, declared between `--body` and `--blocks`.
- `--pretty` text: `ref add/remove`: `str({'id': …, 'refs': [...]})`. `show` of a card, issue or document: after the header, the `blocked by:`/`blocks:`/`path:`/`tags:` lines and the body, before `── comments ──`: when any reference, a blank line, then `refs: {items}` (when outgoing), then `referenced by: {items}` (when incoming); item `{title} ({kind})` or `not-found {id}`; joined by `, `; within a line de-duplicated by id keeping the first. No references: nothing added. Refusals: `Error ({type}): {message}`, exit 1.
- A use-case table is `pytest.mark.parametrize("given, when, then", [pytest.param(..., id="...")])`; each row's `then` is a `Result` variant call, never a helper returning one (`scenario-coverage`). `brd` origins go in ids; no branches (no `if`, no `for`) in a test body; literal ids.
- `Result` variant names taken (do not reuse): the 58 in `unlit/modules/board/contract/results.py`. New: `Referenced`, `Unreferenced`, `Reflexive`.

## Review Focus

1. **`ref add X X` for an unknown or a foreign `X`** must answer `EntityNotFoundError` / `<Kind>NotFoundError` (the source's error), never `SelfReferenceError`. Pinned in Task 1 (add-table rows "unknown self", "foreign self") and Task 2 (acceptance `test_another_projects_source_is_refused_its_targets_accepted` runs `ref add F F`; `test_an_unknown_source_is_no_entity_before_any_other_check` runs `ref add nope nope`).
2. **`ref remove` never touches a `link` row and never checks the target** (missing, foreign, forgotten or the source itself). Pinned in Task 1 (remove-table rows "a link row for the pair is kept", "only a link row", "an unknown target", "the source itself"; adapter `test_remove_deletes_only_the_explicit_row`) and Task 2 (acceptance `test_a_link_row_is_kept_by_ref_remove_and_shown_once_in_text`, `test_ref_remove_checks_no_target`).
3. **A forgotten target reads `kind`/`title` `null` rather than vanishing; a deleted one vanishes.** Pinned in Task 1 (adapter `test_a_target_that_is_no_entity_reads_none`, delete tests in `test_delete_card.py`) and Task 2 (acceptance `test_a_forgotten_target_reads_null_until_removed`, `test_deleting_either_end_removes_the_reference`).
4. **One id held both `explicit` and `link`** gives two JSON entries and one `--pretty` item. Pinned in Task 1 (add-table row "keeps a link row beside it", show row of `C1`) and Task 2 (rendering row "an id held twice is shown once", acceptance `test_a_link_row_is_kept_by_ref_remove_and_shown_once_in_text`).
5. **`issue open --ref nope --blocks nope`** answers `EntityNotFoundError` (refs first) and writes no issue, ref or edge. Pinned in Task 3 (open-table row "refs are checked before blocks", standalone `test_a_refused_ref_writes_no_issue_and_no_reference`, adapter `test_open_refused_mid_step_stores_neither_the_issue_nor_its_refs`, acceptance `test_issue_open_with_an_unknown_ref_is_refused_and_writes_nothing`).

---

## File map

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/board/domain/published.py` | 1 | `Reference`; `refs`/`referenced_by` on `CardDetail`, `IssueDetail`, `DocumentDetail` |
| `unlit/modules/board/domain/errors.py` | 1 | `SelfReference` |
| `unlit/modules/board/application/ports/ref_repo.py` (new) | 1 | `RefRepo` |
| `unlit/modules/board/application/ports/issue_repo.py` | 3 | `open(..., refs=())` |
| `unlit/modules/board/adapters/db_ref_repo.py` (new) | 1 | `DbRefRepo` |
| `unlit/modules/board/adapters/db_issue_repo.py` | 3 | ref rows inside `open`'s transaction |
| `unlit/modules/board/application/services/ref_service.py` (new) | 1 | `RefService` |
| `unlit/modules/board/application/services/card_service.py`, `issue_service.py`, `document_service.py` | 1, 3 | given the `RefRepo`, fill both lists (1); `IssueService.open(..., refs)` (3) |
| `unlit/modules/board/contract/commands.py`, `results.py`, `__init__.py` | 1, 3 | `AddRef`, `RemoveRef`, three variants, two unions, `Reference` re-exported (1); `OpenIssue.refs`, `Nowhere` in `OpenIssueResult` (3) |
| `unlit/modules/board/application/controller.py` | 1, 3 | constructor, `add_ref`, `remove_ref` (1); `open_issue` passes refs, maps `EntityNotFound` (3) |
| `unlit/bootstrap/app.py` | 1, 2 | one `DbRefRepo` wired into four services (1); `ref` group (2) |
| `unlit/cli/commands/board.py` | 2 | `reference_dict`, filled lists in the three details, `refs:`/`referenced by:` lines |
| `unlit/cli/commands/refs.py` (new) | 2 | the `ref` group |
| `unlit/cli/commands/issues.py` | 3 | `--ref`, the `Nowhere` arm |
| `tests/fakes/fake_card_repo.py` | 1 | holds the ref rows; `delete`/`drop` remove them |
| `tests/fakes/fake_ref_repo.py` (new) | 1 | `FakeRefRepo` |
| `tests/fakes/fake_issue_repo.py` | 3 | `open(..., refs=())` |
| `tests/modules/board/application/helpers.py` | 1 | `wired(refs=...)`, `Wired.refs` |
| `tests/modules/board/builders.py` | 1 | `refs`/`referenced_by` on `a_detail`, `an_issue_detail`, `a_doc_detail` |
| `tests/modules/board/domain/test_published.py` | 1 | field lists |
| `tests/modules/board/adapters/test_db_ref_repo.py` (new) | 1 | the SQL |
| `tests/modules/board/adapters/test_db_issue_repo.py` | 3 | refs in `open` |
| `tests/modules/board/application/test_add_ref.py`, `test_remove_ref.py` (new) | 1 | the two `Result` tables |
| `tests/modules/board/application/test_show_card.py`, `test_delete_card.py`, `test_add_card.py`, `test_list_cards.py`, `test_update_card.py`, `test_block_card.py`, `test_unblock_card.py`, `test_next_cards.py`, `test_list_issues.py`, `test_update_issue.py`, `test_close_issue.py`, `test_reopen_issue.py` | 1 | references in every detail |
| `tests/modules/board/application/test_open_issue.py` | 3 | `--ref` rows |
| `tests/cli/conftest.py` | 2 | `ref` group registered |
| `tests/cli/commands/test_refs.py` (new) | 2 | rendering of the `ref` group |
| `tests/cli/commands/test_board.py` | 2 | references in details and `show --pretty` |
| `tests/cli/commands/test_issues.py` | 2, 3 | issue detail references (2); `--ref` sent, `Nowhere`, help (3) |
| `tests/acceptance/test_refs.py` (new) | 2 | end to end, the `ref` group, `show`, `delete`, `forget` |
| `tests/acceptance/test_issues.py` | 3 | end to end, `issue open --ref` |

---

### Task 1: References in the board module — `Reference`, `RefRepo`, `RefService`, both use cases, every detail filled

**Files:**
- Modify: `unlit/modules/board/domain/published.py` (insert `Reference` after `Comment`, lines 41-50; `CardDetail` lines 53-64; `IssueDetail` lines 100-108; `DocumentDetail` lines 127-137)
- Modify: `unlit/modules/board/domain/errors.py` (append after `InvalidTag`, lines 199-202)
- Create: `unlit/modules/board/application/ports/ref_repo.py`
- Create: `unlit/modules/board/adapters/db_ref_repo.py`
- Create: `unlit/modules/board/application/services/ref_service.py`
- Modify: `unlit/modules/board/application/services/card_service.py` (imports; `__init__` lines 36-44; `_detail` lines 169-171)
- Modify: `unlit/modules/board/application/services/issue_service.py` (imports; `__init__` lines 17-24; `_detail` lines 93-94)
- Modify: `unlit/modules/board/application/services/document_service.py` (imports; `__init__` lines 35-44; lines 57, 96, 151; a new `_detail`)
- Modify: `unlit/modules/board/contract/commands.py` (append), `unlit/modules/board/contract/results.py` (import line 3; variants after `Malformed`, line 306-307; unions at the end), `unlit/modules/board/contract/__init__.py`
- Modify: `unlit/modules/board/application/controller.py` (imports; `__init__` lines 153-159; two methods appended)
- Modify: `unlit/bootstrap/app.py` (imports; lines 61-70 of `build_app`)
- Modify: `tests/fakes/fake_card_repo.py` (`__init__`, `delete`, `drop`)
- Create: `tests/fakes/fake_ref_repo.py`
- Modify: `tests/modules/board/application/helpers.py` (whole file shown)
- Modify: `tests/modules/board/builders.py` (import; `a_detail` lines 68-71; `an_issue_detail` lines 100-102; `a_doc_detail` lines 116-118)
- Modify: `tests/modules/board/domain/test_published.py`
- Create: `tests/modules/board/adapters/test_db_ref_repo.py`
- Create: `tests/modules/board/application/test_add_ref.py`, `test_remove_ref.py`
- Modify: `tests/modules/board/application/test_show_card.py`, `test_delete_card.py`, `test_add_card.py`, `test_list_cards.py`, `test_update_card.py`, `test_block_card.py`, `test_unblock_card.py`, `test_next_cards.py`, `test_list_issues.py`, `test_update_issue.py`, `test_close_issue.py`, `test_reopen_issue.py`

**Interfaces:**
- Consumes (existing): `CardRepo.graph() -> Mapping[str, Node]`; `Node(kind, title, owner, status, parent_id=None, blocked_by=())`; `owned_node(entity_id: str, project: Owner, graph: Mapping[str, Node]) -> Node` (raises `EntityNotFound(entity_id)`, `EntityInOtherProject(entity_id, kind, owner)`); `required_project(start: str, found: Owner | None) -> Owner` (raises `NoCurrentProject(start)`); `CurrentProject.at(cwd) -> Owner | None`; `SqliteClient.connect()`; `DbCardRepo(client).add/delete`, `DbIssueRepo(client).open`, `DbDocumentRepo(client).add`; results `Outside(start)`, `Nowhere(entity_id)`, `Alien(entity_id, kind, owner)`; builders `HOME`, `AWAY`, `ROOT` (`/r/home`), `AWAY_ROOT`, `AN_ID`, `C1_ID`, `C2_ID`, `F1_ID`, `I1_ID`, `IA_ID`, `D1_ID`, `DA_ID`, `GHOST` (`6a6a…`, which sorts before every `9…`, `c…` and `d…` id), `a_card`, `an_issue_value`, `a_doc`, `a_detail`, `an_issue_detail`, `a_doc_detail`.
- Produces:
  - `Reference(id: str, kind: str | None, title: str | None, origin: str)` frozen dataclass in `domain/published.py`, re-exported by `contract`.
  - `CardDetail.refs`, `CardDetail.referenced_by`, `IssueDetail.refs`, `IssueDetail.referenced_by`, `DocumentDetail.refs`, `DocumentDetail.referenced_by`: each `tuple[Reference, ...] = ()`, last, in that order.
  - `SelfReference(entity_id: str)` (`.entity_id`).
  - `RefRepo` Protocol: `add(src_id: str, dst_id: str) -> None`; `remove(src_id: str, dst_id: str) -> None`; `outgoing(entity_id: str) -> tuple[Reference, ...]`; `incoming(entity_id: str) -> tuple[Reference, ...]`.
  - `DbRefRepo(client: SqliteClient)`; `FakeRefRepo(cards: FakeCardRepo, refs: Iterable[tuple[str, str, str]] = ())` with a read-only property `stored -> set[tuple[str, str, str]]`; `FakeCardRepo.refs: set[tuple[str, str, str]]` (public; `FakeIssueRepo` writes it in Task 3).
  - `RefService(refs: RefRepo, cards: CardRepo, current: CurrentProject)`: `add(cwd: Path, src_id: str, dst_id: str) -> tuple[Reference, ...]`, `remove(cwd: Path, src_id: str, dst_id: str) -> tuple[Reference, ...]`.
  - Constructors gain a last parameter: `CardService(..., documents: DocumentService, refs: RefRepo)`, `IssueService(..., comments: CommentRepo, refs: RefRepo)`, `DocumentService(..., cards: CardRepo, tags: TagRepo, refs: RefRepo)`, `BoardController(service, issues, comments, documents, tags, refs: RefService)`.
  - Commands `AddRef(cwd: Path, src_id: str, dst_id: str)`, `RemoveRef(cwd: Path, src_id: str, dst_id: str)`.
  - Results `Referenced(entity_id: str, refs: tuple[Reference, ...])`, `Unreferenced(entity_id: str, refs: tuple[Reference, ...])`, `Reflexive(entity_id: str)`; `AddRefResult = Referenced | Outside | Nowhere | Alien | Reflexive`; `RemoveRefResult = Unreferenced | Outside | Nowhere | Alien`.
  - `BoardController.add_ref(cmd: AddRef) -> AddRefResult`; `remove_ref(cmd: RemoveRef) -> RemoveRefResult`.
  - Test helper `wired(..., refs: Iterable[tuple[str, str, str]] = ())`; `Wired.refs: FakeRefRepo`. Builders `a_detail(..., refs=(), referenced_by=())`, `an_issue_detail(..., refs=(), referenced_by=())`, `a_doc_detail(..., refs=(), referenced_by=())`.

- [ ] **Step 1: Write the failing domain test**

In `tests/modules/board/domain/test_published.py`, add `Reference` to the import list (between `Owner,` and `TagCount,`), and replace these three tests:

```python
def test_a_card_detail_is_the_card_its_children_its_owner_its_derived_status_its_blockers_and_its_comments():
    assert [field.name for field in fields(CardDetail)] == ["card", "children", "owner", "status", "blockers", "comments"]


def test_an_issue_detail_is_the_issue_its_owner_the_cards_it_blocks_and_its_comments():
    assert [field.name for field in fields(IssueDetail)] == ["issue", "owner", "blocks", "comments"]
```

```python
def test_a_document_detail_is_the_document_its_state_its_content_its_owner_and_its_tags():
    assert [field.name for field in fields(DocumentDetail)] == ["document", "state", "content", "owner", "tags"]
```

with:

```python
def test_a_card_detail_is_the_card_its_children_owner_status_blockers_comments_and_references():
    names = [field.name for field in fields(CardDetail)]
    assert names == ["card", "children", "owner", "status", "blockers", "comments", "refs", "referenced_by"]


def test_an_issue_detail_is_the_issue_its_owner_the_cards_it_blocks_its_comments_and_references():
    assert [field.name for field in fields(IssueDetail)] == ["issue", "owner", "blocks", "comments", "refs", "referenced_by"]
```

```python
def test_a_document_detail_is_the_document_its_state_content_owner_tags_and_references():
    names = [field.name for field in fields(DocumentDetail)]
    assert names == ["document", "state", "content", "owner", "tags", "refs", "referenced_by"]
```

Then append at the end of the file:

```python
def test_a_reference_names_its_fields_in_this_order():
    assert [field.name for field in fields(Reference)] == ["id", "kind", "title", "origin"]


def test_a_detail_built_without_references_has_none():
    card = Card("c", "t", None, "todo", None, "s", "s")
    issue = Issue("i", "t", None, "open", None, "s", "s")
    document = Document("d", "t", "a.md", "a", "h", "s", "s")
    owner = Owner("p", "n")
    details = (CardDetail(card, (), owner, "todo", ()), IssueDetail(issue, owner, ()), DocumentDetail(document, "ok", None, owner))
    assert [(detail.refs, detail.referenced_by) for detail in details] == [((), ())] * 3
```

- [ ] **Step 2: Run it to verify it fails**

Run: `uv run pytest tests/modules/board/domain/test_published.py -q`
Expected: FAIL — `ImportError: cannot import name 'Reference'`.

- [ ] **Step 3: Write the domain**

In `unlit/modules/board/domain/published.py`, insert after the `Comment` class (after line 50) and before `CardDetail`:

```python
@dataclass(frozen=True)
class Reference:
    """One entry of a detail's `refs` or `referenced_by`: the other entity's id, its kind (`card`, `issue` or
    `document`) and its title, whichever project owns it, both `None` when that id is no entity (its project was
    forgotten), and the reference's origin, `explicit` or `link`."""

    id: str
    kind: str | None
    title: str | None
    origin: str
```

Replace `CardDetail` (lines 53-64) with:

```python
@dataclass(frozen=True)
class CardDetail:
    """What the card commands answer: the card as stored, the ids of its children oldest first, the project that owns
    it, its derived status (a stored `todo` reads `blocked` while held back), its blockers, ascending by id, its
    comments, oldest first, the references it makes (`refs`) and those made to it from any project (`referenced_by`),
    each `explicit` before `link`, then ascending by the other end's id."""

    card: Card
    children: tuple[str, ...]
    owner: Owner
    status: str
    blockers: tuple[Blocker, ...]
    comments: tuple[Comment, ...] = ()
    refs: tuple[Reference, ...] = ()
    referenced_by: tuple[Reference, ...] = ()
```

Replace `IssueDetail` (lines 100-108) with:

```python
@dataclass(frozen=True)
class IssueDetail:
    """What the issue commands answer: the issue as stored, the project that owns it, the cards it blocks, ascending by
    card id, its comments, oldest first, the references it makes (`refs`) and those made to it from any project
    (`referenced_by`), each `explicit` before `link`, then ascending by the other end's id."""

    issue: Issue
    owner: Owner
    blocks: tuple[BlockedCard, ...]
    comments: tuple[Comment, ...] = ()
    refs: tuple[Reference, ...] = ()
    referenced_by: tuple[Reference, ...] = ()
```

Replace `DocumentDetail` (lines 127-137) with:

```python
@dataclass(frozen=True)
class DocumentDetail:
    """What the document commands answer: the document as stored once synced, its state (`ok`, `updated`, `missing` or
    `lost`), its text (the source's, the backup's when the source is gone, `None` when both are), the project that
    owns it, its tags, ascending, the references it makes (`refs`) and those made to it from any project
    (`referenced_by`), each `explicit` before `link`, then ascending by the other end's id."""

    document: Document
    state: str
    content: str | None
    owner: Owner
    tags: tuple[str, ...] = ()
    refs: tuple[Reference, ...] = ()
    referenced_by: tuple[Reference, ...] = ()
```

Append to `unlit/modules/board/domain/errors.py`:

```python


class SelfReference(Exception):
    def __init__(self, entity_id: str) -> None:
        super().__init__(entity_id)
        self.entity_id = entity_id
```

- [ ] **Step 4: Run the domain test to verify it passes**

Run: `uv run pytest tests/modules/board/domain/test_published.py -q`
Expected: PASS.

- [ ] **Step 5: Write the failing adapter test**

Run `uv run xarch where tests/modules/board/adapters/test_db_ref_repo.py` (unit tier, mirrors `adapters/`). Create `tests/modules/board/adapters/test_db_ref_repo.py`:

```python
import sqlite3
from pathlib import Path

import pytest

from unlit.modules.board.adapters.db_card_repo import DbCardRepo
from unlit.modules.board.adapters.db_document_repo import DbDocumentRepo
from unlit.modules.board.adapters.db_issue_repo import DbIssueRepo
from unlit.modules.board.adapters.db_ref_repo import DbRefRepo
from unlit.modules.board.domain.published import Card, Document, Issue, Owner, Reference
from unlit.platform.sql.client import Migration, SqliteClient
from unlit.platform.sql.tables.blocked_by import BLOCKED_BY
from unlit.platform.sql.tables.cards import CARDS
from unlit.platform.sql.tables.comments import COMMENTS
from unlit.platform.sql.tables.documents import DOCUMENTS
from unlit.platform.sql.tables.entities import ENTITIES
from unlit.platform.sql.tables.issues import ISSUES
from unlit.platform.sql.tables.projects import PROJECTS
from unlit.platform.sql.tables.refs import REFS
from unlit.platform.sql.tables.tags import TAGS

HOME = Owner(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", name="home")
AWAY = Owner(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away")
STAMP = "2026-11-28T20:10:15.123456+00:00"
GHOST = "6a6a6a6a-6a6a-4a6a-8a6a-6a6a6a6a6a6a"
C1 = Card(id="c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1", title="First", description=None, status="todo", parent_id=None,
          created_at=STAMP, updated_at=STAMP)
C2 = Card(id="c2c2c2c2-c2c2-4c2c-8c2c-c2c2c2c2c2c2", title="Second", description=None, status="todo", parent_id=None,
          created_at=STAMP, updated_at=STAMP)
IA = Issue(id="9a9a9a9a-9a9a-49a9-89a9-9a9a9a9a9a9a", title="Far issue", body=None, status="open", close_reason=None,
           created_at=STAMP, updated_at=STAMP)
DA = Document(id="dadadada-dada-4ada-8ada-dadadadadada", title="Far notes", source_path="docs/far.md", stem="far", content_hash="h",
              created_at=STAMP, updated_at=STAMP)
TO_C2 = Reference(C2.id, "card", "Second", "explicit")


def _plain(path: Path, sql: str, *parameters: object) -> list[tuple]:
    connection = sqlite3.connect(path)
    try:
        rows = connection.execute(sql, parameters).fetchall()
        connection.commit()
        return rows
    finally:
        connection.close()


def _rows(path: Path) -> list[tuple]:
    return _plain(path, "SELECT src_id, dst_id, origin FROM refs ORDER BY src_id, dst_id, origin")


def _link(path: Path, src_id: str, dst_id: str) -> None:
    _plain(path, "INSERT INTO refs (src_id, dst_id, origin) VALUES (?, ?, 'link')", src_id, dst_id)


@pytest.fixture
def path(tmp_path: Path) -> Path:
    return tmp_path / "unlit.db"


@pytest.fixture
def client(path: Path) -> SqliteClient:
    client = SqliteClient(path, (Migration(1, (*PROJECTS, *ENTITIES, *CARDS, *ISSUES, *DOCUMENTS, *BLOCKED_BY, *REFS, *COMMENTS,
                                               *TAGS)),))
    with client.connect() as connection:
        connection.executemany(
            "INSERT INTO projects (id, name, root_path, created_at) VALUES (?, ?, ?, '2026-01-02T03:04:05+00:00')",
            [(HOME.id, HOME.name, "/r/home"), (AWAY.id, AWAY.name, "/r/away")],
        )
        connection.commit()
    cards = DbCardRepo(client)
    cards.add(HOME.id, C1)
    cards.add(HOME.id, C2)
    DbIssueRepo(client).open(AWAY.id, IA)
    DbDocumentRepo(client).add(AWAY.id, DA)
    return client


@pytest.fixture
def repo(client: SqliteClient) -> DbRefRepo:
    return DbRefRepo(client)


def test_add_stores_one_explicit_row_and_a_repeat_is_ignored(repo: DbRefRepo, path: Path):
    repo.add(C1.id, C2.id)
    repo.add(C1.id, C2.id)
    assert _rows(path) == [(C1.id, C2.id, "explicit")]


def test_add_beside_a_link_row_keeps_both(repo: DbRefRepo, path: Path):
    _link(path, C1.id, C2.id)
    repo.add(C1.id, C2.id)
    assert _rows(path) == [(C1.id, C2.id, "explicit"), (C1.id, C2.id, "link")]


def test_add_from_an_id_that_is_no_entity_raises_stores_nothing_and_leaves_no_lock(repo: DbRefRepo, path: Path):
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        repo.add(GHOST, C1.id)
    repo.add(C1.id, GHOST)
    assert _rows(path) == [(C1.id, GHOST, "explicit")]


def test_remove_deletes_only_the_explicit_row(repo: DbRefRepo, path: Path):
    _link(path, C1.id, C2.id)
    repo.add(C1.id, C2.id)
    repo.remove(C1.id, C2.id)
    repo.remove(C1.id, C2.id)
    repo.remove(C2.id, C1.id)
    assert _rows(path) == [(C1.id, C2.id, "link")]


def test_outgoing_is_explicit_then_link_by_target_id_each_described_whichever_project_owns_it(repo: DbRefRepo, path: Path):
    _link(path, C1.id, C2.id)
    repo.add(C1.id, DA.id)
    repo.add(C1.id, C2.id)
    repo.add(C1.id, IA.id)
    assert repo.outgoing(C1.id) == (Reference(IA.id, "issue", "Far issue", "explicit"), TO_C2,
                                    Reference(DA.id, "document", "Far notes", "explicit"), Reference(C2.id, "card", "Second", "link"))


def test_a_target_that_is_no_entity_reads_none(repo: DbRefRepo):
    repo.add(C1.id, GHOST)
    repo.add(C1.id, C2.id)
    assert repo.outgoing(C1.id) == (Reference(GHOST, None, None, "explicit"), TO_C2)


def test_incoming_is_explicit_then_link_by_source_id_each_describing_the_source(repo: DbRefRepo, path: Path):
    _link(path, C2.id, C1.id)
    repo.add(DA.id, C1.id)
    repo.add(IA.id, C1.id)
    assert repo.incoming(C1.id) == (Reference(IA.id, "issue", "Far issue", "explicit"),
                                    Reference(DA.id, "document", "Far notes", "explicit"), Reference(C2.id, "card", "Second", "link"))


def test_an_entity_without_references_and_an_unknown_id_have_none(repo: DbRefRepo):
    repo.add(C2.id, IA.id)
    assert (repo.outgoing(C1.id), repo.incoming(C1.id), repo.outgoing(GHOST), repo.incoming(GHOST)) == ((), (), (), ())


def test_a_deleted_source_takes_its_rows_with_it(repo: DbRefRepo, client: SqliteClient, path: Path):
    repo.add(C2.id, C1.id)
    repo.add(C2.id, GHOST)
    DbCardRepo(client).delete([C2.id])
    assert (_rows(path), repo.incoming(C1.id)) == ([], ())
```

- [ ] **Step 6: Run it to verify it fails**

Run: `uv run pytest tests/modules/board/adapters/test_db_ref_repo.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'unlit.modules.board.adapters.db_ref_repo'`.

- [ ] **Step 7: Write the port and the adapter**

Run `uv run xarch where unlit/modules/board/application/ports/ref_repo.py`. Create it:

```python
from typing import Protocol

from unlit.modules.board.domain.published import Reference


class RefRepo(Protocol):
    def add(self, src_id: str, dst_id: str) -> None:
        """Store the `explicit` reference from the entity whose id is `src_id` to `dst_id`, an id of any project or of
        none, in one atomic step; a pair already held `explicit` is kept once, and a `link` one for the same pair is
        kept beside it. A `src_id` that is no entity stores nothing and raises."""
        ...

    def remove(self, src_id: str, dst_id: str) -> None:
        """Delete the `explicit` reference from `src_id` to `dst_id` when it is stored, in one atomic step; a `link`
        one is never deleted, and nothing happens otherwise."""
        ...

    def outgoing(self, entity_id: str) -> tuple[Reference, ...]:
        """The references the entity whose id is `entity_id` makes, every `explicit` one before every `link` one, then
        ascending by the target's id, each describing the target whichever project owns it, with `None` kind and title
        for an id that is no entity; `()` when there are none. Reads only."""
        ...

    def incoming(self, entity_id: str) -> tuple[Reference, ...]:
        """The references made to `entity_id` from any project, every `explicit` one before every `link` one, then
        ascending by the source's id, each describing the source; `()` when there are none. Reads only."""
        ...
```

Run `uv run xarch where unlit/modules/board/adapters/db_ref_repo.py`. Create it:

```python
from unlit.modules.board.domain.published import Reference
from unlit.platform.sql.client import SqliteClient

_ADD = "INSERT OR IGNORE INTO refs (src_id, dst_id, origin) VALUES (?, ?, 'explicit')"
_REMOVE = "DELETE FROM refs WHERE src_id = ? AND dst_id = ? AND origin = 'explicit'"
_ENDS = (
    "SELECT refs.{end} AS id, entities.kind AS kind, COALESCE(cards.title, issues.title, documents.title) AS title, "
    "refs.origin AS origin FROM refs LEFT JOIN entities ON entities.id = refs.{end} "
    "LEFT JOIN cards ON cards.id = refs.{end} LEFT JOIN issues ON issues.id = refs.{end} "
    "LEFT JOIN documents ON documents.id = refs.{end} WHERE refs.{start} = ? ORDER BY refs.origin, refs.{end}"
)
_OUTGOING = _ENDS.format(start="src_id", end="dst_id")
_INCOMING = _ENDS.format(start="dst_id", end="src_id")


class DbRefRepo:
    def __init__(self, client: SqliteClient) -> None:
        self._client = client

    def add(self, src_id: str, dst_id: str) -> None:
        self._write(_ADD, src_id, dst_id)

    def remove(self, src_id: str, dst_id: str) -> None:
        self._write(_REMOVE, src_id, dst_id)

    def outgoing(self, entity_id: str) -> tuple[Reference, ...]:
        return self._ends(_OUTGOING, entity_id)

    def incoming(self, entity_id: str) -> tuple[Reference, ...]:
        return self._ends(_INCOMING, entity_id)

    def _ends(self, sql: str, entity_id: str) -> tuple[Reference, ...]:
        with self._client.connect() as connection:
            rows = connection.execute(sql, (entity_id,)).fetchall()
        return tuple(Reference(id=row["id"], kind=row["kind"], title=row["title"], origin=row["origin"]) for row in rows)

    def _write(self, statement: str, src_id: str, dst_id: str) -> None:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                connection.execute(statement, (src_id, dst_id))
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
```

- [ ] **Step 8: Run the adapter test to verify it passes**

Run: `uv run pytest tests/modules/board/adapters/test_db_ref_repo.py -q`
Expected: PASS (9 tests).

- [ ] **Step 9: Make the fakes hold references**

In `tests/fakes/fake_card_repo.py`, in `__init__`, after the line `self._others = {entity_id: ... in others}` (line 19) add:

```python
        self.refs: set[tuple[str, str, str]] = set()
```

Replace `delete` (lines 57-60) with:

```python
    def delete(self, card_ids: Sequence[str]) -> None:
        for card_id in card_ids:
            if self._cards.pop(card_id, None) is not None:
                self._edges = [edge for edge in self._edges if card_id not in edge]
                self.refs = {row for row in self.refs if card_id not in row[:2]}
```

Replace `drop` (lines 81-83) with:

```python
    def drop(self, entity_id: str) -> None:
        self._others.pop(entity_id, None)
        self._edges = [edge for edge in self._edges if entity_id not in edge]
        self.refs = {row for row in self.refs if entity_id not in row[:2]}
```

Create `tests/fakes/fake_ref_repo.py`:

```python
from collections.abc import Iterable, Mapping

from tests.fakes.fake_card_repo import FakeCardRepo
from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Reference


class FakeRefRepo:
    def __init__(self, cards: FakeCardRepo, refs: Iterable[tuple[str, str, str]] = ()) -> None:
        self._cards = cards
        cards.refs |= set(refs)

    @property
    def stored(self) -> set[tuple[str, str, str]]:
        """Every `(src_id, dst_id, origin)` row held, as the `refs` table holds them."""
        return self._cards.refs

    def add(self, src_id: str, dst_id: str) -> None:
        self._cards.refs.add((src_id, dst_id, "explicit"))

    def remove(self, src_id: str, dst_id: str) -> None:
        self._cards.refs.discard((src_id, dst_id, "explicit"))

    def outgoing(self, entity_id: str) -> tuple[Reference, ...]:
        ends = sorted((origin, dst_id) for src_id, dst_id, origin in self._cards.refs if src_id == entity_id)
        graph = self._cards.graph()
        return tuple(_reference(graph, other_id, origin) for origin, other_id in ends)

    def incoming(self, entity_id: str) -> tuple[Reference, ...]:
        ends = sorted((origin, src_id) for src_id, dst_id, origin in self._cards.refs if dst_id == entity_id)
        graph = self._cards.graph()
        return tuple(_reference(graph, other_id, origin) for origin, other_id in ends)


def _reference(graph: Mapping[str, Node], entity_id: str, origin: str) -> Reference:
    node = graph.get(entity_id)
    return Reference(entity_id, None, None, origin) if node is None else Reference(entity_id, node.kind, node.title, origin)
```

In `tests/modules/board/builders.py`, add `Reference,` to the `published` import list (after `Owner,`), and replace the three builders:

```python
def a_detail(card: Card, children: tuple[str, ...] = (), owner: Owner = HOME, status: str | None = None,
             blockers: tuple[Blocker, ...] = (), comments: tuple[Comment, ...] = (), refs: tuple[Reference, ...] = (),
             referenced_by: tuple[Reference, ...] = ()) -> CardDetail:
    return CardDetail(card=card, children=children, owner=owner, status=card.status if status is None else status,
                      blockers=blockers, comments=comments, refs=refs, referenced_by=referenced_by)
```

```python
def an_issue_detail(issue: Issue, owner: Owner = HOME, blocks: tuple[BlockedCard, ...] = (), comments: tuple[Comment, ...] = (),
                    refs: tuple[Reference, ...] = (), referenced_by: tuple[Reference, ...] = ()) -> IssueDetail:
    return IssueDetail(issue=issue, owner=owner, blocks=blocks, comments=comments, refs=refs, referenced_by=referenced_by)
```

```python
def a_doc_detail(document: Document, state: str = "ok", content: str | None = "# Notes\n", owner: Owner = HOME,
                 tags: tuple[str, ...] = (), refs: tuple[Reference, ...] = (),
                 referenced_by: tuple[Reference, ...] = ()) -> DocumentDetail:
    return DocumentDetail(document=document, state=state, content=content, owner=owner, tags=tags, refs=refs,
                          referenced_by=referenced_by)
```

Replace `tests/modules/board/application/helpers.py` whole with:

```python
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from uuid import UUID

from tests.fakes.fake_card_repo import FakeCardRepo
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_comment_repo import FakeCommentRepo
from tests.fakes.fake_current_project import FakeCurrentProject
from tests.fakes.fake_document_backups import FakeDocumentBackups
from tests.fakes.fake_document_repo import FakeDocumentRepo
from tests.fakes.fake_id_source import FakeIdSource
from tests.fakes.fake_issue_repo import FakeIssueRepo
from tests.fakes.fake_ref_repo import FakeRefRepo
from tests.fakes.fake_source_files import FakeSourceFiles
from tests.fakes.fake_tag_repo import FakeTagRepo
from tests.modules.board.builders import AN_ID, AWAY, AWAY_ROOT, HOME, NOW, ROOT
from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.application.services.card_service import CardService
from unlit.modules.board.application.services.comment_service import CommentService
from unlit.modules.board.application.services.document_service import DocumentService
from unlit.modules.board.application.services.issue_service import IssueService
from unlit.modules.board.application.services.ref_service import RefService
from unlit.modules.board.application.services.tag_service import TagService
from unlit.modules.board.domain.published import Card, Comment, Document, Issue, Owner

ROOTS = {HOME.id: ROOT, AWAY.id: AWAY_ROOT}


@dataclass(frozen=True)
class Wired:
    """A controller over fakes, with the fakes a test reads after the call."""

    board: BoardController
    documents: FakeDocumentRepo
    sources: FakeSourceFiles
    backups: FakeDocumentBackups
    tags: FakeTagRepo
    refs: FakeRefRepo


def wired(
    owners: Iterable[Owner] = (HOME, AWAY),
    cards: Iterable[tuple[str, Card]] = (),
    current: Owner | None = HOME,
    now: datetime = NOW,
    ids: tuple[UUID, ...] = (AN_ID,),
    edges: Iterable[tuple[str, str]] = (),
    others: Iterable[tuple[str, str, str, str, str | None]] = (),
    issues: Iterable[tuple[str, Issue]] = (),
    comments: Iterable[Comment] = (),
    author: str | None = "alice",
    documents: Iterable[tuple[str, Document]] = (),
    sources: Mapping[Path, bytes] = {},
    links: Mapping[Path, Path] = {},
    backups: Mapping[str, bytes] = {},
    roots: Mapping[str, Path] = ROOTS,
    tags: Iterable[tuple[str, str]] = (),
    refs: Iterable[tuple[str, str, str]] = (),
) -> Wired:
    repo = FakeCardRepo(owners, cards, edges, others)
    project, clock, source = FakeCurrentProject(current, roots), FakeClock(now), FakeIdSource(*ids)
    notes = FakeCommentRepo(comments)
    papers, files, kept = FakeDocumentRepo(repo, documents), FakeSourceFiles(sources, links), FakeDocumentBackups(backups)
    labels, references = FakeTagRepo(repo, tags), FakeRefRepo(repo, refs)
    issue_service = IssueService(FakeIssueRepo(repo, issues), repo, project, clock, source, notes, references)
    comment_service = CommentService(notes, repo, project, clock, source, author)
    document_service = DocumentService(papers, files, kept, project, clock, source, repo, labels, references)
    card_service = CardService(repo, project, clock, source, issue_service, notes, document_service, references)
    tag_service = TagService(labels, repo, project)
    board = BoardController(card_service, issue_service, comment_service, document_service, tag_service,
                            RefService(references, repo, project))
    return Wired(board, papers, files, kept, labels, references)


def controller(**given) -> BoardController:
    """The controller of `wired(**given)`, for a test that reads only the `Result`."""
    return wired(**given).board
```

- [ ] **Step 10: Write the failing use-case tests**

Run `uv run xarch where tests/modules/board/application/test_add_ref.py` (integration tier). Create `tests/modules/board/application/test_add_ref.py`:

```python
"""Use case: add an explicit reference from an entity of the current project to an entity of any project."""
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller, wired
from tests.modules.board.builders import AWAY, C1_ID, C2_ID, D1_ID, DA_ID, F1_ID, GHOST, HOME, IA_ID, ROOT, a_card, an_issue_value
from unlit.modules.board.contract import AddRef, Alien, Nowhere, Outside, Reference, Referenced, Reflexive

ELSEWHERE = Path("/elsewhere")
C1 = a_card(id=C1_ID, title="A")
C2 = a_card(id=C2_ID, title="B")
CA = a_card(id=F1_ID, title="Far")
D1 = (HOME.id, D1_ID, "document", "Notes", None)
DA = (AWAY.id, DA_ID, "document", "Far notes", None)
IA = an_issue_value(id=IA_ID, title="Far issue")
MINE = {"cards": ((HOME.id, C1), (HOME.id, C2))}
WITH_FAR = {"cards": ((HOME.id, C1), (AWAY.id, CA)), "others": (DA,), "issues": ((AWAY.id, IA),)}
TO_C2 = Reference(C2_ID, "card", "B", "explicit")


@pytest.mark.parametrize("given, when, then", [
    pytest.param(MINE, AddRef(ROOT, C1_ID, C2_ID), Referenced(C1_ID, (TO_C2,)), id="adds (brd test_cli_social.py:49)"),
    pytest.param({**MINE, "refs": ((C1_ID, C2_ID, "explicit"),)}, AddRef(ROOT, C1_ID, C2_ID), Referenced(C1_ID, (TO_C2,)),
                 id="a repeat is ignored (brd test_refs.py:122)"),
    pytest.param({**MINE, "refs": ((C1_ID, C2_ID, "link"),)}, AddRef(ROOT, C1_ID, C2_ID),
                 Referenced(C1_ID, (TO_C2, Reference(C2_ID, "card", "B", "link"))), id="keeps a link row beside it"),
    pytest.param({**MINE, "refs": ((C1_ID, GHOST, "explicit"),)}, AddRef(ROOT, C1_ID, C2_ID),
                 Referenced(C1_ID, (Reference(GHOST, None, None, "explicit"), TO_C2)),
                 id="answers every outgoing reference by id, one to no entity read null (brd test_refs.py:148)"),
    pytest.param(WITH_FAR, AddRef(ROOT, C1_ID, DA_ID), Referenced(C1_ID, (Reference(DA_ID, "document", "Far notes", "explicit"),)),
                 id="a foreign document target (brd test_project_scope.py:870)"),
    pytest.param(WITH_FAR, AddRef(ROOT, C1_ID, IA_ID), Referenced(C1_ID, (Reference(IA_ID, "issue", "Far issue", "explicit"),)),
                 id="a foreign issue target (brd test_cli.py:1255)"),
    pytest.param({"cards": ((HOME.id, C1),), "others": (D1,)}, AddRef(ROOT, D1_ID, C1_ID),
                 Referenced(D1_ID, (Reference(C1_ID, "card", "A", "explicit"),)), id="a document source"),
    pytest.param({**MINE, "current": None}, AddRef(ELSEWHERE, C1_ID, C2_ID), Outside("/elsewhere"), id="outside every project"),
    pytest.param({"current": None}, AddRef(ELSEWHERE, GHOST, GHOST), Outside("/elsewhere"), id="outside wins over a bad source"),
    pytest.param(MINE, AddRef(ROOT, GHOST, C1_ID), Nowhere(GHOST), id="an unknown source (brd test_refs.py:114)"),
    pytest.param(MINE, AddRef(ROOT, C1_ID[:8], C2_ID), Nowhere(C1_ID[:8]), id="a source is matched exactly, never by prefix"),
    pytest.param(WITH_FAR, AddRef(ROOT, F1_ID, C1_ID), Alien(F1_ID, "card", AWAY), id="a foreign source (brd test_project_scope.py:575)"),
    pytest.param(WITH_FAR, AddRef(ROOT, DA_ID, C1_ID), Alien(DA_ID, "document", AWAY), id="a foreign document source"),
    pytest.param(WITH_FAR, AddRef(ROOT, F1_ID, "nope"), Alien(F1_ID, "card", AWAY), id="a foreign source before an unknown target"),
    pytest.param(MINE, AddRef(ROOT, C1_ID, "nope"), Nowhere("nope"), id="an unknown target (brd test_project_scope.py:883)"),
    pytest.param(MINE, AddRef(ROOT, C1_ID, C2_ID[:8]), Nowhere(C2_ID[:8]), id="a target is matched exactly, never by prefix"),
    pytest.param(MINE, AddRef(ROOT, C1_ID, C1_ID), Reflexive(C1_ID), id="self (brd test_refs.py:110)"),
    pytest.param({}, AddRef(ROOT, GHOST, GHOST), Nowhere(GHOST), id="unknown self, the source's error first"),
    pytest.param({"cards": ((AWAY.id, CA),)}, AddRef(ROOT, F1_ID, F1_ID), Alien(F1_ID, "card", AWAY),
                 id="foreign self, the source's error first"),
])
def test_add_ref(given, when, then):
    assert controller(**given).add_ref(when) == then


SEEDED = ((C1_ID, C2_ID, "link"),)


@pytest.mark.parametrize("given, when", [
    pytest.param({**MINE, "current": None}, AddRef(ELSEWHERE, C1_ID, C2_ID), id="outside every project"),
    pytest.param(MINE, AddRef(ROOT, GHOST, C1_ID), id="an unknown source"),
    pytest.param({"cards": (*MINE["cards"], (AWAY.id, CA))}, AddRef(ROOT, F1_ID, C1_ID),
                 id="a foreign source (brd test_project_scope.py:882)"),
    pytest.param(MINE, AddRef(ROOT, C1_ID, "nope"), id="an unknown target (brd test_project_scope.py:885)"),
    pytest.param(MINE, AddRef(ROOT, C1_ID, C1_ID), id="self"),
])
def test_a_refused_add_leaves_the_references_as_they_were(given, when):
    wiring = wired(**given, refs=SEEDED)
    wiring.board.add_ref(when)
    assert wiring.refs.stored == set(SEEDED)
```

Run `uv run xarch where tests/modules/board/application/test_remove_ref.py`. Create `tests/modules/board/application/test_remove_ref.py`:

```python
"""Use case: remove an explicit reference made by an entity of the current project; its target is never checked."""
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller, wired
from tests.modules.board.builders import AWAY, C1_ID, C2_ID, DA_ID, F1_ID, GHOST, HOME, ROOT, a_card
from unlit.modules.board.contract import Alien, Nowhere, Outside, Reference, RemoveRef, Unreferenced

C1 = a_card(id=C1_ID, title="A")
C2 = a_card(id=C2_ID, title="B")
CA = a_card(id=F1_ID, title="Far")
DA = (AWAY.id, DA_ID, "document", "Far notes", None)
MINE = {"cards": ((HOME.id, C1), (HOME.id, C2))}
LINKED = Reference(C2_ID, "card", "B", "link")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({**MINE, "refs": ((C1_ID, C2_ID, "explicit"),)}, RemoveRef(ROOT, C1_ID, C2_ID), Unreferenced(C1_ID, ()),
                 id="removes (brd test_refs.py:122)"),
    pytest.param(MINE, RemoveRef(ROOT, C1_ID, C2_ID), Unreferenced(C1_ID, ()), id="an absent row is a no-op"),
    pytest.param({**MINE, "refs": ((C1_ID, C2_ID, "explicit"), (C1_ID, C2_ID, "link"))}, RemoveRef(ROOT, C1_ID, C2_ID),
                 Unreferenced(C1_ID, (LINKED,)), id="a link row for the pair is kept"),
    pytest.param({**MINE, "refs": ((C1_ID, C2_ID, "link"),)}, RemoveRef(ROOT, C1_ID, C2_ID), Unreferenced(C1_ID, (LINKED,)),
                 id="only a link row, never removed"),
    pytest.param({**MINE, "refs": ((C1_ID, C2_ID, "explicit"), (C1_ID, GHOST, "explicit"))}, RemoveRef(ROOT, C1_ID, C2_ID),
                 Unreferenced(C1_ID, (Reference(GHOST, None, None, "explicit"),)), id="the other references are kept"),
    pytest.param({"cards": ((HOME.id, C1),), "others": (DA,), "refs": ((C1_ID, DA_ID, "explicit"),)}, RemoveRef(ROOT, C1_ID, DA_ID),
                 Unreferenced(C1_ID, ()), id="a foreign target is removed (brd test_project_scope.py:866)"),
    pytest.param({**MINE, "refs": ((C1_ID, GHOST, "explicit"),)}, RemoveRef(ROOT, C1_ID, GHOST), Unreferenced(C1_ID, ()),
                 id="a target that is no entity is removed (brd test_cli.py:1172)"),
    pytest.param(MINE, RemoveRef(ROOT, C1_ID, "nope"), Unreferenced(C1_ID, ()), id="an unknown target, not checked"),
    pytest.param(MINE, RemoveRef(ROOT, C1_ID, C1_ID), Unreferenced(C1_ID, ()), id="the source itself, no refusal"),
    pytest.param({**MINE, "current": None}, RemoveRef(Path("/elsewhere"), C1_ID, C2_ID), Outside("/elsewhere"),
                 id="outside every project"),
    pytest.param(MINE, RemoveRef(ROOT, GHOST, C1_ID), Nowhere(GHOST), id="an unknown source"),
    pytest.param({"cards": ((HOME.id, C1), (AWAY.id, CA))}, RemoveRef(ROOT, F1_ID, C1_ID), Alien(F1_ID, "card", AWAY),
                 id="a foreign source (brd test_project_scope.py:864)"),
])
def test_remove_ref(given, when, then):
    assert controller(**given).remove_ref(when) == then


def test_a_refused_remove_of_a_foreign_source_keeps_its_row():
    wiring = wired(cards=((HOME.id, C1), (AWAY.id, CA)), refs=((F1_ID, C1_ID, "explicit"),))
    wiring.board.remove_ref(RemoveRef(ROOT, F1_ID, C1_ID))
    assert wiring.refs.stored == {(F1_ID, C1_ID, "explicit")}
```

In `tests/modules/board/application/test_show_card.py`: add `C2_ID,` to the builders import (after `C1_ID,`), add `Reference,` to the contract import (after `Outside,`), add after `F1 = a_card(id=F1_ID, title="Far")` (line 55):

```python
C2 = a_card(id=C2_ID, title="Second")
BY_C1 = Reference(C1_ID, "card", "Card", "explicit")
TRIPLE = ((C1_ID, C2_ID, "explicit"), (C1_ID, GHOST, "explicit"), (C1_ID, GHOST, "link"))
```

and append these rows at the end of the `test_show_card` table (before its closing `])`):

```python
    pytest.param({"cards": ((HOME.id, C1), (HOME.id, C2)), "refs": TRIPLE}, ShowCard(HERE, C1_ID),
                 Shown(a_detail(C1, refs=(Reference(GHOST, None, None, "explicit"), Reference(C2_ID, "card", "Second", "explicit"),
                                          Reference(GHOST, None, None, "link")))),
                 id="a card's refs, explicit before link, then by id, an id held twice listed twice (brd test_refs.py:148)"),
    pytest.param({"cards": ((HOME.id, C1), (HOME.id, C2)), "refs": TRIPLE}, ShowCard(HERE, C2_ID),
                 Shown(a_detail(C2, referenced_by=(BY_C1,))),
                 id="a card's referenced_by (brd test_cli_social.py:55)"),
    pytest.param({"cards": ((HOME.id, C1),), "issues": ((HOME.id, I1_HOME),), "refs": ((I1_ID, C1_ID, "explicit"), (C1_ID, I1_ID, "link"))},
                 ShowCard(HERE, I1_ID),
                 Viewed(an_issue_detail(I1_HOME, refs=(BY_C1,), referenced_by=(Reference(C1_ID, "card", "Card", "link"),))),
                 id="an issue's references both ways"),
    pytest.param({"cards": ((HOME.id, C1),), "documents": D1_HOME, "sources": {NOTES_PATH: NOTES}, "backups": {D1_ID: NOTES},
                  "refs": ((D1_ID, C1_ID, "explicit"), (C1_ID, D1_ID, "explicit"))}, ShowCard(HERE, D1_ID),
                 Displayed(a_doc_detail(a_doc(), refs=(BY_C1,), referenced_by=(BY_C1,))), id="a document's references both ways"),
    pytest.param({"cards": ((HOME.id, C1),), "documents": ((AWAY.id, a_doc(DA_ID)),), "sources": {AWAY_ROOT / "docs" / "notes.md": NOTES},
                  "backups": {DA_ID: NOTES}, "refs": ((C1_ID, DA_ID, "explicit"),)}, ShowCard(HERE, DA_ID),
                 Displayed(a_doc_detail(a_doc(DA_ID), owner=AWAY, referenced_by=(BY_C1,))),
                 id="another project's document lists this project's source, show is global (brd test_cli.py:1248)"),
    pytest.param({"cards": ((AWAY.id, F1), (HOME.id, C1)), "refs": ((F1_ID, C1_ID, "explicit"),)}, ShowCard(HERE, F1_ID),
                 Shown(a_detail(F1, (), AWAY, refs=(BY_C1,))), id="another project's card shows its own refs"),
```

Append to `tests/modules/board/application/test_delete_card.py` (add `Reference,` to its contract import list, after `Parental,`):

```python
TWO_WAYS = ((C1_ID, P1_ID, "explicit"), (P1_ID, C1_ID, "link"))


def test_a_deleted_card_leaves_no_reference_to_it_and_none_of_its_own():
    wiring = wired(cards=_home(C1, P1), refs=TWO_WAYS)
    wiring.board.delete(_delete(P1_ID))
    assert (wiring.board.show(ShowCard(HERE, C1_ID)), wiring.refs.stored) == (Shown(a_detail(C1)), set())


def test_a_deleted_issue_leaves_no_reference_to_it_and_none_of_its_own():
    wiring = wired(cards=_home(C1), issues=((HOME.id, I1),), refs=((C1_ID, I1_ID, "explicit"), (I1_ID, C1_ID, "explicit")))
    wiring.board.delete(_delete(I1_ID))
    assert (wiring.board.show(ShowCard(HERE, C1_ID)), wiring.refs.stored) == (Shown(a_detail(C1)), set())


def test_a_deleted_document_leaves_no_reference_to_it_and_none_of_its_own():
    wiring = wired(cards=_home(C1), documents=((HOME.id, a_doc()),), refs=((C1_ID, D1_ID, "explicit"), (D1_ID, C1_ID, "link")))
    wiring.board.delete(_delete(D1_ID))
    assert (wiring.board.show(ShowCard(HERE, C1_ID)), wiring.refs.stored) == (Shown(a_detail(C1)), set())


def test_a_deleted_target_vanishes_from_a_refs_list_while_another_is_kept():
    wiring = wired(cards=_home(C1, P1, F1), refs=((C1_ID, P1_ID, "explicit"), (C1_ID, F1_ID, "explicit")))
    wiring.board.delete(_delete(P1_ID))
    assert wiring.board.show(ShowCard(HERE, C1_ID)) == Shown(a_detail(C1, refs=(Reference(F1_ID, "card", "Far", "explicit"),)))
```

(`F1` is the file's `a_card(id=F1_ID, title="Far")`, put in `HOME` here by `_home`; these four port `brd:test_refs.py:98-103` and `brd:test_entities.py:55-73`.)

One row each in the tables of the other detail-answering use cases. In each file, add `Reference` to its `unlit.modules.board.contract` import (keep the names sorted; `uv run ruff check --fix` settles it), then append the row as the last entry of the table named, before its closing `])`:

`tests/modules/board/application/test_add_card.py`, table `test_add_card`:

```python
    pytest.param({"cards": ((HOME.id, C2),), "refs": ((C2_ID, str(AN_ID), "explicit"),)}, AddCard(HERE, "My card", None, None, ()),
                 Added(a_detail(NEW, referenced_by=(Reference(C2_ID, "card", "Second", "explicit"),))),
                 id="the detail answers its references"),
```

`tests/modules/board/application/test_list_cards.py`, table `test_list_cards`:

```python
    pytest.param({"cards": _home(C1, C2), "refs": ((C1_ID, C2_ID, "explicit"),)}, ListCards(HERE, None, None),
                 Listed((a_detail(C1, refs=(Reference(C2_ID, "card", "Later", "explicit"),)),
                         a_detail(C2, referenced_by=(Reference(C1_ID, "card", "Earlier", "explicit"),)))),
                 id="each detail answers its references both ways"),
```

`tests/modules/board/application/test_update_card.py`, table `test_update_card`:

```python
    pytest.param({"cards": _home(C1, P1), "refs": ((C1_ID, P1_ID, "explicit"),)}, _update(C1_ID, "New"),
                 Updated(replace(_stamped(C1, title="New"), refs=(Reference(P1_ID, "card", "Parent", "explicit"),))),
                 id="the detail answers its references"),
```

`tests/modules/board/application/test_block_card.py`, table `test_block_card`:

```python
    pytest.param({"cards": _home(C1, C2), "refs": ((C2_ID, C1_ID, "link"),)}, _block(C1_ID, C2_ID),
                 Blocked(a_detail(C1, status="blocked", blockers=(BY_C2,), referenced_by=(Reference(C2_ID, "card", "Theirs", "link"),))),
                 id="the detail answers its references, a reference never blocks"),
```

`tests/modules/board/application/test_unblock_card.py`, table `test_unblock_card`:

```python
    pytest.param({"cards": _home(C1, C2), "edges": ((C1_ID, C2_ID),), "refs": ((C1_ID, C2_ID, "explicit"),)}, _unblock(C1_ID, C2_ID),
                 Unblocked(a_detail(C1, refs=(Reference(C2_ID, "card", "Theirs", "explicit"),))),
                 id="unblocking keeps the reference to the same card"),
```

`tests/modules/board/application/test_next_cards.py`, table `test_next_cards`:

```python
    pytest.param({"cards": _home(C1), "refs": ((C1_ID, GHOST, "explicit"),)}, NextCards(HERE, None, None),
                 Ready((a_detail(C1, refs=(Reference(GHOST, None, None, "explicit"),)),)),
                 id="a ready card answers its references, one to no entity does not hold it back"),
```

`tests/modules/board/application/test_list_issues.py`, table `test_list_issues`:

```python
    pytest.param({"cards": ((HOME.id, C1),), "issues": ((HOME.id, I1),), "refs": ((I1_ID, C1_ID, "explicit"), (C1_ID, I1_ID, "link"))},
                 ListIssues(HERE, None), Filed((an_issue_detail(I1, refs=(Reference(C1_ID, "card", "Work", "explicit"),),
                                                                referenced_by=(Reference(C1_ID, "card", "Work", "link"),)),)),
                 id="each issue answers its references both ways"),
```

`tests/modules/board/application/test_update_issue.py`, table `test_update_issue`:

```python
    pytest.param({**_home(), "cards": ((HOME.id, C1),), "refs": ((I1_ID, C1_ID, "explicit"),)}, UpdateIssue(HERE, I1_ID, "Renamed", None),
                 Revised(an_issue_detail(replace(I1, title="Renamed", updated_at=LATER),
                                         refs=(Reference(C1_ID, "card", "Work", "explicit"),))),
                 id="the detail answers its references"),
```

`tests/modules/board/application/test_close_issue.py`, table `test_close_issue`:

```python
    pytest.param({**_home(), "cards": ((HOME.id, C1),), "refs": ((C1_ID, I1_ID, "explicit"),)}, CloseIssue(HERE, I1_ID, "resolved"),
                 Closed(an_issue_detail(_closed(I1, "resolved"), referenced_by=(Reference(C1_ID, "card", "Work", "explicit"),))),
                 id="the detail answers its references"),
```

`tests/modules/board/application/test_reopen_issue.py`, table `test_reopen_issue`:

```python
    pytest.param({**_home(), "cards": ((HOME.id, C1),), "refs": ((I1_ID, C1_ID, "explicit"),)}, ReopenIssue(HERE, I1_ID),
                 Reopened(an_issue_detail(replace(SHUT, status="open", close_reason=None, updated_at=LATER),
                                          refs=(Reference(C1_ID, "card", "Work", "explicit"),))),
                 id="the detail answers its references"),
```

- [ ] **Step 11: Run them to verify they fail**

Run: `uv run pytest tests/modules/board/application -q`
Expected: FAIL — collection errors `ImportError: cannot import name 'AddRef'` (and `Reference`) from `unlit.modules.board.contract`, and `ModuleNotFoundError: ... ref_service`.

- [ ] **Step 12: Write the service, the contract, the controller and the wiring**

Run `uv run xarch where unlit/modules/board/application/services/ref_service.py`. Create it:

```python
from collections.abc import Mapping
from pathlib import Path

from unlit.modules.board.application.logic.owned_node import owned_node
from unlit.modules.board.application.logic.required_project import required_project
from unlit.modules.board.application.ports.card_repo import CardRepo
from unlit.modules.board.application.ports.current_project import CurrentProject
from unlit.modules.board.application.ports.ref_repo import RefRepo
from unlit.modules.board.domain.errors import EntityNotFound, SelfReference
from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Reference


class RefService:
    def __init__(self, refs: RefRepo, cards: CardRepo, current: CurrentProject) -> None:
        self._refs = refs
        self._cards = cards
        self._current = current

    def add(self, cwd: Path, src_id: str, dst_id: str) -> tuple[Reference, ...]:
        graph = self._source(cwd, src_id)
        if dst_id not in graph:
            raise EntityNotFound(dst_id)
        if src_id == dst_id:
            raise SelfReference(src_id)
        self._refs.add(src_id, dst_id)
        return self._refs.outgoing(src_id)

    def remove(self, cwd: Path, src_id: str, dst_id: str) -> tuple[Reference, ...]:
        self._source(cwd, src_id)
        self._refs.remove(src_id, dst_id)
        return self._refs.outgoing(src_id)

    def _source(self, cwd: Path, src_id: str) -> Mapping[str, Node]:
        project = required_project(str(cwd), self._current.at(cwd))
        graph = self._cards.graph()
        owned_node(src_id, project, graph)
        return graph
```

In `unlit/modules/board/application/services/card_service.py`: add the import `from unlit.modules.board.application.ports.ref_repo import RefRepo` (after the `current_project` import); replace `__init__` (lines 36-44) with:

```python
    def __init__(self, repo: CardRepo, current: CurrentProject, clock: Clock, ids: IdSource, issues: IssueService,
                 comments: CommentRepo, documents: DocumentService, refs: RefRepo) -> None:
        self._repo = repo
        self._current = current
        self._clock = clock
        self._ids = ids
        self._issues = issues
        self._comments = comments
        self._documents = documents
        self._refs = refs
```

and `_detail` (lines 169-171) with:

```python
    def _detail(self, card: Card, owner: Owner, graph: Mapping[str, Node]) -> CardDetail:
        return CardDetail(card=card, children=self._repo.children(card.id), owner=owner, status=resolve_status(card.id, graph),
                          blockers=blocker_entries(card.id, graph), comments=self._comments.on(card.id),
                          refs=self._refs.outgoing(card.id), referenced_by=self._refs.incoming(card.id))
```

In `unlit/modules/board/application/services/issue_service.py`: add `from unlit.modules.board.application.ports.ref_repo import RefRepo` (after the `issue_repo` import); replace `__init__` (lines 17-24) with:

```python
    def __init__(self, issues: IssueRepo, cards: CardRepo, current: CurrentProject, clock: Clock, ids: IdSource,
                 comments: CommentRepo, refs: RefRepo) -> None:
        self._issues = issues
        self._cards = cards
        self._current = current
        self._clock = clock
        self._ids = ids
        self._comments = comments
        self._refs = refs
```

and `_detail` (lines 93-94) with:

```python
    def _detail(self, issue: Issue, owner: Owner) -> IssueDetail:
        return IssueDetail(issue=issue, owner=owner, blocks=self._issues.blocks(issue.id), comments=self._comments.on(issue.id),
                           refs=self._refs.outgoing(issue.id), referenced_by=self._refs.incoming(issue.id))
```

In `unlit/modules/board/application/services/document_service.py`: add `from unlit.modules.board.application.ports.ref_repo import RefRepo` (before the `source_files` import); replace `__init__` (lines 35-44) with:

```python
    def __init__(self, documents: DocumentRepo, sources: SourceFiles, backups: DocumentBackups, current: CurrentProject,
                 clock: Clock, ids: IdSource, cards: CardRepo, tags: TagRepo, refs: RefRepo) -> None:
        self._documents = documents
        self._sources = sources
        self._backups = backups
        self._current = current
        self._clock = clock
        self._ids = ids
        self._cards = cards
        self._tags = tags
        self._refs = refs
```

replace the last line of `add` (line 57) with:

```python
        return self._detail(document, "ok", decoded(data), project)
```

the last line of `restore` (line 96) with:

```python
        return self._detail(document, "ok", decoded(backup), project)
```

the last line of `_sync` (line 151) with:

```python
        return self._detail(document, state, content, owner)
```

and append to the class, after `_sync`:

```python

    def _detail(self, document: Document, state: str, content: str | None, owner: Owner) -> DocumentDetail:
        return DocumentDetail(document=document, state=state, content=content, owner=owner, tags=self._tags.on(document.id),
                              refs=self._refs.outgoing(document.id), referenced_by=self._refs.incoming(document.id))
```

Append to `unlit/modules/board/contract/commands.py`:

```python


@dataclass(frozen=True)
class AddRef:
    cwd: Path
    src_id: str
    dst_id: str


@dataclass(frozen=True)
class RemoveRef:
    cwd: Path
    src_id: str
    dst_id: str
```

In `unlit/modules/board/contract/results.py`, replace line 3 with:

```python
from unlit.modules.board.domain.published import CardDetail, CardTree, Comment, DocumentDetail, IssueDetail, Owner, Reference, TagCount
```

insert after the `Malformed` class (after line 307, before `AddCardResult = ...`):

```python
@dataclass(frozen=True)
class Referenced:
    entity_id: str
    refs: tuple[Reference, ...]


@dataclass(frozen=True)
class Unreferenced:
    entity_id: str
    refs: tuple[Reference, ...]


@dataclass(frozen=True)
class Reflexive:
    entity_id: str


```

and append at the end, after `ListTagsResult = ...`:

```python
AddRefResult = Referenced | Outside | Nowhere | Alien | Reflexive
RemoveRefResult = Unreferenced | Outside | Nowhere | Alien
```

In `unlit/modules/board/contract/__init__.py`: add `AddRef` and `RemoveRef` to the `commands` import; `AddRefResult`, `Referenced`, `Reflexive`, `RemoveRefResult`, `Unreferenced` to the `results` import; `Reference` to the `published` import; and to `__all__` add `"AddRef"`, `"RemoveRef"` after `"ListTags"`, `"Referenced"`, `"Unreferenced"`, `"Reflexive"` after `"Malformed"`, `"AddRefResult"`, `"RemoveRefResult"` after `"ListTagsResult"`, `"Reference"` after `"Owner"`.

In `unlit/modules/board/application/controller.py`: add `from unlit.modules.board.application.services.ref_service import RefService` (after the `issue_service` import); add `AddRef`, `AddRefResult`, `Referenced`, `Reflexive`, `RemoveRef`, `RemoveRefResult`, `Unreferenced` to the contract import; add `SelfReference` to the errors import; replace `__init__` (lines 153-159) with:

```python
    def __init__(self, service: CardService, issues: IssueService, comments: CommentService, documents: DocumentService,
                 tags: TagService, refs: RefService) -> None:
        self._service = service
        self._issues = issues
        self._comments = comments
        self._documents = documents
        self._tags = tags
        self._refs = refs
```

and append to the class, after `list_tags`:

```python

    def add_ref(self, cmd: AddRef) -> AddRefResult:
        try:
            refs = self._refs.add(cmd.cwd, cmd.src_id, cmd.dst_id)
        except NoCurrentProject as error:
            return Outside(error.start)
        except EntityNotFound as error:
            return Nowhere(error.entity_id)
        except EntityInOtherProject as error:
            return Alien(error.entity_id, error.kind, error.owner)
        except SelfReference as error:
            return Reflexive(error.entity_id)
        return Referenced(cmd.src_id, refs)

    def remove_ref(self, cmd: RemoveRef) -> RemoveRefResult:
        try:
            refs = self._refs.remove(cmd.cwd, cmd.src_id, cmd.dst_id)
        except NoCurrentProject as error:
            return Outside(error.start)
        except EntityNotFound as error:
            return Nowhere(error.entity_id)
        except EntityInOtherProject as error:
            return Alien(error.entity_id, error.kind, error.owner)
        return Unreferenced(cmd.src_id, refs)
```

In `unlit/bootstrap/app.py`: add `from unlit.modules.board.adapters.db_ref_repo import DbRefRepo` (after the `db_issue_repo` import) and `from unlit.modules.board.application.services.ref_service import RefService` (after the `issue_service` import); replace lines 61-70 of `build_app` with:

```python
    cards = DbCardRepo(store)
    current = ProjectsCurrentProject(projects)
    comments = DbCommentRepo(store)
    refs = DbRefRepo(store)
    issues = IssueService(DbIssueRepo(store), cards, current, SystemClock(), RandomIds(), comments, refs)
    notes = CommentService(comments, cards, current, SystemClock(), RandomIds(), settings.author)
    labels = DbTagRepo(store)
    documents = DocumentService(DbDocumentRepo(store), LocalSourceFiles(files), BoardDocumentBackups(files, settings.data_dir / "docs"),
                                current, SystemClock(), RandomIds(), cards, labels, refs)
    service = CardService(cards, current, SystemClock(), RandomIds(), issues, comments, documents, refs)
    board = BoardController(service, issues, notes, documents, TagService(labels, cards, current), RefService(refs, cards, current))
```

Then run `uv run ruff check --fix`.

- [ ] **Step 13: Run the module tests to verify they pass**

Run: `uv run pytest tests/modules/board -q`
Expected: PASS.

- [ ] **Step 14: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `OK: no violations` (`scenario-coverage` finds every `AddRefResult` variant in `test_add_ref.py`'s `then` column and every `RemoveRefResult` one in `test_remove_ref.py`'s). The CLI still prints `[]` for the reference lists: Task 2 renders them.

- [ ] **Step 15: Commit**

```bash
git add unlit tests
git commit -m "feat: board references, ref add and remove through the controller, every card, issue and document detail answering both ways"
```

---

### Task 2: The `unlit ref` group, and every detail rendering its references

**Files:**
- Modify: `unlit/cli/commands/board.py` (contract import; `_document_detail` lines 305-307; `_document_text` lines 310-316; `_detail` lines 327-344; `issue_detail` lines 347-363; `_described` lines 411-419; `_issue_text` lines 422-432; three new functions)
- Create: `unlit/cli/commands/refs.py`
- Modify: `unlit/bootstrap/app.py` (import; `cli.add_typer` after `tag`, line 79)
- Modify: `tests/cli/conftest.py` (import; `cli.add_typer` after `tag`, line 41)
- Create: `tests/cli/commands/test_refs.py`
- Modify: `tests/cli/commands/test_board.py` (contract import; tests appended)
- Modify: `tests/cli/commands/test_issues.py` (contract import; one test appended)
- Create: `tests/acceptance/test_refs.py`

**Interfaces:**
- Consumes (Task 1): `Reference(id, kind, title, origin)`; the details' `refs`/`referenced_by`; `AddRef(cwd, src_id, dst_id)`, `RemoveRef(cwd, src_id, dst_id)`; `Referenced(entity_id, refs)`, `Unreferenced(entity_id, refs)`, `Reflexive(entity_id)`; `BoardController.add_ref`, `remove_ref`. Existing: `nowhere(entity_id, *, pretty)`, `alien(entity_id, kind, owner, *, pretty)`, `outside(start, *, pretty)` in `board.py`; `refuse`, `render` in `unlit/cli/terminal.py`; `board_controller(ctx)`.
- Produces:
  - `reference_dict(reference: Reference) -> dict[str, object]` in `unlit/cli/commands/board.py` (used by `refs.py` and the three detail dicts).
  - `unlit/cli/commands/refs.py`: `app` (the `ref` Typer group), commands `add`, `remove`.
  - The `ref` group registered in `build_app` and in the rendering tests' `client`.

- [ ] **Step 1: Write the failing rendering tests**

Run `uv run xarch where tests/cli/commands/test_refs.py` (rendering tier). Create `tests/cli/commands/test_refs.py`:

```python
import json
import re
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.contract import (
    AddRef,
    Alien,
    Nowhere,
    Outside,
    Owner,
    Reference,
    Referenced,
    Reflexive,
    RemoveRef,
    Unreferenced,
)

AWAY = Owner(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away")
SRC = "c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1"
DST = "c2c2c2c2-c2c2-4c2c-8c2c-c2c2c2c2c2c2"
GHOST = "6a6a6a6a-6a6a-4a6a-8a6a-6a6a6a6a6a6a"
TO_DST = Reference(DST, "card", "B", "explicit")
LOST = Reference(GHOST, None, None, "link")
ENTRIES = [{"id": DST, "kind": "card", "title": "B", "origin": "explicit"}, {"id": GHOST, "kind": None, "title": None, "origin": "link"}]
NOT_ABOVE = "no registered project at or above /r/x; run `unlit init` there"
SELF = f"{SRC} can't reference itself"
FLAGS = ["--pretty", "--human"]
VERBS = [pytest.param("add", "add_ref", id="add"), pytest.param("remove", "remove_ref", id="remove")]


def _foreign(kind: str, item_id: str) -> str:
    return f"no {kind} with id {item_id} in this project; it belongs to project away ({AWAY.id})"


def _error(type: str, message: str) -> str:
    return json.dumps({"ok": False, "error": {"type": type, "message": message}}) + "\n"


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


def _board(**answers) -> Mock:
    return Mock(spec=BoardController, **answers)


REFUSALS = [
    pytest.param(Outside("/r/x"), "ProjectNotFoundError", NOT_ABOVE, id="outside every project"),
    pytest.param(Nowhere("nope"), "EntityNotFoundError", "no entity with id nope", id="no entity (brd entities.py:34)"),
    pytest.param(Alien("f1", "card", AWAY), "CardNotFoundError", _foreign("card", "f1"),
                 id="another project's card (brd test_cli.py:1241)"),
    pytest.param(Alien("i9", "issue", AWAY), "IssueNotFoundError", _foreign("issue", "i9"), id="another project's issue"),
    pytest.param(Alien("d9", "document", AWAY), "DocumentNotFoundError", _foreign("document", "d9"), id="another project's document"),
]


@pytest.mark.parametrize("args, answers", [
    pytest.param(["ref", "add", SRC, DST], {"add_ref": lambda cmd: Referenced(SRC, (TO_DST, LOST))}, id="add"),
    pytest.param(["ref", "remove", SRC, DST], {"remove_ref": lambda cmd: Unreferenced(SRC, (TO_DST, LOST))}, id="remove"),
])
def test_an_answer_is_one_line_of_the_source_id_and_its_outgoing_references(client, args, answers):
    shown = client(board=_board(**answers))(args).output
    document = json.loads(shown)
    assert (shown.count("\n"), list(document["data"]), [list(entry) for entry in document["data"]["refs"]], document) == (
        1, ["id", "refs"], [["id", "kind", "title", "origin"]] * 2, {"ok": True, "data": {"id": SRC, "refs": ENTRIES}})


def test_a_null_entry_is_json_null(client):
    shown = client(board=_board(add_ref=lambda cmd: Referenced(SRC, (LOST,))))(["ref", "add", SRC, GHOST]).output
    assert '"kind": null, "title": null' in shown


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("args, answers, shown", [
    pytest.param(["ref", "add", SRC, DST], {"add_ref": lambda cmd: Referenced(SRC, (TO_DST,))},
                 f"{{'id': '{SRC}', 'refs': [{{'id': '{DST}', 'kind': 'card', 'title': 'B', 'origin': 'explicit'}}]}}",
                 id="add, the python text of the data"),
    pytest.param(["ref", "add", SRC, GHOST], {"add_ref": lambda cmd: Referenced(SRC, (LOST,))},
                 f"{{'id': '{SRC}', 'refs': [{{'id': '{GHOST}', 'kind': None, 'title': None, 'origin': 'link'}}]}}",
                 id="a null entry, None"),
    pytest.param(["ref", "remove", SRC, DST], {"remove_ref": lambda cmd: Unreferenced(SRC, ())}, f"{{'id': '{SRC}', 'refs': []}}",
                 id="remove, none left"),
])
def test_a_pretty_answer_is_the_python_text_of_the_data(client, flag, args, answers, shown):
    assert client(board=_board(**answers))([*args, flag]).output == shown + "\n"


@pytest.mark.parametrize("verb, method", VERBS)
@pytest.mark.parametrize("result, type, message", REFUSALS)
def test_a_refused_change(client, verb, method, result, type, message):
    assert client(board=_board(**{method: lambda cmd: result}))(["ref", verb, "X", "Y"]).output == _error(type, message)


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("verb, method", VERBS)
@pytest.mark.parametrize("result, type, message", REFUSALS)
def test_a_pretty_refused_change_is_one_error_line(client, flag, verb, method, result, type, message):
    shown = client(board=_board(**{method: lambda cmd: result}))(["ref", verb, "X", "Y", flag]).output
    assert shown == f"Error ({type}): {message}\n"


@pytest.mark.parametrize("args, shown", [
    pytest.param(["ref", "add", SRC, SRC], _error("SelfReferenceError", SELF), id="json (brd refs.py:112)"),
    pytest.param(["ref", "add", SRC, SRC, "--pretty"], f"Error (SelfReferenceError): {SELF}\n", id="pretty"),
    pytest.param(["ref", "add", SRC, SRC, "--human"], f"Error (SelfReferenceError): {SELF}\n", id="human"),
])
def test_a_self_reference_is_refused_with_brds_message(client, args, shown):
    assert client(board=_board(add_ref=lambda cmd: Reflexive(SRC)))(args).output == shown


@pytest.mark.parametrize("args, method, answer, sent", [
    pytest.param(["add", "A", "B"], "add_ref", Referenced("A", ()), lambda cwd: AddRef(cwd, "A", "B"), id="add"),
    pytest.param(["add", "A", "B", "--pretty"], "add_ref", Referenced("A", ()), lambda cwd: AddRef(cwd, "A", "B"),
                 id="the flag sends the same command"),
    pytest.param(["add", "A", "A"], "add_ref", Reflexive("A"), lambda cwd: AddRef(cwd, "A", "A"),
                 id="the same id twice is sent, the check is the service's"),
    pytest.param(["remove", "A", "B"], "remove_ref", Unreferenced("A", ()), lambda cwd: RemoveRef(cwd, "A", "B"), id="remove"),
])
def test_a_ref_command_sends_the_resolved_working_directory_and_both_ids(client, tmp_path: Path, monkeypatch, args, method, answer,
                                                                         sent):
    monkeypatch.chdir(tmp_path)
    board = _board(**{method: Mock(return_value=answer)})
    client(board=board)(["ref", *args])
    assert getattr(board, method).call_args.args == (sent(tmp_path.resolve()),)


@pytest.mark.parametrize("args", [
    pytest.param(["ref", "add"], id="add without ids"),
    pytest.param(["ref", "add", "A"], id="add without a target"),
    pytest.param(["ref", "remove", "A"], id="remove without a target"),
])
def test_a_missing_id_is_a_usage_error_that_does_not_ask_the_controller(client, args):
    board = _board()
    result = client(board=board)(args)
    assert (result.exit_code, "Missing argument" in _plain(result.output), board.add_ref.called, board.remove_ref.called) == (
        2, True, False, False)


def test_the_ref_group_help_names_itself_and_its_commands_in_order(client):
    shown = _plain(client()(["ref", "--help"]).output)
    bare = _plain(client()(["ref"]).output)
    order = [shown.index(text) for text in ("Add an explicit reference.", "Remove an explicit reference")]
    named = "Explicit references between entities."
    assert (named in shown, named in bare, order == sorted(order)) == (True, True, True)


@pytest.mark.parametrize("verb, texts", [
    pytest.param("add", ("Add an explicit reference.", "SRC_ID", "Referencing entity id.", "DST_ID", "Referenced entity id.",
                         "--pretty", "--human", "Human-readable output."), id="add"),
    pytest.param("remove", ("Remove an explicit reference ([] are managed by editing text).", "SRC_ID", "Referencing entity id.",
                            "DST_ID", "Referenced entity id.", "--pretty", "--human"),
                 id="remove, its [[links]] rendered [] as rich markup renders --body's"),
])
def test_each_ref_command_help_explains_its_arguments(client, verb, texts):
    shown = _plain(client()(["ref", verb, "--help"]).output)
    assert [text in shown for text in texts] == [True] * len(texts)
```

In `tests/cli/commands/test_board.py`, add `Reference,` to the contract import (after `Ready,`) and append at the end of the file:

```python
SPIKE = Reference("b1", "card", "Tokenizer spike", "explicit")
ASKED = Reference("q1", "issue", "Q", "explicit")
LOST = Reference("g1", None, None, "link")
SPIKE_ENTRY = {"id": "b1", "kind": "card", "title": "Tokenizer spike", "origin": "explicit"}
ASKED_ENTRY = {"id": "q1", "kind": "issue", "title": "Q", "origin": "explicit"}
LOST_ENTRY = {"id": "g1", "kind": None, "title": None, "origin": "link"}
REFERRED = replace(_d(C), refs=(SPIKE, LOST), referenced_by=(ASKED,))


@pytest.mark.parametrize("args, answers, pick", [
    pytest.param(["add", "--title", "x"], {"add": lambda cmd: Added(REFERRED)}, lambda data: data, id="add"),
    pytest.param(["show", C.id], {"show": lambda cmd: Shown(REFERRED)}, lambda data: data, id="show"),
    pytest.param(["list"], {"list_cards": lambda cmd: Listed((REFERRED,))}, lambda data: data[0], id="list"),
    pytest.param(["update", "X"], {"update": lambda cmd: Updated(REFERRED)}, lambda data: data, id="update"),
    pytest.param(["block", "X", "--by", "Y"], {"block": lambda cmd: Blocked(REFERRED)}, lambda data: data, id="block"),
    pytest.param(["unblock", "X", "--by", "Y"], {"unblock": lambda cmd: Unblocked(REFERRED)}, lambda data: data, id="unblock"),
    pytest.param(["next"], {"next_cards": lambda cmd: Ready((REFERRED,))}, lambda data: data[0], id="next"),
])
def test_a_card_detail_answers_its_references_in_place_in_order(client, args, answers, pick):
    detail = pick(json.loads(client(board=_board(**answers))(args).output)["data"])
    assert (detail["refs"], detail["referenced_by"], list(detail)[: len(KEYS)], [list(entry) for entry in detail["refs"]]) == (
        [SPIKE_ENTRY, LOST_ENTRY], [ASKED_ENTRY], KEYS, [["id", "kind", "title", "origin"]] * 2)


def test_a_viewed_issue_answers_its_references_in_place(client):
    viewed = Viewed(IssueDetail(ISSUE, AWAY, (), (), (SPIKE,), (ASKED, LOST)))
    data = json.loads(client(board=_board(show=lambda cmd: viewed))(["show", ISSUE.id]).output)["data"]
    assert (list(data), data["refs"], data["referenced_by"]) == ([*ISSUE_KEYS, "project"], [SPIKE_ENTRY], [ASKED_ENTRY, LOST_ENTRY])


def test_a_shown_document_answers_its_references_in_place(client):
    shown = Displayed(replace(PAPER, refs=(LOST,), referenced_by=(SPIKE,)))
    data = json.loads(client(board=_board(show=lambda cmd: shown))(["show", DOC.id]).output)["data"]
    assert (list(data), data["refs"], data["referenced_by"]) == (DOC_KEYS, [LOST_ENTRY], [SPIKE_ENTRY])


@pytest.mark.parametrize("flag", FLAGS)
def test_a_pretty_detail_shows_its_references_inside_its_python_text(client, flag):
    shown = client(board=_board(add=lambda cmd: Added(REFERRED)))(["add", "--title", "t", flag]).output
    assert shown == str({**DETAIL, "refs": [SPIKE_ENTRY, LOST_ENTRY], "referenced_by": [ASKED_ENTRY]}) + "\n"


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, shown", [
    pytest.param(Shown(replace(_d(C), refs=(SPIKE,))), f"{HEAD}\n\nrefs: Tokenizer spike (card)",
                 id="a card's refs after an empty line (brd test_pretty.py:11)"),
    pytest.param(Shown(replace(_d(C), referenced_by=(ASKED,))), f"{HEAD}\n\nreferenced by: Q (issue)", id="only incoming, no refs line"),
    pytest.param(Shown(REFERRED), f"{HEAD}\n\nrefs: Tokenizer spike (card), not-found g1\nreferenced by: Q (issue)",
                 id="refs then referenced by, a null entry not-found, joined by a comma"),
    pytest.param(Shown(replace(_d(C), refs=(SPIKE, replace(SPIKE, origin="link")))), f"{HEAD}\n\nrefs: Tokenizer spike (card)",
                 id="an id held twice is shown once (brd pretty.py:24)"),
    pytest.param(Shown(CardDetail(replace(C, description="Why."), (), HOME, "blocked", (_b("b2", "card", HOME, "Blocker"),), (SECOND,),
                                  (SPIKE,))),
                 f"{HELD_HEAD}\nblocked by: [[Blocker]] (card)\n\nWhy.\n\nrefs: Tokenizer spike (card)"
                 "\n\n── comments ──\nme · 2026-11-29 08:00\n  hi",
                 id="blockers, the description, the references, then the comments (brd pretty.py:87)"),
    pytest.param(Viewed(IssueDetail(replace(ISSUE, body="Why."), AWAY, (BlockedCard("a1", "Work"),), (), (SPIKE,), (LOST,))),
                 f"{ISSUE_HEAD}\nblocks: [[Work]]\n\nWhy.\n\nrefs: Tokenizer spike (card)\nreferenced by: not-found g1",
                 id="an issue's blocks, its body, then its references"),
    pytest.param(Displayed(replace(TAGGED_PAPER, referenced_by=(ASKED,))),
                 f"{DOC_HEAD}\ntags: #design #wip\n\n# Notes\n\nSee [[x]].\n\n\nreferenced by: Q (issue)",
                 id="a document's tags, its content, then its references (brd test_pretty.py:35)"),
    pytest.param(Displayed(replace(PAPER, state="lost", content=None, refs=(SPIKE,))),
                 f"notes  [lost]  ({DOC.id})\npath: docs/notes.md\n\nrefs: Tokenizer spike (card)", id="a document with no content"),
])
def test_pretty_show_adds_the_reference_lines_before_the_comments(client, flag, result, shown):
    assert client(board=_board(show=lambda cmd: result))(["show", "X", flag]).output == shown + "\n"
```

(The existing `test_pretty_show_is_brds_card_text`, `test_pretty_show_of_an_issue_is_brds_issue_text`, `test_pretty_show_of_a_document_is_brds_document_text` and `test_pretty_show_ends_with_the_comments_section` keep passing unchanged: no references, no line added.)

In `tests/cli/commands/test_issues.py`, add `Reference,` to the contract import (after `Owner,`) and append after `test_an_issue_detail_carries_its_comments_in_order_in_its_place`:

```python
def test_an_issue_detail_answers_its_references_in_place(client):
    result = Opened(IssueDetail(ISSUE, AWAY, (), (), (Reference("c1", "card", "Work", "explicit"),),
                                (Reference("g1", None, None, "link"),)))
    data = json.loads(client(board=_board(open_issue=lambda cmd: result))(["issue", "open", "--title", "x"]).output)["data"]
    assert (list(data), data["refs"], data["referenced_by"]) == (
        KEYS, [{"id": "c1", "kind": "card", "title": "Work", "origin": "explicit"}],
        [{"id": "g1", "kind": None, "title": None, "origin": "link"}])
```

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest tests/cli -q`
Expected: FAIL — `test_refs.py` answers `No such command 'ref'` (exit 2, `json.loads` fails), and the new `test_board.py`/`test_issues.py` tests find `[]` where the entries are expected.

- [ ] **Step 3: Write the rendering in `board.py`**

In `unlit/cli/commands/board.py`, add `Reference,` to the contract import (after `Ready,`). Replace `_document_detail` (lines 305-307) with:

```python
def _document_detail(detail: DocumentDetail) -> dict[str, object]:
    owner = {"id": detail.owner.id, "name": detail.owner.name}
    return {**document_summary(detail), "content": detail.content, "refs": [reference_dict(ref) for ref in detail.refs],
            "referenced_by": [reference_dict(ref) for ref in detail.referenced_by], "project": owner}
```

Replace `_document_text` (lines 310-316) with:

```python
def _document_text(detail: DocumentDetail) -> str:
    parts = [f"{detail.document.title}  [{detail.state}]  ({detail.document.id})", f"path: {detail.document.source_path}"]
    if detail.tags:
        parts.append("tags: " + " ".join(f"#{tag}" for tag in detail.tags))
    if detail.content:
        parts += ["", detail.content]
    parts += _reference_lines(detail.refs, detail.referenced_by)
    return "\n".join(parts)
```

In `_detail` (lines 327-344), replace the two lines `"refs": [],` and `"referenced_by": [],` with:

```python
        "refs": [reference_dict(ref) for ref in detail.refs],
        "referenced_by": [reference_dict(ref) for ref in detail.referenced_by],
```

Replace `issue_detail` (lines 347-363) with:

```python
def issue_detail(detail: IssueDetail) -> dict[str, object]:
    """The issue detail as every issue command answers it, keys in `brd`'s order, its references both ways; `show`
    adds `project`."""
    issue = detail.issue
    return {
        "id": issue.id,
        "kind": "issue",
        "title": issue.title,
        "body": issue.body,
        "status": issue.status,
        "close_reason": issue.close_reason,
        "blocks": [card.id for card in detail.blocks],
        "created_at": issue.created_at,
        "updated_at": issue.updated_at,
        "comments": [comment_dict(comment) for comment in detail.comments],
        "refs": [reference_dict(ref) for ref in detail.refs],
        "referenced_by": [reference_dict(ref) for ref in detail.referenced_by],
    }
```

Insert after `issue_detail` (before `comment_dict`):

```python
def reference_dict(reference: Reference) -> dict[str, object]:
    """A reference as every detail and `ref add`/`ref remove` answer it, keys in `brd`'s order; `kind` and `title` are
    `None` for an id that is no entity."""
    return {"id": reference.id, "kind": reference.kind, "title": reference.title, "origin": reference.origin}


def _reference_lines(refs: Sequence[Reference], referenced_by: Sequence[Reference]) -> list[str]:
    lines = [f"{label}: {items}" for label, items in (("refs", _items(refs)), ("referenced by", _items(referenced_by))) if items]
    return ["", *lines] if lines else []


def _items(references: Sequence[Reference]) -> str:
    first: dict[str, Reference] = {}
    for reference in references:
        first.setdefault(reference.id, reference)
    return ", ".join(f"not-found {item.id}" if item.kind is None else f"{item.title} ({item.kind})" for item in first.values())
```

Replace `_described` (lines 411-419) with:

```python
def _described(detail: CardDetail) -> str:
    parts = [f"{detail.card.title}  [{detail.status}]  ({detail.card.id})"]
    if detail.blockers:
        parts.append("blocked by: " + ", ".join(_entry(blocker, detail.owner) for blocker in detail.blockers))
    if detail.card.description:
        parts += ["", detail.card.description]
    parts += _reference_lines(detail.refs, detail.referenced_by)
    if detail.comments:
        parts += ["", "── comments ──", *comment_lines(detail.comments)]
    return "\n".join(parts)
```

Replace `_issue_text` (lines 422-432) with:

```python
def _issue_text(detail: IssueDetail) -> str:
    issue = detail.issue
    status = issue.status if issue.close_reason is None else f"{issue.status}: {issue.close_reason}"
    parts = [f"{issue.title}  [{status}]  ({issue.id})"]
    if detail.blocks:
        parts.append("blocks: " + ", ".join(f"[[{card.title}]]" for card in detail.blocks))
    if issue.body:
        parts += ["", issue.body]
    parts += _reference_lines(detail.refs, detail.referenced_by)
    if detail.comments:
        parts += ["", "── comments ──", *comment_lines(detail.comments)]
    return "\n".join(parts)
```

- [ ] **Step 4: Write the `ref` group and register it**

Run `uv run xarch where unlit/cli/commands/refs.py` (`cli/`, rendering tier `tests/cli/commands/test_refs.py`). Create it:

```python
from collections.abc import Sequence
from pathlib import Path

import typer

from unlit.cli.commands.board import alien, nowhere, outside, reference_dict
from unlit.cli.dependencies import board_controller
from unlit.cli.terminal import refuse, render
from unlit.modules.board.contract import (
    AddRef,
    Alien,
    Nowhere,
    Outside,
    Reference,
    Referenced,
    Reflexive,
    RemoveRef,
    Unreferenced,
)

app = typer.Typer(help="Explicit references between entities.", no_args_is_help=True)

_Source = typer.Argument(..., metavar="SRC_ID", help="Referencing entity id.")
_Target = typer.Argument(..., metavar="DST_ID", help="Referenced entity id.")
_Pretty = typer.Option(False, "--pretty", "--human", help="Human-readable output.")


@app.command(name="add")
def add(ctx: typer.Context, src_id: str = _Source, dst_id: str = _Target, pretty: bool = _Pretty) -> None:
    """Add an explicit reference."""
    match board_controller(ctx).add_ref(AddRef(Path.cwd().resolve(), src_id, dst_id)):
        case Referenced(entity_id, refs):
            render(_answer(entity_id, refs), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Nowhere(missing_id):
            nowhere(missing_id, pretty=pretty)
        case Alien(foreign_id, kind, owner):
            alien(foreign_id, kind, owner, pretty=pretty)
        case Reflexive(entity_id):
            refuse("SelfReferenceError", f"{entity_id} can't reference itself", pretty=pretty)


@app.command(name="remove")
def remove(ctx: typer.Context, src_id: str = _Source, dst_id: str = _Target, pretty: bool = _Pretty) -> None:
    """Remove an explicit reference ([[links]] are managed by editing text)."""
    match board_controller(ctx).remove_ref(RemoveRef(Path.cwd().resolve(), src_id, dst_id)):
        case Unreferenced(entity_id, refs):
            render(_answer(entity_id, refs), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Nowhere(missing_id):
            nowhere(missing_id, pretty=pretty)
        case Alien(foreign_id, kind, owner):
            alien(foreign_id, kind, owner, pretty=pretty)


def _answer(entity_id: str, refs: Sequence[Reference]) -> dict[str, object]:
    return {"id": entity_id, "refs": [reference_dict(ref) for ref in refs]}
```

In `unlit/bootstrap/app.py`, add `from unlit.cli.commands import refs as refs_commands` (after the `projects` import of `unlit.cli.commands`) and, after `cli.add_typer(tags_commands.app, name="tag")`:

```python
    cli.add_typer(refs_commands.app, name="ref")
```

In `tests/cli/conftest.py`, add `from unlit.cli.commands import refs as refs_commands` (after the `projects` import) and, after `cli.add_typer(tags_commands.app, name="tag")`:

```python
        cli.add_typer(refs_commands.app, name="ref")
```

Run `uv run ruff check --fix`.

- [ ] **Step 5: Run the rendering tests to verify they pass**

Run: `uv run pytest tests/cli -q`
Expected: PASS.

- [ ] **Step 6: Write the acceptance tests**

Run `uv run xarch where tests/acceptance/test_refs.py` (acceptance tier). Create `tests/acceptance/test_refs.py`:

```python
import ast
import json
import sqlite3
from pathlib import Path

import pytest

from unlit.bootstrap.settings import Settings

NO_ENTITY = {"type": "EntityNotFoundError", "message": "no entity with id nope"}


def _data(result) -> object:
    assert (result.exit_code, result.stderr, result.stdout.count("\n")) == (0, "", 1)
    document = json.loads(result.stdout)
    assert (list(document), document["ok"]) == (["ok", "data"], True)
    return document["data"]


def _error(result) -> dict:
    assert (result.exit_code, result.stderr, result.stdout.count("\n")) == (1, "", 1)
    document = json.loads(result.stdout)
    assert (list(document), document["ok"], list(document["error"])) == (["ok", "error"], False, ["type", "message"])
    return document["error"]


def _shown(result) -> str:
    assert (result.exit_code, result.stderr) == (0, "")
    return result.stdout


def _refused(result) -> str:
    assert (result.exit_code, result.stderr) == (1, "")
    return result.stdout


def _sql(settings: Settings, sql: str, *parameters: object) -> list[tuple]:
    connection = sqlite3.connect(settings.data_dir / "unlit.db")
    try:
        rows = connection.execute(sql, parameters).fetchall()
        connection.commit()
        return rows
    finally:
        connection.close()


def _project(client, folder: Path, monkeypatch) -> dict:
    folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(folder)
    return _data(client(["init"]))


def _card(client, title: str) -> str:
    return _data(client(["add", "--title", title]))["id"]


def _entry(entity_id: str, kind: str | None, title: str | None, origin: str = "explicit") -> dict:
    return {"id": entity_id, "kind": kind, "title": title, "origin": origin}


@pytest.fixture
def home(client, tmp_path: Path, monkeypatch) -> dict:
    return _project(client, tmp_path / "home", monkeypatch)


@pytest.fixture
def away(client, tmp_path: Path, monkeypatch, home) -> dict:
    project = _project(client, tmp_path / "away", monkeypatch)
    card = _card(client, "Far")
    issue = _data(client(["issue", "open", "--title", "Far issue"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    return {"project": project, "card": card, "issue": issue}


def test_ref_add_shows_on_both_ends_and_ref_remove_takes_it_back(client, home):
    a, b = _card(client, "A"), _card(client, "B")
    added = _data(client(["ref", "add", a, b]))
    outgoing, incoming = _data(client(["show", a]))["refs"], _data(client(["show", b]))["referenced_by"]
    removed = _data(client(["ref", "remove", a, b]))
    after = (_data(client(["show", a]))["refs"], _data(client(["show", b]))["referenced_by"])
    assert (added, outgoing, incoming, removed, after) == (
        {"id": a, "refs": [_entry(b, "card", "B")]}, [_entry(b, "card", "B")], [_entry(a, "card", "A")], {"id": a, "refs": []}, ([], []))


def test_a_self_reference_is_refused_and_nothing_is_stored(client, home):
    a = _card(client, "A")
    assert (_error(client(["ref", "add", a, a])), _data(client(["show", a]))["refs"]) == (
        {"type": "SelfReferenceError", "message": f"{a} can't reference itself"}, [])


def test_a_repeated_add_or_remove_is_no_error(client, home):
    a, b = _card(client, "A"), _card(client, "B")
    adds = [_data(client(["ref", "add", a, b])) for _ in range(2)]
    removes = [_data(client(["ref", "remove", a, b])) for _ in range(2)]
    assert (adds, removes) == ([{"id": a, "refs": [_entry(b, "card", "B")]}] * 2, [{"id": a, "refs": []}] * 2)


def test_a_document_references_cards_ordered_by_id(client, tmp_path: Path, home):
    (tmp_path / "home" / "docs").mkdir()
    (tmp_path / "home" / "docs" / "notes.md").write_text("# Notes\n", encoding="utf-8")
    doc = _data(client(["doc", "add", "docs/notes.md"]))["id"]
    a, b = _card(client, "A"), _card(client, "B")
    _data(client(["ref", "add", doc, b]))
    answer = _data(client(["ref", "add", doc, a]))
    expected = sorted([_entry(a, "card", "A"), _entry(b, "card", "B")], key=lambda entry: entry["id"])
    assert (answer["refs"], _data(client(["show", doc]))["refs"], _data(client(["show", a]))["referenced_by"]) == (
        expected, expected, [_entry(doc, "document", "notes")])


def test_another_projects_source_is_refused_its_targets_accepted(client, home, away):
    mine, far, far_issue = _card(client, "Mine"), away["card"], away["issue"]
    foreign = {"type": "CardNotFoundError",
               "message": f"no card with id {far} in this project; it belongs to project away ({away['project']['id']})"}
    refused = [_error(client(["ref", *args])) for args in (["add", far, mine], ["remove", far, mine], ["add", far, far],
                                                          ["add", far, "nope"])]
    untouched = (_data(client(["show", mine]))["refs"], _data(client(["show", far]))["refs"])
    added = _data(client(["ref", "add", mine, far_issue]))
    incoming = [entry["id"] for entry in _data(client(["show", far_issue]))["referenced_by"]]
    assert (refused, untouched, added, incoming) == (
        [foreign] * 4, ([], []), {"id": mine, "refs": [_entry(far_issue, "issue", "Far issue")]}, [mine])


def test_an_unknown_source_is_no_entity_before_any_other_check(client, home):
    a = _card(client, "A")
    refused = [_error(client(["ref", *args])) for args in (["add", "nope", a], ["add", "nope", "nope"], ["remove", "nope", a])]
    assert (refused, _error(client(["ref", "add", a, "nope"]))) == ([NO_ENTITY] * 3, NO_ENTITY)


def test_ref_remove_checks_no_target(client, home):
    a = _card(client, "A")
    assert [_data(client(["ref", "remove", a, target])) for target in ("nope", a)] == [{"id": a, "refs": []}] * 2


def test_a_forgotten_target_reads_null_until_removed(client, home, away):
    mine, theirs = _card(client, "Mine"), away["card"]
    _data(client(["ref", "add", mine, theirs]))
    _data(client(["forget", "--project", away["project"]["id"]]))
    shown, text = _data(client(["show", mine]))["refs"], _shown(client(["show", mine, "--human"]))
    removed, again = _data(client(["ref", "remove", mine, theirs])), _error(client(["ref", "add", mine, theirs]))
    assert (shown, text, removed, again) == (
        [_entry(theirs, None, None)], f"Mine  [todo]  ({mine})\n\nrefs: not-found {theirs}\n", {"id": mine, "refs": []},
        {"type": "EntityNotFoundError", "message": f"no entity with id {theirs}"})


def test_deleting_either_end_removes_the_reference(client, home):
    a, b, c = _card(client, "A"), _card(client, "B"), _card(client, "C")
    _data(client(["ref", "add", a, b]))
    _data(client(["ref", "add", c, a]))
    _data(client(["delete", b]))
    _data(client(["delete", c]))
    shown = _data(client(["show", a]))
    assert (shown["refs"], shown["referenced_by"]) == ([], [])


def test_a_link_row_is_kept_by_ref_remove_and_shown_once_in_text(client, settings, home):
    a, b = _card(client, "A"), _card(client, "B")
    _data(client(["ref", "add", a, b]))
    _sql(settings, "INSERT INTO refs (src_id, dst_id, origin) VALUES (?, ?, 'link')", a, b)
    both, text = _data(client(["show", a]))["refs"], _shown(client(["show", a, "--human"]))
    removed = _data(client(["ref", "remove", a, b]))
    assert (both, text, removed) == (
        [_entry(b, "card", "B"), _entry(b, "card", "B", "link")], f"A  [todo]  ({a})\n\nrefs: B (card)\n",
        {"id": a, "refs": [_entry(b, "card", "B", "link")]})


def test_pretty_ref_add_its_refusal_and_the_show_texts(client, home):
    a, b = _card(client, "A"), _card(client, "B")
    added = ast.literal_eval(_shown(client(["ref", "add", a, b, "--pretty"])))
    refused = _refused(client(["ref", "add", a, a, "--human"]))
    texts = (_shown(client(["show", a, "--human"])), _shown(client(["show", b, "--human"])))
    assert (added, refused, texts) == (
        {"id": a, "refs": [_entry(b, "card", "B")]}, f"Error (SelfReferenceError): {a} can't reference itself\n",
        (f"A  [todo]  ({a})\n\nrefs: B (card)\n", f"B  [todo]  ({b})\n\nreferenced by: A (card)\n"))


@pytest.mark.parametrize("args", [
    pytest.param(["ref", "add"], id="add without ids"),
    pytest.param(["ref", "add", "A"], id="add without a target"),
    pytest.param(["ref", "remove", "A"], id="remove without a target"),
])
def test_a_missing_id_is_a_usage_error(client, home, args):
    result = client(args)
    assert (result.exit_code, result.stdout) == (2, "")


def test_ref_alone_shows_the_group_help(client, home):
    assert "Explicit references between entities." in client(["ref"]).output


@pytest.mark.parametrize("verb", ["add", "remove"])
def test_a_ref_command_outside_every_project_is_refused(client, tmp_path: Path, monkeypatch, home, verb):
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    monkeypatch.chdir(outside)
    assert _error(client(["ref", verb, "x", "y"])) == {
        "type": "ProjectNotFoundError", "message": f"no registered project at or above {outside.resolve()}; run `unlit init` there"}
```

- [ ] **Step 7: Run the acceptance tests to verify they pass**

Run: `uv run pytest tests/acceptance/test_refs.py -q`
Expected: PASS (17 tests). If `test_a_missing_id_is_a_usage_error` shows text on `stdout`, check how `tests/acceptance/test_issues.py::test_issue_open_without_a_title_is_a_usage_error` asserts the same and match it; do not change `terminal.py`.

- [ ] **Step 8: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `OK: no violations`.

- [ ] **Step 9: Commit**

```bash
git add unlit tests
git commit -m "feat: unlit ref add and remove, every card, issue and document detail and its show text answering its references"
```

---

### Task 3: `unlit issue open --ref`

**Files:**
- Modify: `unlit/modules/board/application/ports/issue_repo.py` (`open`, lines 8-12)
- Modify: `unlit/modules/board/adapters/db_issue_repo.py` (`open`, lines 15-30)
- Modify: `unlit/modules/board/application/services/issue_service.py` (errors import line 11; `open`)
- Modify: `unlit/modules/board/contract/commands.py` (`OpenIssue`, lines 72-77), `unlit/modules/board/contract/results.py` (`OpenIssueResult`)
- Modify: `unlit/modules/board/application/controller.py` (`open_issue`)
- Modify: `unlit/cli/commands/issues.py` (import lines 6, 9-27; `_Ref`; `open_issue` lines 42-57)
- Modify: `tests/fakes/fake_issue_repo.py` (`open`, lines 15-21)
- Modify: `tests/modules/board/adapters/test_db_issue_repo.py` (two tests appended after `test_open_with_an_id_that_is_no_entity_raises_writes_nothing_and_leaves_no_lock`)
- Modify: `tests/modules/board/application/test_open_issue.py`
- Modify: `tests/cli/commands/test_issues.py`
- Modify: `tests/acceptance/test_issues.py`

**Interfaces:**
- Consumes (Task 1): `FakeCardRepo.refs`; `Wired.refs.stored`; `Reference`; `an_issue_detail(..., refs=())`; `a_detail(..., refs=(), referenced_by=())`. Existing: `EntityNotFound(entity_id)`; `Nowhere(entity_id)`; `nowhere(entity_id, *, pretty)` in `board.py`.
- Produces:
  - `IssueRepo.open(project_id: str, issue: Issue, blocks: Sequence[str] = (), refs: Sequence[str] = ()) -> None` (and the same on `DbIssueRepo`, `FakeIssueRepo`).
  - `IssueService.open(cwd: Path, title: str, body: str | None, blocks: Sequence[str], refs: Sequence[str] = ()) -> IssueDetail`.
  - `OpenIssue(cwd: Path, title: str, body: str | None, blocks: tuple[str, ...], refs: tuple[str, ...] = ())`.
  - `OpenIssueResult = Opened | Outside | Nowhere | Missing`.

- [ ] **Step 1: Write the failing adapter tests**

In `tests/modules/board/adapters/test_db_issue_repo.py`, insert after `test_open_with_an_id_that_is_no_entity_raises_writes_nothing_and_leaves_no_lock`:

```python
def test_open_with_refs_stores_one_explicit_row_each_of_any_project_or_none(repo: DbIssueRepo, path: Path):
    repo.open(HOME.id, ISSUE, (), (LOW.id, FAR.id, UNKNOWN))
    assert _plain(path, "SELECT src_id, dst_id, origin FROM refs ORDER BY dst_id") == [
        (ISSUE.id, UNKNOWN, "explicit"), (ISSUE.id, LOW.id, "explicit"), (ISSUE.id, FAR.id, "explicit")]


def test_open_refused_mid_step_stores_neither_the_issue_nor_its_refs(repo: DbIssueRepo, path: Path):
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        repo.open(HOME.id, ISSUE, (UNKNOWN,), (LOW.id,))
    assert (_rows(path), _plain(path, "SELECT src_id FROM refs")) == (([], [], []), [])
```

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest tests/modules/board/adapters/test_db_issue_repo.py -q`
Expected: FAIL — `TypeError: DbIssueRepo.open() takes from 3 to 4 positional arguments but 5 were given`.

- [ ] **Step 3: Write the port and the adapter**

In `unlit/modules/board/application/ports/issue_repo.py`, replace `open` (lines 8-12) with:

```python
    def open(self, project_id: str, issue: Issue, blocks: Sequence[str] = (), refs: Sequence[str] = ()) -> None:
        """Store `issue` as an entity of the project whose id is `project_id`, with an `explicit` reference from it to
        each id of `refs`, of any project or of none, and an edge saying each card of `blocks` is blocked by it, all in
        one atomic step: the entity, the issue, every reference and every edge, or nothing, a refused row (an id given
        twice, a blocked id that is no entity) raising."""
        ...
```

In `unlit/modules/board/adapters/db_issue_repo.py`, replace `open` (lines 15-30) with:

```python
    def open(self, project_id: str, issue: Issue, blocks: Sequence[str] = (), refs: Sequence[str] = ()) -> None:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                connection.execute("INSERT INTO entities (id, kind, project_id) VALUES (?, 'issue', ?)", (issue.id, project_id))
                connection.execute(
                    f"INSERT INTO issues ({_COLUMNS}) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (issue.id, issue.title, issue.body, issue.status, issue.close_reason, issue.created_at, issue.updated_at),
                )
                connection.executemany(
                    "INSERT INTO refs (src_id, dst_id, origin) VALUES (?, ?, 'explicit')", [(issue.id, ref_id) for ref_id in refs]
                )
                connection.executemany(
                    "INSERT INTO blocked_by (card_id, blocks_on_id) VALUES (?, ?)", [(card_id, issue.id) for card_id in blocks]
                )
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
```

In `tests/fakes/fake_issue_repo.py`, replace `open` (lines 15-21) with:

```python
    def open(self, project_id: str, issue: Issue, blocks: Sequence[str] = (), refs: Sequence[str] = ()) -> None:
        if len(set(blocks)) < len(blocks):
            raise ValueError(f"a card is given twice for issue {issue.id}")
        if len(set(refs)) < len(refs):
            raise ValueError(f"a reference is given twice for issue {issue.id}")
        self._issues[issue.id] = (project_id, issue)
        self._cards.hold(project_id, issue.id, "issue", issue.title, issue.status)
        self._cards.refs |= {(issue.id, ref_id, "explicit") for ref_id in refs}
        for card_id in blocks:
            self._cards.block(card_id, issue.id)
```

- [ ] **Step 4: Run the adapter tests to verify they pass**

Run: `uv run pytest tests/modules/board/adapters/test_db_issue_repo.py -q`
Expected: PASS.

- [ ] **Step 5: Write the failing use-case tests**

In `tests/modules/board/application/test_open_issue.py`: change the helpers import to `from tests.modules.board.application.helpers import controller, wired`; add `DA_ID,` to the builders import (after `D1_ID,`); add `Nowhere,` (after `NextCards,`) and `Reference,` (after `Ready,`) to the contract import; add after `IA = an_issue_value(id=IA_ID, title="Far issue")`:

```python
DA = (AWAY.id, DA_ID, "document", "Far notes", None)
TO_C1 = Reference(C1_ID, "card", "Work", "explicit")
```

Append these rows at the end of the `test_open_issue` table (before its closing `])`):

```python
    pytest.param({"cards": ((HOME.id, C2),)}, OpenIssue(HERE, "q", None, (), (C2_ID, C2_ID)),
                 Opened(an_issue_detail(Q, refs=(Reference(C2_ID, "card", "Other", "explicit"),))),
                 id="a ref given twice is stored once (brd test_issues.py:110)"),
    pytest.param({"cards": ((HOME.id, C1),), "others": (DA,)}, OpenIssue(HERE, "q", None, (), (DA_ID, C1_ID)),
                 Opened(an_issue_detail(Q, refs=(TO_C1, Reference(DA_ID, "document", "Far notes", "explicit")))),
                 id="refs of any project and kind, ordered by id, not as given (brd test_project_scope.py:891)"),
    pytest.param({"cards": ((HOME.id, C1),)}, OpenIssue(HERE, "q", None, (C1_ID,), (C1_ID,)),
                 Opened(an_issue_detail(Q, blocks=(BlockedCard(C1_ID, "Work"),), refs=(TO_C1,))),
                 id="one card both referenced and blocked (brd test_issues.py:51)"),
    pytest.param({}, OpenIssue(HERE, "q", None, (), ("nope",)), Nowhere("nope"), id="a ref that is no entity (brd test_issues.py:58)"),
    pytest.param({}, OpenIssue(HERE, "q", None, ("nope",), ("nope",)), Nowhere("nope"), id="refs are checked before blocks"),
    pytest.param({"cards": ((HOME.id, C1),)}, OpenIssue(HERE, "q", None, (), (C1_ID, "nope")), Nowhere("nope"),
                 id="the first missing ref is named (brd test_project_scope.py:896)"),
    pytest.param({"cards": ((HOME.id, C1),)}, OpenIssue(HERE, "q", None, (), (C1_ID[:8],)), Nowhere(C1_ID[:8]), id="a ref prefix is no id"),
    pytest.param({"current": None}, OpenIssue(ELSEWHERE, "q", None, (), ("nope",)), Outside("/elsewhere"),
                 id="outside wins over a bad ref"),
```

Append at the end of the file:

```python
def test_a_refused_ref_writes_no_issue_and_no_reference():
    wiring = wired(cards=((HOME.id, C1),), refs=((C1_ID, GHOST, "link"),))
    wiring.board.open_issue(OpenIssue(HERE, "q", None, (C1_ID,), (C1_ID, "nope")))
    shown = wiring.board.show(ShowCard(HERE, C1_ID))
    assert (wiring.board.list_issues(ListIssues(HERE, None)), wiring.refs.stored, shown) == (
        Filed(()), {(C1_ID, GHOST, "link")}, Shown(a_detail(C1, refs=(Reference(GHOST, None, None, "link"),))))


def test_an_opened_issue_is_in_its_targets_referenced_by():
    board = controller(cards=((HOME.id, C1),))
    board.open_issue(OpenIssue(HERE, "q", None, (), (C1_ID,)))
    assert board.show(ShowCard(HERE, C1_ID)) == Shown(a_detail(C1, referenced_by=(Reference(str(AN_ID), "issue", "q", "explicit"),)))
```

- [ ] **Step 6: Run them to verify they fail**

Run: `uv run pytest tests/modules/board/application/test_open_issue.py -q`
Expected: FAIL — `TypeError: OpenIssue.__init__() takes 5 positional arguments but 6 were given`.

- [ ] **Step 7: Write the command, the result, the service and the controller**

In `unlit/modules/board/contract/commands.py`, replace `OpenIssue` (lines 72-77) with:

```python
@dataclass(frozen=True)
class OpenIssue:
    cwd: Path
    title: str
    body: str | None
    blocks: tuple[str, ...]
    refs: tuple[str, ...] = ()
```

In `unlit/modules/board/contract/results.py`, replace `OpenIssueResult = Opened | Outside | Missing` with:

```python
OpenIssueResult = Opened | Outside | Nowhere | Missing
```

In `unlit/modules/board/application/services/issue_service.py`, replace the errors import (line 11) with:

```python
from unlit.modules.board.domain.errors import CardNotFound, EntityNotFound, IssueInOtherProject, IssueNotFound
```

and `open` with:

```python
    def open(self, cwd: Path, title: str, body: str | None, blocks: Sequence[str], refs: Sequence[str] = ()) -> IssueDetail:
        project = self._project(cwd)
        ref_ids = tuple(dict.fromkeys(refs))
        graph = self._cards.graph()
        for ref_id in ref_ids:
            if ref_id not in graph:
                raise EntityNotFound(ref_id)
        card_ids = tuple(dict.fromkeys(blocks))
        for card_id in card_ids:
            if self._cards.get(card_id) is None:
                raise CardNotFound(card_id)
        now = self._clock.now().isoformat()
        issue = Issue(id=str(self._ids.new()), title=title, body=body, status="open", close_reason=None, created_at=now,
                      updated_at=now)
        self._issues.open(project.id, issue, card_ids, ref_ids)
        return self._detail(issue, project)
```

In `unlit/modules/board/application/controller.py`, replace `open_issue` with:

```python
    def open_issue(self, cmd: OpenIssue) -> OpenIssueResult:
        try:
            detail = self._issues.open(cmd.cwd, cmd.title, cmd.body, cmd.blocks, cmd.refs)
        except NoCurrentProject as error:
            return Outside(error.start)
        except EntityNotFound as error:
            return Nowhere(error.entity_id)
        except CardNotFound as error:
            return Missing(error.card_id)
        return Opened(detail)
```

- [ ] **Step 8: Run the use-case tests to verify they pass**

Run: `uv run pytest tests/modules/board -q`
Expected: PASS.

- [ ] **Step 9: Write the failing rendering tests**

In `tests/cli/commands/test_issues.py`, add `Nowhere,` to the contract import (after `Missing,`). Append a row to the `test_open` table:

```python
    pytest.param(Nowhere("nope"), _error("EntityNotFoundError", "no entity with id nope"), id="a ref that is no entity (brd issues.py:79)"),
```

append a row to the `test_pretty_open` table:

```python
    pytest.param(Nowhere("nope"), "Error (EntityNotFoundError): no entity with id nope\n", id="a ref that is no entity"),
```

append two rows to the `test_open_sends_the_resolved_working_directory_and_what_was_given` table:

```python
    pytest.param(["--title", "T", "--ref", "X", "--blocks", "a", "--ref", "Y"], lambda cwd: OpenIssue(cwd, "T", None, ("a",), ("X", "Y")),
                 id="refs in the order given, beside the blocked ids"),
    pytest.param(["--title", "T", "--ref", "X", "--ref", "X"], lambda cwd: OpenIssue(cwd, "T", None, (), ("X", "X")),
                 id="a repeated ref is sent as given, de-duplication is the service's"),
```

replace the table of `test_open_with_a_usage_error_does_not_ask_the_controller` (lines 129-132) with:

```python
@pytest.mark.parametrize("args, named", [
    pytest.param(["issue", "open"], "--title", id="without a title"),
])
```

and replace `test_open_help_explains_its_options` with:

```python
def test_open_help_explains_its_options_ref_between_body_and_blocks(client):
    shown = _plain(client()(["issue", "open", "--help"]).output)
    texts = ("Open an issue.", "Issue title.", "Issue body; may contain [].", "Id of a card/issue/document it references (repeatable).",
             "Id of a card it blocks while open (repeatable).", "Human-readable output.")
    flags = ("--title", "--body", "--ref", "--blocks", "--pretty", "--human")
    order = [shown.index(flag) for flag in ("--body", "--ref", "--blocks")]
    assert ([flag in shown for flag in flags], [text in shown for text in texts], order == sorted(order)) == (
        [True] * 6, [True] * 6, True)
```

- [ ] **Step 10: Run them to verify they fail**

Run: `uv run pytest tests/cli/commands/test_issues.py -q`
Expected: FAIL — `No such option: --ref` for the sent rows, no output for the `Nowhere` rows, `--ref` missing from the help.

- [ ] **Step 11: Write the `--ref` option**

In `unlit/cli/commands/issues.py`, replace line 6 with:

```python
from unlit.cli.commands.board import elsewhere, issue_detail, nowhere, outside
```

add `Nowhere,` to the contract import (after `Missing,`); add after `_Body = ...` (line 32):

```python
_Ref = typer.Option([], "--ref", help="Id of a card/issue/document it references (repeatable).")
```

and replace `open_issue` (lines 42-57) with:

```python
@app.command(name="open")
def open_issue(
    ctx: typer.Context,
    title: str = _Title,
    body: str | None = _Body,
    ref: list[str] = _Ref,
    blocks: list[str] = _Blocks,
    pretty: bool = _Pretty,
) -> None:
    """Open an issue."""
    match board_controller(ctx).open_issue(OpenIssue(Path.cwd().resolve(), title, body, tuple(blocks), tuple(ref))):
        case Opened(detail):
            render(issue_detail(detail), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Nowhere(missing_id):
            nowhere(missing_id, pretty=pretty)
        case Missing(card_id):
            refuse("CardNotFoundError", f"no card with id {card_id}", pretty=pretty)
```

- [ ] **Step 12: Run the rendering tests to verify they pass**

Run: `uv run pytest tests/cli -q`
Expected: PASS.

- [ ] **Step 13: Write the acceptance tests**

Append to `tests/acceptance/test_issues.py`:

```python
def test_issue_open_with_a_ref_and_a_block_on_one_card(client, home):
    card = _data(client(["add", "--title", "C"]))["id"]
    issue = _data(client(["issue", "open", "--title", "q", "--ref", card, "--blocks", card]))
    shown = _data(client(["show", card]))
    assert (issue["blocks"], [entry["id"] for entry in issue["refs"]], shown["referenced_by"], shown["status"]) == (
        [card], [card], [{"id": issue["id"], "kind": "issue", "title": "q", "origin": "explicit"}], "blocked")


@pytest.mark.parametrize("args", [
    pytest.param(["--ref", "nope"], id="an unknown ref (brd test_cli_issues.py:29)"),
    pytest.param(["--ref", "nope", "--blocks", "nope"], id="refs are checked before blocks"),
])
def test_issue_open_with_an_unknown_ref_is_refused_and_writes_nothing(client, settings, home, args):
    error = _error(client(["issue", "open", "--title", "q", *args]))
    written = (_data(client(["issue", "list"])), _sql(settings, "SELECT src_id FROM refs"), _sql(settings, "SELECT id FROM issues"))
    assert (error, *written) == (
        {"type": "EntityNotFoundError", "message": "no entity with id nope"}, [], [], [])


def test_issue_open_with_a_good_and_a_bad_ref_writes_nothing(client, settings, home):
    card = _data(client(["add", "--title", "C"]))["id"]
    error = _error(client(["issue", "open", "--title", "q", "--ref", card, "--ref", "nope", "--blocks", card]))
    assert (error, _sql(settings, "SELECT src_id FROM refs"), _data(client(["show", card]))["status"]) == (
        {"type": "EntityNotFoundError", "message": "no entity with id nope"}, [], "todo")


def test_issue_open_may_reference_another_projects_card(client, tmp_path: Path, monkeypatch, home):
    _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "Far"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    issue = _data(client(["issue", "open", "--title", "q", "--ref", far]))["id"]
    refs = [entry["id"] for entry in _data(client(["show", issue]))["refs"]]
    assert (refs, [entry["id"] for entry in _data(client(["show", far]))["referenced_by"]]) == ([far], [issue])


def test_a_document_referenced_by_an_issue_names_it_in_its_text(client, tmp_path: Path, home):
    (tmp_path / "home" / "docs").mkdir()
    (tmp_path / "home" / "docs" / "d.md").write_text("x", encoding="utf-8")
    doc = _data(client(["doc", "add", "docs/d.md"]))["id"]
    _data(client(["issue", "open", "--title", "Q", "--ref", doc]))
    assert _shown(client(["show", doc, "--human"])) == f"d  [ok]  ({doc})\npath: docs/d.md\n\nx\n\nreferenced by: Q (issue)\n"


def test_a_pretty_refused_ref_is_one_error_line(client, home):
    assert _refused(client(["issue", "open", "--title", "Q", "--ref", "nope", "--human"])) == (
        "Error (EntityNotFoundError): no entity with id nope\n")
```

- [ ] **Step 14: Run the acceptance tests to verify they pass**

Run: `uv run pytest tests/acceptance/test_issues.py -q`
Expected: PASS.

- [ ] **Step 15: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `OK: no violations` (`scenario-coverage` finds the new `Nowhere` row of `OpenIssueResult` in `test_open_issue.py`).

- [ ] **Step 16: Commit**

```bash
git add unlit tests
git commit -m "feat: unlit issue open --ref, the issue's references stored with it, checked before its blocked cards"
```

---

## Self-review (planner)

- **Spec coverage.** `Reference`, the details' two fields, `SelfReference` → Task 1 Step 3 + `test_published.py`. `RefRepo`, `DbRefRepo` (`INSERT OR IGNORE`, `explicit`-only delete, `LEFT JOIN` reads in `brd`'s order, `None` for no entity) → Task 1 Steps 5-8. `FakeRefRepo` with the rows held by `FakeCardRepo`, `delete`/`drop` removing them → Step 9. `RefService` with the check order (project → source exists → owned → target exists → self; `remove` checks no target) → Step 12 + the add/remove tables. Every detail filled by the card, issue and document services (document summary unchanged: `document_summary` untouched in Task 2), `show` global → Step 12 + the show rows and one row in each detail table. Deletes removing rows both ways → existing adapters (unchanged) + `test_delete_card.py` tests + acceptance. `AddRef`/`RemoveRef`, the three variants and two unions, the controller and constructors, `app.py` and `wired` → Task 1. `reference_dict` shared by the three details and `refs.py`, the `refs:`/`referenced by:` lines through `_reference_lines` (de-duplicated by id, `not-found {id}`, before comments), the `ref` group with its helps and order, its wiring in `app.py` and `tests/cli/conftest.py`, rendering and acceptance (social, repeat, scoping, forgotten target, delete, pretty, usage, outside) → Task 2. `IssueRepo.open` refs in its transaction (refs inserted before blocks, so a refused edge rolls them back), the service check before blocks, `OpenIssue.refs`, `Nowhere` in `OpenIssueResult`, `--ref` between `--body` and `--blocks`, the removed usage-error row, and the scenarios running `issue open --ref` → Task 3.
- **Refinements of the spec, within its leeway.** Three tasks instead of two (Task 1 module, Task 2 CLI group and rendering, Task 3 `issue open --ref`), each passing the gates alone; until Task 2 the CLI keeps printing `[]` for the lists. The acceptance scenarios for `show`, `delete` and `forget` with references live in `tests/acceptance/test_refs.py` (the `ref` group's file) rather than in `test_cards.py`/`test_documents.py`, since every one of them starts with `ref add`; the `issue open --ref` ones are in `test_issues.py`. `DocumentService` gains a private `_detail` so the three detail constructions are one. The `remove` docstring is pinned in the help as Typer renders it (`([] are …)`), as `--body`'s `[[links]]` already is.
- **Placeholders.** None: every code step shows the code.
- **Type consistency.** `Reference(id, kind, title, origin)`; `RefRepo.add/remove(src_id, dst_id)`, `outgoing/incoming(entity_id)`; `RefService.add/remove(cwd, src_id, dst_id)`; `AddRef/RemoveRef(cwd, src_id, dst_id)`; `Referenced/Unreferenced(entity_id, refs)`, `Reflexive(entity_id)`; `BoardController(..., tags, refs)`, `add_ref`, `remove_ref`; `FakeCardRepo.refs`, `FakeRefRepo.stored`, `Wired.refs`; `IssueRepo.open(project_id, issue, blocks=(), refs=())`; `OpenIssue(cwd, title, body, blocks, refs=())`; `reference_dict` — used with these names in every task.
<!-- task-pipeline: validated -->
