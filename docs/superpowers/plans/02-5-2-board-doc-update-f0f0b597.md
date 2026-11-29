# 02.5.2 board: `doc update` and `doc restore` — spec

Card `f0f0b597`, story 5 (Documents, tags and references) of phase 02, second subtask. Built on 02.5.1 (`doc add`,
`doc list`, documents in `show`/`delete`, present at `8ce38e1`). Parent design:
`docs/superpowers/specs/2026-11-28-phase-02-board-design.md` (cited as *design*, by line). Previous spec:
`docs/superpowers/specs/02-5-1-board-doc-add-c39894b1.md` (cited as *02.5.1*, by line). Source ported:
`/home/mtts/Code/brd` at `b2635ed`, read-only (cited as `brd:<file>:<line>`).

## Intent

Two commands in the `doc` group, with both renderings:

- **`unlit doc update ID [--path NEW] [--title TITLE]`** records a move/rename of a document's source file and/or a new
  title, then syncs that one document (refreshing its backup when the source's hash differs) and answers its summary
  with the sync's state. With no option it is a sync of that one document.
- **`unlit doc restore ID [--force]`** writes the document's backup back to its source path. It is the only command that
  writes into the repository (design l. 144-147). It writes nothing when the source's hash equals the stored hash, and
  refuses a differing source without `--force` (`RestoreConflictError`).

Out of scope: tags, references, links and their reindexing (`brd`'s `refs.reindex_mentions` in `update`), `[[link]]`
rendering, export/import. See "Out of scope".

## Inherited constraints

| Constraint | Source |
|---|---|
| Rewrite into the rings, not a copy; `brd`'s tests ported as scenarios | design l. 32-35 |
| Board behaviour is not changed; oddities are ported as they are and listed | design l. 48 |
| Same JSON envelope, field names, `error.type`, exit codes, `--pretty` text; ids and timestamps compared by shape | design l. 17-22 |
| One JSON line on stdout, errors included; `error.type` is `brd`'s class name; exit 0 or 1; `--pretty`/`--human` give `brd`'s text | design l. 153-157 |
| Help text says `unlit` where `brd`'s says `brd` | design l. 157; 02.5.1 l. 497-498 |
| Documents: a Markdown file inside the project root; stem unique per project without regard to case; backup refreshed whenever the source's hash differs on read; states `ok`, `updated`, `missing`, `lost`; only `doc restore` writes into the repository | design l. 144-147 |
| A command acts on the current project; a foreign id is refused with the owner's name | design l. 138-141 |
| Ids are full uuid4 strings matched exactly; no prefix matching | design l. 132 |
| The clock and new ids through the kernel ports; the working directory read in `cli/` and passed in | design l. 120-121 |
| No SQL or file access outside `adapters/` and `platform/`; services, controller, adapters and logic never call `.resolve()`, `Path.cwd` etc. | design l. 60-61; 02.5.1 l. 40 |
| The path rules, the sync, the document summary and its key order, as 02.5.1 fixed them | 02.5.1 l. 55-137 |
| The foreign-entity message is `foreign_message(what, id, owner)` (`unlit/cli/commands/board.py:269`) | 02.4.3; 02.5.1 l. 46 |
| Schema unchanged (`unlit/platform/sql/tables/documents.py`) | 02.5.1 l. 41 |
| No loosening, no baseline, no edit of `tests/architecture/test_rules.py` or the profile | design l. 57-59; `AGENTS.md` |
| The three gates pass with this subtask alone; it is a vertical slice | design l. 67-71; card |
| No `#` comments in `unlit/` or `tests/`; docstrings state a contract only; no new runtime dependency | design l. 65-66, 72-73; card |
| Use case: one Given/When/Then table over the controller with fakes, a row per `Result` variant; adapter on a real SQLite file / `tmp_path`; commands: rendering and acceptance | design l. 159-167 |
| Do not push, do not run `uv tool install`, do not touch `~/.local` | card |

## Behaviour ported from `brd`

Sources: `brd:src/brd/documents.py:86-91,103-139,172-185,209-262`, `brd:src/brd/cli/docs.py:60-98`,
`brd:src/brd/errors.py:49,81-86`.

### Requiring the document (`brd:documents.py:86-91`)

Both commands first resolve **the current project** of `Path.cwd().resolve()` (none: `ProjectNotFoundError`,
``no registered project at or above {start}; run `unlit init` there``, exit 1), then require the document `ID`:

1. No document has exactly `ID` (unknown, or the id of a card or an issue, of any project): `DocumentNotFoundError`,
   exactly `no document with id {ID}`.
2. A document of another project: `DocumentNotFoundError`, exactly `foreign_message("document", ID, owner)`, i.e.
   `no document with id {ID} in this project; it belongs to project {owner.name} ({owner.id})`. Nothing is written:
   its row, its backup and every file under any root are untouched (`brd:test_project_scope.py:687-716`).

### `unlit doc update` (`brd:documents.py:209-234`)

Signature (`brd:cli/docs.py:60-66`): docstring `Sync unlit's backup after editing a document (run this after every
edit).`; argument `DOC_ID` (metavar `DOC_ID`, as Typer names `brd`'s `doc_id`), help `Document id.`; `--path`, a
`Path`, default `None`, help `Record a move/rename to this path.`; `--title`, default `None`, help `New title.`;
`--pretty/--human`, help `Human-readable output.`. Missing `DOC_ID`, or an unknown option (`--tag`): Typer usage
error, exit 2, no envelope.

Checks, in exactly this order, all before any write:

1. The current project; the document required (above).
2. When `--path` is given: **the path rules** of 02.5.1 l. 79-94 with `NEW` as typed, relative to the working directory
   (not the root): outside the root → `PathOutsideProjectError` `{NEW} is outside the project root {real root}`; not
   `.md` (any case) → `NotMarkdownError` `{NEW} is not a .md file`; not a regular file → `DocumentSourceNotFoundError`
   `{NEW} does not exist` (the file must already be at its new place). Then **uniqueness among the current project's
   documents other than this one**: same `source_path` → `DuplicatePathError` `{source_path} is already registered as
   document {its id}`; else same stem under `NOCASE` → `DuplicateStemError` (02.5.1 l. 108-113 message). The document's
   own path and stem never count, so `--path` naming its current file, or a rename that changes only the stem's case
   (`docs/a.md` → `docs/A.md`), is accepted. Another project's documents never count
   (`brd:test_project_scope.py:672-684`).

Then, when `--path` or `--title` is given, **one write** of the row: `--path` sets `source_path` and `stem` (02.5.1
l. 93-94: a symlink inside the root records its target's path and stem); `--title` sets `title` to the value given,
**the empty string included** (no fall back to the stem, unlike `doc add`); `updated_at` = the clock's now, even when
every value is unchanged. With neither option nothing is written here.

Then **sync that one document** (02.5.1 l. 122-134), against the current project's real root, from its row as just
stored: it may rewrite the backup and store a new hash with a later `updated_at`; a stored `source_path` that escapes the
root (possible only without `--path`) → `PathOutsideProjectError` `{source_path} is outside the project root {real
root}`, backup untouched. No other document is synced.

Answer: the document summary (02.5.1 l. 57-62, `tags` `[]`) with `source_state` the sync's state and fields as stored
after the sync, exit 0.

### `unlit doc restore` (`brd:documents.py:237-255`)

Signature (`brd:cli/docs.py:83-88`): docstring `Write unlit's backup back to the document's source path.`; argument
`DOC_ID`, help `Document id.`; `--force`, flag, help `Overwrite a source file that differs.`; `--pretty/--human`.
Missing `DOC_ID`: usage error, exit 2.

Checks and effects, in exactly this order:

1. The current project; the document required (above).
2. **No backup** of it: `DocumentContentLostError`, exactly `no backup exists for document {ID}`. Checked before the
   containment and whatever the source holds (even when the source is present and matches).
3. **Containment** of the stored `source_path` (02.5.1 l. 126-128): `real(real_root / source_path)` not inside the real
   root → `PathOutsideProjectError` `{source_path} is outside the project root {real root}`, **also with `--force`**;
   nothing is written, the file outside keeps its bytes (`brd:test_documents.py:234-248`).
4. The source `real_root / source_path` **is a regular file** (symlinks followed):
   - its SHA-256 equals the document's **stored** `content_hash` → write nothing (`brd:test_documents.py:211-215`);
   - it differs and no `--force` → `RestoreConflictError`, exactly `{source_path} exists and differs from unlit's backup;
     pass --force to overwrite it`; nothing written;
   - it differs and `--force` → go to 5.
   Not a regular file (absent) → go to 5.
5. **Write**: create the source's missing parent folders, then write the backup's bytes to `real_root / source_path` in
   place (a plain write, not atomic: an existing file keeps its mode, a symlink at that path is followed and its target
   written) (`brd:test_documents.py:187-207`).

No sync; the row is not changed (`updated_at` unchanged). Answer: the document summary as stored, `source_state`
`"ok"`, exit 0, whether or not anything was written.

Oddities ported as they are: a folder at the source path, or a file where a parent folder should be, makes the write
fail with the `OSError` uncaught (no envelope); the "matching" test compares with the stored hash, not the backup's bytes
(the two agree after every sync, and `doc add` writes both).

### `--pretty` / `--human` text

- **`doc update`, `doc restore`**: `str(<summary dict>)` on one line (`unlit/cli/terminal.py` `render`), as `doc add`.
- **Refusals**: `Error ({type}): {message}`, exit 1.

### The `doc` group

`unlit doc --help` lists `add`, `list`, `update`, `restore` in that order (`brd:cli/docs.py`).

## Required outcome

Run `uv run xarch where <path>` before creating each file. Names are the spec's; the planner may refine them within
`docs/project/architecture.md` §8.8 (a `Result` variant is one word; unions `<Verb><Noun>Result`; no reuse of a taken
variant name for another meaning: `Added Shown Listed Updated Blocked Unblocked Grown Ready Outside Missing Foreign Derived
Invalid Cyclic Deleted Parental Unknown Unfit Looped Opened Filed Revised Absent Elsewhere Viewed Closed Unreasoned
Reopened Commented Thread Anonymous Nowhere Alien Mute Blank Erased Unheard Overseas Tracked Catalogued Escaped Plain
Sourceless Taken Ambiguous Displayed Abroad` are taken).

### 1. Domain — `unlit/modules/board/domain/errors.py`

Written as the existing ones (`errors.py:135-172`): `DocumentNotFound(document_id: str)`, `ContentLost(document_id:
str)`, `RestoreConflict(source_path: str)`. Reused: `DocumentInOtherProject`, `PathOutsideProject`, `NotMarkdown`,
`SourceNotFound`, `DuplicatePath`, `DuplicateStem`. `brd`'s type names appear only in `cli/`.

### 2. Logic — `unlit/modules/board/application/logic/`

- `restore_step.py` (new, unit tier at `tests/modules/board/application/logic/test_restore_step.py`): the pure restore
  decision of step 4: from `source_path`, the source's hash or `None`, the stored hash and `force`, answer whether to
  write, or raise `RestoreConflict(source_path)`. Exact shape left to the planner.
- Reused unchanged: `document_path`, `require_inside`, `content_hash`, `decoded`, `sync_step`, `required_project`.

### 3. Ports, adapters, platform, fakes

- `application/ports/document_repo.py` gains `amend(document: Document) -> None`: store `title`, `source_path`, `stem`
  and `updated_at` of the document whose id is `document.id`, in one atomic step; a second document of its project with
  that `source_path`, or a stem equal under ASCII case, is refused: nothing stored, it raises. Uniqueness excluding
  self needs no new port method: the service ignores an `at_path`/`named` answer whose id is the document's own.
- `application/ports/source_files.py` gains `write(base: Path, path: Path, data: bytes) -> None`: the bytes written in
  place to the file at `path` joined to `base`, its missing parent folders created, a symlink there followed; any
  failure raises.
- `unlit/platform/files.py` `LocalFiles` gains a non-atomic `write_bytes(path: Path, data: bytes) -> None` (parents
  created, `Path.write_bytes`), beside `write_atomic` (`files.py:48`). Do not use `write_atomic` for a source: it would
  replace a symlink and change the file's mode. No `tests/platform/`: proved through the adapter test.
- `adapters/db_document_repo.py`: `amend` in one `BEGIN IMMEDIATE` transaction, as `revise` (`:40-48`); a `UNIQUE`
  violation propagates as `sqlite3.IntegrityError`. The title must also be what `DbCardRepo.graph()`/`owner()` and `show`
  read afterwards.
- `adapters/local_source_files.py`: `write` passes `base / path` to `LocalFiles.write_bytes`.
- Fakes: `FakeDocumentRepo.amend` replaces the stored document and re-holds its title in `FakeCardRepo` (as `add` does
  with `hold`), raising as `add` does on a repeated path or stem of another document; `FakeSourceFiles.write` stores the
  bytes at `real(base, path)`.

### 4. Service — `unlit/modules/board/application/services/document_service.py`

- `update(cwd: Path, document_id: str, path: Path | None, title: str | None) -> DocumentDetail` and `restore(cwd: Path,
  document_id: str, force: bool) -> DocumentDetail`, the steps above in order. Both use one private `_require(project,
  document_id) -> Document`: `documents.get` (`None` → `DocumentNotFound`), then `cards.owner` (another project →
  `DocumentInOtherProject`). `update` reuses `add`'s path and uniqueness checks (factor them so the two share one
  code path, excluding self for `update`) and `_sync(document, owner, root)` (`:78-93`). `restore` answers
  `DocumentDetail(document, "ok", decoded(backup), project)`.
- `delete`'s own checks are unchanged (an unknown id stays `CardNotFound`, 02.5.1 l. 167-168).

### 5. Contract — `unlit/modules/board/contract/`

- `commands.py`: `UpdateDocument(cwd: Path, document_id: str, path: Path | None, title: str | None)`,
  `RestoreDocument(cwd: Path, document_id: str, force: bool)`.
- `results.py` (names indicative, all untaken): `Amended(detail: DocumentDetail)`, `Restored(detail: DocumentDetail)`,
  `Untracked(document_id: str)` (no such document), `Unbacked(document_id: str)` (content lost), `Diverged(source_path:
  str)` (restore conflict). Unions:
  - `UpdateDocumentResult = Amended | Outside | Untracked | Abroad | Escaped | Plain | Sourceless | Taken | Ambiguous`;
  - `RestoreDocumentResult = Restored | Outside | Untracked | Abroad | Unbacked | Escaped | Diverged`.
- `__init__.py`: every new name in the imports and `__all__`.

### 6. Controller — `unlit/modules/board/application/controller.py`

`update_document(cmd: UpdateDocument) -> UpdateDocumentResult` and `restore_document(cmd: RestoreDocument) ->
RestoreDocumentResult`, modelled on `add_document` (`:346`): `NoCurrentProject` → `Outside`, `DocumentNotFound` →
`Untracked`, `DocumentInOtherProject` → `Abroad`, `PathOutsideProject` → `Escaped`, `NotMarkdown` → `Plain`,
`SourceNotFound` → `Sourceless`, `DuplicatePath` → `Taken`, `DuplicateStem` → `Ambiguous`, `ContentLost` → `Unbacked`,
`RestoreConflict` → `Diverged`.

### 7. CLI — `unlit/cli/commands/documents.py`, `board.py`

- `documents.py`: commands `update` and `restore` after `list`, with new module-level `Argument`/`Option` constants
  (`_DocId`, `_NewPath`, `_NewTitle`, `_Force`); send `Path.cwd().resolve()` and `--path` as Typer parsed it. Renders:
  `Amended`/`Restored` → `document_summary(detail)`; `Outside` → `outside`; `Escaped` → `escaped`; `Untracked(i)` →
  `DocumentNotFoundError`, `f"no document with id {i}"`; `Abroad(i, o)` → `DocumentNotFoundError`,
  `foreign_message("document", i, o)`; `Unbacked(i)` → `DocumentContentLostError`, `f"no backup exists for document
  {i}"`; `Diverged(s)` → `RestoreConflictError`, `f"{s} exists and differs from unlit's backup; pass --force to
  overwrite it"`; `Plain`, `Sourceless`, `Taken`, `Ambiguous` exactly as `doc add` renders them (`documents.py:41-49`).
  The four shared refusals are written once (a helper used by `add` and `update`), to keep `no-duplicates` clean.
- `board.py`: the `Abroad` refusal `delete` renders today becomes one public helper (e.g. `abroad(document_id, owner,
  *, pretty)`) used by `delete` and by `documents.py`; `board.py` never imports `documents.py`.

No change to `bootstrap/app.py` (the service and the group are wired), the schema, migrations, `terminal.py`, `main.py`,
the profile, the guard test, `tests/cli/conftest.py`.

## Tests

Conventions as 02.5.1 l. 324-332: `pytest.mark.parametrize` with `pytest.param(..., id=...)`, `brd` origins in ids, no
branches in a test body, literal ids, builders `HOME`, `AWAY`, `ROOT`, `AWAY_ROOT`, `D1` (of `HOME`), `DA` (of `AWAY`),
`C1`, `OLD`, `NOW`; `helpers.wired(...)` for tests that read the fakes after the call.

**unit — `tests/modules/board/application/logic/test_restore_step.py` (new).** Reason: a pure rule, no port (unit tier
by `xarch where`). Table: source absent → write; same hash, no force → no write; same hash, force → no write; differs,
no force → `RestoreConflict(source_path)`; differs, force → write.

**integration — `tests/modules/board/application/test_update_document.py` (new).** Reason: `UpdateDocumentResult`'s
table through the controller with fakes (design l. 162-163). Columns `given, when, then`; `D1` is `docs/old.md`, title
`old`, stem `old`, hash of `b"x"`, backup `b"x"`, source `docs/old.md` holding `b"x"`, `updated_at` `OLD`, unless stated.
A file named in `given` (a `--path` target, `D2`'s file) is a source under `ROOT` holding `b"x"`; every `--path` row that
is to get past the path rules needs its target there, or it answers `Sourceless`.

| id | given | when `UpdateDocument(cwd, id, path, title)` | then |
|---|---|---|---|
| rename path and stem (`brd:test_documents.py:145-150`) | source moved to `docs/new.md` | `(ROOT, D1, ROOT/docs/new.md, None)` | `Amended`: `source_path` `docs/new.md`, stem `new`, title `old`, `updated_at` `NOW`, state `ok` |
| a relative `--path` from a subdirectory | `docs/new.md` | `(ROOT/src, D1, ../docs/new.md, None)` | `source_path` `docs/new.md` |
| title only (`:171-174`) | — | `(ROOT, D1, None, "Better")` | title `Better`, path unchanged, `updated_at` `NOW`, state `ok` |
| an empty title is stored | — | `(…, None, "")` | title `""` |
| same title still bumps `updated_at` | — | `(…, None, "old")` | `updated_at` `NOW` |
| sync only, unchanged (`brd:test_cli_docs.py:46-50`) | — | `(…, None, None)` | state `ok`, `updated_at` `OLD` |
| sync only, edited | source `b"v2"` | `(…, None, None)` | state `updated`, new hash, `updated_at` `NOW` |
| sync only, missing | source absent | `(…, None, None)` | state `missing` |
| sync only, lost | source and backup absent | `(…, None, None)` | state `lost` |
| rename and title together (`brd:test_cli_docs.py:51-53`) | `docs/b.md` | `(…, docs/b.md, "Bee")` | `docs/b.md`, title `Bee` |
| its own current path again | source at `docs/old.md` | `(…, docs/old.md, None)` | `Amended` |
| a stem's case only | `docs/Old.md` | `(…, docs/Old.md, None)` | stem `Old` |
| a stem another project holds (`brd:test_project_scope.py:680-684`) | DA stem `qnotes`; `elsewhere/qnotes.md` | `(…, elsewhere/qnotes.md, None)` | stem `qnotes` |
| outside every project | `current=None` | any | `Outside(...)` |
| unknown (`brd:test_documents.py:177-179`) | — | `(ROOT, "nope", None, None)` | `Untracked("nope")` |
| a card's id | `C1` | `(ROOT, C1, None, None)` | `Untracked(C1)` |
| foreign, title (`brd:test_project_scope.py:688-690`) | DA | `(ROOT, DA, None, "x")` | `Abroad(DA, AWAY)` |
| foreign, path | DA; `docs/moved.md` | `(ROOT, DA, docs/moved.md, None)` | `Abroad(DA, AWAY)` |
| foreign, sync only | DA | `(ROOT, DA, None, None)` | `Abroad(DA, AWAY)` |
| foreign before path rules | DA | `(ROOT, DA, notes.txt, None)` | `Abroad` |
| `--path` outside the root | — | `(…, /elsewhere/x.md, None)` | `Escaped("/elsewhere/x.md", str(ROOT))` |
| `--path` not Markdown | — | `(…, notes.txt, None)` | `Plain("notes.txt")` |
| `--path` absent | — | `(…, docs/ghost.md, None)` | `Sourceless("docs/ghost.md")` |
| `--path` taken | D2 at `docs/b.md`; its source present | `(…, docs/b.md, None)` | `Taken("docs/b.md", D2)` |
| `--path` to a taken stem (`brd:test_documents.py:163-168`) | D2 at `docs/a.md`; `other/a.md` | `(…, other/a.md, None)` | `Ambiguous("a", "docs/a.md")` |
| a stored path escaping the root (`brd:test_documents.py:234-248`) | D1 `source_path` `../outside.md` | `(…, None, None)` | `Escaped("../outside.md", str(ROOT))` |

Beside it, plain tests on `wired()`'s fakes: after each refusal row the stored document, the backup and every source are
unchanged (title included: the title-and-path checks precede the write); after a foreign row DA's row and `AWAY`'s
backup and sources are unchanged (`brd:test_project_scope.py:707-716`); after `sync only, edited` the backup holds
`b"v2"`; after a rename `in_project` answers the new path and `named("new")` finds it; another of the project's
documents is not synced by `update` (its changed source keeps its stored hash); title-only with a stored path escaping
the root stores the title, then answers `Escaped` (ported as is: the write precedes the sync).

**integration — `tests/modules/board/application/test_restore_document.py` (new).** `RestoreDocumentResult`'s table;
`D1` at `docs/a.md`, stored hash of `b"v1"`, backup `b"v1"`. The table's body asserts only `== then` (the `Result`;
`testing.md` §5.2); what the `then` column below says of sources is asserted by the standalone tests after it.

| id | given | when `RestoreDocument(cwd, id, force)` | then |
|---|---|---|---|
| missing source (`brd:test_documents.py:182-187`) | source absent | `(ROOT, D1, False)` | `Restored`, state `ok`, `updated_at` unchanged; source = `b"v1"` |
| recreates parent folders (`:190-196`) | `deep/dir/a.md`, absent | `(…, False)` | `Restored`; source written |
| matching is a no-op (`:211-215`) | source `b"v1"` | `(…, False)` | `Restored`; no write |
| conflict (`:199-204`) | source `b"local edit"` | `(…, False)` | `Diverged("docs/a.md")`; source unchanged |
| force (`:205-206`) | source `b"local edit"` | `(…, True)` | `Restored`; source = `b"v1"` |
| lost (`:218-224`) | source and backup absent | `(…, False)` | `Unbacked(D1)` |
| no backup, source present and matching | backup absent | `(…, False)` | `Unbacked(D1)` |
| outside every project | `current=None` | any | `Outside(...)` |
| unknown | — | `(ROOT, "nope", False)` | `Untracked("nope")` |
| foreign (`brd:test_project_scope.py:696-698`) | DA | `(ROOT, DA, True)` | `Abroad(DA, AWAY)` |
| escape, even with force (`brd:test_documents.py:234-245`), `../outside.md` and `docs/../../outside.md` | stored path escaping; outside file `b"secret"` | `(…, True)` | `Escaped(source_path, str(ROOT))`; outside file still `b"secret"` |
| no backup before containment | escaping path, backup absent | `(…, True)` | `Unbacked` |

Beside it, standalone tests on `wired()`'s fakes (`sources.files`): a missing source, one in missing folders, and a
differing source with `force` each end holding the backup's bytes; a source whose hash equals the stored one is not
written, shown with a backup holding other bytes (`b"other"`), so the source still holds `b"v1"` (also pins the
comparison with the stored hash); after every refusal no source is written; restore does not change the row or the
backup.

**unit (adapter) — `tests/modules/board/adapters/test_db_document_repo.py`, `test_local_source_files.py` (extended).**
Reason: the SQL on a real SQLite file and the file write on `tmp_path` (design l. 164).
- `amend` stores title, path, stem, `updated_at` and keeps the hash and `created_at`; `get` and `in_project` read them;
  `DbCardRepo.owner()`/the graph see the new title; `amend` to another document's path, or to a stem equal under NOCASE,
  raises `sqlite3.IntegrityError` and leaves the row as it was; another project's same path is accepted.
- `write` creates missing parents and writes the bytes; overwrites an existing file in place keeping its mode (e.g.
  `0o600`); through a symlink inside, writes the target and the link remains a link; a folder at the path raises
  `IsADirectoryError` (or `OSError`).

**rendering — `tests/cli/commands/test_documents.py`, `test_board.py` (extended).** Reason: what each `Result` shows,
`Mock(spec=BoardController)`, output only.
- `Amended`, `Restored` JSON: the summary, keys in order; pretty: `str` of that dict.
- each refusal, JSON and pretty, type and exact message: `Outside`, `Untracked`, `Abroad`, `Escaped`, `Plain`,
  `Sourceless`, `Taken`, `Ambiguous` for `update`; `Outside`, `Untracked`, `Abroad`, `Unbacked`, `Escaped`, `Diverged`
  for `restore` (`Diverged` says `unlit's backup`).
- the sent commands: `doc update ID` → `UpdateDocument(cwd, ID, None, None)`; `--path docs/b.md` → `Path("docs/b.md")`;
  `--title Bee`; `--title ""` → `""`; `doc restore ID` → `RestoreDocument(cwd, ID, False)`; `--force` → `True`. Usage
  errors, controller not called: `doc update`, `doc restore`, `doc update ID --tag t`.
- help: `doc --help` lists `add`, `list`, `update`, `restore` in that order; `doc update --help` its docstring (with
  `unlit`), `DOC_ID`, `Document id.`, the `--path` and `--title` helps; `doc restore --help` its docstring and the
  `--force` help.
- `delete` `Abroad` keeps its output after the helper is shared.

**acceptance — `tests/acceptance/test_documents.py` (extended).** Reason: the commands end to end through the real
wiring (design l. 165-167); each asserts the exit code and the parsed envelope.
- update reports sync and rename (`brd:test_cli_docs.py:46-53`): add `docs/a.md` `v1`, write `v2`, `doc update` →
  `updated`, the backup holds `v2`; move to `docs/b.md`, `doc update ID --path docs/b.md --title Bee` → `source_path`
  `docs/b.md`, title `Bee`, `source_state` `ok`; `doc list` and `show` agree.
- update refusals: `--path` outside the root → `PathOutsideProjectError`; `--path notes.txt` → `NotMarkdownError`;
  `--path ghost.md` → `DocumentSourceNotFoundError`; another document's path → `DuplicatePathError`; a taken stem →
  `DuplicateStemError`; unknown id → `DocumentNotFoundError` `no document with id …`; each exit 1, row unchanged.
- restore (`brd:test_cli_docs.py:56-62`): edit the source, `doc restore` → `RestoreConflictError`, message `docs/a.md
  exists and differs from unlit's backup; pass --force to overwrite it`; `--force` → exit 0, file holds `v1`; delete
  the file and its folder, `doc restore` recreates both; matching source → exit 0, file unchanged; backup deleted →
  `DocumentContentLostError`; a stored `source_path` set to `../outside.md` in the database (as
  `test_doc_list_refuses_a_stored_path_escaping_the_root_and_keeps_its_backup` does) → `doc restore ID --force` answers
  `PathOutsideProjectError`, the outside file unchanged.
- scoping (`brd:test_cli.py:1224-1235`, `brd:test_project_scope.py:687-716`): from `home`, `doc update <away doc>`
  (with and without `--title`) and `doc restore <away doc> --force` → `DocumentNotFoundError`, message ends `it belongs
  to project away (<id>)`; away's row, backup and file untouched.
- outside every project: `doc update x`, `doc restore x` → `ProjectNotFoundError`.
- `--pretty`: `doc restore ID --human` prints the summary dict; a refusal `Error (RestoreConflictError): …`.
- usage: `doc update`, `doc restore` without `DOC_ID` exit 2.

### Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all clean with this change alone.

## Error paths

| Condition | Required behaviour |
|---|---|
| outside every registered root | `ProjectNotFoundError`, exit 1, nothing written |
| id of no document (unknown, a card, an issue) | `DocumentNotFoundError`, `no document with id {ID}`, exit 1 |
| a document of another project | `DocumentNotFoundError`, foreign message, exit 1, nothing written anywhere |
| `--path` outside the root / not `.md` / not a regular file | `PathOutsideProjectError` / `NotMarkdownError` / `DocumentSourceNotFoundError`, `{NEW}` as typed, exit 1, row unchanged |
| `--path` to another document's path / stem | `DuplicatePathError` / `DuplicateStemError`, exit 1, row unchanged |
| `update` race on `UNIQUE` | `sqlite3.IntegrityError` propagates, row unchanged |
| a stored `source_path` escaping the root, on `update` without `--path` | `PathOutsideProjectError`, exit 1; a `--title` given is already stored |
| `restore` with no backup | `DocumentContentLostError`, `no backup exists for document {ID}`, exit 1 |
| `restore` of an escaping `source_path`, with or without `--force` | `PathOutsideProjectError`, exit 1, nothing written |
| `restore` of a differing source without `--force` | `RestoreConflictError`, exit 1, source unchanged |
| `restore` onto a folder, or under a file | `OSError` propagates uncaught (as `brd`) |
| missing `DOC_ID`, unknown option | Typer usage error, exit 2, no envelope |

## Decisions recorded

- **`RestoreConflictError`'s text says `unlit's backup`** where `brd`'s says `brd's backup`, as the help docstrings do
  (design l. 157) and as `ProjectNotFoundError` already says `` `unlit init` `` (`board.py:253-254`): the backup belongs
  to `unlit`, so naming `brd` would be wrong. `error.type` is unchanged.
- **"Equals the backup" is tested against the stored hash** (`brd:documents.py:245`), which every sync and `doc add`
  keep equal to the backup's hash.
- **`update` writes before it syncs**: with an escaping stored path, the title is stored and the command still fails.
  Ported as is.
- **`updated_at` is bumped by any `--path` or `--title`**, even unchanged; one clock read for that write (`brd` reads it
  twice; the stored value is a now in both).
- **`restore` writes in place, not atomically**, keeping the file's mode and following a symlink, as `brd`.
- **Unknown ids**: `update`/`restore` answer `DocumentNotFoundError`, while `delete` keeps `CardNotFoundError` (02.5.1
  l. 167-168), as in `brd`.

## Not ported, with the reason

- `refs.reindex_mentions` on a stem change, `brd:test_documents.py:153-160` (`update_rename_moves_link_resolution`),
  `brd:test_project_scope.py:835+`: links subtask.
- `doc restore` uses in `brd:test_snapshot.py` and `test_single_db_migration.py`: story 6 / legacy migration.

## Out of scope

- Tags, references, links and their reindexing, `[[link]]` rendering (story 5 siblings); export/import (story 6).
- Any change to `doc add`, `doc list`, `show`, `delete` behaviour, card, issue, comment or `projects` commands,
  `terminal.py`, `main.py`, migrations, the schema, the profile, `tests/architecture/test_rules.py`, CI; `uv tool
  install`, `~/.local`, the `brd` repository.

## For the planner

Two tasks fit, each passing the gates alone: (1) `doc update`: `DocumentNotFound`, `_require`, the shared path and
uniqueness checks, `DocumentRepo.amend` with adapter and fake, `UpdateDocument`, `Amended`/`Untracked`,
`update_document`, the CLI command, the shared `abroad` and refusal helpers, its tables, adapter, rendering and
acceptance tests; (2) `doc restore`: `ContentLost`, `RestoreConflict`, `restore_step`, `SourceFiles.write` with
`LocalFiles.write_bytes`, adapter and fake, `RestoreDocument`, `Restored`/`Unbacked`/`Diverged`, `restore_document`, the
CLI command and its tests. Every new `Result` variant has its table row in the same task (`scenario-coverage`); every
new name a test reaches in the same task (`dead-code`). Lines up to 140; no `#` comments; `xarch where` before each new
file. Review Focus should weigh: `--path` naming the document's own file or a case-only rename; a foreign id with a bad
`--path` (ownership first); a symlink at the source on restore; a restore with no backup but a matching source; an
update of one document leaving the others' backups untouched.

---

# 02.5.2 board: `doc update` and `doc restore` — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add `unlit doc update DOC_ID [--path NEW] [--title TITLE]` (record a move/rename and/or a title, then sync that one document) and `unlit doc restore DOC_ID [--force]` (write the backup back to the source), in JSON and as `--pretty`/`--human` text, exactly as `brd` does.

**Architecture:** The domain gains three errors (`DocumentNotFound`, `ContentLost`, `RestoreConflict`). One pure rule goes in `application/logic/restore_step.py`. `DocumentRepo` gains `amend` (adapter: one `BEGIN IMMEDIATE` `UPDATE`), `SourceFiles` gains `write` (adapter over a new non-atomic `LocalFiles.write_bytes`), both with fakes. `DocumentService` gains `update` and `restore`, sharing a private `_require` (exists, then owned) and a private `_placed` (the path rules and uniqueness, shared with `add`, the document's own id excluded for `update`). The controller maps the errors to five new `Result` variants; `unlit/cli/commands/documents.py` gains the two commands, and `board.py` exposes the `Abroad` refusal as `abroad(...)`.

**Tech Stack:** Python 3.13, Typer 0.29, SQLite (`unlit.platform.sql.client.SqliteClient`), pytest, ruff, `xarch` (architecture checker).

**Spec:** `docs/superpowers/specs/02-5-2-board-doc-update-f0f0b597.md` (prepended above).

## Global Constraints

- Gates, all clean after **every** task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Run `uv run xarch where <path>` before creating each new file. The planner ran it for `unlit/modules/board/application/logic/restore_step.py`: pure, no I/O, no clock, may import its module's `application/logic/` and `domain/` and `kernel/`; tested at `tests/modules/board/application/logic/test_restore_step.py` (unit). Services, controller, adapters and logic never call `.resolve()`, `.absolute()`, `Path.cwd`, `os.path.realpath`; `platform/` and `cli/` may. `platform/` has no test folder: `LocalFiles.write_bytes` is proved by the adapter test.
- Where a step creates a file or edits an import list, run `uv run ruff check --fix` to settle import order (isort, case-insensitive) before the gates.
- No `#` comments in `unlit/` or `tests/`. Docstrings state a contract only. No new runtime dependency. Lines are at most 140 characters.
- No change to `unlit/bootstrap/app.py`, `unlit/cli/terminal.py`, `unlit/bootstrap/main.py`, migrations, the schema, the profile, `tests/architecture/test_rules.py`, `tests/cli/conftest.py`. No loosening, no baseline. Do not push, do not run `uv tool install`, do not touch `~/.local`. Never use `pkill`/`killall`; stop a stuck run with `timeout`.
- `brd`'s error class names (`ProjectNotFoundError`, `DocumentNotFoundError`, `PathOutsideProjectError`, `NotMarkdownError`, `DocumentSourceNotFoundError`, `DuplicatePathError`, `DuplicateStemError`, `DocumentContentLostError`, `RestoreConflictError`) appear only in `cli/`. `cli/` imports `contract/`, never `domain/`.
- Exact messages:
  - `no registered project at or above {start}; run `unlit init` there`
  - `no document with id {ID}`
  - `no document with id {ID} in this project; it belongs to project {owner.name} ({owner.id})` (`foreign_message("document", ID, owner)`)
  - `{NEW} is outside the project root {real root}` (`--path`, as typed); `{source_path} is outside the project root {real root}` (stored path)
  - `{NEW} is not a .md file`; `{NEW} does not exist`
  - `{source_path} is already registered as document {id}`
  - `a document named {stem!r} is already registered ({source_path}); rename one of the files so [[{stem}]] stays unambiguous`
  - `no backup exists for document {ID}`
  - `{source_path} exists and differs from unlit's backup; pass --force to overwrite it`
- Check order for `doc update`: current project → document exists (`DocumentNotFound`) → owned (`DocumentInOtherProject`) → when `--path`: outside the root → not `.md` → not a regular file → same `source_path` in this project, other than itself → same stem (ASCII case-insensitive), other than itself → when `--path` or `--title`: one `amend` with `updated_at` = now → sync that one document (a stored path escaping the root → `PathOutsideProject`).
- Check order for `doc restore`: current project → exists → owned → backup present (`ContentLost`) → stored path inside the real root (`PathOutsideProject`, also with `--force`) → source hash: absent → write; equals the **stored** hash → no write; differs without `--force` → `RestoreConflict`; differs with `--force` → write. The write is in place (`Path.write_bytes`), parents created; no sync; the row unchanged; answer state `"ok"` and the backup's text as content.
- Help texts, verbatim. `update`: docstring `Sync unlit's backup after editing a document (run this after every edit).`; `DOC_ID` help `Document id.`; `--path` help `Record a move/rename to this path.`; `--title` help `New title.`. `restore`: docstring `Write unlit's backup back to the document's source path.`; `DOC_ID` help `Document id.`; `--force` help `Overwrite a source file that differs.`. Both have `--pretty/--human`, help `Human-readable output.`. `unlit doc --help` lists `add`, `list`, `update`, `restore` in that order (Typer 0.29 keeps registration order).
- `--pretty` text: `doc update`, `doc restore`: `str()` of the summary dict on one line. Refusals: `Error ({type}): {message}`, exit 1.
- A use-case table is `pytest.mark.parametrize("given, when, then", [pytest.param(..., id="...")])`; each row's `then` is written as a `Result` variant call (`Amended(...)`, `Untracked(...)`), never as a helper returning one (`scenario-coverage`). `brd` origins go in ids; no branches in a test body; literal ids.
- A test file never imports another test file's test-only names or a `_`-prefixed name.

## Review Focus

1. **A refused `--path` given together with `--title`** (`doc update ID --path notes.txt --title New`) must store neither the path nor the title, since every check precedes the one write. Pinned in Task 1 by the `REFUSED` rows of `test_a_refused_update_writes_nothing` (each carries `"New"`) and by the acceptance refusal test (each run passes `--title New`).
2. **`--path` naming a symlink inside the root**: to a file inside, it records the target's path and stem; to a file outside, it is refused naming the path as typed. Pinned in Task 1 by two rows of the update table and the `docs/link.md` row of the acceptance refusal test.
3. **A symlink at a document's stored path on restore**: to a file inside, the target is compared and written and the link stays a link; to a file outside, `PathOutsideProjectError` even with `--force`, nothing written. Pinned in Task 2 by restore-table rows, a standalone fake test and the `LocalSourceFiles.write` symlink test.
4. **`doc restore --force` on a source that already matches** must write nothing (the file's mtime is kept). Pinned in Task 2 by a restore-table row and the acceptance restore test (mtime set with `os.utime`, then compared).
5. **`doc update --path` naming a folder called `dir.md`** must be `DocumentSourceNotFoundError`, row unchanged. Pinned in Task 1 by the `dir.md` row of the acceptance refusal test.

Also pinned, from the spec's own list: `--path` naming the document's own file or a case-only rename (Task 1 table), a foreign id with a bad `--path` (Task 1 table, ownership first), a restore with no backup but a matching source (Task 2 table), an update leaving the other documents' backups untouched (Task 1 standalone test).

---

## File map

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/board/domain/errors.py` | 1, 2 | `DocumentNotFound` (1); `ContentLost`, `RestoreConflict` (2) |
| `unlit/modules/board/application/logic/restore_step.py` (new) | 2 | `restore_step` |
| `unlit/modules/board/application/ports/document_repo.py` | 1 | `amend` |
| `unlit/modules/board/application/ports/source_files.py` | 2 | `write` |
| `unlit/platform/files.py` | 2 | `LocalFiles.write_bytes` |
| `unlit/modules/board/adapters/db_document_repo.py` | 1 | `amend` |
| `unlit/modules/board/adapters/local_source_files.py` | 2 | `write` |
| `unlit/modules/board/application/services/document_service.py` | 1, 2 | `_require`, `_placed`, `update` (1); `restore` (2) |
| `unlit/modules/board/contract/commands.py`, `results.py`, `__init__.py` | 1, 2 | `UpdateDocument`, `Amended`, `Untracked`, `UpdateDocumentResult` (1); `RestoreDocument`, `Restored`, `Unbacked`, `Diverged`, `RestoreDocumentResult` (2) |
| `unlit/modules/board/application/controller.py` | 1, 2 | `update_document` (1); `restore_document` (2) |
| `unlit/cli/commands/board.py` | 1 | public `abroad`, used by `delete` |
| `unlit/cli/commands/documents.py` | 1, 2 | `_misplaced`, `_untracked`, `update` (1); `restore` (2) |
| `tests/fakes/fake_document_repo.py` | 1 | `amend` |
| `tests/fakes/fake_source_files.py` | 2 | `write` |
| `tests/modules/board/application/test_update_document.py` (new) | 1 | `UpdateDocumentResult` table and plain tests |
| `tests/modules/board/application/test_restore_document.py` (new) | 2 | `RestoreDocumentResult` table and plain tests |
| `tests/modules/board/application/logic/test_restore_step.py` (new) | 2 | the pure rule |
| `tests/modules/board/adapters/test_db_document_repo.py` | 1 | `amend` |
| `tests/modules/board/adapters/test_local_source_files.py` | 2 | `write` |
| `tests/cli/commands/test_documents.py` | 1, 2 | rendering, sent commands, usage, help |
| `tests/acceptance/test_documents.py` | 1, 2 | end to end |

---

### Task 1: `unlit doc update`

**Files:**
- Modify: `unlit/modules/board/domain/errors.py` (append after `DocumentInOtherProject`, line 168-172)
- Modify: `unlit/modules/board/application/ports/document_repo.py` (add `amend` after `revise`, line 28-30)
- Modify: `unlit/modules/board/adapters/db_document_repo.py` (add `amend` after `revise`, line 40-48)
- Modify: `unlit/modules/board/application/services/document_service.py` (whole file shown)
- Modify: `unlit/modules/board/contract/commands.py` (append), `unlit/modules/board/contract/results.py` (append variants after `Abroad`, union at the end), `unlit/modules/board/contract/__init__.py`
- Modify: `unlit/modules/board/application/controller.py` (imports; method after `list_documents`, line 363-370)
- Modify: `unlit/cli/commands/board.py` (`delete` line 186-187; new `abroad` after `elsewhere`, line 265-266)
- Modify: `unlit/cli/commands/documents.py` (whole file shown)
- Modify: `tests/fakes/fake_document_repo.py` (add `amend` after `revise`)
- Create: `tests/modules/board/application/test_update_document.py`
- Modify: `tests/modules/board/adapters/test_db_document_repo.py` (append)
- Modify: `tests/cli/commands/test_documents.py` (imports, constants, appended tests, the group-help test replaced)
- Modify: `tests/acceptance/test_documents.py` (appended tests; the outside-every-project parametrize extended)

**Interfaces:**
- Consumes (existing): `document_path(typed: Path, candidate: Path, root: Path) -> tuple[str, str]`; `require_inside(shown: str, candidate: Path, root: Path) -> None`; `DocumentService._sync(document, owner, root) -> DocumentDetail`; `CardRepo.owner(entity_id) -> Owner | None`; `DocumentRepo.get/at_path/named`; `foreign_message(what, item_id, owner) -> str`, `document_summary(detail) -> dict`, `escaped(...)`, `outside(...)` in `unlit/cli/commands/board.py`; test helpers `wired(**given) -> Wired` (`.board`, `.documents`, `.sources`, `.backups`), `controller(**given)`; builders `a_doc(id, source_path, title, content_hash, created_at, updated_at)`, `a_doc_detail(document, state, content, owner)`, `a_card()`, `HOME`, `AWAY`, `ROOT` (`/r/home`), `AWAY_ROOT` (`/r/away`), `D1_ID`, `D2_ID`, `DA_ID`, `C1_ID`, `NOW`.
- Produces: `DocumentNotFound(document_id: str)` (`.document_id`); `DocumentRepo.amend(document: Document) -> None`; `DocumentService.update(cwd: Path, document_id: str, path: Path | None, title: str | None) -> DocumentDetail`; `DocumentService._require(project: Owner, document_id: str) -> Document`; `DocumentService._placed(project: Owner, root: Path, cwd: Path, path: Path, own_id: str | None) -> tuple[str, str, bytes]`; `UpdateDocument(cwd: Path, document_id: str, path: Path | None, title: str | None)`; `Amended(detail: DocumentDetail)`; `Untracked(document_id: str)`; `UpdateDocumentResult = Amended | Outside | Untracked | Abroad | Escaped | Plain | Sourceless | Taken | Ambiguous`; `BoardController.update_document(cmd: UpdateDocument) -> UpdateDocumentResult`; `abroad(document_id: str, owner: Owner, *, pretty: bool = False) -> NoReturn` in `unlit/cli/commands/board.py`; `_untracked(document_id: str, *, pretty: bool) -> NoReturn` and `_DocId` in `unlit/cli/commands/documents.py` (Task 2 reuses both).

- [ ] **Step 1: Write the failing use-case table**

Run `uv run xarch where tests/modules/board/application/test_update_document.py` (integration tier). Create `tests/modules/board/application/test_update_document.py`:

```python
"""Use case: record a document's move or new title, then sync that one document."""
import hashlib
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import Wired, controller, wired
from tests.modules.board.builders import (
    AWAY,
    AWAY_ROOT,
    C1_ID,
    D1_ID,
    D2_ID,
    DA_ID,
    HOME,
    NOW,
    ROOT,
    a_card,
    a_doc,
    a_doc_detail,
)
from unlit.modules.board.contract import (
    Abroad,
    Ambiguous,
    Amended,
    Document,
    Escaped,
    Outside,
    Plain,
    Sourceless,
    Taken,
    Untracked,
    UpdateDocument,
)

X = b"x"
X_HASH = hashlib.sha256(X).hexdigest()
V2 = b"v2"
V2_HASH = hashlib.sha256(V2).hexdigest()
STAMP = NOW.isoformat()
OLD_AT = ROOT / "docs" / "old.md"
OUT = Path("/elsewhere/x.md")
KEPT = {D1_ID: X}


def _d1(source_path: str = "docs/old.md", title: str | None = None, content_hash: str = X_HASH, updated_at: str | None = None) -> Document:
    return a_doc(D1_ID, source_path, title, content_hash, updated_at=updated_at)


D1 = _d1()
DA = a_doc(DA_ID, "docs/notes.md", content_hash=X_HASH)
D2_AT_B = a_doc(D2_ID, "docs/b.md", content_hash=X_HASH)
D2_AT_A = a_doc(D2_ID, "docs/a.md", content_hash=X_HASH)
HOME_D1 = ((HOME.id, D1),)
BOTH = ((HOME.id, D1), (AWAY.id, DA))
ESCAPING = ((HOME.id, _d1("../outside.md")),)


def _given(*paths: str, documents=HOME_D1, backups=KEPT, **more) -> dict:
    return {"documents": documents, "sources": {ROOT / path: X for path in paths}, "backups": backups, **more}


AWAY_GIVEN = {"documents": BOTH, "sources": {OLD_AT: X, AWAY_ROOT / "docs" / "notes.md": V2}, "backups": {D1_ID: X, DA_ID: X}}
TAKEN_GIVEN = _given("docs/old.md", "docs/b.md", documents=((HOME.id, D1), (HOME.id, D2_AT_B)))
STEM_GIVEN = _given("docs/old.md", "docs/a.md", "other/a.md", documents=((HOME.id, D1), (HOME.id, D2_AT_A)))
ESCAPING_GIVEN = {"documents": ESCAPING, "sources": {Path("/r/outside.md"): X}, "backups": KEPT}
LINKED_OUT = {**_given(), "sources": {OUT: X}, "links": {ROOT / "docs" / "link.md": OUT}}


@pytest.mark.parametrize("given, when, then", [
    pytest.param(_given("docs/new.md"), UpdateDocument(ROOT, D1_ID, ROOT / "docs" / "new.md", None),
                 Amended(a_doc_detail(_d1("docs/new.md", "old", updated_at=STAMP), "ok", "x")),
                 id="rename: path and stem, the title kept (brd test_documents.py:145)"),
    pytest.param(_given("docs/new.md"), UpdateDocument(ROOT / "src", D1_ID, Path("../docs/new.md"), None),
                 Amended(a_doc_detail(_d1("docs/new.md", "old", updated_at=STAMP), "ok", "x")), id="a relative --path from a subdirectory"),
    pytest.param(_given("docs/old.md"), UpdateDocument(ROOT, D1_ID, None, "Better"),
                 Amended(a_doc_detail(_d1(title="Better", updated_at=STAMP), "ok", "x")), id="title only (brd test_documents.py:171)"),
    pytest.param(_given("docs/old.md"), UpdateDocument(ROOT, D1_ID, None, ""),
                 Amended(a_doc_detail(_d1(title="", updated_at=STAMP), "ok", "x")), id="an empty title is stored"),
    pytest.param(_given("docs/old.md"), UpdateDocument(ROOT, D1_ID, None, "old"),
                 Amended(a_doc_detail(_d1(updated_at=STAMP), "ok", "x")), id="the same title still bumps updated_at"),
    pytest.param(_given("docs/old.md"), UpdateDocument(ROOT, D1_ID, None, None), Amended(a_doc_detail(D1, "ok", "x")),
                 id="sync only, unchanged (brd test_cli_docs.py:46)"),
    pytest.param({"documents": HOME_D1, "sources": {OLD_AT: V2}, "backups": KEPT}, UpdateDocument(ROOT, D1_ID, None, None),
                 Amended(a_doc_detail(_d1(content_hash=V2_HASH, updated_at=STAMP), "updated", "v2")), id="sync only, edited"),
    pytest.param(_given(), UpdateDocument(ROOT, D1_ID, None, None), Amended(a_doc_detail(D1, "missing", "x")), id="sync only, missing"),
    pytest.param(_given(backups={}), UpdateDocument(ROOT, D1_ID, None, None), Amended(a_doc_detail(D1, "lost", None)),
                 id="sync only, lost"),
    pytest.param(_given("docs/b.md"), UpdateDocument(ROOT, D1_ID, Path("docs/b.md"), "Bee"),
                 Amended(a_doc_detail(_d1("docs/b.md", "Bee", updated_at=STAMP), "ok", "x")),
                 id="rename and title together (brd test_cli_docs.py:51)"),
    pytest.param(_given("docs/old.md"), UpdateDocument(ROOT, D1_ID, Path("docs/old.md"), None),
                 Amended(a_doc_detail(_d1(updated_at=STAMP), "ok", "x")), id="its own current path again"),
    pytest.param(_given("docs/Old.md"), UpdateDocument(ROOT, D1_ID, Path("docs/Old.md"), None),
                 Amended(a_doc_detail(_d1("docs/Old.md", "old", updated_at=STAMP), "ok", "x")), id="a stem's case only"),
    pytest.param(_given("elsewhere/qnotes.md", documents=((HOME.id, D1), (AWAY.id, a_doc(DA_ID, "docs/qnotes.md", content_hash=X_HASH)))),
                 UpdateDocument(ROOT, D1_ID, Path("elsewhere/qnotes.md"), None),
                 Amended(a_doc_detail(_d1("elsewhere/qnotes.md", "old", updated_at=STAMP), "ok", "x")),
                 id="a stem another project holds (brd test_project_scope.py:680)"),
    pytest.param(_given("docs/real.md", links={ROOT / "docs" / "link.md": ROOT / "docs" / "real.md"}),
                 UpdateDocument(ROOT, D1_ID, Path("docs/link.md"), None),
                 Amended(a_doc_detail(_d1("docs/real.md", "old", updated_at=STAMP), "ok", "x")),
                 id="a symlink inside to a file inside records the target"),
    pytest.param({"current": None}, UpdateDocument(Path("/elsewhere"), D1_ID, None, None), Outside("/elsewhere"),
                 id="outside every project"),
    pytest.param(_given(), UpdateDocument(ROOT, "nope", None, None), Untracked("nope"), id="unknown (brd test_documents.py:177)"),
    pytest.param({"cards": ((HOME.id, a_card()),)}, UpdateDocument(ROOT, C1_ID, None, None), Untracked(C1_ID), id="a card's id"),
    pytest.param(AWAY_GIVEN, UpdateDocument(ROOT, DA_ID, None, "x"), Abroad(DA_ID, AWAY),
                 id="foreign, title (brd test_project_scope.py:688)"),
    pytest.param({**AWAY_GIVEN, "sources": {OLD_AT: X, ROOT / "docs" / "moved.md": X}},
                 UpdateDocument(ROOT, DA_ID, Path("docs/moved.md"), None), Abroad(DA_ID, AWAY), id="foreign, path"),
    pytest.param(AWAY_GIVEN, UpdateDocument(ROOT, DA_ID, None, None), Abroad(DA_ID, AWAY), id="foreign, sync only"),
    pytest.param(AWAY_GIVEN, UpdateDocument(ROOT, DA_ID, Path("notes.txt"), None), Abroad(DA_ID, AWAY), id="foreign before the path rules"),
    pytest.param(_given(), UpdateDocument(ROOT, D1_ID, OUT, None), Escaped("/elsewhere/x.md", "/r/home"), id="--path outside the root"),
    pytest.param(LINKED_OUT, UpdateDocument(ROOT, D1_ID, Path("docs/link.md"), None), Escaped("docs/link.md", "/r/home"),
                 id="--path through a symlink inside to a file outside, named as typed"),
    pytest.param(_given("notes.txt"), UpdateDocument(ROOT, D1_ID, Path("notes.txt"), None), Plain("notes.txt"), id="--path not markdown"),
    pytest.param(_given(), UpdateDocument(ROOT, D1_ID, Path("docs/ghost.md"), None), Sourceless("docs/ghost.md"), id="--path absent"),
    pytest.param(TAKEN_GIVEN, UpdateDocument(ROOT, D1_ID, Path("docs/b.md"), None), Taken("docs/b.md", D2_ID), id="--path taken"),
    pytest.param(STEM_GIVEN, UpdateDocument(ROOT, D1_ID, Path("other/a.md"), None), Ambiguous("a", "docs/a.md"),
                 id="--path to a taken stem (brd test_documents.py:163)"),
    pytest.param(ESCAPING_GIVEN, UpdateDocument(ROOT, D1_ID, None, None), Escaped("../outside.md", "/r/home"),
                 id="a stored path escaping the root (brd test_documents.py:234)"),
])
def test_update_document(given, when, then):
    assert controller(**given).update_document(when) == then


def _held(wiring: Wired) -> tuple:
    return (wiring.documents.in_project(HOME.id), wiring.documents.in_project(AWAY.id), dict(wiring.backups.stored),
            dict(wiring.sources.files))


@pytest.mark.parametrize("given, when", [
    pytest.param(AWAY_GIVEN, UpdateDocument(ROOT, DA_ID, None, "New"), id="foreign, title (brd test_project_scope.py:707)"),
    pytest.param(AWAY_GIVEN, UpdateDocument(ROOT, DA_ID, Path("docs/old.md"), None), id="foreign, path"),
    pytest.param(AWAY_GIVEN, UpdateDocument(ROOT, DA_ID, None, None), id="foreign, sync only"),
    pytest.param(_given("docs/old.md"), UpdateDocument(ROOT, D1_ID, OUT, "New"), id="outside the root, with a title"),
    pytest.param(_given("docs/old.md", "notes.txt"), UpdateDocument(ROOT, D1_ID, Path("notes.txt"), "New"),
                 id="not markdown, with a title"),
    pytest.param(_given("docs/old.md"), UpdateDocument(ROOT, D1_ID, Path("docs/ghost.md"), "New"), id="absent, with a title"),
    pytest.param(TAKEN_GIVEN, UpdateDocument(ROOT, D1_ID, Path("docs/b.md"), "New"), id="taken path, with a title"),
    pytest.param(STEM_GIVEN, UpdateDocument(ROOT, D1_ID, Path("other/a.md"), "New"), id="taken stem, with a title"),
    pytest.param(ESCAPING_GIVEN, UpdateDocument(ROOT, D1_ID, None, None), id="a stored path escaping the root"),
])
def test_a_refused_update_writes_nothing(given, when):
    wiring = wired(**given)
    before = _held(wiring)
    wiring.board.update_document(when)
    assert _held(wiring) == before


def test_an_edited_source_is_backed_up_by_update():
    wiring = wired(documents=HOME_D1, sources={OLD_AT: V2}, backups=KEPT)
    wiring.board.update_document(UpdateDocument(ROOT, D1_ID, None, None))
    assert wiring.backups.stored == {D1_ID: V2}


def test_a_renamed_document_is_found_at_its_new_path_and_stem():
    wiring = wired(**_given("docs/new.md"))
    wiring.board.update_document(UpdateDocument(ROOT, D1_ID, Path("docs/new.md"), None))
    renamed = _d1("docs/new.md", "old", updated_at=STAMP)
    assert (wiring.documents.in_project(HOME.id), wiring.documents.named(HOME.id, "NEW"), wiring.documents.named(HOME.id, "old")) == (
        (renamed,), renamed, None)


def test_update_syncs_only_its_own_document():
    wiring = wired(documents=((HOME.id, D1), (HOME.id, D2_AT_B)), sources={OLD_AT: X, ROOT / "docs" / "b.md": V2},
                   backups={D1_ID: X, D2_ID: X})
    wiring.board.update_document(UpdateDocument(ROOT, D1_ID, None, None))
    assert (wiring.documents.get(D2_ID), wiring.backups.stored) == (D2_AT_B, {D1_ID: X, D2_ID: X})


def test_a_title_is_stored_before_an_escaping_stored_path_fails_the_sync():
    wiring = wired(**ESCAPING_GIVEN)
    assert (wiring.board.update_document(UpdateDocument(ROOT, D1_ID, None, "Better")), wiring.documents.get(D1_ID)) == (
        Escaped("../outside.md", "/r/home"), _d1("../outside.md", "Better", updated_at=STAMP))
```

- [ ] **Step 2: Run it to verify it fails**

Run: `timeout 300 uv run pytest tests/modules/board/application/test_update_document.py -q`
Expected: FAIL at collection with `ImportError: cannot import name 'Amended' from 'unlit.modules.board.contract'`.

- [ ] **Step 3: Add the domain error**

Append to `unlit/modules/board/domain/errors.py`:

```python


class DocumentNotFound(Exception):
    def __init__(self, document_id: str) -> None:
        super().__init__(document_id)
        self.document_id = document_id
```

- [ ] **Step 4: Add the command, the variants and the union to the contract**

Append to `unlit/modules/board/contract/commands.py`:

```python


@dataclass(frozen=True)
class UpdateDocument:
    cwd: Path
    document_id: str
    path: Path | None
    title: str | None
```

In `unlit/modules/board/contract/results.py`, insert after the `Abroad` class (before `AddCardResult = ...`):

```python
@dataclass(frozen=True)
class Amended:
    detail: DocumentDetail


@dataclass(frozen=True)
class Untracked:
    document_id: str


```

and append at the very end, after `ListDocumentsResult = ...`:

```python
UpdateDocumentResult = Amended | Outside | Untracked | Abroad | Escaped | Plain | Sourceless | Taken | Ambiguous
```

In `unlit/modules/board/contract/__init__.py`: add `UpdateDocument` to the `contract.commands` import list (after `UpdateCard`); add `Amended`, `Untracked` and `UpdateDocumentResult` to the `contract.results` import list (`Amended` after `Ambiguous`, `Untracked` after `Unreasoned`, `UpdateDocumentResult` after `Updated`); in `__all__` add `"UpdateDocument"` after `"ListDocuments"`, `"Amended"` and `"Untracked"` after `"Abroad"`, and `"UpdateDocumentResult"` after `"ListDocumentsResult"`. Then run `uv run ruff check --fix unlit/modules/board/contract/__init__.py`.

- [ ] **Step 5: Add `amend` to the port and the fake**

In `unlit/modules/board/application/ports/document_repo.py`, insert after `revise`:

```python
    def amend(self, document: Document) -> None:
        """Store the `title`, `source_path`, `stem` and `updated_at` of `document` for the document whose id is
        `document.id`, its other fields kept, in one atomic step; a second document of its project with that
        `source_path`, or with a `stem` equal without regard to ASCII case, is refused: nothing is stored and it raises."""
        ...
```

In `tests/fakes/fake_document_repo.py`, insert after `revise`:

```python
    def amend(self, document: Document) -> None:
        project_id, _ = self._documents[document.id]
        others = [kept for kept in self.in_project(project_id) if kept.id != document.id]
        if any(kept.source_path == document.source_path or _folded(kept.stem) == _folded(document.stem) for kept in others):
            raise ValueError(f"document {document.id} repeats a path or a stem of project {project_id}")
        self._documents[document.id] = (project_id, document)
        self._cards.hold(project_id, document.id, "document", document.title, None)
```

- [ ] **Step 6: Add `update` to the service, sharing the path rules with `add`**

Replace `unlit/modules/board/application/services/document_service.py` with:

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
from unlit.modules.board.application.ports.card_repo import CardRepo
from unlit.modules.board.application.ports.current_project import CurrentProject
from unlit.modules.board.application.ports.document_backups import DocumentBackups
from unlit.modules.board.application.ports.document_repo import DocumentRepo
from unlit.modules.board.application.ports.source_files import SourceFiles
from unlit.modules.board.domain.errors import (
    CardNotFound,
    DocumentInOtherProject,
    DocumentNotFound,
    DuplicatePath,
    DuplicateStem,
    SourceNotFound,
)
from unlit.modules.board.domain.published import Document, DocumentDetail, Owner

_GONE = ("missing", "lost")


class DocumentService:
    def __init__(self, documents: DocumentRepo, sources: SourceFiles, backups: DocumentBackups, current: CurrentProject,
                 clock: Clock, ids: IdSource, cards: CardRepo) -> None:
        self._documents = documents
        self._sources = sources
        self._backups = backups
        self._current = current
        self._clock = clock
        self._ids = ids
        self._cards = cards

    def add(self, cwd: Path, path: Path, title: str | None) -> DocumentDetail:
        project = self._project(cwd)
        source_path, stem, data = self._placed(project, self._root(project), cwd, path, None)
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
        return DocumentDetail(document=document, state=state, content=None if text is None else decoded(text), owner=owner)
```

- [ ] **Step 7: Add `update_document` to the controller**

In `unlit/modules/board/application/controller.py`, add `Amended`, `Untracked`, `UpdateDocument` and `UpdateDocumentResult` to the `unlit.modules.board.contract` import list and `DocumentNotFound` to the `unlit.modules.board.domain.errors` import list (run `uv run ruff check --fix unlit/modules/board/application/controller.py` to sort them). Append after `list_documents`:

```python

    def update_document(self, cmd: UpdateDocument) -> UpdateDocumentResult:
        try:
            detail = self._documents.update(cmd.cwd, cmd.document_id, cmd.path, cmd.title)
        except NoCurrentProject as error:
            return Outside(error.start)
        except DocumentNotFound as error:
            return Untracked(error.document_id)
        except DocumentInOtherProject as error:
            return Abroad(error.document_id, error.owner)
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
        return Amended(detail)
```

- [ ] **Step 8: Run the use-case tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/board/application/ -q`
Expected: PASS (the new file and every existing use-case file, `test_add_document.py` included, proving the `_placed` refactor kept `add`).

- [ ] **Step 9: Write the failing adapter tests for `amend`**

Append to `tests/modules/board/adapters/test_db_document_repo.py`:

```python


def test_amend_stores_title_path_stem_and_updated_at_and_keeps_hash_and_created_at(repo: DbDocumentRepo, client: SqliteClient):
    repo.add(HOME.id, NOTES)
    repo.add(HOME.id, A)
    repo.amend(replace(NOTES, title="Moved", source_path="other/moved.md", stem="moved", content_hash="ignored", created_at=EARLY,
                       updated_at=LATER))
    kept = replace(NOTES, title="Moved", source_path="other/moved.md", stem="moved", updated_at=LATER)
    cards = DbCardRepo(client)
    assert (repo.get(NOTES.id), repo.in_project(HOME.id), cards.graph()[NOTES.id], cards.owner(NOTES.id)) == (
        kept, (A, kept), Node(kind="document", title="Moved", owner=HOME, status=None), HOME)


@pytest.mark.parametrize("amended", [
    pytest.param(replace(NOTES, source_path="docs/a.md", stem="other"), id="another document's path"),
    pytest.param(replace(NOTES, source_path="other/A.md", stem="A"), id="another document's stem under NOCASE"),
])
def test_amend_onto_another_documents_path_or_stem_raises_and_keeps_the_row(repo: DbDocumentRepo, amended):
    repo.add(HOME.id, NOTES)
    repo.add(HOME.id, A)
    with pytest.raises(sqlite3.IntegrityError):
        repo.amend(amended)
    assert repo.get(NOTES.id) == NOTES


@pytest.mark.parametrize("amended", [
    pytest.param(replace(A, source_path="docs/notes.md", stem="notes"), id="another project's path and stem"),
    pytest.param(replace(A, source_path="docs/A.md", stem="A"), id="its own stem in another case"),
])
def test_amend_to_a_path_or_stem_no_other_document_of_its_project_holds_is_stored(repo: DbDocumentRepo, amended):
    repo.add(AWAY.id, FAR)
    repo.add(HOME.id, A)
    repo.amend(amended)
    assert (repo.get(A.id), repo.get(FAR.id)) == (amended, FAR)
```

- [ ] **Step 10: Run them to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/board/adapters/test_db_document_repo.py -q`
Expected: FAIL with `AttributeError: 'DbDocumentRepo' object has no attribute 'amend'`.

- [ ] **Step 11: Implement `DbDocumentRepo.amend`**

In `unlit/modules/board/adapters/db_document_repo.py`, insert after `revise`:

```python
    def amend(self, document: Document) -> None:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                connection.execute("UPDATE documents SET title = ?, source_path = ?, stem = ?, updated_at = ? WHERE id = ?",
                                   (document.title, document.source_path, document.stem, document.updated_at, document.id))
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
```

- [ ] **Step 12: Run the adapter tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/board/adapters/test_db_document_repo.py -q`
Expected: PASS.

- [ ] **Step 13: Write the failing rendering tests**

In `tests/cli/commands/test_documents.py`: add `Abroad`, `Amended`, `Untracked` and `UpdateDocument` to the `unlit.modules.board.contract` import list (sorted by `uv run ruff check --fix`). After the `HOME = ...` line add:

```python
AWAY = Owner(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away")
```

After `LIST_REFUSALS = [...]` add:

```python
FOUND_REFUSALS = [
    pytest.param(Untracked("nope"), "DocumentNotFoundError", "no document with id nope", id="no such document (brd documents.py:86)"),
    pytest.param(Abroad(DOC.id, AWAY), "DocumentNotFoundError",
                 f"no document with id {DOC.id} in this project; it belongs to project away ({AWAY.id})",
                 id="another project's document (brd documents.py:86)"),
]
UPDATE_REFUSALS = [*ADD_REFUSALS, *FOUND_REFUSALS]
```

Replace `test_the_doc_group_help_names_itself_and_its_commands_in_order` with:

```python
def test_the_doc_group_help_names_itself_and_its_commands_in_order(client):
    shown = _plain(client()(["doc", "--help"]).output)
    bare = _plain(client()(["doc"]).output)
    order = [shown.index(text) for text in ("Register a markdown file as a document", "List documents, syncing each backup first.",
                                            "Sync unlit's backup")]
    group = "Register and track markdown documents."
    assert (group in shown, group in bare, order == sorted(order)) == (True, True, True)
```

Append:

```python


def test_an_updated_document_is_one_line_of_its_summary_in_order(client):
    shown = client(board=_board(update_document=lambda cmd: Amended(OK)))(["doc", "update", DOC.id]).output
    document = json.loads(shown)
    assert (shown.count("\n"), list(document["data"]), document) == (1, KEYS, {"ok": True, "data": SUMMARY})


@pytest.mark.parametrize("result, type, message", UPDATE_REFUSALS)
def test_update(client, result, type, message):
    assert client(board=_board(update_document=lambda cmd: result))(["doc", "update", "D"]).output == _error(type, message)


@pytest.mark.parametrize("flag", FLAGS)
def test_pretty_update_is_the_python_text_of_the_summary(client, flag):
    assert client(board=_board(update_document=lambda cmd: Amended(OK)))(["doc", "update", "D", flag]).output == str(SUMMARY) + "\n"


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, type, message", UPDATE_REFUSALS)
def test_a_pretty_refused_update_is_one_error_line(client, flag, result, type, message):
    shown = client(board=_board(update_document=lambda cmd: result))(["doc", "update", "D", flag]).output
    assert shown == f"Error ({type}): {message}\n"


@pytest.mark.parametrize("args, sent", [
    pytest.param(["D"], lambda cwd: UpdateDocument(cwd, "D", None, None), id="the id alone is a sync"),
    pytest.param(["D", "--path", "docs/b.md"], lambda cwd: UpdateDocument(cwd, "D", Path("docs/b.md"), None), id="a path as typed"),
    pytest.param(["D", "--path", "../b.md"], lambda cwd: UpdateDocument(cwd, "D", Path("../b.md"), None), id="dot-dot kept, not resolved"),
    pytest.param(["D", "--title", "Bee"], lambda cwd: UpdateDocument(cwd, "D", None, "Bee"), id="a title"),
    pytest.param(["D", "--title", ""], lambda cwd: UpdateDocument(cwd, "D", None, ""), id="an empty title is sent as it is"),
    pytest.param(["D", "--path", "docs/b.md", "--title", "Bee"], lambda cwd: UpdateDocument(cwd, "D", Path("docs/b.md"), "Bee"),
                 id="a path and a title"),
])
def test_update_sends_the_resolved_working_directory_the_id_and_the_options(client, tmp_path: Path, monkeypatch, args, sent):
    monkeypatch.chdir(tmp_path)
    board = _board(update_document=Mock(return_value=Amended(OK)))
    client(board=board)(["doc", "update", *args])
    assert board.update_document.call_args.args == (sent(tmp_path.resolve()),)


@pytest.mark.parametrize("args, text", [
    pytest.param(["doc", "update"], "Missing argument", id="update without an id"),
    pytest.param(["doc", "update", "D", "--tag", "t"], "No such option", id="update with a tag, out of scope"),
])
def test_a_usage_error_of_update_does_not_ask_the_controller(client, args, text):
    board = _board()
    result = client(board=board)(args)
    assert (result.exit_code, text in _plain(result.output), board.update_document.called) == (2, True, False)


def test_update_help_explains_its_argument_and_options(client):
    shown = _plain(client()(["doc", "update", "--help"]).output)
    texts = ("Sync unlit's backup after editing a document (run this after every edit).", "Document id.",
             "Record a move/rename to this path.", "New title.", "Human-readable output.")
    flags = ("DOC_ID", "--path", "--title", "--pretty", "--human")
    assert ([flag in shown for flag in flags], [text in shown for text in texts]) == ([True] * 5, [True] * 5)
```

- [ ] **Step 14: Write the failing acceptance tests**

In `tests/acceptance/test_documents.py`, extend the parametrize list of `test_a_doc_command_outside_every_project_is_refused` with:

```python
    pytest.param(["doc", "update", "x"], id="update"),
```

Append:

```python


@pytest.fixture
def pair(client, root: Path, litter: Path) -> tuple[str, str]:
    _write(root / "docs" / "a.md", "x")
    _write(root / "docs" / "b.md", "y")
    _write(root / "other" / "B.md", "z")
    return _data(client(["doc", "add", "docs/a.md"]))["id"], _data(client(["doc", "add", "docs/b.md"]))["id"]


def test_doc_update_syncs_an_edit_then_records_a_rename_and_a_title(client, settings, root, home):
    source = _write(root / "docs" / "a.md", "v1")
    doc = _data(client(["doc", "add", "docs/a.md"]))["id"]
    source.write_text("v2", encoding="utf-8")
    synced = _data(client(["doc", "update", doc]))
    backup = _backup(settings, doc).read_bytes()
    source.rename(root / "docs" / "b.md")
    renamed = _data(client(["doc", "update", doc, "--path", "docs/b.md", "--title", "Bee"]))
    listed = _data(client(["doc", "list"]))[0]
    shown = _data(client(["show", doc]))
    assert (list(synced), synced["source_state"], backup, list(renamed)) == (SUMMARY_KEYS, "updated", b"v2", SUMMARY_KEYS)
    assert [(item["source_path"], item["title"], item["source_state"]) for item in (renamed, listed, shown)] == [
        ("docs/b.md", "Bee", "ok")] * 3


@pytest.mark.parametrize("path, type, message", [
    pytest.param("../elsewhere/outside.md", "PathOutsideProjectError", "../elsewhere/outside.md is outside the project root {root}",
                 id="outside the root"),
    pytest.param("docs/link.md", "PathOutsideProjectError", "docs/link.md is outside the project root {root}",
                 id="a symlink inside to a file outside"),
    pytest.param("notes.txt", "NotMarkdownError", "notes.txt is not a .md file", id="not markdown"),
    pytest.param("ghost.md", "DocumentSourceNotFoundError", "ghost.md does not exist", id="an absent file"),
    pytest.param("dir.md", "DocumentSourceNotFoundError", "dir.md does not exist", id="a folder named .md is no file"),
    pytest.param("docs/b.md", "DuplicatePathError", "docs/b.md is already registered as document {second}", id="another document's path"),
    pytest.param("other/B.md", "DuplicateStemError",
                 "a document named 'B' is already registered (docs/b.md); rename one of the files so [[B]] stays unambiguous",
                 id="another document's stem"),
])
def test_a_refused_doc_update_changes_no_row(client, settings, root, pair, path, type, message):
    first, second = pair
    before = _sql(settings, "SELECT * FROM documents ORDER BY id")
    error = _error(client(["doc", "update", first, "--path", path, "--title", "New"]))
    assert (error, _sql(settings, "SELECT * FROM documents ORDER BY id")) == (
        {"type": type, "message": message.format(root=root.resolve(), second=second)}, before)


@pytest.mark.parametrize("verb", ["update"])
def test_a_doc_command_on_an_unknown_id_or_a_cards_is_refused(client, home, verb):
    card = _data(client(["add", "--title", "Work"]))["id"]
    assert [_error(client(["doc", verb, target])) for target in ("nope", card)] == [
        {"type": "DocumentNotFoundError", "message": f"no document with id {target}"} for target in ("nope", card)]


@pytest.mark.parametrize("args", [
    pytest.param(["doc", "update"], id="update, a sync (brd test_cli.py:1224)"),
    pytest.param(["doc", "update", "--title", "Mine"], id="update with a title (brd test_project_scope.py:688)"),
    pytest.param(["doc", "update", "--path", "docs/notes.md"], id="update with a path"),
])
def test_a_doc_command_on_another_projects_document_is_refused_and_writes_nothing(client, settings, tmp_path: Path, root, away, args):
    _write(root / "docs" / "notes.md", "mine")
    far = _write(tmp_path / "away" / "docs" / "notes.md", "edited")
    row = _sql(settings, "SELECT * FROM documents WHERE id = ?", away["doc"])
    owner = away["project"]
    refused = _error(client([*args, away["doc"]]))
    assert (refused, _sql(settings, "SELECT * FROM documents WHERE id = ?", away["doc"]), _backup(settings, away["doc"]).read_bytes(),
            far.read_bytes()) == (
        {"type": "DocumentNotFoundError",
         "message": f"no document with id {away['doc']} in this project; it belongs to project away ({owner['id']})"},
        row, b"far", b"edited")


@pytest.mark.parametrize("args", [
    pytest.param(["doc", "update"], id="update without an id"),
    pytest.param(["doc", "update", "x", "--tag", "t"], id="update with a tag"),
])
def test_a_doc_command_without_its_id_or_with_an_unknown_option_is_a_usage_error(client, home, args):
    assert client(args).exit_code == 2
```

- [ ] **Step 15: Run them to verify they fail**

Run: `timeout 300 uv run pytest tests/cli/commands/test_documents.py tests/acceptance/test_documents.py -q`
Expected: FAIL: the new tests exit 2 with `No such command 'update'` (the rendering assertions and acceptance `_data`/`_error` exit-code assertions fail; the group-help test fails on `ValueError: substring not found`).

- [ ] **Step 16: Share the `Abroad` refusal in `board.py`**

In `unlit/cli/commands/board.py`, after `elsewhere(...)` add:

```python


def abroad(document_id: str, owner: Owner, *, pretty: bool = False) -> NoReturn:
    refuse("DocumentNotFoundError", foreign_message("document", document_id, owner), pretty=pretty)
```

and in `delete` replace

```python
        case Abroad(document_id, owner):
            refuse("DocumentNotFoundError", foreign_message("document", document_id, owner), pretty=pretty)
```

with

```python
        case Abroad(document_id, owner):
            abroad(document_id, owner, pretty=pretty)
```

- [ ] **Step 17: Add the `update` command**

Replace `unlit/cli/commands/documents.py` with:

```python
from collections.abc import Sequence
from pathlib import Path
from typing import NoReturn

import typer

from unlit.cli.commands.board import abroad, document_summary, escaped, outside
from unlit.cli.dependencies import board_controller
from unlit.cli.terminal import refuse, render
from unlit.modules.board.contract import (
    Abroad,
    AddDocument,
    Ambiguous,
    Amended,
    Catalogued,
    DocumentDetail,
    Escaped,
    ListDocuments,
    Outside,
    Plain,
    Sourceless,
    Taken,
    Tracked,
    Untracked,
    UpdateDocument,
)

app = typer.Typer(help="Register and track markdown documents.", no_args_is_help=True)

_Path = typer.Argument(..., metavar="PATH", help="Path to a .md file inside the project.")
_Title = typer.Option(None, "--title", help="Title (default: filename stem).")
_Missing = typer.Option(False, "--missing", help="Only documents whose source file is gone.")
_DocId = typer.Argument(..., metavar="DOC_ID", help="Document id.")
_NewPath = typer.Option(None, "--path", help="Record a move/rename to this path.")
_NewTitle = typer.Option(None, "--title", help="New title.")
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
        case Plain() | Sourceless() | Taken() | Ambiguous() as refused:
            _misplaced(refused, pretty=pretty)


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


@app.command(name="update")
def update(ctx: typer.Context, doc_id: str = _DocId, path: Path | None = _NewPath, title: str | None = _NewTitle,
           pretty: bool = _Pretty) -> None:
    """Sync unlit's backup after editing a document (run this after every edit)."""
    match board_controller(ctx).update_document(UpdateDocument(Path.cwd().resolve(), doc_id, path, title)):
        case Amended(detail):
            render(document_summary(detail), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Untracked(document_id):
            _untracked(document_id, pretty=pretty)
        case Abroad(document_id, owner):
            abroad(document_id, owner, pretty=pretty)
        case Escaped(shown, root):
            escaped(shown, root, pretty=pretty)
        case Plain() | Sourceless() | Taken() | Ambiguous() as refused:
            _misplaced(refused, pretty=pretty)


def _untracked(document_id: str, *, pretty: bool) -> NoReturn:
    refuse("DocumentNotFoundError", f"no document with id {document_id}", pretty=pretty)


def _misplaced(refused: Plain | Sourceless | Taken | Ambiguous, *, pretty: bool) -> NoReturn:
    match refused:
        case Plain(shown):
            refuse("NotMarkdownError", f"{shown} is not a .md file", pretty=pretty)
        case Sourceless(shown):
            refuse("DocumentSourceNotFoundError", f"{shown} does not exist", pretty=pretty)
        case Taken(source_path, document_id):
            refuse("DuplicatePathError", f"{source_path} is already registered as document {document_id}", pretty=pretty)
        case Ambiguous(stem, source_path):
            refuse("DuplicateStemError", f"a document named {stem!r} is already registered ({source_path}); "
                                         f"rename one of the files so [[{stem}]] stays unambiguous", pretty=pretty)


def _lines(details: Sequence[DocumentDetail]) -> str:
    return "\n".join(f"{detail.document.id}  [{detail.state}]  {detail.document.title}  ({detail.document.source_path})"
                     for detail in details)
```

- [ ] **Step 18: Run the rendering and acceptance tests to verify they pass**

Run: `timeout 300 uv run pytest tests/cli/commands/test_documents.py tests/cli/commands/test_board.py tests/acceptance/test_documents.py -q`
Expected: PASS, `test_delete_of_another_projects_document_names_its_owner` in `test_board.py` included (the `delete` `Abroad` output is unchanged).

- [ ] **Step 19: Run the gates**

Run: `uv run ruff check --fix && timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all tests pass, `All checks passed!`, `OK: no violations` with nothing under `strict:`. Fix any finding by its `fix:` line, never by loosening a rule.

- [ ] **Step 20: Commit**

```bash
git add unlit/modules/board/domain/errors.py unlit/modules/board/application/ports/document_repo.py \
  unlit/modules/board/adapters/db_document_repo.py unlit/modules/board/application/services/document_service.py \
  unlit/modules/board/contract/commands.py unlit/modules/board/contract/results.py unlit/modules/board/contract/__init__.py \
  unlit/modules/board/application/controller.py unlit/cli/commands/board.py unlit/cli/commands/documents.py \
  tests/fakes/fake_document_repo.py tests/modules/board/application/test_update_document.py \
  tests/modules/board/adapters/test_db_document_repo.py tests/cli/commands/test_documents.py tests/acceptance/test_documents.py
git commit -m "feat: unlit doc update, a document's move or title recorded and that one document synced, a foreign one refused"
```

---

### Task 2: `unlit doc restore`

**Files:**
- Modify: `unlit/modules/board/domain/errors.py` (append after `DocumentNotFound`)
- Create: `unlit/modules/board/application/logic/restore_step.py`
- Modify: `unlit/modules/board/application/ports/source_files.py` (append `write`)
- Modify: `unlit/platform/files.py` (add `write_bytes` after `write_atomic`)
- Modify: `unlit/modules/board/adapters/local_source_files.py` (append `write`)
- Modify: `unlit/modules/board/application/services/document_service.py` (imports; `restore` after `update`)
- Modify: `unlit/modules/board/contract/commands.py`, `results.py`, `__init__.py`
- Modify: `unlit/modules/board/application/controller.py` (imports; method after `update_document`)
- Modify: `unlit/cli/commands/documents.py` (imports, `_Force`, `restore` after `update`)
- Modify: `tests/fakes/fake_source_files.py` (add `write` after `read`)
- Create: `tests/modules/board/application/logic/test_restore_step.py`
- Create: `tests/modules/board/application/test_restore_document.py`
- Modify: `tests/modules/board/adapters/test_local_source_files.py` (append)
- Modify: `tests/cli/commands/test_documents.py` (imports, constants, appended tests, the group-help test replaced)
- Modify: `tests/acceptance/test_documents.py` (`import os`; appended tests; four parametrize lists extended)

**Interfaces:**
- Consumes (Task 1): `DocumentService._require(project, document_id) -> Document`; `DocumentNotFound`; `Untracked(document_id: str)`; `_untracked(document_id, *, pretty) -> NoReturn` and `_DocId` in `unlit/cli/commands/documents.py`; `abroad(document_id, owner, *, pretty=False)` in `unlit/cli/commands/board.py`; the acceptance fixtures and tests `pair`, `test_a_doc_command_on_an_unknown_id_or_a_cards_is_refused`, `test_a_doc_command_on_another_projects_document_is_refused_and_writes_nothing`, `test_a_doc_command_without_its_id_or_with_an_unknown_option_is_a_usage_error`, and `FOUND_REFUSALS` in the rendering test file. Existing: `content_hash`, `decoded`, `require_inside`, `DocumentBackups.read(document_id) -> bytes | None`, `FakeSourceFiles.real(base, path) -> Path`.
- Produces: `ContentLost(document_id: str)` (`.document_id`); `RestoreConflict(source_path: str)` (`.source_path`); `restore_step(source_path: str, source_hash: str | None, stored_hash: str, force: bool) -> bool`; `SourceFiles.write(base: Path, path: Path, data: bytes) -> None`; `LocalFiles.write_bytes(path: Path, data: bytes) -> None`; `DocumentService.restore(cwd: Path, document_id: str, force: bool) -> DocumentDetail`; `RestoreDocument(cwd: Path, document_id: str, force: bool)`; `Restored(detail: DocumentDetail)`; `Unbacked(document_id: str)`; `Diverged(source_path: str)`; `RestoreDocumentResult = Restored | Outside | Untracked | Abroad | Unbacked | Escaped | Diverged`; `BoardController.restore_document(cmd: RestoreDocument) -> RestoreDocumentResult`.

- [ ] **Step 1: Write the failing logic test**

Run `uv run xarch where unlit/modules/board/application/logic/restore_step.py` and `uv run xarch where tests/modules/board/application/logic/test_restore_step.py` (unit tier). Create `tests/modules/board/application/logic/test_restore_step.py`:

```python
import pytest

from unlit.modules.board.application.logic.restore_step import restore_step
from unlit.modules.board.domain.errors import RestoreConflict


@pytest.mark.parametrize("source_hash, force, then", [
    pytest.param(None, False, True, id="no source: write (brd test_documents.py:182)"),
    pytest.param(None, True, True, id="no source, with force: write"),
    pytest.param("h", False, False, id="the stored hash: no write (brd test_documents.py:211)"),
    pytest.param("h", True, False, id="the stored hash, with force: still no write"),
    pytest.param("n", True, True, id="differs, with force: write (brd test_documents.py:205)"),
])
def test_restore_step(source_hash, force, then):
    assert restore_step("docs/a.md", source_hash, "h", force) is then


def test_a_differing_source_without_force_is_a_conflict_naming_its_path():
    with pytest.raises(RestoreConflict) as raised:
        restore_step("docs/a.md", "n", "h", False)
    assert raised.value.source_path == "docs/a.md"
```

- [ ] **Step 2: Run it to verify it fails**

Run: `timeout 300 uv run pytest tests/modules/board/application/logic/test_restore_step.py -q`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.board.application.logic.restore_step'`.

- [ ] **Step 3: Add the errors and the rule**

Append to `unlit/modules/board/domain/errors.py`:

```python


class ContentLost(Exception):
    def __init__(self, document_id: str) -> None:
        super().__init__(document_id)
        self.document_id = document_id


class RestoreConflict(Exception):
    def __init__(self, source_path: str) -> None:
        super().__init__(source_path)
        self.source_path = source_path
```

Create `unlit/modules/board/application/logic/restore_step.py`:

```python
from unlit.modules.board.domain.errors import RestoreConflict


def restore_step(source_path: str, source_hash: str | None, stored_hash: str, force: bool) -> bool:
    """Whether restoring the document whose source is `source_path` writes its backup there, from the hash of that
    source (`None` when it is no file), the hash stored and `force`: no source is written; a source with the stored
    hash is not; any other source is written with `force`, and without it is `RestoreConflict` naming `source_path`."""
    if source_hash is None:
        return True
    if source_hash == stored_hash:
        return False
    if not force:
        raise RestoreConflict(source_path)
    return True
```

- [ ] **Step 4: Run it to verify it passes**

Run: `timeout 300 uv run pytest tests/modules/board/application/logic/test_restore_step.py -q`
Expected: PASS.

- [ ] **Step 5: Write the failing use-case table**

Run `uv run xarch where tests/modules/board/application/test_restore_document.py` (integration tier). Create `tests/modules/board/application/test_restore_document.py`:

```python
"""Use case: write a document's backup back to its source path, never over a differing source without force."""
import hashlib
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller, wired
from tests.modules.board.builders import AWAY, AWAY_ROOT, D1_ID, DA_ID, HOME, ROOT, a_doc, a_doc_detail
from unlit.modules.board.contract import Abroad, Diverged, Escaped, Outside, RestoreDocument, Restored, Unbacked, Untracked

V1 = b"v1"
V1_HASH = hashlib.sha256(V1).hexdigest()
EDIT = b"local edit"
SECRET = b"secret"
A_AT = ROOT / "docs" / "a.md"
REAL_AT = ROOT / "docs" / "real.md"
OUT = Path("/r/outside.md")
D1 = a_doc(D1_ID, "docs/a.md", content_hash=V1_HASH)
DEEP = a_doc(D1_ID, "deep/dir/a.md", content_hash=V1_HASH)
DA = a_doc(DA_ID, "docs/a.md", content_hash=V1_HASH)
HOME_D1 = ((HOME.id, D1),)
KEPT = {D1_ID: V1}
RESTORE = RestoreDocument(ROOT, D1_ID, False)
FORCE = RestoreDocument(ROOT, D1_ID, True)
AWAY_GIVEN = {"documents": ((HOME.id, D1), (AWAY.id, DA)), "sources": {AWAY_ROOT / "docs" / "a.md": EDIT}, "backups": {DA_ID: V1}}
CONFLICT = {"documents": HOME_D1, "sources": {A_AT: EDIT}, "backups": KEPT}
LINKED_OUT = {"documents": HOME_D1, "sources": {OUT: SECRET}, "links": {A_AT: OUT}, "backups": KEPT}


def _escaping(source_path: str, backups=KEPT) -> dict:
    return {"documents": ((HOME.id, a_doc(D1_ID, source_path, content_hash=V1_HASH)),), "sources": {OUT: SECRET}, "backups": backups}


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"documents": HOME_D1, "backups": KEPT}, RESTORE, Restored(a_doc_detail(D1, "ok", "v1")),
                 id="missing source (brd test_documents.py:182)"),
    pytest.param({"documents": ((HOME.id, DEEP),), "backups": KEPT}, RESTORE, Restored(a_doc_detail(DEEP, "ok", "v1")),
                 id="recreates parent folders (brd test_documents.py:190)"),
    pytest.param({"documents": HOME_D1, "sources": {A_AT: V1}, "backups": KEPT}, RESTORE, Restored(a_doc_detail(D1, "ok", "v1")),
                 id="matching is a no-op (brd test_documents.py:211)"),
    pytest.param({"documents": HOME_D1, "sources": {A_AT: V1}, "backups": KEPT}, FORCE, Restored(a_doc_detail(D1, "ok", "v1")),
                 id="matching with force is a no-op too"),
    pytest.param(CONFLICT, RESTORE, Diverged("docs/a.md"), id="conflict (brd test_documents.py:199)"),
    pytest.param(CONFLICT, FORCE, Restored(a_doc_detail(D1, "ok", "v1")), id="force (brd test_documents.py:205)"),
    pytest.param({"documents": HOME_D1, "sources": {REAL_AT: EDIT}, "links": {A_AT: REAL_AT}, "backups": KEPT}, RESTORE,
                 Diverged("docs/a.md"), id="a symlink at the source is followed for the comparison"),
    pytest.param({"documents": HOME_D1}, RESTORE, Unbacked(D1_ID), id="lost (brd test_documents.py:218)"),
    pytest.param({"documents": HOME_D1, "sources": {A_AT: V1}}, RESTORE, Unbacked(D1_ID), id="no backup, source present and matching"),
    pytest.param({"current": None}, RestoreDocument(Path("/elsewhere"), D1_ID, False), Outside("/elsewhere"), id="outside every project"),
    pytest.param({"documents": HOME_D1, "backups": KEPT}, RestoreDocument(ROOT, "nope", False), Untracked("nope"), id="unknown"),
    pytest.param(AWAY_GIVEN, RestoreDocument(ROOT, DA_ID, True), Abroad(DA_ID, AWAY), id="foreign (brd test_project_scope.py:696)"),
    pytest.param(_escaping("../outside.md"), FORCE, Escaped("../outside.md", "/r/home"),
                 id="escape, even with force (brd test_documents.py:234)"),
    pytest.param(_escaping("docs/../../outside.md"), FORCE, Escaped("docs/../../outside.md", "/r/home"),
                 id="escape through docs, even with force"),
    pytest.param(LINKED_OUT, FORCE, Escaped("docs/a.md", "/r/home"), id="a symlink at the source to a file outside, even with force"),
    pytest.param(_escaping("../outside.md", backups={}), FORCE, Unbacked(D1_ID), id="no backup before containment"),
])
def test_restore_document(given, when, then):
    assert controller(**given).restore_document(when) == then


@pytest.mark.parametrize("given, when, path", [
    pytest.param({"documents": HOME_D1, "backups": KEPT}, RESTORE, A_AT, id="a missing source"),
    pytest.param({"documents": ((HOME.id, DEEP),), "backups": KEPT}, RESTORE, ROOT / "deep" / "dir" / "a.md", id="in missing folders"),
    pytest.param(CONFLICT, FORCE, A_AT, id="a differing source with force"),
    pytest.param({"documents": HOME_D1, "sources": {REAL_AT: EDIT}, "links": {A_AT: REAL_AT}, "backups": KEPT}, FORCE, REAL_AT,
                 id="through a symlink inside, its target"),
])
def test_a_restore_writes_the_backups_bytes(given, when, path):
    wiring = wired(**given)
    wiring.board.restore_document(when)
    assert wiring.sources.files[path] == V1


def test_a_source_with_the_stored_hash_is_not_written_even_when_the_backup_differs():
    wiring = wired(documents=HOME_D1, sources={A_AT: V1}, backups={D1_ID: b"other"})
    assert (wiring.board.restore_document(FORCE), wiring.sources.files) == (Restored(a_doc_detail(D1, "ok", "other")), {A_AT: V1})


@pytest.mark.parametrize("given, when", [
    pytest.param(CONFLICT, RESTORE, id="conflict"),
    pytest.param({"documents": HOME_D1, "sources": {A_AT: EDIT}}, FORCE, id="lost, with force"),
    pytest.param(AWAY_GIVEN, RestoreDocument(ROOT, DA_ID, True), id="foreign, with force"),
    pytest.param(_escaping("../outside.md"), FORCE, id="escape"),
    pytest.param(_escaping("docs/../../outside.md"), FORCE, id="escape through docs"),
    pytest.param(LINKED_OUT, FORCE, id="a symlink to a file outside"),
])
def test_a_refused_restore_writes_no_source(given, when):
    wiring = wired(**given)
    before = dict(wiring.sources.files)
    wiring.board.restore_document(when)
    assert wiring.sources.files == before


def test_a_restore_changes_neither_the_row_nor_the_backup():
    wiring = wired(**CONFLICT)
    wiring.board.restore_document(FORCE)
    assert (wiring.documents.in_project(HOME.id), wiring.backups.stored) == ((D1,), KEPT)
```

- [ ] **Step 6: Run it to verify it fails**

Run: `timeout 300 uv run pytest tests/modules/board/application/test_restore_document.py -q`
Expected: FAIL at collection with `ImportError: cannot import name 'Diverged' from 'unlit.modules.board.contract'`.

- [ ] **Step 7: Add the command, the variants and the union to the contract**

Append to `unlit/modules/board/contract/commands.py`:

```python


@dataclass(frozen=True)
class RestoreDocument:
    cwd: Path
    document_id: str
    force: bool
```

In `unlit/modules/board/contract/results.py`, insert after the `Untracked` class (before `AddCardResult = ...`):

```python
@dataclass(frozen=True)
class Restored:
    detail: DocumentDetail


@dataclass(frozen=True)
class Unbacked:
    document_id: str


@dataclass(frozen=True)
class Diverged:
    source_path: str


```

and append at the very end, after `UpdateDocumentResult = ...`:

```python
RestoreDocumentResult = Restored | Outside | Untracked | Abroad | Unbacked | Escaped | Diverged
```

In `unlit/modules/board/contract/__init__.py`: add `RestoreDocument` to the `contract.commands` import list; add `Diverged`, `Restored`, `RestoreDocumentResult` and `Unbacked` to the `contract.results` import list; in `__all__` add `"RestoreDocument"` after `"UpdateDocument"`, `"Restored"`, `"Unbacked"`, `"Diverged"` after `"Untracked"`, and `"RestoreDocumentResult"` after `"UpdateDocumentResult"`. Then run `uv run ruff check --fix unlit/modules/board/contract/__init__.py`.

- [ ] **Step 8: Add `write` to the port and the fake**

Append to `unlit/modules/board/application/ports/source_files.py` (inside the class, after `read`):

```python

    def write(self, base: Path, path: Path, data: bytes) -> None:
        """Write `data` in place to the file at `path` joined to `base`, its missing parent folders created and a symlink
        there followed, so an existing file keeps its mode; any failure raises."""
        ...
```

In `tests/fakes/fake_source_files.py`, insert after `read`:

```python
    def write(self, base: Path, path: Path, data: bytes) -> None:
        self.files[self.real(base, path)] = data
```

- [ ] **Step 9: Add `restore` to the service**

In `unlit/modules/board/application/services/document_service.py`, add the import

```python
from unlit.modules.board.application.logic.restore_step import restore_step
```

(after the `required_project` import), add `ContentLost` to the `unlit.modules.board.domain.errors` import list (first, before `CardNotFound` once sorted by `ruff check --fix`), and insert after `update`:

```python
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
        return DocumentDetail(document=document, state="ok", content=decoded(backup), owner=project)
```

- [ ] **Step 10: Add `restore_document` to the controller**

In `unlit/modules/board/application/controller.py`, add `Diverged`, `RestoreDocument`, `RestoreDocumentResult`, `Restored` and `Unbacked` to the contract import list and `ContentLost`, `RestoreConflict` to the domain-errors import list (then `uv run ruff check --fix unlit/modules/board/application/controller.py`). Append after `update_document`:

```python

    def restore_document(self, cmd: RestoreDocument) -> RestoreDocumentResult:
        try:
            detail = self._documents.restore(cmd.cwd, cmd.document_id, cmd.force)
        except NoCurrentProject as error:
            return Outside(error.start)
        except DocumentNotFound as error:
            return Untracked(error.document_id)
        except DocumentInOtherProject as error:
            return Abroad(error.document_id, error.owner)
        except ContentLost as error:
            return Unbacked(error.document_id)
        except PathOutsideProject as error:
            return Escaped(error.path, error.root)
        except RestoreConflict as error:
            return Diverged(error.source_path)
        return Restored(detail)
```

- [ ] **Step 11: Run the use-case tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/board/application/ -q`
Expected: PASS.

- [ ] **Step 12: Write the failing adapter tests for `write`**

In `tests/modules/board/adapters/test_local_source_files.py`, add `import stat` above `from pathlib import Path`, and append:

```python


def test_write_creates_missing_folders_and_writes_the_bytes(tmp_path: Path):
    _sources().write(tmp_path, Path("deep/dir/a.md"), b"v1")
    assert (tmp_path / "deep" / "dir" / "a.md").read_bytes() == b"v1"


def test_write_over_a_file_writes_it_in_place_keeping_its_mode(tree: Path):
    target = tree / "docs" / "real.md"
    target.chmod(0o600)
    _sources().write(tree, Path("docs/real.md"), b"v1")
    assert (target.read_bytes(), stat.S_IMODE(target.stat().st_mode)) == (b"v1", 0o600)


def test_write_through_a_symlink_writes_its_target_and_keeps_the_link(tree: Path):
    _sources().write(tree, Path("docs/link.md"), b"v1")
    assert ((tree / "docs" / "real.md").read_bytes(), (tree / "docs" / "link.md").is_symlink()) == (b"v1", True)


@pytest.mark.parametrize("path, error", [
    pytest.param(Path("dir.md"), IsADirectoryError, id="a folder at the path"),
    pytest.param(Path("docs/real.md/x.md"), FileExistsError, id="a file where a parent folder should be"),
])
def test_write_onto_a_folder_or_under_a_file_raises(tree: Path, path, error):
    with pytest.raises(error):
        _sources().write(tree, path, b"v1")
```

- [ ] **Step 13: Run them to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/board/adapters/test_local_source_files.py -q`
Expected: FAIL with `AttributeError: 'LocalSourceFiles' object has no attribute 'write'` in every new test (`AttributeError` is neither `IsADirectoryError` nor `FileExistsError`, so the two `pytest.raises` rows fail too).

- [ ] **Step 14: Implement `LocalFiles.write_bytes` and `LocalSourceFiles.write`**

In `unlit/platform/files.py`, insert after `write_atomic`:

```python
    def write_bytes(self, path: Path, data: bytes) -> None:
        """Write `data` to the file at `path` in place, its missing folders created: an existing file keeps its mode, a
        symlink there is followed and its target written; any failure raises."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
```

Append to `unlit/modules/board/adapters/local_source_files.py` (inside the class):

```python

    def write(self, base: Path, path: Path, data: bytes) -> None:
        self._files.write_bytes(base / path, data)
```

- [ ] **Step 15: Run the adapter tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/board/adapters/test_local_source_files.py -q`
Expected: PASS.

- [ ] **Step 16: Write the failing rendering tests**

In `tests/cli/commands/test_documents.py`: add `Diverged`, `RestoreDocument`, `Restored` and `Unbacked` to the contract import list. After `UPDATE_REFUSALS = ...` add:

```python
RESTORE_REFUSALS = [
    pytest.param(Outside("/r/x"), "ProjectNotFoundError", NOT_ABOVE, id="outside every project"),
    *FOUND_REFUSALS,
    pytest.param(Unbacked(DOC.id), "DocumentContentLostError", f"no backup exists for document {DOC.id}",
                 id="no backup (brd documents.py:237)"),
    pytest.param(Escaped("../outside.md", "/r/home"), "PathOutsideProjectError", "../outside.md is outside the project root /r/home",
                 id="a stored path escaping the root (brd documents.py:237)"),
    pytest.param(Diverged("docs/a.md"), "RestoreConflictError",
                 "docs/a.md exists and differs from unlit's backup; pass --force to overwrite it",
                 id="a differing source (brd documents.py:237)"),
]
```

Replace `test_the_doc_group_help_names_itself_and_its_commands_in_order` with:

```python
def test_the_doc_group_help_names_itself_and_its_commands_in_order(client):
    shown = _plain(client()(["doc", "--help"]).output)
    bare = _plain(client()(["doc"]).output)
    order = [shown.index(text) for text in ("Register a markdown file as a document", "List documents, syncing each backup first.",
                                            "Sync unlit's backup", "Write unlit's backup")]
    group = "Register and track markdown documents."
    assert (group in shown, group in bare, order == sorted(order)) == (True, True, True)
```

Append:

```python


def test_a_restored_document_is_one_line_of_its_summary_in_order(client):
    shown = client(board=_board(restore_document=lambda cmd: Restored(OK)))(["doc", "restore", DOC.id]).output
    document = json.loads(shown)
    assert (shown.count("\n"), list(document["data"]), document) == (1, KEYS, {"ok": True, "data": SUMMARY})


@pytest.mark.parametrize("result, type, message", RESTORE_REFUSALS)
def test_restore(client, result, type, message):
    assert client(board=_board(restore_document=lambda cmd: result))(["doc", "restore", "D"]).output == _error(type, message)


@pytest.mark.parametrize("flag", FLAGS)
def test_pretty_restore_is_the_python_text_of_the_summary(client, flag):
    assert client(board=_board(restore_document=lambda cmd: Restored(OK)))(["doc", "restore", "D", flag]).output == str(SUMMARY) + "\n"


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, type, message", RESTORE_REFUSALS)
def test_a_pretty_refused_restore_is_one_error_line(client, flag, result, type, message):
    shown = client(board=_board(restore_document=lambda cmd: result))(["doc", "restore", "D", flag]).output
    assert shown == f"Error ({type}): {message}\n"


@pytest.mark.parametrize("args, force", [
    pytest.param(["D"], False, id="no force by default"),
    pytest.param(["D", "--force"], True, id="force after the id"),
    pytest.param(["--force", "D"], True, id="force before the id"),
])
def test_restore_sends_the_resolved_working_directory_the_id_and_force(client, tmp_path: Path, monkeypatch, args, force):
    monkeypatch.chdir(tmp_path)
    board = _board(restore_document=Mock(return_value=Restored(OK)))
    client(board=board)(["doc", "restore", *args])
    assert board.restore_document.call_args.args == (RestoreDocument(tmp_path.resolve(), "D", force),)


def test_restore_without_an_id_is_a_usage_error_that_does_not_ask_the_controller(client):
    board = _board()
    result = client(board=board)(["doc", "restore"])
    assert (result.exit_code, "Missing argument" in _plain(result.output), board.restore_document.called) == (2, True, False)


def test_restore_help_explains_its_argument_and_options(client):
    shown = _plain(client()(["doc", "restore", "--help"]).output)
    texts = ("Write unlit's backup back to the document's source path.", "Document id.", "Overwrite a source file that differs.",
             "Human-readable output.")
    flags = ("DOC_ID", "--force", "--pretty", "--human")
    assert ([flag in shown for flag in flags], [text in shown for text in texts]) == ([True] * 4, [True] * 4)
```

- [ ] **Step 17: Write the failing acceptance tests**

In `tests/acceptance/test_documents.py`:

1. Add `import os` as the second import (after `import json`).
2. Extend the parametrize list of `test_a_doc_command_outside_every_project_is_refused` with `pytest.param(["doc", "restore", "x"], id="restore"),`.
3. Change `@pytest.mark.parametrize("verb", ["update"])` (above `test_a_doc_command_on_an_unknown_id_or_a_cards_is_refused`) to `@pytest.mark.parametrize("verb", ["update", "restore"])`.
4. Extend the parametrize list of `test_a_doc_command_on_another_projects_document_is_refused_and_writes_nothing` with `pytest.param(["doc", "restore", "--force"], id="restore with force (brd test_project_scope.py:696)"),`.
5. Extend the parametrize list of `test_a_doc_command_without_its_id_or_with_an_unknown_option_is_a_usage_error` with `pytest.param(["doc", "restore"], id="restore without an id"),`.

Append:

```python


def test_doc_restore_refuses_a_differing_source_forces_recreates_and_leaves_a_match(client, settings, root, home):
    source = _write(root / "docs" / "a.md", "v1")
    doc = _data(client(["doc", "add", "docs/a.md"]))["id"]
    source.write_text("local edit", encoding="utf-8")
    conflict = _error(client(["doc", "restore", doc]))
    kept = source.read_bytes()
    forced = _data(client(["doc", "restore", doc, "--force"]))
    after_force = source.read_bytes()
    source.unlink()
    (root / "docs").rmdir()
    recreated = _data(client(["doc", "restore", doc]))
    after_recreate = source.read_bytes()
    os.utime(source, ns=(1_000_000_000, 1_000_000_000))
    matching = _data(client(["doc", "restore", doc, "--force"]))
    assert (conflict, kept, after_force, after_recreate, source.stat().st_mtime_ns) == (
        {"type": "RestoreConflictError", "message": "docs/a.md exists and differs from unlit's backup; pass --force to overwrite it"},
        b"local edit", b"v1", b"v1", 1_000_000_000)
    assert [(list(item), item["source_state"], item["source_path"]) for item in (forced, recreated, matching)] == [
        (SUMMARY_KEYS, "ok", "docs/a.md")] * 3


def test_doc_restore_without_a_backup_is_refused(client, settings, root, home):
    _write(root / "docs" / "a.md", "v1")
    doc = _data(client(["doc", "add", "docs/a.md"]))["id"]
    _backup(settings, doc).unlink()
    assert _error(client(["doc", "restore", doc])) == {
        "type": "DocumentContentLostError", "message": f"no backup exists for document {doc}"}


def test_doc_restore_of_a_stored_path_escaping_the_root_is_refused_even_with_force(client, settings, tmp_path: Path, root, home):
    _write(root / "docs" / "a.md", "v1")
    doc = _data(client(["doc", "add", "docs/a.md"]))["id"]
    outside = _write(tmp_path / "outside.md", "secret")
    _sql(settings, "UPDATE documents SET source_path = '../outside.md' WHERE id = ?", doc)
    assert (_error(client(["doc", "restore", doc, "--force"])), outside.read_bytes()) == (
        {"type": "PathOutsideProjectError", "message": f"../outside.md is outside the project root {root.resolve()}"}, b"secret")


def test_pretty_doc_restore_is_the_summary_text_and_a_refusal_is_one_error_line(client, root, home):
    source = _write(root / "docs" / "a.md", "v1")
    doc = _data(client(["doc", "add", "docs/a.md"]))["id"]
    restored = _shown(client(["doc", "restore", doc, "--human"]))
    source.write_text("local edit", encoding="utf-8")
    refused = _refused(client(["doc", "restore", doc, "--pretty"]))
    assert (restored.startswith("{'id': '"), "'source_state': 'ok'" in restored, restored.count("\n"), refused) == (
        True, True, 1, "Error (RestoreConflictError): docs/a.md exists and differs from unlit's backup; pass --force to overwrite it\n")
```

- [ ] **Step 18: Run them to verify they fail**

Run: `timeout 300 uv run pytest tests/cli/commands/test_documents.py tests/acceptance/test_documents.py -q`
Expected: FAIL: the new tests and the new `restore` rows exit 2 with `No such command 'restore'`; the group-help test fails on `ValueError: substring not found`.

- [ ] **Step 19: Add the `restore` command**

In `unlit/cli/commands/documents.py`: add `Diverged`, `RestoreDocument`, `Restored` and `Unbacked` to the contract import list (sorted by `ruff check --fix`); after `_NewTitle = ...` add

```python
_Force = typer.Option(False, "--force", help="Overwrite a source file that differs.")
```

and insert after the `update` command (before `_untracked`):

```python
@app.command(name="restore")
def restore(ctx: typer.Context, doc_id: str = _DocId, force: bool = _Force, pretty: bool = _Pretty) -> None:
    """Write unlit's backup back to the document's source path."""
    match board_controller(ctx).restore_document(RestoreDocument(Path.cwd().resolve(), doc_id, force)):
        case Restored(detail):
            render(document_summary(detail), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Untracked(document_id):
            _untracked(document_id, pretty=pretty)
        case Abroad(document_id, owner):
            abroad(document_id, owner, pretty=pretty)
        case Unbacked(document_id):
            refuse("DocumentContentLostError", f"no backup exists for document {document_id}", pretty=pretty)
        case Escaped(shown, root):
            escaped(shown, root, pretty=pretty)
        case Diverged(source_path):
            refuse("RestoreConflictError", f"{source_path} exists and differs from unlit's backup; pass --force to overwrite it",
                   pretty=pretty)


```

- [ ] **Step 20: Run the rendering and acceptance tests to verify they pass**

Run: `timeout 300 uv run pytest tests/cli/commands/test_documents.py tests/acceptance/test_documents.py -q`
Expected: PASS.

- [ ] **Step 21: Run the gates**

Run: `uv run ruff check --fix && timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all tests pass, `All checks passed!`, `OK: no violations` with nothing under `strict:`. Fix any finding by its `fix:` line, never by loosening a rule.

- [ ] **Step 22: Commit**

```bash
git add unlit/modules/board/domain/errors.py unlit/modules/board/application/logic/restore_step.py \
  unlit/modules/board/application/ports/source_files.py unlit/platform/files.py unlit/modules/board/adapters/local_source_files.py \
  unlit/modules/board/application/services/document_service.py unlit/modules/board/contract/commands.py \
  unlit/modules/board/contract/results.py unlit/modules/board/contract/__init__.py unlit/modules/board/application/controller.py \
  unlit/cli/commands/documents.py tests/fakes/fake_source_files.py tests/modules/board/application/logic/test_restore_step.py \
  tests/modules/board/application/test_restore_document.py tests/modules/board/adapters/test_local_source_files.py \
  tests/cli/commands/test_documents.py tests/acceptance/test_documents.py
git commit -m "feat: unlit doc restore, a document's backup written back to its source, a differing one only with --force"
```
<!-- task-pipeline: validated -->
