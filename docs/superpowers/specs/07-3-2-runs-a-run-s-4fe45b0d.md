# 07.3.2 runs: a run's digests are its own workflow's

Card `4fe45b0d`, story S3 of M07. Plan: Task 9 of `m07-spec:docs/superpowers/plans/2026-12-08-phase-07-workflow-in-profile.md`
(lines 630-706), the engine and the task resume only; card 07.3.1 built the port method, the error, the fake, the
adapter and `settle`'s use of it. The revised plan (`docs/repository-roles-spec:docs/superpowers/plans/2026-12-08-phase-07-revised.md`,
lines 525-528) says this card stands.

## 1. What this card makes true

Every digest a run compares is its own workflow's (first design, section 8 point 3, lines 302-304): the `task` digest
the milestone engine hands the lanes, the digests a milestone resume judges its checkpoints by, and the `task` digest
a task resume judges its checkpoint by are the digests of the run's `task(max_fixes, task_edits)`, read from the run
row, never from the profile. They come from one method, `WorkflowSteps.workflow_digests(max_fixes, task_edits)`
(first design 9.2, lines 342-352; built by 07.3.1). A run whose recorded edits no longer resolve is refused on resume
as `CheckpointMismatchError`, not with a traceback (first design 6.2, `unlit resume` row, line 247; plan Review
Focus 3).

## 2. The landed shape (the code wins)

Phase 06 landed these seams (first design section 12 row g, line 427, assumed the same shape; it holds):

- `MilestoneEngineService.__init__(…, clock, digests: Callable[[int | None], Mapping[str, str]])`,
  `unlit/modules/runs/application/services/milestone_engine_service.py:63-89`. It asks `digests(None)` at
  construction (`:76`), in `recorded` on a resume (`:118`) and in `run` for the lanes' `task` digest (`:194`), each
  time with `check_cap(pre.run_record.config)`.
- `TaskResumeService.__init__(…, clock, task_digest: Callable[[int | None], str])`,
  `unlit/modules/runs/application/services/task_resume_service.py:40-54`, asked under the hold at `:118` with
  `check_cap(run.config)`.
- `unlit/bootstrap/app.py` `_runs`: the closures `digests` (`:675-676`) and `task_digest` (`:678-679`), passed at
  `:706` and `:715`; `steps = WorkflowControllerSteps(workflow)` at `:665`.

Built by 07.3.1 and used as is: `WorkflowSteps.workflow_digests`
(`unlit/modules/runs/application/ports/workflow_steps.py:97`), `WorkflowControllerSteps.workflow_digests`,
`InvalidWorkflowError` (`unlit/modules/runs/domain/errors.py:155`; `.problems`, and its `str` is the problems joined
by `"; "`), `FakeWorkflowSteps.workflow_digests` (`tests/fakes/fake_workflow_steps.py:104`), `RunConfig.task_edits`
(`unlit/modules/runs/domain/models.py:178`).

## 3. Observable behavior

The type both services take:

```python
WorkflowDigests = Callable[[int | None, Mapping[str, object] | None], Mapping[str, str]]
```

written inline in each signature (no new module, no alias required).

### 3.1 `MilestoneEngineService`

1. The last constructor argument is `workflow_digests: Callable[[int | None, Mapping[str, object] | None], Mapping[str, str]]`
   in place of `digests`. Positional order of the arguments is unchanged.
2. **Construction** asks `workflow_digests(None, None)` exactly once and nothing else. Its answer must name `task` and
   `integrate`; the first missing raises `ValueError(f"no digest given for workflow {workflow!r}")`, as today.
3. **`recorded`, on a resume** asks `workflow_digests(check_cap(pre.run_record.config), pre.run_record.config.task_edits)`
   and judges every open card's checkpoint against that answer, exactly as today's resume does with the cap's answer.
   On a fresh run it asks nothing, as today.
4. **`run`** hands the lanes `workflow_digests(check_cap(pre.run_record.config), pre.run_record.config.task_edits)["task"]`
   as `task_digest`.
