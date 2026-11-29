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

---

# 02.7.3 docs: the board in the README Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give `README.md` a `## Board` section, written from the implementation, that tells a person or an agent how to use the board `unlit` ships today and how to move a board over from `brd`.

**Architecture:** A documentation change only: `README.md` is rewritten in full (the text is given below, verbatim). No file under `unlit/`, `tests/` or `docs/project/` changes. The "tests" are a shell script, kept outside the repository, that runs every command line the README shows against the worktree's code in temporary folders and checks the exit code and error type the README states; plus a `--help` flag check, a forbidden-string grep and the three gates.

**Tech Stack:** Markdown; bash; `uv run unlit` (Typer CLI); pytest, ruff, xarch for the gates.

**Spec:** `docs/superpowers/specs/02-7-3-docs-the-board-7a63189c.md` (prepended above).

## Global Constraints

- No code, test, profile, help text, `prompt` snippet or `docs/project/*.md` change: only `README.md`.
- No install section; never `uv tool install`, `pipx install`, or a published package. Say "run it with `uv run unlit` from a clone".
- `brd` commands appear only in "Moving a board over from brd" (the names `brd_export` and `$BRD_AUTHOR` are allowed elsewhere).
- Never mention `.brd` marker files, `master.db`, prefix ids, a settable `blocked` status, or brd's "Upgrading from per-project databases".
- Every example is run against a temporary data folder (`XDG_DATA_HOME=$(mktemp -d)`) with the working directory in a temporary folder, never the worktree or a real project; `brd` itself is not run and its data is not touched.
- The three gates pass: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Do not run `uv tool install`, do not touch `~/.local`, do not push.
- A discrepancy between the README and the code found while working is reported in the result, not fixed in code.

## Review Focus

1. **One-project `export --all` lands in the working directory, not its recorded root.** A person moving a one-project `brd` board who runs `unlit import` from their home folder gets the project registered at the home folder. Expected: the README says to run it from the project's root; the script's R1.9 block imports `one.json` from a new folder and checks the `root_path` is that folder and the id is kept.
2. **`--pretty` means indented JSON on `profile` and text on board commands.** A reader of one section assumes the other. Expected: the profile section is scoped to the profile commands; the script checks `profile check --pretty` starts with `{` on its own line and `list --pretty` draws `[done]  Write the parser`.
3. **`purge` deletes every project, not the current one.** Expected: the README says **all**, every project's; the script checks `purge` with no input aborts with exit 1 and leaves `unlit.db`, and `purge --yes` removes the whole data folder.
4. **`doc restore` is the only command that writes into the repo.** Expected: `init` leaves the folder empty, `import` writes no source file, `delete` keeps the file; the script checks `init` wrote nothing, `delete` of a document kept `docs/handbook.md`, `doc restore` wrote `docs/guide.md` back, and `--force` was needed over a changed file.
5. **Typer usage errors exit 2 with text, while `forget PATH --project ID` (`UsageError`) exits 1 with JSON.** An agent parsing JSON on every non-zero exit breaks on exit 2. Expected: the Output section says exit 2 prints a usage message, not JSON; the script checks `unlit bogus` and `unlit add` exit 2 and `forget <path> --project <id>` exits 1 with `UsageError`.

---

### Task 1: The board section of the README

**Files:**
- Modify: `README.md` (whole file; lines 6 and 28 of the current file change, the `## Board` section is added after line 29)
- Test (outside the repository, not committed): `/tmp/readme-check/check.sh`

**Interfaces:**
- Consumes: the `unlit` CLI as it is at `1fa8c5a` (`unlit/cli/commands/*.py`, `unlit/cli/terminal.py`, `unlit/bootstrap/settings.py`); the fixture `tests/acceptance/fixtures/brd_export_all.json` (an enveloped `brd export --all` of two projects, `alpha` and `beta`, whose `root_path` values are the placeholders `"@ALPHA_ROOT@"` and `"@BETA_ROOT@"`).
- Produces: `README.md` with sections `## Repository profile` and `## Board` (subsections Quick tour, Output, Projects, Cards, Issues, Comments, Documents/tags/references/links, Where the data lives, Export and import, Moving a board over from brd, For agents). No later task.

- [ ] **Step 1: Write the failing check**

The README has no board section yet. Run:

```bash
grep -q '^## Board$' README.md && grep -q '^### Moving a board over from brd$' README.md && echo PRESENT || echo ABSENT
```

Expected: `ABSENT`.

- [ ] **Step 2: Write the example-run script (outside the repository)**

Create `/tmp/readme-check/check.sh` with exactly this content. It runs every `unlit` command line the new README shows, plus each refusal it names, against the worktree's code; every working directory and the data folder are `mktemp -d` folders.

```bash
#!/usr/bin/env bash
# Runs every unlit command line the README's Board section shows, against the worktree's code,
# in temporary folders only. Usage: bash check.sh <worktree>
set -u
W=$(cd "$1" && pwd)
U=(uv run -q --project "$W" unlit)
FAILS=0
expect() {  # expect <exit-code> <error-type-or-dash> <unlit args...>
  local want=$1 type=$2; shift 2
  local out code
  out=$("${U[@]}" "$@" 2>/tmp/readme-check/stderr </dev/null); code=$?
  if [ "$code" != "$want" ] || { [ "$type" != - ] && ! grep -qF "\"type\": \"$type\"" <<<"$out"; }; then
    echo "FAIL ($code, wanted $want $type): unlit $*"; echo "  $out" | head -c 400; echo; FAILS=$((FAILS+1))
  else
    echo "ok   ($code $type): unlit $*"
  fi
  LAST=$out
}
id() { python3 -c 'import sys,json;print(json.loads(sys.argv[1])["data"]["id"])' "$LAST"; }

export XDG_DATA_HOME=$(mktemp -d)
ROOT=$(mktemp -d); P="$ROOT/myrepo"; mkdir -p "$P/docs" "$P/sub/deep"; cd "$P"

# R1.1 quick tour
expect 0 - init;                                      PID=$(id)
[ -z "$(ls -A "$P" | grep -v -e docs -e sub)" ] && echo "ok   init wrote nothing into the repo" || { echo "FAIL init wrote into the repo"; FAILS=$((FAILS+1)); }
expect 0 - add --title "Write the parser";            A=$(id)
expect 0 - add --title "Ship it" --blocked-by "$A";   B=$(id)
expect 0 - next
expect 0 - tree
expect 0 - show "$B"
expect 0 - update "$A" --status done
expect 0 - projects
expect 0 - issue open --title "Parser crashes" --blocks "$B"; I=$(id)
expect 0 - issue close "$I" --reason wontfix
printf '# Notes\n\nThe parser reads one line at a time.\n' > docs/notes.md
expect 0 - doc add docs/notes.md --tag design;        D=$(id)
echo "More." >> docs/notes.md
expect 0 - doc update "$D"
expect 0 - comment add "$B" "Decided: see [[notes]]"
expect 0 - tag list
"${U[@]}" export > "$ROOT/board.json" && echo "ok   (0 -): unlit export > board.json" || { echo "FAIL export"; FAILS=$((FAILS+1)); }
expect 1 ProjectNotEmptyError import "$ROOT/board.json"
expect 0 - import "$ROOT/board.json" --yes
expect 0 - add --title Epic;                          E=$(id)
expect 0 - add --title Child --parent "$E"
expect 1 CardHasChildrenError delete "$E"
expect 0 - delete "$E" --cascade

# R1.2 output
expect 2 - bogus
expect 2 - add
expect 1 UsageError forget . --project "$PID"
expect 0 - list --pretty;  case "$LAST" in *"[done]  Write the parser"*) echo "ok   list --pretty draws text";; *) echo "FAIL list --pretty"; FAILS=$((FAILS+1));; esac
expect 0 - projects --pretty; case "$LAST" in "[{'id'"*) echo "ok   projects --pretty is the plain data";; *) echo "FAIL projects --pretty"; FAILS=$((FAILS+1));; esac
"${U[@]}" export --pretty > "$ROOT/pretty.json"; head -c 1 "$ROOT/pretty.json" | grep -qF '{' && grep -q '^  "brd_export": 2' "$ROOT/pretty.json" && echo "ok   export --pretty is indented JSON with no envelope" || { echo "FAIL export --pretty"; FAILS=$((FAILS+1)); }
expect 0 - import "$ROOT/pretty.json" --yes
OUT=$("${U[@]}" update "$A" --status blocked --pretty); case "$OUT" in "Error (InvalidStatusError): "*) echo "ok   a refusal with --pretty reads Error (type): message";; *) echo "FAIL pretty refusal: $OUT"; FAILS=$((FAILS+1));; esac
(cd "$W" && uv run -q unlit profile check --pretty) | head -1 | grep -qx '{' && echo "ok   profile check --pretty indents JSON" || { echo "FAIL profile --pretty"; FAILS=$((FAILS+1)); }
expect 0 - profile explain; expect 0 - profile new "$(mktemp -d)"
"${U[@]}" prompt | head -1 | grep -q '^## ' && echo "ok   prompt prints Markdown" || { echo "FAIL prompt"; FAILS=$((FAILS+1)); }

# R1.3 projects
cd "$P/sub/deep"; expect 0 - list; cd "$P"
expect 0 - init --name demo; [ "$(id)" = "$PID" ] && echo "ok   re-init keeps the id" || { echo "FAIL re-init id"; FAILS=$((FAILS+1)); }
expect 0 - init; grep -qF '"name": "myrepo"' <<<"$LAST" && echo "ok   re-init without --name goes back to the folder name" || { echo "FAIL rename back"; FAILS=$((FAILS+1)); }
mkdir "$P/nested"; cd "$P/nested"; expect 0 - init --name inner; NID=$(id); expect 0 - list; [ "$LAST" = '{"ok": true, "data": []}' ] && echo "ok   nested project has its own board" || { echo "FAIL nested"; FAILS=$((FAILS+1)); }
cd "$P"; expect 0 - forget --project "$NID"
OUT=$(mktemp -d); cd "$OUT"; expect 1 ProjectNotFoundError list
expect 1 UsageError forget "$P" --project "$PID"
expect 1 ProjectNotFoundError forget .
cd "$P"; expect 0 - show "$I"
MOVED="$ROOT/moved"; mkdir "$MOVED"; cd "$MOVED"; expect 0 - init --relink "$P"; [ "$(id)" = "$PID" ] && echo "ok   relink keeps the id" || { echo "FAIL relink"; FAILS=$((FAILS+1)); }
expect 0 - next
O1=$(mktemp -d); O2=$(mktemp -d)
cd "$O1"; expect 0 - init; expect 0 - add --title alpha; X=$(id)
cd "$O2"; expect 0 - init; expect 0 - add --title beta --blocked-by "$X"; Y=$(id)
expect 0 - show "$X"
expect 0 - forget "$O1"; expect 0 - show "$Y"; grep -qF '"kind": null' <<<"$LAST" && echo "ok   a forgotten project's blocker reads as not-found" || { echo "FAIL not-found blocker"; FAILS=$((FAILS+1)); }
expect 1 - purge; grep -qF "Aborted" /tmp/readme-check/stderr && echo "ok   purge with no answer aborts" || { echo "FAIL purge abort"; FAILS=$((FAILS+1)); }
[ -f "$XDG_DATA_HOME/unlit/unlit.db" ] && echo "ok   purge with no answer deleted nothing" || { echo "FAIL purge no-answer"; FAILS=$((FAILS+1)); }

# R1.4-R1.7 the rest of the commands
cd "$MOVED"
expect 0 - add --title c1; C1=$(id); expect 0 - add --title c2; C2=$(id)
expect 0 - block "$C2" --by "$C1"; expect 1 CycleError block "$C1" --by "$C2"; expect 0 - unblock "$C2" --by "$C1"
expect 0 - tree "$C1"; expect 0 - next --limit 1; expect 0 - list --status todo; expect 0 - next --parent "$C1"; expect 0 - list --parent "$C1"
expect 1 InvalidStatusError update "$C1" --status blocked
expect 0 - update "$C1" --title c1b --description "d" --status in_progress --parent "$C2"; expect 0 - update "$C1" --clear-parent
expect 0 - issue open --title i2 --body "b" --ref "$C1" --blocks "$C2"; I2=$(id)
expect 0 - issue list --status open; expect 0 - issue update "$I2" --title i3 --body b2
expect 0 - issue close "$I2"; grep -qF '"close_reason": "resolved"' <<<"$LAST" && echo "ok   close defaults to resolved" || { echo "FAIL default reason"; FAILS=$((FAILS+1)); }
expect 0 - issue reopen "$I2"
expect 0 - comment add "$C1" "hi" --author me; K=$(id)
OUTC=$(printf 'from stdin' | "${U[@]}" comment add "$C1" -); grep -qF '"body": "from stdin"' <<<"$OUTC" && echo "ok   comment body - reads stdin" || { echo "FAIL stdin"; FAILS=$((FAILS+1)); }
OUTC=$(UNLIT_AUTHOR=agent "${U[@]}" comment add "$C1" x); grep -qF '"author": "agent"' <<<"$OUTC" && echo "ok   UNLIT_AUTHOR" || { echo "FAIL UNLIT_AUTHOR"; FAILS=$((FAILS+1)); }
OUTC=$(env -u UNLIT_AUTHOR BRD_AUTHOR=old "${U[@]}" comment add "$C1" x); grep -qF '"author": "old"' <<<"$OUTC" && echo "ok   BRD_AUTHOR" || { echo "FAIL BRD_AUTHOR"; FAILS=$((FAILS+1)); }
expect 1 EmptyCommentError comment add "$C1" ""
expect 0 - comment list "$C1"; expect 0 - comment delete "$K"
mkdir -p "$MOVED/docs" "$MOVED/other"; printf 'x\n' > "$MOVED/docs/guide.md"; printf 'y\n' > "$MOVED/other/Guide.md"
expect 0 - doc add docs/guide.md --title Guide --tag a --tag b; G=$(id)
expect 1 DuplicateStemError doc add other/Guide.md
expect 1 NotCommentableError comment add "$G" "x"
expect 0 - tag add "$G" c; expect 0 - tag remove "$G" b; expect 0 - tag list "$G"; expect 1 NotTaggableError tag add "$C1" x
expect 0 - ref add "$C1" "$G"; expect 0 - ref remove "$C1" "$G"
expect 0 - add --title linker --description 'see [[guide|the guide]], [[guide#Top]], [['"$G"']] and `[[guide]]`'; L=$(id)
OUTS=$("${U[@]}" show "$L" --pretty); grep -qF 'see [[the guide]], [[Guide]], [[Guide]] and `[[guide]]`' <<<"$OUTS" && echo "ok   show --pretty renders links, not inside code" || { echo "FAIL links: $OUTS"; FAILS=$((FAILS+1)); }
rm docs/guide.md; expect 0 - doc list --missing; grep -qF '"source_state": "missing"' <<<"$LAST" && echo "ok   missing state" || { echo "FAIL missing"; FAILS=$((FAILS+1)); }
expect 0 - show "$G"; expect 0 - doc restore "$G"; [ -f docs/guide.md ] && echo "ok   restore wrote the file back" || { echo "FAIL restore"; FAILS=$((FAILS+1)); }
echo changed > docs/guide.md; expect 1 RestoreConflictError doc restore "$G"; expect 0 - doc restore "$G" --force
mv docs/guide.md docs/handbook.md; expect 0 - doc update "$G" --path docs/handbook.md --title Handbook
expect 0 - doc list --tag a; expect 0 - delete "$G"; [ -f docs/handbook.md ] && echo "ok   delete kept the source file" || { echo "FAIL delete doc"; FAILS=$((FAILS+1)); }

# R1.8 where the data lives
E=$(mktemp -d); XDG_DATA_HOME=$E "${U[@]}" --help >/dev/null; XDG_DATA_HOME=$E "${U[@]}" prompt >/dev/null
[ -z "$(ls -A "$E")" ] && echo "ok   --help and prompt create no store" || { echo "FAIL store created"; FAILS=$((FAILS+1)); }
[ -f "$XDG_DATA_HOME/unlit/unlit.db" ] && [ -d "$XDG_DATA_HOME/unlit/docs" ] && echo "ok   store at XDG_DATA_HOME/unlit" || { echo "FAIL store path"; FAILS=$((FAILS+1)); }

# R1.9 export --all, one entry, lands in the working directory
expect 0 - purge --yes; [ ! -e "$XDG_DATA_HOME/unlit" ] && echo "ok   purge --yes removed the data folder" || { echo "FAIL purge"; FAILS=$((FAILS+1)); }
S1=$(mktemp -d); cd "$S1"; expect 0 - init; S1ID=$(id); expect 0 - add --title solo
"${U[@]}" export --all > "$ROOT/one.json"; expect 0 - forget
S2=$(mktemp -d); cd "$S2"; expect 0 - import "$ROOT/one.json"; grep -qF "\"root_path\": \"$S2\"" <<<"$LAST" && grep -qF "\"id\": \"$S1ID\"" <<<"$LAST" && echo "ok   one-entry export --all landed in the working directory, id kept" || { echo "FAIL one-entry"; FAILS=$((FAILS+1)); }
S3=$(mktemp -d); cd "$S3"; expect 0 - init; expect 1 EntityAlreadyExistsError import "$ROOT/one.json" --yes

# R1.10 moving a board over from brd: the fixture is what `brd export --all` writes
FIX="$W/tests/acceptance/fixtures/brd_export_all.json"
export XDG_DATA_HOME=$(mktemp -d); BRD=$(mktemp -d); mkdir "$BRD/alpha" "$BRD/beta" "$BRD/away"
sed -e "s#\"@ALPHA_ROOT@\"#\"$BRD/alpha\"#" -e "s#\"@BETA_ROOT@\"#\"$BRD/beta\"#" "$FIX" > "$BRD/board.json"
cd "$BRD/away"; expect 0 - import "$BRD/board.json"
cd "$BRD/alpha"; expect 0 - list; cd "$BRD/beta"; expect 0 - list
export XDG_DATA_HOME=$(mktemp -d); cd "$BRD/alpha"; expect 0 - init; cd "$BRD/away"; expect 1 ProjectAlreadyExistsError import "$BRD/board.json"
export XDG_DATA_HOME=$(mktemp -d); cp "$FIX" "$BRD/raw.json"; expect 1 ProjectRootNotFoundError import "$BRD/raw.json"
expect 0 - projects; [ "$LAST" = '{"ok": true, "data": []}' ] && echo "ok   a refused import wrote no project" || { echo "FAIL refused import wrote"; FAILS=$((FAILS+1)); }

echo "FAILS=$FAILS"; [ "$FAILS" = 0 ]
```

