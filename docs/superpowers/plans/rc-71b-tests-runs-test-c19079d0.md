# RC.71b tests(runs): test_lane_service.py (the rest) runs the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** every test function of `tests/modules/runs/application/services/test_lane_service.py` from
`test_a_resume_hands_on_the_plans_checkpoint_and_never_reads_the_open_one` to the end of the file runs the real code over
`wired(...)`, and the file's old rig is gone.

**Architecture:** the first half's helpers (RC.71a) are widened: `HeldLane.run` takes the story whose lane it runs,
`held_lane` can resume a run, and `a_merged_board()` puts on the real board a story with two blockers. A failure is a real
condition: a pause, a killed run, a missing branch, a red suite, a refused board lock, a trigger in the real SQLite store.

**Tech Stack:** Python 3.13, pytest, `uv`, real `git`, SQLite in the sandbox, `xarch`.

**Spec:** this flow has no spec file. The card (`c19079d0`, summarized below) is the spec. It binds the milestone's spec and
plan, which are not in this tree: `git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` and
`git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md`.

Every code block below was run in this worktree before the plan was written: the file's 50 tests pass, every flip and
mutant of Step 5 turns its tests red, and with the whole change in place
`uv run pytest -q` answered 16050 passed in 296 s, and `ruff` and `xarch check --strict` were green.

---

## The card (the spec of this plan)

Card RC.71b, subtask of story "SG Runs onto real code", milestone M09 Real-code tests. Plan: Story G, Task 71, the second
card of its split.

**Deliverable:** every test function from `test_a_resume_hands_on_the_plans_checkpoint_and_never_reads_the_open_one` to the
end of the file runs the real code over `wired(...)`, with its ids kept or named under `Dropped:`. Any old builder whose
last user this card moves is removed. A fake or helper with no user left is deleted with its port test and its
`LEGACY_RUNS` entry. Green on its own.

**Story G rules for each batch:**
- An assertion on a fake's calls or journal becomes an assertion on what the store recorded, what the board holds, what
  the repository holds, or what an edge recorded.
- A scripted exception of a fake of own code becomes the condition that makes the real code raise it; where no edge
  reaches it, the case is `fake-only`.
- A test over 1 s is reported with where the time goes; a file whose tests average over 150 ms is reported too.

**The migration recipe:** (1) record the ids; (2) read the file; (3) swap the wiring to `wired`, paths under `SANDBOX`;
(4) see each test fail for the right reason; (5) move the assertions off own-code fakes; (6) inject failures at the edge
or as a real condition, else drop the case by name; (7) delete what nothing names; (8) check times, ids and
`tests/architecture`; (9) gates and commit.

**Out of scope:** the other Story G batches; other modules' tests; `tests/fakes/edges.py`,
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
- A row of `docs/project/engine-test-map/` that names a removed test is updated in this card.
- No test reads or asserts on the wall clock.
- The repository is public: no private name or personal path in code, tests or docs.
- Where the card and the code disagree, the code wins (said in the commit message).
- A card starts no run, never calls `unlit run` or `unlit resume` against the real board, and pushes nothing.
- Gates, all green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Never `pkill`, `killall` or `kill` by pattern; stop a stuck test with `timeout`.

## Review Focus

1. A resume that starts a subtask over, or continues the wrong checkpoint: the resume test gives `s1` a plan's checkpoint
   older than its open one and `s2` an open one the plan does not name; the merged test does the same for the resolver.
2. A merged base that is half built when the process dies: row `the storys resolver checkpoint` kills the first run while
   the resolver's agent works, its merge still in progress in the worktree.
3. A board that cannot be written while a run goes on: the refused-comment test replaces the board's lock file; the lane
   finishes, every comment stays queued, and the walk's own warnings keep their place.
4. A store that fails after a subtask is `done`: three rows (the pending comments unreadable, the queueing refused, the
   mark refused) and the story-row test read `s1` still `done` in the store.
5. The same run escalating twice at one phase: one comment per lease, none more for a second escalation under one lease.

## What the old assertions become

| Old (fake) | New (real) |
|---|---|
| `open_checkpoints` raising when read | open checkpoints that would change the walk if they were read: a newer one of `s1` (`implement`) and one of `s2`. The plan's is `s1`'s `plan` turn, whose recorded attempt is reused, so the first agent is `validate_plan` and the done comment says `(resumed at plan)` |
| `journal == []` | no row written after the plan's, no agent launched, every `git` ref as it was |
| `ref_exists`, `ensure_worktree`, `merge_tip`, `verify_suite` entries | the base's branch holds both tips, `b`'s first and `a`'s merged into it; the suite ran in its worktree, then in `j1`'s |
| `resolved={"MERGE_HEAD": ...}` and a resume | a first run killed while the resolver ran; without its checkpoint, the unfinished merge would fail the base |
| another card's resolver checkpoint | one under another digest: handed on, it would fail the base |
| `refs={A: False}`, `SuiteVerdict("failed")` | `a`'s branch never made; `true` answering exit 1 |
| `merges={A: CONFLICT}, ends=[PARKED]` | two branches writing one file, and a pause asked while the resolver ran |
| `ensured=WorkflowStepError(...)` | a file where the base's worktree goes |
| an open subtask-less merged story | the closed one with its status `todo` in the plan: the real preflight refuses such a story (card shape), so no board gives it |
| two tokens handed to two posters | one run held, escalated twice, released, then resumed: the hold mints the second token |
| `SubtaskDrive("done", resumed_at=...)`, and `("done")` after a checkpoint | a run killed at its review, then resumed; the second row removes the branch, so the walk declines the checkpoint |
| `board.lock_error` | the board's lock file replaced by a folder when the first comment is queued (`CallingClock`) |
| `rig.timeline()` | what the store holds at the moment each comment is queued (`CallingClock`) |
| `outbox.errors[...]` and the patched `record_story` | a pending comment that is not UTF-8; triggers that refuse the insert, the update, and the story's `done` |

**One id goes.** `test_an_escalated_drive_with_no_phase_still_posts_its_comment` is `fake-only`: the real engine names a
phase for every escalation (`pygents_engine.py`: the escalated phase, or `"?"` before any). The same rule is pinned
on `card_outcome_comment` by the row `escalated-with-no-phase` of `test_card_outcome_comment.py`; the map row goes and the
section of `engine-deviations.md` names that pin.

## File structure

- Modify: `tests/modules/runs/application/services/test_lane_service.py` (the old rig removed, the helpers widened, the
  second half rewritten)
- Modify: `docs/project/engine-test-map/test_orchestrate.md` (one row removed, four notes)
- Modify: `docs/project/engine-deviations.md` (the pin of one section)

No file is created. No fake is deleted: `services/story_rig.py` still names all six, so `LEGACY_RUNS` is unchanged.

---

### Task 1: The rest of the lane tests runs the real code

**Files:**
- Modify: `tests/modules/runs/application/services/test_lane_service.py`
- Modify: `docs/project/engine-test-map/test_orchestrate.md`
- Modify: `docs/project/engine-deviations.md`

**Interfaces:**
- Consumes, from `tests/modules/runs/application/wired.py`: `wired(cards=, now=, uuids=) -> Wired`, `CardSeed`, `git`,
  `SPREAD_UUIDS`, `TASK_PHASES`, `Wired.milestone_preflights()`, `Wired.engine()`, `Wired.lanes(run, poster)`,
  `Wired.run(run_id)`, `Wired.posts()`; from `tests/fakes/scripted_agent.py`: `ScriptedAgent`, `Answers`, `Play`; from
  `tests/fakes/fake_command_runner.py`: `a_result(stdout, returncode)`; from `tests/fakes/edges.py`: `DATA`,
  `fresh_sandbox()`.
- Produces: nothing another card uses. Everything new is private to the test file.

- [ ] **Step 1: Record the ids and the green start**

```bash
mkdir -p /tmp/rc71b-run && export TMPDIR=/tmp/rc71b-run
F=tests/modules/runs/application/services/test_lane_service.py
P=docs/superpowers/plans/rc-71b-tests-runs-test-c19079d0.md
uv run pytest --collect-only -q $F | grep :: > /tmp/rc71b-before.txt
wc -l < /tmp/rc71b-before.txt
timeout 100 uv run pytest -q $F
```

Expected: `51`, then `51 passed`. Export `TMPDIR` in every shell: it must be in RAM (`/tmp` is a tmpfs here); on disk the
file takes about a minute in place of 10 s.

The blocks of Steps 2 to 6 are long. This helper prints the fenced block that follows the marker `<!-- block: NAME -->` of
this plan, so you need not type them. Save it as `/tmp/rc71b-block.py`:

```python
import pathlib, sys
plan, name = sys.argv[1:]
after = pathlib.Path(plan).read_text().split(f"\n<!-- block: {name} -->\n")[1]
fence, rest = after.lstrip("\n").split("\n", 1)
print(rest.split("\n" + fence.rstrip("abcdefghijklmnopqrstuvwxyz") + "\n", 1)[0])
```

- [ ] **Step 2: Remove the old rig and widen the helpers**

The patch removes the old rig, its constants and its imports; `HeldLane` gains `token`, `root`, `tip` and a story for
`run`; `held_lane` gains `resume`; `StoppingClock` becomes `CallingClock`; `killed_at_implement` becomes `killed_at`.

```bash
python3 /tmp/rc71b-block.py $P head > /tmp/rc71b-head.patch && git apply /tmp/rc71b-head.patch
```

<!-- block: head -->
````diff
--- a/tests/modules/runs/application/services/test_lane_service.py
+++ b/tests/modules/runs/application/services/test_lane_service.py
@@ -1,8 +1,8 @@
 import contextlib
 import json
 import sqlite3
-from collections.abc import Callable, Iterator, Mapping, Sequence
-from dataclasses import dataclass, field, replace
+from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
+from dataclasses import dataclass, replace
 from datetime import UTC, datetime
 from functools import partial
 from pathlib import Path
@@ -11,28 +11,20 @@
 import pytest
 from typer.testing import CliRunner
 
-from tests.fakes.edges import fresh_sandbox
+from tests.fakes.edges import DATA, fresh_sandbox
 from tests.fakes.fake_clock import FakeClock
-from tests.fakes.fake_outbox_records import FakeOutboxRecords
-from tests.fakes.fake_run_records import FakeRunRecords
-from tests.fakes.fake_runs_board import FakeRunsBoard
-from tests.fakes.fake_subtask_driver import FakeSubtaskDriver
-from tests.fakes.fake_subtask_walker import FakeSubtaskWalker
-from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
+from tests.fakes.fake_command_runner import a_result
 from tests.fakes.scripted_agent import Answers, Play, ScriptedAgent
 from tests.modules.runs.application.wired import SPREAD_UUIDS, TASK_PHASES, CardSeed, Wired, git, wired
