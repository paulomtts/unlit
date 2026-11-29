# 02.3.7 cli: `--pretty` and `--human` for the card commands — spec

Card `e18a73da`, story 3 (Cards) of phase 02, seventh subtask. Built on 02.3.6 (`8715d131`, present at `e1d06a0`).
Parent design: `docs/superpowers/specs/2026-11-28-phase-02-board-design.md` (cited as *design*, by line). Earlier
specs: `docs/superpowers/specs/02-3-1-board-add-and-5e6157c3.md` (*02.3.1*), `02-3-4-board-block-71e66cc2.md`
(*02.3.4*), `02-3-5-board-tree-45a1e213.md` (*02.3.5*), `02-3-6-board-next-8715d131.md` (*02.3.6*), by line.
Inventory: `docs/superpowers/specs/2026-11-28-brd-inventory.md` (*inventory*). Source ported: `/home/mtts/Code/brd` at
`b2635ed`, read-only (cited as `brd:<file>:<line>`).

## Intent

The eight card commands that still answer only JSON gain `brd`'s text rendering:

- **`--pretty`**, and **`--human`** as its other name, on `add`, `show`, `list`, `update`, `delete`, `block`,
  `unblock` and `next`. With the flag a command prints `brd`'s text instead of the JSON envelope, for its answer and for
  every refusal (`Error (Type): message`). `tree` has had it since 02.3.5 and is unchanged.
- The flag changes only what is printed: the command sent to the controller, the exit code and what is written are the
  same with or without it.
- Not: the `profile` commands, whose `--pretty` keeps meaning indented JSON (design l. 197-199, "Calls to review" 1);
  the rendering of links, comments, issues and documents (stories 4-5); the README (story 7).

This is a CLI-only change: everything the text needs is already in `CardDetail` and `Blocker`
(`unlit/modules/board/domain/published.py:20-45`).

## Inherited constraints

| Constraint | Source |
|---|---|
| "The same output" includes the same `--pretty` text; ids and timestamps compared by shape | design l. 20-22 |
| `--pretty` and `--human` both give `brd`'s text rendering, glyphs included; errors included; exit 0 or 1 | design l. 153-156 |
| `--pretty` on `profile` commands stays indented JSON; both meanings stay this phase | design l. 197-199 |
| The wording of `--pretty` output where `brd`'s tests do not pin it is the builder's; here it is `brd`'s source | design l. 212 |
| Rewrite into the rings, not a copy; `brd`'s tests ported as scenarios; oddities ported as they are and listed | design l. 32-35, 48, 81 |
| `show` is global; a foreign id is refused with the owner's name; edges to something forgotten read "not-found" | design l. 138-141 |
| Board failures through `refuse`, successes through `render` | 02.3.1 l. 119-121 |
| `render(data, pretty=True)` prints `str(data)`, an empty list as one empty line; `refuse(..., pretty=True)` prints `Error (type): message` and exits 1 | `unlit/cli/terminal.py:20-38` |
| Pretty text through `typer.echo`, not `print` (differs only for ANSI codes in non-tty output; accepted, not tested) | 02.3.5 l. 318-320 |
| The refusal helpers already take `pretty` with a default of `False`; 02.3.7 passes it from every command | 02.3.5 l. 321-322 |
| `--pretty`/`--human` for `next` and its errors is this card's | 02.3.6 l. 9-10, 284-286 |
| The three gates pass with this subtask alone; it is a vertical slice | design l. 67-71; card |
| No `#` comments in `unlit/` or `tests/`; docstrings state a contract only; no new runtime dependency | design l. 65-66, 72-73; card |
| Commands: rendering and acceptance tests; `brd`'s CLI tests are the list of acceptance scenarios | design l. 165-167 |
| A `brd` scenario with no place here is listed as not ported, with the reason | design l. 168-169 |
| No loosening, no baseline, no edit of `tests/architecture/test_rules.py` or the profile | design l. 57-59; `AGENTS.md` |
| Do not push, do not run `uv tool install`, do not touch `~/.local` | card |

## Behaviour ported from `brd`

`brd:src/brd/cli/cards.py:11-210`, `brd:src/brd/cli/_app.py:59-108` (`pretty_option`, `fail`, `run`),
`brd:src/brd/output.py:32-49` (`_render_pretty`, `print_result`), `brd:src/brd/pretty.py:33-112` (`_blocker`,
`render_detail`, `_list_line`, `render_list`).

`brd`'s `run` prints a command's own renderer's text when it has one, else `output._render_pretty` of the envelope.
`show`, `list`, `next` and `tree` have renderers; `add`, `update`, `delete`, `block`, `unblock` do not.

### The flag

On each of the eight commands: `--pretty` / `--human`, a boolean flag, default off, help `Human-readable output.` (the
existing `_Pretty`, `unlit/cli/commands/board.py:66`). It may come before or after the positional argument and the
other options. Typer usage errors (a missing argument, an unknown option) stay exit 2, unwrapped, with or without it.

### What each command prints with the flag

Every line below is followed by one newline (the `echo`). Text is printed as stored: no escaping, no wrapping.

**`add`, `update`, `block`, `unblock`** — the card detail as Python's `str` of the same dict the JSON shows
(`brd:output.py:42`): single quotes, `None`, `False`, `True`, lists in brackets, keys in the JSON order (`id`, `kind`,
`title`, `description`, `status`, `parent_id`, `created_at`, `updated_at`, `blocked_by`, `blockers`, `children`,
`comments`, `refs`, `referenced_by`), each `blockers` entry as `{'id': ..., 'kind': ..., 'project': {'id': ...,
'name': ...} or None, 'title': ..., 'status': ..., 'released': ...}`. One line, as `str` gives it (a description's
newline appears as `\n` inside the quotes; a title holding `'` is quoted with `"`, by `repr`).

**`delete`** — `{'deleted': ['<id>', ...]}`, the same ids in the same order as the JSON.

**`list`, `next`** — one line per card, `{id}  [{status}]  {title}` (two spaces around the bracket; `status` the
derived status), in the JSON's order (`brd:pretty.py:102-112`). No blockers, no description, no children. No card: one
empty line.

**`show`** of a card (`brd:pretty.py:60-99`, the card branch), lines joined by `\n`:

1. `{title}  [{status}]  ({id})` — the derived status.
2. Only when the card has blockers: `blocked by: ` and one entry per blocker, joined by `, `, in the order of
   `blockers` (as the JSON's).
3. Only when the description is neither `None` nor `""`: an empty line, then the description as stored (several lines
   if it holds newlines; whitespace kept).

Nothing else: no project, parent, children, timestamps, `refs`, `referenced by` or comments line (the last three have
nothing to show until stories 4-5).

A blocker's entry (`brd:pretty.py:33-42`), the first rule that applies:

| blocker | entry |
|---|---|
| not found (`kind is None`) | `not-found {id}` |
| owned by a project other than the shown card's owner, compared by id (`blocker.project.id != detail.owner.id`) | `{project name}: {title}` |
| an issue of the card's owner | `[[{title}]] (issue, {status})` |
| a card or a document of the card's owner | `[[{title}]] (card)` |

"The card's owner" is `CardDetail.owner`, not the working directory's project: `show` of another project's card treats
that project as local (`brd:test_cli.py:1031-1045`). Two projects with the same name are told apart by id
(`brd:test_cli.py:1048-1062`). A local document reading `(card)` is `brd`'s oddity, ported as is (Decisions).

### Refusals with the flag

Every refusal of the eight commands, `ProjectNotFoundError` included, prints one line `Error ({type}): {message}` and
exits 1, with the same `type` and `message` as its JSON envelope today. Nothing else is printed. The full list:

| command | refusals (type: message) |
|---|---|
| all eight | `ProjectNotFoundError`: ``no registered project at or above {start}; run `unlit init` there`` |
| `add` | `CardNotFoundError`: `no card with id {X}` (parent), the foreign message (parent); `CardNotFoundError`: `no card or issue with id {X}` (blocker); `InvalidBlockerError`: `a {kind} can't block a card; only cards and issues can` |
| `show` | `CardNotFoundError`: `no card, issue, or document with id {X}` |
| `update` | `CardNotFoundError`: `no card with id {X}`, the foreign message; `InvalidStatusError`: `status cannot be set to 'blocked' directly; it is derived`; `InvalidStatusError`: `invalid card status {X!r}; use one of todo, in_progress, done, merged, canceled, archived`; `CycleError`: `setting {child}'s parent to {parent} would create a cycle` |
| `delete` | `CardNotFoundError`: `no card, issue, or document with id {X}`, the foreign message; `CardHasChildrenError`: `card {X} has children; use --cascade to delete them too` |
| `block` | `CardNotFoundError`: `no card with id {X}`, the foreign message, `no card or issue with id {X}`; `InvalidBlockerError` as `add`; `CycleError`: `blocking {X} on {Y} would create a cycle` |
| `unblock` | `CardNotFoundError`: `no card with id {X}`, the foreign message |
| `list` | only the project error |
| `next` | `CardNotFoundError`: `no card with id {X}`, the foreign message |

The foreign message: `no card with id {X} in this project; it belongs to project {owner name} ({owner id})`.

### Without the flag

Every command prints exactly what it prints today. An exception from the store propagates uncaught in both modes
(02.3.1 l. 378).

## Required outcome

Run `uv run xarch where <path>` before creating a file. Names are the spec's; the planner may refine them within
`docs/project/architecture.md` §8.8.

### CLI — `unlit/cli/commands/board.py` (the only source file that changes)

- `add`, `show`, `list_cards`, `update`, `delete`, `block`, `unblock`, `next_cards` each gain `pretty: bool = _Pretty`
  as their last parameter, and pass `pretty=pretty` to `render` and to every refusal.
- Success:
  - `add`, `update`, `block`, `unblock`: `render(_detail(detail), pretty=pretty)`.
  - `delete`: `render({"deleted": list(card_ids)}, pretty=pretty)`.
  - `list_cards`, `next_cards`: `render(_lines(details) if pretty else [_detail(d) for d in details], pretty=pretty)`,
    where `_lines(details: Sequence[CardDetail]) -> str` joins `f"{d.card.id}  [{d.status}]  {d.card.title}"` with
    `\n` (`render` of a non-empty list would print its `repr`, so the text is built here, as `_drawn` is for `tree`).
  - `show`: `render(_described(detail) if pretty else {**_detail(detail), "project": owner}, pretty=pretty)`, where
    `_described(detail: CardDetail) -> str` builds the header, the `blocked by:` line and the description as above,
    and `_entry(blocker: Blocker, owner: Owner) -> str` builds one blocker's entry (`_blocker` is taken by the JSON
    builder).
