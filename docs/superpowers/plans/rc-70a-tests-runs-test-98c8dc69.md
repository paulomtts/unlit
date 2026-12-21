# RC.70a tests(runs): test_dry_run_service.py (first half) runs the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** the first 13 test functions (21 ids) of `tests/modules/runs/application/services/test_dry_run_service.py` run
the real code over `wired(...)`, every id kept; the rest of the file stays on its old rig for RC.70b.

**Architecture:** `Wired` gets one builder, `dry_runs()`, which makes `DryRunService` as `bootstrap/` does. The new helpers
stand beside the old `Rig` in the test file. Cards are on the real board, the repository is real `git`; that a preview
leaves nothing behind is read from every row of the real databases, the refs, the `FakeClock` and git's own trace
(`GIT_TRACE2_EVENT`), not from the fakes' journals.

**Tech Stack:** Python 3.13, pytest, `uv`, real `git`, SQLite in the sandbox, `xarch`.

**Spec:** this flow has no spec file. The card (`98c8dc69`, summarized below) is the spec. It binds the milestone's spec
and plan, which are not in this tree: `git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` and
`git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md`.

---

## The card (the spec of this plan)

Card RC.70a, subtask of story "SG Runs onto real code", milestone M09 Real-code tests. Plan: Story G, Task 70, the first
card of its split.

**Deliverable:** every test function from the top of the file through
`test_a_story_preview_roots_on_a_merged_base_for_two_done_blockers` runs the real code over `wired(...)`, with its ids
kept or named under `Dropped:`. RC.70b migrates from `test_a_story_with_nothing_to_run_previews_no_level` to the end. A
module-level builder both halves use gets its wired version beside the old one under a new name; RC.70b removes the old
one. A fake or helper with no user left is deleted with its port test and its `LEGACY_RUNS` entry. Green on its own.

**Story G rules for each batch:**
- An assertion on a fake's calls or journal becomes an assertion on what the store recorded, what the board holds, what
  the repository holds, or what an edge recorded.
- A scripted exception of a fake of own code becomes the condition that makes the real code raise it; where no edge
  reaches it, the case is `fake-only`.
- A test over 1 s is reported with where the time goes; a file whose tests average over 150 ms is reported too.

**The migration recipe:** (1) record the ids; (2) read the file; (3) swap the wiring to `wired`, paths under `SANDBOX`, a
missing keyword or builder added to `wired.py`; (4) see each test fail for the right reason; (5) move the assertions off
own-code fakes; (6) inject failures at the edge or as a real condition, else drop the case by name; (7) delete what
nothing names; (8) check times, ids and `tests/architecture`; (9) gates and commit.

**Out of scope:** the second half of the file; the other Story G batches; other modules' tests; `tests/fakes/edges.py`,
`tests/fakes/scripted_agent.py`, `tests/fakes/fake_board_port.py`; `tests/scenario/`, `tests/soak/`, `tests/acceptance/`,
`tests/cli/`; any change of `unlit/` behaviour.

## Global Constraints

- Tests run real code and fake only the edges (`FakeClock`, `FakeIdSource`, `FakeSleeper`, `FakePolls`, `FakeGitPort`,
  `FakeCommandRunner`, `FakeProcessLauncher`, `FakeProbeRunner`, `FakeDetacher`, `FakeProcesses`, `Mock(spec=Reexec)`);
  disk and SQLite are real, in the sandbox. No fake of `unlit`'s own code is added.
- A test keeps its path, function name and row ids; an id that goes is in the commit body as `Dropped: <id>: ...`.
- No `#` comments in `tests/` (tool directives stay). Docstrings state the contract only.
- `tests/scenario/`, `tests/soak/`, `architecture/unlit/unlit.yaml`, `tests/architecture/test_rules.py` are not edited;
  no guard, gate or existing test is loosened; `guards.dead-code.known` is not extended.
- No test reads or asserts on the wall clock.
- The repository is public: no private name or personal path in code, tests or docs.
- Where the card and the code disagree, the code wins (said in the commit message).
- A card starts no run, never calls `unlit run` or `unlit resume` against the real board, and pushes nothing.
- Gates, all green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Never `pkill`, `killall` or `kill` by pattern; stop a stuck test with `timeout`.

## Review Focus

1. "Writes nothing" read from the wrong file. The board is `unlit.db` and the runs are `runs.db`;
   `App.run_store.connect()` reaches only the second. `stored()` reads every `*.db` under `DATA`, and Step 5's probe shows
   it sees a comment and a lease.
2. A refusal that comes from the missing board, not from the argument check: `bound-zero` and `relative-root` run with no
   board made, so a board read first would be a `BoardError`. Step 5's mutant `the board before the arguments` shows it.
3. An order test that passes because the later refusal was never set up: both rows of
   `test_a_cycle_wins_over_a_misshapen_story` have a misshapen Story 4. The mutant `shape before cycle` bites on the first
   row; the second stays green under it, because a story whose own subtasks cycle has no order to check the shape in.
4. A canceled blocker that is not looked up only because its branch is missing: the row `canceled-blocker` makes the
   branch, and the story still roots on `main` with no `git` run.
5. A lookup run twice, or in another order, or for another ref: `leaving_nothing(w, looked_up=...)` compares the exact
   `git` commands.

## What the old assertions become

| Old (fake) | New (real) |
|---|---|
| `seed_story`, `seed_misshapen_story`, `board.add_card` on `FakeBoardPort` | `CardSeed`s through the real CLI; the edge that closes a cycle through `blocked_into_a_cycle` |
| `rig.dry_runs()` | `Wired.dry_runs()`, new, over `app.ports.runs` |
| `rig.steps.refs[...] = True` / `False` | the branch made in `REPO`, or not made |
| `lookups(rig)` | `traced()`: the argv of every `git` started, from git's trace |
| `behind(rig) == NOTHING_WRITTEN` | `leaving_nothing(w)`: every row of the databases, the refs, the agents and commands the same before and after; no clock read |
| `rig.board.down = True` | no board made: `no registered project at or above <REPO>` |
| `rig.board.board.calls == []` (`bound-zero`, `relative-root`) | no board made, and the refusal is still the argument's |
| `rig.board.board.calls == [("roots", False), ("tree", False)]` | gone: how often the service reads the board is visible in no real read and at no edge. The refusal and "nothing left behind" stay |

No case is dropped. The parameters `seed`, `match` and `calls` become `given` and `text`; the row ids stay.

