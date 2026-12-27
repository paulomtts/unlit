# 4.2 workflow: read a card's tree and the board's roots — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `WorkflowController.read_card_tree(ReadCardTree(repo, card_id))` answers one card with its descendants nested
as `CardTreeRead | BoardRefused | StepRefused`, and `WorkflowController.read_board_roots(ReadBoardRoots(repo))` answers
every top-level card with its subtree as `BoardRootsRead | BoardRefused | StepRefused`.

**Architecture:** The existing `BoardService` (4.1) gains `tree` and `roots`: each requires an absolute `repo` with
`required_repo`, then asks `BoardPort.tree` / `BoardPort.roots`. The controller validates `repo` itself (a `ValueError`
becomes `StepRefused`), calls the service, wraps the answer (`roots`' list becomes a tuple), and turns `BoardError`
into `BoardRefused(message, error_type)`. `CardNode` is re-exported by `domain/published.py` so the contract can name
it. No wiring change: the controller already takes `board=BoardService(...)`.

**Tech Stack:** Python 3.13, frozen dataclasses, pydantic `CardNode`, pytest (parametrized integration tables over the
real board in the sandbox through `wired()`), `uv run ruff check`, `uv run xarch check --strict`.

**Spec:** `docs/superpowers/specs/4-2-workflow-read-a-f52bb40f.md` (prepended below).

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` excepted).
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- Tests run real code, only edges faked; nothing added to `tests/fakes/`.
- `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml` and `tests/recordings/` untouched.
- `wired.py`, `bootstrap/app.py`, `CardNode`, `BoardPort`, the board adapter, `ReadCard`, `BoardService.show` and every
  existing `Result` union are not changed. No existing test is edited.
- New tests written first; `uv run xarch where <path>` before creating a file (already run for both new test paths:
  integration tier, mirrors `application/controller.py`).
- The three gates green with this card alone: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- At most 300 changed lines (`git diff -M --numstat`); a change that would pass it stops and says so.
- If `uv run xarch check --strict` objects to the absence of a unit test of `BoardService`, stop and report it; do not
  add one.
- A mismatch in the order the board reports is reported, not worked around by sorting.
- Line length 140 (`ruff.toml`).
- Temporary files only through `tempfile` or `tmp_path`; never kill processes by name or pattern.

## Review Focus

1. A `repo` given as an absolute `str` instead of a `Path` — accepted and read (rows "an absolute repo given as text is
   read too" in both tables).
2. A blank or whitespace `repo`, or one that is not a path at all (`None`) — `StepRefused` with `required_repo`'s text,
   board not asked (row "a blank repo is refused before the board" in the tree table, row "a repo that is no path is
   refused before the board" in the roots table).
3. A card that is a leaf — read as a node with `children=[]`, its derived `blocked` status kept (row "a leaf is read
   with no children, its derived status included").
4. `BoardRootsRead.nodes` built as a tuple, not a list — every roots row compares with a tuple literal, the empty board
   with `()`; a list would fail the equality (rows "every root is read with its subtree, in the board's order", "a
   board with a project and no cards has no roots").
5. A folder with no registered project, for roots — `BoardRefused` with the board's `ProjectNotFoundError` message,
   not `BoardRootsRead(())` (row "a folder with no registered project is refused").

A `BoardError` with `error_type=None` (e.g. the adapter's "returned N where exactly one root was expected") cannot be
produced by the real board in the sandbox; the controller passes `error.error_type` through unchanged, so `None` stays
`None`. No test fakes the board for it (fakes only at edges).

Values confirmed by a probe run while planning (scratch test, deleted): the tree of the given cards nests as the tables
expect, `description=None`, `created_at="2026-01-01T00:00:00+00:00"` (`NOW.isoformat()`), SECOND's status `blocked`,
the earlier-given root first; the unknown-card message is `no card with id <id>` / `CardNotFoundError`; a card-less
`wired()` has no project at `REPO` (`no registered project at or above <REPO>; run \`unlit init\` there`, `REPO` printed
as is, no symlink difference); `init` in `REPO` of a card-less `wired()` exits 0, and `roots` then answers `[]`.

---

## The spec

# 4.2 workflow: read a card's tree and the board's roots — design spec

Card `f52bb40f-0233-40e8-8ece-25521b5ac8b6`, plan key `bootstrap-untangle/read-tree-roots`. Parent spec:
`docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md` on the local branch `docs/bootstrap-untangle-spec`
(not in this worktree; read it with `git show docs/bootstrap-untangle-spec:<path>`). Where this spec and the parent
plan differ, the card is right.

## Goal

