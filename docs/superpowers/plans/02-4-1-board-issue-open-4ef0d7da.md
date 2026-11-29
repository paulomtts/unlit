# 02.4.1 board: `issue open`, `issue list`, `issue update` — spec

Card `4ef0d7da`, story 4 (Issues and comments) of phase 02, first subtask. Built on story 3 (cards, present at
`91f9cae`). Parent design: `docs/superpowers/specs/2026-11-28-phase-02-board-design.md` (cited as *design*, by line).
Earlier specs, by line: `02-3-1-board-add-and-5e6157c3.md` (*02.3.1*), `02-3-3-board-delete-a-fc610988.md`
(*02.3.3*), `02-3-4-board-block-71e66cc2.md` (*02.3.4*), `02-3-7-cli-pretty-and-e18a73da.md` (*02.3.7*). Source
ported: `/home/mtts/Code/brd` at `b2635ed`, read-only (cited as `brd:<file>:<line>`).

## Intent

The first issue commands, on the `board` module, with both renderings:

- **`unlit issue open --title T [--body B] [--blocks CARD_ID ...]`** opens an issue owned by the current project. Each
  `--blocks` id must be a card of **any** project; the issue blocks each of them while it is open.
- **`unlit issue list [--status open|closed]`** lists the current project's issues, oldest first.
- **`unlit issue update ISSUE_ID [--title T] [--body B]`** edits an issue of the current project.
- **`unlit show ID`** and **`unlit delete ID`** now answer for an issue id as `brd` does.
- Every command answers one JSON line, or with `--pretty`/`--human` `brd`'s text.

Out of scope (card): `--ref`, `issue close`, `issue reopen`. Also out of scope, decided here (see Decisions): links in
an issue body (no reindexing into `refs`, no link rendering in `show --pretty`), comments on issues, documents.

## Inherited constraints

| Constraint | Source |
|---|---|
| Rewrite into the rings, not a copy; `brd`'s tests ported as scenarios | design l. 32-35, 81 |
| Board behaviour is not changed; oddities are ported as they are and listed | design l. 48 |
| Same JSON envelope, field names, `error.type`, exit codes, `--pretty` text; ids and timestamps compared by shape | design l. 17-22 |
| One JSON line on stdout, errors included; `error.type` is `brd`'s class name; exit 0 or 1; `--pretty` and `--human` both give `brd`'s text | design l. 153-157 |
| Board commands top level, `issue` a group: `unlit issue open` | design l. 108-110 |
| Ids are full uuid4 strings matched exactly; no prefix matching | design l. 132 |
| A command acts on the current project; a foreign id is refused with the owner's name; blocker targets may be in another project; `show` is global | design l. 138-141 |
| A `todo` card reads `blocked` while a blocker is an open issue | design l. 127-131 |
| The clock and new ids through the kernel ports; the working directory read in `cli/` and passed in | design l. 120-121 |
| No SQL outside `adapters/` and `platform/`; clock, ids, environment not read outside `bootstrap/` and `platform/` | design l. 60-61 |
| Schema unchanged (the `issues` table exists in `v0001`), `BEGIN IMMEDIATE` for writes that must not interleave | design l. 113-115; `unlit/platform/sql/tables/issues.py` |
| No loosening, no baseline, no edit of `tests/architecture/test_rules.py` or the profile | design l. 57-59; `AGENTS.md` |
| The three gates pass with this subtask alone; it is a vertical slice | design l. 67-71; card |
| No `#` comments in `unlit/` or `tests/`; docstrings state a contract only; no new runtime dependency | design l. 65-66, 72-73; card |
| Use case: one Given/When/Then table over the controller with fakes, a row per `Result` variant; adapters on a real SQLite file; commands: rendering and acceptance | design l. 159-167 |
| A `brd` scenario with no place here is listed as not ported, with the reason | design l. 168-169 |
| Board failures through `refuse`, successes through `render`, `pretty` passed through | 02.3.7; `unlit/cli/terminal.py:20-38` |
| Links and their reindexing are story 5; descriptions are printed raw until then | design l. 148-149, 184-185, 192-193; 02.3.7 l. 255-264 |
| Do not push, do not run `uv tool install`, do not touch `~/.local` | card |

## Behaviour ported from `brd`

Sources: `brd:src/brd/issues.py:17-151`, `brd:src/brd/cli/issues.py:1-60`, `brd:src/brd/views.py:41-54,80-98`,
`brd:src/brd/cli/cards.py:113-141`, `brd:src/brd/entities.py:41-56,89-92`, `brd:src/brd/core.py:160-165`,
`brd:src/brd/pretty.py:58-112`, `brd:src/brd/cli/_app.py:86-108`.

### The issue detail (JSON)

Every command that answers an issue answers this object, keys in exactly this order (`brd:views.py:41-54`):

```
{"id", "kind": "issue", "title", "body", "status", "close_reason", "blocks", "created_at", "updated_at",
 "comments": [], "refs": [], "referenced_by": []}
```

- `body` is `null` when not given; `status` is `open` or `closed`; `close_reason` is `null` or one of `resolved`,
  `wontfix`, `duplicate` as stored.
- `blocks` is the list of `card_id` of every `blocked_by` row whose `blocks_on_id` is the issue, from any project,
  ascending by card id (`brd:issues.py:147-151`).
- `comments`, `refs`, `referenced_by` are always `[]` in this subtask (comments are a sibling card of story 4; refs
  are story 5), as the card detail already does (`unlit/cli/commands/board.py:272-274`).
- `show` appends `"project": {"id", "name"}` of the issue's **owner** (`brd:views.py:98`). No other command adds it.

### `unlit issue` (the group)

`typer.Typer(help="Track bugs, questions, and findings.", no_args_is_help=True)`, added to the root as `issue`
(`brd:cli/issues.py:7-8`). `unlit issue` with no subcommand shows the group's help (Typer's behaviour, its exit code
whatever Typer gives; not pinned).

### `unlit issue open`

Signature (`brd:cli/issues.py:11-27`): docstring `Open an issue.`; `--title` required, help `Issue title.`; `--body`
optional, help `Issue body; may contain [[links]].`; `--blocks` repeatable, default empty, help
`Id of a card it blocks while open (repeatable).`; `--pretty/--human`, help `Human-readable output.`. Missing
`--title`: Typer usage error, exit 2, no envelope. `--ref` does not exist (unknown option, exit 2).

Checks, in exactly this order, all before any write:

1. **The current project** of `Path.cwd().resolve()`. None: `ProjectNotFoundError`,
   ``no registered project at or above {start}; run `unlit init` there``, exit 1.
2. **`--blocks`**, de-duplicated keeping first-seen order (`brd:issues.py:84`). For each id in that order, it must be
   a **card** of any project. The first that is not (an unknown id, a prefix, `""`, an issue id, a document id, of
   any project): `CardNotFoundError`, exactly `no card with id {ID}` (`brd:core.py:160-165`,
   `brd:test_project_scope.py:420-430`) — not the `no card or issue …` text of `add --blocked-by`, not
   `InvalidBlockerError`. Nothing is written.

Then one atomic write (`BEGIN IMMEDIATE` … commit, any failure rolls all back and propagates): the `entities` row
(kind `issue`, `project_id` the current project — even when every blocked card is another project's,
`brd:test_project_scope.py:399-410`), the `issues` row (new uuid4 from the id source, `title`, `body`,
`status='open'`, `close_reason=NULL`, `created_at = updated_at =` the clock's now in ISO format), and one `blocked_by`
row `(card_id, issue_id)` per de-duplicated `--blocks` id. The blocked cards' `updated_at` are not changed. No cycle
check: an issue has no blockers, so no cycle can close. An empty `--title ""` or `--body ""` is stored as given (no
validation in `brd`).

Answer: the issue detail, exit 0. `blocks` lists the de-duplicated ids ascending by id (not in the given order).

Effect: every blocked card whose stored status is `todo` reads `blocked` in `show`, `list`, `tree`, `next` (the
existing derived rule, `application/logic/derived_status.py`), with the issue among its `blocked_by`/`blockers`; a
card of another project included (`brd:test_cli.py:1119-1126`).

### `unlit issue list`

Signature (`brd:cli/issues.py:30-42`): docstring `List issues, oldest first.`; `--status` optional, help
`open or closed.`; `--pretty/--human`.

1. **The current project**, as above (before the status check).
2. **The status.** Given and not exactly `open` or `closed` (`""`, `opne`, `Open`, `blocked` included):
   `InvalidStatusError`, exactly `f"invalid issue status {status!r}; use one of open, closed"`
   (`brd:issues.py:60-63`), e.g. `invalid issue status 'opne'; use one of open, closed`.
3. The issues **owned by the current project** only, filtered by stored status when given, ordered by `created_at`
   then insertion order (`ORDER BY issues.created_at, issues.rowid`, `brd:issues.py:69`). Each as the issue detail.
   None: `[]`.

### `unlit issue update`

Signature (`brd:cli/issues.py:45-60`): docstring `Edit an issue's title or body.`; argument `ISSUE_ID` (parameter
`issue_id`), help `Issue id.`; `--title` help `New title.`; `--body` help `New body.`; `--pretty/--human`.

1. **The current project**, as above.
2. **The issue.** No issue with that id (unknown, prefix, `""`, a card id, a document id): `IssueNotFoundError`,
   exactly `no issue with id {ID}` (`brd:issues.py:49-54`, `brd:test_project_scope.py:544-547`).
3. **The owner.** An issue of another project: `IssueNotFoundError`, exactly
   `no issue with id {ID} in this project; it belongs to project {owner.name} ({owner.id})`
   (`brd:entities.py:41-56`). Checked even when no field is given (`brd:test_project_scope.py:555-558`).
4. **The write.** Only the options given (not `None`) are written; `""` is written. With at least one, the same
   statement sets `updated_at` to the clock's now. With none, nothing is written and `updated_at` is unchanged
   (`brd:issues.py:124-126`). A closed issue may be updated; its status and `close_reason` are untouched.

Answer: the issue detail as stored after the write, exit 0.

### `unlit show ID` for an issue

`show` stays global and still needs a current project first (`ProjectNotFoundError`). Then:
- a card: unchanged;
- an issue of **any** project: the issue detail plus `project` of its owner (`brd:views.py:80-98`,
  `brd:test_project_scope.py:572-574`);
- anything else (unknown, a document id): unchanged, `CardNotFoundError`, `no card, issue, or document with id {ID}`.
  Documents are story 5.

### `unlit delete ID` for an issue

Checks in this order (`brd:cli/cards.py:113-125`):
1. The current project (unchanged).
2. Unknown or document id: unchanged, `CardNotFoundError`, `no card, issue, or document with id {ID}`.
3. A card: unchanged (02.3.3).
4. An issue of another project: `IssueNotFoundError`, exactly
   `no issue with id {ID} in this project; it belongs to project {owner.name} ({owner.id})`
   (`brd:test_project_scope.py:560`). Nothing deleted.
5. An issue of this project, `--cascade` given or not (ignored for an issue): delete, in one transaction, every
   `blocked_by` row with `blocks_on_id = ID` (any project), every `refs` row with `dst_id = ID`, then its `entities`
   row (the foreign keys take its `issues` row, its `comments`, `tags` and outgoing `refs`) (`brd:entities.py:89-92`,
   `brd:test_entities.py:56`). Answer `{"deleted": [ID]}`, exit 0. The cards it blocked read their status without it
   (`brd:test_cli_issues.py:61-70`).

`update`, `block` (as the blocked card), `unblock`, `tree`, `next --parent`, `add --parent` and `update --parent`
given an issue id keep answering `CardNotFoundError`, `no card with id {ID}` (`brd:test_issues.py:96-100`; already
true through `CardRepo.get`). `add --blocked-by ISSUE` and `block --by ISSUE` keep working (02.3.4).

### `--pretty` / `--human` text

From `brd:pretty.py` and `brd:cli/_app.py:86-108`; `render`/`refuse` of `unlit/cli/terminal.py` already give the
shapes.
- **`issue open`, `issue update`**: no renderer in `brd`, so the data's Python text: `str(<issue detail dict>)` (no
  `project` key), one line.
- **`issue list`**: one line per issue, `f"{id}  [{status}]  {title}"` (two spaces each side; status only, no
  `close_reason`; `brd:pretty.py:102-112`, `brd:test_pretty.py:45`); no issues: one empty line.
- **`show` of an issue** (`brd:pretty.py:71-76,82-84`): line 1 `f"{title}  [{status_text}]  ({id})"`, where
  `status_text` is `status`, or `f"{status}: {close_reason}"` when `close_reason` is set (`closed: wontfix`,
  `brd:test_pretty.py:30`). Then, only when `blocks` is non-empty, `"blocks: " + ", ".join(f"[[{card title}]]")` in
  the `blocks` order (card titles, no project prefix even for another project's card). Then, only when `body` is
  non-empty, an empty line and the body as stored. No `refs`, `referenced by` or comments section (all empty here).
- **`delete` of an issue**: `{'deleted': ['<id>']}`.
- **Refusals**: `Error ({type}): {message}`, exit 1, with the types and messages above.

## Required outcome

Run `uv run xarch where <path>` before creating each file. Names are the spec's; the planner may refine them within
`docs/project/architecture.md` §8.8 (a `Result` variant is one word; unions `<Verb><Noun>Result`).

### 1. Domain — `unlit/modules/board/domain/`

- `published.py`: `Issue(id, title, body: str | None, status, close_reason: str | None, created_at, updated_at)`,
  field order as the JSON; `BlockedCard(id, title)` (a card an issue blocks); `IssueDetail(issue: Issue, owner:
  Owner, blocks: tuple[BlockedCard, ...])`, `blocks` ascending by card id. Docstrings state these contracts. Keep
  these values here only: the `no-twins` guard refuses a copy of their fields in another part.
- `errors.py`: `IssueNotFound(issue_id)`, `IssueInOtherProject(issue_id, owner)`, `UnknownIssueStatus(status)`,
  written as the existing errors are. Error class names of `brd` (`IssueNotFoundError` …) appear only in `cli/`.
- The two issue statuses (`open`, `closed`) checked by a domain value (as `StoredStatus` in `domain/status.py` does
  for cards) or by the service; if a new domain file or class, a unit table in `tests/modules/board/domain/`.

### 2. Port — `unlit/modules/board/application/ports/issue_repo.py`

`IssueRepo(Protocol)`, each method's docstring stating its contract:
- `open(project_id, issue: Issue, blocks: Sequence[str]) -> None`: the entity, the issue and one edge
  `(card_id, issue.id)` per id, in one atomic step; all or nothing, a refusal raising.
- `get(issue_id) -> Issue | None`: the issue with exactly that id, any project; `None` for any other id or kind.
- `in_project(project_id, status: str | None) -> tuple[Issue, ...]`: the project's issues by `created_at`, then
  insertion order; a status keeps those whose stored status equals it.
- `blocks(issue_id) -> tuple[BlockedCard, ...]`: the cards blocked by it, any project, ascending by card id.
- `update(issue_id, changes: Mapping[str, str | None]) -> None`: write exactly the named columns (among `title`,
  `body`, `updated_at`) in one statement.
- `delete(issue_id) -> None`: the incoming `blocked_by` and `refs` rows and the issue's own rows, atomically; an id
  that is not an issue is skipped.
The owner of any entity is already `CardRepo.owner` (`db_card_repo.py:45-52`); do not add a second one.

### 3. Adapter — `unlit/modules/board/adapters/db_issue_repo.py`

`DbIssueRepo(client: SqliteClient)` implements `IssueRepo`, SQL with bound parameters only. `open` and `delete` use
`BEGIN IMMEDIATE` … commit, rollback and re-raise on any exception (the pattern of `DbCardRepo.add`). `delete` guards
every statement on the id being an issue (`kind = 'issue'`), so a card or document id deletes nothing. If
`no-duplicates` reports the transaction body shared with `db_card_repo.py`, follow its `fix:` line (a shared helper
in the adapters part); do not weaken the check. `DbCardRepo.graph` needs no change: it already reads issues.

### 4. Service — `unlit/modules/board/application/services/issue_service.py`

`IssueService(issues: IssueRepo, cards: CardRepo, current: CurrentProject, clock: Clock, ids: IdSource)`:
- `open(cwd, title, body, blocks) -> IssueDetail`, `list_issues(cwd, status) -> tuple[IssueDetail, ...]`,
  `update(cwd, issue_id, title, body) -> IssueDetail`, `show(cwd, issue_id) -> IssueDetail` (any project, owner
  from `CardRepo.owner`) and `delete(cwd, issue_id) -> tuple[str, ...]` as the checks above order them, raising the domain errors.
- `show`/`delete` of the `board` commands dispatch by kind: a card goes to `CardService` as today, an issue to
  `IssueService`, anything else is `CardNotFound`. Where the dispatch lives (the controller holding both services,
  or one service asking the other) is the planner's choice, within the guards: no business rule in the controller
  beyond mapping errors to variants, no method that only forwards (`--strict` pass-through).
- No duplicated `_project`/`_check_*` body: `no-duplicates` compares code "whatever the names", so a copy of
  `CardService._project` or `CardService._check_in_project` (`card_service.py:136-147`) with other names or error
  classes fails the check. Share the current-project check as a pure function in `application/logic/` that is handed
  the looked-up `Owner | None` (not the port) and raises `NoCurrentProject`, with its unit test in
  `tests/modules/board/application/logic/`; both services use it. It cannot live in `services/` (only `*Service`
  classes there) nor be imported as a `_` name (`private-imports`). The issue's not-found/owner check must either
  differ in shape from the card's or share a rule the same way.
- The current-project check precedes every other, in every method.

### 5. Contract — `unlit/modules/board/contract/`

- `commands.py`: `OpenIssue(cwd, title, body: str | None, blocks: tuple[str, ...])`, `ListIssues(cwd, status: str |
  None)`, `UpdateIssue(cwd, issue_id, title: str | None, body: str | None)`.
- `results.py` (variant names indicative): `Opened(detail: IssueDetail)`, `Filed(details: tuple[IssueDetail, ...])`,
  `Revised(detail: IssueDetail)`, `Viewed(detail: IssueDetail)` (show of an issue), `Absent(issue_id)` (no such
  issue), `Elsewhere(issue_id, owner)` (an issue of another project). Unions:
  - `OpenIssueResult = Opened | Outside | Missing` (`Missing(card_id)`: a `--blocks` id that is no card);
  - `ListIssuesResult = Filed | Outside | Invalid` (`Invalid(status)` reused, rendered with the issue message);
  - `UpdateIssueResult = Revised | Outside | Absent | Elsewhere`;
  - `ShowCardResult = Shown | Viewed | Outside | Missing`;
  - `DeleteCardResult = Deleted | Outside | Missing | Foreign | Parental | Elsewhere`.
- `__init__.py`: every new name (commands, results, `Issue`, `IssueDetail`, `BlockedCard`) in `__all__`.

### 6. Controller — `unlit/modules/board/application/controller.py`

`BoardController` gains `open_issue`, `list_issues`, `update_issue`, each mapping `NoCurrentProject → Outside`,
`CardNotFound → Missing`, `UnknownIssueStatus → Invalid`, `IssueNotFound → Absent`, `IssueInOtherProject →
Elsewhere`, success to its variant. `show` and `delete` gain `Viewed` and `Elsewhere`. Its constructor gains what it
needs; `unlit/bootstrap/app.py:47` and `tests/modules/board/application/helpers.py` build it.

### 7. CLI — `unlit/cli/commands/issues.py` (new) and `board.py`

- `issues.py`: `app = typer.Typer(help="Track bugs, questions, and findings.", no_args_is_help=True)` with commands
  `open`, `list`, `update` (signatures above); registered with `cli.add_typer(issues.app, name="issue")` in
  `unlit/bootstrap/app.py` and `tests/cli/conftest.py`, after `board_commands.register(cli)`. Sends
  `Path.cwd().resolve()`. Shares the issue-detail dict, the at-or-above refusal and the foreign-issue message with
  `board.py` without duplicating them (one helper module in `cli/`, or `issues.py` importing from `board.py`; by
  `xarch where`). A name imported across files has no leading `_` (`private-imports`), so a shared helper of
  `board.py` is renamed public or moved.
- `board.py`: `show` renders `Viewed` (JSON: detail + owner's `project`; pretty: the issue text); `delete` renders
  `Elsewhere` (`IssueNotFoundError`, foreign-issue message). No other behaviour of `board.py` changes (moving or
  renaming a shared helper is allowed).

### 8. Test support

- `tests/fakes/fake_issue_repo.py`: `FakeIssueRepo`, sharing one store with `FakeCardRepo` so that an issue opened
  through it, with its edges, is seen by `FakeCardRepo.graph()` (kind `issue`, its status, its owner), and an issue
  deleted through it leaves no node and no edge there. How the two share state is the planner's (e.g. the issue fake
  built over the card fake through public methods). `FakeCardRepo.owner` must answer for such an issue too, since
  `IssueService` reads the owner through `CardRepo`. The existing `others` seeding of `FakeCardRepo` keeps working;
  an issue seeded only through `others` is not known to `IssueRepo`, so the new rows seed issues through `issues`.
- `tests/modules/board/builders.py`: an `an_issue_value(...)`-style builder for `Issue` and fixed ids reused
  (`I1_ID`, `I2_ID`); existing builders unchanged.
- `tests/modules/board/application/helpers.py`: `controller(...)` gains `issues` seeding; existing calls unchanged.
- No migration, no schema change, no change to `terminal.py`, the profile, or the guard test.

## Tests

Tables use `pytest.mark.parametrize(..., [pytest.param(..., id="...")])`; `brd` origins go in ids, never in `#`
comments; no branches in a test body; literal ids. `HOME` is the current project, `AWAY` another; `C1`, `C2` cards of
`HOME`, `F1` a card of `AWAY`; `I1` an issue of `HOME`, `IA` one of `AWAY`; `D1` a document (seeded as `others`).

**integration — `tests/modules/board/application/test_open_issue.py`.** Reason: `OpenIssueResult`'s table through the
real controller and service with fakes (`scenario-coverage`; design l. 162-163). Columns `given, when, then`.

| id | given | when `OpenIssue(cwd, title, body, blocks)` | then |
|---|---|---|---|
| an issue with a body (`brd:test_issues.py:15`) | — | `("Grammar ambiguity", "details", ())` | `Opened`: status `open`, `close_reason None`, id `AN_ID`, `created_at == updated_at == NOW`, owner `HOME`, `blocks ()` |
| no body | — | `("t", None, ())` | `Opened`, `body None` |
| blocks a card (`brd:test_issues.py:51`) | C1 | `("q", None, (C1,))` | `Opened`, `blocks (C1 "title")` |
| blocks another project's card, owned here (`brd:test_project_scope.py:399`, `test_cli.py:1119`) | F1 | `("q", None, (F1,))` | `Opened`, owner `HOME`, `blocks (F1)` |
| repeated ids kept once, ascending (`brd:test_issues.py:110`) | C1, C2 | `("q", None, (C2, C1, C2))` | `Opened`, `blocks (C1, C2)` (ascending ids) |
| outside every project | C1, `current=None` | `("/elsewhere" …, (C1,))` | `Outside("/elsewhere")` |
| an unknown id (`brd:test_cli_issues.py:52`, `test_issues.py:58`) | — | `("q", None, (GHOST,))` | `Missing(GHOST)` |
| an issue id (`brd:test_project_scope.py:420` `foreign_issue`) | C1, IA | `("q", None, (C1, IA))` | `Missing(IA)` |
| a document id (`foreign_document`) | C1, D1 | `("q", None, (C1, D1))` | `Missing(D1)` |
| the first bad id is named | — | `("q", None, (GHOST, UNKNOWN))` | `Missing(GHOST)` |
| a prefix is no id | C1 | `("q", None, (C1[:8],))` | `Missing(C1[:8])` |

Beside it, plain tests on the same fakes: after a refusal `issue list` is `Filed(())` and the blocked card's status
is unchanged (`brd:test_project_scope.py:430`, writes nothing); after `Opened` with `blocks (C1)`, `show C1` reads
`blocked` with the issue among its blockers, and `next` leaves `C1` out (`brd:test_cli_issues.py:22-38`).

**integration — `tests/modules/board/application/test_list_issues.py`.** `ListIssuesResult`'s table.

| id | given | when `ListIssues(cwd, status)` | then |
|---|---|---|---|
| none | — | `None` | `Filed(())` |
| oldest first (`brd:test_issues.py:36`) | I1 (OLD), I2 (LATER), given newer first | `None` | `Filed((I1, I2))` |
| equal times keep insertion order | two issues, same `created_at` | `None` | in insertion order |
| only this project's (`brd:test_project_scope.py:532`, `test_cli.py:1210`) | I1, IA | `None` | `Filed((I1,))` |
| open only | I1 open, I2 closed | `"open"` | `Filed((I1,))` |
| closed only, with its reason | I1 open, I2 closed `wontfix` | `"closed"` | `Filed((I2,))`, `close_reason "wontfix"` |
| blocks listed | I1 blocking C1 | `None` | detail `blocks (C1)` |
| outside, before the status check | `current=None` | `"opne"` | `Outside(...)` |
| unknown status (`brd:test_issues.py:118`, `test_cli_issues.py:72`) | I1 | `"opne"` | `Invalid("opne")` |
| empty status | I1 | `""` | `Invalid("")` |
| case matters | I1 | `"Open"` | `Invalid("Open")` |

**integration — `tests/modules/board/application/test_update_issue.py`.** `UpdateIssueResult`'s table.

| id | given | when `UpdateIssue(cwd, id, title, body)` | then |
|---|---|---|---|
| a new title (`brd:test_cli_issues.py:7`), now `LATER` | I1 at OLD | `(I1, "Renamed", None)` | `Revised`, title `Renamed`, body unchanged, `updated_at LATER`, `created_at OLD` |
| a new body (`brd:test_issues.py:44`, its body half) | I1 | `(I1, None, "about it")` | `Revised`, body `about it` |
| an empty body is written | I1 with body | `(I1, None, "")` | `Revised`, body `""` |
| no field: nothing written | I1 at OLD | `(I1, None, None)` | `Revised`, `updated_at OLD` |
| a closed issue | I1 closed `duplicate` | `(I1, "x", None)` | `Revised`, status `closed`, reason `duplicate` kept |
| outside | `current=None` | `(I1, "x", None)` | `Outside(...)` |
| unknown (`brd:test_issues.py:21`, `test_project_scope.py:544`) | — | `(UNKNOWN, "x", None)` | `Absent(UNKNOWN)` |
| a card id (`brd:test_project_scope.py:544` `p1`) | C1 | `(C1, "x", None)` | `Absent(C1)` |
| a prefix | I1 | `(I1[:8], "x", None)` | `Absent(I1[:8])` |
| another project's (`brd:test_project_scope.py:550`) | IA | `(IA, "x", None)` | `Elsewhere(IA, AWAY)` |
| another project's, no field (`issue_update_no_fields`) | IA | `(IA, None, None)` | `Elsewhere(IA, AWAY)` |

Beside it: after `Elsewhere`, `show IA` answers it unchanged.

**integration — `test_show_card.py` and `test_delete_card.py` (existing).** New rows only, existing rows unchanged:
- show: `an issue of this project` → `Viewed` with owner `HOME`; `another project's issue, global`
  (`brd:test_project_scope.py:572`) → `Viewed` with owner `AWAY`; `an issue with its blocks` → `blocks` ascending;
  `a document id stays missing` → `Missing(D1)`; outside with an issue id → `Outside`.
- delete: `an issue` (`brd:test_cli_issues.py:55`) → `Deleted((I1,))`; `an issue with cascade` → `Deleted((I1,))`;
  `another project's issue` (`brd:test_project_scope.py:560`) → `Elsewhere(IA, AWAY)`; plus a plain test: after
  deleting `I1` that blocked `C1`, `show C1` reads `todo` with no blockers (`brd:test_cli_issues.py:61`,
  `test_issues.py:103`), and `issue list` is `Filed(())`.
- update/block of an issue id as the card answers `Missing` (`brd:test_issues.py:96`), if no existing row covers it.

**unit (adapter) — `tests/modules/board/adapters/test_db_issue_repo.py`.** Reason: the new SQL on a real SQLite file
in `tmp_path` (design l. 164), the fixture of `test_db_card_repo.py:38-70` (all tables needed).
- `open` writes the `entities` row (`kind 'issue'`, the given project, `brd:test_issues.py:124`) and the `issues`
  row; `get` answers it equal to what was given; a plain `sqlite3` connection sees it (committed).
- `open` with blocks writes one `blocked_by (card, issue)` per id; `blocks` answers them ascending by card id with
  their titles, a card of another project included; `DbCardRepo.graph()` shows the issue node `open` and the edge.
- `open` with an id twice raises and writes nothing (no `entities`, no `issues` row): one transaction.
- `open` with a card id that does not exist raises (foreign key) and writes nothing; a following `open` succeeds (no
  lock left).
- `get` of a card id, a document id, an unknown id: `None`.
- `in_project`: only that project's issues; by `created_at`; equal `created_at` in insertion order (the `rowid`
  tiebreak); status filter.
