# 06.3.1 runs: a subtask's walk is checked — design spec

Card `7d85767f-7056-42ee-b3fe-b5d347ce7446`, subtask of story S3 (`49f241f5`) of milestone M06, the checker loop.

Parent design: `git show m06-spec:docs/superpowers/specs/2026-12-08-phase-06-checker-loop-design.md` (cited below as
"M06 §n, line L"). Parent plan: `git show m06-spec:docs/superpowers/plans/2026-12-08-phase-06-checker-loop.md`, part
`## 06.3.1` (lines 228-243).

## 1. What this card delivers

A run that has a checker (`RunConfig.check` is not `None`) hands that checker to every `task` walk it makes, and judges
its `task` checkpoints against the digest of the checked `task` for its cap. A run with no checker behaves exactly as
today: the same walk command field for field, the same digests, the same refusals.

Four observable behaviors:

1. **The cap of a run.** `check_cap(config)` answers `None` when `config.check` is `None`, else
   `config.check.max_fixes` (M06 §8.1, line 320-321).
2. **A resume reads checkpoints against its own cap's digests.** A milestone or story run resumed by
   `MilestoneEngineService.recorded`, and a card run resumed by `TaskResumeService.resume`, compare each checkpoint's
   digest with the digest of `task` (and `integrate`) for `check_cap(run.config)`. A checkpoint of a checked run saved
   under the unchecked digest, or of an unchecked run saved under a checked digest, is `CheckpointMismatchError`, with
   the message it has today (M06 §8.1, lines 316-319).
3. **A fresh run continues only its own cap's open checkpoints.** The `task_digest` the engine hands its supervisor (used
   by `LaneService` to continue a card's open checkpoint on a fresh run) is the `task` digest for the run's cap. See
   section 5, deviation A.
4. **The walk carries the checker.** `WorkflowSubtaskWalker.walk_task` passes the run's checker on the `WalkSubtask`:
   `check_commands = tuple(check.commands)`, `max_fixes = check.max_fixes`, `protected = tuple(check.protected)`; with
   no checker it passes the defaults `()`, `2`, `()` (equal to not passing them). `walk_integrate` never passes them
   (M06 §8, line 310-311: "the resolver walks ... are not checked"; §8, line 306).

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| A run with no checker behaves exactly as today: walk command, digests, events, stored row, binding table | card rules; M06 §9, lines 325-328 |
| `digests: Callable[[int \| None], Mapping[str, str]]` to `MilestoneEngineService`, asked with the run row's cap when a resume reads checkpoints, and once with `None` at construction for today's check | M06 §8.1, lines 316-319 |
| `task_digest: Callable[[int \| None], str]` to `TaskResumeService` | M06 §8.1, line 319-320 |
| Cap of a run: `None if config.check is None else config.check.max_fixes` | M06 §8.1, lines 320-321 |
| `--harness-timeout`'s phase names stay those of the unchecked workflows, so its refusals keep their text | M06 §8.1, lines 321-322 |
| `SubtaskWalker.walk_task` hands the run's `check` to the walk; its implementation is the existing `bootstrap/workflow_subtask_walker.py`; no new file or class in `bootstrap/` | M06 §8, lines 305-312 |
| Resolver walks (`integrate`) are not checked | M06 §8, line 302 |
| The constructor arguments of `MilestoneEngineService` and `TaskResumeService` in their tests' helpers are the only existing test code this card turns; no assertion changes | M06 §9, lines 333-335; card |
| A run recorded before this milestone has no `check` and is resumed unchecked | M06 §12, row 16 (line 401) |
| `DescribeWorkflows(max_fixes)`: `None` gives today's answer; a number gives checked `task`, `integrate`, `repair` | M06 §5.5, lines 212-213 |
| `unlit/` names no checker (no `xarch` string); no `#` comments; docstrings state the contract only | card rules; `CLAUDE.md` |

## 3. Where the spec and the code disagree (the code wins)

- **No `CheckSettings`.** M06 §5.5 (line 207) and §8.1 describe `CheckSettings` and `WalkSubtask.checks`. The code
  (`unlit/modules/workflow/contract/commands.py:24-52`) has instead three fields on `WalkSubtask`:
  `check_commands: tuple[str, ...] = ()` (empty means no checker), `max_fixes: int = 2`, `protected: tuple[str, ...] =
  ()`. This card fills those three fields and adds no record. "A walk gets `checks`" below means "a walk's
  `check_commands` is not empty"; "gets `None`" means the three defaults.
- **Sibling card numbers.** The card (the board's cut) names 06.3.2 (the two ports' new methods), 06.3.3 (Integrate),
  06.3.4 and 06.3.5 (acceptance tests); M06 §14 (lines 425-428) shows an older cut of four cards. The card's numbering
  is used here; none of that work belongs to this card either way.

## 4. Behavior in detail

### 4.1 `check_cap`

`unlit/modules/runs/application/logic/check_cap.py` (placement confirmed by `uv run xarch where`: pure rule, unit tier,
tested in `tests/modules/runs/application/logic/test_check_cap.py`).

`check_cap(config: RunConfig) -> int | None`: `None` when `config.check is None`, else `config.check.max_fixes`. No
I/O, no validation of its own (`CheckConfig` already bounds `max_fixes` to 1..5).

### 4.2 `MilestoneEngineService`

- Constructor parameter `digests` becomes `Callable[[int | None], Mapping[str, str]]`.
- Construction calls `digests(None)` once and checks that the answer names `task` and `integrate`; a missing one raises
  `ValueError("no digest given for workflow 'task'")` (or `'integrate'`), text unchanged. Construction does nothing
  else; in particular it does not ask any other cap.
- `recorded(pre)` on a resume passes `digests(check_cap(pre.run_record.config))` to
  `MilestoneResumeService.resume_checkpoints`. `MilestoneResumeService` is unchanged.
- The drive passes `task_digest=digests(check_cap(pre.run_record.config))["task"]` to `supervise` (deviation A).
- The class docstring states: `digests` answers, for a cap (`None` for a run with no checker), each workflow's digest
  by name; asked with `None` it must name `task` and `integrate`, else `ValueError` naming the first missing.

### 4.3 `TaskResumeService`

- Constructor parameter `task_digest` becomes `Callable[[int | None], str]`.
- `resume(run, ...)` judges the checkpoint with `task_digest(check_cap(run.config))`. `checkpoint_resume_phase` is
  unchanged, so the mismatch message keeps its text and names the digest for that cap.
