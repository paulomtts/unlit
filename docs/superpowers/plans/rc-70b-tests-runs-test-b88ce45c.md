# RC.70b tests(runs): test_dry_run_service.py (the rest) runs the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** every test function of `tests/modules/runs/application/services/test_dry_run_service.py` from
`test_a_story_with_nothing_to_run_previews_no_level` to the end (19 functions, 36 ids) runs the real code over
`wired(...)`, every id kept, and the file names no fake of `unlit`'s own code any more.

**Architecture:** the tests use the helpers RC.70a left in the file (`a_board`, `two_stories`, `a_blocked_story`,
`a_story_preview`, `leaving_nothing`, `named`) and three new ones for the board preview (`a_milestone`, `milestones`,
`board_preview`). `wired.py` gains `under_id`, which gives a root card an id that is no UUID through `unlit export` and
`unlit import`. The old rig's builders leave the file.

**Tech Stack:** Python 3.13, pytest, `uv`, real `git`, SQLite in the sandbox, `xarch`.

**Spec:** this flow has no spec file. The card (`b88ce45c`, summarized below) is the spec. It binds the milestone's spec
and plan, which are not in this tree: `git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` and
`git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md`.

---

## The card (the spec of this plan)

Card RC.70b, subtask of story "SG Runs onto real code", milestone M09 Real-code tests. Plan: Story G, Task 70, the second
card of its split.

**Deliverable:** every test function from `test_a_story_with_nothing_to_run_previews_no_level` to the end of the file runs
the real code over `wired(...)`, with its ids kept or named under `Dropped:`. An old builder whose last user this card
moves is removed. A fake or helper with no user left is deleted with its port test and its `LEGACY_RUNS` entry. Green on
its own.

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

**Out of scope:** the other Story G batches (their files stay on the old rig); other modules' tests;
`tests/fakes/edges.py`, `tests/fakes/scripted_agent.py`, `tests/fakes/fake_board_port.py`; `tests/scenario/`,
`tests/soak/`, `tests/acceptance/`, `tests/cli/`; any change of `unlit/` behaviour.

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

1. A refusal for the wrong reason: the five needles of `test_a_story_preview_refuses_a_needle_that_is_not_one_story` all
   raise `StoryNotFoundError`, so each row now names the text of its own reason. Step 5's mutants on `find_story` show it.
2. A landed blocker that is not looked up only because its branch is missing: `test_a_landed_blocker_is_never_looked_up`
   makes the branch, and the milestone still previews on `main` with no `git` run.
3. A claim no one holds: `test_a_board_preview_checks_no_claim` ends with the preflight of a real board run refused with
   `ClaimedError` on the same board, so the lease is live and covers the milestone.
4. A sibling that is not misshapen after all: `test_a_story_preview_ignores_a_misshapen_sibling` ends with the milestone
   preview of the same board refused with `CardShapeError`.
5. A failed lookup that fails elsewhere: `failed_lookup` takes `.git` away, reads the text of a direct lookup, and the
   preview must raise that text after the one lookup `leaving_nothing(looked_up=...)` allows.

## What the old assertions become

| Old (fake) | New (real) |
|---|---|
| `seed_board_milestone`, `seed_milestone_card` on `FakeBoardPort` | `milestones(a_milestone(...), ...)`: `CardSeed`s through the real CLI |
| `lookups(rig)`, `rig.journal == []`, `behind(rig) == NOTHING_WRITTEN` | `leaving_nothing(w, looked_up=...)`: git's own trace, every row of the databases, the refs, the agents, the commands, the clock |
| `rig.steps.refs[...] = True` / `False` | the branch made in `REPO`, or not made |
| `rig.steps.refs[...] = WorkflowStepError(...)`, compared by identity | `.git` moved away, compared by text with the same lookup made directly |
| `rig.board.board.calls == [...]` | `[]` becomes a board never made (a board read first would be a `BoardError`); `[("roots", False)]` goes: how often the board is read is visible in no real read |
| a milestone with the id `not-a-uuid` | `under_id`: the card imported under that id, which `unlit import` accepts |
| two milestones titled `Milestone twin` whose ids share eight digits | `Milestone twin` and `Milestone Twin`, with the counting ids (`uuids=()`), so both derive `milestone-twin-00000000` |
| a blocker id `99` no card has | `Story 1`, a card that is no milestone: the real board keeps no edge to a card it does not have |
| `rig.records.claims = (ClaimHolder(...),)` | a live lease of another run in the real store |
| `bound-zero` and `blank-base` on a board with a milestone | on a board never made: the argument is refused first |

No case is dropped. The parameters `seed` and `match` become `given` and `text`; `base` and `blocker_prefix` become
`present` alone and `given_prefix`; the row ids stay.

Fakes and helpers: `helpers.py` and `test_run.py` still use `Rig.dry_runs()`, `a_bare_rig` and the `seed_*` builders, and
`test_milestone_run_service.py` uses `branch_of`. So nothing but this file's own helpers loses its last user, and
`LEGACY_RUNS` does not change.

## File structure

- Modify: `tests/modules/runs/application/wired.py` (`under_id`; `blocked_into_a_cycle` shares its export and import)
- Modify: `tests/modules/runs/application/test_wired.py` (a test of `under_id`)
- Modify: `tests/modules/runs/application/services/test_dry_run_service.py` (imports, constants, helpers, the last 19
  test functions)
- Modify: `docs/project/engine-test-map/test_cli.md` (seven notes)

---

### Task 1: The rest of the dry run tests runs the real code

**Files:**
- Modify: `tests/modules/runs/application/wired.py`
- Modify: `tests/modules/runs/application/test_wired.py`
- Modify: `tests/modules/runs/application/services/test_dry_run_service.py`
- Modify: `docs/project/engine-test-map/test_cli.md`

**Interfaces:**
- Consumes, from `tests/modules/runs/application/wired.py`: `wired(cards=..., uuids=..., initialized=...) -> Wired`,
  `CardSeed(title, parent, blocked_by, status)`, `SPREAD_UUIDS`, `added(w, cards) -> dict[str, str]`,
  `git(repository, *args) -> str`, `blocked_into_a_cycle(w, title, blocker)`, `Wired.dry_runs()`,
  `Wired.board_preflights()`; from `services/board_seeds.py`: `MILESTONE_TITLE`, `PREFIX`,
  `shape_refusal(milestone, title, *problems) -> str`.
- Produces: `under_id(w: Wired, title: str, card_id: str) -> Wired` in `wired.py`.

- [ ] **Step 1: Record the ids**

```bash
mkdir -p /tmp/rc70b-tmp && export TMPDIR=/tmp/rc70b-tmp
uv run pytest --collect-only -q tests/modules/runs/application/services/test_dry_run_service.py | grep :: > /tmp/rc70b-before.txt
wc -l < /tmp/rc70b-before.txt
```

Expected: `57`.

- [ ] **Step 2: `under_id`, test first**

Save this patch as `/tmp/rc70b-wired-test.patch` and run `git apply --recount /tmp/rc70b-wired-test.patch`:

