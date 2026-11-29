# 02.5.3 board: tags — spec

Card `f66e3f2c`, story 5 (Documents, tags and references) of phase 02, third subtask. Built on 02.5.2 (`doc update`,
`doc restore`, present at `870bc4b`). Parent design: `docs/superpowers/specs/2026-11-28-phase-02-board-design.md`
(cited as *design*, by line). Previous specs: `docs/superpowers/specs/02-5-1-board-doc-add-c39894b1.md` (*02.5.1*) and
`docs/superpowers/specs/02-5-2-board-doc-update-f0f0b597.md` (*02.5.2*), by line. Source ported: `/home/mtts/Code/brd`
at `b2635ed`, read-only (cited as `brd:<file>:<line>`).

## Intent

Tags on documents, with both renderings:

- **`unlit tag add ID TAG...`** and **`unlit tag remove ID TAG...`** add or remove tags of one document of the current
  project and answer `{"id": ID, "tags": [...]}`, the document's tags after the change, sorted.
- **`unlit tag list [ID]`**: with `ID`, `{"id": ID, "tags": [...]}` for that entity of the current project; without,
  `[{"tag": T, "count": N}, ...]` over the current project's entities, sorted by tag.
- **`unlit doc add PATH --tag T`** (repeatable) registers the document with those tags.
- **`unlit doc list --tag T`** (repeatable) lists only documents that have every tag given.
- Every document summary (`doc add/list/update/restore`, `show`) answers the document's real tags in place of the `[]`
  02.5.1 hard-coded (02.5.1 l. 57-62; `unlit/cli/commands/board.py:282-286`), and the `--pretty` text shows them.

Only documents take tags (`NotTaggableError`). A tag is normalised as `brd`'s, and every tag of a command is validated
before any is written (`InvalidTagError`).

Out of scope: references, links, `[[link]]` rendering, export/import, the root help's command order. See "Out of scope".

## Inherited constraints

| Constraint | Source |
|---|---|
| Rewrite into the rings, not a copy; `brd`'s tests ported as scenarios | design l. 32-35 |
| Board behaviour is not changed; oddities are ported as they are and listed | design l. 48 |
| Same JSON envelope, field names, `error.type`, exit codes, `--pretty` text; ids and timestamps compared by shape | design l. 17-22 |
| One JSON line on stdout, errors included; `error.type` is `brd`'s class name; exit 0 or 1; `--pretty`/`--human` give `brd`'s text | design l. 153-157 |
| A command acts on the current project; a foreign id is refused with the owner's name; `show` is global | design l. 138-141 |
| Ids are full uuid4 strings matched exactly; no prefix matching | design l. 132 |
| Tag parsing is a domain rule with a unit table | design l. 161 |
| Use case: one Given/When/Then table over the controller with fakes, a row per `Result` variant; adapter on a real SQLite file; commands: rendering and acceptance | design l. 159-167 |
| The working directory read in `cli/` and passed in | design l. 120-121 |
| No SQL or file access outside `adapters/` and `platform/` | design l. 60-61 |
| Schema unchanged: `tags(entity_id → entities ON DELETE CASCADE, tag, PK(entity_id, tag))`, `unlit/platform/sql/tables/tags.py`, created by `bootstrap/migrations/v0001_brd_schema.py` | design l. 113-115 |
| The document summary, its key order, the sync and the path rules, as 02.5.1 and 02.5.2 fixed them | 02.5.1 l. 55-137; 02.5.2 l. 83-94 |
| The foreign-entity message is `foreign_message(what, id, owner)` (`unlit/cli/commands/board.py:273-275`) | 02.4.3; 02.5.2 l. 38 |
| No loosening, no baseline, no edit of `tests/architecture/test_rules.py` or the profile | design l. 57-59; `AGENTS.md` |
| The three gates pass with this subtask alone; it is a vertical slice | design l. 67-71; card |
| No `#` comments in `unlit/` or `tests/`; docstrings state a contract only; no new runtime dependency | design l. 65-66, 72-73; card |
| Do not push, do not run `uv tool install`, do not touch `~/.local` | card |

## Behaviour ported from `brd`

Sources: `brd:src/brd/tags.py:1-70`, `brd:src/brd/cli/tags.py:1-54`, `brd:src/brd/cli/docs.py:13-57`,
`brd:src/brd/documents.py:140-167`, `brd:src/brd/entities.py:16,22-69`, `brd:src/brd/pretty.py:78-81,103-107`,
`brd:src/brd/views.py:64`.

### Normalising a tag (`brd:tags.py:7-16`)

`normalise(raw)`: `raw.strip()`, then remove **one** leading `#`, then `.lower()`; the result must match
`^[a-z0-9][a-z0-9_/-]*$` (Python `re.match`), else `InvalidTagError`, exactly
`invalid tag {raw!r}: use lowercase letters, digits, '-', '_' and '/'` with the **raw** value as typed (its `repr`, so
`'bad tag'` in single quotes, `'émoji'` unescaped). Examples (`brd:tests/test_tags.py:8-19`): `Design` → `design`;
`#design/parser` → `design/parser`; ` wip-2_x ` → `wip-2_x`; `#WIP` → `wip`. Refused: `""`, `#`, `-lead`, `has space`,
`émoji`, `a.b`, `##x` (one `#` only).

Oddities ported as they are: `str.lower()` is Unicode, so a character whose lower case is ASCII (`K`, U+212A KELVIN
SIGN → `k`) is accepted and stored as its ASCII form; whitespace inside the strip (`" x "`) is dropped, a `#` after it
(`" #x"`) is removed.

### Requiring a taggable document (`brd:tags.py:19-22`, `brd:entities.py:34-69`)

`tag add` and `tag remove` run these checks, in exactly this order, all before any write:

1. **The current project** of `Path.cwd().resolve()`; none → `ProjectNotFoundError`,
   ``no registered project at or above {start}; run `unlit init` there``.
2. **Existence**: no entity (card, issue or document, of any project) has exactly `ID` → `EntityNotFoundError`,
   exactly `no entity with id {ID}`.
3. **Ownership**: an entity of another project → `<Kind>NotFoundError` by its kind (`card` → `CardNotFoundError`,
   `issue` → `IssueNotFoundError`, `document` → `DocumentNotFoundError`), exactly `foreign_message(kind, ID, owner)`:
   `no {kind} with id {ID} in this project; it belongs to project {owner.name} ({owner.id})`.
4. **Capability**: not a document → `NotTaggableError`, exactly `{kind}s can't be tagged` (`cards can't be tagged`,
   `issues can't be tagged`).
5. **Every tag normalised**, in the order given; the first refused → `InvalidTagError` (above), nothing written.

So a foreign document with a bad tag answers `DocumentNotFoundError` (`brd:tests/test_project_scope.py:588-590`), a
foreign card `CardNotFoundError` (`:600-602`), an own card with a bad tag `NotTaggableError`.

### `unlit tag add` (`brd:tags.py:38-48`)

After the checks, every normalised tag is stored in **one** atomic write; a tag the document already has, or one given
twice, is ignored (`INSERT OR IGNORE`). Answer `{"id": ID, "tags": [...]}`: the document's tags as stored after the
write, ascending by tag. `tag add D B a b` → `["a", "b"]` (`brd:tests/test_tags.py:22-24`). No document sync.

### `unlit tag remove` (`brd:tags.py:51-61`)

After the checks, every normalised tag is removed in one atomic write; a tag the document does not have is ignored.
Answer as `tag add`: `tag remove D a missing` on `[a, b]` → `["b"]` (`brd:tests/test_tags.py:25`). No sync.

### `unlit tag list [ID]` (`brd:tags.py:25-35,64-70`, `brd:cli/tags.py:42-54`)

- **With `ID`**: the current project, existence (`EntityNotFoundError`), ownership (`<Kind>NotFoundError`, foreign
  message) — **no capability check**. Answer `{"id": ID, "tags": [...]}` ascending; an own card or issue answers
  `{"id": ID, "tags": []}`.
- **Without `ID`**: the current project, then `[{"tag": T, "count": N}, ...]`: for each tag held by at least one entity
  **owned by the current project**, the number of those entities holding it, ascending by tag, keys in that order; `[]`
  when there is none. Another project's tags never count (`brd:tests/test_project_scope.py:904-913`).

No sync in either form.

### `unlit doc add --tag` (`brd:documents.py:140-167`, `brd:cli/docs.py:13-33`)

Option `--tag`, a `list[str]` defaulting to empty, repeatable, help `Tag (repeatable).`. Order: the current project →
02.5.1's path rules → duplicate path/stem → **every `--tag` normalised** (`InvalidTagError`, raw value) → read, backup,
row → the tags stored. An invalid tag writes **nothing**: no row, no backup, no tag (`brd:tests/test_documents.py:78-83`).
The answer's `tags` are the stored ones, sorted and without repeats: `--tag design --tag '#WIP'` → `["design", "wip"]`
(`brd:tests/test_cli_docs.py:21-24`); `--tag '#Design'` → `["design"]` (`brd:tests/test_documents.py:40-43`).

### `unlit doc list --tag` (`brd:cli/docs.py:36-57`)

Option `--tag`, repeatable, help `Only documents with this tag (repeatable: all must match).`. Order: the current
project → **every `--tag` normalised** (`InvalidTagError` **before any sync**: no backup refreshed, no hash stored) →
sync every document of the project (02.5.1) → `--missing` filter → keep only documents holding **all** wanted tags
(an empty list keeps all). Order of the list unchanged (02.5.1). `doc list --tag x --tag y` with `a` tagged `x y` and
`b` tagged `x` → `[a]` (`brd:tests/test_cli_docs.py:36-41`).

### Tags in every document summary (`brd:views.py:64`)

The `tags` key (02.5.1's key order unchanged) holds the document's stored tags ascending, for `doc add`, `doc list`,
`doc update`, `doc restore` and `show` (JSON summary and detail). `show` is global: a foreign document's tags are shown
(`brd:tests/test_cli.py:1261-1267`, `brd:tests/test_project_scope.py:916-918`). `delete` of a document removes its tags
(the `ON DELETE CASCADE` already in the schema); its answer is unchanged.

### `--pretty` / `--human` text

- **`tag add`, `tag remove`, `tag list ID`**: `str({'id': ..., 'tags': [...]})` on one line; **`tag list`**: `str` of
  the list of dicts, or an empty line for `[]` (`unlit/cli/terminal.py:20-28` `render`, unchanged).
- **`doc list`**: a tagged document's line gets `"  " + " ".join(f"#{t}")` appended:
  `{id}  [ok]  a  (docs/a.md)  #x` (`brd:pretty.py:103-107`, `brd:tests/test_pretty.py:41-46`). Untagged: unchanged.
- **`show` of a document**: a line `tags: #a #b` right after `path: ...`, only when tagged (`brd:pretty.py:78-81`,
  `brd:tests/test_pretty.py:34`).
- **`doc add`**: `str(<summary dict>)`, now with its tags.
- **Refusals**: `Error ({type}): {message}`, exit 1.

### The `tag` group (`brd:cli/tags.py`)

`typer.Typer(help="Tag documents.", no_args_is_help=True)`, registered as `tag`. Commands in this order:

| command | docstring | arguments |
|---|---|---|
| `add` | `Add tags.` | `ENTITY_ID` (required, help `Document id.`), `TAG...` (variadic, required, help `Tags to add.`), `--pretty/--human` (help `Human-readable output.`) |
| `remove` | `Remove tags.` | `ENTITY_ID` (help `Document id.`), `TAG...` (help `Tags to remove.`), `--pretty/--human` |
| `list` | `List one entity's tags, or every tag in the project with counts.` | `[ENTITY_ID]` (optional, help `Only this entity's tags.`), `--pretty/--human` |

A missing `ENTITY_ID` or `TAG` on `add`/`remove` is a Typer usage error, exit 2, no envelope, controller not called.
`unlit tag` alone shows the group help. `doc update --tag` stays a usage error (`brd` has no such option).

## Required outcome

Run `uv run xarch where <path>` before creating each file (checked during explore for every new file below). Names are
the spec's; the planner may refine them within `docs/project/architecture.md` §8.8 (a `Result` variant is one word;
unions `<Verb><Noun>Result`; no reuse of a taken variant name for another meaning: the 52 names in
`unlit/modules/board/contract/results.py`, `Added` … `Diverged`, are taken).

### 1. Domain — `unlit/modules/board/domain/`

- `tag.py` (new, unit tier at `tests/modules/board/domain/test_tag.py`): the normalisation rule above, as a validated
  value shaped like `StoredStatus` (`status.py`): a frozen dataclass, e.g. `Tag(raw: str)`, raising `InvalidTag(raw)`
  on construction and answering the normalised text, e.g. as a `value` property. **Not a top-level function**:
  `domain/` holds only classes (`parts.domain.holds`), and `xarch check --strict` fails on one. No I/O.
- `errors.py`: `NotTaggable(kind: str)` and `InvalidTag(tag: str)` (the raw value), written as the existing ones
  (`errors.py:109-114`). Reused: `NoCurrentProject`, `EntityNotFound`, `EntityInOtherProject`. `brd`'s type names appear
  only in `cli/`.
- `published.py`: `DocumentDetail` gains `tags: tuple[str, ...] = ()` (last, defaulted, as `CardDetail.comments`);
  new `TagCount(tag: str, count: int)`, re-exported by `contract/__init__.py`.

### 2. Port, adapter, fake

- `application/ports/tag_repo.py` (new): `TagRepo` Protocol: `on(entity_id: str) -> tuple[str, ...]` (ascending);
  `add(entity_id: str, tags: Sequence[str]) -> None` (one atomic write, existing pairs ignored);
  `remove(entity_id: str, tags: Sequence[str]) -> None` (one atomic write, absent pairs ignored);
  `counts(project_id: str) -> tuple[TagCount, ...]` (only entities the project owns, ascending by tag).
- `adapters/db_tag_repo.py` (new): `DbTagRepo(SqliteClient)`, as `db_document_repo.py` (`connect()`, `BEGIN IMMEDIATE`,
  commit, rollback on error): `INSERT OR IGNORE`, `DELETE ... WHERE entity_id = ? AND tag = ?`,
  `SELECT tag ... ORDER BY tag`, counts by `JOIN entities ON entities.id = tags.entity_id AND entities.project_id = ?
  GROUP BY tag ORDER BY tag`.
- `tests/fakes/fake_tag_repo.py` (new): `FakeTagRepo`, holding `(entity_id, tag)` pairs, seeded from the test; counts
  read ownership from the `FakeCardRepo` it is given (as `FakeDocumentRepo` is given it).

### 3. Services — `unlit/modules/board/application/services/`

- `tag_service.py` (new): `TagService(tags: TagRepo, cards: CardRepo, current: CurrentProject)` with
  `add(cwd, entity_id, tags) -> tuple[str, ...]`, `remove(cwd, entity_id, tags) -> tuple[str, ...]`,
  `on(cwd, entity_id) -> tuple[str, ...]`, `counts(cwd) -> tuple[TagCount, ...]`, the checks above in order. Existence,
  ownership and kind from `cards.graph()` as `CommentService._owned` (`comment_service.py:67-73`), with a
  `_TAGGABLE = ("document",)`.
