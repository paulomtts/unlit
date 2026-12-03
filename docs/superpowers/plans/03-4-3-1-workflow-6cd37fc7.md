# 03.4.3.1 workflow: `BoardPort`, the board records, the in-memory fake and the rollup step — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give the `workflow` module the board's records (`Card`, `CardNode`, `BoardComment`), its error (`BoardError`),
its port (`BoardPort`), an in-memory `FakeBoardPort`, the pure rollup rule and the `RollupService` that writes a card's
status and rolls it up its ancestors, with `am`'s tests reshaped, the 37 `rollup` seam cases replayed, three test maps
and one deviation section.

**Architecture:** The records and the error are `domain/` values. `BoardPort` (`application/ports/board.py`) is a
read port whose first user is `RollupService` (`application/services/rollup.py`); the rule it applies (`stored_status`,
`rollup_status`, `is_human_terminal`, the depth cap) is pure `application/logic/rollup.py`. `FakeBoardPort`
(`tests/fakes/`) is one in-memory board with an in-process reentrant write lock and the observation lists the tests read
(`writes`, `calls`, `lock_entries`, `lock_dirs`, `lock_held`). No controller use case, no contract change, no adapter,
no wiring.

**Tech Stack:** Python 3.13, pydantic 2, `threading`, pytest, `uv`, ruff, `xarch`.

**Spec:** `docs/superpowers/specs/03-4-3-1-workflow-6cd37fc7.md` (copied in full under `## The spec` at the end).

## Global Constraints

- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end of every task
  (Task 3 alone ends with exactly one known `xarch` finding, closed by Task 4; see Task 3, Step 7).
- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` stay). The `xarch`
  guard `no-comments` enforces it.
- Docstrings state the contract only: no history, no implementation notes, no `am`, no `brd`.
- The engine speaks as `unlit`: the comment author default is `"unlit"`, not `"am"`.
- `BoardError(message: str, *, error_type: str | None = None)`: no `argv`, no `exit_code`; `str(error)` is exactly
  `message`.
- `MAX_ANCESTRY_DEPTH = 16`; `FINISHED_STATUSES = frozenset({"done", "merged"})`;
  `OUT_OF_PLAY_STATUSES = frozenset({"canceled", "archived"})`; `HUMAN_TERMINAL_STATUSES` is their union minus `done`.
- The fake's clock starts at `2026-01-01T00:00:00+00:00` and steps one microsecond per stamp; never the wall clock.
- `workflow` imports neither `runs` nor `harness`; `pygents` is not used in this card.
- `tests/scenario/` is frozen (read `tests/scenario/recordings/seams/steps.json`, never write it). The pinned `am`
  checkout `/home/mtts/Code/agent-manager-pin` (commit `74cc2a0`) is read, never edited, never imported.
- Not touched: `unlit/modules/workflow/application/controller.py`, `unlit/modules/workflow/contract/__init__.py`,
  `docs/project/engine-test-map/README.md`, `bootstrap/`, `cli/`.
- No test reaches a private name, waits on the wall clock, is skipped or `xfail`. Threads are joined without a timeout.
- Never loosen the profile, a guard, a gate or an existing test. If `xarch check --strict` reports a finding not
  named in this plan, stop and report it; do not work around it.
- Never run `pkill`/`killall`/`kill` by pattern; stop a stuck test with `timeout 300 uv run pytest ...`.
- ruff: line length 140; `parametrize` names as one comma-separated string, values as a list of `pytest.param`.

## Review Focus

1. A card set to `todo` whose blocker (or parent) is unfinished: the service returns the board's answer (`blocked`),
   not the requested literal. Pinned by `test_set_status_rolls_up[a parent reported blocked is not rewritten and the
   card reports blocked]` (Task 4) and `test_the_fake_records_writes[set_status to todo behind an unfinished blocker
   answers blocked]` (Task 3).
2. A status in another case (`MERGED`, `Canceled`, `TODO`): human-terminal by lower case; `rollup_status` counts `Done`
   as finished but not `TODO` as unstarted. Pinned by `test_rollup_status[an upper-case TODO is not unstarted: in
   progress]` and `test_is_human_terminal[Canceled is a person's]` (Task 2), and
   `test_set_status_rolls_up[a MERGED card is not written but its ancestors are rolled]` and `[a Canceled parent is
   never written]` (Task 4).
3. A `BoardError` raised mid-walk: the writes before it stay, each exactly once, and the lock is free. Pinned by
   `test_set_status_refuses[a seventeenth ancestor raises after the card and sixteen ancestors are written]` and
   `test_the_lock_is_free_after_a_refused_rollup` (Task 4).
4. The empty card id: the fake answers `CardNotFoundError` with the message ending in `id ` (one trailing space).
   Pinned by `test_the_fake_refuses[show of an empty card id]` (Task 3) and `test_set_status_refuses[an empty card id
   raises the board's error and writes nothing]` (Task 4).
5. A parent whose children are all out of play: it is not written, and the walk still goes on to the root. Pinned by
   `test_set_status_rolls_up[a parent whose children are all out of play is not written and the walk goes on]` (Task 4).

## File structure

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/workflow/domain/board.py` (new) | 1 | `Card`, `CardNode`, `BoardComment` |
| `unlit/modules/workflow/domain/errors.py` (modify) | 1 | add `BoardError` |
| `tests/modules/workflow/domain/test_board.py` (new) | 1 | the records, unit |
| `tests/modules/workflow/domain/test_errors.py` (modify) | 1 | `BoardError`, unit |
| `unlit/modules/workflow/application/logic/rollup.py` (new) | 2 | the pure rollup rule |
| `tests/modules/workflow/application/logic/test_rollup.py` (new) | 2 | the rule, unit |
| `tests/modules/workflow/steps_recording.py` (new, or extended) | 2 | reads `steps.json` |
| `tests/modules/workflow/application/logic/test_rollup_replay.py` (new) | 2 | the 13 pure seam cases |
| `unlit/modules/workflow/application/ports/board.py` (new) | 3 | `BoardPort` |
| `tests/fakes/fake_board_port.py` (new) | 3 | `FakeBoardPort` |
| `tests/modules/workflow/application/ports/test_board.py` (new) | 3 | the fake's contract, integration |
| `unlit/modules/workflow/application/services/rollup.py` (new) | 4 | `RollupService` |
| `tests/modules/workflow/application/services/__init__.py` (new, empty) | 4 | test package |
| `tests/modules/workflow/application/services/test_rollup.py` (new) | 4 | the service over the fake |
| `tests/modules/workflow/application/services/test_rollup_replay.py` (new) | 5 | the 24 board seam cases and the gate |
| `docs/project/engine-test-map/test_rollup.md` (new) | 6 | map, 35 rows |
| `docs/project/engine-test-map/test_fake_board.md` (new) | 6 | map, 33 rows |
| `docs/project/engine-test-map/steps_seam_rollup.md` (new) | 6 | seam map, 37 rows |
| `docs/project/engine-deviations.md` (modify) | 6 | one section |

Every placement was checked with `uv run xarch where <path>`. Before creating any file, run `uv run xarch where <path>`
once and confirm the part (domain, ports, logic, services, fake, support, unit or integration test) matches the table.

---

### Task 1: The board records and `BoardError`

**Files:**
- Create: `unlit/modules/workflow/domain/board.py`
- Modify: `unlit/modules/workflow/domain/errors.py` (append a class at the end)
- Create: `tests/modules/workflow/domain/test_board.py`
- Modify: `tests/modules/workflow/domain/test_errors.py:1-5` (the import) and append one test

**Interfaces:**
- Consumes: nothing.
- Produces:
  - `unlit.modules.workflow.domain.board.Card(id: str, title: str, status: str, parent_id: str | None = None,
    description: str | None = None, blocked_by: list[str] = [], created_at: str | None = None)` (pydantic,
    `extra="ignore"`, `id` and `status` min length 1).
  - `unlit.modules.workflow.domain.board.CardNode(id, title, status, description=None, blocked_by=[], created_at=None,
    children: list[CardNode] = [])` (no `parent_id`).
  - `unlit.modules.workflow.domain.board.BoardComment(id: str, body: str, author: str)`.
  - `unlit.modules.workflow.domain.errors.BoardError(message: str, *, error_type: str | None = None)`, a
    `RuntimeError` with attributes `message`, `error_type`.

- [ ] **Step 1: Write the failing record tests**

Create `tests/modules/workflow/domain/test_board.py`:

```python
import pytest
from pydantic import ValidationError

from unlit.modules.workflow.domain.board import BoardComment, Card, CardNode


def test_a_card_with_only_its_id_title_and_status_takes_the_defaults():
    card = Card(id="c1", title="A card", status="todo")
    assert (card.id, card.title, card.status) == ("c1", "A card", "todo")
    assert (card.parent_id, card.description, card.blocked_by, card.created_at) == (None, None, [], None)


@pytest.mark.parametrize("record, fields", [
    pytest.param(Card, {"id": "c1", "title": "t", "status": "todo"}, id="a card drops an unknown key"),
    pytest.param(CardNode, {"id": "c1", "title": "t", "status": "todo"}, id="a node drops an unknown key"),
    pytest.param(BoardComment, {"id": "k1", "body": "b", "author": "unlit"}, id="a comment drops an unknown key"),
])
def test_an_unknown_key_is_ignored(record, fields):
    assert "kind" not in record.model_validate({**fields, "kind": "card"}).model_dump()


@pytest.mark.parametrize("record, fields", [
    pytest.param(Card, {"id": "", "title": "t", "status": "todo"}, id="a card with an empty id"),
    pytest.param(Card, {"id": "c1", "title": "t", "status": ""}, id="a card with an empty status"),
    pytest.param(CardNode, {"id": "", "title": "t", "status": "todo"}, id="a node with an empty id"),
    pytest.param(CardNode, {"id": "c1", "title": "t", "status": ""}, id="a node with an empty status"),
    pytest.param(CardNode, {"id": "c1", "title": "t", "status": "todo", "children": [{"id": "c2", "title": "u", "status": ""}]},
                 id="a node whose child has an empty status"),
])
def test_a_record_without_an_id_or_a_status_is_refused(record, fields):
    with pytest.raises(ValidationError):
        record.model_validate(fields)


def test_a_node_ignores_a_parent_id_and_validates_its_children():
    node = CardNode.model_validate({
        "id": "m", "title": "M", "status": "todo", "parent_id": "x",
        "children": [{"id": "s", "title": "S", "status": "done", "children": [{"id": "t", "title": "T", "status": "todo"}]}],
    })
    assert "parent_id" not in node.model_dump()
    assert [child.id for child in node.children] == ["s"]
    assert isinstance(node.children[0], CardNode)
    assert node.children[0].children[0].id == "t"
    assert node.children[0].children[0].children == []


def test_a_comment_keeps_only_its_id_body_and_author():
    comment = BoardComment.model_validate(
        {"id": "k1", "body": "b", "author": "unlit", "created_at": "2026-01-01T00:00:00+00:00", "entity_id": "c1"})
    assert comment.model_dump() == {"id": "k1", "body": "b", "author": "unlit"}
```

- [ ] **Step 2: Write the failing `BoardError` test**

In `tests/modules/workflow/domain/test_errors.py`, replace the import line

```python
from unlit.modules.workflow.domain.errors import AgentPhaseFailed, EngineError, LimitWaitInterrupted, RoleBundleError, WorkflowError
```

with

```python
from unlit.modules.workflow.domain.errors import (
    AgentPhaseFailed,
    BoardError,
    EngineError,
    LimitWaitInterrupted,
    RoleBundleError,
    WorkflowError,
)
```

and append at the end of the file:

```python


def test_a_board_error_carries_its_message_and_error_type_and_no_command_line():
    error = BoardError("m", error_type="T")
    assert (error.message, error.error_type, str(error)) == ("m", "T", "m")
    assert isinstance(error, RuntimeError)
    assert not hasattr(error, "argv")
    assert not hasattr(error, "exit_code")
    assert BoardError("m").error_type is None
```

- [ ] **Step 3: Run the tests to see them fail**

Run: `uv run pytest tests/modules/workflow/domain -q`
Expected: collection errors, `ModuleNotFoundError: No module named 'unlit.modules.workflow.domain.board'` and
`ImportError: cannot import name 'BoardError'`.

- [ ] **Step 4: Write the records**

Create `unlit/modules/workflow/domain/board.py`:

```python
"""The board's records as the workflow reads them: a card, a node of the card tree, a comment."""

from pydantic import BaseModel, ConfigDict, Field


class Card(BaseModel):
    """One card as the board answers `show` and `set_status`.

    Unknown keys are ignored. `id` and `status` are never empty; `status` is any string of the board's vocabulary, and
    `blocked` is one the board derives, never stores. `parent_id` is `None` for a top-level card. `blocked_by` holds the
    ids the card waits on; `created_at` is the board's ISO timestamp, kept as given.
    """

    model_config = ConfigDict(extra="ignore")

    id: str = Field(min_length=1)
    title: str
    status: str = Field(min_length=1)
    parent_id: str | None = None
    description: str | None = None
    blocked_by: list[str] = Field(default_factory=list)
    created_at: str | None = None


class CardNode(BaseModel):
    """One node of the card tree the board answers to `tree` and `roots`: a card and its descendants, nested.

    A node carries no `parent_id`: its place under `children` is its depth. Unknown keys, `parent_id` among them, are
    ignored; every child is validated as a node.
    """

    model_config = ConfigDict(extra="ignore")

    id: str = Field(min_length=1)
    title: str
    status: str = Field(min_length=1)
    description: str | None = None
    blocked_by: list[str] = Field(default_factory=list)
    created_at: str | None = None
    children: list["CardNode"] = Field(default_factory=list)


class BoardComment(BaseModel):
    """One comment on a card as the board lists it: its id, its body exactly as written, and its author. Any other key
    is dropped."""

    model_config = ConfigDict(extra="ignore")

    id: str
    body: str
    author: str
```

- [ ] **Step 5: Write `BoardError`**

Append to `unlit/modules/workflow/domain/errors.py` (after `RoleBundleError`, with two blank lines before it):

```python


class BoardError(RuntimeError):
    """A board operation failed.

    `message` is the board's own message, or the engine's when it refused on its own; `str(error)` is exactly
    `message`. `error_type` names the board's kind of failure, and is `None` when the board gave none.
    """

    def __init__(self, message: str, *, error_type: str | None = None) -> None:
        self.message = message
        self.error_type = error_type
        super().__init__(message)
```

- [ ] **Step 6: Run the tests to see them pass**

Run: `uv run pytest tests/modules/workflow/domain -q`
Expected: all pass.

- [ ] **Step 7: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green, `OK: no violations`.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/workflow/domain/board.py unlit/modules/workflow/domain/errors.py \
  tests/modules/workflow/domain/test_board.py tests/modules/workflow/domain/test_errors.py
git commit -F - <<'EOF'
feat(workflow): the board records and BoardError

BoardError carries the board's message and error type only: no argv,
no exit code.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
```

---

### Task 2: The rollup rule, the steps recording and the pure seam replay

**Files:**
- Create: `unlit/modules/workflow/application/logic/rollup.py`
- Create: `tests/modules/workflow/application/logic/test_rollup.py`
- Create (or extend, see Step 5): `tests/modules/workflow/steps_recording.py`
- Create: `tests/modules/workflow/application/logic/test_rollup_replay.py`

**Interfaces:**
- Consumes: nothing from Task 1.
- Produces:
  - `unlit.modules.workflow.application.logic.rollup`: `MAX_ANCESTRY_DEPTH: int`, `FINISHED_STATUSES: frozenset[str]`,
    `OUT_OF_PLAY_STATUSES: frozenset[str]`, `HUMAN_TERMINAL_STATUSES: frozenset[str]`,
    `is_human_terminal(status: str | None) -> bool`, `stored_status(status: str) -> str`,
    `rollup_status(children_statuses: Iterable[str]) -> str | None`.
  - `tests.modules.workflow.steps_recording`: `RECORDING: Path`, `Case` (frozen dataclass: `id: str`, `call: str`,
    `given: dict[str, Any]`, `returned: list[dict[str, Any]]`, `raised: dict[str, Any] | None`,
    `observed: dict[str, Any]`), `CASES: tuple[Case, ...]`, `opens_board(case: Case) -> bool`,
    `cases(*calls: str, board: bool | None = None) -> list[pytest.ParameterSet]`.

- [ ] **Step 1: Write the failing rule tests**

Create `tests/modules/workflow/application/logic/test_rollup.py`:

```python
import pytest

from unlit.modules.workflow.application.logic.rollup import (
    FINISHED_STATUSES,
    HUMAN_TERMINAL_STATUSES,
    MAX_ANCESTRY_DEPTH,
    OUT_OF_PLAY_STATUSES,
    is_human_terminal,
    rollup_status,
    stored_status,
)


def test_the_status_sets_and_the_depth_cap():
    assert MAX_ANCESTRY_DEPTH == 16
    assert FINISHED_STATUSES == frozenset({"done", "merged"})
    assert OUT_OF_PLAY_STATUSES == frozenset({"canceled", "archived"})
    assert HUMAN_TERMINAL_STATUSES == frozenset({"merged", "canceled", "archived"})


@pytest.mark.parametrize("status, stored", [
    pytest.param("blocked", "todo", id="blocked reads as todo"),
    pytest.param("todo", "todo", id="todo stays todo"),
    pytest.param("in_progress", "in_progress", id="in progress stays in progress"),
    pytest.param("done", "done", id="done stays done"),
    pytest.param("BLOCKED", "BLOCKED", id="only the exact word blocked is flattened"),
])
def test_stored_status(status, stored):
    assert stored_status(status) == stored


@pytest.mark.parametrize("statuses, rolled", [
    pytest.param([], None, id="no children: nothing to write"),
    pytest.param(["todo", "todo"], "todo", id="every child todo is todo"),
    pytest.param(["todo", "blocked"], "todo", id="a blocked child counts as todo"),
    pytest.param(["blocked"], "todo", id="a lone blocked child counts as todo"),
    pytest.param(["done", "done"], "done", id="every child done is done"),
    pytest.param(["done", "todo"], "in_progress", id="one done among todo is in progress"),
    pytest.param(["done", "blocked"], "in_progress", id="one done beside a blocked child is in progress"),
    pytest.param(["in_progress"], "in_progress", id="a child in progress is in progress"),
    pytest.param(["todo", "in_progress", "done"], "in_progress", id="a mix is in progress"),
    pytest.param(["merged", "merged"], "done", id="every child merged is done"),
    pytest.param(["merged", "done"], "done", id="merged and done are done"),
    pytest.param(["MERGED", "Done"], "done", id="finished in any case is done"),
    pytest.param(["merged", "todo"], "in_progress", id="merged beside todo is in progress"),
    pytest.param(["canceled", "done"], "done", id="a canceled child is ignored beside done"),
    pytest.param(["canceled", "merged"], "done", id="a canceled child is ignored beside merged"),
    pytest.param(["canceled", "todo"], "todo", id="a canceled child is ignored beside todo"),
    pytest.param(["canceled", "done", "todo"], "in_progress", id="a canceled child is ignored beside a mix"),
    pytest.param(["canceled", "in_progress"], "in_progress", id="a canceled child is ignored beside in progress"),
    pytest.param(["archived", "done"], "done", id="an archived child is ignored beside done"),
    pytest.param(["archived", "merged"], "done", id="an archived child is ignored beside merged"),
    pytest.param(["archived", "todo"], "todo", id="an archived child is ignored beside todo"),
    pytest.param(["archived", "done", "todo"], "in_progress", id="an archived child is ignored beside a mix"),
    pytest.param(["archived", "in_progress"], "in_progress", id="an archived child is ignored beside in progress"),
    pytest.param(["CANCELED", "done"], "done", id="a CANCELED child is ignored beside done"),
    pytest.param(["CANCELED", "merged"], "done", id="a CANCELED child is ignored beside merged"),
    pytest.param(["CANCELED", "todo"], "todo", id="a CANCELED child is ignored beside todo"),
    pytest.param(["CANCELED", "done", "todo"], "in_progress", id="a CANCELED child is ignored beside a mix"),
    pytest.param(["CANCELED", "in_progress"], "in_progress", id="a CANCELED child is ignored beside in progress"),
    pytest.param(["canceled", "canceled"], None, id="every child canceled: nothing to write"),
    pytest.param(["archived", "archived"], None, id="every child archived: nothing to write"),
    pytest.param(["TODO"], "in_progress", id="an upper-case TODO is not unstarted: in progress"),
])
def test_rollup_status(statuses, rolled):
    assert rollup_status(statuses) == rolled


def test_rollup_status_accepts_a_generator():
    assert rollup_status(status for status in ["done", "done"]) == "done"


@pytest.mark.parametrize("status, terminal", [
    pytest.param("merged", True, id="merged is a person's"),
    pytest.param("canceled", True, id="canceled is a person's"),
    pytest.param("archived", True, id="archived is a person's"),
    pytest.param("MERGED", True, id="MERGED is a person's"),
    pytest.param("Canceled", True, id="Canceled is a person's"),
    pytest.param("done", False, id="done is not a person's"),
    pytest.param("todo", False, id="todo is not a person's"),
    pytest.param("in_progress", False, id="in progress is not a person's"),
    pytest.param(None, False, id="no status is not a person's"),
])
def test_is_human_terminal(status, terminal):
    assert is_human_terminal(status) is terminal
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/modules/workflow/application/logic/test_rollup.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.logic.rollup'`.

- [ ] **Step 3: Write the rule**

Create `unlit/modules/workflow/application/logic/rollup.py`:

```python
"""The rollup rule: what a parent card's status becomes from its direct children's, and which statuses only a person
sets."""

from collections.abc import Iterable

MAX_ANCESTRY_DEPTH = 16
"""The most ancestors a rollup walks; a longer parent chain is refused."""

FINISHED_STATUSES = frozenset({"done", "merged"})
"""The statuses of a card whose work is finished."""

OUT_OF_PLAY_STATUSES = frozenset({"canceled", "archived"})
"""The statuses of a card that is not part of the plan: it neither holds its parent back nor pushes it forward."""

HUMAN_TERMINAL_STATUSES = (FINISHED_STATUSES | OUT_OF_PLAY_STATUSES) - {"done"}
"""The statuses only a person sets (`merged`, `canceled`, `archived`): a rollup never overwrites them."""


def is_human_terminal(status: str | None) -> bool:
    """Whether `status`, in any case, is one only a person sets; `None` is not."""
    return (status or "").lower() in HUMAN_TERMINAL_STATUSES


def stored_status(status: str) -> str:
    """`status` as the board stores it: exactly `blocked`, which the board derives, reads `todo`; any other value is
    returned as given."""
    return "todo" if status == "blocked" else status


def rollup_status(children_statuses: Iterable[str]) -> str | None:
    """A parent's status from its direct children's, by progress.

    Out-of-play children (any case) are ignored and the rest read as stored. `None` (the parent is not written) when
    none is left; `todo` when every one is exactly `todo`; `done` when every one is finished (any case; `merged` counts);
    otherwise `in_progress`. Never `merged`, `canceled` or `archived`. Any iterable is accepted, a generator included.
    """
    statuses = [stored_status(status) for status in children_statuses if status.lower() not in OUT_OF_PLAY_STATUSES]
    if not statuses:
        return None
    if all(status == "todo" for status in statuses):
        return "todo"
    if all(status.lower() in FINISHED_STATUSES for status in statuses):
        return "done"
    return "in_progress"
```

- [ ] **Step 4: Run the rule tests to see them pass**

Run: `uv run pytest tests/modules/workflow/application/logic/test_rollup.py -q`
Expected: all pass.

- [ ] **Step 5: Write the recording reader**

First run `ls tests/modules/workflow/steps_recording.py`. A sibling card of this milestone may already have created it.

- If it **does not exist**, create it with exactly the content below.
- If it **exists**, do not create a second loader: keep its `RECORDING`, `Case`, `CASES` and `cases` as they are, and
  add only what is missing of the content below (most likely `opens_board`, and the keyword-only `board` parameter of
  `cases`, whose default `None` keeps every existing caller's behaviour). Then check that its `Case` has the fields
  `id`, `call`, `given`, `returned`, `raised`, `observed`.

```python
"""The steps seam recording (`tests/scenario/recordings/seams/steps.json`) as its replays read it: every case, in its
order.

The recording is read from `tests/scenario/` and never written.
"""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

RECORDING = Path(__file__).parents[2] / "scenario" / "recordings" / "seams" / "steps.json"
"""The steps' seam recording, as `am` made it."""


@dataclass(frozen=True)
class Case:
    """One case of the recording, as stored: `returned` holds one `{"returned": value}` or `{"raised": {...}}` per call
    of `given["do"]`, in order."""

    id: str
    call: str
    given: dict[str, Any]
    returned: list[dict[str, Any]]
    raised: dict[str, Any] | None
    observed: dict[str, Any]


CASES: tuple[Case, ...] = tuple(Case(**entry) for entry in json.loads(RECORDING.read_text(encoding="utf-8"))["cases"])
"""Every case of the recording, in its order."""


def opens_board(case: Case) -> bool:
    """Whether the case's `do` list opens a board."""
    return any("board" in step for step in case.given.get("do", []))


def cases(*calls: str, board: bool | None = None) -> list[pytest.ParameterSet]:
    """A `pytest.param` of each case whose `call` is one of `calls`, in recording order, with the case's id as its id;
    with `board` given, only the cases that open a board (`True`) or that do not (`False`)."""
    return [
        pytest.param(case, id=case.id)
        for case in CASES
        if case.call in calls and (board is None or opens_board(case) is board)
    ]
```

- [ ] **Step 6: Write the pure replay**

Create `tests/modules/workflow/application/logic/test_rollup_replay.py`:

```python
"""The pure `rollup` cases of the steps seam recording, replayed against the rollup rule: every call with its recorded
arguments, every answer the recorded one, in order."""

from typing import Any

import pytest

from tests.modules.workflow.steps_recording import Case, cases
from unlit.modules.workflow.application.logic.rollup import rollup_status, stored_status

RULES = {"stored_status": stored_status, "rollup_status": rollup_status}


def argument(value: Any) -> Any:
    """A recorded argument as the rule is handed it: `{"$iter": [...]}` is an iterator over the list."""
    return iter(value["$iter"]) if isinstance(value, dict) else value


@pytest.mark.parametrize("case", cases("rollup", board=False))
def test_each_pure_rollup_call_answers_what_am_recorded(case: Case):
    answers = [
        RULES[step["call"]](**{name: argument(value) for name, value in step["args"].items()})
        for step in case.given["do"]
    ]
    assert answers == [entry["returned"] for entry in case.returned]
```

- [ ] **Step 7: Run the replay**

Run: `uv run pytest tests/modules/workflow/application/logic/test_rollup_replay.py -q`
Expected: `13 passed`.

- [ ] **Step 8: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/workflow/application/logic/rollup.py tests/modules/workflow/application/logic/test_rollup.py \
  tests/modules/workflow/steps_recording.py tests/modules/workflow/application/logic/test_rollup_replay.py
git commit -F - <<'EOF'
feat(workflow): the rollup rule, with the pure steps-seam cases replayed

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
```

---

### Task 3: `BoardPort` and `FakeBoardPort`

**Files:**
- Create: `unlit/modules/workflow/application/ports/board.py`
- Create: `tests/fakes/fake_board_port.py`
- Create: `tests/modules/workflow/application/ports/test_board.py`

**Interfaces:**
- Consumes: `Card`, `CardNode`, `BoardComment` from `unlit.modules.workflow.domain.board`; `BoardError` from
  `unlit.modules.workflow.domain.errors` (Task 1).
- Produces:
  - `unlit.modules.workflow.application.ports.board.BoardPort` (Protocol):
    `show(card_id: str, *, repo_dir: Path | None = None) -> Card`;
    `tree(card_id: str, *, repo_dir: Path | None = None) -> CardNode`;
    `roots(*, repo_dir: Path | None = None) -> list[CardNode]`;
    `set_status(card_id: str, status: str, *, repo_dir: Path | None = None) -> Card`;
    `comment_add(card_id: str, body: str, *, author: str = "unlit", repo_dir: Path | None = None) -> str`;
    `comment_list(card_id: str, *, repo_dir: Path | None = None) -> list[BoardComment]`;
    `write_lock(repo_dir: Path | None) -> AbstractContextManager[None]`.
  - `tests.fakes.fake_board_port.FakeBoardPort()`: the seven port methods, plus seeding
    `add_card(title, *, parent_id=None, card_id=None, status="todo", description=None, blocked_by=(), created_at=None) -> str`,
    `block(card_id, by) -> None`,
    `add_comment(card_id, body, *, author="unlit", comment_id=None, created_at=None) -> str`, and the observations
    `cards: dict[str, StoredCard]`, `comments: list[StoredComment]`, `writes: list[tuple[str, ...]]`,
    `calls: list[tuple[str, bool]]`, `lock_entries: int`, `lock_dirs: list[Path | None]`, `lock_held: bool`
    (read-only property), `lock_error: BaseException | None`.

- [ ] **Step 1: Write the failing contract tests of the fake**

Create `tests/modules/workflow/application/ports/test_board.py`:

```python
import threading
from operator import methodcaller
from pathlib import Path

import pytest

from tests.fakes.fake_board_port import FakeBoardPort
from unlit.modules.workflow.application.ports.board import BoardPort
from unlit.modules.workflow.domain.board import Card, CardNode
from unlit.modules.workflow.domain.errors import BoardError


def card(name: str, parent: str | None = None, **fields) -> methodcaller:
    """Seeds the card `name`, its title and id both `name`."""
    return methodcaller("add_card", name, card_id=name, parent_id=parent, **fields)


def comment(card_id: str, body: str, **fields) -> methodcaller:
    """Seeds a comment on `card_id`."""
    return methodcaller("add_comment", card_id, body, **fields)


def block(card_id: str, by: str) -> methodcaller:
    """Makes `card_id` wait on `by` after both are seeded."""
    return methodcaller("block", card_id, by)


def seeded(*steps: methodcaller) -> FakeBoardPort:
    """A fake board with every seeding step applied, in order."""
    fake = FakeBoardPort()
    for step in steps:
        step(fake)
    return fake


def shape(node: CardNode) -> tuple[str, list]:
    """A node as its id and its children's shapes."""
    return (node.id, [shape(child) for child in node.children])


@pytest.mark.parametrize("given, when, then", [
    pytest.param((card("M"), card("T", "M", description="the fake")), lambda board: board.show("T"),
                 Card(id="T", title="T", status="todo", parent_id="M", description="the fake", blocked_by=[],
                      created_at="2026-01-01T00:00:00.000002+00:00"),
                 id="show returns the seeded card"),
    pytest.param((card("X"), card("Y", blocked_by=("X",))), lambda board: board.show("Y").blocked_by, ["X"],
                 id="show keeps the blocked_by ids"),
    pytest.param((card("M"), card("S", "M"), card("A", "S"), card("B", "S")), lambda board: shape(board.tree("M")),
                 ("M", [("S", [("A", []), ("B", [])])]),
                 id="tree nests children in creation order"),
    pytest.param((card("M"), card("S", "M")), lambda board: "parent_id" in board.tree("S").model_dump(), False,
                 id="a tree node carries no parent id"),
    pytest.param((card("P", created_at="2026-01-01T00:00:00.000000+00:00"),
                  card("later", "P", created_at="2026-03-01T00:00:00.000000+00:00"),
                  card("earlier", "P", created_at="2026-02-01T00:00:00.000000+00:00")),
                 lambda board: shape(board.tree("P")), ("P", [("earlier", []), ("later", [])]),
                 id="children are ordered by created_at, not insertion"),
    pytest.param((card("M1"), card("S", "M1"), card("M2")), lambda board: [shape(node) for node in board.roots()],
                 [("M1", [("S", [])]), ("M2", [])],
                 id="roots lists every top-level card with its children"),
    pytest.param((), lambda board: board.roots(), [], id="roots of an empty board is empty"),
    pytest.param((card("X"), card("Y", blocked_by=("X",))), lambda board: board.show("Y").status, "blocked",
                 id="a card behind an unfinished blocker reads blocked"),
    pytest.param((card("X"), card("Y", blocked_by=("X",)), card("Z", "Y")), lambda board: board.show("Z").status, "blocked",
                 id="a card under a blocked parent reads blocked"),
    pytest.param((card("F", status="done"), card("Y", blocked_by=("F",))), lambda board: board.show("Y").status, "todo",
                 id="a card behind a finished blocker reads todo"),
    pytest.param((card("Y", blocked_by=("ghost",)),), lambda board: board.show("Y").status, "todo",
                 id="a blocker not on the board is ignored"),
    pytest.param((card("X"), card("Y", status="in_progress", blocked_by=("X",))), lambda board: board.show("Y").status,
                 "in_progress", id="a stored status other than todo is kept behind an unfinished blocker"),
    pytest.param((card("X"), card("Y", blocked_by=("X",))), lambda board: board.tree("Y").status, "blocked",
                 id="the tree shows the derived status"),
    pytest.param((card("P"), card("C", "P"), block("P", "C")), lambda board: board.show("P").status, "blocked",
                 id="a parent blocked by its own child reads blocked"),
    pytest.param((card("P"), card("C", "P"), block("P", "C")),
                 lambda board: (board.show("C").status, board.tree("P").children[0].status), ("blocked", "blocked"),
                 id="a child under a parent blocked by it reads blocked"),
    pytest.param((card("A"), card("B"), comment("B", "not mine")), lambda board: board.comment_list("A"), [],
                 id="comment_list of a card with no comments is empty"),
])
def test_the_fake(given, when, then):
    board: BoardPort = seeded(*given)
    assert when(board) == then


@pytest.mark.parametrize("given, when, then", [
    pytest.param((), lambda board: board.show("nope"), ("no card, issue, or document with id nope", "CardNotFoundError"),
                 id="show of an unknown card"),
    pytest.param((), lambda board: board.show(""), ("no card, issue, or document with id ", "CardNotFoundError"),
                 id="show of an empty card id"),
    pytest.param((), lambda board: board.tree("nope"), ("no card with id nope", "CardNotFoundError"),
                 id="tree of an unknown card"),
    pytest.param((), lambda board: board.set_status("nope", "done"), ("no card with id nope", "CardNotFoundError"),
                 id="set_status of an unknown card"),
    pytest.param((), lambda board: board.set_status("nope", "blocked"), ("no card with id nope", "CardNotFoundError"),
                 id="set_status of an unknown card to blocked is refused for the card first"),
    pytest.param((card("T"),), lambda board: board.set_status("T", "blocked"),
                 ("status cannot be set to 'blocked' directly; it is derived", "InvalidStatusError"),
                 id="set_status to blocked"),
    pytest.param((), lambda board: board.comment_add("nope", "orphan"), ("no entity with id nope", "EntityNotFoundError"),
                 id="comment_add on an unknown card"),
    pytest.param((), lambda board: board.comment_add("nope", ""), ("no entity with id nope", "EntityNotFoundError"),
                 id="comment_add of an empty body on an unknown card is refused for the card first"),
    pytest.param((card("T"),), lambda board: board.comment_add("T", ""), ("comment body is empty", "EmptyCommentError"),
                 id="an empty comment body"),
    pytest.param((card("T"),), lambda board: board.comment_add("T", "  \n\t"), ("comment body is empty", "EmptyCommentError"),
                 id="a whitespace-only comment body"),
    pytest.param((), lambda board: board.comment_list("nope"), ("no entity with id nope", "EntityNotFoundError"),
                 id="comment_list of an unknown card"),
])
def test_the_fake_refuses(given, when, then):
    fake = seeded(*given)
    board: BoardPort = fake
    with pytest.raises(BoardError) as raised:
        when(board)
    assert (raised.value.message, raised.value.error_type, fake.writes) == (*then, [])


def test_a_refused_write_changes_nothing():
    fake = seeded(card("T"))
    board: BoardPort = fake
    with pytest.raises(BoardError):
        board.set_status("T", "blocked")
    with pytest.raises(BoardError):
        board.comment_add("T", " ")
    assert (board.show("T").status, board.comment_list("T"), fake.writes) == ("todo", [], [])


@pytest.mark.parametrize("given, when, then", [
    pytest.param((card("T"),), lambda board: (board.set_status("T", "in_progress").status, board.show("T").status),
                 (("in_progress", "in_progress"), [("set_status", "T", "in_progress")]),
                 id="set_status is recorded and seen by a later show"),
    pytest.param((card("T"),), lambda board: board.set_status("T", "done"),
                 (Card(id="T", title="T", status="done", created_at="2026-01-01T00:00:00.000001+00:00"),
                  [("set_status", "T", "done")]),
                 id="set_status answers the card as it is after the write"),
    pytest.param((card("T"),), lambda board: [board.set_status("T", "done").status, board.set_status("T", "done").status],
                 (["done", "done"], [("set_status", "T", "done"), ("set_status", "T", "done")]),
                 id="set_status to the same value twice succeeds twice and is recorded twice"),
    pytest.param((card("T"),), lambda board: board.set_status("T", "merged").status,
                 ("merged", [("set_status", "T", "merged")]),
                 id="set_status stores any status but blocked"),
    pytest.param((card("X"), card("Y", status="in_progress", blocked_by=("X",))),
                 lambda board: board.set_status("Y", "todo").status,
                 ("blocked", [("set_status", "Y", "todo")]),
                 id="set_status to todo behind an unfinished blocker answers blocked"),
])
def test_the_fake_records_writes(given, when, then):
    fake = seeded(*given)
    board: BoardPort = fake
    assert (when(board), fake.writes) == then


def test_comment_add_returns_a_new_id_and_lists_after_seeded_comments():
    fake = seeded(card("T", created_at="2030-01-01T00:00:00.000000+00:00"),
                  comment("T", "seeded", author="reviewer", created_at="2030-01-02T00:00:00.000000+00:00"))
    board: BoardPort = fake
    first = board.comment_add("T", "first")
    second = board.comment_add("T", "second", author="reviewer")
    assert isinstance(first, str) and first and first != second
    listed = board.comment_list("T")
    assert [(each.body, each.author) for each in listed] == [("seeded", "reviewer"), ("first", "unlit"), ("second", "reviewer")]
    assert [each.id for each in listed[1:]] == [first, second]
    assert fake.writes == [("comment_add", "T", "first", "unlit"), ("comment_add", "T", "second", "reviewer")]


def test_writes_are_kept_in_call_order_across_kinds():
    fake = seeded(card("T"))
    board: BoardPort = fake
    board.set_status("T", "in_progress")
    board.comment_add("T", "started")
    board.set_status("T", "done")
    assert fake.writes == [("set_status", "T", "in_progress"), ("comment_add", "T", "started", "unlit"), ("set_status", "T", "done")]
    assert board.show("T").status == "done"


def test_a_comment_body_reaches_the_fake_byte_for_byte():
    body = "  leading space\nsee [[other-card]]\n$(touch pwned)\n`echo x`\n\ttab, accents é, check ✓\n"
    fake = seeded(card("T"))
    board: BoardPort = fake
    board.comment_add("T", body)
    assert [each.body for each in board.comment_list("T")] == [body]
    assert fake.writes == [("comment_add", "T", body, "unlit")]


def test_the_default_comment_author_is_unlit():
    fake = seeded(card("T"), comment("T", "seeded"))
    board: BoardPort = fake
    board.comment_add("T", "written")
    assert [each.author for each in board.comment_list("T")] == ["unlit", "unlit"]


def test_seeding_is_not_recorded():
    fake = seeded(card("A"), card("B", "A"), block("A", "B"), comment("A", "seeded"))
    assert (fake.writes, fake.calls, fake.lock_entries) == ([], [], 0)


@pytest.mark.parametrize("given, when, then", [
    pytest.param((), methodcaller("add_card", "orphan", parent_id="nope"), "unknown parent",
                 id="a card under an unknown parent"),
    pytest.param((), methodcaller("add_card", "x", status="blocked"), "'blocked' is derived",
                 id="a stored blocked status"),
    pytest.param((card("c1"),), methodcaller("add_card", "second", card_id="c1"), "duplicate card id 'c1'",
                 id="a duplicate card id"),
    pytest.param((card("T"),), methodcaller("add_comment", "nope", "orphan"), "unknown card 'nope'",
                 id="a comment on an unknown card"),
    pytest.param((card("T"),), methodcaller("add_comment", "T", "  \n\t"), "no empty body",
                 id="a blank comment body"),
])
def test_seeding_refuses(given, when, then):
    fake = seeded(*given)
    before = ({card_id: stored.title for card_id, stored in fake.cards.items()}, list(fake.comments))
    with pytest.raises(AssertionError, match=then):
        when(fake)
    assert ({card_id: stored.title for card_id, stored in fake.cards.items()}, list(fake.comments)) == before


def test_the_write_lock_is_reentrant_and_entered_once():
    fake = FakeBoardPort()
    board: BoardPort = fake
    with board.write_lock(Path("/repo")):
        with board.write_lock(Path("/repo")):
            assert (fake.lock_held, fake.lock_entries) == (True, 1)
        assert fake.lock_held
    assert (fake.lock_held, fake.lock_entries) == (False, 1)


def test_the_write_lock_is_free_after_an_error_inside_it():
    fake = FakeBoardPort()
    board: BoardPort = fake
    with pytest.raises(BoardError), board.write_lock(None):
        board.show("nope")
    assert not fake.lock_held


def test_the_write_lock_records_each_repo_dir():
    fake = FakeBoardPort()
    board: BoardPort = fake
    with board.write_lock(Path("/a")), board.write_lock(None):
        pass
    assert fake.lock_dirs == [Path("/a"), None]


def test_a_lock_error_raises_on_entry_and_holds_nothing():
    fake = FakeBoardPort()
    fake.lock_error = TimeoutError("the board lock is busy")
    board: BoardPort = fake
    with pytest.raises(TimeoutError, match="the board lock is busy"):
        board.write_lock(None).__enter__()
    assert (fake.lock_held, fake.lock_entries, fake.lock_dirs) == (False, 0, [None])


def test_calls_say_whether_the_calling_thread_held_the_lock():
    fake = seeded(card("T"))
    board: BoardPort = fake
    with board.write_lock(None):
        board.show("T")
        other = threading.Thread(target=board.show, args=("T",))
        other.start()
        other.join()
    board.tree("T")
    assert fake.calls == [("show", True), ("show", False), ("tree", False)]
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/modules/workflow/application/ports/test_board.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'tests.fakes.fake_board_port'`.

- [ ] **Step 3: Write the port**

Create `unlit/modules/workflow/application/ports/board.py`:

```python
from contextlib import AbstractContextManager
from pathlib import Path
from typing import Protocol

from unlit.modules.workflow.domain.board import BoardComment, Card, CardNode


class BoardPort(Protocol):
    """The board the workflow reads cards from and writes statuses and comments to.

    `repo_dir` names the directory whose board is meant; `None` means the working directory's. Every failure of an
    operation is a `BoardError` carrying the board's own message, unchanged. Reads take no lock and nothing is cached.
    """

    def show(self, card_id: str, *, repo_dir: Path | None = None) -> Card:
        """The card `card_id`, read fresh, its status as the board resolves it (`blocked` is derived)."""
        ...

    def tree(self, card_id: str, *, repo_dir: Path | None = None) -> CardNode:
        """The card `card_id` with its descendants nested, in the board's order, every status resolved."""
        ...

    def roots(self, *, repo_dir: Path | None = None) -> list[CardNode]:
        """One node per top-level card, each with its descendants, in the board's order; `[]` for an empty board."""
        ...

    def set_status(self, card_id: str, status: str, *, repo_dir: Path | None = None) -> Card:
        """Stores `status` on the card and answers the card as it is after the write. Safe to repeat: the same value
        twice is two successes."""
        ...

    def comment_add(self, card_id: str, body: str, *, author: str = "unlit", repo_dir: Path | None = None) -> str:
        """Adds a comment with `body` exactly as given and answers its new id. Not safe to repeat: a second call adds a
        second comment."""
        ...

    def comment_list(self, card_id: str, *, repo_dir: Path | None = None) -> list[BoardComment]:
        """Every comment on the card, oldest first, every author included; `[]` when it has none."""
        ...

    def write_lock(self, repo_dir: Path | None) -> AbstractContextManager[None]:
        """The board's write lock for `repo_dir`, held with `with`: reentrant on one thread, exclusive across threads
        and processes. A failure to take it is raised as it is, never as a `BoardError`."""
        ...
```

- [ ] **Step 4: Write the fake**

Create `tests/fakes/fake_board_port.py`:

```python
import threading
import uuid
from collections.abc import Iterator, Sequence
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from unlit.modules.workflow.domain.board import BoardComment, Card, CardNode
from unlit.modules.workflow.domain.errors import BoardError

START = datetime(2026, 1, 1, tzinfo=UTC)
"""The fake clock's first reading; every stamp is one microsecond past the last."""


@dataclass
class StoredCard:
    """A card as the fake board stores it: `status` as stored, never `blocked`."""

    id: str
    title: str
    status: str
    parent_id: str | None
    description: str | None
    blocked_by: list[str]
    created_at: str


@dataclass
class StoredComment:
    """A comment as the fake board stores it."""

    id: str
    card_id: str
    body: str
    author: str
    created_at: str


class FakeBoardPort:
    """One in-memory board. `repo_dir` selects nothing.

    `writes` holds each successful write in call order; `calls` holds every operation called, as `(name, held)`, where
    `held` says whether the calling thread held the write lock. The write lock is one reentrant lock: `lock_entries`
    counts its passages from free to held, `lock_dirs` the `repo_dir` of each `write_lock` call, and `lock_error`, when
    set, is raised on entry without holding anything.
    """

    def __init__(self) -> None:
        self.cards: dict[str, StoredCard] = {}
        self.comments: list[StoredComment] = []
        self.writes: list[tuple[str, ...]] = []
        self.calls: list[tuple[str, bool]] = []
        self.lock_entries = 0
        self.lock_dirs: list[Path | None] = []
        self.lock_error: BaseException | None = None
        self.lock = threading.RLock()
        self.depth = 0
        self.owner: int | None = None
        self.clock = START

    @property
    def lock_held(self) -> bool:
        return self.depth > 0

    def add_card(
        self,
        title: str,
        *,
        parent_id: str | None = None,
        card_id: str | None = None,
        status: str = "todo",
        description: str | None = None,
        blocked_by: Sequence[str] = (),
        created_at: str | None = None,
    ) -> str:
        if parent_id is not None and parent_id not in self.cards:
            raise AssertionError(f"FakeBoardPort.add_card: unknown parent {parent_id!r}")
        if status == "blocked":
            raise AssertionError("FakeBoardPort.add_card: 'blocked' is derived, never stored; seed blocked_by instead")
        new_id = card_id if card_id is not None else str(uuid.uuid4())
        if new_id in self.cards:
            raise AssertionError(f"FakeBoardPort.add_card: duplicate card id {new_id!r}")
        if created_at is not None:
            self.observe(created_at)
        self.cards[new_id] = StoredCard(
            id=new_id,
            title=title,
            status=status,
            parent_id=parent_id,
            description=description,
            blocked_by=list(blocked_by),
            created_at=created_at if created_at is not None else self.stamp(),
        )
        return new_id

    def block(self, card_id: str, by: str) -> None:
        if card_id not in self.cards:
            raise AssertionError(f"FakeBoardPort.block: unknown card {card_id!r}")
        self.cards[card_id].blocked_by.append(by)

    def add_comment(
        self,
        card_id: str,
        body: str,
        *,
        author: str = "unlit",
        comment_id: str | None = None,
        created_at: str | None = None,
    ) -> str:
        if card_id not in self.cards:
            raise AssertionError(f"FakeBoardPort.add_comment: unknown card {card_id!r}")
        if not body.strip():
            raise AssertionError("FakeBoardPort.add_comment: the board stores no empty body")
        if created_at is not None:
            self.observe(created_at)
        comment = StoredComment(
            id=comment_id if comment_id is not None else str(uuid.uuid4()),
            card_id=card_id,
            body=body,
            author=author,
            created_at=created_at if created_at is not None else self.stamp(),
        )
        self.comments.append(comment)
        return comment.id

    def show(self, card_id: str, *, repo_dir: Path | None = None) -> Card:
        self.record("show")
        stored = self.cards.get(card_id)
        if stored is None:
            raise BoardError(f"no card, issue, or document with id {card_id}", error_type="CardNotFoundError")
        return self.card(stored)

    def tree(self, card_id: str, *, repo_dir: Path | None = None) -> CardNode:
        self.record("tree")
        return self.node(self.require_card(card_id))

    def roots(self, *, repo_dir: Path | None = None) -> list[CardNode]:
        self.record("roots")
        return [self.node(stored) for stored in self.children_of(None)]

    def set_status(self, card_id: str, status: str, *, repo_dir: Path | None = None) -> Card:
        self.record("set_status")
        stored = self.require_card(card_id)
        if status == "blocked":
            raise BoardError("status cannot be set to 'blocked' directly; it is derived", error_type="InvalidStatusError")
        stored.status = status
        self.writes.append(("set_status", card_id, status))
        return self.card(stored)

    def comment_add(self, card_id: str, body: str, *, author: str = "unlit", repo_dir: Path | None = None) -> str:
        self.record("comment_add")
        self.require_entity(card_id)
        if not body.strip():
            raise BoardError("comment body is empty", error_type="EmptyCommentError")
        comment = StoredComment(id=str(uuid.uuid4()), card_id=card_id, body=body, author=author, created_at=self.stamp())
        self.comments.append(comment)
        self.writes.append(("comment_add", card_id, body, author))
        return comment.id

    def comment_list(self, card_id: str, *, repo_dir: Path | None = None) -> list[BoardComment]:
        self.record("comment_list")
        self.require_entity(card_id)
        mine = sorted((each for each in self.comments if each.card_id == card_id), key=lambda each: each.created_at)
        return [BoardComment(id=each.id, body=each.body, author=each.author) for each in mine]

    def write_lock(self, repo_dir: Path | None) -> AbstractContextManager[None]:
        self.lock_dirs.append(repo_dir)
        return self.holding()

    @contextmanager
    def holding(self) -> Iterator[None]:
        if self.lock_error is not None:
            raise self.lock_error
        with self.lock:
            if self.depth == 0:
                self.lock_entries += 1
                self.owner = threading.get_ident()
            self.depth += 1
            try:
                yield
            finally:
                self.depth -= 1
                if self.depth == 0:
                    self.owner = None

    def record(self, name: str) -> None:
        self.calls.append((name, self.owner == threading.get_ident()))

    def stamp(self) -> str:
        self.clock += timedelta(microseconds=1)
        return self.clock.isoformat(timespec="microseconds")

    def observe(self, stamp: str) -> None:
        self.clock = max(self.clock, datetime.fromisoformat(stamp))

    def require_card(self, card_id: str) -> StoredCard:
        stored = self.cards.get(card_id)
        if stored is None:
            raise BoardError(f"no card with id {card_id}", error_type="CardNotFoundError")
        return stored

    def require_entity(self, card_id: str) -> None:
        if card_id not in self.cards:
            raise BoardError(f"no entity with id {card_id}", error_type="EntityNotFoundError")

    def children_of(self, parent_id: str | None) -> list[StoredCard]:
        return sorted((each for each in self.cards.values() if each.parent_id == parent_id), key=lambda each: each.created_at)

    def resolved(self, stored: StoredCard, seen: frozenset[str] = frozenset()) -> str:
        if stored.status != "todo":
            return stored.status
        if stored.id in seen:
            return "todo"
        seen = seen | {stored.id}
        for blocker_id in stored.blocked_by:
            blocker = self.cards.get(blocker_id)
            if blocker is not None and self.resolved(blocker, seen) != "done":
                return "blocked"
        parent = self.cards.get(stored.parent_id) if stored.parent_id is not None else None
        if parent is not None and self.resolved(parent, seen) == "blocked":
            return "blocked"
        return "todo"

    def card(self, stored: StoredCard) -> Card:
        return Card(
            id=stored.id,
            title=stored.title,
            status=self.resolved(stored),
            parent_id=stored.parent_id,
            description=stored.description,
            blocked_by=list(stored.blocked_by),
            created_at=stored.created_at,
        )

    def node(self, stored: StoredCard) -> CardNode:
        return CardNode(
            id=stored.id,
            title=stored.title,
            status=self.resolved(stored),
            description=stored.description,
            blocked_by=list(stored.blocked_by),
            created_at=stored.created_at,
            children=[self.node(child) for child in self.children_of(stored.id)],
        )
```

Notes for the implementer: the seeding refusals' `match` texts in the test (`unknown parent`, `'blocked' is derived`,
`duplicate card id 'c1'`, `unknown card 'nope'`, `no empty body`) are substrings of these messages; keep them. The
resolved-status rule (a stored `todo` reads `blocked` behind a blocker on the board that does not resolve `done`, or
under a parent that resolves `blocked`; a cycle is cut as `todo`) is what makes a parent blocked by its own child read
`blocked`, and the child too.

- [ ] **Step 5: Run the fake's tests to see them pass**

Run: `timeout 300 uv run pytest tests/modules/workflow/application/ports/test_board.py -q`
Expected: all pass.

- [ ] **Step 6: Run ruff and the rest of the suite but the architecture guard**

Run: `uv run ruff check && timeout 600 uv run pytest -q --deselect tests/architecture/test_rules.py::test_the_architecture_holds`
Expected: ruff clean; every test passes.

- [ ] **Step 7: Run `xarch` and check the one expected finding**

Run: `uv run xarch check --strict`
Expected: exactly one violation,
`unlit/modules/workflow/application/ports/board.py:...: BoardPort is a port that nothing else in the app names (dead-code)`.
Nothing else (in particular no `stand-ins` finding: `FakeBoardPort` defines every port method and is named by a test).
This finding is the port waiting for its first user, `RollupService`, which Task 4 adds; do not work around it here
(no stub user, no deletion). Any other finding: stop and fix it.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/workflow/application/ports/board.py tests/fakes/fake_board_port.py \
  tests/modules/workflow/application/ports/test_board.py
git commit -F - <<'EOF'
feat(workflow): BoardPort and its in-memory fake

The port's first user, the rollup service, lands in the next commit.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
```

---

### Task 4: `RollupService`

**Files:**
- Create: `unlit/modules/workflow/application/services/rollup.py`
- Create: `tests/modules/workflow/application/services/__init__.py` (empty)
- Create: `tests/modules/workflow/application/services/test_rollup.py`

**Interfaces:**
- Consumes: `BoardPort` (Task 3), `FakeBoardPort` with `add_card`, `block`, `writes`, `calls`, `lock_entries`,
  `lock_dirs`, `lock_held`, `lock_error`, `cards` (Task 3); `MAX_ANCESTRY_DEPTH`, `is_human_terminal`,
  `rollup_status`, `stored_status` (Task 2); `BoardError` (Task 1).
- Produces: `unlit.modules.workflow.application.services.rollup.RollupService(board: BoardPort)` with
  `set_status(self, card: str, status: str, repo_dir: Path | None = None) -> dict[str, object]`, answering
  `{"card": str, "status": str, "rolled_up": list[{"card": str, "status": str}]}`.

- [ ] **Step 1: Create the test package**

Create the empty file `tests/modules/workflow/application/services/__init__.py`.

- [ ] **Step 2: Write the failing service tests**

Create `tests/modules/workflow/application/services/test_rollup.py`:

```python
import threading
from operator import methodcaller
from pathlib import Path

import pytest

from tests.fakes.fake_board_port import FakeBoardPort
from unlit.modules.workflow.application.services.rollup import RollupService
from unlit.modules.workflow.domain.errors import BoardError

REPO = Path("/repo")


def card(name: str, parent: str | None = None, **fields) -> methodcaller:
    """Seeds the card `name`, its title and id both `name`."""
    return methodcaller("add_card", name, card_id=name, parent_id=parent, **fields)


def chain(length: int) -> list[methodcaller]:
    """Seeds `L0` to `L<length>`, each the child of the one before: `L<n>` has exactly `n` ancestors."""
    return [card("L0"), *(card(f"L{level}", f"L{level - 1}") for level in range(1, length + 1))]


def seeded(*steps: methodcaller) -> FakeBoardPort:
    """A fake board with every seeding step applied, in order."""
    board = FakeBoardPort()
    for step in steps:
        step(board)
    return board


def shown(board: FakeBoardPort) -> dict[str, str]:
    """Every card's status as the board shows it."""
    return {card_id: board.show(card_id).status for card_id in board.cards}


def written(name: str, status: str, *rolled: tuple[str, str]) -> dict[str, object]:
    """The mapping a rollup answers."""
    return {"card": name, "status": status, "rolled_up": [{"card": each, "status": state} for each, state in rolled]}


TERMINAL_CARD = (card("M", status="in_progress"), card("S", "M", status="in_progress"))
TERMINAL_PARENT = (card("M", status="in_progress"),)


@pytest.mark.parametrize("given, when, then", [
    pytest.param((card("M"), card("S", "M"), card("T", "S")), [("T", "in_progress")],
                 ([written("T", "in_progress", ("S", "in_progress"), ("M", "in_progress"))],
                  {"M": "in_progress", "S": "in_progress", "T": "in_progress"}),
                 id="a card set in progress rolls its story and milestone to in progress"),
    pytest.param((card("T"),), [("T", "done"), ("T", "done")],
                 ([written("T", "done"), written("T", "done")], {"T": "done"}),
                 id="a second identical call returns the same mapping and rolls nothing up"),
    pytest.param((card("T"),), [("T", "in_progress"), ("T", "done")],
                 ([written("T", "in_progress"), written("T", "done")], {"T": "done"}),
                 id="a later call with a different status overwrites"),
    pytest.param((card("M"), card("S", "M"), card("T", "S"), card("U", "S")), [("T", "in_progress")],
                 ([written("T", "in_progress", ("S", "in_progress"), ("M", "in_progress"))],
                  {"M": "in_progress", "S": "in_progress", "T": "in_progress", "U": "todo"}),
                 id="the first subtask going in progress starts story and milestone"),
    pytest.param((card("M", status="in_progress"), card("S", "M", status="in_progress"), card("T", "S", status="done"),
                  card("U", "S", status="in_progress")), [("U", "done"), ("U", "done")],
                 ([written("U", "done", ("S", "done"), ("M", "done")), written("U", "done")],
                  {"M": "done", "S": "done", "T": "done", "U": "done"}),
                 id="the last subtask going done marks story and milestone done, and again changes nothing"),
    pytest.param((card("M"), card("S", "M", status="in_progress"), card("T", "S", status="in_progress"), card("U", "S")),
                 [("T", "in_progress")],
                 ([written("T", "in_progress", ("M", "in_progress"))],
                  {"M": "in_progress", "S": "in_progress", "T": "in_progress", "U": "todo"}),
                 id="a stale grandparent is repaired past a correct parent"),
    pytest.param((card("L"),), [("L", "in_progress")], ([written("L", "in_progress")], {"L": "in_progress"}),
                 id="a card with no parent rolls nothing up"),
    pytest.param((card("S", status="in_progress"), card("T", "S"), card("U", "S", blocked_by=("T",))), [("T", "todo")],
                 ([written("T", "todo", ("S", "todo"))], {"S": "todo", "T": "todo", "U": "blocked"}),
                 id="a blocked sibling counts as todo"),
    pytest.param((card("M"), card("E", "M"), card("S", "M", blocked_by=("E",)), card("T", "S")), [("T", "todo")],
                 ([written("T", "blocked")], {"M": "todo", "E": "todo", "S": "blocked", "T": "blocked"}),
                 id="a parent reported blocked is not rewritten and the card reports blocked"),
    pytest.param((*TERMINAL_CARD, card("T", "S", status="merged")), [("T", "done")],
                 ([written("T", "merged", ("S", "done"), ("M", "done"))], {"M": "done", "S": "done", "T": "merged"}),
                 id="a merged card is not written but its ancestors are rolled"),
    pytest.param((*TERMINAL_CARD, card("T", "S", status="canceled")), [("T", "done")],
                 ([written("T", "canceled")], {"M": "in_progress", "S": "in_progress", "T": "canceled"}),
                 id="a canceled card is not written and its ancestors stay"),
    pytest.param((*TERMINAL_CARD, card("T", "S", status="archived")), [("T", "done")],
                 ([written("T", "archived")], {"M": "in_progress", "S": "in_progress", "T": "archived"}),
                 id="an archived card is not written and its ancestors stay"),
    pytest.param((*TERMINAL_CARD, card("T", "S", status="MERGED")), [("T", "done")],
                 ([written("T", "MERGED", ("S", "done"), ("M", "done"))], {"M": "done", "S": "done", "T": "MERGED"}),
                 id="a MERGED card is not written but its ancestors are rolled"),
    pytest.param((*TERMINAL_PARENT, card("S", "M", status="merged"), card("T", "S")), [("T", "done")],
                 ([written("T", "done", ("M", "done"))], {"M": "done", "S": "merged", "T": "done"}),
                 id="a merged parent is never written"),
    pytest.param((*TERMINAL_PARENT, card("S", "M", status="canceled"), card("T", "S")), [("T", "done")],
                 ([written("T", "done")], {"M": "in_progress", "S": "canceled", "T": "done"}),
                 id="a canceled parent is never written"),
    pytest.param((*TERMINAL_PARENT, card("S", "M", status="archived"), card("T", "S")), [("T", "done")],
                 ([written("T", "done")], {"M": "in_progress", "S": "archived", "T": "done"}),
                 id="an archived parent is never written"),
    pytest.param((*TERMINAL_PARENT, card("S", "M", status="Canceled"), card("T", "S")), [("T", "done")],
                 ([written("T", "done")], {"M": "in_progress", "S": "Canceled", "T": "done"}),
                 id="a Canceled parent is never written"),
    pytest.param((card("M"), card("S", "M", status="in_progress"), card("A", "S", status="merged"),
                  card("B", "S", status="canceled"), card("C", "S"), card("D", "S", status="archived")), [("C", "done")],
                 ([written("C", "done", ("S", "done"), ("M", "done"))],
                  {"M": "done", "S": "done", "A": "merged", "B": "canceled", "C": "done", "D": "archived"}),
                 id="canceled and archived siblings are skipped and merged counts as done"),
    pytest.param((card("M"), card("S", "M", status="in_progress"), card("X", "S", status="canceled")), [("X", "done")],
                 ([written("X", "canceled", ("M", "in_progress"))], {"M": "in_progress", "S": "in_progress", "X": "canceled"}),
                 id="a parent whose children are all out of play is not written and the walk goes on"),
    pytest.param(tuple(chain(16)), [("L16", "in_progress")],
                 ([written("L16", "in_progress", *((f"L{level}", "in_progress") for level in range(15, -1, -1)))],
                  {f"L{level}": "in_progress" for level in range(17)}),
                 id="a chain of exactly sixteen ancestors is walked whole"),
])
def test_set_status_rolls_up(given, when, then):
    board = seeded(*given)
    service = RollupService(board)
    assert ([service.set_status(name, status) for name, status in when], shown(board)) == then


@pytest.mark.parametrize("given, when, then", [
    pytest.param((), ("deadbeef", "done"), ("no card, issue, or document with id deadbeef", "CardNotFoundError", []),
                 id="a nonexistent card raises the board's error and writes nothing"),
    pytest.param((), ("", "done"), ("no card, issue, or document with id ", "CardNotFoundError", []),
                 id="an empty card id raises the board's error and writes nothing"),
    pytest.param(tuple(chain(17)), ("L17", "done"),
                 ("exceeded maximum ancestry depth", None,
                  [("set_status", "L17", "done"), *(("set_status", f"L{level}", "done") for level in range(16, 0, -1))]),
                 id="a seventeenth ancestor raises after the card and sixteen ancestors are written"),
])
def test_set_status_refuses(given, when, then):
    board = seeded(*given)
    with pytest.raises(BoardError) as raised:
        RollupService(board).set_status(*when)
    assert (raised.value.message, raised.value.error_type, board.writes) == then


def test_every_board_call_of_a_rollup_is_made_under_the_write_lock():
    board = seeded(card("M"), card("S", "M"), card("T", "S"))
    RollupService(board).set_status("T", "done", repo_dir=REPO)
    assert board.calls == [
        ("show", True), ("set_status", True),
        ("show", True), ("tree", True), ("set_status", True),
        ("show", True), ("tree", True), ("set_status", True),
        ("show", True),
    ]


def test_a_rollup_that_writes_three_cards_takes_the_lock_once():
    board = seeded(card("M"), card("S", "M"), card("T", "S"))
    result = RollupService(board).set_status("T", "done", repo_dir=REPO)
    assert result == written("T", "done", ("S", "done"), ("M", "done"))
    assert (board.lock_entries, board.lock_held) == (1, False)


@pytest.mark.parametrize("given, when", [
    pytest.param((), ("deadbeef", "done"), id="after the board refuses the card"),
    pytest.param(tuple(chain(17)), ("L17", "done"), id="after the depth guard refuses the walk"),
])
def test_the_lock_is_free_after_a_refused_rollup(given, when):
    board = seeded(*given)
    with pytest.raises(BoardError):
        RollupService(board).set_status(*when, repo_dir=REPO)
    assert (board.lock_held, board.lock_entries) == (False, 1)


def test_a_rollup_inside_a_write_lock_its_thread_holds_completes():
    board = seeded(card("S"), card("T", "S"))
    with board.write_lock(REPO):
        result = RollupService(board).set_status("T", "done", repo_dir=REPO)
    assert result == written("T", "done", ("S", "done"))
    assert (board.lock_entries, board.lock_held) == (1, False)


@pytest.mark.parametrize("repo_dir", [
    pytest.param(REPO, id="a repo_dir given is the lock's"),
    pytest.param(None, id="no repo_dir is passed on as none"),
])
def test_the_lock_is_taken_for_the_repo_dir_given(repo_dir):
    board = seeded(card("T"))
    RollupService(board).set_status("T", "done", repo_dir=repo_dir)
    assert board.lock_dirs == [repo_dir]


def test_a_lock_error_propagates_before_any_board_call():
    board = seeded(card("T"))
    error = TimeoutError("the board lock is busy")
    board.lock_error = error
    with pytest.raises(TimeoutError) as raised:
        RollupService(board).set_status("T", "done", repo_dir=REPO)
    assert raised.value is error
    assert (board.calls, board.writes, board.lock_held) == ([], [], False)


def test_concurrent_rollups_reach_done():
    stories = ("S0", "S1")
    subtasks = [f"{story}.T{index}" for story in stories for index in range(4)]
    board = seeded(card("M"), *(card(story, "M") for story in stories), *(card(each, each.split(".")[0]) for each in subtasks))
    service = RollupService(board)
    barrier = threading.Barrier(len(subtasks))
    results: dict[str, dict[str, object]] = {}
    errors: list[BaseException] = []

    def finish(subtask: str) -> None:
        barrier.wait()
        try:
            results[subtask] = service.set_status(subtask, "done")
        except BaseException as error:
            errors.append(error)

    threads = [threading.Thread(target=finish, args=(subtask,)) for subtask in subtasks]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert errors == []
    assert sorted(results) == sorted(subtasks)
    assert {result["status"] for result in results.values()} == {"done"}
    assert {name: board.show(name).status for name in ("M", *stories)} == {"M": "done", "S0": "done", "S1": "done"}
```

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest tests/modules/workflow/application/services/test_rollup.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.services.rollup'`.

- [ ] **Step 4: Write the service**

Create `unlit/modules/workflow/application/services/rollup.py`:

```python
from pathlib import Path

from unlit.modules.workflow.application.logic.rollup import (
    MAX_ANCESTRY_DEPTH,
    is_human_terminal,
    rollup_status,
    stored_status,
)
from unlit.modules.workflow.application.ports.board import BoardPort
from unlit.modules.workflow.domain.errors import BoardError


class RollupService:
    """Writes a card's status on the board and rolls it up the card's ancestors."""

    def __init__(self, board: BoardPort) -> None:
        self._board = board

    def set_status(self, card: str, status: str, repo_dir: Path | None = None) -> dict[str, object]:
        """Writes `status` on `card`, then walks every ancestor up to the root and writes each one whose status, rolled
        up from its direct children, differs from what it stores.

        A card or ancestor whose status only a person sets (`merged`, `canceled`, `archived`, any case) is never
        written; the walk still goes on past it, and past every ancestor left unchanged. Every ancestor is read fresh.
        The whole call holds the board's write lock for `repo_dir` once, and `repo_dir` is passed as given to every
        board call. More than `MAX_ANCESTRY_DEPTH` ancestors raises `BoardError("exceeded maximum ancestry depth")`.
        A `BoardError` from the board propagates; writes made before it stay. An error taking the lock propagates
        before any board call. Safe to repeat.

        Answers `{"card": id, "status": status, "rolled_up": [{"card": id, "status": status}, ...]}`: the statuses the
        board answered with, `rolled_up` holding only the ancestors this call changed, nearest first.
        """
        board = self._board
        with board.write_lock(repo_dir):
            current_card = board.show(card, repo_dir=repo_dir)
            if is_human_terminal(current_card.status):
                written = current_card
            else:
                written = board.set_status(card, status, repo_dir=repo_dir)
            rolled_up: list[dict[str, str]] = []
            current = written.id
            depth = 0
            while True:
                parent_id = board.show(current, repo_dir=repo_dir).parent_id
                if not parent_id:
                    break
                depth += 1
                if depth > MAX_ANCESTRY_DEPTH:
                    raise BoardError("exceeded maximum ancestry depth")
                node = board.tree(parent_id, repo_dir=repo_dir)
                target = rollup_status(child.status for child in node.children)
                if target is not None and not is_human_terminal(node.status) and stored_status(node.status) != target:
                    parent = board.set_status(parent_id, target, repo_dir=repo_dir)
                    rolled_up.append({"card": parent.id, "status": parent.status})
                current = parent_id
            return {"card": written.id, "status": written.status, "rolled_up": rolled_up}
```

- [ ] **Step 5: Run the service tests to see them pass**

Run: `timeout 300 uv run pytest tests/modules/workflow/application/services/test_rollup.py -q`
Expected: all pass.

- [ ] **Step 6: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green; `xarch` now reports `OK: no violations` (the `dead-code` finding of Task 3 is gone because
`RollupService` names `BoardPort`). If `xarch` reports `pass-through` or `holds` for the service, stop and report.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/workflow/application/services/rollup.py tests/modules/workflow/application/services/__init__.py \
  tests/modules/workflow/application/services/test_rollup.py
git commit -F - <<'EOF'
feat(workflow): the rollup step as RollupService over BoardPort

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
```

---

### Task 5: The board seam replay and its gate

**Files:**
- Create: `tests/modules/workflow/application/services/test_rollup_replay.py`

**Interfaces:**
- Consumes: `CASES`, `Case`, `cases(*calls, board=...)`, `opens_board` from `tests.modules.workflow.steps_recording`
  (Task 2); `FakeBoardPort` (Task 3); `RollupService` (Task 4); `BoardError` (Task 1).
- Produces: `test_each_rollup_case_answers_what_am_recorded`, `test_every_recorded_case_is_replayed` (named by the
  seam map of Task 6).

The recording's `do` steps that open a board are: `{"board": "<case>/b"}`; `{"card": {"name", "title", "parent"?,
"blocked_by"?}}`; `{"brd": ["update", "<card:X>", "--status", s]}`; `{"call": "set_status", "args": {"card", "status",
"repo_dir"}}`; `{"holding": {"lock": "board", "path": "<case>/b", "same_thread": true, "do": [...]}}`. A recorded
`raised` outcome is `{"raised": {"type": "BoardError", "message": "<text> (argv=..., exit_code=...)", "attributes":
{"message", "error_type", "argv", "exit_code"}}}`; `unlit`'s `str(error)` is `attributes.message` (the deviation), and
`argv`/`exit_code` are not compared. `observed` holds any of `board` (name → status), `locks_free`
(`{"board <case>/b": true}`) and `finished` (`[true]`), or nothing.

- [ ] **Step 1: Write the replay**

Create `tests/modules/workflow/application/services/test_rollup_replay.py`:

```python
"""The `rollup` cases of the steps seam recording that open a board, replayed against `RollupService` over the
in-memory board: one board per case, its `do` list in order, every outcome and observation the recorded one."""

from collections import Counter
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.fake_board_port import FakeBoardPort
from tests.modules.workflow.steps_recording import CASES, Case, cases, opens_board
from unlit.modules.workflow.application.services.rollup import RollupService
from unlit.modules.workflow.domain.errors import BoardError


def recorded(entry: dict[str, Any]) -> dict[str, Any]:
    """A recorded outcome as the replay compares it: a raised error by its type, its message (which `str(error)` must
    equal too) and its error type; `argv` and `exit_code` are not compared."""
    if "raised" not in entry:
        return entry
    raised = entry["raised"]
    attributes = raised["attributes"]
    return {"raised": {"type": raised["type"], "message": attributes["message"], "str": attributes["message"],
                       "error_type": attributes["error_type"]}}


class Replay:
    """One case's `do` list played against a fresh board: the ids of the cards it names, the outcome of every
    `set_status` call, and one `True` per `holding` block that finished."""

    def __init__(self, case: Case, tmp_path: Path) -> None:
        self.folder = tmp_path / case.id
        self.board = FakeBoardPort()
        self.service = RollupService(self.board)
        self.ids: dict[str, str] = {}
        self.outcomes: list[dict[str, Any]] = []
        self.finished: list[bool] = []

    def text(self, value: str) -> str:
        """`value` with `<case>` as the case folder and each `<card:X>` as the id of the card named `X`."""
        value = value.replace("<case>", str(self.folder))
        for name, card_id in self.ids.items():
            value = value.replace(f"<card:{name}>", card_id)
        return value

    def expand(self, value: Any) -> Any:
        """`value` with `text` applied to every string, through lists, dict keys and dict values."""
        if isinstance(value, str):
            return self.text(value)
        if isinstance(value, list):
            return [self.expand(each) for each in value]
        if isinstance(value, dict):
            return {self.expand(key): self.expand(each) for key, each in value.items()}
        return value

    def play(self, steps: list[dict[str, Any]]) -> None:
        """Every step, in order; an unknown step fails the test."""
        for step in steps:
            match step:
                case {"board": _}:
                    self.board = FakeBoardPort()
                    self.service = RollupService(self.board)
                case {"card": {"name": name, "title": title, **rest}}:
                    parent = rest.get("parent")
                    self.ids[name] = self.board.add_card(
                        title,
                        parent_id=self.ids[parent] if parent is not None else None,
                        blocked_by=[self.ids[blocker] for blocker in rest.get("blocked_by", [])],
                    )
                case {"brd": ["update", card, "--status", status]}:
                    self.board.set_status(self.text(card), status)
                case {"call": "set_status", "args": args}:
                    self.outcomes.append(self.call(self.expand(args)))
                case {"holding": {"lock": "board", "path": path, "same_thread": True, "do": inner}}:
                    with self.board.write_lock(Path(self.text(path))):
                        self.play(inner)
                    self.finished.append(True)
                case _:
                    raise AssertionError(f"no replay for the step {step!r}")

    def call(self, args: dict[str, Any]) -> dict[str, Any]:
        """One `set_status` call's outcome: what it answered, or the `BoardError` it raised."""
        try:
            return {"returned": self.service.set_status(args["card"], args["status"], repo_dir=Path(args["repo_dir"]))}
        except BoardError as error:
            return {"raised": {"type": type(error).__name__, "message": error.message, "str": str(error),
                               "error_type": error.error_type}}

    def observed(self, expected: dict[str, Any]) -> dict[str, Any]:
        """What the case observes, read from the board for each key the recording holds."""
        seen: dict[str, Any] = {}
        if "board" in expected:
            seen["board"] = {name: self.board.show(self.ids[name]).status for name in expected["board"]}
        if "locks_free" in expected:
            seen["locks_free"] = {self.text(key): not self.board.lock_held for key in expected["locks_free"]}
        if "finished" in expected:
            seen["finished"] = self.finished
        return seen


@pytest.mark.parametrize("case", cases("rollup", board=True))
def test_each_rollup_case_answers_what_am_recorded(case: Case, tmp_path: Path):
    replay = Replay(case, tmp_path)
    replay.play(case.given["do"])
    assert replay.outcomes == [replay.expand(recorded(entry)) for entry in case.returned]
    assert replay.observed(case.observed) == replay.expand(case.observed)


def test_every_recorded_case_is_replayed():
    rollup = [case for case in CASES if case.call == "rollup"]
    assert (len(rollup), len({case.id for case in rollup})) == (37, 37)
    assert Counter(opens_board(case) for case in rollup) == Counter({False: 13, True: 24})
```

- [ ] **Step 2: Run the replay**

Run: `timeout 300 uv run pytest tests/modules/workflow/application/services/test_rollup_replay.py -q`
Expected: `25 passed` (24 cases and the gate). The replay is written after the code it checks, so it passes on first
run; to see that it can fail, temporarily change `"exceeded maximum ancestry depth"` in
`unlit/modules/workflow/application/services/rollup.py` to `"exceeded the ancestry depth"`, run the replay (expect
failures in `rollup.the_walk_is_capped_at_sixteen_ancestors` and `rollup.a_failed_rollup_releases_the_board_lock`),
then revert the change with `git checkout unlit/modules/workflow/application/services/rollup.py` and run again
(`25 passed`).

- [ ] **Step 3: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 4: Commit**

```bash
git add tests/modules/workflow/application/services/test_rollup_replay.py
git commit -F - <<'EOF'
test(workflow): replay the rollup cases of the steps seam recording

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
```

---

### Task 6: The test maps and the deviation

**Files:**
- Create: `docs/project/engine-test-map/test_rollup.md`
- Create: `docs/project/engine-test-map/test_fake_board.md`
- Create: `docs/project/engine-test-map/steps_seam_rollup.md`
- Modify: `docs/project/engine-deviations.md` (append one section at the end)

**Interfaces:**
- Consumes: the test names of Tasks 1 to 5 (each row below names one that exists).
- Produces: nothing code reads, but `tests/architecture/test_map_rows_name_real_tests.py` and
  `tests/architecture/test_findings_name_their_closing.py` read the three maps on every gate.

- [ ] **Step 1: Write `test_rollup.md`**

Create `docs/project/engine-test-map/test_rollup.md` with exactly this content:

````markdown
# Test map: `am` `tests/steps/test_rollup.py`

Source: `am` at `74cc2a0`, `tests/steps/test_rollup.py` (35 test functions). Card `6cd37fc7`.

## Findings

1. The cross-process exclusion of the board's write lock (another engine process holding it, one `flock` per
   resolved repository, the working directory when `repo_dir` is `None`) is proved by no test of this card: the
   rollup runs over `FakeBoardPort`, whose lock is one in-process `RLock`. The walk is proved to take the board's lock
   once, hold it for every board call and release it on every path. Closed by card `3f7d3404`.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `steps/rollup.py`: `MAX_ANCESTRY_DEPTH`, `stored_status`, `rollup_status` | `unlit/modules/workflow/application/logic/rollup.py` |
| `steps/rollup.py`: `_HUMAN_TERMINAL`, `_is_human_terminal` | `HUMAN_TERMINAL_STATUSES`, `is_human_terminal` in `unlit/modules/workflow/application/logic/rollup.py`; public, since the service reads them |
| `census.py`: `FINISHED_STATUSES`, `OUT_OF_PLAY_STATUSES`, `is_finished`, `is_out_of_play` | the two sets in `unlit/modules/workflow/application/logic/rollup.py`; `workflow` may not import `runs`, so the rule holds its own |
| `steps/rollup.py`: `set_status(card, status, repo_dir=None)` | `RollupService(board).set_status(card, status, repo_dir=None)` in `unlit/modules/workflow/application/services/rollup.py`, over `BoardPort` |
| `board.py`: `show`, `tree`, `set_status`, `write_lock` | `BoardPort` in `unlit/modules/workflow/application/ports/board.py` |
| `board.py`: `BoardError` | `unlit/modules/workflow/domain/errors.py`, without `argv` and `exit_code`; see [engine-deviations.md](../engine-deviations.md) |
| `tests/steps/test_rollup.py`: `_Board`, `mem_board` | `FakeBoardPort` in `tests/fakes/fake_board_port.py` |
| `tests/steps/test_rollup.py`: `_CountingRLock`, `_write_lock_held_by_another_thread` | `FakeBoardPort.lock_entries`, `FakeBoardPort.calls` and `FakeBoardPort.lock_held` |

## Tests

Abbreviations: `S` is `tests/modules/workflow/application/services/test_rollup.py`; `L` is
`tests/modules/workflow/application/logic/test_rollup.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_set_status_really_changes_the_card_on_the_board:83` | reshaped | `S::test_set_status_rolls_up[a card set in progress rolls its story and milestone to in progress]` | over the fake, not the real board |
| `test_a_second_identical_call_is_a_harmless_no_op:107` | reshaped | `S::test_set_status_rolls_up[a second identical call returns the same mapping and rolls nothing up]` | |
| `test_a_later_call_with_a_different_status_overwrites:118` | reshaped | `S::test_set_status_rolls_up[a later call with a different status overwrites]` | |
| `test_a_nonexistent_card_raises_board_error:129` | reshaped | `S::test_set_status_refuses[a nonexistent card raises the board's error and writes nothing]` | the message and `error_type` are asserted too |
| `test_an_empty_card_id_raises_board_error:135` | reshaped | `S::test_set_status_refuses[an empty card id raises the board's error and writes nothing]` | |
| `test_the_first_subtask_going_in_progress_starts_story_and_milestone:142` | reshaped | `S::test_set_status_rolls_up[the first subtask going in progress starts story and milestone]` | |
| `test_the_last_subtask_going_done_marks_story_and_milestone_done:159` | reshaped | `S::test_set_status_rolls_up[the last subtask going done marks story and milestone done, and again changes nothing]` | the starting statuses are seeded, not written |
| `test_a_stale_grandparent_is_repaired_past_a_correct_parent:189` | reshaped | `S::test_set_status_rolls_up[a stale grandparent is repaired past a correct parent]` | |
| `test_a_card_with_no_parent_rolls_nothing_up:207` | reshaped | `S::test_set_status_rolls_up[a card with no parent rolls nothing up]` | |
| `test_a_blocked_sibling_counts_as_todo_when_rolling_up:216` | reshaped | `S::test_set_status_rolls_up[a blocked sibling counts as todo]` | |
| `test_a_parent_reported_blocked_is_not_rewritten_to_todo:241` | reshaped | `S::test_set_status_rolls_up[a parent reported blocked is not rewritten and the card reports blocked]` | the returned status `blocked` is asserted too |
| `test_the_walk_is_capped_at_sixteen_ancestors:265` | reshaped | `S::test_set_status_rolls_up[a chain of exactly sixteen ancestors is walked whole]`, `S::test_set_status_refuses[a seventeenth ancestor raises after the card and sixteen ancestors are written]` | no longer a soak test: the fake makes the chain cheap; the depth error has no `argv` (see [engine-deviations.md](../engine-deviations.md)) |
| `test_the_whole_rollup_walk_runs_under_the_board_lock:306` | reshaped | `S::test_every_board_call_of_a_rollup_is_made_under_the_write_lock` | every call, `set_status` included, is asserted under the lock, in order |
| `test_the_card_write_and_whole_walk_are_one_critical_section:368` | reshaped | `S::test_a_rollup_that_writes_three_cards_takes_the_lock_once` | `lock_entries` in place of `_CountingRLock` |
| `test_a_failed_rollup_releases_the_board_lock:390` | reshaped | `S::test_the_lock_is_free_after_a_refused_rollup` | one row for the board's refusal, one for the depth guard |
| `test_rollup_reenters_a_board_lock_its_own_thread_already_holds:405` | reshaped | `S::test_a_rollup_inside_a_write_lock_its_thread_holds_completes` | on the test's own thread: a non-reentrant lock would hang, and no join timeout is used |
| `test_concurrent_rollups_reach_done:436` | reshaped | `S::test_concurrent_rollups_reach_done` | one iteration over the fake, eight threads behind a barrier, joined without a timeout |
| `test_a_rollup_waits_for_another_process_holding_the_board_lock:644` | left | | card `3f7d3404`: the real cross-process `flock` under the board adapter (Finding 1) |
| `test_a_nested_rollup_walk_runs_every_brd_call_under_one_flock:669` | left | | card `3f7d3404`: every board call under one `flock` of the adapter's lock (Finding 1); the in-process order is proved by `S::test_every_board_call_of_a_rollup_is_made_under_the_write_lock` |
| `test_a_board_lock_timeout_propagates_before_any_brd_call:696` | reshaped | `S::test_a_lock_error_propagates_before_any_board_call` | over the fake's `lock_error`; the error comes back unchanged and no board call is made |
| `test_a_failed_rollup_releases_the_board_flock:710` | left | | card `3f7d3404`: the adapter's `flock` is free after a failure (Finding 1) |
| `test_the_board_lock_is_one_per_resolved_repository_and_defaults_to_the_cwd:718` | left | | card `3f7d3404`: the adapter keys the lock by the resolved `repo_dir` (Finding 1); the service passes `repo_dir` as given, proved by `S::test_the_lock_is_taken_for_the_repo_dir_given` |
| `test_stored_status_flattens_blocked_to_todo:738` | reshaped | `L::test_stored_status` | a table |
| `test_rollup_status_is_none_without_children:745` | reshaped | `L::test_rollup_status[no children: nothing to write]` | |
| `test_rollup_status_is_todo_when_every_child_is_todo:749` | reshaped | `L::test_rollup_status[every child todo is todo]` | |
| `test_rollup_status_counts_blocked_children_as_todo:753` | reshaped | `L::test_rollup_status[a blocked child counts as todo]`, `L::test_rollup_status[a lone blocked child counts as todo]` | |
| `test_rollup_status_is_done_when_every_child_is_done:758` | reshaped | `L::test_rollup_status[every child done is done]` | |
| `test_rollup_status_is_in_progress_by_progress_not_least_advanced:762` | reshaped | `L::test_rollup_status[one done among todo is in progress]`, `L::test_rollup_status[one done beside a blocked child is in progress]`, `L::test_rollup_status[a child in progress is in progress]`, `L::test_rollup_status[a mix is in progress]` | |
| `test_rollup_status_accepts_a_generator:770` | reshaped | `L::test_rollup_status_accepts_a_generator` | |
| `test_rollup_status_counts_merged_children_as_done:777` | reshaped | `L::test_rollup_status[every child merged is done]`, `L::test_rollup_status[merged and done are done]`, `L::test_rollup_status[finished in any case is done]`, `L::test_rollup_status[merged beside todo is in progress]` | |
| `test_rollup_status_ignores_out_of_play_children:785` | reshaped | `L::test_rollup_status[a canceled child is ignored beside done]` and the fourteen rows after it, five per `canceled`, `archived`, `CANCELED` | |
| `test_rollup_status_writes_nothing_when_every_child_is_out_of_play:794` | reshaped | `L::test_rollup_status[every child canceled: nothing to write]`, `L::test_rollup_status[every child archived: nothing to write]` | |
| `test_set_status_never_overwrites_a_terminal_card:846` | reshaped | `S::test_set_status_rolls_up[a merged card is not written but its ancestors are rolled]`, `S::test_set_status_rolls_up[a canceled card is not written and its ancestors stay]`, `S::test_set_status_rolls_up[an archived card is not written and its ancestors stay]`, `S::test_set_status_rolls_up[a MERGED card is not written but its ancestors are rolled]` | over `FakeBoardPort` in place of `_Board`; the ancestors' statuses are asserted too |
| `test_rollup_never_overwrites_a_terminal_parent:855` | reshaped | `S::test_set_status_rolls_up[a merged parent is never written]`, `S::test_set_status_rolls_up[a canceled parent is never written]`, `S::test_set_status_rolls_up[an archived parent is never written]` | |
| `test_rollup_skips_canceled_siblings_and_treats_merged_as_done:864` | reshaped | `S::test_set_status_rolls_up[canceled and archived siblings are skipped and merged counts as done]` | |

## Added

| verdict | `unlit` test | note |
|---|---|---|
| added | `L::test_the_status_sets_and_the_depth_cap` | the constants |
| added | `L::test_is_human_terminal` | the predicate, `None` and mixed case included |
| added | `L::test_rollup_status[an upper-case TODO is not unstarted: in progress]` | carried as it is: only an exact `todo` is unstarted |
| added | `S::test_set_status_rolls_up[a Canceled parent is never written]` | a person's status in mixed case |
| added | `S::test_set_status_rolls_up[a parent whose children are all out of play is not written and the walk goes on]` | |
| added | `S::test_the_lock_is_taken_for_the_repo_dir_given` | |
````

- [ ] **Step 2: Write `test_fake_board.md`**

Create `docs/project/engine-test-map/test_fake_board.md` with exactly this content:

````markdown
# Test map: `am` `tests/test_fake_board.py`

Source: `am` at `74cc2a0`, `tests/test_fake_board.py` (33 test functions). Card `6cd37fc7`.

`am`'s `FakeBoard` sat under the real `board.py` in place of the `brd` command: it answered an argv with a
`CompletedProcess` holding `brd`'s JSON envelope. `FakeBoardPort` (`tests/fakes/fake_board_port.py`) stands in for
`BoardPort` itself and answers the records `Card`, `CardNode` and `BoardComment`: it has no argv, no envelope and no
payload keys, and the tests of those are `left`.

## Findings

1. The fake is checked against the board contract (`docs/project/board-contract.md`, section 6), not against the
   board adapter: whether the adapter over the `board` module answers as the fake does (the messages, the error types,
   the order, the derived `blocked`) is proved by the adapter's tests against the real board module. Closed by card
   `3f7d3404`.

## Tests

Abbreviations: `P` is `tests/modules/workflow/application/ports/test_board.py`; `D` is
`tests/modules/workflow/domain/test_board.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_the_fixture_installs_the_fake_as_board_run_brd:17` | left | | the fake is handed to the code that uses it, never installed under a command |
| `test_fake_board_answers_a_real_completed_process:21` | left | | no argv and no `CompletedProcess`: the fake answers records |
| `test_show_through_fake_board_returns_the_seeded_card:35` | reshaped | `P::test_the_fake[show returns the seeded card]` | the whole `Card` is compared |
| `test_show_answers_brds_card_detail_shape:55` | left | | `brd`'s card-detail payload keys; the record is `Card`, proved by `D::test_a_card_with_only_its_id_title_and_status_takes_the_defaults` |
| `test_tree_through_fake_board_nests_children_in_creation_order:83` | reshaped | `P::test_the_fake[tree nests children in creation order]` | |
| `test_tree_nodes_carry_brds_node_keys_and_no_parent_id:98` | reshaped | `P::test_the_fake[a tree node carries no parent id]`, `D::test_a_node_ignores_a_parent_id_and_validates_its_children` | the node's keys are the record's |
| `test_roots_through_fake_board_lists_every_top_level_card:111` | reshaped | `P::test_the_fake[roots lists every top-level card with its children]` | |
| `test_roots_of_an_empty_fake_board_is_an_empty_list:123` | reshaped | `P::test_the_fake[roots of an empty board is empty]` | |
| `test_children_are_ordered_by_created_at_not_insertion:127` | reshaped | `P::test_the_fake[children are ordered by created_at, not insertion]` | |
| `test_blocked_status_is_derived_like_brd:141` | reshaped | `P::test_the_fake[a card behind an unfinished blocker reads blocked]`, `P::test_the_fake[a card under a blocked parent reads blocked]`, `P::test_the_fake[a card behind a finished blocker reads todo]`, `P::test_the_fake[show keeps the blocked_by ids]`, `P::test_the_fake[the tree shows the derived status]` | |
| `test_show_of_an_unknown_card_raises_brds_card_not_found:156` | reshaped | `P::test_the_fake_refuses[show of an unknown card]` | no `exit_code` and no `argv` |
| `test_tree_of_an_unknown_card_raises_brds_card_not_found:165` | reshaped | `P::test_the_fake_refuses[tree of an unknown card]` | |
| `test_an_unrecognised_argv_fails_loudly:186` | left | | no argv: the fake is called through the port's methods |
| `test_seeding_under_an_unknown_parent_fails_loudly:191` | reshaped | `P::test_seeding_refuses[a card under an unknown parent]` | |
| `test_seeding_a_description_with_a_link_fails_loudly:196` | left | | the records carry no refs, so a seeded link cannot be misread |
| `test_set_status_is_recorded_and_visible_to_a_later_show:202` | reshaped | `P::test_the_fake_records_writes[set_status is recorded and seen by a later show]` | |
| `test_set_status_answers_brds_card_detail_and_moves_updated_at:213` | reshaped | `P::test_the_fake_records_writes[set_status answers the card as it is after the write]` | the contract's record has no `updated_at`, so nothing moves; `created_at` is kept |
| `test_set_status_twice_succeeds_and_records_both:229` | reshaped | `P::test_the_fake_records_writes[set_status to the same value twice succeeds twice and is recorded twice]` | |
| `test_comment_add_is_recorded_and_listed_oldest_first:240` | reshaped | `P::test_comment_add_returns_a_new_id_and_lists_after_seeded_comments` | the default author is `unlit` |
| `test_comment_add_answers_brds_comment_object:258` | reshaped | `P::test_comment_add_returns_a_new_id_and_lists_after_seeded_comments` | the port answers the new id, a `str`; `brd`'s comment object is not in the contract |
| `test_writes_are_recorded_in_call_order_across_kinds:268` | reshaped | `P::test_writes_are_kept_in_call_order_across_kinds` | |
| `test_a_comment_added_after_seeded_comments_lists_last:283` | reshaped | `P::test_comment_add_returns_a_new_id_and_lists_after_seeded_comments` | the seeded comment is dated after the fake's clock |
| `test_a_comment_body_reaches_the_fake_byte_for_byte:295` | reshaped | `P::test_a_comment_body_reaches_the_fake_byte_for_byte` | |
| `test_comment_list_of_a_card_with_no_comments_is_empty:304` | reshaped | `P::test_the_fake[comment_list of a card with no comments is empty]` | |
| `test_an_unknown_card_raises_board_error_with_brds_error_type:324` | reshaped | `P::test_the_fake_refuses[set_status of an unknown card]`, `P::test_the_fake_refuses[comment_add on an unknown card]`, `P::test_the_fake_refuses[comment_list of an unknown card]` | no `exit_code` |
| `test_an_empty_comment_body_is_rejected_and_not_recorded:336` | reshaped | `P::test_the_fake_refuses[an empty comment body]`, `P::test_the_fake_refuses[a whitespace-only comment body]`, `P::test_a_refused_write_changes_nothing` | |
| `test_set_status_blocked_is_refused_like_brd:349` | reshaped | `P::test_the_fake_refuses[set_status to blocked]`, `P::test_a_refused_write_changes_nothing` | the whole message is asserted |
| `test_a_comment_body_with_a_link_is_recorded_without_indexing:361` | reshaped | `P::test_a_comment_body_reaches_the_fake_byte_for_byte` | the body carries a `[[link]]` |
| `test_a_write_argv_board_py_never_builds_fails_loudly:387` | left | | no argv |
| `test_seeding_a_stored_blocked_status_fails_loudly:392` | reshaped | `P::test_seeding_refuses[a stored blocked status]` | |
| `test_seeding_a_duplicate_card_id_fails_loudly:399` | reshaped | `P::test_seeding_refuses[a duplicate card id]` | the first card is kept |
| `test_seeding_an_invalid_comment_fails_loudly:415` | reshaped | `P::test_seeding_refuses[a comment on an unknown card]`, `P::test_seeding_refuses[a blank comment body]` | its `link` row is left, as `:196` |
| `test_a_parent_blocked_by_its_own_child_resolves_like_brd:422` | reshaped | `P::test_the_fake[a parent blocked by its own child reads blocked]`, `P::test_the_fake[a child under a parent blocked by it reads blocked]` | seeded with `FakeBoardPort.block` |

## Added

| verdict | `unlit` test | note |
|---|---|---|
| added | `P::test_the_fake[a blocker not on the board is ignored]` | |
| added | `P::test_the_fake[a stored status other than todo is kept behind an unfinished blocker]` | |
| added | `P::test_the_fake_refuses[show of an empty card id]` | the message ends in `id ` |
| added | `P::test_the_fake_refuses[set_status of an unknown card to blocked is refused for the card first]` | |
| added | `P::test_the_fake_refuses[comment_add of an empty body on an unknown card is refused for the card first]` | |
| added | `P::test_the_fake_records_writes[set_status stores any status but blocked]` | |
| added | `P::test_the_fake_records_writes[set_status to todo behind an unfinished blocker answers blocked]` | |
| added | `P::test_the_default_comment_author_is_unlit` | |
| added | `P::test_seeding_is_not_recorded` | |
| added | `P::test_the_write_lock_is_reentrant_and_entered_once` | |
| added | `P::test_the_write_lock_is_free_after_an_error_inside_it` | |
| added | `P::test_the_write_lock_records_each_repo_dir` | |
| added | `P::test_a_lock_error_raises_on_entry_and_holds_nothing` | |
| added | `P::test_calls_say_whether_the_calling_thread_held_the_lock` | |
````

- [ ] **Step 3: Write `steps_seam_rollup.md`**

Create `docs/project/engine-test-map/steps_seam_rollup.md` with exactly this content:

````markdown
# Seam map: the `rollup` cases of the steps recording

Source: card `6cd37fc7`; the steps' seam recording, `tests/scenario/recordings/seams/steps.json`, made by `am` at
`74cc2a0` (format 1, seam `steps`). This page has no `am` test rows: one row per `rollup` case, in the recording's
order.

The 13 cases whose `do` list holds only `stored_status` and `rollup_status` calls are replayed against the pure rule:
each call with its recorded `args` (`{"$iter": [...]}` handed over as an iterator), each answer the recorded one. The
24 cases that open a board are replayed against `RollupService` over a fresh `FakeBoardPort`, their `do` list in order:
`board` opens the board (`repo_dir` is `tmp_path / <case id> / "b"`, only passed through); `card` seeds a card under
its named parent and blockers; `brd update --status` sets a status before the call; `call` runs `set_status` and keeps
its outcome, going on after an error; `holding` runs its inner list inside the board's write lock on the same thread.
Every outcome equals the recorded one with `<card:X>` as the id of the card named `X`. A raised case compares the
type, `attributes.message` and `attributes.error_type`, and `str(error)` equals `attributes.message` (the deviation
`BoardError` carries no `argv` and no `exit_code`, see [engine-deviations.md](../engine-deviations.md)); `argv` and
`exit_code` are not compared. `observed.board` compares each named card's status as `show` answers it, `blocked`
derived; `observed.locks_free` holds when the fake's lock is free after the list; `observed.finished` holds one `true`
per `holding` block that completed.

## Findings

1. The recorded lock was a real `flock` taken by `brd`'s caller; the replay runs against the fake's in-process lock.
   It proves the walk holds the board's lock once, makes every call under it and releases it, not that another
   process is kept out. Closed by card `3f7d3404`.

## Tests

Abbreviations: `L` is `tests/modules/workflow/application/logic/test_rollup_replay.py`; `S` is
`tests/modules/workflow/application/services/test_rollup_replay.py`.

`S::test_every_recorded_case_is_replayed` fails the gate when the recording's cases change: 37 `rollup` cases, 37
unique ids, 13 pure and 24 with a board.

| case | verdict | `unlit` test | note |
|---|---|---|---|
| `rollup.set_status_really_changes_the_card_on_the_board` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.set_status_really_changes_the_card_on_the_board]` | |
| `rollup.a_second_identical_call_is_a_harmless_no_op` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.a_second_identical_call_is_a_harmless_no_op]` | |
| `rollup.a_later_call_with_a_different_status_overwrites` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.a_later_call_with_a_different_status_overwrites]` | |
| `rollup.a_nonexistent_card_raises_board_error` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.a_nonexistent_card_raises_board_error]` | deviation: `str(error)` is the bare message |
| `rollup.an_empty_card_id_raises_board_error` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.an_empty_card_id_raises_board_error]` | deviation: `str(error)` is the bare message |
| `rollup.the_first_subtask_going_in_progress_starts_story_and_milestone` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.the_first_subtask_going_in_progress_starts_story_and_milestone]` | |
| `rollup.the_last_subtask_going_done_marks_story_and_milestone_done` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.the_last_subtask_going_done_marks_story_and_milestone_done]` | |
| `rollup.a_stale_grandparent_is_repaired_past_a_correct_parent` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.a_stale_grandparent_is_repaired_past_a_correct_parent]` | |
| `rollup.a_card_with_no_parent_rolls_nothing_up` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.a_card_with_no_parent_rolls_nothing_up]` | |
| `rollup.a_blocked_sibling_counts_as_todo_when_rolling_up` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.a_blocked_sibling_counts_as_todo_when_rolling_up]` | |
| `rollup.a_parent_reported_blocked_is_not_rewritten_to_todo` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.a_parent_reported_blocked_is_not_rewritten_to_todo]` | |
| `rollup.the_walk_is_capped_at_sixteen_ancestors` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.the_walk_is_capped_at_sixteen_ancestors]` | deviation: the depth error carries no `argv` |
| `rollup.the_whole_rollup_walk_runs_under_the_board_lock` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.the_whole_rollup_walk_runs_under_the_board_lock]` | against the fake's in-process lock (Finding 1) |
| `rollup.the_card_write_and_whole_walk_are_one_critical_section` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.the_card_write_and_whole_walk_are_one_critical_section]` | against the fake's in-process lock (Finding 1) |
| `rollup.a_failed_rollup_releases_the_board_lock` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.a_failed_rollup_releases_the_board_lock]` | against the fake's in-process lock (Finding 1); deviation: both errors' `str` is the bare message |
| `rollup.rollup_reenters_a_board_lock_its_own_thread_already_holds` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.rollup_reenters_a_board_lock_its_own_thread_already_holds]` | against the fake's in-process lock (Finding 1) |
| `rollup.a_nested_rollup_walk_runs_every_brd_call_under_one_flock` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.a_nested_rollup_walk_runs_every_brd_call_under_one_flock]` | against the fake's in-process lock (Finding 1) |
| `rollup.stored_status_flattens_blocked_to_todo` | replayed | `L::test_each_pure_rollup_call_answers_what_am_recorded[rollup.stored_status_flattens_blocked_to_todo]` | |
| `rollup.rollup_status_is_none_without_children` | replayed | `L::test_each_pure_rollup_call_answers_what_am_recorded[rollup.rollup_status_is_none_without_children]` | |
| `rollup.rollup_status_is_todo_when_every_child_is_todo` | replayed | `L::test_each_pure_rollup_call_answers_what_am_recorded[rollup.rollup_status_is_todo_when_every_child_is_todo]` | |
| `rollup.rollup_status_counts_blocked_children_as_todo` | replayed | `L::test_each_pure_rollup_call_answers_what_am_recorded[rollup.rollup_status_counts_blocked_children_as_todo]` | |
| `rollup.rollup_status_is_done_when_every_child_is_done` | replayed | `L::test_each_pure_rollup_call_answers_what_am_recorded[rollup.rollup_status_is_done_when_every_child_is_done]` | |
| `rollup.rollup_status_is_in_progress_by_progress_not_least_advanced` | replayed | `L::test_each_pure_rollup_call_answers_what_am_recorded[rollup.rollup_status_is_in_progress_by_progress_not_least_advanced]` | |
| `rollup.rollup_status_accepts_a_generator` | replayed | `L::test_each_pure_rollup_call_answers_what_am_recorded[rollup.rollup_status_accepts_a_generator]` | `{"$iter": [...]}` is handed over as an iterator |
| `rollup.rollup_status_counts_merged_children_as_done` | replayed | `L::test_each_pure_rollup_call_answers_what_am_recorded[rollup.rollup_status_counts_merged_children_as_done]` | |
| `rollup.rollup_status_ignores_out_of_play_children_canceled` | replayed | `L::test_each_pure_rollup_call_answers_what_am_recorded[rollup.rollup_status_ignores_out_of_play_children_canceled]` | |
| `rollup.rollup_status_ignores_out_of_play_children_archived` | replayed | `L::test_each_pure_rollup_call_answers_what_am_recorded[rollup.rollup_status_ignores_out_of_play_children_archived]` | |
| `rollup.rollup_status_ignores_out_of_play_children_CANCELED` | replayed | `L::test_each_pure_rollup_call_answers_what_am_recorded[rollup.rollup_status_ignores_out_of_play_children_CANCELED]` | |
| `rollup.rollup_status_writes_nothing_when_every_child_is_out_of_play_canceled` | replayed | `L::test_each_pure_rollup_call_answers_what_am_recorded[rollup.rollup_status_writes_nothing_when_every_child_is_out_of_play_canceled]` | |
| `rollup.rollup_status_writes_nothing_when_every_child_is_out_of_play_archived` | replayed | `L::test_each_pure_rollup_call_answers_what_am_recorded[rollup.rollup_status_writes_nothing_when_every_child_is_out_of_play_archived]` | |
| `rollup.set_status_never_overwrites_a_terminal_card_merged` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.set_status_never_overwrites_a_terminal_card_merged]` | |
| `rollup.set_status_never_overwrites_a_terminal_card_canceled` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.set_status_never_overwrites_a_terminal_card_canceled]` | |
| `rollup.set_status_never_overwrites_a_terminal_card_archived` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.set_status_never_overwrites_a_terminal_card_archived]` | |
| `rollup.rollup_never_overwrites_a_terminal_parent_merged` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.rollup_never_overwrites_a_terminal_parent_merged]` | |
| `rollup.rollup_never_overwrites_a_terminal_parent_canceled` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.rollup_never_overwrites_a_terminal_parent_canceled]` | |
| `rollup.rollup_never_overwrites_a_terminal_parent_archived` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.rollup_never_overwrites_a_terminal_parent_archived]` | |
| `rollup.rollup_skips_canceled_siblings_and_treats_merged_as_done` | replayed | `S::test_each_rollup_case_answers_what_am_recorded[rollup.rollup_skips_canceled_siblings_and_treats_merged_as_done]` | |
````

- [ ] **Step 4: Check the row counts and the case order**

Run:

```bash
for f in test_rollup test_fake_board; do
  printf '%s ' "$f"; grep -c '^| `test_' docs/project/engine-test-map/$f.md
