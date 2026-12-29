# 4.3 runs: the replan service plans a live run again — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add `ReplanService` (and its `WatchFactory` type), which answers for a held milestone run whether its plan still
stands or what the new plan is, wire it as `Wired.replans()` in the test program, and pin it with integration tests.

**Architecture:** A stateless service in `unlit/modules/runs/application/services/replan_service.py` over the real
`MilestonePreflightService`, the `RunsBoard` and a factory of `PlanWatchService`. `watch(pre)` builds the run's watch
with the built ids of `missed_marks`; `replan(...)` picks once off the loop, and on drift runs the resume preflight of
the very run off the loop, re-measures the watch from the new plan, and answers `pre` with the plan fields replaced.
Nothing is written anywhere; nothing in `bootstrap/` or the engine changes.

**Tech Stack:** Python 3, `asyncio.to_thread`, `dataclasses.replace`, pytest (integration tier over the wired program,
real `git` in the sandbox), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/4-3-runs-the-replan-bf04fb52.md` (prepended below, verbatim).

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay); `xarch` guard `no-comments`.
- Docstrings state the contract only: what a caller can rely on; no history, no implementation, no comparison with `am`.
- At most about 300 changed lines of code and tests (`unlit plan check` rule SIZE: `MAX_LINES` 300, `MAX_FILES` 10).
- Nothing stored changes shape: no new field, table, event kind, run status, command, option or exit code.
- Nothing added to `tests/fakes/`.
- No test sleeps or asserts on the wall clock; waits only through `threading.Event` bounded by `HANG_GUARD`.
- No `@` before a name in a comment, commit message or test text.
- Files written only through `tmp_path` / `tempfile`; never set `TMPDIR` to `/tmp` or `/dev/shm`.
- Do not edit: `milestone_preflight_service.py`, `domain/models.py`, `runstore/domain/`, `recorded_work.py`,
  `built_tree.py`, `built_work.py`, `stack_links.py`, `left_out.py`, `left_out_service.py`, `integration_service.py`,
  `live_board_service.py`, `board_preflight_service.py`, `board_milestone_service.py`, `board_run_service.py`,
  `plan_watch_service.py`, anything in `bootstrap/`.
- `xarch` guards: `dead-code.untested` (tests reach `WatchFactory`, `ReplanService`, `watch`, `replan`),
  `pass-through`, `no-duplicates`, `private-imports`, "a service that builds another service" (the watch class is handed
  in as `watches`, never imported and called by name inside a method).
- Never loosen a profile, guard, gate or existing test.
- Gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- Stop condition (spec 3.6): if the resume preflight refuses the held run because it is live or `started`
  (`RunIsLiveError`, `NotResumableError` for a `started` row, or a `ClaimedError` naming the run's own claims), stop and
  report it; do not change the preflight.

## Review Focus

1. A refusal of the resume preflight (here a story the edit touched with an open card before a finished one) must
   propagate with its own type and the text `unlit resume` gives, and leave `watch.asked` true — pinned by
   `test_a_refused_replan_propagates_and_the_watch_still_asks` (Task 2).
2. The new preflight's `warnings` must reach the answer, though PLAN's field list leaves them out — pinned by
   `test_the_warnings_of_the_new_plan_reach_the_answer` (Task 2).
3. A watch already asking (a lane's pick found drift) must not be picked again and must plan — pinned by
   `test_the_watch_measures_from_the_new_board_afterwards` (Task 2).
4. `remaining` handed to `replanned` must leave out a closed story's subtasks, so a story kept closed under `accepted`
   is not compared again — pinned by the `pick(None)` after the first replan in
   `test_the_tree_of_the_start_reaches_the_preflight` (Task 2).
5. The run's own claims must never be a conflict for the live run — exercised by every test that changes the board
   inside `w.engine().recorded(pre)` (Tasks 1 and 2); a `ClaimedError` there is the stop condition above.

---

## File Structure

- Create `unlit/modules/runs/application/services/replan_service.py` — `WatchFactory` (named type) and
  `ReplanService` (`watch`, `replan`), plus one private helper `_built`.
- Modify `tests/modules/runs/application/wired.py` — imports of `PlanWatchService` and `ReplanService`, and
  `Wired.replans()` right after `milestone_preflights()` (currently lines 262-267).
- Create `tests/modules/runs/application/services/test_replan_service.py` — the integration tests (Task 1 creates it,
  Task 2 appends to it).

Facts the engineer needs (all read from the code at this commit):

- `PlanWatchService(board, root, milestone, built=())` in
  `unlit/modules/runs/application/services/plan_watch_service.py`: `asked` (property), `taken`, `pick(id | None) -> bool`,
  `replanned(milestone, built=(), remaining=())`, `settle()`.
- `missed_marks(root: CardNode, plan: Census) -> list[tuple[str, list[str]]]` in
  `unlit/modules/runs/application/logic/built_tree.py:36`.
- `remaining_subtasks(story: StoryPlan) -> list[SubtaskPlan]` in `unlit/modules/runs/application/logic/story_doneness.py`
  (empty for a closed story; leaves out finished and `canceled`/`archived` subtasks).
- `MilestonePreflightService.preflight(milestone, *, root, ..., commands=(), allow_no_verification=False, ...,
  resume_run_id=None, ..., accepted=None) -> MilestonePreflight` in `milestone_preflight_service.py:60`.
- `MilestonePreflight` (frozen dataclass, `unlit/modules/runs/domain/preflight.py:14`): `root, resumed, milestone_card,
  plan, levels, tips, keys, base_branch, branch_prefix, max_concurrent, run_id, run_record, warnings=()`.
- `MilestoneEngineService.recorded(pre)` is a context manager that holds the run's lease and records the run
  (`milestone_engine_service.py:107`); `w.engine()` builds one.
- `tests/modules/runs/application/services/milestone_program.py`: `a_board`, `a_story`, `two_stories` (`A`: `a1`→`a2`,
  `B`: `b1`), `branch`, `run_id(w)` (= `mint_run_id(M, NOW)`, the id a fresh run of `M` gets), `PREFIX = "m3"`,
  `HANG_GUARD = 30.0`, `Held(when)` (`.before(real)`, `.entered`, `.go`, `.released`).
- `tests/modules/runs/application/wired.py`: `CardSeed`, `Wired`, `added(w, seeds) -> dict[title, id]`,
  `marked(w, title, status)`, `events(w)`.
- Fresh-run plan rows are `pending` and never "begun" (`recorded_work.has_begun`), so a resume preflight of a held fresh
  run reads the board as it is, apart from `built_tree` reopening a `done` story with an open subtask.

---

### Task 1: `ReplanService`, `Wired.replans()`, and the core replan tests

**Files:**
- Create: `unlit/modules/runs/application/services/replan_service.py`
- Modify: `tests/modules/runs/application/wired.py` (imports near lines 58-60; new method after line 267)
- Test: `tests/modules/runs/application/services/test_replan_service.py` (new)

**Interfaces:**
- Consumes: `MilestonePreflightService.preflight`, `PlanWatchService`, `missed_marks`, `remaining_subtasks`,
  `MilestonePreflight`, `RunsBoard`, `CardNode`.
- Produces:
  - `WatchFactory = Callable[[RunsBoard, Path, CardNode, Collection[str]], PlanWatchService]`
  - `class ReplanService(preflight: MilestonePreflightService, board: RunsBoard, watches: WatchFactory)`
  - `ReplanService.watch(pre: MilestonePreflight) -> PlanWatchService`
  - `async ReplanService.replan(pre: MilestonePreflight, watch: PlanWatchService, *, accepted: CardNode | None,
    commands: Sequence[str], allow_no_verification: bool) -> MilestonePreflight`
  - `Wired.replans() -> ReplanService`
  - Test helpers in `test_replan_service.py` that Task 2 reuses: `KNOWN`, `Replanned`, `fresh`, `resume_of`, `trail`,
    `unchanged`, `with_a3`, `replan_of`, `replanned`, `keeping`, `subtask_ids`, `planned_ids`, `remaining_ids`.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/runs/application/services/test_replan_service.py` with exactly this content:

```python
import asyncio
from collections.abc import Callable, Collection, Mapping
from dataclasses import dataclass
from pathlib import Path

import pytest

from tests.fakes.edges import NOW, REPO
from tests.modules.runs.application.services.milestone_program import (
    HANG_GUARD,
    PREFIX,
    Held,
    branch,
    run_id,
    two_stories,
)
from tests.modules.runs.application.wired import CardSeed, Wired, added, events, marked
from unlit.modules.runs.application.logic.built_tree import missed_marks
from unlit.modules.runs.application.logic.claim_keys import card_claim
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
from unlit.modules.runs.application.services.replan_service import ReplanService, WatchFactory
from unlit.modules.runs.domain.models import Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runs.domain.preflight import MilestonePreflight
from unlit.modules.runs.domain.published import CardNode
from unlit.modules.runs.domain.resume import MILESTONE_WORKFLOW

KNOWN = "on the board since the run started: "
Change = Callable[[Wired], Mapping[str, str]]
"""A change made to the board inside the held run, answering the id of each card it added by title."""


@dataclass(frozen=True)
class Replanned:
    """What one replan of a held run answered, every card id by title once its change was made, and the store's events
    and the board's statuses right before and right after the replan."""

    answer: MilestonePreflight
    ids: Mapping[str, str]
    before: tuple[object, ...]
    after: tuple[object, ...]


def fresh(w: Wired) -> MilestonePreflight:
    """The preflight of a fresh run of `M`."""
    return w.milestone_preflights().preflight(w.ids["M"], root=REPO, base_branch="main", branch_prefix=PREFIX)


def resume_of(w: Wired, pre: MilestonePreflight, accepted: CardNode | None = None) -> MilestonePreflight:
    """What `unlit resume` of the run of `pre` plans now, given the tree `accepted`."""
    return w.milestone_preflights().preflight(
        None, root=REPO, resume_run_id=pre.run_id, accepted=accepted, commands=["true"],
    )


def trail(w: Wired) -> tuple[object, ...]:
    """The store's events and each seeded card's status."""
    return (events(w), w.statuses())


def unchanged(_w: Wired) -> Mapping[str, str]:
    return {}


def with_a3(w: Wired) -> Mapping[str, str]:
    """A subtask `a3` added under `A`, blocked by `a2`."""
    return added(w, [CardSeed("a3", parent="A", blocked_by=["a2"])])


def replan_of(
    w: Wired, pre: MilestonePreflight, watch: PlanWatchService | None = None, *, accepted: CardNode | None = None,
) -> MilestonePreflight:
    """What one replan of the run of `pre` answers over `watch` (`w.replans().watch(pre)` when none is given), with the
    suite `true`."""
    service = w.replans()
    watched = service.watch(pre) if watch is None else watch
    return asyncio.run(
        service.replan(pre, watched, accepted=accepted, commands=["true"], allow_no_verification=False),
    )


def replanned(
    w: Wired, pre: MilestonePreflight, change: Change = unchanged, *, accepted: CardNode | None = None,
    watch: PlanWatchService | None = None,
) -> Replanned:
    """One replan of the run of `pre` while the run is held by the recorded stage, made after `change`."""
    with w.engine().recorded(pre):
        ids = {**w.ids, **change(w)}
        before = trail(w)
        answer = replan_of(w, pre, watch, accepted=accepted)
        return Replanned(answer, ids, before, trail(w))


def keeping(handed: list[list[str]]) -> WatchFactory:
    """A `WatchFactory` that builds the real watch and adds each `built` it is handed to `handed`."""

    def watches(board: RunsBoard, root: Path, milestone: CardNode, built: Collection[str]) -> PlanWatchService:
        handed.append(list(built))
        return PlanWatchService(board, root, milestone, built)

    return watches


def subtask_ids(pre: MilestonePreflight, story_id: str) -> list[str]:
    [story] = [each for each in pre.plan.stories if each.id == story_id]
    return [subtask.id for subtask in story.subtasks]


def planned_ids(pre: MilestonePreflight) -> list[str]:
    """The id of each story of `pre`'s levels."""
    return [planned.story.id for level in pre.levels for planned in level]


def remaining_ids(pre: MilestonePreflight) -> list[str]:
    return [subtask.id for story in pre.plan.stories for subtask in remaining_subtasks(story)]


def an_interrupted_run_that_built_a1(w: Wired) -> None:
    """The run `run_id(w)` of `M`, recorded `escalated` with the row of `a1` `done` on `a1`'s branch, held by nobody."""
    run = Run(
        id=run_id(w), workflow=MILESTONE_WORKFLOW, repo_dir=REPO, base_branch="main", branch_prefix=PREFIX,
        status="escalated", started_at=NOW, config=RunConfig(max_concurrent_stories=1), milestone_id=w.ids["M"],
    )
    records = w.app.ports.runs.records
    with records.hold(run.id, ()):
        records.record_run(run)
        records.record_story(StoryRun(card_id=w.ids["A"], title="A", level=0, status="started"))
        records.record_subtask(
            w.ids["A"], SubtaskRun(card_id=w.ids["a1"], branch=branch(w, "a1"), base_branch="main", status="done"),
        )


def test_a_settled_board_answers_the_very_preflight_and_records_nothing():
    w = two_stories()
    pre = fresh(w)

    result = replanned(w, pre)

    assert (result.answer is pre, result.after) == (True, result.before)


def test_a_card_added_gives_a_plan_that_holds_it_and_keeps_the_runs_own_record():
    w = two_stories()
    pre = fresh(w)

    result = replanned(w, pre, with_a3)

    answer, ids = result.answer, result.ids
    assert (subtask_ids(answer, ids["A"]), card_claim(ids["a3"]) in answer.keys) == (
        [ids["a1"], ids["a2"], ids["a3"]], True,
    )
    assert (
        answer.root, answer.run_id, answer.run_record, answer.max_concurrent, answer.base_branch, answer.branch_prefix,
    ) == (pre.root, pre.run_id, pre.run_record, pre.max_concurrent, pre.base_branch, pre.branch_prefix)
    assert result.after == result.before


def test_the_new_plan_is_never_marked_resumed_for_a_fresh_run():
    w = two_stories()
    pre = fresh(w)

    answer = replanned(w, pre, with_a3).answer

    assert (answer is pre, pre.resumed, answer.resumed) == (False, None, None)


def test_a_resumed_run_whose_mark_was_repaired_has_nothing_to_plan():
    w = two_stories()
    marked(w, "a1", "in_progress")
    an_interrupted_run_that_built_a1(w)
    pre = w.milestone_preflights().preflight(None, root=REPO, resume_run_id=run_id(w))
    handed: list[list[str]] = []
    watch = ReplanService(w.milestone_preflights(), w.app.ports.runs.board, keeping(handed)).watch(pre)

    result = replanned(w, pre, watch=watch)

    assert missed_marks(pre.milestone_card, pre.plan) == [(w.ids["A"], [w.ids["a1"]])]
    assert (result.answer is pre, handed, w.statuses()["a1"], result.after) == (
        True, [[w.ids["a1"]]], "done", result.before,
    )


def test_a_replan_reads_the_board_off_the_loop(monkeypatch: pytest.MonkeyPatch):
    w = two_stories()
    pre = fresh(w)
    board = w.app.ports.runs.board
    hold = Held(lambda *_: True)
    service = w.replans()
    watch = service.watch(pre)

    async def other() -> str:
        return "ran"

    async def both() -> tuple[bool, str, MilestonePreflight]:
        replan = asyncio.create_task(
            service.replan(pre, watch, accepted=None, commands=["true"], allow_no_verification=False),
        )
        entered = await asyncio.to_thread(hold.entered.wait, HANG_GUARD)
        ran = await asyncio.create_task(other())
        hold.go.set()
        return entered, ran, await replan

    with w.engine().recorded(pre):
        monkeypatch.setattr(board, "tree", hold.before(board.tree))
        entered, ran, answer = asyncio.run(both())

    assert (entered, ran, answer is pre, hold.released) == (True, "ran", True, [True])
```

