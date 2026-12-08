# 05.2.2.1 runs: the shape check service Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add `ShapeCheckService`, which judges one named milestone or every open milestone of the board with the
card run's own shape rules and answers the judged milestones or raises the run's own refusal, plus its integration
tests.

**Architecture:** One new service in `unlit/modules/runs/application/services/`, built from the two ports
`RunRecords` (only `locate`) and `RunsBoard` (only one `roots`), reusing unchanged the logic functions
`find_milestone`, `board_levels`, `flatten_milestone`, `assert_no_blocker_cycles` and `assert_card_shape`. Its only
own decision is the newline join of the collected `CardShapeError` texts. Nothing calls the service yet (card
05.2.2.2 does).

**Tech Stack:** Python 3.13, pytest, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/05-2-2-1-runs-the-shape-fe4c68e5.md` (carried verbatim at the end, under "The spec"). Parent design:
`docs/superpowers/specs/2026-12-08-phase-05-card-rules-design.md`; milestone plan:
`docs/superpowers/plans/2026-12-08-phase-05-card-rules.md`.

## Global Constraints

- Per judged milestone, in this order: `CensusOrderError` from `flatten_milestone`; `DependencyCycleError` from
  `assert_no_blocker_cycles` over its stories; `CardShapeError` from `assert_card_shape`.
- A named milestone is judged whatever its status; with no name, the open milestones (`milestone_is_open`) in
  `board_levels`' order; a cycle among the milestones is `board_levels`' `DependencyCycleError`, raised before any
  milestone is judged.
- A cycle is raised at once and nothing further is judged; shape problems are collected across every judged milestone.
- Not judged: a branch prefix, a base branch, `MilestoneBlockersError`, a claim, a story's open blocker.
- Reads the board once (`roots`) and locates the repository; reads no clock, no git, no run; takes no claim, no lease;
  writes nothing.
- Answer `{"milestones": [{"milestone_id": "<id>", "title": "<title>"}, ...]}` in judged order, `{"milestones": []}`
  when no milestone is open.
- Refusals: `RecordsRefusedError` (unlocatable `repo_dir`); `BoardError`; `MilestoneNotFoundError`;
  `DependencyCycleError`, `CensusOrderError`; `CardShapeError`: one milestone gives exactly `assert_card_shape`'s
  text, several give each text in judged order joined by `"\n"`.
- `ShapeCheckService(records: RunRecords, board: RunsBoard)`, `check(repo_dir: Path, milestone: str | None) ->
  dict[str, object]` in `unlit/modules/runs/application/services/shape_check_service.py`; the service raises and
  builds no envelope.
- No new error type, exit code, event, flag, help text; no change to any existing text.
- Reused unchanged: `assert_card_shape`, `misplaced_cards`, `unchained_subtasks`, `flatten_milestone`,
  `assert_no_blocker_cycles`, `find_milestone`, `board_levels`, `milestone_is_open`, `CardShapeError`, `CardNode`.
  No edit to `domain/errors.py`, `tests/fakes/`, `board_seeds.py` or `builders.py`.
- The service may import only its module's services, logic, domain, ports, contract and `kernel`; no library; never
  `Path.resolve`/`absolute`/`cwd`/`expanduser`, `os.environ`.
- The test is integration tier; it may import `tests/fakes/` and test code under `tests/modules/runs/`.
- Each test is written before its code and fails for the right reason; no test reaches a private name; nothing
  skipped or xfail; no wall-clock assertion.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only.
- Gates green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Never run `git stash` bare; never `pkill`/`killall`; stop a stuck test with `timeout`.

## Review Focus

1. A cycle in a milestone judged **after** a misshapen one must still win, and the shape texts already collected are
   discarded: test 8's first three rows put the misshapen milestone 901 first in level order (Task 2).
2. The board is read with the **located** root, not `repo_dir` as typed: test 12 passes `Path("typed/elsewhere")` and
   asserts `call_dirs == [Path("/repo")]` (Task 1, row "refused" added in Task 2).
3. A one-milestone refusal carries no newline and is byte-equal to `assert_card_shape`'s text: test 2 asserts
   `str(...) == shape_refusal(...)` and `"\n" not in str(...)` (Task 2).
4. With a name, a cycle among **other** milestones is not raised: test 1's row "named, a chained milestone passes
   beside a cycle among other milestones" (Task 1).
5. `milestone=""` is a name, not "every open milestone": test 9's row "the empty name is a name, ambiguous on a board
   of two roots" (Task 1).

## Files

- Create: `unlit/modules/runs/application/services/shape_check_service.py` — `ShapeCheckService`.
- Create: `tests/modules/runs/application/services/test_shape_check_service.py` — the twelve tests.

No pure piece is split to `application/logic/`: the selection is one conditional expression and the join one
expression.

Facts the tests rely on (read from the code, do not change any of it):

- `FakeRunRecords()` (`tests/fakes/fake_run_records.py`) locates every path to `Path("/repo")`, appends each
  `repo_dir` given to `locate` to `located_from`, raises `located` when it is a `RecordsRefusedError`, and appends
  writes only to `journal`.
- `FakeRunsBoard()` (`tests/fakes/fake_runs_board.py`) wraps a `FakeBoardPort` kept as `.board`; `.board.calls` holds
  `("roots", False)` per `roots` call, `.board.call_dirs` the `repo_dir` given, `.board.writes` every write. While
  `down` is true every operation raises `BoardError("the board is down")` before anything is recorded.
- `FakeBoardPort.roots` lists roots by creation order; children are sorted by creation order. A `todo` card blocked by
  an unreleased card reads `blocked`; `flatten_milestone` reads `blocked` as `todo`, and `milestone_is_open` and the
  shape rules treat `blocked` as open. `add_card` does not check that a `blocked_by` id exists.
- `board_seeds.py`: `seed_milestone(board)` adds `MILESTONE` (`a_plan_id(900)`) titled `MILESTONE_TITLE`
  (`"Milestone 3: orchestration"`); `seed_story(board, milestone, n, subtasks=k, status=..., blocked_by=...)` adds
  story `a_plan_id(n)` titled `"Story n"` with a chain of subtasks `a_plan_id(10n+1..10n+k)`;
  `seed_board_milestone(board, n, story, blocked_by=[numbers], status=...)` adds root `a_plan_id(n)` titled
  `"Milestone n"` with one chained story; `seed_misshapen_story(board, milestone, n, shape)` with shape
  `"no subtask"`, `"unchained"` or `"deep card"`; `seed_misshapen_board_milestone(board, n, story, shape,
  blocked_by=[numbers])` adds an open root titled `"Milestone n"` with one misshapen story; `shape_problem(n, shape)`
  and `shape_refusal(milestone_id, title, *problems)` give the exact texts `assert_card_shape` raises.
- `find_milestone` texts: no match `no milestone card matching "<needle>" — root cards are: <titles joined by ", ">`;
  several `ambiguous milestone "<needle>" — matches: <titles joined by ", ">`. `""` is a substring of every title.
- `order_siblings` text: `census: <k> card(s) could not be ordered — cyclic blocked_by among siblings: <ids joined by
  ", ">`, ids in input (creation) order. `board_levels` text: `dag: dependency cycle among milestones #<id>, #<id>`,
  the unplaced roots in input order.