`workflow`'s controller answers two new use cases as `Result` values: `ReadCardTree` (one card of the board of an
absolute repository, with its descendants nested) and `ReadBoardRoots` (every top-level card of that board, each with
its descendants, in the board's order). They are the second and third of the six board use cases of parent §5.2
(parent lines 279–314, table rows 288–289) that let `runs` reach the board through `workflow` (parent D2, lines
179–205; requirement `R-BOARD`, line 47). Their integration tables are the part of `R-TESTS` (line 49) that this card
owns. The card builds on 4.1 (`ReadCard`, HEAD `369bc657`), whose shape it copies twice.

## Inherited constraints

- Every method of `BoardService` requires an absolute `repo` with `required_repo`, then asks the port, so none is a
  plain forward and the guard `pass-through` reports none (parent §5.2, lines 281–283).
- `ReadCardTree(repo, card_id)` answers `ReadCardTreeResult = CardTreeRead(node) | BoardRefused | StepRefused`;
  `ReadBoardRoots(repo)` answers `ReadBoardRootsResult = BoardRootsRead(nodes) | BoardRefused | StepRefused` (parent
  §5.2 table, lines 288–289).
- `BoardRefused(message, error_type)` carries both fields of `workflow`'s `BoardError` (parent §5.2, line 294); it
  already exists since 4.1 and is reused, not redefined.
- `CardNode` joins `Card` in `workflow/domain/published.py` (parent §5.2, line 299). `BoardComment` does not: it
  belongs to the comments card.
- The controller already takes `board=BoardService` and both construction sites already pass it (parent §5.2, lines
  300–301; done by 4.1). No wiring change.
- Every new `Result` of `workflow` has its integration table (`R-TESTS`, parent line 49; D2 consequences, lines
  196–198: `guards.scenario-coverage`), and the plan asks for an empty board among the rows (plan section
  `read-tree-roots`).
- Project rules (`CLAUDE.md`, and the parent plan's "Rules that bind every task"): no `#` comments in `unlit/` or
  `tests/`; docstrings state the contract only; tests run real code, only edges faked; nothing added to
  `tests/fakes/`; `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml` and
  `tests/recordings/` untouched; new tests written first; `uv run xarch where <path>` before creating a file; the three
  gates (`uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`) green with this card alone; at
  most 300 changed lines (`git diff -M --numstat`), and a change that would pass it stops and says so.

## Observable behaviour

### Contract (`unlit/modules/workflow/contract/`)

- `ReadCardTree(repo: Path, card_id: str)` and `ReadBoardRoots(repo: Path)` — frozen dataclasses in `commands.py`,
  after `ReadCard`.
- `CardTreeRead(node: CardNode)` and `BoardRootsRead(nodes: tuple[CardNode, ...])` — frozen dataclasses in
  `results.py`, after `CardRead`. `nodes` is a tuple (not a list: it compares equal to a tuple literal) in the board's order; `()` for a board with
  a project and no cards.
- `ReadCardTreeResult = CardTreeRead | BoardRefused | StepRefused` and
  `ReadBoardRootsResult = BoardRootsRead | BoardRefused | StepRefused` in `results.py`, each with a docstring like
  `ReadCardResult`'s.
- `CardNode` is re-exported by `unlit/modules/workflow/domain/published.py`
  (`from unlit.modules.workflow.domain.board import CardNode as CardNode`) and imported from there by `results.py`
  and `contract/__init__.py` (the contract may import `domain/published` only).
- All new names (`ReadCardTree`, `ReadBoardRoots`, `CardTreeRead`, `BoardRootsRead`, `ReadCardTreeResult`,
  `ReadBoardRootsResult`, `CardNode`) are imported in `contract/__init__.py` and listed in its `__all__`.

`CardNode` is the existing pydantic model of `domain/board.py:25`: `id`, `title`, `status`, `description`,
`blocked_by`, `created_at`, `children: list[CardNode]`, no `parent_id`. It is not changed.

### `WorkflowController.read_card_tree(cmd: ReadCardTree) -> ReadCardTreeResult`

1. `repo` not an absolute path (relative, empty, whitespace, not a `str`/`Path`): `StepRefused` with the text of
   `required_repo(cmd.repo, "read_card_tree")`'s `ValueError`, e.g.
   `StepRefused("read_card_tree needs an absolute path for repo, got PosixPath('repo')")`. The board is not asked.
2. The board answers the tree: `CardTreeRead(node)`, the node exactly as `BoardPort.tree(card_id, repo_dir=<repo>)`
   gives it — every descendant nested under `children` at its depth, in the board's order, every status as the board
   resolves it (`blocked` derived from `blocked_by`), `created_at` as the board stamped it.
3. The board raises `workflow`'s `BoardError`: `BoardRefused(error.message, error.error_type)`. For an unknown card
   that is `BoardRefused("no card with id <id>", "CardNotFoundError")` (the adapter's `_missing`,
   `adapters/board_module_board.py:205`; note this text differs from `show`'s); for a folder with no project,
   `BoardRefused("no registered project at or above <folder>; run `unlit init` there", "ProjectNotFoundError")`.
4. Any other exception propagates unchanged. The read takes no lock and writes nothing.

### `WorkflowController.read_board_roots(cmd: ReadBoardRoots) -> ReadBoardRootsResult`

1. `repo` not absolute: `StepRefused` with `required_repo(cmd.repo, "read_board_roots")`'s message, e.g.
   `StepRefused("read_board_roots needs an absolute path for repo, got PosixPath('repo')")`. The board is not asked.
2. The board answers: `BoardRootsRead(tuple(nodes))`, one node per top-level card in the board's order, each with its
   descendants as in `read_card_tree` step 2. A registered project with no cards: `BoardRootsRead(())`.
3. `BoardError`: `BoardRefused(error.message, error.error_type)`. A folder with no registered project — including
   `REPO` of `wired()` given no cards, since `wired` then runs no `init` (`wired.py:373-375`) — is
   `BoardRefused("no registered project at or above <folder>; run `unlit init` there", "ProjectNotFoundError")`.
4. Any other exception propagates. No lock, no write.

### `BoardService.tree(repo: object, card_id: str) -> CardNode` and `BoardService.roots(repo: object) -> list[CardNode]`

Beside `show`. Each requires an absolute `repo` with `required_repo(repo, "read_card_tree")` /
`required_repo(repo, "read_board_roots")` (raising its `ValueError` before the port is asked), then answers
`self._board.tree(card_id, repo_dir=Path(<stripped text>))` / `self._board.roots(repo_dir=Path(<stripped text>))`.
`BoardError` propagates. Docstrings follow `show`'s. As with `show`, the controller validates first, so the service's
own check exists so it is not a plain forward.

### Must not change

Every existing use case of `WorkflowController`, every existing `Result` union, `CardNode` itself, `BoardService.show`,
`wired.py`, `bootstrap/app.py`. No existing test is edited.

## Tests

Two new files, written first, tier **integration**: they mirror `application/controller.py`, run the real controller
over the real board in the sandbox via `wired(cards=[...])` of `tests/modules/workflow/application/wired.py`, and
`guards.scenario-coverage` wants exactly these names for the two new unions. Shape of each: module docstring; one
`@pytest.mark.parametrize("given, when, then", [pytest.param(..., id=...)])` table with a row for every variant of the
result, modelled on `test_read_card.py` / `test_set_card_status.py`; body `w = wired(cards=given)` then
`assert w.workflow.read_card_tree(when) == then` (or `read_board_roots`). Cards use canonical UUID ids
(`str(UUID(int=n))`), parents and blockers given before the cards that name them, no card given as `blocked`
(`wired._checked`). Use id ranges not used by `test_read_card.py` (201–204), e.g. 301–3xx and 401–4xx. Expected nodes
are literal `CardNode(...)` values with `created_at=NOW.isoformat()` (`NOW` from `tests.fakes.edges`).

### `tests/modules/workflow/application/test_read_card_tree.py`

Given: MILESTONE (`in_progress`) > STORY (`in_progress`, parent MILESTONE) > two subtasks under STORY: FIRST (`todo`)
and SECOND (`todo`, `blocked_by=[FIRST]`); plus an unrelated top-level card OTHER.

| id | when | then |
|---|---|---|
| a tree is read nested over three levels, derived statuses included | `ReadCardTree(REPO, MILESTONE)` | `CardTreeRead(CardNode(MILESTONE…, children=[CardNode(STORY…, children=[CardNode(FIRST…), CardNode(SECOND…, status="blocked", blocked_by=[FIRST])])]))` — OTHER absent |
| a subtree is read from a card below the top | `ReadCardTree(REPO, STORY)` | `CardTreeRead(CardNode(STORY…, children=[FIRST…, SECOND…]))` |
| an unknown card is refused with the board's message and type | `ReadCardTree(REPO, ABSENT)` | `BoardRefused(f"no card with id {ABSENT}", "CardNotFoundError")` |
| a folder with no project is refused | `ReadCardTree(SANDBOX / "elsewhere", MILESTONE)` | `BoardRefused(f"no registered project at or above {ELSEWHERE}; run `unlit init` there", "ProjectNotFoundError")` |
| a relative repo is refused before the board | `ReadCardTree(Path("repo"), MILESTONE)` | `StepRefused("read_card_tree needs an absolute path for repo, got PosixPath('repo')")` |

### `tests/modules/workflow/application/test_read_board_roots.py`

Given (for the read rows): two top-level cards A and B, given in that order, with A > CHILD > GRANDCHILD under A.

| id | given | when | then |
|---|---|---|---|
| every root is read with its subtree, in the board's order | the cards above | `ReadBoardRoots(REPO)` | `BoardRootsRead((CardNode(A…, children=[CardNode(CHILD…, children=[CardNode(GRANDCHILD…)])]), CardNode(B…)))` |
| a board with a project and no cards has no roots | `wired()` then `init` in `REPO` | `ReadBoardRoots(REPO)` | `BoardRootsRead(())` |
| a folder with no registered project is refused | `()` (`wired()` runs no `init`) | `ReadBoardRoots(REPO)` | `BoardRefused(f"no registered project at or above {REPO}; run `unlit init` there", "ProjectNotFoundError")` |
| a relative repo is refused before the board | the cards above | `ReadBoardRoots(Path("repo"))` | `StepRefused("read_board_roots needs an absolute path for repo, got PosixPath('repo')")` |

The empty-board row needs the project registered: `with contextlib.chdir(REPO): CliRunner().invoke(w.app.cli,
["init"], obj=w.app)` (as `wired._boarded` does; `_invoked` is private to `wired.py`, so the test writes its own few
lines, or the row's `given` is a callable that does it). `wired()` with no cards uses a default `FakeIdSource()`; the
planner confirms `init` succeeds there and asserts its exit code is 0 before reading. If `init` cannot run there
without changing `wired.py` or `tests/fakes/`, that is a stop condition to report.

Exact literal values the board produces (the message of a folder with no project when the folder is `REPO` itself
resolved through symlinks, `description` `None`, children as lists, the order of B after A and of FIRST before
SECOND) are confirmed by running the new tests once; the assertion stays a literal equality. A mismatch in the order
the board reports is reported, not worked around by sorting.

Why no unit test of `BoardService`: as in 4.1, the service is reached through the controller; the card names only the
two integration files. If `uv run xarch check --strict` objects, that is a stop condition to report.

Existing coverage guarding "must not change": the whole suite, in particular `test_read_card.py` and the tests of the
board adapter (`tree`/`roots`).

## Error paths summary

| condition | `read_card_tree` | `read_board_roots` |
|---|---|---|
| `repo` relative, empty, blank or not a path | `StepRefused(<required_repo message, "read_card_tree">)`, board not asked | `StepRefused(<…, "read_board_roots">)`, board not asked |
| card id unknown | `BoardRefused("no card with id <id>", "CardNotFoundError")` | — |
| no registered project at or above `repo` | `BoardRefused(<board message>, "ProjectNotFoundError")` | same |
| card owned by another project (`Foreign`) or any other `BoardError` | `BoardRefused(error.message, error.error_type)` (`error_type` may be `None`) | same |
| any other exception | propagates | propagates |

## Out of scope

- `AddCardComment`, `ListCardComments`, `HoldBoardLock`, their results, and `BoardComment` in `published.py` — the
  comments and lock cards of the story (parent §5.2).
- `WorkflowRunsBoard`, any file of `runs` or of `bootstrap/` (parent §5.2–§5.3).
- Any change to `CardNode`, `BoardPort`, the board adapter, `ReadCard`, `BoardService.show`, `wired.py`.

## Hand-off notes for the planner

- Files (8): `contract/commands.py`, `contract/results.py`, `contract/__init__.py`, `domain/published.py`,
  `application/services/board_service.py`, `application/controller.py`, and the two new tests. Estimate ~200 lines.
- One task is enough: both tables, the contract, the service methods and the controller methods are green only
  together and are small. (Two tasks — tree, then roots — are acceptable if each is green alone.)
- `read_card_tree` / `read_board_roots` follow `read_card` (`controller.py:368-383`); `BoardError`, `StepRefused`,
  `BoardRefused` and `required_repo` are already imported there.
- Run `uv run xarch where` for both new test paths before creating them.
- Review focus candidates: a `repo` given as an absolute `str` (accepted); a blank `repo` (refused); a card that is a
  leaf (`children=[]`); a `BoardError` with `error_type=None` (kept `None`); `BoardRootsRead.nodes` built as a tuple,
  not a list (equality with a tuple literal fails otherwise).

---

## File structure

| File | Change | Responsibility |
|---|---|---|
| `tests/modules/workflow/application/test_read_card_tree.py` | create | integration table of `ReadCardTreeResult` |
| `tests/modules/workflow/application/test_read_board_roots.py` | create | integration table of `ReadBoardRootsResult` |
| `unlit/modules/workflow/domain/published.py` | modify | re-export `CardNode` |
| `unlit/modules/workflow/contract/commands.py` | modify | `ReadCardTree`, `ReadBoardRoots` |
| `unlit/modules/workflow/contract/results.py` | modify | `CardTreeRead`, `BoardRootsRead`, `ReadCardTreeResult`, `ReadBoardRootsResult` |
| `unlit/modules/workflow/contract/__init__.py` | modify | import and export the seven names |
| `unlit/modules/workflow/application/services/board_service.py` | modify | `BoardService.tree`, `BoardService.roots` |
| `unlit/modules/workflow/application/controller.py` | modify | `read_card_tree`, `read_board_roots` |

One task: both tables, the contract, the service methods and the controller methods are small and green only together
(the contract names are imported by both tests; `guards.scenario-coverage` wants a table for every new union). About
210 changed lines.

---

### Task 1: `ReadCardTree` and `ReadBoardRoots` through `BoardService` and the controller

**Files:**
- Create: `tests/modules/workflow/application/test_read_card_tree.py`
- Create: `tests/modules/workflow/application/test_read_board_roots.py`
- Modify: `unlit/modules/workflow/domain/published.py:2` (add one line after it)
- Modify: `unlit/modules/workflow/contract/commands.py:7` (import, unchanged) and after `ReadCard` (`:146-152`)
- Modify: `unlit/modules/workflow/contract/results.py:4` (import) and after `CardRead` (`:209-214`) and after `ReadCardResult` (`:253-254`)
- Modify: `unlit/modules/workflow/contract/__init__.py` (the `commands`, `results` and `domain.published` imports, `__all__`)
- Modify: `unlit/modules/workflow/application/services/board_service.py:5` and after `show` (end of file)
- Modify: `unlit/modules/workflow/application/controller.py:16-70` (contract import) and after `read_card` (end of file, line 383)

**Interfaces:**
- Consumes (existing, unchanged):
  - `required_repo(value: object, use_case: str) -> str` in `unlit/modules/workflow/application/logic/repository_git.py`
    — the stripped text, or `ValueError("<use_case> needs an absolute path for repo, got <value!r>")`.
  - `BoardPort.tree(card_id: str, *, repo_dir: Path | None = None) -> CardNode` and
    `BoardPort.roots(*, repo_dir: Path | None = None) -> list[CardNode]` in
    `unlit/modules/workflow/application/ports/board.py`; both raise `BoardError(message, error_type=...)`.
  - `CardNode` (pydantic) in `unlit/modules/workflow/domain/board.py`: `id`, `title`, `status`, `description=None`,
    `blocked_by=[]`, `created_at=None`, `children=[]`.
  - `BoardRefused(message: str, error_type: str | None)`, `StepRefused(detail)` in `contract/results.py`;
    `BoardError` already imported by `controller.py`; `self._board: BoardService` already set by the controller.
  - `wired(cards=...) -> Wired`, `REPO`, `Wired` (with `.workflow` and `.app`) in
    `tests/modules/workflow/application/wired.py`; `NOW`, `SANDBOX` in `tests/fakes/edges.py`.
- Produces:
  - `ReadCardTree(repo: Path, card_id: str)`, `ReadBoardRoots(repo: Path)` (frozen dataclasses).
  - `CardTreeRead(node: CardNode)`, `BoardRootsRead(nodes: tuple[CardNode, ...])` (frozen dataclasses).
  - `ReadCardTreeResult = CardTreeRead | BoardRefused | StepRefused`,
    `ReadBoardRootsResult = BoardRootsRead | BoardRefused | StepRefused`.
  - `unlit.modules.workflow.domain.published.CardNode`, and all seven names from `unlit.modules.workflow.contract`.
  - `BoardService.tree(repo: object, card_id: str) -> CardNode`, `BoardService.roots(repo: object) -> list[CardNode]`.
  - `WorkflowController.read_card_tree(cmd: ReadCardTree) -> ReadCardTreeResult`,
    `WorkflowController.read_board_roots(cmd: ReadBoardRoots) -> ReadBoardRootsResult`.

- [ ] **Step 1: Write the failing tree table**

Create `tests/modules/workflow/application/test_read_card_tree.py`:

```python
"""Integration: one card of the board of an absolute repository with its descendants nested, read through the
controller and answered as a result."""

from pathlib import Path
from uuid import UUID

import pytest

from tests.fakes.edges import NOW, SANDBOX
from tests.modules.workflow.application.wired import REPO, wired
from unlit.modules.workflow.contract import BoardRefused, Card, CardNode, CardTreeRead, ReadCardTree, StepRefused

MILESTONE, STORY, FIRST, SECOND, OTHER, ABSENT = (str(UUID(int=number)) for number in range(301, 307))
CARDS = (
    Card(id=MILESTONE, title="Milestone", status="in_progress"),
    Card(id=STORY, title="Story", status="in_progress", parent_id=MILESTONE),
    Card(id=FIRST, title="First", status="todo", parent_id=STORY),
    Card(id=SECOND, title="Second", status="todo", parent_id=STORY, blocked_by=[FIRST]),
    Card(id=OTHER, title="Other", status="todo"),
)
FIRST_NODE = CardNode(id=FIRST, title="First", status="todo", created_at=NOW.isoformat())
SECOND_NODE = CardNode(id=SECOND, title="Second", status="blocked", blocked_by=[FIRST], created_at=NOW.isoformat())
STORY_NODE = CardNode(
    id=STORY, title="Story", status="in_progress", created_at=NOW.isoformat(), children=[FIRST_NODE, SECOND_NODE]
)
MILESTONE_NODE = CardNode(
    id=MILESTONE, title="Milestone", status="in_progress", created_at=NOW.isoformat(), children=[STORY_NODE]
)
ELSEWHERE = SANDBOX / "elsewhere"


@pytest.mark.parametrize("given, when, then", [
    pytest.param(CARDS, ReadCardTree(REPO, MILESTONE), CardTreeRead(MILESTONE_NODE),
                 id="a tree is read nested over three levels, derived statuses included"),
    pytest.param(CARDS, ReadCardTree(REPO, STORY), CardTreeRead(STORY_NODE),
                 id="a subtree is read from a card below the top"),
    pytest.param(CARDS, ReadCardTree(REPO, SECOND), CardTreeRead(SECOND_NODE),
                 id="a leaf is read with no children, its derived status included"),
    pytest.param(CARDS, ReadCardTree(str(REPO), MILESTONE), CardTreeRead(MILESTONE_NODE),
                 id="an absolute repo given as text is read too"),
    pytest.param(CARDS, ReadCardTree(REPO, ABSENT), BoardRefused(f"no card with id {ABSENT}", "CardNotFoundError"),
                 id="an unknown card is refused with the board's message and type"),
    pytest.param(CARDS, ReadCardTree(ELSEWHERE, MILESTONE),
                 BoardRefused(f"no registered project at or above {ELSEWHERE}; run `unlit init` there", "ProjectNotFoundError"),
                 id="a folder with no project is refused"),
    pytest.param(CARDS, ReadCardTree(Path("repo"), MILESTONE),
                 StepRefused("read_card_tree needs an absolute path for repo, got PosixPath('repo')"),
                 id="a relative repo is refused before the board"),
    pytest.param(CARDS, ReadCardTree("  ", MILESTONE),
                 StepRefused("read_card_tree needs an absolute path for repo, got '  '"),
                 id="a blank repo is refused before the board"),
])
def test_read_card_tree(given, when, then):
    w = wired(cards=given)

    assert w.workflow.read_card_tree(when) == then
```

OTHER is given but appears in no expected node: the first row proves a tree holds only the card's own descendants.

- [ ] **Step 2: Write the failing roots table**

Create `tests/modules/workflow/application/test_read_board_roots.py`:

```python
"""Integration: every top-level card of the board of an absolute repository, each with its descendants nested, read
through the controller and answered as a result."""

from contextlib import chdir
from functools import partial
from pathlib import Path
from uuid import UUID

import pytest
from typer.testing import CliRunner

from tests.fakes.edges import NOW
from tests.modules.workflow.application.wired import REPO, Wired, wired
from unlit.modules.workflow.contract import BoardRefused, BoardRootsRead, Card, CardNode, ReadBoardRoots, StepRefused

ROOT_A, ROOT_B, CHILD, GRANDCHILD = (str(UUID(int=number)) for number in range(401, 405))
CARDS = (
    Card(id=ROOT_A, title="Root A", status="in_progress"),
    Card(id=ROOT_B, title="Root B", status="todo"),
    Card(id=CHILD, title="Child", status="todo", parent_id=ROOT_A),
    Card(id=GRANDCHILD, title="Grandchild", status="todo", parent_id=CHILD),
)
GRANDCHILD_NODE = CardNode(id=GRANDCHILD, title="Grandchild", status="todo", created_at=NOW.isoformat())
CHILD_NODE = CardNode(id=CHILD, title="Child", status="todo", created_at=NOW.isoformat(), children=[GRANDCHILD_NODE])
ROOT_A_NODE = CardNode(id=ROOT_A, title="Root A", status="in_progress", created_at=NOW.isoformat(), children=[CHILD_NODE])
ROOT_B_NODE = CardNode(id=ROOT_B, title="Root B", status="todo", created_at=NOW.isoformat())
BOARDED = partial(wired, cards=CARDS)


def project_with_no_cards() -> Wired:
    w = wired()
    with chdir(REPO):
        result = CliRunner().invoke(w.app.cli, ["init"], obj=w.app)
    assert result.exit_code == 0, result.stdout
    return w


@pytest.mark.parametrize("given, when, then", [
    pytest.param(BOARDED, ReadBoardRoots(REPO), BoardRootsRead((ROOT_A_NODE, ROOT_B_NODE)),
                 id="every root is read with its subtree, in the board's order"),
    pytest.param(BOARDED, ReadBoardRoots(str(REPO)), BoardRootsRead((ROOT_A_NODE, ROOT_B_NODE)),
                 id="an absolute repo given as text is read too"),
    pytest.param(project_with_no_cards, ReadBoardRoots(REPO), BoardRootsRead(()),
                 id="a board with a project and no cards has no roots"),
    pytest.param(wired, ReadBoardRoots(REPO),
                 BoardRefused(f"no registered project at or above {REPO}; run `unlit init` there", "ProjectNotFoundError"),
                 id="a folder with no registered project is refused"),
    pytest.param(BOARDED, ReadBoardRoots(Path("repo")),
                 StepRefused("read_board_roots needs an absolute path for repo, got PosixPath('repo')"),
                 id="a relative repo is refused before the board"),
    pytest.param(BOARDED, ReadBoardRoots(None),
                 StepRefused("read_board_roots needs an absolute path for repo, got None"),
                 id="a repo that is no path is refused before the board"),
])
def test_read_board_roots(given, when, then):
    w = given()

    assert w.workflow.read_board_roots(when) == then
```

`given` is a callable that builds the program: `BOARDED` puts the cards on a project at `REPO`; `wired` with no cards
registers no project (`wired.py`, `_boarded` returns early); `project_with_no_cards` registers the project with the
real `init` and no card (confirmed while planning: exit code 0, and the board's `roots` answers `[]`).

- [ ] **Step 3: Run both new tests to verify they fail**

Run: `timeout 300 uv run pytest -q -p no:xdist tests/modules/workflow/application/test_read_card_tree.py tests/modules/workflow/application/test_read_board_roots.py`
Expected: FAIL at collection, `ImportError: cannot import name 'CardNode' from 'unlit.modules.workflow.contract'`
(or another of the new names).

- [ ] **Step 4: Re-export `CardNode` from `domain/published.py`**

In `unlit/modules/workflow/domain/published.py`, replace

```python
from unlit.modules.workflow.domain.board import Card as Card
```

with

```python
from unlit.modules.workflow.domain.board import Card as Card
from unlit.modules.workflow.domain.board import CardNode as CardNode
```

- [ ] **Step 5: Add the two commands**

In `unlit/modules/workflow/contract/commands.py`, replace

```python
@dataclass(frozen=True)
class ReadCard:
    """Read the card `card_id` of the board of the repository at `repo`, an absolute path, with no lock."""

    repo: Path
    card_id: str
```

with

```python
@dataclass(frozen=True)
class ReadCard:
    """Read the card `card_id` of the board of the repository at `repo`, an absolute path, with no lock."""

    repo: Path
    card_id: str


@dataclass(frozen=True)
class ReadCardTree:
    """Read the card `card_id` of the board of the repository at `repo`, an absolute path, with its descendants nested,
    with no lock."""

    repo: Path
    card_id: str


@dataclass(frozen=True)
class ReadBoardRoots:
    """Read every top-level card of the board of the repository at `repo`, an absolute path, each with its descendants
    nested, with no lock."""

    repo: Path
```

- [ ] **Step 6: Add the two results and the two unions**

In `unlit/modules/workflow/contract/results.py`, replace the import line

```python
from unlit.modules.workflow.domain.published import Card, DeclarationProblem, FlowLine, LeftOut, SubtaskSummary
```

with

```python
from unlit.modules.workflow.domain.published import Card, CardNode, DeclarationProblem, FlowLine, LeftOut, SubtaskSummary
```

Then replace

```python
@dataclass(frozen=True)
class CardRead:
    """The card as the board shows it: its status as the board resolves it, `blocked` derived."""

    card: Card
```

with

```python
@dataclass(frozen=True)
class CardRead:
    """The card as the board shows it: its status as the board resolves it, `blocked` derived."""

    card: Card


@dataclass(frozen=True)
class CardTreeRead:
    """The card as the board shows it in its tree: every descendant nested under `children` at its depth, in the
    board's order, each status as the board resolves it, `blocked` derived."""

    node: CardNode


@dataclass(frozen=True)
class BoardRootsRead:
    """Every top-level card of the board in the board's order, each nested as in `CardTreeRead`; `()` for a board with
    no cards."""

    nodes: tuple[CardNode, ...]
```

Then replace

```python
ReadCardResult = CardRead | BoardRefused | StepRefused
"""What reading a card answers."""
```

with

```python
ReadCardResult = CardRead | BoardRefused | StepRefused
"""What reading a card answers."""


ReadCardTreeResult = CardTreeRead | BoardRefused | StepRefused
"""What reading a card with its descendants answers."""


ReadBoardRootsResult = BoardRootsRead | BoardRefused | StepRefused
"""What reading the top-level cards of a board answers."""
```

- [ ] **Step 7: Export the seven names from the contract**

In `unlit/modules/workflow/contract/__init__.py`:

In the `from unlit.modules.workflow.contract.commands import (` block, replace

```python
    MergeTip,
    ReadCard,
    RefreshRepository,
```

with

```python
    MergeTip,
    ReadBoardRoots,
    ReadCard,
    ReadCardTree,
    RefreshRepository,
```

In the `from unlit.modules.workflow.contract.results import (` block, replace

```python
    BoardFailed,
    BoardRefused,
    CardRead,
    CardStatusSet,
    CheckFlowsResult,
```

with

```python
    BoardFailed,
    BoardRefused,
    BoardRootsRead,
    CardRead,
    CardStatusSet,
    CardTreeRead,
    CheckFlowsResult,
```

and in the same block replace

```python
    MergeTipResult,
    ReadCardResult,
    RefChecked,
```

with

```python
    MergeTipResult,
    ReadBoardRootsResult,
    ReadCardResult,
    ReadCardTreeResult,
    RefChecked,
```

In the `from unlit.modules.workflow.domain.published import (` block, replace

```python
    Adoption,
    Card,
    CheckpointRecord,
```

with

```python
    Adoption,
    Card,
    CardNode,
    CheckpointRecord,
```

In `__all__`, replace

```python
    "ReadCardResult",
    "Adoption",
    "Card",
    "CheckpointRecord",
```

with

```python
    "ReadCardResult",
    "ReadCardTree",
    "CardTreeRead",
    "ReadCardTreeResult",
    "ReadBoardRoots",
    "BoardRootsRead",
    "ReadBoardRootsResult",
    "Adoption",
    "Card",
    "CardNode",
    "CheckpointRecord",
```

- [ ] **Step 8: Add `tree` and `roots` to `BoardService`**

In `unlit/modules/workflow/application/services/board_service.py`, replace

```python
from unlit.modules.workflow.domain.board import Card
```

with

```python
from unlit.modules.workflow.domain.board import Card, CardNode
```

and append after the `show` method (end of the class):

```python

    def tree(self, repo: object, card_id: str) -> CardNode:
        """The card `card_id` of the board of the repository at `repo` with its descendants nested under `children`, in
        the board's order, read fresh with no lock, each status as the board resolves it.

        `repo` must be a string or a `Path` whose stripped text is a non-empty absolute path; otherwise
        `ValueError("read_card_tree needs an absolute path for repo, got <repo!r>")` is raised and the board is not
        asked. A `BoardError` from the board propagates."""
        return self._board.tree(card_id, repo_dir=Path(required_repo(repo, "read_card_tree")))

    def roots(self, repo: object) -> list[CardNode]:
        """Every top-level card of the board of the repository at `repo`, in the board's order, each with its
        descendants nested as `tree` gives them, read fresh with no lock; empty for a board with no cards.

        `repo` must be a string or a `Path` whose stripped text is a non-empty absolute path; otherwise
        `ValueError("read_board_roots needs an absolute path for repo, got <repo!r>")` is raised and the board is not
        asked. A `BoardError` from the board propagates."""
        return self._board.roots(repo_dir=Path(required_repo(repo, "read_board_roots")))
```

- [ ] **Step 9: Add the two use cases to the controller**

In `unlit/modules/workflow/application/controller.py`, in the `from unlit.modules.workflow.contract import (` block,
replace

```python
    BoardFailed,
    BoardRefused,
    CardRead,
    CardStatusSet,
```

with

```python
    BoardFailed,
    BoardRefused,
    BoardRootsRead,
    CardRead,
    CardStatusSet,
    CardTreeRead,
```

and replace

```python
    ReadCard,
    ReadCardResult,
    RefChecked,
```

with

```python
    ReadBoardRoots,
    ReadBoardRootsResult,
    ReadCard,
    ReadCardResult,
    ReadCardTree,
    ReadCardTreeResult,
    RefChecked,
```

Then append after `read_card` (the last method, ending at line 383 with `return BoardRefused(error.message,
error.error_type)`):

```python

    def read_card_tree(self, cmd: ReadCardTree) -> ReadCardTreeResult:
        """The card `card_id` of the board of the repository at `repo` with its descendants nested, read with no lock;
        nothing is written.

        `CardTreeRead` with the node as the board shows it: every descendant under `children` at its depth, in the
        board's order, each status as the board resolves it. `BoardRefused` with the board's message and its kind of
        failure (`None` when it gave none) when the board refused, an unknown card among them. `StepRefused` when
        `repo` is not an absolute path: the board is not asked. Any other exception propagates."""
        try:
            repo = Path(required_repo(cmd.repo, "read_card_tree"))
        except ValueError as error:
            return StepRefused(str(error))
        try:
            return CardTreeRead(self._board.tree(repo, cmd.card_id))
        except BoardError as error:
            return BoardRefused(error.message, error.error_type)

    def read_board_roots(self, cmd: ReadBoardRoots) -> ReadBoardRootsResult:
        """Every top-level card of the board of the repository at `repo`, each with its descendants nested, read with
        no lock; nothing is written.

        `BoardRootsRead` with the nodes in the board's order, each as `read_card_tree` gives it; `()` for a registered
        project with no cards. `BoardRefused` with the board's message and its kind of failure (`None` when it gave
        none) when the board refused, a folder with no registered project among them. `StepRefused` when `repo` is
        not an absolute path: the board is not asked. Any other exception propagates."""
        try:
            repo = Path(required_repo(cmd.repo, "read_board_roots"))
        except ValueError as error:
            return StepRefused(str(error))
        try:
            return BoardRootsRead(tuple(self._board.roots(repo)))
        except BoardError as error:
            return BoardRefused(error.message, error.error_type)
```

- [ ] **Step 10: Run both new tests to verify they pass**

Run: `timeout 300 uv run pytest -q -p no:xdist tests/modules/workflow/application/test_read_card_tree.py tests/modules/workflow/application/test_read_board_roots.py`
Expected: `14 passed`.

If a row fails only on a literal the board produces (a field of a `CardNode`, the order of two siblings or roots, the
text of a message), print the board's own answer once in a scratch run (e.g. `w.app.workflow_board.roots(repo_dir=REPO)`),
and fix the expected literal to match, keeping the assertion a literal equality. If the order of roots or siblings is
not the order the cards were given, stop and report it — do not sort.

- [ ] **Step 11: Run the neighbours that share the changed files**

Run: `timeout 300 uv run pytest -q -p no:xdist tests/modules/workflow/application/test_read_card.py tests/modules/workflow/application/test_set_card_status.py`
Expected: all pass.

- [ ] **Step 12: Lint, architecture and size**

Run:
```bash
uv run ruff check
uv run xarch check --strict
git add -N tests/modules/workflow/application/test_read_card_tree.py tests/modules/workflow/application/test_read_board_roots.py
git diff -M --numstat
```
Expected: `All checks passed!` (if ruff reports only an import order, `I001`, run `uv run ruff check --fix` and
re-run); `xarch check --strict` reports nothing (if it objects to `BoardService.tree`/`roots` having no unit test, or
to anything else this card cannot fix within its files, stop and report it); the numstat sums to well under 300 lines
(about 210).

- [ ] **Step 13: Commit**

```bash
git add tests/modules/workflow/application/test_read_card_tree.py \
  tests/modules/workflow/application/test_read_board_roots.py \
  unlit/modules/workflow/domain/published.py \
  unlit/modules/workflow/contract/commands.py unlit/modules/workflow/contract/results.py \
  unlit/modules/workflow/contract/__init__.py \
  unlit/modules/workflow/application/services/board_service.py \
  unlit/modules/workflow/application/controller.py
git commit -m "feat(workflow): read a card's tree and the board's roots through the controller as results"
```

(The verify step runs the full gate `uv run pytest -q -n 4`; do not run the whole suite in this step.)

---

## Self-review

1. **Spec coverage.**
   - Contract: `ReadCardTree`, `ReadBoardRoots` (Step 5, after `ReadCard`); `CardTreeRead`, `BoardRootsRead` with
     `nodes: tuple[CardNode, ...]` (Step 6, after `CardRead`); both unions with docstrings (Step 6); `CardNode`
     re-exported from `domain/published.py` and imported from there by `results.py` and `contract/__init__.py`
     (Steps 4, 6, 7); all seven names imported and in `__all__` (Step 7).
   - `read_card_tree` steps 1–4: StepRefused rows (relative, blank), CardTreeRead rows (three levels, subtree, leaf,
     text repo), BoardRefused rows (unknown card, no project); other exceptions propagate (no broad `except`); no lock
     (the service calls `BoardPort.tree`, which takes none) — Steps 1, 9.
   - `read_board_roots` steps 1–4: StepRefused rows (relative, `None`), BoardRootsRead rows (two roots nested, empty
     board `()`), BoardRefused row (no project, `wired()` with no cards) — Steps 2, 9.
   - `BoardService.tree` / `roots` with `required_repo(..., "read_card_tree" / "read_board_roots")` — Step 8.
   - Must not change: no step touches `wired.py`, `app.py`, `CardNode`, `BoardPort`, the adapter, `show`, `ReadCard`
     or an existing test; Step 11 re-runs the neighbours.
   - Empty-board row registers the project with the real `init` and asserts exit code 0 (Step 2,
     `project_with_no_cards`); confirmed while planning to need no change to `wired.py` or `tests/fakes/`.
   - Ids 301–306 and 401–404, unused by `test_read_card.py` (201–204); parents and blockers given first; no card given
     as `blocked`.
2. **Placeholder scan.** Every step carries its code or its exact command; no "TBD" or "similar to".
3. **Type consistency.** `BoardService.tree(repo, card_id) -> CardNode` and `roots(repo) -> list[CardNode]` (Step 8)
   are called as `self._board.tree(repo, cmd.card_id)` and `tuple(self._board.roots(repo))` (Step 9);
   `CardTreeRead.node` and `BoardRootsRead.nodes` (Step 6) match the tests' constructors (Steps 1, 2).
4. **Review Focus.** Each of the five lines has its row in Step 1 or Step 2; `error_type=None` is noted as unreachable
   without a fake of the board.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 991d25a1 -->