done
printf 'steps_seam_rollup '; grep -c '^| `rollup\.' docs/project/engine-test-map/steps_seam_rollup.md
python3 - <<'EOF'
import json, re
cases = [c["id"] for c in json.load(open("tests/scenario/recordings/seams/steps.json"))["cases"] if c["call"] == "rollup"]
rows = re.findall(r"^\| `(rollup\.[^`]+)` \|", open("docs/project/engine-test-map/steps_seam_rollup.md").read(), re.M)
print(rows == cases, len(rows))
EOF
```

Expected: `test_rollup 35`, `test_fake_board 33`, `steps_seam_rollup 37`, then `True 37`.

- [ ] **Step 5: Write the deviation**

Find the commit that changed `BoardError`: `git log -1 --format=%h -- unlit/modules/workflow/domain/errors.py` (the
Task 1 commit). Append to the end of `docs/project/engine-deviations.md` (one blank line before the heading), with
`<hash>` replaced by that short hash:

```markdown

## `BoardError` carries no `argv` and no `exit_code`

- **`am`.** `BoardError(message, *, argv, exit_code=None, error_type=None)`; `str(error)` is
  `"<message> (argv=[...], exit_code=...)"`, and the rollup's depth guard sets `argv` to `brd show <current>`.
- **`unlit`.** `BoardError(message, *, error_type=None)` (`unlit/modules/workflow/domain/errors.py`); `str(error)` is
  the bare message, and the depth guard carries no argv. An in-process board has no command line and no exit code.
