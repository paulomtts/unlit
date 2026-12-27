STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# 4.3 workflow: add and list a card's comments — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `WorkflowController.add_card_comment(AddCardComment(repo, card_id, body, author))` adds one comment to a card
and answers `CardCommentAdded | BoardRefused | StepRefused`, and
`WorkflowController.list_card_comments(ListCardComments(repo, card_id))` answers every comment of a card, oldest first,
as `CardCommentsListed | BoardRefused | StepRefused`.

**Architecture:** The existing `BoardService` (4.1, 4.2) gains `comment_add` and `comment_list`: each requires an
absolute `repo` with `required_repo`, then asks `BoardPort.comment_add` / `BoardPort.comment_list`. The controller
validates `repo` itself (a `ValueError` becomes `StepRefused`), calls the service, wraps the answer (the list becomes a
tuple), and turns `BoardError` into `BoardRefused(message, error_type)`. `BoardComment` is re-exported by
`domain/published.py` so the contract can name it. No wiring change, no lock taken.

**Tech Stack:** Python 3.13, frozen dataclasses, pydantic `BoardComment`, pytest (parametrized integration tables over
the real board in the sandbox through `wired()`), `uv run ruff check`, `uv run xarch check --strict`.

**Spec:** `docs/superpowers/specs/4-3-workflow-add-and-7df0c097.md` (prepended below).

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` excepted).
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- Tests run real code, only edges faked; nothing added to `tests/fakes/`.
- `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml` and `tests/recordings/` untouched.
- `wired.py`, `bootstrap/app.py`, `BoardComment`, `BoardPort`, the board adapter, `BoardService.show`/`tree`/`roots`,
  the use cases of 4.1/4.2 and every existing `Result` union are not changed. No existing test is edited.
- Neither use case takes the board's write lock.
- New tests written first; `uv run xarch where <path>` before creating a file (already run for both new test paths:
  integration tier, mirrors `application/controller.py`, may import `tests/fakes/`, `contract/`, `bootstrap/`).
- The three gates green with this card alone: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`
  (the verify step runs the suite; this card's steps run only the named files).
- At most 300 changed lines (`git diff -M --numstat`); a change that would pass it stops and says so.
- If `uv run xarch check --strict` objects to the absence of a unit test of `BoardService`, stop and report it; do not
  add one.
- If the board lists comments in a different order than added, report it; do not sort.
- No row hard-codes a generated comment id; tests take the id from the answer or from the board edge.
- Line length 140 (`ruff.toml`). An import that fits in 140 characters is one line; a longer one is one name per line
  with a trailing comma (ruff `I001`).
- Temporary files only through `tempfile` or `tmp_path`; never kill processes by name or pattern.

## Review Focus

1. A body with leading/trailing whitespace, an inner newline and non-ASCII text — stored and read back byte for byte
   (`test_a_comment_is_added_and_read_back_with_its_body_kept_exactly`).
2. A blank body (whitespace only, and empty) — `BoardRefused("comment body is empty", "EmptyCommentError")` and the card
   still lists `()` afterwards (table rows "a blank body is refused", "an empty body is refused", and
   `test_a_refused_comment_writes_nothing`).
3. The same command given twice — two different ids, both comments listed in the order added
   (`test_adding_the_same_comment_twice_adds_two_comments`).
4. Comments of another card — never listed with this card's (`OTHER`'s comment interleaved in
   `test_comments_are_listed_oldest_first_with_id_body_and_author`; `OTHER` lists `()` in the add read-back test).
5. `repo` as an absolute `str`, and as something that is not a path (`None`) or blank — the `str` is accepted
   (`test_an_absolute_repo_given_as_text_is_accepted`), `None` / `"  "` answer `StepRefused` with `required_repo`'s
   text (rows "a repo that is no path is refused before the board", "a blank repo is refused before the board").
   `CardCommentsListed.comments` is a tuple: every list assertion compares with a tuple literal, so a list would fail.