- `document_service.py`: the constructor gains a `TagRepo`; `add(cwd, path, title, tags: Sequence[str] = ())` normalises
  after `_placed` and before `backups.write`, then stores the tags after `documents.add` when there are any;
  `list_documents(cwd, missing, tags: Sequence[str] = ())` normalises after the current project and before `sync_all`,
  and filters after `--missing`. Every `DocumentDetail` it builds (`add`, `_sync`, `restore`) carries `tags.on(id)`,
  so `sync_all`, `update` and `show` (through `card_service.py`'s use of `sync_all`) answer them.

### 4. Contract — `unlit/modules/board/contract/`

- `commands.py`: `AddDocument` gains `tags: tuple[str, ...] = ()`, `ListDocuments` gains `tags: tuple[str, ...] = ()`
  (defaults spare existing constructions); new `AddTags(cwd: Path, entity_id: str, tags: tuple[str, ...])`,
  `RemoveTags(cwd, entity_id, tags)`, `ListTags(cwd: Path, entity_id: str | None)`.
- `results.py` (names indicative, all untaken): `Tagged(entity_id: str, tags: tuple[str, ...])` (add),
  `Untagged(entity_id, tags)` (remove), `Labels(entity_id, tags)` (list with an id), `Tally(counts: tuple[TagCount,
  ...])` (list without), `Untaggable(kind: str)`, `Malformed(tag: str)`. Unions:
  - `AddTagsResult = Tagged | Outside | Nowhere | Alien | Untaggable | Malformed`;
  - `RemoveTagsResult = Untagged | Outside | Nowhere | Alien | Untaggable | Malformed`;
  - `ListTagsResult = Labels | Tally | Outside | Nowhere | Alien`;
  - `AddDocumentResult` and `ListDocumentsResult` gain `| Malformed`.
- `__init__.py`: every new name in the imports and `__all__`.

### 5. Controller — `unlit/modules/board/application/controller.py`

`BoardController.__init__` gains the `TagService` (constructors: `unlit/bootstrap/app.py:63-66`,
`tests/modules/board/application/helpers.py:55-62`; `wired` gains `tags: Iterable[tuple[str, str]] = ()` and `Wired`
exposes the fake). New `add_tags`, `remove_tags`, `list_tags` (`entity_id is None` → `Tally`, else `Labels`):
`NoCurrentProject` → `Outside`, `EntityNotFound` → `Nowhere`, `EntityInOtherProject` → `Alien`, `NotTaggable` →
`Untaggable`, `InvalidTag` → `Malformed`. `add_document`, `list_documents` gain `InvalidTag` → `Malformed`.

### 6. CLI — `unlit/cli/commands/tags.py` (new), `documents.py`, `board.py`; wiring

- `tags.py`: the group above, modelled on `comments.py` (module-level `typer.Argument`/`Option` constants, `match` on
  every variant, `board_controller(ctx)`, `Path.cwd().resolve()`); `Tagged`/`Untagged`/`Labels` →
  `{"id": id, "tags": list(tags)}`; `Tally` → `[{"tag": c.tag, "count": c.count}, ...]`; `Nowhere(i)` →
  `EntityNotFoundError`, `no entity with id {i}`; `Alien(i, k, o)` → `<Kind>NotFoundError`, `foreign_message(k, i, o)`;
  `Untaggable(k)` → `NotTaggableError`, `{k}s can't be tagged`; `Malformed(t)` → `InvalidTagError`,
  `` f"invalid tag {t!r}: use lowercase letters, digits, '-', '_' and '/'" ``.
- The kind → error-type map (`comments.py:33`) and the `Nowhere`/`Alien` refusals become shared helpers in `board.py`
  (as `outside`, `abroad`, `foreign_message` are), used by `comments.py` and `tags.py`; so is the `Malformed` refusal,
  used by `tags.py` and `documents.py`. No copy, to keep `no-duplicates` clean; `board.py` imports neither.
- `documents.py`: `--tag` on `add` and `list` (`list[str]`, default `[]`, helps above), sent as tuples, declared in
  `brd`'s option order (`add`: `--title`, `--tag`, `--pretty`; `list`: `--tag`, `--missing`, `--pretty`); the `Malformed`
  arm; `_lines` (`:127-129`) appends the `#tag` suffix.
- `board.py`: `document_summary` answers `list(detail.tags)` (its docstring no longer says "no tags yet");
  `_document_text` adds the `tags:` line after `path:` when tagged.
- `cli.add_typer(tags_commands.app, name="tag")` after `doc` in `unlit/bootstrap/app.py:~75` and
  `tests/cli/conftest.py:~38`.

No change to the schema, migrations, `terminal.py`, `main.py`, the profile, the guard test.

## Tests

Conventions as 02.5.2 l. 225-227: `pytest.mark.parametrize` with `pytest.param(..., id=...)`, `brd` origins in ids, no
branches in a test body, literal ids, builders `HOME`, `AWAY`, `ROOT`, `D1` (of `HOME`), `DA` (of `AWAY`), `C1`, an
issue `I1`; `helpers.wired(...)` for tests that read the fakes after the call. `a_doc_detail` gains a `tags` passthrough.

**unit — `tests/modules/board/domain/test_tag.py` (new).** Reason: a pure domain rule, no port (design l. 161; unit tier
by `xarch where`). Table of accepted rows (`Design`, `#design/parser`, ` wip-2_x `, `#WIP`, `0`, `a/b-c_d`, the Kelvin
sign `K` → `k`) and refused rows (`""`, `#`, `##x`, `-lead`, `_x`, `/x`, `has space`, `émoji`, `a.b`, `a\tb`), each
refusal carrying the raw value; one test pins the exact message for `'bad tag'`.

**integration — `tests/modules/board/application/test_add_tags.py`, `test_remove_tags.py`, `test_list_tags.py` (new).**
Reason: each use case's `Result` table through the controller with fakes (design l. 162-163).

`AddTags(cwd, id, tags)`:

| id | given | when | then |
|---|---|---|---|
| adds sorted, deduped (`brd:test_tags.py:24`) | `D1` | `(ROOT, D1, ("B","a","b"))` | `Tagged(D1, ("a","b"))` |
| normalises (`brd:test_cli_docs.py:21-24`) | `D1` | `("Design","#wip")` | `Tagged(D1, ("design","wip"))` |
| keeps existing (`brd:test_cli_docs.py:88-93`) | `D1` tagged `one` | `("two","one")` | `Tagged(D1, ("one","two"))` |
| outside every project | `current=None` | any | `Outside(...)` |
| unknown (`brd:test_cli_social.py:45`) | — | `(ROOT, "nope", ("x",))` | `Nowhere("nope")` |
| a card (`brd:test_cli_social.py:44`, `test_tags.py:36-39`) | `C1` | `(ROOT, C1, ("x",))` | `Untaggable("card")` |
| an issue | `I1` | `(ROOT, I1, ("x",))` | `Untaggable("issue")` |
| a card with a bad tag | `C1` | `("bad tag",)` | `Untaggable("card")` |
| foreign document (`brd:test_project_scope.py:584-586`) | `DA` | `(ROOT, DA, ("x",))` | `Alien(DA, "document", AWAY)` |
| foreign document, bad tag (`:588-590`) | `DA` | `("bad tag",)` | `Alien(DA, "document", AWAY)` |
| foreign card (`:600-602`) | a card of `AWAY` | `("x",)` | `Alien(id, "card", AWAY)` |
| invalid, raw kept (`brd:test_tags.py:29-33`) | `D1` | `("good","bad tag")` | `Malformed("bad tag")` |

Beside it on `wired()`'s fakes: after `Malformed` the document has no tags (`good` not stored); after every refusal the
tag store is unchanged. That a batch is one write is the adapter test's to prove (below), not a call count here.

`RemoveTags`: removes and ignores absent (`brd:test_tags.py:25`: `[a,b]`, remove `("a","missing")` → `Untagged(D1,
("b",))`); normalises (`#A` removes `a`); `Outside`, `Nowhere`, `Untaggable("card")`, `Alien` (foreign document,
`brd:test_project_scope.py:592-594`), `Malformed("bad tag")` with `a` still stored afterwards.

`ListTags`: `(ROOT, D1)` tagged `b` → `Labels(D1, ("b",))` (`brd:test_tags.py:26`); own card → `Labels(C1, ())`;
`(ROOT, None)` with `D1` `x y` and `D2` `x` → `Tally((TagCount("x",2), TagCount("y",1)))` (`brd:test_tags.py:42-47`);
no tags → `Tally(())` (`brd:test_cli_social.py:46`); only the project's entities counted
(`brd:test_project_scope.py:904-913`: `pd` `x`, foreign `qd` `x`, foreign `qd2` `x y` → `Tally((TagCount("x",1),))`);
`Outside` (with and without id); `Nowhere("nope")`; foreign document `Alien(DA, "document", AWAY)`
(`brd:test_project_scope.py:596-598`).

**integration — `test_add_document.py`, `test_list_documents.py`, `test_show_card.py` (extended).**
- `AddDocument(..., tags=("design","#WIP"))` → `Tracked` whose detail's tags are `("design","wip")`
  (`brd:test_documents.py:40-43`); `tags=("bad tag",)` → `Malformed("bad tag")`; and a standalone test: after it no
  row, no backup, no tag (`brd:test_documents.py:78-83`); a bad path with a bad tag answers the path refusal (path
  rules first).
- `ListDocuments(..., tags=("x","y"))` keeps only `D1` (`brd:test_cli_docs.py:36-41`); `tags=("X",)` matches `x`;
  with `missing=True` both filters apply; `tags=("bad tag",)` → `Malformed`, and a standalone test: an edited source's
  backup and stored hash are untouched (normalised before the sync); every listed detail carries its tags.
- `doc update`/`doc restore` answers carry the stored tags (one row each in their tables).
- `show` of `D1` tagged `x` carries `("x",)`; of `DA` from `HOME` carries `DA`'s tags
  (`brd:test_project_scope.py:916-918`).

**unit (adapter) — `tests/modules/board/adapters/test_db_tag_repo.py` (new).** Reason: the SQL on a real SQLite file
(design l. 164); fixtures as `test_db_document_repo.py:65-90`. `add` stores and ignores repeats and existing pairs;
`on` ascending; `remove` deletes given pairs and ignores absent ones; `counts` covers only the project's entities,
ascending, `()` when none; deleting a document's row removes its tags (cascade); `add` with a pair whose entity does
not exist raises `sqlite3.IntegrityError` and stores none of the batch (one transaction).

**rendering — `tests/cli/commands/test_tags.py` (new), `test_documents.py`, `test_board.py` (extended).** Reason: what
each `Result` shows, `Mock(spec=BoardController)`, output only.
- Each `AddTagsResult`, `RemoveTagsResult`, `ListTagsResult` variant, JSON and pretty: `Tagged` →
  `{"id": D1, "tags": ["a","b"]}` and `{'id': '…', 'tags': ['a', 'b']}`; `Tally` → `[{"tag":"x","count":2}]`, and
  `Tally(())` pretty → an empty line; each refusal's type and exact message (`Alien` for each kind:
  `CardNotFoundError`, `IssueNotFoundError`, `DocumentNotFoundError`; `Malformed("bad tag")` →
  `invalid tag 'bad tag': use lowercase letters, digits, '-', '_' and '/'`).
- Sent commands: `tag add ID a b` → `AddTags(cwd, ID, ("a","b"))`; `tag list` → `ListTags(cwd, None)`; `tag list ID`;
  `doc add x.md --tag a --tag b` → `AddDocument(cwd, Path("x.md"), None, ("a","b"))`; `doc list --tag x` →
  `ListDocuments(cwd, False, ("x",))`. Usage errors, controller not called: `tag add`, `tag add ID`, `tag remove ID`,
  `doc update ID --tag t` (kept); the two rows of `test_documents.py:185-186` that expect `--tag` to be a usage error
  are removed (the option now exists).
- Help: `tag --help` lists `add`, `remove`, `list` in order with `Tag documents.`; each command's docstring, `ENTITY_ID`,
  `TAG...`, the argument helps; `doc add --help` shows `Tag (repeatable).`; `doc list --help` its `--tag` help.
- `doc list --pretty` of a tagged detail: `{id}  [ok]  a  (docs/a.md)  #x #y`; untagged unchanged. `show` of a tagged
  document: JSON `tags` `["design"]`, pretty line `tags: #design` right after `path:`; untagged: no `tags:` line
  (`DOC_DATA`/`PAPER` at `test_board.py:903-912` get a tagged twin). `doc add` JSON carries the tags.
- `comment` refusals keep their output after the helpers are shared.

**acceptance — `tests/acceptance/test_tags.py` (new), `tests/acceptance/test_documents.py` (extended).** Reason: the
commands end to end through the real wiring (design l. 165-167); each asserts the exit code and the parsed envelope.
- tag commands on a document (`brd:test_cli_docs.py:88-93`): `tag add D one two` → `["one","two"]`; `tag remove D one`
  → `["two"]`; `tag list` → `[{"tag":"two","count":1}]`; `tag list D` → `{"id": D, "tags": ["two"]}`.
- refusals (`brd:test_cli_social.py:42-46`): a card → `NotTaggableError` `cards can't be tagged`; `nope` →
  `EntityNotFoundError`; `tag list` on an empty project → `[]`; `tag add D 'bad tag'` → `InvalidTagError`, exit 1, and
  `tag list D` still `[]`; outside every project, each of the three → `ProjectNotFoundError`.
- scoping (`brd:test_cli.py:1261-1267`, `brd:test_cli_leak_guard.py:145-147,182`): from `home` with `away`'s document
  tagged `t`: `tag list` → `[]`; `tag add/remove/list <away doc>` → `DocumentNotFoundError`, message ends `it belongs to
  project away (<id>)`; `show <away doc>` → `tags` `["t"]`; `doc list --tag t` from `home` → `[]`; JSON and `--pretty`.
- `doc add --tag` (`brd:test_cli_docs.py:21-24`): `--title Alpha --tag design --tag '#WIP'` → `("Alpha", ["design",
  "wip"])`; `--tag 'bad tag'` → `InvalidTagError`, then `doc list` → `[]` and no backup file. This replaces
  `test_doc_add_without_a_path_or_with_a_tag_is_a_usage_error` (`test_documents.py:220-221`), which keeps only its
  missing-path half.
- `doc list --tag` (`brd:test_cli_docs.py:36-44`): `a` `x y`, `b` `x`: `--tag x --tag y` → `[a]`; `--tag 'bad tag'` →
  `InvalidTagError`.
- `show` (`brd:test_cli_docs.py:65-69`): `doc add docs/a.md --tag x` → `show` answers `content` `hello`, `tags`
  `["x"]`, state `ok`; `delete` then `tag list` → `[]`.
- `--pretty` (`brd:test_pretty.py:25-46`): `show D --human` contains `path: docs/notes.md` and `tags: #design`;
  `doc list --human` → `{id}  [ok]  a  (docs/a.md)  #x`; `tag add D x --pretty` → `{'id': '…', 'tags': ['x']}`; a
  refusal `Error (NotTaggableError): cards can't be tagged`.
- usage: `tag add`, `tag add ID` exit 2; `tag` alone shows the group help.

### Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all clean with this change alone.

## Error paths

| Condition | Required behaviour |
|---|---|
| outside every registered root (any tag command, `doc add/list --tag`) | `ProjectNotFoundError`, exit 1, nothing written |
| `ID` of no entity (`tag add/remove/list`) | `EntityNotFoundError`, `no entity with id {ID}`, exit 1 |
| `ID` of another project's entity | `<Kind>NotFoundError` by kind, foreign message, exit 1, nothing written; checked before capability and tags |
| `tag add/remove` on a card or an issue of this project | `NotTaggableError`, `{kind}s can't be tagged`, exit 1; checked before tags |
| any tag refused (`tag add/remove`, `doc add --tag`, `doc list --tag`) | `InvalidTagError` with the raw value's `repr`, exit 1; no tag written or removed, no document added, no sync run |
| `doc add` with a bad path and a bad tag | the path refusal (path rules first) |
| `tag remove` of a tag not held / `tag add` of one held | ignored, exit 0 |
| a write failing in the adapter | the whole batch rolled back, the error propagates |
| missing `ENTITY_ID`/`TAG`, `doc update --tag` | Typer usage error, exit 2, no envelope |

## Decisions recorded

- **`doc add` stores the tags after the document** (two writes, as `brd`: `documents.py:155-166`); validation precedes
  both, so the only way to leave a tagless document is a failure of the store itself.
- **`tag list ID` checks no capability**, so an own card answers `[]` (`brd:cli/tags.py:52`, `tags.py:33-35`).
- **Existence uses `EntityNotFoundError`** for all tag commands, unlike `doc update`'s `DocumentNotFoundError`, as
  `brd` (`entities.require`).
- **`InvalidTagError` quotes the raw value**, not the normalised one, as `brd`.
- **The Kelvin-sign and strip oddities are ported**, being `str.lower`/`str.strip` behaviour `brd` relies on.

## Not ported, with the reason

- Tags in `export`/`import` (`brd:test_snapshot.py`), the `prompt` snippet and README text about tags: stories 6 and 7.
- `ref`/link parts of the cited `brd` tests (`test_pretty.py:33,35`, `test_cli.py:1240-1258`): references subtask.

## Out of scope

- References, links, their reindexing and `[[link]]` rendering (story 5 siblings); export/import (story 6); `prompt`,
  the help epilog, the README and the order of the root help's commands (story 7).
- Any change to card, issue, comment (beyond sharing its refusal helpers, output unchanged) or `projects` commands;
  `doc update`/`doc restore`/`delete` behaviour beyond the tags in their answers; `terminal.py`, `main.py`, migrations,
  the schema, the profile, `tests/architecture/test_rules.py`, CI; `uv tool install`, `~/.local`, the `brd` repository.

## For the planner

Two tasks fit, each passing the gates alone: (1) the `tag` group: `domain/tag.py`, `NotTaggable`, `InvalidTag`,
`TagCount`, `TagRepo` with `DbTagRepo` and `FakeTagRepo`, `TagService`, the three commands and results, the controller
methods and constructor change, the shared CLI refusal helpers, `cli/commands/tags.py` and its wiring, and their unit,
use-case, adapter, rendering and acceptance tests; (2) tags on documents: `DocumentService` given the `TagRepo`,
`DocumentDetail.tags`, `AddDocument`/`ListDocuments` tags with `Malformed` in their unions, `--tag` on `doc add`/`doc
list`, the summary, list line and `show` text, and the tests above that change or extend. Every new `Result` variant has
its table row in the same task (`scenario-coverage`); every new name a test reaches in the same task (`dead-code`).
Lines up to 140; no `#` comments; `xarch where` before each new file. Review Focus should weigh: a foreign id with a
bad tag (ownership first); a card with a bad tag (capability before tags); `doc list --tag` with a bad tag leaving
backups unsynced; a tag given twice in one command, or in two cases (`A`, `a`); counts never including another
project's tags.

---

# 02.5.3 board: tags — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add `unlit tag add|remove|list` on documents, `--tag` on `doc add` and `doc list`, and every document's real tags in its summary, `show` and `--pretty` text, exactly as `brd` does.

**Architecture:** A validated value `Tag` (domain) normalises a tag. A `TagRepo` port (adapter `DbTagRepo` on the existing `tags` table, fake `FakeTagRepo`) stores pairs. `TagService` runs the tag use cases with the checks in `brd`'s order (project → exists → owned → taggable → every tag valid), sharing the "exists and owned" rule with `CommentService` through a new pure rule `application/logic/owned_node.py`. The controller maps errors to six new `Result` variants; `unlit/cli/commands/tags.py` is the `tag` group; the shared refusals (`nowhere`, `alien`, `malformed`) live in `unlit/cli/commands/board.py`. Then `DocumentService` is given the `TagRepo`, so `doc add --tag`, `doc list --tag` and every `DocumentDetail` carry tags.

**Tech Stack:** Python 3.13, Typer 0.29, SQLite (`unlit.platform.sql.client.SqliteClient`), pytest, ruff, `xarch`.

**Spec:** `docs/superpowers/specs/02-5-3-board-tags-f66e3f2c.md` (prepended above).

## Global Constraints

- Gates, all clean after **every** task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Run `uv run xarch where <path>` before creating each new file (the planner ran it for every new file below; each sits in the part and tier the plan names). `domain/` holds only classes (no top-level function). Services, controller, adapters, logic and domain never call `.resolve()`, `.absolute()`, `Path.cwd`; `cli/` may.
- Where a step creates a file or edits an import list, run `uv run ruff check --fix` to settle import order (isort, case-insensitive) before the gates.
- No `#` comments in `unlit/` or `tests/`. Docstrings state a contract only. No new runtime dependency. Lines at most 140 characters.
- No change to the schema, migrations, `unlit/cli/terminal.py`, `unlit/bootstrap/main.py`, the profile, `tests/architecture/test_rules.py`, CI. No loosening, no baseline. Do not push, do not run `uv tool install`, do not touch `~/.local`, do not touch `/home/mtts/Code/brd`. Never use `pkill`/`killall`; stop a stuck run with `timeout`.
- `brd`'s error class names (`ProjectNotFoundError`, `EntityNotFoundError`, `CardNotFoundError`, `IssueNotFoundError`, `DocumentNotFoundError`, `NotTaggableError`, `InvalidTagError`) appear only in `cli/`. `cli/` imports `contract/`, never `domain/`.
- Exact messages:
  - `no registered project at or above {start}; run `unlit init` there`
  - `no entity with id {ID}`
  - `no {kind} with id {ID} in this project; it belongs to project {owner.name} ({owner.id})` (`foreign_message(kind, ID, owner)`)
  - `{kind}s can't be tagged`
  - `invalid tag {raw!r}: use lowercase letters, digits, '-', '_' and '/'` (the raw value as typed, by `repr`)
- Normalising (`Tag(raw).value`): `raw.strip().removeprefix("#").lower()`, then `re.match(r"^[a-z0-9][a-z0-9_/-]*$", …)`; no match → `InvalidTag(raw)`.
- Check order, `tag add`/`tag remove`: current project → entity exists (`EntityNotFound`) → owned (`EntityInOtherProject`) → kind is `document` (`NotTaggable`) → every tag normalised in order (`InvalidTag`, first refused) → one atomic write → answer the stored tags ascending. `tag list ID`: project → exists → owned (no capability). `tag list`: project → counts of the project's own entities ascending by tag.
- Check order, `doc add --tag`: project → path rules → duplicate path → duplicate stem → every tag normalised → backup → row → tags stored (only when any). `doc list --tag`: project → every tag normalised → sync every document → `--missing` filter → keep documents holding every wanted tag.
- Help texts, verbatim. Group: `Tag documents.` (`no_args_is_help=True`), registered as `tag` after `doc`. `add`: docstring `Add tags.`; `ENTITY_ID` help `Document id.`; `TAG...` help `Tags to add.`. `remove`: `Remove tags.`; `Document id.`; `Tags to remove.`. `list`: `List one entity's tags, or every tag in the project with counts.`; optional `[ENTITY_ID]` help `Only this entity's tags.`. Each has `--pretty/--human`, help `Human-readable output.`. `doc add --tag` help `Tag (repeatable).`; `doc list --tag` help `Only documents with this tag (repeatable: all must match).`; option order `add`: `--title`, `--tag`, `--pretty`; `list`: `--tag`, `--missing`, `--pretty`.
- `--pretty` text: `tag add/remove/list ID`: `str({'id': …, 'tags': [...]})`; `tag list`: `str` of the list of dicts, or an empty line for `[]`. `doc list` line of a tagged document: `{id}  [{state}]  {title}  ({source_path})  #a #b`. `show` of a tagged document: `tags: #a #b` right after `path: …`. Refusals: `Error ({type}): {message}`, exit 1.
- A use-case table is `pytest.mark.parametrize("given, when, then", [pytest.param(..., id="...")])`; each row's `then` is a `Result` variant call, never a helper returning one (`scenario-coverage`). `brd` origins go in ids; no branches in a test body; literal ids.
- `Result` variant names taken (do not reuse): the 52 in `unlit/modules/board/contract/results.py`. New: `Tagged`, `Untagged`, `Labels`, `Tally`, `Untaggable`, `Malformed`.

