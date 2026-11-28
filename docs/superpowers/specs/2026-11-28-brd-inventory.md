# brd inventory (/home/mtts/Code/brd), read-only. Verified: `pytest` = 936 passed in ~17s.

## 1. Dependencies and packaging (pyproject.toml, 47 lines)
- name `brd` 0.1.0; build backend hatchling (L40-41); wheel packages `src/brd` (L45).
- requires-python `>=3.12` (L21); .python-version = 3.12.
- Runtime deps: only `typer>=0.27.2` (L23). Dev group: `pytest>=9.1.1` (L28). uv.lock present.
- Entry point: `[project.scripts] brd = "brd.cli:app"` (L37).
- NO `[tool.pytest]` / pytest config, NO markers registered, no ruff/mypy config. Tests import as `tests.*` (tests/__init__.py exists; rootdir import).
- CI: .github/workflows/publish.yml only (on release: uv sync, uv run pytest, uv build, PyPI trusted publish).
- Stdlib-only otherwise (sqlite3, hashlib, uuid, getpass, tempfile, re, dataclasses).
- HACKING.md (7 lines) is stale: mentions `cli.py` single file, no `.brd` etc. README.md 190 lines is the real doc. docs/superpowers/{specs,plans}/ hold design docs (2026-09-17-brd-cli-design.md etc.), gitignore-excluded from sdist.

## 2. Module map (src/brd, 4,985 lines in modules + cli 906)
I/O legend: SQL=sqlite, FS=filesystem, CLK=clock, ENV=environment, IO=stdin/stdout/stderr, SUB=subprocess (none anywhere).

| file | lines | holds | imports (brd) | purity |
|---|---|---|---|---|
| __init__.py | 0 | empty | - | pure |
| errors.py | 131 | BrdError hierarchy (33 classes) | - | pure |
| models.py | 20 | dataclasses Project, Card | - | pure |
| links.py | 79 | `[[wikilink]]` parse/render (skips code fences/inline code); LinkToken | - | pure |
| output.py | 49 | ok/error envelopes, render_tree_text, print_result | - | IO (print) only; envelope builders pure |
| prompt.py | 20 | SNIPPET text for `brd prompt` | - | pure |
| paths.py | 34 | data_dir (mkdir!), master_db_path, brd_db_path, docs_dir, project_db_path (sha256 of root), project_docs_dir | - | ENV+FS |
| db.py | 729 | connect (WAL, busy timeout 10s, FK on), full schema DDL, migrations v1-v5, project CRUD, card CRUD, edges, `in_project` scope join, owner_of, docs_dir(conn) | errors, models | SQL (+ time.sleep in WAL retry, FS via PRAGMA database_list) |
| entities.py | 92 | kind registry (COMMENTABLE/TAGGABLE/BLOCKERS/REF_SOURCES), kind_of, require*, title_of, summary, delete | db, errors, models | SQL |
| core.py | 433 | card logic: resolve_status (derived blocked), blockers_of, cycle checks, create/update/delete card, block/unblock, next_cards, build_tree, import_tree (v1 legacy) | db, entities, refs, models, errors | SQL + CLK (`_now`) + uuid |
| issues.py | 151 | Issue dataclass, open/update/close/reopen/list, blocks_of | core, db, entities, refs, errors | SQL+CLK |
| comments.py | 81 | Comment dataclass, add/list/delete, resolve_author | db, entities, refs, errors | SQL+CLK+ENV(BRD_AUTHOR)+getpass |
| tags.py | 70 | tag normalize (pure), add/remove/for_entity/counts | db, entities, errors | normalize pure; rest SQL |
| refs.py | 159 | [[link]] resolution, reindex, reindex_mentions, explicit refs add/remove, outgoing/incoming | db, entities, links, errors | SQL + FS (reads doc backups) |
| documents.py | 269 | Document, SyncResult, add/sync/sync_all/update/restore/delete; backup files, sha256 | db, entities, refs, tags, errors | SQL+FS+CLK (+ Path.cwd) |
| views.py | 98 | assemble JSON dicts: card_detail, issue_detail, document_summary/detail, detail(any id) | comments, core, db, documents, entities, issues, refs, tags, errors, models | SQL+FS (detail() syncs docs) |
| pretty.py | 116 | --pretty text renderers (render_detail/list/comments, text) | db, entities, links, refs | SQL reads |
| master.py | 243 | connect() (migrate-on-first-use), init/relink/forget/list projects, resolve_project (cwd -> deepest root), registry_count, purge_all | consolidate, db, paths, models, errors | SQL+FS+CLK+IO(stderr notice)+ENV |
| consolidate.py | 229 | one-time legacy (master.db + per-project boards) -> brd.db migration; retire() renames *.migrated | db, paths, errors, models | SQL+FS |
| snapshot.py | 576 | export_projects/export_project, `load` (import v1/v2/tree list), placement, replacement+confirm, validation, one-txn write | core, db, documents, entities, issues, master, refs, errors, models | SQL+FS (backup writes) ; no clock except core._now |
| cli/__init__.py | 4 | `app` + imports submodules to register | cli._app, cli.* | - |
| cli/_app.py | 108 | Typer `app`, GUIDE epilog, pretty_option, Ctx, fail, open_project (Path.cwd), run() | master, output, errors, models | CLI shell (IO, cwd, SQL) |
| cli/cards.py | 210 | add show list update delete block unblock tree next | core, db, documents, entities, issues, output, views, pretty, cli._app, errors | CLI |
| cli/project.py | 110 | prompt init projects forget purge | master, output, prompt, cli._app, errors | CLI (typer.confirm, cwd) |
| cli/snapshot.py | 145 | export import (+ tty/confirm logic, _run_global) | db, master, output, snapshot, cli._app, errors | CLI (sys.stdin.isatty, file read) |
| cli/issues.py | 87 | `issue` group | issues, views, pretty, cli._app | CLI |
| cli/comments.py | 58 | `comment` group (reads stdin for body "-") | comments, views, pretty, cli._app | CLI |
| cli/docs.py | 97 | `doc` group | documents, tags, views, pretty, cli._app | CLI |
| cli/refs.py | 37 | `ref` group | refs, cli._app | CLI |
| cli/tags.py | 54 | `tag` group | tags, cli._app | CLI |

