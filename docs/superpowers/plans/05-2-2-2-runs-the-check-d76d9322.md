# 05.2.2.2 runs: the check use case

Card `d76d9322`, the second subtask of story S2 ("The check command", `963c6291`) of milestone M05.2 ("card rules"),
blocked by 05.2.2.1 (`fe4c68e5`, the shape check service). The parent design is
`docs/superpowers/specs/2026-12-08-phase-05-card-rules-design.md`, cited below as "design l. N"; the milestone plan is
`docs/superpowers/plans/2026-12-08-phase-05-card-rules.md`, cited as "plan l. N".

This card gives `ShapeCheckService` its use case: a command object, two result variants, the controller's method that
turns the service's answer and refusals into them, and the wiring that builds the service. No command reaches it yet:
card 05.2.2.3 does (design l. 264-265).

The card, the design (sections 4.3, 4.4) and the code agree; the explorer found no conflict, and none is settled here.

## 1. Inherited constraints

| Constraint | Source |
|---|---|
| `CheckShape(repo_dir, milestone=None)` in `unlit/modules/runs/contract/commands.py` | design l. 194 |
| `ShapeChecked(data)`, `CheckRefused(kind, message)`, `CheckResult` in `unlit/modules/runs/contract/results.py` | design l. 195 |
| `RunsController.check(cmd: CheckShape) -> CheckResult`, the service given as the keyword `check`, wired in `unlit/bootstrap/app.py` | design l. 196 |
| `RecordsRefusedError` → `CheckRefused(error.kind, error.message)`; `BoardError` → `CheckRefused("BoardError", str(error))`; a `ValueError` → `CheckRefused(type(error).__name__, str(error))`; anything else propagates; the service raises and builds no envelope | design l. 199-202 |
| The refusal kinds and texts are the service's: the store's kind and message, `BoardError`, `MilestoneNotFoundError`, `DependencyCycleError`, `CensusOrderError`, `CardShapeError` | design l. 173-181 |
| An answer is `{"milestones": [{"milestone_id", "title"}, ...]}`, passed through unchanged | design l. 165-171 |
| One new command and its two result variants; no new error type, exit code, event or flag | design l. 217-218; card |
| Nothing is written by `check` or its refusal | design l. 219-220 |
| The controller keyword is passed in `bootstrap/app.py` and in the tests' one controller helper in this card, so the tree is green with it alone | design l. 264-265; plan l. 97-103 |
| Tests: `tests/modules/runs/application/test_check.py`, integration tier, one Given/When/Then table with rows `checked`, `records-refused`, `board-failed`, `milestone-not-found`, `census-order`, `dependency-cycle`, `card-shape`, and `test_an_error_that_is_no_refusal_propagates` | design l. 235; plan l. 105-107; card |
| A refusal's test is written before its code and fails for the right reason; no test reaches a private name; nothing skipped or xfail; no wall-clock assertion | design l. 241; `CLAUDE.md`; card |
| No `#` comments in `unlit/` or `tests/`; docstrings state the contract only | `CLAUDE.md` |
| Placement by the profile: `uv run xarch where <path>` before any new file | design l. 188-190; `AGENTS.md` |
| Gates green when the card ends: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` | `CLAUDE.md`; card |

## 2. Scope

In scope:

1. `unlit/modules/runs/contract/commands.py`: `CheckShape`.
2. `unlit/modules/runs/contract/results.py`: `ShapeChecked`, `CheckRefused`, `CheckResult`.
3. `unlit/modules/runs/contract/__init__.py`: the four names imported and listed in `__all__`.
4. `unlit/modules/runs/application/controller.py`: the keyword-only argument `check: ShapeCheckService` and the method
   `check`.
5. `unlit/bootstrap/app.py`: `ShapeCheckService(records, board_port)` built in the runs builder and passed as `check=`
   to the one `RunsController(...)` there.
6. `tests/modules/runs/application/helpers.py`: `controller(rig)` passes `check=ShapeCheckService(rig.records,
   rig.board)`; its docstring names that the shape checks read `rig.records` and `rig.board`.
7. `tests/modules/runs/application/test_check.py` (new): section 5.

Out of scope:

- `ShapeCheckService` and its tests (card 05.2.2.1): read, never changed.
- The command `unlit/cli/commands/check.py`, its registration, any help text, the root help, the replay's help pin and
  the deviations' help section (card 05.2.2.3; design l. 197, l. 204-213).
- The CLI unit test and the acceptance tests (`tests/cli/commands/test_check.py`, `tests/acceptance/test_check.py`;
  card 05.2.2.3; design l. 236-238).
- The card run's refusal (card 05.2.1.1, design section 3).
- `README.md` and every other doc (card 05.2.3.1; design l. 268).
- Any edit to `domain/errors.py`, `tests/fakes/`, `board_seeds.py`, `story_rig.py` or `builders.py`, and to the texts
  any reused function gives.
- Everything of design section 9 (l. 301-308).

## 3. Behaviour

### 3.1 The command object

`CheckShape` is a frozen dataclass with `repo_dir: Path` and `milestone: str | None = None`. Its docstring, in the
style of `ResetRun`'s: check that the board of the repository `repo_dir` (as typed) has the shape a run accepts, for
the milestone `milestone` names (an id or a title substring) or, when `None`, for every open milestone; plan nothing.

### 3.2 The results

- `ShapeChecked`, frozen, `data: dict[str, object]`: the board passed; `data` is the answer, with `milestones` (each
  `milestone_id` and `title`, in judged order; empty when no milestone is open).
- `CheckRefused`, frozen, `kind: str`, `message: str`: the check refused the board or could not read it, and nothing
  was written: `kind` is the envelope's error type, `message` its text.
- `CheckResult = ShapeChecked | CheckRefused`, followed by a string docstring ("What checking a board's shape
  answers.").

All three classes and the alias are importable from `unlit.modules.runs.contract`.

### 3.3 The controller

`RunsController.__init__` takes one more keyword-only argument, `check: ShapeCheckService`, stored under a private
name that does not shadow the method.

`RunsController.check(cmd: CheckShape) -> CheckResult` calls the service once with `cmd.repo_dir` (as typed, not
resolved) and `cmd.milestone`, and answers:

| The service | The answer |
|---|---|
| returns `data` | `ShapeChecked(data)`, `data` unchanged |
| raises `RecordsRefusedError` | `CheckRefused(error.kind, error.message)` |
| raises `BoardError` | `CheckRefused("BoardError", str(error))` |
| raises a `ValueError` (`MilestoneNotFoundError`, `CensusOrderError`, `DependencyCycleError`, `CardShapeError`) | `CheckRefused(type(error).__name__, str(error))` |
| raises anything else | the exception propagates, unchanged |

`RecordsRefusedError` and `BoardError` are `RuntimeError`s, not `ValueError`s, so the three clauses cannot overlap.
The method writes nothing and reads no clock, setting or run of its own.

Its docstring states that contract in the style of `reset`'s: what it answers in each variant, the kinds
(`MilestoneNotFoundError`, `CensusOrderError`, `DependencyCycleError`, `CardShapeError`, `BoardError`, and the store's
own with its message alone), that nothing is written, and that any other exception propagates.

### 3.4 The wiring

`unlit/bootstrap/app.py` builds `ShapeCheckService(records, board_port)` from the same records and runs-board adapter
the other runs services of the builder use, and passes it as `check=`. With this card alone no command calls
`RunsController.check`; every existing command behaves as before.

## 4. Errors and edges

- A `ValueError` raised by the service that is not one of the four named kinds would still answer `CheckRefused` with
  its class name; the service raises none today, and the design's rule (design l. 200-201) is by base class, so the
  controller catches by base class.
- A `RuntimeError` that is neither `RecordsRefusedError` nor `BoardError` (and any `KeyError`, `OSError`, ...)
  propagates: the caller's crash path handles it, as for every other use case.
- The service's `CardShapeError` text for several milestones contains newlines; `CheckRefused.message` carries it
  verbatim.

## 5. Tests

All in `tests/modules/runs/application/test_check.py`, the integration tier (`uv run xarch where` gives it: it mirrors
`application/controller.py`, drives the real controller and services over `tests/fakes/`, and asserts on the result).
Module docstring: `"""Use case: check that a board has the shape a run accepts, and plan nothing."""`. Shape copied
from `tests/modules/runs/application/test_reset.py`: `rig = a_bare_rig()`, then `rig.records =
FakeRunRecords(rig.journal, ...)` and the board seeded through `rig.board.board` (seeds and texts from
`tests/modules/runs/application/services/board_seeds.py`, ids from `a_plan_id`), then `controller(rig).check(cmd)`.

`a_bare_rig()`'s board already holds the open root `MILESTONE` (titled `MILESTONE_TITLE`, no story). No row calls
`seed_milestone` again: `FakeBoardPort.add_card` raises `AssertionError` on a duplicate id. Each row adds only what is
listed below to that board.

### 5.1 `test_check`: one Given/When/Then table

| id | Given | When | Then |
|---|---|---|---|
| `checked` | a chained milestone (`seed_story(board, MILESTONE, 1, subtasks=2)`) | `CheckShape(FOLDER, MILESTONE)` | `ShapeChecked({"milestones": [{"milestone_id": MILESTONE, "title": MILESTONE_TITLE}]})` |
| `records-refused` | `located=RecordsRefusedError("RepoDirError", REPO_DIR)` | `CheckShape(FOLDER)` | `CheckRefused("RepoDirError", REPO_DIR)` |
| `board-failed` | `rig.board.down = True` | `CheckShape(FOLDER)` | `CheckRefused("BoardError", "the board is down")` |
| `milestone-not-found` | the chained milestone | `CheckShape(FOLDER, "nothing like it")` | `CheckRefused("MilestoneNotFoundError", <find_milestone's text>)` |
| `census-order` | two stories under `MILESTONE` that block each other | `CheckShape(FOLDER, MILESTONE)` | `CheckRefused("CensusOrderError", <flatten_milestone's text>)` |
| `dependency-cycle` | two more open milestones blocking each other (`seed_board_milestone`, 902 and 903) | `CheckShape(FOLDER)` | `CheckRefused("DependencyCycleError", <board_levels' text>)` |
| `card-shape` | an unchained story under `MILESTONE` (`seed_misshapen_story(board, MILESTONE, 1, "unchained")`) | `CheckShape(FOLDER, MILESTONE)` | `CheckRefused("CardShapeError", shape_refusal(...))` |

Each row's `given` holds the keyword arguments of `FakeRunRecords` and a named function that takes `rig.board` (the
`FakeRunsBoard`, so it can seed `rig.board.board` or set `down`). The columns are `given`, `when`, `then`, each row a
literal `pytest.param` with an `id`, and the test body has no branch or loop (`docs/project/testing.md`, section 5.2). The expected texts are pinned as literals or built from
`board_seeds.py`'s helpers exactly as `test_shape_check_service.py` pins them (for example `"no milestone card
matching \"nothing like it\" — root cards are: ..."`), never recomputed by calling the function under test. Why
integration: the row proves the controller's mapping over the real service, the only place both meet before the CLI.

### 5.2 `test_an_error_that_is_no_refusal_propagates`

Given a runs board whose `roots` raises `RuntimeError("not a refusal")` (a subclass of `FakeRunsBoard` defined in the
test file, overriding the public `roots`, assigned to `rig.board` before `controller(rig)`), when `check` is called,
then `pytest.raises(RuntimeError, match="not a refusal")`. `RuntimeError` is chosen because it is the base of both
caught refusals: it proves the clauses catch the subclasses only. Integration tier, for the reason above.

### 5.3 `test_a_check_locates_the_folder_as_given`

Given a chained milestone, when `check(CheckShape(FOLDER, MILESTONE))`, then `rig.records.located_from == [FOLDER]`:
the folder reaches the store as typed. Integration tier; same shape as `test_a_reset_locates_the_folder_as_given`.

### 5.4 Order and existing tests

Each test is written first and run red (the import of `CheckShape` fails, then the method is missing) before the code.
No existing test changes; adding `check=` in `helpers.py` keeps every existing controller test green. Any existing test
that turns red is a stop: the design (section 3.4) names only two tests the milestone turns, and neither is this card's.

## 6. Done when

- The table, the propagation test and the locate test pass; they failed before the code for the reason above.
- `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` are green.
- `ShapeCheckService`, its tests, the fakes and the seeds are byte-identical to the card's base.


---

# 05.2.2.2 runs: the check use case Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give `ShapeCheckService` its use case: `CheckShape`, `ShapeChecked | CheckRefused`, `RunsController.check`, and the wiring that builds the service in `bootstrap/app.py` and in the tests' controller helper.

**Architecture:** The command and the two result variants live in the runs module's public contract (`unlit/modules/runs/contract/`). `RunsController` takes the service as the keyword `check`, calls it once with the folder as typed and the milestone name, and maps the service's answer and its refusals to the two variants by exception class (`RecordsRefusedError`, `BoardError`, then any `ValueError`); anything else propagates. The composition root (`unlit/bootstrap/app.py`) and the test helper (`tests/modules/runs/application/helpers.py`) are the only two places that build a `RunsController`, so both pass `check=` in the same task.

**Tech Stack:** Python 3.13, frozen dataclasses, pytest (parametrized Given/When/Then tables), ruff, xarch.

**Spec:** `docs/superpowers/specs/05-2-2-2-runs-the-check-d76d9322.md` (the text above this plan).

## Global Constraints

- `CheckShape(repo_dir, milestone=None)` in `unlit/modules/runs/contract/commands.py` (design l. 194).
- `ShapeChecked(data)`, `CheckRefused(kind, message)`, `CheckResult` in `unlit/modules/runs/contract/results.py` (design l. 195).
- `RunsController.check(cmd: CheckShape) -> CheckResult`, the service given as the keyword `check`, wired in `unlit/bootstrap/app.py` (design l. 196).
- `RecordsRefusedError` → `CheckRefused(error.kind, error.message)`; `BoardError` → `CheckRefused("BoardError", str(error))`; a `ValueError` → `CheckRefused(type(error).__name__, str(error))`; anything else propagates.
- One new command and its two result variants; no new error type, exit code, event or flag. Nothing is written by `check` or its refusal.
- `ShapeCheckService`, its tests, `tests/fakes/`, `board_seeds.py`, `story_rig.py`, `builders.py` and `domain/errors.py` stay byte-identical.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay). Docstrings state the contract only.
- No test reaches a private name; nothing skipped or xfail; no wall-clock assertion.
- `uv run xarch where <path>` before any new file (already run for `tests/modules/runs/application/test_check.py`: integration tier, mirrors `application/controller.py`, may import `tests/fakes/` and `tests/modules/runs/`).
- Gates green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Never run `pkill`/`killall`/pattern kills; stop a stuck test with `timeout 300 uv run pytest ...`.

## Review Focus

1. **The folder as typed.** A relative `--repo-dir` such as `rel/repo` must reach the store unresolved, so the store's own `RepoDirError` text names what the user typed. Pinned by `test_a_check_locates_the_folder_as_given` (Task 1).
2. **A `RuntimeError` that is no refusal.** `RecordsRefusedError` and `BoardError` are both `RuntimeError`s; a clause written as `except RuntimeError` would swallow a real crash as a refusal. Pinned by `test_an_error_that_is_no_refusal_propagates` (Task 1).
3. **A refusal of several milestones.** With no name, two misshapen milestones give one `CardShapeError` whose text has a newline; the user must see both lines verbatim, in judged order, not a truncated or re-joined text. Pinned by the extra table row `card-shape-several` (Task 1).
4. **The empty name / an ambiguous name.** The service treats `""` as a name, so it is refused as ambiguous or not found, never as "every milestone"; the controller must pass `cmd.milestone` through untouched (no `or None`). Pinned by the service tests and, through the controller, by the `milestone-not-found` row (Task 1), which passes a name verbatim.
5. **Nothing written on a refusal.** A refused check must leave the board and the records untouched. The controller adds no write of its own (its body is the one service call); the service's `test_a_check_reads_the_board_once_and_writes_nothing` already pins that the service writes nothing on either outcome, so no new test is added.

---

### Task 1: The check use case, end to end through the controller

**Files:**
- Create: `tests/modules/runs/application/test_check.py`
- Modify: `unlit/modules/runs/contract/commands.py` (append after `ResumeRun`, the last class, at the end of the file)
- Modify: `unlit/modules/runs/contract/results.py` (append after `SettleResult`'s docstring, the end of the file)
- Modify: `unlit/modules/runs/contract/__init__.py` (both import blocks and `__all__`)
- Modify: `unlit/modules/runs/application/controller.py` (imports at lines 1-87, `__init__` at lines 94-118, a new method after `settle`, which ends at line 279)
- Modify: `unlit/bootstrap/app.py` (import near line 127, `RunsController(...)` at lines 698-716)
- Modify: `tests/modules/runs/application/helpers.py` (whole file, 17 lines)

**Interfaces:**
- Consumes: `ShapeCheckService(records: RunRecords, board: RunsBoard)` and its `check(repo_dir: Path, milestone: str | None) -> dict[str, object]` from `unlit/modules/runs/application/services/shape_check_service.py` (card 05.2.2.1, already on the branch; read, never changed).
- Produces (card 05.2.2.3 relies on these exact names):
  - `unlit.modules.runs.contract.CheckShape` — frozen dataclass, `repo_dir: Path`, `milestone: str | None = None`.
  - `unlit.modules.runs.contract.ShapeChecked` — frozen dataclass, `data: dict[str, object]`.
  - `unlit.modules.runs.contract.CheckRefused` — frozen dataclass, `kind: str`, `message: str`.
  - `unlit.modules.runs.contract.CheckResult = ShapeChecked | CheckRefused`.
  - `RunsController.__init__(..., *, control, reset, resume, flags, check: ShapeCheckService)`.
  - `RunsController.check(self, cmd: CheckShape) -> CheckResult`.

Background the engineer needs:

- `a_bare_rig()` (`tests/modules/runs/application/services/story_rig.py:319`) builds a `Rig` whose `board` is a `FakeRunsBoard` holding one open root milestone, `MILESTONE` (`a_plan_id(900)`), titled `MILESTONE_TITLE` (`"Milestone 3: orchestration"`), with no story. Never call `seed_milestone` again: `FakeBoardPort.add_card` raises `AssertionError` on a duplicate id.
- `Rig` is a plain (mutable) dataclass: a test may assign `rig.records` and `rig.board` before `controller(rig)`, as `test_reset.py` does for `rig.records`.
- `FakeRunRecords(journal, **kwargs)` (`tests/fakes/fake_run_records.py`): `located=` is a `Path` (default `Path("/repo")`) or a `RecordsRefusedError` that `locate` raises; `located_from` lists every folder `locate` was given.
- `FakeRunsBoard` (`tests/fakes/fake_runs_board.py`): `board` is the seeded `FakeBoardPort`; while `down` is true every operation raises `BoardError("the board is down")`; `roots(self, *, repo_dir: Path | None = None) -> list[CardNode]` is public.
- The seeds and the expected texts come from `tests/modules/runs/application/services/board_seeds.py` (`seed_story`, `seed_board_milestone`, `seed_misshapen_story`, `seed_misshapen_board_milestone`, `shape_problem`, `shape_refusal`) and ids from `tests/modules/runs/builders.py::a_plan_id`. Every literal text below is the one `tests/modules/runs/application/services/test_shape_check_service.py` already pins for the same board; never compute an expected text by calling `find_milestone`, `flatten_milestone`, `board_levels` or `assert_card_shape`.
- Test style (`docs/project/testing.md` §5.2, `AGENTS.md`): one Given/When/Then table per use case, columns named `"given, when, then"` as one string (ruff `PT006`), each row a literal `pytest.param(..., id=...)`, and a test body with no `if`, `for` or `while`. Tests carry no `#` comments.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/runs/application/test_check.py` with exactly this content:

