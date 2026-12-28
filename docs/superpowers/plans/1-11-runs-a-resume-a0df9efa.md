# 1.11 runs: a resume opens a story again before it records the plan

Card `a0df9efa`, parent milestone `580241cd`, plan key `live-board-2/story-reopen`. Plan task A7. Parent design spec:
`docs/superpowers/specs/2026-12-27-live-board-2-design.md` on branch `docs/live-board-2-spec` (cited below as
"parent", by section and line). Parent plan: `docs/superpowers/plans/2026-12-27-live-board-2.md` on the same branch
(cited as "plan"). Where this card differs from the plan or the parent, the card is right.

## 1. Goal

A story whose card is `done` on the board and that holds a card still to build is `in_progress` on the board when a
resumed milestone run has recorded its run row, before the run records its plan rows and before any lane runs. A
board that refuses the write is a warning in the run's report, not a failure. A fresh run and a resumed story run
write no story.

Why before the plan rows: after a kill between the two writes, the next plan, a resume and a fresh run all read the
same open story (parent D5 rule 3, lines 275-278).

## 2. Inherited constraints

- `R-REOPEN` (parent §2, line 98): a card added under a `done` story is run, whoever closed the story and whenever:
  the story is opened on the board when the plan that holds the card is accepted.
- D5 rule 3 (parent lines 275-278): the run writes `in_progress` on that story's card "when the plan is accepted, and
  before its rows are recorded".
- D5 consequence (parent line 288): the story write is made by the engine, under the lease.
- §6.2 preflight (parent line 481): "The preflight still writes nothing." The write must not move into
  `MilestonePreflightService` or `unlit/modules/runs/domain/preflight.py` logic; that file only gains a field.
- §6.2 upkeep (parent lines 489-490): `reopen_stories(story_ids, root) -> list[str]` writes `in_progress` through
  `WorkflowSteps.set_card_status` (which rolls the milestone up); a board refusal is a warning.
- §6.2 engine (parent lines 553-554): `recorded`, on a resume of a milestone run, calls `reopen_stories(
  reopened_stories(pre.milestone_card), pre.root)` before `record_plan`. The card corrects the signature:
  `reopened_stories(pre.milestone_card, pre.plan)` (it exists in
  `unlit/modules/runs/application/logic/built_tree.py:20` with two arguments).
- §6.3 (parent line 590): the story write is one of the writers a concurrent board re-read must tolerate; pending work
  does not read it.
- Plan "Global constraints" (plan lines 32-58): gates `uv run pytest -q -n 4`, `uv run ruff check`,
  `uv run xarch check --strict` green after the card; at most about 300 changed lines and ten files; no `#` comments in
  `unlit/` or `tests/`; docstrings state the contract only; tests run real code wired by `bootstrap/`, only edges
  faked, nothing added to `tests/fakes/`; no wall-clock wait; no existing assertion edited; no edit of
  `unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/domain/`, `live_board_service.py`,
  `board_preflight_service.py`, `board_milestone_service.py`, `board_run_service.py`; no new event kind, run status,
  command or exit code.

## 3. Behaviour

### 3.1 `RepositoryUpkeepService.reopen_stories`

File: `unlit/modules/runs/application/services/repository_upkeep_service.py`.

Signature: `reopen_stories(self, story_ids: Sequence[str], root: Path) -> list[str]`.

- For each id of `story_ids`, in the order given, it calls `WorkflowSteps.set_card_status(root, id, "in_progress")`
  once. The board writes the status and rolls it up the story's ancestors, so a `done` milestone over the story reads
  `in_progress` afterwards.
