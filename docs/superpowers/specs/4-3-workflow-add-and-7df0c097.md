# 4.3 workflow: add and list a card's comments — design spec

Card `7df0c097-4982-4025-8bc9-22c4748a9dc6`, plan key `bootstrap-untangle/comments`. Parent spec:
`docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md` on the local branch `docs/bootstrap-untangle-spec`
(not in this worktree; read it with `git show docs/bootstrap-untangle-spec:<path>`). Parent plan:
`docs/superpowers/plans/2026-12-27-bootstrap-untangle.md` on the same branch, section `` `comments` `` (plan lines
250–257) and "Rules that bind every task" (plan lines 66–79). Where this spec and the parent plan differ, the card is
right.

## Goal

`workflow`'s controller answers two new use cases as `Result` values: `AddCardComment` (add one comment to a card of the
board of an absolute repository) and `ListCardComments` (every comment of such a card, oldest first). They are the
fourth and fifth of the six board use cases of parent §5.2 (parent lines 279–314, table rows 290–291) that let `runs`
reach the board through `workflow` (parent D2, lines 179–205; requirement `R-BOARD`, parent line 47). Their
integration tables are the part of `R-TESTS` (parent line 49) that this card owns. The card builds on 4.1 (`ReadCard`,
`369bc657`) and 4.2 (`ReadCardTree`/`ReadBoardRoots`, HEAD `bd76f853`), whose shape it copies twice.

## Inherited constraints

- Every method of `BoardService` requires an absolute `repo` with `required_repo`, then asks the port, so none is a
  plain forward and the guard `pass-through` reports none (parent §5.2, lines 281–283).
- `AddCardComment(repo, card_id, body, author)` answers
  `AddCardCommentResult = CardCommentAdded(comment_id) | BoardRefused | StepRefused`; `ListCardComments(repo, card_id)`
  answers `ListCardCommentsResult = CardCommentsListed(comments) | BoardRefused | StepRefused` (parent §5.2 table,
  lines 290–291).
- `BoardRefused(message, error_type)` carries both fields of `workflow`'s `BoardError` (parent §5.2, line 294); it
  exists since 4.1 and is reused, not redefined. `BoardFailed` is not touched.
- `BoardComment` joins `Card` and `CardNode` in `workflow/domain/published.py` (parent §5.2, line 299).
- The controller already takes `board=BoardService`, and both construction sites already pass it (parent §5.2,
  lines 300–301; done by 4.1). No wiring change.
- Every new `Result` of `workflow` has its integration table (`R-TESTS`, parent line 49; D2 consequences, parent
  lines 196–198: `guards.scenario-coverage`). The id of a new comment is generated, so a standalone test reads the
  comment back (plan line 256; card).
- Neither use case takes the board's write lock: the caller holds it, as today (card). The lock is the next card
  (plan lines 259–266).
- Project rules (`CLAUDE.md`, `AGENTS.md`, plan lines 66–79): no `#` comments in `unlit/` or `tests/`; docstrings
  state the contract only; tests run real code, only edges faked; nothing added to `tests/fakes/`;
  `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml` and `tests/recordings/`
  untouched; no existing test edited; new tests written first; `uv run xarch where <path>` before creating a file; the
  three gates (`uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`) green with this card alone;
  at most 300 changed lines (`git diff -M --numstat`), and a change that would pass it stops and says so.

## Observable behaviour

### Contract (`unlit/modules/workflow/contract/`)

- `AddCardComment(repo: Path, card_id: str, body: str, author: str)` and `ListCardComments(repo: Path, card_id: str)`:
  frozen dataclasses in `commands.py`, after `ReadBoardRoots`, shaped like `ReadCard`. The docstring of
  `AddCardComment` says it is **not safe to repeat**: a second call with the same fields adds a second comment with a
  new id. `ListCardComments`' docstring says it writes nothing.
- `CardCommentAdded(comment_id: str)` and `CardCommentsListed(comments: tuple[BoardComment, ...])`: frozen dataclasses
  in `results.py`, after `BoardRootsRead`. `comments` is a tuple (so it compares equal to a tuple literal), oldest
  first; `()` for a card with no comment.