```diff
diff --git a/tests/modules/runs/application/test_wired.py b/tests/modules/runs/application/test_wired.py
index e380d06e..aafd67f0 100644
--- a/tests/modules/runs/application/test_wired.py
+++ b/tests/modules/runs/application/test_wired.py
@@ -15,6 +15,7 @@ from tests.modules.runs.application.wired import (
     RunSeed,
     a_repository,
     git,
+    under_id,
     wired,
 )
 from tests.modules.runs.builders import a_checkpoint, a_run, a_story_run, a_subtask_run
@@ -263,3 +264,15 @@ def test_a_checkpoint_seed_reads_back_through_the_records():
     assert (records.run_checkpoint("r1", "card-1"), records.run_checkpoint("r1", "card-1", turn_only=True)) == (
         replace(escalated, saved_at=NOW), replace(turn, saved_at=NOW),
     )
+
+
+def test_a_root_card_put_under_an_id_is_read_under_it_with_its_tree():
+    w = wired(cards=[CardSeed("M"), CardSeed("S", parent="M"), CardSeed("N")])
+
+    renamed = under_id(w, "M", "not-a-uuid")
+
+    roots = renamed.app.ports.runs.board.roots(repo_dir=REPO)
+    assert {root.title: (root.id, [child.id for child in root.children]) for root in roots} == {
+        "M": ("not-a-uuid", [w.ids["S"]]), "N": (w.ids["N"], []),
+    }
+    assert renamed.ids == {**w.ids, "M": "not-a-uuid"}
```

Run: `uv run pytest -q tests/modules/runs/application/test_wired.py`
Expected: an error at collection, `ImportError: cannot import name 'under_id'`.

Save this patch as `/tmp/rc70b-wired.patch` and run `git apply --recount /tmp/rc70b-wired.patch`:

```diff
diff --git a/tests/modules/runs/application/wired.py b/tests/modules/runs/application/wired.py
index 6f309bff..ab16d607 100644
--- a/tests/modules/runs/application/wired.py
+++ b/tests/modules/runs/application/wired.py
@@ -7,7 +7,7 @@ import os
 import shutil
 import subprocess
 from collections.abc import Iterable, Iterator, Mapping, Sequence
-from dataclasses import dataclass
+from dataclasses import dataclass, replace
 from datetime import datetime
 from functools import partial
 from itertools import count
@@ -407,12 +407,28 @@ def events(w: Wired) -> list[tuple[str, str]]:
 def blocked_into_a_cycle(w: Wired, title: str, blocker: str) -> None:
     """Make the card `title` blocked by the card `blocker` too, through `unlit export` and `unlit import --yes` of the
     whole board, since `unlit add` and `unlit update` refuse an edge that closes a cycle."""
+    with _reimported(w) as cards:
+        for card in _cards(cards):
+            if card["id"] == w.ids[title]:
+                card["blocked_by"].append(w.ids[blocker])
+
+
+def under_id(w: Wired, title: str, card_id: str) -> Wired:
+    """`w` with `card_id` as the id of its root card `title`, which blocks no card, through `unlit export` and
+    `unlit import --yes` of the whole board, since `unlit add` mints only UUIDs."""
+    with _reimported(w) as cards:
+        for card in cards:
+            if card["id"] == w.ids[title]:
+                card["id"] = card_id
+    return replace(w, ids={**w.ids, title: card_id})
+
+
+@contextlib.contextmanager
+def _reimported(w: Wired) -> Iterator[list[dict]]:
     snapshot = SANDBOX / "snapshot.json"
     with contextlib.chdir(w.repository):
         data = json.loads(_invoked(w.app, "export"))["data"]
-        for card in _cards(data["projects"][0]["cards"]):
-            if card["id"] == w.ids[title]:
-                card["blocked_by"].append(w.ids[blocker])
+        yield data["projects"][0]["cards"]
         snapshot.write_text(json.dumps(data), encoding="utf-8")
         _invoked(w.app, "import", "--yes", str(snapshot))
 
```

Run the same command again. Expected: `19 passed`.

- [ ] **Step 3: The imports, the constants and the helpers**

First cut the old second half off, from the decorator of `test_a_story_with_nothing_to_run_previews_no_level` to the end
of the file (Step 4 writes it again):

```bash
python3 - <<'PY'
from pathlib import Path

path = Path("tests/modules/runs/application/services/test_dry_run_service.py")
text = path.read_text(encoding="utf-8")
cut = text.index('@pytest.mark.parametrize("story_status, subtask_status, already_done"')
path.write_text(text[:cut].rstrip("\n") + "\n", encoding="utf-8")
PY
```

Then save this patch as `/tmp/rc70b-head.patch` and run `git apply --recount /tmp/rc70b-head.patch`. The old rig's
imports, constants and builders go; `a_board` is built over the new `milestones`; `trail` can read a repository whose
`.git` is gone; `two_stories` and `a_deep_story` take what the second half needs.