Values confirmed by a probe run while planning (scratch test, deleted): with two cards given (ids 431, 432) the first
comment id the board draws is `00000000-0000-0000-0000-000000000002` (not hard-coded anywhere); `comment_list` answers
oldest first in the order added, another card's comment excluded; body `"  a\nb — ü  "` comes back unchanged; an
unknown card is `no entity with id <id>` / `EntityNotFoundError` for both calls; `""` and `"  \n "` are both
`comment body is empty` / `EmptyCommentError` and write nothing; `SANDBOX / "elsewhere"` is
`no registered project at or above <SANDBOX>/elsewhere; run \`unlit init\` there` / `ProjectNotFoundError`, printed as
`SANDBOX / "elsewhere"` prints (no symlink difference).

---

## The spec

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

---

## File structure

| File | Change | Responsibility |
|---|---|---|
| `tests/modules/workflow/application/test_add_card_comment.py` | create | integration table of `AddCardCommentResult` + standalone read-back tests |
| `tests/modules/workflow/application/test_list_card_comments.py` | create | integration table of `ListCardCommentsResult` + ordering test |
| `unlit/modules/workflow/domain/published.py` | modify (1 line) | re-export `BoardComment` |
| `unlit/modules/workflow/contract/commands.py` | modify | `AddCardComment`, `ListCardComments` after `ReadBoardRoots` |
| `unlit/modules/workflow/contract/results.py` | modify | `CardCommentAdded`, `CardCommentsListed`, the two unions |
| `unlit/modules/workflow/contract/__init__.py` | modify | import and list the seven new names |
| `unlit/modules/workflow/application/services/board_service.py` | modify | `comment_add`, `comment_list` |
| `unlit/modules/workflow/application/controller.py` | modify | `add_card_comment`, `list_card_comments` |

One task: the two tables share the contract, the service and the controller, and the add file's read-back needs
`list_card_comments`. Expected size about 277 changed lines (measured by a dry run while planning).

---

### Task 1: `AddCardComment` and `ListCardComments` through `BoardService` and the controller

**Files:**
- Create: `tests/modules/workflow/application/test_add_card_comment.py`
- Create: `tests/modules/workflow/application/test_list_card_comments.py`
- Modify: `unlit/modules/workflow/domain/published.py:3` (after the `CardNode` re-export)
- Modify: `unlit/modules/workflow/contract/commands.py:168` (after `class ReadBoardRoots`)
- Modify: `unlit/modules/workflow/contract/results.py:4` (import) and after `class BoardRootsRead` (line ~229) and after
  `ReadBoardRootsResult` (line ~279)
- Modify: `unlit/modules/workflow/contract/__init__.py` (three import blocks and `__all__`)
- Modify: `unlit/modules/workflow/application/services/board_service.py` (import, class docstring, two methods at the end)
- Modify: `unlit/modules/workflow/application/controller.py:16-81` (contract import) and the end of the class (after
  `read_board_roots`, line ~423)

**Interfaces:**
- Consumes (existing, unchanged):
  - `required_repo(value: object, use_case: str) -> str` (`unlit/modules/workflow/application/logic/repository_git.py`),
    raises `ValueError(f"{use_case} needs an absolute path for repo, got {value!r}")`.
  - `BoardPort.comment_add(card_id: str, body: str, *, author: str = "unlit", repo_dir: Path | None = None) -> str`
    and `BoardPort.comment_list(card_id: str, *, repo_dir: Path | None = None) -> list[BoardComment]`.
  - `BoardComment(id: str, body: str, author: str)` in `unlit/modules/workflow/domain/board.py`.
  - `BoardError(message, error_type=...)` with `.message` and `.error_type` (`unlit/modules/workflow/domain/errors.py`),
    `BoardRefused(message: str, error_type: str | None)` and `StepRefused(message: str)` in `contract/results.py`.
  - Tests: `wired(cards=...) -> Wired` and `REPO` from `tests/modules/workflow/application/wired.py`; `SANDBOX` from
    `tests/fakes/edges.py`; `w.app.workflow_board` is the real board adapter (a `BoardPort`).
