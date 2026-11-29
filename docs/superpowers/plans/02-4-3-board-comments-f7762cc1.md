# 02.4.3 board: comments — spec

Card `f7762cc1`, story 4 (Issues and comments) of phase 02, third subtask. Built on 02.4.2 (`issue close/reopen`, present
at `1644938`). Parent design: `docs/superpowers/specs/2026-11-28-phase-02-board-design.md` (cited as *design*, by line).
Previous specs: `docs/superpowers/specs/02-4-1-board-issue-open-4ef0d7da.md` (*02.4.1*) and
`docs/superpowers/specs/02-4-2-board-issue-41b29653.md` (*02.4.2*), by line. Source ported: `/home/mtts/Code/brd` at
`b2635ed`, read-only (cited as `brd:<file>:<line>`).

## Intent

A `comment` group on the `board` module, with both renderings:

- **`unlit comment add ID BODY [--author NAME]`** adds a comment to a card or an issue of the current project. `BODY` `-`
  reads the text from standard input. The author is `--author`, else `$UNLIT_AUTHOR`, else `$BRD_AUTHOR`, else the login
  name.
- **`unlit comment list ID`** lists a card's or an issue's comments, oldest first.
- **`unlit comment delete COMMENT_ID`** deletes a comment on an entity of the current project and answers it.
- **Every card detail and every issue detail** (`add`, `show`, `list`, `update`, `block`, `unblock`, `next`; `issue
  open/list/update/close/reopen`) carries the entity's comments, oldest first, instead of today's hard-coded `[]`.
  `show --pretty` of a card or an issue prints them in a `── comments ──` section.

Out of scope: link reindexing from comment bodies and `[[link]]` rendering in their text (story 5); documents as
commands (story 5). See "Out of scope".

## Inherited constraints

| Constraint | Source |
|---|---|
| Rewrite into the rings, not a copy; `brd`'s tests ported as scenarios | design l. 32-35 |
| Board behaviour is not changed; oddities are ported as they are and listed | design l. 48 |
| Same JSON envelope, field names, `error.type`, exit codes, `--pretty` text; ids and timestamps compared by shape | design l. 17-22 |
| One JSON line on stdout, errors included; `error.type` is `brd`'s class name; exit 0 or 1; `--pretty` and `--human` both give `brd`'s text | design l. 153-157 |
| Board commands top level; `comment` a group | design l. 108-110 |
| `bootstrap/` reads the environment once, the comment author included, into settings; `build_app(settings)` | design l. 116-117 |
| Author default order: `--author`, `$UNLIT_AUTHOR`, `$BRD_AUTHOR`, the login name | design l. 117-119; card |
| Comments: body `-` reads stdin; an empty body is refused; ownership is checked before capability | design l. 142-143 |
| Ids are full uuid4 strings matched exactly; no prefix matching | design l. 132 |
| A command acts on the current project; a foreign id is refused with the owner's name; `show` is global | design l. 138-141 |
| The clock and new ids through the kernel ports; the working directory read in `cli/` and passed in | design l. 120-121 |
| No SQL outside `adapters/` and `platform/`; no environment read outside `bootstrap/` and `platform/` | design l. 60-61 |
| Schema unchanged: `comments(id, entity_id → entities ON DELETE CASCADE, author, body, created_at)` exists | design l. 113-115; `unlit/platform/sql/tables/comments.py` |
| Link references rebuilt from comments are story 5 | design l. 148-149, 192-193 |
| No loosening, no baseline, no edit of `tests/architecture/test_rules.py` or the profile | design l. 57-59; `AGENTS.md` |
| The three gates pass with this subtask alone; it is a vertical slice | design l. 67-71; card |
| No `#` comments in `unlit/` or `tests/`; docstrings state a contract only; no new runtime dependency | design l. 65-66, 72-73; card |
| Use case: one Given/When/Then table over the controller with fakes, a row per `Result` variant; adapter on a real SQLite file; commands: rendering and acceptance | design l. 159-167 |
| Card detail and issue detail key order, the foreign-entity message shape, the `show` text | 02.4.1 l. 53-68; 02.4.2 l. 77-78; `unlit/cli/commands/board.py:274-359` |
| Do not push, do not run `uv tool install`, do not touch `~/.local` | card |

## Behaviour ported from `brd`

Sources: `brd:src/brd/comments.py:1-81`, `brd:src/brd/cli/comments.py:1-57`, `brd:src/brd/entities.py:15,29-69`,
`brd:src/brd/views.py:10-11,36,52`, `brd:src/brd/pretty.py:14-15,50-56,97-98,115-116`, `brd:src/brd/cli/_app.py:86-108`,
`brd:src/brd/errors.py:37-57,93`.

### The comment, as JSON

A comment is the object with exactly these keys, in this order (`brd:views.py:10-11`, `dataclasses.asdict`):

```json
{"id": "<uuid4>", "entity_id": "<card or issue id>", "author": "<name>", "body": "<text as given>", "created_at": "<iso>"}
```

`id` is a new uuid4 string from the id source; `created_at` is the clock's now, `.isoformat()` (UTC, `+00:00`, as every
other timestamp of the board). `body` is stored and answered **verbatim**: no strip, a trailing newline from standard
input kept (`brd:test_cli_social.py:30-32`).

### `unlit comment add`

Signature (`brd:cli/comments.py:13-22`): docstring `Add a comment.`; argument `ENTITY_ID` (parameter `entity_id`), help
`Card or issue id.`; argument `BODY`, help `Comment text; "-" reads it from stdin.`; `--author`, default `None`, help
`Author name (default: $UNLIT_AUTHOR, then $BRD_AUTHOR, then the OS user).`; `--pretty/--human`, help
`Human-readable output.`. A missing `ENTITY_ID` or `BODY`: Typer usage error, exit 2, no envelope.

`BODY` exactly `-` means: read all of standard input **first**, before anything else is checked (`brd:cli/comments.py:23`
runs before `run` opens the project). Any other `BODY`, `--` or ` -` included, is the text itself
(Click's own parsing applies first: a bare `--` is its end-of-options marker, so those two are passed after a `--`).

Checks, in exactly this order, all before any write:

1. **The current project** of `Path.cwd().resolve()`. None: `ProjectNotFoundError`,
   ``no registered project at or above {start}; run `unlit init` there``, exit 1.
2. **The author**: the first non-empty of `--author`, then the settings' default author (below). An empty `--author ""`
   falls through to the default (`brd:comments.py:22`, truthiness). When neither gives a name, see "No author" under
   Decisions: `NoAuthorError`, exit 1. (`brd` resolves the author as an argument of `comments.add`, so after the project
   and before the entity, `brd:cli/comments.py:24-30`.)
3. **The entity exists**: no card, issue or document has exactly that id (unknown, a prefix, `""`, a comment id):
   `EntityNotFoundError`, exactly `no entity with id {ID}` (`brd:entities.py:34-38`).
4. **The owner**: an entity of another project: the error of its kind, `CardNotFoundError`, `IssueNotFoundError` or
   `DocumentNotFoundError`, exactly `no {kind} with id {ID} in this project; it belongs to project {owner.name}
   ({owner.id})` (`brd:entities.py:41-56`). Checked before capability and before the body: a foreign document answers
   `DocumentNotFoundError`, a foreign issue with an empty body `IssueNotFoundError`
   (`brd:test_project_scope.py:603-613`).
5. **The capability**: an own document: `NotCommentableError`, exactly `documents can't be commented on`
   (`brd:entities.py:59-69`, `brd:test_comments.py:25-28`).
6. **The body**: `body.strip()` empty (`""`, spaces, `"\n"`, tabs, an empty standard input):
   `EmptyCommentError`, exactly `comment body is empty` (`brd:comments.py:38-39`).

Then one `INSERT` of the comment. Nothing else is written: the entity's `updated_at` is **not** changed. Answer: the
comment object, exit 0.

### `unlit comment list`

Signature (`brd:cli/comments.py:34-39`): docstring `List comments, oldest first.`; argument `ENTITY_ID`, help
`Card or issue id.`; `--pretty/--human`.

Checks 1, 3 and 4 of `add`, in that order; **no capability check** (`brd:comments.py:65-67`): an own document answers
its comments, `[]` in practice. Answer: the array of the entity's comment objects, ordered by `created_at` ascending,
then by insertion order for equal `created_at` (`brd:comments.py:59`, `ORDER BY created_at, rowid`); `[]` when none.

### `unlit comment delete`

Signature (`brd:cli/comments.py:49-54`): docstring `Delete a comment.`; argument `COMMENT_ID`, help `Comment id.`;
`--pretty/--human`.

Checks, in order: 1 (the current project); then **the comment**: no comment with exactly that id (unknown, a prefix,
a card id): `CommentNotFoundError`, exactly `no comment with id {ID}`; then **its entity's owner**: another project's:
`CommentNotFoundError`, exactly `no comment with id {ID} in this project; it belongs to project {owner.name}
({owner.id})` (`brd:comments.py:70-77`, `brd:test_project_scope.py:920-927`), nothing deleted. Then one `DELETE`.
Answer: the deleted comment object as it was stored, exit 0. The entity's `updated_at` is not changed.

### Comments in card and issue details

`"comments"` in the card detail (`unlit/cli/commands/board.py:288`) and the issue detail (`:307`) becomes the array of
the entity's comment objects, oldest first, same order as `comment list` (`brd:views.py:36,52`). This holds for every
command that answers a detail, the `show` of another project's card or issue included (`show` is global,
`brd:test_project_scope.py:937-941`). `tree` nodes have no `comments` key (unchanged). Key order of both details is
unchanged.

A comment's lifetime follows its entity: deleting a card (`delete`, `delete --cascade`), an issue, or forgetting the
project deletes its comments (the schema's `ON DELETE CASCADE`, already in place; `brd:test_comments.py:58-62`,
`brd:test_cli.py:1290-1336`).

### `--pretty` / `--human` text

- **`comment add`, `comment delete`**: no renderer in `brd` (`brd:cli/_app.py:105-108`), so `str(<comment dict>)` on one
  line, as `issue update` (02.4.1 l. 169-170): `unlit/cli/terminal.py` `render` already does this.
- **`comment list`** (`brd:pretty.py:50-56,115-116`): for each comment, the line `f"{author} · {stamp}"` where
  `stamp = created_at[:16].replace("T", " ")` (e.g. `claude · 2026-11-28 20:10`; the separator is U+00B7 with one space
  each side), then each line of `body.splitlines()` prefixed with two spaces; all joined with `\n`. No comments: one empty
  line. A body line that is empty prints as two spaces.
- **`show` of a card or an issue** (`brd:pretty.py:97-98`): when the entity has comments, after the header, the
  `blocked by:`/`blocks:` line and the body, append `""`, `── comments ──` (U+2500 twice, a space, `comments`, a
  space, U+2500 twice), then the same lines as `comment list`. No comments: the text is unchanged. With no body the
  section follows the header (and its blocker line) directly after one blank line.
- Comment bodies print **raw**: `[[...]]` in a body is not resolved (story 5).
- **Refusals**: `Error ({type}): {message}`, exit 1, with the types and messages above.

### The `comment` group