- A `CardStatusError` from one write becomes the warning `could not open story <id> again: <message>`, where
  `<message>` is `str(error)` (the board's message). The next id is still written.
- Any other exception (for example `ValueError` for a relative `root`) propagates unchanged; ids after it are not
  written.
- It answers the warnings in the order of `story_ids`, `[]` when there are none. An empty `story_ids` writes nothing
  and answers `[]`.
- Its docstring states this contract and only it.

### 3.2 `RecordedMilestoneRun.warnings`

File: `unlit/modules/runs/domain/preflight.py`.

- `RecordedMilestoneRun` gains a last field `warnings: tuple[str, ...] = ()`: what the recorded stage warned of, in
  order. Every existing construction stays valid (the field has a default).
- The class docstring names the field. Equality by value still holds.

### 3.3 `MilestoneEngineService.recorded`

File: `unlit/modules/runs/application/services/milestone_engine_service.py`.

- On a resume (`pre.resumed` set) of a run whose row names no story (`pre.run_record.config.story_id is None`): under
  the hold, after `record_run(pre.run_record)` and before `record_plan`, the engine calls
  `self._upkeep.reopen_stories(reopened_stories(pre.milestone_card, pre.plan), pre.root)`.
  - `pre.milestone_card` is the board's own tree as the preflight read it (card 1.6), so the ids are the stories that
    the board shows `done` and the plan shows `in_progress` (D5 rule 3), in board order.
  - The answer's warnings become `RecordedMilestoneRun.warnings`, as a tuple.
  - The refusals that today happen before this point (checkpoint mismatch, `RunIsLiveError`, `ClaimedError`, a run no
    longer resumable, a failed git refresh) still happen with no story written.
- On a fresh run and on a resumed story run, no story is written and `warnings` is `()`.
- A resume where no story is both `done` on the board and `in_progress` in the plan writes no story and yields
  `warnings == ()`.
- An exception from `reopen_stories` other than the warnings (anything not a `CardStatusError`) propagates from
  `recorded`'s entry, the hold is released, the run row stays recorded and no plan rows are written.
- The docstring of `recorded` says, in its resume paragraph, that the stories the board shows `done` and the plan
  shows `in_progress` are written `in_progress` between the run row and the plan, and that the yielded value carries
  the warnings of that write (empty on a fresh run and a story run).

### 3.4 `MilestoneEngineService.run`

- The report's `warnings` begins with `recorded.warnings`, in order, then the start flush's, the re-roll's, the lanes'
  in wave order, then the engine's comments', as today. This holds for every report shape (`done`, `escalated`,
  cancel, pause, Integrate escalation).
- The `run` docstring's sentence "Its `warnings` is one list: ..." begins with the recorded stage's.

## 4. Tests

Every test runs real code wired as `bootstrap/` wires it (`wired`, `a_board`, `a_story`, `added`, `marked`,
`playing`, `resumed`, `interrupted`, `killed_at_the_review`, `drive`, `events`, `written`, `stored`). Only edges are
faked. No test sleeps or reads the wall clock; stopping at a chosen point is done by entering `recorded(pre)` and
asserting inside its block, before `run` is called, or with the existing `Held`/`Steering` holds of
`tests/modules/runs/application/services/milestone_program.py`.

### 4.1 `tests/modules/runs/application/services/test_repository_upkeep_service.py` (service tier)

Service tier: `reopen_stories` is a service method over the real board port; the board and its roll-up are real.

1. `test_reopen_stories_writes_each_and_rolls_the_milestone_up`: a board with a milestone `M` `done` and two stories
   under it `done`, each with a `done` subtask (seed with `CardSeed(..., status="done")`; check how the real board
   rolls up before choosing the seeds). `reopen_stories([story 1, story 2], REPO)` answers `[]`; `w.statuses()` shows
   both stories `in_progress`, `M` `in_progress`, and the subtasks unchanged.
2. `test_a_refused_write_is_a_warning`: `reopen_stories([MISSING, story], REPO)` answers exactly
   `[f"could not open story {MISSING} again: no card, issue, or document with id {MISSING}"]`, and the real story
   still reads `in_progress` (the next id was written after the refusal).

### 4.2 `tests/modules/runs/application/services/test_milestone_engine_service.py` (service tier, engine wired)

Service tier: the engine is the unit under test; preflight, store, board and git are the real wired ones.

3. `test_a_resume_with_a_card_under_a_done_story_shows_the_story_in_progress_before_any_lane_runs`: start from a
   killed milestone run (for example `killed_at_the_review()`), then make a story `done` on the board with a card
   still to build under it (for example `marked(w, "B", "done")` with `b1` open, or a new card added with `added`
   under a story marked `done`). `pre = resumed(w)`. Inside `with w.engine().recorded(pre) as recorded:` and before
   any `run`: the story reads `in_progress` in `w.statuses()`, and `recorded.warnings == ()`. The order is pinned: at
   the moment of the board write, the run row is recorded and no `story_upsert` of this entry is yet written. Observe
   it with a spy that wraps the real `set_card_status` of the wired steps port (`w.app.ports.runs.steps`) through
   `monkeypatch`, records `(card_id, status, events-written-so-far kinds)` and then calls the real method, as
   `git_seen` does for git; assert the story's write sees `run_upsert` as the last event of this entry and no
   `story_upsert` after `before`.
4. `test_a_resume_with_no_such_story_writes_no_story`: `killed_at_the_review()` with no story `done`; take
   `w.statuses()` before; inside `recorded(pre)` the statuses are equal to those before, the spy of test 3 (or a
   statuses comparison alone) shows no `set_card_status` call for a story, and `recorded.warnings == ()`.
5. `test_a_fresh_run_and_a_story_resume_write_no_story`, parametrized:
   - `fresh`: a board with a story `done` on the board holding an open card; `of_m(w)`; entering `recorded` leaves the
     story `done`, `recorded.warnings == ()`.
   - `story resume`: `interrupted(w, story_id=w.ids["A"])` with a story `done` holding an open card; `resumed(w)`;
     entering `recorded` leaves the story statuses as they were and `recorded.warnings == ()`.
   If a seed makes the preflight refuse for an unrelated reason, choose the board so that it does not; the assertion
   is only "no story written".
6. `test_the_recorded_stages_warnings_come_first_in_the_report`: a run that produces another warning (for example
   `a_stale_story()` with its stale re-roll warning, or a refused start flush as in
   `test_a_start_flush_the_board_refuses_is_a_warning_and_the_run_goes_on`) is recorded through the real `recorded`,
   and `run` is given `dataclasses.replace(recorded, warnings=("could not open story X again: refused",))`; the
   report's `warnings[0]` is that text and the other warnings follow in their existing order. (Service tier: it pins
   the `run` contract of §3.4; producing a real board refusal between preflight and write would need a board that
   changes in the middle of `recorded`, which no edge allows.)

