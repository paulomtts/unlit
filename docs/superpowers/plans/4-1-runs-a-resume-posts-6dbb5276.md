# Spec (prepended)

## 4.1 runs: a resume posts the comments of its run's own cards — design spec

Card `6dbb5276`, plan card 2.1 of `docs/superpowers/plans/2026-12-30-small-faults.md` ("### Card 2.1"). Parent design:
`docs/superpowers/specs/2026-12-30-small-faults-design.md`, section 4 ("## 4. Fault 2: comments queued for a card
that left the plan", lines 198-232), behaviours F2.1, F2.2, F2.3 (section 4.2, lines 207-220) and the README sentence
of section 4.4 (lines 229-232). Where this spec and the card differ, the card is right.

### 1. The fault

A resume posts, at its start, the pending comments of the cards its plan holds (design 4.1, lines 200-204):
`milestone_card_ids(pre.milestone_card.id, pre.plan.stories)` at
`unlit/modules/runs/application/services/milestone_engine_service.py:292`, then one
`CommentOutboxService.flush(pre.root, card_ids=cards)`. A story canceled while one of its cards was being built is
not in the resume's plan. A comment queued for that card before the run was killed stays `pending` for ever, and the
resume still ends `done`.

### 2. Behaviour wanted

#### 2.1 The list of cards (F2.1, design line 209)

`milestone_card_ids(milestone_id: str, stories: Sequence[StoryPlan], recorded: Run | None = None) -> list[str]`
(`unlit/modules/runs/application/logic/milestone_card_ids.py`):

1. First, as today: `milestone_id`, then each story's id followed by the ids of all its subtasks, in the order given.
   Done subtasks and closed stories are included.
2. Then, only when `recorded` is a `Run`: for each story row of `recorded.stories`, in row order, except the rows
   whose `card_id` is `INTEGRATE_STORY_ID` (`"integrate"`, `unlit/modules/runs/domain/integration.py:4`) or
   `BASES_STORY_ID` (`"bases"`, `unlit/modules/runs/domain/bases.py:3`): the row's `card_id`, then the `card_id` of
   each of its subtask rows, in row order.
3. A card is listed only once. Its first occurrence keeps its place, so a card of the plan stays where the plan puts
   it, also when a row names it again.
4. The subtask rows of the `integrate` and `bases` rows add nothing either.
5. With `recorded` left out or `None`, the answer is exactly today's answer (F2.2, design line 213).

The docstring states this contract: the plan's cards, then the recorded run's own rows' cards less `integrate` and
`bases`, first occurrence kept.

#### 2.2 The start flush (F2.1, F2.2)

- `MilestoneEngineService.run` builds the start flush's list with `milestone_card_ids(pre.milestone_card.id,
  pre.plan.stories, pre.resumed)`. `pre.resumed` is the recorded run as it was loaded on a resume and `None` on a
  fresh run (`unlit/modules/runs/domain/preflight.py:17`). This holds for a milestone run and for a story run: both
  go through `run`.
- It stays **one** call of `flush` at the start (design lines 210, 219-221). Two flushes would count one board failure
  twice, and three failures abandon a comment.
- A fresh run flushes the same cards as today (F2.2).
- The docstring of `run` says which cards the start flush covers: the milestone card, the plan's stories and their
  subtasks, and on a resume the cards of the recorded run's story and subtask rows but `integrate` and `bases`.
- The end flush (`comments.flush_when_writable`, line 377 of the engine) is not touched.

#### 2.3 A card deleted since (F2.3, design lines 214-216)

A comment queued for a card that was deleted before the resume fails once on each resume's start flush. Each failure
is one warning in the report's `warnings` and one more `failed_attempts` on its outbox row. At the third failure the
outbox's existing limit makes it `abandoned`. No new code does this: `CommentOutboxService.flush` and the records'
`record_comment_failure` are unchanged.

#### 2.4 Error paths

- A board refusal (`BoardError`, `BoardLockError`) of a post in the start flush is a warning and the run goes on, as
  today; any other exception of the start flush propagates unchanged, as the docstring of `run` already says.
- A recorded run with no story rows, or only `integrate` and `bases` rows, adds nothing to the list.

#### 2.5 README (design 4.4)

In `README.md`, section "### A running milestone follows its board", under **What shows.**, after the table and the
paragraph that follows it ("A card that was built again and edited again ... gets a comment and no notice."), before
**What was on the board when the run started.**, add one paragraph, lines at most 120 characters:

> A resume also posts the comments its run queued for cards that are no longer in its plan. A comment for a card
> deleted since is abandoned after three resumes.

### 3. Out of scope

- A comment lost before it is queued: a run killed between the row `done` and the queue (design 4.3, lines
  222-227). The README already states this limit.
- `CommentOutboxService.flush`, `flush_when_writable`, the outbox's limit of three, the end flush.
- Any change to what is stored (`runs.db`, the board), any new command, option, event kind or exit code.
- The other faults of the milestone and their cards (design sections 3, 5 onward).
- `tests/recordings/`, `tests/fakes/`, `architecture/`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`,
  `uv.lock`, the files of the slot line milestone.