- Produces:
  - `AddCardComment(repo: Path, card_id: str, body: str, author: str)`, `ListCardComments(repo: Path, card_id: str)`.
  - `CardCommentAdded(comment_id: str)`, `CardCommentsListed(comments: tuple[BoardComment, ...])`.
  - `AddCardCommentResult = CardCommentAdded | BoardRefused | StepRefused`,
    `ListCardCommentsResult = CardCommentsListed | BoardRefused | StepRefused`.
  - `BoardService.comment_add(repo: object, card_id: str, body: str, author: str) -> str`,
    `BoardService.comment_list(repo: object, card_id: str) -> list[BoardComment]`.
  - `WorkflowController.add_card_comment(cmd: AddCardComment) -> AddCardCommentResult`,
    `WorkflowController.list_card_comments(cmd: ListCardComments) -> ListCardCommentsResult`.
  - All seven new contract names exported from `unlit.modules.workflow.contract`.

- [ ] **Step 1: Write the failing test of `list_card_comments`**

Create `tests/modules/workflow/application/test_list_card_comments.py` with exactly:

```python
"""Integration: every comment of one card of the board of an absolute repository, oldest first, listed through the
controller and answered as a result."""

from pathlib import Path
from uuid import UUID

import pytest

from tests.fakes.edges import SANDBOX
from tests.modules.workflow.application.wired import REPO, wired
from unlit.modules.workflow.contract import BoardComment, BoardRefused, Card, CardCommentsListed, ListCardComments, StepRefused

CARD, QUIET, OTHER, ABSENT = (str(UUID(int=number)) for number in range(441, 445))
CARDS = (
    Card(id=CARD, title="Card", status="todo"),
    Card(id=QUIET, title="Quiet", status="todo"),
    Card(id=OTHER, title="Other", status="todo"),
)
ELSEWHERE = SANDBOX / "elsewhere"


@pytest.mark.parametrize("given, when, then", [
    pytest.param(CARDS, ListCardComments(REPO, QUIET), CardCommentsListed(()),
                 id="a card with no comment lists none"),
    pytest.param(CARDS, ListCardComments(REPO, ABSENT), BoardRefused(f"no entity with id {ABSENT}", "EntityNotFoundError"),
                 id="an unknown card is refused with the board's message and type"),
    pytest.param(CARDS, ListCardComments(ELSEWHERE, CARD),
                 BoardRefused(f"no registered project at or above {ELSEWHERE}; run `unlit init` there", "ProjectNotFoundError"),
                 id="a folder with no project is refused"),
    pytest.param(CARDS, ListCardComments(Path("repo"), CARD),
                 StepRefused("list_card_comments needs an absolute path for repo, got PosixPath('repo')"),
                 id="a relative repo is refused before the board"),
    pytest.param(CARDS, ListCardComments("  ", CARD),
                 StepRefused("list_card_comments needs an absolute path for repo, got '  '"),
                 id="a blank repo is refused before the board"),
])
def test_list_card_comments(given, when, then):
    w = wired(cards=given)

    assert w.workflow.list_card_comments(when) == then


def test_comments_are_listed_oldest_first_with_id_body_and_author():
    w = wired(cards=CARDS)
    board = w.app.workflow_board
    first = board.comment_add(CARD, "first", author="ana", repo_dir=REPO)
    board.comment_add(OTHER, "not this card's", author="ana", repo_dir=REPO)
    second = board.comment_add(CARD, "second", author="bo", repo_dir=REPO)
    third = board.comment_add(CARD, "third", author="ana", repo_dir=REPO)

    assert w.workflow.list_card_comments(ListCardComments(REPO, CARD)) == CardCommentsListed((
        BoardComment(id=first, body="first", author="ana"),
        BoardComment(id=second, body="second", author="bo"),
        BoardComment(id=third, body="third", author="ana"),
    ))
```

- [ ] **Step 2: Write the failing test of `add_card_comment`**

Create `tests/modules/workflow/application/test_add_card_comment.py` with exactly:

```python
"""Integration: one comment added to a card of the board of an absolute repository through the controller, answered as
a result, and read back through the controller."""

from pathlib import Path
from uuid import UUID

import pytest

from tests.fakes.edges import SANDBOX
from tests.modules.workflow.application.wired import REPO, wired
from unlit.modules.workflow.contract import (
    AddCardComment,
    BoardComment,
    BoardRefused,
    Card,
    CardCommentAdded,
    CardCommentsListed,
    ListCardComments,
    StepRefused,
)

CARD, OTHER, ABSENT = (str(UUID(int=number)) for number in range(431, 434))
CARDS = (Card(id=CARD, title="Card", status="todo"), Card(id=OTHER, title="Other", status="todo"))
ELSEWHERE = SANDBOX / "elsewhere"
BODY = "  first line\nsecond line — ü  "


@pytest.mark.parametrize("given, when, then", [
    pytest.param(CARDS, AddCardComment(REPO, ABSENT, "note", "ana"),
                 BoardRefused(f"no entity with id {ABSENT}", "EntityNotFoundError"),
                 id="an unknown card is refused with the board's message and type"),
    pytest.param(CARDS, AddCardComment(REPO, CARD, "  \n ", "ana"), BoardRefused("comment body is empty", "EmptyCommentError"),
                 id="a blank body is refused"),
    pytest.param(CARDS, AddCardComment(REPO, CARD, "", "ana"), BoardRefused("comment body is empty", "EmptyCommentError"),
                 id="an empty body is refused"),
    pytest.param(CARDS, AddCardComment(ELSEWHERE, CARD, "note", "ana"),
                 BoardRefused(f"no registered project at or above {ELSEWHERE}; run `unlit init` there", "ProjectNotFoundError"),
                 id="a folder with no project is refused"),
    pytest.param(CARDS, AddCardComment(Path("repo"), CARD, "note", "ana"),
                 StepRefused("add_card_comment needs an absolute path for repo, got PosixPath('repo')"),
                 id="a relative repo is refused before the board"),
    pytest.param(CARDS, AddCardComment(None, CARD, "note", "ana"),
                 StepRefused("add_card_comment needs an absolute path for repo, got None"),
                 id="a repo that is no path is refused before the board"),
])
def test_add_card_comment(given, when, then):
    w = wired(cards=given)

    assert w.workflow.add_card_comment(when) == then


def test_a_comment_is_added_and_read_back_with_its_body_kept_exactly():
    w = wired(cards=CARDS)

    added = w.workflow.add_card_comment(AddCardComment(REPO, CARD, BODY, "ana"))

    assert isinstance(added, CardCommentAdded)
    assert added.comment_id != ""
    assert w.workflow.list_card_comments(ListCardComments(REPO, CARD)) == CardCommentsListed(
        (BoardComment(id=added.comment_id, body=BODY, author="ana"),)
    )
    assert w.workflow.list_card_comments(ListCardComments(REPO, OTHER)) == CardCommentsListed(())


def test_adding_the_same_comment_twice_adds_two_comments():
    w = wired(cards=CARDS)
    command = AddCardComment(REPO, CARD, "note", "ana")

    first = w.workflow.add_card_comment(command)
    second = w.workflow.add_card_comment(command)

    assert isinstance(first, CardCommentAdded)
    assert isinstance(second, CardCommentAdded)
    assert first.comment_id != second.comment_id
    assert w.workflow.list_card_comments(ListCardComments(REPO, CARD)) == CardCommentsListed((
        BoardComment(id=first.comment_id, body="note", author="ana"),
        BoardComment(id=second.comment_id, body="note", author="ana"),
    ))


def test_a_refused_comment_writes_nothing():
    w = wired(cards=CARDS)

    refused = w.workflow.add_card_comment(AddCardComment(REPO, CARD, "  \n ", "ana"))

    assert refused == BoardRefused("comment body is empty", "EmptyCommentError")
    assert w.workflow.list_card_comments(ListCardComments(REPO, CARD)) == CardCommentsListed(())


def test_an_absolute_repo_given_as_text_is_accepted():
    w = wired(cards=CARDS)

    added = w.workflow.add_card_comment(AddCardComment(str(REPO), CARD, "note", "ana"))

    assert isinstance(added, CardCommentAdded)
    assert w.workflow.list_card_comments(ListCardComments(REPO, CARD)) == CardCommentsListed(
        (BoardComment(id=added.comment_id, body="note", author="ana"),)
    )
```

- [ ] **Step 3: Run both new files to verify they fail**

