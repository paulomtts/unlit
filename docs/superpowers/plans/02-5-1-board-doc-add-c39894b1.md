# 02.5.1 board: `doc add` and `doc list` — spec

Card `c39894b1`, story 5 (Documents, tags and references) of phase 02, first subtask. Built on 02.4.3 (comments, present
at `f5de29b`). Parent design: `docs/superpowers/specs/2026-11-28-phase-02-board-design.md` (cited as *design*, by line).
Previous specs: `docs/superpowers/specs/02-4-1-board-issue-open-4ef0d7da.md` (*02.4.1*),
`docs/superpowers/specs/02-4-3-board-comments-f7762cc1.md` (*02.4.3*), by line. Source ported: `/home/mtts/Code/brd` at
`b2635ed`, read-only (cited as `brd:<file>:<line>`).

## Intent

A `doc` group on the `board` module, and documents in `show` and `delete`, with both renderings:

- **`unlit doc add PATH [--title TITLE]`** registers a Markdown file inside the current project's root as a document,
  and writes a backup of its bytes under the data folder.
- **`unlit doc list [--missing]`** syncs every document of the current project (refreshing its backup when the source's
  hash differs) and lists them with their state: `ok`, `updated`, `missing`, `lost`; `--missing` keeps the last two.
- **`unlit show ID`** answers a document's detail (its synced content included). Every `show`, of a card, an issue or a
  document, first syncs all documents of the project that owns the shown entity, as `brd` does.
- **`unlit delete ID`** deletes a document of the current project and its backup; the source file is kept.

Out of scope: tags (`--tag` on `doc add`/`doc list`, `tag ...`), `doc update`, `doc restore`, `ref ...`, links and their
reindexing, `[[link]]` rendering. See "Out of scope".

## Inherited constraints

| Constraint | Source |
|---|---|
| Rewrite into the rings, not a copy; `brd`'s tests ported as scenarios | design l. 32-35 |
| Board behaviour is not changed; oddities are ported as they are and listed | design l. 48 |
| Same JSON envelope, field names, `error.type`, exit codes, `--pretty` text; ids and timestamps compared by shape | design l. 17-22 |
| One JSON line on stdout, errors included; `error.type` is `brd`'s class name; exit 0 or 1; `--pretty`/`--human` give `brd`'s text | design l. 153-157 |
| Help text says `unlit` where `brd`'s says `brd` | design l. 157 |
| Board commands top level; `doc` a group | design l. 108-110 |
| Document backups in `docs/` beside `unlit.db` under the data folder; `brd`'s data never read or written | design l. 111-112 |
| Documents: a Markdown file inside the project root; stem unique per project without regard to case; backup refreshed whenever the source's hash differs on read; states `ok`, `updated`, `missing`, `lost`; only `doc restore` writes into the repository | design l. 144-147 |
| A command acts on the current project; a foreign id is refused with the owner's name; `show` is global | design l. 138-141 |
| Ids are full uuid4 strings matched exactly; no prefix matching | design l. 132 |
| The clock and new ids through the kernel ports; the working directory read in `cli/` and passed in | design l. 120-121 |
| No SQL or file access outside `adapters/` and `platform/` | design l. 60-61 |
| The profile's `ambient` list bans `.resolve()`, `.absolute()`, `Path.cwd` etc. in services, controller, adapters and logic; `platform/` and `cli/` may use them | `architecture/unlit/unlit.yaml:215-217`, `:74,93,113` |
| Schema unchanged: `documents(id → entities ON DELETE CASCADE, project_id, title, source_path, stem COLLATE NOCASE, content_hash, created_at, updated_at, UNIQUE(project_id, source_path), UNIQUE(project_id, stem COLLATE NOCASE))` | `unlit/platform/sql/tables/documents.py` |
| No loosening, no baseline, no edit of `tests/architecture/test_rules.py` or the profile | design l. 57-59; `AGENTS.md` |
| The three gates pass with this subtask alone; it is a vertical slice | design l. 67-71; card |
| No `#` comments in `unlit/` or `tests/`; docstrings state a contract only; no new runtime dependency | design l. 65-66, 72-73; card |
| Use case: one Given/When/Then table over the controller with fakes, a row per `Result` variant; adapter on a real SQLite file; commands: rendering and acceptance | design l. 159-167 |
| The foreign-entity message is `foreign_message(what, id, owner)` in `unlit/cli/commands/board.py:259` | 02.4.3; `f5de29b` |
| Do not push, do not run `uv tool install`, do not touch `~/.local` | card |

## Behaviour ported from `brd`

Sources: `brd:src/brd/documents.py:1-269`, `brd:src/brd/cli/docs.py:1-57`, `brd:src/brd/views.py:57-98`,
`brd:src/brd/pretty.py:60-112`, `brd:src/brd/cli/cards.py:113-145`, `brd:src/brd/entities.py:41-56,89-92`,
`brd:src/brd/db.py:716-721`, `brd:src/brd/errors.py:49-80`.

### The document, as JSON

The **document summary** is the object with exactly these keys, in this order (`brd:views.py:57-67`):

```json
{"id": "<uuid4>", "kind": "document", "title": "<title>", "source_path": "<posix path relative to the root>",
 "source_state": "ok|updated|missing|lost", "tags": [], "created_at": "<iso>", "updated_at": "<iso>"}
```

`tags` is always `[]` in this subtask (tags are a sibling subtask; no command can tag a document yet). The **document
detail** that `show` answers is the summary, then `content` (the synced text, or `null` when `lost`), `refs` `[]`,
`referenced_by` `[]` (references are a sibling subtask, as card and issue details hard-code them today), then `project`
`{"id", "name"}` of the owner (`brd:views.py:70-77,98`). A document detail has no `comments` key.

Stored fields: `id` a new uuid4 from the id source; `title`; `source_path`; `stem`; `content_hash` the lowercase hex
SHA-256 of the source's bytes; `created_at` and `updated_at` the clock's now `.isoformat()` (UTC, `+00:00`). `content`
is the bytes decoded as UTF-8 with invalid sequences replaced by U+FFFD (`brd:documents.py:48-49`); the hash is always of
the raw bytes.

The **backup** of document `D` is the file `<data_dir>/docs/<D>.md` holding the source's bytes exactly
(`brd:documents.py:52-66`; `unlit/bootstrap/app.py:50` already names the folder). It is written atomically: the folder
is created if missing, the bytes go to a new temporary file in that folder with suffix `.tmp`, which then replaces the
target; on any failure the temporary file is removed and the error propagates. No `.tmp` file remains after a success.

### Path rules (`brd:documents.py:103-113`)

`PATH` is taken as typed (a `Path` as Typer gives it; messages show `str(PATH)`). The **candidate** is `PATH` when
absolute, else `cwd / PATH`, then made real: absolute, `..` collapsed, symlinks followed (a missing tail kept). The
**root** is the current project's stored `root_path`, made real the same way. Checked in exactly this order:

1. Candidate not inside root (`is_relative_to`): `PathOutsideProjectError`, exactly `{PATH} is outside the project
   root {root}`. Covers an absolute path elsewhere, `docs/../../x.md`, and a symlink inside the root whose target is
   outside it.
2. Candidate's suffix, lowercased, is not `.md`: `NotMarkdownError`, exactly `{PATH} is not a .md file` (`a.MD` is
   accepted; a file with no suffix is refused).
3. Candidate is not a regular file (absent, or a folder named `x.md`): `DocumentSourceNotFoundError`, exactly
   `{PATH} does not exist`.

Then `source_path` is the candidate relative to the root in POSIX form and `stem` is the candidate's stem. A symlink
inside the root to a file inside the root registers the **target's** path and stem.

### `unlit doc add`

Signature (`brd:cli/docs.py:13-20`): docstring `Register a markdown file as a document; unlit keeps a backup of it.`;
argument `PATH` (a `Path`), help `Path to a .md file inside the project.`; `--title`, default `None`, help
`Title (default: filename stem).`; `--pretty/--human`, help `Human-readable output.`. Missing `PATH`: Typer usage
error, exit 2, no envelope. No `--tag` (out of scope: an unknown option, exit 2).

Checks, in exactly this order, all before any write:

1. **The current project** of `Path.cwd().resolve()`. None: `ProjectNotFoundError`,
   ``no registered project at or above {start}; run `unlit init` there``, exit 1.
2. **The path rules** 1-3 above.
3. **Unique per project** (`brd:documents.py:116-139`), among the current project's documents only: a document with the
   same `source_path`: `DuplicatePathError`, exactly `{source_path} is already registered as document {its id}`; else a
   document whose stem equals this stem under SQLite `NOCASE` (ASCII letters only fold case: `Notes` = `notes`, `Ä` ≠
   `ä`): `DuplicateStemError`, exactly `a document named '{stem}' is already registered ({its source_path}); rename one
   of the files so [[{stem}]] stays unambiguous` (`{stem!r}`: Python `repr`, so a stem holding `'` is double-quoted).
   Another project's document with the same path or stem does not count (`brd:test_project_scope.py:672-679`).

Then: read the source's bytes; `title` is `--title` when non-empty, else the stem (`title or stem`, so `--title ""`
gives the stem); `created_at = updated_at = now`; **write the backup first**, then one transaction inserting the
`entities` row (kind `document`, the current project) and the `documents` row. If that insert fails (a concurrent
writer beat the pre-check: `UNIQUE` fires), the `sqlite3.IntegrityError` propagates uncaught, no entity row is left
(`brd:test_project_scope.py:84-96`), and the backup already written stays (as in `brd`). Answer: the document summary
with `source_state` `"ok"`, exit 0.

### Sync (`brd:documents.py:172-207`)

Syncing document `D` of a project with root `R` (made real):

1. The source is `R / D.source_path`; when that path made real is not inside `R`: `PathOutsideProjectError`, exactly
   `{D.source_path} is outside the project root {R}`; the backup and the row are untouched
   (`brd:test_documents.py:236-248`).
2. Source not a regular file: backup present → state `missing`, content the backup's text; no backup → `lost`, content
   `None`. Nothing is written.
3. Source's hash equals the stored hash and a backup is present → `ok`, content the source's text. Nothing is written.
4. Otherwise rewrite the backup from the source (atomically). If the hash differs, store the new `content_hash` and
   `updated_at = now` in one update. State `updated` (also when only the backup was missing,
   `brd:test_documents.py:104-108`: then `updated_at` is unchanged).

A backup only ever changes by copying from the source. **Sync all** of a project syncs each of its documents in the
listing order below, stopping at the first refusal (documents synced before it keep what they wrote).

### `unlit doc list`

Signature (`brd:cli/docs.py:36-42`): docstring `List documents, syncing each backup first.`; `--missing`, flag, help
`Only documents whose source file is gone.`; `--pretty/--human`. No `--tag` (out of scope).

Checks: 1 (the current project). Then sync all of the current project's documents against its root (a refusal:
`PathOutsideProjectError` as above, exit 1). Answer: the array of document summaries of the current project, ordered by
`created_at`, then `source_path` (`brd:documents.py:94-100`), each with its sync state and its fields as stored after
the sync (a changed source shows the new `updated_at`); with `--missing` only those whose state is `missing` or `lost`.
`[]` when none. Another project's documents are neither listed nor synced (`brd:test_project_scope.py:660-669`).

### `unlit show` of any entity

`show` keeps its signature and its order of checks (`brd:views.py:80-98`): the current project (`ProjectNotFoundError`);
then the id: no card, issue or document has exactly it → `CardNotFoundError`, `no card, issue, or document with id
{ID}` (unchanged). Then, **for every kind**, sync all documents of the **owning** project (not the current one) against
the owner's root; a refusal answers `PathOutsideProjectError` and the show fails (also for a card or an issue). Then:

- a card or an issue: its detail, unchanged;
- a document (own or another project's: `show` is global): the document detail with the sync's state and content,
  fields as stored after the sync, `project` the owner (`brd:test_cli.py:1224-1235`,
  `brd:test_project_scope.py:699-711`).

Syncing a project never touches another project's documents or backups, even when the other's `source_path` exists
under this root.

### `unlit delete` of a document

`delete` keeps its signature (`--cascade` is ignored for a document) and its checks (`brd:cli/cards.py:113-127`): the
current project; an id that is no entity → `CardNotFoundError`, `no card, issue, or document with id {ID}` (unchanged);
a document of another project → `DocumentNotFoundError`, exactly `no document with id {ID} in this project; it belongs
to project {owner.name} ({owner.id})`, nothing deleted, its backup untouched (`brd:test_project_scope.py:684-697`). No
sync. Then, in one transaction, delete the rows pointing at it (`blocked_by` with `blocks_on_id` = it, `refs` with
`dst_id` = it) and its `entities` row (the cascade takes the `documents` row, tags, comments, outgoing refs); then remove
its backup (an absent backup is not an error). The source file is **kept**. Answer `{"deleted": [ID]}`, exit 0.

### `--pretty` / `--human` text

- **`doc add`, `delete`**: `str(<data dict>)` on one line (`unlit/cli/terminal.py` `render`).
- **`doc list`** (`brd:pretty.py:102-112`): one line per document, `{id}  [{state}]  {title}  ({source_path})` (two
  spaces between parts); no line ever gets a `  #tag` suffix here (tags out of scope). No documents: one empty line.
- **`show` of a document** (`brd:pretty.py:77-99`): `{title}  [{state}]  ({id})`, then `path: {source_path}`; when
  `content` is non-empty (not `None`, not `""`), `""` then the content **raw** (no `[[link]]` rendering, story 5;
  content's own lines and trailing newline as they are). No `tags:` line (no tags), no ref lines, no comments section.
- **Refusals**: `Error ({type}): {message}`, exit 1, with the types and messages above.

### The `doc` group

`unlit doc` has help `Register and track markdown documents.`, `no_args_is_help=True`, and lists `add`, `list` in that
order (`brd:cli/docs.py:9-10`).

## Required outcome

Run `uv run xarch where <path>` before creating each file. Names are the spec's; the planner may refine them within
`docs/project/architecture.md` §8.8 (a `Result` variant is one word; unions `<Verb><Noun>Result`; no reuse of an existing
variant name: `Added`, `Shown`, `Listed`, `Viewed`, `Deleted`, `Outside`, `Missing`, `Foreign`, … are taken).

### 1. Domain — `unlit/modules/board/domain/`

- `published.py`: frozen `Document(id, title, source_path, stem, content_hash, created_at, updated_at)`, all `str`; frozen
  `DocumentDetail(document: Document, state: str, content: str | None, owner: Owner)`, the answer of `doc add`,
  `doc list` and `show` of a document. Docstrings state what the fields open.
- `errors.py`, written as the existing ones: `PathOutsideProject(path: str, root: str)`, `NotMarkdown(path: str)`,
  `SourceNotFound(path: str)`, `DuplicatePath(source_path: str, document_id: str)`, `DuplicateStem(stem: str,
  source_path: str)`, `DocumentInOtherProject(document_id: str, owner: Owner)`. `brd`'s type names appear only in `cli/`.

### 2. Logic — `unlit/modules/board/application/logic/` (pure, unit-tested)

- The path rule: given `typed: Path`, the real candidate and the real root, raise `PathOutsideProject(str(typed),
  str(root))` or `NotMarkdown(str(typed))` in that order, else answer `(source_path, stem)`.
- The containment rule for sync: given `source_path`, the real source and the real root, `PathOutsideProject(
  source_path, str(root))` when outside.
- Content: the SHA-256 hex of bytes, and the replacing UTF-8 decode.
- The sync decision (pure): from the source's bytes or `None`, whether a backup is present, and the stored hash, the
  state and whether to rewrite the backup and/or store a new hash. Exact shape left to the planner.
- The ASCII-only case fold that `NOCASE` applies, if the fake needs it, lives in the fake, not in `logic/`.

### 3. Ports, adapters, fakes

- `application/ports/document_repo.py`, `DocumentRepo(Protocol)`, each docstring a contract:
  - `add(project_id: str, document: Document) -> None`: the entity row and the document row in one transaction; a
    `UNIQUE` violation raises `sqlite3.IntegrityError`-like and stores nothing.
  - `get(document_id: str) -> Document | None`; `in_project(project_id: str) -> tuple[Document, ...]` ordered by
    `created_at`, `source_path`.
  - `at_path(project_id: str, source_path: str) -> Document | None`; `named(project_id: str, stem: str) -> Document | None`
    (equal under `NOCASE`). Both read only that project's documents.
  - `revise(document_id: str, content_hash: str, updated_at: str) -> None`.
  - `delete(document_id: str) -> None`: incoming `blocked_by` and `refs` rows, then the entity, in one transaction; nothing
    when it is no document.
- `application/ports/source_files.py`, `SourceFiles(Protocol)` (do not name a method `resolve`). Both methods take a
  `base` folder and a `path` joined to it as `base / path` (an absolute `path` wins). Keep the two arguments: a
  one-argument method whose adapter only forwards to `LocalFiles` is a `pass-through` finding that fails
  `xarch check --strict`.
  - `real(base: Path, path: Path) -> Path`: the join made absolute, `..` collapsed, symlinks followed, a missing tail
    kept. Reads only. The service asks `real(cwd, PATH)` for the candidate, `real(root, Path())` for the root and
    `real(real_root, Path(source_path))` for a sync's containment check.
  - `read(base: Path, path: Path) -> bytes | None`: the bytes of the regular file at the join (symlinks followed);
    `None` when absent or not a regular file. `doc add` and sync read `(real_root, Path(source_path))`; a `None` in
    `add` after the path rules passed raises `SourceNotFound(str(PATH))`.
- `application/ports/document_backups.py`, `DocumentBackups(Protocol)`: `read(document_id) -> bytes | None`,
  `write(document_id, data: bytes) -> None` (atomic as above), `discard(document_id) -> None` (absent is not an error).
- `application/ports/current_project.py`, `CurrentProject` gains `root(project_id: str) -> Path`: the stored root of that
  registered project, as stored (not made real); an id of no registered project raises `LookupError`. The adapter
  `projects_current_project.py` answers it from `list_projects(ListProjects())`'s `Listed` (import it under an alias:
  board has its own `Listed`). Do not declare a board class with fields `id, name, root_path` (`no-twins` against
  `projects`' `Project`).
- `unlit/platform/files.py` `LocalFiles` gains: `read_bytes(path) -> bytes | None` (regular file only),
  `write_atomic(path, data)` (folder created; `tempfile.mkstemp(dir=..., suffix=".tmp")` then `os.replace`, temp removed
  on failure), `real_path(path) -> Path` (`path.resolve()`). `platform/` may resolve. `platform/` has no test folder
  (a `tests/platform/` file is a `closed-tree` violation): these methods are proved through the board adapters' tests.
- Adapters: `adapters/db_document_repo.py` (`DbDocumentRepo(client: SqliteClient)`, modelled on `db_issue_repo.py`,
  `BEGIN IMMEDIATE` for writes); `adapters/local_source_files.py` (`LocalSourceFiles`, passing `base / path` to
  `LocalFiles`) and `adapters/local_document_backups.py` (`LocalDocumentBackups`) over `LocalFiles` (the backups adapter
  takes `settings.data_dir / "docs"`). If the delete SQL repeats `db_issue_repo.delete`
  past `no-duplicates`' threshold, follow its `fix:`.
- Fakes in `tests/fakes/`: `FakeDocumentRepo`, `FakeSourceFiles` (a mapping of real paths to bytes plus a mapping of
  symlinks; `real` joins, follows the symlinks and collapses `..` without touching a disk), `FakeDocumentBackups` (a dict); `FakeCurrentProject` gains
  `roots: Mapping[str, Path] = {}`. The fake repo's `named` folds ASCII case only, as `NOCASE`. Documents must also be
  visible to `FakeCardRepo`'s `graph`/`owner` (seed both, or share the store, as `FakeIssueRepo` shares the card repo).

### 4. Services — `unlit/modules/board/application/services/`

- `document_service.py`, `DocumentService(documents: DocumentRepo, sources: SourceFiles, backups: DocumentBackups,
  current: CurrentProject, cards: CardRepo, clock: Clock, ids: IdSource)`:
  - `add(cwd: Path, path: Path, title: str | None) -> DocumentDetail`: the checks of `doc add` in order, then backup,
    then `documents.add`; answers state `ok`, the decoded content, the current project as owner.
  - `list_documents(cwd: Path, missing: bool) -> tuple[DocumentDetail, ...]`.
  - `sync_all(owner: Owner) -> Mapping[str, DocumentDetail]` (or equivalent): the owner's documents synced against
    `current.root(owner.id)`, used by `doc list` and by every `show`.
  - `delete(cwd: Path, document_id: str) -> tuple[str, ...]`: ownership by `cards.owner`, else
    `DocumentInOtherProject`; then `documents.delete`, then `backups.discard`; answers `(document_id,)`.
- `card_service.py`: `show` syncs the owner's documents (via `DocumentService`) for every kind before answering, and
  answers a `DocumentDetail` for a document; `delete` routes a document to `DocumentService.delete` (today a document id
  falls through `IssueService.delete` to `CardNotFound`, `issue_service.py:68-74`). The unknown-id answer stays
  `CardNotFound`. How the dispatch is wired (constructor parameter, kind from `cards.graph()` or `owner`) is the
  planner's, within the import rules; `documents.get` is the natural kind test and gives that port method its caller.

### 5. Contract — `unlit/modules/board/contract/`

- `commands.py`: `AddDocument(cwd: Path, path: Path, title: str | None)`, `ListDocuments(cwd: Path, missing: bool)`.
- `results.py` (names indicative): `Tracked(detail: DocumentDetail)`, `Catalogued(details: tuple[DocumentDetail, ...])`,
  `Displayed(detail: DocumentDetail)` (show of a document), `Escaped(path: str, root: str)`, `Plain(path: str)` (not
  Markdown), `Sourceless(path: str)`, `Taken(source_path: str, document_id: str)`, `Ambiguous(stem: str,
  source_path: str)`, `Abroad(document_id: str, owner: Owner)`. Unions:
  - `AddDocumentResult = Tracked | Outside | Escaped | Plain | Sourceless | Taken | Ambiguous`;
  - `ListDocumentsResult = Catalogued | Outside | Escaped`;
  - `ShowCardResult = Shown | Viewed | Displayed | Outside | Missing | Escaped`;
  - `DeleteCardResult = Deleted | Outside | Missing | Foreign | Parental | Elsewhere | Abroad`.
- `__init__.py`: `Document`, `DocumentDetail` and every new name in the imports and `__all__`.

### 6. Controller — `unlit/modules/board/application/controller.py`

Gains the document service; `add_document(cmd: AddDocument) -> AddDocumentResult`, `list_documents(cmd: ListDocuments)
-> ListDocumentsResult`; `show` maps a `DocumentDetail` to `Displayed` and `PathOutsideProject` to `Escaped`; `delete`
maps `DocumentInOtherProject` to `Abroad`. Each domain error to its variant, as the existing methods.

### 7. Bootstrap — `unlit/bootstrap/app.py`

Build `DbDocumentRepo(store)`, `LocalSourceFiles(files)`, the board's `LocalDocumentBackups(files, settings.data_dir /
"docs")` (imported under an alias: `projects`' class of the same name is already imported there), `DocumentService(...)` with `SystemClock()`/`RandomIds()`; pass it to `CardService` and `BoardController`;
`cli.add_typer(documents_commands.app, name="doc")` after `comment`. `projects`' own backups adapter (discard on
`forget`) is unchanged.

### 8. CLI

- `unlit/cli/commands/documents.py`: `app = typer.Typer(help="Register and track markdown documents.",
  no_args_is_help=True)`; module-level `Argument`/`Option` constants; commands `add` and `list` (function e.g.
  `list_documents`), signatures above, sending `Path.cwd().resolve()` and `PATH` as Typer parsed it. It imports
  `outside` and the shared document helpers from `board.py`, as `issues.py` and `comments.py` import theirs; `board.py`
  never imports `documents.py` (that would be an import cycle). The list line lives in `documents.py`. Renders:
  `Tracked` → summary; `Catalogued` → array or the lines; `Outside` → `outside(...)`; `Escaped(p, r)` →
  `PathOutsideProjectError`, `f"{p} is outside the project root {r}"`; `Plain(p)` → `NotMarkdownError`,
  `f"{p} is not a .md file"`; `Sourceless(p)` → `DocumentSourceNotFoundError`, `f"{p} does not exist"`; `Taken(s, d)` →
  `DuplicatePathError`, `f"{s} is already registered as document {d}"`; `Ambiguous(s, p)` → `DuplicateStemError`,
  `f"a document named {s!r} is already registered ({p}); rename one of the files so [[{s}]] stays unambiguous"`.
- `unlit/cli/commands/board.py`: gains two public helpers used by it and by `documents.py`: the document summary dict
  (keys in order, `tags` `[]`) and the `PathOutsideProjectError` refusal for `Escaped`, written once. `show` renders
  `Displayed` (detail JSON with `project`, or the text above) and `Escaped`; `delete` renders `Abroad` as
  `DocumentNotFoundError` with `foreign_message("document", id, owner)`.
- `tests/cli/conftest.py` registers `documents_commands.app` as `doc`.

No migration, no schema change, no change to `terminal.py`, `main.py`, the profile or the guard test.

## Tests

Tables use `pytest.mark.parametrize(..., [pytest.param(..., id="...")])`; `brd` origins go in ids, never in `#`
comments; no branches in a test body; literal ids. Names over `tests/modules/board/builders.py`: `HOME` current, `AWAY`
another; `ROOT` HOME's root, `AWAY_ROOT` AWAY's; `D1` a document of `HOME`, `DA` of `AWAY` (the builders' `D1_DOC` tuple is
`AWAY`'s; reuse `D1_ID`/`DA_ID` as the file already defines them, keeping each seed's project explicit); `C1` a card of
`HOME`; `OLD`, `NOW` times; `AN_ID` the next id. `builders.py` gains `a_doc(...)` (a `Document`). `helpers.controller`
gains `documents: Iterable[tuple[str, Document]] = ()`, `sources: Mapping[Path, bytes] = {}`, `links: Mapping[Path, Path]
= {}`, `backups: Mapping[str, bytes] = {}`, `roots: Mapping[str, Path] = {HOME.id: ROOT, AWAY.id: AWAY_ROOT}`, and wires
the fakes into the services. Tests that need to look at the fakes after the call get them from a helper that returns them
with the controller.

**unit — `tests/modules/board/application/logic/test_<rule>.py` (new, one per logic file).** Reason: pure rules, no port
(unit tier by `xarch where`).
- path rule table: inside → `("docs/a.md", "a")`; nested posix; `a.MD` accepted, stem `a`; outside (absolute elsewhere)
  → `PathOutsideProject(typed, root)`; `docs/../../x.md` → outside, message keeps the typed text; outside **and** not
  `.md` → outside first; `notes.txt` → `NotMarkdown("notes.txt")`; no suffix → `NotMarkdown`; the root itself (inside by
  `is_relative_to`, no suffix) → `NotMarkdown`.
- containment for sync: `docs/a.md` inside; `../outside.md` and `docs/../../outside.md` → `PathOutsideProject(
  source_path, root)` (`brd:test_documents.py:236`).
- content: hash of `b"# Notes\n"` equals `hashlib.sha256(...).hexdigest()`; decode of `b"ok \xff\xfe"` contains U+FFFD
  (`brd:test_documents.py:120-126`).
- sync decision table: no source + backup → `missing`; no source, no backup → `lost`; same hash + backup → `ok`, no
  write; same hash, no backup → `updated`, backup written, hash not stored; new hash → `updated`, backup and hash.

**integration — `tests/modules/board/application/test_add_document.py` (new).** Reason: `AddDocumentResult`'s table
through the controller with fakes (design l. 162-163). Columns `given, when, then`.

| id | given | when `AddDocument(cwd, path, title)` | then |
|---|---|---|---|
| registers and backs up (`brd:test_documents.py:31-37`) | `ROOT/docs/parser-notes.md` = `# Notes\n` | `(ROOT, docs/parser-notes.md, None)` | `Tracked`: `source_path` `docs/parser-notes.md`, stem and title `parser-notes`, hash of the bytes, `created_at = updated_at = NOW`, state `ok`, content `# Notes\n`, owner `HOME` |
| from a subdirectory (`brd:test_cli_docs.py:11-18`) | `docs/a.md` | `(ROOT/src, ../docs/a.md, None)` | `source_path` `docs/a.md` |
| an absolute path inside | `docs/a.md` | `(ROOT, ROOT/docs/a.md, None)` | `Tracked`, `docs/a.md` |
| `--title` (`brd:test_documents.py:40-43`) | `docs/a.md` | `(…, "Alpha")` | title `Alpha` |
| empty title falls back to the stem | `docs/a.md` | `(…, "")` | title `a` |
| upper-case suffix | `docs/README.MD` | `docs/README.MD` | stem `README` |
| a symlink inside to a file inside | `docs/link.md` → `docs/real.md` | `docs/link.md` | `source_path` `docs/real.md`, stem `real` |
| non-UTF-8 bytes (`brd:test_documents.py:120`) | `b"ok \xff\xfe"` | `docs/bin.md` | `Tracked`, content holds U+FFFD, hash of the raw bytes |
| outside every project | `current=None` | any | `Outside(...)` |
| outside the root (`brd:test_documents.py:46-52`) | `/elsewhere/outside.md` | that path | `Escaped("/elsewhere/outside.md", str(ROOT))` |
| `..` escape | — | `docs/../../outside.md` | `Escaped("docs/../../outside.md", …)` |
| symlink escape (`brd:test_documents.py:55-60`) | `docs/link.md` → outside file | `docs/link.md` | `Escaped("docs/link.md", …)` |
| not Markdown (`brd:test_cli_docs.py:27-30`) | `notes.txt` | `notes.txt` | `Plain("notes.txt")` |
| absent | — | `ghost.md` | `Sourceless("ghost.md")` |
| a folder named `.md` | folder `dir.md` | `dir.md` | `Sourceless("dir.md")` |
| same path (`brd:test_documents.py:70-75`) | D1 at `docs/notes.md` | `docs/notes.md` | `Taken("docs/notes.md", D1)` |
| same stem, other case | D1 at `docs/notes.md` | `other/Notes.md` | `Ambiguous("Notes", "docs/notes.md")` |
| path checked before stem | D1 at `docs/notes.md` | `docs/notes.md` | `Taken`, not `Ambiguous` |
| another project's path and stem do not count (`brd:test_project_scope.py:672-676`) | DA at `docs/notes.md` | `docs/notes.md` | `Tracked` |
| checks before uniqueness | D1 at `docs/notes.md` | `docs/notes.txt` | `Plain` |

Beside it, plain tests on the same fakes: after `Tracked`, the backup for `AN_ID` holds the source's bytes and
`list_documents` answers it; after each refusal row, no document and no backup is stored.

**integration — `tests/modules/board/application/test_list_documents.py` (new).** `ListDocumentsResult`'s table.

| id | given | when `ListDocuments(cwd, missing)` | then |
|---|---|---|---|
| ordered by created_at then source_path (`brd:test_cli_docs.py:33-38`) | two docs, same `created_at`, `b.md` stored first | `False` | `Catalogued` `a`, `b` |
| ok (`brd:test_documents.py:86-89`) | D1, source and backup match | `False` | state `ok`, `updated_at` unchanged |
| updated on change (`:91-94`) | D1, source changed | `False` | `updated`, new hash stored, `updated_at = NOW`, backup = new bytes |
| updated when only the backup is gone (`:104-108`) | D1, backup absent | `False` | `updated`, backup rewritten, `updated_at` unchanged |
| missing (`:96-97`) | D1, source absent, backup present | `False` | `missing`, content = backup |
| lost (`:99-100`) | D1, source and backup absent | `False` | `lost`, content `None` |
| `--missing` keeps missing and lost (`brd:test_cli_docs.py:40-43`) | ok, missing, lost docs | `True` | the missing and the lost |
| none | — | `False` | `Catalogued(())` |
| only this project's (`brd:test_project_scope.py:660-669`) | D1 changed, DA changed under `ROOT` | `False` | only D1, `updated`; DA's row and backup untouched |
| outside every project | `current=None` | `False` | `Outside(...)` |
| a stored path escaping the root (`brd:test_documents.py:236-248`) | D1 with `source_path` `../outside.md` | `False` | `Escaped("../outside.md", str(ROOT))`, backup unchanged |

**integration — `tests/modules/board/application/test_show_card.py` and `test_delete_card.py`.** The existing rows
`a document id stays missing` (`test_show_card.py:82`, `test_delete_card.py:94`) become: show of an own document →
`Displayed` (state, content, owner `HOME`); show of another project's document → `Displayed`, owner `AWAY`, synced
against `AWAY_ROOT` (`brd:test_project_scope.py:699-711`); show of a card syncs `HOME`'s documents (after it, D1's
changed source is `updated` in the fake) and not `AWAY`'s; show of a card or a document whose owner has an escaping
document → `Escaped`; show of a lost document → `Displayed` with content `None`. Delete: an own document → `Deleted((D1,))`,
its backup discarded, its source bytes still in the fake (`brd:test_documents.py:226-232`); another project's →
`Abroad(DA, AWAY)`, nothing removed (`brd:test_project_scope.py:684-697`); `--cascade` on a document → `Deleted((D1,))`.