Notes for the engineer:
- `keeping` is the test's only use of `WatchFactory`; it also proves `watch(pre)` hands `missed_marks`' ids as `built`.
- In `test_a_replan_reads_the_board_off_the_loop`, the board's `tree` is patched only inside the recorded block, after
  the recorded stage has done its own reads, so only the replan's pick is held. Were the pick made on the loop, the
  loop would stop inside `held` until `HANG_GUARD` passes and `hold.released` would be `[False]`.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/runs/application/services/test_replan_service.py -q`
Expected: collection ERROR, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.services.replan_service'`.

- [ ] **Step 3: Write the service**

Create `unlit/modules/runs/application/services/replan_service.py` with exactly this content:

```python
import asyncio
import dataclasses
from collections.abc import Callable, Collection, Sequence
from pathlib import Path

from unlit.modules.runs.application.logic.built_tree import missed_marks
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.services.milestone_preflight_service import MilestonePreflightService
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
from unlit.modules.runs.domain.preflight import MilestonePreflight
from unlit.modules.runs.domain.published import CardNode

WatchFactory = Callable[[RunsBoard, Path, CardNode, Collection[str]], PlanWatchService]
"""Builds the watch of one run over the board given, at the repository root given, holding the milestone node given as
its measure and the card ids given as built, from `(board, root, milestone, built)`; `PlanWatchService` itself is one."""


class ReplanService:
    """Answers, for a milestone run that is being driven, whether its plan still stands or what the new plan is.

    Holds no state of any run: every call takes all it needs from its arguments, so calls for different runs, on one
    event loop or on several threads, never see each other. Construction reads and writes nothing. Nothing it does
    writes to the store, the board or git.
    """

    def __init__(self, preflight: MilestonePreflightService, board: RunsBoard, watches: WatchFactory) -> None:
        self._preflight = preflight
        self._board = board
        self._watches = watches

    def watch(self, pre: MilestonePreflight) -> PlanWatchService:
        """A new watch of the run of `pre`, built by `watches` over the board at `pre.root`, holding
        `pre.milestone_card`, with built every subtask id of `missed_marks(pre.milestone_card, pre.plan)` in the order
        it gives. Reads and writes nothing and raises nothing of its own."""
        return self._watches(self._board, pre.root, pre.milestone_card, _built(pre))

    async def replan(
        self,
        pre: MilestonePreflight,
        watch: PlanWatchService,
        *,
        accepted: CardNode | None,
        commands: Sequence[str],
        allow_no_verification: bool,
    ) -> MilestonePreflight:
        """The preflight in force for the held run of `pre` once the board is read again, `watch` being that run's watch.

        When `watch.asked` is false, `watch.pick(None)` is made on a worker thread; when it answers `True` the answer is
        `pre` itself and nothing else happens. Otherwise, with no pick when `watch.asked` is true, the resume preflight
        of the run `pre.run_id` at `pre.root` is made on a worker thread with `accepted`, `commands` and
        `allow_no_verification`, as `unlit resume` makes it; then `watch.replanned` is given the new milestone node,
        the subtask ids of its `missed_marks` and the id of every remaining subtask of the new plan, in census order;
        and the answer is `pre` with `milestone_card`, `plan`, `levels`, `tips`, `keys` and `warnings` of the new
        preflight, every other field `pre`'s. An exception of the pick or of the preflight propagates unchanged, and
        `watch.replanned` is not called. The event loop stays free during both reads.
        """
        if not watch.asked and await asyncio.to_thread(watch.pick, None):
            return pre
        new = await asyncio.to_thread(
            self._preflight.preflight,
            None,
            root=pre.root,
            resume_run_id=pre.run_id,
            accepted=accepted,
            commands=commands,
            allow_no_verification=allow_no_verification,
        )
        remaining = [subtask.id for story in new.plan.stories for subtask in remaining_subtasks(story)]
        watch.replanned(new.milestone_card, _built(new), remaining)
        return dataclasses.replace(
            pre,
            milestone_card=new.milestone_card,
            plan=new.plan,
            levels=new.levels,
            tips=new.tips,
            keys=new.keys,
            warnings=new.warnings,
        )


def _built(pre: MilestonePreflight) -> list[str]:
    return [card for _story, cards in missed_marks(pre.milestone_card, pre.plan) for card in cards]
```