- `update` writes only the named columns.
- `delete` removes the issue's rows, its `comments`, `tags` and outgoing `refs`, every `blocked_by` row on it and
  every `refs` row to it from any project (rows seeded by SQL), and keeps other rows (`brd:test_entities.py:56`);
  `delete` of a card id or an unknown id removes nothing.

**rendering — `tests/cli/commands/test_issues.py` (new) and `test_board.py`.** Reason: what each `Result` shows,
`Mock(spec=BoardController)`, output only, never an exit code (02.3.1 l. 321-325).
- `Opened`/`Revised` JSON: one line, exactly the detail keys in order, `comments/refs/referenced_by` `[]`, no
  `project`; pretty: `str` of that dict.
- `Filed` JSON list; pretty lines `f"{id}  [{status}]  {title}"`, a closed issue shows `[closed]` only
  (`brd:test_pretty.py:45`); `Filed(())` JSON `[]`, pretty one empty line.
- refusals, JSON and pretty: `Outside` → `ProjectNotFoundError`; `Missing(x)` (open) → `CardNotFoundError`,
  `no card with id x`; `Invalid("opne")` → `InvalidStatusError`, `invalid issue status 'opne'; use one of open,
  closed`; `Invalid("")` → `... status ''; ...`; `Absent(x)` → `IssueNotFoundError`, `no issue with id x`;
  `Elsewhere(x, AWAY)` → `IssueNotFoundError`, foreign-issue message.
- the sent commands: `issue open --title T` → `OpenIssue(cwd, "T", None, ())`; `--blocks a --blocks b` →
  `("a", "b")` (de-duplication is the service's); `issue list --status closed`; `issue update X --body ""` →
  `UpdateIssue(cwd, "X", None, "")`; `--human` equals `--pretty`.
- `issue open` without `--title`, `issue update` without `ISSUE_ID`, `issue open --ref x`: controller not called.
- help: `issue --help` shows `Track bugs, questions, and findings.` and the three commands; each command's help
  shows its docstring and option help texts (whitespace-normalised, as 02.2.3 `_plain`).
- `test_board.py`: `show` of `Viewed` JSON (detail + `project` of the owner, last key); pretty: header
  `Q  [open]  (<id>)`; `[closed: wontfix]` with a reason (`brd:test_pretty.py:30`); `blocks: [[Work]], [[Other]]`
  line in order, with a foreign card's title unprefixed; no `blocks` line when empty; body after one empty line, raw,
  `[[ghost]]` printed as is; no body line when `None` or `""`. `delete` of `Elsewhere` JSON and pretty. Existing
  unknown-id assertions (`test_board.py:165,295,648,683`) unchanged.

**acceptance — `tests/acceptance/test_issues.py` (new).** Reason: the commands end to end through the real wiring on
a temporary store (design l. 89, 165-167); each test asserts the exit code and the parsed envelope. Helpers like
those of `test_cards.py` (`_data`, `_error`, `_sql`) are written in the new file: a test file may not import another
test file (`tiers`) nor a `_` name (`private-imports`), and `no-duplicates` does not compare tests. `test_cards.py`
stays as it is.
- `issue open --title "Grammar ambiguity" --body details` exits 0; `kind issue`, `status open`, `close_reason null`,
  keys in order, `id` a uuid4, timestamps equal (`brd:test_cli_issues.py:4-6`).
- `issue update ID --title Renamed` exits 0, title changed, `updated_at` ≥ `created_at` (`:7`).
- `add Work`; `issue open --title Q --blocks <card>`: `blocks == [card]`; `show card` is `blocked`, `blocked_by ==
  [issue]`; `next` is `[]` (`:22-38`, minus `--ref`/close).
- `issue open --blocks ghost` exits 1, `CardNotFoundError`, `no card with id ghost`; `issue list` is `[]`
  (`:48-53`).
- `issue open --blocks <a document or issue id>` (seeded by SQL as `_issue_by_sql`) exits 1, `CardNotFoundError`,
  and no new `issues` row (`brd:test_project_scope.py:420-430`).
- `delete ISSUE` exits 0, `{"deleted": [id]}`; `issue list` `[]` (`brd:test_cli_issues.py:55`); a card it blocked
  reads `todo`, `blocked_by []` (`:61-70`); `delete ISSUE --cascade` the same.
- `issue list --status opne` exits 1, `InvalidStatusError`, the exact message (`:72`); `--status closed` with a closed
  issue seeded by SQL (status `closed`, reason `wontfix`) lists it; `--status open` leaves it out
  (`brd:test_cli_issues.py:14-20`).
- two projects `home` and `away`, an issue in `away` (opened from `away`'s folder): from `home`, `issue list` lists
  only `home`'s; `issue update <away issue> --title x` and `delete <away issue>` exit 1, `IssueNotFoundError`,
  message ends `it belongs to project away (<away id>)`; `show <away issue>` exits 0 with its title, `status open`,
  `project` `away` (`brd:test_cli.py:1210-1221`).
- from `home`, `issue open --blocks <away card>`: the issue is `home`'s (`issue list` from `home` lists it, from
  `away` does not); `show <away card>` is `blocked` (`brd:test_cli.py:1119-1126`).
- `issue update <card id>` exits 1, `IssueNotFoundError`, `no issue with id <card id>`; `update <issue id> --title x`
  exits 1, `CardNotFoundError`, `no card with id <issue id>`.
- outside every project: `issue open`, `issue list`, `issue update X` exit 1, `ProjectNotFoundError`, at-or-above
  message; nothing written.
- `--pretty`: `issue list` line `f"{id}  [open]  Q"` (`brd:test_pretty.py:45`); `show ISSUE --human` first line
  `Q  [open]  (<id>)`, then `blocks: [[Work]]`, then empty line and body; a closed `wontfix` issue seeded by SQL shows
  `Q  [closed: wontfix]  (<id>)` (`brd:test_pretty.py:23-31`, its issue half); `show CARD --pretty` of a card blocked
  by it contains `blocked by: [[Grammar ambiguity]] (issue, open)` (`brd:test_pretty.py:17-20`); a refusal prints
  `Error (IssueNotFoundError): no issue with id nope`, exit 1.
- leak guard (`brd:test_cli_leak_guard.py:143,150`): with `home` and `away` each holding an issue with a marker in its
  title, from `home`'s root and from a subfolder, `issue list` and `show <home issue>` in JSON and pretty never print
  `away`'s marker or ids.
- `issue` with no subcommand shows the group help; `issue open` without `--title` exits 2.

### Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all clean with this change alone.

## Error paths

| Condition | Required behaviour |
|---|---|
| any issue command outside every registered root | `ProjectNotFoundError`, at-or-above message, exit 1, nothing written (checked first) |
| `issue open --blocks X`, X not a card of any project (unknown, prefix, `""`, issue, document) | `CardNotFoundError`, `no card with id X` (the first such X in order), exit 1, nothing written |
| `issue open --blocks C --blocks C` | ok, one edge, `blocks == [C]` |
| `issue list --status X`, X not `open`/`closed` (incl. `""`) | `InvalidStatusError`, `invalid issue status {X!r}; use one of open, closed`, exit 1 |
| `issue update X`, X no issue (unknown, card, document) | `IssueNotFoundError`, `no issue with id X`, exit 1 |
| `issue update X`, X another project's issue, with or without fields | `IssueNotFoundError`, `no issue with id X in this project; it belongs to project N (ID)`, exit 1, nothing written |
| `delete X`, X another project's issue, with or without `--cascade` | the same `IssueNotFoundError` message, exit 1, nothing deleted |
| `show X` / `delete X`, X unknown or a document | `CardNotFoundError`, `no card, issue, or document with id X`, exit 1 (unchanged) |
| card commands given an issue id as the card | `CardNotFoundError`, `no card with id X` (unchanged) |
| missing `--title` / `ISSUE_ID`, `--ref`, an unknown option | Typer usage error, exit 2, no envelope |
| a write fails in the store (lock, a card deleted between check and write) | rolled back whole; the exception propagates uncaught (02.3.1 l. 378) |

## Decisions recorded

- **`issue open` is one transaction.** `brd` commits the issue, then adds edges one by one (`brd:issues.py:92-102`),
  so a failure after the check could leave an issue without its edges. Here all or nothing; the answer is identical.
- **Issue bodies are not link-indexed or link-rendered here.** `brd` reindexes `[[…]]` of a body into `refs` on open
  and on a body update (`brd:issues.py:103-104,128-129`) and renders links in `show --pretty` (`brd:pretty.py:6-11`).
  Links are story 5 (design l. 184-185, 192-193), and card descriptions are already printed raw (02.3.7 l. 255-264).
  So `refs`/`referenced_by` stay `[]` and a body prints as stored; story 5 adds both for cards and issues together.
  The `--body` help keeps `brd`'s words, `may contain [[links]]`.
- **`blocks` JSON is ascending by card id**, not in `--blocks` order, as `brd`'s `ORDER BY card_id`.
- **The foreign-issue refusal of `delete` is a new variant** (`Elsewhere`), because `Foreign` renders the card
  message.
- **Check and write are not one transaction**, as in `brd` and 02.3.3: a card deleted between the check and the write
  makes the write fail on the foreign key, rolled back.

## Not ported, with the reason

- `--ref` and its scenarios (`brd:test_cli_issues.py:22-28` `--ref` half, `brd:test_issues.py:51-54` refs half,
  `:58-60`, `:110-115` refs half), body link reindexing (`brd:test_issues.py:44-48` refs half), link rendering in
  `show` (`brd:test_pretty.py:23-31` document and `referenced by` parts): story 5 / card out of scope.
- `issue close`, `issue reopen` and their scenarios (`brd:test_cli_issues.py:4-11` close half, `:48-51`,
  `brd:test_issues.py:26-33,66-79`, `brd:test_project_scope.py:551-554` close/reopen rows, `brd:test_cli.py:1124-1125`
  close half): sibling card of story 4. Closed issues are seeded by SQL here.
- Comments on issues (`brd:test_cli_issues.py:41-45`): sibling card of story 4.
- `show`/`delete` of documents: story 5.

## Out of scope

- `issue close`, `issue reopen`, `comment add/list/delete` (siblings in story 4); documents, tags, refs, links
  (story 5); export/import (story 6).
- Any change to the card commands' behaviour beyond `show` and `delete` for an issue; to `projects` commands,
  `profile`, `terminal.py`, migrations, the schema, the profile, `tests/architecture/test_rules.py`, CI;
  `uv tool install`, `~/.local`, the `brd` repository.

## Flagged for the maintainer

- `issue open` is all-or-nothing where `brd` commits in steps (Decisions).
- Issue bodies' `[[links]]` are neither indexed nor rendered until story 5, though the `--body` help mentions them.

## For the planner

The slice must land green as a whole, but may be split into tasks that each pass the gates: (1) domain values and
errors, `IssueRepo`, `DbIssueRepo`, `FakeIssueRepo`, `IssueService.open`, `OpenIssue`/`OpenIssueResult`,
controller, `issues.py` with `open` and its registration, with the open table, adapter, rendering and acceptance
tests; (2) `issue list` with its table and tests; (3) `issue update` with its table and tests; (4) `show` and
`delete` for an issue (`Viewed`, `Elsewhere`, the pretty issue text), with the new rows and tests. Each task's new
port method must be named by a service and reached by a unit test in the same task (`dead-code`), and every new
`Result` variant must have its table row in the same task (`scenario-coverage`). An assertion that needs a later
task's command (`issue list` after an `open` refusal, in task 1's tests) lands with that command; until then the same
fact is asserted on the repo or by SQL. Lines up to 140; no `#` comments;
`xarch where` before each new file.


---

# 02.4.1 board: `issue open`, `issue list`, `issue update` — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add `unlit issue open|list|update` and make `unlit show`/`unlit delete` work on an issue id, both in JSON and as `--pretty`/`--human` text, exactly as `brd` does.

**Architecture:** New domain values (`Issue`, `BlockedCard`, `IssueDetail`) and errors in `board/domain/`. A new `IssueRepo` port with a `DbIssueRepo` SQLite adapter, and an `IssueService` that uses `IssueRepo`, `CardRepo` (for card lookups and owners), `CurrentProject`, `Clock` and `IdSource`. The current-project check moves into one pure function, `application/logic/required_project.py`, which both services call. `BoardController` gets a second service, `IssueService`. `CardService.show`/`delete` hand an id that is not a card to `IssueService`, so the controller only maps errors and success types to variants. A new CLI file, `unlit/cli/commands/issues.py` (a Typer group added as `issue`), imports its shared helpers from `board.py`.

**Tech Stack:** Python 3.13, Typer, SQLite (`unlit.platform.sql.client.SqliteClient`), pytest, ruff, `xarch` (architecture checker).

**Spec:** `docs/superpowers/specs/02-4-1-board-issue-open-4ef0d7da.md` (prepended above).

## Global Constraints

