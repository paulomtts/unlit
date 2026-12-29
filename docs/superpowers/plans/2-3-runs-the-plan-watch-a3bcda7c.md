# 2.3 runs: the plan watch — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One service per run, `PlanWatchService`, answers right before a card starts whether the board still gives the plan in force, and once it says "no" keeps saying "no" until the run tells it the new plan with `replanned`.

**Architecture:** A new file `unlit/modules/runs/application/services/plan_watch_service.py` holds the board port, the repository root, the held milestone node, the built ids, the still-remaining ids, the taken ids and the `asked` flag, all behind one `threading.Lock`. `pick` reads the milestone's tree once through `RunsBoard.tree` and asks the existing pure `drifted(flatten_milestone(held), flatten_milestone(read), settled)`; it never replaces the held node. `replanned` swaps the held node, `built` and `remaining`, and clears `asked`.

**Tech Stack:** Python 3.13, `threading.Lock`, pydantic `CardNode`, pytest over the program wired by `bootstrap/` (`wired`, `added`, `marked` in `tests/modules/runs/application/wired.py`; `a_board`, `a_story`, `two_stories` in `tests/modules/runs/application/services/milestone_program.py`).

**Spec:** `docs/superpowers/specs/2-3-runs-the-plan-watch-a3bcda7c.md` (appended below in full under "The spec"; read it before starting).

## Global Constraints

- Two new files only: `unlit/modules/runs/application/services/plan_watch_service.py` (part `application/services/` of `runs`) and `tests/modules/runs/application/services/test_plan_watch_service.py` (integration tier). Run `uv run xarch where <path>` before creating each.
- The service may import the module's `application/logic/`, `domain/`, `application/ports/`, and the standard library (`threading`, `collections.abc`, `pathlib`). No other module, no `_name` from another file.
- Signatures, exactly: `PlanWatchService(board: RunsBoard, root: Path, milestone: CardNode, built: Collection[str] = ())`; `asked` property → `bool`; `taken` property → `frozenset[str]`; `pick(self, subtask_id: str | None) -> bool`; `replanned(self, milestone: CardNode, built: Collection[str] = (), remaining: Collection[str] = ()) -> None`.
- Construction reads nothing from the board; `replanned` and the properties read nothing from the board and raise nothing.
- Settled = (`taken` less the still-remaining ids) ∪ `built`. The service compares the board with the board, never with a plan's census.
- `pending_work.py`, `flatten_milestone.py`, the `RunsBoard` port, the domain, `bootstrap/` and `tests/fakes/` are not changed. No stored shape, notice, command or option changes.
- A `CensusOrderError` from `flatten_milestone` is not caught (card 2.4 changes it). No `misplaced` comparison, no `settle()` (cards 2.4, 2.5).
- No `#` comments in `unlit/` or `tests/` (the `xarch` guard `no-comments`); docstrings state the contract only: no history, no milestone names, no implementation notes.
- Every new public name is reached by a test (`dead-code.untested`); no method that only forwards (`pass-through`).
- Tests run real code wired by `bootstrap/`; change the board between picks only with `added` and `marked`; nothing added to `tests/fakes/`; no sleeps, no wall clock, no racing threads; nothing touches the machine's `unlit` data folder.
- Ruff line length is 140 (`ruff.toml`).
- At most 300 changed lines (`git diff -M --numstat`); this plan adds about 275. If it passes 300, drop `test_a_board_that_cannot_be_read_raises_and_leaves_the_watch_as_it_was` first; if still over, stop and say so (the split: service plus the Task 1 tests, then the `replanned` tests).
- Temporary files only via `tempfile` or `tmp_path` (none are needed here).
- Never loosen the profile, a guard, a gate or an existing test.
- STEP LIMIT: run only the one test file and the two checks; the verify step runs the full gates.

## Review Focus

1. A `BoardError` from `board.tree` mid-pick must leave `asked` and `taken` unchanged and the watch usable — pinned by `test_a_board_that_cannot_be_read_raises_and_leaves_the_watch_as_it_was` (Task 2), which also replans onto a real node and picks `True` afterwards.
2. `replanned` replaces `built` (and `remaining`), never merges: a card built in the old plan is no longer settled after a `replanned` that does not name it — pinned by `test_replanned_drops_the_built_cards_it_is_not_given` (Task 2).
3. A subtask named by a pick that answers `False` is not taken (and a still-remaining id stays remaining: the drift branch only sets `asked`, and nothing is observable until `replanned` resets `remaining`) — `taken == {a1}` in `test_a_card_added_since_stops_the_next_pick` and `taken` empty in the stickiness test (Task 1).
4. `taken` read while another thread picks never raises and never shows a half update: the lock is held around the read too, and each read returns a new frozenset. Stated in the docstring, not raced in a test (no test may wait on timing); `test_taken_is_a_copy_the_caller_cannot_change_the_watch_through` (Task 1) pins that a read is a fresh frozenset.
5. A `subtask_id` that is not on the board (or is a story id) is just taken on no drift; the service does not check it — pinned by `test_a_name_not_on_the_board_is_taken_as_given` (Task 1).

