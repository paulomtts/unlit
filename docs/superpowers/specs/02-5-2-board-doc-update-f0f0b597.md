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
