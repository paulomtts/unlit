# 05.1.3.2 runs: the refusal in the preflights — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Wire the existing `assert_card_shape` into the story census, the milestone preflight and the board preflight, so a milestone, story or board run (fresh or resumed) and the story and board dry runs refuse a misshapen milestone with `CardShapeError` before any claim check, clock read, git refresh, write or launch; then write the deviation.

**Architecture:** Three one-line calls, no new module: `StoryCensusService.story_census` judges its one story (`assert_card_shape(tree, only=story.id)`) after the two cycle checks; `MilestonePreflightService._plan` judges every story (`assert_card_shape(tree)`) in its whole-milestone branch only, after `plan_levels`; `BoardPreflightService.read` judges each open milestone in level order after `milestone_bases`. Everything that reaches those services (story preflight, resumed story run, dry runs, controller) gets the refusal for free; the controller already turns a `ValueError` into `RunRefused`/`ResumeRefused` with the class name. Tests are integration tier, in existing files, sharing four new seeding helpers added to `tests/modules/runs/application/services/board_seeds.py`.

**Tech Stack:** Python 3.13, pytest, ruff, xarch; run everything with `uv run`.

**Spec:** `docs/superpowers/specs/05-1-3-2-runs-the-eff7756a.md` (prepended in full below, after Review Focus and the tasks, under "The spec"). Parent design: `docs/superpowers/specs/2026-12-07-m051-card-shape-rules-design.md`.

## Global Constraints

- Code changes only in `unlit/modules/runs/application/services/{story_census,milestone_preflight,board_preflight}_service.py` (one call each, plus docstrings) and docstrings only in `story_preflight_service.py` and `dry_run_service.py`.
- Do not edit `assert_card_shape`, `misplaced_cards`, `unchained_subtasks`, `CardShapeError`, `order_siblings`, `card_status`, `story_doneness`, `flatten_milestone`, `CardNode`, anything under `unlit/modules/runs/contract/`, `unlit/modules/runs/application/controller.py`, `unlit/cli/`, `reported_errors.py`, `CardPreflightService`, `DryRunService.milestone` (code or docstring), `README.md`, `docs/project/engine-test-map/`, or anything under `tests/scenario/`.
- The refusal text is `assert_card_shape`'s, exactly: `card shape: milestone "<title>" (<id>) has <n> problem(s) — <problem>; <problem> — a run drives the subtasks of a story, in the one order their blocked_by edges give; fix the board and run again` (both dashes U+2014).
- The refusal reaches the caller as `RunRefused(<text>, "CardShapeError")` (`message, kind`) or `ResumeRefused("CardShapeError", <text>)` (`kind, message`).
- No extra check: no story-level cycle check and no `flatten_milestone` in the board preflight; `--card` is not judged; the milestone dry run still previews (card 05.1.3.3).
- Tests: integration tier, only in the existing files named in the tasks plus the helper file `board_seeds.py`; no new file. Tables are `pytest.param(..., id="<sentence>")` rows with no `if`/`for`/`while`/`try` in the test body; no test reaches a private name; nothing skipped or xfail; no wall-clock assertion.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only (no `am`, no history, no implementation story).
- An existing test that turns red is read first; if it built a misshapen board on purpose for something else, give its board the right shape and keep its assertion, and say so in the hand-off. None is expected to turn red.
- Ruff: line length 140, imports sorted (`ruff check --fix` may sort them; never loosen a rule).
- Gates, all green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Never use `pkill`/`killall`; bound slow runs with `timeout 300 uv run pytest ...`.

## Review Focus

