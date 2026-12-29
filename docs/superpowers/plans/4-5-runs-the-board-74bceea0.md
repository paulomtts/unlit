# 4.5 runs: the board adapter over workflow, its card reads — design spec

Card `74bceea0-bdb9-4b49-b93b-20797a81d313`, plan key `bootstrap-untangle/runs-board-reads`. Parent spec:
`docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md` on the local branch `docs/bootstrap-untangle-spec`
(not in this worktree; read it with `git show docs/bootstrap-untangle-spec:<path>`). Parent plan:
`docs/superpowers/plans/2026-12-27-bootstrap-untangle.md` on the same branch, section `` `runs-board` `` (plan lines
268–276) and "Rules that bind every task" (plan lines 66–79). The parent plan puts all six methods in one task; the
card splits it, and **where the card and the plan differ, the card is right**: this card has the three reads only.

## Goal

`runs` gets `WorkflowRunsBoard`, an adapter over `workflow`'s controller that fills the three card reads of `runs`'
port `RunsBoard` (`unlit/modules/runs/application/ports/runs_board.py`): `roots`, `tree` and `show`. Each read sends one
`workflow` command (`ReadBoardRoots`, `ReadCardTree`, `ReadCard`, added by 4.1) and turns the `Result` into the port's
answer, or into `runs`' `BoardError`. This is the first half of the `runs` side of parent D2 (lines 179–205) and §5.2
(lines 303–314), requirement `R-BOARD` (parent line 47), and its unit test is the part of `R-TESTS` (parent line 49)
this card owns. It builds on 4.1–4.4 (HEAD `ff48f96e`).

## Inherited constraints

- `runs` reaches the board through `workflow`'s controller, with one adapter, `WorkflowRunsBoard`; the translation of
  the board's answers into `runs`' refusals exists once (parent D2, lines 184–191).
- The adapter sends the command, validates what comes back into `runs`' own `Card` and `CardNode`, raises `runs`'
  `BoardError(message, error_type=...)` for `BoardRefused` and `BoardError(message)` for `StepRefused` (parent §5.2,
  lines 303–306). What a caller of `RunsBoard` sees does not change: the same cards, messages and error types (parent
  lines 306–308).
- **A call with no repository** (parent §5.2, lines 310–314; D2 consequence, line 204): the port types `repo_dir` as
  `Path | None`, `None` meaning the working directory. `adapters/` may not read the working directory (`xarch where`:
  `never uses` `Path.cwd`, `os.getcwd`, `.resolve()`, `.absolute()` …), and `workflow` requires an absolute path. So for
  `None` the adapter sends `Path("")`, `workflow` answers `StepRefused`, and the call raises `BoardError`.
- The adapter imports `workflow`'s `contract/` only (card; `xarch where` for `adapters/` in `runs`: may import its own
  module's `adapters/`, `application/ports/`, `domain/`, `kernel/`, `infra/`, any module's `contract/`).
- The unit test has the shape of parent D5 (lines 241–254; plan line 72–74): a private stub class in the test file
  stands for the provider's controller, answers a given `Result` and keeps each command it was sent; a case for every
  variant of every `Result` the adapter matches, asserting the answer or the raised error with its fields, and the
  command sent. It imports neither `bootstrap/` nor another module's controller. Models:
  `tests/modules/planning/adapters/test_board_plan_board.py`, `tests/modules/runs/adapters/test_workflow_controller_steps.py`.
- Project rules (`CLAUDE.md`, `AGENTS.md`, plan lines 66–79): no `#` comments in `unlit/` or `tests/`; docstrings
  state the contract only; tests run real code, only edges faked; nothing added to `tests/fakes/`;
  `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/` untouched;
  no existing file edited; the new test written first; `uv run xarch where <path>` before creating a file (done: both
  paths are placed as below); the gates `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`
  green with this card alone; at most 300 changed lines (`git diff -M --numstat`), and a change that would pass it
  stops and says so.

## Facts of today's code the design rests on

- `workflow`'s contract (`unlit/modules/workflow/contract/__init__.py`) exports the commands `ReadCard(repo, card_id)`,
  `ReadCardTree(repo, card_id)`, `ReadBoardRoots(repo)` (`contract/commands.py:146-168`), the results
  `CardRead(card)`, `CardTreeRead(node)`, `BoardRootsRead(nodes: tuple[CardNode, ...])`,
  `BoardRefused(message, error_type: str | None)` (`contract/results.py:266`), `StepRefused(message)`
  (`contract/results.py:43`), the unions `ReadCardResult`, `ReadCardTreeResult`, `ReadBoardRootsResult`
  (`contract/results.py:302-310`), and `workflow`'s `Card` and `CardNode` models (re-exported from
  `workflow/domain/published.py`; defined in `workflow/domain/board.py`). Each union is exactly
  `<Read> | BoardRefused | StepRefused`.