```diff
--- a/tests/modules/runs/application/services/test_dry_run_service.py
+++ b/tests/modules/runs/application/services/test_dry_run_service.py
@@ -3,40 +3,36 @@
 import sqlite3
 from collections.abc import Iterator, Sequence
 from contextlib import closing, contextmanager
-from datetime import timedelta
 from pathlib import Path
 from typing import Any
+from uuid import UUID
 
 import pytest
 
 from tests.fakes.edges import DATA, REPO, SANDBOX
-from tests.fakes.fake_board_port import FakeBoardPort
-from tests.modules.runs.application.services.board_seeds import (
-    MILESTONE,
-    MILESTONE_TITLE,
-    PREFIX,
-    branch_of,
-    seed_board_milestone,
-    seed_misshapen_board_milestone,
-    seed_misshapen_story,
-    seed_story,
-    shape_problem,
-    shape_refusal,
+from tests.modules.runs.application.services.board_seeds import MILESTONE_TITLE, PREFIX, shape_refusal
+from tests.modules.runs.application.wired import (
+    SPREAD_UUIDS,
+    CardSeed,
+    Wired,
+    added,
+    blocked_into_a_cycle,
+    git,
+    under_id,
+    wired,
 )
-from tests.modules.runs.application.services.story_rig import NOW, ROOT, Rig, a_bare_rig
-from tests.modules.runs.application.wired import SPREAD_UUIDS, CardSeed, Wired, blocked_into_a_cycle, git, wired
-from tests.modules.runs.builders import a_plan_id
 from unlit.modules.runs.application.logic.board_prefix_of import board_prefix_of
+from unlit.modules.runs.application.logic.claim_keys import card_claim
 from unlit.modules.runs.application.logic.dry_run_payload import dry_run_payload
 from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
 from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
 from unlit.modules.runs.application.logic.worktree_path import worktree_for
 from unlit.modules.runs.domain.census import SubtaskPlan
-from unlit.modules.runs.domain.claims import ClaimHolder
 from unlit.modules.runs.domain.errors import (
     BoardError,
     CardShapeError,
     CensusOrderError,
+    ClaimedError,
     DependencyCycleError,
     MilestoneBlockersError,
     MilestoneNotFoundError,
@@ -46,12 +42,10 @@
 )
 from unlit.modules.runs.domain.published import CardNode
 
-S1, S2, S3 = a_plan_id(1), a_plan_id(2), a_plan_id(3)
-M1, M2, M3 = a_plan_id(901), a_plan_id(902), a_plan_id(903)
-NOTHING_WRITTEN = ([], [], 0)
 SPRINT = board_prefix_of("sprint9")
 DERIVED = board_prefix_of(None)
 TRACE = SANDBOX / "git-trace.json"
+OTHER_RUN = "20260930T075900Z-0000beef"
 NO_BOARD = f"no registered project at or above {REPO}; run `unlit init` there"
 NO_SUBTASK_4 = 'story "Story 4" (<Story 4>) has no subtask'
 DEEP_4 = (
@@ -61,54 +55,6 @@
     'subtask "Story 5 subtask 2" (<Story 5 subtask 2>) of story "Story 5" (<Story 5>) is not blocked by'
     ' "Story 5 subtask 1" (<Story 5 subtask 1>), the subtask before it'
 )
-
-
-def journal_names(rig: Rig) -> list[str]:
-    return [entry[0] for entry in rig.journal]
-
-
-def behind(rig: Rig) -> tuple[list, list[str], int]:
-    return rig.board.board.writes, [name for name in journal_names(rig) if name != "ref_exists"], rig.clock.reads
-
-
-def lookups(rig: Rig) -> list[tuple]:
-    return [entry[1:] for entry in rig.journal if entry[0] == "ref_exists"]
-
-
-def story_preview(rig: Rig, story: str = S2, **overrides: Any) -> dict[str, Any]:
-    given: dict[str, Any] = {"root": ROOT, "base_branch": "main", "branch_prefix": PREFIX}
-    given.update(overrides)
-    return rig.dry_runs().story(story, **given)
-
-
-def board_preview(rig: Rig, **overrides: Any) -> dict[str, Any]:
-    given: dict[str, Any] = {"root": ROOT, "base_branch": "main", "branch_prefix_of": DERIVED, "max_concurrent": 4}
-    given.update(overrides)
-    return rig.dry_runs().board(**given)
-
-
-def seed_story_board(board: FakeBoardPort) -> None:
-    board.add_card("Story A: rows", parent_id=MILESTONE, card_id=S1)
-    board.add_card("a1: rows", parent_id=S1, card_id=a_plan_id(11))
-    board.add_card("Story S: cols", parent_id=MILESTONE, card_id=S2)
-    board.add_card("s1: cols one", parent_id=S2, card_id=a_plan_id(21), status="done")
-    board.add_card("s2: cols two", parent_id=S2, card_id=a_plan_id(22), blocked_by=[a_plan_id(21)])
-    board.add_card("s3: cols three", parent_id=S2, card_id=a_plan_id(23), blocked_by=[a_plan_id(22)])
-
-
-def a_story_rig() -> Rig:
-    rig = a_bare_rig()
-    seed_story_board(rig.board.board)
-    return rig
-
-
-def a_story_behind(rig: Rig, blocker_status: str) -> str:
-    board = rig.board.board
-    board.add_card("Story A: rows", parent_id=MILESTONE, card_id=S1, status=blocker_status)
-    board.add_card("a1: rows", parent_id=S1, card_id=a_plan_id(11), status="done" if blocker_status == "done" else "todo")
-    board.add_card("Story S: cols", parent_id=MILESTONE, card_id=S2, blocked_by=[S1])
-    board.add_card("s1: cols one", parent_id=S2, card_id=a_plan_id(21))
-    return branch_of(board, a_plan_id(11))
 
 
 def story(
@@ -128,9 +74,10 @@
     return seeds
 
 
-def a_deep_story(n: int) -> list[CardSeed]:
-    """The seeds of `Story <n>` with one subtask and a card `Story <n> deep card` under that subtask."""
-    return [*story(n), CardSeed(f"Story {n} deep card", parent=f"Story {n} subtask 1")]
+def a_deep_story(n: int, *, blocked_by: Sequence[str] = ()) -> list[CardSeed]:
+    """The seeds of `Story <n>`, blocked by the cards `blocked_by` names, with one subtask and a card
+    `Story <n> deep card` under that subtask."""
+    return [*story(n, blocked_by=blocked_by), CardSeed(f"Story {n} deep card", parent=f"Story {n} subtask 1")]
 
 
 def a_chain() -> list[CardSeed]:
@@ -144,7 +91,24 @@
 def a_board(*stories: list[CardSeed], cycle: tuple[str, str] | None = None) -> Wired:
     """The program over `REPO` with `MILESTONE_TITLE` and `stories` on its board, every card with its own short id, then
     the card `cycle[0]` blocked by the card `cycle[1]` too."""
-    w = wired(cards=[CardSeed(MILESTONE_TITLE), *(seed for seeds in stories for seed in seeds)], uuids=SPREAD_UUIDS)
+    return milestones([CardSeed(MILESTONE_TITLE)], *stories, cycle=cycle)
+
+
+def a_milestone(name: int | str, *, blocked_by: Sequence[str] = (), status: str | None = None) -> list[CardSeed]:
+    """The seeds of `Milestone <name>`, blocked by the cards `blocked_by` names, with `Story <name>` and its one subtask;
+    with a `status` the milestone has it and the cards under it are `done`."""
+    under = None if status is None else "done"
+    return [
+        CardSeed(f"Milestone {name}", blocked_by=blocked_by, status=status),
+        CardSeed(f"Story {name}", parent=f"Milestone {name}", status=under),
+        CardSeed(f"Story {name} subtask 1", parent=f"Story {name}", status=under),
+    ]
+
+
+def milestones(*seeded: list[CardSeed], cycle: tuple[str, str] | None = None, uuids: Sequence[UUID] = SPREAD_UUIDS) -> Wired:
+    """The program over `REPO` with the cards of `seeded` on its board, in order, their ids from `uuids`, then the card
+    `cycle[0]` blocked by the card `cycle[1]` too."""
+    w = wired(cards=[seed for seeds in seeded for seed in seeds], uuids=uuids)
     if cycle is not None:
         blocked_into_a_cycle(w, *cycle)
     return w
@@ -203,9 +167,10 @@
 
 
 def trail(w: Wired) -> tuple[object, ...]:
-    """What a preview could have left: every row of `stored()`, the repository's refs, the agents launched and the
-    commands run."""
-    return stored(), git(REPO, "for-each-ref"), list(w.agent.launches), list(w.fakes.commands.calls)
+    """What a preview could have left: every row of `stored()`, the repository's refs (`None` when `REPO` is no git
+    repository), the agents launched and the commands run."""
+    refs = git(REPO, "for-each-ref") if (REPO / ".git").exists() else None
+    return stored(), refs, list(w.agent.launches), list(w.fakes.commands.calls)
 
 
 @contextmanager
@@ -231,6 +196,22 @@
     given: dict[str, Any] = {"root": REPO, "base_branch": "main", "branch_prefix": PREFIX}
     given.update(overrides)
     return w.dry_runs().story(named(story, w), **given)
+
+
+def board_preview(w: Wired, **overrides: Any) -> dict[str, Any]:
+    """The preview of the whole board, its arguments updated with `overrides`."""
+    given: dict[str, Any] = {"root": REPO, "base_branch": "main", "branch_prefix_of": DERIVED, "max_concurrent": 4}
+    given.update(overrides)
+    return w.dry_runs().board(**given)
+
+
+def failed_lookup(w: Wired, branch: str) -> str:
+    """Make `REPO` no git repository any more; the text of the `WorkflowStepError` that looking `branch` up in it
+    raises."""
+    (REPO / ".git").rename(SANDBOX / "git-aside")
+    with pytest.raises(WorkflowStepError, match="not a git repository") as caught:
+        w.app.ports.runs.steps.ref_exists(REPO, f"refs/heads/{branch}")
+    return str(caught.value)
 
 
 def rows_of(answer: dict[str, Any]) -> dict[str, dict[str, Any]]:
@@ -421,8 +402,9 @@
         milestone_preview(w)
 
 
-def two_stories() -> Wired:
-    """The program with `Story A: rows`, open, and `Story S: cols`, the first of its three chained subtasks done."""
+def two_stories(*others: list[CardSeed], cycle: tuple[str, str] | None = None) -> Wired:
+    """The program with `Story A: rows`, open, and `Story S: cols`, the first of its three chained subtasks done, then
+    the stories `others`, then the card `cycle[0]` blocked by the card `cycle[1]` too."""
     return a_board([
         CardSeed("Story A: rows", parent=MILESTONE_TITLE),
         CardSeed("a1: rows", parent="Story A: rows"),
@@ -430,7 +412,7 @@
         CardSeed("s1: cols one", parent="Story S: cols", status="done"),
         CardSeed("s2: cols two", parent="Story S: cols", blocked_by=["s1: cols one"]),
         CardSeed("s3: cols three", parent="Story S: cols", blocked_by=["s2: cols two"]),
-    ])
+    ], *others, cycle=cycle)
 
 
 def test_a_story_preview_shows_only_that_story_with_no_integrate():
```