```python
"""Use case: check that a board has the shape a run accepts, and plan nothing."""

from pathlib import Path

import pytest

from tests.fakes.fake_run_records import FakeRunRecords
from tests.fakes.fake_runs_board import FakeRunsBoard
from tests.modules.runs.application.helpers import controller
from tests.modules.runs.application.services.board_seeds import (
    MILESTONE,
    MILESTONE_TITLE,
    seed_board_milestone,
    seed_misshapen_board_milestone,
    seed_misshapen_story,
    seed_story,
    shape_problem,
    shape_refusal,
)
from tests.modules.runs.application.services.story_rig import a_bare_rig
from tests.modules.runs.builders import a_plan_id
from unlit.modules.runs.contract import CheckRefused, CheckShape, ShapeChecked
from unlit.modules.runs.domain.errors import RecordsRefusedError
from unlit.modules.runs.domain.published import CardNode

FOLDER = Path("rel/repo")

REPO_DIR = "--repo-dir 'rel/repo' is not a directory (resolved to /work/rel/repo)"

M1, M2, M3 = a_plan_id(901), a_plan_id(902), a_plan_id(903)


def a_chained_milestone(board: FakeRunsBoard) -> None:
    seed_story(board.board, MILESTONE, 1, subtasks=2)


def nothing_more(board: FakeRunsBoard) -> None:
    pass


def a_board_that_is_down(board: FakeRunsBoard) -> None:
    board.down = True


def two_stories_that_block_each_other(board: FakeRunsBoard) -> None:
    seed_story(board.board, MILESTONE, 1, blocked_by=[a_plan_id(2)])
    seed_story(board.board, MILESTONE, 2, blocked_by=[a_plan_id(1)])


def two_more_milestones_that_block_each_other(board: FakeRunsBoard) -> None:
    seed_board_milestone(board.board, 902, 2, blocked_by=[903])
    seed_board_milestone(board.board, 903, 3, blocked_by=[902])


def an_unchained_story(board: FakeRunsBoard) -> None:
    seed_misshapen_story(board.board, MILESTONE, 1, "unchained")


def two_misshapen_milestones_one_after_the_other(board: FakeRunsBoard) -> None:
    seed_misshapen_story(board.board, MILESTONE, 2, "deep card")
    seed_misshapen_board_milestone(board.board, 901, 1, "unchained", blocked_by=[900])


class ABoardThatCrashes(FakeRunsBoard):
    def roots(self, *, repo_dir: Path | None = None) -> list[CardNode]:
        raise RuntimeError("not a refusal")


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        ({}, a_chained_milestone), CheckShape(FOLDER, MILESTONE),
        ShapeChecked({"milestones": [{"milestone_id": MILESTONE, "title": MILESTONE_TITLE}]}),
        id="checked",
    ),
    pytest.param(
        ({"located": RecordsRefusedError("RepoDirError", REPO_DIR)}, nothing_more), CheckShape(FOLDER),
        CheckRefused("RepoDirError", REPO_DIR),
        id="records-refused",
    ),
    pytest.param(
        ({}, a_board_that_is_down), CheckShape(FOLDER), CheckRefused("BoardError", "the board is down"),
        id="board-failed",
    ),
    pytest.param(
        ({}, a_chained_milestone), CheckShape(FOLDER, "nothing like it"),
        CheckRefused(
            "MilestoneNotFoundError",
            'no milestone card matching "nothing like it" — root cards are: Milestone 3: orchestration',
        ),
        id="milestone-not-found",
    ),
    pytest.param(
        ({}, two_stories_that_block_each_other), CheckShape(FOLDER, MILESTONE),
        CheckRefused(
            "CensusOrderError",
            f"census: 2 card(s) could not be ordered — cyclic blocked_by among siblings: {a_plan_id(1)}, {a_plan_id(2)}",
        ),
        id="census-order",
    ),
    pytest.param(
        ({}, two_more_milestones_that_block_each_other), CheckShape(FOLDER),
        CheckRefused("DependencyCycleError", f"dag: dependency cycle among milestones #{M2}, #{M3}"),
        id="dependency-cycle",
    ),
    pytest.param(
        ({}, an_unchained_story), CheckShape(FOLDER, MILESTONE),
        CheckRefused("CardShapeError", shape_refusal(MILESTONE, MILESTONE_TITLE, shape_problem(1, "unchained"))),
        id="card-shape",
    ),
    pytest.param(
        ({}, two_misshapen_milestones_one_after_the_other), CheckShape(FOLDER),
        CheckRefused("CardShapeError", "\n".join([
            shape_refusal(MILESTONE, MILESTONE_TITLE, shape_problem(2, "deep card")),
            shape_refusal(M1, "Milestone 901", shape_problem(1, "unchained")),
        ])),
        id="card-shape-several",
    ),
])
def test_check(given, when, then):
    records, seed = given
    rig = a_bare_rig()
    rig.records = FakeRunRecords(rig.journal, **records)
    seed(rig.board)
    assert controller(rig).check(when) == then


def test_an_error_that_is_no_refusal_propagates():
    rig = a_bare_rig()
    rig.board = ABoardThatCrashes(rig.board.board)

    with pytest.raises(RuntimeError, match="not a refusal"):
        controller(rig).check(CheckShape(FOLDER))


def test_a_check_locates_the_folder_as_given():
    rig = a_bare_rig()
    a_chained_milestone(rig.board)

    controller(rig).check(CheckShape(FOLDER, MILESTONE))

    assert rig.records.located_from == [FOLDER]
```