- Ruff (`ruff.toml`): line length 140; parametrize names as one comma-separated string, values a list, rows tuples
  (`pytest.param` rows are fine); imports sorted (`I`).

---

### Task 1: The answer and its refusals before the judgement

Tests 1, 4, 5, 6, 9, 10, 11 and test 12's row "passes", then the service with locate, one `roots`, the milestone
selection and the answer.

**Files:**
- Create: `tests/modules/runs/application/services/test_shape_check_service.py`
- Create: `unlit/modules/runs/application/services/shape_check_service.py`

**Interfaces:**
- Consumes: `RunRecords.locate(repo_dir: Path) -> Path` (`unlit/modules/runs/application/ports/run_records.py`);
  `RunsBoard.roots(*, repo_dir: Path | None = None) -> list[CardNode]`
  (`unlit/modules/runs/application/ports/runs_board.py`); `find_milestone(roots, needle) -> CardNode`;
  `board_levels(roots) -> list[list[CardNode]]`.
- Produces: `class ShapeCheckService` with `__init__(self, records: RunRecords, board: RunsBoard) -> None` and
  `check(self, repo_dir: Path, milestone: str | None) -> dict[str, object]`, used by Task 2 and by card 05.2.2.2.

- [ ] **Step 1: Confirm the placement**

Run:
```bash
uv run xarch where unlit/modules/runs/application/services/shape_check_service.py
uv run xarch where tests/modules/runs/application/services/test_shape_check_service.py
```
Expected: the first says `application/services/ in module 'runs'`, `libraries: none`; the second says
`test, integration tier`, `fakes: may import tests/fakes/`.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/runs/application/services/test_shape_check_service.py` with exactly:

```python
from collections.abc import Callable
from contextlib import nullcontext
from pathlib import Path

import pytest

from tests.fakes.fake_board_port import FakeBoardPort
from tests.fakes.fake_run_records import FakeRunRecords
from tests.fakes.fake_runs_board import FakeRunsBoard
from tests.modules.runs.application.services.board_seeds import (
    MILESTONE,
    MILESTONE_TITLE,
    seed_board_milestone,
    seed_milestone,
    seed_misshapen_story,
    seed_story,
)
from tests.modules.runs.builders import a_plan_id
from unlit.modules.runs.application.services.shape_check_service import ShapeCheckService
from unlit.modules.runs.domain.errors import BoardError, MilestoneNotFoundError, RecordsRefusedError

M1, M2, M3 = a_plan_id(901), a_plan_id(902), a_plan_id(903)
LOCATED = Path("/repo")
TYPED = Path("typed/elsewhere")
NOT_A_FOLDER = RecordsRefusedError(
    "RepoDirError", "--repo-dir 'typed/elsewhere' is not a directory (resolved to /nowhere/typed/elsewhere)",
)


def a_board(seed: Callable[[FakeBoardPort], None]) -> FakeRunsBoard:
    board = FakeRunsBoard()
    seed(board.board)
    return board


def an_empty_board(board: FakeBoardPort) -> None:
    pass


def a_chained_milestone(board: FakeBoardPort) -> None:
    seed_milestone(board)
    seed_story(board, MILESTONE, 1, subtasks=2)


def a_chained_milestone_beside_a_milestone_cycle(board: FakeBoardPort) -> None:
    a_chained_milestone(board)
    seed_board_milestone(board, 902, 2, blocked_by=[903])
    seed_board_milestone(board, 903, 3, blocked_by=[902])


def three_open_milestones_the_first_blocked_by_the_last(board: FakeBoardPort) -> None:
    seed_board_milestone(board, 901, 1, blocked_by=[903])
    seed_board_milestone(board, 902, 2)
    seed_board_milestone(board, 903, 3)


def a_done_and_a_canceled_misshapen_milestone_beside_an_open_one(board: FakeBoardPort) -> None:
    done = board.add_card("Milestone 901", card_id=M1, status="done")
    seed_misshapen_story(board, done, 1, "unchained")
    canceled = board.add_card("Milestone 902", card_id=M2, status="canceled")
    seed_misshapen_story(board, canceled, 2, "no subtask")
    seed_board_milestone(board, 903, 3)


def only_finished_milestones(board: FakeBoardPort) -> None:
    seed_board_milestone(board, 901, 1, status="done")
    seed_board_milestone(board, 902, 2, status="merged")


def two_open_milestones(board: FakeBoardPort) -> None:
    seed_board_milestone(board, 901, 1)
    seed_board_milestone(board, 902, 2)


@pytest.mark.parametrize("seed, milestone", [
    pytest.param(a_chained_milestone, MILESTONE, id="named by its id, a chained milestone passes and is named"),
    pytest.param(a_chained_milestone, "orchestration",
                 id="named by a piece of its title, a chained milestone passes and is named"),
    pytest.param(a_chained_milestone_beside_a_milestone_cycle, MILESTONE,
                 id="named, a chained milestone passes beside a cycle among other milestones"),
])
def test_a_well_shaped_milestone_passes_and_is_named(seed, milestone):
    service = ShapeCheckService(FakeRunRecords(), a_board(seed))

    assert service.check(TYPED, milestone) == {"milestones": [{"milestone_id": MILESTONE, "title": MILESTONE_TITLE}]}


def test_no_name_judges_every_open_milestone_in_level_order():
    service = ShapeCheckService(FakeRunRecords(), a_board(three_open_milestones_the_first_blocked_by_the_last))

    assert service.check(TYPED, None) == {"milestones": [
        {"milestone_id": M2, "title": "Milestone 902"},
        {"milestone_id": M3, "title": "Milestone 903"},
        {"milestone_id": M1, "title": "Milestone 901"},
    ]}


