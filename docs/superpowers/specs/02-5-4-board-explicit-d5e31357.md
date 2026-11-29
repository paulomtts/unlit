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