## Review Focus

1. **A foreign id given with a bad tag** (`tag add <away doc> 'bad tag'`) must answer `DocumentNotFoundError` with the foreign message, not `InvalidTagError`: ownership is checked before the tags. Pinned in Task 1 (rows "foreign document, a bad tag" of the add and remove tables) and Task 2 (acceptance scoping test passes `bad tag`).
2. **An own card given with a bad tag** (`tag add <card> 'bad tag'`) must answer `NotTaggableError`: capability before the tags. Pinned in Task 1 (row "a card with a bad tag") and Task 2 (acceptance `test_a_card_or_an_issue_is_not_taggable` passes `bad tag`).
3. **`doc list --tag 'bad tag'` after a source was edited** must refuse with `InvalidTagError` and sync nothing: the backup and the stored hash keep the old bytes. Pinned in Task 3 (standalone use-case test `test_an_invalid_tag_filter_syncs_nothing`, table row "the tags before the sync", acceptance `test_doc_list_with_an_invalid_tag_syncs_nothing`).
4. **One tag given twice or in several spellings in one command** (`A a #a`) is stored once, with no error. Pinned in Task 1 (add-table row "one tag in three spellings is stored once", adapter test of a repeat inside a batch) and Task 3 (add-document row, acceptance `doc add … --tag design --tag '#WIP' --tag Design`).
5. **`tag list` counts never another project's tags**, even when the other project holds the same tag on more documents. Pinned in Task 1 (list-table row "only this project's entities count", adapter `counts` test) and Task 2 (acceptance scoping test: `tag list` from `home` → `[]`).

---

## File map

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/board/domain/tag.py` (new) | 1 | `Tag`: the normalisation rule |
| `unlit/modules/board/domain/errors.py` | 1 | `NotTaggable`, `InvalidTag` |
| `unlit/modules/board/domain/published.py` | 1, 3 | `TagCount` (1); `DocumentDetail.tags` (3) |
| `unlit/modules/board/application/logic/owned_node.py` (new) | 1 | `owned_node`: exists, then owned |
| `unlit/modules/board/application/ports/tag_repo.py` (new) | 1 | `TagRepo` |
| `unlit/modules/board/adapters/db_tag_repo.py` (new) | 1 | `DbTagRepo` |
| `unlit/modules/board/application/services/tag_service.py` (new) | 1 | `TagService` |
| `unlit/modules/board/application/services/comment_service.py` | 1 | uses `owned_node` (behaviour unchanged) |
| `unlit/modules/board/application/services/document_service.py` | 3 | the `TagRepo`; tags on `add`, `list_documents`, every detail |
| `unlit/modules/board/contract/commands.py`, `results.py`, `__init__.py` | 1, 3 | `AddTags`, `RemoveTags`, `ListTags`, six variants, three unions (1); `AddDocument.tags`, `ListDocuments.tags`, `Malformed` in two unions (3) |
| `unlit/modules/board/application/controller.py` | 1, 3 | constructor, `add_tags`, `remove_tags`, `list_tags` (1); `InvalidTag` in `add_document`, `list_documents` (3) |
| `unlit/bootstrap/app.py` | 1, 2, 3 | `TagService` wired (1); `tag` group (2); `DocumentService` given the repo (3) |
| `unlit/cli/commands/board.py` | 2, 3 | `nowhere`, `alien`, `malformed` (2); summary tags and `tags:` line (3) |
| `unlit/cli/commands/comments.py` | 2 | uses `nowhere`, `alien` (output unchanged) |
| `unlit/cli/commands/tags.py` (new) | 2 | the `tag` group |
| `unlit/cli/commands/documents.py` | 3 | `--tag` on `add` and `list`, `Malformed`, the `#tag` suffix |
| `tests/fakes/fake_tag_repo.py` (new) | 1 | `FakeTagRepo` |
| `tests/modules/board/application/helpers.py` | 1, 3 | `wired(tags=...)`, `Wired.tags` (1); `DocumentService` given the fake (3) |
| `tests/modules/board/builders.py` | 3 | `a_doc_detail(..., tags=())` |
| `tests/modules/board/domain/test_tag.py` (new), `test_published.py` | 1, 3 | the rule; field lists |
| `tests/modules/board/application/logic/test_owned_node.py` (new) | 1 | the pure rule |
| `tests/modules/board/adapters/test_db_tag_repo.py` (new) | 1 | the SQL |
| `tests/modules/board/application/test_add_tags.py`, `test_remove_tags.py`, `test_list_tags.py` (new) | 1 | the three `Result` tables |
| `tests/modules/board/application/test_add_document.py`, `test_list_documents.py`, `test_show_card.py`, `test_update_document.py`, `test_restore_document.py` | 3 | tags rows |
| `tests/cli/conftest.py` | 2 | `tag` group registered |
| `tests/cli/commands/test_tags.py` (new) | 2 | rendering of the `tag` group |
| `tests/cli/commands/test_documents.py`, `test_board.py` | 3 | tags rendering, `--tag` sent, helps |
| `tests/acceptance/test_tags.py` (new) | 2 | end to end, the `tag` group |
| `tests/acceptance/test_documents.py` | 3 | end to end, `--tag`, tags in summaries |

---

### Task 1: Tags in the board module — `Tag`, `TagRepo`, `TagService`, the three use cases

**Files:**
- Create: `unlit/modules/board/domain/tag.py`
- Modify: `unlit/modules/board/domain/errors.py` (append at the end, after `RestoreConflict`, line 187-190)
- Modify: `unlit/modules/board/domain/published.py` (append at the end, after `DocumentDetail`, line 127-136)
- Create: `unlit/modules/board/application/logic/owned_node.py`
- Modify: `unlit/modules/board/application/services/comment_service.py` (whole file shown)
- Create: `unlit/modules/board/application/ports/tag_repo.py`
- Create: `unlit/modules/board/adapters/db_tag_repo.py`
- Create: `unlit/modules/board/application/services/tag_service.py`
- Modify: `unlit/modules/board/contract/commands.py` (append), `unlit/modules/board/contract/results.py` (variants before the unions, unions at the end), `unlit/modules/board/contract/__init__.py`
- Modify: `unlit/modules/board/application/controller.py` (imports, `__init__` line 137-142, three methods appended)
- Modify: `unlit/bootstrap/app.py` (imports; lines 113-121 of `build_app`)
- Create: `tests/fakes/fake_tag_repo.py`
- Modify: `tests/modules/board/application/helpers.py` (whole file shown)
- Create: `tests/modules/board/domain/test_tag.py`
- Modify: `tests/modules/board/domain/test_published.py` (import and one test appended)
- Create: `tests/modules/board/application/logic/test_owned_node.py`
- Create: `tests/modules/board/adapters/test_db_tag_repo.py`
- Create: `tests/modules/board/application/test_add_tags.py`, `test_remove_tags.py`, `test_list_tags.py`

**Interfaces:**
- Consumes (existing): `CardRepo.graph() -> Mapping[str, Node]`; `Node(kind, title, owner, status, parent_id=None, blocked_by=())`; `required_project(start: str, found: Owner | None) -> Owner`; `CurrentProject.at(cwd) -> Owner | None`; `EntityNotFound(entity_id)`, `EntityInOtherProject(entity_id, kind, owner)`, `NoCurrentProject(start)`; `SqliteClient.connect()`; `DbDocumentRepo(client).add(project_id, document)` / `.delete(document_id)`; `FakeCardRepo.owner(entity_id) -> Owner | None`; results `Outside(start)`, `Nowhere(entity_id)`, `Alien(entity_id, kind, owner)`; builders `HOME`, `AWAY`, `ROOT` (`/r/home`), `C1_ID`, `F1_ID`, `I1_ID`, `IA_ID`, `D1_ID`, `D2_ID`, `D3_ID`, `DA_ID`, `a_card(id=...)`, `an_issue_value(id=...)`, `a_node(...)`, `a_document(title, owner)`.
- Produces:
  - `Tag(raw: str)` frozen dataclass, `.value -> str`; raises `InvalidTag(raw)` on construction (`unlit/modules/board/domain/tag.py`).
  - `NotTaggable(kind: str)` (`.kind`), `InvalidTag(tag: str)` (`.tag`, the raw value).
  - `TagCount(tag: str, count: int)` in `domain/published.py`, re-exported by `contract`.
  - `owned_node(entity_id: str, project: Owner, graph: Mapping[str, Node]) -> Node`.
  - `TagRepo` Protocol: `on(entity_id: str) -> tuple[str, ...]`; `add(entity_id: str, tags: Sequence[str]) -> None`; `remove(entity_id: str, tags: Sequence[str]) -> None`; `counts(project_id: str) -> tuple[TagCount, ...]`.
  - `DbTagRepo(client: SqliteClient)`; `FakeTagRepo(cards: FakeCardRepo, tags: Iterable[tuple[str, str]] = ())` with a public `stored: set[tuple[str, str]]`.
  - `TagService(tags: TagRepo, cards: CardRepo, current: CurrentProject)`: `add(cwd, entity_id, tags) -> tuple[str, ...]`, `remove(cwd, entity_id, tags) -> tuple[str, ...]`, `on(cwd, entity_id) -> tuple[str, ...]`, `counts(cwd) -> tuple[TagCount, ...]`.
  - Commands `AddTags(cwd: Path, entity_id: str, tags: tuple[str, ...])`, `RemoveTags(cwd: Path, entity_id: str, tags: tuple[str, ...])`, `ListTags(cwd: Path, entity_id: str | None)`.
  - Results `Tagged(entity_id: str, tags: tuple[str, ...])`, `Untagged(entity_id: str, tags: tuple[str, ...])`, `Labels(entity_id: str, tags: tuple[str, ...])`, `Tally(counts: tuple[TagCount, ...])`, `Untaggable(kind: str)`, `Malformed(tag: str)`; `AddTagsResult = Tagged | Outside | Nowhere | Alien | Untaggable | Malformed`; `RemoveTagsResult = Untagged | Outside | Nowhere | Alien | Untaggable | Malformed`; `ListTagsResult = Labels | Tally | Outside | Nowhere | Alien`.
  - `BoardController(service, issues, comments, documents, tags: TagService)`; `add_tags(cmd: AddTags) -> AddTagsResult`; `remove_tags(cmd: RemoveTags) -> RemoveTagsResult`; `list_tags(cmd: ListTags) -> ListTagsResult`.
  - Test helper `wired(..., tags: Iterable[tuple[str, str]] = ())`; `Wired.tags: FakeTagRepo`.

- [ ] **Step 1: Write the failing domain test**

Create `tests/modules/board/domain/test_tag.py`:

```python
import pytest

from unlit.modules.board.domain.errors import InvalidTag
from unlit.modules.board.domain.tag import Tag


@pytest.mark.parametrize("raw, value", [
    pytest.param("Design", "design", id="lower-cased (brd test_tags.py:9)"),
    pytest.param("#design/parser", "design/parser", id="one leading # dropped, a slash kept (brd test_tags.py:10)"),
    pytest.param(" wip-2_x ", "wip-2_x", id="stripped, a dash and an underscore kept (brd test_tags.py:11)"),
    pytest.param("#WIP", "wip", id="the # dropped, then lower-cased (brd test_tags.py:12)"),
    pytest.param("0", "0", id="one digit"),
    pytest.param("a/b-c_d", "a/b-c_d", id="every allowed mark after the first character"),
    pytest.param("K", "k", id="the Kelvin sign lower-cases to an ascii k (str.lower, ported)"),
    pytest.param(" #x", "x", id="a # after stripped whitespace is dropped (ported)"),
])
def test_a_tag_is_stripped_of_one_hash_and_lower_cased(raw, value):
    assert Tag(raw).value == value


@pytest.mark.parametrize("raw", [
    pytest.param("", id="empty (brd test_tags.py:15)"),
    pytest.param("#", id="a hash alone (brd test_tags.py:16)"),
    pytest.param("##x", id="only one hash is dropped (brd test_tags.py:19)"),
    pytest.param("-lead", id="a leading dash (brd test_tags.py:17)"),
    pytest.param("_x", id="a leading underscore"),
    pytest.param("/x", id="a leading slash"),
    pytest.param("has space", id="a space inside (brd test_tags.py:18)"),
    pytest.param("émoji", id="a non-ascii letter"),
    pytest.param("a.b", id="a dot"),
    pytest.param("a\tb", id="a tab inside"),
])
def test_a_refused_tag_raises_carrying_the_raw_value(raw):
    with pytest.raises(InvalidTag) as raised:
        Tag(raw)
    assert raised.value.tag == raw


def test_the_raw_value_is_kept_as_typed_not_normalised():
    with pytest.raises(InvalidTag) as raised:
        Tag(" Bad Tag ")
    assert (raised.value.tag, raised.value.args) == (" Bad Tag ", (" Bad Tag ",))
```

Append to `tests/modules/board/domain/test_published.py` (add `TagCount` to its `from unlit.modules.board.domain.published import (...)` list):

```python
def test_a_tag_count_is_a_tag_and_how_many_hold_it():
    assert [field.name for field in fields(TagCount)] == ["tag", "count"]
```

- [ ] **Step 2: Run it to make sure it fails**

Run: `uv run pytest tests/modules/board/domain/test_tag.py tests/modules/board/domain/test_published.py -q`
Expected: FAIL — `ImportError: cannot import name 'InvalidTag'` / `No module named 'unlit.modules.board.domain.tag'` / `cannot import name 'TagCount'`.

- [ ] **Step 3: Implement the errors, `TagCount` and `Tag`**

Append to `unlit/modules/board/domain/errors.py`:

```python


class NotTaggable(Exception):
    def __init__(self, kind: str) -> None:
        super().__init__(kind)
        self.kind = kind


class InvalidTag(Exception):
    def __init__(self, tag: str) -> None:
        super().__init__(tag)
        self.tag = tag
```

Append to `unlit/modules/board/domain/published.py`:

```python


@dataclass(frozen=True)
class TagCount:
    """One entry of the project's tag list: a tag, and how many entities of the project hold it."""

    tag: str
    count: int
```

Run `uv run xarch where unlit/modules/board/domain/tag.py` (domain, unit tier). Create `unlit/modules/board/domain/tag.py`:

```python
import re
from dataclasses import dataclass

from unlit.modules.board.domain.errors import InvalidTag

_SHAPE = re.compile(r"^[a-z0-9][a-z0-9_/-]*$")


@dataclass(frozen=True)
class Tag:
    """A tag as it is stored: `raw` stripped of surrounding whitespace, then of one leading `#`, then lower-cased by
    `str.lower`; the result must start with a lowercase ASCII letter or a digit and hold only those, `_`, `/` and `-`,
    else construction raises `InvalidTag` carrying `raw` as given."""

    raw: str

    def __post_init__(self) -> None:
        if not _SHAPE.match(self.value):
            raise InvalidTag(self.raw)

    @property
    def value(self) -> str:
        return self.raw.strip().removeprefix("#").lower()
```

- [ ] **Step 4: Run it to make sure it passes**

Run: `uv run pytest tests/modules/board/domain/ -q`
Expected: PASS.

- [ ] **Step 5: Write the failing `owned_node` test**

Run `uv run xarch where tests/modules/board/application/logic/test_owned_node.py` (unit). Create it:

```python
import pytest

from tests.modules.board.builders import AWAY, HOME, a_document, a_node
from unlit.modules.board.application.logic.owned_node import owned_node
from unlit.modules.board.domain.errors import EntityInOtherProject, EntityNotFound

GRAPH = {"d1": a_document("Notes"), "f1": a_node(owner=AWAY), "da": a_document("Far", AWAY)}


def test_an_entity_the_project_owns_is_its_node():
    assert owned_node("d1", HOME, GRAPH) == GRAPH["d1"]


def test_an_unknown_id_raises_naming_it():
    with pytest.raises(EntityNotFound) as raised:
        owned_node("nope", HOME, GRAPH)
    assert raised.value.entity_id == "nope"


@pytest.mark.parametrize("entity_id, kind", [
    pytest.param("f1", "card", id="another project's card"),
    pytest.param("da", "document", id="another project's document"),
])
def test_another_projects_entity_raises_naming_its_kind_and_owner(entity_id, kind):
    with pytest.raises(EntityInOtherProject) as raised:
        owned_node(entity_id, HOME, GRAPH)
    assert (raised.value.entity_id, raised.value.kind, raised.value.owner) == (entity_id, kind, AWAY)


def test_an_id_is_matched_exactly_never_by_prefix():
    with pytest.raises(EntityNotFound):
        owned_node("d", HOME, GRAPH)
```

- [ ] **Step 6: Run it to make sure it fails**

Run: `uv run pytest tests/modules/board/application/logic/test_owned_node.py -q`
Expected: FAIL — `No module named 'unlit.modules.board.application.logic.owned_node'`.

- [ ] **Step 7: Implement `owned_node` and use it in `CommentService`**

Run `uv run xarch where unlit/modules/board/application/logic/owned_node.py` (logic, unit). Create it:

```python
from collections.abc import Mapping

from unlit.modules.board.domain.errors import EntityInOtherProject, EntityNotFound
from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Owner


def owned_node(entity_id: str, project: Owner, graph: Mapping[str, Node]) -> Node:
    """The node of `graph` whose id is exactly `entity_id`, when `project` owns it; `EntityNotFound` naming `entity_id`
    when `graph` has no such id; `EntityInOtherProject` naming it, its kind and its owner when another project owns it."""
    node = graph.get(entity_id)
    if node is None:
        raise EntityNotFound(entity_id)
    if node.owner.id != project.id:
        raise EntityInOtherProject(entity_id, node.kind, node.owner)
    return node
```

Replace `unlit/modules/board/application/services/comment_service.py` with (the private `_owned` becomes the shared rule, so `TagService` does not copy it and `no-duplicates` stays clean):

```python
from pathlib import Path

from unlit.kernel.identifiers import IdSource
from unlit.kernel.time import Clock
from unlit.modules.board.application.logic.owned_node import owned_node
from unlit.modules.board.application.logic.required_project import required_project
from unlit.modules.board.application.ports.card_repo import CardRepo
from unlit.modules.board.application.ports.comment_repo import CommentRepo
from unlit.modules.board.application.ports.current_project import CurrentProject
from unlit.modules.board.domain.errors import CommentInOtherProject, CommentNotFound, EmptyComment, NoAuthor, NotCommentable
from unlit.modules.board.domain.published import Comment, Owner

_COMMENTABLE = ("card", "issue")


class CommentService:
    def __init__(self, comments: CommentRepo, cards: CardRepo, current: CurrentProject, clock: Clock, ids: IdSource,
                 author: str | None) -> None:
        self._comments = comments
        self._cards = cards
        self._current = current
        self._clock = clock
        self._ids = ids
        self._author = author

    def add(self, cwd: Path, entity_id: str, body: str, author: str | None) -> Comment:
        project = self._project(cwd)
        name = author or self._author
        if not name:
            raise NoAuthor()
        node = owned_node(entity_id, project, self._cards.graph())
        if node.kind not in _COMMENTABLE:
            raise NotCommentable(node.kind)
        if not body.strip():
            raise EmptyComment()
        comment = Comment(id=str(self._ids.new()), entity_id=entity_id, author=name, body=body,
                          created_at=self._clock.now().isoformat())
        self._comments.add(comment)
        return comment

    def list_comments(self, cwd: Path, entity_id: str) -> tuple[Comment, ...]:
        owned_node(entity_id, self._project(cwd), self._cards.graph())
        return self._comments.on(entity_id)

    def delete(self, cwd: Path, comment_id: str) -> Comment:
        project = self._project(cwd)
        comment = self._comments.get(comment_id)
        if comment is None:
            raise CommentNotFound(comment_id)
        owner = self._cards.owner(comment.entity_id)
        if owner is not None and owner.id != project.id:
            raise CommentInOtherProject(comment_id, owner)
        self._comments.delete(comment_id)
        return comment

    def _project(self, cwd: Path) -> Owner:
        return required_project(str(cwd), self._current.at(cwd))
```

- [ ] **Step 8: Run the rule and the comment use cases**

Run: `uv run pytest tests/modules/board/application/logic/test_owned_node.py tests/modules/board/application/test_add_comment.py tests/modules/board/application/test_list_comments.py -q`
Expected: PASS (comment behaviour unchanged).

- [ ] **Step 9: Write the failing adapter test**

Run `uv run xarch where tests/modules/board/adapters/test_db_tag_repo.py` (unit). Create it:

```python
import sqlite3
from pathlib import Path

import pytest

from unlit.modules.board.adapters.db_document_repo import DbDocumentRepo
from unlit.modules.board.adapters.db_tag_repo import DbTagRepo
from unlit.modules.board.domain.published import Document, Owner, TagCount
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
UNKNOWN = "0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d"


def _doc(id: str, stem: str) -> Document:
    return Document(id=id, title=stem, source_path=f"docs/{stem}.md", stem=stem, content_hash="h", created_at=STAMP,
                    updated_at=STAMP)


NOTES = _doc("d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0", "notes")
B = _doc("d2d2d2d2-d2d2-4d2d-8d2d-d2d2d2d2d2d2", "b")
FAR = _doc("dadadada-dada-4ada-8ada-dadadadadada", "far")


def _plain(path: Path, sql: str, *parameters: object) -> list[tuple]:
    connection = sqlite3.connect(path)
    try:
        rows = connection.execute(sql, parameters).fetchall()
        connection.commit()
        return rows
    finally:
        connection.close()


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
    documents = DbDocumentRepo(client)
    documents.add(HOME.id, NOTES)
    documents.add(HOME.id, B)
    documents.add(AWAY.id, FAR)
    return client


@pytest.fixture
def repo(client: SqliteClient) -> DbTagRepo:
    return DbTagRepo(client)


def test_add_stores_each_pair_once_and_on_answers_them_ascending(repo: DbTagRepo, path: Path):
    repo.add(NOTES.id, ("b", "a", "b"))
    repo.add(NOTES.id, ("a", "c"))
    rows = _plain(path, "SELECT entity_id, tag FROM tags ORDER BY tag")
    assert (repo.on(NOTES.id), rows) == (("a", "b", "c"), [(NOTES.id, "a"), (NOTES.id, "b"), (NOTES.id, "c")])


def test_on_an_entity_without_tags_or_unknown_is_empty(repo: DbTagRepo):
    repo.add(B.id, ("x",))
    assert (repo.on(NOTES.id), repo.on(UNKNOWN)) == ((), ())


def test_remove_deletes_the_given_pairs_and_ignores_absent_ones(repo: DbTagRepo):
    repo.add(NOTES.id, ("a", "b"))
    repo.add(B.id, ("a",))
    repo.remove(NOTES.id, ("a", "missing", "a"))
    assert (repo.on(NOTES.id), repo.on(B.id)) == (("b",), ("a",))


def test_counts_cover_only_the_projects_entities_ascending_by_tag(repo: DbTagRepo):
    repo.add(NOTES.id, ("y", "x"))
    repo.add(B.id, ("x",))
    repo.add(FAR.id, ("x", "z"))
    assert (repo.counts(HOME.id), repo.counts(AWAY.id)) == (
        (TagCount("x", 2), TagCount("y", 1)), (TagCount("x", 1), TagCount("z", 1)))


def test_counts_of_a_project_without_tags_are_empty(repo: DbTagRepo):
    repo.add(FAR.id, ("x",))
    assert repo.counts(HOME.id) == ()


def test_deleting_a_document_deletes_its_tags(client: SqliteClient, repo: DbTagRepo, path: Path):
    repo.add(NOTES.id, ("a",))
    repo.add(B.id, ("a",))
    DbDocumentRepo(client).delete(NOTES.id)
    assert _plain(path, "SELECT entity_id, tag FROM tags") == [(B.id, "a")]


def test_add_to_an_unknown_entity_is_refused_and_stores_nothing(repo: DbTagRepo, path: Path):
    with pytest.raises(sqlite3.IntegrityError):
        repo.add(UNKNOWN, ("a", "b"))
    assert _plain(path, "SELECT entity_id, tag FROM tags") == []


def test_a_failing_row_of_an_add_rolls_back_the_rows_before_it(repo: DbTagRepo):
    with pytest.raises(sqlite3.ProgrammingError):
        repo.add(NOTES.id, ("a", object()))
    assert repo.on(NOTES.id) == ()


def test_a_failing_row_of_a_remove_rolls_back_the_rows_before_it(repo: DbTagRepo):
    repo.add(NOTES.id, ("a", "b"))
    with pytest.raises(sqlite3.ProgrammingError):
        repo.remove(NOTES.id, ("a", object()))
    assert repo.on(NOTES.id) == ("a", "b")
```

- [ ] **Step 10: Run it to make sure it fails**

Run: `uv run pytest tests/modules/board/adapters/test_db_tag_repo.py -q`
Expected: FAIL — `No module named 'unlit.modules.board.adapters.db_tag_repo'`.

- [ ] **Step 11: Implement the port and the adapter**

Run `uv run xarch where unlit/modules/board/application/ports/tag_repo.py`. Create it:

```python
from collections.abc import Sequence
from typing import Protocol

from unlit.modules.board.domain.published import TagCount


class TagRepo(Protocol):
    def on(self, entity_id: str) -> tuple[str, ...]:
        """The tags of the entity whose id is exactly `entity_id`, ascending; `()` when it has none or the id is unknown.
        Reads only."""
        ...

    def add(self, entity_id: str, tags: Sequence[str]) -> None:
        """Store each tag of `tags` for the entity whose id is `entity_id`, all in one atomic step; a pair already stored,
        or given twice, is stored once. An `entity_id` that is no entity, or any refused row, stores none of them and
        raises."""
        ...

    def remove(self, entity_id: str, tags: Sequence[str]) -> None:
        """Delete each tag of `tags` from the entity whose id is `entity_id`, all in one atomic step; a tag it does not
        hold is skipped. A refused row deletes none of them and raises."""
        ...

    def counts(self, project_id: str) -> tuple[TagCount, ...]:
        """For each tag held by at least one entity the project whose id is `project_id` owns, how many of its entities
        hold it, ascending by tag; another project's entities never count; `()` when there are none. Reads only."""
        ...
```

Run `uv run xarch where unlit/modules/board/adapters/db_tag_repo.py`. Create it:

```python
from collections.abc import Sequence

from unlit.modules.board.domain.published import TagCount
from unlit.platform.sql.client import SqliteClient

_ADD = "INSERT OR IGNORE INTO tags (entity_id, tag) VALUES (?, ?)"
_REMOVE = "DELETE FROM tags WHERE entity_id = ? AND tag = ?"
_COUNTS = ("SELECT tags.tag AS tag, COUNT(*) AS count FROM tags "
           "JOIN entities ON entities.id = tags.entity_id AND entities.project_id = ? GROUP BY tags.tag ORDER BY tags.tag")


class DbTagRepo:
    def __init__(self, client: SqliteClient) -> None:
        self._client = client

    def on(self, entity_id: str) -> tuple[str, ...]:
        with self._client.connect() as connection:
            rows = connection.execute("SELECT tag FROM tags WHERE entity_id = ? ORDER BY tag", (entity_id,)).fetchall()
        return tuple(row["tag"] for row in rows)

    def add(self, entity_id: str, tags: Sequence[str]) -> None:
        self._write(_ADD, entity_id, tags)

    def remove(self, entity_id: str, tags: Sequence[str]) -> None:
        self._write(_REMOVE, entity_id, tags)

    def counts(self, project_id: str) -> tuple[TagCount, ...]:
        with self._client.connect() as connection:
            rows = connection.execute(_COUNTS, (project_id,)).fetchall()
        return tuple(TagCount(tag=row["tag"], count=row["count"]) for row in rows)

    def _write(self, statement: str, entity_id: str, tags: Sequence[str]) -> None:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                connection.executemany(statement, [(entity_id, tag) for tag in tags])
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
```

(`INSERT OR IGNORE` ignores a repeated primary key but not a foreign-key violation, which raises `IntegrityError`; the explicit transaction rolls back the rows before a failing one.)

- [ ] **Step 12: Run the adapter test**

Run: `uv run pytest tests/modules/board/adapters/test_db_tag_repo.py -q`
Expected: PASS.

- [ ] **Step 13: Write the fake and the failing use-case tables**

Run `uv run xarch where tests/fakes/fake_tag_repo.py`. Create `tests/fakes/fake_tag_repo.py`:

```python
from collections import Counter
from collections.abc import Iterable, Sequence

from tests.fakes.fake_card_repo import FakeCardRepo
from unlit.modules.board.domain.published import TagCount


class FakeTagRepo:
    def __init__(self, cards: FakeCardRepo, tags: Iterable[tuple[str, str]] = ()) -> None:
        self._cards = cards
        self.stored: set[tuple[str, str]] = set(tags)

    def on(self, entity_id: str) -> tuple[str, ...]:
        return tuple(sorted(tag for holder_id, tag in self.stored if holder_id == entity_id))

    def add(self, entity_id: str, tags: Sequence[str]) -> None:
        self.stored |= {(entity_id, tag) for tag in tags}

    def remove(self, entity_id: str, tags: Sequence[str]) -> None:
        self.stored -= {(entity_id, tag) for tag in tags}

    def counts(self, project_id: str) -> tuple[TagCount, ...]:
        held = Counter(tag for holder_id, tag in self.stored if self._owned_by(holder_id, project_id))
        return tuple(TagCount(tag, count) for tag, count in sorted(held.items()))

    def _owned_by(self, entity_id: str, project_id: str) -> bool:
        owner = self._cards.owner(entity_id)
        return owner is not None and owner.id == project_id
```

Replace `tests/modules/board/application/helpers.py` with:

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
from tests.fakes.fake_source_files import FakeSourceFiles
from tests.fakes.fake_tag_repo import FakeTagRepo
from tests.modules.board.builders import AN_ID, AWAY, AWAY_ROOT, HOME, NOW, ROOT
from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.application.services.card_service import CardService
from unlit.modules.board.application.services.comment_service import CommentService
from unlit.modules.board.application.services.document_service import DocumentService
from unlit.modules.board.application.services.issue_service import IssueService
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
) -> Wired:
    repo = FakeCardRepo(owners, cards, edges, others)
    project, clock, source = FakeCurrentProject(current, roots), FakeClock(now), FakeIdSource(*ids)
    notes = FakeCommentRepo(comments)
    papers, files, kept = FakeDocumentRepo(repo, documents), FakeSourceFiles(sources, links), FakeDocumentBackups(backups)
    labels = FakeTagRepo(repo, tags)
    issue_service = IssueService(FakeIssueRepo(repo, issues), repo, project, clock, source, notes)
    comment_service = CommentService(notes, repo, project, clock, source, author)
    document_service = DocumentService(papers, files, kept, project, clock, source, repo)
    card_service = CardService(repo, project, clock, source, issue_service, notes, document_service)
    tag_service = TagService(labels, repo, project)
    board = BoardController(card_service, issue_service, comment_service, document_service, tag_service)
    return Wired(board, papers, files, kept, labels)


def controller(**given) -> BoardController:
    """The controller of `wired(**given)`, for a test that reads only the `Result`."""
    return wired(**given).board
```

Run `uv run xarch where tests/modules/board/application/test_add_tags.py` (integration). Create `tests/modules/board/application/test_add_tags.py`:

```python
"""Use case: add tags to a document of the current project."""
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller, wired
from tests.modules.board.builders import AWAY, C1_ID, D1_ID, DA_ID, F1_ID, HOME, I1_ID, ROOT, a_card, an_issue_value
from unlit.modules.board.contract import AddTags, Alien, Malformed, Nowhere, Outside, Tagged, Untaggable

D1 = (HOME.id, D1_ID, "document", "Notes", None)
DA = (AWAY.id, DA_ID, "document", "Far", None)
MINE = {"others": (D1,)}
CARD = {"cards": ((HOME.id, a_card(id=C1_ID)),)}
ISSUE = {"issues": ((HOME.id, an_issue_value(id=I1_ID)),)}
FAR_DOC = {"others": (D1, DA)}
FAR_CARD = {"cards": ((AWAY.id, a_card(id=F1_ID)),)}


@pytest.mark.parametrize("given, when, then", [
    pytest.param(MINE, AddTags(ROOT, D1_ID, ("B", "a", "b")), Tagged(D1_ID, ("a", "b")),
                 id="adds sorted, a repeat stored once (brd test_tags.py:24)"),
    pytest.param(MINE, AddTags(ROOT, D1_ID, ("Design", "#wip")), Tagged(D1_ID, ("design", "wip")),
                 id="normalises (brd test_cli_docs.py:21)"),
    pytest.param({**MINE, "tags": ((D1_ID, "one"),)}, AddTags(ROOT, D1_ID, ("two", "one")), Tagged(D1_ID, ("one", "two")),
                 id="keeps the existing ones (brd test_cli_docs.py:88)"),
    pytest.param(MINE, AddTags(ROOT, D1_ID, ("A", "a", "#a")), Tagged(D1_ID, ("a",)), id="one tag in three spellings is stored once"),
    pytest.param({**MINE, "current": None}, AddTags(Path("/elsewhere"), D1_ID, ("x",)), Outside("/elsewhere"),
                 id="outside every project"),
    pytest.param({**MINE, "current": None}, AddTags(Path("/elsewhere"), D1_ID, ("bad tag",)), Outside("/elsewhere"),
                 id="outside every project, before the tags"),
    pytest.param({}, AddTags(ROOT, "nope", ("x",)), Nowhere("nope"), id="an unknown id (brd test_cli_social.py:45)"),
    pytest.param(MINE, AddTags(ROOT, D1_ID[:8], ("x",)), Nowhere(D1_ID[:8]), id="an id is matched exactly, never by prefix"),
    pytest.param(CARD, AddTags(ROOT, C1_ID, ("x",)), Untaggable("card"), id="a card (brd test_cli_social.py:44, test_tags.py:36)"),
    pytest.param(ISSUE, AddTags(ROOT, I1_ID, ("x",)), Untaggable("issue"), id="an issue"),
    pytest.param(CARD, AddTags(ROOT, C1_ID, ("bad tag",)), Untaggable("card"), id="a card with a bad tag, capability first"),
    pytest.param(FAR_DOC, AddTags(ROOT, DA_ID, ("x",)), Alien(DA_ID, "document", AWAY),
                 id="foreign document (brd test_project_scope.py:584)"),
    pytest.param(FAR_DOC, AddTags(ROOT, DA_ID, ("bad tag",)), Alien(DA_ID, "document", AWAY),
                 id="foreign document, a bad tag, ownership first (brd test_project_scope.py:588)"),
    pytest.param(FAR_CARD, AddTags(ROOT, F1_ID, ("x",)), Alien(F1_ID, "card", AWAY),
                 id="foreign card, not untaggable (brd test_project_scope.py:600)"),
    pytest.param(MINE, AddTags(ROOT, D1_ID, ("good", "bad tag")), Malformed("bad tag"),
                 id="invalid, the raw value kept (brd test_tags.py:29)"),
    pytest.param(MINE, AddTags(ROOT, D1_ID, ("#Bad Tag", "worse tag")), Malformed("#Bad Tag"), id="the first refused tag, as typed"),
])
def test_add_tags(given, when, then):
    assert controller(**given).add_tags(when) == then


@pytest.mark.parametrize("given, when, kept", [
    pytest.param({**MINE, "tags": ((D1_ID, "one"),)}, AddTags(ROOT, D1_ID, ("good", "bad tag")), {(D1_ID, "one")},
                 id="an invalid tag writes none of the batch (brd test_tags.py:33)"),
    pytest.param({**FAR_DOC, "tags": ((DA_ID, "t"),)}, AddTags(ROOT, DA_ID, ("x",)), {(DA_ID, "t")}, id="a foreign document"),
    pytest.param({**CARD, "tags": ((D1_ID, "one"),)}, AddTags(ROOT, C1_ID, ("x",)), {(D1_ID, "one")}, id="a card"),
    pytest.param({"tags": ((D1_ID, "one"),)}, AddTags(ROOT, "nope", ("x",)), {(D1_ID, "one")}, id="an unknown id"),
])
def test_a_refused_add_leaves_the_tags_as_they_were(given, when, kept):
    wiring = wired(**given)
    wiring.board.add_tags(when)
    assert wiring.tags.stored == kept
```

Create `tests/modules/board/application/test_remove_tags.py`:

```python
"""Use case: remove tags from a document of the current project."""
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller, wired
from tests.modules.board.builders import AWAY, C1_ID, D1_ID, DA_ID, F1_ID, HOME, I1_ID, ROOT, a_card, an_issue_value
from unlit.modules.board.contract import Alien, Malformed, Nowhere, Outside, RemoveTags, Untaggable, Untagged

D1 = (HOME.id, D1_ID, "document", "Notes", None)
DA = (AWAY.id, DA_ID, "document", "Far", None)
AB = {"others": (D1,), "tags": ((D1_ID, "a"), (D1_ID, "b"))}
CARD = {"cards": ((HOME.id, a_card(id=C1_ID)),)}
ISSUE = {"issues": ((HOME.id, an_issue_value(id=I1_ID)),)}
FAR_DOC = {"others": (D1, DA), "tags": ((DA_ID, "t"),)}
FAR_CARD = {"cards": ((AWAY.id, a_card(id=F1_ID)),)}


@pytest.mark.parametrize("given, when, then", [
    pytest.param(AB, RemoveTags(ROOT, D1_ID, ("a", "missing")), Untagged(D1_ID, ("b",)),
                 id="removes, an absent tag ignored (brd test_tags.py:25)"),
    pytest.param(AB, RemoveTags(ROOT, D1_ID, ("#A",)), Untagged(D1_ID, ("b",)), id="normalises"),
    pytest.param(AB, RemoveTags(ROOT, D1_ID, ("b", "a", "B")), Untagged(D1_ID, ()), id="every tag, one given twice"),
    pytest.param({**AB, "current": None}, RemoveTags(Path("/elsewhere"), D1_ID, ("a",)), Outside("/elsewhere"),
                 id="outside every project"),
    pytest.param({}, RemoveTags(ROOT, "nope", ("a",)), Nowhere("nope"), id="an unknown id"),
    pytest.param(CARD, RemoveTags(ROOT, C1_ID, ("a",)), Untaggable("card"), id="a card"),
    pytest.param(ISSUE, RemoveTags(ROOT, I1_ID, ("bad tag",)), Untaggable("issue"), id="an issue with a bad tag, capability first"),
    pytest.param(FAR_DOC, RemoveTags(ROOT, DA_ID, ("t",)), Alien(DA_ID, "document", AWAY),
                 id="foreign document (brd test_project_scope.py:592)"),
    pytest.param(FAR_DOC, RemoveTags(ROOT, DA_ID, ("bad tag",)), Alien(DA_ID, "document", AWAY),
                 id="foreign document, a bad tag, ownership first"),
    pytest.param(FAR_CARD, RemoveTags(ROOT, F1_ID, ("a",)), Alien(F1_ID, "card", AWAY), id="foreign card"),
    pytest.param(AB, RemoveTags(ROOT, D1_ID, ("a", "bad tag")), Malformed("bad tag"), id="invalid, the raw value kept"),
])
def test_remove_tags(given, when, then):
    assert controller(**given).remove_tags(when) == then


@pytest.mark.parametrize("given, when, kept", [
    pytest.param(AB, RemoveTags(ROOT, D1_ID, ("a", "bad tag")), {(D1_ID, "a"), (D1_ID, "b")},
                 id="an invalid tag removes none of the batch"),
    pytest.param(FAR_DOC, RemoveTags(ROOT, DA_ID, ("t",)), {(DA_ID, "t")}, id="a foreign document's tags are kept"),
])
def test_a_refused_remove_leaves_the_tags_as_they_were(given, when, kept):
    wiring = wired(**given)
    wiring.board.remove_tags(when)
    assert wiring.tags.stored == kept
```