- Construction still does nothing (it does not call `task_digest`).

### 4.4 `_runs` in `unlit/bootstrap/app.py` (these lines only)

- `described` and `phases` stay built from `workflow.describe_workflows(DescribeWorkflows())`, so `AgentPhases` and
  every `--harness-timeout` refusal are unchanged.
- Two local callables replace the fixed values: one answers
  `{each.name: each.digest for each in workflow.describe_workflows(DescribeWorkflows(cap)).workflows}`, the other its
  `["task"]`. They are passed where `digests` and `digests["task"]` are passed today. With `cap=None` each answers
  exactly today's values.
- Nothing else in `app.py` changes; no new file, no new class in `bootstrap/`.

### 4.5 `WorkflowSubtaskWalker` (existing class in `unlit/bootstrap/workflow_subtask_walker.py`)

- The constructor reads `run.config.check` once and keeps the three values: `((), 2, ())` for `None`, else
  `(tuple(check.commands), check.max_fixes, tuple(check.protected))`.
- `walk_task` passes them as `check_commands`, `max_fixes`, `protected` on its `WalkSubtask`.
- `walk_integrate` passes none of them, so its `WalkSubtask` has the defaults even when the run has a checker.
- The class docstring adds: every `task` walk carries `run.config.check` as its checker; an `integrate` walk carries
  none.
- No method is added in this card (`walk_repair` is card 06.3.2).

### 4.6 Error paths

| Input | Behavior |
|---|---|
| Resume of a checked run (cap n) whose checkpoint was saved under the unchecked `task` digest | `CheckpointMismatchError`, raised before the hold, nothing written (milestone/story), or under the hold with no drive (card); message as today, naming the checked digest as current |
| Resume of an unchecked run whose checkpoint was saved under a checked digest | `CheckpointMismatchError`, same |
| Resume of a checked run whose checkpoint was saved under the digest of another cap | `CheckpointMismatchError`, same |
| A resolver checkpoint (`base-<story>`, workflow `integrate`) of a checked run | judged against `integrate`'s digest for the cap; `integrate` does not depend on the cap, so a saved resolver checkpoint stays valid |
| `digests(None)` lacking `task` or `integrate` at construction | `ValueError("no digest given for workflow '<name>'")` |
| A fresh checked run with an open checkpoint of the card saved under the unchecked digest | not continued; the subtask starts fresh (as for any other digest today) |
| A run row recorded before this milestone (no `check` key) | loads `check=None`, cap `None`, unchecked digests, walk without checker |

## 5. Deviations from the card

- **A. The drive's digest.** The card names only `recorded` and construction. The engine also hands
  `self._digests[CARD_WORKFLOW]` to `supervise` (`milestone_engine_service.py:193`), which `LaneService` uses to
  continue a card's open checkpoint on a fresh run (`lane_service.py:220,243-247`). Left as the unchecked digest, a
  checked run would never continue its own checkpoints, and an unchecked digest's checkpoint would be continued under
  a checked walk that then refuses it. M06 §8.1's first sentence ("A run's `task` digest now depends on its cap",
  line 316) decides it: the drive gets the cap's digest too. One test pins it (T6).
- **B.** The card's rig change ("the shape of the one constructor argument") is kept: each helper keeps accepting
  what it accepts today and wraps it; the cap-dependent digest comes from one new rig function, not from a change to
  any existing assertion.

## 6. Tests (written first; each fails for the right reason, then passes)

Rig additions in `tests/modules/runs/application/services/story_rig.py` (shape only, no assertion changes):

- `checked_task_digest(cap: int) -> str` answering `f"task-digest-checked-{cap}"`.
- `digests_by_cap(digests: Mapping[str, str]) -> Callable[[int | None], Mapping[str, str]]`: `dict(digests)` for
  `None`, else `{**digests, "task": checked_task_digest(cap)}`.
- `Rig.engine(digests=DIGESTS, by_cap=digests_by_cap)` passes `by_cap(digests)` (T4 alone gives another `by_cap`); `Rig.task_resumes()` passes
  `lambda cap: TASK_DIGEST if cap is None else checked_task_digest(cap)`.