- Refusals: `_unknown` and `_unfit` gain `*, pretty: bool = False` like `_outside`, `_missing`, `_foreign`; every
  call site passes `pretty=pretty`, the inline `refuse` calls of `show`, `update`, `delete` and `block` included.
- `register`, the commands' docstrings and the other options' help are unchanged. `tree` is unchanged.

### No other change

No change to `unlit/cli/terminal.py`, the board module (domain, contract, application, ports, adapters, fakes),
`bootstrap/`, `cli/dependencies.py`, the `profile` commands, the schema, migrations or the profile.

## Tests

Tables use `pytest.mark.parametrize(..., [pytest.param(..., id="...")])`; `brd` origins go in ids, never in `#`
comments; no branches in a test body. Each table that covers the flag runs once with `--pretty` and once with
`--human` (a `flag` parametrize, as `test_tree_pretty`, `tests/cli/commands/test_board.py:494-506`).

**rendering — `tests/cli/commands/test_board.py`** (extended). Reason: what each `Result` shows under the flag, with
`Mock(spec=BoardController)`; output only, never an exit code (`docs/project/testing.md` §3.3, l. 71-74, 212; 02.3.1 l. 321-325).
Uses the existing `C`, `C2`, `AWAY`, `OWNED`, `GONE`, `HELD`, `DETAIL`, `NOT_ABOVE`, `FOREIGN`, `UNFIT`, `_d`,
`_board`, `_plain`; adds an owner `HOME = Owner(<uuid4>, "home")` and the blockers it needs.

- *Detail as Python text* (table, rows × both flags): `add`→`Added(_d(C))`, `update X`→`Updated(_d(C))`,
  `block X --by Y`→`Blocked(HELD)`, `unblock X --by Y`→`Unblocked(_d(C))`; output `str(expected dict) + "\n"`, the
  expected dict written out (`DETAIL`, `BLOCKED`), and for `HELD` the line holds `'project': {'id': '<AWAY id>',
  'name': 'away'}` and `'project': None` (`brd:test_output.py:62-66`, the non-card payload).
- *Delete*: `delete X` → `Deleted(("a", "b"))` prints `{'deleted': ['a', 'b']}\n`.
- *Lines* (table × both flags): `list` and `next` with two details (`_d(C)`, `HELD`) print
  `f"{C.id}  [todo]  My card\n{C.id}  [blocked]  My card\n"` (`brd:test_output.py:46-54`, `test_pretty.py:46`); with
  `Listed(())` / `Ready(())` print `"\n"`; never `blocked by` (`brd:test_cli.py:1165-1166`).
- *Show* (table × both flags), each `Shown(CardDetail(...))` with owner `HOME` unless said:
  - no blockers, description `None`: `f"My card  [todo]  ({C.id})\n"`;
  - description `""`: the header line only;
  - description `"line one\nline two"`: header, empty line, `line one`, `line two`;
  - one local card blocker (owner `HOME`, blocker project `HOME`): `blocked by: [[Blocker]] (card)`
    (`brd:test_pretty.py:51-54`);
  - a local issue blocker, status `open`: `blocked by: [[Grammar ambiguity]] (issue, open)` (`brd:test_pretty.py:17-20`);
  - a local document blocker: `blocked by: [[Notes]] (card)` (the oddity);
  - a foreign card, a foreign issue, a foreign document: `blocked by: away: <title>` (`brd:test_cli.py:980-1017`);
  - a not-found blocker: `blocked by: not-found g1` (`brd:test_cli.py:1164`);
  - mixed, in order (local card, foreign card, not-found): `blocked by: [[A]] (card), away: B, not-found g1`
    (`brd:test_cli.py:1020-1028`);
  - the card owned by `AWAY` with an `AWAY` blocker and a `HOME` blocker: `blocked by: [[X]] (card), home: Y`
    (`brd:test_cli.py:1031-1045`);
  - a blocker in a project of the same name as the owner but another id: `blocked by: home: Twin`
    (`brd:test_cli.py:1048-1062`);
  - blockers and a description: header, `blocked by:` line, empty line, description.
- *Refusals* (table × both flags): one row per refusal of the table above, each printing
  `Error ({type}): {message}\n`: `Outside` on each of the eight commands; `add`: `Missing`, `Foreign`, `Unknown`,
  `Unfit`; `show`: `Missing`; `update`: `Missing`, `Foreign`, `Derived`, `Invalid("x")`, `Cyclic`; `delete`: `Missing`,
  `Foreign`, `Parental`; `block`: `Missing`, `Foreign`, `Unknown`, `Unfit`, `Looped`; `unblock`: `Missing`, `Foreign`;
  `next`: `Missing`, `Foreign` (`brd:test_output.py:38-43`).
- *Same command sent* (table): for `show X --pretty`, `update X --human --title T`, `next --pretty --limit 2 --parent
  P`, `list --human --status todo`, the controller receives the same command object as without the flag (assert on
  `board.<method>.call_args`, e.g. `ShowCard(tmp_path.resolve(), "X")`).
- *Non-ASCII*: `show --human` of a card titled `café → ✓` prints the title as is; `list --pretty` too.
- *Help*: each of the eight commands' `--help` shows `--pretty`, `--human`, `Human-readable output.` (`_plain`).
- *Removed*: the row `pytest.param(["next", "--pretty"], "No such option: --pretty", id="no pretty flag until 02.3.7")`
  of `test_next_with_a_usage_error_does_not_ask_the_controller` (`:582`); its other rows stay.
- Every existing JSON rendering test: unchanged and passing.

**acceptance — `tests/acceptance/test_cards.py`** (extended). Reason: the commands end to end through the real wiring
on a temporary store (design l. 89, 165-167); each test asserts the exit code, empty stderr and the full stdout through
`_shown` / `_refused` (`:797-805`), ids taken from the JSON answers.

- `add --title First --pretty`: stdout is `str` of a dict whose keys are `KEYS` in order (`ast.literal_eval` of the
  line equals the JSON detail of `show` minus `project`), not JSON (`json.loads` raises).
- `update X --status done --human`, `block X --by Y --pretty`, `unblock X --by Y --pretty`: the same check against
  the next JSON `show`.
- `delete X --pretty` → `{'deleted': ['X']}\n`; `delete P --cascade --human` → the ids in the JSON's order.
- `list --pretty` with `C` → `f"{C}  [todo]  C\n"` (`brd:test_pretty.py:43-46`); a new project → `"\n"`;
  a blocked card reads `[blocked]` and no `blocked by` appears (`brd:test_cli.py:1165-1166`).
- `next --pretty` and `next --human` with `First`: the id and `First` in the line, not JSON
  (`brd:test_cli.py:799-807`); a new project → `"\n"`.
- `show B --pretty`, `B` blocked by local card `A`: `blocked by: [[A]] (card)` among its lines
  (`brd:test_pretty.py:51-54`); header `B  [blocked]  ({B})`.
- `show` header and description: `add --title Parser --description "line one\nline two"` → `Parser  [todo]  ({id})`,
  empty line, the two lines (`brd:test_pretty.py:4-9`, its header part).
- a card blocked by an issue seeded by SQL (`_issue_by_sql`, open): `blocked by: [[An issue]] (issue, open)`
  (`brd:test_pretty.py:17-20`).
- a card blocked by a never-stored id (`_block_by_sql(..., NEVER)`): `blocked by: not-found {NEVER}`
  (`brd:test_cli.py:1164`).
- two projects `home` and `away` (as 02.3.4/02.3.5 set them up): `mine` blocked by an `away` card →
  `blocked by: away: <title>` (`brd:test_cli.py:980-983`); by an `away` issue and an `away` document seeded by SQL →
  `away: An issue`, `away: Notes` (`:997-1017`); `show` of the `away` card from `home`, blocked by an `away` card and a
  `home` card → `blocked by:` with `[[...]] (card)` for the `away` one and `home: ...` for the `home` one, in `blocked_by`
  order (`:1031-1045`).
- leak guard, pretty mode (`brd:test_cli_leak_guard.py:141-210`): from `home` and from `home/sub/deeper`, `list`,
  `list --status todo`, `list --parent <home story>`, `next`, `next --parent <home story>` and `show <home task>` with
  `--pretty` exit 0, hold a `home` title and neither an `away` id nor an `away` title; from `home`,
  `list --parent <away story> --pretty` → `"\n"`, exit 0; `next --parent <away story> --pretty` exits 1, starts with
  `Error (CardNotFoundError): `, and names no `away` content beyond the given id and the owner's name and id.