-from tests.modules.runs.builders import a_story_plan, a_subtask_plan
 from unlit.kernel.stop import StopSignal
 from unlit.kernel.time import Clock
-from unlit.modules.runs.application.logic.comments import compose_base_failed, compose_done, compose_escalated
+from unlit.modules.runs.application.logic.comments import compose_base_failed, compose_escalated
+from unlit.modules.runs.application.logic.merged_base import resolver_card_id
 from unlit.modules.runs.application.logic.supervisor_plan import supervisor_plan
-from unlit.modules.runs.application.services.base_only_lane_service import BaseOnlyLaneService
-from unlit.modules.runs.application.services.bases_service import BasesService
+from unlit.modules.runs.application.logic.worktree_path import worktree_for
 from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
 from unlit.modules.runs.application.services.lane_service import LaneService
 from unlit.modules.runs.application.services.run_comment_service import RunCommentService
-from unlit.modules.runs.application.services.story_recorder_service import StoryRecorderService
-from unlit.modules.runs.domain.comment import Comment
 from unlit.modules.runs.domain.errors import (
     BaseFailed,
     BoardError,
@@ -41,203 +33,15 @@
     WorkflowStepError,
 )
 from unlit.modules.runs.domain.lane import LaneEscalated, LaneOutcome, LaneStopped
-from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
-from unlit.modules.runs.domain.resume import RunCheckpoint
+from unlit.modules.runs.domain.models import SubtaskRun
+from unlit.modules.runs.domain.resume import CARD_WORKFLOW, RunCheckpoint
 from unlit.modules.runs.domain.stack import RootPlan
-from unlit.modules.runs.domain.steps import SubtaskDrive, SuiteVerdict, TipMerge, WalkEnd
-from unlit.modules.runs.domain.supervisor_plan import PlannedStory, SupervisorPlan
+from unlit.modules.runs.domain.supervisor_plan import SupervisorPlan
 
-REPO = Path("/w/repo")
-SUITE = ("uv run pytest",)
-TASK_DIGEST = "task-digest-1"
-S, J, J0, DONE_STORY, CLOSED_MERGED, OTHER_STORY = "S", "J", "J0", "D", "C", "K"
-A, B = "m7/a", "m7/b"
-BRANCH, BRANCH0 = "m7/base-j", "m7/base-j0"
-WT = Path("/w/repo/.claude/worktrees/m7/base-j")
-WT0 = Path("/w/repo/.claude/worktrees/m7/base-j0")
-TIP_ROOT = RootPlan(kind="tip", branch=A, blockers=("a",))
-ROOT = RootPlan(kind="merged", branch=BRANCH, blockers=("b", "a"))
-ROOT0 = RootPlan(kind="merged", branch=BRANCH0, blockers=("a", "b"))
-CLOSED_ROOT = RootPlan(kind="merged", branch="m7/base-c", blockers=("a", "b"))
-STORY_S = a_story_plan(S, ["a"], "todo", [a_subtask_plan("s1"), a_subtask_plan("s2")])
-STORY_J = a_story_plan(J, ["b", "a"], "todo", [a_subtask_plan("j1")])
-STORY_J0 = a_story_plan(J0, ["a", "b"], "todo", [])
-STORY_D = a_story_plan(DONE_STORY, ["a"], "done", [a_subtask_plan("d1", "done")])
-STORY_C = a_story_plan(CLOSED_MERGED, ["a", "b"], "done", [])
-S_TIP, J_TIP, J0_TIP, D_TIP, C_TIP = "m7/s2", "m7/j1", "m7/j0-tip", "m7/d1", "m7/c-tip"
-S_ROW = StoryRun(card_id=S, title="story S", level=0, status="pending")
-S1_ROW = SubtaskRun(card_id="s1", branch="m7/s1", base_branch=A, status="pending")
-S2_ROW = SubtaskRun(card_id="s2", branch="m7/s2", base_branch="m7/s1", status="pending")
-J_ROW = StoryRun(card_id=J, title="story J", level=1, status="pending")
-J1_ROW = SubtaskRun(card_id="j1", branch="m7/j1", base_branch=BRANCH, status="pending")
-PLANNED_S = PlannedStory(story=STORY_S, level=0, bases={"s1": A, "s2": "m7/s1"}, tip=S_TIP)
-PLANNED_J = PlannedStory(story=STORY_J, level=1, bases={"j1": BRANCH}, tip=J_TIP)
-CARDS = {S: ("s1", "s2"), J: ("j1",), J0: ()}
+S, J, DONE_STORY, CLOSED_MERGED, OTHER_STORY = "S", "J", "D", "C", "K"
 OTHERS_OUTCOME = LaneOutcome(kind="done", story=OTHER_STORY, level=0)
 PLAN_CHECKPOINT = "checkpoint 9 of s1"
-CLEAN = TipMerge(conflict=False, files=(), already_merged=False)
-CONFLICT = TipMerge(conflict=True, files=("src/app.py",), already_merged=False)
-DONE = WalkEnd("done")
-PARKED = WalkEnd("stopped", None, "stopped before verify")
-RED = "verification failed: uv run pytest — exit 1 — 1 failed"
-RESOLVER_CHECKPOINT = "checkpoint 7 of base-J"
-OTHER_RESOLVER_CHECKPOINT = "checkpoint 3 of base-K"
-RESUMED = "the tip it was resolving"
-BASES = StoryRun(card_id="bases", title="Merged bases", level=0, status="started")
-RESOLVER = SubtaskRun(card_id="base-J", branch=BRANCH, base_branch=B, status="started", worktree_path=WT)
-CUT = [("ref_exists", REPO, B), ("ref_exists", REPO, A), ("ensure_worktree", BRANCH, B, WT, REPO)]
-MERGE_A = ("merge_tip", REPO, WT, BRANCH, B, A)
-VERIFY = ("verify_suite", WT, SUITE, False)
-HEAD = ("resolve_ref", WT, "MERGE_HEAD")
-CUT0 = [("ref_exists", REPO, A), ("ref_exists", REPO, B), ("ensure_worktree", BRANCH0, A, WT0, REPO)]
-MERGE0 = ("merge_tip", REPO, WT0, BRANCH0, A, B)
-VERIFY0 = ("verify_suite", WT0, SUITE, False)
 NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
-RUN_ID = "20260930T080030Z-0000000a"
-TOKEN = "lease-token"
-SECOND_TOKEN = "lease-token-2"
-LOCK_BUSY = BoardLockError("the board lock is busy", kind="LockTimeoutError")
-POSTED = ["enqueue_comment", "pending_comments", "mark_comment_posted"]
-
-
-def a_plan(*pending: PlannedStory, checkpoints: Mapping[str, object] | None = None, resuming: bool = False) -> SupervisorPlan:
-    return SupervisorPlan(
-        stories=(STORY_S, STORY_J, STORY_J0, STORY_D, STORY_C),
-        levels=tuple((each,) for each in pending),
-        roots={S: TIP_ROOT, J: ROOT, J0: ROOT0, DONE_STORY: TIP_ROOT, CLOSED_MERGED: CLOSED_ROOT},
-        tips={"a": A, "b": B, S: S_TIP, J: J_TIP, J0: J0_TIP, DONE_STORY: D_TIP, CLOSED_MERGED: C_TIP},
-        rows={S: (S_ROW, {"s1": S1_ROW, "s2": S2_ROW}), J: (J_ROW, {"j1": J1_ROW})},
-        checkpoints=dict(checkpoints or {}),
-        resuming=resuming,
-    )
-
-
-@dataclass
-class LaneRig:
-    journal: list[tuple]
-    records: FakeRunRecords
-    board: FakeRunsBoard
-    bases: BasesService
-    driver: FakeSubtaskDriver
-    outbox: FakeOutboxRecords
-    comments: CommentOutboxService
-    lane: LaneService = field(init=False)
-
-    def __post_init__(self) -> None:
-        self.lane = self.relaunched(TOKEN)
-
-    def relaunched(self, token: str) -> LaneService:
-        poster = RunCommentService(self.comments, FakeClock(NOW), RUN_ID, token)
-        return LaneService(
-            self.records, self.board, self.bases, BaseOnlyLaneService(self.bases, self.records, poster), self.driver,
-            StoryRecorderService, poster,
-        )
-
-    def posts(self) -> list[tuple]:
-        return [write for write in self.board.board.writes if write[0] == "comment_add"]
-
-    def timeline(self) -> list[str]:
-        names = [entry[0] for entry in self.journal]
-        for offset, (name, _key, witnessed) in enumerate(self.outbox.calls):
-            names.insert(int(witnessed) + offset, name)
-        return names
-
-
-def a_lane_rig(
-    *,
-    drives: Mapping[str, SubtaskDrive | BaseException] | None = None,
-    open_checkpoints: Mapping[tuple[str, str], RunCheckpoint | Exception] | None = None,
-    refs: Mapping[str, bool] | None = None,
-    resolved: Mapping[str, str | None] | None = None,
-    ensured: BaseException | None = None,
-    merges: Mapping[str, TipMerge] | None = None,
-    verdict: SuiteVerdict = SuiteVerdict("verified"),
-    ends: Sequence[WalkEnd | Exception] = (),
-) -> LaneRig:
-    journal: list[tuple] = []
-    records = FakeRunRecords(journal, open_checkpoints=open_checkpoints, caller_holds=True)
-    board = FakeRunsBoard(journal=journal)
-    for story_id, subtask_ids in CARDS.items():
-        board.board.add_card(f"story {story_id}", card_id=story_id)
-        for subtask_id in subtask_ids:
-            board.board.add_card(f"subtask {subtask_id}", card_id=subtask_id, parent_id=story_id)
-    steps = FakeWorkflowSteps(
-        refs={A: True, B: True} if refs is None else refs, resolved=resolved, ensured=ensured,
-        merges={A: CLEAN, B: CLEAN} if merges is None else merges, verdict=verdict, journal=journal,
-    )
-    bases = BasesService(steps, FakeSubtaskWalker(ends, journal), records)
-    driver = FakeSubtaskDriver(drives, journal)
-    outbox = FakeOutboxRecords(witness=lambda: len(journal), records=records)
-    comments = CommentOutboxService(outbox, board, FakeClock(NOW))
-    return LaneRig(journal, records, board, bases, driver, outbox, comments)
-
-
-def a_lane(**given) -> tuple[LaneService, list[tuple]]:
-    rig = a_lane_rig(**given)
-    return rig.lane, rig.journal
-
-
-def run(lane: LaneService, story, plan: SupervisorPlan, stop: StopSignal, finished: dict[str, LaneOutcome]) -> str:
-    return lane.run(
-        story, plan=plan, repo_dir=REPO, commands=list(SUITE), allow_no_verification=False, task_digest=TASK_DIGEST,
-        stop=stop, finished=finished,
-    )
-
-
-def story_written(row: StoryRun, status: str) -> tuple:
-    return ("record_story", row.model_copy(update={"status": status}))
-
-
-def subtask_written(story_id: str, row: SubtaskRun, status: str) -> tuple:
-    return ("record_subtask", story_id, row.model_copy(update={"status": status}))
-
-
-def started(story_row: StoryRun, row: SubtaskRun, stop: StopSignal, *, first: bool, resume_from: object = None) -> list[tuple]:
-    story_id = story_row.card_id
-    story = [story_written(story_row, "started")] if first else []
-    drive = ("drive", row.card_id, story_id, row.model_copy(update={"status": "started"}), REPO, SUITE, False, stop, resume_from)
-    return [("show", row.card_id, REPO), ("show", story_id, REPO), subtask_written(story_id, row, "started"), *story, drive]
-
-
-def clean(story_row: StoryRun, row: SubtaskRun, stop: StopSignal, *, first: bool, resume_from: object = None) -> list[tuple]:
-    return [*started(story_row, row, stop, first=first, resume_from=resume_from), subtask_written(story_row.card_id, row, "done")]
-
-
-def walk(tip: str, files: Sequence[str], stop: StopSignal, resume_from: object | None = None) -> tuple:
-    context = {
-        "merge_tip": tip, "conflict_files": list(files), "suite_cmds": list(SUITE), "allow_no_verification": False,
-        "caller_provided": False, "provided_verification": None,
-    }
-    return ("walk_integrate", "bases", RESOLVER, REPO, SUITE, context, stop, resume_from)
-
-
-def post(comment: Comment) -> tuple:
-    return ("comment_add", comment.card_id, comment.body, "unlit")
-
-
-def done_on(card_id: str, branch: str, resumed_at: str | None = None) -> Comment:
-    return compose_done(run_id=RUN_ID, card_id=card_id, results={}, branch=branch, resumed_at=resumed_at)
-
-
-def escalated_on(
-    card_id: str, token: str = TOKEN, *, phase: str = "review", detail: str = "gave up", reason: str | None = None,
-) -> Comment:
-    return compose_escalated(run_id=RUN_ID, card_id=card_id, token=token, failed_phase=phase, detail=detail, reason=reason)
-
-
-def refused(key: str, card_id: str) -> str:
-    return f"board comment {key} on card {card_id} not posted (attempt 1 of 3), will retry: the board lock is busy"
-
-
-def ended(lane: LaneService, story, plan: SupervisorPlan) -> LaneOutcome:
-    finished: dict[str, LaneOutcome] = {}
-    try:
-        run(lane, story, plan, StopSignal(), finished)
-    except (LaneEscalated, LaneStopped) as raised:
-        return raised.outcome
-    return finished[story.id]
-
-
 VERIFIED = ("true",)
 BLOCKED = Answers({"unresolved_blockers": ["b1"]})
 """The review that leaves a blocker, so its subtask's walk escalates."""
