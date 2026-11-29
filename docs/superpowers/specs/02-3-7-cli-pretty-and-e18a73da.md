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
