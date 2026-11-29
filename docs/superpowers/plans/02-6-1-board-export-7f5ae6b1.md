# 02.6.1 board: `export` — spec

Card `7f5ae6b1`, story 6 (Export and import) of phase 02, first subtask. Built on story 5 (documents, tags, references,
links; present at `f1e1cd2`). Parent design: `docs/superpowers/specs/2026-11-28-phase-02-board-design.md` (cited as
*design*, by line). Previous specs cited by name: `02-5-3-board-tags-f66e3f2c.md` (*02.5.3*), `02-5-4-board-explicit-d5e31357.md`
(*02.5.4*). Source ported: `/home/mtts/Code/brd` at `b2635ed`, read-only (cited as `brd:<file>:<line>`).

## Intent

**`unlit export [--all] [--pretty|--human]`** prints `brd`'s snapshot format 2: `{"brd_export": 2, "projects": [entry,
...]}`, one entry per project, each with the project's record, its cards as a tree (no `blockers`), its issues, its
documents with their content, its comments, its tags and its explicit references. Without `--all` it exports only the
current project; with `--all`, every registered project, from any directory. Each exported project's documents are
synced first. The key stays `brd_export` so that `brd` and `unlit` read each other's files (card; design l. 97,
150-152). `--pretty`/`--human` print the data as indented JSON with no envelope (design l. 156).

Out of scope: `unlit import` (02.6.2), the README, help epilog and root help order (story 7). See "Out of scope".

## Inherited constraints

| Constraint | Source |
|---|---|
| Rewrite into the rings, not a copy; `brd`'s tests ported as scenarios | design l. 32-35 |
| Board behaviour is not changed; oddities are ported as they are and listed | design l. 48 |
| Same JSON envelope, field names, `error.type`, exit codes, `--pretty` text; ids and timestamps compared by shape | design l. 17-22 |
| One JSON line on stdout, errors included; `error.type` is `brd`'s class name; exit 0 or 1 | design l. 153-155 |
| `export --pretty` gives indented JSON | design l. 156 |
| Export is format 2: projects, cards, issues, documents with content, comments, tags, explicit references | design l. 97, 150 |
| A command acts on the current project (the deepest registered folder at or above the working directory); blocker and reference targets may be in another project; edges to something forgotten stay as stored | design l. 138-141 |
| `tree`: roots are parentless cards by creation time, children by creation time, derived status | design l. 133-135 |
| Status: `blocked` is derived, never stored | design l. 127-131 |
| Documents: a backup refreshed whenever the source's hash differs on read; states `ok`, `updated`, `missing`, `lost` | design l. 144-147 |
| Use case: one Given/When/Then table over the controller with fakes, a row per `Result` variant; adapters on a real SQLite file; commands: rendering and acceptance tests; `brd`'s CLI tests are the acceptance scenarios | design l. 159-167 |
| The working directory read in `cli/` and passed in | design l. 120-121 |
| No SQL or file access outside `adapters/` and `platform/` | design l. 60-61 |
| Schema unchanged (`refs` PK `(src_id, dst_id, origin)`, `tags` PK `(entity_id, tag)`, `blocked_by` PK `(card_id, blocks_on_id)`) | design l. 113-115; `unlit/platform/sql/tables/` |
| No loosening, no baseline, no edit of `tests/architecture/test_rules.py` or the profile | design l. 57-59; `AGENTS.md` |
| The three gates pass with this subtask alone; it is a vertical slice | design l. 67-71; card |
| No `#` comments in `unlit/` or `tests/`; docstrings state a contract only; no new runtime dependency | design l. 65-66, 72-73; card |
| Do not push, do not run `uv tool install`, do not touch `~/.local` | card |

## Behaviour ported from `brd`

Sources: `brd:src/brd/snapshot.py:18-82`, `brd:src/brd/cli/snapshot.py:14-38,96-115`, `brd:src/brd/core.py:339-377`,
`brd:src/brd/documents.py:181-212`, `brd:src/brd/db.py:530-532,702-706`, `brd:src/brd/output.py:45-49`.

### The snapshot

```json
{"brd_export": 2, "projects": [ENTRY, ...]}
```

Top-level keys exactly `brd_export` (the integer `2`) then `projects`, in that order.

**ENTRY**: keys exactly, in this order: `project`, `cards`, `issues`, `documents`, `comments`, `tags`, `refs`.

- **`project`**: `{"id", "name", "root_path", "created_at"}` in that order, the project's registry record exactly as
  `unlit projects` lists it (`root_path` as stored, not re-resolved) (`brd:tests/test_snapshot.py:67-69`).
- **`cards`**: the project's parentless cards, oldest `created_at` first, each a node; a node's `children` are its child
  cards' nodes, oldest first. A **node** has exactly these keys, in this order: `id`, `title`, `description`,
  `status`, `blocked_by`, `created_at`, `updated_at`, `children` (`brd:core.py:339-361`, `with_blockers=False`).
  `status` is the **derived** status (a stored `todo` reads `blocked` while held back), as `tree` shows it.
  `blocked_by` is the list of the stored blocker ids, ascending, a blocker in another project and an id that is no
  longer an entity (forgotten project) included (`brd:tests/test_snapshot.py:385-404`). **No `blockers`, no `kind`, no
  `parent_id`** key (`brd:tests/test_snapshot.py:309-315`). A card met twice in a stored loop of parents is placed once,
  as `tree` does (`card_trees`).