Pure (no I/O): errors, models, links, prompt, tags.normalize, output envelope builders, records/dataclasses. Layering smell for a port: core.py imports refs; issues imports core; snapshot imports master (cwd resolution) and calls private helpers `core._flatten_tree`, `core._now`, `documents._check_unique/_write_backup/_hash`; domain modules take a raw `sqlite3.Connection` and commit internally (no repository/service split); `views.detail` and `documents.sync` do FS reads/writes during "reads"; refs.reindex reads backup files from FS; clock is called directly (`datetime.now`, tests monkeypatch `core._now`).

## 3. Storage
- NO `.brd` marker anymore (README L"Older versions also wrote a .brd marker ... brd now ignores both"). Project discovery = registry row in brd.db: `master.resolve_project(conn, cwd)` (master.py L95-103) resolves cwd then all parents, picks the registered `root_path` with longest length (`db.deepest_project`, exact IN match). Nested projects allowed. Not found -> ProjectNotFoundError "no registered project at or above <dir>; run `brd init` there".
- DB path: `$XDG_DATA_HOME/brd/brd.db` else `$HOME/.local/share/brd/brd.db` (paths.py L5-17). Doc backups: `<data_dir>/docs/<doc_id>.md` (`db.docs_dir(conn)` = dir of main DB file + "docs"). `paths.data_dir()` mkdirs on every call. Legacy: master.db, projects/<sha256(root)>.db, <hash>.docs/.
- Connection (db.py L12-38): sqlite3 timeout 10s, row_factory Row, `PRAGMA journal_mode=WAL` with retry loop on "locked", `PRAGMA foreign_keys=ON`.
- Locking: SQLite only. `BEGIN IMMEDIATE` for migration (master._set_up L44-73, db.migrate_project) and `relink_project` (master L106); busy timeout 10s; concurrent first-run tested with threads. No file locks, no lock for docs backups (atomic tmp+os.replace write).
- Versioning: `PRAGMA user_version`; `SCHEMA_VERSION = 5`, `SINGLE_DB_VERSION = 4` (db.py ~L100-105). Migration chain `_migrate_to_v1.._v5`; fresh install runs `init_brd_schema` (= v1..v4 with no project + upgrade to v5). v2 and v3 rebuild `cards` to widen status CHECK (v3 adds `archived`). v4 adds projects, project_id to entities/documents, drops FKs on edge targets, indexes, triggers. v5 adds index `cards_parent`. After migrate: PRAGMA foreign_key_check.
- Schema at v5 (db.py L101-215, 306-348):
  - `projects(id TEXT PK, name NOT NULL, root_path NOT NULL UNIQUE, created_at NOT NULL)`
  - `entities(id TEXT PK, kind CHECK in ('card','issue','document'), project_id NOT NULL FK projects ON DELETE CASCADE)`; index `entities_project(project_id, kind)`
  - `cards(id PK FK entities CASCADE, title NOT NULL, description, status CHECK in (todo,in_progress,done,merged,canceled,archived), parent_id FK cards(id), created_at, updated_at)`; index `cards_parent(parent_id, created_at)`
  - `blocked_by(card_id FK entities CASCADE, blocks_on_id [NO FK], PK(card_id, blocks_on_id))`; index `blocked_by_target(blocks_on_id)`
  - `issues(id PK FK, title, body, status CHECK in (open,closed), close_reason CHECK in (resolved,wontfix,duplicate) nullable, created_at, updated_at)`
  - `documents(id PK FK, project_id NOT NULL, title, source_path, stem COLLATE NOCASE, content_hash, created_at, updated_at, UNIQUE(project_id, source_path), UNIQUE(project_id, stem NOCASE))`
  - `comments(id PK, entity_id FK entities CASCADE, author, body, created_at)`
  - `tags(entity_id FK CASCADE, tag, PK(entity_id, tag))`
  - `refs(src_id FK entities CASCADE, dst_id [NO FK], origin CHECK in ('explicit','link'), PK(src_id,dst_id,origin))`; index `refs_target(dst_id)`
  - Triggers: `{cards,issues,documents}_register_entity` BEFORE INSERT (auto-insert entities row; note: the project_id NOT NULL means raw inserts need insert_entity first); `documents_project_insert/_update` (doc project must equal entity project); `cards_parent_project_insert/_update` (parent in same project).
  - Dangling edge targets are intentional (cross-project / forgotten project => "not-found"); deletion removes incoming edges explicitly (`db.delete_incoming_edges`).