- refusals in pretty mode, exit 1, one line: `show nope --pretty` → `Error (CardNotFoundError): no card, issue, or
  document with id nope`; `update X --status blocked --human` → `Error (InvalidStatusError): status cannot be set to
  'blocked' directly; it is derived`; `delete P --pretty` of a parent → `Error (CardHasChildrenError): ...`;
  `block A --by A --pretty` → `Error (CycleError): ...`; `add --title T --parent nope --pretty` →
  `Error (CardNotFoundError): no card with id nope`; from a folder outside every project, `list --human` →
  `Error (ProjectNotFoundError): no registered project at or above <folder>; run `unlit init` there`.
- the flag changes nothing written: `add --title T --pretty` then `list` (JSON) holds `T` once.
- `show --pretty` with no id exits 2, stdout empty.

### Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all clean with this change alone.

## Decisions recorded

- **The text is built in `board.py`**, beside `_drawn`: `_lines`, `_described`, `_entry`. A new file under `cli/` would
  need a test of its own mirrored path and adds nothing.
- **A local document blocker reads `(card)`**, as `brd:pretty.py:42` (only `issue` is told apart). Ported as is; only
  seeded data has a local document blocker (`block` refuses a document). Listed as an oddity.
- **Descriptions are printed raw.** `brd` passes a shown description through `links.render` (`brd:pretty.py:6-11`,
  `brd:links.py:63-79`): `[[id]]` and `[[stem]]` become `[[title]]`, an unresolved link gains ` (unresolved)`. Links
  are story 5's (card: "Out of scope: rendering of links"); until then a description holding `[[...]]` differs from
  `brd`'s text. A description with no `[[` is the same. Known parity gap, listed for story 5.
- **`profile` commands keep `--pretty` as indented JSON** (design "Calls to review" 1).
- **Typer's echo, not `print`** (02.3.5 l. 318-320).

## Not ported, with the reason

- `brd:test_pretty.py:4-14`'s link, `refs:` and comment parts; `:23-35` (issue and document `show`); `:38-48`'s
  `doc list`, `issue list`, `comment list` lines: stories 4-5.
- `brd:test_output.py:56-59` (`[]` for a list item with no status): every card detail has a status; no command here
  can answer such an item.
- The leak-guard rows of issue, doc, tag, comment and export commands (`brd:test_cli_leak_guard.py:135-158,177-183`):
  their stories.
- `brd:test_output.py:9-36,68-81` (JSON envelope and tree text): already ported by 02.3.1 and 02.3.5.

## Out of scope

- Link rendering, `refs` / `referenced by` / comments lines, `show` and `delete` of issues and documents (stories 4-5);
  export's `--pretty` (story 6); the README's board section, which says "`--pretty` indents it" (`README.md:28`), and
  the help epilog (story 7).
- Any change to `tree`, `terminal.py`, the board module, `bootstrap/`, migrations, the schema, the profile,
  `tests/architecture/test_rules.py`, CI; `uv tool install`, `~/.local`, the `brd` repository.

## Review focus (inputs no row above pins, most likely first)

1. A title holding `'` or both quote kinds, in `add --pretty`: `repr`'s choice of quotes, the same as `brd` because both
   use `str` of the dict.
2. A description of only whitespace (`"  "`): shown (it is truthy), after an empty line.
3. `--pretty` placed between other options (`update X --pretty --title T`): same command sent, text answer.
4. `show --pretty` of a card whose blocker belongs to a forgotten project: `not-found {id}`, not the project's name.
5. `list --pretty --parent <away story>` from `home`: one empty line, exit 0, no `away` content.

## Flagged for the maintainer

