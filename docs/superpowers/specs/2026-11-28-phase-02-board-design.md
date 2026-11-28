# Phase 02: Port the board — design

Date: 2026-11-28. Status: written while the maintainer was away, under their standing permission
to make judgement calls inside the roadmap's big picture. Roadmap: `docs/roadmap.html`, phase 02.

**(roadmap)** marks what the roadmap or an earlier decision fixes. **(call)** marks the author's
choices, each open to overrule; the costly ones are listed again under "Calls to review".

## Intent

Give `unlit` the board that `brd` is today: cards, blockers, issues, comments, documents, tags,
references, projects, export and import. Same commands, same output. The run engine (phase 03)
will call this board in-process instead of running `brd`.

## Done when

Every `brd` command gives the same output from `unlit`, and an existing `brd` database imports
without loss. **(roadmap)**

"The same output" means: the same JSON envelope and field names, the same `error.type` names, the
same exit codes, the same `--pretty` text. Ids and timestamps differ run to run and are compared
by shape.

## Source being ported

`/home/mtts/Code/brd` at commit `b2635ed`, read-only. 4,985 lines in `src/brd`, 906 in
`src/brd/cli`, 936 tests in 25 files. Its `README.md` is the user-facing description; its tests are
the statement of behaviour. An inventory made for this design is in
`docs/superpowers/specs/2026-11-28-brd-inventory.md`: module map, schema, every command, the
tests by area, and what a port must not lose.

`brd` is not layered: its modules take a raw SQLite connection, commit internally, read the
clock, the environment and files directly, and call each other's private helpers. It cannot be
moved file by file into this repository's architecture. **This phase is a rewrite to the same
behaviour, not a copy.** The behaviour is carried over by porting `brd`'s tests as scenarios.

## Goals

1. Every `brd` command exists in `unlit` with the same arguments, output and exit code.
2. The behaviour `brd`'s tests state is kept, proved by tests in this repository.
3. `unlit import` reads what `brd export --all` writes, with ids, timestamps, comments, tags,
   references and document backups intact.
4. The six operations and the write lock of `docs/project/board-contract.md` can be served
   in-process by this module's controller (the connection itself is roadmap item 4.4).

## Non-goals

- Changing any board behaviour. Oddities are ported as they are and listed in the report.
- Reading `brd`'s database file directly, or its legacy formats (see Approaches).
- The engine-facing board interface and its fake (roadmap item 3.7), or wiring the engine to this
  board (4.4).
- Card-shape rules for milestones (phase 05).
- Touching the `brd` repository or `brd`'s data.

## Anti-goals

- A port that passes its own tests but answers differently from `brd` on a command a skill uses.
- Loosening the architecture to fit `brd`'s shape: no baseline, no dropped guard, no part made
  untested. The one approved profile change is the acceptance tier below.
- SQL or file access outside `adapters/` and `platform/`; the clock, ids or environment read
  outside `bootstrap/` and `platform/`.

## Constraints

- The architecture of phase 01: the `cli` profile's rings, `xarch check --strict` clean at every
  subtask, no `#` comments, tests in the tier their folder gives them. Read `AGENTS.md`,
  `docs/project/architecture.md` and `docs/project/testing.md` before writing code.
- Every subtask is verified alone by `uv run pytest -q`, `uv run ruff check` and
  `uv run xarch check --strict`. xarch refuses a port nothing names, a fake no test names and a
  file no test of its tier reaches, so **a subtask is a vertical slice**: a use case with its
  domain, port, adapter, command and tests together. A layer on its own cannot land green.
- Python 3.13. No new runtime dependency: SQLite through the standard library's `sqlite3`.
  **(call)** `sqlmodel` is allowed by the profile but adds nothing here and would change the SQL.

## Approaches

**How to bring the code over**

| | Verdict |
|---|---|
| **Rewrite into the rings, port the tests as scenarios** | **Chosen (call).** The only one the architecture accepts. Costs more than a copy; pays in a board the engine can call through a controller. |
| Copy `brd` into one folder and exempt it | Refused by xarch (`closed-tree`), and exempting it is the loosening the anti-goals forbid. |
| Keep `brd` as a dependency and wrap it | No port at all; the roadmap's point is one package. |