---

### Task 1: `PlanWatchService` with `pick`, `asked` and `taken`

**Files:**
- Create: `unlit/modules/runs/application/services/plan_watch_service.py`
- Test: `tests/modules/runs/application/services/test_plan_watch_service.py` (new)

**Interfaces:**
- Consumes:
  - `RunsBoard.tree(card_id: str, *, repo_dir: Path | None = None) -> CardNode` from `unlit/modules/runs/application/ports/runs_board.py` (unknown id → `BoardError`; every read fresh).
  - `CardNode` from `unlit/modules/runs/domain/published.py` (fields `id`, `title`, `status`, `children`, `blocked_by`, ...).
  - `flatten_milestone(root: CardNode, branches=None) -> Census` from `unlit/modules/runs/application/logic/flatten_milestone.py`.
  - `drifted(before: Census, after: Census, settled: Collection[str]) -> bool` from `unlit/modules/runs/application/logic/pending_work.py` (already widens `settled` by every subtask finished in both).
  - Test helpers: `two_stories() -> Wired` (milestone `M`; story `A` with `a1` then `a2`; story `B` with `b1`) from `tests/modules/runs/application/services/milestone_program.py`; `CardSeed(title, parent=None, blocked_by=(), status=None)`, `Wired` (frozen dataclass with `ids: Mapping[str, str]`), `added(w, cards) -> dict[str, str]` (answers new title → id, leaves `w.ids` alone), `marked(w, title, status)` from `tests/modules/runs/application/wired.py`; `REPO` from `tests.fakes.edges`.
- Produces: `PlanWatchService(board: RunsBoard, root: Path, milestone: CardNode, built: Collection[str] = ())` with `asked: bool`, `taken: frozenset[str]`, `pick(subtask_id: str | None) -> bool`. Task 2 adds `replanned`. Test helpers in the test file used by Task 2: `held(w: Wired) -> CardNode`, `watching(w: Wired, built: Sequence[str] = ()) -> PlanWatchService`, `ids(w: Wired, *titles: str) -> frozenset[str]`, `with_a3(w: Wired, status: str | None = None) -> Wired`.

- [ ] **Step 1: Check where the files go**

Run: `uv run xarch where unlit/modules/runs/application/services/plan_watch_service.py`
Expected: `part: application/services/ in module 'runs'`, `tested by: integration tier: tests/modules/runs/application/services/test_plan_watch_service.py`.

Run: `uv run xarch where tests/modules/runs/application/services/test_plan_watch_service.py`
Expected: `kind: test, integration tier`, `may import: ... bootstrap/`, `fakes: may import tests/fakes/`.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/runs/application/services/test_plan_watch_service.py` with exactly:

```python
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

from tests.fakes.edges import REPO
from tests.modules.runs.application.services.milestone_program import two_stories
from tests.modules.runs.application.wired import CardSeed, Wired, added, marked
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
from unlit.modules.runs.domain.published import CardNode


class CountedBoard:
    """The real board of a test, counting each `tree` it is asked."""

    def __init__(self, board: RunsBoard) -> None:
        self.board = board
        self.trees = 0

    def tree(self, card_id: str, *, repo_dir: Path | None = None) -> CardNode:
        self.trees += 1
        return self.board.tree(card_id, repo_dir=repo_dir)


def held(w: Wired) -> CardNode:
    """The milestone `M` as the board gives it now."""
    return w.app.ports.runs.board.tree(w.ids["M"], repo_dir=REPO)


def watching(w: Wired, built: Sequence[str] = ()) -> PlanWatchService:
    """A watch over the real board of `w`, holding `M` as the board gives it now, the cards titled `built` built."""
    return PlanWatchService(w.app.ports.runs.board, REPO, held(w), [w.ids[title] for title in built])


def ids(w: Wired, *titles: str) -> frozenset[str]:
    return frozenset(w.ids[title] for title in titles)


def with_a3(w: Wired, status: str | None = None) -> Wired:
    """`w` with a subtask `a3` added under `A`, blocked by `a2`, in `status` when one is given."""
    return replace(w, ids={**w.ids, **added(w, [CardSeed("a3", parent="A", blocked_by=["a2"], status=status)])})


def test_an_unchanged_board_lets_every_card_start() -> None:
    w = two_stories()
    watch = watching(w)

    picks = [watch.pick(w.ids[title]) for title in ("a1", "a2", "b1")] + [watch.pick(None)]

    assert picks == [True, True, True, True]
    assert watch.taken == ids(w, "a1", "a2", "b1")
    assert watch.asked is False