- [ ] **Step 4: The second half**

Append two blank lines and then this code to the end of
`tests/modules/runs/application/services/test_dry_run_service.py`:

```python
@pytest.mark.parametrize("story_status, subtask_status, already_done", [
    pytest.param("todo", "done", True, id="todo-done"),
    pytest.param("done", "done", True, id="done-done"),
    pytest.param("canceled", "todo", False, id="canceled-todo"),
])
def test_a_story_with_nothing_to_run_previews_no_level(story_status, subtask_status, already_done):
    w = a_board([
        CardSeed("Story A: rows", parent=MILESTONE_TITLE),
        CardSeed("Story S: cols", parent=MILESTONE_TITLE, status=story_status),
        CardSeed("s1: cols one", parent="Story S: cols", status=subtask_status),
        CardSeed("s2: cols two", parent="Story S: cols", status=subtask_status, blocked_by=["s1: cols one"]),
    ])
    entry = {"kind": "story", "id": w.ids["Story S: cols"], "title": "Story S: cols"}

    with leaving_nothing(w):
        answer = a_story_preview(w)

    assert answer == {
        "max_concurrent": 1, "levels": [], "already_done": [entry] if already_done else [], "integrate": None,
    }


def test_a_story_preview_refuses_an_open_blocker_before_any_lookup():
    w = two_stories([
        CardSeed("Story T: cells", parent=MILESTONE_TITLE, blocked_by=["Story A: rows"]),
        CardSeed("t1: cells", parent="Story T: cells"),
    ])

    with leaving_nothing(w), pytest.raises(StoryBlockedError) as caught:
        a_story_preview(w, "<Story T: cells>")

    assert (caught.value.story_id, caught.value.blockers) == (w.ids["Story T: cells"], (w.ids["Story A: rows"],))


@pytest.mark.parametrize("needle, text", [
    pytest.param("no such story", 'no story card matching "no such story"', id="none"),
    pytest.param("Story", 'ambiguous story "Story"', id="several"),
    pytest.param(f"<{MILESTONE_TITLE}>", f'card "<{MILESTONE_TITLE}>" is a milestone, not a story', id="milestone"),
    pytest.param("orchestration", 'no story card matching "orchestration"', id="milestone title"),
    pytest.param("<s1: cols one>", 'card "<s1: cols one>" is a subtask, not a story', id="subtask"),
])
def test_a_story_preview_refuses_a_needle_that_is_not_one_story(needle, text):
    w = two_stories()

    with leaving_nothing(w), pytest.raises(StoryNotFoundError, match=re.escape(named(text, w))):
        a_story_preview(w, needle)


def test_a_story_preview_refuses_a_relative_root_before_reading_the_board():
    w = no_board()

    with leaving_nothing(w), pytest.raises(
        ValueError, match=re.escape("preflight needs an absolute root, got PosixPath('repo')"),
    ):
        a_story_preview(w, "Story S: cols", root=Path("repo"))


def test_a_story_preview_refuses_a_cycle_anywhere_in_the_milestone():
    w = two_stories(story(5), story(6, blocked_by=["Story 5"]), cycle=("Story 5", "Story 6"))
    text = named("cyclic blocked_by among siblings: <Story 5>, <Story 6>", w)

    with leaving_nothing(w), pytest.raises(CensusOrderError, match=re.escape(text)):
        a_story_preview(w)


def test_a_story_preview_refuses_a_misshapen_story_before_any_lookup():
    w = a_board(story(1, status="done"), a_deep_story(4, blocked_by=["Story 1"]))
    git(REPO, "branch", tip_of(w, "Story 1 subtask 1"), "main")

    with leaving_nothing(w), pytest.raises(CardShapeError) as caught:
        a_story_preview(w, "<Story 4>")

    assert str(caught.value) == named(shape_refusal(f"<{MILESTONE_TITLE}>", MILESTONE_TITLE, DEEP_4), w)


def test_a_story_preview_ignores_a_misshapen_sibling():
    w = two_stories()
    expected = a_story_preview(w)
    added(w, story(4, subtasks=0))

    assert a_story_preview(w) == expected
    with pytest.raises(CardShapeError):
        milestone_preview(w)


def test_a_story_preview_lets_a_failed_lookup_propagate():
    w = a_blocked_story("done")
    tip = tip_of(w, "a1: rows")
    text = failed_lookup(w, tip)

    with leaving_nothing(w, looked_up=[tip]), pytest.raises(WorkflowStepError) as caught:
        a_story_preview(w)

    assert str(caught.value) == text


def stem_of(w: Wired, n: int) -> str:
    """The branch prefix a board run derives for `Milestone <n>` when none is given."""
    title = f"Milestone {n}"
    return DERIVED(CardNode(id=w.ids[title], title=title, status="todo"))


def milestone_entry(w: Wired, n: int, prefix: str, base: str, max_concurrent: int = 4) -> dict[str, Any]:
    """The entry a board preview gives `Milestone <n>` under `prefix` on `base`."""
    title = f"Milestone {n}"
    tree = w.app.ports.runs.board.tree(w.ids[title], repo_dir=REPO)
    return {
        "milestone_id": w.ids[title],
        "title": title,
        "branch_prefix": prefix,
        "base_branch": base,
        "plan": dry_run_payload(
            flatten_milestone(tree).stories, repo_dir=REPO, branch_prefix=prefix, base_branch=base,
            max_concurrent=max_concurrent,
        ),
    }


def milestone_ids(answer: dict[str, Any]) -> list[list[str]]:
    """The ids of the milestones of each level of `answer`."""
    return [[entry["milestone_id"] for entry in level["milestones"]] for level in answer["levels"]]


def keys_anywhere(value: object) -> set[str]:
    if isinstance(value, dict):
        return set(value) | {key for each in value.values() for key in keys_anywhere(each)}
    if isinstance(value, list):
        return {key for each in value for key in keys_anywhere(each)}
    return set()


def test_a_board_preview_shows_every_open_milestone_by_level():
    w = milestones(a_milestone(1), a_milestone(2, blocked_by=["Milestone 1"]))

    with leaving_nothing(w):
        answer = board_preview(w)

    assert answer == {
        "board": True,
        "max_concurrent": 4,
        "levels": [
            {"level": 0, "milestones": [milestone_entry(w, 1, stem_of(w, 1), "main")]},
            {"level": 1, "milestones": [milestone_entry(w, 2, stem_of(w, 2), f"{stem_of(w, 1)}-integrate")]},
        ],
    }
    assert (
        list(answer), [list(level) for level in answer["levels"]],
        [list(entry) for level in answer["levels"] for entry in level["milestones"]],
        {"ok", "run_id"} & keys_anywhere(answer),
    ) == (
        ["board", "max_concurrent", "levels"], [["level", "milestones"]] * 2,
        [["milestone_id", "title", "branch_prefix", "base_branch", "plan"]] * 2,
        set(),
    )


def test_a_board_preview_derives_prefixes_from_a_given_prefix_and_drops_done_milestones():
    w = milestones(
        a_milestone(1, status="done"), a_milestone(2, blocked_by=["Milestone 1"]),
        a_milestone(3, blocked_by=["Milestone 2"]),
    )
    second = f"sprint9-{stem_of(w, 2)}"

    with leaving_nothing(w, looked_up=[f"sprint9-{stem_of(w, 1)}-integrate"]):
        answer = board_preview(w, branch_prefix_of=SPRINT, max_concurrent=2)

    assert answer == {
        "board": True,
        "max_concurrent": 2,
        "levels": [
            {"level": 0, "milestones": [milestone_entry(w, 2, second, "main", 2)]},
            {"level": 1, "milestones": [
                milestone_entry(w, 3, f"sprint9-{stem_of(w, 3)}", f"{second}-integrate", 2),
            ]},
        ],
    }


def test_an_empty_board_previews_no_levels():
    w = wired(initialized=True)

    with leaving_nothing(w):
        answer = board_preview(w)

    assert answer == {"board": True, "max_concurrent": 4, "levels": []}


def test_independent_milestones_preview_on_the_base_branch():
    w = milestones(a_milestone(1), a_milestone(2))

    with leaving_nothing(w):
        answer = board_preview(w)

    assert [[entry["base_branch"] for entry in level["milestones"]] for level in answer["levels"]] == [["main", "main"]]


@pytest.mark.parametrize("prefix_of, given_prefix", [
    pytest.param(DERIVED, "", id="derived-prefix"),
    pytest.param(SPRINT, "sprint9-", id="given-prefix"),
])
def test_a_milestone_previews_on_its_open_blockers_integrate_branch(prefix_of, given_prefix):
    w = milestones(a_milestone(1), a_milestone(2, blocked_by=["Milestone 1"]))
    base = f"{given_prefix}{stem_of(w, 1)}-integrate"

    with leaving_nothing(w):
        answer = board_preview(w, branch_prefix_of=prefix_of)

    (entry,) = answer["levels"][1]["milestones"]
    (row,) = entry["plan"]["levels"][0]["stories"]
    assert (entry["base_branch"], row["root"], row["subtasks"][0]["base"]) == (base, base, base)


@pytest.mark.parametrize("present", [
    pytest.param(True, id="branch-kept"),
    pytest.param(False, id="branch-gone"),
])
def test_a_milestone_previews_on_a_done_blockers_branch_only_while_it_exists_locally(present):
    w = milestones(a_milestone(1, status="done"), a_milestone(2, blocked_by=["Milestone 1"]))
    branch = f"{stem_of(w, 1)}-integrate"
    if present:
        git(REPO, "branch", branch, "main")

    with leaving_nothing(w, looked_up=[branch]):
        answer = board_preview(w)

    assert answer["levels"][0]["milestones"][0]["base_branch"] == (branch if present else "main")


@pytest.mark.parametrize("status", ["merged", "canceled", "archived"])
def test_a_landed_blocker_is_never_looked_up(status):
    w = milestones(a_milestone(1, status=status), a_milestone(2, blocked_by=["Milestone 1"]))
    git(REPO, "branch", f"{stem_of(w, 1)}-integrate", "main")

    with leaving_nothing(w):
        answer = board_preview(w)

    assert (milestone_ids(answer), answer["levels"][0]["milestones"][0]["base_branch"]) == (
        [[w.ids["Milestone 2"]]], "main",
    )


def test_the_one_open_blocker_among_landed_and_unknown_ones_is_the_base():
    w = milestones(
        a_milestone(1), a_milestone(2, status="merged"),
        a_milestone(3, blocked_by=["Milestone 1", "Milestone 2", "Story 1"]),
    )

    with leaving_nothing(w):
        answer = board_preview(w)

    bases = {entry["title"]: entry["base_branch"] for level in answer["levels"] for entry in level["milestones"]}
    assert bases == {"Milestone 1": "main", "Milestone 3": f"{stem_of(w, 1)}-integrate"}


def a_milestone_cycle() -> Wired:
    return milestones(
        a_milestone(1), a_milestone(2, blocked_by=["Milestone 1"]), cycle=("Milestone 1", "Milestone 2"),
    )


def a_non_uuid_milestone() -> Wired:
    return under_id(milestones(a_milestone(1)), "Milestone 1", "not-a-uuid")


def a_shared_derived_prefix() -> Wired:
    return milestones(a_milestone("twin"), a_milestone("Twin"), uuids=())


def two_open_blockers() -> Wired:
    return milestones(a_milestone(1), a_milestone(2), a_milestone(3, blocked_by=["Milestone 1", "Milestone 2"]))


def a_blocker_sharing_a_prefix() -> Wired:
    return milestones(a_milestone("twin", status="done"), a_milestone("Twin", blocked_by=["Milestone twin"]), uuids=())


def a_misshapen_milestone() -> Wired:
    return milestones(a_milestone(5), [CardSeed("Story 5 subtask 2", parent="Story 5")])


@pytest.mark.parametrize("given, overrides, error, text", [
    pytest.param(a_milestone_cycle, {}, DependencyCycleError,
                 "dependency cycle among milestones #<Milestone 1>, #<Milestone 2>", id="milestone-cycle"),
    pytest.param(a_non_uuid_milestone, {}, ValueError, "not a card id: 'not-a-uuid'", id="non-uuid-milestone"),
    pytest.param(a_shared_derived_prefix, {}, ValueError,
                 "milestones <Milestone twin> and <Milestone Twin> share the branch prefix 'milestone-twin-00000000'",
                 id="shared-derived-prefix"),
    pytest.param(two_open_blockers, {}, MilestoneBlockersError, "chain them", id="two-open-blockers"),
    pytest.param(a_blocker_sharing_a_prefix, {}, ValueError,
                 "milestones <Milestone Twin> and <Milestone twin> share the branch prefix 'milestone-twin-00000000'",
                 id="blocker-shares-a-prefix"),
    pytest.param(no_board, {"max_concurrent": 0}, ValueError, "max_concurrent must be at least 1, got 0",
                 id="bound-zero"),
    pytest.param(no_board, {"base_branch": ""}, ValueError, "a board run needs a base branch", id="blank-base"),
    pytest.param(a_misshapen_milestone, {}, CardShapeError,
                 shape_refusal("<Milestone 5>", "Milestone 5", UNCHAINED_5), id="misshapen-milestone"),
])
def test_a_board_preview_refusal_writes_nothing(given, overrides, error, text):
    w = given()

    with leaving_nothing(w), pytest.raises(error, match=re.escape(named(text, w))):
        board_preview(w, **overrides)


def test_a_board_preview_lets_a_failed_lookup_propagate():
    w = milestones(a_milestone(1, status="done"), a_milestone(2, blocked_by=["Milestone 1"]))
    branch = f"{stem_of(w, 1)}-integrate"
    text = failed_lookup(w, branch)

    with leaving_nothing(w, looked_up=[branch]), pytest.raises(WorkflowStepError) as caught:
        board_preview(w)

    assert str(caught.value) == text


def test_a_board_preview_checks_no_claim():
    w = milestones(a_milestone(1))
    records = w.app.ports.runs.records
    records.locate(REPO)
    with records.hold(OTHER_RUN, [card_claim(w.ids["Milestone 1"])]) as token:
        records.hand_off(token)

    with leaving_nothing(w):
        answer = board_preview(w)

    assert milestone_ids(answer) == [[w.ids["Milestone 1"]]]
    with pytest.raises(ClaimedError):
        w.board_preflights().preflight(root=REPO, base_branch="main", branch_prefix_of=DERIVED)
```

