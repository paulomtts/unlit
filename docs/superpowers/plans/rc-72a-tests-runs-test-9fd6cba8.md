# RC.72a tests(runs): test_run.py (first half) runs the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `test_run` of `tests/modules/runs/application/test_run.py`, with its table `RUN` and the builders it uses, runs the
real code over `wired(...)`, every id kept but three, which are named under `Dropped:`.

**Architecture:** each row's `given` makes a real board, store and repository in the sandbox and answers a `Wired`; the test
calls `Wired.runs.run(when)`, the controller `bootstrap/` builds, and compares the whole answer. Card ids are fixed by
`SPREAD_UUIDS` and the sandbox path by the process, so the table stays a table of plain values. The refused rows the second
half (RC.72b) reads by id stay over the old `Rig`, in a table of their own, `RIGGED_REFUSALS`.

**Tech Stack:** Python 3.13, pytest, `uv`, real `git`, SQLite in the sandbox, `xarch`.

**Spec:** this flow has no spec file. The card (`9fd6cba8`, summarized below) is the spec. It binds the milestone's spec and
plan, which are not in this tree: `git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` and
`git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md`.

Every code block below was run in this worktree before the plan was written: the file's 119 tests pass, three runs in a row,
in about 3.6 s with temporary files in RAM; with the assertion flipped all 44 rows of `test_run` fail; with the whole change
in place `uv run pytest -q` answered 16050 passed in 301 s, and `ruff` and `xarch check --strict` were green.

---

## The card (the spec of this plan)

Card RC.72a, subtask of story "SG Runs onto real code", milestone M09 Real-code tests. Plan: Story G, Task 72, the first card
of its split.

**Deliverable:** every test function from the top of the file through `test_run`, with the table `RUN` and the module-level
builders it uses, runs the real code over `wired(...)`, with its ids kept or named under `Dropped:`. RC.72b migrates from
`test_a_base_exception_propagates_from_run` to the end. Where both halves use a builder, this card adds the wired version
beside the old one under a new name; RC.72b removes the old one. A fake or helper with no user left is deleted with its port
test and its `LEGACY_RUNS` entry. Green on its own.

**Story G rules for each batch:**
- An assertion on a fake's calls or journal becomes an assertion on what the store recorded, what the board holds, what the
  repository holds, or what an edge recorded. (`test_run` has none: it compares the answer alone.)
- A scripted exception of a fake of own code becomes the condition that makes the real code raise it; where no edge reaches
  it, the case is `fake-only`.
- A test over 1 s is reported with where the time goes; a file whose tests average over 150 ms is reported too.

**The migration recipe:** (1) record the ids; (2) read the file; (3) swap the wiring to `wired`, paths under `SANDBOX`;
(4) see each test fail for the right reason; (5) move the assertions off own-code fakes; (6) inject failures at the edge or
as a real condition, else drop the case by name; (7) delete what nothing names; (8) check times, ids and
`tests/architecture`; (9) gates and commit.

**Out of scope:** the second half of this file, but for the name of the table two of its tests read; the other Story G
batches; other modules' tests; `tests/fakes/`; `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`; any change
of `unlit/`.

## Global Constraints

- Tests run real code and fake only the edges (`FakeClock`, `FakeIdSource`, `FakeSleeper`, `FakePolls`, `FakeGitPort`,
  `FakeCommandRunner`, `FakeProcessLauncher`, `FakeProbeRunner`, `FakeDetacher`, `FakeProcesses`, `Mock(spec=Reexec)`);
  disk and SQLite are real, in the sandbox. No fake of `unlit`'s own code is added.
- A test keeps its path, function name and row ids; an id that goes is in the commit body as `Dropped: <id>: ...`.
- No `#` comments in `tests/` (tool directives stay). Docstrings state the contract only.
- `tests/scenario/`, `tests/soak/`, `architecture/unlit/unlit.yaml`, `tests/architecture/test_rules.py` are not edited; no
  guard, gate or existing test is loosened; `guards.dead-code.known` is not extended.
- No test reads or asserts on the wall clock.
- The repository is public: no private name or personal path in code, tests or docs.
- Where the card and the code disagree, the code wins (said in the commit message).
- A card starts no run, never calls `unlit run` or `unlit resume` against the real board, and pushes nothing.
- Gates, all green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Never `pkill`, `killall` or `kill` by pattern; stop a stuck test with `timeout`.

## Review Focus

1. Task edits the workflow refuses, handed to a fresh run: a refusal naming the bad edit, never a traceback. Pinned by rows
   `a card walk whose task edits do not resolve` and `a milestone whose task edits do not resolve`.
2. A run store written by a newer `unlit`: a refusal that says to upgrade. Pinned by row `a run store of a newer unlit`.
3. A repository with no board: the refusal says to run `unlit init`. Pinned by row `a board that is down`.
4. Two stories whose agents write the same file: the milestone still ends `done`, the second story named as resolved. Pinned
   by row `a clean milestone run is reported`.
5. A row that passes because it is refused earlier than its id says: every expected answer is the whole result with its exact
   text, so an earlier refusal is another value. Checked by Step 5's flip.

## What the old givens become

| Old (fake) | New (real) |
|---|---|
| `steps.merges[...] = CLEAN_MERGE` | real merges. `Story 1` and `Story 2` do not depend on each other and both agents write `IMPLEMENTATION.md`, so the merge of `Story 2` conflicts and the resolver finishes it: the report's `resolved` is `[Story 2]`, where the fake said `[]` |
| `start(...)` with no suite | `asked(...)` with `commands=("true",)`: a real walk with no suite and no opt-out escalates |
| `records.claims = (ClaimHolder(...),)`, `records.refusal = LeaseHolder(...)` | `held_by(run, *cards)`: a live lease of this process in the real store, taken at `BEAT`, the clock then moved on to `NOW` |
| `board.down = True` | no board made in `REPO`; the real error type is `ProjectNotFoundError`, where the fake gave `None` |
| `steps.refreshed = RepositoryBusyError(...)` | a folder where the repository's git lock file goes, so the harness refuses the lock |
| `steps.refreshed = WorkflowStepError(...)` | a remote `origin` that is not there |
| `outbox.errors["pending_comments"] = [StoreBusyError]` | a store of a newer schema (`StoreSchemaError`), the same variant. A store busy in truth holds each try for SQLite's 30 s wait and then sleeps, both on the wall clock: the retry is built in `bootstrap/` over no edge |
| `integrate_ends = [SubtaskWalkError]` | a card run with task edits the workflow refuses. An integrate walk carries no edits and no checker, so the real walker never refuses one |
| `integrate_ends = [CheckpointMismatchError]` | a milestone run with the same edits. A fresh run hands the resolver no checkpoint, so none can mismatch |

## File structure

