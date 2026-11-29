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
