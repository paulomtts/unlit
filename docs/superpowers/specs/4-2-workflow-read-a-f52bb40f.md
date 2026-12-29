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