- Gates, all clean after **every** task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Run `uv run xarch where <path>` before creating each new file. It reports the part, what it may import and where its test goes.
- Where a step edits an import list, `uv run ruff check --fix` settles the order of the names; run it before the gates.
- Typer's help renderer reads `[...]` as markup, so the declared `--body` help `Issue body; may contain [[links]].` is displayed as
  `Issue body; may contain [].`, in `brd` too. Keep the declared string (`brd`'s, per the spec) unescaped; the help test expects the
  displayed one.
- `ISSUE_ID` needs `metavar="ISSUE_ID"`, as the card commands' `CARD_ID` has: without it Typer shows `{issue_id}`.
- No `#` comments in `unlit/` or `tests/`. Docstrings state a contract only. No new runtime dependency. Lines up to 140 characters.
- No change to `unlit/cli/terminal.py`, migrations, the schema, the profile (`architecture/unlit/unlit.yaml`), or `tests/architecture/test_rules.py`. No loosening, no baseline.
- Ids are full uuid4 strings matched exactly. No prefix matching.
- Error class names of `brd` (`IssueNotFoundError`, `CardNotFoundError`, `InvalidStatusError`, `ProjectNotFoundError`) appear only in `cli/`.
- Exact messages:
  - `no registered project at or above {start}; run `unlit init` there`
  - `no card with id {ID}` (a bad `--blocks`)
  - `invalid issue status {status!r}; use one of open, closed`
  - `no issue with id {ID}`
  - `no issue with id {ID} in this project; it belongs to project {owner.name} ({owner.id})`
  - `no card, issue, or document with id {ID}` (`show`/`delete` of an unknown id or a document, unchanged)
- Issue detail JSON keys, in exactly this order: `id, kind ("issue"), title, body, status, close_reason, blocks, created_at, updated_at, comments ([]), refs ([]), referenced_by ([])`. `show` adds `project` last.
- `blocks` is ascending by card id.
- A test table uses `pytest.mark.parametrize("given, when, then", [pytest.param(..., id="...")])`: literal ids, `brd` origins in ids, no branches in a test body.
- A test file never imports another test file or a `_`-prefixed name (`tiers`, `private-imports`).
- Do not push, do not run `uv tool install`, do not touch `~/.local`.

## Review Focus

1. **Non-ASCII, quotes and newlines in a title or body.** These must round-trip exactly through the store, the JSON (escaped) and the pretty text (raw). Pinned by an acceptance test in Task 1 (JSON) and a rendering row in Task 4 (pretty show).
2. **`issue open` from a subfolder of a project.** The issue must belong to the deepest registered project at or above the folder. Pinned by an acceptance test in Task 1.
3. **An empty `--title ""`.** `issue open` and `issue update` must store it as given, not ignore it. Pinned by an integration row in Task 1 (open) and in Task 3 (update).
4. **Deleting a card that an issue blocks.** The card must drop out of that issue's `blocks` (the foreign-key cascade on `blocked_by.card_id`). Pinned by an acceptance test in Task 4.
5. **Two issues blocking one card, one of them deleted.** The card must still read `blocked`, by the other issue only. Pinned by an integration test in Task 4.

---

## File map

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/board/domain/published.py` (modify) | 1 | `Issue`, `BlockedCard`, `IssueDetail` |
| `unlit/modules/board/domain/status.py` (modify) | 2 | `ISSUE_STATUSES`, `IssueStatus` |
| `unlit/modules/board/domain/errors.py` (modify) | 2, 3 | `UnknownIssueStatus`, `IssueNotFound`, `IssueInOtherProject` |
| `unlit/modules/board/application/logic/required_project.py` (create) | 1 | the shared current-project check |
| `unlit/modules/board/application/ports/issue_repo.py` (create) | 1-4 | `IssueRepo` protocol |
| `unlit/modules/board/adapters/db_issue_repo.py` (create) | 1-4 | `DbIssueRepo` |
| `unlit/modules/board/application/services/issue_service.py` (create) | 1-4 | `IssueService` |
| `unlit/modules/board/application/services/card_service.py` (modify) | 1, 4 | uses `required_project`; hands issues to `IssueService` |
| `unlit/modules/board/contract/commands.py`, `results.py`, `__init__.py` (modify) | 1-4 | commands, variants, unions, exports |
| `unlit/modules/board/application/controller.py` (modify) | 1-4 | `open_issue`, `list_issues`, `update_issue`; `show`/`delete` |
| `unlit/cli/commands/board.py` (modify) | 1, 3, 4 | public `outside`, `issue_detail`, `elsewhere`; `show`/`delete` of an issue |
| `unlit/cli/commands/issues.py` (create) | 1-3 | the `issue` group |
| `unlit/bootstrap/app.py` (modify) | 1, 4 | wiring |
| `tests/fakes/fake_card_repo.py` (modify) | 1, 4 | public `hold`, `drop` |
| `tests/fakes/fake_issue_repo.py` (create) | 1-4 | `FakeIssueRepo` over `FakeCardRepo` |
| `tests/modules/board/builders.py` (modify) | 1 | `IA_ID`, `an_issue_value`, `an_issue_detail` |
| `tests/modules/board/application/helpers.py` (modify) | 1, 4 | `issues` seeding; `IssueService` wired |
| `tests/cli/conftest.py` (modify) | 1 | registers `issue` |
| tests listed in each task | 1-4 | |

---

## Task 1: `unlit issue open`

**Files:**
- Modify: `unlit/modules/board/domain/published.py`
- Create: `unlit/modules/board/application/logic/required_project.py`
- Modify: `unlit/modules/board/application/services/card_service.py:136-140` (`_project`)
- Create: `unlit/modules/board/application/ports/issue_repo.py`
- Create: `unlit/modules/board/adapters/db_issue_repo.py`
- Create: `unlit/modules/board/application/services/issue_service.py`
- Modify: `unlit/modules/board/contract/commands.py`, `results.py`, `__init__.py`
- Modify: `unlit/modules/board/application/controller.py`
- Modify: `unlit/cli/commands/board.py` (rename `_outside` → `outside`; add `issue_detail`)
- Create: `unlit/cli/commands/issues.py`
- Modify: `unlit/bootstrap/app.py`, `tests/cli/conftest.py`
- Modify: `tests/fakes/fake_card_repo.py`; Create: `tests/fakes/fake_issue_repo.py`
- Modify: `tests/modules/board/builders.py`, `tests/modules/board/application/helpers.py`
- Test: `tests/modules/board/domain/test_published.py` (modify), `tests/modules/board/application/logic/test_required_project.py` (create), `tests/modules/board/adapters/test_db_issue_repo.py` (create), `tests/modules/board/application/test_open_issue.py` (create), `tests/cli/commands/test_issues.py` (create), `tests/acceptance/test_issues.py` (create)

**Interfaces:**
- Consumes: `CardRepo.get(card_id) -> Card | None`, `CardRepo.owner(entity_id) -> Owner | None`, `CurrentProject.at(cwd) -> Owner | None`, `Clock.now() -> datetime`, `IdSource.new() -> UUID`, `render(data, *, pretty)`, `refuse(type, message, *, pretty)`.
- Produces:
  - `Issue(id: str, title: str, body: str | None, status: str, close_reason: str | None, created_at: str, updated_at: str)`, `BlockedCard(id: str, title: str)`, `IssueDetail(issue: Issue, owner: Owner, blocks: tuple[BlockedCard, ...])`, all in `unlit.modules.board.domain.published` and re-exported from `unlit.modules.board.contract`.
  - `required_project(start: str, found: Owner | None) -> Owner` in `unlit.modules.board.application.logic.required_project`; raises `NoCurrentProject(start)`.
  - `IssueRepo.open(project_id: str, issue: Issue, blocks: Sequence[str] = ()) -> None`, `IssueRepo.blocks(issue_id: str) -> tuple[BlockedCard, ...]`.
  - `DbIssueRepo(client: SqliteClient)`.
  - `IssueService(issues: IssueRepo, cards: CardRepo, current: CurrentProject, clock: Clock, ids: IdSource)` with `open(cwd: Path, title: str, body: str | None, blocks: Sequence[str]) -> IssueDetail`. It keeps the private helpers `_project(cwd) -> Owner` and `_detail(issue, owner) -> IssueDetail`.
  - `OpenIssue(cwd: Path, title: str, body: str | None, blocks: tuple[str, ...])`, `Opened(detail: IssueDetail)`, `OpenIssueResult = Opened | Outside | Missing`.
  - `BoardController(service: CardService, issues: IssueService)` with `open_issue(cmd: OpenIssue) -> OpenIssueResult`.
  - In `unlit.cli.commands.board`: `outside(start: str, *, pretty: bool = False) -> NoReturn` (renamed from `_outside`) and `issue_detail(detail: IssueDetail) -> dict[str, object]`.
  - `unlit.cli.commands.issues.app` (Typer group), with command `open`.
  - `FakeCardRepo.hold(project_id: str, entity_id: str, kind: str, title: str, status: str | None) -> None`.
  - `FakeIssueRepo(cards: FakeCardRepo, issues: Iterable[tuple[str, Issue]] = ())`.
  - In builders: `IA_ID`, `an_issue_value(...) -> Issue`, `an_issue_detail(...) -> IssueDetail`.
  - `controller(..., issues: Iterable[tuple[str, Issue]] = ())` in helpers.

### Step 1.1: Domain values — failing test

- [ ] Run `uv run xarch where unlit/modules/board/domain/published.py` (an existing file; confirms the part).
- [ ] Append to `tests/modules/board/domain/test_published.py`, and extend its import line to
  `from unlit.modules.board.domain.published import BlockedCard, Blocker, Card, CardDetail, CardTree, Issue, IssueDetail, Owner`:

```python
def test_an_issue_opens_its_detail_with_its_fields_in_this_order():
    names = [field.name for field in fields(Issue)]
    assert names == ["id", "title", "body", "status", "close_reason", "created_at", "updated_at"]


def test_a_blocked_card_is_an_id_and_a_title():
    assert [field.name for field in fields(BlockedCard)] == ["id", "title"]


def test_an_issue_detail_is_the_issue_its_owner_and_the_cards_it_blocks():
    assert [field.name for field in fields(IssueDetail)] == ["issue", "owner", "blocks"]
```

- [ ] Run: `uv run pytest tests/modules/board/domain/test_published.py -q`
  Expected: FAIL (collection error), `ImportError: cannot import name 'BlockedCard'`.

### Step 1.2: Domain values — implement

- [ ] Append to `unlit/modules/board/domain/published.py`:

```python
@dataclass(frozen=True)
class Issue:
    """An issue: its fields, in this order, open the issue detail the commands show. `body` and `close_reason` are
    `None` when not set; `status` is `open` or `closed`."""

    id: str
    title: str
    body: str | None
    status: str
    close_reason: str | None
    created_at: str
    updated_at: str


@dataclass(frozen=True)
class BlockedCard:
    """A card an issue blocks: its id and its title, whichever project owns it."""

    id: str
    title: str


@dataclass(frozen=True)
class IssueDetail:
    """What the issue commands answer: the issue as stored, the project that owns it, and the cards it blocks,
    ascending by card id."""

    issue: Issue
    owner: Owner
    blocks: tuple[BlockedCard, ...]
```

- [ ] Run: `uv run pytest tests/modules/board/domain/test_published.py -q` → PASS.

### Step 1.3: `required_project` — failing test

- [ ] Run `uv run xarch where unlit/modules/board/application/logic/required_project.py` and `uv run xarch where tests/modules/board/application/logic/test_required_project.py`.
- [ ] Create `tests/modules/board/application/logic/test_required_project.py`:

```python
import pytest

from unlit.modules.board.application.logic.required_project import required_project
from unlit.modules.board.domain.errors import NoCurrentProject
from unlit.modules.board.domain.published import Owner

HOME = Owner(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", name="home")


def test_a_project_found_is_the_current_one():
    assert required_project("/r/home/sub", HOME) == HOME


@pytest.mark.parametrize("start", [
    pytest.param("/elsewhere", id="a folder outside every project"),
    pytest.param("", id="an empty start is named as it is"),
])
def test_no_project_found_raises_naming_the_start(start):
    with pytest.raises(NoCurrentProject) as raised:
        required_project(start, None)
    assert raised.value.start == start
```

- [ ] Run: `uv run pytest tests/modules/board/application/logic/test_required_project.py -q`
  Expected: FAIL, `ModuleNotFoundError: No module named 'unlit.modules.board.application.logic.required_project'`.

### Step 1.4: `required_project` — implement, and make `CardService` use it

- [ ] Create `unlit/modules/board/application/logic/required_project.py`:

```python
from unlit.modules.board.domain.errors import NoCurrentProject
from unlit.modules.board.domain.published import Owner


def required_project(start: str, found: Owner | None) -> Owner:
    """`found`, the project the folder `start` belongs to; when it is `None`, `NoCurrentProject` naming `start`."""
    if found is None:
        raise NoCurrentProject(start)
    return found
```

- [ ] In `unlit/modules/board/application/services/card_service.py`, add the import
  `from unlit.modules.board.application.logic.required_project import required_project` (keep imports sorted, after `parent_cycle`, before `ready_cards`). Replace `_project` (lines 136-140) with:

```python
    def _project(self, cwd: Path) -> Owner:
        return required_project(str(cwd), self._current.at(cwd))
```

  `NoCurrentProject` is now unused in `card_service.py`. Remove it from the `domain.errors` import (ruff F401 reports it).
- [ ] Run: `uv run pytest tests/modules/board -q` → PASS (all card use cases unchanged).

### Step 1.5: Test support — builders, fakes, helpers

- [ ] Run `uv run xarch where tests/fakes/fake_issue_repo.py`.
- [ ] In `tests/fakes/fake_card_repo.py`, add this public method after `unblock` (the issue fake uses it to put an issue into the shared store):

```python
    def hold(self, project_id: str, entity_id: str, kind: str, title: str, status: str | None) -> None:
        self._others[entity_id] = (project_id, kind, title, status)
```

- [ ] Create `tests/fakes/fake_issue_repo.py`:

```python
from collections.abc import Iterable, Sequence

from tests.fakes.fake_card_repo import FakeCardRepo
from unlit.modules.board.domain.published import BlockedCard, Issue


class FakeIssueRepo:
    def __init__(self, cards: FakeCardRepo, issues: Iterable[tuple[str, Issue]] = ()) -> None:
        self._cards = cards
        self._issues: dict[str, tuple[str, Issue]] = {}
        for project_id, issue in issues:
            self.open(project_id, issue)

    def open(self, project_id: str, issue: Issue, blocks: Sequence[str] = ()) -> None:
        if len(set(blocks)) < len(blocks):
            raise ValueError(f"a card is given twice for issue {issue.id}")
        self._issues[issue.id] = (project_id, issue)
        self._cards.hold(project_id, issue.id, "issue", issue.title, issue.status)
        for card_id in blocks:
            self._cards.block(card_id, issue.id)

    def blocks(self, issue_id: str) -> tuple[BlockedCard, ...]:
        return tuple(BlockedCard(id=entity_id, title=node.title) for entity_id, node in sorted(self._cards.graph().items())
                     if node.kind == "card" and issue_id in node.blocked_by)
```

- [ ] In `tests/modules/board/builders.py`, change the `published` import to
  `from unlit.modules.board.domain.published import BlockedCard, Blocker, Card, CardDetail, Issue, IssueDetail, Owner`. After `GHOST = ...`, add:

```python
IA_ID = "9a9a9a9a-9a9a-49a9-89a9-9a9a9a9a9a9a"
```

  Then append:

```python
def an_issue_value(
    id: str = I1_ID,
    title: str = "t",
    body: str | None = None,
    status: str = "open",
    close_reason: str | None = None,
    created_at: str = OLD,
    updated_at: str | None = None,
) -> Issue:
    return Issue(id=id, title=title, body=body, status=status, close_reason=close_reason, created_at=created_at,
                 updated_at=created_at if updated_at is None else updated_at)


def an_issue_detail(issue: Issue, owner: Owner = HOME, blocks: tuple[BlockedCard, ...] = ()) -> IssueDetail:
    return IssueDetail(issue=issue, owner=owner, blocks=blocks)
```

- [ ] Replace `tests/modules/board/application/helpers.py` with:

```python
from collections.abc import Iterable
from datetime import datetime
from uuid import UUID

from tests.fakes.fake_card_repo import FakeCardRepo
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_current_project import FakeCurrentProject
from tests.fakes.fake_id_source import FakeIdSource
from tests.fakes.fake_issue_repo import FakeIssueRepo
from tests.modules.board.builders import AN_ID, AWAY, HOME, NOW
from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.application.services.card_service import CardService
from unlit.modules.board.application.services.issue_service import IssueService
from unlit.modules.board.domain.published import Card, Issue, Owner


def controller(
    owners: Iterable[Owner] = (HOME, AWAY),
    cards: Iterable[tuple[str, Card]] = (),
    current: Owner | None = HOME,
    now: datetime = NOW,
    ids: tuple[UUID, ...] = (AN_ID,),
    edges: Iterable[tuple[str, str]] = (),
    others: Iterable[tuple[str, str, str, str, str | None]] = (),
    issues: Iterable[tuple[str, Issue]] = (),
) -> BoardController:
    repo = FakeCardRepo(owners, cards, edges, others)
    project, clock, source = FakeCurrentProject(current), FakeClock(now), FakeIdSource(*ids)
    issue_service = IssueService(FakeIssueRepo(repo, issues), repo, project, clock, source)
    return BoardController(CardService(repo, project, clock, source), issue_service)
```

  (The shared `FakeIdSource` means a card and an issue never get the same id in one test.)

### Step 1.6: The open use case — failing table

- [ ] Run `uv run xarch where tests/modules/board/application/test_open_issue.py`.
- [ ] Create `tests/modules/board/application/test_open_issue.py`:

```python
"""Use case: open an issue in the current project, optionally blocking cards of any project."""
from dataclasses import replace
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import (
    AN_ID,
    AWAY,
    C1_ID,
    C2_ID,
    D1_DOC,
    D1_ID,
    F1_ID,
    GHOST,
    HOME,
    IA_ID,
    NOW,
    UNKNOWN,
    a_card,
    a_detail,
    an_issue_detail,
    an_issue_value,
)
from unlit.modules.board.contract import (
    BlockedCard,
    Blocker,
    Missing,
    NextCards,
    Opened,
    OpenIssue,
    Outside,
    Ready,
    ShowCard,
    Shown,
)

HERE = Path("/r/home")
ELSEWHERE = Path("/elsewhere")
NEW = an_issue_value(id=str(AN_ID), title="Grammar ambiguity", body="details", created_at=NOW.isoformat())
Q = replace(NEW, title="q", body=None)
C1 = a_card(id=C1_ID, title="Work")
C2 = a_card(id=C2_ID, title="Other")
F1 = a_card(id=F1_ID, title="Far")
IA = an_issue_value(id=IA_ID, title="Far issue")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, OpenIssue(HERE, "Grammar ambiguity", "details", ()), Opened(an_issue_detail(NEW)),
                 id="an issue with a body is open, stamped now, owned here (brd test_issues.py:15)"),
    pytest.param({}, OpenIssue(HERE, "t", None, ()), Opened(an_issue_detail(replace(NEW, title="t", body=None))),
                 id="no body is None"),
    pytest.param({}, OpenIssue(HERE, "", "", ()), Opened(an_issue_detail(replace(NEW, title="", body=""))),
                 id="an empty title and body are kept as given"),
    pytest.param({"cards": ((HOME.id, C1),)}, OpenIssue(HERE, "q", None, (C1_ID,)),
                 Opened(an_issue_detail(Q, blocks=(BlockedCard(C1_ID, "Work"),))), id="blocks a card (brd test_issues.py:51)"),
    pytest.param({"cards": ((AWAY.id, F1),)}, OpenIssue(HERE, "q", None, (F1_ID,)),
                 Opened(an_issue_detail(Q, HOME, (BlockedCard(F1_ID, "Far"),))),
                 id="blocks another project's card and is owned here (brd test_project_scope.py:399, test_cli.py:1119)"),
    pytest.param({"cards": ((HOME.id, C1), (HOME.id, C2))}, OpenIssue(HERE, "q", None, (C2_ID, C1_ID, C2_ID)),
                 Opened(an_issue_detail(Q, blocks=(BlockedCard(C1_ID, "Work"), BlockedCard(C2_ID, "Other")))),
                 id="repeated ids kept once, ascending by id (brd test_issues.py:110)"),
    pytest.param({"cards": ((HOME.id, C1),), "current": None}, OpenIssue(ELSEWHERE, "q", None, (C1_ID,)), Outside("/elsewhere"),
                 id="outside every project"),
    pytest.param({"current": None}, OpenIssue(ELSEWHERE, "q", None, (GHOST,)), Outside("/elsewhere"),
                 id="outside wins over a bad id"),
    pytest.param({}, OpenIssue(HERE, "q", None, (GHOST,)), Missing(GHOST),
                 id="an unknown id (brd test_cli_issues.py:52, test_issues.py:58)"),
    pytest.param({"cards": ((HOME.id, C1),), "issues": ((AWAY.id, IA),)}, OpenIssue(HERE, "q", None, (C1_ID, IA_ID)),
                 Missing(IA_ID), id="an issue id is no card (brd test_project_scope.py:420 foreign_issue)"),
    pytest.param({"cards": ((HOME.id, C1),), "others": (D1_DOC,)}, OpenIssue(HERE, "q", None, (C1_ID, D1_ID)), Missing(D1_ID),
                 id="a document id is no card (brd test_project_scope.py:420 foreign_document)"),
    pytest.param({}, OpenIssue(HERE, "q", None, (GHOST, UNKNOWN)), Missing(GHOST), id="the first bad id is named"),
    pytest.param({"cards": ((HOME.id, C1),)}, OpenIssue(HERE, "q", None, (C1_ID[:8],)), Missing(C1_ID[:8]),
                 id="a prefix is no id"),
    pytest.param({}, OpenIssue(HERE, "q", None, ("",)), Missing(""), id="an empty id is no card"),
])
def test_open_issue(given, when, then):
    assert controller(**given).open_issue(when) == then


def test_a_refused_open_writes_nothing():
    board = controller(cards=((HOME.id, C1),), issues=((AWAY.id, IA),))
    board.open_issue(OpenIssue(HERE, "q", None, (C1_ID, GHOST)))
    shown = (board.show(ShowCard(HERE, C1_ID)), board.show(ShowCard(HERE, str(AN_ID))))
    assert shown == (Shown(a_detail(C1)), Missing(str(AN_ID)))


def test_an_opened_issue_holds_back_the_card_it_blocks():
    board = controller(cards=((HOME.id, C1),))
    board.open_issue(OpenIssue(HERE, "q", None, (C1_ID,)))
    held = Shown(a_detail(C1, status="blocked", blockers=(Blocker(str(AN_ID), "issue", HOME, "q", "open", False),)))
    assert (board.show(ShowCard(HERE, C1_ID)), board.next_cards(NextCards(HERE, None, None))) == (held, Ready(()))
```

- [ ] Run: `uv run pytest tests/modules/board/application/test_open_issue.py -q`
  Expected: FAIL (collection error), `ModuleNotFoundError: No module named 'unlit.modules.board.application.services.issue_service'` (raised from the helpers import).

### Step 1.7: Port, service, contract, controller — implement

- [ ] Run `uv run xarch where unlit/modules/board/application/ports/issue_repo.py` and `uv run xarch where unlit/modules/board/application/services/issue_service.py`.
- [ ] Create `unlit/modules/board/application/ports/issue_repo.py`:

```python
from collections.abc import Sequence
from typing import Protocol

from unlit.modules.board.domain.published import BlockedCard, Issue


