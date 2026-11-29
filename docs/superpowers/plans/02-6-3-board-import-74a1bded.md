# 02.6.3 board: `import` replacement, placement by record and the other accepted shapes — spec

Card `74a1bded`, story 6 (Export and import) of phase 02, third subtask. Built on 02.6.2 (`import` of a one-project
format 2 snapshot, present at `b91558c`). Parent design: `docs/superpowers/specs/2026-11-28-phase-02-board-design.md`
(cited as *design*, by line). Previous spec: `docs/superpowers/specs/02-6-2-board-import-a-20538949.md` (cited as
*02.6.2*, by section); everything it fixes and this spec does not change stays as it is. Source ported:
`/home/mtts/Code/brd` at `b2635ed`, read-only (cited as `brd:<file>:<line>`).

## Intent

`unlit import FILE [--yes] [--pretty|--human]` now does all that `brd import` does:

1. **Replaces a non-empty project** only after confirmation: `--yes`, or a `y`/`yes` typed at a `[y/N]` prompt on a
   terminal (default no). Without a terminal and without `--yes` it refuses with `ProjectNotEmptyError` and writes
   nothing. The replaced project keeps its registry row; its contents are wiped and the entry's loaded in their place,
   in the import's one transaction.
2. **Places a multi-project snapshot by record**: each entry lands in the registered project with its id, else in a
   new project registered at its recorded root; the working directory is ignored. A recorded root registered under
   another id refuses at once; recorded roots that are no directory are all named in one refusal.
3. **Accepts the other shapes** `brd` accepts: format 1 (`{"brd_export": 1, ...}`), a bare `brd tree` list, and a
   full `{"ok": ..., "data": ...}` envelope around any of them (card; design l. 99, 150-152).

Out of scope, each named again under "Out of scope": a real `brd`-written fixture (02.6.4, card `75038d45`); the
README, the help epilog, `prompt` (story 7).

## Inherited constraints

All of 02.6.2's "Inherited constraints" table holds. Those this slice leans on, and the new ones:

| Constraint | Source |
|---|---|
| Rewrite into the rings, not a copy; `brd`'s tests ported as scenarios | design l. 32-35; card |
| Board behaviour not changed; oddities ported as they are and listed | design l. 48 |
| Same JSON envelope, field names, `error.type`, exit codes, `--pretty` text | design l. 17-22; card |
| Import validates before writing, writes in one transaction, replaces a non-empty project only after confirmation (`--yes`, or an interactive yes; with no terminal and no `--yes` nothing is written) | design l. 150-152 |
| Import accepts format 2, format 1, a bare tree list, a full envelope | design l. 99 |
| `unlit import` reads what `brd export --all` writes, ids, timestamps, comments, tags, references, backups intact | design l. 41-42 |
| One JSON line on stdout, errors included; `error.type` is `brd`'s class name; exit 0 or 1 | design l. 153-155 |
| Edges to something forgotten read not-found and reconnect if the id returns | design l. 138-141 |
| Writes that must not interleave use `BEGIN IMMEDIATE` | design l. 113-115 |
| The clock and ids through kernel ports; the working directory read in `cli/` and passed in | design l. 120-121 |
| No SQL or file access outside `adapters/` and `platform/`; clock, ids, environment read only in `bootstrap/`/`platform/` | design l. 60-61 |
| Use case: one Given/When/Then table, a row per `Result` variant; adapters on a real SQLite file; commands: rendering and acceptance tests | design l. 159-167; `AGENTS.md` "How tests are written" |
| Only the `prompt` snippet and the help epilog are renamed from `brd` (story 7) | design l. 156-157, 188-189 |
| Schema unchanged | design l. 113-115 |
| Three gates green with this subtask alone; vertical slice; no loosening, no baseline, no edit of `tests/architecture/test_rules.py` or the profile | design l. 57-59, 65-71; card; `AGENTS.md` |
| No `#` comments in `unlit/` or `tests/`; docstrings state a contract only; no new runtime dependency | design l. 65-66, 72-73; card |
| `uv run xarch where <path>` before each new file | card; `AGENTS.md` |
| Do not push, do not run `uv tool install`, do not touch `~/.local` | card |

## Behaviour ported from `brd`

Sources: `brd:src/brd/snapshot.py:143-360,397-495,553-576`, `brd:src/brd/cli/snapshot.py:41-93,118-145`,
`brd:src/brd/errors.py:9,121-131`.

### Steps, in this order

These replace 02.6.2 "Steps"; what a step does not restate is as 02.6.2 fixes it. The first step that refuses decides
the answer; nothing is written, and nothing is printed on stderr, before step 7 accepts.

1. **Read** — unchanged (02.6.2 step 1): `ImportReadError`, ``could not read a JSON snapshot from {FILE}: {exc}``.
2. **Shape** (`brd:snapshot.py:178-242`), each refusal `ImportFormatError`, giving one or more *entries*:
   1. **Unwrap once:** when the value is a JSON object whose `data` is an object, the value becomes that `data`
      (whatever `ok` holds, or with no `ok`). Only once: `{"data": {"data": {...v2...}}}` is unwrapped to
      `{"data": {...v2...}}`, which then falls to rule 2.4.
   2. **An object with key `brd_export`:**
      - the integer `2` (`type(v) is int`, as 02.6.2 "Decisions"): format 2, rule 2.3;
      - the integer `1` (same strictness: `1.0` and `true` are not `1`): **format 1**, one entry with **no recorded
        project**; its body is the object itself (its `projects` key, if any, ignored);
      - anything else → ``unsupported brd_export version {v!r}``.
   3. **Format 2:** `projects` not a list → ``malformed snapshot: `projects` must be a list, got {type}``; every item
      checked in order as 02.6.2 step 2 (the two `malformed snapshot: ...` texts); then no items → ``snapshot has no
      project entries``; then two items with one recorded `id` → ``snapshot has two project entries with id {id}``;
      then two with one recorded `root_path` (compared as strings) → ``snapshot has two project entries with
      root_path {root_path}``. All ids are compared before any root; within a key, the first repeat in file order is
      named. **The interim refusal ``snapshot has {n} project entries; only a one-project snapshot can be imported``
      is removed.**
   4. **Otherwise** the cards are the value's `data` when the value is an object with a `data` key, else the value
      itself; not a list → ``expected a `brd export` object or a `brd tree` snapshot list``. A list: **a tree
      snapshot**, one entry with no recorded project whose `cards` are that list and whose other six keys are absent.
3. **Records** of every entry, entries in file order, each as 02.6.2 step 3 (same order, same messages, same derived
   values). For a format 1 or tree entry, each of `cards`, `issues`, `documents`, `comments`, `tags`, `refs` that is
   **absent** reads as `[]` (`brd:snapshot.py:197-206`); one that is present but not a list is 02.6.2's
   ``malformed snapshot: TypeError: {where} must be a list, got {type}``. A tree node's `blockers`, `parent_id`,
   `project` and any other unknown key are ignored: the parent is the node it is nested in, as in format 2.
4. **Place** (`brd:snapshot.py:245-306`). Nothing is written.
   - **One entry** (format 2 with one item, format 1, tree): the current project of `cwd` when there is one,
     `registered = false`, whatever the entry records. Otherwise a new project, `registered = true`:
     - with a recorded project: as 02.6.2 step 4 (recorded id unless taken, then a fresh id; recorded `name` and
       `created_at`; `root_path` `str(cwd)`);
     - **with none** (format 1, tree): a fresh id (`str` of the kernel `IdSource`'s next UUID), `name` = the last
       part of `cwd` (`cwd.name`), `root_path` = `str(cwd)`, `created_at` = the kernel `Clock`'s `now().isoformat()`
       — what `unlit init` would store (`unlit/modules/projects/application/services/project_service.py:25-27`).
   - **Two or more entries** (format 2 only): `cwd` is ignored, current project or not. For each entry, in file
     order:
     1. a registered project whose id equals the recorded `id` → that project, `registered = false`, as the registry
        stores it (its name, root and `created_at` win over the recorded ones);
     2. else a registered project whose `root_path` string equals the recorded `root_path` → refuse **at once**
        (later entries unchecked): `ProjectAlreadyExistsError`, ``{root_path} is already the root of project
        {holder.name} ({holder.id}), not of the snapshot's {name} ({id}); import that entry alone from its
        directory`` (`{root_path}`, `{name}`, `{id}` the recorded ones);
     3. else, when the recorded `root_path` is not absolute (`Path(root_path).is_absolute()`) or no folder exists
        there (a file, nothing; symlinks followed) → the entry is set aside as *missing* and the loop goes on;
     4. else a new project with the four recorded fields, `registered = true`.

     After the loop, any missing entry → `ProjectRootNotFoundError`, ``no directory at the recorded root of `` +
     ``, ``-joined ``{name} ({root_path})`` of every missing entry in file order + ``; create those directories, or
     import each entry alone from its directory``.
5. **Replacements** (`brd:snapshot.py:309-342`): every target with `registered = false` that holds at least one card,
   issue, document or comment (comments on its entities), in file order. Each is a *replacement*: the project (its
   registry record), `removed` = its current counts of cards (all, nested included), issues, documents and comments,
   and `added` = the entry's counts of the same four. A new project and an empty registered target are never
   replacements. The *replaced set* is their project ids.
6. **Validate** over the whole file (`brd:snapshot.py:397-435`), in this order (02.6.2 step 5 widened):
   1. entity ids (cards in file order, then issues, then documents, entry after entry) not all distinct →
      ``snapshot contains duplicate ids`` (now across entries too);
   2. the first such id, in that order, owned by a project **not in the replaced set** → `EntityAlreadyExistsError`,
      ``entity {id} already exists in project {name} ({project_id})``. So an id may move between two replaced
      projects, or stay in its own replaced project;
   3. each entry's comments, entries in file order: the first comment id already stored on an entity whose owner is
      not in the replaced set → `EntityAlreadyExistsError`, ``comment {id} already exists in project {name}
      ({project_id})``; on an entity no project owns → ``comment {id} already exists``;
   4. for each entry in file order, 02.6.2 steps 5.4 and 5.5 over that entry's documents (document id, source path,
      then distinct paths and stems **within the entry**; two entries may hold one path).

   Uniqueness against stored documents is not checked: a target is either empty or replaced (whose documents go),
   so it has none to clash with (`brd:snapshot.py:425-434`).
7. **Confirm** (`brd:snapshot.py:168-169,345-359`): when there are replacements and the command did not agree to
   replace every one of them (see "The two calls"), nothing is written and the answer is the replacements. The
   command line then refuses, or prints and asks (see "The command line").
8. **Write** (`brd:snapshot.py:437-495`), 02.6.2 step 7 widened to every entry:
   1. For every document of every entry whose `content` is a string: its existing backup kept in memory, then its
      backup written from `content`.
   2. One transaction (`BEGIN IMMEDIATE`): every new project's row, in file order; then, for each replaced project,
      **one statement** deleting all its entities (`DELETE FROM entities WHERE project_id = ?`; the cascades take its
      cards, issues, documents, comments, tags, outgoing `blocked_by` and refs; its `projects` row stays; `blocked_by`
      rows and refs of *other* projects that point at its entities have no foreign key on the target and stay); then
      every entry's cards, issues and documents (entry after entry, as 02.6.2 step 7.2), each as an entity of its
      target; then every entry's `blocked_by` edges, comments, tags and explicit refs, entry after entry. So an edge,
      comment, tag or ref of one entry may name an entity of another entry, whatever their order.
   3. On any failure: every backup written in 8.1 put back to its kept bytes, or removed when there were none;
      everything rolled back (no project registered, nothing wiped). An `IntegrityError` → `ImportFormatError`,
      ``snapshot is internally inconsistent: {sqlite message}`` as 02.6.2.
   4. **After the commit**: the backup of every document the replaced projects held before the import (read before
      8.1) whose id is not among the documents written in 8.1 is discarded. So an incoming document with the same id
      and string `content` keeps its new backup; one with the same id and no `content` loses the old one; a backup of
      any project not replaced is untouched. Source files in project folders are never read or written.
9. **Reindex links** after the commit for every imported entity id, entry after entry (cards, then issues, then
   documents within an entry), as 02.6.2 step 8.
10. **Report**, one line per entry in file order (see "The report").

### The two calls

The application cannot prompt (design l. 60-61, 120-121), so the confirmation is the command line's, as `unlit purge`
does it (`unlit/cli/commands/projects.py:86-95`): the import command carries the ids of the projects the caller
agrees to replace, empty by default. Step 7 lets the import go on only when every replacement's project id is among
them (ids there that are no replacement are ignored); otherwise it answers *all* the replacements, having written
nothing. The command line sends the import once with none; on that answer it refuses, or prints and maybe asks, then
sends the same import again with the replacements' ids. The second call runs every step again from step 1; if it in
turn answers replacements (the board changed in between so that a project not agreed to is now non-empty), the
command line refuses with `ProjectNotEmptyError` over the replacements of that second answer, without printing or
asking again.

### The report

As 02.6.2 "The report", with:

- `projects`: one item per entry, file order; `project` the target as the registry stores it after the commit (for a
  replaced project: its unchanged row, not the recorded name or `created_at`, `brd:test_snapshot.py:1216-1223`);
- `removed`: the replacement's `removed` counts for a replaced target, all zeros otherwise;
- the top-level `imported`, `cards`, `issues`, `documents`, `comments`: sums over `projects`;
- `not_found_edges`: over every entry's `blocked_by` ids and explicit refs' `dst_id`, after the commit, each
  occurrence once. An edge of another project that pointed into a replaced project is not from the file and is not
  counted (`brd:test_snapshot.py:1199`).

### The command line

- **JSON (default)**: unchanged. **`--pretty` / `--human`**: one line per `projects` item, then the not-found line
  (02.6.2 "Output"), the item line ending ` [registered]` when `registered`, else ` [replaced]` when any of its
  `removed` counts is not zero, else nothing (`brd:cli/snapshot.py:41-56`).