- **`issues`**: each of the project's issues as `{"id", "title", "body", "status", "close_reason", "created_at",
  "updated_at"}` in that order (every stored field, `null` where unset), oldest `created_at` first, then in the order
  stored (`brd:snapshot.py:41`).
- **`documents`**: each of the project's documents as `{"id", "title", "source_path", "content", "content_hash",
  "created_at", "updated_at"}` in that order (no `stem`, `state`, `tags`, `refs`), by `created_at`, then `source_path`.
  The values are those stored **after** the sync below (an advanced source has its new `content_hash` and
  `updated_at`). `content` is the source's text; the backup's text when the source file (or the whole project root) is
  gone; `null` when both are (`brd:snapshot.py:42-53`, `brd:tests/test_snapshot.py:372-382`).
- **`comments`**: every comment on an entity the project owns, `{"id", "entity_id", "author", "body", "created_at"}` in
  that order, by `created_at`, then in the order stored (rowid, not id: `brd:tests/test_project_scope.py:954-962`).
- **`tags`**: every `{"entity_id", "tag"}` of an entity the project owns, ordered by `entity_id`, then `tag`
  (`brd:tests/test_project_scope.py:968`).
- **`refs`**: every reference **whose source** the project owns and whose origin is `explicit`, as `{"src_id",
  "dst_id", "origin"}` (`origin` always `"explicit"`), ordered by `src_id`, then `dst_id`. A target in another project,
  or an id that is no entity, stays (`brd:tests/test_project_scope.py:988-996`). `link` references (from `[[...]]`
  links) are never exported (`brd:tests/test_cli_leak_guard.py:108-109`).

Nothing of another project appears in an entry, except as the target of a `blocked_by` id or a `refs` `dst_id`
(`brd:tests/test_snapshot.py:406-416`). An empty project's entry has the project and six empty lists
(`brd:tests/test_snapshot.py:77-81`).

### Syncing before export

For each exported project, in order, **before** its entry is read: every document of that project is synced as `doc
list` syncs it (02.5.1: the backup refreshed and, if the hash differs, the new hash and `updated_at` stored and the
document's links reindexed), then the entry is read. Only the exported projects' documents are synced: a plain
`export` never syncs another project's documents (`brd:tests/test_project_scope.py:731-739`). With `--all`, every
registered project is synced, one after the other. A project whose root folder is gone still exports, its documents
read from their backups (state `missing`), and its stored hashes stay as they were (`brd:documents.py:189-192`). A
stored `source_path` that resolves outside its project's root (a symlink) refuses the whole export with
`PathOutsideProjectError`, `{path} is outside the project root {root}` (`brd:documents.py:175-179`).

### Which projects

- **Without `--all`**: the current project of `Path.cwd().resolve()`, the only entry. None →
  `ProjectNotFoundError`, ``no registered project at or above {start}; run `unlit init` there``, exit 1
  (`brd:tests/test_snapshot.py:363`). Works from a subfolder of the root (`brd:tests/test_cli_leak_guard.py:152`).
- **With `--all`**: every registered project, ordered by `created_at` (as `unlit projects` lists them), each an
  entry. The working directory is never resolved: the same output from inside any project or outside every project
  (`brd:tests/test_snapshot.py:324-363`); no projects → `{"brd_export": 2, "projects": []}`
  (`brd:tests/test_snapshot.py:366-369`). Each entry of `--all` equals that project's plain `export` entry.

### Output

- **JSON (default)**: one line, `{"ok": true, "data": SNAPSHOT}`, as `json.dumps` with its defaults (non-ASCII
  escaped, `", "`/`": "` separators) — exactly `unlit/cli/terminal.py`'s `render(data, pretty=False)`.
- **`--pretty` / `--human`**: `json.dumps(SNAPSHOT, indent=2)` (defaults otherwise: non-ASCII escaped), then a newline;
  **no envelope**; the same in both modes of `--all`; it starts `{\n  ` and parses back to the JSON mode's `data`
  (`brd:tests/test_snapshot.py:419-425`). An empty `projects` list prints `"projects": []` inside the object (not an
  empty line).
- **Refusals**: as every board command, `{"ok": false, "error": {"type", "message"}}` on one line, or with
  `--pretty` the line `Error ({type}): {message}`; exit 1.

### The command

Top-level `export`, registered like `projects`' commands (a `register(cli)` function). Options in this order:

| option | default | help |
|---|---|---|
| `--all` | off | `Export every registered project, not just the current one; works from any directory.` |
| `--pretty` / `--human` | off | `Human-readable output.` |

Docstring (the command help): `Print a JSON snapshot: a list of project entries, each with its cards, issues,
documents, comments, tags and refs. Only the current project unless --all.` (`brd:cli/snapshot.py:106-107`). `export
--help` exits 0 and mentions `--all` and `every registered project` (`brd:tests/test_snapshot.py:428-435`). An
unknown option or a positional argument is a Typer usage error, exit 2, no envelope, controller not called.

## Required outcome

Run `uv run xarch where <path>` before creating each file (checked during spec writing for the service, the command
and the acceptance file). Names are the spec's; the planner may refine them within `docs/project/architecture.md`
§8.8 (a `Result` variant is one word, unions `<Verb><Noun>Result`, no reuse of a taken variant: the names in
`unlit/modules/board/contract/results.py`, `Added` … `Reflexive`, are taken; `Exported` is free).

### 1. Domain — `unlit/modules/board/domain/published.py`

New frozen dataclasses, docstrings stating what they carry (no logic):

- `ProjectRecord(id: str, name: str, root_path: str, created_at: str)`: a registered project as the registry stores
  it. (A trial during spec writing showed `xarch check --strict` reports no `no-twins` finding for it beside
  `projects`' `Project`.)
- `EntityTag(entity_id: str, tag: str)`: one stored tag row.
- `StoredRef(src_id: str, dst_id: str, origin: str)`: one stored reference row.
- `ProjectSnapshot(project: ProjectRecord, cards: tuple[CardTree, ...], issues: tuple[Issue, ...], documents:
  tuple[DocumentDetail, ...], comments: tuple[Comment, ...], tags: tuple[EntityTag, ...], refs: tuple[StoredRef,
  ...])`: one project's entry, each tuple in the order above.

All re-exported by `contract/__init__.py`. Unit tests in `tests/modules/board/domain/test_published.py` as its
existing rows do (construction, equality, frozen).

### 2. Ports, adapters, fakes

| Port (file) | New method, contract | Adapter | Fake |
|---|---|---|---|
| `CurrentProject` (`application/ports/current_project.py`) | `registered() -> tuple[ProjectRecord, ...]`: every registered project, oldest `created_at` first, as stored; `()` when none. Reads only. | `ProjectsCurrentProject.registered`: `list_projects(ListProjects())` → `Listed(projects)` mapped field for field | `FakeCurrentProject(owner, roots, registered: Sequence[ProjectRecord] = ())` |
| `CommentRepo` (`comment_repo.py`) | `in_project(project_id) -> tuple[Comment, ...]`: the comments on every entity the project owns, `created_at` ascending, then in the order stored; `()` when none. Reads only. | `DbCommentRepo`: `JOIN entities ON entities.id = comments.entity_id AND entities.project_id = ? ORDER BY comments.created_at, comments.rowid` | `FakeCommentRepo` reads ownership from a `FakeCardRepo` (constructor gains it, as `FakeTagRepo`); stored order = seed then add order |
| `TagRepo` (`tag_repo.py`) | `in_project(project_id) -> tuple[EntityTag, ...]`: every tag row of an entity the project owns, by `entity_id`, then `tag`; `()` when none. Reads only. | `DbTagRepo`: the join above, `ORDER BY tags.entity_id, tags.tag` | `FakeTagRepo` (already holds the card repo) |
| `RefRepo` (`ref_repo.py`) | `explicit_from(project_id) -> tuple[StoredRef, ...]`: every `explicit` reference whose source the project owns, any target kept, by `src_id`, then `dst_id`; `()` when none. Reads only. | `DbRefRepo`: `JOIN entities ON entities.id = refs.src_id AND entities.project_id = ? WHERE refs.origin = 'explicit' ORDER BY refs.src_id, refs.dst_id` | `FakeRefRepo` (already holds the card repo) |

Adapters keep the read style of their files (`connect()`, plain `SELECT`, no transaction for reads). Every changed
`FakeCommentRepo` construction (`tests/modules/board/application/helpers.py`, any other test) is updated.

### 3. Service — `unlit/modules/board/application/services/snapshot_service.py` (new)

`SnapshotService(current: CurrentProject, cards: CardRepo, issues: IssueRepo, comments: CommentRepo, tags: TagRepo,
refs: RefRepo, documents: DocumentService)` with `export(cwd: Path, everything: bool) -> tuple[ProjectSnapshot, ...]`:

1. `everything` → `current.registered()`; else `owner = required_project(str(cwd), current.at(cwd))` (raises
   `NoCurrentProject`) and the one record of `registered()` whose id is `owner.id`.
2. For each record, in order: `documents.sync_all(Owner(record.id, record.name))` first (may raise
   `PathOutsideProject`), then `card_trees(None, cards.in_project(id, None, None), cards.graph())`,
   `issues.in_project(id, None)`, `comments.in_project(id)`, `tags.in_project(id)`, `refs.explicit_from(id)`; the
   synced details are the snapshot's documents.

Integration tier at `tests/modules/board/application/services/test_snapshot_service.py` only if `xarch` asks for it;
the use-case table below reaches it through the controller.

### 4. Contract — `unlit/modules/board/contract/`

- `commands.py`: `ExportBoard(cwd: Path, everything: bool)`.
- `results.py`: `Exported(snapshots: tuple[ProjectSnapshot, ...])`; `ExportBoardResult = Exported | Outside | Escaped`
  (`Outside`, `Escaped` reused with their meanings).
- `__init__.py`: the new names in the imports and `__all__`.

### 5. Controller — `unlit/modules/board/application/controller.py`

`BoardController.__init__` gains the `SnapshotService` (constructors: `unlit/bootstrap/app.py:~75`,
`tests/modules/board/application/helpers.py`); new `export(cmd: ExportBoard) -> ExportBoardResult`:
`NoCurrentProject` → `Outside(error.start)`, `PathOutsideProject` → `Escaped(error.path, error.root)`, otherwise
`Exported(snapshots)`.

### 6. CLI — `unlit/cli/commands/snapshot.py` (new); wiring

- `export(ctx, everything: bool = --all, pretty: bool = --pretty/--human)`, sending `ExportBoard(Path.cwd().resolve(),
  everything)`; `match` on every variant: `Exported` → the snapshot dict above, then `render(data, pretty=False)` or,
  with `pretty`, `render(json.dumps(data, indent=2), pretty=True)` (or an equivalent single `typer.echo`); `Outside` →
  `outside(start, pretty=...)`; `Escaped` → `escaped(path, root, pretty=...)` (both from `cli/commands/board.py`).
- The node, issue, document, comment, tag and ref dicts are built in this file in the key orders above; the card
  node's `blocked_by` is `[b.id for b in tree.blockers]`. `board.py`'s `_tree` is **not** reused (its nodes carry
  `blockers`).
- `register(cli)` adds the command as `export`; called in `unlit/bootstrap/app.py` after `board_commands.register(cli)`
  and in `tests/cli/conftest.py` the same way.

No change to the schema, migrations, `terminal.py`, `main.py`, the profile, the guard test.

## Tests

Conventions as 02.5.3 (`pytest.mark.parametrize` with `pytest.param(..., id=...)`, `brd` origins in ids, no branches
in a test body, literal ids, builders `HOME`, `AWAY`, `ROOT`, `AWAY_ROOT`; `helpers.wired(...)` when a test reads the
fakes after the call). `builders.py` gains `HOME_RECORD`/`AWAY_RECORD` (`ProjectRecord`s of `HOME`/`AWAY`, roots
`ROOT`/`AWAY_ROOT`, `HOME` older), and `wired` a `registered` parameter defaulting to them.

**unit — `tests/modules/board/domain/test_published.py` (extended).** Reason: the new published records are domain
classes (unit tier by `xarch where`). Rows for `ProjectRecord`, `EntityTag`, `StoredRef`, `ProjectSnapshot`.

**integration — `tests/modules/board/application/test_export_board.py` (new).** Reason: the use case's `Result` table
through the controller with fakes (design l. 162-163); the file name follows the union (`scenario-coverage`). Module
docstring `Use case: export ...`. One table:

| id | given | when | then |
|---|---|---|---|
| one entry of the current project (`brd:test_snapshot.py:62`) | `HOME` with a card, a child, an issue, a document tagged `design`, a comment, an explicit ref | `ExportBoard(ROOT, False)` | `Exported((ProjectSnapshot(HOME_RECORD, ...),))` with each tuple as seeded |
| empty project (`:77`) | nothing | `(ROOT, False)` | `Exported((ProjectSnapshot(HOME_RECORD, (), (), (), (), (), ()),))` |
| every project, by creation (`:324`) | a card in each | `(ROOT, True)` | two snapshots, `HOME_RECORD` then `AWAY_RECORD`, each with only its own card |
| every project from outside (`:354`) | `current=None` | `(ROOT, True)` | both snapshots |
| no projects (`:366`) | `registered=()`, `current=None` | `(ROOT, True)` | `Exported(())` |
| outside every project (`:363`) | `current=None` | `(ROOT, False)` | `Outside("/r/home")` |
| a source escaping the root (`brd:documents.py:175-179`) | a `HOME` document whose source is linked outside `ROOT` | `(ROOT, False)` | `Escaped(...)` |

Beside it, standalone tests on `wired()`'s fakes:
- derived status and blockers: a `todo` child blocked by an open issue is in the tree with status `blocked` and that
  blocker; a card blocked by an `AWAY` card and by an id that is no entity keeps both, ascending
  (`brd:test_snapshot.py:385-404`);
- scoping (`brd:test_project_scope.py:467,731,950-996`): only `HOME`'s cards, issues, documents, comments (by
  `created_at` then stored order, a later-stored earlier id second), tags (by entity, then tag), explicit refs (a ref
  to an `AWAY` issue kept; a `link` ref left out; `AWAY`'s ref to a `HOME` card absent);
- sync first (`brd:test_project_scope.py:731-739`): a `HOME` source edited since its hash → the snapshot's document
  has the new hash, the clock's `updated_at`, the new content, and the backup is rewritten; an edited `AWAY` source
  untouched by a plain export, synced by `--all`;
- a missing root (`brd:test_snapshot.py:372-382`): a document with no source and a backup → content is the backup's
  text, the stored hash unchanged; with neither → content `None`.

**unit (adapter) — `test_db_comment_repo.py`, `test_db_tag_repo.py`, `test_db_ref_repo.py`,
`test_projects_current_project.py` (extended, `tests/modules/board/adapters/`).** Reason: the new SQL on a real SQLite
file and the projects mapping (design l. 164). `in_project` of comments: only the project's entities' comments, by
`created_at`, ties in insertion order not id order, `()` when none; of tags: only the project's, by entity then tag;
`explicit_from`: only `explicit`, only sources the project owns, a target of another project and an id that is no
entity kept, by `src_id` then `dst_id`; `registered`: every project in creation order with all four fields, `()`
with an empty registry.

**rendering — `tests/cli/commands/test_snapshot.py` (new).** Reason: what each `ExportBoardResult` variant shows, with
`Mock(spec=BoardController)`, output only (`docs/project/testing.md`).
- `Exported` of one full snapshot, JSON: the exact one-line envelope string, every key order above (top level, entry,
  project, node — no `blockers` —, issue, document, comment, tag, ref), a nested child node, `blocked_by` ids.
- The same with `--pretty` and with `--human`: exactly `json.dumps(data, indent=2) + "\n"`, no envelope.
- `Exported(())`: JSON `{"ok": true, "data": {"brd_export": 2, "projects": []}}`; pretty the indented object.
- A title with non-ASCII text (`é`) is printed escaped, as the six ASCII characters `\u00e9`, in both modes.
- `Outside` and `Escaped`: type and exact message, JSON and pretty.
- Sent commands: `export` → `ExportBoard(cwd, False)`; `export --all` → `ExportBoard(cwd, True)`. Usage errors,
  controller not called: `export extra`, `export --bogus`.
- Help: `export --help` exit 0, shows the docstring, `--all` with its help (`every registered project`), `--pretty`.

**acceptance — `tests/acceptance/test_export.py` (new).** Reason: the command end to end through the real wiring
(design l. 165-167); each asserts the exit code and the parsed output. Helpers redefined per file as in
`tests/acceptance/test_tags.py`.
- shape (`brd:test_snapshot.py:62-74`, populated as `:18-26`: a card with description `see [[notes]]`, a child,
  `docs/notes.md` holding `# Notes\nabout [[<card>]]` added with `--tag design`, an issue with `--ref <doc>` and
  `--blocks <child>`, a comment by `claude`): top keys, `brd_export == 2`, entry keys, `project` equals the one entry
  of `unlit projects`, root cards `[card]`, document content starts `# Notes`, tags `[{"entity_id": doc, "tag":
  "design"}]`, refs non-empty and all `explicit`; the child node has `blocked_by == [issue]` and no node has
  `blockers` (`:309-315`).
- empty project (`:77-81`).
- `--all` (`:324-351`, the import half left to 02.6.2): two projects; from inside each and from outside every project
  the same snapshot; entries in `unlit projects` order and each equal to its plain `export` entry; plain `export`
  still the current one only; plain `export` outside → `ProjectNotFoundError`, exit 1 (`:354-363`).
- no projects (`:366-369`): `{"brd_export": 2, "projects": []}`.
- missing root (`:372-382`): the second project's folder removed → its entry's document content is the backup text.
- cross-project and not-found edges (`:385-416`): blockers and refs to another project's card/issue and to a forgotten
  project's card kept; the other project's entry has none of them and no text of the first project's ids.
- scope (`brd:test_cli.py:1190,1235`, `brd:test_cli_leak_guard.py:96-110,152`): with a second project holding its own
  card, issue, document, comment, tag and ref, `export` from the root and from `sub/deeper`, JSON and `--pretty`,
  holds only the current project's; a `[[notes]]` link ref is not exported while `show` lists it.
- sync (`brd:test_project_scope.py:731-739`): an edited source → `content_hash`/`updated_at` advanced in the export,
  the other project's edited document not synced by plain `export`.
- `--pretty` (`:419-425`): for `export` and `export --all`, the text starts `{\n  ` and parses to the JSON `data`;
  `--human` the same; a refusal `Error (ProjectNotFoundError): no registered project at or above ...`.
- help (`:428-435`): `export --help` exit 0, folded text contains `--all` and `every registered project`.

### Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all clean with this change alone.

## Error paths

| Condition | Required behaviour |
|---|---|
| plain `export` outside every registered root | `ProjectNotFoundError`, ``no registered project at or above {start}; run `unlit init` there``, exit 1, nothing synced |
| `--all` outside every root | succeeds; never a `ProjectNotFoundError` |
| `--all` with no registered project | `{"brd_export": 2, "projects": []}`, exit 0 |
| an exported project's root folder is gone | its entry exports, documents from their backups (`null` content when no backup), hashes unchanged |
| a stored document path resolves outside its root | `PathOutsideProjectError`, `{path} is outside the project root {root}`, exit 1, no snapshot printed |
| a blocker or ref target in another project, or forgotten | kept in `blocked_by` / `refs` |
| any refusal with `--pretty` | `Error ({type}): {message}`, exit 1 |
| an extra argument or unknown option | Typer usage error, exit 2, no envelope |

## Decisions recorded

- **Export syncs documents, so it writes**: a backup, a hash, `updated_at` and link references may change, as `brd`
  (`brd:snapshot.py:37`). Export is not read-only.
- **`--pretty` is indented JSON without the envelope**, unlike every other board command's text rendering
  (design l. 156, 197-199).
- **Project order is the registry's `created_at`**, the same order `unlit projects` lists.
- **One port method lists the registry** (`CurrentProject.registered`); a plain export picks the current record from
  it by id, so the record and the `--all` entry cannot differ.
- **`blocked_by` ascending**: `brd` reads it with no `ORDER BY` (`brd:db.py:702-706`) and SQLite answers it in the
  primary key's order, ascending; `unlit`'s graph gives it ascending.
- **A failure in one project's sync with `--all` aborts the whole export** (no partial snapshot), as `brd`.

## Not ported, with the reason

- Round-trip, re-import and import-refusal scenarios of `brd:tests/test_snapshot.py` (`:84-306`, the trailing import
  half of `:346-351`, `:438` onward): they need `unlit import`, subtask 02.6.2.
- `brd:tests/test_project_scope.py:462-466`'s `_export` helper calls `snapshot.export_project` with a replaced root;
  here the same scenarios run through the controller with the fake's roots.