def test_no_name_skips_a_milestone_that_is_not_open():
    service = ShapeCheckService(FakeRunRecords(), a_board(a_done_and_a_canceled_misshapen_milestone_beside_an_open_one))

    assert service.check(TYPED, None) == {"milestones": [{"milestone_id": M3, "title": "Milestone 903"}]}


@pytest.mark.parametrize("seed", [
    pytest.param(an_empty_board, id="an empty board passes with no milestone"),
    pytest.param(only_finished_milestones, id="a board of finished milestones passes with no milestone"),
])
def test_a_board_with_no_open_milestone_passes_with_none(seed):
    service = ShapeCheckService(FakeRunRecords(), a_board(seed))

    assert service.check(TYPED, None) == {"milestones": []}


@pytest.mark.parametrize("seed, milestone, text", [
    pytest.param(a_chained_milestone, "nothing like it",
                 'no milestone card matching "nothing like it" — root cards are: Milestone 3: orchestration',
                 id="a name that matches no root is refused"),
    pytest.param(two_open_milestones, "Milestone 90",
                 'ambiguous milestone "Milestone 90" — matches: Milestone 901, Milestone 902',
                 id="a piece of two titles is refused as ambiguous"),
    pytest.param(two_open_milestones, "",
                 'ambiguous milestone "" — matches: Milestone 901, Milestone 902',
                 id="the empty name is a name, ambiguous on a board of two roots"),
])
def test_a_name_that_matches_no_milestone_or_several_is_refused(seed, milestone, text):
    service = ShapeCheckService(FakeRunRecords(), a_board(seed))

    with pytest.raises(MilestoneNotFoundError) as caught:
        service.check(TYPED, milestone)

    assert str(caught.value) == text


def test_a_repository_that_cannot_be_located_is_refused_before_the_board_is_read():
    board = a_board(a_chained_milestone)
    service = ShapeCheckService(FakeRunRecords(located=NOT_A_FOLDER), board)

    with pytest.raises(RecordsRefusedError) as caught:
        service.check(TYPED, None)

    assert caught.value is NOT_A_FOLDER
    assert board.board.calls == []


def test_a_board_that_is_down_is_its_own_refusal():
    board = a_board(a_chained_milestone)
    board.down = True
    records = FakeRunRecords()

    with pytest.raises(BoardError) as caught:
        ShapeCheckService(records, board).check(TYPED, MILESTONE)

    assert (str(caught.value), records.located_from, board.board.calls) == ("the board is down", [TYPED], [])


@pytest.mark.parametrize("seed, outcome", [
    pytest.param(a_chained_milestone, nullcontext(), id="a passing check reads the board once and writes nothing"),
])
def test_a_check_reads_the_board_once_and_writes_nothing(seed, outcome):
    board = a_board(seed)
    records = FakeRunRecords()

    with outcome:
        ShapeCheckService(records, board).check(TYPED, None)

    assert (board.board.calls, board.board.call_dirs, board.board.writes, records.journal) == (
        [("roots", False)], [LOCATED], [], [],
    )
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/runs/application/services/test_shape_check_service.py -q`
Expected: collection error, `ModuleNotFoundError: No module named
'unlit.modules.runs.application.services.shape_check_service'`.

- [ ] **Step 4: Write the minimal implementation**

Create `unlit/modules/runs/application/services/shape_check_service.py` with exactly:

```python
from pathlib import Path

from unlit.modules.runs.application.logic.board_levels import board_levels
from unlit.modules.runs.application.logic.find_milestone import find_milestone
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard


class ShapeCheckService:
    """Names the milestones a card run would judge, through the run records and the board; it changes nothing."""

    def __init__(self, records: RunRecords, board: RunsBoard) -> None:
        self._records = records
        self._board = board

    def check(self, repo_dir: Path, milestone: str | None) -> dict[str, object]:
        """The milestones judged in the repository `repo_dir` (as typed): the one `milestone` names (its id, its title
        or a piece of its title, whatever its status), or with `milestone` `None` every open milestone of the board in
        its levels' order. The empty string is a name.

        Refused in this order: the records' refusal to locate `repo_dir` (`RecordsRefusedError`, raised as it is,
        before the board is read); `BoardError` from the board's roots; `MilestoneNotFoundError` when the name matches
        no root or several; with no name, `DependencyCycleError` for a cycle among the open milestones' blockers.
        Answers `{"milestones": [{"milestone_id": <id>, "title": <title>}, ...]}` in judged order, `[]` when no
        milestone is open. Reads the board once, with the located repository; writes nothing.
        """
        root = self._records.locate(repo_dir)
        roots = self._board.roots(repo_dir=root)
        judged = (
            [find_milestone(roots, milestone)]
            if milestone is not None
            else [node for level in board_levels(roots) for node in level]
        )
        return {"milestones": [{"milestone_id": node.id, "title": node.title} for node in judged]}
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/runs/application/services/test_shape_check_service.py -q`
Expected: `13 passed`.

- [ ] **Step 6: Lint and architecture check**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean. Fix any finding by its `fix:` line (never loosen a rule).

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/services/shape_check_service.py \
        tests/modules/runs/application/services/test_shape_check_service.py
git commit -m "runs: the shape check service names the milestones it would judge"
```

---

### Task 2: The judgement

Tests 2, 3, 7, 8 and test 12's row "refused", then `flatten_milestone`, `assert_no_blocker_cycles` and
`assert_card_shape` per judged milestone, with the collection and the join. Then all three gates.

**Files:**
- Modify: `tests/modules/runs/application/services/test_shape_check_service.py` (imports, constants, new seeds, new
  tests, one new row of test 12)
- Modify: `unlit/modules/runs/application/services/shape_check_service.py` (whole file replaced below)

**Interfaces:**
- Consumes: Task 1's `ShapeCheckService(records, board).check(repo_dir, milestone)`;
  `flatten_milestone(root: CardNode) -> Census` (`census.stories: list[StoryPlan]`);
  `assert_no_blocker_cycles(stories: list[StoryPlan]) -> None`; `assert_card_shape(milestone: CardNode, only: str |
  None = None) -> None`; `CardShapeError(message)`.