No existing test is edited. Existing resumes whose board has no `done` story with open work must still pass
unchanged; if one fails because the new write changes a status it asserts, stop and report it.

## 5. Out of scope

- Opening a story in a replan (card 4.11, plan §6.2 lines 561-562): `ReplanService` and the replan loop are not touched.
- Any change to the preflight's reading, `built_tree`, `reopened_stories` or the D11/D12 refusals (cards 1.6-1.10).
- New event kinds, run statuses, commands, exit codes; any edit of the files the milestone forbids (§2).
- A board comment or notice for the reopened story.

## 6. Stop conditions

- Stop, and say so, if the write would have to happen in the preflight: the preflight writes nothing.
- Stop if the change passes 300 changed lines (`git diff -M --numstat`), or if an existing test fails.

## 7. Size

Five files, all already present: `repository_upkeep_service.py` (~15), `milestone_engine_service.py` (~20 with
docstrings), `domain/preflight.py` (~3), `test_repository_upkeep_service.py` (~35), `test_milestone_engine_service.py`
(~130). About 210 lines.

---

# 1.11 runs: a resume opens a story again before it records the plan — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A resumed milestone run writes `in_progress` on each story the board shows `done` and the plan shows `in_progress`, right after it records its run row and before it records its plan rows; a board refusal is a warning that leads the run's report.

**Architecture:** `RepositoryUpkeepService.reopen_stories` does the board writes through `WorkflowSteps.set_card_status` and turns each `CardStatusError` into a warning. `MilestoneEngineService.recorded` calls it on a milestone resume between `record_run` and `record_plan` and carries the warnings out on a new `RecordedMilestoneRun.warnings` field; `MilestoneEngineService.run` puts those warnings first in the report. The preflight still writes nothing.

**Tech Stack:** Python 3.12+, pytest (+ xdist), the real wired program of `tests/modules/runs/application/wired.py`.

**Spec:** `docs/superpowers/specs/1-11-runs-a-resume-a0df9efa.md` (prepended above).

## Global Constraints

- Gates green after the card: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict` (line length 140).
- At most about 300 changed lines (`git diff -M --numstat`) and ten files; this plan changes five.
- No `#` comments in `unlit/` or `tests/` (tool directives like `# noqa` excepted).
- Docstrings state the contract only: no history, implementation or comparison with `am`.
- Tests run real code wired as `bootstrap/` wires it; only edges are faked; nothing added to `tests/fakes/`.
- No test sleeps or reads the wall clock.
- No existing test or assertion is edited.
- No edit of `unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/domain/`, `live_board_service.py`, `board_preflight_service.py`, `board_milestone_service.py`, `board_run_service.py`, `milestone_preflight_service.py`, `built_tree.py`.
- No new event kind, run status, command or exit code.
- Temporary files only through `tmp_path`/`tempfile` (the wired helpers already do this).
- Step limit for the executor's own checks: run only the named test files or tests, never the whole suite or whole folders; the verify step runs the gates.

## Review Focus

1. A story write that raises something other than `CardStatusError` (the board lock, a bug): `recorded` must raise on entry, release the hold, keep the run row and write no plan rows. Pinned by Task 2's `test_a_story_write_that_raises_propagates_with_the_run_row_kept_and_no_plan_rows`.
2. A resumed **story** run whose plan holds a `done` blocker story: no story may be written, whatever the plan says. Pinned by Task 2's `test_a_fresh_run_and_a_story_resume_write_no_story[story resume]`.
3. A refused write for the first story must not stop the write of the second. Pinned by Task 1's `test_a_refused_write_is_a_warning`.
4. A `done` milestone above the reopened story must read `in_progress` afterwards (roll-up), or the next plan reads a closed milestone. Pinned by Task 1's `test_reopen_stories_writes_each_and_rolls_the_milestone_up`.
5. The order of warnings in every report shape: the recorded stage's come first. `run` prepends them once at the top, so every shape inherits them; pinned for the `done` shape by Task 2's `test_the_recorded_stages_warnings_come_first_in_the_report`.