## Out of scope

- `unlit import FILE [--yes]`, format 1, bare tree lists, envelopes as input, `ImportFormatError` and the other import
  errors (02.6.2); `prompt`, the help epilog, the README's board section and the order of the root help's commands
  (story 7).
- Any change to other commands' output; `tree`'s nodes; `terminal.py`, `main.py`, migrations, the schema, the profile,
  `tests/architecture/test_rules.py`, CI; `uv tool install`, `~/.local`, the `brd` repository.

## For the planner

One task fits, since every piece is reached only through the one command and xarch refuses a port method or fake no
test names: the published records, the four port methods with adapters, fakes and adapter tests, `SnapshotService`,
`ExportBoard`/`Exported`/`ExportBoardResult`, the controller method and constructor change, `cli/commands/snapshot.py`
and its wiring, and the use-case, rendering and acceptance tests. If split, split by port (each port method with its
adapter test) before the use case, keeping every new name reached by a test in the task that adds it (`dead-code`).
Lines up to 140; no `#` comments; `xarch where` before each new file. Review Focus should weigh: key order in every
dict (compared as strings, not as parsed dicts); `--pretty` with `--all` and no projects; non-ASCII text escaped in
both modes; a forgotten project's ids kept in `blocked_by`/`refs`; comments with equal `created_at` ordered by store
order not id; `--all` never resolving the working directory.

---

# 02.6.1 board: `export` — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add `unlit export [--all] [--pretty|--human]`, printing `brd`'s snapshot format 2 (`{"brd_export": 2, "projects": [...]}`) of the current project, or of every registered project, each project's documents synced first.

**Architecture:** Four frozen domain records (`ProjectRecord`, `EntityTag`, `StoredRef`, `ProjectSnapshot`) carry one project's entry. Four new read-only port methods (`CurrentProject.registered`, `CommentRepo.in_project`, `TagRepo.in_project`, `RefRepo.explicit_from`), each with its SQLite/projects adapter and its fake, feed a new `SnapshotService`, which picks the projects, runs `DocumentService.sync_all` for each, then reads the card trees (`card_trees`), issues, comments, tags and explicit refs. `BoardController.export` maps `NoCurrentProject`/`PathOutsideProject` to the reused `Outside`/`Escaped` variants and success to the new `Exported`. `unlit/cli/commands/snapshot.py` turns the snapshots into `brd`'s dicts, in its key orders, and prints the envelope line or, with `--pretty`, the indented JSON with no envelope.

**Tech Stack:** Python 3.13, Typer, SQLite (`unlit.platform.sql.client.SqliteClient`), pytest, ruff, `xarch`.

**Spec:** `docs/superpowers/specs/02-6-1-board-export-7f5ae6b1.md` (prepended above).

## Global Constraints

- Gates, all clean after **every** task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Run `uv run xarch where <path>` before creating each new file (the planner ran it for `snapshot_service.py`, `cli/commands/snapshot.py`, `test_export_board.py`, `tests/cli/commands/test_snapshot.py`, `tests/acceptance/test_export.py`: each sits in the part and tier this plan names). Services, controller, adapters, logic and domain never call `.resolve()`, `.absolute()`, `Path.cwd`; only `cli/` does.
- Where a step creates a file or edits an import list, run `uv run ruff check --fix` to settle import order and wrapping (isort) before the gates.
- No `#` comments in `unlit/` or `tests/`. Docstrings state a contract only. No new runtime dependency. Lines at most 140 characters.
- No change to the schema, migrations, `unlit/cli/terminal.py`, `unlit/bootstrap/main.py`, the profile, `tests/architecture/test_rules.py`, CI. No loosening, no baseline. Do not push, do not run `uv tool install`, do not touch `~/.local`, do not touch `/home/mtts/Code/brd`. Never use `pkill`/`killall`; stop a stuck run with `timeout`.
- `brd`'s error class names (`ProjectNotFoundError`, `PathOutsideProjectError`) appear only in `cli/`. `cli/` imports `contract/`, never `domain/`.
- Exact messages: `no registered project at or above {start}; run `unlit init` there` (through `outside`), `{path} is outside the project root {root}` (through `escaped`), both already in `unlit/cli/commands/board.py`.
- Snapshot: top keys `brd_export` (integer `2`), `projects`. Entry keys `project`, `cards`, `issues`, `documents`, `comments`, `tags`, `refs`. `project`: `id`, `name`, `root_path`, `created_at`. Node: `id`, `title`, `description`, `status`, `blocked_by`, `created_at`, `updated_at`, `children` (no `blockers`, `kind`, `parent_id`). Issue: `id`, `title`, `body`, `status`, `close_reason`, `created_at`, `updated_at`. Document: `id`, `title`, `source_path`, `content`, `content_hash`, `created_at`, `updated_at`. Comment: `id`, `entity_id`, `author`, `body`, `created_at`. Tag: `entity_id`, `tag`. Ref: `src_id`, `dst_id`, `origin`.
- JSON mode: one line, `json.dumps({"ok": True, "data": SNAPSHOT})` (defaults: non-ASCII escaped). `--pretty`/`--human`: `json.dumps(SNAPSHOT, indent=2)` then a newline, no envelope. Refusals: the one-line error envelope, or with `--pretty` `Error ({type}): {message}`; exit 1.
- Help texts, verbatim. Docstring: `Print a JSON snapshot: a list of project entries, each with its cards, issues, documents, comments, tags and refs. Only the current project unless --all.` `--all`: `Export every registered project, not just the current one; works from any directory.` `--pretty`/`--human`: `Human-readable output.` Options in that order.
- A use-case table is `pytest.mark.parametrize("given, when, then", [pytest.param(..., id="...")])`; each row's `then` is a `Result` variant call. `brd` origins go in ids; no branches (no `if`, no `for` statement) in a test body; literal ids.
- `Result` variant names taken (do not reuse): every name in `unlit/modules/board/contract/results.py`. New: `Exported`. New union: `ExportBoardResult = Exported | Outside | Escaped`.

## Review Focus

1. **Key order of every dict** (top level, entry, project, node, issue, document, comment, tag, ref) — a parsed-dict comparison would not catch a swap. Pinned in Task 2 by `test_an_export_is_one_line_of_the_envelope_with_every_key_in_brds_order` and `test_a_pretty_export_is_the_snapshot_indented_with_no_envelope`, which compare the output **as a string** to `json.dumps` of a literal written in `brd`'s order; and by the acceptance `test_export_is_format_2_with_the_current_projects_entry_in_brds_shape` (`list(...)` of each object).
2. **`export --all --pretty` with no registered project** must print the indented object `{\n  "brd_export": 2,\n  "projects": []\n}`, not an empty line (as `render` would for `[]`). Pinned in Task 2 by the rendering `test_a_pretty_export_of_no_projects_is_the_indented_object` and the acceptance `test_export_all_with_no_project_is_an_empty_list_in_both_modes`.
3. **Non-ASCII text** (a title `café`) is printed escaped, as the six ASCII characters `\u00e9` after `caf`, in both modes. Pinned in Task 2 by `test_non_ascii_text_is_printed_escaped`.
4. **A forgotten project's ids stay in `blocked_by` and `refs`**, and nothing of the source project leaks into another entry. Pinned in Task 1 (`test_a_tree_keeps_a_blocker_of_another_project_and_one_that_is_no_entity_ascending`, adapter `test_explicit_from_answers_the_explicit_rows_whose_source_the_project_owns_by_source_then_target`) and Task 2 (acceptance `test_blockers_and_refs_to_another_or_a_forgotten_project_are_kept_by_their_source_only`).
5. **Comments with equal `created_at`** come in the order stored (rowid), not by id. Pinned in Task 1 by the adapter `test_in_project_answers_the_projects_comments_oldest_first_then_in_the_order_stored` (a later-stored, smaller id second) and the use-case `test_an_entry_holds_only_what_its_project_owns`.

---

## File map

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/board/domain/published.py` | 1 | `ProjectRecord`, `EntityTag`, `StoredRef`, `ProjectSnapshot` |
| `unlit/modules/board/application/ports/current_project.py` | 1 | `registered()` |
| `unlit/modules/board/application/ports/comment_repo.py` | 1 | `in_project(project_id)` |
| `unlit/modules/board/application/ports/tag_repo.py` | 1 | `in_project(project_id)` |
| `unlit/modules/board/application/ports/ref_repo.py` | 1 | `explicit_from(project_id)` |
| `unlit/modules/board/adapters/projects_current_project.py` | 1 | `registered()` from `list_projects` |
| `unlit/modules/board/adapters/db_comment_repo.py`, `db_tag_repo.py`, `db_ref_repo.py` | 1 | the three `SELECT ... JOIN entities` reads |
| `unlit/modules/board/application/services/snapshot_service.py` (new) | 1 | `SnapshotService.export` |
| `unlit/modules/board/contract/commands.py`, `results.py`, `__init__.py` | 1 | `ExportBoard`, `Exported`, `ExportBoardResult`, the four records re-exported |
| `unlit/modules/board/application/controller.py` | 1 | constructor gains the `SnapshotService`; `export` |
| `unlit/bootstrap/app.py` | 1, 2 | the service wired (1); `snapshot_commands.register(cli)` (2) |
| `tests/fakes/fake_current_project.py`, `fake_comment_repo.py`, `fake_tag_repo.py`, `fake_ref_repo.py` | 1 | the four fake methods; `FakeCommentRepo(cards, comments)` |
| `tests/modules/board/builders.py` | 1 | `HOME_RECORD`, `AWAY_RECORD` |
| `tests/modules/board/application/helpers.py` | 1 | `wired(registered=...)`, the service wired |
| `tests/modules/board/domain/test_published.py` | 1 | field lists of the four records |
| `tests/modules/board/adapters/test_projects_current_project.py`, `test_db_comment_repo.py`, `test_db_tag_repo.py`, `test_db_ref_repo.py` | 1 | the new reads |
| `tests/modules/board/application/test_export_board.py` (new) | 1 | the `ExportBoardResult` table and the standalone scenarios |
| `unlit/cli/commands/snapshot.py` (new) | 2 | the `export` command and its dicts |
| `tests/cli/conftest.py` | 2 | `snapshot_commands.register(cli)` |
| `tests/cli/commands/test_snapshot.py` (new) | 2 | rendering |
| `tests/acceptance/test_export.py` (new) | 2 | end to end |

---

### Task 1: The export use case in the board module — records, four port reads, `SnapshotService`, `BoardController.export`

**Files:**
- Modify: `unlit/modules/board/domain/published.py` (append after `TagCount`, the file's end)
- Modify: `unlit/modules/board/application/ports/current_project.py`, `comment_repo.py`, `tag_repo.py`, `ref_repo.py`
- Modify: `unlit/modules/board/adapters/projects_current_project.py`, `db_comment_repo.py`, `db_tag_repo.py`, `db_ref_repo.py`
- Create: `unlit/modules/board/application/services/snapshot_service.py`
- Modify: `unlit/modules/board/contract/commands.py` (append), `results.py` (import line 3; `Exported` after `Reflexive`; union at the end), `__init__.py`
- Modify: `unlit/modules/board/application/controller.py` (imports; `__init__` lines 162-169; `export` appended)
- Modify: `unlit/bootstrap/app.py` (imports; line 77 of `build_app`)
- Modify: `tests/fakes/fake_current_project.py`, `tests/fakes/fake_comment_repo.py`, `tests/fakes/fake_tag_repo.py`, `tests/fakes/fake_ref_repo.py`
- Modify: `tests/modules/board/builders.py`, `tests/modules/board/application/helpers.py`
- Test: `tests/modules/board/domain/test_published.py`, `tests/modules/board/adapters/test_projects_current_project.py`, `tests/modules/board/adapters/test_db_comment_repo.py`, `tests/modules/board/adapters/test_db_tag_repo.py`, `tests/modules/board/adapters/test_db_ref_repo.py`, `tests/modules/board/application/test_export_board.py` (new)

**Interfaces:**
- Consumes (existing): `card_trees(root_id: str | None, cards: Sequence[Card], graph: Mapping[str, Node]) -> tuple[CardTree, ...]` (`application/logic/card_trees.py`); `required_project(start: str, found: Owner | None) -> Owner`; `DocumentService.sync_all(owner: Owner) -> tuple[DocumentDetail, ...]` (raises `PathOutsideProject`); `CardRepo.in_project(project_id, None, None)`, `CardRepo.graph()`; `IssueRepo.in_project(project_id, None)`; `CurrentProject.at(cwd)`.
- Produces:
  - `ProjectRecord(id: str, name: str, root_path: str, created_at: str)`, `EntityTag(entity_id: str, tag: str)`, `StoredRef(src_id: str, dst_id: str, origin: str)`, `ProjectSnapshot(project: ProjectRecord, cards: tuple[CardTree, ...], issues: tuple[Issue, ...], documents: tuple[DocumentDetail, ...], comments: tuple[Comment, ...], tags: tuple[EntityTag, ...], refs: tuple[StoredRef, ...])` — all frozen, all re-exported by `unlit.modules.board.contract`.
  - `CurrentProject.registered() -> tuple[ProjectRecord, ...]`; `CommentRepo.in_project(project_id: str) -> tuple[Comment, ...]`; `TagRepo.in_project(project_id: str) -> tuple[EntityTag, ...]`; `RefRepo.explicit_from(project_id: str) -> tuple[StoredRef, ...]`.
  - `SnapshotService(current, cards, issues, comments, tags, refs, documents)`, `.export(cwd: Path, everything: bool) -> tuple[ProjectSnapshot, ...]`.
  - `ExportBoard(cwd: Path, everything: bool)`; `Exported(snapshots: tuple[ProjectSnapshot, ...])`; `ExportBoardResult = Exported | Outside | Escaped`.
  - `BoardController(service, issues, comments, documents, tags, refs, snapshots)`; `BoardController.export(cmd: ExportBoard) -> ExportBoardResult`.
  - Test side: `FakeCurrentProject(owner, roots={}, registered=())`, `FakeCommentRepo(cards: FakeCardRepo, comments=())`; builders `HOME_RECORD`, `AWAY_RECORD`; `wired(..., registered=(HOME_RECORD, AWAY_RECORD))`.

- [ ] **Step 1: Write the failing domain tests**

In `tests/modules/board/domain/test_published.py`, add `EntityTag`, `ProjectRecord`, `ProjectSnapshot`, `StoredRef` to the `from unlit.modules.board.domain.published import (...)` list (keep it sorted), and append:

```python
def test_a_project_record_is_the_registry_row_in_this_order():
    assert [field.name for field in fields(ProjectRecord)] == ["id", "name", "root_path", "created_at"]


