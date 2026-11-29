# 02.7.3 docs: the board in the README — spec

Card `7a63189c`, story 7 (Parity and the agent-facing text) of phase 02, third subtask. Built on `1fa8c5a` (stories
1-6, `prompt` and the help epilog (02.7.1), and the parity sweep (02.7.2) are all present). Parent design:
`docs/superpowers/specs/2026-11-28-phase-02-board-design.md` (cited as *design*, by line). Source of structure only:
`/home/mtts/Code/brd/README.md` at `b2635ed`, read-only (cited as `brd:README.md`).

## Intent

`README.md` gets a board section that tells a person or an agent how to use the board `unlit` ships today: register a
project, work with cards, issues, comments and documents, export and import, where the data lives, and how to move a
board over from `brd`. Every claim in it is **written from the implementation** (`unlit/cli/commands/`,
`unlit/bootstrap/`) and every example command was run against a temporary data folder before it was written down. The
design is not the source: where the design and the code differ, the README says what the code does.

This is a documentation change only. No code, test, profile or other doc changes (the card: "No tests of its own").

## Inherited constraints

| Constraint | Source |
|---|---|
| The README's board section is part of story 7 | design l. 188-190 |
| Board commands are top level (`unlit add`, `unlit issue open`), `profile` stays a group | design l. 108-110 |
| One store, `$XDG_DATA_HOME/unlit/unlit.db` (default `~/.local/share/unlit/unlit.db`), document backups in `docs/` beside it; `brd`'s data is never read or written | design l. 111-112; `unlit/bootstrap/settings.py:18-27`; `unlit/bootstrap/app.py:67-68` |
| Comment author: `--author`, then `$UNLIT_AUTHOR`, then `$BRD_AUTHOR`, then the login name | design l. 118-119; `unlit/bootstrap/settings.py:6` |
| Statuses, derived `blocked`, released, cycles | design l. 127-131 |
| Ids are full uuids, no prefix matching | design l. 132 |
| Scope: deepest registered folder at or above cwd; `show` global; foreign blockers allowed | design l. 138-141 |
| Documents: `.md` inside the root, stem unique ignoring case, states `ok`/`updated`/`missing`/`lost`, only `doc restore` writes into the repo | design l. 144-147 |
| Links `[[id]]`, `[[stem]]`, `[[target|alias]]`, `[[target#heading]]`, ignored inside code | design l. 148-149 |
| Export format 2; import validates before writing; replaces a non-empty project only after `--yes` or an interactive yes | design l. 150-152 |
| Output: one JSON line, `error.type`, exit 0/1; `--pretty`/`--human` give text on board commands | design l. 153-156 |
| `--pretty` means two things: text on board commands, indented JSON on `profile` | design l. 197-199 (Calls to review 1) |
| Legacy `brd` layouts are not ported: upgrade `brd` first, then export | design l. 99, 200-201 (Calls to review 2) |
| Moving a board: `unlit import` of a `brd export --all` snapshot | design l. 93-99, goal 3 l. 41-42 |
| The three gates pass: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` | design l. 68-71; card |
| Do not run `uv tool install`, do not touch `~/.local`, do not push | card |

## Behaviour (what the finished README says)

Each item is a claim the README must make, with the code that makes it true. Wording is the writer's; the facts are not.
The writer verifies each one by running it, as in "Verification" below, and drops or corrects any that the run
contradicts (then reports the discrepancy in the result note rather than changing code).

### R0. The header and the existing profile section

- L6 `Status: phase 01, scaffold.` is stale. It becomes a status that names what exists now: the board (phase 02);
  the run engine is not there yet. One line.
- The sentence at the end of `## Repository profile`, ``Every command prints JSON (`--pretty` indents it) and exits 1
  on failure.``, is scoped to the profile commands (e.g. "The `profile` commands print JSON (`--pretty` indents
  it)..."), because on board commands `--pretty` prints text (`unlit/cli/terminal.py:11-38`; design l. 197-199). The
  rest of the profile section is unchanged.