- Produces: the final `check` contract of the spec, section 3.1, unchanged signature.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/application/services/test_shape_check_service.py`:

1a. Replace the whole import block and the constants (from the first line down to and including `NOT_A_FOLDER = ...`)
with:

```python
from collections.abc import Callable
from contextlib import nullcontext
from pathlib import Path

import pytest

from tests.fakes.fake_board_port import FakeBoardPort
from tests.fakes.fake_run_records import FakeRunRecords
from tests.fakes.fake_runs_board import FakeRunsBoard
from tests.modules.runs.application.services.board_seeds import (
    MILESTONE,
    MILESTONE_TITLE,
    seed_board_milestone,
    seed_milestone,
    seed_misshapen_board_milestone,
    seed_misshapen_story,
    seed_story,
    shape_problem,
    shape_refusal,
)
from tests.modules.runs.builders import a_plan_id
from unlit.modules.runs.application.services.shape_check_service import ShapeCheckService
from unlit.modules.runs.domain.errors import (
    BoardError,
    CardShapeError,
    CensusOrderError,
    DependencyCycleError,
    MilestoneNotFoundError,
    RecordsRefusedError,
)

M1, M2, M3, M4, M5 = a_plan_id(901), a_plan_id(902), a_plan_id(903), a_plan_id(904), a_plan_id(905)
LOCATED = Path("/repo")
TYPED = Path("typed/elsewhere")
NOT_A_FOLDER = RecordsRefusedError(
    "RepoDirError", "--repo-dir 'typed/elsewhere' is not a directory (resolved to /nowhere/typed/elsewhere)",
)
```

1b. Directly after the function `two_open_milestones`, add these seeds:

```python
def a_chained_milestone_with(*shapes: tuple[int, str]) -> Callable[[FakeBoardPort], None]:
    def seed(board: FakeBoardPort) -> None:
        a_chained_milestone(board)
        for n, shape in shapes:
            seed_misshapen_story(board, MILESTONE, n, shape)

    return seed


def a_finished_misshapen_and_a_finished_chained_milestone(board: FakeBoardPort) -> None:
    finished = board.add_card("Milestone 904", card_id=M4, status="done")
    seed_misshapen_story(board, finished, 4, "unchained")
    seed_board_milestone(board, 905, 5, status="done")


def two_misshapen_milestones_around_a_chained_one(board: FakeBoardPort) -> None:
    seed_misshapen_board_milestone(board, 901, 1, "unchained", blocked_by=[902])
    seed_board_milestone(board, 902, 2, blocked_by=[903])
    seed_misshapen_board_milestone(board, 903, 3, "deep card")


def a_misshapen_milestone_then_one_whose_stories_cycle(board: FakeBoardPort) -> None:
    seed_misshapen_board_milestone(board, 901, 1, "unchained")
    cyclic = board.add_card("Milestone 902", card_id=M2, blocked_by=[M1])
    seed_story(board, cyclic, 5, blocked_by=[a_plan_id(6)])
    seed_story(board, cyclic, 6, blocked_by=[a_plan_id(5)])


def a_misshapen_milestone_then_one_whose_story_blocks_itself(board: FakeBoardPort) -> None:
    seed_misshapen_board_milestone(board, 901, 1, "unchained")
    cyclic = board.add_card("Milestone 902", card_id=M2, blocked_by=[M1])
    seed_story(board, cyclic, 5, blocked_by=[a_plan_id(5)])


def a_misshapen_milestone_then_a_misshapen_story_whose_subtasks_cycle(board: FakeBoardPort) -> None:
    seed_misshapen_board_milestone(board, 901, 1, "unchained")
    cyclic = board.add_card("Milestone 902", card_id=M2, blocked_by=[M1])
    story = seed_misshapen_story(board, cyclic, 4, "deep card")
    board.add_card("Story 4 subtask 2", parent_id=story, card_id=a_plan_id(42), blocked_by=[a_plan_id(43)])
    board.add_card("Story 4 subtask 3", parent_id=story, card_id=a_plan_id(43), blocked_by=[a_plan_id(42)])


def a_misshapen_milestone_beside_two_that_block_each_other(board: FakeBoardPort) -> None:
    seed_misshapen_board_milestone(board, 901, 1, "unchained")
    seed_board_milestone(board, 902, 2, blocked_by=[903])
    seed_board_milestone(board, 903, 3, blocked_by=[902])
```

1c. Directly after `test_a_well_shaped_milestone_passes_and_is_named`, add:

```python
@pytest.mark.parametrize("seed, problems", [
    pytest.param(a_chained_milestone_with((4, "no subtask")), (shape_problem(4, "no subtask"),),
                 id="a story with no subtask is refused with the run's own text"),
    pytest.param(a_chained_milestone_with((4, "unchained")), (shape_problem(4, "unchained"),),
                 id="an unchained subtask is refused with the run's own text"),
    pytest.param(a_chained_milestone_with((4, "deep card")), (shape_problem(4, "deep card"),),
                 id="a card under a subtask is refused with the run's own text"),
    pytest.param(a_chained_milestone_with((4, "deep card"), (5, "unchained")),
                 (shape_problem(4, "deep card"), shape_problem(5, "unchained")),
                 id="two misshapen stories of one milestone are one line naming both"),
])
def test_a_misshapen_milestone_is_refused_with_the_runs_own_text(seed, problems):
    service = ShapeCheckService(FakeRunRecords(), a_board(seed))

    with pytest.raises(CardShapeError) as caught:
        service.check(TYPED, MILESTONE)

    assert str(caught.value) == shape_refusal(MILESTONE, MILESTONE_TITLE, *problems)
    assert "\n" not in str(caught.value)


def test_a_named_finished_milestone_is_still_judged():
    service = ShapeCheckService(FakeRunRecords(), a_board(a_finished_misshapen_and_a_finished_chained_milestone))

    with pytest.raises(CardShapeError) as caught:
        service.check(TYPED, M4)

    assert str(caught.value) == shape_refusal(M4, "Milestone 904", shape_problem(4, "unchained"))
    assert service.check(TYPED, M5) == {"milestones": [{"milestone_id": M5, "title": "Milestone 905"}]}
```

1d. Directly after `test_a_board_with_no_open_milestone_passes_with_none`, add:

```python
def test_every_misshapen_milestone_is_in_the_one_refusal():
    service = ShapeCheckService(FakeRunRecords(), a_board(two_misshapen_milestones_around_a_chained_one))

    with pytest.raises(CardShapeError) as caught:
        service.check(TYPED, None)

    assert str(caught.value) == "\n".join([
        shape_refusal(M3, "Milestone 903", shape_problem(3, "deep card")),
        shape_refusal(M1, "Milestone 901", shape_problem(1, "unchained")),
    ])