- Descriptions in `show --pretty` are not link-rendered until story 5 (Decisions).
- A local document blocker reads `(card)` (`brd`'s oddity, ported).

## For the planner

One task, green alone (design l. 67-71): the flag on the eight commands, the three text helpers, the refusal helpers'
`pretty`, the rendering rows (and removing the `no pretty flag until 02.3.7` row), and the acceptance tests. If split,
each task must stay green: e.g. task 1 `add`/`update`/`block`/`unblock`/`delete` (Python text) and every refusal;
task 2 `list`/`next` lines; task 3 `show`'s text. Lines up to 140; no `#` comments; `xarch where` before any new file.


---

# 02.3.7 cli: `--pretty` and `--human` for the card commands — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `add`, `show`, `list`, `update`, `delete`, `block`, `unblock` and `next` gain `--pretty` / `--human`, which print
`brd`'s text instead of the JSON envelope, for answers and refusals alike, with nothing else changed.

**Architecture:** A CLI-only change in `unlit/cli/commands/board.py`. Each command gains `pretty: bool = _Pretty` as its
last parameter and passes it to `render` and every refusal. `render(..., pretty=True)` (`unlit/cli/terminal.py:20-28`,
unchanged) already prints `str(data)`, so the dict answers (`add`, `update`, `block`, `unblock`, `delete`) need nothing
more. `list`/`next` and `show` build their text in three new private helpers beside `_drawn`: `_lines`, `_described`,
`_entry`.

**Tech Stack:** Python 3.13, Typer (`typer.testing.CliRunner`), pytest, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/02-3-7-cli-pretty-and-e18a73da.md` (it is also the first half of this file).

## Global Constraints

- The only source file that changes is `unlit/cli/commands/board.py`. No change to `unlit/cli/terminal.py`, the board
  module, `bootstrap/`, `cli/dependencies.py`, the `profile` commands, the schema, migrations or the profile.
- `tree` is unchanged; `register`, the commands' docstrings and the other options' help are unchanged.
- The flag: `--pretty` / `--human`, default off, help `Human-readable output.` — the existing `_Pretty`
  (`unlit/cli/commands/board.py:66`). Never define a second option object.
- The flag changes only what is printed: the command sent to the controller, the exit code and what is written are the
  same with or without it. Typer usage errors stay exit 2, unwrapped.
- Pretty text goes through `render`/`refuse` (which use `typer.echo`), never `print`.
- No `#` comments in `unlit/` or `tests/`; docstrings state a contract only; no new runtime dependency.
- Lines up to 140 characters (`ruff.toml`).
- Tables use `pytest.mark.parametrize("a, b", [pytest.param(..., id="...")])`; `brd` origins go in ids, never in `#`
  comments; no `if`/`for` branches in a test body. Each table that covers the flag runs with `--pretty` and `--human`.
- Do not edit `tests/architecture/test_rules.py` or the profile; no skip, no xfail; do not push, do not run
  `uv tool install`, do not touch `~/.local`.
- Gates, each task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all clean.

## Review Focus

1. A title holding `'` or both quote kinds under `add --pretty`: `repr` picks the quotes, as `brd`'s `str` of the dict
   does → Task 1, rendering row `add of a title holding both quotes, as repr gives it` and acceptance
   `test_pretty_add_of_a_title_holding_both_quotes_reads_back_as_given`.
2. A description of only whitespace (`"  "`): shown after an empty line, since it is truthy → Task 3, rendering row
   `a description of only spaces is shown`.
3. `--pretty` placed between other options (`update X --pretty --title T --clear-parent`): same command sent, text
   answer → Task 1, `test_the_flag_sends_the_same_command` rows.
4. `show --pretty` of a card whose blocker belongs to a forgotten project: `not-found {id}`, not the project's name →
   Task 3, acceptance `test_pretty_show_of_a_blocker_whose_project_is_forgotten_reads_not_found`.
5. `list --pretty --parent <away story>` from `home`: one empty line, exit 0, no `away` content → Task 2, acceptance
   `test_pretty_list_and_next_under_a_parent_of_another_project`.

## File map

| File | Change | Responsibility |
|---|---|---|
| `unlit/cli/commands/board.py` | modify | the flag on eight commands; `_unknown`/`_unfit` take `pretty`; new `_lines`, `_described`, `_entry` |
| `tests/cli/commands/test_board.py` | modify | rendering tier: what each `Result` prints under the flag (`Mock(spec=BoardController)`) |
| `tests/acceptance/test_cards.py` | modify | acceptance tier: the commands end to end on a temporary store |

`uv run xarch where tests/cli/commands/test_board.py` says: rendering tier, mirrors `cli/`, "never an exit code". No
new file is created, so no other `xarch where` is needed.

Facts about the existing test files the tasks rely on:

- `tests/cli/commands/test_board.py` already defines `C`, `C2`, `AWAY`, `KEYS`, `DETAIL`, `NOT_ABOVE`, `INVALID`,
  `FOREIGN`, `UNFIT`, `OWNED`, `GONE`, `HELD`, `ENTRIES`, `BLOCKED`, `_error`, `_plain`, `_board`, `_d`, and imports
  `json`, `re`, `replace`, `Path`, `Mock`, `pytest` and every contract name used below (`AddCard`, `Added`, `BlockCard`,
  `Blocked`, `Blocker`, `Card`, `CardDetail`, `Cyclic`, `DeleteCard`, `Deleted`, `Derived`, `Foreign`, `Invalid`,
  `ListCards`, `Listed`, `Looped`, `Missing`, `NextCards`, `Outside`, `Owner`, `Parental`, `Ready`, `ShowCard`, `Shown`,
  `UnblockCard`, `Unblocked`, `Unfit`, `Unknown`, `UpdateCard`, `Updated`). It already has a helper named `_shown`
  (line 172): do not reuse that name.
- `tests/acceptance/test_cards.py` already defines `KEYS`, `_data`, `_error`, `_sql`, `_project`, `NEVER`,
  `_block_by_sql`, `_issue_by_sql` (issue id `91919191-…`, title `An issue`), `_document_by_sql` (document id
  `d0d0d0d0-…`, title `Notes`), the `home` fixture (cwd = `tmp_path / "home"`, returns the `init` JSON data with `id`
  and `name == "home"`), and at the end of the file `_shown(result)` (asserts exit 0, empty stderr, returns stdout) and
  `_refused(result)` (asserts exit 1, empty stderr, returns stdout). All new acceptance code is appended at the end of
  the file, after those helpers.

---

## Task 1: the flag on `add`, `update`, `delete`, `block`, `unblock` — Python text and every refusal

**Files:**
- Modify: `unlit/cli/commands/board.py:73-94` (`add`), `:117-194` (`update`, `delete`, `block`, `unblock`),
  `:238-243` (`_unknown`, `_unfit`)
- Test: `tests/cli/commands/test_board.py` (append), `tests/acceptance/test_cards.py` (append, plus `import ast`)

**Interfaces:**
- Consumes: `_Pretty` (`board.py:66`); `render(data, *, pretty)` and `refuse(type, message, *, pretty)` from
  `unlit/cli/terminal.py`; `_outside`, `_missing`, `_foreign`, which already take `*, pretty: bool = False`.
- Produces: `add(..., pretty: bool = _Pretty)`, `update(..., pretty: bool = _Pretty)`,
  `delete(ctx, entity_id, cascade, pretty: bool = _Pretty)`, `block(ctx, card_id, by, pretty: bool = _Pretty)`,
  `unblock(ctx, card_id, by, pretty: bool = _Pretty)`; `_unknown(blocker_id: str, *, pretty: bool = False) -> NoReturn`,
  `_unfit(kind: str, *, pretty: bool = False) -> NoReturn`. In the tests: `FLAGS`, `QUOTED`, and the tables
  `test_a_pretty_refusal_is_one_error_line`, `test_the_flag_sends_the_same_command`,
  `test_every_card_command_help_explains_its_flag` that Tasks 2 and 3 add rows to; in the acceptance file `_python`.

- [ ] **Step 1: Write the failing rendering tests**

Append to the end of `tests/cli/commands/test_board.py`:

```python


FLAGS = ["--pretty", "--human"]
QUOTED = {**DETAIL, "title": "it's \"quoted\""}


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("args, method, result, shown", [
    pytest.param(["add", "--title", "t"], "add", Added(_d(C)), str(DETAIL) + "\n", id="add (brd output.py:42)"),
    pytest.param(["add", "--title", "t"], "add", Added(_d(replace(C, title="it's \"quoted\""))), str(QUOTED) + "\n",
                 id="add of a title holding both quotes, as repr gives it"),
    pytest.param(["update", "X"], "update", Updated(_d(C)), str(DETAIL) + "\n", id="update"),
    pytest.param(["block", "X", "--by", "Y"], "block", Blocked(HELD), str(BLOCKED) + "\n", id="block, with its blockers"),
    pytest.param(["unblock", "X", "--by", "Y"], "unblock", Unblocked(_d(C)), str(DETAIL) + "\n", id="unblock"),
    pytest.param(["delete", "X"], "delete", Deleted(("a", "b")), "{'deleted': ['a', 'b']}\n", id="delete, the ids in order"),
])
def test_a_pretty_answer_is_the_python_text_of_its_data(client, flag, args, method, result, shown):
    assert client(board=_board(**{method: lambda cmd: result}))([*args, flag]).output == shown


def test_a_pretty_blocker_entry_shows_its_project_or_none(client):
    shown = client(board=_board(block=lambda cmd: Blocked(HELD)))(["block", "X", "--by", "Y", "--pretty"]).output
    assert (f"'project': {{'id': '{AWAY.id}', 'name': 'away'}}" in shown, "'project': None" in shown) == (
        True, True)


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("args, method, result, shown", [
    pytest.param(["add", "--title", "T"], "add", Outside("/r/x"), f"Error (ProjectNotFoundError): {NOT_ABOVE}\n",
                 id="add outside every project (brd test_output.py:38)"),
    pytest.param(["add", "--title", "T"], "add", Missing("nope"), "Error (CardNotFoundError): no card with id nope\n",
                 id="add of an unknown parent"),
    pytest.param(["add", "--title", "T"], "add", Foreign("f1", AWAY), f"Error (CardNotFoundError): {FOREIGN}\n",
                 id="add of a parent of another project"),
    pytest.param(["add", "--title", "T"], "add", Unknown("nope"), "Error (CardNotFoundError): no card or issue with id nope\n",
                 id="add of an unknown blocker"),
    pytest.param(["add", "--title", "T"], "add", Unfit("document"), f"Error (InvalidBlockerError): {UNFIT}\n",
                 id="add blocked by a document"),
    pytest.param(["update", "X"], "update", Outside("/r/x"), f"Error (ProjectNotFoundError): {NOT_ABOVE}\n",
                 id="update outside every project"),
    pytest.param(["update", "X"], "update", Missing("nope"), "Error (CardNotFoundError): no card with id nope\n",
                 id="update of an unknown card"),
    pytest.param(["update", "X"], "update", Foreign("f1", AWAY), f"Error (CardNotFoundError): {FOREIGN}\n",
                 id="update of a card of another project"),
    pytest.param(["update", "X"], "update", Derived(),
                 "Error (InvalidStatusError): status cannot be set to 'blocked' directly; it is derived\n", id="update to blocked"),
    pytest.param(["update", "X"], "update", Invalid("x"), f"Error (InvalidStatusError): {INVALID.format(repr('x'))}\n",
                 id="update to an unknown status"),
    pytest.param(["update", "X"], "update", Cyclic("a", "b"), "Error (CycleError): setting a's parent to b would create a cycle\n",
                 id="update closing a loop"),
    pytest.param(["delete", "X"], "delete", Outside("/r/x"), f"Error (ProjectNotFoundError): {NOT_ABOVE}\n",
                 id="delete outside every project"),
    pytest.param(["delete", "X"], "delete", Missing("nope"),
                 "Error (CardNotFoundError): no card, issue, or document with id nope\n", id="delete of an unknown id"),
    pytest.param(["delete", "X"], "delete", Foreign("f1", AWAY), f"Error (CardNotFoundError): {FOREIGN}\n",
                 id="delete of a card of another project"),
    pytest.param(["delete", "X"], "delete", Parental("p"),
                 "Error (CardHasChildrenError): card p has children; use --cascade to delete them too\n",
                 id="delete of a card with children"),
    pytest.param(["block", "X", "--by", "Y"], "block", Outside("/r/x"), f"Error (ProjectNotFoundError): {NOT_ABOVE}\n",
                 id="block outside every project"),
    pytest.param(["block", "X", "--by", "Y"], "block", Missing("x"), "Error (CardNotFoundError): no card with id x\n",
                 id="block of an unknown card"),
    pytest.param(["block", "X", "--by", "Y"], "block", Foreign("f1", AWAY), f"Error (CardNotFoundError): {FOREIGN}\n",
                 id="block of a card of another project"),
    pytest.param(["block", "X", "--by", "Y"], "block", Unknown("nope"),
                 "Error (CardNotFoundError): no card or issue with id nope\n", id="block by an unknown blocker"),
    pytest.param(["block", "X", "--by", "Y"], "block", Unfit("document"), f"Error (InvalidBlockerError): {UNFIT}\n",
                 id="block by a document"),
    pytest.param(["block", "X", "--by", "Y"], "block", Looped("a", "b"), "Error (CycleError): blocking a on b would create a cycle\n",
                 id="block closing a loop"),
    pytest.param(["unblock", "X", "--by", "Y"], "unblock", Outside("/r/x"), f"Error (ProjectNotFoundError): {NOT_ABOVE}\n",
                 id="unblock outside every project"),
    pytest.param(["unblock", "X", "--by", "Y"], "unblock", Missing("x"), "Error (CardNotFoundError): no card with id x\n",
                 id="unblock of an unknown card"),
    pytest.param(["unblock", "X", "--by", "Y"], "unblock", Foreign("f1", AWAY), f"Error (CardNotFoundError): {FOREIGN}\n",
                 id="unblock of a card of another project"),
])
def test_a_pretty_refusal_is_one_error_line(client, flag, args, method, result, shown):
    assert client(board=_board(**{method: lambda cmd: result}))([*args, flag]).output == shown


@pytest.mark.parametrize("args, method, answer, sent", [
    pytest.param(["update", "X", "--human", "--title", "T"], "update", Updated(_d(C)),
                 lambda cwd: UpdateCard(cwd, "X", "T", None, None, None, False), id="update, the flag between the id and an option"),
    pytest.param(["update", "X", "--pretty", "--title", "T", "--clear-parent"], "update", Updated(_d(C)),
                 lambda cwd: UpdateCard(cwd, "X", "T", None, None, None, True), id="update, the flag between two options"),
    pytest.param(["add", "--pretty", "--title", "T", "--blocked-by", "b"], "add", Added(_d(C)),
                 lambda cwd: AddCard(cwd, "T", None, None, ("b",)), id="add, the flag first"),
    pytest.param(["delete", "--pretty", "X", "--cascade"], "delete", Deleted(("X",)),
                 lambda cwd: DeleteCard(cwd, "X", True), id="delete, the flag before the id"),
    pytest.param(["block", "X", "--human", "--by", "Y"], "block", Blocked(_d(C)),
                 lambda cwd: BlockCard(cwd, "X", "Y"), id="block"),
    pytest.param(["unblock", "X", "--by", "Y", "--pretty"], "unblock", Unblocked(_d(C)),
                 lambda cwd: UnblockCard(cwd, "X", "Y"), id="unblock, the flag last"),
])
def test_the_flag_sends_the_same_command(client, tmp_path: Path, monkeypatch, args, method, answer, sent):
    monkeypatch.chdir(tmp_path)
    board = _board(**{method: Mock(return_value=answer)})
    client(board=board)(args)
    assert getattr(board, method).call_args.args == (sent(tmp_path.resolve()),)


@pytest.mark.parametrize("command", ["add", "update", "delete", "block", "unblock"])
def test_every_card_command_help_explains_its_flag(client, command):
    shown = _plain(client()([command, "--help"]).output)
    assert [text in shown for text in ("--pretty", "--human", "Human-readable output.")] == [True] * 3
```

- [ ] **Step 2: Run them to verify they fail**

Run: `timeout 300 uv run pytest -q tests/cli/commands/test_board.py -k "pretty or flag"`
Expected: FAIL — the new tests fail (the output is Typer's `No such option: --pretty` usage text, the mock's
`call_args` is `None`, the help lacks `--pretty`); `test_tree_pretty` and the other tree tests still pass.

- [ ] **Step 3: Implement the flag on the five commands**

In `unlit/cli/commands/board.py`, replace `add` (lines 73-93) with:

```python
def add(
    ctx: typer.Context,
    title: str = _Title,
    description: str | None = _Description,
    parent: str | None = _Parent,
    blocked_by: list[str] = _BlockedBy,
    pretty: bool = _Pretty,
) -> None:
    """Create a card."""
    match board_controller(ctx).add(AddCard(Path.cwd().resolve(), title, description, parent, tuple(blocked_by))):
        case Added(detail):
            render(_detail(detail), pretty=pretty)
        case Outside(start):
            _outside(start, pretty=pretty)
        case Missing(card_id):
            _missing(card_id, pretty=pretty)
        case Foreign(card_id, owner):
            _foreign(card_id, owner, pretty=pretty)
        case Unknown(blocker_id):
            _unknown(blocker_id, pretty=pretty)
        case Unfit(kind):
            _unfit(kind, pretty=pretty)
```

Replace `update`, `delete`, `block` and `unblock` (lines 117-193, from `def update(` up to the blank lines before
`def tree(`) with:

```python
def update(
    ctx: typer.Context,
    card_id: str = _CardId,
    title: str | None = _NewTitle,
    description: str | None = _NewDescription,
    status: str | None = _NewStatus,
    parent: str | None = _NewParent,
    clear_parent: bool = _ClearParent,
    pretty: bool = _Pretty,
) -> None:
    """Edit a card's fields."""
    cmd = UpdateCard(Path.cwd().resolve(), card_id, title, description, status, parent, clear_parent)
    match board_controller(ctx).update(cmd):
        case Updated(detail):
            render(_detail(detail), pretty=pretty)
        case Outside(start):
            _outside(start, pretty=pretty)
        case Missing(missing_id):
            _missing(missing_id, pretty=pretty)
        case Foreign(foreign_id, owner):
            _foreign(foreign_id, owner, pretty=pretty)
        case Derived():
            refuse("InvalidStatusError", "status cannot be set to 'blocked' directly; it is derived", pretty=pretty)
        case Invalid(invalid):
            refuse(
                "InvalidStatusError",
                f"invalid card status {invalid!r}; use one of todo, in_progress, done, merged, canceled, archived",
                pretty=pretty,
            )
        case Cyclic(child_id, parent_id):
            refuse("CycleError", f"setting {child_id}'s parent to {parent_id} would create a cycle", pretty=pretty)


def delete(ctx: typer.Context, entity_id: str = _DeletedId, cascade: bool = _Cascade, pretty: bool = _Pretty) -> None:
    """Delete a card, issue, or document (a document's source file is kept)."""
    match board_controller(ctx).delete(DeleteCard(Path.cwd().resolve(), entity_id, cascade)):
        case Deleted(card_ids):
            render({"deleted": list(card_ids)}, pretty=pretty)
        case Outside(start):
            _outside(start, pretty=pretty)
        case Missing(missing_id):
            refuse("CardNotFoundError", f"no card, issue, or document with id {missing_id}", pretty=pretty)
        case Foreign(foreign_id, owner):
            _foreign(foreign_id, owner, pretty=pretty)
        case Parental(parent_id):
            refuse("CardHasChildrenError", f"card {parent_id} has children; use --cascade to delete them too", pretty=pretty)


def block(ctx: typer.Context, card_id: str = _BlockedId, by: str = _By, pretty: bool = _Pretty) -> None:
    """Mark a card as blocked by another card or an open issue."""
    match board_controller(ctx).block(BlockCard(Path.cwd().resolve(), card_id, by)):
        case Blocked(detail):
            render(_detail(detail), pretty=pretty)
        case Outside(start):
            _outside(start, pretty=pretty)
        case Missing(missing_id):
            _missing(missing_id, pretty=pretty)
        case Foreign(foreign_id, owner):
            _foreign(foreign_id, owner, pretty=pretty)
        case Unknown(blocker_id):
            _unknown(blocker_id, pretty=pretty)
        case Unfit(kind):
            _unfit(kind, pretty=pretty)
        case Looped(blocked_id, blocker_id):
            refuse("CycleError", f"blocking {blocked_id} on {blocker_id} would create a cycle", pretty=pretty)


def unblock(ctx: typer.Context, card_id: str = _UnblockedId, by: str = _UnblockBy, pretty: bool = _Pretty) -> None:
    """Remove a blocked-by relationship."""
    match board_controller(ctx).unblock(UnblockCard(Path.cwd().resolve(), card_id, by)):
        case Unblocked(detail):
            render(_detail(detail), pretty=pretty)
        case Outside(start):
            _outside(start, pretty=pretty)
        case Missing(missing_id):
            _missing(missing_id, pretty=pretty)
        case Foreign(foreign_id, owner):
            _foreign(foreign_id, owner, pretty=pretty)
```

Replace `_unknown` and `_unfit` (lines 238-243) with:

```python
def _unknown(blocker_id: str, *, pretty: bool = False) -> NoReturn:
    refuse("CardNotFoundError", f"no card or issue with id {blocker_id}", pretty=pretty)


def _unfit(kind: str, *, pretty: bool = False) -> NoReturn:
    refuse("InvalidBlockerError", f"a {kind} can't block a card; only cards and issues can", pretty=pretty)
```

- [ ] **Step 4: Run the rendering tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/cli/commands/test_board.py`
Expected: PASS, every test (the existing JSON tests unchanged and passing).

- [ ] **Step 5: Write the acceptance tests**

At the top of `tests/acceptance/test_cards.py`, change the first import lines from

```python
import json
import sqlite3
```

to

```python
import ast
import json
import sqlite3
```

Append to the end of `tests/acceptance/test_cards.py`:

```python


def _python(result) -> dict:
    stdout = _shown(result)
    assert stdout.count("\n") == 1
    with pytest.raises(json.JSONDecodeError):
        json.loads(stdout)
    return ast.literal_eval(stdout)


@pytest.mark.parametrize("flag", ["--pretty", "--human"])
def test_pretty_add_prints_the_detail_as_python_text_not_json(client, home, flag):
    card = _python(client(["add", "--title", "First", flag]))
    assert (list(card), {**card, "project": {"id": home["id"], "name": "home"}}) == (KEYS, _data(client(["show", card["id"]])))


def test_pretty_add_of_a_title_holding_both_quotes_reads_back_as_given(client, home):
    title = 'it\'s "quoted"'
    assert _python(client(["add", "--title", title, "--pretty"]))["title"] == title


def test_pretty_update_block_and_unblock_print_the_detail_as_python_text(client, home):
    card = _data(client(["add", "--title", "A"]))["id"]
    blocker = _data(client(["add", "--title", "B"]))["id"]
    project = {"id": home["id"], "name": "home"}
    updated = _python(client(["update", card, "--status", "done", "--human"]))
    assert {**updated, "project": project} == _data(client(["show", card]))
    blocked = _python(client(["block", card, "--by", blocker, "--pretty"]))
    assert ({**blocked, "project": project}, blocked["blocked_by"]) == (_data(client(["show", card])), [blocker])
    unblocked = _python(client(["unblock", card, "--by", blocker, "--pretty"]))
    assert ({**unblocked, "project": project}, unblocked["blocked_by"]) == (_data(client(["show", card])), [])


def test_pretty_delete_prints_the_deleted_ids_in_order(client, home):
    card = _data(client(["add", "--title", "A"]))["id"]
    parent = _data(client(["add", "--title", "P"]))["id"]
    child = _data(client(["add", "--title", "K", "--parent", parent]))["id"]
    assert _shown(client(["delete", card, "--pretty"])) == f"{{'deleted': ['{card}']}}\n"
    assert _shown(client(["delete", parent, "--cascade", "--human"])) == f"{{'deleted': ['{child}', '{parent}']}}\n"


def test_pretty_refusals_of_add_update_delete_and_block_are_one_error_line(client, home):
    card = _data(client(["add", "--title", "A"]))["id"]
    parent = _data(client(["add", "--title", "P"]))["id"]
    _data(client(["add", "--title", "K", "--parent", parent]))
    refusals = [_refused(client(args)) for args in (
        ["update", card, "--status", "blocked", "--human"],
        ["delete", parent, "--pretty"],
        ["block", card, "--by", card, "--pretty"],
        ["add", "--title", "T", "--parent", "nope", "--pretty"],
    )]
    assert refusals == [
        "Error (InvalidStatusError): status cannot be set to 'blocked' directly; it is derived\n",
        f"Error (CardHasChildrenError): card {parent} has children; use --cascade to delete them too\n",
        f"Error (CycleError): blocking {card} on {card} would create a cycle\n",
        "Error (CardNotFoundError): no card with id nope\n",
    ]


def test_pretty_add_outside_every_project_is_the_error_line(client, tmp_path: Path, monkeypatch, home):
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    monkeypatch.chdir(folder)
    message = f"no registered project at or above {folder.resolve()}; run `unlit init` there"
    assert _refused(client(["add", "--title", "T", "--pretty"])) == f"Error (ProjectNotFoundError): {message}\n"


def test_the_flag_changes_nothing_written(client, home):
    _python(client(["add", "--title", "T", "--pretty"]))
    assert [item["title"] for item in _data(client(["list"]))] == ["T"]
```

- [ ] **Step 6: Run the acceptance tests**

Run: `timeout 300 uv run pytest -q tests/acceptance/test_cards.py`
Expected: PASS, every test. (They pass at once because Step 3 already wired the flag; they are the end-to-end proof
of the same behaviour, and the rendering tests of Step 2 were the RED.)

- [ ] **Step 7: Run the gates**

Run: `timeout 300 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all tests pass; `All checks passed!`; `OK: no violations`.

- [ ] **Step 8: Commit**

```bash
git add unlit/cli/commands/board.py tests/cli/commands/test_board.py tests/acceptance/test_cards.py
git commit -m "feat: --pretty and --human on add, update, delete, block and unblock, the answer as Python text, refusals as Error (Type): message"
```

---

## Task 2: the flag on `list` and `next` — one line per card

**Files:**
- Modify: `unlit/cli/commands/board.py` (`list_cards`, `next_cards`; new `_lines` before `_blocker`)
- Test: `tests/cli/commands/test_board.py` (remove one row; add rows to Task 1's tables; append), 
  `tests/acceptance/test_cards.py` (append)

**Interfaces:**
- Consumes: from Task 1, the tables `test_a_pretty_refusal_is_one_error_line`, `test_the_flag_sends_the_same_command`,
  `test_every_card_command_help_explains_its_flag` and `FLAGS` in `test_board.py`; `_shown`, `_refused`, `_data`,
  `_project`, `_block_by_sql`, `NEVER` in the acceptance file.
- Produces: `list_cards(ctx, status, parent, pretty: bool = _Pretty)`, `next_cards(ctx, limit, parent,
  pretty: bool = _Pretty)`, `_lines(details: Sequence[CardDetail]) -> str`; in the acceptance file
  `_two_projects(client, tmp_path, monkeypatch) -> dict` with keys `story`, `task`, `away`, `far`, `far_child`, which
  Task 3 uses.

- [ ] **Step 1: Write the failing rendering tests**

In `tests/cli/commands/test_board.py`, in `test_next_with_a_usage_error_does_not_ask_the_controller`'s table, delete
this one row (its other two rows stay):

```python
    pytest.param(["next", "--pretty"], "No such option: --pretty", id="no pretty flag until 02.3.7"),
```

In the table of `test_a_pretty_refusal_is_one_error_line`, after the last row (`id="unblock of a card of another
project"`), add:

```python
    pytest.param(["list"], "list_cards", Outside("/r/x"), f"Error (ProjectNotFoundError): {NOT_ABOVE}\n",
                 id="list outside every project"),
    pytest.param(["next"], "next_cards", Outside("/r/x"), f"Error (ProjectNotFoundError): {NOT_ABOVE}\n",
                 id="next outside every project"),
    pytest.param(["next", "--parent", "x"], "next_cards", Missing("x"), "Error (CardNotFoundError): no card with id x\n",
                 id="next under an unknown parent"),
    pytest.param(["next", "--parent", "f1"], "next_cards", Foreign("f1", AWAY), f"Error (CardNotFoundError): {FOREIGN}\n",
                 id="next under a parent of another project"),
```

In the table of `test_the_flag_sends_the_same_command`, after the last row (`id="unblock, the flag last"`), add:

```python
    pytest.param(["list", "--human", "--status", "todo"], "list_cards", Listed(()),
                 lambda cwd: ListCards(cwd, "todo", None), id="list"),
    pytest.param(["next", "--pretty", "--limit", "2", "--parent", "P"], "next_cards", Ready(()),
                 lambda cwd: NextCards(cwd, 2, "P"), id="next"),
```

Change the parametrize line of `test_every_card_command_help_explains_its_flag` from

```python
@pytest.mark.parametrize("command", ["add", "update", "delete", "block", "unblock"])
```

to

```python
@pytest.mark.parametrize("command", ["add", "list", "update", "delete", "block", "unblock", "next"])
```

Append to the end of the file:

```python


LINES = f"{C.id}  [todo]  My card\n{C.id}  [blocked]  My card\n"


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("args, method, result, shown", [
    pytest.param(["list"], "list_cards", Listed((_d(C), HELD)), LINES, id="list, one line per card (brd test_output.py:46)"),
    pytest.param(["next"], "next_cards", Ready((_d(C), HELD)), LINES, id="next, one line per card (brd test_pretty.py:46)"),
    pytest.param(["list"], "list_cards", Listed(()), "\n", id="no card listed is one empty line"),
    pytest.param(["next"], "next_cards", Ready(()), "\n", id="no ready card is one empty line"),
    pytest.param(["list"], "list_cards", Listed((_d(replace(C, title="café → ✓")),)), f"{C.id}  [todo]  café → ✓\n",
                 id="a non-ascii title is printed as it is"),
])
def test_pretty_list_and_next_are_one_line_per_card(client, flag, args, method, result, shown):
    assert client(board=_board(**{method: lambda cmd: result}))([*args, flag]).output == shown


def test_pretty_list_never_shows_a_blocked_by_line(client):
    assert "blocked by" not in client(board=_board(list_cards=lambda cmd: Listed((HELD,))))(["list", "--pretty"]).output
```

- [ ] **Step 2: Run them to verify they fail**

Run: `timeout 300 uv run pytest -q tests/cli/commands/test_board.py -k "list or next or flag"`
Expected: FAIL — the new `list`/`next` rows fail with Typer's `No such option: --pretty` text; Task 1's rows still pass.

- [ ] **Step 3: Implement `_lines` and the flag on `list` and `next`**

In `unlit/cli/commands/board.py`, replace `list_cards` with:

```python
def list_cards(
    ctx: typer.Context,
    status: str | None = _StatusFilter,
    parent: str | None = _ParentFilter,
    pretty: bool = _Pretty,
) -> None:
    """List cards, optionally filtered."""
    match board_controller(ctx).list_cards(ListCards(Path.cwd().resolve(), status, parent)):
        case Listed(details):
            render(_lines(details) if pretty else [_detail(detail) for detail in details], pretty=pretty)
        case Outside(start):
            _outside(start, pretty=pretty)
```

Replace `next_cards` with:

```python
def next_cards(
    ctx: typer.Context,
    limit: int | None = _Limit,
    parent: str | None = _ReadyParent,
    pretty: bool = _Pretty,
) -> None:
    """List unblocked todo cards, oldest first."""
    match board_controller(ctx).next_cards(NextCards(Path.cwd().resolve(), limit, parent)):
        case Ready(details):
            render(_lines(details) if pretty else [_detail(detail) for detail in details], pretty=pretty)
        case Outside(start):
            _outside(start, pretty=pretty)
        case Missing(missing_id):
            _missing(missing_id, pretty=pretty)
        case Foreign(foreign_id, owner):
            _foreign(foreign_id, owner, pretty=pretty)
```

Insert, right before `def _blocker(blocker: Blocker)`:

```python
def _lines(details: Sequence[CardDetail]) -> str:
    return "\n".join(f"{detail.card.id}  [{detail.status}]  {detail.card.title}" for detail in details)


```

(No card: `_lines(())` is `""`, which `render` echoes as one empty line, as the spec asks.)

- [ ] **Step 4: Run the rendering tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/cli/commands/test_board.py`
Expected: PASS, every test.

- [ ] **Step 5: Write the acceptance tests**

Append to the end of `tests/acceptance/test_cards.py`:

```python


def test_pretty_list_is_one_line_per_card_and_never_a_blocked_by_line(client, settings, home):
    card = _data(client(["add", "--title", "C"]))["id"]
    assert _shown(client(["list", "--pretty"])) == f"{card}  [todo]  C\n"
    _block_by_sql(settings, card, NEVER)
    assert _shown(client(["list", "--human"])) == f"{card}  [blocked]  C\n"


def test_pretty_list_and_next_of_a_new_project_are_one_empty_line(client, home):
    assert (_shown(client(["list", "--pretty"])), _shown(client(["next", "--human"]))) == ("\n", "\n")


@pytest.mark.parametrize("flag", ["--pretty", "--human"])
def test_pretty_next_is_one_line_per_ready_card_and_not_json(client, home, flag):
    first = _data(client(["add", "--title", "First"]))["id"]
    stdout = _shown(client(["next", flag]))
    with pytest.raises(json.JSONDecodeError):
        json.loads(stdout)
    assert stdout == f"{first}  [todo]  First\n"


def _two_projects(client, tmp_path: Path, monkeypatch) -> dict:
    story = _data(client(["add", "--title", "Home story"]))["id"]
    task = _data(client(["add", "--title", "Home task", "--parent", story]))["id"]
    away = _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "AWAY-MARKER"]))["id"]
    far_child = _data(client(["add", "--title", "AWAY-MARKER child", "--parent", far]))["id"]
    return {"story": story, "task": task, "away": away["id"], "far": far, "far_child": far_child}