### 4. Tests

All named by the card. No existing test is edited. Tests use `tmp_path` and the sandbox of `tests/fakes/edges.py`
only; no sleeps, no wall clock.

#### 4.1 Logic tier — `tests/modules/runs/application/logic/test_milestone_card_ids.py` (add)

Tier: logic, because `milestone_card_ids` is a pure function of its arguments; the plan side is built with
`a_plan_id`, `a_plan_story`, `a_plan_subtask`, the recorded side with `a_run`, `a_story_run`, `a_subtask_run` of
`tests/modules/runs/builders.py`.

| Test | Given | Then | Today |
|---|---|---|---|
| `test_without_a_recorded_run_the_list_is_the_plan_s` | a plan; no `recorded` and `recorded=None` | both answers equal the two-argument answer | passes (guard, written first) |
| `test_a_recorded_run_adds_the_cards_of_its_rows_after_the_plan_s` | a plan, and a run whose rows name a story and subtasks not in the plan | the plan's cards, then the row story's card, then its subtasks' cards, in row order | fails |
| `test_a_card_of_the_plan_and_of_the_rows_is_listed_once_in_the_plan_s_place` | a row card that the plan also holds | listed once, at the plan's place | fails |
| `test_the_rows_of_integrate_and_of_bases_add_nothing` | rows `integrate` and `bases` with subtask rows | neither they nor their subtasks are listed | fails |

#### 4.2 Whole-run tier — `tests/modules/runs/application/services/test_milestone_engine_comments.py` (new)

Tier: whole run through the wired program (`tests/modules/runs/application/wired.py`,
`tests/modules/runs/application/services/milestone_program.py`), because the fault is observable only across a kill
and a resume of the real engine, store and outbox. Run `uv run xarch where` on the path before creating it. The file
does not import `test_milestone_run_service.py` or any other test file; two or three small helpers of its own wrap
`w.milestone_runs().run(...)`.

The shared Given: `a_board(a_story("A", "a1", "a2"), a_story("B", "b1"))`; `playing` calls
`marked(w, "A", "canceled")` as the agent of `("a1", "implement")` starts; `board.comment_add` of
`w.app.ports.runs.board` is replaced, with `monkeypatch`, by one that raises `Killed`
(`tests/modules/runs/graph_works.py`), so the fresh run raises `Killed` as it posts the first comment of `a1`. Then
`comment_add` is set back to the real method and the run is resumed with `resume_run_id=run_id(w)`. The outbox is the
table `board_comments` of `w.app.run_store` (`card_id`, `state`, `failed_attempts`).