- [ ] **Step 4: Wire `Wired.replans()`**

In `tests/modules/runs/application/wired.py`, the imports currently read:

```python
from unlit.modules.runs.application.services.plan_record_service import PlanRecordService
from unlit.modules.runs.application.services.repository_upkeep_service import RepositoryUpkeepService
```

Change them to (sorted: `plan_record` < `plan_watch` < `replan` < `repository_upkeep`):

```python
from unlit.modules.runs.application.services.plan_record_service import PlanRecordService
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
from unlit.modules.runs.application.services.replan_service import ReplanService
from unlit.modules.runs.application.services.repository_upkeep_service import RepositoryUpkeepService
```

Then, right after the method `milestone_preflights` (which ends with
`RepositoryUpkeepService(ports.steps), StoryCensusService(ports.steps),\n        )`) and before `def board_preflights`,
add:

```python
    def replans(self) -> ReplanService:
        """A replan over `milestone_preflights()`, the program's board and the real watch, as `bootstrap/` builds it."""
        return ReplanService(self.milestone_preflights(), self.app.ports.runs.board, PlanWatchService)
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/runs/application/services/test_replan_service.py -q`
Expected: `5 passed`.

If any test fails with `RunIsLiveError`, `NotResumableError` naming a `started` run, or `ClaimedError` naming this run's
own claims: this is the spec's stop condition (3.6). Stop and report it; do not change the preflight or the test.

- [ ] **Step 6: Lint**