| # | Test | File | Tier, and why |
|---|---|---|---|
| T1 | `check_cap`: table of `RunConfig()` → `None`; `check=CheckConfig(commands=["c"])` → `2`; `max_fixes=1` → `1`; `max_fixes=5` → `5` | `tests/modules/runs/application/logic/test_check_cap.py` (new) | unit: a pure rule in `application/logic/`, built and asked, no port |
| T2 | A resume of a checked milestone run (`a_recorded_milestone_run` with `config.check` cap 3) whose open card's checkpoint is saved under `checked_task_digest(3)` yields it in `recorded.checkpoints` | `tests/modules/runs/application/services/test_milestone_engine_service.py` | integration: a service sequence over `tests/fakes/` |
| T3 | Parametrized: a checked run's checkpoint under `TASK_DIGEST`; an unchecked run's checkpoint under `checked_task_digest(2)`; a cap-3 run's checkpoint under `checked_task_digest(2)` → each `CheckpointMismatchError` with nothing journaled after the preflight, no outbox call, no supervisor built (same `then` as `test_a_stale_checkpoint_refuses_the_resume_before_the_hold`) | same | integration |
| T4 | Construction asks with `None`: `rig.engine(by_cap=...)` with a `digests` callable that answers `{"integrate": ...}` for `None` and both workflows for any cap raises `ValueError("no digest given for workflow 'task'")`; the existing `test_construction_refuses_digests_missing_a_workflow` stays as is and passes through the rig wrapper | same | integration |
| T5 | `TaskResumeService`: a checked card run (`a_recorded_task_run(config=RunConfig(check=CheckConfig(commands=["c"], max_fixes=3)))`) with a checkpoint under `checked_task_digest(3)` resumes and drives; with a checkpoint under `TASK_DIGEST` it raises `CheckpointMismatchError` whose message is the existing `changed-digest` text with `checked_task_digest(3)` as current, and nothing is driven | `tests/modules/runs/application/services/test_task_resume_service.py` | integration |
| T6 | Deviation A: a fresh story run (`rig.run_story(checks=CheckConfig(commands=["c"], max_fixes=2))`) with an open `task` turn checkpoint of its first subtask under `checked_task_digest(2)` drives that subtask with `resume_from` equal to it; the same checkpoint under `TASK_DIGEST` gives `resume_from=None` | `test_milestone_engine_service.py` (the engine owns the drive's digest) | integration |
| T7 | Through the real bootstrap class: `WorkflowSubtaskWalker` over a recording stand-in for the workflow controller (an object with `walk_subtask(cmd)` that keeps `cmd` and answers `WalkRefused(None, "recorded")`, so the walk raises `SubtaskWalkError`), for a `Run` with `config.check = CheckConfig(commands=["chk --all"], max_fixes=3, protected=["architecture/"])`: `walk_task`'s command has `(("chk --all",), 3, ("architecture/",))`; for a `Run` with no checker, `((), 2, ())`; `walk_integrate` of the checked run, `((), 2, ())` | `tests/acceptance/test_composition.py` (the file that already builds this walker, `_BUSY_WALK` and the test near line 389) | acceptance: the nearest test of the real wiring; the class lives in `bootstrap/` and is not reachable from a module test |

No test asserts on the wall clock, reaches a private name, or is skipped. `tests/scenario/` is not touched.

T7 runs in process, as the `WorkflowControllerSteps` tests at the end of that file do; its stand-in controller is defined
in the test file (the acceptance tier may not import `tests/fakes/`).

Existing tests that change: only the two helpers in `story_rig.py` (`engine`, `task_resumes`), argument shape only. Any
other red test means something is wrong: stop and say so.

## 7. Out of scope

- `SubtaskWalker.walk_repair`, `WorkflowSteps.check` and their implementations (card 06.3.2).
- The check after Integrate, `IntegrationService.integrate(checks=...)` (card 06.3.3).
- Acceptance tests of the loop through the real wiring with a stand-in checker and fixer (cards 06.3.4 and 06.3.5).
- Docs, the README, and the deviation section "A configured checker adds a check and fix loop" in
  `docs/project/engine-deviations.md` (the milestone's docs card).
- Any change to `workflow`, `profile`, `MilestoneResumeService`, `checkpoint_digest.py`, `checkpoint_resume_phase.py`,
  `LaneService` or `SuperviseService`.
- A `[check]` table in this repository's `unlit.toml`, a `--check` flag, anything of phases 07-09, `docs/roadmap.html`
  (M06 §12-13).

## 8. Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green.

---

# 06.3.1 runs: a subtask's walk is checked — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A run with a checker hands it to every `task` walk and judges its `task` checkpoints against the digest of the checked `task` for its cap; a run with no checker behaves exactly as today.

**Architecture:** A pure rule `check_cap(config)` gives a run's cap. `MilestoneEngineService` and `TaskResumeService` take the digests as callables of the cap instead of fixed values, and ask them with `check_cap` of the run they serve (resume checkpoints, and the drive's `task_digest`). `_runs` in `unlit/bootstrap/app.py` builds those callables from `DescribeWorkflows(cap)`. `WorkflowSubtaskWalker` fills `WalkSubtask.check_commands / max_fixes / protected` from `run.config.check` on `task` walks only.

**Tech Stack:** Python 3.13, pydantic, pytest, ruff, xarch (`uv run ...`).

**Spec:** `docs/superpowers/specs/06-3-1-runs-a-subtask-s-7d85767f.md` (reproduced above).

## Global Constraints

- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- A run with no checker behaves exactly as today: walk command, digests, events, stored row, binding table.
- `digests: Callable[[int | None], Mapping[str, str]]` to `MilestoneEngineService`, asked once with `None` at construction; `task_digest: Callable[[int | None], str]` to `TaskResumeService`, never called at construction.
- Cap of a run: `None if config.check is None else config.check.max_fixes`.
- `--harness-timeout`'s phase names stay those of the unchecked workflows (`described`/`phases` in `app.py` stay built from `DescribeWorkflows()`).
- Resolver walks (`walk_integrate`) are not checked.
- No new file or class in `unlit/bootstrap/`.
- Existing test code changes only in `story_rig.py`'s `engine` and `task_resumes` (argument shape); no assertion changes. Any other red test means something is wrong: stop and say so.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only; `unlit/` names no checker (no `xarch` string).
- Line length limit is 140 (ruff `E501`); `pytest.raises(ValueError)` needs `match=` (ruff `PT011`).
- `tests/scenario/` is not touched. Never run `pkill`/`killall`; stop a stuck test with `timeout`.

## Review Focus

1. **A resolver checkpoint (`base-<story>`, workflow `integrate`) of a checked run** — must stay valid, judged against `integrate`'s digest for the cap (which does not depend on the cap). Pinned in Task 2, test `test_a_checked_resume_reads_its_checkpoints_against_the_digests_of_its_cap` (the resolver checkpoint is in the expected `recorded.checkpoints`).
2. **A checked run resumed from a checkpoint saved under another cap's digest** — must refuse, not continue under the wrong walk. Pinned in Task 2, `test_a_checkpoint_of_another_cap_refuses_the_resume_before_the_hold[a-checked-run-under-another-cap-s-digest]`.
3. **A fresh checked run meeting an open checkpoint saved by an unchecked run** — must start fresh, not continue (deviation A). Pinned in Task 2, `test_a_fresh_checked_run_continues_only_an_open_checkpoint_of_its_cap[under-the-unchecked-digest]`.
4. **Construction asking a cap other than `None`** — the check of names uses only `digests(None)`. Pinned in Task 2, `test_construction_asks_the_digests_of_a_run_with_no_checker`.
5. **An `integrate` walk of a checked run** — carries no checker. Pinned in Task 4, `test_a_task_walk_carries_the_run_s_checker_and_an_integrate_walk_carries_none` (`"checked integrate"` row).

---

### Task 1: `check_cap`, the cap of a run

**Files:**
- Create: `unlit/modules/runs/application/logic/check_cap.py`
- Test: `tests/modules/runs/application/logic/test_check_cap.py` (new; unit tier, confirmed by `uv run xarch where`)

**Interfaces:**
- Consumes: `RunConfig`, `CheckConfig` from `unlit/modules/runs/domain/models.py` (`RunConfig.check: CheckConfig | None`, `CheckConfig.max_fixes: int`, default 2, bounded 1..5).
- Produces: `check_cap(config: RunConfig) -> int | None` in `unlit.modules.runs.application.logic.check_cap`.

- [ ] **Step 1: Write the failing test**

Create `tests/modules/runs/application/logic/test_check_cap.py`:

```python
import pytest

from unlit.modules.runs.application.logic.check_cap import check_cap
from unlit.modules.runs.domain.models import CheckConfig, RunConfig


@pytest.mark.parametrize("config, cap", [
    pytest.param(RunConfig(), None, id="no-checker"),
    pytest.param(RunConfig(check=CheckConfig(commands=["c"])), 2, id="the-default-cap"),
    pytest.param(RunConfig(check=CheckConfig(commands=["c"], max_fixes=1)), 1, id="the-lowest-cap"),
    pytest.param(RunConfig(check=CheckConfig(commands=["c"], max_fixes=5)), 5, id="the-highest-cap"),
])
def test_check_cap(config, cap):
    assert check_cap(config) == cap
```

- [ ] **Step 2: Run it to see it fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_check_cap.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.check_cap'`.

- [ ] **Step 3: Write the rule**

Create `unlit/modules/runs/application/logic/check_cap.py`:

```python
from unlit.modules.runs.domain.models import RunConfig


def check_cap(config: RunConfig) -> int | None:
    """The cap of a run started with `config`: `None` when it has no checker, else its checker's `max_fixes`."""
    return None if config.check is None else config.check.max_fixes
```

- [ ] **Step 4: Run it to see it pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_check_cap.py`
Expected: `4 passed`.

Then: `uv run ruff check` and `timeout 300 uv run xarch check --strict` — both clean. (`xarch --strict` flags a file no test reaches; the test above reaches it.)

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/logic/check_cap.py tests/modules/runs/application/logic/test_check_cap.py
git commit -m "runs: the cap of a run"
```

---

### Task 2: the engine reads digests by the run's cap

**Files:**
- Modify: `tests/modules/runs/application/services/story_rig.py` (imports line 1; new functions after `a_silent_profile`, line ~100; `Rig.engine`, lines 160-171)
- Modify: `tests/modules/runs/application/services/test_milestone_engine_service.py` (imports; a helper before `rows_before_the_first_drive`; four tests appended at the end)
- Modify: `unlit/modules/runs/application/services/milestone_engine_service.py` (imports; class docstring; `__init__`; `recorded`; `run`)
- Modify: `unlit/bootstrap/app.py` (`_runs`, lines 661-693)

**Interfaces:**
- Consumes: `check_cap(config: RunConfig) -> int | None` (Task 1); `DescribeWorkflows(max_fixes: int | None = None)` from `unlit.modules.workflow.contract` (with a number it describes checked `task`, `integrate`, `repair`; `integrate`'s digest is the same for every cap).
- Produces:
  - `MilestoneEngineService(..., clock: Clock, digests: Callable[[int | None], Mapping[str, str]])`.
  - In `story_rig.py`: `checked_task_digest(cap: int) -> str` (answers `f"task-digest-checked-{cap}"`); `digests_by_cap(digests: Mapping[str, str]) -> Callable[[int | None], Mapping[str, str]]`; `task_digest_by_cap(cap: int | None) -> str` (used in Task 3); `Rig.engine(digests: Mapping[str, str] = DIGESTS, by_cap=digests_by_cap)`.

- [ ] **Step 1: Give the rig its digests by cap**

In `tests/modules/runs/application/services/story_rig.py`, change the first import line from

```python
from collections.abc import Mapping, Sequence, Set
```

to

```python
from collections.abc import Callable, Mapping, Sequence, Set
```

Directly after

```python
def a_silent_profile() -> FakeRunSettings:
    return FakeRunSettings({ROOT: ProfileValues()})
```

add (they must stand before `class Rig`, whose default argument names `digests_by_cap`):

```python


def checked_task_digest(cap: int) -> str:
    return f"task-digest-checked-{cap}"


def digests_by_cap(digests: Mapping[str, str]) -> Callable[[int | None], Mapping[str, str]]:
    """The digests of a run by its cap: `digests` for a run with no checker, else `digests` with `task` answered by
    `checked_task_digest(cap)`."""

    def by_cap(cap: int | None) -> Mapping[str, str]:
        return dict(digests) if cap is None else {**digests, "task": checked_task_digest(cap)}

    return by_cap


def task_digest_by_cap(cap: int | None) -> str:
    return TASK_DIGEST if cap is None else checked_task_digest(cap)
```

Replace `Rig.engine`:

```python
    def engine(self, digests: Mapping[str, str] = DIGESTS) -> MilestoneEngineService:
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
            digests,
        )
```

with

```python
    def engine(
        self,
        digests: Mapping[str, str] = DIGESTS,
        by_cap: Callable[[Mapping[str, str]], Callable[[int | None], Mapping[str, str]]] = digests_by_cap,
    ) -> MilestoneEngineService:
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
            by_cap(digests),
        )
```

Leave `task_resumes` alone in this task (Task 3 turns it). The existing `test_construction_refuses_digests_missing_a_workflow` still calls `rig.engine(digests)` positionally and keeps its assertion: `digests_by_cap(digests)(None)` lacks the same workflow.

- [ ] **Step 2: Write the failing tests**

In `tests/modules/runs/application/services/test_milestone_engine_service.py`:

Change the first `collections.abc` import to

```python
from collections.abc import Callable, Mapping, Sequence
```

In the `from tests.modules.runs.application.services.story_rig import (...)` block, add `checked_task_digest,` after `a_rig,` (alphabetical order stays: `a_rig`, `checked_task_digest`, `post`, `run_end`).

Change

```python
from unlit.modules.runs.domain.models import PhaseRun, StoryRun, SubtaskRun
```

to

```python
from unlit.modules.runs.domain.models import CheckConfig, PhaseRun, Run, StoryRun, SubtaskRun
```

Directly before `def rows_before_the_first_drive(rig: Rig) -> dict[str, str]:` add:

```python
def a_capped_milestone_run(cap: int | None, stories: Sequence[StoryRun] = ()) -> Run:
    run = a_recorded_milestone_run(stories)
    check = None if cap is None else CheckConfig(commands=["c"], max_fixes=cap)
    return run.model_copy(update={"config": run.config.model_copy(update={"check": check})})


```

Append at the end of the file:

```python


def test_construction_asks_the_digests_of_a_run_with_no_checker():
    rig = a_rig()

    def task_only_when_checked(digests: Mapping[str, str]) -> Callable[[int | None], Mapping[str, str]]:
        return lambda cap: {"integrate": digests["integrate"]} if cap is None else dict(digests)

    with pytest.raises(ValueError, match="no digest given for workflow") as caught:
        rig.engine(by_cap=task_only_when_checked)

    assert (str(caught.value), rig.journal, rig.outbox.calls) == ("no digest given for workflow 'task'", [], [])


def test_a_checked_resume_reads_its_checkpoints_against_the_digests_of_its_cap():
    rig = a_milestone_rig()
    seed_story(rig.board.board, MILESTONE, 3, subtasks=1, blocked_by=[A, B])
    turn = a_checkpoint(A1, 4, "turn", phase="review", digest=checked_task_digest(3), run_id=MILESTONE_RUN_ID)
    resolver = a_checkpoint(
        f"base-{C}", 2, "turn", phase="resolve", workflow="integrate", digest=DIGESTS["integrate"],
        run_id=MILESTONE_RUN_ID,
    )
    rig.records.checkpoints = (turn, resolver)
    pre = rig.resumed_preflight(a_capped_milestone_run(3))

    with rig.engine().recorded(pre) as recorded:
        pass

    assert recorded.checkpoints == {A1: turn, f"base-{C}": resolver}


@pytest.mark.parametrize("cap, digest", [
    pytest.param(3, TASK_DIGEST, id="a-checked-run-under-the-unchecked-digest"),
    pytest.param(None, checked_task_digest(2), id="an-unchecked-run-under-a-checked-digest"),
    pytest.param(3, checked_task_digest(2), id="a-checked-run-under-another-cap-s-digest"),
])
def test_a_checkpoint_of_another_cap_refuses_the_resume_before_the_hold(cap, digest):
    rig = a_milestone_rig()
    rig.records.checkpoints = (a_checkpoint(A1, 4, "turn", phase="review", digest=digest, run_id=MILESTONE_RUN_ID),)
    pre = rig.resumed_preflight(a_capped_milestone_run(cap))
    before = len(rig.journal)

    with pytest.raises(CheckpointMismatchError), rig.engine().recorded(pre):
        pass

    assert (rig.journal[before:], rig.outbox.calls, rig.built) == ([], [], [])


@pytest.mark.parametrize("digest, continued", [
    pytest.param(checked_task_digest(2), True, id="under-its-cap-s-digest"),
    pytest.param(TASK_DIGEST, False, id="under-the-unchecked-digest"),
])
def test_a_fresh_checked_run_continues_only_an_open_checkpoint_of_its_cap(digest, continued):
    rig = a_rig()
    open_turn = a_checkpoint(A1, 4, "turn", phase="review", digest=digest, run_id=OTHER_RUN)
    rig.records.open_checkpoints[(A1, "task")] = open_turn

    rig.run_story(checks=CheckConfig(commands=["c"], max_fixes=2))

    assert [(entry[1], entry[-1]) for entry in rig.driven()] == [(A1, open_turn if continued else None), (A2, None)]
```

Notes for the engineer: `C`, `OTHER_RUN`, `MILESTONE_RUN_ID`, `DIGESTS`, `TASK_DIGEST`, `seed_story`, `MILESTONE`, `a_checkpoint`, `a_milestone_rig`, `a_recorded_milestone_run` are already defined or imported in this file. `rig.driven()` entries are the fake driver's `("drive", card_id, ..., resume_from)` tuples; `entry[-1]` is the checkpoint the lane continued from. A resumed preflight keeps the stored run's `config.check` in `pre.run_record` (`milestone_preflight_service.py:146-150`).

- [ ] **Step 3: Run the new tests to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k "asks_the_digests or checked_resume or another_cap or fresh_checked_run"`
Expected: every test errors at `rig.engine(...)` with `TypeError: argument of type 'function' is not iterable` (the engine still does `workflow not in digests` on the callable the rig now passes). Other engine tests fail the same way until Step 4; that is the rig/engine shape change, not a behavior change.

- [ ] **Step 4: Take the digests by cap in the engine**

In `unlit/modules/runs/application/services/milestone_engine_service.py`:

Add the import after the `bases_payload` import:

```python
from unlit.modules.runs.application.logic.check_cap import check_cap
```

(`Callable` and `Mapping` are already imported from `collections.abc`.)

In the class docstring replace

```
    `digests` maps a workflow's name to its current digest and must name `task` and `integrate`: one missing raises
    `ValueError` naming it. Construction does nothing else."""
```

with

```
    `digests` answers, for a cap (`None` for a run with no checker), each workflow's current digest by name.
    Construction asks it once, with `None`, and that answer must name `task` and `integrate`: the first missing raises
    `ValueError` naming it. Construction does nothing else."""
```

In `__init__` replace

```python
        digests: Mapping[str, str],
    ) -> None:
        for workflow in _WORKFLOWS:
            if workflow not in digests:
                raise ValueError(f"no digest given for workflow {workflow!r}")
```

with

```python
        digests: Callable[[int | None], Mapping[str, str]],
    ) -> None:
        unchecked = digests(None)
        for workflow in _WORKFLOWS:
            if workflow not in unchecked:
                raise ValueError(f"no digest given for workflow {workflow!r}")
