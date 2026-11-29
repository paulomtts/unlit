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