- master.py (243): connection factory with migrate-on-demand + legacy notice on stderr; project registry ops (init upsert by root_path keeps id/created_at, relink, forget x3, list, purge). snapshot.py = export/import (section 5). consolidate.py (229) = one-time legacy -> brd.db consolidation: copies TABLES in order, duplicate-id check, copies doc backups, renames old files `*.migrated` (+ -wal/-shm), reports "brd: migrated N projects into brd.db ..." and "skipped K unregistered board files". Can be dropped in a port with no legacy users (it, master._set_up branch, db v1-v3 migrations, _migrate_to_v4, core.import_tree, paths legacy fns, test_migration/test_single_db_migration ~1,137 test lines).

## 4. Domain concepts
- Ids: `str(uuid.uuid4())` full 36-char for cards, issues, documents, comments; projects via db.new_project_id (uuid4). NO prefix matching anywhere; all lookups exact. `[[<id>]]` link targets are parsed with `uuid.UUID()` (so any uuid spelling is normalized to canonical form). Project ids can be any string in imports.
- Entity kinds (entities.py L14-17): card, issue, document. Capability sets: COMMENTABLE={card,issue}; TAGGABLE={document}; BLOCKERS={card,issue}; REF_SOURCES={card,issue,document}. Comments, tags and refs are not entities themselves.
- Card: id, title, description?, status, parent_id?, created_at, updated_at (ISO UTC `datetime.now(timezone.utc).isoformat()`). Stored statuses: todo, in_progress, done, merged, canceled, archived. `blocked` is derived, never stored; `update --status blocked` -> InvalidStatusError.
- Derived status (core.resolve_status L24-58): non-`todo` returns stored. `todo` becomes `blocked` if any blocker is: not-found; an open issue; a card not "released"; or if the parent resolves to `blocked`. Released = resolved status in {done,merged,canceled,archived} OR has children and all children released (container release). Documents never block. Cycle guard returns fail-closed.
- blockers_of / `blockers` entries: {id, kind, project{id,name}|None, title, status, released}; not-found -> kind/project/title None, status "not-found", released False. `blocked_by` = ids in same order (insertion order, no ORDER BY; blocked_by rowid order).
- Parent/child: card parent must be a card in the same project (require_card + SQL trigger). Cycle prevention for parent (would_create_parent_cycle) and blockers (would_create_block_cycle DFS; includes a blocker chain only through cards since issues have no blockers). `update --clear-parent` uses sentinel `core.CLEAR_PARENT`. Children ordered by `created_at`. Delete card with children without --cascade -> CardHasChildrenError; cascade deletes recursively, returns ids deleted children first then the card.
- Blockers may belong to another project (cards or issues); the blocked card must be in current project. `issue open --blocks <card>` may block any project's card. Deleting an entity removes edges pointing at it.
- Issue: id,title,body?,status open|closed,close_reason resolved|wontfix|duplicate|None,created_at,updated_at. close default reason "resolved"; reopen clears reason. Closed issue (any reason) releases blocked cards.
- Document: id,title,source_path (POSIX relative to root),stem (case-insensitive unique per project),content_hash sha256,created_at,updated_at; backup bytes stored outside DB. source_state: ok | updated | missing | lost.
- Comment: id, entity_id, author, body, created_at. Author default: `--author` > `$BRD_AUTHOR` > `getpass.getuser()` (comments.resolve_author). Empty/whitespace body -> EmptyCommentError. Body "-" reads stdin.
- Tags: only on documents; normalize = strip, drop leading '#', lowercase, regex `^[a-z0-9][a-z0-9_/-]*$`; InvalidTagError otherwise. add is INSERT OR IGNORE; list ordered by tag.
- Links/refs: `[[target]]`, `[[target|alias]]`, `[[target#heading]]` (heading stripped); ignored inside fenced (``` / ~~~) and inline code. Target = uuid (any entity on board) or doc stem (current project only; `a/b/c.md` normalized to `c`; case-insensitive). refs rows origin='link' are rebuilt by `reindex` from entity's own text (card description/issue body/document backup) + all its comments; origin='explicit' from `brd ref add`/`issue open --ref`. Self links ignored; explicit self ref -> SelfReferenceError. Cross-project edges allowed.
- Projects: id, name (default = dir name), root_path (unique), created_at. Entities are scoped via `entities.project_id`; `db.in_project(col)` is the standard scoping JOIN. Commands act only on the current project (foreign ids raise `... in this project; it belongs to project NAME (ID)`), except `show`, `ref`/`block` targets, export --all.

## 5. CLI (Typer app `brd`, no_args_is_help; epilog GUIDE in cli/_app.py L13-44)
Global per-command flag: `--pretty` / `--human` (bool). 
Output convention: stdout one line JSON envelope `{"ok": true, "data": ...}` or `{"ok": false, "error": {"type": "<ClassName>", "message": "..."}}` (output.py L5-10; dataclasses serialized via asdict). Exit code 0 ok, 1 for any BrdError (type = exception class name), also `UsageError` envelope (forget with both args) and `Aborted`. Typer's own usage errors exit 2 (not wrapped). Errors print to stdout, not stderr. --pretty: error -> `Error (Type): msg`; success -> command-specific renderer else `str(data)`. Stderr used only for migration notice and import replacement lines.
Commands:
- Project/global: `init [--name] [--relink OLD-ROOT-OR-ID]` register cwd (idempotent, keeps id; relink moves existing project); `projects` list; `forget [PATH] [--project ID]` (path vs --project mutually exclusive); `purge [--yes]` delete entire data dir (never migrates; typer.confirm); `prompt` print CLAUDE.md snippet (raw text, no envelope).
- Cards (cli/cards.py): `add --title [--description] [--parent ID] [--blocked-by ID ...]`; `show ID` (any entity, global, syncs docs); `list [--status] [--parent]` (returns card_detail dicts); `update ID [--title --description --status --parent --clear-parent]`; `delete ID [--cascade]` (card/issue/document; returns {"deleted":[ids]}); `block ID --by ID`; `unblock ID --by ID` (both return card_detail); `tree [ID]` (nested dicts: id,title,description,status(derived),blocked_by,blockers,created_at,updated_at,children; roots ordered by created_at; --pretty draws ├── └── lines `title [status] (id)`); `next [--limit N] [--parent ID]` (todo cards that resolve to todo and, in whole-board mode, have no children; oldest first; with --parent, ready direct children incl. containers).
- `issue`: `open --title [--body] [--ref ID ...] [--blocks ID ...]`; `list [--status open|closed]`; `update ID [--title --body]`; `close ID [--reason resolved|wontfix|duplicate]`; `reopen ID`.
- `comment`: `add ID BODY|- [--author]`; `list ID`; `delete COMMENT_ID`.
- `doc`: `add PATH [--title] [--tag ...]`; `list [--tag ... (all must match)] [--missing]`; `update ID [--path NEW] [--title]`; `restore ID [--force]`.
- `tag`: `add ID TAG...`; `remove ID TAG...`; `list [ID]` (counts per tag when no id).
- `ref`: `add SRC DST`; `remove SRC DST` (explicit only).
- `export [--all]`: v2 snapshot `{"brd_export": 2, "projects":[{project, cards(tree w/o blockers), issues, documents(with content), comments, tags, refs(explicit only)}]}`; --pretty = indent=2 JSON (not text). `import FILE [--yes]`: accepts v2, v1 (`brd_export`:1), bare `brd tree` list, and the full envelope. --pretty prints summary text.
Error classes (errors.py, all subclass BrdError(Exception)): ProjectNotFoundError, ProjectAlreadyExistsError, MigrationError, CycleError, InvalidStatusError, CardAlreadyExistsError, EntityAlreadyExistsError, CardHasChildrenError, EntityNotFoundError, CardNotFoundError(EntityNotFoundError), IssueNotFoundError(EntityNotFoundError), DocumentNotFoundError(EntityNotFoundError), CommentNotFoundError, EmptyCommentError, DuplicateStemError, DuplicatePathError, PathOutsideProjectError, NotMarkdownError, DocumentSourceNotFoundError, DocumentContentLostError, RestoreConflictError, NotTaggableError, NotCommentableError, InvalidBlockerError, InvalidTagError, InvalidCloseReasonError, SelfReferenceError, ImportFormatError, ImportReadError, ProjectNotEmptyError, ProjectRootNotFoundError, Aborted. (Also non-BrdError "UsageError" envelope string in forget.)

## 6. Tests (tests/, 6,... lines; 25 test files, 936 tests, ~17s, pytest default config)
- conftest.py (32): env `_TYPER_FORCE_DISABLE_TERMINAL=1`; fixture `pconn` (tmp db.connect + db.migrate_project(PROJECT)); fixture `project` (sets XDG_DATA_HOME to tmp, deletes BRD_AUTHOR, makes repo dir, chdir, runs `brd init`). cli_helpers.py: `invoke/ok/err/human` using typer CliRunner. factories.py: PROJECT, OTHER_PROJECT, add_project, make_card/make_issue/make_document (direct SQL).
- Counts (tests / lines): test_cli 96/1336; test_core 100/996; test_db 63/905; test_project_scope 66/996 (parametrized cross-project refusals); test_master 54/923; test_snapshot 61/1283; test_single_db_migration 30/724; test_migration 21/413; test_documents 27/281; test_refs 16/156; test_issues 15/128; test_cli_app 14/214; test_output 11/98; test_cli_docs 10/93; test_cli_issues 9/73; test_cli_social 9/74; test_comments 8/71; test_entities 8/73; test_paths 8/63; test_prompt 7/81; test_tags 6/47; test_pretty 5/54; test_links 4/53 (parametrized); test_models 4/60; test_cli_leak_guard 2 funcs but heavily parametrized (mode x command x cwd x side, 210 lines) generates many cases.
- Style: core/db/domain tests call functions directly with `pconn`; CLI tests via CliRunner in-process with real SQLite files under tmp_path. Only `@pytest.mark.parametrize` used; no custom markers/skip.
- Monkeypatching: `core._now`, `db.connect`, `db._migrate_to_v4`, `consolidate.migrate`, `documents._check_unique`, `comments.getpass.getuser`, `cli.snapshot._stdin_is_tty`-style tty stand-in. Environment-dependent: XDG_DATA_HOME/HOME/BRD_AUTHOR, chdir, getpass user; test_migration uses threading.Barrier with 4 threads on concurrent migration (slowest ~0.2s); tests depend on SQLite behavior (WAL, triggers), `_TYPER_FORCE_DISABLE_TERMINAL` for help text assertions. No network, no subprocess. Nothing slow (max 0.21s).

## 7. Things a port must not lose
- `status` is authoritative; `blocked` derived: blocker not-found => blocked; open issue blocks regardless of how closed later; container blocker released only when all children released ("blocking a story waits for all children even while status reads todo"); a card whose parent is blocked is blocked; cycles fail closed. Documents never block.
- `next`: oldest first (created_at), whole-board mode excludes cards with children (containers), `--parent` mode includes direct children only; `--limit` applied after filter.
- `tree`: roots = parentless cards of current project ordered by created_at; children ordered by created_at; each node carries derived status, blocked_by, blockers (blockers dropped when exporting); `tree ID` returns a one-element list rooted at that card. Pretty renderer exact glyphs.
- Cross-project: operations scoped to current project; targets of block/ref may be any project; `show` global with project label; forgetting a project leaves foreign edges as "not-found" that reconnect when ids return; edge targets deliberately have no FK.
- Ids: full uuid4 only, exact match; no prefix matching (README/design never claim it).
- init idempotent (keeps id/created_at, only renames); init writes nothing in repo; resolve project = deepest registered ancestor; relink accepts id or old root path (normpath, not resolve) and refuses if target root already taken (ProjectAlreadyExistsError).
- Comment author default order; body "-" stdin; ownership checked before capability (foreign doc reported as foreign); empty-body error after ownership.
- Tags normalization + all validated before any write; `doc list --tag` ANDs.
- Documents: path must be inside root, .md, exists; stem unique case-insensitively per project (DuplicateStemError message mentions [[stem]]); backup refreshed whenever hash differs on read (sync), source missing -> serves backup with state "missing", neither -> "lost"; restore no-op if source hash equals, refuses differing source without --force; brd never writes repo files except `doc restore`; delete keeps source file; backups written atomically via tmp+os.replace; `show`/`export` sync owning project's docs first (so backlinks are fresh).
- Links: code spans/fences ignored; alias and #heading handling; link refs fully rebuilt on each text change (comments included) and sorted; `reindex_mentions` when documents are added/renamed; pretty rendering `[[alias or title]]` or `[[x]] (unresolved)`; refs ordering `ORDER BY origin, id`.
- Export/import: v2 format, v1 and tree-list and envelope accepted; import preserves ids/timestamps/backups; `blocked` status in snapshots stored as `todo`; single-entry snapshot lands in cwd project (registers cwd if needed, keeps recorded id unless taken); multi-entry placed by project id else recorded root (must exist & be absolute dir) else error listing all missing; existing target replaced only after confirmation (--yes, or interactive y/N default no; no tty and no --yes => ProjectNotEmptyError, nothing written); validation before writes, single transaction, backups rolled back on failure; links reindexed after commit; report has per-project counts, `removed`, `not_found_edges`; re-importing own export is a no-op-equivalent; source_path validation (relative, no `..`, .md); duplicate path/stem checks use ASCII-only NOCASE folding.
- Migration: one-time legacy consolidation (see section 3) and notices on stderr; `purge` and `--help`/`prompt` must work without migrating.
- Output: JSON envelope one line to stdout even for errors; `type` is the exception class name; exit 1; --pretty/--human aliases; `export --pretty` prints indented JSON; `prompt` prints raw snippet.
- GUIDE epilog text and prompt SNIPPET are part of the product (agent-facing), tested in test_prompt/test_cli_app.
- SQL-level guarantees (CHECKs, triggers, FKs with ON DELETE CASCADE, foreign_keys=ON per connection) back several errors; tests rely on raw-insert helpers.

## 8. Natural seams (dependency order; sizes src lines / test lines)
1. Foundations: errors.py, models.py, output.py (envelopes, tree text), links.py, prompt.py, tags.normalize, paths.py. ~350 src. Tests: test_models, test_output, test_links, test_prompt, test_paths, part of test_tags (~330 lines, ~40 tests). Pure; port first.
2. Storage core: db.py (connect, schema v5 DDL, project/card/edge queries), entities.py. ~820 src. Tests: test_db (905), test_entities (73). Decide here whether to keep v1-v4 migrations (recommend collapsing to a v5 baseline if no legacy users).
3. Card domain: core.py (resolve_status, blockers, cycles, CRUD, next, tree), requires refs.reindex stub or move refs earlier. ~430 src. Tests: test_core (996), parts of test_project_scope. Highest logic density.
4. Text graph: refs.py, issues.py, comments.py, tags.py (db parts), documents.py (FS + backups). ~730 src. Tests: test_refs, test_issues, test_comments, test_tags, test_documents (~690 lines, ~75 tests). refs <-> core circularity (core calls refs.reindex) must be resolved by the layering.
5. Project registry: master.py (without consolidate), resolve_project, init/relink/forget/purge, paths. ~200 src. Tests: test_master (923), test_cli_app parts.
6. Read models/rendering: views.py, pretty.py. ~215 src. Tests: test_pretty, parts of test_cli.
7. Snapshot: snapshot.py export/import (+ confirm callback abstraction). ~580 src. Tests: test_snapshot (1283), test_project_scope import cases.
8. CLI + legacy migration: cli/* (906 src), consolidate.py (229) and legacy v1-v4 DB migrations if retained. Tests: test_cli (1336), test_cli_social, test_cli_docs, test_cli_issues, test_cli_app, test_cli_leak_guard (210, parametrized), test_single_db_migration (724), test_migration (413), rest of test_project_scope (996). Port last; consolidate/migrations optional.