**unit (adapter) — `tests/modules/board/adapters/test_db_document_repo.py` (new).** Reason: the SQL on a real SQLite
file (design l. 164); fixture as `test_db_issue_repo.py`.
- `add` then `get` round-trips every field; the entity row has kind `document` and the project
  (`brd:test_documents.py:273-281`).
- `in_project`: `created_at`, then `source_path`; another project's not included.
- `at_path` and `named` read one project only; `named("NOTES")` finds `notes`; `named("Ä")` does not find `ä` (NOCASE is
  ASCII).
- `add` of a second document with the same path, or a stem equal under NOCASE, raises `sqlite3.IntegrityError` and leaves
  the entity count unchanged (`brd:test_project_scope.py:84-96`).
- `revise` stores hash and `updated_at`; `delete` removes the entity, the row, incoming `blocked_by` and `refs` rows
  (`brd:test_documents.py:250-270`, with explicit rows inserted by SQL); `delete` of an unknown id or of a card id changes
  nothing.
- `DbCardRepo.graph()` and `owner()` see an added document.

**unit (adapter) — `tests/modules/board/adapters/test_local_source_files.py`, `test_local_document_backups.py` (new),
`test_projects_current_project.py` (extended).** The new `LocalFiles` methods are proved here, with no test file of
their own. On `tmp_path`: `real` joins a relative path to the base, lets an absolute path win, follows a symlink and
collapses `..`, keeps a missing tail; `read` answers bytes,
`None` for absent and for a folder; backups: `write` then `read` round-trips, overwrites, creates the folder, leaves no
`.tmp` (`brd:test_documents.py:136-142`), a failing write (target folder is a file) raises and leaves no `.tmp`;
`discard` of absent is fine. `root`: the stored root of a registered project; an unknown id raises `LookupError`.

**rendering — `tests/cli/commands/test_documents.py` (new), `test_board.py` (extended).** Reason: what each `Result`
shows, `Mock(spec=BoardController)`, output only (02.4.1 l. 374-375).
- `Tracked` JSON: one line, the summary, keys in order, `tags` `[]`; pretty: `str` of that dict.
- `Catalogued` JSON array; `()` → `[]`; pretty lines `{id}  [{state}]  {title}  ({source_path})`; `()` → one empty line
  (`brd:test_pretty.py:36-41`, without the tag).
- each refusal, JSON and pretty, with its type and exact message: `Outside`, `Escaped`, `Plain`, `Sourceless`, `Taken`,
  `Ambiguous` (a stem with `'` is shown with double quotes, `repr`).
- the sent commands: `doc add docs/a.md` → `AddDocument(cwd, Path("docs/a.md"), None)`; `--title Alpha`; `doc list` →
  `ListDocuments(cwd, False)`; `--missing` → `True`. Usage errors, controller not called: `doc add`, `doc add x --tag t`.
- help: `doc --help` shows the group help and `add`, `list` in order; `doc add --help` its docstring (with `unlit`), the
  `PATH` and `--title` helps; `doc list --help` its docstring and the `--missing` help.
- `show` `Displayed` JSON: summary keys, `content`, `refs`, `referenced_by`, `project`, in order; `content` `null` when
  lost; pretty: header and `path:` line, then `""` and the content (`brd:test_pretty.py:23-33`, without tags and refs);
  empty or `None` content: two lines only. `show` `Escaped`; `delete` `Abroad` → `DocumentNotFoundError`, foreign message.

**acceptance — `tests/acceptance/test_documents.py` (new).** Reason: the commands end to end through the real wiring on a
temporary store and project folder (design l. 165-167); each test asserts the exit code and the parsed envelope. Helpers
modelled on `tests/acceptance/test_comments.py`.
- lifecycle: `doc add docs/a.md` exits 0, summary keys in order, `source_state` `ok`, `kind` `document`, times ISO UTC
  and equal; `<data>/docs/<id>.md` holds the bytes; `doc list` ids `[id]`; `show <id>` content `x`, `source_state` `ok`,
  `project` home; `delete <id>` → `{"deleted": [id]}`, the source still exists, the backup is gone, `doc list` `[]`
  (`brd:test_cli_docs.py:80-85`).
- from a subdirectory (`brd:test_cli_docs.py:11-18`).
- errors (`brd:test_cli_docs.py:27-30`, `brd:test_documents.py:46-75`): `notes.txt` → `NotMarkdownError`; `ghost.md` →
  `DocumentSourceNotFoundError`; an outside absolute path and a symlink escape → `PathOutsideProjectError` with the
  message naming the real root; a duplicate path → `DuplicatePathError`; `other/Notes.md` → `DuplicateStemError`, message
  contains `rename`; each exits 1 and stores nothing.
- states through `doc list`: edit → `updated` then `ok`; delete the source → `missing`, `--missing` lists it; delete the
  backup too → `lost`; show of the lost one → `content` `null`.
- show of a card syncs: edit a document's source, `show <card>`, then the backup holds the new bytes and `doc list` shows
  `ok` with a newer `updated_at`.
- scoping (`brd:test_cli.py:1224-1235`, `brd:test_project_scope.py:672-711`): an `away` project with `docs/notes.md`
  added from its folder; from `home`, adding its own `docs/notes.md` succeeds; `doc list` is only home's; `delete <away doc>`
  → `DocumentNotFoundError`, message ends `it belongs to project away (<id>)`, away's backup kept; `show <away doc>` title
  `notes`, `project` away.
- leak guard (`brd:test_cli_leak_guard.py:144,151`, doc rows without tags): from home's root and `sub/deeper`, JSON and
  `--pretty`, `doc list` and `show <home doc>` name nothing of `away`.
- forget (`brd:test_cli.py:1295-1336`, document part): `forget` of `gone` removes its backup, `keep`'s backup and `show`
  remain.
- outside every project: `doc add x.md`, `doc list` → `ProjectNotFoundError`, exit 1.
- `--pretty` (`brd:test_pretty.py:23-41`, without tags and refs): `show <doc> --human` first line `notes  [ok]  (<id>)`,
  then `path: docs/notes.md`; `doc list --human` is `<id>  [ok]  a  (docs/a.md)`; empty `doc list --pretty` one empty line;
  a refusal `Error (NotMarkdownError): notes.txt is not a .md file`.
- usage: `doc add` without `PATH` exits 2; `unlit doc` shows the help.
- the existing acceptance tests that seed documents by SQL with no file keep passing (their documents sync to `lost`).

### Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all clean with this change alone.

## Error paths

| Condition | Required behaviour |
|---|---|
| `doc add`/`doc list` outside every registered root | `ProjectNotFoundError`, exit 1, nothing written |
| `doc add` path outside the root (absolute, `..`, symlink target) | `PathOutsideProjectError`, `{PATH} is outside the project root {real root}`, exit 1 |
| not `.md` (any case) | `NotMarkdownError`, `{PATH} is not a .md file`, exit 1 |
| not a regular file | `DocumentSourceNotFoundError`, `{PATH} does not exist`, exit 1 |
| same `source_path` in this project | `DuplicatePathError`, `{source_path} is already registered as document {id}`, exit 1 |
| same stem (ASCII case-insensitive) in this project | `DuplicateStemError`, the `rename one of the files` message, exit 1 |
| a stored `source_path` that escapes the root, on `doc list` or any `show` of that project | `PathOutsideProjectError`, `{source_path} is outside the project root {real root}`, exit 1, that backup untouched |
| `show` of an unknown id | `CardNotFoundError`, `no card, issue, or document with id {ID}` (unchanged) |
| `delete` of another project's document | `DocumentNotFoundError`, foreign message, exit 1, nothing deleted |
| the insert loses a race on `UNIQUE` | `sqlite3.IntegrityError` propagates, no entity row; the written backup stays |
| a backup write fails (disk, permissions) | the error propagates; no `.tmp` file left; no row written on `add` |
| the owner's root is not on disk | its documents sync as `missing`/`lost`; no error |
| missing argument, unknown option (`--tag`) | Typer usage error, exit 2, no envelope |

## Decisions recorded

- **Every `show` syncs the owner's documents**, card and issue included, so a `show` can fail with
  `PathOutsideProjectError`: ported as is (`brd:views.py:86-89`).
- **The backup is written before the row** and is not removed when the insert fails: ported as is.
- **`doc add` answers `ok`** without a sync; `delete` of a document does not sync.
- **Help text says `unlit`**: `doc add`'s docstring is `… unlit keeps a backup of it.` (design l. 157 applies the same
  rule to the prompt and epilog).
- **Board learns a project's root** through `CurrentProject.root(project_id)`, answered from `projects`' `list_projects`;
  no new `projects` operation.
- **`tags`, `refs`, `referenced_by` are `[]`** until their subtasks.

## Not ported, with the reason

- `--tag` on `doc add`/`doc list`, `brd:test_cli_docs.py:21-24,36-37`, `brd:test_documents.py:40-43` (tag part), `:78-83`,
  `brd:test_pretty.py` tag suffix and `tags:` line: tags subtask.
- `doc update`, `doc restore` and their tests (`brd:test_documents.py:145-224`, `brd:test_cli_docs.py:46-62`,
  `brd:test_project_scope.py:684-697` update/restore rows): sibling subtasks.
- `refs.reindex`/`reindex_mentions` on add and sync, `brd:test_documents.py:111-117,129-133`,
  `brd:test_cli_docs.py:72-77`, `referenced by:` in `brd:test_pretty.py:33`: links subtask.

## Out of scope

- Tags, `doc update`, `doc restore`, references, links and their reindexing, `[[link]]` rendering (story 5 siblings);
  export/import (story 6).
- Any change to card, issue or comment commands other than `show`/`delete` above; to `projects` commands, `terminal.py`,
  `main.py`, migrations, the schema, the profile, `tests/architecture/test_rules.py`, CI; `uv tool install`, `~/.local`,
  the `brd` repository.

## For the planner

One task is the natural size if it stays reviewable; otherwise two, each passing the gates alone: (1) the domain types,
logic, the ports/adapters/fakes with the methods `add` and `list` call, `DocumentService.add`/`list_documents`/
`sync_all`, the `doc` group with its tables, adapter, rendering and acceptance tests; (2) documents in `show` (sync of
the owner for every kind, `Displayed`, `Escaped`) and in `delete` (`Abroad`, `DocumentInOtherProject`,
`DocumentRepo.get`/`delete`, `DocumentBackups.discard`, so that nothing lands uncalled), with the changed `test_show_card.py`/`test_delete_card.py` rows and their
rendering and acceptance tests. Every new `Result` variant has its table row in the same task (`scenario-coverage`);
every new name a test reaches in the same task (`dead-code`). Lines up to 140; no `#` comments; `xarch where` before
each new file. The plan's Review Focus should weigh: a symlink inside the root pointing outside; a typed path with `..`
from a subdirectory; a folder named `*.md`; a stem differing only by non-ASCII case; a show of a card in a project whose
document source was edited on disk.

---

# 02.5.1 board: `doc add` and `doc list` — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add `unlit doc add PATH [--title TITLE]` and `unlit doc list [--missing]`, documents in `unlit show ID` (every `show` first syncing the owner's documents) and in `unlit delete ID`, in JSON and as `--pretty`/`--human` text, exactly as `brd` does.

**Architecture:** The domain gains `Document` and `DocumentDetail` and six errors. Four pure rules go in `application/logic/` (`inside_root`, `document_path`, `document_content`, `sync_step`). Three new ports (`DocumentRepo`, `SourceFiles`, `DocumentBackups`) get adapters (`DbDocumentRepo` over SQLite, `LocalSourceFiles` and `LocalDocumentBackups` over `LocalFiles`, which gains `read_bytes`, `write_atomic`, `real_path`) and fakes; `CurrentProject` gains `root(project_id)`. A new `DocumentService` runs `add`, `list_documents`, `sync_all` (Task 1) and `delete` (Task 2); `CardService.show` syncs the owner's documents for every kind and answers a `DocumentDetail` for a document, and `CardService.delete` routes a document to `DocumentService.delete` (Task 2). A new Typer group `unlit/cli/commands/documents.py` is registered as `doc`.

**Tech Stack:** Python 3.13, Typer, SQLite (`unlit.platform.sql.client.SqliteClient`), pytest, ruff, `xarch` (architecture checker).

**Spec:** `docs/superpowers/specs/02-5-1-board-doc-add-c39894b1.md` (prepended above).

## Global Constraints

- Gates, all clean after **every** task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Run `uv run xarch where <path>` before creating each new file (the file map lists them). The planner already ran it: `application/logic/` files are pure (no `.resolve()`, no I/O); `adapters/`, `application/services/` and their tests may **not** call `.resolve()`, `.absolute()`, `Path.cwd`, `os.path.realpath`; `platform/` and `cli/` may. `platform/` has no test folder: `LocalFiles`' new methods are proved by the board adapters' tests.
- Where a step creates a file or edits an import list, run `uv run ruff check --fix` to settle import order before the gates.
- No `#` comments in `unlit/` or `tests/`. Docstrings state a contract only. No new runtime dependency. Lines are at most 140 characters.
- No change to `unlit/cli/terminal.py`, `unlit/bootstrap/main.py`, migrations, the schema, the profile, `tests/architecture/test_rules.py`. No loosening, no baseline. Do not push, do not run `uv tool install`, do not touch `~/.local`. Never use `pkill`/`killall`; stop a stuck run with `timeout`.
- `brd`'s error class names (`ProjectNotFoundError`, `PathOutsideProjectError`, `NotMarkdownError`, `DocumentSourceNotFoundError`, `DuplicatePathError`, `DuplicateStemError`, `DocumentNotFoundError`, `CardNotFoundError`) appear only in `cli/`. `cli/` imports `contract/`, never `domain/`.
- Exact messages:
  - `no registered project at or above {start}; run `unlit init` there`
  - `{PATH} is outside the project root {real root}` (for `doc add`, `PATH` as typed, `str(Path)`); `{source_path} is outside the project root {real root}` (for a sync)
  - `{PATH} is not a .md file`
  - `{PATH} does not exist`
  - `{source_path} is already registered as document {id}`
  - `a document named {stem!r} is already registered ({source_path}); rename one of the files so [[{stem}]] stays unambiguous`
  - `no document with id {ID} in this project; it belongs to project {owner.name} ({owner.id})` (`foreign_message("document", id, owner)`)
  - `no card, issue, or document with id {ID}` (unchanged)