@pytest.mark.parametrize("where", [
    pytest.param(".", id="from the project's root (brd test_cli_leak_guard.py:141)"),
    pytest.param("sub/deeper", id="from a subfolder (brd test_cli_leak_guard.py:178)"),
])
def test_pretty_list_and_next_never_leak_another_projects_cards(client, tmp_path: Path, monkeypatch, home, where):
    ids = _two_projects(client, tmp_path, monkeypatch)
    folder = tmp_path / "home" / where
    folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(folder)
    runs = (["list"], ["list", "--status", "todo"], ["list", "--parent", ids["story"]], ["next"], ["next", "--parent", ids["story"]])
    outputs = [_shown(client([*args, "--pretty"])) for args in runs]
    assert [["Home task" in out, ids["far"] in out, ids["far_child"] in out, "AWAY-MARKER" in out] for out in outputs] == [
        [True, False, False, False]] * 5


def test_pretty_list_and_next_under_a_parent_of_another_project(client, tmp_path: Path, monkeypatch, home):
    ids = _two_projects(client, tmp_path, monkeypatch)
    monkeypatch.chdir(tmp_path / "home")
    message = f"no card with id {ids['far']} in this project; it belongs to project away ({ids['away']})"
    listed = _shown(client(["list", "--parent", ids["far"], "--pretty"]))
    refused = _refused(client(["next", "--parent", ids["far"], "--pretty"]))
    assert (listed, refused) == ("\n", f"Error (CardNotFoundError): {message}\n")


