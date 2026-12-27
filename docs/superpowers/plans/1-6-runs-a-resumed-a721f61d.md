# 1.6 runs: a resumed milestone plans from what the run built: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `MilestonePreflightService.preflight` plans a resumed milestone run from the board as the run's rows correct
it (`built_tree(tree, recorded_work(resumed))`, census with the rows' branches), and answers the raw tree read as
`milestone_card` for every run.

**Architecture:** One service file changes,
`unlit/modules/runs/application/services/milestone_preflight_service.py`. `preflight` reads `roots`, finds the
milestone there as today, reads `tree`, and passes that raw `tree` both to `_plan` and to the answer's
`milestone_card`. In `_plan`'s milestone branch, a new module-level private function `_built(tree, resumed)` answers
`(tree, None)` for a fresh run and `(built_tree(tree, recorded), recorded.branches)` for a resumed milestone run; the
census, the levels, the shape check, the outside-blocker check and the tips read the built tree and the branches. The
resumed story run branch (`StoryCensusService.story_plan`) is not touched. The pure functions `recorded_work`
(`logic/recorded_work.py`) and `built_tree` (`logic/built_tree.py`) already exist with their unit tests; this card
only wires them.

**Tech Stack:** Python 3.13, pydantic (`Run`, `StoryRun`, `SubtaskRun`, `CardNode`), frozen dataclasses (`Census`,
`SubtaskPlan`, `PlannedStory`), `pytest` with `pytest.param(..., id=...)` tables, `uv`, `ruff` (line length 140),
`xarch`.

**Spec:** `docs/superpowers/specs/1-6-runs-a-resumed-a721f61d.md`, prepended below in full.

## Global Constraints

- Gates, green with this card alone: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- At most about 300 changed lines (`git diff -M --numstat`); two files. Past 300, stop and say so.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only; update the docstring of every method
  whose contract changes (`preflight`).
- Tests run real code wired as `bootstrap/` wires it; only edges are faked; nothing added to `tests/fakes/`. No sleep,
  no wall-clock assertion. Temporary files only through `tmp_path` or `tempfile`.
- No existing assertion is edited; no guard, gate, profile or test is loosened.
- `xarch` guards: no public name no test reaches (`dead-code.untested`), no pass-through method, no four equal
  statements in two places (`no-duplicates`), no `_name` imported from another module, no service building a service.
  A private helper split out of `_plan` is fine.
- Imports to add: `built_tree` from `unlit.modules.runs.application.logic.built_tree`, `recorded_work` from
  `unlit.modules.runs.application.logic.recorded_work`.
- No edit of `unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/domain/`, `live_board_service.py`,
  `board_preflight_service.py`, `board_milestone_service.py`, `board_run_service.py`, `tests/fakes/`,
  `tests/recordings/`, `architecture/`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`; no new event kind, run
  status, command or exit code.
- This card does not call `links_to_check` and does not call `reopened_stories`; the preflight writes nothing.
- Every existing test of `test_milestone_preflight_service.py` and of
  `tests/modules/runs/application/services/test_resume_service.py` and `tests/modules/runs/application/test_resume.py` stays green unedited. If one fails, stop and say so.

## Review Focus

1. **A built card archived, not canceled.** Rule Kept names `canceled` or `archived`; a person who archives a built
   card expects the same as a cancel. Pinned by parametrizing the Kept test over `canceled` and `archived` (Task 1,
   Step 1, `test_a_card_the_run_built_and_a_person_canceled_stays_a_link_on_resume`).
2. **A canceled card whose row is not `done`.** Only a `done` row keeps a canceled card; a card the run tried and
   failed, then canceled, leaves the stack as it does today. Pinned by
   `test_a_built_card_whose_row_is_not_done_leaves_the_stack_when_canceled` (Task 1, Step 1).
3. **A built card a person put back to `todo`.** Rule Once turns only `in_progress` into `done`; a person who moves a
   built card to `todo` asks for it again, so it is planned, and it keeps its recorded branch. Pinned by
   `test_a_built_card_a_person_put_back_to_todo_is_planned_again_on_its_recorded_branch` (Task 1, Step 1).
4. **A `merged` story with a new open subtask.** Rule Reopened names `done`, not `merged`: merged work is landed, and
   a card added under it is not run. Pinned by `test_an_open_card_under_a_merged_story_is_not_planned_on_resume`
   (Task 1, Step 1).
5. **A reopened story that blocks another story.** Once a `done` story is planned again, a story it blocks waits for
   it (next level) and roots on its new tip. Pinned by the extra `Story 2` of
   `test_a_card_under_a_done_story_is_planned_whatever_the_storys_row_says` (Task 1, Step 1).

---

## The spec (prepended verbatim)

## 1.6 runs: a resumed milestone plans from what the run built — design spec

Card `a721f61d-1198-4ab7-b98c-9a32f817afd6`, plan key `live-board-2/resume-plan`, plan task A4 (without its
`built_work_problems` part). About 240 counted lines.

Parent spec: `docs/superpowers/specs/2026-12-27-live-board-2-design.md` on branch `docs/live-board-2-spec` (read
with `git show docs/live-board-2-spec:<path>`). Parent plan: `docs/superpowers/plans/2026-12-27-live-board-2.md` on the
same branch, Task A4 (l.195-219) and "Global constraints" (l.32-57). Where this spec and the parent differ, the card
wins, and this spec follows the card.

### 1. Goal

When `unlit resume` (or, later, a replan) preflights a **milestone** run that already has rows, the plan is made from
what the run built, not from the board alone:

- a card the run built and a person canceled since stays a link of its story's stack (`R-KEPT`);
- a card the run built keeps the branch its row records, whatever its title is now (`R-BRANCH`);
- a card under a story the board shows `done` is planned (`R-REOPEN`, the planning half only);
- a card the run built whose `done` mark the board missed is not built again (`R-ONCE`).

A run whose board nobody edited plans exactly as today (`R-SAME`).

Inherited from the parent spec:

| Constraint | Source |
|---|---|
| The three rules (Kept, Branch, Reopened) read the board for a milestone run that has rows | D5, l.263-278 |
| One plan function for a replan and a resume: the rules sit inside `MilestonePreflightService.preflight` for a resumed milestone run | D3, l.228-240 |
| Order inside the preflight: tree read, `recorded_work(resumed)`, `built_tree(tree, recorded)` judged for shape, census `flatten_milestone(..., recorded.branches)`, then the claim check | 6.2, l.474-482 |
| `milestone_card` of the answer is the node the tree read answered, raw, for every run | 6.2, l.479-481; 8.1, l.661 |
| A fresh run and a resumed story run plan as today; the preflight writes nothing | 6.2, l.481-482 |
| Contract change listed for `MilestonePreflightService.preflight` and `MilestonePreflight` | 8.1, l.657-661 |
| `R-KEPT`, `R-BRANCH`, `R-REOPEN`, `R-ONCE`, `R-SAME` | requirement table, l.95-107 |

### 2. Behavior

All of it is in `MilestonePreflightService.preflight` (`unlit/modules/runs/application/services/milestone_preflight_service.py`).

#### 2.1 A resumed milestone run (`resume_run_id` given, the run's `config.story_id` is `None`)

1. `recorded = recorded_work(resumed)` (built by card 1.1, `logic/recorded_work.py`).
2. `planned = built_tree(tree, recorded)` (built by card 1.3, `logic/built_tree.py`), where `tree` is the node the one
   `self._board.tree(...)` read answered. `built_tree` returns a copy; `tree` is not changed.
3. The census is `flatten_milestone(planned, recorded.branches)`.
4. `assert_card_shape(planned)` and `assert_no_open_outside_blockers(roots, planned, plan.stories)` judge the built
   tree.
5. `plan_levels`, `story_tips` and `milestone_claims(tree.id, ...)` read that census, as today. `planned.id == tree.id`.

What this gives a caller, observably:

- **Kept.** A subtask whose row is `done`, that is in `recorded.kept` (its row's base is recorded by no other `done`
  row of its story), and whose card is now `canceled` or `archived` is in the census as `done`, with its recorded
  branch. The next subtask of its story stacks on that branch (`PlannedStory.bases[next] == recorded branch`). The
  story's `blocked_by` and the subtasks' edges stay as the board has them, so a chain that runs through the canceled
  card still passes the shape check.
- **Branch.** Every subtask whose row is `done` carries `SubtaskPlan.branch == row.branch` in the census; the bases and
  tips derived from it use that branch, even when the card's title now derives another one.
- **Reopened.** A story whose card is `done` (not `merged`) and that has a subtask neither finished nor out of play is
  in the census as `in_progress`, so its open subtasks are in `levels`, whatever the story's row says, and whether it
  has one.
- **Once.** A subtask whose row is `done` and whose card reads `in_progress` is in the census as `done`; it is not a
  card any level will build, and the next subtask stacks on its recorded branch.

The order of the refusals stays as it is today: `CensusOrderError` from the flatten, `DependencyCycleError` from
`plan_levels`, `CardShapeError` from `assert_card_shape`, `StoryBlockedError` from
`assert_no_open_outside_blockers`, then `ClaimedError` from the claim check. A refusal still leaves no git refresh,
nothing written and the clock unread (but the claim check's one read).

#### 2.2 `milestone_card` of the answer

For every run, fresh, resumed milestone or resumed story: `MilestonePreflight.milestone_card` is the node the `tree`
read answered, **as read** — not the node of the `roots` read, and not the built tree. A card kept by rule Kept
reads `canceled` in `milestone_card` and `done` in the census. `find_milestone` / `find_run_milestone` still run on
the `roots` read and keep their refusals and their place before the tree read; their node is only used for its id.
`mint_run_id`, `Run.milestone_id` and the resume's `milestone_id` stamp read `milestone_card.id`, the same id as today.
Downstream readers (`milestone_engine_service.py`) read only `.id` today; the type stays `CardNode`.

#### 2.3 Unchanged

- A fresh run: `flatten_milestone(tree)` with no branches, shape and blockers judged on `tree`, git refreshed once,
  clock read once for id and record, exactly as today.
- A resumed story run: `StoryCensusService.story_plan(tree, story_card, roots, ...)` reads the raw tree; no rule of
  2.1 applies. A card whose row is `done` and that was canceled since leaves the story's stack as today.
- Every resume: no git refresh, no write, no clock read beyond the claim check's.
- The board is read once by `roots` and once by `tree`; no extra read is added.

#### 2.4 Docstring of `preflight`

The docstring keeps its refusal order and adds, as contract only (no history, no milestone, no implementation):

- for a resumed run without a story, the plan, the shape check and the outside-blocker check read the board with the
  run's rows: a card whose row is `done` and that was canceled or archived since stays a link of its story's stack,
  unless another `done` row of its story records the same base; a card whose row is `done` keeps that row's branch; a
  built card the board shows `in_progress` is finished; a story the board shows `done` with a subtask neither finished
  nor out of play is planned, its open subtasks included;
- `milestone_card` is the node of the tree read, as the board gave it, for every run.

### 3. Error paths

No new error and no new refusal. The refusals of 2.1 keep their order and their texts. A board that `built_tree`
makes well shaped (a chain through a kept card) is no longer refused for its shape on a resume; a board that is
misshapen for another reason is refused as today (`test_a_resumed_milestone_run_is_refused_when_its_milestone_became_misshapen`
stays green, unedited).

### 4. Out of scope

- Refusing built work that moved (D11, `built_work_problems`, `R-BUILT`): card 1.7. The plan task A4 tests
  `test_an_open_card_put_before_a_built_one_refuses_the_resume`, `test_two_built_cards_swapped_refuse_the_resume`,
  `test_a_built_card_moved_to_another_milestone_refuses_the_resume` and `test_the_refusal_comes_before_the_claim_check`
  belong there, not here.
- Finished cards that are no real link, looked up in git (D12, `links_to_check`, `StoryCensusService.unlinked`):
  card 1.9. This card does not call `links_to_check`.
- Writing the reopened story's status `in_progress` on the board (D5 rule 3, second half; `reopened_stories`): card
  1.11. The preflight writes nothing.
- The replan, the plan watch, the lane changes: other stories.
- No edit of `unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/domain/`, `live_board_service.py`,
  `board_preflight_service.py`, `board_milestone_service.py`, `board_run_service.py`, `tests/fakes/`,
  `tests/recordings/`, `architecture/`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`; no new event kind, run
  status, command or exit code.

### 5. Tests

All in `tests/modules/runs/application/services/test_milestone_preflight_service.py`, the service tier: they drive
the real `MilestonePreflightService` as `bootstrap/` wires it (`wired`, real store, real board, real `git` in the
sandbox `REPO`, fake clock), because every rule is about how the real board read and the real stored rows meet; a
logic-tier test would only repeat the unit tests of `built_tree` and `recorded_work` that cards 1.1 and 1.3 already
hold. Every resume test goes through `accepted(w)` so it also proves no git, no write and no extra clock read.

The run with rows is seeded through the real store: `record_run` of `a_run(w)`, then `record_story` of each story row
without its subtasks and `record_subtask` of each subtask row (`record_run` writes no `stories`), with `StoryRun(card_id, title, level, status, subtasks=[SubtaskRun(card_id, branch, base_branch, status)])`. Row
branches and bases are those the run would have derived (`branch_of(w, title)`; the first subtask's base is
`main`). The board is changed with `marked(w, title, status)` and `added(w, [CardSeed(...)])` from
`tests/modules/runs/application/wired.py`. No helper is added outside the test file; a small private seeding helper
inside it is fine when two tests share four equal statements (`no-duplicates`).

| Test | Board and rows | Asserts |
|---|---|---|
| `test_a_card_the_run_built_and_a_person_canceled_stays_a_link_on_resume` | Story 1 with three chained subtasks; rows: subtask 1 and 2 `done`; then subtask 2 marked `canceled` | accepted (shape passes with the edges as the board has them); the census lists subtask 2 as `done` with its recorded branch; `pre.levels[0][0].bases[subtask 3] == branch of subtask 2`; `edges(pre.plan)` as the board has them |
| `test_a_built_card_renamed_since_keeps_its_recorded_branch_on_resume` | Story 1 with two chained subtasks, subtask 1 `done` on the board; row of subtask 1 `done` with a branch other than the one its current title derives (the row records the branch of its old title: there is no public rename helper, and this is the same stored state) | the census gives subtask 1 the recorded branch; `bases[subtask 2]` is that branch; the story's tip in `pre.tips` follows from it |
| `test_a_card_under_a_done_story_is_planned_whatever_the_storys_row_says` | parametrized over the story's row: none, `pending`, `started`, `done`. Story 1 `done` with one `done` subtask (row `done` when the story has a row), then a subtask added under it with `added`, blocked by the done one so the story stays one chain | the story is `in_progress` in the census; the added subtask is in `levels` with base the branch of the done subtask; its card claim is in `pre.keys` |
| `test_the_milestone_card_is_the_tree_as_the_board_gave_it` | parametrized over a fresh run (`refreshed`) and a resume whose kept card was canceled | `pre.milestone_card == w.app.ports.runs.board.tree(<milestone id>, repo_dir=REPO)` read after the preflight; on the resume the kept card reads `canceled` in `milestone_card` and `done` in the census |
| `test_a_built_card_whose_done_mark_was_missed_is_not_planned_again` | Story 1 with two chained subtasks; row of subtask 1 `done`; card of subtask 1 marked `in_progress` | subtask 1 is `done` in the census; the level's next card is subtask 2, based on subtask 1's recorded branch |
| `test_a_run_whose_board_nobody_edited_plans_as_before` | two stories, rows `done` for the subtasks the board shows `done`, branches derived | `edges`, `wave_ids(levels)`, each level's `bases` and `tip`, `tips` and `keys` equal those of a fresh preflight (`refreshed`) of the same board; each done subtask's census branch equals `branch_of` |
| `test_a_resumed_story_run_reads_the_board_as_it_is` | a story run (`story_id` set) of Story 1 with two chained subtasks; row of subtask 1 `done`; card of subtask 1 then marked `canceled` | the canceled card is not in the census; subtask 2 is not based on the canceled card's branch (it roots as `story_plan` roots it today) |

Plus, unedited and green: every existing test of `test_milestone_preflight_service.py` and of
`tests/modules/runs/application/services/test_resume_service.py` and `tests/modules/runs/application/test_resume.py`, which pin `R-SAME` for a board nobody edited. If one fails,
stop and say so: the parent spec's prototype ran the whole suite with these rules and none did.

### 6. Global constraints for the planner

- Gates, green with this card alone: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- At most about 300 changed lines (`git diff -M --numstat`); two files. Past 300, stop and say so.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only; update the docstring of every method
  whose contract changes (`preflight`).
- Tests run real code wired as `bootstrap/` wires it; only edges are faked; nothing added to `tests/fakes/`. No sleep,
  no wall-clock assertion. Temporary files only through `tmp_path` or `tempfile`.
- No existing assertion is edited; no guard, gate, profile or test is loosened.
- `xarch` guards: no public name no test reaches (`dead-code.untested`), no pass-through method, no four equal
  statements in two places (`no-duplicates`), no `_name` imported from another module, no service building a service.
  A private helper split out of `_plan` is fine.
- Imports to add: `built_tree` from `unlit.modules.runs.application.logic.built_tree`, `recorded_work` from
  `unlit.modules.runs.application.logic.recorded_work`.

---


## File Structure

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/runs/application/services/milestone_preflight_service.py` | Modify | `preflight` answers the tree read as `milestone_card` and passes it to `_plan`; `_plan` plans a resumed milestone run from `_built(tree, resumed)`; new module-level `_built`; docstring of `preflight` extended |
| `tests/modules/runs/application/services/test_milestone_preflight_service.py` | Modify (append only, plus imports) | Seeding helpers for runs with rows, and the seven spec tests plus the four Review Focus tests |

One task: the service change is about twenty lines and every new test needs it; no reviewer could approve the tests
while rejecting the wiring, or the other way round.

---

### Task 1: the resumed milestone run plans from the built tree

**Files:**
- Modify: `unlit/modules/runs/application/services/milestone_preflight_service.py` (imports at l.1-27; `preflight`
  docstring at l.75-111; body l.137-142; `_plan` l.192-212)
- Test: `tests/modules/runs/application/services/test_milestone_preflight_service.py` (imports l.13-45; append at the
  end of the file, after l.853)

**Interfaces:**
- Consumes (exist already, do not change):
  - `recorded_work(run: Run) -> RecordedWork` in `unlit/modules/runs/application/logic/recorded_work.py`;
    `RecordedWork.branches: Mapping[str, str]`, `.kept: frozenset[str]`, `.stories: frozenset[str]`.
  - `built_tree(root: CardNode, recorded: RecordedWork) -> CardNode` in
    `unlit/modules/runs/application/logic/built_tree.py`; answers a new copy, `root` unchanged, same `id`.
  - `flatten_milestone(root: CardNode, branches: Mapping[str, str] | None = None) -> Census`.
  - Test rig: `marked(w: Wired, title: str, status: str) -> None` and `added(w: Wired, cards: Sequence[CardSeed]) ->
    dict[str, str]` in `tests/modules/runs/application/wired.py`; `StoryRun(card_id, title, level, status, subtasks)`
    and `SubtaskRun(card_id, branch, base_branch, status)` in `unlit/modules/runs/domain/models.py` (statuses:
    `pending`, `started`, `done`, `failed`, `escalated`, `stopped`, `canceled`).
- Produces: no new public name. `MilestonePreflight.milestone_card` keeps its type `CardNode`; its value is now the
  node `self._board.tree(...)` answered, raw.

Background the engineer needs:

- The board stores `todo`, `in_progress`, `done`, `merged`, `canceled`, `archived`; a `todo` card with an unreleased
  blocker reads `blocked`, which the census maps to `todo`. The tests below therefore never assert the status of an
  open card, only of `done` ones and of stories.
- `a_board(...)`, `story(...)`, `a_run(w)`, `recorded(w, run)`, `branch_of(w, title)`, `accepted(w, act=resumed, ...)`,
  `refreshed(w)`, `edges(census)`, `wave_ids(levels)` already exist in the test file (l.75-233). `accepted` proves the
  preflight ran exactly the given `git`, left the store, the board, the refs, the agents and the commands as they were,
  and read the clock only for the claim check (plus `reads`). `refreshed` is a fresh preflight with its one git refresh
  and one clock read.
- Branches: `branch_of(w, title)` is the branch the run derives for the subtask `title`
  (`subtask_branch(PREFIX, SubtaskPlan(id, title, status))`; the status does not change the branch). A run's first
  subtask row is based on `main`; each next one on the branch of the row before.
- `assert_card_shape` refuses a chain broken by a canceled card (`s1 -> s2(canceled) -> s3` reads "s1 and s3 can run at
  the same time") unless the story is finished. That is why the Kept test fails before the change with
  `CardShapeError`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/application/services/test_milestone_preflight_service.py`, change the `wired` import block
(l.13-25) to add `marked`:

```python
from tests.modules.runs.application.wired import (
    SPREAD_UUIDS,
    CardSeed,
    Wired,
    a_tip,
    added,
    ancestry,
    blocked_into_a_cycle,
    events,
    git,
    marked,
    origin_probe,
    wired,
)
```

and change the models import (l.43) to:

```python
from unlit.modules.runs.domain.models import CheckConfig, Run, RunConfig, StoryRun, SubtaskRun
```

Then append at the end of the file (after `test_a_resume_keeps_or_replaces_the_recorded_harness_timeouts`):

```python
def subtask_row(w: Wired, title: str, base: str, *, status: str = "done", branch: str | None = None) -> SubtaskRun:
    """The row of the subtask `title` of `status`, stacked on `base`, on `branch` or else the branch it derives."""
    return SubtaskRun(
        card_id=w.ids[title], branch=branch_of(w, title) if branch is None else branch, base_branch=base, status=status,
    )


def story_row(w: Wired, title: str, *subtasks: SubtaskRun, status: str = "started", level: int = 0) -> StoryRun:
    """The row of the story `title` of `status` at `level`, holding `subtasks`."""
    return StoryRun(card_id=w.ids[title], title=title, level=level, status=status, subtasks=list(subtasks))


def with_rows(w: Wired, *stories: StoryRun, **config: object) -> Run:
    """`a_run(w, **config)` recorded with `stories` and their subtask rows, as `w`'s store holds it."""
    run = a_run(w, **config)
    records = w.app.ports.runs.records
    with records.hold(run.id, ()):
        records.record_run(run)
        for each in stories:
            records.record_story(each.model_copy(update={"subtasks": []}))
            for row in each.subtasks:
                records.record_subtask(each.card_id, row)
    return w.run(run.id)


def renamed(w: Wired, title: str) -> str:
    """The branch the subtask `title` derived under the title it had before a rename."""
    return subtask_branch(PREFIX, SubtaskPlan(w.ids[title], f"Old name of {title}", "done"))


def census_of(pre: MilestonePreflight) -> dict[str, tuple[str, str | None]]:
    """Each subtask of `pre`'s census with its status and its branch."""
    return {subtask.id: (subtask.status, subtask.branch) for each in pre.plan.stories for subtask in each.subtasks}


def geometry(pre: MilestonePreflight) -> tuple[object, ...]:
    """What `pre` plans: the story edges, the levels, each planned story's bases and tip, the tips and the keys."""
    return (
        edges(pre.plan), wave_ids(pre.levels), [(each.bases, each.tip) for level in pre.levels for each in level],
        pre.tips, pre.keys,
    )


def a_dropped_built_card(status: str = "canceled") -> Wired:
    """`Story 1` with three chained subtasks, the first `done`; a run whose rows record the first two `done`, each on
    the branch it derives and stacked on the one before; then the second set to `status` on the board."""
    w = a_board(story(1, subtasks=3, first_status="done"))
    with_rows(w, story_row(
        w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main"),
        subtask_row(w, "Story 1 subtask 2", branch_of(w, "Story 1 subtask 1")),
    ))
    marked(w, "Story 1 subtask 2", status)
    return w


@pytest.mark.parametrize("status", ["canceled", "archived"])
def test_a_card_the_run_built_and_a_person_canceled_stays_a_link_on_resume(status):
    w = a_dropped_built_card(status)
    s1, s2, s3 = (w.ids[f"Story 1 subtask {k}"] for k in (1, 2, 3))

    pre = accepted(w)

    assert (census_of(pre)[s2], pre.levels[0][0].bases, edges(pre.plan), wave_ids(pre.levels)) == (
        ("done", branch_of(w, "Story 1 subtask 2")),
        {s1: "main", s2: branch_of(w, "Story 1 subtask 1"), s3: branch_of(w, "Story 1 subtask 2")},
        [(w.ids["Story 1"], [])],
        [[w.ids["Story 1"]]],
    )


def test_a_built_card_renamed_since_keeps_its_recorded_branch_on_resume():
    w = a_board(story(1, subtasks=2, first_status="done"), story(2, status="done"))
    old1, old2 = renamed(w, "Story 1 subtask 1"), renamed(w, "Story 2 subtask 1")
    with_rows(
        w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main", branch=old1)),
        story_row(w, "Story 2", subtask_row(w, "Story 2 subtask 1", "main", branch=old2), status="done"),
    )

    pre = accepted(w)

    census = census_of(pre)
    assert (
        census[w.ids["Story 1 subtask 1"]], census[w.ids["Story 2 subtask 1"]],
        pre.levels[0][0].bases[w.ids["Story 1 subtask 2"]], pre.tips, old1 == branch_of(w, "Story 1 subtask 1"),
    ) == (
        ("done", old1), ("done", old2), old1,
        [{"story": w.ids["Story 1"], "tip": branch_of(w, "Story 1 subtask 2")}, {"story": w.ids["Story 2"], "tip": old2}],
        False,
    )


@pytest.mark.parametrize("story_status", [
    pytest.param(None, id="no story row"),
    pytest.param("pending", id="a pending story row"),
    pytest.param("started", id="a started story row"),
    pytest.param("done", id="a done story row"),
])
def test_a_card_under_a_done_story_is_planned_whatever_the_storys_row_says(story_status):
    w = a_board(story(1, status="done"), story(2, blocked_by=["Story 1"]))
    rows = [] if story_status is None else [
        story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main"), status=story_status),
    ]
    with_rows(w, *rows)
    new = added(w, [CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"])])["Story 1 subtask 2"]
    tip = subtask_branch(PREFIX, SubtaskPlan(new, "Story 1 subtask 2", "todo"))

    pre = accepted(w)

    assert (
        pre.plan.stories[0].status, wave_ids(pre.levels), pre.levels[0][0].bases, pre.levels[1][0].bases,
        card_claim(new) in pre.keys,
    ) == (
        "in_progress",
        [[w.ids["Story 1"]], [w.ids["Story 2"]]],
        {w.ids["Story 1 subtask 1"]: "main", new: branch_of(w, "Story 1 subtask 1")},
        {w.ids["Story 2 subtask 1"]: tip},
        True,
    )


@pytest.mark.parametrize("make, act, kept", [
    pytest.param(a_chained_milestone, refreshed, (), id="a fresh run"),
    pytest.param(a_dropped_built_card, accepted, ("Story 1 subtask 2",), id="a resume whose built card was canceled"),
])
def test_the_milestone_card_is_the_tree_as_the_board_gave_it(make, act, kept):
    w = make()

    pre = act(w)

    tree = w.app.ports.runs.board.tree(w.ids[MILESTONE_TITLE], repo_dir=REPO)
    shown = {card.id: card.status for each in pre.milestone_card.children for card in each.children}
    census = census_of(pre)
    assert (pre.milestone_card, [(shown[w.ids[title]], census[w.ids[title]][0]) for title in kept]) == (
        tree, [("canceled", "done") for _ in kept],
    )


def test_a_built_card_whose_done_mark_was_missed_is_not_planned_again():
    w = a_board(story(1, subtasks=2, first_status="in_progress"))
    with_rows(w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main")))
    s1, s2 = w.ids["Story 1 subtask 1"], w.ids["Story 1 subtask 2"]

    pre = accepted(w)

    assert (census_of(pre)[s1], pre.levels[0][0].bases, pre.keys) == (
        ("done", branch_of(w, "Story 1 subtask 1")),
        {s1: "main", s2: branch_of(w, "Story 1 subtask 1")},
        [card_claim(w.ids[MILESTONE_TITLE]), card_claim(w.ids["Story 1"]), card_claim(s2), branch_claim(INTEGRATE)],
    )


def test_a_run_whose_board_nobody_edited_plans_as_before():
    w = a_board(
        story(1, subtasks=2, first_status="done"), story(2, subtasks=2, first_status="done", blocked_by=["Story 1"]),
    )
    with_rows(
        w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main")),
        story_row(w, "Story 2", subtask_row(w, "Story 2 subtask 1", branch_of(w, "Story 1 subtask 2")), level=1),
    )
    done = ("Story 1 subtask 1", "Story 2 subtask 1")

    pre = accepted(w)
    base = refreshed(w)

    assert (geometry(pre), [census_of(pre)[w.ids[title]][1] for title in done]) == (
        geometry(base), [branch_of(w, title) for title in done],
    )


def test_a_resumed_story_run_reads_the_board_as_it_is():
    w = a_board(story(1, subtasks=2, first_status="done"))
    with_rows(w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main")), story_id=w.ids["Story 1"])
    marked(w, "Story 1 subtask 1", "canceled")

    pre = accepted(w)

    assert (list(census_of(pre)), pre.levels[0][0].bases) == (
        [w.ids["Story 1 subtask 2"]], {w.ids["Story 1 subtask 2"]: "main"},
    )


def test_a_built_card_whose_row_is_not_done_leaves_the_stack_when_canceled():
    w = a_board(story(1, subtasks=2, first_status="done"))
    with_rows(w, story_row(
        w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main"),
        subtask_row(w, "Story 1 subtask 2", branch_of(w, "Story 1 subtask 1"), status="failed"),
    ))
    marked(w, "Story 1 subtask 2", "canceled")

    pre = accepted(w)

    assert (list(census_of(pre)), pre.levels) == ([w.ids["Story 1 subtask 1"]], [])


def test_a_built_card_a_person_put_back_to_todo_is_planned_again_on_its_recorded_branch():
    w = a_board(story(1, subtasks=2, first_status="done"))
    with_rows(w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main")))
    marked(w, "Story 1 subtask 1", "todo")
    s1 = w.ids["Story 1 subtask 1"]

    pre = accepted(w)

    assert (census_of(pre)[s1], card_claim(s1) in pre.keys) == (("todo", branch_of(w, "Story 1 subtask 1")), True)


def test_an_open_card_under_a_merged_story_is_not_planned_on_resume():
    w = a_board(story(1, status="merged"))
    with_rows(w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main"), status="done"))
    added(w, [CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"])])

    pre = accepted(w)

    assert (pre.plan.stories[0].status, pre.levels, pre.keys) == (
        "merged", [], [card_claim(w.ids[MILESTONE_TITLE]), card_claim(w.ids["Story 1"]), branch_claim(INTEGRATE)],
    )
```

Notes on these tests:

- `with_rows` records the run, then each story row and each subtask row, through the real store. It does not use
  `recorded(w, run.model_copy(update={"stories": ...}))`: `record_run` writes the run without its `stories`
  (`DbRunStore.record_run` excludes them), so rows seeded that way never reach the preflight and every rule test would
  see a run with no rows. The rows are what `resumable_milestone_run` loads back.
- `renamed` gives the old title a different leading slug (`Old name of ...`): `task_stem` truncates the slug, so a
  suffix such as `before its rename` derives the same branch as the current title and the test would assert nothing.
- The `story_status` parametrization keeps the story row's own status free (`pending`, `started`, `done`) because rule
  Reopened reads the board's story status, never the row's.
- In the merged test the subtask row is `done` and the story card `merged`: `built_tree` keeps a `merged` story, so the
  added open card stays unplanned (it is not in `remaining_subtasks` of a closed story).
- `geometry(pre) == geometry(base)` also compares `pre.keys` with a fresh run's keys: both are
  `milestone_claims(<milestone id>, ...)` of the same stories.

- [ ] **Step 2: Run the new tests to verify the right ones fail**

Run:

```bash
timeout 600 uv run pytest -q tests/modules/runs/application/services/test_milestone_preflight_service.py -k "stays_a_link or renamed_since or under_a_done_story or tree_as_the_board or done_mark_was_missed or nobody_edited or reads_the_board_as_it_is or row_is_not_done or put_back_to_todo or merged_story"
```

Expected, before the service change:

- FAIL `test_a_card_the_run_built_and_a_person_canceled_stays_a_link_on_resume[canceled]` and `[archived]` with
  `CardShapeError` (`"Story 1 subtask 1" ... and "Story 1 subtask 3" ... can run at the same time`).
- FAIL `test_a_built_card_renamed_since_keeps_its_recorded_branch_on_resume`: the census branch is `None` and the base
  of subtask 2 is the derived branch, not `old1`.
- FAIL all four `test_a_card_under_a_done_story_is_planned_whatever_the_storys_row_says[...]`: the story reads `done`
  and `pre.levels` holds only `Story 2` (`IndexError` on `pre.levels[1]`, or the first tuple element differs).
- FAIL `test_the_milestone_card_is_the_tree_as_the_board_gave_it[a resume whose built card was canceled]` with
  `CardShapeError`. The `[a fresh run]` case may already pass: the `roots` read carries the same subtree; it pins the
  contract that `milestone_card` is the tree read.
- FAIL `test_a_built_card_whose_done_mark_was_missed_is_not_planned_again`: subtask 1 reads `in_progress` with branch
  `None`, and its card claim is in `pre.keys`.
- FAIL `test_a_run_whose_board_nobody_edited_plans_as_before`: the census branches are `[None, None]`.
- FAIL `test_a_built_card_a_person_put_back_to_todo_is_planned_again_on_its_recorded_branch`: the census branch is
  `None`.
- PASS (guards of today's behavior, they must stay green after the change):
  `test_a_resumed_story_run_reads_the_board_as_it_is`,
  `test_a_built_card_whose_row_is_not_done_leaves_the_stack_when_canceled`,
  `test_an_open_card_under_a_merged_story_is_not_planned_on_resume`.

If a test fails for another reason (a seeding error, an import error), fix the test, not the service.

- [ ] **Step 3: Write the implementation**

In `unlit/modules/runs/application/services/milestone_preflight_service.py`:

3a. Add the two imports, keeping the import block sorted (ruff `I`): after
`from unlit.modules.runs.application.logic.assert_card_shape import assert_card_shape` add

```python
from unlit.modules.runs.application.logic.built_tree import built_tree
```

and after `from unlit.modules.runs.application.logic.plan_levels import plan_levels` add

```python
from unlit.modules.runs.application.logic.recorded_work import recorded_work
```

3b. In `preflight`, replace

```python
        roots = self._board.roots(repo_dir=root)
        milestone_card = find_milestone(roots, milestone) if resumed is None else find_run_milestone(roots, resumed)
        tree = self._board.tree(milestone_card.id, repo_dir=root)
        plan, levels, tips, keys = self._plan(
            tree, resumed, roots, root=root, base_branch=base_branch, branch_prefix=branch_prefix,
        )
```

with

```python
        roots = self._board.roots(repo_dir=root)
        found = find_milestone(roots, milestone) if resumed is None else find_run_milestone(roots, resumed)
        milestone_card = self._board.tree(found.id, repo_dir=root)
        plan, levels, tips, keys = self._plan(
            milestone_card, resumed, roots, root=root, base_branch=base_branch, branch_prefix=branch_prefix,
        )
```

Everything after it (`mint_run_id(milestone_card.id, ...)`, `milestone_id=milestone_card.id`, the answer's
`milestone_card=milestone_card`) stays as written: the id is the same, the node is now the tree read.

3c. In `_plan`, replace the milestone branch

```python
        if resumed is None or story_id is None:
            plan = flatten_milestone(tree)
            levels = plan_levels(plan.stories, branch_prefix=branch_prefix, base_branch=base_branch)
            assert_card_shape(tree)
            assert_no_open_outside_blockers(roots, tree, plan.stories)
            tips = story_tips(plan.stories, branch_prefix=branch_prefix, base_branch=base_branch)
            return plan, levels, tips, milestone_claims(tree.id, plan.stories, branch_prefix)
```

with

```python
        if resumed is None or story_id is None:
            planned, branches = _built(tree, resumed)
            plan = flatten_milestone(planned, branches)
            levels = plan_levels(plan.stories, branch_prefix=branch_prefix, base_branch=base_branch)
            assert_card_shape(planned)
            assert_no_open_outside_blockers(roots, planned, plan.stories)
            tips = story_tips(plan.stories, branch_prefix=branch_prefix, base_branch=base_branch)
            return plan, levels, tips, milestone_claims(tree.id, plan.stories, branch_prefix)
```

The refusal order (`CensusOrderError` from the flatten, `DependencyCycleError` from `plan_levels`, `CardShapeError`,
`StoryBlockedError`) is unchanged. The story-run branch below it is not touched.

3d. Append a module-level private function at the end of the file (after the class):

```python
def _built(tree: CardNode, resumed: Run | None) -> tuple[CardNode, Mapping[str, str] | None]:
    if resumed is None:
        return tree, None
    recorded = recorded_work(resumed)
    return built_tree(tree, recorded), recorded.branches
```

(`Mapping`, `CardNode` and `Run` are already imported in this file.)

- [ ] **Step 4: Run the new tests to verify they pass**

Run the same command as Step 2:

```bash
timeout 600 uv run pytest -q tests/modules/runs/application/services/test_milestone_preflight_service.py -k "stays_a_link or renamed_since or under_a_done_story or tree_as_the_board or done_mark_was_missed or nobody_edited or reads_the_board_as_it_is or row_is_not_done or put_back_to_todo or merged_story"
```

Expected: every selected test PASSES (16 items with the parametrizations).

- [ ] **Step 5: Update the docstring of `preflight`**

In the docstring of `preflight`, insert a new paragraph between the paragraph that ends
`...when another run's live lease claims one of the run's keys (a resume's own claims are never a conflict).` and the
paragraph that starts `A fresh run then refreshes git once,`:

```text
        For a resumed run without a story, the plan, the shape check and the outside-blocker check read the board
        with the run's rows: a card whose row is `done` and that was canceled or archived since stays a link of its
        story's stack, unless another `done` row of its story records the same base; a card whose row is `done` keeps
        that row's branch; a built card the board shows `in_progress` is finished; a story the board shows `done` with
        a subtask neither finished nor out of play is planned, its open subtasks included. A fresh run and a resumed
        story run read the board as it is. `milestone_card` is the milestone as the tree read gave it, for every run.
```

Keep the four-space-plus-four indentation of the existing docstring lines and the line length at most 140; leave a
blank line before and after the new paragraph. No other docstring text changes.

- [ ] **Step 6: Run the whole preflight file and the resume tests**

Run:

```bash
timeout 600 uv run pytest -q tests/modules/runs/application/services/test_milestone_preflight_service.py tests/modules/runs/application/services/test_resume_service.py tests/modules/runs/application/test_resume.py
```

Expected: all PASS. In particular
`test_a_resumed_milestone_run_is_refused_when_its_milestone_became_misshapen` stays green unedited. If any existing
test fails, stop and say so: do not edit it.

- [ ] **Step 7: Run lint, the architecture check and the size check**

Run:

```bash
uv run ruff check
uv run xarch check --strict
git diff -M --numstat
```

Expected: ruff and xarch clean; the numstat shows two files, about 20 lines in the service and about 230 in the test
file, under 300 in all. If `xarch` reports `no-duplicates` between two new tests, move the repeated statements into a
helper of the test file (as `a_dropped_built_card` does); if the total passes 300 lines, stop and say so.

- [ ] **Step 8: Run the full gate**

Run:

```bash
uv run pytest -q -n 4
```

Expected: PASS.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/runs/application/services/milestone_preflight_service.py tests/modules/runs/application/services/test_milestone_preflight_service.py
git commit -m "feat(runs): a resumed milestone run plans from what the run built"
```

Add the `Plan-Hash` trailer the run gives for this plan to the commit message, as the earlier card commits carry it.

---

## Self-review against the spec

1. **Spec coverage.**
   - 2.1 steps 1-5 (`recorded_work`, `built_tree`, census with `recorded.branches`, shape and blockers on the built
     tree, levels, tips and claims from that census, `tree.id`): Task 1, Step 3c and `_built` (3d).
   - Kept: `test_a_card_the_run_built_and_a_person_canceled_stays_a_link_on_resume` (canceled and archived).
   - Branch: `test_a_built_card_renamed_since_keeps_its_recorded_branch_on_resume` (bases and tips).
   - Reopened: `test_a_card_under_a_done_story_is_planned_whatever_the_storys_row_says` (none, pending, started, done).
   - Once: `test_a_built_card_whose_done_mark_was_missed_is_not_planned_again`.
   - Same: `test_a_run_whose_board_nobody_edited_plans_as_before`, plus every existing test unedited (Step 6).
   - 2.2 `milestone_card` is the raw tree read, ids unchanged: Step 3b and
     `test_the_milestone_card_is_the_tree_as_the_board_gave_it`.
   - 2.3 fresh run unchanged (`_built` answers `(tree, None)`), story run untouched
     (`test_a_resumed_story_run_reads_the_board_as_it_is`), no git, no write, no extra clock (every resume test goes
     through `accepted`), no extra board read (Step 3b reads `roots` and `tree` once each, as before).
   - 2.4 docstring: Step 5.
   - 3 error paths: refusal order unchanged (Step 3c note); the misshapen-resume test stays green (Step 6).
   - 4 out of scope: no `links_to_check`, no `reopened_stories`, no write, no listed file touched.
   - 5 tests: all seven named tests are in Step 1 with the boards and asserts of the table; helpers live in the test
     file only.
   - 6 global constraints: copied into Global Constraints; Step 7 checks size, ruff and xarch.
2. **Placeholder scan.** No TBD; every step carries its code or command. The only conditional is the Plan-Hash
   trailer, whose value the run's `docs_commit` step decides.
3. **Type consistency.** `_built(tree: CardNode, resumed: Run | None) -> tuple[CardNode, Mapping[str, str] | None]`
   matches `flatten_milestone(root, branches: Mapping[str, str] | None)`. Test helpers: `subtask_row` returns
   `SubtaskRun`, `story_row` takes `*subtasks: SubtaskRun` and returns `StoryRun`, `with_rows` takes `*stories:
   StoryRun`; `census_of` and `geometry` take `MilestonePreflight`. `a_dropped_built_card(status)` is used by the Kept
   test and the `milestone_card` test.
4. **Review Focus.** Five lines, each with its test in Task 1, Step 1.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 8be79d2c -->