| Test | Given, besides the shared one | Then | Today |
|---|---|---|---|
| `test_a_comment_queued_for_a_card_of_a_story_canceled_since_is_posted_by_the_resume` | nothing | after the resume no outbox row is `pending`, and the comments are on `a1` | fails (they stay `pending`) |
| `test_a_comment_queued_for_a_card_deleted_since_is_one_warning_and_one_failed_attempt` | `deleted(w, "a1")` before the resume | for each comment queued for `a1` (the done comment and the one about its canceled story): one warning in the report's `warnings`, and `failed_attempts` 1 on its row | fails (no warning, 0 attempts) |

The card's table rule holds: a use case's test is one Given / When / Then table, every row a `pytest.param` with an
`id`.

#### 4.3 Order

Write the guard `test_without_a_recorded_run_the_list_is_the_plan_s` first and see it pass; write the other five and
see them fail; then change the code.

#### 4.4 Stop conditions

Stop and report, without adapting anything, if an existing test that counts flushes, warnings or failed attempts
changes its answer, if a guard of `xarch check --strict` asks for a change outside this card, or if the change passes
300 counted lines (`git diff -M --numstat`, README, plans and specs not counted).

### 5. Constraints inherited

- Gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict` (`CLAUDE.md`, "## Gates").
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only (`CLAUDE.md`, "## Rules for every card").
- Tests run real code as `bootstrap/` wires it; only an edge is faked; `monkeypatch` replaces one method of a real
  object for one test (the card's Rules).
- In a step run only: `uv run pytest -q tests/modules/runs/application/logic/test_milestone_card_ids.py
  tests/modules/runs/application/services/test_milestone_engine_comments.py
  tests/modules/runs/application/services/test_milestone_engine_service.py
  tests/modules/runs/application/services/test_milestone_run_service.py`, `uv run ruff check`,
  `uv run xarch check --strict`.
- Size: about 105 lines, at most about 300.

---

# 4.1 runs: a resume posts the comments of its run's own cards Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** On a resume, the start flush also posts the comments the run queued for the cards of its own recorded story and subtask rows, so a comment for a card whose story left the plan no longer stays `pending` for ever.

**Architecture:** `milestone_card_ids` (pure logic) gets an optional third argument `recorded: Run | None`. After the plan's cards, it adds the cards of the recorded run's story rows and their subtask rows, but not the `integrate` and `bases` rows, and keeps the first place of each card. `MilestoneEngineService.run` passes `pre.resumed` (the loaded run on a resume, `None` on a fresh run) into its one start flush. `CommentOutboxService` does not change.

**Tech Stack:** Python 3.13, pydantic models (`Run`, `StoryRun`, `SubtaskRun`), pytest, `uv`.

**Spec:** `docs/superpowers/specs/4-1-runs-a-resume-posts-6dbb5276.md` (copied in full above).

## Global Constraints

- Gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- In a step, run only: `uv run pytest -q tests/modules/runs/application/logic/test_milestone_card_ids.py tests/modules/runs/application/services/test_milestone_engine_comments.py tests/modules/runs/application/services/test_milestone_engine_service.py tests/modules/runs/application/services/test_milestone_run_service.py`, `uv run ruff check`, `uv run xarch check --strict`. Never the whole suite or whole folders.
- No `#` comments in `unlit/` or `tests/` (tool directives like `# noqa` stay). Docstrings state the contract only.
- No existing test is edited. Tests use `tmp_path` and the sandbox of `tests/fakes/edges.py` only; no sleeps, no wall clock.
- `monkeypatch` replaces one method of a real object for one test; only edges are faked.
- It stays **one** call of `flush` at the start of `run`. `CommentOutboxService.flush`, `flush_when_writable`, the outbox's limit of three and the end flush are not touched.
- Do not touch `tests/recordings/`, `tests/fakes/`, `architecture/`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `uv.lock`.
- README lines at most 120 characters.
- Size: about 105 lines, at most about 300 counted lines (`git diff -M --numstat`, README, plans and specs not counted).
- Stop and report, without adapting anything, if an existing test that counts flushes, warnings or failed attempts changes its answer, if a guard of `xarch check --strict` asks for a change outside this card, or if the change passes 300 counted lines.

