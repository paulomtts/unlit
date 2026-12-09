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

---

# 07.3.2 runs: a run's digests are its own workflow's — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every digest a run compares (the lanes' `task` digest, a milestone resume's checkpoint digests, a task resume's `task` digest) is the digest of the run's own `task(max_fixes, task_edits)`, asked of one two-argument seam, and recorded edits that no longer resolve refuse the resume as `CheckpointMismatchError`.

**Architecture:** `MilestoneEngineService` and `TaskResumeService` each take `workflow_digests: Callable[[int | None, Mapping[str, object] | None], Mapping[str, str]]` as their last argument (in place of `digests` / `task_digest`). Each asks it with `(check_cap(run.config), run.config.task_edits)` through a private module function that turns `InvalidWorkflowError` into `CheckpointMismatchError`. `bootstrap/app.py` hands both services `steps.workflow_digests` (built by 07.3.1) and drops its two closures.

**Tech Stack:** Python 3.12+, pytest, pydantic models, `uv`, `ruff` (line length 140), `xarch`.

**Spec:** `docs/superpowers/specs/07-3-2-runs-a-run-s-4fe45b0d.md` (prepended above this plan).

## Global Constraints

- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green after every task.
- No `#` comments in `unlit/` or `tests/` (tool directives stay); docstrings state the contract only.
- `tests/scenario/` is frozen; `/home/mtts/Code/agent-manager-pin` is read, never edited.
- No declaration, no difference: digests `task` `1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62`, `integrate` `cb44e780882478f93ccecd837b5ca48ade65f08ddc734202594196267036c4d1` unchanged; no file under `unlit/modules/workflow/adapters/bundles/` changes.
- Nothing new in `unlit/bootstrap/`; only the `_runs` lines named in spec 3.3 change.
- `export TMPDIR=/home/mtts/.cache/ur-tmp` before a test run; never `unlit run`/`unlit resume` against the real board.
- Commit message of the card: `runs: a run's digests are its own workflow's`; it states that 06 landed `digests` and `task_digest` (the names the card assumed as "whatever digest seam 06 landed") and that both are replaced.
- Every existing test other than the two named in spec 4.3 stays green untouched; any other red test means something is wrong: stop and say so.

## Review Focus