- Check order for `doc add`: current project → outside the root → suffix not `.md` (lowercased) → not a regular file → same `source_path` in this project → same stem (ASCII case-insensitive) in this project; then read bytes, write the backup, then insert. For `doc list`: current project → sync all (first refusal stops). For `show`: current project → id exists → sync all of the **owner** → detail. For `delete` of a document: current project → exists → owned (else `DocumentNotFoundError`) → delete rows → discard backup; no sync; source kept.
- Document summary keys, exactly in order: `id, kind, title, source_path, source_state, tags, created_at, updated_at` (`kind` is `"document"`, `tags` is `[]`). Document detail (`show`): the summary, then `content`, `refs` (`[]`), `referenced_by` (`[]`), `project` (`{"id", "name"}`); no `comments` key.
- States: `ok`, `updated`, `missing`, `lost`; `--missing` keeps `missing` and `lost`. Listing order: `created_at`, then `source_path`.
- `content_hash` is the lowercase hex SHA-256 of the raw bytes; `content` is the bytes decoded as UTF-8 with `errors="replace"`. Times are `clock.now().isoformat()`.
- Backup of document `D` is `<data_dir>/docs/<D>.md`, written atomically (`tempfile.mkstemp(dir=..., suffix=".tmp")` then `os.replace`; the temporary file removed on failure).
- Help texts, verbatim. Group: `Register and track markdown documents.`, `no_args_is_help=True`, commands `add` then `list`. `add`: docstring `Register a markdown file as a document; unlit keeps a backup of it.`; `PATH` help `Path to a .md file inside the project.`; `--title` help `Title (default: filename stem).`. `list`: docstring `List documents, syncing each backup first.`; `--missing` help `Only documents whose source file is gone.`. Every command has `--pretty/--human` with help `Human-readable output.`.
- `--pretty` text: `doc add`, `delete`: `str()` of the data dict. `doc list`: one line per document, `{id}  [{state}]  {title}  ({source_path})`; none: one empty line. `show` of a document: `{title}  [{state}]  ({id})`, `path: {source_path}`, and when `content` is truthy `""` then the content raw. Refusals: `Error ({type}): {message}`, exit 1.
- A use-case table is `pytest.mark.parametrize("given, when, then", [pytest.param(..., id="...")])`; each row's `then` is written as a `Result` variant call (`Tracked(...)`), never as a helper returning one (`scenario-coverage`). `brd` origins go in ids; no branches in a test body; literal ids.
- A test file never imports another test file's test-only names or a `_`-prefixed name.

## Review Focus

1. **A symlink inside the root whose target is outside it** (`docs/link.md -> /elsewhere/x.md`) must be refused by `doc add` with `PathOutsideProjectError` naming `docs/link.md`, and a symlink to a file inside must register the target's path and stem. Pinned by add-table rows and an acceptance test in Task 1, and by the adapter's `real` test.
2. **A typed path with `..` from a subdirectory** (`../docs/a.md` from `src/`) must register `docs/a.md`, while `../../x.md` from `src/` must be refused naming `../../x.md` as typed. Pinned by add-table rows and an acceptance test in Task 1.
3. **A folder named `dir.md`** must be refused as `DocumentSourceNotFoundError` (`dir.md does not exist`) with nothing stored. Pinned by the `LocalSourceFiles.read` test and an acceptance row in Task 1.
4. **A stem differing only by non-ASCII case** (`ä.md` registered, then `Ä.md`) must be accepted, while `notes` vs `Notes` is refused, because SQLite's `NOCASE` folds ASCII only. Pinned by an add-table row (fake) and the `named` adapter test in Task 1.
5. **A `show` of a card whose project has a document edited on disk** must refresh that backup and store the new hash and `updated_at`, so the next `doc list` reads `ok` with the newer `updated_at`; another project's documents are untouched. Pinned by a plain use-case test and an acceptance test in Task 2.

Also pinned, beyond the five: a sibling folder sharing the root's prefix (`/r/homework` vs `/r/home`) is outside (logic test, Task 1); a project whose root is gone shows its document `missing` from another project (acceptance, Task 2).

---

## File map

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/board/domain/published.py` | 1 | `Document`, `DocumentDetail` |
| `unlit/modules/board/domain/errors.py` | 1, 2 | `PathOutsideProject`, `NotMarkdown`, `SourceNotFound`, `DuplicatePath`, `DuplicateStem` (1); `DocumentInOtherProject` (2) |
| `unlit/modules/board/application/logic/inside_root.py` (new) | 1 | `require_inside` |
| `unlit/modules/board/application/logic/document_path.py` (new) | 1 | `document_path` |
| `unlit/modules/board/application/logic/document_content.py` (new) | 1 | `content_hash`, `decoded` |
| `unlit/modules/board/application/logic/sync_step.py` (new) | 1 | `sync_step` |
| `unlit/modules/board/application/ports/document_repo.py` (new) | 1, 2 | `add`, `in_project`, `at_path`, `named`, `revise` (1); `get`, `delete` (2) |
| `unlit/modules/board/application/ports/source_files.py` (new) | 1 | `real`, `read` |
| `unlit/modules/board/application/ports/document_backups.py` (new) | 1, 2 | `read`, `write` (1); `discard` (2) |
| `unlit/modules/board/application/ports/current_project.py` | 1 | `root` |
| `unlit/platform/files.py` | 1 | `read_bytes`, `write_atomic`, `real_path` |
| `unlit/modules/board/adapters/db_document_repo.py` (new) | 1, 2 | the SQL |
| `unlit/modules/board/adapters/local_source_files.py` (new) | 1 | over `LocalFiles` |
| `unlit/modules/board/adapters/local_document_backups.py` (new) | 1, 2 | over `LocalFiles`, `<data>/docs/<id>.md` |
| `unlit/modules/board/adapters/projects_current_project.py` | 1 | `root` from `list_projects` |
| `unlit/modules/board/application/services/document_service.py` (new) | 1, 2 | `add`, `list_documents`, `sync_all` (1); `delete`, `cards` parameter (2) |
| `unlit/modules/board/application/services/card_service.py` | 2 | `documents` parameter; `show` syncs; `delete` routes documents |
| `unlit/modules/board/contract/commands.py`, `results.py`, `__init__.py` | 1, 2 | `AddDocument`, `ListDocuments`, seven variants, two unions (1); `Displayed`, `Abroad`, union changes (2) |
| `unlit/modules/board/application/controller.py` | 1, 2 | `documents` parameter, `add_document`, `list_documents` (1); `show`, `delete` (2) |
| `unlit/bootstrap/app.py` | 1, 2 | wiring, `doc` group (1); `cards` to the document service, documents to `CardService` (2) |
| `unlit/cli/commands/board.py` | 1, 2 | `document_summary`, `escaped` (1); `show` `Displayed`/`Escaped`, `delete` `Abroad` (2) |
| `unlit/cli/commands/documents.py` (new) | 1 | `add`, `list` |
| `tests/fakes/fake_document_repo.py` (new) | 1, 2 | `FakeDocumentRepo` |
| `tests/fakes/fake_source_files.py` (new) | 1 | `FakeSourceFiles` |
| `tests/fakes/fake_document_backups.py` (new) | 1, 2 | `FakeDocumentBackups` |
| `tests/fakes/fake_current_project.py` | 1 | `roots`, `root` |
| `tests/modules/board/builders.py` | 1 | `ROOT`, `AWAY_ROOT`, `D2_ID`, `D3_ID`, `NOTES`, `NOTES_HASH`, `a_doc`, `a_doc_detail` |
| `tests/modules/board/application/helpers.py` | 1, 2 | `Wired`, `wired(...)`, `controller(**given)` |
| `tests/modules/board/domain/test_published.py` | 1 | field order |
| `tests/modules/board/application/logic/test_inside_root.py`, `test_document_path.py`, `test_document_content.py`, `test_sync_step.py` (new) | 1 | pure rules |
| `tests/modules/board/adapters/test_db_document_repo.py` (new) | 1, 2 | SQL on a real file |
| `tests/modules/board/adapters/test_local_source_files.py` (new) | 1 | `real`, `read` on `tmp_path` |
| `tests/modules/board/adapters/test_local_document_backups.py` (new) | 1, 2 | `read`, `write` (1); `discard` (2) |
| `tests/modules/board/adapters/test_projects_current_project.py` | 1 | `root` |
| `tests/modules/board/application/test_add_document.py` (new) | 1 | `AddDocumentResult` table, plain tests |
| `tests/modules/board/application/test_list_documents.py` (new) | 1 | `ListDocumentsResult` table, plain tests |
| `tests/modules/board/application/test_show_card.py`, `test_delete_card.py` | 2 | document rows, plain tests |
| `tests/cli/conftest.py` | 1 | registers `doc` |
| `tests/cli/commands/test_documents.py` (new) | 1 | rendering |
| `tests/cli/commands/test_board.py` | 2 | `show` of a document, `Escaped`, `Abroad` |
| `tests/acceptance/test_documents.py` (new) | 1, 2 | end to end |

---

## Task 1: `unlit doc add` and `unlit doc list`, with sync

**Files:**
- Modify: `unlit/modules/board/domain/published.py` (append), `unlit/modules/board/domain/errors.py` (append)
- Create: `unlit/modules/board/application/logic/inside_root.py`, `document_path.py`, `document_content.py`, `sync_step.py`
- Create: `unlit/modules/board/application/ports/document_repo.py`, `source_files.py`, `document_backups.py`
- Modify: `unlit/modules/board/application/ports/current_project.py`
- Modify: `unlit/platform/files.py`
- Create: `unlit/modules/board/adapters/db_document_repo.py`, `local_source_files.py`, `local_document_backups.py`
- Modify: `unlit/modules/board/adapters/projects_current_project.py`
- Create: `unlit/modules/board/application/services/document_service.py`
- Modify: `unlit/modules/board/contract/commands.py`, `results.py`, `__init__.py`
- Modify: `unlit/modules/board/application/controller.py:1-3,104-108` (and two new methods at the end)
- Modify: `unlit/bootstrap/app.py`
- Modify: `unlit/cli/commands/board.py` (imports, two helpers after `foreign_message`)
- Create: `unlit/cli/commands/documents.py`
- Create: `tests/fakes/fake_document_repo.py`, `fake_source_files.py`, `fake_document_backups.py`; Modify: `tests/fakes/fake_current_project.py`
- Modify: `tests/modules/board/builders.py`, `tests/modules/board/application/helpers.py`, `tests/modules/board/domain/test_published.py`
- Create: `tests/modules/board/application/logic/test_inside_root.py`, `test_document_path.py`, `test_document_content.py`, `test_sync_step.py`
- Create: `tests/modules/board/adapters/test_db_document_repo.py`, `test_local_source_files.py`, `test_local_document_backups.py`; Modify: `tests/modules/board/adapters/test_projects_current_project.py`
- Create: `tests/modules/board/application/test_add_document.py`, `test_list_documents.py`
- Modify: `tests/cli/conftest.py`; Create: `tests/cli/commands/test_documents.py`
- Create: `tests/acceptance/test_documents.py`

**Interfaces:**
- Consumes: `required_project(start: str, found: Owner | None) -> Owner`; `Clock.now() -> datetime`; `IdSource.new() -> UUID`; `FakeCardRepo.hold(project_id, entity_id, kind, title, status)` and `FakeCardRepo.drop(entity_id)`; `ProjectsController.list_projects(ListProjects()) -> Listed(projects: tuple[Project, ...])`; in `unlit/cli/commands/board.py`: `outside(start, *, pretty=False) -> NoReturn`, `foreign_message(what, item_id, owner) -> str`; `refuse(type, message, *, pretty) -> NoReturn`, `render(data, *, pretty) -> None`; `board_controller(ctx) -> BoardController`.
- Produces:
  - Domain: `Document(id, title, source_path, stem, content_hash, created_at, updated_at)` (all `str`), `DocumentDetail(document: Document, state: str, content: str | None, owner: Owner)`, both exported from `unlit.modules.board.contract`. Errors `PathOutsideProject(path: str, root: str)`, `NotMarkdown(path: str)`, `SourceNotFound(path: str)`, `DuplicatePath(source_path: str, document_id: str)`, `DuplicateStem(stem: str, source_path: str)`, each keeping its arguments as attributes of the same names.
  - Logic: `require_inside(shown: str, candidate: Path, root: Path) -> None`; `document_path(typed: Path, candidate: Path, root: Path) -> tuple[str, str]`; `content_hash(data: bytes) -> str`; `decoded(data: bytes) -> str`; `sync_step(new_hash: str | None, backup_present: bool, stored_hash: str) -> tuple[str, bool, bool]` (state, rewrite the backup, store the hash).
  - Ports: `DocumentRepo.add(project_id: str, document: Document) -> None`, `.in_project(project_id: str) -> tuple[Document, ...]`, `.at_path(project_id: str, source_path: str) -> Document | None`, `.named(project_id: str, stem: str) -> Document | None`, `.revise(document_id: str, content_hash: str, updated_at: str) -> None`; `SourceFiles.real(base: Path, path: Path) -> Path`, `.read(base: Path, path: Path) -> bytes | None`; `DocumentBackups.read(document_id: str) -> bytes | None`, `.write(document_id: str, data: bytes) -> None`; `CurrentProject.root(project_id: str) -> Path`.
  - Platform: `LocalFiles.read_bytes(path: Path) -> bytes | None`, `.write_atomic(path: Path, data: bytes) -> None`, `.real_path(path: Path) -> Path`.
  - Adapters: `DbDocumentRepo(client: SqliteClient)`, `LocalSourceFiles(files: LocalFiles)`, board `LocalDocumentBackups(files: LocalFiles, folder: Path)`, `ProjectsCurrentProject.root`.
  - Service: `DocumentService(documents: DocumentRepo, sources: SourceFiles, backups: DocumentBackups, current: CurrentProject, clock: Clock, ids: IdSource)` with `add(cwd: Path, path: Path, title: str | None) -> DocumentDetail`, `list_documents(cwd: Path, missing: bool) -> tuple[DocumentDetail, ...]`, `sync_all(owner: Owner) -> tuple[DocumentDetail, ...]`. (Task 2 appends a seventh parameter `cards: CardRepo`.)
  - Contract: `AddDocument(cwd: Path, path: Path, title: str | None)`, `ListDocuments(cwd: Path, missing: bool)`, `Tracked(detail)`, `Catalogued(details)`, `Escaped(path: str, root: str)`, `Plain(path: str)`, `Sourceless(path: str)`, `Taken(source_path: str, document_id: str)`, `Ambiguous(stem: str, source_path: str)`, `AddDocumentResult`, `ListDocumentsResult`.
  - Controller: `BoardController(service, issues, comments, documents: DocumentService)` with `add_document(cmd: AddDocument) -> AddDocumentResult` and `list_documents(cmd: ListDocuments) -> ListDocumentsResult`.
  - CLI: in `board.py`, `document_summary(detail: DocumentDetail) -> dict[str, object]` and `escaped(path: str, root: str, *, pretty: bool = False) -> NoReturn`; `documents.py` `app`.
  - Tests: `FakeDocumentRepo(cards: FakeCardRepo, documents: Iterable[tuple[str, Document]] = ())`, `FakeSourceFiles(files: Mapping[Path, bytes] = {}, links: Mapping[Path, Path] = {})` with public `files`, `FakeDocumentBackups(backups: Mapping[str, bytes] = {})` with public `stored`, `FakeCurrentProject(owner, roots: Mapping[str, Path] = {})`; builders `ROOT`, `AWAY_ROOT`, `D2_ID`, `D3_ID`, `NOTES`, `NOTES_HASH`, `a_doc(...)`, `a_doc_detail(...)`; helpers `Wired(board, documents, sources, backups)`, `wired(...) -> Wired`, `controller(**given) -> BoardController`.

### Step 1.1: Domain — failing tests

- [ ] In `tests/modules/board/domain/test_published.py`, replace the import line with:

```python
from unlit.modules.board.domain.published import (
    BlockedCard,
    Blocker,
    Card,
    CardDetail,
    CardTree,
    Comment,
    Document,
    DocumentDetail,
    Issue,
    IssueDetail,
    Owner,
)
```

and append:

```python
def test_a_document_opens_its_summary_with_its_fields_in_this_order():
    names = [field.name for field in fields(Document)]
    assert names == ["id", "title", "source_path", "stem", "content_hash", "created_at", "updated_at"]


def test_a_document_detail_is_the_document_its_state_its_content_and_its_owner():
    assert [field.name for field in fields(DocumentDetail)] == ["document", "state", "content", "owner"]
```

### Step 1.2: Run them to see them fail

- [ ] Run: `uv run pytest tests/modules/board/domain/test_published.py -q`
  Expected: collection error, `ImportError: cannot import name 'Document'`.

### Step 1.3: Domain — implement

- [ ] Append to `unlit/modules/board/domain/published.py`:

```python
@dataclass(frozen=True)
class Document:
    """A document: a Markdown file inside its project's root. Its fields, in this order, open the document summary the
    commands show, `stem` and `content_hash` aside. `source_path` is the file's path relative to the root, in POSIX
    form; `stem` its name without the suffix; `content_hash` the lowercase hex SHA-256 of its bytes; `created_at` and
    `updated_at` are ISO timestamps."""

    id: str
    title: str
    source_path: str
    stem: str
    content_hash: str
    created_at: str
    updated_at: str


@dataclass(frozen=True)
class DocumentDetail:
    """What the document commands answer: the document as stored once synced, its state (`ok`, `updated`, `missing` or
    `lost`), its text (the source's, the backup's when the source is gone, `None` when both are), and the project that
    owns it."""

    document: Document
    state: str
    content: str | None
    owner: Owner
```

- [ ] Append to `unlit/modules/board/domain/errors.py`:

```python
class PathOutsideProject(Exception):
    def __init__(self, path: str, root: str) -> None:
        super().__init__(path, root)
        self.path = path
        self.root = root


class NotMarkdown(Exception):
    def __init__(self, path: str) -> None:
        super().__init__(path)
        self.path = path


class SourceNotFound(Exception):
    def __init__(self, path: str) -> None:
        super().__init__(path)
        self.path = path


class DuplicatePath(Exception):
    def __init__(self, source_path: str, document_id: str) -> None:
        super().__init__(source_path, document_id)
        self.source_path = source_path
        self.document_id = document_id


class DuplicateStem(Exception):
    def __init__(self, stem: str, source_path: str) -> None:
        super().__init__(stem, source_path)
        self.stem = stem
        self.source_path = source_path
```

### Step 1.4: Run them to see them pass

- [ ] Run: `uv run pytest tests/modules/board/domain/test_published.py -q`
  Expected: all pass.

### Step 1.5: Logic — failing tests

- [ ] Run `uv run xarch where` on each of the four new logic files and their four test files (unit tier, `tests/modules/board/application/logic/`).
- [ ] Create `tests/modules/board/application/logic/test_inside_root.py`:

```python
from pathlib import Path

import pytest

from unlit.modules.board.application.logic.inside_root import require_inside
from unlit.modules.board.domain.errors import PathOutsideProject

ROOT = Path("/r/home")


@pytest.mark.parametrize("shown, candidate", [
    pytest.param("docs/a.md", ROOT / "docs" / "a.md", id="a file under the root"),
    pytest.param(".", ROOT, id="the root itself is inside"),
])
def test_a_path_under_the_root_passes(shown, candidate):
    assert require_inside(shown, candidate, ROOT) is None


@pytest.mark.parametrize("shown, candidate", [
    pytest.param("../outside.md", Path("/r/outside.md"), id="a stored path one folder up (brd test_documents.py:236)"),
    pytest.param("docs/../../outside.md", Path("/r/outside.md"), id="a stored path climbing out through docs"),
    pytest.param("/r/homework/a.md", Path("/r/homework/a.md"), id="a sibling folder sharing the root's prefix"),
])
def test_a_path_outside_the_root_is_refused_naming_it_as_shown_and_the_root(shown, candidate):
    with pytest.raises(PathOutsideProject) as raised:
        require_inside(shown, candidate, ROOT)
    assert (raised.value.path, raised.value.root) == (shown, "/r/home")
```

- [ ] Create `tests/modules/board/application/logic/test_document_path.py`:

```python
from pathlib import Path

import pytest

from unlit.modules.board.application.logic.document_path import document_path
from unlit.modules.board.domain.errors import NotMarkdown, PathOutsideProject

ROOT = Path("/r/home")


@pytest.mark.parametrize("typed, candidate, then", [
    pytest.param(Path("docs/a.md"), ROOT / "docs" / "a.md", ("docs/a.md", "a"), id="a file inside"),
    pytest.param(Path("docs/deep/er/b.md"), ROOT / "docs" / "deep" / "er" / "b.md", ("docs/deep/er/b.md", "b"),
                 id="a nested path, in posix form"),
    pytest.param(Path("a.MD"), ROOT / "a.MD", ("a.MD", "a"), id="an upper-case suffix is accepted"),
    pytest.param(Path("x.y.md"), ROOT / "x.y.md", ("x.y.md", "x.y"), id="the stem keeps its inner dots"),
    pytest.param(Path("link.md"), ROOT / "docs" / "real.md", ("docs/real.md", "real"), id="the real path decides, not the typed one"),
])
def test_a_markdown_file_inside_the_root_is_its_source_path_and_stem(typed, candidate, then):
    assert document_path(typed, candidate, ROOT) == then


@pytest.mark.parametrize("typed, candidate", [
    pytest.param(Path("/elsewhere/outside.md"), Path("/elsewhere/outside.md"), id="an absolute path elsewhere (brd test_documents.py:46)"),
    pytest.param(Path("docs/../../x.md"), Path("/r/x.md"), id="dot-dot out of the root, the typed text kept"),
    pytest.param(Path("/elsewhere/notes.txt"), Path("/elsewhere/notes.txt"), id="outside and not markdown: outside first"),
])
def test_outside_the_root_is_refused_first(typed, candidate):
    with pytest.raises(PathOutsideProject) as raised:
        document_path(typed, candidate, ROOT)
    assert (raised.value.path, raised.value.root) == (str(typed), "/r/home")


@pytest.mark.parametrize("typed, candidate", [
    pytest.param(Path("notes.txt"), ROOT / "notes.txt", id="a .txt file (brd test_cli_docs.py:27)"),
    pytest.param(Path("README"), ROOT / "README", id="no suffix"),
    pytest.param(Path("."), ROOT, id="the root itself is inside but has no suffix"),
])
def test_a_file_that_is_not_markdown_is_refused(typed, candidate):
    with pytest.raises(NotMarkdown) as raised:
        document_path(typed, candidate, ROOT)
    assert raised.value.path == str(typed)