class IssueRepo(Protocol):
    def open(self, project_id: str, issue: Issue, blocks: Sequence[str] = ()) -> None:
        """Store `issue` as an entity of the project whose id is `project_id`, with an edge saying each card of `blocks`
        is blocked by it, all in one atomic step: the entity, the issue and every edge, or nothing, a refused edge (a
        card given twice, an id that is no entity) raising."""
        ...

    def blocks(self, issue_id: str) -> tuple[BlockedCard, ...]:
        """The cards, of any project, that the issue whose id is `issue_id` blocks, ascending by card id; `()` when
        there are none. Reads only."""
        ...
```

- [ ] Create `unlit/modules/board/application/services/issue_service.py`:

```python
from collections.abc import Sequence
from pathlib import Path

from unlit.kernel.identifiers import IdSource
from unlit.kernel.time import Clock
from unlit.modules.board.application.logic.required_project import required_project
from unlit.modules.board.application.ports.card_repo import CardRepo
from unlit.modules.board.application.ports.current_project import CurrentProject
from unlit.modules.board.application.ports.issue_repo import IssueRepo
from unlit.modules.board.domain.errors import CardNotFound
from unlit.modules.board.domain.published import Issue, IssueDetail, Owner


class IssueService:
    def __init__(self, issues: IssueRepo, cards: CardRepo, current: CurrentProject, clock: Clock, ids: IdSource) -> None:
        self._issues = issues
        self._cards = cards
        self._current = current
        self._clock = clock
        self._ids = ids

    def open(self, cwd: Path, title: str, body: str | None, blocks: Sequence[str]) -> IssueDetail:
        project = self._project(cwd)
        card_ids = tuple(dict.fromkeys(blocks))
        for card_id in card_ids:
            if self._cards.get(card_id) is None:
                raise CardNotFound(card_id)
        now = self._clock.now().isoformat()
        issue = Issue(id=str(self._ids.new()), title=title, body=body, status="open", close_reason=None, created_at=now,
                      updated_at=now)
        self._issues.open(project.id, issue, card_ids)
        return self._detail(issue, project)

    def _project(self, cwd: Path) -> Owner:
        return required_project(str(cwd), self._current.at(cwd))

    def _detail(self, issue: Issue, owner: Owner) -> IssueDetail:
        return IssueDetail(issue=issue, owner=owner, blocks=self._issues.blocks(issue.id))
```

- [ ] Append to `unlit/modules/board/contract/commands.py`:

```python
@dataclass(frozen=True)
class OpenIssue:
    cwd: Path
    title: str
    body: str | None
    blocks: tuple[str, ...]
```

- [ ] In `unlit/modules/board/contract/results.py`, change the import to
  `from unlit.modules.board.domain.published import CardDetail, CardTree, IssueDetail, Owner`. Add after `Looped`:

```python
@dataclass(frozen=True)
class Opened:
    detail: IssueDetail
```

  and after the last union line:

```python
OpenIssueResult = Opened | Outside | Missing
```

- [ ] In `unlit/modules/board/contract/__init__.py`: add `OpenIssue` to the commands import; add `Opened` and `OpenIssueResult` to the results import (keep each list sorted the way ruff `I` wants). Change the published import to
  `from unlit.modules.board.domain.published import BlockedCard, Blocker, Card, CardDetail, CardTree, Issue, IssueDetail, Owner`. Add to `__all__`: `"OpenIssue"` after `"NextCards"`, `"Opened"` after `"Ready"`, `"OpenIssueResult"` after `"NextCardsResult"`, and `"BlockedCard"`, `"Issue"`, `"IssueDetail"` after `"CardTree"`.
- [ ] In `unlit/modules/board/application/controller.py`, add the import
  `from unlit.modules.board.application.services.issue_service import IssueService`. Add `Opened`, `OpenIssue` and `OpenIssueResult` to the contract import (sorted). Replace the constructor and add the method at the end of the class:

```python
    def __init__(self, service: CardService, issues: IssueService) -> None:
        self._service = service
        self._issues = issues
```

```python
    def open_issue(self, cmd: OpenIssue) -> OpenIssueResult:
        try:
            detail = self._issues.open(cmd.cwd, cmd.title, cmd.body, cmd.blocks)
        except NoCurrentProject as error:
            return Outside(error.start)
        except CardNotFound as error:
            return Missing(error.card_id)
        return Opened(detail)
```

- [ ] Run: `uv run pytest tests/modules/board -q` → PASS (the open table, both plain tests, and every existing use case).

### Step 1.8: Adapter — failing tests

- [ ] Run `uv run xarch where unlit/modules/board/adapters/db_issue_repo.py` and `uv run xarch where tests/modules/board/adapters/test_db_issue_repo.py`.
- [ ] Create `tests/modules/board/adapters/test_db_issue_repo.py`:

```python
import sqlite3
from pathlib import Path

import pytest

from unlit.modules.board.adapters.db_card_repo import DbCardRepo
from unlit.modules.board.adapters.db_issue_repo import DbIssueRepo
from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import BlockedCard, Card, Issue, Owner
from unlit.platform.sql.client import Migration, SqliteClient
from unlit.platform.sql.tables.blocked_by import BLOCKED_BY
from unlit.platform.sql.tables.cards import CARDS
from unlit.platform.sql.tables.comments import COMMENTS
from unlit.platform.sql.tables.documents import DOCUMENTS
from unlit.platform.sql.tables.entities import ENTITIES
from unlit.platform.sql.tables.issues import ISSUES
from unlit.platform.sql.tables.projects import PROJECTS
from unlit.platform.sql.tables.refs import REFS
from unlit.platform.sql.tables.tags import TAGS