def test_an_entity_tag_is_an_entity_id_and_a_tag():
    assert [field.name for field in fields(EntityTag)] == ["entity_id", "tag"]


def test_a_stored_ref_is_a_source_a_target_and_an_origin():
    assert [field.name for field in fields(StoredRef)] == ["src_id", "dst_id", "origin"]


def test_a_project_snapshot_is_the_project_then_its_six_lists_in_the_export_order():
    names = [field.name for field in fields(ProjectSnapshot)]
    assert names == ["project", "cards", "issues", "documents", "comments", "tags", "refs"]


def test_the_export_records_are_frozen_and_equal_by_value():
    record = ProjectRecord("p", "n", "/r", "s")
    snapshot = ProjectSnapshot(record, (), (), (), (), (EntityTag("d", "t"),), (StoredRef("a", "b", "explicit"),))
    with pytest.raises(FrozenInstanceError):
        snapshot.tags = ()
    assert snapshot == ProjectSnapshot(ProjectRecord("p", "n", "/r", "s"), (), (), (), (), (EntityTag("d", "t"),),
                                       (StoredRef("a", "b", "explicit"),))
```

and change the first import line to `from dataclasses import FrozenInstanceError, fields`, adding `import pytest` below it (blank line between stdlib and third party; `ruff check --fix` settles it).

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/modules/board/domain/test_published.py -q`
Expected: collection error, `ImportError: cannot import name 'EntityTag'`.

- [ ] **Step 3: Add the four records**

Append to `unlit/modules/board/domain/published.py`:

```python


@dataclass(frozen=True)
class ProjectRecord:
    """A registered project as the registry stores it: its fields, in this order, are the keys `projects` shows;
    `root_path` as stored, not made real."""

    id: str
    name: str
    root_path: str
    created_at: str


@dataclass(frozen=True)
class EntityTag:
    """One stored tag: the id of the entity holding it, and the tag."""

    entity_id: str
    tag: str


@dataclass(frozen=True)
class StoredRef:
    """One stored reference: its source's id, its target's id, of any project or of none, and its origin, `explicit`
    or `link`."""

    src_id: str
    dst_id: str
    origin: str


@dataclass(frozen=True)
class ProjectSnapshot:
    """One project's entry of an export: the project as registered, the trees of its cards, its issues, its documents
    as stored once synced, then the comments, the tags and the `explicit` references of the entities it owns, each in
    the order the export lists them."""

    project: ProjectRecord
    cards: tuple[CardTree, ...]
    issues: tuple[Issue, ...]
    documents: tuple[DocumentDetail, ...]
    comments: tuple[Comment, ...]
    tags: tuple[EntityTag, ...]
    refs: tuple[StoredRef, ...]
```

- [ ] **Step 4: Run them to see them pass**

Run: `uv run ruff check --fix tests/modules/board/domain/test_published.py && uv run pytest tests/modules/board/domain/test_published.py -q`
Expected: all pass.

- [ ] **Step 5: Write the failing adapter tests**

(a) `tests/modules/board/adapters/test_projects_current_project.py`: add `from unlit.modules.board.domain.published import Owner, ProjectRecord` (replacing the `Owner`-only import) and append:

```python
def test_registered_is_every_project_in_the_order_listed_with_its_four_fields_as_stored():
    assert ProjectsCurrentProject(_Answering(NothingAbove("/x"), (HOME, AWAY))).registered() == (
        ProjectRecord(id=HOME.id, name="home", root_path="/r/home", created_at="2026-01-02T03:04:05+00:00"),
        ProjectRecord(id=AWAY.id, name="away", root_path="/r/away/../away", created_at="2026-01-02T03:04:05+00:00"),
    )


def test_registered_with_an_empty_registry_is_empty():
    assert ProjectsCurrentProject(_Answering(NothingAbove("/x"))).registered() == ()
```

(b) `tests/modules/board/adapters/test_db_comment_repo.py`: below `M3_ID = ...` add

```python
M4_ID = "eaeaeaea-eaea-4eae-8eae-eaeaeaeaeaea"
AWAY_ID = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
FAR = Card(id="c3c3c3c3-c3c3-4c3c-8c3c-c3c3c3c3c3c3", title="Far", description=None, status="todo", parent_id=None,
           created_at=OLD, updated_at=OLD)
```

below the `repo` fixture add

```python
@pytest.fixture
def far(client: SqliteClient, cards: DbCardRepo) -> Card:
    with client.connect() as connection:
        connection.execute(
            "INSERT INTO projects (id, name, root_path, created_at) VALUES (?, 'away', '/r/away', '2026-01-02T03:04:05+00:00')",
            (AWAY_ID,),
        )
        connection.commit()
    cards.add(AWAY_ID, FAR)
    return FAR
```

and append

```python
def test_in_project_answers_the_projects_comments_oldest_first_then_in_the_order_stored(repo: DbCommentRepo, far: Card):
    late, first, second = _comment(M1_ID, created_at=LATER), _comment(M3_ID), _comment(M2_ID, entity_id=ISSUE.id)
    away = _comment(M4_ID, entity_id=far.id)
    for comment in (late, first, away, second):
        repo.add(comment)
    assert (repo.in_project(HOME.id), repo.in_project(AWAY_ID)) == ((first, second, late), (away,))


def test_in_project_of_a_project_without_comments_or_of_an_unknown_id_is_empty(repo: DbCommentRepo, far: Card):
    repo.add(_comment())
    assert (repo.in_project(AWAY_ID), repo.in_project(UNKNOWN)) == ((), ())
```

(c) `tests/modules/board/adapters/test_db_tag_repo.py`: import `EntityTag` beside `TagCount` (`from unlit.modules.board.domain.published import Document, EntityTag, Owner, TagCount`) and append

```python
def test_in_project_answers_every_tag_row_of_the_projects_entities_by_entity_then_tag(repo: DbTagRepo):
    repo.add(B.id, ("x",))
    repo.add(NOTES.id, ("b", "a"))
    repo.add(FAR.id, ("z",))
    assert (repo.in_project(HOME.id), repo.in_project(AWAY.id)) == (
        (EntityTag(NOTES.id, "a"), EntityTag(NOTES.id, "b"), EntityTag(B.id, "x")), (EntityTag(FAR.id, "z"),))


def test_in_project_of_a_project_without_tags_or_of_an_unknown_id_is_empty(repo: DbTagRepo):
    repo.add(FAR.id, ("z",))
    assert (repo.in_project(HOME.id), repo.in_project(UNKNOWN)) == ((), ())
```

(d) `tests/modules/board/adapters/test_db_ref_repo.py`: import `StoredRef` beside `Reference` (`from unlit.modules.board.domain.published import Card, Comment, Document, Issue, Owner, Reference, StoredRef`) and append

```python
def test_explicit_from_answers_the_explicit_rows_whose_source_the_project_owns_by_source_then_target(repo: DbRefRepo, path: Path):
    repo.add(C2.id, C1.id)
    repo.add(C1.id, IA.id)
    repo.add(C1.id, GHOST)
    repo.add(IA.id, C1.id)
    _link(path, C1.id, C2.id)
    assert (repo.explicit_from(HOME.id), repo.explicit_from(AWAY.id)) == (
        (StoredRef(C1.id, GHOST, "explicit"), StoredRef(C1.id, IA.id, "explicit"), StoredRef(C2.id, C1.id, "explicit")),
        (StoredRef(IA.id, C1.id, "explicit"),))


def test_explicit_from_of_a_project_with_only_link_rows_or_none_is_empty(repo: DbRefRepo, path: Path):
    _link(path, C1.id, C2.id)
    assert (repo.explicit_from(HOME.id), repo.explicit_from(AWAY.id)) == ((), ())
```

(`GHOST` is no entity: a target of no project is kept; `IA` is an `AWAY` issue: a target in another project is kept; `IA → C1` belongs to `AWAY`, not `HOME`.)

- [ ] **Step 6: Run them to see them fail**

Run: `uv run pytest tests/modules/board/adapters -q`
Expected: the eight new tests FAIL with `AttributeError: ... has no attribute 'registered'` / `'in_project'` / `'explicit_from'`; every other test passes.

- [ ] **Step 7: Add the port methods**

`unlit/modules/board/application/ports/current_project.py` — import `ProjectRecord` (`from unlit.modules.board.domain.published import Owner, ProjectRecord`) and append to the protocol:

```python
    def registered(self) -> tuple[ProjectRecord, ...]:
        """Every registered project, oldest `created_at` first, each as the registry stores it, its root not made real;
        `()` when none is. Reads only."""
        ...
```

`unlit/modules/board/application/ports/comment_repo.py` — append to the protocol:

```python
    def in_project(self, project_id: str) -> tuple[Comment, ...]:
        """The comments on every entity the project whose id is `project_id` owns, `created_at` ascending, then in the
        order they were stored; `()` when there are none or the id is unknown. Reads only."""
        ...
```

`unlit/modules/board/application/ports/tag_repo.py` — import `EntityTag` (`from unlit.modules.board.domain.published import EntityTag, TagCount`) and append:

```python
    def in_project(self, project_id: str) -> tuple[EntityTag, ...]:
        """Every stored tag of an entity the project whose id is `project_id` owns, ascending by entity id, then by tag;
        `()` when there are none or the id is unknown. Reads only."""
        ...
```

`unlit/modules/board/application/ports/ref_repo.py` — import `StoredRef` (`from unlit.modules.board.domain.published import Reference, StoredRef`) and append:

```python
    def explicit_from(self, project_id: str) -> tuple[StoredRef, ...]:
        """Every `explicit` reference whose source is an entity the project whose id is `project_id` owns, its target
        kept whichever project owns it or when it is no entity, ascending by source id, then by target id; a `link` one
        is never among them; `()` when there are none. Reads only."""
        ...
```

- [ ] **Step 8: Add the adapter reads**

`unlit/modules/board/adapters/projects_current_project.py` — import `ProjectRecord` (`from unlit.modules.board.domain.published import Owner, ProjectRecord`) and append to the class:

```python
    def registered(self) -> tuple[ProjectRecord, ...]:
        match self._projects.list_projects(ListProjects()):
            case ListedProjects(projects):
                return tuple(ProjectRecord(id=project.id, name=project.name, root_path=project.root_path,
                                           created_at=project.created_at) for project in projects)
```

(`ListProjectsResult` is `Listed` only; `DbProjectRepo` lists `ORDER BY created_at`.)

`unlit/modules/board/adapters/db_comment_repo.py` — below `_COLUMNS` add

```python
_IN_PROJECT = (
    "SELECT comments.id AS id, comments.entity_id AS entity_id, comments.author AS author, comments.body AS body, "
    "comments.created_at AS created_at FROM comments JOIN entities ON entities.id = comments.entity_id "
    "AND entities.project_id = ? ORDER BY comments.created_at, comments.rowid"
)
```

and after `on`:

```python
    def in_project(self, project_id: str) -> tuple[Comment, ...]:
        with self._client.connect() as connection:
            rows = connection.execute(_IN_PROJECT, (project_id,)).fetchall()
        return tuple(_comment(row) for row in rows)
```

`unlit/modules/board/adapters/db_tag_repo.py` — import `EntityTag` (`from unlit.modules.board.domain.published import EntityTag, TagCount`), below `_COUNTS` add

```python
_IN_PROJECT = ("SELECT tags.entity_id AS entity_id, tags.tag AS tag FROM tags "
               "JOIN entities ON entities.id = tags.entity_id AND entities.project_id = ? ORDER BY tags.entity_id, tags.tag")
```