@pytest.mark.parametrize("seed, error, text", [
    pytest.param(a_misshapen_milestone_then_one_whose_stories_cycle, CensusOrderError,
                 "census: 2 card(s) could not be ordered — cyclic blocked_by among siblings: "
                 f"{a_plan_id(5)}, {a_plan_id(6)}",
                 id="a cycle among the stories wins over a misshapen milestone judged before it"),
    pytest.param(a_misshapen_milestone_then_one_whose_story_blocks_itself, CensusOrderError,
                 f"census: 1 card(s) could not be ordered — cyclic blocked_by among siblings: {a_plan_id(5)}",
                 id="a story blocking itself is a census cycle that wins over a misshapen milestone judged before it"),
    pytest.param(a_misshapen_milestone_then_a_misshapen_story_whose_subtasks_cycle, CensusOrderError,
                 "census: 2 card(s) could not be ordered — cyclic blocked_by among siblings: "
                 f"{a_plan_id(42)}, {a_plan_id(43)}",
                 id="a cycle among a story's subtasks wins over a misshapen milestone judged before it"),
    pytest.param(a_misshapen_milestone_beside_two_that_block_each_other, DependencyCycleError,
                 f"dag: dependency cycle among milestones #{M2}, #{M3}",
                 id="a cycle among the milestones is raised before any milestone is judged"),
])
def test_a_cycle_is_raised_at_once_whatever_else_is_misshapen(seed, error, text):
    service = ShapeCheckService(FakeRunRecords(), a_board(seed))

    with pytest.raises(error) as caught:
        service.check(TYPED, None)

    assert str(caught.value) == text
```

1e. Replace the decorator of `test_a_check_reads_the_board_once_and_writes_nothing` (its body stays) with:

```python
@pytest.mark.parametrize("seed, outcome", [
    pytest.param(a_chained_milestone, nullcontext(), id="a passing check reads the board once and writes nothing"),
    pytest.param(a_chained_milestone_with((4, "unchained")), pytest.raises(CardShapeError),
                 id="a refused check reads the board once and writes nothing"),
])
```

- [ ] **Step 2: Run the tests to verify they fail for the right reason**

Run: `timeout 300 uv run pytest tests/modules/runs/application/services/test_shape_check_service.py -q`
Expected: failures, each because the service does not judge yet:
- `test_a_misshapen_milestone_is_refused_with_the_runs_own_text` (4 rows), `test_a_named_finished_milestone_is_still_judged`,
  `test_every_misshapen_milestone_is_in_the_one_refusal`, `test_a_check_reads_the_board_once_and_writes_nothing[a refused …]`:
  `Failed: DID NOT RAISE <class '...CardShapeError'>`;
- `test_a_cycle_is_raised_at_once_whatever_else_is_misshapen`: the three `CensusOrderError` rows `DID NOT RAISE`; the
  `DependencyCycleError` row **passes** already (it is `board_levels`' refusal, built in Task 1).
In all `10 failed, 14 passed`; every Task 1 test still passes. Any other failure (an import error, a seed's `AssertionError`) is a mistake in the
step above: fix it before going on.

- [ ] **Step 3: Write the implementation**

Replace the whole of `unlit/modules/runs/application/services/shape_check_service.py` with:

```python
from pathlib import Path

from unlit.modules.runs.application.logic.assert_card_shape import assert_card_shape
from unlit.modules.runs.application.logic.assert_no_blocker_cycles import assert_no_blocker_cycles
from unlit.modules.runs.application.logic.board_levels import board_levels
from unlit.modules.runs.application.logic.find_milestone import find_milestone
from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.domain.errors import CardShapeError


class ShapeCheckService:
    """Judges milestones by the rules a card run refuses a misshapen milestone by, through the run records and the
    board; it changes nothing."""

    def __init__(self, records: RunRecords, board: RunsBoard) -> None:
        self._records = records
        self._board = board

    def check(self, repo_dir: Path, milestone: str | None) -> dict[str, object]:
        """Judge the milestones of the repository `repo_dir` (as typed): the one `milestone` names (its id, its title or
        a piece of its title, whatever its status), or with `milestone` `None` every open milestone of the board in
        its levels' order. The empty string is a name.

        Refused in this order, the first refusal raised at once: the records' refusal to locate `repo_dir`
        (`RecordsRefusedError`, raised as it is, before the board is read); `BoardError` from the board's roots;
        `MilestoneNotFoundError` when the name matches no root or several; with no name, `DependencyCycleError` for a
        cycle among the open milestones' blockers, before any milestone is judged. Then each milestone, in judged
        order: `CensusOrderError` for a cycle among its stories or among a story's subtasks; `DependencyCycleError`
        for a cycle among its stories' blockers. A cycle wins over every shape problem, found before it or after it.
        Shape problems are collected across every judged milestone: when there is one, `CardShapeError` whose text is
        each misshapen milestone's `assert_card_shape` text, in judged order, joined by a newline, so one milestone
        gives exactly its own text.

        Answers `{"milestones": [{"milestone_id": <id>, "title": <title>}, ...]}` in judged order, `[]` when no
        milestone is open. Reads the board once, with the located repository; writes nothing.
        """
        root = self._records.locate(repo_dir)
        roots = self._board.roots(repo_dir=root)
        judged = (
            [find_milestone(roots, milestone)]
            if milestone is not None
            else [node for level in board_levels(roots) for node in level]
        )
        refusals: list[str] = []
        for node in judged:
            census = flatten_milestone(node)
            assert_no_blocker_cycles(census.stories)
            try:
                assert_card_shape(node)
            except CardShapeError as error:
                refusals.append(str(error))
        if refusals:
            raise CardShapeError("\n".join(refusals))
        return {"milestones": [{"milestone_id": node.id, "title": node.title} for node in judged]}
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/runs/application/services/test_shape_check_service.py -q`
Expected: `24 passed`.

- [ ] **Step 5: Run the three gates**

Run:
```bash
timeout 1800 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all three green. Fix any finding by its `fix:` line; never loosen a rule, skip a test or touch a reused
function.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/services/shape_check_service.py \
        tests/modules/runs/application/services/test_shape_check_service.py