Run: `uv run ruff check tests/modules/runs && uv run pytest -q --durations=5 tests/modules/runs/application/services/test_dry_run_service.py`
Expected: `All checks passed!` and `57 passed`, no test over 1 s.

- [ ] **Step 5: See each test fail for the right reason**

A migrated test is green from the start, so break the code under test and see the tests that own the behaviour fail.
Save this as `/tmp/rc70b-mutate.py` (it is not committed; it puts each file back even when it fails):

```python
import pathlib
import re
import subprocess

RUNS = pathlib.Path("unlit/modules/runs/application")
DRY, CENSUS = RUNS / "services/dry_run_service.py", RUNS / "services/story_census_service.py"
BOARD, BASES = RUNS / "services/board_preflight_service.py", RUNS / "logic/milestone_bases.py"
PREFIXES, FIND = RUNS / "logic/board_prefixes.py", RUNS / "logic/find_story.py"
TESTS = "tests/modules/runs/application/services/test_dry_run_service.py"
FULL = "        full = flatten_milestone(tree)\n"
CYCLES = "        assert_no_blocker_cycles(full.stories)\n"
TREE = "        tree = self._board.tree(match.milestone.id, repo_dir=root)\n"
STORY_ROOT = "        match = find_story("
SHAPE = "        assert_card_shape(tree, only=story.id)\n"
LEVELS = "        levels = board_levels(all_roots)\n"
READ = "        all_roots = self._board.roots(repo_dir=root)\n"
LOCAL = '{branch for branch in lookups if self._steps.ref_exists(root, f"refs/heads/{branch}")}'
LOOKUP = '        self._steps.ref_exists(root, "refs/heads/main")\n'
MUTANTS = {
    "a story lists no done work": (
        DRY, "already_done_entries([each for each in plan.stories if each.id == match.story.id])", "[]",
    ),
    "a story preview looks a branch up first": (CENSUS, FULL, LOOKUP + FULL),
    "a sibling's shape is a refusal": (CENSUS, SHAPE, "        assert_card_shape(tree)\n"),
    "a story's shape is not judged": (CENSUS, SHAPE, ""),
    "a story preview writes": (
        DRY, TREE, TREE + '        self._board.comment_add(match.story.id, "seen", author="unlit", repo_dir=root)\n',
    ),
    "the board before the story's root": (
        DRY, '        if not root.is_absolute():\n            raise ValueError(f"preflight needs an absolute root, got {root!r}")\n'
        + STORY_ROOT, STORY_ROOT,
    ),
    "a milestone names a story": (FIND, "    if any(root.id == wanted for root in pool):\n", "    if False:\n"),
    "a subtask names a story": (FIND, "    if any(_has_id(match.story.children, wanted) for match in stories):\n", "    if False:\n"),
    "the first of several stories": (FIND, "    if len(matches) == 1:\n", "    if matches:\n"),
    "a board preview checks the claims": (DRY, "self._board_preflight.read(", "self._board_preflight.preflight("),
    "a board preview writes": (
        BOARD, LEVELS, LEVELS + '        for card in all_roots:\n            self._board.comment_add(card.id, "seen", author="unlit", repo_dir=root)\n',
    ),
    "every integrate branch is local": (BOARD, LOCAL, "set(lookups)"),
    "a landed blocker is unlanded": (BASES, " or not is_landed(blocker.status)]", " or True]"),
    "a board at one lane fewer": (
        DRY, "base_branch=pre.bases[card.id], max_concurrent=max_concurrent,",
        "base_branch=pre.bases[card.id], max_concurrent=max_concurrent - 1,",
    ),
    "a board's shape is not judged": (BOARD, "            assert_card_shape(card)\n", "            pass\n"),
    "a shared prefix passes": (PREFIXES, "        if prefix in owners:\n", "        if False:\n"),
    "two blockers pass": (BASES, "        if len(candidates) > 1:\n", "        if False:\n"),
    "the board before the arguments": (
        BOARD, '        if max_concurrent < 1:\n            raise ValueError(f"max_concurrent must be at least 1, got {max_concurrent}")\n        if not base',
        '        self._board.roots(repo_dir=root)\n        if max_concurrent < 1:\n            raise ValueError(f"max_concurrent must be at least 1, got {max_concurrent}")\n        if not base',
    ),
}
for name, (path, old, new) in MUTANTS.items():
    whole = path.read_text(encoding="utf-8")
    assert whole.count(old) == 1, (name, whole.count(old))
    try:
        path.write_text(whole.replace(old, new), encoding="utf-8")
        out = subprocess.run(["uv", "run", "pytest", "-q", "--tb=no", TESTS], capture_output=True, text=True).stdout
    finally:
        path.write_text(whole, encoding="utf-8")
    print(f"== {name}")
    print("\n".join(re.sub(r"^FAILED .*?::| - .*", "", line) for line in out.splitlines() if line.startswith("FAILED")))
```