- The controller methods `read_card`, `read_card_tree`, `read_board_roots` (`workflow/application/controller.py:386-430`)
  answer `StepRefused("<use_case> needs an absolute path for repo, got <repr>")` when `repo` is not absolute, without
  asking the board (`required_repo`, `workflow/application/logic/repository_git.py:5-12`). `Path("")` is not absolute
  (`str(Path(""))` is `"."`), so its message ends `got PosixPath('.')`.
- `runs`' `Card` and `CardNode` (`runs/domain/published.py:37-71`) have the same fields as `workflow`'s and ignore
  unknown keys, so `model_validate(each.model_dump())` carries every field, children nested at their depth.
- `runs`' `BoardError(message, *, error_type=None)` (`runs/domain/errors.py:48-59`): `.message`, `.error_type`,
  `str(error) == message`.
- The class that serves the program today, `unlit/bootstrap/board_module_runs_board.py`, validates the same way
  (`_node`, `Card.model_validate(...model_dump())`) and raises `BoardError(error.message, error_type=error.error_type)`
  for the board's error. For a located root (every caller today, below) the new adapter's answers equal it: the same
  cards and nodes, the same message and `error_type` on a board refusal.
- The stop condition does not hold (explore step, re-read for this spec): all 22 direct calls of
  `board.(roots|tree|show|comment_add|comment_list|write_lock)(` in `unlit/modules/runs/` and the one handed to
  `asyncio.to_thread` in `application/services/live_board_service.py:152` pass a located root or a `Path`-typed
  `repo_dir`. No caller passes `None`.
- The sibling adapter `unlit/modules/runs/adapters/workflow_controller_steps.py` is the pattern: a private `Protocol`
  (`_Workflow`) naming only the controller methods it calls, taken in `__init__`, each `Result` translated with
  `match`/`case`.

## Observable behaviour

### `WorkflowRunsBoard` (`unlit/modules/runs/adapters/workflow_runs_board.py`, new)

- Built as `WorkflowRunsBoard(workflow)`, where `workflow` is anything with the controller methods
  `read_board_roots(ReadBoardRoots) -> ReadBoardRootsResult`, `read_card_tree(ReadCardTree) -> ReadCardTreeResult` and
  `read_card(ReadCard) -> ReadCardResult` (a private `Protocol` in the file declares exactly those three). Nothing in the
  program builds it yet.
- `roots(*, repo_dir=None) -> list[CardNode]`: sends exactly one `ReadBoardRoots(repo)`; on `BoardRootsRead(nodes)`
  answers a new list of `runs`' `CardNode`, one per node, in the order given, each with its whole subtree validated
  (children at their depth, every field kept); `BoardRootsRead(())` answers `[]`.
- `tree(card_id, *, repo_dir=None) -> CardNode`: sends exactly one `ReadCardTree(repo, card_id)`, `card_id` as given;
  on `CardTreeRead(node)` answers `runs`' `CardNode` with the whole subtree.
- `show(card_id, *, repo_dir=None) -> Card`: sends exactly one `ReadCard(repo, card_id)`; on `CardRead(card)` answers
  `runs`' `Card` with every field (`parent_id`, `description`, `blocked_by`, `created_at` included).
- `repo` in every command is `repo_dir` as given when it is a `Path`, and `Path("")` when it is `None`. The adapter
  never reads the working directory and never resolves or makes absolute a path it is given.
- Refusals, the same for all three reads, written **once** in the file (one private helper; the guard `no-duplicates`
  is active):
  - `BoardRefused(message, error_type)` raises `runs`' `BoardError` with `.message == message` and
    `.error_type == error_type` (a `None` kept `None`).
  - `StepRefused(message)` raises `runs`' `BoardError` with `.message == message` and `.error_type is None`.
  - `str(error)` is exactly the message in both cases. No other exception type is raised for a refusal.
- A call with no repository (`repo_dir=None`) sends `Path("")`; `workflow` answers `StepRefused`, so the call raises
  `BoardError` with `workflow`'s message (e.g. `read_card needs an absolute path for repo, got PosixPath('.')`).
- The class docstring states the contract: `RunsBoard`'s reads over `workflow`'s controller, answered in `runs`' own
  `Card` and `CardNode`; every refusal a `BoardError` with the board's or the workflow's message, unchanged, and the
  board's `error_type`; a call with no repository is refused. No history, no comparison with the old class.