5. **The refusal.** When a call of point 3 or 4 raises `InvalidWorkflowError` (`error`), the engine raises
   `CheckpointMismatchError(f"the workflow run {run_id!r} recorded no longer resolves ({error}); start new work with {relaunch}")`,
   chained from `error` (`raise … from error`), where `run_id` is `pre.run_record.id` and `relaunch` is
   `relaunch_command(pre.run_record)`: the text the engine already hands `resume_checkpoints` for its digest refusal
   (`unlit run --milestone`, or `unlit run --story` for a story run).
   - From point 3: raised before the hold, so nothing is held, refreshed, recorded or supervised, no comment is
     queued, and no checkpoint is read (the same "nothing held, refreshed or written" the docstring at `:93-100`
     promises for a digest mismatch).
   - From point 4: raised before `supervise` is called (no lane is driven, no comment is flushed after it). It is
     practically unreachable, since a fresh run's flow was refused by `settle` (07.3.1) and a resume's by point 3;
     the translation is there so the answer is the same whichever call meets the error.
6. A run row with `task_edits = None` asks `(cap, None)`: with no declaration, every digest and every refusal text is
   today's ("no declaration, no difference", revised design section 11, lines 372-377).

### 3.2 `TaskResumeService`

1. The last constructor argument is `workflow_digests` of the same type, in place of `task_digest`.
2. Under the hold, at the place `task_digest` is asked today (after the checkpoint is selected, before
   `checkpoint_resume_phase`), it asks `workflow_digests(check_cap(run.config), run.config.task_edits)` and judges the
   checkpoint against the answer's `"task"` (`CARD_WORKFLOW`). Nothing else of the resume order changes.
3. **The refusal.** An `InvalidWorkflowError` (`error`) from that call raises
   `CheckpointMismatchError(f"the workflow run {run.id!r} recorded no longer resolves ({error}); start new work with {relaunch}")`,
   chained from `error`, with `relaunch = relaunch_command(run)`, which is `unlit run --card` for a `task` run, the
   command `checkpoint_resume_phase`'s digest refusal points at. It propagates like today's digest refusal: nothing is
   written (no comment flushed, no attempt, run, story or subtask row recorded), no driver is built, and the hold is
   released.
4. The docstrings of both services state the new argument and the refusal (contract only).

### 3.3 `unlit/bootstrap/app.py`, `_runs`

- The closures `digests` and `task_digest` are deleted.
- `MilestoneEngineService(…, clock, steps.workflow_digests)` and `TaskResumeService(…, clock, steps.workflow_digests)`.
- `described`, `phases`, the `AgentPhases` built from `DescribeWorkflows()`, and every other line stay. The import of
  `DescribeWorkflows` stays while `described` uses it. `app.py` ends shorter than before (first design 9.3,
  lines 366-373). Nothing new is created in `bootstrap/`.

### 3.4 What does not change

- The text of every existing refusal: `ValueError` of construction, the milestone digest refusal
  (`refuse_changed_workflow`), `checkpoint_resume_phase`'s refusals.
- The order of a resume's refusals; when the hold is taken; what is written on any path.
- `MilestoneResumeService`, `SuperviseService`, `LaneService` (they take a digest mapping or a `task_digest` string,
  not the seam).
- The envelope, the exit codes, events, the stored run row, `tests/scenario/`.

## 4. Tests

All are integration-tier service tests in `tests/modules/runs/application/services/`, driven through the rigs of
`story_rig.py` and the fakes in `tests/fakes/` (AGENTS.md: a service is tested through the fakes). No unit test is
needed: no pure rule is added. No acceptance test is added: the existing acceptance runs through `bootstrap/`
construct both services with `steps.workflow_digests` and compare checkpoints against the real digests, and 07.3.1's
composition tests prove the adapter answers the two bundled digests.

Tests first: each new test is written and run red before the code; a refusal test fails because no
`CheckpointMismatchError` is raised (the `InvalidWorkflowError` escapes, or the callable is still one-argument).

### 4.1 New, `test_milestone_engine_service.py`