and after `counts`:

```python
    def in_project(self, project_id: str) -> tuple[EntityTag, ...]:
        with self._client.connect() as connection:
            rows = connection.execute(_IN_PROJECT, (project_id,)).fetchall()
        return tuple(EntityTag(entity_id=row["entity_id"], tag=row["tag"]) for row in rows)
```

`unlit/modules/board/adapters/db_ref_repo.py` — import `StoredRef` (`from unlit.modules.board.domain.published import Reference, StoredRef`), below `_INCOMING` add

```python
_EXPLICIT_FROM = (
    "SELECT refs.src_id AS src_id, refs.dst_id AS dst_id, refs.origin AS origin FROM refs "
    "JOIN entities ON entities.id = refs.src_id AND entities.project_id = ? "
    "WHERE refs.origin = 'explicit' ORDER BY refs.src_id, refs.dst_id"
)
```

and after `incoming`:

```python
    def explicit_from(self, project_id: str) -> tuple[StoredRef, ...]:
        with self._client.connect() as connection:
            rows = connection.execute(_EXPLICIT_FROM, (project_id,)).fetchall()
        return tuple(StoredRef(src_id=row["src_id"], dst_id=row["dst_id"], origin=row["origin"]) for row in rows)
```

- [ ] **Step 9: Run the adapter tests to see them pass**

Run: `uv run ruff check --fix unlit tests && uv run pytest tests/modules/board/adapters tests/modules/board/domain -q`
Expected: all pass.

- [ ] **Step 10: Add the builders**

In `tests/modules/board/builders.py`, add `ProjectRecord` to the `from unlit.modules.board.domain.published import (...)` list and, directly below `AWAY_ROOT = Path("/r/away")`, add:

```python
HOME_RECORD = ProjectRecord(id=HOME.id, name=HOME.name, root_path=str(ROOT), created_at=OLD)
AWAY_RECORD = ProjectRecord(id=AWAY.id, name=AWAY.name, root_path=str(AWAY_ROOT), created_at=LATER)
```

- [ ] **Step 11: Write the failing use-case test**

Create `tests/modules/board/application/test_export_board.py`:

```python
"""Use case: export the current project, or with `everything` every registered project, as one snapshot entry per
project, each project's documents synced first."""
import hashlib
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller, wired
from tests.modules.board.builders import (
    AWAY,
    AWAY_RECORD,
    AWAY_ROOT,
    C1_ID,
    C2_ID,
    C3_ID,
    D1_ID,
    DA_ID,
    GHOST,
    HOME,
    HOME_RECORD,
    I1_ID,
    IA_ID,
    LATER,
    M1_ID,
    M2_ID,
    MA_ID,
    NOTES,
    NOW,
    ROOT,
    a_card,
    a_comment,
    a_doc,
    a_doc_detail,
    an_issue_value,
)
from unlit.modules.board.contract import (
    Blocker,
    CardTree,
    EntityTag,
    Escaped,
    ExportBoard,
    Exported,
    Outside,
    ProjectRecord,
    ProjectSnapshot,
    StoredRef,
)

STAMP = NOW.isoformat()
CHANGED = b"# New\n"
CHANGED_HASH = hashlib.sha256(CHANGED).hexdigest()
OLD_BYTES = b"# Old\n"
M3_ID = "e9e9e9e9-e9e9-4e9e-8e9e-e9e9e9e9e9e9"
NOTES_PATH = ROOT / "docs" / "notes.md"
FAR_PATH = AWAY_ROOT / "docs" / "notes.md"
PARENT = a_card(C1_ID)
CHILD = a_card(C2_ID, parent_id=C1_ID)
FAR = a_card(C3_ID)
ISSUE = an_issue_value()
NOTE = a_comment()
FULL = {"cards": ((HOME.id, PARENT), (HOME.id, CHILD)), "issues": ((HOME.id, ISSUE),), "documents": ((HOME.id, a_doc()),),
        "sources": {NOTES_PATH: NOTES}, "backups": {D1_ID: NOTES}, "tags": ((D1_ID, "design"),), "comments": (NOTE,),
        "refs": ((C1_ID, I1_ID, "explicit"),)}


def _tree(card, children=()) -> CardTree:
    return CardTree(card=card, status="todo", blockers=(), children=children)


def _snapshot(record: ProjectRecord, cards=(), issues=(), documents=(), comments=(), tags=(), refs=()) -> ProjectSnapshot:
    return ProjectSnapshot(project=record, cards=cards, issues=issues, documents=documents, comments=comments, tags=tags,
                           refs=refs)


@pytest.mark.parametrize("given, when, then", [
    pytest.param(FULL, ExportBoard(ROOT, False),
                 Exported((_snapshot(HOME_RECORD, (_tree(PARENT, (_tree(CHILD),)),), (ISSUE,), (a_doc_detail(a_doc(), tags=("design",)),),
                                     (NOTE,), (EntityTag(D1_ID, "design"),), (StoredRef(C1_ID, I1_ID, "explicit"),)),)),
                 id="one entry of the current project (brd test_snapshot.py:62)"),
    pytest.param({}, ExportBoard(ROOT, False), Exported((_snapshot(HOME_RECORD),)), id="an empty project (brd test_snapshot.py:77)"),
    pytest.param({"cards": ((HOME.id, PARENT), (AWAY.id, FAR))}, ExportBoard(ROOT, True),
                 Exported((_snapshot(HOME_RECORD, (_tree(PARENT),)), _snapshot(AWAY_RECORD, (_tree(FAR),)))),
                 id="every project in the registry's order, each with its own (brd test_snapshot.py:324)"),
    pytest.param({"current": None}, ExportBoard(Path("/elsewhere"), True), Exported((_snapshot(HOME_RECORD), _snapshot(AWAY_RECORD))),
                 id="every project from outside every project (brd test_snapshot.py:354)"),
    pytest.param({"current": None, "registered": ()}, ExportBoard(Path("/elsewhere"), True), Exported(()),
                 id="no registered project (brd test_snapshot.py:366)"),
    pytest.param({"current": None}, ExportBoard(ROOT, False), Outside("/r/home"),
                 id="outside every project (brd test_snapshot.py:363)"),
    pytest.param({"documents": ((HOME.id, a_doc(source_path="../outside.md")),), "sources": {Path("/r/outside.md"): CHANGED}},
                 ExportBoard(ROOT, False), Escaped("../outside.md", "/r/home"),
                 id="a stored path escaping the root (brd documents.py:175)"),
    pytest.param({"current": None, "documents": ((AWAY.id, a_doc(DA_ID, source_path="../outside.md")),)},
                 ExportBoard(Path("/elsewhere"), True), Escaped("../outside.md", "/r/away"),
                 id="with everything, one escaping path refuses the whole export"),
])
def test_export_board(given, when, then):
    assert controller(**given).export(when) == then


def test_a_tree_carries_each_cards_derived_status_and_its_blockers():
    board = controller(cards=((HOME.id, PARENT), (HOME.id, CHILD)), issues=((HOME.id, ISSUE),), edges=((C2_ID, I1_ID),))
    held = CardTree(CHILD, "blocked", (Blocker(I1_ID, "issue", HOME, "t", "open", False),), ())
    assert board.export(ExportBoard(ROOT, False)) == Exported((_snapshot(HOME_RECORD, (_tree(PARENT, (held,)),), (ISSUE,)),))


def test_a_tree_keeps_a_blocker_of_another_project_and_one_that_is_no_entity_ascending():
    board = controller(cards=((HOME.id, PARENT), (AWAY.id, FAR)), edges=((C1_ID, C3_ID), (C1_ID, GHOST)))
    mine, theirs = board.export(ExportBoard(ROOT, True)).snapshots
    top = mine.cards[0]
    assert (top.status, [blocker.id for blocker in top.blockers], theirs.cards) == ("blocked", [GHOST, C3_ID], (_tree(FAR),))


def test_an_entry_holds_only_what_its_project_owns():
    board = controller(
        cards=((HOME.id, PARENT), (AWAY.id, FAR)),
        issues=((HOME.id, ISSUE), (AWAY.id, an_issue_value(IA_ID))),
        documents=((HOME.id, a_doc()), (AWAY.id, a_doc(DA_ID))),
        sources={NOTES_PATH: NOTES},
        backups={D1_ID: NOTES},
        comments=(a_comment(M1_ID, created_at=LATER), a_comment(M3_ID), a_comment(M2_ID, entity_id=I1_ID),
                  a_comment(MA_ID, entity_id=C3_ID)),
        tags=((D1_ID, "b"), (D1_ID, "a"), (C1_ID, "x"), (DA_ID, "z")),
        refs=((C1_ID, IA_ID, "explicit"), (C1_ID, D1_ID, "link"), (I1_ID, C1_ID, "explicit"), (C3_ID, C1_ID, "explicit")),
    )
    result = board.export(ExportBoard(ROOT, False))
    entry = result.snapshots[0]
    assert (len(result.snapshots), [tree.card.id for tree in entry.cards], [issue.id for issue in entry.issues],
            [detail.document.id for detail in entry.documents], [comment.id for comment in entry.comments], entry.tags, entry.refs) == (
        1, [C1_ID], [I1_ID], [D1_ID], [M3_ID, M2_ID, M1_ID],
        (EntityTag(C1_ID, "x"), EntityTag(D1_ID, "a"), EntityTag(D1_ID, "b")),
        (StoredRef(I1_ID, C1_ID, "explicit"), StoredRef(C1_ID, IA_ID, "explicit")))


@pytest.mark.parametrize("everything, far", [
    pytest.param(False, a_doc(DA_ID), id="a plain export leaves another project's document as stored (brd test_project_scope.py:731)"),
    pytest.param(True, a_doc(DA_ID, content_hash=CHANGED_HASH, updated_at=STAMP), id="everything syncs every project's documents"),
])
def test_each_exported_projects_documents_are_synced_before_its_entry_is_read(everything, far):
    wiring = wired(documents=((HOME.id, a_doc()), (AWAY.id, a_doc(DA_ID))), sources={NOTES_PATH: CHANGED, FAR_PATH: CHANGED},
                   backups={D1_ID: NOTES, DA_ID: NOTES})
    mine = wiring.board.export(ExportBoard(ROOT, everything)).snapshots[0].documents[0]
    assert ((mine.document, mine.state, mine.content), wiring.backups.stored[D1_ID], wiring.documents.get(DA_ID)) == (
        (a_doc(content_hash=CHANGED_HASH, updated_at=STAMP), "updated", "# New\n"), CHANGED, far)


@pytest.mark.parametrize("backups, state, content", [
    pytest.param({D1_ID: OLD_BYTES}, "missing", "# Old\n", id="the backup's text when the source is gone (brd test_snapshot.py:372)"),
    pytest.param({}, "lost", None, id="no content when the backup is gone too"),
])
def test_a_document_whose_source_is_gone_exports_its_backup_and_keeps_its_hash(backups, state, content):
    wiring = wired(documents=((HOME.id, a_doc()),), backups=backups)
    mine = wiring.board.export(ExportBoard(ROOT, False)).snapshots[0].documents[0]
    assert ((mine.document, mine.state, mine.content), wiring.documents.get(D1_ID)) == ((a_doc(), state, content), a_doc())
```

- [ ] **Step 12: Run it to see it fail**

Run: `uv run pytest tests/modules/board/application/test_export_board.py -q`
Expected: collection error, `ImportError: cannot import name 'EntityTag' from 'unlit.modules.board.contract'`.

- [ ] **Step 13: Add the contract**

`unlit/modules/board/contract/commands.py` — append:

```python


@dataclass(frozen=True)
class ExportBoard:
    cwd: Path
    everything: bool
```

`unlit/modules/board/contract/results.py` — add `ProjectSnapshot` to the import on line 3 (`ruff check --fix` wraps it), append after `Reflexive`:

```python


@dataclass(frozen=True)
class Exported:
    snapshots: tuple[ProjectSnapshot, ...]
```

and append as the file's last line:

```python
ExportBoardResult = Exported | Outside | Escaped
```

`unlit/modules/board/contract/__init__.py` — add `ExportBoard` to the `commands` import; `Exported`, `ExportBoardResult` to the `results` import; `EntityTag`, `ProjectRecord`, `ProjectSnapshot`, `StoredRef` to the `published` import; and to `__all__`: `"ExportBoard"` after `"RemoveRef"`, `"Exported"` after `"Reflexive"`, `"ExportBoardResult"` after `"RemoveRefResult"`, and `"EntityTag"`, `"ProjectRecord"`, `"ProjectSnapshot"`, `"StoredRef"` after `"TagCount"`.

- [ ] **Step 14: Add the fake methods**

`tests/fakes/fake_current_project.py` — replace the file with:

