# 02.7.2 acceptance: sweep brd's CLI tests for what is still missing — spec

Card `2f73d499`, story 7 (Parity and the agent-facing text) of phase 02, second subtask. Built on `9bafdd1` (stories 1-6
and 02.7.1 present). Parent design: `docs/superpowers/specs/2026-11-28-phase-02-board-design.md` (cited as *design*,
by line). Inventory: `docs/superpowers/specs/2026-11-28-brd-inventory.md` (cited as *inventory*, by line). Source:
`/home/mtts/Code/brd` at `b2635ed`, read-only (cited as `brd:<file>:<line>`, test files under `brd:tests/`).

## Intent

The design names `brd`'s CLI tests as "the list of acceptance scenarios to carry over" (design l. 165-167) and gives
story 7 "a sweep of `brd`'s CLI tests against the acceptance suite for anything still missing" (design l. 188-189).
This card does that sweep for seven files and leaves three things behind:

1. **`docs/project/board-parity.md`**, a new page that maps every test function of the seven files to the `unlit` test
   that proves the same behaviour, or records it as not ported with the reason.
2. **The tests the sweep finds missing**, added in the tier their behaviour belongs to (mostly acceptance).
3. **A fix for every behaviour difference those tests expose**, so `unlit` answers as `brd` does (design l. 17-22,
   anti-goal l. 56).

The seven files (206 test functions at `b2635ed`):

| File | Functions |
|---|---|
| `test_cli.py` | 96 |
| `test_cli_app.py` | 14 |
| `test_cli_docs.py` | 10 |
| `test_cli_issues.py` | 9 |
| `test_cli_social.py` | 9 |
| `test_project_scope.py` | 66 |
| `test_cli_leak_guard.py` | 2 (parametrized into a matrix) |

The builder counts them again with `grep -c '^def test_'` on each file and the page's totals must match that count.

## Inherited constraints

| Constraint | Source |
|---|---|
| "The same output": the same JSON envelope and field names, `error.type` names, exit codes and `--pretty` text; ids and timestamps compared by shape | design l. 17-22; card |
| Changing any board behaviour is a non-goal; oddities are ported as they are | design l. 48 |
| A scenario that has no place here (a legacy migration) is listed as not ported, with the reason | design l. 168-169; card |
| Legacy `brd` formats (pre-single-database layout, schema versions 1 to 4) are not ported | design l. 99, l. 200-201 |
| Scope: the current project is the deepest registered folder at or above the working directory; a foreign id is refused with the owner's name; `show` is global | design l. 138-141 |
| Output: one JSON line, `error.type` is `brd`'s class name, exit 0 or 1, `--pretty`/`--human` give `brd`'s text | design l. 153-157 |
| Deliberate renames: `unlit` where `brd` says `brd` in messages, the prompt and the help; `$UNLIT_AUTHOR` before `$BRD_AUTHOR`; the data folder `~/.local/share/unlit/` | design l. 113-119, l. 156-157 |
| The root description stays `A dark software factory.` | spec 02-7-1, B2; `tests/cli/test_root.py` |
| Each command: rendering tests for what is shown, acceptance tests end to end | design l. 164-167 |
| A test builds the state it needs; no tier runs a shared seed; a `conftest.py` holds no data | `docs/project/testing.md` §7 l. 259, §8.3 l. 329-334 |
| Acceptance: one file per command group, a table of arguments and expected envelope and exit code; every row a `pytest.param(..., id=...)` | `docs/project/testing.md` §5.1-5.2 l. 155-175 |
| The acceptance tier may import only what `bootstrap/` builds, plus the standard library and test tools | `uv run xarch where tests/acceptance/test_leak_guard.py` |
| A subtask passes `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` alone | design l. 68-71; card |
| No `#` comments in `unlit/` or `tests/`; docstrings state a contract only; no new runtime dependency | design l. 65-66, l. 72; card |
| Fix the code, never the check: no baseline, no edit of `tests/architecture/test_rules.py`, no loosening of the profile | design l. 57-59; `AGENTS.md` |
| `brd` is read-only; no push, no `uv tool install`, nothing under `~/.local` | card |

## Behaviour

### B1. The parity page `docs/project/board-parity.md`

`docs/` lies outside every `xarch` part, so the page carries no test of its own; its content is checked by the
reviewer against the seven files.

**Layout.**