HOME = Owner(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", name="home")
AWAY = Owner(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away")
UNKNOWN = "0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d"
STAMP = "2026-11-28T20:10:15.123456+00:00"
ISSUE = Issue(id="91919191-9191-4919-8919-919191919191", title="Grammar ambiguity", body="details", status="open",
              close_reason=None, created_at=STAMP, updated_at=STAMP)
BARE = Issue(id="92929292-9292-4929-8929-929292929292", title="", body=None, status="open", close_reason=None,
             created_at=STAMP, updated_at=STAMP)


def _card(id: str, title: str) -> Card:
    return Card(id=id, title=title, description=None, status="todo", parent_id=None, created_at=STAMP, updated_at=STAMP)


LOW = _card("c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1", "Low")
HIGH = _card("c9c9c9c9-c9c9-4c9c-8c9c-c9c9c9c9c9c9", "High")
FAR = _card("e1e1e1e1-e1e1-4e1e-8e1e-e1e1e1e1e1e1", "Far")


def _plain(path: Path, sql: str, *parameters: object) -> list[tuple]:
    connection = sqlite3.connect(path)
    try:
        return connection.execute(sql, parameters).fetchall()
    finally:
        connection.close()


def _rows(path: Path) -> tuple[list[tuple], list[tuple], list[tuple]]:
    return (_plain(path, "SELECT id, kind, project_id FROM entities WHERE kind = 'issue' ORDER BY id"),
            _plain(path, "SELECT id FROM issues ORDER BY id"),
            _plain(path, "SELECT card_id, blocks_on_id FROM blocked_by ORDER BY card_id"))


@pytest.fixture
def path(tmp_path: Path) -> Path:
    return tmp_path / "unlit.db"


@pytest.fixture
def client(path: Path) -> SqliteClient:
    client = SqliteClient(path, (Migration(1, (*PROJECTS, *ENTITIES, *CARDS, *ISSUES, *DOCUMENTS, *BLOCKED_BY, *REFS, *COMMENTS,
                                               *TAGS)),))
    with client.connect() as connection:
        connection.executemany(
            "INSERT INTO projects (id, name, root_path, created_at) VALUES (?, ?, ?, '2026-01-02T03:04:05+00:00')",
            [(HOME.id, HOME.name, "/r/home"), (AWAY.id, AWAY.name, "/r/away")],
        )
        connection.commit()
    return client


@pytest.fixture
def cards(client: SqliteClient) -> DbCardRepo:
    repo = DbCardRepo(client)
    repo.add(HOME.id, HIGH)
    repo.add(HOME.id, LOW)
    repo.add(AWAY.id, FAR)
    return repo


@pytest.fixture
def repo(client: SqliteClient, cards: DbCardRepo) -> DbIssueRepo:
    return DbIssueRepo(client)


def test_open_writes_the_entity_of_its_project_and_the_issue_row_seen_by_a_plain_connection(repo: DbIssueRepo, path: Path):
    repo.open(HOME.id, ISSUE)
    entity = _plain(path, "SELECT kind, project_id FROM entities WHERE id = ?", ISSUE.id)
    row = _plain(path, "SELECT title, body, status, close_reason, created_at, updated_at FROM issues WHERE id = ?", ISSUE.id)
    assert (entity, row) == ([("issue", HOME.id)], [("Grammar ambiguity", "details", "open", None, STAMP, STAMP)])


def test_open_with_blocks_writes_one_edge_per_card(repo: DbIssueRepo, path: Path):
    repo.open(HOME.id, ISSUE, (HIGH.id, FAR.id, LOW.id))
    assert _rows(path)[2] == [(LOW.id, ISSUE.id), (HIGH.id, ISSUE.id), (FAR.id, ISSUE.id)]


def test_blocks_answers_the_cards_ascending_by_id_with_their_titles_another_projects_included(repo: DbIssueRepo):
    repo.open(HOME.id, ISSUE, (HIGH.id, FAR.id, LOW.id))
    assert repo.blocks(ISSUE.id) == (BlockedCard(LOW.id, "Low"), BlockedCard(HIGH.id, "High"), BlockedCard(FAR.id, "Far"))


def test_blocks_of_an_issue_blocking_nothing_is_empty(repo: DbIssueRepo):
    repo.open(HOME.id, BARE)
    assert repo.blocks(BARE.id) == ()


def test_the_card_graph_sees_the_opened_issue_and_its_edge(repo: DbIssueRepo, cards: DbCardRepo):
    repo.open(HOME.id, ISSUE, (FAR.id,))
    graph = cards.graph()
    assert (graph[ISSUE.id], graph[FAR.id].blocked_by) == (Node(kind="issue", title="Grammar ambiguity", owner=HOME, status="open"),
                                                           (ISSUE.id,))


def test_open_with_a_card_given_twice_raises_and_writes_nothing(repo: DbIssueRepo, path: Path):
    with pytest.raises(sqlite3.IntegrityError):
        repo.open(HOME.id, ISSUE, (LOW.id, LOW.id))
    assert _rows(path) == ([], [], [])


def test_open_with_an_id_that_is_no_entity_raises_writes_nothing_and_leaves_no_lock(repo: DbIssueRepo, path: Path):
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        repo.open(HOME.id, ISSUE, (LOW.id, UNKNOWN))
    before = _rows(path)
    repo.open(HOME.id, BARE)
    assert (before, _rows(path)[1]) == (([], [], []), [(BARE.id,)])
```

- [ ] Run: `uv run pytest tests/modules/board/adapters/test_db_issue_repo.py -q`
  Expected: FAIL, `ModuleNotFoundError: No module named 'unlit.modules.board.adapters.db_issue_repo'`.

### Step 1.9: Adapter — implement

- [ ] Create `unlit/modules/board/adapters/db_issue_repo.py`:

```python
from collections.abc import Sequence

from unlit.modules.board.domain.published import BlockedCard, Issue
from unlit.platform.sql.client import SqliteClient

_COLUMNS = "id, title, body, status, close_reason, created_at, updated_at"


class DbIssueRepo:
    def __init__(self, client: SqliteClient) -> None:
        self._client = client

    def open(self, project_id: str, issue: Issue, blocks: Sequence[str] = ()) -> None:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                connection.execute("INSERT INTO entities (id, kind, project_id) VALUES (?, 'issue', ?)", (issue.id, project_id))
                connection.execute(
                    f"INSERT INTO issues ({_COLUMNS}) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (issue.id, issue.title, issue.body, issue.status, issue.close_reason, issue.created_at, issue.updated_at),
                )
                connection.executemany(
                    "INSERT INTO blocked_by (card_id, blocks_on_id) VALUES (?, ?)", [(card_id, issue.id) for card_id in blocks]
                )
                connection.commit()
            except BaseException:
                connection.rollback()
                raise

    def blocks(self, issue_id: str) -> tuple[BlockedCard, ...]:
        with self._client.connect() as connection:
            rows = connection.execute(
                "SELECT cards.id, cards.title FROM blocked_by JOIN cards ON cards.id = blocked_by.card_id "
                "WHERE blocked_by.blocks_on_id = ? ORDER BY cards.id",
                (issue_id,),
            ).fetchall()
        return tuple(BlockedCard(id=row["id"], title=row["title"]) for row in rows)
```

- [ ] Run: `uv run pytest tests/modules/board/adapters/test_db_issue_repo.py -q` → PASS.

### Step 1.10: CLI — failing rendering tests

- [ ] Run `uv run xarch where unlit/cli/commands/issues.py` and `uv run xarch where tests/cli/commands/test_issues.py`.
- [ ] Create `tests/cli/commands/test_issues.py`:

```python
import json
import re
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.contract import BlockedCard, Issue, IssueDetail, Missing, Opened, OpenIssue, Outside, Owner

AWAY = Owner(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away")
STAMP = "2026-11-28T20:10:15.123456+00:00"
ISSUE = Issue(id="91919191-9191-4919-8919-919191919191", title="Grammar ambiguity", body="details", status="open",
              close_reason=None, created_at=STAMP, updated_at=STAMP)
KEYS = ["id", "kind", "title", "body", "status", "close_reason", "blocks", "created_at", "updated_at", "comments", "refs",
        "referenced_by"]
DETAIL = {"id": ISSUE.id, "kind": "issue", "title": "Grammar ambiguity", "body": "details", "status": "open", "close_reason": None,
          "blocks": [], "created_at": STAMP, "updated_at": STAMP, "comments": [], "refs": [], "referenced_by": []}
NOT_ABOVE = "no registered project at or above /r/x; run `unlit init` there"
FLAGS = ["--pretty", "--human"]


def _error(type: str, message: str) -> str:
    return json.dumps({"ok": False, "error": {"type": type, "message": message}}) + "\n"


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


def _board(**answers) -> Mock:
    return Mock(spec=BoardController, **answers)


def _d(issue: Issue, *blocks: BlockedCard) -> IssueDetail:
    return IssueDetail(issue, AWAY, blocks)


def test_an_opened_issue_is_one_line_of_its_detail_in_order_with_no_project(client):
    shown = client(board=_board(open_issue=lambda cmd: Opened(_d(ISSUE))))(["issue", "open", "--title", "x"]).output
    document = json.loads(shown)
    assert (shown.count("\n"), list(document), list(document["data"]), document) == (
        1, ["ok", "data"], KEYS, {"ok": True, "data": DETAIL})


def test_an_opened_issue_lists_the_ids_of_the_cards_it_blocks_in_their_order(client):
    result = Opened(_d(ISSUE, BlockedCard("a1", "A"), BlockedCard("b1", "B")))
    shown = client(board=_board(open_issue=lambda cmd: result))(["issue", "open", "--title", "x"]).output
    assert json.loads(shown)["data"]["blocks"] == ["a1", "b1"]


def test_a_non_ascii_title_is_escaped_in_json(client):
    result = Opened(_d(replace(ISSUE, title="café ✓")))
    shown = client(board=_board(open_issue=lambda cmd: result))(["issue", "open", "--title", "x"]).output
    assert '"title": "caf\\u00e9 \\u2713"' in shown


@pytest.mark.parametrize("result, shown", [
    pytest.param(Outside("/r/x"), _error("ProjectNotFoundError", NOT_ABOVE), id="outside every project"),
    pytest.param(Missing("nope"), _error("CardNotFoundError", "no card with id nope"),
                 id="a blocked id that is no card (brd core.py:160)"),
])
def test_open(client, result, shown):
    assert client(board=_board(open_issue=lambda cmd: result))(["issue", "open", "--title", "x"]).output == shown


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, shown", [
    pytest.param(Opened(_d(ISSUE)), str(DETAIL) + "\n", id="the python text of the detail, no renderer in brd"),
    pytest.param(Outside("/r/x"), f"Error (ProjectNotFoundError): {NOT_ABOVE}\n", id="outside every project"),
    pytest.param(Missing("nope"), "Error (CardNotFoundError): no card with id nope\n", id="a blocked id that is no card"),
])
def test_pretty_open(client, flag, result, shown):
    assert client(board=_board(open_issue=lambda cmd: result))(["issue", "open", "--title", "x", flag]).output == shown


@pytest.mark.parametrize("args, sent", [
    pytest.param(["--title", "T"], lambda cwd: OpenIssue(cwd, "T", None, ()), id="a title only"),
    pytest.param(["--title", "T", "--body", "B", "--blocks", "a", "--blocks", "b"], lambda cwd: OpenIssue(cwd, "T", "B", ("a", "b")),
                 id="a body and two blocked ids in order"),
    pytest.param(["--blocks", "a", "--title", "T", "--blocks", "a"], lambda cwd: OpenIssue(cwd, "T", None, ("a", "a")),
                 id="a repeated id is sent as given, de-duplication is the service's"),
    pytest.param(["--title", "", "--body", ""], lambda cwd: OpenIssue(cwd, "", "", ()), id="empty texts are sent"),
    pytest.param(["--human", "--title", "T"], lambda cwd: OpenIssue(cwd, "T", None, ()), id="the flag sends the same command"),
])
def test_open_sends_the_resolved_working_directory_and_what_was_given(client, tmp_path: Path, monkeypatch, args, sent):
    monkeypatch.chdir(tmp_path)
    board = _board(open_issue=Mock(return_value=Opened(_d(ISSUE))))
    client(board=board)(["issue", "open", *args])
    assert board.open_issue.call_args.args == (sent(tmp_path.resolve()),)


@pytest.mark.parametrize("args, named", [
    pytest.param(["issue", "open"], "--title", id="without a title"),
    pytest.param(["issue", "open", "--title", "T", "--ref", "x"], "--ref", id="--ref is no option here"),
])
def test_open_with_a_usage_error_does_not_ask_the_controller(client, args, named):
    board = _board()
    result = client(board=board)(args)
    assert named in _plain(result.output)
    board.open_issue.assert_not_called()


def test_the_issue_group_help_names_itself_and_open(client):
    shown = _plain(client()(["issue", "--help"]).output)
    assert ("Track bugs, questions, and findings." in shown, "open" in shown, "Open an issue." in shown) == (True, True, True)


def test_open_help_explains_its_options(client):
    shown = _plain(client()(["issue", "open", "--help"]).output)
    texts = ("Open an issue.", "Issue title.", "Issue body; may contain [].",
             "Id of a card it blocks while open (repeatable).", "Human-readable output.")
    flags = ("--title", "--body", "--blocks", "--pretty", "--human")
    assert ([flag in shown for flag in flags], [text in shown for text in texts]) == ([True] * 5, [True] * 5)
```

- [ ] Run: `uv run pytest tests/cli/commands/test_issues.py -q`
  Expected: FAIL. `issue` is no command yet, so each test answers Typer's "No such command 'issue'" and its assertions fail.

### Step 1.11: CLI — implement

- [ ] In `unlit/cli/commands/board.py`:
  - Rename `_outside` to `outside` in its definition and at every call site (all `_outside(` → `outside(`). It is now imported by `issues.py`, and a name imported across files has no leading `_`.
  - Add `IssueDetail` to the contract import (sorted).
  - Add after `_detail`:

```python
def issue_detail(detail: IssueDetail) -> dict[str, object]:
    """The issue detail as every issue command answers it, keys in `brd`'s order; `show` adds `project`."""
    issue = detail.issue
    return {
        "id": issue.id,
        "kind": "issue",
        "title": issue.title,
        "body": issue.body,
        "status": issue.status,
        "close_reason": issue.close_reason,
        "blocks": [card.id for card in detail.blocks],
        "created_at": issue.created_at,
        "updated_at": issue.updated_at,
        "comments": [],
        "refs": [],
        "referenced_by": [],
    }
```

- [ ] Create `unlit/cli/commands/issues.py`:

```python
from pathlib import Path

import typer

from unlit.cli.commands.board import issue_detail, outside
from unlit.cli.dependencies import board_controller
from unlit.cli.terminal import refuse, render
from unlit.modules.board.contract import Missing, Opened, OpenIssue, Outside

app = typer.Typer(help="Track bugs, questions, and findings.", no_args_is_help=True)

_Title = typer.Option(..., "--title", help="Issue title.")
_Body = typer.Option(None, "--body", help="Issue body; may contain [[links]].")
_Blocks = typer.Option([], "--blocks", help="Id of a card it blocks while open (repeatable).")
_Pretty = typer.Option(False, "--pretty", "--human", help="Human-readable output.")


@app.command(name="open")
def open_issue(
    ctx: typer.Context,
    title: str = _Title,
    body: str | None = _Body,
    blocks: list[str] = _Blocks,
    pretty: bool = _Pretty,
) -> None:
    """Open an issue."""
    match board_controller(ctx).open_issue(OpenIssue(Path.cwd().resolve(), title, body, tuple(blocks))):
        case Opened(detail):
            render(issue_detail(detail), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Missing(card_id):
            refuse("CardNotFoundError", f"no card with id {card_id}", pretty=pretty)
```

- [ ] In `unlit/bootstrap/app.py`, add the imports `from unlit.cli.commands import issues as issues_commands` (after `board as board_commands`), `from unlit.modules.board.adapters.db_issue_repo import DbIssueRepo` and `from unlit.modules.board.application.services.issue_service import IssueService` (keep them sorted). Replace line 47 (`board = BoardController(...)`) with:

```python
    cards = DbCardRepo(store)
    current = ProjectsCurrentProject(projects)
    issues = IssueService(DbIssueRepo(store), cards, current, SystemClock(), RandomIds())
    board = BoardController(CardService(cards, current, SystemClock(), RandomIds()), issues)
```

  and after `board_commands.register(cli)` add:

```python
    cli.add_typer(issues_commands.app, name="issue")
```

- [ ] In `tests/cli/conftest.py`, add `from unlit.cli.commands import issues as issues_commands` (sorted) and, after `board_commands.register(cli)`:

```python
        cli.add_typer(issues_commands.app, name="issue")
```

- [ ] Run: `uv run pytest tests/cli -q` → PASS (the new file and every existing rendering test).

### Step 1.12: Acceptance — failing, then passing

- [ ] Run `uv run xarch where tests/acceptance/test_issues.py`.
- [ ] Create `tests/acceptance/test_issues.py`:

```python
import ast
import json
import sqlite3
from datetime import datetime
from pathlib import Path
from uuid import UUID

import pytest

from unlit.bootstrap.settings import Settings

ISSUE_KEYS = ["id", "kind", "title", "body", "status", "close_reason", "blocks", "created_at", "updated_at", "comments", "refs",
              "referenced_by"]
SEEDED = "2026-01-02T03:04:05+00:00"


def _data(result) -> dict:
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


def _issue_by_sql(settings: Settings, project_id: str, status: str = "open", close_reason: str | None = None,
                  title: str = "An issue") -> str:
    issue_id = "91919191-9191-4919-8919-919191919191"
    _sql(settings, "INSERT INTO entities (id, kind, project_id) VALUES (?, 'issue', ?)", issue_id, project_id)
    _sql(settings, "INSERT INTO issues (id, title, status, close_reason, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
         issue_id, title, status, close_reason, SEEDED, SEEDED)
    return issue_id


def _document_by_sql(settings: Settings, project_id: str) -> str:
    document_id = "d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0"
    _sql(settings, "INSERT INTO entities (id, kind, project_id) VALUES (?, 'document', ?)", document_id, project_id)
    _sql(settings, "INSERT INTO documents (id, project_id, title, source_path, stem, content_hash, created_at, updated_at) "
                   "VALUES (?, ?, 'Notes', 'docs/notes.md', 'notes', 'h', ?, ?)", document_id, project_id, SEEDED, SEEDED)
    return document_id


def _project(client, folder: Path, monkeypatch) -> dict:
    folder.mkdir(parents=True)
    monkeypatch.chdir(folder)
    return _data(client(["init"]))


@pytest.fixture
def home(client, tmp_path: Path, monkeypatch) -> dict:
    return _project(client, tmp_path / "home", monkeypatch)


def test_issue_open_answers_an_open_issue_with_its_detail(client, home):
    issue = _data(client(["issue", "open", "--title", "Grammar ambiguity", "--body", "details"]))
    assert (list(issue), issue["kind"], issue["title"], issue["body"], issue["status"], issue["close_reason"]) == (
        ISSUE_KEYS, "issue", "Grammar ambiguity", "details", "open", None)
    assert (str(UUID(issue["id"], version=4)), issue["created_at"] == issue["updated_at"]) == (issue["id"], True)
    assert datetime.fromisoformat(issue["created_at"]).tzinfo is not None
    assert [issue[key] for key in ISSUE_KEYS[9:]] == [[], [], []]


def test_issue_open_keeps_a_title_and_body_exactly_as_given(client, settings, home):
    title = 'say "hi" \\ café ✓'
    issue = _data(client(["issue", "open", "--title", title, "--body", "line one\nline two"]))
    empty = _data(client(["issue", "open", "--title", "", "--body", ""]))
    stored = _sql(settings, "SELECT title, body FROM issues WHERE id IN (?, ?) ORDER BY title", issue["id"], empty["id"])
    assert ((issue["title"], issue["body"]), (empty["title"], empty["body"]), stored) == (
        (title, "line one\nline two"), ("", ""), [("", ""), (title, "line one\nline two")])


def test_issue_open_from_a_subfolder_lands_in_the_project(client, settings, tmp_path: Path, monkeypatch, home):
    deep = tmp_path / "home" / "sub" / "deeper"
    deep.mkdir(parents=True)
    monkeypatch.chdir(deep)
    issue = _data(client(["issue", "open", "--title", "Deep"]))
    assert _sql(settings, "SELECT project_id FROM entities WHERE id = ?", issue["id"]) == [(home["id"],)]


def test_issue_open_blocking_a_card_holds_it_back(client, home):
    card = _data(client(["add", "--title", "Work"]))["id"]
    issue = _data(client(["issue", "open", "--title", "Q", "--blocks", card, "--blocks", card]))
    shown = _data(client(["show", card]))
    assert (issue["blocks"], shown["status"], shown["blocked_by"], _data(client(["next"]))) == ([card], "blocked", [issue["id"]], [])


def test_issue_open_blocking_an_unknown_id_is_refused_and_writes_nothing(client, settings, home):
    card = _data(client(["add", "--title", "Work"]))["id"]
    error = _error(client(["issue", "open", "--title", "Q", "--blocks", card, "--blocks", "ghost"]))
    assert (error, _sql(settings, "SELECT id FROM issues"), _data(client(["show", card]))["blocked_by"]) == (
        {"type": "CardNotFoundError", "message": "no card with id ghost"}, [], [])


@pytest.mark.parametrize("seed, kept", [
    pytest.param(_issue_by_sql, 1, id="an issue id (brd test_project_scope.py:420 foreign_issue)"),
    pytest.param(_document_by_sql, 0, id="a document id (brd test_project_scope.py:420 foreign_document)"),
])
def test_issue_open_blocking_what_is_no_card_is_refused_and_writes_nothing(client, settings, home, seed, kept):
    entity_id = seed(settings, home["id"])
    error = _error(client(["issue", "open", "--title", "Q", "--blocks", entity_id]))
    assert (error, len(_sql(settings, "SELECT id FROM issues"))) == (
        {"type": "CardNotFoundError", "message": f"no card with id {entity_id}"}, kept)


def test_issue_open_blocking_another_projects_card_is_owned_here_and_holds_it_back(client, settings, tmp_path: Path, monkeypatch,
                                                                                   home):
    _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "Far"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    issue = _data(client(["issue", "open", "--title", "Q", "--blocks", far]))
    owner = _sql(settings, "SELECT project_id FROM entities WHERE id = ?", issue["id"])
    assert (owner, issue["blocks"], _data(client(["show", far]))["status"]) == ([(home["id"],)], [far], "blocked")


def test_issue_open_outside_every_project_is_refused_and_writes_nothing(client, settings, tmp_path: Path, monkeypatch, home):
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    monkeypatch.chdir(folder)
    message = f"no registered project at or above {folder.resolve()}; run `unlit init` there"
    assert (_error(client(["issue", "open", "--title", "Q"])), _sql(settings, "SELECT id FROM issues")) == (
        {"type": "ProjectNotFoundError", "message": message}, [])


def test_issue_open_without_a_title_is_a_usage_error(client, home):
    result = client(["issue", "open"])
    assert (result.exit_code, result.stdout) == (2, "")


def test_issue_alone_shows_the_group_help(client, home):
    assert "Track bugs, questions, and findings." in client(["issue"]).output


def test_pretty_issue_open_is_the_python_text_of_its_detail(client, home):
    shown = _shown(client(["issue", "open", "--title", "Q", "--pretty"]))
    data = ast.literal_eval(shown)
    assert (shown.count("\n"), list(data), data["title"], data["status"]) == (1, ISSUE_KEYS, "Q", "open")


def test_a_pretty_refused_open_is_one_error_line(client, home):
    assert _refused(client(["issue", "open", "--title", "Q", "--blocks", "nope", "--human"])) == (
        "Error (CardNotFoundError): no card with id nope\n")
```

  (The `issue list` half of the cross-project test lands in Task 2.)
- [ ] Run: `uv run pytest tests/acceptance/test_issues.py -q` → PASS. (It was already wired in Step 1.11. If you write this file before Step 1.11, it fails with "No such command 'issue'".)

### Step 1.13: Gates and commit

- [ ] Run: `uv run pytest -q` → all pass.
- [ ] Run: `uv run ruff check` → clean.
- [ ] Run: `uv run xarch check --strict` → `OK: no violations`. If `no-duplicates`, `no-twins`, `pass-through` or `dead-code` reports anything, follow its `fix:` line. Do not loosen anything.
- [ ] Commit:

```bash
git add unlit tests
git commit -m "feat: unlit issue open, an issue of the current project blocking cards of any project, one atomic write"
```

---

## Task 2: `unlit issue list`

**Files:**
- Modify: `unlit/modules/board/domain/errors.py`, `unlit/modules/board/domain/status.py`
- Modify: `unlit/modules/board/application/ports/issue_repo.py`, `unlit/modules/board/adapters/db_issue_repo.py`, `tests/fakes/fake_issue_repo.py`
- Modify: `unlit/modules/board/application/services/issue_service.py`
- Modify: `unlit/modules/board/contract/commands.py`, `results.py`, `__init__.py`; `unlit/modules/board/application/controller.py`
- Modify: `unlit/cli/commands/issues.py`
- Test: `tests/modules/board/domain/test_status.py`, `tests/modules/board/adapters/test_db_issue_repo.py`, `tests/modules/board/application/test_list_issues.py` (create), `tests/modules/board/application/test_open_issue.py`, `tests/cli/commands/test_issues.py`, `tests/acceptance/test_issues.py`

**Interfaces:**
- Consumes: everything Task 1 produced.
- Produces:
  - `UnknownIssueStatus(status: str)` (attribute `status`).
  - `ISSUE_STATUSES = ("open", "closed")` and `IssueStatus(value: str)`, which raises `UnknownIssueStatus`.
  - `IssueRepo.in_project(project_id: str, status: str | None) -> tuple[Issue, ...]`.
  - `IssueService.list_issues(cwd: Path, status: str | None) -> tuple[IssueDetail, ...]`.
  - `ListIssues(cwd: Path, status: str | None)`, `Filed(details: tuple[IssueDetail, ...])`, `ListIssuesResult = Filed | Outside | Invalid`.
  - `BoardController.list_issues(cmd: ListIssues) -> ListIssuesResult`.
  - The `issue list` command.

### Step 2.1: Domain — failing test

- [ ] Change the imports of `tests/modules/board/domain/test_status.py` to:

```python
from unlit.modules.board.domain.errors import StatusIsDerived, UnknownIssueStatus, UnknownStatus
from unlit.modules.board.domain.status import ISSUE_STATUSES, STORED_STATUSES, IssueStatus, StoredStatus
```

  and append:

```python
def test_the_issue_statuses_are_open_and_closed():
    assert ISSUE_STATUSES == ("open", "closed")


@pytest.mark.parametrize("value", ISSUE_STATUSES)
def test_each_issue_status_builds_a_value_holding_it(value):
    assert IssueStatus(value).value == value


@pytest.mark.parametrize("value", [
    pytest.param("opne", id="a misspelling (brd test_issues.py:118)"),
    pytest.param("", id="an empty status"),
    pytest.param("Open", id="case matters"),
    pytest.param("blocked", id="a card's derived status"),
    pytest.param("todo", id="a card's stored status"),
])
def test_any_other_issue_status_is_unknown_and_names_itself(value):
    with pytest.raises(UnknownIssueStatus) as raised:
        IssueStatus(value)
    assert raised.value.status == value
```

- [ ] Run: `uv run pytest tests/modules/board/domain/test_status.py -q` → FAIL, `ImportError: cannot import name 'UnknownIssueStatus'`.

### Step 2.2: Domain — implement

- [ ] Append to `unlit/modules/board/domain/errors.py`:

```python
class UnknownIssueStatus(Exception):
    def __init__(self, status: str) -> None:
        super().__init__(status)
        self.status = status
```

- [ ] In `unlit/modules/board/domain/status.py`, change the import to
  `from unlit.modules.board.domain.errors import StatusIsDerived, UnknownIssueStatus, UnknownStatus`. Add `ISSUE_STATUSES = ("open", "closed")` under `STORED_STATUSES`, and append:

```python
@dataclass(frozen=True)
class IssueStatus:
    """A status issues may be listed by: one of `ISSUE_STATUSES`, matched exactly; any other value raises
    `UnknownIssueStatus`."""

    value: str

    def __post_init__(self) -> None:
        if self.value not in ISSUE_STATUSES:
            raise UnknownIssueStatus(self.value)
```

- [ ] Run: `uv run pytest tests/modules/board/domain/test_status.py -q` → PASS.

### Step 2.3: The list use case — failing table

- [ ] Run `uv run xarch where tests/modules/board/application/test_list_issues.py`.
- [ ] Create `tests/modules/board/application/test_list_issues.py`:

```python
"""Use case: list the current project's issues oldest first, optionally by stored status."""
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import AWAY, C1_ID, HOME, I1_ID, I2_ID, IA_ID, LATER, OLD, a_card, an_issue_detail, an_issue_value
from unlit.modules.board.contract import BlockedCard, Filed, Invalid, ListIssues, Outside

HERE = Path("/r/home")
I1 = an_issue_value(id=I1_ID, title="Older", created_at=OLD)
I2 = an_issue_value(id=I2_ID, title="Newer", created_at=LATER)
I2_CLOSED = an_issue_value(id=I2_ID, title="Closed", status="closed", close_reason="wontfix", created_at=LATER)
SAME_A = an_issue_value(id=I2_ID, title="First in", created_at=OLD)
SAME_B = an_issue_value(id=I1_ID, title="Second in", created_at=OLD)
IA = an_issue_value(id=IA_ID, title="Far", created_at=OLD)
C1 = a_card(id=C1_ID, title="Work")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, ListIssues(HERE, None), Filed(()), id="none"),
    pytest.param({"issues": ((HOME.id, I2), (HOME.id, I1))}, ListIssues(HERE, None),
                 Filed((an_issue_detail(I1), an_issue_detail(I2))), id="oldest first whatever the order given (brd test_issues.py:36)"),
    pytest.param({"issues": ((HOME.id, SAME_A), (HOME.id, SAME_B))}, ListIssues(HERE, None),
                 Filed((an_issue_detail(SAME_A), an_issue_detail(SAME_B))), id="equal times keep insertion order"),
    pytest.param({"issues": ((HOME.id, I1), (AWAY.id, IA))}, ListIssues(HERE, None), Filed((an_issue_detail(I1),)),
                 id="only this project's (brd test_project_scope.py:532, test_cli.py:1210)"),
    pytest.param({"issues": ((HOME.id, I1), (HOME.id, I2_CLOSED))}, ListIssues(HERE, "open"), Filed((an_issue_detail(I1),)),
                 id="open only"),
    pytest.param({"issues": ((HOME.id, I1), (HOME.id, I2_CLOSED))}, ListIssues(HERE, "closed"),
                 Filed((an_issue_detail(I2_CLOSED),)), id="closed only, with its reason"),
    pytest.param({"cards": ((HOME.id, C1),), "issues": ((HOME.id, I1),), "edges": ((C1_ID, I1_ID),)}, ListIssues(HERE, None),
                 Filed((an_issue_detail(I1, blocks=(BlockedCard(C1_ID, "Work"),)),)), id="the cards it blocks are listed"),
    pytest.param({"current": None}, ListIssues(Path("/elsewhere"), "opne"), Outside("/elsewhere"),
                 id="outside every project, before the status check"),
    pytest.param({"issues": ((HOME.id, I1),)}, ListIssues(HERE, "opne"), Invalid("opne"),
                 id="an unknown status (brd test_issues.py:118, test_cli_issues.py:72)"),
    pytest.param({"issues": ((HOME.id, I1),)}, ListIssues(HERE, ""), Invalid(""), id="an empty status is checked, not ignored"),
    pytest.param({"issues": ((HOME.id, I1),)}, ListIssues(HERE, "Open"), Invalid("Open"), id="case matters"),
])
def test_list_issues(given, when, then):
    assert controller(**given).list_issues(when) == then
```

- [ ] Append to `tests/modules/board/application/test_open_issue.py` (add `Filed` and `ListIssues` to its contract import):

```python
def test_a_refused_open_lists_no_issue():
    board = controller(cards=((HOME.id, C1),))
    board.open_issue(OpenIssue(HERE, "q", None, (C1_ID, GHOST)))
    assert board.list_issues(ListIssues(HERE, None)) == Filed(())
```

- [ ] Run: `uv run pytest tests/modules/board/application/test_list_issues.py tests/modules/board/application/test_open_issue.py -q`
  Expected: FAIL, `ImportError: cannot import name 'Filed' from 'unlit.modules.board.contract'`.

### Step 2.4: Port, fake, service, contract, controller — implement

- [ ] In `unlit/modules/board/application/ports/issue_repo.py`, add after `open`:

```python
    def in_project(self, project_id: str, status: str | None) -> tuple[Issue, ...]:
        """The issues of the project whose id is `project_id`, oldest `created_at` first, then in the order they were
        stored; a `status` that is not `None` keeps only the issues whose stored status equals it exactly. Reads only."""
        ...
```

- [ ] In `tests/fakes/fake_issue_repo.py`, add after `open`:

```python
    def in_project(self, project_id: str, status: str | None) -> tuple[Issue, ...]:
        mine = sorted((issue for owner_id, issue in self._issues.values() if owner_id == project_id), key=lambda issue: issue.created_at)
        return tuple(issue for issue in mine if status is None or issue.status == status)
```

  (`sorted` is stable and `self._issues` keeps insertion order, so equal times keep it.)
- [ ] In `unlit/modules/board/application/services/issue_service.py`, add `from unlit.modules.board.domain.status import IssueStatus` (sorted, after `domain.published`). Add after `open`:

```python
    def list_issues(self, cwd: Path, status: str | None) -> tuple[IssueDetail, ...]:
        project = self._project(cwd)
        if status is not None:
            IssueStatus(status)
        return tuple(self._detail(issue, project) for issue in self._issues.in_project(project.id, status))
```

- [ ] Append to `unlit/modules/board/contract/commands.py`:

```python
@dataclass(frozen=True)
class ListIssues:
    cwd: Path
    status: str | None
```

- [ ] In `unlit/modules/board/contract/results.py`, add after `Opened`:

```python
@dataclass(frozen=True)
class Filed:
    details: tuple[IssueDetail, ...]
```

  and after `OpenIssueResult`:

```python
ListIssuesResult = Filed | Outside | Invalid
```

- [ ] In `unlit/modules/board/contract/__init__.py`: import and export `ListIssues` (in `__all__` after `"OpenIssue"`), `Filed` (after `"Opened"`) and `ListIssuesResult` (after `"OpenIssueResult"`).
- [ ] In `unlit/modules/board/application/controller.py`: add `Filed`, `ListIssues` and `ListIssuesResult` to the contract import and `UnknownIssueStatus` to the errors import (sorted). Append:

```python
    def list_issues(self, cmd: ListIssues) -> ListIssuesResult:
        try:
            details = self._issues.list_issues(cmd.cwd, cmd.status)
        except NoCurrentProject as error:
            return Outside(error.start)
        except UnknownIssueStatus as error:
            return Invalid(error.status)
        return Filed(details)
```

- [ ] Run: `uv run pytest tests/modules/board -q` → PASS.

### Step 2.5: Adapter — failing tests, then implement

- [ ] Append to `tests/modules/board/adapters/test_db_issue_repo.py`:

```python
def _issue(id: str, created_at: str, status: str = "open", close_reason: str | None = None) -> Issue:
    return Issue(id=id, title="t", body=None, status=status, close_reason=close_reason, created_at=created_at,
                 updated_at=created_at)


EARLY = _issue("f1f1f1f1-f1f1-4f1f-8f1f-f1f1f1f1f1f1", "2026-11-28T20:10:01+00:00")
LATE = _issue("01010101-0101-4101-8101-010101010101", "2026-11-28T20:10:02+00:00")
TIED = _issue("02020202-0202-4202-8202-020202020202", "2026-11-28T20:10:01+00:00")
SHUT = _issue("03030303-0303-4303-8303-030303030303", "2026-11-28T20:10:03+00:00", "closed", "wontfix")
FOREIGN = _issue("04040404-0404-4404-8404-040404040404", "2026-11-28T20:10:00+00:00")


@pytest.mark.parametrize("status, then", [
    pytest.param(None, (EARLY, TIED, LATE, SHUT), id="by created_at, a tie in insertion order, not by id"),
    pytest.param("open", (EARLY, TIED, LATE), id="open only"),
    pytest.param("closed", (SHUT,), id="closed only, its reason read back"),
    pytest.param("blocked", (), id="a status no issue has"),
])
def test_in_project(repo: DbIssueRepo, status, then):
    for project_id, issue in ((HOME.id, LATE), (HOME.id, EARLY), (AWAY.id, FOREIGN), (HOME.id, SHUT), (HOME.id, TIED)):
        repo.open(project_id, issue)
    assert repo.in_project(HOME.id, status) == then


def test_a_project_with_no_issues_lists_none(repo: DbIssueRepo):
    repo.open(AWAY.id, FOREIGN)
    assert repo.in_project(HOME.id, None) == ()
```

- [ ] Run: `uv run pytest tests/modules/board/adapters/test_db_issue_repo.py -q` → FAIL, `AttributeError: 'DbIssueRepo' object has no attribute 'in_project'`.
- [ ] In `unlit/modules/board/adapters/db_issue_repo.py`, add under `_COLUMNS`:

```python
_QUALIFIED = ", ".join(f"issues.{column}" for column in _COLUMNS.split(", "))
```

  add after `open`:

```python
    def in_project(self, project_id: str, status: str | None) -> tuple[Issue, ...]:
        sql = f"SELECT {_QUALIFIED} FROM issues JOIN entities ON entities.id = issues.id WHERE entities.project_id = ?"
        parameters = [project_id]
        if status is not None:
            sql += " AND issues.status = ?"
            parameters.append(status)
        with self._client.connect() as connection:
            rows = connection.execute(f"{sql} ORDER BY issues.created_at, issues.rowid", parameters).fetchall()
        return tuple(_issue(row) for row in rows)
```

  and append at module level:

```python
def _issue(row) -> Issue:
    return Issue(
        id=row["id"],
        title=row["title"],
        body=row["body"],
        status=row["status"],
        close_reason=row["close_reason"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )
```

- [ ] Run: `uv run pytest tests/modules/board/adapters/test_db_issue_repo.py -q` → PASS.

### Step 2.6: CLI — failing rendering tests, then implement

- [ ] In `tests/cli/commands/test_issues.py`, add `Filed`, `Invalid` and `ListIssues` to the contract import, and append:

```python
CLOSED = replace(ISSUE, id="92929292-9292-4929-8929-929292929292", title="Done one", status="closed", close_reason="wontfix")
INVALID = "invalid issue status {}; use one of open, closed"


def test_listed_issues_are_one_line_of_their_details_in_order(client):
    shown = client(board=_board(list_issues=lambda cmd: Filed((_d(ISSUE), _d(CLOSED)))))(["issue", "list"]).output
    document = json.loads(shown)
    second = {**DETAIL, "id": CLOSED.id, "title": "Done one", "status": "closed", "close_reason": "wontfix"}
    assert (shown.count("\n"), [list(item) for item in document["data"]], document) == (
        1, [KEYS, KEYS], {"ok": True, "data": [DETAIL, second]})


@pytest.mark.parametrize("result, shown", [
    pytest.param(Filed(()), json.dumps({"ok": True, "data": []}) + "\n", id="no issue is an empty data list"),
    pytest.param(Outside("/r/x"), _error("ProjectNotFoundError", NOT_ABOVE), id="outside every project"),
    pytest.param(Invalid("opne"), _error("InvalidStatusError", INVALID.format("'opne'")),
                 id="an unknown status (brd issues.py:60)"),
    pytest.param(Invalid(""), _error("InvalidStatusError", INVALID.format("''")), id="an empty status, quoted"),
])
def test_list(client, result, shown):
    assert client(board=_board(list_issues=lambda cmd: result))(["issue", "list"]).output == shown


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, shown", [
    pytest.param(Filed((_d(ISSUE), _d(CLOSED))), f"{ISSUE.id}  [open]  Grammar ambiguity\n{CLOSED.id}  [closed]  Done one\n",
                 id="one line per issue, the status alone (brd test_pretty.py:45)"),
    pytest.param(Filed(()), "\n", id="no issue is one empty line"),
    pytest.param(Filed((_d(replace(ISSUE, title="café → ✓")),)), f"{ISSUE.id}  [open]  café → ✓\n", id="a non-ascii title as it is"),
    pytest.param(Outside("/r/x"), f"Error (ProjectNotFoundError): {NOT_ABOVE}\n", id="outside every project"),
    pytest.param(Invalid("opne"), f"Error (InvalidStatusError): {INVALID.format(repr('opne'))}\n", id="an unknown status"),
])
def test_pretty_list(client, flag, result, shown):
    assert client(board=_board(list_issues=lambda cmd: result))(["issue", "list", flag]).output == shown


