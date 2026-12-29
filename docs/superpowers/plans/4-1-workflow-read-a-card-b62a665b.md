# 4.1 workflow: read a card — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `WorkflowController.read_card(ReadCard(repo, card_id))` answers one card of the board of an absolute repository
as `CardRead | BoardRefused | StepRefused`, through a new `BoardService`.

**Architecture:** A new application service `BoardService(board: BoardPort)` requires an absolute `repo` with
`required_repo`, then asks `BoardPort.show`. The controller validates `repo` itself (a `ValueError` becomes
`StepRefused`), calls the service, and turns `BoardError` into `BoardRefused(message, error_type)`. The two construction
sites of `WorkflowController` (`unlit/bootstrap/app.py`, `tests/modules/workflow/application/wired.py`) pass
`board=BoardService(<the board port>)`.

**Tech Stack:** Python 3.13, frozen dataclasses, pydantic `Card`, pytest (parametrized integration table over the real
board in the sandbox), `uv run ruff check`, `uv run xarch check --strict`.

**Spec:** `docs/superpowers/specs/4-1-workflow-read-a-card-b62a665b.md` (prepended below).

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` excepted).
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- Tests run real code, only edges faked; nothing added to `tests/fakes/`.
- `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml` and `tests/recordings/` untouched.
- New tests written first; `uv run xarch where <path>` before creating a file.
- The three gates green with this card alone: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- At most 300 changed lines (`git diff -M --numstat`); a change that would pass it stops and says so.
- `BoardFailed`, `SetCardStatus`, `SetCardStatusResult` and `RollupService` are not touched; no existing test is edited
  except `wired.py`.
- If `uv run xarch check --strict` reports `board_service.py` as a file no test reaches, stop and report it; do not add
  `tests/modules/workflow/application/services/test_board_service.py`.
- Line length 140 (`ruff.toml`).
- Temporary files only through `tempfile` or `tmp_path`; never kill processes by name or pattern.

## Review Focus

1. A `repo` given as a `str` rather than a `Path` that is absolute — it is accepted and the card is read (row "an
   absolute repo given as text is read too").
2. A blank or whitespace `repo`, or one that is not a path at all (`None`) — `StepRefused` with `required_repo`'s text,
   board not asked (rows "a blank repo is refused before the board", "a repo that is no path is refused before the
   board").
3. An absolute `repo` with no registered project — a `BoardError` other than "card not found" keeps the board's message
   and its `error_type` (row "a folder with no project is refused with the board's message and type").
4. A card whose status the board derives (`blocked`) — answered as the board resolves it, `blocked_by` kept (row "a card
   is read as the board shows it, its derived status included").
5. The read takes no lock — no board lock file appears after a read (test `test_a_read_takes_no_board_lock`).

A `BoardError` with `error_type=None` cannot be produced by the real board for `show`; the controller passes
`error.error_type` through unchanged, so `None` stays `None`. No test fakes the board for it (fakes only at edges).

---

## The spec

# 4.1 workflow: read a card — design spec

Card `b62a665b-02a8-4443-988e-621a9883ea86`, plan key `bootstrap-untangle/read-card`. Parent spec:
`docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md` on the local branch `docs/bootstrap-untangle-spec`
(not in this worktree; read it with `git show docs/bootstrap-untangle-spec:<path>`). Where this spec and the parent
plan differ, the card is right.

## Goal

`workflow`'s controller answers a new use case, `ReadCard`: one card of the board of an absolute repository, as a
`Result` value. It is the first of the six board use cases of parent §5.2 (parent lines 279–314) that let `runs` reach
the board through `workflow` (parent D2, lines 179–205; requirement `R-BOARD`, line 47). Its integration table is the
part of `R-TESTS` (line 49) that this card owns.

## Inherited constraints

- `BoardService(board: BoardPort)` is new, in `unlit/modules/workflow/application/services/board_service.py`. Each
  method requires an absolute `repo` with `required_repo`, then asks the port, so it is not a plain forward and the
  guard `pass-through` does not report it (parent §5.2, lines 281–283).
- `ReadCard(repo, card_id)` answers `ReadCardResult = CardRead(card) | BoardRefused | StepRefused` (parent §5.2
  table, line 287).
- `BoardRefused(message, error_type)` carries both fields of `workflow`'s `BoardError`; it is a new variant, and
  `BoardFailed(message)` of `SetCardStatus` is not touched (parent §5.2, lines 294–295).
- The controller takes the service as the keyword `board=`; `bootstrap/app.py` builds `BoardService(ports.board)`;
  `tests/modules/workflow/application/wired.py`, which builds a controller of its own, hands it one too (parent §5.2,
  lines 300–301).
- Every new `Result` of `workflow` has its integration table (`R-TESTS`, parent line 49; D2 consequences, lines
  196–197: `guards.scenario-coverage`).
- Project rules (`CLAUDE.md`, and the parent plan's "Rules that bind every task"): no `#` comments in `unlit/` or
  `tests/`; docstrings state the contract only; tests run real code, only edges faked; nothing added to
  `tests/fakes/`; `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml` and
  `tests/recordings/` untouched; new tests written first; `uv run xarch where <path>` before creating a file; the three
  gates green with this card alone; at most 300 changed lines (`git diff -M --numstat`), and a change that would pass
  it stops and says so.