def test_a_card_added_since_stops_the_next_pick() -> None:
    w = two_stories()
    watch = watching(w)
    assert watch.pick(w.ids["a1"]) is True
    w = with_a3(w)

    assert watch.pick(w.ids["a2"]) is False
    assert watch.asked is True
    assert watch.taken == ids(w, "a1")


def test_a_card_added_and_already_finished_stops_the_next_pick() -> None:
    w = two_stories()
    watch = watching(w)
    assert watch.pick(w.ids["a1"]) is True
    w = with_a3(w, status="done")

    assert watch.pick(w.ids["a2"]) is False
    assert watch.asked is True


def test_once_one_pick_stopped_every_pick_stops_until_replanned() -> None:
    w = two_stories()
    board = CountedBoard(w.app.ports.runs.board)
    watch = PlanWatchService(board, REPO, held(w))
    w = with_a3(w)
    assert watch.pick(w.ids["a1"]) is False
    marked(w, "a3", "canceled")

    assert watch.pick(w.ids["b1"]) is False
    assert watch.pick(None) is False
    assert watch.asked is True
    assert watch.taken == frozenset()
    assert board.trees == 1


def test_a_pick_that_names_no_card_takes_none() -> None:
    w = two_stories()
    watch = watching(w)

    assert watch.pick(None) is True
    assert watch.taken == frozenset()
    marked(w, "a1", "done")
    assert watch.pick(w.ids["a2"]) is False


def test_a_mark_written_on_a_built_card_stops_nothing() -> None:
    w = two_stories()
    watch = watching(w, built=["a1"])
    marked(w, "a1", "done")

    assert watch.pick(w.ids["a2"]) is True
    assert watch.asked is False


def test_a_name_not_on_the_board_is_taken_as_given() -> None:
    w = two_stories()
    watch = watching(w)

    assert watch.pick("not-a-card") is True
    assert watch.pick(w.ids["A"]) is True
    assert watch.taken == frozenset({"not-a-card", w.ids["A"]})


def test_taken_is_a_copy_the_caller_cannot_change_the_watch_through() -> None:
    w = two_stories()
    watch = watching(w)
    before = watch.taken
    watch.pick(w.ids["a1"])

    assert before == frozenset()
    assert watch.taken == ids(w, "a1")
    assert watch.taken is not watch.taken
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_plan_watch_service.py`
Expected: FAIL — collection error `ModuleNotFoundError: No module named 'unlit.modules.runs.application.services.plan_watch_service'`.

- [ ] **Step 4: Write the minimal implementation**

Create `unlit/modules/runs/application/services/plan_watch_service.py` with exactly:

```python
import threading
from collections.abc import Collection
from pathlib import Path

from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
from unlit.modules.runs.application.logic.pending_work import drifted
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.domain.published import CardNode


class PlanWatchService:
    """Answers, right before a card starts, whether the board still gives the plan in force.

    The measure is `milestone`, the node of the board's tree the plan was made from, exactly as the board gave it; the
    watch compares the board read now with that node, never with a plan's census. Construction reads nothing from the
    board and raises nothing. A card is settled, and never compared, when a pick took it or when it is in `built`, the
    cards the plan reads finished and the board does not. Safe to call from several threads: one lock is held around
    every read and write of the watch's state and around the board read of a pick, so two picks never interleave.
    """

    def __init__(self, board: RunsBoard, root: Path, milestone: CardNode, built: Collection[str] = ()) -> None:
        self._board = board
        self._root = root
        self._lock = threading.Lock()
        self._milestone = milestone
        self._built = frozenset(built)
        self._taken: set[str] = set()
        self._asked = False

    @property
    def asked(self) -> bool:
        """True from a pick that answered `False` on; false at construction."""
        with self._lock:
            return self._asked

    @property
    def taken(self) -> frozenset[str]:
        """Every subtask id a pick ever took, since construction; it never shrinks. A new frozenset each read, taken
        under the watch's lock, so it never shows half a pick."""
        with self._lock:
            return frozenset(self._taken)

    def pick(self, subtask_id: str | None) -> bool:
        """Whether `subtask_id` may start: true when the board's pending work has not drifted from the held node's.

        When `asked` is true it answers `False` and reads nothing. Otherwise it reads the held node's tree once from
        the board at the watch's root and compares the pending work of both, settled cards left out (`drifted`). With
        no drift, a `subtask_id` that is not `None` is taken as given, unchecked, and the answer is `True`; `None` takes
        nothing. With drift the answer is `False`, `asked` becomes true and nothing is taken. The held node is never
        replaced by the node read. A `BoardError` of the read, or a `CensusOrderError` of either tree, propagates
        unchanged, leaving `asked` and `taken` as they were.
        """
        with self._lock:
            if self._asked:
                return False
            now = self._board.tree(self._milestone.id, repo_dir=self._root)
            settled = self._taken | self._built
            if drifted(flatten_milestone(self._milestone), flatten_milestone(now), settled):
                self._asked = True
                return False
            if subtask_id is not None:
                self._taken.add(subtask_id)
            return True
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_plan_watch_service.py`
Expected: PASS — 8 passed.

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no findings (in particular no `no-comments`, `dead-code.untested`, `pass-through` or import-boundary finding for the two new files).

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/services/plan_watch_service.py tests/modules/runs/application/services/test_plan_watch_service.py
git commit -m "feat(runs): the plan watch stops a card when the board drifted"
```