- Modify: `tests/modules/runs/application/test_run.py` (imports; the old constants and builders only `test_run` used go; the
  old refused rows become `RIGGED_REFUSALS`; the new helpers, `RUN` and `test_run`)
- Modify: `docs/project/engine-test-map/test_cli.md` (one note: the row of `am`'s `:2292`)

No file is created and `wired.py` needs nothing new. No fake is deleted: `story_rig.py` and the second half still name them
all, so `LEGACY_RUNS` is unchanged. `helpers.py` stays for the second half.

---

### Task 1: The `Run` table runs the real code

**Files:**
- Modify: `tests/modules/runs/application/test_run.py`
- Modify: `docs/project/engine-test-map/test_cli.md:603`

**Interfaces:**
- Consumes, from `tests/modules/runs/application/wired.py`: `wired(cards=..., uuids=..., directories=..., now=...) -> Wired`,
  `Wired.runs: RunsController`, `.app`, `.fakes`; `CardSeed(title, parent, blocked_by, status)`, `SPREAD_UUIDS`,
  `TASK_PHASES`, `git(repository, *args) -> str`, `blocked_into_a_cycle(w, title, blocker)`; from `tests/fakes/edges.py`:
  `DATA`, `HERE`, `REPO`, `SANDBOX`; from `services/board_seeds.py`: `MILESTONE_TITLE`, `PREFIX`,
  `shape_refusal(milestone, title, *problems) -> str`; from `services/story_rig.py`: `NOW`.
- Produces, for RC.72b: `a_board(*seeds, now=NOW) -> Wired` (for `a_rig` and `a_milestone_rig`), `boarded(*seeds, now=NOW) ->
  Wired` (for `a_bare_rig`), `one_open_milestone() -> Wired` (for `a_one_milestone_board`), `held_by(run_id, *claims)`,
  `asked(target, **changes) -> StartRun` (for `start`), the targets `CARD`, `STORY`, `WHOLE`, the previews `MILESTONE_PLAN`,
  `STORY_PLAN`, `BOARD_PLAN`; and `RUN`, whose rows have the ids `RIGGED_REFUSALS` has, so RC.72b points its two tests back
  at `RUN` and deletes `RIGGED_REFUSALS`.

- [ ] **Step 1: Record the ids**

```bash
mkdir -p /tmp/rc72a-tmp && export TMPDIR=/tmp/rc72a-tmp
uv run pytest --collect-only -q tests/modules/runs/application/test_run.py | grep :: > /tmp/rc72a-before.txt
wc -l < /tmp/rc72a-before.txt
```

Expected: `119`. (`/tmp` is in RAM; on a disk the file is about four times slower.)

- [ ] **Step 2: The imports, the old half and `RIGGED_REFUSALS`**

Save this patch as `/tmp/rc72a-old-half.patch` and run `git apply --recount /tmp/rc72a-old-half.patch`. It changes the
imports, removes what only the old `RUN` used, keeps the 21 refused rows the second half reads as `RIGGED_REFUSALS`, and takes
the old `test_run` away.

```diff
--- a/tests/modules/runs/application/test_run.py
+++ b/tests/modules/runs/application/test_run.py
@@ -4,9 +4,14 @@ controller."""
 import asyncio
 import dataclasses
-from datetime import timedelta
+import os
+import sqlite3
+from collections.abc import Callable, Sequence
+from contextlib import closing
+from datetime import datetime, timedelta
 from pathlib import Path
 
 import pytest
 
+from tests.fakes.edges import DATA, HERE, REPO, SANDBOX
 from tests.modules.runs.application.helpers import controller
 from tests.modules.runs.application.services.board_seeds import (
@@ -31,9 +36,7 @@ from tests.modules.runs.application.services.story_rig import (
     INTEGRATION,
     INTEGRATION_WORKTREE,
-    MILESTONE_CLEAN,
     MILESTONE_RUN_ID,
     NOW,
     ROOT,
-    RUN_ID,
     A,
     B,
@@ -43,8 +46,19 @@ from tests.modules.runs.application.services.story_rig import (
     a_rig,
 )
+from tests.modules.runs.application.wired import (
+    SPREAD_UUIDS,
+    TASK_PHASES,
+    CardSeed,
+    Wired,
+    blocked_into_a_cycle,
+    git,
+    wired,
+)
 from tests.modules.runs.builders import a_plan_id
 from tests.modules.runs.graph_works import Killed
+from unlit.kernel.logic.project_digest import project_digest
 from unlit.modules.runs.application.logic.board_prefix_of import board_prefix_of
 from unlit.modules.runs.application.logic.board_stem import board_stem
+from unlit.modules.runs.application.logic.claim_keys import card_claim
 from unlit.modules.runs.application.logic.integration_order import integration_branch
 from unlit.modules.runs.application.logic.run_id import mint_run_id
@@ -71,4 +85,5 @@ from unlit.modules.runs.contract import (
     RunRefused,
     RunReported,
+    RunResult,
     RunStory,
     SiblingsUnordered,
@@ -83,12 +98,9 @@ from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
 from unlit.modules.runs.domain.errors import (
     BoardLogExistsError,
-    CheckpointMismatchError,
     DetachRefusedError,
-    RecordsRefusedError,
     RepositoryBusyError,
-    SubtaskWalkError,
     WorkflowStepError,
 )
-from unlit.modules.runs.domain.steps import SubtaskDrive, TipMerge
+from unlit.modules.runs.domain.steps import SubtaskDrive
 
 C, D = a_plan_id(3), a_plan_id(4)
@@ -98,8 +110,5 @@ DEEP = a_plan_id(111)
 OTHER_RUN = "20260930T075900Z-0000beef"
 BEAT = NOW - timedelta(seconds=12.9)
-CONFLICT = TipMerge(conflict=True, already_merged=False, files=("src/app.py",))
 CARD_RUN_ID = mint_run_id(A1, NOW)
-M1_RUN_ID = mint_run_id(M1, NOW)
-NOTHING_OPEN = {"ok": True, "board": True, "levels": [], "milestones": []}
 WEAK = "isolation: none (bwrap and unshare are unavailable): agents can signal the engine"
 
@@ -114,27 +123,4 @@ def m1_tip(rig: Rig, branch_prefix: str | None = None) -> str:
 
 
-CARD_DONE = {
-    "run_id": CARD_RUN_ID,
-    "card_id": A1,
-    "story_id": A,
-    "branch": A1_BRANCH,
-    "base_branch": "main",
-    "worktree": str(worktree_for(ROOT, A1_BRANCH)),
-    "status": "done",
-    "failed_phase": None,
-    "detail": None,
-    "skipped": [],
-    "warnings": [],
-}
-STORY_DONE = {
-    "done": True,
-    "run_id": RUN_ID,
-    "levels": [{"level": 0, "stories": [A]}],
-    "completed": [A1, A2],
-    "tips": [{"story": A, "tip": A2_BRANCH}],
-    "warnings": [],
-}
-
-
 def a_one_milestone_board(branch_prefix: str | None = None) -> Rig:
     rig = a_bare_rig()
@@ -144,27 +130,4 @@ def a_one_milestone_board(branch_prefix: str | None = None) -> Rig:
 
 
-def board_done(rig: Rig, branch_prefix: str | None = None) -> dict[str, object]:
-    tip = m1_tip(rig, branch_prefix)
-    integration = integration_branch(m1_prefix(branch_prefix))
-    report = {
-        "done": True,
-        "run_id": M1_RUN_ID,
-        "levels": [{"level": 0, "stories": [a_plan_id(51)]}],
-        "completed": [S1],
-        "tips": [{"story": a_plan_id(51), "tip": tip}],
-        "warnings": [],
-        "integrated": {
-            "branch": integration, "worktree": str(worktree_for(ROOT, integration)), "merged": [a_plan_id(51)],
-            "resolved": [],
-        },
-    }
-    return {
-        "ok": True,
-        "board": True,
-        "levels": [{"level": 0, "milestones": [M1]}],
-        "milestones": [{"milestone_id": M1, "status": "done", **report}],
-    }
-
-
 A_ROW = {
     "story": A,
@@ -197,44 +160,4 @@ STORY_PREVIEW = {
     "integrate": None,
 }
-DETACHED_DRY_RUN = "a dry run writes nothing and cannot be detached"
-CARD_DRY_RUN = "a dry run previews a milestone, a story or the board and does not apply to a card"
-
-
-def board_previewed(rig: Rig, branch_prefix: str | None = None) -> dict[str, object]:
-    tip = m1_tip(rig, branch_prefix)
-    integration = integration_branch(m1_prefix(branch_prefix))
-    plan = {
-        "max_concurrent": 1,
-        "levels": [{"level": 0, "concurrent": 1, "stories": [{
-            "story": a_plan_id(51), "title": "Story 51", "root": "main", "subtasks": [
-                {"id": S1, "title": "Story 51 subtask 1", "status": "todo", "branch": tip, "base": "main"},
-            ],
-        }]}],
-        "already_done": [],
-        "integrate": {
-            "branch": integration, "worktree": str(worktree_for(ROOT, integration)),
-            "order": [{"story": a_plan_id(51), "tip": tip}],
-        },
-    }
-    return {
-        "board": True,
-        "max_concurrent": 1,
-        "levels": [{"level": 0, "milestones": [{
-            "milestone_id": M1, "title": "Milestone 901", "branch_prefix": m1_prefix(branch_prefix),
-            "base_branch": "main", "plan": plan,
-        }]}],
-    }
-
-
-def handed(run_id: str) -> dict[str, object]:
-    return {"run_id": run_id, "pid": 4242, "log": f"/data/runs/{run_id}/run.log", "detached": True}
-
-
-def board_handed(levels: list[dict[str, object]]) -> dict[str, object]:
-    stem = board_stem(NOW, ROOT)
-    return {
-        "board": True, "detached": True, "pid": 4242, "log": f"/data/boards/{stem}.log",
-        "report": f"/data/boards/{stem}.report.json", "levels": levels,
-    }
 
 
@@ -315,10 +238,4 @@ def a_board_that_is_down() -> Rig:
 
 
-def a_busy_store() -> Rig:
-    rig = a_milestone_rig()
-    rig.outbox.errors["pending_comments"] = [RecordsRefusedError("StoreBusyError", "the store is busy")]
-    return rig
-
-
 def a_busy_repository() -> Rig:
     rig = a_milestone_rig()
@@ -333,11 +250,4 @@ def a_failed_fetch() -> Rig:
 
 
-def an_integrate_walk_ending(error: Exception) -> Rig:
-    rig = a_milestone_rig()
-    rig.steps.merges[A2_BRANCH] = CONFLICT
-    rig.integrate_ends.append(error)
-    return rig
-
-
 def start(target: RunCard | RunStory | RunMilestone | RunBoard, **changes: object) -> StartRun:
     given: dict[str, object] = {"root": ROOT, "base_branch": "main"}
@@ -382,32 +292,5 @@ MISSHAPEN_MILESTONE = shape_refusal(MILESTONE, MILESTONE_TITLE, shape_problem(3,
 MISSHAPEN_BOARD = shape_refusal(M1, "Milestone 901", shape_problem(51, "deep card"))
 
-RUN = [
-    pytest.param(a_rig, start(RunCard(A1, PREFIX)), RunReported(CARD_DONE), id="a clean card run is reported"),
-    pytest.param(a_rig, start(RunStory(A, PREFIX)), RunReported(STORY_DONE), id="a clean story run is reported"),
-    pytest.param(a_milestone_rig, start(MILESTONE_RUN), RunReported(MILESTONE_CLEAN),
-                 id="a clean milestone run is reported"),
-    pytest.param(a_bare_rig, start(RunBoard()), RunReported(NOTHING_OPEN),
-                 id="a board with nothing open is reported"),
-    pytest.param(a_one_milestone_board, start(RunBoard()), RunReported(board_done(a_one_milestone_board())),
-                 id="a board run with one milestone done is reported"),
-    pytest.param(a_rig, start(RunCard(A1, PREFIX), detach=True), RunDetached(handed(CARD_RUN_ID)),
-                 id="a detached card run is handed off"),
-    pytest.param(a_rig, start(RunStory(A, PREFIX), detach=True), RunDetached(handed(RUN_ID)),
-                 id="a detached story run is handed off"),
-    pytest.param(a_milestone_rig, start(MILESTONE_RUN, detach=True), RunDetached(handed(MILESTONE_RUN_ID)),
-                 id="a detached milestone run is handed off"),
-    pytest.param(a_one_milestone_board, start(RunBoard(), detach=True),
-                 RunDetached(board_handed([{"level": 0, "milestones": [M1]}])),
-                 id="a detached board run is handed off"),
-    pytest.param(a_bare_rig, start(RunBoard(), detach=True), RunDetached(board_handed([])),
-                 id="a detached board with nothing open is handed off"),
-    pytest.param(a_milestone_rig, start(MILESTONE_RUN, dry_run=True), RunPreviewed(MILESTONE_PREVIEW),
-                 id="a milestone is previewed"),
-    pytest.param(a_rig, start(RunStory(A, PREFIX), dry_run=True), RunPreviewed(STORY_PREVIEW), id="a story is previewed"),
-    pytest.param(a_one_milestone_board, start(RunBoard(), dry_run=True),
-                 RunPreviewed(board_previewed(a_one_milestone_board())), id="a board is previewed"),
-    pytest.param(a_milestone_rig, start(MILESTONE_RUN, dry_run=True, detach=True), RunRefused(DETACHED_DRY_RUN),
-                 id="a detached dry run is refused"),
-    pytest.param(a_rig, start(RunCard(A1, PREFIX), dry_run=True), RunRefused(CARD_DRY_RUN), id="a card dry run is refused"),
+RIGGED_REFUSALS = [
     pytest.param(a_rig, start(RunStory("no such story", PREFIX)),
                  StoryNotFound('no story card matching "no such story" — stories are: Story 1, Story 2'),
@@ -450,6 +333,4 @@ RUN = [
     pytest.param(a_board_that_is_down, start(MILESTONE_RUN), BoardFailed("the board is down", None),
                  id="a board that is down"),
-    pytest.param(a_busy_store, start(MILESTONE_RUN),
-                 RecordsRefused("StoreBusyError", "the store is busy"), id="a busy run store"),
     pytest.param(a_busy_repository, start(MILESTONE_RUN),
                  RepositoryBusy(str(ROOT), f"the git lock of {ROOT} is held by another holder"),
@@ -457,28 +338,6 @@ RUN = [
     pytest.param(a_failed_fetch, start(MILESTONE_RUN), WorkflowStepFailed("fatal: could not fetch origin"),
                  id="a failed fetch"),
-    pytest.param(lambda: an_integrate_walk_ending(SubtaskWalkError("the workflow refused the walk")),
-                 start(MILESTONE_RUN), WalkFailed("the workflow refused the walk"), id="a refused integrate walk"),
-    pytest.param(lambda: an_integrate_walk_ending(CheckpointMismatchError("saved under another digest")),
-                 start(MILESTONE_RUN), CheckpointMismatched("saved under another digest"),
-                 id="a mismatched integrate checkpoint"),
-    pytest.param(lambda: a_one_milestone_board("sprint9"), start(RunBoard("sprint9")),
-                 RunReported(board_done(a_one_milestone_board("sprint9"), "sprint9")),
-                 id="a-board-prefix-is-derived-per-milestone"),
-    pytest.param(a_rig, start(RunCard(A1, PREFIX), isolation_warning=WEAK),
-                 RunReported({**CARD_DONE, "warnings": [WEAK]}), id="an-isolation-warning-ends-a-reported-run"),
-    pytest.param(a_rig, start(RunCard(A1, PREFIX), detach=True, isolation_warning=WEAK),
-                 RunDetached({**handed(CARD_RUN_ID), "warnings": [WEAK]}),
-                 id="an-isolation-warning-ends-a-detached-hand-off"),
-    pytest.param(a_milestone_rig, start(MILESTONE_RUN, dry_run=True, isolation_warning=WEAK),
-                 RunPreviewed(MILESTONE_PREVIEW), id="a-preview-gets-no-isolation-warning"),
-    pytest.param(a_one_milestone_board, start(RunBoard(), isolation_warning=WEAK),
-                 RunReported({**board_done(a_one_milestone_board()), "warnings": [WEAK]}),
-                 id="a-board-run-s-warning-is-top-level-only"),
 ]
-
-
-@pytest.mark.parametrize("given, when, then", RUN)
-def test_run(given, when, then):
-    assert controller(given()).run(when) == then
+"""The refused runs over a `Rig`: what is given, the run asked for and its answer."""
 
 
@@ -528,10 +387,10 @@ REFUSED_BEFORE_THE_HAND_OFF = [
     "a misshapen board milestone",
 ]
-"""The ids of the `RUN` rows whose refusal comes before anything is opened or detached."""
+"""The ids of the `RIGGED_REFUSALS` rows whose refusal comes before anything is opened or detached."""
 
 
 @pytest.mark.parametrize("row", REFUSED_BEFORE_THE_HAND_OFF)
 def test_a_refusal_is_the_same_with_or_without_detach(row):
-    given, when, then = next(each.values for each in RUN if each.id == row)
+    given, when, then = next(each.values for each in RIGGED_REFUSALS if each.id == row)
     rig = given()
 
@@ -576,10 +435,10 @@ REFUSED_ALIKE_BY_A_DRY_RUN = [
     "a misshapen board milestone",
 ]
-"""The ids of the `RUN` rows whose refusal a preview of the same target gives too."""
+"""The ids of the `RIGGED_REFUSALS` rows whose refusal a preview of the same target gives too."""
 
 
 @pytest.mark.parametrize("row", REFUSED_ALIKE_BY_A_DRY_RUN)
 def test_a_refusal_is_the_same_with_or_without_dry_run(row):
-    given, when, then = next(each.values for each in RUN if each.id == row)
+    given, when, then = next(each.values for each in RIGGED_REFUSALS if each.id == row)
     rig = given()
 
```

- [ ] **Step 3: The new helpers**

Put this block between the docstring that ends `RIGGED_REFUSALS` and `def test_a_base_exception_propagates_from_run():`, two
blank lines from each.

```python
def card(n: int) -> str:
    """The id of the `n`th card of a board `wired` makes over `SPREAD_UUIDS`, whose first id the board itself takes."""
    return str(SPREAD_UUIDS[n])


def branch(n: int, title: str, prefix: str = PREFIX) -> str:
    """The branch of the open subtask `title`, the `n`th card of its board, under `prefix`."""
    return subtask_branch(prefix, SubtaskPlan(card(n), title, "todo"))


def open_prefix(branch_prefix: str | None = None) -> str:
    """The prefix a board run given `branch_prefix` derives for `Milestone 901`, the second card of its board."""
    return board_prefix_of(branch_prefix)(CardNode(id=card(2), title="Milestone 901", status="todo"))


def worktree(name: str) -> str:
    return str(worktree_for(REPO, name))


MILESTONE_CARD, STORY_1, STORY_1_FIRST, STORY_1_SECOND, STORY_2, STORY_2_FIRST = (card(n) for n in range(1, 7))
"""The ids of the cards of `a_board`, in order; `card(7)` is the first one it is given after them."""
FIRST_BRANCH, STORY_1_TIP = branch(3, "Story 1 subtask 1"), branch(4, "Story 1 subtask 2")
STORY_2_TIP = branch(6, "Story 2 subtask 1")
M_901, STORY_51, STORY_51_FIRST = card(2), card(3), card(4)
"""The ids of `Milestone 901`, its story and its subtask on the board of `one_open_milestone`."""
CARD_RUN, STORY_RUN, WHOLE_RUN, RUN_901 = (
    mint_run_id(each, NOW) for each in (STORY_1_FIRST, STORY_1, MILESTONE_CARD, M_901)
)
PID = 4242
"""The pid `FakeDetacher` gives a child."""
UNRESOLVED = {"name": "task", "remove": ["no-such-step"]}
"""Task edits the workflow refuses: they remove a step it does not have."""
GIT_LOCK = DATA / "unlit" / "locks" / f"{project_digest(REPO)}.git.lock"
STORE = DATA / "unlit" / "runs.db"
NO_ORIGIN = SANDBOX / "missing.git"


def tip_901(branch_prefix: str | None = None) -> str:
    return branch(4, "Story 51 subtask 1", open_prefix(branch_prefix))


WORKTREES = [worktree(name) for name in (
    FIRST_BRANCH, STORY_1_TIP, STORY_2_TIP, integration_branch(PREFIX),
    *(name for given in (None, "sprint9") for name in (tip_901(given), integration_branch(open_prefix(given)))),
)]
"""The worktrees a clean run of any row cuts."""


def a_story(title: str, *, under: str = MILESTONE_TITLE, subtasks: int = 1, blocked_by: str | None = None) -> list[CardSeed]:
    """The seeds of the story `title` of the milestone `under`, blocked by the card `blocked_by` names, with its
    subtasks `<title> subtask <k>`, each blocked by the one before it."""
    return [
        CardSeed(title, parent=under, blocked_by=[] if blocked_by is None else [blocked_by]),
        *(CardSeed(f"{title} subtask {k}", parent=title, blocked_by=[f"{title} subtask {k - 1}"] if k > 1 else [])
          for k in range(1, subtasks + 1)),
    ]


def boarded(*seeds: CardSeed, now: datetime = NOW) -> Wired:
    """The program at `now` over `REPO` with the milestone `MILESTONE_TITLE` and then `seeds` on its board, each card
    with its own short id, and the worktrees of `WORKTREES` held; `REPO` is located."""
    w = wired(cards=[CardSeed(MILESTONE_TITLE), *seeds], uuids=SPREAD_UUIDS, directories=WORKTREES, now=now)
    w.app.ports.runs.records.locate(REPO)
    return w


def a_board(*seeds: CardSeed, now: datetime = NOW) -> Wired:
    """`boarded` with `Story 1` of two subtasks and `Story 2` of one, then `seeds`."""
    return boarded(*a_story("Story 1", subtasks=2), *a_story("Story 2"), *seeds, now=now)


def a_milestone(n: int, story: int, blocked_by: Sequence[str] = ()) -> list[CardSeed]:
    """The seeds of `Milestone <n>`, blocked by the milestones `blocked_by` names, with `Story <story>` and its one
    subtask."""
    return [
        CardSeed(f"Milestone {n}", blocked_by=blocked_by), *a_story(f"Story {story}", under=f"Milestone {n}"),
    ]


def one_open_milestone() -> Wired:
    """`MILESTONE_TITLE` with no story, so nothing of it is open, and `Milestone 901`."""
    return boarded(*a_milestone(901, 51))


def held_by(run_id: str, *claims: str) -> Callable[[], Wired]:
    """`a_board` at `NOW` with the run `run_id` live in this process on the cards `claims`, its last heartbeat at
    `BEAT`."""

    def given() -> Wired:
        w = a_board(now=BEAT)
        records = w.app.ports.runs.records
        with records.hold(run_id, tuple(card_claim(each) for each in claims)) as token:
            records.hand_off(token)
        w.fakes.clock.advance((NOW - BEAT).total_seconds())
        return w

    return given


def stories_in_a_cycle() -> Wired:
    w = a_board(*a_story("Story 3"), *a_story("Story 4", blocked_by="Story 3"))
    blocked_into_a_cycle(w, "Story 3", "Story 4")
    return w


def milestones_in_a_cycle() -> Wired:
    w = boarded(*a_milestone(901, 51), *a_milestone(902, 52, ["Milestone 901"]))
    blocked_into_a_cycle(w, "Milestone 901", "Milestone 902")
    return w


def a_store_of_a_newer_unlit() -> Wired:
    w = a_board()
    with closing(sqlite3.connect(STORE)) as connection:
        connection.execute("PRAGMA user_version = 1000")
    return w


def a_git_lock_that_is_refused() -> Wired:
    """`a_board` with a folder where `REPO`'s git lock file goes, so no take of it succeeds."""
    w = a_board()
    GIT_LOCK.unlink(missing_ok=True)
    GIT_LOCK.mkdir(parents=True)
    return w


def an_origin_that_is_gone() -> Wired:
    w = a_board()
    git(REPO, "remote", "add", "origin", str(NO_ORIGIN))
    return w


def asked(target: RunCard | RunStory | RunMilestone | RunBoard, **changes: object) -> StartRun:
    """A run of `target` in `REPO` from `main`, verified by `true`, its fields updated with `changes`."""
    given: dict[str, object] = {"root": REPO, "base_branch": "main", "commands": ("true",)}
    given.update(changes)
    return StartRun(target, **given)


CARD, STORY = RunCard(STORY_1_FIRST, PREFIX), RunStory(STORY_1, PREFIX)
WHOLE = RunMilestone(MILESTONE_CARD, PREFIX)
NOTHING_OPEN = {"ok": True, "board": True, "levels": [], "milestones": []}
CARD_REPORT = {
    "run_id": CARD_RUN,
    "card_id": STORY_1_FIRST,
    "story_id": STORY_1,
    "branch": FIRST_BRANCH,
    "base_branch": "main",
    "worktree": worktree(FIRST_BRANCH),
    "status": "done",
    "failed_phase": None,
    "detail": None,
    "skipped": [],
    "warnings": [],
}
STORY_REPORT = {
    "done": True,
    "run_id": STORY_RUN,
    "levels": [{"level": 0, "stories": [STORY_1]}],
    "completed": [STORY_1_FIRST, STORY_1_SECOND],
    "tips": [{"story": STORY_1, "tip": STORY_1_TIP}],
    "warnings": [],
}
MILESTONE_REPORT = {
    "done": True,
    "run_id": WHOLE_RUN,
    "levels": [{"level": 0, "stories": [STORY_1, STORY_2]}],
    "completed": [STORY_1_FIRST, STORY_1_SECOND, STORY_2_FIRST],
    "tips": [{"story": STORY_1, "tip": STORY_1_TIP}, {"story": STORY_2, "tip": STORY_2_TIP}],
    "warnings": [],
    "integrated": {
        "branch": integration_branch(PREFIX), "worktree": worktree(integration_branch(PREFIX)),
        "merged": [STORY_1, STORY_2], "resolved": [STORY_2],
    },
}
"""The report of a clean run of `a_board`'s milestone: the agents of both stories write `IMPLEMENTATION.md`, so the
resolver finishes the merge of `Story 2`."""


def board_report(branch_prefix: str | None = None) -> dict[str, object]:
    """The report of a clean board run of `one_open_milestone`, given `branch_prefix`."""
    integration = integration_branch(open_prefix(branch_prefix))
    return {
        "ok": True,
        "board": True,
        "levels": [{"level": 0, "milestones": [M_901]}],
        "milestones": [{
            "milestone_id": M_901,
            "status": "done",
            "done": True,
            "run_id": RUN_901,
            "levels": [{"level": 0, "stories": [STORY_51]}],
            "completed": [STORY_51_FIRST],
            "tips": [{"story": STORY_51, "tip": tip_901(branch_prefix)}],
            "warnings": [],
            "integrated": {
                "branch": integration, "worktree": worktree(integration), "merged": [STORY_51], "resolved": [],
            },
        }],
    }


def subtask_row(card_id: str, title: str, name: str, base: str) -> dict[str, str]:
    return {"id": card_id, "title": title, "status": "todo", "branch": name, "base": base}


STORY_1_ROW = {"story": STORY_1, "title": "Story 1", "root": "main", "subtasks": [
    subtask_row(STORY_1_FIRST, "Story 1 subtask 1", FIRST_BRANCH, "main"),
    subtask_row(STORY_1_SECOND, "Story 1 subtask 2", STORY_1_TIP, FIRST_BRANCH),
]}
STORY_2_ROW = {"story": STORY_2, "title": "Story 2", "root": "main", "subtasks": [
    subtask_row(STORY_2_FIRST, "Story 2 subtask 1", STORY_2_TIP, "main"),
]}
STORY_51_ROW = {"story": STORY_51, "title": "Story 51", "root": "main", "subtasks": [
    subtask_row(STORY_51_FIRST, "Story 51 subtask 1", tip_901(), "main"),
]}


def a_plan(*rows: dict[str, object], integrate: dict[str, object] | None) -> dict[str, object]:
    """The preview of one level holding the stories `rows`, one at a time, then `integrate`."""
    return {
        "max_concurrent": 1, "levels": [{"level": 0, "concurrent": 1, "stories": list(rows)}], "already_done": [],
        "integrate": integrate,
    }


def integrating(prefix: str, *tips: tuple[str, str]) -> dict[str, object]:
    """The integrate step of a preview under `prefix`, merging each `(story, tip)` of `tips` in order."""
    name = integration_branch(prefix)
    return {"branch": name, "worktree": worktree(name), "order": [{"story": story, "tip": tip} for story, tip in tips]}


STORY_PLAN = a_plan(STORY_1_ROW, integrate=None)
MILESTONE_PLAN = a_plan(
    STORY_1_ROW, STORY_2_ROW, integrate=integrating(PREFIX, (STORY_1, STORY_1_TIP), (STORY_2, STORY_2_TIP)),
)
BOARD_PLAN = {
    "board": True,
    "max_concurrent": 1,
    "levels": [{"level": 0, "milestones": [{
        "milestone_id": M_901, "title": "Milestone 901", "branch_prefix": open_prefix(), "base_branch": "main",
        "plan": a_plan(STORY_51_ROW, integrate=integrating(open_prefix(), (STORY_51, tip_901()))),
    }]}],
}


def hand_off(run_id: str) -> dict[str, object]:
    return {"run_id": run_id, "pid": PID, "log": str(DATA / "unlit" / "runs" / run_id / "run.log"), "detached": True}


def board_hand_off(*levels: dict[str, object]) -> dict[str, object]:
    files = DATA / "unlit" / "boards" / board_stem(NOW, REPO)
    return {
        "board": True, "detached": True, "pid": PID, "log": f"{files}.log", "report": f"{files}.report.json",
        "levels": list(levels),
    }


DETACHED_DRY_RUN = "a dry run writes nothing and cannot be detached"
CARD_DRY_RUN = "a dry run previews a milestone, a story or the board and does not apply to a card"
NO_BOARD = f"no registered project at or above {REPO}; run `unlit init` there"


def driven(card_id: str) -> str:
    """The refusal of a run whose card `card_id` `OTHER_RUN` claims."""
    return (
        f"card {card_id} is being driven by run {OTHER_RUN} (pid {os.getpid()} on {HERE}, heartbeat 12s ago); wait for"
        f" it, or `unlit pause {OTHER_RUN}`"
    )


STILL_RUNNING = (
    f"run {WHOLE_RUN} is still running in pid {os.getpid()} on {HERE} (heartbeat 12s ago); wait for it to exit, or"
    f" `unlit status {WHOLE_RUN}`"
)
BEHIND_STORY_1 = (
    f'story "Story 3" ({card(7)}) is blocked by "Story 1" ({STORY_1}) — run them first, or run the milestone'
)
BEHIND_TWO = (
    f"milestone {card(8)} is blocked by 2 milestones that are not landed ({card(2)}, {card(5)}); a milestone stacks on"
    " at most one: chain them (A <- B <- C)"
)
NO_PARENT = (
    f"card {MILESTONE_CARD} ({MILESTONE_TITLE!r}) has no parent card; `run --card` drives a subtask of a story, and the"
    " story is what every run record is keyed by"
)
A_STORY_CARD = (
    f'card shape: card "Story 1" ({STORY_1}) is a story of milestone "{MILESTONE_TITLE}" ({MILESTONE_CARD}), not a'
    " subtask — `run --card` drives a subtask of a story; run it with `unlit run --story`, or give the card a story for a"
    " parent"
)
UNDER_A_SUBTASK = (
    f'card shape: card "Deep card" ({card(7)}) sits under subtask "Story 1 subtask 1" ({STORY_1_FIRST})'
    " — `run --card` drives a subtask of a story; move the card under a story and run again"
)
NO_SUBTASK = shape_refusal(MILESTONE_CARD, MILESTONE_TITLE, f'story "Story 3" ({card(7)}) has no subtask')
UNCHAINED = shape_refusal(
    MILESTONE_CARD, MILESTONE_TITLE,
    f'subtask "Story 3 subtask 2" ({card(9)}) of story "Story 3" ({card(7)}) is not blocked by "Story 3 subtask 1"'
    f" ({card(8)}), the subtask before it",
)
TOO_DEEP = shape_refusal(
    M_901, "Milestone 901",
    f'card "Deep card" ({card(5)}) sits under subtask "Story 51 subtask 1" ({STORY_51_FIRST})',
)
NEWER_STORE = (
    f"{STORE} has schema version 1000, but this unlit only knows schema version 1: this unlit is older than the database."
    " Upgrade unlit; nothing has been changed"
)
REFUSED_LOCK = f"IsADirectoryError: [Errno 21] Is a directory: '{GIT_LOCK}'"
FAILED_FETCH = (
    f"fatal: '{NO_ORIGIN}' does not appear to be a git repository\nfatal: Could not read from remote repository.\n\nPlease"
    " make sure you have the correct access rights\nand the repository exists."
    f" (argv=['-C', '{REPO}', 'fetch', 'origin'], exit_code=128)"
)
NO_SUCH_STEP = f"remove[0]: names no built-in step; they are: {', '.join(TASK_PHASES)}"
UNRESOLVED_WALK = f"the run's recorded flow no longer resolves: {NO_SUCH_STEP}"
UNRESOLVED_RUN = (
    f"the workflow run '{WHOLE_RUN}' recorded no longer resolves ({NO_SUCH_STEP}); start new work with unlit run --milestone"
)
```

- [ ] **Step 4: The table and its test**

Put this block right after Step 3's, one blank line after `UNRESOLVED_RUN`, and two blank lines before
`def test_a_base_exception_propagates_from_run():`.

```python
RUN = [
    pytest.param(a_board, asked(CARD), RunReported(CARD_REPORT), id="a clean card run is reported"),
    pytest.param(a_board, asked(STORY), RunReported(STORY_REPORT), id="a clean story run is reported"),
    pytest.param(a_board, asked(WHOLE), RunReported(MILESTONE_REPORT), id="a clean milestone run is reported"),
    pytest.param(boarded, asked(RunBoard()), RunReported(NOTHING_OPEN), id="a board with nothing open is reported"),
    pytest.param(one_open_milestone, asked(RunBoard()), RunReported(board_report()),
                 id="a board run with one milestone done is reported"),
    pytest.param(a_board, asked(CARD, detach=True), RunDetached(hand_off(CARD_RUN)),
                 id="a detached card run is handed off"),
    pytest.param(a_board, asked(STORY, detach=True), RunDetached(hand_off(STORY_RUN)),
                 id="a detached story run is handed off"),
    pytest.param(a_board, asked(WHOLE, detach=True), RunDetached(hand_off(WHOLE_RUN)),
                 id="a detached milestone run is handed off"),
    pytest.param(one_open_milestone, asked(RunBoard(), detach=True),
                 RunDetached(board_hand_off({"level": 0, "milestones": [M_901]})), id="a detached board run is handed off"),
    pytest.param(boarded, asked(RunBoard(), detach=True), RunDetached(board_hand_off()),
                 id="a detached board with nothing open is handed off"),
    pytest.param(a_board, asked(WHOLE, dry_run=True), RunPreviewed(MILESTONE_PLAN), id="a milestone is previewed"),
    pytest.param(a_board, asked(STORY, dry_run=True), RunPreviewed(STORY_PLAN), id="a story is previewed"),
    pytest.param(one_open_milestone, asked(RunBoard(), dry_run=True), RunPreviewed(BOARD_PLAN), id="a board is previewed"),
    pytest.param(a_board, asked(WHOLE, dry_run=True, detach=True), RunRefused(DETACHED_DRY_RUN),
                 id="a detached dry run is refused"),
    pytest.param(a_board, asked(CARD, dry_run=True), RunRefused(CARD_DRY_RUN), id="a card dry run is refused"),
    pytest.param(a_board, asked(RunStory("no such story", PREFIX)),
                 StoryNotFound('no story card matching "no such story" — stories are: Story 1, Story 2'),
                 id="an unknown story"),
    pytest.param(lambda: a_board(*a_story("Story 3", blocked_by="Story 1")), asked(RunStory(card(7), PREFIX)),
                 StoryBlocked(card(7), (STORY_1,), BEHIND_STORY_1), id="a story behind an open blocker"),
    pytest.param(a_board, asked(RunMilestone("no such milestone", PREFIX)),
                 MilestoneNotFound(f'no milestone card matching "no such milestone" — root cards are: {MILESTONE_TITLE}'),
                 id="an unknown milestone"),
    pytest.param(stories_in_a_cycle, asked(WHOLE),
                 SiblingsUnordered(
                     f"census: 2 card(s) could not be ordered — cyclic blocked_by among siblings: {card(7)}, {card(9)}",
                 ), id="stories that block each other"),
    pytest.param(milestones_in_a_cycle, asked(RunBoard()),
                 BlockerCycle(f"dag: dependency cycle among milestones #{card(2)}, #{card(5)}"),
                 id="milestones that block each other"),
    pytest.param(
        lambda: boarded(
            *a_milestone(901, 51), *a_milestone(902, 52), *a_milestone(903, 53, ["Milestone 901", "Milestone 902"]),
        ),
        asked(RunBoard()), MilestoneBlockers(BEHIND_TWO), id="a milestone behind two open milestones",
    ),
    pytest.param(lambda: a_board(*a_story("Story 3", subtasks=0)), asked(RunStory(card(7), PREFIX)),
                 RunRefused(NO_SUBTASK, "CardShapeError"), id="a misshapen story"),
    pytest.param(lambda: a_board(*a_story("Story 3"), CardSeed("Story 3 subtask 2", parent="Story 3")), asked(WHOLE),
                 RunRefused(UNCHAINED, "CardShapeError"), id="a misshapen milestone"),
    pytest.param(lambda: boarded(*a_milestone(901, 51), CardSeed("Deep card", parent="Story 51 subtask 1")),
                 asked(RunBoard()), RunRefused(TOO_DEEP, "CardShapeError"), id="a misshapen board milestone"),
    pytest.param(a_board, asked(RunMilestone(MILESTONE_CARD, PREFIX, max_concurrent=0)),
                 RunRefused("max_concurrent must be at least 1, got 0"), id="milestone-bound-zero"),
    pytest.param(boarded, asked(RunBoard(), base_branch=""), RunRefused("a board run needs a base branch"),
                 id="board-blank-base"),
    pytest.param(a_board, asked(CARD, root=Path("repo")),
                 RunRefused("preflight needs an absolute root, got PosixPath('repo')"), id="relative-root"),
    pytest.param(a_board, asked(RunCard(MILESTONE_CARD, PREFIX)), ParentlessCard(NO_PARENT), id="a card with no parent"),
    pytest.param(a_board, asked(RunCard(STORY_1, PREFIX)), RunRefused(A_STORY_CARD, "CardShapeError"),
                 id="a card run of a story"),
    pytest.param(lambda: a_board(CardSeed("Deep card", parent="Story 1 subtask 1")), asked(RunCard(card(7), PREFIX)),
                 RunRefused(UNDER_A_SUBTASK, "CardShapeError"), id="a card run of a card below a subtask"),
    pytest.param(held_by(OTHER_RUN, STORY_1_FIRST), asked(CARD),
                 Claimed(card_claim(STORY_1_FIRST), OTHER_RUN, driven(STORY_1_FIRST)), id="a card another run claims"),
    pytest.param(held_by(OTHER_RUN, MILESTONE_CARD), asked(WHOLE),
                 Claimed(card_claim(MILESTONE_CARD), OTHER_RUN, driven(MILESTONE_CARD)),
                 id="a milestone another run claims"),
    pytest.param(held_by(WHOLE_RUN), asked(WHOLE), RunIsLive(WHOLE_RUN, STILL_RUNNING),
                 id="a run another live process holds"),
    pytest.param(wired, asked(WHOLE), BoardFailed(NO_BOARD, "ProjectNotFoundError"), id="a board that is down"),
    pytest.param(a_store_of_a_newer_unlit, asked(WHOLE), RecordsRefused("StoreSchemaError", NEWER_STORE),
                 id="a run store of a newer unlit"),
    pytest.param(a_git_lock_that_is_refused, asked(WHOLE), RepositoryBusy(str(REPO), REFUSED_LOCK),
                 id="a busy repository"),
    pytest.param(an_origin_that_is_gone, asked(WHOLE), WorkflowStepFailed(FAILED_FETCH), id="a failed fetch"),
    pytest.param(a_board, asked(CARD, task_edits=UNRESOLVED), WalkFailed(UNRESOLVED_WALK),
                 id="a card walk whose task edits do not resolve"),
    pytest.param(a_board, asked(WHOLE, task_edits=UNRESOLVED), CheckpointMismatched(UNRESOLVED_RUN),
                 id="a milestone whose task edits do not resolve"),
    pytest.param(one_open_milestone, asked(RunBoard("sprint9")), RunReported(board_report("sprint9")),
                 id="a-board-prefix-is-derived-per-milestone"),
    pytest.param(a_board, asked(CARD, isolation_warning=WEAK), RunReported({**CARD_REPORT, "warnings": [WEAK]}),
                 id="an-isolation-warning-ends-a-reported-run"),
    pytest.param(a_board, asked(CARD, detach=True, isolation_warning=WEAK),
                 RunDetached({**hand_off(CARD_RUN), "warnings": [WEAK]}),
                 id="an-isolation-warning-ends-a-detached-hand-off"),
    pytest.param(a_board, asked(WHOLE, dry_run=True, isolation_warning=WEAK), RunPreviewed(MILESTONE_PLAN),
                 id="a-preview-gets-no-isolation-warning"),
    pytest.param(one_open_milestone, asked(RunBoard(), isolation_warning=WEAK),
                 RunReported({**board_report(), "warnings": [WEAK]}), id="a-board-run-s-warning-is-top-level-only"),
]


@pytest.mark.parametrize("given, when, then", RUN)
def test_run(given: Callable[[], Wired], when: StartRun, then: RunResult):
    assert given().runs.run(when) == then
```

- [ ] **Step 5: See every row fail, for the right reason**

```bash
sed -i 's/assert given().runs.run(when) == then/assert given().runs.run(when) != then/' tests/modules/runs/application/test_run.py
uv run pytest -q tests/modules/runs/application/test_run.py | tail -1
```

Expected: `44 failed, 75 passed`: each of the 44 rows reaches the very answer its id names. Put the assertion back:

```bash
sed -i 's/assert given().runs.run(when) != then/assert given().runs.run(when) == then/' tests/modules/runs/application/test_run.py
```

- [ ] **Step 6: Run the file**

Run: `uv run pytest -q --durations=10 tests/modules/runs/application/test_run.py`
Expected: `119 passed` in about 4 s, none over 1 s (slowest about 0.35 s, `a clean milestone run is reported`: three task
walks and a resolver).

- [ ] **Step 7: The ids and the map**

```bash
uv run pytest --collect-only -q tests/modules/runs/application/test_run.py | grep :: > /tmp/rc72a-after.txt
diff /tmp/rc72a-before.txt /tmp/rc72a-after.txt
```

Expected: exactly three ids gone (`a busy run store`, `a refused integrate walk`, `a mismatched integrate checkpoint`) and
three new (`a run store of a newer unlit`, `a card walk whose task edits do not resolve`, `a milestone whose task edits do not
resolve`).

In `docs/project/engine-test-map/test_cli.md`, the row of `test_an_engine_error_escaping_the_walk_reaches_the_operator:2292`
names a row that went:

```bash
sed -i 's/row `a refused integrate walk` of `RN`/row `a card walk whose task edits do not resolve` of `RN`/' docs/project/engine-test-map/test_cli.md
git diff --stat docs
```

Expected: one file, one line changed.

- [ ] **Step 8: Nothing to delete**

```bash
grep -rlw "story_rig" tests/modules/runs | sort
```

Expected: `test_run.py` and other files still name the rig, so no fake, port test or `LEGACY_RUNS` entry goes in this card.

- [ ] **Step 9: Gates**

```bash
uv run ruff check
uv run xarch check --strict
timeout 900 uv run pytest -q
```

Expected: `All checks passed!`; `OK: no violations`; every test passed (16050 when this was written, about 5 minutes; run it in
the background if your shell stops a command sooner).

- [ ] **Step 10: Commit**

End the message with the trailers your brief asks for.

```bash
git add tests/modules/runs/application/test_run.py docs/project/engine-test-map/test_cli.md
git commit -F - <<'MESSAGE'
tests(runs): the first half of test_run runs the real code

test_run and its table RUN run the controller bootstrap/ builds: the cards are on the real board, the walks run over real
git with the scripted agent, a claim or a live run is a lease the real store holds, a board that is down is a board never
made, a busy repository is a git lock the harness cannot take, a failed fetch is an origin that is not there. The refused
rows the second half (RC.72b) reads by id stay over the old rig, as RIGGED_REFUSALS, so LEGACY_RUNS is unchanged.

The code wins: the agents of two stories that do not depend on each other write one file, so the clean milestone's second
story is merged by the resolver and its report names it in resolved; a board never made is a ProjectNotFoundError.

Map: one note of test_cli.md names the row that took the place of a refused integrate walk.

Time: the file's 119 tests in about 4 s with temporary files in RAM, none over 1 s (slowest 0.35 s).

Dropped: tests/modules/runs/application/test_run.py::test_run[a busy run store]: moved to tests/modules/runs/application/test_run.py::test_run[a run store of a newer unlit] (a busy store waits 30 s a try on the wall clock; the same variant, another refusal of the store)
Dropped: tests/modules/runs/application/test_run.py::test_run[a refused integrate walk]: moved to tests/modules/runs/application/test_run.py::test_run[a card walk whose task edits do not resolve] (no edge makes the real walker refuse an integrate walk)
Dropped: tests/modules/runs/application/test_run.py::test_run[a mismatched integrate checkpoint]: moved to tests/modules/runs/application/test_run.py::test_run[a milestone whose task edits do not resolve] (a fresh run hands the resolver no checkpoint)
MESSAGE
```

## Self-review against the card

- Every test function through `test_run` runs over `wired(...)`: Steps 2 to 4. 41 ids kept, 3 dropped by name: Steps 7 and 10.
- Every `Result` variant of `run` still has a row, `RecordsRefused`, `WalkFailed` and `CheckpointMismatched` by the three new
  ones.
- The second half is unchanged but for the table name two of its tests read, and stays green on the old rig: Step 6.
- Map, times, gates and the split's names for RC.72b: Steps 6, 7 and 9 and the Interfaces block.