git commit -m "runs: the shape check service judges each milestone as a card run would"
```

In the card's report, say that the row "stories' blockers" of test 8 expects `CensusOrderError`, not the
`DependencyCycleError` design l. 146 names, because `flatten_milestone` meets every story cycle first (spec,
section 6).

---

## Self-review (against the spec)

- Section 1 constraints → Global Constraints; each is held by a task: selection and refusals before judgement (Task 1),
  per-milestone order and collection (Task 2), reads once/writes nothing (test 12, both rows).
- Section 3.1 steps 1–5 → Task 1 Step 4 (steps 1, 2, 3, 5's answer) and Task 2 Step 3 (steps 4, 5's refusal). Only
  `CardShapeError` is caught; the raised error is a new one, raised outside the `except`.
- Section 3.2 docstrings → both versions of the file; the final one lists every refusal in order, the answer and
  "reads the board once, writes nothing".
- Section 4 table → tests 10 (records), 11 (board down), 9 (name), 8 row 4 (milestone cycle), 8 rows 1–3 (census
  cycle), 2 (one misshapen), 7 (several), 1/4/5/6 (answer).
- Section 5 tests 1–12 → all present, names verbatim; test 12 split across the tasks as section 7 asks.
- Section 5.1 seeds → test 8's four seeds, the misshapen milestone first in level order in rows 1–3.
- Section 6 → test 8 row 2 expects `CensusOrderError`; the service still calls `assert_no_blocker_cycles`.
- Review Focus 1–5 → each line names its test and task.

---

## The spec

# 05.2.2.1 runs: the shape check service

Card `fe4c68e5`, the first subtask of story S2 ("The check command", `963c6291`) of milestone M05.2 ("card rules").
The parent design is `docs/superpowers/specs/2026-12-08-phase-05-card-rules-design.md`, cited below as "design l. N";
the milestone plan is `docs/superpowers/plans/2026-12-08-phase-05-card-rules.md`, cited as "plan l. N".

This card adds one service and its integration tests. Nothing calls the service yet: card 05.2.2.2 does (design
l. 254-256, l. 264-265).

Where the card, the design and the code meet, they agree, with one exception settled by the code (section 6): a cycle
among the stories' blockers is always found by `flatten_milestone` first, so `assert_no_blocker_cycles` never raises
after it, and the plan's row "stories' blockers" can only expect `CensusOrderError`.

## 1. Inherited constraints

| Constraint | Source |
|---|---|
| Per judged milestone, in this order: `CensusOrderError` from `flatten_milestone`; `DependencyCycleError` from `assert_no_blocker_cycles` over its stories; `CardShapeError` from `assert_card_shape`, the same texts as `run --milestone <it> --dry-run` | design l. 142-147 |
| A named milestone is judged whatever its status; with no name, the open milestones (`milestone_is_open`) in `board_levels`' order, and a cycle among the milestones is `board_levels`' `DependencyCycleError`, raised before any milestone is judged | design l. 149-153 |
| A cycle is raised at once and nothing further is judged; shape problems are collected across every judged milestone | design l. 155-156 |
| Not judged: a branch prefix, a base branch, `MilestoneBlockersError`, a claim, a story's open blocker | design l. 158-159 |
| Reads the board once (`roots`, each root with its whole subtree) and locates the repository; reads no clock, no git, no run; takes no claim, no lease; writes nothing | design l. 159-161; design l. 219-220 |
| Answer `{"milestones": [{"milestone_id": "<id>", "title": "<title>"}, ...]}` in judged order, `[]` when no milestone is open | design l. 165-171 |
| Refusals: the store's (unlocatable `repo_dir`, as for `reset`); `BoardError`; `MilestoneNotFoundError` (`find_milestone`'s); `DependencyCycleError`, `CensusOrderError`; `CardShapeError`: one milestone gives exactly `assert_card_shape`'s text, several give each text in judged order joined by a newline | design l. 173-181 |
| `ShapeCheckService(records: RunRecords, board: RunsBoard)`, `check(repo_dir: Path, milestone: str \| None) -> dict[str, object]` in `unlit/modules/runs/application/services/shape_check_service.py`; the service raises and builds no envelope | design l. 193, l. 201-202 |
| No new error type, exit code, event, flag, help text; no change to any existing text | design l. 217-221; card |
| Integration test file `tests/modules/runs/application/services/test_shape_check_service.py`, over `FakeRunsBoard` and `FakeRunRecords`, with the twelve tests the plan names | design l. 234; plan l. 66-91 |
| Reused unchanged: `assert_card_shape`, `misplaced_cards`, `unchained_subtasks`, `flatten_milestone`, `assert_no_blocker_cycles`, `find_milestone`, `board_levels`, `milestone_is_open`, `CardShapeError`, `CardNode` | card |
| Placement (`uv run xarch where`, run on both paths by the explorer): the service in `application/services/` of `runs` (may import its module's services, logic, domain, ports, contract and `kernel`; no library; no `Path.resolve`/`absolute`/`cwd`/`expanduser`, no `os.environ`); the test in the integration tier (may import `tests/fakes/` and test code under `tests/modules/runs/`) | `AGENTS.md`; explore |
| A refusal's or an answer's test is written before its code and fails for the right reason; no test reaches a private name; nothing skipped or xfail; no wall-clock assertion | design l. 241; `CLAUDE.md`; card |
| No `#` comments in `unlit/` or `tests/`; docstrings state the contract only | `CLAUDE.md` |
| Gates green when the card ends: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` | `CLAUDE.md`; card |

## 2. Scope

In scope:

1. `unlit/modules/runs/application/services/shape_check_service.py` (new): `ShapeCheckService`.
2. `tests/modules/runs/application/services/test_shape_check_service.py` (new): section 5.

No pure piece is split out to `application/logic/`: the service's only own decision is the newline join of the
collected texts, one expression. If the implementer finds the selection-and-judgement body grows past what one method
reads plainly, a pure function `shape_check(roots, milestone) -> list[CardNode]` (the judged milestones) may go to
`application/logic/shape_check.py` with a unit test in `tests/modules/runs/application/logic/test_shape_check.py`
(run `uv run xarch where` on both paths first); the service tests below stay as they are either way.

Out of scope:

- `CheckShape`, `ShapeChecked`, `CheckRefused`, `CheckResult`, `RunsController.check`, the wiring in
  `unlit/bootstrap/app.py` and the tests' controller helper (card 05.2.2.2; design l. 194-196, l. 199-202).
- The command `unlit/cli/commands/check.py`, its registration, the root help, the replay's help pin and the
  deviations' help section (card 05.2.2.3; design l. 197, l. 204-213).
- The card run's refusal and `CardPreflightService` (card 05.2.1.1; design section 3).
- `README.md` and every other doc (card 05.2.3.1; design l. 268).
- Acceptance tests (`tests/acceptance/test_check.py`; cards 05.2.2.3 and later; design l. 238).
- Any edit to the reused functions or their texts, to `domain/errors.py`, to `tests/fakes/`, to `board_seeds.py`
  or `builders.py`. A seed the tests need and `board_seeds.py` lacks lives in the new test file.
- Everything of design section 9 (l. 301-308): a blocker outside a subtask's story refused for itself, short-id
  uniqueness, a rule that needs judgement, a check at `add` or `block` time, a resumed card run judged, a `--story` or
  `--card` form of `check`, a structured list of problems, a warning that is not a refusal.

## 3. The service

```python
class ShapeCheckService:
    def __init__(self, records: RunRecords, board: RunsBoard) -> None: ...
    def check(self, repo_dir: Path, milestone: str | None) -> dict[str, object]: ...