```python
from collections.abc import Mapping, Sequence
from pathlib import Path

from unlit.modules.board.domain.published import Owner, ProjectRecord


class FakeCurrentProject:
    def __init__(self, owner: Owner | None, roots: Mapping[str, Path] = {}, registered: Sequence[ProjectRecord] = ()) -> None:
        self._owner = owner
        self._roots = dict(roots)
        self._registered = tuple(registered)

    def at(self, cwd: Path) -> Owner | None:
        return self._owner

    def root(self, project_id: str) -> Path:
        return self._roots[project_id]

    def registered(self) -> tuple[ProjectRecord, ...]:
        return self._registered
```

`tests/fakes/fake_comment_repo.py` — replace the file with:

```python
from collections.abc import Iterable

from tests.fakes.fake_card_repo import FakeCardRepo
from unlit.modules.board.domain.published import Comment


class FakeCommentRepo:
    def __init__(self, cards: FakeCardRepo, comments: Iterable[Comment] = ()) -> None:
        self._cards = cards
        self._comments: list[Comment] = list(comments)

    @property
    def stored(self) -> tuple[Comment, ...]:
        """Every comment held, in the order stored."""
        return tuple(self._comments)

    def add(self, comment: Comment) -> None:
        self._comments.append(comment)

    def on(self, entity_id: str) -> tuple[Comment, ...]:
        return tuple(sorted((comment for comment in self._comments if comment.entity_id == entity_id),
                            key=lambda comment: comment.created_at))

    def in_project(self, project_id: str) -> tuple[Comment, ...]:
        return tuple(sorted((comment for comment in self._comments if self._owned_by(comment.entity_id, project_id)),
                            key=lambda comment: comment.created_at))

    def get(self, comment_id: str) -> Comment | None:
        return next((comment for comment in self._comments if comment.id == comment_id), None)

    def delete(self, comment_id: str) -> None:
        self._comments = [comment for comment in self._comments if comment.id != comment_id]

    def _owned_by(self, entity_id: str, project_id: str) -> bool:
        owner = self._cards.owner(entity_id)
        return owner is not None and owner.id == project_id
```