Run: `timeout 300 uv run pytest -q -p no:xdist tests/modules/workflow/application/test_add_card_comment.py tests/modules/workflow/application/test_list_card_comments.py`
Expected: FAIL at collection with
`ImportError: cannot import name 'AddCardComment' from 'unlit.modules.workflow.contract'` (and `BoardComment` /
`CardCommentsListed` / `ListCardComments` for the list file).

- [ ] **Step 4: Re-export `BoardComment` from `domain/published.py`**

In `unlit/modules/workflow/domain/published.py`, add one line between the `Adoption` and `Card` re-exports so the
block reads:

```python
from unlit.modules.workflow.domain.adoption import Adoption as Adoption
from unlit.modules.workflow.domain.board import BoardComment as BoardComment
from unlit.modules.workflow.domain.board import Card as Card
from unlit.modules.workflow.domain.board import CardNode as CardNode
```

- [ ] **Step 5: Add the two commands**

In `unlit/modules/workflow/contract/commands.py`, directly after `class ReadBoardRoots` (its last line is
`    repo: Path`) and before `class DescribeWorkflows`, insert:

```python
@dataclass(frozen=True)
class AddCardComment:
    """Add one comment with `body`, by `author`, to the card `card_id` of the board of the repository at `repo`, an
    absolute path, with no lock. Not safe to repeat: a second command with the same fields adds a second comment with a
    new id."""

    repo: Path
    card_id: str
    body: str
    author: str


@dataclass(frozen=True)
class ListCardComments:
    """List every comment of the card `card_id` of the board of the repository at `repo`, an absolute path, oldest
    first, with no lock; nothing is written."""

    repo: Path
    card_id: str
```

(Keep two blank lines between top-level definitions.)

- [ ] **Step 6: Add the two results and the two unions**

In `unlit/modules/workflow/contract/results.py`:

a) Replace line 4

```python
from unlit.modules.workflow.domain.published import Card, CardNode, DeclarationProblem, FlowLine, LeftOut, SubtaskSummary
```

with (135 characters, fits in 140):

```python
from unlit.modules.workflow.domain.published import BoardComment, Card, CardNode, DeclarationProblem, FlowLine, LeftOut, SubtaskSummary
```

b) Directly after `class BoardRootsRead` (its last line is `    nodes: tuple[CardNode, ...]`) and before
`class BoardRefused`, insert:

```python
@dataclass(frozen=True)
class CardCommentAdded:
    """The board added the comment; `comment_id` is the id it gave it."""

    comment_id: str


@dataclass(frozen=True)
class CardCommentsListed:
    """Every comment of the card as the board lists it, oldest first, each with its id, its body exactly as written and
    its author; `()` for a card with no comment."""

    comments: tuple[BoardComment, ...]
```

c) Directly after

```python
ReadBoardRootsResult = BoardRootsRead | BoardRefused | StepRefused
"""What reading the top-level cards of a board answers."""
```

insert (two blank lines before each assignment):

```python
AddCardCommentResult = CardCommentAdded | BoardRefused | StepRefused
"""What adding a comment to a card answers."""


ListCardCommentsResult = CardCommentsListed | BoardRefused | StepRefused
"""What listing a card's comments answers."""
```

- [ ] **Step 7: Export the new names from the contract**

In `unlit/modules/workflow/contract/__init__.py`:

a) In the `from unlit.modules.workflow.contract.commands import (` block, insert `    AddCardComment,` as the first
name (before `    AgentSettings,`), and `    ListCardComments,` between `    ExplainTask,` and `    MeasureMerge,`.

b) In the `from unlit.modules.workflow.contract.results import (` block, insert `    AddCardCommentResult,` as the first
name (before `    BoardFailed,`); `    CardCommentAdded,` and `    CardCommentsListed,` (in that order) between
`    BoardRootsRead,` and `    CardRead,`; and `    ListCardCommentsResult,` between `    GitRan,` and
`    MeasureMergeResult,`.

c) In the `from unlit.modules.workflow.domain.published import (` block, insert `    BoardComment,` between
`    Adoption,` and `    Card,`.

d) In `__all__`, directly after `    "ReadBoardRootsResult",` insert:

```python
    "AddCardComment",
    "CardCommentAdded",
    "AddCardCommentResult",
    "ListCardComments",
    "CardCommentsListed",
    "ListCardCommentsResult",
```