Create `tests/modules/board/application/test_list_tags.py`:

```python
"""Use case: list one entity's tags, or every tag of the current project with how many entities hold it."""
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import AWAY, C1_ID, D1_ID, D2_ID, D3_ID, DA_ID, F1_ID, HOME, ROOT, a_card
from unlit.modules.board.contract import Alien, Labels, ListTags, Nowhere, Outside, TagCount, Tally

D1 = (HOME.id, D1_ID, "document", "Notes", None)
D2 = (HOME.id, D2_ID, "document", "Two", None)
DA = (AWAY.id, DA_ID, "document", "Far", None)
D3_AWAY = (AWAY.id, D3_ID, "document", "Farther", None)
CARD = {"cards": ((HOME.id, a_card(id=C1_ID)),)}
SCOPED = {"others": (D1, DA, D3_AWAY), "tags": ((D1_ID, "x"), (DA_ID, "x"), (D3_ID, "x"), (D3_ID, "y"))}


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"others": (D1,), "tags": ((D1_ID, "b"),)}, ListTags(ROOT, D1_ID), Labels(D1_ID, ("b",)),
                 id="one document's tags (brd test_tags.py:26)"),
    pytest.param({"others": (D1,), "tags": ((D1_ID, "b"), (D1_ID, "a"))}, ListTags(ROOT, D1_ID), Labels(D1_ID, ("a", "b")),
                 id="ascending"),
    pytest.param(CARD, ListTags(ROOT, C1_ID), Labels(C1_ID, ()), id="an own card, no capability check (brd cli/tags.py:52)"),
    pytest.param({"others": (D1, D2), "tags": ((D1_ID, "x"), (D1_ID, "y"), (D2_ID, "x"))}, ListTags(ROOT, None),
                 Tally((TagCount("x", 2), TagCount("y", 1))), id="every tag with its count, by tag (brd test_tags.py:42)"),
    pytest.param({"others": (D1,)}, ListTags(ROOT, None), Tally(()), id="no tags (brd test_cli_social.py:46)"),
    pytest.param(SCOPED, ListTags(ROOT, None), Tally((TagCount("x", 1),)),
                 id="only this project's entities count (brd test_project_scope.py:904)"),
    pytest.param({"current": None}, ListTags(Path("/elsewhere"), None), Outside("/elsewhere"), id="outside every project, no id"),
    pytest.param({"others": (D1,), "current": None}, ListTags(Path("/elsewhere"), D1_ID), Outside("/elsewhere"),
                 id="outside every project, an id"),
    pytest.param({}, ListTags(ROOT, "nope"), Nowhere("nope"), id="an unknown id"),
    pytest.param(SCOPED, ListTags(ROOT, DA_ID), Alien(DA_ID, "document", AWAY), id="foreign document (brd test_project_scope.py:596)"),
    pytest.param({"cards": ((AWAY.id, a_card(id=F1_ID)),)}, ListTags(ROOT, F1_ID), Alien(F1_ID, "card", AWAY), id="foreign card"),
])
def test_list_tags(given, when, then):
    assert controller(**given).list_tags(when) == then
```

- [ ] **Step 14: Run them to make sure they fail**

Run: `uv run pytest tests/modules/board/application/test_add_tags.py tests/modules/board/application/test_remove_tags.py tests/modules/board/application/test_list_tags.py -q`
Expected: FAIL — `cannot import name 'AddTags' from 'unlit.modules.board.contract'` (and `No module named '...tag_service'` from `helpers.py`).

- [ ] **Step 15: Implement the service**

Run `uv run xarch where unlit/modules/board/application/services/tag_service.py`. Create it:

```python
from collections.abc import Sequence
from pathlib import Path

from unlit.modules.board.application.logic.owned_node import owned_node
from unlit.modules.board.application.logic.required_project import required_project
from unlit.modules.board.application.ports.card_repo import CardRepo
from unlit.modules.board.application.ports.current_project import CurrentProject
from unlit.modules.board.application.ports.tag_repo import TagRepo
from unlit.modules.board.domain.errors import NotTaggable
from unlit.modules.board.domain.published import Owner, TagCount
from unlit.modules.board.domain.tag import Tag

_TAGGABLE = ("document",)


class TagService:
    def __init__(self, tags: TagRepo, cards: CardRepo, current: CurrentProject) -> None:
        self._tags = tags
        self._cards = cards
        self._current = current

    def add(self, cwd: Path, entity_id: str, tags: Sequence[str]) -> tuple[str, ...]:
        self._tags.add(entity_id, self._taggable(cwd, entity_id, tags))
        return self._tags.on(entity_id)

    def remove(self, cwd: Path, entity_id: str, tags: Sequence[str]) -> tuple[str, ...]:
        self._tags.remove(entity_id, self._taggable(cwd, entity_id, tags))
        return self._tags.on(entity_id)

    def on(self, cwd: Path, entity_id: str) -> tuple[str, ...]:
        owned_node(entity_id, self._project(cwd), self._cards.graph())
        return self._tags.on(entity_id)

    def counts(self, cwd: Path) -> tuple[TagCount, ...]:
        return self._tags.counts(self._project(cwd).id)

    def _project(self, cwd: Path) -> Owner:
        return required_project(str(cwd), self._current.at(cwd))

    def _taggable(self, cwd: Path, entity_id: str, tags: Sequence[str]) -> tuple[str, ...]:
        node = owned_node(entity_id, self._project(cwd), self._cards.graph())
        if node.kind not in _TAGGABLE:
            raise NotTaggable(node.kind)
        return tuple(Tag(tag).value for tag in tags)
```

- [ ] **Step 16: Implement the contract**

Append to `unlit/modules/board/contract/commands.py`:

```python


@dataclass(frozen=True)
class AddTags:
    cwd: Path
    entity_id: str
    tags: tuple[str, ...]


@dataclass(frozen=True)
class RemoveTags:
    cwd: Path
    entity_id: str
    tags: tuple[str, ...]


@dataclass(frozen=True)
class ListTags:
    cwd: Path
    entity_id: str | None
```

In `unlit/modules/board/contract/results.py`, change line 3 to:

```python
from unlit.modules.board.domain.published import CardDetail, CardTree, Comment, DocumentDetail, IssueDetail, Owner, TagCount
```

Insert after the `Diverged` class (line 272-274), before `AddCardResult = ...`:

```python
@dataclass(frozen=True)
class Tagged:
    entity_id: str
    tags: tuple[str, ...]


@dataclass(frozen=True)
class Untagged:
    entity_id: str
    tags: tuple[str, ...]


@dataclass(frozen=True)
class Labels:
    entity_id: str
    tags: tuple[str, ...]


@dataclass(frozen=True)
class Tally:
    counts: tuple[TagCount, ...]


@dataclass(frozen=True)
class Untaggable:
    kind: str


@dataclass(frozen=True)
class Malformed:
    tag: str


```

Append after the last union (`RestoreDocumentResult = ...`):

```python
AddTagsResult = Tagged | Outside | Nowhere | Alien | Untaggable | Malformed
RemoveTagsResult = Untagged | Outside | Nowhere | Alien | Untaggable | Malformed
ListTagsResult = Labels | Tally | Outside | Nowhere | Alien
```

In `unlit/modules/board/contract/__init__.py`: add `AddTags`, `ListTags`, `RemoveTags` to the `commands` import; add `AddTagsResult`, `Labels`, `ListTagsResult`, `Malformed`, `RemoveTagsResult`, `Tagged`, `Tally`, `Untaggable`, `Untagged` to the `results` import; add `TagCount` to the `domain.published` import. In `__all__`, add after `"RestoreDocument",`:

```python
    "AddTags",
    "RemoveTags",
    "ListTags",
```

after `"Diverged",`:

```python
    "Tagged",
    "Untagged",
    "Labels",
    "Tally",
    "Untaggable",
    "Malformed",
```

after `"RestoreDocumentResult",`:

```python
    "AddTagsResult",
    "RemoveTagsResult",
    "ListTagsResult",
```

and after `"Owner",`:

```python
    "TagCount",
```

Run `uv run ruff check --fix unlit/modules/board/contract/`.

- [ ] **Step 17: Implement the controller methods and the wiring**

In `unlit/modules/board/application/controller.py`:
- add `from unlit.modules.board.application.services.tag_service import TagService` after the `issue_service` import;
- add `AddTags`, `AddTagsResult`, `Labels`, `ListTags`, `ListTagsResult`, `Malformed`, `RemoveTags`, `RemoveTagsResult`, `Tagged`, `Tally`, `Untaggable`, `Untagged` to the `contract` import;
- add `InvalidTag`, `NotTaggable` to the `domain.errors` import;
- replace `__init__` (line 138-142) with:

```python
    def __init__(self, service: CardService, issues: IssueService, comments: CommentService, documents: DocumentService,
                 tags: TagService) -> None:
        self._service = service
        self._issues = issues
        self._comments = comments
        self._documents = documents
        self._tags = tags
```

- append at the end of the class:

```python

    def add_tags(self, cmd: AddTags) -> AddTagsResult:
        try:
            tags = self._tags.add(cmd.cwd, cmd.entity_id, cmd.tags)
        except NoCurrentProject as error:
            return Outside(error.start)
        except EntityNotFound as error:
            return Nowhere(error.entity_id)
        except EntityInOtherProject as error:
            return Alien(error.entity_id, error.kind, error.owner)
        except NotTaggable as error:
            return Untaggable(error.kind)
        except InvalidTag as error:
            return Malformed(error.tag)
        return Tagged(cmd.entity_id, tags)

    def remove_tags(self, cmd: RemoveTags) -> RemoveTagsResult:
        try:
            tags = self._tags.remove(cmd.cwd, cmd.entity_id, cmd.tags)
        except NoCurrentProject as error:
            return Outside(error.start)
        except EntityNotFound as error:
            return Nowhere(error.entity_id)
        except EntityInOtherProject as error:
            return Alien(error.entity_id, error.kind, error.owner)
        except NotTaggable as error:
            return Untaggable(error.kind)
        except InvalidTag as error:
            return Malformed(error.tag)
        return Untagged(cmd.entity_id, tags)

    def list_tags(self, cmd: ListTags) -> ListTagsResult:
        try:
            if cmd.entity_id is None:
                return Tally(self._tags.counts(cmd.cwd))
            return Labels(cmd.entity_id, self._tags.on(cmd.cwd, cmd.entity_id))
        except NoCurrentProject as error:
            return Outside(error.start)
        except EntityNotFound as error:
            return Nowhere(error.entity_id)
        except EntityInOtherProject as error:
            return Alien(error.entity_id, error.kind, error.owner)
```

In `unlit/bootstrap/app.py`: add `from unlit.modules.board.adapters.db_tag_repo import DbTagRepo` after the `db_issue_repo` import and `from unlit.modules.board.application.services.tag_service import TagService` after the `issue_service` import; replace the two lines building `board` (line 120-121) with:

```python
    labels = DbTagRepo(store)
    board = BoardController(CardService(cards, current, SystemClock(), RandomIds(), issues, comments, documents), issues, notes,
                            documents, TagService(labels, cards, current))
```

Run `uv run ruff check --fix unlit/modules/board/application/controller.py unlit/bootstrap/app.py tests/`.

- [ ] **Step 18: Run the task's tests, then the gates**

Run: `uv run pytest tests/modules/board -q`
Expected: PASS.
Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `xarch check --strict` prints `OK: no violations` (in particular `scenario-coverage` sees every variant of the three new unions in its table, and `no-duplicates` sees no copy of `owned_node`).

- [ ] **Step 19: Commit**

```bash
git add unlit/modules/board tests/fakes/fake_tag_repo.py tests/modules/board unlit/bootstrap/app.py
git commit -m "feat: board tags, a document's tags added, removed and listed, the project's tags counted, through the controller"
```

---

### Task 2: The `unlit tag` group

**Files:**
- Modify: `unlit/cli/commands/board.py` (new helpers after `abroad`, line 269-270)
- Modify: `unlit/cli/commands/comments.py` (whole file shown)
- Create: `unlit/cli/commands/tags.py`
- Modify: `unlit/bootstrap/app.py` (import; `add_typer` after `doc`, line 129)
- Modify: `tests/cli/conftest.py` (import; `add_typer` after `doc`, line 38)
- Create: `tests/cli/commands/test_tags.py`
- Create: `tests/acceptance/test_tags.py`

**Interfaces:**
- Consumes (Task 1): `AddTags`, `RemoveTags`, `ListTags`, `Tagged`, `Untagged`, `Labels`, `Tally`, `Untaggable`, `Malformed`, `TagCount` from `unlit.modules.board.contract`; `BoardController.add_tags/remove_tags/list_tags`. Existing: `refuse(type, message, *, pretty)`, `render(data, *, pretty)` (`unlit/cli/terminal.py`); `outside(start, *, pretty=False)`, `foreign_message(what, item_id, owner)` (`unlit/cli/commands/board.py`); `board_controller(ctx)`.
- Produces: in `unlit/cli/commands/board.py`: `nowhere(entity_id: str, *, pretty: bool = False) -> NoReturn`, `alien(entity_id: str, kind: str, owner: Owner, *, pretty: bool = False) -> NoReturn`, `malformed(tag: str, *, pretty: bool = False) -> NoReturn` (Task 3 uses `malformed`); `unlit/cli/commands/tags.py` with `app` (the group).

- [ ] **Step 1: Write the failing rendering test**

Run `uv run xarch where tests/cli/commands/test_tags.py` (rendering). Create it:

```python
import json
import re
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.contract import (
    AddTags,
    Alien,
    Labels,
    ListTags,
    Malformed,
    Nowhere,
    Outside,
    Owner,
    RemoveTags,
    TagCount,
    Tagged,
    Tally,
    Untaggable,
    Untagged,
)

AWAY = Owner(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away")
DOC_ID = "d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0"
CARD_ID = "c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1"
NOT_ABOVE = "no registered project at or above /r/x; run `unlit init` there"
INVALID = "invalid tag 'bad tag': use lowercase letters, digits, '-', '_' and '/'"
FLAGS = ["--pretty", "--human"]


def _foreign(kind: str, item_id: str) -> str:
    return f"no {kind} with id {item_id} in this project; it belongs to project away ({AWAY.id})"


def _error(type: str, message: str) -> str:
    return json.dumps({"ok": False, "error": {"type": type, "message": message}}) + "\n"


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


def _board(**answers) -> Mock:
    return Mock(spec=BoardController, **answers)


FOUND_REFUSALS = [
    pytest.param(Outside("/r/x"), "ProjectNotFoundError", NOT_ABOVE, id="outside every project"),
    pytest.param(Nowhere("nope"), "EntityNotFoundError", "no entity with id nope", id="no entity (brd entities.py:34)"),
    pytest.param(Alien("f1", "card", AWAY), "CardNotFoundError", _foreign("card", "f1"),
                 id="another project's card (brd test_project_scope.py:600)"),
    pytest.param(Alien("i9", "issue", AWAY), "IssueNotFoundError", _foreign("issue", "i9"), id="another project's issue"),
    pytest.param(Alien("d9", "document", AWAY), "DocumentNotFoundError", _foreign("document", "d9"),
                 id="another project's document (brd test_project_scope.py:584)"),
]
CHANGE_REFUSALS = [
    *FOUND_REFUSALS,
    pytest.param(Untaggable("card"), "NotTaggableError", "cards can't be tagged", id="a card (brd test_cli_social.py:44)"),
    pytest.param(Untaggable("issue"), "NotTaggableError", "issues can't be tagged", id="an issue"),
    pytest.param(Malformed("bad tag"), "InvalidTagError", INVALID, id="an invalid tag by repr (brd tags.py:13)"),
    pytest.param(Malformed("émoji"), "InvalidTagError", "invalid tag 'émoji': use lowercase letters, digits, '-', '_' and '/'",
                 id="a non-ascii tag by repr, unescaped in the message"),
]
VERBS = [pytest.param("add", "add_tags", id="add"), pytest.param("remove", "remove_tags", id="remove")]


@pytest.mark.parametrize("args, answers", [
    pytest.param(["tag", "add", DOC_ID, "a"], {"add_tags": lambda cmd: Tagged(DOC_ID, ("a", "b"))}, id="add"),
    pytest.param(["tag", "remove", DOC_ID, "c"], {"remove_tags": lambda cmd: Untagged(DOC_ID, ("a", "b"))}, id="remove"),
    pytest.param(["tag", "list", DOC_ID], {"list_tags": lambda cmd: Labels(DOC_ID, ("a", "b"))}, id="list one"),
])
def test_an_entitys_tags_are_one_line_of_its_id_and_its_tags(client, args, answers):
    shown = client(board=_board(**answers))(args).output
    document = json.loads(shown)
    assert (shown.count("\n"), list(document["data"]), document) == (
        1, ["id", "tags"], {"ok": True, "data": {"id": DOC_ID, "tags": ["a", "b"]}})


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("args, answers, shown", [
    pytest.param(["tag", "add", DOC_ID, "a"], {"add_tags": lambda cmd: Tagged(DOC_ID, ("a", "b"))},
                 f"{{'id': '{DOC_ID}', 'tags': ['a', 'b']}}", id="add (brd test_pretty.py:25)"),
    pytest.param(["tag", "remove", DOC_ID, "a"], {"remove_tags": lambda cmd: Untagged(DOC_ID, ())},
                 f"{{'id': '{DOC_ID}', 'tags': []}}", id="remove, none left"),
    pytest.param(["tag", "list", CARD_ID], {"list_tags": lambda cmd: Labels(CARD_ID, ())}, f"{{'id': '{CARD_ID}', 'tags': []}}",
                 id="list one, an own card"),
    pytest.param(["tag", "list"], {"list_tags": lambda cmd: Tally((TagCount("x", 2), TagCount("y", 1)))},
                 "[{'tag': 'x', 'count': 2}, {'tag': 'y', 'count': 1}]", id="list all"),
    pytest.param(["tag", "list"], {"list_tags": lambda cmd: Tally(())}, "", id="list all, none, one empty line"),
])
def test_pretty_tags_are_the_python_text_of_the_data(client, flag, args, answers, shown):
    assert client(board=_board(**answers))([*args, flag]).output == shown + "\n"


@pytest.mark.parametrize("result, data", [
    pytest.param(Tally((TagCount("x", 2), TagCount("y", 1))), [{"tag": "x", "count": 2}, {"tag": "y", "count": 1}],
                 id="each tag and its count, in order (brd test_tags.py:42)"),
    pytest.param(Tally(()), [], id="no tags, an empty list (brd test_cli_social.py:46)"),
])
def test_every_tag_is_one_line_of_tag_and_count_objects(client, result, data):
    shown = client(board=_board(list_tags=lambda cmd: result))(["tag", "list"]).output
    document = json.loads(shown)
    assert (shown.count("\n"), document, [list(item) for item in document["data"]]) == (
        1, {"ok": True, "data": data}, [["tag", "count"]] * len(data))


@pytest.mark.parametrize("verb, method", VERBS)
@pytest.mark.parametrize("result, type, message", CHANGE_REFUSALS)
def test_a_refused_change(client, verb, method, result, type, message):
    shown = client(board=_board(**{method: lambda cmd: result}))(["tag", verb, "X", "t"]).output
    assert shown == _error(type, message)


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("verb, method", VERBS)
@pytest.mark.parametrize("result, type, message", CHANGE_REFUSALS)
def test_a_pretty_refused_change_is_one_error_line(client, flag, verb, method, result, type, message):
    shown = client(board=_board(**{method: lambda cmd: result}))(["tag", verb, "X", "t", flag]).output
    assert shown == f"Error ({type}): {message}\n"


@pytest.mark.parametrize("args", [pytest.param(["tag", "list"], id="no id"), pytest.param(["tag", "list", "X"], id="an id")])
@pytest.mark.parametrize("result, type, message", FOUND_REFUSALS)
def test_a_refused_list(client, args, result, type, message):
    assert client(board=_board(list_tags=lambda cmd: result))(args).output == _error(type, message)


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, type, message", FOUND_REFUSALS)
def test_a_pretty_refused_list_is_one_error_line(client, flag, result, type, message):
    shown = client(board=_board(list_tags=lambda cmd: result))(["tag", "list", "X", flag]).output
    assert shown == f"Error ({type}): {message}\n"


@pytest.mark.parametrize("args, method, answer, sent", [
    pytest.param(["add", "D", "a", "b"], "add_tags", Tagged("D", ()), lambda cwd: AddTags(cwd, "D", ("a", "b")), id="add"),
    pytest.param(["add", "D", "#A", "--pretty"], "add_tags", Tagged("D", ()), lambda cwd: AddTags(cwd, "D", ("#A",)),
                 id="a tag sent as typed, the flag after it"),
    pytest.param(["remove", "D", "a"], "remove_tags", Untagged("D", ()), lambda cwd: RemoveTags(cwd, "D", ("a",)), id="remove"),
    pytest.param(["list"], "list_tags", Tally(()), lambda cwd: ListTags(cwd, None), id="list, no id"),
    pytest.param(["list", "D"], "list_tags", Labels("D", ()), lambda cwd: ListTags(cwd, "D"), id="list, an id"),
])
def test_a_tag_command_sends_the_resolved_working_directory_and_what_was_given(client, tmp_path: Path, monkeypatch, args, method,
                                                                                answer, sent):
    monkeypatch.chdir(tmp_path)
    board = _board(**{method: Mock(return_value=answer)})
    client(board=board)(["tag", *args])
    assert getattr(board, method).call_args.args == (sent(tmp_path.resolve()),)


@pytest.mark.parametrize("args", [
    pytest.param(["tag", "add"], id="add without an id"),
    pytest.param(["tag", "add", "D"], id="add without a tag"),
    pytest.param(["tag", "remove"], id="remove without an id"),
    pytest.param(["tag", "remove", "D"], id="remove without a tag"),
])
def test_a_missing_argument_is_a_usage_error_that_does_not_ask_the_controller(client, args):
    board = _board()
    result = client(board=board)(args)
    assert (result.exit_code, "Missing argument" in _plain(result.output), board.add_tags.called, board.remove_tags.called) == (
        2, True, False, False)


def test_the_tag_group_help_names_itself_and_its_commands_in_order(client):
    shown = _plain(client()(["tag", "--help"]).output)
    bare = _plain(client()(["tag"]).output)
    order = [shown.index(text) for text in ("Add tags.", "Remove tags.", "List one entity's tags")]
    assert ("Tag documents." in shown, "Tag documents." in bare, order == sorted(order)) == (True, True, True)


@pytest.mark.parametrize("verb, texts", [
    pytest.param("add", ("Add tags.", "ENTITY_ID", "Document id.", "TAG...", "Tags to add.", "--pretty", "--human",
                         "Human-readable output."), id="add"),
    pytest.param("remove", ("Remove tags.", "ENTITY_ID", "Document id.", "TAG...", "Tags to remove.", "--pretty", "--human"),
                 id="remove"),
    pytest.param("list", ("List one entity's tags, or every tag in the project with counts.", "ENTITY_ID", "Only this entity's tags.",
                          "--pretty", "--human"), id="list"),
])
def test_each_tag_command_help_explains_its_arguments(client, verb, texts):
    shown = _plain(client()(["tag", verb, "--help"]).output)
    assert [text in shown for text in texts] == [True] * len(texts)
```