## Observable behaviour

### Contract (`unlit/modules/workflow/contract/`)

- `ReadCard(repo: Path, card_id: str)` — frozen dataclass in `commands.py`, beside `SetCardStatus`.
- `CardRead(card: Card)` — frozen dataclass in `results.py`; `Card` is `workflow`'s published `Card`
  (`unlit.modules.workflow.domain.published`).
- `BoardRefused(message: str, error_type: str | None)` — frozen dataclass in `results.py`.
- `ReadCardResult = CardRead | BoardRefused | StepRefused` in `results.py`, with a docstring like its neighbours'.
- All four names are imported in `contract/__init__.py` and listed in its `__all__`.

### `WorkflowController.read_card(cmd: ReadCard) -> ReadCardResult`

1. `repo` not an absolute path (relative, empty, whitespace, not a `str`/`Path`): `StepRefused` with the text of
   `required_repo(cmd.repo, "read_card")`'s `ValueError`, e.g.
   `StepRefused("read_card needs an absolute path for repo, got PosixPath('repo')")`. The board is not asked.
2. The board answers the card: `CardRead(card)`, the card exactly as `BoardPort.show(card_id, repo_dir=<repo>)` gives
   it — status as the board resolves it, `parent_id`, `blocked_by`, `created_at` as the board stamped it.
3. The board raises `workflow`'s `BoardError`: `BoardRefused(error.message, error.error_type)`. For an unknown card
   that is `BoardRefused("no card, issue, or document with id <id>", "CardNotFoundError")`.
4. Any other exception propagates unchanged.

The read takes no lock and writes nothing (the port's contract: reads take no lock, nothing cached).

### `BoardService.show(repo: object, card_id: str) -> Card`

Requires an absolute `repo` with `required_repo(repo, "read_card")` (raises its `ValueError` otherwise, before the port
is asked), then answers `self._board.show(card_id, repo_dir=Path(<the stripped text>))`. `BoardError` from the port
propagates. The controller validates `repo` itself before calling it (step 1), so the service's own check never fires
through the controller; it exists so the service is not a plain forward.

### Wiring

- `WorkflowController.__init__` gains the keyword-only parameter `board: BoardService`.
- `unlit/bootstrap/app.py`'s `_workflow()` passes `board=BoardService(ports.board)` (the same `ports.board` that
  `RollupService` already gets).
- `tests/modules/workflow/application/wired.py`'s `no_wait_controller` passes
  `board=BoardService(w.app.ports.workflow.board)`. These are the only two construction sites of `WorkflowController`.

### Must not change

Every existing use case of `WorkflowController` and every existing `Result` union of `workflow`, `BoardFailed` and
`SetCardStatusResult` included. No existing test is edited except `wired.py` as named above.

## Tests