@@ -272,65 +76,109 @@
         return replace(played, exit_code=1) if launch == self.dying else played
 
 
-class StoppingClock(FakeClock):
-    """A clock at `NOW` that triggers `stop` for the story `OTHER_STORY` whenever it is read."""
+class CallingClock(FakeClock):
+    """A clock at `NOW` that calls `call` whenever it is read."""
 
-    def __init__(self, stop: StopSignal) -> None:
+    def __init__(self, call: Call) -> None:
         super().__init__(NOW)
-        self.stop = stop
+        self.call = call
 
     def now(self) -> datetime:
-        self.stop.trigger(OTHER_STORY)
+        self.call()
         return super().now()
 
 
 @dataclass(frozen=True)
 class HeldLane:
-    """The lane of the story `S` of one recorded run, not started."""
+    """The lanes of the stories of one recorded run, not started. `token` is the run's lease."""
 
     w: Wired
     service: LaneService
     plan: SupervisorPlan
     digest: str
     run_id: str
+    token: str
 
-    def run(self, stop: StopSignal, finished: dict[str, LaneOutcome]) -> str:
-        [story] = self.plan.stories
+    def run(self, stop: StopSignal, finished: dict[str, LaneOutcome], story: str = S) -> str:
+        """Run the lane of the story titled `story`."""
+        [planned] = [each for each in self.plan.stories if each.id == self.w.ids[story]]
         return self.service.run(
-            story, plan=self.plan, repo_dir=self.w.repository, commands=list(VERIFIED), allow_no_verification=False,
+            planned, plan=self.plan, repo_dir=self.w.repository, commands=list(VERIFIED), allow_no_verification=False,
             task_digest=self.digest, stop=stop, finished=finished,
         )
 
     def written(self) -> list[tuple[str, str]]:
         """The title and the status of each story and subtask row the store took for this run after its plan, in the
-        order of its events."""
+        order of its events; a merged base's resolver is `base <story's title>`, its story `bases`."""
         with self.w.app.run_store.connect() as connection:
             rows = connection.execute(
                 "SELECT payload FROM events WHERE run_id = ? AND kind IN ('story_upsert', 'subtask_upsert')"
                 " ORDER BY seq", (self.run_id,),
             ).fetchall()
-        titles = {card: title for title, card in self.w.ids.items()}
+        titles = titled(self.w)
         payloads = [json.loads(row["payload"]) for row in rows]
         return [(titles[each["card_id"]], each["status"]) for each in payloads if each["status"] != "pending"]
 
     def stored(self) -> dict[str, str]:
-        """The title of the story and of each subtask with its status as the store holds it now."""
-        titles = {card: title for title, card in self.w.ids.items()}
+        """The title of each story and of each subtask with its status as the store holds it now."""
+        titles = titled(self.w)
         run = self.w.run(self.run_id)
         assert run is not None
         return {titles[row.card_id]: row.status for story in run.stories for row in (story, *story.subtasks)}
 
+    def root(self, story: str) -> RootPlan:
+        return self.plan.roots[self.w.ids[story]]
+
+    def tip(self, story: str) -> str:
+        return self.plan.tips[self.w.ids[story]]
+
+
+def titled(w: Wired) -> dict[str, str]:
+    """The title of each seeded card by its id; a merged base's resolver card is `base <story's title>`, and the story
+    it is recorded under `bases`."""
+    titles = {card: title for title, card in w.ids.items()}
+    return {**titles, **{resolver_card_id(card): f"base {title}" for card, title in titles.items()}, "bases": "bases"}
+
 
 def a_board() -> Wired:
     """The program at `NOW` with the story `S` of the milestone `M` on its board, its subtask `s2` blocked by `s1`."""
-    w = wired(
-        cards=[CardSeed("M"), CardSeed(S, parent="M"), CardSeed("s1", parent=S), CardSeed("s2", parent=S, blocked_by=["s1"])],
-        now=NOW, uuids=SPREAD_UUIDS,
+    return a_board_of(
+        [CardSeed("M"), CardSeed(S, parent="M"), CardSeed("s1", parent=S), CardSeed("s2", parent=S, blocked_by=["s1"])],
     )
+
+
+def a_merged_board() -> Wired:
+    """The program at `NOW` with the milestone `M` on its board: `b` (subtask `b1`), done, and `a` (subtask `a1`),
+    open; `J` (subtask `j1`) blocked by `b` then `a`; `C`, done, blocked by `b` then `a`, with no subtasks; `D` (subtask
+    `d1`), done, blocked by `a`."""
+    return a_board_of([
+        CardSeed("M"),
+        CardSeed("b", parent="M", status="done"), CardSeed("b1", parent="b", status="done"),
+        CardSeed("a", parent="M"), CardSeed("a1", parent="a"),
+        CardSeed(J, parent="M", blocked_by=["b", "a"]), CardSeed("j1", parent=J),
+        CardSeed(CLOSED_MERGED, parent="M", blocked_by=["b", "a"], status="done"),
+        CardSeed(DONE_STORY, parent="M", blocked_by=["a"], status="done"), CardSeed("d1", parent=DONE_STORY, status="done"),
+    ])
+
+
+def a_board_of(cards: Sequence[CardSeed]) -> Wired:
+    w = wired(cards=cards, now=NOW, uuids=SPREAD_UUIDS)
     w.app.ports.runs.records.locate(w.repository)
     return w
 
 
+def finished_blockers(lane: HeldLane, *, stories: Collection[str] = ("a", "b"), conflict: bool = False) -> None:
+    """The branch each of `stories` ends on, cut from `main` with one commit of its own file, or, with `conflict`, of
+    the one file they all write."""
+    repository = lane.w.repository
+    for story in stories:
+        git(repository, "checkout", "-q", "-b", lane.tip(story), "main")
+        (repository / ("shared.txt" if conflict else f"{story}.txt")).write_text(f"{story}\n", encoding="utf-8")
+        git(repository, "add", "--all")
+        git(repository, "commit", "-q", "-m", f"finish {story}")
+    git(repository, "checkout", "-q", "main")
+
+
 def playing(
     w: Wired,
     plays: Mapping[str, Sequence[Play]] | None = None,
@@ -349,11 +197,13 @@
 
 
 @contextlib.contextmanager
-def held_lane(w: Wired, clock: Clock | None = None) -> Iterator[HeldLane]:
-    """The lane of a fresh run of `M`, as the engine builds it: the run is held and its plan recorded in the real store.
-    Its comments are queued at the time of `clock`, the program's clock when none is given."""
+def held_lane(w: Wired, clock: Clock | None = None, resume: str | None = None) -> Iterator[HeldLane]:
+    """The lanes of a fresh run of `M`, or of the run `resume` resumed, as the engine builds them: the run is held and
+    its plan recorded in the real store. Its comments are queued at the time of `clock`, the program's clock when none
+    is given."""
     pre = w.milestone_preflights().preflight(
         w.ids["M"], root=w.repository, base_branch="main", branch_prefix="m7", max_concurrent=3, commands=VERIFIED,
+        resume_run_id=resume,
     )
     ports = w.app.ports.runs
     with w.engine().recorded(pre) as held:
@@ -361,21 +211,26 @@
             CommentOutboxService(ports.outbox, ports.board, w.fakes.clock), w.fakes.clock if clock is None else clock,
             pre.run_id, held.token,
         )
-        plan = supervisor_plan(pre.plan.stories, pre.levels, held.rows, branch_prefix="m7", base_branch="main")
+        plan = supervisor_plan(
+            pre.plan.stories, pre.levels, held.rows, branch_prefix="m7", base_branch="main", checkpoints=held.checkpoints,
+        )
         w.fakes.commands.directories.update(str(row.worktree_path) for row in subtasks_of(w, plan).values())
+        w.fakes.commands.directories.update(
+            str(worktree_for(w.repository, root.branch)) for root in plan.roots.values() if root.kind == "merged"
+        )
         digest = ports.steps.workflow_digests(None, None)["task"]
-        yield HeldLane(w, w.lanes(pre.run_record, poster), plan, digest, pre.run_id)
+        yield HeldLane(w, w.lanes(pre.run_record, poster), plan, digest, pre.run_id, held.token)
 
 
 def subtasks_of(w: Wired, plan: SupervisorPlan) -> dict[str, SubtaskRun]:
-    """The planned row of each subtask of `S` by its title."""
-    _, rows = plan.rows[w.ids[S]]
-    return {title: rows[w.ids[title]] for title in ("s1", "s2")}
+    """The planned row of each pending subtask by its title."""
+    titles = titled(w)
+    return {titles[card]: row for _, rows in plan.rows.values() for card, row in rows.items()}
 
 
 def launched(w: Wired, agent: ScriptedAgent) -> list[tuple[str, str]]:
     """The subtask's title and the phase of each launch `agent` played, in order."""
-    titles = {card: title for title, card in w.ids.items()}
+    titles = titled(w)
     return [(titles[launch.brief.parent.parent.name], launch.phase) for launch in agent.launches]
 
 
@@ -388,10 +243,13 @@
     return [(subtask, status), (subtask, status)]
 
 
-def outcome(w: Wired, kind: str, subtask: str | None = None, completed: Sequence[str] = (), **fields: object) -> LaneOutcome:
-    """The outcome of `S`, its subtasks given by title."""
+def outcome(
+    w: Wired, kind: str, subtask: str | None = None, completed: Sequence[str] = (), *, story: str = S,
+    level: int | None = 0, **fields: object,
+) -> LaneOutcome:
+    """The outcome of `story`, the story and its subtasks given by title."""
     return LaneOutcome(
-        kind=kind, story=w.ids[S], level=0, subtask=None if subtask is None else w.ids[subtask],
+        kind=kind, story=w.ids[story], level=level, subtask=None if subtask is None else w.ids[subtask],
         completed=tuple(w.ids[title] for title in completed), **fields,
     )
 
@@ -503,7 +361,7 @@
     stop = StopSignal()
     finished = {OTHER_STORY: OTHERS_OUTCOME}
 
-    with held_lane(w, clock=StoppingClock(stop)) as lane, pytest.raises(LaneStopped) as caught:
+    with held_lane(w, clock=CallingClock(partial(stop.trigger, OTHER_STORY))) as lane, pytest.raises(LaneStopped) as caught:
         lane.run(stop, finished)
 
     assert caught.value.outcome == outcome(w, "stopped", "s2", completed=["s1"])
@@ -625,13 +483,19 @@
     assert finished == {OTHER_STORY: OTHERS_OUTCOME}
 
 
-def killed_at_implement(w: Wired) -> None:
-    """A first run of `M` whose process died while the agent implementing `s1` ran, a second ago: the newest checkpoint
-    of `s1` is its `implement` turn."""
-    playing(w, calls={launch_at("s1", "implement"): raising(KeyboardInterrupt())})
-    with held_lane(w) as lane, pytest.raises(KeyboardInterrupt):
-        lane.run(StopSignal(), {})
+def killed_at(
+    w: Wired, launch: int, story: str = S, *, before: Callable[[HeldLane], object] = lambda lane: None,
+    calls: Mapping[int, Call] | None = None,
+) -> str:
+    """The id of a first run of `M` whose process died, a second ago, while the agent that `launch` others precede ran
+    in the lane of `story`; `before` is called with the lanes first, and the agent makes `calls` on its way."""
+    playing(w, calls={**(calls or {}), launch: raising(KeyboardInterrupt())})
+    with held_lane(w) as lane:
+        before(lane)
+        with pytest.raises(KeyboardInterrupt):
+            lane.run(StopSignal(), {}, story)
     w.fakes.clock.advance(1)
+    return lane.run_id
 
 
 AFRESH = ("explore", "implement", "review")
@@ -648,7 +512,7 @@
 ])
 def test_a_relaunch_continues_a_matching_open_checkpoint_and_starts_the_rest_fresh(change, agents, resumed_at):
     w = a_board()
-    killed_at_implement(w)
+    killed_at(w, launch_at("s1", "implement"))
     if change is not None:
         with w.app.run_store.connect() as connection:
             assert connection.execute(change).rowcount > 0
````

Expected: `git apply` prints nothing. Do not run pytest yet: the file does not import until Step 3, because the old second
half still names what the patch removed.

- [ ] **Step 3: Rewrite the second half**

Replace everything from `def test_a_resume_hands_on_the_plans_checkpoint_and_never_reads_the_open_one` to the end of the
file with the block below:

```bash
python3 /tmp/rc71b-block.py $P second > /tmp/rc71b-second.py
python3 - <<'SPLICE'
import pathlib
path = pathlib.Path("tests/modules/runs/application/services/test_lane_service.py")
kept = path.read_text().split("def test_a_resume_hands_on_the_plans_checkpoint")[0]
path.write_text(kept + pathlib.Path("/tmp/rc71b-second.py").read_text())
SPLICE
```

<!-- block: second -->
````python
def open_checkpoint(w: Wired, card: str, workflow: str = CARD_WORKFLOW) -> RunCheckpoint:
    """The newest checkpoint of the card `card` under `workflow`, which is open."""
    found = w.app.ports.runs.records.latest_open_checkpoint(card, workflow)
    assert found is not None
    return found


def with_the_checkpoints_of_s1(w: Wired) -> None:
    """Every checkpoint of `s1` copied to `s2`, so each has an open one."""
    with w.app.run_store.connect() as connection:
        for row in connection.execute("SELECT * FROM checkpoints WHERE card_id = ?", (w.ids["s1"],)).fetchall():
            copied = {**dict(row), "card_id": w.ids["s2"]}
            connection.execute(
                f"INSERT INTO checkpoints ({', '.join(copied)}) VALUES ({', '.join('?' for _ in copied)})",
                tuple(copied.values()),
            )
        connection.commit()


def resumed_lines(body: str) -> list[str]:
    return [line for line in body.splitlines() if "resumed" in line]


def test_a_resume_hands_on_the_plans_checkpoint_and_never_reads_the_open_one():
    w = a_board()
    plans: list[RunCheckpoint] = []
    first = killed_at(w, launch_at("s1", "implement"), calls={
        launch_at("s1", "plan"): lambda: plans.append(open_checkpoint(w, w.ids["s1"])),
    })
    with_the_checkpoints_of_s1(w)
    agent = playing(w)
    stop = StopSignal()
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as held:
        lane = replace(held, plan=replace(held.plan, checkpoints={w.ids["s1"]: plans[0]}, resuming=True))
        tip = lane.run(stop, finished)

    posts = w.posts()
    assert launched(w, agent) == [*phases("s1", ("validate_plan", "implement", "review")), *phases("s2")]
    assert [resumed_lines(body) for title in ("s1", "s2") for body in posts[title]] == [["(resumed at plan)"], []]
    assert lane.written() == [
        *STARTED, *walked("s1", "done"), ("s2", "started"), *walked("s2", "done"), (S, "done"),
    ]
    assert (tip, finished) == (
        lane.tip(S), {w.ids[S]: outcome(w, "done", completed=["s1", "s2"], warnings=(
            f"phase 'plan' was not dispatched again: attempt 1 of run {first} had already succeeded (result reused)",
        ))},
    )
    assert (stop.triggered, stop.primary) == (False, None)


