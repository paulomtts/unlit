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
