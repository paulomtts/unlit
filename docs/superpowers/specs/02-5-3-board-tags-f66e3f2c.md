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