- **Differs from.** The cases `rollup.a_nonexistent_card_raises_board_error`, `rollup.an_empty_card_id_raises_board_error`,
  `rollup.a_failed_rollup_releases_the_board_lock` and `rollup.the_walk_is_capped_at_sixteen_ancestors` of the steps
  seam recording (`tests/scenario/recordings/seams/steps.json`). The `unlit` pins are
  `tests/modules/workflow/domain/test_errors.py::test_a_board_error_carries_its_message_and_error_type_and_no_command_line`
  and `tests/modules/workflow/application/services/test_rollup_replay.py::test_each_rollup_case_answers_what_am_recorded`.
- **Commit.** `<hash>`.
- **Milestone 5.** A recorded `BoardError` message ends without ` (argv=..., exit_code=...)`.
```

- [ ] **Step 6: Run the map guards**

Run: `uv run pytest tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py -q`
Expected: all pass. If a row is reported, the test name in the row and the test function differ: fix the row, never
the guard.

- [ ] **Step 7: Check that nothing frozen changed**

Run:

```bash
git diff --stat "$(git merge-base HEAD main)" -- tests/scenario unlit/modules/workflow/application/controller.py \
  unlit/modules/workflow/contract docs/project/engine-test-map/README.md
git -C /home/mtts/Code/agent-manager-pin status --short
for p in unlit/modules/workflow/domain/board.py unlit/modules/workflow/application/ports/board.py \
  unlit/modules/workflow/application/logic/rollup.py unlit/modules/workflow/application/services/rollup.py \
  tests/fakes/fake_board_port.py tests/modules/workflow/steps_recording.py; do uv run xarch where "$p" | sed -n 2p; done