1. **A fresh run whose edits the workflow refuses reaches `run()`** (07.3.1's `settle` should have refused it, but a direct caller of the engine need not go through `settle`): the engine must raise `CheckpointMismatchError` naming `unlit run --story`/`--milestone`, drive no lane, write no final run row, post no run-end comment, and release the hold. Pinned by `test_a_fresh_run_whose_edits_no_longer_resolve_drives_nothing` (Task 1).
2. **A run row with edits but no checker** (`cap = None`, `task_edits` set): the seam must be asked `(None, edits)`, not `(None, None)`, so the edited digest is used even without a checker. Pinned by the `no-checker` case of `test_a_task_resume_judges_by_the_runs_own_workflow` (Task 2).
3. **A checkpoint saved before the profile gained a declaration** (digest of `(cap, None)`) on a run that now records edits: refused as a digest change, not continued. Pinned by the `under-the-unedited-digest` cases of Tasks 1 and 2.
4. **The refusal text must be the exact sentence with the run id quoted (`'…'`) and the problems joined by `; `, a `""` key printing the message alone**, chained so `--debug` traces show the workflow's own refusal. Pinned by the exact-text asserts of the refusal tests (Tasks 1 and 2).
5. **A task resume refused for edits must leave the outbox untouched and build no driver** (the leftover comment stays `pending`). Pinned by the outbox and `driven_from` asserts of Task 2's refusal test.

---

## File Structure

- Modify `tests/modules/runs/application/services/story_rig.py`: the rig's digest seam becomes two-argument (`digests_by_run`, `RUN_DIGESTS`, `edited_task_digest`, `refusing_edits`, `AskedDigests`, `EDITS`, `PROBLEMS`, `NO_LONGER_RESOLVES`, `WorkflowDigests`); `Rig.workflow_digests` field feeds both `engine()` and `task_resumes()`.
- Modify `unlit/modules/runs/application/services/milestone_engine_service.py`: argument `workflow_digests`, `_run_digests` helper, docstrings.
- Modify `unlit/modules/runs/application/services/task_resume_service.py`: argument `workflow_digests`, `_run_digests` helper, docstrings.
- Modify `unlit/bootstrap/app.py` (`_runs`): delete closures `digests` and `task_digest`; pass `steps.workflow_digests`.
- Modify `tests/modules/runs/application/services/test_milestone_engine_service.py`: two turned tests, four new tests.
- Modify `tests/modules/runs/application/services/test_task_resume_service.py`: two new tests.

---

### Task 1: The milestone engine asks the run's own workflow

**Files:**
- Modify: `tests/modules/runs/application/services/story_rig.py:1-2,61,115-131,133-194`
- Modify: `tests/modules/runs/application/services/test_milestone_engine_service.py:15-42,55-66,460-468,862-871` and append new tests at the end
- Modify: `unlit/modules/runs/application/services/milestone_engine_service.py:1-248`
- Modify: `unlit/bootstrap/app.py:704-707` (the `MilestoneEngineService(` call)

**Interfaces:**
- Consumes (built by 07.3.1): `InvalidWorkflowError(problems: Sequence[tuple[str, str]])` in `unlit/modules/runs/domain/errors.py` (`.problems`; `str` is each pair as `key: message`, or `message` alone for key `""`, joined by `"; "`); `WorkflowControllerSteps.workflow_digests(max_fixes: int | None, task_edits: Mapping[str, object] | None) -> Mapping[str, str]`; `RunConfig.task_edits: dict[str, Any] | None`.
- Produces (used by Task 2), all in `tests/modules/runs/application/services/story_rig.py`:
  - `WorkflowDigests = Callable[[int | None, Mapping[str, object] | None], Mapping[str, str]]`
  - `EDITS: dict[str, object] = {"remove": ["validate_plan"]}`
  - `PROBLEMS = (("add[0].step", "names no step"), ("", "phase 'x': bad"))`
  - `NO_LONGER_RESOLVES = "add[0].step: names no step; phase 'x': bad"`
  - `checked_task_digest(cap: int) -> str` (unchanged)
  - `edited_task_digest(cap: int | None, edits: Mapping[str, object]) -> str`
  - `digests_by_run(digests: Mapping[str, str]) -> WorkflowDigests`
  - `RUN_DIGESTS: WorkflowDigests = digests_by_run(DIGESTS)`
  - `refusing_edits(cap: int | None, edits: Mapping[str, object] | None) -> Mapping[str, str]`
  - `AskedDigests(answer: WorkflowDigests)`, callable `(cap, edits)`, with `.calls: list[tuple[int | None, Mapping[str, object] | None]]`
  - `Rig.workflow_digests: WorkflowDigests = RUN_DIGESTS`; `Rig.engine(workflow_digests: WorkflowDigests | None = None) -> MilestoneEngineService`
  - Production: `MilestoneEngineService.__init__(records, plans, upkeep, resume, comments, posters, supervisors, integrations, clock, workflow_digests)`.

- [ ] **Step 1: Turn the rig's digest seam into the two-argument call**

In `tests/modules/runs/application/services/story_rig.py`:

Add the error import next to the existing `RecordsRefusedError` import (line 61):

```python
from unlit.modules.runs.domain.errors import InvalidWorkflowError, RecordsRefusedError
```

Replace lines 115-130 (`checked_task_digest`, `digests_by_cap`, `task_digest_by_cap`) with the block below. Keep `task_digest_by_cap` for now: `task_resumes()` still uses it until Task 2.

```python
WorkflowDigests = Callable[[int | None, Mapping[str, object] | None], Mapping[str, str]]
EDITS: dict[str, object] = {"remove": ["validate_plan"]}
PROBLEMS = (("add[0].step", "names no step"), ("", "phase 'x': bad"))
NO_LONGER_RESOLVES = "add[0].step: names no step; phase 'x': bad"


def checked_task_digest(cap: int) -> str:
    return f"task-digest-checked-{cap}"


def edited_task_digest(cap: int | None, edits: Mapping[str, object]) -> str:
    return f"task-digest-edited-{cap}-{edits!r}"


def digests_by_run(digests: Mapping[str, str]) -> WorkflowDigests:
    """The digests of a run's workflows by its cap and its task edits: `digests` for a run with neither; with no edits,
    `task` answered by `checked_task_digest(cap)` for a checked run; with edits, `task` answered by
    `edited_task_digest(cap, edits)`."""

    def by_run(cap: int | None, edits: Mapping[str, object] | None) -> Mapping[str, str]:
        if edits is not None:
            return {**digests, "task": edited_task_digest(cap, edits)}
        return dict(digests) if cap is None else {**digests, "task": checked_task_digest(cap)}

    return by_run


RUN_DIGESTS = digests_by_run(DIGESTS)


def refusing_edits(cap: int | None, edits: Mapping[str, object] | None) -> Mapping[str, str]:
    """`RUN_DIGESTS`'s answer for a run with no edits; a run's edits refused with `PROBLEMS`."""
    if edits is not None:
        raise InvalidWorkflowError(PROBLEMS)
    return RUN_DIGESTS(cap, None)


@dataclass
class AskedDigests:
    """A digest seam answering as `answer`, keeping every `(cap, edits)` it is asked in `calls`, in order."""

    answer: WorkflowDigests
    calls: list[tuple[int | None, Mapping[str, object] | None]] = field(default_factory=list)

    def __call__(self, cap: int | None, edits: Mapping[str, object] | None) -> Mapping[str, str]:
        self.calls.append((cap, edits))
        return self.answer(cap, edits)


def task_digest_by_cap(cap: int | None) -> str:
    return TASK_DIGEST if cap is None else checked_task_digest(cap)
```

Add a field at the end of `class Rig` (after `phases: AgentPhases = PHASES`, line 152):

```python
    workflow_digests: WorkflowDigests = RUN_DIGESTS
```

Replace `Rig.engine` (lines 178-194) with:

```python
    def engine(self, workflow_digests: WorkflowDigests | None = None) -> MilestoneEngineService:
        return MilestoneEngineService(
            self.records,
            PlanRecordService(self.records),
            RepositoryUpkeepService(self.steps),
            MilestoneResumeService(self.records),
            CommentOutboxService(self.outbox, self.board, self.clock),
            partial(RunCommentService, CommentOutboxService(self.outbox, self.board, self.clock), self.clock),
            self.supervisors,
            self.integrations,
            self.clock,
            self.workflow_digests if workflow_digests is None else workflow_digests,
        )
```

- [ ] **Step 2: Turn the two construction tests (spec 4.3)**

In `tests/modules/runs/application/services/test_milestone_engine_service.py`, add `digests_by_run` (and, for the next step, `EDITS`, `NO_LONGER_RESOLVES`, `PROBLEMS`, `AskedDigests`, `edited_task_digest`, `refusing_edits`) to the `story_rig` import block (lines 15-42), keeping it sorted as ruff's isort orders it (constants, then classes, then functions):

```python
from tests.modules.runs.application.services.story_rig import (
    A1,
    A1_BRANCH,
    A2,
    A2_BRANCH,
    B1,
    B1_BRANCH,
    CLEAN_MERGE,
    DIGESTS,
    EDITS,
    INTEGRATION,
    INTEGRATION_WORKTREE,
    MILESTONE_RUN_ID,
    NO_LONGER_RESOLVES,
    NOW,
    PROBLEMS,
    ROOT,
    RUN_ID,
    TASK_DIGEST,
    TOKEN,
    A,
    AskedDigests,
    B,
    Rig,
    a_bare_rig,
    a_milestone_rig,
    a_recorded_milestone_run,
    a_rig,
    checked_task_digest,
    digests_by_run,
    edited_task_digest,
    post,
    refusing_edits,
    run_end,
)
```

(If `uv run ruff check --fix` reorders it differently, accept ruff's order.)

Add `InvalidWorkflowError` to the `unlit.modules.runs.domain.errors` import block (lines 55-66), in alphabetical position after `ClaimHeldError`:

```python
from unlit.modules.runs.domain.errors import (
    BoardLockError,
    CardStatusError,
    CheckpointMismatchError,
    ClaimedError,
    ClaimHeldError,
    InvalidWorkflowError,
    LeaseHeldError,
    NotResumableError,
    RunIsLiveError,
    WorkflowStepError,
)
```

Replace `test_construction_refuses_digests_missing_a_workflow` (lines 460-468); only the way of giving the digests changes:

```python
@pytest.mark.parametrize("missing", ["task", "integrate"])
def test_construction_refuses_digests_missing_a_workflow(missing):
    rig = a_rig()
    digests = {name: digest for name, digest in DIGESTS.items() if name != missing}

    with pytest.raises(ValueError, match="no digest given for workflow") as caught:
        rig.engine(digests_by_run(digests))

    assert (str(caught.value), rig.journal, rig.outbox.calls) == (f"no digest given for workflow {missing!r}", [], [])
```

Replace `test_construction_asks_the_digests_of_a_run_with_no_checker` (lines 862-871):

```python
def test_construction_asks_the_digests_of_a_run_with_no_checker():
    rig = a_rig()

    def task_only_when_checked(cap: int | None, edits: Mapping[str, object] | None) -> Mapping[str, str]:
        return {"integrate": DIGESTS["integrate"]} if (cap, edits) == (None, None) else dict(DIGESTS)

    with pytest.raises(ValueError, match="no digest given for workflow") as caught:
        rig.engine(task_only_when_checked)

    assert (str(caught.value), rig.journal, rig.outbox.calls) == ("no digest given for workflow 'task'", [], [])
```

- [ ] **Step 3: Write the new engine tests**

Append to the end of `tests/modules/runs/application/services/test_milestone_engine_service.py`:

```python
CAPPED = CheckConfig(commands=["c"], max_fixes=3)


def an_edited_milestone_run(cap: int | None = 3) -> Run:
    run = a_capped_milestone_run(cap)
    return run.model_copy(update={"config": run.config.model_copy(update={"task_edits": dict(EDITS)})})


@pytest.mark.parametrize("digest, continued", [
    pytest.param(edited_task_digest(3, EDITS), True, id="under-its-own-workflow-s-digest"),
    pytest.param(checked_task_digest(3), False, id="under-the-unedited-digest-of-its-cap"),
    pytest.param(TASK_DIGEST, False, id="under-the-digest-of-no-checker-and-no-edits"),
])
def test_the_lanes_get_the_digest_of_the_runs_own_workflow(digest, continued):
    rig = a_rig()
    asked = AskedDigests(rig.workflow_digests)
    rig.workflow_digests = asked
    open_turn = a_checkpoint(A1, 4, "turn", phase="review", digest=digest, run_id=OTHER_RUN)
    rig.records.open_checkpoints[(A1, "task")] = open_turn

    rig.run_engine(rig.preflight(checks=CAPPED, task_edits=EDITS))

    assert [(entry[1], entry[-1]) for entry in rig.driven()] == [(A1, open_turn if continued else None), (A2, None)]
    assert asked.calls == [(None, None), (3, EDITS)]


@pytest.mark.parametrize("digest, continued", [
    pytest.param(edited_task_digest(3, EDITS), True, id="under-its-own-workflow-s-digest"),
    pytest.param(checked_task_digest(3), False, id="under-the-unedited-digest-of-its-cap"),
])
def test_a_resume_reads_its_checkpoints_by_the_runs_own_workflow(digest, continued):
    rig = a_milestone_rig()
    asked = AskedDigests(rig.workflow_digests)
    turn = a_checkpoint(A1, 4, "turn", phase="review", digest=digest, run_id=MILESTONE_RUN_ID)
    rig.records.checkpoints = (turn,)
    pre = rig.resumed_preflight(an_edited_milestone_run())
    engine = rig.engine(asked)
    before = len(rig.journal)

    expected = nullcontext() if continued else pytest.raises(CheckpointMismatchError)
    with expected, engine.recorded(pre) as recorded:
        pass

    if continued:
        assert recorded.checkpoints == {A1: turn}
    else:
        assert (rig.journal[before:], rig.outbox.calls, rig.built) == ([], [], [])
    assert asked.calls == [(None, None), (3, EDITS)]


def test_recorded_edits_that_no_longer_resolve_refuse_the_resume():
    rig = a_milestone_rig()
    rig.records.checkpoints = (TURN_A1,)
    pre = rig.resumed_preflight(an_edited_milestone_run(None))
    engine = rig.engine(refusing_edits)
    before = len(rig.journal)

    with pytest.raises(CheckpointMismatchError) as caught, engine.recorded(pre):
        pass

    assert str(caught.value) == (
        f"the workflow run {MILESTONE_RUN_ID!r} recorded no longer resolves ({NO_LONGER_RESOLVES}); start new work"
        " with unlit run --milestone"
    )
    assert (type(caught.value.__cause__), caught.value.__cause__.problems) == (InvalidWorkflowError, PROBLEMS)
    assert (rig.journal[before:], rig.outbox.calls, rig.built, rig.driven()) == ([], [], [], [])


def test_a_fresh_run_whose_edits_no_longer_resolve_drives_nothing():
    rig = a_rig()
    rig.workflow_digests = refusing_edits

    with pytest.raises(CheckpointMismatchError) as caught:
        rig.run_engine(rig.preflight(task_edits=EDITS))

    assert str(caught.value) == (
        f"the workflow run {RUN_ID!r} recorded no longer resolves ({NO_LONGER_RESOLVES}); start new work"
        " with unlit run --story"
    )
    assert type(caught.value.__cause__) is InvalidWorkflowError
    assert (rig.driven(), [run.status for run in rig.runs()], rig.posts(), rig.journal[-1]) == (
        [], ["started"], [], ("release", TOKEN),
    )
```

Notes for the engineer:
- `nullcontext`, `CheckConfig`, `Run`, `a_checkpoint`, `OTHER_RUN`, `TURN_A1`, `a_capped_milestone_run` already exist in this test module (imports at lines 4, 43, 67; constants at lines 70 and 164; helper at line 220). Define `CAPPED` and `an_edited_milestone_run` only if no name collides (`grep -n "^CAPPED\|def an_edited_milestone_run" tests/modules/runs/application/services/test_milestone_engine_service.py` must print nothing first).
- In the third test the run has no checker (`cap=None`) on purpose: construction's `(None, None)` is answered and only the run's `(None, EDITS)` is refused, so the refusal comes from `recorded`, not construction.

- [ ] **Step 4: Run the new and turned tests to verify they fail**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 600 uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py
```
Expected: FAIL. The engine still calls `digests(None)` with one argument, so every engine test fails with `TypeError: ... missing 1 required positional argument: 'edits'` (the rig's two-argument seam). That is the red of this task.

- [ ] **Step 5: Implement the engine's seam and refusal**

In `unlit/modules/runs/application/services/milestone_engine_service.py`:

Change the errors import (line 33) to:

```python
from unlit.modules.runs.domain.errors import (
    CheckpointMismatchError,
    ClaimedError,
    ClaimHeldError,
    InvalidWorkflowError,
    LeaseHeldError,
    RunIsLiveError,
)
```

Replace the class docstring (lines 56-61) with:

```python
    """Stages 2 and 3 of a milestone run: the recorded stage under the run's lease, then the engine that drives the
    run's lanes and, at the clean end of a milestone run, its Integrate, to the run's report. Writes through
    `RunRecords` and the services it is given, with time from `Clock`; `posters` builds each run's comment poster.
    `workflow_digests` answers, for a cap (`None` for a run with no checker) and a run's task edits (`None` for a run
    with no declaration), each workflow's digest by name, and raises `InvalidWorkflowError` for edits the workflow
    refuses. Construction asks it once, with `(None, None)`, and that answer must name `task` and `integrate`: the
    first missing raises `ValueError` naming it. Construction does nothing else."""
```

Replace `__init__`'s last parameter and its first lines (lines 74-79) and the last assignment (line 89):

```python
        clock: Clock,
        workflow_digests: Callable[[int | None, Mapping[str, object] | None], Mapping[str, str]],
    ) -> None:
        unchecked = workflow_digests(None, None)
        for workflow in _WORKFLOWS:
            if workflow not in unchecked:
                raise ValueError(f"no digest given for workflow {workflow!r}")
```

```python
        self._workflow_digests = workflow_digests
```

In `recorded`'s docstring, replace the sentence of lines 95-100 (from "On a resume (`pre.resumed` set)" to "with nothing held, refreshed or written.") with:

```
        On a resume (`pre.resumed` set), the checkpoints of every open card of the plan are read first, against
        `workflow_digests` for the cap (`check_cap`) and the task edits of `pre.run_record`: edits the workflow refuses
        raise `CheckpointMismatchError` naming the run, the workflow's problems and the command that starts new work
        (`relaunch_command`), chained from the refusal; a checkpoint saved under another digest of `task`, or of
        `integrate` for a resolver `base-<story>`, raises `CheckpointMismatchError` (the first in card order); each
        with nothing held, refreshed or written.
```

Replace line 118:

```python
            digests = _run_digests(self._workflow_digests, pre.run_record)
```

In `run`'s docstring, replace "the `task` digest for the cap of\n        `pre.run_record` (`check_cap`), and the slots `slots` when\n        given." with:

```
        the `task` digest for the cap (`check_cap`) and the task
        edits of `pre.run_record`, and the slots `slots` when given; edits the workflow refuses raise
        `CheckpointMismatchError` as in `recorded`, before any lane is driven.
```

Replace line 194:

```python
        task_digest = _run_digests(self._workflow_digests, pre.run_record)[CARD_WORKFLOW]
```

Add this module function right after the class (before `def _comment_cancels`):

```python
def _run_digests(
    workflow_digests: Callable[[int | None, Mapping[str, object] | None], Mapping[str, str]], run: Run,
) -> Mapping[str, str]:
    try:
        return workflow_digests(check_cap(run.config), run.config.task_edits)
    except InvalidWorkflowError as error:
        raise CheckpointMismatchError(
            f"the workflow run {run.id!r} recorded no longer resolves ({error}); start new work with"
            f" {relaunch_command(run)}"
        ) from error
```

(`relaunch_command`, `check_cap`, `Run`, `Callable`, `Mapping` are already imported in this module.)

- [ ] **Step 6: Hand the engine the steps adapter's seam in bootstrap**

In `unlit/bootstrap/app.py`, `_runs`, change the engine construction (lines 704-707) to:

```python
    engine = MilestoneEngineService(
        records, PlanRecordService(records), upkeep, milestone_resume, comments, posters, supervisors, integrations,
        clock, steps.workflow_digests,
    )
```

Leave the closures `digests` and `task_digest` for now: `task_digest` still uses `digests` and still feeds `TaskResumeService` (Task 2 deletes both).

- [ ] **Step 7: Run the engine tests to verify they pass**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 600 uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py
```
Expected: PASS (all, including the four new tests and the two turned ones).

- [ ] **Step 8: Run all three gates**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 1800 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all green. If any test other than the two turned in Step 2 went red, stop and say so (spec 4.3).

- [ ] **Step 9: Commit**

```bash
git add tests/modules/runs/application/services/story_rig.py \
  tests/modules/runs/application/services/test_milestone_engine_service.py \
  unlit/modules/runs/application/services/milestone_engine_service.py \
  unlit/bootstrap/app.py
git commit -m "runs: the milestone engine reads a run's digests from its own workflow

Phase 06 landed the engine's seam as digests(cap); it is replaced by
workflow_digests(cap, task_edits), asked with the run row's cap and
task edits. Recorded edits that no longer resolve refuse the resume as
CheckpointMismatchError, chained from InvalidWorkflowError."
```

---

### Task 2: The task resume asks the run's own workflow; bootstrap drops its closures

**Files:**
- Modify: `tests/modules/runs/application/services/story_rig.py` (delete `task_digest_by_cap`; `task_resumes()`)
- Modify: `tests/modules/runs/application/services/test_task_resume_service.py:9-27,33-43` and append new tests at the end
- Modify: `unlit/modules/runs/application/services/task_resume_service.py:1-171`
- Modify: `unlit/bootstrap/app.py:675-679,715` (the two closures and the `TaskResumeService(` call)

**Interfaces:**
- Consumes (from Task 1, in `story_rig.py`): `WorkflowDigests`, `EDITS`, `PROBLEMS`, `NO_LONGER_RESOLVES`, `checked_task_digest`, `edited_task_digest`, `refusing_edits`, `AskedDigests`, `Rig.workflow_digests`.
- Produces: `TaskResumeService.__init__(records, board, drivers, comments, clock, workflow_digests: Callable[[int | None, Mapping[str, object] | None], Mapping[str, str]])`.

- [ ] **Step 1: Write the new task-resume tests**

In `tests/modules/runs/application/services/test_task_resume_service.py`, extend the `story_rig` import block (lines 9-27) to:

```python
from tests.modules.runs.application.services.story_rig import (
    A1,
    A1_BRANCH,
    A2,
    A2_BRANCH,
    EDITS,
    NO_LONGER_RESOLVES,
    NOW,
    PROBLEMS,
    ROOT,
    TASK_DIGEST,
    TASK_RUN_ID,
    TOKEN,
    A,
    AskedDigests,
    Rig,
    a_recorded_task_run,
    a_rig,
    a_task_checkpoint,
    an_in_flight_subtask,
    checked_task_digest,
    edited_task_digest,
    post,
    refusing_edits,
)
```

and the errors import (lines 33-43) to:

```python
from unlit.modules.runs.domain.errors import (
    BoardError,
    BoardLockError,
    CheckpointMismatchError,
    ClaimedError,
    ClaimHeldError,
    InvalidWorkflowError,
    LeaseHeldError,
    NotResumableError,
    RunIsLiveError,
    SubtaskWalkError,
)
```

(Accept `uv run ruff check --fix`'s order if it differs.)

Append at the end of the file:

```python
@pytest.mark.parametrize("cap, check", [
    pytest.param(3, CheckConfig(commands=["c"], max_fixes=3), id="checked"),
    pytest.param(None, None, id="no-checker"),
])
@pytest.mark.parametrize("unedited, continued", [
    pytest.param(False, True, id="under-its-own-workflow-s-digest"),
    pytest.param(True, False, id="under-the-unedited-digest"),
])
def test_a_task_resume_judges_by_the_runs_own_workflow(cap, check, unedited, continued):
    unedited_digest = TASK_DIGEST if cap is None else checked_task_digest(cap)
    checkpoint = a_task_checkpoint(digest=unedited_digest if unedited else edited_task_digest(cap, EDITS))
    rig = a_resume_rig([checkpoint])
    asked = AskedDigests(rig.workflow_digests)
    rig.workflow_digests = asked
    run = a_recorded_task_run(config=RunConfig(check=check, task_edits=dict(EDITS)))

    if continued:
        resume(rig, run)
    else:
        with pytest.raises(CheckpointMismatchError):
            resume(rig, run)

    assert (asked.calls, [entry[8] for entry in rig.driven()]) == ([(cap, EDITS)], [checkpoint] if continued else [])


def test_recorded_edits_that_no_longer_resolve_refuse_the_resume():
    rig = a_resume_rig()
    rig.workflow_digests = refusing_edits
    queue_a_leftover(rig)

    with pytest.raises(CheckpointMismatchError) as caught:
        resume(rig, a_recorded_task_run([an_in_flight_subtask(phases=[PLAN])], config=RunConfig(task_edits=dict(EDITS))))

    assert str(caught.value) == (
        f"the workflow run {TASK_RUN_ID!r} recorded no longer resolves ({NO_LONGER_RESOLVES}); start new work"
        " with unlit run --card"
    )
    assert (type(caught.value.__cause__), caught.value.__cause__.problems) == (InvalidWorkflowError, PROBLEMS)
    assert (rig.journal, rig.posts(), rig.outbox.rows["k1"].state, rig.driven_from) == (
        [("hold", TASK_RUN_ID, (CLAIM,)), ("release", TOKEN)], [], "pending", [],
    )
```

Notes for the engineer:
- `a_resume_rig`, `resume`, `queue_a_leftover`, `PLAN`, `CLAIM`, `CheckConfig`, `RunConfig` already exist in this module (lines 44, 49, 63, 80-93).
- `rig.journal == [hold, release]` proves no attempt, run, story or subtask row was recorded, no comment was flushed and no driver was built (each of those appends to the journal); `rig.outbox.rows["k1"].state == "pending"` proves the leftover was not posted.
- If `a_recorded_task_run([...], config=...)` makes the line longer than 140, split the run into a local `run = ...` line first.

- [ ] **Step 2: Run the new tests to verify they fail**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 600 uv run pytest -q tests/modules/runs/application/services/test_task_resume_service.py -k "judges_by_the_runs_own_workflow or no_longer_resolve"
```
Expected: FAIL. `rig.task_resumes()` still hands `task_digest_by_cap`, so `asked.calls == []` (the judge cases) and no `CheckpointMismatchError` is raised for refused edits (the refusal case: the resume runs on and drives the card).

- [ ] **Step 3: Point the rig's task resumes at the two-argument seam**

In `tests/modules/runs/application/services/story_rig.py`, replace `Rig.task_resumes` with:

```python
    def task_resumes(self) -> TaskResumeService:
        return TaskResumeService(
            self.records, self.board, self.drivers, CommentOutboxService(self.outbox, self.board, self.clock),
            self.clock, self.workflow_digests,
        )
```

and delete the function `task_digest_by_cap` (it has no other user: `grep -rn task_digest_by_cap tests unlit` must print nothing afterwards).

- [ ] **Step 4: Run the task-resume tests to verify the new ones still fail**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 600 uv run pytest -q tests/modules/runs/application/services/test_task_resume_service.py
```
Expected: FAIL with `TypeError: ... missing 1 required positional argument: 'edits'` in every resume test (the service still calls `self._task_digest(cap)` with one argument).

- [ ] **Step 5: Implement the task resume's seam and refusal**

In `unlit/modules/runs/application/services/task_resume_service.py`:

Change line 1 to:

```python
from collections.abc import Callable, Mapping, Sequence
```

Change line 16 to:

```python
from unlit.modules.runs.application.logic.relaunch_command import no_suite_advice, relaunch_command
```

Change the errors import (lines 25-31) to:

```python
from unlit.modules.runs.domain.errors import (
    CheckpointMismatchError,
    ClaimedError,
    ClaimHeldError,
    InvalidWorkflowError,
    LeaseHeldError,
    NotResumableError,
    RunIsLiveError,
)
```

Add after line 32 (`from unlit.modules.runs.domain.models import Run`):

```python
from unlit.modules.runs.domain.resume import CARD_WORKFLOW
```

Replace the class docstring (lines 36-38) with:

```python
    """The resume of a `task` run: its one in-flight or escalated subtask continued from its checkpoint, under the
    run's own lease. `workflow_digests` answers, for a cap (`None` for a run with no checker) and a run's task edits
    (`None` for a run with no declaration), each workflow's digest by name, and raises `InvalidWorkflowError` for
    edits the workflow refuses. Construction does nothing."""
```

Replace the last parameter and assignment of `__init__` (lines 47 and 54):

```python
        workflow_digests: Callable[[int | None, Mapping[str, object] | None], Mapping[str, str]],
```

```python
        self._workflow_digests = workflow_digests
```

In `resume`'s docstring replace "Then the\n        card's checkpoint is judged (`checkpoint_resume_phase`) against the `task` digest for the cap of `run`\n        (`check_cap`): its refusal propagates with nothing written." with:

```
        Then the
        card's checkpoint is judged (`checkpoint_resume_phase`) against the `task` digest of `workflow_digests` for the
        cap (`check_cap`) and the task edits of `run`: edits the workflow refuses raise `CheckpointMismatchError`
        naming the run, the workflow's problems and `unlit run --card`, chained from the refusal; that refusal and
        the judgement's propagate with nothing written.
```

Replace lines 118-119:

```python
            task_digest = _run_digests(self._workflow_digests, run)[CARD_WORKFLOW]
            checkpoint_resume_phase(checkpoint, card_id=subtask.card_id, run_id=run.id, task_digest=task_digest)
```

Append at the end of the module (after the class):

```python
def _run_digests(
    workflow_digests: Callable[[int | None, Mapping[str, object] | None], Mapping[str, str]], run: Run,
) -> Mapping[str, str]:
    try:
        return workflow_digests(check_cap(run.config), run.config.task_edits)
    except InvalidWorkflowError as error:
        raise CheckpointMismatchError(
            f"the workflow run {run.id!r} recorded no longer resolves ({error}); start new work with"
            f" {relaunch_command(run)}"
        ) from error
```

- [ ] **Step 6: Drop bootstrap's closures**

In `unlit/bootstrap/app.py`, `_runs`, delete these lines (675-679 plus the blank line after):

```python
    def digests(cap: int | None) -> dict[str, str]:
        return {each.name: each.digest for each in workflow.describe_workflows(DescribeWorkflows(cap)).workflows}

    def task_digest(cap: int | None) -> str:
        return digests(cap)["task"]

```

and change the task resumes line (715) to:

```python
    task_resumes = TaskResumeService(records, board_port, drivers, comments, clock, steps.workflow_digests)
```

Keep the `DescribeWorkflows` import: `described` (line 669) still uses it. Check: `grep -n "DescribeWorkflows" unlit/bootstrap/app.py` prints the import and the `described` line.

- [ ] **Step 7: Run the task-resume tests to verify they pass**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 600 uv run pytest -q tests/modules/runs/application/services/test_task_resume_service.py
```
Expected: PASS, including every existing digest-refusal text test (`test_a_refused_checkpoint_writes_nothing_under_the_released_hold`, `test_a_checked_card_run_refuses_a_checkpoint_saved_with_no_checker`) untouched.

- [ ] **Step 8: Run all three gates**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 1800 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all green. If `xarch check --strict` reports the two `_run_digests` functions (a duplicate or a weak finding), follow its `fix:` line; do not move the function into a folder no part covers and do not loosen the profile. If any test went red that this card did not name, stop and say so.

- [ ] **Step 9: Commit**

```bash
git add tests/modules/runs/application/services/story_rig.py \
  tests/modules/runs/application/services/test_task_resume_service.py \
  unlit/modules/runs/application/services/task_resume_service.py \
  unlit/bootstrap/app.py
git commit -m "runs: a run's digests are its own workflow's

Phase 06 landed the digest seams as digests(cap) on the milestone engine
and task_digest(cap) on the task resume (the names the card assumed as
\"whatever digest seam 06 landed\"); both are replaced by
workflow_digests(cap, task_edits), the steps adapter's method, asked
with the run row's cap and task edits. Recorded edits that no longer
resolve refuse a task resume as CheckpointMismatchError naming
unlit run --card. bootstrap drops its two closures."
```

---

## Self-review against the spec

- 3.1.1 argument replaced, order kept: Task 1 Step 5. 3.1.2 construction asks `(None, None)` once: Task 1 Step 5; pinned by the turned construction tests and `asked.calls[0] == (None, None)`. 3.1.3 resume asks `(cap, edits)`: Task 1 Step 5, `test_a_resume_reads_its_checkpoints_by_the_runs_own_workflow`. 3.1.4 lanes' digest: `test_the_lanes_get_the_digest_of_the_runs_own_workflow`. 3.1.5 refusal text, chaining, nothing held (point 3) and nothing driven (point 4): `test_recorded_edits_that_no_longer_resolve_refuse_the_resume`, `test_a_fresh_run_whose_edits_no_longer_resolve_drives_nothing`. 3.1.6 `task_edits = None` asks `(cap, None)`: every existing engine test runs through `digests_by_run`, whose `(cap, None)` answers are today's.
- 3.2.1-3.2.3: Task 2 Steps 1 and 5; the refusal text names `unlit run --card` via `relaunch_command`. 3.2.4 / 3.1 docstrings: Task 1 Step 5, Task 2 Step 5.
- 3.3 bootstrap: Task 1 Step 6 (engine), Task 2 Step 6 (closures deleted, task resume). `described`/`phases`/`DescribeWorkflows` stay.
- 3.4 unchanged texts: no existing refusal text is edited; `MilestoneResumeService`, `SuperviseService`, `LaneService` untouched.
- 4.1, 4.2 tests: all five named tests are present (the engine ones parametrized to prove the "distinct from `(3, None)` and `(None, None)`" claim). 4.3: only the two named tests turn; `story_rig.py` seams answer `(cap, None)` as before.
- Commit message: Task 2's commit carries the card's message and the 06 sentence; Task 1's is an intermediate commit.
- Placeholder scan: none. Type consistency: `WorkflowDigests`, `AskedDigests`, `refusing_edits`, `edited_task_digest`, `_run_digests`, `workflow_digests` named identically across tasks.
<!-- task-pipeline: validated -->