```

- [ ] Create `tests/modules/board/application/logic/test_document_content.py`:

```python
import hashlib

import pytest

from unlit.modules.board.application.logic.document_content import content_hash, decoded


@pytest.mark.parametrize("data", [
    pytest.param(b"# Notes\n", id="utf-8 text"),
    pytest.param(b"ok \xff\xfe", id="invalid utf-8: the raw bytes are hashed (brd test_documents.py:120)"),
    pytest.param(b"", id="an empty file"),
])
def test_the_hash_is_the_lowercase_hex_sha256_of_the_bytes(data):
    assert content_hash(data) == hashlib.sha256(data).hexdigest()


@pytest.mark.parametrize("data, text", [
    pytest.param(b"# Notes\n", "# Notes\n", id="utf-8 as it is, the trailing newline kept"),
    pytest.param(b"ok \xff\xfe", "ok ��", id="invalid sequences replaced by U+FFFD (brd test_documents.py:120)"),
    pytest.param("café ✓".encode(), "café ✓", id="non-ascii text"),
    pytest.param(b"", "", id="an empty file is empty text"),
])
def test_the_text_is_the_bytes_read_as_utf8_with_invalid_sequences_replaced(data, text):
    assert decoded(data) == text
```

- [ ] Create `tests/modules/board/application/logic/test_sync_step.py`:

```python
import pytest

from unlit.modules.board.application.logic.sync_step import sync_step


@pytest.mark.parametrize("new_hash, backup_present, stored_hash, then", [
    pytest.param(None, True, "h", ("missing", False, False), id="no source, a backup: missing (brd test_documents.py:96)"),
    pytest.param(None, False, "h", ("lost", False, False), id="no source, no backup: lost (brd test_documents.py:99)"),
    pytest.param("h", True, "h", ("ok", False, False), id="same hash and a backup: ok, nothing written (brd test_documents.py:86)"),
    pytest.param("h", False, "h", ("updated", True, False),
                 id="same hash, no backup: the backup rewritten, the hash kept (brd test_documents.py:104)"),
    pytest.param("n", True, "h", ("updated", True, True), id="a new hash: the backup and the hash (brd test_documents.py:91)"),
    pytest.param("n", False, "h", ("updated", True, True), id="a new hash and no backup"),
])
def test_sync_step(new_hash, backup_present, stored_hash, then):
    assert sync_step(new_hash, backup_present, stored_hash) == then
```

### Step 1.6: Run them to see them fail

- [ ] Run: `uv run pytest tests/modules/board/application/logic -q`
  Expected: four collection errors, `ModuleNotFoundError: No module named 'unlit.modules.board.application.logic.inside_root'` (and the three others).

### Step 1.7: Logic — implement

- [ ] Create `unlit/modules/board/application/logic/inside_root.py`:

```python
from pathlib import Path

from unlit.modules.board.domain.errors import PathOutsideProject


def require_inside(shown: str, candidate: Path, root: Path) -> None:
    """Nothing when the real path `candidate` is the real path `root` or under it; otherwise `PathOutsideProject` naming
    `shown`, the path as the user typed it or the store holds it, and `root`."""
    if not candidate.is_relative_to(root):
        raise PathOutsideProject(shown, str(root))
```

- [ ] Create `unlit/modules/board/application/logic/document_path.py`:

```python
from pathlib import Path

from unlit.modules.board.application.logic.inside_root import require_inside
from unlit.modules.board.domain.errors import NotMarkdown

_MARKDOWN = ".md"


def document_path(typed: Path, candidate: Path, root: Path) -> tuple[str, str]:
    """The `source_path` (relative to the real `root`, in POSIX form) and the stem of the real path `candidate`, the
    file the user typed as `typed`: `PathOutsideProject` when it is not under `root`, then `NotMarkdown` when its
    suffix, in any case, is not `.md`; both name `typed` as given."""
    require_inside(str(typed), candidate, root)
    if candidate.suffix.lower() != _MARKDOWN:
        raise NotMarkdown(str(typed))
    return candidate.relative_to(root).as_posix(), candidate.stem
```

- [ ] Create `unlit/modules/board/application/logic/document_content.py`:

```python
import hashlib


def content_hash(data: bytes) -> str:
    """The SHA-256 of `data`, in lowercase hex."""
    return hashlib.sha256(data).hexdigest()


def decoded(data: bytes) -> str:
    """`data` read as UTF-8, each invalid sequence replaced by U+FFFD."""
    return data.decode("utf-8", errors="replace")
```

- [ ] Create `unlit/modules/board/application/logic/sync_step.py`:

```python
def sync_step(new_hash: str | None, backup_present: bool, stored_hash: str) -> tuple[str, bool, bool]:
    """What syncing a document does, from the hash of its source (`None` when the source is no file), whether its backup
    is present, and the hash stored: its state, whether to rewrite the backup from the source, and whether to store the
    new hash. No source reads `missing` with a backup and `lost` without; a source with the stored hash and a backup
    reads `ok`; any other source reads `updated`, rewrites the backup, and stores its hash when it differs."""
    if new_hash is None:
        return ("missing" if backup_present else "lost"), False, False
    if new_hash == stored_hash and backup_present:
        return "ok", False, False
    return "updated", True, new_hash != stored_hash
```

### Step 1.8: Run them to see them pass

- [ ] Run: `uv run pytest tests/modules/board/application/logic -q`
  Expected: all pass.

### Step 1.9: Adapters — failing tests

- [ ] Run `uv run xarch where` on `unlit/modules/board/adapters/db_document_repo.py`, `local_source_files.py`, `local_document_backups.py` and their tests (unit tier, `tests/modules/board/adapters/`). Adapter tests may not call `.resolve()`; pytest's `tmp_path` is already a real path.
- [ ] Create `tests/modules/board/adapters/test_db_document_repo.py`:

```python
import sqlite3
from dataclasses import replace
from pathlib import Path

import pytest

from unlit.modules.board.adapters.db_card_repo import DbCardRepo
from unlit.modules.board.adapters.db_document_repo import DbDocumentRepo
from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Document, Owner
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
EARLY = "2026-01-01T00:00:00+00:00"
LATER = "2026-12-01T00:00:00+00:00"


def _doc(id: str, source_path: str, stem: str, created_at: str = STAMP) -> Document:
    return Document(id=id, title=f"Title of {stem}", source_path=source_path, stem=stem, content_hash="h", created_at=created_at,
                    updated_at=created_at)


NOTES = _doc("d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0", "docs/notes.md", "notes")
B = _doc("d2d2d2d2-d2d2-4d2d-8d2d-d2d2d2d2d2d2", "docs/b.md", "b")
A = _doc("d3d3d3d3-d3d3-4d3d-8d3d-d3d3d3d3d3d3", "docs/a.md", "a")
OLDEST = _doc("d4d4d4d4-d4d4-4d4d-8d4d-d4d4d4d4d4d4", "docs/z.md", "z", created_at=EARLY)
UMLAUT = _doc("d5d5d5d5-d5d5-4d5d-8d5d-d5d5d5d5d5d5", "docs/ä.md", "ä")
FAR = _doc("dadadada-dada-4ada-8ada-dadadadadada", "docs/notes.md", "notes")
SECOND = "d6d6d6d6-d6d6-4d6d-8d6d-d6d6d6d6d6d6"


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
    return client


@pytest.fixture
def repo(client: SqliteClient) -> DbDocumentRepo:
    return DbDocumentRepo(client)


def test_add_writes_the_entity_of_its_project_and_the_document_row_seen_by_a_plain_connection(repo: DbDocumentRepo, path: Path):
    repo.add(HOME.id, NOTES)
    entity = _plain(path, "SELECT kind, project_id FROM entities WHERE id = ?", NOTES.id)
    row = _plain(path, "SELECT project_id, title, source_path, stem, content_hash, created_at, updated_at FROM documents WHERE id = ?",
                 NOTES.id)
    assert (entity, row) == ([("document", HOME.id)], [(HOME.id, "Title of notes", "docs/notes.md", "notes", "h", STAMP, STAMP)])


def test_in_project_answers_by_created_at_then_source_path_and_only_that_projects(repo: DbDocumentRepo):
    for project_id, document in ((HOME.id, B), (AWAY.id, FAR), (HOME.id, A), (HOME.id, OLDEST)):
        repo.add(project_id, document)
    assert (repo.in_project(HOME.id), repo.in_project(AWAY.id)) == ((OLDEST, A, B), (FAR,))


def test_in_project_of_a_project_with_none_is_empty(repo: DbDocumentRepo):
    assert repo.in_project(HOME.id) == ()


@pytest.mark.parametrize("project_id, source_path, found", [
    pytest.param(HOME.id, "docs/notes.md", NOTES, id="the project's own path"),
    pytest.param(AWAY.id, "docs/notes.md", FAR, id="the same path in another project is that project's"),
    pytest.param(HOME.id, "docs/NOTES.md", None, id="a path is matched exactly, case included"),
    pytest.param(HOME.id, "docs/notes", None, id="never by prefix"),
])
def test_at_path_reads_one_project_only(repo: DbDocumentRepo, project_id, source_path, found):
    repo.add(HOME.id, NOTES)
    repo.add(AWAY.id, FAR)
    assert repo.at_path(project_id, source_path) == found


@pytest.mark.parametrize("project_id, stem, found", [
    pytest.param(HOME.id, "notes", NOTES, id="the same stem"),
    pytest.param(HOME.id, "NOTES", NOTES, id="ascii case is folded, as NOCASE does"),
    pytest.param(AWAY.id, "Notes", FAR, id="another project's stem is that project's"),
    pytest.param(HOME.id, "ä", UMLAUT, id="a non-ascii stem as it is"),
    pytest.param(HOME.id, "Ä", None, id="non-ascii case is not folded"),
    pytest.param(HOME.id, "note", None, id="never by prefix"),
])
def test_named_matches_the_stem_without_regard_to_ascii_case_in_one_project(repo: DbDocumentRepo, project_id, stem, found):
    repo.add(HOME.id, NOTES)
    repo.add(HOME.id, UMLAUT)
    repo.add(AWAY.id, FAR)
    assert repo.named(project_id, stem) == found


@pytest.mark.parametrize("second", [
    pytest.param(_doc(SECOND, "docs/notes.md", "other"), id="the same path (brd test_project_scope.py:84)"),
    pytest.param(_doc(SECOND, "other/Notes.md", "Notes"), id="a stem equal under NOCASE"),
])
def test_a_second_document_with_the_same_path_or_stem_raises_and_stores_nothing(repo: DbDocumentRepo, path: Path, second):
    repo.add(HOME.id, NOTES)
    with pytest.raises(sqlite3.IntegrityError):
        repo.add(HOME.id, second)
    assert (_plain(path, "SELECT id FROM entities WHERE kind = 'document'"), repo.in_project(HOME.id)) == ([(NOTES.id,)], (NOTES,))


def test_the_same_path_and_stem_in_another_project_are_stored(repo: DbDocumentRepo):
    repo.add(HOME.id, NOTES)
    repo.add(AWAY.id, FAR)
    assert (repo.in_project(HOME.id), repo.in_project(AWAY.id)) == ((NOTES,), (FAR,))


def test_revise_stores_the_hash_and_updated_at_of_that_document_only(repo: DbDocumentRepo):
    repo.add(HOME.id, NOTES)
    repo.add(HOME.id, A)
    repo.revise(NOTES.id, "n", LATER)
    assert repo.in_project(HOME.id) == (A, replace(NOTES, content_hash="n", updated_at=LATER))


def test_the_card_graph_and_owner_see_an_added_document(repo: DbDocumentRepo, client: SqliteClient):
    repo.add(HOME.id, NOTES)
    cards = DbCardRepo(client)
    assert (cards.graph()[NOTES.id], cards.owner(NOTES.id)) == (
        Node(kind="document", title="Title of notes", owner=HOME, status=None), HOME)
```

- [ ] Create `tests/modules/board/adapters/test_local_source_files.py`:

```python
from pathlib import Path

import pytest

from unlit.modules.board.adapters.local_source_files import LocalSourceFiles
from unlit.platform.files import LocalFiles


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "real.md").write_bytes(b"# Real\n")
    (tmp_path / "docs" / "link.md").symlink_to(tmp_path / "docs" / "real.md")
    (tmp_path / "dir.md").mkdir()
    return tmp_path


def _sources() -> LocalSourceFiles:
    return LocalSourceFiles(LocalFiles())


@pytest.mark.parametrize("path, then", [
    pytest.param(Path("docs/real.md"), Path("docs/real.md"), id="a relative path is joined to the base"),
    pytest.param(Path("docs/link.md"), Path("docs/real.md"), id="a symlink is followed"),
    pytest.param(Path("docs/../docs/real.md"), Path("docs/real.md"), id="dot-dot is collapsed"),
    pytest.param(Path("docs/ghost/a.md"), Path("docs/ghost/a.md"), id="a missing tail is kept"),
    pytest.param(Path(), Path(), id="an empty path is the base itself"),
])
def test_real_joins_follows_symlinks_and_collapses_dot_dot(tree: Path, path, then):
    assert _sources().real(tree, path) == tree / then


def test_real_of_an_absolute_path_ignores_the_base(tree: Path):
    assert _sources().real(tree / "docs", tree / "dir.md") == tree / "dir.md"


@pytest.mark.parametrize("path, then", [
    pytest.param(Path("docs/real.md"), b"# Real\n", id="the bytes of a file"),
    pytest.param(Path("docs/link.md"), b"# Real\n", id="through a symlink"),
    pytest.param(Path("ghost.md"), None, id="an absent file"),
    pytest.param(Path("dir.md"), None, id="a folder named .md is no file"),
])
def test_read_answers_the_bytes_of_a_regular_file_only(tree: Path, path, then):
    assert _sources().read(tree, path) == then
```

- [ ] Create `tests/modules/board/adapters/test_local_document_backups.py`:

```python
from pathlib import Path

import pytest

from unlit.modules.board.adapters.local_document_backups import LocalDocumentBackups
from unlit.platform.files import LocalFiles

D1 = "d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0"


def _backups(folder: Path) -> LocalDocumentBackups:
    return LocalDocumentBackups(LocalFiles(), folder)


def _names(folder: Path) -> list[str]:
    return sorted(path.name for path in folder.iterdir())


def test_a_written_backup_is_its_bytes_in_its_file_its_folder_created_no_tmp_left(tmp_path: Path):
    folder = tmp_path / "data" / "docs"
    backups = _backups(folder)
    backups.write(D1, b"ok \xff\xfe")
    assert (backups.read(D1), (folder / f"{D1}.md").read_bytes(), _names(folder)) == (b"ok \xff\xfe", b"ok \xff\xfe", [f"{D1}.md"])


def test_a_second_write_replaces_the_backup(tmp_path: Path):
    backups = _backups(tmp_path / "docs")
    backups.write(D1, b"one")
    backups.write(D1, b"two")
    assert (backups.read(D1), _names(tmp_path / "docs")) == (b"two", [f"{D1}.md"])


def test_an_absent_backup_reads_none(tmp_path: Path):
    assert _backups(tmp_path / "docs").read(D1) is None


def test_a_write_into_a_folder_that_is_a_file_raises_and_leaves_nothing(tmp_path: Path):
    (tmp_path / "docs").write_text("x", encoding="utf-8")
    with pytest.raises(FileExistsError):
        _backups(tmp_path / "docs").write(D1, b"x")
    assert _names(tmp_path) == ["docs"]


def test_a_write_that_cannot_replace_its_target_raises_and_leaves_no_tmp(tmp_path: Path):
    (tmp_path / "docs" / f"{D1}.md").mkdir(parents=True)
    with pytest.raises(IsADirectoryError):
        _backups(tmp_path / "docs").write(D1, b"x")
    assert _names(tmp_path / "docs") == [f"{D1}.md"]
```

- [ ] In `tests/modules/board/adapters/test_projects_current_project.py`, replace the `projects.contract` import line and the `HOME`/`_Answering` definitions with:

```python
from unlit.modules.projects.contract import (
    FindCurrentProject,
    FindCurrentProjectResult,
    Found,
    Listed,
    ListProjects,
    ListProjectsResult,
    NothingAbove,
    Project,
)