Notes on this file, so the engineer does not "fix" them:
- `CardNode` is imported from `unlit.modules.runs.domain.published` for the override's return annotation (ruff `ANN201` asks every public method for one), the same import `tests/fakes/fake_runs_board.py` uses.
- `ABoardThatCrashes(rig.board.board)` keeps the seeded `FakeBoardPort` so the only difference from the rig's own board is the crashing `roots`.
- The row `census-order`'s two story ids are `a_plan_id(1)` and `a_plan_id(2)`, listed in that order exactly as the service test lists `a_plan_id(5), a_plan_id(6)` for stories 5 and 6.
- The row `dependency-cycle` keeps `MILESTONE` (open, no story) on the board: it has no blocker, so the only cycle is 902 ↔ 903, and the text names those two alone, as in the service test `a_misshapen_milestone_beside_two_that_block_each_other`.
- The row `card-shape-several` blocks milestone 901 by `MILESTONE` (900) so the judged order is fixed: `MILESTONE` first, then 901. Story 2 under `MILESTONE` holds the deep card `a_plan_id(2999)`; story 1 under 901 has subtasks `a_plan_id(11)`, `a_plan_id(12)`; no id collides with `MILESTONE`'s.
- `records.journal` and `rig.board.board.writes` are not asserted here: the service's own test pins that it writes nothing, and the integration tier asserts the `Result`.