```

Expected: both `git` commands print nothing; the `xarch where` lines name domain, ports, logic, services, a fake and
support, as in the file table.

- [ ] **Step 8: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 9: Commit**

```bash
git add docs/project/engine-test-map/test_rollup.md docs/project/engine-test-map/test_fake_board.md \
  docs/project/engine-test-map/steps_seam_rollup.md docs/project/engine-deviations.md
git commit -F - <<'EOF'
docs(workflow): map the rollup and fake-board tests and the rollup seam cases

BoardError without argv and exit_code is recorded as a deviation.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
```

---

## Self-review against the spec

- §1.1 records and `BoardError`: Task 1. §1.2 `BoardPort`: Task 3. §1.3 `FakeBoardPort` and its contract tests: Task 3.
  §1.4 the rule: Task 2; the service: Task 4. §1.5 the 37 cases: Task 2 (13) and Task 5 (24 and the gate). §1.6 maps and
  deviation: Task 6.
- §4 every file: the file table; `tests/modules/workflow/application/services/__init__.py` in Task 4;
  `steps_recording.py` reuse rule in Task 2, Step 5.
- §5.1 fields, defaults, `extra="ignore"`, nested validation: Task 1 Steps 1 and 4. §5.2: Task 1 Steps 2 and 5.
- §5.3 the seven methods, keyword-only `repo_dir`, return annotations, docstring facts: Task 3 Step 3.
- §5.4 seeding refusals and their texts, the clock, the six operations' errors in the stated order (unknown before
  `blocked`, unknown before blank body), `writes`, resolved status with cycle cut, `writes`, `lock_entries`,
  `lock_dirs`, `lock_held`, `calls`, `lock_error`: Task 3 Steps 1 and 4.
- §5.5 constants, predicate, `stored_status`, `rollup_status` with any iterable: Task 2.
- §5.6 one lock for the whole call, the terminal card rule, the walk to the root, the depth guard with `error_type`
  `None`, the returned board statuses, errors propagate with writes kept, lock error before any call: Task 4.
- §6.1 to §6.6 every listed row is in Tasks 1 to 5; §6.5's lock rows are standalone tests (their bodies differ).
- §7 deviation: Task 6 Step 5. §8 maps with 35, 33, 37 rows: Task 6 Steps 1 to 4. §9: the Review Focus section.
- §10: Task 6 Steps 7 and 8.
- The card `03.4.3.3` named in the spec's §8 closings is written as its board id, `3f7d3404`, because
  `tests/architecture/test_findings_name_their_closing.py` accepts only an eight-hex card id.
- Known transient: after Task 3 alone, `xarch check --strict` reports `dead-code` for `BoardPort`; Task 4 closes it.

## The spec

### 03.4.3.1 workflow: `BoardPort`, the board records, the in-memory fake and the rollup step

Card `6cd37fc7`, story S3 (the board) of phase 03 milestone 4.

Parent designs, read first:

- `docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md` (the **milestone design**), sections 3 to
  7 (l. 50-136) bind this card; section 4 (l. 80-94) is its subject; section 8 (l. 148, l. 154-155) places it.
- `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (the **phase design**), sections 5 to 7
  (l. 95-205).