Run: `export TMPDIR=/tmp/rc70b-tmp; python3 /tmp/rc70b-mutate.py; git status --short unlit` (about 100 s; give it a
timeout of 5 minutes)

Expected, of the second half (tests of the first half fail under some mutants too, and are not listed), and no line from
`git status`:

| Mutant | Fails |
|---|---|
| a story lists no done work | the rows `todo-done` and `done-done` of `test_a_story_with_nothing_to_run_previews_no_level` |
| a story preview looks a branch up first | the three rows of `test_a_story_with_nothing_to_run_previews_no_level`, `test_a_story_preview_refuses_an_open_blocker_before_any_lookup`, `test_a_story_preview_refuses_a_cycle_anywhere_in_the_milestone`, `test_a_story_preview_refuses_a_misshapen_story_before_any_lookup`, `test_a_story_preview_lets_a_failed_lookup_propagate` |
| a sibling's shape is a refusal | `test_a_story_preview_ignores_a_misshapen_sibling`, the three rows of `test_a_story_with_nothing_to_run_previews_no_level` (their sibling has no subtask) |
| a story's shape is not judged | `test_a_story_preview_refuses_a_misshapen_story_before_any_lookup` |
| a story preview writes | the same seven ids as `a story preview looks a branch up first` |
| the board before the story's root | `test_a_story_preview_refuses_a_relative_root_before_reading_the_board` |
| a milestone names a story | the needle row `milestone` |
| a subtask names a story | the needle row `subtask` |
| the first of several stories | the needle row `several` |
| a board preview checks the claims | `test_a_board_preview_checks_no_claim`, and each board preview with an open milestone (the clock is read) |
| a board preview writes | each board preview with a card, among them five rows of `test_a_board_preview_refusal_writes_nothing` |
| every integrate branch is local | both rows of `test_a_milestone_previews_on_a_done_blockers_branch_only_while_it_exists_locally`, `test_a_board_preview_derives_prefixes_from_a_given_prefix_and_drops_done_milestones`, `test_a_board_preview_lets_a_failed_lookup_propagate` |
| a landed blocker is unlanded | the three rows of `test_a_landed_blocker_is_never_looked_up`, `test_the_one_open_blocker_among_landed_and_unknown_ones_is_the_base` |
| a board at one lane fewer | `test_a_board_preview_shows_every_open_milestone_by_level`, `test_a_board_preview_derives_prefixes_from_a_given_prefix_and_drops_done_milestones` |
| a board's shape is not judged | the row `misshapen-milestone` |
| a shared prefix passes | the rows `shared-derived-prefix` and `blocker-shares-a-prefix` |
| two blockers pass | the row `two-open-blockers` |
| the board before the arguments | the rows `bound-zero` and `blank-base` |