- [ ] **Step 2: Run the tests to verify they fail for the right reason**

Run: `timeout 300 uv run pytest tests/modules/runs/application/test_check.py -q`
Expected: collection ERROR, `ImportError: cannot import name 'CheckRefused' from 'unlit.modules.runs.contract'` (the command and results do not exist yet).

- [ ] **Step 3: Add the command**

Append to the end of `unlit/modules/runs/contract/commands.py` (after `ResumeRun`; two blank lines before the decorator):

```python


@dataclass(frozen=True)
class CheckShape:
    """Check that the board of the repository `repo_dir` (as typed) has the shape a run accepts, for the milestone
    `milestone` names (an id or a title substring) or, when `None`, for every open milestone; plan nothing."""

    repo_dir: Path
    milestone: str | None = None
```

- [ ] **Step 4: Add the two results and the alias**

Append to the end of `unlit/modules/runs/contract/results.py` (after the `SettleResult` alias and its docstring):

```python


@dataclass(frozen=True)
class ShapeChecked:
    """The board passed: `data` is the answer, with `milestones` (each `milestone_id` and `title`, in judged order;
    empty when no milestone is open)."""

    data: dict[str, object]


@dataclass(frozen=True)
class CheckRefused:
    """The check refused the board or could not read it, and nothing was written: `kind` is the envelope's error type,
    `message` its text."""

    kind: str
    message: str


CheckResult = ShapeChecked | CheckRefused
"""What checking a board's shape answers."""
```