- `docs/project/board-contract.md` (the **board contract**), all of it: it is the source of the port and of the fake.
- `CLAUDE.md`, `AGENTS.md`, `docs/project/testing.md`, `docs/project/engine-test-map/README.md`.

The `am` source is the pinned checkout `/home/mtts/Code/agent-manager-pin` (commit `74cc2a0`): read it, never edit it,
never import it.

### 1. What this card delivers

1. The board records `Card`, `CardNode`, `BoardComment` and the error `BoardError` of the `workflow` module.
2. `BoardPort`: the six operations and the write lock of the board contract, as a Protocol.
3. `FakeBoardPort` in `tests/fakes/`: an in-memory board that implements the board contract's section 6, with its own
   contract tests (the reshaped `am` `tests/test_fake_board.py`).
4. The rollup rule (`stored_status`, `rollup_status`, the human-terminal predicate, the depth cap) as pure logic, and
   the rollup step (`set_status`: write a card's status and roll it up its ancestors) as a service over `BoardPort`,
   with the reshaped `am` `tests/steps/test_rollup.py`.
5. The replay of the 37 `rollup` cases of `tests/scenario/recordings/seams/steps.json`.
6. Three test-map files (`test_rollup.md`, `test_fake_board.md`, `steps_seam_rollup.md`) and one deviation section.

Why the port lands here: its first user is the rollup step (milestone design §4, l. 84-85; §3, l. 74-75: a port lands
in the card whose code first uses it).

### 2. Out of scope (belongs to sibling or later cards)

- **The harness project lock** (milestone design §5, l. 108-109): a contract command of `harness` that holds a
  `ProcessLock`, and the `workflow` lock port over it. Card 03.4.3.2. This card adds no lock port; the board's write
  lock is reached only through `BoardPort.write_lock`.
- **The board adapter** over the `board` module's controller, the real lock keyed by the resolved `repo_dir`, and
  `am`'s `tests/test_board.py` (70 tests) with its map `test_board.md`. Card 03.4.3.3.
- **The controller use case** "write a card's status and roll it up" and its `contract/` command and result: they land
  with S3's last card (milestone design §8, l. 154-155). `unlit/modules/workflow/application/controller.py` and
  `unlit/modules/workflow/contract/__init__.py` stay untouched; no bootstrap wiring, nothing in `cli/`.
- **`runs`' own board port** (milestone 5; milestone design §4, l. 90-91). The fake is written so that it can serve it
  later, nothing more.
- Milestone 4's section of `docs/project/engine-test-map/README.md` (story S7). Do not edit the README.
- `comments.py`, the outbox flush (milestone 5).

### 3. Inherited constraints

- Placement follows the profile: run `uv run xarch where <path>` before creating any file (milestone design §3,
  l. 52-53). The placements below were checked with it.
- Other modules are reached only through their `contract/` (milestone design §3, l. 64-65; phase design §6,
  l. 135-136). `workflow` may not import `runs` or `harness` code, so the status sets `runs` keeps in
  `unlit/modules/runs/application/logic/card_status.py` are not imported: the rollup rule holds its own.
- `pygents` is not used in this card (only `workflow/adapters/` may import it; this card adds no adapter).
- `BoardError` drops `argv` and `exit_code` (milestone design §4, l. 92-94; §9 item 4, l. 163; board contract §4,
  l. 91).
- The engine speaks as `unlit` (phase design §5, l. 112-116): the comment author default is `"unlit"`, not `"am"`.
- Code is brought over as it is; a move may reshape layout, never behaviour, except an obvious defect, which is fixed
  and recorded in `docs/project/engine-deviations.md` (milestone design §6, l. 123-124; `CLAUDE.md`).
- Tests come over reshaped (phase design §7, l. 177-181; milestone design §7, l. 126-131): each in the tier its folder
  gives it, no private names, nothing skipped or `xfail`, no wall clock.
- The seam replay lives in this module's tests, never under `tests/scenario/`; one map file per step (milestone design
  §7, l. 133-136).
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only (no history, no `am`, no `brd`).
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green.