- `AddCardCommentResult = CardCommentAdded | BoardRefused | StepRefused` and
  `ListCardCommentsResult = CardCommentsListed | BoardRefused | StepRefused` in `results.py`, each with a docstring
  like `ReadCardResult`'s.
- `BoardComment` is re-exported by `unlit/modules/workflow/domain/published.py`
  (`from unlit.modules.workflow.domain.board import BoardComment as BoardComment`) and imported from there by
  `results.py` and `contract/__init__.py` (the contract may import `domain/published` only).
- All new names (`AddCardComment`, `ListCardComments`, `CardCommentAdded`, `CardCommentsListed`,
  `AddCardCommentResult`, `ListCardCommentsResult`, `BoardComment`) are imported in `contract/__init__.py` and listed
  in its `__all__`, import blocks kept sorted for ruff.

`BoardComment` is the existing pydantic model of `domain/board.py` (`id`, `body`, `author`, extra keys ignored). It is
not changed.

### `WorkflowController.add_card_comment(cmd: AddCardComment) -> AddCardCommentResult`

1. `repo` not an absolute path (relative, empty, blank, not a `str`/`Path`): `StepRefused` with the text of
   `required_repo(cmd.repo, "add_card_comment")`'s `ValueError`, e.g.
   `StepRefused("add_card_comment needs an absolute path for repo, got PosixPath('repo')")`. The board is not asked and
   no comment is written.
2. The board adds the comment: `CardCommentAdded(comment_id)`, the id the board generated (a non-empty text). The body
   is stored exactly as given, with leading and trailing whitespace, inner newlines and non-ASCII text kept; the author
   is stored as given. A later `list_card_comments` of the same card shows it as its newest comment.