`unlit comment` has help `Comment on cards and issues.`, `no_args_is_help=True` (bare `unlit comment` shows the help;
Typer's exit code for that is kept as is), and lists `add`, `list`, `delete` in that order (`brd:cli/comments.py:9-10`).

### The author default, in settings

`Settings` gains `author: str | None`. `Settings.from_env(env)` sets it to the first **non-empty** value among `env`'s
`UNLIT_AUTHOR`, `BRD_AUTHOR`, then the login name as `getpass.getuser()` reads it from the environment: `LOGNAME`, `USER`,
`LNAME`, `USERNAME`, in that order; `None` when all are missing or empty. It still reads `env` and nothing else, touches
no file, and its `data_dir` behaviour (and the `KeyError` for `"HOME"`) is unchanged. `bootstrap/main.py` is unchanged:
it still passes `os.environ`. `build_app` hands `settings.author` to the comment service.

## Required outcome

Run `uv run xarch where <path>` before creating each file. Names are the spec's; the planner may refine them within
`docs/project/architecture.md` §8.8 (a `Result` variant is one word; unions `<Verb><Noun>Result`).

### 1. Domain — `unlit/modules/board/domain/`

- `published.py`: frozen `Comment(id, entity_id, author, body, created_at)`, all `str`, docstring stating the fields
  open the comment object in this order. `CardDetail` and `IssueDetail` gain `comments: tuple[Comment, ...] = ()` as
  their last field (the default spares existing builders); their docstrings add "its comments, oldest first".
- `errors.py`, written as the existing ones: `NoAuthor()`, `EntityNotFound(entity_id)`,
  `EntityInOtherProject(entity_id, kind, owner)`, `NotCommentable(kind)`, `EmptyComment()`,
  `CommentNotFound(comment_id)`, `CommentInOtherProject(comment_id, owner)`. `brd`'s error type names appear only in
  `cli/`.

### 2. Port, adapter, fake

- `application/ports/comment_repo.py`, `CommentRepo(Protocol)`, each docstring a contract:
  - `add(comment: Comment) -> None`: store it; one atomic step; an `entity_id` that is no entity raises, nothing stored.
  - `get(comment_id: str) -> Comment | None`: exactly that id; `None` otherwise. Reads only.
  - `on(entity_id: str) -> tuple[Comment, ...]`: that entity's comments, `created_at` ascending, then the order they
    were stored; `()` when none. Reads only.
  - `delete(comment_id: str) -> None`: delete that comment; nothing when there is none.
- `adapters/db_comment_repo.py`, `DbCommentRepo(client: SqliteClient)`, modelled on `db_issue_repo.py`
  (`SqliteClient.connect()`, explicit commit/rollback); `on` is `ORDER BY created_at, rowid`.
- `tests/fakes/fake_comment_repo.py`, `FakeCommentRepo(comments: Iterable[Comment] = ())`: the same contract in
  memory, a stable sort on `created_at` keeping insertion order. It need not refuse an unknown `entity_id` (the
  service checks first); the adapter test proves the store's refusal.

### 3. Services — `unlit/modules/board/application/services/`

- `comment_service.py`, `CommentService(comments: CommentRepo, cards: CardRepo, current: CurrentProject, clock: Clock,
  ids: IdSource, author: str | None)`:
  - `add(cwd: Path, entity_id: str, body: str, author: str | None) -> Comment`: the checks of `add` above in their
    order (project by `required_project`, then `author or self._author` else `NoAuthor`, then the entity's `Node` from
    `cards.graph()`, else `EntityNotFound`; its `owner` against the project, else `EntityInOtherProject(id, node.kind,
    node.owner)`; `node.kind` in `("card", "issue")`, else `NotCommentable(kind)`; `body.strip()`, else
    `EmptyComment`), then `comments.add(Comment(str(ids.new()), entity_id, author, body, clock.now().isoformat()))`.
  - `list_comments(cwd: Path, entity_id: str) -> tuple[Comment, ...]`: project, exists, owner; then `comments.on`.
  - `delete(cwd: Path, comment_id: str) -> Comment`: project; `comments.get` else `CommentNotFound`; `cards.owner(
    comment.entity_id)` is not `None` and its id differs from the project's → `CommentInOtherProject(comment_id, owner)`; then `comments.delete`;
    answers the comment read before the delete.
  - The "exists, then owned" step is shared by `add` and `list_comments` through one private helper (answering the
    `Node`), so `no-duplicates` does not trip.
- `card_service.py` and `issue_service.py`: each constructor gains `comments: CommentRepo`; `_detail` fills
  `comments=self._comments.on(<id>)`. No other change to them.

### 4. Contract — `unlit/modules/board/contract/`

- `commands.py`: `AddComment(cwd: Path, entity_id: str, body: str, author: str | None)`,
  `ListComments(cwd: Path, entity_id: str)`, `DeleteComment(cwd: Path, comment_id: str)`.
- `results.py` (names indicative, one word, none reusing an existing variant): `Commented(comment)`,
  `Thread(comments: tuple[Comment, ...])`, `Erased(comment)`, `Anonymous()`, `Nowhere(entity_id)` (no entity),
  `Alien(entity_id, kind, owner)` (another project's entity), `Mute(kind)` (not commentable), `Blank()` (empty body),
  `Unheard(comment_id)` (no comment), `Overseas(comment_id, owner)` (another project's comment). Unions:
  - `AddCommentResult = Commented | Outside | Anonymous | Nowhere | Alien | Mute | Blank`;
  - `ListCommentsResult = Thread | Outside | Nowhere | Alien`;
  - `DeleteCommentResult = Erased | Outside | Unheard | Overseas`.
- `__init__.py`: `Comment` and every new name in the imports and `__all__`.

### 5. Controller — `unlit/modules/board/application/controller.py`

Constructor gains `comments: CommentService` (third parameter). `add_comment(cmd: AddComment) -> AddCommentResult`,
`list_comments(cmd: ListComments) -> ListCommentsResult`, `delete_comment(cmd: DeleteComment) -> DeleteCommentResult`,
modelled on `update_issue`: each domain error to its variant, success to its variant.

### 6. Bootstrap

- `settings.py`: the `author` field and its `from_env` rule above; the docstring states it.
- `app.py`: `comments = DbCommentRepo(store)`; pass `comments` to `IssueService` and `CardService`; build
  `CommentService(comments, cards, current, SystemClock(), RandomIds(), settings.author)`; pass it to
  `BoardController`; `cli.add_typer(comments_commands.app, name="comment")` after `issue`.

### 7. CLI

- `unlit/cli/commands/comments.py`: `app = typer.Typer(help="Comment on cards and issues.", no_args_is_help=True)`;
  module-level `Argument`/`Option` constants; commands `add`, `list` (function e.g. `list_comments`), `delete`, with the
  signatures above, sending `Path.cwd().resolve()`. `add` reads standard input (`sys.stdin.read()` or
  `typer.get_text_stream("stdin").read()`) when `body == "-"`, before calling the controller. Rendering:
  `Commented`/`Erased` → `render(comment_dict(c), pretty=pretty)`; `Thread` → JSON `render([...], pretty=False)`, or
  with `pretty` the comment lines (an empty line when none); `Outside` → `outside(start, pretty=pretty)`;
  `Anonymous` → `refuse("NoAuthorError", "no comment author; pass --author or set $UNLIT_AUTHOR", ...)`;
  `Nowhere(x)` → `EntityNotFoundError`, `no entity with id x`; `Alien(x, kind, owner)` → the type for `kind`
  (`card` → `CardNotFoundError`, `issue` → `IssueNotFoundError`, `document` → `DocumentNotFoundError`) and the foreign
  message with `kind`; `Mute(kind)` → `NotCommentableError`, `f"{kind}s can't be commented on"`; `Blank` →
  `EmptyCommentError`, `comment body is empty`; `Unheard(x)` → `CommentNotFoundError`, `no comment with id x`;
  `Overseas(x, owner)` → `CommentNotFoundError`, the foreign message with `comment`. If the foreign-message text now
  repeats across `_foreign`, `elsewhere` and the new arms, follow `no-duplicates`' `fix:` (one shared public helper in
  `cli/commands/board.py`, e.g. `foreign_message(what, item_id, owner)`), do not weaken it.
- `unlit/cli/commands/board.py`: a public `comment_dict(comment) -> dict` (keys in the order above) and
  `comment_lines(comments) -> list[str]` (the pretty lines); `_detail` and `issue_detail` use `comment_dict`;
  `_described` and `_issue_text` append `["", "── comments ──", *comment_lines(...)]` when there are comments.

No migration, no schema change, no change to `terminal.py`, `main.py`, the profile or the guard test.

## Tests

Tables use `pytest.mark.parametrize(..., [pytest.param(..., id="...")])`; `brd` origins go in ids, never in `#`
comments; no branches in a test body; literal ids. Names, over `tests/modules/board/builders.py` and
`application/helpers.py`: `HOME` current, `AWAY` another; `C1` a card of `HOME`, `F1` of `AWAY`; `I1` an issue of
`HOME`, `IA` of `AWAY`; `D1` a document of `HOME` and `DA` of `AWAY` (both seeded through `others`; the builders'
`D1_DOC` is `AWAY`'s, so `D1`'s tuple names `HOME.id`, and `DA` needs a new id); `M1` a comment on `C1`, `MA` a comment on
`F1` (`K1_ID` and `K2_ID` in the builders are card ids, not to be reused for comments); `OLD`, `LATER`, `NOW` times.
`builders.py` gains `a_comment(...)`, and `a_detail` and `an_issue_detail` gain `comments=()`. `helpers.controller(...)` gains `comments: Iterable[Comment] = ()`
and `author: str | None = "alice"`, and wires one `FakeCommentRepo` into all three services.

**integration — `tests/modules/board/application/test_add_comment.py` (new).** Reason: `AddCommentResult`'s table
through the real controller and services with fakes (design l. 162-163; integration tier by `xarch where`). Columns
`given, when, then`.

| id | given | when `AddComment(cwd, id, body, author)` | then |
|---|---|---|---|
| on a card (`brd:test_comments.py:15-22`) | C1 | `(C1, "one", "bob")` | `Commented(Comment(AN_ID str, C1, "bob", "one", NOW iso))` |
| on an issue (`brd:test_cli_issues.py:41-45`) | I1 | `(I1, "on issue", "claude")` | `Commented`, entity I1 |
| default author when none given (`brd:test_comments.py:65-71`) | C1, author `"alice"` | `(C1, "x", None)` | `Commented`, author `alice` |
| an empty `--author` falls through | C1, author `"alice"` | `(C1, "x", "")` | `Commented`, author `alice` |
| the body is kept verbatim (`brd:test_cli_social.py:30-32`) | C1 | `(C1, "long\ntext\n", "bob")` | body `"long\ntext\n"` |
| outside every project | C1, `current=None` | `(C1, "x", "bob")` | `Outside(...)` |
| no author anywhere | C1, author `None` | `(C1, "x", None)` | `Anonymous()` |
| no author wins over an unknown id | author `None` | `(UNKNOWN, "x", None)` | `Anonymous()` |
| unknown (`brd:test_comments.py:31-33`) | — | `(UNKNOWN, "hi", "bob")` | `Nowhere(UNKNOWN)` |
| a prefix | C1 | `(C1[:8], "hi", "bob")` | `Nowhere(C1[:8])` |
| foreign card (`brd:test_project_scope.py:258` `comments_add_foreign_card`) | F1 | `(F1, "hi", "bob")` | `Alien(F1, "card", AWAY)` |
| foreign issue (`:605` `comments_add_foreign_issue`) | IA | `(IA, "hi", "bob")` | `Alien(IA, "issue", AWAY)` |
| foreign issue, empty body (`:609`) | IA | `(IA, "   ", "bob")` | `Alien(IA, "issue", AWAY)` |
| foreign document, before capability (`:613`) | DA | `(DA, "hi", "bob")` | `Alien(DA, "document", AWAY)` |
| own document (`brd:test_comments.py:25-28`) | D1 | `(D1, "hi", "bob")` | `Mute("document")` |
| own document, empty body: capability first | D1 | `(D1, " ", "bob")` | `Mute("document")` |
| empty body (`brd:test_comments.py:38-41`) | C1 | `(C1, "   ", "bob")` | `Blank()` |
| empty string / newline only / tab | C1 | `""`, `"\n"`, `"\t"` (three rows) | `Blank()` |

Beside it, plain tests on the same fakes: after `Commented`, `list_comments(C1)` answers it and `show C1`'s detail has
it in `comments`, while `C1`'s `updated_at` is unchanged; after each refusal row, `list_comments` of the target (own)
answers `()`; after `Commented` on `I1`, `show I1`, `list_issues`, `update_issue` and `close_issue` details carry it;
after `Commented` on `C1`, `list_cards`, `update`, `block`, `unblock` and `next_cards` details carry it.

**integration — `tests/modules/board/application/test_list_comments.py` (new).** `ListCommentsResult`'s table.

| id | given | when `ListComments(cwd, id)` | then |
|---|---|---|---|
| oldest first (`brd:test_comments.py:21`) | on C1: `two` at LATER, `one` at OLD | `C1` | `Thread((one, two))` |
| equal times keep insertion order | on C1: `a` then `b`, both at OLD | `C1` | `Thread((a, b))` |
| none | C1 | `C1` | `Thread(())` |
| an issue's | M on I1 | `I1` | `Thread((M,))` |
| own document, no capability check | D1 | `D1` | `Thread(())` |
| outside every project | C1, `current=None` | `C1` | `Outside(...)` |
| unknown (`brd:test_comments.py:34-35`) | — | `UNKNOWN` | `Nowhere(UNKNOWN)` |
| foreign card (`brd:test_project_scope.py:620` `comments_list_foreign_card`) | F1 with MA | `F1` | `Alien(F1, "card", AWAY)` |
| foreign issue (`:616`) | IA | `IA` | `Alien(IA, "issue", AWAY)` |

**integration — `tests/modules/board/application/test_delete_comment.py` (new).** `DeleteCommentResult`'s table.

| id | given | when `DeleteComment(cwd, id)` | then |
|---|---|---|---|
| own (`brd:test_project_scope.py:929-932`) | M1 on C1 | `M1.id` | `Erased(M1)` |
| on an own issue | M on I1 | `M.id` | `Erased(M)` |
| outside every project | M1, `current=None` | `M1.id` | `Outside(...)` |
| unknown (`brd:test_comments.py:53-55`, `test_project_scope.py:926`) | — | `"nope"` | `Unheard("nope")` |
| a card id | C1 | `C1` | `Unheard(C1)` |
| on another project's entity (`brd:test_project_scope.py:920-925`) | MA on F1 | `MA.id` | `Overseas(MA.id, AWAY)` |

Beside it: after `Erased`, `list_comments(C1)` answers `()` and `show C1`'s `comments` is `()`; after `Overseas`,
`show F1` (global) still carries `MA` (`brd:test_project_scope.py:937-941`).

**integration — show tables.** `tests/modules/board/application/test_show_card.py`: rows `a card's comments, oldest
first` and `another project's card shows its comments (brd:test_project_scope.py:937-941)`; the same table (it already
holds the issue rows): `an issue's comments` and `another project's issue shows its comments`.

**unit (adapter) — `tests/modules/board/adapters/test_db_comment_repo.py` (new).** Reason: the SQL on a real SQLite
file (design l. 164); fixture as `test_db_issue_repo.py:65-80`.
- `add` then `get` round-trips every field, the body with newlines and trailing whitespace verbatim.
- `on`: `created_at` ascending; equal `created_at` in insertion order; `()` for an entity with none and for an unknown
  id; another entity's comments are not included.
- `get` of an unknown id is `None`; `delete` removes exactly that comment; `delete` of an unknown id changes nothing.
- `add` with an `entity_id` that is no entity raises `sqlite3.IntegrityError` and stores nothing (foreign key).
- deleting a card through `DbCardRepo.delete`, and an issue through `DbIssueRepo.delete`, deletes their comments
  (`brd:test_comments.py:58-62`).

**rendering — `tests/cli/commands/test_comments.py` (new).** Reason: what each `Result` shows,
`Mock(spec=BoardController)`, output only, never an exit code (02.4.1 l. 374-375). `tests/cli/conftest.py` registers
`comments_commands.app` as `comment`.
- `Commented`/`Erased` JSON: one line, the comment object, keys in order; pretty (`--pretty`, `--human`): `str` of that
  dict.
- `Thread` JSON: one line, the array; `Thread(())` → `[]`; pretty: two comments by `claude` at
  `2026-11-28T20:10:15.123456+00:00` and `me` → `claude · 2026-11-28 20:10`, `  line one`, `  line two`, `me · ...`,
  `  hi` (`brd:test_pretty.py:44-48`); a body with a blank middle line prints `  `; `Thread(())` pretty is one empty
  line.
- each refusal, JSON and pretty, with the type and exact message above: `Outside`, `Anonymous`, `Nowhere`, `Alien` for
  each of the three kinds, `Mute("document")`, `Blank`, `Unheard`, `Overseas`.
- the sent commands: `comment add X hi` → `AddComment(cwd, "X", "hi", None)`; `--author bot` → author `"bot"`;
  `comment add X -` with input `long\ntext\n` → body `"long\ntext\n"`; `comment add X -` with empty input → body `""`
  (sent; refusal is the domain's); `comment list X` → `ListComments(cwd, "X")`; `comment delete K` →
  `DeleteComment(cwd, "K")`.
- usage errors, controller not called: `comment add`, `comment add X`, `comment list`, `comment delete`.
- help: `comment --help` shows `Comment on cards and issues.` and names `add`, `list`, `delete` in that order;
  `comment add --help` shows `Add a comment.`, `Card or issue id.`, `Comment text; "-" reads it from stdin.`,
  `--author` and its help; `comment list --help` `List comments, oldest first.`; `comment delete --help`
  `Delete a comment.`, `Comment id.` (whitespace-normalised).

**rendering — `tests/cli/commands/test_board.py` and `test_issues.py`.** The card and issue detail JSON rows gain a
detail with two comments → `comments` is the two objects in order; `show --pretty` of a card with a description and
two comments ends `""`, `── comments ──`, the comment lines; of a card with no description and one comment: header,
`""`, `── comments ──`, lines; with no comments the text is unchanged (existing rows). The same for an issue
(`brd:test_pretty.py:4-14`, comment part without link rendering).

**acceptance — `tests/acceptance/test_settings.py`.** Reason: the settings rule through the real `from_env`
(design l. 116-119). One table for `author`:
- `{}` plus `XDG_DATA_HOME` only → `None`; `UNLIT_AUTHOR=u` → `u`; `UNLIT_AUTHOR=u, BRD_AUTHOR=b` → `u`;
  `BRD_AUTHOR=b, USER=x` → `b`; `UNLIT_AUTHOR="", BRD_AUTHOR=b` → `b`; `LOGNAME=l, USER=x` → `l`; `USER=x` → `x`;
  `LNAME=n` → `n`; `USERNAME=w` → `w`; `LOGNAME="", USER=x` → `x`.
- the existing `data_dir` rows and the `KeyError` rows pass unchanged.

**acceptance — `tests/acceptance/test_comments.py` (new).** Reason: the commands end to end through the real wiring on a
temporary store (design l. 165-167); each test asserts the exit code and the parsed envelope. Helpers modelled on
`tests/acceptance/test_issues.py:18-80`; a local fixture builds the app from
`Settings.from_env({"XDG_DATA_HOME": ..., "USER": "osuser"})` where a default author is needed.
- lifecycle (`brd:test_cli_social.py:12-20`): `add`; `comment add <card> first` exits 0, `author osuser`, keys in
  order, `entity_id` the card, `created_at` ISO UTC; `comment list` bodies `["first"]`; `show <card>`'s `comments[0].id`
  is it; `comment delete <id>` exits 0 and answers it; `comment list` is `[]`.
- author order (`brd:test_cli_social.py:23-27`): with `BRD_AUTHOR=claude` → `claude`; with `UNLIT_AUTHOR=u` and
  `BRD_AUTHOR=claude` → `u`; `--author bot` beats both; `--author ""` → the default.
- no author: settings with no author variable at all; `comment add <card> x` exits 1, `NoAuthorError`; with
  `--author bot` exits 0.
- stdin (`brd:test_cli_social.py:30-32`): `comment add <card> -` with input `long\ntext\n` → body `long\ntext\n`;
  with input `   \n` → `EmptyCommentError`; outside every project, `comment add X -` with input still answers
  `ProjectNotFoundError`.
- on an issue (`brd:test_cli_issues.py:41-45`): `comment add <issue> thoughts --author claude`; `show <issue>`'s
  `comments[0].author` is `claude`; `issue list` and `issue close` details carry it.
- details carry comments: after a comment on a card, `list`, `next`, `update --title`, `block`/`unblock` answers carry
  it; the card's `updated_at` is unchanged by `comment add` and `comment delete`.
- order: three comments added; `comment list` answers them in the order added.
- errors (`brd:test_cli_social.py:35-39`): `comment add nope x` → `EntityNotFoundError`, `no entity with id nope`;
  `comment list nope` → `EntityNotFoundError`; `comment delete nope` → `CommentNotFoundError`, `no comment with id nope`;
  `comment add <card> "  "` → `EmptyCommentError`, `comment body is empty`; each exits 1.
- a document, seeded by SQL (documents have no command yet, as 02.4.1 seeded closed issues): `comment add <doc> hi` →
  `NotCommentableError`, `documents can't be commented on`; `comment list <doc>` → `[]`.
- foreign (`brd:test_cli.py:1178-1180,1270-1288`): an `away` project with a card, an issue, a document (by SQL) and a
  comment on its card (by SQL, id `k-foreign`); from `home`: `comment list <away card>` → `CardNotFoundError`, message
  ends `it belongs to project away (<away id>)`; `comment add <away issue> hi` → `IssueNotFoundError`; `comment add
  <away doc> hi` → `DocumentNotFoundError`; `comment add <away card> hi` → `CardNotFoundError`; `comment delete
  k-foreign` → `CommentNotFoundError`, `no comment with id k-foreign in this project; it belongs to project away (<id>)`;
  `show <away issue>`'s `comments` is `[]`; `show <away card>`'s `comments` ids are `["k-foreign"]`.
- leak guard (`brd:test_cli_leak_guard.py:148,181`): from the root and from `sub/deeper` of `home`, in JSON and
  `--pretty`, `comment list <home card>` exits 0 and its output names nothing of `away`; `comment list <away card>`
  → `CardNotFoundError`.
- cascade: `delete <card>` then `comment delete <its comment id>` → `CommentNotFoundError`; `forget` of `away`
  removes its comments (by SQL count) while `home`'s card still shows its one comment (`brd:test_cli.py:1290-1336`,
  comment part).
- outside every project: `comment add X hi`, `comment list X`, `comment delete X` exit 1, `ProjectNotFoundError`.
- `--pretty` (`brd:test_pretty.py:4-14,44-48`, without link rendering): `comment add <card> hi --author me`; `comment
  list <card> --human` second line is `  hi`, first starts `me · ` and matches `me · \d{4}-\d\d-\d\d \d\d:\d\d`;
  `show <card> --human` contains `── comments ──` then `me · ...` and `  hi`; `comment list` of a card with none
  `--pretty` prints one empty line; `comment add ... --pretty` prints the Python text of the comment dict on one line;
  a refusal prints `Error (EmptyCommentError): comment body is empty`, exit 1.
- usage: `comment add` without arguments exits 2.

### Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all clean with this change alone.

## Error paths

| Condition | Required behaviour |
|---|---|
| any `comment` command outside every registered root | `ProjectNotFoundError`, at-or-above message, exit 1, nothing written (checked first; stdin for `-` already read) |
| `comment add` with no `--author` and no author in settings | `NoAuthorError`, `no comment author; pass --author or set $UNLIT_AUTHOR`, exit 1, before the entity checks |
| `comment add`/`list` X, X no entity (unknown, prefix, `""`, a comment id) | `EntityNotFoundError`, `no entity with id X`, exit 1 |
| X another project's card / issue / document | `CardNotFoundError` / `IssueNotFoundError` / `DocumentNotFoundError`, `no {kind} with id X in this project; it belongs to project N (ID)`, exit 1, nothing written — before capability and body |
| `comment add` on an own document | `NotCommentableError`, `documents can't be commented on`, exit 1 |
| `comment add` with a body that strips to nothing (incl. empty stdin) | `EmptyCommentError`, `comment body is empty`, exit 1 |
| `comment delete` K, K no comment | `CommentNotFoundError`, `no comment with id K`, exit 1 |
| K on another project's entity | `CommentNotFoundError`, `no comment with id K in this project; it belongs to project N (ID)`, exit 1, nothing deleted |
| missing arguments, an unknown option | Typer usage error, exit 2, no envelope |
| a write fails in the store (the entity deleted between check and write) | the exception propagates uncaught; one statement, nothing partial (02.4.1 l. 453) |

## Decisions recorded

- **No author (call).** `brd` calls `getpass.getuser()`, which raises `OSError` when no login name is found: a
  traceback, not an envelope. Here the login name comes from the environment only (`LOGNAME`, `USER`, `LNAME`,
  `USERNAME`, `getpass`'s order), so `from_env` keeps its "env and nothing else" contract; `getpass`'s last resort, the
  password database, is dropped. When no name is found `comment add` without `--author` answers an envelope,
  `NoAuthorError`, exit 1. This is a type `brd` does not have, for a case where `brd` has no answer.
- **The `--author` help names `$UNLIT_AUTHOR`** (`Author name (default: $UNLIT_AUTHOR, then $BRD_AUTHOR, then the OS
  user).`), because the order gained it (design l. 117-119); `brd`'s text names `$BRD_AUTHOR` only.
- **The author is checked after the project and before the entity**, as `brd`'s argument evaluation order gives.
- **`list` has no capability check** and **the entity's `updated_at` is not touched** by add or delete: ported as is.
- **Comments in every detail**, not only `show`, as `brd`'s `card_detail`/`issue_detail`.
- **Check and write are not one transaction**, as in `brd` and 02.4.1 l. 467-468.

## Not ported, with the reason

- `brd:test_comments.py:44-50` (links in comments become refs, gone on delete): story 5 (design l. 148-149).
- `refs.reindex` after add and delete (`brd:comments.py:52,80`): story 5.
- `[[link]]` rendering of comment bodies in `--pretty` (`brd:pretty.py:53`, `brd:test_pretty.py:7,13`): story 5; bodies
  print raw.
- `brd:test_cli_leak_guard.py` seeding through `doc add` and `ref add`: story 5; the guard rows for `comment list` are
  ported with SQL-seeded or command-made data.

## Out of scope

- Documents and `doc` commands, tags, `ref`, links and their reindexing (story 5); export/import of comments (story 6).
- Any change to card or issue commands other than their `comments` field and the `show` text section; to `projects`
  commands, `profile`, `terminal.py`, `main.py`, migrations, the schema, the profile, `tests/architecture/test_rules.py`,
  CI; `uv tool install`, `~/.local`, the `brd` repository.

## For the planner

One task is the natural size, because `CardDetail`/`IssueDetail` gaining `comments` and the services' constructors
change together with the controller and `build_app`. If split, each part must pass the gates alone: (1) `Comment`, the
port (`add`, `on`), adapter, fake, `CommentService.add`/`list_comments`, `comments` in the details, settings `author`, the controller
methods and the `comment add`/`comment list` commands with their tables, adapter, rendering and acceptance tests; (2)
`comment delete` (with the port's `get` and `delete`) with its table and tests, plus the `show --pretty` section. Every new `Result` variant has its table
row in the same task (`scenario-coverage`); every new name a test reaches in the same task (`dead-code`). Lines up to
140; no `#` comments; `xarch where` before each new file.

---

# 02.4.3 board: comments — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add `unlit comment add ID BODY [--author NAME]`, `unlit comment list ID` and `unlit comment delete COMMENT_ID`, in JSON and as `--pretty`/`--human` text, exactly as `brd` does. Every card and issue detail carries the entity's comments, oldest first, and `show --pretty` prints them in a `── comments ──` section.

**Architecture:** The domain gains a `Comment` value, and `CardDetail`/`IssueDetail` gain `comments` as their last field. A new port `CommentRepo` (`add`, `on`, `get`, `delete`) has a SQLite adapter `DbCommentRepo` and an in-memory `FakeCommentRepo`. A new `CommentService` runs the three use cases, finding the commented entity in `CardRepo.graph()`. `CardService` and `IssueService` each take the `CommentRepo` and fill `comments` in `_detail`. `BoardController` gains `add_comment`/`list_comments`/`delete_comment`. A new Typer group `unlit/cli/commands/comments.py` is registered as `comment`. `Settings` gains `author`, read once from the environment, and `build_app` passes it to the service.

**Tech Stack:** Python 3.13, Typer, SQLite (`unlit.platform.sql.client.SqliteClient`), pytest, ruff, `xarch` (architecture checker).

**Spec:** `docs/superpowers/specs/02-4-3-board-comments-f7762cc1.md` (prepended above).

## Global Constraints

- Gates, all clean after **every** task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Run `uv run xarch where <path>` before creating each new file. The new files are listed in the file map. The planner already ran it: the port is `application/ports/`, the adapter test is unit tier, the use-case tests are integration tier, `tests/cli/commands/test_comments.py` is rendering tier, `tests/acceptance/test_comments.py` is acceptance tier, and the fake lives in `tests/fakes/`.
- Where a step creates a file or edits an import list, run `uv run ruff check --fix` to settle the order of the names before the gates.
- No `#` comments in `unlit/` or `tests/`. Docstrings state a contract only. No new runtime dependency. Lines are at most 140 characters (`ruff.toml`).
- No change to `unlit/cli/terminal.py`, `unlit/bootstrap/main.py`, migrations, the schema, the profile (`architecture/unlit/unlit.yaml`), or `tests/architecture/test_rules.py`. No loosening, no baseline.
- Ids are full uuid4 strings matched exactly. No prefix matching.
- `brd`'s error class names (`ProjectNotFoundError`, `NoAuthorError`, `EntityNotFoundError`, `CardNotFoundError`, `IssueNotFoundError`, `DocumentNotFoundError`, `NotCommentableError`, `EmptyCommentError`, `CommentNotFoundError`) appear only in `cli/`. `cli/` imports `contract/`, never `domain/`.
- Exact messages:
  - `no registered project at or above {start}; run `unlit init` there`
  - `no comment author; pass --author or set $UNLIT_AUTHOR`
  - `no entity with id {ID}`
  - `no {kind} with id {ID} in this project; it belongs to project {owner.name} ({owner.id})` (`kind` is `card`, `issue`, `document` or `comment`)
  - `documents can't be commented on` (generally `f"{kind}s can't be commented on"`)
  - `comment body is empty`
  - `no comment with id {ID}`
- Check order for `comment add`: stdin read (when `BODY` is exactly `-`) → current project → author → entity exists → entity owned → kind commentable → body not blank. For `comment list`: current project → entity exists → entity owned (no capability check). For `comment delete`: current project → comment exists → its entity owned. All checks run before any write.
- The comment object's keys, in exactly this order: `id, entity_id, author, body, created_at`. `body` is stored and answered verbatim: no strip, a trailing newline kept.
- Comment ordering: `created_at` ascending, then insertion order (`ORDER BY created_at, rowid`).
- `comment add` and `comment delete` never change the entity's `updated_at`.
- Card detail and issue detail key order is unchanged; only the `comments` value changes from `[]` to the comment objects. `tree` nodes have no `comments` key.
- Help texts, verbatim. Group: `Comment on cards and issues.`, with `no_args_is_help=True`, and the commands listed `add`, `list`, `delete`. `add`: docstring `Add a comment.`; `ENTITY_ID` help `Card or issue id.`; `BODY` help `Comment text; "-" reads it from stdin.`; `--author` help `Author name (default: $UNLIT_AUTHOR, then $BRD_AUTHOR, then the OS user).`. `list`: docstring `List comments, oldest first.`; `ENTITY_ID` help `Card or issue id.`. `delete`: docstring `Delete a comment.`; `COMMENT_ID` help `Comment id.`. Every command has `--pretty/--human` with help `Human-readable output.`.
- `--pretty` text. For `comment add` and `comment delete`: `str()` of the comment dict, on one line. For `comment list`: per comment the line `f"{author} · {created_at[:16].replace('T', ' ')}"` (U+00B7), then each line of `body.splitlines()` prefixed by two spaces; with no comments, one empty line. Refusals print `Error ({type}): {message}` and exit 1.
- Author default (in `Settings.from_env`): the first non-empty of `UNLIT_AUTHOR`, `BRD_AUTHOR`, `LOGNAME`, `USER`, `LNAME`, `USERNAME`; `None` when none is set.
- A test table uses `pytest.mark.parametrize("given, when, then", [pytest.param(..., id="...")])`, with literal ids, `brd` origins in the ids, and no branches in a test body.
- A test file never imports another test file's test-only names or a `_`-prefixed name.
- In a use-case table, each row's `then` is written as a `Result` variant call (`Commented(...)`, `Blank()`), never as a call to a helper that returns one: `xarch`'s `scenario-coverage` rule rejects the helper.
- Do not push, do not run `uv tool install`, do not touch `~/.local`. Never use `pkill`/`killall`; stop a stuck run with `timeout`.

## Review Focus

1. **A `BODY` that only looks like `-`** (` -`, or `--` passed after the end-of-options marker) must be the comment text itself, and standard input must not be read. Pinned by rendering rows in Task 1 (`test_add_sends_the_resolved_working_directory_and_what_was_given`).
2. **`comment add` run from a subfolder of the project** must find the deepest registered project at or above the folder and comment there. Pinned by an acceptance test in Task 1.
3. **A body ending in a newline** (the usual case with `-` and a heredoc) must print in `--pretty` with no trailing indented empty line, because `splitlines` drops the final empty line. Pinned by a rendering row in Task 1.
4. **A non-ASCII body** must be escaped in JSON (as every other text of the board) and printed as it is in `--pretty`. Pinned by a rendering test in Task 1.
5. **Deleting a parent card with `--cascade`, or deleting an issue,** must take the comments of every deleted entity with it, so a later `comment delete` of one of those comments answers `CommentNotFoundError`. Pinned by acceptance tests in Task 2.

---

## File map

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/board/domain/published.py` | 1 | `Comment`; `CardDetail.comments`, `IssueDetail.comments` |
| `unlit/modules/board/domain/errors.py` | 1, 2 | `NoAuthor`, `EntityNotFound`, `EntityInOtherProject`, `NotCommentable`, `EmptyComment` (1); `CommentNotFound`, `CommentInOtherProject` (2) |
| `unlit/modules/board/application/ports/comment_repo.py` (new) | 1, 2 | `CommentRepo`: `add`, `on` (1); `get`, `delete` (2) |
| `unlit/modules/board/adapters/db_comment_repo.py` (new) | 1, 2 | `DbCommentRepo`: `add`, `on` (1); `get`, `delete` (2) |
| `tests/fakes/fake_comment_repo.py` (new) | 1, 2 | `FakeCommentRepo`: `add`, `on` (1); `get`, `delete` (2) |
| `unlit/modules/board/application/services/comment_service.py` (new) | 1, 2 | `add`, `list_comments`, `_owned` (1); `delete` (2) |
| `unlit/modules/board/application/services/card_service.py` | 1 | takes `comments: CommentRepo`; `_detail` fills `comments` |
| `unlit/modules/board/application/services/issue_service.py` | 1 | takes `comments: CommentRepo`; `_detail` fills `comments` |
| `unlit/modules/board/contract/commands.py` | 1, 2 | `AddComment`, `ListComments` (1); `DeleteComment` (2) |
| `unlit/modules/board/contract/results.py` | 1, 2 | `Commented`, `Thread`, `Anonymous`, `Nowhere`, `Alien`, `Mute`, `Blank`, the two unions (1); `Erased`, `Unheard`, `Overseas`, `DeleteCommentResult` (2) |
| `unlit/modules/board/contract/__init__.py` | 1, 2 | exports |
| `unlit/modules/board/application/controller.py` | 1, 2 | third parameter `comments`; `add_comment`, `list_comments` (1); `delete_comment` (2) |
| `unlit/bootstrap/settings.py` | 1 | `author` |
| `unlit/bootstrap/app.py` | 1 | wiring, `comment` group |
| `unlit/cli/commands/board.py` | 1, 2 | `comment_dict`, `comment_lines`, details use them (1); `── comments ──` in `show --pretty` (2) |
| `unlit/cli/commands/comments.py` (new) | 1, 2 | `add`, `list` (1); `delete` (2) |
| `tests/modules/board/builders.py` | 1 | `M1_ID`, `M2_ID`, `MA_ID`, `DA_ID`, `a_comment`, `comments=` on `a_detail`/`an_issue_detail` |
| `tests/modules/board/application/helpers.py` | 1 | `comments=`, `author=`, one `FakeCommentRepo` |
| `tests/modules/board/domain/test_published.py` | 1 | field order of `Comment`, the details |
| `tests/modules/board/adapters/test_db_comment_repo.py` (new) | 1, 2 | the SQL on a real file |
| `tests/modules/board/application/test_add_comment.py` (new) | 1 | `AddCommentResult` table and plain tests |
| `tests/modules/board/application/test_list_comments.py` (new) | 1 | `ListCommentsResult` table |
| `tests/modules/board/application/test_show_card.py` | 1 | comment rows |
| `tests/modules/board/application/test_delete_comment.py` (new) | 2 | `DeleteCommentResult` table and plain tests |
| `tests/cli/conftest.py` | 1 | registers `comment` |
| `tests/cli/commands/test_comments.py` (new) | 1, 2 | rendering |
| `tests/cli/commands/test_board.py` | 1, 2 | card detail JSON with comments (1); `show --pretty` section (2) |
| `tests/cli/commands/test_issues.py` | 1 | issue detail JSON with comments |
| `tests/acceptance/test_settings.py` | 1 | the author table |
| `tests/acceptance/test_comments.py` (new) | 1, 2 | end to end |

---

## Task 1: `unlit comment add`, `unlit comment list`, and comments in every detail

**Files:**
- Modify: `unlit/modules/board/domain/published.py`
- Modify: `unlit/modules/board/domain/errors.py`
- Create: `unlit/modules/board/application/ports/comment_repo.py`
- Create: `unlit/modules/board/adapters/db_comment_repo.py`
- Create: `tests/fakes/fake_comment_repo.py`
- Create: `unlit/modules/board/application/services/comment_service.py`
- Modify: `unlit/modules/board/application/services/card_service.py:33-39,165-167`
- Modify: `unlit/modules/board/application/services/issue_service.py:15-21,91-92`
- Modify: `unlit/modules/board/contract/commands.py`, `results.py`, `__init__.py`
- Modify: `unlit/modules/board/application/controller.py:1-2,88-91`
- Modify: `unlit/bootstrap/settings.py`
- Modify: `unlit/bootstrap/app.py`
- Modify: `unlit/cli/commands/board.py`
- Create: `unlit/cli/commands/comments.py`
- Test: `tests/modules/board/domain/test_published.py`, `tests/modules/board/builders.py`, `tests/modules/board/application/helpers.py`
- Test: `tests/modules/board/adapters/test_db_comment_repo.py`, `tests/modules/board/application/test_add_comment.py`, `tests/modules/board/application/test_list_comments.py`, `tests/modules/board/application/test_show_card.py`
- Test: `tests/cli/conftest.py`, `tests/cli/commands/test_comments.py`, `tests/cli/commands/test_board.py`, `tests/cli/commands/test_issues.py`
- Test: `tests/acceptance/test_settings.py`, `tests/acceptance/test_comments.py`

**Interfaces:**
- Consumes: `CardRepo.graph() -> Mapping[str, Node]` (`Node.kind`, `Node.owner`), `CardRepo.owner(entity_id) -> Owner | None`, `required_project(start: str, found: Owner | None) -> Owner`, `Clock.now() -> datetime`, `IdSource.new() -> UUID`, `refuse(type, message, *, pretty) -> NoReturn`, `render(data, *, pretty) -> None`, `outside(start, *, pretty=False) -> NoReturn` (in `unlit/cli/commands/board.py`), `board_controller(ctx) -> BoardController`.
- Produces:
  - `Comment(id: str, entity_id: str, author: str, body: str, created_at: str)` (frozen), exported from `unlit.modules.board.contract`.
  - `CardDetail.comments: tuple[Comment, ...] = ()` and `IssueDetail.comments: tuple[Comment, ...] = ()`, both the last field.
  - `CommentRepo.add(comment: Comment) -> None` and `CommentRepo.on(entity_id: str) -> tuple[Comment, ...]`.
  - `DbCommentRepo(client: SqliteClient)` and `FakeCommentRepo(comments: Iterable[Comment] = ())`.
  - `CommentService(comments: CommentRepo, cards: CardRepo, current: CurrentProject, clock: Clock, ids: IdSource, author: str | None)` with `add(cwd: Path, entity_id: str, body: str, author: str | None) -> Comment`, `list_comments(cwd: Path, entity_id: str) -> tuple[Comment, ...]`, and the private `_owned(project: Owner, entity_id: str) -> Node`.
  - `CardService(repo, current, clock, ids, issues, comments: CommentRepo)` and `IssueService(issues, cards, current, clock, ids, comments: CommentRepo)`: the new parameter is the last.
  - `BoardController(service: CardService, issues: IssueService, comments: CommentService)`, with `add_comment(cmd: AddComment) -> AddCommentResult` and `list_comments(cmd: ListComments) -> ListCommentsResult`.
  - Contract: `AddComment(cwd, entity_id, body, author)`, `ListComments(cwd, entity_id)`, `Commented(comment)`, `Thread(comments)`, `Anonymous()`, `Nowhere(entity_id)`, `Alien(entity_id, kind, owner)`, `Mute(kind)`, `Blank()`, `AddCommentResult`, `ListCommentsResult`.
  - Domain errors: `NoAuthor()`, `EntityNotFound(entity_id)`, `EntityInOtherProject(entity_id, kind, owner)`, `NotCommentable(kind)`, `EmptyComment()`.
  - `Settings(data_dir: Path, author: str | None)`.
  - In `unlit/cli/commands/board.py`: `comment_dict(comment: Comment) -> dict[str, object]` and `comment_lines(comments: Sequence[Comment]) -> list[str]`.
  - In `unlit/cli/commands/comments.py`: `app` (a `typer.Typer`) and the private `_elsewhere(what: str, item_id: str, owner: Owner) -> str`.
  - Test builders: `M1_ID`, `M2_ID`, `MA_ID`, `DA_ID`, `a_comment(...)`, `a_detail(..., comments=())`, `an_issue_detail(..., comments=())`, `controller(..., comments=(), author="alice")`.

### Step 1.1: Domain — failing tests

- [ ] In `tests/modules/board/domain/test_published.py`, change the import line to:

```python
from unlit.modules.board.domain.published import BlockedCard, Blocker, Card, CardDetail, CardTree, Comment, Issue, IssueDetail, Owner
```

  Replace `test_a_card_detail_is_the_card_its_children_its_owner_its_derived_status_and_its_blockers` and `test_an_issue_detail_is_the_issue_its_owner_and_the_cards_it_blocks` with these, and add the comment test at the end:

```python
def test_a_card_detail_is_the_card_its_children_its_owner_its_derived_status_its_blockers_and_its_comments():
    assert [field.name for field in fields(CardDetail)] == ["card", "children", "owner", "status", "blockers", "comments"]


def test_an_issue_detail_is_the_issue_its_owner_the_cards_it_blocks_and_its_comments():
    assert [field.name for field in fields(IssueDetail)] == ["issue", "owner", "blocks", "comments"]


def test_a_comment_opens_its_object_with_its_fields_in_this_order():
    assert [field.name for field in fields(Comment)] == ["id", "entity_id", "author", "body", "created_at"]


def test_a_detail_built_without_comments_has_none():
    card = Card("c", "t", None, "todo", None, "s", "s")
    issue = Issue("i", "t", None, "open", None, "s", "s")
    owner = Owner("p", "n")
    assert (CardDetail(card, (), owner, "todo", ()).comments, IssueDetail(issue, owner, ()).comments) == ((), ())
```

### Step 1.2: Run them to see them fail

- [ ] Run: `uv run pytest tests/modules/board/domain/test_published.py -q`
  Expected: collection error, `ImportError: cannot import name 'Comment'`.

### Step 1.3: Domain — implement

- [ ] In `unlit/modules/board/domain/published.py`, insert this class directly **before** `class CardDetail`:

```python
@dataclass(frozen=True)
class Comment:
    """A comment on a card or an issue: its fields, in this order, open the comment object the commands show. `body` is
    the text exactly as given; `created_at` is an ISO timestamp."""

    id: str
    entity_id: str
    author: str
    body: str
    created_at: str
```

- [ ] Replace `CardDetail` with:

```python
@dataclass(frozen=True)
class CardDetail:
    """What the card commands answer: the card as stored, the ids of its children oldest first, the project that owns
    it, its derived status (a stored `todo` reads `blocked` while held back), its blockers, ascending by id, and its
    comments, oldest first."""

    card: Card
    children: tuple[str, ...]
    owner: Owner
    status: str
    blockers: tuple[Blocker, ...]
    comments: tuple[Comment, ...] = ()
```

- [ ] Replace `IssueDetail` with:

```python
@dataclass(frozen=True)
class IssueDetail:
    """What the issue commands answer: the issue as stored, the project that owns it, the cards it blocks, ascending by
    card id, and its comments, oldest first."""

    issue: Issue
    owner: Owner
    blocks: tuple[BlockedCard, ...]
    comments: tuple[Comment, ...] = ()
```

- [ ] Append to `unlit/modules/board/domain/errors.py`:

```python
class NoAuthor(Exception):
    def __init__(self) -> None:
        super().__init__()


class EntityNotFound(Exception):
    def __init__(self, entity_id: str) -> None:
        super().__init__(entity_id)
        self.entity_id = entity_id


class EntityInOtherProject(Exception):
    def __init__(self, entity_id: str, kind: str, owner: Owner) -> None:
        super().__init__(entity_id, kind, owner)
        self.entity_id = entity_id
        self.kind = kind
        self.owner = owner


class NotCommentable(Exception):
    def __init__(self, kind: str) -> None:
        super().__init__(kind)
        self.kind = kind


class EmptyComment(Exception):
    def __init__(self) -> None:
        super().__init__()
```

### Step 1.4: Run them to see them pass

- [ ] Run: `uv run pytest tests/modules/board/domain/test_published.py -q`
  Expected: all pass.

### Step 1.5: Adapter — failing tests

- [ ] Create `tests/modules/board/adapters/test_db_comment_repo.py`:

```python
import sqlite3
from pathlib import Path

import pytest

from unlit.modules.board.adapters.db_card_repo import DbCardRepo
from unlit.modules.board.adapters.db_comment_repo import DbCommentRepo
from unlit.modules.board.adapters.db_issue_repo import DbIssueRepo
from unlit.modules.board.domain.published import Card, Comment, Issue, Owner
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
UNKNOWN = "0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d"
OLD = "2026-01-02T03:04:05.000006+00:00"
LATER = "2026-02-03T04:05:06.000007+00:00"
CARD = Card(id="c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1", title="Work", description=None, status="todo", parent_id=None,
            created_at=OLD, updated_at=OLD)
OTHER = Card(id="c2c2c2c2-c2c2-4c2c-8c2c-c2c2c2c2c2c2", title="Other", description=None, status="todo", parent_id=None,
             created_at=OLD, updated_at=OLD)
ISSUE = Issue(id="91919191-9191-4919-8919-919191919191", title="Q", body=None, status="open", close_reason=None, created_at=OLD,
              updated_at=OLD)
M1_ID = "e7e7e7e7-e7e7-4e7e-8e7e-e7e7e7e7e7e7"
M2_ID = "e8e8e8e8-e8e8-4e8e-8e8e-e8e8e8e8e8e8"
M3_ID = "e9e9e9e9-e9e9-4e9e-8e9e-e9e9e9e9e9e9"


def _comment(id: str = M1_ID, entity_id: str = CARD.id, body: str = "b", created_at: str = OLD) -> Comment:
    return Comment(id=id, entity_id=entity_id, author="bob", body=body, created_at=created_at)


def _plain(path: Path, sql: str, *parameters: object) -> list[tuple]:
    connection = sqlite3.connect(path)
    try:
        return connection.execute(sql, parameters).fetchall()
    finally:
        connection.close()


@pytest.fixture
def path(tmp_path: Path) -> Path:
    return tmp_path / "unlit.db"


@pytest.fixture
def client(path: Path) -> SqliteClient:
    client = SqliteClient(path, (Migration(1, (*PROJECTS, *ENTITIES, *CARDS, *ISSUES, *DOCUMENTS, *BLOCKED_BY, *REFS, *COMMENTS,
                                               *TAGS)),))
    with client.connect() as connection:
        connection.execute(
            "INSERT INTO projects (id, name, root_path, created_at) VALUES (?, ?, '/r/home', '2026-01-02T03:04:05+00:00')",
            (HOME.id, HOME.name),
        )
        connection.commit()
    return client


@pytest.fixture
def cards(client: SqliteClient) -> DbCardRepo:
    repo = DbCardRepo(client)
    repo.add(HOME.id, CARD)
    repo.add(HOME.id, OTHER)
    return repo


@pytest.fixture
def issues(client: SqliteClient, cards: DbCardRepo) -> DbIssueRepo:
    repo = DbIssueRepo(client)
    repo.open(HOME.id, ISSUE)
    return repo


@pytest.fixture
def repo(client: SqliteClient, cards: DbCardRepo, issues: DbIssueRepo) -> DbCommentRepo:
    return DbCommentRepo(client)


def test_add_writes_one_row_read_back_verbatim_by_a_plain_connection_and_by_on(repo: DbCommentRepo, path: Path):
    comment = _comment(body="line one\nline two  \n")
    repo.add(comment)
    row = _plain(path, "SELECT id, entity_id, author, body, created_at FROM comments")
    assert (row, repo.on(CARD.id)) == ([(M1_ID, CARD.id, "bob", "line one\nline two  \n", OLD)], (comment,))


def test_on_answers_oldest_first_then_in_the_order_stored_not_by_id(repo: DbCommentRepo):
    late, first, second = _comment(M1_ID, created_at=LATER), _comment(M3_ID), _comment(M2_ID)
    for comment in (late, first, second):
        repo.add(comment)
    assert repo.on(CARD.id) == (first, second, late)


def test_on_of_an_entity_with_none_or_of_an_unknown_id_is_empty(repo: DbCommentRepo):
    repo.add(_comment())
    assert (repo.on(OTHER.id), repo.on(UNKNOWN)) == ((), ())


def test_on_answers_only_that_entitys_comments(repo: DbCommentRepo):
    on_card, on_issue = _comment(M1_ID), _comment(M2_ID, entity_id=ISSUE.id)
    repo.add(on_card)
    repo.add(on_issue)
    assert (repo.on(CARD.id), repo.on(ISSUE.id)) == ((on_card,), (on_issue,))


def test_add_on_an_id_that_is_no_entity_raises_and_stores_nothing(repo: DbCommentRepo, path: Path):
    with pytest.raises(sqlite3.IntegrityError):
        repo.add(_comment(entity_id=UNKNOWN))
    assert _plain(path, "SELECT id FROM comments") == []


def test_deleting_a_card_deletes_its_comments(repo: DbCommentRepo, cards: DbCardRepo, path: Path):
    repo.add(_comment(M1_ID))
    repo.add(_comment(M2_ID, entity_id=OTHER.id))
    cards.delete((CARD.id,))
    assert (repo.on(CARD.id), _plain(path, "SELECT id FROM comments")) == ((), [(M2_ID,)])


def test_deleting_an_issue_deletes_its_comments(repo: DbCommentRepo, issues: DbIssueRepo, path: Path):
    repo.add(_comment(M1_ID, entity_id=ISSUE.id))
    issues.delete(ISSUE.id)
    assert (repo.on(ISSUE.id), _plain(path, "SELECT id FROM comments")) == ((), [])
```

### Step 1.6: Run them to see them fail

- [ ] Run: `uv run pytest tests/modules/board/adapters/test_db_comment_repo.py -q`
  Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.board.adapters.db_comment_repo'`.

### Step 1.7: Port and adapter — implement

- [ ] Run `uv run xarch where unlit/modules/board/application/ports/comment_repo.py`, then create it:

```python
from typing import Protocol

from unlit.modules.board.domain.published import Comment


class CommentRepo(Protocol):
    def add(self, comment: Comment) -> None:
        """Store `comment`, in one atomic step; an `entity_id` that is no entity is refused: nothing is stored and it
        raises."""
        ...

    def on(self, entity_id: str) -> tuple[Comment, ...]:
        """The comments of the entity whose id is exactly `entity_id`, `created_at` ascending, then in the order they
        were stored; `()` when there are none or the id is unknown. Reads only."""
        ...
```

- [ ] Run `uv run xarch where unlit/modules/board/adapters/db_comment_repo.py`, then create it:

```python
from unlit.modules.board.domain.published import Comment
from unlit.platform.sql.client import SqliteClient

_COLUMNS = "id, entity_id, author, body, created_at"


class DbCommentRepo:
    def __init__(self, client: SqliteClient) -> None:
        self._client = client

    def add(self, comment: Comment) -> None:
        with self._client.connect() as connection:
            try:
                connection.execute(
                    f"INSERT INTO comments ({_COLUMNS}) VALUES (?, ?, ?, ?, ?)",
                    (comment.id, comment.entity_id, comment.author, comment.body, comment.created_at),
                )
                connection.commit()
            except BaseException:
                connection.rollback()
                raise

    def on(self, entity_id: str) -> tuple[Comment, ...]:
        with self._client.connect() as connection:
            rows = connection.execute(
                f"SELECT {_COLUMNS} FROM comments WHERE entity_id = ? ORDER BY created_at, rowid", (entity_id,)
            ).fetchall()
        return tuple(_comment(row) for row in rows)


def _comment(row) -> Comment:
    return Comment(id=row["id"], entity_id=row["entity_id"], author=row["author"], body=row["body"], created_at=row["created_at"])
```

### Step 1.8: Run them to see them pass

- [ ] Run: `uv run pytest tests/modules/board/adapters/test_db_comment_repo.py -q`
  Expected: all pass. The two cascade tests pass because `SqliteClient.connect()` turns foreign keys on, and `comments.entity_id` is `ON DELETE CASCADE`.

### Step 1.9: Fake, builders and helpers

- [ ] Run `uv run xarch where tests/fakes/fake_comment_repo.py`, then create it:

```python
from collections.abc import Iterable

from unlit.modules.board.domain.published import Comment


class FakeCommentRepo:
    def __init__(self, comments: Iterable[Comment] = ()) -> None:
        self._comments: list[Comment] = list(comments)

    def add(self, comment: Comment) -> None:
        self._comments.append(comment)

    def on(self, entity_id: str) -> tuple[Comment, ...]:
        return tuple(sorted((comment for comment in self._comments if comment.entity_id == entity_id),
                            key=lambda comment: comment.created_at))
```

- [ ] In `tests/modules/board/builders.py`:
  - change the published import to `from unlit.modules.board.domain.published import BlockedCard, Blocker, Card, CardDetail, Comment, Issue, IssueDetail, Owner`;
  - after the line `IA_ID = ...`, add:

```python
DA_ID = "dadadada-dada-4ada-8ada-dadadadadada"
M1_ID = "e7e7e7e7-e7e7-4e7e-8e7e-e7e7e7e7e7e7"
M2_ID = "e8e8e8e8-e8e8-4e8e-8e8e-e8e8e8e8e8e8"
MA_ID = "eaeaeaea-eaea-4eae-8eae-eaeaeaeaeaea"
```

  - replace `a_detail` and `an_issue_detail` with:

```python
def a_detail(card: Card, children: tuple[str, ...] = (), owner: Owner = HOME, status: str | None = None,
             blockers: tuple[Blocker, ...] = (), comments: tuple[Comment, ...] = ()) -> CardDetail:
    return CardDetail(card=card, children=children, owner=owner, status=card.status if status is None else status,
                      blockers=blockers, comments=comments)
```

```python
def an_issue_detail(issue: Issue, owner: Owner = HOME, blocks: tuple[BlockedCard, ...] = (),
                    comments: tuple[Comment, ...] = ()) -> IssueDetail:
    return IssueDetail(issue=issue, owner=owner, blocks=blocks, comments=comments)
```

  - append:

```python
def a_comment(id: str = M1_ID, entity_id: str = C1_ID, author: str = "bob", body: str = "b", created_at: str = OLD) -> Comment:
    return Comment(id=id, entity_id=entity_id, author=author, body=body, created_at=created_at)
```

- [ ] Replace `tests/modules/board/application/helpers.py` with:

```python
from collections.abc import Iterable
from datetime import datetime
from uuid import UUID

from tests.fakes.fake_card_repo import FakeCardRepo
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_comment_repo import FakeCommentRepo
from tests.fakes.fake_current_project import FakeCurrentProject
from tests.fakes.fake_id_source import FakeIdSource
from tests.fakes.fake_issue_repo import FakeIssueRepo
from tests.modules.board.builders import AN_ID, AWAY, HOME, NOW
from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.application.services.card_service import CardService
from unlit.modules.board.application.services.comment_service import CommentService
from unlit.modules.board.application.services.issue_service import IssueService
from unlit.modules.board.domain.published import Card, Comment, Issue, Owner


def controller(
    owners: Iterable[Owner] = (HOME, AWAY),
    cards: Iterable[tuple[str, Card]] = (),
    current: Owner | None = HOME,
    now: datetime = NOW,
    ids: tuple[UUID, ...] = (AN_ID,),
    edges: Iterable[tuple[str, str]] = (),
    others: Iterable[tuple[str, str, str, str, str | None]] = (),
    issues: Iterable[tuple[str, Issue]] = (),
    comments: Iterable[Comment] = (),
    author: str | None = "alice",
) -> BoardController:
    repo = FakeCardRepo(owners, cards, edges, others)
    project, clock, source = FakeCurrentProject(current), FakeClock(now), FakeIdSource(*ids)
    notes = FakeCommentRepo(comments)
    issue_service = IssueService(FakeIssueRepo(repo, issues), repo, project, clock, source, notes)
    comment_service = CommentService(notes, repo, project, clock, source, author)
    return BoardController(CardService(repo, project, clock, source, issue_service, notes), issue_service, comment_service)
```

### Step 1.10: Use case — failing tables and plain tests

- [ ] Run `uv run xarch where tests/modules/board/application/test_add_comment.py`, then create it:

```python
"""Use case: add a comment to a card or an issue of the current project."""
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import (
    AN_ID,
    AWAY,
    C1_ID,
    C2_ID,
    D1_ID,
    DA_ID,
    F1_ID,
    HOME,
    I1_ID,
    IA_ID,
    LATER,
    M1_ID,
    NOW,
    UNKNOWN,
    a_card,
    a_comment,
    a_detail,
    an_issue_value,
)
from unlit.modules.board.contract import (
    AddComment,
    Alien,
    Anonymous,
    BlockCard,
    Blank,
    CloseIssue,
    Comment,
    Commented,
    ListCards,
    ListComments,
    ListIssues,
    Mute,
    NextCards,
    Nowhere,
    Outside,
    ShowCard,
    Shown,
    Thread,
    UnblockCard,
    UpdateCard,
    UpdateIssue,
)

HERE = Path("/r/home")
STAMP = NOW.isoformat()
NEW = str(AN_ID)
C1 = a_card(id=C1_ID, title="Work")
C2 = a_card(id=C2_ID, title="Other", created_at=LATER)
F1 = a_card(id=F1_ID, title="Far")
I1 = an_issue_value(id=I1_ID, title="Mine")
IA = an_issue_value(id=IA_ID, title="Theirs")
D1 = (HOME.id, D1_ID, "document", "Notes", None)
DA = (AWAY.id, DA_ID, "document", "Far notes", None)
MINE = {"cards": ((HOME.id, C1),)}
MADE = Comment(id=NEW, entity_id=C1_ID, author="bob", body="one", created_at=STAMP)


def _made(entity_id: str, body: str, author: str) -> Comment:
    return Comment(id=NEW, entity_id=entity_id, author=author, body=body, created_at=STAMP)


@pytest.mark.parametrize("given, when, then", [
    pytest.param(MINE, AddComment(HERE, C1_ID, "one", "bob"), Commented(_made(C1_ID, "one", "bob")),
                 id="on a card, a new id, stamped now (brd test_comments.py:15)"),
    pytest.param({"issues": ((HOME.id, I1),)}, AddComment(HERE, I1_ID, "on issue", "claude"), Commented(_made(I1_ID, "on issue", "claude")),
                 id="on an issue (brd test_cli_issues.py:41)"),
    pytest.param(MINE, AddComment(HERE, C1_ID, "x", None), Commented(_made(C1_ID, "x", "alice")),
                 id="the default author when none is given (brd test_comments.py:65)"),
    pytest.param(MINE, AddComment(HERE, C1_ID, "x", ""), Commented(_made(C1_ID, "x", "alice")),
                 id="an empty author falls through to the default"),
    pytest.param(MINE, AddComment(HERE, C1_ID, "long\ntext\n", "bob"), Commented(_made(C1_ID, "long\ntext\n", "bob")),
                 id="the body is kept verbatim (brd test_cli_social.py:30)"),
    pytest.param({**MINE, "current": None}, AddComment(Path("/elsewhere"), C1_ID, "x", "bob"), Outside("/elsewhere"),
                 id="outside every project"),
    pytest.param({**MINE, "author": None}, AddComment(HERE, C1_ID, "x", None), Anonymous(), id="no author anywhere"),
    pytest.param({"author": None}, AddComment(HERE, UNKNOWN, "x", None), Anonymous(), id="no author wins over an unknown id"),
    pytest.param({}, AddComment(HERE, UNKNOWN, "hi", "bob"), Nowhere(UNKNOWN), id="an unknown id (brd test_comments.py:31)"),
    pytest.param(MINE, AddComment(HERE, C1_ID[:8], "hi", "bob"), Nowhere(C1_ID[:8]), id="a prefix is no id"),
    pytest.param(MINE, AddComment(HERE, "", "hi", "bob"), Nowhere(""), id="an empty id"),
    pytest.param({**MINE, "comments": (a_comment(),)}, AddComment(HERE, M1_ID, "hi", "bob"), Nowhere(M1_ID),
                 id="a comment id is no entity"),
    pytest.param({"cards": ((AWAY.id, F1),)}, AddComment(HERE, F1_ID, "hi", "bob"), Alien(F1_ID, "card", AWAY),
                 id="another project's card (brd test_project_scope.py:258 comments_add_foreign_card)"),
    pytest.param({"issues": ((AWAY.id, IA),)}, AddComment(HERE, IA_ID, "hi", "bob"), Alien(IA_ID, "issue", AWAY),
                 id="another project's issue (brd test_project_scope.py:605 comments_add_foreign_issue)"),
    pytest.param({"issues": ((AWAY.id, IA),)}, AddComment(HERE, IA_ID, "   ", "bob"), Alien(IA_ID, "issue", AWAY),
                 id="another project's issue with an empty body, owner first (brd test_project_scope.py:609)"),
    pytest.param({"others": (DA,)}, AddComment(HERE, DA_ID, "hi", "bob"), Alien(DA_ID, "document", AWAY),
                 id="another project's document, owner before capability (brd test_project_scope.py:613)"),
    pytest.param({"others": (D1,)}, AddComment(HERE, D1_ID, "hi", "bob"), Mute("document"),
                 id="an own document (brd test_comments.py:25)"),
    pytest.param({"others": (D1,)}, AddComment(HERE, D1_ID, " ", "bob"), Mute("document"),
                 id="an own document with an empty body, capability first"),
    pytest.param(MINE, AddComment(HERE, C1_ID, "   ", "bob"), Blank(), id="a body of spaces (brd test_comments.py:38)"),
    pytest.param(MINE, AddComment(HERE, C1_ID, "", "bob"), Blank(), id="an empty body"),
    pytest.param(MINE, AddComment(HERE, C1_ID, "\n", "bob"), Blank(), id="a body of a newline only"),
    pytest.param(MINE, AddComment(HERE, C1_ID, "\t", "bob"), Blank(), id="a body of a tab only"),
])
def test_add_comment(given, when, then):
    assert controller(**given).add_comment(when) == then


def test_an_added_comment_is_listed_and_shown_and_the_card_is_unchanged():
    board = controller(cards=((HOME.id, C1),))
    added = board.add_comment(AddComment(HERE, C1_ID, "one", "bob"))
    assert (added, board.list_comments(ListComments(HERE, C1_ID)), board.show(ShowCard(HERE, C1_ID))) == (
        Commented(MADE), Thread((MADE,)), Shown(a_detail(C1, comments=(MADE,))))


@pytest.mark.parametrize("given, when, target", [
    pytest.param(MINE, AddComment(HERE, C1_ID, "  ", "bob"), C1_ID, id="an empty body"),
    pytest.param({**MINE, "author": None}, AddComment(HERE, C1_ID, "x", None), C1_ID, id="no author"),
    pytest.param({"others": (D1,)}, AddComment(HERE, D1_ID, "hi", "bob"), D1_ID, id="an own document"),
    pytest.param({"issues": ((HOME.id, I1),)}, AddComment(HERE, I1_ID, "\n", "bob"), I1_ID, id="an empty body on an issue"),
])
def test_a_refused_comment_stores_nothing(given, when, target):
    board = controller(**given)
    board.add_comment(when)
    assert board.list_comments(ListComments(HERE, target)) == Thread(())


def test_every_detail_of_an_issue_carries_its_comment():
    board = controller(issues=((HOME.id, I1),))
    board.add_comment(AddComment(HERE, I1_ID, "on issue", "claude"))
    made = Comment(id=NEW, entity_id=I1_ID, author="claude", body="on issue", created_at=STAMP)
    shown = board.show(ShowCard(HERE, I1_ID))
    filed = board.list_issues(ListIssues(HERE, None))
    revised = board.update_issue(UpdateIssue(HERE, I1_ID, "Renamed", None))
    closed = board.close_issue(CloseIssue(HERE, I1_ID, "resolved"))
    assert (shown.detail.comments, filed.details[0].comments, revised.detail.comments, closed.detail.comments) == ((made,),) * 4


def test_every_detail_of_a_card_carries_its_comment():
    board = controller(cards=((HOME.id, C1), (HOME.id, C2)))
    board.add_comment(AddComment(HERE, C1_ID, "one", "bob"))
    listed = board.list_cards(ListCards(HERE, None, None))
    ready = board.next_cards(NextCards(HERE, None, None))
    updated = board.update(UpdateCard(HERE, C1_ID, "Renamed", None, None, None, False))
    blocked = board.block(BlockCard(HERE, C1_ID, C2_ID))
    unblocked = board.unblock(UnblockCard(HERE, C1_ID, C2_ID))
    assert (listed.details[0].comments, ready.details[0].comments, updated.detail.comments, blocked.detail.comments,
            unblocked.detail.comments) == ((MADE,),) * 5
```

- [ ] Run `uv run xarch where tests/modules/board/application/test_list_comments.py`, then create it:

```python
"""Use case: list the comments of a card or an issue of the current project, oldest first."""
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import (
    AWAY,
    C1_ID,
    D1_ID,
    F1_ID,
    HOME,
    I1_ID,
    IA_ID,
    LATER,
    M1_ID,
    M2_ID,
    MA_ID,
    OLD,
    UNKNOWN,
    a_card,
    a_comment,
    an_issue_value,
)
from unlit.modules.board.contract import Alien, ListComments, Nowhere, Outside, Thread

HERE = Path("/r/home")
C1 = a_card(id=C1_ID, title="Work")
F1 = a_card(id=F1_ID, title="Far")
I1 = an_issue_value(id=I1_ID, title="Mine")
IA = an_issue_value(id=IA_ID, title="Theirs")
D1 = (HOME.id, D1_ID, "document", "Notes", None)
MINE = {"cards": ((HOME.id, C1),)}
ONE = a_comment(id=M1_ID, body="one", created_at=OLD)
TWO = a_comment(id=M2_ID, body="two", created_at=LATER)
A = a_comment(id=M2_ID, body="a", created_at=OLD)
B = a_comment(id=M1_ID, body="b", created_at=OLD)
ASKED = a_comment(id=M1_ID, entity_id=I1_ID, body="q")
MA = a_comment(id=MA_ID, entity_id=F1_ID, body="there")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({**MINE, "comments": (TWO, ONE)}, ListComments(HERE, C1_ID), Thread((ONE, TWO)),
                 id="oldest first (brd test_comments.py:21)"),
    pytest.param({**MINE, "comments": (A, B)}, ListComments(HERE, C1_ID), Thread((A, B)),
                 id="equal times keep the order stored, not the id order"),
    pytest.param(MINE, ListComments(HERE, C1_ID), Thread(()), id="none"),
    pytest.param({"issues": ((HOME.id, I1),), "comments": (ASKED,)}, ListComments(HERE, I1_ID), Thread((ASKED,)),
                 id="an issue's"),
    pytest.param({"others": (D1,)}, ListComments(HERE, D1_ID), Thread(()), id="an own document, no capability check"),
    pytest.param({**MINE, "current": None}, ListComments(Path("/elsewhere"), C1_ID), Outside("/elsewhere"),
                 id="outside every project"),
    pytest.param({}, ListComments(HERE, UNKNOWN), Nowhere(UNKNOWN), id="an unknown id (brd test_comments.py:34)"),
    pytest.param({"cards": ((AWAY.id, F1),), "comments": (MA,)}, ListComments(HERE, F1_ID), Alien(F1_ID, "card", AWAY),
                 id="another project's card (brd test_project_scope.py:620 comments_list_foreign_card)"),
    pytest.param({"issues": ((AWAY.id, IA),)}, ListComments(HERE, IA_ID), Alien(IA_ID, "issue", AWAY),
                 id="another project's issue (brd test_project_scope.py:616)"),
])
def test_list_comments(given, when, then):
    assert controller(**given).list_comments(when) == then
```

- [ ] In `tests/modules/board/application/test_show_card.py`, add `LATER`, `M1_ID`, `M2_ID`, `MA_ID`, `a_comment` to the builders import (`uv run ruff check --fix` sorts them). After `IA = an_issue_value(id=IA_ID, title="Theirs")`, add:

```python
EARLY = a_comment(id=M1_ID, body="early")
LATE = a_comment(id=M2_ID, body="late", created_at=LATER)
ON_F1 = a_comment(id=MA_ID, entity_id=F1_ID, body="there")
ON_I1 = a_comment(id=M1_ID, entity_id=I1_ID, body="q")
ON_IA = a_comment(id=MA_ID, entity_id=IA_ID, body="far q")
```

  and append these rows to the table, before its closing `])`:

```python
    pytest.param({"cards": ((HOME.id, C1),), "comments": (LATE, EARLY)}, ShowCard(HERE, C1_ID),
                 Shown(a_detail(C1, comments=(EARLY, LATE))), id="a card's comments, oldest first"),
    pytest.param({"cards": ((AWAY.id, F1),), "comments": (ON_F1,)}, ShowCard(HERE, F1_ID), Shown(a_detail(F1, (), AWAY, comments=(ON_F1,))),
                 id="another project's card shows its comments (brd test_project_scope.py:937)"),
    pytest.param({"issues": ((HOME.id, I1_HOME),), "comments": (ON_I1,)}, ShowCard(HERE, I1_ID),
                 Viewed(an_issue_detail(I1_HOME, comments=(ON_I1,))), id="an issue's comments"),
    pytest.param({"issues": ((AWAY.id, IA),), "comments": (ON_IA,)}, ShowCard(HERE, IA_ID),
                 Viewed(an_issue_detail(IA, AWAY, comments=(ON_IA,))), id="another project's issue shows its comments"),
```

### Step 1.11: Run them to see them fail

- [ ] Run: `uv run pytest tests/modules/board/application -q`
  Expected: collection errors, `ModuleNotFoundError: No module named 'unlit.modules.board.application.services.comment_service'` (from `helpers.py`).

### Step 1.12: Services — implement

- [ ] Run `uv run xarch where unlit/modules/board/application/services/comment_service.py`, then create it:

```python
from pathlib import Path

from unlit.kernel.identifiers import IdSource
from unlit.kernel.time import Clock
from unlit.modules.board.application.logic.required_project import required_project
from unlit.modules.board.application.ports.card_repo import CardRepo
from unlit.modules.board.application.ports.comment_repo import CommentRepo
from unlit.modules.board.application.ports.current_project import CurrentProject
from unlit.modules.board.domain.errors import EmptyComment, EntityInOtherProject, EntityNotFound, NoAuthor, NotCommentable
from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Comment, Owner

_COMMENTABLE = ("card", "issue")


class CommentService:
    def __init__(self, comments: CommentRepo, cards: CardRepo, current: CurrentProject, clock: Clock, ids: IdSource,
                 author: str | None) -> None:
        self._comments = comments
        self._cards = cards
        self._current = current
        self._clock = clock
        self._ids = ids
        self._author = author

    def add(self, cwd: Path, entity_id: str, body: str, author: str | None) -> Comment:
        project = self._project(cwd)
        name = author or self._author
        if not name:
            raise NoAuthor()
        node = self._owned(project, entity_id)
        if node.kind not in _COMMENTABLE:
            raise NotCommentable(node.kind)
        if not body.strip():
            raise EmptyComment()
        comment = Comment(id=str(self._ids.new()), entity_id=entity_id, author=name, body=body,
                          created_at=self._clock.now().isoformat())
        self._comments.add(comment)
        return comment

    def list_comments(self, cwd: Path, entity_id: str) -> tuple[Comment, ...]:
        self._owned(self._project(cwd), entity_id)
        return self._comments.on(entity_id)

    def _project(self, cwd: Path) -> Owner:
        return required_project(str(cwd), self._current.at(cwd))

    def _owned(self, project: Owner, entity_id: str) -> Node:
        node = self._cards.graph().get(entity_id)
        if node is None:
            raise EntityNotFound(entity_id)
        if node.owner.id != project.id:
            raise EntityInOtherProject(entity_id, node.kind, node.owner)
        return node
```

- [ ] In `unlit/modules/board/application/services/card_service.py`:
  - add the import `from unlit.modules.board.application.ports.comment_repo import CommentRepo`;
  - replace the constructor with:

```python
    def __init__(self, repo: CardRepo, current: CurrentProject, clock: Clock, ids: IdSource, issues: IssueService,
                 comments: CommentRepo) -> None:
        self._repo = repo
        self._current = current
        self._clock = clock
        self._ids = ids
        self._issues = issues
        self._comments = comments
```

  - replace `_detail` with:

```python
    def _detail(self, card: Card, owner: Owner, graph: Mapping[str, Node]) -> CardDetail:
        return CardDetail(card=card, children=self._repo.children(card.id), owner=owner, status=resolve_status(card.id, graph),
                          blockers=blocker_entries(card.id, graph), comments=self._comments.on(card.id))
```

- [ ] In `unlit/modules/board/application/services/issue_service.py`:
  - add the import `from unlit.modules.board.application.ports.comment_repo import CommentRepo`;
  - replace the constructor with:

```python
    def __init__(self, issues: IssueRepo, cards: CardRepo, current: CurrentProject, clock: Clock, ids: IdSource,
                 comments: CommentRepo) -> None:
        self._issues = issues
        self._cards = cards
        self._current = current
        self._clock = clock
        self._ids = ids
        self._comments = comments
```

  - replace `_detail` with:

```python
    def _detail(self, issue: Issue, owner: Owner) -> IssueDetail:
        return IssueDetail(issue=issue, owner=owner, blocks=self._issues.blocks(issue.id), comments=self._comments.on(issue.id))
```

### Step 1.13: Contract — implement

- [ ] Append to `unlit/modules/board/contract/commands.py`:

```python
@dataclass(frozen=True)
class AddComment:
    cwd: Path
    entity_id: str
    body: str
    author: str | None


@dataclass(frozen=True)
class ListComments:
    cwd: Path
    entity_id: str
```

- [ ] In `unlit/modules/board/contract/results.py`, change the import to `from unlit.modules.board.domain.published import CardDetail, CardTree, Comment, IssueDetail, Owner`. Before the block of unions, add:

```python
@dataclass(frozen=True)
class Commented:
    comment: Comment


@dataclass(frozen=True)
class Thread:
    comments: tuple[Comment, ...]


@dataclass(frozen=True)
class Anonymous:
    pass


@dataclass(frozen=True)
class Nowhere:
    entity_id: str


@dataclass(frozen=True)
class Alien:
    entity_id: str
    kind: str
    owner: Owner


@dataclass(frozen=True)
class Mute:
    kind: str


@dataclass(frozen=True)
class Blank:
    pass
```

  and after the last union, `ReopenIssueResult = ...`, add:

```python
AddCommentResult = Commented | Outside | Anonymous | Nowhere | Alien | Mute | Blank
ListCommentsResult = Thread | Outside | Nowhere | Alien
```

- [ ] In `unlit/modules/board/contract/__init__.py`:
  - add `AddComment` and `ListComments` to the commands import;
  - add `AddCommentResult`, `Alien`, `Anonymous`, `Blank`, `Commented`, `ListCommentsResult`, `Mute`, `Nowhere`, `Thread` to the results import;
  - change the published import to `from unlit.modules.board.domain.published import BlockedCard, Blocker, Card, CardDetail, CardTree, Comment, Issue, IssueDetail, Owner`;
  - in `__all__`, add `"AddComment"` and `"ListComments"` after `"ReopenIssue"`, add `"Commented"`, `"Thread"`, `"Anonymous"`, `"Nowhere"`, `"Alien"`, `"Mute"` and `"Blank"` after `"Reopened"`, add `"AddCommentResult"` and `"ListCommentsResult"` after `"ReopenIssueResult"`, and add `"Comment"` after `"CardTree"`.
- [ ] Run: `uv run ruff check --fix unlit/modules/board/contract`

### Step 1.14: Controller — implement

- [ ] In `unlit/modules/board/application/controller.py`:
  - add `from unlit.modules.board.application.services.comment_service import CommentService` beside the other service imports;
  - add `AddComment`, `AddCommentResult`, `Alien`, `Anonymous`, `Blank`, `Commented`, `ListComments`, `ListCommentsResult`, `Mute`, `Nowhere`, `Thread` to the contract import;
  - add `EmptyComment`, `EntityInOtherProject`, `EntityNotFound`, `NoAuthor`, `NotCommentable` to the errors import;
  - replace the constructor with:

```python
    def __init__(self, service: CardService, issues: IssueService, comments: CommentService) -> None:
        self._service = service
        self._issues = issues
        self._comments = comments
```

  - append these methods to the class:

```python
    def add_comment(self, cmd: AddComment) -> AddCommentResult:
        try:
            comment = self._comments.add(cmd.cwd, cmd.entity_id, cmd.body, cmd.author)
        except NoCurrentProject as error:
            return Outside(error.start)
        except NoAuthor:
            return Anonymous()
        except EntityNotFound as error:
            return Nowhere(error.entity_id)
        except EntityInOtherProject as error:
            return Alien(error.entity_id, error.kind, error.owner)
        except NotCommentable as error:
            return Mute(error.kind)
        except EmptyComment:
            return Blank()
        return Commented(comment)

    def list_comments(self, cmd: ListComments) -> ListCommentsResult:
        try:
            comments = self._comments.list_comments(cmd.cwd, cmd.entity_id)
        except NoCurrentProject as error:
            return Outside(error.start)
        except EntityNotFound as error:
            return Nowhere(error.entity_id)
        except EntityInOtherProject as error:
            return Alien(error.entity_id, error.kind, error.owner)
        return Thread(comments)
```

- [ ] Run: `uv run ruff check --fix unlit/modules/board/application/controller.py`

### Step 1.15: Run the use case to see it pass

- [ ] Run: `uv run pytest tests/modules/board -q`
  Expected: all pass. `unlit/bootstrap/app.py` is fixed in Step 1.20; until then the acceptance tests fail with a `TypeError` on the constructors.

### Step 1.16: CLI rendering — failing tests

- [ ] In `tests/cli/conftest.py`, add `from unlit.cli.commands import comments as comments_commands` beside the other command imports, and after `cli.add_typer(issues_commands.app, name="issue")` add:

```python
        cli.add_typer(comments_commands.app, name="comment")
```

- [ ] Run `uv run xarch where tests/cli/commands/test_comments.py`, then create it:

```python
import json
import re
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.contract import (
    AddComment,
    Alien,
    Anonymous,
    Blank,
    Comment,
    Commented,
    ListComments,
    Mute,
    Nowhere,
    Outside,
    Owner,
    Thread,
)

AWAY = Owner(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away")
CARD_ID = "c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1"
STAMP = "2026-11-28T20:10:15.123456+00:00"
NOTE = Comment(id="e7e7e7e7-e7e7-4e7e-8e7e-e7e7e7e7e7e7", entity_id=CARD_ID, author="claude", body="line one\nline two",
               created_at=STAMP)
SECOND = Comment(id="e8e8e8e8-e8e8-4e8e-8e8e-e8e8e8e8e8e8", entity_id=CARD_ID, author="me", body="hi",
                 created_at="2026-11-29T08:00:00+00:00")
KEYS = ["id", "entity_id", "author", "body", "created_at"]
OBJECT = {"id": NOTE.id, "entity_id": CARD_ID, "author": "claude", "body": "line one\nline two", "created_at": STAMP}
SECOND_OBJECT = {"id": SECOND.id, "entity_id": CARD_ID, "author": "me", "body": "hi", "created_at": "2026-11-29T08:00:00+00:00"}
NOT_ABOVE = "no registered project at or above /r/x; run `unlit init` there"
NO_AUTHOR = "no comment author; pass --author or set $UNLIT_AUTHOR"
FLAGS = ["--pretty", "--human"]


def _foreign(kind: str, item_id: str) -> str:
    return f"no {kind} with id {item_id} in this project; it belongs to project away ({AWAY.id})"


def _error(type: str, message: str) -> str:
    return json.dumps({"ok": False, "error": {"type": type, "message": message}}) + "\n"


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


def _board(**answers) -> Mock:
    return Mock(spec=BoardController, **answers)


ADD_REFUSALS = [
    pytest.param(Outside("/r/x"), "ProjectNotFoundError", NOT_ABOVE, id="outside every project"),
    pytest.param(Anonymous(), "NoAuthorError", NO_AUTHOR, id="no author anywhere"),
    pytest.param(Nowhere("nope"), "EntityNotFoundError", "no entity with id nope", id="no entity (brd entities.py:34)"),
    pytest.param(Alien("f1", "card", AWAY), "CardNotFoundError", _foreign("card", "f1"), id="another project's card"),
    pytest.param(Alien("i9", "issue", AWAY), "IssueNotFoundError", _foreign("issue", "i9"), id="another project's issue"),
    pytest.param(Alien("d9", "document", AWAY), "DocumentNotFoundError", _foreign("document", "d9"),
                 id="another project's document"),
    pytest.param(Mute("document"), "NotCommentableError", "documents can't be commented on",
                 id="an own document (brd test_comments.py:25)"),
    pytest.param(Blank(), "EmptyCommentError", "comment body is empty", id="an empty body (brd test_comments.py:38)"),
]
LIST_REFUSALS = [
    pytest.param(Outside("/r/x"), "ProjectNotFoundError", NOT_ABOVE, id="outside every project"),
    pytest.param(Nowhere("nope"), "EntityNotFoundError", "no entity with id nope", id="no entity"),
    pytest.param(Alien("f1", "card", AWAY), "CardNotFoundError", _foreign("card", "f1"), id="another project's card"),
    pytest.param(Alien("i9", "issue", AWAY), "IssueNotFoundError", _foreign("issue", "i9"), id="another project's issue"),
]


def test_an_added_comment_is_one_line_of_the_comment_object_in_order(client):
    shown = client(board=_board(add_comment=lambda cmd: Commented(NOTE)))(["comment", "add", "X", "hi"]).output
    document = json.loads(shown)
    assert (shown.count("\n"), list(document), list(document["data"]), document) == (
        1, ["ok", "data"], KEYS, {"ok": True, "data": OBJECT})


def test_a_non_ascii_body_is_escaped_in_json_and_printed_as_it_is_in_pretty(client):
    board = _board(add_comment=lambda cmd: Commented(replace(NOTE, body="café ✓")))
    shown = client(board=board)(["comment", "add", "X", "hi"]).output
    pretty = client(board=board)(["comment", "add", "X", "hi", "--pretty"]).output
    assert ('"body": "caf\\u00e9 \\u2713"' in shown, "'body': 'café ✓'" in pretty) == (True, True)


@pytest.mark.parametrize("result, type, message", ADD_REFUSALS)
def test_add(client, result, type, message):
    assert client(board=_board(add_comment=lambda cmd: result))(["comment", "add", "X", "hi"]).output == _error(type, message)


@pytest.mark.parametrize("flag", FLAGS)
def test_pretty_add_is_the_python_text_of_the_comment(client, flag):
    shown = client(board=_board(add_comment=lambda cmd: Commented(NOTE)))(["comment", "add", "X", "hi", flag]).output
    assert shown == str(OBJECT) + "\n"


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, type, message", ADD_REFUSALS)
def test_a_pretty_refused_add_is_one_error_line(client, flag, result, type, message):
    shown = client(board=_board(add_comment=lambda cmd: result))(["comment", "add", "X", "hi", flag]).output
    assert shown == f"Error ({type}): {message}\n"


def test_a_thread_is_one_line_of_the_comment_objects_in_order(client):
    shown = client(board=_board(list_comments=lambda cmd: Thread((NOTE, SECOND))))(["comment", "list", "X"]).output
    assert (shown.count("\n"), json.loads(shown)) == (1, {"ok": True, "data": [OBJECT, SECOND_OBJECT]})


def test_an_empty_thread_is_an_empty_list(client):
    assert client(board=_board(list_comments=lambda cmd: Thread(())))(["comment", "list", "X"]).output == '{"ok": true, "data": []}\n'


@pytest.mark.parametrize("result, type, message", LIST_REFUSALS)
def test_list(client, result, type, message):
    assert client(board=_board(list_comments=lambda cmd: result))(["comment", "list", "X"]).output == _error(type, message)


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, shown", [
    pytest.param(Thread((NOTE, SECOND)), "claude · 2026-11-28 20:10\n  line one\n  line two\nme · 2026-11-29 08:00\n  hi",
                 id="author and minute, then each body line indented (brd test_pretty.py:44)"),
    pytest.param(Thread((replace(NOTE, body="a\n\nb"),)), "claude · 2026-11-28 20:10\n  a\n  \n  b",
                 id="a blank middle line prints two spaces"),
    pytest.param(Thread((replace(NOTE, body="hi\n"),)), "claude · 2026-11-28 20:10\n  hi",
                 id="a trailing newline prints no extra line"),
    pytest.param(Thread((replace(NOTE, body="café ✓"),)), "claude · 2026-11-28 20:10\n  café ✓", id="non-ascii printed as it is"),
    pytest.param(Thread(()), "", id="no comments, one empty line"),
])
def test_pretty_list_is_brds_comment_text(client, flag, result, shown):
    assert client(board=_board(list_comments=lambda cmd: result))(["comment", "list", "X", flag]).output == shown + "\n"


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, type, message", LIST_REFUSALS)
def test_a_pretty_refused_list_is_one_error_line(client, flag, result, type, message):
    shown = client(board=_board(list_comments=lambda cmd: result))(["comment", "list", "X", flag]).output
    assert shown == f"Error ({type}): {message}\n"


@pytest.mark.parametrize("args, input, sent", [
    pytest.param(["X", "hi"], None, lambda cwd: AddComment(cwd, "X", "hi", None), id="an id and a body, no author"),
    pytest.param(["X", "hi", "--author", "bot"], None, lambda cwd: AddComment(cwd, "X", "hi", "bot"), id="an author"),
    pytest.param(["X", "hi", "--author", ""], None, lambda cwd: AddComment(cwd, "X", "hi", ""),
                 id="an empty author is sent, the default is the service's"),
    pytest.param(["X", "-"], "long\ntext\n", lambda cwd: AddComment(cwd, "X", "long\ntext\n", None),
                 id="- reads stdin verbatim (brd test_cli_social.py:30)"),
    pytest.param(["X", "-"], "", lambda cwd: AddComment(cwd, "X", "", None), id="- with an empty stdin sends an empty body"),
    pytest.param(["X", " -"], "not read", lambda cwd: AddComment(cwd, "X", " -", None), id="a space before - is the text"),
    pytest.param(["X", "--", "--"], "not read", lambda cwd: AddComment(cwd, "X", "--", None),
                 id="-- after the end-of-options marker is the text"),
    pytest.param(["--human", "X", "hi"], None, lambda cwd: AddComment(cwd, "X", "hi", None), id="the flag sends the same command"),
])
def test_add_sends_the_resolved_working_directory_and_what_was_given(client, tmp_path: Path, monkeypatch, args, input, sent):
    monkeypatch.chdir(tmp_path)
    board = _board(add_comment=Mock(return_value=Commented(NOTE)))
    client(board=board)(["comment", "add", *args], input=input)
    assert board.add_comment.call_args.args == (sent(tmp_path.resolve()),)


def test_list_sends_the_resolved_working_directory_and_the_id(client, tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    board = _board(list_comments=Mock(return_value=Thread(())))
    client(board=board)(["comment", "list", "X", "--pretty"])
    assert board.list_comments.call_args.args == (ListComments(tmp_path.resolve(), "X"),)


@pytest.mark.parametrize("args", [
    pytest.param(["comment", "add"], id="add without an id"),
    pytest.param(["comment", "add", "X"], id="add without a body"),
    pytest.param(["comment", "list"], id="list without an id"),
])
def test_a_usage_error_does_not_ask_the_controller(client, args):
    board = _board()
    result = client(board=board)(args)
    assert ("Missing argument" in _plain(result.output), board.add_comment.called, board.list_comments.called) == (True, False, False)


def test_the_comment_group_help_names_itself_and_its_commands_in_order(client):
    shown = _plain(client()(["comment", "--help"]).output)
    bare = _plain(client()(["comment"]).output)
    assert ("Comment on cards and issues." in shown, "Comment on cards and issues." in bare,
            shown.index("Add a comment.") < shown.index("List comments, oldest first.")) == (True, True, True)


def test_add_help_explains_its_arguments_and_options(client):
    shown = _plain(client()(["comment", "add", "--help"]).output)
    texts = ("Add a comment.", "Card or issue id.", 'Comment text; "-" reads it from stdin.',
             "Author name (default: $UNLIT_AUTHOR, then $BRD_AUTHOR, then the OS user).", "Human-readable output.")
    flags = ("ENTITY_ID", "BODY", "--author", "--pretty", "--human")
    assert ([flag in shown for flag in flags], [text in shown for text in texts]) == ([True] * 5, [True] * 5)


def test_list_help_explains_its_argument(client):
    shown = _plain(client()(["comment", "list", "--help"]).output)
    assert ("List comments, oldest first." in shown, "Card or issue id." in shown, "--human" in shown) == (True, True, True)
```

- [ ] In `tests/cli/commands/test_board.py`, add `Comment` to the contract import, and after `def _d(...)` add:

```python
NOTE = Comment(id="e7e7e7e7-e7e7-4e7e-8e7e-e7e7e7e7e7e7", entity_id=C.id, author="claude", body="line one\nline two",
               created_at="2026-11-28T20:10:15.123456+00:00")
SECOND = Comment(id="e8e8e8e8-e8e8-4e8e-8e8e-e8e8e8e8e8e8", entity_id=C.id, author="me", body="hi",
                 created_at="2026-11-29T08:00:00+00:00")
OBJECTS = [{"id": NOTE.id, "entity_id": C.id, "author": "claude", "body": "line one\nline two", "created_at": NOTE.created_at},
           {"id": SECOND.id, "entity_id": C.id, "author": "me", "body": "hi", "created_at": SECOND.created_at}]


TALKED = CardDetail(C, (), AWAY, "todo", (), (NOTE, SECOND))


@pytest.mark.parametrize("args, answers, pick", [
    pytest.param(["add", "--title", "x"], {"add": lambda cmd: Added(TALKED)}, lambda data: data, id="add"),
    pytest.param(["show", C.id], {"show": lambda cmd: Shown(TALKED)}, lambda data: data, id="show"),
    pytest.param(["list"], {"list_cards": lambda cmd: Listed((TALKED,))}, lambda data: data[0], id="list"),
])
def test_a_card_detail_carries_its_comments_in_order_in_its_place(client, args, answers, pick):
    detail = pick(json.loads(client(board=_board(**answers))(args).output)["data"])
    assert (detail["comments"], list(detail)[: len(KEYS)]) == (OBJECTS, KEYS)
```

- [ ] In `tests/cli/commands/test_issues.py`, add `Comment` to the contract import, and after `def _d(...)` add:

```python
NOTE = Comment(id="e7e7e7e7-e7e7-4e7e-8e7e-e7e7e7e7e7e7", entity_id=ISSUE.id, author="claude", body="thoughts", created_at=STAMP)
SECOND = Comment(id="e8e8e8e8-e8e8-4e8e-8e8e-e8e8e8e8e8e8", entity_id=ISSUE.id, author="me", body="hi",
                 created_at="2026-11-29T08:00:00+00:00")


def test_an_issue_detail_carries_its_comments_in_order_in_its_place(client):
    result = Opened(IssueDetail(ISSUE, AWAY, (), (NOTE, SECOND)))
    data = json.loads(client(board=_board(open_issue=lambda cmd: result))(["issue", "open", "--title", "x"]).output)["data"]
    objects = [{"id": NOTE.id, "entity_id": ISSUE.id, "author": "claude", "body": "thoughts", "created_at": STAMP},
               {"id": SECOND.id, "entity_id": ISSUE.id, "author": "me", "body": "hi", "created_at": "2026-11-29T08:00:00+00:00"}]
    assert (list(data), data["comments"]) == (KEYS, objects)
```

### Step 1.17: Settings and acceptance — failing tests

- [ ] In `tests/acceptance/test_settings.py`, after `test_without_a_data_folder_the_settings_fail_on_home`, add:

```python
@pytest.mark.parametrize("env, author", [
    pytest.param({}, None, id="no author variable at all"),
    pytest.param({"UNLIT_AUTHOR": "u"}, "u", id="UNLIT_AUTHOR"),
    pytest.param({"UNLIT_AUTHOR": "u", "BRD_AUTHOR": "b"}, "u", id="UNLIT_AUTHOR before BRD_AUTHOR"),
    pytest.param({"BRD_AUTHOR": "b", "USER": "x"}, "b", id="BRD_AUTHOR before the login name (brd test_cli_social.py:23)"),
    pytest.param({"UNLIT_AUTHOR": "", "BRD_AUTHOR": "b"}, "b", id="an empty UNLIT_AUTHOR counts as unset"),
    pytest.param({"LOGNAME": "l", "USER": "x"}, "l", id="LOGNAME before USER, getpass's order"),
    pytest.param({"USER": "x"}, "x", id="USER"),
    pytest.param({"LNAME": "n"}, "n", id="LNAME"),
    pytest.param({"USERNAME": "w"}, "w", id="USERNAME"),
    pytest.param({"LOGNAME": "", "USER": "x"}, "x", id="an empty LOGNAME counts as unset"),
])
def test_the_default_comment_author(env, author):
    assert Settings.from_env({"XDG_DATA_HOME": "x", **env}).author == author
```

- [ ] Run `uv run xarch where tests/acceptance/test_comments.py`, then create it:

```python
import json
import re
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from uuid import UUID

import pytest
from typer.testing import CliRunner

from unlit.bootstrap.app import build_app
from unlit.bootstrap.settings import Settings

COMMENT_KEYS = ["id", "entity_id", "author", "body", "created_at"]
SEEDED = "2026-01-02T03:04:05+00:00"
HOME_DOC = "d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0"
AWAY_DOC = "dadadada-dada-4ada-8ada-dadadadadada"
NO_AUTHOR = {"type": "NoAuthorError", "message": "no comment author; pass --author or set $UNLIT_AUTHOR"}
EMPTY = {"type": "EmptyCommentError", "message": "comment body is empty"}


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings.from_env({"XDG_DATA_HOME": str(tmp_path / "data"), "USER": "osuser"})


def _as(tmp_path: Path, **env: str):
    app = build_app(Settings.from_env({"XDG_DATA_HOME": str(tmp_path / "data"), **env}))

    def run(args: list[str], input: str | None = None):
        return CliRunner().invoke(app.cli, args, obj=app, input=input)
    return run


def _data(result) -> object:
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


def _document_by_sql(settings: Settings, project_id: str, document_id: str) -> str:
    _sql(settings, "INSERT INTO entities (id, kind, project_id) VALUES (?, 'document', ?)", document_id, project_id)
    _sql(settings, "INSERT INTO documents (id, project_id, title, source_path, stem, content_hash, created_at, updated_at) "
                   "VALUES (?, ?, 'Notes', ?, ?, 'h', ?, ?)", document_id, project_id, f"docs/{document_id}.md", document_id,
         SEEDED, SEEDED)
    return document_id


def _project(client, folder: Path, monkeypatch) -> dict:
    folder.mkdir(parents=True)
    monkeypatch.chdir(folder)
    return _data(client(["init"]))


@pytest.fixture
def home(client, tmp_path: Path, monkeypatch) -> dict:
    return _project(client, tmp_path / "home", monkeypatch)


@pytest.fixture
def card(client, home) -> str:
    return _data(client(["add", "--title", "Work"]))["id"]


@pytest.fixture
def away(client, settings, tmp_path: Path, monkeypatch, home) -> dict:
    project = _project(client, tmp_path / "away", monkeypatch)
    far_card = _data(client(["add", "--title", "Far"]))["id"]
    far_issue = _data(client(["issue", "open", "--title", "Far issue"]))["id"]
    far_doc = _document_by_sql(settings, project["id"], AWAY_DOC)
    _sql(settings, "INSERT INTO comments (id, entity_id, author, body, created_at) VALUES ('k-foreign', ?, 'far', 'there', ?)",
         far_card, SEEDED)
    monkeypatch.chdir(tmp_path / "home")
    return {"project": project, "card": far_card, "issue": far_issue, "doc": far_doc}


def test_comment_add_answers_the_comment_by_the_login_name_and_it_is_listed_and_shown(client, home, card):
    comment = _data(client(["comment", "add", card, "first"]))
    assert (list(comment), comment["entity_id"], comment["author"], comment["body"]) == (COMMENT_KEYS, card, "osuser", "first")
    assert (str(UUID(comment["id"], version=4)), datetime.fromisoformat(comment["created_at"]).utcoffset()) == (
        comment["id"], timedelta(0))
    assert ([item["body"] for item in _data(client(["comment", "list", card]))], _data(client(["show", card]))["comments"]) == (
        ["first"], [comment])


@pytest.mark.parametrize("env, args, author", [
    pytest.param({"BRD_AUTHOR": "claude"}, [], "claude", id="BRD_AUTHOR (brd test_cli_social.py:23)"),
    pytest.param({"UNLIT_AUTHOR": "u", "BRD_AUTHOR": "claude"}, [], "u", id="UNLIT_AUTHOR before BRD_AUTHOR"),
    pytest.param({"UNLIT_AUTHOR": "u", "BRD_AUTHOR": "claude"}, ["--author", "bot"], "bot",
                 id="--author beats both (brd test_cli_social.py:27)"),
    pytest.param({"UNLIT_AUTHOR": "u"}, ["--author", ""], "u", id="an empty --author falls through to the default"),
    pytest.param({}, ["--author", "bot"], "bot", id="--author with no default at all"),
])
def test_comment_add_takes_the_author_in_order(tmp_path: Path, home, card, env, args, author):
    assert _data(_as(tmp_path, **env)(["comment", "add", card, "x", *args]))["author"] == author


def test_comment_add_with_no_author_anywhere_is_refused_and_writes_nothing(tmp_path: Path, settings, home, card):
    assert (_error(_as(tmp_path)(["comment", "add", card, "x"])), _sql(settings, "SELECT id FROM comments")) == (NO_AUTHOR, [])


def test_comment_add_dash_reads_the_body_from_stdin_verbatim(client, home, card):
    assert _data(client(["comment", "add", card, "-"], input="long\ntext\n"))["body"] == "long\ntext\n"


def test_comment_add_dash_with_a_blank_stdin_is_refused_and_writes_nothing(client, settings, home, card):
    assert (_error(client(["comment", "add", card, "-"], input="   \n")), _sql(settings, "SELECT id FROM comments")) == (EMPTY, [])


def test_comment_add_from_a_subfolder_lands_on_the_projects_card(client, tmp_path: Path, monkeypatch, home, card):
    deep = tmp_path / "home" / "sub" / "deeper"
    deep.mkdir(parents=True)
    monkeypatch.chdir(deep)
    comment = _data(client(["comment", "add", card, "deep"]))
    assert _data(client(["comment", "list", card])) == [comment]


def test_a_comment_on_an_issue_is_in_every_issue_detail(client, home):
    issue = _data(client(["issue", "open", "--title", "Q"]))["id"]
    comment = _data(client(["comment", "add", issue, "thoughts", "--author", "claude"]))
    shown = _data(client(["show", issue]))
    listed = _data(client(["issue", "list"]))
    closed = _data(client(["issue", "close", issue]))
    assert (shown["comments"][0]["author"], listed[0]["comments"], closed["comments"]) == ("claude", [comment], [comment])


def test_a_comment_on_a_card_is_in_every_card_detail_and_leaves_its_updated_at(client, home, card):
    before = _data(client(["show", card]))
    comment = _data(client(["comment", "add", card, "x"]))
    after = _data(client(["show", card]))
    other = _data(client(["add", "--title", "Other"]))["id"]
    answers = [_data(client(["list"]))[0], _data(client(["next"]))[0], _data(client(["block", card, "--by", other])),
               _data(client(["unblock", card, "--by", other])), _data(client(["update", card, "--title", "Renamed"]))]
    assert (after["updated_at"], [answer["comments"] for answer in answers]) == (before["updated_at"], [[comment]] * 5)


def test_comment_list_answers_the_comments_in_the_order_added(client, home, card):
    ids = [_data(client(["comment", "add", card, body]))["id"] for body in ("one", "two", "three")]
    assert [item["id"] for item in _data(client(["comment", "list", card]))] == ids


@pytest.mark.parametrize("args, error", [
    pytest.param(["comment", "add", "nope", "x"], {"type": "EntityNotFoundError", "message": "no entity with id nope"},
                 id="add on an unknown id (brd test_cli_social.py:35)"),
    pytest.param(["comment", "list", "nope"], {"type": "EntityNotFoundError", "message": "no entity with id nope"},
                 id="list of an unknown id"),
])
def test_an_unknown_id_is_refused(client, home, args, error):
    assert _error(client(args)) == error


def test_comment_add_of_a_blank_body_is_refused_and_writes_nothing(client, settings, home, card):
    assert (_error(client(["comment", "add", card, "  "])), _sql(settings, "SELECT id FROM comments")) == (EMPTY, [])


def test_a_document_cannot_be_commented_on_but_lists_no_comments(client, settings, home):
    doc = _document_by_sql(settings, home["id"], HOME_DOC)
    assert (_error(client(["comment", "add", doc, "hi"])), _data(client(["comment", "list", doc]))) == (
        {"type": "NotCommentableError", "message": "documents can't be commented on"}, [])


def test_another_projects_entities_are_refused_with_their_owner_and_nothing_is_written(client, settings, home, away):
    owner = f"in this project; it belongs to project away ({away['project']['id']})"
    refused = [_error(client(args)) for args in (["comment", "list", away["card"]], ["comment", "add", away["card"], "hi"],
                                                 ["comment", "add", away["issue"], "hi"], ["comment", "add", away["doc"], "hi"])]
    assert (refused, _sql(settings, "SELECT id FROM comments")) == ([
        {"type": "CardNotFoundError", "message": f"no card with id {away['card']} {owner}"},
        {"type": "CardNotFoundError", "message": f"no card with id {away['card']} {owner}"},
        {"type": "IssueNotFoundError", "message": f"no issue with id {away['issue']} {owner}"},
        {"type": "DocumentNotFoundError", "message": f"no document with id {away['doc']} {owner}"},
    ], [("k-foreign",)])


def test_show_of_another_projects_entities_carries_their_comments(client, home, away):
    far_card = _data(client(["show", away["card"]]))
    far_issue = _data(client(["show", away["issue"]]))
    assert ([comment["id"] for comment in far_card["comments"]], far_issue["comments"]) == (["k-foreign"], [])


@pytest.mark.parametrize("where", ["", "sub/deeper"])
@pytest.mark.parametrize("flag", [[], ["--pretty"]])
def test_comment_list_never_leaks_another_project(client, tmp_path: Path, monkeypatch, home, card, away, where, flag):
    _data(client(["comment", "add", card, "mine"]))
    folder = tmp_path / "home" / where
    folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(folder)
    shown = _shown(client(["comment", "list", card, *flag]))
    refused = _refused(client(["comment", "list", away["card"], *flag]))
    assert ("mine" in shown, "there" in shown, "k-foreign" in shown, "far" in shown, "CardNotFoundError" in refused) == (
        True, False, False, False, True)


def test_forgetting_a_project_removes_its_comments_and_keeps_the_others(client, settings, tmp_path: Path, monkeypatch, home, card,
                                                                         away):
    _data(client(["comment", "add", card, "mine"]))
    monkeypatch.chdir(tmp_path / "away")
    _data(client(["forget"]))
    monkeypatch.chdir(tmp_path / "home")
    assert (_sql(settings, "SELECT body FROM comments"), [item["body"] for item in _data(client(["show", card]))["comments"]]) == (
        [("mine",)], ["mine"])


@pytest.mark.parametrize("args, input", [
    pytest.param(["comment", "add", "X", "hi"], None, id="add"),
    pytest.param(["comment", "add", "X", "-"], "hello\n", id="add from stdin, read first"),
    pytest.param(["comment", "list", "X"], None, id="list"),
])
def test_a_comment_command_outside_every_project_is_refused(client, tmp_path: Path, monkeypatch, home, args, input):
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    monkeypatch.chdir(outside)
    assert _error(client(args, input=input)) == {
        "type": "ProjectNotFoundError", "message": f"no registered project at or above {outside.resolve()}; run `unlit init` there"}


def test_pretty_comment_list_is_brds_text(client, home, card):
    _data(client(["comment", "add", card, "hi", "--author", "me"]))
    lines = _shown(client(["comment", "list", card, "--human"])).split("\n")
    assert (re.fullmatch(r"me · \d{4}-\d\d-\d\d \d\d:\d\d", lines[0]) is not None, lines[1:]) == (True, ["  hi", ""])


def test_pretty_comment_list_of_a_card_with_none_is_one_empty_line(client, home, card):
    assert _shown(client(["comment", "list", card, "--pretty"])) == "\n"


def test_pretty_comment_add_is_the_python_text_of_the_comment(client, home, card):
    shown = _shown(client(["comment", "add", card, "hi", "--pretty"]))
    assert (shown.startswith("{'id': '"), f"'entity_id': '{card}'" in shown, "'body': 'hi'" in shown, shown.count("\n")) == (
        True, True, True, 1)


def test_a_pretty_refused_comment_is_one_error_line(client, home, card):
    assert _refused(client(["comment", "add", card, " ", "--pretty"])) == "Error (EmptyCommentError): comment body is empty\n"


def test_comment_add_without_arguments_is_a_usage_error(client, home):
    assert client(["comment", "add"]).exit_code == 2
```

### Step 1.18: Run them to see them fail

- [ ] Run: `uv run pytest tests/cli tests/acceptance -q`
  Expected: failures and errors. `tests/cli/conftest.py` fails with `ImportError: cannot import name 'comments' from 'unlit.cli.commands'`, the settings rows with `AttributeError: 'Settings' object has no attribute 'author'`, and the acceptance tests with a `TypeError` from `build_app`.

### Step 1.19: Settings — implement

- [ ] Replace `unlit/bootstrap/settings.py` with:

```python
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Self

_AUTHOR_KEYS = ("UNLIT_AUTHOR", "BRD_AUTHOR", "LOGNAME", "USER", "LNAME", "USERNAME")


@dataclass(frozen=True)
class Settings:
    """What the program takes from its environment, read once at start."""

    data_dir: Path
    author: str | None

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> Self:
        """Build the settings from `env` and nothing else, touching no file.

        `data_dir` is `XDG_DATA_HOME/unlit` when `XDG_DATA_HOME` is in `env` and non-empty, used as given; otherwise
        `HOME/.local/share/unlit`. With neither, it raises `KeyError` for `"HOME"`. `author`, the default comment author,
        is the first non-empty value of `UNLIT_AUTHOR`, `BRD_AUTHOR`, `LOGNAME`, `USER`, `LNAME` and `USERNAME`, in that
        order; `None` when there is none.
        """
        xdg = env.get("XDG_DATA_HOME")
        base = Path(xdg) if xdg else Path(env["HOME"]) / ".local" / "share"
        return cls(data_dir=base / "unlit", author=next((env[key] for key in _AUTHOR_KEYS if env.get(key)), None))
```

### Step 1.20: Wiring and CLI — implement

- [ ] In `unlit/bootstrap/app.py`:
  - add `from unlit.cli.commands import comments as comments_commands` after the `board_commands` import;
  - add `from unlit.modules.board.adapters.db_comment_repo import DbCommentRepo` after the `DbCardRepo` import;
  - add `from unlit.modules.board.application.services.comment_service import CommentService` after the `CardService` import;
  - replace the two lines `issues = IssueService(...)` and `board = BoardController(...)` with:

```python
    comments = DbCommentRepo(store)
    issues = IssueService(DbIssueRepo(store), cards, current, SystemClock(), RandomIds(), comments)
    notes = CommentService(comments, cards, current, SystemClock(), RandomIds(), settings.author)
    board = BoardController(CardService(cards, current, SystemClock(), RandomIds(), issues, comments), issues, notes)
```

  - after `cli.add_typer(issues_commands.app, name="issue")`, add:

```python
    cli.add_typer(comments_commands.app, name="comment")
```

- [ ] In `unlit/cli/commands/board.py`:
  - add `Comment` to the contract import;
  - in `_detail` and in `issue_detail`, replace `"comments": [],` with:

```python
        "comments": [comment_dict(comment) for comment in detail.comments],
```

  - after `issue_detail`, add:

```python
def comment_dict(comment: Comment) -> dict[str, object]:
    """A comment as every comment command and every detail answers it, keys in `brd`'s order."""
    return {"id": comment.id, "entity_id": comment.entity_id, "author": comment.author, "body": comment.body,
            "created_at": comment.created_at}


def comment_lines(comments: Sequence[Comment]) -> list[str]:
    """`brd`'s text of `comments`, in their order: for each, `author · YYYY-MM-DD HH:MM`, then each line of its body
    after two spaces."""
    lines: list[str] = []
    for comment in comments:
        lines.append(f"{comment.author} · {comment.created_at[:16].replace('T', ' ')}")
        lines += [f"  {line}" for line in comment.body.splitlines()]
    return lines
```

- [ ] Run `uv run xarch where unlit/cli/commands/comments.py`, then create it:

```python
import sys
from pathlib import Path

import typer

from unlit.cli.commands.board import comment_dict, comment_lines, outside
from unlit.cli.dependencies import board_controller
from unlit.cli.terminal import refuse, render
from unlit.modules.board.contract import (
    AddComment,
    Alien,
    Anonymous,
    Blank,
    Commented,
    ListComments,
    Mute,
    Nowhere,
    Outside,
    Owner,
    Thread,
)

app = typer.Typer(help="Comment on cards and issues.", no_args_is_help=True)

_EntityId = typer.Argument(..., metavar="ENTITY_ID", help="Card or issue id.")
_Body = typer.Argument(..., metavar="BODY", help='Comment text; "-" reads it from stdin.')
_Author = typer.Option(None, "--author", help="Author name (default: $UNLIT_AUTHOR, then $BRD_AUTHOR, then the OS user).")
_Pretty = typer.Option(False, "--pretty", "--human", help="Human-readable output.")
_NOT_FOUND = {"card": "CardNotFoundError", "issue": "IssueNotFoundError", "document": "DocumentNotFoundError"}


@app.command(name="add")
def add(
    ctx: typer.Context,
    entity_id: str = _EntityId,
    body: str = _Body,
    author: str | None = _Author,
    pretty: bool = _Pretty,
) -> None:
    """Add a comment."""
    text = sys.stdin.read() if body == "-" else body
    match board_controller(ctx).add_comment(AddComment(Path.cwd().resolve(), entity_id, text, author)):
        case Commented(comment):
            render(comment_dict(comment), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Anonymous():
            refuse("NoAuthorError", "no comment author; pass --author or set $UNLIT_AUTHOR", pretty=pretty)
        case Nowhere(missing_id):
            refuse("EntityNotFoundError", f"no entity with id {missing_id}", pretty=pretty)
        case Alien(foreign_id, kind, owner):
            refuse(_NOT_FOUND[kind], _elsewhere(kind, foreign_id, owner), pretty=pretty)
        case Mute(kind):
            refuse("NotCommentableError", f"{kind}s can't be commented on", pretty=pretty)
        case Blank():
            refuse("EmptyCommentError", "comment body is empty", pretty=pretty)


@app.command(name="list")
def list_comments(ctx: typer.Context, entity_id: str = _EntityId, pretty: bool = _Pretty) -> None:
    """List comments, oldest first."""
    match board_controller(ctx).list_comments(ListComments(Path.cwd().resolve(), entity_id)):
        case Thread(comments):
            render("\n".join(comment_lines(comments)) if pretty else [comment_dict(comment) for comment in comments], pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Nowhere(missing_id):
            refuse("EntityNotFoundError", f"no entity with id {missing_id}", pretty=pretty)
        case Alien(foreign_id, kind, owner):
            refuse(_NOT_FOUND[kind], _elsewhere(kind, foreign_id, owner), pretty=pretty)


def _elsewhere(what: str, item_id: str, owner: Owner) -> str:
    return f"no {what} with id {item_id} in this project; it belongs to project {owner.name} ({owner.id})"
```

  With `pretty` and no comments, `"\n".join([])` is `""`, and `render` prints it as one empty line. The `metavar`s are
  needed: without one, this Typer version names an argument `{entity_id}` in help and in usage errors, as the existing
  `ISSUE_ID`/`CARD_ID` arguments already show. Click reads a bare `-` as a positional value, and after `--` it reads
  even `--` as one; both were checked before planning.

### Step 1.21: Run them to see them pass

- [ ] Run: `timeout 600 uv run pytest tests/cli tests/acceptance tests/modules -q`
  Expected: all pass.

### Step 1.22: The gates

- [ ] Run: `uv run ruff check && uv run xarch check --strict && timeout 600 uv run pytest -q`
  Expected: all clean.
- [ ] If `xarch check --strict` reports a violation, follow its `fix:` and `hint:` lines; do not weaken a check. Two findings are possible here:
  - `no-duplicates` between the `Nowhere`/`Alien` arms of `add` and `list_comments`. Each arm is one statement, under the 4-statement floor, so it is not expected. If it is reported, move the two `refuse` calls into one private `_unfound(result, *, pretty)` helper in `comments.py`, as its `fix:` says.
  - `weak` for `tests/fakes/fake_comment_repo.py`. This is not expected either, because `helpers.py` uses the fake.
  Re-run the gates after any fix.
- [ ] Run once, advisory: `git diff --name-only HEAD | uv run xarch review --files-from - --pieces --format json`. If it exits 2 because no key is set, skip it.

### Step 1.23: Commit

- [ ] Run:

```bash
git add unlit/modules/board/domain unlit/modules/board/application unlit/modules/board/adapters/db_comment_repo.py \
  unlit/modules/board/contract unlit/bootstrap/settings.py unlit/bootstrap/app.py unlit/cli/commands/board.py \
  unlit/cli/commands/comments.py tests/fakes/fake_comment_repo.py tests/modules/board tests/cli tests/acceptance/test_settings.py \
  tests/acceptance/test_comments.py
git commit -m "feat: unlit comment add and comment list, a card's or an issue's comments oldest first, carried by every detail"
```

---

## Task 2: `unlit comment delete`, and comments in `show --pretty`

**Files:**
- Modify: `unlit/modules/board/domain/errors.py`
- Modify: `unlit/modules/board/application/ports/comment_repo.py`
- Modify: `unlit/modules/board/adapters/db_comment_repo.py`
- Modify: `tests/fakes/fake_comment_repo.py`
- Modify: `unlit/modules/board/application/services/comment_service.py`
- Modify: `unlit/modules/board/contract/commands.py`, `results.py`, `__init__.py`
- Modify: `unlit/modules/board/application/controller.py`
- Modify: `unlit/cli/commands/comments.py`
- Modify: `unlit/cli/commands/board.py` (`_described`, `_issue_text`)
- Test: `tests/modules/board/adapters/test_db_comment_repo.py`
- Test: `tests/modules/board/application/test_delete_comment.py` (new)
- Test: `tests/cli/commands/test_comments.py`, `tests/cli/commands/test_board.py`
- Test: `tests/acceptance/test_comments.py`

**Interfaces:**
- Consumes (from Task 1): `Comment`, `CommentRepo`, `DbCommentRepo`, `FakeCommentRepo`, `CommentService` (`self._comments`, `self._cards`, `self._project`), `BoardController(service, issues, comments)` with `self._comments`, `comment_dict`, `comment_lines`, `_elsewhere(what, item_id, owner)`, `_Pretty` in `comments.py`, the builders `M1_ID`, `MA_ID`, `a_comment`, `a_detail(..., comments=)`, and `controller(..., comments=)`.
- Produces:
  - `CommentRepo.get(comment_id: str) -> Comment | None` and `CommentRepo.delete(comment_id: str) -> None`, the same on `DbCommentRepo` and `FakeCommentRepo`.
  - Domain errors: `CommentNotFound(comment_id)` and `CommentInOtherProject(comment_id, owner)`.
  - `CommentService.delete(cwd: Path, comment_id: str) -> Comment`.
  - Contract: `DeleteComment(cwd, comment_id)`, `Erased(comment)`, `Unheard(comment_id)`, `Overseas(comment_id, owner)`, `DeleteCommentResult`.
  - `BoardController.delete_comment(cmd: DeleteComment) -> DeleteCommentResult`.
  - The `comment delete` command.

### Step 2.1: Adapter — failing tests

- [ ] Append to `tests/modules/board/adapters/test_db_comment_repo.py`:

```python
def test_get_round_trips_every_field_verbatim(repo: DbCommentRepo):
    comment = _comment(body="  spaced\n\nbody\n")
    repo.add(comment)
    assert repo.get(M1_ID) == comment


def test_get_of_an_unknown_id_or_a_prefix_or_an_entity_id_is_none(repo: DbCommentRepo):
    repo.add(_comment())
    assert (repo.get(UNKNOWN), repo.get(M1_ID[:8]), repo.get(CARD.id)) == (None, None, None)


def test_delete_removes_exactly_that_comment(repo: DbCommentRepo):
    kept = _comment(M2_ID)
    repo.add(_comment(M1_ID))
    repo.add(kept)
    repo.delete(M1_ID)
    assert (repo.get(M1_ID), repo.on(CARD.id)) == (None, (kept,))


def test_delete_of_an_unknown_id_changes_nothing(repo: DbCommentRepo):
    comment = _comment()
    repo.add(comment)
    repo.delete(UNKNOWN)
    assert repo.on(CARD.id) == (comment,)
```

### Step 2.2: Run them to see them fail

- [ ] Run: `uv run pytest tests/modules/board/adapters/test_db_comment_repo.py -q`
  Expected: the four new tests fail with `AttributeError: 'DbCommentRepo' object has no attribute 'get'` (or `'delete'`).

### Step 2.3: Port, adapter and fake — implement

- [ ] Append to the `CommentRepo` protocol in `unlit/modules/board/application/ports/comment_repo.py`:

```python
    def get(self, comment_id: str) -> Comment | None:
        """The comment whose id is exactly `comment_id`; `None` when there is none, the id of a card, an issue or a
        document included. Reads only."""
        ...

    def delete(self, comment_id: str) -> None:
        """Delete the comment whose id is `comment_id`, in one statement; nothing when there is none."""
        ...
```

- [ ] Add to `DbCommentRepo` in `unlit/modules/board/adapters/db_comment_repo.py`, after `on`:

```python
    def get(self, comment_id: str) -> Comment | None:
        with self._client.connect() as connection:
            row = connection.execute(f"SELECT {_COLUMNS} FROM comments WHERE id = ?", (comment_id,)).fetchone()
        return None if row is None else _comment(row)

    def delete(self, comment_id: str) -> None:
        with self._client.connect() as connection:
            try:
                connection.execute("DELETE FROM comments WHERE id = ?", (comment_id,))
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
```

- [ ] Add to `FakeCommentRepo` in `tests/fakes/fake_comment_repo.py`:

```python
    def get(self, comment_id: str) -> Comment | None:
        return next((comment for comment in self._comments if comment.id == comment_id), None)

    def delete(self, comment_id: str) -> None:
        self._comments = [comment for comment in self._comments if comment.id != comment_id]
```

### Step 2.4: Run them to see them pass

- [ ] Run: `uv run pytest tests/modules/board/adapters/test_db_comment_repo.py -q`
  Expected: all pass.

### Step 2.5: Use case — failing table and plain tests

- [ ] Run `uv run xarch where tests/modules/board/application/test_delete_comment.py`, then create it:

```python
"""Use case: delete a comment on a card or an issue of the current project."""
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller
from tests.modules.board.builders import AWAY, C1_ID, F1_ID, HOME, I1_ID, M1_ID, M2_ID, MA_ID, a_card, a_comment, a_detail, an_issue_value
from unlit.modules.board.contract import DeleteComment, Erased, ListComments, Outside, Overseas, ShowCard, Shown, Thread, Unheard

HERE = Path("/r/home")
C1 = a_card(id=C1_ID, title="Work")
F1 = a_card(id=F1_ID, title="Far")
I1 = an_issue_value(id=I1_ID, title="Mine")
M1 = a_comment(id=M1_ID, body="mine")
ASKED = a_comment(id=M2_ID, entity_id=I1_ID, body="q")
MA = a_comment(id=MA_ID, entity_id=F1_ID, body="there")
MINE = {"cards": ((HOME.id, C1),), "comments": (M1,)}
THEIRS = {"cards": ((AWAY.id, F1),), "comments": (MA,)}


@pytest.mark.parametrize("given, when, then", [
    pytest.param(MINE, DeleteComment(HERE, M1_ID), Erased(M1), id="an own card's comment (brd test_project_scope.py:929)"),
    pytest.param({"issues": ((HOME.id, I1),), "comments": (ASKED,)}, DeleteComment(HERE, M2_ID), Erased(ASKED),
                 id="an own issue's comment"),
    pytest.param({**MINE, "current": None}, DeleteComment(Path("/elsewhere"), M1_ID), Outside("/elsewhere"),
                 id="outside every project"),
    pytest.param({}, DeleteComment(HERE, "nope"), Unheard("nope"),
                 id="an unknown id (brd test_comments.py:53, test_project_scope.py:926)"),
    pytest.param(MINE, DeleteComment(HERE, M1_ID[:8]), Unheard(M1_ID[:8]), id="a prefix is no id"),
    pytest.param(MINE, DeleteComment(HERE, C1_ID), Unheard(C1_ID), id="a card id is no comment"),
    pytest.param(THEIRS, DeleteComment(HERE, MA_ID), Overseas(MA_ID, AWAY),
                 id="a comment on another project's card (brd test_project_scope.py:920)"),
])
def test_delete_comment(given, when, then):
    assert controller(**given).delete_comment(when) == then


def test_an_erased_comment_is_no_longer_listed_or_shown():
    board = controller(**MINE)
    board.delete_comment(DeleteComment(HERE, M1_ID))
    assert (board.list_comments(ListComments(HERE, C1_ID)), board.show(ShowCard(HERE, C1_ID))) == (Thread(()), Shown(a_detail(C1)))


def test_a_refused_delete_of_another_projects_comment_keeps_it_brd_test_project_scope_937():
    board = controller(**THEIRS)
    board.delete_comment(DeleteComment(HERE, MA_ID))
    assert board.show(ShowCard(HERE, F1_ID)) == Shown(a_detail(F1, (), AWAY, comments=(MA,)))
```

### Step 2.6: Run it to see it fail

- [ ] Run: `uv run pytest tests/modules/board/application/test_delete_comment.py -q`
  Expected: collection error, `ImportError: cannot import name 'DeleteComment'`.

### Step 2.7: Domain, service, contract and controller — implement

- [ ] Append to `unlit/modules/board/domain/errors.py`:

```python
class CommentNotFound(Exception):
    def __init__(self, comment_id: str) -> None:
        super().__init__(comment_id)
        self.comment_id = comment_id


class CommentInOtherProject(Exception):
    def __init__(self, comment_id: str, owner: Owner) -> None:
        super().__init__(comment_id, owner)
        self.comment_id = comment_id
        self.owner = owner
```

- [ ] In `unlit/modules/board/application/services/comment_service.py`, add `CommentInOtherProject` and `CommentNotFound` to the errors import. Add this method after `list_comments`:

```python
    def delete(self, cwd: Path, comment_id: str) -> Comment:
        project = self._project(cwd)
        comment = self._comments.get(comment_id)
        if comment is None:
            raise CommentNotFound(comment_id)
        owner = self._cards.owner(comment.entity_id)
        if owner is not None and owner.id != project.id:
            raise CommentInOtherProject(comment_id, owner)
        self._comments.delete(comment_id)
        return comment
```

- [ ] Append to `unlit/modules/board/contract/commands.py`:

```python
@dataclass(frozen=True)
class DeleteComment:
    cwd: Path
    comment_id: str
```

- [ ] In `unlit/modules/board/contract/results.py`, add these after `class Blank`:

```python
@dataclass(frozen=True)
class Erased:
    comment: Comment


@dataclass(frozen=True)
class Unheard:
    comment_id: str


@dataclass(frozen=True)
class Overseas:
    comment_id: str
    owner: Owner
```

  and after `ListCommentsResult = ...`, add:

```python
DeleteCommentResult = Erased | Outside | Unheard | Overseas
```

- [ ] In `unlit/modules/board/contract/__init__.py`, add `DeleteComment` to the commands import, and `DeleteCommentResult`, `Erased`, `Overseas`, `Unheard` to the results import. In `__all__`, add `"DeleteComment"` after `"ListComments"`, add `"Erased"`, `"Unheard"` and `"Overseas"` after `"Blank"`, and add `"DeleteCommentResult"` after `"ListCommentsResult"`. Run: `uv run ruff check --fix unlit/modules/board/contract`.
- [ ] In `unlit/modules/board/application/controller.py`, add `DeleteComment`, `DeleteCommentResult`, `Erased`, `Overseas`, `Unheard` to the contract import, and `CommentInOtherProject`, `CommentNotFound` to the errors import. Append:

```python
    def delete_comment(self, cmd: DeleteComment) -> DeleteCommentResult:
        try:
            comment = self._comments.delete(cmd.cwd, cmd.comment_id)
        except NoCurrentProject as error:
            return Outside(error.start)
        except CommentNotFound as error:
            return Unheard(error.comment_id)
        except CommentInOtherProject as error:
            return Overseas(error.comment_id, error.owner)
        return Erased(comment)
```

- [ ] Run: `uv run ruff check --fix unlit/modules/board/application/controller.py`

### Step 2.8: Run it to see it pass

- [ ] Run: `uv run pytest tests/modules/board -q`
  Expected: all pass.

### Step 2.9: CLI rendering — failing tests

- [ ] In `tests/cli/commands/test_comments.py`, add `DeleteComment`, `Erased`, `Overseas`, `Unheard` to the contract import, and append:

```python
DELETE_REFUSALS = [
    pytest.param(Outside("/r/x"), "ProjectNotFoundError", NOT_ABOVE, id="outside every project"),
    pytest.param(Unheard("nope"), "CommentNotFoundError", "no comment with id nope", id="no comment (brd comments.py:70)"),
    pytest.param(Overseas("k9", AWAY), "CommentNotFoundError", _foreign("comment", "k9"),
                 id="a comment of another project (brd test_project_scope.py:920)"),
]


def test_a_deleted_comment_is_one_line_of_the_comment_object_in_order(client):
    shown = client(board=_board(delete_comment=lambda cmd: Erased(NOTE)))(["comment", "delete", "K"]).output
    document = json.loads(shown)
    assert (shown.count("\n"), list(document["data"]), document) == (1, KEYS, {"ok": True, "data": OBJECT})


@pytest.mark.parametrize("result, type, message", DELETE_REFUSALS)
def test_delete(client, result, type, message):
    assert client(board=_board(delete_comment=lambda cmd: result))(["comment", "delete", "K"]).output == _error(type, message)


@pytest.mark.parametrize("flag", FLAGS)
def test_pretty_delete_is_the_python_text_of_the_comment(client, flag):
    shown = client(board=_board(delete_comment=lambda cmd: Erased(NOTE)))(["comment", "delete", "K", flag]).output
    assert shown == str(OBJECT) + "\n"


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, type, message", DELETE_REFUSALS)
def test_a_pretty_refused_delete_is_one_error_line(client, flag, result, type, message):
    shown = client(board=_board(delete_comment=lambda cmd: result))(["comment", "delete", "K", flag]).output
    assert shown == f"Error ({type}): {message}\n"


def test_delete_sends_the_resolved_working_directory_and_the_id(client, tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    board = _board(delete_comment=Mock(return_value=Erased(NOTE)))
    client(board=board)(["comment", "delete", "K"])
    assert board.delete_comment.call_args.args == (DeleteComment(tmp_path.resolve(), "K"),)


def test_delete_without_an_id_does_not_ask_the_controller(client):
    board = _board()
    result = client(board=board)(["comment", "delete"])
    assert ("Missing argument" in _plain(result.output), board.delete_comment.called) == (True, False)


def test_the_comment_group_lists_add_list_and_delete_in_order(client):
    shown = _plain(client()(["comment", "--help"]).output)
    assert shown.index("Add a comment.") < shown.index("List comments, oldest first.") < shown.index("Delete a comment.")


def test_delete_help_explains_its_argument(client):
    shown = _plain(client()(["comment", "delete", "--help"]).output)
    assert ("Delete a comment." in shown, "Comment id." in shown, "COMMENT_ID" in shown, "--pretty" in shown) == (True, True, True, True)
```

- [ ] In `tests/cli/commands/test_board.py`, after `test_pretty_show_of_an_issue_is_brds_issue_text`, append:

```python
COMMENT_LINES = "claude · 2026-11-28 20:10\n  line one\n  line two\nme · 2026-11-29 08:00\n  hi"


def _talked(*comments: Comment, description: str | None = None, status: str = "todo", blockers: tuple[Blocker, ...] = ()) -> Shown:
    return Shown(CardDetail(replace(C, description=description), (), HOME, status, blockers, comments))


def _discussed(*comments: Comment, body: str | None = None, blocks: tuple[BlockedCard, ...] = ()) -> Viewed:
    return Viewed(IssueDetail(replace(ISSUE, body=body), AWAY, blocks, comments))


@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, shown", [
    pytest.param(_talked(NOTE, SECOND, description="Why."), f"{HEAD}\n\nWhy.\n\n── comments ──\n{COMMENT_LINES}",
                 id="a card's description, then its comments (brd test_pretty.py:4)"),
    pytest.param(_talked(SECOND), f"{HEAD}\n\n── comments ──\nme · 2026-11-29 08:00\n  hi",
                 id="a card with no description, the comments after one empty line"),
    pytest.param(_talked(SECOND, status="blocked", blockers=(_b("b2", "card", HOME, "Blocker"),)),
                 f"{HELD_HEAD}\nblocked by: [[Blocker]] (card)\n\n── comments ──\nme · 2026-11-29 08:00\n  hi",
                 id="a card's blocker line, then its comments"),
    pytest.param(_talked(replace(SECOND, body="see [[ghost]]")), f"{HEAD}\n\n── comments ──\nme · 2026-11-29 08:00\n  see [[ghost]]",
                 id="a comment body printed raw, links not rendered"),
    pytest.param(_discussed(NOTE, SECOND, body="Why."), f"{ISSUE_HEAD}\n\nWhy.\n\n── comments ──\n{COMMENT_LINES}",
                 id="an issue's body, then its comments (brd test_pretty.py:10)"),
    pytest.param(_discussed(SECOND), f"{ISSUE_HEAD}\n\n── comments ──\nme · 2026-11-29 08:00\n  hi",
                 id="an issue with no body, the comments after one empty line"),
    pytest.param(_discussed(SECOND, blocks=(BlockedCard("a1", "Work"),)),
                 f"{ISSUE_HEAD}\nblocks: [[Work]]\n\n── comments ──\nme · 2026-11-29 08:00\n  hi",
                 id="an issue's blocks line, then its comments"),
])
def test_pretty_show_ends_with_the_comments_section(client, flag, result, shown):
    assert client(board=_board(show=lambda cmd: result))(["show", "X", flag]).output == shown + "\n"
```

  `HEAD`, `HELD_HEAD`, `HOME`, `_b`, `ISSUE`, `ISSUE_HEAD`, `FLAGS`, `NOTE`, `SECOND` and `BlockedCard` already exist in that file, the last three since Task 1. The existing `show --pretty` rows have no comments, and they keep pinning that "no comments, text unchanged".

### Step 2.10: Acceptance — failing tests

- [ ] Append to `tests/acceptance/test_comments.py`:

```python
def test_comment_delete_answers_the_comment_and_it_is_gone(client, home, card):
    before = _data(client(["show", card]))
    comment = _data(client(["comment", "add", card, "first"]))
    deleted = _data(client(["comment", "delete", comment["id"]]))
    after = _data(client(["show", card]))
    assert (deleted, _data(client(["comment", "list", card])), after["comments"], after["updated_at"]) == (
        comment, [], [], before["updated_at"])


def test_comment_delete_of_an_unknown_id_is_refused(client, home):
    assert _error(client(["comment", "delete", "nope"])) == {"type": "CommentNotFoundError", "message": "no comment with id nope"}


def test_comment_delete_of_another_projects_comment_is_refused_and_deletes_nothing(client, settings, home, away):
    message = f"no comment with id k-foreign in this project; it belongs to project away ({away['project']['id']})"
    assert (_error(client(["comment", "delete", "k-foreign"])), _sql(settings, "SELECT id FROM comments")) == (
        {"type": "CommentNotFoundError", "message": message}, [("k-foreign",)])


@pytest.mark.parametrize("deleted, left, gone", [
    pytest.param(["delete", "{child}"], ["card", "issue"], ["child"], id="a card (brd test_comments.py:58)"),
    pytest.param(["delete", "{card}", "--cascade"], ["issue"], ["card", "child"], id="its parent with --cascade"),
    pytest.param(["delete", "{issue}"], ["card", "child"], ["issue"], id="the issue"),
])
def test_a_deleted_entity_takes_its_comments(client, settings, home, deleted, left, gone):
    card = _data(client(["add", "--title", "Work"]))["id"]
    child = _data(client(["add", "--title", "Child", "--parent", card]))["id"]
    issue = _data(client(["issue", "open", "--title", "Q"]))["id"]
    ids = {name: _data(client(["comment", "add", target, name]))["id"] for name, target in (("card", card), ("child", child),
                                                                                             ("issue", issue))}
    _data(client([arg.format(card=card, child=child, issue=issue) for arg in deleted]))
    refused = [_error(client(["comment", "delete", ids[name]]))["type"] for name in gone]
    assert (sorted(body for (body,) in _sql(settings, "SELECT body FROM comments")), refused) == (
        left, ["CommentNotFoundError"] * len(gone))
```

  The test makes its own card and does not request the `card` fixture. A card that has children is refused without
  `--cascade`, so the first row deletes the child, which has none. Each row names the comments `left` in the store and the ones `gone`, so a `comment delete` of a gone one must answer `CommentNotFoundError`.

- [ ] Also append to `tests/acceptance/test_comments.py`:

```python
def test_comment_delete_outside_every_project_is_refused(client, tmp_path: Path, monkeypatch, home):
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    monkeypatch.chdir(outside)
    assert _error(client(["comment", "delete", "X"]))["type"] == "ProjectNotFoundError"


def test_pretty_show_of_a_card_ends_with_its_comments(client, home, card):
    _data(client(["comment", "add", card, "hi", "--author", "me"]))
    lines = _shown(client(["show", card, "--human"])).split("\n")
    marker = lines.index("── comments ──")
    assert (lines[marker - 1], re.fullmatch(r"me · \d{4}-\d\d-\d\d \d\d:\d\d", lines[marker + 1]) is not None, lines[marker + 2:]) == (
        "", True, ["  hi", ""])


def test_pretty_show_of_an_issue_ends_with_its_comments(client, home):
    issue = _data(client(["issue", "open", "--title", "Q", "--body", "Why."]))["id"]
    _data(client(["comment", "add", issue, "thoughts", "--author", "claude"]))
    shown = _shown(client(["show", issue, "--pretty"]))
    opening = f"Q  [open]  ({issue})\n\nWhy.\n\n── comments ──\nclaude · "
    assert (shown.startswith(opening), shown.endswith("\n  thoughts\n")) == (True, True)


def test_pretty_comment_delete_is_the_python_text_of_the_comment(client, home, card):
    comment = _data(client(["comment", "add", card, "hi"]))
    shown = _shown(client(["comment", "delete", comment["id"], "--pretty"]))
    assert (shown.startswith(f"{{'id': '{comment['id']}'"), shown.count("\n")) == (True, 1)
```

### Step 2.11: Run them to see them fail

- [ ] Run: `timeout 600 uv run pytest tests/cli tests/acceptance/test_comments.py -q`
  Expected: the new rendering tests fail. The `delete` tests fail with `AttributeError` on the `Mock` spec, or a usage error because `No such command 'delete'`. The pretty `show` rows fail with the text missing the section. The new acceptance tests fail with exit 2 (`No such command 'delete'`) or with no `── comments ──` line (`ValueError` from `index`).

### Step 2.12: CLI — implement

- [ ] In `unlit/cli/commands/comments.py`, add `DeleteComment`, `Erased`, `Overseas`, `Unheard` to the contract import. After `_Pretty = ...`, add:

```python
_CommentId = typer.Argument(..., metavar="COMMENT_ID", help="Comment id.")
```

  and after `list_comments` (before `_elsewhere`), add:

```python
@app.command(name="delete")
def delete(ctx: typer.Context, comment_id: str = _CommentId, pretty: bool = _Pretty) -> None:
    """Delete a comment."""
    match board_controller(ctx).delete_comment(DeleteComment(Path.cwd().resolve(), comment_id)):
        case Erased(comment):
            render(comment_dict(comment), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Unheard(missing_id):
            refuse("CommentNotFoundError", f"no comment with id {missing_id}", pretty=pretty)
        case Overseas(foreign_id, owner):
            refuse("CommentNotFoundError", _elsewhere("comment", foreign_id, owner), pretty=pretty)
```

- [ ] In `unlit/cli/commands/board.py`, in both `_described` and `_issue_text`, insert directly before `return "\n".join(parts)`:

```python
    if detail.comments:
        parts += ["", "── comments ──", *comment_lines(detail.comments)]
```

  `comment_lines` is defined later in the same module, which is fine at call time.

### Step 2.13: Run them to see them pass

- [ ] Run: `timeout 600 uv run pytest tests/cli tests/acceptance tests/modules -q`
  Expected: all pass.

### Step 2.14: The gates

- [ ] Run: `uv run ruff check && uv run xarch check --strict && timeout 600 uv run pytest -q`
  Expected: all clean.
- [ ] If `xarch check --strict` reports a violation, follow its `fix:` and `hint:` lines; do not weaken a check. `no-duplicates` between `DbCommentRepo.delete` and `DbCardRepo.unblock` was probed before planning and is not reported. If a later xarch version reports it, follow its `fix:` line. Re-run the gates.
- [ ] Run once, advisory: `git diff --name-only HEAD | uv run xarch review --files-from - --pieces --format json`. If it exits 2 because no key is set, skip it.

### Step 2.15: Commit

- [ ] Run:

```bash
git add unlit/modules/board/domain/errors.py unlit/modules/board/application unlit/modules/board/adapters/db_comment_repo.py \
  unlit/modules/board/contract unlit/cli/commands/comments.py unlit/cli/commands/board.py tests/fakes/fake_comment_repo.py \
  tests/modules/board tests/cli tests/acceptance/test_comments.py
git commit -m "feat: unlit comment delete, a comment of the current project answered as it was, and show --pretty ends with brd's comments section"
```
<!-- task-pipeline: validated -->