---

## File Structure

- Modify `unlit/modules/runs/application/services/repository_upkeep_service.py`: add `reopen_stories`.
- Modify `unlit/modules/runs/domain/preflight.py`: `RecordedMilestoneRun` gains `warnings: tuple[str, ...] = ()`.
- Modify `unlit/modules/runs/application/services/milestone_engine_service.py`: `recorded` writes the stories; `run` starts its warnings with `recorded.warnings`; both docstrings.
- Modify `tests/modules/runs/application/services/test_repository_upkeep_service.py`: two tests.
- Modify `tests/modules/runs/application/services/test_milestone_engine_service.py`: one helper, five tests (one parametrized).

---

### Task 1: `RepositoryUpkeepService.reopen_stories`

**Files:**
- Modify: `unlit/modules/runs/application/services/repository_upkeep_service.py` (append a method after `reroll_stale_stories`, the end of the file)
- Test: `tests/modules/runs/application/services/test_repository_upkeep_service.py` (append at the end)

**Interfaces:**
- Consumes: `WorkflowSteps.set_card_status(repo: Path, card_id: str, status: str) -> None` (raises `CardStatusError` on a board failure, `ValueError` for a relative `repo`); it writes the status and rolls it up the card's ancestors.
- Produces: `RepositoryUpkeepService.reopen_stories(self, story_ids: Sequence[str], root: Path) -> list[str]`, used by Task 2.

Background for the executor: the board's roll-up (`unlit/modules/workflow/application/services/rollup.py`) writes the given status on the card itself as given (it does not recompute the card from its children), then rewrites each ancestor whose rolled-up status differs. So writing `in_progress` on a story whose subtasks are all `done` leaves the story `in_progress`, and its `done` milestone rolls up to `in_progress`. `w.statuses()` reads stored statuses (a stored `todo` may read `blocked`; no seed here is `todo`).

- [ ] **Step 1: Write the failing tests**

Append to `tests/modules/runs/application/services/test_repository_upkeep_service.py`:

```python
REOPEN_BOARD = [
    CardSeed("M", status="done"),
    CardSeed("S1", parent="M", status="done"),
    CardSeed("s11", parent="S1", status="done"),
    CardSeed("S2", parent="M", status="done"),
    CardSeed("s21", parent="S2", status="done"),
]


def test_reopen_stories_writes_each_and_rolls_the_milestone_up():
    w = wired(cards=REOPEN_BOARD)
    before = w.statuses()

    warnings = an_upkeep(w).reopen_stories([w.ids["S1"], w.ids["S2"]], REPO)

    assert (before, warnings, w.statuses()) == (
        {"M": "done", "S1": "done", "s11": "done", "S2": "done", "s21": "done"},
        [],
        {"M": "in_progress", "S1": "in_progress", "s11": "done", "S2": "in_progress", "s21": "done"},
    )


def test_a_refused_write_is_a_warning():
    w = wired(cards=REOPEN_BOARD)

    warnings = an_upkeep(w).reopen_stories([MISSING, w.ids["S1"]], REPO)

    statuses = w.statuses()
    assert (warnings, statuses["S1"], statuses["M"], statuses["S2"]) == (
        [f"could not open story {MISSING} again: no card, issue, or document with id {MISSING}"],
        "in_progress",
        "in_progress",
        "done",
    )
```