Run: `uv run ruff check unlit/modules/runs/application/services/replan_service.py tests/modules/runs/application/wired.py tests/modules/runs/application/services/test_replan_service.py`
Expected: `All checks passed!`

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/services/replan_service.py tests/modules/runs/application/wired.py tests/modules/runs/application/services/test_replan_service.py
git commit -m "feat(runs): the replan service plans a live run again"
```

(Add the `Plan-Hash` trailer of the finished plan to the commit message when committing by hand on the card branch.)

---

### Task 2: the review-focus tests — the start's tree, warnings, refusals and the watch's new measure

These tests pin behavior Task 1's code already has, so they pass on their first run. Their RED is shown by a mutation
check (Step 3): each one fails when the line it guards is removed.

**Files:**
- Modify: `tests/modules/runs/application/services/test_replan_service.py` (imports; append helpers and tests)

**Interfaces:**
- Consumes (from Task 1, same file): `KNOWN`, `fresh(w)`, `resume_of(w, pre, accepted=None)`, `with_a3(w)`,
  `replan_of(w, pre, watch=None, *, accepted=None)`, `replanned(w, pre, change=unchanged, *, accepted=None, watch=None)`,
  `planned_ids(pre)`, `remaining_ids(pre)`; `ReplanService.watch`, `ReplanService.replan`, `Wired.replans()`.
- Produces: nothing used elsewhere.

- [ ] **Step 1: Add the imports and the tests**

In `test_replan_service.py`, change the `milestone_program` import to:

```python
from tests.modules.runs.application.services.milestone_program import (
    HANG_GUARD,
    PREFIX,
    Held,
    a_board,
    a_story,
    branch,
    run_id,
    two_stories,
)
```

and add, after the `unlit.modules.runs.application.services.replan_service` import line:

```python
from unlit.modules.runs.domain.errors import CardShapeError
```

(keep the import block sorted: `...services.replan_service` then `...domain.errors` then `...domain.models`).

Then append to the end of the file:

```python
def with_b3(w: Wired) -> Mapping[str, str]:
    """A subtask `b3` added under `B`, blocked by `b2`."""
    return added(w, [CardSeed("b3", parent="B", blocked_by=["b2"])])


def an_open_card_before_a_finished_one() -> Wired:
    """`a_board` of `A` (`a1`, then `a2`) and `B` (`b1`, then `b2`, `done`): `b1` is open before the finished `b2`."""
    return a_board(a_story("A", "a1", "a2"), a_story("B", "b1", "b2", done=["b2"]))


def test_the_watch_measures_from_the_new_board_afterwards():
    w = two_stories()
    pre = fresh(w)
    watch = w.replans().watch(pre)
    asked: list[tuple[bool, bool]] = []

    def drifted_at_a_pick(w: Wired) -> Mapping[str, str]:
        taken = watch.pick(w.ids["a1"])
        ids = with_a3(w)
        asked.append((taken, watch.pick(w.ids["a2"])))
        return ids

    result = replanned(w, pre, drifted_at_a_pick, watch=watch)
    settled = (watch.asked, watch.pick(None))
    added(w, [CardSeed("b2", parent="B", blocked_by=["b1"])])

    assert (asked, result.answer is pre, settled, watch.pick(None)) == ([(True, False)], False, (False, True), False)


def test_the_tree_of_the_start_reaches_the_preflight():
    w = two_stories()
    marked(w, "B", "done")
    pre = fresh(w)

    with w.engine().recorded(pre):
        with_a3(w)
        watch = w.replans().watch(pre)
        kept = replan_of(w, pre, watch, accepted=pre.milestone_card)
        settled = watch.pick(None)
        reopened = replan_of(w, pre, accepted=None)

    b, b1 = w.ids["B"], w.ids["b1"]
    assert (b in planned_ids(pre), b in planned_ids(kept), b1 in remaining_ids(kept), settled) == (
        False, False, False, True,
    )
    assert (b in planned_ids(reopened), b1 in remaining_ids(reopened)) == (True, True)


def test_the_warnings_of_the_new_plan_reach_the_answer():
    w = an_open_card_before_a_finished_one()
    pre = fresh(w)

    answer = replanned(w, pre, with_a3, accepted=pre.milestone_card).answer

    known = resume_of(w, pre, accepted=pre.milestone_card).warnings
    assert (pre.warnings, answer.warnings) == ((), known)
    assert known and all(text.startswith(KNOWN) for text in known)


def test_a_refused_replan_propagates_and_the_watch_still_asks():
    w = an_open_card_before_a_finished_one()
    pre = fresh(w)
    watch = w.replans().watch(pre)

    with pytest.raises(CardShapeError) as caught:
        replanned(w, pre, with_b3, accepted=pre.milestone_card, watch=watch)

    with pytest.raises(CardShapeError) as direct:
        resume_of(w, pre, accepted=pre.milestone_card)
    assert (str(caught.value), str(caught.value).startswith("stack: "), watch.asked) == (str(direct.value), True, True)