```

and `self._digests = dict(digests)` with `self._digests = digests`.

In `recorded`'s docstring replace

```
        On a resume (`pre.resumed` set), the checkpoints of every open card of the plan are read first, against
        `digests`: a checkpoint saved under another digest of `task`, or of `integrate` for a resolver
        `base-<story>`, raises `CheckpointMismatchError` (the first in card order) with nothing held, refreshed or
        written. Then the hold is taken: a lease another live process holds is `RunIsLiveError` and a key another run
        took since the preflight is `ClaimedError`, each raised on entry from the records' refusal and chained from
        it, before git and with nothing written.
```

with

```
        On a resume (`pre.resumed` set), the checkpoints of every open card of the plan are read first, against
        `digests` for the cap of `pre.run_record` (`check_cap`): a checkpoint saved under another digest of `task`, or
        of `integrate` for a resolver `base-<story>`, raises `CheckpointMismatchError` (the first in card order) with
        nothing held, refreshed or written. Then the hold is taken: a lease another live process holds is
        `RunIsLiveError` and a key another run took since the preflight is `ClaimedError`, each raised on entry from
        the records' refusal and chained from it, before git and with nothing written.
```

In `recorded`'s body replace

```python
            checkpoints = self._resume.resume_checkpoints(
                pre.run_id, cards, self._digests, relaunch_command(pre.run_record),
            )