(`CardSeed`, `wired`, `REPO`, `MISSING` and `an_upkeep` are already defined or imported at the top of this file.)

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_repository_upkeep_service.py -k "reopen_stories or refused_write"`
Expected: 2 FAILED with `AttributeError: 'RepositoryUpkeepService' object has no attribute 'reopen_stories'`.

If `before` in the first test is not all `done` (the board's `add` rolled a parent back), the seeds are wrong, not the code: stop and report the statuses the board showed.

- [ ] **Step 3: Write the implementation**

Append this method to `RepositoryUpkeepService` in `unlit/modules/runs/application/services/repository_upkeep_service.py`, after `reroll_stale_stories` (all imports it needs, `Sequence`, `Path`, `CardStatusError`, are already at the top of the file):

```python
    def reopen_stories(self, story_ids: Sequence[str], root: Path) -> list[str]:
        """Write `in_progress` on each story of `story_ids`, once each and in order, rolling it up the story's ancestors.

        A board failure on one story (`CardStatusError`) becomes the warning `could not open story <id> again:
        <message>`, `<message>` the board's, and the next story is still written; any other exception (`ValueError` for
        a relative `root` among them) propagates unchanged and the stories after it are not written. Answers the
        warnings in the order of `story_ids`, `[]` when none; an empty `story_ids` writes nothing.
        """
        warnings: list[str] = []
        for story_id in story_ids:
            try:
                self._steps.set_card_status(root, story_id, "in_progress")
            except CardStatusError as error:
                warnings.append(f"could not open story {story_id} again: {error}")
        return warnings
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_repository_upkeep_service.py`
Expected: all PASS (the existing six and the two new).

Then: `uv run ruff check unlit/modules/runs/application/services/repository_upkeep_service.py tests/modules/runs/application/services/test_repository_upkeep_service.py`
Expected: `All checks passed!`

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/services/repository_upkeep_service.py tests/modules/runs/application/services/test_repository_upkeep_service.py
git commit -m "feat(runs): the upkeep opens stories again, a board refusal a warning"
```

(Card branches need the `Plan-Hash` trailer the run gives; keep it if the harness adds it.)

---

### Task 2: the engine opens the stories between the run row and the plan

**Files:**
- Modify: `unlit/modules/runs/domain/preflight.py:39-54` (`RecordedMilestoneRun`)
- Modify: `unlit/modules/runs/application/services/milestone_engine_service.py` (imports; `recorded` docstring and body; `run` docstring and first lines)
- Test: `tests/modules/runs/application/services/test_milestone_engine_service.py` (two imports; helper and tests appended at the end of the file)

**Interfaces:**
- Consumes: `RepositoryUpkeepService.reopen_stories(story_ids: Sequence[str], root: Path) -> list[str]` (Task 1); `reopened_stories(root: CardNode, plan: Census) -> list[str]` from `unlit/modules/runs/application/logic/built_tree.py` (exists, unchanged).
- Produces: `RecordedMilestoneRun.warnings: tuple[str, ...] = ()`; `MilestoneEngineService.run`'s report `warnings` begins with `recorded.warnings`.

Background for the executor:
- `recorded` today, under the hold: on a resume it reads the displaced lease, re-checks the run, refreshes git; then `record_run(pre.run_record)`, `record_plan(...)`, and on a resume `reopen_rows`. The story write goes between `record_run` and `record_plan`, only when `pre.resumed is not None and pre.run_record.config.story_id is None`.
- In the store, a resume writes the events `lease_acquired`, `run_upsert`, then `story_upsert`/`subtask_upsert` of the plan (see `test_a_resume_reads_checkpoints_then_holds_then_refreshes_then_records_and_reopens`). So at the moment of the story write, the events since the entry are exactly `["lease_acquired", "run_upsert"]`. Releasing the lease writes no event.
- `killed_at_the_review()` (in the test file) gives a board of `A` (`a1`, `a2`) and `B` (`b1`, blocked by `A`) whose run of `M` died in the review of `a1`; `resumed(w)` is the preflight of its resume. `marked(w, "B", "done")` (from `tests/modules/runs/application/wired.py`) sets `B` `done` through the board's own `update`, leaving `b1` open, so the preflight's built tree plans `B` `in_progress` and `reopened_stories` names `B`.
- The steps port the engine writes through is `w.app.ports.runs.steps` (the same object `w.engine()` hands `RepositoryUpkeepService`); `monkeypatch.setattr` on that instance replaces its `set_card_status` for the engine too, as `git_seen` does for `w.fakes.git.run`.

- [ ] **Step 1: Add the test imports**

In `tests/modules/runs/application/services/test_milestone_engine_service.py`:

Add after `from functools import partial` (line 10):

```python
from pathlib import Path
```

Change the `tests.modules.runs.application.wired` import block (lines 67-75) to add `marked`:

```python
from tests.modules.runs.application.wired import (
    TASK_PHASES,
    Wired,
    WorkflowDigests,
    a_lease_row,
    events,
    git,
    marked,
    saved,
)
```

- [ ] **Step 2: Write the failing tests**

Append at the end of `tests/modules/runs/application/services/test_milestone_engine_service.py`:

```python
REOPEN_REFUSED = "could not open story X again: refused"


def statuses_written(w: Wired, monkeypatch: pytest.MonkeyPatch, before: int) -> list[tuple[str, str, list[str]]]:
    """Each status the program writes on a card through its workflow steps from now on: the card, the status, and the
    kinds of the events written after the first `before` when the write starts."""
    seen: list[tuple[str, str, list[str]]] = []
    steps = w.app.ports.runs.steps
    real = steps.set_card_status

    def set_card_status(repo: Path, card_id: str, status: str) -> None:
        seen.append((card_id, status, [kind for _run, kind in events(w)[before:]]))
        real(repo, card_id, status)

    monkeypatch.setattr(steps, "set_card_status", set_card_status)
    return seen


def test_a_resume_with_a_card_under_a_done_story_shows_the_story_in_progress_before_any_lane_runs(monkeypatch):
    w = killed_at_the_review()
    marked(w, "B", "done")
    pre = resumed(w)
    before = len(events(w))
    seen = statuses_written(w, monkeypatch, before)

    with w.engine().recorded(pre) as recorded:
        status, warnings = w.statuses()["B"], recorded.warnings

    assert seen == [(w.ids["B"], "in_progress", ["lease_acquired", "run_upsert"])]
    assert (status, warnings) == ("in_progress", ())


def test_a_resume_with_no_such_story_writes_no_story(monkeypatch):
    w = killed_at_the_review()
    pre = resumed(w)
    before = w.statuses()
    seen = statuses_written(w, monkeypatch, len(events(w)))

    with w.engine().recorded(pre) as recorded:
        during, warnings = w.statuses(), recorded.warnings

    assert (during, seen, warnings) == (before, [], ())


def a_fresh_run_over_a_done_story(w: Wired) -> MilestonePreflight:
    return of_m(w)


def a_story_resume_over_a_done_story(w: Wired) -> MilestonePreflight:
    interrupted(w, story_id=w.ids["A"])
    return resumed(w)


@pytest.mark.parametrize("preflight", [
    pytest.param(a_fresh_run_over_a_done_story, id="fresh"),
    pytest.param(a_story_resume_over_a_done_story, id="story resume"),
])
def test_a_fresh_run_and_a_story_resume_write_no_story(preflight, monkeypatch):
    w = two_stories()
    marked(w, "B", "done")
    pre = preflight(w)
    before = w.statuses()
    seen = statuses_written(w, monkeypatch, len(events(w)))

    with w.engine().recorded(pre) as recorded:
        during, warnings = w.statuses(), recorded.warnings

    assert (during["B"], during, seen, warnings) == ("done", before, [], ())


def test_a_story_write_that_raises_propagates_with_the_run_row_kept_and_no_plan_rows(monkeypatch):
    w = killed_at_the_review()
    marked(w, "B", "done")
    pre = resumed(w)
    before = len(events(w))

    def broken(repo: Path, card_id: str, status: str) -> None:
        raise RuntimeError("the board went away")

    monkeypatch.setattr(w.app.ports.runs.steps, "set_card_status", broken)

    with pytest.raises(RuntimeError, match="the board went away"), w.engine().recorded(pre):
        pytest.fail("the recorded stage was entered")

    assert ([kind for _run, kind in events(w)[before:]], stored(w).status, lease_rows(w)) == (
        ["lease_acquired", "run_upsert"], "started", [],
    )


def test_the_recorded_stages_warnings_come_first_in_the_report():
    w = a_stale_story()
    pre = of_a(w)
    anchor = w.ids["a2"]
    with contextlib.chdir(REPO):
        deleted = CliRunner().invoke(w.app.cli, ["delete", anchor], obj=w.app)
    assert deleted.exit_code == 0, deleted.output
    engine = w.engine()

    async def whole() -> dict[str, Any]:
        with engine.recorded(pre) as recorded:
            return await engine.run(pre, replace(recorded, warnings=(REOPEN_REFUSED,)), commands=["true"])

    report = asyncio.run(whole())

    assert (report["done"], report["warnings"]) == (
        True,
        [
            REOPEN_REFUSED,
            f"could not re-roll stale story {w.ids['A']} through subtask {anchor}: "
            f"no card, issue, or document with id {anchor}",
        ],
    )
```