- It does **not** have `comment_add`, `comment_list` or `write_lock` in this card. It does not yet satisfy `RunsBoard`
  structurally; nothing assigns it to a `RunsBoard`, and `xarch check --strict` accepts that (card: tried).

### What does not change

- `unlit/bootstrap/board_module_runs_board.py` keeps serving the program; `bootstrap/app.py` is not touched; no
  existing test is edited. Every caller of `RunsBoard` sees exactly what it sees today.

## Tests

One new file, written first: `tests/modules/runs/adapters/test_workflow_runs_board.py`, **unit tier**. Why unit: it
proves an adapter's translation by handing the adapter a stub of what it wraps and checking what comes back, with no
port, no I/O, no clock (`xarch where`: "tier proves … an adapter's translation"; parent D5). It may import only
`runs`' `adapters/`, `application/ports/`, `domain/`, `kernel/` and any module's `contract/` (so `workflow`'s `Card`
and `CardNode` come from `unlit.modules.workflow.contract`, aliased so they do not clash with `runs`' own).

- A module docstring states the contract under test (as in `test_workflow_controller_steps.py`).
- A private stub class `_StubWorkflow(answer)` with `read_board_roots`, `read_card_tree`, `read_card`: each appends the
  command to `self.sent` and returns `answer`. Paths are fixed literals such as `Path("/w/repo")`; nothing touches the
  disk.

| # | Test | Asserts |
|---|---|---|
| 1 | `roots` answered | Stub answers `BoardRootsRead` of two root nodes, the first with a child that has a child (fields `description`, `blocked_by`, `created_at` set). The answer `==` the list of `runs.CardNode` built with the same fields and nesting, in order; every element `isinstance` `runs`' `CardNode` (children too); `sent == [ReadBoardRoots(REPO)]`. |
| 2 | `roots` of an empty board | `BoardRootsRead(())` answers `[]` (a `list`). |
| 3 | `roots` board-refused | `BoardRefused("no project registered for /w/repo", "ProjectNotFound")` raises `BoardError` with that `.message`, that `.error_type`, `str(error)` equal to the message; command sent. |
| 4 | `roots` step-refused | `StepRefused("read_board_roots needs …")` raises `BoardError`, `.message` that text, `.error_type is None`; command sent. |
| 5 | `tree` answered | `CardTreeRead(node with one child)` answers the equal `runs.CardNode`, nested; `sent == [ReadCardTree(REPO, "m1")]`. |
| 6 | `tree` board-refused, no kind | `BoardRefused("card not found: zz", None)` raises `BoardError`, `.error_type is None`; command sent. |
| 7 | `tree` step-refused | as 4, for `ReadCardTree`. |
| 8 | `show` answered | `CardRead(card with parent_id, description, blocked_by, created_at)` answers the equal `runs.Card`, `isinstance` `runs`' `Card`; `sent == [ReadCard(REPO, "c1")]`. |
| 9 | `show` board-refused | `BoardRefused(msg, "CardNotFound")` raises `BoardError` with both fields; command sent. |
| 10 | `show` step-refused | as 4, for `ReadCard`. |
| 11 | a call with no repository | Parametrized over the three reads (called with `repo_dir` omitted): the stub answers `StepRefused("<use_case> needs an absolute path for repo, got PosixPath('.')")`; the call raises `BoardError` with that message and `.error_type is None`, and the one command sent has `repo == Path("")`. |

Each case sends exactly one command; the assertion on `sent` is a list equality, so a second command fails it.
No integration or acceptance test is added: `workflow`'s integration tables for these three results exist since 4.1,
and the adapter is not wired until `board-switch`.

## Out of scope

- `comment_add`, `comment_list` and `write_lock` of `WorkflowRunsBoard`, and `BoardLockRefused` →
  `BoardLockError(message, kind=...)`: the next card (plan `runs-board`, the rest).
- Wiring the adapter into `bootstrap/app.py`, deleting `unlit/bootstrap/board_module_runs_board.py`, moving the
  statuses adapter: card `board-switch` (plan lines 278–290).
- Any change to `workflow` (its use cases and integration tables are done by 4.1–4.4) or to `runs`' port, domain or
  services.

## Stop conditions

- A call of `RunsBoard` in `unlit/modules/runs/` can pass no repository (re-read the 22 direct calls with
  `grep -rnE "board\.(roots|tree|show|comment_add|comment_list|write_lock)\(" unlit/modules/runs` and the `to_thread`
  call in `application/services/live_board_service.py`). Not met on 2026-12-27.
- The change would pass 300 changed lines (`git diff -M --numstat`); estimate about 190 (about 75 + 115).
- A gate cannot be made green without touching a file this card may not touch.

## For the planner

- Two tasks at most, or one: the test file first (red: import fails), then the adapter (green). Files:
  create `unlit/modules/runs/adapters/workflow_runs_board.py`, create
  `tests/modules/runs/adapters/test_workflow_runs_board.py`. Nothing else.
- Follow the writing-plans format of the brief; the plan's Review Focus should carry at least: a `None` `repo_dir` on
  every read (row 11), a `BoardRefused` with `error_type=None` (row 6), an empty roots tuple (row 2), deep nesting kept
  (row 1), and every `Card` field kept (row 8).
- Commit with the `Plan-Hash` trailer the workflow supplies; this spec is committed by the workflow's `docs_commit`.

---

# 4.5 runs: the board adapter over workflow, its card reads — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `runs` gets `WorkflowRunsBoard`, an adapter over `workflow`'s controller whose `roots`, `tree` and `show`
each send one `workflow` command and answer `runs`' own `CardNode`/`Card`, or raise `runs`' `BoardError`.

**Architecture:** One new adapter file in `unlit/modules/runs/adapters/`, shaped like its sibling
`workflow_controller_steps.py`: a private `Protocol` (`_Workflow`) naming the three controller methods it calls, taken
in `__init__`; each read `match`es the `Result`, validates the answer into `runs`' models with
`model_validate(each.model_dump())`, and hands both refusals to one private helper `_refusal` that builds the
`BoardError`. A `None` `repo_dir` is sent as `Path("")`, which `workflow` refuses. One new unit-tier test file, written
first, drives the adapter over a private stub of the controller.

**Tech Stack:** Python 3.13, pydantic v2 models, `dataclasses` pattern matching, pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/4-5-runs-the-board-74bceea0.md` (prepended above).

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (tool directives like `# noqa` excepted; none are needed here).
- Docstrings state the contract only: no history, no implementation, no comparison with the old class or with `am`.
- Tests run real code, only edges faked; nothing added to `tests/fakes/`.
- `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/` untouched;
  no existing file edited (`unlit/bootstrap/board_module_runs_board.py` and `bootstrap/app.py` included).
- The adapter imports only `runs`' own `domain/` and `unlit.modules.workflow.contract`; the test imports only `runs`'
  `adapters/` and `domain/` and `unlit.modules.workflow.contract` (never `bootstrap/`, never `workflow`'s controller,
  domain or application).
- The adapter never uses `Path.cwd`, `os.getcwd`, `.resolve()`, `.absolute()`, `.expanduser()`, `os.environ` (`xarch
  where` "never uses"); a `None` `repo_dir` becomes `Path("")`, nothing else.
- The refusal translation is written once (guard `no-duplicates` is active).
- Line length 140 (`ruff.toml`).
- Gates green with this card alone: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- At most 300 changed lines (`git diff -M --numstat`); estimate 69 + 215 = 284 (checked by a dry run of both files). If it would pass 300, stop and say so.
- STEP LIMIT for whoever executes: run only the one new test file, never the whole suite or whole folders; the verify
  step runs the gates.
- Process safety: never `pkill`/`killall`; stop a stuck test with `timeout 300 uv run pytest ...`.

## Review Focus

1. A call with no repository (`repo_dir` omitted) on every one of the three reads: the command carries `Path("")`, never
   a resolved working directory, and `workflow`'s `StepRefused` comes back as `BoardError` with `error_type is None`
   (test `test_a_call_with_no_repository_is_refused`, parametrized over `roots`, `tree`, `show`).
2. A `BoardRefused` whose `error_type` is `None`: the `BoardError` keeps `None`, it does not invent a kind
   (`test_tree_board_refused_without_a_kind_keeps_none`).
3. An empty board: `BoardRootsRead(())` answers `[]`, a `list`, not a tuple and not an error
   (`test_roots_of_an_empty_board_is_an_empty_list`).
4. Deep nesting: a grandchild keeps its depth and every field, and every node down the tree is `runs`' `CardNode`
   (`test_roots_answers_every_root_with_its_whole_subtree`).
5. Every `Card` field kept by `show`: `parent_id`, `description`, `blocked_by`, `created_at`
   (`test_show_answers_the_card_with_every_field`).

---

### Task 1: `WorkflowRunsBoard` — the three card reads over `workflow`'s controller

**Files:**
- Create: `tests/modules/runs/adapters/test_workflow_runs_board.py`
- Create: `unlit/modules/runs/adapters/workflow_runs_board.py`

**Interfaces:**
- Consumes (all from `unlit.modules.workflow.contract`, existing since 4.1):
  - Commands (frozen dataclasses): `ReadBoardRoots(repo: Path)`, `ReadCardTree(repo: Path, card_id: str)`,
    `ReadCard(repo: Path, card_id: str)`.
  - Results (frozen dataclasses, positional pattern matching works): `BoardRootsRead(nodes: tuple[CardNode, ...])`,
    `CardTreeRead(node: CardNode)`, `CardRead(card: Card)`, `BoardRefused(message: str, error_type: str | None)`,
    `StepRefused(message: str)`.
  - Unions: `ReadBoardRootsResult = BoardRootsRead | BoardRefused | StepRefused`,
    `ReadCardTreeResult = CardTreeRead | BoardRefused | StepRefused`, `ReadCardResult = CardRead | BoardRefused | StepRefused`.
  - `workflow`'s pydantic models `Card(id, title, status, parent_id=None, description=None, blocked_by=[], created_at=None)`
    and `CardNode(id, title, status, description=None, blocked_by=[], created_at=None, children=[])`.
  - `runs`' `Card`, `CardNode` (`unlit.modules.runs.domain.published`, same fields, `extra="ignore"`) and
    `BoardError(message, *, error_type=None)` with `.message`, `.error_type`, `str(error) == message`
    (`unlit.modules.runs.domain.errors`).
- Produces:
  - `WorkflowRunsBoard(workflow)` in `unlit.modules.runs.adapters.workflow_runs_board`, with
    `roots(*, repo_dir: Path | None = None) -> list[CardNode]`,
    `tree(card_id: str, *, repo_dir: Path | None = None) -> CardNode`,
    `show(card_id: str, *, repo_dir: Path | None = None) -> Card` (`runs`' types). The next card adds `comment_add`,
    `comment_list`, `write_lock` to the same class; `board-switch` wires it.

Background the engineer needs:

- `workflow`'s controller answers `StepRefused("<use_case> needs an absolute path for repo, got <repr>")` for a repo
  that is not absolute; `Path("")` prints as `PosixPath('.')`, so for `read_card` the message is
  `read_card needs an absolute path for repo, got PosixPath('.')`. The test stub plays the controller, so the test hands
  that exact message to the stub; the adapter only passes it through.
- pydantic models compare equal when they are the same class with equal fields, so a list of `runs.CardNode` can be
  compared to an expected list with `==`. A `workflow.CardNode` never equals a `runs.CardNode` (different classes), so
  the `==` assertions also prove the translation happened; the `isinstance` checks make that explicit.
- `workflow`'s `Card`/`CardNode` are imported aliased (`Card as WorkflowCard`, `CardNode as WorkflowNode`) so they do
  not clash with `runs`' own.

- [ ] **Step 1: Write the failing test**

Create `tests/modules/runs/adapters/test_workflow_runs_board.py` with exactly this content:

```python
"""Unit: `WorkflowRunsBoard` answers `RunsBoard`'s card reads over `workflow`'s controller, one command per call:
`roots` sends `ReadBoardRoots`, `tree` sends `ReadCardTree` and `show` sends `ReadCard`, each with the repository as given
and the card id as given. A read answers `runs`' own `CardNode` or `Card` with every field and every descendant at its
depth, the roots in the order given and `[]` for a board with none. A `BoardRefused` raises `BoardError` with the board's
message and its `error_type` (`None` kept `None`); a `StepRefused` raises `BoardError` with the workflow's message and no
`error_type`; `str(error)` is the message. A call with no repository sends `Path("")` and is refused."""
from collections.abc import Callable
from pathlib import Path

import pytest

from unlit.modules.runs.adapters.workflow_runs_board import WorkflowRunsBoard
from unlit.modules.runs.domain.errors import BoardError
from unlit.modules.runs.domain.published import Card, CardNode
from unlit.modules.workflow.contract import (
    BoardRefused,
    BoardRootsRead,
    CardRead,
    CardTreeRead,
    ReadBoardRoots,
    ReadCard,
    ReadCardTree,
    StepRefused,
)
from unlit.modules.workflow.contract import Card as WorkflowCard
from unlit.modules.workflow.contract import CardNode as WorkflowNode

REPO = Path("/w/repo")
CREATED = "2026-12-27T10:00:00+00:00"

_Answer = BoardRootsRead | CardTreeRead | CardRead | BoardRefused | StepRefused
_Command = ReadBoardRoots | ReadCardTree | ReadCard


class _StubWorkflow:
    """Answers every read with `answer`; keeps each command sent, in order."""

    def __init__(self, answer: _Answer) -> None:
        self.answer = answer
        self.sent: list[_Command] = []

    def read_board_roots(self, cmd: ReadBoardRoots) -> _Answer:
        self.sent.append(cmd)
        return self.answer

    def read_card_tree(self, cmd: ReadCardTree) -> _Answer:
        self.sent.append(cmd)
        return self.answer

    def read_card(self, cmd: ReadCard) -> _Answer:
        self.sent.append(cmd)
        return self.answer


def _assert_all_runs_nodes(node: CardNode) -> None:
    assert isinstance(node, CardNode)
    for child in node.children:
        _assert_all_runs_nodes(child)


def test_roots_answers_every_root_with_its_whole_subtree():
    grandchild = WorkflowNode(id="s1", title="Subtask", status="todo", description="do it", blocked_by=["s0"],
                              created_at=CREATED)
    child = WorkflowNode(id="t1", title="Story", status="doing", children=[grandchild])
    first = WorkflowNode(id="m1", title="Milestone one", status="doing", description="the first", created_at=CREATED,
                         children=[child])
    second = WorkflowNode(id="m2", title="Milestone two", status="todo")
    stub = _StubWorkflow(BoardRootsRead((first, second)))

    answer = WorkflowRunsBoard(stub).roots(repo_dir=REPO)

    expected = [
        CardNode(id="m1", title="Milestone one", status="doing", description="the first", created_at=CREATED, children=[
            CardNode(id="t1", title="Story", status="doing", children=[
                CardNode(id="s1", title="Subtask", status="todo", description="do it", blocked_by=["s0"], created_at=CREATED),
            ]),
        ]),
        CardNode(id="m2", title="Milestone two", status="todo"),
    ]
    assert answer == expected
    assert isinstance(answer, list)
    for each in answer:
        _assert_all_runs_nodes(each)
    assert stub.sent == [ReadBoardRoots(REPO)]


def test_roots_of_an_empty_board_is_an_empty_list():
    stub = _StubWorkflow(BoardRootsRead(()))

    answer = WorkflowRunsBoard(stub).roots(repo_dir=REPO)

    assert answer == []
    assert isinstance(answer, list)
    assert stub.sent == [ReadBoardRoots(REPO)]


def test_roots_board_refused_raises_board_error_with_its_kind():
    stub = _StubWorkflow(BoardRefused("no project registered for /w/repo", "ProjectNotFound"))

    with pytest.raises(BoardError) as raised:
        WorkflowRunsBoard(stub).roots(repo_dir=REPO)

    assert raised.value.message == "no project registered for /w/repo"
    assert raised.value.error_type == "ProjectNotFound"
    assert str(raised.value) == "no project registered for /w/repo"
    assert stub.sent == [ReadBoardRoots(REPO)]


def test_roots_step_refused_raises_board_error_without_a_kind():
    message = "read_board_roots needs an absolute path for repo, got PosixPath('w')"
    stub = _StubWorkflow(StepRefused(message))

    with pytest.raises(BoardError) as raised:
        WorkflowRunsBoard(stub).roots(repo_dir=REPO)

    assert raised.value.message == message
    assert raised.value.error_type is None
    assert str(raised.value) == message
    assert stub.sent == [ReadBoardRoots(REPO)]


def test_tree_answers_the_node_with_its_subtree():
    node = WorkflowNode(id="m1", title="Milestone", status="doing", blocked_by=["m0"], children=[
        WorkflowNode(id="t1", title="Story", status="todo", description="a story", created_at=CREATED),
    ])
    stub = _StubWorkflow(CardTreeRead(node))

    answer = WorkflowRunsBoard(stub).tree("m1", repo_dir=REPO)

    assert answer == CardNode(id="m1", title="Milestone", status="doing", blocked_by=["m0"], children=[
        CardNode(id="t1", title="Story", status="todo", description="a story", created_at=CREATED),
    ])
    _assert_all_runs_nodes(answer)
    assert stub.sent == [ReadCardTree(REPO, "m1")]


def test_tree_board_refused_without_a_kind_keeps_none():
    stub = _StubWorkflow(BoardRefused("card not found: zz", None))

    with pytest.raises(BoardError) as raised:
        WorkflowRunsBoard(stub).tree("zz", repo_dir=REPO)

    assert raised.value.message == "card not found: zz"
    assert raised.value.error_type is None
    assert str(raised.value) == "card not found: zz"
    assert stub.sent == [ReadCardTree(REPO, "zz")]


def test_tree_step_refused_raises_board_error_without_a_kind():
    message = "read_card_tree needs an absolute path for repo, got PosixPath('w')"
    stub = _StubWorkflow(StepRefused(message))

    with pytest.raises(BoardError) as raised:
        WorkflowRunsBoard(stub).tree("m1", repo_dir=REPO)

    assert raised.value.message == message
    assert raised.value.error_type is None
    assert str(raised.value) == message
    assert stub.sent == [ReadCardTree(REPO, "m1")]


def test_show_answers_the_card_with_every_field():
    card = WorkflowCard(id="c1", title="A card", status="blocked", parent_id="t1", description="the card",
                        blocked_by=["c0", "c9"], created_at=CREATED)
    stub = _StubWorkflow(CardRead(card))

    answer = WorkflowRunsBoard(stub).show("c1", repo_dir=REPO)

    assert answer == Card(id="c1", title="A card", status="blocked", parent_id="t1", description="the card",
                          blocked_by=["c0", "c9"], created_at=CREATED)
    assert isinstance(answer, Card)
    assert stub.sent == [ReadCard(REPO, "c1")]


def test_show_board_refused_raises_board_error_with_its_kind():
    stub = _StubWorkflow(BoardRefused("card not found: c1", "CardNotFound"))

    with pytest.raises(BoardError) as raised:
        WorkflowRunsBoard(stub).show("c1", repo_dir=REPO)

    assert raised.value.message == "card not found: c1"
    assert raised.value.error_type == "CardNotFound"
    assert str(raised.value) == "card not found: c1"
    assert stub.sent == [ReadCard(REPO, "c1")]


def test_show_step_refused_raises_board_error_without_a_kind():
    message = "read_card needs an absolute path for repo, got PosixPath('w')"
    stub = _StubWorkflow(StepRefused(message))

    with pytest.raises(BoardError) as raised:
        WorkflowRunsBoard(stub).show("c1", repo_dir=REPO)

    assert raised.value.message == message
    assert raised.value.error_type is None
    assert str(raised.value) == message
    assert stub.sent == [ReadCard(REPO, "c1")]


@pytest.mark.parametrize("use_case, read, command", [
    ("read_board_roots", lambda board: board.roots(), ReadBoardRoots(Path(""))),
    ("read_card_tree", lambda board: board.tree("m1"), ReadCardTree(Path(""), "m1")),
    ("read_card", lambda board: board.show("c1"), ReadCard(Path(""), "c1")),
])
def test_a_call_with_no_repository_is_refused(use_case: str, read: Callable[[WorkflowRunsBoard], object], command: _Command):
    message = f"{use_case} needs an absolute path for repo, got PosixPath('.')"
    stub = _StubWorkflow(StepRefused(message))

    with pytest.raises(BoardError) as raised:
        read(WorkflowRunsBoard(stub))

    assert raised.value.message == message
    assert raised.value.error_type is None
    assert stub.sent == [command]
    assert stub.sent[0].repo == Path("")
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/runs/adapters/test_workflow_runs_board.py`
Expected: FAIL at collection with
`ModuleNotFoundError: No module named 'unlit.modules.runs.adapters.workflow_runs_board'`.

- [ ] **Step 3: Write the adapter**

Create `unlit/modules/runs/adapters/workflow_runs_board.py` with exactly this content:

```python
from pathlib import Path
from typing import Protocol

from unlit.modules.runs.domain.errors import BoardError
from unlit.modules.runs.domain.published import Card, CardNode
from unlit.modules.workflow.contract import (
    BoardRefused,
    BoardRootsRead,
    CardRead,
    CardTreeRead,
    ReadBoardRoots,
    ReadBoardRootsResult,
    ReadCard,
    ReadCardResult,
    ReadCardTree,
    ReadCardTreeResult,
    StepRefused,
)


class _Workflow(Protocol):
    def read_board_roots(self, cmd: ReadBoardRoots) -> ReadBoardRootsResult: ...

    def read_card_tree(self, cmd: ReadCardTree) -> ReadCardTreeResult: ...

    def read_card(self, cmd: ReadCard) -> ReadCardResult: ...


class WorkflowRunsBoard:
    """`RunsBoard`'s card reads over the `workflow` module's controller, called in-process, answered in `runs`' own
    `Card` and `CardNode` with every field and every descendant at its depth. Every refusal is a `BoardError` carrying
    the board's or the workflow's message unchanged, with the board's `error_type` (`None` when the board gave none or
    the workflow refused the input). A call with no repository is refused."""

    def __init__(self, workflow: _Workflow) -> None:
        self._workflow = workflow

    def roots(self, *, repo_dir: Path | None = None) -> list[CardNode]:
        match self._workflow.read_board_roots(ReadBoardRoots(_repo(repo_dir))):
            case BoardRootsRead(nodes):
                return [CardNode.model_validate(each.model_dump()) for each in nodes]
            case BoardRefused() | StepRefused() as refused:
                raise _refusal(refused)

    def tree(self, card_id: str, *, repo_dir: Path | None = None) -> CardNode:
        match self._workflow.read_card_tree(ReadCardTree(_repo(repo_dir), card_id)):
            case CardTreeRead(node):
                return CardNode.model_validate(node.model_dump())
            case BoardRefused() | StepRefused() as refused:
                raise _refusal(refused)

    def show(self, card_id: str, *, repo_dir: Path | None = None) -> Card:
        match self._workflow.read_card(ReadCard(_repo(repo_dir), card_id)):
            case CardRead(card):
                return Card.model_validate(card.model_dump())
            case BoardRefused() | StepRefused() as refused:
                raise _refusal(refused)


def _repo(repo_dir: Path | None) -> Path:
    return Path("") if repo_dir is None else repo_dir


def _refusal(refused: BoardRefused | StepRefused) -> BoardError:
    match refused:
        case BoardRefused(message, error_type):
            return BoardError(message, error_type=error_type)
        case StepRefused(message):
            return BoardError(message)
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/runs/adapters/test_workflow_runs_board.py`
Expected: PASS, `13 passed` (10 single tests + 3 parametrized rows).

- [ ] **Step 5: Lint and architecture check on the two new files**

Run: `uv run ruff check unlit/modules/runs/adapters/workflow_runs_board.py tests/modules/runs/adapters/test_workflow_runs_board.py`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no violation. (It checks the whole profile but is quick; it is the architecture gate, not the test suite.) If
`no-duplicates` flags the test's three `*_step_refused_*` tests, fold them into one parametrized test over the three reads
(same assertions, `REPO` instead of `Path("")`) and re-run Steps 4–5; do not change the adapter's single `_refusal`.

- [ ] **Step 6: Check the size**

Run: `git add -N unlit/modules/runs/adapters/workflow_runs_board.py tests/modules/runs/adapters/test_workflow_runs_board.py && git diff -M --numstat`
Expected: two lines, together 284 added lines (69 + 215). If over 300, stop and report.

- [ ] **Step 7: Commit**

```bash
git add tests/modules/runs/adapters/test_workflow_runs_board.py unlit/modules/runs/adapters/workflow_runs_board.py
git commit -m "feat(runs): read the board's roots, a card's tree and a card through workflow's controller"
```

(The workflow adds the `Plan-Hash` trailer; if committing by hand outside the workflow, add the `Plan-Hash:` trailer the
docs commit of this plan carries.)

---

## Self-review against the spec

1. **Spec coverage.**
   - `WorkflowRunsBoard(workflow)` with a private `Protocol` naming exactly `read_board_roots`, `read_card_tree`,
     `read_card`: Task 1 Step 3 (`_Workflow`).
   - `roots` one `ReadBoardRoots`, new list in order, whole subtrees, `()` → `[]`: Step 3; tests rows 1, 2.
   - `tree` one `ReadCardTree(repo, card_id)`, whole subtree: Step 3; row 5.
   - `show` one `ReadCard`, every field: Step 3; row 8.
   - `repo` as given, `Path("")` for `None`, never resolved: `_repo`; row 11 (all three reads) and every `sent ==` with `REPO`.
   - Refusals written once: `_refusal`; `BoardRefused` → `.message`, `.error_type` (rows 3, 9; `None` row 6);
     `StepRefused` → `.error_type is None` (rows 4, 7, 10, 11); `str(error)` equals the message (rows 3, 4, 6, 7, 9, 10).
   - Class docstring states the contract without history: Step 3.
   - No `comment_add`/`comment_list`/`write_lock`; nothing wired; no existing file edited: Files list has two creates only.
   - Test shape (module docstring, `_StubWorkflow(answer)` keeping `sent`, fixed `Path` literals, only `runs` and
     `workflow.contract` imports): Step 1.
   - Gates and the 300-line limit: Steps 5, 6; the full suite is the verify step's.
2. **Placeholders.** None: both files are given in full.
3. **Type consistency.** `WorkflowRunsBoard`, `roots`/`tree`/`show` signatures, `ReadBoardRoots(repo)`,
   `ReadCardTree(repo, card_id)`, `ReadCard(repo, card_id)` and the result field names (`nodes`, `node`, `card`,
   `message`, `error_type`) match the contract read in `unlit/modules/workflow/contract/{commands,results}.py`.
4. **Review Focus.** Each of the five lines names the test in Step 1 that pins it.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 0b6dc31f -->