**How to prove "the same output"**

| | Verdict |
|---|---|
| **An acceptance test tier, through the real wiring on a temporary store** | **Chosen (call).** `brd`'s CLI tests become acceptance tests here. Needs a project-owned profile: roadmap item 3.6, brought forward and limited to this one tier. Tried in a scratch project: `xarch profile check` reports the copy "no looser than cli" and `check --strict` stays clean. |
| Rendering tests only | They inject a mock controller and may not assert an exit code; they cannot show a command works end to end. |
| A script that runs `brd` and `unlit` side by side | Useful for the parity run of phase 04 (item 4.1); not a test the suite can run without `brd` installed. |

**How an existing board comes over (item 2.3)**

| | Verdict |
|---|---|
| **`unlit import` of a `brd export --all` snapshot** | **Chosen (call).** `brd` already writes a lossless snapshot (format 2: projects, cards, issues, documents with content, comments, tags, explicit references). Import is a `brd` command that has to be ported anyway. |
| Read `brd.db` directly | A second reader of a schema owned by another tool, for a one-time move. |
| Port `brd`'s legacy migrations (`consolidate.py`, schema versions 1 to 4, v1 tree import) | Dropped. `unlit` starts a new store; nobody has an old `unlit` store. Import still accepts the snapshot shapes `brd import` accepts (format 2, format 1, a bare tree list, a full envelope). |

## Decisions

### Shape

- Two modules **(call)**: `projects` (the registry: which folder is which project) and `board`
  (everything a project holds). `board` learns the current project through a port of its own,
  filled by an adapter that wraps the `projects` controller, as `architecture.md` section 6 shows.
- Board commands sit at the top level, as in `brd`: `unlit add`, `unlit tree`, `unlit issue open`
  **(call)**. `profile` stays a group. This makes the later alias `brd` → `unlit` (item 4.2) a
  rename, and keeps the commands short for agents.
- One SQLite file, `$XDG_DATA_HOME/unlit/unlit.db` (default `~/.local/share/unlit/unlit.db`),
  document backups in `docs/` beside it **(call)**. `brd`'s own data is never read or written.
- The schema is `brd`'s schema version 5, created as this store's version 1 by a migration in
  `bootstrap/migrations/`: same tables, checks, indexes and triggers, WAL, foreign keys on,
  `BEGIN IMMEDIATE` for writes that must not interleave. Later changes are new migration files.
- `bootstrap/` reads the environment once (`XDG_DATA_HOME`, `HOME`, the comment author) into a
  settings object and builds the app from it: `build_app(settings)`. Tests build it with a
  temporary folder. The comment author default keeps `brd`'s order with a new first name:
  `--author`, then `$UNLIT_AUTHOR`, then `$BRD_AUTHOR`, then the login name **(call)**.
- The clock and new ids come through two kernel ports with platform implementations and fakes, so
  scenarios can state timestamps and ids. The working directory is read in `cli/` and passed in.

### Behaviour that must survive

Taken from `brd`'s tests and README; each has scenarios to port.

- **Status.** Stored: `todo`, `in_progress`, `done`, `merged`, `canceled`, `archived`. `blocked` is
  derived, never stored, and refused on update. A `todo` card reads `blocked` when a blocker is
  not found, is an open issue, or is a card not released; or when its parent reads `blocked`.
  Released means `done`, `merged`, `canceled` or `archived`, or a card with children all of
  which are released. Cycles are refused on write and fail closed on read.
- **Ids** are full uuid4 strings, matched exactly. There is no prefix matching.
- **`tree`**: roots are the project's parentless cards by creation time; children by creation
  time; each node carries the derived status, `blocked_by` and `blockers`; `tree ID` answers a
  one-element list.
- **`next`**: oldest first; whole-board mode leaves out cards with children; `--parent` lists
  ready direct children; `--limit` applies after the filter.
- **Scope.** A command acts on the current project, found as the deepest registered folder at or
  above the working directory. A foreign id is refused with the owning project's name. Blocker and
  reference targets may be in another project; `show` is global. Edges to something forgotten
  read "not-found" and reconnect if the id returns.
- **Comments**: author default order above; body `-` reads standard input; an empty body is
  refused; ownership is checked before capability.
