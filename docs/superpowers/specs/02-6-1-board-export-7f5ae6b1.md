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