| Test | Proves |
|---|---|
| `test_the_lanes_get_the_digest_of_the_runs_own_workflow` | a milestone run whose row has `task_edits = {"remove": ["validate_plan"]}` (and a cap, e.g. `3`) hands `supervise` the `task` digest the callable answers for `(3, {"remove": ["validate_plan"]})`, a value distinct from the answer for `(3, None)` and `(None, None)`; the callable's calls, in order, are `(None, None)` (construction) then `(3, {"remove": ["validate_plan"]})` |
| `test_a_resume_reads_its_checkpoints_by_the_runs_own_workflow` | a resumed run with edits: a checkpoint saved under the digest answered for `(cap, edits)` is continued; one saved under the `(cap, None)` digest is `CheckpointMismatchError` before the hold |
| `test_recorded_edits_that_no_longer_resolve_refuse_the_resume` | the callable answers `(None, None)` with `DIGESTS` and raises `InvalidWorkflowError([("add[0].step", "names no step"), ("", "phase 'x': bad")])` for the run's edits; `recorded(pre)` of a resume raises `CheckpointMismatchError` whose text is exactly `the workflow run '<MILESTONE_RUN_ID>' recorded no longer resolves (add[0].step: names no step; phase 'x': bad); start new work with unlit run --milestone`, `__cause__` is the `InvalidWorkflowError`; `rig.journal` gains nothing after the preflight, `rig.outbox.calls == []`, nothing built or supervised (plan Review Focus 3) |

### 4.2 New, `test_task_resume_service.py`

| Test | Proves |
|---|---|
| `test_a_task_resume_judges_by_the_runs_own_workflow` | a task run whose row has a cap and edits: the callable is asked once with `(cap, edits)`; a checkpoint saved under that answer's `"task"` resumes |
| `test_recorded_edits_that_no_longer_resolve_refuse_the_resume` | the callable raises `InvalidWorkflowError` for the run's edits; `resume` raises `CheckpointMismatchError` whose text is exactly `the workflow run '<TASK_RUN_ID>' recorded no longer resolves (<the problems>); start new work with unlit run --card`, chained from the error; no run, story, subtask or attempt row is recorded, no comment is flushed, the driver factory is not called, and the lease is released |

### 4.3 Tests that turn (and only these)

Named by the card and by first design section 10 (lines 386-390):

- `story_rig.py`: `digests_by_cap` and `task_digest_by_cap` (or their replacements) answer the two-argument call,
  with today's answers for every `(cap, None)`; `rig.engine(…)` and `rig.task_resumes()` pass them in the new
  position. The rig may let a test hand its own callable (or a `FakeWorkflowSteps(...).workflow_digests`).
- `test_construction_refuses_digests_missing_a_workflow`: its way of giving the digests (the assertion, the text and
  the empty journal stay).
- `test_construction_asks_the_digests_of_a_run_with_no_checker`: its callable takes `(cap, edits)` and answers the
  `task`-less mapping only for `(None, None)`; its assertion stays.

Every other existing test stays green untouched, in particular every digest-refusal text test
(`test_task_resume_service.py:153-204`, `:482-498`; the `test_a_checkpoint_of_another_cap_…` cases of the engine).
Any other red test means something is wrong: stop and say so.

## 5. Out of scope

- The walker handing `task_edits` to the walk, and `unlit profile check` judging a flow: card 07.3.3.
- `settle`, the port method, the adapter method, `InvalidWorkflowError`, the fake's method: card 07.3.1 (built).
- A flow's name in a relaunch command (`--workflow`), keys following the flow's name: card 07.3.6.
- `MilestoneResumeService`'s signature, `SuperviseService`, `LaneService`.
- Any deviation section in `docs/project/engine-deviations.md` (this card changes no recorded value; M07's deviation
  is written by the docs card 07.3.5).
- Everything of revised design sections 14 and 16.

## 6. Global constraints (copied)

- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green.
- No `#` comments in `unlit/` or `tests/` (tool directives stay); docstrings state the contract only.
- `tests/scenario/` is frozen; `/home/mtts/Code/agent-manager-pin` is read, never edited.
- No declaration, no difference: digests `task` `1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62`,
  `integrate` `cb44e780882478f93ccecd837b5ca48ade65f08ddc734202594196267036c4d1` unchanged; no file under
  `unlit/modules/workflow/adapters/bundles/` changes.
- Nothing new in `unlit/bootstrap/`; only the `_runs` lines named in 3.3 change.
- `export TMPDIR=/home/mtts/.cache/ur-tmp` before a test run; never `unlit run`/`unlit resume` against the real board.
- Commit message: `runs: a run's digests are its own workflow's`; it states that 06 landed `digests` and
  `task_digest` (the names the card assumed as "whatever digest seam 06 landed") and that both are replaced.