In `tests/cli/conftest.py`, add `from unlit.cli.commands import tags as tags_commands` after the `projects` import, and after `cli.add_typer(documents_commands.app, name="doc")` add:

```python
        cli.add_typer(tags_commands.app, name="tag")
```

- [ ] **Step 2: Run it to make sure it fails**

Run: `uv run pytest tests/cli/commands/test_tags.py -q`
Expected: FAIL — `ImportError: cannot import name 'tags' from 'unlit.cli.commands'` (from `conftest.py`).

- [ ] **Step 3: Implement the shared refusals and the group**

In `unlit/cli/commands/board.py`, insert after `abroad` (line 269-270):

```python
_NOT_FOUND = {"card": "CardNotFoundError", "issue": "IssueNotFoundError", "document": "DocumentNotFoundError"}


def nowhere(entity_id: str, *, pretty: bool = False) -> NoReturn:
    refuse("EntityNotFoundError", f"no entity with id {entity_id}", pretty=pretty)


def alien(entity_id: str, kind: str, owner: Owner, *, pretty: bool = False) -> NoReturn:
    refuse(_NOT_FOUND[kind], foreign_message(kind, entity_id, owner), pretty=pretty)


def malformed(tag: str, *, pretty: bool = False) -> NoReturn:
    refuse("InvalidTagError", f"invalid tag {tag!r}: use lowercase letters, digits, '-', '_' and '/'", pretty=pretty)
```

Replace `unlit/cli/commands/comments.py` with (output unchanged; the two refusals now come from `board.py`):

```python
import sys
from pathlib import Path

import typer

from unlit.cli.commands.board import alien, comment_dict, comment_lines, foreign_message, nowhere, outside
from unlit.cli.dependencies import board_controller
from unlit.cli.terminal import refuse, render
from unlit.modules.board.contract import (
    AddComment,
    Alien,
    Anonymous,
    Blank,
    Commented,
    DeleteComment,
    Erased,
    ListComments,
    Mute,
    Nowhere,
    Outside,
    Overseas,
    Thread,
    Unheard,
)

app = typer.Typer(help="Comment on cards and issues.", no_args_is_help=True)

_EntityId = typer.Argument(..., metavar="ENTITY_ID", help="Card or issue id.")
_Body = typer.Argument(..., metavar="BODY", help='Comment text; "-" reads it from stdin.')
_Author = typer.Option(None, "--author", help="Author name (default: $UNLIT_AUTHOR, then $BRD_AUTHOR, then the OS user).")
_Pretty = typer.Option(False, "--pretty", "--human", help="Human-readable output.")
_CommentId = typer.Argument(..., metavar="COMMENT_ID", help="Comment id.")


@app.command(name="add")
def add(
    ctx: typer.Context,
    entity_id: str = _EntityId,
    body: str = _Body,
    author: str | None = _Author,
    pretty: bool = _Pretty,
) -> None:
    """Add a comment."""
    text = sys.stdin.read() if body == "-" else body
    match board_controller(ctx).add_comment(AddComment(Path.cwd().resolve(), entity_id, text, author)):
        case Commented(comment):
            render(comment_dict(comment), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Anonymous():
            refuse("NoAuthorError", "no comment author; pass --author or set $UNLIT_AUTHOR", pretty=pretty)
        case Nowhere(missing_id):
            nowhere(missing_id, pretty=pretty)
        case Alien(foreign_id, kind, owner):
            alien(foreign_id, kind, owner, pretty=pretty)
        case Mute(kind):
            refuse("NotCommentableError", f"{kind}s can't be commented on", pretty=pretty)
        case Blank():
            refuse("EmptyCommentError", "comment body is empty", pretty=pretty)


@app.command(name="list")
def list_comments(ctx: typer.Context, entity_id: str = _EntityId, pretty: bool = _Pretty) -> None:
    """List comments, oldest first."""
    match board_controller(ctx).list_comments(ListComments(Path.cwd().resolve(), entity_id)):
        case Thread(comments):
            render("\n".join(comment_lines(comments)) if pretty else [comment_dict(comment) for comment in comments], pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Nowhere(missing_id):
            nowhere(missing_id, pretty=pretty)
        case Alien(foreign_id, kind, owner):
            alien(foreign_id, kind, owner, pretty=pretty)


@app.command(name="delete")
def delete(ctx: typer.Context, comment_id: str = _CommentId, pretty: bool = _Pretty) -> None:
    """Delete a comment."""
    match board_controller(ctx).delete_comment(DeleteComment(Path.cwd().resolve(), comment_id)):
        case Erased(comment):
            render(comment_dict(comment), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Unheard(missing_id):
            refuse("CommentNotFoundError", f"no comment with id {missing_id}", pretty=pretty)
        case Overseas(foreign_id, owner):
            refuse("CommentNotFoundError", foreign_message("comment", foreign_id, owner), pretty=pretty)
```

Run `uv run xarch where unlit/cli/commands/tags.py` (cli, rendering tier). Create `unlit/cli/commands/tags.py`:

```python
from collections.abc import Sequence
from pathlib import Path

import typer

from unlit.cli.commands.board import alien, malformed, nowhere, outside
from unlit.cli.dependencies import board_controller
from unlit.cli.terminal import refuse, render
from unlit.modules.board.contract import (
    AddTags,
    Alien,
    Labels,
    ListTags,
    Malformed,
    Nowhere,
    Outside,
    RemoveTags,
    Tagged,
    Tally,
    Untaggable,
    Untagged,
)

app = typer.Typer(help="Tag documents.", no_args_is_help=True)

_DocumentId = typer.Argument(..., metavar="ENTITY_ID", help="Document id.")
_Added = typer.Argument(..., metavar="TAG...", help="Tags to add.")
_Removed = typer.Argument(..., metavar="TAG...", help="Tags to remove.")
_Only = typer.Argument(None, metavar="ENTITY_ID", help="Only this entity's tags.")
_Pretty = typer.Option(False, "--pretty", "--human", help="Human-readable output.")


@app.command(name="add")
def add(ctx: typer.Context, entity_id: str = _DocumentId, tags: list[str] = _Added, pretty: bool = _Pretty) -> None:
    """Add tags."""
    match board_controller(ctx).add_tags(AddTags(Path.cwd().resolve(), entity_id, tuple(tags))):
        case Tagged(tagged_id, held):
            render(_labels(tagged_id, held), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Nowhere(missing_id):
            nowhere(missing_id, pretty=pretty)
        case Alien(foreign_id, kind, owner):
            alien(foreign_id, kind, owner, pretty=pretty)
        case Untaggable(kind):
            refuse("NotTaggableError", f"{kind}s can't be tagged", pretty=pretty)
        case Malformed(tag):
            malformed(tag, pretty=pretty)


@app.command(name="remove")
def remove(ctx: typer.Context, entity_id: str = _DocumentId, tags: list[str] = _Removed, pretty: bool = _Pretty) -> None:
    """Remove tags."""
    match board_controller(ctx).remove_tags(RemoveTags(Path.cwd().resolve(), entity_id, tuple(tags))):
        case Untagged(tagged_id, held):
            render(_labels(tagged_id, held), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Nowhere(missing_id):
            nowhere(missing_id, pretty=pretty)
        case Alien(foreign_id, kind, owner):
            alien(foreign_id, kind, owner, pretty=pretty)
        case Untaggable(kind):
            refuse("NotTaggableError", f"{kind}s can't be tagged", pretty=pretty)
        case Malformed(tag):
            malformed(tag, pretty=pretty)


@app.command(name="list")
def list_tags(ctx: typer.Context, entity_id: str | None = _Only, pretty: bool = _Pretty) -> None:
    """List one entity's tags, or every tag in the project with counts."""
    match board_controller(ctx).list_tags(ListTags(Path.cwd().resolve(), entity_id)):
        case Labels(tagged_id, held):
            render(_labels(tagged_id, held), pretty=pretty)
        case Tally(counts):
            render([{"tag": count.tag, "count": count.count} for count in counts], pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Nowhere(missing_id):
            nowhere(missing_id, pretty=pretty)
        case Alien(foreign_id, kind, owner):
            alien(foreign_id, kind, owner, pretty=pretty)


def _labels(entity_id: str, tags: Sequence[str]) -> dict[str, object]:
    return {"id": entity_id, "tags": list(tags)}
```

In `unlit/bootstrap/app.py`, add `from unlit.cli.commands import tags as tags_commands` after the `projects` import and, after `cli.add_typer(documents_commands.app, name="doc")`:

```python
    cli.add_typer(tags_commands.app, name="tag")
```

Run `uv run ruff check --fix unlit/cli unlit/bootstrap tests/cli`.

- [ ] **Step 4: Run the rendering tests**

Run: `uv run pytest tests/cli -q`
Expected: PASS (including every existing `tests/cli/commands/test_comments.py` test, unchanged).

- [ ] **Step 5: Write the failing acceptance test**

Run `uv run xarch where tests/acceptance/test_tags.py` (acceptance). Create it:

```python
import json
from pathlib import Path

import pytest

INVALID = {"type": "InvalidTagError", "message": "invalid tag 'bad tag': use lowercase letters, digits, '-', '_' and '/'"}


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


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _project(client, folder: Path, monkeypatch) -> dict:
    folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(folder)
    return _data(client(["init"]))


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return tmp_path / "home"


@pytest.fixture
def home(client, root: Path, monkeypatch) -> dict:
    return _project(client, root, monkeypatch)


@pytest.fixture
def doc(client, root: Path, home) -> str:
    _write(root / "docs" / "a.md", "hello")
    return _data(client(["doc", "add", "docs/a.md"]))["id"]


@pytest.fixture
def away(client, tmp_path: Path, monkeypatch, home) -> dict:
    project = _project(client, tmp_path / "away", monkeypatch)
    _write(tmp_path / "away" / "docs" / "notes.md", "far")
    far = _data(client(["doc", "add", "docs/notes.md"]))["id"]
    _data(client(["tag", "add", far, "t"]))
    monkeypatch.chdir(tmp_path / "home")
    return {"project": project, "doc": far}


def test_tag_add_remove_and_list_a_documents_tags(client, doc):
    added = _data(client(["tag", "add", doc, "one", "two"]))
    removed = _data(client(["tag", "remove", doc, "one"]))
    assert (added, removed, _data(client(["tag", "list"])), _data(client(["tag", "list", doc]))) == (
        {"id": doc, "tags": ["one", "two"]}, {"id": doc, "tags": ["two"]}, [{"tag": "two", "count": 1}],
        {"id": doc, "tags": ["two"]})


def test_tags_are_normalised_sorted_and_stored_once(client, doc):
    assert _data(client(["tag", "add", doc, "B", "#a", "A", " b "])) == {"id": doc, "tags": ["a", "b"]}


@pytest.mark.parametrize("verb", ["add", "remove"])
@pytest.mark.parametrize("make, message", [
    pytest.param(["add", "--title", "Work"], "cards can't be tagged", id="a card (brd test_cli_social.py:44)"),
    pytest.param(["issue", "open", "--title", "Q"], "issues can't be tagged", id="an issue"),
])
def test_a_card_or_an_issue_is_not_taggable(client, home, verb, make, message):
    entity = _data(client(make))["id"]
    refused = [_error(client(["tag", verb, entity, *tags])) for tags in (["x"], ["bad tag"])]
    assert refused == [{"type": "NotTaggableError", "message": message}] * 2


def test_an_own_cards_tag_list_is_empty(client, home):
    card = _data(client(["add", "--title", "Work"]))["id"]
    assert _data(client(["tag", "list", card])) == {"id": card, "tags": []}


@pytest.mark.parametrize("args", [
    pytest.param(["tag", "add", "nope", "x"], id="add (brd test_cli_social.py:45)"),
    pytest.param(["tag", "remove", "nope", "x"], id="remove"),
    pytest.param(["tag", "list", "nope"], id="list"),
])
def test_an_unknown_id_is_no_entity(client, home, args):
    assert _error(client(args)) == {"type": "EntityNotFoundError", "message": "no entity with id nope"}


def test_tag_list_of_a_project_without_tags_is_empty(client, home):
    assert (_data(client(["tag", "list"])), _shown(client(["tag", "list", "--pretty"]))) == ([], "\n")


def test_an_invalid_tag_is_refused_and_nothing_is_written(client, doc):
    refused_add = _error(client(["tag", "add", doc, "good", "bad tag"]))
    after_add = _data(client(["tag", "list", doc]))
    _data(client(["tag", "add", doc, "a"]))
    refused_remove = _error(client(["tag", "remove", doc, "a", "bad tag"]))
    assert (refused_add, after_add, refused_remove, _data(client(["tag", "list", doc]))) == (
        INVALID, {"id": doc, "tags": []}, INVALID, {"id": doc, "tags": ["a"]})


@pytest.mark.parametrize("args", [
    pytest.param(["tag", "add", "x", "t"], id="add"),
    pytest.param(["tag", "remove", "x", "t"], id="remove"),
    pytest.param(["tag", "list"], id="list"),
    pytest.param(["tag", "list", "x"], id="list one"),
])
def test_a_tag_command_outside_every_project_is_refused(client, tmp_path: Path, monkeypatch, home, args):
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    monkeypatch.chdir(outside)
    assert _error(client(args)) == {
        "type": "ProjectNotFoundError", "message": f"no registered project at or above {outside.resolve()}; run `unlit init` there"}


def test_another_projects_document_is_refused_and_its_tags_kept(client, tmp_path: Path, monkeypatch, home, away):
    far, owner = away["doc"], away["project"]
    foreign = {"type": "DocumentNotFoundError",
               "message": f"no document with id {far} in this project; it belongs to project away ({owner['id']})"}
    refused = [_error(client(["tag", *args])) for args in (["add", far, "x"], ["add", far, "bad tag"], ["remove", far, "t"],
                                                          ["list", far])]
    pretty = _refused(client(["tag", "list", far, "--pretty"]))
    here = _data(client(["tag", "list"]))
    monkeypatch.chdir(tmp_path / "away")
    assert (refused, pretty, here, _data(client(["tag", "list", far]))) == (
        [foreign] * 4, f"Error (DocumentNotFoundError): {foreign['message']}\n", [], {"id": far, "tags": ["t"]})


def test_deleting_a_document_deletes_its_tags(client, doc):
    _data(client(["tag", "add", doc, "x"]))
    assert (_data(client(["delete", doc])), _data(client(["tag", "list"]))) == ({"deleted": [doc]}, [])


def test_pretty_tag_text_is_brds(client, doc):
    added = _shown(client(["tag", "add", doc, "x", "--pretty"]))
    listed = _shown(client(["tag", "list", "--human"]))
    card = _data(client(["add", "--title", "Work"]))["id"]
    refused = _refused(client(["tag", "add", card, "x", "--pretty"]))
    assert (added, listed, refused) == (
        f"{{'id': '{doc}', 'tags': ['x']}}\n", "[{'tag': 'x', 'count': 1}]\n", "Error (NotTaggableError): cards can't be tagged\n")


@pytest.mark.parametrize("args", [
    pytest.param(["tag", "add"], id="add without an id"),
    pytest.param(["tag", "add", "x"], id="add without a tag"),
    pytest.param(["tag", "remove", "x"], id="remove without a tag"),
])
def test_a_tag_command_without_its_arguments_is_a_usage_error(client, home, args):
    assert client(args).exit_code == 2


def test_bare_tag_shows_the_group_help(client):
    shown = client(["tag"]).output
    assert ("Tag documents." in shown, "Add tags." in shown, "Remove tags." in shown) == (True, True, True)
```

- [ ] **Step 6: Run it**