### 4. Files

| File | Part (from `xarch where`) | Responsibility |
|---|---|---|
| `unlit/modules/workflow/domain/board.py` (new) | domain, pydantic allowed | `Card`, `CardNode`, `BoardComment` |
| `unlit/modules/workflow/domain/errors.py` (modify) | domain | add `BoardError` |
| `unlit/modules/workflow/application/ports/board.py` (new) | ports | `BoardPort` Protocol |
| `unlit/modules/workflow/application/logic/rollup.py` (new) | logic | the pure rollup rule |
| `unlit/modules/workflow/application/services/rollup.py` (new) | services (`__init__.py` already exists) | `RollupService` |
| `tests/fakes/fake_board_port.py` (new) | fake | `FakeBoardPort` |
| `tests/modules/workflow/domain/test_board.py` (new) | unit | the records |
| `tests/modules/workflow/domain/test_errors.py` (modify) | unit | `BoardError` |
| `tests/modules/workflow/application/ports/test_board.py` (new) | integration | the fake's contract |
| `tests/modules/workflow/application/logic/test_rollup.py` (new) | unit | the pure rule |
| `tests/modules/workflow/application/logic/test_rollup_replay.py` (new) | unit | the 13 pure seam cases |
| `tests/modules/workflow/application/services/__init__.py` (new, empty) | | test package |
| `tests/modules/workflow/application/services/test_rollup.py` (new) | integration | the service over the fake |
| `tests/modules/workflow/application/services/test_rollup_replay.py` (new) | integration | the 24 board seam cases and the gate test |
| `tests/modules/workflow/steps_recording.py` (new) | support | reads `steps.json` |
| `docs/project/engine-test-map/test_rollup.md` (new) | | map |
| `docs/project/engine-test-map/test_fake_board.md` (new) | | map |
| `docs/project/engine-test-map/steps_seam_rollup.md` (new) | | seam map |
| `docs/project/engine-deviations.md` (modify) | | one section |

No `card_status.py` in `workflow`: the status sets the rollup needs live in `logic/rollup.py` (one file per rule; a
second file would need its own unit test file to satisfy the dead-code guard, for nothing).

`steps_recording.py` is shared with the other step cards of this milestone (S1, S2), which may run in parallel. If the
file already exists when this card is implemented, reuse it and add only what is missing; do not fork a second loader.

### 5. Behaviour

#### 5.1 The records (`domain/board.py`)

Pydantic models with `ConfigDict(extra="ignore")` (board contract §2, l. 13: unknown fields are ignored). Field for
field as the board contract §2 and `am` `models.py:270-310`:

- `Card`: `id: str` (min length 1), `title: str`, `status: str` (min length 1), `parent_id: str | None = None`,
  `description: str | None = None`, `blocked_by: list[str]` (default empty), `created_at: str | None = None`.
- `CardNode`: the same fields minus `parent_id`, plus `children: list[CardNode]` (default empty). A `parent_id` given
  to it is ignored, never kept.
- `BoardComment`: `id: str`, `body: str`, `author: str`, nothing else (a `created_at` or `entity_id` given is
  dropped).

Observable: an empty `id` or `status` raises `pydantic.ValidationError`; an unknown key is dropped; defaults are as
listed; a nested node validates its children.

#### 5.2 `BoardError` (`domain/errors.py`)

`BoardError(message: str, *, error_type: str | None = None)`, a `RuntimeError`. Attributes `message` and
`error_type`. `str(error)` is exactly `message`. No `argv`, no `exit_code` (the deviation of §7).

A lock timeout is not a `BoardError` (board contract §4, l. 93): nothing in this card converts one.

#### 5.3 `BoardPort` (`application/ports/board.py`)

A Protocol, the board contract's six operations and write lock. Every operation takes a keyword-only
`repo_dir: Path | None = None`, the directory whose board is meant (board contract §3, l. 48); the `board` module's
commands take a `cwd`, so the later adapter needs it per call. Every method has a return annotation.

| Method | Returns | Raises |
|---|---|---|
| `show(card_id: str, *, repo_dir=None)` | `Card` | `BoardError` |
| `tree(card_id: str, *, repo_dir=None)` | `CardNode`: the card with its descendants | `BoardError` |
| `roots(*, repo_dir=None)` | `list[CardNode]`, one per top-level card; `[]` for an empty board | `BoardError` |
| `set_status(card_id: str, status: str, *, repo_dir=None)` | `Card` as it is after the write | `BoardError` |
| `comment_add(card_id: str, body: str, *, author: str = "unlit", repo_dir=None)` | the new comment's id, `str` | `BoardError` |
| `comment_list(card_id: str, *, repo_dir=None)` | `list[BoardComment]`, oldest first | `BoardError` |
| `write_lock(repo_dir: Path \| None)` | `contextlib.AbstractContextManager[None]`: reentrant, held with `with` | whatever the lock raises when it cannot be taken; never turned into a `BoardError` |

Docstrings state the contract facts of board contract §3 and §5: `set_status` is safe to repeat; `comment_add` is not
(a second call adds a second comment); `show` does not cache; reads take no lock.

#### 5.4 `FakeBoardPort` (`tests/fakes/fake_board_port.py`)

The class must be named `FakeBoardPort` (the `stand-ins` guard), define every port method, and be named by a test. It
implements board contract §6 (l. 105-119) at the interface level. One fake is one board: `repo_dir` selects nothing.

Seeding (not recorded as writes; refusals raise `AssertionError` with the quoted text in the message, and change
nothing):

- `add_card(title, *, parent_id=None, card_id=None, status="todo", description=None, blocked_by=(), created_at=None)
  -> str`: returns the id (a fresh `uuid4` string unless `card_id` is given). Refuses an unknown parent (`unknown
  parent`), a stored `blocked` (`'blocked' is derived`), a duplicate id (`duplicate card id`).
- `block(card_id, by)`: appends `by` to the card's `blocked_by` after seeding (to build a parent blocked by its own
  child).
- `add_comment(card_id, body, *, author="unlit", comment_id=None, created_at=None) -> str`: refuses an unknown card
  (`unknown card`) and a blank body (`no empty body`).

Clock: an in-memory clock that starts at `2026-01-01T00:00:00+00:00` and steps one microsecond per stamp, kept past
every seeded `created_at`, so later cards and comments sort last. Never the wall clock.

The six operations:

- `show` answers the card with its **resolved** status. Unknown id (the empty string included): `BoardError("no card,
  issue, or document with id <id>", error_type="CardNotFoundError")`.
- `tree` answers the card's node with its children nested, children oldest `created_at` first (a stable sort keeps
  insertion order on ties), every status resolved. Unknown id: `BoardError("no card with id <id>",
  error_type="CardNotFoundError")`.
- `roots` answers every card without a parent as a node, same order; `[]` for an empty board.
- `set_status`: unknown id → `BoardError("no card with id <id>", error_type="CardNotFoundError")`; then `blocked` →
  `BoardError("status cannot be set to 'blocked' directly; it is derived", error_type="InvalidStatusError")`. Otherwise
  stores the value (any string), appends `("set_status", card_id, status)` to `writes`, and answers the card as `show`
  would. The same value twice is two successes and two `writes` entries.
- `comment_add`: unknown id → `BoardError("no entity with id <id>", error_type="EntityNotFoundError")`; then a body that
  is empty or only whitespace → `BoardError("comment body is empty", error_type="EmptyCommentError")`. Otherwise stores
  the body byte for byte, appends `("comment_add", card_id, body, author)` to `writes`, returns the new id. Not
  deduplicated.
- `comment_list`: unknown id → the `EntityNotFoundError` above; otherwise that card's comments, oldest first, every
  author, `[]` when none.

