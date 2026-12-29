# 4.16b runs: the run-end comment counts every card once — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The run-end comment's `total` is the number of distinct subtasks of the last plan and of the completed cards, so `done: <n> of <total>` never reads a total smaller than the cards it reports done; three whole-run tests prove what card 4.16 already writes.

**Architecture:** A new pure rule `run_total(stories, completed)` in `unlit/modules/runs/application/logic/run_total.py` counts the union of the plan's subtask ids and the completed ids. `MilestoneEngineService.run` computes `total` with it instead of `sum(len(story.subtasks) ...)`; every `_run_end` call already takes that one `total`. No stored field, event or status changes.

**Tech Stack:** Python 3, pytest, asyncio, SQLite run store; `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/4-16b-runs-the-run-end-f54c602d.md` (reproduced in full below; executors read both).

---

## The spec (verbatim)

# 4.16b runs: the run-end comment counts every card once

Card `f54c602d`, story `dc39f145`. Second half of plan card 4.14 (the plan's 4.13 numbering aside: this card's text
is right where it differs). Card 4.16 (`c82dd64c`, landed as `da510b4d` and `b021ac17`) already has `left_started`
and the story rows written at every end; this card adds `run_total`, switches the run-end `total` to it, and adds the
three whole-run tests 4.16 left.

## Inherited constraints

- `R-REPORT` (design, table line 226 of `docs/superpowers/specs/2026-12-28-live-board-3-design.md` on the branch
  `docs/live-board-3-spec`): a run that planned again reports every completed card once; **its total counts them**;
  when it ends, no row of a story of the board is left `started`.
- `R-SAME` (design line 228): no event kind, run status, command, exit code or stored field changes. A run whose board
  did not change writes the rows and events it writes today, with two exceptions; the second is "a story a kill left
  `started` though every card of it was built is written `done` at the end of the resume".
- D13 (design lines 423-430): at every end of a run with `replans`, each story row the store still shows `started` is
  written `done` or `stopped`; `integrate` and `bases` are left as they are (`bases` stays `started`); a run whose board
  did not change and that no kill interrupted writes nothing more than today.
- 6.1 (design lines 502-503): `L/run_total.py`: `run_total(stories, completed) -> int`, the distinct subtasks of the
  last plan and of `completed`.
- Plan card 4.14 (plan `docs/superpowers/plans/2026-12-28-live-board-3.md`, section "Card 4.14"): the `run_total`
  bullet, the "total at every end" bullet, the `test_run_total.py` cases and the three engine tests named below; its
  stop condition: an existing test that asserts the exact rows of a run sees a new one, other than for a story a kill
  left `started`.
- `CLAUDE.md` and the card's rules: no `#` comments in `unlit/` or `tests/`; docstrings state the contract only; tests
  run real code wired as `bootstrap/` wires it, faking only edges; nothing added to `tests/fakes/`; no sleeps or
  wall-clock assertions; no existing assertion edited; temporary files only through `tmp_path`/`tempfile`.

## Behavior

### B1. `run_total`

New module `unlit/modules/runs/application/logic/run_total.py` (run `uv run xarch where` on the path first), beside
`left_started.py` and in its style: one pure public function.

```
run_total(stories: Sequence[StoryPlan], completed: Iterable[str]) -> int
```

- Returns the number of distinct ids in the union of: the `id` of every `SubtaskPlan` in the `subtasks` of every
  story of `stories` (whatever the subtask's or story's status, `canceled` included), and every id of `completed`.
- An id that appears both in a story and in `completed`, or twice in `completed`, or under two stories, counts once.
- Empty inputs give `0`. Nothing given is changed; nothing is raised. `completed` may be any iterable, a generator
  included, and is read once.
- Its docstring states that contract and nothing else.

### B2. The run-end comment's `total`

In `MilestoneEngineService.run` (`unlit/modules/runs/application/services/milestone_engine_service.py`, today line
299), `total` becomes `run_total(pre.plan.stories, completed)`, where `pre` is the preflight that
`controlled_async(...)` hands back (the last plan) and `completed` is the list built from the outcomes just above it.
It replaces `sum(len(story.subtasks) for story in pre.plan.stories)`.