## File structure

- Modify: `tests/modules/runs/application/wired.py` (`Wired.dry_runs()`)
- Modify: `tests/modules/runs/application/test_wired.py` (`dry_runs` in the test of every service builder)
- Modify: `tests/modules/runs/application/services/test_dry_run_service.py` (imports, constants, new helpers, the first
  13 test functions; `milestone_preview`, `a_chain_rig`, `rows_of`, `stories_by_level` and the first half's seeds go)
- Modify: `docs/project/engine-test-map/test_cli.md` (seven notes that name the fakes)

---

### Task 1: The first half of the dry run tests runs the real code

**Files:**
- Modify: `tests/modules/runs/application/wired.py`
- Modify: `tests/modules/runs/application/test_wired.py:187-232`
- Modify: `tests/modules/runs/application/services/test_dry_run_service.py:1-392`
- Modify: `docs/project/engine-test-map/test_cli.md:613-621,1063,1065`

**Interfaces:**
- Consumes, from `tests/modules/runs/application/wired.py`: `wired(cards=..., uuids=...) -> Wired`,
  `CardSeed(title, parent, blocked_by, status)`, `SPREAD_UUIDS`, `git(repository, *args) -> str`,
  `blocked_into_a_cycle(w, title, blocker)`, `Wired.board_preflights()`, `.ids`, `.statuses()`, `.agent`, `.fakes`; from
  `tests/fakes/edges.py`: `DATA`, `REPO`, `SANDBOX`; from `services/board_seeds.py`: `MILESTONE_TITLE`, `PREFIX`,
  `shape_refusal(milestone, title, *problems) -> str`.
- Produces, for RC.70b: `Wired.dry_runs() -> DryRunService`; in the test file `story(n, *, subtasks, chained, status,
  first_status, blocked_by) -> list[CardSeed]`, `a_deep_story(n)`, `a_board(*stories, cycle=None) -> Wired`,
  `two_stories() -> Wired` (for `a_story_rig`), `a_blocked_story(blocker_status) -> Wired` (for `a_story_behind`),
  `no_board() -> Wired`, `a_story_preview(w, story="<Story S: cols>", **overrides)` (for `story_preview`),
  `leaving_nothing(w, *, looked_up=())` (for `behind` and `lookups`), `tip_of(w, title) -> str`, `named(text, w) -> str`.

- [ ] **Step 1: Record the ids**

```bash
mkdir -p /tmp/rc70a-tmp && export TMPDIR=/tmp/rc70a-tmp
uv run pytest --collect-only -q tests/modules/runs/application/services/test_dry_run_service.py | grep :: > /tmp/rc70a-before.txt
wc -l < /tmp/rc70a-before.txt
```

Expected: `57`.

- [ ] **Step 2: The builder `Wired.dry_runs()`, test first**

Save this patch as `/tmp/rc70a-wired-test.patch` and run `git apply --recount /tmp/rc70a-wired-test.patch`:

```diff
diff --git a/tests/modules/runs/application/test_wired.py b/tests/modules/runs/application/test_wired.py
index f8034aa8..e380d06e 100644
--- a/tests/modules/runs/application/test_wired.py
+++ b/tests/modules/runs/application/test_wired.py
@@ -26,6 +26,7 @@ from unlit.modules.runs.application.services.card_run_service import CardRunServ
 from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
 from unlit.modules.runs.application.services.detach_board_service import DetachBoardService
 from unlit.modules.runs.application.services.detach_run_service import DetachRunService
+from unlit.modules.runs.application.services.dry_run_service import DryRunService
 from unlit.modules.runs.application.services.hand_off_service import HandOffService
 from unlit.modules.runs.application.services.integration_service import IntegrationService
 from unlit.modules.runs.application.services.milestone_engine_service import MilestoneEngineService
@@ -200,6 +201,7 @@ def test_every_service_builder_builds_over_the_apps_ports():
         "milestone_preflights": w.milestone_preflights(),
         "board_preflights": w.board_preflights(),
         "card_preflights": w.card_preflights(),
+        "dry_runs": w.dry_runs(),
         "engine": w.engine(),
         "milestone_runs": w.milestone_runs(),
         "story_runs": w.story_runs(),
@@ -219,6 +221,7 @@ def test_every_service_builder_builds_over_the_apps_ports():
         "milestone_preflights": MilestonePreflightService,
         "board_preflights": BoardPreflightService,
         "card_preflights": CardPreflightService,
+        "dry_runs": DryRunService,
         "engine": MilestoneEngineService,
         "milestone_runs": MilestoneRunService,
         "story_runs": StoryRunService,
```

Run: `uv run pytest -q tests/modules/runs/application/test_wired.py::test_every_service_builder_builds_over_the_apps_ports`
Expected: FAIL with `AttributeError: 'Wired' object has no attribute 'dry_runs'`.

Save this patch as `/tmp/rc70a-wired.patch` and run `git apply --recount /tmp/rc70a-wired.patch`:

```diff
diff --git a/tests/modules/runs/application/wired.py b/tests/modules/runs/application/wired.py
index c8092e71..6f309bff 100644
--- a/tests/modules/runs/application/wired.py
+++ b/tests/modules/runs/application/wired.py
@@ -37,6 +37,7 @@ from unlit.modules.runs.application.services.card_run_service import CardRunServ
 from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
 from unlit.modules.runs.application.services.detach_board_service import DetachBoardService
 from unlit.modules.runs.application.services.detach_run_service import DetachRunService
+from unlit.modules.runs.application.services.dry_run_service import DryRunService
 from unlit.modules.runs.application.services.hand_off_service import HandOffService
 from unlit.modules.runs.application.services.integration_service import IntegrationService
 from unlit.modules.runs.application.services.lane_service import LaneService
@@ -233,6 +234,10 @@ class Wired:
         ports = self.app.ports.runs
         return BoardPreflightService(ports.records, ports.board, ports.steps, self.fakes.clock)
 
+    def dry_runs(self) -> DryRunService:
+        ports = self.app.ports.runs
+        return DryRunService(ports.board, StoryCensusService(ports.steps), self.board_preflights())
+
     def shape_checks(self) -> ShapeCheckService:
         ports = self.app.ports.runs
         return ShapeCheckService(ports.records, ports.board)
```

Run the same test again. Expected: `1 passed`.

- [ ] **Step 3: The imports, the constants and the helpers**

Save this patch as `/tmp/rc70a-head.patch` and run `git apply --recount /tmp/rc70a-head.patch`. It adds imports and
constants and removes `milestone_preview`, which comes back over `Wired` below. Every other old import and helper stays:
the second half uses it.

```diff
--- a/tests/modules/runs/application/services/test_dry_run_service.py
+++ b/tests/modules/runs/application/services/test_dry_run_service.py
@@ -1,3 +1,7 @@
+import json
 import re
+import sqlite3
+from collections.abc import Iterator, Sequence
+from contextlib import closing, contextmanager
 from datetime import timedelta
 from pathlib import Path
@@ -6,4 +10,5 @@
 import pytest
 
+from tests.fakes.edges import DATA, REPO, SANDBOX
 from tests.fakes.fake_board_port import FakeBoardPort
 from tests.modules.runs.application.services.board_seeds import (
@@ -20,9 +25,12 @@
 )
 from tests.modules.runs.application.services.story_rig import NOW, ROOT, Rig, a_bare_rig
+from tests.modules.runs.application.wired import SPREAD_UUIDS, CardSeed, Wired, blocked_into_a_cycle, git, wired
 from tests.modules.runs.builders import a_plan_id
 from unlit.modules.runs.application.logic.board_prefix_of import board_prefix_of
 from unlit.modules.runs.application.logic.dry_run_payload import dry_run_payload
 from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
+from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
 from unlit.modules.runs.application.logic.worktree_path import worktree_for
+from unlit.modules.runs.domain.census import SubtaskPlan
 from unlit.modules.runs.domain.claims import ClaimHolder
 from unlit.modules.runs.domain.errors import (
@@ -44,4 +52,14 @@
 SPRINT = board_prefix_of("sprint9")
 DERIVED = board_prefix_of(None)
+TRACE = SANDBOX / "git-trace.json"
+NO_BOARD = f"no registered project at or above {REPO}; run `unlit init` there"
+NO_SUBTASK_4 = 'story "Story 4" (<Story 4>) has no subtask'
+DEEP_4 = (
+    'card "Story 4 deep card" (<Story 4 deep card>) sits under subtask "Story 4 subtask 1" (<Story 4 subtask 1>)'
+)
+UNCHAINED_5 = (
+    'subtask "Story 5 subtask 2" (<Story 5 subtask 2>) of story "Story 5" (<Story 5>) is not blocked by'
+    ' "Story 5 subtask 1" (<Story 5 subtask 1>), the subtask before it'
+)
 
 
@@ -58,10 +76,4 @@
 
 
-def milestone_preview(rig: Rig, milestone: str = MILESTONE, **overrides: Any) -> dict[str, Any]:
-    given: dict[str, Any] = {"root": ROOT, "base_branch": "main", "branch_prefix": PREFIX, "max_concurrent": 4}
-    given.update(overrides)
-    return rig.dry_runs().milestone(milestone, **given)
-
-
 def story_preview(rig: Rig, story: str = S2, **overrides: Any) -> dict[str, Any]:
     given: dict[str, Any] = {"root": ROOT, "base_branch": "main", "branch_prefix": PREFIX}
```

Then delete everything from `def a_chain_rig() -> Rig:` up to, and not including, the line
`@pytest.mark.parametrize("story_status, subtask_status, already_done", [` (the decorator of
`test_a_story_with_nothing_to_run_previews_no_level`). In its place put the three blocks below in order, each two blank
lines from the next and the last one two blank lines before that decorator: the three old builders the second half still
uses, the new helpers, and Step 4's tests.

The old builders, unchanged:

```python
def seed_story_board(board: FakeBoardPort) -> None:
    board.add_card("Story A: rows", parent_id=MILESTONE, card_id=S1)
    board.add_card("a1: rows", parent_id=S1, card_id=a_plan_id(11))
    board.add_card("Story S: cols", parent_id=MILESTONE, card_id=S2)
    board.add_card("s1: cols one", parent_id=S2, card_id=a_plan_id(21), status="done")
    board.add_card("s2: cols two", parent_id=S2, card_id=a_plan_id(22), blocked_by=[a_plan_id(21)])
    board.add_card("s3: cols three", parent_id=S2, card_id=a_plan_id(23), blocked_by=[a_plan_id(22)])


def a_story_rig() -> Rig:
    rig = a_bare_rig()
    seed_story_board(rig.board.board)
    return rig


def a_story_behind(rig: Rig, blocker_status: str) -> str:
    board = rig.board.board
    board.add_card("Story A: rows", parent_id=MILESTONE, card_id=S1, status=blocker_status)
    board.add_card("a1: rows", parent_id=S1, card_id=a_plan_id(11), status="done" if blocker_status == "done" else "todo")
    board.add_card("Story S: cols", parent_id=MILESTONE, card_id=S2, blocked_by=[S1])
    board.add_card("s1: cols one", parent_id=S2, card_id=a_plan_id(21))
    return branch_of(board, a_plan_id(11))
```

The new helpers:

```python
def story(
    n: int, *, subtasks: int = 1, chained: bool = True, status: str | None = None, first_status: str | None = None,
    blocked_by: Sequence[str] = (),
) -> list[CardSeed]:
    """The seeds of `Story <n>` of `status` under `MILESTONE_TITLE`, blocked by the cards `blocked_by` names, with its
    subtasks `Story <n> subtask <k>`, each blocked by the one before it when `chained`, the first one of `first_status`
    when that is given, every other one of `status`."""
    seeds = [CardSeed(f"Story {n}", parent=MILESTONE_TITLE, blocked_by=blocked_by, status=status)]
    for k in range(1, subtasks + 1):
        before = [f"Story {n} subtask {k - 1}"] if chained and k > 1 else []
        seeds.append(CardSeed(
            f"Story {n} subtask {k}", parent=f"Story {n}", blocked_by=before,
            status=first_status if k == 1 and first_status is not None else status,
        ))
    return seeds


def a_deep_story(n: int) -> list[CardSeed]:
    """The seeds of `Story <n>` with one subtask and a card `Story <n> deep card` under that subtask."""
    return [*story(n), CardSeed(f"Story {n} deep card", parent=f"Story {n} subtask 1")]


def a_chain() -> list[CardSeed]:
    """The seeds of three open stories of two subtasks, each story blocked by the one before it."""
    return [
        *story(1, subtasks=2), *story(2, subtasks=2, blocked_by=["Story 1"]),
        *story(3, subtasks=2, blocked_by=["Story 2"]),
    ]


def a_board(*stories: list[CardSeed], cycle: tuple[str, str] | None = None) -> Wired:
    """The program over `REPO` with `MILESTONE_TITLE` and `stories` on its board, every card with its own short id, then
    the card `cycle[0]` blocked by the card `cycle[1]` too."""
    w = wired(cards=[CardSeed(MILESTONE_TITLE), *(seed for seeds in stories for seed in seeds)], uuids=SPREAD_UUIDS)
    if cycle is not None:
        blocked_into_a_cycle(w, *cycle)
    return w


def tip_of(w: Wired, title: str) -> str:
    """The branch of the subtask `title` under `PREFIX`."""
    return subtask_branch(PREFIX, SubtaskPlan(w.ids[title], title, w.statuses()[title]))


def merged_base_of(w: Wired, title: str) -> str:
    """The branch the merged base of the story `title` lives on under `PREFIX`."""
    return f"{PREFIX}/base-{w.ids[title][:8]}"


def subtask_row(w: Wired, title: str, base: str) -> dict[str, str]:
    """The row a preview gives the open subtask `title` on `base`."""
    return {"id": w.ids[title], "title": title, "status": "todo", "branch": tip_of(w, title), "base": base}


def named(text: str, w: Wired) -> str:
    """`text` with every `<title>` replaced by the id of the card `title`."""
    for title, card_id in w.ids.items():
        text = text.replace(f"<{title}>", card_id)
    return text


def lookup(branch: str) -> list[str]:
    """The arguments of the `git` that looks the local branch `branch` up."""
    return ["-C", str(REPO), "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"]


@contextmanager
def traced() -> Iterator[list[list[str]]]:
    """A list that holds, once the block has ended, the arguments of each `git` the program started in it, in
    order; a `git` that another `git` started is left out."""
    started: list[list[str]] = []
    TRACE.unlink(missing_ok=True)
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("GIT_TRACE2_EVENT", str(TRACE))
        patch.delenv("GIT_TRACE2_PARENT_SID", raising=False)
        yield started
    lines = TRACE.read_text(encoding="utf-8").splitlines() if TRACE.exists() else []
    starts = [entry for entry in map(json.loads, lines) if entry["event"] == "start"]
    started.extend(entry["argv"][1:] for entry in starts if "/" not in entry["sid"])


def stored() -> list[str]:
    """Every row of every database file under `DATA`, as the SQL that inserts it: the cards and comments of the board,
    and the runs, events and leases of the run store. A database with empty tables has none."""
    rows: list[str] = []
    for path in sorted(DATA.rglob("*.db")):
        with closing(sqlite3.connect(path)) as connection:
            rows.extend(line for line in connection.iterdump() if line.startswith("INSERT"))
    return rows


def trail(w: Wired) -> tuple[object, ...]:
    """What a preview could have left: every row of `stored()`, the repository's refs, the agents launched and the
    commands run."""
    return stored(), git(REPO, "for-each-ref"), list(w.agent.launches), list(w.fakes.commands.calls)


@contextmanager
def leaving_nothing(w: Wired, *, looked_up: Sequence[str] = ()) -> Iterator[None]:
    """The block must leave `w`'s trail as it was, read no clock, and run no `git` but one lookup of each branch of
    `looked_up`, in order."""
    before, reads = trail(w), w.fakes.clock.reads
    with traced() as started:
        yield
    assert (started, w.fakes.clock.reads - reads) == ([lookup(branch) for branch in looked_up], 0)
    assert trail(w) == before


def milestone_preview(w: Wired, milestone: str = f"<{MILESTONE_TITLE}>", **overrides: Any) -> dict[str, Any]:
    """The preview of the milestone `named(milestone, w)` names, its arguments updated with `overrides`."""
    given: dict[str, Any] = {"root": REPO, "base_branch": "main", "branch_prefix": PREFIX, "max_concurrent": 4}
    given.update(overrides)
    return w.dry_runs().milestone(named(milestone, w), **given)


def a_story_preview(w: Wired, story: str = "<Story S: cols>", **overrides: Any) -> dict[str, Any]:
    """The preview of the story `named(story, w)` names, its arguments updated with `overrides`."""
    given: dict[str, Any] = {"root": REPO, "base_branch": "main", "branch_prefix": PREFIX}
    given.update(overrides)
    return w.dry_runs().story(named(story, w), **given)


def rows_of(answer: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Each story row of `answer` by its story's title."""
    return {row["title"]: row for level in answer["levels"] for row in level["stories"]}


def titles_by_level(answer: dict[str, Any]) -> list[list[str]]:
    return [[row["title"] for row in level["stories"]] for level in answer["levels"]]
```

- [ ] **Step 4: The tests**

```python
def test_a_milestone_preview_stacks_each_story_on_the_previous_ones_tip():
    w = a_board(a_chain())
    tips = {title: tip_of(w, title) for title in w.ids if "subtask" in title}

    with leaving_nothing(w):
        answer = milestone_preview(w)

    assert (list(answer), [level["concurrent"] for level in answer["levels"]], answer["already_done"]) == (
        ["max_concurrent", "levels", "already_done", "integrate"], [1, 1, 1], [],
    )
    assert [level["stories"] for level in answer["levels"]] == [
        [{"story": w.ids["Story 1"], "title": "Story 1", "root": "main", "subtasks": [
            subtask_row(w, "Story 1 subtask 1", "main"),
            subtask_row(w, "Story 1 subtask 2", tips["Story 1 subtask 1"]),
        ]}],
        [{"story": w.ids["Story 2"], "title": "Story 2", "root": tips["Story 1 subtask 2"], "subtasks": [
            subtask_row(w, "Story 2 subtask 1", tips["Story 1 subtask 2"]),
            subtask_row(w, "Story 2 subtask 2", tips["Story 2 subtask 1"]),
        ]}],
        [{"story": w.ids["Story 3"], "title": "Story 3", "root": tips["Story 2 subtask 2"], "subtasks": [
            subtask_row(w, "Story 3 subtask 1", tips["Story 2 subtask 2"]),
            subtask_row(w, "Story 3 subtask 2", tips["Story 3 subtask 1"]),
        ]}],
    ]


def test_done_work_is_already_done_and_still_anchors_the_stack():
    w = a_board(
        story(1, subtasks=2, status="done"), story(2, subtasks=2, first_status="done", blocked_by=["Story 1"]),
        story(3, subtasks=2, blocked_by=["Story 2"]),
    )

    with leaving_nothing(w):
        answer = milestone_preview(w)

    rows = rows_of(answer)
    assert (answer["already_done"], titles_by_level(answer), rows["Story 2"]["root"], rows["Story 2"]["subtasks"],
            rows["Story 3"]["root"]) == (
        [
            {"kind": "story", "id": w.ids["Story 1"], "title": "Story 1"},
            {"kind": "subtask", "id": w.ids["Story 2 subtask 1"], "title": "Story 2 subtask 1", "story": w.ids["Story 2"]},
        ],
        [["Story 2"], ["Story 3"]],
        tip_of(w, "Story 1 subtask 2"),
        [subtask_row(w, "Story 2 subtask 2", tip_of(w, "Story 2 subtask 1"))],
        tip_of(w, "Story 2 subtask 2"),
    )


def test_a_milestone_preview_shows_the_integrate_plan_over_every_story():
    w = a_board(
        story(1, subtasks=2, status="done"), story(2, subtasks=2, blocked_by=["Story 1"]),
        story(3, subtasks=2, blocked_by=["Story 2"]),
    )

    with leaving_nothing(w):
        answer = milestone_preview(w)

    assert answer["integrate"] == {
        "branch": "m3-integrate",
        "worktree": str(worktree_for(REPO, "m3-integrate")),
        "order": [
            {"story": w.ids[f"Story {n}"], "tip": tip_of(w, f"Story {n} subtask 2")} for n in (1, 2, 3)
        ],
    }


def test_a_title_piece_names_the_same_milestone_as_its_id():
    w = a_board(a_chain())

    assert milestone_preview(w, "orchestration") == milestone_preview(w)


@pytest.mark.parametrize("bound", [4, 3])
def test_a_milestone_preview_echoes_its_bound(bound):
    w = a_board(a_chain())

    answer = milestone_preview(w, max_concurrent=bound)

    assert (answer["max_concurrent"], [level["concurrent"] for level in answer["levels"]]) == (bound, [1, 1, 1])


def test_a_story_blocked_by_two_stories_previews_on_a_merged_base():
    w = a_board(story(1), story(2), story(3, subtasks=2, blocked_by=["Story 1", "Story 2"]))
    base = merged_base_of(w, "Story 3")

    with leaving_nothing(w):
        answer = milestone_preview(w)

    rows = rows_of(answer)
    assert (
        rows["Story 3"]["merged_from"], rows["Story 3"]["root"], rows["Story 3"]["subtasks"][0]["base"],
        "merged_from" in rows["Story 1"], "merged_from" in rows["Story 2"],
    ) == ([w.ids["Story 1"], w.ids["Story 2"]], base, base, False, False)


def a_chained_milestone() -> Wired:
    return a_board(a_chain())


def a_sibling_cycle() -> Wired:
    return a_board(a_chain(), story(4), story(5, blocked_by=["Story 4"]), cycle=("Story 4", "Story 5"))


def no_board() -> Wired:
    """The program over `REPO` with no board made, so that any read of the board is a `BoardError`."""
    return wired()


@pytest.mark.parametrize("given, needle, overrides, error, text", [
    pytest.param(a_chained_milestone, "Milestone 404", {}, MilestoneNotFoundError,
                 'no milestone card matching "Milestone 404"', id="unknown-milestone"),
    pytest.param(a_sibling_cycle, f"<{MILESTONE_TITLE}>", {}, CensusOrderError,
                 "cyclic blocked_by among siblings: <Story 4>, <Story 5>", id="sibling-cycle"),
    pytest.param(no_board, MILESTONE_TITLE, {"max_concurrent": 0}, ValueError, "max_concurrent must be at least 1, got 0",
                 id="bound-zero"),
    pytest.param(no_board, MILESTONE_TITLE, {"root": Path("repo")}, ValueError,
                 "preflight needs an absolute root, got PosixPath('repo')", id="relative-root"),
    pytest.param(no_board, MILESTONE_TITLE, {}, BoardError, NO_BOARD, id="board-down"),
])
def test_a_milestone_preview_refusal_reads_and_writes_nothing(given, needle, overrides, error, text):
    w = given()

    with leaving_nothing(w), pytest.raises(error, match=re.escape(named(text, w))):
        milestone_preview(w, needle, **overrides)


def test_a_milestone_preview_refuses_a_misshapen_milestone_reading_and_writing_nothing():
    w = a_board(a_chain(), story(4, subtasks=0))

    with leaving_nothing(w), pytest.raises(CardShapeError) as caught:
        milestone_preview(w)

    assert str(caught.value) == named(shape_refusal(f"<{MILESTONE_TITLE}>", MILESTONE_TITLE, NO_SUBTASK_4), w)


def test_a_milestone_preview_names_every_misshapen_story_in_one_refusal():
    w = a_board(a_chain(), a_deep_story(4), story(5, subtasks=2, chained=False))

    with pytest.raises(CardShapeError) as caught:
        milestone_preview(w)

    assert str(caught.value) == named(
        shape_refusal(f"<{MILESTONE_TITLE}>", MILESTONE_TITLE, DEEP_4, UNCHAINED_5), w,
    )


def a_story_cycle_beside_a_misshapen_story() -> Wired:
    return a_board(
        a_chain(), story(4, subtasks=2, chained=False), story(5), story(6, blocked_by=["Story 5"]),
        cycle=("Story 5", "Story 6"),
    )


def a_misshapen_story_whose_subtasks_cycle() -> Wired:
    return a_board(
        a_chain(), a_deep_story(4),
        [
            CardSeed("Story 4 subtask 2", parent="Story 4"),
            CardSeed("Story 4 subtask 3", parent="Story 4", blocked_by=["Story 4 subtask 2"]),
        ],
        cycle=("Story 4 subtask 2", "Story 4 subtask 3"),
    )


@pytest.mark.parametrize("given, stuck", [
    pytest.param(a_story_cycle_beside_a_misshapen_story, "<Story 5>, <Story 6>",
                 id="a story cycle beside a misshapen story"),
    pytest.param(a_misshapen_story_whose_subtasks_cycle, "<Story 4 subtask 2>, <Story 4 subtask 3>",
                 id="a misshapen story whose own subtasks cycle"),
])
def test_a_cycle_wins_over_a_misshapen_story(given, stuck):
    w = given()
    text = named(f"cyclic blocked_by among siblings: {stuck}", w)

    with leaving_nothing(w), pytest.raises(CensusOrderError, match=re.escape(text)):
        milestone_preview(w)


def two_stories() -> Wired:
    """The program with `Story A: rows`, open, and `Story S: cols`, the first of its three chained subtasks done."""
    return a_board([
        CardSeed("Story A: rows", parent=MILESTONE_TITLE),
        CardSeed("a1: rows", parent="Story A: rows"),
        CardSeed("Story S: cols", parent=MILESTONE_TITLE),
        CardSeed("s1: cols one", parent="Story S: cols", status="done"),
        CardSeed("s2: cols two", parent="Story S: cols", blocked_by=["s1: cols one"]),
        CardSeed("s3: cols three", parent="Story S: cols", blocked_by=["s2: cols two"]),
    ])


def test_a_story_preview_shows_only_that_story_with_no_integrate():
    w = two_stories()
    selected = w.ids["Story S: cols"]

    with leaving_nothing(w):
        answer = a_story_preview(w)

    assert list(answer) == ["max_concurrent", "levels", "already_done", "integrate"]
    assert answer == {
        "max_concurrent": 1,
        "levels": [{"level": 0, "concurrent": 1, "stories": [{
            "story": selected,
            "title": "Story S: cols",
            "root": "main",
            "subtasks": [
                subtask_row(w, "s2: cols two", tip_of(w, "s1: cols one")),
                subtask_row(w, "s3: cols three", tip_of(w, "s2: cols two")),
            ],
        }]}],
        "already_done": [{"kind": "subtask", "id": w.ids["s1: cols one"], "title": "s1: cols one", "story": selected}],
        "integrate": None,
    }


def a_blocked_story(blocker_status: str) -> Wired:
    """The program with the open `Story S: cols` blocked by `Story A: rows` of `blocker_status`, whose one subtask
    `a1: rows` is done when the story is and open otherwise."""
    return a_board([
        CardSeed("Story A: rows", parent=MILESTONE_TITLE, status=blocker_status),
        CardSeed("a1: rows", parent="Story A: rows", status="done" if blocker_status == "done" else None),
        CardSeed("Story S: cols", parent=MILESTONE_TITLE, blocked_by=["Story A: rows"]),
        CardSeed("s1: cols one", parent="Story S: cols"),
    ])


@pytest.mark.parametrize("blocker_status, tip_exists, rooted_on_tip, looked_up", [
    pytest.param("done", True, True, True, id="done-tip-local"),
    pytest.param("done", False, False, True, id="done-tip-gone"),
    pytest.param("canceled", True, False, False, id="canceled-blocker"),
])
def test_a_story_preview_roots_the_story_where_the_real_run_would(blocker_status, tip_exists, rooted_on_tip, looked_up):
    w = a_blocked_story(blocker_status)
    tip = tip_of(w, "a1: rows")
    if tip_exists:
        git(REPO, "branch", tip, "main")
    root = tip if rooted_on_tip else "main"

    with leaving_nothing(w, looked_up=[tip] if looked_up else []):
        answer = a_story_preview(w)

    assert answer == {
        "max_concurrent": 1,
        "levels": [{"level": 0, "concurrent": 1, "stories": [{
            "story": w.ids["Story S: cols"],
            "title": "Story S: cols",
            "root": root,
            "subtasks": [subtask_row(w, "s1: cols one", root)],
        }]}],
        "already_done": [],
        "integrate": None,
    }


def test_a_story_preview_roots_on_a_merged_base_for_two_done_blockers():
    w = a_board([
        CardSeed("Story A: rows", parent=MILESTONE_TITLE, status="done"),
        CardSeed("a1: rows", parent="Story A: rows", status="done"),
        CardSeed("Story B: cells", parent=MILESTONE_TITLE, status="done"),
        CardSeed("b1: cells", parent="Story B: cells", status="done"),
        CardSeed("Story S: cols", parent=MILESTONE_TITLE, blocked_by=["Story B: cells", "Story A: rows"]),
        CardSeed("s1: cols one", parent="Story S: cols"),
    ])
    tips = [tip_of(w, "a1: rows"), tip_of(w, "b1: cells")]
    for tip in tips:
        git(REPO, "branch", tip, "main")
    base = merged_base_of(w, "Story S: cols")

    with leaving_nothing(w, looked_up=tips):
        answer = a_story_preview(w)

    (level,) = answer["levels"]
    (row,) = level["stories"]
    assert (row["title"], row["root"], row["merged_from"], row["subtasks"][0]["base"], answer["already_done"]) == (
        "Story S: cols", base, [w.ids["Story A: rows"], w.ids["Story B: cells"]], base, [],
    )
```

Run:

```bash
export TMPDIR=/tmp/rc70a-tmp
timeout 300 uv run pytest -q --durations=10 tests/modules/runs/application/services/test_dry_run_service.py
uv run ruff check tests
```

Expected: `57 passed` in about 3 s, no test over 1 s (the slowest about 0.3 s); `All checks passed!`. Note the times for
Step 9.

- [ ] **Step 5: See each test fail for the right reason**

A migrated test is green from the start, so break the services instead and see the tests that own the behaviour fail.
Save this as `/tmp/rc70a-mutate.py` (it is not committed; it puts each file back even when it fails):

```python
import pathlib
import re
import subprocess

SERVICES = pathlib.Path("unlit/modules/runs/application/services")
DRY, CENSUS = SERVICES / "dry_run_service.py", SERVICES / "story_census_service.py"
TESTS = "tests/modules/runs/application/services/test_dry_run_service.py"
FOUND = "        found = find_milestone(self._board.roots(repo_dir=root), milestone)\n"
TREE = "        tree = self._board.tree(match.milestone.id, repo_dir=root)\n"
MUTANTS = {
    "no shape check": (DRY, "        assert_card_shape(tree)\n", ""),
    "shape before cycle": (
        DRY, "        census = flatten_milestone(tree)\n",
        "        assert_card_shape(tree)\n        census = flatten_milestone(tree)\n",
    ),
    "the board before the arguments": (
        DRY, "        if max_concurrent < 1:\n", "        self._board.roots(repo_dir=root)\n        if max_concurrent < 1:\n",
    ),
    "a milestone preview writes": (
        DRY, FOUND, FOUND + '        self._board.comment_add(found.id, "seen", author="unlit", repo_dir=root)\n',
    ),
    "a story preview writes": (
        DRY, TREE, TREE + '        self._board.comment_add(match.story.id, "seen", author="unlit", repo_dir=root)\n',
    ),
    "a milestone at one lane fewer": (
        DRY, "            max_concurrent=max_concurrent,\n        )\n        assert_card_shape",
        "            max_concurrent=max_concurrent - 1,\n        )\n        assert_card_shape",
    ),
    "a title piece finds nothing": (DRY, FOUND, FOUND + "        if milestone != found.id:\n            raise ValueError(milestone)\n"),
    "every tip is local": (
        CENSUS, 'dict.fromkeys(tips) if self._steps.ref_exists(root, f"refs/heads/{tip}")', "dict.fromkeys(tips)",
    ),
    "a preview looks a branch up": (CENSUS, "        assert_no_blocker_cycles(full.stories)\n",
                                    "        assert_no_blocker_cycles(full.stories)\n"
                                    '        self._steps.ref_exists(root, "refs/heads/main")\n'),
}
for name, (path, old, new) in MUTANTS.items():
    whole = path.read_text(encoding="utf-8")
    assert whole.count(old) == 1, name
    try:
        path.write_text(whole.replace(old, new), encoding="utf-8")
        out = subprocess.run(["uv", "run", "pytest", "-q", "--tb=no", TESTS], capture_output=True, text=True).stdout
    finally:
        path.write_text(whole, encoding="utf-8")
    print(f"== {name}")
    print("\n".join(re.sub(r"^FAILED .*?::| - .*", "", line) for line in out.splitlines() if line.startswith("FAILED")))
```

Run: `export TMPDIR=/tmp/rc70a-tmp; python3 /tmp/rc70a-mutate.py; git status --short unlit` (about 35 s)

Expected, of the first half (tests of the second half fail too, and are not listed here), and no line from `git status`:

| Mutant | Fails |
|---|---|
| no shape check | `test_a_milestone_preview_refuses_a_misshapen_milestone_reading_and_writing_nothing`, `test_a_milestone_preview_names_every_misshapen_story_in_one_refusal` |
| shape before cycle | `test_a_cycle_wins_over_a_misshapen_story[a story cycle beside a misshapen story]` |
| the board before the arguments | the rows `bound-zero` and `relative-root` of `test_a_milestone_preview_refusal_reads_and_writes_nothing` |
| a milestone preview writes | `test_a_milestone_preview_stacks_each_story_on_the_previous_ones_tip`, `test_done_work_is_already_done_and_still_anchors_the_stack`, `test_a_milestone_preview_shows_the_integrate_plan_over_every_story`, `test_a_story_blocked_by_two_stories_previews_on_a_merged_base`, the row `sibling-cycle`, `test_a_milestone_preview_refuses_a_misshapen_milestone_reading_and_writing_nothing`, both rows of `test_a_cycle_wins_over_a_misshapen_story` |
| a story preview writes | `test_a_story_preview_shows_only_that_story_with_no_integrate`, the three rows of `test_a_story_preview_roots_the_story_where_the_real_run_would`, `test_a_story_preview_roots_on_a_merged_base_for_two_done_blockers` |
| a milestone at one lane fewer | both rows of `test_a_milestone_preview_echoes_its_bound` |
| a title piece finds nothing | `test_a_title_piece_names_the_same_milestone_as_its_id` |
| every tip is local | the rows `done-tip-local` and `done-tip-gone`, `test_a_story_preview_roots_on_a_merged_base_for_two_done_blockers` |
| a preview looks a branch up | the same five as `a story preview writes` |

Two rows fail under no mutant: for `unknown-milestone` and `board-down`, put `X` in front of the row's expected text, see
it fail with `Regex pattern did not match` and the real text, and put it back.

The `writes` mutants also read the clock, so show that the rows alone see a write. Save this as `/tmp/rc70a-probe.py`:

```python
from tests.fakes.edges import REPO, fresh_sandbox
from tests.modules.runs.application.services.test_dry_run_service import a_chained_milestone, stored

fresh_sandbox()
w = a_chained_milestone()
ports = w.app.ports.runs
before = stored()
ports.board.comment_add(w.ids["Story 1"], "seen", repo_dir=REPO)
commented = stored()
ports.records.locate(REPO)
with ports.records.hold("20260930T075900Z-0000beef", ["card:x"]):
    print(len(before) > 0, commented != before, stored() != commented)
```

Run: `TMPDIR=/tmp/rc70a-tmp PYTHONPATH=. uv run python /tmp/rc70a-probe.py`
Expected: `True True True`.

- [ ] **Step 6: The map notes**

Seven notes of `docs/project/engine-test-map/test_cli.md` name what the fakes did. Save this patch as
`/tmp/rc70a-map.patch` and run `git apply --unidiff-zero /tmp/rc70a-map.patch`, or edit each row to its `+` text:

```diff
diff --git a/docs/project/engine-test-map/test_cli.md b/docs/project/engine-test-map/test_cli.md
index 24cdf1de..b6edcece 100644
--- a/docs/project/engine-test-map/test_cli.md
+++ b/docs/project/engine-test-map/test_cli.md
@@ -613,4 +613,4 @@ For the `run` command: `CN` is `tests/cli/commands/test_run.py`; `XA` is `tests/
-| `test_the_milestone_dry_run_stacks_each_story_on_the_previous_ones_tip:2728` | reshaped | `DY::test_a_milestone_preview_stacks_each_story_on_the_previous_ones_tip`, `RN::test_run` | CLI and real `brd`/git → the service over fakes; "writes nothing" → the journal and the board's `writes`; row `a milestone is previewed` |
-| `test_done_work_is_already_done_and_still_anchors_the_stack:2776` | reshaped | `DY::test_done_work_is_already_done_and_still_anchors_the_stack` | CLI and real `brd`/git → the service over fakes; "writes nothing" → the journal and the board's `writes` |
-| `test_the_milestone_dry_run_shows_the_integrate_plan_and_writes_nothing:2821` | reshaped | `DY::test_a_milestone_preview_shows_the_integrate_plan_over_every_story` | CLI and real `brd`/git → the service over fakes; "writes nothing" → the journal and the board's `writes` |
-| `test_a_title_substring_names_the_same_milestone_as_its_id:2855` | reshaped | `DY::test_a_title_piece_names_the_same_milestone_as_its_id` | CLI and real `brd`/git → the service over fakes; "writes nothing" → the journal and the board's `writes` |
+| `test_the_milestone_dry_run_stacks_each_story_on_the_previous_ones_tip:2728` | reshaped | `DY::test_a_milestone_preview_stacks_each_story_on_the_previous_ones_tip`, `RN::test_run` | CLI and real `brd`/git → the service over the wired program; "writes nothing" → every row of the databases and the refs the same before and after, no `git` run; row `a milestone is previewed` |
+| `test_done_work_is_already_done_and_still_anchors_the_stack:2776` | reshaped | `DY::test_done_work_is_already_done_and_still_anchors_the_stack` | CLI and real `brd`/git → the service over the wired program; "writes nothing" → every row of the databases and the refs the same before and after, no `git` run |
+| `test_the_milestone_dry_run_shows_the_integrate_plan_and_writes_nothing:2821` | reshaped | `DY::test_a_milestone_preview_shows_the_integrate_plan_over_every_story` | CLI and real `brd`/git → the service over the wired program; "writes nothing" → every row of the databases and the refs the same before and after, no `git` run |
+| `test_a_title_substring_names_the_same_milestone_as_its_id:2855` | reshaped | `DY::test_a_title_piece_names_the_same_milestone_as_its_id` | CLI and real `brd`/git → the service over the wired program |
@@ -621 +621 @@ For the `run` command: `CN` is `tests/cli/commands/test_run.py`; `XA` is `tests/
-| `test_a_story_blocked_by_two_stories_dry_runs_on_a_merged_base:3005` | reshaped | `DY::test_a_story_blocked_by_two_stories_previews_on_a_merged_base` | CLI and real `brd`/git → the service over fakes; "writes nothing" → the journal and the board's `writes` |
+| `test_a_story_blocked_by_two_stories_dry_runs_on_a_merged_base:3005` | reshaped | `DY::test_a_story_blocked_by_two_stories_previews_on_a_merged_base` | CLI and real `brd`/git → the service over the wired program; "writes nothing" → every row of the databases and the refs the same before and after, no `git` run |
@@ -1063 +1063 @@ For the `run` command: `CN` is `tests/cli/commands/test_run.py`; `XA` is `tests/
-| `test_dry_run_story_previews_only_that_story_with_no_integrate:16060` | reshaped | `DY::test_a_story_preview_shows_only_that_story_with_no_integrate` | CLI and real `brd`/git → the service over fakes; "writes nothing" → the journal and the board's `writes` |
+| `test_dry_run_story_previews_only_that_story_with_no_integrate:16060` | reshaped | `DY::test_a_story_preview_shows_only_that_story_with_no_integrate` | CLI and real `brd`/git → the service over the wired program; "writes nothing" → every row of the databases and the refs the same before and after, no `git` run |
@@ -1065 +1065 @@ For the `run` command: `CN` is `tests/cli/commands/test_run.py`; `XA` is `tests/
-| `test_dry_run_story_roots_on_a_merged_base_for_two_done_blockers:16168` | reshaped | `DY::test_a_story_preview_roots_on_a_merged_base_for_two_done_blockers` | CLI and real `brd`/git → the service over fakes; "writes nothing" → the journal and the board's `writes` |
+| `test_dry_run_story_roots_on_a_merged_base_for_two_done_blockers:16168` | reshaped | `DY::test_a_story_preview_roots_on_a_merged_base_for_two_done_blockers` | CLI and real `brd`/git → the service over the wired program; "writes nothing" → every row of the databases and the refs the same before and after, no `git` run but the lookup of each blocker's tip |
```

- [ ] **Step 7: Check that nothing lost its last user, and the ids**

```bash
export TMPDIR=/tmp/rc70a-tmp
F=tests/modules/runs/application/services/test_dry_run_service.py
for name in journal_names behind lookups story_preview board_preview a_story_rig a_story_behind seed_story_board \
  seed_misshapen_story shape_problem branch_of S1 S2 S3; do echo "$name: $(grep -ow "$name" $F | wc -l)"; done
uv run pytest --collect-only -q $F | grep :: > /tmp/rc70a-after.txt
diff /tmp/rc70a-before.txt /tmp/rc70a-after.txt && echo same ids
timeout 300 uv run pytest -q tests/architecture
```

Expected: every count at least 2; `same ids`; the architecture tests pass (about 45 s). The second half still uses the old
`Rig` and `FakeBoardPort`, so no fake is deleted and `LEGACY_RUNS` is unchanged.

- [ ] **Step 8: Gates**

The suite takes about 5 minutes, so give the call a 10-minute timeout:

```bash
export TMPDIR=/tmp/rc70a-tmp
timeout 590 uv run pytest -q && uv run ruff check && uv run xarch check --strict
```

Expected: all pass; `All checks passed!`; `OK: no violations`.

- [ ] **Step 9: Commit**

Put the times Step 4 measured in the `Time:` line.

```bash
git add tests docs/project/engine-test-map
git commit -F - <<'MSG'
tests(runs): the first half of dry_run_service runs the real code

Every test from the top of the file through test_a_story_preview_roots_on_a_merged_base_for_two_done_blockers runs
DryRunService over the wired program: the cards are on the real board, a blocker's tip is a real git branch, a board that
is down is a board never made. The lookups are read from git's own trace; that nothing is written is every row of the
databases and the repository's refs, the same before and after, with no clock read. The new helpers stand beside the old
rig, which the second half (RC.70b) still uses, so LEGACY_RUNS is unchanged. Wired gains dry_runs(). No id is dropped.

The code wins: how often the service reads the board is visible in no real read, so that assertion is gone; that a bad
argument is refused before the board is read is shown by a board never made. Reading a board never made leaves its empty
tables behind, so rows are compared, not files.

Map: seven notes of test_cli.md say what the tests assert now in place of the fakes.

Time: the file's 57 tests in about 3 s with temporary files in RAM, none over 1 s (slowest 0.3 s).

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
MSG
```

---

## Self-review against the card

- The first half over `wired(...)`, cut at the named function, ids kept: Steps 3, 4 and 7; none dropped.
- Recipe steps 1 to 9: Steps 1; 2, 3 and 4 (wiring, assertions, real conditions for failures); 5; 7; 8; 9.
- The wired builders beside the old ones under new names: the Interfaces block lists them for RC.70b.
- Map rows: Step 6. Time: Step 4 and the commit body.
- No new fake, no `#` comment, no wall clock, no change left under `unlit/`.
- Seen, not changed here: `traced` and `lookup` now stand in several preflight test files as well as this one. Moving them
  to `wired.py` would edit files of other cards; report it.