One new file, `tests/modules/workflow/application/test_read_card.py`, written first. Tier: **integration** — it
mirrors `application/controller.py` (`xarch where`), runs the real controller over the real board in the sandbox via
`wired(cards=[...])`, and `guards.scenario-coverage` wants this file name for the new union. Shape: one
`@pytest.mark.parametrize("given, when, then", [pytest.param(..., id=...)])` table, modelled on
`tests/modules/workflow/application/test_set_card_status.py`; body `w = wired(cards=given)` then
`assert w.workflow.read_card(when) == then`. Cards use canonical UUID ids (`str(UUID(int=n))`), as `wired` requires.

| id | given | when | then |
|---|---|---|---|
| a card is read as the board shows it | a parent card and a child card | `ReadCard(REPO, <child id>)` | `CardRead(Card(id=<child>, title=..., status=..., parent_id=<parent>, created_at=NOW.isoformat()))` |
| an unknown card is refused with the board's message and type | the same cards | `ReadCard(REPO, <a UUID not on the board>)` | `BoardRefused("no card, issue, or document with id <that id>", "CardNotFoundError")` |
| a relative repo is refused before the board | the same cards | `ReadCard(Path("repo"), <child id>)` | `StepRefused("read_card needs an absolute path for repo, got PosixPath('repo')")` |

`NOW` and `REPO` come from `tests.fakes.edges` (re-exported by `wired.py`); the board stamps `created_at` with the
wired clock (see `test_wired.py:118`). If the shown card carries another field the literal does not predict, the
planner checks it against `w.app.workflow_board.show(...)` once and writes the literal to match; the assertion stays a
literal equality.

Why no unit test of `BoardService`: `xarch where` names `tests/modules/workflow/application/services/test_board_service.py`
as its integration test, but the card names only `test_read_card.py`; the service is reached through the controller
like `RollupService` and `RepositoryGitService`. If `uv run xarch check --strict` reports the service as a file no test
reaches, that is a stop condition to report, not a reason to add files beyond the card.

Existing coverage that guards "must not change": the whole suite (`uv run pytest -q -n 4`), in particular
`test_set_card_status.py` and every test using `no_wait_controller`.

## Error paths summary

| condition | answer |
|---|---|
| `repo` relative, empty, blank or not a path | `StepRefused(<required_repo message>)`, board not asked |
| card id unknown | `BoardRefused(<board message>, "CardNotFoundError")` |
| any other `BoardError` | `BoardRefused(error.message, error.error_type)` (`error_type` may be `None`) |
| any other exception | propagates |

## Out of scope

- `ReadCardTree`, `ReadBoardRoots`, `AddCardComment`, `ListCardComments`, `HoldBoardLock` and their result variants,
  and moving `CardNode`/`BoardComment` into `published.py` — the next cards of the story (parent §5.2).
- `WorkflowRunsBoard` and any file of `runs`; deleting `bootstrap/board_module_runs_board.py` (parent §5.2, §5.3).
- Any change to `BoardFailed`, `SetCardStatus` or `RollupService`.

## Hand-off notes for the planner

- Files (8): `contract/commands.py`, `contract/results.py`, `contract/__init__.py`,
  `application/services/board_service.py` (new), `application/controller.py`, `unlit/bootstrap/app.py`,
  `tests/modules/workflow/application/wired.py`, `tests/modules/workflow/application/test_read_card.py` (new).
  Estimate ~150 lines.
- One task is enough: the test table, the contract, the service, the controller method and the two wiring sites only
  make sense together and are green only together.
- `BoardError`, `StepRefused` and `required_repo` are already imported in `controller.py`; `read_card` follows
  `set_card_status` (`controller.py:345-360`).
- Review focus candidates: a blank or whitespace `repo` (`required_repo` refuses it); a `BoardError` with
  `error_type=None` (answer keeps `None`); a `repo` given as `str` rather than `Path` (accepted when absolute).

---

## File structure

| File | Change | Responsibility |
|---|---|---|
| `tests/modules/workflow/application/test_read_card.py` | create | integration table of `ReadCardResult`, and the no-lock test |
| `unlit/modules/workflow/contract/commands.py` | modify | `ReadCard` |
| `unlit/modules/workflow/contract/results.py` | modify | `CardRead`, `BoardRefused`, `ReadCardResult` |
| `unlit/modules/workflow/contract/__init__.py` | modify | import and export the four names |
| `unlit/modules/workflow/application/services/board_service.py` | create | `BoardService.show` |
| `unlit/modules/workflow/application/controller.py` | modify | `board=` keyword, `read_card` |
| `unlit/bootstrap/app.py` | modify | `_workflow()` passes `board=BoardService(ports.board)` |
| `tests/modules/workflow/application/wired.py` | modify | `no_wait_controller` passes `board=BoardService(...)` |