def test_pretty_list_outside_every_project_is_the_error_line(client, tmp_path: Path, monkeypatch, home):
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    monkeypatch.chdir(folder)
    message = f"no registered project at or above {folder.resolve()}; run `unlit init` there"
    assert _refused(client(["list", "--human"])) == f"Error (ProjectNotFoundError): {message}\n"
```

(`next --parent <away story>` refused: the exact full line is asserted, so it names nothing of `away` beyond the given
id and the owner's name and id.)

- [ ] **Step 6: Run the acceptance tests**

Run: `timeout 300 uv run pytest -q tests/acceptance/test_cards.py`
Expected: PASS, every test.

- [ ] **Step 7: Run the gates**

Run: `timeout 300 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all tests pass; `All checks passed!`; `OK: no violations`.

- [ ] **Step 8: Commit**

```bash
git add unlit/cli/commands/board.py tests/cli/commands/test_board.py tests/acceptance/test_cards.py
git commit -m "feat: --pretty and --human on list and next, one line per card as id [status] title, an empty answer as one empty line"
```

---

## Task 3: the flag on `show` — `brd`'s card text

**Files:**
- Modify: `unlit/cli/commands/board.py` (`show`; new `_described`, `_entry` after `_lines`)
- Test: `tests/cli/commands/test_board.py` (add rows to Task 1's tables; append), `tests/acceptance/test_cards.py` (append)

**Interfaces:**
- Consumes: from Task 1 `FLAGS` and the three shared tables; from Task 2 `_lines` (position only) and, in the acceptance
  file, `_two_projects(client, tmp_path, monkeypatch) -> dict` (keys `story`, `task`, `away`, `far`, `far_child`).
  Existing: `Blocker(id, kind, project, title, status, released)`, `CardDetail(card, children, owner, status, blockers)`,
  `Owner(id, name)` from `unlit/modules/board/domain/published.py`.
- Produces: `show(ctx, entity_id, pretty: bool = _Pretty)`, `_described(detail: CardDetail) -> str`,
  `_entry(blocker: Blocker, owner: Owner) -> str`.

- [ ] **Step 1: Write the failing rendering tests**

In `tests/cli/commands/test_board.py`, in the table of `test_a_pretty_refusal_is_one_error_line`, after the last row
(`id="next under a parent of another project"`), add:

```python
    pytest.param(["show", "X"], "show", Outside("/r/x"), f"Error (ProjectNotFoundError): {NOT_ABOVE}\n",
                 id="show outside every project"),
    pytest.param(["show", "nope"], "show", Missing("nope"),
                 "Error (CardNotFoundError): no card, issue, or document with id nope\n", id="show of an unknown id"),
```

In the table of `test_the_flag_sends_the_same_command`, after the last row (`id="next"`), add:

```python
    pytest.param(["show", "X", "--pretty"], "show", Shown(_d(C)), lambda cwd: ShowCard(cwd, "X"), id="show"),
```

Change the parametrize line of `test_every_card_command_help_explains_its_flag` to:

```python
@pytest.mark.parametrize("command", ["add", "show", "list", "update", "delete", "block", "unblock", "next"])
```

Append to the end of the file:

```python


HOME = Owner(id="a0a0a0a0-a0a0-4a0a-8a0a-a0a0a0a0a0a0", name="home")
TWIN_HOME = Owner(id="e0e0e0e0-e0e0-4e0e-8e0e-e0e0e0e0e0e0", name="home")
HEAD = f"My card  [todo]  ({C.id})"
HELD_HEAD = f"My card  [blocked]  ({C.id})"


def _card(*blockers: Blocker, owner: Owner = HOME, description: str | None = None, status: str = "blocked") -> Shown:
    return Shown(CardDetail(replace(C, description=description), (), owner, status, blockers))


def _b(blocker_id: str, kind: str, project: Owner, title: str, status: str | None = "todo") -> Blocker:
    return Blocker(blocker_id, kind, project, title, status, False)


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, shown", [
    pytest.param(_card(status="todo"), HEAD, id="no blockers and no description, the header alone"),
    pytest.param(_card(status="todo", description=""), HEAD, id="an empty description, the header alone"),
    pytest.param(_card(status="todo", description="line one\nline two"), f"{HEAD}\n\nline one\nline two",
                 id="a description after an empty line, its lines kept (brd test_pretty.py:4)"),
    pytest.param(_card(status="todo", description="  "), f"{HEAD}\n\n  ", id="a description of only spaces is shown"),
    pytest.param(_card(_b("b2", "card", HOME, "Blocker")), f"{HELD_HEAD}\nblocked by: [[Blocker]] (card)",
                 id="a local card blocker (brd test_pretty.py:51)"),
    pytest.param(_card(_b("i1", "issue", HOME, "Grammar ambiguity", "open")),
                 f"{HELD_HEAD}\nblocked by: [[Grammar ambiguity]] (issue, open)", id="a local issue blocker (brd test_pretty.py:17)"),
    pytest.param(_card(_b("n1", "document", HOME, "Notes", None), status="todo"), f"{HEAD}\nblocked by: [[Notes]] (card)",
                 id="a local document blocker reads card, brd's oddity"),
    pytest.param(_card(_b("b1", "card", AWAY, "Far card")), f"{HELD_HEAD}\nblocked by: away: Far card",
                 id="a foreign card blocker (brd test_cli.py:980)"),
    pytest.param(_card(_b("i2", "issue", AWAY, "Far issue", "open")), f"{HELD_HEAD}\nblocked by: away: Far issue",
                 id="a foreign issue blocker (brd test_cli.py:997)"),
    pytest.param(_card(_b("n2", "document", AWAY, "Far notes", None), status="todo"), f"{HEAD}\nblocked by: away: Far notes",
                 id="a foreign document blocker (brd test_cli.py:1008)"),
    pytest.param(_card(GONE), f"{HELD_HEAD}\nblocked by: not-found g1", id="a not-found blocker (brd test_cli.py:1164)"),
    pytest.param(_card(_b("a1", "card", HOME, "A"), _b("b3", "card", AWAY, "B"), GONE),
                 f"{HELD_HEAD}\nblocked by: [[A]] (card), away: B, not-found g1", id="mixed, in order (brd test_cli.py:1020)"),
    pytest.param(_card(_b("x1", "card", AWAY, "X"), _b("y1", "card", HOME, "Y"), owner=AWAY),
                 f"{HELD_HEAD}\nblocked by: [[X]] (card), home: Y", id="local is the card's owner (brd test_cli.py:1031)"),
    pytest.param(_card(_b("t1", "card", TWIN_HOME, "Twin")), f"{HELD_HEAD}\nblocked by: home: Twin",
                 id="a project of the same name is told apart by id (brd test_cli.py:1048)"),
    pytest.param(_card(_b("b2", "card", HOME, "Blocker"), description="Why."), f"{HELD_HEAD}\nblocked by: [[Blocker]] (card)\n\nWhy.",
                 id="blockers, then the description"),
    pytest.param(Shown(_d(replace(C, title="café → ✓"))), f"café → ✓  [todo]  ({C.id})", id="a non-ascii title is printed as it is"),
])
def test_pretty_show_is_brds_card_text(client, flag, result, shown):
    assert client(board=_board(show=lambda cmd: result))(["show", "X", flag]).output == shown + "\n"
```

- [ ] **Step 2: Run them to verify they fail**

Run: `timeout 300 uv run pytest -q tests/cli/commands/test_board.py -k "show or flag"`
Expected: FAIL — the new `show` rows fail with Typer's `No such option: --pretty` text; Tasks 1-2 rows still pass.

- [ ] **Step 3: Implement `_described`, `_entry` and the flag on `show`**

In `unlit/cli/commands/board.py`, replace `show` with:

```python
def show(ctx: typer.Context, entity_id: str = _EntityId, pretty: bool = _Pretty) -> None:
    """Show a card, issue, or document in full."""
    match board_controller(ctx).show(ShowCard(Path.cwd().resolve(), entity_id)):
        case Shown(detail):
            owner = {"id": detail.owner.id, "name": detail.owner.name}
            render(_described(detail) if pretty else {**_detail(detail), "project": owner}, pretty=pretty)
        case Outside(start):
            _outside(start, pretty=pretty)
        case Missing(card_id):
            refuse("CardNotFoundError", f"no card, issue, or document with id {card_id}", pretty=pretty)
```

Insert, right after `_lines` (and before `def _blocker(blocker: Blocker)`):

```python
def _described(detail: CardDetail) -> str:
    parts = [f"{detail.card.title}  [{detail.status}]  ({detail.card.id})"]
    if detail.blockers:
        parts.append("blocked by: " + ", ".join(_entry(blocker, detail.owner) for blocker in detail.blockers))
    if detail.card.description:
        parts += ["", detail.card.description]
    return "\n".join(parts)


def _entry(blocker: Blocker, owner: Owner) -> str:
    if blocker.kind is None or blocker.project is None:
        return f"not-found {blocker.id}"
    if blocker.project.id != owner.id:
        return f"{blocker.project.name}: {blocker.title}"
    if blocker.kind == "issue":
        return f"[[{blocker.title}]] (issue, {blocker.status})"
    return f"[[{blocker.title}]] (card)"


```

Notes: the first rule also catches `project is None` so the attribute access below it is type-safe; a found blocker
always carries its project (`Blocker`'s docstring, `published.py:27-31`), so the spec's "not found (`kind is None`)" rule
gives the same text. `if detail.card.description:` skips `None` and `""` and keeps `"  "`.

- [ ] **Step 4: Run the rendering tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/cli/commands/test_board.py`
Expected: PASS, every test.

- [ ] **Step 5: Write the acceptance tests**

Append to the end of `tests/acceptance/test_cards.py`:

```python


def test_pretty_show_of_a_card_blocked_by_a_local_card(client, home):
    first = _data(client(["add", "--title", "A"]))["id"]
    second = _data(client(["add", "--title", "B", "--blocked-by", first]))["id"]
    assert _shown(client(["show", second, "--pretty"])) == f"B  [blocked]  ({second})\nblocked by: [[A]] (card)\n"


def test_pretty_show_prints_the_description_after_an_empty_line(client, home):
    card = _data(client(["add", "--title", "Parser", "--description", "line one\nline two"]))["id"]
    assert _shown(client(["show", card, "--human"])) == f"Parser  [todo]  ({card})\n\nline one\nline two\n"


@pytest.mark.parametrize("blocker, entry", [
    pytest.param(lambda settings, home: _issue_by_sql(settings, home["id"], "open"), lambda blocker: "[[An issue]] (issue, open)",
                 id="a local open issue (brd test_pretty.py:17)"),
    pytest.param(lambda settings, home: NEVER, lambda blocker: f"not-found {blocker}", id="an id never stored (brd test_cli.py:1164)"),
])
def test_pretty_show_names_each_kind_of_blocker(client, settings, home, blocker, entry):
    card = _data(client(["add", "--title", "Mine"]))["id"]
    blocker_id = blocker(settings, home)
    _block_by_sql(settings, card, blocker_id)
    assert _shown(client(["show", card, "--pretty"])) == f"Mine  [blocked]  ({card})\nblocked by: {entry(blocker_id)}\n"


def test_pretty_show_names_the_project_of_a_foreign_blocker(client, settings, tmp_path: Path, monkeypatch, home):
    mine = _data(client(["add", "--title", "Mine"]))["id"]
    other = _data(client(["add", "--title", "Other"]))["id"]
    away = _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "Far"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    _data(client(["block", mine, "--by", far]))
    _block_by_sql(settings, other, _issue_by_sql(settings, away["id"], "open"), _document_by_sql(settings, away["id"]))
    shown = (_shown(client(["show", mine, "--pretty"])), _shown(client(["show", other, "--pretty"])))
    assert shown == (f"Mine  [blocked]  ({mine})\nblocked by: away: Far\n",
                     f"Other  [blocked]  ({other})\nblocked by: away: An issue, away: Notes\n")


def test_pretty_show_of_another_projects_card_treats_that_project_as_local(client, tmp_path: Path, monkeypatch, home):
    mine = _data(client(["add", "--title", "Y"]))["id"]
    _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "X"]))["id"]
    held = _data(client(["add", "--title", "Held"]))["id"]
    _data(client(["block", held, "--by", far]))
    _data(client(["block", held, "--by", mine]))
    monkeypatch.chdir(tmp_path / "home")
    entries = {far: "[[X]] (card)", mine: "home: Y"}
    line = ", ".join(entries[blocker] for blocker in _data(client(["show", held]))["blocked_by"])
    assert _shown(client(["show", held, "--pretty"])) == f"Held  [blocked]  ({held})\nblocked by: {line}\n"


