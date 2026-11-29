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