One task: the table, the contract, the service, the controller method and the two wiring sites are green only together.

---

### Task 1: `ReadCard` through `BoardService` and the controller

**Files:**
- Create: `tests/modules/workflow/application/test_read_card.py`
- Modify: `unlit/modules/workflow/contract/commands.py` (after `SetCardStatus`, around line 175)
- Modify: `unlit/modules/workflow/contract/results.py` (after `BoardFailed`, and after `SetCardStatusResult`)
- Modify: `unlit/modules/workflow/contract/__init__.py`
- Create: `unlit/modules/workflow/application/services/board_service.py`
- Modify: `unlit/modules/workflow/application/controller.py:1-114` (imports, `__init__`) and append after line 360
- Modify: `unlit/bootstrap/app.py:216-236` (imports) and `:743-754` (the `WorkflowController(...)` call in `_workflow`)
- Modify: `tests/modules/workflow/application/wired.py` (imports; `no_wait_controller`)

**Interfaces:**
- Consumes: `required_repo(value: object, use_case: str) -> str` from
  `unlit.modules.workflow.application.logic.repository_git`; `BoardPort.show(card_id: str, *, repo_dir: Path | None = None) -> Card`
  from `unlit.modules.workflow.application.ports.board`; `BoardError(message, *, error_type=None)` with attributes
  `.message: str`, `.error_type: str | None` from `unlit.modules.workflow.domain.errors`; `StepRefused(message: str)`.
- Produces: `ReadCard(repo: Path, card_id: str)`; `CardRead(card: Card)`; `BoardRefused(message: str, error_type: str | None)`;
  `ReadCardResult = CardRead | BoardRefused | StepRefused`; `BoardService(board: BoardPort)` with
  `show(repo: object, card_id: str) -> Card`; `WorkflowController(..., board: BoardService)` keyword-only;
  `WorkflowController.read_card(cmd: ReadCard) -> ReadCardResult`.

- [ ] **Step 1: Check the paths with `xarch where`**

Run:
```bash
uv run xarch where tests/modules/workflow/application/test_read_card.py
uv run xarch where unlit/modules/workflow/application/services/board_service.py
```
Expected: the test is `test, integration tier`, mirrors `application/controller.py` in module `workflow`; the service is
`application/services/ in module 'workflow'`.

- [ ] **Step 2: Write the failing test**

Create `tests/modules/workflow/application/test_read_card.py`:

```python
"""Integration: one card of the board of an absolute repository, read through the controller and answered as a
result."""

from pathlib import Path
from uuid import UUID

import pytest

from tests.fakes.edges import NOW, SANDBOX
from tests.modules.workflow.application.wired import REPO, lock_path, wired
from unlit.modules.workflow.contract import BoardRefused, Card, CardRead, ReadCard, StepRefused

STORY, PREREQUISITE, SUBTASK, ABSENT = (str(UUID(int=number)) for number in range(201, 205))
CARDS = (
    Card(id=STORY, title="Story", status="in_progress"),
    Card(id=PREREQUISITE, title="Prerequisite", status="todo", parent_id=STORY),
    Card(id=SUBTASK, title="Subtask", status="todo", parent_id=STORY, blocked_by=[PREREQUISITE]),
)
SHOWN = Card(
    id=SUBTASK, title="Subtask", status="blocked", parent_id=STORY, blocked_by=[PREREQUISITE], created_at=NOW.isoformat()
)
ELSEWHERE = SANDBOX / "elsewhere"


@pytest.mark.parametrize("given, when, then", [
    pytest.param(CARDS, ReadCard(REPO, SUBTASK), CardRead(SHOWN),
                 id="a card is read as the board shows it, its derived status included"),
    pytest.param(CARDS, ReadCard(str(REPO), SUBTASK), CardRead(SHOWN), id="an absolute repo given as text is read too"),
    pytest.param(CARDS, ReadCard(REPO, ABSENT),
                 BoardRefused(f"no card, issue, or document with id {ABSENT}", "CardNotFoundError"),
                 id="an unknown card is refused with the board's message and type"),
    pytest.param(CARDS, ReadCard(ELSEWHERE, SUBTASK),
                 BoardRefused(f"no registered project at or above {ELSEWHERE}; run `unlit init` there", "ProjectNotFoundError"),
                 id="a folder with no project is refused with the board's message and type"),
    pytest.param(CARDS, ReadCard(Path("repo"), SUBTASK),
                 StepRefused("read_card needs an absolute path for repo, got PosixPath('repo')"),
                 id="a relative repo is refused before the board"),
    pytest.param(CARDS, ReadCard("  ", SUBTASK), StepRefused("read_card needs an absolute path for repo, got '  '"),
                 id="a blank repo is refused before the board"),
    pytest.param(CARDS, ReadCard(None, SUBTASK), StepRefused("read_card needs an absolute path for repo, got None"),
                 id="a repo that is no path is refused before the board"),
])
def test_read_card(given, when, then):
    w = wired(cards=given)

    assert w.workflow.read_card(when) == then


def test_a_read_takes_no_board_lock():
    w = wired(cards=CARDS)
    board_lock = lock_path(REPO, "board")
    for path in board_lock.parent.glob("*.board.lock"):
        path.unlink()

    result = w.workflow.read_card(ReadCard(REPO, SUBTASK))

    assert (result, sorted(board_lock.parent.glob("*.board.lock"))) == (CardRead(SHOWN), [])
```

Notes for the engineer: the expected values were checked once against the real board in the sandbox: a card added
through `wired` is stamped `created_at == NOW.isoformat()` (`"2026-01-01T00:00:00+00:00"`), has `description=None`, and
a card waiting on a `todo` card shows `status="blocked"`; an unknown canonical UUID raises
`BoardError("no card, issue, or document with id <id>", error_type="CardNotFoundError")`; an absolute folder under the
sandbox with no project raises `BoardError("no registered project at or above <folder>; run \`unlit init\` there",
error_type="ProjectNotFoundError")`.

- [ ] **Step 3: Run the test to verify it fails**

Run: `timeout 300 uv run pytest -q -p no:xdist tests/modules/workflow/application/test_read_card.py`
Expected: collection ERROR — `ImportError: cannot import name 'BoardRefused' from 'unlit.modules.workflow.contract'`.

- [ ] **Step 4: Add `ReadCard` to the contract commands**

In `unlit/modules/workflow/contract/commands.py`, directly after the `SetCardStatus` class (it ends with
`    status: str`), insert:

```python


@dataclass(frozen=True)
class ReadCard:
    """Read the card `card_id` of the board of the repository at `repo`, an absolute path, with no lock."""

    repo: Path
    card_id: str
```

- [ ] **Step 5: Add `CardRead`, `BoardRefused` and `ReadCardResult` to the contract results**

In `unlit/modules/workflow/contract/results.py`, change the import line

```python
from unlit.modules.workflow.domain.published import DeclarationProblem, FlowLine, LeftOut, SubtaskSummary
```

to

```python
from unlit.modules.workflow.domain.published import Card, DeclarationProblem, FlowLine, LeftOut, SubtaskSummary
```

Directly after the `BoardFailed` class (it ends with `    message: str` after its docstring
`"""A board call failed; `message` is the board's. Writes made before it stay."""`), insert:

```python


@dataclass(frozen=True)
class CardRead:
    """The card as the board shows it: its status as the board resolves it, `blocked` derived."""

    card: Card


@dataclass(frozen=True)
class BoardRefused:
    """The board refused the call and nothing was written; `message` is the board's, `error_type` names the board's kind
    of failure, `None` when the board gave none."""

    message: str
    error_type: str | None
```

Directly after

```python
SetCardStatusResult = CardStatusSet | BoardFailed | StepRefused
"""What setting a card's status answers."""
```

insert:

```python


ReadCardResult = CardRead | BoardRefused | StepRefused
"""What reading a card answers."""
```