- [ ] **Step 3: Run the script against the current code**

Run: `timeout 600 bash /tmp/readme-check/check.sh "$PWD" | grep -v '^ok'; echo "exit ${PIPESTATUS[0]}"`

Expected: `FAILS=0` then `exit 0` (130 `ok` lines are filtered out). The code already behaves as the README will say, so this pins the behaviour before the text is written. If a line reads `FAIL`, stop: the README text below makes a claim the code contradicts; correct that sentence of the README text (not the code, not the script's expectation unless the script is wrong) and report the discrepancy in your final note.

- [ ] **Step 4: Write `README.md`**

Replace the whole of `README.md` with exactly this content (the file ends with a single newline):

````markdown
# unlit

A dark software factory: a board and a run engine in one tool.
Command line: `unlit` (alias `un`).

Status: phase 02, the board; the run engine is not built yet.

## Repository profile

A repository describes how unlit works on it in `unlit.toml` at its root:

```toml
version = 1

[run]
base_branch = "main"

[verify]
commands = ["uv run pytest -q", "uv run ruff check", "uv run xarch check --strict"]
```

```bash
unlit profile check [PATH]     # validate the file and show the values in force
unlit profile explain [KEY]    # what each key means, accepts and defaults to
unlit profile new [FOLDER]     # write unlit.toml in FOLDER (default .), never replacing one
```

The `profile` commands print JSON (`--pretty` indents it) and exit 1 on failure.
A flag beats the profile, and the profile beats the built-in default.

## Board

unlit keeps a local board for each project: cards (units of work), issues (bugs, questions, findings), comments,
and the project's Markdown documents. Run it as `uv run unlit` from a clone, or, from another directory, as
`uv run --project <clone> unlit`; the examples write `unlit`.

### Quick tour

```bash
unlit init                                        # register the current directory as a project; writes nothing into it
unlit add --title "Write the parser"              # a card; the answer carries its id
unlit add --title "Ship it" --blocked-by <id>     # a card that waits for another
unlit next                                        # the cards that can start now, oldest first
unlit tree                                        # the whole board, children under parents, with statuses
unlit show <id>                                   # a card, issue or document in full
unlit update <card-id> --status done              # done releases the cards it blocked
unlit delete <id>                                 # a card, issue or document; --cascade also deletes a card's children
unlit projects                                    # every registered project and its id
unlit issue open --title "Parser crashes" --blocks <card-id>   # an open issue blocks the card
unlit issue close <id> --reason wontfix           # closing it, for any reason, unblocks the card
unlit doc add docs/notes.md --tag design          # register a Markdown file; unlit keeps a backup of it
unlit doc update <doc-id>                         # run after every edit of a registered file
unlit comment add <card-or-issue-id> "Decided: see [[notes]]"  # [[notes]] links the document by its file stem
unlit tag list                                    # every tag in the project, with counts
unlit export > board.json                         # a JSON snapshot of the current project
unlit import board.json                           # restore it (it asks before replacing a board that has cards)
```

Ids are full uuids, copied from the answers; there is no prefix matching. `unlit <command> --help` lists a command's
options.

### Output

A board command answers with one line of JSON on stdout: `{"ok": true, "data": ...}`, or
`{"ok": false, "error": {"type": ..., "message": ...}}`. It exits 0 on success and 1 when it refuses. A command line
that is not one (an unknown command or option, a missing argument) exits 2 and prints a usage message, not JSON.

`--pretty` (or `--human`) prints text instead. A refusal reads `Error (type): message`. `tree`, `list`, `next`,
`show`, `issue list`, `doc list`, `comment list` and `import` draw a text of their own; every other command prints its
data as it is (`projects` and `tag list` too), and an empty list as an empty line. `export --pretty` prints the
snapshot as indented JSON, without the envelope. `unlit prompt` prints Markdown.

### Projects

`unlit init [--name NAME]` registers the current directory and writes nothing into it. Run again in a registered
root, it keeps the project's id and board and only renames it: to `--name`, or without it back to the folder's name.

The current project is the deepest registered root at or above the working directory, so commands work from
subdirectories, and projects can nest. Outside every project a board command refuses with
``no registered project at or above <dir>; run `unlit init` there`` (`ProjectNotFoundError`). From inside a project,
`show` reads an entity of any project, and a card may be blocked by a card or issue of another project.

- After moving a repository, run `unlit init --relink <old-root-or-id>` in its new place.
- `unlit projects` lists the projects and their ids.
- `unlit forget [PATH]` or `unlit forget --project <id>` (not both: `UsageError`) removes a project with its stored
  board and backups, never a file of the repository. `PATH` is compared as written with the registered root: give the
  full path, not `.`; with neither, it forgets the current project. A card elsewhere that was blocked by its cards
  reads those blockers as not-found, and stays blocked, until the ids come back.
- `unlit purge` deletes **all** unlit data, every project's, after a y/N question (`--yes` skips it). With no one to
  answer and no `--yes` it aborts with exit 1 and deletes nothing.

### Cards

```bash
unlit add --title T [--description D] [--parent ID] [--blocked-by ID]...
unlit list [--status S] [--parent ID]
unlit update ID [--title T] [--description D] [--status S] [--parent ID] [--clear-parent]
unlit delete ID [--cascade]           # a card with children needs --cascade (else CardHasChildrenError)
unlit block ID --by ID                # the blocker is a card or an issue, possibly of another project
unlit unblock ID --by ID
unlit tree [ID]
unlit next [--limit N] [--parent ID]
```

A card's stored status is `todo`, `in_progress`, `done`, `merged`, `canceled` or `archived`. `blocked` is derived,
never stored: `update --status blocked` is refused (`InvalidStatusError`), and so is a block that would make a cycle
(`CycleError`). A card with children is a container, not work: `next` lists the leaf `todo` cards that can start now,
oldest first, or with `--parent` that card's ready direct children. A blocker releases its dependents once it is
`done`, `merged`, `canceled` or `archived`; a container blocker once all its children are released.

### Issues

```bash
unlit issue open --title T [--body B] [--ref ID]... [--blocks CARD_ID]...
unlit issue list [--status open|closed]
unlit issue update ID [--title T] [--body B]
unlit issue close ID [--reason resolved|wontfix|duplicate]   # resolved by default
unlit issue reopen ID
```

An open issue blocks the cards it blocks; closing it, for any reason, unblocks them.

### Comments

```bash
unlit comment add ID BODY [--author NAME]   # BODY - reads the text from stdin
unlit comment list ID
unlit comment delete COMMENT_ID
```

Comments go on cards and issues only (a document refuses them: `NotCommentableError`), and an empty body is refused
(`EmptyCommentError`). The author is `--author`, else `$UNLIT_AUTHOR`, else `$BRD_AUTHOR`, else the login name; an
agent should set `UNLIT_AUTHOR` to its name.

### Documents, tags, references and links

```bash
unlit doc add PATH [--title T] [--tag T]...
unlit doc list [--tag T]... [--missing]
unlit doc update ID [--path P] [--title T]   # after editing, moving or renaming the file
unlit doc restore ID [--force]
unlit tag add ID TAG...
unlit tag remove ID TAG...
unlit tag list [ID]                          # without an id: every tag with its count
unlit ref add SRC_ID DST_ID
unlit ref remove SRC_ID DST_ID
```

A document is a `.md` file inside the project root, registered with `doc add`; its file stem is unique in the project,
ignoring case. unlit keeps a backup and compares hashes whenever it reads one: a changed file refreshes the backup, a
missing one is served from it. A document's state is `ok`, `updated`, `missing` or `lost`. `doc restore` writes the
backup back, and is the only board command that writes into the repository; it will not overwrite a file that differs
without `--force` (`RestoreConflictError`). `delete` of a document keeps its source file. Tags are for documents
only.

`ref add` records an explicit reference. Links are written in card descriptions, issue bodies and comments as
`[[id]]`, `[[stem]]`, `[[target|alias]]` or `[[target#heading]]`, and are ignored inside code. `show` lists an
entity's references and backlinks; `show --pretty` writes each link as `[[title]]`, the title of its
target (or `[[alias]]`).

### Where the data lives

One SQLite file, `$XDG_DATA_HOME/unlit/unlit.db`, or `~/.local/share/unlit/unlit.db` when `XDG_DATA_HOME` is unset
or empty, with the document backups in `docs/<id>.md` beside it. `init` writes nothing into the repository, so a board
does not travel with a clone: use export and import. `--help` and `prompt` do not create the store. unlit never
reads or writes `brd`'s data.

### Export and import

`unlit export` prints a snapshot of the current project, and `unlit export --all` of every project, from any
directory; the format is `brd_export: 2`. `unlit import FILE [--yes]` keeps ids, content, timestamps and document
backups, and never writes a source file of the repository (that is `doc restore`'s). It also reads format 1, a bare
card-tree list, and `export --pretty` output.

- A snapshot with **one** project lands in the current project. When the working directory is in none, it registers
  that directory, keeping the snapshot's project id unless a registered project has it already or the snapshot has
  none. This holds for the `export --all` of a board with one project too.
- A snapshot with several projects puts each in the registered project with its id, else registers it at its recorded
  root when that directory exists; it works from any directory. Otherwise it refuses and writes nothing:
  `ProjectAlreadyExistsError` when another project is registered at that root (`unlit init` was run there first),
  `ProjectRootNotFoundError` when the directory does not exist.
- An id that belongs to a project the import is not replacing is refused (`EntityAlreadyExistsError`).
- A project that already has entities is replaced only after a y/N question or `--yes`; with no terminal and no
  `--yes` the import refuses (`ProjectNotEmptyError`) and writes nothing. What would be replaced is printed on stderr.

### Moving a board over from brd

```bash
brd export --all > board.json     # with brd, on the machine that has the board
unlit import board.json           # add --yes to replace projects that already have cards
```

- With several projects, each lands at its recorded root when that directory exists. Do not run `unlit init` in those
  roots first: the import would refuse them (`ProjectAlreadyExistsError`).
- With a single project, run the import from that project's root directory: a one-project snapshot lands in the
  working directory.
- unlit does not read `brd`'s database. A `brd` still on its old layout must be upgraded first (any `brd` data command
  at its current release does it), then exported.
- `brd` and its data are left as they are.
- Afterwards, `unlit prompt >> CLAUDE.md` tells agents to use unlit.

### For agents

`unlit prompt >> CLAUDE.md` adds the usage snippet to a repository's agent instructions, and `unlit --help` ends with
the usage guide: cards and containers, issues, blocking, documents, links, comments and output.
````

- [ ] **Step 5: Run the check from Step 1 again**

Run: `grep -q '^## Board$' README.md && grep -q '^### Moving a board over from brd$' README.md && echo PRESENT || echo ABSENT`

Expected: `PRESENT`.

- [ ] **Step 6: Check the README against what it must not say**

Run:

```bash
grep -nF -e 'uv tool install' -e 'pipx' -e 'master.db' -e '.brd' -e '~/.local/share/brd' README.md; echo "forbidden: $?"
awk '/^### Moving a board over from brd$/{m=1} /^### For agents$/{m=0} !m' README.md | grep -n 'brd' | grep -v -e 'brd_export' -e 'BRD_AUTHOR'; echo "brd outside its section: $?"
```

Expected: `forbidden: 1` and `brd outside its section: 0` with exactly one line printed, line 166's ``reads or writes `brd`'s data.`` (R1.8, a name, not a command). Any other line is a failure: reword it.

- [ ] **Step 7: Check every flag the README names exists**

Run:

```bash
check() { uv run -q unlit $1 --help | grep -qF -- "$2" && echo "ok $1 $2" || echo "MISSING $1 $2"; }
for f in --name --relink; do check init $f; done
for f in --title --description --parent --blocked-by; do check add $f; done
for f in --status --parent; do check list $f; done
for f in --title --description --status --parent --clear-parent; do check update $f; done
check delete --cascade; check block --by; check unblock --by
for f in --limit --parent; do check next $f; done
check forget --project; check purge --yes
for f in --title --body --ref --blocks; do check "issue open" $f; done
check "issue list" --status; for f in --title --body; do check "issue update" $f; done; check "issue close" --reason
check "comment add" --author
for f in --title --tag; do check "doc add" $f; done; for f in --tag --missing; do check "doc list" $f; done
for f in --path --title; do check "doc update" $f; done; check "doc restore" --force
check export --all; check import --yes
for c in list tree next show projects "issue list" "doc list" "comment list" "tag list" import export; do check "$c" --human; done
```

Expected: every line starts with `ok`; no `MISSING`.

- [ ] **Step 8: Run the example script once more, now that the README is written**

Run: `timeout 600 bash /tmp/readme-check/check.sh "$PWD" | grep -v '^ok'; echo "exit ${PIPESTATUS[0]}"`

Expected: `FAILS=0` then `exit 0`. Then confirm the script left nothing in the worktree: `git status --short` lists only ` M README.md` (and the untracked spec/plan files, if not yet committed).

- [ ] **Step 9: Run the three gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`

Expected: pytest reports all tests passed with none failed or skipped beyond the existing count; `ruff check` prints `All checks passed!`; `xarch check --strict` reports no violations. `pyproject.toml:5` makes `README.md` the package readme, so `uv run` rebuilding the package also proves the README is still a valid readme.

- [ ] **Step 10: Commit**

```bash
git add README.md
git commit -m "docs: the board in the README: commands, output, projects, data, export/import and moving over from brd

Every command line and refusal it names was run against a temporary data folder.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

## Self-review against the spec

- R0: status line (README line 6), profile sentence scoped to `profile` commands (line 28), no install section ("Run it as `uv run unlit` from a clone").
- R1.1: Quick tour holds all 17 required commands, each with a `#` comment; Step 7 checks every flag. R1.2: Output section (exit 0/1/2, `Error (type): message`, the eight drawn commands, `projects`/`tag list` plain data, empty list, `export --pretty`, `prompt` Markdown, full uuids). R1.3: Projects (re-init rename rule, deepest root, the exact refusal text, relink, forget rules incl. `.` and not-found blockers, purge **all** and abort). R1.4-R1.7: Cards, Issues, Comments, Documents sections with each flag and error type the spec lists. R1.8: Where the data lives, including "never reads or writes `brd`'s data". R1.9: the four placement rules. R1.10: the two-line fenced block and its five notes. R1.11: For agents.
- Verification 1-4 of the spec are Steps 3/8 (example runs, incl. the fixture rewritten to two temp roots and the unchanged fixture refusing with `ProjectRootNotFoundError` and no project written), Step 7 (flags), Step 9 (gates), Step 6 (grep).
- One wording decision taken from the code rather than the inherited constraint "`show` global": `show` reads an entity of any project, but only when run from inside a registered project; outside every project it refuses with `ProjectNotFoundError` (checked by running it). The README says "From inside a project, `show` reads an entity of any project".
- `show --pretty` keeps the brackets: `[[notes|the notes]]` renders as `[[the notes]]`, `[[notes#Notes]]` and `[[<id>]]` as `[[<title>]]`; the README says so.
- `purge` with no answer prints Typer's `Aborted.` on stderr, not a JSON envelope, with exit 1; the README says only "aborts with exit 1 and deletes nothing", which is true.
<!-- task-pipeline: validated -->
