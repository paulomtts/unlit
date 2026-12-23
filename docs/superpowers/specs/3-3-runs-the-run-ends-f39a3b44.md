# 3.3 runs: the run ends when nothing can start, and a resume picks the stuck story up: design

Card `f39a3b44` (milestone M08 run ergonomics, story 3 "A stuck story stops alone"). Blocked by card `f43633e9`
(3.2, on this branch as `d233fbba` and `d79176f3`: an escalating lane leaves the run's stop alone), which itself
follows card `48b536b0` (3.1, on this branch as `c2dde878`: the graph withholds only the dependents of a failed
node). Parent spec: `docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md`, called **RCD** below;
parent plan: `docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`, called **RCP** below. Neither file is in
this checkout's tree: read them with `git show docs/m08-recut-spec:<path>`.

## 0. Step limit (read first)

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

## 1. Goal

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

## 2. Inherited constraints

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

## 3. The board both tests use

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

## 4. Observable behavior

### 4.1 The run (`test_run.py`)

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

### 4.2 The resume (`test_resume.py`)

Given that run, escalated (built in the file with `settle` then `run`, as `started` does, but with the board of
section 3 and the plays of section 3), then `w.agent.plays = {}` so every launch passes:

- `w.runs.resume(ResumeRun(RUN_ID, REPO))` returns a `RunResumed` whose report has `done` `True` and `resumed` `True`,
  and an `integrated` entry whose `merged` holds A, B and C's story ids;
- the stored run has `status` `"done"` and every story row `done`; the board shows A, B and C `done`;
- the launches after the resume belong only to A, C and the integration worktree, in that order of first appearance;
  A's first launch is its `implement` (the resume picks A up from its checkpoint, not from `explore`); C's launches
  are every phase of `TASK_PHASES`; no launch belongs to B. Integrate's launches (a `resolve` when the stories' merges
  conflict) are not counted: the proof that Integrate ran is the `integrated` entry, not a launch.

### 4.3 Error paths and what is out of reach

- A free story that itself escalates: covered at the service tier by card 3.2
  (`test_lane_service.py`, `test_supervise_service.py`); not repeated here.
- `unlit pause`, `unlit cancel` and an unexpected exception in a lane still stop the whole run (RCD 6.1, line 139):
  covered by 3.2's kept test `test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message` and by
  the existing pause tests; not this card's.
- A failed merged base as the cause of a stuck story: covered by 3.2 at the service tier; this card proves the
  `implement` path end to end only.

## 5. Tests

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

## 6. Out of scope

- Any production code, unless a test shows a path that keeps the run alive (section 1).
- `tests/scenario/` and the recordings `milestone_parked_continues` and `parallel_relaunch_after_escalation`.
- Two lanes at once (`max_concurrent=2`) racing an escalation against a running sibling: the scripted agent cannot
  target a story by launch count when lanes interleave, and RCD 6.1's "keep running" half is proven at the service
  tier by 3.2 (`test_an_escalation_leaves_the_running_lane_to_finish_and_its_dependent_pending`).
- Task 2.2's changes to `test_resume.py` (resume bounds), the deviations list and the test map (story 12).
- Board runs (`RunBoard`) and story runs (`RunStory`) of the same shape.