A refused write is not in `writes` and changes nothing.

Resolved status (board contract §2, l. 14-15, §6 l. 117; `am` `tests/conftest.py:738-754`): a card whose stored status
is not `todo` keeps it. A stored `todo` reads `blocked` when a blocker on the board resolves to anything but `done`, or
when its parent resolves to `blocked`; a blocker id not on the board is ignored; a cycle is cut as `todo` (so a parent
blocked by its own child reads `blocked`, and so does the child).

The write lock: `write_lock(repo_dir)` returns a context manager over one `threading.RLock` held by the fake, so it is
reentrant on a thread and exclusive across threads. The fake exposes, for tests:

- `writes: list[tuple[str, ...]]`, as above;
- `lock_entries: int`: how many times the lock went from free to held;
- `lock_dirs: list[Path | None]`: the `repo_dir` of every `write_lock` call, in order;
- `lock_held: bool`: whether the lock is held now (depth above zero);
- `calls: list[tuple[str, bool]]`: every operation called, in order, as `(name, held)` where `held` says whether the
  calling thread held the write lock at that moment (`name` is one of the six operation names);
- `lock_error: BaseException | None` (default `None`): when set, entering the lock raises it and holds nothing.

#### 5.5 The rollup rule (`application/logic/rollup.py`)

Functions and constants only (the `holds` guard), carried from `am` `steps/rollup.py:46-92`:

- `MAX_ANCESTRY_DEPTH = 16`.
- `FINISHED_STATUSES = frozenset({"done", "merged"})`, `OUT_OF_PLAY_STATUSES = frozenset({"canceled", "archived"})`,
  `HUMAN_TERMINAL_STATUSES` = their union minus `done`.
- `is_human_terminal(status: str | None) -> bool`: the lower-cased status is `merged`, `canceled` or `archived`;
  `None` is `False`.
- `stored_status(status: str) -> str`: exactly `blocked` reads `todo`; any other value is returned as given.
- `rollup_status(children_statuses: Iterable[str]) -> str | None`: drop out-of-play children (case-insensitive), map
  the rest through `stored_status`; `None` when nothing is left; `todo` when every one equals `todo`; `done` when every
  one is finished (case-insensitive, `merged` counts); otherwise `in_progress`. Never returns `merged`, `canceled`,
  `archived`. Accepts any iterable, a generator included.

#### 5.6 The rollup step (`application/services/rollup.py`)

`RollupService(board: BoardPort)` with one method,
`set_status(self, card: str, status: str, repo_dir: Path | None = None) -> dict[str, object]`. The first parameter stays
named `card`: the engine binds arguments by name from the run context, whose key is `card` (`am` `steps/rollup.py:28-32`).
`repo_dir` is passed as given to every port call and to `write_lock`; the service resolves nothing.

The whole call runs inside one `with board.write_lock(repo_dir):`:

1. `board.show(card)`. If its status is human-terminal, it is not written and stands as the written card; otherwise
   `board.set_status(card, status)` and its answer is the written card.
2. Walk: `current` = the written card's id. Repeat: `parent_id = board.show(current).parent_id`; stop when it is empty;
   count one level, and when the count passes `MAX_ANCESTRY_DEPTH` raise `BoardError("exceeded maximum ancestry
   depth")` (`error_type` `None`); `node = board.tree(parent_id)`; `target = rollup_status(child.status for child in
   node.children)`; when `target` is not `None`, the node is not human-terminal and `stored_status(node.status) !=
   target`, `board.set_status(parent_id, target)` and append `{"card": answer.id, "status": answer.status}` to
   `rolled_up`; `current = parent_id`. The walk always continues to the root, past an unchanged parent.
3. Return `{"card": written.id, "status": written.status, "rolled_up": rolled_up}`: the statuses the board answered
   with (a card set to `todo` that resolves `blocked` reports `blocked`), `rolled_up` nearest ancestor first, `[]` when
   nothing above changed.

Errors: a `BoardError` from any call, the depth guard included, propagates; writes made before it stay. The lock is
released on every path. An error from entering the lock propagates before any board call. Nothing is cached: every
parent is read fresh.

### 6. Tests

Shapes follow `docs/project/testing.md` and the existing precedent of this module: a given/when/then
`pytest.mark.parametrize` table where cases share a shape (`tests/modules/workflow/application/ports/test_role_files.py`),
and a service tested directly over a fake while no controller use case exists
(`tests/modules/harness/application/services/test_probe_replay.py`). No test reaches a private name, no test waits on
the wall clock, nothing is skipped.

#### 6.1 `tests/modules/workflow/domain/test_board.py`, unit (records are domain values; nothing outside is touched)

- a card validates with only `id`, `title`, `status` and takes the listed defaults;
- an unknown key is ignored, on a card, a node and a comment;
- an empty `id`, an empty `status` raise `ValidationError` (table);
- a node ignores a `parent_id` and nests validated children;
- a comment keeps only `id`, `body`, `author`.

#### 6.2 `tests/modules/workflow/domain/test_errors.py`, unit (add to the existing file)

- `BoardError("m", error_type="T")`: `message`, `error_type`, `str` is `"m"`, is a `RuntimeError`, has no `argv` and no
  `exit_code` attribute; `error_type` defaults to `None`.

#### 6.3 `tests/modules/workflow/application/ports/test_board.py`, integration (a port's fake is tested in the ports folder; it may import `tests/fakes/`)

The reshaped `am` `tests/test_fake_board.py`. Each test types the fake as the port (`board: BoardPort =
FakeBoardPort()`). Tables:

- `test_the_fake` (given seeded cards, when an operation, then the answer): show returns the seeded card; tree nests
  children in creation order; children are ordered by `created_at`, not insertion; roots lists every top-level card;
  roots of an empty board is `[]`; derived `blocked` (unfinished blocker, blocked parent, blocker not on the board
  ignored, a stored non-`todo` kept); a parent blocked by its own child reads `blocked` and so does the child;
  comment_list of a card with no comments is `[]`.
- `test_the_fake_refuses` (then the `BoardError`'s `message` and `error_type`, and `writes` unchanged): unknown card on
  show, tree, set_status, comment_add, comment_list; `set_status` to `blocked`; empty and whitespace-only comment body.
- `test_the_fake_records_writes`: set_status is recorded and seen by a later show; set_status answers the card after
  the write; set_status twice succeeds and records both; comment_add is recorded, returns a `str` id and lists oldest
  first after seeded comments; writes across kinds are kept in call order; a body (with `[[link]]`, newlines, tabs)
  reaches the fake byte for byte; the default author is `unlit`.
- `test_seeding_refuses` (then `AssertionError` matching the quoted text, nothing stored): unknown parent, stored
  `blocked`, duplicate id, comment on an unknown card, blank comment body.
- `test_the_write_lock`: entered twice on one thread it is held with `lock_entries == 1`; free again after both exits;
  free after an exception inside the `with`; `lock_dirs` records each `repo_dir` given; `lock_error` raises on entry and
  leaves the lock free.

#### 6.4 `tests/modules/workflow/application/logic/test_rollup.py`, unit (pure functions, no port)

The 10 pure `am` tests as tables of `(statuses, expected)`: `stored_status` (blocked, todo, in_progress, done);
`rollup_status` none without children; all todo; blocked counts as todo; all done; in progress by progress; a
generator; merged counts as done (including `MERGED`, `Done`); out-of-play children ignored (`canceled`, `archived`,
`CANCELED`); nothing written when every child is out of play. Plus `is_human_terminal` for `merged`, `canceled`,
`archived`, `MERGED`, and not for `done`, `todo`, `None`.

#### 6.5 `tests/modules/workflow/application/services/test_rollup.py`, integration (a service over a port, driven over the fake)

`RollupService(FakeBoardPort())`, the board seeded per row. Assert the returned mapping and the resolved statuses the
fake shows afterwards.

- `test_set_status_rolls_up` table: really changes the card (three levels, both ancestors `in_progress`); a second
  identical call returns the same mapping and rolls nothing up; a later different status overwrites; the first subtask
  going `in_progress` starts story and milestone; the last subtask going `done` marks story and milestone `done`; a
  stale grandparent is repaired past a correct parent; no parent rolls nothing up; a blocked sibling counts as `todo`;
  a parent reported `blocked` is not rewritten (returned status `blocked`, nothing rolled up); a terminal card
  (`merged`, `canceled`, `archived`, `MERGED`) is not written but its ancestors are rolled; a terminal parent
  (`merged`, `canceled`, `archived`) is never written; canceled and archived siblings skipped and merged counts as
  done; a chain of exactly 16 ancestors is walked whole.
- `test_set_status_refuses` table: nonexistent card and empty card id raise the fake's `BoardError` (message and
  `error_type`), nothing written; 17 ancestors raise `BoardError("exceeded maximum ancestry depth")` with `error_type`
  `None`, after writing the card and 16 ancestors (the 17th untouched).
- Lock rows: every `show`, `tree`, `set_status` the call makes is under the lock (`calls` all `held`) and the order is
  `show, set_status, show, tree, set_status, show, tree, set_status, show` for a three-level chain; `lock_entries == 1`
  for a call that writes three cards; the lock is free after a `BoardError` from the board and from the depth guard;
  a call inside `with board.write_lock(...)` on the same thread completes with the same mapping (reentrant);
  `lock_dirs == [repo_dir]` for the `repo_dir` given; a `lock_error` propagates unchanged and `calls == []`.
- `test_concurrent_rollups_reach_done`: one milestone, two stories, four subtasks each; eight threads released by a
  `threading.Barrier` call `set_status(..., "done")`; threads joined without a timeout; no error, every result `done`,
  both stories and the milestone `done`. One iteration (it is not a soak test here: the fake makes it cheap).

#### 6.6 The seam replay

`tests/modules/workflow/steps_recording.py` (support, modelled on `tests/modules/harness/launcher_recording.py`):
`RECORDING` (the path of `tests/scenario/recordings/seams/steps.json`), a frozen `Case` dataclass (`id`, `call`,
`given`, `returned`, `raised`, `observed`), `CASES` (every case, in order), `cases(*calls)` (a `pytest.param` per case
whose `call` is one of `calls`, id = case id). The recording is read, never written.

`tests/modules/workflow/application/logic/test_rollup_replay.py` (unit: pure functions): the 13 cases whose `do` holds
only `stored_status` or `rollup_status` calls. Each call is made with its `args`; `{"$iter": [...]}` is handed over as
`iter([...])`; each result equals the recorded `returned` entry, in order.

`tests/modules/workflow/application/services/test_rollup_replay.py` (integration: the service over the fake): the 24
cases with a `board` action. The `do` list is interpreted in order:

- `{"board": "<case>/b"}`: a new `FakeBoardPort`; `repo_dir` is `tmp_path / <case id> / "b"` (only passed through);
- `{"card": {name, title, parent?, blocked_by?}}`: `add_card(title, parent_id=..., blocked_by=[...])` with the earlier
  names mapped to their ids; the name is bound to the returned id;
- `{"brd": ["update", "<card:X>", "--status", s]}`: `board.set_status(id_of_X, s)` (setup);
- `{"call": "set_status", "args": {card, status, repo_dir}}`: `service.set_status(...)`, `<card:X>` tokens replaced by
  ids; the outcome (a mapping or a `BoardError`) is kept and the list goes on after an error;
- `{"holding": {"lock": "board", "same_thread": true, "do": [...]}}`: the inner list runs inside `with
  board.write_lock(repo_dir)` on the same thread; `observed.finished == [true]` holds when it completes.

Then: every outcome equals its `returned` entry, with `<card:X>` tokens expanded. A recorded `raised` entry compares
`type` (`BoardError`), `attributes.message` and `attributes.error_type`; `str(error)` equals `attributes.message`, not
the recorded `message` (the deviation of §7); `argv` and `exit_code` are not compared. `observed.board` compares each
named card's status as `board.show` answers it (resolved: `blocked` is derived). `observed.locks_free` is recorded as a
mapping (`{"board <case>/b": true}`); each entry holds when `board.lock_held` is `False` after the list.

`test_every_recorded_case_is_replayed`: the recording holds 37 cases with `call == "rollup"`, 37 unique ids, 13 pure
and 24 with a board; it fails the gate when these numbers change.

#### 6.7 What tier each test is in, and why

| File | Tier | Why |
|---|---|---|
| `domain/test_board.py`, `domain/test_errors.py` | unit | domain values and an error, built and asked |
| `application/logic/test_rollup.py`, `test_rollup_replay.py` | unit | pure functions from `logic/`, no port |
| `application/ports/test_board.py` | integration | the port's fake, in the ports folder; may import `tests/fakes/` |
| `application/services/test_rollup.py`, `test_rollup_replay.py` | integration | a service over a port, driven over its fake |

### 7. The deviation

A new section of `docs/project/engine-deviations.md`, in the file's style (heading; **`am`**; **`unlit`**; **Differs
from**; **Commit**; **Milestone 5**), headed "`BoardError` carries no `argv` and no `exit_code`":

- `am`: `BoardError(message, *, argv, exit_code=None, error_type=None)`, `str` is `"<message> (argv=[...],
  exit_code=...)"`; the rollup's depth guard sets `argv` to `brd show <current>`.
- `unlit`: `BoardError(message, *, error_type=None)`, `str` is the bare message; the depth guard carries no argv.
- Differs from: the cases `rollup.a_nonexistent_card_raises_board_error`, `rollup.an_empty_card_id_raises_board_error`,
  `rollup.a_failed_rollup_releases_the_board_lock`, `rollup.the_walk_is_capped_at_sixteen_ancestors` of the steps seam
  recording; the `unlit` pins `tests/modules/workflow/domain/test_errors.py` and the replay.
- Commit: the commit that lands it.
- Milestone 5: a recorded `BoardError` message ends without ` (argv=..., exit_code=...)`.

No other deviation is decided. The comment author `unlit` is the phase design's rule (§5, l. 112-116), not a defect, and
is not listed. The fake's seeding link check (`am` `_refuse_links`) is not carried: the records hold no refs, so a
seeded link cannot be misread; it is a map row, not a deviation.

### 8. The test maps

Columns and verdicts as `docs/project/engine-test-map/README.md`. Rows `test_name:line`; `unlit` references as full
`tests/...py::name` or an alias defined on the page. Every non-`left` row must name a test that exists
(`tests/architecture/test_map_rows_name_real_tests.py`); every Findings entry ends with its closing
(`tests/architecture/test_findings_name_their_closing.py`).

#### 8.1 `test_rollup.md` (`am` `tests/steps/test_rollup.py`, 35 functions)

- `reshaped` into `services/test_rollup.py`: lines 83, 107, 118, 129, 135, 142, 159, 189, 207, 216, 241, 265, 306,
  368, 390, 405, 436, 696 (lock error propagates before any board call, over the fake's `lock_error`), 846, 855, 864.
- `reshaped` into `logic/test_rollup.py`: lines 738, 745, 749, 753, 758, 762, 770, 777, 785, 794.
- `left`, `card 03.4.3.3` (the real cross-process flock under the board adapter): 644 (waits for another process
  holding the lock), 669 (every board call under one flock), 710 (a failed rollup releases the flock), 718 (one lock
  per resolved repository, defaulting to the working directory).
- Findings: the cross-process exclusion of the board lock is proved by no test of this card. Closed by card 03.4.3.3.

#### 8.2 `test_fake_board.md` (`am` `tests/test_fake_board.py`, 33 functions)

- `left` (the fake sat under `brd`'s argv and answered `CompletedProcess` envelopes; the interface-level fake has no
  argv): 17, 21, 55 (`brd`'s card-detail payload keys; the record is `Card`), 186, 387.
- `left`: 196 (a seeded link; the records carry no refs, nothing to misread).
- `reshaped` into `ports/test_board.py`: 35, 83, 98 (the node's missing `parent_id` is proved in `domain/test_board.py`
  as well), 111, 123, 127, 141, 156, 165, 191, 202, 213 (no `updated_at` in the contract's record: note it), 229, 240,
  258, 268, 283, 295, 304, 324, 336, 349, 361, 392, 399, 415 (its link parameter left, as 196), 422.
- `added`: the write-lock tests and the default author.

#### 8.3 `steps_seam_rollup.md` (modelled on `launcher_seam.md`)

Source line naming card `6cd37fc7`, the recording and its format; the replay rules of §6.6 in prose; abbreviations
`L` (`tests/modules/workflow/application/logic/test_rollup_replay.py`) and `S`
(`tests/modules/workflow/application/services/test_rollup_replay.py`); one row per case, all 37 `replayed`, in the
recording's order. The five lock cases note that they replay against the fake's in-process lock; the four `BoardError`
cases note the deviation. Findings: the recorded lock was a real `flock`; the replay proves the walk holds the board's
lock once and releases it, not cross-process exclusion. Closed by card 03.4.3.3.

### 9. Review focus (what the plan must pin that the rows above might miss)

1. A card set to `todo` whose blocker is unfinished: the service returns the board's answer (`blocked`), not the
   requested literal.
2. A status in another case (`MERGED`, `Canceled`) on a card or a parent: human-terminal by lower case; `rollup_status`
   counts `Done` as finished but not `TODO` as unstarted (carried as `am` has it; a row pins `["TODO"]` →
   `in_progress`).
3. A `BoardError` raised mid-walk: the writes before it stay, the lock is free, nothing is retried.
4. The empty card id: the fake answers `CardNotFoundError` with the message ending in `id ` (one trailing space).
5. A parent whose children are all out of play: it is not written, and the walk still goes on to the root.

### 10. Done when

- All files of §4 exist where §4 says; `uv run xarch where` agrees with each.
- `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` are green.
- The three map files account for 35, 33 and 37 rows; the deviation section exists.
- Nothing under `tests/scenario/`, `controller.py`, `contract/`, the README of the map, or `/home/mtts/Code/agent-manager-pin`
  changed.
<!-- task-pipeline: validated -->