Seven ids fail under no mutant, or only for what they leave behind. Flip their expectations instead. Save this as
`/tmp/rc70b-flip.py` (not committed; it puts the file back):

```python
import pathlib
import subprocess

TEST = pathlib.Path("tests/modules/runs/application/services/test_dry_run_service.py")
FLIPS = {
    "canceled-todo": ('"canceled", "todo", False', '"canceled", "todo", True'),
    "none": ("'no story card matching \"no such story\"'", "'Xno story'"),
    "milestone title": ("'no story card matching \"orchestration\"'", "'Xno story'"),
    "anywhere_in_the_milestone": ('"cyclic blocked_by among siblings: <Story 5>, <Story 6>", w', '"Xcyclic", w'),
    "empty_board": ('"max_concurrent": 4, "levels": []}', '"max_concurrent": 4, "levels": [1]}'),
    "milestone-cycle": ('"dependency cycle among milestones #', '"Xdependency cycle among milestones #'),
    "non-uuid-milestone": ('"not a card id', '"Xnot a card id'),
}
whole = TEST.read_text(encoding="utf-8")
for name, (old, new) in FLIPS.items():
    assert whole.count(old) == 1, (name, whole.count(old))
    try:
        TEST.write_text(whole.replace(old, new), encoding="utf-8")
        out = subprocess.run(["uv", "run", "pytest", "-q", "--tb=line", str(TEST)], capture_output=True, text=True).stdout
    finally:
        TEST.write_text(whole, encoding="utf-8")
    print(f"== {name}")
    print("\n".join(line.split("::")[1] for line in out.splitlines() if line.startswith("FAILED")))
```

Run: `python3 /tmp/rc70b-flip.py; grep -n "Xno story\|Xcyclic\|Xdependency\|Xnot a card" tests/modules/runs/application/services/test_dry_run_service.py`
Expected: under each name, the one id it names, and no line from `grep`.

- [ ] **Step 6: The map notes**

Seven notes of `docs/project/engine-test-map/test_cli.md` name what the fakes did. Save this patch as
`/tmp/rc70b-map.patch` and run `git apply --unidiff-zero /tmp/rc70b-map.patch`:

```diff
diff --git a/docs/project/engine-test-map/test_cli.md b/docs/project/engine-test-map/test_cli.md
index b6edcece..eca286c9 100644
--- a/docs/project/engine-test-map/test_cli.md
+++ b/docs/project/engine-test-map/test_cli.md
@@ -640,2 +640,2 @@ For the `run` command: `CN` is `tests/cli/commands/test_run.py`; `XA` is `tests/
-| `test_the_board_dry_run_previews_every_open_milestone_by_level_and_writes_nothing:3575` | reshaped | `DY::test_a_board_preview_shows_every_open_milestone_by_level` | CLI and real `brd`/git → the service over fakes; "writes nothing" → the journal and the board's `writes` |
-| `test_the_board_dry_run_derives_prefixes_from_a_given_prefix_and_drops_done_milestones:3681` | reshaped | `DY::test_a_board_preview_derives_prefixes_from_a_given_prefix_and_drops_done_milestones` | CLI and real `brd`/git → the service over fakes; "writes nothing" → the journal and the board's `writes` |
+| `test_the_board_dry_run_previews_every_open_milestone_by_level_and_writes_nothing:3575` | reshaped | `DY::test_a_board_preview_shows_every_open_milestone_by_level` | CLI and real `brd`/git → the service over the wired program; "writes nothing" → every row of the databases and the refs the same before and after, no `git` run |
+| `test_the_board_dry_run_derives_prefixes_from_a_given_prefix_and_drops_done_milestones:3681` | reshaped | `DY::test_a_board_preview_derives_prefixes_from_a_given_prefix_and_drops_done_milestones` | CLI and real `brd`/git → the service over the wired program; "writes nothing" → every row of the databases and the refs the same before and after, no `git` run but the lookup of the done blocker's integrate branch |
@@ -644 +644 @@ For the `run` command: `CN` is `tests/cli/commands/test_run.py`; `XA` is `tests/
-| `test_the_board_dry_run_puts_independent_milestones_on_the_base_branch:3788` | reshaped | `DY::test_independent_milestones_preview_on_the_base_branch` | CLI and real `brd`/git → the service over fakes; "writes nothing" → the journal and the board's `writes` |
+| `test_the_board_dry_run_puts_independent_milestones_on_the_base_branch:3788` | reshaped | `DY::test_independent_milestones_preview_on_the_base_branch` | CLI and real `brd`/git → the service over the wired program; "writes nothing" → every row of the databases and the refs the same before and after, no `git` run |
@@ -648 +648 @@ For the `run` command: `CN` is `tests/cli/commands/test_run.py`; `XA` is `tests/
-| `test_the_board_dry_run_stacks_on_the_one_open_blocker_among_landed_and_unknown_ones:3970` | reshaped | `DY::test_the_one_open_blocker_among_landed_and_unknown_ones_is_the_base` | CLI and real `brd`/git → the service over fakes; "writes nothing" → the journal and the board's `writes` |
+| `test_the_board_dry_run_stacks_on_the_one_open_blocker_among_landed_and_unknown_ones:3970` | reshaped | `DY::test_the_one_open_blocker_among_landed_and_unknown_ones_is_the_base` | CLI and real `brd`/git → the service over the wired program; "writes nothing" → every row of the databases and the refs the same before and after, no `git` run; the unknown blocker is a card that is no milestone |
@@ -651 +651 @@ For the `run` command: `CN` is `tests/cli/commands/test_run.py`; `XA` is `tests/
-| `test_the_board_dry_run_lets_a_git_error_from_a_non_repository_propagate:4130` | reshaped | `DY::test_a_board_preview_lets_a_failed_lookup_propagate` | a git failure is `WorkflowStepError`, answered `WorkflowStepFailed` (Finding 37) |
+| `test_the_board_dry_run_lets_a_git_error_from_a_non_repository_propagate:4130` | reshaped | `DY::test_a_board_preview_lets_a_failed_lookup_propagate` | the repository's `.git` is gone; a git failure is `WorkflowStepError`, answered `WorkflowStepFailed` (Finding 37) |
@@ -929 +929 @@ For the `run` command: `CN` is `tests/cli/commands/test_run.py`; `XA` is `tests/
-| `test_readers_never_take_a_lease_or_a_lock:12064` | reshaped | `R::test_reading_writes_nothing`, `RR::test_reading_writes_nothing`, `RL::test_reading_writes_nothing`, `RN::test_a_refusal_is_the_same_with_or_without_dry_run`, `DY::test_a_board_preview_checks_no_claim` | the status and `runs` halves; `logs` half: `RL::test_reading_writes_nothing`; the dry run half: no `hold`, no claim read |
+| `test_readers_never_take_a_lease_or_a_lock:12064` | reshaped | `R::test_reading_writes_nothing`, `RR::test_reading_writes_nothing`, `RL::test_reading_writes_nothing`, `RN::test_a_refusal_is_the_same_with_or_without_dry_run`, `DY::test_a_board_preview_checks_no_claim` | the status and `runs` halves; `logs` half: `RL::test_reading_writes_nothing`; the dry run half: under another run's live claim the board previews, every row of the databases the same before and after |
@@ -1067 +1067 @@ For the `run` command: `CN` is `tests/cli/commands/test_run.py`; `XA` is `tests/
-| `test_dry_run_story_refuses_an_open_blocker_before_any_lookup:16225` | reshaped | `DY::test_a_story_preview_refuses_an_open_blocker_before_any_lookup` | CLI and real `brd`/git → the service over fakes; "writes nothing" → the journal and the board's `writes` |
+| `test_dry_run_story_refuses_an_open_blocker_before_any_lookup:16225` | reshaped | `DY::test_a_story_preview_refuses_an_open_blocker_before_any_lookup` | CLI and real `brd`/git → the service over the wired program; "writes nothing" → every row of the databases and the refs the same before and after, no `git` run |
```

Run: `uv run pytest -q tests/architecture`
Expected: all pass.

- [ ] **Step 7: Check that nothing lost its last user, and the ids**

```bash
export TMPDIR=/tmp/rc70b-tmp
for name in seed_milestone seed_story seed_board_milestone seed_misshapen_story seed_misshapen_board_milestone branch_of shape_problem a_bare_rig; do
  echo "$name: $(grep -rlw "$name" tests/modules/runs --include=*.py | grep -v board_seeds | tr '\n' ' ')"
done
grep -n "Rig\|FakeBoardPort\|story_rig" tests/modules/runs/application/services/test_dry_run_service.py
uv run pytest --collect-only -q tests/modules/runs/application/services/test_dry_run_service.py | grep :: > /tmp/rc70b-after.txt
diff /tmp/rc70b-before.txt /tmp/rc70b-after.txt && echo same
```

Expected: a file after every name (`story_rig.py` for `seed_milestone`, `test_run.py` or
`test_milestone_run_service.py` among the others'), no line from `grep -n`, then `same`. So no fake, port test,
`LEGACY_RUNS` entry or shared helper is deleted in this card.

- [ ] **Step 8: Gates and commit**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict` (the suite takes about 6 minutes: run it with
a timeout of 10 minutes or in the background)
Expected: all green.

```bash
git add tests/modules/runs/application docs/project/engine-test-map/test_cli.md
git status --short
git commit -F - <<'MSG'
tests(runs): the rest of dry_run_service runs the real code

Every test from test_a_story_with_nothing_to_run_previews_no_level to the end of the file runs DryRunService over the
wired program, as the first half does (RC.70a), so the file names no fake of unlit's own code. An integrate branch is a
real git branch, a claim is another run's live lease, a failing lookup is a repository whose .git is gone, and a bad
argument is refused on a board never made. wired.py gains under_id: a root card imported under an id that is no UUID. No
id is dropped. The old rig and its seeds still serve test_run.py, helpers.py and the engine tests, so LEGACY_RUNS is
unchanged.

The code wins: how often the board is read is visible in no real read; a failing lookup is compared by its text with the
same lookup made directly, not by identity; the real board keeps no edge to a card it does not have, so the unknown
blocker is a story card; a board takes no two seeds of one title here, so the twins differ in case and derive one prefix.

Map: seven notes of test_cli.md say what the tests assert now in place of the fakes.

Time: the file's 57 tests in about 5 s with temporary files in RAM, none over 1 s.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
MSG
```

Put the time you measured in Step 4 in the message. Expected from `git status --short`: the four files of this plan and
no other.
