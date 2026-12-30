# 2.5 runs: after an escalation the watch stops asking — design spec

Card `ec06f5a3`, plan key `live-board-3/watch-settled`, plan card 3.5 (this milestone's 2.5). Kind: behavior.
About 140 counted lines, code and tests together, in two existing files. Blocked by card 2.4 (`fd9ed682`, what does
not stop a pick).

## Goal

A run that will end `escalated` lets its healthy stories finish on the plan they have. Once one lane escalated, no
replan can come in this run, so a pick that yields for drift would only stop the other stories for nothing; the
`unlit resume` that follows plans from the board. `PlanWatchService.settle()` puts the watch in that state.

## Inherited constraints

Parent design: `docs/superpowers/specs/2026-12-28-live-board-3-design.md` on branch `docs/live-board-3-spec` (read
with `git show docs/live-board-3-spec:<path>`). Line numbers are of that file. Plan:
`docs/superpowers/plans/2026-12-28-live-board-3.md` on the same branch: card 3.5 (line 312) and "Rules for every
card" (lines 45–86). Where the card text differs from either, the card wins.

- `R-ESCALATED` (line 225): once a lane has escalated, no lane yields for drift; a lane stops only before a card
  now out of play or finished.
- D10 (lines 414–417): when a lane escalates the watch stops asking, also when it already asks. From then a pick
  answers yes, except before a card that is now out of play or finished.
- Section 6.2, lines 539–540: `settle()`: from then `pick(subtask_id)` answers `False` only when that card is out of
  play, finished or gone from the tree, and is never sticky; `pick(None)` is `True`.
- Section 6.2, lines 531–536: the unsettled pick (drift, `asked`, `taken`, `BoardError` propagates) is unchanged by
  this card.
- Out of play is `canceled` or `archived`, finished is `done` or `merged`, both in any case: the existing
  `is_out_of_play` and `is_finished` of `unlit/modules/runs/application/logic/card_status.py`. Use them; define no
  new status set.
- Plan rules (lines 45–86), the card's rules and the repository's `CLAUDE.md`: gates green with this card alone; no
  `#` comments; contract-only docstrings, updated on every method whose contract changes; nothing added to
  `tests/fakes/`; tests run real code on the real wired board (`two_stories()`); no sleeps or wall clock; nothing
  stored changes shape (the settled state lives only in the watch object, in memory).

## Behavior

All in `unlit/modules/runs/application/services/plan_watch_service.py`.

### `PlanWatchService.settle(self) -> None` (new)

- Under the watch's lock: the watch becomes *settled*, and `asked` becomes false, also when it was true.
- Reads nothing from the board, raises nothing, does not change `taken`, the measure, the built ids or the still
  remaining ids.
- A second call changes nothing (idempotent).
- Nothing undoes it. `replanned` after `settle` does what it does today (new measure, built, remaining; `asked`
  false) and leaves the watch settled; a run never leaves an escalation, so no method un-settles the watch. If an
  implementation needs an "unsettle", that is the card's stop condition: stop and say so.
- A fresh watch is not settled.

### `PlanWatchService.asked` (contract changed)

True from a pick that answered `False` for drift until the next `replanned` or `settle`; false at construction and
always false once settled (a settled pick never sets it).

### `PlanWatchService.pick(subtask_id)` when settled (new branch; the unsettled path is unchanged)

Under the watch's lock:

1. `subtask_id is None`: answers `True`, reads nothing, takes nothing.
2. Otherwise read the held node's tree once: `board.tree(milestone.id, repo_dir=root)`, the current measure's id. A
   `BoardError` propagates unchanged; `asked` stays false and `taken` stays as it was.
3. Find the node whose `id` is `subtask_id` anywhere in the tree read, the root included (depth first; ids are
   unique on a board).
4. It answers `False` when no node has that id (deleted, or moved out of the milestone), or that node's status is
   out of play (`canceled`, `archived`) or finished (`done`, `merged`), in any case. Such a `False` is not
   remembered: `asked` stays false, nothing is taken, nothing stops being remaining, and the next pick is judged on
   its own.
5. Any other status (`todo`, `in_progress`, `blocked`, an unknown status) answers `True`: `subtask_id` is added to
   `taken` and stops being remaining, exactly as an unsettled `True` does.

What a settled pick never looks at: drift of the pending work (`drifted`), the cards at the wrong depth
(`misplaced`), whether the tree read can be ordered (no flatten, so a `CensusOrderError` never arises from a settled
pick and a cycle among siblings stops nothing), titles, descriptions, `blocked_by`, and the status of the card's
story or milestone. Only the named card's own status and presence count.

### Docstrings

Update the class docstring (the watch can be settled; what a settled pick reads), `asked`, `pick` (both branches)
and `replanned` (it leaves a settled watch settled). Add one for `settle`. Contract only: no milestone, no card
number, no history.

## Tests

All in `tests/modules/runs/application/services/test_plan_watch_service.py`, the existing **service tier** file:
the subject is one service wired on the real board of `two_stories()` (real `unlit` program, real store in the
sandbox), its only faked edges those the suite already fakes. That tier is right because the behavior is the
service's own state machine over a real board read; no lane, supervisor or engine is involved (those are 2.6–2.8).
Reuse the file's helpers `watching`, `held`, `ids`, `with_a3`, `CountedBoard` and the board edits `marked`,
`deleted`, `added`, `retitled`, `blocked_into_a_cycle` from `tests/modules/runs/application/wired.py`. Add no helper
to `tests/fakes/` and no new file.

1. `test_settled_it_asks_no_more_though_the_board_changed`: settle a fresh watch; add `a3` (`with_a3`), retitle a
   card, add an open card below `a1`, and put `a1`/`a2` into a sibling cycle (`blocked_into_a_cycle`). Picks of
   `a1`, `a2`, `b1` and `None` all answer `True`; `asked` is false; `taken` is exactly `a1`, `a2`, `b1`. Each of these
   edits stops an unsettled pick in the file's existing tests, so the test proves the drift check is off.
2. `test_settled_while_it_asked_it_stops_asking`: a drift pick answers `False` and `asked` is true; `settle()`;
   `asked` is false; the next pick of `b1` answers `True` and takes it. A second `settle()` changes nothing: `asked`
   still false, `taken` unchanged, the next pick still `True`. Then `replanned(held(w))` and an edit that is drift
   (`with_a3` again or a new card): the pick still answers `True` — the watch stays settled.
3. `test_settled_it_stops_only_before_a_card_now_canceled_or_done`: parametrized over `canceled`, `archived`,
   `done`, `merged`: settle, mark `b1` with the status, `pick(b1)` is `False`, `b1` not in `taken`. Also in this
   test (or a sibling parametrization): a deleted card (`deleted(w, "b1")`) answers `False`; `in_progress` and
   `todo` on `b1` answer `True` and `b1` is taken, and so does `a2`, which the board reads `blocked` while `a1` is
   open. The board stores statuses only in lower case (`unlit/modules/board/domain/status.py`), so the any-case rule
   is not tested here; `is_finished` and `is_out_of_play` already carry it.
4. `test_settled_a_stopped_pick_does_not_stop_the_next_one`: settle; mark `a1` `canceled`; `pick(a1)` is `False`;
   `asked` is false; `taken` lacks `a1`; the next `pick(a2)` and `pick(b1)` are `True` and both are taken. Mark `a1`
   `todo` again: `pick(a1)` now answers `True` (nothing was remembered about it).
5. `test_settled_a_pick_of_none_reads_nothing_and_a_board_error_propagates` (added by this spec; within the
   card's line estimate): with a `CountedBoard`, settle, `pick(None)` is `True` and `trees == 0`; then
   `deleted(w, "M")` and `pick(b1)` raises `BoardError`, `asked` stays false, `taken` unchanged.

Every assertion is on the watch's answers, `asked` and `taken`; none on time.

## Error paths

- `BoardError` from the read of a settled pick: propagates unchanged, state as before (test 5).
- No other exception is new. `settle` raises nothing.

## Out of scope

- Who calls `settle`: the supervisor on `LaneEscalated` (card 2.8, plan 3.8; design 6.2 lines 560–561).
- The lane asking the watch before each card and turning `False` into a stop (cards 2.6/2.7).
- The replan service and the engine loop (story 4), which end the loop on an escalated outcome.
- Any change to `drifted`, `misplaced`, `card_status.py`, or a file outside the two named. No new stored field,
  event, status, command or option.
- Reading a card's ancestors: a subtask under a canceled story but itself open answers `True` after `settle`. The
  card and D10 name only "that subtask's card"; the resume plans from the board.

## Stop conditions

- `settle` would have to be undone (a run never leaves an escalation).
- The change would pass 300 changed lines (`git diff -M --numstat`): report it. The code and its tests cannot be
  split into two green cards; the split would be tests 1–3 in this card and tests 4–5 in a follow-up.
- An existing test of the file fails, or would need an edited assertion.

---

# 2.5 runs: after an escalation the watch stops asking — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `PlanWatchService.settle()` puts the plan watch in a settled state where a pick no longer checks drift and stops only before a card that is gone, out of play or finished.

**Architecture:** One in-memory flag `_settled` on `PlanWatchService`, set under the watch's lock by `settle()` (which also clears `asked`) and never cleared. `pick` branches on it first: the settled branch reads the held node's tree once, finds the named card depth first, and answers with `is_out_of_play` / `is_finished` from `card_status.py`; the unsettled branch is untouched.

**Tech Stack:** Python 3, pytest (service tier on the real wired board of `two_stories()`), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/2-5-runs-after-an-ec06f5a3.md` (prepended above).

## Global Constraints

- Only two files change: `unlit/modules/runs/application/services/plan_watch_service.py` and `tests/modules/runs/application/services/test_plan_watch_service.py`.
- At most 300 changed lines (`git diff -M --numstat`); if passed, stop and report (split: tests 1–3 here, 4–5 in a follow-up).
- No `#` comments in `unlit/` or `tests/` (tool directives stay).
- Docstrings state the contract only: no milestone, no card number, no history.
- Use `is_out_of_play` and `is_finished` of `unlit/modules/runs/application/logic/card_status.py`; define no new status set.
- Nothing added to `tests/fakes/`; no new test file, no new helper module; tests run real code on `two_stories()`.
- No sleeps, no wall clock in tests.
- Nothing stored changes shape: the settled state lives only in the watch object.
- No method un-settles the watch. If one seems needed, stop and say so.
- No existing test of the file may fail or have an assertion edited.
- Gates (run by the verify step, not in this plan's steps on whole folders): `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- STEP LIMIT: never run the whole suite or whole folders in a step; run only the single test file or named tests.

## Review Focus

1. A settled pick of a name not on the board (`"not-a-card"`) answers `False` and takes nothing, unlike the unsettled pick that takes it as given. Pinned in Task 2, `test_settled_only_the_named_card_counts`.
2. A card moved out of the milestone (under another root card) answers `False` once settled, since it is gone from the tree read. Pinned in Task 2, same test.
3. An open subtask under a story that was canceled answers `True` once settled: only the named card's own status counts, not its ancestors'. Pinned in Task 2, same test.
4. The milestone's own id (the root of the tree read) and a story id are found and, while open, answer `True` and are taken. Pinned in Task 2, same test.
5. After `settle`, `replanned` with a `remaining` that holds an already taken card: the settled pick ignores `remaining` and still answers `True` for it (and drops it from remaining). Pinned in Task 1, `test_settled_while_it_asked_it_stops_asking`.

---

## File Structure

- `unlit/modules/runs/application/services/plan_watch_service.py` — the watch. Gains `_settled`, `settle()`, a settled branch of `pick` (`_settled_pick`), a module-level depth-first finder `_found`, and updated docstrings.
- `tests/modules/runs/application/services/test_plan_watch_service.py` — service-tier tests; gains six tests (one parametrized) and imports `moved` from `tests.modules.runs.application.wired`.

Facts the engineer needs:

- `two_stories()` builds the milestone `M` with story `A` (subtasks `a1`, then `a2` blocked by `a1`) and story `B` (subtask `b1`). `w.ids[title]` is the card id.
- The board stores only `todo`, `in_progress`, `done`, `merged`, `canceled`, `archived`; `blocked` is derived when it is read (a `todo` card with an unreleased blocker), so `a2` reads `blocked` while `a1` is open.
- `CardNode` (`unlit/modules/runs/domain/published.py`) has `id`, `status`, `children: list[CardNode]`.
- Helpers already in the test file: `CountedBoard`, `held(w)`, `watching(w, built=())`, `ids(w, *titles)`, `with_a3(w, status=None)`. In `wired.py`: `CardSeed`, `added`, `marked`, `retitled`, `deleted`, `moved`, `blocked_into_a_cycle`.

---

### Task 1: `settle()` turns the drift check off

**Files:**
- Modify: `unlit/modules/runs/application/services/plan_watch_service.py` (whole class)
- Test: `tests/modules/runs/application/services/test_plan_watch_service.py` (append three tests)

**Interfaces:**
- Consumes: `RunsBoard.tree(card_id, *, repo_dir) -> CardNode`; existing `PlanWatchService` API.
- Produces: `PlanWatchService.settle(self) -> None`; private `PlanWatchService._settled: bool`; private `PlanWatchService._settled_pick(self, subtask_id: str | None) -> bool` (called with the lock held). Task 2 extends `_settled_pick`.

- [ ] **Step 1: Write the failing tests**

Append to `tests/modules/runs/application/services/test_plan_watch_service.py`:

```python
def test_settled_it_asks_no_more_though_the_board_changed() -> None:
    w = two_stories()
    watch = watching(w)
    watch.settle()
    w = with_a3(w)
    retitled(w, "a2", "renamed a2")
    added(w, [CardSeed("x", parent="a1")])
    blocked_into_a_cycle(w, "a1", "a2")

    picks = [watch.pick(w.ids[title]) for title in ("a1", "a2", "b1")] + [watch.pick(None)]

    assert picks == [True, True, True, True]
    assert watch.asked is False
    assert watch.taken == ids(w, "a1", "a2", "b1")


def test_settled_while_it_asked_it_stops_asking() -> None:
    w = two_stories()
    watch = watching(w)
    assert watch.pick(w.ids["a1"]) is True
    w = with_a3(w)
    assert watch.pick(w.ids["a2"]) is False
    assert watch.asked is True

    watch.settle()

    assert watch.asked is False
    assert watch.pick(w.ids["b1"]) is True
    assert watch.taken == ids(w, "a1", "b1")
    watch.settle()
    assert watch.asked is False
    assert watch.taken == ids(w, "a1", "b1")
    assert watch.pick(w.ids["a2"]) is True
    watch.replanned(held(w), remaining=[w.ids["a1"]])
    added(w, [CardSeed("y", parent="B")])
    assert watch.pick(w.ids["a1"]) is True
    assert watch.pick(None) is True
    assert watch.asked is False
    assert watch.taken == ids(w, "a1", "a2", "b1")


def test_settled_a_pick_of_none_reads_nothing_and_a_board_error_propagates() -> None:
    w = two_stories()
    board = CountedBoard(w.app.ports.runs.board)
    watch = PlanWatchService(board, REPO, held(w))
    watch.settle()

    assert watch.pick(None) is True
    assert board.trees == 0
    deleted(w, "M")
    with pytest.raises(BoardError):
        watch.pick(w.ids["b1"])
    assert watch.asked is False
    assert watch.taken == frozenset()
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_plan_watch_service.py -k settled`
Expected: 3 FAIL with `AttributeError: 'PlanWatchService' object has no attribute 'settle'`.

- [ ] **Step 3: Write the minimal implementation**

In `unlit/modules/runs/application/services/plan_watch_service.py`, replace the class docstring, `__init__`, `asked`, `pick` and `replanned`, and add `settle` and `_settled_pick`, so the class reads (the `taken` property and `_drifted` stay exactly as they are):

```python
class PlanWatchService:
    """Answers, right before a card starts, whether the board still gives the plan in force.

    The measure is `milestone`, the node of the board's tree the plan was made from, exactly as the board gave it; only
    `replanned` changes it, and the watch compares the board read now with it, never with a plan's census.
    Construction reads nothing from the board and raises nothing. A card is settled, and never compared, when a pick
    took it and it is not still remaining, or when it is in `built`, the cards the plan reads finished and the board
    does not. Once `settle` is called the watch is settled for good: a pick no longer compares anything and reads only
    the named card's own presence and status in the held node's tree. Safe to call from several threads: one lock is
    held around every read and write of the watch's state and around the board read of a pick, so two picks never
    interleave and `taken` never loses an id.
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
        self._settled = False

    @property
    def asked(self) -> bool:
        """True from a pick that answered `False` for drift until the next `replanned` or `settle`; false at
        construction and always false once the watch is settled."""
        with self._lock:
            return self._asked

    @property
    def taken(self) -> frozenset[str]:
        """Every subtask id a pick ever took, since construction; it never shrinks, not even at `replanned`. A new
        frozenset each read, taken under the watch's lock, so it never shows half a pick."""
        with self._lock:
            return frozenset(self._taken)

    def settle(self) -> None:
        """From now on the watch is settled and `asked` is false, also when it was true. Nothing undoes it, `replanned`
        included; a second call changes nothing. Reads nothing from the board, raises nothing, and leaves `taken`, the
        measure, the built ids and the still remaining ids as they were."""
        with self._lock:
            self._settled = True
            self._asked = False

    def pick(self, subtask_id: str | None) -> bool:
        """Whether `subtask_id` may start.

        When the watch is settled: `None` answers `True` and reads nothing. Any other id reads the held node's tree once
        from the board at the watch's root and answers `True`, taking the id and ending it as still remaining; drift,
        cards at the wrong depth and whether the tree can be ordered are never looked at, and `asked` stays false. A
        `BoardError` of the read propagates unchanged, leaving `taken` as it was.

        When it is not settled: true when the board read now has not drifted from the held node. When `asked` is true
        it answers `False` and reads nothing. Otherwise it reads the held node's tree once from the board at the watch's
        root. It is drift when that tree cannot be ordered (a `CensusOrderError` of its flatten), when the pending work
        of both differs, settled cards left out (`drifted`), or when the open cards below a subtask (`misplaced`) of the
        held node and of the tree read differ. With no drift, a `subtask_id` that is not `None` is taken as given,
        unchecked, and stops being still remaining, so it is settled from then on; the answer is `True`. `None` takes
        and settles nothing. With drift the answer is `False`, `asked` becomes true, nothing is taken and nothing stops
        being remaining. Titles, descriptions, story statuses and a move between `todo` and `in_progress` are never
        drift. The held node is never replaced by the node read, so a change undone before the next pick is no drift.
        A `BoardError` of the read, or a `CensusOrderError` of the held node, propagates unchanged, leaving `asked` and
        `taken` as they were.
        """
        with self._lock:
            if self._settled:
                return self._settled_pick(subtask_id)
            if self._asked:
                return False
            now = self._board.tree(self._milestone.id, repo_dir=self._root)
            held = flatten_milestone(self._milestone)
            if self._drifted(held, now):
                self._asked = True
                return False
            if subtask_id is not None:
                self._taken.add(subtask_id)
                self._remaining = self._remaining - {subtask_id}
            return True

    def _settled_pick(self, subtask_id: str | None) -> bool:
        if subtask_id is None:
            return True
        self._board.tree(self._milestone.id, repo_dir=self._root)
        self._taken.add(subtask_id)
        self._remaining = self._remaining - {subtask_id}
        return True

    def _drifted(self, held: Census, now: CardNode) -> bool:
        try:
            read = flatten_milestone(now)
        except CensusOrderError:
            return True
        settled = (self._taken - self._remaining) | self._built
        return drifted(held, read, settled) or misplaced(self._milestone) != misplaced(now)

    def replanned(self, milestone: CardNode, built: Collection[str] = (), remaining: Collection[str] = ()) -> None:
        """From now on `milestone` is the measure, `built` the built cards and `remaining` exactly the still remaining
        ones, the ids the new plan will build: a taken card among them is compared again until a pick names it. The
        previous measure, built and remaining ids are dropped, not merged. `asked` becomes false; `taken` stays as it
        was; a settled watch stays settled. Reads nothing from the board and raises nothing."""
        with self._lock:
            self._milestone = milestone
            self._built = frozenset(built)
            self._remaining = frozenset(remaining)
            self._asked = False
```

- [ ] **Step 4: Run the file to verify the new tests pass and the old ones still do**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_plan_watch_service.py`
Expected: PASS, every test of the file (the three new ones included); no existing test edited.

- [ ] **Step 5: Lint the two files**

Run: `uv run ruff check unlit/modules/runs/application/services/plan_watch_service.py tests/modules/runs/application/services/test_plan_watch_service.py`
Expected: `All checks passed!`

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/services/plan_watch_service.py tests/modules/runs/application/services/test_plan_watch_service.py
git commit -m "feat(runs): a settled plan watch asks no more about drift"
```

(If the repository's hooks want a `Plan-Hash` trailer on the card branch, add the trailer the run gave the plan.)

---

### Task 2: a settled pick stops before a card gone, out of play or finished

**Files:**
- Modify: `unlit/modules/runs/application/services/plan_watch_service.py` (imports, `_settled_pick`, the settled paragraph of `pick`'s docstring, new module function `_found`)
- Test: `tests/modules/runs/application/services/test_plan_watch_service.py` (import `moved`; append three tests)

**Interfaces:**
- Consumes: `PlanWatchService._settled_pick(self, subtask_id: str | None) -> bool` and `settle()` from Task 1; `is_finished(status: str | None) -> bool`, `is_out_of_play(status: str | None) -> bool` from `unlit/modules/runs/application/logic/card_status.py`; `moved(w, title, parent)` from `tests/modules/runs/application/wired.py`.
- Produces: module function `_found(node: CardNode, card_id: str) -> CardNode | None` in `plan_watch_service.py` (depth first, root included).

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/application/services/test_plan_watch_service.py` change the `wired` import line to:

```python
from tests.modules.runs.application.wired import (
    CardSeed,
    Wired,
    added,
    blocked_into_a_cycle,
    deleted,
    marked,
    moved,
    retitled,
)
```

Then append:

```python
@pytest.mark.parametrize("status", ["canceled", "archived", "done", "merged"])
def test_settled_it_stops_only_before_a_card_now_canceled_or_done(status: str) -> None:
    w = two_stories()
    watch = watching(w)
    watch.settle()
    marked(w, "b1", status)

    assert watch.pick(w.ids["b1"]) is False
    assert w.ids["b1"] not in watch.taken
    assert watch.asked is False


@pytest.mark.parametrize("status", ["todo", "in_progress"])
def test_settled_an_open_card_starts(status: str) -> None:
    w = two_stories()
    watch = watching(w)
    watch.settle()
    marked(w, "b1", status)

    assert watch.pick(w.ids["b1"]) is True
    assert watch.pick(w.ids["a2"]) is True
    assert watch.taken == ids(w, "b1", "a2")


def test_settled_a_stopped_pick_does_not_stop_the_next_one() -> None:
    w = two_stories()
    watch = watching(w)
    watch.settle()
    marked(w, "a1", "canceled")

    assert watch.pick(w.ids["a1"]) is False
    assert watch.asked is False
    assert w.ids["a1"] not in watch.taken
    assert watch.pick(w.ids["a2"]) is True
    assert watch.pick(w.ids["b1"]) is True
    assert watch.taken == ids(w, "a2", "b1")
    marked(w, "a1", "todo")
    assert watch.pick(w.ids["a1"]) is True
    assert watch.taken == ids(w, "a1", "a2", "b1")


def test_settled_only_the_named_card_counts() -> None:
    w = two_stories()
    watch = watching(w)
    watch.settle()
    w = replace(w, ids={**w.ids, **added(w, [CardSeed("N")])})
    moved(w, "b1", "N")
    marked(w, "A", "canceled")

    assert watch.pick("not-a-card") is False
    assert watch.pick(w.ids["b1"]) is False
    assert watch.pick(w.ids["a1"]) is True
    assert watch.pick(w.ids["M"]) is True
    assert watch.pick(w.ids["B"]) is True
    assert watch.asked is False
    assert watch.taken == ids(w, "a1", "M", "B")
    deleted(w, "a2")
    assert watch.pick(w.ids["a2"]) is False
    assert w.ids["a2"] not in watch.taken
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_plan_watch_service.py -k "settled_it_stops or settled_a_stopped or settled_only"`
Expected: FAIL — each `assert watch.pick(...) is False` gets `True` (the Task 1 settled pick takes every id). `test_settled_an_open_card_starts` already passes; it pins that the status check of this task does not stop an open or derived-`blocked` card.

- [ ] **Step 3: Write the implementation**

In `unlit/modules/runs/application/services/plan_watch_service.py`, add the import (keep imports sorted; it goes right after the `threading`/`collections`/`pathlib` block, before `flatten_milestone`):

```python
from unlit.modules.runs.application.logic.card_status import is_finished, is_out_of_play
```

Replace `_settled_pick` with:

```python
    def _settled_pick(self, subtask_id: str | None) -> bool:
        if subtask_id is None:
            return True
        card = _found(self._board.tree(self._milestone.id, repo_dir=self._root), subtask_id)
        if card is None or is_out_of_play(card.status) or is_finished(card.status):
            return False
        self._taken.add(subtask_id)
        self._remaining = self._remaining - {subtask_id}
        return True
```

Append at the end of the module (after the class):

```python
def _found(node: CardNode, card_id: str) -> CardNode | None:
    if node.id == card_id:
        return node
    for child in node.children:
        card = _found(child, card_id)
        if card is not None:
            return card
    return None
```

Replace the first paragraph of `pick`'s docstring (the one starting "When the watch is settled") with:

```python
        When the watch is settled: `None` answers `True` and reads nothing. Any other id reads the held node's tree once
        from the board at the watch's root and looks for the card of that id anywhere in it, the root included. It
        answers `False` when no card has that id, or when that card's own status is out of play (`canceled`,
        `archived`) or finished (`done`, `merged`), in any case; such a `False` is not remembered: nothing is taken,
        nothing stops being remaining, and the next pick is judged on its own. Any other status answers `True`, taking
        the id and ending it as still remaining. Drift, cards at the wrong depth, whether the tree can be ordered, and
        the status of any other card are never looked at, and `asked` stays false. A `BoardError` of the read
        propagates unchanged, leaving `taken` as it was.
```

The class docstring written in Task 1 already says a settled pick reads only the named card's own presence and status; it stays as it is.

- [ ] **Step 4: Run the file to verify every test passes**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_plan_watch_service.py`
Expected: PASS, every test of the file.

- [ ] **Step 5: Lint, architecture check and size check**

Run: `uv run ruff check unlit/modules/runs/application/services/plan_watch_service.py tests/modules/runs/application/services/test_plan_watch_service.py`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: exit 0, no violations (in particular `no-comments`).

Run: `git diff -M --numstat HEAD~1 -- unlit tests` (before this task's commit: the Task 1 commit plus this task's uncommitted changes)
Expected: the two files, added + deleted lines summed under 300. If over, stop and report (spec stop condition).

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/services/plan_watch_service.py tests/modules/runs/application/services/test_plan_watch_service.py
git commit -m "feat(runs): a settled plan watch stops only before a card gone, out of play or finished"
```

---

## Self-review against the spec

- `settle()` new, under lock, `asked` false, reads/raises nothing, keeps `taken`/measure/built/remaining, idempotent, never undone, fresh watch unsettled — Task 1 (`settle`, `_settled = False` in `__init__`, `replanned` does not touch `_settled`); tested by `test_settled_while_it_asked_it_stops_asking`.
- `asked` contract — Task 1 docstring; settled pick never sets it (asserted in every settled test).
- Settled pick 1 (`None` reads nothing) — Task 1, `test_settled_a_pick_of_none_reads_nothing_and_a_board_error_propagates` (`trees == 0`).
- Settled pick 2 (one tree read, `BoardError` propagates, state unchanged) — Task 1, same test.
- Settled pick 3–4 (depth-first find, root included; gone/out of play/finished → `False`, not remembered) — Task 2, `_found`, `test_settled_it_stops_only_before_a_card_now_canceled_or_done`, `test_settled_a_stopped_pick_does_not_stop_the_next_one`, `test_settled_only_the_named_card_counts`.
- Settled pick 5 (other statuses → `True`, taken, not remaining) — Task 2, `test_settled_an_open_card_starts` (`todo`, `in_progress`, derived `blocked` on `a2`).
- Never looks at drift, misplaced, ordering, titles, `blocked_by`, story/milestone status — Task 1 test 1 (a3, retitle, open card below a1, sibling cycle) and Task 2 `test_settled_only_the_named_card_counts` (canceled story).
- Docstrings: class, `asked`, `pick` both branches, `replanned`, `settle` — Tasks 1 and 2.
- Spec tests 1–5 — test 1, 2, 5 in Task 1; tests 3, 4 in Task 2 (test 3 split into two parametrizations plus the deleted case inside `test_settled_only_the_named_card_counts`).
- Error paths — only `BoardError` from a settled read; `settle` raises nothing.
- Out of scope respected: no change to `drifted`, `misplaced`, `card_status.py`, no new file, nothing stored.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 38fbcef9 -->