- [ ] **Step 6: Export the four names from the contract package**

In `unlit/modules/workflow/contract/__init__.py`:

In the `from unlit.modules.workflow.contract.commands import (` block, add `ReadCard,` between `MergeTip,` and
`RefreshRepository,`:

```python
    MergeTip,
    ReadCard,
    RefreshRepository,
```

In the `from unlit.modules.workflow.contract.results import (` block, add `BoardRefused,` after `BoardFailed,`,
`CardRead,` before `CardStatusSet,`, and `ReadCardResult,` before `RefChecked,`:

```python
    BoardFailed,
    BoardRefused,
    CardRead,
    CardStatusSet,
```

```python
    MergeTipResult,
    ReadCardResult,
    RefChecked,
```

In `__all__`, directly after `"SetCardStatusResult",` insert:

```python
    "ReadCard",
    "CardRead",
    "BoardRefused",
    "ReadCardResult",
```

Run `uv run ruff check unlit/modules/workflow/contract` — expected: `All checks passed!` (if `I001` reports the import
order, run `uv run ruff check --fix unlit/modules/workflow/contract` and keep its order).

- [ ] **Step 7: Create `BoardService`**

Create `unlit/modules/workflow/application/services/board_service.py`:

```python
from pathlib import Path

from unlit.modules.workflow.application.logic.repository_git import required_repo
from unlit.modules.workflow.application.ports.board import BoardPort
from unlit.modules.workflow.domain.board import Card


class BoardService:
    """Reads the board of a repository given by its absolute path."""

    def __init__(self, board: BoardPort) -> None:
        self._board = board

    def show(self, repo: object, card_id: str) -> Card:
        """The card `card_id` of the board of the repository at `repo`, read fresh with no lock, its status as the board
        resolves it.

        `repo` must be a string or a `Path` whose stripped text is a non-empty absolute path; otherwise
        `ValueError("read_card needs an absolute path for repo, got <repo!r>")` is raised and the board is not asked. A
        `BoardError` from the board propagates."""
        return self._board.show(card_id, repo_dir=Path(required_repo(repo, "read_card")))
```

- [ ] **Step 8: Give the controller the `board=` keyword and `read_card`**

In `unlit/modules/workflow/application/controller.py`:

Add the service import, in sorted place after the `check_service` import:

```python
from unlit.modules.workflow.application.services.board_service import BoardService
from unlit.modules.workflow.application.services.check_service import CheckService
```

(`board_service` sorts before `check_service`; put it directly above that line.)

In the `from unlit.modules.workflow.contract import (` block add `BoardRefused,` after `BoardFailed,`, `CardRead,`
before `CardStatusSet,`, and `ReadCard,` and `ReadCardResult,` before `RefChecked,`:

```python
    BoardFailed,
    BoardRefused,
    CardRead,
    CardStatusSet,
```

```python
    MergeTipResult,
    ReadCard,
    ReadCardResult,
    RefChecked,
```

Change `__init__` from

```python
        rollup: RollupService,
        workflows: DeclaredWorkflowsService,
    ) -> None:
        self._walk = walk
```

to

```python
        rollup: RollupService,
        workflows: DeclaredWorkflowsService,
        board: BoardService,
    ) -> None:
        self._walk = walk
```

and from

```python
        self._workflows = workflows

    def describe_workflows(
```

to

```python
        self._workflows = workflows
        self._board = board

    def describe_workflows(
```

At the end of the class, after `set_card_status` (its last line is
`        return CardStatusSet(str(answer["card"]), str(answer["status"]))`), append:

```python

    def read_card(self, cmd: ReadCard) -> ReadCardResult:
        """The card `card_id` of the board of the repository at `repo`, read with no lock; nothing is written.

        `CardRead` with the card as the board shows it, its status as the board resolves it. `BoardRefused` with the
        board's message and its kind of failure (`None` when it gave none) when the board refused, an unknown card
        among them. `StepRefused` when `repo` is not an absolute path: the board is not asked. Any other exception
        propagates."""
        try:
            repo = Path(required_repo(cmd.repo, "read_card"))
        except ValueError as error:
            return StepRefused(str(error))
        try:
            return CardRead(self._board.show(repo, cmd.card_id))
        except BoardError as error:
            return BoardRefused(error.message, error.error_type)
```