def test_pretty_show_of_a_blocker_whose_project_is_forgotten_reads_not_found(client, settings, tmp_path: Path, monkeypatch, home):
    mine = _data(client(["add", "--title", "Mine"]))["id"]
    away = _project(client, tmp_path / "away", monkeypatch)
    theirs = _data(client(["add", "--title", "Theirs"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    _block_by_sql(settings, mine, theirs)
    _data(client(["forget", "--project", away["id"]]))
    assert _shown(client(["show", mine, "--pretty"])) == f"Mine  [blocked]  ({mine})\nblocked by: not-found {theirs}\n"


@pytest.mark.parametrize("where", [
    pytest.param(".", id="from the project's root (brd test_cli_leak_guard.py:141)"),
    pytest.param("sub/deeper", id="from a subfolder (brd test_cli_leak_guard.py:178)"),
])
def test_pretty_show_of_a_home_card_never_leaks_another_projects_cards(client, tmp_path: Path, monkeypatch, home, where):
    ids = _two_projects(client, tmp_path, monkeypatch)
    folder = tmp_path / "home" / where
    folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(folder)
    assert _shown(client(["show", ids["task"], "--pretty"])) == f"Home task  [todo]  ({ids['task']})\n"


def test_pretty_show_of_an_unknown_id_is_the_error_line(client, home):
    assert _refused(client(["show", "nope", "--pretty"])) == "Error (CardNotFoundError): no card, issue, or document with id nope\n"


def test_pretty_show_without_an_id_is_a_usage_error(client, home):
    result = client(["show", "--pretty"])
    assert (result.exit_code, result.stdout) == (2, "")
```

Why the shapes: the issue id (`91919191-…`) sorts before the document id (`d0d0d0d0-…`), and blockers are ascending by
id, so `away: An issue, away: Notes` is a fixed order. In the owner test the two blocker ids are random uuid4s, so the
expected order is read from the JSON `show`'s `blocked_by`.

- [ ] **Step 6: Run the acceptance tests**

Run: `timeout 300 uv run pytest -q tests/acceptance/test_cards.py`
Expected: PASS, every test.

- [ ] **Step 7: Run the gates and check nothing outside the plan changed**

Run: `timeout 300 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all tests pass (about 1189); `All checks passed!`; `OK: no violations`.

Run: `git diff --stat e1d06a0 -- unlit/ | cat` and `grep -n "pretty=False" unlit/cli/commands/board.py`
(`e1d06a0` is the commit this subtask starts from; `main` does not hold the earlier subtasks, so never diff against it.)
Expected: only `unlit/cli/commands/board.py` under `unlit/`; the `grep` prints nothing and exits 1 (the only `False`
left is the `pretty: bool = False` default of the five refusal helpers).

- [ ] **Step 8: Commit**

```bash
git add unlit/cli/commands/board.py tests/cli/commands/test_board.py tests/acceptance/test_cards.py
git commit -m "feat: unlit show --pretty and --human, brd's card text: header, blocked by line with each blocker local or by project, description"
```

---

## Self-review against the spec

- **Coverage.** Flag on the eight commands: T1 (5), T2 (2), T3 (1). Python text of `add`/`update`/`block`/`unblock`
  and `delete`: T1. `list`/`next` lines, empty line: T2. `show` header, `blocked by:` with the four entry rules, owner
  by id, description raw: T3. Every refusal of the spec's table, rendering: T1 (`add`, `update`, `delete`, `block`,
  `unblock` incl. `Outside`), T2 (`list`, `next`), T3 (`show`). Same command sent: T1-T3 rows. Non-ASCII: T2 (`list`),
  T3 (`show`). Help: T1-T3 rows. Removed row `no pretty flag until 02.3.7`: T2 Step 1. Acceptance bullets: T1 (add,
  update/block/unblock, delete, refusals of update/delete/block/add, nothing written), T2 (list, next, leak guard,
  away parent, `list --human` outside), T3 (show local card, description, issue, never-stored, foreign card/issue/
  document, owner as local, forgotten project, leak guard for `show`, `show nope`, `show --pretty` without id → 2).
  `tree` unchanged; `terminal.py` unchanged.
- **Deviation, recorded.** `_entry`'s first rule reads `kind is None or project is None` rather than `kind is None`;
  it gives the same text for every blocker the board module builds and keeps the next line type-safe.
- **Placeholders.** None; every step has its code or exact command.
- **Types.** `_lines(details: Sequence[CardDetail]) -> str`, `_described(detail: CardDetail) -> str`,
  `_entry(blocker: Blocker, owner: Owner) -> str`, `_unknown`/`_unfit(..., *, pretty: bool = False)` are used with
  those names in every task. `_two_projects` keys (`story`, `task`, `away`, `far`, `far_child`) match between T2 and
  T3.
- **Review Focus.** Each of the five lines names its test and task above.
- **Verified.** The whole plan's code was run on a scratch copy of `e1d06a0`: 1189 passed, `ruff check` and
  `xarch check --strict` clean.
<!-- task-pipeline: validated -->