```

The constructor takes exactly these two ports: no `Clock`, no git port, no run reader. That is how "no clock, no
git, no run" holds.

### 3.1 Behavior of `check`, in order

1. **Locate.** `root = records.locate(repo_dir)`. A `RecordsRefusedError` propagates unchanged; the board is not read.
2. **Read the board once.** `roots = board.roots(repo_dir=root)`, with the located `root`, not `repo_dir` as typed. A
   `BoardError` propagates unchanged. No other board operation (`tree`, `show`, comments, lock) is called.
3. **Pick the judged milestones.**
   - `milestone is not None`: `[find_milestone(roots, milestone)]`. `MilestoneNotFoundError` propagates (no match, or
     an ambiguous substring). The milestone's own status is not read: a `done`, `merged`, `canceled` or `archived`
     root named by the caller is judged. `board_levels` is not called, so a cycle among other milestones does not
     matter.
   - `milestone is None`: the levels of `board_levels(roots)` flattened, level after level, each level in its own
     order. A milestone that `milestone_is_open` refuses is absent. A cycle among the open milestones' blockers raises
     `DependencyCycleError` before any milestone is judged.
   - The empty string is a name, not "no name" (`find_milestone` reads it); only `None` means every open milestone.
4. **Judge each milestone, in judged order.**
   1. `census = flatten_milestone(node)`; a `CensusOrderError` propagates at once.
   2. `assert_no_blocker_cycles(census.stories)`; a `DependencyCycleError` propagates at once.
   3. `assert_card_shape(node)`; a `CardShapeError` is caught and its `str` appended to a list; the next milestone is
      judged. Only `CardShapeError` is caught: anything else `assert_card_shape` raises (a `CensusOrderError` from
      `unchained_subtasks`) propagates.
   A cycle met in a later milestone wins over shape problems already collected from earlier ones: they are discarded
   with the exception.
5. **Answer or refuse.**
   - At least one text collected: `raise CardShapeError("\n".join(texts))`. One text gives exactly that text, with no
     trailing newline. The raised error is a new `CardShapeError`, not the caught one re-raised.
   - None: `return {"milestones": [{"milestone_id": node.id, "title": node.title} for node in judged]}`, the keys
     exactly these two, the values as the cards carry them, in judged order; `{"milestones": []}` when no milestone is
     open.

The service writes nothing: no record, checkpoint, claim, lease, board write, comment or event. The only records call
is `locate`; the only board call is one `roots`.

### 3.2 Docstrings

The class docstring states what the service judges and that it changes nothing. The `check` docstring lists, in the
order above, the refusals (`RecordsRefusedError`, `BoardError`, `MilestoneNotFoundError`, `DependencyCycleError` among
milestones, then per milestone `CensusOrderError`, `DependencyCycleError`, and the collected `CardShapeError` with its
join), the answer's shape, and "reads the board once, writes nothing". No history, no comparison with `am`, no
implementation detail beyond the contract. Model: `ResetService.reset`'s docstring
(`unlit/modules/runs/application/services/reset_service.py:25-37`).

## 4. Error paths, summarized

| Input | Outcome | Board calls |
|---|---|---|
| `repo_dir` the records refuse | `RecordsRefusedError`, as given | none |
| board down | `BoardError("the board is down")` | none recorded (the fake raises before recording) |
| name matches no root, or several by substring | `MilestoneNotFoundError` with `find_milestone`'s text | one `roots` |
| no name, open milestones cycle | `DependencyCycleError("dag: dependency cycle among milestones #…")` | one `roots` |
| a judged milestone whose stories cycle, or whose story's subtasks cycle | `CensusOrderError` with `order_siblings`' text, whatever else is misshapen, before or after it | one `roots` |
| one judged milestone misshapen | `CardShapeError`, text equal to `assert_card_shape(node)`'s | one `roots` |
| several misshapen | `CardShapeError`, the texts in judged order joined by `"\n"` | one `roots` |
| all well shaped | `{"milestones": [...]}` | one `roots` |

## 5. Tests

All in `tests/modules/runs/application/services/test_shape_check_service.py`, **integration tier**: the folder
mirrors `application/services/`, and each test drives the real service over the fakes of its two ports, as the
sibling service tests do (`test_reset_service.py`, `test_dry_run_service.py`). Standalone tests are named for their
outcome; a parametrized test's rows are `pytest.param(..., id="<the outcome>")` with no branch in the body
(`docs/project/testing.md` §5.2, §5.3, §8.2).

Shared arrangement: `board = FakeRunsBoard()`, seeded through `board.board` with the helpers of
`tests/modules/runs/application/services/board_seeds.py` (`seed_milestone`, `seed_story`, `seed_board_milestone`,
`seed_misshapen_story`, `seed_misshapen_board_milestone`, `shape_problem`, `shape_refusal`, `MILESTONE`,
`MILESTONE_TITLE`) and `a_plan_id` from `tests/modules/runs/builders.py`; `records = FakeRunRecords()` (located
`Path("/repo")`); the service is `ShapeCheckService(records, board)`. Expected refusal texts come from `shape_refusal`
and `shape_problem`, the same texts `assert_card_shape` gives for that tree (the dry-run tests pin them the same way).

For a misshapen *finished* milestone (tests 3 and 5), no helper takes a status: add the root with
`board.board.add_card(..., status="done")`, then `seed_misshapen_story` under it. The story stays `todo`: the rules
report no missing subtask and no unchained subtask of a finished story, so a `done` story would make the test vacuous.

| # | Test | Proves |
|---|---|---|
| 1 | `test_a_well_shaped_milestone_passes_and_is_named` | a named chained milestone answers `{"milestones": [{"milestone_id": MILESTONE, "title": MILESTONE_TITLE}]}`; named by id and by a title substring give the same answer (two rows) |
| 2 | `test_a_misshapen_milestone_is_refused_with_the_runs_own_text` | rows "no subtask", "unchained", "deep card": `CardShapeError` whose `str` equals `shape_refusal(MILESTONE, MILESTONE_TITLE, shape_problem(n, shape))`; one row with two misshapen stories in one milestone gives one line naming both, `has 2 problem(s)`, and no newline |
| 3 | `test_a_named_finished_milestone_is_still_judged` | a `done` milestone whose story is misshapen, named, is refused with its text; a `done` well-shaped one, named, passes and is named |
| 4 | `test_no_name_judges_every_open_milestone_in_level_order` | three open milestones where the first-created is blocked by the last: the answer lists them in `board_levels`' order, not creation order |
| 5 | `test_no_name_skips_a_milestone_that_is_not_open` | with no name, a `done` milestone that is misshapen and a `canceled` one are absent from the answer and not refused |
| 6 | `test_a_board_with_no_open_milestone_passes_with_none` | an empty board and a board of only finished milestones both answer `{"milestones": []}` (two rows) |
| 7 | `test_every_misshapen_milestone_is_in_the_one_refusal` | two open misshapen milestones and one well-shaped one between them: one `CardShapeError` whose `str` is the two `shape_refusal` texts in level order joined by `"\n"` |
| 8 | `test_a_cycle_is_raised_at_once_whatever_else_is_misshapen` | rows (see 5.1): stories' order → `CensusOrderError`; stories' blockers → `CensusOrderError` (section 6); a story's subtasks → `CensusOrderError`; the milestones → `DependencyCycleError`; each on a board that also holds a misshapen open milestone (in the first three rows judged **before** the cycle; in the milestones row never judged), so the error type and its text (matched) prove the cycle wins |
| 9 | `test_a_name_that_matches_no_milestone_or_several_is_refused` | rows: a name matching no root; a substring matching two roots: `MilestoneNotFoundError` with `find_milestone`'s text |
| 10 | `test_a_repository_that_cannot_be_located_is_refused_before_the_board_is_read` | `FakeRunRecords(located=RecordsRefusedError("RepoDirError", …))`: that very error is raised and `board.board.calls == []` |
| 11 | `test_a_board_that_is_down_is_its_own_refusal` | `board.down = True`: `BoardError` with `"the board is down"`; `records.located_from == [the repo_dir given]` |
| 12 | `test_a_check_reads_the_board_once_and_writes_nothing` | after a passing check and after a `CardShapeError` refusal (two rows): `board.board.calls == [("roots", False)]`, `board.board.call_dirs == [Path("/repo")]` (the located root, while the caller passed another path), `board.board.writes == []`, `records.journal == []` |

### 5.1 Row 8, the seeds

Each row seeds a misshapen open milestone, then the cycle:

- **stories' order**: a second milestone (blocked by the first, so it is judged after it) whose two stories block each
  other. Expect `CensusOrderError`, text matching `cyclic blocked_by among siblings: <s1>, <s2>`.
- **stories' blockers**: a second milestone with one story that blocks itself. Expect `CensusOrderError` (section 6),
  text matching `cyclic blocked_by among siblings: <s>`.
- **a story's subtasks**: a second milestone whose story's two subtasks block each other (seed as
  `a_misshapen_story_whose_subtasks_cycle` in `test_dry_run_service.py:270-273`, copied into the new file). Expect
  `CensusOrderError` matching the two subtask ids.
- **the milestones**: two further open milestones that block each other. Expect `DependencyCycleError` matching
  `dag: dependency cycle among milestones`; here no milestone is judged at all.

The first three rows need the misshapen milestone to come first in level order: make the cycle's milestone blocked by
the misshapen one (`seed_board_milestone(..., blocked_by=[n])` or `add_card(..., blocked_by=[...])`).

## 6. Where the code wins over the design

Design l. 146 and the plan's row "stories' blockers" (plan l. 87-88) expect a `DependencyCycleError` from
`assert_no_blocker_cycles`. That cannot happen after `flatten_milestone`: it orders the same live stories with
`order_siblings` over the same live-to-live `blocked_by` edges
(`unlit/modules/runs/application/logic/flatten_milestone.py:35-50`,
`unlit/modules/runs/application/logic/order_siblings.py`), and `order_siblings` raises `CensusOrderError` for any
cycle, a self-block included. The service still calls `assert_no_blocker_cycles`, in the design's place, so it stays
identical to the dry run if either function changes. Row "stories' blockers" asserts what the code raises
(`CensusOrderError`), and the card's report says so. No reused function is changed or mocked to reach the other
outcome. This is not a deviation from `am` (no recording or behavior changes), so `docs/project/engine-deviations.md`
is not touched.

## 7. Plan handoff

The plan for this card follows the writing-plans format; its Global Constraints are section 1, its files are section 2.
Two tasks, each a test cycle:

1. **The answer and its refusals before the judgement**: tests 1, 4, 5, 6, 9, 10, 11, 12 (row "passes") red, then
   the service with locate, one `roots`, the milestone selection and the answer; green.
2. **The judgement**: tests 2, 3, 7, 8, 12 (row "refused") red, then `flatten_milestone`, `assert_no_blocker_cycles`,
   `assert_card_shape` with the collection and the join; green. Then all three gates.

Review Focus the plan should carry (each with its test in the owning task):

- A cycle in a milestone judged after a misshapen one must still win (row 8's seeds put the misshapen one first).
- The board is read with the located root, not `repo_dir` as typed (test 12 passes a path other than `/repo`).
- A one-milestone refusal carries no newline and is byte-equal to `assert_card_shape`'s text (test 2).
- With a name, a cycle among other milestones is not raised (add a row to test 1: the named well-shaped milestone
  beside two open milestones that block each other passes).
- `milestone=""` is a name, not "every open milestone" (add a row to test 9: `""` on a board with two roots is
  `MilestoneNotFoundError`, ambiguous).
<!-- task-pipeline: validated -->