---

### Task 2: `replanned`, the still-remaining cards, and a board that cannot be read

**Files:**
- Modify: `unlit/modules/runs/application/services/plan_watch_service.py` (the whole file as written in Task 1)
- Test: `tests/modules/runs/application/services/test_plan_watch_service.py` (two import lines at the top; append five tests at the end)

**Interfaces:**
- Consumes: everything Task 1 produced — `PlanWatchService`, and in the test file `held(w)`, `watching(w, built=...)`, `ids(w, *titles)`, `with_a3(w, status=None)`; `BoardError` from `unlit/modules/runs/domain/errors.py`; `CardNode(id=..., title=..., status=...)`.
- Produces: `PlanWatchService.replanned(self, milestone: CardNode, built: Collection[str] = (), remaining: Collection[str] = ()) -> None`, used by cards 4.x (the replan). Settled becomes (`taken` − still remaining) ∪ `built`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/application/services/test_plan_watch_service.py`, add `import pytest` as the first import after the standard-library block, so the top of the file reads:

```python
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

import pytest

from tests.fakes.edges import REPO
```

and add, after the line `from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService`, the line:

```python
from unlit.modules.runs.domain.errors import BoardError
```

Then append at the end of the file:

```python
def test_after_replanned_the_new_board_is_the_measure() -> None:
    w = two_stories()
    watch = watching(w)
    w = with_a3(w)
    assert watch.pick(w.ids["a1"]) is False

    watch.replanned(held(w))

    assert watch.asked is False
    assert watch.pick(w.ids["a1"]) is True
    marked(w, "b1", "canceled")
    assert watch.pick(w.ids["a2"]) is False


def test_replanned_drops_the_built_cards_it_is_not_given() -> None:
    w = two_stories()
    watch = watching(w, built=["a1"])

    watch.replanned(held(w), built=[w.ids["b1"]])
    marked(w, "a1", "done")

    assert watch.pick(w.ids["a2"]) is False


def test_a_taken_card_planned_again_and_canceled_stops_its_pick() -> None:
    w = two_stories()
    watch = watching(w)
    assert watch.pick(w.ids["a1"]) is True
    marked(w, "a1", "done")
    marked(w, "a1", "todo")
    watch.replanned(held(w), remaining=[w.ids["a1"]])
    marked(w, "a1", "canceled")

    assert watch.pick(w.ids["a1"]) is False
    assert watch.asked is True
    assert w.ids["a1"] in watch.taken


def test_a_card_planned_again_is_settled_once_it_is_picked() -> None:
    w = two_stories()
    watch = watching(w)
    assert watch.pick(w.ids["a1"]) is True
    marked(w, "a1", "done")
    marked(w, "a1", "todo")
    watch.replanned(held(w), remaining=[w.ids["a1"]])

    assert watch.pick(w.ids["a1"]) is True
    marked(w, "a1", "done")
    assert watch.pick(w.ids["a2"]) is True


def test_a_board_that_cannot_be_read_raises_and_leaves_the_watch_as_it_was() -> None:
    w = two_stories()
    watch = PlanWatchService(w.app.ports.runs.board, REPO, CardNode(id="nope", title="M", status="todo"))

    with pytest.raises(BoardError):
        watch.pick(w.ids["a1"])

    assert watch.asked is False
    assert watch.taken == frozenset()
    watch.replanned(held(w))
    assert watch.pick(w.ids["a1"]) is True
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_plan_watch_service.py`
Expected: FAIL — the five new tests fail with `AttributeError: 'PlanWatchService' object has no attribute 'replanned'`; the eight Task 1 tests pass.

- [ ] **Step 3: Write the implementation**

Replace the whole of `unlit/modules/runs/application/services/plan_watch_service.py` with exactly:

```python
import threading
from collections.abc import Collection
from pathlib import Path

from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
from unlit.modules.runs.application.logic.pending_work import drifted
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.domain.published import CardNode