3. Not safe to repeat: two calls with the same fields answer two different ids, and the card then lists two comments.
4. The board raises `workflow`'s `BoardError`: `BoardRefused(error.message, error.error_type)`. The texts come from
   the adapter (`adapters/board_module_board.py:139-155` and its helpers at the end of the file); the ones the tests pin:
   - unknown card: `BoardRefused("no entity with id <id>", "EntityNotFoundError")` (the adapter's `_nowhere`; this
     differs from `read_card_tree`'s `CardNotFoundError` text);
   - blank body (empty or whitespace only): `BoardRefused("comment body is empty", "EmptyCommentError")`, nothing
     written;
   - folder with no registered project: `BoardRefused("no registered project at or above <folder>; run `unlit init`
     there", "ProjectNotFoundError")`.
   Others pass through the same way (`NoAuthorError`, `NotCommentableError`, a foreign entity's not-found error).
5. Any other exception propagates unchanged. No lock is taken.

### `WorkflowController.list_card_comments(cmd: ListCardComments) -> ListCardCommentsResult`

1. `repo` not absolute: `StepRefused` with `required_repo(cmd.repo, "list_card_comments")`'s message, e.g.
   `StepRefused("list_card_comments needs an absolute path for repo, got PosixPath('repo')")`. The board is not asked.
2. The board answers: `CardCommentsListed(tuple(comments))`, one `BoardComment(id, body, author)` per comment of that
   card only, oldest first (the board orders by `created_at`, then insertion; under the frozen test clock insertion
   order decides). A card with no comment: `CardCommentsListed(())`.
3. `BoardError`: `BoardRefused(error.message, error.error_type)`; an unknown card is
   `BoardRefused("no entity with id <id>", "EntityNotFoundError")`.
4. Any other exception propagates. No lock, no write.

### `BoardService.comment_add(repo: object, card_id: str, body: str, author: str) -> str` and `BoardService.comment_list(repo: object, card_id: str) -> list[BoardComment]`

Beside `roots`. Each requires an absolute `repo` with `required_repo(repo, "add_card_comment")` /
`required_repo(repo, "list_card_comments")` (raising its `ValueError` before the port is asked), then answers
`self._board.comment_add(card_id, body, author=author, repo_dir=Path(<stripped text>))` /
`self._board.comment_list(card_id, repo_dir=Path(<stripped text>))`. `BoardError` propagates. Docstrings follow
`show`'s; `comment_add`'s says it is not safe to repeat and takes no lock. `BoardPort` and the adapter already declare
and implement both calls and are not changed.

### Must not change

Every existing use case of `WorkflowController`, every existing `Result` union, `BoardComment`, `BoardPort`, the board
adapter, `BoardService.show`/`tree`/`roots`, `wired.py`, `bootstrap/app.py`. No existing test is edited.

## Tests

Two new files, written first, tier **integration**: they mirror `application/controller.py`, run the real controller
over the real board in the sandbox via `wired(cards=[...])` of `tests/modules/workflow/application/wired.py`, and
`guards.scenario-coverage` wants exactly these names for the two new unions. Shape of each: module docstring; one
`@pytest.mark.parametrize("given, when, then", [pytest.param(..., id=...)])` table with a row for every variant of the
result, modelled on `test_read_card_tree.py` / `test_set_card_status.py`; body `w = wired(cards=given)` then
`assert w.workflow.<method>(when) == then`. Cards use canonical UUID ids (`str(UUID(int=n))`) in a range no other
workflow application test uses (201–204, 301–30x and the roots file's are taken): use 431–439 for the add file and
441–449 for the list file. `ABSENT` is an id from that range given to no card.

Comment ids are generated by the counting `FakeIdSource` of `wired()`; no table row hard-codes one. Rows whose answer
holds a generated id are standalone tests that take the id from the answer and read the comment back.

### `tests/modules/workflow/application/test_add_card_comment.py`

Given: `CARD` (`todo`) and `OTHER` (`todo`).

Table (`given, when, then`):

| id | when | then |
|---|---|---|
| an unknown card is refused with the board's message and type | `AddCardComment(REPO, ABSENT, "note", "ana")` | `BoardRefused(f"no entity with id {ABSENT}", "EntityNotFoundError")` |
| a blank body is refused | `AddCardComment(REPO, CARD, "  \n ", "ana")` | `BoardRefused("comment body is empty", "EmptyCommentError")` |
| a folder with no project is refused | `AddCardComment(SANDBOX / "elsewhere", CARD, "note", "ana")` | `BoardRefused(f"no registered project at or above {ELSEWHERE}; run `unlit init` there", "ProjectNotFoundError")` |
| a relative repo is refused before the board | `AddCardComment(Path("repo"), CARD, "note", "ana")` | `StepRefused("add_card_comment needs an absolute path for repo, got PosixPath('repo')")` |

Standalone tests:

- `test_a_comment_is_added_and_read_back_with_its_body_kept_exactly`: add
  `AddCardComment(REPO, CARD, "  first line\nsecond line — ü  ", "ana")`; assert the answer is a `CardCommentAdded` with
  a non-empty `comment_id`; assert
  `list_card_comments(ListCardComments(REPO, CARD)) == CardCommentsListed((BoardComment(id=added.comment_id, body="  first line\nsecond line — ü  ", author="ana"),))`
  and that `OTHER` lists `()`.
- `test_adding_the_same_comment_twice_adds_two_comments`: add the same command twice; the two ids differ; the card lists
  both, in the order added, with those ids.
- A refused row leaves the card with no comment: in the blank-body test or a standalone one, after the refusal
  `list_card_comments` of `CARD` is `CardCommentsListed(())`.
- `test_an_absolute_repo_given_as_text_is_accepted`: `AddCardComment(str(REPO), CARD, "note", "ana")` answers
  `CardCommentAdded`.

### `tests/modules/workflow/application/test_list_card_comments.py`

Given: `CARD`, `QUIET` and `OTHER` (all `todo`). Comments are seeded through the real board edge,
`w.app.workflow_board.comment_add(card_id, body, author=..., repo_dir=REPO)`, which returns each new id (as
`wired._boarded` uses `workflow_board.set_status`).

Table (`given, when, then`), all rows needing no seeded comment:

| id | when | then |
|---|---|---|
| a card with no comment lists none | `ListCardComments(REPO, QUIET)` | `CardCommentsListed(())` |
| an unknown card is refused with the board's message and type | `ListCardComments(REPO, ABSENT)` | `BoardRefused(f"no entity with id {ABSENT}", "EntityNotFoundError")` |
| a folder with no project is refused | `ListCardComments(SANDBOX / "elsewhere", CARD)` | `BoardRefused(f"no registered project at or above {ELSEWHERE}; run `unlit init` there", "ProjectNotFoundError")` |
| a relative repo is refused before the board | `ListCardComments(Path("repo"), CARD)` | `StepRefused("list_card_comments needs an absolute path for repo, got PosixPath('repo')")` |

Standalone test:

- `test_comments_are_listed_oldest_first_with_id_body_and_author`: seed three comments on `CARD` by two authors
  (`"first"` by `"ana"`, `"second"` by `"bo"`, `"third"` by `"ana"`) and one on `OTHER`; assert
  `list_card_comments(ListCardComments(REPO, CARD)) == CardCommentsListed((BoardComment(id=first_id, body="first", author="ana"), BoardComment(id=second_id, ...), BoardComment(id=third_id, ...)))`
  — `OTHER`'s comment absent.

Exact literal values the board produces (the "elsewhere" message after symlinks are resolved, the order of comments)
are confirmed by running the two new files once; the assertion stays a literal equality. If the board lists comments
in a different order than added, that is reported, not worked around by sorting.

Why no unit test of `BoardService`: as in 4.1 and 4.2, the service is reached through the controller; the card names
only the two integration files. If `uv run xarch check --strict` objects, that is a stop condition to report.

Existing coverage guarding "must not change": the whole suite, in particular `test_read_card.py`,
`test_read_card_tree.py`, `test_read_board_roots.py`, `tests/modules/workflow/domain/test_board.py` (the model) and
`tests/modules/workflow/adapters/test_board_module_board.py` (the adapter's comment calls).

## Error paths summary

| condition | `add_card_comment` | `list_card_comments` |
|---|---|---|
| `repo` relative, empty, blank or not a path | `StepRefused(<required_repo message, "add_card_comment">)`, board not asked | `StepRefused(<…, "list_card_comments">)`, board not asked |
| card id unknown | `BoardRefused("no entity with id <id>", "EntityNotFoundError")` | same |
| no registered project at or above `repo` | `BoardRefused(<board message>, "ProjectNotFoundError")` | same |
| blank body | `BoardRefused("comment body is empty", "EmptyCommentError")` | — |
| no author and none configured, not commentable kind, foreign entity, any other `BoardError` | `BoardRefused(error.message, error.error_type)` | same (where the board can raise it) |
| any other exception | propagates | propagates |

## Out of scope

- `HoldBoardLock`, its results and any lock taken by these use cases — the next card (plan lines 259–266).
- The comment outbox of `runs`; `WorkflowRunsBoard`; any file of `runs` or of `bootstrap/` (parent §5.2–§5.3, plan
  lines 268–290).
- Deleting a comment; comments on issues; any change to `BoardComment`, `BoardPort`, the board adapter, `wired.py`,
  or the use cases of 4.1/4.2.

## Hand-off notes for the planner

- Files (8): `contract/commands.py`, `contract/results.py`, `contract/__init__.py`, `domain/published.py`,
  `application/services/board_service.py`, `application/controller.py`, and the two new tests. Estimate ~200 lines.
- One task is enough: both tables, the contract, the service methods and the controller methods are small and land
  together; git show `bd76f853` is the template. (Two tasks — add, then list — are acceptable if each is green alone;
  the add file's read-back needs `list_card_comments`, so list would come first.)
- `add_card_comment` / `list_card_comments` follow `read_card` (`controller.py:375-390`); `BoardError` (of
  `workflow.domain.errors`), `StepRefused`, `BoardRefused` and `required_repo` are already imported there.
- Run `uv run xarch where` for both new test paths before creating them.
- Review focus candidates: a body with surrounding whitespace, newlines and non-ASCII kept byte for byte; a blank body
  refused and nothing written; a repeated add giving two ids; comments of another card not listed;
  `CardCommentsListed.comments` built as a tuple, not a list; an absolute `repo` given as `str` accepted.