- It applies at every end: cancel, lane escalation (with or without `control: pause`), pause, refused board, story
  run, Integrate escalation, done. Every `_run_end` call receives this same value.
- Observable effect: the run-end comment's count line `done: <n> of <total>` (`compose_run_end`, `comments.py:311-312`)
  never reads a `total` smaller than the cards it reports done. For a run whose completed cards are all in the last
  plan the value equals today's sum, so every existing `total=` assertion (engine test lines 445, 499, 694, 976, 993,
  1129) stays as is.
- Nothing stored changes: `total` is only in the comment's payload, as today.
- The docstring of `run` gains one clause stating that the run-end comment's total is the number of distinct
  subtasks of the last plan and of the completed cards. No other docstring's contract changes.

### B3. What 4.16 already writes, proved by whole runs

No code change. Two engine tests prove D13 and the second exception of `R-SAME` over whole runs:

- A resume of a milestone run with `replans`, where a kill left a story's row `started` while every subtask row of
  that story is `done` (and the board shows those subtasks done), ends `done`, and that story's row then reads
  `done`; the store never shows it `stopped` (no `story_upsert` event of that story with status `stopped`).
- A milestone run with `replans` whose board has a story on a merged base (a story blocked by two stories, so a
  `bases` row is written) and whose board does not change during the run writes exactly the story rows that the same
  board driven with no `replans` writes, and its `bases` row still reads `started` at the end.

## Error paths

- `run_total` has none: any sequence of `StoryPlan` and any iterable of strings give an `int`.
- The engine's error paths are unchanged: an exception of the supervisor, a lane, a replan, Integrate, a record or a
  flush propagates as today, with no run-end comment, so `run_total` is never reached on those paths.

## Tests

### `tests/modules/runs/application/logic/test_run_total.py` (new) — unit tier

Why unit: `run_total` is a pure rule over domain values; its cases are exhaustive in a table, with no I/O to wire.
Mirror `test_left_started.py`: one parametrized test with ids, builders `a_story_plan` and `a_subtask_plan` of
`tests/modules/runs/builders.py`.

- `the_plan_alone`: two stories of two and one subtasks, `completed` empty → `3`.
- `a_completed_card_of_a_story_that_left`: one story with subtask `t1`; `completed` holds `t1` and `u1` (a card of a
  story the plan no longer holds) → `2`.
- `a_kept_canceled_card_counts_once`: a story whose subtasks are `t1` (`done`) and `t2` (`canceled`); `completed`
  holds `t1` and `t2` → `2`.

The planner may add rows (empty inputs → `0`; a duplicate id within `completed`), but these three ids are required.

### `tests/modules/runs/application/services/test_milestone_engine_service.py` — service tier (whole run)

Why service tier: each claim is about what a whole run writes to the real store and posts on the real board, wired as
`bootstrap/` wires it, with only the agent, the clock and the waits faked; `git` is real in the sandbox. Append after
`test_no_story_is_left_started_in_a_run_that_ended` (line 2355). Use the helpers of `milestone_program.py` and
`wired.py`: `a_board`, `a_story`, `playing`, `finished`, `marked`, `drive`, `of_m`, `resumed`, `stored`, `written`,
`run_rows`, `launched`, `ended`, `tokens`, `w.posts()`, `w.replans(...)`, `raising(Killed())`.

1. `test_a_resume_of_a_run_killed_after_a_storys_last_card_ends_with_that_story_done`
   - Arrange in the style of `killed_at_the_review` (line 999): a board of `A` and of `B` blocked by `A`; a first
     drive of `M` killed by `raising(Killed())` in a phase of `B`'s card, so `A`'s cards were built. Then seed, under
     `records.hold(run.id, ())`: the run row `escalated`, `A`'s story row `started`, every subtask row of `A` `done`
     (each with its recorded branch, as the store already has it). The agents pass from then on (`playing(w)`).
   - Act: `drive(w, resumed(w), replans=w.replans())`.
   - Assert: the run's last run row is `done`; `A`'s story row in `stored(w)` reads `done`; no `story_upsert` event
     for `A` after the seeding has status `stopped`; `A`'s cards were not launched again (count with `phases(w)`
     against the phases before the resume).
   - Expected on the base commit: passes (proves 4.16). If it fails, stop and report: 4.16 does not do what D13 says.