Run: `uv run pytest tests/acceptance/test_tags.py -q`
Expected: PASS (the command group exists since Step 3; if any row fails, fix the code, not the row, unless the row contradicts the spec).

- [ ] **Step 7: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `OK: no violations`.

- [ ] **Step 8: Commit**

```bash
git add unlit/cli unlit/bootstrap/app.py tests/cli tests/acceptance/test_tags.py
git commit -m "feat: unlit tag add, remove and list, a document's tags changed and shown, a card's or a foreign id refused"
```

---

### Task 3: Tags on documents — `doc add --tag`, `doc list --tag`, tags in every summary

**Files:**
- Modify: `unlit/modules/board/domain/published.py` (`DocumentDetail`, line 127-136)
- Modify: `unlit/modules/board/application/services/document_service.py` (whole file shown)
- Modify: `unlit/modules/board/contract/commands.py` (`AddDocument` line 127-131, `ListDocuments` line 134-137), `unlit/modules/board/contract/results.py` (two unions)
- Modify: `unlit/modules/board/application/controller.py` (`add_document`, `list_documents`)
- Modify: `unlit/bootstrap/app.py` (`DocumentService(...)` and the line building `board`)
- Modify: `unlit/cli/commands/board.py` (`document_summary`, `_document_text`)
- Modify: `unlit/cli/commands/documents.py` (imports, options, `add`, `list_documents`, `_lines`)
- Modify: `tests/modules/board/builders.py` (`a_doc_detail`)
- Modify: `tests/modules/board/application/helpers.py` (`DocumentService(...)` line)
- Modify: `tests/modules/board/domain/test_published.py` (the `DocumentDetail` field list)
- Modify: `tests/modules/board/application/test_add_document.py`, `test_list_documents.py`, `test_show_card.py`, `test_update_document.py`, `test_restore_document.py`
- Modify: `tests/cli/commands/test_documents.py`, `tests/cli/commands/test_board.py`
- Modify: `tests/acceptance/test_documents.py`

**Interfaces:**
- Consumes (Task 1): `Tag(raw).value`, `InvalidTag(tag)`, `TagRepo.on/add`, `FakeTagRepo` (`wired(tags=...)`, `Wired.tags.stored`), `Malformed(tag)`. (Task 2): `malformed(tag, *, pretty=False)` in `unlit/cli/commands/board.py`.
- Produces: `DocumentDetail.tags: tuple[str, ...] = ()` (last field); `DocumentService(documents, sources, backups, current, clock, ids, cards, tags: TagRepo)`; `DocumentService.add(cwd, path, title, tags: Sequence[str] = ())`; `DocumentService.list_documents(cwd, missing, tags: Sequence[str] = ())`; `AddDocument(cwd, path, title, tags: tuple[str, ...] = ())`; `ListDocuments(cwd, missing, tags: tuple[str, ...] = ())`; `AddDocumentResult = Tracked | Outside | Escaped | Plain | Sourceless | Taken | Ambiguous | Malformed`; `ListDocumentsResult = Catalogued | Outside | Escaped | Malformed`; builder `a_doc_detail(document, state="ok", content="# Notes\n", owner=HOME, tags=())`.

- [ ] **Step 1: Write the failing use-case rows**

In `tests/modules/board/builders.py`, replace `a_doc_detail` (line 116-117) with:

```python
def a_doc_detail(document: Document, state: str = "ok", content: str | None = "# Notes\n", owner: Owner = HOME,
                 tags: tuple[str, ...] = ()) -> DocumentDetail:
    return DocumentDetail(document=document, state=state, content=content, owner=owner, tags=tags)
```

In `tests/modules/board/domain/test_published.py`, change the `DocumentDetail` assertion (line 69) to:

```python
    assert [field.name for field in fields(DocumentDetail)] == ["document", "state", "content", "owner", "tags"]
```

In `tests/modules/board/application/test_add_document.py`: add `Malformed` to the contract import. Append these rows to the `test_add_document` parametrize list (before the closing `])`):

```python
    pytest.param({"sources": A_AT}, AddDocument(ROOT, Path("docs/a.md"), None, ("design", "#WIP")),
                 Tracked(a_doc_detail(_new("docs/a.md"), tags=("design", "wip"))),
                 id="tags normalised and sorted (brd test_documents.py:40, test_cli_docs.py:21)"),
    pytest.param({"sources": A_AT}, AddDocument(ROOT, Path("docs/a.md"), None, ("x", "X", "#x")),
                 Tracked(a_doc_detail(_new("docs/a.md"), tags=("x",))), id="one tag in three spellings is stored once"),
    pytest.param({"sources": A_AT}, AddDocument(ROOT, Path("docs/a.md"), None, ("bad tag",)), Malformed("bad tag"),
                 id="an invalid tag, the raw value kept (brd test_documents.py:78)"),
    pytest.param({"sources": A_AT}, AddDocument(ROOT, Path("docs/a.md"), None, ("good", "bad tag")), Malformed("bad tag"),
                 id="the first refused tag after a valid one"),
    pytest.param({"sources": {ROOT / "notes.txt": NOTES}}, AddDocument(ROOT, Path("notes.txt"), None, ("bad tag",)),
                 Plain("notes.txt"), id="the path rules before the tags"),
    pytest.param({"documents": D1_HOME, "sources": NOTES_AT}, AddDocument(ROOT, Path("docs/notes.md"), None, ("bad tag",)),
                 Taken("docs/notes.md", D1_ID), id="uniqueness before the tags"),
    pytest.param({"current": None}, AddDocument(Path("/elsewhere"), Path("a.md"), None, ("bad tag",)), Outside("/elsewhere"),
                 id="the current project before the tags"),
```

Append to the `test_a_refused_add_stores_no_document_and_no_backup` parametrize list:

```python
    pytest.param({"sources": A_AT}, AddDocument(ROOT, Path("docs/a.md"), None, ("good", "bad tag")), (),
                 id="an invalid tag (brd test_documents.py:78)"),
```

and change that test's assertion to:

```python
    assert (wiring.documents.in_project(HOME.id), wiring.backups.stored, wiring.tags.stored) == (kept, {}, set())
```

Append:

```python
def test_an_added_documents_tags_are_stored_for_it():
    wiring = wired(sources=A_AT)
    wiring.board.add_document(AddDocument(ROOT, Path("docs/a.md"), None, ("design", "#WIP")))
    assert wiring.tags.stored == {(NEW, "design"), (NEW, "wip")}
```

In `tests/modules/board/application/test_list_documents.py`: add `Malformed` to the contract import; add after `ESCAPING = ...`:

```python
AB = {"documents": ((HOME.id, A), (HOME.id, B)), "sources": BOTH_AT, "backups": BOTH_KEPT,
      "tags": ((D1_ID, "x"), (D1_ID, "y"), (D2_ID, "x"))}
```

Append these rows to the `test_list_documents` parametrize list:

```python
    pytest.param(AB, ListDocuments(ROOT, False, ("x", "y")), Catalogued((a_doc_detail(A, tags=("x", "y")),)),
                 id="every wanted tag must be held (brd test_cli_docs.py:36)"),
    pytest.param(AB, ListDocuments(ROOT, False, ("X",)), Catalogued((a_doc_detail(A, tags=("x", "y")), a_doc_detail(B, tags=("x",)))),
                 id="a wanted tag is normalised"),
    pytest.param(AB, ListDocuments(ROOT, False), Catalogued((a_doc_detail(A, tags=("x", "y")), a_doc_detail(B, tags=("x",)))),
                 id="no tag wanted keeps all, each with its tags"),
    pytest.param(AB, ListDocuments(ROOT, False, ("z",)), Catalogued(()), id="a tag nobody holds"),
    pytest.param({"documents": TRIO, "sources": NOTES_AT, "backups": {D1_ID: NOTES, D2_ID: OLD_BYTES},
                  "tags": ((D1_ID, "x"), (D2_ID, "x"))},
                 ListDocuments(ROOT, True, ("x",)), Catalogued((a_doc_detail(TWO, "missing", "# Old\n", tags=("x",)),)),
                 id="missing and a tag, both filters"),
    pytest.param({"documents": ((HOME.id, a_doc()), (AWAY.id, a_doc(DA_ID))), "sources": NOTES_AT, "backups": {D1_ID: NOTES, DA_ID: NOTES},
                  "tags": ((DA_ID, "t"),)}, ListDocuments(ROOT, False, ("t",)), Catalogued(()),
                 id="another project's tagged document is never listed (brd test_cli_leak_guard.py:182)"),
    pytest.param({"documents": D1_HOME, "sources": NOTES_AT, "backups": KEPT}, ListDocuments(ROOT, False, ("bad tag",)),
                 Malformed("bad tag"), id="an invalid tag (brd test_cli_docs.py:44)"),
    pytest.param({"documents": ESCAPING, "sources": {Path("/r/outside.md"): CHANGED}, "backups": KEPT},
                 ListDocuments(ROOT, False, ("bad tag",)), Malformed("bad tag"), id="the tags before the sync"),
    pytest.param({"current": None}, ListDocuments(Path("/elsewhere"), False, ("bad tag",)), Outside("/elsewhere"),
                 id="the current project before the tags"),
```

Append:

```python
def test_an_invalid_tag_filter_syncs_nothing():
    wiring = wired(documents=D1_HOME, sources={NOTES_PATH: CHANGED}, backups=KEPT)
    wiring.board.list_documents(ListDocuments(ROOT, False, ("bad tag",)))
    assert (wiring.documents.in_project(HOME.id), wiring.backups.stored) == ((a_doc(),), KEPT)
```

In `tests/modules/board/application/test_show_card.py`, append to the `test_show_card` parametrize list:

```python
    pytest.param({"documents": D1_HOME, "sources": {NOTES_PATH: NOTES}, "backups": {D1_ID: NOTES}, "tags": ((D1_ID, "x"),)},
                 ShowCard(HERE, D1_ID), Displayed(a_doc_detail(a_doc(), tags=("x",))), id="a document with its tags"),
    pytest.param({"documents": ((AWAY.id, a_doc(DA_ID)),), "sources": {AWAY_ROOT / "docs" / "notes.md": NOTES}, "backups": {DA_ID: NOTES},
                  "tags": ((DA_ID, "t"),)}, ShowCard(HERE, DA_ID), Displayed(a_doc_detail(a_doc(DA_ID), owner=AWAY, tags=("t",))),
                 id="another project's document shows its tags, show is global (brd test_project_scope.py:916)"),
```

In `tests/modules/board/application/test_update_document.py`, append to the `test_update_document` parametrize list:

```python
    pytest.param({**_given("docs/old.md"), "tags": ((D1_ID, "x"),)}, UpdateDocument(ROOT, D1_ID, None, None),
                 Amended(a_doc_detail(D1, "ok", "x", tags=("x",))), id="the stored tags in the answer"),
```

In `tests/modules/board/application/test_restore_document.py`, append to the `test_restore_document` parametrize list:

```python
    pytest.param({"documents": HOME_D1, "backups": KEPT, "tags": ((D1_ID, "x"),)}, RESTORE,
                 Restored(a_doc_detail(D1, "ok", "v1", tags=("x",))),
                 id="the stored tags in the answer"),
```

- [ ] **Step 2: Run them to make sure they fail**

Run: `uv run pytest tests/modules/board -q`
Expected: FAIL — `TypeError: DocumentDetail.__init__() got an unexpected keyword argument 'tags'` (and `AddDocument() takes 4 positional arguments but 5 were given` once the field exists).

- [ ] **Step 3: Implement the domain field, the contract and the service**

In `unlit/modules/board/domain/published.py`, replace `DocumentDetail` with:

```python
@dataclass(frozen=True)
class DocumentDetail:
    """What the document commands answer: the document as stored once synced, its state (`ok`, `updated`, `missing` or
    `lost`), its text (the source's, the backup's when the source is gone, `None` when both are), the project that
    owns it, and its tags, ascending."""

    document: Document
    state: str
    content: str | None
    owner: Owner
    tags: tuple[str, ...] = ()
```

In `unlit/modules/board/contract/commands.py`, replace `AddDocument` and `ListDocuments` with:

```python
@dataclass(frozen=True)
class AddDocument:
    cwd: Path
    path: Path
    title: str | None
    tags: tuple[str, ...] = ()


@dataclass(frozen=True)
class ListDocuments:
    cwd: Path
    missing: bool
    tags: tuple[str, ...] = ()
```

In `unlit/modules/board/contract/results.py`, replace the two unions with:

```python
AddDocumentResult = Tracked | Outside | Escaped | Plain | Sourceless | Taken | Ambiguous | Malformed
ListDocumentsResult = Catalogued | Outside | Escaped | Malformed
```

(`Malformed` is defined above the unions since Task 1.)

Replace `unlit/modules/board/application/services/document_service.py` with:

```python
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

from unlit.kernel.identifiers import IdSource
from unlit.kernel.time import Clock
from unlit.modules.board.application.logic.document_content import content_hash, decoded
from unlit.modules.board.application.logic.document_path import document_path
from unlit.modules.board.application.logic.inside_root import require_inside
from unlit.modules.board.application.logic.required_project import required_project
from unlit.modules.board.application.logic.restore_step import restore_step
from unlit.modules.board.application.logic.sync_step import sync_step
from unlit.modules.board.application.ports.card_repo import CardRepo
from unlit.modules.board.application.ports.current_project import CurrentProject
from unlit.modules.board.application.ports.document_backups import DocumentBackups
from unlit.modules.board.application.ports.document_repo import DocumentRepo
from unlit.modules.board.application.ports.source_files import SourceFiles
from unlit.modules.board.application.ports.tag_repo import TagRepo
from unlit.modules.board.domain.errors import (
    CardNotFound,
    ContentLost,
    DocumentInOtherProject,
    DocumentNotFound,
    DuplicatePath,
    DuplicateStem,
    SourceNotFound,
)
from unlit.modules.board.domain.published import Document, DocumentDetail, Owner
from unlit.modules.board.domain.tag import Tag

_GONE = ("missing", "lost")


class DocumentService:
    def __init__(self, documents: DocumentRepo, sources: SourceFiles, backups: DocumentBackups, current: CurrentProject,
                 clock: Clock, ids: IdSource, cards: CardRepo, tags: TagRepo) -> None:
        self._documents = documents
        self._sources = sources
        self._backups = backups
        self._current = current
        self._clock = clock
        self._ids = ids
        self._cards = cards
        self._tags = tags

    def add(self, cwd: Path, path: Path, title: str | None, tags: Sequence[str] = ()) -> DocumentDetail:
        project = self._project(cwd)
        source_path, stem, data = self._placed(project, self._root(project), cwd, path, None)
        wanted = tuple(Tag(tag).value for tag in tags)
        now = self._clock.now().isoformat()
        document = Document(id=str(self._ids.new()), title=title or stem, source_path=source_path, stem=stem,
                            content_hash=content_hash(data), created_at=now, updated_at=now)
        self._backups.write(document.id, data)
        self._documents.add(project.id, document)
        if wanted:
            self._tags.add(document.id, wanted)
        return DocumentDetail(document=document, state="ok", content=decoded(data), owner=project, tags=self._tags.on(document.id))

    def list_documents(self, cwd: Path, missing: bool, tags: Sequence[str] = ()) -> tuple[DocumentDetail, ...]:
        project = self._project(cwd)
        wanted = {Tag(tag).value for tag in tags}
        synced = self.sync_all(project)
        kept = tuple(detail for detail in synced if detail.state in _GONE) if missing else synced
        return tuple(detail for detail in kept if wanted <= set(detail.tags))

    def sync_all(self, owner: Owner) -> tuple[DocumentDetail, ...]:
        root = self._root(owner)
        return tuple(self._sync(document, owner, root) for document in self._documents.in_project(owner.id))

    def update(self, cwd: Path, document_id: str, path: Path | None, title: str | None) -> DocumentDetail:
        project = self._project(cwd)
        document = self._require(project, document_id)
        root = self._root(project)
        if path is not None:
            source_path, stem, _ = self._placed(project, root, cwd, path, document.id)
            document = replace(document, source_path=source_path, stem=stem)
        if title is not None:
            document = replace(document, title=title)
        if path is not None or title is not None:
            document = replace(document, updated_at=self._clock.now().isoformat())
            self._documents.amend(document)
        return self._sync(document, project, root)

    def restore(self, cwd: Path, document_id: str, force: bool) -> DocumentDetail:
        project = self._project(cwd)
        document = self._require(project, document_id)
        backup = self._backups.read(document.id)
        if backup is None:
            raise ContentLost(document.id)
        root = self._root(project)
        source = Path(document.source_path)
        require_inside(document.source_path, self._sources.real(root, source), root)
        data = self._sources.read(root, source)
        if restore_step(document.source_path, None if data is None else content_hash(data), document.content_hash, force):
            self._sources.write(root, source, backup)
        return DocumentDetail(document=document, state="ok", content=decoded(backup), owner=project, tags=self._tags.on(document.id))

    def delete(self, cwd: Path, document_id: str) -> tuple[str, ...]:
        project = self._project(cwd)
        if self._documents.get(document_id) is None:
            raise CardNotFound(document_id)
        owner = self._cards.owner(document_id)
        if owner is not None and owner.id != project.id:
            raise DocumentInOtherProject(document_id, owner)
        self._documents.delete(document_id)
        self._backups.discard(document_id)
        return (document_id,)

    def _project(self, cwd: Path) -> Owner:
        return required_project(str(cwd), self._current.at(cwd))

    def _root(self, owner: Owner) -> Path:
        return self._sources.real(self._current.root(owner.id), Path())

    def _require(self, project: Owner, document_id: str) -> Document:
        document = self._documents.get(document_id)
        if document is None:
            raise DocumentNotFound(document_id)
        owner = self._cards.owner(document_id)
        if owner is not None and owner.id != project.id:
            raise DocumentInOtherProject(document_id, owner)
        return document

    def _placed(self, project: Owner, root: Path, cwd: Path, path: Path, own_id: str | None) -> tuple[str, str, bytes]:
        source_path, stem = document_path(path, self._sources.real(cwd, path), root)
        data = self._sources.read(root, Path(source_path))
        if data is None:
            raise SourceNotFound(str(path))
        taken = self._documents.at_path(project.id, source_path)
        if taken is not None and taken.id != own_id:
            raise DuplicatePath(source_path, taken.id)
        namesake = self._documents.named(project.id, stem)
        if namesake is not None and namesake.id != own_id:
            raise DuplicateStem(stem, namesake.source_path)
        return source_path, stem, data

    def _sync(self, document: Document, owner: Owner, root: Path) -> DocumentDetail:
        source = Path(document.source_path)
        require_inside(document.source_path, self._sources.real(root, source), root)
        data = self._sources.read(root, source)
        backup = self._backups.read(document.id)
        new_hash = None if data is None else content_hash(data)
        state, rewrite, store = sync_step(new_hash, backup is not None, document.content_hash)
        if rewrite:
            self._backups.write(document.id, data)
        if store:
            document = replace(document, content_hash=new_hash, updated_at=self._clock.now().isoformat())
            self._documents.revise(document.id, document.content_hash, document.updated_at)
        text = backup if data is None else data
        content = None if text is None else decoded(text)
        return DocumentDetail(document=document, state=state, content=content, owner=owner, tags=self._tags.on(document.id))
```