```

with

```python
            digests = self._digests(check_cap(pre.run_record.config))
            checkpoints = self._resume.resume_checkpoints(pre.run_id, cards, digests, relaunch_command(pre.run_record))
```

In `run`'s docstring replace

```
        reaching every lane through one stop, with `commands` as a tuple, the `task` digest, and the slots `slots` when
```

with

```
        reaching every lane through one stop, with `commands` as a tuple, the `task` digest for the cap of
        `pre.run_record` (`check_cap`), and the slots `slots` when
```

In `run`'s body, directly before `outcomes = await self._records.controlled_async(`, add

```python
        task_digest = self._digests(check_cap(pre.run_record.config))[CARD_WORKFLOW]
```

and in the `supervise.supervise(...)` call replace `task_digest=self._digests[CARD_WORKFLOW],` with `task_digest=task_digest,`.

- [ ] **Step 5: Wire the digests by cap in `_runs`**

In `unlit/bootstrap/app.py`, `_runs`: delete the line

```python
    digests = {name: each.digest for name, each in described.items()}
```

(keep `described` and `phases` exactly as they are), and directly before `def walker(run: Run) -> WorkflowSubtaskWalker:` add

```python
    def digests(cap: int | None) -> dict[str, str]:
        return {each.name: each.digest for each in workflow.describe_workflows(DescribeWorkflows(cap)).workflows}

```

The `MilestoneEngineService(..., clock, digests,)` call now passes the function unchanged. The line `task_resumes = TaskResumeService(records, board_port, drivers, comments, clock, digests["task"])` would now fail (`'function' object is not subscriptable`); change it in this step to

```python
    task_resumes = TaskResumeService(records, board_port, drivers, comments, clock, digests(None)["task"])
```

which passes exactly today's value; Task 3 replaces it.

- [ ] **Step 6: Run the tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py`
Expected: all pass (the existing tests, plus 1 + 1 + 3 + 2 new cases).

Then the gates: `timeout 900 uv run pytest -q`, `uv run ruff check`, `timeout 300 uv run xarch check --strict` — all green. If `pytest` takes more than 120 s in your shell, run it in the background and wait for it; do not start a second copy.

- [ ] **Step 7: Commit**

```bash
git add tests/modules/runs/application/services/story_rig.py \
  tests/modules/runs/application/services/test_milestone_engine_service.py \
  unlit/modules/runs/application/services/milestone_engine_service.py unlit/bootstrap/app.py
git commit -m "runs: the engine reads a run's checkpoints against the digests of its cap"
```

---

### Task 3: a card run's resume reads its checkpoint by its cap

**Files:**
- Modify: `tests/modules/runs/application/services/story_rig.py` (`Rig.task_resumes`, lines ~227-231)
- Modify: `tests/modules/runs/application/services/test_task_resume_service.py` (imports; two tests appended)
- Modify: `unlit/modules/runs/application/services/task_resume_service.py` (imports; class docstring; `__init__`; `resume`)
- Modify: `unlit/bootstrap/app.py` (`_runs`: the `TaskResumeService` line and a `task_digest` function)

**Interfaces:**
- Consumes: `check_cap` (Task 1); `checked_task_digest`, `task_digest_by_cap` from `story_rig.py` (Task 2); the `digests(cap)` local function of `_runs` (Task 2).
- Produces: `TaskResumeService(..., clock: Clock, task_digest: Callable[[int | None], str])`.

- [ ] **Step 1: Turn the rig's `task_resumes`**

In `tests/modules/runs/application/services/story_rig.py` replace

```python
    def task_resumes(self) -> TaskResumeService:
        return TaskResumeService(
            self.records, self.board, self.drivers, CommentOutboxService(self.outbox, self.board, self.clock),
            self.clock, TASK_DIGEST,
        )
```

with

```python
    def task_resumes(self) -> TaskResumeService:
        return TaskResumeService(
            self.records, self.board, self.drivers, CommentOutboxService(self.outbox, self.board, self.clock),
            self.clock, task_digest_by_cap,
        )
```

- [ ] **Step 2: Write the failing tests**

In `tests/modules/runs/application/services/test_task_resume_service.py`:

In the `story_rig` import block add `checked_task_digest,` after `an_in_flight_subtask,`.

Change

```python
from unlit.modules.runs.domain.models import PhaseRun, Run, RunConfig, SubtaskRun
```

to

```python
from unlit.modules.runs.domain.models import CheckConfig, PhaseRun, Run, RunConfig, SubtaskRun
```

Append at the end of the file:

```python


CHECKED = RunConfig(check=CheckConfig(commands=["c"], max_fixes=3))


def test_a_checked_card_run_resumes_from_a_checkpoint_of_its_cap():
    checkpoint = a_task_checkpoint(digest=checked_task_digest(3))
    rig = a_resume_rig([checkpoint])

    resume(rig, a_recorded_task_run(config=CHECKED))

    assert [entry[8] for entry in rig.driven()] == [checkpoint]


def test_a_checked_card_run_refuses_a_checkpoint_saved_with_no_checker():
    rig = a_resume_rig([a_task_checkpoint()])

    with pytest.raises(CheckpointMismatchError) as caught:
        resume(rig, a_recorded_task_run(config=CHECKED))

    assert (str(caught.value), rig.driven()) == (
        f"workflow changed since checkpoint: checkpoint #3 of card {A1} in run {TASK_RUN_ID!r} was saved under digest"
        f" {TASK_DIGEST}, but workflow 'task' now has digest {checked_task_digest(3)}; {FRESH}",
        [],
    )
```

(`a_resume_rig`, `resume`, `FRESH`, `TASK_RUN_ID`, `TASK_DIGEST`, `A1`, `a_task_checkpoint`, `a_recorded_task_run` already exist in this file or its imports; `entry[8]` of a `drive` entry is `resume_from`, as in `test_a_resume_holds_flushes_marks_records_and_drives_from_the_checkpoint`.)

- [ ] **Step 3: Run the new tests to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_task_resume_service.py -k "checked_card_run"`
Expected: both FAIL. The service compares `checkpoint.digest != task_digest` with the function the rig now passes, so the first test raises `CheckpointMismatchError` whose message names `<function task_digest_by_cap ...>` as the digest, and the second test's message differs the same way.

- [ ] **Step 4: Take the digest by cap in the service**

In `unlit/modules/runs/application/services/task_resume_service.py`:

Change `from collections.abc import Sequence` to `from collections.abc import Callable, Sequence`, and add after the `card_status` import:

```python
from unlit.modules.runs.application.logic.check_cap import check_cap
```

Replace the class docstring

```python
    """The resume of a `task` run: its one in-flight or escalated subtask continued from its checkpoint, under the
    run's own lease, with the walk's `task` digest `task_digest`. Construction does nothing."""
```

with

```python
    """The resume of a `task` run: its one in-flight or escalated subtask continued from its checkpoint, under the
    run's own lease. `task_digest` answers the walk's `task` digest for a cap (`None` for a run with no checker).
    Construction does nothing."""
```

In `__init__` change `task_digest: str,` to `task_digest: Callable[[int | None], str],` (keep `self._task_digest = task_digest`).

In `resume`'s docstring replace

```
        card's checkpoint is judged (`checkpoint_resume_phase`): its refusal propagates with nothing written.
```

with

```
        card's checkpoint is judged (`checkpoint_resume_phase`) against the `task` digest for the cap of `run`
        (`check_cap`): its refusal propagates with nothing written.
```

In `resume`'s body replace

```python
            checkpoint_resume_phase(checkpoint, card_id=subtask.card_id, run_id=run.id, task_digest=self._task_digest)
```

with

```python
            task_digest = self._task_digest(check_cap(run.config))
            checkpoint_resume_phase(checkpoint, card_id=subtask.card_id, run_id=run.id, task_digest=task_digest)
```

- [ ] **Step 5: Wire it in `_runs`**

In `unlit/bootstrap/app.py`, directly after the `digests` function added in Task 2, add

```python
    def task_digest(cap: int | None) -> str:
        return digests(cap)["task"]

```

and change

```python
    task_resumes = TaskResumeService(records, board_port, drivers, comments, clock, digests(None)["task"])
```

to

```python
    task_resumes = TaskResumeService(records, board_port, drivers, comments, clock, task_digest)
```

- [ ] **Step 6: Run the tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_task_resume_service.py`
Expected: all pass.

Then the gates: `timeout 900 uv run pytest -q`, `uv run ruff check`, `timeout 300 uv run xarch check --strict` — all green.

- [ ] **Step 7: Commit**

```bash
git add tests/modules/runs/application/services/story_rig.py \
  tests/modules/runs/application/services/test_task_resume_service.py \
  unlit/modules/runs/application/services/task_resume_service.py unlit/bootstrap/app.py
git commit -m "runs: a card run's resume reads its checkpoint against the task digest of its cap"
```

---

### Task 4: every `task` walk carries the run's checker

**Files:**
- Modify: `unlit/bootstrap/workflow_subtask_walker.py` (class docstring; `__init__`; `walk_task`)
- Test: `tests/acceptance/test_composition.py` (a new child script `_CHECKED_WALKS` after `_BUSY_WALK`; a new test after `test_a_busy_journal_crosses_the_walker_as_the_stores_refusal`)

**Interfaces:**
- Consumes: `WalkSubtask.check_commands: tuple[str, ...] = ()`, `max_fixes: int = 2`, `protected: tuple[str, ...] = ()` (`unlit/modules/workflow/contract/commands.py:24-52`); `Run.config.check: CheckConfig | None` (`commands: list[str]`, `max_fixes: int`, `protected: list[str]`).
- Produces: nothing new for other tasks; `walk_integrate` unchanged.

**Deviation from spec §6 T7 (the code wins):** the spec asks T7 to run in process. The acceptance tier may import only `unlit.bootstrap` (`architecture/unlit/unlit.yaml`, `acceptance.imports.may: [parts.bootstrap]`), and the test needs `Run`, `CheckConfig`, `RunConfig`, `SubtaskRun`, `Card` and `WalkRefused` from the modules' contracts. So T7 runs the real `WorkflowSubtaskWalker` in a child Python process, the way `_BUSY_WALK` already does in the same file; the stand-in controller is defined in that child script. The assertions are those of the spec.

- [ ] **Step 1: Write the failing test**

In `tests/acceptance/test_composition.py`, directly after the closing `)` of `_BUSY_WALK = _APP + textwrap.dedent(...)` and before `def git(repo: Path, *args: str) -> str:`, add:

```python

_CHECKED_WALKS = textwrap.dedent(
    """
    import json
    import sys
    from pathlib import Path
    from unlit.bootstrap.workflow_subtask_walker import WorkflowSubtaskWalker
    from unlit.kernel.stop import StopSignal
    from unlit.modules.runs.contract import Card, CheckConfig, Run, RunConfig, SubtaskRun
    from unlit.modules.workflow.contract import WalkRefused
    STORY, CARD = "0b1f5c7e-3a52-4d6a-9c41-7e2d8f9a1b30", "6215a331-2bbe-4093-b12c-242769c5049a"
    repo = Path(sys.argv[1])
    subtask = SubtaskRun(card_id=CARD, branch="m6/" + CARD[:8], base_branch="main", worktree_path=repo.parent / "wt")


    class Recording:
        def __init__(self):
            self.commands = []

        def walk_subtask(self, cmd):
            self.commands.append(cmd)
            return WalkRefused(None, "recorded")


    def a_walker(check):
        run = Run(
            id="20261208T090000Z-c1c1c1c1", workflow="task", repo_dir=repo, base_branch="main", branch_prefix="m6",
            status="started", started_at="2026-12-08T09:00:00Z", config=RunConfig(check=check),
        )
        workflow = Recording()
        return WorkflowSubtaskWalker(workflow, run, repo.parent / "run"), workflow


    def walk_task(walker):
        walker.walk_task(
            story_id=STORY, subtask=subtask, repo_dir=repo, commands=(),
            card=Card(id=CARD, title="Do it", status="todo", parent_id=STORY),
            parent_story=Card(id=STORY, title="Story", status="in_progress"),
            extra_context={}, stop=StopSignal(), resume_from=None,
        )


    def walk_integrate(walker):
        walker.walk_integrate(
            story_id=STORY, subtask=subtask, repo_dir=repo, commands=(), extra_context={}, stop=None, resume_from=None,
        )


    def walked(check, walk):
        walker, workflow = a_walker(check)
        refused = None
        try:
            walk(walker)
        except Exception as error:
            refused = type(error).__name__
        cmd = workflow.commands[0]
        return [refused, cmd.workflow, list(cmd.check_commands), cmd.max_fixes, list(cmd.protected)]


    checker = CheckConfig(commands=["chk --all"], max_fixes=3, protected=["architecture/"])
    print(json.dumps({
        "checked task": walked(checker, walk_task),
        "unchecked task": walked(None, walk_task),
        "checked integrate": walked(checker, walk_integrate),
    }), flush=True)
    """
)
```

Directly after `test_a_busy_journal_crosses_the_walker_as_the_stores_refusal`, add:

```python


def test_a_task_walk_carries_the_run_s_checker_and_an_integrate_walk_carries_none(tmp_path: Path) -> None:
    walks = json.loads(finished(child(_CHECKED_WALKS, str(tmp_path / "repo"))))

    assert walks == {
        "checked task": ["SubtaskWalkError", "task", ["chk --all"], 3, ["architecture/"]],
        "unchecked task": ["SubtaskWalkError", "task", [], 2, []],
        "checked integrate": ["SubtaskWalkError", "integrate", [], 2, []],
    }
```

(`child`, `finished`, `json`, `textwrap` are already in the file. The stand-in answers `WalkRefused`, so each walk raises `SubtaskWalkError` after the command is kept; nothing touches git or the disk.)

- [ ] **Step 2: Run it to see it fail**

Run: `timeout 300 uv run pytest -q tests/acceptance/test_composition.py -k "carries_the_run_s_checker"`
Expected: FAIL on the `"checked task"` row: `['SubtaskWalkError', 'task', [], 2, []]` where `['SubtaskWalkError', 'task', ['chk --all'], 3, ['architecture/']]` is expected.

- [ ] **Step 3: Carry the checker on `task` walks**

In `unlit/bootstrap/workflow_subtask_walker.py`, replace the class docstring

```python
    """`SubtaskWalker` over the `workflow` module's controller, bound to the run `run` whose folder is `folder`: every
    walk records into that run and runs its agents with `run.config`'s launcher, harness map, timeouts and limit wait."""
```

with

```python
    """`SubtaskWalker` over the `workflow` module's controller, bound to the run `run` whose folder is `folder`: every
    walk records into that run and runs its agents with `run.config`'s launcher, harness map, timeouts and limit wait.
    Every `task` walk carries `run.config.check` as its checker: its commands, its `max_fixes` and its protected paths;
    with no checker, and on every `integrate` walk, the walk carries none."""
```

At the end of `__init__`, after the `self._agents = AgentSettings(...)` call, add:

```python
        check = config.check
        self._check_commands: tuple[str, ...] = () if check is None else tuple(check.commands)
        self._max_fixes = 2 if check is None else check.max_fixes
        self._protected: tuple[str, ...] = () if check is None else tuple(check.protected)
```

In `walk_task`, replace

```python
        summary = self._walked(WalkSubtask(
            workflow="task", story_id=story_id, subtask=subtask, repo_dir=repo_dir, run=self._place,
            agents=self._agents, commands=commands, card=_card(card), parent_story=_card(parent_story),
            extra_context=extra_context, stop=stop, resume_from=None if resume_from is None else _saved(resume_from),
        ))
```

with

```python
        summary = self._walked(WalkSubtask(
            workflow="task", story_id=story_id, subtask=subtask, repo_dir=repo_dir, run=self._place,
            agents=self._agents, commands=commands, card=_card(card), parent_story=_card(parent_story),
            extra_context=extra_context, stop=stop, resume_from=None if resume_from is None else _saved(resume_from),
            check_commands=self._check_commands, max_fixes=self._max_fixes, protected=self._protected,
        ))
```

Do not touch `walk_integrate`. Do not add `walk_repair` (card 06.3.2).

- [ ] **Step 4: Run it to see it pass**

Run: `timeout 300 uv run pytest -q tests/acceptance/test_composition.py`
Expected: all pass.

Then the gates: `timeout 900 uv run pytest -q`, `uv run ruff check`, `timeout 300 uv run xarch check --strict` — all green.

- [ ] **Step 5: Commit**

```bash
git add unlit/bootstrap/workflow_subtask_walker.py tests/acceptance/test_composition.py
git commit -m "runs: every task walk carries the run's checker"
```

---

## Self-review against the spec

**Spec coverage:**
- §1.1 / §4.1 `check_cap` → Task 1 (T1).
- §1.2 / §4.2 engine resume by cap → Task 2 (T2, T3); §4.2 construction asks `None` only → Task 2 (T4 + the unchanged `test_construction_refuses_digests_missing_a_workflow`).
- §1.3 / deviation A, the drive's digest → Task 2 (T6).
- §4.3 `TaskResumeService` → Task 3 (T5); construction does not call `task_digest` (the rig's existing construction-only paths, e.g. `Rig.resumes()`, keep passing).
- §4.4 `_runs` → Task 2 Step 5 and Task 3 Step 5; `described`/`phases` unchanged.
- §1.4 / §4.5 walker → Task 4 (T7), with the in-process → child-process deviation stated in the task.
- §4.6 error paths: checked-vs-unchecked and other-cap refusals (T3), resolver checkpoint stays valid (T2), `ValueError` at construction (T4 and the existing test), fresh run not continuing a foreign-cap checkpoint (T6), a pre-milestone row (no `check` key) loads `check=None` → cap `None` → unchecked digests: covered by every existing test whose `RunConfig` has no checker (they pass with no assertion change).
- §6 rig additions: `checked_task_digest`, `digests_by_cap`, `Rig.engine(digests, by_cap)`, `Rig.task_resumes()` passing `TASK_DIGEST` for `None` else `checked_task_digest(cap)` (as the named function `task_digest_by_cap`).
- §7 out of scope: nothing in `workflow`, `profile`, `MilestoneResumeService`, `checkpoint_digest.py`, `checkpoint_resume_phase.py`, `LaneService`, `SuperviseService`, docs or `tests/scenario/`.

**Placeholder scan:** none.

**Type consistency:** `digests: Callable[[int | None], Mapping[str, str]]` in the engine, the rig's `digests_by_cap(...)` result and `_runs.digests` (returns `dict[str, str]`, a `Mapping`); `task_digest: Callable[[int | None], str]` in the service, the rig's `task_digest_by_cap` and `_runs.task_digest`; `check_cap(config: RunConfig) -> int | None` everywhere.

**Dry run:** this plan's code was applied to the worktree once, before the plan was written, and reverted: the new tests passed, `uv run ruff check` and `uv run xarch check --strict` were clean, and `tests/modules/runs/application` plus `tests/acceptance/test_composition.py` passed (2395 tests), and the whole `uv run pytest -q` passed (13587 tests).
<!-- task-pipeline: validated -->