1. **A misshapen sibling of the story being run.** A story run, a story preview and a resumed story run judge their own story only; a sibling that is unchained, has no subtask or holds a deep card must not refuse them. Pinned by `test_story_census_service.py::test_a_misshapen_sibling_does_not_refuse_the_story`, `test_story_preflight_service.py::test_a_misshapen_sibling_does_not_refuse_a_story_run`, `test_dry_run_service.py::test_a_story_preview_ignores_a_misshapen_sibling` (Task 1) and `test_milestone_preflight_service.py::test_a_resumed_story_run_judges_only_its_story` (Task 1, guarding Task 2's placement).
2. **A finished milestone that is misshapen.** A board run must not be refused by a `done` milestone, however misshapen what sits under it. Pinned by `test_board_preflight_service.py::test_a_finished_misshapen_milestone_is_not_judged` (Task 3).
3. **A cycle among a story's subtasks on a board run or board preview.** It now surfaces as `CensusOrderError` from `read` at the card-shape place, so the board preview refuses it too (before, only `preflight` raised it, while building the claim keys). Pinned by `test_board_preflight_service.py::test_a_subtask_cycle_in_an_open_milestone_is_refused_before_the_claim_check` (Task 3).
4. **A resumed run whose board changed after it was recorded.** A resume is judged against today's board and refused like a fresh run, the recorded run left as it was (`escalated`). Pinned by `test_milestone_preflight_service.py::test_a_resumed_milestone_run_is_refused_when_its_milestone_became_misshapen` (Task 2) and `test_resume.py::test_a_misshapen_resume_records_nothing_and_launches_nothing` (Tasks 1 and 2).
5. **An out-of-play (canceled) story with unchained subtasks.** The rules answer nothing for it, so a milestone run must start as before. Pinned by `test_milestone_preflight_service.py::test_an_out_of_play_misshapen_story_is_not_judged` (Task 2).

---

## File map

| File | Change | Task |
|---|---|---|
| `tests/modules/runs/application/services/board_seeds.py` | add `SHAPES`, `shape_problem`, `seed_misshapen_story`, `shape_refusal` (Task 1), `seed_misshapen_board_milestone` (Task 3) | 1, 3 |
| `unlit/modules/runs/application/services/story_census_service.py` | the call in `story_census`; its docstring | 1 |
| `unlit/modules/runs/application/services/story_preflight_service.py` | docstring of `preflight` | 1 |
| `unlit/modules/runs/application/services/dry_run_service.py` | docstring of `story` (`board`'s reviewed, unchanged) | 1 |
| `unlit/modules/runs/application/services/milestone_preflight_service.py` | the call in `_plan`; docstring of `preflight` | 2 |
| `unlit/modules/runs/application/services/board_preflight_service.py` | the call in `read`; docstrings of `preflight` and `read` | 3 |
| `tests/modules/runs/application/services/test_story_census_service.py` | 4 tests | 1 |
| `tests/modules/runs/application/services/test_story_preflight_service.py` | 4 tests | 1 |
| `tests/modules/runs/application/services/test_dry_run_service.py` | 2 tests (Task 1), 1 table row (Task 3) | 1, 3 |
| `tests/modules/runs/application/services/test_milestone_preflight_service.py` | 3 tests (Task 1), 5 tests (Task 2) | 1, 2 |
| `tests/modules/runs/application/services/test_board_preflight_service.py` | 6 tests, 1 table row | 3 |
| `tests/modules/runs/application/test_run.py` | one row per kind, the id lists, one new test | 1, 2, 3 |
| `tests/modules/runs/application/test_resume.py` | one row per kind, one new test | 1, 2 |
| `docs/project/engine-deviations.md` | one section appended | 4 |

### The shapes the tests build

`seed_misshapen_story(board, milestone, n, shape)` seeds `Story <n>` (id `a_plan_id(n)`) under `milestone`:

| `shape` | Board | The one problem (`shape_problem(n, shape)`) |
|---|---|---|
| `"unchained"` | subtask 1 (`a_plan_id(10n+1)`), then subtask 2 (`a_plan_id(10n+2)`) with no `blocked_by` | `subtask "Story <n> subtask 2" (<id 10n+2>) of story "Story <n>" (<id n>) is not blocked by "Story <n> subtask 1" (<id 10n+1>), the subtask before it` |
| `"no subtask"` | the open story alone | `story "Story <n>" (<id n>) has no subtask` |
| `"deep card"` | subtask 1, and `Story <n> deep card` (`a_plan_id(1000n+999)`) under it | `card "Story <n> deep card" (<id 1000n+999>) sits under subtask "Story <n> subtask 1" (<id 10n+1>)` |

`order_siblings` puts ready cards earliest-created first and `FakeBoardPort` stamps each card one microsecond after the previous one, so subtask 1 always comes before subtask 2.

---

### Task 1: The story census judges its own story

**Files:**
- Modify: `tests/modules/runs/application/services/board_seeds.py` (append helpers; add `import pytest`)
- Modify: `unlit/modules/runs/application/services/story_census_service.py` (imports; `story_census` body and docstring)
- Modify: `unlit/modules/runs/application/services/story_preflight_service.py` (docstring of `preflight` only)
- Modify: `unlit/modules/runs/application/services/dry_run_service.py` (docstring of `story` only)
- Test: `tests/modules/runs/application/services/test_story_census_service.py`
- Test: `tests/modules/runs/application/services/test_story_preflight_service.py`
- Test: `tests/modules/runs/application/services/test_dry_run_service.py`
- Test: `tests/modules/runs/application/services/test_milestone_preflight_service.py`
- Test: `tests/modules/runs/application/test_run.py`
- Test: `tests/modules/runs/application/test_resume.py`

**Interfaces:**
- Consumes: `assert_card_shape(milestone: CardNode, only: str | None = None) -> None` from `unlit.modules.runs.application.logic.assert_card_shape`; `CardShapeError` from `unlit.modules.runs.domain.errors`.
- Produces (test helpers in `board_seeds.py`, used by Tasks 2 and 3):
  - `SHAPES: list` — three `pytest.param` rows, values `"unchained"`, `"no subtask"`, `"deep card"`;
  - `shape_problem(n: int, shape: str) -> str`;
  - `seed_misshapen_story(board: FakeBoardPort, milestone: str, n: int, shape: str, *, blocked_by: Sequence[str] = ()) -> str` (returns the story id);
  - `shape_refusal(milestone: str, title: str, *problems: str) -> str`.
- Produces (behavior): `StoryCensusService.story_census` raises `CardShapeError` for its `story` alone, after `CensusOrderError`/`DependencyCycleError` and before `StoryBlockedError` and any `ref_exists`.

- [ ] **Step 1: Add the shape helpers to `board_seeds.py`**

At the top of `tests/modules/runs/application/services/board_seeds.py`, the imports become:

```python
from collections.abc import Sequence

import pytest

from tests.fakes.fake_board_port import FakeBoardPort
from tests.modules.runs.builders import a_plan_id
from unlit.modules.runs.application.logic.card_status import is_finished
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.domain.census import SubtaskPlan
```

Append at the end of the file:

```python
SHAPES = [
    pytest.param("unchained", id="two subtasks with no edge between them"),
    pytest.param("no subtask", id="an open story with no subtask"),
    pytest.param("deep card", id="an open card below a subtask"),
]


def shape_problem(n: int, shape: str) -> str:
    story = a_plan_id(n)
    first = a_plan_id(10 * n + 1)
    if shape == "no subtask":
        return f'story "Story {n}" ({story}) has no subtask'
    if shape == "unchained":
        return (
            f'subtask "Story {n} subtask 2" ({a_plan_id(10 * n + 2)}) of story "Story {n}" ({story}) '
            f'is not blocked by "Story {n} subtask 1" ({first}), the subtask before it'
        )
    return f'card "Story {n} deep card" ({a_plan_id(1000 * n + 999)}) sits under subtask "Story {n} subtask 1" ({first})'


def seed_misshapen_story(
    board: FakeBoardPort, milestone: str, n: int, shape: str, *, blocked_by: Sequence[str] = (),
) -> str:
    if shape == "no subtask":
        story, _chain = seed_story(board, milestone, n, subtasks=0, blocked_by=blocked_by)
        return story
    story, (first,) = seed_story(board, milestone, n, blocked_by=blocked_by)
    if shape == "unchained":
        board.add_card(f"Story {n} subtask 2", parent_id=story, card_id=a_plan_id(10 * n + 2))
    else:
        board.add_card(f"Story {n} deep card", parent_id=first, card_id=a_plan_id(1000 * n + 999))
    return story


def shape_refusal(milestone: str, title: str, *problems: str) -> str:
    return (
        f'card shape: milestone "{title}" ({milestone}) has {len(problems)} problem(s) — '
        + "; ".join(problems)
        + " — a run drives the subtasks of a story, in the one order their blocked_by edges give; fix the board and run again"
    )
```

Both `—` are U+2014 EM DASH (copy them from `unlit/modules/runs/application/logic/assert_card_shape.py`).

- [ ] **Step 2: Write the failing story-census tests**

In `tests/modules/runs/application/services/test_story_census_service.py`, the imports become:

```python
from pathlib import Path

import pytest

from tests.fakes.fake_board_port import FakeBoardPort
from tests.fakes.fake_runs_board import FakeRunsBoard
from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from tests.modules.runs.application.services.board_seeds import (
    MILESTONE_TITLE,
    PREFIX,
    SHAPES,
    branch_of,
    seed_milestone,
    seed_misshapen_story,
    seed_story,
    shape_problem,
    shape_refusal,
)
from tests.modules.runs.builders import a_plan_id
from unlit.modules.runs.application.services.story_census_service import StoryCensusService
from unlit.modules.runs.domain.census import Census
from unlit.modules.runs.domain.errors import CardShapeError, CensusOrderError, StoryBlockedError, WorkflowStepError
from unlit.modules.runs.domain.supervisor_plan import PlannedStory
```

Append at the end of the file:

```python
@pytest.mark.parametrize("shape", SHAPES)
def test_a_misshapen_story_is_refused_before_any_git(shape):
    board = FakeBoardPort()
    milestone = seed_milestone(board)
    blocker, (b1,) = seed_story(board, milestone, 1, status="done")
    story = seed_misshapen_story(board, milestone, 2, shape, blocked_by=[blocker])
    steps = FakeWorkflowSteps(refs={f"refs/heads/{branch_of(board, b1)}": True})

    with pytest.raises(CardShapeError) as raised:
        census_of(board, milestone, story, steps)

    assert (str(raised.value), steps.journal) == (shape_refusal(milestone, MILESTONE_TITLE, shape_problem(2, shape)), [])


@pytest.mark.parametrize("shape", SHAPES)
def test_a_misshapen_sibling_does_not_refuse_the_story(shape):
    board = FakeBoardPort()
    milestone = seed_milestone(board)
    story, _subtasks = seed_story(board, milestone, 1, subtasks=2)
    before = census_of(board, milestone, story, FakeWorkflowSteps())
    seed_misshapen_story(board, milestone, 2, shape)

    after = census_of(board, milestone, story, FakeWorkflowSteps())

    assert (after, edges(after)) == (before, [(story, [])])


def test_a_misshapen_story_is_refused_before_its_open_blocker():
    board = FakeBoardPort()
    milestone = seed_milestone(board)
    blocker, _chain = seed_story(board, milestone, 1, status="in_progress")
    story = seed_misshapen_story(board, milestone, 2, "unchained", blocked_by=[blocker])
    steps = FakeWorkflowSteps()

    with pytest.raises(CardShapeError) as raised:
        census_of(board, milestone, story, steps)

    assert (str(raised.value), steps.journal) == (
        shape_refusal(milestone, MILESTONE_TITLE, shape_problem(2, "unchained")), [],
    )


def test_a_cycle_elsewhere_wins_over_a_misshapen_story():
    board = FakeBoardPort()
    milestone = seed_milestone(board)
    seed_story(board, milestone, 1, blocked_by=[a_plan_id(2)])
    seed_story(board, milestone, 2, blocked_by=[a_plan_id(1)])
    story = seed_misshapen_story(board, milestone, 3, "unchained")
    steps = FakeWorkflowSteps()

    with pytest.raises(CensusOrderError, match="could not be ordered"):
        census_of(board, milestone, story, steps)

    assert steps.journal == []
```

- [ ] **Step 3: Write the failing story-preflight tests**

In `tests/modules/runs/application/services/test_story_preflight_service.py`, the `board_seeds` import becomes:

```python
from tests.modules.runs.application.services.board_seeds import (
    MILESTONE,
    MILESTONE_TITLE,
    PREFIX,
    SHAPES,
    branch_of,
    seed_milestone,
    seed_misshapen_story,
    seed_story,
    shape_problem,
    shape_refusal,
)
```

and the errors import becomes:

```python
from unlit.modules.runs.domain.errors import (
    BoardError,
    CardShapeError,
    CensusOrderError,
    ClaimedError,
    RepositoryBusyError,
    StoryBlockedError,
    StoryNotFoundError,
    WorkflowStepError,
)
```

Append at the end of the file:

```python
@pytest.mark.parametrize("shape", SHAPES)
def test_a_misshapen_story_is_refused_leaving_nothing_behind(shape):
    rig = a_rig()
    seed_misshapen_story(rig.board.board, MILESTONE, 1, shape)

    with pytest.raises(CardShapeError) as raised:
        rig.run(STORY)

    assert (str(raised.value), rig.behind()) == (
        shape_refusal(MILESTONE, MILESTONE_TITLE, shape_problem(1, shape)), ([], [], 0),
    )


def test_a_misshapen_story_is_refused_before_a_live_claim():
    rig = a_rig()
    seed_misshapen_story(rig.board.board, MILESTONE, 1, "unchained")
    rig.records.claims = (a_holder(f"card:{MILESTONE}"),)

    with pytest.raises(CardShapeError):
        rig.run(STORY)

    assert rig.behind() == ([], [], 0)


def test_a_cycle_is_refused_before_a_misshapen_story():
    rig = a_rig()
    seed_misshapen_story(rig.board.board, MILESTONE, 1, "no subtask")
    seed_story(rig.board.board, MILESTONE, 2, blocked_by=[a_plan_id(3)])
    seed_story(rig.board.board, MILESTONE, 3, blocked_by=[a_plan_id(2)])

    with pytest.raises(CensusOrderError, match="could not be ordered"):
        rig.run(STORY)

    assert rig.behind() == ([], [], 0)


def test_a_misshapen_sibling_does_not_refuse_a_story_run():
    expected = a_seeded_rig().run(STORY)
    rig = a_seeded_rig()
    seed_misshapen_story(rig.board.board, MILESTONE, 2, "no subtask")

    pre = rig.run(STORY)

    assert (pre.plan, pre.levels, pre.tips, pre.keys, pre.run_record) == (
        expected.plan, expected.levels, expected.tips, expected.keys, expected.run_record,
    )
```

- [ ] **Step 4: Write the failing story-preview tests**

In `tests/modules/runs/application/services/test_dry_run_service.py`, the `board_seeds` import becomes:

```python
from tests.modules.runs.application.services.board_seeds import (
    MILESTONE,
    MILESTONE_TITLE,
    PREFIX,
    branch_of,
    seed_board_milestone,
    seed_misshapen_story,
    seed_story,
    shape_problem,
    shape_refusal,
)
```

and the errors import gains `CardShapeError` (alphabetically, between `BoardError` and `CensusOrderError`):

```python
from unlit.modules.runs.domain.errors import (
    BoardError,
    CardShapeError,
    CensusOrderError,
    DependencyCycleError,
    MilestoneBlockersError,
    MilestoneNotFoundError,
    StoryBlockedError,
    StoryNotFoundError,
    WorkflowStepError,
)
```

Insert right after `test_a_story_preview_refuses_a_cycle_anywhere_in_the_milestone` (before `test_a_story_preview_lets_a_failed_lookup_propagate`):

```python
def test_a_story_preview_refuses_a_misshapen_story_before_any_lookup():
    rig = a_bare_rig()
    board = rig.board.board
    blocker, (b1,) = seed_story(board, MILESTONE, 1, status="done")
    story = seed_misshapen_story(board, MILESTONE, 2, "deep card", blocked_by=[blocker])
    rig.steps.refs[f"refs/heads/{branch_of(board, b1)}"] = True

    with pytest.raises(CardShapeError) as caught:
        story_preview(rig, story)

    assert (str(caught.value), rig.journal, behind(rig)) == (
        shape_refusal(MILESTONE, MILESTONE_TITLE, shape_problem(2, "deep card")), [], NOTHING_WRITTEN,
    )


def test_a_story_preview_ignores_a_misshapen_sibling():
    expected = story_preview(a_story_rig())
    rig = a_story_rig()
    seed_misshapen_story(rig.board.board, MILESTONE, 5, "no subtask")

    assert story_preview(rig) == expected
```

- [ ] **Step 5: Write the failing resumed-story-run tests in the milestone preflight**

In `tests/modules/runs/application/services/test_milestone_preflight_service.py`, the `board_seeds` import becomes:

```python
from tests.modules.runs.application.services.board_seeds import (
    MILESTONE,
    MILESTONE_TITLE,
    PREFIX,
    branch_of,
    seed_milestone,
    seed_misshapen_story,
    seed_story,
    shape_problem,
    shape_refusal,
)
```

and the errors import becomes:

```python
from unlit.modules.runs.domain.errors import (
    BoardError,
    CardShapeError,
    CensusOrderError,
    ClaimedError,
    MilestoneNotFoundError,
    NotResumableError,
    RepositoryBusyError,
    StoryBlockedError,
    UnknownRunError,
    WorkflowStepError,
)
```

Insert right after `test_a_resumed_story_run_whose_story_was_canceled_plans_nothing_and_claims_only_its_cards`:

```python
def test_a_resumed_story_run_judges_only_its_story():
    rig = a_rig()
    board = rig.board.board
    seed_milestone(board)
    story, (s1,) = seed_story(board, MILESTONE, 1)
    seed_misshapen_story(board, MILESTONE, 2, "unchained")
    recorded(rig, a_recorded_run(story_id=story))

    pre = rig.resume()

    assert (edges(pre.plan), pre.keys, rig.behind()) == (
        [(story, [])],
        [f"card:{MILESTONE}", f"card:{story}", f"card:{s1}", f"branch:{branch_of(board, s1)}"],
        ([], [], 0),
    )


def test_a_resumed_story_run_is_refused_for_its_own_story_alone():
    rig = a_rig()
    board = rig.board.board
    seed_milestone(board)
    seed_misshapen_story(board, MILESTONE, 1, "no subtask")
    story = seed_misshapen_story(board, MILESTONE, 2, "unchained")
    loaded = recorded(rig, a_recorded_run(story_id=story))

    with pytest.raises(CardShapeError) as raised:
        rig.resume()

    assert (str(raised.value), rig.behind(), loaded.status) == (
        shape_refusal(MILESTONE, MILESTONE_TITLE, shape_problem(2, "unchained")), ([], [], 0), "escalated",
    )


def test_a_resumed_story_run_is_refused_for_its_shape_before_an_open_blocker():
    rig = a_rig()
    board = rig.board.board
    seed_milestone(board)
    blocker, _chain = seed_story(board, MILESTONE, 1, status="started")
    story = seed_misshapen_story(board, MILESTONE, 2, "deep card", blocked_by=[blocker])
    recorded(rig, a_recorded_run(story_id=story))

    with pytest.raises(CardShapeError) as raised:
        rig.resume()

    assert (str(raised.value), rig.behind()) == (
        shape_refusal(MILESTONE, MILESTONE_TITLE, shape_problem(2, "deep card")), ([], [], 0),
    )
```

`test_a_resumed_story_run_is_refused_for_its_own_story_alone` expects one problem: had the whole milestone been judged, story 1's "has no subtask" would make it two.

- [ ] **Step 6: Write the failing controller rows for a story run and a resumed story run**

In `tests/modules/runs/application/test_run.py`:

The `board_seeds` import becomes:

```python
from tests.modules.runs.application.services.board_seeds import (
    MILESTONE,
    MILESTONE_TITLE,
    PREFIX,
    seed_board_milestone,
    seed_misshapen_story,
    seed_story,
    shape_problem,
    shape_refusal,
)
```

Right after `def a_blocked_story() -> Rig: ...` (and before `def a_sibling_cycle() -> Rig:`), add:

```python
def a_misshapen_story() -> Rig:
    rig = a_rig()
    seed_misshapen_story(rig.board.board, MILESTONE, 3, "no subtask")
    return rig
```

Right after the `PARENTLESS = (...)` constant (before `RUN = [`), add:

```python
MISSHAPEN_STORY = shape_refusal(MILESTONE, MILESTONE_TITLE, shape_problem(3, "no subtask"))
```

In `RUN`, right after the row `id="a milestone behind two open milestones"`, add:

```python
    pytest.param(a_misshapen_story, start(RunStory(C, PREFIX)), RunRefused(MISSHAPEN_STORY, "CardShapeError"),
                 id="a misshapen story"),
```

Append `"a misshapen story",` as the last item of `REFUSED_BEFORE_THE_HAND_OFF` and as the last item of `REFUSED_ALIKE_BY_A_DRY_RUN`.

Right after `test_a_refusal_is_the_same_with_or_without_dry_run`, add:

```python
@pytest.mark.parametrize("given, target, then", [
    pytest.param(a_misshapen_story, RunStory(C, PREFIX), RunRefused(MISSHAPEN_STORY, "CardShapeError"),
                 id="a misshapen story run records nothing and launches nothing"),
])
def test_a_misshapen_run_records_nothing_and_launches_nothing(given, target, then):
    rig = given()

    answer = controller(rig).run(start(target))

    assert (answer, rig.journal, rig.outbox.calls, rig.board.board.writes, rig.clock.reads) == (then, [], [], [], 0)
```

`rig.journal` is shared by the records, the steps, the driver and the detacher, so it being empty means no hold, no run record, no event, no git refresh, no drive and no detach.

In `tests/modules/runs/application/test_resume.py`:

Add these imports (keep them sorted with the others):

```python
from tests.modules.runs.application.services.board_seeds import (
    MILESTONE,
    MILESTONE_TITLE,
    seed_misshapen_story,
    shape_problem,
    shape_refusal,
)
from tests.modules.runs.builders import a_plan_id
```

After the `TASK_DONE = {...}` constant add:

```python
C = a_plan_id(3)
MISSHAPEN_STORY = shape_refusal(MILESTONE, MILESTONE_TITLE, shape_problem(3, "no subtask"))
```

Right after the `rigged` function (before the `test_resume` table), add:

```python
def a_resumed_misshapen_story() -> Rig:
    rig = a_milestone_resume_rig(story_id=C)
    seed_misshapen_story(rig.board.board, MILESTONE, 3, "no subtask")
    return rig
```

In the `test_resume` table, right after the row `id="milestone"`, add:

```python
    pytest.param({"build": a_resumed_misshapen_story}, ResumeRun(MILESTONE_RUN_ID, FOLDER),
                 ResumeRefused("CardShapeError", MISSHAPEN_STORY), id="misshapen-story"),
```

At the end of the file add:

```python
@pytest.mark.parametrize("build, then", [
    pytest.param(a_resumed_misshapen_story, ResumeRefused("CardShapeError", MISSHAPEN_STORY),
                 id="a resumed run of a misshapen story records nothing and launches nothing"),
])
def test_a_misshapen_resume_records_nothing_and_launches_nothing(build, then):
    rig = build()

    answer = controller(rig).resume(ResumeRun(MILESTONE_RUN_ID, FOLDER))

    assert (answer, rig.journal, rig.outbox.calls, rig.records.runs[MILESTONE_RUN_ID].status) == (then, [], [], "escalated")
```

- [ ] **Step 7: Run the new tests to verify they fail for the right reason**

Run:

```bash
timeout 300 uv run pytest -q \
  tests/modules/runs/application/services/test_story_census_service.py \
  tests/modules/runs/application/services/test_story_preflight_service.py \
  tests/modules/runs/application/services/test_dry_run_service.py \
  tests/modules/runs/application/services/test_milestone_preflight_service.py \
  tests/modules/runs/application/test_run.py \
  tests/modules/runs/application/test_resume.py \
  -k "misshapen or cycle_elsewhere_wins or cycle_is_refused_before_a_misshapen or judges_only_its_story or own_story_alone or shape_before_an_open_blocker"
```

Expected FAIL, each for the missing refusal: `Failed: DID NOT RAISE <class '...CardShapeError'>` for the shape tables and `test_a_resumed_story_run_is_refused_for_its_own_story_alone`; `StoryBlockedError` raised instead of `CardShapeError` in `test_a_misshapen_story_is_refused_before_its_open_blocker` and `test_a_resumed_story_run_is_refused_for_its_shape_before_an_open_blocker`; an answer other than `RunRefused(...)`/`ResumeRefused(...)` in the `test_run`/`test_resume` rows (`a misshapen story`, `misshapen-story`, and the two "records nothing" tests); `test_a_refusal_is_the_same_with_or_without_detach[a misshapen story]` and `..._dry_run[a misshapen story]` fail the same way. Expected PASS already (they guard the placement): `test_a_misshapen_sibling_does_not_refuse_the_story`, `test_a_cycle_elsewhere_wins_over_a_misshapen_story`, `test_a_cycle_is_refused_before_a_misshapen_story`, `test_a_misshapen_sibling_does_not_refuse_a_story_run`, `test_a_story_preview_ignores_a_misshapen_sibling`, `test_a_resumed_story_run_judges_only_its_story`. If any test fails with an `ImportError`, `NameError` or a wrong message text instead, fix the test before going on.

- [ ] **Step 8: Call the check in `story_census`**

In `unlit/modules/runs/application/services/story_census_service.py`, add the import (sorted, first among the `logic` imports):

```python
from unlit.modules.runs.application.logic.assert_card_shape import assert_card_shape
```

Replace the `story_census` method (docstring and body) with:

```python
    def story_census(self, tree: CardNode, story: CardNode, *, root: Path, branch_prefix: str) -> Census:
        """A story run's census: `tree`'s, cut to `story`, a child of `tree`, and the done blockers it stacks on.

        `tree`'s census is taken whole first: `CensusOrderError` for a sibling cycle, `DependencyCycleError` for a
        blocker cycle anywhere in it, even one `story` is not part of. Then `CardShapeError`, with `assert_card_shape`'s
        text, when `story` alone has a shape a run would plan wrongly, a misshapen sibling being no refusal. A `story`
        the census dropped (out of play) gives no stories and asks no git. An open blocker is `StoryBlockedError` before
        any git. Then each done blocker's tip is looked up once, in order, as `refs/heads/<tip>` in the repository at
        `root`, so only a local branch counts; a blocker whose tip is not local is dropped, and a `WorkflowStepError` of
        the lookup propagates. The stories are the kept blockers, each with no `blocked_by`, then `story` blocked by them.
        """
        full = flatten_milestone(tree)
        assert_no_blocker_cycles(full.stories)
        assert_card_shape(tree, only=story.id)
        selected = next((each for each in full.stories if each.id == story.id), None)
        if selected is None:
            return Census(full.milestone_title, [])
        tips = blocker_tips(full.stories, selected, branch_prefix=branch_prefix)
        local = {tip for tip in dict.fromkeys(tips) if self._steps.ref_exists(root, f"refs/heads/{tip}")}
        return Census(
            full.milestone_title,
            restricted_stories(full.stories, selected, branch_prefix=branch_prefix, local_tips=local),
        )
```

- [ ] **Step 9: Bring the story preflight and story preview docstrings up to date**

In `unlit/modules/runs/application/services/story_preflight_service.py`, in the `preflight` docstring, replace:

```
        needle naming no story, several, a milestone or a subtask; `CensusOrderError` or `DependencyCycleError` for a
        blocker cycle anywhere in the story's milestone; `StoryBlockedError`, naming every open direct blocker, before
        any branch lookup; a `WorkflowStepError` of a done blocker's tip lookup; then `ClaimedError`, the clock read
        once, when another run's live lease claims one of the story run's keys.
```

with:

```
        needle naming no story, several, a milestone or a subtask; `CensusOrderError` or `DependencyCycleError` for a
        blocker cycle anywhere in the story's milestone; `CardShapeError`, with `assert_card_shape`'s text, when the
        story has a shape a run would plan wrongly, a misshapen sibling story being no refusal; `StoryBlockedError`,
        naming every open direct blocker, before any branch lookup; a `WorkflowStepError` of a done blocker's tip
        lookup; then `ClaimedError`, the clock read once, when another run's live lease claims one of the story run's
        keys.
```

In `unlit/modules/runs/application/services/dry_run_service.py`, in the `story` docstring, replace:

```
        read once; then what `StoryCensusService.story_census` raises (`CensusOrderError`, `DependencyCycleError`,
        `StoryBlockedError` before any git, a `WorkflowStepError` of a lookup).
```

with:

```
        read once; then what `StoryCensusService.story_census` raises (`CensusOrderError`, `DependencyCycleError`,
        `CardShapeError` for the story alone, `StoryBlockedError` before any git, a `WorkflowStepError` of a lookup).
```

Read `DryRunService.board`'s docstring ("It raises what `BoardPreflightService.read` raises"): it stays as it is. Do not touch `DryRunService.milestone`.

- [ ] **Step 10: Run the tests to verify they pass**

Run the same command as Step 7. Expected: all PASS.

Then run the whole suite:

```bash
timeout 600 uv run pytest -q
```

Expected: all PASS. If an existing test turns red, read it first (Global Constraints).

- [ ] **Step 11: Lint and architecture check**

```bash
uv run ruff check && uv run xarch check --strict
```

Expected: no violation. Fix any by its `fix:` line.

- [ ] **Step 12: Commit**

```bash
git add tests/modules/runs/application/services/board_seeds.py \
  unlit/modules/runs/application/services/story_census_service.py \
  unlit/modules/runs/application/services/story_preflight_service.py \
  unlit/modules/runs/application/services/dry_run_service.py \
  tests/modules/runs/application/services/test_story_census_service.py \
  tests/modules/runs/application/services/test_story_preflight_service.py \
  tests/modules/runs/application/services/test_dry_run_service.py \
  tests/modules/runs/application/services/test_milestone_preflight_service.py \
  tests/modules/runs/application/test_run.py \
  tests/modules/runs/application/test_resume.py
git commit -m "runs: the story census refuses a misshapen story

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: The milestone preflight judges every story

**Files:**
- Modify: `unlit/modules/runs/application/services/milestone_preflight_service.py` (import; `_plan`; `preflight` docstring)
- Test: `tests/modules/runs/application/services/test_milestone_preflight_service.py`
- Test: `tests/modules/runs/application/test_run.py`
- Test: `tests/modules/runs/application/test_resume.py`

**Interfaces:**
- Consumes: `SHAPES`, `seed_misshapen_story`, `shape_problem`, `shape_refusal` from `tests/modules/runs/application/services/board_seeds.py` (Task 1); `assert_card_shape`.
- Produces (behavior): a fresh milestone run and a resumed run whose `config.story_id` is `None` raise `CardShapeError` for every story of the milestone after `CensusOrderError`/`DependencyCycleError` and before `ClaimedError` and the git refresh. A resumed story run keeps judging its own story only (Task 1).

- [ ] **Step 1: Write the failing milestone-preflight tests**

In `tests/modules/runs/application/services/test_milestone_preflight_service.py`, the `board_seeds` import becomes:

```python
from tests.modules.runs.application.services.board_seeds import (
    MILESTONE,
    MILESTONE_TITLE,
    PREFIX,
    SHAPES,
    branch_of,
    seed_milestone,
    seed_misshapen_story,
    seed_story,
    shape_problem,
    shape_refusal,
)
```

Insert right after `test_a_live_claim_on_a_done_subtask_does_not_refuse_a_fresh_run`:

```python
@pytest.mark.parametrize("shape", SHAPES)
def test_a_misshapen_milestone_is_refused_leaving_nothing_behind(shape):
    rig = a_seeded_rig()
    seed_misshapen_story(rig.board.board, MILESTONE, 2, shape)

    with pytest.raises(CardShapeError) as raised:
        rig.fresh()

    assert (str(raised.value), rig.behind()) == (
        shape_refusal(MILESTONE, MILESTONE_TITLE, shape_problem(2, shape)), ([], [], 0),
    )


def test_a_sibling_cycle_is_refused_before_a_misshapen_story():
    rig = a_seeded_rig()
    a_sibling_cycle(rig)
    seed_misshapen_story(rig.board.board, MILESTONE, 4, "unchained")

    with pytest.raises(CensusOrderError, match="could not be ordered"):
        rig.fresh()

    assert rig.behind() == ([], [], 0)


def test_a_misshapen_milestone_is_refused_before_a_live_claim():
    rig = a_seeded_rig()
    seed_misshapen_story(rig.board.board, MILESTONE, 2, "no subtask")
    rig.records.claims = (a_holder(f"card:{MILESTONE}"),)

    with pytest.raises(CardShapeError):
        rig.fresh()

    assert rig.behind() == ([], [], 0)


def test_a_resumed_milestone_run_is_refused_when_its_milestone_became_misshapen():
    rig = a_seeded_rig()
    loaded = recorded(rig, a_recorded_run())
    seed_misshapen_story(rig.board.board, MILESTONE, 2, "deep card")

    with pytest.raises(CardShapeError) as raised:
        rig.resume()

    assert (str(raised.value), rig.behind(), loaded.status) == (
        shape_refusal(MILESTONE, MILESTONE_TITLE, shape_problem(2, "deep card")), ([], [], 0), "escalated",
    )


def test_an_out_of_play_misshapen_story_is_not_judged():
    rig = a_seeded_rig()
    story, _chain = seed_story(rig.board.board, MILESTONE, 2, status="canceled")
    rig.board.board.add_card("Story 2 subtask 2", parent_id=story, card_id=a_plan_id(22))

    pre = rig.fresh()

    assert (pre.run_id, rig.behind()) == (mint_run_id(MILESTONE, NOW), (REFRESHED, [], 1))
```

`a_seeded_rig` seeds story 1 with two chained subtasks (ids 11, 12), so the misshapen story 2 (ids 2, 21, 22, 2999) is the only problem. The `a_sibling_cycle` helper seeds stories 2 and 3, so the misshapen story is number 4.

- [ ] **Step 2: Write the failing controller rows for a milestone run and a resumed milestone run**

In `tests/modules/runs/application/test_run.py`, right after `def a_misshapen_story() -> Rig: ...` add:

```python
def a_misshapen_milestone() -> Rig:
    rig = a_milestone_rig()
    seed_misshapen_story(rig.board.board, MILESTONE, 3, "unchained")
    return rig
```

Right after `MISSHAPEN_STORY = ...` add:

```python
MISSHAPEN_MILESTONE = shape_refusal(MILESTONE, MILESTONE_TITLE, shape_problem(3, "unchained"))
```

In `RUN`, right after the row `id="a misshapen story"`, add:

```python
    pytest.param(a_misshapen_milestone, start(MILESTONE_RUN), RunRefused(MISSHAPEN_MILESTONE, "CardShapeError"),
                 id="a misshapen milestone"),
```

Append `"a misshapen milestone",` as the last item of `REFUSED_BEFORE_THE_HAND_OFF` only. Do **not** add it to `REFUSED_ALIKE_BY_A_DRY_RUN`: the milestone dry run still previews until card 05.1.3.3.

In the parameter list of `test_a_misshapen_run_records_nothing_and_launches_nothing`, add as the first row:

```python
    pytest.param(a_misshapen_milestone, MILESTONE_RUN, RunRefused(MISSHAPEN_MILESTONE, "CardShapeError"),
                 id="a misshapen milestone run records nothing and launches nothing"),
```

In `tests/modules/runs/application/test_resume.py`, right after `MISSHAPEN_STORY = ...` add:

```python
MISSHAPEN_MILESTONE = shape_refusal(MILESTONE, MILESTONE_TITLE, shape_problem(3, "unchained"))
```

Right before `def a_resumed_misshapen_story() -> Rig:` add:

```python
def a_resumed_misshapen_milestone() -> Rig:
    rig = a_milestone_resume_rig()
    seed_misshapen_story(rig.board.board, MILESTONE, 3, "unchained")
    return rig
```

In the `test_resume` table, right before the row `id="misshapen-story"`, add:

```python
    pytest.param({"build": a_resumed_misshapen_milestone}, ResumeRun(MILESTONE_RUN_ID, FOLDER),
                 ResumeRefused("CardShapeError", MISSHAPEN_MILESTONE), id="misshapen-milestone"),
```

In the parameter list of `test_a_misshapen_resume_records_nothing_and_launches_nothing`, add as the first row:

```python
    pytest.param(a_resumed_misshapen_milestone, ResumeRefused("CardShapeError", MISSHAPEN_MILESTONE),
                 id="a resumed run of a misshapen milestone records nothing and launches nothing"),
```

- [ ] **Step 3: Run the new tests to verify they fail**

```bash
timeout 300 uv run pytest -q \
  tests/modules/runs/application/services/test_milestone_preflight_service.py \
  tests/modules/runs/application/test_run.py \
  tests/modules/runs/application/test_resume.py \
  -k "misshapen"
```

Expected FAIL: `test_a_misshapen_milestone_is_refused_leaving_nothing_behind` (3 rows) and `test_a_resumed_milestone_run_is_refused_when_its_milestone_became_misshapen` with `DID NOT RAISE`; `test_a_misshapen_milestone_is_refused_before_a_live_claim` with `ClaimedError` raised instead; the `test_run` rows `a misshapen milestone` (in `test_run` and `..._with_or_without_detach`), the `test_resume` row `misshapen-milestone`, and the new "misshapen milestone" rows of the two "records nothing" tests with another answer. Expected PASS already: `test_a_sibling_cycle_is_refused_before_a_misshapen_story`, `test_an_out_of_play_misshapen_story_is_not_judged`, and every Task 1 test.

- [ ] **Step 4: Call the check in `_plan`**

In `unlit/modules/runs/application/services/milestone_preflight_service.py`, add the import (sorted, first among the `logic` imports):

```python
from unlit.modules.runs.application.logic.assert_card_shape import assert_card_shape
```

In `_plan`, replace the whole-milestone branch:

```python
        if resumed is None or story_id is None:
            plan = flatten_milestone(tree)
            levels = plan_levels(plan.stories, branch_prefix=branch_prefix, base_branch=base_branch)
            tips = story_tips(plan.stories, branch_prefix=branch_prefix, base_branch=base_branch)
            return plan, levels, tips, milestone_claims(tree.id, plan.stories, branch_prefix)
```

with:

```python
        if resumed is None or story_id is None:
            plan = flatten_milestone(tree)
            levels = plan_levels(plan.stories, branch_prefix=branch_prefix, base_branch=base_branch)
            assert_card_shape(tree)
            tips = story_tips(plan.stories, branch_prefix=branch_prefix, base_branch=base_branch)
            return plan, levels, tips, milestone_claims(tree.id, plan.stories, branch_prefix)
```

Do not call it in `preflight` itself or in the story branch: a resumed story run is judged through `story_plan` → `story_census` (Task 1), its own story only.

- [ ] **Step 5: Bring the `preflight` docstring up to date**

In the same file, in the `preflight` docstring, replace:

```
        clock unread: `ValueError` for a relative `root` or a fresh run missing an input, naming the missing ones; on a
        resume, `UnknownRunError` or `NotResumableError` for a run it may not continue; `BoardError` from the board;
        `MilestoneNotFoundError` for a fresh needle naming no milestone or several, `NotResumableError` for a resumed
        run whose milestone is not on the board; `CensusOrderError` or `DependencyCycleError` for a cycle; for a
        resumed story run, `NotResumableError` when its story is no longer a child of the milestone and
        `StoryBlockedError` for a blocker reopened since; then `ClaimedError`, the clock read once, when another run's
        live lease claims one of the run's keys (a resume's own claims are never a conflict).
```

with:

```
        clock unread: `ValueError` for a relative `root` or a fresh run missing an input, naming the missing ones; on a
        resume, `UnknownRunError` or `NotResumableError` for a run it may not continue; `BoardError` from the board;
        `MilestoneNotFoundError` for a fresh needle naming no milestone or several, `NotResumableError` for a resumed
        run whose milestone is not on the board; for a resumed story run, `NotResumableError` when its story is no
        longer a child of the milestone; `CensusOrderError` or `DependencyCycleError` for a cycle; `CardShapeError`,
        with `assert_card_shape`'s text, for a misshapen story: a fresh run and a resumed milestone run judge every
        story of the milestone, a resumed story run its own story alone, a misshapen sibling being no refusal; for a
        resumed story run, `StoryBlockedError` for a blocker reopened since; then `ClaimedError`, the clock read once,
        when another run's live lease claims one of the run's keys (a resume's own claims are never a conflict).
```

- [ ] **Step 6: Run the tests to verify they pass**

Run the Step 3 command, then:

```bash
timeout 600 uv run pytest -q
```

Expected: all PASS.

- [ ] **Step 7: Lint and architecture check**

```bash
uv run ruff check && uv run xarch check --strict
```

Expected: no violation.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runs/application/services/milestone_preflight_service.py \
  tests/modules/runs/application/services/test_milestone_preflight_service.py \
  tests/modules/runs/application/test_run.py \
  tests/modules/runs/application/test_resume.py
git commit -m "runs: the milestone preflight refuses a misshapen milestone

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 3: The board preflight judges every open milestone

**Files:**
- Modify: `tests/modules/runs/application/services/board_seeds.py` (append `seed_misshapen_board_milestone`)
- Modify: `unlit/modules/runs/application/services/board_preflight_service.py` (import; `read`; docstrings of `preflight` and `read`)
- Test: `tests/modules/runs/application/services/test_board_preflight_service.py`
- Test: `tests/modules/runs/application/services/test_dry_run_service.py`
- Test: `tests/modules/runs/application/test_run.py`

**Interfaces:**
- Consumes: `SHAPES`, `seed_misshapen_story`, `shape_problem`, `shape_refusal` (Task 1); `assert_card_shape`.
- Produces: `seed_misshapen_board_milestone(board: FakeBoardPort, n: int, story: int, shape: str, *, blocked_by: Sequence[int] = ()) -> str` — a root card `Milestone <n>` (id `a_plan_id(n)`, status `todo`, blocked by `a_plan_id(each)`) holding `seed_misshapen_story(board, milestone, story, shape)`; returns the milestone id. Its refusal is `shape_refusal(a_plan_id(n), f"Milestone {n}", shape_problem(story, shape))`.
- Produces (behavior): `BoardPreflightService.read` (and so `preflight` and `DryRunService.board`) raises `CardShapeError` for the first open milestone in level order with a misshapen story, or `CensusOrderError` for a cycle among a judged story's subtasks, after `MilestoneBlockersError` and before the claim check.

- [ ] **Step 1: Add `seed_misshapen_board_milestone` to `board_seeds.py`**

Append at the end of `tests/modules/runs/application/services/board_seeds.py`:

```python
def seed_misshapen_board_milestone(
    board: FakeBoardPort, n: int, story: int, shape: str, *, blocked_by: Sequence[int] = (),
) -> str:
    milestone = board.add_card(f"Milestone {n}", card_id=a_plan_id(n), blocked_by=[a_plan_id(each) for each in blocked_by])
    seed_misshapen_story(board, milestone, story, shape)
    return milestone
```

- [ ] **Step 2: Write the failing board-preflight tests**

In `tests/modules/runs/application/services/test_board_preflight_service.py`, add the import (sorted, right after the `tests.fakes` imports):

```python
from tests.modules.runs.application.services.board_seeds import (
    SHAPES,
    seed_misshapen_board_milestone,
    seed_misshapen_story,
    shape_problem,
    shape_refusal,
)
```

and the errors import becomes:

```python
from unlit.modules.runs.domain.errors import (
    BoardError,
    CardShapeError,
    CensusOrderError,
    ClaimedError,
    DependencyCycleError,
    MilestoneBlockersError,
    WorkflowStepError,
)
```

Insert right after `test_two_blockers_are_refused_before_the_claim_check`:

```python
@pytest.mark.parametrize("shape", SHAPES)
def test_a_misshapen_open_milestone_is_refused_before_the_claim_check(shape):
    rig = a_rig()
    rig.seed(2)
    seed_misshapen_board_milestone(rig.board.board, 1, 51, shape)
    rig.hold_every_card()

    with pytest.raises(CardShapeError) as caught:
        rig.run()

    assert (str(caught.value), rig.behind()) == (
        shape_refusal(a_plan_id(1), "Milestone 1", shape_problem(51, shape)), NOTHING_BEHIND,
    )


def test_the_first_misshapen_milestone_in_level_order_is_the_refusal():
    rig = a_rig()
    seed_misshapen_board_milestone(rig.board.board, 2, 52, "no subtask", blocked_by=(1,))
    seed_misshapen_board_milestone(rig.board.board, 1, 51, "unchained")

    with pytest.raises(CardShapeError) as caught:
        rig.run()

    assert str(caught.value) == shape_refusal(a_plan_id(1), "Milestone 1", shape_problem(51, "unchained"))


def test_a_finished_misshapen_milestone_is_not_judged():
    rig = a_rig()
    open_one = rig.seed(1)
    finished = rig.board.board.add_card("Milestone 7", card_id=a_plan_id(7), status="done")
    seed_misshapen_story(rig.board.board, finished, 57, "unchained")

    pre = rig.run()

    assert (ids(pre.milestones), rig.behind()) == ([open_one], NOTHING_BEHIND)


def test_a_milestone_cycle_wins_over_a_misshapen_milestone():
    rig = a_rig()
    seed_misshapen_board_milestone(rig.board.board, 1, 51, "unchained", blocked_by=(2,))
    rig.seed(2, blocked_by=(1,))
    rig.hold_every_card()

    with pytest.raises(DependencyCycleError):
        rig.run()

    assert rig.behind() == NOTHING_BEHIND


def test_two_open_blockers_win_over_a_misshapen_milestone():
    rig = a_rig()
    seed_misshapen_board_milestone(rig.board.board, 1, 51, "deep card")
    rig.seed(2)
    rig.seed(3, blocked_by=(1, 2))
    rig.hold_every_card()

    with pytest.raises(MilestoneBlockersError):
        rig.run()

    assert rig.behind() == NOTHING_BEHIND


def test_a_subtask_cycle_in_an_open_milestone_is_refused_before_the_claim_check():
    rig = a_rig()
    board = rig.board.board
    milestone = board.add_card("Milestone 1", card_id=a_plan_id(1))
    story = board.add_card("Story 51", parent_id=milestone, card_id=a_plan_id(51))
    board.add_card("Story 51 subtask 1", parent_id=story, card_id=a_plan_id(511), blocked_by=[a_plan_id(512)])
    board.add_card("Story 51 subtask 2", parent_id=story, card_id=a_plan_id(512), blocked_by=[a_plan_id(511)])
    rig.hold_every_card()

    with pytest.raises(CensusOrderError, match=re.escape(f"{a_plan_id(511)}, {a_plan_id(512)}")):
        rig.service().read(root=ROOT, base_branch="main", branch_prefix_of=a_board_prefix, max_concurrent=2)

    assert rig.behind() == NOTHING_BEHIND
```

This test goes through `read`, not `preflight`, on purpose: `preflight` already raised `CensusOrderError` for this board before this card, from the claim keys it builds right before the claim check, so only `read`, which builds no claim keys, tells the new check apart (red before Step 6, green after; verified on a prototype).

Right after `def a_failing_lookup(rig: Rig) -> None: ...` (before the `read`/`preflight` parity table), add:

```python
def a_misshapen_milestone(rig: Rig) -> None:
    seed_misshapen_board_milestone(rig.board.board, 1, 51, "unchained")
```

and, as the last row of the parity table of `test_read_refuses_what_preflight_refuses_before_the_claim_check`, add:

```python
    pytest.param(a_misshapen_milestone, {}, CardShapeError, id="a-misshapen-milestone"),
```

Ids used here do not collide: `rig.seed(n)` makes cards `n`, `100n+1`, `100n+2`; the misshapen helpers make `51`–`57`, `511`, `512`, `521`, `571`, `572`, `51999`.

- [ ] **Step 3: Write the failing board-preview row**

In `tests/modules/runs/application/services/test_dry_run_service.py`, the `board_seeds` import gains `seed_misshapen_board_milestone`:

```python
from tests.modules.runs.application.services.board_seeds import (
    MILESTONE,
    MILESTONE_TITLE,
    PREFIX,
    branch_of,
    seed_board_milestone,
    seed_misshapen_board_milestone,
    seed_misshapen_story,
    seed_story,
    shape_problem,
    shape_refusal,
)
```

Right after `def one_milestone(rig: Rig) -> None: ...` add:

```python
def a_misshapen_milestone(rig: Rig) -> None:
    seed_misshapen_board_milestone(rig.board.board, 901, 51, "unchained")
```

In the table of `test_a_board_preview_refusal_writes_nothing`, add as the last row:

```python
    pytest.param(a_misshapen_milestone, {}, CardShapeError,
                 shape_refusal(M1, "Milestone 901", shape_problem(51, "unchained")), id="misshapen-milestone"),
```

`a_bare_rig` also seeds the empty root `MILESTONE` (900); with no open card under it, it is not open and is never judged.

- [ ] **Step 4: Write the failing controller row for a board run**

In `tests/modules/runs/application/test_run.py`, the `board_seeds` import gains `seed_misshapen_board_milestone`:

```python
from tests.modules.runs.application.services.board_seeds import (
    MILESTONE,
    MILESTONE_TITLE,
    PREFIX,
    seed_board_milestone,
    seed_misshapen_board_milestone,
    seed_misshapen_story,
    seed_story,
    shape_problem,
    shape_refusal,
)
```

Right after `def a_misshapen_milestone() -> Rig: ...` add:

```python
def a_misshapen_board_milestone() -> Rig:
    rig = a_bare_rig()
    seed_misshapen_board_milestone(rig.board.board, 901, 51, "deep card")
    return rig
```

Right after `MISSHAPEN_MILESTONE = ...` add:

```python
MISSHAPEN_BOARD = shape_refusal(M1, "Milestone 901", shape_problem(51, "deep card"))
```

In `RUN`, right after the row `id="a misshapen milestone"`, add:

```python
    pytest.param(a_misshapen_board_milestone, start(RunBoard()), RunRefused(MISSHAPEN_BOARD, "CardShapeError"),
                 id="a misshapen board milestone"),
```

Append `"a misshapen board milestone",` as the last item of both `REFUSED_BEFORE_THE_HAND_OFF` and `REFUSED_ALIKE_BY_A_DRY_RUN`.

In the parameter list of `test_a_misshapen_run_records_nothing_and_launches_nothing`, add as the last row:

```python
    pytest.param(a_misshapen_board_milestone, RunBoard(), RunRefused(MISSHAPEN_BOARD, "CardShapeError"),
                 id="a misshapen board run records nothing and launches nothing"),
```

- [ ] **Step 5: Run the new tests to verify they fail**

```bash
timeout 300 uv run pytest -q \
  tests/modules/runs/application/services/test_board_preflight_service.py \
  tests/modules/runs/application/services/test_dry_run_service.py \
  tests/modules/runs/application/test_run.py \
  -k "misshapen or subtask_cycle"
```

Expected FAIL: `test_a_misshapen_open_milestone_is_refused_before_the_claim_check` (3 rows) with `ClaimedError` raised instead; `test_a_subtask_cycle_in_an_open_milestone_is_refused_before_the_claim_check` and `test_the_first_misshapen_milestone_in_level_order_is_the_refusal` with `DID NOT RAISE`; the parity row `a-misshapen-milestone`, the board-preview row `misshapen-milestone`, and the `test_run` rows `a misshapen board milestone` (in `test_run`, `..._with_or_without_detach`, `..._with_or_without_dry_run`) and the new "misshapen board run" row with no refusal. Expected PASS already: `test_a_finished_misshapen_milestone_is_not_judged`, `test_a_milestone_cycle_wins_over_a_misshapen_milestone`, `test_two_open_blockers_win_over_a_misshapen_milestone`, and every Task 1 and Task 2 test.

- [ ] **Step 6: Call the check in `read`**

In `unlit/modules/runs/application/services/board_preflight_service.py`, add the import (sorted, first among the `logic` imports):

```python
from unlit.modules.runs.application.logic.assert_card_shape import assert_card_shape
```

In `read`, replace:

```python
        bases = milestone_bases(all_roots, prefixes, local, base_branch)
        return BoardPreflight(
```

with:

```python
        bases = milestone_bases(all_roots, prefixes, local, base_branch)
        for card in milestones:
            assert_card_shape(card)
        return BoardPreflight(
```

`milestones` holds only the open milestones, in level order, each with its full subtree (the roots `RunsBoard.roots` answers).

- [ ] **Step 7: Bring the `preflight` and `read` docstrings up to date**

In the `preflight` docstring, replace:

```
        "refs/heads/<branch>")`, before any milestone's blockers are judged; `MilestoneBlockersError` for the first
        open milestone left with two or more blockers to stack on; then, only when a milestone is open, `ClaimedError`,
        the clock read once, when another run's live lease holds one of the open milestones' claim keys, asked in level
        order.
```

with:

```
        "refs/heads/<branch>")`, before any milestone's blockers are judged; `MilestoneBlockersError` for the first
        open milestone left with two or more blockers to stack on; `CardShapeError`, with `assert_card_shape`'s text,
        for the first open milestone in level order whose stories are misshapen, or `CensusOrderError` for a cycle
        among a judged story's subtasks, a milestone that is not open never being judged; then, only when a milestone
        is open, `ClaimedError`, the clock read once, when another run's live lease holds one of the open milestones'
        claim keys, asked in level order.
```

In the `read` docstring, replace:

```
        "refs/heads/<branch>")`. The refusals are `preflight`'s up to `MilestoneBlockersError`, with the same texts, and
        the answer is the `BoardPreflight` `preflight` answers for the same board when no claim is held.
```

with:

```
        "refs/heads/<branch>")`. The refusals are `preflight`'s up to `CardShapeError`, with the same texts, and the
        answer is the `BoardPreflight` `preflight` answers for the same board when no claim is held.
```

- [ ] **Step 8: Run the tests to verify they pass**

Run the Step 5 command, then:

```bash
timeout 600 uv run pytest -q
```

Expected: all PASS.

- [ ] **Step 9: Lint and architecture check**

```bash
uv run ruff check && uv run xarch check --strict
```

Expected: no violation.

- [ ] **Step 10: Commit**

```bash
git add tests/modules/runs/application/services/board_seeds.py \
  unlit/modules/runs/application/services/board_preflight_service.py \
  tests/modules/runs/application/services/test_board_preflight_service.py \
  tests/modules/runs/application/services/test_dry_run_service.py \
  tests/modules/runs/application/test_run.py
git commit -m "runs: the board preflight refuses a misshapen open milestone

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 4: The deviation

**Files:**
- Modify: `docs/project/engine-deviations.md` (append one section at the end)

**Interfaces:**
- Consumes: the short hashes of the Task 1, 2 and 3 commits; the test names of Tasks 1-3.
- Produces: nothing code reads.

- [ ] **Step 1: Read the three code commits' hashes**

```bash
git log --format='%h %s' -3
```

Expected: three lines, newest first, `runs: the board preflight ...`, `runs: the milestone preflight ...`, `runs: the story census ...`. Note the three hashes, oldest first, as `<h1>`, `<h2>`, `<h3>`.

- [ ] **Step 2: Append the section**

Append to the end of `docs/project/engine-deviations.md` (after the section "A board preflight derives every prefix and looks up every branch before it judges any", one blank line between), replacing `<h1>`, `<h2>`, `<h3>` with the real hashes from Step 1:

```markdown
## A misshapen milestone is refused before anything starts

- **`am`.** A run drives a story's live subtasks in `order_siblings` order and stacks them in that order
  (`stack_bases`), so two subtasks with no edge between them run one on the other in creation order; an open story with
  no subtask is in no level and is reported as already done; an open card below a subtask is in no plan, while
  `milestone_is_open` counts it, so a board run calls that milestone open for ever.
- **`unlit`.** A milestone, story or board run, fresh or resumed, and the story and board dry runs refuse such a board
  with `CardShapeError` before any claim check, clock read, git refresh, write or launch, the text `card shape: milestone
  "<title>" (<id>) has <n> problem(s) — <problem>; <problem> — a run drives the subtasks of a story, in the one order
  their blocked_by edges give; fix the board and run again`. A milestone run, fresh or resumed, judges every story of
  its milestone; a story run, fresh or resumed, and a story preview judge their own story only, a misshapen sibling
  being no refusal; a board run and a board preview judge every open milestone in level order, the first misshapen one
  the refusal, a finished milestone never judged. Through the controller the refusal is `RunRefused` or
  `ResumeRefused` with the type `CardShapeError`, exit 3.
- **Differs from.** No recording: no recorded milestone, story or board run has such a board; the one recorded dry run
  of one (`contract_run`, `dry-run-creates-nothing`) is card 05.1.3.3's. The pins are
  `tests/modules/runs/application/services/test_milestone_preflight_service.py::test_a_misshapen_milestone_is_refused_leaving_nothing_behind`
  and `::test_a_resumed_story_run_is_refused_for_its_own_story_alone`,
  `tests/modules/runs/application/services/test_story_census_service.py::test_a_misshapen_story_is_refused_before_any_git`,
  `tests/modules/runs/application/services/test_story_preflight_service.py::test_a_misshapen_story_is_refused_leaving_nothing_behind`,
  `tests/modules/runs/application/services/test_board_preflight_service.py::test_a_misshapen_open_milestone_is_refused_before_the_claim_check`,
  `tests/modules/runs/application/services/test_dry_run_service.py::test_a_story_preview_refuses_a_misshapen_story_before_any_lookup`,
  and the rows `a misshapen story`, `a misshapen milestone`, `a misshapen board milestone` of
  `tests/modules/runs/application/test_run.py::test_run` and `misshapen-story`, `misshapen-milestone` of
  `tests/modules/runs/application/test_resume.py::test_resume`.
- **Commit.** `<h1>`, `<h2>`, `<h3>`.
- **Milestone 5.** The replay expects nothing different yet.
```

- [ ] **Step 3: Check the section and run every gate**

```bash
grep -n "A misshapen milestone is refused before anything starts" docs/project/engine-deviations.md
grep -n "<h1>\|<h2>\|<h3>" docs/project/engine-deviations.md
timeout 600 uv run pytest -q
uv run ruff check
uv run xarch check --strict
git status --porcelain -- tests/scenario unlit/modules/runs/contract unlit/modules/runs/application/controller.py unlit/cli
git diff --stat main...HEAD -- tests/scenario unlit/modules/runs/contract unlit/modules/runs/application/controller.py unlit/cli
```

Expected: the first `grep` prints one line; the second prints nothing; the three gates are green; the last two commands print nothing (nothing changed under the frozen paths).

- [ ] **Step 4: Commit**

```bash
git add docs/project/engine-deviations.md
git commit -m "docs: the deviation, a misshapen milestone is refused before anything starts

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

- [ ] **Step 5: Hand-off note**

In the hand-off, say: `StoryPreflightService.preflight`'s docstring was updated though the card does not list it (docstring only); `DryRunService.board`'s docstring was reviewed and left unchanged; which existing tests, if any, turned red and how their boards were reshaped (expected: none).

---

## Self-review (against the spec)

- §3.1 / §4.1 milestone run, fresh and resumed, the call only in `_plan`'s whole-milestone branch → Task 2 Step 4; resumed story run through `story_census` → Task 1 Step 8, tests Task 1 Step 5.
- §3.2 / §4.2 story census, after both cycle checks and before the `selected is None` return → Task 1 Step 8; story preflight and story preview through it, tests Task 1 Steps 3-4.
- §3.3 / §4.3 board `read` after `milestone_bases`, level order, finished milestones skipped, lookups before allowed → Task 3 Step 6; tests Task 3 Steps 2-3.
- §3.4 controller rows (run: 3 kinds; resume: 2 kinds), nothing recorded, dry-run property lists (story and board only) → Task 1 Step 6, Task 2 Step 2, Task 3 Step 4.
- §4.4 docstrings: `MilestonePreflightService.preflight` (Task 2 Step 5), `StoryCensusService.story_census` (Task 1 Step 8), `StoryPreflightService.preflight` and `DryRunService.story` (Task 1 Step 9), `DryRunService.board` reviewed (Task 1 Step 9), `BoardPreflightService.preflight` and `read` (Task 3 Step 7).
- §4.5 `CensusOrderError` on a board run → Task 3 Step 2 (`test_a_subtask_cycle_...`).
- §5.1-5.7 every named test exists, under the spec's names except where the spec gives none (5.1 test 5 is split into `test_a_resumed_story_run_judges_only_its_story` and `test_a_resumed_story_run_is_refused_for_its_own_story_alone`).
- §5.8 existing tests → Global Constraints and Task 4 Step 5. §5.9 no test-map change.
- §6 the deviation, real hashes and test names → Task 4.
- §7 gates and frozen paths → Task 4 Step 3.

---

## The spec

# 05.1.3.2 runs: the refusal in the preflights

Card `eff7756a`, the second subtask of story S3 ("The refusal", `2bedc329`) of milestone M05.1 ("card-shape rules a
run checks before it starts"), blocked by 05.1.3.1 (`b158edc7`, which added `CardShapeError` and `assert_card_shape`).
The parent design is `docs/superpowers/specs/2026-12-07-m051-card-shape-rules-design.md`, cited below as "design l. N".
Where this card and the design disagree, the design wins (card). No disagreement was found; section 4.5 names the
points the design leaves open and how this spec settles them.

This card wires the existing check into the three preflights that a milestone, a story and a board run go through, so
those runs (fresh and resumed) and the story and board dry runs refuse a misshapen milestone before anything starts,
and it writes the deviation. The milestone dry run is the next card's.

## 1. Inherited constraints

| Constraint | Source |
|---|---|
| The two rules (chain, depth) and the refusal text are `assert_card_shape`'s, from 05.1.3.1; reused, not edited | card; design l. 36-101 |
| `assert_card_shape(milestone, only=None)` judges the milestone's stories, only `only` when given; a cycle among a judged story's live subtasks raises `CensusOrderError` unchanged | `unlit/modules/runs/application/logic/assert_card_shape.py:7-21` |
| Where it fires: milestone run (fresh or resumed) in `MilestonePreflightService`, every story, after `CensusOrderError`/`DependencyCycleError`, before `ClaimedError` and the git refresh | design l. 106-108 |
| Story run (fresh or resumed) and its dry run in `StoryCensusService.story_census`, the named story only, after `StoryNotFoundError` and the two cycle refusals, before `StoryBlockedError` and any branch lookup | design l. 109 |
| Board run and its dry run in `BoardPreflightService.read`, every story of every open milestone, milestones in level order, the first misshapen one the refusal; after `MilestoneBlockersError` and all before it, before `ClaimedError` | design l. 110 |
| Each place is before any claim check, clock read, git call (refresh), write or launch | design l. 103-104 |
| A resume is judged like a fresh run and reports the refusal as any refusal | design l. 113-114 |
| A story run judges its own story, not its siblings; the cycle checks stay milestone-wide | design l. 115-116 |
| A board run is refused whole when one open milestone is misshapen | design l. 117-118 |
| `--card` is not judged | design l. 119, l. 210 |
| The refusal reaches the caller as `RunRefused` / `ResumeRefused` with type `CardShapeError`, exit 3; no change under `runs/contract/`, `unlit/cli/` or the controller | design l. 123-125; card |
| Nothing is written: no run row, claim, lease, event, comment, branch, worktree or file | design l. 126-127 |
| Every other refusal keeps its text and its place; a well-shaped board plans exactly as before | design l. 128-131 |
| The deviation section, in `engine-deviations.md`'s style: what `am` does, what `unlit` does, what it differs from, the commit, what the replay expects | design l. 134-139 |
| Tests: integration tier in `tests/modules/runs/application/services/test_{milestone_preflight,story_census,board_preflight,dry_run}_service.py` (the place among the other refusals, nothing read or written after it) and in `tests/modules/runs/application/test_run.py`, `test_resume.py` (one row per kind of run, nothing recorded, no git, no launch) | design l. 168-169 |
| Frozen: the envelope, exit codes 0/1/3, the event line and its ten kinds; the one new error type is `CardShapeError` | card; design l. 121-127 |
| `tests/scenario/` is not touched by this card | card; `CLAUDE.md` |
| No `#` comments in `unlit/` or `tests/`; docstrings state the contract only; no test reaches a private name; nothing skipped or xfail; no wall-clock assertion | `CLAUDE.md`; card |
| An existing test that turns red is read first; a misshapen board built on purpose for something else gets the right shape, the assertion kept | card |
| Placement: every test file named here exists and is in the integration tier (`uv run xarch where` on `test_story_census_service.py` and `test_run.py`: "test, integration tier", fakes from `tests/fakes/`, test code from `tests/modules/runs/` only); no new file | `AGENTS.md` |
| Gates, all green when the card ends: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` | `CLAUDE.md`; card |

## 2. Scope

In scope:

1. `unlit/modules/runs/application/services/milestone_preflight_service.py`: call the check, docstring of `preflight`.
2. `unlit/modules/runs/application/services/story_census_service.py`: call the check, docstring of `story_census`.
3. `unlit/modules/runs/application/services/board_preflight_service.py`: call the check, docstrings of `preflight` and
   `read`.
4. Docstrings only: `DryRunService.story` and `DryRunService.board` (`dry_run_service.py`), and
   `StoryPreflightService.preflight` (`story_preflight_service.py`), whose refusal lists would otherwise be stale. The
   card does not name the last one; updating it is a docstring change only, stated in the hand-off.
5. Tests, section 5.
6. `docs/project/engine-deviations.md`: one section appended at the end, section 6.

Out of scope:

- `DryRunService.milestone` (code and docstring), the replay's expectation and seam, the acceptance tests, the test-map
  row of `contract_run`: card 05.1.3.3 (design l. 111, l. 148-159, l. 195-196).
- `README.md`: card 05.1.3.4 (design l. 197-198).
- Any edit to `assert_card_shape`, `misplaced_cards`, `unchained_subtasks`, `CardShapeError`, `order_siblings`,
  `card_status`, `story_doneness`, `flatten_milestone`, `CardNode`.
- `runs/contract/`, `controller.py`, `unlit/cli/`, `reported_errors.py`: a `ValueError` already becomes `RunRefused`
  (`controller.py:161-162`) or `ResumeRefused` (`controller.py:256-258`) with its class name as the type.
- `CardPreflightService` and `run --card` (design l. 119, l. 210).
- Any extra check: no story-level cycle check in the board preflight, no flatten added there (section 4.5).
- Everything in design section 9 (l. 206-216).
- `tests/scenario/` (any file).

## 3. Observable behavior

`CardShapeError` below is the error `assert_card_shape` raises, with its exact text. In each service, "nothing behind"
means: no write through any port, no claim or lease asked, the clock unread, no git refresh, nothing launched.

### 3.1 Milestone run, fresh or resumed (`MilestonePreflightService.preflight`)

A fresh milestone run, and a resumed run whose `config.story_id` is `None`, judge every story of the milestone's tree
(`assert_card_shape(tree)`). Refusal order of `preflight` becomes:

`ValueError` (relative root, missing input) → on a resume `UnknownRunError` / `NotResumableError` → `BoardError` →
`MilestoneNotFoundError` / `NotResumableError` (milestone not on the board) → `CensusOrderError` /
`DependencyCycleError` → **`CardShapeError`** → `ClaimedError` → (fresh only) git refresh.

A resumed run whose `config.story_id` is set is a resumed story run: it judges only that story, through
`StoryCensusService.story_plan` (3.2), so its order is ... → `NotResumableError` (its story is no longer a child) →
`CensusOrderError` / `DependencyCycleError` → **`CardShapeError`** (its story only) → `StoryBlockedError` → branch
lookups → `ClaimedError`. A misshapen sibling story does not refuse it.

After `CardShapeError`: nothing behind (`live_claim` not asked, `refresh_git` not called, clock unread, no record).

### 3.2 Story run, fresh or resumed, and its dry run (`StoryCensusService.story_census`)

`story_census(tree, story, ...)` judges `story` alone (`assert_card_shape(tree, only=story.id)`), after the whole
tree's census and blocker-cycle check and before the open-blocker check and any `ref_exists`. Its refusal order:
`CensusOrderError` → `DependencyCycleError` → **`CardShapeError`** → `StoryBlockedError` → `WorkflowStepError` of a
lookup. A story out of play is judged as nothing (the rules answer nothing for it) and still gives no stories and asks
no git.

Through it, unchanged in code:

- `StoryPreflightService.preflight` (fresh story run): `ValueError` → `BoardError` → `StoryNotFoundError` →
  `BoardError` of the tree → the two cycles → **`CardShapeError`** → `StoryBlockedError` → lookup failure →
  `ClaimedError` → git refresh. After `CardShapeError`: nothing behind.
- The resumed story run (3.1).
- `DryRunService.story`: same order up to the lookups; after `CardShapeError` no lookup, nothing written.

A misshapen **sibling** of the named story (another story of the same milestone, unchained, without subtask or with a
card below a subtask) does not refuse a story run or a story preview.

### 3.3 Board run and its dry run (`BoardPreflightService.read`)

After `milestone_bases` and before the answer is built, `read` judges each open milestone in level order (the
`milestones` list it already holds, which `board_levels` built from open milestones only), `assert_card_shape(card)` on
each root's full subtree; the first that raises is the refusal. `preflight` calls `read` then the claim check, so its
order becomes:

`ValueError` (bound, base, root) → `BoardError` → `DependencyCycleError` (among milestones) → whatever the prefix
function raises → `ValueError` (missing, blank or shared prefix) → `WorkflowStepError` of a lookup →
`MilestoneBlockersError` → **`CardShapeError`** (or `CensusOrderError`, 4.5) for the first misshapen open milestone in
level order → `ClaimedError`.

- A finished (or out-of-play) milestone is not in `milestones`, so its shape is never judged and it never refuses a
  board run, however misshapen.
- The branch lookups made before the check stay as they are (design l. 110 puts the check after
  `MilestoneBlockersError`, which needs them); "no git" after the refusal means no refresh and no write.
- After the refusal: the claims are not asked, the clock is unread, nothing is written.
- `DryRunService.board` raises what `read` raises, so the board preview gets the same refusal, with nothing written.

### 3.4 Through the controller (`run`, `resume`)

| Kind | Command | Answer |
|---|---|---|
| milestone | `run --milestone M` on a misshapen M | `RunRefused(<text>, "CardShapeError")` |
| story | `run --story S` on a misshapen S | `RunRefused(<text>, "CardShapeError")` |
| board | `run --board` with a misshapen open milestone | `RunRefused(<text>, "CardShapeError")` |
| resumed milestone run | `resume <id>` after M became misshapen | `ResumeRefused("CardShapeError", <text>)` |
| resumed story run | `resume <id>` of a story run after S became misshapen | `ResumeRefused("CardShapeError", <text>)` |

In every row: no run recorded, no claim, no event, no launch, no detach, no git refresh. With `--dry-run`, the story
and board kinds answer the same `RunRefused` (the existing "same with or without dry run" property). The milestone dry
run is untouched by this card and still previews (05.1.3.3).

Note the constructor orders: `RunRefused(message, kind)` (`contract/results.py:77-83`), `ResumeRefused(kind, message)`
(`contract/results.py:238-243`).

### 3.5 Unchanged

- A well-shaped board: every existing test passes unchanged (design l. 128-131 reports a prototype doing exactly this).
- Every other refusal's text and relative place.
- `CardPreflightService` / `--card`.

## 4. Implementation constraints (for the planner)

### 4.1 Milestone preflight

In `_plan`, in the whole-milestone branch (`resumed is None or story_id is None`) only: call
`assert_card_shape(tree)` right after `plan_levels(...)` (which raises `DependencyCycleError`) and before `story_tips`
and the keys. Do **not** call it in `preflight` for every case: the resumed story run must judge its story only, which
it does through `story_plan` → `story_census`.

### 4.2 Story census

In `story_census`, right after `assert_no_blocker_cycles(full.stories)` and before the `selected is None` return:
`assert_card_shape(tree, only=story.id)`.

### 4.3 Board preflight

In `read`, after `bases = milestone_bases(...)`: `for card in milestones: assert_card_shape(card)`.

### 4.4 Docstrings

Contract only, each list of refusals brought up to date with `CardShapeError` in the place of section 3:
`MilestonePreflightService.preflight` (after the cycles, before `ClaimedError`; for a resumed story run after
`NotResumableError` and before `StoryBlockedError`), `StoryCensusService.story_census` (after the cycles, before
`StoryBlockedError`: "for `story` alone, a misshapen sibling being no refusal"), `StoryPreflightService.preflight`,
`DryRunService.story` (in its list of `story_census`' raises), `BoardPreflightService.preflight` (after
`MilestoneBlockersError`: "the first open milestone in level order whose stories are misshapen, or `CensusOrderError`
for a cycle among a judged story's subtasks"), `BoardPreflightService.read` ("the refusals are `preflight`'s up to
`CardShapeError`"), `DryRunService.board` (unchanged wording "raises what `read` raises" is enough; review it). No
docstring mentions `am`, history or the implementation.

### 4.5 Points the design leaves open, settled here

- **`CensusOrderError` in a board run.** `assert_card_shape` raises `CensusOrderError` for a cycle among a judged
  story's live subtasks. `read` did not flatten before, so a board run's preflight can now raise `CensusOrderError` at
  the card-shape place. Settled: accepted and documented in the docstrings and pinned by one test (5.4, test 6); no extra
  cycle check is added. A cycle among a milestone's *stories* is not seen by `read`, so a milestone that is both
  story-cyclic and misshapen answers `CardShapeError` in a board run (not pinned; the design asks for no new check).
- **The resumed story run.** Judged through `story_census`, so only its story, like a fresh story run (design l. 113,
  l. 115).
- **Board lookups before the refusal.** Allowed: the design's table places the check after `MilestoneBlockersError`,
  which depends on them.
- **`StoryPreflightService` docstring.** Updated though the card does not list it (card says "each touched
  docstring's list of refusals"; it lists a story run's refusals in order and would be stale).

## 5. Tests (written first, each failing for the right reason before its code)

All in the integration tier: the folder gives it (`xarch where`), the services are driven through `tests/fakes/`, and
the controller tests assert the `Result`. Shapes, built with `tests/modules/runs/application/services/board_seeds.py`
(`seed_story` chains its subtasks):

- **unchained**: a story seeded with one subtask, plus a second `add_card(parent_id=story)` with no `blocked_by`;
- **no subtask**: `seed_story(..., subtasks=0)` on an open story;
- **deep card**: an open `add_card(parent_id=<a subtask id>)`.

Tables follow `docs/project/testing.md` (one test named for the rule, `pytest.param(..., id=<outcome>)`, no
`if`/`for`/`try` in the body). Assertions pin the exact message where a test pins the refusal (or a `match=` on the
full text); the place tests may match on the error type.

### 5.1 `tests/modules/runs/application/services/test_milestone_preflight_service.py`

1. Table `test_a_misshapen_milestone_is_refused_leaving_nothing_behind`, one row per shape, on a fresh run: raises
   `CardShapeError` with the exact text, `behind() == ([], [], 0)`, `live_claim` not asked, no git refresh.
2. `test_a_sibling_cycle_is_refused_before_a_misshapen_story`: a milestone with two stories blocking each other and an
   unchained story → `CensusOrderError`.
3. `test_a_misshapen_milestone_is_refused_before_a_live_claim`: misshapen milestone and a live claim holder on its
   keys → `CardShapeError`, the clock unread.
4. `test_a_resumed_milestone_run_is_refused_when_its_milestone_became_misshapen`: a recorded resumable run, board
   then misshapen → `CardShapeError`, nothing behind.
5. `test_a_resumed_story_run_judges_only_its_story`: a recorded story run (`story_id` set) whose *sibling* is
   misshapen resumes normally (answer as for a well-shaped board); the same with its own story misshapen →
   `CardShapeError`.
6. `test_a_resumed_story_run_is_refused_for_its_shape_before_an_open_blocker`: its story misshapen and blocked by a
   reopened story → `CardShapeError`.

### 5.2 `tests/modules/runs/application/services/test_story_census_service.py`

1. Table `test_a_misshapen_story_is_refused_before_any_git`, one row per shape: `CardShapeError` with the exact text,
   `steps.journal == []`.
2. `test_a_misshapen_sibling_does_not_refuse_the_story`: the census of a well-shaped story whose sibling is unchained
   (and a row/second test with a sibling with no subtask) is what it was without the sibling's fault.
3. `test_a_misshapen_story_is_refused_before_its_open_blocker`: → `CardShapeError`, not `StoryBlockedError`, no
   lookup.
4. `test_a_cycle_elsewhere_wins_over_a_misshapen_story`: stories blocking each other plus the named story unchained →
   `CensusOrderError`, no lookup.

### 5.3 `tests/modules/runs/application/services/test_story_preflight_service.py`

1. `test_a_misshapen_story_is_refused_leaving_nothing_behind`: `CardShapeError`, `behind()` empty (no refresh, no
   clock, no record).
2. `test_a_misshapen_story_is_refused_before_a_live_claim`.
3. `test_a_cycle_is_refused_before_a_misshapen_story`.
4. `test_a_misshapen_sibling_does_not_refuse_a_story_run`: preflight answers as for a well-shaped milestone.

### 5.4 `tests/modules/runs/application/services/test_board_preflight_service.py`

1. Table `test_a_misshapen_open_milestone_is_refused_before_the_claim_check`, one row per shape, through `preflight`
   with `hold_every_card()`: `CardShapeError` with the exact text naming that milestone, the clock unread, nothing
   written, no refresh.
2. `test_the_first_misshapen_milestone_in_level_order_is_the_refusal`: two misshapen open milestones, the one board
   order lists first at the later level → the message names the earlier-level one.
3. `test_a_finished_misshapen_milestone_is_not_judged`: beside a well-shaped open milestone, a milestone root card
   whose own status is `done` (so `milestone_is_open` drops it, `milestone_is_open.py:13-23`, whatever is under it)
   holding an open story with two unchained open subtasks, which `assert_card_shape` alone would refuse →
   `preflight` answers normally, with only the open milestone in `milestones`.
4. `test_a_milestone_cycle_wins_over_a_misshapen_milestone` → `DependencyCycleError`.
5. `test_two_open_blockers_win_over_a_misshapen_milestone` → `MilestoneBlockersError`.
6. `test_a_subtask_cycle_in_an_open_milestone_is_refused_before_the_claim_check` → `CensusOrderError` (4.5).
7. A `CardShapeError` row in the existing `read`/`preflight` parity table (around l. 496-520), so `read` raises the same.

### 5.5 `tests/modules/runs/application/services/test_dry_run_service.py`

1. `test_a_story_preview_refuses_a_misshapen_story_before_any_lookup`: `CardShapeError`, `rig.journal == []`,
   `behind(rig) == NOTHING_WRITTEN`.
2. `test_a_story_preview_ignores_a_misshapen_sibling`: previews the story as before.
3. A row in the board refusal table (around l. 610-632): a misshapen open milestone → `CardShapeError`,
   `rig.journal == []`, nothing written (a board needing no lookup).
4. `DryRunService.milestone` gets no test here (05.1.3.3).

### 5.6 `tests/modules/runs/application/test_run.py`

1. Three rows in the `run` table: `a_misshapen_milestone` + `start(MILESTONE_RUN)`, `a_misshapen_story` +
   `start(RunStory(<story>, PREFIX))`, `a_misshapen_board_milestone` + `start(RunBoard())`, each answering
   `RunRefused(<exact text>, "CardShapeError")`. The two property tests do not iterate `RUN`; each picks its rows from
   an explicit list of ids. Add all three new ids to `REFUSED_BEFORE_THE_HAND_OFF` (same with or without detach), and
   only the story and board ids to `REFUSED_ALIKE_BY_A_DRY_RUN`: the milestone dry run previews until 05.1.3.3.
2. `test_a_misshapen_run_records_nothing_and_launches_nothing`, parametrized over the three kinds: after `run`, no
   run in the records, no claim, no event, nothing launched or detached, no git refresh.

### 5.7 `tests/modules/runs/application/test_resume.py`

1. Two rows in the `test_resume` table: a milestone resume rig (`a_milestone_resume_rig`) whose board is then made
   misshapen, and the same with `config.story_id` set to a story made misshapen (`a_milestone_resume_rig(story_id=...)`;
   each row passes its own builder as `rigged`'s `build`, the board reshaped inside it); each answers
   `ResumeRefused("CardShapeError", <exact text>)`.
2. `test_a_misshapen_resume_records_nothing_and_launches_nothing`: the recorded run is unchanged (status not
   `started`), no event, nothing launched.

### 5.8 Existing tests

If one turns red, read it first: if it built a misshapen board to prove something else, give its board the right shape
and keep its assertion (card). The design reports none turned (l. 128-130); the hand-off names any that did.

### 5.9 The meta-tests

`tests/architecture/` runs in the gate; no test-map row changes on this card (05.1.3.3 owns `replay.md`).

## 6. The deviation

Append at the end of `docs/project/engine-deviations.md` (after "A board preflight derives every prefix ..."), in the
file's style (bold-labelled bullets):

```
## A misshapen milestone is refused before anything starts

- **`am`.** <runs a story's unchained subtasks in creation order, stacked in that order (order_siblings, stack_bases);
  plans nothing for an open story with no subtask and reports it already done; ignores an open card below a subtask,
  while milestone_is_open counts it, so a board run calls that milestone open for ever> (design l. 23-30, l. 136)
- **`unlit`.** <a milestone, story or board run, fresh or resumed, and the story and board dry runs refuse with
  `CardShapeError` before any claim, clock read, git refresh, write or launch; the text; where each run judges
  (whole milestone / named story only / every open milestone in level order)>
- **Differs from.** No recording: no recorded milestone, story or board run has such a board; the one recorded dry run
  of one (`contract_run`, `dry-run-creates-nothing`) is card 05.1.3.3's. The pins are
  `tests/modules/runs/application/services/<file>::<test>` (at least one per service, and the `run`/`resume` rows).
- **Commit.** `<short hash of the code commit>`.
- **Milestone 5.** The replay expects nothing different yet.
```

The commit hash is the code commit's, so the code is committed before the doc section is written.

## 7. Done when

- The three calls are in place exactly as in section 4; the docstrings of 4.4 are up to date with `CardShapeError` in its place.
- Every test of section 5 exists, was red before its code and is green.
- The deviation section is appended with a real commit hash and real test names.
- `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` are green; nothing under `tests/scenario/`,
  `runs/contract/`, `controller.py` or `unlit/cli/` changed.
<!-- task-pipeline: validated -->