and directly after `    "Adoption",` insert `    "BoardComment",`.

- [ ] **Step 8: Add `comment_add` and `comment_list` to `BoardService`**

In `unlit/modules/workflow/application/services/board_service.py`:

a) Replace `from unlit.modules.workflow.domain.board import Card, CardNode` with

```python
from unlit.modules.workflow.domain.board import BoardComment, Card, CardNode
```

b) Replace the class docstring `"""Reads the board of a repository given by its absolute path."""` with

```python
    """Reads the board of a repository given by its absolute path and adds comments to its cards."""
```

c) Append at the end of the class, after `roots`:

```python
    def comment_add(self, repo: object, card_id: str, body: str, author: str) -> str:
        """Adds one comment with `body` exactly as given, by `author`, to the card `card_id` of the board of the
        repository at `repo`, with no lock, and answers the id the board gave it. Not safe to repeat: a second call adds
        a second comment with a new id.

        `repo` must be a string or a `Path` whose stripped text is a non-empty absolute path; otherwise
        `ValueError("add_card_comment needs an absolute path for repo, got <repo!r>")` is raised and the board is not
        asked. A `BoardError` from the board propagates, and the comment is then not written."""
        return self._board.comment_add(card_id, body, author=author, repo_dir=Path(required_repo(repo, "add_card_comment")))

    def comment_list(self, repo: object, card_id: str) -> list[BoardComment]:
        """Every comment of the card `card_id` of the board of the repository at `repo`, oldest first, read fresh with no
        lock; empty for a card with no comment.

        `repo` must be a string or a `Path` whose stripped text is a non-empty absolute path; otherwise
        `ValueError("list_card_comments needs an absolute path for repo, got <repo!r>")` is raised and the board is not
        asked. A `BoardError` from the board propagates."""
        return self._board.comment_list(card_id, repo_dir=Path(required_repo(repo, "list_card_comments")))
```

- [ ] **Step 9: Add `add_card_comment` and `list_card_comments` to the controller**

In `unlit/modules/workflow/application/controller.py`:

a) In the `from unlit.modules.workflow.contract import (` block insert `    AddCardComment,` and
`    AddCardCommentResult,` (in that order) as the first two names, before `    BoardFailed,`; `    CardCommentAdded,`
and `    CardCommentsListed,` between `    BoardRootsRead,` and `    CardRead,`; and `    ListCardComments,` and
`    ListCardCommentsResult,` between `    GitRan,` and `    MeasureMerge,`. (`BoardError`, `BoardRefused`,
`StepRefused`, `Path` and `required_repo` are already imported.)

b) Append at the end of the class `WorkflowController`, after `read_board_roots`:

```python
    def add_card_comment(self, cmd: AddCardComment) -> AddCardCommentResult:
        """Adds one comment with `body` exactly as given, by `author`, to the card `card_id` of the board of the
        repository at `repo`, with no lock. Not safe to repeat: a second call adds a second comment with a new id.

        `CardCommentAdded` with the id the board gave the comment. `BoardRefused` with the board's message and its kind
        of failure (`None` when it gave none) when the board refused and nothing was written: an unknown card, a blank
        body and a folder with no registered project among them. `StepRefused` when `repo` is not an absolute path:
        the board is not asked. Any other exception propagates."""
        try:
            repo = Path(required_repo(cmd.repo, "add_card_comment"))
        except ValueError as error:
            return StepRefused(str(error))
        try:
            return CardCommentAdded(self._board.comment_add(repo, cmd.card_id, cmd.body, cmd.author))
        except BoardError as error:
            return BoardRefused(error.message, error.error_type)

    def list_card_comments(self, cmd: ListCardComments) -> ListCardCommentsResult:
        """Every comment of the card `card_id` of the board of the repository at `repo`, read with no lock; nothing is
        written.

        `CardCommentsListed` with the card's comments only, oldest first, each with its id, its body exactly as written
        and its author; `()` for a card with no comment. `BoardRefused` with the board's message and its kind of
        failure (`None` when it gave none) when the board refused, an unknown card among them. `StepRefused` when
        `repo` is not an absolute path: the board is not asked. Any other exception propagates."""
        try:
            repo = Path(required_repo(cmd.repo, "list_card_comments"))
        except ValueError as error:
            return StepRefused(str(error))
        try:
            return CardCommentsListed(tuple(self._board.comment_list(repo, cmd.card_id)))
        except BoardError as error:
            return BoardRefused(error.message, error.error_type)
```