```

Notes for the engineer:
- `B` is marked `done` after the board is built (not through the seed), so adding `b1` cannot roll the story back.
- In `an_open_card_before_a_finished_one`, `b2` is `done` and no run built it, so a resume judges `B`'s stack: a story
  an edit touched refuses (`CardShapeError`, text starting `stack: `); an untouched one under `accepted` gives
  `warnings` starting with `KNOWN`. The fresh preflight makes no such check, so `fresh(w)` passes.
- `resume_of` runs after the hold is released; the run row is `started` and holds no lease then, so `unlit resume`
  plans exactly what the replan planned.

- [ ] **Step 2: Run the tests**

Run: `timeout 300 uv run pytest tests/modules/runs/application/services/test_replan_service.py -q`
Expected: `9 passed`.

- [ ] **Step 3: Mutation check (the RED of these tests), then restore**

Make each change below in `replan_service.py` alone, run the named test, see it FAIL, and undo the change before the
next one:

1. Delete the line `warnings=new.warnings,` →
   `timeout 300 uv run pytest tests/modules/runs/application/services/test_replan_service.py::test_the_warnings_of_the_new_plan_reach_the_answer -q`
   Expected: FAIL (`answer.warnings == ()` differs from `known`).
2. Delete the line `watch.replanned(new.milestone_card, _built(new), remaining)` →
   `timeout 300 uv run pytest tests/modules/runs/application/services/test_replan_service.py::test_the_watch_measures_from_the_new_board_afterwards -q`
   Expected: FAIL (`watch.asked` stays true, `pick(None)` answers `False`).
3. Replace `accepted=accepted,` with `accepted=None,` →
   `timeout 300 uv run pytest tests/modules/runs/application/services/test_replan_service.py::test_the_tree_of_the_start_reaches_the_preflight -q`
   Expected: FAIL (`B` planned in `kept`).

Then confirm the file is back to Task 1's content: `git diff unlit/modules/runs/application/services/replan_service.py`
Expected: no output.

- [ ] **Step 4: Lint and architecture**

Run: `uv run ruff check tests/modules/runs/application/services/test_replan_service.py`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no finding. If `no-duplicates` names the `remaining` comprehension in `replan_service.py` against
`pending_work._remaining_ids`, do not import the private function; report the finding instead.

- [ ] **Step 5: Commit**

```bash
git add tests/modules/runs/application/services/test_replan_service.py
git commit -m "test(runs): a replan keeps the start's tree, its warnings, refusals and the watch's new measure"
```

(Add the `Plan-Hash` trailer of the finished plan to the commit message when committing by hand on the card branch.)

---

## Spec (prepended, verbatim)

# 4.3 runs: the replan service plans a live run again: design

Card `bf04fb52` (milestone live-board-3, story S4, plan card 4.3, `Plan-Key: live-board-3/replan-service`).
Parent design: `docs/superpowers/specs/2026-12-28-live-board-3-design.md`, called **LB3** below, and the plan
`docs/superpowers/plans/2026-12-28-live-board-3.md`, called **PLAN**. Neither is in this checkout's tree: read them
with `git show docs/live-board-3-spec:<path>`. Where this spec and LB3 or PLAN differ, the card is right, and this
spec follows the card.

## 1. Goal

One service answers, for a milestone run that is being driven, whether its plan still stands or what the new plan
is. It holds no state of any run, so one instance serves every run of a board run at the same time. Nothing calls it
yet from the engine (card 4.9); this card adds the service, its wiring in the test program, and its tests.

- `unlit/modules/runs/application/services/replan_service.py` (new): `WatchFactory` and `ReplanService`.
- `tests/modules/runs/application/wired.py`: `Wired.replans()`.
- `tests/modules/runs/application/services/test_replan_service.py` (new).

## 2. Inherited constraints

- LB3 requirement rows (lines 209, 211, 229): `R-ADD` (a card added to a running milestone is run by the same run),
  `R-ORDER` (cards not yet started run in the order and on the stack the board gives at the replan), `R-KNOWN` (a
  replan of a run that started fresh judges in full only the stories an edit touched; the rest are warnings; a story
  `done` at the start reopens only when it gained an open card). This card makes the plan those rows need; it does not
  run it.
- LB3 D1 (lines 331-340): the run plans again inside itself, under the lease it holds; it is not stopped and resumed.
  So the replan reads the run while the run is live and its row `started`.
- LB3 D3 (lines 347-358): the replan calls `MilestonePreflightService.preflight(None, root=pre.root,
  resume_run_id=pre.run_id, ...)` on a worker thread; a board the replan refuses is a board `unlit resume` refuses,
  with the same text. No rule goes into the replan alone. "What the live run takes from the answer:
  `milestone_card`, `plan`, `levels`, `tips`, `keys`. Everything else stays the first preflight's: `resumed` (so a
  fresh run never reports itself resumed), `run_record`, `max_concurrent`." **The card adds `warnings`** to the taken
  fields: card 4.11 reads the new preflight's warnings from this answer.
- LB3 D14 (lines 432-475): `accepted` is the milestone's tree as the first, fresh preflight read it; `None` for a run
  resumed in this process. The rules it switches live in the preflight (card 3.2), not here.
- LB3 6.2, lines 563-576 and 584-586: `ReplanService` holds no state of any run; `watches` builds a
  `PlanWatchService` (a service may not build another service, so it is handed the class); `watch(pre)` is the watch
  over `pre.root`, `pre.milestone_card` and the ids of `missed_marks(pre.milestone_card, pre.plan)`; the reads use
  `asyncio.to_thread`; after a new plan, `watch.replanned(new.milestone_card, <its missed marks>, <its remaining
  subtasks>)`. The final signature there, `ReplanService(preflight, board, records, pause, watches, clock)` and
  `replan(pre, watch, stop, poster, *, accepted, prepare, waited, commands, allow_no_verification)`, is built up one
  argument at a time by the cards of S4 (PLAN lines 70-71); this card has only `(preflight, board, watches)` and
  `replan(pre, watch, *, accepted, commands, allow_no_verification)`, each argument where 6.2 places it.
- LB3 6.2, lines 527-541: the contract of `PlanWatchService` (`pick`, `asked`, `taken`, `replanned`, `settle`), which
  this card uses and does not change.
- PLAN "Card 4.3" (lines 505-537) and "Rules for every card" (lines 45-75); `CLAUDE.md`: no `#` comments in
  `unlit/` or `tests/`; docstrings state the contract only; at most about 300 changed lines; nothing stored changes
  shape (no new field, table, event kind, run status, command, option or exit code); nothing added to
  `tests/fakes/`; no test sleeps or asserts on the wall clock; no `@` before a name in a comment, commit message or
  test text; files written only through `tmp_path` / `tempfile`.