- [ ] **Step 9: Wire the service in `bootstrap/app.py`**

In `unlit/bootstrap/app.py`, add the import directly above
`from unlit.modules.workflow.application.services.check_service import CheckService` (line 219):

```python
from unlit.modules.workflow.application.services.board_service import BoardService
```

In `_workflow()`, change the end of the `WorkflowController(` call from

```python
        checks=checks,
        rollup=rollup,
        workflows=declared,
    )
```

to

```python
        checks=checks,
        rollup=rollup,
        workflows=declared,
        board=BoardService(ports.board),
    )
```

(This is the `return ports, WorkflowController(` block right after `walk = WalkService(...)`; the `rollup =
RollupService(ports.board)` line above it uses the same `ports.board`.)

- [ ] **Step 10: Wire the service in `wired.py`**

In `tests/modules/workflow/application/wired.py`, add the import directly above
`from unlit.modules.workflow.application.services.check_service import CheckService`:

```python
from unlit.modules.workflow.application.services.board_service import BoardService
```

In `no_wait_controller`, change

```python
        checks=parts.checks, rollup=parts.rollup, workflows=parts.service,
    )
```

to

```python
        checks=parts.checks, rollup=parts.rollup, workflows=parts.service,
        board=BoardService(w.app.ports.workflow.board),
    )
```

- [ ] **Step 11: Run the new test to verify it passes**

Run: `timeout 300 uv run pytest -q -p no:xdist tests/modules/workflow/application/test_read_card.py`
Expected: `8 passed`.

If a `CardRead` row fails only on a field of `Card` that `SHOWN` does not predict, print once
`w.app.workflow_board.show(SUBTASK, repo_dir=REPO)` in a scratch run, write `SHOWN` to match, and keep the assertion a
literal equality.

- [ ] **Step 12: Run the neighbours that use the changed construction sites**

Run: `timeout 300 uv run pytest -q -p no:xdist tests/modules/workflow/application/test_set_card_status.py tests/modules/workflow/application/test_wired.py`
Expected: all pass.

- [ ] **Step 13: Lint, architecture and size**

Run:
```bash
uv run ruff check
uv run xarch check --strict
git add -N tests/modules/workflow/application/test_read_card.py unlit/modules/workflow/application/services/board_service.py
git diff -M --numstat
```
Expected: `All checks passed!`; `xarch check --strict` reports nothing (if it reports `board_service.py` as reached by no
test, stop and report it — do not add a test file); the numstat sums to well under 300 lines (about 170).

- [ ] **Step 14: Commit**

```bash
git add tests/modules/workflow/application/test_read_card.py \
  unlit/modules/workflow/contract/commands.py unlit/modules/workflow/contract/results.py \
  unlit/modules/workflow/contract/__init__.py \
  unlit/modules/workflow/application/services/board_service.py \
  unlit/modules/workflow/application/controller.py unlit/bootstrap/app.py \
  tests/modules/workflow/application/wired.py
git commit -m "feat(workflow): read a card through the controller as a result"
```

(The verify step runs the full gate `uv run pytest -q -n 4`; do not run the whole suite in this step.)

---

## Self-review

- Spec coverage: contract names (Steps 4–6), `BoardService.show` (Step 7), `read_card` with its four paths (Step 8:
  `StepRefused`, `CardRead`, `BoardRefused`, other exceptions propagate by not being caught), wiring (Steps 9–10), the
  test table with the spec's three rows plus the Review Focus rows (Step 2), "no lock" (`test_a_read_takes_no_board_lock`),
  "must not change" (Step 12 and the verify gate). `BoardFailed`, `SetCardStatus`, `RollupService` untouched.
- Placeholders: none.
- Types: `ReadCard(repo, card_id)`, `CardRead(card)`, `BoardRefused(message, error_type)`, `BoardService.show(repo,
  card_id)`, `board=` keyword — the same names in every step.
- Review Focus: each of the five lines has a row or test in Step 2; `error_type=None` is noted as passed through, not
  tested, because only a faked board could raise it.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text dbfc544c -->