- No install section is added (the card forbids running `uv tool install`; the README may say "run it with
  `uv run unlit` from a clone", which is how it was checked, but must not claim a published package).

### R1. A `## Board` section, after `## Repository profile`

Its subsections, in this order (outline taken from `brd:README.md` Usage/Storage/Finding/Moving/Documents/For agents,
with brd's "Upgrading from per-project databases" left out):

**R1.1 Quick tour.** One fenced `bash` block of commands with trailing `#` comments (this is the README, not `unlit/`
or `tests/`, so the no-`#` rule does not apply), covering at least:
`unlit init`, `unlit add --title ...`, `unlit add --title ... --blocked-by <id>`, `unlit next`, `unlit tree`,
`unlit show <id>`, `unlit update <card-id> --status done`, `unlit delete <id>` (`--cascade`), `unlit projects`,
`unlit issue open --title ... --blocks <card-id>`, `unlit issue close <id> --reason wontfix`,
`unlit doc add docs/notes.md --tag design`, `unlit doc update <doc-id>`,
`unlit comment add <card-or-issue-id> "... [[notes]]"`, `unlit tag list`, `unlit export`, `unlit import FILE`.
Every flag shown exists with that spelling in `unlit/cli/commands/` (`board.py`, `issues.py`, `documents.py`,
`comments.py`, `tags.py`, `snapshot.py`, `projects.py`).

**R1.2 Output.** A board command answers with one JSON line on stdout, `{"ok": true, "data": ...}` or
`{"ok": false, "error": {"type": ..., "message": ...}}`; exit 0 on success, 1 on a refused command, 2 on a command line
Typer rejects (unknown command or option, missing argument), which prints Typer's text, not JSON. `--pretty` (alias
`--human`) prints text instead: a refusal reads `Error (type): message`; `tree`, `list`, `next`, `show`, `issue list`,
`doc list`, `comment list` and `import` have a drawn text; every other answer (single objects, but also `projects` and
`tag list`) prints as the plain data, and an empty list as an empty line (`unlit/cli/terminal.py:19-38`).
`export --pretty` prints indented JSON with no envelope. `prompt` prints Markdown. The section must not promise
"readable text" for every command beyond this. Ids are full uuids; there is no prefix matching.

**R1.3 Projects.** `unlit init [--name NAME]` registers the current directory and writes nothing into the repo;
running it again in a registered root keeps the id and board and only renames: to `--name`, or without it back to the
folder's name (`project_service.py` `init`, `db_project_repo.py` `register`). The current project is the deepest
registered root at or above the working directory, so commands work from subdirectories and nested projects are
allowed. Outside any project a board command fails with
``no registered project at or above <dir>; run `unlit init` there`` (`ProjectNotFoundError`). After moving a repo:
`unlit init --relink <old-root-or-id>` in the new place. `unlit projects` lists projects and their ids.
`unlit forget [PATH]` / `unlit forget --project <id>` (not both: refused with `UsageError`, exit 1; `PATH` is compared
as written with the registered root, so give the full path, not `.`) removes a project and its stored board
and backups, never repo files; cards elsewhere blocked on its cards read the blockers as not-found until the ids return.
`unlit purge` asks y/N (or `--yes`) and deletes **all** unlit data (the whole data folder); with no input to answer and
no `--yes` it aborts, exit 1, deleting nothing.

**R1.4 Cards.** `add --title [--description] [--parent ID] [--blocked-by ID...]`; `list [--status S] [--parent ID]`;
`update ID [--title --description --status --parent --clear-parent]`; `delete ID [--cascade]` (a card with children
without `--cascade` is refused, `CardHasChildrenError`); `block ID --by ID` / `unblock ID --by ID` (the blocker is a
card or an issue, may be in another project; a cycle is refused, `CycleError`); `tree [ID]`;
`next [--limit N] [--parent ID]`. Stored statuses `todo`, `in_progress`, `done`, `merged`, `canceled`, `archived`;
`blocked` is derived and refused on update (`InvalidStatusError`). A card with children is a container: `next`
lists leaf `todo` cards that can start now, oldest first, or with `--parent` the ready direct children. A blocker
releases its dependents once it is `done`, `merged`, `canceled` or `archived`; a container blocker once all its
children are released. (`unlit/modules/board/domain/status.py`, `application/logic/derived_status.py`,
`application/logic/ready_cards.py`.)

**R1.5 Issues.** `issue open --title [--body] [--ref ID...] [--blocks ID...]`, `issue list [--status open|closed]`,
`issue update ID [--title --body]`, `issue close ID [--reason resolved|wontfix|duplicate]` (default `resolved`),
`issue reopen ID`. An open issue blocks; closing it for any reason unblocks.

**R1.6 Comments.** `comment add ID BODY [--author NAME]` (BODY `-` reads stdin), `comment list ID`,
`comment delete COMMENT_ID`. On cards and issues only (a document: `NotCommentableError`); an empty body is refused
(`EmptyCommentError`). The author order is `--author`, `$UNLIT_AUTHOR`, `$BRD_AUTHOR`, then the login name; agents
should set `UNLIT_AUTHOR`.

**R1.7 Documents, tags, references and links.** `doc add PATH [--title] [--tag T...]` registers a `.md` file inside
the project root (stem unique per project, ignoring case); unlit keeps a backup and compares hashes on every read:
a changed file refreshes the backup, a missing one is served from the backup. States `ok`, `updated`, `missing`,
`lost`. `doc list [--tag T...] [--missing]`, `doc update ID [--path P] [--title T]` (run it after editing or moving
a document), `doc restore ID [--force]` (the only command that writes into the repo; refuses to overwrite a file that
differs without `--force`, `RestoreConflictError`). `delete` of a document keeps its source file.
`tag add|remove ID TAG...`, `tag list [ID]` (counts without an id): documents only. `ref add|remove SRC DST` for
explicit references. Links: `[[id]]`, `[[stem]]`, `[[target|alias]]`, `[[target#heading]]` in descriptions, bodies and
comments, ignored inside code; `show` lists refs and backlinks, and `show --pretty` renders links as titles.

**R1.8 Where the data lives.** One SQLite file, `$XDG_DATA_HOME/unlit/unlit.db`, or `~/.local/share/unlit/unlit.db`
when `XDG_DATA_HOME` is unset or empty; document backups in `docs/<id>.md` beside it. Nothing is written into the
repo by `init`, so a board does not travel with a clone: use export/import. unlit never reads or writes `brd`'s
data. `--help` and `prompt` do not create the store.

**R1.9 Export and import.** `unlit export` writes the current project, `unlit export --all` every project (works from
any directory); format `brd_export: 2`. `unlit import FILE [--yes]` keeps ids, content, timestamps and document
backups, and never writes repo source files (use `doc restore`). It also accepts format 1, a bare `tree` list, and
`export --pretty` output. Placement:
- a snapshot with **one** entry lands in the current project, or, when the current directory is in none, registers that
  directory (keeping the snapshot's project id, unless a registered project already has it or the snapshot records
  none); this holds for `export --all` of a one-project board too;
- a snapshot with several entries places each in the registered project with its id, else registers it at its
  recorded root if that directory exists, else refuses and writes nothing: `ProjectAlreadyExistsError` when another
  registered project already holds that root (e.g. `unlit init` was run there first), `ProjectRootNotFoundError` when
  there is no directory; it works from any directory;
- an id that already belongs to a project the import is not replacing is refused (`EntityAlreadyExistsError`);
- a non-empty target is replaced only after y/N or `--yes`; with no terminal and no `--yes` it refuses
  (`ProjectNotEmptyError`) and writes nothing. The summary of what is replaced goes to stderr.

**R1.10 Moving a board over from brd.** Steps, as a fenced block:
```bash
brd export --all > board.json     # with brd, on the machine that has the board
unlit import board.json           # add --yes to replace projects that already have cards
```
Notes the README states: with several projects, each lands at its recorded root when that directory exists (do not
`unlit init` those roots first: R1.9's `ProjectAlreadyExistsError`); with a single project in `brd`, run the import
from that project's root directory (R1.9's one-entry rule); `brd`'s database is not read, so a
`brd` still on the pre-single-database layout must be upgraded (any `brd` data command at the current release) and
then exported; `brd` and its data are left as they are. Optionally `unlit prompt >> CLAUDE.md` afterwards.

**R1.11 For agents.** `unlit prompt >> CLAUDE.md` adds the usage snippet; `unlit --help` carries the usage guide.

### What the README must not say

- Any `brd` command except in R1.10 (and the names `brd_export`, `$BRD_AUTHOR`).
- `uv tool install`, `pipx install`, or a published package.
- brd's "Upgrading from per-project databases" (not ported, design l. 99).
- `.brd` marker files, `master.db`, prefix ids, a `blocked` status you can set.
- Claims from the design that the code contradicts.

## Verification

No test is added (the card). The change is proved by:

1. **Each example run.** Every `unlit` command line in the README is executed against the worktree's code with the
   working directory in a temporary project folder (never the worktree or a real project) and one temporary data folder
   for the whole sequence: `export XDG_DATA_HOME=$(mktemp -d)` once, then from the temporary folder
   `uv run --project <worktree> unlit ...` (placeholders `<id>` filled with real ids). The `brd` line is not run.
   Each must exit as the README says (0, or the error type it names). The run for R1.10 uses a copy
   of `tests/acceptance/fixtures/brd_export_all.json` as `board.json` (it is what `brd export --all` writes), with
   its two projects' `root_path` values rewritten to two existing temporary folders, as `_board` in
   `tests/acceptance/test_brd_snapshot.py` does; that test (l. 59-90) already proves the import. Once more, on a new
   empty data folder, with the fixture unchanged (its roots are the placeholders `@ALPHA_ROOT@` and `@BETA_ROOT@`, no
   folders) to see `ProjectRootNotFoundError` and nothing written. `brd` itself is not run
   and its data is not touched.
2. **Each flag named** exists, checked with `uv run unlit <command> --help`.
3. **The three gates** pass unchanged: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`
   (`pyproject.toml:5` makes `README.md` the package readme, so the build must still succeed under `uv run`).
4. **A fixed-string grep** (`grep -F`) of the new README for `uv tool install`, `pipx`, `master.db`, `.brd` and `~/.local/share/brd` finds none.

No test tier fits a README: a test that greps the README would pin wording, not behaviour, and no part of the
architecture covers `README.md`. The behaviour it describes is already pinned by the acceptance suite
(`docs/project/board-parity.md` maps every `brd` CLI test to one).

## Out of scope

- Any code, help text, `prompt` snippet or test change (02.7.1 owns the snippet and epilog; 02.7.2 owns the parity
  sweep and `docs/project/board-parity.md`). A discrepancy found while writing is reported in the result, not fixed.
- Resolving the two meanings of `--pretty` (design Calls to review 1, before phase 04).
- An install section, the `brd` → `unlit` alias (roadmap item 4.2), the run engine.
- Editing `docs/project/*.md` or the design.

## Handoff to the planner

One task: edit `README.md` (R0, R1), run every example as in Verification, run the gates, commit. Write the plan in the
`writing-plans` format; its "test" steps are the example runs and the grep, and it should include the full README text
to write. Review Focus candidates: the one-entry `export --all` landing in the working directory instead of its
recorded root; `--pretty` scoped differently in the profile and board sections; `purge` deleting every project;
`doc restore` being the only repo write; Typer usage errors exiting 2 while `forget`'s `UsageError` exits 1.