Notes on these tests:
- Test `..._before_any_lane_runs` asserts inside the `recorded` block, before `run` is called, so no lane has run. `seen` pins the order: the run row (`run_upsert`) is written and no `story_upsert` yet.
- In `test_a_fresh_run_and_a_story_resume_write_no_story`, the fresh preflight is taken after `B` is marked `done`, so `of_m` plans from a board where `B` is `done` with `b1` open; the story resume runs story `A` only.
- `test_the_recorded_stages_warnings_come_first_in_the_report` takes the preflight before it deletes the anchor `a2`, exactly as `test_a_stale_story_is_rerolled_and_its_warning_reported` does, so the re-roll is refused with the warning shown.
- All helpers used (`killed_at_the_review`, `resumed`, `interrupted`, `of_m`, `of_a`, `two_stories`, `a_stale_story`, `stored`, `lease_rows`, `events`, `replace`, `contextlib`, `CliRunner`, `REPO`, `MilestonePreflight`, `Any`, `asyncio`) are already defined or imported in this file.

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k "done_story or no_such_story or write_no_story or story_write_that_raises or recorded_stages_warnings"`
Expected:
- `test_a_resume_with_a_card_under_a_done_story_...` FAILS: `seen == []` and `B` still `done`, or `AttributeError: 'RecordedMilestoneRun' object has no attribute 'warnings'`.
- `test_a_resume_with_no_such_story_writes_no_story` and both `test_a_fresh_run_and_a_story_resume_write_no_story` cases FAIL with `AttributeError: ... no attribute 'warnings'`.
- `test_a_story_write_that_raises_...` FAILS: `pytest.fail("the recorded stage was entered")` (nothing writes a story yet).
- `test_the_recorded_stages_warnings_come_first_in_the_report` FAILS with `TypeError: ... unexpected keyword argument 'warnings'` from `replace`.

If the preflight itself raises (for example a `CardShapeError`) in the tests that use `killed_at_the_review()` plus `marked(w, "B", "done")`, the seed is wrong, not the code. Replace the first three lines of those two tests with this seed, which resumes a run of `two_stories()` with no rows (its built tree also plans `B` `in_progress`):

```python
    w = two_stories()
    interrupted(w)
    marked(w, "B", "done")
```

and keep the rest of each test unchanged.

- [ ] **Step 4: Add the field to `RecordedMilestoneRun`**

In `unlit/modules/runs/domain/preflight.py`, replace the `RecordedMilestoneRun` class (lines 39-54) with:

```python
@dataclass(frozen=True)
class RecordedMilestoneRun:
    """A milestone run past its recorded stage: its lease held, its run row and its plan rows written.

    `run_id` is the run, `token` the lease token its hold yielded, `rows` the plan rows recorded, keyed by story id and,
    within a story, by subtask id. `checkpoints` are what a resume continues, keyed by card id, and `None` on a fresh
    run. `took_over` is the lease of this run that the hold displaced on a resume, `None` when it displaced none and
    always on a fresh run. `repair_from` is the checkpoint a resume continues the repair walk of the integrated
    branch's check from, `None` when there is none to continue and always on a fresh run. `warnings` is what the
    recorded stage warned of, in order, empty when it warned of nothing. Equal by value.
    """

    run_id: str
    token: str
    rows: dict[str, tuple[StoryRun, dict[str, SubtaskRun]]]
    checkpoints: dict[str, RunCheckpoint] | None
    took_over: LeaseHolder | None = None
    repair_from: RunCheckpoint | None = None
    warnings: tuple[str, ...] = ()
```

- [ ] **Step 5: Write the story in `recorded`**

In `unlit/modules/runs/application/services/milestone_engine_service.py`:

Add the import, in alphabetical order after the `bases_payload` import line:

```python
from unlit.modules.runs.application.logic.built_tree import reopened_stories
```

Replace the second paragraph of the `recorded` docstring (from `Under the hold, on a resume:` to `the recorded rows stay.`) with:

```python
        Under the hold, on a resume: the lease the hold displaced is read, the run is read again and one that no longer
        resumes (`resumable_run`, a run canceled or finished meanwhile) is refused with nothing refreshed or written (a
        run the records no longer answer is not), git is refreshed (a failed refresh
        propagates with nothing recorded), `pre.run_record` is recorded; on a milestone run the stories the board shows
        `done` and the plan shows `in_progress` (`reopened_stories` of `pre.milestone_card` and `pre.plan`) are then
        written `in_progress` on the board, in board order, rolled up their ancestors, a board refusal one warning each
        (`RepositoryUpkeepService.reopen_stories`); then the plan is recorded, every orphan attempt of the
        resumed run is recorded `harness_error` and every open row of it `started` again. On a fresh run git is not
        refreshed and no story is written: `pre.run_record` is recorded, then every planned story and its remaining
        subtasks `pending`; a resumed story run writes no story either. The yielded value carries the lease token, the
        plan rows, the checkpoints read (`None` on a fresh run), the displaced lease (`None` on a fresh run, or when the
        lease was free), the repair walk's resume point and the warnings of the story write (empty on a fresh run and a
        story run). On every exit, an exception or a `BaseException` raised in the block or by the story write included,
        the hold is released and the exception propagates unchanged; the recorded rows stay.
```

Replace these lines of the `recorded` body:

```python
            self._records.record_run(pre.run_record)
            rows = self._plans.record_plan(pre.levels, root=pre.root, branch_prefix=pre.branch_prefix)
            if resumed is not None:
                self._resume.reopen_rows(resumed, reopened)
            yield RecordedMilestoneRun(
                run_id=pre.run_id, token=token, rows=rows, checkpoints=checkpoints, took_over=took_over,
                repair_from=repair_from,
            )