- **When the first call answers replacements:**
  1. no `--yes` and standard input not a terminal → `ProjectNotEmptyError`, ``target project already has entities:
     `` + ``; ``-joined ``{name} ({id}) has {c} cards, {i} issues and {d} documents`` (each replacement's `removed`
     counts, file order) + ``; pass --yes to replace their contents``; stderr empty; the second call is not made;
  2. otherwise, for each replacement in file order, one line on **stderr**:
     ``unlit: replacing {name} ({root_path}): -{c} cards, -{i} issues, -{d} documents, -{m} comments / +{c'} cards,
     +{i'} issues, +{d'} documents, +{m'} comments`` (`removed`, then `added`; see "Decisions" for the prefix). This
     is printed with `--yes` too, and never on stdout, `--pretty` included;
  3. without `--yes`: `typer.confirm("Replace {n} project(s)? This cannot be undone.", default=False, err=True)`,
     `{n}` the number of replacements (the question and ` [y/N]:` on stderr; the prompt's last space is written to
     stdout before reading, as in `brd`, so the envelope follows it). The answer is stripped and read in any case:
     `y`/`yes` goes on; `n`/`no`, an empty line, or end of input / Ctrl-C (`typer.Abort`) → `Aborted`, ``Import
     cancelled; nothing was written.``, exit 1, the second call not made; any other answer prints `Error: invalid
     input` on stderr and asks again (`typer.confirm`'s own behaviour, kept; no code of the command's);
  4. the second call, its answer rendered as any answer (a second replacements answer as rule 1's
     `ProjectNotEmptyError` text).
- **New refusals** (exit 1, stdout one envelope line, or `Error ({type}): {message}` with `--pretty`):
  `ProjectAlreadyExistsError`, `ProjectRootNotFoundError`, `Aborted`, and the new `ImportFormatError` texts.
- Every refusal before the confirmation, including every validation of step 6, leaves stderr empty: the stderr lines
  come only after step 6 accepted (`brd:test_snapshot.py:1007-1018,1089-1105`).

### The command

| parameter | default | help |
|---|---|---|
| `FILE` (argument, `Path`, as 02.6.2) | — | ``Path to a `brd export` file (or an older `brd tree` snapshot).`` (`brd:cli/snapshot.py:120-122`) |
| `--yes` | off | `Replace target projects that already have entities without asking.` (`brd:cli/snapshot.py:123-127`) |
| `--pretty` / `--human` | off | `Human-readable output.` |

Docstring, `brd:cli/snapshot.py:130-136` verbatim: `Restore a snapshot. A one-project snapshot lands in the current
project, registering the current directory if it is not in one. A multi-project snapshot places each entry in the
registered project with its id, else registers it at its recorded root; it works from any directory. A target project
that already has entities is replaced after a y/N confirmation; --yes skips it, and without a terminal and without
--yes import refuses, writing nothing.`

Whether standard input is a terminal is read in `cli/` by one module-level function of
`unlit/cli/commands/snapshot.py` (as `brd:cli/snapshot.py:59-62`), so a rendering test can stand in for a terminal by
replacing it with `monkeypatch.setattr`.

## Required outcome

Run `uv run xarch where <path>` before creating each file (checked while writing this spec for
`application/logic/recorded_targets.py`, `application/logic/snapshot_entries.py`, `application/logic/replacements.py`
and `tests/modules/board/application/logic/test_recorded_targets.py`: logic part, unit tier). Names are the spec's;
the planner may refine them within `docs/project/architecture.md` §8.8. `Result` variant names are one word; free at
`b91558c` and used below: `Held`, `Rootless` (`Occupied` is reshaped).

### 1. Domain

- `domain/published.py`: `Replacement(project: ProjectRecord, removed: Removed, added: Removed)` — what step 5 gives.
  `Removed` is reused for `added` (a second four-count record would be a `no-twins` twin); its docstring is widened
  to say it holds four counts (cards, issues, documents, comments) and what they mean where it is used.
- `domain/incoming.py`: `IncomingEntry.project` becomes `ProjectRecord | None` (`None`: format 1 or tree, nothing
  recorded); new `PlacedEntry(target: ProjectRecord, registered: bool, entry: IncomingEntry)`, where an entry lands
  and whether the import registers it.
- `domain/errors.py`: `ProjectNotEmpty(replacements: tuple[Replacement, ...])` (replaces its four fields);
  new `RootHeld(recorded: ProjectRecord, holder: ProjectRecord)`, `RootsMissing(projects: tuple[ProjectRecord,
  ...])`. Fields only, no message text. The two duplicate-entry texts and the format 1 / tree / envelope acceptance
  need no new error: `SnapshotMalformed(detail)` carries them.

### 2. Pure rules — `application/logic/` (unit tier)

- `snapshot_entry.py` → `snapshot_entries(raw: object) -> tuple[Mapping[str, object], ...]` (rename the file to fit,
  e.g. `snapshot_entries.py`): step 2 — unwrap, version, every entry's shape, none, duplicate ids then roots; for
  format 1 and tree, one mapping with no `project` key and only the body keys present in the file. `_check_entry` is
  kept.
- `incoming_entry.py`: step 3 — an entry without `project` gives `project=None`; a missing body key reads `[]` only
  for such an entry (a format 2 entry's keys were checked in step 2).
- `import_target.py`: the one-entry rule takes `recorded: ProjectRecord | None` and a `now: str`; with `None` it
  answers `ProjectRecord(fresh, cwd_name, cwd, now)` (the planner may pass `cwd` as a `PurePath`, or its name and
  text).
- new `recorded_targets.py`: step 4's multi-entry rule over the registered records and, per entry, whether a folder
  exists at its recorded root (computed by the service through the port of §3 for each recorded root before the
  call, or passed as a predicate the service fills); answers the `PlacedEntry` list or raises `RootHeld` /
  `RootsMissing`. The absolute check is here (pure).
- new `replacements.py` (or inside the service if `xarch` would call it a forwarding rule): step 5 over the placed
  entries and each target's current counts.
- `distinct_ids.py`: over every entry (a sequence of `IncomingEntry`).
- `safe_documents.py`: unchanged, called once per entry.
- `import_report.py`: one line per `PlacedEntry`, `removed` from the replacement of its target or zeros, the stored
  record of each target, sums, `not_found_edges` over all entries.

No I/O and no clock in any of them (`uses.never`).

### 3. Ports, adapters, fakes

| Port | Change | Adapter | Fake |
|---|---|---|---|
| `BoardLoader` | `load(placed: Sequence[PlacedEntry], replaced: Collection[str]) -> None`: step 8.2 in one atomic step; `SnapshotInconsistent(reason)` on a refused row, nothing written | `DbBoardLoader`: one `BEGIN IMMEDIATE`, the project rows, one `DELETE FROM entities WHERE project_id = ?` per replaced id, then `_write`'s entity part for every entry, then its link part for every entry | `FakeBoardLoader`: registers the new projects in the fake current project, removes every entity of each replaced project from the fake repos together with what cascades from them (cards, issues, documents, their comments, tags, outgoing blockers and refs), keeps other projects' edges into it (so not through `FakeCardRepo.delete` / `drop` or the repos' `delete`, which remove incoming edges and refs too), then adds every entry's entities and then their links; `refusal` as today, raised before anything changes |
| a folder check (recommended on `SourceFiles`, `application/ports/source_files.py`) | `folder(path: Path) -> bool`: whether a folder exists at `path`, symlinks followed; `False` for a file or nothing. Reads only. | `LocalSourceFiles` over a new `LocalFiles` method in `platform/files.py` | `FakeSourceFiles` gains the folders it answers `True` for (constructor argument), reachable through `helpers.wired` |

`DocumentBackups.read`/`write`/`discard`, `DocumentRepo.in_project` (old document ids, step 8.4),
`CardRepo.in_project`/`owner`/`graph`, `IssueRepo.in_project`, `CommentRepo.get`/`in_project`,
`CurrentProject.at`/`registered`, `LinkService.reindex`, kernel `IdSource` and `Clock` are reused as they are.

### 4. Service — `application/services/import_service.py`

`ImportService` gains the kernel `Clock` and the folder-check port; `load(cwd: Path, file: Path, replace:
Collection[str]) -> ImportReport` runs steps 1-10 (8.1, 8.3, 8.4 around `loader.load`); `_require_unowned` compares
with the replaced set; `_require_empty` becomes the step 5/7 check that raises `ProjectNotEmpty(replacements)` when a
replacement's id is not in `replace`. The fresh id is taken only when step 4 needs one (the one-entry path, as
today); `Clock.now()` only for a no-record entry.

### 5. Contract — `contract/`

- `commands.py`: `ImportBoard(cwd: Path, file: Path, replace: tuple[str, ...] = ())` — the ids of the projects the
  caller agrees to replace.
- `results.py`: `Occupied(replacements: tuple[Replacement, ...])`; new `Held(recorded: ProjectRecord, holder:
  ProjectRecord)`, `Rootless(projects: tuple[ProjectRecord, ...])`; `ImportBoardResult = Imported | Unreadable |
  Corrupt | Inconsistent | Owned | Repeated | Occupied | Held | Rootless`.
- `__init__.py`: `Replacement`, `Held`, `Rootless` in the imports and `__all__`.

### 6. Controller and wiring

`BoardController.load` passes `cmd.replace` and maps `ProjectNotEmpty` → `Occupied(error.replacements)`, `RootHeld`
→ `Held`, `RootsMissing` → `Rootless`. `unlit/bootstrap/app.py` gives the service `SystemClock()` and the folder
check; `tests/modules/board/application/helpers.py` `wired()` likewise (`FakeClock(now)`, the fake's folders).

### 7. CLI — `unlit/cli/commands/snapshot.py`

`import_snapshot` gains `yes: bool = _Yes` (a module-level `typer.Option(False, "--yes", help=...)` with this
command's help, not `projects.py`'s), the help texts and docstring of "The command", the terminal function, the flow
of "The command line", and `match` arms: `Occupied(replacements)` (refuse or confirm, as above), `Held(recorded,
holder)` → `refuse("ProjectAlreadyExistsError", ...)`, `Rootless(projects)` → `refuse("ProjectRootNotFoundError",
...)`. `_import_text` gains ` [replaced]`. The stderr lines are written with `typer.echo(..., err=True)`.

No change to the schema, migrations, `terminal.py`, `main.py`, `export`, the profile, the guard test.

## Tests

Conventions as 02.6.2 "Tests" (`pytest.param(..., id=...)` with `brd` origins in ids, no branches in a test body,
literal ids, the builders of `helpers.py`, a hand-built entry helper per file as `brd:test_snapshot.py:470-496`). The
rows of 02.6.2 that assert an interim refusal are **replaced**, not kept beside the new behaviour:
`tests/modules/board/application/logic/test_snapshot_entry.py` (format 1, tree, envelope, two entries; renamed with
its rule) and `tests/acceptance/test_import.py:201-208` ("refused in this slice" ids). Rows that pin a shape this
slice changes are updated with it: the four-field `Occupied` / `ProjectNotEmpty` rows (rendering, use case, domain),
`ImportBoard`'s calls where `replace` is sent, `import --help`'s argument help and docstring, and the signature of
each changed rule's tests.

**unit — `tests/modules/board/domain/test_published.py`, `test_errors.py`, `test_incoming.py` (extended).** Reason:
new and reshaped domain records keep their fields (frozen, equality); `IncomingEntry(project=None, ...)` allowed.

**unit — `tests/modules/board/application/logic/` (one file per rule, extended or new).** Reason: pure rules, one
table per rule (design l. 161).
- shapes: `{"ok": true, "data": V2}` → its entry; `{"data": V2}` (no `ok`) → its entry; `{"ok": false, "data":
  V2}` → its entry; `{"data": {"data": [node]}}` → a tree entry; `{"brd_export": 1, "cards": [node]}` → one entry,
  no `project`; `{"brd_export": 1}` → one entry, all lists empty after records; `{"brd_export": 1.0}`, `{"brd_export":
  true}` → `unsupported brd_export version 1.0` / `True`; `[node]` and `{"ok": true, "data": [node]}` → a tree entry;
  `{"data": "x"}`, `{"data": 5}` → the "expected" text; two entries → two entries; two entries with one id → ``...
  with id {id}``; with one root → ``... with root_path {root}``; one id and one root both repeated → the id text;
  three entries, the second and third repeating → the first repeat named; a malformed third entry before a duplicate
  id of the first two → the malformed text (every entry's shape first).
- records: a format 1 entry with `cards: 5` → ``malformed snapshot: TypeError: cards must be a list, got int``; a
  tree node carrying `blockers`, `parent_id: "x"`, `project` → ignored, parent by nesting; a `blocked` tree node →
  `todo`; a format 2 entry's records unchanged (existing rows).
- one-entry placement: no current project and no record → `ProjectRecord(AN_ID, "restored", "/x/restored", NOW
  text)`, registered; current project and no record → the current project; existing rows kept.
- recorded placement (`brd:test_snapshot.py:702-812`): id registered → that registry record, not registered, even
  with another recorded root and name; else root held by another id → `RootHeld(recorded, holder)`, raised before a
  later missing root is looked at; else a relative root, a root with no folder, a root that is a file → set aside,
  and all set aside named in one `RootsMissing` in file order, even after a valid entry; else the four recorded
  fields, registered; the current project plays no part.
- replacements: a non-registered target holding only a comment-less card, only an issue, only a document, only a
  comment-carrying card → a replacement with those counts and the entry's `added`; an empty registered target, a new
  project → none; file order kept.
- distinct ids: an id repeated across two entries → refused; distinct across entries → nothing.
- report: two lines in file order; a replaced target's `removed`; sums over lines; `not_found_edges` over both
  entries; a line's project the stored record.

**integration — `tests/modules/board/application/test_import_board.py` (extended).** Reason: the use case's `Result`
table through the controller with fakes (design l. 162-163); one table, one row per variant. Rows changed or added:

| id | given | when | then |
|---|---|---|---|
| imported into the empty current project | as 02.6.2 | `ImportBoard(ROOT, Path("s.json"))` | `Imported(...)` as 02.6.2 |
| non-empty target, not agreed (`brd:test_snapshot.py:923`) | `HOME` holds one card and a comment on it | same | `Occupied((Replacement(HOME_RECORD, Removed(1, 0, 0, 1), Removed(...entry...)),))` |
| root held (`:793`) | two entries; the first's recorded root is `AWAY_RECORD.root_path` under another id | same | `Held(recorded, AWAY_RECORD)` |
| roots missing (`:743`) | two entries whose roots the fake has no folder for | same | `Rootless((first, second))` |
| unreadable, corrupt, inconsistent, owned, repeated | as 02.6.2 | same | as 02.6.2 |

Beside it, standalone tests on `wired()`'s fakes, each origin in its id:
- agreed replacement (`:949,985,1216`): `replace=(HOME.id,)` → `Imported`, the line's `removed` the old counts, the
  old entities gone from the fakes, the new ones there, the registry record of `HOME` unchanged even with a renamed
  recorded project; `replace` naming another id only → `Occupied`;
- ids move between two replaced projects (`:1021`): both agreed, cards swapped → `Imported`, each card in the other
  project;
- owner not replaced (`:1052`): an entity or a comment owned by `AWAY`, which is no target, with `HOME` agreed →
  `Owned` / `Repeated` naming `AWAY`, nothing written, no backup written;
- order before the confirmation (`:1007,1089`): a non-empty target with duplicate ids, a duplicate path, a duplicate
  stem → `Corrupt`, not `Occupied`;
- old backups (`:1108`): after an agreed replacement, the old document absent from the entry loses its backup, the
  one with new `content` holds the new bytes, `AWAY`'s backup untouched; a re-import with the same document and no
  `content` → its old backup discarded;
- failed replacement (`:1140,1166`): loader refusal with `HOME` agreed → `Inconsistent`, every old entity still in
  the fakes, every backup byte for byte as before (the changed one put back, the new one removed);
- incoming edges (`:1182`): an `AWAY` card blocked by and referring to a `HOME` card survives `HOME`'s replacement;
  `not_found_edges` 0;
- multi-entry placement (`:702,725,778`): one entry by id into `HOME` (registered false), one at an existing recorded
  root (registered true, four recorded fields, in the fake registry), `cwd` in `AWAY` ignored;
- format 1 / tree into no current project (`:538`): registered with `AN_ID`, the folder's name, `str(cwd)`, `NOW`'s
  isoformat; into `HOME`: lands there;
- cross-entry edges (`:843`): a blocker and an explicit ref into the other entry, the entries in either order →
  `not_found_edges` 0, both edges stored;
- links reindexed across entries: a card of entry 1 whose description holds `[[<id of an entry 2 card>]]` → the
  `link` ref after the call.

**unit (adapter) — `tests/modules/board/adapters/test_db_board_loader.py` (extended), the folder check's adapter
test (`test_local_source_files.py`, extended).** Reason: SQL and file checks on a real SQLite file and a temporary
folder (design l. 164).
- loader: two entries, one registering, cards of each blocked by the other's → every row read back; a replaced
  project with a nested card tree (parent and child, so the one-statement delete is pinned), an issue, a document, a
  comment, a tag, a ref → all its old rows gone, its `projects` row kept, the new rows there; another project's
  `blocked_by` row and explicit ref pointing into it kept; a refusal (a comment on an unknown entity) after a wipe →
  every old row of the replaced project still there and no new project row.
- folder check: a folder → `True`; a file, nothing → `False`; a symlink to a folder → `True`.

**rendering — `tests/cli/commands/test_snapshot.py` (extended).** Reason: what each answer shows and what the
command line sends, with `Mock(spec=BoardController)` (`load.side_effect` for two answers), the terminal function
replaced by `monkeypatch.setattr` where a terminal is wanted (`docs/project/testing.md` rendering tier).
- no terminal, no `--yes`, `Occupied` of one and of two replacements → `ProjectNotEmptyError` with the exact joined
  text; stderr empty; `load` called once.
- `--yes`: the exact stderr line per replacement (removed then added, comma-separated, ` / ` between); no `[y/N]`;
  the calls `[call(ImportBoard(cwd, Path("s.json"))), call(ImportBoard(cwd, Path("s.json"), (id1, id2)))]`; the
  second answer's envelope on stdout (parsed from the first `{`); with `--pretty`, the item line ending
  ` [replaced]`, the stderr line absent from stdout.
- terminal, answers `y\n`, `yes\n`, `Y\n` → the second call made, the second answer shown; `n\n`, `no\n`, `\n`, an
  empty input (end of input) → `Aborted`, `Import cancelled; nothing was written.`, one call; `maybe\ny\n` → `Error:
  invalid input` on stderr, then the second call; stderr holds the replacing line and `Replace 1 project(s)? This
  cannot be undone. [y/N]`; with two replacements `Replace 2 project(s)?`. No rendering row asserts an exit code
  (`docs/project/testing.md` 3.3); exit codes are acceptance's.
- the second answer is `Occupied` again → `ProjectNotEmptyError` over its replacements, no second prompt.
- `Held` and `Rootless` (one and two projects) → the exact texts, JSON and `--pretty`.
- the pretty line: ` [registered]` wins when `registered` (even with a non-zero `removed`); ` [replaced]` when any
  `removed` count is non-zero (comments only included); nothing when all zero.
- help: `import --help`, its folded text holds `current project`, `multi-project`, `already has entities`,
  `--yes`, `is replaced`, `without asking`, and `brd tree` (`brd:test_snapshot.py:889-902`).

**acceptance — `tests/acceptance/test_import.py` (extended).** Reason: the command end to end through the real
wiring (design l. 165-167). The client's stdin is not a terminal, so acceptance covers `--yes` and the refusal;
answers at a prompt are covered by rendering and integration (an acceptance test may import only `bootstrap`).
Each refusal also checks nothing changed (the board listings, `projects`, the backup folder) and, when it comes
before step 7, that stderr is empty. A write that fails after `--yes` agreed (the store refusal of step 8.3) is the
exception: stderr holds the replacing line of each replacement. A successful `--yes` replacement also writes to
stderr, so the file's `_data` / `_error` helpers, which assert an empty stderr, do not serve those two cases.
- shapes (`:125,132,538`, `brd:test_cli.py:685`): the `{"ok": true, "data": ...}` output of `export` as the file →
  cards 2; `tree`'s envelope from a project with a blocker into a fresh store → `(imported, cards) == (2, 2)`,
  `not_found_edges` 0; again → `ProjectNotEmptyError`; again with `--yes` → `removed.cards` 2; `{"brd_export": 1,
  "cards": [node]}` and `[node]` from an unregistered folder of a fresh store → registered with the folder's name,
  its resolved path, a uuid id, `created_at` of ISO shape, the report's `project` equal to `projects`'s item, `list`
  the card.
- v1/tree specifics: a tree id owned by another project (`:622`) → `EntityAlreadyExistsError` naming the owner;
  unknown edge targets in v1 and tree form (`:573`) → counted and kept; a tree blocker already on the board (`:279`)
  → 0; the malformed v1 rows of `:230` (v1 `cards: 5`; a v1 card without `title`) → `malformed snapshot: ...`;
  v1 per-project uniqueness (`brd:test_project_scope.py:742`) → imported.
- multi-entry (`:702-867`): matched by id with a recorded root elsewhere; `export --all` of two projects into a
  fresh store from an unregistered folder → both registered as recorded, `projects` equal to the recorded list, each
  project's `list` its card; every missing root named (two missing folders, a file, `relative/dir`) and nothing
  registered; the same file after `mkdir` → imported; `cwd` in a registered project ignored; a root `init`-ed under
  another id → `ProjectAlreadyExistsError` naming the root, the squatter's id and `alone`; non-empty target in one-
  and two-entry files → `ProjectNotEmptyError` with name, id, `--yes`, stderr empty; cross-entry edges with the
  entries reversed → 0 not-found, `show` blockers and explicit ref as before; duplicate card id, project id, root
  across entries → `ImportFormatError` with the id / root.
- replacement with `--yes` (`:985-1283`): the stderr line `unlit: replacing {name} ({root}): -3 cards, -1 issues,
  -1 documents, -1 comments / +2 cards, +1 issues, +1 documents, +1 comments` (after adding a card and renaming one),
  the exported snapshot equal to the file afterwards, no `[y/N]` in stderr; `--yes --pretty` → line ends
  ` [replaced]`, stderr line not in stdout; validation before the prompt (duplicate ids, path, stem) with `--yes` →
  `ImportFormatError`, stderr empty; ids moved between two replaced projects; an empty registered target with a tree
  file → stderr empty, `removed` zeros, `--human` without `[replaced]`; an id / a comment owned by a project not
  replaced → `EntityAlreadyExistsError` naming it, stderr empty; old backups removed after commit (and the
  no-content re-import); a failed replacement (a comment on `does-not-exist`: the replacing line on stderr) and a
  malformed one (an issue without `title`: refused at step 3, stderr empty) → board and backups unchanged; incoming
  edges survive and reconnect (`not-found` then `done`); the project
  row kept with a renamed recorded project; source files in the project never touched, `docs/absent.md` not
  created; a replaced project's paths and stems freed; the two-machine round trip (`:1253`): `export --all` into a
  fresh store with `--yes` → registered both, `removed` zeros, stderr without `replacing`, `export --all` equal by
  project id; again → each `removed` equal to its own counts, export unchanged.
- the no-terminal refusal (`:923`): `export` of the populated project into itself without `--yes` →
  `ProjectNotEmptyError`, stderr empty, board and backups unchanged; `--pretty` → `Error (ProjectNotEmptyError): ...`.

### Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all clean with this change alone.

## Error paths

New or changed against 02.6.2 "Error paths" (every other row there stands, except the removed several-entries row):

| Condition | `error.type` | Message |
|---|---|---|
| `brd_export` neither the integer 2 nor the integer 1 | `ImportFormatError` | ``unsupported brd_export version {v!r}`` |
| neither a `brd_export` object, nor a list, nor an object whose `data` is a list (after one unwrap) | `ImportFormatError` | ``expected a `brd export` object or a `brd tree` snapshot list`` |
| two format 2 entries with one id / one root | `ImportFormatError` | ``snapshot has two project entries with id {id}`` / ``... with root_path {root_path}`` |
| an entity id repeated, across entries too | `ImportFormatError` | ``snapshot contains duplicate ids`` |
| a recorded root registered under another id (multi-entry) | `ProjectAlreadyExistsError` | ``{root_path} is already the root of project {holder} ({holder_id}), not of the snapshot's {name} ({id}); import that entry alone from its directory`` |
| recorded roots not absolute or no folder (multi-entry) | `ProjectRootNotFoundError` | ``no directory at the recorded root of {name} ({root_path}), ...; create those directories, or import each entry alone from its directory`` |
| an entity / comment owned by a project not replaced | `EntityAlreadyExistsError` | as 02.6.2 |
| non-empty targets, no `--yes`, no terminal | `ProjectNotEmptyError` | ``target project already has entities: {name} ({id}) has {c} cards, {i} issues and {d} documents[; ...]; pass --yes to replace their contents`` |
| the prompt declined, empty, end of input, Ctrl-C | `Aborted` | ``Import cancelled; nothing was written.`` |
| the board changed between the two calls | `ProjectNotEmptyError` | as above, over the second answer |
| a store constraint fails during a replacement | `ImportFormatError` | ``snapshot is internally inconsistent: {sqlite message}``; old contents, registry and backups as before |

Exit 1 for every refusal, 0 on success, 2 for Typer usage errors (an unknown option, a missing `FILE`).

## Decisions recorded

- **The confirmation is two controller calls** (see "The two calls"), as `unlit purge`: the application cannot
  prompt and `cli/` cannot implement a port. The import command carries the agreed project ids rather than a bare
  flag, so a project that became non-empty between the calls is never wiped without being shown; that case refuses
  instead of asking twice. `brd` has one call and no such window.
- **The stderr line says `unlit: replacing`** where `brd`'s says `brd: replacing`: it is the program naming itself,
  as `unlit`'s other texts say `unlit projects` / `unlit init` where `brd`'s say `brd ...`. stderr is not part of the
  envelope a skill parses. *(Overrule to `brd:` for byte parity; one string and its test rows.)*
- **Format 1 is the integer `1`**, by the same strictness 02.6.2 chose for `2`. *(Overrule to `== 1` with the `2`
  rule.)*
- **Format 1 and tree records get 02.6.2's up-front checks** (02.6.2 "Decisions: records are checked up front"),
  including the document-id safety check; a v1 `cards` that is not a list answers 02.6.2's `TypeError: cards must be
  a list` text rather than `brd`'s flatten error (same `error.type`, same `malformed snapshot: ` start).
- **A no-record project's `created_at` and name are what `unlit init` would store** (`clock.now().isoformat()`, the
  resolved working directory's name), since `brd` uses its own `brd init` values (`brd:snapshot.py:259-263`).
- **`brd` oddities ported:** an object whose `data` is an object is unwrapped even when it has `brd_export`; a
  replaced project keeps its registry row whatever the entry records; other projects' edges into a replaced project
  are kept and read not-found until the ids return; a recorded root is compared to registered roots as a string;
  links in other projects that named a replaced entity are not reindexed.
- **The single space Click writes to stdout** before reading the answer (`typer.confirm(err=True)`) is kept, as in
  `brd`; tests parse the envelope from the first `{`.

## Not ported, with the reason

- `brd:test_snapshot.py:937-983`'s prompt answers as acceptance tests: an acceptance test may not import `unlit.cli`
  to stand in for a terminal; they are rendering tests (what is shown and sent) plus integration tests (what an
  agreed call writes).
- A snapshot written by the real `brd`: 02.6.4.

## Out of scope

- The `brd`-written fixture (02.6.4); `prompt`, the help epilog, the README, root help order (story 7).
- Any change to `export` or other commands; the schema, migrations, `terminal.py`, `main.py`, the profile,
  `tests/architecture/test_rules.py`, CI; `uv tool install`, `~/.local`, the `brd` repository.
- Reindexing links of entities outside the import.

## For the planner

xarch refuses a port method, fake or file no test of its tier reaches, so each new name lands in the task that first
tests it, and the command stays reachable after every task. A workable cut: (1) shapes and records — format 1, tree,
envelope, `project=None`, no-record placement with the clock — end to end through rendering and acceptance; (2)
multi-entry placement — duplicate entries, `RootHeld`, `RootsMissing`, the folder check, the multi-entry loader —
end to end; (3) replacement — `Replacement`, `Occupied` reshaped, `replace` in the command, the wipe, old backups,
`--yes`, the terminal function, the prompt, `[replaced]` — end to end. Lines up to 140; no `#` comments.
Review Focus should weigh: no stderr output on any refusal before step 7; nothing wiped or registered after a failed
replacement, backups byte for byte; a project made non-empty between the two calls never wiped; `[registered]` over
`[replaced]`; end of input at the prompt as a no; a tree node's `parent_id` never used.

---

# 02.6.3 board: `import` replacement, placement by record and the other accepted shapes — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `unlit import FILE [--yes] [--pretty|--human]` does all that `brd import` does: it accepts format 1, a bare tree
list and a full envelope; it places a multi-project snapshot by record; it replaces a non-empty project only after
`--yes` or a `y`/`yes` at a terminal prompt.

**Architecture:** The rules stay pure in `application/logic/` (`snapshot_entries`, `incoming_entry`, `import_target`,
the new `recorded_targets` and `replacements`, `distinct_ids`, `import_report`); `ImportService.load` runs the ten steps
of the spec over every entry and raises `ProjectNotEmpty(replacements)` unless the command agreed to replace each one;
`BoardLoader.load(placed, replaced)` writes every entry in one `BEGIN IMMEDIATE` transaction, wiping each replaced
project with one `DELETE FROM entities WHERE project_id = ?`. The confirmation is the command line's: it sends
`ImportBoard` once with no agreed ids, and on `Occupied` refuses, or prints and asks, then sends it again with them.

**Tech Stack:** Python 3.13, Typer, SQLite (`sqlite3`), pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/02-6-3-board-import-74a1bded.md` (prepended above; cited below as *spec*, by section).

## Global Constraints

- Gates, all clean after **every** task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- After adding names to an import list, `uv run ruff check --fix` puts them in the order ruff wants (`I` rules);
  the plan says where a name goes, ruff has the last word on order.
- Lines up to 140 characters; no `#` comments in `unlit/` or `tests/`; docstrings state a contract only.
- No new runtime dependency; schema, migrations, `terminal.py`, `main.py`, `export`, the profile and
  `tests/architecture/test_rules.py` unchanged.
- Run `uv run xarch where <path>` before creating each new file (checked while planning for
  `application/logic/recorded_targets.py`, `application/logic/replacements.py`, `application/logic/snapshot_entries.py`
  and their tests: logic part, unit tier).
- No I/O and no clock in `application/logic/` (`uses.never`); no callbacks passed to logic (`no-callbacks`); a method
  that only forwards its arguments is a `weak` finding that fails `--strict`.
- Same JSON envelope, field names, `error.type` and exit codes as `brd`: exit 1 for every refusal, 0 on success, 2 for
  Typer usage errors.
- `Result` variant names are one word: `Held`, `Rootless`; `Occupied` is reshaped.
- Tests: `pytest.param(..., id=...)` with `brd` origins in ids, no branches in a test body, literal ids, a use case's
  `Result` table with one row per variant; no rendering row asserts an exit code.
- Do not push, do not run `uv tool install`, do not touch `~/.local`. Never `git stash` bare.
- The stderr line starts `unlit: replacing` (spec "Decisions"); format 1 is the **integer** `1` (`type(v) is int`).

## Review Focus

1. **Any refusal before step 7 prints nothing on stderr**, `--yes` included (duplicate ids, a duplicate path or stem, an
   owned id, a held root, missing roots): a person piping stderr must see a replacing line only for an import that will
   go ahead. Pinned by Task 3 Step 5 (`_error`, which asserts an empty stderr, used with `--yes`) and Task 4 Step 21.
2. **A failed replacement changes nothing**: no project registered, nothing wiped, every backup byte for byte as it
   was (a changed one put back, a new one removed). Pinned by Task 2 Step 9 (adapter), Task 2 Step 13 (use case) and
   Task 3 Step 5 (acceptance, both the store refusal and the malformed case, backups compared as bytes).
3. **A project that became non-empty between the two calls is never wiped**: agreeing to `HOME` only must not let
   `AWAY` be replaced. Pinned by Task 2 Step 13 (`replace` naming another id), Task 3 Step 1 (a second `Occupied` is
   refused without asking again, with and without `--yes`) and Task 4 Step 13 (two non-empty targets, one agreed →
   `Occupied` of both, nothing written).
4. **End of input or Ctrl-C at the prompt is a no**, and so is an empty line; only `y`/`yes` in any case goes on. Pinned
   by Task 3 Step 1 (`""`, `"\n"`, `"n\n"`, `"no\n"` → `Aborted`, one call).
5. **A tree node's `parent_id`, `project` and `blockers` are never used**, and a recorded root that is relative is
   refused even when that relative folder exists under the working directory. Pinned by Task 1 Step 7 (unit) and Task
   4 Step 21 (acceptance, `relative/dir` created under the working directory).

---

## File map

| File | Task | Change |
|---|---|---|
| `unlit/modules/board/domain/incoming.py` | 1 | `IncomingEntry.project: ProjectRecord \| None`; new `PlacedEntry` |
| `unlit/modules/board/application/logic/snapshot_entry.py` → `snapshot_entries.py` | 1, 4 | step 2; duplicate entries in 4 |
| `unlit/modules/board/application/logic/incoming_entry.py` | 1 | no `project`, missing body keys read `[]` |
| `unlit/modules/board/application/logic/import_target.py` | 1 | takes the entry, `cwd: PurePath`, `now`; answers `PlacedEntry` |
| `unlit/modules/board/application/services/import_service.py` | 1, 2, 4 | clock (1); every step over entries (2); folder check, multi branch (4) |
| `unlit/bootstrap/app.py`, `tests/modules/board/application/helpers.py` | 1, 4 | the service's new collaborators |
| `unlit/cli/commands/snapshot.py` | 1, 2, 3, 4 | `FILE` help (1); `Occupied` text (2); `--yes`, prompt (3); `Held`, `Rootless`, docstring (4) |
| `unlit/modules/board/domain/published.py` | 2 | `Replacement`; `Removed` docstring |
| `unlit/modules/board/domain/errors.py` | 2, 4 | `ProjectNotEmpty(replacements)` (2); `RootHeld`, `RootsMissing` (4) |
| `unlit/modules/board/application/logic/replacements.py` (new) | 2 | step 5 |
| `unlit/modules/board/application/logic/distinct_ids.py` | 2 | over every entry |
| `unlit/modules/board/application/logic/import_report.py` | 2 | one line per placed entry |
| `unlit/modules/board/application/ports/board_loader.py` | 2 | `load(placed, replaced)` |
| `unlit/modules/board/adapters/db_board_loader.py` | 2 | the wipe, every entry |
| `tests/fakes/fake_board_loader.py`, `fake_card_repo.py`, `fake_issue_repo.py`, `fake_document_repo.py` | 2 | the fake wipe |
| `unlit/modules/board/contract/{commands,results,__init__}.py` | 2, 4 | `replace`, `Occupied`, `Replacement` (2); `Held`, `Rootless` (4) |
| `unlit/modules/board/application/controller.py` | 2, 4 | the new mappings |
| `unlit/modules/board/application/logic/recorded_targets.py` (new) | 4 | step 4, multi-entry |
| `unlit/modules/board/application/ports/source_files.py`, `adapters/local_source_files.py`, `unlit/platform/files.py`, `tests/fakes/fake_source_files.py` | 4 | `folder(path: str) -> bool` |

**Refinements of the spec, each within its latitude (spec "Required outcome" lets the planner refine names):**

- The folder check is `SourceFiles.folder(path: str) -> bool` (a recorded root is a string), not `folder(path: Path)`:
  `LocalSourceFiles.folder` then turns the string into a `Path` before calling `LocalFiles.is_folder`, so it is not a
  plain forward, which `xarch check --strict` reports as `weak` (checked while planning).
- The service gives `recorded_targets` the set of recorded roots where a folder exists (`folders: Collection[str]`),
  not a predicate: `no-callbacks` forbids passing a callable to logic.
- `import_target` takes the entry and answers a `PlacedEntry`, so the one-entry and multi-entry paths answer the same
  record; `now` is `str | None`, given only when the entry records no project, so the clock is read only then.

---

### Task 1: Shapes and records — format 1, a tree list, an envelope, an entry with no recorded project

**Files:**
- Modify: `unlit/modules/board/domain/incoming.py`
- Rename: `unlit/modules/board/application/logic/snapshot_entry.py` → `unlit/modules/board/application/logic/snapshot_entries.py`
- Modify: `unlit/modules/board/application/logic/incoming_entry.py:12-27`
- Modify: `unlit/modules/board/application/logic/import_target.py` (whole file)
- Modify: `unlit/modules/board/application/services/import_service.py:1-51`
- Modify: `unlit/bootstrap/app.py:83-84`, `tests/modules/board/application/helpers.py:87`
- Modify: `unlit/cli/commands/snapshot.py:31`
- Test: `tests/modules/board/domain/test_incoming.py`
- Rename + rewrite: `tests/modules/board/application/logic/test_snapshot_entry.py` → `test_snapshot_entries.py`
- Test: `tests/modules/board/application/logic/test_incoming_entry.py`, `test_import_target.py`
- Test: `tests/modules/board/application/test_import_board.py`, `tests/cli/commands/test_snapshot.py`, `tests/acceptance/test_import.py`

**Interfaces:**
- Consumes: kernel `Clock` (`unlit/kernel/time.py`, `now() -> datetime`), `FakeClock` (`tests/fakes/fake_clock.py`), `SystemClock` (`unlit/platform/clock.py`).
- Produces:
  - `PlacedEntry(target: ProjectRecord, registered: bool, entry: IncomingEntry)` in `unlit/modules/board/domain/incoming.py`.
  - `IncomingEntry.project: ProjectRecord | None`.
  - `snapshot_entries(raw: object) -> tuple[Mapping[str, object], ...]` in `logic/snapshot_entries.py`.
  - `incoming_entry(entry: Mapping[str, object]) -> IncomingEntry` (accepts an entry with no `project`).
  - `import_target(owner: Owner | None, registered: Sequence[ProjectRecord], entry: IncomingEntry, cwd: PurePath, fresh: str, now: str | None) -> PlacedEntry`.
  - `ImportService(files, current, cards, issues, documents, comments, backups, loader, ids, clock, links)`.

- [ ] **Step 1: Write the failing domain tests**

Append to `tests/modules/board/domain/test_incoming.py`, and change its import line to
`from unlit.modules.board.domain.incoming import IncomingCard, IncomingDocument, IncomingEntry, PlacedEntry`:

```python
def test_an_entry_may_record_no_project():
    entry = IncomingEntry(None, (_card(C1),), (), (), (), (), ())
    assert (entry.project, entry.entity_ids()) == (None, (C1,))


def test_a_placed_entry_names_its_target_whether_the_import_registers_it_and_its_entry():
    entry = IncomingEntry(None, (), (), (), (), (), ())
    placed = PlacedEntry(RECORD, True, entry)
    with pytest.raises(FrozenInstanceError):
        placed.registered = False
    assert ([field.name for field in fields(PlacedEntry)], placed) == (
        ["target", "registered", "entry"], PlacedEntry(ProjectRecord(RECORD.id, "source", "/r/source", OLD), True,
                                                       IncomingEntry(None, (), (), (), (), (), ())))
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/modules/board/domain/test_incoming.py -q`
Expected: FAIL — `ImportError: cannot import name 'PlacedEntry'`.

- [ ] **Step 3: Implement the domain change**

In `unlit/modules/board/domain/incoming.py`, replace the `IncomingEntry` class and append `PlacedEntry`:

```python
@dataclass(frozen=True)
class IncomingEntry:
    """One project entry read from a snapshot, every record checked: the project as recorded, `None` when the snapshot
    records none (format 1, a tree list), its cards each before its children (depth first, in the snapshot's order),
    its issues, documents, comments and tags, and its `explicit` references, each in the snapshot's order."""

    project: ProjectRecord | None
    cards: tuple[IncomingCard, ...]
    issues: tuple[Issue, ...]
    documents: tuple[IncomingDocument, ...]
    comments: tuple[Comment, ...]
    tags: tuple[EntityTag, ...]
    refs: tuple[StoredRef, ...]

    def entity_ids(self) -> tuple[str, ...]:
        """The ids of its cards, then of its issues, then of its documents, each in its order."""
        return (*(item.card.id for item in self.cards), *(issue.id for issue in self.issues),
                *(item.document.id for item in self.documents))


@dataclass(frozen=True)
class PlacedEntry:
    """Where an import puts one entry: the project it lands in, as the registry stores it or is to store it, whether
    the import registers that project, and the entry."""

    target: ProjectRecord
    registered: bool
    entry: IncomingEntry
```

- [ ] **Step 4: Run them to see them pass**

Run: `uv run pytest tests/modules/board/domain/test_incoming.py -q`
Expected: PASS.

- [ ] **Step 5: Rename the shape rule and its test, then rewrite the test**

```bash
git mv unlit/modules/board/application/logic/snapshot_entry.py unlit/modules/board/application/logic/snapshot_entries.py
git mv tests/modules/board/application/logic/test_snapshot_entry.py tests/modules/board/application/logic/test_snapshot_entries.py
```

Replace the whole of `tests/modules/board/application/logic/test_snapshot_entries.py` with:

```python
import pytest

from unlit.modules.board.application.logic.snapshot_entries import snapshot_entries
from unlit.modules.board.domain.errors import SnapshotMalformed

OLD = "2026-01-02T03:04:05.000006+00:00"
PROJECT = {"id": "5e5e5e5e-5e5e-45e5-85e5-5e5e5e5e5e5e", "name": "source", "root_path": "/r/source", "created_at": OLD}
NODE = {"id": "c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1", "title": "t", "status": "todo", "created_at": OLD, "updated_at": OLD}
UNKNOWN = "expected a `brd export` object or a `brd tree` snapshot list"
ENTRY = "malformed snapshot: a project entry must be an object with project, cards, issues, documents, comments, tags, refs"
RECORDED = "malformed snapshot: an entry's project must be an object with string id, name, root_path, created_at"


def _entry(**more) -> dict:
    return {"project": dict(PROJECT), "cards": [], "issues": [], "documents": [], "comments": [], "tags": [], "refs": [], **more}


def _without(record: dict, key: str) -> dict:
    return {name: value for name, value in record.items() if name != key}


def _v2(*entries) -> dict:
    return {"brd_export": 2, "projects": list(entries)}


@pytest.mark.parametrize("raw, detail", [
    pytest.param({"hello": 1}, UNKNOWN, id="an object without brd_export or data is no snapshot (brd test_snapshot.py:148)"),
    pytest.param("x", UNKNOWN, id="a string is no snapshot"),
    pytest.param(5, UNKNOWN, id="a number is no snapshot"),
    pytest.param(None, UNKNOWN, id="null is no snapshot"),
    pytest.param({"data": "x"}, UNKNOWN, id="an object whose data is a string"),
    pytest.param({"data": 5}, UNKNOWN, id="an object whose data is a number"),
    pytest.param({"ok": True, "data": {"hello": 1}}, UNKNOWN, id="an envelope around no snapshot"),
    pytest.param({"data": {"data": _v2(_entry())}}, UNKNOWN, id="unwrapped only once (brd snapshot.py:178)"),
    pytest.param({"brd_export": 99}, "unsupported brd_export version 99", id="an unknown version (brd test_snapshot.py:148)"),
    pytest.param({"ok": True, "data": {"brd_export": 7}}, "unsupported brd_export version 7",
                 id="the version is read inside the envelope"),
    pytest.param({"brd_export": "2"}, "unsupported brd_export version '2'", id="the string 2 is not the version"),
    pytest.param({"brd_export": 2.0}, "unsupported brd_export version 2.0", id="the float 2.0 is not the version"),
    pytest.param({"brd_export": 1.0}, "unsupported brd_export version 1.0", id="the float 1.0 is not format 1"),
    pytest.param({"brd_export": True}, "unsupported brd_export version True", id="true is neither 1 nor 2"),
    pytest.param({"brd_export": None}, "unsupported brd_export version None", id="null is not the version"),
    pytest.param({"brd_export": 2}, "malformed snapshot: `projects` must be a list, got NoneType", id="projects missing"),
    pytest.param({"brd_export": 2, "projects": "x"}, "malformed snapshot: `projects` must be a list, got str",
                 id="projects not a list"),
    pytest.param(_v2(5), ENTRY, id="an entry that is not an object (brd test_snapshot.py:255)"),
    pytest.param(_v2({"project": dict(PROJECT), "cards": []}), ENTRY, id="an entry missing keys (brd test_snapshot.py:255)"),
    pytest.param(_v2(_without(_entry(), "project")), ENTRY, id="an entry without project"),
    pytest.param(_v2(_entry(project=5)), RECORDED, id="a project that is not an object"),
    pytest.param(_v2(_entry(project=_without(PROJECT, "root_path"))), RECORDED,
                 id="a project without root_path (brd test_snapshot.py:269)"),
    pytest.param(_v2(_entry(project={**PROJECT, "id": 5})), RECORDED, id="a project whose id is not a string"),
    pytest.param(_v2(), "snapshot has no project entries", id="no entries (brd test_snapshot.py:317)"),
    pytest.param(_v2(_entry(), _entry()), "snapshot has 2 project entries; only a one-project snapshot can be imported",
                 id="two entries are refused until placement by record"),
    pytest.param(_v2(_entry(), 5), ENTRY, id="every entry is checked before the count"),
])
def test_snapshot_entries_refuses(raw, detail):
    with pytest.raises(SnapshotMalformed) as raised:
        snapshot_entries(raw)
    assert raised.value.detail == detail


@pytest.mark.parametrize("raw, expected", [
    pytest.param(_v2(_entry(extra="kept")), (_entry(extra="kept"),), id="format 2: its one entry as it is"),
    pytest.param({"ok": True, "data": _v2(_entry())}, (_entry(),), id="a full envelope around format 2 (brd test_snapshot.py:132)"),
    pytest.param({"data": _v2(_entry())}, (_entry(),), id="an object whose data is format 2, with no ok"),
    pytest.param({"ok": False, "data": _v2(_entry())}, (_entry(),), id="whatever ok holds"),
    pytest.param({"brd_export": 1, "cards": [NODE], "projects": 5, "other": 1}, ({"cards": [NODE]},),
                 id="format 1: the body keys it has, its projects ignored (brd test_snapshot.py:538)"),
    pytest.param({"brd_export": 1}, ({},), id="format 1 with no body key"),
    pytest.param({"brd_export": 1, "cards": 5, "tags": []}, ({"cards": 5, "tags": []},),
                 id="format 1 body values are judged with the records"),
    pytest.param([NODE], ({"cards": [NODE]},), id="a bare tree list (brd test_snapshot.py:125)"),
    pytest.param([], ({"cards": []},), id="an empty tree list"),
    pytest.param({"ok": True, "data": [NODE]}, ({"cards": [NODE]},), id="a tree envelope (brd test_cli.py:685)"),
    pytest.param({"data": {"data": [NODE]}}, ({"cards": [NODE]},), id="unwrapped once, then the data list is a tree"),
    pytest.param({"brd_export": 2, "data": {"brd_export": 1}}, ({},),
                 id="an object whose data is an object is unwrapped even beside brd_export (brd oddity)"),
])
def test_snapshot_entries(raw, expected):
    assert snapshot_entries(raw) == expected
```

- [ ] **Step 6: Run it to see it fail**

Run: `uv run pytest tests/modules/board/application/logic/test_snapshot_entries.py -q`
Expected: FAIL — `ImportError: cannot import name 'snapshot_entries'`.

- [ ] **Step 7: Write the failing record tests**

In `tests/modules/board/application/logic/test_incoming_entry.py`, replace `_empty` with:

```python
def _empty(project: ProjectRecord | None = RECORD, **more) -> IncomingEntry:
    lists = {"cards": (), "issues": (), "documents": (), "comments": (), "tags": (), "refs": (), **more}
    return IncomingEntry(project=project, **lists)
```

Add these rows to the `test_incoming_entry_refuses` table (before its closing `])`):

```python
    pytest.param({"cards": 5}, "malformed snapshot: TypeError: cards must be a list, got int",
                 id="a format 1 cards that is no list (brd test_snapshot.py:230)"),
    pytest.param({"cards": [_without(_node(), "title")]}, "malformed snapshot: KeyError: 'title'",
                 id="a format 1 card without title (brd test_snapshot.py:230)"),
    pytest.param({"comments": [_without(_comment(), "body")]}, "malformed snapshot: KeyError: 'body'",
                 id="a format 1 record is checked as a format 2 one"),
```

Add these rows to the `test_incoming_entry` table (before its closing `])`):

```python
    pytest.param({}, _empty(None), id="an entry with no project and no body key: no project, six empty lists"),
    pytest.param({"cards": [_node(C1, blockers=[{"id": GHOST}], parent_id="x", project={"id": "p"},
                                  children=[_node(C2, status="blocked", parent_id="y")])]},
                 _empty(None, cards=(_card(C1), _card(C2, C1, "todo"))),
                 id="a tree node's blockers, parent_id and project are ignored: the parent is its nesting, blocked reads todo"),
    pytest.param({"issues": [_issue()], "tags": [{"entity_id": I1, "tag": "x"}]},
                 _empty(None, issues=(Issue(I1, "Bug", None, "open", None, OLD, LATER),), tags=(EntityTag(I1, "x"),)),
                 id="format 1 body keys present are read, the absent ones are empty"),
```

- [ ] **Step 8: Run it to see it fail**

Run: `uv run pytest tests/modules/board/application/logic/test_incoming_entry.py -q`
Expected: FAIL — the new rows raise `KeyError: 'project'`.

- [ ] **Step 9: Write the failing placement test**

Replace the whole of `tests/modules/board/application/logic/test_import_target.py` with:

```python
from pathlib import PurePosixPath

import pytest

from unlit.modules.board.application.logic.import_target import import_target
from unlit.modules.board.domain.incoming import IncomingEntry, PlacedEntry
from unlit.modules.board.domain.published import Owner, ProjectRecord

OLD = "2026-01-02T03:04:05.000006+00:00"
LATER = "2026-02-03T04:05:06.000007+00:00"
NOW = "2026-11-28T20:10:15.123456+00:00"
HOME = ProjectRecord(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", name="home", root_path="/r/home", created_at=OLD)
AWAY = ProjectRecord(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away", root_path="/r/away", created_at=LATER)
RECORDED = ProjectRecord(id="5e5e5e5e-5e5e-45e5-85e5-5e5e5e5e5e5e", name="source", root_path="/elsewhere/source", created_at=LATER)
FRESH = "7c9e6679-7425-40de-944b-e07fc1f90ae7"


def _entry(project: ProjectRecord | None) -> IncomingEntry:
    return IncomingEntry(project, (), (), (), (), (), ())


@pytest.mark.parametrize("owner, registered, entry, cwd, expected", [
    pytest.param(Owner(HOME.id, "home"), (HOME, AWAY), _entry(RECORDED), PurePosixPath("/r/home/src/deep"),
                 PlacedEntry(HOME, False, _entry(RECORDED)),
                 id="the current project wins, as registered, the recorded root ignored (brd test_snapshot.py:553)"),
    pytest.param(Owner(AWAY.id, "away"), (HOME, AWAY), _entry(HOME), PurePosixPath("/r/away"), PlacedEntry(AWAY, False, _entry(HOME)),
                 id="the current project wins whatever id the entry records"),
    pytest.param(None, (HOME, AWAY), _entry(RECORDED), PurePosixPath("/r/fresh"),
                 PlacedEntry(ProjectRecord(RECORDED.id, "source", "/r/fresh", LATER), True, _entry(RECORDED)),
                 id="none: registered with the recorded id, name and created_at at the working directory (brd test_snapshot.py:499)"),
    pytest.param(None, (HOME, AWAY), _entry(ProjectRecord(HOME.id, "source", "/x", LATER)), PurePosixPath("/r/fresh"),
                 PlacedEntry(ProjectRecord(FRESH, "source", "/r/fresh", LATER), True,
                             _entry(ProjectRecord(HOME.id, "source", "/x", LATER))),
                 id="none, the recorded id taken: the fresh id (brd test_snapshot.py:520)"),
    pytest.param(None, (), _entry(RECORDED), PurePosixPath("/r/fresh"),
                 PlacedEntry(ProjectRecord(RECORDED.id, "source", "/r/fresh", LATER), True, _entry(RECORDED)), id="none registered at all"),
    pytest.param(None, (HOME, AWAY), _entry(None), PurePosixPath("/x/restored"),
                 PlacedEntry(ProjectRecord(FRESH, "restored", "/x/restored", NOW), True, _entry(None)),
                 id="none, and nothing recorded: the fresh id, the folder's name, its path and now (brd test_snapshot.py:538)"),
    pytest.param(Owner(HOME.id, "home"), (HOME, AWAY), _entry(None), PurePosixPath("/r/home"), PlacedEntry(HOME, False, _entry(None)),
                 id="nothing recorded lands in the current project"),
])
def test_import_target(owner, registered, entry, cwd, expected):
    assert import_target(owner, registered, entry, cwd, FRESH, NOW) == expected
```

- [ ] **Step 10: Run it to see it fail**

Run: `uv run pytest tests/modules/board/application/logic/test_import_target.py -q`
Expected: FAIL — the old `import_target` answers a tuple and reads `recorded.id` of an `IncomingEntry`.

- [ ] **Step 11: Implement the three rules**

Replace the whole of `unlit/modules/board/application/logic/snapshot_entries.py` with:

```python
from collections.abc import Mapping

from unlit.modules.board.domain.errors import SnapshotMalformed

_BODY_KEYS = ("cards", "issues", "documents", "comments", "tags", "refs")
_ENTRY_KEYS = ("project", *_BODY_KEYS)
_PROJECT_KEYS = ("id", "name", "root_path", "created_at")
_UNKNOWN = "expected a `brd export` object or a `brd tree` snapshot list"
_ENTRY = "malformed snapshot: a project entry must be an object with project, cards, issues, documents, comments, tags, refs"
_PROJECT = "malformed snapshot: an entry's project must be an object with string id, name, root_path, created_at"


def snapshot_entries(raw: object) -> tuple[Mapping[str, object], ...]:
    """The project entries of the snapshot `raw`, in file order, as they are. `raw` is unwrapped once first: an object
    whose `data` is an object stands for that `data`. An object with `brd_export` the integer 2 is format 2, its
    `projects`; the integer 1 is format 1, one entry with no `project` holding those of the six body keys the object
    has; any other `brd_export` is `SnapshotMalformed`. Otherwise the value's `data`, when it is an object with that key,
    else the value itself, is a tree: one entry whose `cards` are that list, `SnapshotMalformed` when it is no list. A
    format 2 snapshot is `SnapshotMalformed` when `projects` is no list, when an entry, in order, is no object holding
    the seven keys or its `project` no object of four string fields, when there is no entry, and when there are two or
    more."""
    value = raw["data"] if isinstance(raw, dict) and isinstance(raw.get("data"), dict) else raw
    if isinstance(value, dict) and "brd_export" in value:
        version = value["brd_export"]
        if type(version) is int and version == 2:
            return _projects(value)
        if type(version) is int and version == 1:
            return ({key: value[key] for key in _BODY_KEYS if key in value},)
        raise SnapshotMalformed(f"unsupported brd_export version {version!r}")
    cards = value["data"] if isinstance(value, dict) and "data" in value else value
    if not isinstance(cards, list):
        raise SnapshotMalformed(_UNKNOWN)
    return ({"cards": cards},)


def _projects(value: Mapping[str, object]) -> tuple[Mapping[str, object], ...]:
    projects = value.get("projects")
    if not isinstance(projects, list):
        raise SnapshotMalformed(f"malformed snapshot: `projects` must be a list, got {type(projects).__name__}")
    for item in projects:
        _check_entry(item)
    if not projects:
        raise SnapshotMalformed("snapshot has no project entries")
    if len(projects) > 1:
        raise SnapshotMalformed(f"snapshot has {len(projects)} project entries; only a one-project snapshot can be imported")
    return tuple(projects)


def _check_entry(item: object) -> None:
    if not isinstance(item, dict) or any(key not in item for key in _ENTRY_KEYS):
        raise SnapshotMalformed(_ENTRY)
    project = item["project"]
    if not isinstance(project, dict) or any(not isinstance(project.get(key), str) for key in _PROJECT_KEYS):
        raise SnapshotMalformed(_PROJECT)
```

In `unlit/modules/board/application/logic/incoming_entry.py`, replace `incoming_entry` (lines 12-27) with:

```python
def incoming_entry(entry: Mapping[str, object]) -> IncomingEntry:
    """The records of the snapshot entry `entry`, whose `project`, when it has one, is already checked, read in file
    order: the project as recorded, `None` when there is no `project` key (format 1, a tree); the cards depth first,
    then the issues, documents, comments, tags and references, a list the entry lacks read as empty, each record's keys
    in a fixed order, unknown keys ignored. A card nests in its parent and a `blocked` one reads `todo`; a document's
    stem is its path's and its hash that of its content, or the recorded one without content; a reference whose origin
    is neither absent nor `explicit` is skipped unread. The first list, record, key or value of the wrong JSON type, or
    key missing, is `SnapshotMalformed` with `brd`'s `KeyError` or `TypeError` text."""
    project = entry.get("project")
    record = None if project is None else ProjectRecord(id=project["id"], name=project["name"], root_path=project["root_path"],
                                                        created_at=project["created_at"])
    cards = tuple(_cards(_listed(entry.get("cards", []), "cards"), None))
    issues = tuple(_issue(_object(item, "issue")) for item in _listed(entry.get("issues", []), "issues"))
    documents = tuple(_document(_object(item, "document")) for item in _listed(entry.get("documents", []), "documents"))
    comments = tuple(_comment(_object(item, "comment")) for item in _listed(entry.get("comments", []), "comments"))
    tags = tuple(_tag(_object(item, "tag")) for item in _listed(entry.get("tags", []), "tags"))
    refs = tuple(ref for ref in (_ref(_object(item, "ref")) for item in _listed(entry.get("refs", []), "refs")) if ref is not None)
    return IncomingEntry(project=record, cards=cards, issues=issues, documents=documents, comments=comments, tags=tags, refs=refs)
```

Replace the whole of `unlit/modules/board/application/logic/import_target.py` with:

```python
from collections.abc import Sequence
from pathlib import PurePath

from unlit.modules.board.domain.incoming import IncomingEntry, PlacedEntry
from unlit.modules.board.domain.published import Owner, ProjectRecord


def import_target(owner: Owner | None, registered: Sequence[ProjectRecord], entry: IncomingEntry, cwd: PurePath, fresh: str,
                  now: str | None) -> PlacedEntry:
    """Where `entry`, the one entry of a snapshot, lands, and whether the import registers it: the `registered` record
    of `owner`, the project of the working directory `cwd`, when there is one. Otherwise a new project at `cwd`: with a
    recorded project, its name and `created_at`, and its id unless a registered project has it, then `fresh`; with none,
    `fresh`, the last part of `cwd`, and `now`, given only then."""
    if owner is not None:
        return PlacedEntry(next(record for record in registered if record.id == owner.id), False, entry)
    recorded = entry.project
    if recorded is None:
        return PlacedEntry(ProjectRecord(id=fresh, name=cwd.name, root_path=str(cwd), created_at=now), True, entry)
    taken = any(record.id == recorded.id for record in registered)
    target = ProjectRecord(id=fresh if taken else recorded.id, name=recorded.name, root_path=str(cwd), created_at=recorded.created_at)
    return PlacedEntry(target, True, entry)
```

- [ ] **Step 12: Run the rule tests to see them pass**

Run: `uv run pytest tests/modules/board/application/logic/ tests/modules/board/domain/ -q`
Expected: PASS.

- [ ] **Step 13: Write the failing use-case tests**

In `tests/modules/board/application/test_import_board.py`, add `NOW` to the `tests.modules.board.builders` import list and
`Owner` to the `unlit.modules.board.contract` import list, then append:

```python
@pytest.mark.parametrize("snapshot", [
    pytest.param({"brd_export": 1, "cards": [_node(C1_ID)]}, id="format 1 (brd test_snapshot.py:538)"),
    pytest.param([_node(C1_ID)], id="a bare tree list (brd test_snapshot.py:125)"),
    pytest.param({"ok": True, "data": [_node(C1_ID)]}, id="a tree envelope (brd test_cli.py:685)"),
])
def test_a_snapshot_recording_no_project_registers_the_working_directory_under_its_name(snapshot):
    board = wired(files={FILE: snapshot}, current=None)
    result = board.board.load(ImportBoard(FRESH, FILE))
    record = ProjectRecord(str(AN_ID), "fresh", "/r/fresh", NOW.isoformat())
    assert (result, board.current.registered(), board.cards.owner(C1_ID)) == (
        Imported(_report(record, True, 1)), (HOME_RECORD, AWAY_RECORD, record), Owner(str(AN_ID), "fresh"))


def test_a_snapshot_recording_no_project_lands_in_the_current_project():
    board = wired(files={FILE: {"brd_export": 1, "cards": [_node(C1_ID)]}})
    assert (board.board.load(ImportBoard(ROOT, FILE)), board.cards.owner(C1_ID), board.current.registered()) == (
        Imported(_report(HOME_RECORD, False, 1)), HOME, (HOME_RECORD, AWAY_RECORD))


def test_an_envelope_around_format_2_is_unwrapped():
    board = wired(files={FILE: {"ok": True, "data": _v2(_entry(cards=[_node(C1_ID)]))}})
    assert board.board.load(ImportBoard(ROOT, FILE)) == Imported(_report(HOME_RECORD, False, 1))
```

- [ ] **Step 14: Run them to see them fail**

Run: `uv run pytest tests/modules/board/application/test_import_board.py -q`
Expected: FAIL — `ImportError` in `import_service.py` (`snapshot_entry` no longer exists).

- [ ] **Step 15: Wire the service to the new rules and the clock**

In `unlit/modules/board/application/services/import_service.py`:

1. Replace the import `from unlit.modules.board.application.logic.snapshot_entry import snapshot_entry` with
   `from unlit.modules.board.application.logic.snapshot_entries import snapshot_entries`, and add
   `from unlit.kernel.time import Clock` after the `IdSource` import.
2. Replace `__init__` and the first lines of `load` (lines 25-41) with:

```python
    def __init__(self, files: SnapshotFile, current: CurrentProject, cards: CardRepo, issues: IssueRepo, documents: DocumentRepo,
                 comments: CommentRepo, backups: DocumentBackups, loader: BoardLoader, ids: IdSource, clock: Clock,
                 links: LinkService) -> None:
        self._files = files
        self._current = current
        self._cards = cards
        self._issues = issues
        self._documents = documents
        self._comments = comments
        self._backups = backups
        self._loader = loader
        self._ids = ids
        self._clock = clock
        self._links = links

    def load(self, cwd: Path, file: Path) -> ImportReport:
        entry = incoming_entry(snapshot_entries(self._files.read(file))[0])
        now = None if entry.project is not None else self._clock.now().isoformat()
        placed = import_target(self._current.at(cwd), self._current.registered(), entry, cwd, str(self._ids.new()), now)
        target, registered = placed.target, placed.registered
        require_distinct_ids(entry)
```

The rest of `load` (from `self._require_unowned(entry, target)` on) stays as it is.

In `tests/modules/board/application/helpers.py`, line 87, pass the clock:

```python
    imports = ImportService(FakeSnapshotFile(files), project, repo, filed, papers, notes, kept, loader, source, clock, linker)
```

In `unlit/bootstrap/app.py`, lines 83-84:

```python
    imports = ImportService(LocalSnapshotFile(files), current, cards, filed, papers, comments, kept, DbBoardLoader(store), RandomIds(),
                            SystemClock(), links)
```

- [ ] **Step 16: Run the use-case tests to see them pass**

Run: `uv run pytest tests/modules/board/application/test_import_board.py -q`
Expected: PASS.

- [ ] **Step 17: Write the failing rendering and acceptance tests**

In `tests/cli/commands/test_snapshot.py`, in `test_import_help_explains_the_command_and_its_argument`, replace
`"Path to a `brd export` file."` with `"Path to a `brd export` file (or an older `brd tree` snapshot)."`.

In `tests/acceptance/test_import.py`:

1. Add `from datetime import datetime` to the imports.
2. In `test_a_snapshot_that_cannot_be_imported_is_refused_and_writes_nothing`, delete the three rows whose ids are
   `"format 1, refused in this slice"`, `"a tree list, refused in this slice"` and `"a full envelope, refused in this slice"`
   (the two-entry row stays until Task 4).
3. Add these rows to `test_a_malformed_snapshot_is_a_format_error_saying_so`:

```python
    pytest.param({"brd_export": 1, "cards": 5}, id="format 1 cards that is no list (brd test_snapshot.py:230)"),
    pytest.param({"brd_export": 1, "cards": [{"id": C1}]}, id="a format 1 card without title (brd test_snapshot.py:230)"),
```

4. Append:

```python
def test_the_whole_envelope_export_prints_is_imported(client, tmp_path: Path, monkeypatch, board):
    snapshot = _write(tmp_path / "s.json", client(["export"]).stdout)
    other = _store(tmp_path, "other-data")
    _project(other, tmp_path / "fresh", monkeypatch)
    assert _data(other(["import", str(snapshot)]))["cards"] == 2


def test_trees_envelope_with_a_blocker_imports_into_a_fresh_store(client, tmp_path: Path, monkeypatch, home):
    blocker = _card(client, "Blocker")
    _card(client, "Blocked", "--blocked-by", blocker)
    snapshot = _write(tmp_path / "tree.json", client(["tree"]).stdout)
    other = _store(tmp_path, "other-data")
    _project(other, tmp_path / "fresh", monkeypatch)
    report = _data(other(["import", str(snapshot)]))
    assert (report["imported"], report["cards"], report["not_found_edges"]) == (2, 2, 0)


@pytest.mark.parametrize("snapshot", [
    pytest.param({"brd_export": 1, "cards": [_node(C1)]}, id="format 1 (brd test_snapshot.py:538)"),
    pytest.param([_node(C1)], id="a bare tree list (brd test_snapshot.py:125)"),
])
def test_a_snapshot_recording_no_project_registers_the_folder_under_its_own_name(client, outside: Path, snapshot):
    _save(outside / "s.json", snapshot)
    line = _data(client(["import", "s.json"]))["projects"][0]
    project = line["project"]
    assert (project["name"], project["root_path"], bool(UUID.fullmatch(project["id"])),
            datetime.fromisoformat(project["created_at"]).isoformat() == project["created_at"], line["registered"],
            _data(client(["projects"])), [card["id"] for card in _data(client(["list"]))]) == (
        "fresh", str(outside.resolve()), True, True, True, [project], [C1])


def test_a_tree_id_another_project_owns_is_refused_naming_its_owner(client, tmp_path: Path, monkeypatch, home):
    card = _card(client, "A")
    snapshot = _write(tmp_path / "tree.json", client(["tree"]).stdout)
    _project(client, tmp_path / "second", monkeypatch)
    assert (_error(client(["import", str(snapshot)])), _data(client(["list"]))) == (
        {"type": "EntityAlreadyExistsError", "message": f"entity {card} already exists in project {home['name']} ({home['id']})"}, [])


@pytest.mark.parametrize("snapshot, counted", [
    pytest.param({"brd_export": 1, "cards": [_node(C1, blocked_by=[GHOST])],
                  "refs": [{"src_id": C1, "dst_id": GHOST2, "origin": "explicit"}]}, 2, id="format 1 (brd test_snapshot.py:573)"),
    pytest.param([_node(C1, blocked_by=[GHOST])], 1, id="a tree list (brd test_snapshot.py:573)"),
])
def test_unknown_targets_of_a_snapshot_recording_no_project_are_kept_and_counted(client, outside: Path, snapshot, counted):
    _save(outside / "s.json", snapshot)
    report = _data(client(["import", "s.json"]))
    shown = _data(client(["show", C1]))
    assert (report["not_found_edges"], shown["status"], [(blocker["id"], blocker["status"]) for blocker in shown["blockers"]]) == (
        counted, "blocked", [(GHOST, "not-found")])


def test_a_tree_blocker_already_on_the_board_is_found(client, tmp_path: Path, monkeypatch, home):
    issue = _data(client(["issue", "open", "--title", "Bug"]))["id"]
    folder = tmp_path / "fresh"
    folder.mkdir()
    monkeypatch.chdir(folder)
    _save(folder / "s.json", [_node(C1, blocked_by=[issue])])
    assert _data(client(["import", "s.json"]))["not_found_edges"] == 0


def test_format_1_document_paths_are_unique_per_project_only(client, settings, tmp_path: Path, monkeypatch, root: Path, home):
    _write(root / "docs" / "notes.md", "# Notes\n")
    _data(client(["doc", "add", "docs/notes.md"]))
    _project(client, tmp_path / "third", monkeypatch)
    _save(tmp_path / "third" / "twice.json", {"brd_export": 1, "documents": [_document(D1), _document(D2)]})
    _save(tmp_path / "third" / "once.json", {"brd_export": 1, "documents": [_document(D2)]})
    refused = _error(client(["import", "twice.json"]))
    _data(client(["import", "once.json"]))
    assert (refused["message"], _sql(settings, "SELECT id FROM documents WHERE id = ?", D2)) == (
        "snapshot has two documents with path docs/notes.md", [(D2,)])
```

(the last test is `brd:test_project_scope.py:742`: the third project's document repeats the home project's path and
stem, which is allowed, uniqueness being per project.)

- [ ] **Step 18: Run them to see which fail**

Run: `uv run pytest tests/cli/commands/test_snapshot.py tests/acceptance/test_import.py -q`
Expected: FAIL — `test_import_help_explains_the_command_and_its_argument` (the old `FILE` help). The new acceptance
tests already pass: the application work of Steps 11-15 serves them, and they pin it end to end through the real wiring.

- [ ] **Step 19: Change the `FILE` help**

In `unlit/cli/commands/snapshot.py`, line 31:

```python
_File = typer.Argument(..., help="Path to a `brd export` file (or an older `brd tree` snapshot).")
```

- [ ] **Step 20: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `OK: no violations`.

- [ ] **Step 21: Commit**

```bash
git add unlit/modules/board/domain/incoming.py unlit/modules/board/application/logic/snapshot_entries.py \
  unlit/modules/board/application/logic/incoming_entry.py unlit/modules/board/application/logic/import_target.py \
  unlit/modules/board/application/services/import_service.py unlit/bootstrap/app.py unlit/cli/commands/snapshot.py \
  tests/modules/board/domain/test_incoming.py tests/modules/board/application/logic/test_snapshot_entries.py \
  tests/modules/board/application/logic/test_incoming_entry.py tests/modules/board/application/logic/test_import_target.py \
  tests/modules/board/application/helpers.py tests/modules/board/application/test_import_board.py \
  tests/cli/commands/test_snapshot.py tests/acceptance/test_import.py
git commit -m "feat: import accepts format 1, a bare tree list and a full envelope; a snapshot recording no project registers the folder"
```

---

### Task 2: Replacement in the application — `Replacement`, the agreed ids, the wipe, the old backups

**Files:**
- Modify: `unlit/modules/board/domain/published.py:229-238` (`Removed`; `Replacement` after it)
- Modify: `unlit/modules/board/domain/errors.py:1,244-250`
- Create: `unlit/modules/board/application/logic/replacements.py`
- Modify: `unlit/modules/board/application/logic/distinct_ids.py`, `unlit/modules/board/application/logic/import_report.py` (whole files)
- Modify: `unlit/modules/board/application/ports/board_loader.py`, `unlit/modules/board/adapters/db_board_loader.py` (whole files)
- Modify: `tests/fakes/fake_board_loader.py` (whole file), `tests/fakes/fake_card_repo.py`, `tests/fakes/fake_issue_repo.py`, `tests/fakes/fake_document_repo.py`
- Modify: `unlit/modules/board/application/services/import_service.py` (whole file)
- Modify: `unlit/modules/board/contract/commands.py:199-202`, `unlit/modules/board/contract/results.py:1-15,379-384`, `unlit/modules/board/contract/__init__.py`
- Modify: `unlit/modules/board/application/controller.py:552-567`
- Modify: `unlit/cli/commands/snapshot.py:1-27,97-99`
- Test: `tests/modules/board/domain/test_published.py`, `tests/modules/board/domain/test_errors.py`
- Create: `tests/modules/board/application/logic/test_replacements.py`
- Test: `tests/modules/board/application/logic/test_distinct_ids.py`, `test_import_report.py` (whole files)
- Test: `tests/modules/board/adapters/test_db_board_loader.py`, `tests/modules/board/application/test_import_board.py`, `tests/cli/commands/test_snapshot.py`

**Interfaces:**
- Consumes (Task 1): `PlacedEntry(target, registered, entry)`, `import_target(owner, registered, entry, cwd, fresh, now) -> PlacedEntry`,
  `snapshot_entries(raw) -> tuple[Mapping[str, object], ...]`, `ImportService(..., ids, clock, links)`.
- Produces:
  - `Replacement(project: ProjectRecord, removed: Removed, added: Removed)` in `domain/published.py`, exported by `contract`.
  - `ProjectNotEmpty(replacements: tuple[Replacement, ...])`.
  - `replacements(placed: Sequence[PlacedEntry], held: Mapping[str, Removed]) -> tuple[Replacement, ...]`.
  - `require_distinct_ids(entries: Sequence[IncomingEntry]) -> None`.
  - `import_report(placed: Sequence[PlacedEntry], replacements: Sequence[Replacement], stored: Sequence[ProjectRecord], known: Collection[str]) -> ImportReport`.
  - `BoardLoader.load(placed: Sequence[PlacedEntry], replaced: Collection[str]) -> None`.
  - `FakeCardRepo.wipe(entity_ids: Collection[str])`, `FakeIssueRepo.wipe(project_id: str)`, `FakeDocumentRepo.wipe(project_id: str)`.
  - `ImportService.load(cwd: Path, file: Path, replace: Collection[str]) -> ImportReport`; `ImportService._placed(cwd, entries) -> tuple[PlacedEntry, ...]` (one entry only until Task 4).
  - `ImportBoard(cwd: Path, file: Path, replace: tuple[str, ...] = ())`; `Occupied(replacements: tuple[Replacement, ...])`.

- [ ] **Step 1: Write the failing domain tests**

In `tests/modules/board/domain/test_published.py`, add `Replacement` to the `unlit.modules.board.domain.published` import
list and append:

```python
def test_a_replacement_names_its_project_what_it_removes_and_what_it_adds_and_is_frozen():
    replacement = Replacement(ProjectRecord("p", "n", "/r", "s"), Removed(1, 0, 0, 2), Removed(0, 1, 0, 0))
    with pytest.raises(FrozenInstanceError):
        replacement.added = Removed(0, 0, 0, 0)
    assert ([field.name for field in fields(Replacement)], replacement) == (
        ["project", "removed", "added"], Replacement(ProjectRecord("p", "n", "/r", "s"), Removed(1, 0, 0, 2), Removed(0, 1, 0, 0)))
```

In `tests/modules/board/domain/test_errors.py`, change the published import to
`from unlit.modules.board.domain.published import Owner, ProjectRecord, Removed, Replacement`, add after `M1`:

```python
REPLACEMENT = Replacement(RECORD, Removed(2, 1, 0, 0), Removed(1, 0, 0, 0))
```

and replace the `ProjectNotEmpty` row with:

```python
    pytest.param(ProjectNotEmpty((REPLACEMENT,)), {"replacements": (REPLACEMENT,)},
                 id="projects that are not empty keep every replacement"),
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/modules/board/domain -q`
Expected: FAIL — `ImportError: cannot import name 'Replacement'`.

- [ ] **Step 3: Implement the domain change**

In `unlit/modules/board/domain/published.py`, replace the `Removed` class and add `Replacement` right after it:

```python
@dataclass(frozen=True)
class Removed:
    """Four counts of a project's contents: its cards (nested ones included), issues, documents and comments on them. In
    an import's report line, what the import removed from a project whose contents it replaced, all zero when it
    replaced nothing; in a `Replacement`, what the project holds before the import and what its entry brings."""

    cards: int
    issues: int
    documents: int
    comments: int


@dataclass(frozen=True)
class Replacement:
    """A registered project an import would replace because it is not empty: its registry record, what it holds now
    (`removed`) and what the snapshot's entry brings in its place (`added`)."""

    project: ProjectRecord
    removed: Removed
    added: Removed
```

In `unlit/modules/board/domain/errors.py`, change line 1 to
`from unlit.modules.board.domain.published import Owner, Replacement` (`ProjectNotEmpty` was the only user of
`ProjectRecord`; Task 4 imports it again for `RootHeld`) and replace `ProjectNotEmpty` with:

```python
class ProjectNotEmpty(Exception):
    def __init__(self, replacements: tuple[Replacement, ...]) -> None:
        super().__init__(replacements)
        self.replacements = replacements
```

- [ ] **Step 4: Run them to see them pass**

Run: `uv run pytest tests/modules/board/domain -q`
Expected: PASS.

- [ ] **Step 5: Write the failing rule tests**

Run `uv run xarch where unlit/modules/board/application/logic/replacements.py` (expected: logic part, unit tier,
`tests/modules/board/application/logic/test_replacements.py`). Create that test:

```python
import pytest

from unlit.modules.board.application.logic.replacements import replacements
from unlit.modules.board.domain.incoming import IncomingCard, IncomingDocument, IncomingEntry, PlacedEntry
from unlit.modules.board.domain.published import Card, Comment, Document, Issue, ProjectRecord, Removed, Replacement

OLD = "2026-01-02T03:04:05.000006+00:00"
HOME = ProjectRecord(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", name="home", root_path="/r/home", created_at=OLD)
AWAY = ProjectRecord(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away", root_path="/r/away", created_at=OLD)
NEW = ProjectRecord(id="5e5e5e5e-5e5e-45e5-85e5-5e5e5e5e5e5e", name="source", root_path="/r/source", created_at=OLD)
C1 = "c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1"
C2 = "c2c2c2c2-c2c2-4c2c-8c2c-c2c2c2c2c2c2"
I1 = "91919191-9191-4919-8919-919191919191"
D1 = "d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0"
M1 = "e7e7e7e7-e7e7-4e7e-8e7e-e7e7e7e7e7e7"
ZERO = Removed(0, 0, 0, 0)
ENTRY = IncomingEntry(None, (IncomingCard(Card(C1, "t", None, "todo", None, OLD, OLD), ()),
                             IncomingCard(Card(C2, "t", None, "todo", C1, OLD, OLD), ())),
                      (Issue(I1, "t", None, "open", None, OLD, OLD),),
                      (IncomingDocument(Document(D1, "n", "docs/n.md", "n", "h", OLD, OLD), None),),
                      (Comment(M1, C1, "a", "b", OLD),), (), ())
EMPTY = IncomingEntry(None, (), (), (), (), (), ())
ADDED = Removed(2, 1, 1, 1)


@pytest.mark.parametrize("placed, held, expected", [
    pytest.param((PlacedEntry(HOME, False, ENTRY),), {HOME.id: Removed(1, 0, 0, 0)}, (Replacement(HOME, Removed(1, 0, 0, 0), ADDED),),
                 id="a target holding only a card without comments (brd test_snapshot.py:923)"),
    pytest.param((PlacedEntry(HOME, False, ENTRY),), {HOME.id: Removed(0, 1, 0, 0)}, (Replacement(HOME, Removed(0, 1, 0, 0), ADDED),),
                 id="a target holding only an issue"),
    pytest.param((PlacedEntry(HOME, False, ENTRY),), {HOME.id: Removed(0, 0, 1, 0)}, (Replacement(HOME, Removed(0, 0, 1, 0), ADDED),),
                 id="a target holding only a document"),
    pytest.param((PlacedEntry(HOME, False, ENTRY),), {HOME.id: Removed(1, 0, 0, 1)}, (Replacement(HOME, Removed(1, 0, 0, 1), ADDED),),
                 id="a target holding a card with a comment"),
    pytest.param((PlacedEntry(HOME, False, ENTRY),), {HOME.id: ZERO}, (), id="an empty target the import does not register is none"),
    pytest.param((PlacedEntry(NEW, True, ENTRY),), {}, (), id="a project the import registers is never one"),
    pytest.param((PlacedEntry(AWAY, False, EMPTY), PlacedEntry(NEW, True, ENTRY), PlacedEntry(HOME, False, ENTRY)),
                 {AWAY.id: Removed(0, 0, 0, 2), HOME.id: Removed(3, 0, 0, 0)},
                 (Replacement(AWAY, Removed(0, 0, 0, 2), ZERO), Replacement(HOME, Removed(3, 0, 0, 0), ADDED)),
                 id="in file order, each with its own entry's counts"),
])
def test_replacements(placed, held, expected):
    assert replacements(placed, held) == expected
```

Replace the whole of `tests/modules/board/application/logic/test_distinct_ids.py` with:

```python
import pytest

from unlit.modules.board.application.logic.distinct_ids import require_distinct_ids
from unlit.modules.board.domain.errors import SnapshotMalformed
from unlit.modules.board.domain.incoming import IncomingCard, IncomingDocument, IncomingEntry
from unlit.modules.board.domain.published import Card, Document, Issue, ProjectRecord

OLD = "2026-01-02T03:04:05.000006+00:00"
RECORD = ProjectRecord(id="5e5e5e5e-5e5e-45e5-85e5-5e5e5e5e5e5e", name="source", root_path="/r/source", created_at=OLD)
C1 = "c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1"
C2 = "c2c2c2c2-c2c2-4c2c-8c2c-c2c2c2c2c2c2"
I1 = "91919191-9191-4919-8919-919191919191"
D1 = "d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0"


def _card(card_id: str, parent_id: str | None = None) -> IncomingCard:
    return IncomingCard(Card(card_id, "t", None, "todo", parent_id, OLD, OLD), ())


def _issue(issue_id: str) -> Issue:
    return Issue(issue_id, "t", None, "open", None, OLD, OLD)


def _document(document_id: str) -> IncomingDocument:
    return IncomingDocument(Document(document_id, "n", "docs/n.md", "n", "h", OLD, OLD), None)


def _entry(cards=(), issues=(), documents=()) -> IncomingEntry:
    return IncomingEntry(RECORD, tuple(cards), tuple(issues), tuple(documents), (), (), ())


@pytest.mark.parametrize("entries", [
    pytest.param((_entry([_card(C1)], [_issue(C1)]),), id="a card id equal to an issue id"),
    pytest.param((_entry([_card(C1), _card(C1, C1)]),), id="a child repeating its parent"),
    pytest.param((_entry([_card(C1)], [], [_document(C1)]),), id="a card id equal to a document id"),
    pytest.param((_entry([_card(C1)]), _entry([], [], [_document(C1)])), id="an id repeated across two entries (brd snapshot.py:397)"),
])
def test_repeated_entity_ids_are_refused(entries):
    with pytest.raises(SnapshotMalformed) as raised:
        require_distinct_ids(entries)
    assert raised.value.detail == "snapshot contains duplicate ids"


def test_distinct_entity_ids_pass_within_and_across_entries():
    assert require_distinct_ids((_entry([_card(C1), _card(C2, C1)], [_issue(I1)]), _entry([], [], [_document(D1)]))) is None
```

Replace the whole of `tests/modules/board/application/logic/test_import_report.py` with:

```python
import pytest

from unlit.modules.board.application.logic.import_report import import_report
from unlit.modules.board.domain.incoming import IncomingCard, IncomingDocument, IncomingEntry, PlacedEntry
from unlit.modules.board.domain.published import (
    Card,
    Comment,
    Document,
    ImportedProject,
    ImportReport,
    Issue,
    ProjectRecord,
    Removed,
    Replacement,
    StoredRef,
)

OLD = "2026-01-02T03:04:05.000006+00:00"
RECORD = ProjectRecord(id="5e5e5e5e-5e5e-45e5-85e5-5e5e5e5e5e5e", name="source", root_path="/r/source", created_at=OLD)
STORED = ProjectRecord(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", name="home", root_path="/r/home", created_at=OLD)
RECORDED_HOME = ProjectRecord(id=STORED.id, name="recorded", root_path="/r/elsewhere", created_at="2020-01-01T00:00:00+00:00")
C1 = "c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1"
C2 = "c2c2c2c2-c2c2-4c2c-8c2c-c2c2c2c2c2c2"
C3 = "c3c3c3c3-c3c3-4c3c-8c3c-c3c3c3c3c3c3"
I1 = "91919191-9191-4919-8919-919191919191"
D1 = "d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0"
M1 = "e7e7e7e7-e7e7-4e7e-8e7e-e7e7e7e7e7e7"
GHOST = "6a6a6a6a-6a6a-4a6a-8a6a-6a6a6a6a6a6a"
FAR = "bebebebe-bebe-4beb-8beb-bebebebebebe"
ZERO = Removed(0, 0, 0, 0)


def _card(card_id: str, parent_id: str | None = None, blocked_by: tuple[str, ...] = ()) -> IncomingCard:
    return IncomingCard(Card(card_id, "t", None, "todo", parent_id, OLD, OLD), blocked_by)


def _entry(cards=(), issues=(), documents=(), comments=(), refs=()) -> IncomingEntry:
    return IncomingEntry(RECORD, tuple(cards), tuple(issues), tuple(documents), tuple(comments), (), tuple(refs))


NESTED = _entry([_card(C1), _card(C2, C1), _card(C3, C2)], [Issue(I1, "t", None, "open", None, OLD, OLD)],
                [IncomingDocument(Document(D1, "n", "docs/n.md", "n", "h", OLD, OLD), None)], [Comment(M1, C1, "a", "b", OLD)])


def _report(imported: int, cards: int, issues: int, documents: int, comments: int, registered: bool, not_found: int) -> ImportReport:
    line = ImportedProject(STORED, registered, imported, cards, issues, documents, comments, ZERO)
    return ImportReport(imported, cards, issues, documents, comments, (line,), not_found)


@pytest.mark.parametrize("entry, registered, known, expected", [
    pytest.param(NESTED, False, {C1, C2, C3, I1, D1}, _report(5, 3, 1, 1, 1, False, 0),
                 id="cards counted over the nested tree, imported without comments, removed all zero (brd test_snapshot.py:634)"),
    pytest.param(_entry(), True, set(), _report(0, 0, 0, 0, 0, True, 0), id="an empty entry registered"),
    pytest.param(_entry([_card(C1, None, (GHOST,)), _card(C2, None, (GHOST, I1))], refs=[StoredRef(C1, GHOST, "explicit")]), False,
                 {C1, C2, I1}, _report(2, 2, 0, 0, 0, False, 3), id="a ghost target counted at each occurrence (brd test_snapshot.py:573)"),
    pytest.param(_entry([_card(C1, None, (FAR,))], refs=[StoredRef(C1, FAR, "explicit")]), False, {C1, FAR},
                 _report(1, 1, 0, 0, 0, False, 0), id="a target stored in another project is not counted (brd test_snapshot.py:279)"),
])
def test_import_report_of_one_entry(entry, registered, known, expected):
    assert import_report((PlacedEntry(STORED, registered, entry),), (), (STORED,), known) == expected


def test_two_entries_give_two_lines_in_order_their_sums_the_stored_records_and_every_ghost():
    first = _entry([_card(C1, None, (GHOST,))])
    second = _entry([_card(C2), _card(C3, C2)], comments=[Comment(M1, C2, "a", "b", OLD)], refs=[StoredRef(C2, GHOST, "explicit")])
    removed = Removed(4, 0, 0, 1)
    placed = (PlacedEntry(RECORD, True, first), PlacedEntry(RECORDED_HOME, False, second))
    report = import_report(placed, (Replacement(STORED, removed, Removed(2, 0, 0, 1)),), (STORED, RECORD), {C1, C2, C3})
    assert report == ImportReport(3, 3, 0, 0, 1, (ImportedProject(RECORD, True, 1, 1, 0, 0, 0, ZERO),
                                                  ImportedProject(STORED, False, 2, 2, 0, 0, 1, removed)), 2)
```

- [ ] **Step 6: Run them to see them fail**

Run: `uv run pytest tests/modules/board/application/logic/test_replacements.py tests/modules/board/application/logic/test_distinct_ids.py tests/modules/board/application/logic/test_import_report.py -q`
Expected: FAIL — `ModuleNotFoundError: ...replacements`; `AttributeError: 'tuple' object has no attribute 'entity_ids'`; `import_report` called with the wrong arguments.

- [ ] **Step 7: Implement the three rules**

Create `unlit/modules/board/application/logic/replacements.py`:

```python
from collections.abc import Mapping, Sequence

from unlit.modules.board.domain.incoming import IncomingEntry, PlacedEntry
from unlit.modules.board.domain.published import Removed, Replacement

_NOTHING = Removed(0, 0, 0, 0)


def replacements(placed: Sequence[PlacedEntry], held: Mapping[str, Removed]) -> tuple[Replacement, ...]:
    """The replacements an import makes, in the order of `placed`: each target the import does not register whose
    counts in `held`, by project id, are not all zero, with those counts as removed and its entry's cards, issues,
    documents and comments as added."""
    return tuple(Replacement(item.target, held[item.target.id], _added(item.entry)) for item in placed
                 if not item.registered and held[item.target.id] != _NOTHING)


def _added(entry: IncomingEntry) -> Removed:
    return Removed(len(entry.cards), len(entry.issues), len(entry.documents), len(entry.comments))
```

Replace the whole of `unlit/modules/board/application/logic/distinct_ids.py` with:

```python
from collections.abc import Sequence

from unlit.modules.board.domain.errors import SnapshotMalformed
from unlit.modules.board.domain.incoming import IncomingEntry


def require_distinct_ids(entries: Sequence[IncomingEntry]) -> None:
    """Nothing when the ids of the cards, issues and documents of all `entries` are all distinct; otherwise
    `SnapshotMalformed`."""
    ids = [entity_id for entry in entries for entity_id in entry.entity_ids()]
    if len(set(ids)) < len(ids):
        raise SnapshotMalformed("snapshot contains duplicate ids")
```

Replace the whole of `unlit/modules/board/application/logic/import_report.py` with:

```python
from collections.abc import Collection, Sequence

from unlit.modules.board.domain.incoming import IncomingEntry, PlacedEntry
from unlit.modules.board.domain.published import ImportedProject, ImportReport, ProjectRecord, Removed, Replacement

_NOTHING = Removed(0, 0, 0, 0)


def import_report(placed: Sequence[PlacedEntry], replacements: Sequence[Replacement], stored: Sequence[ProjectRecord],
                  known: Collection[str]) -> ImportReport:
    """The report of an import that wrote `placed`: one line per entry, in order, naming its target as `stored`, the
    registry's records after the import, has it, whether the import registered it, its counts (`imported` being cards,
    issues and documents) and what it removed, its replacement's `removed` among `replacements` or all zero; the sums of
    the lines; and how many blocker ids and reference targets of every entry, each occurrence once, are not among
    `known`, the ids of every entity after the import."""
    removed = {replacement.project.id: replacement.removed for replacement in replacements}
    records = {record.id: record for record in stored}
    lines = tuple(_line(records[item.target.id], item, removed.get(item.target.id, _NOTHING)) for item in placed)
    targets = [target for item in placed for target in _targets(item.entry)]
    return ImportReport(sum(line.imported for line in lines), sum(line.cards for line in lines), sum(line.issues for line in lines),
                        sum(line.documents for line in lines), sum(line.comments for line in lines), lines,
                        sum(1 for target in targets if target not in known))


def _line(record: ProjectRecord, item: PlacedEntry, removed: Removed) -> ImportedProject:
    entry = item.entry
    cards, issues, documents = len(entry.cards), len(entry.issues), len(entry.documents)
    return ImportedProject(record, item.registered, cards + issues + documents, cards, issues, documents, len(entry.comments), removed)


def _targets(entry: IncomingEntry) -> tuple[str, ...]:
    return (*(blocker_id for item in entry.cards for blocker_id in item.blocked_by), *(ref.dst_id for ref in entry.refs))
```

- [ ] **Step 8: Run the rule tests to see them pass**

Run: `uv run pytest tests/modules/board/application/logic -q`
Expected: PASS.

- [ ] **Step 9: Write the failing adapter tests**

In `tests/modules/board/adapters/test_db_board_loader.py`:

1. Change the incoming import to `from unlit.modules.board.domain.incoming import IncomingCard, IncomingDocument, IncomingEntry, PlacedEntry`.
2. Add after `HOME`:

```python
AWAY = ProjectRecord(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away", root_path="/r/away", created_at=OLD)
C3 = "c3c3c3c3-c3c3-4c3c-8c3c-c3c3c3c3c3c3"
C4 = "c4c4c4c4-c4c4-4c4c-8c4c-c4c4c4c4c4c4"
```

3. Add after `_counts`:

```python
def _load(client: SqliteClient, *placed: PlacedEntry, replaced: tuple[str, ...] = ()) -> None:
    DbBoardLoader(client).load(placed, replaced)


def _every_row(path: Path) -> list[list[tuple]]:
    return [_rows(path, f"SELECT * FROM {table} ORDER BY rowid") for table in TABLES]
```

4. Rewrite the four existing calls:
   - `DbBoardLoader(client).load(SOURCE, True, _entry())` → `_load(client, PlacedEntry(SOURCE, True, _entry()))`
   - `DbBoardLoader(client).load(home, False, _entry(project=SOURCE, cards=(IncomingCard(PARENT, ()),)))` → `_load(client, PlacedEntry(home, False, _entry(cards=(IncomingCard(PARENT, ()),))))`
   - `DbBoardLoader(client).load(SOURCE, True, FULL)` → `_load(client, PlacedEntry(SOURCE, True, FULL))`
   - `DbBoardLoader(client).load(SOURCE, True, entry)` → `_load(client, PlacedEntry(SOURCE, True, entry))`
5. Append:

```python
def test_two_entries_are_written_each_into_its_target_with_blockers_across_them(path: Path, client: SqliteClient, home):
    _load(client, PlacedEntry(SOURCE, True, _entry(cards=(IncomingCard(PARENT, (C3,)),))),
          PlacedEntry(home, False, _entry(cards=(IncomingCard(Card(C3, "t", None, "todo", None, OLD, OLD), (C1,)),))))
    assert (_rows(path, "SELECT id FROM projects ORDER BY rowid"), _rows(path, "SELECT id, kind, project_id FROM entities ORDER BY rowid"),
            _rows(path, "SELECT card_id, blocks_on_id FROM blocked_by ORDER BY rowid")) == (
        [(HOME.id,), (SOURCE.id,)], [(C1, "card", SOURCE.id), (C3, "card", HOME.id)], [(C1, C3), (C3, C1)])


def test_a_replaced_project_loses_all_it_held_keeps_its_row_and_other_projects_edges_into_it(path: Path, client: SqliteClient, home):
    outsider = IncomingCard(Card(C3, "t", None, "todo", None, OLD, OLD), (C1,))
    _load(client, PlacedEntry(home, False, FULL), PlacedEntry(AWAY, True, _entry(cards=(outsider,), refs=(StoredRef(C3, C1, "explicit"),))))
    _load(client, PlacedEntry(home, False, _entry(cards=(IncomingCard(Card(C4, "new", None, "todo", None, OLD, OLD), ()),))),
          replaced=(HOME.id,))
    assert (_rows(path, "SELECT id FROM projects ORDER BY rowid"), _rows(path, "SELECT id, kind, project_id FROM entities ORDER BY rowid"),
            _rows(path, "SELECT id FROM cards ORDER BY rowid"),
            [_rows(path, f"SELECT COUNT(*) FROM {table}")[0][0] for table in ("issues", "documents", "comments", "tags")],
            _rows(path, "SELECT card_id, blocks_on_id FROM blocked_by"), _rows(path, "SELECT src_id, dst_id, origin FROM refs")) == (
        [(HOME.id,), (AWAY.id,)], [(C3, "card", AWAY.id), (C4, "card", HOME.id)], [(C3,), (C4,)], [0, 0, 0, 0], [(C3, C1)],
        [(C3, C1, "explicit")])


def test_a_refusal_after_the_wipe_keeps_every_old_row_and_registers_nothing(path: Path, client: SqliteClient, home):
    _load(client, PlacedEntry(home, False, FULL))
    before = _every_row(path)
    with pytest.raises(SnapshotInconsistent) as raised:
        _load(client, PlacedEntry(SOURCE, True, _entry()),
              PlacedEntry(home, False, _entry(comments=(Comment(M1, "does-not-exist", "bob", "b", OLD),))), replaced=(HOME.id,))
    assert (raised.value.reason, _every_row(path)) == ("FOREIGN KEY constraint failed", before)
```

FULL holds a parent and its child (`PARENT`, `CHILD`), so the second test pins that the wipe is one statement: two
statements, child after parent or parent after child, would trip `cards.parent_id`'s foreign key on the parent's row.

- [ ] **Step 10: Run them to see them fail**

Run: `uv run pytest tests/modules/board/adapters/test_db_board_loader.py -q`
Expected: FAIL — `TypeError: DbBoardLoader.load() missing 1 required positional argument: 'entry'`.

- [ ] **Step 11: Implement the port and the adapter**

Replace the whole of `unlit/modules/board/application/ports/board_loader.py` with:

```python
from collections.abc import Collection, Sequence
from typing import Protocol

from unlit.modules.board.domain.incoming import PlacedEntry


class BoardLoader(Protocol):
    def load(self, placed: Sequence[PlacedEntry], replaced: Collection[str]) -> None:
        """Store each of `placed` as contents of its target, all in one atomic step: first each target the import
        registers, in order; then, for each project id of `replaced`, every entity of that project removed with all that
        hangs on it (its cards, issues and documents, their comments and tags, their own blocker edges and references),
        the project itself and other projects' edges into it kept; then each entry's cards (in order, parents first),
        issues and documents as entities of its target, entry after entry; then each entry's blocker edges, comments in
        order, tags and `explicit` references, entry after entry, every field as recorded. Or nothing: a row the store
        refuses (an unknown entity, a value out of range, a key given twice) raises `SnapshotInconsistent` with the
        store's reason."""
        ...
```

Replace the whole of `unlit/modules/board/adapters/db_board_loader.py` with:

```python
import sqlite3
from collections.abc import Collection, Sequence

from unlit.modules.board.domain.errors import SnapshotInconsistent
from unlit.modules.board.domain.incoming import IncomingEntry, PlacedEntry
from unlit.platform.sql.client import SqliteClient

_PROJECT = "INSERT INTO projects (id, name, root_path, created_at) VALUES (?, ?, ?, ?)"
_WIPE = "DELETE FROM entities WHERE project_id = ?"
_ENTITY = "INSERT INTO entities (id, kind, project_id) VALUES (?, ?, ?)"
_CARD = "INSERT INTO cards (id, title, description, status, parent_id, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)"
_ISSUE = "INSERT INTO issues (id, title, body, status, close_reason, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)"
_DOCUMENT = ("INSERT INTO documents (id, project_id, title, source_path, stem, content_hash, created_at, updated_at) "
             "VALUES (?, ?, ?, ?, ?, ?, ?, ?)")
_BLOCKED_BY = "INSERT INTO blocked_by (card_id, blocks_on_id) VALUES (?, ?)"
_COMMENT = "INSERT INTO comments (id, entity_id, author, body, created_at) VALUES (?, ?, ?, ?, ?)"
_TAG = "INSERT INTO tags (entity_id, tag) VALUES (?, ?)"
_REF = "INSERT INTO refs (src_id, dst_id, origin) VALUES (?, ?, 'explicit')"


class DbBoardLoader:
    def __init__(self, client: SqliteClient) -> None:
        self._client = client

    def load(self, placed: Sequence[PlacedEntry], replaced: Collection[str]) -> None:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                _write(connection, placed, replaced)
                connection.commit()
            except sqlite3.IntegrityError as error:
                connection.rollback()
                raise SnapshotInconsistent(str(error)) from error
            except BaseException:
                connection.rollback()
                raise


def _write(connection: sqlite3.Connection, placed: Sequence[PlacedEntry], replaced: Collection[str]) -> None:
    connection.executemany(_PROJECT, [(item.target.id, item.target.name, item.target.root_path, item.target.created_at)
                                      for item in placed if item.registered])
    for project_id in replaced:
        connection.execute(_WIPE, (project_id,))
    for item in placed:
        _entities(connection, item.target.id, item.entry)
    for item in placed:
        _links(connection, item.entry)


def _entities(connection: sqlite3.Connection, project_id: str, entry: IncomingEntry) -> None:
    for item in entry.cards:
        card = item.card
        connection.execute(_ENTITY, (card.id, "card", project_id))
        connection.execute(_CARD, (card.id, card.title, card.description, card.status, card.parent_id, card.created_at, card.updated_at))
    for issue in entry.issues:
        connection.execute(_ENTITY, (issue.id, "issue", project_id))
        connection.execute(_ISSUE, (issue.id, issue.title, issue.body, issue.status, issue.close_reason, issue.created_at,
                                    issue.updated_at))
    for item in entry.documents:
        document = item.document
        connection.execute(_ENTITY, (document.id, "document", project_id))
        connection.execute(_DOCUMENT, (document.id, project_id, document.title, document.source_path, document.stem,
                                       document.content_hash, document.created_at, document.updated_at))


def _links(connection: sqlite3.Connection, entry: IncomingEntry) -> None:
    connection.executemany(_BLOCKED_BY, [(item.card.id, blocker_id) for item in entry.cards for blocker_id in item.blocked_by])
    connection.executemany(_COMMENT, [(comment.id, comment.entity_id, comment.author, comment.body, comment.created_at)
                                      for comment in entry.comments])
    connection.executemany(_TAG, [(tag.entity_id, tag.tag) for tag in entry.tags])
    connection.executemany(_REF, [(ref.src_id, ref.dst_id) for ref in entry.refs])
```

- [ ] **Step 12: Run the adapter tests to see them pass**

Run: `uv run pytest tests/modules/board/adapters/test_db_board_loader.py -q`
Expected: PASS.

- [ ] **Step 13: Write the failing use-case tests**

In `tests/modules/board/application/test_import_board.py`:

1. Add to the builders import list: `D3_ID`, `K1_ID`, `I2_ID`, `a_doc`, `an_issue_value`; add `Replacement` to the contract import list.
2. Replace `_report` with:

```python
def _report(project: ProjectRecord, registered: bool, cards: int = 0, issues: int = 0, documents: int = 0, comments: int = 0,
            not_found: int = 0, removed: Removed = ZERO) -> ImportReport:
    imported = cards + issues + documents
    line = ImportedProject(project, registered, imported, cards, issues, documents, comments, removed)
    return ImportReport(imported, cards, issues, documents, comments, (line,), not_found)
```

3. Add after `HELD`:

```python
AGREED = ImportBoard(ROOT, FILE, (HOME.id,))
FULL_ADDED = Removed(2, 1, 1, 1)
```

4. In the `test_import_board` table, replace the two `Occupied(HOME_RECORD, 1, 0, 0)` rows with these, and add the rest:

```python
    pytest.param(_given(FULL, cards=HELD, comments=(a_comment(M2_ID, C3_ID),)), ImportBoard(ROOT, FILE),
                 Occupied((Replacement(HOME_RECORD, Removed(1, 0, 0, 1), FULL_ADDED),)),
                 id="a current project holding a card and a comment on it, not agreed (brd test_snapshot.py:923, brd test_cli.py:712)"),
    pytest.param(_given(_entry(cards=[_node(C1_ID)]), cards=((HOME.id, a_card(C1_ID)),)), ImportBoard(ROOT, FILE),
                 Occupied((Replacement(HOME_RECORD, Removed(1, 0, 0, 0), Removed(1, 0, 0, 0)),)),
                 id="an id the current project owns itself is no clash: the project is not empty"),
    pytest.param(_given(FULL, cards=HELD), ImportBoard(ROOT, FILE, (AWAY.id,)),
                 Occupied((Replacement(HOME_RECORD, Removed(1, 0, 0, 0), FULL_ADDED),)),
                 id="agreeing to another project only is no agreement"),
    pytest.param(_given(_entry(cards=[_node(C1_ID), _node(C1_ID)]), cards=HELD), ImportBoard(ROOT, FILE),
                 Corrupt("snapshot contains duplicate ids"),
                 id="repeated ids are answered before a non-empty target (brd test_snapshot.py:1007)"),
    pytest.param(_given(_entry(documents=[_document(), _document(D2_ID, "other/NOTES.md")]), cards=HELD), ImportBoard(ROOT, FILE),
                 Corrupt("snapshot has two documents with stem NOTES"),
                 id="a repeated document stem is answered before a non-empty target (brd test_snapshot.py:1089)"),
```

5. Append:

```python
def test_an_agreed_replacement_removes_the_old_contents_and_keeps_the_registry_record():
    entry = _entry(project={**SOURCE, "name": "renamed"}, cards=[_node(C1_ID)])
    board, result = _load(entry, AGREED, cards=HELD, issues=((HOME.id, an_issue_value(I2_ID)),), comments=(a_comment(M2_ID, C3_ID),))
    assert (result, board.cards.get(C3_ID), board.issues.get(I2_ID), I2_ID in board.cards.graph(), board.comments.stored,
            board.cards.owner(C1_ID), board.current.registered()) == (
        Imported(_report(HOME_RECORD, False, 1, removed=Removed(1, 1, 0, 1))), None, None, False, (), HOME, (HOME_RECORD, AWAY_RECORD))


@pytest.mark.parametrize("given, then", [
    pytest.param({"cards": (*HELD, (AWAY.id, a_card(C2_ID)))}, Owned(C2_ID, AWAY),
                 id="an entity of a project not replaced (brd test_snapshot.py:1052)"),
    pytest.param({"cards": (*HELD, (AWAY.id, a_card(K1_ID))), "comments": (a_comment(M1_ID, K1_ID),)}, Repeated(M1_ID, AWAY),
                 id="a comment of a project not replaced (brd test_snapshot.py:1052)"),
])
def test_with_the_target_agreed_what_another_project_owns_is_still_refused_and_nothing_is_written(given, then):
    board, result = _load(FULL, AGREED, **given)
    assert (result, board.cards.get(C3_ID), board.cards.get(C1_ID), board.backups.stored) == (then, a_card(C3_ID), None, {})


def test_after_an_agreed_replacement_old_backups_go_new_content_stays_and_other_projects_keep_theirs():
    entry = _entry(documents=[_document(D2_ID, "docs/two.md", "# Two\n")])
    held = ((HOME.id, a_doc(D1_ID)), (HOME.id, a_doc(D2_ID, "docs/old-two.md")), (AWAY.id, a_doc(D3_ID, "docs/away.md")))
    board, _ = _load(entry, AGREED, documents=held, backups={D1_ID: b"one", D2_ID: b"old two", D3_ID: b"away"})
    assert (board.backups.stored, board.documents.get(D1_ID)) == ({D2_ID: b"# Two\n", D3_ID: b"away"}, None)


def test_a_replacement_bringing_a_document_back_without_content_discards_its_old_backup():
    board, _ = _load(_entry(documents=[_document(content=None, content_hash="abc")]), AGREED, documents=((HOME.id, a_doc(D1_ID)),),
                     backups={D1_ID: b"old"})
    assert (board.backups.stored, board.documents.get(D1_ID).content_hash) == ({}, "abc")


def test_a_refused_replacement_keeps_every_old_entity_and_puts_every_backup_back():
    entry = _entry(cards=[_node(C1_ID)], documents=[_document(), _document(D2_ID, "docs/other.md", "# Other\n")])
    board, result = _load(entry, AGREED, cards=HELD, documents=((HOME.id, a_doc(D1_ID)),), backups={D1_ID: b"old \xff"},
                          refusal="FOREIGN KEY constraint failed")
    assert (result, board.cards.get(C3_ID), board.documents.get(D1_ID), board.cards.get(C1_ID), board.backups.stored) == (
        Inconsistent("FOREIGN KEY constraint failed"), a_card(C3_ID), a_doc(D1_ID), None, {D1_ID: b"old \xff"})


def test_another_projects_blocker_and_reference_into_a_replaced_project_survive_it():
    board, result = _load(_entry(cards=[_node(C1_ID)]), AGREED, cards=(*HELD, (AWAY.id, a_card(C2_ID))), edges=((C2_ID, C3_ID),),
                          refs=((C2_ID, C3_ID, "explicit"),))
    assert (result.report.not_found_edges, board.cards.get(C3_ID), board.cards.graph()[C2_ID].blocked_by,
            (C2_ID, C3_ID, "explicit") in board.refs.stored) == (0, None, (C3_ID,), True)
```

The `_given(FULL, cards=HELD, comments=...)` row (the spec's "HOME holds one card and a comment on it") replaces the
old `Occupied(HOME_RECORD, 1, 0, 0)` "a current project holding a card" row; the stem row and the id row are the
spec's "order before the confirmation" tests, kept in the table since they answer `Corrupt`.

- [ ] **Step 14: Run them to see them fail**

Run: `uv run pytest tests/modules/board/application/test_import_board.py -q`
Expected: FAIL — `ImportError: cannot import name 'Replacement' from 'unlit.modules.board.contract'`.

- [ ] **Step 15: Implement the fakes, the service, the contract and the controller**

In `tests/fakes/fake_card_repo.py`, change the first import to `from collections.abc import Collection, Iterable, Mapping, Sequence`
and add after `drop`:

```python
    def wipe(self, entity_ids: Collection[str]) -> None:
        """Remove the cards and held entities of `entity_ids` with their own blocker edges and references, as the store's
        cascades do: edges and references of other entities that point at them stay."""
        self._cards = {card_id: held for card_id, held in self._cards.items() if card_id not in entity_ids}
        self._others = {entity_id: held for entity_id, held in self._others.items() if entity_id not in entity_ids}
        self._edges = [edge for edge in self._edges if edge[0] not in entity_ids]
        self.refs = {row for row in self.refs if row[0] not in entity_ids}
```

In `tests/fakes/fake_issue_repo.py`, add after `delete`:

```python
    def wipe(self, project_id: str) -> None:
        """Forget every issue of `project_id` here only; the card repo's view of them is the caller's to clear."""
        self._issues = {issue_id: held for issue_id, held in self._issues.items() if held[0] != project_id}
```

In `tests/fakes/fake_document_repo.py`, add after `delete`:

```python
    def wipe(self, project_id: str) -> None:
        """Forget every document of `project_id` here only; the card repo's view of them is the caller's to clear."""
        self._documents = {document_id: held for document_id, held in self._documents.items() if held[0] != project_id}
```

Replace the whole of `tests/fakes/fake_board_loader.py` with:

```python
from collections.abc import Collection, Sequence

from tests.fakes.fake_card_repo import FakeCardRepo
from tests.fakes.fake_comment_repo import FakeCommentRepo
from tests.fakes.fake_current_project import FakeCurrentProject
from tests.fakes.fake_document_repo import FakeDocumentRepo
from tests.fakes.fake_issue_repo import FakeIssueRepo
from tests.fakes.fake_ref_repo import FakeRefRepo
from tests.fakes.fake_tag_repo import FakeTagRepo
from unlit.modules.board.domain.errors import SnapshotInconsistent
from unlit.modules.board.domain.incoming import IncomingEntry, PlacedEntry
from unlit.modules.board.domain.published import Owner, ProjectRecord


class FakeBoardLoader:
    def __init__(self, cards: FakeCardRepo, issues: FakeIssueRepo, documents: FakeDocumentRepo, comments: FakeCommentRepo,
                 tags: FakeTagRepo, refs: FakeRefRepo, current: FakeCurrentProject, refusal: str | None = None) -> None:
        self._cards = cards
        self._issues = issues
        self._documents = documents
        self._comments = comments
        self._tags = tags
        self._refs = refs
        self._current = current
        self._refusal = refusal

    def load(self, placed: Sequence[PlacedEntry], replaced: Collection[str]) -> None:
        if self._refusal is not None:
            raise SnapshotInconsistent(self._refusal)
        for item in placed:
            if item.registered:
                self._current.register(item.target)
        for project_id in replaced:
            self._wipe(project_id)
        for item in placed:
            self._entities(item.target, item.entry)
        for item in placed:
            self._links(item.entry)

    def _wipe(self, project_id: str) -> None:
        held = {*(card.id for card in self._cards.in_project(project_id, None, None)),
                *(issue.id for issue in self._issues.in_project(project_id, None)),
                *(document.id for document in self._documents.in_project(project_id))}
        for comment in self._comments.in_project(project_id):
            self._comments.delete(comment.id)
        for tag in self._tags.in_project(project_id):
            self._tags.remove(tag.entity_id, (tag.tag,))
        self._issues.wipe(project_id)
        self._documents.wipe(project_id)
        self._cards.wipe(held)

    def _entities(self, project: ProjectRecord, entry: IncomingEntry) -> None:
        self._cards.own(Owner(id=project.id, name=project.name))
        for item in entry.cards:
            self._cards.add(project.id, item.card)
        for issue in entry.issues:
            self._issues.open(project.id, issue)
        for item in entry.documents:
            self._documents.add(project.id, item.document)

    def _links(self, entry: IncomingEntry) -> None:
        for item in entry.cards:
            for blocker_id in item.blocked_by:
                self._cards.block(item.card.id, blocker_id)
        for comment in entry.comments:
            self._comments.add(comment)
        for tag in entry.tags:
            self._tags.add(tag.entity_id, (tag.tag,))
        for ref in entry.refs:
            self._refs.add(ref.src_id, ref.dst_id)
```

Replace the whole of `unlit/modules/board/application/services/import_service.py` with:

```python
from collections.abc import Collection, Sequence
from pathlib import Path

from unlit.kernel.identifiers import IdSource
from unlit.kernel.time import Clock
from unlit.modules.board.application.logic.distinct_ids import require_distinct_ids
from unlit.modules.board.application.logic.import_report import import_report
from unlit.modules.board.application.logic.import_target import import_target
from unlit.modules.board.application.logic.incoming_entry import incoming_entry
from unlit.modules.board.application.logic.replacements import replacements
from unlit.modules.board.application.logic.safe_documents import require_safe_documents
from unlit.modules.board.application.logic.snapshot_entries import snapshot_entries
from unlit.modules.board.application.ports.board_loader import BoardLoader
from unlit.modules.board.application.ports.card_repo import CardRepo
from unlit.modules.board.application.ports.comment_repo import CommentRepo
from unlit.modules.board.application.ports.current_project import CurrentProject
from unlit.modules.board.application.ports.document_backups import DocumentBackups
from unlit.modules.board.application.ports.document_repo import DocumentRepo
from unlit.modules.board.application.ports.issue_repo import IssueRepo
from unlit.modules.board.application.ports.snapshot_file import SnapshotFile
from unlit.modules.board.application.services.link_service import LinkService
from unlit.modules.board.domain.errors import CommentTaken, EntityTaken, ProjectNotEmpty
from unlit.modules.board.domain.incoming import IncomingEntry, PlacedEntry
from unlit.modules.board.domain.published import ImportReport, Removed


class ImportService:
    def __init__(self, files: SnapshotFile, current: CurrentProject, cards: CardRepo, issues: IssueRepo, documents: DocumentRepo,
                 comments: CommentRepo, backups: DocumentBackups, loader: BoardLoader, ids: IdSource, clock: Clock,
                 links: LinkService) -> None:
        self._files = files
        self._current = current
        self._cards = cards
        self._issues = issues
        self._documents = documents
        self._comments = comments
        self._backups = backups
        self._loader = loader
        self._ids = ids
        self._clock = clock
        self._links = links

    def load(self, cwd: Path, file: Path, replace: Collection[str]) -> ImportReport:
        entries = tuple(incoming_entry(raw) for raw in snapshot_entries(self._files.read(file)))
        placed = self._placed(cwd, entries)
        found = replacements(placed, {item.target.id: self._held(item.target.id) for item in placed if not item.registered})
        replaced = tuple(replacement.project.id for replacement in found)
        require_distinct_ids(entries)
        self._require_unowned(entries, replaced)
        for entry in entries:
            require_safe_documents(entry.documents)
        if any(project_id not in replace for project_id in replaced):
            raise ProjectNotEmpty(found)
        old = [document.id for project_id in replaced for document in self._documents.in_project(project_id)]
        written = self._write(placed, replaced)
        for document_id in old:
            if document_id not in written:
                self._backups.discard(document_id)
        for entry in entries:
            for entity_id in entry.entity_ids():
                self._links.reindex(entity_id)
        return import_report(placed, found, self._current.registered(), self._cards.graph().keys())

    def _placed(self, cwd: Path, entries: Sequence[IncomingEntry]) -> tuple[PlacedEntry, ...]:
        entry = entries[0]
        now = None if entry.project is not None else self._clock.now().isoformat()
        return (import_target(self._current.at(cwd), self._current.registered(), entry, cwd, str(self._ids.new()), now),)

    def _held(self, project_id: str) -> Removed:
        return Removed(len(self._cards.in_project(project_id, None, None)), len(self._issues.in_project(project_id, None)),
                       len(self._documents.in_project(project_id)), len(self._comments.in_project(project_id)))

    def _require_unowned(self, entries: Sequence[IncomingEntry], replaced: Collection[str]) -> None:
        for entity_id in (entity_id for entry in entries for entity_id in entry.entity_ids()):
            owner = self._cards.owner(entity_id)
            if owner is not None and owner.id not in replaced:
                raise EntityTaken(entity_id, owner)
        for comment in (comment for entry in entries for comment in entry.comments):
            stored = self._comments.get(comment.id)
            owner = None if stored is None else self._cards.owner(stored.entity_id)
            if stored is not None and (owner is None or owner.id not in replaced):
                raise CommentTaken(comment.id, owner)

    def _write(self, placed: Sequence[PlacedEntry], replaced: Collection[str]) -> Collection[str]:
        contents = {item.document.id: item.content.encode("utf-8") for placement in placed for item in placement.entry.documents
                    if item.content is not None}
        kept = {document_id: self._backups.read(document_id) for document_id in contents}
        try:
            for document_id, data in contents.items():
                self._backups.write(document_id, data)
            self._loader.load(placed, replaced)
        except BaseException:
            for document_id, data in kept.items():
                self._put_back(document_id, data)
            raise
        return contents.keys()

    def _put_back(self, document_id: str, data: bytes | None) -> None:
        if data is None:
            self._backups.discard(document_id)
        else:
            self._backups.write(document_id, data)
```

`snapshot_entries` still refuses two or more entries (Task 4 lifts it), so `entries[0]` is the only entry.

In `unlit/modules/board/contract/commands.py`, replace `ImportBoard` with:

```python
@dataclass(frozen=True)
class ImportBoard:
    cwd: Path
    file: Path
    replace: tuple[str, ...] = ()
```

In `unlit/modules/board/contract/results.py`, add `Replacement,` to the `unlit.modules.board.domain.published` import
list (after `Reference,`), remove `ProjectRecord,` from that list (`Occupied` was its only user, and `ruff check` fails
on an unused import; Task 4 imports it again for `Held` and `Rootless`) and replace `Occupied` with:

```python
@dataclass(frozen=True)
class Occupied:
    replacements: tuple[Replacement, ...]
```

In `unlit/modules/board/contract/__init__.py`, add `Replacement,` to the `unlit.modules.board.domain.published` import
list (after `Rendered,`) and `"Replacement",` to `__all__` (after `"Removed",`).

In `unlit/modules/board/application/controller.py`, in `load`, change the call and the last mapping:

```python
            report = self._imports.load(cmd.cwd, cmd.file, cmd.replace)
```

```python
        except ProjectNotEmpty as error:
            return Occupied(error.replacements)
```

- [ ] **Step 16: Run the use-case tests to see them pass**

Run: `uv run pytest tests/modules/board/application -q`
Expected: PASS.

- [ ] **Step 17: Write the failing rendering rows**

In `tests/cli/commands/test_snapshot.py`, add `Replacement` to the contract import list; after `CAFE` add:

```python
AWAY_RECORD = ProjectRecord(id=AWAY.id, name="away", root_path="/r/away", created_at=STAMP)
ONE = Replacement(RECORD, Removed(2, 1, 0, 3), Removed(1, 0, 1, 0))
TWO = Replacement(AWAY_RECORD, Removed(0, 0, 1, 0), Removed(0, 2, 0, 0))
```

after `NOT_EMPTY` add:

```python
NOT_EMPTY_TWO = (f"target project already has entities: home ({HOME.id}) has 2 cards, 1 issues and 0 documents; away ({AWAY.id}) "
                 "has 0 cards, 0 issues and 1 documents; pass --yes to replace their contents")
```

and in `IMPORT_REFUSALS` replace the `Occupied(RECORD, 2, 1, 0)` row with:

```python
    pytest.param(Occupied((ONE,)), "ProjectNotEmptyError", NOT_EMPTY, id="a current project that is not empty (brd test_snapshot.py:116)"),
    pytest.param(Occupied((ONE, TWO)), "ProjectNotEmptyError", NOT_EMPTY_TWO, id="two projects that are not empty, joined in file order"),
```

- [ ] **Step 18: Run them to see them fail**

Run: `uv run pytest tests/cli/commands/test_snapshot.py -q`
Expected: FAIL — the `Occupied(project, cards, issues, documents)` arm no longer matches; nothing is printed.

- [ ] **Step 19: Render the replacements**

In `unlit/cli/commands/snapshot.py`:

1. Add `from collections.abc import Sequence` and `from typing import NoReturn` to the imports, and `Replacement,` to
   the contract import list (after `Repeated,`).
2. Replace the `Occupied` arm with:

```python
        case Occupied(replacements):
            _not_empty(replacements, pretty=pretty)
```

3. Add after `_import_text`:

```python
def _not_empty(replacements: Sequence[Replacement], *, pretty: bool) -> NoReturn:
    held = "; ".join(f"{item.project.name} ({item.project.id}) has {item.removed.cards} cards, {item.removed.issues} issues and "
                     f"{item.removed.documents} documents" for item in replacements)
    refuse("ProjectNotEmptyError", f"target project already has entities: {held}; pass --yes to replace their contents", pretty=pretty)
```

- [ ] **Step 20: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `OK: no violations`. The acceptance tests of `ProjectNotEmptyError` (one project) are unchanged and
still pass: the one-replacement text is the 02.6.2 text.

- [ ] **Step 21: Commit**

```bash
git add unlit/modules/board tests/fakes tests/modules/board unlit/cli/commands/snapshot.py tests/cli/commands/test_snapshot.py
git commit -m "feat: import replaces an agreed non-empty project in its one transaction, its old backups discarded after the commit"
```

---

### Task 3: Replacement on the command line — `--yes`, the terminal prompt, the stderr lines, `[replaced]`

**Files:**
- Modify: `unlit/cli/commands/snapshot.py` (`import_snapshot`, `_import_text`, new helpers)
- Test: `tests/cli/commands/test_snapshot.py`, `tests/acceptance/test_import.py`

**Interfaces:**
- Consumes (Task 2): `ImportBoard(cwd, file, replace: tuple[str, ...] = ())`, `Occupied(replacements)`,
  `Replacement(project, removed, added)`, `_not_empty(replacements, *, pretty) -> NoReturn`.
- Produces: `_stdin_is_tty() -> bool` (module-level in `unlit/cli/commands/snapshot.py`, replaced by
  `monkeypatch.setattr` in rendering tests); `--yes` on `unlit import`.

- [ ] **Step 1: Write the failing rendering tests**

In `tests/cli/commands/test_snapshot.py`:

1. Change `from unittest.mock import Mock` to `from unittest.mock import Mock, call`, add `from dataclasses import asdict`,
   and add `from unlit.cli.commands import snapshot as snapshot_commands` after the `pytest` import.
2. After `TWO` add:

```python
ONE_LINE = ("unlit: replacing home (/r/home): -2 cards, -1 issues, -0 documents, -3 comments / +1 cards, +0 issues, +1 documents, "
            "+0 comments")
TWO_LINE = ("unlit: replacing away (/r/away): -0 cards, -0 issues, -1 documents, -0 comments / +0 cards, +2 issues, +0 documents, "
            "+0 comments")
REPLACED = ImportReport(2, 1, 0, 1, 0, (ImportedProject(RECORD, False, 2, 1, 0, 1, 0, Removed(2, 1, 0, 3)),), 0)
REPLACED_TEXT = "home (/r/home): +1 cards, +0 issues, +1 documents, +0 comments [replaced]\nnot-found edge targets: 0\n"
REPLACED_ENVELOPE = json.loads(json.dumps({"ok": True, "data": asdict(REPLACED)}))
CANCELLED = _error("Aborted", "Import cancelled; nothing was written.")
```

   `_error` is defined above these lines (line 105), so this works.
3. Add these rows to `test_a_pretty_import_is_brds_two_lines`:

```python
    pytest.param(REPLACED, REPLACED_TEXT, id="a replaced project ends [replaced] (brd cli/snapshot.py:51)"),
    pytest.param(ImportReport(0, 0, 0, 0, 0, (ImportedProject(CAFE, True, 0, 0, 0, 0, 0, Removed(1, 0, 0, 0)),), 0),
                 "café (/r/café): +0 cards, +0 issues, +0 documents, +0 comments [registered]\nnot-found edge targets: 0\n",
                 id="[registered] wins over a non-zero removed (brd cli/snapshot.py:49)"),
    pytest.param(ImportReport(0, 0, 0, 0, 0, (ImportedProject(RECORD, False, 0, 0, 0, 0, 0, Removed(0, 0, 0, 1)),), 0),
                 "home (/r/home): +0 cards, +0 issues, +0 documents, +0 comments [replaced]\nnot-found edge targets: 0\n",
                 id="comments alone removed reads replaced"),
```

4. In `test_import_help_explains_the_command_and_its_argument`, add `"--yes"` and
   `"Replace target projects that already have entities without asking."` to `texts`.
5. Append:

```python
@pytest.fixture
def terminal(monkeypatch):
    monkeypatch.setattr(snapshot_commands, "_stdin_is_tty", lambda: True)


def _from_envelope(stdout: str) -> str:
    return stdout[stdout.index("{"):]


@pytest.mark.parametrize("replacements, message", [
    pytest.param((ONE,), NOT_EMPTY, id="one replacement (brd test_snapshot.py:923)"),
    pytest.param((ONE, TWO), NOT_EMPTY_TWO, id="two replacements, joined in file order"),
])
def test_without_a_terminal_or_yes_replacements_are_refused_and_nothing_is_asked_or_sent_again(client, replacements, message):
    board = _board(load=Mock(return_value=Occupied(replacements)))
    result = client(board=board)(["import", "s.json"])
    assert (result.stdout, result.stderr, board.load.call_count) == (_error("ProjectNotEmptyError", message), "", 1)


def test_with_yes_each_replacement_is_a_stderr_line_and_the_import_is_sent_again_agreeing(client, tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    board = _board(load=Mock(side_effect=[Occupied((ONE, TWO)), Imported(REPLACED)]))
    result = client(board=board)(["import", "s.json", "--yes"])
    cwd = tmp_path.resolve()
    assert (json.loads(result.stdout), result.stderr, board.load.call_args_list) == (
        REPLACED_ENVELOPE, f"{ONE_LINE}\n{TWO_LINE}\n",
        [call(ImportBoard(cwd, Path("s.json"))), call(ImportBoard(cwd, Path("s.json"), (HOME.id, AWAY.id)))])


@pytest.mark.parametrize("flag", FLAGS)
def test_with_yes_and_pretty_the_replacing_line_stays_on_stderr(client, flag):
    board = _board(load=Mock(side_effect=[Occupied((ONE,)), Imported(REPLACED)]))
    result = client(board=board)(["import", "s.json", "--yes", flag])
    assert (result.stdout, result.stderr) == (REPLACED_TEXT, f"{ONE_LINE}\n")


@pytest.mark.parametrize("answer", [pytest.param("y\n", id="y"), pytest.param("yes\n", id="yes"), pytest.param("Y\n", id="Y")])
def test_at_a_terminal_a_yes_sends_the_import_again_agreeing(client, terminal, answer):
    board = _board(load=Mock(side_effect=[Occupied((ONE,)), Imported(REPLACED)]))
    result = client(board=board)(["import", "s.json"], input=answer)
    assert (json.loads(_from_envelope(result.stdout)), board.load.call_args_list[1].args[0].replace, result.stderr) == (
        REPLACED_ENVELOPE, (HOME.id,), f"{ONE_LINE}\nReplace 1 project(s)? This cannot be undone. [y/N]:")


@pytest.mark.parametrize("answer", [pytest.param("n\n", id="n"), pytest.param("no\n", id="no"), pytest.param("\n", id="an empty line"),
                                    pytest.param("", id="end of input (brd cli/snapshot.py:90)")])
def test_at_a_terminal_anything_but_yes_cancels_and_sends_nothing_more(client, terminal, answer):
    board = _board(load=Mock(side_effect=[Occupied((ONE,)), Imported(REPLACED)]))
    result = client(board=board)(["import", "s.json"], input=answer)
    assert (_from_envelope(result.stdout), board.load.call_count) == (CANCELLED, 1)


def test_at_a_terminal_an_answer_that_is_neither_is_asked_again(client, terminal):
    board = _board(load=Mock(side_effect=[Occupied((ONE, TWO)), Imported(REPLACED)]))
    result = client(board=board)(["import", "s.json"], input="maybe\ny\n")
    assert ("Error: invalid input" in result.stderr, result.stderr.count("Replace 2 project(s)? This cannot be undone. [y/N]"),
            board.load.call_count) == (True, 2, 2)


def test_a_second_answer_of_replacements_is_refused_without_asking_again(client, terminal):
    board = _board(load=Mock(side_effect=[Occupied((ONE,)), Occupied((ONE, TWO))]))
    result = client(board=board)(["import", "s.json"], input="y\n")
    assert (_from_envelope(result.stdout), result.stderr.count("[y/N]"), board.load.call_count) == (
        _error("ProjectNotEmptyError", NOT_EMPTY_TWO), 1, 2)


def test_with_yes_a_second_answer_of_replacements_is_refused_too(client):
    board = _board(load=Mock(side_effect=[Occupied((ONE,)), Occupied((TWO,))]))
    result = client(board=board)(["import", "s.json", "--yes"])
    message = (f"target project already has entities: away ({AWAY.id}) has 0 cards, 0 issues and 1 documents; "
               "pass --yes to replace their contents")
    assert (result.stdout, result.stderr, board.load.call_count) == (_error("ProjectNotEmptyError", message), f"{ONE_LINE}\n", 2)
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/cli/commands/test_snapshot.py -q`
Expected: FAIL — `AttributeError: ... has no attribute '_stdin_is_tty'` (the `terminal` fixture), `No such option: --yes`,
and the pretty rows without ` [replaced]`.

- [ ] **Step 3: Implement the command line**

In `unlit/cli/commands/snapshot.py`:

1. Add `import sys` and `from dataclasses import asdict, astuple` (replacing `from dataclasses import asdict`).
2. Add after `_File`:

```python
_Yes = typer.Option(False, "--yes", help="Replace target projects that already have entities without asking.")
```

3. Replace `import_snapshot` with:

```python
def import_snapshot(ctx: typer.Context, file: Path = _File, yes: bool = _Yes, pretty: bool = _Pretty) -> None:
    """Restore a snapshot. A one-project snapshot lands in the current project, registering the current directory if it is
    not in one."""
    board = board_controller(ctx)
    command = ImportBoard(Path.cwd().resolve(), file)
    result = board.load(command)
    if isinstance(result, Occupied):
        result = board.load(ImportBoard(command.cwd, file, _agreed(result.replacements, yes, pretty=pretty)))
    match result:
        case Imported(report):
            render(_import_text(report) if pretty else asdict(report), pretty=pretty)
        case Unreadable(path, reason):
            refuse("ImportReadError", f"could not read a JSON snapshot from {path}: {reason}", pretty=pretty)
        case Corrupt(detail):
            refuse("ImportFormatError", detail, pretty=pretty)
        case Inconsistent(reason):
            refuse("ImportFormatError", f"snapshot is internally inconsistent: {reason}", pretty=pretty)
        case Owned(entity_id, owner):
            refuse("EntityAlreadyExistsError", f"entity {entity_id} already exists in project {owner.name} ({owner.id})", pretty=pretty)
        case Repeated(comment_id, None):
            refuse("EntityAlreadyExistsError", f"comment {comment_id} already exists", pretty=pretty)
        case Repeated(comment_id, owner):
            refuse("EntityAlreadyExistsError", f"comment {comment_id} already exists in project {owner.name} ({owner.id})", pretty=pretty)
        case Occupied(replacements):
            _not_empty(replacements, pretty=pretty)


def _stdin_is_tty() -> bool:
    return sys.stdin.isatty()


def _agreed(replacements: Sequence[Replacement], yes: bool, *, pretty: bool) -> tuple[str, ...]:
    if not yes and not _stdin_is_tty():
        _not_empty(replacements, pretty=pretty)
    for item in replacements:
        typer.echo(_replacing(item), err=True)
    if not yes and not _confirmed(len(replacements)):
        refuse("Aborted", "Import cancelled; nothing was written.", pretty=pretty)
    return tuple(item.project.id for item in replacements)


def _confirmed(count: int) -> bool:
    try:
        return typer.confirm(f"Replace {count} project(s)? This cannot be undone.", default=False, err=True)
    except typer.Abort:
        return False


def _replacing(replacement: Replacement) -> str:
    project, removed, added = replacement.project, replacement.removed, replacement.added
    return (f"unlit: replacing {project.name} ({project.root_path}): -{removed.cards} cards, -{removed.issues} issues, "
            f"-{removed.documents} documents, -{removed.comments} comments / +{added.cards} cards, +{added.issues} issues, "
            f"+{added.documents} documents, +{added.comments} comments")
```

4. Replace `_import_text` with:

```python
def _import_text(report: ImportReport) -> str:
    lines = [f"{line.project.name} ({line.project.root_path}): +{line.cards} cards, +{line.issues} issues, +{line.documents} "
             f"documents, +{line.comments} comments{_tag(line)}" for line in report.projects]
    return "\n".join([*lines, f"not-found edge targets: {report.not_found_edges}"])


def _tag(line: ImportedProject) -> str:
    if line.registered:
        return " [registered]"
    return " [replaced]" if any(astuple(line.removed)) else ""
```

   and add `ImportedProject,` to the contract import list (after `Imported,`).

- [ ] **Step 4: Run the rendering tests to see them pass**

Run: `uv run pytest tests/cli/commands/test_snapshot.py -q`
Expected: PASS.

- [ ] **Step 5: Write the failing acceptance tests**

In `tests/acceptance/test_import.py`, add after `_error`:

```python
def _agreed(result) -> dict:
    assert (result.exit_code, result.stdout.count("\n"), result.stderr.startswith("unlit: replacing ")) == (0, 1, True)
    document = json.loads(result.stdout)
    assert document["ok"] is True
    return document["data"]


def _backup_bytes(settings: Settings) -> dict[str, bytes]:
    folder = settings.data_dir / "docs"
    return {path.name: path.read_bytes() for path in folder.iterdir()} if folder.is_dir() else {}
```

`_backup_bytes` holds a conditional expression in a helper, as `_backups` already does; no test body branches.

Append:

```python
def test_with_yes_a_changed_project_is_replaced_by_its_export_saying_so_on_stderr(client, tmp_path: Path, home, board):
    exported = _data(client(["export"]))
    snapshot = _save(tmp_path / "s.json", exported)
    _card(client, "Added later")
    _data(client(["update", board["card"], "--title", "Renamed"]))
    result = client(["import", str(snapshot), "--yes"])
    line = (f"unlit: replacing {home['name']} ({home['root_path']}): -3 cards, -1 issues, -1 documents, -1 comments / +2 cards, "
            "+1 issues, +1 documents, +1 comments\n")
    assert (result.exit_code, result.stderr, json.loads(result.stdout)["data"]["projects"][0]["removed"]) == (
        0, line, {"cards": 3, "issues": 1, "documents": 1, "comments": 1})
    assert _data(client(["export"])) == exported


def test_with_yes_and_pretty_the_line_ends_replaced_and_stderr_stays_apart(client, tmp_path: Path, home, board):
    snapshot = _save(tmp_path / "s.json", _data(client(["export"])))
    result = client(["import", str(snapshot), "--yes", "--pretty"])
    assert (result.exit_code, result.stdout, result.stderr.startswith("unlit: replacing ")) == (
        0, f"{home['name']} ({home['root_path']}): +2 cards, +1 issues, +1 documents, +1 comments [replaced]\nnot-found edge targets: 0\n",
        True)


@pytest.mark.parametrize("entry, message", [
    pytest.param(_entry(cards=[_node(C1), _node(C1)]), "snapshot contains duplicate ids", id="repeated ids (brd test_snapshot.py:1007)"),
    pytest.param(_entry(documents=[_document(), _document(D2)]), "snapshot has two documents with path docs/notes.md",
                 id="a repeated path (brd test_snapshot.py:1089)"),
    pytest.param(_entry(documents=[_document(), _document(D2, "other/NOTES.md")]), "snapshot has two documents with stem NOTES",
                 id="a repeated stem (brd test_snapshot.py:1089)"),
])
def test_with_yes_a_snapshot_failing_validation_is_refused_before_any_replacing_line(client, settings, root: Path, home, board, entry,
                                                                                     message):
    _save(root / "s.json", _v2(entry))
    before = (_backup_bytes(settings), _data(client(["list"])))
    assert (_error(client(["import", "s.json", "--yes"])), _backup_bytes(settings), _data(client(["list"]))) == (
        {"type": "ImportFormatError", "message": message}, *before)


def test_an_empty_current_project_is_filled_without_a_replacing_line(client, root: Path, home):
    _save(root / "s.json", [_node(C1)])
    line = _data(client(["import", "s.json", "--yes"]))["projects"][0]
    assert (line["registered"], line["removed"]) == (False, {"cards": 0, "issues": 0, "documents": 0, "comments": 0})


def test_an_empty_current_project_filled_reads_with_no_tag_in_human_form(client, root: Path, home):
    _save(root / "s.json", [_node(C1)])
    result = client(["import", "s.json", "--human"])
    assert (result.exit_code, result.stderr, result.stdout) == (
        0, "", f"{home['name']} ({home['root_path']}): +1 cards, +0 issues, +0 documents, +0 comments\nnot-found edge targets: 0\n")


def test_with_yes_what_a_project_not_replaced_owns_is_still_refused(client, tmp_path: Path, monkeypatch, root: Path, home, board):
    away = _project(client, tmp_path / "away", monkeypatch)
    theirs = _card(client, "Away's")
    note = _data(client(["comment", "add", theirs, "hi", "--author", "x"]))["id"]
    monkeypatch.chdir(root)
    _save(root / "card.json", _v2(_entry(cards=[_node(theirs)])))
    _save(root / "note.json", _v2(_entry(cards=[_node(C1)], comments=[_comment(note, C1)])))
    assert (_error(client(["import", "card.json", "--yes"])), _error(client(["import", "note.json", "--yes"])),
            len(_data(client(["list"])))) == (
        {"type": "EntityAlreadyExistsError", "message": f"entity {theirs} already exists in project {away['name']} ({away['id']})"},
        {"type": "EntityAlreadyExistsError", "message": f"comment {note} already exists in project {away['name']} ({away['id']})"}, 2)


def test_after_a_replacement_the_backup_of_a_document_the_snapshot_lacks_is_removed(client, settings, root: Path, home, board):
    _save(root / "s.json", _v2(_entry(cards=[_node(C1)])))
    before = len(_backup_bytes(settings))
    _agreed(client(["import", "s.json", "--yes"]))
    assert (before, _backup_bytes(settings)) == (1, {})


def test_a_replacement_bringing_a_document_back_without_content_drops_its_backup(client, settings, tmp_path: Path, home, board):
    exported = _data(client(["export"]))
    exported["projects"][0]["documents"][0]["content"] = None
    _save(tmp_path / "s.json", exported)
    _agreed(client(["import", str(tmp_path / "s.json"), "--yes"]))
    assert (_backup_bytes(settings), _sql(settings, "SELECT id FROM documents")) == ({}, [(board["doc"],)])


@pytest.mark.parametrize("entry, message, lines", [
    pytest.param(_entry(cards=[_node(C1)], documents=[_document(D2, "docs/new.md")], comments=[_comment(M1, "does-not-exist")]),
                 "snapshot is internally inconsistent: FOREIGN KEY constraint failed", 1,
                 id="a store refusal after the replacing line (brd test_snapshot.py:1140)"),
    pytest.param(_entry(issues=[{key: value for key, value in _issue().items() if key != "title"}]),
                 "malformed snapshot: KeyError: 'title'", 0, id="a malformed snapshot, refused before it (brd test_snapshot.py:1166)"),
])
def test_a_failed_replacement_leaves_the_board_and_its_backups_as_they_were(client, settings, root: Path, home, board, entry, message,
                                                                            lines):
    _save(root / "s.json", _v2(entry))
    before = (_backup_bytes(settings), _data(client(["list"])), _data(client(["issue", "list"])), _data(client(["projects"])))
    result = client(["import", "s.json", "--yes"])
    after = (_backup_bytes(settings), _data(client(["list"])), _data(client(["issue", "list"])), _data(client(["projects"])))
    assert (result.exit_code, json.loads(result.stdout)["error"], result.stderr.count("unlit: replacing "), result.stderr.count("\n"),
            after) == (1, {"type": "ImportFormatError", "message": message}, lines, lines, before)


def test_another_projects_blocker_into_a_replaced_project_survives_and_reconnects(client, tmp_path: Path, monkeypatch, root: Path, home):
    done = _card(client, "Done")
    _data(client(["update", done, "--status", "done"]))
    original = _save(tmp_path / "original.json", _data(client(["export"])))
    _project(client, tmp_path / "away", monkeypatch)
    blocked = _card(client, "Blocked", "--blocked-by", done)
    monkeypatch.chdir(root)
    _save(root / "other.json", _v2(_entry(cards=[_node(C1)])))
    _agreed(client(["import", "other.json", "--yes"]))
    gone = [(blocker["id"], blocker["status"]) for blocker in _data(client(["show", blocked]))["blockers"]]
    _agreed(client(["import", str(original), "--yes"]))
    back = [(blocker["id"], blocker["status"]) for blocker in _data(client(["show", blocked]))["blockers"]]
    assert (gone, back) == ([(done, "not-found")], [(done, "done")])


def test_a_replaced_project_keeps_its_registry_row_whatever_the_snapshot_records(client, root: Path, home, board):
    _save(root / "s.json", _v2(_entry(cards=[_node(C1)])))
    report = _agreed(client(["import", "s.json", "--yes"]))
    assert (report["projects"][0]["project"], _data(client(["projects"]))) == (home, [home])


def test_a_replacement_never_touches_source_files(client, root: Path, home, board):
    before = (root / "docs" / "notes.md").read_bytes()
    _save(root / "s.json", _v2(_entry(documents=[_document(D2, "docs/absent.md", "# Absent\n")])))
    _agreed(client(["import", "s.json", "--yes"]))
    assert ((root / "docs" / "notes.md").read_bytes(), (root / "docs" / "absent.md").exists()) == (before, False)


def test_a_replaced_projects_paths_and_stems_are_free_for_the_snapshot(client, settings, root: Path, home, board):
    _save(root / "s.json", _v2(_entry(documents=[_document(D2, "docs/notes.md")])))
    _agreed(client(["import", "s.json", "--yes"]))
    assert _sql(settings, "SELECT id, source_path, stem FROM documents") == [(D2, "docs/notes.md", "notes")]


def test_a_tree_envelope_into_its_own_project_needs_yes(client, tmp_path: Path, home):
    blocker = _card(client, "Blocker")
    _card(client, "Blocked", "--blocked-by", blocker)
    snapshot = _write(tmp_path / "tree.json", client(["tree"]).stdout)
    refused = _error(client(["import", str(snapshot)]))
    report = _agreed(client(["import", str(snapshot), "--yes"]))
    assert (refused["type"], report["projects"][0]["removed"]["cards"], report["not_found_edges"]) == ("ProjectNotEmptyError", 2, 0)
```

- [ ] **Step 6: Run them**

Run: `uv run pytest tests/acceptance/test_import.py -q`
Expected: PASS (the command line of Step 3 already serves them; they pin it end to end through the real wiring). If
any fails, read its message before touching code: these tests are the spec's "acceptance" list.

- [ ] **Step 7: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `OK: no violations`.

- [ ] **Step 8: Commit**

```bash
git add unlit/cli/commands/snapshot.py tests/cli/commands/test_snapshot.py tests/acceptance/test_import.py
git commit -m "feat: unlit import --yes and the y/N prompt replace non-empty projects, each shown on stderr, the import sent again agreeing"
```

---

### Task 4: Placement by record — a multi-project snapshot, a held root, missing roots

**Files:**
- Modify: `unlit/modules/board/application/logic/snapshot_entries.py` (`_projects`, docstring)
- Modify: `unlit/modules/board/domain/errors.py` (`RootHeld`, `RootsMissing`)
- Create: `unlit/modules/board/application/logic/recorded_targets.py`
- Modify: `unlit/modules/board/application/ports/source_files.py`, `unlit/modules/board/adapters/local_source_files.py`, `unlit/platform/files.py`, `tests/fakes/fake_source_files.py`
- Modify: `unlit/modules/board/application/services/import_service.py` (`__init__`, `_placed`)
- Modify: `unlit/bootstrap/app.py:83-84`, `tests/modules/board/application/helpers.py`
- Modify: `unlit/modules/board/contract/results.py`, `unlit/modules/board/contract/__init__.py`, `unlit/modules/board/application/controller.py`
- Modify: `unlit/cli/commands/snapshot.py` (two arms, docstring)
- Test: `tests/modules/board/domain/test_errors.py`, `tests/modules/board/application/logic/test_snapshot_entries.py`
- Create: `tests/modules/board/application/logic/test_recorded_targets.py`
- Test: `tests/modules/board/adapters/test_local_source_files.py`, `tests/modules/board/application/test_import_board.py`, `tests/cli/commands/test_snapshot.py`, `tests/acceptance/test_import.py`

**Interfaces:**
- Consumes (Tasks 1-3): `PlacedEntry`, `ImportService.load(cwd, file, replace)`, `_placed(cwd, entries)`, `FakeSourceFiles(files, links)`.
- Produces:
  - `RootHeld(recorded: ProjectRecord, holder: ProjectRecord)`, `RootsMissing(projects: tuple[ProjectRecord, ...])`.
  - `recorded_targets(registered: Sequence[ProjectRecord], entries: Sequence[IncomingEntry], folders: Collection[str]) -> tuple[PlacedEntry, ...]`.
  - `SourceFiles.folder(path: str) -> bool`; `LocalFiles.is_folder(path: Path) -> bool`; `FakeSourceFiles(files, links, folders: Iterable[str] = ())`.
  - `ImportService(files, current, cards, issues, documents, comments, backups, loader, ids, clock, sources, links)`.
  - `wired(..., folders: Iterable[str] = ())`.
  - `Held(recorded: ProjectRecord, holder: ProjectRecord)`, `Rootless(projects: tuple[ProjectRecord, ...])`;
    `ImportBoardResult = Imported | Unreadable | Corrupt | Inconsistent | Owned | Repeated | Occupied | Held | Rootless`.

- [ ] **Step 1: Write the failing shape and error tests**

In `tests/modules/board/application/logic/test_snapshot_entries.py`, add after `RECORDED`:

```python
A = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
B = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"


def _at(project_id: str, root_path: str) -> dict:
    return {**PROJECT, "id": project_id, "root_path": root_path}
```

(`_at` goes after `_v2`, since it is a function; `A` and `B` after `RECORDED`.) In `test_snapshot_entries_refuses`,
replace the `"two entries are refused until placement by record"` row with:

```python
    pytest.param(_v2(_entry(), _entry(project=_at(PROJECT["id"], "/r/b"))), f"snapshot has two project entries with id {PROJECT['id']}",
                 id="two entries with one id (brd snapshot.py:225)"),
    pytest.param(_v2(_entry(), _entry(project=_at(A, "/r/source"))), "snapshot has two project entries with root_path /r/source",
                 id="two entries with one root (brd snapshot.py:235)"),
    pytest.param(_v2(_entry(), _entry()), f"snapshot has two project entries with id {PROJECT['id']}",
                 id="one id and one root both repeated: the id is named, ids being compared first"),
    pytest.param(_v2(_entry(project=_at(A, "/r/a")), _entry(project=_at(B, "/r/b")), _entry(project=_at(B, "/r/c")),
                     _entry(project=_at(A, "/r/d"))), f"snapshot has two project entries with id {B}",
                 id="the first repeat in file order is named"),
    pytest.param(_v2(_entry(project=_at(A, "/r/a")), _entry(project=_at(B, "/r/b")), _entry(project=_at(B, "/r/b"))),
                 f"snapshot has two project entries with id {B}", id="three entries, the second and third repeating"),
    pytest.param(_v2(_entry(), _entry(), 5), ENTRY, id="a malformed third entry is answered before a repeated id of the first two"),
```

and add this row to `test_snapshot_entries`:

```python
    pytest.param(_v2(_entry(project=_at(A, "/r/a")), _entry(project=_at(B, "/r/b"))),
                 (_entry(project=_at(A, "/r/a")), _entry(project=_at(B, "/r/b"))),
                 id="two entries, in file order (brd test_snapshot.py:702)"),
```

In `tests/modules/board/domain/test_errors.py`, add `RootHeld, RootsMissing` to the errors import list, add after
`REPLACEMENT`:

```python
RECORDED = ProjectRecord(id="5e5e5e5e-5e5e-45e5-85e5-5e5e5e5e5e5e", name="source", root_path="/r/home",
                         created_at="2026-01-02T03:04:05.000006+00:00")
```

and add rows:

```python
    pytest.param(RootHeld(RECORDED, RECORD), {"recorded": RECORDED, "holder": RECORD},
                 id="a held root keeps the entry's record and the holder"),
    pytest.param(RootsMissing((RECORDED,)), {"projects": (RECORDED,)}, id="missing roots keep every entry's record"),
```


- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/modules/board/application/logic/test_snapshot_entries.py tests/modules/board/domain/test_errors.py -q`
Expected: FAIL — `ImportError: cannot import name 'RootHeld'`; the two-entry rows answer the interim text.

- [ ] **Step 3: Implement**

In `unlit/modules/board/application/logic/snapshot_entries.py`, replace `_projects` with the following and add
`_require_distinct` after it:

```python
def _projects(value: Mapping[str, object]) -> tuple[Mapping[str, object], ...]:
    projects = value.get("projects")
    if not isinstance(projects, list):
        raise SnapshotMalformed(f"malformed snapshot: `projects` must be a list, got {type(projects).__name__}")
    for item in projects:
        _check_entry(item)
    if not projects:
        raise SnapshotMalformed("snapshot has no project entries")
    for key in ("id", "root_path"):
        _require_distinct(projects, key)
    return tuple(projects)


def _require_distinct(projects: list[Mapping[str, Mapping[str, str]]], key: str) -> None:
    seen: set[str] = set()
    for item in projects:
        recorded = item["project"][key]
        if recorded in seen:
            raise SnapshotMalformed(f"snapshot has two project entries with {key} {recorded}")
        seen.add(recorded)
```

and in the docstring of `snapshot_entries` replace `when there is no entry, and when there are two or more.` with
`when there is no entry, and when two entries record one id, then (all ids compared first) one root_path, the first
repeat in file order named.`

In `unlit/modules/board/domain/errors.py`, change line 1 to
`from unlit.modules.board.domain.published import Owner, ProjectRecord, Replacement`, and append:

```python
class RootHeld(Exception):
    def __init__(self, recorded: ProjectRecord, holder: ProjectRecord) -> None:
        super().__init__(recorded, holder)
        self.recorded = recorded
        self.holder = holder


class RootsMissing(Exception):
    def __init__(self, projects: tuple[ProjectRecord, ...]) -> None:
        super().__init__(projects)
        self.projects = projects
```

- [ ] **Step 4: Run them to see them pass**

Run: `uv run pytest tests/modules/board/application/logic/test_snapshot_entries.py tests/modules/board/domain/test_errors.py -q`
Expected: PASS. (`test_import_board.py`'s two-entry tests do not exist yet; nothing else sends two entries.)

- [ ] **Step 5: Write the failing placement test**

Run `uv run xarch where unlit/modules/board/application/logic/recorded_targets.py`. Create
`tests/modules/board/application/logic/test_recorded_targets.py`:

```python
import pytest

from unlit.modules.board.application.logic.recorded_targets import recorded_targets
from unlit.modules.board.domain.errors import RootHeld, RootsMissing
from unlit.modules.board.domain.incoming import IncomingEntry, PlacedEntry
from unlit.modules.board.domain.published import ProjectRecord

OLD = "2026-01-02T03:04:05.000006+00:00"
LATER = "2026-02-03T04:05:06.000007+00:00"
HOME = ProjectRecord(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", name="home", root_path="/r/home", created_at=OLD)
AWAY = ProjectRecord(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away", root_path="/r/away", created_at=LATER)
SOURCE = ProjectRecord(id="5e5e5e5e-5e5e-45e5-85e5-5e5e5e5e5e5e", name="source", root_path="/r/source", created_at=LATER)
OTHER = ProjectRecord(id="5f5f5f5f-5f5f-45f5-85f5-5f5f5f5f5f5f", name="other", root_path="/r/other", created_at=OLD)
THIRD = ProjectRecord(id="5d5d5d5d-5d5d-45d5-85d5-5d5d5d5d5d5d", name="third", root_path="/r/third", created_at=OLD)
RENAMED_HOME = ProjectRecord(id=HOME.id, name="renamed", root_path="/elsewhere", created_at=LATER)
SQUATTING = ProjectRecord(id=SOURCE.id, name="source", root_path=AWAY.root_path, created_at=LATER)
RELATIVE = ProjectRecord(id=OTHER.id, name="other", root_path="relative/dir", created_at=OLD)
REGISTERED = (HOME, AWAY)


def _entry(project: ProjectRecord) -> IncomingEntry:
    return IncomingEntry(project, (), (), (), (), (), ())


@pytest.mark.parametrize("entries, folders, expected", [
    pytest.param([RENAMED_HOME], set(), [PlacedEntry(HOME, False, _entry(RENAMED_HOME))],
                 id="a registered id lands there as registered, its recorded name and root ignored (brd test_snapshot.py:725)"),
    pytest.param([SOURCE], {"/r/source"}, [PlacedEntry(SOURCE, True, _entry(SOURCE))],
                 id="a new project at its recorded root, the four recorded fields (brd test_snapshot.py:702)"),
    pytest.param([SOURCE, RENAMED_HOME, OTHER], {"/r/source", "/r/other"},
                 [PlacedEntry(SOURCE, True, _entry(SOURCE)), PlacedEntry(HOME, False, _entry(RENAMED_HOME)),
                  PlacedEntry(OTHER, True, _entry(OTHER))], id="in file order"),
])
def test_recorded_targets(entries, folders, expected):
    assert recorded_targets(REGISTERED, [_entry(project) for project in entries], folders) == tuple(expected)


@pytest.mark.parametrize("entries", [
    pytest.param([SQUATTING, OTHER], id="a root another project holds (brd test_snapshot.py:793)"),
    pytest.param([OTHER, SQUATTING], id="raised at once, before the missing root of an earlier entry is reported"),
])
def test_a_root_another_project_holds_is_refused_at_once(entries):
    with pytest.raises(RootHeld) as raised:
        recorded_targets(REGISTERED, [_entry(project) for project in entries], set())
    assert (raised.value.recorded, raised.value.holder) == (SQUATTING, AWAY)


@pytest.mark.parametrize("entries, folders, missing", [
    pytest.param([SOURCE, OTHER], set(), (SOURCE, OTHER), id="roots with no folder, all named in order (brd test_snapshot.py:743)"),
    pytest.param([SOURCE, OTHER, THIRD], {"/r/other"}, (SOURCE, THIRD), id="named even around a valid entry"),
    pytest.param([SOURCE, RELATIVE], {"/r/source", "relative/dir"}, (RELATIVE,),
                 id="a relative root is missing even where a folder answers (brd test_snapshot.py:760)"),
])
def test_roots_with_no_folder_are_all_named_in_one_refusal(entries, folders, missing):
    with pytest.raises(RootsMissing) as raised:
        recorded_targets(REGISTERED, [_entry(project) for project in entries], folders)
    assert raised.value.projects == missing
```

The second row of `test_a_root_another_project_holds_is_refused_at_once` has `OTHER` (no folder) *before* the squatter:
a missing root is set aside and the loop goes on, so the squatter still raises `RootHeld`, and `RootsMissing` never comes.

- [ ] **Step 6: Run it to see it fail**

Run: `uv run pytest tests/modules/board/application/logic/test_recorded_targets.py -q`
Expected: FAIL — `ModuleNotFoundError: ...recorded_targets`.

- [ ] **Step 7: Implement the rule**

Create `unlit/modules/board/application/logic/recorded_targets.py`:

```python
from collections.abc import Collection, Sequence
from pathlib import PurePath

from unlit.modules.board.domain.errors import RootHeld, RootsMissing
from unlit.modules.board.domain.incoming import IncomingEntry, PlacedEntry
from unlit.modules.board.domain.published import ProjectRecord


def recorded_targets(registered: Sequence[ProjectRecord], entries: Sequence[IncomingEntry],
                     folders: Collection[str]) -> tuple[PlacedEntry, ...]:
    """Where each of `entries`, the entries of a multi-project snapshot, each with its recorded project, lands, in their
    order, and whether the import registers it: the `registered` project with the recorded id, as registered; else, when
    the recorded root is absolute and among `folders`, the roots at which a folder exists, a new project of the four
    recorded fields. `RootHeld` at once for the first entry whose recorded root, compared as a string, is that of a
    registered project of another id; otherwise `RootsMissing` naming, in order, every entry whose root is not absolute
    or holds no folder."""
    placed: list[PlacedEntry] = []
    missing: list[ProjectRecord] = []
    for entry in entries:
        recorded = entry.project
        same = next((record for record in registered if record.id == recorded.id), None)
        holder = next((record for record in registered if record.root_path == recorded.root_path), None)
        if same is not None:
            placed.append(PlacedEntry(same, False, entry))
        elif holder is not None:
            raise RootHeld(recorded, holder)
        elif PurePath(recorded.root_path).is_absolute() and recorded.root_path in folders:
            placed.append(PlacedEntry(recorded, True, entry))
        else:
            missing.append(recorded)
    if missing:
        raise RootsMissing(tuple(missing))
    return tuple(placed)
```

- [ ] **Step 8: Run it to see it pass**

Run: `uv run pytest tests/modules/board/application/logic/test_recorded_targets.py -q`
Expected: PASS.

- [ ] **Step 9: Write the failing folder-check adapter test**

In `tests/modules/board/adapters/test_local_source_files.py`, add to the `tree` fixture, before `return tmp_path`:

```python
    (tmp_path / "linked").symlink_to(tmp_path / "docs")
```

and append:

```python
@pytest.mark.parametrize("path, then", [
    pytest.param("docs", True, id="a folder"),
    pytest.param("linked", True, id="a symlink to a folder is followed"),
    pytest.param("docs/real.md", False, id="a file"),
    pytest.param("ghost", False, id="nothing"),
])
def test_folder_says_whether_a_folder_is_at_the_path(tree: Path, path, then):
    assert _sources().folder(str(tree / path)) == then
```

- [ ] **Step 10: Run it to see it fail**

Run: `uv run pytest tests/modules/board/adapters/test_local_source_files.py -q`
Expected: FAIL — `AttributeError: 'LocalSourceFiles' object has no attribute 'folder'`.

- [ ] **Step 11: Implement the port, the platform method, the adapter and the fake**

In `unlit/modules/board/application/ports/source_files.py`, add to `SourceFiles`:

```python
    def folder(self, path: str) -> bool:
        """Whether a folder exists at `path`, symlinks followed: `False` for a file or nothing. Reads only."""
        ...
```

In `unlit/platform/files.py`, add to `LocalFiles` after `read_bytes`:

```python
    def is_folder(self, path: Path) -> bool:
        """Whether a folder exists at `path`, symlinks followed."""
        return path.is_dir()
```

In `unlit/modules/board/adapters/local_source_files.py`, append to `LocalSourceFiles`:

```python
    def folder(self, path: str) -> bool:
        return self._files.is_folder(Path(path))
```

Replace `tests/fakes/fake_source_files.py`'s first lines (imports and `__init__`) with:

```python
from collections.abc import Iterable, Mapping
from pathlib import Path


class FakeSourceFiles:
    def __init__(self, files: Mapping[Path, bytes] = {}, links: Mapping[Path, Path] = {}, folders: Iterable[str] = ()) -> None:
        self.files = dict(files)
        self._links = dict(links)
        self._folders = set(folders)

    def folder(self, path: str) -> bool:
        return path in self._folders
```

(keep `real`, `read`, `write` and `_followed` as they are, after `folder`).

- [ ] **Step 12: Run the adapter test to see it pass**

Run: `uv run pytest tests/modules/board/adapters/test_local_source_files.py -q`
Expected: PASS.

- [ ] **Step 13: Write the failing use-case tests**

In `tests/modules/board/application/test_import_board.py`:

1. Add `AWAY_ROOT` to the builders import list and `Held`, `Rootless` to the contract import list.
2. Add after `SOURCE`:

```python
OTHER_ID = "5f5f5f5f-5f5f-45f5-85f5-5f5f5f5f5f5f"
OTHER = {"id": OTHER_ID, "name": "other", "root_path": "/elsewhere/other", "created_at": OLD}
SOURCE_RECORD = ProjectRecord(SOURCE_ID, "source", "/elsewhere/source", LATER)
OTHER_RECORD = ProjectRecord(OTHER_ID, "other", "/elsewhere/other", OLD)
BOTH = ImportBoard(ROOT, FILE, (HOME.id, AWAY.id))
```

3. Replace `_v2` with:

```python
def _v2(*entries: dict) -> dict:
    return {"brd_export": 2, "projects": list(entries)}
```

   and add after `_load`:

```python
def _load_all(entries, when: ImportBoard = ImportBoard(ROOT, FILE), **given):
    board = wired(files={FILE: _v2(*entries)}, **given)
    return board, board.board.load(when)


def _line(project: ProjectRecord, registered: bool, cards: int = 0, removed: Removed = ZERO) -> ImportedProject:
    return ImportedProject(project, registered, cards, cards, 0, 0, 0, removed)
```

4. Add these rows to the `test_import_board` table:

```python
    pytest.param({"files": {FILE: _v2(_entry(project={**SOURCE, "root_path": str(AWAY_ROOT)}), _entry(project=OTHER))}},
                 ImportBoard(ROOT, FILE), Held(ProjectRecord(SOURCE_ID, "source", "/r/away", LATER), AWAY_RECORD),
                 id="a recorded root another project holds (brd test_snapshot.py:793)"),
    pytest.param({"files": {FILE: _v2(_entry(), _entry(project=OTHER))}}, ImportBoard(ROOT, FILE), Rootless((SOURCE_RECORD, OTHER_RECORD)),
                 id="recorded roots with no folder (brd test_snapshot.py:743)"),
```

5. Append:

```python
def test_entries_are_placed_by_record_the_working_directory_ignored():
    by_id = _entry(project={**SOURCE, "id": HOME.id, "name": "renamed", "root_path": "/x"})
    board, result = _load_all([by_id, _entry(cards=[_node(C1_ID)])], current=AWAY, folders={"/elsewhere/source"})
    assert (result, board.current.registered(), board.cards.owner(C1_ID)) == (
        Imported(ImportReport(1, 1, 0, 0, 0, (_line(HOME_RECORD, False), _line(SOURCE_RECORD, True, 1)), 0)),
        (HOME_RECORD, AWAY_RECORD, SOURCE_RECORD), Owner(SOURCE_ID, "source"))


def test_ids_may_move_between_two_agreed_replacements():
    entries = [_entry(project={**SOURCE, "id": HOME.id, "root_path": "/x/a"}, cards=[_node(C2_ID)]),
               _entry(project={**SOURCE, "id": AWAY.id, "root_path": "/x/b"}, cards=[_node(C1_ID)])]
    board, result = _load_all(entries, BOTH, cards=((HOME.id, a_card(C1_ID)), (AWAY.id, a_card(C2_ID))))
    one = Removed(1, 0, 0, 0)
    assert (result, board.cards.owner(C2_ID), board.cards.owner(C1_ID)) == (
        Imported(ImportReport(2, 2, 0, 0, 0, (_line(HOME_RECORD, False, 1, one), _line(AWAY_RECORD, False, 1, one)), 0)), HOME, AWAY)


def test_agreeing_to_one_of_two_non_empty_targets_replaces_neither():
    entries = [_entry(project={**SOURCE, "id": HOME.id, "root_path": "/x/a"}),
               _entry(project={**SOURCE, "id": AWAY.id, "root_path": "/x/b"})]
    board, result = _load_all(entries, AGREED, cards=((HOME.id, a_card(C1_ID)), (AWAY.id, a_card(C2_ID))))
    one = Removed(1, 0, 0, 0)
    assert (result, board.cards.get(C1_ID), board.cards.get(C2_ID)) == (
        Occupied((Replacement(HOME_RECORD, one, ZERO), Replacement(AWAY_RECORD, one, ZERO))), a_card(C1_ID), a_card(C2_ID))


@pytest.mark.parametrize("entries", [pytest.param([BLOCKED, BLOCKER], id="the blocked entry first (brd test_snapshot.py:843)"),
                                     pytest.param([BLOCKER, BLOCKED], id="the blocked entry last")])
def test_edges_and_references_across_entries_connect_whatever_their_order(entries):
    board, result = _load_all(entries, folders={"/elsewhere/source", "/elsewhere/other"})
    assert (result.report.not_found_edges, board.cards.graph()[C1_ID].blocked_by, (C1_ID, C2_ID, "explicit") in board.refs.stored) == (
        0, (C2_ID,), True)


def test_links_are_rebuilt_across_entries():
    entries = [_entry(cards=[_node(C1_ID, description=f"see [[{C2_ID}]]")]), _entry(project=OTHER, cards=[_node(C2_ID)])]
    board, _ = _load_all(entries, folders={"/elsewhere/source", "/elsewhere/other"})
    assert (C1_ID, C2_ID, "link") in board.refs.stored
```

Also add these two constants right after the `_line` helper (they use `_entry`, `_node` and `OTHER`, all defined
above it):

```python
BLOCKED = _entry(cards=[_node(C1_ID, blocked_by=[C2_ID])], refs=[{"src_id": C1_ID, "dst_id": C2_ID}])
BLOCKER = _entry(project=OTHER, cards=[_node(C2_ID)])
```

Every two-entry snapshot here records two distinct ids and two distinct roots, else step 2 would refuse it first.

- [ ] **Step 14: Run them to see them fail**

Run: `uv run pytest tests/modules/board/application/test_import_board.py -q`
Expected: FAIL — `ImportError: cannot import name 'Held'`.

- [ ] **Step 15: Implement the service, the wiring, the contract and the controller**

In `unlit/modules/board/application/services/import_service.py`:

1. Add the imports `from unlit.modules.board.application.logic.recorded_targets import recorded_targets` and
   `from unlit.modules.board.application.ports.source_files import SourceFiles`.
2. Change `__init__`'s signature to `(self, files: SnapshotFile, current: CurrentProject, cards: CardRepo, issues: IssueRepo,
   documents: DocumentRepo, comments: CommentRepo, backups: DocumentBackups, loader: BoardLoader, ids: IdSource, clock: Clock,
   sources: SourceFiles, links: LinkService) -> None` and add `self._sources = sources` after `self._clock = clock`.
3. Replace `_placed` with:

```python
    def _placed(self, cwd: Path, entries: Sequence[IncomingEntry]) -> tuple[PlacedEntry, ...]:
        registered = self._current.registered()
        if len(entries) > 1:
            folders = {entry.project.root_path for entry in entries if self._sources.folder(entry.project.root_path)}
            return recorded_targets(registered, entries, folders)
        entry = entries[0]
        now = None if entry.project is not None else self._clock.now().isoformat()
        return (import_target(self._current.at(cwd), registered, entry, cwd, str(self._ids.new()), now),)
```

In `tests/modules/board/application/helpers.py`, add `folders: Iterable[str] = (),` to `wired`'s parameters (after
`refusal`), build `FakeSourceFiles(sources, links, folders)` in place of `FakeSourceFiles(sources, links)`, and pass it
to the import service:

```python
    imports = ImportService(FakeSnapshotFile(files), project, repo, filed, papers, notes, kept, loader, source, clock, sourced, linker)
```

In `unlit/bootstrap/app.py`, lines 83-84:

```python
    imports = ImportService(LocalSnapshotFile(files), current, cards, filed, papers, comments, kept, DbBoardLoader(store), RandomIds(),
                            SystemClock(), LocalSourceFiles(files), links)
```

In `unlit/modules/board/contract/results.py`, add `ProjectRecord,` back to the `unlit.modules.board.domain.published`
import list (before `ProjectSnapshot,`) and add after `Occupied`:

```python
@dataclass(frozen=True)
class Held:
    recorded: ProjectRecord
    holder: ProjectRecord


@dataclass(frozen=True)
class Rootless:
    projects: tuple[ProjectRecord, ...]
```

and change the union to `ImportBoardResult = Imported | Unreadable | Corrupt | Inconsistent | Owned | Repeated | Occupied | Held | Rootless`.

In `unlit/modules/board/contract/__init__.py`, add `Held,` and `Rootless,` to the `contract.results` import list (sorted:
`Held` after `Grown`, `Rootless` after `Revised`) and `"Held",` and `"Rootless",` to `__all__` after `"Occupied",`.

In `unlit/modules/board/application/controller.py`, add `Held,` and `Rootless,` to the contract import list and
`RootHeld,` and `RootsMissing,` to the errors import list (`uv run ruff check --fix` sorts them), and add to `load`
after the `ProjectNotEmpty` mapping:

```python
        except RootHeld as error:
            return Held(error.recorded, error.holder)
        except RootsMissing as error:
            return Rootless(error.projects)
```

- [ ] **Step 16: Run the use-case tests to see them pass**

Run: `uv run pytest tests/modules/board/application -q`
Expected: PASS.

- [ ] **Step 17: Write the failing rendering tests**

In `tests/cli/commands/test_snapshot.py`, add `Held, Rootless` to the contract import list; after `NOT_EMPTY_TWO` add:

```python
SOURCE_ID = "5e5e5e5e-5e5e-45e5-85e5-5e5e5e5e5e5e"
SQUATTING = ProjectRecord(id=SOURCE_ID, name="source", root_path="/r/home", created_at=STAMP)
GONE_SOURCE = ProjectRecord(id=SOURCE_ID, name="source", root_path="/gone/source", created_at=STAMP)
GONE_OTHER = ProjectRecord(id="5f5f5f5f-5f5f-45f5-85f5-5f5f5f5f5f5f", name="other", root_path="relative/dir", created_at=STAMP)
HELD_ROOT = (f"/r/home is already the root of project home ({HOME.id}), not of the snapshot's source ({SOURCE_ID}); "
             "import that entry alone from its directory")
```

add to `IMPORT_REFUSALS`:

```python
    pytest.param(Held(SQUATTING, RECORD), "ProjectAlreadyExistsError", HELD_ROOT,
                 id="a recorded root another project holds (brd test_snapshot.py:793)"),
    pytest.param(Rootless((GONE_SOURCE,)), "ProjectRootNotFoundError",
                 "no directory at the recorded root of source (/gone/source); create those directories, or import each entry alone from "
                 "its directory", id="one recorded root with no folder (brd test_snapshot.py:743)"),
    pytest.param(Rootless((GONE_SOURCE, GONE_OTHER)), "ProjectRootNotFoundError",
                 "no directory at the recorded root of source (/gone/source), other (relative/dir); create those directories, or import "
                 "each entry alone from its directory", id="two, joined in file order"),
```

and replace the body of `test_import_help_explains_the_command_and_its_argument` with:

```python
def test_import_help_explains_the_command_and_its_argument(client):
    shown = _plain(client()(["import", "--help"]).output)
    texts = ("Restore a snapshot. A one-project snapshot lands in the current project, registering the current directory if it is "
             "not in one. A multi-project snapshot places each entry in the registered project with its id, else registers it at its "
             "recorded root; it works from any directory. A target project that already has entities is replaced after a y/N "
             "confirmation; --yes skips it, and without a terminal and without --yes import refuses, writing nothing.",
             "Path to a `brd export` file (or an older `brd tree` snapshot).", "--yes",
             "Replace target projects that already have entities without asking.", "--pretty", "--human", "Human-readable output.")
    assert [text in shown for text in texts] == [True] * len(texts)
```

- [ ] **Step 18: Run them to see them fail**

Run: `uv run pytest tests/cli/commands/test_snapshot.py -q`
Expected: FAIL — `Held` and `Rootless` print nothing; the help lacks the new docstring.

- [ ] **Step 19: Render them**

In `unlit/cli/commands/snapshot.py`, add `Held,` and `Rootless,` to the contract import list, replace the docstring of
`import_snapshot` with:

```python
    """Restore a snapshot. A one-project snapshot lands in the current project, registering the current directory if it is
    not in one. A multi-project snapshot places each entry in the registered project with its id, else registers it at its
    recorded root; it works from any directory. A target project that already has entities is replaced after a y/N
    confirmation; --yes skips it, and without a terminal and without --yes import refuses, writing nothing."""
```

and add to the `match` after the `Occupied` arm:

```python
        case Held(recorded, holder):
            refuse("ProjectAlreadyExistsError", f"{recorded.root_path} is already the root of project {holder.name} ({holder.id}), not of "
                   f"the snapshot's {recorded.name} ({recorded.id}); import that entry alone from its directory", pretty=pretty)
        case Rootless(projects):
            named = ", ".join(f"{project.name} ({project.root_path})" for project in projects)
            refuse("ProjectRootNotFoundError", f"no directory at the recorded root of {named}; create those directories, or import each "
                   "entry alone from its directory", pretty=pretty)
```

- [ ] **Step 20: Run the rendering tests to see them pass**

Run: `uv run pytest tests/cli/commands/test_snapshot.py -q`
Expected: PASS.

- [ ] **Step 21: Write the acceptance tests**

In `tests/acceptance/test_import.py`:

1. Add after `OTHER_ID`:

```python
THIRD_ID = "5d5d5d5d-5d5d-45d5-85d5-5d5d5d5d5d5d"
FOURTH_ID = "5c5c5c5c-5c5c-45c5-85c5-5c5c5c5c5c5c"
```

2. Replace `_entry` with (new keyword-only `name` and `root_path`; every existing call still works):

```python
def _entry(project_id: str = SOURCE_ID, cards=(), issues=(), documents=(), comments=(), tags=(), refs=(), *, name: str = "source",
           root_path: str = "/elsewhere/source") -> dict:
    return {"project": {"id": project_id, "name": name, "root_path": root_path, "created_at": OLD}, "cards": list(cards),
            "issues": list(issues), "documents": list(documents), "comments": list(comments), "tags": list(tags), "refs": list(refs)}


def _by_project(snapshot: dict) -> dict:
    return {entry["project"]["id"]: entry for entry in snapshot["projects"]}
```

3. In `test_a_snapshot_that_cannot_be_imported_is_refused_and_writes_nothing`, replace the `"two entries, refused in this slice"` row with:

```python
    pytest.param(json.dumps(_v2(_entry(root_path="/x/a"), _entry(root_path="/x/b"))), "ImportFormatError",
                 f"snapshot has two project entries with id {SOURCE_ID}", id="two entries with one project id (brd snapshot.py:225)"),
    pytest.param(json.dumps(_v2(_entry(root_path="/x/a"), _entry(OTHER_ID, root_path="/x/a"))), "ImportFormatError",
                 "snapshot has two project entries with root_path /x/a", id="two entries with one root (brd snapshot.py:235)"),
```

4. Append:

```python
def test_an_export_of_every_project_registers_each_at_its_recorded_root_in_a_fresh_store(client, tmp_path: Path, monkeypatch,
                                                                                         root: Path, home):
    mine = _card(client, "Home's")
    away = _project(client, tmp_path / "away", monkeypatch)
    theirs = _card(client, "Away's")
    snapshot = _save(tmp_path / "all.json", _data(client(["export", "--all"])))
    other = _store(tmp_path, "other-data")
    (tmp_path / "fresh").mkdir()
    monkeypatch.chdir(tmp_path / "fresh")
    report = _data(other(["import", str(snapshot)]))
    monkeypatch.chdir(root)
    home_cards = [card["id"] for card in _data(other(["list"]))]
    monkeypatch.chdir(tmp_path / "away")
    away_cards = [card["id"] for card in _data(other(["list"]))]
    assert ([(line["project"], line["registered"]) for line in report["projects"]], _data(other(["projects"])), home_cards, away_cards) == (
        [(home, True), (away, True)], [home, away], [mine], [theirs])


def test_every_recorded_root_with_no_folder_is_named_and_nothing_is_registered(client, settings, tmp_path: Path, outside: Path):
    (tmp_path / "a-file").write_text("x", encoding="utf-8")
    (outside / "relative" / "dir").mkdir(parents=True)
    _save(outside / "s.json", _v2(_entry(SOURCE_ID, name="a", root_path=str(tmp_path / "gone-a")),
                                  _entry(OTHER_ID, name="b", root_path=str(tmp_path / "gone-b")),
                                  _entry(THIRD_ID, name="c", root_path=str(tmp_path / "a-file")),
                                  _entry(FOURTH_ID, name="d", root_path="relative/dir")))
    message = (f"no directory at the recorded root of a ({tmp_path / 'gone-a'}), b ({tmp_path / 'gone-b'}), c ({tmp_path / 'a-file'}), "
               "d (relative/dir); create those directories, or import each entry alone from its directory")
    assert (_error(client(["import", "s.json", "--yes"])), _data(client(["projects"])), _backups(settings)) == (
        {"type": "ProjectRootNotFoundError", "message": message}, [], [])


def test_the_same_snapshot_imports_once_its_folders_exist(client, tmp_path: Path, outside: Path):
    _save(outside / "s.json", _v2(_entry(SOURCE_ID, name="a", root_path=str(tmp_path / "gone-a")),
                                  _entry(OTHER_ID, name="b", root_path=str(tmp_path / "gone-b"))))
    refused = _error(client(["import", "s.json"]))["type"]
    (tmp_path / "gone-a").mkdir()
    (tmp_path / "gone-b").mkdir()
    report = _data(client(["import", "s.json"]))
    assert (refused, [line["project"]["root_path"] for line in report["projects"]]) == (
        "ProjectRootNotFoundError", [str(tmp_path / "gone-a"), str(tmp_path / "gone-b")])


def test_a_multi_project_snapshot_goes_by_record_whatever_the_working_directory(client, tmp_path: Path, root: Path, home):
    (tmp_path / "new").mkdir()
    _save(root / "s.json", _v2(_entry(home["id"], cards=[_node(C1)], root_path="/elsewhere/home"),
                               _entry(SOURCE_ID, cards=[_node(C2)], root_path=str(tmp_path / "new"))))
    report = _data(client(["import", "s.json"]))
    recorded = {"id": SOURCE_ID, "name": "source", "root_path": str(tmp_path / "new"), "created_at": OLD}
    assert ([(line["project"], line["registered"]) for line in report["projects"]], [card["id"] for card in _data(client(["list"]))]) == (
        [(home, False), (recorded, True)], [C1])


def test_a_recorded_root_another_project_holds_is_refused(client, tmp_path: Path, monkeypatch):
    squatter = _project(client, tmp_path / "taken", monkeypatch)
    folder = tmp_path / "fresh"
    folder.mkdir()
    monkeypatch.chdir(folder)
    _save(folder / "s.json", _v2(_entry(SOURCE_ID, root_path=squatter["root_path"]), _entry(OTHER_ID, root_path=str(tmp_path / "missing"))))
    message = (f"{squatter['root_path']} is already the root of project {squatter['name']} ({squatter['id']}), not of the snapshot's "
               f"source ({SOURCE_ID}); import that entry alone from its directory")
    assert (_error(client(["import", "s.json", "--yes"])), _data(client(["projects"]))) == (
        {"type": "ProjectAlreadyExistsError", "message": message}, [squatter])


def test_a_multi_project_snapshot_into_a_non_empty_project_needs_yes(client, tmp_path: Path, root: Path, home, board):
    (tmp_path / "new").mkdir()
    _save(root / "s.json", _v2(_entry(home["id"]), _entry(SOURCE_ID, root_path=str(tmp_path / "new"))))
    assert (_error(client(["import", "s.json"])), _data(client(["projects"]))) == (
        {"type": "ProjectNotEmptyError", "message": _not_empty(home, 2, 1, 1)}, [home])


def test_edges_between_entries_connect_whatever_their_order(client, tmp_path: Path, monkeypatch, outside: Path):
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    blocked = _entry(SOURCE_ID, cards=[_node(C1, blocked_by=[C2])], refs=[{"src_id": C1, "dst_id": C2, "origin": "explicit"}],
                     root_path=str(tmp_path / "a"))
    _save(outside / "s.json", _v2(_entry(OTHER_ID, cards=[_node(C2)], root_path=str(tmp_path / "b")), blocked))
    report = _data(client(["import", "s.json"]))
    monkeypatch.chdir(tmp_path / "a")
    shown = _data(client(["show", C1]))
    assert (report["not_found_edges"], [(blocker["id"], blocker["status"]) for blocker in shown["blockers"]],
            [(ref["id"], ref["origin"]) for ref in shown["refs"]]) == (0, [(C2, "todo")], [(C2, "explicit")])


def test_a_card_id_in_two_entries_is_refused(client, tmp_path: Path, outside: Path):
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    _save(outside / "s.json", _v2(_entry(SOURCE_ID, cards=[_node(C1)], root_path=str(tmp_path / "a")),
                                  _entry(OTHER_ID, cards=[_node(C1)], root_path=str(tmp_path / "b"))))
    assert (_error(client(["import", "s.json"])), _data(client(["projects"]))) == (
        {"type": "ImportFormatError", "message": "snapshot contains duplicate ids"}, [])


def test_with_yes_ids_may_move_between_two_replaced_projects(client, tmp_path: Path, monkeypatch, root: Path, home):
    mine = _card(client, "Home's")
    away = _project(client, tmp_path / "away", monkeypatch)
    theirs = _card(client, "Away's")
    _save(root / "s.json", _v2(_entry(home["id"], cards=[_node(theirs)], root_path=home["root_path"]),
                               _entry(away["id"], cards=[_node(mine)], root_path=away["root_path"])))
    _agreed(client(["import", str(root / "s.json"), "--yes"]))
    away_cards = [card["id"] for card in _data(client(["list"]))]
    monkeypatch.chdir(root)
    assert ([card["id"] for card in _data(client(["list"]))], away_cards) == ([theirs], [mine])


def test_the_two_machine_round_trip(client, tmp_path: Path, monkeypatch, root: Path, home, board):
    _project(client, tmp_path / "away", monkeypatch)
    _card(client, "Away's")
    exported = _data(client(["export", "--all"]))
    snapshot = _save(tmp_path / "all.json", exported)
    other = _store(tmp_path, "other-data")
    monkeypatch.chdir(tmp_path)
    first = other(["import", str(snapshot), "--yes"])
    first_export = _data(other(["export", "--all"]))
    again = _agreed(other(["import", str(snapshot), "--yes"]))
    zero = {"cards": 0, "issues": 0, "documents": 0, "comments": 0}
    assert (first.exit_code, first.stderr, [(line["registered"], line["removed"]) for line in json.loads(first.stdout)["data"]["projects"]],
            _by_project(first_export)) == (0, "", [(True, zero), (True, zero)], _by_project(exported))
    assert ([line["removed"] for line in again["projects"]], _by_project(_data(other(["export", "--all"])))) == (
        [{"cards": 2, "issues": 1, "documents": 1, "comments": 1}, {"cards": 1, "issues": 0, "documents": 0, "comments": 0}],
        _by_project(exported))
```

`_by_project` is a helper with a comprehension, not a branch in a test body.

- [ ] **Step 22: Run them**

Run: `uv run pytest tests/acceptance/test_import.py -q`
Expected: PASS. A failure here points at the wiring (`app.py`) or the service's multi-entry branch; read the message
before changing anything.

- [ ] **Step 23: Run the gates and the advisory review**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `OK: no violations`.

Then, once clean: `git diff --name-only b91558c | uv run xarch review --files-from - --pieces --format json` (skip it if
it refuses with exit 2 for want of a key); for a file it reads as doubtful, read `uv run xarch where <file>` and leave
it or move what does not fit, saying why in one line in the task report.

- [ ] **Step 24: Commit**

```bash
git add unlit tests
git commit -m "feat: import places a multi-project snapshot by record: held roots and missing roots refused, every entry in one transaction"
```

---

## Self-review (planner)

**Spec coverage.**

| Spec | Task |
|---|---|
| Steps 1-3 (read, shape incl. unwrap/format 1/tree/envelope, records with absent keys `[]`) | 1 (shape), 4 (duplicate entries) |
| Step 4 one entry incl. no record (fresh id, `cwd.name`, `str(cwd)`, `Clock.now().isoformat()`) | 1 |
| Step 4 multi-entry (by id, `RootHeld` at once, relative or no folder set aside, `RootsMissing` in order) | 4 |
| Step 5 replacements, replaced set | 2 |
| Step 6 validation over the file (ids across entries, owner not replaced, comments, documents per entry) | 2 |
| Step 7 confirm (two calls, agreed ids) | 2 (application), 3 (command line) |
| Step 8 write (backups, one transaction, wipe, entities then links, rollback, old backups after commit) | 2 |
| Step 9 reindex across entries | 2 (loop over entries), 4 (`test_links_are_rebuilt_across_entries`) |
| Step 10 report (one line per entry, stored record, `removed`, sums, `not_found_edges` over entries) | 2 |
| "The two calls" incl. a second `Occupied` | 3 |
| "The command line": refusal text, stderr lines, prompt, `Aborted`, `invalid input`, `[replaced]` | 3 |
| New refusals `ProjectAlreadyExistsError`, `ProjectRootNotFoundError` | 4 |
| "The command": `FILE` help (1), `--yes` help (3), docstring (4), `_stdin_is_tty` (3) | 1, 3, 4 |
| Domain §1 | 1 (`PlacedEntry`, optional project), 2 (`Replacement`, `ProjectNotEmpty`), 4 (`RootHeld`, `RootsMissing`) |
| Rules §2 | 1, 2, 4 |
| Ports/adapters/fakes §3 | 2 (loader), 4 (folder check) |
| Service §4, contract §5, controller and wiring §6, CLI §7 | 1-4 |
| Tests: unit, integration (table rows Occupied/Held/Rootless and standalone), adapter, rendering, acceptance | each task |

The interim refusal `snapshot has {n} project entries; ...` lives in Tasks 1-3 (the one-entry service cannot place two
entries yet) and is removed in Task 4 with its unit row and acceptance row, as the spec asks ("replaced, not kept").

**Placeholder scan.** No "TBD"/"similar to"; every code step shows the code. The final state of all four tasks was applied to a scratch copy of
the repository while planning: `uv run pytest -q` (3168 passed), `uv run ruff check` and `uv run xarch check --strict`
all clean.

**Type consistency.** `import_target(owner, registered, entry, cwd, fresh, now) -> PlacedEntry` (Task 1) is what
`_placed` calls in Tasks 2 and 4. `BoardLoader.load(placed, replaced)` matches `DbBoardLoader`, `FakeBoardLoader` and
`ImportService._write`. `ImportService`'s arguments grow `clock` (Task 1, before `links`) then `sources` (Task 4, after
`clock`); `helpers.py` and `app.py` change in the same tasks. `Occupied(replacements)`, `Held(recorded, holder)`,
`Rootless(projects)` are matched with those field names in the CLI. `SourceFiles.folder(path: str)` matches the adapter,
the fake (`folders: Iterable[str]`) and `wired(folders=...)`.

**Review Focus.** Five lines above, each pinned by a named test in its owning task.
<!-- task-pipeline: validated -->