@pytest.mark.parametrize("args, sent", [
    pytest.param([], lambda cwd: ListIssues(cwd, None), id="no filter"),
    pytest.param(["--status", "closed"], lambda cwd: ListIssues(cwd, "closed"), id="a status"),
    pytest.param(["--status", ""], lambda cwd: ListIssues(cwd, ""), id="an empty status is sent"),
    pytest.param(["--pretty", "--status", "open"], lambda cwd: ListIssues(cwd, "open"), id="the flag sends the same command"),
])
def test_list_sends_the_resolved_working_directory_and_the_status(client, tmp_path: Path, monkeypatch, args, sent):
    monkeypatch.chdir(tmp_path)
    board = _board(list_issues=Mock(return_value=Filed(())))
    client(board=board)(["issue", "list", *args])
    assert board.list_issues.call_args.args == (sent(tmp_path.resolve()),)


def test_the_issue_group_help_names_list(client):
    shown = _plain(client()(["issue", "--help"]).output)
    assert ("list" in shown, "List issues, oldest first." in shown) == (True, True)


def test_list_help_explains_its_options(client):
    shown = _plain(client()(["issue", "list", "--help"]).output)
    texts = ("List issues, oldest first.", "open or closed.", "Human-readable output.")
    assert ([flag in shown for flag in ("--status", "--pretty", "--human")], [text in shown for text in texts]) == (
        [True] * 3, [True] * 3)