- A title, `# Board parity with brd`, and one short paragraph: what the page is (the map of `brd`'s CLI tests at
  `b2635ed` to `unlit`'s tests), the three verdicts, and that ids and line numbers refer to `brd` at `b2635ed`.
- A section **Deliberate differences**: one line each for the renames of the constraints table above (the program
  name in usage and messages, the prompt and help texts, `$UNLIT_AUTHOR`, the data folder, the root description), each
  with the `unlit` test that pins it. A row below that differs from `brd` only by one of these says so in its note
  and is still `covered`.
- A section **Differences fixed by this sweep**: one line per behaviour difference the new tests exposed (B3), with
  what `brd` does, what `unlit` did, and the test that now pins it. B2 is the first line.
- One section per file, in the order of the table in *Intent*, headed by the file name and its count, holding one
  table:

  | brd test | Verdict | unlit test | Note |
  |---|---|---|---|

  - **brd test**: `name:line`, the line of its `def`, for example `test_init_twice_succeeds_and_preserves_cards:79`.
    One row per test function, in file order. A parametrized function is one row; when its cases are covered by
    different `unlit` tests, the `unlit test` cell lists each case's test.
  - **Verdict**: exactly one of `covered`, `added`, `not ported`.
  - **unlit test**: one or more `path::test_name`, or `path::test_name[row id]` for a table row. Not line numbers:
    they move. Empty only for `not ported`.
  - **Note**: empty, or one sentence (a deliberate difference, the tier when it is not acceptance, why the cover sits
    lower, the reason it is not ported).
- A closing **Totals** line per file and overall: rows, and how many of each verdict; the rows equal the function
  counts.

**Verdicts.**

- `covered`: a test that existed before this card proves **every** assertion of the `brd` test, modulo deliberate
  differences. A test that proves only part of it does not make the row `covered`.
- `added`: this card added a test, or a row to an existing table, so that every assertion is proved. The cell names
  every test that together covers it, old and new.
- `not ported`: allowed **only** for a test whose behaviour is a legacy migration (design l. 99, l. 168-169). The note
  names the legacy format. Known rows: `test_cli_app.py` `test_commands_migrate_a_v0_board:19` (v0 per-project board
  migrated into the single database) and `test_open_project_closes_connection_when_migration_fails:195` (the failure
  path of `consolidate.migrate`), and `test_project_scope.py` `test_migrate_project_requires_the_project:40` (the
  signature of the legacy schema migration, `db.migrate_project` and `init_project_schema`; the legacy rule wins over
  the signature rule below). A parametrized row is `not ported` only if every case of it is legacy; when some
  cases are, the row names the covering tests for the others and the note names the legacy cases left out. A bare
  tree list is **not** legacy: `unlit import` accepts it (design l. 99-100), so its cases are covered, not dropped.

**Cover outside the acceptance tier.** Many `test_project_scope.py` tests call `brd`'s functions on a connection, not
the CLI, and some `test_cli_app.py` tests inspect `brd`'s Python layout. Their row may name a test in a lower tier
(unit, integration, adapter, rendering) when that test proves the same contract; the note names the tier. A test that
asserts only `brd`'s module structure (`test_cli_is_a_package_exposing_app:13`, `test_ctx_has_exactly_conn_and_project:70`)
is `covered` by the test of the contract it stands for (the built app exposes its command tree:
`tests/acceptance/test_app.py`; a command is handed the current project: the scope tests), and the note says the
structure itself has no counterpart in the rings. The same holds for a test of a Python signature, such as
`test_project_scope.py` `test_insert_paths_require_a_project_id:64` (each insert raises `TypeError` without a project
id): it is `covered` by the adapter and integration tests that prove every write lands in the current project, and its
note says the signature has no counterpart. Such a row is never `not ported`.

**Existing citations.** Many tests already cite `brd` in their ids (`brd test_cli.py:1164`) or in earlier specs
(`grep -rn 'test_project_scope\|test_cli' tests docs/superpowers/specs`). They are a starting point; each row is
still confirmed by reading the `brd` test's assertions against the `unlit` test's.

### B2. The root command is named `unlit`

`brd:tests/test_cli.py:30-33` asserts `Usage: brd` in `--help`. Built with `Typer()` and no name, `unlit`'s app
under `CliRunner` prints `Usage: root [OPTIONS] COMMAND [ARGS]...` (verified at `9bafdd1`), because Click falls back
to the group's name and the group has none.

- The root `Typer` built by `build_app` is named `unlit`. Under `CliRunner`, `--help` and `unlit` with no arguments
  print `Usage: unlit [OPTIONS] COMMAND [ARGS]...`; a subcommand's help prints `Usage: unlit <command> ...`.
- The installed scripts keep showing the name they were started by (`unlit`, or `un`), as Click takes it from
  `argv[0]`; nothing else in the output changes. `--version`, the description and the epilog stay as they are.
- Spec 02-7-1 left this open (its l. 212-213, l. 227-228); this card closes it because the sweep ports the assertion.

### B3. Each missing scenario becomes a test; each difference it exposes is fixed

For every row that is not `covered` and not `not ported`, the builder adds the test (B4 lists those known at spec
time). When a new test fails because `unlit` answers differently from `brd`:

- If the difference is one of the deliberate differences, the test asserts `unlit`'s text and the row's note says so.
- Otherwise the code is fixed to give `brd`'s answer (JSON, `error.type`, exit code, `--pretty` text), the test passes
  with the fix, and the difference is a line of **Differences fixed by this sweep**. The fix lands in the ring the
  behaviour belongs to (`xarch where`), with its lower-tier test if the change is in a use case, rendering or adapter.
- If the fix would need a profile change, a new runtime dependency, or a change to a design decision, the builder
  stops and reports it instead of working around it (`AGENTS.md`).

`brd`'s behaviour is read from its test and source. When they leave it unclear, the builder may run `brd` at
`b2635ed` from its own checkout in a temporary `XDG_DATA_HOME` (never the user's), and never modifies `brd`.

### B4. Scenarios known to be missing at spec time

The explorer matched by test names and spot reads, so this list is a floor, not the whole set. Each is an acceptance
test unless marked otherwise; acceptance tests go into the existing file of their command group, as a new row of an
existing table when one has the same shape.

| # | brd test | What the test proves | Where |
|---|---|---|---|
| 1 | `test_cli.py:31` `test_help_prints_program_description` | `--help` shows `Usage: unlit` (B2); the description is `unlit`'s own (deliberate) | `tests/acceptance/test_app.py` |
| 2 | `test_cli.py:79` `test_init_twice_succeeds_and_preserves_cards` | `init` run again in a project holding a card exits 0 with `ok: true`, and `show <card>` still answers that card | `tests/acceptance/test_projects.py` |
| 3 | `test_cli.py:811` `test_end_to_end_workflow` | init; a story, a blocker, and a subtask under the story blocked by the blocker; `next` holds the blocker only (not the story: a container; not the subtask: blocked); after `update <blocker> --status done`, `next` holds the subtask; `tree <story>` holds the subtask as its first child; `projects` names the project after its folder | `tests/acceptance/test_cards.py` |
| 4 | `test_cli.py:1020` `test_show_pretty_mixed_blockers_keep_order` | a card blocked by a local card, a foreign card and an id never stored: the `blocked by:` line lists `[[Lexer]] (card)`, `<project>: Foreign` and `not-found ghost` in the order of the card's `blocked_by` | `tests/acceptance/test_cards.py` |
| 5 | `test_cli.py:1048` `test_show_pretty_tells_a_same_named_project_apart_by_id` | a blocker in a second project with the **same name** as the current one, at another root, renders as `<name>: Twin`, not as a local `[[Twin]] (card)` | `tests/acceptance/test_cards.py` |
| 6 | `test_cli.py:1077` `test_card_outputs_carry_foreign_blockers` | `blockers` (id, kind, project `{id, name}`, title, status, released) follows the order of `blocked_by` in the answers of `block`, `show`, `list`, `tree`, `add --blocked-by`, `update`, `unblock`; `next` gives `[]` for a free card. Confirm each output shape; add rows for those no test covers | `tests/acceptance/test_cards.py` |
| 7 | `test_cli.py:1128` `test_forget_leaves_a_foreign_card_blocked_until_unblocked` | after the blocker's project is forgotten: `show` reads `blocked`, `refs` holds `{id, kind: null, title: null, origin: explicit}`; `next` leaves the card out; `list` and `tree` read `blocked` and their `blockers` are the not-found entry; `show --pretty` has `blocked by: not-found <id>`; `list --pretty` and `tree --pretty` print no `blocked by`; `unblock` makes it `todo` and ready; `ref remove` empties `refs`; a new `block --by` that id is `CardNotFoundError` and `ref add` is `EntityNotFoundError`. Confirm against `test_cards.py` and `test_refs.py`; add what is missing | `tests/acceptance/test_cards.py`, `tests/acceptance/test_refs.py` |
| 8 | `test_cli_app.py:108` `test_unregistered_dir_is_a_project_not_found_envelope` | `list` from an unregistered folder: exit 1, `ProjectNotFoundError`, the message names `unlit init` and the folder, and the store holds no project afterwards | `tests/acceptance/test_cards.py` |
| 9 | `test_cli_app.py:152` `test_a_stale_marker_in_a_subdirectory_does_not_hide_the_enclosing_project` | an empty `.brd` file in a subfolder of a project: `list` from that subfolder answers the project's card (inventory l. 52: discovery is by registry only) | `tests/acceptance/test_projects.py` |
| 10 | `test_cli_app.py:184` `test_open_project_closes_connection_when_the_root_is_not_registered` | `list` from an unregistered folder answers `ProjectNotFoundError`, and every SQLite connection the command opened is closed afterwards (tracked by wrapping the standard library's `sqlite3.connect` with `monkeypatch`; a closed connection raises `sqlite3.ProgrammingError` matching `closed`); at least one was opened | `tests/acceptance/test_projects.py` |
| 11 | `test_cli_leak_guard.py` (both) | the leak-guard matrix, B5 | new `tests/acceptance/test_leak_guard.py` |

Covered below the acceptance tier, no new test: `test_project_scope.py:123` `test_load_confirm_contract` (an empty
target is never confirmed; a non-empty one refuses without `--yes` and is `Aborted` on an interactive no, writing
nothing): the refusal and `--yes` are acceptance (`tests/acceptance/test_import.py`); the interactive decline is the
rendering test in `tests/cli/commands/test_snapshot.py`, since `CliRunner`'s standard input is never a terminal. The
row's note says so.

### B5. The leak guard

`brd:tests/test_cli_leak_guard.py` proves that no listing or lookup command run from one project shows anything owned
by another project in the same store. `tests/acceptance/test_leak_guard.py` ports it.

**The board each test builds** (no shared seed, testing.md §7): two projects, `alpha` and `bravo`, side by side in the
test's `tmp_path`, both built by the same helper in the file through commands only, identical but for a marker
(`ALPHAMARK`, `BRAVOMARK`). Per side, from its root (`brd:tests/test_cli_leak_guard.py:63-95`):

- `init`;
- `docs/notes.md` containing `# <M> notes\n\nSee [[plan]].\n`, registered with `doc add docs/notes.md --title "<M> notes"
  --tag <m>-tag` (`<m>` the marker in lower case);
- a story `<M> story`; under it `<M> task one` with description `<M> task links [[notes]]`, and `<M> task two` blocked
  by task one;
- an issue `<M> bug`, body `<M> bug about [[notes]]`, blocking task two;
- a comment `<M> comment on [[notes]]` on task one with `--author <M>-author`;
- `ref add <task one> <issue>`;
- an empty folder `sub/deeper`.

The helper then checks its own work (`brd:...:98-115`, "guarding the guard"): `export` from the side's root holds
exactly that project, three cards, the issue, the document, the comment, the tag `{entity_id: <doc>, tag: <m>-tag}`,
the explicit ref `{src_id: <task one>, dst_id: <issue>, origin: explicit}`, and `show <task one>` lists the document
among its refs. A seed that silently failed must fail the test, not pass it.

**A leak** in an output is the other side's marker in any case, or any id the other side owns (project, story, both
tasks, issue, document, comment) that is not exempt (`brd:...:128-131`).

**Guarded commands** (`brd:...:135-153`), each run from both sides, from the root and from `sub/deeper`, in JSON and
with `--pretty`: each run exits 0, its standard output holds the running side's own marker (any case), and it holds no
leak.

| Row id | Arguments (`s` the running side) |
|---|---|
| `list` | `list` |
| `list-status` | `list --status todo` |
| `list-parent` | `list --parent <s.story>` |
| `next` | `next` |
| `next-parent` | `next --parent <s.story>` |
| `tree` | `tree` |
| `tree-root` | `tree <s.story>` |
| `issue-list` | `issue list` |
| `doc-list` | `doc list` |
| `doc-list-tag` | `doc list --tag <s.tag>` |
| `tag-counts` | `tag list` |
| `tag-list` | `tag list <s.doc>` |
| `comment-list` | `comment list <s.task_one>` |
| `show-card` | `show <s.task_one>` |
| `show-issue` | `show <s.issue>` |
| `show-doc` | `show <s.doc>` |
| `export` | `export` |

**Foreign ids** (`brd:...:174-210`), each run from both sides' roots with the other side's id, in JSON and with
`--pretty`:

| Row id | Arguments (`o` the other side) | Answer |
|---|---|---|
| `list-parent-foreign` | `list --parent <o.story>` | exit 0; in JSON exactly `{"ok": true, "data": []}` |
| `next-parent-foreign` | `next --parent <o.story>` | exit 1, `CardNotFoundError` |
| `tree-root-foreign` | `tree <o.story>` | exit 1, `CardNotFoundError` |
| `comment-list-foreign` | `comment list <o.task_one>` | exit 1, `CardNotFoundError` |
| `tag-list-foreign` | `tag list <o.doc>` | exit 1, `DocumentNotFoundError` |

A refusal in JSON has `error.type` the named type; with `--pretty` its standard output starts with
`Error (<type>): `. The output holds no leak, with the other side's project id and the arguments given exempt (a
refusal names the id it was given and its owning project by design).

**Shape.** One table per kind of check: a row per command above (17 and 5 rows), its `id` the row id with the `brd`
line cited, as existing ids do (`"list (brd test_cli_leak_guard.py:136)"`). Within a row the test builds the board
once and runs every side × working directory × mode combination, asserting the list of failing combinations (each
named `<command> from <side> at <cwd> (<mode>)`) equals `[]`, so one failure names every combination that leaks.
The two `brd` functions are each one row of the parity page naming the two tables.

The file must not add more than about 15 seconds to `uv run pytest -q` on this machine (the suite runs in about 32 s at
`9bafdd1`); if building the board per row costs more, the builder reports the measured time rather than introducing a
shared seed.

### B6. Error paths the sweep must keep

These are the failure answers the scenarios above pin; each one is asserted on `error.type` and exit code in JSON,
and on the `Error (<type>): <message>` line for the `--pretty` cases where `brd` asserts that line (the leak guard's
foreign rows assert only the `Error (<type>): ` prefix, B5):

- `ProjectNotFoundError`, exit 1, message `no registered project at or above <folder>; run \`unlit init\` there`
  (B4 #8, #10);
- `CardNotFoundError` for a foreign card under `next --parent`, `tree`, `comment list`, and for `block --by` a
  forgotten id (B4 #7, B5);
- `DocumentNotFoundError` for `tag list` of a foreign document (B5);
- `EntityNotFoundError` for `ref add` to a forgotten id (B4 #7).

## Tests

| Test | Tier | Why that tier |
|---|---|---|
| `--help` and no arguments print `Usage: unlit` (B2, B4 #1) | acceptance, `tests/acceptance/test_app.py` | the program name is set where the app is wired (`build_app`); only the built app shows it |
| `init` again keeps the cards (B4 #2) | acceptance, `tests/acceptance/test_projects.py` | two commands end to end over the real store |
| the end-to-end workflow (B4 #3) | acceptance, `tests/acceptance/test_cards.py` | a sequence of commands through the real wiring |
| mixed blockers keep order; a same-named project is told apart (B4 #4, #5) | acceptance, `tests/acceptance/test_cards.py` | `show --pretty` text over real stored edges and two registered projects |
| foreign blockers in every card output (B4 #6) | acceptance, `tests/acceptance/test_cards.py` (new rows or one table over the outputs) | the same field across eight commands' envelopes |
| the forget chain (B4 #7) | acceptance, `tests/acceptance/test_cards.py` and `test_refs.py` | `forget` then reads and writes through every command |
| unregistered folder registers nothing (B4 #8) | acceptance, `tests/acceptance/test_cards.py` | the envelope and the store's state after a command |
| a stale `.brd` file hides nothing (B4 #9) | acceptance, `tests/acceptance/test_projects.py` | discovery from a working directory, end to end |
| connections are closed on a refusal (B4 #10) | acceptance, `tests/acceptance/test_projects.py` | `platform/` has no tier of its own (`xarch where tests/platform/...`: "lies in no tier"); the behaviour is observable only through a whole command |
| the leak guard (B5) | acceptance, `tests/acceptance/test_leak_guard.py` | every listing and lookup command, both sides, through the real wiring |
| any further gap the sweep finds | the tier of the behaviour: acceptance for a command's answer; rendering, integration or unit when the row's cover belongs there and the fix lives there | testing.md §2-3 |
| the tests of a fix B3 makes | the ring the fix lands in, plus the acceptance row that exposed it | design l. 159-167 |

The three gates pass with the whole card: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.

## Out of scope

- The README's board section: story 7's other card (design l. 188).
- `brd` test files other than the seven (`test_core.py`, `test_snapshot.py`, `test_pretty.py`, `test_master.py`, ...):
  their behaviour was ported by the stories that own them; this card does not map them.
- A side-by-side run of `brd` and `unlit` as a suite test (design l. 91; phase 04, roadmap item 4.1).
- The `--pretty` meaning of the `profile` commands (design l. 197-199).
- Legacy migrations and formats (design l. 99, l. 200-201): recorded as not ported, never implemented.
- Any change to `brd`, to `tests/architecture/test_rules.py`, or to the profile.
- Changing a behaviour `brd` has, even an odd one (design l. 48): an oddity found is ported and, if new, noted on the
  page.

## For the planner

- One task per group of rows that share a file and a fixture, each ending green on the three gates: (a) B2 with its
  test; (b) the `test_cli.py` gaps (B4 #2-#7); (c) the `test_cli_app.py` gaps (B4 #8-#10); (d) the leak guard (B5);
  (e) the parity page, row by row for all 206 functions, including the confirmation of every row the explorer marked
  covered, with any further gap it finds added and fixed in the same task.
- Task (e) is the long one and is where unlisted gaps surface: its steps should go file by file, and for each `brd`
  test read its assertions, find the `unlit` test, compare, and either write the row or add the test first.
- Helpers (`_data`, `_error`, `_sql`, `_project`) are redefined per test file, as the existing acceptance files do;
  no test file imports another. `cwd` is set with `monkeypatch.chdir`. Lines stay within 140 characters. Parametrize
  names are one comma-separated string; rows are `pytest.param` with an `id`.
- The `client` and `settings` fixtures of `tests/acceptance/conftest.py` give a `CliRunner` over `build_app` on a
  temporary `XDG_DATA_HOME`; the store can be read for assertions with the standard library's `sqlite3` at
  `settings.data_dir / "unlit.db"`, as existing acceptance files do.

---

# 02.7.2 acceptance: sweep brd's CLI tests for what is still missing Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Map all 206 test functions of `brd`'s seven CLI test files to the `unlit` tests that prove them, add every test
still missing, fix every difference those tests expose, and name the root command `unlit`.

**Architecture:** One source change (`Typer(name="unlit")` in `unlit/bootstrap/app.py`, B2). Everything else is tests,
mostly acceptance tests appended to the existing file of their command group, plus one new file
`tests/acceptance/test_leak_guard.py` and the page `docs/project/board-parity.md`. The sweep was run at planning time
against `9bafdd1`: every test below was dry-run in a copy of the tree, and with all of them applied the three gates pass
(3268 tests, ruff clean, `xarch check --strict` clean) and no new test exposed a behaviour difference besides B2. A test that
fails for the engineer is handled by Task 2 Step 8 (fix the code to `brd`'s answer, never the test, unless the difference is
a deliberate one).

**Tech Stack:** Python 3.13, Typer/Click (`typer.testing.CliRunner`), pytest, SQLite (`sqlite3`), `uv`, ruff (line length
140), `xarch`.

**Spec:** `docs/superpowers/specs/02-7-2-acceptance-sweep-2f73d499.md` (prepended above). `brd` is read at
`/home/mtts/Code/brd`, commit `b2635ed`, read-only.

## Global Constraints

- "The same output": the same JSON envelope and field names, `error.type` names, exit codes and `--pretty` text; ids and timestamps compared by shape (design l. 17-22).
- Changing any board behaviour is a non-goal; oddities are ported as they are (design l. 48).
- Legacy `brd` formats (pre-single-database layout, schema versions 1 to 4) are not ported; such a test is `not ported`, with the reason.
- Deliberate renames: `unlit` where `brd` says `brd` in messages, the prompt and the help; `$UNLIT_AUTHOR` before `$BRD_AUTHOR`; the data folder `~/.local/share/unlit/`.
- The root description stays `A dark software factory.`
- A test builds the state it needs; no tier runs a shared seed; a `conftest.py` holds no data.
- Acceptance: one file per command group; every table row a `pytest.param(..., id=...)`; parametrize names one comma-separated string.
- The acceptance tier may import only what `bootstrap/` builds, plus the standard library and test tools.
- Helpers (`_data`, `_error`, `_sql`, `_project`) are redefined per test file; no test file imports another; `cwd` is set with `monkeypatch.chdir`; lines stay within 140 characters.
- Every task ends with `uv run pytest -q`, `uv run ruff check` and `uv run xarch check --strict` passing.
- No `#` comments in `unlit/` or `tests/`; docstrings state a contract only; no new runtime dependency.
- Fix the code, never the check: no baseline, no edit of `tests/architecture/test_rules.py`, no loosening of the profile.
- `brd` is read-only; no push, no `uv tool install`, nothing under `~/.local`.
- If a fix would need a profile change, a new runtime dependency, or a change to a design decision, stop and report it.

## Review Focus

1. **An installed script keeps its own name.** Naming the root `Typer` could make `un --help` print `Usage: unlit`; a user
   who started `un` expects `Usage: un`. Pinned by `test_an_installed_script_shows_the_name_it_was_started_by` (Task 1).
2. **A usage error names the program.** After B2, `unlit add` with no title must print `Usage: unlit add [OPTIONS]` and
   `Try 'unlit add --help' for help.` on stderr, exit 2, nothing on stdout. Pinned by
   `test_a_usage_error_names_the_program_unlit` (Task 1).
3. **Connections are closed when a command succeeds, not only when it is refused.** B4 #10 checks the refusal path only;
   a leaked connection on the common path would hold the WAL file open. Pinned by
   `test_a_command_that_succeeds_closes_every_connection_it_opened` (Task 3).
4. **A `.brd` file that is not empty hides nothing either.** Old `brd` checkouts leave a marker with text in it, not only
   an empty one. Pinned by the row `a file with a legacy marker's text` of `test_an_empty_brd_file_in_a_subfolder_hides_nothing`
   (Task 3).
5. **`--human` reads like `--pretty` for a same-named project.** Users type either flag. Pinned by the `--human` row of
   `test_pretty_show_tells_a_same_named_project_apart` (Task 2).

## Task order and shape

Tasks 1-4 are the spec's (a)-(d). The spec's task (e), the long sweep, is split in four so each can be reviewed alone:
Tasks 5, 6 and 7 add the further gaps the planning sweep found, file by file (`test_cli.py`; the four small files;
`test_project_scope.py`), and Task 8 writes the page, row by row for all 206 functions, and confirms every row. Task 8
depends on the test names Tasks 1-7 produce; Tasks 1-7 are independent of each other except that they append to the same
test files, so run them in order.

---

### Task 1: The root command is named `unlit` (B2, B4 #1)

**Files:**
- Modify: `unlit/bootstrap/app.py` (the line `cli = Typer()` inside `build_app`)
- Test: `tests/acceptance/test_app.py`

**Interfaces:**
- Consumes: `build_app(settings: Settings) -> App` from `unlit/bootstrap/app.py`; the `settings` fixture of `tests/acceptance/conftest.py`.
- Produces: `App.cli` is `Typer(name="unlit")`. Later tasks need nothing else from this one; the parity page (Task 8) cites
  `tests/acceptance/test_app.py::test_the_help_names_the_program_unlit[...]` by the row ids below.

- [ ] **Step 1: Write the failing test**

Make the imports of `tests/acceptance/test_app.py` read exactly (ruff's isort order):

```python
import json
import sys

import pytest
from typer.testing import CliRunner

from unlit.bootstrap.app import build_app
```

and append:

```python
@pytest.mark.parametrize("args, usage, described", [
    pytest.param(["--help"], "Usage: unlit [OPTIONS] COMMAND [ARGS]...", True, id="the root help (brd test_cli.py:31)"),
    pytest.param([], "Usage: unlit [OPTIONS] COMMAND [ARGS]...", True, id="no arguments (brd test_cli.py:37)"),
    pytest.param(["list", "--help"], "Usage: unlit list [OPTIONS]", False, id="a command's help"),
    pytest.param(["doc", "--help"], "Usage: unlit doc [OPTIONS] COMMAND [ARGS]...", False, id="a group's help"),
])
def test_the_help_names_the_program_unlit(settings, args, usage, described):
    app = build_app(settings)
    result = CliRunner().invoke(app.cli, args, obj=app)
    assert (usage in result.output, "Usage: root" in result.output, "A dark software factory." in result.output) == (
        True, False, described)


def test_a_usage_error_names_the_program_unlit(settings):
    app = build_app(settings)
    result = CliRunner().invoke(app.cli, ["add"], obj=app)
    assert (result.exit_code, result.stdout, "Usage: unlit add [OPTIONS]" in result.stderr,
            "Try 'unlit add --help' for help." in result.stderr) == (2, "", True, True)


def test_an_installed_script_shows_the_name_it_was_started_by(settings, monkeypatch, capsys):
    app = build_app(settings)
    monkeypatch.setattr(sys, "argv", ["/home/someone/.local/bin/un", "--help"])
    with pytest.raises(SystemExit) as stopped:
        app.cli(obj=app)
    shown = capsys.readouterr().out
    assert (stopped.value.code, "Usage: un [OPTIONS] COMMAND [ARGS]..." in shown, "Usage: unlit" in shown) == (0, True, False)
```

`described` holds the deliberate difference: the root help keeps `unlit`'s description, not `brd`'s
`Local kanban board for tracking work, no visual UI.`; a subcommand's help does not show the root description.
The help is printed in a Rich panel 80 columns wide under `CliRunner`; each usage string above fits on its line, as the
check run at planning time showed (`Usage: unlit doc [OPTIONS] COMMAND [ARGS]...`).

- [ ] **Step 2: Run the test to verify it fails**

Run: `uv run pytest tests/acceptance/test_app.py -q`
Expected: the four rows of `test_the_help_names_the_program_unlit` and `test_a_usage_error_names_the_program_unlit` FAIL
(`Usage: root ...` and `Try 'root add --help'` are printed); the two older tests pass, and so does
`test_an_installed_script_shows_the_name_it_was_started_by`: it guards that the fix keeps an installed script's own name
(`un`), which Click takes from `argv[0]`, so it is green before and after.

- [ ] **Step 3: Write the minimal implementation**

In `unlit/bootstrap/app.py`, replace

```python
    cli = Typer()
```

with

```python
    cli = Typer(name="unlit")
```

Nothing else changes: `main()` still calls `app.cli(obj=app)`, and Click takes the program name of an installed script from
`argv[0]` (so `un --help` still says `Usage: un`), while `CliRunner` takes it from the group's name.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/acceptance/test_app.py tests/cli/test_root.py tests/acceptance/test_prompt.py -q`
Expected: PASS (all).

- [ ] **Step 5: Run the three gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; no `strict:` finding.

- [ ] **Step 6: Commit**

```bash
git add unlit/bootstrap/app.py tests/acceptance/test_app.py
git commit -m "fix: the root command is named unlit, so the help says Usage: unlit as brd's says Usage: brd"
```

---

### Task 2: The `test_cli.py` scenarios still missing (B4 #2-#7)

**Files:**
- Modify: `tests/acceptance/test_projects.py` (append one test)
- Modify: `tests/acceptance/test_cards.py` (append five tests at the end of the file)
- Test: the same two files

**Interfaces:**
- Consumes, in `tests/acceptance/test_cards.py` (already defined there, do not redefine): `_data(result) -> dict`,
  `_error(result) -> dict`, `_project(client, folder: Path, monkeypatch) -> dict` (makes the folder, `chdir`s into it,
  runs `init`), `_sql(settings, sql, *parameters) -> list[tuple]`, `_block_by_sql(settings, card_id, *blocker_ids)`,
  `_shown(result) -> str` (asserts exit 0 and empty stderr), `NEVER` (a UUID never stored), the `home` fixture (folder
  `tmp_path / "home"`, the working directory, `init`ed; its project is named `home`).
- Consumes, in `tests/acceptance/test_projects.py`: `_data`, the `repo` fixture (folder `tmp_path / "myrepo"`, the working
  directory, not `init`ed).
- Produces (test names the parity page cites in Task 8):
  - `tests/acceptance/test_projects.py::test_init_again_keeps_the_cards_of_the_project`
  - `tests/acceptance/test_cards.py::test_the_workflow_from_init_to_a_released_subtask`
  - `tests/acceptance/test_cards.py::test_pretty_show_lists_mixed_blockers_in_the_order_of_blocked_by`
  - `tests/acceptance/test_cards.py::test_pretty_show_tells_a_same_named_project_apart`
  - `tests/acceptance/test_cards.py::test_every_card_answer_carries_foreign_blockers_in_the_order_of_blocked_by`
  - `tests/acceptance/test_cards.py::test_a_card_blocked_by_a_forgotten_projects_card_stays_blocked_until_unblocked`

`blocked_by` in `unlit` is ascending by id (`test_blockers_are_ascending_by_id_whatever_order_they_were_stored_in`), and
`brd`'s tests read the order from `blocked_by` the same way, so each test below builds its expectation from the answer's own
`blocked_by`, never from the order the edges were added in.

- [ ] **Step 1: Write the `init` again test (B4 #2, brd `test_cli.py:79`)**

Append to `tests/acceptance/test_projects.py`:

```python
def test_init_again_keeps_the_cards_of_the_project(client, repo: Path):
    project = _data(client(["init"]))
    card = _data(client(["add", "--title", "Existing card"]))
    again = _data(client(["init"]))
    shown = _data(client(["show", card["id"]]))
    assert (again["id"], shown["id"], shown["title"], shown["project"]["id"]) == (project["id"], card["id"], "Existing card",
                                                                                   project["id"])
```

- [ ] **Step 2: Write the end-to-end workflow test (B4 #3, brd `test_cli.py:811`)**

Append to `tests/acceptance/test_cards.py`:

```python
def test_the_workflow_from_init_to_a_released_subtask(client, home):
    story = _data(client(["add", "--title", "Story: ship feature"]))["id"]
    blocker = _data(client(["add", "--title", "Subtask: write migration"]))["id"]
    subtask = _data(client(["add", "--title", "Subtask: write endpoint", "--parent", story, "--blocked-by", blocker]))["id"]
    before = [card["id"] for card in _data(client(["next"]))]
    _data(client(["update", blocker, "--status", "done"]))
    after = [card["id"] for card in _data(client(["next"]))]
    [root] = _data(client(["tree", story]))
    assert (before, after, root["id"], root["children"][0]["id"], _data(client(["projects"]))[0]["name"]) == (
        [blocker], [subtask], story, subtask, "home")
```

- [ ] **Step 3: Write the mixed blockers test (B4 #4, brd `test_cli.py:1020`)**

Append to `tests/acceptance/test_cards.py`:

```python
def test_pretty_show_lists_mixed_blockers_in_the_order_of_blocked_by(client, settings, tmp_path: Path, monkeypatch, home):
    away = _project(client, tmp_path / "away", monkeypatch)
    foreign = _data(client(["add", "--title", "Foreign"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    lexer = _data(client(["add", "--title", "Lexer"]))["id"]
    mine = _data(client(["add", "--title", "mine", "--blocked-by", lexer, "--blocked-by", foreign]))["id"]
    _block_by_sql(settings, mine, NEVER)
    rendered = {lexer: "[[Lexer]] (card)", foreign: f"{away['name']}: Foreign", NEVER: f"not-found {NEVER}"}
    blocked_by = _data(client(["show", mine]))["blocked_by"]
    line = "blocked by: " + ", ".join(rendered[blocker] for blocker in blocked_by)
    assert (sorted(blocked_by), line in _shown(client(["show", mine, "--pretty"])).splitlines()) == (sorted(rendered), True)
```

- [ ] **Step 4: Write the same-named project test (B4 #5, brd `test_cli.py:1048`)**

The twin is a second registered project named like the current one (`home`) at another root; it is built through
`init --name`, not by SQL.

```python
@pytest.mark.parametrize("flag", ["--pretty", "--human"])
def test_pretty_show_tells_a_same_named_project_apart(client, tmp_path: Path, monkeypatch, home, flag):
    mine = _data(client(["add", "--title", "mine"]))["id"]
    twin_folder = tmp_path / "twin"
    twin_folder.mkdir()
    monkeypatch.chdir(twin_folder)
    twin = _data(client(["init", "--name", home["name"]]))
    twin_card = _data(client(["add", "--title", "Twin"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    _data(client(["block", mine, "--by", twin_card]))
    lines = _shown(client(["show", mine, flag])).splitlines()
    assert (twin["name"], twin["id"] != home["id"], f"blocked by: {home['name']}: Twin" in lines,
            "blocked by: [[Twin]] (card)" in lines) == ("home", True, True, False)
```

- [ ] **Step 5: Write the foreign blockers in every card answer test (B4 #6, brd `test_cli.py:1077`)**

The foreign issue is opened through `issue open` in the other project, so its title and status are the store's own.

```python
def test_every_card_answer_carries_foreign_blockers_in_the_order_of_blocked_by(client, tmp_path: Path, monkeypatch, home):
    away = _project(client, tmp_path / "away", monkeypatch)
    foreign = _data(client(["add", "--title", "Foreign"]))["id"]
    foreign_issue = _data(client(["issue", "open", "--title", "Foreign issue"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    owner = {"id": away["id"], "name": away["name"]}
    expected = {
        foreign: {"id": foreign, "kind": "card", "project": owner, "title": "Foreign", "status": "todo", "released": False},
        foreign_issue: {"id": foreign_issue, "kind": "issue", "project": owner, "title": "Foreign issue", "status": "open",
                        "released": False},
    }
    mine = _data(client(["add", "--title", "mine"]))["id"]
    _data(client(["block", mine, "--by", foreign]))
    blocked = _data(client(["block", mine, "--by", foreign_issue]))
    [listed] = [card for card in _data(client(["list"])) if card["id"] == mine]
    [node] = [node for node in _data(client(["tree"])) if node["id"] == mine]
    answers = [blocked, _data(client(["show", mine])), listed, node]
    assert [(sorted(answer["blocked_by"]), answer["blockers"] == [expected[b] for b in answer["blocked_by"]]) for answer in answers] == [
        (sorted([foreign, foreign_issue]), True)] * 4
    added = _data(client(["add", "--title", "t", "--blocked-by", foreign]))
    updated = _data(client(["update", added["id"], "--title", "t2"]))
    unblocked = _data(client(["unblock", mine, "--by", foreign]))
    free = _data(client(["add", "--title", "free"]))["id"]
    assert ((added["blocked_by"], added["blockers"]), updated["blockers"], (unblocked["blocked_by"], unblocked["blockers"]),
            [card["blockers"] for card in _data(client(["next"])) if card["id"] == free]) == (
        ([foreign], [expected[foreign]]), [expected[foreign]], ([foreign_issue], [expected[foreign_issue]]), [[]])
```

- [ ] **Step 6: Write the forget chain test (B4 #7, brd `test_cli.py:1128`)**

Everything goes through commands, as `brd`'s test does: the edge is made by `block`, the reference by `ref add`.

```python
def test_a_card_blocked_by_a_forgotten_projects_card_stays_blocked_until_unblocked(client, tmp_path: Path, monkeypatch, home):
    away = _project(client, tmp_path / "away", monkeypatch)
    theirs = _data(client(["add", "--title", "theirs"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    mine = _data(client(["add", "--title", "mine"]))["id"]
    _data(client(["block", mine, "--by", theirs]))
    _data(client(["ref", "add", mine, theirs]))
    _data(client(["forget", "--project", away["id"]]))
    gone = [{"id": theirs, "kind": None, "project": None, "title": None, "status": "not-found", "released": False}]
    shown = _data(client(["show", mine]))
    assert (shown["status"], shown["blocked_by"], shown["blockers"], shown["refs"]) == (
        "blocked", [theirs], gone, [{"id": theirs, "kind": None, "title": None, "origin": "explicit"}])
    ready = [card["id"] for card in _data(client(["next"]))]
    listed = [(card["id"], card["status"], card["blockers"]) for card in _data(client(["list"]))]
    nodes = [(node["id"], node["status"], node["blockers"]) for node in _data(client(["tree"]))]
    assert (ready, listed, nodes) == ([], [(mine, "blocked", gone)], [(mine, "blocked", gone)])
    texts = (_shown(client(["show", mine, "--pretty"])), _shown(client(["list", "--pretty"])), _shown(client(["tree", "--pretty"])))
    assert (f"blocked by: not-found {theirs}" in texts[0].splitlines(), "blocked by" in texts[1] + texts[2]) == (True, False)
    unblocked = _data(client(["unblock", mine, "--by", theirs]))
    assert ((unblocked["blocked_by"], unblocked["status"]), mine in [card["id"] for card in _data(client(["next"]))],
            _data(client(["ref", "remove", mine, theirs]))["refs"]) == (([], "todo"), True, [])
    assert (_error(client(["block", mine, "--by", theirs]))["type"], _error(client(["ref", "add", mine, theirs]))["type"]) == (
        "CardNotFoundError", "EntityNotFoundError")
```

- [ ] **Step 7: Run the new tests**

Run: `uv run pytest tests/acceptance/test_projects.py tests/acceptance/test_cards.py -q -k "init_again_keeps_the_cards or workflow_from_init or mixed_blockers_in_the_order or same_named_project_apart or every_card_answer_carries or stays_blocked_until_unblocked"`
Expected: 7 passed (the same-named test has two rows). The planning dry run passed each of them against `9bafdd1`. They port
tests of behaviour `unlit` already has, so there is no RED step of their own; a test that fails exposes a difference from
`brd`, and Step 8 handles it.

- [ ] **Step 8: Fix any difference a new test exposed (B3)**

For each failing test: read the `brd` test (`/home/mtts/Code/brd/tests/test_cli.py` at the line cited in the step) and the
`brd` source it exercises; if the failure is one of the deliberate differences (program name, `$UNLIT_AUTHOR`, data folder,
root description), change the test to assert `unlit`'s text and note it for the parity page; otherwise run `uv run xarch where
<file>` on the module that produces the answer, fix it there to give `brd`'s answer, add the lower-tier test for the fix in the
tier `xarch where` names for that file (a rendering fix gets a row in `tests/cli/commands/test_<group>.py`; a use case fix gets
a row in its integration table under `tests/modules/board/`), and write down, for Task 8's **Differences fixed by this sweep**
section, one line: what `brd` does, what `unlit` did, the test that now pins it. If a fix needs a profile change, a new runtime
dependency or a change to a design decision, stop and report it instead.

- [ ] **Step 9: Run the three gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass.

- [ ] **Step 10: Commit**

```bash
git add tests/acceptance/test_projects.py tests/acceptance/test_cards.py
git commit -m "test: port brd's init-again, end-to-end, mixed and same-named blockers, foreign blockers and forget-chain scenarios"
```

(Add to `git add` every source and lower-tier test file Step 8 changed, and say what it fixed in the commit message.)

---

### Task 3: The `test_cli_app.py` scenarios still missing (B4 #8-#10)

**Files:**
- Modify: `tests/acceptance/test_cards.py` (append one test)
- Modify: `tests/acceptance/test_projects.py` (append two tests)

**Interfaces:**
- Consumes in `tests/acceptance/test_cards.py`: `_error`, `_sql`, `_data`, `home`; in `tests/acceptance/test_projects.py`:
  `_data`, `_error` (defined at about line 382: asserts exit 1, empty stderr, one line, `["ok", "error"]` and
  `["type", "message"]`), the `repo` fixture, `sqlite3` (already imported).
- Produces (cited by Task 8):
  - `tests/acceptance/test_cards.py::test_list_from_an_unregistered_folder_is_refused_and_registers_nothing`
  - `tests/acceptance/test_projects.py::test_an_empty_brd_file_in_a_subfolder_hides_nothing`
  - `tests/acceptance/test_projects.py::test_a_refusal_for_an_unregistered_folder_closes_every_connection_it_opened`
  - `tests/acceptance/test_projects.py::test_a_command_that_succeeds_closes_every_connection_it_opened` (Review Focus)

- [ ] **Step 1: Write the unregistered folder test (B4 #8, brd `test_cli_app.py:108`)**

Append to `tests/acceptance/test_cards.py`. The store exists after the refusal (a command opens and migrates it before it
looks for the project, as `brd` does), so it can be read:

```python
def test_list_from_an_unregistered_folder_is_refused_and_registers_nothing(client, settings, tmp_path: Path, monkeypatch):
    folder = tmp_path / "repo"
    folder.mkdir()
    monkeypatch.chdir(folder)
    error = _error(client(["list"]))
    assert (error, _sql(settings, "SELECT COUNT(*) FROM projects")) == (
        {"type": "ProjectNotFoundError", "message": f"no registered project at or above {folder.resolve()}; run `unlit init` there"},
        [(0,)])
```

- [ ] **Step 2: Write the stale marker test (B4 #9, brd `test_cli_app.py:152`)**

Append to `tests/acceptance/test_projects.py`:

```python
@pytest.mark.parametrize("marker", [
    pytest.param("", id="an empty file (brd test_cli_app.py:152)"),
    pytest.param("legacy marker\n", id="a file with a legacy marker's text"),
])
def test_an_empty_brd_file_in_a_subfolder_hides_nothing(client, repo: Path, monkeypatch, marker):
    _data(client(["init"]))
    card = _data(client(["add", "--title", "Root card"]))["id"]
    sub = repo / "sub"
    sub.mkdir()
    (sub / ".brd").write_text(marker, encoding="utf-8")
    monkeypatch.chdir(sub)
    assert [item["id"] for item in _data(client(["list"]))] == [card]
```

- [ ] **Step 3: Write the closed connections test (B4 #10, brd `test_cli_app.py:184`)**

Append to `tests/acceptance/test_projects.py`. `unlit/platform/sql/client.py` calls `sqlite3.connect` through the module
attribute at call time, so wrapping the standard library's function catches every connection a command opens:

```python
def test_a_refusal_for_an_unregistered_folder_closes_every_connection_it_opened(client, repo: Path, monkeypatch):
    opened: list[sqlite3.Connection] = []
    real_connect = sqlite3.connect

    def tracking_connect(*args, **kwargs) -> sqlite3.Connection:
        connection = real_connect(*args, **kwargs)
        opened.append(connection)
        return connection

    monkeypatch.setattr(sqlite3, "connect", tracking_connect)
    error = _error(client(["list"]))
    monkeypatch.undo()
    assert (error["type"], len(opened) > 0) == ("ProjectNotFoundError", True)
    for connection in opened:
        with pytest.raises(sqlite3.ProgrammingError, match="closed"):
            connection.execute("SELECT 1")
```

Append, after it, the same check on a command that succeeds:

```python
def test_a_command_that_succeeds_closes_every_connection_it_opened(client, repo: Path, monkeypatch):
    _data(client(["init"]))
    opened: list[sqlite3.Connection] = []
    real_connect = sqlite3.connect

    def tracking_connect(*args, **kwargs) -> sqlite3.Connection:
        connection = real_connect(*args, **kwargs)
        opened.append(connection)
        return connection

    monkeypatch.setattr(sqlite3, "connect", tracking_connect)
    listed = _data(client(["list"]))
    monkeypatch.undo()
    assert (listed, len(opened) > 0) == ([], True)
    for connection in opened:
        with pytest.raises(sqlite3.ProgrammingError, match="closed"):
            connection.execute("SELECT 1")
```

`monkeypatch.undo()` also undoes the `repo` fixture's `chdir`, which is harmless here since nothing runs after it but the
checks on the connections.

- [ ] **Step 4: Run the new tests**

Run: `uv run pytest tests/acceptance/test_cards.py tests/acceptance/test_projects.py -q -k "unregistered_folder or empty_brd_file or succeeds_closes"`
Expected: PASS. If one fails, apply Task 2 Step 8 to it.

- [ ] **Step 5: Run the three gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass.

- [ ] **Step 6: Commit**

```bash
git add tests/acceptance/test_cards.py tests/acceptance/test_projects.py
git commit -m "test: port brd's unregistered-folder envelope, stale-marker discovery and closed-connection scenarios"
```

---

### Task 4: The leak guard (B5, B4 #11)

**Files:**
- Create: `tests/acceptance/test_leak_guard.py`

**Interfaces:**
- Consumes: the `client` fixture of `tests/acceptance/conftest.py` (`client(args: list[str], input=None)` runs the built app
  under `CliRunner` on a temporary `XDG_DATA_HOME`); `tmp_path`, `monkeypatch`.
- Produces (cited by Task 8): `tests/acceptance/test_leak_guard.py::test_nothing_from_the_other_project_leaks` (17 rows) and
  `tests/acceptance/test_leak_guard.py::test_a_foreign_id_reveals_no_foreign_content` (5 rows).

- [ ] **Step 1: Check where the file goes**

Run: `uv run xarch where tests/acceptance/test_leak_guard.py`
Expected: `kind: test, acceptance tier`; `test code: from tests/acceptance/ only`.

- [ ] **Step 2: Write the file**

Create `tests/acceptance/test_leak_guard.py`:

```python
import json
from dataclasses import dataclass
from pathlib import Path

import pytest

SIDES = ("alpha", "bravo")
MARKERS = {"alpha": "ALPHAMARK", "bravo": "BRAVOMARK"}
CWDS = {"root": Path("."), "sub/deeper": Path("sub/deeper")}
MODES = {"json": [], "pretty": ["--pretty"]}


@dataclass(frozen=True)
class Side:
    marker: str
    root: Path
    project: str
    story: str
    task_one: str
    task_two: str
    issue: str
    doc: str
    comment: str

    @property
    def tag(self) -> str:
        return f"{self.marker.lower()}-tag"

    @property
    def ids(self) -> set[str]:
        return {self.project, self.story, self.task_one, self.task_two, self.issue, self.doc, self.comment}


def _data(result) -> object:
    assert (result.exit_code, result.stderr, result.stdout.count("\n")) == (0, "", 1), result.output
    document = json.loads(result.stdout)
    assert (list(document), document["ok"]) == (["ok", "data"], True)
    return document["data"]


def _nodes(nodes: list[dict]) -> list[dict]:
    return [each for node in nodes for each in [node, *_nodes(node["children"])]]


def _seed(client, name: str, root: Path, monkeypatch) -> Side:
    marker = MARKERS[name]
    root.mkdir()
    monkeypatch.chdir(root)
    project = _data(client(["init"]))["id"]
    (root / "docs").mkdir()
    (root / "docs" / "notes.md").write_text(f"# {marker} notes\n\nSee [[plan]].\n", encoding="utf-8")
    doc = _data(client(["doc", "add", "docs/notes.md", "--title", f"{marker} notes", "--tag", f"{marker.lower()}-tag"]))["id"]
    story = _data(client(["add", "--title", f"{marker} story"]))["id"]
    one = _data(client(["add", "--title", f"{marker} task one", "--parent", story,
                        "--description", f"{marker} task links [[notes]]"]))["id"]
    two = _data(client(["add", "--title", f"{marker} task two", "--parent", story, "--blocked-by", one]))["id"]
    issue = _data(client(["issue", "open", "--title", f"{marker} bug", "--body", f"{marker} bug about [[notes]]", "--blocks", two]))["id"]
    comment = _data(client(["comment", "add", one, f"{marker} comment on [[notes]]", "--author", f"{marker}-author"]))["id"]
    _data(client(["ref", "add", one, issue]))
    (root / "sub" / "deeper").mkdir(parents=True)
    return Side(marker, root, project, story, one, two, issue, doc, comment)


def _seeded(client, side: Side, monkeypatch) -> tuple:
    monkeypatch.chdir(side.root)
    [entry] = _data(client(["export"]))["projects"]
    shown = _data(client(["show", side.task_one]))
    return (entry["project"]["id"], len(_nodes(entry["cards"])), [item["id"] for item in entry["issues"]],
            [item["id"] for item in entry["documents"]], [item["id"] for item in entry["comments"]], entry["tags"], entry["refs"],
            side.doc in {ref["id"] for ref in shown["refs"]})


def _board(client, tmp_path: Path, monkeypatch) -> dict[str, Side]:
    sides = {name: _seed(client, name, tmp_path / name, monkeypatch) for name in SIDES}
    assert [_seeded(client, side, monkeypatch) for side in sides.values()] == [
        (side.project, 3, [side.issue], [side.doc], [side.comment], [{"entity_id": side.doc, "tag": side.tag}],
         [{"src_id": side.task_one, "dst_id": side.issue, "origin": "explicit"}], True) for side in sides.values()]
    return sides


def _other(sides: dict[str, Side], name: str) -> Side:
    return sides["bravo" if name == "alpha" else "alpha"]


def _leaks(out: str, other: Side, exempt: frozenset[str] = frozenset()) -> list[str]:
    found = [other.marker] if other.marker.lower() in out.lower() else []
    return found + sorted(each for each in other.ids - exempt if each in out)


def _guarded(client, me: Side, other: Side, cwd: str, mode: str, build, monkeypatch) -> bool:
    monkeypatch.chdir(me.root / CWDS[cwd])
    result = client([*build(me), *MODES[mode]])
    return (result.exit_code, me.marker.lower() in result.stdout.lower(), _leaks(result.stdout, other)) == (0, True, [])


@pytest.mark.parametrize("command, build", [
    pytest.param("list", lambda s: ["list"], id="list (brd test_cli_leak_guard.py:136)"),
    pytest.param("list-status", lambda s: ["list", "--status", "todo"], id="list-status (brd test_cli_leak_guard.py:137)"),
    pytest.param("list-parent", lambda s: ["list", "--parent", s.story], id="list-parent (brd test_cli_leak_guard.py:138)"),
    pytest.param("next", lambda s: ["next"], id="next (brd test_cli_leak_guard.py:139)"),
    pytest.param("next-parent", lambda s: ["next", "--parent", s.story], id="next-parent (brd test_cli_leak_guard.py:140)"),
    pytest.param("tree", lambda s: ["tree"], id="tree (brd test_cli_leak_guard.py:141)"),
    pytest.param("tree-root", lambda s: ["tree", s.story], id="tree-root (brd test_cli_leak_guard.py:142)"),
    pytest.param("issue-list", lambda s: ["issue", "list"], id="issue-list (brd test_cli_leak_guard.py:143)"),
    pytest.param("doc-list", lambda s: ["doc", "list"], id="doc-list (brd test_cli_leak_guard.py:144)"),
    pytest.param("doc-list-tag", lambda s: ["doc", "list", "--tag", s.tag], id="doc-list-tag (brd test_cli_leak_guard.py:145)"),
    pytest.param("tag-counts", lambda s: ["tag", "list"], id="tag-counts (brd test_cli_leak_guard.py:146)"),
    pytest.param("tag-list", lambda s: ["tag", "list", s.doc], id="tag-list (brd test_cli_leak_guard.py:147)"),
    pytest.param("comment-list", lambda s: ["comment", "list", s.task_one], id="comment-list (brd test_cli_leak_guard.py:148)"),
    pytest.param("show-card", lambda s: ["show", s.task_one], id="show-card (brd test_cli_leak_guard.py:149)"),
    pytest.param("show-issue", lambda s: ["show", s.issue], id="show-issue (brd test_cli_leak_guard.py:150)"),
    pytest.param("show-doc", lambda s: ["show", s.doc], id="show-doc (brd test_cli_leak_guard.py:151)"),
    pytest.param("export", lambda s: ["export"], id="export (brd test_cli_leak_guard.py:152)"),
])
def test_nothing_from_the_other_project_leaks(client, tmp_path: Path, monkeypatch, command, build):
    sides = _board(client, tmp_path, monkeypatch)
    failing = [f"{command} from {side} at {cwd} ({mode})" for side in SIDES for cwd in CWDS for mode in MODES
               if not _guarded(client, sides[side], _other(sides, side), cwd, mode, build, monkeypatch)]
    assert failing == []


def _refused_cleanly(client, me: Side, other: Side, mode: str, build, error: str | None, monkeypatch) -> bool:
    monkeypatch.chdir(me.root)
    args = build(other)
    result = client([*args, *MODES[mode]])
    if error is None:
        answered = result.exit_code == 0 and (mode == "pretty" or json.loads(result.stdout) == {"ok": True, "data": []})
    else:
        answered = result.exit_code == 1 and (result.stdout.startswith(f"Error ({error}): ") if mode == "pretty"
                                              else json.loads(result.stdout)["error"]["type"] == error)
    return answered and _leaks(result.stdout, other, frozenset({other.project, *args})) == []


@pytest.mark.parametrize("command, build, error", [
    pytest.param("list-parent-foreign", lambda o: ["list", "--parent", o.story], None,
                 id="list-parent-foreign (brd test_cli_leak_guard.py:178)"),
    pytest.param("next-parent-foreign", lambda o: ["next", "--parent", o.story], "CardNotFoundError",
                 id="next-parent-foreign (brd test_cli_leak_guard.py:179)"),
    pytest.param("tree-root-foreign", lambda o: ["tree", o.story], "CardNotFoundError",
                 id="tree-root-foreign (brd test_cli_leak_guard.py:180)"),
    pytest.param("comment-list-foreign", lambda o: ["comment", "list", o.task_one], "CardNotFoundError",
                 id="comment-list-foreign (brd test_cli_leak_guard.py:181)"),
    pytest.param("tag-list-foreign", lambda o: ["tag", "list", o.doc], "DocumentNotFoundError",
                 id="tag-list-foreign (brd test_cli_leak_guard.py:182)"),
])
def test_a_foreign_id_reveals_no_foreign_content(client, tmp_path: Path, monkeypatch, command, build, error):
    sides = _board(client, tmp_path, monkeypatch)
    failing = [f"{command} from {side} at root ({mode})" for side in SIDES for mode in MODES
               if not _refused_cleanly(client, sides[side], _other(sides, side), mode, build, error, monkeypatch)]
    assert failing == []
```

Every line above is within ruff's 140 characters; keep it so if you edit it.

- [ ] **Step 3: Run the file and time it**

Run: `uv run pytest tests/acceptance/test_leak_guard.py -q --durations=5`
Expected: 22 passed. A failing row's assertion lists every combination that failed, for example
`['tag-list from alpha at sub/deeper (pretty)']`. Note the total time pytest prints.

- [ ] **Step 4: Fix any leak or refusal difference a row exposed (B3)**

For each failing combination, run that one command by hand (in a Python shell, or by adding a temporary `print` you then
remove) to see what it printed; compare with `brd`'s answer for it (`/home/mtts/Code/brd/src/brd/cli/` and
`/home/mtts/Code/brd/src/brd/pretty.py`); fix the module that leaks (`uv run xarch where <file>` names its ring and its test
tier), add the lower-tier test for the fix as Task 2 Step 8 says, and write the line for Task 8's **Differences fixed by this
sweep**. Re-run Step 3 until 22 pass.

- [ ] **Step 5: Check the time budget**

The cost of the file is the time Step 3 printed for it alone (5.6 s on this machine at planning time). Also run
`uv run pytest -q` and note its wall time next to the 32 s the suite took at `9bafdd1`.
Expected: the leak guard adds at most about 15 s. If it adds more, do not introduce a shared or module-scoped seed: keep the
per-row board and write the measured time in the final report of this task (and in the commit message body).

- [ ] **Step 6: Run the three gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass, with no `strict:` finding for the new file.

- [ ] **Step 7: Commit**

```bash
git add tests/acceptance/test_leak_guard.py
git commit -m "test: port brd's leak guard: 17 listing and lookup commands and 5 foreign ids, both sides, root and subfolder, JSON and pretty"
```

---

### Task 5: Further `test_cli.py` gaps the sweep found

The planning sweep read every function of `brd:tests/test_cli.py` against `unlit`'s tests and found eleven rows that
are only partly proved besides B4 #1-#7. Each step below names the `brd` test, the assertions that were missing, and the
`unlit` test that now proves them; Task 8 cites these names. Each new test is expected to PASS at once (the behaviour
exists); a FAIL is a difference from `brd` and goes through Step 12.

**Files:**
- Modify: `tests/acceptance/test_projects.py` (two existing tests extended, two tests appended)
- Modify: `tests/acceptance/test_cards.py` (two tests appended)
- Modify: `tests/acceptance/test_import.py` (one test appended)
- Modify: `tests/acceptance/test_issues.py` (two existing tests extended)
- Modify: `tests/acceptance/test_documents.py` (one table gains a row and an assertion)
- Modify: `tests/acceptance/test_refs.py` (one existing test extended)

**Interfaces:**
- Consumes: each file's own helpers, already defined in it: `_data`, `_error`, `_query(settings, sql)` and the `repo`
  fixture in `test_projects.py`; `_data`, `_project`, `home` in `test_cards.py`; `_data`, `_card(client, title, *more)`,
  `_write(path, text)`, `_project(client, folder, monkeypatch)`, `_store(tmp_path, name)` (a second app on its own data
  folder, returning a `run(args)` callable) and `home` in `test_import.py`; `_data`, `_project`, `home` in `test_issues.py`;
  `_write`, `_error`, `_sql`, `_backup`, `root`, `away` in `test_documents.py`; `_data`, `_error`, `_card`, `_entry`, `away`
  in `test_refs.py`.
- Produces (names Task 8 cites):
  - `tests/acceptance/test_projects.py::test_a_relinked_project_lists_its_cards_from_the_new_root[by the old root (brd test_cli.py:123)]`
    and `[by the id (brd test_cli.py:133)]`
  - `tests/acceptance/test_projects.py::test_init_help_mentions_relink` (extended)
  - `tests/acceptance/test_projects.py::test_forget_at_the_root_forgets_the_project_and_its_row` (extended)
  - `tests/acceptance/test_projects.py::test_forget_keeps_the_other_projects_board_readable_through_commands`
  - `tests/acceptance/test_cards.py::test_show_of_a_parent_and_of_its_blocked_child`
  - `tests/acceptance/test_cards.py::test_foreign_blockers_hold_a_card_until_both_are_unblocked`
  - `tests/acceptance/test_import.py::test_a_tree_of_a_parent_and_its_child_imports_nested_into_a_fresh_store`
  - `tests/acceptance/test_issues.py::test_issue_open_blocking_another_projects_card_is_owned_here_and_holds_it_back` (extended)
  - `tests/acceptance/test_issues.py::test_issue_list_answers_only_the_current_projects_issues` (extended)
  - `tests/acceptance/test_documents.py::test_a_doc_command_on_another_projects_document_is_refused_and_writes_nothing[restore (brd test_cli.py:1224)]`
  - `tests/acceptance/test_refs.py::test_another_projects_source_is_refused_its_targets_accepted` (extended)

- [ ] **Step 1: Relink then list (brd `test_cli.py:123`, `:133`)**

Missing: before the relink `list` from the moved folder is `ProjectNotFoundError`; after it `list` holds the card added
through `add`. Append to `tests/acceptance/test_projects.py`:

```python
@pytest.mark.parametrize("reference", [
    pytest.param(lambda old, project: str(old), id="by the old root (brd test_cli.py:123)"),
    pytest.param(lambda old, project: project["id"], id="by the id (brd test_cli.py:133)"),
])
def test_a_relinked_project_lists_its_cards_from_the_new_root(client, tmp_path: Path, monkeypatch, reference):
    old, new = tmp_path / "old", tmp_path / "new"
    old.mkdir()
    monkeypatch.chdir(old)
    project = _data(client(["init"]))
    _data(client(["add", "--title", "Moved card"]))
    old.rename(new)
    monkeypatch.chdir(new)
    refused = _error(client(["list"]))["type"]
    _data(client(["init", "--relink", reference(old, project)]))
    assert (refused, [card["title"] for card in _data(client(["list"]))]) == ("ProjectNotFoundError", ["Moved card"])
```

- [ ] **Step 2: `init --help` exits 0 (brd `test_cli.py:177`)**

Replace the body of `test_init_help_mentions_relink` in `tests/acceptance/test_projects.py` with:

```python
def test_init_help_mentions_relink(client):
    result = client(["init", "--help"])
    assert (result.exit_code, "--relink" in re.sub(r"\x1b\[[0-9;]*m", "", result.output)) == (0, True)
```

- [ ] **Step 3: No `.brd` file after `forget` (brd `test_cli.py:210`)**

Replace `test_forget_at_the_root_forgets_the_project_and_its_row` in `tests/acceptance/test_projects.py` with:

```python
def test_forget_at_the_root_forgets_the_project_and_its_row(client, settings, repo: Path):
    project = _data(client(["init"]))
    forgotten = _data(client(["forget"]))
    assert (forgotten, _data(client(["projects"])), _query(settings, "SELECT * FROM projects"), (repo / ".brd").exists()) == (
        project, [], [], False)
```

- [ ] **Step 4: `forget` keeps the other project readable through commands (brd `test_cli.py:1291`)**

Missing: the board built by commands, `forget` answering `name == "gone"`, and the kept project read back by `list`,
`show <doc>` (tags) and `show <child>` (comments). Append to `tests/acceptance/test_projects.py`:

```python
def test_forget_keeps_the_other_projects_board_readable_through_commands(client, settings, tmp_path: Path, monkeypatch):
    ids = {}
    for name in ("keep", "gone"):
        root = tmp_path / name
        root.mkdir()
        monkeypatch.chdir(root)
        _data(client(["init"]))
        (root / "notes.md").write_text(f"{name} notes", encoding="utf-8")
        parent = _data(client(["add", "--title", "Parent"]))["id"]
        child = _data(client(["add", "--title", "Child", "--parent", parent]))["id"]
        issue = _data(client(["issue", "open", "--title", "Q", "--blocks", child]))["id"]
        _data(client(["comment", "add", child, "progress", "--author", "claude"]))
        doc = _data(client(["doc", "add", "notes.md", "--tag", "design"]))["id"]
        ids[name] = {"parent": parent, "child": child, "issue": issue, "doc": doc}
    monkeypatch.chdir(tmp_path / "gone")
    forgotten = _data(client(["forget"]))
    listed = "', '".join(ids["gone"].values())
    columns = [("entities", "id"), ("comments", "entity_id"), ("tags", "entity_id"), ("blocked_by", "card_id"),
               ("blocked_by", "blocks_on_id"), ("refs", "src_id")]
    counts = [_query(settings, f"SELECT COUNT(*) FROM {table} WHERE {column} IN ('{listed}')")[0][0] for table, column in columns]
    gone_backup, kept_backup = (settings.data_dir / "docs" / f"{ids[name]['doc']}.md" for name in ("gone", "keep"))
    assert (forgotten["name"], gone_backup.exists(), kept_backup.read_text(encoding="utf-8"),
            _query(settings, "SELECT root_path FROM projects"), counts) == (
        "gone", False, "keep notes", [(str(tmp_path / "keep"),)], [0] * 6)
    monkeypatch.chdir(tmp_path / "keep")
    kept = ids["keep"]
    assert ({card["id"] for card in _data(client(["list"]))}, _data(client(["show", kept["doc"]]))["tags"],
            len(_data(client(["show", kept["child"]]))["comments"])) == ({kept["parent"], kept["child"]}, ["design"], 1)
```

`brd` adds the comment without `--author` (its test patches the login name); the author is not what this test proves, so
`--author claude` keeps it independent of the machine's `$USER`.

- [ ] **Step 5: `show` of a parent and of its blocked child (brd `test_cli.py:430`)**

Missing: a child added with `--parent P --blocked-by B`; `show P` has `blocked_by == []`; `show child` has
`blocked_by == [B]` and `status == "blocked"`. Append to `tests/acceptance/test_cards.py`:

```python
def test_show_of_a_parent_and_of_its_blocked_child(client, home):
    parent = _data(client(["add", "--title", "Parent"]))["id"]
    blocker = _data(client(["add", "--title", "Blocker"]))["id"]
    child = _data(client(["add", "--title", "Child", "--parent", parent, "--blocked-by", blocker]))["id"]
    up, down = _data(client(["show", parent])), _data(client(["show", child]))
    assert ((up["children"], up["blocked_by"]), (down["parent_id"], down["children"], down["blocked_by"], down["status"])) == (
        ([child], []), (parent, [], [blocker], "blocked"))
```

- [ ] **Step 6: Foreign blockers hold a card until both are unblocked (brd `test_cli.py:963`)**

Missing: one card blocked by a foreign card and a foreign issue; `add --blocked-by <foreign>` answering
`blocked_by == [foreign]` and `blocked`; both left out of `next`; unblocking both gives `([], "todo")` and the card is back
in `next`. Append to `tests/acceptance/test_cards.py`:

```python
def test_foreign_blockers_hold_a_card_until_both_are_unblocked(client, tmp_path: Path, monkeypatch, home):
    _project(client, tmp_path / "away", monkeypatch)
    foreign = _data(client(["add", "--title", "Foreign"]))["id"]
    foreign_issue = _data(client(["issue", "open", "--title", "Foreign issue"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    mine = _data(client(["add", "--title", "mine"]))["id"]
    _data(client(["block", mine, "--by", foreign]))
    blocked = _data(client(["block", mine, "--by", foreign_issue]))
    added = _data(client(["add", "--title", "t", "--blocked-by", foreign]))
    ready = [card["id"] for card in _data(client(["next"]))]
    _data(client(["unblock", mine, "--by", foreign]))
    unblocked = _data(client(["unblock", mine, "--by", foreign_issue]))
    assert ((sorted(blocked["blocked_by"]), blocked["status"]), (added["blocked_by"], added["status"]), mine in ready, added["id"] in ready,
            (unblocked["blocked_by"], unblocked["status"]), mine in [card["id"] for card in _data(client(["next"]))]) == (
        (sorted([foreign, foreign_issue]), "blocked"), ([foreign], "blocked"), False, False, ([], "todo"), True)
```

- [ ] **Step 7: A nested tree imports nested into a fresh store (brd `test_cli.py:685`)**

Missing: the imported board read back, the child under the parent. Append to `tests/acceptance/test_import.py`:

```python
def test_a_tree_of_a_parent_and_its_child_imports_nested_into_a_fresh_store(client, tmp_path: Path, monkeypatch, home):
    parent = _card(client, "Parent")
    child = _card(client, "Child", "--parent", parent)
    snapshot = _write(tmp_path / "snapshot.json", client(["tree"]).stdout)
    other = _store(tmp_path, "other-data")
    _project(other, tmp_path / "other-repo", monkeypatch)
    report = _data(other(["import", str(snapshot)]))
    [root] = _data(other(["tree"]))
    assert (report["imported"], root["id"], [node["id"] for node in root["children"]]) == (2, parent, [child])
```

- [ ] **Step 8: An issue blocking a foreign card is in its `blocked_by` (brd `test_cli.py:1119`)**

In `tests/acceptance/test_issues.py`, replace the last line of
`test_issue_open_blocking_another_projects_card_is_owned_here_and_holds_it_back`:

```python
    assert (owner, issue["blocks"], _data(client(["show", far]))["status"]) == ([(home["id"],)], [far], "blocked")
```

with

```python
    shown = _data(client(["show", far]))
    assert (owner, issue["blocks"], shown["blocked_by"], shown["status"]) == ([(home["id"],)], [far], [issue["id"]], "blocked")
```

- [ ] **Step 9: `issue list --status open` leaves a foreign open issue out (brd `test_cli.py:1210`)**

In `tests/acceptance/test_issues.py`, replace the last line of `test_issue_list_answers_only_the_current_projects_issues`:

```python
    assert ([item["id"] for item in _data(client(["issue", "list"]))], away) == ([mine], [theirs])
```

with

```python
    opened = [item["id"] for item in _data(client(["issue", "list", "--status", "open"]))]
    assert ([item["id"] for item in _data(client(["issue", "list"]))], opened, away) == ([mine], [mine], [theirs])
```

- [ ] **Step 10: Plain `doc restore` of a foreign document, and the own same-named file untouched (brd `test_cli.py:1224`)**

In `tests/acceptance/test_documents.py`, add a row to the table of
`test_a_doc_command_on_another_projects_document_is_refused_and_writes_nothing`, after the `restore with force` row:

```python
    pytest.param(["doc", "restore"], id="restore (brd test_cli.py:1224)"),
```

and in its body add the own file to the asserted tuple, so the body reads:

```python
def test_a_doc_command_on_another_projects_document_is_refused_and_writes_nothing(client, settings, tmp_path: Path, root, away, args):
    mine = _write(root / "docs" / "notes.md", "mine")
    far = _write(tmp_path / "away" / "docs" / "notes.md", "edited")
    row = _sql(settings, "SELECT * FROM documents WHERE id = ?", away["doc"])
    owner = away["project"]
    refused = _error(client([*args, away["doc"]]))
    assert (refused, _sql(settings, "SELECT * FROM documents WHERE id = ?", away["doc"]), _backup(settings, away["doc"]).read_bytes(),
            far.read_bytes(), mine.read_bytes()) == (
        {"type": "DocumentNotFoundError",
         "message": f"no document with id {away['doc']} in this project; it belongs to project away ({owner['id']})"},
        row, b"far", b"edited", b"mine")
```

- [ ] **Step 11: `show` of the source lists a foreign target (brd `test_cli.py:1246`)**

In `tests/acceptance/test_refs.py`, replace the last three lines of
`test_another_projects_source_is_refused_its_targets_accepted` (from `incoming = ...` to the end) with:

```python
    incoming = [entry["id"] for entry in _data(client(["show", far_issue]))["referenced_by"]]
    outgoing = [entry["id"] for entry in _data(client(["show", mine]))["refs"]]
    assert (refused, untouched, added, incoming, outgoing) == (
        [foreign] * 4, ([], []), {"id": mine, "refs": [_entry(far_issue, "issue", "Far issue")]}, [mine], [far_issue])
```

- [ ] **Step 12: Run the changed files, and fix any difference (B3)**

Run: `uv run pytest tests/acceptance/test_projects.py tests/acceptance/test_cards.py tests/acceptance/test_import.py tests/acceptance/test_issues.py tests/acceptance/test_documents.py tests/acceptance/test_refs.py -q`
Expected: PASS. For each failure, follow Task 2 Step 8 exactly (read `brd`'s test and source; a deliberate difference
changes the test; any other difference is fixed in the ring `uv run xarch where <file>` names, with its lower-tier test,
and recorded for **Differences fixed by this sweep**; stop and report if the fix needs the profile, a dependency or a design
change). Wrap any line over 140 characters inside its brackets.

- [ ] **Step 13: Run the three gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass.

- [ ] **Step 14: Commit**

```bash
git add tests/acceptance/test_projects.py tests/acceptance/test_cards.py tests/acceptance/test_import.py tests/acceptance/test_issues.py tests/acceptance/test_documents.py tests/acceptance/test_refs.py
git commit -m "test: prove the rest of brd's test_cli.py: relink then list, help exit, forget through commands, foreign blockers and scoped lists"
```

---

### Task 6: Further `test_cli_app.py`, `test_cli_docs.py`, `test_cli_issues.py` and `test_cli_social.py` gaps

The planning sweep found six rows of these four files only partly proved besides B4 #8-#10. Same rules as Task 5.

**Files:**
- Modify: `tests/acceptance/test_cards.py` (two tests appended)
- Modify: `tests/acceptance/test_documents.py` (one test extended, one appended)
- Modify: `tests/acceptance/test_issues.py` (one test appended)
- Modify: `tests/acceptance/test_tags.py` (one test appended)

**Interfaces:**
- Consumes: `_data`, `home` (folder `tmp_path / "home"`) in `test_cards.py`; `_data`, `_write`, `root`, `home` in
  `test_documents.py`; `_data`, `home` in `test_issues.py`; `_data`, `_error`, `home` in `test_tags.py`.
- Produces (names Task 8 cites):
  - `tests/acceptance/test_cards.py::test_list_from_a_deep_subfolder_answers_exactly_the_enclosing_projects_cards`
  - `tests/acceptance/test_cards.py::test_the_deepest_registered_root_wins_for_add_and_list`
  - `tests/acceptance/test_documents.py::test_doc_add_from_a_subdirectory_registers_the_path_from_the_root` (extended)
  - `tests/acceptance/test_documents.py::test_doc_list_answers_every_document_and_missing_keeps_only_the_gone_one`
  - `tests/acceptance/test_issues.py::test_block_by_an_own_issue_holds_the_card_out_of_next_and_unblock_frees_it`
  - `tests/acceptance/test_tags.py::test_refused_tag_adds_leave_the_tag_list_empty`

- [ ] **Step 1: `list` from `sub/deeper`, exactly (brd `test_cli_app.py:128`)**

Append to `tests/acceptance/test_cards.py`:

```python
def test_list_from_a_deep_subfolder_answers_exactly_the_enclosing_projects_cards(client, tmp_path: Path, monkeypatch, home):
    card = _data(client(["add", "--title", "Root card"]))["id"]
    deeper = tmp_path / "home" / "sub" / "deeper"
    deeper.mkdir(parents=True)
    monkeypatch.chdir(deeper)
    assert [item["id"] for item in _data(client(["list"]))] == [card]
```

- [ ] **Step 2: The deepest root wins for `add` from below it (brd `test_cli_app.py:137`)**

Append to `tests/acceptance/test_cards.py`:

```python
def test_the_deepest_registered_root_wins_for_add_and_list(client, tmp_path: Path, monkeypatch, home):
    root = tmp_path / "home"
    sub = root / "sub"
    (sub / "x").mkdir(parents=True)
    root_card = _data(client(["add", "--title", "Root card"]))["id"]
    monkeypatch.chdir(sub)
    _data(client(["init"]))
    monkeypatch.chdir(sub / "x")
    sub_card = _data(client(["add", "--title", "Sub card"]))["id"]
    monkeypatch.chdir(sub)
    from_sub = [item["id"] for item in _data(client(["list"]))]
    monkeypatch.chdir(root)
    assert (from_sub, [item["id"] for item in _data(client(["list"]))]) == ([sub_card], [root_card])
```

- [ ] **Step 3: `doc add` from a subfolder answers `ok` and `document` (brd `test_cli_docs.py:11`)**

Replace `test_doc_add_from_a_subdirectory_registers_the_path_from_the_root` in `tests/acceptance/test_documents.py` with:

```python
def test_doc_add_from_a_subdirectory_registers_the_path_from_the_root(client, root, monkeypatch, home):
    _write(root / "docs" / "a.md", "x")
    (root / "src").mkdir()
    monkeypatch.chdir(root / "src")
    added = _data(client(["doc", "add", "../docs/a.md"]))
    assert (added["source_path"], added["source_state"], added["kind"]) == ("docs/a.md", "ok", "document")
```

- [ ] **Step 4: `doc list` order and `--missing` among two documents (brd `test_cli_docs.py:33`)**

Append to `tests/acceptance/test_documents.py` (the files are empty, as in `brd`'s test):

```python
def test_doc_list_answers_every_document_and_missing_keeps_only_the_gone_one(client, root, home):
    _write(root / "docs" / "a.md", "")
    _write(root / "docs" / "b.md", "")
    a = _data(client(["doc", "add", "docs/a.md", "--tag", "x", "--tag", "y"]))["id"]
    b = _data(client(["doc", "add", "docs/b.md", "--tag", "x"]))["id"]
    listed = [item["id"] for item in _data(client(["doc", "list"]))]
    (root / "docs" / "b.md").unlink()
    missing = [(item["id"], item["source_state"]) for item in _data(client(["doc", "list", "--missing"]))]
    assert (listed, missing) == ([a, b], [(b, "missing")])
```

- [ ] **Step 5: `block --by` an own issue, `next`, `unblock` (brd `test_cli_issues.py:33`)**

Append to `tests/acceptance/test_issues.py`:

```python
def test_block_by_an_own_issue_holds_the_card_out_of_next_and_unblock_frees_it(client, home):
    card = _data(client(["add", "--title", "Work"]))["id"]
    issue = _data(client(["issue", "open", "--title", "Q"]))["id"]
    blocked = _data(client(["block", card, "--by", issue]))
    ready = _data(client(["next"]))
    unblocked = _data(client(["unblock", card, "--by", issue]))
    assert (blocked["status"], ready, unblocked["status"]) == ("blocked", [], "todo")
```

- [ ] **Step 6: Refused tag adds write nothing (brd `test_cli_social.py:42`)**

Append to `tests/acceptance/test_tags.py`:

```python
def test_refused_tag_adds_leave_the_tag_list_empty(client, home):
    card = _data(client(["add", "--title", "Work"]))["id"]
    refused = [_error(client(["tag", "add", target, "x"]))["type"] for target in (card, "nope")]
    assert (refused, _data(client(["tag", "list"]))) == (["NotTaggableError", "EntityNotFoundError"], [])
```

- [ ] **Step 7: Run the changed files, and fix any difference (B3)**

Run: `uv run pytest tests/acceptance/test_cards.py tests/acceptance/test_documents.py tests/acceptance/test_issues.py tests/acceptance/test_tags.py -q`
Expected: PASS. For each failure follow Task 2 Step 8 exactly.

- [ ] **Step 8: Run the three gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass.

- [ ] **Step 9: Commit**

```bash
git add tests/acceptance/test_cards.py tests/acceptance/test_documents.py tests/acceptance/test_issues.py tests/acceptance/test_tags.py
git commit -m "test: prove the rest of brd's test_cli_app, test_cli_docs, test_cli_issues and test_cli_social scenarios end to end"
```

---

### Task 7: Further `test_project_scope.py` gaps the sweep found

`brd:tests/test_project_scope.py` calls `brd`'s functions on a connection; most of its rows are proved by `unlit`'s
adapter, unit and acceptance tests together. The planning sweep found fourteen rows where a part of what `brd` asserts is
proved by no `unlit` test (a fifteenth, `test_a_foreign_document_is_refused_and_untouched:707`, is closed by Task 5
Step 10's `mine.read_bytes()` assertion). Each gets an acceptance test through the commands that expose it. Three of them
may expose a real difference (Steps 2, 9 and 3): run those first, and apply Task 2 Step 8 to any failure.

**Files:**
- Modify: `tests/acceptance/test_cards.py` (six tests appended)
- Modify: `tests/acceptance/test_issues.py` (four tests appended)
- Modify: `tests/acceptance/test_documents.py` (one test appended)
- Modify: `tests/acceptance/test_refs.py` (two tests appended, one existing test extended)

**Interfaces:**
- Consumes: in `test_cards.py` `_data`, `_error`, `_sql(settings, sql, *parameters)`, `_project(client, folder,
  monkeypatch)` (folder must not exist yet), `home`, `sqlite3`; in `test_issues.py` `_data`, `_error`, `_sql`, `_project`
  (folder must not exist yet), `home` (folder `tmp_path / "home"`); in `test_documents.py` `_data`, `_write`, `_sql`,
  `_backup(settings, document_id) -> Path`, `root` (`tmp_path / "home"`), `home`, `away` (a project at `tmp_path / "away"`
  holding the document `docs/notes.md`, returned as `{"project": ..., "doc": <id>}`; the working directory is home again);
  in `test_refs.py` `_data`, `_shown`, `_card(client, title) -> str`, `_project(client, folder, monkeypatch)`,
  `_doc(client, folder, name, text, title) -> str` (writes `<folder>/docs/<name>` and runs `doc add` from the working
  directory, which must be `folder`), `home`.
- Produces (names Task 8 cites):
  - `tests/acceptance/test_cards.py::test_a_command_on_another_projects_card_names_the_owner_and_writes_nothing[update --status (brd test_project_scope.py:224)]`,
    `[update --clear-parent (brd test_project_scope.py:228)]`, `[block by its own project's issue (brd test_project_scope.py:255)]`
  - `tests/acceptance/test_cards.py::test_update_of_another_projects_issue_is_no_card_without_an_owner`
  - `tests/acceptance/test_cards.py::test_a_document_of_this_project_cannot_block_either`
  - `tests/acceptance/test_cards.py::test_add_blocked_by_another_projects_document_is_refused_and_stores_nothing`
  - `tests/acceptance/test_cards.py::test_a_refused_self_block_keeps_the_cards_blockers`
  - `tests/acceptance/test_cards.py::test_a_repeated_block_by_another_projects_card_is_the_stores_refusal_and_keeps_one_edge`
  - `tests/acceptance/test_issues.py::test_another_projects_issue_holds_a_card_while_open_whatever_the_close_reason`
  - `tests/acceptance/test_issues.py::test_an_issue_blocking_another_projects_card_holds_it_out_of_that_projects_next`
  - `tests/acceptance/test_issues.py::test_an_issue_command_on_another_projects_card_is_no_issue_without_an_owner[issue update]`,
    `[issue close]`
  - `tests/acceptance/test_issues.py::test_issue_update_of_another_projects_body_is_refused_and_links_nothing`
  - `tests/acceptance/test_documents.py::test_showing_another_projects_document_syncs_none_of_this_projects`
  - `tests/acceptance/test_refs.py::test_a_comment_naming_a_stem_only_another_project_has_stays_unresolved`
  - `tests/acceptance/test_refs.py::test_renaming_a_document_links_this_projects_texts_and_not_another_projects`
  - `tests/acceptance/test_refs.py::test_pretty_show_renders_a_stem_by_the_owning_projects_document_brd_test_project_scope_py_850` (extended)

- [ ] **Step 1: Commands on another project's card name the owner and write nothing (brd `test_project_scope.py:273`)**

Missing: `update --status`, `update --clear-parent` and `block <foreign card> --by <its own project's issue>` refused with
the owner and nothing written. Append to `tests/acceptance/test_cards.py`:

```python
SCOPED_TABLES = ("entities", "cards", "issues", "blocked_by")


@pytest.mark.parametrize("args, target", [
    pytest.param(lambda far: ["update", far["card"], "--status", "done"], "card",
                 id="update --status (brd test_project_scope.py:224)"),
    pytest.param(lambda far: ["update", far["child"], "--clear-parent"], "child",
                 id="update --clear-parent (brd test_project_scope.py:228)"),
    pytest.param(lambda far: ["block", far["card"], "--by", far["issue"]], "card",
                 id="block by its own project's issue (brd test_project_scope.py:255)"),
])
def test_a_command_on_another_projects_card_names_the_owner_and_writes_nothing(client, settings, tmp_path: Path, monkeypatch, home,
                                                                               args, target):
    away = _project(client, tmp_path / "away", monkeypatch)
    card = _data(client(["add", "--title", "Far"]))["id"]
    far = {"card": card, "child": _data(client(["add", "--title", "Far child", "--parent", card]))["id"],
           "issue": _data(client(["issue", "open", "--title", "Far issue"]))["id"]}
    monkeypatch.chdir(tmp_path / "home")
    before = [_sql(settings, f"SELECT * FROM {table} ORDER BY 1") for table in SCOPED_TABLES]
    error = _error(client(args(far)))
    message = f"no card with id {far[target]} in this project; it belongs to project away ({away['id']})"
    assert (error, [_sql(settings, f"SELECT * FROM {table} ORDER BY 1") for table in SCOPED_TABLES]) == (
        {"type": "CardNotFoundError", "message": message}, before)
```

- [ ] **Step 2: `update` of another project's issue is no card, with no owner (brd `test_project_scope.py:289`)**

```python
def test_update_of_another_projects_issue_is_no_card_without_an_owner(client, settings, tmp_path: Path, monkeypatch, home):
    _project(client, tmp_path / "away", monkeypatch)
    issue = _data(client(["issue", "open", "--title", "Far issue"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    before = _sql(settings, "SELECT * FROM issues")
    assert (_error(client(["update", issue, "--title", "x"])), _sql(settings, "SELECT * FROM issues")) == (
        {"type": "CardNotFoundError", "message": f"no card with id {issue}"}, before)
```

- [ ] **Step 3: A document of this project cannot block (brd `test_project_scope.py:294`)**

```python
def test_a_document_of_this_project_cannot_block_either(client, settings, tmp_path: Path, home):
    (tmp_path / "home" / "docs").mkdir()
    (tmp_path / "home" / "docs" / "notes.md").write_text("x", encoding="utf-8")
    doc = _data(client(["doc", "add", "docs/notes.md"]))["id"]
    mine = _data(client(["add", "--title", "Mine"]))["id"]
    assert (_error(client(["block", mine, "--by", doc])), _sql(settings, "SELECT * FROM blocked_by")) == (
        {"type": "InvalidBlockerError", "message": "a document can't block a card; only cards and issues can"}, [])
```

- [ ] **Step 4: `add --blocked-by` another project's document stores nothing (brd `test_project_scope.py:325`)**

```python
def test_add_blocked_by_another_projects_document_is_refused_and_stores_nothing(client, settings, tmp_path: Path, monkeypatch, home):
    _project(client, tmp_path / "away", monkeypatch)
    (tmp_path / "away" / "docs").mkdir()
    (tmp_path / "away" / "docs" / "notes.md").write_text("x", encoding="utf-8")
    doc = _data(client(["doc", "add", "docs/notes.md"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    assert (_error(client(["add", "--title", "n", "--blocked-by", doc])), _cards(settings), _sql(settings, "SELECT * FROM blocked_by")) == (
        {"type": "InvalidBlockerError", "message": "a document can't block a card; only cards and issues can"}, [], [])
```

- [ ] **Step 5: A refused self-block keeps the card's blockers (brd `test_project_scope.py:335`)**

```python
def test_a_refused_self_block_keeps_the_cards_blockers(client, home):
    first = _data(client(["add", "--title", "A"]))["id"]
    second = _data(client(["add", "--title", "B"]))["id"]
    _data(client(["block", first, "--by", second]))
    assert (_error(client(["block", first, "--by", first])), _data(client(["show", first]))["blocked_by"]) == (
        {"type": "CycleError", "message": f"blocking {first} on {first} would create a cycle"}, [second])
```

- [ ] **Step 6: A repeated block by another project's card fails as a local one does (brd `test_project_scope.py:342`)**

```python
def test_a_repeated_block_by_another_projects_card_is_the_stores_refusal_and_keeps_one_edge(client, settings, tmp_path: Path,
                                                                                             monkeypatch, home):
    _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "Far"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    mine = _data(client(["add", "--title", "Mine"]))["id"]
    _data(client(["block", mine, "--by", far]))
    result = client(["block", mine, "--by", far])
    assert (result.exit_code, isinstance(result.exception, sqlite3.IntegrityError), '"ok"' in result.stdout) == (1, True, False)
    assert _sql(settings, "SELECT card_id, blocks_on_id FROM blocked_by") == [(mine, far)]
```

- [ ] **Step 7: Another project's issue blocks while open, whatever the close reason (brd `test_project_scope.py:363`)**

Append to `tests/acceptance/test_issues.py`:

```python
def _state_of(client, card: str) -> tuple[str, bool]:
    return _data(client(["show", card]))["status"], card in [item["id"] for item in _data(client(["next"]))]


def test_another_projects_issue_holds_a_card_while_open_whatever_the_close_reason(client, tmp_path: Path, monkeypatch, home):
    _project(client, tmp_path / "away", monkeypatch)
    issue = _data(client(["issue", "open", "--title", "Far issue"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    mine = _data(client(["add", "--title", "Mine"]))["id"]
    _data(client(["block", mine, "--by", issue]))
    held = _state_of(client, mine)
    monkeypatch.chdir(tmp_path / "away")
    _data(client(["issue", "close", issue, "--reason", "wontfix"]))
    monkeypatch.chdir(tmp_path / "home")
    freed = _state_of(client, mine)
    monkeypatch.chdir(tmp_path / "away")
    _data(client(["issue", "reopen", issue]))
    monkeypatch.chdir(tmp_path / "home")
    assert (held, freed, _state_of(client, mine)) == (("blocked", False), ("todo", True), ("blocked", False))
```

- [ ] **Step 8: An issue blocking another project's card holds it out of that project's `next` (brd `test_project_scope.py:399`)**

```python
def test_an_issue_blocking_another_projects_card_holds_it_out_of_that_projects_next(client, tmp_path: Path, monkeypatch, home):
    _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "Far"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    issue = _data(client(["issue", "open", "--title", "Q", "--blocks", far]))["id"]
    monkeypatch.chdir(tmp_path / "away")
    held = far in [item["id"] for item in _data(client(["next"]))]
    monkeypatch.chdir(tmp_path / "home")
    _data(client(["issue", "close", issue]))
    monkeypatch.chdir(tmp_path / "away")
    assert (held, far in [item["id"] for item in _data(client(["next"]))]) == (False, True)
```

- [ ] **Step 9: An issue command on another project's card is no issue, with no owner (brd `test_project_scope.py:546`)**

```python
@pytest.mark.parametrize("args", [
    pytest.param(["issue", "update", "--title", "x"], id="issue update"),
    pytest.param(["issue", "close"], id="issue close"),
])
def test_an_issue_command_on_another_projects_card_is_no_issue_without_an_owner(client, settings, tmp_path: Path, monkeypatch, home,
                                                                                args):
    _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "Far"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    before = _sql(settings, "SELECT * FROM cards")
    assert (_error(client([*args[:2], far, *args[2:]])), _sql(settings, "SELECT * FROM cards")) == (
        {"type": "IssueNotFoundError", "message": f"no issue with id {far}"}, before)
```

- [ ] **Step 10: `issue update --body` of another project's issue links nothing (brd `test_project_scope.py:627`, case `issue_update_body`)**

```python
def test_issue_update_of_another_projects_body_is_refused_and_links_nothing(client, settings, tmp_path: Path, monkeypatch, home):
    away = _project(client, tmp_path / "away", monkeypatch)
    (tmp_path / "away" / "docs").mkdir()
    (tmp_path / "away" / "docs" / "notes.md").write_text("x", encoding="utf-8")
    _data(client(["doc", "add", "docs/notes.md"]))
    issue = _data(client(["issue", "open", "--title", "Far issue"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    before = (_sql(settings, "SELECT * FROM issues"), _sql(settings, "SELECT * FROM refs"))
    error = _error(client(["issue", "update", issue, "--body", "[[notes]]"]))
    assert (error, (_sql(settings, "SELECT * FROM issues"), _sql(settings, "SELECT * FROM refs"))) == (
        {"type": "IssueNotFoundError", "message": f"no issue with id {issue} in this project; it belongs to project away ({away['id']})"},
        before)
```

- [ ] **Step 11: Showing another project's document syncs none of this project's (brd `test_project_scope.py:717`)**

Append to `tests/acceptance/test_documents.py`:

```python
def test_showing_another_projects_document_syncs_none_of_this_projects(client, settings, root, away):
    source = _write(root / "docs" / "mine.md", "old")
    mine = _data(client(["doc", "add", "docs/mine.md"]))["id"]
    source.write_text("new", encoding="utf-8")
    row = _sql(settings, "SELECT * FROM documents WHERE id = ?", mine)
    _data(client(["show", away["doc"]]))
    assert (_sql(settings, "SELECT * FROM documents WHERE id = ?", mine), _backup(settings, mine).read_bytes()) == (row, b"old")
```

- [ ] **Step 12: A comment naming a stem only another project has stays unresolved (brd `test_project_scope.py:808`)**

Append to `tests/acceptance/test_refs.py`:

```python
def test_a_comment_naming_a_stem_only_another_project_has_stays_unresolved(client, tmp_path: Path, monkeypatch, home):
    _project(client, tmp_path / "away", monkeypatch)
    _doc(client, tmp_path / "away", "qnotes.md", "q", "Q notes")
    monkeypatch.chdir(tmp_path / "home")
    mine = _card(client, "Mine")
    _data(client(["comment", "add", mine, "see [[qnotes]]", "--author", "me"]))
    lines = _shown(client(["comment", "list", mine, "--pretty"])).splitlines()
    assert (_data(client(["show", mine]))["refs"], lines[1:]) == ([], ["  see [[qnotes]] (unresolved)"])
```

- [ ] **Step 13: A rename links this project's texts and not another's (brd `test_project_scope.py:833`)**

```python
def test_renaming_a_document_links_this_projects_texts_and_not_another_projects(client, tmp_path: Path, monkeypatch, home):
    _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "Far", "--description", "[[renamed]]"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    mine = _data(client(["add", "--title", "Mine", "--description", "[[renamed]]"]))["id"]
    doc = _doc(client, tmp_path / "home", "old.md", "x", "Old")
    (tmp_path / "home" / "docs" / "old.md").rename(tmp_path / "home" / "docs" / "renamed.md")
    _data(client(["doc", "update", doc, "--path", "docs/renamed.md"]))
    assert ([entry["id"] for entry in _data(client(["show", mine]))["refs"]], _data(client(["show", far]))["refs"]) == ([doc], [])
```

- [ ] **Step 14: A comment's stem renders by the owning project's document (brd `test_project_scope.py:848`)**

Replace `test_pretty_show_renders_a_stem_by_the_owning_projects_document_brd_test_project_scope_py_850` in
`tests/acceptance/test_refs.py` with (the description line is the old assertion; the comment is the missing one):

```python
def test_pretty_show_renders_a_stem_by_the_owning_projects_document_brd_test_project_scope_py_850(client, tmp_path: Path,
                                                                                                  monkeypatch, home):
    _doc(client, tmp_path / "home", "notes.md", "# Home\n", "Home notes")
    _project(client, tmp_path / "away", monkeypatch)
    _doc(client, tmp_path / "away", "notes.md", "# Away\n", "Away notes")
    far = _data(client(["add", "--title", "Far", "--description", "see [[notes]]"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    assert _shown(client(["show", far, "--human"])) == f"Far  [todo]  ({far})\n\nsee [[Away notes]]\n\nrefs: Away notes (document)\n"
    monkeypatch.chdir(tmp_path / "away")
    _data(client(["comment", "add", far, "also [[notes]]", "--author", "me"]))
    monkeypatch.chdir(tmp_path / "home")
    lines = _shown(client(["show", far, "--human"])).splitlines()
    assert ("  also [[Away notes]]" in lines, "Home notes" in "\n".join(lines)) == (True, False)
```

The comment is added from `away` because `comment add` on a card of another project is refused (`brd` seeds it by SQL).

- [ ] **Step 15: Run the changed files, and fix any difference (B3)**

Run: `uv run pytest tests/acceptance/test_cards.py tests/acceptance/test_issues.py tests/acceptance/test_documents.py tests/acceptance/test_refs.py -q`
Expected: PASS (the planning dry run passed every test of this task against `9bafdd1`). For each failure follow Task 2 Step 8
exactly. Wrap any line over 140 characters inside its brackets.

- [ ] **Step 16: Run the three gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass.

- [ ] **Step 17: Commit**

```bash
git add tests/acceptance/test_cards.py tests/acceptance/test_issues.py tests/acceptance/test_documents.py tests/acceptance/test_refs.py
git commit -m "test: prove brd's test_project_scope.py contracts end to end where only part was proved: scoped refusals, blockers, stems"
```

---

### Task 8: The parity page `docs/project/board-parity.md` (B1), every row confirmed

**Files:**
- Create: `docs/project/board-parity.md`
- Modify (only if Step 4 finds a further gap): the acceptance file of the command group the gap belongs to

**Interfaces:**
- Consumes: every test name Tasks 1-7 produced (listed in their **Produces** blocks) and the tests that existed at `9bafdd1`.
- Produces: the page. `docs/` lies in no `xarch` part, so the page has no test of its own; Steps 5 and 6 check it
  mechanically and the reviewer checks it against the seven files.

- [ ] **Step 1: Count the functions again**

Run:

```bash
for f in test_cli test_cli_app test_cli_docs test_cli_issues test_cli_social test_project_scope test_cli_leak_guard; do echo "$f $(grep -c '^def test_' /home/mtts/Code/brd/tests/$f.py)"; done
```

Expected: `test_cli 96`, `test_cli_app 14`, `test_cli_docs 10`, `test_cli_issues 9`, `test_cli_social 9`,
`test_project_scope 66`, `test_cli_leak_guard 2` (206). If a count differs, stop: `brd` is not at `b2635ed`
(`git -C /home/mtts/Code/brd log -1 --format=%h` must print `b2635ed`).

- [ ] **Step 2: Write the page**

Create `docs/project/board-parity.md` with exactly this content. It was built at planning time by reading each `brd`
test's assertions against `unlit`'s tests (one row per `def test_`, in file order, its `def` line after the colon), and
every `tests/...` id in it was checked against `uv run pytest --collect-only -q` with Tasks 1-7 applied.

````markdown
# Board parity with brd

This page maps every test function of `brd`'s seven CLI test files, at commit `b2635ed`, to the `unlit` test that proves the same behaviour. Each row has one of three verdicts: `covered` (a test that existed before the sweep proves every assertion), `added` (the sweep added a test, or a row or an assertion to one, so that every assertion is proved; the cell names every test that together covers it), or `not ported` (a legacy migration, which `unlit` does not carry). Test names and line numbers on the left refer to `brd` at `b2635ed`; on the right, `path::test` names a test function (all its rows) and `path::test[row id]` one row of it.

## Deliberate differences

A row that differs from `brd` only by one of these says so in its note and is still `covered` or `added`.

- The program is `unlit` where `brd` says `brd`, in usage and in messages (`Usage: unlit`, `` run `unlit init` there ``): `tests/acceptance/test_app.py::test_the_help_names_the_program_unlit`, `tests/acceptance/test_cards.py::test_add_outside_every_project_is_refused_and_writes_nothing`.
- The prompt and the help texts name `unlit` commands, never `brd` ones: `tests/acceptance/test_prompt.py::test_prompt_prints_the_snippet_exactly_and_nothing_else`, `tests/cli/test_root.py::test_the_help_shows[the help names no brd command]`.
- The comment author is `--author`, else `$UNLIT_AUTHOR`, else `$BRD_AUTHOR`, else the login name: `tests/acceptance/test_comments.py::test_comment_add_takes_the_author_in_order[UNLIT_AUTHOR before BRD_AUTHOR]`, `tests/acceptance/test_settings.py::test_the_default_comment_author[UNLIT_AUTHOR before BRD_AUTHOR]`.
- The data folder is `~/.local/share/unlit/` (under `$XDG_DATA_HOME` when set): `tests/acceptance/test_settings.py::test_the_data_folder[the data folder is under XDG_DATA_HOME]`, `tests/cli/test_root.py::test_the_help_shows[the help says the data lives under unlit's folder]`.
- The root description is `A dark software factory.`, where `brd`'s is `Local kanban board for tracking work, no visual UI.`: `tests/cli/test_root.py::test_the_help_shows[the help keeps unlit's own description]`, `tests/acceptance/test_app.py::test_the_help_names_the_program_unlit[the root help (brd test_cli.py:31)]`.

## Differences fixed by this sweep

- The root command's name: `brd --help` prints `Usage: brd [OPTIONS] COMMAND [ARGS]...`; `unlit`, built with an unnamed `Typer()`, printed `Usage: root [OPTIONS] COMMAND [ARGS]...` under `CliRunner`. The root `Typer` is now named `unlit`: `tests/acceptance/test_app.py::test_the_help_names_the_program_unlit`.

## test_cli.py (96)

| brd test | Verdict | unlit test | Note |
|---|---|---|---|
| `test_help_exits_zero:26` | covered | `tests/acceptance/test_projects.py::test_commands_without_the_store_leave_the_data_folder_absent[the help creates no store]` |  |
| `test_help_prints_program_description:31` | added | `tests/acceptance/test_app.py::test_the_help_names_the_program_unlit[the root help (brd test_cli.py:31)]`<br>`tests/cli/test_root.py::test_the_help_shows[the help keeps unlit's own description]` | `Usage: unlit` where brd says `Usage: brd`, and unlit's own description `A dark software factory.` (deliberate); acceptance and rendering tiers. |
| `test_no_args_prints_help_instead_of_missing_command_error:37` | covered | `tests/acceptance/test_prompt.py::test_no_arguments_print_the_help_with_the_guide_and_exit_2`<br>`tests/cli/test_root.py::test_the_help_shows[no arguments print the help, not a missing command error]` | The description shown is unlit's own (deliberate); acceptance and rendering tiers. |
| `test_prompt_prints_plain_markdown_not_json:43` | covered | `tests/acceptance/test_prompt.py::test_prompt_prints_the_snippet_exactly_and_nothing_else`<br>`tests/cli/commands/test_prompt.py::test_prompt_prints_markdown_not_json` | The snippet says `unlit` where brd's says `brd` (deliberate); acceptance and rendering tiers. |
| `test_init_registers_project:62` | covered | `tests/acceptance/test_projects.py::test_init_registers_the_working_directory_under_its_name` |  |
| `test_init_twice_succeeds_and_preserves_cards:79` | added | `tests/acceptance/test_projects.py::test_init_again_keeps_the_cards_of_the_project` |  |
| `test_init_name_option_overrides_project_name:93` | covered | `tests/acceptance/test_projects.py::test_init_with_a_name_registers_that_name` |  |
| `test_init_pretty_flag_switches_off_json:101` | covered | `tests/acceptance/test_projects.py::test_init_pretty_is_text_holding_the_name` |  |
| `test_init_relink_by_old_root_brings_the_board_along:123` | added | `tests/acceptance/test_projects.py::test_relink_by_old_root_moves_the_project_and_keeps_what_it_owns`<br>`tests/acceptance/test_projects.py::test_a_relinked_project_lists_its_cards_from_the_new_root[by the old root (brd test_cli.py:123)]` |  |
| `test_init_relink_by_id_brings_the_board_along:133` | added | `tests/acceptance/test_projects.py::test_relink_by_id_with_a_name_moves_and_renames`<br>`tests/acceptance/test_projects.py::test_a_relinked_project_lists_its_cards_from_the_new_root[by the id (brd test_cli.py:133)]` |  |
| `test_init_relink_with_an_unknown_id_is_not_found:143` | covered | `tests/acceptance/test_projects.py::test_relink_of_an_unknown_reference_is_not_found_and_changes_nothing` |  |
| `test_init_relink_onto_another_projects_root_is_refused:150` | covered | `tests/acceptance/test_projects.py::test_relink_onto_another_projects_root_is_refused_and_the_store_stays_writable` |  |
| `test_init_relink_pretty_flag_switches_off_json:166` | covered | `tests/acceptance/test_projects.py::test_relink_pretty_is_text_holding_the_new_root` |  |
| `test_init_help_mentions_relink:177` | added | `tests/acceptance/test_projects.py::test_init_help_mentions_relink` | The exit code is now asserted with the text. |
| `test_projects_lists_registered_projects:183` | covered | `tests/acceptance/test_projects.py::test_projects_lists_what_init_registered` |  |
| `test_projects_with_empty_registry_returns_empty_list:192` | covered | `tests/acceptance/test_projects.py::test_projects_on_a_fresh_store_is_empty_and_creates_the_store` |  |
| `test_projects_pretty_flag_switches_off_json:201` | covered | `tests/acceptance/test_projects.py::test_projects_pretty_is_text_holding_the_name_and_the_id` |  |
| `test_forget_removes_current_project:210` | added | `tests/acceptance/test_projects.py::test_forget_at_the_root_forgets_the_project_and_its_row` | The absence of a `.brd` file after `forget` is now asserted. |
| `test_forget_accepts_explicit_path_argument:228` | covered | `tests/acceptance/test_projects.py::test_forget_by_root_from_another_folder_forgets_it` |  |
| `test_forget_errors_when_not_registered:239` | covered | `tests/acceptance/test_projects.py::test_forget_with_nothing_registered_is_not_found_above_the_working_directory` |  |
| `test_forget_pretty_flag_switches_off_json:248` | covered | `tests/acceptance/test_projects.py::test_forget_pretty_is_text_holding_the_name` |  |
| `test_forget_project_option_works_after_the_repo_is_deleted:257` | covered | `tests/acceptance/test_projects.py::test_forget_by_id_after_the_folder_is_gone_forgets_it` |  |
| `test_forget_project_option_with_an_unknown_id_is_not_found:268` | covered | `tests/acceptance/test_projects.py::test_forget_by_an_unknown_id_is_not_found_and_changes_nothing` |  |
| `test_forget_from_a_subdirectory_forgets_the_enclosing_project:275` | covered | `tests/acceptance/test_projects.py::test_forget_from_a_subfolder_forgets_the_enclosing_project` |  |
| `test_forget_refuses_both_a_path_and_project:287` | covered | `tests/acceptance/test_projects.py::test_forget_with_a_path_and_an_id_is_a_usage_error_and_changes_nothing` |  |
| `test_forget_help_mentions_project_option:294` | covered | `tests/acceptance/test_projects.py::test_forget_help_mentions_the_project_option` |  |
| `test_purge_requires_confirmation_and_aborts_on_decline:304` | covered | `tests/acceptance/test_projects.py::test_purge_declined_exits_1_and_keeps_the_projects` |  |
| `test_purge_deletes_everything_on_confirmation:316` | covered | `tests/acceptance/test_projects.py::test_purge_confirmed_removes_the_data_folder` |  |
| `test_purge_yes_flag_skips_confirmation:327` | covered | `tests/acceptance/test_projects.py::test_purge_with_yes_asks_nothing_and_removes_the_data_folder` |  |
| `test_add_creates_card:344` | covered | `tests/acceptance/test_cards.py::test_add_creates_a_todo_card_and_answers_its_detail` |  |
| `test_add_with_unknown_parent_errors:353` | covered | `tests/acceptance/test_cards.py::test_add_with_an_unknown_parent_is_refused_and_writes_nothing` |  |
| `test_add_stores_description:361` | covered | `tests/acceptance/test_cards.py::test_add_stores_the_description` |  |
| `test_add_with_blocked_by_records_edge_and_blocks_card:369` | covered | `tests/acceptance/test_cards.py::test_add_blocked_by_a_card_answers_it_blocked_with_the_full_entry` |  |
| `test_add_with_unknown_blocked_by_errors:382` | covered | `tests/acceptance/test_cards.py::test_add_blocked_by_an_unknown_id_is_refused_and_stores_nothing` |  |
| `test_commands_outside_project_error:403` | covered | `tests/acceptance/test_cards.py::test_add_outside_every_project_is_refused_and_writes_nothing`<br>`tests/acceptance/test_cards.py::test_show_outside_every_project_is_refused`<br>`tests/acceptance/test_cards.py::test_list_outside_every_project_is_refused`<br>`tests/acceptance/test_cards.py::test_update_outside_every_project_is_refused`<br>`tests/acceptance/test_cards.py::test_block_and_unblock_outside_every_project_are_refused[block (brd test_cli.py:395)]`<br>`tests/acceptance/test_cards.py::test_block_and_unblock_outside_every_project_are_refused[unblock (brd test_cli.py:395)]`<br>`tests/acceptance/test_cards.py::test_tree_outside_every_project_is_refused`<br>`tests/acceptance/test_cards.py::test_next_outside_every_project_is_refused` | One unlit test per case of the parametrized function; the message says `unlit init` (deliberate). |
| `test_show_returns_card_detail:416` | covered | `tests/acceptance/test_cards.py::test_show_of_a_fresh_card_names_its_project` |  |
| `test_show_reports_children_and_blockers:430` | added | `tests/acceptance/test_cards.py::test_show_lists_a_parents_children_and_a_child_names_its_parent`<br>`tests/acceptance/test_cards.py::test_show_of_a_parent_and_of_its_blocked_child` |  |
| `test_show_unknown_card_errors:452` | covered | `tests/acceptance/test_cards.py::test_show_of_an_unknown_id_is_refused` |  |
| `test_list_returns_all_cards:460` | covered | `tests/acceptance/test_cards.py::test_list_answers_every_card_oldest_first_with_no_project_key` |  |
| `test_list_with_no_parent_filter_includes_child_cards:470` | covered | `tests/acceptance/test_cards.py::test_list_shows_children_and_filters_by_parent` |  |
| `test_list_filters_by_parent:480` | covered | `tests/acceptance/test_cards.py::test_list_shows_children_and_filters_by_parent` |  |
| `test_list_filters_by_status:490` | covered | `tests/acceptance/test_cards.py::test_list_filters_by_stored_status` |  |
| `test_update_changes_title:510` | covered | `tests/acceptance/test_cards.py::test_update_writes_the_title_and_keeps_the_creation_time` |  |
| `test_update_rejects_blocked_status:521` | covered | `tests/acceptance/test_cards.py::test_update_refuses_a_status_that_cannot_be_stored_and_writes_nothing[blocked (brd test_cli.py:521)]` |  |
| `test_delete_removes_card:532` | covered | `tests/acceptance/test_cards.py::test_delete_answers_the_deleted_id_and_the_card_is_gone` |  |
| `test_delete_missing_card:545` | covered | `tests/acceptance/test_cards.py::test_delete_of_an_unknown_id_is_refused` |  |
| `test_delete_with_children_requires_cascade:553` | covered | `tests/acceptance/test_cards.py::test_delete_of_a_card_with_children_needs_cascade_and_deletes_nothing` |  |
| `test_delete_cascade_removes_children:564` | covered | `tests/acceptance/test_cards.py::test_delete_with_cascade_deletes_the_subtree_children_first` |  |
| `test_block_and_unblock:579` | covered | `tests/acceptance/test_cards.py::test_block_then_unblock_round_trips_and_never_stamps_the_card` |  |
| `test_block_rejects_cycle:595` | covered | `tests/acceptance/test_cards.py::test_block_refuses_a_cycle_and_a_card_blocking_itself` |  |
| `test_update_reparents_and_clears_parent:607` | covered | `tests/acceptance/test_cards.py::test_update_reparents_and_clears_the_parent` |  |
| `test_update_rejects_parent_cycle:626` | covered | `tests/acceptance/test_cards.py::test_update_refuses_a_parent_that_closes_a_loop` |  |
| `test_tree_whole_board:638` | covered | `tests/acceptance/test_cards.py::test_tree_answers_a_root_card_as_a_node` |  |
| `test_tree_rooted_at_card:649` | covered | `tests/acceptance/test_cards.py::test_tree_rooted_at_a_parent_holds_its_child_and_rooted_at_the_child_holds_it_alone` |  |
| `test_tree_pretty_renders_indented_text:663` | covered | `tests/acceptance/test_cards.py::test_pretty_tree_draws_brds_text_and_not_json` |  |
| `test_tree_missing_card_errors:677` | covered | `tests/acceptance/test_cards.py::test_tree_of_an_unknown_card_is_refused` |  |
| `test_import_round_trips_a_board_into_a_fresh_project:685` | added | `tests/acceptance/test_import.py::test_trees_envelope_with_a_blocker_imports_into_a_fresh_store`<br>`tests/acceptance/test_import.py::test_a_tree_of_a_parent_and_its_child_imports_nested_into_a_fresh_store` |  |
| `test_import_rejects_colliding_ids:712` | covered | `tests/acceptance/test_import.py::test_a_tree_envelope_into_its_own_project_needs_yes` |  |
| `test_import_missing_file_errors:724` | covered | `tests/acceptance/test_import.py::test_a_missing_file_is_a_read_error_naming_it_as_typed` |  |
| `test_next_returns_ready_cards:732` | covered | `tests/acceptance/test_cards.py::test_next_answers_ready_cards_oldest_first_as_details_and_keeps_the_first_n` |  |
| `test_next_respects_limit:744` | covered | `tests/acceptance/test_cards.py::test_next_answers_ready_cards_oldest_first_as_details_and_keeps_the_first_n` |  |
| `test_next_child_of_blocked_parent_is_excluded:754` | covered | `tests/acceptance/test_cards.py::test_next_leaves_out_a_blocked_card_its_child_and_every_container` |  |
| `test_next_with_parent_returns_ready_direct_children:770` | covered | `tests/acceptance/test_cards.py::test_next_with_a_parent_answers_its_ready_direct_children` |  |
| `test_next_with_unknown_parent_errors:792` | covered | `tests/acceptance/test_cards.py::test_next_with_an_unknown_parent_is_refused` |  |
| `test_next_pretty_flag_switches_off_json:800` | covered | `tests/acceptance/test_cards.py::test_pretty_next_is_one_line_per_ready_card_and_not_json` |  |
| `test_end_to_end_workflow:811` | added | `tests/acceptance/test_cards.py::test_the_workflow_from_init_to_a_released_subtask` | The project is named after its folder, `home` here. |
| `test_init_reports_project_with_id_first:858` | covered | `tests/acceptance/test_projects.py::test_init_registers_the_working_directory_under_its_name` |  |
| `test_projects_reports_the_id_init_assigned_and_rerun_keeps_it:867` | covered | `tests/acceptance/test_projects.py::test_init_again_keeps_the_id_and_created_at_and_takes_the_name` |  |
| `test_projects_pretty_includes_the_id:879` | covered | `tests/acceptance/test_projects.py::test_projects_pretty_is_text_holding_the_name_and_the_id` |  |
| `test_forget_reports_the_forgotten_project_id:886` | covered | `tests/acceptance/test_projects.py::test_forget_at_the_root_forgets_the_project_and_its_row` |  |
| `test_update_refuses_a_foreign_card:938` | covered | `tests/acceptance/test_cards.py::test_update_refuses_a_card_or_a_parent_of_another_project_and_writes_nothing` |  |
| `test_add_and_update_refuse_a_foreign_parent:943` | covered | `tests/acceptance/test_cards.py::test_add_of_a_parent_of_another_project_is_refused_with_its_owner`<br>`tests/acceptance/test_cards.py::test_update_refuses_a_card_or_a_parent_of_another_project_and_writes_nothing` |  |
| `test_delete_refuses_a_foreign_card:950` | covered | `tests/acceptance/test_cards.py::test_delete_refuses_a_card_of_another_project_with_or_without_cascade` |  |
| `test_block_and_unblock_refuse_a_foreign_card:956` | covered | `tests/acceptance/test_cards.py::test_blockers_may_be_of_another_project_and_a_foreign_card_is_refused` |  |
| `test_blocker_targets_may_live_in_another_project:963` | added | `tests/acceptance/test_cards.py::test_foreign_blockers_hold_a_card_until_both_are_unblocked`<br>`tests/acceptance/test_cards.py::test_block_accepts_an_issue_and_refuses_a_document` |  |
| `test_show_pretty_renders_a_foreign_blocker:980` | covered | `tests/acceptance/test_cards.py::test_pretty_show_names_the_project_of_a_foreign_blocker` |  |
| `test_show_pretty_renders_a_foreign_issue_blocker:997` | covered | `tests/acceptance/test_cards.py::test_pretty_show_names_the_project_of_a_foreign_blocker`<br>`tests/modules/board/application/test_add_card.py::test_add_card[a card of another project and an open issue (brd test_project_scope.py:319)]` | `add --blocked-by` a foreign issue is proved in the unit tier; the text in acceptance. |
| `test_a_foreign_document_blocker_renders_and_never_blocks:1002` | covered | `tests/acceptance/test_cards.py::test_a_stored_edge_to_a_document_shows_it_and_never_blocks`<br>`tests/acceptance/test_cards.py::test_pretty_show_names_the_project_of_a_foreign_blocker` |  |
| `test_show_pretty_mixed_blockers_keep_order:1020` | added | `tests/acceptance/test_cards.py::test_pretty_show_lists_mixed_blockers_in_the_order_of_blocked_by` |  |
| `test_show_pretty_of_a_foreign_card_treats_its_own_project_as_local:1031` | covered | `tests/acceptance/test_cards.py::test_pretty_show_of_another_projects_card_treats_that_project_as_local` |  |
| `test_show_pretty_tells_a_same_named_project_apart_by_id:1048` | added | `tests/acceptance/test_cards.py::test_pretty_show_tells_a_same_named_project_apart` |  |
| `test_card_outputs_carry_foreign_blockers:1077` | added | `tests/acceptance/test_cards.py::test_every_card_answer_carries_foreign_blockers_in_the_order_of_blocked_by` |  |
| `test_a_finished_foreign_blocker_is_released:1104` | covered | `tests/acceptance/test_cards.py::test_blockers_may_be_of_another_project_and_a_foreign_card_is_refused`<br>`tests/acceptance/test_cards.py::test_a_blocker_of_another_project_holds_a_card_out_of_next_until_it_is_done` |  |
| `test_issue_open_can_block_a_foreign_card:1119` | added | `tests/acceptance/test_issues.py::test_issue_open_blocking_another_projects_card_is_owned_here_and_holds_it_back`<br>`tests/acceptance/test_issues.py::test_issue_close_releases_another_projects_card` |  |
| `test_forget_leaves_a_foreign_card_blocked_until_unblocked:1128` | added | `tests/acceptance/test_cards.py::test_a_card_blocked_by_a_forgotten_projects_card_stays_blocked_until_unblocked` |  |
| `test_comment_add_refuses_a_foreign_card:1178` | covered | `tests/acceptance/test_comments.py::test_another_projects_entities_are_refused_with_their_owner_and_nothing_is_written` |  |
| `test_listings_exclude_a_foreign_card:1183` | covered | `tests/acceptance/test_cards.py::test_list_answers_only_the_current_projects_cards`<br>`tests/acceptance/test_cards.py::test_next_never_leaks_another_projects_cards`<br>`tests/acceptance/test_cards.py::test_tree_never_leaks_another_projects_cards`<br>`tests/acceptance/test_export.py::test_export_holds_only_the_current_projects_from_its_root_or_a_subfolder` |  |
| `test_next_and_tree_refuse_a_foreign_root:1193` | covered | `tests/acceptance/test_cards.py::test_next_with_a_parent_of_another_project_is_refused_with_its_owner`<br>`tests/acceptance/test_cards.py::test_tree_of_a_card_of_another_project_is_refused_with_its_owner` |  |
| `test_show_is_global_and_names_the_owner:1198` | covered | `tests/acceptance/test_cards.py::test_show_answers_a_card_of_any_project_with_its_owner`<br>`tests/acceptance/test_cards.py::test_list_answers_every_card_oldest_first_with_no_project_key`<br>`tests/acceptance/test_cards.py::test_show_of_an_unknown_id_is_refused` |  |
| `test_issue_commands_are_scoped_to_this_project:1210` | added | `tests/acceptance/test_issues.py::test_issue_list_answers_only_the_current_projects_issues`<br>`tests/acceptance/test_issues.py::test_issue_update_of_another_projects_issue_is_refused_and_writes_nothing`<br>`tests/acceptance/test_issues.py::test_issue_close_of_another_projects_issue_is_refused_and_writes_nothing`<br>`tests/acceptance/test_issues.py::test_issue_reopen_of_another_projects_issue_is_refused_and_leaves_it_closed`<br>`tests/acceptance/test_issues.py::test_delete_of_another_projects_issue_is_refused_and_deletes_nothing`<br>`tests/acceptance/test_issues.py::test_show_of_another_projects_issue_answers_it_with_that_project` |  |
| `test_document_commands_are_scoped_to_this_project:1224` | added | `tests/acceptance/test_documents.py::test_another_projects_documents_neither_count_nor_list`<br>`tests/acceptance/test_documents.py::test_a_doc_command_on_another_projects_document_is_refused_and_writes_nothing`<br>`tests/acceptance/test_documents.py::test_a_document_of_another_project_is_shown_but_not_deleted`<br>`tests/acceptance/test_export.py::test_export_holds_only_the_current_projects_from_its_root_or_a_subfolder` |  |
| `test_ref_commands_are_scoped_to_this_project:1238` | covered | `tests/acceptance/test_refs.py::test_another_projects_source_is_refused_its_targets_accepted` |  |
| `test_ref_targets_may_live_in_another_project:1246` | added | `tests/acceptance/test_refs.py::test_another_projects_source_is_refused_its_targets_accepted`<br>`tests/acceptance/test_issues.py::test_issue_open_may_reference_another_projects_card` |  |
| `test_tag_commands_are_scoped_to_this_project:1261` | covered | `tests/acceptance/test_tags.py::test_another_projects_document_is_refused_and_its_tags_kept`<br>`tests/acceptance/test_documents.py::test_another_projects_document_shows_its_tags_and_never_lists_here` |  |
| `test_comment_commands_are_scoped_to_this_project:1270` | covered | `tests/acceptance/test_comments.py::test_another_projects_entities_are_refused_with_their_owner_and_nothing_is_written`<br>`tests/acceptance/test_comments.py::test_comment_delete_of_another_projects_comment_is_refused_and_deletes_nothing`<br>`tests/acceptance/test_comments.py::test_show_of_another_projects_entities_carries_their_comments` |  |
| `test_forget_removes_only_the_current_projects_rows_and_backups:1291` | added | `tests/acceptance/test_projects.py::test_forget_deletes_only_the_forgotten_projects_rows_and_backups`<br>`tests/acceptance/test_projects.py::test_forget_keeps_the_other_projects_board_readable_through_commands` |  |

## test_cli_app.py (14)

| brd test | Verdict | unlit test | Note |
|---|---|---|---|
| `test_cli_is_a_package_exposing_app:13` | covered | `tests/acceptance/test_app.py::test_each_build_has_its_own_command_tree` | brd's module layout has no counterpart in the rings; the built app exposing its command tree is the contract. |
| `test_commands_migrate_a_v0_board:19` | not ported |  | Legacy: a v0 per-project board migrated into the single database. |
| `test_domain_errors_become_envelopes:60` | covered | `tests/acceptance/test_cards.py::test_show_of_an_unknown_id_is_refused` |  |
| `test_missing_project_is_an_envelope:64` | covered | `tests/acceptance/test_cards.py::test_add_outside_every_project_is_refused_and_writes_nothing`<br>`tests/acceptance/test_cards.py::test_list_outside_every_project_is_refused` |  |
| `test_ctx_has_exactly_conn_and_project:70` | covered | `tests/acceptance/test_cards.py::test_list_answers_only_the_current_projects_cards`<br>`tests/acceptance/test_cards.py::test_show_from_a_subfolder_answers_the_card_added_there_with_its_project` | brd's `Ctx` fields have no counterpart in the rings; a command being handed the current project is the contract. |
| `test_open_project_carries_the_registered_project:74` | covered | `tests/modules/projects/application/test_find_current_project.py::test_find_current_project[at its root the project is found]`<br>`tests/acceptance/test_projects.py::test_forget_at_the_root_forgets_the_project_and_its_row`<br>`tests/acceptance/test_cards.py::test_show_of_a_fresh_card_names_its_project` | The full record is proved in the integration tier. |
| `test_open_project_from_a_subdirectory_resolves_the_same_project:84` | covered | `tests/acceptance/test_projects.py::test_forget_from_a_subfolder_forgets_the_enclosing_project`<br>`tests/modules/projects/application/test_find_current_project.py::test_find_current_project[from a subfolder the project above is found]` | Acceptance and integration tiers. |
| `test_open_project_through_a_symlinked_cwd_resolves_the_same_project:95` | covered | `tests/acceptance/test_projects.py::test_forget_through_a_symlinked_working_directory_finds_the_real_root`<br>`tests/acceptance/test_cards.py::test_add_through_a_symlink_lands_in_the_project_of_the_real_folder` |  |
| `test_unregistered_dir_is_a_project_not_found_envelope:108` | added | `tests/acceptance/test_cards.py::test_list_from_an_unregistered_folder_is_refused_and_registers_nothing` | The message names `unlit init` (deliberate). |
| `test_commands_from_a_deep_subdirectory_use_the_enclosing_project:128` | added | `tests/acceptance/test_cards.py::test_list_from_a_deep_subfolder_answers_exactly_the_enclosing_projects_cards` |  |
| `test_nested_init_makes_the_deepest_root_win:137` | added | `tests/acceptance/test_cards.py::test_the_deepest_registered_root_wins_for_add_and_list`<br>`tests/acceptance/test_cards.py::test_list_in_a_nested_project_leaves_out_the_outer_projects_cards` |  |
| `test_a_stale_marker_in_a_subdirectory_does_not_hide_the_enclosing_project:152` | added | `tests/acceptance/test_projects.py::test_an_empty_brd_file_in_a_subfolder_hides_nothing` |  |
| `test_open_project_closes_connection_when_the_root_is_not_registered:184` | added | `tests/acceptance/test_projects.py::test_a_refusal_for_an_unregistered_folder_closes_every_connection_it_opened` |  |
| `test_open_project_closes_connection_when_migration_fails:195` | not ported |  | Legacy: the failure path of `consolidate.migrate`, the migration into the single database. |

## test_cli_docs.py (10)

| brd test | Verdict | unlit test | Note |
|---|---|---|---|
| `test_doc_add_from_subdirectory_stores_root_relative_path:11` | added | `tests/acceptance/test_documents.py::test_doc_add_from_a_subdirectory_registers_the_path_from_the_root` | `source_state` and `kind` are now asserted with the path. |
| `test_doc_add_with_tags_and_title:21` | covered | `tests/acceptance/test_documents.py::test_doc_add_with_tags_stores_them_normalised_sorted_and_once` |  |
| `test_doc_add_errors:27` | covered | `tests/acceptance/test_documents.py::test_doc_add_of_what_is_no_markdown_file_is_refused_and_stores_nothing[not markdown (brd test_cli_docs.py:27)]`<br>`tests/acceptance/test_documents.py::test_doc_add_of_what_is_no_markdown_file_is_refused_and_stores_nothing[an absent file]` |  |
| `test_doc_list_filters:33` | added | `tests/acceptance/test_documents.py::test_doc_list_answers_every_document_and_missing_keeps_only_the_gone_one`<br>`tests/acceptance/test_documents.py::test_doc_list_with_tags_keeps_the_documents_holding_every_one` |  |
| `test_doc_update_reports_sync_and_rename:46` | covered | `tests/acceptance/test_documents.py::test_doc_update_syncs_an_edit_then_records_a_rename_and_a_title` |  |
| `test_doc_restore:56` | covered | `tests/acceptance/test_documents.py::test_doc_restore_refuses_a_differing_source_forces_recreates_and_leaves_a_match` |  |
| `test_show_document_includes_content_and_tags:65` | covered | `tests/acceptance/test_documents.py::test_show_answers_a_documents_tags_and_delete_removes_them` |  |
| `test_show_card_sees_backlink_from_document_edited_on_disk:72` | covered | `tests/acceptance/test_refs.py::test_a_document_edited_on_disk_links_without_doc_update_brd_test_cli_docs_py_72` |  |
| `test_delete_document_keeps_source:80` | covered | `tests/acceptance/test_documents.py::test_show_then_delete_of_a_document_keeps_its_source` |  |
| `test_tag_commands_on_document:88` | covered | `tests/acceptance/test_tags.py::test_tag_add_remove_and_list_a_documents_tags` |  |

## test_cli_issues.py (9)

| brd test | Verdict | unlit test | Note |
|---|---|---|---|
| `test_issue_lifecycle:4` | covered | `tests/acceptance/test_issues.py::test_issue_open_answers_an_open_issue_with_its_detail`<br>`tests/acceptance/test_issues.py::test_issue_update_writes_the_title_and_keeps_the_creation_time`<br>`tests/acceptance/test_issues.py::test_issue_close_answers_the_issue_closed_with_its_reason`<br>`tests/acceptance/test_issues.py::test_issue_close_reopen_and_close_again_round_trips_the_reason` |  |
| `test_issue_list_filter:14` | covered | `tests/acceptance/test_issues.py::test_issue_list_after_a_close_filters_by_status` |  |
| `test_issue_open_with_ref_and_blocks:22` | covered | `tests/acceptance/test_issues.py::test_issue_open_with_a_ref_and_a_block_on_one_card`<br>`tests/acceptance/test_issues.py::test_issue_open_blocking_a_card_holds_it_back`<br>`tests/acceptance/test_issues.py::test_issue_close_releases_the_card_it_blocks[resolved (brd test_cli_issues.py:22)]` |  |
| `test_block_card_on_issue_via_block_command:33` | added | `tests/acceptance/test_issues.py::test_block_by_an_own_issue_holds_the_card_out_of_next_and_unblock_frees_it` |  |
| `test_comment_on_issue_and_show:41` | covered | `tests/acceptance/test_comments.py::test_a_comment_on_an_issue_is_in_every_issue_detail` |  |
| `test_issue_errors:48` | covered | `tests/acceptance/test_issues.py::test_issue_close_of_an_unknown_id_or_a_card_is_refused`<br>`tests/acceptance/test_issues.py::test_issue_close_with_a_bad_reason_is_refused_and_leaves_it_open`<br>`tests/acceptance/test_issues.py::test_issue_open_blocking_an_unknown_id_is_refused_and_writes_nothing` |  |
| `test_delete_issue:55` | covered | `tests/acceptance/test_issues.py::test_delete_of_an_issue_frees_the_card_it_blocked[without cascade (brd test_cli_issues.py:55)]` |  |
| `test_delete_issue_unblocks_card:61` | covered | `tests/acceptance/test_issues.py::test_delete_of_an_issue_frees_the_card_it_blocked[without cascade (brd test_cli_issues.py:55)]`<br>`tests/acceptance/test_issues.py::test_issue_open_blocking_a_card_holds_it_back` |  |
| `test_issue_list_rejects_unknown_status:72` | covered | `tests/acceptance/test_issues.py::test_issue_list_refuses_an_unknown_status[a misspelling (brd test_cli_issues.py:72)]` |  |

## test_cli_social.py (9)

| brd test | Verdict | unlit test | Note |
|---|---|---|---|
| `test_comment_add_list_delete:12` | covered | `tests/acceptance/test_comments.py::test_comment_add_answers_the_comment_by_the_login_name_and_it_is_listed_and_shown`<br>`tests/acceptance/test_comments.py::test_comment_delete_answers_the_comment_and_it_is_gone` | brd patches `getpass.getuser`; unlit's test sets the login name in the environment `getpass` reads. |
| `test_comment_author_env_and_flag:23` | covered | `tests/acceptance/test_comments.py::test_comment_add_takes_the_author_in_order[BRD_AUTHOR (brd test_cli_social.py:23)]`<br>`tests/acceptance/test_comments.py::test_comment_add_takes_the_author_in_order[--author beats both (brd test_cli_social.py:27)]` | `$UNLIT_AUTHOR` is read before `$BRD_AUTHOR` (deliberate). |
| `test_comment_body_from_stdin:30` | covered | `tests/acceptance/test_comments.py::test_comment_add_dash_reads_the_body_from_stdin_verbatim` |  |
| `test_comment_errors:35` | covered | `tests/acceptance/test_comments.py::test_an_unknown_id_is_refused[add on an unknown id (brd test_cli_social.py:35)]`<br>`tests/acceptance/test_comments.py::test_comment_delete_of_an_unknown_id_is_refused`<br>`tests/acceptance/test_comments.py::test_comment_add_of_a_blank_body_is_refused_and_writes_nothing` |  |
| `test_tag_card_is_rejected:42` | added | `tests/acceptance/test_tags.py::test_refused_tag_adds_leave_the_tag_list_empty`<br>`tests/acceptance/test_tags.py::test_a_card_or_an_issue_is_not_taggable`<br>`tests/acceptance/test_tags.py::test_an_unknown_id_is_no_entity[add (brd test_cli_social.py:45)]` |  |
| `test_explicit_refs_and_backlinks:49` | covered | `tests/acceptance/test_refs.py::test_ref_add_shows_on_both_ends_and_ref_remove_takes_it_back`<br>`tests/acceptance/test_refs.py::test_a_self_reference_is_refused_and_nothing_is_stored` |  |
| `test_description_links_show_up_in_refs:62` | covered | `tests/acceptance/test_refs.py::test_a_description_link_is_a_link_reference_brd_test_cli_social_py_62` |  |
| `test_show_and_delete_unknown_keep_card_error:68` | covered | `tests/acceptance/test_issues.py::test_show_and_delete_of_an_unknown_id_are_unchanged` |  |
| `test_show_card_has_kind:73` | covered | `tests/acceptance/test_cards.py::test_show_of_a_fresh_card_names_its_project`<br>`tests/acceptance/test_cards.py::test_add_creates_a_todo_card_and_answers_its_detail` |  |

## test_project_scope.py (66)

| brd test | Verdict | unlit test | Note |
|---|---|---|---|
| `test_migrate_project_requires_the_project:40` | not ported |  | Legacy: the signature of the legacy schema migration (`db.migrate_project`, `init_project_schema`). |
| `test_insert_paths_require_a_project_id:64` | covered | `tests/modules/board/adapters/test_db_card_repo.py::test_an_added_card_is_seen_by_a_plain_connection_as_an_entity_of_its_project`<br>`tests/modules/board/adapters/test_db_issue_repo.py::test_open_writes_the_entity_of_its_project_and_the_issue_row_seen_by_a_plain_connection`<br>`tests/modules/board/adapters/test_db_document_repo.py::test_add_writes_the_entity_of_its_project_and_the_document_row_seen_by_a_plain_connection`<br>`tests/acceptance/test_cards.py::test_show_from_a_subfolder_answers_the_card_added_there_with_its_project`<br>`tests/acceptance/test_issues.py::test_issue_open_from_a_subfolder_lands_in_the_project`<br>`tests/acceptance/test_import.py::test_from_a_subfolder_the_entry_lands_in_the_current_project` | Adapter and acceptance tiers; the Python signature (`TypeError` without a project id) has no counterpart. |
| `test_failed_card_insert_leaves_no_entity_row:77` | covered | `tests/modules/board/adapters/test_db_card_repo.py::test_the_schema_still_refuses_a_parent_of_another_project_and_nothing_is_kept`<br>`tests/modules/board/adapters/test_db_board_loader.py::test_a_failed_load_leaves_no_row_in_any_table[a card status out of range]` | Adapter tier. |
| `test_failed_document_insert_leaves_no_entity_row:84` | covered | `tests/modules/board/adapters/test_db_document_repo.py::test_a_second_document_with_the_same_path_or_stem_raises_and_stores_nothing[the same path (brd test_project_scope.py:84)]` | Adapter tier. |
| `test_snapshot_load_records_its_project:98` | covered | `tests/modules/board/application/test_import_board.py::test_a_snapshot_recording_no_project_lands_in_the_current_project`<br>`tests/modules/board/adapters/test_db_board_loader.py::test_without_register_no_project_row_is_written_and_the_entities_are_the_targets`<br>`tests/modules/board/adapters/test_db_board_loader.py::test_every_row_and_field_is_stored_as_the_entry_holds_it_in_its_order` | Integration and adapter tiers. |
| `test_load_confirm_contract:123` | covered | `tests/acceptance/test_import.py::test_an_empty_current_project_is_filled_without_a_replacing_line`<br>`tests/acceptance/test_import.py::test_re_importing_a_projects_own_export_is_refused_as_not_empty_and_changes_nothing`<br>`tests/acceptance/test_import.py::test_with_yes_a_changed_project_is_replaced_by_its_export_saying_so_on_stderr`<br>`tests/cli/commands/test_snapshot.py::test_at_a_terminal_anything_but_yes_cancels_and_sends_nothing_more` | The interactive decline is the rendering tier's, since `CliRunner`'s standard input is never a terminal. |
| `test_in_project_filters_a_raw_query_to_the_bound_project:188` | covered | `tests/modules/board/adapters/test_db_card_repo.py::test_in_project`<br>`tests/acceptance/test_cards.py::test_list_answers_only_the_current_projects_cards` | Adapter tier; the `db.in_project` helper has no counterpart. |
| `test_owner_of_returns_the_owning_project:194` | covered | `tests/modules/board/adapters/test_db_card_repo.py::test_owner`<br>`tests/modules/board/adapters/test_db_document_repo.py::test_the_card_graph_and_owner_see_an_added_document`<br>`tests/acceptance/test_cards.py::test_show_answers_a_card_of_any_project_with_its_owner` | Adapter tier. |
| `test_refused_call_names_the_owner_and_writes_nothing:273` | added | `tests/acceptance/test_cards.py::test_a_command_on_another_projects_card_names_the_owner_and_writes_nothing`<br>`tests/acceptance/test_cards.py::test_update_refuses_a_card_or_a_parent_of_another_project_and_writes_nothing`<br>`tests/acceptance/test_cards.py::test_add_of_a_parent_of_another_project_is_refused_with_its_owner`<br>`tests/acceptance/test_cards.py::test_delete_refuses_a_card_of_another_project_with_or_without_cascade`<br>`tests/acceptance/test_cards.py::test_blockers_may_be_of_another_project_and_a_foreign_card_is_refused`<br>`tests/acceptance/test_comments.py::test_another_projects_entities_are_refused_with_their_owner_and_nothing_is_written`<br>`tests/acceptance/test_cards.py::test_next_with_a_parent_of_another_project_is_refused_with_its_owner`<br>`tests/acceptance/test_cards.py::test_tree_of_a_card_of_another_project_is_refused_with_its_owner` |  |
| `test_require_card_returns_the_projects_card:280` | covered | `tests/acceptance/test_cards.py::test_update_writes_the_title_and_keeps_the_creation_time` | The helper has no counterpart; the command it serves is the contract. |
| `test_require_card_on_a_missing_id_is_unchanged:284` | covered | `tests/acceptance/test_cards.py::test_update_refuses_an_unknown_card_or_parent` |  |
| `test_update_card_on_a_foreign_issue_still_says_no_card:289` | added | `tests/acceptance/test_cards.py::test_update_of_another_projects_issue_is_no_card_without_an_owner` |  |
| `test_a_document_of_this_project_still_cannot_block:294` | added | `tests/acceptance/test_cards.py::test_a_document_of_this_project_cannot_block_either` |  |
| `test_a_missing_blocker_is_unchanged:300` | covered | `tests/modules/board/application/test_block_card.py::test_block_card[an unknown blocker (brd test_core.py:439, test_project_scope.py:300)]`<br>`tests/cli/commands/test_board.py::test_block[an unknown blocker]`<br>`tests/acceptance/test_cards.py::test_add_blocked_by_an_unknown_id_is_refused_and_stores_nothing` | Integration and rendering tiers for `block`. |
| `test_a_card_or_issue_of_another_project_can_block:313` | covered | `tests/acceptance/test_cards.py::test_blockers_may_be_of_another_project_and_a_foreign_card_is_refused`<br>`tests/acceptance/test_cards.py::test_block_accepts_an_issue_and_refuses_a_document`<br>`tests/acceptance/test_cards.py::test_blockers_added_by_block_are_ascending_in_every_answer` |  |
| `test_a_new_card_can_be_blocked_by_another_projects_issue:319` | covered | `tests/modules/board/application/test_add_card.py::test_add_card[a card of another project and an open issue (brd test_project_scope.py:319)]`<br>`tests/modules/board/application/test_add_card.py::test_an_added_card_is_then_shown_in_its_project` | Integration tier. |
| `test_a_foreign_document_is_refused_for_its_kind:325` | added | `tests/acceptance/test_cards.py::test_block_accepts_an_issue_and_refuses_a_document`<br>`tests/acceptance/test_cards.py::test_add_blocked_by_another_projects_document_is_refused_and_stores_nothing` |  |
| `test_a_card_still_cannot_block_itself:335` | added | `tests/acceptance/test_cards.py::test_a_refused_self_block_keeps_the_cards_blockers` |  |
| `test_a_repeated_foreign_block_fails_like_a_repeated_local_one:342` | added | `tests/acceptance/test_cards.py::test_a_repeated_block_is_the_stores_refusal_and_keeps_one_edge`<br>`tests/acceptance/test_cards.py::test_a_repeated_block_by_another_projects_card_is_the_stores_refusal_and_keeps_one_edge` |  |
| `test_a_card_is_released_when_a_foreign_blocker_chain_releases:351` | covered | `tests/modules/board/application/logic/test_derived_status.py::test_resolve_status[a blocker of another project counts as a local one (brd test_project_scope.py:351)]`<br>`tests/acceptance/test_cards.py::test_a_blocker_of_another_project_holds_a_card_out_of_next_until_it_is_done` | The chain's middle step is proved in the unit tier. |
| `test_a_foreign_issue_blocks_while_open_whatever_the_close_reason:363` | added | `tests/acceptance/test_issues.py::test_another_projects_issue_holds_a_card_while_open_whatever_the_close_reason` |  |
| `test_a_foreign_container_releases_when_every_child_releases:374` | covered | `tests/modules/board/application/logic/test_derived_status.py::test_resolve_status[a container of another project releases when its children do (brd test_project_scope.py:374)]` | Unit tier, where status is derived. |
| `test_a_cycle_through_another_project_is_refused:387` | covered | `tests/modules/board/application/test_block_card.py::test_block_card[a cycle through another project (brd test_project_scope.py:387)]`<br>`tests/modules/board/application/logic/test_block_cycle.py::test_closes_a_block_cycle[through another project (brd test_project_scope.py:387)]`<br>`tests/modules/board/application/logic/test_block_cycle.py::test_closes_a_block_cycle[through another project, longer (brd test_project_scope.py:393)]`<br>`tests/acceptance/test_cards.py::test_block_refuses_a_cycle_and_a_card_blocking_itself` | Integration and unit tiers. |
| `test_an_issue_can_block_a_card_of_another_project:399` | added | `tests/acceptance/test_issues.py::test_issue_open_blocking_another_projects_card_is_owned_here_and_holds_it_back`<br>`tests/acceptance/test_issues.py::test_an_issue_blocking_another_projects_card_holds_it_out_of_that_projects_next`<br>`tests/modules/board/adapters/test_db_issue_repo.py::test_blocks_answers_the_cards_ascending_by_id_with_their_titles_another_projects_included` | Acceptance and adapter tiers. |
| `test_open_issue_refuses_a_blocks_id_that_is_no_card_and_writes_nothing:418` | covered | `tests/acceptance/test_issues.py::test_issue_open_blocking_an_unknown_id_is_refused_and_writes_nothing`<br>`tests/modules/board/application/test_open_issue.py::test_open_issue[an issue id is no card (brd test_project_scope.py:420 foreign_issue)]`<br>`tests/modules/board/application/test_open_issue.py::test_open_issue[a document id is no card (brd test_project_scope.py:420 foreign_document)]`<br>`tests/modules/board/application/test_open_issue.py::test_a_refused_open_writes_nothing` | The foreign cases are proved in the integration tier. |
| `test_list_cards_returns_only_the_projects_cards:425` | covered | `tests/acceptance/test_cards.py::test_list_answers_only_the_current_projects_cards`<br>`tests/acceptance/test_cards.py::test_tree_never_leaks_another_projects_cards` | brd's root-only filter is answered by `tree`. |
| `test_list_cards_with_a_foreign_parent_is_empty:432` | covered | `tests/acceptance/test_cards.py::test_list_answers_only_the_current_projects_cards`<br>`tests/modules/board/adapters/test_db_card_repo.py::test_in_project[a parent of another project answers nothing (brd test_project_scope.py:432)]` | Acceptance and adapter tiers. |
| `test_next_cards_skips_other_projects_and_follows_edges_across_them:436` | covered | `tests/acceptance/test_cards.py::test_next_never_leaks_another_projects_cards`<br>`tests/acceptance/test_cards.py::test_a_blocker_of_another_project_holds_a_card_out_of_next_until_it_is_done`<br>`tests/modules/board/application/logic/test_ready_cards.py::test_ready_cards[a foreign blocker counts (brd test_project_scope.py:441)]` | Acceptance and unit tiers. |
| `test_build_tree_holds_only_the_projects_roots:448` | covered | `tests/acceptance/test_cards.py::test_tree_never_leaks_another_projects_cards`<br>`tests/acceptance/test_cards.py::test_tree_lists_the_roots_in_creation_order_and_a_nested_card_under_its_parent` |  |
| `test_export_cards_hold_only_the_projects_cards:467` | covered | `tests/acceptance/test_export.py::test_export_holds_only_the_current_projects_from_its_root_or_a_subfolder` |  |
| `test_detail_is_global_and_names_the_owner:489` | covered | `tests/acceptance/test_cards.py::test_show_answers_a_card_of_any_project_with_its_owner`<br>`tests/acceptance/test_issues.py::test_show_of_another_projects_issue_answers_it_with_that_project`<br>`tests/acceptance/test_documents.py::test_a_document_of_another_project_is_shown_but_not_deleted`<br>`tests/modules/board/application/test_show_card.py::test_show_card` | The full detail of a foreign issue or document is compared in the integration tier. |
| `test_detail_of_a_missing_id_is_unchanged:495` | covered | `tests/acceptance/test_cards.py::test_show_of_an_unknown_id_is_refused` |  |
| `test_card_detail_has_no_project_key:500` | covered | `tests/acceptance/test_cards.py::test_list_answers_every_card_oldest_first_with_no_project_key`<br>`tests/acceptance/test_cards.py::test_add_creates_a_todo_card_and_answers_its_detail` |  |
| `test_require_in_project_names_the_owner_of_a_foreign_entity:512` | covered | `tests/acceptance/test_comments.py::test_another_projects_entities_are_refused_with_their_owner_and_nothing_is_written` |  |
| `test_require_in_project_returns_the_kind_of_an_own_entity:517` | covered | `tests/acceptance/test_tags.py::test_a_card_or_an_issue_is_not_taggable`<br>`tests/acceptance/test_tags.py::test_tag_add_remove_and_list_a_documents_tags` | The helper has no counterpart; its kind dispatch is seen through `tag`. |
| `test_require_in_project_on_a_missing_id_is_unchanged:526` | covered | `tests/acceptance/test_tags.py::test_an_unknown_id_is_no_entity`<br>`tests/acceptance/test_refs.py::test_an_unknown_source_is_no_entity_before_any_other_check` |  |
| `test_list_issues_returns_only_the_projects_issues:532` | covered | `tests/acceptance/test_issues.py::test_issue_list_answers_only_the_current_projects_issues`<br>`tests/acceptance/test_issues.py::test_issue_list_filters_by_stored_status` |  |
| `test_require_issue_returns_the_projects_issue:540` | covered | `tests/acceptance/test_issues.py::test_issue_update_writes_the_title_and_keeps_the_creation_time` | The helper has no counterpart. |
| `test_require_issue_on_a_missing_or_non_issue_id_is_unchanged:546` | added | `tests/acceptance/test_issues.py::test_issue_close_of_an_unknown_id_or_a_card_is_refused`<br>`tests/acceptance/test_issues.py::test_an_issue_command_on_another_projects_card_is_no_issue_without_an_owner` |  |
| `test_scoped_refusal_names_the_owner_and_writes_nothing:627` | added | `tests/acceptance/test_issues.py::test_issue_update_of_another_projects_issue_is_refused_and_writes_nothing`<br>`tests/acceptance/test_issues.py::test_issue_update_of_another_projects_body_is_refused_and_links_nothing`<br>`tests/acceptance/test_issues.py::test_issue_close_of_another_projects_issue_is_refused_and_writes_nothing`<br>`tests/acceptance/test_issues.py::test_issue_reopen_of_another_projects_issue_is_refused_and_leaves_it_closed`<br>`tests/acceptance/test_issues.py::test_delete_of_another_projects_issue_is_refused_and_deletes_nothing`<br>`tests/acceptance/test_refs.py::test_another_projects_source_is_refused_its_targets_accepted`<br>`tests/acceptance/test_tags.py::test_another_projects_document_is_refused_and_its_tags_kept`<br>`tests/acceptance/test_comments.py::test_another_projects_entities_are_refused_with_their_owner_and_nothing_is_written`<br>`tests/modules/board/application/test_add_tags.py::test_add_tags[foreign card, not untaggable (brd test_project_scope.py:600)]`<br>`tests/modules/board/application/test_add_comment.py::test_add_comment[another project's issue with an empty body, owner first (brd test_project_scope.py:609)]`<br>`tests/modules/board/application/test_list_comments.py::test_list_comments[another project's issue (brd test_project_scope.py:616)]` | Three cases are proved in the integration tier. |
| `test_require_document_on_a_missing_or_non_document_id_is_unchanged:654` | covered | `tests/acceptance/test_documents.py::test_a_doc_command_on_an_unknown_id_or_a_cards_is_refused` |  |
| `test_list_and_sync_all_cover_only_the_projects_documents:660` | covered | `tests/acceptance/test_documents.py::test_another_projects_documents_neither_count_nor_list`<br>`tests/modules/board/application/test_list_documents.py::test_another_projects_document_and_backup_are_untouched` | Acceptance and integration tiers. |
| `test_document_uniqueness_is_per_project:672` | covered | `tests/acceptance/test_documents.py::test_doc_add_of_a_registered_path_or_stem_is_refused_and_stores_nothing_more`<br>`tests/modules/board/application/test_add_document.py::test_add_document[another project's path and stem do not count (brd test_project_scope.py:672)]`<br>`tests/modules/board/application/test_update_document.py::test_update_document[a stem another project holds (brd test_project_scope.py:680)]` | Acceptance and integration tiers. |
| `test_a_foreign_document_is_refused_and_untouched:707` | added | `tests/acceptance/test_documents.py::test_a_doc_command_on_another_projects_document_is_refused_and_writes_nothing`<br>`tests/acceptance/test_documents.py::test_a_document_of_another_project_is_shown_but_not_deleted` |  |
| `test_show_syncs_only_the_owning_projects_documents:717` | added | `tests/acceptance/test_documents.py::test_showing_another_projects_document_syncs_none_of_this_projects`<br>`tests/acceptance/test_documents.py::test_a_document_whose_root_is_gone_shows_missing_from_another_project`<br>`tests/acceptance/test_documents.py::test_showing_a_card_syncs_the_documents_of_its_project` |  |
| `test_export_holds_only_the_projects_issues_and_documents:731` | covered | `tests/acceptance/test_export.py::test_export_holds_only_the_current_projects_from_its_root_or_a_subfolder`<br>`tests/acceptance/test_export.py::test_export_syncs_the_current_projects_documents_and_not_another_projects` |  |
| `test_import_checks_document_uniqueness_per_project:742` | covered | `tests/acceptance/test_import.py::test_format_1_document_paths_are_unique_per_project_only`<br>`tests/acceptance/test_import.py::test_a_snapshot_that_cannot_be_imported_is_refused_and_writes_nothing` |  |
| `test_resolve_stems_within_the_project_and_uuids_globally:787` | covered | `tests/acceptance/test_refs.py::test_a_stem_resolves_in_the_project_owning_the_text_brd_test_project_scope_py_808`<br>`tests/modules/board/application/test_add_card.py::test_add_card[an id resolves in any project (brd test_project_scope.py:790)]`<br>`tests/modules/board/application/test_add_card.py::test_add_card[a stem only another project has resolves to nothing (brd test_project_scope.py:808)]`<br>`tests/modules/board/adapters/test_db_document_repo.py::test_named_matches_the_stem_without_regard_to_ascii_case_in_one_project`<br>`tests/modules/board/application/logic/test_links.py::test_stem_of[the part after the last slash, an upper-case suffix (brd test_refs.py:28)]` | Acceptance, adapter, integration and unit tiers. |
| `test_reindex_resolves_stems_against_the_owning_project:796` | covered | `tests/acceptance/test_refs.py::test_a_stem_resolves_in_the_project_owning_the_text_brd_test_project_scope_py_808`<br>`tests/modules/board/application/test_add_card.py::test_add_card[an id resolves in any project (brd test_project_scope.py:790)]` | Acceptance and integration tiers. |
| `test_a_stem_only_another_project_has_stays_unresolved:808` | added | `tests/acceptance/test_refs.py::test_a_comment_naming_a_stem_only_another_project_has_stays_unresolved` |  |
| `test_reindex_mentions_rescans_only_the_projects_texts:816` | covered | `tests/modules/board/application/test_add_document.py::test_adding_a_document_reindexes_it_and_the_texts_mentioning_its_stem`<br>`tests/modules/board/adapters/test_db_ref_repo.py::test_mentioning_finds_each_card_issue_and_commented_entity_of_its_project_once` | Integration and adapter tiers. |
| `test_adding_or_renaming_a_document_rescans_only_its_project:833` | added | `tests/acceptance/test_refs.py::test_renaming_a_document_links_this_projects_texts_and_not_another_projects`<br>`tests/modules/board/application/test_add_document.py::test_adding_a_document_reindexes_it_and_the_texts_mentioning_its_stem[another project's text naming the stem is not rescanned (brd test_project_scope.py:820)]` | Acceptance and integration tiers. |
| `test_pretty_renders_stem_links_against_the_owning_project:848` | added | `tests/acceptance/test_refs.py::test_pretty_show_renders_a_stem_by_the_owning_projects_document_brd_test_project_scope_py_850` | `comment list` of another project's card is refused, so the comment is read in `show`. |
| `test_ref_remove_checks_only_the_source:859` | covered | `tests/acceptance/test_refs.py::test_another_projects_source_is_refused_its_targets_accepted`<br>`tests/modules/board/application/test_remove_ref.py::test_remove_ref[a foreign target is removed (brd test_project_scope.py:866)]`<br>`tests/modules/board/application/test_remove_ref.py::test_a_refused_remove_of_a_foreign_source_keeps_its_row` | Acceptance and integration tiers. |
| `test_a_ref_can_target_another_projects_entity:871` | covered | `tests/acceptance/test_refs.py::test_another_projects_source_is_refused_its_targets_accepted`<br>`tests/modules/board/application/test_add_ref.py::test_add_ref[a foreign document target (brd test_project_scope.py:870)]` | Acceptance and integration tiers. |
| `test_ref_add_still_refuses_a_missing_target_and_itself:883` | covered | `tests/acceptance/test_refs.py::test_an_unknown_source_is_no_entity_before_any_other_check`<br>`tests/acceptance/test_refs.py::test_a_self_reference_is_refused_and_nothing_is_stored`<br>`tests/modules/board/application/test_add_ref.py::test_a_refused_add_leaves_the_references_as_they_were[an unknown target (brd test_project_scope.py:885)]` | Acceptance and integration tiers. |
| `test_open_issue_refs_may_target_another_project:892` | covered | `tests/acceptance/test_issues.py::test_issue_open_may_reference_another_projects_card` |  |
| `test_open_issue_with_a_missing_ref_writes_nothing:897` | covered | `tests/acceptance/test_issues.py::test_issue_open_with_a_good_and_a_bad_ref_writes_nothing`<br>`tests/modules/board/application/test_open_issue.py::test_a_refused_ref_writes_no_issue_and_no_reference` | Acceptance and integration tiers. |
| `test_tag_counts_cover_only_the_projects_entities:904` | covered | `tests/modules/board/adapters/test_db_tag_repo.py::test_counts_cover_only_the_projects_entities_ascending_by_tag` | Adapter tier. |
| `test_show_lists_a_foreign_documents_tags:915` | covered | `tests/acceptance/test_documents.py::test_another_projects_document_shows_its_tags_and_never_lists_here` |  |
| `test_comment_delete_refuses_a_comment_on_a_foreign_entity:920` | covered | `tests/acceptance/test_comments.py::test_comment_delete_of_another_projects_comment_is_refused_and_deletes_nothing` |  |
| `test_comment_delete_removes_an_own_comment:930` | covered | `tests/acceptance/test_comments.py::test_comment_delete_answers_the_comment_and_it_is_gone` |  |
| `test_show_lists_comments_of_a_foreign_card_and_issue:936` | covered | `tests/acceptance/test_comments.py::test_show_of_another_projects_entities_carries_their_comments`<br>`tests/modules/board/application/test_show_card.py::test_show_card[another project's issue shows its comments]` | Acceptance and integration tiers. |
| `test_export_holds_only_the_projects_comments_tags_and_refs:950` | covered | `tests/acceptance/test_export.py::test_export_holds_only_the_current_projects_from_its_root_or_a_subfolder`<br>`tests/modules/board/adapters/test_db_comment_repo.py::test_in_project_answers_the_projects_comments_oldest_first_then_in_the_order_stored`<br>`tests/modules/board/adapters/test_db_tag_repo.py::test_in_project_answers_every_tag_row_of_the_projects_entities_by_entity_then_tag`<br>`tests/modules/board/adapters/test_db_ref_repo.py::test_explicit_from_answers_the_explicit_rows_whose_source_the_project_owns_by_source_then_target` | The orders are proved in the adapter tier. |
| `test_export_of_a_project_without_comments_tags_or_refs_is_empty:981` | covered | `tests/acceptance/test_export.py::test_an_empty_project_exports_its_record_and_six_empty_lists`<br>`tests/modules/board/adapters/test_db_comment_repo.py::test_in_project_of_a_project_without_comments_or_of_an_unknown_id_is_empty` | Acceptance and adapter tiers. |
| `test_export_keeps_a_ref_to_another_projects_entity:988` | covered | `tests/acceptance/test_export.py::test_blockers_and_refs_to_another_or_a_forgotten_project_are_kept_by_their_source_only` |  |

## test_cli_leak_guard.py (2)

| brd test | Verdict | unlit test | Note |
|---|---|---|---|
| `test_nothing_from_the_other_project_leaks:162` | added | `tests/acceptance/test_leak_guard.py::test_nothing_from_the_other_project_leaks` | One row per guarded command; each row runs both sides, root and `sub/deeper`, JSON and `--pretty`. |
| `test_a_foreign_id_reveals_no_foreign_content:189` | added | `tests/acceptance/test_leak_guard.py::test_a_foreign_id_reveals_no_foreign_content` | One row per foreign id; each row runs both sides, JSON and `--pretty`. |

## Totals

- `test_cli.py`: 96 rows; 77 covered, 19 added, 0 not ported.
- `test_cli_app.py`: 14 rows; 7 covered, 5 added, 2 not ported.
- `test_cli_docs.py`: 10 rows; 8 covered, 2 added, 0 not ported.
- `test_cli_issues.py`: 9 rows; 8 covered, 1 added, 0 not ported.
- `test_cli_social.py`: 9 rows; 8 covered, 1 added, 0 not ported.
- `test_project_scope.py`: 66 rows; 50 covered, 15 added, 1 not ported.
- `test_cli_leak_guard.py`: 2 rows; 0 covered, 2 added, 0 not ported.
- Overall: 206 rows; 158 covered, 45 added, 3 not ported.
````

- [ ] **Step 3: Record the differences Tasks 2-7 fixed**

For every fix Task 2 Step 8 (or the same step of Tasks 4-7) made, add one line under **Differences fixed by this sweep**,
after the root command's line, in this form:

```markdown
- <what it is>: `brd` <does what>; `unlit` <did what>. <what it does now>: `<path::test that pins it>`.
```

and add the lower-tier test of the fix to the row's `unlit test` cell. A deliberate difference a test met goes into the
row's note instead (`... (deliberate).`). If no task fixed anything, the section keeps its one line.

- [ ] **Step 4: Confirm every row, file by file**

For each of the seven sections, in order, and for each row in it: open `brd`'s test at the line given
(`sed -n '<line>,/^def /p' /home/mtts/Code/brd/tests/<file>`), list its assertions, open each `unlit` test the row cites
(`grep -n "def <name>" -A40 <path>`), and tick off each assertion against them, minding the spec's verdict rules (B1):

- `covered` holds only if tests that existed at `9bafdd1` prove **every** assertion, modulo the deliberate differences.
- `added` holds if the cell names every test, old and new, that together prove every assertion.
- `not ported` holds only for the three legacy rows (`test_commands_migrate_a_v0_board:19`,
  `test_open_project_closes_connection_when_migration_fails:195`, `test_migrate_project_requires_the_project:40`).
- A cover in a lower tier (unit, integration, adapter, rendering) names the tier in the note.

When an assertion is proved by no cited test: find a test that proves it (`grep -rn` in `tests/`) and add it to the cell;
if none does, write the missing test in the acceptance file of the command group, in that file's style (its own `_data`,
`_error`, `_project` helpers, a `pytest.param(..., id=...)` row when a table of the same shape exists), run it, fix any
difference as Task 2 Step 8 says, set the row to `added` and name the new test. Then recount that section's verdicts for
**Totals**.

Work the sections in this order, one sub-step each, and do not start the next before the current one is confirmed:

- [ ] 4a. `test_cli.py` (96 rows)
- [ ] 4b. `test_cli_app.py` (14 rows)
- [ ] 4c. `test_cli_docs.py` (10 rows)
- [ ] 4d. `test_cli_issues.py` (9 rows)
- [ ] 4e. `test_cli_social.py` (9 rows)
- [ ] 4f. `test_project_scope.py` (66 rows)
- [ ] 4g. `test_cli_leak_guard.py` (2 rows)

- [ ] **Step 5: Check that every cited test exists**

Run:

```bash
uv run pytest --collect-only -q | grep '::' > /tmp/unlit-collected.txt
python3 - <<'PY'
import re
collected = set(open("/tmp/unlit-collected.txt").read().split("\n"))
functions = {item.split("[")[0] for item in collected}
page = open("docs/project/board-parity.md", encoding="utf-8").read()
cited = re.findall(r"`(tests/[^`]+?::[^`]+?)`", page)
missing = [item for item in cited if (item not in collected if "[" in item else item not in functions)]
print(len(cited), "cited", missing)
PY
```

Expected: a count of several hundred and `[]`. A name in the list is a typo or a test renamed by a fix: correct the page.

- [ ] **Step 6: Check the rows and the totals**

Run:

```bash
python3 - <<'PY'
import re
page = open("docs/project/board-parity.md", encoding="utf-8").read()
for section in re.split(r"\n## ", page)[1:]:
    head = section.splitlines()[0]
    match = re.match(r"(test_\w+\.py) \((\d+)\)", head)
    if not match:
        continue
    rows = re.findall(r"^\| `(test_\w+):(\d+)` \| (covered|added|not ported) \|", section, re.M)
    brd = open(f"/home/mtts/Code/brd/tests/{match.group(1)}").read().splitlines()
    defs = [(m.group(1), str(number + 1)) for number, line in enumerate(brd) if (m := re.match(r"def (test_\w+)", line))]
    counts = {verdict: sum(1 for row in rows if row[2] == verdict) for verdict in ("covered", "added", "not ported")}
    print(match.group(1), len(rows) == int(match.group(2)) == len(defs), [(n, l) for n, l, _ in rows] == defs, counts)
PY
```

Expected: each of the seven lines prints `True True` and its counts, and the counts equal the section's line under
**Totals**; the overall line is the sum (206 rows). At planning time: `test_cli.py` 77/19/0, `test_cli_app.py` 7/5/2,
`test_cli_docs.py` 8/2/0, `test_cli_issues.py` 8/1/0, `test_cli_social.py` 8/1/0, `test_project_scope.py` 50/15/1,
`test_cli_leak_guard.py` 0/2/0, overall 158/45/3 (covered/added/not ported). Update **Totals** if Step 4 changed a verdict.

- [ ] **Step 7: Run the three gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass.

- [ ] **Step 8: Commit**

```bash
git add docs/project/board-parity.md
git commit -m "docs: board parity with brd: all 206 CLI test functions of brd b2635ed mapped to unlit's tests"
```

(Add any test file Step 4 changed to `git add`, and say what it added in the commit message.)

---

## Self-review

**Spec coverage.**
- B1 (the page, its layout, verdicts, totals, lower-tier cover, existing citations): Task 8, Steps 2-6.
- B2 (root named `unlit`, scripts keep `argv[0]`, `--version`/description/epilog unchanged): Task 1; `--version` stays
  pinned by `tests/acceptance/test_app.py::test_the_version_flag_answers_through_the_built_app`, the description and epilog
  by `tests/cli/test_root.py`.
- B3 (each missing scenario a test; each difference fixed in its ring with its lower-tier test; stop on profile or
  dependency): Task 2 Step 8, applied by Tasks 3-7 and Task 8 Step 4; recorded by Task 8 Step 3.
- B4 #1: Task 1. #2-#7: Task 2 Steps 1-6. #8-#10: Task 3 Steps 1-3. #11: Task 4. The `test_load_confirm_contract:123` note:
  Task 8's page row.
- B5 (the leak guard: board per row through commands, self-check, leak definition, 17 + 5 rows with the cited ids,
  failing-combination lists, time budget): Task 4.
- B6 (the error paths): `ProjectNotFoundError` with its message, Task 3 Step 1; `CardNotFoundError` for `next --parent`,
  `tree`, `comment list` (Task 4) and `block --by` a forgotten id (Task 2 Step 6); `DocumentNotFoundError` for `tag list`
  (Task 4); `EntityNotFoundError` for `ref add` (Task 2 Step 6).
- The gaps found beyond B4 (spec: "this list is a floor"): Tasks 5, 6 and 7.

**Placeholder scan.** Every code step holds the code; the page is given whole. The only open-ended steps are Task 2 Step 8
and Task 8 Steps 3-4, which the spec makes conditional on what a test exposes; each says exactly what to do and where.

**Type and name consistency.** Every name in a **Produces** block is the name defined in its task's code, and every name the
page cites was checked against `pytest --collect-only` with Tasks 1-7 applied. Helpers are used only in the file that
defines them (`_cards` and `_sql` in `test_cards.py`, `_query` and `_error` in `test_projects.py`, `_store` and `_card` in
`test_import.py`, `_doc` and `_entry` in `test_refs.py`, `_backup` and `_write` in `test_documents.py`).

**Review Focus.** Five lines, each with its test in the task that owns the code (Tasks 1, 2 and 3).
<!-- task-pipeline: validated -->