HOME = Project(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", name="home", root_path="/r/home", created_at="2026-01-02T03:04:05+00:00")
AWAY = Project(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away", root_path="/r/away/../away", created_at="2026-01-02T03:04:05+00:00")


class _Answering:
    def __init__(self, result: FindCurrentProjectResult, listed: tuple[Project, ...] = ()) -> None:
        self.result = result
        self.listed = listed
        self.asked: list[FindCurrentProject] = []

    def find_current(self, cmd: FindCurrentProject) -> FindCurrentProjectResult:
        self.asked.append(cmd)
        return self.result

    def list_projects(self, cmd: ListProjects) -> ListProjectsResult:
        return Listed(self.listed)
```

  and append:

```python
@pytest.mark.parametrize("project_id, root", [
    pytest.param(HOME.id, Path("/r/home"), id="the stored root of that project"),
    pytest.param(AWAY.id, Path("/r/away/../away"), id="as stored, not made real"),
])
def test_the_root_is_the_stored_root_of_that_registered_project(project_id, root):
    assert ProjectsCurrentProject(_Answering(NothingAbove("/x"), (HOME, AWAY))).root(project_id) == root


def test_the_root_of_an_id_no_registered_project_has_raises_lookup_error():
    with pytest.raises(LookupError):
        ProjectsCurrentProject(_Answering(NothingAbove("/x"), (HOME,))).root(AWAY.id)
```

### Step 1.10: Run them to see them fail

- [ ] Run: `uv run pytest tests/modules/board/adapters -q`
  Expected: three collection errors (`ModuleNotFoundError` for `db_document_repo`, `local_source_files`, `local_document_backups`) and three failures in `test_projects_current_project.py` (`AttributeError: 'ProjectsCurrentProject' object has no attribute 'root'`).

### Step 1.11: Ports, platform and adapters — implement

- [ ] Create `unlit/modules/board/application/ports/document_repo.py`:

```python
from typing import Protocol

from unlit.modules.board.domain.published import Document


class DocumentRepo(Protocol):
    def add(self, project_id: str, document: Document) -> None:
        """Store `document` as an entity of the project whose id is `project_id`, the entity and the document in one
        atomic step; a second document of that project with the same `source_path`, or with a `stem` equal without
        regard to ASCII case, is refused: nothing is stored and it raises."""
        ...

    def in_project(self, project_id: str) -> tuple[Document, ...]:
        """The documents of the project whose id is `project_id`, by `created_at`, then by `source_path`; `()` when
        there are none. Reads only."""
        ...

    def at_path(self, project_id: str, source_path: str) -> Document | None:
        """The document of the project whose id is `project_id` whose `source_path` is exactly `source_path`; `None`
        when there is none. Reads only."""
        ...

    def named(self, project_id: str, stem: str) -> Document | None:
        """The document of the project whose id is `project_id` whose stem equals `stem` without regard to ASCII case
        (`Notes` is `notes`, `Ä` is not `ä`); `None` when there is none. Reads only."""
        ...

    def revise(self, document_id: str, content_hash: str, updated_at: str) -> None:
        """Store `content_hash` and `updated_at` for the document whose id is `document_id`, in one statement."""
        ...
```

- [ ] Create `unlit/modules/board/application/ports/source_files.py`:

```python
from pathlib import Path
from typing import Protocol


class SourceFiles(Protocol):
    def real(self, base: Path, path: Path) -> Path:
        """`path` joined to the folder `base` (an absolute `path` stands alone), made absolute, its symlinks followed and
        its `..` collapsed; a tail that does not exist is kept as it is. Reads only."""
        ...

    def read(self, base: Path, path: Path) -> bytes | None:
        """The bytes of the regular file at `path` joined to `base`, symlinks followed; `None` when there is no file
        there or it is not a regular file (a folder). Reads only."""
        ...
```

- [ ] Create `unlit/modules/board/application/ports/document_backups.py`:

```python
from typing import Protocol


class DocumentBackups(Protocol):
    def read(self, document_id: str) -> bytes | None:
        """The bytes of the backup kept for the document whose id is `document_id`; `None` when there is none. Reads
        only."""
        ...

    def write(self, document_id: str, data: bytes) -> None:
        """Make `data` the backup of the document whose id is `document_id`, in one step: the old backup or the new one
        is there, never part of one; a failure raises and leaves no partial file."""
        ...
```

- [ ] In `unlit/modules/board/application/ports/current_project.py`, append to the class:

```python
    def root(self, project_id: str) -> Path:
        """The root folder of the registered project whose id is `project_id`, as it was stored, not made real;
        `LookupError` when no registered project has that id. Reads only."""
        ...
```

- [ ] In `unlit/platform/files.py`, replace the imports with:

```python
import os
import shutil
import tempfile
from pathlib import Path
```

  and append to `LocalFiles`:

```python
    def read_bytes(self, path: Path) -> bytes | None:
        """The bytes of the regular file at `path`, symlinks followed; `None` when there is none or it is no regular
        file."""
        if not path.is_file():
            return None
        try:
            return path.read_bytes()
        except FileNotFoundError:
            return None

    def write_atomic(self, path: Path, data: bytes) -> None:
        """Replace the file at `path` with `data` in one step, its folder created when missing: the bytes go to a new
        `.tmp` file in that folder, which then replaces `path`; on any failure the `.tmp` file is removed and the error
        raised."""
        path.parent.mkdir(parents=True, exist_ok=True)
        handle, temporary = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
        try:
            with os.fdopen(handle, "wb") as stream:
                stream.write(data)
            os.replace(temporary, path)
        except BaseException:
            Path(temporary).unlink(missing_ok=True)
            raise

    def real_path(self, path: Path) -> Path:
        """`path` made absolute, its symlinks followed and its `..` collapsed; a tail that does not exist is kept."""
        return path.resolve()
```

- [ ] Create `unlit/modules/board/adapters/db_document_repo.py`:

```python
from unlit.modules.board.domain.published import Document
from unlit.platform.sql.client import SqliteClient

_COLUMNS = "id, title, source_path, stem, content_hash, created_at, updated_at"


class DbDocumentRepo:
    def __init__(self, client: SqliteClient) -> None:
        self._client = client

    def add(self, project_id: str, document: Document) -> None:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                connection.execute("INSERT INTO entities (id, kind, project_id) VALUES (?, 'document', ?)", (document.id, project_id))
                connection.execute(
                    f"INSERT INTO documents (project_id, {_COLUMNS}) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (project_id, document.id, document.title, document.source_path, document.stem, document.content_hash,
                     document.created_at, document.updated_at),
                )
                connection.commit()
            except BaseException:
                connection.rollback()
                raise

    def in_project(self, project_id: str) -> tuple[Document, ...]:
        return self._documents("project_id = ? ORDER BY created_at, source_path", project_id)

    def at_path(self, project_id: str, source_path: str) -> Document | None:
        return next(iter(self._documents("project_id = ? AND source_path = ?", project_id, source_path)), None)

    def named(self, project_id: str, stem: str) -> Document | None:
        return next(iter(self._documents("project_id = ? AND stem = ?", project_id, stem)), None)

    def revise(self, document_id: str, content_hash: str, updated_at: str) -> None:
        with self._client.connect() as connection:
            try:
                connection.execute("UPDATE documents SET content_hash = ?, updated_at = ? WHERE id = ?",
                                   (content_hash, updated_at, document_id))
                connection.commit()
            except BaseException:
                connection.rollback()
                raise

    def _documents(self, where: str, *parameters: str) -> tuple[Document, ...]:
        with self._client.connect() as connection:
            rows = connection.execute(f"SELECT {_COLUMNS} FROM documents WHERE {where}", parameters).fetchall()
        return tuple(_document(row) for row in rows)


def _document(row) -> Document:
    return Document(
        id=row["id"],
        title=row["title"],
        source_path=row["source_path"],
        stem=row["stem"],
        content_hash=row["content_hash"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )
```

  (`stem = ?` compares with the column's own `COLLATE NOCASE`, so `named` folds ASCII case only.)

- [ ] Create `unlit/modules/board/adapters/local_source_files.py`:

```python
from pathlib import Path

from unlit.platform.files import LocalFiles


class LocalSourceFiles:
    def __init__(self, files: LocalFiles) -> None:
        self._files = files

    def real(self, base: Path, path: Path) -> Path:
        return self._files.real_path(base / path)

    def read(self, base: Path, path: Path) -> bytes | None:
        return self._files.read_bytes(base / path)
```

- [ ] Create `unlit/modules/board/adapters/local_document_backups.py`:

```python
from pathlib import Path

from unlit.platform.files import LocalFiles


class LocalDocumentBackups:
    def __init__(self, files: LocalFiles, folder: Path) -> None:
        self._files = files
        self._folder = folder

    def read(self, document_id: str) -> bytes | None:
        return self._files.read_bytes(self._folder / f"{document_id}.md")

    def write(self, document_id: str, data: bytes) -> None:
        self._files.write_atomic(self._folder / f"{document_id}.md", data)
```

- [ ] Replace `unlit/modules/board/adapters/projects_current_project.py` with:

```python
from pathlib import Path
from typing import Protocol

from unlit.modules.board.domain.published import Owner
from unlit.modules.projects.contract import (
    FindCurrentProject,
    FindCurrentProjectResult,
    Found,
    ListProjects,
    ListProjectsResult,
    NothingAbove,
)
from unlit.modules.projects.contract import Listed as ListedProjects


class _Projects(Protocol):
    def find_current(self, cmd: FindCurrentProject) -> FindCurrentProjectResult: ...

    def list_projects(self, cmd: ListProjects) -> ListProjectsResult: ...


class ProjectsCurrentProject:
    def __init__(self, projects: _Projects) -> None:
        self._projects = projects

    def at(self, cwd: Path) -> Owner | None:
        match self._projects.find_current(FindCurrentProject(cwd)):
            case Found(project):
                return Owner(id=project.id, name=project.name)
            case NothingAbove():
                return None

    def root(self, project_id: str) -> Path:
        match self._projects.list_projects(ListProjects()):
            case ListedProjects(projects):
                for project in projects:
                    if project.id == project_id:
                        return Path(project.root_path)
        raise LookupError(project_id)
```

### Step 1.12: Run them to see them pass

- [ ] Run: `uv run pytest tests/modules/board/adapters -q`
  Expected: all pass.

### Step 1.13: Fakes, builders and helpers

- [ ] Run `uv run xarch where` on the three new fake files (they live in `tests/fakes/`).
- [ ] Create `tests/fakes/fake_document_repo.py`:

```python
from collections.abc import Iterable
from dataclasses import replace

from tests.fakes.fake_card_repo import FakeCardRepo
from unlit.modules.board.domain.published import Document


class FakeDocumentRepo:
    def __init__(self, cards: FakeCardRepo, documents: Iterable[tuple[str, Document]] = ()) -> None:
        self._cards = cards
        self._documents: dict[str, tuple[str, Document]] = {}
        for project_id, document in documents:
            self.add(project_id, document)

    def add(self, project_id: str, document: Document) -> None:
        if self.at_path(project_id, document.source_path) is not None or self.named(project_id, document.stem) is not None:
            raise ValueError(f"document {document.id} repeats a path or a stem of project {project_id}")
        self._documents[document.id] = (project_id, document)
        self._cards.hold(project_id, document.id, "document", document.title, None)

    def in_project(self, project_id: str) -> tuple[Document, ...]:
        mine = (document for owner_id, document in self._documents.values() if owner_id == project_id)
        return tuple(sorted(mine, key=lambda document: (document.created_at, document.source_path)))

    def at_path(self, project_id: str, source_path: str) -> Document | None:
        return next((document for document in self.in_project(project_id) if document.source_path == source_path), None)

    def named(self, project_id: str, stem: str) -> Document | None:
        return next((document for document in self.in_project(project_id) if _folded(document.stem) == _folded(stem)), None)

    def revise(self, document_id: str, content_hash: str, updated_at: str) -> None:
        project_id, document = self._documents[document_id]
        self._documents[document_id] = (project_id, replace(document, content_hash=content_hash, updated_at=updated_at))


def _folded(text: str) -> str:
    return "".join(chr(ord(letter) + 32) if "A" <= letter <= "Z" else letter for letter in text)
```

- [ ] Create `tests/fakes/fake_source_files.py`:

```python
from collections.abc import Mapping
from pathlib import Path


class FakeSourceFiles:
    def __init__(self, files: Mapping[Path, bytes] = {}, links: Mapping[Path, Path] = {}) -> None:
        self.files = dict(files)
        self._links = dict(links)

    def real(self, base: Path, path: Path) -> Path:
        return self._followed(base / path)

    def read(self, base: Path, path: Path) -> bytes | None:
        return self.files.get(self.real(base, path))

    def _followed(self, path: Path) -> Path:
        real = Path(path.anchor)
        for part in path.parts[1:]:
            real = real.parent if part == ".." else real / part
            if real in self._links:
                real = self._followed(self._links[real])
        return real
```

  (Every path the tests give is absolute; `links` maps an absolute link path to its absolute target.)

- [ ] Create `tests/fakes/fake_document_backups.py`:

```python
from collections.abc import Mapping


class FakeDocumentBackups:
    def __init__(self, backups: Mapping[str, bytes] = {}) -> None:
        self.stored = dict(backups)

    def read(self, document_id: str) -> bytes | None:
        return self.stored.get(document_id)

    def write(self, document_id: str, data: bytes) -> None:
        self.stored[document_id] = data
```

- [ ] Replace `tests/fakes/fake_current_project.py` with:

```python
from collections.abc import Mapping
from pathlib import Path

from unlit.modules.board.domain.published import Owner


class FakeCurrentProject:
    def __init__(self, owner: Owner | None, roots: Mapping[str, Path] = {}) -> None:
        self._owner = owner
        self._roots = dict(roots)

    def at(self, cwd: Path) -> Owner | None:
        return self._owner

    def root(self, project_id: str) -> Path:
        return self._roots[project_id]
```

- [ ] In `tests/modules/board/builders.py`, replace the first five lines (imports) with:

```python
import hashlib
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from uuid import UUID

from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import (
    BlockedCard,
    Blocker,
    Card,
    CardDetail,
    Comment,
    Document,
    DocumentDetail,
    Issue,
    IssueDetail,
    Owner,
)
```

  after the line `MA_ID = ...` add:

```python
D2_ID = "d2d2d2d2-d2d2-4d2d-8d2d-d2d2d2d2d2d2"
D3_ID = "d3d3d3d3-d3d3-4d3d-8d3d-d3d3d3d3d3d3"
ROOT = Path("/r/home")
AWAY_ROOT = Path("/r/away")
NOTES = b"# Notes\n"
NOTES_HASH = hashlib.sha256(NOTES).hexdigest()
```

  and append:

```python
def a_doc(id: str = D1_ID, source_path: str = "docs/notes.md", title: str | None = None, content_hash: str = NOTES_HASH,
          created_at: str = OLD, updated_at: str | None = None) -> Document:
    stem = PurePosixPath(source_path).stem
    return Document(id=id, title=stem if title is None else title, source_path=source_path, stem=stem, content_hash=content_hash,
                    created_at=created_at, updated_at=created_at if updated_at is None else updated_at)


def a_doc_detail(document: Document, state: str = "ok", content: str | None = "# Notes\n", owner: Owner = HOME) -> DocumentDetail:
    return DocumentDetail(document=document, state=state, content=content, owner=owner)
```

- [ ] Replace `tests/modules/board/application/helpers.py` with:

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
from tests.modules.board.builders import AN_ID, AWAY, AWAY_ROOT, HOME, NOW, ROOT
from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.application.services.card_service import CardService
from unlit.modules.board.application.services.comment_service import CommentService
from unlit.modules.board.application.services.document_service import DocumentService
from unlit.modules.board.application.services.issue_service import IssueService
from unlit.modules.board.domain.published import Card, Comment, Document, Issue, Owner

ROOTS = {HOME.id: ROOT, AWAY.id: AWAY_ROOT}


@dataclass(frozen=True)
class Wired:
    """A controller over fakes, with the fakes a test reads after the call."""

    board: BoardController
    documents: FakeDocumentRepo
    sources: FakeSourceFiles
    backups: FakeDocumentBackups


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
) -> Wired:
    repo = FakeCardRepo(owners, cards, edges, others)
    project, clock, source = FakeCurrentProject(current, roots), FakeClock(now), FakeIdSource(*ids)
    notes = FakeCommentRepo(comments)
    papers, files, kept = FakeDocumentRepo(repo, documents), FakeSourceFiles(sources, links), FakeDocumentBackups(backups)
    issue_service = IssueService(FakeIssueRepo(repo, issues), repo, project, clock, source, notes)
    comment_service = CommentService(notes, repo, project, clock, source, author)
    document_service = DocumentService(papers, files, kept, project, clock, source)
    card_service = CardService(repo, project, clock, source, issue_service, notes)
    return Wired(BoardController(card_service, issue_service, comment_service, document_service), papers, files, kept)


def controller(**given) -> BoardController:
    """The controller of `wired(**given)`, for a test that reads only the `Result`."""
    return wired(**given).board
```

### Step 1.14: Use case — failing tables and plain tests

- [ ] Run `uv run xarch where tests/modules/board/application/test_add_document.py` and `.../test_list_documents.py` (integration tier).
- [ ] Create `tests/modules/board/application/test_add_document.py`:

```python
"""Use case: register a Markdown file inside the current project's root as a document, with a backup of its bytes."""
import hashlib
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller, wired
from tests.modules.board.builders import AN_ID, AWAY, D1_ID, DA_ID, HOME, NOTES, NOTES_HASH, NOW, ROOT, a_doc, a_doc_detail
from unlit.modules.board.contract import (
    AddDocument,
    Ambiguous,
    Catalogued,
    Document,
    Escaped,
    ListDocuments,
    Outside,
    Plain,
    Sourceless,
    Taken,
    Tracked,
)

NEW = str(AN_ID)
STAMP = NOW.isoformat()
ELSEWHERE = Path("/elsewhere/outside.md")
BINARY = b"ok \xff\xfe"
BINARY_HASH = hashlib.sha256(BINARY).hexdigest()
A_AT = {ROOT / "docs" / "a.md": NOTES}
NOTES_AT = {ROOT / "docs" / "notes.md": NOTES}
D1_HOME = ((HOME.id, a_doc()),)


def _new(source_path: str, title: str | None = None, content_hash: str = NOTES_HASH) -> Document:
    return a_doc(NEW, source_path, title, content_hash, STAMP)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"sources": {ROOT / "docs" / "parser-notes.md": NOTES}}, AddDocument(ROOT, Path("docs/parser-notes.md"), None),
                 Tracked(a_doc_detail(_new("docs/parser-notes.md"))), id="registers and backs up (brd test_documents.py:31)"),
    pytest.param({"sources": A_AT}, AddDocument(ROOT / "src", Path("../docs/a.md"), None), Tracked(a_doc_detail(_new("docs/a.md"))),
                 id="from a subdirectory (brd test_cli_docs.py:11)"),
    pytest.param({"sources": A_AT}, AddDocument(ROOT, ROOT / "docs" / "a.md", None), Tracked(a_doc_detail(_new("docs/a.md"))),
                 id="an absolute path inside"),
    pytest.param({"sources": A_AT}, AddDocument(ROOT, Path("docs/a.md"), "Alpha"), Tracked(a_doc_detail(_new("docs/a.md", "Alpha"))),
                 id="a title given (brd test_documents.py:40)"),
    pytest.param({"sources": A_AT}, AddDocument(ROOT, Path("docs/a.md"), ""), Tracked(a_doc_detail(_new("docs/a.md"))),
                 id="an empty title falls back to the stem"),
    pytest.param({"sources": {ROOT / "docs" / "README.MD": NOTES}}, AddDocument(ROOT, Path("docs/README.MD"), None),
                 Tracked(a_doc_detail(_new("docs/README.MD"))), id="an upper-case suffix, stem README"),
    pytest.param({"sources": {ROOT / "docs" / "real.md": NOTES}, "links": {ROOT / "docs" / "link.md": ROOT / "docs" / "real.md"}},
                 AddDocument(ROOT, Path("docs/link.md"), None), Tracked(a_doc_detail(_new("docs/real.md"))),
                 id="a symlink inside to a file inside registers the target"),
    pytest.param({"sources": {ROOT / "docs" / "bin.md": BINARY}}, AddDocument(ROOT, Path("docs/bin.md"), None),
                 Tracked(a_doc_detail(_new("docs/bin.md", content_hash=BINARY_HASH), content="ok ��")),
                 id="non-utf-8 bytes, the hash of the raw bytes (brd test_documents.py:120)"),
    pytest.param({"documents": ((HOME.id, a_doc(source_path="docs/ä.md")),), "sources": {ROOT / "docs" / "Ä.md": NOTES}},
                 AddDocument(ROOT, Path("docs/Ä.md"), None), Tracked(a_doc_detail(_new("docs/Ä.md"))),
                 id="a stem differing only by non-ascii case is another name"),
    pytest.param({"documents": ((AWAY.id, a_doc(DA_ID)),), "sources": NOTES_AT}, AddDocument(ROOT, Path("docs/notes.md"), None),
                 Tracked(a_doc_detail(_new("docs/notes.md"))),
                 id="another project's path and stem do not count (brd test_project_scope.py:672)"),
    pytest.param({"current": None}, AddDocument(Path("/elsewhere"), Path("a.md"), None), Outside("/elsewhere"),
                 id="outside every project"),
    pytest.param({"sources": {ELSEWHERE: NOTES}}, AddDocument(ROOT, ELSEWHERE, None), Escaped("/elsewhere/outside.md", "/r/home"),
                 id="outside the root (brd test_documents.py:46)"),
    pytest.param({"sources": {Path("/r/outside.md"): NOTES}}, AddDocument(ROOT, Path("docs/../../outside.md"), None),
                 Escaped("docs/../../outside.md", "/r/home"), id="dot-dot out of the root, named as typed"),
    pytest.param({"sources": {Path("/r/x.md"): NOTES}}, AddDocument(ROOT / "src", Path("../../x.md"), None),
                 Escaped("../../x.md", "/r/home"), id="dot-dot out from a subdirectory"),
    pytest.param({"sources": {ELSEWHERE: NOTES}, "links": {ROOT / "docs" / "link.md": ELSEWHERE}},
                 AddDocument(ROOT, Path("docs/link.md"), None), Escaped("docs/link.md", "/r/home"),
                 id="a symlink inside to a file outside (brd test_documents.py:55)"),
    pytest.param({"sources": {ROOT / "notes.txt": NOTES}}, AddDocument(ROOT, Path("notes.txt"), None), Plain("notes.txt"),
                 id="not markdown (brd test_cli_docs.py:27)"),
    pytest.param({"sources": {ROOT / "README": NOTES}}, AddDocument(ROOT, Path("README"), None), Plain("README"), id="no suffix"),
    pytest.param({}, AddDocument(ROOT, Path("ghost.md"), None), Sourceless("ghost.md"), id="an absent file"),
    pytest.param({"documents": D1_HOME, "sources": NOTES_AT}, AddDocument(ROOT, Path("docs/notes.md"), None),
                 Taken("docs/notes.md", D1_ID), id="same path, checked before the stem (brd test_documents.py:70)"),
    pytest.param({"documents": D1_HOME, "sources": {ROOT / "other" / "Notes.md": NOTES}}, AddDocument(ROOT, Path("other/Notes.md"), None),
                 Ambiguous("Notes", "docs/notes.md"), id="same stem in another ascii case"),
    pytest.param({"documents": D1_HOME, "sources": {ROOT / "docs" / "notes.txt": NOTES}}, AddDocument(ROOT, Path("docs/notes.txt"), None),
                 Plain("docs/notes.txt"), id="the path rules before uniqueness"),
    pytest.param({"documents": D1_HOME}, AddDocument(ROOT, Path("other/notes.md"), None), Sourceless("other/notes.md"),
                 id="an absent file before uniqueness"),
])
def test_add_document(given, when, then):
    assert controller(**given).add_document(when) == then


def test_an_added_document_is_backed_up_and_listed():
    wiring = wired(sources=A_AT)
    wiring.board.add_document(AddDocument(ROOT, Path("docs/a.md"), None))
    assert (wiring.backups.stored, wiring.board.list_documents(ListDocuments(ROOT, False))) == (
        {NEW: NOTES}, Catalogued((a_doc_detail(_new("docs/a.md")),)))


@pytest.mark.parametrize("given, when, kept", [
    pytest.param({"sources": {ELSEWHERE: NOTES}}, AddDocument(ROOT, ELSEWHERE, None), (), id="outside the root"),
    pytest.param({"sources": {ROOT / "notes.txt": NOTES}}, AddDocument(ROOT, Path("notes.txt"), None), (), id="not markdown"),
    pytest.param({}, AddDocument(ROOT, Path("ghost.md"), None), (), id="an absent file"),
    pytest.param({"documents": D1_HOME, "sources": NOTES_AT}, AddDocument(ROOT, Path("docs/notes.md"), None), (a_doc(),),
                 id="same path"),
    pytest.param({"documents": D1_HOME, "sources": {ROOT / "other" / "Notes.md": NOTES}}, AddDocument(ROOT, Path("other/Notes.md"), None),
                 (a_doc(),), id="same stem"),
])
def test_a_refused_add_stores_no_document_and_no_backup(given, when, kept):
    wiring = wired(**given)
    wiring.board.add_document(when)
    assert (wiring.documents.in_project(HOME.id), wiring.backups.stored) == (kept, {})
```

- [ ] Create `tests/modules/board/application/test_list_documents.py`:

```python
"""Use case: list the current project's documents, each synced with its source first."""
import hashlib
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller, wired
from tests.modules.board.builders import (
    AWAY,
    D1_ID,
    D2_ID,
    D3_ID,
    DA_ID,
    HOME,
    LATER,
    NOTES,
    NOW,
    ROOT,
    a_doc,
    a_doc_detail,
)
from unlit.modules.board.contract import Catalogued, Escaped, ListDocuments, Outside

STAMP = NOW.isoformat()
CHANGED = b"# New\n"
CHANGED_HASH = hashlib.sha256(CHANGED).hexdigest()
OLD_BYTES = b"# Old\n"
NOTES_PATH = ROOT / "docs" / "notes.md"
NOTES_AT = {NOTES_PATH: NOTES}
KEPT = {D1_ID: NOTES}
D1_HOME = ((HOME.id, a_doc()),)
A = a_doc(D1_ID, "docs/a.md")
B = a_doc(D2_ID, "docs/b.md")
LATE_A = a_doc(D1_ID, "docs/a.md", created_at=LATER)
BOTH_AT = {ROOT / "docs" / "a.md": NOTES, ROOT / "docs" / "b.md": NOTES}
BOTH_KEPT = {D1_ID: NOTES, D2_ID: NOTES}
TWO = a_doc(D2_ID, "docs/two.md")
THREE = a_doc(D3_ID, "docs/three.md")
TRIO = ((HOME.id, a_doc()), (HOME.id, TWO), (HOME.id, THREE))
REVISED = a_doc(content_hash=CHANGED_HASH, updated_at=STAMP)
ESCAPING = ((HOME.id, a_doc(source_path="../outside.md")),)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"documents": ((HOME.id, B), (HOME.id, A)), "sources": BOTH_AT, "backups": BOTH_KEPT}, ListDocuments(ROOT, False),
                 Catalogued((a_doc_detail(A), a_doc_detail(B))), id="same created_at: by source_path (brd test_cli_docs.py:33)"),
    pytest.param({"documents": ((HOME.id, LATE_A), (HOME.id, B)), "sources": BOTH_AT, "backups": BOTH_KEPT}, ListDocuments(ROOT, False),
                 Catalogued((a_doc_detail(B), a_doc_detail(LATE_A))), id="by created_at first"),
    pytest.param({"documents": D1_HOME, "sources": NOTES_AT, "backups": KEPT}, ListDocuments(ROOT, False),
                 Catalogued((a_doc_detail(a_doc()),)), id="ok, updated_at unchanged (brd test_documents.py:86)"),
    pytest.param({"documents": D1_HOME, "sources": {NOTES_PATH: CHANGED}, "backups": KEPT}, ListDocuments(ROOT, False),
                 Catalogued((a_doc_detail(REVISED, "updated", "# New\n"),)),
                 id="updated on change, the new hash and time (brd test_documents.py:91)"),
    pytest.param({"documents": D1_HOME, "sources": NOTES_AT}, ListDocuments(ROOT, False),
                 Catalogued((a_doc_detail(a_doc(), "updated"),)),
                 id="updated when only the backup is gone, updated_at unchanged (brd test_documents.py:104)"),
    pytest.param({"documents": D1_HOME, "backups": {D1_ID: OLD_BYTES}}, ListDocuments(ROOT, False),
                 Catalogued((a_doc_detail(a_doc(), "missing", "# Old\n"),)), id="missing: the backup's text (brd test_documents.py:96)"),
    pytest.param({"documents": D1_HOME}, ListDocuments(ROOT, False), Catalogued((a_doc_detail(a_doc(), "lost", None),)),
                 id="lost: no content (brd test_documents.py:99)"),
    pytest.param({"documents": TRIO, "sources": NOTES_AT, "backups": {D1_ID: NOTES, D2_ID: OLD_BYTES}}, ListDocuments(ROOT, True),
                 Catalogued((a_doc_detail(THREE, "lost", None), a_doc_detail(TWO, "missing", "# Old\n"))),
                 id="missing only keeps the missing and the lost (brd test_cli_docs.py:40)"),
    pytest.param({"documents": D1_HOME, "sources": NOTES_AT, "backups": KEPT}, ListDocuments(ROOT, True), Catalogued(()),
                 id="missing only, none gone"),
    pytest.param({}, ListDocuments(ROOT, False), Catalogued(()), id="no documents"),
    pytest.param({"documents": ((HOME.id, a_doc()), (AWAY.id, a_doc(DA_ID))), "sources": {NOTES_PATH: CHANGED},
                  "backups": {D1_ID: NOTES, DA_ID: NOTES}}, ListDocuments(ROOT, False),
                 Catalogued((a_doc_detail(REVISED, "updated", "# New\n"),)), id="only this project's (brd test_project_scope.py:660)"),
    pytest.param({"current": None}, ListDocuments(Path("/elsewhere"), False), Outside("/elsewhere"), id="outside every project"),
    pytest.param({"documents": ESCAPING, "sources": {Path("/r/outside.md"): CHANGED}, "backups": KEPT}, ListDocuments(ROOT, False),
                 Escaped("../outside.md", "/r/home"), id="a stored path escaping the root (brd test_documents.py:236)"),
    pytest.param({"documents": ((HOME.id, a_doc(source_path="docs/../../outside.md")),)}, ListDocuments(ROOT, False),
                 Escaped("docs/../../outside.md", "/r/home"), id="a stored path climbing out through docs"),
])
def test_list_documents(given, when, then):
    assert controller(**given).list_documents(when) == then


@pytest.mark.parametrize("given, documents, backups", [
    pytest.param({"documents": D1_HOME, "sources": {NOTES_PATH: CHANGED}, "backups": KEPT}, (REVISED,), {D1_ID: CHANGED},
                 id="a changed source rewrites the backup and stores its hash (brd test_documents.py:91)"),
    pytest.param({"documents": D1_HOME, "sources": NOTES_AT}, (a_doc(),), KEPT, id="a backup gone is written again, the row kept"),
    pytest.param({"documents": D1_HOME, "backups": {D1_ID: OLD_BYTES}}, (a_doc(),), {D1_ID: OLD_BYTES}, id="missing writes nothing"),
    pytest.param({"documents": D1_HOME}, (a_doc(),), {}, id="lost writes nothing"),
    pytest.param({"documents": ESCAPING, "sources": {Path("/r/outside.md"): CHANGED}, "backups": KEPT},
                 (a_doc(source_path="../outside.md"),), KEPT, id="an escaping path leaves its backup (brd test_documents.py:236)"),
])
def test_a_sync_writes_only_what_its_state_calls_for(given, documents, backups):
    wiring = wired(**given)
    wiring.board.list_documents(ListDocuments(ROOT, False))
    assert (wiring.documents.in_project(HOME.id), wiring.backups.stored) == (documents, backups)


def test_another_projects_document_and_backup_are_untouched():
    wiring = wired(documents=((HOME.id, a_doc()), (AWAY.id, a_doc(DA_ID))), sources={NOTES_PATH: CHANGED}, backups={DA_ID: NOTES})
    wiring.board.list_documents(ListDocuments(ROOT, False))
    assert (wiring.documents.in_project(AWAY.id), wiring.backups.stored) == ((a_doc(DA_ID),), {D1_ID: CHANGED, DA_ID: NOTES})


def test_a_refusal_stops_the_sync_and_what_was_synced_before_it_stays():
    wiring = wired(documents=((HOME.id, a_doc()), (HOME.id, a_doc(D2_ID, "../outside.md", created_at=LATER))),
                   sources={NOTES_PATH: CHANGED}, backups=KEPT)
    assert (wiring.board.list_documents(ListDocuments(ROOT, False)), wiring.backups.stored) == (
        Escaped("../outside.md", "/r/home"), {D1_ID: CHANGED})


def test_a_second_list_after_an_update_reads_ok():
    wiring = wired(documents=D1_HOME, sources={NOTES_PATH: CHANGED}, backups=KEPT)
    wiring.board.list_documents(ListDocuments(ROOT, False))
    assert wiring.board.list_documents(ListDocuments(ROOT, False)) == Catalogued((a_doc_detail(REVISED, "ok", "# New\n"),))
```

### Step 1.15: Run them to see them fail

- [ ] Run: `uv run pytest tests/modules/board/application -q`
  Expected: every use-case test module fails at collection with `ModuleNotFoundError: No module named 'unlit.modules.board.application.services.document_service'` (the helpers import it).

### Step 1.16: Service — implement

- [ ] Run `uv run xarch where unlit/modules/board/application/services/document_service.py`.
- [ ] Create `unlit/modules/board/application/services/document_service.py`:

```python
from dataclasses import replace
from pathlib import Path

from unlit.kernel.identifiers import IdSource
from unlit.kernel.time import Clock
from unlit.modules.board.application.logic.document_content import content_hash, decoded
from unlit.modules.board.application.logic.document_path import document_path
from unlit.modules.board.application.logic.inside_root import require_inside
from unlit.modules.board.application.logic.required_project import required_project
from unlit.modules.board.application.logic.sync_step import sync_step
from unlit.modules.board.application.ports.current_project import CurrentProject
from unlit.modules.board.application.ports.document_backups import DocumentBackups
from unlit.modules.board.application.ports.document_repo import DocumentRepo
from unlit.modules.board.application.ports.source_files import SourceFiles
from unlit.modules.board.domain.errors import DuplicatePath, DuplicateStem, SourceNotFound
from unlit.modules.board.domain.published import Document, DocumentDetail, Owner

_GONE = ("missing", "lost")


class DocumentService:
    def __init__(self, documents: DocumentRepo, sources: SourceFiles, backups: DocumentBackups, current: CurrentProject,
                 clock: Clock, ids: IdSource) -> None:
        self._documents = documents
        self._sources = sources
        self._backups = backups
        self._current = current
        self._clock = clock
        self._ids = ids

    def add(self, cwd: Path, path: Path, title: str | None) -> DocumentDetail:
        project = self._project(cwd)
        root = self._root(project)
        source_path, stem = document_path(path, self._sources.real(cwd, path), root)
        data = self._sources.read(root, Path(source_path))
        if data is None:
            raise SourceNotFound(str(path))
        taken = self._documents.at_path(project.id, source_path)
        if taken is not None:
            raise DuplicatePath(source_path, taken.id)
        namesake = self._documents.named(project.id, stem)
        if namesake is not None:
            raise DuplicateStem(stem, namesake.source_path)
        now = self._clock.now().isoformat()
        document = Document(id=str(self._ids.new()), title=title or stem, source_path=source_path, stem=stem,
                            content_hash=content_hash(data), created_at=now, updated_at=now)
        self._backups.write(document.id, data)
        self._documents.add(project.id, document)
        return DocumentDetail(document=document, state="ok", content=decoded(data), owner=project)

    def list_documents(self, cwd: Path, missing: bool) -> tuple[DocumentDetail, ...]:
        synced = self.sync_all(self._project(cwd))
        return tuple(detail for detail in synced if detail.state in _GONE) if missing else synced

    def sync_all(self, owner: Owner) -> tuple[DocumentDetail, ...]:
        root = self._root(owner)
        return tuple(self._sync(document, owner, root) for document in self._documents.in_project(owner.id))

    def _project(self, cwd: Path) -> Owner:
        return required_project(str(cwd), self._current.at(cwd))

    def _root(self, owner: Owner) -> Path:
        return self._sources.real(self._current.root(owner.id), Path())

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
        return DocumentDetail(document=document, state=state, content=None if text is None else decoded(text), owner=owner)
```

  (`rewrite` and `store` are only ever true when the source was read, so `data` and `new_hash` are not `None` there.)

### Step 1.17: Contract — implement

- [ ] Append to `unlit/modules/board/contract/commands.py`:

```python
@dataclass(frozen=True)
class AddDocument:
    cwd: Path
    path: Path
    title: str | None


@dataclass(frozen=True)
class ListDocuments:
    cwd: Path
    missing: bool
```

- [ ] In `unlit/modules/board/contract/results.py`, replace the import line with:

```python
from unlit.modules.board.domain.published import CardDetail, CardTree, Comment, DocumentDetail, IssueDetail, Owner
```

  add after the `Overseas` class (before the unions):

```python
@dataclass(frozen=True)
class Tracked:
    detail: DocumentDetail


@dataclass(frozen=True)
class Catalogued:
    details: tuple[DocumentDetail, ...]


@dataclass(frozen=True)
class Escaped:
    path: str
    root: str


@dataclass(frozen=True)
class Plain:
    path: str


@dataclass(frozen=True)
class Sourceless:
    path: str


@dataclass(frozen=True)
class Taken:
    source_path: str
    document_id: str


@dataclass(frozen=True)
class Ambiguous:
    stem: str
    source_path: str
```

  and append after the last union:

```python
AddDocumentResult = Tracked | Outside | Escaped | Plain | Sourceless | Taken | Ambiguous
ListDocumentsResult = Catalogued | Outside | Escaped
```

- [ ] In `unlit/modules/board/contract/__init__.py`: add `AddDocument` and `ListDocuments` to the `contract.commands` import; add `AddDocumentResult`, `Ambiguous`, `Catalogued`, `Escaped`, `ListDocumentsResult`, `Plain`, `Sourceless`, `Taken`, `Tracked` to the `contract.results` import; replace the `domain.published` import line with:

```python
from unlit.modules.board.domain.published import (
    BlockedCard,
    Blocker,
    Card,
    CardDetail,
    CardTree,
    Comment,
    Document,
    DocumentDetail,
    Issue,
    IssueDetail,
    Owner,
)
```

  and add to `__all__` (after `"DeleteComment",`, after `"Overseas",`, after `"DeleteCommentResult",` and after `"Comment",` respectively):

```python
    "AddDocument",
    "ListDocuments",
```
```python
    "Tracked",
    "Catalogued",
    "Escaped",
    "Plain",
    "Sourceless",
    "Taken",
    "Ambiguous",
```
```python
    "AddDocumentResult",
    "ListDocumentsResult",
```
```python
    "Document",
    "DocumentDetail",
```

- [ ] Run: `uv run ruff check --fix unlit/modules/board/contract`

### Step 1.18: Controller — implement

- [ ] In `unlit/modules/board/application/controller.py`: add the import `from unlit.modules.board.application.services.document_service import DocumentService`; add `AddDocument`, `AddDocumentResult`, `Ambiguous`, `Catalogued`, `Escaped`, `ListDocuments`, `ListDocumentsResult`, `Plain`, `Sourceless`, `Taken`, `Tracked` to the `contract` import; add `DuplicatePath`, `DuplicateStem`, `NotMarkdown`, `PathOutsideProject`, `SourceNotFound` to the `domain.errors` import. Replace the constructor with:

```python
    def __init__(self, service: CardService, issues: IssueService, comments: CommentService, documents: DocumentService) -> None:
        self._service = service
        self._issues = issues
        self._comments = comments
        self._documents = documents
```

  and append:

```python
    def add_document(self, cmd: AddDocument) -> AddDocumentResult:
        try:
            detail = self._documents.add(cmd.cwd, cmd.path, cmd.title)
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
        return Tracked(detail)

    def list_documents(self, cmd: ListDocuments) -> ListDocumentsResult:
        try:
            details = self._documents.list_documents(cmd.cwd, cmd.missing)
        except NoCurrentProject as error:
            return Outside(error.start)
        except PathOutsideProject as error:
            return Escaped(error.path, error.root)
        return Catalogued(details)
```

- [ ] Run: `uv run ruff check --fix unlit/modules/board/application/controller.py`

### Step 1.19: Run the use case to see it pass

- [ ] Run: `uv run pytest tests/modules/board -q`
  Expected: all pass (the existing tables too: `controller(**given)` keeps every keyword they pass).

### Step 1.20: CLI rendering — failing tests

- [ ] Run `uv run xarch where unlit/cli/commands/documents.py` and `tests/cli/commands/test_documents.py` (rendering tier).
- [ ] In `tests/cli/conftest.py`, add `from unlit.cli.commands import documents as documents_commands` to the imports and, after `cli.add_typer(comments_commands.app, name="comment")`, add:

```python
        cli.add_typer(documents_commands.app, name="doc")
```

- [ ] Create `tests/cli/commands/test_documents.py`:

```python
import json
import re
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.contract import (
    AddDocument,
    Ambiguous,
    Catalogued,
    Document,
    DocumentDetail,
    Escaped,
    ListDocuments,
    Outside,
    Owner,
    Plain,
    Sourceless,
    Taken,
    Tracked,
)

HOME = Owner(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", name="home")
STAMP = "2026-11-28T20:10:15.123456+00:00"
LATE = "2026-11-29T08:00:00+00:00"
DOC = Document(id="d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0", title="notes", source_path="docs/notes.md", stem="notes", content_hash="h",
               created_at=STAMP, updated_at=STAMP)
OTHER = Document(id="d2d2d2d2-d2d2-4d2d-8d2d-d2d2d2d2d2d2", title="Alpha", source_path="docs/a.md", stem="a", content_hash="h2",
                 created_at=STAMP, updated_at=LATE)
OK = DocumentDetail(DOC, "ok", "# Notes\n", HOME)
GONE = DocumentDetail(OTHER, "missing", "old", HOME)
KEYS = ["id", "kind", "title", "source_path", "source_state", "tags", "created_at", "updated_at"]
SUMMARY = {"id": DOC.id, "kind": "document", "title": "notes", "source_path": "docs/notes.md", "source_state": "ok", "tags": [],
           "created_at": STAMP, "updated_at": STAMP}
GONE_SUMMARY = {"id": OTHER.id, "kind": "document", "title": "Alpha", "source_path": "docs/a.md", "source_state": "missing", "tags": [],
                "created_at": STAMP, "updated_at": LATE}
NOT_ABOVE = "no registered project at or above /r/x; run `unlit init` there"
STEM = "a document named {} is already registered (docs/notes.md); rename one of the files so [[{}]] stays unambiguous"
FLAGS = ["--pretty", "--human"]


def _error(type: str, message: str) -> str:
    return json.dumps({"ok": False, "error": {"type": type, "message": message}}) + "\n"


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


def _board(**answers) -> Mock:
    return Mock(spec=BoardController, **answers)


ADD_REFUSALS = [
    pytest.param(Outside("/r/x"), "ProjectNotFoundError", NOT_ABOVE, id="outside every project"),
    pytest.param(Escaped("/elsewhere/a.md", "/r/home"), "PathOutsideProjectError", "/elsewhere/a.md is outside the project root /r/home",
                 id="outside the root (brd documents.py:103)"),
    pytest.param(Plain("notes.txt"), "NotMarkdownError", "notes.txt is not a .md file", id="not markdown (brd documents.py:103)"),
    pytest.param(Sourceless("ghost.md"), "DocumentSourceNotFoundError", "ghost.md does not exist",
                 id="no such file (brd documents.py:103)"),
    pytest.param(Taken("docs/notes.md", DOC.id), "DuplicatePathError", f"docs/notes.md is already registered as document {DOC.id}",
                 id="same path (brd documents.py:116)"),
    pytest.param(Ambiguous("Notes", "docs/notes.md"), "DuplicateStemError", STEM.format("'Notes'", "Notes"),
                 id="same stem (brd documents.py:116)"),
    pytest.param(Ambiguous("it's", "docs/notes.md"), "DuplicateStemError", STEM.format("\"it's\"", "it's"),
                 id="a stem holding a quote is shown by repr"),
]
LIST_REFUSALS = [
    pytest.param(Outside("/r/x"), "ProjectNotFoundError", NOT_ABOVE, id="outside every project"),
    pytest.param(Escaped("../outside.md", "/r/home"), "PathOutsideProjectError", "../outside.md is outside the project root /r/home",
                 id="a stored path escaping the root (brd documents.py:172)"),
]


def test_an_added_document_is_one_line_of_its_summary_in_order(client):
    shown = client(board=_board(add_document=lambda cmd: Tracked(OK)))(["doc", "add", "docs/notes.md"]).output
    document = json.loads(shown)
    assert (shown.count("\n"), list(document["data"]), document) == (1, KEYS, {"ok": True, "data": SUMMARY})


@pytest.mark.parametrize("result, type, message", ADD_REFUSALS)
def test_add(client, result, type, message):
    assert client(board=_board(add_document=lambda cmd: result))(["doc", "add", "x.md"]).output == _error(type, message)


@pytest.mark.parametrize("flag", FLAGS)
def test_pretty_add_is_the_python_text_of_the_summary(client, flag):
    assert client(board=_board(add_document=lambda cmd: Tracked(OK)))(["doc", "add", "x.md", flag]).output == str(SUMMARY) + "\n"


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, type, message", ADD_REFUSALS)
def test_a_pretty_refused_add_is_one_error_line(client, flag, result, type, message):
    shown = client(board=_board(add_document=lambda cmd: result))(["doc", "add", "x.md", flag]).output
    assert shown == f"Error ({type}): {message}\n"


def test_listed_documents_are_one_line_of_their_summaries_in_order(client):
    shown = client(board=_board(list_documents=lambda cmd: Catalogued((OK, GONE))))(["doc", "list"]).output
    assert (shown.count("\n"), json.loads(shown)) == (1, {"ok": True, "data": [SUMMARY, GONE_SUMMARY]})


def test_no_documents_is_an_empty_list(client):
    assert client(board=_board(list_documents=lambda cmd: Catalogued(())))(["doc", "list"]).output == '{"ok": true, "data": []}\n'


@pytest.mark.parametrize("result, type, message", LIST_REFUSALS)
def test_list(client, result, type, message):
    assert client(board=_board(list_documents=lambda cmd: result))(["doc", "list"]).output == _error(type, message)


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, shown", [
    pytest.param(Catalogued((OK, GONE)), f"{DOC.id}  [ok]  notes  (docs/notes.md)\n{OTHER.id}  [missing]  Alpha  (docs/a.md)",
                 id="one line per document (brd test_pretty.py:36, no tag)"),
    pytest.param(Catalogued(()), "", id="no documents, one empty line"),
])
def test_pretty_list_is_brds_document_lines(client, flag, result, shown):
    assert client(board=_board(list_documents=lambda cmd: result))(["doc", "list", flag]).output == shown + "\n"


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, type, message", LIST_REFUSALS)
def test_a_pretty_refused_list_is_one_error_line(client, flag, result, type, message):
    assert client(board=_board(list_documents=lambda cmd: result))(["doc", "list", flag]).output == f"Error ({type}): {message}\n"


@pytest.mark.parametrize("args, sent", [
    pytest.param(["docs/a.md"], lambda cwd: AddDocument(cwd, Path("docs/a.md"), None), id="a path, no title"),
    pytest.param(["docs/a.md", "--title", "Alpha"], lambda cwd: AddDocument(cwd, Path("docs/a.md"), "Alpha"), id="a title"),
    pytest.param(["x.md", "--title", ""], lambda cwd: AddDocument(cwd, Path("x.md"), ""), id="an empty title is sent as it is"),
    pytest.param(["/abs/x.md"], lambda cwd: AddDocument(cwd, Path("/abs/x.md"), None), id="an absolute path as typed"),
    pytest.param(["../docs/a.md"], lambda cwd: AddDocument(cwd, Path("../docs/a.md"), None), id="dot-dot kept, not resolved"),
    pytest.param(["--human", "docs/a.md"], lambda cwd: AddDocument(cwd, Path("docs/a.md"), None), id="the flag sends the same command"),
])
def test_add_sends_the_resolved_working_directory_and_the_path_as_typed(client, tmp_path: Path, monkeypatch, args, sent):
    monkeypatch.chdir(tmp_path)
    board = _board(add_document=Mock(return_value=Tracked(OK)))
    client(board=board)(["doc", "add", *args])
    assert board.add_document.call_args.args == (sent(tmp_path.resolve()),)


@pytest.mark.parametrize("args, missing", [
    pytest.param([], False, id="every document by default"),
    pytest.param(["--missing"], True, id="only the gone ones"),
])
def test_list_sends_the_resolved_working_directory_and_missing(client, tmp_path: Path, monkeypatch, args, missing):
    monkeypatch.chdir(tmp_path)
    board = _board(list_documents=Mock(return_value=Catalogued(())))
    client(board=board)(["doc", "list", *args])
    assert board.list_documents.call_args.args == (ListDocuments(tmp_path.resolve(), missing),)


@pytest.mark.parametrize("args, text", [
    pytest.param(["doc", "add"], "Missing argument", id="add without a path"),
    pytest.param(["doc", "add", "x.md", "--tag", "t"], "No such option", id="add with a tag, out of scope"),
    pytest.param(["doc", "list", "--tag", "t"], "No such option", id="list with a tag, out of scope"),
])
def test_a_usage_error_does_not_ask_the_controller(client, args, text):
    board = _board()
    result = client(board=board)(args)
    assert (result.exit_code, text in _plain(result.output), board.add_document.called, board.list_documents.called) == (
        2, True, False, False)


def test_the_doc_group_help_names_itself_and_its_commands_in_order(client):
    shown = _plain(client()(["doc", "--help"]).output)
    bare = _plain(client()(["doc"]).output)
    assert ("Register and track markdown documents." in shown, "Register and track markdown documents." in bare,
            shown.index("Register a markdown file as a document") < shown.index("List documents, syncing each backup first.")) == (
        True, True, True)


def test_add_help_explains_its_argument_and_options(client):
    shown = _plain(client()(["doc", "add", "--help"]).output)
    texts = ("Register a markdown file as a document; unlit keeps a backup of it.", "Path to a .md file inside the project.",
             "Title (default: filename stem).", "Human-readable output.")
    flags = ("PATH", "--title", "--pretty", "--human")
    assert ([flag in shown for flag in flags], [text in shown for text in texts]) == ([True] * 4, [True] * 4)


def test_list_help_explains_its_options(client):
    shown = _plain(client()(["doc", "list", "--help"]).output)
    texts = ("List documents, syncing each backup first.", "Only documents whose source file is gone.", "--missing", "--human")
    assert [text in shown for text in texts] == [True] * 4
```

### Step 1.21: Acceptance — failing tests

- [ ] Run `uv run xarch where tests/acceptance/test_documents.py` (acceptance tier).
- [ ] Create `tests/acceptance/test_documents.py`:

```python
import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from uuid import UUID

import pytest

from unlit.bootstrap.settings import Settings

SUMMARY_KEYS = ["id", "kind", "title", "source_path", "source_state", "tags", "created_at", "updated_at"]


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


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _backup(settings: Settings, document_id: str) -> Path:
    return settings.data_dir / "docs" / f"{document_id}.md"


def _backups(settings: Settings) -> list[str]:
    return sorted(path.name for path in (settings.data_dir / "docs").glob("*"))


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
def away(client, tmp_path: Path, monkeypatch, home) -> dict:
    project = _project(client, tmp_path / "away", monkeypatch)
    _write(tmp_path / "away" / "docs" / "notes.md", "far")
    doc = _data(client(["doc", "add", "docs/notes.md"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    return {"project": project, "doc": doc}


@pytest.fixture
def litter(root: Path, tmp_path: Path, home) -> Path:
    _write(root / "notes.txt", "t")
    (root / "dir.md").mkdir()
    outside = _write(tmp_path / "elsewhere" / "outside.md", "o")
    (root / "docs").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "link.md").symlink_to(outside)
    return outside


def test_doc_add_registers_the_file_and_keeps_a_backup_of_its_bytes(client, settings, root, home):
    _write(root / "docs" / "a.md", "x")
    added = _data(client(["doc", "add", "docs/a.md"]))
    assert (list(added), added["kind"], added["title"], added["source_path"], added["source_state"], added["tags"]) == (
        SUMMARY_KEYS, "document", "a", "docs/a.md", "ok", [])
    assert (str(UUID(added["id"], version=4)), datetime.fromisoformat(added["created_at"]).utcoffset(), added["updated_at"]) == (
        added["id"], timedelta(0), added["created_at"])
    listed = [item["id"] for item in _data(client(["doc", "list"]))]
    assert (_backup(settings, added["id"]).read_bytes(), _backups(settings), listed) == (b"x", [f"{added['id']}.md"], [added["id"]])


def test_doc_add_with_a_title(client, root, home):
    _write(root / "docs" / "a.md", "x")
    assert _data(client(["doc", "add", "docs/a.md", "--title", "Alpha"]))["title"] == "Alpha"


def test_doc_add_from_a_subdirectory_registers_the_path_from_the_root(client, root, monkeypatch, home):
    _write(root / "docs" / "a.md", "x")
    (root / "src").mkdir()
    monkeypatch.chdir(root / "src")
    assert _data(client(["doc", "add", "../docs/a.md"]))["source_path"] == "docs/a.md"


@pytest.mark.parametrize("path, type, message", [
    pytest.param("notes.txt", "NotMarkdownError", "notes.txt is not a .md file", id="not markdown (brd test_cli_docs.py:27)"),
    pytest.param("ghost.md", "DocumentSourceNotFoundError", "ghost.md does not exist", id="an absent file"),
    pytest.param("dir.md", "DocumentSourceNotFoundError", "dir.md does not exist", id="a folder named .md is no file"),
])
def test_doc_add_of_what_is_no_markdown_file_is_refused_and_stores_nothing(client, settings, litter, path, type, message):
    assert (_error(client(["doc", "add", path])), _sql(settings, "SELECT id FROM documents"), _backups(settings)) == (
        {"type": type, "message": message}, [], [])


def test_doc_add_outside_the_root_is_refused_naming_the_path_and_the_real_root(client, settings, root, litter):
    paths = (str(litter), "docs/link.md", "../elsewhere/outside.md")
    errors = [_error(client(["doc", "add", path])) for path in paths]
    expected = [{"type": "PathOutsideProjectError", "message": f"{path} is outside the project root {root.resolve()}"} for path in paths]
    assert (errors, _sql(settings, "SELECT id FROM documents"), _backups(settings)) == (expected, [], [])


def test_doc_add_of_a_registered_path_or_stem_is_refused_and_stores_nothing_more(client, settings, root, home):
    _write(root / "docs" / "notes.md", "n")
    _write(root / "other" / "Notes.md", "N")
    first = _data(client(["doc", "add", "docs/notes.md"]))["id"]
    stem = ("a document named 'Notes' is already registered (docs/notes.md); rename one of the files so [[Notes]] stays "
            "unambiguous")
    assert (_error(client(["doc", "add", "docs/notes.md"])), _error(client(["doc", "add", "other/Notes.md"])),
            _sql(settings, "SELECT id FROM documents"), _backups(settings)) == (
        {"type": "DuplicatePathError", "message": f"docs/notes.md is already registered as document {first}"},
        {"type": "DuplicateStemError", "message": stem}, [(first,)], [f"{first}.md"])


def test_doc_list_follows_the_source_updated_ok_missing_then_lost(client, settings, root, home):
    source = _write(root / "docs" / "a.md", "x")
    added = _data(client(["doc", "add", "docs/a.md"]))
    none_gone = _data(client(["doc", "list", "--missing"]))
    source.write_text("y", encoding="utf-8")
    updated = _data(client(["doc", "list"]))[0]
    again = _data(client(["doc", "list"]))[0]
    refreshed = _backup(settings, added["id"]).read_bytes()
    source.unlink()
    missing = [(item["source_state"], item["id"]) for item in _data(client(["doc", "list", "--missing"]))]
    _backup(settings, added["id"]).unlink()
    lost = [item["source_state"] for item in _data(client(["doc", "list"]))]
    newer = datetime.fromisoformat(updated["updated_at"]) > datetime.fromisoformat(added["updated_at"])
    assert (none_gone, updated["source_state"], again["source_state"], refreshed, newer, missing, lost) == (
        [], "updated", "ok", b"y", True, [("missing", added["id"])], ["lost"])


def test_doc_list_refuses_a_stored_path_escaping_the_root_and_keeps_its_backup(client, settings, root, home):
    _write(root / "docs" / "a.md", "x")
    doc = _data(client(["doc", "add", "docs/a.md"]))["id"]
    _sql(settings, "UPDATE documents SET source_path = '../outside.md' WHERE id = ?", doc)
    assert (_error(client(["doc", "list"])), _backup(settings, doc).read_bytes()) == (
        {"type": "PathOutsideProjectError", "message": f"../outside.md is outside the project root {root.resolve()}"}, b"x")


def test_another_projects_documents_neither_count_nor_list(client, settings, root, home, away):
    _write(root / "docs" / "notes.md", "mine")
    mine = _data(client(["doc", "add", "docs/notes.md"]))["id"]
    listed = [item["id"] for item in _data(client(["doc", "list"]))]
    assert (listed, _backup(settings, away["doc"]).read_bytes()) == ([mine], b"far")


@pytest.mark.parametrize("where", ["", "sub/deeper"])
@pytest.mark.parametrize("flag", [[], ["--pretty"]])
def test_doc_list_names_nothing_of_the_other_project(client, root, monkeypatch, home, away, where, flag):
    _write(root / "docs" / "a.md", "x")
    mine = _data(client(["doc", "add", "docs/a.md"]))["id"]
    folder = root / where
    folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(folder)
    shown = _shown(client(["doc", "list", *flag]))
    assert (mine in shown, away["doc"] in shown, away["project"]["id"] in shown) == (True, False, False)


@pytest.mark.parametrize("args", [
    pytest.param(["doc", "add", "x.md"], id="add"),
    pytest.param(["doc", "list"], id="list"),
])
def test_a_doc_command_outside_every_project_is_refused(client, tmp_path: Path, monkeypatch, home, args):
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    monkeypatch.chdir(outside)
    assert _error(client(args)) == {
        "type": "ProjectNotFoundError", "message": f"no registered project at or above {outside.resolve()}; run `unlit init` there"}


def test_pretty_doc_text_is_brds(client, root, home):
    _write(root / "docs" / "a.md", "x")
    _write(root / "notes.txt", "t")
    empty = _shown(client(["doc", "list", "--pretty"]))
    added = _shown(client(["doc", "add", "docs/a.md", "--pretty"]))
    doc = _data(client(["doc", "list"]))[0]["id"]
    assert (empty, added.startswith("{'id': '"), "'source_state': 'ok'" in added, _shown(client(["doc", "list", "--human"])),
            _refused(client(["doc", "add", "notes.txt", "--pretty"]))) == (
        "\n", True, True, f"{doc}  [ok]  a  (docs/a.md)\n", "Error (NotMarkdownError): notes.txt is not a .md file\n")


def test_doc_add_without_a_path_or_with_a_tag_is_a_usage_error(client, home):
    assert [client(args).exit_code for args in (["doc", "add"], ["doc", "add", "a.md", "--tag", "t"])] == [2, 2]


def test_bare_doc_shows_the_group_help(client):
    assert "Register and track markdown documents." in client(["doc"]).output
```

### Step 1.22: Run them to see them fail

- [ ] Run: `uv run pytest tests/cli tests/acceptance/test_documents.py -q`
  Expected: `tests/cli` fails to import `unlit.cli.commands.documents` (`ImportError` in `conftest.py`); the acceptance tests fail with exit code 2 (`No such command 'doc'`).

### Step 1.23: Wiring and CLI — implement

- [ ] In `unlit/cli/commands/board.py`, add `DocumentDetail` to the `contract` import, and after `foreign_message` add:

```python
def escaped(path: str, root: str, *, pretty: bool = False) -> NoReturn:
    refuse("PathOutsideProjectError", f"{path} is outside the project root {root}", pretty=pretty)


def document_summary(detail: DocumentDetail) -> dict[str, object]:
    """A document as `doc add`, `doc list` and `show` answer it, keys in `brd`'s order; it has no tags yet."""
    document = detail.document
    return {"id": document.id, "kind": "document", "title": document.title, "source_path": document.source_path,
            "source_state": detail.state, "tags": [], "created_at": document.created_at, "updated_at": document.updated_at}
```

- [ ] Create `unlit/cli/commands/documents.py`:

```python
from collections.abc import Sequence
from pathlib import Path

import typer

from unlit.cli.commands.board import document_summary, escaped, outside
from unlit.cli.dependencies import board_controller
from unlit.cli.terminal import refuse, render
from unlit.modules.board.contract import (
    AddDocument,
    Ambiguous,
    Catalogued,
    DocumentDetail,
    Escaped,
    ListDocuments,
    Outside,
    Plain,
    Sourceless,
    Taken,
    Tracked,
)

app = typer.Typer(help="Register and track markdown documents.", no_args_is_help=True)

_Path = typer.Argument(..., metavar="PATH", help="Path to a .md file inside the project.")
_Title = typer.Option(None, "--title", help="Title (default: filename stem).")
_Missing = typer.Option(False, "--missing", help="Only documents whose source file is gone.")
_Pretty = typer.Option(False, "--pretty", "--human", help="Human-readable output.")


@app.command(name="add")
def add(ctx: typer.Context, path: Path = _Path, title: str | None = _Title, pretty: bool = _Pretty) -> None:
    """Register a markdown file as a document; unlit keeps a backup of it."""
    match board_controller(ctx).add_document(AddDocument(Path.cwd().resolve(), path, title)):
        case Tracked(detail):
            render(document_summary(detail), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Escaped(shown, root):
            escaped(shown, root, pretty=pretty)
        case Plain(shown):
            refuse("NotMarkdownError", f"{shown} is not a .md file", pretty=pretty)
        case Sourceless(shown):
            refuse("DocumentSourceNotFoundError", f"{shown} does not exist", pretty=pretty)
        case Taken(source_path, document_id):
            refuse("DuplicatePathError", f"{source_path} is already registered as document {document_id}", pretty=pretty)
        case Ambiguous(stem, source_path):
            refuse("DuplicateStemError", f"a document named {stem!r} is already registered ({source_path}); "
                                         f"rename one of the files so [[{stem}]] stays unambiguous", pretty=pretty)


@app.command(name="list")
def list_documents(ctx: typer.Context, missing: bool = _Missing, pretty: bool = _Pretty) -> None:
    """List documents, syncing each backup first."""
    match board_controller(ctx).list_documents(ListDocuments(Path.cwd().resolve(), missing)):
        case Catalogued(details):
            render(_lines(details) if pretty else [document_summary(detail) for detail in details], pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Escaped(shown, root):
            escaped(shown, root, pretty=pretty)


def _lines(details: Sequence[DocumentDetail]) -> str:
    return "\n".join(f"{detail.document.id}  [{detail.state}]  {detail.document.title}  ({detail.document.source_path})"
                     for detail in details)
```

- [ ] In `unlit/bootstrap/app.py`: add the imports

```python
from unlit.cli.commands import documents as documents_commands
from unlit.modules.board.adapters.db_document_repo import DbDocumentRepo
from unlit.modules.board.adapters.local_document_backups import LocalDocumentBackups as BoardDocumentBackups
from unlit.modules.board.adapters.local_source_files import LocalSourceFiles
from unlit.modules.board.application.services.document_service import DocumentService
```

  replace the `board = BoardController(...)` line with:

```python
    documents = DocumentService(DbDocumentRepo(store), LocalSourceFiles(files), BoardDocumentBackups(files, settings.data_dir / "docs"),
                                current, SystemClock(), RandomIds())
    board = BoardController(CardService(cards, current, SystemClock(), RandomIds(), issues, comments), issues, notes, documents)
```

  and after `cli.add_typer(comments_commands.app, name="comment")` add:

```python
    cli.add_typer(documents_commands.app, name="doc")
```

- [ ] Run: `uv run ruff check --fix unlit/bootstrap/app.py unlit/cli tests`

### Step 1.24: Run them to see them pass

- [ ] Run: `uv run pytest tests/cli tests/acceptance -q`
  Expected: all pass, the existing acceptance tests included.

### Step 1.25: The gates

- [ ] Run: `uv run ruff check && uv run xarch check --strict && timeout 600 uv run pytest -q`
  Expected: all clean.
- [ ] If `xarch check --strict` reports a violation, follow its `fix:` and `hint:` lines; never weaken a check. Possible findings:
  - `pass-through` on `LocalSourceFiles` or `LocalDocumentBackups`: not expected, since each method builds the path (`base / path`, `folder / f"{id}.md"`). If reported, follow the `fix:` line; do not drop an argument of `SourceFiles` (a one-argument method is the case the spec warns about).
  - `no-duplicates` between `DbDocumentRepo.add` and `DbIssueRepo.open`/`DbCardRepo.add`: their SQL differs, so it is not expected; if reported, follow the `fix:`.
  - `dead-code`/`weak` on a new fake or helper: every new name is reached by a test of this task; check the name the finding gives is called in a test.
  Re-run the gates after any fix.
- [ ] Run once, advisory: `git diff --name-only HEAD | uv run xarch review --files-from - --pieces --format json`. If it exits 2 because no key is set, skip it.

### Step 1.26: Commit

- [ ] Run:

```bash
git add unlit/modules/board unlit/platform/files.py unlit/bootstrap/app.py unlit/cli/commands/board.py unlit/cli/commands/documents.py \
  tests/fakes tests/modules/board tests/cli tests/acceptance/test_documents.py
git commit -m "feat: unlit doc add and doc list, a markdown file of the project registered with a backup, every document synced on list"
```

---

## Task 2: documents in `unlit show` and `unlit delete`

**Files:**
- Modify: `unlit/modules/board/domain/errors.py` (append `DocumentInOtherProject`)
- Modify: `unlit/modules/board/application/ports/document_repo.py` (`get`, `delete`), `document_backups.py` (`discard`)
- Modify: `unlit/modules/board/adapters/db_document_repo.py`, `local_document_backups.py`
- Modify: `tests/fakes/fake_document_repo.py`, `tests/fakes/fake_document_backups.py`
- Modify: `unlit/modules/board/application/services/document_service.py` (`cards` parameter, `delete`)
- Modify: `unlit/modules/board/application/services/card_service.py:35-42,65-71,101-105`
- Modify: `unlit/modules/board/contract/results.py`, `__init__.py`
- Modify: `unlit/modules/board/application/controller.py` (`show`, `delete`)
- Modify: `unlit/bootstrap/app.py`, `tests/modules/board/application/helpers.py`
- Modify: `unlit/cli/commands/board.py` (`show`, `delete`, `_document_text`, `_document_detail`)
- Test: `tests/modules/board/adapters/test_db_document_repo.py`, `test_local_document_backups.py`
- Test: `tests/modules/board/application/test_show_card.py`, `test_delete_card.py`
- Test: `tests/cli/commands/test_board.py`, `tests/acceptance/test_documents.py`

**Interfaces:**
- Consumes (from Task 1): `DocumentService.sync_all(owner: Owner) -> tuple[DocumentDetail, ...]`; `DocumentDetail`; `PathOutsideProject(path, root)`; `Escaped(path, root)`; `document_summary(detail)` and `escaped(path, root, *, pretty)` in `board.py`; `foreign_message(what, item_id, owner)`; `wired(...)`, `a_doc(...)`, `a_doc_detail(...)`, `NOTES`, `ROOT`, `AWAY_ROOT`; `FakeCardRepo.drop(entity_id)`.
- Produces:
  - `DocumentInOtherProject(document_id: str, owner: Owner)`.
  - `DocumentRepo.get(document_id: str) -> Document | None`, `DocumentRepo.delete(document_id: str) -> None`; `DocumentBackups.discard(document_id: str) -> None`; the same methods on `DbDocumentRepo`, board `LocalDocumentBackups`, `FakeDocumentRepo`, `FakeDocumentBackups`.
  - `DocumentService(documents, sources, backups, current, clock, ids, cards: CardRepo)` (the seventh parameter is new) with `delete(cwd: Path, document_id: str) -> tuple[str, ...]`.
  - `CardService(repo, current, clock, ids, issues, comments, documents: DocumentService)` (the seventh parameter is new); `CardService.show(...) -> CardDetail | IssueDetail | DocumentDetail`.
  - Contract: `Displayed(detail: DocumentDetail)`, `Abroad(document_id: str, owner: Owner)`; `ShowCardResult = Shown | Viewed | Displayed | Outside | Missing | Escaped`; `DeleteCardResult = Deleted | Outside | Missing | Foreign | Parental | Elsewhere | Abroad`.

### Step 2.1: Adapters — failing tests

- [ ] In `tests/modules/board/adapters/test_db_document_repo.py`, change `from unlit.modules.board.domain.published import Document, Owner` to `from unlit.modules.board.domain.published import Card, Document, Owner`, add after `SECOND = ...`:

```python
CARD = Card(id="c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1", title="Work", description=None, status="todo", parent_id=None,
            created_at=STAMP, updated_at=STAMP)
UNKNOWN = "0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d"


def _linked(path: Path, client: SqliteClient, repo: DbDocumentRepo) -> None:
    repo.add(HOME.id, NOTES)
    DbCardRepo(client).add(HOME.id, CARD)
    _plain(path, "INSERT INTO blocked_by (card_id, blocks_on_id) VALUES (?, ?)", CARD.id, NOTES.id)
    _plain(path, "INSERT INTO refs (src_id, dst_id, origin) VALUES (?, ?, 'explicit')", CARD.id, NOTES.id)
    _plain(path, "INSERT INTO refs (src_id, dst_id, origin) VALUES (?, ?, 'link')", NOTES.id, CARD.id)


def _left(path: Path) -> tuple[list[tuple], ...]:
    return (_plain(path, "SELECT id, kind FROM entities ORDER BY id"), _plain(path, "SELECT id FROM documents"),
            _plain(path, "SELECT card_id, blocks_on_id FROM blocked_by"), _plain(path, "SELECT src_id, dst_id FROM refs ORDER BY src_id"))
```

  and append:

```python
@pytest.mark.parametrize("document_id, found", [
    pytest.param(NOTES.id, NOTES, id="a document of this project, every field (brd test_documents.py:273)"),
    pytest.param(FAR.id, FAR, id="a document of another project"),
    pytest.param(CARD.id, None, id="a card id is no document"),
    pytest.param(NOTES.id[:8], None, id="never by prefix"),
])
def test_get_answers_exactly_that_document_of_any_project(repo: DbDocumentRepo, client: SqliteClient, document_id, found):
    repo.add(HOME.id, NOTES)
    repo.add(AWAY.id, FAR)
    DbCardRepo(client).add(HOME.id, CARD)
    assert repo.get(document_id) == found


def test_delete_removes_the_document_its_entity_and_every_row_pointing_at_it(repo: DbDocumentRepo, client: SqliteClient, path: Path):
    _linked(path, client, repo)
    repo.delete(NOTES.id)
    assert (repo.get(NOTES.id), _left(path)) == (None, ([(CARD.id, "card")], [], [], []))


@pytest.mark.parametrize("target", [
    pytest.param(UNKNOWN, id="an unknown id"),
    pytest.param(CARD.id, id="a card id"),
])
def test_delete_of_what_is_no_document_changes_nothing(repo: DbDocumentRepo, client: SqliteClient, path: Path, target):
    _linked(path, client, repo)
    before = _left(path)
    repo.delete(target)
    assert _left(path) == before
```

  (`refs` rows whose `src_id` is the document go with it by the schema's `ON DELETE CASCADE`; the `explicit` ref to it is deleted by `delete` itself.)

- [ ] Append to `tests/modules/board/adapters/test_local_document_backups.py`:

```python
def test_a_discarded_backup_is_gone_and_the_others_are_kept(tmp_path: Path):
    backups = _backups(tmp_path / "docs")
    backups.write(D1, b"one")
    backups.write("d2", b"two")
    backups.discard(D1)
    assert (backups.read(D1), _names(tmp_path / "docs")) == (None, ["d2.md"])


def test_discarding_an_absent_backup_is_not_an_error(tmp_path: Path):
    _backups(tmp_path / "docs").discard(D1)
    assert not (tmp_path / "docs").exists()
```

### Step 2.2: Run them to see them fail

- [ ] Run: `uv run pytest tests/modules/board/adapters -q`
  Expected: the new tests fail with `AttributeError` (`get`, `delete`, `discard`).

### Step 2.3: Ports, adapters and fakes — implement

- [ ] Append to `DocumentRepo` in `unlit/modules/board/application/ports/document_repo.py`:

```python
    def get(self, document_id: str) -> Document | None:
        """The document whose id is exactly `document_id`, of any project; `None` when there is none, the id of a card
        or an issue included. Reads only."""
        ...

    def delete(self, document_id: str) -> None:
        """Delete the document whose id is `document_id`, with every `blocked_by` and `refs` row pointing at it from any
        project and every row of its own, all in one atomic step: every one of them, or none, the refusal raising. An id
        that is not a document deletes nothing."""
        ...
```

- [ ] Append to `DocumentBackups` in `unlit/modules/board/application/ports/document_backups.py`:

```python
    def discard(self, document_id: str) -> None:
        """Remove the backup of the document whose id is `document_id`; a backup already missing is not an error."""
        ...
```

- [ ] In `unlit/modules/board/adapters/db_document_repo.py`, add after `_COLUMNS`:

```python
_UNLINK = (
    "DELETE FROM blocked_by WHERE blocks_on_id = ?",
    "DELETE FROM refs WHERE dst_id = ?",
    "DELETE FROM entities WHERE id = ? AND kind = 'document'",
)
```

  and add to `DbDocumentRepo` (before `_documents`):

```python
    def get(self, document_id: str) -> Document | None:
        return next(iter(self._documents("id = ?", document_id)), None)

    def delete(self, document_id: str) -> None:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                if connection.execute("SELECT 1 FROM documents WHERE id = ?", (document_id,)).fetchone() is not None:
                    for statement in _UNLINK:
                        connection.execute(statement, (document_id,))
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
```

- [ ] Append to board `LocalDocumentBackups` in `unlit/modules/board/adapters/local_document_backups.py`:

```python
    def discard(self, document_id: str) -> None:
        self._files.delete(self._folder / f"{document_id}.md")
```

- [ ] Append to `FakeDocumentRepo` in `tests/fakes/fake_document_repo.py` (inside the class, after `revise`):

```python
    def get(self, document_id: str) -> Document | None:
        stored = self._documents.get(document_id)
        return None if stored is None else stored[1]

    def delete(self, document_id: str) -> None:
        if self._documents.pop(document_id, None) is not None:
            self._cards.drop(document_id)
```

- [ ] Append to `FakeDocumentBackups` in `tests/fakes/fake_document_backups.py`:

```python
    def discard(self, document_id: str) -> None:
        self.stored.pop(document_id, None)
```

### Step 2.4: Run them to see them pass

- [ ] Run: `uv run pytest tests/modules/board/adapters -q`
  Expected: all pass.

### Step 2.5: Use case — failing rows and plain tests

- [ ] In `tests/modules/board/application/test_show_card.py`: add `import hashlib` at the top; in the builders import remove `D1_DOC` and add `AWAY_ROOT`, `DA_ID`, `NOTES`, `NOW`, `ROOT`, `a_doc`, `a_doc_detail`; change `from tests.modules.board.application.helpers import controller` to `from tests.modules.board.application.helpers import controller, wired`; add `Displayed` and `Escaped` to the `contract` import. After the line `ON_IA = ...` add:

```python
STAMP = NOW.isoformat()
CHANGED = b"# New\n"
CHANGED_HASH = hashlib.sha256(CHANGED).hexdigest()
NOTES_PATH = ROOT / "docs" / "notes.md"
D1_HOME = ((HOME.id, a_doc()),)
ESCAPING = ((HOME.id, a_doc(source_path="../outside.md")),)
REVISED = a_doc(content_hash=CHANGED_HASH, updated_at=STAMP)
```

  replace the row `pytest.param({"others": (D1_DOC,)}, ShowCard(HERE, D1_ID), Missing(D1_ID), id="a document id stays missing"),` with:

```python
    pytest.param({"documents": D1_HOME, "sources": {NOTES_PATH: NOTES}, "backups": {D1_ID: NOTES}}, ShowCard(HERE, D1_ID),
                 Displayed(a_doc_detail(a_doc())), id="a document of this project, synced (brd test_cli.py:1224)"),
    pytest.param({"documents": ((AWAY.id, a_doc(DA_ID)),), "sources": {AWAY_ROOT / "docs" / "notes.md": NOTES}, "backups": {DA_ID: NOTES}},
                 ShowCard(HERE, DA_ID), Displayed(a_doc_detail(a_doc(DA_ID), owner=AWAY)),
                 id="another project's document, synced against its own root (brd test_project_scope.py:699)"),
    pytest.param({"documents": D1_HOME, "sources": {NOTES_PATH: CHANGED}, "backups": {D1_ID: NOTES}}, ShowCard(HERE, D1_ID),
                 Displayed(a_doc_detail(REVISED, "updated", "# New\n")), id="a changed source shows updated, its new hash and time"),
    pytest.param({"documents": D1_HOME}, ShowCard(HERE, D1_ID), Displayed(a_doc_detail(a_doc(), "lost", None)),
                 id="a lost document has no content"),
    pytest.param({"documents": ESCAPING}, ShowCard(HERE, D1_ID), Escaped("../outside.md", "/r/home"),
                 id="a document whose stored path escapes the root"),
    pytest.param({"cards": ((HOME.id, C1),), "documents": ESCAPING}, ShowCard(HERE, C1_ID), Escaped("../outside.md", "/r/home"),
                 id="a card whose project holds an escaping document (brd views.py:86)"),
    pytest.param({"issues": ((HOME.id, I1_HOME),), "documents": ESCAPING}, ShowCard(HERE, I1_ID), Escaped("../outside.md", "/r/home"),
                 id="an issue whose project holds an escaping document"),
    pytest.param({"cards": ((HOME.id, C1),), "documents": ((AWAY.id, a_doc(DA_ID, "../outside.md")),)}, ShowCard(HERE, C1_ID),
                 Shown(a_detail(C1)), id="another project's escaping document does not stop this project's card"),
    pytest.param({"cards": ((AWAY.id, F1),), "documents": ESCAPING}, ShowCard(HERE, F1_ID), Shown(a_detail(F1, (), AWAY)),
                 id="a card of another project syncs its owner, not the current project"),
```

  and append:

```python
def test_showing_a_card_syncs_its_projects_documents_and_no_others():
    wiring = wired(cards=((HOME.id, C1),), documents=((HOME.id, a_doc()), (AWAY.id, a_doc(DA_ID))),
                   sources={NOTES_PATH: CHANGED, AWAY_ROOT / "docs" / "notes.md": CHANGED}, backups={D1_ID: NOTES, DA_ID: NOTES})
    shown = wiring.board.show(ShowCard(HERE, C1_ID))
    assert (shown, wiring.backups.stored, wiring.documents.in_project(HOME.id), wiring.documents.in_project(AWAY.id)) == (
        Shown(a_detail(C1)), {D1_ID: CHANGED, DA_ID: NOTES}, (REVISED,), (a_doc(DA_ID),))
```

- [ ] In `tests/modules/board/application/test_delete_card.py`: in the builders import remove `D1_DOC` and add `DA_ID`, `NOTES`, `ROOT`, `a_doc`; change the helpers import to `from tests.modules.board.application.helpers import controller, wired`; add `Abroad` to the `contract` import. Replace the row `pytest.param({"others": (D1_DOC,)}, _delete(D1_ID), Missing(D1_ID), id="a document id stays missing"),` with:

```python
    pytest.param({"documents": ((HOME.id, a_doc()),)}, _delete(D1_ID), Deleted((D1_ID,)),
                 id="a document of this project (brd test_documents.py:226)"),
    pytest.param({"documents": ((HOME.id, a_doc()),)}, _delete(D1_ID, True), Deleted((D1_ID,)), id="a document, cascade ignored"),
    pytest.param({"documents": ((HOME.id, a_doc(source_path="../outside.md")),)}, _delete(D1_ID), Deleted((D1_ID,)),
                 id="delete does not sync: an escaping document is deleted"),
    pytest.param({"documents": ((AWAY.id, a_doc(DA_ID)),)}, _delete(DA_ID), Abroad(DA_ID, AWAY),
                 id="another project's document (brd test_project_scope.py:684)"),
    pytest.param({"documents": ((AWAY.id, a_doc(DA_ID)),)}, _delete(DA_ID, True), Abroad(DA_ID, AWAY),
                 id="another project's document with cascade"),
```

  and append:

```python
def test_a_deleted_document_loses_its_row_and_its_backup_and_keeps_its_source():
    source = ROOT / "docs" / "notes.md"
    wiring = wired(documents=((HOME.id, a_doc()),), sources={source: NOTES}, backups={D1_ID: NOTES, DA_ID: NOTES})
    wiring.board.delete(_delete(D1_ID))
    assert (wiring.board.show(ShowCard(HERE, D1_ID)), wiring.backups.stored, wiring.sources.files) == (
        Missing(D1_ID), {DA_ID: NOTES}, {source: NOTES})


def test_a_refused_delete_of_another_projects_document_removes_nothing():
    wiring = wired(documents=((AWAY.id, a_doc(DA_ID)),), backups={DA_ID: NOTES})
    wiring.board.delete(_delete(DA_ID, True))
    assert (wiring.documents.in_project(AWAY.id), wiring.backups.stored) == ((a_doc(DA_ID),), {DA_ID: NOTES})


def test_a_deleted_document_no_longer_shows_among_a_cards_blockers():
    board = controller(cards=_home(C1), documents=((HOME.id, a_doc()),), edges=((C1_ID, D1_ID),))
    board.delete(_delete(D1_ID))
    assert board.show(ShowCard(HERE, C1_ID)) == Shown(a_detail(C1))
```

### Step 2.6: Run them to see them fail

- [ ] Run: `uv run pytest tests/modules/board/application/test_show_card.py tests/modules/board/application/test_delete_card.py -q`
  Expected: collection error, `ImportError: cannot import name 'Displayed'` (and `Abroad`).

### Step 2.7: Domain, services, contract, controller — implement

- [ ] Append to `unlit/modules/board/domain/errors.py`:

```python
class DocumentInOtherProject(Exception):
    def __init__(self, document_id: str, owner: Owner) -> None:
        super().__init__(document_id, owner)
        self.document_id = document_id
        self.owner = owner
```

- [ ] In `unlit/modules/board/application/services/document_service.py`: add the imports `from unlit.modules.board.application.ports.card_repo import CardRepo`; change the `domain.errors` import to `from unlit.modules.board.domain.errors import CardNotFound, DocumentInOtherProject, DuplicatePath, DuplicateStem, SourceNotFound`; replace the constructor with:

```python
    def __init__(self, documents: DocumentRepo, sources: SourceFiles, backups: DocumentBackups, current: CurrentProject,
                 clock: Clock, ids: IdSource, cards: CardRepo) -> None:
        self._documents = documents
        self._sources = sources
        self._backups = backups
        self._current = current
        self._clock = clock
        self._ids = ids
        self._cards = cards
```

  and add after `sync_all`:

```python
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
```

- [ ] In `unlit/modules/board/application/services/card_service.py`: add the import `from unlit.modules.board.application.services.document_service import DocumentService`; change the `domain.published` import to `from unlit.modules.board.domain.published import Card, CardDetail, CardTree, DocumentDetail, IssueDetail, Owner`; replace the constructor with:

```python
    def __init__(self, repo: CardRepo, current: CurrentProject, clock: Clock, ids: IdSource, issues: IssueService,
                 comments: CommentRepo, documents: DocumentService) -> None:
        self._repo = repo
        self._current = current
        self._clock = clock
        self._ids = ids
        self._issues = issues
        self._comments = comments
        self._documents = documents
```

  replace `show` with:

```python
    def show(self, cwd: Path, card_id: str) -> CardDetail | IssueDetail | DocumentDetail:
        self._project(cwd)
        owner = self._repo.owner(card_id)
        if owner is None:
            raise CardNotFound(card_id)
        document = next((detail for detail in self._documents.sync_all(owner) if detail.document.id == card_id), None)
        if document is not None:
            return document
        card = self._repo.get(card_id)
        if card is None:
            return self._issues.show(cwd, card_id)
        return self._detail(card, owner, self._repo.graph())
```

  and in `delete` replace

```python
        if self._repo.get(card_id) is None:
            return self._issues.delete(cwd, card_id)
```

  with

```python
        if self._repo.get(card_id) is None:
            node = self._repo.graph().get(card_id)
            if node is not None and node.kind == "document":
                return self._documents.delete(cwd, card_id)
            return self._issues.delete(cwd, card_id)
```

- [ ] In `unlit/modules/board/contract/results.py`, add after `Ambiguous`:

```python
@dataclass(frozen=True)
class Displayed:
    detail: DocumentDetail


@dataclass(frozen=True)
class Abroad:
    document_id: str
    owner: Owner
```

  and replace the two unions:

```python
ShowCardResult = Shown | Viewed | Displayed | Outside | Missing | Escaped
```
```python
DeleteCardResult = Deleted | Outside | Missing | Foreign | Parental | Elsewhere | Abroad
```

- [ ] In `unlit/modules/board/contract/__init__.py`, add `Abroad` and `Displayed` to the `contract.results` import and `"Displayed",` and `"Abroad",` to `__all__` (after `"Ambiguous",`).
- [ ] In `unlit/modules/board/application/controller.py`: add `Abroad`, `Displayed`, `DocumentDetail` to the `contract` import and `DocumentInOtherProject` to the `domain.errors` import. Replace `show` with:

```python
    def show(self, cmd: ShowCard) -> ShowCardResult:
        try:
            detail = self._service.show(cmd.cwd, cmd.card_id)
        except NoCurrentProject as error:
            return Outside(error.start)
        except CardNotFound as error:
            return Missing(error.card_id)
        except PathOutsideProject as error:
            return Escaped(error.path, error.root)
        if isinstance(detail, DocumentDetail):
            return Displayed(detail)
        if isinstance(detail, IssueDetail):
            return Viewed(detail)
        return Shown(detail)
```

  and in `delete`, before `return Deleted(card_ids)`, add:

```python
        except DocumentInOtherProject as error:
            return Abroad(error.document_id, error.owner)
```

- [ ] In `tests/modules/board/application/helpers.py`, replace the two lines building the document and card services with:

```python
    document_service = DocumentService(papers, files, kept, project, clock, source, repo)
    card_service = CardService(repo, project, clock, source, issue_service, notes, document_service)
```

- [ ] In `unlit/bootstrap/app.py`, replace the `documents = ...` and `board = ...` lines with:

```python
    documents = DocumentService(DbDocumentRepo(store), LocalSourceFiles(files), BoardDocumentBackups(files, settings.data_dir / "docs"),
                                current, SystemClock(), RandomIds(), cards)
    board = BoardController(CardService(cards, current, SystemClock(), RandomIds(), issues, comments, documents), issues, notes,
                            documents)
```

- [ ] Run: `uv run ruff check --fix unlit tests`

### Step 2.8: Run them to see them pass

- [ ] Run: `uv run pytest tests/modules/board -q`
  Expected: all pass.

### Step 2.9: CLI rendering — failing tests

- [ ] In `tests/cli/commands/test_board.py`, add `Abroad`, `Displayed`, `Document`, `DocumentDetail`, `Escaped` to the `contract` import, and append:

```python
DOC = Document(id="d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0", title="notes", source_path="docs/notes.md", stem="notes", content_hash="h",
               created_at="2026-11-28T20:10:15.123456+00:00", updated_at="2026-11-28T20:10:16+00:00")
PAPER = DocumentDetail(DOC, "ok", "# Notes\n\nSee [[x]].\n", AWAY)
DOC_KEYS = ["id", "kind", "title", "source_path", "source_state", "tags", "created_at", "updated_at", "content", "refs", "referenced_by",
            "project"]
DOC_DATA = {"id": DOC.id, "kind": "document", "title": "notes", "source_path": "docs/notes.md", "source_state": "ok", "tags": [],
            "created_at": DOC.created_at, "updated_at": DOC.updated_at, "content": "# Notes\n\nSee [[x]].\n", "refs": [],
            "referenced_by": [], "project": {"id": AWAY.id, "name": "away"}}
DOC_HEAD = f"notes  [ok]  ({DOC.id})\npath: docs/notes.md"
ESCAPED = "../outside.md is outside the project root /r/home"
ABROAD = f"no document with id d9 in this project; it belongs to project away ({AWAY.id})"


def test_a_shown_document_is_its_summary_its_content_and_its_owner(client):
    shown = client(board=_board(show=lambda cmd: Displayed(PAPER)))(["show", DOC.id]).output
    document = json.loads(shown)
    assert (shown.count("\n"), list(document["data"]), document) == (1, DOC_KEYS, {"ok": True, "data": DOC_DATA})


def test_a_shown_lost_document_has_null_content(client):
    lost = replace(PAPER, state="lost", content=None)
    data = json.loads(client(board=_board(show=lambda cmd: Displayed(lost)))(["show", DOC.id]).output)["data"]
    assert (data["source_state"], data["content"]) == ("lost", None)


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, shown", [
    pytest.param(Displayed(PAPER), f"{DOC_HEAD}\n\n# Notes\n\nSee [[x]].\n",
                 id="header, path, an empty line, then the content raw, links not rendered (brd test_pretty.py:23)"),
    pytest.param(Displayed(replace(PAPER, content="no newline")), f"{DOC_HEAD}\n\nno newline", id="content without a final newline"),
    pytest.param(Displayed(replace(PAPER, state="lost", content=None)), f"notes  [lost]  ({DOC.id})\npath: docs/notes.md",
                 id="no content, two lines"),
    pytest.param(Displayed(replace(PAPER, content="")), DOC_HEAD, id="empty content, two lines"),
])
def test_pretty_show_of_a_document_is_brds_document_text(client, flag, result, shown):
    assert client(board=_board(show=lambda cmd: result))(["show", "X", flag]).output == shown + "\n"


@pytest.mark.parametrize("args, shown", [
    pytest.param(["show", "X"], _error("PathOutsideProjectError", ESCAPED), id="json"),
    pytest.param(["show", "X", "--pretty"], f"Error (PathOutsideProjectError): {ESCAPED}\n", id="pretty"),
])
def test_show_refused_by_an_escaping_document_names_its_path_and_the_root(client, args, shown):
    assert client(board=_board(show=lambda cmd: Escaped("../outside.md", "/r/home")))(args).output == shown


@pytest.mark.parametrize("args, shown", [
    pytest.param(["delete", "d9"], _error("DocumentNotFoundError", ABROAD), id="json"),
    pytest.param(["delete", "d9", "--pretty"], f"Error (DocumentNotFoundError): {ABROAD}\n", id="pretty"),
])
def test_delete_of_another_projects_document_names_its_owner(client, args, shown):
    assert client(board=_board(delete=lambda cmd: Abroad("d9", AWAY)))(args).output == shown
```

### Step 2.10: Acceptance — failing tests

- [ ] In `tests/acceptance/test_documents.py`, add after `SUMMARY_KEYS`:

```python
DETAIL_KEYS = [*SUMMARY_KEYS, "content", "refs", "referenced_by", "project"]
```

  and append:

```python
def test_show_then_delete_of_a_document_keeps_its_source(client, settings, root, home):
    source = _write(root / "docs" / "a.md", "x")
    doc = _data(client(["doc", "add", "docs/a.md"]))["id"]
    shown = _data(client(["show", doc]))
    assert (list(shown), shown["content"], shown["source_state"], shown["refs"], shown["referenced_by"], shown["project"]) == (
        DETAIL_KEYS, "x", "ok", [], [], {"id": home["id"], "name": "home"})
    assert (_data(client(["delete", doc])), source.read_bytes(), _backups(settings), _data(client(["doc", "list"])),
            _error(client(["show", doc]))) == (
        {"deleted": [doc]}, b"x", [], [], {"type": "CardNotFoundError", "message": f"no card, issue, or document with id {doc}"})


def test_show_of_a_document_whose_source_is_gone_answers_its_backup_then_nothing(client, settings, root, home):
    source = _write(root / "docs" / "a.md", "x")
    doc = _data(client(["doc", "add", "docs/a.md"]))["id"]
    source.unlink()
    missing = _data(client(["show", doc]))
    _backup(settings, doc).unlink()
    lost = _data(client(["show", doc]))
    assert ((missing["source_state"], missing["content"]), (lost["source_state"], lost["content"])) == (("missing", "x"), ("lost", None))


def test_showing_a_card_syncs_the_documents_of_its_project(client, settings, root, home):
    source = _write(root / "docs" / "a.md", "x")
    added = _data(client(["doc", "add", "docs/a.md"]))
    card = _data(client(["add", "--title", "Work"]))["id"]
    source.write_text("y", encoding="utf-8")
    _data(client(["show", card]))
    backup = _backup(settings, added["id"]).read_bytes()
    listed = _data(client(["doc", "list"]))[0]
    newer = datetime.fromisoformat(listed["updated_at"]) > datetime.fromisoformat(added["updated_at"])
    assert (backup, listed["source_state"], newer) == (b"y", "ok", True)


def test_a_stored_path_escaping_the_root_fails_every_show_of_its_project(client, settings, root, home):
    _write(root / "docs" / "a.md", "x")
    doc = _data(client(["doc", "add", "docs/a.md"]))["id"]
    card = _data(client(["add", "--title", "Work"]))["id"]
    issue = _data(client(["issue", "open", "--title", "Q"]))["id"]
    _sql(settings, "UPDATE documents SET source_path = '../outside.md' WHERE id = ?", doc)
    error = {"type": "PathOutsideProjectError", "message": f"../outside.md is outside the project root {root.resolve()}"}
    assert [_error(client(["show", entity])) for entity in (card, issue, doc)] == [error] * 3


def test_a_document_of_another_project_is_shown_but_not_deleted(client, settings, home, away):
    refused = _error(client(["delete", away["doc"]]))
    shown = _data(client(["show", away["doc"]]))
    owner = away["project"]
    assert (refused, _backup(settings, away["doc"]).read_bytes(), shown["title"], shown["content"], shown["project"]) == (
        {"type": "DocumentNotFoundError",
         "message": f"no document with id {away['doc']} in this project; it belongs to project away ({owner['id']})"},
        b"far", "notes", "far", {"id": owner["id"], "name": "away"})


def test_a_document_whose_root_is_gone_shows_missing_from_another_project(client, tmp_path: Path, root, monkeypatch, home):
    _write(root / "docs" / "a.md", "x")
    doc = _data(client(["doc", "add", "docs/a.md"]))["id"]
    _project(client, tmp_path / "other", monkeypatch)
    root.rename(tmp_path / "moved")
    shown = _data(client(["show", doc]))
    assert (shown["source_state"], shown["content"]) == ("missing", "x")


@pytest.mark.parametrize("where", ["", "sub/deeper"])
@pytest.mark.parametrize("flag", [[], ["--pretty"]])
def test_show_of_an_own_document_names_nothing_of_the_other_project(client, root, monkeypatch, home, away, where, flag):
    _write(root / "docs" / "a.md", "x")
    mine = _data(client(["doc", "add", "docs/a.md"]))["id"]
    folder = root / where
    folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(folder)
    shown = _shown(client(["show", mine, *flag]))
    assert (mine in shown, away["doc"] in shown, away["project"]["id"] in shown) == (True, False, False)


def test_forgetting_a_project_removes_its_backups_and_keeps_the_others(client, settings, tmp_path: Path, root, monkeypatch, home, away):
    _write(root / "docs" / "a.md", "x")
    mine = _data(client(["doc", "add", "docs/a.md"]))["id"]
    monkeypatch.chdir(tmp_path / "away")
    _data(client(["forget"]))
    monkeypatch.chdir(root)
    assert (_backups(settings), _data(client(["show", mine]))["source_state"]) == ([f"{mine}.md"], "ok")


def test_pretty_show_of_a_document_is_brds_text(client, root, home):
    _write(root / "docs" / "notes.md", "# Notes\n")
    doc = _data(client(["doc", "add", "docs/notes.md"]))["id"]
    lines = _shown(client(["show", doc, "--human"])).split("\n")
    assert lines == [f"notes  [ok]  ({doc})", "path: docs/notes.md", "", "# Notes", "", ""]
```

### Step 2.11: Run them to see them fail

- [ ] Run: `uv run pytest tests/cli/commands/test_board.py tests/acceptance/test_documents.py -q`
  Expected: the new rendering tests fail (`show` of `Displayed` and `Escaped`, `delete` of `Abroad` print nothing: no `case` matches); the new acceptance tests fail on `show` of a document (`None` output, exit 0 with no line) and on `delete` of another project's document.

### Step 2.12: CLI — implement

- [ ] In `unlit/cli/commands/board.py`, add `Abroad`, `Displayed`, `Escaped` to the `contract` import. In `show`, add after the `Viewed` arm:

```python
        case Displayed(detail):
            render(_document_text(detail) if pretty else _document_detail(detail), pretty=pretty)
```

  and after the `Missing` arm:

```python
        case Escaped(path, root):
            escaped(path, root, pretty=pretty)
```

  In `delete`, add after the `Elsewhere` arm:

```python
        case Abroad(document_id, owner):
            refuse("DocumentNotFoundError", foreign_message("document", document_id, owner), pretty=pretty)
```

  and after `document_summary` add:

```python
def _document_detail(detail: DocumentDetail) -> dict[str, object]:
    owner = {"id": detail.owner.id, "name": detail.owner.name}
    return {**document_summary(detail), "content": detail.content, "refs": [], "referenced_by": [], "project": owner}


def _document_text(detail: DocumentDetail) -> str:
    parts = [f"{detail.document.title}  [{detail.state}]  ({detail.document.id})", f"path: {detail.document.source_path}"]
    if detail.content:
        parts += ["", detail.content]
    return "\n".join(parts)
```

- [ ] Run: `uv run ruff check --fix unlit/cli`

### Step 2.13: Run them to see them pass

- [ ] Run: `uv run pytest tests/cli tests/acceptance -q`
  Expected: all pass.

### Step 2.14: The gates

- [ ] Run: `uv run ruff check && uv run xarch check --strict && timeout 600 uv run pytest -q`
  Expected: all clean.
- [ ] If `xarch check --strict` reports a violation, follow its `fix:` and `hint:` lines; never weaken a check. Possible findings:
  - `no-duplicates` between `DbDocumentRepo.delete` and `DbIssueRepo.delete`/`DbCardRepo.delete`: the document's deletes run in a loop over `_UNLINK`, so the statements differ; if reported, follow its `fix:` (for example one shared private helper in `adapters/`).
  - `scenario-coverage` for `ShowCardResult` (`Displayed`, `Escaped`) or `DeleteCardResult` (`Abroad`): each is in a `then` of `test_show_card.py`/`test_delete_card.py`; check the rows were added inside the tables, not in plain tests.
  Re-run the gates after any fix.
- [ ] Run once, advisory: `git diff --name-only HEAD | uv run xarch review --files-from - --pieces --format json`. If it exits 2 because no key is set, skip it.

### Step 2.15: Commit

- [ ] Run:

```bash
git add unlit/modules/board unlit/bootstrap/app.py unlit/cli/commands/board.py tests/fakes tests/modules/board tests/cli \
  tests/acceptance/test_documents.py
git commit -m "feat: unlit show and delete of a document, every show syncing its owner's documents, a foreign one refused"
```
<!-- task-pipeline: validated -->