- [ ] **Step 5: Export the four names from the contract**

In `unlit/modules/runs/contract/__init__.py`:

The commands import block becomes:

```python
from unlit.modules.runs.contract.commands import (
    CancelRun,
    CheckShape,
    PauseRun,
    ResetRun,
    ResumeRun,
    RunBoard,
    RunCard,
    RunMilestone,
    RunStory,
    SettleRun,
    StartRun,
)
```

In the results import block, insert `CheckRefused,` and `CheckResult,` right after `CheckpointMismatched,` (ruff's isort compares names case-insensitively, so `Checkp…` sorts before `CheckR…`), and `ShapeChecked,` right after `SettleResult,`:

```python
    CancelResult,
    CheckpointMismatched,
    CheckRefused,
    CheckResult,
    Claimed,
```

```python
    SettleRefused,
    SettleResult,
    ShapeChecked,
    SiblingsUnordered,
```

In `__all__`, insert `"CheckRefused",`, `"CheckResult",` and `"CheckShape",` right before `"CheckpointMismatched",`, and `"ShapeChecked",` right after `"SettleRun",`:

```python
    "CardNode",
    "CheckRefused",
    "CheckResult",
    "CheckShape",
    "CheckpointMismatched",
```

```python
    "SettleRun",
    "ShapeChecked",
    "SiblingsUnordered",
```

- [ ] **Step 6: Run the tests to verify they now fail on the missing method**

Run: `timeout 300 uv run pytest tests/modules/runs/application/test_check.py -q`
Expected: every test FAILS with `AttributeError: 'RunsController' object has no attribute 'check'` (`test_an_error_that_is_no_refusal_propagates` too: `pytest.raises(RuntimeError)` does not catch an `AttributeError`).

- [ ] **Step 7: Give the controller the service and the method**

In `unlit/modules/runs/application/controller.py`:

(a) Add the service import between the `run_flags_service` and `story_run_service` imports:

```python
from unlit.modules.runs.application.services.run_flags_service import RunFlagsService
from unlit.modules.runs.application.services.shape_check_service import ShapeCheckService
from unlit.modules.runs.application.services.story_run_service import StoryRunService
```

(b) In the `from unlit.modules.runs.contract import (...)` block, insert `CheckRefused,`, `CheckResult,`, `CheckShape,` right after `CheckpointMismatched,`, and `ShapeChecked,` right after `SettleRun,`:

```python
    CancelRun,
    CheckpointMismatched,
    CheckRefused,
    CheckResult,
    CheckShape,
    Claimed,
```

```python
    SettleRun,
    ShapeChecked,
    SiblingsUnordered,
```

(`BoardError` and `RecordsRefusedError` are already imported from `unlit.modules.runs.domain.errors`.)

(c) Replace the keyword-only part of `__init__` and its body's end:

```python
        *,
        control: ControlService,
        reset: ResetService,
        resume: ResumeService,
        flags: RunFlagsService,
        check: ShapeCheckService,
    ) -> None:
        self._card = card
        self._story = story
        self._milestone = milestone
        self._board = board
        self._detached = detached
        self._detached_board = detached_board
        self._dry = dry
        self._control = control
        self._reset = reset
        self._resume = resume
        self._flags = flags
        self._shape_check = check
```

(d) Insert the method right after `settle` (after its last line, `return SettleRefused(type(error).__name__, str(error))`) and before `_requested`, with one blank line on each side:

```python
    def check(self, cmd: CheckShape) -> CheckResult:
        """Check that the board of the repository `cmd.repo_dir` (as typed) has the shape a run accepts, for the
        milestone `cmd.milestone` names or, when it is `None`, for every open milestone: `ShapeChecked` with the
        answer's payload, unchanged, or `CheckRefused` with the refusal's kind and message, nothing written.

        The kinds are `MilestoneNotFoundError`, `CensusOrderError`, `DependencyCycleError`, `CardShapeError` (one line
        per misshapen milestone) and every other `ValueError` by its class name with its text, `BoardError` with its
        text, and the store's own (`RepoDirError`, `StoreBusyError`, ...) with its message alone. Plans nothing, reads
        no setting and starts no event loop; any other exception propagates.
        """
        try:
            return ShapeChecked(self._shape_check.check(cmd.repo_dir, cmd.milestone))
        except RecordsRefusedError as error:
            return CheckRefused(error.kind, error.message)
        except BoardError as error:
            return CheckRefused("BoardError", str(error))
        except ValueError as error:
            return CheckRefused(type(error).__name__, str(error))
```

- [ ] **Step 8: Pass the service in the tests' controller helper**

Replace the whole of `tests/modules/runs/application/helpers.py` with:

```python
from tests.modules.runs.application.services.story_rig import Rig
from unlit.modules.runs.application.controller import RunsController
from unlit.modules.runs.application.services.control_service import ControlService
from unlit.modules.runs.application.services.reset_service import ResetService
from unlit.modules.runs.application.services.shape_check_service import ShapeCheckService
from unlit.modules.runs.application.services.story_run_service import StoryRunService


def controller(rig: Rig) -> RunsController:
    """A `RunsController` over `rig`'s fakes, its control requests, resets and resumes asked of `rig.records`, a
    resume's and a settle's isolation of `rig.isolation`, a settle's base branch of `rig.steps`, its flags checked
    against `rig.phases`, its settings read from `rig.profiles`, and its shape checks read from `rig.records` and
    `rig.board`."""
    return RunsController(
        rig.card_runs(), StoryRunService(rig.preflights(), rig.engine()), rig.milestone_runs(), rig.board_runs(),
        rig.detach_runs(), rig.detach_boards(), rig.dry_runs(), control=ControlService(rig.records),
        reset=ResetService(rig.records, rig.clock), resume=rig.resumes(), flags=rig.flags(),
        check=ShapeCheckService(rig.records, rig.board),
    )
```

- [ ] **Step 9: Wire the service in the composition root**

In `unlit/bootstrap/app.py`:

(a) Add the import between the `run_settings_service` and `story_census_service` imports (around line 127):

```python
from unlit.modules.runs.application.services.run_settings_service import RunSettingsService
from unlit.modules.runs.application.services.shape_check_service import ShapeCheckService
from unlit.modules.runs.application.services.story_census_service import StoryCensusService
```

(b) In `_runs`, the `RunsController(...)` call's last keyword becomes followed by `check=`; the call's tail reads:

```python
        reset=ResetService(records, clock),
        resume=ResumeService(records, clock, isolation, task_resumes, milestones, phases=phases),
        flags=RunFlagsService(
            records, RunSettingsService(ProfileRunSettings(profile)), phases, isolation=isolation,
            base=BaseBranchService(steps),
        ),
        check=ShapeCheckService(records, board_port),
    )
```

`records` (`RunstoreRunRecords(runstore)`) and `board_port` (`BoardModuleRunsBoard(board)`) are the locals already built at the top of `_runs` (lines 648 and 650).

- [ ] **Step 10: Run the new tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/runs/application/test_check.py -v`
Expected: 10 passed (8 table rows, the propagation test, the locate test).

If a table row fails on its expected text only (not on the variant or kind), compare with the same board's text in `tests/modules/runs/application/services/test_shape_check_service.py`; fix the literal in the test, never the service, the seeds or the fakes.

- [ ] **Step 11: Run all three gates**

Run:

```bash
timeout 600 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

Expected: pytest all green with no existing test changed; ruff `All checks passed!`; xarch reports no violation and no `strict:` finding. If ruff reports `I001`, run `uv run ruff check --fix --select I` on the file it names and re-run. If any existing test turns red, stop and report: the spec (§5.4) says no existing test changes with this card.

- [ ] **Step 12: Confirm the untouchable files are untouched**

Run: `git diff --stat HEAD -- unlit/modules/runs/application/services/shape_check_service.py tests/modules/runs/application/services/ tests/fakes/ tests/modules/runs/builders.py unlit/modules/runs/domain/errors.py`
Expected: no output.

- [ ] **Step 13: Commit**

```bash
git add unlit/modules/runs/contract/commands.py unlit/modules/runs/contract/results.py \
  unlit/modules/runs/contract/__init__.py unlit/modules/runs/application/controller.py \
  unlit/bootstrap/app.py tests/modules/runs/application/helpers.py tests/modules/runs/application/test_check.py
git commit -m "runs: the check use case answers a board's shape or its refusal

Plan-Hash: <the Plan-Hash trailer value of this plan's docs commit>"
```

The `Plan-Hash` trailer is the one the workflow's `docs_commit` step put on the commit that added this plan (read it with `git log -1 --format=%B -- docs/superpowers/plans/05-2-2-2-runs-the-check-d76d9322.md`); copy its value exactly.

---

## Self-review against the spec

- §1 constraints / §2 scope items 1-7: Steps 3, 4, 5, 7, 9, 8, 1 respectively.
- §3.1 `CheckShape` docstring in `ResetRun`'s style: Step 3. §3.2 three classes + alias with its string docstring, importable from the contract: Steps 4-5. §3.3 keyword-only `check`, private name `_shape_check` not shadowing the method, one call with `cmd.repo_dir` as typed and `cmd.milestone`, the mapping table, nothing else caught: Step 7. §3.4 wiring from the same `records` and `board_port`: Step 9.
- §4 edges: a non-named `ValueError` → `CheckRefused` by class name (the `except ValueError` clause); other `RuntimeError` propagates (`test_an_error_that_is_no_refusal_propagates`); newline text verbatim (row `card-shape-several`).
- §5.1 table rows `checked`, `records-refused`, `board-failed`, `milestone-not-found`, `census-order`, `dependency-cycle`, `card-shape` with the spec's givens and whens; plus `card-shape-several` from the Review Focus. §5.2 and §5.3 tests as specified. §5.4 RED twice (Steps 2 and 6) before code.
- §6 done-when: Steps 10-12.
- Placeholder scan: the only value left for the engineer is the `Plan-Hash` value, which is produced by the workflow after this plan is written; Step 13 says where to read it.
- Type consistency: `CheckShape`, `ShapeChecked`, `CheckRefused`, `CheckResult`, `ShapeCheckService`, `_shape_check`, `check=` are spelled the same in every step.
<!-- task-pipeline: validated -->