2. `test_the_run_end_total_counts_a_story_that_was_canceled_after_its_cards_were_built`
   - Arrange: a board where story `X`'s cards are built first and story `X` is then marked `canceled` from inside a
     phase of a later card of another story, with `w.replans()` given, so the last plan no longer holds `X`'s cards
     while the run completed them. Recommended: `a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))`
     with `playing(w, calls={("b1", "implement"): lambda: marked(w, "A", "canceled")})`. If a canceled blocker makes
     that board refuse or not run `b1`, use two unblocked stories in two lanes instead, ordered with `Held` or an
     event set by the other lane's phase, waited for at most `HANG_GUARD`, asserting that it was set.
   - Assert: the report's `completed` holds the canceled story's built cards and the other story's; the last post on
     `M` equals `ended(w, report, total=<the number of distinct completed and planned cards>)` (`2` for the
     recommended board); that total is larger than the sum over the last plan, so the test fails on the base commit
     (it reads `done: 2 of 1` there).
3. `test_a_run_on_a_merged_base_whose_board_did_not_change_writes_no_new_row`
   - Arrange: `two_stories_and_their_dependent()` (`C` blocked by `A` and `B`, so `C` runs on a merged base and a
     `bases` row is written), twice: one board driven with `w.replans()`, one identical board driven with no
     `replans`; neither board changes during its run.
   - Assert: the `(title, status)` of every `story_upsert` event of the run (ids mapped to titles through `w.ids`;
     `bases` and `integrate` kept by their ids) is the same list for both runs; the run with `replans` ends `done` and
     its `bases` row reads `started` in `stored(w)`.
   - Expected on the base commit: passes (proves 4.16 writes nothing more). If the two lists differ on the base commit
     for a reason other than this card, stop and report it (the plan's stop condition).

### Existing tests

All existing tests pass unchanged; no existing assertion is edited. In particular the `total=` assertions at lines
445, 499, 694, 976, 993 and 1129 and `test_no_story_is_left_started_in_a_run_that_ended` stay green.

## Out of scope

- `left_started`, `_ended` and the story rows written at every end: card 4.16 (done).
- Any change to which cards `completed` holds, to `carried_outcomes`, `carried_levels` or the report's keys.
- `compose_run_end` and the wording of the count line (`comments.py`).
- Card 4.15/4.17 and later ("every milestone run follows its board", D14 judged stories): sibling cards.
- The files the card forbids: `runs/domain/models.py`, `runstore/domain/`, and in `runs/application/`
  `recorded_work.py`, `built_tree.py`, `built_work.py`, `stack_links.py`, `left_out.py`, `left_out_service.py`,
  `integration_service.py`, `live_board_service.py`, `board_preflight_service.py`, `board_milestone_service.py`,
  `board_run_service.py`, `milestone_preflight_service.py`; `architecture/`, `tests/architecture/`, `ruff.toml`,
  `tests/recordings/`, `tests/fakes/`, `pyproject.toml`, `uv.lock`.
- No new stored field, table, event kind, run status, command, option or exit code.

## Hand-off to the planner

- Two tasks: (1) `run_total` and its unit test; (2) the engine switch, the `run` docstring clause and the three
  engine tests. Task 2 consumes `run_total(stories: Sequence[StoryPlan], completed: Iterable[str]) -> int` from
  `unlit.modules.runs.application.logic.run_total`.
- Step commands only (never the whole suite or a folder):
  `uv run pytest -q tests/modules/runs/application/logic/test_run_total.py tests/modules/runs/application/services/test_milestone_engine_service.py`,
  `uv run ruff check`, `uv run xarch check --strict`.
- Size: about 190 lines; stop and say where it would split above 400 (`git diff -M --numstat`, specs and plans not
  counted); name the count between 300 and 400.
- `xarch` guards to watch: `dead-code.untested` (the new public name is reached by its test), `no-duplicates` (the
  two engine boards of test 3 share a helper rather than four equal statements), `private-imports`.
- Write no `@` before a name in a commit message or a test text.

---

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (the `xarch` guard `no-comments`); `# noqa`, `# type: ignore`, `# pragma:` stay.
- Docstrings state the contract only: no history, no implementation, no comparison with `am`.
- Tests run real code wired as `bootstrap/` wires it, faking only edges; nothing added to `tests/fakes/`.
- No sleeps and no wall-clock assertions; no existing assertion edited; no existing test loosened.
- Temporary files only through `tmp_path` or `tempfile`; never set `TMPDIR` to `/tmp` or `/dev/shm`.
- No new stored field, table, event kind, run status, command, option or exit code.
- Forbidden files: `runs/domain/models.py`, `runstore/domain/`, and in `runs/application/` `recorded_work.py`, `built_tree.py`, `built_work.py`, `stack_links.py`, `left_out.py`, `left_out_service.py`, `integration_service.py`, `live_board_service.py`, `board_preflight_service.py`, `board_milestone_service.py`, `board_run_service.py`, `milestone_preflight_service.py`; `architecture/`, `tests/architecture/`, `ruff.toml`, `tests/recordings/`, `tests/fakes/`, `pyproject.toml`, `uv.lock`.
- Write no `@` before a name in a commit message or a test text.
- Step commands only, never the whole suite or a folder:
  `uv run pytest -q tests/modules/runs/application/logic/test_run_total.py tests/modules/runs/application/services/test_milestone_engine_service.py`,
  `uv run ruff check`, `uv run xarch check --strict`.
- Size: about 140 lines of code and tests. Check with `git diff -M --numstat dev...HEAD -- unlit tests`; stop and say where it would split above 400; name the count if it lands between 300 and 400.

## Verified on the base commit (`b021ac17`)

The planner ran prototypes of the three engine tests on the base commit (then removed them):

- Test 1 (resume after a kill in `b1`'s `implement`): after the kill the store holds `A` `done`, `a1` `done`, `B` and
  `b1` `started`; the board shows `A` and `a1` `done`. After seeding `A`'s row `started` and resuming with
  `replans`, the run rows are `["started", "escalated", "started", "done"]`, the only `story_upsert` of `A` after the
  seeding has status `done`, `A`'s stored row reads `done`, and the resume launches only `b1` (`implement`,
  `review`). It passes on the base commit.
- Test 2 (`A` canceled from inside `b1`'s `implement`): the run ends `done`, `completed` is `[a1, b1]`, and the
  run-end comment reads `done: 2 of 1`. It fails on the base commit, as the spec says.
- Test 3 (`two_stories_and_their_dependent()`): with and without `replans` the `story_upsert` list is the same:
  `A pending, B pending, C pending, A started, A done, B started, B done, bases started, C started, C done,
  integrate started, integrate done`; both runs end `done` and the stored `bases` row reads `started`. It passes on
  the base commit.

## Deviations from the spec, and why

- Test 3 drives two boards. Each `a_board(...)` builds its own sandbox, and a second `a_board` in the same test fails
  (`unlit add --title M exited 1`), so the two runs cannot live in one test. The test is parametrized over
  `replanned` (`True`, `False`) and both cases assert the same literal list of `(title, status)` pairs: the two runs
  write the same list exactly when both equal it. This also keeps `no-duplicates` quiet (one body, no two equal
  helpers).
- Test 1 asserts the whole list of `A`'s `story_upsert` statuses after the seeding (`["done"]`), which is stronger
  than "none is `stopped`" and implies it.

## Review Focus

1. `completed` given as a generator (the engine passes a list, but the contract says any iterable, read once): the
   count must be right on a single pass. Pinned in Task 1 (`test_run_total_reads_completed_once`).
2. A card id that appears under two stories, or twice in `completed` (two outcomes reporting the same card): it must
   count once. Pinned in Task 1 (rows `an_id_under_two_stories_counts_once`, `a_duplicate_completed_id_counts_once`).
3. A canceled subtask or a canceled story the last plan still holds: it still counts toward the total, as today's sum
   counts it. Pinned in Task 1 (rows `a_kept_canceled_card_counts_once`, `a_canceled_story_still_counts`).
4. A run whose completed cards are all in the last plan (every existing run): the total must equal today's sum, so no
   existing `total=` assertion moves. Pinned by the existing engine tests at lines 445, 499, 694, 976, 993 and 1129,
   which Task 2 runs unchanged, and by Task 1's row `the_plan_alone`.
5. A story a kill left `started` whose cards are all done, resumed: the run must not relaunch those cards and must end
   with the story `done`, never `stopped`. Pinned in Task 2, test 1.

## File Structure

- Create `unlit/modules/runs/application/logic/run_total.py`: the pure rule `run_total`, one public function.
- Create `tests/modules/runs/application/logic/test_run_total.py`: its unit test, a parametrized table.
- Modify `unlit/modules/runs/application/services/milestone_engine_service.py`: one import, the `total` line in `run`
  (today line 299), one clause in `run`'s docstring.
- Modify `tests/modules/runs/application/services/test_milestone_engine_service.py`: three tests appended at the end
  of the file (after `test_no_story_is_left_started_in_a_run_that_ended`, today the last test).

---

### Task 1: The rule `run_total`

**Files:**
- Create: `unlit/modules/runs/application/logic/run_total.py`
- Test: `tests/modules/runs/application/logic/test_run_total.py`

**Interfaces:**
- Consumes: `StoryPlan`, `SubtaskPlan` from `unlit.modules.runs.domain.census` (frozen dataclasses: `StoryPlan.subtasks: list[SubtaskPlan]`, `SubtaskPlan.id: str`); test builders `a_story_plan(id, blocked_by=None, status="todo", subtasks=None)` and `a_subtask_plan(id, status="todo", ...)` from `tests/modules/runs/builders.py`.
- Produces: `run_total(stories: Sequence[StoryPlan], completed: Iterable[str]) -> int` in `unlit.modules.runs.application.logic.run_total`.

- [ ] **Step 1: Write the failing test**

Create `tests/modules/runs/application/logic/test_run_total.py`:

```python
import copy

import pytest

from tests.modules.runs.builders import a_story_plan, a_subtask_plan
from unlit.modules.runs.application.logic.run_total import run_total


@pytest.mark.parametrize("stories, completed, expected", [
    pytest.param([], [], 0, id="nothing_given"),
    pytest.param(
        [a_story_plan("s1", subtasks=[a_subtask_plan("t1"), a_subtask_plan("t2")]),
         a_story_plan("s2", subtasks=[a_subtask_plan("u1")])],
        [], 3, id="the_plan_alone",
    ),
    pytest.param([a_story_plan("s1", subtasks=[a_subtask_plan("t1", "done")])], ["t1", "u1"], 2,
                 id="a_completed_card_of_a_story_that_left"),
    pytest.param(
        [a_story_plan("s1", subtasks=[a_subtask_plan("t1", "done"), a_subtask_plan("t2", "canceled")])],
        ["t1", "t2"], 2, id="a_kept_canceled_card_counts_once",
    ),
    pytest.param([], ["u1", "u1"], 1, id="a_duplicate_completed_id_counts_once"),
    pytest.param(
        [a_story_plan("s1", subtasks=[a_subtask_plan("t1")]), a_story_plan("s2", subtasks=[a_subtask_plan("t1")])],
        [], 1, id="an_id_under_two_stories_counts_once",
    ),
    pytest.param([a_story_plan("s1", status="canceled", subtasks=[a_subtask_plan("t1", "canceled")])], [], 1,
                 id="a_canceled_story_still_counts"),
    pytest.param([a_story_plan("s1", subtasks=[])], [], 0, id="a_story_with_no_subtask"),
])
def test_run_total_counts_each_planned_or_completed_subtask_once(stories, completed, expected):
    before = copy.deepcopy((stories, completed))

    assert (run_total(stories, completed), (stories, completed)) == (expected, before)


def test_run_total_reads_completed_once():
    stories = [a_story_plan("s1", subtasks=[a_subtask_plan("t1")])]

    assert run_total(stories, (card for card in ["t1", "u1", "u2"])) == 3
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_run_total.py`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.run_total'`.

- [ ] **Step 3: Write the minimal implementation**

Create `unlit/modules/runs/application/logic/run_total.py`:

```python
from collections.abc import Iterable, Sequence

from unlit.modules.runs.domain.census import StoryPlan


def run_total(stories: Sequence[StoryPlan], completed: Iterable[str]) -> int:
    """The number of distinct ids among the subtasks of every story of `stories`, whatever the status of the story or
    of the subtask, and the ids of `completed`; an id found more than once counts once. `completed` may be any
    iterable and is read once. Nothing given is changed and nothing is raised."""
    return len({subtask.id for story in stories for subtask in story.subtasks}.union(completed))
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_run_total.py`
Expected: PASS (9 passed).

Then: `uv run ruff check` and `uv run xarch check --strict`
Expected: both clean. `dead-code.untested` is satisfied by the test importing `run_total`; if `xarch` reports
`run_total` unused by production code, that is closed by Task 2 — run Task 2 before judging it, and say so in the
task report.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/logic/run_total.py tests/modules/runs/application/logic/test_run_total.py
git commit -m "feat(runs): run_total counts each subtask of the last plan and each completed card once" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

(The workflow adds the `Plan-Hash` trailer it needs; when committing by hand on a card branch, add the trailer line
`Plan-Hash: <hash>` that the earlier commits of this card carry.)

---

### Task 2: The run-end total, and three whole-run tests

**Files:**
- Modify: `unlit/modules/runs/application/services/milestone_engine_service.py` (imports near line 22; docstring of `run` near lines 252-255; `total` at line 299)
- Test: `tests/modules/runs/application/services/test_milestone_engine_service.py` (append at the end of the file)

**Interfaces:**
- Consumes: `run_total(stories: Sequence[StoryPlan], completed: Iterable[str]) -> int` from `unlit.modules.runs.application.logic.run_total` (Task 1).
- Consumes (tests, all already imported in the test file): `a_board`, `a_story`, `playing`, `marked`, `drive`, `of_m`, `resumed`, `stored`, `written`, `run_rows`, `phases`, `posted`, `ended`, `raising`, `Killed`, `two_stories_and_their_dependent`, `BASES_STORY_ID`, `INTEGRATE_STORY_ID`, `pytest`. `drive(w, pre, supervisors=None, integrations=None, workflow_digests=None, replans=None, **given)` builds an engine with `replans` only when one is given.
- Produces: nothing new for later cards.

- [ ] **Step 1: Write the three tests**

Append at the very end of `tests/modules/runs/application/services/test_milestone_engine_service.py` (two blank
lines before each `def` / decorator):

```python


def test_a_resume_of_a_run_killed_after_a_storys_last_card_ends_with_that_story_done():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))
    playing(w, calls={("b1", "implement"): raising(Killed())})
    with pytest.raises(Killed):
        drive(w, of_m(w))
    run = stored(w)
    [a_row] = [story for story in run.stories if story.card_id == w.ids["A"]]
    records = w.app.ports.runs.records
    with records.hold(run.id, ()):
        records.record_run(run.model_copy(update={"status": "escalated"}))
        records.record_story(a_row.model_copy(update={"status": "started"}))
        for row in a_row.subtasks:
            records.record_subtask(w.ids["A"], row.model_copy(update={"status": "done"}))
    playing(w)
    launches, seeded = len(phases(w)), len(written(w, "story_upsert"))

    drive(w, resumed(w), replans=w.replans())

    a_writes = [row["status"] for row in written(w, "story_upsert")[seeded:] if row["card_id"] == w.ids["A"]]
    [a_status] = [story.status for story in stored(w).stories if story.card_id == w.ids["A"]]
    relaunched = [title for title, _phase in phases(w)[launches:] if title == "a1"]
    assert (run_rows(w)[-1], a_status, a_writes, relaunched) == ("done", "done", ["done"], [])


def test_the_run_end_total_counts_a_story_that_was_canceled_after_its_cards_were_built():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))
    playing(w, calls={("b1", "implement"): lambda: marked(w, "A", "canceled")})

    report = drive(w, of_m(w), replans=w.replans())

    assert (report["completed"], run_rows(w)[-1]) == ([w.ids["a1"], w.ids["b1"]], "done")
    assert posted(w)[-1] == (w.ids["M"], ended(w, report, total=2))


@pytest.mark.parametrize("replanned", [
    pytest.param(True, id="with_replans"), pytest.param(False, id="without_replans"),
])
def test_a_run_on_a_merged_base_whose_board_did_not_change_writes_no_new_row(replanned: bool):
    w = two_stories_and_their_dependent()
    titles = {card: title for title, card in w.ids.items()}

    drive(w, of_m(w), replans=w.replans() if replanned else None)

    rows = [(titles.get(row["card_id"], row["card_id"]), row["status"]) for row in written(w, "story_upsert")]
    bases = [story.status for story in stored(w).stories if story.card_id == BASES_STORY_ID]
    assert (rows, run_rows(w)[-1], bases) == ([
        ("A", "pending"), ("B", "pending"), ("C", "pending"), ("A", "started"), ("A", "done"), ("B", "started"),
        ("B", "done"), (BASES_STORY_ID, "started"), ("C", "started"), ("C", "done"), (INTEGRATE_STORY_ID, "started"),
        (INTEGRATE_STORY_ID, "done"),
    ], "done", ["started"])
```

Notes for the engineer:
- Test 1 kills the first run inside `b1`'s `implement`, after `A`'s only card `a1` was built and `A` written `done`;
  the seeding then puts `A`'s row back to `started`, as a kill between `a1`'s row and `A`'s row would leave it.
  `written(w, "story_upsert")[seeded:]` is every story row written after the seeding, so `["done"]` means `A` was
  written once, `done`, and never `stopped`.
- Test 2: `marked(w, "A", "canceled")` drops `A` from every later plan (out-of-play stories are dropped by the
  census), so the last plan holds only `b1` while `completed` holds `a1` and `b1`.
- Test 3: `bases` and `integrate` are not titles in `w.ids`, so `titles.get` keeps their ids.

- [ ] **Step 2: Run the tests to see which fail**

Run: `uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k "killed_after_a_storys_last_card or canceled_after_its_cards_were_built or merged_base_whose_board_did_not_change"`
Expected: 3 passed, 1 failed. The failure is
`test_the_run_end_total_counts_a_story_that_was_canceled_after_its_cards_were_built`, its comment reading
`done: 2 of 1` where the expected reads `done: 2 of 2`.

Stop conditions: if test 1 fails here, stop and report that 4.16 does not do what D13 says. If test 3 fails here
(the two lists differ from the literal, or `bases` is not `["started"]`), stop and report it: the plan's stop
condition. Do not change the expected values to make them pass.

- [ ] **Step 3: Switch the engine's total to `run_total`**

In `unlit/modules/runs/application/services/milestone_engine_service.py`:

Add the import after the `left_started` import (keep the alphabetical order of the `logic` imports):

```python
from unlit.modules.runs.application.logic.left_started import left_started
from unlit.modules.runs.application.logic.merged_base import resolver_card_id
from unlit.modules.runs.application.logic.milestone_card_ids import milestone_card_ids
from unlit.modules.runs.application.logic.open_cards import open_cards
from unlit.modules.runs.application.logic.relaunch_command import flow_name, relaunch_command, with_run_flags
from unlit.modules.runs.application.logic.resumable_run import resumable_run
from unlit.modules.runs.application.logic.resume_refusals import unresolved_workflow
from unlit.modules.runs.application.logic.resume_report import with_resume
from unlit.modules.runs.application.logic.run_total import run_total
from unlit.modules.runs.application.logic.supervisor_plan import supervisor_plan
```

(only the line `from unlit.modules.runs.application.logic.run_total import run_total` is new; it goes between
`resume_report` and `supervisor_plan`.)

Replace line 299:

```python
        total = sum(len(story.subtasks) for story in pre.plan.stories)
```

with:

```python
        total = run_total(pre.plan.stories, completed)
```

In the docstring of `run`, replace:

```
        (`left_started`), the rows `integrate` and `bases` left as they are. One run-end comment is then posted on the
        milestone. Every comment goes through the poster; a comment the board refuses is one more warning.
```

with:

```
        (`left_started`), the rows `integrate` and `bases` left as they are. One run-end comment is then posted on the
        milestone, its total the number of distinct subtasks of the last plan's stories and of the completed cards
        (`run_total`). Every comment goes through the poster; a comment the board refuses is one more warning.
```

Keep every docstring line within the wrapping of the lines around it (the file wraps at 120; `ruff` allows 140).

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_run_total.py tests/modules/runs/application/services/test_milestone_engine_service.py`
Expected: all pass, the three new tests (four cases) included, and every existing test of the file unchanged,
among them the `total=` assertions near lines 445, 499, 694, 976, 993, 1129 and
`test_no_story_is_left_started_in_a_run_that_ended`.

Then: `uv run ruff check` and `uv run xarch check --strict`
Expected: both clean.

Then: `git diff -M --numstat dev...HEAD -- unlit tests` plus the uncommitted diff — expect about 140 lines in all.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/services/milestone_engine_service.py tests/modules/runs/application/services/test_milestone_engine_service.py
git commit -m "feat(runs): the run-end comment counts each planned or completed card once" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

(As in Task 1, the `Plan-Hash` trailer of this card goes on a hand commit.)

---

## Self-review against the spec

1. **Spec coverage.**
   - B1 `run_total` (union, distinct, any status, empty → 0, iterable read once, nothing changed, docstring the
     contract): Task 1, Steps 1 and 3; the three required ids `the_plan_alone`,
     `a_completed_card_of_a_story_that_left`, `a_kept_canceled_card_counts_once` are rows of the table, plus the
     optional rows (empty inputs, duplicate in `completed`) and the generator test.
   - B2 `total = run_total(pre.plan.stories, completed)` at every end, the `run` docstring clause: Task 2, Step 3.
     One `total` variable feeds every `_run_end` call, so every end gets it. Existing `total=` assertions stay
     (Step 4).
   - B3 test 1 (resume after a kill, story `done`, never `stopped`, cards not relaunched): Task 2, test 1.
   - Test 2 (the canceled story's built cards, `total=2`, fails on the base commit): Task 2, test 2; verified on the
     base commit to read `done: 2 of 1`.
   - B3 test 3 (same story rows with and without `replans`, `bases` stays `started`, ends `done`): Task 2, test 3,
     parametrized (see Deviations).
   - Error paths: no code path changes; `run_total` raises nothing.
   - Out of scope respected: no change to `left_started`, `_ended`, `completed`, `compose_run_end`, or a forbidden file.
2. **Placeholder scan.** No TBD/TODO; every code step has its code.
3. **Type consistency.** `run_total(stories: Sequence[StoryPlan], completed: Iterable[str]) -> int` is the same in
   Task 1's code, Task 2's Interfaces and Task 2's call `run_total(pre.plan.stories, completed)` (`completed` is a
   `list[str]`).
4. **Review Focus.** Five lines, each pinned by a named test in Task 1 or Task 2 or by an existing test the plan runs.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 7408dcac -->