```

with:

```python
            self._records.record_run(pre.run_record)
            warnings: list[str] = []
            if resumed is not None and pre.run_record.config.story_id is None:
                warnings = self._upkeep.reopen_stories(reopened_stories(pre.milestone_card, pre.plan), pre.root)
            rows = self._plans.record_plan(pre.levels, root=pre.root, branch_prefix=pre.branch_prefix)
            if resumed is not None:
                self._resume.reopen_rows(resumed, reopened)
            yield RecordedMilestoneRun(
                run_id=pre.run_id, token=token, rows=rows, checkpoints=checkpoints, took_over=took_over,
                repair_from=repair_from, warnings=tuple(warnings),
            )
```

- [ ] **Step 6: Put the recorded stage's warnings first in `run`**

In the `run` docstring, replace:

```python
        lease; both precede `bases`, and the run-end comment is composed after them. Its `warnings` is one list: the
        start flush's, the re-roll's, the lanes' in wave order, then the engine's comments'. An exception of the
```

with:

```python
        lease; both precede `bases`, and the run-end comment is composed after them. Its `warnings` is one list: the
        recorded stage's (`recorded.warnings`), the start flush's, the re-roll's, the lanes' in wave order, then the
        engine's comments'. An exception of the
```

In the `run` body, replace:

```python
        warnings = await _to_completion(partial(self._comments.flush, pre.root, card_ids=cards))
```

with:

```python
        warnings = list(recorded.warnings)
        warnings.extend(await _to_completion(partial(self._comments.flush, pre.root, card_ids=cards)))
```

- [ ] **Step 7: Run the new tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k "done_story or no_such_story or write_no_story or story_write_that_raises or recorded_stages_warnings"`
Expected: 6 PASS.

- [ ] **Step 8: Run the two touched test files whole (no existing test may change)**

Run: `timeout 600 uv run pytest -q -n 4 tests/modules/runs/application/services/test_milestone_engine_service.py tests/modules/runs/application/services/test_repository_upkeep_service.py`
Expected: all PASS. If an existing resume test fails because the new write changed a status it asserts, stop and report it (spec §4, §6); do not edit that test.

Then: `uv run ruff check unlit/modules/runs tests/modules/runs/application/services` and `uv run xarch check --strict`
Expected: both clean. Then `git diff -M --numstat` and check the total stays under 300 changed lines.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/runs/domain/preflight.py unlit/modules/runs/application/services/milestone_engine_service.py tests/modules/runs/application/services/test_milestone_engine_service.py
git commit -m "feat(runs): a resumed milestone run opens its done stories again before it records the plan"
```

---

## Self-Review

1. **Spec coverage.**
   - §3.1 `reopen_stories` (order, one write each, `CardStatusError` → warning with the board's message, other exceptions propagate, `[]` when none, contract docstring): Task 1 Step 3; tests 1 and 2 (§4.1) in Task 1 Step 1.
   - §3.2 `RecordedMilestoneRun.warnings` last field with default, docstring names it: Task 2 Step 4.
   - §3.3 `recorded`: write only on a resume with no story id, after `record_run`, before `record_plan`, with `reopened_stories(pre.milestone_card, pre.plan)`; warnings as a tuple; earlier refusals unchanged (the write sits after them); fresh and story runs write nothing; other exceptions propagate with the run row kept and no plan rows; docstring: Task 2 Step 5; tests 3, 4, 5 and the Review Focus test in Task 2 Step 2.
   - §3.4 `run`: warnings start with `recorded.warnings` for every report shape (prepended before the flush, so every shape built from `warnings` inherits it); docstring sentence: Task 2 Step 6; test 6.
   - §4 "No existing test is edited": Task 2 Step 8 runs both files whole and stops on a failure.
   - §5/§6: nothing in the preflight, `built_tree` or replan changes; the size check is in Step 8.
2. **Placeholder scan.** No TBD/TODO; every code step shows the code; the seed fallback in Task 2 Step 3 is given as code.
3. **Type consistency.** `reopen_stories(self, story_ids: Sequence[str], root: Path) -> list[str]` in Task 1 and its call in Task 2 match; `warnings: tuple[str, ...]` set with `tuple(warnings)`; `reopened_stories(root: CardNode, plan: Census)` called with `pre.milestone_card, pre.plan`; `statuses_written` returns `list[tuple[str, str, list[str]]]` as used.
4. **Review Focus.** Five lines; 1 to 4 each have a named test in their owning task; 5 is pinned for the `done` shape, and the code places the prepend before any shape branches, so the other shapes share the same list.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 8e2e5315 -->