## Review Focus

1. A recorded run with no story rows, or only `integrate` and `bases` rows (with subtask rows of their own): nothing is added. Pinned by `test_the_rows_of_integrate_and_of_bases_add_nothing` (Task 1).
2. A card that is both in the plan and in the recorded rows (the normal resume case: every story still in play): it is listed once, at the plan's place, so a normal resume flushes exactly what it flushed before. Pinned by `test_a_card_of_the_plan_and_of_the_rows_is_listed_once_in_the_plan_s_place` (Task 1).
3. A fresh run (`pre.resumed is None`): the start flush covers the same cards as today. Pinned by `test_without_a_recorded_run_the_list_is_the_plan_s` (Task 1) and by the unchanged tests of `test_milestone_engine_service.py` and `test_milestone_run_service.py` (Task 2, Step 6).
4. A card deleted from the board since the run was killed: the board's refusal (`no entity with id ...`) is a warning per comment and one more failed attempt, and the resume still ends `done`. Pinned by `test_a_comment_queued_for_a_card_deleted_since_is_one_warning_and_one_failed_attempt` (Task 2).
5. The resumed comments are posted once, not twice (the start flush marks them `posted`; the outbox's `unlit-key` marker stops a second post). Pinned by `test_a_comment_queued_for_a_card_of_a_story_canceled_since_is_posted_by_the_resume`, which asserts exactly one comment per key on `a1` (Task 2).

## File Structure

- Modify: `unlit/modules/runs/application/logic/milestone_card_ids.py` — the pure list of cards the start flush covers; gains `recorded`.
- Modify: `unlit/modules/runs/application/services/milestone_engine_service.py` — line 292 passes `pre.resumed`; the docstring of `run` (line 210) names the cards of the start flush.
- Modify: `tests/modules/runs/application/logic/test_milestone_card_ids.py` — four new logic tests (unit tier).
- Create: `tests/modules/runs/application/services/test_milestone_engine_comments.py` — two whole-run tests (integration tier; `uv run xarch where` on this path says: integration tier, may import `tests/fakes/`, test code from `tests/modules/runs/` only).
- Modify: `README.md` — one paragraph under "### A running milestone follows its board".

## Facts checked before writing this plan

A throwaway probe (deleted again) ran the shared Given of spec 4.2 against today's code and against the change of Task 1 and Task 2:

- The fresh run raises `Killed` with two `pending` outbox rows for `a1`, keys `<run id>/<a1 id>/done` and `<run id>/<a1 id>/story-canceled-while-running`, `failed_attempts` 0.
- Today the resume ends `done` and both rows stay `pending`; `a1` has no comment.
- The recorded run of the resume holds the story row of `A` (status `stopped`) with subtask rows `a1`, `a2`, and the row of `B`.
- With the change, both rows are `posted` and `a1` carries both comments, their last lines `unlit-key: <key>`.
- With `a1` deleted before the resume, the report's `warnings` starts with, for each of the two keys in outbox order, `board comment <key> on card <a1 id> not posted (attempt 1 of 3), will retry: no entity with id <a1 id>`, and both rows are `pending` with `failed_attempts` 1. The report has `done: True`.

---

### Task 1: `milestone_card_ids` adds the recorded run's own cards

**Files:**
- Modify: `unlit/modules/runs/application/logic/milestone_card_ids.py` (whole file, 14 lines)
- Test: `tests/modules/runs/application/logic/test_milestone_card_ids.py`

**Interfaces:**
- Consumes: `Run`, `StoryRun`, `SubtaskRun` from `unlit.modules.runs.domain.models`; `INTEGRATE_STORY_ID = "integrate"` from `unlit.modules.runs.domain.integration`; `BASES_STORY_ID = "bases"` from `unlit.modules.runs.domain.bases`. Test builders of `tests/modules/runs/builders.py`: `a_plan_id(n: int) -> str`, `a_plan_story(n: int, subtasks: list[SubtaskPlan], status="todo", blocked_by=None) -> StoryPlan`, `a_plan_subtask(n: int, status="todo") -> SubtaskPlan`, `a_run(stories: list[StoryRun] | None = None, config=None) -> Run`, `a_story_run(card_id: str, subtasks: list[SubtaskRun]) -> StoryRun`, `a_subtask_run(card_id: str, status="started", phases=None) -> SubtaskRun`.
- Produces: `milestone_card_ids(milestone_id: str, stories: Sequence[StoryPlan], recorded: Run | None = None) -> list[str]`.

- [ ] **Step 1: Write the guard test**

The guard must pass against today's two-argument function, so it calls it with two arguments only. Append at the end
of `tests/modules/runs/application/logic/test_milestone_card_ids.py` (the existing test stays as it is):

```python


def a_plan():
    return [a_plan_story(1, [a_plan_subtask(11, "done"), a_plan_subtask(12)]), a_plan_story(2, [a_plan_subtask(21)])]


PLAN_S = [a_plan_id(99), a_plan_id(1), a_plan_id(11), a_plan_id(12), a_plan_id(2), a_plan_id(21)]


def test_without_a_recorded_run_the_list_is_the_plan_s():
    assert milestone_card_ids(a_plan_id(99), a_plan()) == PLAN_S
```

Step 5 extends it with the `None` forms once the argument exists.

- [ ] **Step 2: Run the guard and see it pass**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_milestone_card_ids.py`
Expected: `2 passed`.

- [ ] **Step 3: Write the three failing logic tests**

Replace the import lines at the top of the file (lines 1-2) with:

```python
from tests.modules.runs.builders import a_plan_id, a_plan_story, a_plan_subtask, a_run, a_story_run, a_subtask_run
from unlit.modules.runs.application.logic.milestone_card_ids import milestone_card_ids
from unlit.modules.runs.domain.bases import BASES_STORY_ID
from unlit.modules.runs.domain.integration import INTEGRATE_STORY_ID
```

Then append to `tests/modules/runs/application/logic/test_milestone_card_ids.py`:

```python


def test_a_recorded_run_adds_the_cards_of_its_rows_after_the_plan_s():
    recorded = a_run([a_story_run(a_plan_id(3), [a_subtask_run(a_plan_id(31)), a_subtask_run(a_plan_id(32), "done")])])

    ids = milestone_card_ids(a_plan_id(99), a_plan(), recorded)

    assert ids == [*PLAN_S, a_plan_id(3), a_plan_id(31), a_plan_id(32)]


def test_a_card_of_the_plan_and_of_the_rows_is_listed_once_in_the_plan_s_place():
    recorded = a_run([
        a_story_run(a_plan_id(3), [a_subtask_run(a_plan_id(12)), a_subtask_run(a_plan_id(31))]),
        a_story_run(a_plan_id(1), [a_subtask_run(a_plan_id(11)), a_subtask_run(a_plan_id(3))]),
    ])

    ids = milestone_card_ids(a_plan_id(99), a_plan(), recorded)

    assert ids == [*PLAN_S, a_plan_id(3), a_plan_id(31)]


def test_the_rows_of_integrate_and_of_bases_add_nothing():
    recorded = a_run([
        a_story_run(INTEGRATE_STORY_ID, [a_subtask_run("check"), a_subtask_run(a_plan_id(41))]),
        a_story_run(BASES_STORY_ID, [a_subtask_run(a_plan_id(51))]),
        a_story_run(a_plan_id(3), [a_subtask_run(a_plan_id(31))]),
    ])

    ids = milestone_card_ids(a_plan_id(99), a_plan(), recorded)

    assert ids == [*PLAN_S, a_plan_id(3), a_plan_id(31)]
```

- [ ] **Step 4: Run them and see the three fail**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_milestone_card_ids.py`
Expected: `3 failed, 2 passed`, each failure `TypeError: milestone_card_ids() takes 2 positional arguments but 3 were given`.

- [ ] **Step 5: Extend the guard with the `None` forms**

In the same file, replace the body of `test_without_a_recorded_run_the_list_is_the_plan_s` so the function reads:

```python
def test_without_a_recorded_run_the_list_is_the_plan_s():
    answers = (
        milestone_card_ids(a_plan_id(99), a_plan()),
        milestone_card_ids(a_plan_id(99), a_plan(), None),
        milestone_card_ids(a_plan_id(99), a_plan(), recorded=None),
    )

    assert answers == (PLAN_S, PLAN_S, PLAN_S)
```

(It now fails like the other three until Step 6.)

- [ ] **Step 6: Implement**

Replace the whole of `unlit/modules/runs/application/logic/milestone_card_ids.py` with:

```python
from collections.abc import Sequence

from unlit.modules.runs.domain.bases import BASES_STORY_ID
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.integration import INTEGRATE_STORY_ID
from unlit.modules.runs.domain.models import Run


def milestone_card_ids(milestone_id: str, stories: Sequence[StoryPlan], recorded: Run | None = None) -> list[str]:
    """The cards a run's start flush covers: `milestone_id`, then each story's id followed by every one of its
    subtasks' ids, in the order given, done subtasks and closed stories included; then, when `recorded` is a run, for
    each of its story rows in row order but the rows `integrate` and `bases`, the row's card followed by the cards of
    its subtask rows, in row order. A card already listed is not repeated; its first occurrence keeps its place. With
    no `recorded`, the answer is the plan's cards alone."""
    ids = [milestone_id]
    for story in stories:
        ids.append(story.id)
        ids.extend(subtask.id for subtask in story.subtasks)
    if recorded is not None:
        for row in recorded.stories:
            if row.card_id in (INTEGRATE_STORY_ID, BASES_STORY_ID):
                continue
            ids.append(row.card_id)
            ids.extend(subtask.card_id for subtask in row.subtasks)
    return list(dict.fromkeys(ids))
```

- [ ] **Step 7: Run the logic tests and see them pass**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_milestone_card_ids.py`
Expected: `5 passed`.

- [ ] **Step 8: Lint and architecture**

Run: `uv run ruff check` then `uv run xarch check --strict`
Expected: both clean. If `xarch` refuses `application/logic` importing `domain/models.py`, `domain/bases.py` or `domain/integration.py`, stop and report (spec 4.4); `xarch where` says logic may import its own module's `domain/`.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/runs/application/logic/milestone_card_ids.py tests/modules/runs/application/logic/test_milestone_card_ids.py
git commit -m "feat(runs): milestone_card_ids adds the cards of a recorded run's own rows but integrate and bases"
```

---

### Task 2: the resume's start flush covers the recorded run's cards

**Files:**
- Create: `tests/modules/runs/application/services/test_milestone_engine_comments.py`
- Modify: `unlit/modules/runs/application/services/milestone_engine_service.py:210` (docstring of `run`) and `:292` (the start flush's list)
- Modify: `README.md:821-822` (one paragraph after it)

**Interfaces:**
- Consumes: `milestone_card_ids(milestone_id: str, stories: Sequence[StoryPlan], recorded: Run | None = None) -> list[str]` (Task 1); `MilestonePreflight.resumed: Run | None` (`unlit/modules/runs/domain/preflight.py:17`). Test helpers: from `tests.modules.runs.application.services.milestone_program`: `PREFIX` (`"m3"`), `a_board(*stories) -> Wired`, `a_story(title, *subtasks, blocked_by=(), done=()) -> list[CardSeed]`, `playing(w, plays=None, calls=None)` (calls keyed by `(card title, phase)`), `run_id(w) -> str`; from `tests.modules.runs.application.wired`: `Wired` (`.ids`, `.posts()`, `.app.run_store.connect()`, `.app.ports.runs.board`, `.milestone_runs()`), `marked(w, title, status)`, `deleted(w, title)`; `Killed(BaseException)` from `tests.modules.runs.graph_works`; `REPO` from `tests.fakes.edges`.
- Produces: nothing other tasks use.

- [ ] **Step 1: Write the two failing whole-run tests**

Create `tests/modules/runs/application/services/test_milestone_engine_comments.py`:

```python
"""Integration: the resume of a whole milestone run, wired as `bootstrap/` wires it, posts at its start the comments its
run queued for the cards of its own rows, a card whose story was canceled while it was built included; a comment for a
card deleted since is one warning and one failed attempt."""
from typing import Any

import pytest

from tests.fakes.edges import REPO
from tests.modules.runs.application.services.milestone_program import PREFIX, a_board, a_story, playing, run_id
from tests.modules.runs.application.wired import Wired, deleted, marked
from tests.modules.runs.graph_works import Killed


def killed_at_the_first_comment(monkeypatch: pytest.MonkeyPatch) -> Wired:
    """`A` (`a1`, then `a2`) and `B` (`b1`), `A` canceled as `a1` is implemented, and the fresh run of `M` killed as it
    posts its first comment, the comments of `a1` queued; then the board's `comment_add` is the real one again."""
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1"))
    playing(w, calls={("a1", "implement"): lambda: marked(w, "A", "canceled")})
    board = w.app.ports.runs.board
    real = board.comment_add

    def killed(*_args: Any, **_kwargs: Any) -> str:
        raise Killed()

    monkeypatch.setattr(board, "comment_add", killed)
    with pytest.raises(Killed):
        w.milestone_runs().run(w.ids["M"], root=REPO, base_branch="main", branch_prefix=PREFIX, commands=["true"])
    monkeypatch.setattr(board, "comment_add", real)
    return w


def resumed(w: Wired) -> dict[str, Any]:
    """The report of the resume of the run of `M` with the suite `true`, as `bootstrap/` builds it."""
    return w.milestone_runs().run(None, root=REPO, commands=["true"], resume_run_id=run_id(w))


def outbox(w: Wired) -> list[tuple[str, str, str, int]]:
    """The card, key, state and failed attempts of each queued comment of the store, oldest first."""
    with w.app.run_store.connect() as connection:
        rows = connection.execute(
            "SELECT card_id, key, state, failed_attempts FROM board_comments ORDER BY created_at, rowid"
        ).fetchall()
    return [tuple(row) for row in rows]


def keys_of(w: Wired, title: str) -> list[str]:
    """The key of each comment queued for the card `title`, oldest first."""
    return [key for card, key, _, _ in outbox(w) if card == w.ids[title]]


def test_a_comment_queued_for_a_card_of_a_story_canceled_since_is_posted_by_the_resume(monkeypatch):
    w = killed_at_the_first_comment(monkeypatch)

    report = resumed(w)

    keys = keys_of(w, "a1")
    assert report.get("done") is True
    assert [key.rsplit("/", 1)[1] for key in keys] == ["done", "story-canceled-while-running"]
    assert [state for _, _, state, _ in outbox(w) if state == "pending"] == []
    assert [body.splitlines()[-1] for body in w.posts()["a1"]] == [f"unlit-key: {key}" for key in keys]


def test_a_comment_queued_for_a_card_deleted_since_is_one_warning_and_one_failed_attempt(monkeypatch):
    w = killed_at_the_first_comment(monkeypatch)
    a1 = w.ids["a1"]
    deleted(w, "a1")

    report = resumed(w)

    keys = keys_of(w, "a1")
    assert report.get("done") is True
    assert [text for text in report["warnings"] if text.startswith("board comment ")] == [
        f"board comment {key} on card {a1} not posted (attempt 1 of 3), will retry: no entity with id {a1}"
        for key in keys
    ]
    assert [(state, failed) for card, _, state, failed in outbox(w) if card == a1] == [("pending", 1), ("pending", 1)]
```

Notes for the engineer:
- `keys_of` reads the outbox after the resume, so it sees both keys whatever their state.
- The file imports no other test file; its three helpers are its own. These two tests are one Given (the shared kill), each its own use case, written as the neighbouring whole-run file `test_milestone_rebuilt_card.py` writes its tests.

- [ ] **Step 2: Run them and see both fail**

Run: `uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_comments.py`
Expected: `2 failed`.
- The first fails at the `pending` assertion: two rows of `a1` stay `pending`.
- The second fails at the warnings assertion: the list of `board comment ` warnings is `[]`.

If either fails earlier (for example the fresh run does not raise `Killed`, or `keys` is not the two suffixes), stop and report: the shared Given does not hold.

- [ ] **Step 3: Pass the recorded run to the start flush**

In `unlit/modules/runs/application/services/milestone_engine_service.py`, line 292, replace:

```python
        cards = milestone_card_ids(pre.milestone_card.id, pre.plan.stories)
```

with:

```python
        cards = milestone_card_ids(pre.milestone_card.id, pre.plan.stories, pre.resumed)
```

Do not add a second flush. The next line, `warnings.extend(await _to_completion(partial(self._comments.flush, pre.root, card_ids=cards)))`, stays as it is.

- [ ] **Step 4: State the start flush's cards in the docstring of `run`**

In the same file, lines 210-211, replace:

```python
        In order: the milestone's pending comments are posted (a board refusal is a warning and the run goes on); the
        stale stories are re-rolled; one comment poster is bound to the run and the lease token; the supervisor is
```

with:

```python
        In order: the pending comments are posted in one flush (a board refusal is a warning and the run goes on) of
        the milestone card, the plan's stories and their subtasks, and on a resume the cards of the recorded run's
        story and subtask rows but `integrate` and `bases`; the stale stories are re-rolled; one comment poster is
        bound to the run and the lease token; the supervisor is
```

Check that the docstring's following line (`built once from \`pre.run_record\` and that poster, ...`) still reads on from "the supervisor is". Keep every line at most 120 characters (ruff's limit).

- [ ] **Step 5: Run the new tests and see them pass**

Run: `uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_comments.py`
Expected: `2 passed`.

- [ ] **Step 6: Run the neighbouring tests that count flushes and warnings**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_milestone_card_ids.py tests/modules/runs/application/services/test_milestone_engine_comments.py tests/modules/runs/application/services/test_milestone_engine_service.py tests/modules/runs/application/services/test_milestone_run_service.py`
Expected: all pass. If an existing test that counts flushes, warnings or failed attempts changes its answer, stop and report it; do not edit it (spec 4.4).

- [ ] **Step 7: Add the README paragraph**

In `README.md`, section "### A running milestone follows its board", after the paragraph that ends at line 822:

```
A card that was built again and edited again gets its own review comment. A card whose story was canceled while the
card was built gets a comment and no notice.
```

and before the line starting `**What was on the board when the run started.**`, insert one blank line and this paragraph (so there is one blank line before and after it):

```
A resume also posts the comments its run queued for cards that are no longer in its plan. A comment for a card
deleted since is abandoned after three resumes.
```

- [ ] **Step 8: Lint, architecture and size**

Run: `uv run ruff check` then `uv run xarch check --strict` then `git add -N tests/modules/runs/application/services/test_milestone_engine_comments.py` then `git diff -M --numstat 6b3cd03c -- unlit tests` (the intent-to-add makes the new test file count; without it the numstat leaves the untracked file out)
Expected: ruff and xarch clean; counted lines (code and tests, README not counted) about 105 and under 300. Otherwise stop and report.

- [ ] **Step 9: Commit**

```bash
git add tests/modules/runs/application/services/test_milestone_engine_comments.py unlit/modules/runs/application/services/milestone_engine_service.py README.md
git commit -m "fix(runs): a resume posts the comments its run queued for the cards of its own rows"
```
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 57e871e1 -->