- Card rule: do not edit `milestone_preflight_service.py` (card 3.2's), `domain/models.py`, `runstore/domain/`,
  `recorded_work.py`, `built_tree.py`, `built_work.py`, `stack_links.py`, `left_out.py`, `left_out_service.py`,
  `integration_service.py`, `live_board_service.py`, `board_preflight_service.py`, `board_milestone_service.py`,
  `board_run_service.py`.
- `xarch` guards: `dead-code.untested` (every public name of the new file reached by a test: `WatchFactory`,
  `ReplanService`, `watch`, `replan`), `pass-through` (`watch` and `replan` must each do more than forward),
  `no-duplicates`, `private-imports`, "a service that builds another service".

## 3. Behavior

### 3.1 `WatchFactory`

`WatchFactory = Callable[[RunsBoard, Path, CardNode, Collection[str]], PlanWatchService]`, a module-level named
type with a docstring, in the style of `SuperviseFactory` / `PosterFactory` in `milestone_engine_service.py`
(lines 49-57). Its docstring states: it builds the watch of one run over the board given, at the repository root
given, holding the milestone node given as its measure and the card ids given as built (`PlanWatchService`'s
`board, root, milestone, built`). The class `PlanWatchService` itself is a `WatchFactory`.

### 3.2 `ReplanService(preflight: MilestonePreflightService, board: RunsBoard, watches: WatchFactory)`

Construction reads nothing and writes nothing. The instance keeps no state of any run: every call takes all it needs
from its arguments, so concurrent calls for different runs, on the same loop or on different threads, never see each
other.

### 3.3 `watch(pre: MilestonePreflight) -> PlanWatchService`

Answers `watches(board, pre.root, pre.milestone_card, built)`, `built` being every subtask id of
`missed_marks(pre.milestone_card, pre.plan)` (`unlit/modules/runs/application/logic/built_tree.py:36`), flattened in
the order it gives (stories in tree order, subtasks in story order). Reads nothing from the board itself (the watch's
construction reads nothing either), writes nothing, raises nothing of its own. Each call answers a new watch.

### 3.4 `async replan(pre, watch, *, accepted: CardNode | None, commands: Sequence[str], allow_no_verification: bool) -> MilestonePreflight`

`pre` is the preflight in force for a run that is held (its lease and rows recorded); `watch` is that run's watch.

1. **Nothing to plan.** When `watch.asked` is false, `watch.pick(None)` is called on a worker thread
   (`asyncio.to_thread`). When it answers `True`, the answer is `pre` itself (the very object, `is`), and nothing else
   happens: no preflight, no `replanned`, nothing written. When `watch.asked` is true, no pick is made (the watch
   would answer `False` without reading).
2. **The resume preflight of this very run.** Otherwise, on a worker thread:
   `preflight.preflight(None, root=pre.root, resume_run_id=pre.run_id, accepted=accepted, commands=commands,
   allow_no_verification=allow_no_verification)`. It reads the board and the run's rows, treats the run's own claims
   as no conflict (as any resume does), refreshes no git, writes nothing. Call its answer `new`.
3. **Measure from the new plan.** `watch.replanned(new.milestone_card, <every subtask id of
   missed_marks(new.milestone_card, new.plan)>, <the id of every remaining subtask of new.plan>)`, the remaining ones
   being `remaining_subtasks(story)` (`logic/story_doneness.py`) of each story of `new.plan.stories`, in census order.
   Then the answer is `dataclasses.replace(pre, milestone_card=new.milestone_card, plan=new.plan,
   levels=new.levels, tips=new.tips, keys=new.keys, warnings=new.warnings)`. Every other field is `pre`'s: `root`,
   `resumed` (a fresh run's stays `None`), `base_branch`, `branch_prefix`, `max_concurrent`, `run_id`, `run_record`.

Error paths:

- Any exception of the pick (a `BoardError`) or of the preflight (`BoardError`, `CardShapeError`, `CensusOrderError`,
  `DependencyCycleError`, `StoryBlockedError`, `NotResumableError`, `ClaimedError`, `WorkflowStepError`, ...)
  propagates unchanged, with the same text `unlit resume` would give. `watch.replanned` is not called, so a watch that
  asks keeps asking. Waiting on a refusal is card 4.5's.
- The replan itself writes nothing to the store, the board or git on any path.

The event loop stays free during both reads: another task on the loop runs to its end while the pick or the
preflight is in progress.

### 3.5 `Wired.replans() -> ReplanService`

In `tests/modules/runs/application/wired.py`, next to `milestone_preflights()` (line 262), with a docstring:
`ReplanService(self.milestone_preflights(), self.app.ports.runs.board, PlanWatchService)`, as `bootstrap/` will build
it. Imports stay sorted. Nothing in `bootstrap/` changes in this card.

### 3.6 Stop condition

If the resume preflight refuses the run because it is live or `started` (`RunIsLiveError`, `NotResumableError` for a
`started` row, or a `ClaimedError` naming the run's own claims), stop and say so: the preflight must leave out the
run's own claims, as a resume does. Exploration found it does not refuse (`resumable_run` refuses only unknown,
non-milestone, canceled and done runs; `live_claim(keys, excluding=resumed.id)`).

## 4. Tests

All in `tests/modules/runs/application/services/test_replan_service.py`, **integration tier**
(`tests/modules/runs/application/services/` is where `xarch where` puts tests of `application/services`): each runs
the real preflight, the real board, the real store and the real engine's recorded stage, wired as `bootstrap/` wires
them; only edges are faked (clock, uuids, child processes; `git` is real in the sandbox repository). The board is
`a_board` of `milestone_program.py`; it is changed only through the program's own commands (`added`, `marked`,
`rechained` of `wired.py`).

One helper in the file holds the run and calls `replan`, so later cards add arguments in one place. Its shape:
given `w`, a preflight `pre`, an optional `change` (a callable run inside the held run before the replan), `accepted`
and a `watch` (built by `w.replans().watch(pre)` when none is given), it enters `with w.engine().recorded(pre)`,
applies `change`, and returns `asyncio.run(w.replans().replan(pre, watch, accepted=..., commands=["true"],
allow_no_verification=False))` together with whatever the test reads inside the block. The fresh preflight is
`w.milestone_preflights().preflight(w.ids["M"], root=REPO, base_branch="main", branch_prefix=PREFIX)`.

| Test | What it proves |
|---|---|
| `test_a_settled_board_answers_the_very_preflight_and_records_nothing` | Unchanged board: the answer `is pre`; the store's events (`written`) and the board's statuses are the same after the replan as before it. |
| `test_a_card_added_gives_a_plan_that_holds_it_and_keeps_the_runs_own_record` | `a3` added under `A` behind `a2`: the answer's plan holds `a3` in `A` after `a2`, its keys claim `a3`; its `run_id`, `run_record`, `max_concurrent`, `base_branch`, `branch_prefix` are `pre`'s; nothing was written by the replan. (`R-ADD`, `R-ORDER`) |
| `test_the_new_plan_is_never_marked_resumed_for_a_fresh_run` | After a change on a fresh run, `answer.resumed is None`, although the preflight it made was a resume. |
| `test_the_watch_measures_from_the_new_board_afterwards` | After a replan over an added card the watch no longer asks and `pick(None)` is `True` on the unchanged board; a further change (`rechained` or another `added`) makes it `False` again. The watch was made to ask by a pick of a subtask first, so the replan's path with `asked` true is exercised. |
| `test_a_resumed_run_whose_mark_was_repaired_has_nothing_to_plan` | A seeded `escalated` run of `M` with a `done` row for `a1` while the board shows `a1` `in_progress`; resumed by `preflight(None, root=REPO, resume_run_id=...)`; the recorded stage writes the mark; the replan answers the very preflight (`a1` is among the watch's built ids, so the mark is no drift). |
| `test_the_tree_of_the_start_reaches_the_preflight` | `B` `done` with `b1` open from the start; a card added to `A`; with `accepted=pre.milestone_card` `B` stays closed in the new plan (no remaining subtask, not in `levels`); with `accepted=None`, on the same board, `B` is planned with `b1`. (`R-KNOWN`) |
| `test_a_replan_reads_the_board_off_the_loop` | `Held` (`milestone_program.py:87`) around the board's `tree`: while the replan's read is held, another task on the same loop runs to its end; then `go` is set and the replan finishes; `released == [True]`. No sleep; `threading.Event` only, bounded by `HANG_GUARD`. |
| `test_the_warnings_of_the_new_plan_reach_the_answer` | From the Review Focus: a story `B` whose open `b1` stands before a `done` `b2` from the start, a card added to `A`, `accepted` the start's tree: the answer's `warnings` are the new preflight's, non-empty, each starting with `on the board since the run started: `. |
| `test_a_refused_replan_propagates_and_the_watch_still_asks` | From the Review Focus: a change the resume preflight refuses (for example a card added behind the open-before-finished link of the test above, or `rechained` into a cycle); the refusal propagates with its preflight type and text; `watch.asked` stays true. |

Why integration and not unit: the behavior is the composition of the real preflight, the real watch and the run held
by the real recorded stage; a fake preflight would prove only the forwarding.

## 5. Out of scope

Each is its own card: the notice `board_replan` and the plan changes (4.4); the wait on a refused board, its notice
and comment, and `PlanRefused` (4.5, 4.6); `reclaim` of the claims and `prepare` (4.8); the engine's loop over rounds
and `replans` in `MilestoneEngineService` and in `bootstrap/` (4.9); recording `warnings` as `board_fault_known`
(4.11). The `stop`, `poster`, `prepare`, `waited`, `records`, `pause` and `clock` arguments of LB3 6.2 are not added
here. No change to `PlanWatchService` or `MilestonePreflightService`.

## 6. Review Focus (for the planner)

1. A refusal of the resume preflight: it must propagate unchanged and leave the watch asking, so the next read plans
   again (test `test_a_refused_replan_propagates_and_the_watch_still_asks`).
2. `warnings` of the new preflight must be in the answer, though PLAN's list leaves them out (test
   `test_the_warnings_of_the_new_plan_reach_the_answer`).
3. A watch already asking (a lane's pick found drift): the replan must not pick again and must plan (covered in
   `test_the_watch_measures_from_the_new_board_afterwards`).
4. `remaining` given to `replanned` must exclude subtasks of a closed story and finished or out-of-play ones, so a
   story that stays closed under `accepted` is not compared again (covered in
   `test_the_tree_of_the_start_reaches_the_preflight` by a following `pick(None)` answering `True`).
5. The run's own claims must not be a conflict for the live run (every test that changes the board; a
   `ClaimedError` there is the stop condition of 3.6).
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 4f75e3f5 -->