```

- [ ] Run: `uv run pytest tests/cli/commands/test_issues.py -q` → FAIL (no `list` command: "No such command 'list'").
- [ ] In `unlit/cli/commands/issues.py`: add `from collections.abc import Sequence` (sorted, first), add `Filed`, `Invalid` and `ListIssues` to the contract import, and `IssueDetail` too (for the helper's annotation). Add the option under `_Blocks`:

```python
_StatusFilter = typer.Option(None, "--status", help="open or closed.")
```

  Append:

```python
@app.command(name="list")
def list_issues(ctx: typer.Context, status: str | None = _StatusFilter, pretty: bool = _Pretty) -> None:
    """List issues, oldest first."""
    match board_controller(ctx).list_issues(ListIssues(Path.cwd().resolve(), status)):
        case Filed(details):
            render(_lines(details) if pretty else [issue_detail(detail) for detail in details], pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Invalid(invalid):
            refuse("InvalidStatusError", f"invalid issue status {invalid!r}; use one of open, closed", pretty=pretty)


def _lines(details: Sequence[IssueDetail]) -> str:
    return "\n".join(f"{detail.issue.id}  [{detail.issue.status}]  {detail.issue.title}" for detail in details)
```

- [ ] Run: `uv run pytest tests/cli -q` → PASS.

### Step 2.7: Acceptance

- [ ] Append to `tests/acceptance/test_issues.py`:

```python
def test_issue_list_answers_the_projects_issues_oldest_first(client, home):
    first = _data(client(["issue", "open", "--title", "First"]))["id"]
    second = _data(client(["issue", "open", "--title", "Second"]))["id"]
    listed = _data(client(["issue", "list"]))
    assert ([item["id"] for item in listed], [list(item) for item in listed]) == ([first, second], [ISSUE_KEYS] * 2)


def test_issue_list_of_a_new_project_is_empty(client, home):
    assert _data(client(["issue", "list"])) == []


def test_issue_list_filters_by_stored_status(client, settings, home):
    opened = _data(client(["issue", "open", "--title", "Q"]))["id"]
    closed = _issue_by_sql(settings, home["id"], "closed", "wontfix")
    shut = [(item["id"], item["status"], item["close_reason"]) for item in _data(client(["issue", "list", "--status", "closed"]))]
    still = [item["id"] for item in _data(client(["issue", "list", "--status", "open"]))]
    assert (shut, still) == ([(closed, "closed", "wontfix")], [opened])


@pytest.mark.parametrize("status", [
    pytest.param("opne", id="a misspelling (brd test_cli_issues.py:72)"),
    pytest.param("", id="an empty status"),
    pytest.param("Open", id="case matters"),
])
def test_issue_list_refuses_an_unknown_status(client, home, status):
    assert _error(client(["issue", "list", "--status", status])) == {
        "type": "InvalidStatusError", "message": f"invalid issue status {status!r}; use one of open, closed"}


def test_a_refused_open_lists_no_issue(client, home):
    _error(client(["issue", "open", "--title", "Q", "--blocks", "ghost"]))
    assert _data(client(["issue", "list"])) == []


def test_issue_list_answers_only_the_current_projects_issues(client, tmp_path: Path, monkeypatch, home):
    mine = _data(client(["issue", "open", "--title", "Mine"]))["id"]
    _project(client, tmp_path / "away", monkeypatch)
    theirs = _data(client(["issue", "open", "--title", "Theirs"]))["id"]
    away = [item["id"] for item in _data(client(["issue", "list"]))]
    monkeypatch.chdir(tmp_path / "home")
    assert ([item["id"] for item in _data(client(["issue", "list"]))], away) == ([mine], [theirs])


def test_an_issue_blocking_another_projects_card_is_listed_where_it_was_opened(client, tmp_path: Path, monkeypatch, home):
    _project(client, tmp_path / "away", monkeypatch)
    far = _data(client(["add", "--title", "Far"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    issue = _data(client(["issue", "open", "--title", "Q", "--blocks", far]))["id"]
    here = [item["id"] for item in _data(client(["issue", "list"]))]
    monkeypatch.chdir(tmp_path / "away")
    assert (here, _data(client(["issue", "list"])), _data(client(["show", far]))["status"]) == ([issue], [], "blocked")


@pytest.mark.parametrize("args", [
    pytest.param(["issue", "list"], id="list"),
    pytest.param(["issue", "list", "--status", "opne"], id="list with a bad status, the project checked first"),
])
def test_issue_list_outside_every_project_is_refused(client, tmp_path: Path, monkeypatch, home, args):
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    monkeypatch.chdir(folder)
    message = f"no registered project at or above {folder.resolve()}; run `unlit init` there"
    assert _error(client(args)) == {"type": "ProjectNotFoundError", "message": message}


def test_pretty_issue_list_is_one_line_per_issue(client, settings, home):
    issue = _data(client(["issue", "open", "--title", "Q"]))["id"]
    assert _shown(client(["issue", "list", "--pretty"])) == f"{issue}  [open]  Q\n"


def test_pretty_issue_list_of_a_new_project_is_one_empty_line(client, home):
    assert _shown(client(["issue", "list", "--human"])) == "\n"


def _away_marker(client, tmp_path: Path, monkeypatch) -> dict:
    mine = _data(client(["issue", "open", "--title", "HOME-MARKER"]))["id"]
    _project(client, tmp_path / "away", monkeypatch)
    theirs = _data(client(["issue", "open", "--title", "AWAY-MARKER"]))["id"]
    return {"mine": mine, "theirs": theirs}


@pytest.mark.parametrize("where", [
    pytest.param(".", id="from the project's root (brd test_cli_leak_guard.py:143)"),
    pytest.param("sub/deeper", id="from a subfolder (brd test_cli_leak_guard.py:150)"),
])
def test_issue_list_never_leaks_another_projects_issues(client, tmp_path: Path, monkeypatch, home, where):
    ids = _away_marker(client, tmp_path, monkeypatch)
    folder = tmp_path / "home" / where
    folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(folder)
    outputs = [_shown(client(args)).strip() for args in (["issue", "list"], ["issue", "list", "--pretty"])]
    assert ([("AWAY-MARKER" in out, ids["theirs"] in out, ids["mine"] in out) for out in outputs]) == [(False, False, True)] * 2
```

- [ ] Run: `uv run pytest tests/acceptance/test_issues.py -q` → PASS.

### Step 2.8: Gates and commit

- [ ] Run `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` → all clean.
- [ ] Commit:

```bash
git add unlit tests
git commit -m "feat: unlit issue list, the current project's issues oldest first, --status open or closed"
```

---

## Task 3: `unlit issue update`

**Files:**
- Modify: `unlit/modules/board/domain/errors.py`
- Modify: `unlit/modules/board/application/ports/issue_repo.py`, `unlit/modules/board/adapters/db_issue_repo.py`, `tests/fakes/fake_issue_repo.py`
- Modify: `unlit/modules/board/application/services/issue_service.py`
- Modify: `unlit/modules/board/contract/commands.py`, `results.py`, `__init__.py`; `unlit/modules/board/application/controller.py`
- Modify: `unlit/cli/commands/board.py` (add `elsewhere`), `unlit/cli/commands/issues.py`
- Test: `tests/modules/board/adapters/test_db_issue_repo.py`, `tests/modules/board/application/test_update_issue.py` (create), `tests/cli/commands/test_issues.py`, `tests/acceptance/test_issues.py`

**Interfaces:**
- Consumes: everything Tasks 1-2 produced.
- Produces:
  - `IssueNotFound(issue_id: str)` (attribute `issue_id`), `IssueInOtherProject(issue_id: str, owner: Owner)` (attributes `issue_id`, `owner`).
  - `IssueRepo.get(issue_id: str) -> Issue | None`, `IssueRepo.update(issue_id: str, changes: Mapping[str, str | None]) -> None`.
  - `IssueService.update(cwd: Path, issue_id: str, title: str | None, body: str | None) -> IssueDetail` and the private `IssueService._owned(project: Owner, issue_id: str) -> Issue`, which raises `IssueNotFound`/`IssueInOtherProject` (Task 4 reuses it).
  - `UpdateIssue(cwd: Path, issue_id: str, title: str | None, body: str | None)`, `Revised(detail: IssueDetail)`, `Absent(issue_id: str)`, `Elsewhere(issue_id: str, owner: Owner)`, `UpdateIssueResult = Revised | Outside | Absent | Elsewhere`.
  - `BoardController.update_issue(cmd: UpdateIssue) -> UpdateIssueResult`.
  - `unlit.cli.commands.board.elsewhere(issue_id: str, owner: Owner, *, pretty: bool = False) -> NoReturn`.
  - The `issue update` command.

### Step 3.1: The update use case — failing table

- [ ] Run `uv run xarch where tests/modules/board/application/test_update_issue.py`.
- [ ] Create `tests/modules/board/application/test_update_issue.py`:

```python
"""Use case: edit the title or body of an issue of the current project."""
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import AWAY, C1_ID, HOME, I1_ID, IA_ID, LATER, OLD, UNKNOWN, a_card, an_issue_detail, an_issue_value
from unlit.modules.board.contract import Absent, Elsewhere, Filed, ListIssues, Outside, Revised, UpdateIssue

HERE = Path("/r/home")
THEN = datetime.fromisoformat(LATER)
I1 = an_issue_value(id=I1_ID, title="Before", body="the body", created_at=OLD)
SHUT = an_issue_value(id=I1_ID, title="Before", status="closed", close_reason="duplicate", created_at=OLD)
IA = an_issue_value(id=IA_ID, title="Far", created_at=OLD)
C1 = a_card(id=C1_ID, title="Work")


def _home(issue=I1) -> dict:
    return {"issues": ((HOME.id, issue),), "now": THEN}


@pytest.mark.parametrize("given, when, then", [
    pytest.param(_home(), UpdateIssue(HERE, I1_ID, "Renamed", None), Revised(an_issue_detail(replace(I1, title="Renamed",
                 updated_at=LATER))), id="a new title, stamped now, created_at kept, body unchanged (brd test_cli_issues.py:7)"),
    pytest.param(_home(), UpdateIssue(HERE, I1_ID, None, "about it"), Revised(an_issue_detail(replace(I1, body="about it",
                 updated_at=LATER))), id="a new body (brd test_issues.py:44)"),
    pytest.param(_home(), UpdateIssue(HERE, I1_ID, None, ""), Revised(an_issue_detail(replace(I1, body="", updated_at=LATER))),
                 id="an empty body is written"),
    pytest.param(_home(), UpdateIssue(HERE, I1_ID, "", None), Revised(an_issue_detail(replace(I1, title="", updated_at=LATER))),
                 id="an empty title is written"),
    pytest.param(_home(), UpdateIssue(HERE, I1_ID, None, None), Revised(an_issue_detail(I1)), id="no field: nothing written"),
    pytest.param(_home(SHUT), UpdateIssue(HERE, I1_ID, "x", None), Revised(an_issue_detail(replace(SHUT, title="x",
                 updated_at=LATER))), id="a closed issue keeps its status and reason"),
    pytest.param({**_home(), "current": None}, UpdateIssue(Path("/elsewhere"), I1_ID, "x", None), Outside("/elsewhere"),
                 id="outside every project"),
    pytest.param({}, UpdateIssue(HERE, UNKNOWN, "x", None), Absent(UNKNOWN),
                 id="an unknown id (brd test_issues.py:21, test_project_scope.py:544)"),
    pytest.param({"cards": ((HOME.id, C1),)}, UpdateIssue(HERE, C1_ID, "x", None), Absent(C1_ID),
                 id="a card id is no issue (brd test_project_scope.py:544 p1)"),
    pytest.param(_home(), UpdateIssue(HERE, I1_ID[:8], "x", None), Absent(I1_ID[:8]), id="a prefix is no id"),
    pytest.param({"issues": ((AWAY.id, IA),)}, UpdateIssue(HERE, IA_ID, "x", None), Elsewhere(IA_ID, AWAY),
                 id="another project's issue (brd test_project_scope.py:550)"),
    pytest.param({"issues": ((AWAY.id, IA),)}, UpdateIssue(HERE, IA_ID, None, None), Elsewhere(IA_ID, AWAY),
                 id="another project's issue, no field (brd test_project_scope.py:555 issue_update_no_fields)"),
])
def test_update_issue(given, when, then):
    assert controller(**given).update_issue(when) == then


def test_a_refused_update_of_another_projects_issue_writes_nothing():
    board = controller(issues=((AWAY.id, IA),))
    first = board.update_issue(UpdateIssue(HERE, IA_ID, "x", "y"))
    assert (first, board.update_issue(UpdateIssue(HERE, IA_ID, None, None)), board.list_issues(ListIssues(HERE, None))) == (
        Elsewhere(IA_ID, AWAY), Elsewhere(IA_ID, AWAY), Filed(()))
```

  (The "after `Elsewhere`, `show IA` answers it unchanged" half lands in Task 4, Step 4.1, once `show` answers issues.)
- [ ] Run: `uv run pytest tests/modules/board/application/test_update_issue.py -q` → FAIL, `ImportError: cannot import name 'Absent'`.

### Step 3.2: Errors, port, fake, service, contract, controller — implement

- [ ] Append to `unlit/modules/board/domain/errors.py`:

```python
class IssueNotFound(Exception):
    def __init__(self, issue_id: str) -> None:
        super().__init__(issue_id)
        self.issue_id = issue_id


class IssueInOtherProject(Exception):
    def __init__(self, issue_id: str, owner: Owner) -> None:
        super().__init__(issue_id, owner)
        self.issue_id = issue_id
        self.owner = owner
```

  (`IssueNotFound.__init__` has 2 statements and `IssueInOtherProject.__init__` has 3, under `no-duplicates`' threshold of 4, like the existing errors.)
- [ ] In `unlit/modules/board/application/ports/issue_repo.py`, change the import to `from collections.abc import Mapping, Sequence`, and add after `open`:

```python
    def get(self, issue_id: str) -> Issue | None:
        """The issue whose id is exactly `issue_id`, of any project; `None` when there is none, the id of a card or a
        document included. Reads only."""
        ...
```

  and after `in_project`:

```python
    def update(self, issue_id: str, changes: Mapping[str, str | None]) -> None:
        """Write exactly the columns `changes` names, with its values, to the issue whose id is `issue_id`, in one
        statement; its keys are among `title`, `body` and `updated_at`. A refused write changes nothing and raises."""
        ...
```

- [ ] In `tests/fakes/fake_issue_repo.py`: change the imports to `from collections.abc import Iterable, Mapping, Sequence` and add `from dataclasses import replace`. Add after `open`:

```python
    def get(self, issue_id: str) -> Issue | None:
        stored = self._issues.get(issue_id)
        return None if stored is None else stored[1]
```

  and after `in_project`:

```python
    def update(self, issue_id: str, changes: Mapping[str, str | None]) -> None:
        project_id, issue = self._issues[issue_id]
        changed = replace(issue, **changes)
        self._issues[issue_id] = (project_id, changed)
        self._cards.hold(project_id, issue_id, "issue", changed.title, changed.status)
```

- [ ] In `unlit/modules/board/application/services/issue_service.py`, change the errors import to
  `from unlit.modules.board.domain.errors import CardNotFound, IssueInOtherProject, IssueNotFound`. Add after `list_issues`:

```python
    def update(self, cwd: Path, issue_id: str, title: str | None, body: str | None) -> IssueDetail:
        project = self._project(cwd)
        self._owned(project, issue_id)
        changes = {column: value for column, value in (("title", title), ("body", body)) if value is not None}
        if changes:
            self._issues.update(issue_id, {**changes, "updated_at": self._clock.now().isoformat()})
        return self._detail(self._owned(project, issue_id), project)
```

  and after `_project`:

```python
    def _owned(self, project: Owner, issue_id: str) -> Issue:
        issue = self._issues.get(issue_id)
        owner = self._cards.owner(issue_id)
        if issue is None or owner is None:
            raise IssueNotFound(issue_id)
        if owner.id != project.id:
            raise IssueInOtherProject(issue_id, owner)
        return issue
```

- [ ] Append to `unlit/modules/board/contract/commands.py`:

```python
@dataclass(frozen=True)
class UpdateIssue:
    cwd: Path
    issue_id: str
    title: str | None
    body: str | None
```

- [ ] In `unlit/modules/board/contract/results.py`, add after `Filed`:

```python
@dataclass(frozen=True)
class Revised:
    detail: IssueDetail


@dataclass(frozen=True)
class Absent:
    issue_id: str


@dataclass(frozen=True)
class Elsewhere:
    issue_id: str
    owner: Owner
```

  and after `ListIssuesResult`:

```python
UpdateIssueResult = Revised | Outside | Absent | Elsewhere
```

- [ ] In `unlit/modules/board/contract/__init__.py`: import and export `UpdateIssue` (in `__all__` after `"ListIssues"`), `Revised`, `Absent` and `Elsewhere` (after `"Filed"`), and `UpdateIssueResult` (after `"ListIssuesResult"`).
- [ ] In `unlit/modules/board/application/controller.py`: add `Absent`, `Elsewhere`, `Revised`, `UpdateIssue` and `UpdateIssueResult` to the contract import, and `IssueInOtherProject` and `IssueNotFound` to the errors import (sorted). Append:

```python
    def update_issue(self, cmd: UpdateIssue) -> UpdateIssueResult:
        try:
            detail = self._issues.update(cmd.cwd, cmd.issue_id, cmd.title, cmd.body)
        except NoCurrentProject as error:
            return Outside(error.start)
        except IssueNotFound as error:
            return Absent(error.issue_id)
        except IssueInOtherProject as error:
            return Elsewhere(error.issue_id, error.owner)
        return Revised(detail)
```

- [ ] Run: `uv run pytest tests/modules/board -q` → PASS.

### Step 3.3: Adapter — failing tests, then implement

- [ ] In `tests/modules/board/adapters/test_db_issue_repo.py`, add `from dataclasses import replace` to the imports, and append:

```python
def test_get_answers_the_issue_as_it_was_opened(repo: DbIssueRepo):
    repo.open(HOME.id, ISSUE)
    repo.open(AWAY.id, BARE)
    assert (repo.get(ISSUE.id), repo.get(BARE.id)) == (ISSUE, BARE)


def _document(path: Path) -> str:
    document_id = "d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0"
    connection = sqlite3.connect(path)
    try:
        connection.execute("INSERT INTO entities (id, kind, project_id) VALUES (?, 'document', ?)", (document_id, HOME.id))
        connection.execute("INSERT INTO documents (id, project_id, title, source_path, stem, content_hash, created_at, updated_at) "
                           "VALUES (?, ?, 'Notes', 'docs/notes.md', 'notes', 'h', ?, ?)", (document_id, HOME.id, STAMP, STAMP))
        connection.commit()
    finally:
        connection.close()
    return document_id


@pytest.mark.parametrize("issue_id", [
    pytest.param(LOW.id, id="a card id"),
    pytest.param("d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0", id="a document id"),
    pytest.param(UNKNOWN, id="an unknown id"),
    pytest.param(ISSUE.id[:8], id="a prefix of an issue's id"),
    pytest.param(f"{ISSUE.id} ", id="an issue's id with a trailing space"),
])
def test_get_answers_none_for_what_is_not_an_issue(repo: DbIssueRepo, path: Path, issue_id):
    repo.open(HOME.id, ISSUE)
    _document(path)
    assert repo.get(issue_id) is None


@pytest.mark.parametrize("changes, then", [
    pytest.param({"title": "Renamed"}, replace(ISSUE, title="Renamed"), id="the title only"),
    pytest.param({"body": ""}, replace(ISSUE, body=""), id="an empty body"),
    pytest.param({"body": None, "updated_at": "2026-12-01T00:00:00+00:00"},
                 replace(ISSUE, body=None, updated_at="2026-12-01T00:00:00+00:00"), id="a body cleared and a stamp"),
])
def test_update_writes_exactly_the_given_columns(repo: DbIssueRepo, changes, then):
    repo.open(HOME.id, ISSUE)
    repo.open(HOME.id, BARE)
    repo.update(ISSUE.id, changes)
    assert (repo.get(ISSUE.id), repo.get(BARE.id)) == (then, BARE)


@pytest.mark.parametrize("changes", [
    pytest.param({"status": "closed"}, id="the status is not written here"),
    pytest.param({"title": "x", "created_at": "t"}, id="a column it does not write, beside one it does"),
])
def test_a_refused_update_changes_nothing(repo: DbIssueRepo, changes):
    repo.open(HOME.id, ISSUE)
    with pytest.raises(ValueError, match="not a writable issue column"):
        repo.update(ISSUE.id, changes)
    assert repo.get(ISSUE.id) == ISSUE
```

- [ ] Run: `uv run pytest tests/modules/board/adapters/test_db_issue_repo.py -q` → FAIL, `AttributeError: 'DbIssueRepo' object has no attribute 'get'`.
- [ ] In `unlit/modules/board/adapters/db_issue_repo.py`: change the import to `from collections.abc import Mapping, Sequence`, add `_WRITABLE = ("title", "body", "updated_at")` under `_QUALIFIED`, and add after `open`:

```python
    def get(self, issue_id: str) -> Issue | None:
        with self._client.connect() as connection:
            row = connection.execute(f"SELECT {_COLUMNS} FROM issues WHERE id = ?", (issue_id,)).fetchone()
        return None if row is None else _issue(row)
```

  and after `in_project`:

```python
    def update(self, issue_id: str, changes: Mapping[str, str | None]) -> None:
        columns = [column for column in _WRITABLE if column in changes]
        if len(columns) < len(changes):
            raise ValueError(f"not a writable issue column: {', '.join(sorted(set(changes) - set(_WRITABLE)))}")
        assignments = ", ".join(f"{column} = ?" for column in columns)
        with self._client.connect() as connection:
            try:
                connection.execute(f"UPDATE issues SET {assignments} WHERE id = ?", (*(changes[c] for c in columns), issue_id))
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
```

- [ ] Run: `uv run pytest tests/modules/board/adapters/test_db_issue_repo.py -q` → PASS.

### Step 3.4: CLI — failing rendering tests, then implement

- [ ] In `tests/cli/commands/test_issues.py`, add `Absent`, `Elsewhere`, `Revised` and `UpdateIssue` to the contract import, and append:

```python
ELSEWHERE = f"no issue with id i9 in this project; it belongs to project away ({AWAY.id})"


def test_a_revised_issue_is_one_line_of_its_detail_with_no_project(client):
    shown = client(board=_board(update_issue=lambda cmd: Revised(_d(ISSUE))))(["issue", "update", "X"]).output
    document = json.loads(shown)
    assert (shown.count("\n"), list(document["data"]), document) == (1, KEYS, {"ok": True, "data": DETAIL})


@pytest.mark.parametrize("result, shown", [
    pytest.param(Outside("/r/x"), _error("ProjectNotFoundError", NOT_ABOVE), id="outside every project"),
    pytest.param(Absent("nope"), _error("IssueNotFoundError", "no issue with id nope"), id="no such issue (brd issues.py:49)"),
    pytest.param(Elsewhere("i9", AWAY), _error("IssueNotFoundError", ELSEWHERE),
                 id="another project's issue names its owner (brd entities.py:41)"),
])
def test_update(client, result, shown):
    assert client(board=_board(update_issue=lambda cmd: result))(["issue", "update", "X"]).output == shown


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, shown", [
    pytest.param(Revised(_d(ISSUE)), str(DETAIL) + "\n", id="the python text of the detail"),
    pytest.param(Outside("/r/x"), f"Error (ProjectNotFoundError): {NOT_ABOVE}\n", id="outside every project"),
    pytest.param(Absent("nope"), "Error (IssueNotFoundError): no issue with id nope\n", id="no such issue"),
    pytest.param(Elsewhere("i9", AWAY), f"Error (IssueNotFoundError): {ELSEWHERE}\n", id="another project's issue"),
])
def test_pretty_update(client, flag, result, shown):
    assert client(board=_board(update_issue=lambda cmd: result))(["issue", "update", "X", flag]).output == shown


@pytest.mark.parametrize("args, sent", [
    pytest.param(["X"], lambda cwd: UpdateIssue(cwd, "X", None, None), id="no field"),
    pytest.param(["X", "--title", "T"], lambda cwd: UpdateIssue(cwd, "X", "T", None), id="a title"),
    pytest.param(["X", "--body", ""], lambda cwd: UpdateIssue(cwd, "X", None, ""), id="an empty body is sent"),
    pytest.param(["--title", "T", "X", "--body", "B"], lambda cwd: UpdateIssue(cwd, "X", "T", "B"), id="options around the id"),
    pytest.param(["X", "--pretty", "--title", "T"], lambda cwd: UpdateIssue(cwd, "X", "T", None), id="the flag sends the same command"),
])
def test_update_sends_the_resolved_working_directory_and_what_was_given(client, tmp_path: Path, monkeypatch, args, sent):
    monkeypatch.chdir(tmp_path)
    board = _board(update_issue=Mock(return_value=Revised(_d(ISSUE))))
    client(board=board)(["issue", "update", *args])
    assert board.update_issue.call_args.args == (sent(tmp_path.resolve()),)


def test_update_without_an_id_does_not_ask_the_controller(client):
    board = _board()
    result = client(board=board)(["issue", "update"])
    assert "ISSUE_ID" in _plain(result.output)
    board.update_issue.assert_not_called()


def test_the_issue_group_help_names_update(client):
    shown = _plain(client()(["issue", "--help"]).output)
    assert ("update" in shown, "Edit an issue's title or body." in shown) == (True, True)


def test_update_help_explains_its_argument_and_options(client):
    shown = _plain(client()(["issue", "update", "--help"]).output)
    texts = ("Edit an issue's title or body.", "Issue id.", "New title.", "New body.", "Human-readable output.")
    flags = ("ISSUE_ID", "--title", "--body", "--pretty", "--human")
    assert ([flag in shown for flag in flags], [text in shown for text in texts]) == ([True] * 5, [True] * 5)
```

- [ ] Run: `uv run pytest tests/cli/commands/test_issues.py -q` → FAIL ("No such command 'update'").
- [ ] In `unlit/cli/commands/board.py`, add after `_foreign`:

```python
def elsewhere(issue_id: str, owner: Owner, *, pretty: bool = False) -> NoReturn:
    refuse(
        "IssueNotFoundError",
        f"no issue with id {issue_id} in this project; it belongs to project {owner.name} ({owner.id})",
        pretty=pretty,
    )
```

- [ ] In `unlit/cli/commands/issues.py`: change the board import to `from unlit.cli.commands.board import elsewhere, issue_detail, outside`, add `Absent`, `Elsewhere`, `Revised` and `UpdateIssue` to the contract import (sorted), add the options under `_StatusFilter`:

```python
_IssueId = typer.Argument(..., metavar="ISSUE_ID", help="Issue id.")
_NewTitle = typer.Option(None, "--title", help="New title.")
_NewBody = typer.Option(None, "--body", help="New body.")
```

  and append:

```python
@app.command(name="update")
def update_issue(
    ctx: typer.Context,
    issue_id: str = _IssueId,
    title: str | None = _NewTitle,
    body: str | None = _NewBody,
    pretty: bool = _Pretty,
) -> None:
    """Edit an issue's title or body."""
    match board_controller(ctx).update_issue(UpdateIssue(Path.cwd().resolve(), issue_id, title, body)):
        case Revised(detail):
            render(issue_detail(detail), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Absent(absent_id):
            refuse("IssueNotFoundError", f"no issue with id {absent_id}", pretty=pretty)
        case Elsewhere(foreign_id, owner):
            elsewhere(foreign_id, owner, pretty=pretty)
```

- [ ] Run: `uv run pytest tests/cli -q` → PASS.

### Step 3.5: Acceptance

- [ ] Append to `tests/acceptance/test_issues.py`:

```python
def test_issue_update_writes_the_title_and_keeps_the_creation_time(client, home):
    issue = _data(client(["issue", "open", "--title", "Q", "--body", "kept"]))
    updated = _data(client(["issue", "update", issue["id"], "--title", "Renamed"]))
    assert (updated["title"], updated["body"], updated["created_at"], updated["updated_at"] >= updated["created_at"]) == (
        "Renamed", "kept", issue["created_at"], True)


def test_issue_update_writes_an_empty_body(client, home):
    issue = _data(client(["issue", "open", "--title", "Q", "--body", "gone"]))["id"]
    assert _data(client(["issue", "update", issue, "--body", ""]))["body"] == ""


def test_issue_update_with_no_field_writes_nothing(client, settings, home):
    issue = _issue_by_sql(settings, home["id"])
    updated = _data(client(["issue", "update", issue]))
    assert (updated["title"], updated["updated_at"]) == ("An issue", SEEDED)


def test_issue_update_of_a_closed_issue_keeps_its_status_and_reason(client, settings, home):
    issue = _issue_by_sql(settings, home["id"], "closed", "wontfix")
    updated = _data(client(["issue", "update", issue, "--title", "x"]))
    assert (updated["title"], updated["status"], updated["close_reason"]) == ("x", "closed", "wontfix")


def test_issue_update_of_another_projects_issue_is_refused_and_writes_nothing(client, settings, tmp_path: Path, monkeypatch, home):
    away = _project(client, tmp_path / "away", monkeypatch)
    theirs = _data(client(["issue", "open", "--title", "Theirs"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    message = f"no issue with id {theirs} in this project; it belongs to project away ({away['id']})"
    errors = [_error(client(["issue", "update", theirs, *args])) for args in (["--title", "x"], [])]
    assert (errors, _sql(settings, "SELECT title FROM issues")) == (
        [{"type": "IssueNotFoundError", "message": message}] * 2, [("Theirs",)])


def test_issue_update_of_a_card_and_update_of_an_issue_are_refused(client, home):
    card = _data(client(["add", "--title", "Work"]))["id"]
    issue = _data(client(["issue", "open", "--title", "Q"]))["id"]
    assert (_error(client(["issue", "update", card, "--title", "x"])), _error(client(["update", issue, "--title", "x"]))) == (
        {"type": "IssueNotFoundError", "message": f"no issue with id {card}"},
        {"type": "CardNotFoundError", "message": f"no card with id {issue}"})


def test_issue_update_outside_every_project_is_refused(client, tmp_path: Path, monkeypatch, home):
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    monkeypatch.chdir(folder)
    message = f"no registered project at or above {folder.resolve()}; run `unlit init` there"
    assert _error(client(["issue", "update", "X", "--title", "x"])) == {"type": "ProjectNotFoundError", "message": message}


def test_issue_update_without_an_id_is_a_usage_error(client, home):
    result = client(["issue", "update"])
    assert (result.exit_code, result.stdout) == (2, "")


def test_a_pretty_refused_update_is_one_error_line(client, home):
    assert _refused(client(["issue", "update", "nope", "--title", "x", "--pretty"])) == (
        "Error (IssueNotFoundError): no issue with id nope\n")
```

- [ ] Run: `uv run pytest tests/acceptance/test_issues.py -q` → PASS.

### Step 3.6: Gates and commit

- [ ] Run `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` → all clean.
- [ ] Commit:

```bash
git add unlit tests
git commit -m "feat: unlit issue update, the title or body of an issue of the current project, a foreign issue refused with its owner"
```

---

## Task 4: `show` and `delete` of an issue

**Files:**
- Modify: `unlit/modules/board/application/ports/issue_repo.py`, `unlit/modules/board/adapters/db_issue_repo.py`
- Modify: `tests/fakes/fake_card_repo.py` (add `drop`), `tests/fakes/fake_issue_repo.py`
- Modify: `unlit/modules/board/application/services/issue_service.py`, `unlit/modules/board/application/services/card_service.py`
- Modify: `unlit/modules/board/contract/results.py`, `__init__.py`; `unlit/modules/board/application/controller.py`
- Modify: `unlit/cli/commands/board.py` (`show`, `delete`)
- Modify: `unlit/bootstrap/app.py`, `tests/modules/board/application/helpers.py`
- Test: `tests/modules/board/adapters/test_db_issue_repo.py`, `tests/modules/board/application/test_show_card.py`, `test_delete_card.py`, `test_update_card.py`, `test_update_issue.py`, `tests/cli/commands/test_board.py`, `tests/acceptance/test_issues.py`

**Interfaces:**
- Consumes: everything Tasks 1-3 produced, `IssueService._owned` in particular.
- Produces:
  - `IssueRepo.delete(issue_id: str) -> None`.
  - `IssueService.show(cwd: Path, issue_id: str) -> IssueDetail`, which raises `CardNotFound` for an id that is no issue, and `IssueService.delete(cwd: Path, issue_id: str) -> tuple[str, ...]`.
  - `CardService(repo, current, clock, ids, issues: IssueService)`. `CardService.show(cwd, card_id) -> CardDetail | IssueDetail`. `CardService.delete` hands an id that is no card to `IssueService.delete`.
  - `Viewed(detail: IssueDetail)`; `ShowCardResult = Shown | Viewed | Outside | Missing`; `DeleteCardResult = Deleted | Outside | Missing | Foreign | Parental | Elsewhere`.
  - `FakeCardRepo.drop(entity_id: str) -> None`.

### Step 4.1: Use cases — failing rows

- [ ] In `tests/modules/board/application/test_show_card.py`, extend the builders import with `D1_DOC`, `D1_ID`, `IA_ID`, `an_issue_detail`, `an_issue_value`, and the contract import with `BlockedCard`, `Viewed`. Add under `ISSUES = ...`:

```python
I1_HOME = an_issue_value(id=I1_ID, title="Mine", body="b")
IA = an_issue_value(id=IA_ID, title="Theirs")
```

  and add these rows to the table, before the `Missing("nope")` row:

```python
    pytest.param({"issues": ((HOME.id, I1_HOME),)}, ShowCard(HERE, I1_ID), Viewed(an_issue_detail(I1_HOME)),
                 id="an issue of this project is viewed with its owner"),
    pytest.param({"issues": ((AWAY.id, IA),)}, ShowCard(HERE, IA_ID), Viewed(an_issue_detail(IA, AWAY)),
                 id="another project's issue, show is global (brd test_project_scope.py:572)"),
    pytest.param({"cards": ((AWAY.id, F1), (HOME.id, C1)), "issues": ((HOME.id, I1_HOME),), "edges": ((F1_ID, I1_ID), (C1_ID, I1_ID))},
                 ShowCard(HERE, I1_ID), Viewed(an_issue_detail(I1_HOME, blocks=(BlockedCard(C1_ID, "Card"), BlockedCard(F1_ID, "Far")))),
                 id="an issue with the cards it blocks, ascending by id"),
    pytest.param({"others": (D1_DOC,)}, ShowCard(HERE, D1_ID), Missing(D1_ID), id="a document id stays missing"),
    pytest.param({"issues": ((HOME.id, I1_HOME),), "current": None}, ShowCard(Path("/elsewhere"), I1_ID), Outside("/elsewhere"),
                 id="outside every project even a known issue is refused"),
```

- [ ] In `tests/modules/board/application/test_delete_card.py`, extend the builders import with `D1_DOC`, `D1_ID`, `I1_ID`, `I2_ID`, `IA_ID`, `an_issue_detail`, `an_issue_value`, and the contract import with `Blocker`, `Elsewhere`, `Filed`, `ListIssues`, `Viewed`. Add under `FAMILY_ORDER = ...`:

```python
I1 = an_issue_value(id=I1_ID, title="Mine")
I2 = an_issue_value(id=I2_ID, title="Other")
IA = an_issue_value(id=IA_ID, title="Theirs")
```

  and add these rows to the table, before the `Parental` row:

```python
    pytest.param({"issues": ((HOME.id, I1),)}, _delete(I1_ID), Deleted((I1_ID,)), id="an issue (brd test_cli_issues.py:55)"),
    pytest.param({"issues": ((HOME.id, I1),)}, _delete(I1_ID, True), Deleted((I1_ID,)), id="an issue, cascade ignored"),
    pytest.param({"issues": ((AWAY.id, IA),)}, _delete(IA_ID), Elsewhere(IA_ID, AWAY),
                 id="another project's issue (brd test_project_scope.py:560)"),
    pytest.param({"issues": ((AWAY.id, IA),)}, _delete(IA_ID, True), Elsewhere(IA_ID, AWAY), id="another project's issue with cascade"),
    pytest.param({"others": (D1_DOC,)}, _delete(D1_ID), Missing(D1_ID), id="a document id stays missing"),
```

  Then append:

```python
def test_a_deleted_issue_frees_the_card_it_blocked_and_is_listed_no_more():
    board = controller(cards=_home(C1), issues=((HOME.id, I1),), edges=((C1_ID, I1_ID),))
    board.delete(_delete(I1_ID))
    assert (board.show(ShowCard(HERE, C1_ID)), board.list_issues(ListIssues(HERE, None)), board.show(ShowCard(HERE, I1_ID))) == (
        Shown(a_detail(C1)), Filed(()), Missing(I1_ID))


def test_a_card_held_by_two_issues_stays_held_by_the_one_left():
    board = controller(cards=_home(C1), issues=((HOME.id, I1), (HOME.id, I2)), edges=((C1_ID, I1_ID), (C1_ID, I2_ID)))
    board.delete(_delete(I1_ID))
    held = Shown(a_detail(C1, status="blocked", blockers=(Blocker(I2_ID, "issue", HOME, "Other", "open", False),)))
    assert board.show(ShowCard(HERE, C1_ID)) == held


def test_a_refused_delete_of_another_projects_issue_deletes_nothing():
    board = controller(issues=((AWAY.id, IA),))
    board.delete(_delete(IA_ID, True))
    assert board.show(ShowCard(HERE, IA_ID)) == Viewed(an_issue_detail(IA, AWAY))
```

- [ ] In `tests/modules/board/application/test_update_card.py`, extend the builders import with `I1_ID` and `an_issue_value`, and add this row to its table (beside the existing `Missing` rows):

```python
    pytest.param({"issues": ((HOME.id, an_issue_value(id=I1_ID)),)}, _update(I1_ID, "x"), Missing(I1_ID),
                 id="an issue id is no card (brd test_issues.py:96)"),
```

  (Put it right after the row `id="an id is matched exactly, no prefix"`. `_update` is the file's own helper, `_update(card_id, title, ...)`.)
- [ ] In `tests/modules/board/application/test_update_issue.py`, add `ShowCard` and `Viewed` to the contract import and append:

```python
def test_after_a_refused_update_another_projects_issue_shows_unchanged():
    board = controller(issues=((AWAY.id, IA),))
    board.update_issue(UpdateIssue(HERE, IA_ID, "x", "y"))
    assert board.show(ShowCard(HERE, IA_ID)) == Viewed(an_issue_detail(IA, AWAY))
```

- [ ] Run: `uv run pytest tests/modules/board/application -q`
  Expected: FAIL, `ImportError: cannot import name 'Viewed'`.

### Step 4.2: Port, fakes, services, contract, controller, wiring — implement

- [ ] In `unlit/modules/board/application/ports/issue_repo.py`, append to the protocol:

```python
    def delete(self, issue_id: str) -> None:
        """Delete the issue whose id is `issue_id`, with every `blocked_by` and `refs` row pointing at it from any
        project and every row of its own, all in one atomic step: every one of them, or none, the refusal raising. An id
        that is not an issue deletes nothing."""
        ...
```

- [ ] In `tests/fakes/fake_card_repo.py`, add after `hold`:

```python
    def drop(self, entity_id: str) -> None:
        self._others.pop(entity_id, None)
        self._edges = [edge for edge in self._edges if entity_id not in edge]
```

- [ ] In `tests/fakes/fake_issue_repo.py`, append:

```python
    def delete(self, issue_id: str) -> None:
        if self._issues.pop(issue_id, None) is not None:
            self._cards.drop(issue_id)
```

- [ ] In `unlit/modules/board/application/services/issue_service.py`, add after `update`:

```python
    def show(self, cwd: Path, issue_id: str) -> IssueDetail:
        self._project(cwd)
        issue = self._issues.get(issue_id)
        owner = self._cards.owner(issue_id)
        if issue is None or owner is None:
            raise CardNotFound(issue_id)
        return self._detail(issue, owner)

    def delete(self, cwd: Path, issue_id: str) -> tuple[str, ...]:
        project = self._project(cwd)
        if self._issues.get(issue_id) is None:
            raise CardNotFound(issue_id)
        self._owned(project, issue_id)
        self._issues.delete(issue_id)
        return (issue_id,)
```

- [ ] In `unlit/modules/board/application/services/card_service.py`:
  - add `from unlit.modules.board.application.services.issue_service import IssueService` (sorted, after the ports imports);
  - change the published import to `from unlit.modules.board.domain.published import Card, CardDetail, CardTree, IssueDetail, Owner`;
  - replace the constructor:

```python
    def __init__(self, repo: CardRepo, current: CurrentProject, clock: Clock, ids: IdSource, issues: IssueService) -> None:
        self._repo = repo
        self._current = current
        self._clock = clock
        self._ids = ids
        self._issues = issues
```

  - replace `show`:

```python
    def show(self, cwd: Path, card_id: str) -> CardDetail | IssueDetail:
        self._project(cwd)
        card = self._repo.get(card_id)
        owner = self._repo.owner(card_id)
        if card is None or owner is None:
            return self._issues.show(cwd, card_id)
        return self._detail(card, owner, self._repo.graph())
```

  - in `delete`, insert right after `project = self._project(cwd)`:

```python
        if self._repo.get(card_id) is None:
            return self._issues.delete(cwd, card_id)
```

- [ ] In `unlit/modules/board/contract/results.py`, add after `Elsewhere`:

```python
@dataclass(frozen=True)
class Viewed:
    detail: IssueDetail
```

  and change the two unions:

```python
ShowCardResult = Shown | Viewed | Outside | Missing
DeleteCardResult = Deleted | Outside | Missing | Foreign | Parental | Elsewhere
```

- [ ] In `unlit/modules/board/contract/__init__.py`, import and export `Viewed` (in `__all__` after `"Elsewhere"`).
- [ ] In `unlit/modules/board/application/controller.py`: add `IssueDetail` and `Viewed` to the contract import. Replace `show`:

```python
    def show(self, cmd: ShowCard) -> ShowCardResult:
        try:
            detail = self._service.show(cmd.cwd, cmd.card_id)
        except NoCurrentProject as error:
            return Outside(error.start)
        except CardNotFound as error:
            return Missing(error.card_id)
        if isinstance(detail, IssueDetail):
            return Viewed(detail)
        return Shown(detail)
```

  In `delete`, add before `return Deleted(card_ids)`:

```python
        except IssueInOtherProject as error:
            return Elsewhere(error.issue_id, error.owner)
```

  (It goes after the `CardHasChildren` clause, inside the same `try`.)
- [ ] In `tests/modules/board/application/helpers.py`, replace the last line of `controller` with:

```python
    return BoardController(CardService(repo, project, clock, source, issue_service), issue_service)
```

- [ ] In `unlit/bootstrap/app.py`, replace the `board = ...` line with:

```python
    board = BoardController(CardService(cards, current, SystemClock(), RandomIds(), issues), issues)
```

- [ ] Run: `uv run pytest tests/modules/board/application -q` → PASS.

### Step 4.3: Adapter `delete` — failing tests, then implement

- [ ] Append to `tests/modules/board/adapters/test_db_issue_repo.py`:

```python
def _write(path: Path, sql: str, rows: list[tuple]) -> None:
    connection = sqlite3.connect(path)
    try:
        connection.executemany(sql, rows)
        connection.commit()
    finally:
        connection.close()


def _kept(path: Path) -> tuple[list[tuple], ...]:
    return (_plain(path, "SELECT id FROM entities WHERE kind = 'issue' ORDER BY id"),
            _plain(path, "SELECT id FROM issues ORDER BY id"),
            _plain(path, "SELECT card_id, blocks_on_id FROM blocked_by ORDER BY card_id, blocks_on_id"),
            _plain(path, "SELECT src_id, dst_id FROM refs ORDER BY src_id, dst_id"),
            _plain(path, "SELECT id FROM comments ORDER BY id"),
            _plain(path, "SELECT entity_id FROM tags ORDER BY entity_id"))


def test_delete_removes_the_issue_its_own_rows_and_every_row_pointing_at_it_and_keeps_the_others(repo: DbIssueRepo, path: Path):
    repo.open(HOME.id, ISSUE, (LOW.id, FAR.id))
    repo.open(HOME.id, BARE, (LOW.id,))
    _write(path, "INSERT INTO refs (src_id, dst_id, origin) VALUES (?, ?, ?)",
           [(ISSUE.id, LOW.id, "link"), (FAR.id, ISSUE.id, "explicit"), (LOW.id, BARE.id, "link")])
    _write(path, "INSERT INTO comments (id, entity_id, author, body, created_at) VALUES (?, ?, 'me', 'b', ?)",
           [("k1", ISSUE.id, STAMP), ("k2", BARE.id, STAMP)])
    _write(path, "INSERT INTO tags (entity_id, tag) VALUES (?, 'x')", [(ISSUE.id,), (BARE.id,)])
    repo.delete(ISSUE.id)
    assert _kept(path) == ([(BARE.id,)], [(BARE.id,)], [(LOW.id, BARE.id)], [(LOW.id, BARE.id)], [("k2",)], [(BARE.id,)])


@pytest.mark.parametrize("entity_id", [
    pytest.param(LOW.id, id="a card id"),
    pytest.param(UNKNOWN, id="an unknown id"),
    pytest.param(ISSUE.id[:8], id="a prefix of an issue's id"),
])
def test_delete_of_what_is_not_an_issue_removes_nothing(repo: DbIssueRepo, cards: DbCardRepo, path: Path, entity_id):
    repo.open(HOME.id, ISSUE, (LOW.id,))
    _write(path, "INSERT INTO refs (src_id, dst_id, origin) VALUES (?, ?, ?)", [(ISSUE.id, LOW.id, "link")])
    before = _kept(path)
    repo.delete(entity_id)
    assert (_kept(path), cards.get(LOW.id)) == (before, LOW)


def test_a_deleted_issue_leaves_the_card_graph(repo: DbIssueRepo, cards: DbCardRepo):
    repo.open(HOME.id, ISSUE, (FAR.id,))
    repo.delete(ISSUE.id)
    graph = cards.graph()
    assert (ISSUE.id in graph, graph[FAR.id].blocked_by, repo.get(ISSUE.id)) == (False, (), None)


def test_a_card_deleted_leaves_the_issues_blocks(repo: DbIssueRepo, cards: DbCardRepo):
    repo.open(HOME.id, ISSUE, (LOW.id, HIGH.id))
    cards.delete([LOW.id])
    assert repo.blocks(ISSUE.id) == (BlockedCard(HIGH.id, "High"),)
```

- [ ] Run: `uv run pytest tests/modules/board/adapters/test_db_issue_repo.py -q` → FAIL, `AttributeError: 'DbIssueRepo' object has no attribute 'delete'`.
- [ ] Append to `DbIssueRepo` in `unlit/modules/board/adapters/db_issue_repo.py`:

```python
    def delete(self, issue_id: str) -> None:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                if connection.execute("SELECT 1 FROM entities WHERE id = ? AND kind = 'issue'", (issue_id,)).fetchone() is not None:
                    connection.execute("DELETE FROM blocked_by WHERE blocks_on_id = ?", (issue_id,))
                    connection.execute("DELETE FROM refs WHERE dst_id = ?", (issue_id,))
                    connection.execute("DELETE FROM entities WHERE id = ? AND kind = 'issue'", (issue_id,))
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
```

  (Deleting the `entities` row lets the foreign keys, `ON DELETE CASCADE`, take the `issues` row, its comments, its tags and its outgoing `refs`.)
- [ ] Run: `uv run pytest tests/modules/board/adapters -q` → PASS.

### Step 4.4: CLI `show`/`delete` — failing rendering tests, then implement

- [ ] In `tests/cli/commands/test_board.py`, add `BlockedCard`, `Elsewhere`, `Issue`, `IssueDetail` and `Viewed` to the contract import (sorted), and append:

```python
ISSUE = Issue(id="91919191-9191-4919-8919-919191919191", title="Q", body=None, status="open", close_reason=None,
              created_at="2026-11-28T20:10:15+00:00", updated_at="2026-11-28T20:10:16+00:00")
ISSUE_KEYS = ["id", "kind", "title", "body", "status", "close_reason", "blocks", "created_at", "updated_at", "comments", "refs",
              "referenced_by"]
ISSUE_HEAD = f"Q  [open]  ({ISSUE.id})"
ELSEWHERE = f"no issue with id i9 in this project; it belongs to project away ({AWAY.id})"


def _viewed(*blocks: BlockedCard, **changes) -> Viewed:
    return Viewed(IssueDetail(replace(ISSUE, **changes), AWAY, blocks))


def test_a_viewed_issue_is_its_detail_then_its_owner(client):
    shown = client(board=_board(show=lambda cmd: _viewed(BlockedCard("a1", "A"))))(["show", ISSUE.id]).output
    document = json.loads(shown)
    data = {"id": ISSUE.id, "kind": "issue", "title": "Q", "body": None, "status": "open", "close_reason": None, "blocks": ["a1"],
            "created_at": ISSUE.created_at, "updated_at": ISSUE.updated_at, "comments": [], "refs": [], "referenced_by": [],
            "project": {"id": AWAY.id, "name": "away"}}
    assert (shown.count("\n"), list(document["data"]), document) == (1, [*ISSUE_KEYS, "project"], {"ok": True, "data": data})


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, shown", [
    pytest.param(_viewed(), ISSUE_HEAD, id="no blocks and no body, the header alone"),
    pytest.param(_viewed(status="closed", close_reason="wontfix"), f"Q  [closed: wontfix]  ({ISSUE.id})",
                 id="a close reason beside the status (brd test_pretty.py:30)"),
    pytest.param(_viewed(status="closed"), f"Q  [closed]  ({ISSUE.id})", id="closed without a reason"),
    pytest.param(_viewed(BlockedCard("a1", "Work"), BlockedCard("e1", "Other")), f"{ISSUE_HEAD}\nblocks: [[Work]], [[Other]]",
                 id="the cards it blocks in order, a foreign one unprefixed"),
    pytest.param(_viewed(body="line one\n[[ghost]]"), f"{ISSUE_HEAD}\n\nline one\n[[ghost]]",
                 id="the body after an empty line, raw, links not rendered"),
    pytest.param(_viewed(body=""), ISSUE_HEAD, id="an empty body, the header alone"),
    pytest.param(_viewed(BlockedCard("a1", "Work"), body="Why."), f"{ISSUE_HEAD}\nblocks: [[Work]]\n\nWhy.", id="blocks, then the body"),
    pytest.param(_viewed(title="café → ✓", body='say "hi"'), f"café → ✓  [open]  ({ISSUE.id})\n\nsay \"hi\"",
                 id="non-ascii and quotes printed as they are"),
])
def test_pretty_show_of_an_issue_is_brds_issue_text(client, flag, result, shown):
    assert client(board=_board(show=lambda cmd: result))(["show", "X", flag]).output == shown + "\n"


@pytest.mark.parametrize("args, shown", [
    pytest.param(["delete", "i9"], _error("IssueNotFoundError", ELSEWHERE), id="json"),
    pytest.param(["delete", "i9", "--pretty"], f"Error (IssueNotFoundError): {ELSEWHERE}\n", id="pretty"),
])
def test_delete_of_another_projects_issue_names_its_owner(client, args, shown):
    assert client(board=_board(delete=lambda cmd: Elsewhere("i9", AWAY)))(args).output == shown
```

  Leave the existing unknown-id assertions in `test_board.py` (the `Missing("nope")` rows of `test_show`, `test_delete` and the pretty refusals) as they are.
- [ ] Run: `uv run pytest tests/cli/commands/test_board.py -q` → FAIL. The new `show` tests print nothing for `Viewed` (no `case` matches), and `delete` prints nothing for `Elsewhere`.
- [ ] In `unlit/cli/commands/board.py`: add `Elsewhere` and `Viewed` to the contract import (sorted). In `show`, add after the `Shown` case:

```python
        case Viewed(detail):
            owner = {"id": detail.owner.id, "name": detail.owner.name}
            render(_issue_text(detail) if pretty else {**issue_detail(detail), "project": owner}, pretty=pretty)
```

  In `delete`, add after the `Parental` case:

```python
        case Elsewhere(issue_id, owner):
            elsewhere(issue_id, owner, pretty=pretty)
```

  and add after `_described`:

```python
def _issue_text(detail: IssueDetail) -> str:
    issue = detail.issue
    status = issue.status if issue.close_reason is None else f"{issue.status}: {issue.close_reason}"
    parts = [f"{issue.title}  [{status}]  ({issue.id})"]
    if detail.blocks:
        parts.append("blocks: " + ", ".join(f"[[{card.title}]]" for card in detail.blocks))
    if issue.body:
        parts += ["", issue.body]
    return "\n".join(parts)
```

- [ ] Run: `uv run pytest tests/cli -q` → PASS.

### Step 4.5: Acceptance

- [ ] Append to `tests/acceptance/test_issues.py`:

```python
def test_show_of_an_issue_answers_its_detail_and_its_project(client, home):
    card = _data(client(["add", "--title", "Work"]))["id"]
    issue = _data(client(["issue", "open", "--title", "Q", "--blocks", card]))["id"]
    shown = _data(client(["show", issue]))
    assert (list(shown), shown["blocks"], shown["project"]) == ([*ISSUE_KEYS, "project"], [card], {"id": home["id"], "name": "home"})


def test_show_of_another_projects_issue_answers_it_with_that_project(client, tmp_path: Path, monkeypatch, home):
    away = _project(client, tmp_path / "away", monkeypatch)
    theirs = _data(client(["issue", "open", "--title", "Theirs"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    shown = _data(client(["show", theirs]))
    assert (shown["title"], shown["status"], shown["project"]) == ("Theirs", "open", {"id": away["id"], "name": "away"})


@pytest.mark.parametrize("args", [
    pytest.param([], id="without cascade (brd test_cli_issues.py:55)"),
    pytest.param(["--cascade"], id="cascade is ignored for an issue"),
])
def test_delete_of_an_issue_frees_the_card_it_blocked(client, home, args):
    card = _data(client(["add", "--title", "Work"]))["id"]
    issue = _data(client(["issue", "open", "--title", "Q", "--blocks", card]))["id"]
    deleted = _data(client(["delete", issue, *args]))
    shown = _data(client(["show", card]))
    assert (deleted, _data(client(["issue", "list"])), shown["status"], shown["blocked_by"]) == ({"deleted": [issue]}, [], "todo", [])


def test_delete_of_another_projects_issue_is_refused_and_deletes_nothing(client, tmp_path: Path, monkeypatch, home):
    away = _project(client, tmp_path / "away", monkeypatch)
    theirs = _data(client(["issue", "open", "--title", "Theirs"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    message = f"no issue with id {theirs} in this project; it belongs to project away ({away['id']})"
    errors = [_error(client(["delete", theirs, *args])) for args in ([], ["--cascade"])]
    monkeypatch.chdir(tmp_path / "away")
    assert (errors, [item["id"] for item in _data(client(["issue", "list"]))]) == (
        [{"type": "IssueNotFoundError", "message": message}] * 2, [theirs])


def test_a_deleted_card_leaves_the_blocks_of_the_issue(client, home):
    gone = _data(client(["add", "--title", "Gone"]))["id"]
    kept = _data(client(["add", "--title", "Kept"]))["id"]
    issue = _data(client(["issue", "open", "--title", "Q", "--blocks", gone, "--blocks", kept]))["id"]
    _data(client(["delete", gone]))
    assert _data(client(["show", issue]))["blocks"] == [kept]


def test_pretty_show_of_an_issue_is_brds_text(client, home):
    card = _data(client(["add", "--title", "Work"]))["id"]
    issue = _data(client(["issue", "open", "--title", "Q", "--body", "line one\nline two", "--blocks", card]))["id"]
    assert _shown(client(["show", issue, "--human"])) == f"Q  [open]  ({issue})\nblocks: [[Work]]\n\nline one\nline two\n"


def test_pretty_show_of_a_closed_issue_names_its_reason(client, settings, home):
    issue = _issue_by_sql(settings, home["id"], "closed", "wontfix", "Q")
    assert _shown(client(["show", issue, "--pretty"])) == f"Q  [closed: wontfix]  ({issue})\n"


def test_pretty_show_of_a_card_names_the_issue_blocking_it(client, home):
    card = _data(client(["add", "--title", "Work"]))["id"]
    _data(client(["issue", "open", "--title", "Grammar ambiguity", "--blocks", card]))
    assert "blocked by: [[Grammar ambiguity]] (issue, open)" in _shown(client(["show", card, "--pretty"]))


def test_show_and_delete_of_an_unknown_id_are_unchanged(client, home):
    message = {"type": "CardNotFoundError", "message": "no card, issue, or document with id nope"}
    assert (_error(client(["show", "nope"])), _error(client(["delete", "nope"]))) == (message, message)


@pytest.mark.parametrize("where", [
    pytest.param(".", id="from the project's root (brd test_cli_leak_guard.py:143)"),
    pytest.param("sub/deeper", id="from a subfolder (brd test_cli_leak_guard.py:150)"),
])
def test_show_of_a_home_issue_never_leaks_another_projects_issues(client, tmp_path: Path, monkeypatch, home, where):
    ids = _away_marker(client, tmp_path, monkeypatch)
    folder = tmp_path / "home" / where
    folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(folder)
    outputs = [_shown(client(["show", ids["mine"], *flag])) for flag in ([], ["--pretty"])]
    assert [("AWAY-MARKER" in out, ids["theirs"] in out, "HOME-MARKER" in out) for out in outputs] == [(False, False, True)] * 2
```

- [ ] Run: `uv run pytest tests/acceptance/test_issues.py -q` → PASS.

### Step 4.6: Gates and commit

- [ ] Run `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` → all clean. If `no-duplicates` pairs `IssueService.show` with `CardService.show`, or `_issue_text` with `_described`, follow its `fix:` line. They differ in calls and statement count, so neither is expected.
- [ ] Commit:

```bash
git add unlit tests
git commit -m "feat: unlit show and delete for an issue, brd's issue text, a foreign issue refused with its owner"
```

---

## Self-review against the spec

**Spec coverage.**
- Intent and the group: Task 1 (`issue` group, `open`), Task 2 (`list`), Task 3 (`update`), Task 4 (`show`/`delete`).
- The issue detail, its key order and `blocks` ascending: `issue_detail` (Task 1), `DbIssueRepo.blocks` with `ORDER BY cards.id`, and `FakeIssueRepo.blocks` sorted. `project` is added only by `show` (Task 4).
- `issue open`'s check order: project first (table rows "outside", "outside wins over a bad id"), then de-duplicated `--blocks` in first-seen order (`dict.fromkeys`; row "repeated ids"), each a card of any project (rows: unknown, issue, document, prefix, empty, the first bad one named). One atomic write (adapter tests: twice and no-entity both write nothing). Owned by the current project even for a foreign card (row plus acceptance).
- `issue list`: project before status (row plus acceptance), the exact `InvalidStatusError` text, own project only, `created_at` then `rowid` (adapter test with a tie whose ids run against insertion order).
- `issue update`: project, then not-an-issue (`Absent`: unknown, card, prefix), then owner (`Elsewhere`, with and without fields). Only the given fields are written, `""` included. No field writes nothing. A closed issue keeps its status and reason.
- `show`: global, needs a project, a document stays `Missing` (rows plus acceptance).
- `delete`: unknown or document → `Missing`, card unchanged, foreign issue → `Elsewhere` (with and without cascade), own issue → deleted with its incoming edges and refs (adapter test). The blocked cards are freed (integration plus acceptance).
- Card commands given an issue id: `update` (new row, Task 4), `block` (existing row "an issue is not a card"). `update <issue>` acceptance in Task 3.
- Pretty text: open/update as Python text, list lines, the show issue text (header, `closed: wontfix`, blocks, body raw), delete `{'deleted': [...]}` (the existing `test_a_pretty_answer_is_the_python_text_of_its_data` row covers the shape), every refusal.
- Required outcome §1-8: domain (Task 1, plus status and errors in 2-3), port and adapter (grown per task), service (grown per task), shared `required_project` (Task 1, unit test), contract and controller (per task), CLI (`issues.py` importing public `outside`/`issue_detail`/`elsewhere` from `board.py`), test support (fakes sharing one store via `FakeCardRepo.hold`/`drop`, builders, helpers).
- Acceptance list: every bullet of the spec's acceptance section has a test across Tasks 1-4. The leak guard is split: list in Task 2, show in Task 4.
- Not ported (`--ref`, close/reopen, comments, link indexing/rendering, documents): nothing implements them. `--ref` is pinned as a usage error.

**Placeholder scan.** No TBD, "similar to" or code-free code step. No test body branches: each row-dependent difference is a column of its table.

**Type consistency.**
- `IssueService.open/list_issues/update/show/delete`, `_project`, `_owned` and `_detail` are named the same in every task.
- `BoardController(service, issues)` is the same everywhere. `CardService` gains `issues` only in Task 4, and helpers and bootstrap change together in Task 4.
- `FakeIssueRepo(cards, issues)` and `FakeCardRepo.hold/drop` match their callers.
- `Elsewhere(issue_id, owner)` is used by `update_issue` (Task 3) and `delete` (Task 4).
- `an_issue_value(id, title, body, status, close_reason, created_at, updated_at)` and `an_issue_detail(issue, owner, blocks)` match every call.

**Review Focus.** Each of the five lines has its test in its owning task: Task 1 acceptance (exact texts, subfolder), Task 1 and Task 3 rows (empty title), Task 4 acceptance (a deleted card leaves `blocks`), Task 4 integration (two issues, one deleted).
<!-- task-pipeline: validated -->