@pytest.mark.parametrize("broken", [
    pytest.param(lambda plan, ids: plan.roots.pop(ids[J]), id="a story missing from the roots"),
    pytest.param(lambda plan, ids: plan.tips.pop(ids["a"]), id="a blocker missing from the tips"),
    pytest.param(lambda plan, ids: plan.rows.pop(ids[J]), id="a story missing from the rows"),
])
def test_a_plan_missing_the_storys_entry_raises_key_error_before_anything_is_written(broken):
    w = a_merged_board()
    agent = playing(w)
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane:
        finished_blockers(lane)
        before = git(w.repository, "for-each-ref")
        broken(lane.plan, w.ids)
        with pytest.raises(KeyError):
            lane.run(stop, finished, J)

    assert (lane.written(), launched(w, agent), git(w.repository, "for-each-ref")) == ([], [], before)
    assert (stop.triggered, stop.primary) == (False, None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


@pytest.mark.parametrize("story", [
    pytest.param(DONE_STORY, id="a done story on a tip root"),
    pytest.param(CLOSED_MERGED, id="a closed subtask-less story on a merged root"),
])
def test_a_story_with_nothing_left_answers_its_tip_and_does_nothing(story):
    w = a_merged_board()
    agent = playing(w)
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane:
        finished_blockers(lane)
        before = git(w.repository, "for-each-ref")
        answer = lane.run(stop, finished, story)

    assert answer == lane.tip(story)
    assert (lane.written(), launched(w, agent), git(w.repository, "for-each-ref")) == ([], [], before)
    assert (stop.triggered, stop.primary) == (False, None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


OTHER_CHECKPOINT = RunCheckpoint(
    run_id="20260930T080029Z-00000001", card_id="base-K", seq=0, workflow="integrate", digest="0" * 64, reason="parked",
    agent={},
)
"""A checkpoint no walk can continue: handed on, it would fail the base."""


def worktree_of(lane: HeldLane, story: str) -> Path:
    """The worktree of the merged base of `story`."""
    return worktree_for(lane.w.repository, lane.root(story).branch)


def holds(w: Wired, branch: str, *tips: str) -> bool:
    """Whether `branch` holds every commit each of `tips` ends on."""
    held = git(w.repository, "rev-list", branch).split()
    return all(git(w.repository, "rev-parse", tip).strip() in held for tip in tips)


def suites(w: Wired) -> list[str]:
    """The folder of each run of the verify command, in order."""
    return [cwd for _, cwd, _ in w.fakes.commands.calls]


def branches(w: Wired) -> list[str]:
    return git(w.repository, "for-each-ref", "--format=%(refname:short)", "refs/heads").split()


JOINED = [("j1", "started"), (J, "started"), *walked("j1", "done"), (J, "done")]
"""What the lane of `J` writes after its base is built."""
RESOLVING = [("bases", "started"), ("base J", "started")]
"""What the lane of `J` writes as it hands its base to the resolver."""


@pytest.mark.parametrize("parked, checkpoints, agents, written", [
    pytest.param(False, {}, [], [], id="no resolver checkpoint"),
    pytest.param(True, {"base-K": OTHER_CHECKPOINT}, [("base J", "resolve")], [*RESOLVING, ("base J", "done")],
                 id="the storys resolver checkpoint"),
    pytest.param(False, {"base-K": OTHER_CHECKPOINT}, [], [], id="only another cards resolver checkpoint"),
])
def test_a_merged_story_builds_its_base_from_the_blockers_tips_before_its_first_subtask(
    parked, checkpoints, agents, written,
):
    w = a_merged_board()
    if parked:
        killed_at(w, 0, J, before=partial(finished_blockers, conflict=True))
    agent = playing(w)
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as held:
        if parked:
            card = resolver_card_id(w.ids[J])
            checkpoints = {**checkpoints, card: open_checkpoint(w, card, "integrate")}
        else:
            finished_blockers(held)
        lane = replace(held, plan=replace(held.plan, checkpoints=checkpoints))
        tip = lane.run(stop, finished, J)

    base, worktree = lane.root(J).branch, str(worktree_of(lane, J))
    joined = subtasks_of(w, lane.plan)["j1"]
    assert launched(w, agent) == [*agents, *phases("j1")]
    assert lane.written() == [*written, *JOINED]
    assert suites(w)[-2:] == [worktree, str(joined.worktree_path)]
    assert git(w.repository, "log", "--first-parent", "--format=%s", "-2", base).splitlines() == [
        f"Merge branch '{lane.tip('a')}' into {base}", "finish b",
    ]
    assert holds(w, base, lane.tip("b"), lane.tip("a")) and holds(w, tip, base)
    assert tip == lane.tip(J) == joined.branch
    assert finished == {
        OTHER_STORY: OTHERS_OUTCOME,
        w.ids[J]: outcome(w, "done", completed=["j1"], story=J, level=1, base=lane.root(J)),
    }
    assert (stop.triggered, stop.primary) == (False, None)


def test_a_merged_lane_that_finds_the_stop_fired_never_builds_its_base():
    w = a_merged_board()
    agent = playing(w)
    stop = StopSignal()
    stop.trigger(OTHER_STORY)
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane:
        finished_blockers(lane)
        with pytest.raises(LaneStopped) as caught:
            lane.run(stop, finished, J)

    assert caught.value.outcome == outcome(w, "stopped", "j1", story=J, level=1)
    assert caught.value.outcome.base is None
    assert lane.written() == [(J, "stopped")]
    assert (launched(w, agent), suites(w), worktree_of(lane, J).exists()) == ([], [], False)
    assert lane.root(J).branch not in branches(w)
    assert (stop.triggered, stop.primary) == (True, OTHER_STORY)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


RED = a_result("1 failed", 1)
RED_DETAIL = "verification failed: true — exit 1 — 1 failed"


def red_base(lane: HeldLane, story: str) -> str:
    """The detail of a merged base of `story` whose suite answered `RED`."""
    return f"the merged base {lane.root(story).branch} failed its verification in {worktree_of(lane, story)}: {RED_DETAIL}"


def missing_tip(lane: HeldLane) -> str:
    """The detail of a merged base of `J` whose blocker `a` has no branch."""
    return (
        f"cannot build the merged base {lane.root(J).branch}: blocker tip {lane.tip('a')} does not exist in"
        f" {lane.w.repository}"
    )


def with_a_red_suite(w: Wired) -> None:
    w.fakes.commands.answers.append((["true"], RED))


@pytest.mark.parametrize("blockers, red, detail, cut", [
    pytest.param(("b",), False, missing_tip, False, id="a missing tip"),
    pytest.param(("a", "b"), True, partial(red_base, story=J), True, id="a red suite"),
])
def test_a_failed_base_escalates_the_story_at_base(blockers, red, detail, cut):
    w = a_merged_board()
    agent = playing(w)
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane:
        finished_blockers(lane, stories=blockers)
        if red:
            with_a_red_suite(w)
        with pytest.raises(LaneEscalated) as caught:
            lane.run(stop, finished, J)

    assert caught.value.outcome == outcome(
        w, "escalated", story=J, level=1, failed_phase="base", detail=detail(lane),
    )
    assert (caught.value.outcome.subtask, caught.value.outcome.base) == (None, None)
    cause = caught.value.__cause__
    assert isinstance(cause, BaseFailed)
    assert (cause.detail, cause.stopped) == (detail(lane), False)
    assert (lane.written(), launched(w, agent)) == ([(J, "escalated")], [])
    assert (worktree_of(lane, J).exists(), suites(w)) == (cut, [str(worktree_of(lane, J))] if cut else [])
    assert (stop.triggered, stop.primary) == (True, w.ids[J])
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def paused_at_the_resolver(w: Wired, stop: StopSignal, finished: dict[str, LaneOutcome]) -> tuple[HeldLane, LaneStopped]:
    """The lane of `J`, its blockers in conflict, with a pause of `stop` asked while its base's resolver ran; and what it
    raised."""
    playing(w, calls={0: partial(stop.request, "pause")})
    with held_lane(w) as lane:
        finished_blockers(lane, conflict=True)
        with pytest.raises(LaneStopped) as caught:
            lane.run(stop, finished, J)
    return lane, caught.value


def test_a_base_whose_resolver_was_stopped_ends_stopped_not_escalated():
    w = a_merged_board()
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    lane, raised = paused_at_the_resolver(w, stop, finished)

    assert raised.outcome == outcome(w, "stopped", story=J, level=1)
    cause = raised.__cause__
    assert isinstance(cause, BaseFailed)
    assert cause.stopped is True
    assert lane.written() == [*RESOLVING, ("base J", "stopped"), (J, "stopped")]
    assert launched(w, w.fakes.launcher.agent) == [("base J", "resolve")]
    assert (stop.requested, stop.primary) == ("pause", None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_any_other_error_from_the_base_is_a_lane_escalation_with_no_subtask():
    w = a_merged_board()
    agent = playing(w)
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane:
        finished_blockers(lane)
        worktree_of(lane, J).parent.mkdir(parents=True, exist_ok=True)
        worktree_of(lane, J).write_text("not a worktree\n", encoding="utf-8")
        with pytest.raises(LaneEscalated) as caught:
            lane.run(stop, finished, J)

    cause = caught.value.__cause__
    assert type(cause) is WorkflowStepError
    assert f"'{worktree_of(lane, J)}' already exists" in str(cause)
    assert caught.value.outcome == outcome(w, "escalated", story=J, level=1, detail=f"WorkflowStepError: {cause}")
    assert (caught.value.outcome.subtask, caught.value.outcome.failed_phase) == (None, None)
    assert (lane.written(), launched(w, agent)) == ([(J, "escalated")], [])
    assert (stop.triggered, stop.primary) == (True, w.ids[J])
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_an_escalation_after_the_base_keeps_the_base_on_its_outcome():
    w = a_merged_board()
    playing(w, {"review": [BLOCKED]})
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane:
        finished_blockers(lane)
        with pytest.raises(LaneEscalated) as caught:
            lane.run(stop, finished, J)

    assert caught.value.outcome == outcome(
        w, "escalated", "j1", story=J, level=1, failed_phase="review", detail=BLOCKED_DETAIL, base=lane.root(J),
    )
    assert lane.written() == [("j1", "started"), (J, "started"), *walked("j1", "escalated"), (J, "escalated")]
    assert holds(w, lane.root(J).branch, lane.tip("b"), lane.tip("a"))
    assert (stop.triggered, stop.primary) == (True, w.ids[J])
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def reopened(lane: HeldLane, story: str) -> HeldLane:
    """`lane` with the closed story `story` of its plan open: one with no subtasks, which no preflight plans."""
    stories = tuple(
        replace(each, status="todo") if each.id == lane.w.ids[story] else each for each in lane.plan.stories
    )
    return replace(lane, plan=replace(lane.plan, stories=stories))


def test_an_open_subtask_less_merged_story_runs_the_base_only_lane():
    w = a_merged_board()
    agent = playing(w)
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as held:
        lane = reopened(held, CLOSED_MERGED)
        finished_blockers(lane)
        tip = lane.run(stop, finished, CLOSED_MERGED)
        built = holds(w, lane.root(CLOSED_MERGED).branch, lane.tip("a"), lane.tip("b"))
        with_a_red_suite(w)
        with pytest.raises(LaneEscalated) as caught:
            lane.run(StopSignal(), {}, CLOSED_MERGED)

    assert (tip, built) == (lane.tip(CLOSED_MERGED), True)
    assert (lane.written(), launched(w, agent)) == ([], [])
    assert suites(w) == [str(worktree_of(lane, CLOSED_MERGED))] * 2
    assert finished == {
        OTHER_STORY: OTHERS_OUTCOME,
        w.ids[CLOSED_MERGED]: outcome(w, "done", story=CLOSED_MERGED, level=None, base=lane.root(CLOSED_MERGED)),
    }
    assert caught.value.outcome == outcome(
        w, "escalated", story=CLOSED_MERGED, level=None, failed_phase="base", detail=red_base(lane, CLOSED_MERGED),
    )
    assert (stop.triggered, stop.primary) == (False, None)


def posted(w: Wired) -> dict[str, list[str]]:
    """The comments of each card that has one, by title."""
    return {title: bodies for title, bodies in w.posts().items() if bodies}


def done_comment(lane: HeldLane, subtask: str, resumed_at: str | None = None) -> str:
    """The done comment of a passing walk of `subtask`, read off its branch's real documents and commits."""
    branch = subtasks_of(lane.w, lane.plan)[subtask].branch
    slug = branch.removeprefix("m7/task-")
    plan_hash = git(lane.w.repository, "log", "-1", "--format=%(trailers:key=Plan-Hash,valueonly)", branch).strip()
    return "\n".join([
        f"unlit · done · run {lane.run_id}",
        *([] if resumed_at is None else [f"(resumed at {resumed_at})"]),
        f"branch: {branch}",
        "commits: 2",
        f"Plan-Hash: {plan_hash}",
        f"spec: docs/superpowers/specs/{slug}.md",
        f"plan: docs/superpowers/plans/{slug}.md",
        "verified: `true`",
        "review findings fixed: 0",
        f"unlit-key: {lane.run_id}/{lane.w.ids[subtask]}/done",
    ])


def escalation_comment(lane: HeldLane, subtask: str, detail: str, reason: str) -> str:
    """The comment of `subtask` escalated at its review under the lease of `lane`."""
    return compose_escalated(
        run_id=lane.run_id, card_id=lane.w.ids[subtask], token=lane.token, failed_phase="review", detail=detail,
        reason=reason,
    ).body


def test_a_clean_lane_posts_one_done_comment_per_subtask_and_none_on_its_story():
    w = a_board()
    playing(w)

    with held_lane(w) as lane:
        lane.run(StopSignal(), {})

    assert posted(w) == {"s1": [done_comment(lane, "s1")], "s2": [done_comment(lane, "s2")]}


def test_an_escalated_drive_posts_one_escalation_comment_on_that_subtask_only():
    w = a_board()
    playing(w, {"review": [Answers({"unresolved_blockers": ["the suite is red", ""]})]})

    with held_lane(w) as lane, pytest.raises(LaneEscalated) as caught:
        lane.run(StopSignal(), {})

    detail = caught.value.outcome.detail
    assert posted(w) == {"s1": [escalation_comment(lane, "s1", detail, "the suite is red")]}
    body = posted(w)["s1"][0].splitlines()
    assert all(line in body for line in [
        "phase: review", f"detail: {detail}", 'reason: "the suite is red"', f"next: `unlit resume {lane.run_id}`",
    ])


def test_a_second_lease_escalating_at_the_same_phase_posts_a_second_comment():
    w = a_board()
    playing(w, {"review": [BLOCKED]})

    with held_lane(w) as first:
        for _ in range(2):
            with pytest.raises(LaneEscalated):
                first.run(StopSignal(), {})
    with held_lane(w, resume=first.run_id) as second, pytest.raises(LaneEscalated):
        second.run(StopSignal(), {})

    assert (second.run_id, second.token == first.token) == (first.run_id, False)
    assert posted(w) == {"s1": [escalation_comment(lane, "s1", BLOCKED_DETAIL, "b1") for lane in (first, second)]}


def lost_its_branch(w: Wired, lane: HeldLane) -> None:
    """The worktree and the branch of `s1` removed, so a walk declines its checkpoint."""
    row = subtasks_of(w, lane.plan)["s1"]
    git(w.repository, "worktree", "remove", "--force", str(row.worktree_path))
    git(w.repository, "branch", "-D", row.branch)


@pytest.mark.parametrize("declined, resumed_at", [
    pytest.param(False, "review", id="resumed-at-review"),
    pytest.param(True, None, id="declined"),
])
def test_a_done_drive_resumed_at_a_phase_names_it_and_one_that_declined_its_checkpoint_does_not(declined, resumed_at):
    w = a_board()
    run_id = killed_at(w, launch_at("s1", "review"))
    agent = playing(w)

    with held_lane(w, resume=run_id) as lane:
        assert list(lane.plan.checkpoints) == [w.ids["s1"]]
        if declined:
            lost_its_branch(w, lane)
        lane.run(StopSignal(), {})

    assert launched(w, agent) == [*phases("s1", TASK_PHASES if declined else ("review",)), *phases("s2")]
    assert posted(w)["s1"] == [done_comment(lane, "s1", resumed_at)]


def test_a_failed_merged_base_posts_a_base_failed_comment_on_its_story():
    w = a_merged_board()

    with held_lane(w) as lane:
        finished_blockers(lane)
        with_a_red_suite(w)
        with pytest.raises(LaneEscalated):
            lane.run(StopSignal(), {}, J)

    comment = compose_base_failed(
        run_id=lane.run_id, story_id=w.ids[J], base_branch=lane.root(J).branch, detail=red_base(lane, J),
    )
    assert posted(w) == {J: [comment.body]}


def outbox(w: Wired) -> list[tuple[str, str]]:
    """The key and the state of each comment the store's outbox holds, in the order queued."""
    with w.app.run_store.connect() as connection:
        rows = connection.execute("SELECT key, state FROM board_comments ORDER BY rowid").fetchall()
    return [(row["key"], row["state"]) for row in rows]


def test_a_base_whose_resolver_a_stop_parked_posts_no_comment():
    w = a_merged_board()

    paused_at_the_resolver(w, StopSignal(), {})

    assert (posted(w), outbox(w)) == ({}, [])


def board_lock_refused(w: Wired) -> None:
    """The board's lock file replaced by a folder, so every take of the board's write lock is refused."""
    with contextlib.suppress(BoardLockError), w.app.ports.runs.board.write_lock(w.repository):
        pass
    [lock] = DATA.rglob("*.board.lock")
    if lock.is_file():
        lock.unlink()
        lock.mkdir()


def lock_refusal() -> str:
    [lock] = DATA.rglob("*.board.lock")
    return f"[Errno 21] Is a directory: '{lock}'"


def not_posted(lane: HeldLane, card: str, event: str) -> str:
    """The warning of the comment `event` the board's lock refused to the card titled `card`."""
    return (
        f"board comment {lane.run_id}/{lane.w.ids[card]}/{event} on card {lane.w.ids[card]} not posted (attempt 1 of 3),"
        f" will retry: {lock_refusal()}"
    )


def not_marked(phase: str) -> str:
    """The warning of a walk whose `phase` could not set its card's status."""
    return f"best-effort phase '{phase}' failed: BoardLockError: {lock_refusal()}"


DIED = "phase 'explore': attempt 1 ended harness_error (the harness exited 1); dispatching once more"


@pytest.mark.parametrize("review, story, warnings", [
    pytest.param([BLOCKED], S, lambda lane: (DIED, not_posted(lane, "s1", f"escalated:{lane.token}")), id="escalation"),
    pytest.param([], J, lambda lane: (not_posted(lane, J, "base-failed"),), id="base-failed"),
    pytest.param([], S, lambda lane: (
        DIED, not_posted(lane, "s1", "done"), not_marked("mark_in_progress"), not_marked("mark_done"),
        not_posted(lane, "s2", "done"),
    ), id="done"),
])
def test_a_comment_the_board_refuses_is_a_warning_on_the_outcome(review, story, warnings):
    w = a_board() if story == S else a_merged_board()
    playing(w, {"review": review}, dying=0)
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w, clock=CallingClock(partial(board_lock_refused, w))) as lane:
        if story == J:
            finished_blockers(lane)
            with_a_red_suite(w)
        ended(lane, finished, story)

    assert (finished[w.ids[story]].warnings, posted(w)) == (warnings(lane), {})
    assert {state for _, state in outbox(w)} == {"pending"}


def ended(lane: HeldLane, finished: dict[str, LaneOutcome], story: str = S) -> None:
    """Run the lane of `story` to its end, an escalation's outcome put in `finished` too."""
    try:
        lane.run(StopSignal(), finished, story)
    except LaneEscalated as escalated:
        finished[lane.w.ids[story]] = escalated.outcome


@pytest.mark.parametrize("review, recorded", [
    pytest.param([], [
        [*STARTED, *walked("s1", "done")],
        [*STARTED, *walked("s1", "done"), ("s2", "started"), *walked("s2", "done")],
    ], id="done"),
    pytest.param([BLOCKED], [[*STARTED, *walked("s1", "escalated"), (S, "escalated")]], id="escalated"),
])
def test_the_outcome_is_recorded_before_its_comment_is_posted(review, recorded):
    w = a_board()
    playing(w, {"review": review})
    lanes: list[HeldLane] = []
    seen: list[tuple[list[tuple[str, str]], int]] = []

    def look() -> None:
        seen.append((lanes[0].written(), len(outbox(w))))

    with held_lane(w, clock=CallingClock(look)) as lane:
        lanes.append(lane)
        ended(lane, {})

    assert seen == [(written, queued) for queued, written in enumerate(recorded)]
    assert [state for _, state in outbox(w)] == ["posted"] * len(recorded)


def stored_by(statement: str, *values: object) -> Arrange:
    """`statement` run on the store with `values`, each read off the program first when it is callable."""
    def arrange(w: Wired) -> None:
        with w.app.run_store.connect() as connection:
            connection.execute(statement, tuple(value(w) if callable(value) else value for value in values))
            connection.commit()

    return arrange


def refusing(write: str) -> Arrange:
    """The store refusing every `write`, the event and the condition of a trigger."""
    return stored_by(f"CREATE TRIGGER refusal BEFORE {write} BEGIN SELECT RAISE(ABORT, 'the store is gone'); END")


UNREADABLE = stored_by(
    "INSERT INTO board_comments SELECT id, 'an earlier run', ?, 'old', CAST(x'ff' AS TEXT), 'pending', NULL, 0, '2026',"
    " NULL FROM projects",
    lambda w: w.ids["s1"],
)
"""A pending comment of `s1` from an earlier run whose text is not UTF-8, so no read of the pending ones succeeds."""


def test_a_comment_flush_failing_other_than_on_the_board_escalates_the_lane_with_no_phase():
    w = a_board()
    playing(w)

    with held_lane(w) as lane:
        UNREADABLE(w)
        with pytest.raises(LaneEscalated) as caught:
            lane.run(StopSignal(), {})

    cause = caught.value.__cause__
    assert type(cause) is RecordsRefusedError
    assert "Could not decode to UTF-8 column 'body'" in str(cause)
    assert caught.value.outcome == outcome(w, "escalated", completed=["s1"], detail=f"RecordsRefusedError: {cause}")
    assert outbox(w) == [("old", "pending"), (f"{lane.run_id}/{w.ids['s1']}/done", "pending")]
    assert posted(w) == {}


@pytest.mark.parametrize("arrange, queued, on_the_board", [
    pytest.param(UNREADABLE, ["pending", "pending"], [], id="the done comment"),
    pytest.param(refusing("INSERT ON board_comments"), [], [], id="the done comment's queueing"),
    pytest.param(refusing("UPDATE ON board_comments"), ["pending"], ["s1"], id="the done comment's mark"),
])
def test_a_failure_after_a_subtask_is_recorded_done_leaves_it_done(arrange, queued, on_the_board):
    w = a_board()
    playing(w)

    with held_lane(w) as lane:
        arrange(w)
        with pytest.raises(LaneEscalated) as caught:
            lane.run(StopSignal(), {})

    assert (caught.value.outcome.completed, caught.value.outcome.subtask) == ((w.ids["s1"],), None)
    assert lane.written() == [*STARTED, *walked("s1", "done"), (S, "escalated")]
    assert lane.stored() == {S: "escalated", "s1": "done", "s2": "pending"}
    assert ([state for _, state in outbox(w)], list(posted(w))) == (queued, on_the_board)


def test_a_story_row_failing_after_the_last_subtask_leaves_every_subtask_done():
    w = a_board()
    playing(w)

    with held_lane(w) as lane:
        refusing("UPDATE ON stories WHEN NEW.status = 'done'")(w)
        with pytest.raises(LaneEscalated) as caught:
            lane.run(StopSignal(), {})

    assert caught.value.outcome == outcome(
        w, "escalated", completed=["s1", "s2"], detail="IntegrityError: the store is gone",
    )
    assert lane.written() == [
        *STARTED, *walked("s1", "done"), ("s2", "started"), *walked("s2", "done"), (S, "escalated"),
    ]
    assert lane.stored() == {S: "escalated", "s1": "done", "s2": "done"}
````

- [ ] **Step 4: Run the file and compare the ids**

```bash
timeout 100 uv run pytest -q --durations=10 $F
uv run pytest --collect-only -q $F | grep :: | diff /tmp/rc71b-before.txt -
uv run ruff check
```

Expected: `50 passed` (the first half's 17 and the second half's 33), no test over 1 s; the one line gone is
`test_an_escalated_drive_with_no_phase_still_posts_its_comment`; `All checks passed!`. A traceback on stderr that ends in
`KeyboardInterrupt` under `Task exception was never retrieved` is asyncio's note about the interrupts the tests raise, not a
failure.

- [ ] **Step 5: See each test fail for the right reason**

Both scripts change a file, run pytest and put the file back. Let them end (about 3 and 5 minutes): one that is killed
leaves its change behind. Run each in the background if your shell has a time limit, one after the other, never both at
once. After a kill, run `git checkout -- unlit`, and repeat Steps 2 and 3 on a fresh `git checkout -- $F` if the test file was
changed.

First the flipped expectations: `python3 /tmp/rc71b-block.py $P flip > /tmp/rc71b-flip.py && python3 /tmp/rc71b-flip.py`

<!-- block: flip -->
````python
"""Each flip: (tests, text inside the first of them, its flipped text, how many rows turn red)."""
import os, subprocess, pathlib
os.environ["PYTHONDONTWRITEBYTECODE"]="1"
T="tests/modules/runs/application/services/test_lane_service.py"; p=pathlib.Path(T); s=p.read_text()
F=[
("test_a_resume_hands_on_the_plans",'[["(resumed at plan)"], []]','[["(resumed at implement)"], []]',1),
("test_a_plan_missing_the_storys_entry","pytest.raises(KeyError)","pytest.raises(LaneEscalated)",3),
("test_a_story_with_nothing_left","assert answer == lane.tip(story)",'assert answer == lane.tip("b")',2),
("test_a_merged_story_builds_its_base","[*agents, *phases(\"j1\")]","phases(\"j1\")[1:]",3),
("test_a_merged_lane_that_finds_the_stop_fired",'outcome(w, "stopped", "j1"','outcome(w, "stopped", None',1),
("test_a_failed_base_escalates_the_story_at_base",'failed_phase="base"','failed_phase="verify"',2),
("test_a_base_whose_resolver_was_stopped",'outcome(w, "stopped", story=J','outcome(w, "escalated", story=J',1),
("test_any_other_error_from_the_base","is WorkflowStepError","is BaseFailed",1),
("test_an_escalation_after_the_base",", base=lane.root(J),",",",1),
("test_an_open_subtask_less_merged_story",'"done", story=CLOSED_MERGED, level=None','"done", story=CLOSED_MERGED, level=0',1),
("test_a_clean_lane_posts_one_done_comment",', "s2": [done_comment(lane, "s2")]}',"}",1),
("test_an_escalated_drive_posts_one_escalation",'"the suite is red")]}','"b1")]}',1),
("test_a_second_lease_escalating","for lane in (first, second)]","for lane in (first,)]",1),
("test_a_done_drive_resumed_at_a_phase",'lane, "s1", resumed_at)','lane, "s1", "verify")',2),
("test_a_failed_merged_base_posts","== {J: [comment.body]}","== {}",1),
("test_a_base_whose_resolver_a_stop_parked",'== ({}, [])','== ({}, ["pending"])',1),
("test_a_comment_the_board_refuses","(warnings(lane), {})","(warnings(lane)[1:], {})",3),
("test_the_outcome_is_recorded_before","(written, queued) for","(written[:-1], queued) for",2),
("test_a_comment_flush_failing_other",'(w, "escalated", completed=["s1"], detail','(w, "escalated", "s1", completed=["s1"], detail',1),
("test_a_failure_after_a_subtask",'"s1": "done", "s2": "pending"','"s1": "escalated", "s2": "pending"',3),
("test_a_story_row_failing",'"s1": "done", "s2": "done"','"s1": "done", "s2": "escalated"',1),
]
for k,o,n,want in F:
    at=s.index(f"def {k}"); i=s.index(o,at); following=s.find("\ndef ",at+1)
    assert i<(following if following>0 else len(s)),k
    p.write_text(s[:i]+n+s[i+len(o):])
    try: r=subprocess.run(["timeout","90","uv","run","pytest","-q","-k",k,T],capture_output=True,text=True).stdout
    finally: p.write_text(s)
    print(k, sum(l.startswith("FAILED") for l in r.splitlines()), "of", want, flush=True)
````

Expected: on every line the two numbers are equal.

Then mutants of the code under test: `python3 /tmp/rc71b-block.py $P mutants > /tmp/rc71b-mut.py && python3 /tmp/rc71b-mut.py`

<!-- block: mutants -->
````python
"""Each mutant: (name, file, old, new). Run the second half's tests; print what turns red."""
import os, subprocess, pathlib
os.environ["PYTHONDONTWRITEBYTECODE"]="1"
B="unlit/modules/runs/application/services/"
L=B+"lane_service.py"; R=B+"story_recorder_service.py"
T="tests/modules/runs/application/services/test_lane_service.py"
FIRST="clean_lane_drives or warnings_of_every or an_escalated_drive_triggers or stopped_drive_parks or between_subtasks or finds_the_stop_fired_drives or any_error_inside or keyboard or a_relaunch"
POST="                recorder.add_warnings(self._comments.post(done, repo_dir))\n"
M=[
("open checkpoint read on a resume",L,"plan.checkpoints.get(subtask.id) if plan.resuming else self._open_checkpoint(subtask.id, task_digest)","self._open_checkpoint(subtask.id, task_digest)"),
("open checkpoint when the plan has none",L,"plan.checkpoints.get(subtask.id) if plan.resuming else self._open_checkpoint(subtask.id, task_digest)","plan.checkpoints.get(subtask.id) or self._open_checkpoint(subtask.id, task_digest)"),
("missing root forgiven",L,"root_plan = plan.roots[story.id]","root_plan = plan.roots.get(story.id) or RootPlan('base', 'main', ())"),
("missing tip forgiven",L,"[plan.tips[blocker] for blocker in root_plan.blockers]","[plan.tips.get(blocker, 'main') for blocker in root_plan.blockers]"),
("done story builds its base",L,"if not builds_a_base_alone(story, root_plan):","if root_plan.kind != 'merged':"),
("done story answers its root",L,"                return plan.tips[story.id]","                return root_plan.branch"),
("tips reversed",L,"for blocker in root_plan.blockers]","for blocker in reversed(root_plan.blockers)]"),
("base never built",L,'            if root_plan.kind == "merged":\n                self','            if root_plan.kind == "never":\n                self'),
("resolver checkpoint dropped",L,"resume_from=plan.checkpoints.get(resolver_card_id(story_id)),","resume_from=None,"),
("any resolver checkpoint",L,"resume_from=plan.checkpoints.get(resolver_card_id(story_id)),","resume_from=next(iter(plan.checkpoints.values()), None),"),
("base built under a fired stop",L,"        if stop.triggered:\n            raise LaneStopped(recorder.stopped(remaining[0].id, None))\n",""),
("stop not triggered on a failed base",L,"            stop.trigger(story_id)\n            outcome = recorder.escalated(None, \"base\"","            outcome = recorder.escalated(None, \"base\""),
("parked base escalates",L,"            if error.stopped:\n                raise LaneStopped(recorder.stopped(None, None)) from error\n",""),
("base off the outcome",L,"        recorder.base_built(root_plan)\n",""),
("base-only lane skipped",L,"if not builds_a_base_alone(story, root_plan):","if True:"),
("no done comment",L,POST,""),
("no escalation comment",L,"raise LaneEscalated(_warned(outcome, self._comments.post(comment, repo_dir)))\n        recorder","raise LaneEscalated(outcome)\n        recorder"),
("no base-failed comment",L,"raise LaneEscalated(_warned(outcome, self._comments.post(comment, repo_dir))) from error","raise LaneEscalated(outcome) from error"),
("reason dropped",L,"reason=agent_reason(result.results, phase)","reason=None"),
("token not the lease's",L,"token=self._comments.token","token='one'"),
("resumed_at dropped",L,"resumed_at=result.resumed_at","resumed_at=None"),
("done comment's warnings dropped",L,POST,"                self._comments.post(done, repo_dir)\n"),
("comment posted before the row",L,"        recorder.subtask_done(subtask.id, row.branch)\n        return compose_done(","        self._comments.post(compose_done(run_id=self._comments.run_id, card_id=subtask.id, results=result.results, branch=row.branch, resumed_at=result.resumed_at), repo_dir)\n        recorder.subtask_done(subtask.id, row.branch)\n        return compose_done("),
("subtask still in hand after done",L,"                current = None\n",""),
("escalation never recorded on the story",R,"        self._record_story(\"escalated\")\n",""),
]
for name,f,o,n in M:
    p=pathlib.Path(f); s=p.read_text(); assert s.count(o)==1,(name,s.count(o))
    p.write_text(s.replace(o,n))
    try:
        r=subprocess.run(["timeout","90","uv","run","pytest","-q","-k",f"not ({FIRST})",T],capture_output=True,text=True).stdout
    finally: p.write_text(s)
    red=[l.split("::")[1].split(" - ")[0] for l in r.splitlines() if l.startswith("FAILED")]
    print(f"{name}: {len(red)} red", [x[:40]+x[-25:] for x in red[:3]], flush=True)
````

Expected: 25 lines, none with `0 red`. Then `git status --short unlit` prints nothing.

- [ ] **Step 6: Update the test map and the deviation's pin**

```bash
python3 /tmp/rc71b-block.py $P docs > /tmp/rc71b-docs.patch && git apply /tmp/rc71b-docs.patch
uv run pytest -q tests/architecture
```

<!-- block: docs -->
````diff
diff --git a/docs/project/engine-deviations.md b/docs/project/engine-deviations.md
index f06a9238..f35cf084 100644
--- a/docs/project/engine-deviations.md
+++ b/docs/project/engine-deviations.md
@@ -861,8 +861,10 @@ the `unlit` test that pinned the old value, and that edit is the deviation, not
   phase renders `phase: None` in the comment and `--phase None` in its logs command, though the parameter is a `str`.
 - **`unlit`.** `LaneService` passes `failed_phase or ""`, as `card_outcome_comment` does: the comment's line reads
   `phase:` with no value and the logs command `--phase` with none; the lane's outcome keeps `failed_phase` `None`.
-- **Differs from.** No recording is known to reach an escalated drive with no phase. The pin is
-  `tests/modules/runs/application/services/test_lane_service.py::test_an_escalated_drive_with_no_phase_still_posts_its_comment`.
+- **Differs from.** No recording is known to reach an escalated drive with no phase, and the real walk names a phase for
+  every escalation (`?` before any), so no test drives `LaneService` there. The pin of the rule is
+  `tests/modules/runs/application/logic/test_card_outcome_comment.py::test_the_outcome_comment_is_chosen_by_the_walk_s_status_first`,
+  row `escalated-with-no-phase`.
 - **Commit.** `8d6391d`.
 - **Milestone 5.** The replay must expect `phase:` with no value in that comment.
 
diff --git a/docs/project/engine-test-map/test_orchestrate.md b/docs/project/engine-test-map/test_orchestrate.md
index 937b5887..ceb965d9 100644
--- a/docs/project/engine-test-map/test_orchestrate.md
+++ b/docs/project/engine-test-map/test_orchestrate.md
@@ -585,8 +585,8 @@ Not built here:
 | `test_an_integrate_escalation_leaves_an_integrate_failed_run_end_comment:6296` | reshaped | `MN::test_an_integrate_escalation_is_recorded_reported_and_commented`, `ME::test_an_integrate_escalation_records_escalated_and_reports_its_payload` | the `integrate failed at` line is `ME`'s |
 | `test_a_lane_escalation_leaves_an_escalated_run_end_comment_naming_the_parked:6323` | moved | `MN::test_a_lane_escalation_comments_its_subtask_and_the_run_end_names_the_parked` |  |
 | `test_an_escalation_comments_only_the_escalated_subtask_and_the_milestone:6367` | reshaped | `LS::test_an_escalated_drive_posts_one_escalation_comment_on_that_subtask_only`, `ME::test_an_escalated_lane_comments_only_its_subtask_and_the_milestone` | row `posted`; Finding 32 |
-| `test_a_second_life_escalating_at_the_same_phase_adds_a_second_escalation_comment:6407` | reshaped | `LS::test_a_second_lease_escalating_at_the_same_phase_posts_a_second_comment` | two posters with different tokens over one outbox |
-| `test_a_resume_after_the_fix_keeps_the_escalation_and_adds_done_resumed_at_review:6431` | reshaped | `LS::test_a_done_drive_resumed_at_a_phase_names_it_and_one_that_declined_its_checkpoint_does_not` | row `resumed-at-review`; the drive's `resumed_at` |
+| `test_a_second_life_escalating_at_the_same_phase_adds_a_second_escalation_comment:6407` | reshaped | `LS::test_a_second_lease_escalating_at_the_same_phase_posts_a_second_comment` | one run held twice, so under two tokens: one comment per token, none more for a second escalation under the first |
+| `test_a_resume_after_the_fix_keeps_the_escalation_and_adds_done_resumed_at_review:6431` | reshaped | `LS::test_a_done_drive_resumed_at_a_phase_names_it_and_one_that_declined_its_checkpoint_does_not` | row `resumed-at-review`; a run killed at its review and resumed |
 | `test_a_lane_whose_walk_declined_its_checkpoint_posts_done_without_resumed_at:6462` | reshaped | `LS::test_a_done_drive_resumed_at_a_phase_names_it_and_one_that_declined_its_checkpoint_does_not` | row `declined` |
 | `test_a_failed_merged_base_comments_on_its_story:6486` | reshaped | `LS::test_a_failed_merged_base_posts_a_base_failed_comment_on_its_story` | Finding 32 |
 | `test_a_subtask_less_storys_failed_base_comments_on_that_story:6510` | reshaped | `BO::test_a_failed_base_posts_a_base_failed_comment_on_the_story` | Finding 32 |
@@ -899,7 +899,7 @@ Not built here:
 | `LS::test_the_warnings_of_every_drive_ride_on_the_outcome_in_order` | every drive's warnings, in arrival order, on the `done` outcome and on a later escalation's |
 | `LS::test_an_escalated_drive_triggers_the_stop_and_escalates_at_its_phase` | a review that leaves a blocker: the subtask's and the story's rows `escalated`, the stop triggered for the story, no agent of a later subtask launched |
 | `LS::test_a_lane_that_finds_the_stop_fired_drives_nothing` | a stop already fired: only the story `stopped`, no agent launched, `primary` kept; no board read, since the first subtask's card is gone and nothing fails |
-| `LS::test_a_resume_hands_on_the_plans_checkpoint_and_never_reads_the_open_one` | on a resume the plan's checkpoint is handed on and the lenient read never made |
+| `LS::test_a_resume_hands_on_the_plans_checkpoint_and_never_reads_the_open_one` | on a resume the plan's checkpoint is handed on; a newer open one of the same subtask and an open one of the next are not continued |
 | `LS::test_a_merged_story_builds_its_base_from_the_blockers_tips_before_its_first_subtask` | rows `the storys resolver checkpoint`, `only another cards resolver checkpoint`: the resolver continues from the story's own checkpoint only |
 | `LS::test_an_escalation_after_the_base_keeps_the_base_on_its_outcome` | an escalation after the base was built carries the base |
 | `LS::test_an_open_subtask_less_merged_story_runs_the_base_only_lane` | an open subtask-less story on a merged root runs the base-only lane: its answer and its escalation |
@@ -949,8 +949,7 @@ Not built here:
 | `RC::test_post_queues_under_the_run_at_the_clocks_now_then_flushes_only_its_card` | queued under the run at the clock's now; only its card flushed |
 | `RC::test_a_board_refusal_is_one_warning_and_the_comment_stays_pending` | a board refusal is one warning, the row pending |
 | `RC::test_a_leftover_row_of_an_earlier_run_on_the_same_card_is_posted_by_the_same_call` | an earlier run's row on the card goes out with it |
-| `LS::test_an_escalated_drive_with_no_phase_still_posts_its_comment` | the escalation comment of a drive with no phase (engine-deviations.md) |
-| `LS::test_the_outcome_is_recorded_before_its_comment_is_posted` | the outcome rows precede the comment's outbox calls |
+| `LS::test_the_outcome_is_recorded_before_its_comment_is_posted` | the outcome rows are in the store when the comment is queued |
 | `LS::test_a_comment_flush_failing_other_than_on_the_board_escalates_the_lane_with_no_phase` | a non-board flush failure is the lane's no-phase escalation, the comment queued |
 | `RP::test_took_over_answers_the_displaced_holder_and_journals_nothing` | the fake's `took_over` |
 | `DP::test_a_recorded_milestone_run_took_over_nothing_by_default` | `RecordedMilestoneRun.took_over` defaults to `None` |
````

Expected: all passed. Without the patch `test_every_map_row_names_a_test_that_exists` fails on the dropped id.

- [ ] **Step 7: Check what nothing names**

```bash
for f in FakeOutboxRecords FakeRunRecords FakeRunsBoard FakeSubtaskDriver FakeSubtaskWalker FakeWorkflowSteps; do
  grep -rlw $f tests | grep -v "tests/fakes/\|/ports/\|tests/architecture" | tr '\n' ' '; echo "<- $f"
done
```

Expected: `services/test_lane_service.py` is on no line, and `services/story_rig.py` is on every line, so nothing is deleted
and `LEGACY_RUNS` is unchanged.

- [ ] **Step 8: Gates**

```bash
uv run ruff check
uv run xarch check --strict
timeout 900 uv run pytest -q
```

Expected: `All checks passed!`, `OK: no violations`, all passed (5 to 10 minutes: run it in the background if your shell has
a time limit).

- [ ] **Step 9: Commit**

```bash
git add tests/modules/runs/application/services/test_lane_service.py docs/project/engine-test-map/test_orchestrate.md docs/project/engine-deviations.md
git commit -F - <<'MESSAGE'
tests(runs): the rest of lane_service runs the real code

Every test from test_a_resume_hands_on_the_plans_checkpoint_and_never_reads_the_open_one to the end of the file runs
LaneService over the wired program, as the first half does (RC.71a), so the file names no fake of unlit's own code and its
old rig is gone. A merged base is cut and merged by real git, a resolver is stopped by a pause or a killed run, a second
lease is a resume of the same run, a refused comment is a board lock that cannot be taken, and a store failure is an
unreadable row or a trigger in the real store. story_rig.py still names the six fakes, so LEGACY_RUNS is unchanged.

The code wins: the real preflight refuses an open story with no subtasks, so the base-only test reopens a closed one in
the plan; a board whose lock is refused also makes the walk's two status marks warn, so the done row lists them.

Dropped: tests/modules/runs/application/services/test_lane_service.py::test_an_escalated_drive_with_no_phase_still_posts_its_comment: fake-only (the real walk names a phase for every escalation, "?" before any; the rule stays pinned on card_outcome_comment by the row escalated-with-no-phase of test_card_outcome_comment.py)

Map: the dropped test's row goes and four notes of test_orchestrate.md say what the tests assert now; the section "An
escalated drive with no phase still posts its escalation comment" of engine-deviations.md names the remaining pin.

Time: the file's 50 tests in about 10 s with temporary files in RAM, none over 1 s (slowest 0.5 to 0.7 s,
test_the_warnings_of_every_drive_ride_on_the_outcome_in_order, which builds two lanes in two sandboxes). The average is
about 0.2 s: each test walks one or two subtasks of seven agents over real git.
MESSAGE
```

Add the trailers your brief asks for (`Plan-Hash`, `Co-Authored-By`). If the time or the ids you measured differ, write yours.