- **Documents**: a Markdown file inside the project root; a stem unique per project without
  regard to case; a backup refreshed whenever the source's hash differs on read; states `ok`,
  `updated`, `missing`, `lost`; the only command that writes into the repository is
  `doc restore`.
- **Links**: `[[id]]`, `[[stem]]`, `[[target|alias]]`, `[[target#heading]]`, ignored inside code;
  link references are rebuilt from an entity's text and its comments on every change.
- **Export and import**: format 2; import validates before writing, writes in one transaction,
  replaces a non-empty project only after confirmation (`--yes`, or an interactive yes; with no
  terminal and no `--yes` nothing is written).
- **Output**: one JSON line on standard output, errors included; `error.type` is `brd`'s error
  class name (`CardNotFoundError`, `EntityNotFoundError`, `InvalidStatusError`,
  `EmptyCommentError` and the rest); exit 0 or 1; `--pretty` and `--human` both give `brd`'s text
  rendering, glyphs included; `export --pretty` gives indented JSON; `prompt` prints its snippet
  raw. The `prompt` snippet and the help epilog say `unlit` where `brd`'s say `brd`.

### Tests

- Domain rules (status, cycles, tag and link parsing): unit tests, one table per rule.
- Each use case: one Given/When/Then table over the controller with fakes, a row per `Result`
  variant.
- Each adapter: unit tests against a real SQLite file in a temporary folder.
- Each command: rendering tests for what is shown, and acceptance tests for the command end to
  end. `brd`'s CLI tests (`test_cli*.py`, `test_project_scope.py`, `test_cli_leak_guard.py`) are
  the list of acceptance scenarios to carry over.
- A scenario of `brd` that has no place here (a legacy migration) is listed in the story's report
  as not ported, with the reason.

## The stories

In dependency order. Each subtask is a vertical slice that passes the three gates alone.

1. **Foundations.** The project-owned profile with the acceptance tier; `build_app(settings)`;
   the clock and id ports; the SQLite client, the store's location and the first migration;
   acceptance tests for the `profile` commands (closing phase 01's exit-code gap).
2. **Projects.** `init` (with `--name`, `--relink`), `projects`, `forget`, `purge`; finding the
   current project. Needs 1.
3. **Cards.** `add`, `show`, `list`, `update`, `delete`, `block`, `unblock`, `tree`, `next`, with
   the derived status and both renderings. Needs 2.
4. **Issues and comments.** `issue open/list/update/close/reopen`, issues as blockers;
   `comment add/list/delete`; `show` and `delete` for issues. Needs 3.
5. **Documents, tags and references.** `doc add/list/update/restore`, `tag add/remove/list`,
   `ref add/remove`, links and their reindexing; `show` and `delete` for documents. Needs 4.
6. **Export and import.** `export [--all]`, `import FILE [--yes]`, including a snapshot written by
   `brd`. Needs 5.
7. **Parity and the agent-facing text.** `prompt`, the help epilog, the README's board section,
   and a sweep of `brd`'s CLI tests against the acceptance suite for anything still missing.
   Needs 6.

Stories 4 and 5 are chained, not parallel, because link references are rebuilt from comments and
issue bodies.

## Calls to review

1. **`--pretty` means two things.** On board commands it gives `brd`'s human text; on `profile`
   commands (phase 01) it gives indented JSON, as `am` does. Parity is this phase's test, so both
   stay. One meaning has to win before phase 04.
2. **Legacy `brd` formats are not ported** (the pre-single-database layout, schema versions 1 to
   4). Anyone on an old `brd` upgrades `brd` first, then exports.
3. **Top-level commands**, not `unlit board ...`.
4. **A new store** under `unlit/`, filled by import, rather than adopting `brd.db` in place.
5. **The acceptance tier** changes the architecture profile from the bundled `cli` to a
   project-owned copy. Nothing is loosened; `xarch` reports the copy as no looser.

## Left to the builder

- File and class names inside the rings, by `xarch where` and the naming table of
  `architecture.md`.
- How the SQL is split between repositories, and how many `Result` variants a use case needs.
- The wording of `--pretty` output where `brd`'s tests do not pin it.
