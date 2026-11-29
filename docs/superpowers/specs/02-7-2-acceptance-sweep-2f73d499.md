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