(`sorted` is stable: equal `created_at` keep the order stored, as the adapter's `rowid`.)

`tests/fakes/fake_tag_repo.py` — import `EntityTag` (`from unlit.modules.board.domain.published import EntityTag, TagCount`) and add after `counts`:

```python
    def in_project(self, project_id: str) -> tuple[EntityTag, ...]:
        return tuple(EntityTag(entity_id, tag) for entity_id, tag in sorted(self.stored) if self._owned_by(entity_id, project_id))
```

`tests/fakes/fake_ref_repo.py` — import `StoredRef` (`from unlit.modules.board.domain.published import Reference, StoredRef`) and add after `incoming`:

```python
    def explicit_from(self, project_id: str) -> tuple[StoredRef, ...]:
        return tuple(StoredRef(src_id, dst_id, origin) for src_id, dst_id, origin in sorted(self._cards.refs)
                     if origin == "explicit" and self._owned_by(src_id, project_id))
```

- [ ] **Step 15: Add `SnapshotService`**

Run `uv run xarch where unlit/modules/board/application/services/snapshot_service.py` (expect `application/services/ in module 'board'`), then create it:

```python
from pathlib import Path

from unlit.modules.board.application.logic.card_trees import card_trees
from unlit.modules.board.application.logic.required_project import required_project
from unlit.modules.board.application.ports.card_repo import CardRepo
from unlit.modules.board.application.ports.comment_repo import CommentRepo
from unlit.modules.board.application.ports.current_project import CurrentProject
from unlit.modules.board.application.ports.issue_repo import IssueRepo
from unlit.modules.board.application.ports.ref_repo import RefRepo
from unlit.modules.board.application.ports.tag_repo import TagRepo
from unlit.modules.board.application.services.document_service import DocumentService
from unlit.modules.board.domain.published import Owner, ProjectRecord, ProjectSnapshot


class SnapshotService:
    def __init__(self, current: CurrentProject, cards: CardRepo, issues: IssueRepo, comments: CommentRepo, tags: TagRepo,
                 refs: RefRepo, documents: DocumentService) -> None:
        self._current = current
        self._cards = cards
        self._issues = issues
        self._comments = comments
        self._tags = tags
        self._refs = refs
        self._documents = documents

    def export(self, cwd: Path, everything: bool) -> tuple[ProjectSnapshot, ...]:
        if everything:
            return tuple(self._snapshot(record) for record in self._current.registered())
        owner = required_project(str(cwd), self._current.at(cwd))
        return tuple(self._snapshot(record) for record in self._current.registered() if record.id == owner.id)

    def _snapshot(self, record: ProjectRecord) -> ProjectSnapshot:
        documents = self._documents.sync_all(Owner(id=record.id, name=record.name))
        trees = card_trees(None, self._cards.in_project(record.id, None, None), self._cards.graph())
        return ProjectSnapshot(project=record, cards=trees, issues=self._issues.in_project(record.id, None), documents=documents,
                               comments=self._comments.in_project(record.id), tags=self._tags.in_project(record.id),
                               refs=self._refs.explicit_from(record.id))
```

(`tuple(...)` of a generator runs each project's sync, then its reads, before the next project's sync; a `PathOutsideProject` from any sync aborts the whole export.)

- [ ] **Step 16: Add `BoardController.export`**

In `unlit/modules/board/application/controller.py`:
- add `from unlit.modules.board.application.services.snapshot_service import SnapshotService` beside the other service imports;
- add `ExportBoard`, `ExportBoardResult`, `Exported` to the `from unlit.modules.board.contract import (...)` list;
- replace `__init__` (lines 162-169) with:

```python
    def __init__(self, service: CardService, issues: IssueService, comments: CommentService, documents: DocumentService,
                 tags: TagService, refs: RefService, snapshots: SnapshotService) -> None:
        self._service = service
        self._issues = issues
        self._comments = comments
        self._documents = documents
        self._tags = tags
        self._refs = refs
        self._snapshots = snapshots
```

- append to the class:

```python
    def export(self, cmd: ExportBoard) -> ExportBoardResult:
        try:
            snapshots = self._snapshots.export(cmd.cwd, cmd.everything)
        except NoCurrentProject as error:
            return Outside(error.start)
        except PathOutsideProject as error:
            return Escaped(error.path, error.root)
        return Exported(snapshots)
```

- [ ] **Step 17: Wire the service in the app and in `wired`**

`unlit/bootstrap/app.py` — add `from unlit.modules.board.application.services.snapshot_service import SnapshotService` beside the other service imports, and replace the `board = BoardController(...)` line (line 77) with:

```python
    snapshots = SnapshotService(current, cards, filed, comments, labels, refs, documents)
    board = BoardController(service, issues, notes, documents, TagService(labels, cards, current), RefService(refs, cards, current),
                            snapshots)
```

`tests/modules/board/application/helpers.py` — replace the file with:

```python
from collections.abc import Iterable, Mapping, Sequence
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
from tests.modules.board.builders import AN_ID, AWAY, AWAY_RECORD, AWAY_ROOT, HOME, HOME_RECORD, NOW, ROOT
from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.application.services.card_service import CardService
from unlit.modules.board.application.services.comment_service import CommentService
from unlit.modules.board.application.services.document_service import DocumentService
from unlit.modules.board.application.services.issue_service import IssueService
from unlit.modules.board.application.services.link_service import LinkService
from unlit.modules.board.application.services.ref_service import RefService
from unlit.modules.board.application.services.snapshot_service import SnapshotService
from unlit.modules.board.application.services.tag_service import TagService
from unlit.modules.board.domain.published import Card, Comment, Document, Issue, Owner, ProjectRecord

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
    registered: Sequence[ProjectRecord] = (HOME_RECORD, AWAY_RECORD),
) -> Wired:
    repo = FakeCardRepo(owners, cards, edges, others)
    project, clock, source = FakeCurrentProject(current, roots, registered), FakeClock(now), FakeIdSource(*ids)
    notes, filed = FakeCommentRepo(repo, comments), FakeIssueRepo(repo, issues)
    papers, files, kept = FakeDocumentRepo(repo, documents), FakeSourceFiles(sources, links), FakeDocumentBackups(backups)
    labels, references = FakeTagRepo(repo, tags), FakeRefRepo(repo, filed, notes, refs)
    linker = LinkService(repo, filed, notes, papers, kept, references)
    issue_service = IssueService(filed, repo, project, clock, source, notes, references, linker)
    comment_service = CommentService(notes, repo, project, clock, source, author, linker)
    document_service = DocumentService(papers, files, kept, project, clock, source, repo, labels, references, linker)
    card_service = CardService(repo, project, clock, source, issue_service, notes, document_service, references, linker)
    tag_service = TagService(labels, repo, project)
    snapshots = SnapshotService(project, repo, filed, notes, labels, references, document_service)
    board = BoardController(card_service, issue_service, comment_service, document_service, tag_service,
                            RefService(references, repo, project), snapshots)
    return Wired(board, papers, files, kept, labels, references)


def controller(**given) -> BoardController:
    """The controller of `wired(**given)`, for a test that reads only the `Result`."""
    return wired(**given).board
```

(`grep -rn "FakeCommentRepo(" tests` finds only `helpers.py`; if it finds another construction, give it the `FakeCardRepo` first the same way.)

- [ ] **Step 18: Run the use-case test to see it pass**

Run: `uv run ruff check --fix unlit tests && uv run pytest tests/modules/board/application/test_export_board.py -q`
Expected: all pass (8 table rows, 7 standalone cases).

- [ ] **Step 19: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: every test passes; ruff `All checks passed!`; xarch reports no violation and nothing under `strict:`. If xarch names `tests/modules/board/application/services/test_snapshot_service.py` as missing for `snapshot_service.py`, stop and report it (the spec allows adding it only if xarch asks; then add one integration test there constructing `SnapshotService` over the same fakes and asserting `export(ROOT, False) == (ProjectSnapshot(HOME_RECORD, (), (), (), (), (), ()),)`).

- [ ] **Step 20: Commit**

```bash
git add unlit/modules/board unlit/bootstrap/app.py tests/fakes tests/modules/board
git commit -m "feat: board export use case, each project's snapshot read after its documents are synced"
```

---

### Task 2: The `unlit export` command — `brd`'s snapshot dicts, JSON and indented `--pretty`

**Files:**
- Create: `unlit/cli/commands/snapshot.py`
- Modify: `unlit/bootstrap/app.py` (import; after `board_commands.register(cli)`)
- Modify: `tests/cli/conftest.py` (import; after `board_commands.register(cli)`)
- Test: `tests/cli/commands/test_snapshot.py` (new), `tests/acceptance/test_export.py` (new)

**Interfaces:**
- Consumes (Task 1): `BoardController.export(cmd: ExportBoard) -> ExportBoardResult`; `ExportBoard(cwd: Path, everything: bool)`; `Exported(snapshots)`, `Outside(start)`, `Escaped(path, root)`; `ProjectSnapshot`, `ProjectRecord`, `EntityTag`, `StoredRef`, `CardTree`, `DocumentDetail` from `unlit.modules.board.contract`. Existing in `unlit/cli/commands/board.py`: `outside(start, *, pretty)`, `escaped(path, root, *, pretty)`, `comment_dict(comment) -> dict`. `unlit/cli/terminal.py`: `render(data, *, pretty)`.
- Produces: `unlit.cli.commands.snapshot.export` (the command), `unlit.cli.commands.snapshot.register(cli: typer.Typer) -> None`.

- [ ] **Step 1: Write the failing rendering test**

Run `uv run xarch where tests/cli/commands/test_snapshot.py` (expect the rendering tier), then create `tests/cli/commands/test_snapshot.py`:

```python
import json
import re
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.contract import (
    Blocker,
    Card,
    CardTree,
    Comment,
    Document,
    DocumentDetail,
    EntityTag,
    Escaped,
    ExportBoard,
    Exported,
    Issue,
    Outside,
    Owner,
    ProjectRecord,
    ProjectSnapshot,
    StoredRef,
)

HOME = Owner(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", name="home")
STAMP = "2026-01-02T03:04:05.000006+00:00"
CARD_ID = "c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1"
CHILD_ID = "c2c2c2c2-c2c2-4c2c-8c2c-c2c2c2c2c2c2"
ISSUE_ID = "91919191-9191-4919-8919-919191919191"
DOC_ID = "d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0"
COMMENT_ID = "e7e7e7e7-e7e7-4e7e-8e7e-e7e7e7e7e7e7"
GHOST = "6a6a6a6a-6a6a-4a6a-8a6a-6a6a6a6a6a6a"
NOT_ABOVE = "no registered project at or above /r/x; run `unlit init` there"
ESCAPED = "../outside.md is outside the project root /r/home"
FLAGS = ["--pretty", "--human"]
RECORD = ProjectRecord(id=HOME.id, name="home", root_path="/r/home", created_at=STAMP)
CARD = Card(id=CARD_ID, title="Card", description="see [[notes]]", status="todo", parent_id=None, created_at=STAMP,
            updated_at=STAMP)
CHILD = Card(id=CHILD_ID, title="Child", description=None, status="todo", parent_id=CARD_ID, created_at=STAMP, updated_at=STAMP)
GONE = Blocker(id=GHOST, kind=None, project=None, title=None, status="not-found", released=False)
HELD = Blocker(id=ISSUE_ID, kind="issue", project=HOME, title="Bug", status="open", released=False)
ISSUE = Issue(id=ISSUE_ID, title="Bug", body=None, status="open", close_reason=None, created_at=STAMP, updated_at=STAMP)
DOCUMENT = Document(id=DOC_ID, title="notes", source_path="docs/notes.md", stem="notes", content_hash="ab12", created_at=STAMP,
                    updated_at=STAMP)
NOTE = Comment(id=COMMENT_ID, entity_id=CARD_ID, author="claude", body="a note", created_at=STAMP)
FULL = ProjectSnapshot(
    project=RECORD,
    cards=(CardTree(CARD, "todo", (), (CardTree(CHILD, "blocked", (GONE, HELD), ()),)),),
    issues=(ISSUE,),
    documents=(DocumentDetail(DOCUMENT, "ok", "# Notes\n", HOME, tags=("design",)),),
    comments=(NOTE,),
    tags=(EntityTag(DOC_ID, "design"),),
    refs=(StoredRef(ISSUE_ID, DOC_ID, "explicit"),),
)
FULL_DATA = {"brd_export": 2, "projects": [{
    "project": {"id": HOME.id, "name": "home", "root_path": "/r/home", "created_at": STAMP},
    "cards": [{"id": CARD_ID, "title": "Card", "description": "see [[notes]]", "status": "todo", "blocked_by": [],
               "created_at": STAMP, "updated_at": STAMP,
               "children": [{"id": CHILD_ID, "title": "Child", "description": None, "status": "blocked", "blocked_by": [GHOST, ISSUE_ID],
                             "created_at": STAMP, "updated_at": STAMP, "children": []}]}],
    "issues": [{"id": ISSUE_ID, "title": "Bug", "body": None, "status": "open", "close_reason": None, "created_at": STAMP,
                "updated_at": STAMP}],
    "documents": [{"id": DOC_ID, "title": "notes", "source_path": "docs/notes.md", "content": "# Notes\n", "content_hash": "ab12",
                   "created_at": STAMP, "updated_at": STAMP}],
    "comments": [{"id": COMMENT_ID, "entity_id": CARD_ID, "author": "claude", "body": "a note", "created_at": STAMP}],
    "tags": [{"entity_id": DOC_ID, "tag": "design"}],
    "refs": [{"src_id": ISSUE_ID, "dst_id": DOC_ID, "origin": "explicit"}],
}]}
EMPTY_DATA = {"brd_export": 2, "projects": []}
ACCENTED = ProjectSnapshot(RECORD, (CardTree(Card(CARD_ID, "café", None, "todo", None, STAMP, STAMP), "todo", (), ()),), (), (), (),
                           (), ())
EXPORTS = [
    pytest.param(Exported((FULL,)), FULL_DATA, id="one full entry, a nested child, no blockers key (brd test_snapshot.py:62,309)"),
    pytest.param(Exported(()), EMPTY_DATA, id="no projects (brd test_snapshot.py:366)"),
]
REFUSALS = [
    pytest.param(Outside("/r/x"), "ProjectNotFoundError", NOT_ABOVE, id="outside every project (brd test_snapshot.py:363)"),
    pytest.param(Escaped("../outside.md", "/r/home"), "PathOutsideProjectError", ESCAPED,
                 id="a stored path escaping the root (brd documents.py:175)"),
]


def _board(**answers) -> Mock:
    return Mock(spec=BoardController, **answers)


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


def _error(type: str, message: str) -> str:
    return json.dumps({"ok": False, "error": {"type": type, "message": message}}) + "\n"


@pytest.mark.parametrize("result, data", EXPORTS)
def test_an_export_is_one_line_of_the_envelope_with_every_key_in_brds_order(client, result, data):
    shown = client(board=_board(export=lambda cmd: result))(["export"]).output
    assert shown == json.dumps({"ok": True, "data": data}) + "\n"


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, data", EXPORTS)
def test_a_pretty_export_is_the_snapshot_indented_with_no_envelope(client, flag, result, data):
    shown = client(board=_board(export=lambda cmd: result))(["export", flag]).output
    assert shown == json.dumps(data, indent=2) + "\n"


@pytest.mark.parametrize("flag", FLAGS)
def test_a_pretty_export_of_no_projects_is_the_indented_object(client, flag):
    shown = client(board=_board(export=lambda cmd: Exported(())))(["export", "--all", flag]).output
    assert shown == '{\n  "brd_export": 2,\n  "projects": []\n}\n'


@pytest.mark.parametrize("args", [pytest.param(["export"], id="json"), pytest.param(["export", "--pretty"], id="pretty")])
def test_non_ascii_text_is_printed_escaped(client, args):
    shown = client(board=_board(export=lambda cmd: Exported((ACCENTED,))))(args).output
    assert ("caf\\u00e9" in shown, "é" in shown) == (True, False)


@pytest.mark.parametrize("result, type, message", REFUSALS)
def test_a_refused_export(client, result, type, message):
    assert client(board=_board(export=lambda cmd: result))(["export"]).output == _error(type, message)


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, type, message", REFUSALS)
def test_a_pretty_refused_export_is_one_error_line(client, flag, result, type, message):
    assert client(board=_board(export=lambda cmd: result))(["export", flag]).output == f"Error ({type}): {message}\n"


@pytest.mark.parametrize("args, sent", [
    pytest.param(["export"], lambda cwd: ExportBoard(cwd, False), id="the current project"),
    pytest.param(["export", "--all"], lambda cwd: ExportBoard(cwd, True), id="every project"),
    pytest.param(["export", "--all", "--human"], lambda cwd: ExportBoard(cwd, True), id="every project, pretty"),
])
def test_export_sends_the_resolved_working_directory_and_whether_all(client, tmp_path: Path, monkeypatch, args, sent):
    monkeypatch.chdir(tmp_path)
    board = _board(export=Mock(return_value=Exported(())))
    client(board=board)(args)
    assert board.export.call_args.args == (sent(tmp_path.resolve()),)


@pytest.mark.parametrize("args", [pytest.param(["export", "extra"], id="a positional argument"),
                                  pytest.param(["export", "--bogus"], id="an unknown option")])
def test_a_usage_error_does_not_ask_the_controller(client, args):
    board = _board()
    result = client(board=board)(args)
    assert (result.exit_code, board.export.called) == (2, False)


def test_export_help_explains_the_command_and_its_options(client):
    shown = _plain(client()(["export", "--help"]).output)
    texts = ("Print a JSON snapshot: a list of project entries, each with its cards, issues, documents, comments, tags and refs. "
             "Only the current project unless --all.", "--all",
             "Export every registered project, not just the current one; works from any directory.", "--pretty", "--human",
             "Human-readable output.")
    assert [text in shown for text in texts] == [True] * len(texts)
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest tests/cli/commands/test_snapshot.py -q`
Expected: FAIL — every case answers Typer's `No such command 'export'` (exit 2), so output comparisons fail; `test_a_usage_error_does_not_ask_the_controller` may pass already.

- [ ] **Step 3: Write the command**

Run `uv run xarch where unlit/cli/commands/snapshot.py` (expect `cli/`), then create `unlit/cli/commands/snapshot.py`:

```python
import json
from dataclasses import asdict
from pathlib import Path

import typer

from unlit.cli.commands.board import comment_dict, escaped, outside
from unlit.cli.dependencies import board_controller
from unlit.cli.terminal import render
from unlit.modules.board.contract import CardTree, DocumentDetail, Escaped, ExportBoard, Exported, Outside, ProjectSnapshot

_All = typer.Option(False, "--all", help="Export every registered project, not just the current one; works from any directory.")
_Pretty = typer.Option(False, "--pretty", "--human", help="Human-readable output.")


def export(ctx: typer.Context, everything: bool = _All, pretty: bool = _Pretty) -> None:
    """Print a JSON snapshot: a list of project entries, each with its cards, issues, documents, comments, tags and refs.
    Only the current project unless --all."""
    match board_controller(ctx).export(ExportBoard(Path.cwd().resolve(), everything)):
        case Exported(snapshots):
            data = {"brd_export": 2, "projects": [_entry(snapshot) for snapshot in snapshots]}
            render(json.dumps(data, indent=2) if pretty else data, pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Escaped(path, root):
            escaped(path, root, pretty=pretty)


def _entry(snapshot: ProjectSnapshot) -> dict[str, object]:
    return {
        "project": asdict(snapshot.project),
        "cards": [_node(tree) for tree in snapshot.cards],
        "issues": [asdict(issue) for issue in snapshot.issues],
        "documents": [_document(detail) for detail in snapshot.documents],
        "comments": [comment_dict(comment) for comment in snapshot.comments],
        "tags": [asdict(tag) for tag in snapshot.tags],
        "refs": [asdict(ref) for ref in snapshot.refs],
    }


def _node(tree: CardTree) -> dict[str, object]:
    card = tree.card
    return {
        "id": card.id,
        "title": card.title,
        "description": card.description,
        "status": tree.status,
        "blocked_by": [blocker.id for blocker in tree.blockers],
        "created_at": card.created_at,
        "updated_at": card.updated_at,
        "children": [_node(child) for child in tree.children],
    }


def _document(detail: DocumentDetail) -> dict[str, object]:
    document = detail.document
    return {"id": document.id, "title": document.title, "source_path": document.source_path, "content": detail.content,
            "content_hash": document.content_hash, "created_at": document.created_at, "updated_at": document.updated_at}


def register(cli: typer.Typer) -> None:
    """Add `export` to `cli` as a top-level command."""
    cli.command()(export)
```

(`asdict` of `ProjectRecord`, `Issue`, `EntityTag`, `StoredRef` gives their fields in declaration order, which is `brd`'s key order. With `pretty`, `render` echoes the indented string as given: a `str` is never `[]`, so no envelope and no empty line.)

- [ ] **Step 4: Register it in the test client and the app**

`tests/cli/conftest.py` — add `from unlit.cli.commands import snapshot as snapshot_commands` (between `refs` and `tags` imports) and, right after `board_commands.register(cli)`, add `snapshot_commands.register(cli)`.

`unlit/bootstrap/app.py` — add `from unlit.cli.commands import snapshot as snapshot_commands` (between `refs` and `tags` imports) and, right after `board_commands.register(cli)`, add `snapshot_commands.register(cli)`.

- [ ] **Step 5: Run the rendering test to see it pass**

Run: `uv run ruff check --fix unlit tests && uv run pytest tests/cli -q`
Expected: all pass.

- [ ] **Step 6: Write the acceptance test**

Run `uv run xarch where tests/acceptance/test_export.py` (expect the acceptance tier), then create `tests/acceptance/test_export.py`:

```python
import hashlib
import json
import re
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

import pytest

from unlit.bootstrap.settings import Settings

ENTRY_KEYS = ["project", "cards", "issues", "documents", "comments", "tags", "refs"]
NODE_KEYS = ["id", "title", "description", "status", "blocked_by", "created_at", "updated_at", "children"]
ISSUE_KEYS = ["id", "title", "body", "status", "close_reason", "created_at", "updated_at"]
DOCUMENT_KEYS = ["id", "title", "source_path", "content", "content_hash", "created_at", "updated_at"]
COMMENT_KEYS = ["id", "entity_id", "author", "body", "created_at"]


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


def _project(client, folder: Path, monkeypatch) -> dict:
    folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(folder)
    return _data(client(["init"]))


def _card(client, title: str, *more: str) -> str:
    return _data(client(["add", "--title", title, *more]))["id"]


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return tmp_path / "home"


@pytest.fixture
def home(client, root: Path, monkeypatch) -> dict:
    return _project(client, root, monkeypatch)


@pytest.fixture
def board(client, root: Path, home) -> dict:
    card = _card(client, "Card", "--description", "see [[notes]]")
    child = _card(client, "Child", "--parent", card)
    _write(root / "docs" / "notes.md", f"# Notes\nabout [[{card}]]")
    doc = _data(client(["doc", "add", "docs/notes.md", "--tag", "design"]))["id"]
    issue = _data(client(["issue", "open", "--title", "Bug", "--ref", doc, "--blocks", child]))["id"]
    comment = _data(client(["comment", "add", card, "a note", "--author", "claude"]))["id"]
    return {"card": card, "child": child, "doc": doc, "issue": issue, "comment": comment}


@pytest.fixture
def away(client, tmp_path: Path, root: Path, monkeypatch, home) -> dict:
    project = _project(client, tmp_path / "away", monkeypatch)
    far = _card(client, "Far")
    _write(tmp_path / "away" / "docs" / "far.md", "# Far\n")
    doc = _data(client(["doc", "add", "docs/far.md", "--tag", "far"]))["id"]
    issue = _data(client(["issue", "open", "--title", "Far bug", "--ref", far]))["id"]
    comment = _data(client(["comment", "add", far, "far note", "--author", "claude"]))["id"]
    monkeypatch.chdir(root)
    return {"project": project, "ids": [project["id"], far, doc, issue, comment]}


def test_export_is_format_2_with_the_current_projects_entry_in_brds_shape(client, home, board):
    snapshot = _data(client(["export"]))
    entry = snapshot["projects"][0]
    top = entry["cards"][0]
    child = top["children"][0]
    assert (list(snapshot), snapshot["brd_export"], len(snapshot["projects"]), list(entry)) == (
        ["brd_export", "projects"], 2, 1, ENTRY_KEYS)
    assert (entry["project"], [node["id"] for node in entry["cards"]], list(top), list(child), child["id"], child["status"],
            child["blocked_by"]) == (
        _data(client(["projects"]))[0], [board["card"]], NODE_KEYS, NODE_KEYS, board["child"], "blocked", [board["issue"]])
    assert ([list(item) for item in entry["issues"]], [item["id"] for item in entry["issues"]],
            [list(item) for item in entry["documents"]], entry["documents"][0]["content"].startswith("# Notes"),
            [list(item) for item in entry["comments"]], [(item["id"], item["author"], item["body"]) for item in entry["comments"]]) == (
        [ISSUE_KEYS], [board["issue"]], [DOCUMENT_KEYS], True, [COMMENT_KEYS], [(board["comment"], "claude", "a note")])
    assert (entry["tags"], entry["refs"]) == (
        [{"entity_id": board["doc"], "tag": "design"}], [{"src_id": board["issue"], "dst_id": board["doc"], "origin": "explicit"}])


def test_an_empty_project_exports_its_record_and_six_empty_lists(client, home):
    assert _data(client(["export"])) == {"brd_export": 2, "projects": [{
        "project": _data(client(["projects"]))[0], "cards": [], "issues": [], "documents": [], "comments": [], "tags": [], "refs": []}]}


@pytest.mark.parametrize("where", ["home", "away", "outside"])
def test_export_all_is_every_project_in_registry_order_the_same_from_any_directory(client, tmp_path: Path, monkeypatch, home, where):
    mine = _card(client, "Mine")
    _project(client, tmp_path / "away", monkeypatch)
    theirs = _card(client, "Theirs")
    away_entry = _data(client(["export"]))["projects"][0]
    monkeypatch.chdir(tmp_path / "home")
    home_entry = _data(client(["export"]))["projects"][0]
    (tmp_path / "outside").mkdir()
    monkeypatch.chdir(tmp_path / where)
    entries = _data(client(["export", "--all"]))["projects"]
    assert (entries, [entry["project"] for entry in entries], [[node["id"] for node in entry["cards"]] for entry in entries]) == (
        [home_entry, away_entry], _data(client(["projects"])), [[mine], [theirs]])


def test_plain_export_outside_every_project_is_refused(client, tmp_path: Path, monkeypatch, home):
    (tmp_path / "outside").mkdir()
    monkeypatch.chdir(tmp_path / "outside")
    start = (tmp_path / "outside").resolve()
    assert _error(client(["export"])) == {
        "type": "ProjectNotFoundError", "message": f"no registered project at or above {start}; run `unlit init` there"}


def test_export_all_with_no_project_is_an_empty_list_in_both_modes(client, tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert (_data(client(["export", "--all"])), _shown(client(["export", "--all", "--pretty"]))) == (
        {"brd_export": 2, "projects": []}, '{\n  "brd_export": 2,\n  "projects": []\n}\n')


def test_a_project_whose_root_is_gone_exports_its_documents_from_their_backups(client, tmp_path: Path, root, monkeypatch, home):
    _write(root / "docs" / "notes.md", "# Notes\nbody")
    added = _data(client(["doc", "add", "docs/notes.md"]))
    _project(client, tmp_path / "away", monkeypatch)
    shutil.rmtree(root)
    document = _data(client(["export", "--all"]))["projects"][0]["documents"][0]
    assert (document["id"], document["content"], document["content_hash"], document["updated_at"]) == (
        added["id"], "# Notes\nbody", _hash("# Notes\nbody"), added["updated_at"])


def test_blockers_and_refs_to_another_or_a_forgotten_project_are_kept_by_their_source_only(client, tmp_path: Path, root, monkeypatch,
                                                                                           home):
    mine = _card(client, "Mine")
    away = _project(client, tmp_path / "away", monkeypatch)
    far = _card(client, "Far")
    far_issue = _data(client(["issue", "open", "--title", "Far bug"]))["id"]
    gone = _project(client, tmp_path / "gone", monkeypatch)
    lost = _card(client, "Lost")
    monkeypatch.chdir(root)
    _data(client(["block", mine, "--by", far]))
    _data(client(["block", mine, "--by", far_issue]))
    _data(client(["block", mine, "--by", lost]))
    _data(client(["ref", "add", mine, far_issue]))
    _data(client(["ref", "add", mine, lost]))
    _data(client(["forget", "--project", gone["id"]]))
    entries = _data(client(["export", "--all"]))["projects"]
    assert (entries[0]["cards"][0]["blocked_by"], entries[0]["refs"], [entry["project"]["id"] for entry in entries],
            mine in json.dumps(entries[1])) == (
        sorted([far, far_issue, lost]), [{"src_id": mine, "dst_id": target, "origin": "explicit"} for target in sorted([far_issue, lost])],
        [home["id"], away["id"]], False)


@pytest.mark.parametrize("where", ["", "sub/deeper"])
@pytest.mark.parametrize("flag", [[], ["--pretty"]])
def test_export_holds_only_the_current_projects_from_its_root_or_a_subfolder(client, root, monkeypatch, home, board, away, where,
                                                                             flag):
    (root / where).mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(root / where)
    text = _shown(client(["export", *flag]))
    assert (home["id"] in text, board["card"] in text, [item in text for item in away["ids"]]) == (True, True, [False] * 5)


def test_a_link_reference_is_not_exported_while_show_lists_it(client, home, board):
    shown = _data(client(["show", board["card"]]))
    refs = _data(client(["export"]))["projects"][0]["refs"]
    link = {"id": board["doc"], "kind": "document", "title": "notes", "origin": "link"}
    assert (link in shown["refs"], [ref["origin"] for ref in refs]) == (True, ["explicit"])


def test_export_syncs_the_current_projects_documents_and_not_another_projects(client, settings, tmp_path: Path, root, monkeypatch,
                                                                              home):
    _write(root / "docs" / "notes.md", "one")
    mine = _data(client(["doc", "add", "docs/notes.md"]))
    _project(client, tmp_path / "away", monkeypatch)
    _write(tmp_path / "away" / "docs" / "far.md", "far")
    far = _data(client(["doc", "add", "docs/far.md"]))
    _write(tmp_path / "away" / "docs" / "far.md", "far edited")
    monkeypatch.chdir(root)
    _write(root / "docs" / "notes.md", "two")
    document = _data(client(["export"]))["projects"][0]["documents"][0]
    stored_far = _sql(settings, "SELECT content_hash, updated_at FROM documents WHERE id = ?", far["id"])
    synced_far = _data(client(["export", "--all"]))["projects"][1]["documents"][0]
    newer = datetime.fromisoformat(document["updated_at"]) > datetime.fromisoformat(mine["updated_at"])
    assert (document["content"], document["content_hash"], newer, stored_far, synced_far["content_hash"]) == (
        "two", _hash("two"), True, [(_hash("far"), far["updated_at"])], _hash("far edited"))


@pytest.mark.parametrize("flag", ["--pretty", "--human"])
@pytest.mark.parametrize("args", [pytest.param([], id="current"), pytest.param(["--all"], id="all")])
def test_pretty_export_is_indented_json_of_the_data(client, home, board, flag, args):
    text = _shown(client(["export", *args, flag]))
    assert (text.startswith("{\n  "), json.loads(text)) == (True, _data(client(["export", *args])))


def test_a_pretty_refused_export_is_one_error_line(client, tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert _refused(client(["export", "--pretty"])) == (
        f"Error (ProjectNotFoundError): no registered project at or above {tmp_path.resolve()}; run `unlit init` there\n")


@pytest.mark.parametrize("args", [pytest.param([], id="current"), pytest.param(["--all"], id="all")])
def test_a_stored_path_escaping_the_root_refuses_the_whole_export(client, settings, root, home, args):
    _write(root / "docs" / "a.md", "x")
    doc = _data(client(["doc", "add", "docs/a.md"]))["id"]
    _sql(settings, "UPDATE documents SET source_path = '../outside.md' WHERE id = ?", doc)
    assert _error(client(["export", *args])) == {
        "type": "PathOutsideProjectError", "message": f"../outside.md is outside the project root {root.resolve()}"}


def test_export_help_names_all_and_every_registered_project(client):
    result = client(["export", "--help"])
    assert (result.exit_code, "--all" in _plain(result.stdout), "every registered project" in _plain(result.stdout)) == (0, True, True)
```

Notes for the engineer:
- `test_export_syncs_...`: the plain `export` runs from `home`, so it never syncs `away`'s edited `far.md` — `stored_far` still holds the hash and time `doc add` stored; the later `export --all` syncs it.
- `test_a_project_whose_root_is_gone_...`: `away` is created after `home` and the working directory is left in `away`, so `home` is entry 0.
- `test_export_all_...`: `_project` leaves the working directory in `away`, so the first plain `export` is `away`'s entry.

- [ ] **Step 7: Run the acceptance test**

Run: `timeout 600 uv run pytest tests/acceptance/test_export.py -q`
Expected: all pass. If one fails, read its assertion diff before changing anything: the spec fixes the expected value; change the code, not the expectation, unless the test contradicts the spec (then stop and report).

- [ ] **Step 8: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: every test passes; ruff `All checks passed!`; xarch reports no violation and nothing under `strict:`.

- [ ] **Step 9: Commit**

```bash
git add unlit/cli/commands/snapshot.py unlit/bootstrap/app.py tests/cli/conftest.py tests/cli/commands/test_snapshot.py tests/acceptance/test_export.py
git commit -m "feat: unlit export printing brd's snapshot format 2, --all for every project, --pretty as indented JSON"
```

---

## Self-review (planner)

- **Spec coverage.** Domain records (§1) → Task 1 Steps 1-4. The four port methods, adapters, fakes and adapter tests (§2), `FakeCommentRepo` gaining the card repo and its one construction updated → Task 1 Steps 5-9, 14, 17. `SnapshotService` with the plain/`--all` choice, sync first, `card_trees`, the reads (§3) → Step 15. `ExportBoard`, `Exported`, `ExportBoardResult`, re-exports (§4) → Step 13. Controller constructor and `export` mapping (§5), `app.py` and `helpers.py` constructors → Steps 16-17. Builders `HOME_RECORD`/`AWAY_RECORD`, `wired(registered=...)` → Steps 10, 17. Use-case table with all seven spec rows plus one `--all` escape row, standalone derived status/blockers, scoping, sync-first, missing-root → Step 11. CLI file, its dicts in `brd`'s key orders without `blockers`, `render` JSON vs indented, `outside`/`escaped`, `register` in `app.py` after `board_commands.register` and in `tests/cli/conftest.py` (§6) → Task 2 Steps 3-4. Rendering list (exact string, both pretty flags, empty, non-ASCII, refusals, sent commands, usage errors, help) → Task 2 Step 1. Acceptance list (shape, empty, `--all` from each place, plain outside, no projects, missing root, cross-project/forgotten edges, scope from root and `sub/deeper` with and without `--pretty`, link ref not exported while `show` lists it, sync, `--pretty`/`--human` for both modes, pretty refusal, escaping path, help) → Task 2 Step 6. Error table: every row has a test (usage error in rendering; the rest in acceptance and the use-case table).
- **Refinements within the spec's leeway.** Two tasks instead of one: Task 1 ends with every new port method, fake and name reached by a test (adapter tests and the use-case table), so the gates pass at its end; Task 2 adds only `cli/` and tests. The table's "outside" row uses `ExportBoard(ROOT, False)` → `Outside("/r/home")` as the spec writes it. `asdict` builds the project, issue, tag and ref dicts (field order = `brd`'s key order, pinned by the string comparisons); `comment_dict` from `board.py` builds the comment dict. The `--pretty` branch uses `render(json.dumps(data, indent=2), pretty=True)`, the spec's first option.
- **Placeholders.** None: every code step shows the code; the only conditional instruction (Task 1 Step 19) names the exact file and assertion to add if `xarch` asks for it.
- **Type consistency.** `ProjectRecord(id, name, root_path, created_at)`, `EntityTag(entity_id, tag)`, `StoredRef(src_id, dst_id, origin)`, `ProjectSnapshot(project, cards, issues, documents, comments, tags, refs)`; `CurrentProject.registered()`, `CommentRepo.in_project(project_id)`, `TagRepo.in_project(project_id)`, `RefRepo.explicit_from(project_id)`; `SnapshotService(current, cards, issues, comments, tags, refs, documents).export(cwd, everything)`; `ExportBoard(cwd, everything)`, `Exported(snapshots)`; `BoardController(..., refs, snapshots).export`; `FakeCurrentProject(owner, roots, registered)`, `FakeCommentRepo(cards, comments)`; `wired(registered=...)` — the same names in both tasks.
- **Review Focus.** Each of the five lines names the test that pins it, in the task that owns the code.
<!-- task-pipeline: validated -->