class PlanWatchService:
    """Answers, right before a card starts, whether the board still gives the plan in force.

    The measure is `milestone`, the node of the board's tree the plan was made from, exactly as the board gave it; only
    `replanned` changes it, and the watch compares the board read now with it, never with a plan's census.
    Construction reads nothing from the board and raises nothing. A card is settled, and never compared, when a pick
    took it and it is not still remaining, or when it is in `built`, the cards the plan reads finished and the board
    does not. Safe to call from several threads: one lock is held around every read and write of the watch's state and
    around the board read of a pick, so two picks never interleave and `taken` never loses an id.
    """

    def __init__(self, board: RunsBoard, root: Path, milestone: CardNode, built: Collection[str] = ()) -> None:
        self._board = board
        self._root = root
        self._lock = threading.Lock()
        self._milestone = milestone
        self._built = frozenset(built)
        self._remaining: frozenset[str] = frozenset()
        self._taken: set[str] = set()
        self._asked = False

    @property
    def asked(self) -> bool:
        """True from a pick that answered `False` until the next `replanned`; false at construction."""
        with self._lock:
            return self._asked

    @property
    def taken(self) -> frozenset[str]:
        """Every subtask id a pick ever took, since construction; it never shrinks, not even at `replanned`. A new
        frozenset each read, taken under the watch's lock, so it never shows half a pick."""
        with self._lock:
            return frozenset(self._taken)

    def pick(self, subtask_id: str | None) -> bool:
        """Whether `subtask_id` may start: true when the board's pending work has not drifted from the held node's.

        When `asked` is true it answers `False` and reads nothing. Otherwise it reads the held node's tree once from
        the board at the watch's root and compares the pending work of both, settled cards left out (`drifted`). With
        no drift, a `subtask_id` that is not `None` is taken as given, unchecked, and stops being still remaining, so
        it is settled from then on; the answer is `True`. `None` takes and settles nothing. With drift the answer is
        `False`, `asked` becomes true, nothing is taken and nothing stops being remaining. The held node is never
        replaced by the node read, so a change undone before the next pick is no drift. A `BoardError` of the read, or
        a `CensusOrderError` of either tree, propagates unchanged, leaving `asked` and `taken` as they were.
        """
        with self._lock:
            if self._asked:
                return False
            now = self._board.tree(self._milestone.id, repo_dir=self._root)
            settled = (self._taken - self._remaining) | self._built
            if drifted(flatten_milestone(self._milestone), flatten_milestone(now), settled):
                self._asked = True
                return False
            if subtask_id is not None:
                self._taken.add(subtask_id)
                self._remaining = self._remaining - {subtask_id}
            return True

    def replanned(self, milestone: CardNode, built: Collection[str] = (), remaining: Collection[str] = ()) -> None:
        """From now on `milestone` is the measure, `built` the built cards and `remaining` exactly the still remaining
        ones, the ids the new plan will build: a taken card among them is compared again until a pick names it. The
        previous measure, built and remaining ids are dropped, not merged. `asked` becomes false; `taken` stays as it
        was. Reads nothing from the board and raises nothing."""
        with self._lock:
            self._milestone = milestone
            self._built = frozenset(built)
            self._remaining = frozenset(remaining)
            self._asked = False
```

- [ ] **Step 4: Run the tests and checks to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_plan_watch_service.py`
Expected: PASS — 13 passed.

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no findings (in particular `replanned` is reached by a test, no `pass-through`, no `no-comments`).