(`wanted` in `list_documents` is a set comprehension, evaluated before `sync_all`, so a refused tag syncs nothing. `show` answers tags through `CardService.show`'s use of `sync_all`, unchanged.)

In `unlit/modules/board/application/controller.py`, replace `add_document` and `list_documents` with:

```python
    def add_document(self, cmd: AddDocument) -> AddDocumentResult:
        try:
            detail = self._documents.add(cmd.cwd, cmd.path, cmd.title, cmd.tags)
        except NoCurrentProject as error:
            return Outside(error.start)
        except PathOutsideProject as error:
            return Escaped(error.path, error.root)
        except NotMarkdown as error:
            return Plain(error.path)
        except SourceNotFound as error:
            return Sourceless(error.path)
        except DuplicatePath as error:
            return Taken(error.source_path, error.document_id)
        except DuplicateStem as error:
            return Ambiguous(error.stem, error.source_path)
        except InvalidTag as error:
            return Malformed(error.tag)
        return Tracked(detail)

    def list_documents(self, cmd: ListDocuments) -> ListDocumentsResult:
        try:
            details = self._documents.list_documents(cmd.cwd, cmd.missing, cmd.tags)
        except NoCurrentProject as error:
            return Outside(error.start)
        except PathOutsideProject as error:
            return Escaped(error.path, error.root)
        except InvalidTag as error:
            return Malformed(error.tag)
        return Catalogued(details)
```

In `tests/modules/board/application/helpers.py`, change the `DocumentService` line to:

```python
    document_service = DocumentService(papers, files, kept, project, clock, source, repo, labels)
```

In `unlit/bootstrap/app.py`, replace the lines from `documents = DocumentService(...)` through the `board = BoardController(...)` statement with:

```python
    labels = DbTagRepo(store)
    documents = DocumentService(DbDocumentRepo(store), LocalSourceFiles(files), BoardDocumentBackups(files, settings.data_dir / "docs"),
                                current, SystemClock(), RandomIds(), cards, labels)
    board = BoardController(CardService(cards, current, SystemClock(), RandomIds(), issues, comments, documents), issues, notes,
                            documents, TagService(labels, cards, current))
```

(the `labels = DbTagRepo(store)` line Task 1 put just before `board` moves above `documents`; keep exactly one.)

- [ ] **Step 4: Run the module tests**

Run: `uv run pytest tests/modules/board -q`
Expected: PASS.

- [ ] **Step 5: Write the failing rendering tests**

In `tests/cli/commands/test_documents.py`:
- add `Malformed` to the contract import;
- after `GONE_SUMMARY = ...` add:

```python
TAGGED = DocumentDetail(DOC, "ok", "# Notes\n", HOME, ("design", "wip"))
TAGGED_SUMMARY = {**SUMMARY, "tags": ["design", "wip"]}
INVALID = "invalid tag 'bad tag': use lowercase letters, digits, '-', '_' and '/'"
MALFORMED = pytest.param(Malformed("bad tag"), "InvalidTagError", INVALID, id="an invalid tag by repr (brd tags.py:13)")
```

- append `MALFORMED,` as the last element of `LIST_REFUSALS`;
- change the parametrize of `test_add` and of `test_a_pretty_refused_add_is_one_error_line` from `ADD_REFUSALS` to `[*ADD_REFUSALS, MALFORMED]` (`ADD_REFUSALS` itself stays as it is: `UPDATE_REFUSALS` reuses it and `doc update` has no tags);
- append to the `test_pretty_list_is_brds_document_lines` parametrize list:

```python
    pytest.param(Catalogued((TAGGED, GONE)),
                 f"{DOC.id}  [ok]  notes  (docs/notes.md)  #design #wip\n{OTHER.id}  [missing]  Alpha  (docs/a.md)",
                 id="a tagged document's line ends with its tags (brd test_pretty.py:41)"),
```

- append to the `test_add_sends_the_resolved_working_directory_and_the_path_as_typed` parametrize list:

```python
    pytest.param(["x.md", "--tag", "a", "--tag", "b"], lambda cwd: AddDocument(cwd, Path("x.md"), None, ("a", "b")),
                 id="tags in the order given"),
    pytest.param(["x.md", "--tag", "#A", "--title", "T"], lambda cwd: AddDocument(cwd, Path("x.md"), "T", ("#A",)),
                 id="a tag sent as typed, not normalised"),
```

- replace `test_list_sends_the_resolved_working_directory_and_missing` with:

```python
@pytest.mark.parametrize("args, missing, tags", [
    pytest.param([], False, (), id="every document by default"),
    pytest.param(["--missing"], True, (), id="only the gone ones"),
    pytest.param(["--tag", "x"], False, ("x",), id="a tag (brd test_cli_docs.py:36)"),
    pytest.param(["--tag", "x", "--tag", "Y", "--missing"], True, ("x", "Y"), id="tags as typed, with missing"),
])
def test_list_sends_the_resolved_working_directory_missing_and_the_tags(client, tmp_path: Path, monkeypatch, args, missing, tags):
    monkeypatch.chdir(tmp_path)
    board = _board(list_documents=Mock(return_value=Catalogued(())))
    client(board=board)(["doc", "list", *args])
    assert board.list_documents.call_args.args == (ListDocuments(tmp_path.resolve(), missing, tags),)
```

- in `test_a_usage_error_does_not_ask_the_controller`, delete the two rows `add with a tag, out of scope` and `list with a tag, out of scope` (the option exists now), keeping `add without a path`;
- replace `test_add_help_explains_its_argument_and_options` and `test_list_help_explains_its_options` with:

```python
def test_add_help_explains_its_argument_and_options(client):
    shown = _plain(client()(["doc", "add", "--help"]).output)
    texts = ("Register a markdown file as a document; unlit keeps a backup of it.", "Path to a .md file inside the project.",
             "Title (default: filename stem).", "Tag (repeatable).", "Human-readable output.")
    flags = ("PATH", "--title", "--tag", "--pretty", "--human")
    assert ([flag in shown for flag in flags], [text in shown for text in texts]) == ([True] * 5, [True] * 5)


def test_list_help_explains_its_options(client):
    shown = _plain(client()(["doc", "list", "--help"]).output)
    texts = ("List documents, syncing each backup first.", "Only documents with this tag (repeatable: all must match).",
             "Only documents whose source file is gone.", "--tag", "--missing", "--human")
    assert [text in shown for text in texts] == [True] * 6
```

- append:

```python
@pytest.mark.parametrize("args, answers", [
    pytest.param(["doc", "add", "x.md"], {"add_document": lambda cmd: Tracked(TAGGED)}, id="add (brd test_cli_docs.py:21)"),
    pytest.param(["doc", "update", "D"], {"update_document": lambda cmd: Amended(TAGGED)}, id="update"),
    pytest.param(["doc", "restore", "D"], {"restore_document": lambda cmd: Restored(TAGGED)}, id="restore"),
])
def test_a_documents_summary_answers_its_tags_in_place(client, args, answers):
    document = json.loads(client(board=_board(**answers))(args).output)
    assert (list(document["data"]), document["data"]) == (KEYS, TAGGED_SUMMARY)


def test_listed_documents_answer_their_tags(client):
    shown = client(board=_board(list_documents=lambda cmd: Catalogued((TAGGED, GONE))))(["doc", "list"]).output
    assert json.loads(shown) == {"ok": True, "data": [TAGGED_SUMMARY, GONE_SUMMARY]}


@pytest.mark.parametrize("flag", FLAGS)
def test_pretty_add_shows_the_tags_in_the_summary_text(client, flag):
    shown = client(board=_board(add_document=lambda cmd: Tracked(TAGGED)))(["doc", "add", "x.md", flag]).output
    assert shown == str(TAGGED_SUMMARY) + "\n"
```

In `tests/cli/commands/test_board.py`, after `ABROAD = ...` (line 914) add:

```python
TAGGED_PAPER = replace(PAPER, tags=("design", "wip"))
```

Append to the `test_pretty_show_of_a_document_is_brds_document_text` parametrize list:

```python
    pytest.param(Displayed(TAGGED_PAPER), f"{DOC_HEAD}\ntags: #design #wip\n\n# Notes\n\nSee [[x]].\n",
                 id="a tags line right after the path (brd test_pretty.py:34)"),
    pytest.param(Displayed(replace(TAGGED_PAPER, state="lost", content=None)),
                 f"notes  [lost]  ({DOC.id})\npath: docs/notes.md\ntags: #design #wip", id="tags and no content, three lines"),
```

and append:

```python
def test_a_shown_document_answers_its_tags_in_place(client):
    data = json.loads(client(board=_board(show=lambda cmd: Displayed(TAGGED_PAPER)))(["show", DOC.id]).output)["data"]
    assert (list(data), data["tags"]) == (DOC_KEYS, ["design", "wip"])
```

- [ ] **Step 6: Run them to make sure they fail**

Run: `uv run pytest tests/cli -q`
Expected: FAIL — e.g. `"tags": []` where `["design", "wip"]` is expected, `No such option: --tag`, no `#design` suffix, no `tags:` line.

- [ ] **Step 7: Implement the CLI**

In `unlit/cli/commands/board.py`, replace `document_summary` and `_document_text` with:

```python
def document_summary(detail: DocumentDetail) -> dict[str, object]:
    """A document as `doc add`, `doc list` and `show` answer it, keys in `brd`'s order, its tags ascending."""
    document = detail.document
    return {"id": document.id, "kind": "document", "title": document.title, "source_path": document.source_path,
            "source_state": detail.state, "tags": list(detail.tags), "created_at": document.created_at,
            "updated_at": document.updated_at}
```

```python
def _document_text(detail: DocumentDetail) -> str:
    parts = [f"{detail.document.title}  [{detail.state}]  ({detail.document.id})", f"path: {detail.document.source_path}"]
    if detail.tags:
        parts.append("tags: " + " ".join(f"#{tag}" for tag in detail.tags))
    if detail.content:
        parts += ["", detail.content]
    return "\n".join(parts)
```

In `unlit/cli/commands/documents.py`:
- change the `board` import to `from unlit.cli.commands.board import abroad, document_summary, escaped, malformed, outside`;
- add `Malformed` to the contract import;
- after `_Title = ...` add `_Tag = typer.Option([], "--tag", help="Tag (repeatable).")`; after `_Missing = ...` add `_WantedTag = typer.Option([], "--tag", help="Only documents with this tag (repeatable: all must match).")`;
- replace `add` and `list_documents` with:

```python
@app.command(name="add")
def add(ctx: typer.Context, path: Path = _Path, title: str | None = _Title, tags: list[str] = _Tag, pretty: bool = _Pretty) -> None:
    """Register a markdown file as a document; unlit keeps a backup of it."""
    match board_controller(ctx).add_document(AddDocument(Path.cwd().resolve(), path, title, tuple(tags))):
        case Tracked(detail):
            render(document_summary(detail), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Escaped(shown, root):
            escaped(shown, root, pretty=pretty)
        case Plain() | Sourceless() | Taken() | Ambiguous() as refused:
            _misplaced(refused, pretty=pretty)
        case Malformed(tag):
            malformed(tag, pretty=pretty)


@app.command(name="list")
def list_documents(ctx: typer.Context, tags: list[str] = _WantedTag, missing: bool = _Missing, pretty: bool = _Pretty) -> None:
    """List documents, syncing each backup first."""
    match board_controller(ctx).list_documents(ListDocuments(Path.cwd().resolve(), missing, tuple(tags))):
        case Catalogued(details):
            render(_lines(details) if pretty else [document_summary(detail) for detail in details], pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Escaped(shown, root):
            escaped(shown, root, pretty=pretty)
        case Malformed(tag):
            malformed(tag, pretty=pretty)
```

- replace `_lines` with:

```python
def _lines(details: Sequence[DocumentDetail]) -> str:
    return "\n".join(_line(detail) for detail in details)


def _line(detail: DocumentDetail) -> str:
    line = f"{detail.document.id}  [{detail.state}]  {detail.document.title}  ({detail.document.source_path})"
    return (line + "  " + " ".join(f"#{tag}" for tag in detail.tags)) if detail.tags else line
```

Run `uv run ruff check --fix unlit/cli tests/cli`.

- [ ] **Step 8: Run the rendering tests**

Run: `uv run pytest tests/cli -q`
Expected: PASS.

- [ ] **Step 9: Write the acceptance tests**

In `tests/acceptance/test_documents.py`:
- add `import hashlib` to the imports and, after `DETAIL_KEYS = ...`:

```python
INVALID = {"type": "InvalidTagError", "message": "invalid tag 'bad tag': use lowercase letters, digits, '-', '_' and '/'"}
```

- add two rows to the parametrize of `test_a_doc_command_outside_every_project_is_refused`:

```python
    pytest.param(["doc", "add", "x.md", "--tag", "bad tag"], id="add with a bad tag, the project first"),
    pytest.param(["doc", "list", "--tag", "bad tag"], id="list with a bad tag, the project first"),
```

- replace `test_doc_add_without_a_path_or_with_a_tag_is_a_usage_error` (line 220-221) with:

```python
def test_doc_add_without_a_path_is_a_usage_error(client, home):
    assert client(["doc", "add"]).exit_code == 2
```

- append:

```python
def test_doc_add_with_tags_stores_them_normalised_sorted_and_once(client, root, home):
    _write(root / "docs" / "a.md", "x")
    added = _data(client(["doc", "add", "docs/a.md", "--title", "Alpha", "--tag", "design", "--tag", "#WIP", "--tag", "Design"]))
    assert (added["title"], added["tags"], _data(client(["tag", "list", added["id"]]))["tags"]) == (
        "Alpha", ["design", "wip"], ["design", "wip"])


def test_doc_add_with_an_invalid_tag_stores_nothing(client, settings, root, home):
    _write(root / "docs" / "a.md", "x")
    refused = _error(client(["doc", "add", "docs/a.md", "--tag", "ok", "--tag", "bad tag"]))
    assert (refused, _data(client(["doc", "list"])), _backups(settings), _sql(settings, "SELECT entity_id, tag FROM tags")) == (
        INVALID, [], [], [])


def test_doc_list_with_tags_keeps_the_documents_holding_every_one(client, root, home):
    _write(root / "docs" / "a.md", "x")
    _write(root / "docs" / "b.md", "y")
    a = _data(client(["doc", "add", "docs/a.md", "--tag", "x", "--tag", "y"]))["id"]
    b = _data(client(["doc", "add", "docs/b.md", "--tag", "x"]))["id"]
    only = [item["id"] for item in _data(client(["doc", "list", "--tag", "x", "--tag", "y"]))]
    both = [item["id"] for item in _data(client(["doc", "list", "--tag", "X"]))]
    assert (only, both, _error(client(["doc", "list", "--tag", "bad tag"]))) == ([a], [a, b], INVALID)


def test_doc_list_with_an_invalid_tag_syncs_nothing(client, settings, root, home):
    source = _write(root / "docs" / "a.md", "x")
    doc = _data(client(["doc", "add", "docs/a.md"]))["id"]
    source.write_text("y", encoding="utf-8")
    refused = _error(client(["doc", "list", "--tag", "bad tag"]))
    stored = _sql(settings, "SELECT content_hash FROM documents WHERE id = ?", doc)
    assert (refused, _backup(settings, doc).read_bytes(), stored) == (INVALID, b"x", [(hashlib.sha256(b"x").hexdigest(),)])


def test_show_answers_a_documents_tags_and_delete_removes_them(client, root, home):
    _write(root / "docs" / "a.md", "hello")
    doc = _data(client(["doc", "add", "docs/a.md", "--tag", "x"]))["id"]
    shown = _data(client(["show", doc]))
    assert (shown["content"], shown["tags"], shown["source_state"]) == ("hello", ["x"], "ok")
    assert (_data(client(["delete", doc])), _data(client(["tag", "list"]))) == ({"deleted": [doc]}, [])


def test_doc_update_and_restore_answer_the_stored_tags(client, root, home):
    source = _write(root / "docs" / "a.md", "x")
    doc = _data(client(["doc", "add", "docs/a.md", "--tag", "x"]))["id"]
    updated = _data(client(["doc", "update", doc]))
    source.unlink()
    restored = _data(client(["doc", "restore", doc]))
    assert (updated["tags"], restored["tags"]) == (["x"], ["x"])


def test_another_projects_document_shows_its_tags_and_never_lists_here(client, tmp_path: Path, monkeypatch, home, away):
    monkeypatch.chdir(tmp_path / "away")
    _data(client(["tag", "add", away["doc"], "t"]))
    monkeypatch.chdir(tmp_path / "home")
    assert (_data(client(["show", away["doc"]]))["tags"], _data(client(["doc", "list", "--tag", "t"])), _data(client(["tag", "list"]))) == (
        ["t"], [], [])


def test_pretty_text_shows_a_documents_tags(client, root, home):
    _write(root / "docs" / "notes.md", "# Notes\n")
    doc = _data(client(["doc", "add", "docs/notes.md", "--tag", "design"]))["id"]
    lines = _shown(client(["show", doc, "--human"])).split("\n")
    listed = _shown(client(["doc", "list", "--human"]))
    assert (lines[:3], listed) == (
        [f"notes  [ok]  ({doc})", "path: docs/notes.md", "tags: #design"], f"{doc}  [ok]  notes  (docs/notes.md)  #design\n")
```

- [ ] **Step 10: Run the acceptance tests**

Run: `uv run pytest tests/acceptance -q`
Expected: PASS.

- [ ] **Step 11: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `OK: no violations` (`scenario-coverage` sees the new `Malformed` rows in `test_add_document.py` and `test_list_documents.py`).

- [ ] **Step 12: Commit**

```bash
git add unlit tests
git commit -m "feat: unlit doc add and doc list --tag, every document summary, show and its text answering the document's tags"
```

---

## Self-review (planner)

- **Spec coverage.** Normalisation and its oddities → Task 1 `Tag` + `test_tag.py`. Check order of `tag add/remove` → `TagService._taggable` + the add/remove tables. `tag add/remove` one atomic write, repeats ignored → `DbTagRepo._write` (`INSERT OR IGNORE`, one transaction) + adapter tests. `tag list [ID]` (no capability, project-scoped counts) → `TagService.on/counts`, list table, adapter `counts`. `NotTaggable`, `InvalidTag`, `TagCount`, `TagRepo`, `DbTagRepo`, `FakeTagRepo`, `TagService`, commands, results, unions, controller methods and constructor, `wired(tags=...)` → Task 1. The shared CLI refusals, `comments.py` unchanged output, the `tag` group with its helps and order, its wiring in `app.py` and `tests/cli/conftest.py`, rendering and acceptance → Task 2. `DocumentDetail.tags`, `DocumentService` given the repo, `doc add --tag` (order, nothing written on a bad tag), `doc list --tag` (normalised before sync, after `--missing`, all must match), tags in `doc add/list/update/restore` and `show` (global), `document_summary`, the `#tag` list suffix and the `tags:` line, the removed usage-error rows → Task 3. `delete` removing tags → schema cascade, pinned by the adapter test (Task 1) and acceptance (Tasks 2, 3).
- **Refinements of the spec, within its leeway.** Three tasks instead of two (Task 1 module, Task 2 CLI group, Task 3 documents), each passing the gates alone. The "exists and owned" check is a new pure rule `owned_node` shared by `CommentService` and `TagService`, so `no-duplicates` is not tripped by a copied `_owned`. The exact `InvalidTagError` message is pinned where it is built, in the rendering test (`Malformed("bad tag")`), since `InvalidTag` carries only the raw value; the domain test pins that raw value.
- **Placeholders.** None: every code step shows the code.
- **Type consistency.** `Tag(raw).value`; `InvalidTag.tag`; `NotTaggable.kind`; `TagRepo.on/add/remove/counts`; `TagService.add/remove/on/counts`; `AddTags/RemoveTags(cwd, entity_id, tags)`, `ListTags(cwd, entity_id)`; `Tagged/Untagged/Labels(entity_id, tags)`, `Tally(counts)`, `Untaggable(kind)`, `Malformed(tag)`; `nowhere/alien/malformed` in `board.py`; `Wired.tags.stored`; `a_doc_detail(..., tags=())` — used with these names in every task.
<!-- task-pipeline: validated -->
