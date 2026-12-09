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