Run: `git diff -M --numstat 6a77ccfa -- unlit tests`
Expected: the two new files (committed in Task 1 plus this task's working-tree changes), about 275 lines added in total (under 300). If over 300, delete `test_a_board_that_cannot_be_read_raises_and_leaves_the_watch_as_it_was` and the `pytest` and `BoardError` imports; if still over, stop and say so.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/services/plan_watch_service.py tests/modules/runs/application/services/test_plan_watch_service.py
git commit -m "feat(runs): the plan watch takes a new plan as its measure"
```

---

## Self-review against the spec

- Class, constructor signature, nothing read at construction, `asked` false and `taken` empty at start: Task 1 Step 4; `test_an_unchanged_board_lets_every_card_start`, `test_once_one_pick_stopped_every_pick_stops_until_replanned` (the counted board reads once in total, so construction read nothing).
- One lock around state and the read: both versions of the file; stated in the class and `taken` docstrings (Review Focus 4).
- `pick` steps 1–4: sticky `False` with no read (stickiness test, `board.trees == 1`); one read and `drifted` over the held node and the read node with settled = (taken − remaining) ∪ built (Task 2 Step 3); take and settle on no drift (`test_a_card_planned_again_is_settled_once_it_is_picked`); `pick(None)` takes and settles nothing (`test_a_pick_that_names_no_card_takes_none`); drift sets `asked`, takes nothing, keeps the held node (`test_a_card_added_since_stops_the_next_pick`, stickiness test where the board returns to the held shape and picks stay `False`).
- R-ADD (added subtask, also already `done`): the two added-card tests. R-CANCEL: `b1` canceled in `test_after_replanned_the_new_board_is_the_measure`, `a1` canceled in `test_a_taken_card_planned_again_and_canceled_stops_its_pick`. R-ORDER is a consequence of `drifted` (card 2.1's tests); no extra test, as the spec's table has none.
- Marks on settled cards pass: `test_a_mark_written_on_a_built_card_stops_nothing`, `test_a_card_planned_again_is_settled_once_it_is_picked`.
- `replanned` replaces measure, built and remaining, clears `asked`, keeps `taken`, reads nothing: Task 2 Step 3; `test_after_replanned_the_new_board_is_the_measure`, `test_replanned_drops_the_built_cards_it_is_not_given`, `a1 in taken` after the replan.
- Error paths: `BoardError` propagates with state unchanged and the watch usable — the last test. `CensusOrderError` propagates uncaught by construction (no `try` in `pick`; computed before any state write).
- Docstrings: contract only, no milestone names or history.
- Every spec table row is a test with the spec's name; three extra tests pin Review Focus 2, 4 and 5. No `tests/fakes/` change; `CountedBoard` lives in the test file and forwards to the real port.
- Types match across tasks: `held`, `watching`, `ids`, `with_a3` defined in Task 1 and used unchanged in Task 2; `replanned(milestone, built=(), remaining=())` as in the spec.

---

## The spec

The full spec follows, verbatim except that its headings are one level deeper, so the plan travels with it.

## 2.3 runs: the plan watch — design spec

Card `a3bcda7c`, plan key `live-board-3/watch-drift`, plan card 3.3 (this milestone's 2.3). Kind: behavior.
About 270 counted lines, code and tests together, in two new files. Blocked by card 2.2 (`e69b2480`, done).

### Goal

One service per run answers, right before a card starts, whether the board still gives the plan in force. When it
does not, the service says "no" and asks for a replan, and keeps saying "no" until the run tells it the new plan.

### Inherited constraints

Parent design: `docs/superpowers/specs/2026-12-28-live-board-3-design.md` on branch `docs/live-board-3-spec`
(read with `git show docs/live-board-3-spec:<path>`). Line numbers are of that file. Plan:
`docs/superpowers/plans/2026-12-28-live-board-3.md` on the same branch, card 3.3 and "Rules for every card"
(lines 45–75). Where the card text differs from either, the card wins.

- Section 4, lines 306–311 (*Taken*, *Settled*): taken is every subtask this process started, ever; a settled card
  is never compared; a taken card the new plan holds as remaining is not settled until its lane picks it again;
  cards the plan reads finished and the board does not are settled.
- Section 4, lines 312–316 (*Pending work*, *Drift*): drift is a difference in pending work between the board read
  now and the board as it was read for the plan in force. `drifted` (card 2.1,
  `unlit/modules/runs/application/logic/pending_work.py:30`) already computes it and already widens `settled` by
  every subtask finished in both boards.
- Section 4, lines 322–327: no write of the run is drift. The service relies on that by keeping the run's own
  cards settled (taken and `built`); it does not filter writes itself.
- Section 6.2, lines 527–542: `PlanWatchService(board, root, milestone, built=())`, one per run, one lock around its
  state and its read; `pick`, `asked`, `taken`, `replanned`; it compares the board with the board, never with the
  plan's census (line 542).
- Section 6.2, line 565: a service may not build another service. This service builds none and holds no run
  records; the card's stop condition is not met.
- Requirements `R-ADD` (line 209), `R-CANCEL` (line 210), `R-ORDER` (line 211): an added card, a canceled card and a
  reordered board each change pending work, so each is drift at the next pick. Acting on the drift (the replan) is
  card 4.x work, not this card's.
- Plan rules (lines 47–75) and the repository's `CLAUDE.md`: gates green with this card alone; no `#` comments;
  contract-only docstrings; every new public name reached by a test (`dead-code.untested`); no method that only
  forwards (`pass-through`); no `_name` imported across modules; tests run real code wired by `bootstrap/`, nothing
  added to `tests/fakes/`; no sleeps and no wall clock in tests; no stored shape changes.

#### Where this card deliberately narrows design 6.2

Design 6.2 (lines 534–540) also has the pick compare `misplaced` of the two trees, answer `False` on a
`CensusOrderError`, and offer `settle()`. Per the card these belong to sibling cards: cards at the wrong depth and a
cycle to 2.4, `settle` to 2.5. In this card a `CensusOrderError` raised by `flatten_milestone` is not caught: it
propagates from `pick`, with the state left as it was (see *Error paths*). Card 2.4 changes that.

### Inputs (existing, not changed)

- `RunsBoard.tree(card_id, *, repo_dir)` → `CardNode`, `unlit/modules/runs/application/ports/runs_board.py:22`;
  an unknown id is a `BoardError`; every read is fresh (nothing cached).
- `CardNode`, `unlit/modules/runs/domain/published.py:56`.
- `flatten_milestone(root)` → `Census`, `unlit/modules/runs/application/logic/flatten_milestone.py:9`: drops
  out-of-play cards at every depth; raises `CensusOrderError` on a cycle.
- `drifted(before, after, settled)` → `bool`, `unlit/modules/runs/application/logic/pending_work.py:30`.
- `BoardError`, `CensusOrderError`, `unlit/modules/runs/domain/errors.py`.

### Behavior

New file `unlit/modules/runs/application/services/plan_watch_service.py` (part `application/services/` of `runs`,
integration tier; may import the module's `logic`, `domain`, `ports`, and the standard library's `threading`). Run
`uv run xarch where <path>` before creating each file.

#### `PlanWatchService(board: RunsBoard, root: Path, milestone: CardNode, built: Collection[str] = ())`

- `milestone` is the node of the board's tree the plan was made from, exactly as the board gave it (the held node).
  `built` holds the ids of the cards the plan reads finished and the board does not.
- Construction reads nothing from the board and raises nothing for any arguments of these types.
- Starts with `asked` false and `taken` empty; nothing is remaining.
- Safe to call from several threads: one lock is held around every read and write of its state and around the board
  read inside `pick`, so two picks never interleave and `taken` never loses an id.

#### State a caller can observe

- `asked` (property, `bool`): true from a pick that answered `False` until the next `replanned`.
- `taken` (property, `frozenset[str]`): every subtask id a pick ever took, since construction; never shrinks, not
  even at `replanned`. A new frozenset each read; changing nothing.

#### `pick(self, subtask_id: str | None) -> bool`

1. When `asked` is true: answers `False`. The board is not read; nothing changes.
2. Otherwise it reads `board.tree(<held node>.id, repo_dir=root)` once and answers whether the board drifted:
   `drifted(flatten_milestone(<held node>), flatten_milestone(<node read>), <settled>)`, where
   `<settled>` = (`taken` less the *still remaining* ids) ∪ `built`, and the *still remaining* ids are those named
   `remaining` at the last `replanned` that no pick has named since.
3. No drift: when `subtask_id` is not `None` it is added to `taken` and, if it was still remaining, stops being so
   (it is settled again from now on). Answers `True`. `pick(None)` takes nothing and settles nothing.
4. Drift: answers `False`; `asked` becomes true; `subtask_id` is not taken; the held node does not change.

The held node is never replaced by a node read in `pick`: only `replanned` changes the measure. So a change the
watch did not stop for (a settled card's status) stays invisible, and a change undone before the next pick is
not drift.

Consequences a caller can rely on (all through `drifted`):

- A subtask or a story added under the milestone since the held node, in any status but out of play, is drift —
  also when the added subtask is already `done` (R-ADD).
- A card of the held node canceled or archived since, when not settled, is drift (R-CANCEL); so is a changed
  `blocked_by` or order among unsettled cards (R-ORDER).
- A status written on a settled card (taken and not still remaining, or in `built`) is not drift: this is how the
  run's own marks on cards it built pass.
- A subtask moving between `todo`, `blocked` and `in_progress` is not drift; becoming finished is, unless settled.
- Titles, descriptions, story and milestone statuses are never compared.

#### `replanned(self, milestone: CardNode, built: Collection[str] = (), remaining: Collection[str] = ()) -> None`

- From now on `milestone` is the held node and `built` the built cards; the previous ones are dropped (not merged).
- The still remaining ids become exactly `remaining` (the ids the new plan will build); earlier remaining ids are
  dropped.
- `asked` becomes false. `taken` stays as it was. Reads nothing from the board.
- Why `remaining`: a built card set back to `todo` can be planned again; it was taken, but until its lane picks it
  again an edit of it, a cancel among them, must be seen.

#### Error paths

- A `BoardError` from `board.tree` propagates from `pick` unchanged (same object). `asked` and `taken` are left as
  they were, and the watch is usable afterwards.
- A `CensusOrderError` from `flatten_milestone` propagates the same way (narrowed scope; card 2.4 changes it).
- `replanned` and the properties raise nothing.

#### Docstrings

Class, `pick`, `asked`, `taken` and `replanned` each state the contract above: what is compared, what settles a
card, stickiness, that `taken` never shrinks, the thread safety, and what propagates. No history, no milestone
names, no implementation notes.

### Tests

New file `tests/modules/runs/application/services/test_plan_watch_service.py`. Tier: **integration**
(`application/services/`), because the service's whole job is reading the real board through the `RunsBoard`
port wired by `bootstrap/`; a fake board would test the fake. Each test builds a real board with `wired`, reads
the held node through `w.app.ports.runs.board.tree(w.ids["M"], repo_dir=REPO)` (the pattern of
`test_story_census_service.py:65`), constructs `PlanWatchService(w.app.ports.runs.board, REPO, node, ...)`, and
changes the board between picks only with `added`, `marked` (`tests/modules/runs/application/wired.py:432, 441`).
Board builders: `a_story`, `a_board`, `two_stories` of `tests/modules/runs/application/services/milestone_program.py`
(milestone `M`; `two_stories` is `A` with `a1` then `a2`, and `B` with `b1`). `added` answers the new ids and leaves
`w.ids` as it is; use its answer to name an added card.

| Test | Setup and action | Expected |
|---|---|---|
| `test_an_unchanged_board_lets_every_card_start` | `two_stories`; pick `a1`, `a2`, `b1`, then `None` | every pick `True`; `taken == {a1, a2, b1}`; `asked` false |
| `test_a_card_added_since_stops_the_next_pick` | pick `a1`; `added` a subtask `a3` under `A` (blocked by `a2`) | pick `a2` is `False`; `asked` true; `taken == {a1}` |
| `test_a_card_added_and_already_finished_stops_the_next_pick` | as above with `a3` seeded `status="done"` | pick `a2` is `False`; `asked` true |
| `test_once_one_pick_stopped_every_pick_stops_until_replanned` | add a card; pick `a1` → `False`; then mark the added card `canceled` (board equal to the held one again); pick `b1`, pick `None` | both `False`; `asked` true; `taken` empty; the board was not read after the first `False` (a delegating `RunsBoard` in the test file counts `tree` calls: one read in total) |
| `test_after_replanned_the_new_board_is_the_measure` | add a card; pick → `False`; `replanned(<tree read now>)`; pick `a1`; then mark `b1` `canceled`; pick `a2` | `asked` false after `replanned`; pick `a1` `True`; pick `a2` `False` (a change against the new measure stops again) |
| `test_a_pick_that_names_no_card_takes_none` | pick `None`; then mark `a1` `done`; pick `a2` | first `True`, `taken` empty; second `False` (`a1` was not settled by the `None` pick) |
| `test_a_mark_written_on_a_built_card_stops_nothing` | watch built with `built={a1}` while `a1` is `todo`; mark `a1` `done`; pick `a2` | `True`; `asked` false |
| `test_a_taken_card_planned_again_and_canceled_stops_its_pick` | pick `a1`; mark `a1` `done` then `todo`; `replanned(<tree now>, remaining={a1})`; mark `a1` `canceled`; pick `a1` | `False`; `asked` true; `a1 in taken` |
| `test_a_card_planned_again_is_settled_once_it_is_picked` | pick `a1`; mark `a1` `done` then `todo`; `replanned(<tree now>, remaining={a1})`; pick `a1` → `True`; mark `a1` `done`; pick `a2` | both `True` (once picked, `a1` is settled again and its mark is no drift) |
| `test_a_board_that_cannot_be_read_raises_and_leaves_the_watch_as_it_was` | one watch whose held node is a `CardNode` with an id not on the board (`CardNode(id="nope", title="M", status="todo")`): pick `a1` | `pick` raises `BoardError`; `asked` false and `taken` empty afterwards |

The last test is not in the card's list; it pins the card's own sentence "A `BoardError` propagates" and the
state left unchanged. Drop it first if the change nears 300 lines.

The delegating board in the stickiness test is a small class in the test file that forwards `tree` to the real
port and counts calls; it fakes nothing and is not added to `tests/fakes/`. Thread safety is stated, not tested by
racing threads (no test may wait on timing).

No test touches the machine's `unlit` data folder, sleeps, or reads the clock.

### Out of scope

- What must not stop a pick, a cycle (`CensusOrderError` → `False`), cards at the wrong depth (`misplaced`):
  card 2.4.
- `settle()` and the non-sticky picks after it: card 2.5.
- Any caller: the lane, the supervisor, `ReplanService`, the engine, `bootstrap/` wiring (cards 4.x).
- Any change to `pending_work.py`, `flatten_milestone.py`, the port, or the domain; any stored shape, notice,
  command or option.

### Stop conditions

Stop and say so if the service would have to build another service or hold the run's records, or if the change
passes 300 changed lines (`git diff -M --numstat`); the split would be the service with the first five tests, then
the `replanned`/`remaining` tests in a second card.

### Review focus (for the planner)

1. A `BoardError` mid-pick must leave `asked` and `taken` unchanged and the watch usable (pinned by the last test).
2. `replanned` replaces `built` and `remaining`, never merges them with the old ones; a test should replan with a
   different `built` and see the old one no longer settle (fold into the replanned test if lines allow).
3. A remaining id that a pick names while the board drifted is not taken and stays remaining.
4. `taken` read while another thread picks never raises and never shows a half update (lock around the read too).
5. A `subtask_id` that is not on the board (or is a story id) is just taken on no drift; the service does not check it.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text e4d0bd2a -->