- [ ] **Step 10: Run both new files to verify they pass**

Run: `timeout 300 uv run pytest -q -p no:xdist tests/modules/workflow/application/test_add_card_comment.py tests/modules/workflow/application/test_list_card_comments.py`
Expected: `16 passed` (add file: 6 rows + 4 standalone tests; list file: 5 rows + 1 standalone test).

If a row fails only on a literal the board produces (a message text), print the board's own answer once in a scratch
run (e.g. `w.app.workflow_board.comment_list(CARD, repo_dir=REPO)`) and fix the expected literal to match, keeping the
assertion a literal equality. If comments come back in another order than added, stop and report it — do not sort.

- [ ] **Step 11: Run the neighbours that share the changed files**

Run: `timeout 300 uv run pytest -q -p no:xdist tests/modules/workflow/application/test_read_card.py tests/modules/workflow/application/test_read_card_tree.py tests/modules/workflow/application/test_read_board_roots.py tests/modules/workflow/domain/test_board.py tests/modules/workflow/adapters/test_board_module_board.py`
Expected: all pass.

- [ ] **Step 12: Lint, architecture and size**

Run:
```bash
uv run ruff check
uv run xarch check --strict
git add -N tests/modules/workflow/application/test_add_card_comment.py tests/modules/workflow/application/test_list_card_comments.py
git diff -M --numstat
```
Expected: `All checks passed!` (if ruff reports only an import order, `I001`, run `uv run ruff check --fix` and
re-run); `xarch check --strict` reports nothing (if it objects to `BoardService.comment_add`/`comment_list` having no
unit test, or to anything else this card cannot fix within its files, stop and report it); the numstat sums to under
300 lines (about 277, measured by a dry run while planning). If it would pass 300, stop and report it.

- [ ] **Step 13: Commit**

```bash
git add tests/modules/workflow/application/test_add_card_comment.py \
  tests/modules/workflow/application/test_list_card_comments.py \
  unlit/modules/workflow/domain/published.py \
  unlit/modules/workflow/contract/commands.py unlit/modules/workflow/contract/results.py \
  unlit/modules/workflow/contract/__init__.py \
  unlit/modules/workflow/application/services/board_service.py \
  unlit/modules/workflow/application/controller.py
git commit -m "feat(workflow): add and list a card's comments through the controller as results"
```

(The verify step runs the full gate `uv run pytest -q -n 4`; do not run the whole suite in this step.)

---

## Self-review

1. **Spec coverage.** Contract names and placement: Steps 4–7. `BoardService.comment_add`/`comment_list` with
   `required_repo` use-case names `add_card_comment`/`list_card_comments`: Step 8. Controller methods with `StepRefused`
   before the board, `BoardRefused(message, error_type)`, tuple wrapping, no lock: Step 9. Both integration tables with
   every variant (`CardCommentAdded` named by asserting standalone tests, since its id is generated; `BoardRefused` and
   `StepRefused` rows; `CardCommentsListed` row and standalone): Steps 1–2. Read-back, repeat, refused-writes-nothing,
   `str` repo, oldest-first with another card's comment excluded: standalone tests. Id ranges 431–433 and 441–444, not
   used by any other workflow application test. No wiring, adapter, port or existing test touched.
2. **Placeholder scan.** Every code step carries the full code; no "TBD" or "similar to".
3. **Type consistency.** `comment_add(repo, card_id, body, author) -> str` / `comment_list(repo, card_id) ->
   list[BoardComment]` used identically in Steps 8 and 9; `CardCommentAdded.comment_id`, `CardCommentsListed.comments`
   match between Steps 6, 1 and 2; the union names match between Steps 6, 7 and 9.
4. **Review Focus.** Each of the five lines names the test that pins it (Steps 1–2).
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text d8aea981 -->
