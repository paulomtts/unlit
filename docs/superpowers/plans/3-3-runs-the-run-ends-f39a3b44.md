STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

## The spec

Copied verbatim from `docs/superpowers/specs/3-3-runs-the-run-ends-f39a3b44.md` (headings one level down).

## 3.3 runs: the run ends when nothing can start, and a resume picks the stuck story up: design

Card `f39a3b44` (milestone M08 run ergonomics, story 3 "A stuck story stops alone"). Blocked by card `f43633e9`
(3.2, on this branch as `d233fbba` and `d79176f3`: an escalating lane leaves the run's stop alone), which itself
follows card `48b536b0` (3.1, on this branch as `c2dde878`: the graph withholds only the dependents of a failed
node). Parent spec: `docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md`, called **RCD** below;
parent plan: `docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`, called **RCP** below. Neither file is in
this checkout's tree: read them with `git show docs/m08-recut-spec:<path>`.

### 0. Step limit (read first)

In EVERY step of this card (spec, plan, implement, review) never run the whole suite (no `uv run pytest -q -n 4`)
and never a whole folder such as `tests/` or `tests/modules`: a step has a 30-minute limit and the whole suite with
the run's temp folder on disk does not fit in it; steps of two earlier milestones were killed for this. Run only:

- `uv run pytest -q tests/modules/runs/application/test_run.py -k "stuck_story"`
- `uv run pytest -q tests/modules/runs/application/test_resume.py -k "stuck_story"`
- once, before the commit, the two whole files the card touches (they are the blast radius of a helper change):
  `uv run pytest -q -n 4 tests/modules/runs/application/test_run.py tests/modules/runs/application/test_resume.py`
- `uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_no_wall_clock.py`
- `uv run ruff check`
- `uv run xarch check --strict`

The run's own verify step runs the full gate after review. Reviewer: do not run the suite either. The plan must open
with this exact first line:

`STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.`

Implement and review obey that line even where a methodology text says to run the project's whole suite.

### 1. Goal

Prove, end to end through the real `RunsController` with the scripted agent and real `git`, the rule of RCD 6.1 that
cards 3.1 and 3.2 put in place:

1. a story whose lane escalates stops alone: a story that does not depend on it still starts and finishes `done`;
2. the story's dependent never starts and stays `pending`;
3. the run ends `escalated` the moment no story runs and none can start, with no launch after the free story's last
   one and no Integrate;
4. `unlit resume` of that run finishes the stuck story, runs its dependent, integrates, and never relaunches the story
   that was already `done`.

This is a test-only card. No production code is expected to change. If a test shows a path that keeps the run alive
(the run does not end, a launch follows the free story's last one, or the resume relaunches the done story), the fix
goes in the service that holds that path, and the commit message says so (RCP Task 3.3, "Interfaces", lines 326-327).

### 2. Inherited constraints

- RCD 6.1 (lines 132-140): a story is stuck when its lane escalated (a subtask's walk ended `escalated`, or its
  merged base failed); stories that do not depend on it keep running and keep starting; its dependents, and theirs,
  never start in this run and stay `pending`; the run ends when no story runs and none can start, then ends
  `escalated`, with no Integrate.
- RCD 6.2 (lines 148-149): `collect_outcomes` marks the first escalation `primary`; the engine ends the run
  `escalated` when any lane escalated.
- RCD 6.3 (lines 153-159): the run row reads `started` while healthy stories run; the moment the last running lane
  returns the engine writes the run row `escalated`. The proof is through the real controller with the scripted
  agent: C blocked by A, B free; A escalates; B ends `done`; C stays `pending`; the run ends `escalated` with no launch
  after B's last one; `resume` finishes A, runs C and integrates.
- RCD 6.3 (lines 161-162) and RCD section 2 (line 36): the recorded scenarios `milestone_parked_continues` and
  `parallel_relaunch_after_escalation` are not edited; nothing under `tests/scenario/` is touched.
- RCP Task 3.3 (lines 320-339): files, the two test names, the "Fails with" and the commit message
  `test(runs): a stuck story stops alone, the run ends at once and resumes`.
- RCP Global Constraints (lines 20-42), each binding on this card:
  - one card, at most about 300 changed lines of code and tests; green on its own;
  - the three gates green (`uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`), the first run
    by the verify step only (section 0);
  - `uv run xarch where <path>` before creating or moving a file (this card creates and moves none);
  - no `#` comments in `unlit/` or `tests/` (tool directives stay); docstrings state the contract only, and each
    touched docstring is updated to the new contract;
  - tests run real code and fake only the edges (the `claude` CLI and other processes, `git` where faked, the clock,
    sleeping, ids); no new `Fake*` class; `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/` are
    not edited;
  - nothing under `tests/scenario/` is edited; no workflow digest change; `SCHEMA_VERSION` stays 1;
  - temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`;
  - a renamed or removed test: update every row of `docs/project/engine-test-map/` that names it (this card renames
    and removes none);
  - no test asserts on the wall clock; only `wait_until` (`tests/modules/runstore/wait.py`) waits on a deadline.
- Card note: `tests/modules/runs/application/test_resume.py` is also extended by task 2.2 in a parallel story. Add
  tests and helpers at the end of the file; do not reshape, rename or reorder what is there.
- Commit with the `Plan-Hash` trailer the card branch needs and the `Co-Authored-By` trailer.

### 3. The board both tests use

A milestone (`MILESTONE_TITLE` in `test_run.py`; `M` style in `test_resume.py`) with three stories, each of one
subtask:

| Story | Subtask | Blocked by |
|---|---|---|
| `A` | `A subtask 1` | nothing |
| `B` | `B subtask 1` | nothing |
| `C` | `C subtask 1` | `A` |

Seeded in that order (A before B), run as a milestone (`RunMilestone`) with the default `max_concurrent=1`.

Why `max_concurrent=1`: the scripted agent keys its plays by phase and launch count, not by story
(`tests/fakes/scripted_agent.py`, `ScriptedAgent`). With one lane at a time the lanes run whole, in a fixed order, so
"the first `implement` launches belong to A" is a fact of the run, not a race. Two lanes at once would make which
story gets the garbled `implement` a race. Each test asserts that the escalated story is A at `implement`, so a change
of lane order fails loudly rather than silently testing the wrong story. With one lane, before 3.1 and 3.2 the
escalation of A fired the run's stop and B never ran (it ended `stopped`, or `pending` with no launch); after them B
starts after A escalates, which is the observable half of RCD 6.1 that one lane can show.

The escalation: `plays = {"implement": [<Garbles("not json")> repeated once per attempt the task workflow gives
`implement`, then Passes()]}`. The planner reads the attempt count from the built-in `task` workflow (the resume test
`escalated` row shows `review.2`, so a garbled phase is tried more than once before it escalates) and writes that many
`Garbles` then one `Passes`, so every attempt of A's `implement` garbles and B's `implement` passes. The last play
repeats once plays run out, so B's later launches pass too. Every other phase has no plays and passes.

Identifying a launch's story: `AgentLaunch` carries `phase`, `role`, `cwd` and `brief`. A subtask's launches run in its
worktree (`worktree_for(REPO, <subtask branch>)`); the integrate launches run in the integration worktree. The tests
map each launch's `cwd` to the story title whose subtask worktree it is (`"integrate"` for the integration worktree),
and keep an unknown `cwd` as its own string so a failing assertion shows it. The planner confirms by one run that
launches carry these `cwd`s; if a phase runs elsewhere, it maps by the brief's `## branch` section instead.

Worktrees: the command runner holds the directories it is given (`FakeCommandRunner(directories=...)`). The tests give
it the worktrees of `A subtask 1`, `B subtask 1`, `C subtask 1` and the integration branch of the prefix. In
`test_run.py`, `boarded` holds only `WORKTREES`; the planner either gives `boarded` a keyword `directories` defaulting
to `WORKTREES` (its docstring updated) or builds the program with `wired` in a new helper; it does not change what any
existing test sees.

### 4. Observable behavior

#### 4.1 The run (`test_run.py`)

`w.runs.run(asked(WHOLE))` over the board of section 3:

- returns a `RunReported`, not an exception and not a refusal;
- its `report` (the `escalated_payload` shape) has `escalated` `True`, `story` A's card id, `failed_phase`
  `"implement"`, and no `stopped`, `also_escalated` or `integrated` key;
- the stored run (`recorded(w, WHOLE_RUN)`) has `status` `"escalated"`, and its story rows read A `escalated`,
  B `done`, C `pending` (a story with no lane keeps the model's default `pending`);
- the agent launches, in order, are A's phases up to and including its last `implement` attempt, then every phase of
  `TASK_PHASES` for B; no launch belongs to C or to the integration worktree; the last launch belongs to B (it is B's
  `review`);
- the call returns: the run does not hang waiting on C. The test itself is the proof that the process ends; no
  wall-clock assertion and no deadline.

#### 4.2 The resume (`test_resume.py`)

Given that run, escalated (built in the file with `settle` then `run`, as `started` does, but with the board of
section 3 and the plays of section 3), then `w.agent.plays = {}` so every launch passes:

- `w.runs.resume(ResumeRun(RUN_ID, REPO))` returns a `RunResumed` whose report has `done` `True` and `resumed` `True`,
  and an `integrated` entry whose `merged` holds A, B and C's story ids;
- the stored run has `status` `"done"` and every story row `done`; the board shows A, B and C `done`;
- the launches after the resume belong only to A, C and the integration worktree, in that order of first appearance;
  A's first launch is its `implement` (the resume picks A up from its checkpoint, not from `explore`); C's launches
  are every phase of `TASK_PHASES`; no launch belongs to B. Integrate's launches (a `resolve` when the stories' merges
  conflict) are not counted: the proof that Integrate ran is the `integrated` entry, not a launch.

#### 4.3 Error paths and what is out of reach

- A free story that itself escalates: covered at the service tier by card 3.2
  (`test_lane_service.py`, `test_supervise_service.py`); not repeated here.
- `unlit pause`, `unlit cancel` and an unexpected exception in a lane still stop the whole run (RCD 6.1, line 139):
  covered by 3.2's kept test `test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message` and by
  the existing pause tests; not this card's.
- A failed merged base as the cause of a stuck story: covered by 3.2 at the service tier; this card proves the
  `implement` path end to end only.

### 5. Tests

| Test | File | Tier | Why this tier |
|---|---|---|---|
| `test_a_stuck_story_stops_alone_and_the_run_ends_when_nothing_can_start` | `tests/modules/runs/application/test_run.py` | integration (application, real controller, real `git`, scripted agent at the `claude` edge) | RCD 6.3 asks for the proof through the real controller: the claim spans the graph runner (3.1), the lanes (3.2), the engine's end of run and the run store, which no single service test covers. |
| `test_a_resume_finishes_the_stuck_story_and_its_dependents` | `tests/modules/runs/application/test_resume.py` | integration (same) | The resume crosses the run store's checkpoints, the census of done stories and Integrate; only the controller wires them together. |

Both test names contain `stuck_story`, so the `-k "stuck_story"` filters of section 0 select exactly them.

**Fails with** (RCP line 337): before 3.1 and 3.2, B ends `stopped` (or never launches) and the launch list ends at
A's `implement`. On this branch both are merged, so both tests are expected to pass at once. The plan's "see it fail"
step records this reasoning instead of reverting merged commits: no step of this card rewrites or resets the branch.
A test that fails on this branch is a finding: it shows a path that keeps the run alive or relaunches B, and section 1
says where the fix goes.

### 6. Out of scope

- Any production code, unless a test shows a path that keeps the run alive (section 1).
- `tests/scenario/` and the recordings `milestone_parked_continues` and `parallel_relaunch_after_escalation`.
- Two lanes at once (`max_concurrent=2`) racing an escalation against a running sibling: the scripted agent cannot
  target a story by launch count when lanes interleave, and RCD 6.1's "keep running" half is proven at the service
  tier by 3.2 (`test_an_escalation_leaves_the_running_lane_to_finish_and_its_dependent_pending`).
- Task 2.2's changes to `test_resume.py` (resume bounds), the deviations list and the test map (story 12).
- Board runs (`RunBoard`) and story runs (`RunStory`) of the same shape.

---

# 3.3 runs: a stuck story stops alone, the run ends at once and resumes: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Two integration tests that prove, through the real `RunsController`, that a story whose lane escalates
stops alone, that the run then ends `escalated` with no further launch, and that `unlit resume` finishes the stuck
story, runs its dependent and integrates without relaunching the story that was already `done`.

**Architecture:** Test-only card. One test at the end of `tests/modules/runs/application/test_run.py` (with a
`directories` keyword added to its `boarded` helper), one test at the end of
`tests/modules/runs/application/test_resume.py`. Both build the board of spec section 3 (stories A, B, C; C blocked
by A) and have the scripted agent garble the first `implement` launch, which is A's because the run uses one lane at
a time (`max_concurrent=1`, the default).

**Tech Stack:** Python 3.13, pytest, the `wired` test rig (`tests/modules/runs/application/wired.py`), the scripted
agent (`tests/fakes/scripted_agent.py`), real `git` in the sandbox repository.

**Spec:** `docs/superpowers/specs/3-3-runs-the-run-ends-f39a3b44.md` (copied in full above).

## Global Constraints

- STEP LIMIT: never run `uv run pytest -q -n 4` (the whole suite) or a whole folder. Run only the commands this plan
  names. The run's verify step runs the full gate.
- At most about 300 changed lines of code and tests (this plan changes about 140: 135 added, 6 removed).
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay). Docstrings state the contract only.
  Each touched docstring is updated to the new contract.
- Tests run real code and fake only the edges. No new `Fake*` class. Do not edit `architecture/unlit/unlit.yaml`,
  the guards, `tests/architecture/`, anything under `tests/scenario/`, or the recordings in `tests/recordings/`.
- No workflow digest change; `SCHEMA_VERSION` stays 1. No file is created or moved (so no `xarch where` is needed).
- Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py` (the `wired` rig
  already does this).
- No test asserts on the wall clock; only `wait_until` waits on a deadline. These tests wait on nothing.
- `tests/modules/runs/application/test_resume.py` is also extended by task 2.2 in a parallel story: add the new
  constants, helper and test at the END of the file. The only change above that is adding names to the existing
  import lines. Do not reshape, rename or reorder anything that is there.
- No test is renamed or removed, so no row of `docs/project/engine-test-map/` changes.
- Commit message: `test(runs): a stuck story stops alone, the run ends at once and resumes`, with the `Plan-Hash`
  trailer of this card branch and the `Co-Authored-By` trailer.
- Line length is 140 (`ruff.toml`).

## Facts the planner checked by running the code on this branch

These are not guesses; each was seen in a throwaway run that was then deleted.

1. A garbled `implement` result escalates on its FIRST launch (the result path is `.../implement.1/result.json`).
   No retry happens. So the plays are `{"implement": [Garbles("not json"), Passes()]}`: one `Garbles`, then
   `Passes`, which repeats for every later `implement` launch (B's, and later A's and C's on resume). The spec's
   "one `Garbles` per attempt" is therefore exactly one `Garbles`. With `[Garbles] * 3 + [Passes]`, B's `implement`
   also garbled and the report gained `also_escalated`, which is the wrong test.
2. Every launch's `cwd` is a subtask worktree (`worktree_for(REPO, <subtask branch>)`) or, for `resolve`, the
   integration worktree. So mapping a launch to its story by `cwd` works; no brief parsing is needed.
3. In `test_run.py` (`boarded`, `SPREAD_UUIDS`, clock `NOW` = 2026-09-30 08:00:30 UTC) the escalated run's report is
   exactly `{"escalated": True, "run_id": WHOLE_RUN, "level": 0, "story": card(2), "subtask": card(3),
   "failed_phase": "implement", "detail": "<RUNS>/<WHOLE_RUN>/<card(3)>/implement.1/result.json is not valid JSON:
   Expecting value: line 1 column 1 (char 0)", "warnings": []}`. The stored run is `escalated`, its story rows are
   A `escalated`, B `done`, C `pending` (no `integrate` row), and the board shows A `in_progress`, B `done`,
   C `blocked`. The launches are A: explore..implement, then B: explore..review.
4. In `test_resume.py` style (settle, then run, prefix `t`, clock `tests.fakes.edges.NOW` = 2026-01-01), the resume
   MUST use `uuids=SPREAD_UUIDS`. With the default id source every card's short id is `00000000`; C stacks on A's
   tip, and `plan_check` (`unlit/modules/workflow/application/services/plan_check_service.py:34-40`) finds A's
   validated plan by that shared short id, so C skips `spec` and `plan` and the resume escalates at C's
   `docs_commit`. Real boards mint `uuid4` ids, so this is an artifact of colliding test ids, not of the rule this
   card proves, and it is out of scope (spec section 6). With `SPREAD_UUIDS` the run id is
   `20260101T000000Z-00000002`, the ids are `M` = `SPREAD_UUIDS[1]`, `A` = `[2]`, `A subtask 1` = `[3]`, `B` = `[4]`,
   `B subtask 1` = `[5]`, `C` = `[6]`, `C subtask 1` = `[7]`, and the worktrees are
   `REPO/.claude/worktrees/t/task-a-subtask-1-00000004`, `.../t/task-b-subtask-1-00000006`,
   `.../t/task-c-subtask-1-00000008` and `REPO/.claude/worktrees/t-integrate`.
5. The resume answers `RunResumed` with `done` and `resumed` `True` and `integrated.merged` `[A, B, C]`; the stored
   run is `done` with rows A, B, C and `integrate` all `done`; the board shows A, B, C `done`; the launches after the
   resume are A: implement, review; C: explore..review; then two `resolve` in the integration worktree. B is not
   launched.

## Review Focus

Failure modes a user would hit that the spec implies but does not spell out, each pinned by an assertion in the
task that owns it:

1. The resume relaunches B, the story that already finished `done` (wasted agent time, and B's branch rewritten):
   pinned in Task 2 by the exact list of non-integrate launches after the resume, which holds no `B`.
2. The resume restarts A from `explore` instead of its checkpoint (wasted work): pinned in Task 2, the first
   launch after the resume is `("A", "implement")`.
3. The board misleads after the escalated run: the dependent C should read `blocked`, not `in_progress` or `done`,
   and B `done`: pinned in Task 1 by the board statuses of A, B and C.
4. An escalated run still integrates, or records an `integrate` row, so `unlit status` shows an Integrate that never
   happened: pinned in Task 1 by the exact story rows (no `integrate` key) and the exact launch list (no `integrate`
   launch).
5. The free story B is reported as escalated or stopped too (`also_escalated` / `stopped` in the report): pinned in
   Task 1 by the exact report equality.

---

### Task 1: The run: a stuck story stops alone and the run ends when nothing can start

**Files:**
- Modify: `tests/modules/runs/application/test_run.py:17` (import line), `:137-142` (`boarded`), and append at the
  end of the file (after `test_a_story_dry_run_starts_no_event_loop`, the last test, line 801).
- Test: `tests/modules/runs/application/test_run.py::test_a_stuck_story_stops_alone_and_the_run_ends_when_nothing_can_start`

**Interfaces:**
- Consumes: `boarded`, `a_story`, `asked`, `recorded`, `worktree`, `branch`, `card`, `WHOLE`, `WHOLE_RUN`, `RUNS`,
  `WORKTREES` (all already in `test_run.py`); `TASK_PHASES` (already imported from `wired`); `integration_branch`
  and `PREFIX` (already imported); `AgentLaunch`, `Garbles`, `Passes` from `tests/fakes/scripted_agent.py`.
- Produces: `boarded(*seeds, now=NOW, directories=WORKTREES) -> Wired` (new keyword; every existing call is
  unchanged), `a_stuck_story() -> Wired`, `lanes_of(launches: Sequence[AgentLaunch]) -> list[tuple[str, str]]`,
  constants `STORY_A`, `STORY_A_FIRST`, `STORY_B`, `STORY_C`, `STUCK_LANES`, `STUCK`, `UP_TO_IMPLEMENT`,
  `GARBLED_IMPLEMENT`. Task 2 uses none of them (it lives in another file).

- [ ] **Step 1: Give `boarded` a `directories` keyword**

In `tests/modules/runs/application/test_run.py`, replace lines 137-142:

```python
def boarded(*seeds: CardSeed, now: datetime = NOW) -> Wired:
    """The program at `now` over `REPO` with the milestone `MILESTONE_TITLE` and then `seeds` on its board, each card
    with its own short id, and the worktrees of `WORKTREES` held; `REPO` is located."""
    w = wired(cards=[CardSeed(MILESTONE_TITLE), *seeds], uuids=SPREAD_UUIDS, directories=WORKTREES, now=now)
    w.app.ports.runs.records.locate(REPO)
    return w
```

with:

```python
def boarded(*seeds: CardSeed, now: datetime = NOW, directories: Sequence[str] = WORKTREES) -> Wired:
    """The program at `now` over `REPO` with the milestone `MILESTONE_TITLE` and then `seeds` on its board, each card
    with its own short id, and the worktrees `directories` held (`WORKTREES` unless given); `REPO` is located."""
    w = wired(cards=[CardSeed(MILESTONE_TITLE), *seeds], uuids=SPREAD_UUIDS, directories=directories, now=now)
    w.app.ports.runs.records.locate(REPO)
    return w
```

`Sequence` is already imported (`from collections.abc import Callable, Sequence`, line 7). `WORKTREES` is defined
above `boarded`, so the default resolves.

- [ ] **Step 2: Import the plays and the launch type**

Replace line 17:

```python
from tests.fakes.scripted_agent import Answers
```

with:

```python
from tests.fakes.scripted_agent import AgentLaunch, Answers, Garbles, Passes
```

- [ ] **Step 3: Write the test, its constants and helpers at the end of the file**

Append to the end of `tests/modules/runs/application/test_run.py` (two blank lines before the first new line):

```python
STORY_A, STORY_A_FIRST, STORY_B, STORY_C = (card(n) for n in (2, 3, 4, 6))
"""The ids of the stories `A`, `B` and `C` of `a_stuck_story`, and of `A`'s one subtask."""
STUCK_LANES = {
    worktree(branch(3, "A subtask 1")): "A",
    worktree(branch(5, "B subtask 1")): "B",
    worktree(branch(7, "C subtask 1")): "C",
    worktree(integration_branch(PREFIX)): "integrate",
}
"""Each worktree a run of `a_stuck_story`'s milestone cuts, with the story whose lane runs in it, or `integrate`."""
STUCK = {"implement": [Garbles("not json"), Passes()]}
"""The plays where the first `implement` launch garbles its result and every later launch passes; a garbled result
escalates its subtask at once."""
UP_TO_IMPLEMENT = TASK_PHASES[:TASK_PHASES.index("implement") + 1]
"""The agent phases of the `task` workflow up to and including `implement`."""
GARBLED_IMPLEMENT = (
    f"{RUNS}/{WHOLE_RUN}/{STORY_A_FIRST}/implement.1/result.json is not valid JSON: Expecting value: line 1 column 1"
    " (char 0)"
)
"""The detail of the escalation of `A subtask 1` at its first `implement`."""


def a_stuck_story() -> Wired:
    """`boarded` with the stories `A`, `B` and `C`, in that order, each of one subtask, `C` blocked by `A`, the
    worktrees of `STUCK_LANES` held, and the agent playing `STUCK`."""
    w = boarded(*a_story("A"), *a_story("B"), *a_story("C", blocked_by="A"), directories=list(STUCK_LANES))
    w.agent.plays = dict(STUCK)
    return w


def lanes_of(launches: Sequence[AgentLaunch]) -> list[tuple[str, str]]:
    """Each launch as `(story, phase)`, the story read from `STUCK_LANES` by the launch's `cwd`; an unknown `cwd` is
    kept as its own text."""
    return [(STUCK_LANES.get(str(launch.cwd), str(launch.cwd)), launch.phase) for launch in launches]


def test_a_stuck_story_stops_alone_and_the_run_ends_when_nothing_can_start():
    w = a_stuck_story()

    answer = w.runs.run(asked(WHOLE))

    run = recorded(w, WHOLE_RUN)
    statuses = w.statuses()
    assert (
        answer, run.status, {story.card_id: story.status for story in run.stories},
        {title: statuses[title] for title in ("A", "B", "C")}, lanes_of(w.agent.launches),
    ) == (
        RunReported({
            "escalated": True, "run_id": WHOLE_RUN, "level": 0, "story": STORY_A, "subtask": STORY_A_FIRST,
            "failed_phase": "implement", "detail": GARBLED_IMPLEMENT, "warnings": [],
        }),
        "escalated",
        {STORY_A: "escalated", STORY_B: "done", STORY_C: "pending"},
        {"A": "in_progress", "B": "done", "C": "blocked"},
        [*(("A", phase) for phase in UP_TO_IMPLEMENT), *(("B", phase) for phase in TASK_PHASES)],
    )
```

What each part proves (spec 4.1):
- the exact `RunReported` means a report, not an exception or refusal, with `story` A, `failed_phase` `implement`,
  and no `stopped`, `also_escalated` or `integrated` key;
- the story rows mean A `escalated`, B `done`, C `pending` and no `integrate` row;
- the board statuses mean C is shown `blocked` and B `done` (Review Focus 3);
- the launch list means A ran up to its `implement`, then B ran every phase and its `review` is the last launch;
  nothing ran for C or in the integration worktree;
- the call returning at all means the run did not wait on C. No deadline and no wall clock.

- [ ] **Step 4: Run the test ("see it fail" is recorded, not reverted)**

The spec (section 5) says: before cards 3.1 and 3.2 this test fails (B ends `stopped` or never launches, and the
launch list ends at A's `implement`). Both cards are merged on this branch (`c2dde878`, `d233fbba`, `d79176f3`), so
the test is expected to pass at once. Do not revert, reset or rewrite the branch to watch it fail.

Run: `uv run pytest -q tests/modules/runs/application/test_run.py -k "stuck_story"`
Expected: `1 passed`.

If it fails, that is a finding (spec section 1): read the assertion diff. If the run did not end, a launch follows
B's `review`, or B is not `done`, find the service that keeps the run alive or stops B
(`unlit/modules/runs/application/services/supervise_service.py`, `lane_service.py`, `milestone_engine_service.py`),
fix it there with a service-tier test beside the existing ones, and say so in the commit message body. Do not change
this test's expectations to match a wrong behavior.

- [ ] **Step 5: Run the whole file once (the `boarded` change is shared by every test in it)**

Run: `uv run pytest -q -n 4 tests/modules/runs/application/test_run.py`
Expected: every test passes (no failures, no errors).

Do not commit yet; Task 2 ends with the one commit of this card.

---

### Task 2: The resume finishes the stuck story and its dependents

**Files:**
- Modify: `tests/modules/runs/application/test_resume.py:11-13` (import lines only) and append at the end of the
  file (after `test_a_misshapen_resume_records_nothing_and_launches_nothing`, the last test).
- Test: `tests/modules/runs/application/test_resume.py::test_a_resume_finishes_the_stuck_story_and_its_dependents`

**Interfaces:**
- Consumes: from `test_resume.py` itself: `PREFIX` (`"t"`), `INTEGRATE_WORKTREE`
  (`REPO / ".claude/worktrees/t-integrate"`), and the contract names it already imports (`ResumeRun`,
  `RunMilestone`, `RunReported`, `RunResumed`, `RunSettled`, `SettleRun`, `StartRun`); from `wired.py`:
  `SPREAD_UUIDS`, `TASK_PHASES`, `VERIFIED_PROFILE`, `CardSeed`, `Wired`, `a_repository`, `wired`; from
  `tests/fakes/scripted_agent.py`: `Garbles`, `Passes`.
- Produces: `STUCK_CARDS`, `STUCK_M`, `STUCK_A`, `STUCK_B`, `STUCK_C`, `STUCK_RUN`, `STUCK_LANES` (Path keys),
  `a_stuck_story_run() -> Wired`. These names do not clash with Task 1's: Task 1's live in `test_run.py`.

- [ ] **Step 1: Add the imports**

In `tests/modules/runs/application/test_resume.py`, replace line 12:

```python
from tests.fakes.scripted_agent import Garbles
```

with:

```python
from tests.fakes.scripted_agent import Garbles, Passes
```

and replace line 13:

```python
from tests.modules.runs.application.wired import VERIFIED_PROFILE, CardSeed, RunSeed, Wired, a_repository, wired
```

with:

```python
from tests.modules.runs.application.wired import (
    SPREAD_UUIDS,
    TASK_PHASES,
    VERIFIED_PROFILE,
    CardSeed,
    RunSeed,
    Wired,
    a_repository,
    wired,
)
```

(`ruff` sorts names in a `from` import; this order is the sorted one. If `uv run ruff check` reports `I001`, run
`uv run ruff check --fix tests/modules/runs/application/test_resume.py` and keep what it writes.)

- [ ] **Step 2: Write the test, its constants and helper at the end of the file**

Append to the end of `tests/modules/runs/application/test_resume.py` (two blank lines before the first new line):

```python
STUCK_CARDS = [
    CardSeed("M"), CardSeed("A", parent="M"), CardSeed("A subtask 1", parent="A"), CardSeed("B", parent="M"),
    CardSeed("B subtask 1", parent="B"), CardSeed("C", parent="M", blocked_by=["A"]), CardSeed("C subtask 1", parent="C"),
]
"""A milestone `M` with the stories `A`, `B` and `C`, in that order, each of one subtask, `C` blocked by `A`."""
STUCK_M, STUCK_A, STUCK_B, STUCK_C = (str(SPREAD_UUIDS[n]) for n in (1, 2, 4, 6))
"""The ids `SPREAD_UUIDS` gives `M` and its stories in `STUCK_CARDS`; every card has its own short id, so no card
finds another card's plan by it."""
STUCK_RUN = "20260101T000000Z-00000002"
"""The id of the run of `STUCK_M` at `NOW`."""
STUCK_LANES = {
    REPO / ".claude/worktrees/t/task-a-subtask-1-00000004": "A",
    REPO / ".claude/worktrees/t/task-b-subtask-1-00000006": "B",
    REPO / ".claude/worktrees/t/task-c-subtask-1-00000008": "C",
    INTEGRATE_WORKTREE: "integrate",
}
"""Each worktree a run of `STUCK_M` cuts, with the story whose lane runs in it, or `integrate`."""


def a_stuck_story_run() -> Wired:
    """The run of `STUCK_M`, settled and started as `started` does, ended `escalated` at the first `implement`, story
    `A`'s, which garbled its result while every later launch passed; the agent's plays are then cleared, so every
    launch after it passes."""
    w = wired(
        cards=STUCK_CARDS, repository=a_repository(profile=VERIFIED_PROFILE),
        plays={"implement": [Garbles("not json"), Passes()]}, directories=[str(path) for path in STUCK_LANES],
        uuids=SPREAD_UUIDS,
    )
    settled = w.runs.settle(SettleRun(REPO, milestone=STUCK_M, branch_prefix=PREFIX, base_branch="main", isolation="none"))
    assert isinstance(settled, RunSettled), settled
    result = w.runs.run(StartRun(
        RunMilestone(STUCK_M, PREFIX), settled.root, settled.base_branch, commands=settled.settings.verify,
        launcher=settled.launcher,
    ))
    assert isinstance(result, RunReported), result
    assert (result.report["run_id"], result.report.get("story"), result.report.get("failed_phase")) == (
        STUCK_RUN, STUCK_A, "implement",
    ), result.report
    w.agent.plays = {}
    return w


def test_a_resume_finishes_the_stuck_story_and_its_dependents():
    w = a_stuck_story_run()
    before = len(w.agent.launches)

    answer = w.runs.resume(ResumeRun(STUCK_RUN, REPO))

    run = w.run(STUCK_RUN)
    report = answer.data if isinstance(answer, RunResumed) else {}
    statuses = w.statuses()
    lanes = [(STUCK_LANES.get(launch.cwd, str(launch.cwd)), launch.phase) for launch in w.agent.launches[before:]]
    assert (
        type(answer), report.get("done"), report.get("resumed"), report.get("integrated", {}).get("merged"),
        run and run.status, run and {story.card_id: story.status for story in run.stories},
        {title: statuses[title] for title in ("A", "B", "C")}, [lane for lane in lanes if lane[0] != "integrate"],
    ) == (
        RunResumed, True, True, [STUCK_A, STUCK_B, STUCK_C],
        "done", {STUCK_A: "done", STUCK_B: "done", STUCK_C: "done", "integrate": "done"},
        {"A": "done", "B": "done", "C": "done"}, [("A", "implement"), ("A", "review"), *(("C", phase) for phase in TASK_PHASES)],
    )
```

What each part proves (spec 4.2):
- `RunResumed` with `done` and `resumed` `True`, and `integrated.merged` holding A, B and C: the resume finished and
  Integrate ran (the `integrated` entry is the proof; the `resolve` launches in the integration worktree are filtered
  out, not counted);
- the stored run `done` with every row `done`, the `integrate` row included, and the board showing A, B and C `done`;
- the launches after the resume, integrate filtered out, are exactly A's `implement` and `review` (A resumes from its
  checkpoint, not from `explore`: Review Focus 2), then every phase of `TASK_PHASES` for C; there is no `B` launch
  (Review Focus 1).

Why `uuids=SPREAD_UUIDS` and not the file's default ids: see "Facts the planner checked", item 4. Without it C skips
`spec` and `plan` and the resume escalates at C's `docs_commit`.

The planner applied this exact code (and Task 1's) to the branch and saw both `-k "stuck_story"` runs pass, the two
whole files pass (141 tests), `uv run ruff check` print `All checks passed!` and `uv run xarch check --strict` exit 0,
then restored the files. If `ruff` still reports `E501` on a line, break it after a comma inside the same brackets.

- [ ] **Step 3: Run the test ("see it fail" is recorded, not reverted)**

As in Task 1 Step 4: cards 3.1 and 3.2 are merged on this branch, so this test is expected to pass at once. Do not
revert, reset or rewrite the branch.

Run: `uv run pytest -q tests/modules/runs/application/test_resume.py -k "stuck_story"`
Expected: `1 passed`.

If it fails: when the resume relaunches B or does not run C, the fix goes in the service that holds that path
(`unlit/modules/runs/application/services/milestone_resume_service.py` or `resume_service.py`), with a service-tier
test, and the commit message body says so (spec section 1). If it fails because C skipped `spec` and `plan`, check
that `uuids=SPREAD_UUIDS` is passed to `wired`.

- [ ] **Step 4: Run both touched files once, the architecture meta-tests, ruff and xarch**

Run: `uv run pytest -q -n 4 tests/modules/runs/application/test_run.py tests/modules/runs/application/test_resume.py`
Expected: every test passes.

Run: `uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_no_wall_clock.py`
Expected: every test passes.

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: exit code 0, no violation and no `strict:` finding (in particular no `no-comments` finding).

Do not run the whole suite (see the STEP LIMIT line): the verify step runs it.

- [ ] **Step 5: Commit**

Copy the `Plan-Hash` trailer from the spec-and-plan commit on this branch (the newest commit whose subject starts
with `docs: add spec and plan for 3.3`):

Run: `git log --format='%h %s %(trailers:key=Plan-Hash,valueonly)' -5`

Then commit with that hash in place of `<hash>`:

```bash
git add tests/modules/runs/application/test_run.py tests/modules/runs/application/test_resume.py
git commit -m "test(runs): a stuck story stops alone, the run ends at once and resumes" \
  -m "Plan-Hash: <hash>" \
  -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

If a production fix was needed (Task 1 Step 4 or Task 2 Step 3), add its files to `git add` and add a body paragraph
before the trailers naming the service and the path it closed.

---

## Self-review against the spec

- Spec 0 (step limit): the first line of this plan and the Global Constraints. Task 1 Steps 4-5 and Task 2 Steps 3-4
  run only the commands section 0 names (the `-k "stuck_story"` runs, the two files once, the two architecture
  tests, ruff, xarch).
- Spec 1 (goal 1-4): goal 1 and 2 by Task 1's story rows, board statuses and launch list; goal 3 by Task 1's report,
  run status and "no launch after B's `review`, no integrate launch"; goal 4 by Task 2. Test-only; the fix path is
  in Task 1 Step 4 and Task 2 Step 3.
- Spec 2 (inherited constraints): Global Constraints; commit message and trailers in Task 2 Step 5; no file created;
  no `Fake*`; no map row changes; `test_resume.py` additions at the end only, imports extended.
- Spec 3 (the board): A, B, C seeded in that order, C blocked by A, one subtask each, `RunMilestone` with the default
  `max_concurrent=1`. The plays are one `Garbles` then `Passes` (fact 1: a garble escalates on the first attempt).
  Launches are mapped by `cwd` (fact 2). `boarded` gets the `directories` keyword with default `WORKTREES`, so no
  existing test changes what it sees (Task 1 Step 5 checks the whole file).
- Spec 4.1: every bullet is an element of Task 1's one assertion (see the list after its code).
- Spec 4.2: every bullet is an element of Task 2's one assertion; integrate launches filtered out, `integrated`
  entry as the proof.
- Spec 4.3 and 6: nothing added for them. The planner found one out-of-scope behavior (fact 4: colliding short ids
  make a stacked dependent take its blocker's validated plan). It is reported in the plan result's note, not fixed
  here.
- Spec 5: both names contain `stuck_story`; the "see it fail" reasoning is recorded in Task 1 Step 4 and Task 2
  Step 3, with no revert.
- Placeholders: none; `<hash>` is read from `git log` in Task 2 Step 5.
- Names: `STORY_A`, `STORY_A_FIRST`, `STORY_B`, `STORY_C`, `STUCK_LANES`, `STUCK`, `UP_TO_IMPLEMENT`,
  `GARBLED_IMPLEMENT`, `a_stuck_story`, `lanes_of` are used only in `test_run.py`; `STUCK_CARDS`, `STUCK_M`,
  `STUCK_A`, `STUCK_B`, `STUCK_C`, `STUCK_RUN`, `STUCK_LANES`, `a_stuck_story_run` only in `test_resume.py`. Before
  adding, the implementer can check that none clashes with a name task 2.2 adds to `test_resume.py`:
  `grep -n "^STUCK\|a_stuck_story" tests/modules/runs/application/test_resume.py` prints nothing before Step 2.
<!-- task-pipeline: validated -->
